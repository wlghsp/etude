// 로그인 기록과 비밀번호 변경 시각 (docs/specs/spec_login_record.md 의 수용 조건 1~6)
import { describe, it, expect, beforeEach, vi } from 'vitest'
import bcrypt from 'bcrypt'
import fs from 'node:fs'
import path from 'node:path'

// 메모리 DB: 이 서비스들이 쓰는 SQL 만 흉내 낸다
const mem = vi.hoisted(() => ({
    users: [] as Array<{ id: number; name: string; email: string; password: string; role: string; password_changed_at: Date | null; is_guest?: number }>,
    loginEvents: [] as Array<{ user_id: number }>,
    failLoginInsert: false,
}))

vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, params: any[] = []) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            if (s.startsWith('SELECT') && s.includes('FROM user WHERE email')) {
                return [mem.users.filter((u) => u.email === params[0])]
            }
            if (s.startsWith('SELECT') && s.includes('FROM user WHERE id')) {
                return [mem.users.filter((u) => u.id === Number(params[0]))]
            }
            if (s.startsWith('INSERT INTO login_event')) {
                if (mem.failLoginInsert) throw new Error('db down')
                mem.loginEvents.push({ user_id: Number(params[0]) })
                return [{ insertId: mem.loginEvents.length }]
            }
            if (s.startsWith('UPDATE user SET password')) {
                const id = Number(params[params.length - 1])
                const u = mem.users.find((x) => x.id === id)!
                u.password = params[0]
                if (s.includes('password_changed_at = NOW()')) u.password_changed_at = new Date()
                else if (s.includes('password_changed_at = NULL')) u.password_changed_at = null
                return [{ affectedRows: 1 }]
            }
            throw new Error(`예상하지 못한 SQL: ${s}`)
        }),
    },
}))

const { login } = await import('./auth.js')
const { changeOwnPassword, resetPassword, GuestPasswordError } = await import('./user.js')

const ROOT = path.resolve(__dirname, '../../..')

beforeEach(async () => {
    mem.users = [{ id: 7, name: '테스트', email: 'member@example.com', password: await bcrypt.hash('init-pass', 4), role: 'member', password_changed_at: null }]
    mem.loginEvents = []
    mem.failLoginInsert = false
})

describe('로그인 기록', () => {
    it('1. 로그인에 성공하면 그 사용자의 login_event 가 한 줄 생긴다', async () => {
        const res = await login('member@example.com', 'init-pass')
        expect(res.token).toBeTruthy()
        expect(mem.loginEvents).toEqual([{ user_id: 7 }])
    })

    it('2. 로그인에 실패하면 아무것도 기록하지 않는다', async () => {
        await expect(login('member@example.com', 'wrong')).rejects.toThrow()
        await expect(login('nobody@example.com', 'init-pass')).rejects.toThrow()
        expect(mem.loginEvents).toEqual([])
    })

    it('3. 기록 저장이 실패해도 로그인은 성공한다', async () => {
        mem.failLoginInsert = true
        const spy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const res = await login('member@example.com', 'init-pass')
        expect(res.token).toBeTruthy()
        expect(spy).toHaveBeenCalled()
        spy.mockRestore()
    })
})

describe('비밀번호 변경 시각', () => {
    it('4. 본인이 바꾸면 password_changed_at 이 기록된다', async () => {
        await changeOwnPassword('7', 'init-pass', 'new-pass-1')
        expect(mem.users[0]!.password_changed_at).toBeInstanceOf(Date)
        expect(await bcrypt.compare('new-pass-1', mem.users[0]!.password)).toBe(true)
    })

    it('4. 현재 비밀번호가 틀리면 비밀번호도 시각도 그대로다', async () => {
        const before = mem.users[0]!.password
        await expect(changeOwnPassword('7', 'wrong', 'new-pass-1')).rejects.toThrow()
        expect(mem.users[0]!.password).toBe(before)
        expect(mem.users[0]!.password_changed_at).toBeNull()
    })

    it('손님 계정은 비밀번호를 바꿀 수 없고, 비밀번호도 시각도 그대로다 (spec_guest_account.md)', async () => {
        mem.users[0]!.is_guest = 1
        const before = mem.users[0]!.password
        await expect(changeOwnPassword('7', 'init-pass', 'new-pass-1')).rejects.toBeInstanceOf(GuestPasswordError)
        expect(mem.users[0]!.password).toBe(before)
        expect(mem.users[0]!.password_changed_at).toBeNull()
    })

    it('5. 관리자가 초기화하면 password_changed_at 이 NULL 로 돌아간다', async () => {
        mem.users[0]!.password_changed_at = new Date()
        await resetPassword('7', 'reset-pass')
        expect(mem.users[0]!.password_changed_at).toBeNull()
        expect(await bcrypt.compare('reset-pass', mem.users[0]!.password)).toBe(true)
    })
})

describe('6. 스키마와 마이그레이션', () => {
    const migration = () => fs.readFileSync(path.join(ROOT, 'backend/db/migrations/2026-11-22_login_record.sql'), 'utf8')
    const schema = () => fs.readFileSync(path.join(ROOT, 'backend/db/00_schema.sql'), 'utf8')
    const code = (sql: string) => sql.replace(/--.*$/gm, '')

    it('마이그레이션은 추가만 하고 다시 실행해도 된다', () => {
        const sql = code(migration())
        expect(sql).toMatch(/CREATE TABLE IF NOT EXISTS login_event/)
        expect(sql).toMatch(/ADD COLUMN IF NOT EXISTS password_changed_at DATETIME NULL/)
        expect(sql).not.toMatch(/\b(UPDATE|DELETE|DROP|TRUNCATE)\b/i)
    })

    it('새 DB 스키마에도 같은 정의가 있다', () => {
        const sql = code(schema())
        expect(sql).toMatch(/CREATE TABLE login_event \(/)
        expect(sql).toMatch(/password_changed_at DATETIME NULL/)
        const cols = (s: string) => (s.match(/CREATE TABLE (?:IF NOT EXISTS )?login_event \(([\s\S]*?)\n\);/)?.[1] ?? '').replace(/\s+/g, ' ').trim()
        expect(cols(sql)).toBe(cols(code(migration())))
    })
})
