import { publicSet, visibleSet } from './visibility.js'
import { db } from '../db.js'

// 리더보드는 "완료한 세트 수"로 순위를 매긴다 (세트 완료가 기록의 단위). 시간은 넣지 않는다.
export async function getLeaderboard() {
    // 모든 회원이 함께 보는 화면이라 세트별 목록(제목·분야)에는 공개 세트·공개 분야만 담는다 (비공개 분야가 새지 않게).
    // 완료 수·순위는 지금처럼 모든 세트로 센다 (비공개 분야 활동을 공동 점수·순위에 넣을지는 사용자 결정 대기라 이번에는 바꾸지 않는다).
    const [sets] = await db.query(`SELECT s.id, s.title, s.category, ${publicSet('s')} AS shown FROM quest_set s ORDER BY s.display_order, s.id`) as any[]
    const shownSets = (sets as any[]).filter((s) => Boolean(Number(s.shown)))
    const [members] = await db.query("SELECT id, name FROM user WHERE role = 'member'") as any[]
    const [done] = await db.query(
        'SELECT DISTINCT user_id, quest_set_id FROM set_completion') as any[]

    const doneByUser = new Map<number, Set<number>>()
    for (const d of done as any[]) {
        const set = doneByUser.get(d.user_id) ?? new Set<number>()
        set.add(d.quest_set_id)
        doneByUser.set(d.user_id, set)
    }
    const total = (sets as any[]).length

    return (members as any[])
        .map((u) => {
            const completedSets = doneByUser.get(u.id) ?? new Set<number>()
            return {
                userId: u.id,
                userName: u.name,
                total,
                completed: (sets as any[]).filter((s) => completedSets.has(s.id)).length,
                sets: shownSets.map((s) => ({
                    questSetId: s.id,
                    questSetTitle: s.title,
                    category: s.category,
                    total: 1,
                    completed: completedSets.has(s.id) ? 1 : 0,
                })),
            }
        })
        .sort((a, b) => b.completed - a.completed || a.userName.localeCompare(b.userName))
}

export async function recordAttempt(
    userId: number,
    questId: number,
    questSetId: number,
    sessionId: string,
    passed: boolean,
    elapsedSec?: number,
    hintUsed?: boolean,
    solutionUsed?: boolean
) {
    await db.query(
        `INSERT INTO quest_attempt
            (user_id, quest_id, quest_set_id, session_id, elapsed_sec, hint_used, solution_used, passed)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
        [userId, questId, questSetId, sessionId, elapsedSec ?? null,
         hintUsed ?? false, solutionUsed ?? false, passed]
    )
}

// ---- 세트 완료 기반 진행현황 (docs/specs/spec_progress_dashboard.md) ----
// 문제 단위가 아니라 "세트를 완료했는가"가 사용자에게 보이는 기록이다. 문제별 채점 기록(quest_attempt)은 계속 쌓지만 화면에는 내보내지 않는다.

export interface CompletionRecord {
    id: number
    completedAt: string
    totalSeconds: number
    questCount: number
    hintFreeCount: number
    solutionFreeCount: number
    detail: Array<{ questId: number; orderIndex: number; title: string; seconds: number; hintUsed: boolean; solutionUsed: boolean; attempts: number }> | null
}

export interface SetProgress {
    questSetId: number
    title: string
    category: string
    unitId: number | null
    unitTitle: string | null
    unitOrder: number | null
    isReview: boolean
    completions: CompletionRecord[] // 최근 완료가 먼저
    retry: { assistedPct: number } | null // 다시 풀기 추천: 가장 최근 완료에서 힌트·풀이를 쓴 문제 비율 (추천이 아니면 null)
}

const RETRY_MIN_PCT = 40

/** 세트 단위 다시 풀기 추천. 가장 최근 완료에서 힌트나 풀이를 쓴 문제가 40% 이상이면 추천한다 (문제 단위 기록은 내보내지 않는다). */
export function retryHint(completions: Array<Pick<CompletionRecord, 'questCount' | 'hintFreeCount' | 'solutionFreeCount'>>): { assistedPct: number } | null {
    const latest = completions[0]
    if (!latest || latest.questCount <= 0) return null
    // 한 문제에 힌트와 풀이를 둘 다 썼을 수 있어 많이 쓴 쪽을 도움을 받은 문제 수의 최소치로 본다
    const assisted = Math.max(latest.questCount - latest.hintFreeCount, latest.questCount - latest.solutionFreeCount)
    const pct = Math.round((assisted / latest.questCount) * 100)
    return pct >= RETRY_MIN_PCT ? { assistedPct: pct } : null
}

function parseDetail(raw: unknown): CompletionRecord['detail'] {
    if (raw == null) return null
    try { return typeof raw === 'string' ? JSON.parse(raw) : (raw as CompletionRecord['detail']) } catch { return null }
}

/** 사용자가 볼 수 있는 세트(공개/관리자/접근 권한)와 각 세트의 완료 기록. */
export async function getSetProgress(userId: number, role: string): Promise<SetProgress[]> {
    const v = visibleSet('qs', userId, role)
    const [setRows] = await db.query(`
        SELECT qs.id, qs.title, qs.category, qs.is_review, qs.unit_id, u.title AS unit_title, u.display_order AS unit_order
        FROM quest_set qs
        LEFT JOIN unit u ON u.id = qs.unit_id
        WHERE ${v.sql}
        ORDER BY qs.display_order, qs.id
    `, v.params) as any[]
    const [doneRows] = await db.query(`
        SELECT id, quest_set_id, completed_at, total_seconds, quest_count, hint_free_count, solution_free_count, detail
        FROM set_completion WHERE user_id = ? ORDER BY completed_at DESC, id DESC
    `, [userId]) as any[]

    return (setRows as any[]).map((s) => {
        const completions: CompletionRecord[] = (doneRows as any[])
            .filter((d) => d.quest_set_id === s.id)
            .map((d) => ({
                id: d.id,
                completedAt: new Date(d.completed_at).toISOString(),
                totalSeconds: Number(d.total_seconds),
                questCount: Number(d.quest_count),
                hintFreeCount: Number(d.hint_free_count),
                solutionFreeCount: Number(d.solution_free_count),
                detail: parseDetail(d.detail),
            }))
        return {
            questSetId: s.id,
            title: s.title,
            category: s.category,
            unitId: s.unit_id ?? null,
            unitTitle: s.unit_title ?? null,
            unitOrder: s.unit_order ?? null,
            isReview: Boolean(s.is_review),
            completions,
            retry: retryHint(completions),
        }
    })
}
