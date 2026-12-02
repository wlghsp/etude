import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { buildGoals, getGoals, type GoalsInput } from './goals.js'

const base: GoalsInput = { todaySets: 0, todayQuests: 0, todayReviews: 0, todayHintFree: 0, todayTerminal: 0, todayFirstTry: 0, totalCompleted: 0, monthCount: 0, hoursLeft: 9, daysLeft: 1, monthLabel: '10월', today: '2026-12-02' }
const goal = (g: ReturnType<typeof buildGoals>, key: string) => g.today.goals.find((x) => x.key === key)

describe('buildGoals', () => {
    // 회전 목록에서 그날 고른 두 목표 (sets 는 매일)
    const rotating = (date: string, extra: Partial<GoalsInput> = { totalCompleted: 3 }) =>
        buildGoals({ ...base, ...extra, today: date }).today.goals.map((g) => g.key)

    it('세트 1개 끝내기는 매일 맨 앞에 있고, 오늘의 목표는 늘 3개다', () => {
        for (let d = 1; d <= 20; d++) {
            const date = `2026-12-${String(d).padStart(2, '0')}`
            for (const totalCompleted of [0, 3]) {
                const keys = rotating(date, { totalCompleted })
                expect(keys).toHaveLength(3)
                expect(keys[0]).toBe('sets')
                expect(new Set(keys).size).toBe(3)
            }
        }
    })

    it('같은 날에는 같은 목표, 이웃한 날에는 다른 쌍이 나온다', () => {
        expect(rotating('2026-12-02')).toEqual(rotating('2026-12-02'))
        for (let d = 1; d < 20; d++) {
            const a = rotating(`2026-12-${String(d).padStart(2, '0')}`)
            const b = rotating(`2026-12-${String(d + 1).padStart(2, '0')}`)
            expect(a).not.toEqual(b)
        }
    })

    it('10일 동안 서로 다른 쌍 10개가 한 번씩 나오고 다섯 목표가 모두 쓰인다', () => {
        const pairs = new Set<string>()
        const used = new Set<string>()
        for (let d = 1; d <= 10; d++) {
            const keys = rotating(`2026-12-${String(d).padStart(2, '0')}`)
            pairs.add([...keys.slice(1)].sort().join('+'))
            keys.slice(1).forEach((k) => used.add(k))
        }
        expect(pairs.size).toBe(10)
        expect([...used].sort()).toEqual(['first_try', 'hint_free', 'quests', 'review', 'terminal'])
    })

    it('달이 바뀌어도 회전은 끊기지 않는다 (11월 30일과 12월 1일은 다른 쌍)', () => {
        expect(rotating('2026-11-30')).not.toEqual(rotating('2026-12-01'))
    })

    it('완료 기록이 없는 사람에게는 복습 대신 오늘 쌍에 없는 목표가 나온다', () => {
        const reviewDays = Array.from({ length: 10 }, (_, i) => `2026-12-${String(i + 1).padStart(2, '0')}`)
            .filter((date) => rotating(date).includes('review'))
        expect(reviewDays).toHaveLength(4)
        for (const date of reviewDays) {
            const withHistory = rotating(date, { totalCompleted: 3 })
            const fresh = rotating(date, { totalCompleted: 0 })
            expect(fresh).not.toContain('review')
            expect(fresh.slice(1)).toContain(withHistory.slice(1).find((k) => k !== 'review'))
        }
    })

    it('각 목표의 진행도는 오늘 합계이고 목표 값까지만 보이며, 넘으면 달성이다', () => {
        const all = { totalCompleted: 3, todaySets: 2, todayQuests: 40, todayHintFree: 4, todayTerminal: 3, todayFirstTry: 9, todayReviews: 1 }
        const seen: Record<string, unknown> = {}
        for (let d = 1; d <= 10; d++) {
            for (const g of buildGoals({ ...base, ...all, today: `2026-12-${String(d).padStart(2, '0')}` }).today.goals) seen[g.key] = g
        }
        expect(seen.sets).toMatchObject({ title: '세트 1개 끝내기', current: 1, target: 1, done: true })
        expect(seen.quests).toMatchObject({ title: '문제 10개 풀기', current: 10, target: 10, done: true })
        expect(seen.hint_free).toMatchObject({ title: '힌트 없이 문제 5개 풀기', current: 4, target: 5, done: false })
        expect(seen.terminal).toMatchObject({ title: '실습 문제 3개 풀기', current: 3, target: 3, done: true })
        expect(seen.first_try).toMatchObject({ title: '첫 시도에 5문제 맞히기', current: 5, target: 5, done: true })
        expect(seen.review).toMatchObject({ title: '복습 1개', current: 1, target: 1, done: true })
    })

    it('이달의 도전: 1단계는 10회이고 남은 일수와 달 이름을 담는다', () => {
        const g = buildGoals({ ...base, monthCount: 4, daysLeft: 12, monthLabel: '10월' })

        expect(g.month).toMatchObject({ label: '10월', current: 4, target: 10, tier: 1, tiers: 3, cleared: 0, done: false, daysLeft: 12 })
    })

    it('이달의 도전은 단계형이다: 10회를 채우면 2단계(20회), 20회를 채우면 3단계(30회)가 열린다', () => {
        expect(buildGoals({ ...base, monthCount: 10 }).month).toMatchObject({ current: 10, target: 20, tier: 2, cleared: 1, done: false })
        expect(buildGoals({ ...base, monthCount: 13 }).month).toMatchObject({ current: 13, target: 20, tier: 2, cleared: 1, done: false })
        expect(buildGoals({ ...base, monthCount: 19 }).month).toMatchObject({ current: 19, target: 20, tier: 2, cleared: 1, done: false })
        expect(buildGoals({ ...base, monthCount: 20 }).month).toMatchObject({ current: 20, target: 30, tier: 3, cleared: 2, done: false })
        expect(buildGoals({ ...base, monthCount: 25 }).month).toMatchObject({ current: 25, target: 30, tier: 3, cleared: 2, done: false })
    })

    it('마지막 단계(30회)를 채우면 도전 완료이고 진행도는 30에서 멈춘다', () => {
        expect(buildGoals({ ...base, monthCount: 30 }).month).toMatchObject({ current: 30, target: 30, tier: 3, cleared: 3, done: true })
        expect(buildGoals({ ...base, monthCount: 41 }).month).toMatchObject({ current: 30, target: 30, cleared: 3, done: true })
    })

    it('남은 시간을 그대로 담는다', () => {
        expect(buildGoals({ ...base, hoursLeft: 5 }).today.hoursLeft).toBe(5)
    })
})

describe('getGoals', () => {
    beforeEach(() => vi.clearAllMocks())

    it('본인 완료 기록 하나의 조회 결과로 목표를 만든다', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 1, today_quests: 14, today_reviews: 0, today_hint_free: 0, today_terminal: 0, today_first_try: 0, today: '2026-10-05', total_completed: 6, month_count: 3, minutes_left: 125, days_left: 4, month: 10 }]] as any)

        const g = await getGoals(7)

        expect(vi.mocked(db.query).mock.calls[0]![1]).toEqual(expect.arrayContaining([7]))
        expect(g.today.hoursLeft).toBe(3) // 125분 → 올림해 3시간
        expect(g.month).toMatchObject({ label: '10월', current: 3, daysLeft: 4 })
        expect(goal(g, 'sets')!.done).toBe(true)
        expect(g.today.goals).toHaveLength(3)
    })

    it('오늘·이달·남은 시간을 한국 시간(UTC+9) 기준으로 센다 (DB 는 UTC)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 0, today_quests: 0, today_reviews: 0, today_hint_free: 0, today_terminal: 0, today_first_try: 0, today: '2026-10-05', total_completed: 0, month_count: 0, minutes_left: 60, days_left: 0, month: 11 }]] as any)
        await getGoals(7)
        const sql = String(vi.mocked(db.query).mock.calls[0]![0])

        expect(sql).not.toMatch(/CURDATE\(\)/)
        // 완료 시각을 보는 모든 날짜·달 비교가 한국 시간으로 바꾼 값을 쓴다 (오늘 6곳 + 이달 1곳)
        expect(sql.match(/completed_at \+ INTERVAL 9 HOUR/g)).toHaveLength(7)
        expect(sql).not.toMatch(/DATE\((c\.)?completed_at\)|MONTH\(completed_at\)/)
    })

    it('이달의 도전은 이번 달에 끝낸 서로 다른 세트 수로 센다 (같은 세트를 다시 끝내면 한 번만, 월간 순위와 같은 단위)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 0, today_quests: 0, today_reviews: 0, today_hint_free: 0, today_terminal: 0, today_first_try: 0, today: '2026-10-05', total_completed: 0, month_count: 0, minutes_left: 60, days_left: 0, month: 11 }]] as any)
        await getGoals(7)
        const sql = String(vi.mocked(db.query).mock.calls[0]![0])

        expect(sql).toMatch(/COUNT\(DISTINCT quest_set_id\)[^\n]*AS month_count/)
    })

    it('오늘 합계를 열별로 받아 목표에 쓰고, 예전 기록의 빈 값(NULL)은 0 으로 센다', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 2, today_quests: 12, today_reviews: 1, today_hint_free: '7', today_terminal: '2', today_first_try: '6', today: '2026-12-02', total_completed: 6, month_count: 3, minutes_left: 60, days_left: 0, month: 12 }]] as any)
        const g = await getGoals(7)
        const sql = String(vi.mocked(db.query).mock.calls[0]![0])

        expect(sql).toMatch(/SUM\(hint_free_count\)/)
        expect(sql).toMatch(/SUM\(COALESCE\(terminal_count, 0\)\)/)
        expect(sql).toMatch(/SUM\(COALESCE\(first_try_count, 0\)\)/)
        expect(sql).toMatch(/DATE_FORMAT\(\(NOW\(\) \+ INTERVAL 9 HOUR\), '%Y-%m-%d'\) AS today/)
        expect(g.today.goals.map((x) => x.key)).toEqual(buildGoals({ ...base, todaySets: 2, todayQuests: 12, todayReviews: 1, todayHintFree: 7, todayTerminal: 2, todayFirstTry: 6, totalCompleted: 6, today: '2026-12-02' }).today.goals.map((x) => x.key))
        for (const x of g.today.goals) expect(x.current).toBe(buildGoals({ ...base, todaySets: 2, todayQuests: 12, todayReviews: 1, todayHintFree: 7, todayTerminal: 2, todayFirstTry: 6, totalCompleted: 6, today: '2026-12-02' }).today.goals.find((y) => y.key === x.key)!.current)
    })
})
