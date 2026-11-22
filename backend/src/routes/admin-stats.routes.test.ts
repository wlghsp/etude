// 관리자 이용 통계 API (docs/specs/spec_admin_stats.md 의 수용 조건 1~4)
// SQL 계산 자체는 임시 DB 에 넣은 고정 데이터로 따로 확인한다. 여기서는 접근 제어, 응답 형식, 개인 정보 제외, 빈 데이터를 본다.
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

const mem = vi.hoisted(() => ({ calls: [] as string[], summary: null as any }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            mem.calls.push(s)
            if (s.includes('login_event')) return [mem.summary ? [mem.summary] : []]
            return [[]]
        }),
    },
}))

import { buildApp } from '../app.js'

const auth = (role: string) => ({ authorization: `Bearer ${jwt.sign({ userId: 1, name: 't', email: 't@example.com', role }, 'test-secret')}` })

// mysql2 는 COUNT·SUM 을 문자열(또는 NULL)로 돌려줄 수 있다
const SUMMARY = {
    members: 24, first_login: '10', password_changed: 6,
    active_login_7d: '8', active_learning_7d: '7',
    completions_total: '40', completions_7d: '25', completion_people: '9',
    seconds_total: '36000', seconds_7d: '20000',
    feedback_total: 5, feedback_7d: '3',
    by_category: '[{"category": "리눅스", "count": 30}, {"category": "k8s", "count": 10}]',
}

describe('관리자 이용 통계 API', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => { mem.calls.length = 0; mem.summary = SUMMARY })

    it('1. 관리자는 정의된 형식의 숫자를 받는다', async () => {
        const r = await app.inject({ method: 'GET', url: '/admin/stats', headers: auth('admin') })
        expect(r.statusCode).toBe(200)
        const body = r.json()
        expect(typeof body.generatedAt).toBe('string')
        expect(body).toMatchObject({
            members: 24, firstLogin: 10, passwordChanged: 6,
            weeklyActive: { login: 8, learning: 7 },
            completions: { total: 40, last7d: 25, people: 9 },
            learningSeconds: { total: 36000, last7d: 20000 },
            byCategory: [{ category: '리눅스', count: 30 }, { category: 'k8s', count: 10 }],
            feedback: { total: 5, last7d: 3 },
        })
    })

    it('1. 계산은 member 만, 최근 7일 기준으로 한다', async () => {
        await app.inject({ method: 'GET', url: '/admin/stats', headers: auth('admin') })
        const sql = mem.calls.join('\n')
        expect(sql).toMatch(/role = 'member'/)
        expect(sql).toMatch(/INTERVAL 7 DAY/)
        // 합계와 분야별 건수가 어긋나지 않게 한 문장으로 읽는다 (읽기만 한다)
        expect(mem.calls).toHaveLength(1)
        expect(mem.calls[0]).toMatch(/^SELECT/)
    })

    it('2. member 는 403, 토큰이 없으면 401 이다', async () => {
        expect((await app.inject({ method: 'GET', url: '/admin/stats', headers: auth('member') })).statusCode).toBe(403)
        expect((await app.inject({ method: 'GET', url: '/admin/stats' })).statusCode).toBe(401)
        expect(mem.calls).toHaveLength(0)
    })

    it('3. 응답에 이름·이메일·사용자 id 가 없다', async () => {
        const r = await app.inject({ method: 'GET', url: '/admin/stats', headers: auth('admin') })
        expect(r.statusCode).toBe(200)
        const text = r.body
        expect(text).not.toMatch(/"(name|email|userId|user_id|id)"/)
        expect(text).not.toMatch(/@example\.com/)
    })

    it('4. 데이터가 없으면 모두 0 이고 분야 목록은 빈 배열이다', async () => {
        mem.summary = {
            members: 0, first_login: 0, password_changed: 0, active_login_7d: 0, active_learning_7d: 0,
            completions_total: 0, completions_7d: null, completion_people: 0, seconds_total: null, seconds_7d: null,
            feedback_total: 0, feedback_7d: null, by_category: null,
        }
        const body = (await app.inject({ method: 'GET', url: '/admin/stats', headers: auth('admin') })).json()
        expect(body).toMatchObject({
            members: 0, firstLogin: 0, passwordChanged: 0,
            weeklyActive: { login: 0, learning: 0 },
            completions: { total: 0, last7d: 0, people: 0 },
            learningSeconds: { total: 0, last7d: 0 },
            byCategory: [],
            feedback: { total: 0, last7d: 0 },
        })
    })
})
