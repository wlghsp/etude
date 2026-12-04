// 관리자 의심 신호 (docs/specs/spec_anti_cheat.md 4절, 수용 조건 8·9)
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn(async () => [[]]) } }))
import { db } from '../db.js'
import { isPaste, pasteRecorder, getCheatSignals } from './cheat-signals.js'

describe('isPaste', () => {
    it('30자 이상 한 덩어리는 붙여넣기, 한 글자·방향키·크기 조정은 아니다', () => {
        expect(isPaste('kubectl get pods -n default -o wide')).toBe(true)
        expect(isPaste('a')).toBe(false)
        expect(isPaste('\x1b[A')).toBe(false)
        expect(isPaste('x'.repeat(29))).toBe(false)
        expect(isPaste(JSON.stringify({ type: 'resize', cols: 120, rows: 40, padding: 'x'.repeat(40) }))).toBe(false)
    })
})

describe('pasteRecorder', () => {
    beforeEach(() => vi.clearAllMocks())

    it('붙여넣기를 글자 수만 남기고, 2초 안의 두 번째는 남기지 않는다', async () => {
        let now = 1000
        const rec = pasteRecorder({ userId: 7, questId: 5, questSetId: 3 }, () => now)
        rec('y'.repeat(40)); rec('a'); now += 1500; rec('z'.repeat(50)); now += 600; rec('w'.repeat(31))
        await new Promise((r) => setTimeout(r, 0))

        const calls = vi.mocked(db.query).mock.calls
        expect(calls).toHaveLength(2)
        expect(calls[0]![0]).toContain('INSERT INTO terminal_paste')
        expect(calls[0]![1]).toEqual([7, 5, 3, 40])
        expect(calls[1]![1]).toEqual([7, 5, 3, 31])
        expect(JSON.stringify(calls)).not.toContain('yyyy') // 입력 내용은 저장하지 않는다
    })

    it('기록이 실패해도 예외가 밖으로 나가지 않는다 (입력 전달을 막지 않음)', async () => {
        vi.mocked(db.query).mockRejectedValueOnce(new Error('db down'))
        const rec = pasteRecorder({ userId: 7, questId: 5, questSetId: 3 }, () => 0)
        expect(() => rec('q'.repeat(40))).not.toThrow()
        await new Promise((r) => setTimeout(r, 0))
    })
})

describe('getCheatSignals', () => {
    beforeEach(() => vi.clearAllMocks())

    it('최근 30일 member 의 신호를 세어 신호 많은 순으로 돌려준다 (문자열 숫자도 숫자로)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[
            { id: 2, name: '가', email: 'a@example.com', completions: '4', fast_completions: '1', pastes: '0', pastes_without_solution: '0' },
            { id: 3, name: '나', email: 'b@example.com', completions: '9', fast_completions: '3', pastes: '5', pastes_without_solution: '2' },
        ]] as any)

        const r = await getCheatSignals()

        const sql = vi.mocked(db.query).mock.calls[0]![0] as string
        expect(sql).toContain("role = 'member'")
        expect(sql).toContain('INTERVAL 30 DAY')
        expect(r.users.map((u) => u.userId)).toEqual([3, 2])
        expect(r.users[0]).toEqual({ userId: 3, name: '나', email: 'b@example.com', completions: 9, fastCompletions: 3, pastes: 5, pastesWithoutSolution: 2 })
    })
})

describe('터미널 입력 훅 (attachResizeHandler)', () => {
    it('훅이 실패해도 입력은 그대로 컨테이너로 가고, 크기 조정 메시지는 훅에 가지 않는다', async () => {
        const { EventEmitter } = await import('node:events')
        const { attachResizeHandler } = await import('./terminal.js')
        const socket: any = new EventEmitter(); socket.send = vi.fn()
        const stream: any = new EventEmitter(); stream.write = vi.fn()
        const resize = vi.fn(async () => {})
        const onInput = vi.fn(() => { throw new Error('boom') })
        attachResizeHandler(socket, stream, { resize }, onInput)

        socket.emit('message', Buffer.from('ls -la /var/log/nginx/access.log | tail -n 20'))
        socket.emit('message', Buffer.from(JSON.stringify({ type: 'resize', cols: 80, rows: 24 })))

        expect(stream.write).toHaveBeenCalledTimes(1)
        expect(String(stream.write.mock.calls[0][0])).toBe('ls -la /var/log/nginx/access.log | tail -n 20')
        expect(onInput).toHaveBeenCalledTimes(1)
        expect(resize).toHaveBeenCalledWith({ h: 24, w: 80 })
    })
})
