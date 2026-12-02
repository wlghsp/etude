import { db } from '../db.js'
import { KST_NOW, KST_TODAY, kst } from './kst.js'

// 오늘의 목표와 이달의 도전: 세트 완료 기록(set_completion)에서 계산한다. 본인에게만 보인다. docs/specs/spec_progress_dashboard.md
// 오늘의 목표는 "세트 1개" + 한국 날짜로 고른 두 목표다. docs/specs/spec_daily_goals_rotation.md
/** 이달의 도전 단계: 서로 다른 세트 10개를 채우면 20개, 그다음 30개가 열린다 (feed-cheers·월간 순위 자격도 이 값을 쓴다) */
export const MONTHLY_TIERS = [10, 20, 30] as const

type GoalKey = 'sets' | 'quests' | 'hint_free' | 'terminal' | 'first_try' | 'review'
export interface Goal { key: GoalKey; title: string; current: number; target: number; done: boolean }
export interface Goals {
    today: { goals: Goal[]; hoursLeft: number }
    // tier: 지금 단계(1부터), tiers: 단계 수, cleared: 채운 단계 수, done: 모든 단계를 채움
    month: { label: string; current: number; target: number; tier: number; tiers: number; cleared: number; done: boolean; daysLeft: number }
}
export interface GoalsInput {
    todaySets: number // 오늘 완료한 세트 수
    todayQuests: number // 오늘 완료한 세트의 문제 수 합계
    todayReviews: number // 오늘 다시 끝낸(이미 끝낸 적 있는) 세트 수
    todayHintFree: number // 오늘 완료한 세트의 힌트 없이 푼 문제 수 합계
    todayTerminal: number // 오늘 완료한 세트의 실습(터미널) 문제 수 합계
    todayFirstTry: number // 오늘 완료한 세트의 첫 시도에 맞힌 문제 수 합계
    today: string // 오늘의 한국 날짜 'YYYY-MM-DD' (목표 회전의 기준)
    totalCompleted: number // 지금까지의 완료 횟수
    monthCount: number // 이번 달 끝낸 서로 다른 세트 수 (다시 끝낸 것은 한 번만, 월간 순위 자격과 같은 단위)
    hoursLeft: number // 오늘 남은 시간
    daysLeft: number // 이번 달 남은 일수
    monthLabel: string
}

const goal = (key: Goal['key'], title: string, value: number, target: number): Goal =>
    ({ key, title, current: Math.min(value, target), target, done: value >= target })

type Rotating = Exclude<GoalKey, 'sets'>
/** 회전 목록. 순서는 해당 없는 목표를 바꿀 때의 대체 순서이기도 하다 */
const ROTATING: Rotating[] = ['quests', 'hint_free', 'terminal', 'first_try', 'review']
/** 회전 목록에서 나올 수 있는 쌍 10개. 날짜마다 차례로 하나씩 쓴다 */
const PAIRS: [Rotating, Rotating][] = ROTATING.flatMap((a, i) => ROTATING.slice(i + 1).map((b): [Rotating, Rotating] => [a, b]))

function rotatingGoal(key: Rotating, i: GoalsInput): Goal {
    switch (key) {
        case 'quests': return goal(key, '문제 10개 풀기', i.todayQuests, 10)
        case 'hint_free': return goal(key, '힌트 없이 문제 5개 풀기', i.todayHintFree, 5)
        case 'terminal': return goal(key, '실습 문제 3개 풀기', i.todayTerminal, 3)
        case 'first_try': return goal(key, '첫 시도에 5문제 맞히기', i.todayFirstTry, 5)
        case 'review': return goal(key, '복습 1개', i.todayReviews, 1)
    }
}

/** 오늘(한국 날짜)의 두 목표. 같은 날은 누구에게나 같고, 복습할 것이 없는 사람에게만 복습을 다른 목표로 바꾼다 */
function todayPair(i: GoalsInput): Rotating[] {
    const dayIndex = Math.floor(Date.parse(`${i.today}T00:00:00Z`) / 86_400_000)
    const pair = PAIRS[dayIndex % PAIRS.length]!
    const usable = (k: Rotating) => k !== 'review' || i.totalCompleted > 0
    return pair.map((k) => usable(k) ? k : ROTATING.find((r) => usable(r) && !pair.includes(r))!)
}

function monthTier(count: number) {
    const cleared = MONTHLY_TIERS.filter((t) => count >= t).length
    const done = cleared === MONTHLY_TIERS.length
    const target = MONTHLY_TIERS[Math.min(cleared, MONTHLY_TIERS.length - 1)]!
    return { current: Math.min(count, target), target, tier: Math.min(cleared + 1, MONTHLY_TIERS.length), tiers: MONTHLY_TIERS.length, cleared, done }
}

export function buildGoals(i: GoalsInput): Goals {
    const goals = [goal('sets', '세트 1개 끝내기', i.todaySets, 1), ...todayPair(i).map((k) => rotatingGoal(k, i))]
    return {
        today: { goals, hoursLeft: i.hoursLeft },
        month: { label: i.monthLabel, ...monthTier(i.monthCount), daysLeft: i.daysLeft },
    }
}

export async function getGoals(userId: number): Promise<Goals> {
    // 날짜는 한국 시간으로 센다 (kst.ts)
    const today = `DATE(${KST_NOW})`
    const day = (col: string) => `DATE(${kst(col)})`
    const [rows] = await db.query(`
        SELECT
          (SELECT COUNT(*) FROM set_completion WHERE user_id = ? AND ${day('completed_at')} = ${today}) AS today_sets,
          (SELECT COALESCE(SUM(quest_count), 0) FROM set_completion WHERE user_id = ? AND ${day('completed_at')} = ${today}) AS today_quests,
          (SELECT COUNT(*) FROM set_completion c WHERE c.user_id = ? AND ${day('c.completed_at')} = ${today}
             AND EXISTS (SELECT 1 FROM set_completion p WHERE p.user_id = c.user_id AND p.quest_set_id = c.quest_set_id AND p.id < c.id)) AS today_reviews,
          (SELECT COALESCE(SUM(hint_free_count), 0) FROM set_completion WHERE user_id = ? AND ${day('completed_at')} = ${today}) AS today_hint_free,
          (SELECT COALESCE(SUM(COALESCE(terminal_count, 0)), 0) FROM set_completion WHERE user_id = ? AND ${day('completed_at')} = ${today}) AS today_terminal,
          (SELECT COALESCE(SUM(COALESCE(first_try_count, 0)), 0) FROM set_completion WHERE user_id = ? AND ${day('completed_at')} = ${today}) AS today_first_try,
          ${KST_TODAY} AS today,
          (SELECT COUNT(*) FROM set_completion WHERE user_id = ?) AS total_completed,
          (SELECT COUNT(DISTINCT quest_set_id) FROM set_completion WHERE user_id = ? AND DATE_FORMAT(${kst('completed_at')}, '%Y-%m') = DATE_FORMAT(${KST_NOW}, '%Y-%m')) AS month_count,
          TIMESTAMPDIFF(MINUTE, ${KST_NOW}, ${today} + INTERVAL 1 DAY) AS minutes_left,
          DATEDIFF(LAST_DAY(${today}), ${today}) AS days_left,
          MONTH(${today}) AS month`, [userId, userId, userId, userId, userId, userId, userId, userId]) as any[]
    const r = (rows as any[])[0]
    return buildGoals({
        todaySets: Number(r.today_sets),
        todayQuests: Number(r.today_quests),
        todayReviews: Number(r.today_reviews),
        todayHintFree: Number(r.today_hint_free),
        todayTerminal: Number(r.today_terminal),
        todayFirstTry: Number(r.today_first_try),
        today: String(r.today),
        totalCompleted: Number(r.total_completed),
        monthCount: Number(r.month_count),
        hoursLeft: Math.max(1, Math.ceil(Number(r.minutes_left) / 60)),
        daysLeft: Number(r.days_left),
        monthLabel: `${Number(r.month)}월`,
    })
}
