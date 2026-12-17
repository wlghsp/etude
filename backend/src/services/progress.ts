import { visibleSet } from './visibility.js'
import { db } from '../db.js'
import { RESUME_RETENTION_DAYS, isResumableSet } from './set-resume.js'
import { levelOf, recColumns, titleOf, toRec, xpOf, type CompletionRec } from './xp.js'
import { rankedLearner } from './learners.js'

// 누적 팀원 랭킹은 누적 XP 로 순위를 매긴다 (월간·주간 순위와 같은 단위, 2026-12-03 사용자 결정). 완료한 세트 수는 줄마다 보조 정보로 준다. 시간은 넣지 않는다.
export async function getLeaderboard() {
    // 회원마다 XP 와 완료 수만 돌려준다. 세트별 완료 목록은 담지 않는다 (다른 사람이 무엇을 안 풀었는지까지 보일 필요가 없다, docs/specs/spec_progress_dashboard.md).
    // 완료 수·순위는 지금처럼 모든 세트로 센다 (비공개 분야 활동을 공동 점수·순위에 넣을지는 사용자 결정 대기라 이번에는 바꾸지 않는다).
    const [sets] = await db.query('SELECT s.id FROM quest_set s') as any[]
    const [members] = await db.query(`SELECT id, name FROM user WHERE ${rankedLearner('user')}`) as any[]
    const [rows] = await db.query(`
        SELECT c.user_id, ${recColumns('c')}
        FROM set_completion c JOIN user u ON u.id = c.user_id WHERE ${rankedLearner('u')} ORDER BY c.id`) as any[]

    const recsByUser = new Map<number, CompletionRec[]>()
    for (const r of rows as any[]) {
        const list = recsByUser.get(r.user_id) ?? []
        list.push(toRec(r))
        recsByUser.set(r.user_id, list)
    }
    const total = (sets as any[]).length

    return (members as any[])
        .map((u) => {
            const recs = recsByUser.get(u.id) ?? []
            const completedSets = new Set(recs.map((r) => r.questSetId))
            const xp = xpOf(recs) // 내 레벨에 쓰는 누적 XP 와 같은 값
            const level = levelOf(xp)
            return {
                userId: u.id,
                userName: u.name,
                total,
                completed: (sets as any[]).filter((s) => completedSets.has(s.id)).length,
                xp,
                level, // 이름 옆 레벨·칭호 (docs/specs/spec_level_up_rewards.md)
                title: titleOf(level),
            }
        })
        .sort((a, b) => b.xp - a.xp || b.completed - a.completed || a.userName.localeCompare(b.userName))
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
    questCount: number // 지금 세트의 문제 수
    isAdvanced: boolean // 심화 세트 (docs/specs/spec_advanced_sets.md)
    completions: CompletionRecord[] // 최근 완료가 먼저
    retry: { assistedPct: number } | null // 다시 풀기 추천: 가장 최근 완료에서 힌트·풀이를 쓴 문제 비율 (추천이 아니면 null)
    inProgress: { passed: number; total: number } | null // 끝내지 않은 가장 최근 세션에서 푼 문제 수 (docs/specs/spec_set_partial_progress.md)
}

/**
 * 세트별 진행 정도. sessions 는 세트·세션별 통과 수이고 최근 세션이 먼저다(세트마다 첫 행만 쓴다).
 * 이어 풀기와 같은 규칙으로, 이어 풀기 대상이 아닌 세트와 통과가 없는 세션은 빼고, 통과 수는 문제 수를 넘지 않게 자른다.
 */
export function inProgressBySet(
    sets: Array<{ id: number; total: number; sandboxType: string; timeLimitSec: number | null }>,
    sessions: Array<{ quest_set_id: number; passed: number }>,
): Map<number, { passed: number; total: number }> {
    const meta = new Map(sets.map((s) => [s.id, s]))
    const out = new Map<number, { passed: number; total: number }>()
    const seen = new Set<number>()
    for (const row of sessions) {
        const id = Number(row.quest_set_id)
        if (seen.has(id)) continue
        seen.add(id)
        const s = meta.get(id)
        const passed = Number(row.passed)
        if (!s || s.total <= 0 || passed <= 0 || !isResumableSet(s.sandboxType, s.timeLimitSec)) continue
        out.set(id, { passed: Math.min(passed, s.total), total: s.total })
    }
    return out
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
        SELECT qs.id, qs.title, qs.category, qs.is_review, qs.is_advanced, qs.unit_id, u.title AS unit_title, u.display_order AS unit_order,
          qs.sandbox_type, qs.time_limit_sec, (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = qs.id) AS quest_total
        FROM quest_set qs
        LEFT JOIN unit u ON u.id = qs.unit_id
        WHERE ${v.sql}
        ORDER BY qs.display_order, qs.id
    `, v.params) as any[]
    const [doneRows] = await db.query(`
        SELECT id, quest_set_id, completed_at, total_seconds, quest_count, hint_free_count, solution_free_count, detail
        FROM set_completion WHERE user_id = ? ORDER BY completed_at DESC, id DESC
    `, [userId]) as any[]
    // 끝내지 않은 세션별 통과한 문제 수 (이어 풀기와 같은 조건: 통과가 있고 마지막 시도가 보관 기간 안). 최근 세션이 먼저다.
    // 마지막 시도 시각이 같은 초면 시도 id 가 큰 세션을 먼저 둔다 (이어 풀기 set-resume.ts 와 같은 순서)
    const [sessionRows] = await db.query(`
        SELECT a.quest_set_id, COUNT(DISTINCT CASE WHEN a.passed THEN a.quest_id END) AS passed
        FROM quest_attempt a JOIN quest q ON q.id = a.quest_id
        WHERE a.user_id = ? AND a.session_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM set_completion c
                          WHERE c.user_id = a.user_id AND c.quest_set_id = a.quest_set_id AND c.session_id = a.session_id)
        GROUP BY a.quest_set_id, a.session_id
        HAVING SUM(a.passed) > 0 AND MAX(a.attempted_at) >= NOW() - INTERVAL ? DAY
        ORDER BY MAX(a.attempted_at) DESC, MAX(a.id) DESC
    `, [userId, RESUME_RETENTION_DAYS]) as any[]
    const inProgress = inProgressBySet(
        (setRows as any[]).map((s) => ({ id: s.id, total: Number(s.quest_total ?? 0), sandboxType: s.sandbox_type, timeLimitSec: s.time_limit_sec ?? null })),
        sessionRows as any[],
    )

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
            questCount: Number(s.quest_total ?? 0), // 이어 풀기 total 과 같은 값 (한 번만 센다)
            isAdvanced: Boolean(s.is_advanced),
            completions,
            retry: retryHint(completions),
            inProgress: inProgress.get(s.id) ?? null,
        }
    })
}
