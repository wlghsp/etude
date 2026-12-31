// 토플 연습 API (docs/specs/spec_toefl.md 의 수용 조건 1·6·8)
import { describe, it, expect, beforeAll, beforeEach, afterAll, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

type Row = { id: number; user_id: number; item: string; correct: number; total: number; answer: string | null }
const mem = vi.hoisted(() => ({ rows: [] as Row[] }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, p: any[] = []) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            if (s === 'SELECT id, item, correct, total FROM toefl_attempt WHERE user_id = ? ORDER BY id') return [mem.rows.filter((r) => r.user_id === p[0])]
            if (s.startsWith('SELECT answer, correct, total, created_at AS at FROM toefl_attempt WHERE user_id = ? AND item = ? AND answer IS NOT NULL'))
                return [mem.rows.filter((r) => r.user_id === p[0] && r.item === p[1] && r.answer !== null).reverse().slice(0, 5)]
            if (s.startsWith('INSERT INTO toefl_attempt')) {
                const [user_id, item, correct, total, answer] = p
                mem.rows.push({ id: mem.rows.length + 1, user_id, item, correct, total, answer })
                return [{ affectedRows: 1 }]
            }
            throw new Error(`예상하지 못한 SQL: ${s}`)
        }),
    },
}))
import { buildApp } from '../app.js'

const auth = (userId: number, role = 'admin') => ({ authorization: `Bearer ${jwt.sign({ userId, name: 't', email: 't@example.com', role }, 'test-secret')}` })

describe('토플 연습 API', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => { mem.rows = [] })
    const get = (url: string, user = 1) => app.inject({ method: 'GET', url, headers: auth(user) })
    const post = (payload: object, user = 1) => app.inject({ method: 'POST', url: '/toefl/attempts', headers: auth(user), payload })

    it('로그인하지 않으면 401, 관리자가 아니면 403', async () => {
        for (const [method, url] of [['GET', '/toefl'], ['GET', '/toefl/items/r-words-1'], ['POST', '/toefl/attempts']] as const) {
            expect((await app.inject({ method, url })).statusCode).toBe(401)
            expect((await app.inject({ method, url, headers: auth(1, 'member') })).statusCode).toBe(403)
        }
        expect(mem.rows).toEqual([])
    })
    it('기록은 본인 것만 보인다', async () => {
        expect((await post({ item: 'r-words-1', correct: 7, total: 10 })).json()).toEqual({ ok: true })
        await post({ item: 'r-words-1', correct: 9, total: 10 })
        const mine = (await get('/toefl')).json().sections[0]
        expect(mine.tasks[0].items[0]).toMatchObject({ key: 'r-words-1', tries: 2, last: { correct: 9, total: 10 } })
        expect(mine.next).toBe('r-daily-1')
        const other = (await get('/toefl', 2)).json().sections[0]
        expect(other.tasks[0].items[0]).toMatchObject({ tries: 0, last: null })
        expect(other.next).toBe('r-words-1')
    })
    it('쓴 글은 저장되어 본인에게만 다시 보인다', async () => {
        await post({ item: 'w-mail-1', correct: 4, total: 5, answer: 'Dear Professor' })
        expect((await get('/toefl/items/w-mail-1')).json()).toMatchObject({ kind: 'writing', full: 5, answers: [{ answer: 'Dear Professor', correct: 4 }] })
        expect((await get('/toefl/items/w-mail-1', 2)).json().answers).toEqual([])
    })
    it('모르는 문제는 404, 잘못된 결과는 400 이고 저장하지 않는다', async () => {
        expect((await get('/toefl/items/x')).statusCode).toBe(404)
        for (const body of [{ item: 'x', correct: 1, total: 1 }, { item: 'r-words-1', correct: 11, total: 10 }, { item: 'r-words-1', correct: -1, total: 10 }, { item: 'r-words-1', correct: 1.5, total: 10 },
            { item: 'r-words-1', correct: 1, total: 5 }, { item: 'r-words-1', correct: 1, total: 10, answer: 'x' }, { item: 'w-mail-1', correct: 1, total: 5, answer: 'x'.repeat(10_001) }, { item: 'w-mail-1', correct: 1, total: 5, answer: 3 }])
            expect((await post(body)).statusCode, JSON.stringify(body).slice(0, 60)).toBe(400)
        expect(mem.rows).toEqual([])
    })
})
