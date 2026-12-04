import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => {
    process.env.JWT_SECRET = 'test-secret'
})

vi.mock('../services/quest.js', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/quest.js')>()),
    getQuestContext: vi.fn(),
    gradeQuest: vi.fn(),
    canAccessQuestSet: vi.fn(async () => true),
    getChoiceQuest: vi.fn(),
    getQuests: vi.fn(async () => [{ id: 1, kind: 'terminal', has_hint: true, has_solution: true, first_seen: [{ term: 'ls', text: '목록을 보여 줘요' }] }]),
}))
vi.mock('../services/answer-reveal.js', () => ({ failedAttempts: vi.fn(async () => 2), isTimedSet: vi.fn(async () => false), sessionCompleted: vi.fn(async () => false) }))
vi.mock('../services/set-run.js', () => ({ checkRun: vi.fn(async () => ({ ok: true })), startRun: vi.fn() }))
vi.mock('../services/quest-aid.js', () => ({ getAidQuest: vi.fn(), recordAid: vi.fn(async () => {}), aidFlags: vi.fn(async () => ({ hintUsed: false, solutionUsed: false })), passedInSession: vi.fn(async () => false) }))
vi.mock('../services/progress.js', () => ({ recordAttempt: vi.fn(async () => {}) }))

import { buildApp } from '../app.js'
import { canAccessQuestSet, getChoiceQuest, getQuestContext, gradeQuest } from '../services/quest.js'
import { failedAttempts, isTimedSet, sessionCompleted } from '../services/answer-reveal.js'
import { checkRun } from '../services/set-run.js'
import { recordAttempt } from '../services/progress.js'
import { registerSession, removeSession } from '../services/session-registry.js'

const getQuestContextMock = vi.mocked(getQuestContext)
const gradeQuestMock = vi.mocked(gradeQuest)

const tokenFor = (userId: number) =>
    jwt.sign({ userId, name: 'tester', email: 'tester@example.com', role: 'member' }, 'test-secret')

describe('POST /grade', () => {
    let app: FastifyInstance

    beforeAll(async () => {
        app = await buildApp()
    })

    afterAll(async () => {
        await app.close()
    })

    beforeEach(() => {
        vi.clearAllMocks()
        removeSession('c-mine')
        registerSession('c-mine', { userId: 7, questSetId: 11, sandboxType: 'docker' })
        getQuestContextMock.mockResolvedValue({ questSetId: 11, sandboxType: 'docker' })
        gradeQuestMock.mockResolvedValue({ passed: true, checks: null })
    })

    const grade = (body: object, token?: string) =>
        app.inject({
            method: 'POST',
            url: '/grade',
            payload: body,
            headers: token ? { authorization: `Bearer ${token}` } : {},
        })

    const body = { containerId: 'c-mine', questId: 101, questSetId: 999, sessionId: 'attempt-1', elapsedSec: 30 }

    it('토큰이 없으면 401이고 채점하지 않는다', async () => {
        const res = await grade(body)

        expect(res.statusCode).toBe(401)
        expect(gradeQuestMock).not.toHaveBeenCalled()
    })

    it('남의 컨테이너는 403이고 채점하지 않는다', async () => {
        const res = await grade(body, tokenFor(8))

        expect(res.statusCode).toBe(403)
        expect(gradeQuestMock).not.toHaveBeenCalled()
        expect(recordAttempt).not.toHaveBeenCalled()
    })

    it('레지스트리에 없는 컨테이너도 403이다', async () => {
        const res = await grade({ ...body, containerId: 'unknown' }, tokenFor(7))

        expect(res.statusCode).toBe(403)
        expect(gradeQuestMock).not.toHaveBeenCalled()
    })

    it('세션의 세트에 속하지 않은 퀘스트는 403이다', async () => {
        getQuestContextMock.mockResolvedValue({ questSetId: 22, sandboxType: 'docker' })

        const res = await grade(body, tokenFor(7))

        expect(res.statusCode).toBe(403)
        expect(gradeQuestMock).not.toHaveBeenCalled()
    })

    it('존재하지 않는 퀘스트는 404이다', async () => {
        getQuestContextMock.mockResolvedValue(null)

        const res = await grade(body, tokenFor(7))

        expect(res.statusCode).toBe(404)
        expect(gradeQuestMock).not.toHaveBeenCalled()
    })

    it('조건별 결과가 있으면 함께 돌려주고, 하나라도 실패하면 passed 는 false 로 기록한다', async () => {
        const checks = [{ label: '이름이 해석된다', passed: true }, { label: '파일이 있다', passed: false }]
        gradeQuestMock.mockResolvedValue({ passed: false, checks })

        const res = await grade(body, tokenFor(7))

        expect(res.json()).toEqual({ passed: false, checks })
        expect(recordAttempt).toHaveBeenCalledWith(7, 101, 11, 'attempt-1', false, 30, false, false)
    })

    it('채점 결과를 돌려주고, 기록에는 body가 아니라 서버가 조회한 questSetId를 쓴다', async () => {
        const res = await grade(body, tokenFor(7))

        expect(res.statusCode).toBe(200)
        expect(res.json()).toEqual({ passed: true })
        expect(gradeQuestMock).toHaveBeenCalledWith('c-mine', 101, expect.anything())
        expect(recordAttempt).toHaveBeenCalledWith(7, 101, 11, 'attempt-1', true, 30, false, false)
    })
})

describe('POST /session/end', () => {
    it('라우트가 존재하지 않는다', async () => {
        const app = await buildApp()
        const res = await app.inject({ method: 'POST', url: '/session/end', payload: { containerId: 'x' } })
        await app.close()

        expect(res.statusCode).toBe(404)
    })
})

// 순서·빈칸 정답 보기 (docs/specs/spec_question_types.md "정답 보기")
describe('POST /quest-sets/:id/reveal', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })

    const orderQuest = { id: 201, questSetId: 11, kind: 'order', choiceCount: 4, answerIndex: null, answerSpec: [2, 0, 3, 1], explanation: '해설' }
    beforeEach(() => {
        vi.clearAllMocks()
        vi.mocked(canAccessQuestSet).mockResolvedValue(true)
        vi.mocked(getChoiceQuest).mockResolvedValue(orderQuest as any)
        vi.mocked(failedAttempts).mockResolvedValue(2)
        vi.mocked(isTimedSet).mockResolvedValue(false)
        vi.mocked(sessionCompleted).mockResolvedValue(false)
        vi.mocked(checkRun).mockResolvedValue({ ok: true } as any)
    })
    const reveal = (body: object, token: string | null = tokenFor(7), setId = 11) =>
        app.inject({ method: 'POST', url: `/quest-sets/${setId}/reveal`, payload: body, headers: token ? { authorization: `Bearer ${token}` } : {} })
    const body = { questId: 201, sessionId: 's-1' }

    it('2번 이상 틀린 순서 문제는 정답 배열과 해설을 돌려주고, 이 사람·문제·세션으로 틀린 횟수를 센다', async () => {
        const res = await reveal(body)

        expect(res.statusCode).toBe(200)
        expect(res.json()).toEqual({ answer: [2, 0, 3, 1], explanation: '해설' })
        expect(vi.mocked(failedAttempts)).toHaveBeenCalledWith(7, 201, 's-1')
    })

    it('빈칸 문제도 같은 조건으로 칩 번호 배열을 돌려준다', async () => {
        vi.mocked(getChoiceQuest).mockResolvedValue({ ...orderQuest, kind: 'fill', answerSpec: [4, 1] } as any)
        const res = await reveal(body)

        expect(res.statusCode).toBe(200)
        expect(res.json().answer).toEqual([4, 1])
    })

    it('이미 끝낸 세션에는 정답을 주지 않는다 (403)', async () => {
        vi.mocked(sessionCompleted).mockResolvedValue(true)
        expect((await reveal(body)).statusCode).toBe(403)
    })

    it('틀린 횟수가 2번 미만이면 403 이고 정답을 주지 않는다', async () => {
        vi.mocked(failedAttempts).mockResolvedValue(1)
        const res = await reveal(body)

        expect(res.statusCode).toBe(403)
        expect(res.body).not.toContain('[2,0,3,1]')
    })

    it('객관식·터미널 문제, 다른 세트의 문제는 404', async () => {
        vi.mocked(getChoiceQuest).mockResolvedValue({ ...orderQuest, kind: 'choice' } as any)
        expect((await reveal(body)).statusCode).toBe(404)
        vi.mocked(getChoiceQuest).mockResolvedValue({ ...orderQuest, kind: 'terminal', answerSpec: null } as any)
        expect((await reveal(body)).statusCode).toBe(404)
        vi.mocked(getChoiceQuest).mockResolvedValue({ ...orderQuest, questSetId: 99 } as any)
        expect((await reveal(body)).statusCode).toBe(404)
        vi.mocked(getChoiceQuest).mockResolvedValue(null)
        expect((await reveal(body)).statusCode).toBe(404)
    })

    it('시간 제한 세트(시험형)는 403', async () => {
        vi.mocked(isTimedSet).mockResolvedValue(true)
        expect((await reveal(body)).statusCode).toBe(403)
    })

    it('토큰이 없으면 401, 세트 권한이 없으면 403, 세션이 끝났으면 403, 요청이 잘못되면 400', async () => {
        expect((await reveal(body, null)).statusCode).toBe(401)
        vi.mocked(canAccessQuestSet).mockResolvedValueOnce(false)
        expect((await reveal(body)).statusCode).toBe(403)
        vi.mocked(checkRun).mockResolvedValueOnce({ ok: false, reason: 'expired' } as any)
        expect((await reveal(body)).statusCode).toBe(403)
        expect((await reveal({ questId: 'x', sessionId: '' })).statusCode).toBe(400)
    })
})

describe('GET /quest-sets/:id/quests 의 풀이', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => { vi.mocked(canAccessQuestSet).mockResolvedValue(true) })

    it('일반 세트는 풀이가 있다고 알리고, 시험형 세트는 없다고 보낸다 (글은 어느 쪽도 보내지 않는다)', async () => {
        vi.mocked(isTimedSet).mockResolvedValueOnce(false)
        const normal = await app.inject({ method: 'GET', url: '/quest-sets/11/quests', headers: { authorization: `Bearer ${tokenFor(7)}` } })
        expect(normal.json()[0].has_solution).toBe(true)

        vi.mocked(isTimedSet).mockResolvedValueOnce(true)
        const timed = await app.inject({ method: 'GET', url: '/quest-sets/11/quests', headers: { authorization: `Bearer ${tokenFor(7)}` } })
        expect(timed.json()[0].has_solution).toBe(false)
        expect(timed.json()[0].timed).toBe(true)
    })

    it('처음 나오는 명령 안내는 일반 세트에만 보내고 시험형 세트에는 빈 배열로 보낸다', async () => {
        vi.mocked(isTimedSet).mockResolvedValueOnce(false)
        const normal = await app.inject({ method: 'GET', url: '/quest-sets/11/quests', headers: { authorization: `Bearer ${tokenFor(7)}` } })
        expect(normal.json()[0].first_seen).toEqual([{ term: 'ls', text: '목록을 보여 줘요' }])

        vi.mocked(isTimedSet).mockResolvedValueOnce(true)
        const timed = await app.inject({ method: 'GET', url: '/quest-sets/11/quests', headers: { authorization: `Bearer ${tokenFor(7)}` } })
        expect(timed.json()[0].first_seen).toEqual([])
    })
})
