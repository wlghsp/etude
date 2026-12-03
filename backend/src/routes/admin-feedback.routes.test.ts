// 관리자 피드백 처리 상태 API (docs/specs/spec_admin_feedback.md 의 수용 조건 1~4)
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

// 메모리 DB: 이 라우트가 쓰는 SQL 만 흉내 낸다
const mem = vi.hoisted(() => ({ feedback: [] as any[], writes: 0 }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, params: any[] = []) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            if (s.startsWith('UPDATE feedback SET status = ?')) {
                const [status, id] = params
                const row = mem.feedback.find((f) => f.id === id)
                if (!row) return [{ affectedRows: 0 }]
                mem.writes++
                row.status = status
                row.statusChangedAt = new Date()
                return [{ affectedRows: 1 }]
            }
            if (s.startsWith('SELECT') && s.includes('FROM feedback f')) {
                expect(s).toMatch(/f\.status/)
                return [mem.feedback.map((f) => ({ ...f }))]
            }
            if (s.startsWith('SELECT') && s.includes('FROM feedback_attachment')) return [[]]
            throw new Error('예상 못한 SQL: ' + s)
        }),
    },
}))

import { buildApp } from '../app.js'

const auth = (role: string) => ({ authorization: `Bearer ${jwt.sign({ userId: 1, name: 't', email: 't@example.com', role }, 'test-secret')}` })
const patch = (app: FastifyInstance, id: string | number, body: unknown, role = 'admin') =>
    app.inject({ method: 'PATCH', url: `/admin/feedback/${id}/status`, headers: auth(role), payload: body as any })

describe('관리자 피드백 처리 상태 API', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => {
        mem.writes = 0
        mem.feedback = [
            { id: 1, userName: null, page: 'quest', questSetId: 51, questId: 3, questSetTitle: 's', questTitle: 'q', body: 'a', createdAt: new Date(), status: 'new', statusChangedAt: null },
            { id: 2, userName: '홍길동', page: 'home', questSetId: null, questId: null, questSetTitle: null, questTitle: null, body: 'b', createdAt: new Date(), status: 'done', statusChangedAt: new Date() },
        ]
    })

    it('1. 목록에 상태와 세트·문제 번호가 있다', async () => {
        const r = await app.inject({ method: 'GET', url: '/admin/feedback', headers: auth('admin') })
        expect(r.statusCode).toBe(200)
        const [first] = r.json()
        expect(first).toMatchObject({ id: 1, status: 'new', statusChangedAt: null, questSetId: 51, questId: 3, attachments: [] })
    })

    it('2. 네 가지 상태로 바꿀 수 있고 다시 읽으면 바뀐 값이다', async () => {
        for (const status of ['checked', 'fixing', 'done', 'new']) {
            const r = await patch(app, 1, { status })
            expect(r.statusCode).toBe(200)
            expect(r.json()).toEqual({ ok: true })
            const list = (await app.inject({ method: 'GET', url: '/admin/feedback', headers: auth('admin') })).json()
            expect(list.find((f: any) => f.id === 1).status).toBe(status)
        }
    })

    it('3. 허용되지 않은 값·잘못된 id 는 400, 없는 id 는 404 이고 바꾸지 않는다', async () => {
        for (const body of [{ status: 'deleted' }, { status: '' }, {}, { status: 1 }, null]) {
            expect((await patch(app, 1, body)).statusCode).toBe(400)
        }
        expect((await patch(app, 'abc', { status: 'done' })).statusCode).toBe(400)
        expect((await patch(app, '1.5', { status: 'done' })).statusCode).toBe(400)
        expect((await patch(app, 999, { status: 'done' })).statusCode).toBe(404)
        expect(mem.writes).toBe(0)
        expect(mem.feedback[0].status).toBe('new')
    })

    it('4. member 는 403, 토큰이 없으면 401 이다', async () => {
        expect((await patch(app, 1, { status: 'done' }, 'member')).statusCode).toBe(403)
        expect((await app.inject({ method: 'PATCH', url: '/admin/feedback/1/status', payload: { status: 'done' } })).statusCode).toBe(401)
        expect(mem.writes).toBe(0)
    })
})
