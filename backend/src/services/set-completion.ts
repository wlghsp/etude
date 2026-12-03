import { db } from '../db.js'
import { levelInfo, type LevelInfo } from './gamification.js'
import { recColumns, toRec, xpGains, type XpPart } from './xp.js'

// 세트 완료 기록 (docs/specs/spec_progress_dashboard.md): 한 번 입장해서 세트의 모든 퀘스트를 통과하면 1건을 남긴다.

export interface CompletionQuest { questId: number; orderIndex: number; title: string; kind?: string }
export interface CompletionAttempt {
    questId: number
    passed: boolean
    elapsedSec: number | null
    hintUsed: boolean
    solutionUsed: boolean
}
export interface CompletionQuestDetail {
    questId: number
    orderIndex: number
    title: string
    seconds: number
    hintUsed: boolean
    solutionUsed: boolean
    attempts: number
    kind?: string // 완료할 때의 문제 유형 (XP 3판)
    wrong?: boolean // 틀린 채점이 있었나 (XP 3판 퀴즈 감점)
}
export interface Completion {
    questCount: number
    totalSeconds: number
    hintFreeCount: number
    solutionFreeCount: number
    detail: CompletionQuestDetail[]
    firstTryCount: number
}

// 한 문제의 시도들에서 문제별 기록을 만든다. 통과한 시도가 없으면 null.
// 통과한 시도 중 가장 짧은 시간의 시도가 시간·힌트·풀이 사용을 정하고(시간이 없는 기록은 뒤로), 시도 수는 전체다.
export function summarizeQuestAttempts(mine: CompletionAttempt[]): { seconds: number; hintUsed: boolean; solutionUsed: boolean; attempts: number } | null {
    const passed = mine.filter((a) => a.passed)
    const best = [...passed].sort((a, b) => (a.elapsedSec ?? Infinity) - (b.elapsedSec ?? Infinity))[0]
    if (!best) return null
    return { seconds: best.elapsedSec ?? 0, hintUsed: best.hintUsed, solutionUsed: best.solutionUsed, attempts: mine.length }
}

/**
 * 이 세션의 채점 기록만으로 세트를 완료했는지 판단하고, 완료했으면 요약을 만든다.
 * 세트의 모든 퀘스트에 통과한 시도가 하나라도 있어야 한다. 아니면 null.
 */
export function buildCompletion(quests: CompletionQuest[], attempts: CompletionAttempt[]): Completion | null {
    if (quests.length === 0) return null
    const detail: CompletionQuestDetail[] = []
    for (const q of [...quests].sort((a, b) => a.orderIndex - b.orderIndex)) {
        const mine = attempts.filter((a) => a.questId === q.questId)
        const summary = summarizeQuestAttempts(mine)
        if (!summary) return null
        detail.push({ questId: q.questId, orderIndex: q.orderIndex, title: q.title, ...summary, ...(q.kind ? { kind: q.kind } : {}), wrong: mine.some((a) => !a.passed) })
    }
    return {
        questCount: detail.length,
        totalSeconds: detail.reduce((sum, d) => sum + d.seconds, 0),
        hintFreeCount: detail.filter((d) => !d.hintUsed).length,
        solutionFreeCount: detail.filter((d) => !d.solutionUsed).length,
        firstTryCount: detail.filter((d) => d.attempts === 1).length, // 첫 시도에 맞힌 문제 (XP 한 번에 맞히기)
        detail,
    }
}

// 이번 완료로 얻은 XP(항목별 parts, 합계 gain)와 레벨 변화. 새로 저장했을 때만 있다(같은 세션의 중복 요청이면 없다). docs/specs/spec_xp_rules_v2.md
export interface CompletionXp { gain: number; parts: XpPart[]; prevLevel: LevelInfo; level: LevelInfo }
export type CompleteResult = { recorded: true; completion: Completion; xp?: CompletionXp } | { recorded: false }

// 같은 사람의 "완료 저장 + XP 계산"을 한 줄로 세운다. 동시에 두 세트를 끝내면(탭 두 개) 작은 id 의 완료가 아직 저장 중일 때
// 다른 쪽이 이력을 읽어 완료 화면 XP 가 나중 집계와 달라질 수 있어서다 (2026-12-01 Codex 점검). 백엔드는 한 프로세스라 메모리 잠금으로 충분하다.
const userLocks = new Map<number, Promise<unknown>>()
export function withUserLock<T>(userId: number, fn: () => Promise<T>): Promise<T> {
    const prev = userLocks.get(userId) ?? Promise.resolve()
    const run = prev.then(fn, fn)
    const tail = run.catch(() => {})
    userLocks.set(userId, tail)
    void tail.then(() => { if (userLocks.get(userId) === tail) userLocks.delete(userId) })
    return run
}

/** 서버가 quest_attempt 로 직접 확인한 뒤에만 저장한다 (화면의 요청만 믿지 않는다). 같은 세션의 중복 요청은 한 번만 저장된다. */
export async function recordSetCompletion(userId: number, questSetId: number, sessionId: string): Promise<CompleteResult> {
    const [questRows] = await db.query(
        'SELECT id, order_index, title, kind FROM quest WHERE quest_set_id = ? ORDER BY order_index',
        [questSetId]) as any[]
    const quests: CompletionQuest[] = (questRows as any[]).map((q) => ({ questId: q.id, orderIndex: q.order_index, title: q.title, kind: q.kind }))

    const [attemptRows] = await db.query(
        `SELECT quest_id, passed, elapsed_sec, hint_used, solution_used
         FROM quest_attempt WHERE user_id = ? AND quest_set_id = ? AND session_id = ?`,
        [userId, questSetId, sessionId]) as any[]
    const attempts: CompletionAttempt[] = (attemptRows as any[]).map((a) => ({
        questId: a.quest_id,
        passed: Boolean(a.passed),
        elapsedSec: a.elapsed_sec === null ? null : Number(a.elapsed_sec),
        hintUsed: Boolean(a.hint_used),
        solutionUsed: Boolean(a.solution_used),
    }))

    const completion = buildCompletion(quests, attempts)
    if (!completion) return { recorded: false }
    const terminalCount = (questRows as any[]).filter((q) => q.kind === 'terminal').length // 완료할 때의 실습 문제 수 (XP 기본값)
    const choiceCount = (questRows as any[]).filter((q) => q.kind === 'choice').length // 완료할 때의 객관식 문제 수 (XP 3판)

    return withUserLock(userId, async (): Promise<CompleteResult> => {
    const [inserted] = await db.query(
        `INSERT IGNORE INTO set_completion
           (user_id, quest_set_id, session_id, quest_count, total_seconds, hint_free_count, solution_free_count, terminal_count, choice_count, first_try_count, detail)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        [userId, questSetId, sessionId, completion.questCount, completion.totalSeconds,
         completion.hintFreeCount, completion.solutionFreeCount, terminalCount, choiceCount, completion.firstTryCount, JSON.stringify(completion.detail)]) as any[]
    if (!inserted?.affectedRows) return { recorded: true, completion }

    // 이 사람의 전체 기록을 규칙대로 훑어 방금 저장한 완료가 얻은 XP 를 항목별로 본다 (XP 규칙의 기준은 xp.ts)
    const [rows] = await db.query(
        `SELECT ${recColumns('c')} FROM set_completion c WHERE c.user_id = ? ORDER BY c.id`, [userId]) as any[]
    // 같은 사람의 다른 세션이 바로 뒤에 저장할 수 있으니 '마지막 행'이 아니라 방금 저장한 id 로 찾는다
    const gains = xpGains((rows as any[]).map(toRec))
    const at = gains.findIndex((g) => g.id === inserted.insertId)
    if (at < 0) return { recorded: true, completion }
    const before = gains.slice(0, at).reduce((sum, g) => sum + g.total, 0), mine = gains[at]!
    return { recorded: true, completion, xp: { gain: mine.total, parts: mine.parts, prevLevel: levelInfo(before), level: levelInfo(before + mine.total) } }
    })
}
