// 손님 계정은 학습자가 보는 순위·명예의 전당·소식·팀 목표에서 빠진다 (docs/specs/spec_guest_account.md)
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { getLeaderboard } from './progress.js'
import { getWeeklyLeaderboard } from './xp.js'
import { getMonthlyLeaderboard } from './monthly-ranking.js'
import { getReport } from './report.js'
import { getTeamGoal } from './teamGoal.js'
import { getFeed } from './feed.js'
import { rankedLearner } from './learners.js'

const q = vi.mocked(db.query)
// 어떤 질의에도 행 없이 답한다. 날짜·달 질의만 값을 준다
const answer = (sql: unknown) => {
    const s = String(sql)
    if (/AS m\b/.test(s)) return [[{ m: '2026-12' }]]
    if (/AS today\b/.test(s)) return [[{ today: '2026-12-17' }]]
    if (/AS members\b/.test(s)) return [[{ members: 0 }]]
    return [[]]
}
const memberSqls = () => q.mock.calls.map((c) => String(c[0])).filter((s) => s.includes('member'))

describe('손님 계정 제외', () => {
    beforeEach(() => { q.mockReset(); q.mockImplementation(async (sql: any) => answer(sql) as any) })

    it('rankedLearner 는 일반 회원이면서 손님이 아닌 사람만 고른다', () => {
        expect(rankedLearner('u')).toBe("(u.role = 'member' AND u.is_guest = FALSE)")
    })

    it.each([
        ['누적 랭킹', () => getLeaderboard()],
        ['주간 랭킹', () => getWeeklyLeaderboard(1)],
        ['월간 순위·선물 자격', () => getMonthlyLeaderboard(1)],
        ['명예의 전당', () => getReport()],
        ['팀 공동 목표', () => getTeamGoal(1)],
        ['소식', () => getFeed(1, 'member', {})],
    ])('%s: 회원을 고르는 질의마다 손님을 뺀다', async (_name, run) => {
        await run()
        const sqls = memberSqls()
        expect(sqls.length).toBeGreaterThan(0)
        for (const s of sqls) expect(s).toContain('is_guest = FALSE')
    })
})
