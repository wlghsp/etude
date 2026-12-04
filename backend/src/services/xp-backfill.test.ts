// XP 2판 저장값 채우기 (docs/specs/spec_xp_rules_v2.md 수용 조건 2)
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn(async () => [{ affectedRows: 0 }]) } }))
import { db } from '../db.js'
import { fillXpColumns, scheduleXpFill } from './xp-backfill.js'

describe('fillXpColumns', () => {
    beforeEach(() => vi.clearAllMocks())

    it('빈 칸(NULL)인 완료만 실습 수·첫 시도 수를 채워 저장한다 (마이그레이션과 같은 방법)', async () => {
        await fillXpColumns()
        const sqls = vi.mocked(db.query).mock.calls.map((c) => String(c[0]).replace(/\s+/g, ' '))

        expect(sqls).toHaveLength(3)
        expect(sqls[0]).toMatch(/SET sc\.terminal_count = LEAST\(sc\.quest_count, \(SELECT COUNT\(\*\) FROM quest q WHERE q\.quest_set_id = sc\.quest_set_id AND q\.kind = 'terminal'\)\) WHERE sc\.terminal_count IS NULL/)
        expect(sqls[2]).toMatch(/SET sc\.choice_count = LEAST\(sc\.quest_count - COALESCE\(sc\.terminal_count, LEAST\(sc\.quest_count, \(SELECT COUNT\(\*\) FROM quest tq WHERE tq\.quest_set_id = sc\.quest_set_id AND tq\.kind = 'terminal'\)\)\), \(SELECT COUNT\(\*\) FROM quest cq WHERE cq\.quest_set_id = sc\.quest_set_id AND cq\.kind = 'choice'\)\) WHERE sc\.choice_count IS NULL AND sc\.terminal_count IS NOT NULL/)
        expect(sqls[1]).toMatch(/SET sc\.first_try_count = .*JSON_TABLE.*WHERE sc\.first_try_count IS NULL/)
    })

    it('하나가 실패해도 다른 하나는 실행하고, 실패를 false 로 알린다 (서버 시작은 막지 않는다)', async () => {
        vi.mocked(db.query).mockRejectedValueOnce(new Error('boom'))
        const err = vi.spyOn(console, 'error').mockImplementation(() => {})

        await expect(fillXpColumns()).resolves.toBe(false)
        expect(vi.mocked(db.query)).toHaveBeenCalledTimes(3)
        expect(err).toHaveBeenCalled()
    })

    it('실패하면 정해진 간격으로 다시 시도하고, 성공하면 멈춘다', async () => {
        vi.useFakeTimers()
        vi.spyOn(console, 'error').mockImplementation(() => {})
        vi.mocked(db.query).mockRejectedValueOnce(new Error('boom')) // 첫 시도의 첫 UPDATE 실패
        await scheduleXpFill(1000, 3)
        expect(vi.mocked(db.query)).toHaveBeenCalledTimes(3)

        await vi.advanceTimersByTimeAsync(1000) // 두 번째 시도: 성공
        expect(vi.mocked(db.query)).toHaveBeenCalledTimes(6)
        await vi.advanceTimersByTimeAsync(5000) // 더 시도하지 않는다
        expect(vi.mocked(db.query)).toHaveBeenCalledTimes(6)
        vi.useRealTimers()
    })
})
