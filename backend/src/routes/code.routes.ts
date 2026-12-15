import type { FastifyPluginAsync } from "fastify"
import { authMiddleware } from "../plugins/auth-guard.js"
import { docker } from '../plugins/docker.js'
import { getSession } from "../services/session-registry.js"
import { getQuestContext } from "../services/quest.js"
import { checkRun } from "../services/set-run.js"
import { CodeBusyError, getCodeEditor, MAX_CODE_BYTES, saveAndRun } from "../services/code-run.js"

// 코드 편집기 문제의 저장·예시 실행 (docs/specs/spec_code_editor_quests.md).
// 검사는 /grade 와 같다: 본인 세션 컨테이너, 그 세션 세트의 문제, 시간 제한 세트면 시작 기록. 채점 기록은 남기지 않는다.
export const codeRoutes: FastifyPluginAsync = async (app) => {
    app.post('/code', { preHandler: authMiddleware }, async (req: any, reply) => {
        const { containerId, questId, sessionId, code, run } = (req.body ?? {}) as Record<string, unknown>
        if (typeof containerId !== 'string' || !Number.isInteger(questId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36
            || typeof code !== 'string' || (run !== undefined && typeof run !== 'boolean')) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        if (Buffer.byteLength(code, 'utf8') > MAX_CODE_BYTES) return reply.code(400).send({ error: '코드가 너무 길어요 (64KB 까지).' })

        const session = getSession(containerId)
        if (!session || session.userId !== req.user.userId) return reply.code(403).send({ error: '이 컨테이너에 대한 권한이 없습니다.' })

        const quest = await getQuestContext(questId as number)
        if (!quest) return reply.code(404).send({ error: '퀘스트를 찾을 수 없습니다.' })
        if (quest.questSetId !== session.questSetId) return reply.code(403).send({ error: '이 세션의 세트에 속한 퀘스트가 아닙니다.' })

        const editor = await getCodeEditor(questId as number)
        if (!editor) return reply.code(404).send({ error: '코드 편집기 문제가 아니에요.' })

        const runCheck = await checkRun(req.user.userId, session.questSetId, sessionId)
        if (!runCheck.ok) {
            return reply.code(403).send({ error: runCheck.reason === 'expired' ? '시간이 끝났어요.' : '시험이 시작되지 않았어요.', expired: runCheck.reason === 'expired' })
        }

        try {
            return await saveAndRun(docker, containerId, editor, code, run === true)
        } catch (e) {
            if (e instanceof CodeBusyError) return reply.code(429).send({ error: '아직 앞의 실행이 끝나지 않았어요.' })
            console.error('[code] run error:', e)
            return reply.code(502).send({ error: '실행 환경과 연결이 흔들렸어요. 잠시 뒤 다시 해 주세요.' })
        }
    })
}
