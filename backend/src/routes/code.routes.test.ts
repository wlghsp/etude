import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest'
import type { FastifyInstance } from 'fastify'
import jwt from 'jsonwebtoken'

vi.hoisted(() => {
    process.env.JWT_SECRET = 'test-secret'
})

vi.mock('../services/quest.js', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/quest.js')>()),
    getQuestContext: vi.fn(),
}))
vi.mock('../services/set-run.js', () => ({ checkRun: vi.fn(async () => ({ ok: true })), startRun: vi.fn() }))
vi.mock('../services/code-run.js', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/code-run.js')>()),
    getCodeEditor: vi.fn(),
    saveAndRun: vi.fn(),
}))

import { buildApp } from '../app.js'
import { getQuestContext } from '../services/quest.js'
import { checkRun } from '../services/set-run.js'
import { CodeBusyError, getCodeEditor, saveAndRun } from '../services/code-run.js'
import { registerSession, removeSession } from '../services/session-registry.js'

const editor = { file: '/root/algo/x.py', stdin: '1\n', expected: '1', starter: 'import sys\n' }
const tokenFor = (userId: number) => jwt.sign({ userId, name: 't', email: 't@example.com', role: 'member' }, 'test-secret')

describe('POST /code', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => {
        vi.clearAllMocks()
        removeSession('c-mine')
        registerSession('c-mine', { userId: 7, questSetId: 11, sandboxType: 'linux' })
        vi.mocked(getQuestContext).mockResolvedValue({ questSetId: 11, sandboxType: 'linux' })
        vi.mocked(getCodeEditor).mockResolvedValue(editor)
        vi.mocked(saveAndRun).mockResolvedValue({ saved: true, stdout: '1\n', stderr: '', exitCode: 0, timedOut: false, ms: 12 })
    })
    const post = (body: object, token?: string) =>
        app.inject({ method: 'POST', url: '/code', payload: body, headers: token ? { authorization: `Bearer ${token}` } : {} })
    const body = { containerId: 'c-mine', questId: 101, sessionId: 's-1', code: 'print(1)\n', run: true }

    it('토큰이 없으면 401', async () => {
        expect((await post(body)).statusCode).toBe(401)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('남의 컨테이너·없는 컨테이너는 403이고 실행하지 않는다', async () => {
        expect((await post(body, tokenFor(8))).statusCode).toBe(403)
        expect((await post({ ...body, containerId: 'nope' }, tokenFor(7))).statusCode).toBe(403)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('세션 세트에 속하지 않은 문제는 403', async () => {
        vi.mocked(getQuestContext).mockResolvedValue({ questSetId: 22, sandboxType: 'linux' })
        expect((await post(body, tokenFor(7))).statusCode).toBe(403)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('편집기 문제가 아니면 404', async () => {
        vi.mocked(getCodeEditor).mockResolvedValue(null)
        expect((await post(body, tokenFor(7))).statusCode).toBe(404)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('본문이 틀리면 400 (code 가 문자열이 아님, run 이 불리언이 아님, 세션 없음)', async () => {
        for (const b of [{ ...body, code: 3 }, { ...body, run: 'yes' }, { ...body, sessionId: '' }, { ...body, questId: 'x' }]) {
            expect((await post(b, tokenFor(7))).statusCode).toBe(400)
        }
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('64KB 를 넘는 코드는 400 (한글은 바이트로 센다)', async () => {
        expect((await post({ ...body, code: '가'.repeat(22000) }, tokenFor(7))).statusCode).toBe(400)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('시간이 끝난 시험형 세트는 403', async () => {
        vi.mocked(checkRun).mockResolvedValueOnce({ ok: false, reason: 'expired' })
        const res = await post(body, tokenFor(7))
        expect(res.statusCode).toBe(403)
        expect(res.json().expired).toBe(true)
        expect(saveAndRun).not.toHaveBeenCalled()
    })
    it('실행: 서버의 파일 경로로 저장·실행하고 결과를 돌려준다', async () => {
        const res = await post(body, tokenFor(7))
        expect(res.statusCode).toBe(200)
        expect(res.json()).toMatchObject({ saved: true, stdout: '1\n', exitCode: 0 })
        expect(saveAndRun).toHaveBeenCalledWith(expect.anything(), 'c-mine', editor, 'print(1)\n', true)
    })
    it('run 이 없으면 저장만', async () => {
        vi.mocked(saveAndRun).mockResolvedValue({ saved: true })
        const res = await post({ ...body, run: undefined }, tokenFor(7))
        expect(res.json()).toEqual({ saved: true })
        expect(saveAndRun).toHaveBeenCalledWith(expect.anything(), 'c-mine', editor, 'print(1)\n', false)
    })
    it('앞 실행이 안 끝났으면 429, 실행 환경 오류는 502', async () => {
        vi.mocked(saveAndRun).mockRejectedValueOnce(new CodeBusyError('busy'))
        expect((await post(body, tokenFor(7))).statusCode).toBe(429)
        vi.mocked(saveAndRun).mockRejectedValueOnce(new Error('docker gone'))
        expect((await post(body, tokenFor(7))).statusCode).toBe(502)
    })
})
