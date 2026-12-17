import { db } from '../db.js'
import { recColumns, toRec, xpGains, type CompletionRec } from './xp.js'
import { MONTHLY_TIERS } from './goals.js'
import { KST_NOW } from './kst.js'
import { rankedLearner } from './learners.js'

// 월간 종합 순위와 월간 상. docs/specs/spec_monthly_ranking.md
// 점수는 그 달(한국 시간) XP, 자격은 그 달 끝낸 서로 다른 세트 수(누적 순위와 같은 단위, 2026-12-02 사용자 결정), 상은 자격자 중 1~3등.

export type { CompletionRec }
/** 완료 기록 + 완료 시각(ms). 동점 판정에 실제 시각을 쓴다 (id 순서는 이전 기록 이관 등으로 시각 순서와 다를 수 있다) */
export type TimedRec = CompletionRec & { at: number }

/** 상 자격: 그 달 끝낸 서로 다른 세트 수 (값은 이달의 도전 마지막 단계와 같다) */
export const MONTHLY_THRESHOLD = MONTHLY_TIERS[MONTHLY_TIERS.length - 1]!
const PRIZES = 3
const TOP = 20
const MONTH_RE = /^\d{4}-(0[1-9]|1[0-2])$/

export class MonthError extends Error {}

/** 'YYYY-MM' 의 한 달 전 */
const prevMonth = (m: string) => {
    const [y, mm] = m.split('-').map(Number) as [number, number]
    return mm === 1 ? `${y - 1}-12` : `${y}-${String(mm - 1).padStart(2, '0')}`
}

/** 그 달('YYYY-MM')에 끝낸 서로 다른 세트 수(다시 끝낸 것은 한 번만)와, 그 달 완료들이 그 시점에 늘린 XP 의 합. lastGainAt 은 그 달 XP 가 늘어난 완료 시각 중 가장 늦은 것 (그 점수에 닿은 시각, 동점 판정). recs 는 한 사람의 전체 기록 (id 오름차순). */
export function monthlyOf(recs: TimedRec[], month: string): { xp: number; completions: number; lastGainAt: number } {
    let xp = 0, lastGainAt = 0
    const sets = new Set<number>()
    const gains = xpGains(recs) // 한 번 훑어 완료마다 늘린 XP
    recs.forEach((r, i) => {
        if (!r.day.startsWith(`${month}-`)) return
        sets.add(r.questSetId)
        const gain = gains[i]!.total
        if (gain > 0) { xp += gain; lastGainAt = Math.max(lastGainAt, r.at) } // id 순서와 시각 순서가 엇갈려도 가장 늦은 시각
    })
    return { xp, completions: sets.size, lastGainAt }
}

export interface MonthlyEntry { userId: number; userName: string; xp: number; completions: number; eligible: boolean; prizeRank: number | null }

/** 그 달 완료가 있는 회원을 XP 순으로(같으면 그 점수에 먼저 닿은 사람, 그다음 이름순). 자격은 서로 다른 세트 수로만 보고(XP 와 무관), 자격자 중 앞 3명에게 상 순위. */
export function rankMonthly(members: Array<{ id: number; name: string }>, byUser: Map<number, TimedRec[]>, month: string): MonthlyEntry[] {
    const rows = members
        .map((m) => ({ m, ...monthlyOf(byUser.get(m.id) ?? [], month) }))
        .filter((r) => r.completions > 0)
        .sort((a, b) => b.xp - a.xp || a.lastGainAt - b.lastGainAt || a.m.name.localeCompare(b.m.name))
    let prize = 0
    return rows.map(({ m, xp, completions }) => {
        const eligible = completions >= MONTHLY_THRESHOLD
        const prizeRank = eligible && prize < PRIZES ? ++prize : null
        return { userId: m.id, userName: m.name, xp, completions, eligible, prizeRank }
    })
}

export interface MonthlyLeaderboard {
    month: string; label: string; threshold: number; prizes: number; final: boolean
    current: string // 서버 기준 이번 달 (화면을 연 채 달이 바뀌어도 버튼이 맞는 달을 고르게)
    prevHasRecords: boolean // current 의 바로 전 달에 회원 완료가 있는지. 없으면(공개 전 달 등) 화면이 지난달 버튼을 숨긴다
    entries: MonthlyEntry[]
    winners: Array<MonthlyEntry & { email?: string }> // 상 순위 1~3 (상위 20명 밖이어도 빠지지 않게 따로 준다). email 은 관리자에게만
    me: { xp: number; completions: number; rank: number | null; eligible: boolean; prizeRank: number | null }
}

/** withEmail: 관리자가 부를 때만 true. 수상자를 이메일로 가린다 (회원에게는 개인정보라 주지 않는다) */
export async function getMonthlyLeaderboard(userId: number, month?: string, withEmail = false): Promise<MonthlyLeaderboard> {
    if (month !== undefined && !MONTH_RE.test(month)) throw new MonthError('month 는 YYYY-MM 형식이어야 합니다.')
    const [nowRows] = await db.query(`SELECT DATE_FORMAT(${KST_NOW}, '%Y-%m') AS m`) as any[]
    const current = (nowRows as any[])[0].m as string
    const target = month ?? current
    if (target > current) throw new MonthError('아직 오지 않은 달입니다.')

    const [members] = await db.query(`SELECT id, name, email FROM user WHERE ${rankedLearner('user')}`) as any[]
    const [rows] = await db.query(`
        SELECT c.user_id, ${recColumns('c')}, c.completed_at AS at
        FROM set_completion c JOIN user u ON u.id = c.user_id WHERE ${rankedLearner('u')} ORDER BY c.id`) as any[]
    const byUser = new Map<number, TimedRec[]>()
    for (const r of rows as any[]) {
        const list = byUser.get(r.user_id) ?? []
        list.push({ ...toRec(r), at: new Date(r.at).getTime() })
        byUser.set(r.user_id, list)
    }

    const prev = prevMonth(current)
    const prevHasRecords = [...byUser.values()].some((list) => list.some((r) => r.day.startsWith(`${prev}-`)))
    const all = rankMonthly(members as Array<{ id: number; name: string }>, byUser, target)
    const entries = all.slice(0, TOP)
    const mine = all.find((e) => e.userId === userId)
    const myIndex = entries.findIndex((e) => e.userId === userId)
    const myCompletions = mine?.completions ?? monthlyOf(byUser.get(userId) ?? [], target).completions
    return {
        month: target, label: `${Number(target.slice(5))}월`, threshold: MONTHLY_THRESHOLD, prizes: PRIZES, final: target < current, current, prevHasRecords,
        entries,
        winners: all.filter((e) => e.prizeRank !== null)
            .map((e) => withEmail ? { ...e, email: (members as any[]).find((m) => m.id === e.userId)?.email } : e),
        me: { xp: mine?.xp ?? 0, completions: myCompletions, rank: myIndex >= 0 ? myIndex + 1 : null, eligible: mine?.eligible ?? false, prizeRank: mine?.prizeRank ?? null },
    }
}
