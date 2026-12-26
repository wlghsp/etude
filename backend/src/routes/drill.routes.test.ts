// 계산 훈련 API (docs/specs/spec_drill.md 의 수용 조건 5)
import { describe, it, expect, beforeAll, beforeEach, afterAll, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

// 메모리 DB: 이 기능이 쓰는 SQL 만 흉내 낸다. 날짜는 오늘부터의 날 수로 둔다
type Row = { user_id: number; skill: string; box: number; due_in: number; attempts: number; correct: number }
const mem = vi.hoisted(() => ({ rows: [] as Row[] }))
vi.mock('../db.js', () => ({
    db: {
        query: vi.fn(async (sql: string, p: any[] = []) => {
            const s = sql.replace(/\s+/g, ' ').trim()
            if (s.startsWith('SELECT skill, box, DATEDIFF(due_on,') && s.endsWith('FROM drill_progress WHERE user_id = ?')) return [mem.rows.filter((r) => r.user_id === p[0])]
            if (s.startsWith('INSERT INTO drill_progress') && s.includes('ON DUPLICATE KEY UPDATE')) {
                const [user_id, skill, box, due_in, correct] = p
                const old = mem.rows.find((r) => r.user_id === user_id && r.skill === skill)
                if (old) Object.assign(old, { box, due_in, attempts: old.attempts + 1, correct: old.correct + correct })
                else mem.rows.push({ user_id, skill, box, due_in, attempts: 1, correct })
                return [{ affectedRows: 1 }]
            }
            throw new Error(`예상하지 못한 SQL: ${s}`)
        }),
    },
}))
import { buildApp } from '../app.js'

const auth = (userId: number) => ({ authorization: `Bearer ${jwt.sign({ userId, name: 't', email: 't@example.com', role: 'member' }, 'test-secret')}` })

describe('계산 훈련 API', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => { mem.rows = [] })
    const get = (url: string, user = 1) => app.inject({ method: 'GET', url, headers: auth(user) })
    const answer = (payload: object, user = 1) => app.inject({ method: 'POST', url: '/drill/answers', headers: auth(user), payload })

    it('로그인하지 않으면 401', async () => {
        for (const [method, url] of [['GET', '/drill'], ['GET', '/drill/round'], ['POST', '/drill/answers']] as const)
            expect((await app.inject({ method, url })).statusCode).toBe(401)
    })
    it('갈래, 유형 하나, 섞어서를 고를 수 있고 모르는 값은 400', async () => {
        const track = (await get('/drill/round?track=performance')).json().items
        expect(track).toHaveLength(8)
        expect(track[0].skill).toBe('tps')
        expect((await get('/drill/round?skill=little')).json().items.map((i: any) => i.skill)).toEqual(Array(5).fill('little'))
        expect((await get('/drill/round')).json().items.slice(0, 3).map((i: any) => i.skill)).toEqual(['zeros', 'loops', 'tps'])
        expect((await get('/drill/round?track=x')).statusCode).toBe(400)
        expect((await get('/drill/round?skill=x')).statusCode).toBe(400)
    })
    it('맞고 틀린 것이 본인 기록에만 남는다', async () => {
        expect((await answer({ skill: 'tps', correct: true })).json()).toEqual({ box: 1, dueInDays: 1 })
        expect((await answer({ skill: 'little', correct: false })).json()).toEqual({ box: 0, dueInDays: 0 })
        const mine = (await get('/drill')).json()
        expect(mine.due).toBe(1)
        expect(mine.tracks[2].skills.find((s: any) => s.key === 'tps')).toMatchObject({ box: 1, dueInDays: 1 })
        const other = (await get('/drill', 2)).json()
        expect(other.due).toBe(0)
        expect(other.tracks.flatMap((t: any) => t.skills).every((s: any) => s.box === null)).toBe(true)
        expect(mem.rows.map((r) => r.user_id)).toEqual([1, 1])
    })
    it('모르는 유형이나 불리언이 아닌 결과는 400 이고 저장하지 않는다', async () => {
        for (const body of [{ skill: 'x', correct: true }, { skill: 'tps' }, { skill: 'tps', correct: 'true' }, { correct: true }]) expect((await answer(body)).statusCode).toBe(400)
        expect(mem.rows).toEqual([])
    })
})
