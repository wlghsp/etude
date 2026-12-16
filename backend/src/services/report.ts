import { db } from '../db.js'
import { publicSet } from './visibility.js'
import { DAY_MS, streakFromDays, toDay, toUtc } from './streak.js'
import { KST_TODAY, kst, kstDay } from './kst.js'
import { weeklyXpByUser } from './xp.js'

export { streakFromDays }

// 리포트(명예의 전당): 누가 열심히 하는지 칭찬하는 화면이다. 모두 세트 완료와 채점 기록에서 계산하고, 칭찬할 만한 값이 있는 사람만
// 높은 순서로 보여 준다 (낮은 사람은 드러내지 않는다). 랭킹과 같이 회원만 대상이다. docs/specs/spec_report.md

const TOP = 3
const FIRST_TRY_MIN_ATTEMPTS = 10 // 한 번에 맞힌 비율은 시도가 이만큼은 있어야 센다 (우연히 높은 값을 막는다)

export interface ReportEntry { userId: number; userName: string; value: number; display: string }
/** 꾸준상 최소 학습일 (최근 7일 중) */
export const STEADY_MIN_DAYS = 3
/** 연속 학습왕·MVP 연속 표시 최소 일수 */
export const STREAK_MIN_DAYS = 3
/** 몰입상: 하루에 끝낸 서로 다른 세트 최소 수 (2026-12-02 사용자 결정) */
export const BURST_MIN_SETS = 10
/** 시간 투자상: 최근 7일 풀이 시간 최소 (초). 누적 학습 시간: 최소 (초) (2026-12-16 사용자 요청: XP 만이 아니라 들인 시간도 칭찬) */
export const TIME_WEEK_MIN_SEC = 30 * 60
export const TIME_TOTAL_MIN_SEC = 60 * 60
/** 풀이 시간은 화면 타이머 값이라 문제당 이 시간으로 자른다 (탭을 열어 둔 채 자리를 비운 시간이 부풀지 않게) */
export const TIME_CAP_PER_QUEST_SEC = 30 * 60

/** 상에 보일 시간: 초는 버리고 "1시간 4분", "40분" */
export function formatStudyTime(sec: number): string {
    const h = Math.floor(sec / 3600)
    const m = Math.floor((sec % 3600) / 60)
    return h > 0 ? `${h}시간 ${m}분` : `${m}분`
}

export interface ReportAward {
    key: string // 큰 상: streak | week | time | firstTry | perfect | review, 소박한 상: steady | timeTotal | dawn | owl | weekend | grit | cheer | growth | field:{분야}
    icon: string
    title: string
    desc: string
    entries: ReportEntry[]
    empty?: string // 수상자가 없을 때 띄울 기준 안내 (소박한 상은 이것이 있어야 수상자 없이도 남는다)
    more?: number // 소박한 상: 3등과 동점이라 줄에서 넘친 사람 수
}
export interface Report {
    awards: ReportAward[]
    minorAwards: ReportAward[] // 소박한 상: 수상자가 있는 상만 (꾸준상은 없어도 빈 안내와 함께)
    mvp: { userId: number; userName: string; weekXp: number; weekCount: number; streak: number } | null
}

export interface ReportInput {
    today: string // 'YYYY-MM-DD' (DB 기준 오늘)
    members: Array<{ id: number; name: string }>
    days: Array<{ userId: number; day: string }> // 학습한 날: 세트를 끝냈거나 문제를 맞힌 날 (사람·날짜마다 한 줄)
    weekCounts: Array<{ userId: number; n: number }> // 최근 7일 완료 횟수
    weekXp: Array<{ userId: number; xp: number }> // 최근 7일 XP (랭킹의 이번 주 XP 와 같은 값). 열공상·MVP 의 기준 (2026-12-03)
    firstTry: Array<{ userId: number; total: number; passed: number }> // 문제·세션마다 첫 시도의 정답 여부
    perfect: Array<{ userId: number; n: number }> // 힌트·풀이 없이 끝낸 완료 횟수
    review: Array<{ userId: number; n: number }> // 같은 세트를 다시 끝낸 횟수
    prevWeekCounts: Array<{ userId: number; n: number }> // 그 전 7일(8~14일 전) 완료 횟수
    timeSlots: Array<{ userId: number; dawn: number; owl: number; weekend: number }> // 완료 시각: 5~8시 / 22~4시 / 주말
    grit: Array<{ userId: number; n: number }> // 3번 이상 틀리고도 끝까지 푼 문제 수
    fieldSets: Array<{ userId: number; category: string; n: number }> // 분야별 완료한 서로 다른 세트 수
    cheer: Array<{ userId: number; n: number }> // 댓글을 쓴 수 + 좋아요를 누른 수
    daySets: Array<{ userId: number; day: string; n: number }> // 날(한국 시간)마다 끝낸 서로 다른 세트 수
    daySeconds: Array<{ userId: number; day: string; sec: number }> // 날(한국 시간)마다 끝낸 세트의 풀이 시간 합 (문제당 30분으로 자름)
}

export function buildReport(input: ReportInput): Report {
    const name = new Map(input.members.map((m) => [m.id, m.name]))
    const isMember = (id: number) => name.has(id)

    const daysByUser = new Map<number, Set<string>>()
    for (const d of input.days) {
        if (!isMember(d.userId)) continue
        const set = daysByUser.get(d.userId) ?? new Set<string>()
        set.add(d.day)
        daysByUser.set(d.userId, set)
    }
    const streakOf = (id: number) => streakFromDays(daysByUser.get(id) ?? new Set(), input.today)
    const weekOf = new Map(input.weekCounts.map((w) => [w.userId, Number(w.n)]))
    const weekXpOf = new Map(input.weekXp.map((w) => [w.userId, Number(w.xp)]))

    // min: 이 값 미만은 상을 주지 않는다 (1일·1번 같은 값으로 이름이 줄줄이 오르지 않게, 2026-12-02)
    const rank = (items: Array<{ userId: number; value: number; display: string }>, withTies = false, min = 1): ReportEntry[] => {
        const sorted = items
            .filter((i) => isMember(i.userId) && i.value > 0 && i.value >= min)
            .map((i) => ({ userId: i.userId, userName: name.get(i.userId)!, value: i.value, display: i.display }))
            .sort((a, b) => b.value - a.value || a.userName.localeCompare(b.userName))
        const cut = sorted[TOP - 1]
        return withTies && cut ? sorted.filter((e) => e.value >= cut.value) : sorted.slice(0, TOP)
    }

    const weekStart = toDay(toUtc(input.today) - 6 * DAY_MS)
    const secondsOf = (inWeek: boolean) => input.members.map((m) => {
        const sec = input.daySeconds.filter((d) => d.userId === m.id && (!inWeek || (d.day >= weekStart && d.day <= input.today))).reduce((s, d) => s + Number(d.sec), 0)
        return { userId: m.id, value: sec }
    })

    const streaks = input.members.map((m) => ({ userId: m.id, value: streakOf(m.id), display: `${streakOf(m.id)}일 연속` }))
    const awards: ReportAward[] = [
        { key: 'streak', icon: '🔥', title: '연속 학습왕', desc: `지금 가장 오래 연속으로 학습하고 있어요 (${STREAK_MIN_DAYS}일 이상)`, entries: rank(streaks, false, STREAK_MIN_DAYS), empty: `${STREAK_MIN_DAYS}일 연속 학습하면 이름이 올라가요 🔥` },
        { key: 'week', icon: '💪', title: '이번 주 열공상', desc: '최근 7일에 XP를 가장 많이 얻었어요', entries: rank(input.members.map((m) => ({ userId: m.id, value: weekXpOf.get(m.id) ?? 0, display: `${weekXpOf.get(m.id) ?? 0} XP` }))) },
        // XP 는 적어도 시간을 들여 푼 사람을 따로 칭찬한다 (2026-12-16 사용자 요청)
        { key: 'time', icon: '⏳', title: '시간 투자상', desc: '최근 7일에 문제를 푸는 데 시간을 가장 많이 들였어요', entries: rank(secondsOf(true).map((t) => ({ ...t, display: formatStudyTime(t.value) })), false, TIME_WEEK_MIN_SEC), empty: `최근 7일에 ${formatStudyTime(TIME_WEEK_MIN_SEC)} 이상 풀면 이름이 올라가요 ⏳` },
        {
            key: 'firstTry', icon: '🎯', title: '정답률 왕', desc: `문제를 한 번에 가장 많이 맞혔어요 (시도 ${FIRST_TRY_MIN_ATTEMPTS}개 이상)`,
            entries: rank(input.firstTry.filter((f) => Number(f.total) >= FIRST_TRY_MIN_ATTEMPTS).map((f) => {
                const pct = Math.round((Number(f.passed) / Number(f.total)) * 100)
                return { userId: f.userId, value: pct, display: `${pct}%` }
            })),
        },
        { key: 'perfect', icon: '💯', title: '퍼펙트 달인', desc: '힌트와 풀이 없이 끝낸 세트가 가장 많아요', entries: rank(input.perfect.map((p) => ({ userId: p.userId, value: Number(p.n), display: `${Number(p.n)}번` }))) },
        { key: 'review', icon: '🔁', title: '복습왕', desc: '같은 세트를 다시 끝낸 횟수가 가장 많아요 (2번 이상)', entries: rank(input.review.map((r) => ({ userId: r.userId, value: Number(r.n), display: `${Number(r.n)}번` })), false, 2), empty: '같은 세트를 2번 이상 다시 끝내면 이름이 올라가요 🔁' },
    ]

    const top = input.members
        .map((m) => ({ userId: m.id, userName: m.name, weekXp: weekXpOf.get(m.id) ?? 0, weekCount: weekOf.get(m.id) ?? 0, streak: streakOf(m.id) }))
        .filter((m) => m.weekXp > 0)
        .sort((a, b) => b.weekXp - a.weekXp || b.streak - a.streak || a.userName.localeCompare(b.userName))[0]
    // 동점 판정은 실제 연속 학습일로 하고, 짧은 연속은 화면에 보이지 않게 0 으로 내린다
    const mvp = top ? { ...top, streak: top.streak >= STREAK_MIN_DAYS ? top.streak : 0 } : null

    // 소박한 상: 기준을 넘은 사람만, 한 상에 3줄까지 (넘친 동점은 more)
    // 화면 카드 높이를 맞추려고 3줄까지만 내리고, 3등과 동점이라 넘친 사람은 수(more)로만 알린다 (2026-12-02)
    const minor = (key: string, icon: string, title: string, desc: string, items: Array<{ userId: number; value: number }>, unit: string, min = 1): ReportAward => {
        const all = rank(items.map((i) => ({ ...i, display: `${i.value}${unit}` })), true, min)
        return { key, icon, title, desc, entries: all.slice(0, TOP), ...(all.length > TOP ? { more: all.length - TOP } : {}) }
    }
    const prevOf = new Map(input.prevWeekCounts.map((w) => [w.userId, Number(w.n)]))
    const slot = (pick: (t: ReportInput['timeSlots'][number]) => number) => input.timeSlots.map((t) => ({ userId: t.userId, value: Number(pick(t)) }))
    const categories = [...new Set(input.fieldSets.map((f) => f.category))]
    const FIELD_ICON: Record<string, string> = { '리눅스': '🐧', 'k8s': '☸️', '도커': '🐳' }
    const steadyDays = (id: number) => [...(daysByUser.get(id) ?? [])].filter((d) => d >= weekStart && d <= input.today).length
    const minorAwards = [
        // 1~2일은 꾸준하다고 하기 어렵다: 3일 이상만 올리고, 아무도 없으면 기준을 알려 준다 (2026-12-02 사용자 결정)
        { ...minor('steady', '🌱', '꾸준상', `최근 7일 중 ${STEADY_MIN_DAYS}일 이상 학습한 사람, 많은 순이에요`, input.members.map((m) => ({ userId: m.id, value: steadyDays(m.id) })).filter((i) => i.value >= STEADY_MIN_DAYS), '일'),
            empty: `최근 7일 중 ${STEADY_MIN_DAYS}일 이상 학습하면 이름이 올라가요 🌱` },
        { key: 'timeTotal', icon: '🕰️', title: '누적 학습 시간', desc: `지금까지 문제를 푸는 데 들인 시간이 가장 길어요 (${TIME_TOTAL_MIN_SEC / 3600}시간 이상)`,
            entries: rank(secondsOf(false).map((t) => ({ ...t, display: formatStudyTime(t.value) })), false, TIME_TOTAL_MIN_SEC) },
        minor('dawn', '🌅', '새벽형', '아침 5~8시에 세트를 끝낸 횟수가 가장 많아요', slot((t) => t.dawn), '번'),
        minor('owl', '🦉', '올빼미', '밤 10시~새벽 4시에 세트를 끝낸 횟수가 가장 많아요', slot((t) => t.owl), '번'),
        minor('weekend', '🏖️', '주말 열공', '주말에 세트를 가장 많이 끝냈어요', slot((t) => t.weekend), '번'),
        // 하루에 몰아서 많이 푼 날도 인정한다 (꾸준상의 반대편, 2026-12-02 사용자 결정)
        minor('burst', '🚀', '몰입상', `최근 7일 중 하루에 가장 많은 세트를 끝냈어요 (하루 ${BURST_MIN_SETS}세트 이상)`, input.members.map((m) => ({ userId: m.id, value: Math.max(0, ...input.daySets.filter((d) => d.userId === m.id && d.day >= weekStart && d.day <= input.today).map((d) => Number(d.n))) })), '세트', BURST_MIN_SETS),
        minor('grit', '🧗', '끈기상', '3번 넘게 틀리고도 끝까지 푼 문제가 가장 많아요', input.grit.map((g) => ({ userId: g.userId, value: Number(g.n) })), '문제', 2),
        ...categories.map((c) => minor(`field:${c}`, FIELD_ICON[c] ?? '📚', `${c} 박사`, `${c} 세트를 가장 많이 끝냈어요 (3세트 이상)`, input.fieldSets.filter((f) => f.category === c).map((f) => ({ userId: f.userId, value: Number(f.n) })), '세트', 3)),
        minor('cheer', '📣', '응원상', '댓글과 좋아요로 동료를 가장 많이 응원했어요', input.cheer.map((c) => ({ userId: c.userId, value: Number(c.n) })), '번'),
        minor('growth', '🌿', '성장상', '지난주보다 더 많은 세트를 끝냈어요', input.members.map((m) => ({ userId: m.id, value: (weekOf.get(m.id) ?? 0) - (prevOf.get(m.id) ?? 0) })), '세트 늘었어요'),
    ].filter((a) => a.entries.length > 0 || a.empty)

    return { awards, minorAwards, mvp }
}

export async function getReport(): Promise<Report> {
    const [members] = await db.query("SELECT id, name FROM user WHERE role = 'member'") as any[]
    // 학습한 날 = 세트를 끝냈거나 문제를 하나라도 맞힌 날 (docs/specs/spec_daily_streak.md).
    // 맞힌 문제는 공개 세트 것만 센다: 명예의 전당은 모두가 보므로 비공개 세트의 활동이 드러나지 않게 한다
    const [days] = await db.query(`
        SELECT user_id, ${kstDay('completed_at')} AS d FROM set_completion
        UNION
        SELECT a.user_id, ${kstDay('a.attempted_at')} AS d
        FROM quest_attempt a JOIN quest_set s ON s.id = a.quest_set_id
        WHERE a.passed = 1 AND ${publicSet('s')}`) as any[]
    const [today] = await db.query(`SELECT ${KST_TODAY} AS today`) as any[]
    // 최근 7일에 끝낸 서로 다른 세트 수 (다시 끝낸 같은 세트는 한 번, 월간 순위와 같은 단위)
    const [week] = await db.query('SELECT user_id, COUNT(DISTINCT quest_set_id) AS n FROM set_completion WHERE completed_at >= (NOW() - INTERVAL 7 DAY) GROUP BY user_id') as any[]
    // 문제·세션마다 가장 처음 시도(가장 작은 id)가 통과였는지
    const [firstTry] = await db.query(`
        SELECT a.user_id, COUNT(*) AS total, SUM(a.passed) AS passed
        FROM quest_attempt a
        JOIN (SELECT MIN(id) AS id FROM quest_attempt GROUP BY user_id, quest_id, session_id) f ON f.id = a.id
        GROUP BY a.user_id`) as any[]
    const [perfect] = await db.query(`
        SELECT user_id, COUNT(*) AS n FROM set_completion
        WHERE quest_count > 0 AND hint_free_count = quest_count AND solution_free_count = quest_count
        GROUP BY user_id`) as any[]
    const [review] = await db.query(`
        SELECT user_id, SUM(GREATEST(c - 1, 0)) AS n
        FROM (SELECT user_id, quest_set_id, COUNT(*) AS c FROM set_completion GROUP BY user_id, quest_set_id) t
        GROUP BY user_id`) as any[]
    const [prevWeek] = await db.query('SELECT user_id, COUNT(DISTINCT quest_set_id) AS n FROM set_completion WHERE completed_at >= (NOW() - INTERVAL 14 DAY) AND completed_at < (NOW() - INTERVAL 7 DAY) GROUP BY user_id') as any[]
    const [timeSlots] = await db.query(`
        SELECT user_id,
               SUM(HOUR(${kst('completed_at')}) BETWEEN 5 AND 7) AS dawn,
               SUM(HOUR(${kst('completed_at')}) >= 22 OR HOUR(${kst('completed_at')}) < 4) AS owl,
               SUM(DAYOFWEEK(${kst('completed_at')}) IN (1, 7)) AS weekend
        FROM set_completion GROUP BY user_id`) as any[]
    // 문제·세션마다 틀린 횟수가 3번 이상이고 결국 통과한 건수
    const [grit] = await db.query(`
        SELECT user_id, COUNT(*) AS n FROM (
            SELECT user_id FROM quest_attempt GROUP BY user_id, quest_id, session_id
            HAVING SUM(passed = 0) >= 3 AND SUM(passed) >= 1
        ) t GROUP BY user_id`) as any[]
    // 분야별 박사 상은 모든 회원이 보므로 공개 세트·공개 분야만 센다 (비공개 분야 이름이 상 이름으로 새지 않게)
    const [fieldSets] = await db.query(`
        SELECT c.user_id, s.category, COUNT(DISTINCT c.quest_set_id) AS n
        FROM set_completion c JOIN quest_set s ON s.id = c.quest_set_id
        WHERE ${publicSet('s')}
        GROUP BY c.user_id, s.category`) as any[]
    const [cheer] = await db.query(`
        SELECT user_id, SUM(n) AS n FROM (
            SELECT user_id, COUNT(*) AS n FROM feed_comment WHERE deleted_at IS NULL GROUP BY user_id
            UNION ALL
            SELECT user_id, COUNT(*) AS n FROM feed_like GROUP BY user_id
        ) t GROUP BY user_id`) as any[]
    const [daySets] = await db.query(`
        SELECT user_id, ${kstDay('completed_at')} AS d, COUNT(DISTINCT quest_set_id) AS n
        FROM set_completion GROUP BY user_id, d`) as any[]
    // 날마다 끝낸 세트의 풀이 시간. 시간은 화면 타이머가 보낸 값이라 완료 한 건을 문제 수 × 30분으로 자른다
    const [daySeconds] = await db.query(`
        SELECT user_id, ${kstDay('completed_at')} AS d, SUM(LEAST(total_seconds, quest_count * ${TIME_CAP_PER_QUEST_SEC})) AS sec
        FROM set_completion GROUP BY user_id, d`) as any[]
    const todayStr = (today as any[])[0].today as string
    const weekXp = await weeklyXpByUser(todayStr)

    return buildReport({
        today: todayStr,
        members: members as any[],
        days: (days as any[]).map((r) => ({ userId: r.user_id, day: r.d })),
        weekCounts: (week as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        weekXp: [...weekXp].map(([userId, xp]) => ({ userId, xp })),
        firstTry: (firstTry as any[]).map((r) => ({ userId: r.user_id, total: Number(r.total), passed: Number(r.passed) })),
        perfect: (perfect as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        review: (review as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        prevWeekCounts: (prevWeek as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        timeSlots: (timeSlots as any[]).map((r) => ({ userId: r.user_id, dawn: Number(r.dawn), owl: Number(r.owl), weekend: Number(r.weekend) })),
        grit: (grit as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        fieldSets: (fieldSets as any[]).map((r) => ({ userId: r.user_id, category: r.category, n: Number(r.n) })),
        cheer: (cheer as any[]).map((r) => ({ userId: r.user_id, n: Number(r.n) })),
        daySets: (daySets as any[]).map((r) => ({ userId: r.user_id, day: String(r.d), n: Number(r.n) })),
        daySeconds: (daySeconds as any[]).map((r) => ({ userId: r.user_id, day: String(r.d), sec: Number(r.sec) })),
    })
}
