import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { EventEmitter } from 'node:events'
import { PassThrough } from 'node:stream'

vi.mock('./sandbox.js', () => ({
    getSandboxConfig: vi.fn(async () => ({ image: 'ubuntu', binds: null, persistent: true })),
}))
vi.mock('./quest.js', () => ({ getSetupCmd: vi.fn(async () => null) }))
vi.mock('./k8s-session.js', () => ({
    createSessionAccess: vi.fn(async () => 'apiVersion: v1\nkind: Config\n# limited-learner-kubeconfig\n'),
    destroySessionAccess: vi.fn(async () => {}),
}))
vi.mock('./openstack-session.js', () => ({
    newOsSessionName: vi.fn(() => 'etude-s-abcdef12'),
    createOsSession: vi.fn(async () => ({ cloudsYaml: 'clouds: OSPASS', openrc: "export OS_PASSWORD='OSPASS'" })),
    installOsCredentials: vi.fn(async () => {}),
    endOsSession: vi.fn(async () => {}),
    OS_SESSION_LABEL: 'etude.os-session',
}))
vi.mock('./vcluster-pool.js', () => ({
    assignFromPool: vi.fn(async () => ({ id: 'pool-1', kubeconfigPath: '/tmp/pool-1-kubeconfig.yaml' })),
    releaseVcluster: vi.fn(async () => {}),
}))

import { handleTerminal, normalizeSetupCmd } from './terminal.js'
import { getSession } from './session-registry.js'
import { getSandboxConfig } from './sandbox.js'
import { sandboxLimits } from './sandbox-limits.js'
import { createSessionAccess, destroySessionAccess } from './k8s-session.js'
import { assignFromPool, releaseVcluster } from './vcluster-pool.js'
import { createOsSession, installOsCredentials, endOsSession } from './openstack-session.js'

const info = { userId: 7, questId: 101, questSetId: 11, sandboxType: 'docker-persistent' }

function fakeSocket(readyState = 1) {
    const socket = new EventEmitter() as EventEmitter & { send: any; close: any; readyState: number }
    socket.readyState = readyState
    socket.send = vi.fn()
    socket.close = vi.fn()
    return socket
}

function fakeDocker(id = 'c1', opts: { failStart?: boolean, failStop?: boolean, startGate?: Promise<void>, createGate?: Promise<void> } = {}) {
    const stream = new PassThrough()
    const container = {
        id,
        start: vi.fn(async () => { await opts.startGate; if (opts.failStart) throw new Error('start failed') }),
        stop: vi.fn(async () => { if (opts.failStop) throw new Error('not running') }),
        remove: vi.fn(async () => {}),
        attach: vi.fn(async () => stream),
        exec: vi.fn(async () => ({
            start: vi.fn(async () => stream),
            inspect: vi.fn(async () => ({ Running: false, ExitCode: 0 })),
            resize: vi.fn(),
        })),
    }
    const docker = { createContainer: vi.fn(async () => { await opts.createGate; return container }) }
    return { docker: docker as any, container }
}

// 정리는 비동기(stop → remove)라 마이크로태스크가 비워질 때까지 기다린다
const flush = () => new Promise((r) => setTimeout(r, 0))

describe('handleTerminal', () => {
    beforeEach(() => vi.clearAllMocks())

    it('connected를 보내기 전에 세션 레지스트리에 등록한다', async () => {
        const socket = fakeSocket()
        const { docker } = fakeDocker('c-reg')
        let registeredAtConnected: unknown
        socket.send.mockImplementation((msg: unknown) => {
            if (typeof msg === 'string' && msg.includes('"connected"')) registeredAtConnected = getSession('c-reg')
        })

        await handleTerminal(socket as any, docker, info)

        expect(registeredAtConnected).toEqual({ userId: 7, questSetId: 11, sandboxType: 'docker-persistent' })
    })

    it('WebSocket이 닫히면 persistent 컨테이너도 중지·삭제하고 레지스트리에서 제거한다', async () => {
        const socket = fakeSocket()
        const { docker, container } = fakeDocker('c-close')
        await handleTerminal(socket as any, docker, info)

        socket.emit('close')
        await flush()

        expect(getSession('c-close')).toBeUndefined()
        expect(container.stop).toHaveBeenCalled()
        expect(container.remove).toHaveBeenCalled()
    })

    it('k8s-isolated는 close 시 vcluster도 반환한다', async () => {
        const socket = fakeSocket()
        const { docker, container } = fakeDocker('c-k8s')
        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s-isolated' })

        socket.emit('close')
        await flush()

        expect(releaseVcluster).toHaveBeenCalledWith({ id: 'pool-1', kubeconfigPath: '/tmp/pool-1-kubeconfig.yaml' })
        expect(container.remove).toHaveBeenCalled()
    })

    it('컨테이너 시작에 실패하면 등록하지 않고 만든 컨테이너를 정리한 뒤 소켓을 닫는다', async () => {
        const socket = fakeSocket()
        const { docker, container } = fakeDocker('c-fail', { failStart: true })

        await handleTerminal(socket as any, docker, info)
        await flush()

        expect(getSession('c-fail')).toBeUndefined()
        expect(container.remove).toHaveBeenCalled()
        expect(socket.close).toHaveBeenCalled()
        expect(socket.send).not.toHaveBeenCalled()
    })

    it('준비 도중 소켓이 이미 닫혔으면 등록하지 않고 컨테이너를 정리한다', async () => {
        const socket = fakeSocket(3) // CLOSED
        const { docker, container } = fakeDocker('c-late')

        await handleTerminal(socket as any, docker, info)
        await flush()

        expect(getSession('c-late')).toBeUndefined()
        expect(container.remove).toHaveBeenCalled()
        expect(socket.send).not.toHaveBeenCalled()
    })

    it('stop이 실패해도(이미 종료·시작 실패) 컨테이너를 삭제한다', async () => {
        const socket = fakeSocket()
        const { docker, container } = fakeDocker('c-stopfail', { failStop: true })
        await handleTerminal(socket as any, docker, info)

        socket.emit('close')
        await flush()

        expect(container.remove).toHaveBeenCalled()
    })

    it('준비가 끝나기 전에 소켓이 닫히면 그 시점에 만들어진 컨테이너를 바로 정리하고, 준비가 끝나도 등록하지 않는다', async () => {
        const socket = fakeSocket()
        let openGate!: () => void
        const startGate = new Promise<void>((r) => { openGate = r })
        const { docker, container } = fakeDocker('c-hang', { startGate })

        const pending = handleTerminal(socket as any, docker, info)
        await flush() // createContainer까지 진행되고 start에서 멈춘 상태

        socket.readyState = 3
        socket.emit('close')
        await flush()
        expect(container.remove).toHaveBeenCalled() // 준비가 끝나기를 기다리지 않는다

        openGate()
        await pending
        expect(getSession('c-hang')).toBeUndefined()
        expect(socket.send).not.toHaveBeenCalled()
    })

    it('컨테이너 생성 응답 전에 소켓이 닫히면, 늦게 만들어진 컨테이너를 바로 정리하고 준비를 중단한다', async () => {
        const socket = fakeSocket()
        let openGate!: () => void
        const createGate = new Promise<void>((r) => { openGate = r })
        const { docker, container } = fakeDocker('c-late-create', { createGate })

        const pending = handleTerminal(socket as any, docker, info)
        await flush()
        socket.readyState = 3
        socket.emit('close')
        await flush()

        openGate()
        await pending
        await flush()

        expect(container.remove).toHaveBeenCalled()
        expect(container.start).not.toHaveBeenCalled()
        expect(getSession('c-late-create')).toBeUndefined()
    })

    it('vcluster 할당 응답 전에 소켓이 닫히면, 늦게 할당된 vcluster를 반환하고 컨테이너를 만들지 않는다', async () => {
        const socket = fakeSocket()
        let openGate!: () => void
        const gate = new Promise<void>((r) => { openGate = r })
        vi.mocked(assignFromPool).mockImplementationOnce(async () => {
            await gate
            return { id: 'pool-late', kubeconfigPath: '/tmp/pool-late-kubeconfig.yaml' }
        })
        const { docker } = fakeDocker('c-late-pool')

        const pending = handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s-isolated' })
        await flush()
        socket.readyState = 3
        socket.emit('close')
        await flush()

        openGate()
        await pending

        expect(releaseVcluster).toHaveBeenCalledWith({ id: 'pool-late', kubeconfigPath: '/tmp/pool-late-kubeconfig.yaml' })
        expect(docker.createContainer).not.toHaveBeenCalled()
    })
})

describe('k8s 세션 (제한 권한)', () => {
    function k8sDocker() {
        const events: string[] = []
        const execs: Array<{ Cmd: string[]; Env?: string[] }> = []
        const container = {
            id: 'abcdef1234567890',
            start: vi.fn(async () => { events.push('start') }),
            attach: vi.fn(async () => new PassThrough()),
            stop: vi.fn(async () => { events.push('stop') }),
            remove: vi.fn(async () => { events.push('remove') }),
            exec: vi.fn(async (o: { Cmd: string[]; Env?: string[] }) => {
                execs.push(o)
                events.push(`exec:${o.Cmd[0]}`)
                return {
                    start: vi.fn(async () => ({ resume() {} })),
                    inspect: vi.fn(async () => ({ Running: false, ExitCode: 0 })),
                    resize: vi.fn(),
                }
            }),
        }
        const docker = { createContainer: vi.fn(async () => container) } as any
        return { docker, container, events, execs }
    }

    // 세션 레지스트리는 모듈 전역이라, 테스트가 끝날 때 열어 둔 소켓을 닫아 등록을 해제한다 (같은 컨테이너 ID를 재사용하므로)
    const sockets: Array<ReturnType<typeof fakeSocket>> = []
    const openSocket = () => { const s = fakeSocket(); sockets.push(s); return s }
    afterEach(() => { sockets.splice(0).forEach((s) => s.emit('close')) })

    beforeEach(() => {
        vi.clearAllMocks()
        vi.mocked(getSandboxConfig).mockResolvedValue({ image: 'etude-k8s', binds: ['/home/u/.kube/config-etude:/root/.kube/config:ro'], persistent: false })
    })

    it('DB의 binds에 관리자 kubeconfig 마운트가 있어도 무시하고 바인드 없이 컨테이너를 만든다', async () => {
        const { docker } = k8sDocker()

        await handleTerminal(openSocket() as any, docker, { ...info, sandboxType: 'k8s' })

        const opts = docker.createContainer.mock.calls[0][0]
        expect(opts.HostConfig.Binds ?? []).toEqual([])
        expect(JSON.stringify(opts)).not.toContain('.kube')
    })

    it('k8s 셸은 시작 전에 ~/.bashrc 에 kubectl 별칭 k 와 자동완성을 만들고 그 셸을 exec 한다', async () => {
        const { docker } = k8sDocker()

        await handleTerminal(openSocket() as any, docker, { ...info, sandboxType: 'k8s' })

        const cmd: string[] = docker.createContainer.mock.calls[0][0].Cmd
        expect(cmd.slice(0, 2)).toEqual(['/bin/bash', '-c'])
        expect(cmd[2]).toContain('alias k=kubectl')
        expect(cmd[2]).toContain('kubectl completion bash')
        expect(cmd[2]).toContain('-F __start_kubectl k')
        expect(cmd[2].endsWith('exec /bin/bash')).toBe(true)
    })

    it('k8s 셸은 kubectl 자동완성보다 먼저 bash-completion 을 불러온다 (자동완성 스크립트가 _get_comp_words_by_ref 를 쓴다)', async () => {
        const { docker } = k8sDocker()

        await handleTerminal(openSocket() as any, docker, { ...info, sandboxType: 'k8s' })

        const script: string = docker.createContainer.mock.calls[0][0].Cmd[2]
        const bashCompletion = script.indexOf('/usr/share/bash-completion/bash_completion')
        expect(bashCompletion).toBeGreaterThanOrEqual(0)
        expect(bashCompletion).toBeLessThan(script.indexOf('kubectl completion bash'))
    })

    it('컨테이너 ID로 정한 네임스페이스의 제한 권한을 만들고 kubeconfig를 컨테이너에 주입한 뒤에 connected를 보낸다', async () => {
        const { docker, execs } = k8sDocker()
        const socket = openSocket()
        const order: string[] = []
        vi.mocked(createSessionAccess).mockImplementationOnce(async () => { order.push('access'); return 'LIMITED-KUBECONFIG' })
        socket.send.mockImplementation((m: string) => order.push(`send:${JSON.parse(m).type}`))

        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s' })

        expect(createSessionAccess).toHaveBeenCalledWith('quest-abcdef12')
        const install = execs.find((e) => e.Env?.some((v) => v.startsWith('KUBECONFIG_B64=')))
        expect(install).toBeDefined()
        const b64 = install!.Env!.find((v) => v.startsWith('KUBECONFIG_B64='))!.slice('KUBECONFIG_B64='.length)
        expect(Buffer.from(b64, 'base64').toString()).toBe('LIMITED-KUBECONFIG')
        expect(install!.Cmd.join(' ')).toContain('/root/.kube/config')
        expect(order).toEqual(['access', 'send:connected'])
    })

    it('세션 종료 시 제한 권한과 네임스페이스를 지운 뒤 컨테이너를 삭제한다', async () => {
        const { docker, events } = k8sDocker()
        const socket = openSocket()
        vi.mocked(destroySessionAccess).mockImplementationOnce(async () => { events.push('destroy-access') })
        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s' })
        events.length = 0

        socket.emit('close')
        await vi.waitFor(() => expect(events).toContain('remove'))

        expect(destroySessionAccess).toHaveBeenCalledWith('quest-abcdef12')
        expect(events.indexOf('destroy-access')).toBeLessThan(events.indexOf('stop'))
    })

    it('정리 중 권한 삭제가 실패해도 컨테이너는 삭제한다', async () => {
        const { docker, container } = k8sDocker()
        const socket = openSocket()
        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s' })
        vi.mocked(destroySessionAccess).mockRejectedValueOnce(new Error('cluster unreachable'))

        socket.emit('close')
        await vi.waitFor(() => expect(container.remove).toHaveBeenCalled())
    })

    it('제한 권한을 만들지 못하면 연결하지 않고 만든 자원을 정리한 뒤 소켓을 닫는다', async () => {
        const { docker, container } = k8sDocker()
        const socket = openSocket()
        vi.mocked(createSessionAccess).mockRejectedValueOnce(new Error('token failed'))

        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s' })

        expect(socket.send).not.toHaveBeenCalled()
        expect(socket.close).toHaveBeenCalled()
        expect(destroySessionAccess).toHaveBeenCalledWith('quest-abcdef12') // 일부만 만들어졌을 수 있어 정리한다
        expect(container.remove).toHaveBeenCalled()
    })

    it('kubeconfig 주입 명령이 실패하면(종료 코드 비정상) 연결하지 않는다', async () => {
        const { docker, container } = k8sDocker()
        const socket = openSocket()
        container.exec.mockImplementation(async () => ({
            start: vi.fn(async () => ({ resume() {} })),
            inspect: vi.fn(async () => ({ Running: false, ExitCode: 1 })),
            resize: vi.fn(),
        }) as any)

        await handleTerminal(socket as any, docker, { ...info, sandboxType: 'k8s' })

        expect(socket.send).not.toHaveBeenCalled()
        expect(socket.close).toHaveBeenCalled()
    })
})

describe('샌드박스 자원 상한', () => {
    const limitsOf = (docker: any) => docker.createContainer.mock.calls[0][0].HostConfig
    const sockets: Array<ReturnType<typeof fakeSocket>> = []
    afterEach(() => { sockets.splice(0).forEach((s) => s.emit('close')) })

    beforeEach(() => {
        vi.clearAllMocks()
        vi.mocked(getSandboxConfig).mockResolvedValue({ image: 'ubuntu', binds: null, persistent: false })
    })

    async function connect(sandboxType: string) {
        const socket = fakeSocket()
        sockets.push(socket)
        const { docker } = fakeDocker(`limit-${sandboxType}`)
        await handleTerminal(socket as any, docker, { ...info, sandboxType })
        return docker
    }

    it('모든 샌드박스 컨테이너에 UTF-8 로캘(LANG)을 준다 (없으면 한글 입력이 readline 에서 깨진다)', async () => {
        for (const type of ['linux', 'linux-ssh', 'docker', 'docker-persistent', 'linux-systemd', 'k8s', 'k8s-isolated']) {
            const docker = await connect(type)

            expect(docker.createContainer.mock.calls[0][0].Env, type).toContain('LANG=C.UTF-8')
        }
    })

    it('기본 샌드박스(linux)에 메모리·CPU·프로세스 상한을 건다', async () => {
        const host = limitsOf(await connect('linux'))

        expect(host.Memory).toBeGreaterThan(0)
        expect(host.NanoCpus).toBeGreaterThan(0)
        expect(host.PidsLimit).toBeGreaterThan(0)
        expect(host.MemorySwap).toBe(host.Memory)
    })

    it('docker, docker-persistent는 dind 상한을 건다 (Privileged여도 자원은 제한한다)', async () => {
        for (const type of ['docker', 'docker-persistent']) {
            vi.clearAllMocks()
            const host = limitsOf(await connect(type))

            expect(host.Privileged).toBe(true)
            expect(host.Memory).toBe(sandboxLimits('dind').Memory)
            expect(host.PidsLimit).toBe(sandboxLimits('dind').PidsLimit)
        }
    })

    it('SANDBOX_NETWORK가 있으면 linux·docker·systemd 컨테이너를 그 네트워크로, k8s 계열은 K3D_NETWORK 그대로 만든다', async () => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        vi.stubEnv('K3D_NETWORK', 'k3d-test')
        try {
            for (const type of ['linux', 'linux-ssh', 'docker', 'docker-persistent', 'linux-systemd']) {
                vi.clearAllMocks()
                expect(limitsOf(await connect(type)).NetworkMode, type).toBe('etude-sandbox')
            }
            for (const type of ['k8s', 'k8s-isolated']) {
                vi.clearAllMocks()
                expect(limitsOf(await connect(type)).NetworkMode, type).toBe('k3d-test')
            }
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('SANDBOX_NETWORK가 없으면 linux 컨테이너의 네트워크를 정하지 않는다 (기본 bridge)', async () => {
        vi.stubEnv('SANDBOX_NETWORK', '')
        try {
            expect(limitsOf(await connect('linux')).NetworkMode).toBeUndefined()
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('linux-net 은 SANDBOX_NETWORK 가 있어도 네트워크 없이(none) NET_ADMIN 만 더하고 기본 상한·etude=sandbox 라벨로 만든다', async () => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        try {
            const docker = await connect('linux-net')
            const opts = docker.createContainer.mock.calls[0][0]

            expect(opts.HostConfig.NetworkMode).toBe('none')
            expect(opts.HostConfig.CapAdd).toEqual(['NET_ADMIN'])
            expect(opts.HostConfig.Privileged).toBeUndefined()
            expect(opts.HostConfig.Memory).toBe(sandboxLimits('default').Memory)
            expect(opts.Labels).toEqual({ etude: 'sandbox' })
            expect(opts.Cmd).toEqual(['/bin/bash'])
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('linux-kafka 는 기본 실습 네트워크에 kafka 상한으로, 권한을 더하지 않고 만든다 (docs/specs/spec_kafka_sandbox.md)', async () => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        try {
            const docker = await connect('linux-kafka')
            const opts = docker.createContainer.mock.calls[0][0]

            expect(opts.HostConfig.NetworkMode).toBe('etude-sandbox')
            expect(opts.HostConfig.Memory).toBe(sandboxLimits('kafka').Memory)
            expect(opts.HostConfig.PidsLimit).toBe(sandboxLimits('kafka').PidsLimit)
            expect(opts.HostConfig.CapAdd).toBeUndefined()
            expect(opts.HostConfig.Privileged).toBeUndefined()
            expect(opts.Labels).toEqual({ etude: 'sandbox' })
            expect(opts.Cmd).toEqual(['/bin/bash'])
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('linux-ai 는 기본 실습 네트워크에 기본 상한으로, 권한을 더하지 않고 만든다 (docs/specs/spec_ai_category.md)', async () => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        try {
            const docker = await connect('linux-ai')
            const opts = docker.createContainer.mock.calls[0][0]

            expect(opts.HostConfig.NetworkMode).toBe('etude-sandbox')
            expect(opts.HostConfig.Memory).toBe(sandboxLimits('default').Memory)
            expect(opts.HostConfig.PidsLimit).toBe(sandboxLimits('default').PidsLimit)
            expect(opts.HostConfig.CapAdd).toBeUndefined()
            expect(opts.HostConfig.Privileged).toBeUndefined()
            expect(opts.Labels).toEqual({ etude: 'sandbox' })
            expect(opts.Cmd).toEqual(['/bin/bash'])
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it.each([
        ['linux-comm', 'default'],
        ['linux-nosql', 'nosql'],
    ] as const)('%s 는 기본 실습 네트워크에 %s 상한으로, 권한을 더하지 않고 만든다 (docs/specs/spec_comm_nosql_sandbox.md)', async (type, cls) => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        try {
            const docker = await connect(type)
            const opts = docker.createContainer.mock.calls[0][0]

            expect(opts.HostConfig.NetworkMode).toBe('etude-sandbox')
            expect(opts.HostConfig.Memory).toBe(sandboxLimits(cls).Memory)
            expect(opts.HostConfig.PidsLimit).toBe(sandboxLimits(cls).PidsLimit)
            expect(opts.HostConfig.CapAdd).toBeUndefined()
            expect(opts.HostConfig.Privileged).toBeUndefined()
            expect(opts.Labels).toEqual({ etude: 'sandbox' })
            expect(opts.Cmd).toEqual(['/bin/bash'])
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('linux-rabbitmq 는 기본 실습 네트워크에 rabbitmq 상한으로, 권한을 더하지 않고 만든다 (docs/specs/spec_rabbitmq_sandbox.md)', async () => {
        vi.stubEnv('SANDBOX_NETWORK', 'etude-sandbox')
        try {
            const docker = await connect('linux-rabbitmq')
            const opts = docker.createContainer.mock.calls[0][0]

            expect(opts.HostConfig.NetworkMode).toBe('etude-sandbox')
            expect(opts.HostConfig.Memory).toBe(sandboxLimits('rabbitmq').Memory)
            expect(opts.HostConfig.PidsLimit).toBe(sandboxLimits('rabbitmq').PidsLimit)
            expect(opts.HostConfig.CapAdd).toBeUndefined()
            expect(opts.HostConfig.Privileged).toBeUndefined()
            expect(opts.HostConfig.PortBindings).toBeUndefined()
            expect(opts.Labels).toEqual({ etude: 'sandbox' })
            expect(opts.Cmd).toEqual(['/bin/bash'])
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('linux-systemd는 systemd 상한을 건다', async () => {
        const host = limitsOf(await connect('linux-systemd'))

        expect(host.Memory).toBe(sandboxLimits('systemd').Memory)
        expect(host.PidsLimit).toBe(sandboxLimits('systemd').PidsLimit)
    })

    it('SANDBOX_RUNTIME이 있으면 docker·systemd 컨테이너를 Privileged 없이 그 런타임으로 만든다', async () => {
        vi.stubEnv('SANDBOX_RUNTIME', 'sysbox-runc')
        try {
            for (const type of ['docker', 'docker-persistent', 'linux-systemd']) {
                vi.clearAllMocks()
                const host = limitsOf(await connect(type))

                expect(host.Runtime).toBe('sysbox-runc')
                expect(host.Privileged).toBeUndefined()
                expect(host.CgroupnsMode).toBeUndefined()
                expect(host.Binds).not.toContain('/sys/fs/cgroup:/sys/fs/cgroup:rw')
            }
        } finally {
            vi.unstubAllEnvs()
        }
    })

    it('k8s 학습자 컨테이너에는 k8s 상한을 건다 (helm이 기본 상한에서는 메모리 부족으로 죽는다)', async () => {
        const host = limitsOf(await connect('k8s'))

        expect(host.Memory).toBe(sandboxLimits('k8s').Memory)
    })
})


describe('normalizeSetupCmd — 잘못된 setup_cmd 로 터미널이 죽지 않게', () => {
    it('문자열 배열이면 그대로 돌려주고, $NS 는 세션 네임스페이스로 바꾼다', () => {
        expect(normalizeSetupCmd(['sh', '-c', 'kubectl get pods -n $NS'], 'abcd1234ffff')).toEqual(['sh', '-c', 'kubectl get pods -n quest-abcd1234'])
        expect(normalizeSetupCmd(['sh', '-c', 'echo hi'])).toEqual(['sh', '-c', 'echo hi'])
    })

    it('null 요소가 든 배열(["sh","-c",null])이나 배열이 아닌 값, 빈 배열은 null (setup 없음으로 본다)', () => {
        expect(normalizeSetupCmd(['sh', '-c', null])).toBeNull()
        expect(normalizeSetupCmd(['sh', 1 as any])).toBeNull()
        expect(normalizeSetupCmd('echo hi')).toBeNull()
        expect(normalizeSetupCmd([])).toBeNull()
        expect(normalizeSetupCmd(null)).toBeNull()
    })
})

// 명세: docs/specs/spec_openstack_lab.md 4절, 수용 조건 5
describe('openstack 샌드박스', () => {
    const sockets: Array<ReturnType<typeof fakeSocket>> = []
    const openSocket = () => { const s = fakeSocket(); sockets.push(s); return s }
    afterEach(() => { sockets.splice(0).forEach((s) => s.emit('close')) })
    const osInfo = { ...info, sandboxType: 'openstack' }

    beforeEach(() => {
        vi.clearAllMocks()
        vi.mocked(getSandboxConfig).mockResolvedValue({ image: 'etude-openstack-client', binds: null, persistent: false })
    })

    it('정리를 먼저 등록하므로, 세션 발급이 실패하면 컨테이너를 만들지 않고 delete 를 부른 뒤 소켓을 닫는다', async () => {
        const { docker } = fakeDocker('os1')
        const socket = openSocket()
        vi.mocked(createOsSession).mockRejectedValueOnce(new Error('timeout'))

        await handleTerminal(socket as any, docker, osInfo)

        expect(docker.createContainer).not.toHaveBeenCalled()
        expect(endOsSession).toHaveBeenCalledWith('etude-s-abcdef12', null)
        expect(socket.send).not.toHaveBeenCalled()
        expect(socket.close).toHaveBeenCalled()
    })

    it('컨테이너는 실습망·기본 상한·세션 라벨·OS_CLOUD=etude 로 만들고, Env·Cmd 에 비밀번호가 없다', async () => {
        const { docker } = fakeDocker('os2')
        const prev = process.env.SANDBOX_NETWORK
        process.env.SANDBOX_NETWORK = 'etude-sandbox'
        try {
            await handleTerminal(openSocket() as any, docker, osInfo)
        } finally {
            if (prev === undefined) delete process.env.SANDBOX_NETWORK; else process.env.SANDBOX_NETWORK = prev
        }
        const opts = docker.createContainer.mock.calls[0][0]
        expect(opts.Image).toBe('etude-openstack-client')
        expect(opts.Labels).toEqual({ etude: 'sandbox', 'etude.os-session': 'etude-s-abcdef12' })
        expect(opts.Env).toContain('OS_CLOUD=etude')
        expect(opts.Env).toContain('LANG=C.UTF-8')
        expect(opts.HostConfig.NetworkMode).toBe('etude-sandbox')
        expect(opts.HostConfig).toMatchObject(sandboxLimits('default'))
        expect(JSON.stringify(opts)).not.toContain('OSPASS')
    })

    it('발급 → 컨테이너 시작 → 자격 파일 주입 뒤에 connected 를 보낸다', async () => {
        const { docker, container } = fakeDocker('os3')
        const socket = openSocket()
        const order: string[] = []
        vi.mocked(createOsSession).mockImplementationOnce(async () => { order.push('create'); return { cloudsYaml: 'c', openrc: 'o' } })
        container.start.mockImplementationOnce(async () => { order.push('start') })
        vi.mocked(installOsCredentials).mockImplementationOnce(async () => { order.push('install') })
        socket.send.mockImplementation((m: string) => order.push(`send:${JSON.parse(m).type}`))

        await handleTerminal(socket as any, docker, osInfo)

        expect(createOsSession).toHaveBeenCalledWith('etude-s-abcdef12')
        expect(installOsCredentials).toHaveBeenCalledWith(container, { cloudsYaml: 'c', openrc: 'o' })
        expect(order).toEqual(['create', 'start', 'install', 'send:connected'])
    })

    it('소켓이 닫히면 세션 이름과 컨테이너로 종료 정리를 부른다 (중지 → delete → 삭제는 endOsSession 이 한다)', async () => {
        const { docker, container } = fakeDocker('os4')
        const socket = openSocket()
        await handleTerminal(socket as any, docker, osInfo)

        socket.emit('close')
        await flush()

        expect(endOsSession).toHaveBeenCalledWith('etude-s-abcdef12', container)
    })

    it('발급 응답 전에 소켓이 닫히면, 늦게 끝난 발급 뒤에 컨테이너를 만들지 않거나 만든 컨테이너까지 정리한다', async () => {
        const { docker, container } = fakeDocker('os5')
        const socket = openSocket()
        let release!: () => void
        const gate = new Promise<void>((r) => { release = r })
        vi.mocked(createOsSession).mockImplementationOnce(async () => { await gate; return { cloudsYaml: 'c', openrc: 'o' } })

        const run = handleTerminal(socket as any, docker, osInfo)
        await flush()
        socket.emit('close')
        release()
        await run

        expect(socket.send).not.toHaveBeenCalled()
        expect(docker.createContainer).not.toHaveBeenCalled()
        // 닫힐 때 한 번, 늦게 끝난 발급 뒤에 다시 (닫힐 때의 delete 가 발급과 엇갈렸을 수 있다). delete 는 여러 번 불러도 안전하다
        const calls = vi.mocked(endOsSession).mock.calls
        expect(calls.length).toBeGreaterThanOrEqual(2)
        expect(calls.every((c) => c[0] === 'etude-s-abcdef12' && c[1] === null)).toBe(true)
        void container
    })

    for (const step of ['createContainer', 'start', 'install'] as const) {
        it(`준비 중 ${step} 가 실패하면 연결하지 않고, 만든 컨테이너까지 넘겨 종료 정리를 부른다`, async () => {
            const { docker, container } = fakeDocker(`os-${step}`)
            const socket = openSocket()
            if (step === 'createContainer') docker.createContainer.mockRejectedValueOnce(new Error('create failed'))
            if (step === 'start') container.start.mockRejectedValueOnce(new Error('start failed'))
            if (step === 'install') vi.mocked(installOsCredentials).mockRejectedValueOnce(new Error('write failed'))

            await handleTerminal(socket as any, docker, osInfo)

            expect(socket.send).not.toHaveBeenCalled()
            expect(socket.close).toHaveBeenCalled()
            expect(endOsSession).toHaveBeenCalledWith('etude-s-abcdef12', step === 'createContainer' ? null : container)
        })
    }
})
