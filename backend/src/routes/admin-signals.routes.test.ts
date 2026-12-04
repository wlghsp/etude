// 관리자 의심 신호 API 접근 제어 (docs/specs/spec_anti_cheat.md 4절, 수용 조건 9)
import { describe, it, expect, beforeAll, afterAll, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })
vi.mock('../db.js', () => ({ db: { query: vi.fn(async () => [[]]) } }))

import { buildApp } from '../app.js'

const auth = (role: string) => ({ authorization: `Bearer ${jwt.sign({ userId: 1, name: 't', email: 't@example.com', role }, 'test-secret')}` })

describe('GET /admin/stats/signals', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })

    it('토큰이 없으면 401, member 는 403, admin 은 목록을 받는다', async () => {
        expect((await app.inject({ method: 'GET', url: '/admin/stats/signals' })).statusCode).toBe(401)
        expect((await app.inject({ method: 'GET', url: '/admin/stats/signals', headers: auth('member') })).statusCode).toBe(403)
        const res = await app.inject({ method: 'GET', url: '/admin/stats/signals', headers: auth('admin') })
        expect(res.statusCode).toBe(200)
        expect(res.json()).toMatchObject({ users: [] })
    })
})
