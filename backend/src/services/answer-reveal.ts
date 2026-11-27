import { db } from '../db.js'
import { limitOf } from './set-run.js'

// 순서·빈칸 정답 보기의 조건 (docs/specs/spec_question_types.md "정답 보기")

/** 이 사람이 이 세션에서 이 문제를 틀린 횟수 */
export async function failedAttempts(userId: number, questId: number, sessionId: string): Promise<number> {
    const [rows] = await db.query(
        'SELECT COUNT(*) AS n FROM quest_attempt WHERE user_id = ? AND quest_id = ? AND session_id = ? AND passed = 0',
        [userId, questId, sessionId]) as any[]
    return Number((rows as any[])[0]?.n ?? 0)
}

/** 시간 제한 세트(시험형)인지. 판정은 채점(set-run)과 같은 기준: 제한 시간이 있으면 시험형 */
export async function isTimedSet(questSetId: number): Promise<boolean> {
    return (await limitOf(questSetId)) !== null
}

/** 이 세션으로 이미 세트를 끝냈는지. 끝난 세션에는 정답을 보여 주지 않는다 (진행 중 세션만) */
export async function sessionCompleted(userId: number, questSetId: number, sessionId: string): Promise<boolean> {
    const [rows] = await db.query(
        'SELECT 1 FROM set_completion WHERE user_id = ? AND quest_set_id = ? AND session_id = ? LIMIT 1',
        [userId, questSetId, sessionId]) as any[]
    return (rows as any[]).length > 0
}
