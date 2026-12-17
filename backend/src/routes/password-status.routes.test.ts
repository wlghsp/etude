// 처음 받은 비밀번호를 안 바꾼 사람에게 안내 띠를 띄우기 위한 조회 (2026-11-30)
import { describe, it, expect, beforeAll, afterAll, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

const mem = vi.hoisted(() => ({ rows: {} as Record<number, { password_changed_at: string | null; is_guest?: number }> }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, params: any[] = []) => {
            if (sql.trim().startsWith('SELECT') && sql.includes('FROM user WHERE id')) {
                const r = mem.rows[Number(params[0])]
                return [r ? [r] : []]
            }
            return [[]]
        }),
    },
}))

import { buildApp } from '../app.js'

const auth = (userId: number) => ({ authorization: `Bearer ${jwt.sign({ userId, name: 't', email: 't@example.com', role: 'member' }, 'test-secret')}` })

describe('GET /me/password-status', () => {
    let app: FastifyInstance
    beforeAll(async () => {
        mem.rows = { 1: { password_changed_at: null }, 2: { password_changed_at: '2026-11-30 09:00:00' }, 3: { password_changed_at: null, is_guest: 1 } }
        app = await buildApp()
    })
    afterAll(async () => { await app.close() })

    it('아직 안 바꾼 사람은 changed: false', async () => {
        const r = await app.inject({ method: 'GET', url: '/me/password-status', headers: auth(1) })
        expect(r.statusCode).toBe(200)
        expect(r.json()).toEqual({ changed: false, kept: false, guest: false })
    })

    it('바꾼 사람은 changed: true', async () => {
        const r = await app.inject({ method: 'GET', url: '/me/password-status', headers: auth(2) })
        expect(r.json()).toEqual({ changed: true, kept: false, guest: false })
    })

    // 손님 계정은 여럿이 함께 쓰므로 비밀번호를 바꿀 수 없다 (docs/specs/spec_guest_account.md)
    it('손님 계정은 guest: true', async () => {
        const r = await app.inject({ method: 'GET', url: '/me/password-status', headers: auth(3) })
        expect(r.json()).toEqual({ changed: false, kept: false, guest: true })
    })

    it('손님 계정이 비밀번호를 바꾸려 하면 403 이고 이유를 알려 준다', async () => {
        const r = await app.inject({ method: 'PATCH', url: '/me/password', headers: auth(3), payload: { currentPassword: 'a', newPassword: 'b' } })
        expect(r.statusCode).toBe(403)
        expect(r.json().error).toContain('손님 계정')
    })

    it('로그인하지 않으면 401', async () => {
        const r = await app.inject({ method: 'GET', url: '/me/password-status' })
        expect(r.statusCode).toBe(401)
    })
})
