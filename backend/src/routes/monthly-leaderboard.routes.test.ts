// 월간 종합 순위 라우트 (docs/specs/spec_monthly_ranking.md 수용 조건 4)
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })
vi.mock('../services/monthly-ranking.js', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/monthly-ranking.js')>()),
    getMonthlyLeaderboard: vi.fn(),
}))

import { buildApp } from '../app.js'
import { MonthError, getMonthlyLeaderboard } from '../services/monthly-ranking.js'

const auth = (role = 'member') => ({ authorization: `Bearer ${jwt.sign({ userId: 7, name: 't', email: 't@example.com', role }, 'test-secret')}` })

describe('월간 종합 순위 라우트', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => vi.clearAllMocks())

    it('토큰이 없으면 401 이다', async () => {
        expect((await app.inject({ method: 'GET', url: '/leaderboard/monthly' })).statusCode).toBe(401)
        expect(getMonthlyLeaderboard).not.toHaveBeenCalled()
    })

    it('로그인한 사람은 내 id 와 고른 달로 순위를 받는다', async () => {
        vi.mocked(getMonthlyLeaderboard).mockResolvedValueOnce({ month: '2026-10' } as any)
        const res = await app.inject({ method: 'GET', url: '/leaderboard/monthly?month=2026-10', headers: auth() })

        expect(res.statusCode).toBe(200)
        expect(getMonthlyLeaderboard).toHaveBeenCalledWith(7, '2026-10', false)
    })

    it('관리자가 부르면 이메일을 함께 달라고 한다 (수용 조건 6)', async () => {
        vi.mocked(getMonthlyLeaderboard).mockResolvedValueOnce({ month: '2026-10' } as any)
        await app.inject({ method: 'GET', url: '/leaderboard/monthly', headers: auth('admin') })

        expect(getMonthlyLeaderboard).toHaveBeenCalledWith(7, undefined, true)
    })

    it('달 형식 오류·미래 달(MonthError)은 400 이다', async () => {
        vi.mocked(getMonthlyLeaderboard).mockRejectedValueOnce(new MonthError('아직 오지 않은 달입니다.'))
        const res = await app.inject({ method: 'GET', url: '/leaderboard/monthly?month=2099-01', headers: auth() })

        expect(res.statusCode).toBe(400)
    })
})
