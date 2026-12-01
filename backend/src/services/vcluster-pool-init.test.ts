import { describe, it, expect, vi, beforeEach } from 'vitest'

// 모듈 수준 pool을 테스트마다 새로 쓰려고 매번 모듈을 다시 읽는다. cleanup이 쓰는 외부 명령·파일 접근은 대체한다.
const cmds = vi.hoisted(() => [] as string[])
vi.mock('node:child_process', () => ({
    exec: (cmd: string, cb: (err: Error | null, out?: unknown) => void) => { cmds.push(cmd); cb(null, { stdout: '', stderr: '' }) },
}))
vi.mock('node:fs/promises', () => ({ rm: vi.fn(async () => {}), readdir: vi.fn(async () => []) }))
vi.mock('node:fs', () => ({ mkdirSync: vi.fn() }))

const v = (id: string) => ({ id, kubeconfigPath: `/k/${id}-kubeconfig.yaml` })

async function load() {
    vi.resetModules()
    return await import('./vcluster-pool.js')
}

describe('fillPool 채우기와 재시도', () => {
    beforeEach(() => { vi.spyOn(console, 'error').mockImplementation(() => {}) })

    it('모두 성공하면 POOL_SIZE만큼 채운다', async () => {
        const { fillPool, getPoolSize } = await load()
        let n = 0

        await fillPool(async () => v(`pool-${++n}`))

        expect(getPoolSize()).toBe(2)
    })

    it('처음 동시 생성에서 하나가 실패해도(helm 내려받기 경쟁) 한 번 더 시도해 pool을 채우고 예외 없이 끝난다', async () => {
        const { fillPool, getPoolSize } = await load()
        let calls = 0
        const create = vi.fn(async () => {
            calls++
            if (calls === 2) throw new Error('fork/exec /root/.vcluster/bin/helm: permission denied')
            return v(`pool-${calls}`)
        })

        await expect(fillPool(create)).resolves.toBeUndefined()

        expect(create).toHaveBeenCalledTimes(3) // 동시 2개 + 실패분 재시도 1개
        expect(getPoolSize()).toBe(2)
    })

    it('계속 실패해도 예외를 던지지 않고(프로세스를 죽이지 않고) 실패를 로그로 남긴다', async () => {
        const { fillPool, getPoolSize } = await load()
        const create = vi.fn(async () => { throw new Error('vcluster unavailable') })

        await expect(fillPool(create)).resolves.toBeUndefined()

        expect(getPoolSize()).toBe(0) // pool이 비어도 assignFromPool이 요청 시 생성으로 대체한다
        expect(console.error).toHaveBeenCalled()
    })

    it('실패한 개수만큼만 재시도한다', async () => {
        const { fillPool } = await load()
        let calls = 0
        const create = vi.fn(async () => { calls++; return v(`pool-${calls}`) })

        await fillPool(create)

        expect(create).toHaveBeenCalledTimes(2) // 모두 성공하면 재시도 없음
    })
})

// 서버를 먼저 열고 pool 은 뒤에서 채운다 (2026-12-01: 기동 때 pool 을 기다리느라 배포마다 API 가 2분 끊겼다).
// 고아 정리는 서버를 열기 전에 따로 하므로, 뒤에서 도는 채우기는 정리를 하지 않는다 (그사이 요청으로 만든 vcluster 를 지우지 않게).
describe('fillPool', () => {
    beforeEach(() => { vi.spyOn(console, 'error').mockImplementation(() => {}); cmds.length = 0 })

    it('고아 정리 명령을 실행하지 않고 POOL_SIZE 만큼 채운다', async () => {
        const { fillPool, getPoolSize } = await load()
        let n = 0

        await fillPool(async () => v(`pool-${++n}`))

        expect(getPoolSize()).toBe(2)
        expect(cmds.some((c) => c.includes('kubectl get ns'))).toBe(false)
    })

    it('이미 찬 만큼은 만들지 않는다', async () => {
        const { fillPool, getPoolSize } = await load()
        let n = 0
        const create = vi.fn(async () => v(`pool-${++n}`))

        await fillPool(create)
        await fillPool(create)

        expect(create).toHaveBeenCalledTimes(2)
        expect(getPoolSize()).toBe(2)
    })

    it('계속 실패해도 예외를 던지지 않는다 (뒤에서 돌다 프로세스를 죽이지 않게)', async () => {
        const { fillPool } = await load()

        await expect(fillPool(async () => { throw new Error('vcluster unavailable') })).resolves.toBeUndefined()
    })
})

// 리뷰 반영 (2026-12-01): 첫 생성 줄 세우기, 만드는 중인 것도 자리로 세기, 종료 때 멈추기, 동기 예외
describe('fillPool 동시성과 종료', () => {
    beforeEach(() => { vi.spyOn(console, 'error').mockImplementation(() => {}) })

    it('첫 생성이 성공하기 전에는 생성을 한 번에 하나만 돌린다 (helm 내려받기 경쟁 방지)', async () => {
        const { fillPool } = await load()
        let running = 0, maxRunning = 0, n = 0
        const create = async () => {
            running++; maxRunning = Math.max(maxRunning, running)
            await new Promise((r) => setTimeout(r, 5))
            running--
            return v(`pool-${++n}`)
        }

        await fillPool(create)

        expect(maxRunning).toBe(1)
    })

    it('채우기가 겹쳐도 만드는 중인 것을 세어 POOL_SIZE 를 넘기지 않는다', async () => {
        const { fillPool, getPoolSize } = await load()
        let n = 0
        const create = vi.fn(async () => { await new Promise((r) => setTimeout(r, 5)); return v(`pool-${++n}`) })

        await Promise.all([fillPool(create), fillPool(create)])

        expect(create).toHaveBeenCalledTimes(2)
        expect(getPoolSize()).toBe(2)
    })

    it('생성 함수가 동기 예외를 던져도 거부하지 않는다', async () => {
        const { fillPool } = await load()
        const create = () => { throw new Error('sync boom') }

        await expect(fillPool(create as never)).resolves.toBeUndefined()
    })

    it('종료가 시작되면 새로 채우지 않고, 그 뒤 완성된 것은 pool 에 넣지 않는다', async () => {
        const { fillPool, stopPool, getPoolSize } = await load()
        let release!: () => void
        const gate = new Promise<void>((r) => { release = r })
        let n = 0
        const create = vi.fn(async () => { await gate; return v(`pool-${++n}`) })

        const filling = fillPool(create)
        await vi.waitFor(() => expect(create).toHaveBeenCalledTimes(1)) // 첫 생성이 시작된 뒤 종료한다
        await stopPool(0)
        release()
        await filling
        await fillPool(create)

        expect(getPoolSize()).toBe(0)
        expect(create).toHaveBeenCalledTimes(1) // 종료 뒤 fillPool 은 아무것도 만들지 않는다
        expect(cmds.some((c) => c.includes('pool-1'))).toBe(true) // 종료 뒤 완성된 것은 지운다 (vcluster·네임스페이스 삭제 명령)
    })
})

describe('assignFromPool 과 기동 직후', () => {
    beforeEach(() => { vi.spyOn(console, 'error').mockImplementation(() => {}) })

    it('첫 pool 생성이 진행 중이면 뒤에 줄 서서 새로 만들지 않고 그 결과를 받는다', async () => {
        const { fillPool, assignFromPool } = await load()
        let release!: () => void
        const gate = new Promise<void>((r) => { release = r })
        let n = 0
        const create = vi.fn(async () => { if (n === 0) await gate; return v(`pool-${++n}`) })

        const filling = fillPool(create)
        await vi.waitFor(() => expect(create).toHaveBeenCalledTimes(1))
        const assigning = assignFromPool(create)
        release()
        const got = await assigning
        await filling

        expect(got.id).toBe('pool-1')
    })

    it('종료가 시작되면 요청 시 생성도 새로 시작하지 않는다', async () => {
        const { stopPool, assignFromPool } = await load()
        const create = vi.fn(async () => v('pool-x'))

        await stopPool(0)

        await expect(assignFromPool(create)).rejects.toThrow('pool 종료 중')
        expect(create).not.toHaveBeenCalled()
    })
})
