import Docker from 'dockerode'
import { pasteRecorder } from './cheat-signals.js'
import type { WebSocket } from 'ws'
import { getSandboxConfig } from './sandbox.js'
import { getSetupCmd } from './quest.js'
import { assignFromPool, releaseVcluster } from './vcluster-pool.js'
import { registerSession, removeSession } from './session-registry.js'
import { createSessionAccess, destroySessionAccess } from './k8s-session.js'
import { sandboxLimits, type SandboxClass } from './sandbox-limits.js'
import { privilegedSandboxHost, dindMirrorCmd, sandboxNetworkHost, netLabHost } from './sandbox-runtime.js'
import { installKubeconfig, waitForKubeApi } from './container-kubeconfig.js'
import { newOsSessionName, createOsSession, installOsCredentials, endOsSession, OS_SESSION_LABEL } from './openstack-session.js'
import type { TerminalTicketInfo } from './terminal-ticket.js'

async function waitForDocker(container: Docker.Container): Promise<void> {
    const exec = await container.exec({
        Cmd: ['sh', '-c', 'until test -S /var/run/docker.sock; do sleep 0.2; done'],
        AttachStdout: false,
        AttachStderr: false,
    })
    await exec.start({})
    await new Promise<void>((resolve, reject) => {
        const poll = setInterval(async () => {
            try {
                const info = await exec.inspect()
                if (!info.Running) {
                    clearInterval(poll)
                    resolve()
                }
            } catch (err) {
                // 준비 중 소켓이 닫혀 컨테이너가 삭제되면 inspect가 실패한다
                clearInterval(poll)
                reject(err)
            }
        }, 300)
    })
}

async function waitForSystemd(container: Docker.Container): Promise<void> {
    const exec = await container.exec({
        Cmd: ['sh', '-c', 'until systemctl is-system-running 2>/dev/null | grep -qE "running|degraded"; do sleep 0.3; done'],
        AttachStdout: false,
        AttachStderr: false,
    })
    await exec.start({})
    await new Promise<void>((resolve, reject) => {
        const poll = setInterval(async () => {
            try {
                const info = await exec.inspect()
                if (!info.Running) {
                    clearInterval(poll)
                    resolve()
                }
            } catch (err) {
                // 준비 중 소켓이 닫혀 컨테이너가 삭제되면 inspect가 실패한다
                clearInterval(poll)
                reject(err)
            }
        }, 300)
    })
}

/**
 * DB 의 setup_cmd 를 실행할 수 있는 형태로 다듬는다. 문자열 배열이 아니거나(예: ["sh","-c",null]) 비어 있으면 null (setup 없음).
 * 잘못된 데이터 한 줄 때문에 터미널이 시작되지 않는 일을 막는다. $NS 는 세션 네임스페이스로 바꾼다.
 */
export function normalizeSetupCmd(cmd: unknown, containerId?: string): string[] | null {
    if (!Array.isArray(cmd) || cmd.length === 0 || !cmd.every((s) => typeof s === 'string')) return null
    if (!containerId) return cmd as string[]
    const ns = `quest-${containerId.slice(0, 8)}`
    return (cmd as string[]).map((s) => s.replace(/\$NS/g, ns))
}

async function runSetupCmd(
  container: Docker.Container, 
  questId: number | null,
  containerId?: string
): Promise<void> {
    if (questId === null) return
    const raw = await getSetupCmd(questId)
    if (!raw) return
    const setupCmd = normalizeSetupCmd(raw, containerId)
    if (!setupCmd) { console.error(`[terminal] 문제 ${questId} 의 setup_cmd 가 올바르지 않아 건너뜁니다`, JSON.stringify(raw)); return }

    const exec = await container.exec({ Cmd: setupCmd, AttachStdout: true, AttachStderr: true })
    await new Promise<void>((resolve, reject) => {
        exec.start({ hijack: true, stdin: false }, (err: any, stream: any) => {
            if (err) return reject(err)
            stream.resume()
            stream.on('end', resolve)
            stream.on('error', reject)
        })
    })
}

export function attachResizeHandler(
  socket: WebSocket,
  stream: NodeJS.ReadWriteStream,
  resizeTarget: { resize: (opts: { h: number, w: number }) => Promise<void> },
  onInput?: (input: string) => void, // 입력 관찰 (붙여넣기 기록). 실패해도 입력 전달을 막지 않는다
) {
  stream.on('data', (chunk: Buffer) => socket.send(chunk))
  socket.on('message', (msg: Buffer) => {
    const str = msg.toString()
    if (str.startsWith('{') && str.includes('"type":"resize"')) {
      try {
        const { cols, rows } = JSON.parse(str)
        resizeTarget.resize({ h: rows, w: cols })
        return 
      } catch { /* JSON 파싱 실패 시 일반 입력으로 처리 */}
    }
    try { onInput?.(str) } catch { /* 관찰 실패는 무시 */ }
    stream.write(msg)
  })

}

// 핸들러가 만든 자원을 정리하는 함수. 핸들러는 자원을 만드는 즉시 등록해 두고,
// 준비 도중 실패하거나 소켓이 닫혀도 handleTerminal이 이것 하나로 정리한다.
interface TerminalCtx {
  closed: boolean
  cleanup: () => Promise<void>
  // 자원을 받는 즉시 정리 방법을 등록한다. 이미 소켓이 닫혔다면 그 자원을 바로 정리하고 준비를 중단한다.
  track: (cleanup: () => Promise<void>) => void
}

interface PreparedTerminal {
  containerId: string
  stream: NodeJS.ReadWriteStream
  resizeTarget: { resize: (opts: { h: number, w: number }) => Promise<void> }
}

const OPEN = 1

// stop이 실패해도(이미 종료됨, 시작 실패) 삭제는 시도한다.
async function removeContainer(container: Docker.Container): Promise<void> {
  await container.stop().catch(() => {})
  // v: dind 컨테이너가 만드는 익명 볼륨(/var/lib/docker)까지 지운다. 안 지우면 세션마다 하나씩 쌓여 디스크가 찬다.
  await container.remove({ v: true }).catch(() => {})
}

// 정리 책임은 이 함수의 close handler 한 곳에만 둔다. 세션 종료 API는 없다.
export async function handleTerminal(
    socket: WebSocket,
    docker: Docker,
    info: TerminalTicketInfo,
) {
    const { sandboxType, questId, userId, questSetId } = info
    const ctx: TerminalCtx = {
        closed: false,
        cleanup: async () => {},
        track(cleanup) {
            ctx.cleanup = cleanup
            if (ctx.closed) {
                cleanup().catch(() => {})
                throw new Error('socket closed during setup')
            }
        },
    }

    // 준비가 오래 걸리거나 멈춰도 소켓이 닫히면 그 시점까지 만든 자원을 바로 정리하도록 먼저 등록한다.
    let registeredId: string | null = null
    socket.on('close', () => {
        ctx.closed = true
        if (registeredId) removeSession(registeredId)
        ctx.cleanup().catch(() => {})
    })

    try {
        const config = await getSandboxConfig(sandboxType)

        let prepared: PreparedTerminal
        if (sandboxType === 'linux-systemd') {
            prepared = await handleSystemdTerminal(docker, config, questId, ctx)
        } else if (sandboxType === 'docker' || sandboxType === 'docker-persistent') {
            prepared = await handleDockerTerminal(docker, config, questId, ctx)
        } else if (sandboxType === 'k8s-isolated') {
            prepared = await handleK8sIsolatedTerminal(docker, questId, ctx)
        } else if (sandboxType === 'k8s') {
            prepared = await handleK8sTerminal(docker, config, questId, ctx)
        } else if (sandboxType === 'openstack') {
            prepared = await handleOpenstackTerminal(docker, config, questId, ctx)
        } else if (sandboxType === 'linux-net') {
            prepared = await handleDefaultTerminal(docker, config, questId, ctx, netLabHost())
        } else if (sandboxType === 'linux-kafka') {
            prepared = await handleDefaultTerminal(docker, config, questId, ctx, sandboxNetworkHost(), 'kafka')
        } else if (sandboxType === 'linux-nosql') {
            prepared = await handleDefaultTerminal(docker, config, questId, ctx, sandboxNetworkHost(), 'nosql')
        } else if (sandboxType === 'linux-rabbitmq') {
            prepared = await handleDefaultTerminal(docker, config, questId, ctx, sandboxNetworkHost(), 'rabbitmq')
        } else {
            prepared = await handleDefaultTerminal(docker, config, questId, ctx)
        }

        // 준비하는 동안 소켓이 닫혔다면 등록하지 않는다. close 시점 이후에 만들어진 자원이 있을 수 있어 한 번 더 정리한다.
        if (socket.readyState !== OPEN) {
            await ctx.cleanup()
            return
        }

        registerSession(prepared.containerId, { userId, questSetId, sandboxType })
        registeredId = prepared.containerId
        socket.send(JSON.stringify({ type: 'connected', containerId: prepared.containerId }))
        attachResizeHandler(socket, prepared.stream, prepared.resizeTarget, pasteRecorder({ userId, questId, questSetId })) // 붙여넣기 신호 (docs/specs/spec_anti_cheat.md 4절)
    } catch (err) {
        console.error('terminal error:', err)
        await ctx.cleanup().catch(() => {})
        socket.close()
    }
}

// host: 네트워크·권한. 기본은 실습 네트워크(SANDBOX_NETWORK), linux-net 은 netLabHost(). limits: 자원 등급(linux-kafka 는 kafka, linux-nosql 은 nosql, linux-rabbitmq 는 rabbitmq)
async function handleDefaultTerminal(docker: Docker, config: { image: string, binds: string[] | null }, questId: number | null, ctx: TerminalCtx, host: object = sandboxNetworkHost(), limits: SandboxClass = 'default'): Promise<PreparedTerminal> {
  const container = await docker.createContainer({
    Env: SANDBOX_ENV,
    Image: config.image,
    Labels: { etude: 'sandbox'},
    HostConfig: { Binds: config.binds ?? [], ...sandboxLimits(limits), ...host },
    Cmd: ['/bin/bash'],
    AttachStdin: true,
    AttachStdout: true,
    AttachStderr: true,
    OpenStdin: true,
    Tty: true,
  })
  ctx.track(() => removeContainer(container))

  const stream = await container.attach({
    stream: true,
    stdin: true,
    stdout: true,
    stderr: true,
    hijack: true,
  })

  await container.start()
  await runSetupCmd(container, questId)

  return { containerId: container.id, stream, resizeTarget: container }
}

async function handleDockerTerminal(
  docker: Docker,
  config: { image: string, binds: string[] | null },
  questId: number | null,
  ctx: TerminalCtx,
): Promise<PreparedTerminal> {
  const { binds: isoBinds, ...isoHost } = privilegedSandboxHost('dind')
  const mirror = dindMirrorCmd() // Docker Hub 한도(429)를 피하려고 안쪽 도커가 미러를 쓰게 한다 (없으면 빈 배열)
  const container = await docker.createContainer({
    Env: SANDBOX_ENV,
    Image: config.image,
    ...(mirror.length > 0 ? { Cmd: mirror } : {}),
    Labels: { etude: 'sandbox'},
    OpenStdin: false, Tty: false,
    AttachStdin: false, AttachStdout: false, AttachStderr: false,
    HostConfig: { Binds: [...(config.binds ?? []), ...isoBinds], ...isoHost, ...sandboxLimits('dind'), ...sandboxNetworkHost() },
  })
  ctx.track(() => removeContainer(container))
  await container.start()
  await waitForDocker(container)

  await runSetupCmd(container, questId)

  const exec = await container.exec({
    Cmd: ['/bin/sh'],
    AttachStdin: true, AttachStdout: true, AttachStderr: true, Tty: true,
  })
  const stream = await exec.start({ hijack: true, stdin: true, Tty: true })

  return { containerId: container.id, stream, resizeTarget: exec }
}

async function handleSystemdTerminal(docker: Docker, config: { image: string, binds: string[] | null }, questId: number | null, ctx: TerminalCtx): Promise<PreparedTerminal> {
  const { binds: isoBinds, ...isoHost } = privilegedSandboxHost('systemd')
  const container = await docker.createContainer({
    Env: SANDBOX_ENV,
    Image: config.image,
    Labels: { etude: 'sandbox' },
    OpenStdin: false, Tty: false,
    AttachStdin: false, AttachStdout: false, AttachStderr: false,
    HostConfig: {
      ...isoHost,
      Binds: [...(config.binds ?? []), ...isoBinds],
      ...sandboxLimits('systemd'),
      ...sandboxNetworkHost(),
    } as Docker.ContainerCreateOptions['HostConfig'],
  })
  ctx.track(() => removeContainer(container))
  await container.start()
  await waitForSystemd(container)

  await runSetupCmd(container, questId)

  const exec = await container.exec({
    Cmd: ['/bin/bash'],
    AttachStdin: true, AttachStdout: true, AttachStderr: true, Tty: true,
  })
  const stream = await exec.start({ hijack: true, stdin: true, Tty: true })

  return { containerId: container.id, stream, resizeTarget: exec }
}

// k8s 샌드박스. 학습자에게 관리자 kubeconfig를 주지 않는다: DB의 binds(관리자 kubeconfig 마운트)는 무시하고,
// 세션마다 자기 네임스페이스 안에서만 쓸 수 있는 제한 kubeconfig를 만들어 주입한다 (k8s-session.ts).
// 컨테이너에 LANG 이 없으면 로캘이 ASCII 라서, bash(readline)가 한글의 UTF-8 바이트를 Meta 키 입력으로 해석해
// "(arg: 1)" 같은 숫자 인자 모드로 빠지고 입력이 깨진다. 모든 샌드박스 컨테이너에 UTF-8 로캘을 준다.
export const SANDBOX_ENV = ['LANG=C.UTF-8']

// kubectl 별칭 k 와 자동완성을 기본으로 준다 (CKA 시험 환경과 같은 기본값). 자동완성 스크립트는 bash-completion 의 함수를 쓰므로 먼저 불러온다. 셸이 시작되기 전에 ~/.bashrc 를 만들고 그 셸을 exec 해야 첫 셸에 적용된다.
// 프롬프트 직전에 커서 위치를 물어 줄 중간이면 줄을 바꾼다: jsonpath 출력처럼 끝에 줄바꿈이 없는 명령 뒤에도 프롬프트가 출력에 붙지 않는다 (피드백 #12).
export const K8S_BASHRC = [
  'alias k=kubectl',
  'source /usr/share/bash-completion/bash_completion',
  'source <(kubectl completion bash)',
  'complete -o default -F __start_kubectl k',
  "__etude_nl() { local c; printf '\\e[6n' >/dev/tty; IFS=';' read -rsdR -t 1 _ c </dev/tty; [ \"${c:-1}\" -gt 1 ] && echo; }",
  'PROMPT_COMMAND=__etude_nl',
].join('\n')

export const K8S_SHELL_CMD = [
  '/bin/bash',
  '-c',
  `cat > /root/.bashrc <<'ETUDE_RC'\n${K8S_BASHRC}\nETUDE_RC\nexec /bin/bash`,
]

async function handleK8sTerminal(docker: Docker, config: { image: string, binds: string[] | null }, questId: number | null, ctx: TerminalCtx): Promise<PreparedTerminal> {
  const container = await docker.createContainer({
    Env: SANDBOX_ENV,
    Image: config.image,
    Labels: { etude: 'sandbox'},
    HostConfig: {
      NetworkMode: process.env.K3D_NETWORK ?? 'k3d-etude',
      ...sandboxLimits('k8s'),
    },
    Cmd: K8S_SHELL_CMD,
    AttachStdin: true,
    AttachStdout: true,
    AttachStderr: true,
    OpenStdin: true,
    Tty: true,
  })
  const ns = `quest-${container.id.slice(0, 8)}`
  // 권한 삭제 → 컨테이너 삭제 순서. 권한 삭제가 일부만 만들어진 상태에서도 안전하다.
  ctx.track(async () => {
    await destroySessionAccess(ns).catch(() => {})
    await removeContainer(container)
  })

  const stream = await container.attach({
    stream: true,
    stdin: true,
    stdout: true,
    stderr: true,
    hijack: true,
  })

  await container.start()

  await installKubeconfig(container, await createSessionAccess(ns))
  await runSetupCmd(container, questId, container.id)

  return { containerId: container.id, stream, resizeTarget: container }
}


async function handleK8sIsolatedTerminal(docker: Docker, questId: number | null, ctx: TerminalCtx): Promise<PreparedTerminal> {
  const vcluster = await assignFromPool()
  ctx.track(() => releaseVcluster(vcluster))

  const container = await docker.createContainer({
    Env: SANDBOX_ENV,
    Image: 'etude-k8s',
    Labels: { etude: 'sandbox' },
    HostConfig: {
      Binds: [`${vcluster.kubeconfigPath}:/root/.kube/config:ro`],
      NetworkMode: process.env.K3D_NETWORK ?? 'k3d-etude',
      ...sandboxLimits('k8s'),
    },
    Cmd: K8S_SHELL_CMD,
    AttachStdin: true, AttachStdout: true, AttachStderr: true,
    OpenStdin: true, Tty: true,
  })
  ctx.track(async () => {
    await releaseVcluster(vcluster)
    await removeContainer(container)
  })

  const stream = await container.attach({ stream: true, stdin: true, stdout: true, stderr: true, hijack: true })

  await container.start()
  // 풀이 비어 그 자리에서 만든 vcluster 는 API 가 잠깐 연결을 거부한다. 응답할 때까지 기다린 뒤 setup 을 실행한다
  if (!(await waitForKubeApi(container))) console.error(`[k8s-isolated] vcluster ${vcluster.id} API 가 응답하지 않아 그대로 진행한다`)
  await runSetupCmd(container, questId, container.id)

  return { containerId: container.id, stream, resizeTarget: container }
}

// OpenStack 실습 (docs/specs/spec_openstack_lab.md 4절). 세션마다 프로젝트·사용자를 받아(자기 프로젝트 권한만) 자격 파일로 넣는다.
// 정리는 발급 전에 먼저 등록한다: 컨테이너 중지 → 프로젝트 정리(delete) → 컨테이너 삭제 (endOsSession).
async function handleOpenstackTerminal(docker: Docker, config: { image: string, binds: string[] | null }, questId: number | null, ctx: TerminalCtx): Promise<PreparedTerminal> {
  const name = newOsSessionName('s')
  let container: Docker.Container | null = null
  const cleanup = () => endOsSession(name, container)
  ctx.track(cleanup)

  let creds
  try {
    creds = await createOsSession(name)
  } catch (err) {
    console.error(`[openstack] ${err instanceof Error ? err.message : err}`)
    throw new Error('OpenStack 실습 환경이 준비되지 않았습니다')
  }
  // 발급을 기다리는 동안 소켓이 닫혔다면 컨테이너를 만들지 않는다. 닫힐 때의 delete 가 발급과 엇갈렸을 수 있어 여기서 한 번 더 정리한다
  ctx.track(cleanup)

  container = await docker.createContainer({
    Env: [...SANDBOX_ENV, 'OS_CLOUD=etude'],
    Image: config.image,
    Labels: { etude: 'sandbox', [OS_SESSION_LABEL]: name },
    HostConfig: { Binds: config.binds ?? [], ...sandboxLimits('default'), ...sandboxNetworkHost() },
    Cmd: ['/bin/bash'],
    AttachStdin: true,
    AttachStdout: true,
    AttachStderr: true,
    OpenStdin: true,
    Tty: true,
  })
  // 컨테이너를 만드는 동안 소켓이 닫혔다면 여기서 컨테이너까지 정리하고 준비를 멈춘다
  ctx.track(cleanup)

  const stream = await container.attach({ stream: true, stdin: true, stdout: true, stderr: true, hijack: true })
  await container.start()
  await installOsCredentials(container, creds)
  await runSetupCmd(container, questId)

  return { containerId: container.id, stream, resizeTarget: container }
}
