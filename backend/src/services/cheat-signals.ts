import { db } from '../db.js'

// 관리자 의심 신호 (docs/specs/spec_anti_cheat.md 4절). 학습자를 자동으로 벌하지 않고, 관리자가 볼 신호만 만든다.

const PASTE_MIN = 30 // 한 덩어리 입력이 이 글자 수 이상이면 붙여넣기 (키를 칠 때는 한 글자, 방향키도 몇 글자씩 온다)
const PASTE_GAP_MS = 2000 // 한 터미널 연결에서 이 간격 안의 붙여넣기는 다시 남기지 않는다
const FAST_SEC_PER_QUESTION = 5 // 서버 시각으로 문제당 이보다 빨리 끝낸 완료

/** 터미널 입력 한 덩어리가 붙여넣기인가. 크기 조정 메시지는 아니다 */
export function isPaste(input: string): boolean {
    if (input.startsWith('{') && input.includes('"type":"resize"')) return false
    return input.length >= PASTE_MIN
}

/** 한 터미널 연결의 붙여넣기 기록기. 글자 수만 남기고 입력 내용은 저장하지 않는다. 기록 실패는 무시한다 (입력 전달을 막지 않는다) */
export function pasteRecorder(info: { userId: number; questId: number; questSetId: number }, now: () => number = Date.now) {
    let last = -Infinity
    return (input: string) => {
        if (!isPaste(input)) return
        const t = now()
        if (t - last < PASTE_GAP_MS) return
        last = t
        db.query('INSERT INTO terminal_paste (user_id, quest_id, quest_set_id, chars) VALUES (?, ?, ?, ?)',
            [info.userId, info.questId, info.questSetId, input.length])
            .catch((e: unknown) => console.error('[paste] 기록 실패:', e))
    }
}

export interface CheatSignal { userId: number; name: string; email: string; completions: number; fastCompletions: number; pastes: number; pastesWithoutSolution: number }

const SINCE = 'NOW() - INTERVAL 30 DAY'
// 빠른 완료: 그 세션의 첫 채점부터 완료 저장까지(서버 시각)가 문제당 FAST_SEC_PER_QUESTION 초 미만. 화면이 보내는 시간은 쓰지 않는다
// 풀이 없이 붙여넣기: 붙여넣기 시각까지 그 세트에서 풀이를 본 기록이 없다 (터미널은 세트에 한 연결이라 세트 단위)
const SIGNALS_SQL = `
SELECT u.id, u.name, u.email,
  (SELECT COUNT(*) FROM set_completion c WHERE c.user_id = u.id AND c.completed_at >= ${SINCE}) AS completions,
  (SELECT COUNT(*) FROM set_completion c WHERE c.user_id = u.id AND c.completed_at >= ${SINCE} AND c.quest_count > 0
     AND TIMESTAMPDIFF(SECOND,
       (SELECT MIN(a.attempted_at) FROM quest_attempt a WHERE a.user_id = c.user_id AND a.quest_set_id = c.quest_set_id AND a.session_id = c.session_id),
       c.completed_at) < c.quest_count * ${FAST_SEC_PER_QUESTION}) AS fast_completions,
  (SELECT COUNT(*) FROM terminal_paste p WHERE p.user_id = u.id AND p.pasted_at >= ${SINCE}) AS pastes,
  (SELECT COUNT(*) FROM terminal_paste p WHERE p.user_id = u.id AND p.pasted_at >= ${SINCE}
     AND NOT EXISTS (SELECT 1 FROM quest_aid d WHERE d.user_id = p.user_id AND d.quest_set_id = p.quest_set_id AND d.kind = 'solution' AND d.used_at <= p.pasted_at)) AS pastes_without_solution
FROM user u
WHERE u.role = 'member'
HAVING fast_completions > 0 OR pastes > 0`

/** 최근 30일 member 중 신호가 있는 사람, 신호 많은 순 */
export async function getCheatSignals(): Promise<{ users: CheatSignal[] }> {
    const [rows] = await db.query(SIGNALS_SQL) as any[]
    const users: CheatSignal[] = (rows as any[]).map((r) => ({
        userId: Number(r.id), name: String(r.name), email: String(r.email), completions: Number(r.completions ?? 0),
        fastCompletions: Number(r.fast_completions ?? 0), pastes: Number(r.pastes ?? 0), pastesWithoutSolution: Number(r.pastes_without_solution ?? 0),
    }))
    const weight = (u: CheatSignal) => u.fastCompletions + u.pastesWithoutSolution
    users.sort((a, b) => weight(b) - weight(a) || b.pastes - a.pastes || a.name.localeCompare(b.name))
    return { users }
}
