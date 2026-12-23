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
vi.mock('../services/file-edit.js', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/file-edit.js')>()),
    getFileEditor: vi.fn(),
    readFile: vi.fn(),
    saveFile: vi.fn(),
}))

import { buildApp } from '../app.js'
import { getQuestContext } from '../services/quest.js'
import { checkRun } from '../services/set-run.js'
import { FileChangedError, FileUnsupportedError, getFileEditor, readFile, saveFile } from '../services/file-edit.js'
import { registerSession, removeSession } from '../services/session-registry.js'

const tokenFor = (userId: number) => jwt.sign({ userId, name: 't', email: 't@example.com', role: 'member' }, 'test-secret')
const V = 'a'.repeat(64)

describe('POST /file/read, /file/save', () => {
    let app: FastifyInstance
    beforeAll(async () => { app = await buildApp() })
    afterAll(async () => { await app.close() })
    beforeEach(() => {
        vi.clearAllMocks()
        removeSession('c-mine')
        registerSession('c-mine', { userId: 7, questSetId: 11, sandboxType: 'linux-ai' })
        vi.mocked(getQuestContext).mockResolvedValue({ questSetId: 11, sandboxType: 'linux-ai' })
        vi.mocked(getFileEditor).mockResolvedValue({ kind: 'file', files: ['/srv/lab/a.py', '/srv/lab/b.py'], runs: [] })
        vi.mocked(checkRun).mockResolvedValue({ ok: true } as any)
        vi.mocked(readFile).mockResolvedValue({ text: 'x', version: V })
        vi.mocked(saveFile).mockResolvedValue({ version: V })
    })
    const body = { containerId: 'c-mine', questId: 101, sessionId: 's-1', file: 1, text: 'y', version: V }
    const post = (url: string, payload: object, user: number | null = 7) =>
        app.inject({ method: 'POST', url, payload, headers: user === null ? {} : { authorization: `Bearer ${tokenFor(user)}` } })
    const untouched = () => { expect(readFile).not.toHaveBeenCalled(); expect(saveFile).not.toHaveBeenCalled() }

    it('번호로 고른 파일만 읽고 쓴다 (경로를 보내도 쓰지 않는다)', async () => {
        const r = await post('/file/read', { ...body, path: '/etc/shadow' })
        expect(r.statusCode).toBe(200)
        expect(r.json()).toEqual({ text: 'x', version: V })
        expect(vi.mocked(readFile).mock.calls[0]!.slice(1)).toEqual(['c-mine', '/srv/lab/b.py'])
        expect((await post('/file/save', body)).json()).toEqual({ version: V })
        expect(vi.mocked(saveFile).mock.calls[0]!.slice(1)).toEqual(['c-mine', '/srv/lab/b.py', 'y', V])
    })
    for (const url of ['/file/read', '/file/save']) {
        it(`${url}: 권한과 대상이 맞지 않으면 거절하고 컨테이너를 건드리지 않는다`, async () => {
            expect((await post(url, body, null)).statusCode).toBe(401)
            expect((await post(url, body, 8)).statusCode).toBe(403)
            expect((await post(url, { ...body, containerId: 'nope' })).statusCode).toBe(403)
            for (const file of [2, -1, 0.5, '0', undefined]) expect((await post(url, { ...body, file })).statusCode).toBe(400)
            vi.mocked(getFileEditor).mockResolvedValueOnce(null)
            expect((await post(url, body)).statusCode).toBe(404)
            vi.mocked(getQuestContext).mockResolvedValueOnce({ questSetId: 22, sandboxType: 'linux-ai' })
            expect((await post(url, body)).statusCode).toBe(403)
            vi.mocked(checkRun).mockResolvedValueOnce({ ok: false, reason: 'expired' } as any)
            const r = await post(url, body)
            expect(r.statusCode).toBe(403)
            expect(r.json().expired).toBe(true)
            untouched()
        })
    }
    it('너무 큰 글과 꼴이 다른 version 은 400', async () => {
        expect((await post('/file/save', { ...body, text: 'x'.repeat(64 * 1024 + 1) })).statusCode).toBe(400)
        expect((await post('/file/save', { ...body, version: 'zz' })).statusCode).toBe(400)
        expect((await post('/file/save', { ...body, text: undefined })).statusCode).toBe(400)
        untouched()
    })
    it('바뀐 파일은 409, 열 수 없는 파일은 422, 그 밖의 실패는 502', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => {})
        vi.mocked(saveFile).mockRejectedValueOnce(new FileChangedError('x'))
        expect((await post('/file/save', body)).statusCode).toBe(409)
        vi.mocked(readFile).mockRejectedValueOnce(new FileUnsupportedError('x'))
        expect((await post('/file/read', body)).statusCode).toBe(422)
        vi.mocked(readFile).mockRejectedValueOnce(new Error('boom'))
        expect((await post('/file/read', body)).statusCode).toBe(502)
    })
})
