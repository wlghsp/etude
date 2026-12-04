import { db } from '../db.js'

// 힌트·풀이 사용 기록 (docs/specs/spec_anti_cheat.md 1절). 화면이 보내는 hintUsed·solutionUsed 는 믿지 않고,
// 서버가 글을 내줄 때 남긴 이 기록으로 채점 기록의 힌트·풀이 사용을 정한다.

export type AidKind = 'hint' | 'solution'
export interface AidQuest { questId: number; questSetId: number; kind: string; hint: string | null; solution: string | null }

/** 힌트·풀이 글과 소속 세트 (없는 문제는 null) */
export async function getAidQuest(questId: number): Promise<AidQuest | null> {
    const [rows] = await db.query('SELECT id, quest_set_id, kind, hint, solution FROM quest WHERE id = ?', [questId]) as any[]
    const r = (rows as any[])[0]
    if (!r) return null
    return { questId: r.id, questSetId: r.quest_set_id, kind: r.kind, hint: r.hint ?? null, solution: r.solution ?? null }
}

/** 사용을 남긴다. 같은 사람·문제·세션·종류는 한 번만 */
export async function recordAid(userId: number, questId: number, questSetId: number, sessionId: string, kind: AidKind): Promise<void> {
    await db.query(
        'INSERT IGNORE INTO quest_aid (user_id, quest_id, quest_set_id, session_id, kind) VALUES (?, ?, ?, ?, ?)',
        [userId, questId, questSetId, sessionId, kind])
}

/** 이 세션에서 이 문제에 힌트·풀이를 썼나 (채점 기록에 남길 값) */
export async function aidFlags(userId: number, questId: number, sessionId: string): Promise<{ hintUsed: boolean; solutionUsed: boolean }> {
    const [rows] = await db.query(
        'SELECT kind FROM quest_aid WHERE user_id = ? AND quest_id = ? AND session_id = ?',
        [userId, questId, sessionId]) as any[]
    const kinds = new Set((rows as any[]).map((r) => r.kind))
    return { hintUsed: kinds.has('hint'), solutionUsed: kinds.has('solution') }
}

/** 이 세션에서 이 문제를 이미 통과했나 (맞힌 뒤 모범 풀이는 사용으로 치지 않는다) */
export async function passedInSession(userId: number, questId: number, sessionId: string): Promise<boolean> {
    const [rows] = await db.query(
        'SELECT 1 FROM quest_attempt WHERE user_id = ? AND quest_id = ? AND session_id = ? AND passed = 1 LIMIT 1',
        [userId, questId, sessionId]) as any[]
    return (rows as any[]).length > 0
}
