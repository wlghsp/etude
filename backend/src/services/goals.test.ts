import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { buildGoals, getGoals, type GoalsInput } from './goals.js'

const base: GoalsInput = { todaySets: 0, todayQuests: 0, todayReviews: 0, totalCompleted: 0, monthCount: 0, hoursLeft: 9, daysLeft: 1, monthLabel: '10월' }
const goal = (g: ReturnType<typeof buildGoals>, key: string) => g.today.goals.find((x) => x.key === key)

describe('buildGoals', () => {
    it('오늘의 목표: 세트 1개와 문제 10개를 진행도·달성 여부로 돌려준다', () => {
        const g = buildGoals({ ...base, todaySets: 1, todayQuests: 7, totalCompleted: 3 })

        expect(goal(g, 'sets')).toMatchObject({ current: 1, target: 1, done: true })
        expect(goal(g, 'quests')).toMatchObject({ current: 7, target: 10, done: false })
    })

    it('진행도는 목표를 넘어도 목표 값까지만 보여 준다', () => {
        const g = buildGoals({ ...base, todaySets: 3, todayQuests: 40, totalCompleted: 5 })

        expect(goal(g, 'sets')).toMatchObject({ current: 1, target: 1 })
        expect(goal(g, 'quests')).toMatchObject({ current: 10, target: 10, done: true })
    })

    it('복습 목표는 완료한 세트가 하나라도 있는 사람에게만 보인다', () => {
        expect(goal(buildGoals({ ...base, totalCompleted: 0 }), 'review')).toBeUndefined()
        expect(goal(buildGoals({ ...base, totalCompleted: 2, todayReviews: 1 }), 'review')).toMatchObject({ current: 1, target: 1, done: true })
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
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 1, today_quests: 14, today_reviews: 0, total_completed: 6, month_count: 3, minutes_left: 125, days_left: 4, month: 10 }]] as any)

        const g = await getGoals(7)

        expect(vi.mocked(db.query).mock.calls[0]![1]).toEqual(expect.arrayContaining([7]))
        expect(g.today.hoursLeft).toBe(3) // 125분 → 올림해 3시간
        expect(g.month).toMatchObject({ label: '10월', current: 3, daysLeft: 4 })
        expect(goal(g, 'sets')!.done).toBe(true)
    })

    it('오늘·이달·남은 시간을 한국 시간(UTC+9) 기준으로 센다 (DB 는 UTC)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 0, today_quests: 0, today_reviews: 0, total_completed: 0, month_count: 0, minutes_left: 60, days_left: 0, month: 11 }]] as any)
        await getGoals(7)
        const sql = String(vi.mocked(db.query).mock.calls[0]![0])

        expect(sql).not.toMatch(/CURDATE\(\)/)
        // 완료 시각을 보는 모든 날짜·달 비교가 한국 시간으로 바꾼 값을 쓴다 (오늘 3곳 + 이달 1곳)
        expect(sql.match(/completed_at \+ INTERVAL 9 HOUR/g)).toHaveLength(4)
        expect(sql).not.toMatch(/DATE\((c\.)?completed_at\)|MONTH\(completed_at\)/)
    })

    it('이달의 도전은 이번 달에 끝낸 서로 다른 세트 수로 센다 (같은 세트를 다시 끝내면 한 번만, 월간 순위와 같은 단위)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ today_sets: 0, today_quests: 0, today_reviews: 0, total_completed: 0, month_count: 0, minutes_left: 60, days_left: 0, month: 11 }]] as any)
        await getGoals(7)
        const sql = String(vi.mocked(db.query).mock.calls[0]![0])

        expect(sql).toMatch(/COUNT\(DISTINCT quest_set_id\)[^\n]*AS month_count/)
    })
})
