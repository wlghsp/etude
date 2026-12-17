// "이대로 쓸게요"를 계정에 저장 (docs/specs/spec_password_nudge_keep.md 의 수용 조건 1~5, 7)
import { describe, it, expect, beforeAll, beforeEach, afterAll, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'
import fs from 'node:fs'
import path from 'node:path'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

// 메모리 DB: 이 기능이 쓰는 SQL 만 흉내 낸다
type Row = { id: number; password: string; password_changed_at: Date | null; password_nudge_kept_at: Date | null }
const mem = vi.hoisted(() => ({ users: [] as Row[] }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, params: any[] = []) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            const byId = (id: unknown) => mem.users.find((u) => u.id === Number(id))
            if (s.startsWith('SELECT') && s.includes('FROM user WHERE id')) {
                const u = byId(params[0])
                return [u ? [u] : []]
            }
            if (s === 'UPDATE user SET password_nudge_kept_at = COALESCE(password_nudge_kept_at, NOW()) WHERE id = ?') {
                const u = byId(params[0])
                if (u && u.password_nudge_kept_at === null) u.password_nudge_kept_at = new Date()
                return [{ affectedRows: u ? 1 : 0 }]
            }
            if (s.startsWith('UPDATE user SET password = ?')) {
                const u = byId(params[params.length - 1])!
                u.password = params[0]
                if (s.includes('password_changed_at = NULL')) u.password_changed_at = null
                if (s.includes('password_nudge_kept_at = NULL')) u.password_nudge_kept_at = null
                return [{ affectedRows: 1 }]
            }
            throw new Error(`예상하지 못한 SQL: ${s}`)
        }),
    },
}))

import { buildApp } from '../app.js'
const { resetPassword } = await import('../services/user.js')

const ROOT = path.resolve(__dirname, '../../..')
const auth = (userId: number) => ({ authorization: `Bearer ${jwt.sign({ userId, name: 't', email: 't@example.com', role: 'member' }, 'test-secret')}` })
const EARLIER = new Date('2026-12-01T00:00:00Z')

describe('"이대로 쓸게요" 서버 저장', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => {
        mem.users = [
            { id: 1, password: 'h1', password_changed_at: null, password_nudge_kept_at: null },
            { id: 2, password: 'h2', password_changed_at: null, password_nudge_kept_at: null },
            { id: 3, password: 'h3', password_changed_at: null, password_nudge_kept_at: EARLIER },
        ]
    })

    it('1. 부르면 그 사용자의 값만 현재 시각이 된다', async () => {
        const r = await app.inject({ method: 'PUT', url: '/me/password-nudge/keep', headers: auth(1) })
        expect(r.statusCode).toBe(200)
        expect(r.json()).toEqual({ ok: true })
        expect(mem.users[0]!.password_nudge_kept_at).toBeInstanceOf(Date)
        expect(mem.users[1]!.password_nudge_kept_at).toBeNull()
    })

    it('2. 이미 값이 있으면 성공하고 처음 시각을 유지한다', async () => {
        const r = await app.inject({ method: 'PUT', url: '/me/password-nudge/keep', headers: auth(3) })
        expect(r.json()).toEqual({ ok: true })
        expect(mem.users[2]!.password_nudge_kept_at).toBe(EARLIER)
    })

    it('3. 토큰 없이 부르면 401 이고 DB 는 그대로다', async () => {
        const r = await app.inject({ method: 'PUT', url: '/me/password-nudge/keep' })
        expect(r.statusCode).toBe(401)
        expect(mem.users.every((u, i) => i === 2 ? u.password_nudge_kept_at === EARLIER : u.password_nudge_kept_at === null)).toBe(true)
    })

    it('4. 상태 조회가 kept 를 돌려준다', async () => {
        const no = await app.inject({ method: 'GET', url: '/me/password-status', headers: auth(1) })
        expect(no.json()).toEqual({ changed: false, kept: false, guest: false })
        const yes = await app.inject({ method: 'GET', url: '/me/password-status', headers: auth(3) })
        expect(yes.json()).toEqual({ changed: false, kept: true, guest: false })
    })

    it('5. 관리자가 초기화하면 kept 도 NULL 로 돌아간다', async () => {
        await resetPassword('3', 'new-temp-pass')
        expect(mem.users[2]!.password_nudge_kept_at).toBeNull()
        expect(mem.users[2]!.password_changed_at).toBeNull()
    })
})

describe('7. 스키마와 마이그레이션', () => {
    const code = (sql: string) => sql.replace(/--.*$/gm, '')
    const migration = () => code(fs.readFileSync(path.join(ROOT, 'backend/db/migrations/2026-12-02_password_nudge_keep.sql'), 'utf8'))
    const schema = () => code(fs.readFileSync(path.join(ROOT, 'backend/db/00_schema.sql'), 'utf8'))

    it('마이그레이션은 컬럼 추가만 하고 다시 실행해도 된다', () => {
        expect(migration()).toMatch(/ALTER TABLE user ADD COLUMN IF NOT EXISTS password_nudge_kept_at DATETIME NULL;/)
        expect(migration()).not.toMatch(/\b(UPDATE|DELETE|DROP|TRUNCATE)\b/i)
    })

    it('새 DB 스키마의 user 에도 같은 컬럼이 있다', () => {
        const user = schema().match(/CREATE TABLE user \(([\s\S]*?)\n\);/)?.[1] ?? ''
        expect(user).toMatch(/password_nudge_kept_at DATETIME NULL/)
    })
})
