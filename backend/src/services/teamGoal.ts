import { db } from '../db.js'
import { rankedLearner } from './learners.js'

// 팀 공동 목표: 이번 주(월요일 시작) 일반 계정이 끝낸 세트 수를 다 함께 모은다. docs/specs/spec_motivation_round1.md

export interface TeamGoal { current: number; target: number; contributors: number; mine: number }

/** 일반 계정 1명당 주 2세트, 최소 10 */
export const teamTarget = (members: number) => Math.max(10, members * 2)

export async function getTeamGoal(userId: number): Promise<TeamGoal> {
    const [memberRows] = await db.query(`SELECT COUNT(*) AS members FROM user WHERE ${rankedLearner('user')}`) as any[]
    const [rows] = await db.query(`
        SELECT c.user_id, COUNT(*) AS n
        FROM set_completion c JOIN user u ON u.id = c.user_id
        WHERE ${rankedLearner('u')} AND YEARWEEK(c.completed_at, 3) = YEARWEEK(CURDATE(), 3)
        GROUP BY c.user_id`) as any[]
    const list = rows as any[]
    return {
        current: list.reduce((sum, r) => sum + Number(r.n), 0),
        target: teamTarget(Number((memberRows as any[])[0]?.members ?? 0)),
        contributors: list.length,
        mine: Number(list.find((r) => r.user_id === userId)?.n ?? 0),
    }
}
