// 관리자 이용 통계 (docs/specs/spec_admin_stats.md). member 만 세고, "최근 7일"은 NOW() 기준 7일이다.
// 개인을 식별할 수 있는 값(이름·이메일·id)은 돌려주지 않는다. 인원 수와 합계만.
import { db } from '../db.js'

const MEMBER = "SELECT id FROM user WHERE role = 'member'"
const RECENT = 'NOW() - INTERVAL 7 DAY'

export const STATS_SUMMARY_SQL = `
SELECT
  (SELECT COUNT(*) FROM user WHERE role = 'member') AS members,
  (SELECT COUNT(DISTINCT user_id) FROM login_event WHERE user_id IN (${MEMBER})) AS first_login,
  (SELECT COUNT(*) FROM user WHERE role = 'member' AND password_changed_at IS NOT NULL) AS password_changed,
  (SELECT COUNT(DISTINCT user_id) FROM login_event WHERE user_id IN (${MEMBER}) AND logged_in_at >= ${RECENT}) AS active_login_7d,
  (SELECT COUNT(DISTINCT user_id) FROM quest_attempt WHERE user_id IN (${MEMBER}) AND attempted_at >= ${RECENT}) AS active_learning_7d,
  (SELECT COUNT(*) FROM set_completion WHERE user_id IN (${MEMBER})) AS completions_total,
  (SELECT COUNT(*) FROM set_completion WHERE user_id IN (${MEMBER}) AND completed_at >= ${RECENT}) AS completions_7d,
  (SELECT COUNT(DISTINCT user_id) FROM set_completion WHERE user_id IN (${MEMBER})) AS completion_people,
  (SELECT SUM(total_seconds) FROM set_completion WHERE user_id IN (${MEMBER})) AS seconds_total,
  (SELECT SUM(total_seconds) FROM set_completion WHERE user_id IN (${MEMBER}) AND completed_at >= ${RECENT}) AS seconds_7d,
  (SELECT COUNT(*) FROM feedback) AS feedback_total,
  (SELECT COUNT(*) FROM feedback WHERE created_at >= ${RECENT}) AS feedback_7d,
  (SELECT JSON_ARRAYAGG(JSON_OBJECT('category', t.category, 'count', t.cnt) ORDER BY t.cnt DESC, t.category)
     FROM (SELECT qs.category, COUNT(*) AS cnt
             FROM set_completion sc JOIN quest_set qs ON qs.id = sc.quest_set_id
            WHERE sc.user_id IN (${MEMBER})
            GROUP BY qs.category) t) AS by_category`
// 분야별 완료도 같은 문장 안에서 센다: 문장 하나는 한 시점의 데이터를 읽으므로 합계와 분야별 건수가 어긋나지 않는다

export interface AdminStats {
    generatedAt: string
    members: number
    firstLogin: number
    passwordChanged: number
    weeklyActive: { login: number; learning: number }
    completions: { total: number; last7d: number; people: number }
    learningSeconds: { total: number; last7d: number }
    byCategory: Array<{ category: string; count: number }>
    feedback: { total: number; last7d: number }
}

// mysql2 는 COUNT·SUM 을 문자열로, 행이 없으면 SUM 을 NULL 로 돌려준다
const n = (v: unknown) => Number(v ?? 0) || 0

export async function getAdminStats(): Promise<AdminStats> {
    const [[s = {}]] = await db.query(STATS_SUMMARY_SQL) as any[]
    // MariaDB 의 JSON 은 문자열로 온다. 완료가 없으면 NULL.
    const cats = typeof s.by_category === 'string' ? JSON.parse(s.by_category) : (s.by_category ?? [])
    return {
        generatedAt: new Date().toISOString(),
        members: n(s.members),
        firstLogin: n(s.first_login),
        passwordChanged: n(s.password_changed),
        weeklyActive: { login: n(s.active_login_7d), learning: n(s.active_learning_7d) },
        completions: { total: n(s.completions_total), last7d: n(s.completions_7d), people: n(s.completion_people) },
        learningSeconds: { total: n(s.seconds_total), last7d: n(s.seconds_7d) },
        byCategory: (cats as any[]).map((c) => ({ category: String(c.category), count: n(c.count) })),
        feedback: { total: n(s.feedback_total), last7d: n(s.feedback_7d) },
    }
}

// ── 사용자별 이용 현황 (docs/specs/spec_admin_user_usage.md) ─────────────────────────────
// 관리자 화면에만 보인다. member 만, 이미 쌓이는 로그인·시도·완료 기록만 읽는다.
// 시각은 DB 가 기록한 그대로(UTC — 운영 DB 의 system_time_zone 이 UTC 임을 2026-11-24 확인, 기록은 CURRENT_TIMESTAMP)
// SQL 안에서 'Z' 를 붙인 ISO 문자열로 만든다. 드라이버가 백엔드의 로컬 시간대로 해석하지 않게 하려는 것이다.
const ISO_UTC = `'%Y-%m-%dT%H:%i:%sZ'`
export const USER_USAGE_SQL = `
SELECT u.id, u.name, u.email,
  DATE_FORMAT((SELECT MAX(le.logged_in_at) FROM login_event le WHERE le.user_id = u.id), ${ISO_UTC}) AS last_login_at,
  (SELECT COUNT(*) FROM login_event le WHERE le.user_id = u.id AND le.logged_in_at >= ${RECENT}) AS logins_7d,
  (SELECT COUNT(*) FROM set_completion sc WHERE sc.user_id = u.id) AS completions_total,
  (SELECT COUNT(*) FROM set_completion sc WHERE sc.user_id = u.id AND sc.completed_at >= ${RECENT}) AS completions_7d,
  (SELECT SUM(sc.total_seconds) FROM set_completion sc WHERE sc.user_id = u.id) AS seconds_total,
  DATE_FORMAT(NULLIF(GREATEST(
    COALESCE((SELECT MAX(qa.attempted_at) FROM quest_attempt qa WHERE qa.user_id = u.id), '1000-01-01'),
    COALESCE((SELECT MAX(sc.completed_at) FROM set_completion sc WHERE sc.user_id = u.id), '1000-01-01')
  ), '1000-01-01'), ${ISO_UTC}) AS last_activity_at
FROM user u WHERE u.role = 'member'`

// 분야별 완료는 사용자·분야로 묶어 따로 가져온다 (MariaDB 10.6 은 파생 테이블 안에서 바깥 열 u.id 를 참조하지 못한다)
export const USER_CATEGORY_SQL = `
SELECT sc.user_id, qs.category, COUNT(*) AS cnt
FROM set_completion sc JOIN quest_set qs ON qs.id = sc.quest_set_id
WHERE sc.user_id IN (${MEMBER})
GROUP BY sc.user_id, qs.category`

export interface UserUsage {
    userId: number; name: string; email: string
    lastLoginAt: string | null; logins7d: number
    completionsTotal: number; completions7d: number; secondsTotal: number
    categories: Array<{ category: string; count: number }>
    lastActivityAt: string | null
}

const iso = (v: unknown) => (v == null ? null : new Date(v as string | Date).toISOString())

export async function getUserUsage(): Promise<{ generatedAt: string; users: UserUsage[] }> {
    // 합계와 분야별 건수를 같은 읽기 시점에서 계산한다(그 사이 완료가 저장돼 한 행 안의 숫자가 어긋나지 않게)
    const conn = await db.getConnection()
    let rows: any[] = []
    let catRows: any[] = []
    try {
        // 두 조회가 같은 읽기 시점을 보려면 REPEATABLE READ 여야 한다(세션 기본값에 기대지 않는다). 다음 트랜잭션 하나에만 적용된다
        await conn.query('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        await conn.query('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        ;[rows] = await conn.query(USER_USAGE_SQL) as any[]
        ;[catRows] = await conn.query(USER_CATEGORY_SQL) as any[]
        await conn.query('COMMIT')
    } catch (err) {
        await conn.query('ROLLBACK').catch(() => {})
        throw err
    } finally {
        conn.release()
    }
    const cats = new Map<number, Array<{ category: string; count: number }>>()
    for (const c of catRows as any[]) {
        const list = cats.get(Number(c.user_id)) ?? []
        list.push({ category: String(c.category), count: n(c.cnt) })
        cats.set(Number(c.user_id), list)
    }
    const users: UserUsage[] = (rows as any[]).map((r) => ({
        userId: Number(r.id), name: String(r.name), email: String(r.email),
        lastLoginAt: iso(r.last_login_at), logins7d: n(r.logins_7d),
        completionsTotal: n(r.completions_total), completions7d: n(r.completions_7d), secondsTotal: n(r.seconds_total),
        categories: (cats.get(Number(r.id)) ?? []).sort((a, b) => b.count - a.count || a.category.localeCompare(b.category)),
        lastActivityAt: iso(r.last_activity_at),
    }))
    // 로그인한 적 있는 사람을 먼저(마지막 활동 — 학습, 없으면 로그인 — 최근 순), 로그인 기록이 없는 사람은 그 아래 묶음(같은 기준)
    const key = (u: UserUsage) => u.lastActivityAt ?? u.lastLoginAt ?? ''
    const group = (u: UserUsage) => (u.lastLoginAt ? 0 : 1)
    users.sort((a, b) => group(a) - group(b) || key(b).localeCompare(key(a)) || a.name.localeCompare(b.name))
    return { generatedAt: new Date().toISOString(), users }
}
