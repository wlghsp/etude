import type { FastifyPluginAsync } from 'fastify'
import { authMiddleware } from '../plugins/auth-guard.js'
import { DrillError, getDrill, getRound, saveAnswer } from '../services/drill/index.js'

// 계산 훈련 (본인 기록만). docs/specs/spec_drill.md
export const drillRoutes: FastifyPluginAsync = async (app) => {
    const guard = async (reply: any, run: () => Promise<unknown>) => {
        try {
            return await run()
        } catch (e) {
            if (e instanceof DrillError) return reply.code(400).send({ error: e.message })
            throw e
        }
    }
    app.get('/drill', { preHandler: authMiddleware }, async (request: any) => getDrill(request.user.userId))
    app.get('/drill/round', { preHandler: authMiddleware }, async (request: any, reply) => guard(reply, () => getRound(request.user.userId, request.query ?? {})))
    app.post('/drill/answers', { preHandler: authMiddleware }, async (request: any, reply) => guard(reply, () => saveAnswer(request.user.userId, request.body?.skill, request.body?.correct)))
}
