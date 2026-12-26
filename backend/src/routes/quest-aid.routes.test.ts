import { describe, it, expect, vi, beforeEach } from 'vitest'
import Fastify from 'fastify'
import jwt from 'jsonwebtoken'

// 힌트·풀이 사용을 서버가 기록한다 (docs/specs/spec_anti_cheat.md 1절)
vi.mock('../services/quest.js', async () => {
    const actual = await vi.importActual<typeof import('../services/quest.js')>('../services/quest.js')
    return {
        canAccessQuestSet: vi.fn(), getChoiceQuest: vi.fn(), getQuestContext: vi.fn(), getQuests: vi.fn(), getQuestSets: vi.fn(), gradeQuest: vi.fn(),
        judgeChoice: actual.judgeChoice, judgeAnswer: actual.judgeAnswer,
    }
})
vi.mock('../services/quest-aid.js', () => ({ getAidQuest: vi.fn(), recordAid: vi.fn(async () => {}), aidFlags: vi.fn(), passedInSession: vi.fn() }))
vi.mock('../services/answer-reveal.js', () => ({ failedAttempts: vi.fn(async () => 2), isTimedSet: vi.fn(async () => false), sessionCompleted: vi.fn(async () => false) }))
vi.mock('../services/set-run.js', () => ({ checkRun: vi.fn(async () => ({ ok: true })), startRun: vi.fn(), finishRun: vi.fn() }))
vi.mock('../services/progress.js', () => ({ recordAttempt: vi.fn(async () => {}) }))
vi.mock('../services/set-completion.js', () => ({ recordSetCompletion: vi.fn() }))
vi.mock('../services/session-registry.js', () => ({ getSession: vi.fn() }))
vi.mock('../plugins/docker.js', () => ({ docker: {} }))

import { canAccessQuestSet, getChoiceQuest, getQuestContext, getQuests, gradeQuest } from '../services/quest.js'
import { aidFlags, getAidQuest, passedInSession, recordAid } from '../services/quest-aid.js'
import { isTimedSet } from '../services/answer-reveal.js'
import { checkRun, finishRun } from '../services/set-run.js'
import { recordAttempt } from '../services/progress.js'
import { getSession } from '../services/session-registry.js'
import { questRoutes } from './quest.routes.js'

const token = jwt.sign({ userId: 7, name: 'n', email: 'e', role: 'member' }, 'dev-secret', { expiresIn: '5m' })
const headers = { authorization: `Bearer ${token}` }
const lab = { questId: 5, questSetId: 3, kind: 'terminal', hint: '힌트 글', solution: 'ls -la' }

async function app() {
    const a = Fastify()
    await a.register(questRoutes)
    return a
}
const aid = async (body: any, setId = 3, h: any = headers) =>
    (await app()).inject({ method: 'POST', url: `/quest-sets/${setId}/aid`, headers: h, payload: body })

beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(canAccessQuestSet).mockResolvedValue(true)
    vi.mocked(checkRun).mockResolvedValue({ ok: true } as any)
    vi.mocked(isTimedSet).mockResolvedValue(false)
    vi.mocked(getAidQuest).mockResolvedValue(lab)
    vi.mocked(passedInSession).mockResolvedValue(false)
    vi.mocked(aidFlags).mockResolvedValue({ hintUsed: false, solutionUsed: false })
})

describe('POST /quest-sets/:id/aid', () => {
    it('통과 전이면 사용을 기록하고 글을 준다', async () => {
        const res = await aid({ questId: 5, sessionId: 's1', kind: 'solution' })

        expect(res.statusCode).toBe(200)
        expect(res.json()).toEqual({ text: 'ls -la' })
        expect(recordAid).toHaveBeenCalledWith(7, 5, 3, 's1', 'solution')
    })

    it('힌트도 같은 방식으로 기록한다', async () => {
        const res = await aid({ questId: 5, sessionId: 's1', kind: 'hint' })

        expect(res.json()).toEqual({ text: '힌트 글' })
        expect(recordAid).toHaveBeenCalledWith(7, 5, 3, 's1', 'hint')
    })

    it('이 세션에서 이미 통과한 문제면 기록하지 않고 글만 준다 (맞힌 뒤 모범 풀이)', async () => {
        vi.mocked(passedInSession).mockResolvedValue(true)

        const res = await aid({ questId: 5, sessionId: 's1', kind: 'solution' })

        expect(res.json()).toEqual({ text: 'ls -la' })
        expect(recordAid).not.toHaveBeenCalled()
    })

    it('요청 형식이 틀리면 400', async () => {
        for (const body of [{ questId: 5, sessionId: 's1', kind: 'answer' }, { questId: 5, kind: 'hint' }, { questId: 'x', sessionId: 's1', kind: 'hint' }, { questId: 5, sessionId: 'x'.repeat(37), kind: 'hint' }]) {
            expect((await aid(body)).statusCode, JSON.stringify(body)).toBe(400)
        }
        expect(recordAid).not.toHaveBeenCalled()
    })

    it('접근 권한이 없거나 시작 기록이 없으면 403, 토큰이 없으면 401', async () => {
        vi.mocked(canAccessQuestSet).mockResolvedValueOnce(false)
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(403)
        vi.mocked(checkRun).mockResolvedValueOnce({ ok: false, reason: 'expired' } as any)
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(403)
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' }, 3, {})).statusCode).toBe(401)
        expect(recordAid).not.toHaveBeenCalled()
    })

    it('시험형 세트는 403', async () => {
        vi.mocked(isTimedSet).mockResolvedValue(true)
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(403)
        expect(recordAid).not.toHaveBeenCalled()
    })

    it('시험형: 시험 중에는 통과한 문제의 풀이만, 끝난 뒤에는 풀이를 준다. 힌트는 늘 403 (docs/specs/spec_coding_interview.md)', async () => {
        vi.mocked(isTimedSet).mockResolvedValue(true)
        const solution = { questId: 5, sessionId: 's1', kind: 'solution' }
        expect((await aid(solution)).statusCode).toBe(403)
        expect(recordAid).not.toHaveBeenCalled()

        vi.mocked(passedInSession).mockResolvedValue(true)
        expect((await aid(solution)).json()).toEqual({ text: 'ls -la' })
        expect((await aid({ ...solution, kind: 'hint' })).statusCode).toBe(403)
        expect(recordAid).not.toHaveBeenCalled()

        // 끝난 뒤: 풀지 못한 문제의 풀이는 사용으로 적는다 (새 세션으로 다시 풀어도 스스로 푼 것이 아니다)
        vi.mocked(passedInSession).mockResolvedValue(false)
        vi.mocked(checkRun).mockResolvedValue({ ok: false, reason: 'expired' } as any)
        expect((await aid(solution)).json()).toEqual({ text: 'ls -la' })
        expect(recordAid).toHaveBeenCalledWith(7, 5, 3, 's1', 'solution')
        expect((await aid({ ...solution, kind: 'hint' })).statusCode).toBe(403)

        vi.mocked(checkRun).mockResolvedValue({ ok: false, reason: 'not_started' } as any)
        expect((await aid(solution)).statusCode).toBe(403)
    })

    it('다른 세트의 문제, 없는 문제, 퀴즈의 풀이, 빈 글은 404', async () => {
        vi.mocked(getAidQuest).mockResolvedValueOnce({ ...lab, questSetId: 99 })
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(404)
        vi.mocked(getAidQuest).mockResolvedValueOnce(null)
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(404)
        vi.mocked(getAidQuest).mockResolvedValueOnce({ ...lab, kind: 'choice' })
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'solution' })).statusCode).toBe(404)
        vi.mocked(getAidQuest).mockResolvedValueOnce({ ...lab, hint: '  ' })
        expect((await aid({ questId: 5, sessionId: 's1', kind: 'hint' })).statusCode).toBe(404)
        expect(recordAid).not.toHaveBeenCalled()
    })
})

describe('POST /quest-sets/:id/finish (시험 마치기)', () => {
    const finish = async (body: any, h: any = headers) => (await app()).inject({ method: 'POST', url: '/quest-sets/3/finish', headers: h, payload: body })

    it('자기 세션을 끝낸다. 시간 제한이 없는 세트는 404, 시작 기록이 없으면 403', async () => {
        vi.mocked(finishRun).mockResolvedValueOnce('finished')
        expect((await finish({ sessionId: 's1' })).json()).toEqual({ finished: true })
        expect(finishRun).toHaveBeenCalledWith(7, 3, 's1')
        vi.mocked(finishRun).mockResolvedValueOnce('untimed')
        expect((await finish({ sessionId: 's1' })).statusCode).toBe(404)
        vi.mocked(finishRun).mockResolvedValueOnce('not_started')
        expect((await finish({ sessionId: 's1' })).statusCode).toBe(403)
    })

    it('형식이 틀리면 400, 접근 권한이 없으면 403, 토큰이 없으면 401 이고 끝내지 않는다', async () => {
        expect((await finish({})).statusCode).toBe(400)
        expect((await finish({ sessionId: 'x'.repeat(37) })).statusCode).toBe(400)
        vi.mocked(canAccessQuestSet).mockResolvedValueOnce(false)
        expect((await finish({ sessionId: 's1' })).statusCode).toBe(403)
        expect((await finish({ sessionId: 's1' }, {})).statusCode).toBe(401)
        expect(finishRun).not.toHaveBeenCalled()
    })
})

describe('채점 기록의 힌트·풀이 사용은 서버 기록을 따른다', () => {
    const choice = { questId: 5, questSetId: 3, kind: 'choice', choiceCount: 4, answerIndex: 2, explanation: '해설' }
    const answer = async (body: any) => (await app()).inject({ method: 'POST', url: '/quest-sets/3/answer', headers, payload: body })

    it('퀴즈: 화면이 hintUsed=true 를 보내도 서버 기록이 없으면 false 로 남긴다', async () => {
        vi.mocked(getChoiceQuest).mockResolvedValue(choice as any)

        await answer({ questId: 5, sessionId: 's1', choiceIndex: 2, elapsedSec: 9, hintUsed: true })

        expect(aidFlags).toHaveBeenCalledWith(7, 5, 's1')
        expect(recordAttempt).toHaveBeenCalledWith(7, 5, 3, 's1', true, 9, false, false)
    })

    it('퀴즈: 화면이 hintUsed=false 를 보내도 서버 기록이 있으면 true 로 남긴다', async () => {
        vi.mocked(getChoiceQuest).mockResolvedValue(choice as any)
        vi.mocked(aidFlags).mockResolvedValue({ hintUsed: true, solutionUsed: false })

        await answer({ questId: 5, sessionId: 's1', choiceIndex: 2, elapsedSec: 9, hintUsed: false })

        expect(recordAttempt).toHaveBeenCalledWith(7, 5, 3, 's1', true, 9, true, false)
    })

    it('실습: 화면 값 대신 서버 기록으로 힌트·풀이를 남긴다', async () => {
        vi.mocked(getSession).mockReturnValue({ userId: 7, questSetId: 3 } as any)
        vi.mocked(getQuestContext).mockResolvedValue({ questSetId: 3, sandboxType: 'linux' } as any)
        vi.mocked(gradeQuest).mockResolvedValue({ passed: true } as any)
        vi.mocked(aidFlags).mockResolvedValue({ hintUsed: false, solutionUsed: true })

        await (await app()).inject({ method: 'POST', url: '/grade', headers, payload: { containerId: 'c1', questId: 5, sessionId: 's1', elapsedSec: 40, hintUsed: true, solutionUsed: false } })

        expect(recordAttempt).toHaveBeenCalledWith(7, 5, 3, 's1', true, 40, false, true)
    })

    it('함수 문제: 이미 통과한 뒤 다시 낸 것은 기록하지 않고 결과만 준다', async () => {
        vi.mocked(getSession).mockReturnValue({ userId: 7, questSetId: 3 } as any)
        vi.mocked(getQuestContext).mockResolvedValue({ questSetId: 3, sandboxType: 'linux' } as any)
        const tests = [{ group: '예시', ok: false, why: 'wrong' }]
        const grade = async () => (await app()).inject({ method: 'POST', url: '/grade', headers, payload: { containerId: 'c1', questId: 5, sessionId: 's1', elapsedSec: 40 } })

        vi.mocked(gradeQuest).mockResolvedValue({ passed: false, tests } as any)
        await grade()
        expect(recordAttempt).toHaveBeenCalledTimes(1)

        vi.mocked(passedInSession).mockResolvedValue(true)
        expect((await grade()).json()).toEqual({ passed: false, tests })
        expect(recordAttempt).toHaveBeenCalledTimes(1)

        vi.mocked(gradeQuest).mockResolvedValue({ passed: false } as any) // 다른 실습은 전과 같이 남긴다
        await grade()
        expect(recordAttempt).toHaveBeenCalledTimes(2)
    })

    it('순서·빈칸 정답 보기는 정답을 주면서 힌트 사용으로 기록한다', async () => {
        vi.mocked(getChoiceQuest).mockResolvedValue({ questId: 6, questSetId: 3, kind: 'order', choiceCount: 3, answerIndex: null, answerSpec: [2, 0, 1], explanation: '해설' } as any)

        const res = await (await app()).inject({ method: 'POST', url: '/quest-sets/3/reveal', headers, payload: { questId: 6, sessionId: 's1' } })

        expect(res.statusCode).toBe(200)
        expect(recordAid).toHaveBeenCalledWith(7, 6, 3, 's1', 'hint')
    })
})

describe('GET /quest-sets/:id/quests', () => {
    it('시험형 세트도 힌트·풀이 글 없이 보낸다', async () => {
        vi.mocked(getQuests).mockResolvedValue([{ id: 1, kind: 'terminal', has_hint: true, has_solution: true, first_seen: [{ term: 'ls' }] }] as any)
        vi.mocked(isTimedSet).mockResolvedValue(true)

        const res = await (await app()).inject({ method: 'GET', url: '/quest-sets/3/quests', headers })

        expect(res.json()[0]).toMatchObject({ has_hint: false, has_solution: false, first_seen: [], timed: true })
        expect(res.json()[0]).not.toHaveProperty('solution')
        expect(res.json()[0]).not.toHaveProperty('hint')
    })
})
