import { describe, it, expect, vi } from 'vitest'
import { waitForKubeApi } from './container-kubeconfig.js'

// 컨테이너 안 명령의 종료 코드를 정해 둔 가짜 컨테이너
function fakeContainer(exitCode: number) {
    const cmds: string[][] = []
    const container = {
        exec: vi.fn(async (o: { Cmd: string[] }) => {
            cmds.push(o.Cmd)
            return { start: vi.fn(async () => ({})), inspect: vi.fn(async () => ({ Running: false, ExitCode: exitCode })) }
        }),
    }
    return { container: container as any, cmds }
}

describe('waitForKubeApi', () => {
    it('컨테이너 안에서 API 가 응답할 때까지 readyz 를 되풀이해 묻는다 (vcluster 직후에는 NodePort 가 잠깐 연결을 거부한다)', async () => {
        const { container, cmds } = fakeContainer(0)

        await expect(waitForKubeApi(container, 30)).resolves.toBe(true)

        const script = cmds[0].join(' ')
        expect(script).toContain('kubectl get --raw=/readyz')
        // 시도 횟수가 아니라 전체 마감 시각(30초)으로 끝내고, 요청 하나가 멈춰도 남은 시간 안에 끊는다
        expect(script).toContain('end=$(( $(date +%s) + 30 ))')
    })

    it('끝내 응답이 없으면 false 를 돌려준다 (호출한 쪽이 실패로 볼지 정한다)', async () => {
        const { container } = fakeContainer(1)

        await expect(waitForKubeApi(container, 30)).resolves.toBe(false)
    })

    it('시작 직후 종료 코드가 아직 없는 조회(Running=false, ExitCode=null)를 성공으로 보지 않고 종료 코드를 기다린다', async () => {
        const inspect = vi.fn()
            .mockResolvedValueOnce({ Running: false, ExitCode: null })
            .mockResolvedValueOnce({ Running: false, ExitCode: 1 })
        const container = { exec: vi.fn(async () => ({ start: vi.fn(async () => ({})), inspect })) } as any

        await expect(waitForKubeApi(container, 30)).resolves.toBe(false)
        expect(inspect).toHaveBeenCalledTimes(2)
    })

    it('요청마다 남은 시간만 주고, 남은 시간이 없으면 더 묻지 않는다 (마감 하나로 끝낸다)', async () => {
        const { container, cmds } = fakeContainer(0)

        await waitForKubeApi(container, 30)

        const script = cmds[0].join(' ')
        expect(script).toContain('left=$(( end - $(date +%s) ))')
        expect(script).toContain('timeout "$t" kubectl get --raw=/readyz --request-timeout="$t"s')
    })

    it('Docker 요청 자체가 멈춰도 함수에 들어온 때부터 마감(초)에 false 로 끝낸다', async () => {
        vi.useFakeTimers()
        try {
            const container = { exec: vi.fn(() => new Promise(() => {})) } as any

            const result = waitForKubeApi(container, 30)
            await vi.advanceTimersByTimeAsync(29_999)
            let settled = false
            void result.then(() => { settled = true })
            await vi.advanceTimersByTimeAsync(0)
            expect(settled).toBe(false)
            await vi.advanceTimersByTimeAsync(1)

            await expect(result).resolves.toBe(false)
        } finally {
            vi.useRealTimers()
        }
    })
})
