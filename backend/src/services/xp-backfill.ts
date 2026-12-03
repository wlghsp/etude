import { db } from '../db.js'

// XP 2판 저장값 채우기 (docs/specs/spec_xp_rules_v2.md). 마이그레이션(2026-11-24_xp_rules_v2.sql)이 옛 기록을 채운 뒤에도,
// 배포 중 백엔드가 바뀌기 전 옛 백엔드가 저장한 완료는 두 칸이 비어 있다. 새 백엔드가 시작할 때 한 번 같은 방법으로 채워 저장한다
// (그 뒤로는 세트 구성이 바뀌어도 그 완료의 XP 가 바뀌지 않는다). 빈 칸만 건드리므로 여러 번 실행해도 안전하다.
const FILL_TERMINAL = `
    UPDATE set_completion sc
    SET sc.terminal_count = LEAST(sc.quest_count, (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = sc.quest_set_id AND q.kind = 'terminal'))
    WHERE sc.terminal_count IS NULL`
const FILL_FIRST_TRY = `
    UPDATE set_completion sc
    SET sc.first_try_count = IF(JSON_VALID(sc.detail),
        (SELECT COUNT(*) FROM JSON_TABLE(sc.detail, '$[*]' COLUMNS (attempts INT PATH '$.attempts')) AS d WHERE d.attempts = 1), 0)
    WHERE sc.first_try_count IS NULL`
// XP 3판 (docs/specs/spec_xp_rules_v3.md): 객관식 수는 지금 세트 구성으로, 실습 뒤 남은 문제 수를 넘지 않게 (실습 수를 먼저 채운다)
const FILL_CHOICE = `
    UPDATE set_completion sc
    SET sc.choice_count = LEAST(sc.quest_count - COALESCE(sc.terminal_count, 0), (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = sc.quest_set_id AND q.kind = 'choice'))
    WHERE sc.choice_count IS NULL`

/** 빈 칸을 채운다. UPDATE 는 하나씩 따로 실행한다(하나가 실패해도 다른 하나는 채운다). 모두 성공하면 true. */
export async function fillXpColumns(): Promise<boolean> {
    let ok = true, n = 0
    for (const sql of [FILL_TERMINAL, FILL_FIRST_TRY, FILL_CHOICE]) {
        try {
            const [r] = await db.query(sql) as any[]
            n += Number(r?.affectedRows ?? 0)
        } catch (err) {
            ok = false
            console.error('[xp] 빈 XP 저장값 채우기 실패 (다시 시도한다. 그동안은 읽을 때 같은 방법으로 계산한다):', err)
        }
    }
    if (n > 0) console.log(`[xp] 빈 XP 저장값 ${n}칸을 채웠습니다`)
    return ok
}

/** 서버 시작 때 한 번 채우고, 실패하면 everyMs 간격으로 최대 retries 번 다시 시도한다 (기본 5분 간격, 1시간). 서버 시작은 막지 않는다. */
export async function scheduleXpFill(everyMs = 5 * 60 * 1000, retries = 12): Promise<void> {
    if (await fillXpColumns()) return
    let left = retries
    const retry = async () => {
        if (await fillXpColumns() || --left <= 0) return
        setTimeout(retry, everyMs).unref?.()
    }
    setTimeout(retry, everyMs).unref?.()
}
