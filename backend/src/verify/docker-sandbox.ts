import type Docker from 'dockerode'
import type { SandboxFactory, VerifySandbox } from './verify-quest.js'
import { createSessionAccess, destroySessionAccess } from '../services/k8s-session.js'
import { installKubeconfig, waitForKubeApi } from '../services/container-kubeconfig.js'
import { createVcluster, releaseVcluster } from '../services/vcluster-pool.js'
import { readFile } from 'node:fs/promises'
import { sandboxLimits, type SandboxClass } from '../services/sandbox-limits.js'
import { newOsSessionName, createOsSession, installOsCredentials, endOsSession } from '../services/openstack-session.js'
import { privilegedSandboxHost, dindMirrorCmd, sandboxNetworkHost, netLabHost } from '../services/sandbox-runtime.js'

const DEFAULT_EXEC_TIMEOUT_MS = 120_000

// 샌드박스 타입별 차이. 기본(plain)은 bash를 띄워 두고, dind 계열은 이미지의 기본 entrypoint(dockerd)를
// 그대로 쓰되 Privileged로 만들고 데몬이 응답할 때까지 기다린다 (실제 앱의 handleDockerTerminal과 같은 구성).
export interface SandboxProfile {
    // 자원 상한 종류. 앱(terminal.ts)과 같은 값을 쓴다. 기본은 'default'.
    limitClass?: SandboxClass
    privileged?: boolean
    // k8s: 컨테이너가 붙을 네트워크와, 컨테이너마다 만들 네임스페이스의 접두어.
    // 앱(handleK8sTerminal)과 같이 관리자 kubeconfig는 주지 않고 세션 전용 제한 권한(k8s-session.ts)으로 실행한다.
    // 앱은 quest-<컨테이너ID 앞 8자>를 쓰지만, 앱 기동 시 quest-* 정리와 겹치지 않게 접두어를 따로 둔다.
    networkMode?: string
    namespacePrefix?: string
    netLab?: boolean // linux-net: 앱과 같은 netLabHost()(NET_ADMIN, 네트워크 none)
    openstack?: boolean // openstack: 앱과 같은 함수로 문제마다 etude-v- 프로젝트를 받아 자격 파일을 넣고, 끝나면 지운다
    vcluster?: boolean // k8s-isolated: 운영과 같은 함수로 vcluster 를 만들어 그 관리자 kubeconfig 를 쓰고, 끝나면 지운다
    readyCmd?: string[]
    readyTimeoutMs?: number
    readyIntervalMs?: number
}

// 실제 앱의 handleSystemdTerminal과 같은 구성. systemd가 부팅을 마칠 때까지(running/degraded) 기다린다.
export const SYSTEMD_PROFILE: SandboxProfile = {
    limitClass: 'systemd',
    privileged: true,
    readyCmd: ['sh', '-c', 'systemctl is-system-running 2>/dev/null | grep -qE "running|degraded"'],
    readyTimeoutMs: 90_000,
    readyIntervalMs: 500,
}

export function k8sProfile(networkMode: string): SandboxProfile {
    return { limitClass: 'k8s', networkMode, namespacePrefix: 'verify' }
}

// k8s-isolated: 학습자가 자기 vcluster 의 관리자가 되는 샌드박스 (docs/specs/spec_k8s_isolated_labs.md). 문제마다 새 vcluster 를 쓴다(앱과 같음).
export function k8sIsolatedProfile(networkMode: string): SandboxProfile {
    return { limitClass: 'k8s', networkMode, vcluster: true }
}

// linux-net: 네트워크 실전 실습 (docs/specs/spec_linux_net_sandbox.md). 앱은 기본 핸들러에 netLabHost() 를 준다
export const NET_LAB_PROFILE: SandboxProfile = { netLab: true }
// linux-kafka: 앱과 같은 kafka 자원 등급, 기본 실습 네트워크 (docs/specs/spec_kafka_sandbox.md)
export const KAFKA_PROFILE: SandboxProfile = { limitClass: 'kafka' }
// linux-nosql: 앱과 같은 nosql 자원 등급, 기본 실습 네트워크 (docs/specs/spec_comm_nosql_sandbox.md)
export const NOSQL_PROFILE: SandboxProfile = { limitClass: 'nosql' }
// linux-rabbitmq: 앱과 같은 rabbitmq 자원 등급, 기본 실습 네트워크 (docs/specs/spec_rabbitmq_sandbox.md)
export const RABBITMQ_PROFILE: SandboxProfile = { limitClass: 'rabbitmq' }

// openstack: OpenStack 실습 (docs/specs/spec_openstack_lab.md 5절). 실습망·기본 상한은 앱과 같다
export const OPENSTACK_PROFILE: SandboxProfile = { openstack: true }

export const DIND_PROFILE: SandboxProfile = { limitClass: 'dind', privileged: true, readyCmd: ['docker', 'info'], readyTimeoutMs: 90_000, readyIntervalMs: 500 }
const TIMEOUT_EXIT_CODE = -1

// 검증용 컨테이너를 만든다. 이미지·binds는 서비스의 샌드박스 설정을 그대로 받는다.
// 라벨은 etude=verify: 실행 중인 backend의 기동·종료 정리(etude=sandbox)가 검증 컨테이너를 지우지 않게 한다.
export function dockerSandboxFactory(docker: Docker, config: { image: string; binds: string[] | null }, profile: SandboxProfile = {}): SandboxFactory {
    return async () => {
        // openstack 은 컨테이너보다 먼저 세션을 받는다. 실패하면 만든 것을 지운다(endOsSession 은 부분 생성에도 안전하다)
        const osName = profile.openstack ? newOsSessionName('v') : null
        const osCreds = osName ? await createOsSession(osName).catch(async (err) => { await endOsSession(osName, null); throw err }) : null
        // 특권 프로필의 격리 방식은 앱과 같은 헬퍼(SANDBOX_RUNTIME)가 정한다
        const { binds: isoBinds, ...isoHost } = profile.privileged ? privilegedSandboxHost(profile.limitClass === 'systemd' ? 'systemd' : 'dind') : { binds: [] as string[] }
        // dind 는 앱과 같게 Docker Hub 대신 미러를 쓴다 (DOCKER_REGISTRY_MIRROR). 한도(429)에 걸리면 검증이 가짜로 실패한다.
        const mirror = profile.privileged && profile.limitClass !== 'systemd' ? dindMirrorCmd() : []
        const container = await docker.createContainer({
            Image: config.image,
            ...(osName ? { Env: ['LANG=C.UTF-8', 'OS_CLOUD=etude'] } : {}),
            ...(mirror.length > 0 ? { Cmd: mirror } : {}),
            Labels: { etude: 'verify' },
            HostConfig: {
                // k8s는 DB의 binds(관리자 kubeconfig 마운트)를 무시한다. 앱과 같다.
                Binds: profile.namespacePrefix || profile.vcluster ? [] : [...(config.binds ?? []), ...isoBinds],
                ...sandboxLimits(profile.limitClass ?? 'default'),
                ...isoHost,
                // k8s 는 프로필이 k3d 네트워크를 정한다(빈 값이면 예전처럼 정하지 않음). 프로필이 정하지 않은 나머지는 앱과 같은 실습 네트워크(SANDBOX_NETWORK)
                ...(profile.netLab ? netLabHost() : profile.networkMode === undefined ? sandboxNetworkHost() : profile.networkMode ? { NetworkMode: profile.networkMode } : {}),
            } as Docker.ContainerCreateOptions['HostConfig'],
            // dind 같은 서비스형 이미지는 기본 entrypoint가 본체라 Cmd를 덮어쓰지 않는다
            ...(profile.readyCmd ? {} : { Cmd: ['/bin/bash'], OpenStdin: true, Tty: true }),
        }).catch(async (err) => {
            if (osName) await endOsSession(osName, null)
            throw err
        })
        // 네임스페이스와 권한은 컨테이너가 시작된 뒤에 만든다. 이름은 컨테이너 ID에서 정한다.
        const ns = profile.namespacePrefix ? `${profile.namespacePrefix}-${container.id.slice(0, 8)}` : null
        // $NS 치환: k8s 는 실제로 만든 세션 네임스페이스, k8s-isolated 는 앱(normalizeSetupCmd)과 같은 quest-<컨테이너ID 8자>
        const nsText = ns ?? (profile.vcluster ? `quest-${container.id.slice(0, 8)}` : null)
        let accessStarted = false
        let vc: Awaited<ReturnType<typeof createVcluster>> | null = null
        const discard = async () => {
            if (osName) return endOsSession(osName, container) // 중지 → 프로젝트 정리 → 컨테이너 삭제 (앱과 같은 순서)
            // 권한(ClusterRoleBinding)과 네임스페이스를 먼저 지운다. 일부만 만들어진 상태에서도 안전하다.
            if (ns && accessStarted) await destroySessionAccess(ns).catch(() => {})
            if (vc) await releaseVcluster(vc).catch(() => {})
            await container.stop({ t: 0 }).catch(() => {})
            await container.remove({ force: true, v: true }).catch(() => {}) // v: dind 가 만드는 익명 볼륨(/var/lib/docker)까지 지운다. 안 지우면 검증마다 쌓여 디스크가 찬다
        }

        // 실제 채점(execCheck)과 같은 방식: exec를 시작하고 끝날 때까지 inspect로 기다린다
        const rawExec = async (cmd: string[], timeoutMs: number): Promise<number> => {
            const exec = await container.exec({ Cmd: cmd })
            const stream: any = await exec.start({})
            stream?.resume?.()

            const startedAt = Date.now()
            while (true) {
                const info = await exec.inspect()
                if (!info.Running && info.ExitCode !== null) return info.ExitCode // 실행 전(ExitCode=null)이면 계속 기다린다. 채점(execCheck)과 같게
                if (Date.now() - startedAt > timeoutMs) return TIMEOUT_EXIT_CODE
                await new Promise((r) => setTimeout(r, 100))
            }
        }

        const sandbox: VerifySandbox = {
            // 앱이 setup·채점에서 $NS를 치환하는 것과 같다. 정답 명령도 같은 환경에서 읽히도록 함께 치환한다.
            exec: (cmd, timeoutMs = DEFAULT_EXEC_TIMEOUT_MS) =>
                rawExec(nsText ? cmd.map((a) => a.replace(/\$NS/g, nsText)) : cmd, timeoutMs),
            dispose: discard,
        }
        try {
            await container.start()
            if (profile.readyCmd) await waitUntilReady(sandbox, profile)
            if (ns) {
                accessStarted = true // 중간에 실패해도 정리 대상이 되도록 먼저 표시한다
                await installKubeconfig(container, await createSessionAccess(ns))
            }
            if (osCreds) await installOsCredentials(container, osCreds)
            if (profile.vcluster) {
                vc = await createVcluster('verify') // 만들다 실패하면 createVcluster 가 스스로 지운다. 앱의 고아 정리와 겹치지 않게 verify 접두어
                await installKubeconfig(container, await readFile(vc.kubeconfigPath, 'utf8'))
                if (!(await waitForKubeApi(container))) throw new Error(`vcluster ${vc.id} API 가 응답하지 않는다`)
            }
        } catch (err) {
            await discard()
            throw err
        }
        return sandbox
    }
}

async function waitUntilReady(sandbox: { exec: (cmd: string[], timeoutMs?: number) => Promise<number> }, profile: SandboxProfile) {
    const timeoutMs = profile.readyTimeoutMs ?? 60_000
    const intervalMs = profile.readyIntervalMs ?? 500
    const startedAt = Date.now()
    while (Date.now() - startedAt < timeoutMs) {
        if ((await sandbox.exec(profile.readyCmd!, 10_000)) === 0) return
        await new Promise((r) => setTimeout(r, intervalMs))
    }
    throw new Error(`샌드박스 준비를 기다리다 시간이 초과됐다 (${profile.readyCmd!.join(' ')})`)
}
