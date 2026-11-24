// 관리자 사용자별 이용 현황 API (docs/specs/spec_admin_user_usage.md 수용 조건 1·2·4)
// SQL 계산은 scripts/check-admin-user-usage-sql.sh 가 임시 DB 의 고정 데이터로 따로 확인한다. 여기서는 접근 제어, 응답 형식, 정렬을 본다.
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => { process.env.JWT_SECRET = 'test-secret' })

const mem = vi.hoisted(() => ({ rows: [] as any[], cats: [] as any[] }))
const conn = vi.hoisted(() => ({ calls: [] as string[] }))
vi.mock('../db.js', () => {
    // 풀(db.query)과 트랜잭션 연결(conn.query)을 따로 둔다: 두 조회가 연결 안에서, 스냅샷 안에서 실행되는지 본다
    const answer = (sql: string) => (sql.includes('last_login_at') ? [mem.rows] : sql.includes('qs.category') ? [mem.cats] : [[]])
    const connQuery = vi.fn(async (sql: string) => { conn.calls.push(String(sql).replace(/\s+/g, ' ').trim()); return answer(sql) })
    return { db: { query: vi.fn(async (sql: string) => answer(sql)), getConnection: vi.fn(async () => ({ query: connQuery, release: vi.fn() })) } }
})

import { buildApp } from '../app.js'

const auth = (role: string) => ({ authorization: `Bearer ${jwt.sign({ userId: 1, name: 't', email: 't@example.com', role }, 'test-secret')}` })

// mysql2 는 COUNT·SUM 을 문자열로, 시각을 Date 로, MariaDB JSON 을 문자열로 돌려줄 수 있다
// 분야별 완료는 사용자·분야로 묶은 두 번째 쿼리에서 온다 (MariaDB 10.6 은 파생 테이블 안에서 바깥 열을 참조하지 못한다)
const CATS = [
    { user_id: 2, category: 'k8s', cnt: '1' },
    { user_id: 2, category: '리눅스', cnt: '4' },
    { user_id: 1, category: '리눅스', cnt: '1' },
]
const ROWS = [
    { id: 3, name: '안들어옴', email: 'c@example.com', last_login_at: null, logins_7d: 0, completions_total: '0', completions_7d: '0', seconds_total: null, last_activity_at: null },
    { id: 1, name: '예전', email: 'a@example.com', last_login_at: new Date('2026-11-20T01:00:00Z'), logins_7d: '1', completions_total: '1', completions_7d: '1', seconds_total: '600', last_activity_at: new Date('2026-11-20T02:00:00Z') },
    { id: 2, name: '최근', email: 'b@example.com', last_login_at: new Date('2026-11-24T01:00:00Z'), logins_7d: '3', completions_total: '5', completions_7d: '2', seconds_total: '3600', last_activity_at: new Date('2026-11-24T05:00:00Z') },
    { id: 4, name: '로그인만', email: 'd@example.com', last_login_at: new Date('2026-11-23T01:00:00Z'), logins_7d: '1', completions_total: '0', completions_7d: '0', seconds_total: null, last_activity_at: null },
    // 로그인 기록은 없는데 학습 기록만 있는 사람(기록 도입 전 활동 등): 로그인 없음 묶음(아래)으로 간다
    { id: 5, name: '기록만', email: 'e@example.com', last_login_at: null, logins_7d: 0, completions_total: '0', completions_7d: '0', seconds_total: null, last_activity_at: new Date('2026-11-24T06:00:00Z') },
]

describe('관리자 사용자별 이용 현황 API', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => { mem.rows = ROWS; mem.cats = CATS })

    it('토큰이 없으면 401, member 는 403 이다', async () => {
        expect((await app.inject({ method: 'GET', url: '/admin/stats/users' })).statusCode).toBe(401)
        expect((await app.inject({ method: 'GET', url: '/admin/stats/users', headers: auth('member') })).statusCode).toBe(403)
    })

    it('관리자는 사용자마다 로그인·완료·학습 시간·분야별 완료·마지막 활동을 받는다', async () => {
        const res = await app.inject({ method: 'GET', url: '/admin/stats/users', headers: auth('admin') })

        expect(res.statusCode).toBe(200)
        const recent = res.json().users.find((u: any) => u.userId === 2)
        expect(recent).toEqual({
            userId: 2, name: '최근', email: 'b@example.com',
            lastLoginAt: '2026-11-24T01:00:00.000Z', logins7d: 3,
            completionsTotal: 5, completions7d: 2, secondsTotal: 3600,
            categories: [{ category: '리눅스', count: 4 }, { category: 'k8s', count: 1 }],
            lastActivityAt: '2026-11-24T05:00:00.000Z',
        })
        const never = res.json().users.find((u: any) => u.userId === 3)
        expect(never).toMatchObject({ lastLoginAt: null, logins7d: 0, completionsTotal: 0, secondsTotal: 0, categories: [], lastActivityAt: null })
    })

    it('로그인한 적 있는 사람을 마지막 활동(학습, 없으면 로그인) 최근 순으로 먼저, 로그인 기록이 없는 사람은 그 아래 묶음으로 둔다', async () => {
        const res = await app.inject({ method: 'GET', url: '/admin/stats/users', headers: auth('admin') })

        expect(res.json().users.map((u: any) => u.name)).toEqual(['최근', '로그인만', '예전', '기록만', '안들어옴'])
    })

    it('합계 쿼리와 분야별 쿼리를 같은 연결의 같은 읽기 시점(한 트랜잭션)에서 차례로 실행한다', async () => {
        const { db } = await import('../db.js')
        const poolCalls = (db.query as any).mock.calls.length
        conn.calls.length = 0
        await app.inject({ method: 'GET', url: '/admin/stats/users', headers: auth('admin') })

        expect(conn.calls).toHaveLength(5)
        expect(conn.calls[0]).toBe('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        expect(conn.calls[1]).toMatch(/^START TRANSACTION WITH CONSISTENT SNAPSHOT/)
        expect(conn.calls[2]).toContain('last_login_at')
        expect(conn.calls[3]).toContain('qs.category')
        expect(conn.calls[4]).toBe('COMMIT')
        expect((db.query as any).mock.calls.length).toBe(poolCalls) // 풀로 바로 읽은 조회가 없다
    })

    it('DB 가 준 UTC ISO 문자열(…Z)을 그대로 돌려준다 (백엔드 시간대와 상관없다)', async () => {
        mem.rows = [{ ...ROWS[2], last_login_at: '2026-11-24T06:00:00Z', last_activity_at: '2026-11-24T06:30:00Z' }]
        const res = await app.inject({ method: 'GET', url: '/admin/stats/users', headers: auth('admin') })

        expect(res.json().users[0]).toMatchObject({ lastLoginAt: '2026-11-24T06:00:00.000Z', lastActivityAt: '2026-11-24T06:30:00.000Z' })
    })
})
