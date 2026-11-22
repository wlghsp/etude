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
