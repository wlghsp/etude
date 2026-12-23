import type { FastifyPluginAsync, FastifyReply } from 'fastify'
import { authMiddleware } from '../plugins/auth-guard.js'
import { docker } from '../plugins/docker.js'
import { getSession } from '../services/session-registry.js'
import { getQuestContext } from '../services/quest.js'
import { checkRun } from '../services/set-run.js'
import { FileChangedError, FileUnsupportedError, getFileEditor, MAX_FILE_BYTES, readFile, saveFile } from '../services/file-edit.js'

// 파일 편집기 문제의 파일 읽기·저장 (docs/specs/spec_file_editor_quests.md).
// 검사는 /code 와 같다: 본인 세션 컨테이너, 그 세션 세트의 문제, 시간 제한 세트면 시작 기록. 파일은 경로가 아니라 목록의 번호로 고른다.
export const fileRoutes: FastifyPluginAsync = async (app) => {
    // 통과하면 컨테이너와 파일 경로를, 아니면 응답을 보내고 null 을 돌려준다
    async function target(req: any, reply: FastifyReply): Promise<{ containerId: string; path: string } | null> {
        const { containerId, questId, sessionId, file } = (req.body ?? {}) as Record<string, unknown>
        if (typeof containerId !== 'string' || !Number.isInteger(questId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36
            || !Number.isInteger(file) || (file as number) < 0) {
            reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
            return null
        }
        const session = getSession(containerId)
        if (!session || session.userId !== req.user.userId) { reply.code(403).send({ error: '이 컨테이너에 대한 권한이 없습니다.' }); return null }

        const quest = await getQuestContext(questId as number)
        if (!quest) { reply.code(404).send({ error: '퀘스트를 찾을 수 없습니다.' }); return null }
        if (quest.questSetId !== session.questSetId) { reply.code(403).send({ error: '이 세션의 세트에 속한 퀘스트가 아닙니다.' }); return null }

        const editor = await getFileEditor(questId as number)
        if (!editor) { reply.code(404).send({ error: '파일 편집기 문제가 아니에요.' }); return null }
        const path = editor.files[file as number]
        if (path === undefined) { reply.code(400).send({ error: '요청이 올바르지 않습니다.' }); return null }

        const run = await checkRun(req.user.userId, session.questSetId, sessionId)
        if (!run.ok) {
            reply.code(403).send({ error: run.reason === 'expired' ? '시간이 끝났어요.' : '시험이 시작되지 않았어요.', expired: run.reason === 'expired' })
            return null
        }
        return { containerId, path }
    }

    function fail(e: unknown, reply: FastifyReply) {
        if (e instanceof FileChangedError) return reply.code(409).send({ error: '터미널에서 이 파일이 바뀌었어요.' })
        if (e instanceof FileUnsupportedError) return reply.code(422).send({ error: '편집기로 열 수 없는 파일이에요. 터미널에서 확인해 주세요.' })
        console.error('[file] error:', e)
        return reply.code(502).send({ error: '실습 환경과 연결이 흔들렸어요. 잠시 뒤 다시 해 주세요.' })
    }

    app.post('/file/read', { preHandler: authMiddleware }, async (req: any, reply) => {
        const t = await target(req, reply)
        if (!t) return reply
        try { return await readFile(docker, t.containerId, t.path) } catch (e) { return fail(e, reply) }
    })

    app.post('/file/save', { preHandler: authMiddleware }, async (req: any, reply) => {
        const { text, version } = (req.body ?? {}) as Record<string, unknown>
        if (typeof text !== 'string' || typeof version !== 'string' || !/^([0-9a-f]{64})?$/.test(version)) return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        if (Buffer.byteLength(text, 'utf8') > MAX_FILE_BYTES) return reply.code(400).send({ error: '파일이 너무 커요 (64KB 까지).' })
        const t = await target(req, reply)
        if (!t) return reply
        try { return await saveFile(docker, t.containerId, t.path, text, version) } catch (e) { return fail(e, reply) }
    })
}
