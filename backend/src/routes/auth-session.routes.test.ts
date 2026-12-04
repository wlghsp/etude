// 로그인 유지 시간: 미사용 2시간, 최대 12시간 (docs/specs/spec_session_expiry.md)
import { describe, it, expect, beforeAll, afterAll, afterEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'
import bcrypt from 'bcrypt'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

const mem = vi.hoisted(() => ({ hash: '' }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string) => {
            if (sql.includes('FROM user WHERE email')) {
                return [[{ id: 7, name: 't', email: 't@example.com', password: mem.hash, role: 'member' }]]
            }
            return [[]]
        }),
    },
}))

import { buildApp } from '../app.js'

const H = 3600
const now = () => Math.floor(Date.now() / 1000)
const sign = (claims: object) => jwt.sign({ userId: 7, name: 't', email: 't@example.com', role: 'member', ...claims }, 'test-secret')
const bearer = (t: string) => ({ authorization: `Bearer ${t}` })

describe('로그인 유지 시간', () => {
    let app: FastifyInstance
    beforeAll(async () => {
        mem.hash = await bcrypt.hash('pw', 4)
        app = await buildApp()
    })
    afterAll(async () => { await app.close() })
    afterEach(() => { vi.useRealTimers() })

    it('로그인 토큰은 2시간짜리이고 loginAt 이 들어 있다', async () => {
        const r = await app.inject({ method: 'POST', url: '/auth/login', payload: { email: 't@example.com', password: 'pw' } })
        expect(r.statusCode).toBe(200)
        const p = jwt.decode(r.json().token) as any
        expect(p.exp - p.iat).toBe(2 * H)
        expect(p.loginAt).toBe(p.iat)
    })

    it('연장하면 loginAt 을 유지하고 지금부터 2시간', async () => {
        const loginAt = now() - 3 * H
        const r = await app.inject({ method: 'POST', url: '/auth/refresh', headers: bearer(sign({ loginAt })) })
        expect(r.statusCode).toBe(200)
        const p = jwt.decode(r.json().token) as any
        expect(p.loginAt).toBe(loginAt)
        expect(Math.abs(p.exp - (now() + 2 * H))).toBeLessThanOrEqual(2)
    })

    it('연장해도 로그인 뒤 12시간을 넘지 않는다', async () => {
        const loginAt = now() - (11 * H + 30 * 60)
        const r = await app.inject({ method: 'POST', url: '/auth/refresh', headers: bearer(sign({ loginAt })) })
        expect(r.statusCode).toBe(200)
        expect((jwt.decode(r.json().token) as any).exp).toBe(loginAt + 12 * H)
    })

    it('로그인 뒤 12시간이 지난 토큰은 exp 가 남아 있어도 거부한다', async () => {
        const t = sign({ loginAt: now() - 12 * H - 1, exp: now() + H })
        expect((await app.inject({ method: 'GET', url: '/me', headers: bearer(t) })).statusCode).toBe(401)
        expect((await app.inject({ method: 'POST', url: '/auth/refresh', headers: bearer(t) })).statusCode).toBe(401)
    })

    it('loginAt 이 없는 옛 토큰은 iat 기준으로 12시간에서 끊긴다', async () => {
        const old = sign({ iat: now() - 13 * H, exp: now() + 11 * H })
        expect((await app.inject({ method: 'GET', url: '/me', headers: bearer(old) })).statusCode).toBe(401)
        const fresh = sign({ iat: now() - H, exp: now() + 23 * H })
        expect((await app.inject({ method: 'GET', url: '/me', headers: bearer(fresh) })).statusCode).toBe(200)
    })

    it('토큰 없이 연장하면 401', async () => {
        expect((await app.inject({ method: 'POST', url: '/auth/refresh' })).statusCode).toBe(401)
    })
})
