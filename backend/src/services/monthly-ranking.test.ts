// 월간 종합 순위와 월간 상 (docs/specs/spec_monthly_ranking.md 수용 조건 1~4)
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { monthlyOf, rankMonthly, getMonthlyLeaderboard, MonthError, MONTHLY_THRESHOLD, type TimedRec } from './monthly-ranking.js'

let nextId = 1
// at 은 기본으로 id 순서와 같게 둔다 (동점 테스트에서 따로 바꾼다)
const rec = (questSetId: number, day: string, questCount = 4): TimedRec => ({ id: nextId, at: nextId++ * 1000, questSetId, day, questCount, hintFree: 0, solutionFree: 0 })
// n 번 완료(세트 번호 base 부터 서로 다른 세트, 문제 qc 개 = qc × 10 XP 씩)
const many = (n: number, day: string, base = 1000, qc = 4) => Array.from({ length: n }, (_, i) => rec(base + i, day, qc))

describe('monthlyOf', () => {
    beforeEach(() => { nextId = 1 })

    it('그 달의 완료만 세고, XP 는 그 완료가 그 시점에 늘린 만큼이다 (지난달에 처음 끝낸 세트를 다시 끝내면 복습 XP, 날이 이어지면 연속 보너스)', () => {
        const recs = [rec(1, '2026-10-31'), rec(1, '2026-11-01'), rec(2, '2026-11-15'), rec(3, '2026-12-01')]

        expect(monthlyOf(recs, '2026-11')).toMatchObject({ xp: 4 * 2 + 20 + 40, completions: 2 }) // 11-01: 복습 8 + 연속 2일 20, 11-15: 처음 40
        expect(monthlyOf(recs, '2026-10')).toMatchObject({ xp: 40, completions: 1 })
    })

    it('완료 수는 그 달에 끝낸 서로 다른 세트 수다: 같은 세트를 다시 끝내면 복습 XP 만 늘고 완료 수는 한 번만 센다 (누적 순위와 같은 단위, 2026-12-02 사용자 결정)', () => {
        const recs = Array.from({ length: 8 }, () => rec(1, '2026-11-02'))

        expect(monthlyOf(recs, '2026-11')).toMatchObject({ xp: 40 + 3 * 8 + 50, completions: 1 }) // 처음 40, 복습 3번 × 8, 하루 3세트 50
    })

    it('지난달에 끝낸 세트를 이번 달에 다시 끝내면 이번 달 완료 수에 한 번 든다', () => {
        const recs = [rec(1, '2026-10-31'), rec(1, '2026-11-01'), rec(1, '2026-11-02'), rec(2, '2026-11-03')]

        expect(monthlyOf(recs, '2026-11').completions).toBe(2)
    })
})

describe('rankMonthly', () => {
    beforeEach(() => { nextId = 1 })
    const members = [{ id: 1, name: '가' }, { id: 2, name: '나' }, { id: 3, name: '다' }, { id: 4, name: '라' }, { id: 5, name: '마' }]

    it(`자격(이달 서로 다른 세트 ${MONTHLY_THRESHOLD}개 이상)을 갖춘 사람 중 XP 1~3등만 상 순위를 받는다. XP 가 더 높은 무자격자는 상 순위에 들지 않는다`, () => {
        // 문제 수(qc)로 XP 를 다르게 한다: 처음 끝낸 세트 하나 = qc × 10 XP
        const byUser = new Map<number, TimedRec[]>([
            [1, many(29, '2026-11-10', 100, 20)], // 29회 × 200 = 5800 XP: XP 1등이지만 자격 없음
            [2, many(30, '2026-11-10', 200, 6)], // 1800
            [3, many(30, '2026-11-10', 300, 3)], // 30세트 × 30 = 900: 자격은 있지만 4등
            [4, many(30, '2026-11-10', 400, 5)], // 1500
            [5, many(30, '2026-11-10', 500, 4)], // 1200
        ])

        const list = rankMonthly(members, byUser, '2026-11')

        expect(list[0]).toMatchObject({ userName: '가', eligible: false, prizeRank: null })
        expect(list.filter((e) => e.prizeRank !== null).map((e) => [e.userName, e.prizeRank])).toEqual([['나', 1], ['라', 2], ['마', 3]])
        expect(list.find((e) => e.userName === '다')).toMatchObject({ completions: 30, eligible: true, prizeRank: null })
    })

    it('같은 세트를 여러 번 끝내 완료 기록이 30건이어도 서로 다른 세트가 30개 안 되면 자격이 없다', () => {
        const recs = [...many(29, '2026-11-10', 100), rec(100, '2026-11-12')] // 기록 30건, 서로 다른 세트 29개
        const [e] = rankMonthly([{ id: 1, name: '가' }], new Map([[1, recs]]), '2026-11')

        expect(e).toMatchObject({ completions: 29, eligible: false, prizeRank: null })
    })

    it('XP 가 같으면 그 점수에 먼저 닿은 사람(마지막으로 XP 가 늘어난 완료 시각이 이른 사람)이 앞선다. id 순서가 아니라 실제 시각으로 본다', () => {
        const a = many(30, '2026-11-20', 100) // id 가 작지만
        const b = many(30, '2026-11-05', 300) // id 가 크다
        const late = a.map((r, i) => ({ ...r, at: 2_000_000 + i }))
        const early = b.map((r, i) => ({ ...r, at: 1_000_000 + i }))
        const list = rankMonthly([{ id: 1, name: '가' }, { id: 2, name: '나' }], new Map([[1, late], [2, early]]), '2026-11')

        expect(list.map((e) => [e.userName, e.xp, e.prizeRank])).toEqual([['나', 1250, 1], ['가', 1250, 2]]) // 30세트 × 40 + 하루 3세트 50
    })

    it('한 사람 안에서 id 순서와 완료 시각이 엇갈려도 그 점수에 닿은 시각은 가장 늦은 XP 증가 시각이다', () => {
        // 가: 마지막 id 의 완료가 5일, 앞 id 의 완료가 20일 → 점수에 닿은 시각은 20일. 나: 10일에 닿음 → 나가 앞선다
        const a = many(30, '2026-11-05', 100).map((r, i) => ({ ...r, at: i === 0 ? 20_000_000 : 5_000_000 + i }))
        const b = many(30, '2026-11-10', 300).map((r, i) => ({ ...r, at: 10_000_000 + i }))
        const list = rankMonthly([{ id: 1, name: '가' }, { id: 2, name: '나' }], new Map([[1, a], [2, b]]), '2026-11')

        expect(list.map((e) => e.userName)).toEqual(['나', '가'])
    })

    it('XP 와 그 시각까지 같으면 이름순이다', () => {
        const same = (base: number) => many(30, '2026-11-05', base).map((r, i) => ({ ...r, at: 5_000 + i }))
        const list = rankMonthly([{ id: 1, name: '나' }, { id: 2, name: '가' }], new Map([[1, same(100)], [2, same(300)]]), '2026-11')

        expect(list.map((e) => e.userName)).toEqual(['가', '나'])
    })

    it('이달 XP 가 거의 없어도(이미 XP 를 다 받은 세트만 다시 끝냄) 서로 다른 세트 수로 자격을 갖고 상 후보가 된다', () => {
        const sets = Array.from({ length: 30 }, (_, i) => i + 1)
        const october = sets.flatMap((id) => [rec(id, '2026-10-01'), ...Array.from({ length: 5 }, () => rec(id, '2026-10-02'))]) // 지난달에 다시 끝내기 한도(3번)를 다 씀
        const thisMonth = sets.map((id) => rec(id, '2026-11-03'))
        const list = rankMonthly([{ id: 1, name: '가' }], new Map([[1, [...october, ...thisMonth]]]), '2026-11')

        expect(list).toEqual([expect.objectContaining({ userName: '가', xp: 50, completions: 30, eligible: true, prizeRank: 1 })]) // 복습 한도는 지난달에 다 썼고, 하루 3세트 50 만
    })

    it('그 달 완료가 없는 사람은 순위에 없다', () => {
        const list = rankMonthly(members, new Map([[1, [rec(1, '2026-10-30')]], [2, [rec(2, '2026-11-01')]]]), '2026-11')

        expect(list.map((e) => e.userName)).toEqual(['나'])
    })
})

describe('getMonthlyLeaderboard', () => {
    beforeEach(() => { vi.clearAllMocks(); nextId = 1 })
    const row = (id: number, user: number, set: number, day: string) => ({ id, user_id: user, quest_set_id: set, day, at: new Date(`${day}T00:00:00Z`).getTime() + id, quest_count: 4, hint_free_count: 0, solution_free_count: 0 })

    it('month 를 빼면 이번 달(한국 시간)이고, 회원만 한국 시간 날짜로 읽는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-11' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }, { id: 2, name: '나' }]] as any)
            .mockResolvedValueOnce([[row(1, 1, 1, '2026-11-02'), row(2, 2, 1, '2026-10-31'), row(3, 2, 2, '2026-11-03'), row(4, 2, 3, '2026-11-03')]] as any)

        const r = await getMonthlyLeaderboard(1)

        expect(r).toMatchObject({ month: '2026-11', label: '11월', threshold: MONTHLY_THRESHOLD, prizes: 3, final: false, current: '2026-11' })
        expect(r.entries.map((e) => [e.userName, e.xp, e.completions])).toEqual([['나', 80, 2], ['가', 40, 1]])
        expect(r.me).toMatchObject({ xp: 40, completions: 1, rank: 2, eligible: false, prizeRank: null })
        const sqls = vi.mocked(db.query).mock.calls.map((c) => String(c[0]))
        expect(sqls[0]).toContain('INTERVAL 9 HOUR')
        expect(sqls[1]).toMatch(/role = 'member'/)
        expect(sqls[2]).toContain('completed_at + INTERVAL 9 HOUR')
    })

    it('지난달을 고르면 final 이 true 이다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-12' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }]] as any)
            .mockResolvedValueOnce([[row(1, 1, 1, '2026-11-30')]] as any)

        const r = await getMonthlyLeaderboard(1, '2026-11')

        expect(r).toMatchObject({ month: '2026-11', final: true, current: '2026-12' })
        expect(r.entries).toHaveLength(1)
    })

    it('prevHasRecords: 서버 기준 이번 달의 바로 전 달에 회원 완료가 하나라도 있는지 (없으면 화면이 지난달 버튼을 숨긴다, 공개 전 달처럼)', async () => {
        const mock = (rows: any[]) => vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-12' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }]] as any)
            .mockResolvedValueOnce([rows] as any)

        mock([row(1, 1, 1, '2026-12-01')])
        expect((await getMonthlyLeaderboard(1)).prevHasRecords).toBe(false)
        mock([row(1, 1, 1, '2026-10-31'), row(2, 1, 2, '2026-12-01')]) // 두 달 전 기록은 상관없다
        expect((await getMonthlyLeaderboard(1)).prevHasRecords).toBe(false)
        mock([row(1, 1, 1, '2026-11-30'), row(2, 1, 2, '2026-12-01')])
        expect((await getMonthlyLeaderboard(1)).prevHasRecords).toBe(true)
        mock([row(1, 1, 1, '2026-11-30')])
        expect((await getMonthlyLeaderboard(1, '2026-11')).prevHasRecords).toBe(true) // 지난달을 볼 때도 이번 달 기준
    })

    it('1월에는 지난해 12월을 본다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2027-01' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }]] as any)
            .mockResolvedValueOnce([[row(1, 1, 1, '2026-12-31')]] as any)

        expect((await getMonthlyLeaderboard(1)).prevHasRecords).toBe(true)
    })

    it('month 형식이 틀리거나 미래 달이면 MonthError 다', async () => {
        await expect(getMonthlyLeaderboard(1, '2026-13')).rejects.toBeInstanceOf(MonthError)
        await expect(getMonthlyLeaderboard(1, '202611')).rejects.toBeInstanceOf(MonthError)
        vi.mocked(db.query).mockResolvedValueOnce([[{ m: '2026-11' }]] as any)
        await expect(getMonthlyLeaderboard(1, '2026-12')).rejects.toBeInstanceOf(MonthError)
    })

    it('관리자가 부르면 winners 에 이메일이 있고, 회원 응답에는 없다 (수용 조건 6)', async () => {
        const members = [{ id: 1, name: '가', email: 'ga@example.com' }, { id: 2, name: '나', email: 'na@example.com' }]
        const rows = Array.from({ length: MONTHLY_THRESHOLD }, (_, k) => row(k + 1, 1, k + 1, '2026-11-10'))
        const mock = () => vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-11' }]] as any)
            .mockResolvedValueOnce([members] as any)
            .mockResolvedValueOnce([rows] as any)

        mock()
        const admin = await getMonthlyLeaderboard(99, undefined, true)
        expect(admin.winners).toEqual([expect.objectContaining({ userName: '가', email: 'ga@example.com', prizeRank: 1 })])
        expect(admin.entries.every((e) => !('email' in e))).toBe(true) // 순위 줄에는 붙이지 않는다

        mock()
        const member = await getMonthlyLeaderboard(2)
        expect(member.winners).toHaveLength(1)
        expect(member.winners.every((e) => !('email' in e))).toBe(true)
        expect(JSON.stringify(member)).not.toContain('@example.com')
    })

    it('상위 20명만 내려 주고, 내가 그 밖이면 rank 는 null 이다', async () => {
        const members = Array.from({ length: 22 }, (_, i) => ({ id: i + 1, name: `m${String(i + 1).padStart(2, '0')}` }))
        // 1~21번은 세트 2개(80 XP), 22번(나)은 세트 1개(40 XP)
        const rows = members.flatMap((m, i) => i < 21 ? [row(i * 2 + 1, m.id, 1, '2026-11-10'), row(i * 2 + 2, m.id, 2, '2026-11-10')] : [row(100, m.id, 1, '2026-11-10')])
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-11' }]] as any)
            .mockResolvedValueOnce([members] as any)
            .mockResolvedValueOnce([rows] as any)

        const r = await getMonthlyLeaderboard(22)

        expect(r.entries).toHaveLength(20)
        expect(r.me).toMatchObject({ xp: 40, completions: 1, rank: null })
    })

    it('상 순위(winners)는 상위 20명 밖이어도 따로 내려 준다', async () => {
        // 1~20번: 세트 29개(문제 20개, 자격 없음, XP 높음), 21번: 30개(문제 1개, 자격 있음, XP 낮음)
        const members = Array.from({ length: 21 }, (_, i) => ({ id: i + 1, name: `m${String(i + 1).padStart(2, '0')}` }))
        let id = 1
        const rows = members.flatMap((m, i) => Array.from({ length: i < 20 ? 29 : 30 }, (_, k) => ({ ...row(id++, m.id, 1000 * (i + 1) + k, '2026-11-10'), quest_count: i < 20 ? 20 : 1 })))
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ m: '2026-11' }]] as any)
            .mockResolvedValueOnce([members] as any)
            .mockResolvedValueOnce([rows] as any)

        const r = await getMonthlyLeaderboard(1)

        expect(r.entries.some((e) => e.userName === 'm21')).toBe(false)
        expect(r.winners).toEqual([expect.objectContaining({ userName: 'm21', prizeRank: 1, eligible: true })])
    })
})
