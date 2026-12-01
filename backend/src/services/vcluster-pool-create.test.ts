import { describe, it, expect, vi, beforeEach } from 'vitest'
import { promisify } from 'node:util'

const { execMock } = vi.hoisted(() => ({ execMock: vi.fn() }))
vi.mock('node:child_process', () => ({ exec: execMock }))
vi.mock('node:fs/promises', () => ({ rm: vi.fn(async () => {}), readdir: vi.fn(async () => []) }))
vi.mock('node:fs', () => ({ mkdirSync: vi.fn() }))

type Cb = (err: Error | null, out?: unknown) => void

// 명령에 이 문자열이 들어 있으면 실패시키고, 나머지는 성공시킨다
function failOn(fragment: string) {
    execMock.mockImplementation((cmd: string, cb: Cb) => {
        if (cmd.includes(fragment)) cb(new Error(`failed: ${fragment}`))
        else cb(null, { stdout: '', stderr: '' })
    })
}

async function load() {
    vi.resetModules()
    return await import('./vcluster-pool.js')
}

describe('createVcluster 실패 처리', () => {
    beforeEach(() => {
        execMock.mockReset()
        delete process.env.VCLUSTER_READY_TIMEOUT_SEC
    })

    it('준비 대기가 실패하면 만들다 만 vcluster 를 지우고 오류를 그대로 던진다', async () => {
        failOn('condition=ready')
        const { createVcluster } = await load()

        await expect(createVcluster()).rejects.toThrow('condition=ready')

        const cmds: string[] = execMock.mock.calls.map((c) => c[0])
        const created = cmds.find((c) => c.startsWith('vcluster create '))!.match(/vcluster create (pool-[0-9a-f]+)/)![1]
        expect(cmds.some((c) => c.startsWith(`exec vcluster delete ${created} `))).toBe(true)
    })

    it('최초 생성 명령이 도중에 실패해도 그 ID 의 정리를 시도한다 (일부만 만들어진 자원이 남지 않게)', async () => {
        failOn('vcluster create ')
        const { createVcluster } = await load()

        await expect(createVcluster()).rejects.toThrow()

        const cmds: string[] = execMock.mock.calls.map((c) => c[0])
        const created = cmds.find((c) => c.startsWith('vcluster create '))!.match(/vcluster create (pool-[0-9a-f]+)/)![1]
        expect(cmds.some((c) => c.startsWith(`exec vcluster delete ${created} `))).toBe(true)
    })

    it('검증 도구는 다른 접두어로 만들어, 앱의 고아 정리(vcluster-pool-*)가 검증 중인 vcluster 를 지우지 않는다', async () => {
        failOn('condition=ready')
        const { createVcluster } = await load()

        await expect(createVcluster('verify')).rejects.toThrow()

        const cmds: string[] = execMock.mock.calls.map((c) => c[0])
        expect(cmds.find((c) => c.startsWith('vcluster create '))).toMatch(/^vcluster create verify-[0-9a-f]+ /)
    })

    it('vcluster delete 가 돌아오지 않아도 상한(120초) 뒤에 네임스페이스 삭제로 넘어간다', async () => {
        vi.useFakeTimers()
        try {
            execMock.mockImplementation((cmd: string, cb: Cb) => {
                if (cmd.includes('condition=ready')) cb(new Error('ready timeout'))
                else if (cmd.startsWith('exec vcluster delete ')) { /* 끝나지 않는다 */ }
                else cb(null, { stdout: '', stderr: '' })
            })
            const { createVcluster } = await load()

            const done = expect(createVcluster()).rejects.toThrow('ready timeout')
            await vi.advanceTimersByTimeAsync(120_000)
            await done

            expect(execMock.mock.calls.some((c) => (c[0] as string).startsWith('exec kubectl delete namespace vcluster-pool-'))).toBe(true)
        } finally {
            vi.useRealTimers()
        }
    })

    it('상한을 넘긴 삭제 명령은 프로세스를 죽이고 입출력을 끊어 호출자(검증 CLI)의 종료를 막지 않는다', async () => {
        vi.useFakeTimers()
        const child = { kill: vi.fn(), unref: vi.fn(), stdout: { destroy: vi.fn() }, stderr: { destroy: vi.fn() } }
        // 실제 exec 의 promisify 결과처럼 child 가 붙은 Promise 를 돌려준다
        ;(execMock as any)[promisify.custom] = (cmd: string) => {
            if (cmd.includes('condition=ready')) return Promise.reject(new Error('ready timeout'))
            if (cmd.startsWith('exec vcluster delete ')) return Object.assign(new Promise(() => {}), { child })
            return Promise.resolve({ stdout: '', stderr: '' })
        }
        try {
            const { createVcluster } = await load()

            const done = expect(createVcluster()).rejects.toThrow('ready timeout')
            await vi.advanceTimersByTimeAsync(120_000)
            await done

            expect(child.kill).toHaveBeenCalledWith('SIGKILL')
            expect(child.stdout.destroy).toHaveBeenCalled()
            expect(child.stderr.destroy).toHaveBeenCalled()
            expect(child.unref).toHaveBeenCalled()
        } finally {
            delete (execMock as any)[promisify.custom]
            vi.useRealTimers()
        }
    })

    it('vcluster delete 가 실패해도(이미 없음) 남은 네임스페이스는 kubectl 로 지운다', async () => {
        execMock.mockImplementation((cmd: string, cb: Cb) => {
            if (cmd.includes('condition=ready')) cb(new Error('ready timeout'))
            else if (cmd.startsWith('exec vcluster delete')) cb(new Error("couldn't find vcluster"))
            else cb(null, { stdout: '', stderr: '' })
        })
        const { createVcluster } = await load()

        await expect(createVcluster()).rejects.toThrow('ready timeout')

        const cmds: string[] = execMock.mock.calls.map((c) => c[0])
        const created = cmds.find((c) => c.startsWith('vcluster create '))!.match(/vcluster create (pool-[0-9a-f]+)/)![1]
        expect(cmds.some((c) => c.startsWith(`exec kubectl delete namespace vcluster-${created}`))).toBe(true)
    })

    it('정리 명령이 실패해도 원래 오류를 던진다', async () => {
        execMock.mockImplementation((cmd: string, cb: Cb) => {
            if (cmd.includes('condition=ready')) cb(new Error('ready timeout'))
            else if (cmd.startsWith('exec vcluster delete')) cb(new Error('delete failed'))
            else cb(null, { stdout: '', stderr: '' })
        })
        const { createVcluster } = await load()

        await expect(createVcluster()).rejects.toThrow('ready timeout')
    })

    it('준비 대기 시간은 VCLUSTER_READY_TIMEOUT_SEC 로 바꿀 수 있고 기본은 60초다', async () => {
        failOn('condition=ready')
        let { createVcluster } = await load()
        await expect(createVcluster()).rejects.toThrow()
        expect(execMock.mock.calls.map((c) => c[0]).find((c: string) => c.includes('condition=ready'))).toContain('--timeout=60s')

        execMock.mockReset()
        process.env.VCLUSTER_READY_TIMEOUT_SEC = '180'
        failOn('condition=ready')
        ;({ createVcluster } = await load())
        await expect(createVcluster()).rejects.toThrow()
        expect(execMock.mock.calls.map((c) => c[0]).find((c: string) => c.includes('condition=ready'))).toContain('--timeout=180s')
    })
})

describe('cleanupOrphanVclusters', () => {
    beforeEach(() => { execMock.mockReset() })

    it('앱이 만든 vcluster-pool-* 만 지우고, 검증 도구의 vcluster-verify-* 는 건드리지 않는다', async () => {
        execMock.mockImplementation((cmd: string, cb: Cb) => {
            if (cmd.startsWith('kubectl get ns')) cb(null, { stdout: 'default vcluster-pool-aaaa1111 vcluster-verify-bbbb2222', stderr: '' })
            else cb(null, { stdout: '', stderr: '' })
        })
        const { cleanupOrphanVclusters } = await load()

        await cleanupOrphanVclusters()

        const cmds: string[] = execMock.mock.calls.map((c) => c[0])
        expect(cmds.some((c) => c.includes('vcluster-pool-aaaa1111'))).toBe(true)
        expect(cmds.some((c) => c.includes('verify-bbbb2222'))).toBe(false)
    })
})
