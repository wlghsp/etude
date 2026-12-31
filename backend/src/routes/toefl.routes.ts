import type { FastifyPluginAsync } from 'fastify'
import { adminMiddleware } from '../plugins/auth-guard.js'
import { getItem, getToefl, saveAttempt, ToeflError } from '../services/toefl/index.js'

// 토플 연습 (관리자만, 본인 기록만). docs/specs/spec_toefl.md
export const toeflRoutes: FastifyPluginAsync = async (app) => {
    const guard = async (reply: any, run: () => Promise<unknown>) => {
        try {
            return await run()
        } catch (e) {
            if (e instanceof ToeflError) return reply.code(e.status).send({ error: e.message })
            throw e
        }
    }
    app.get('/toefl', { preHandler: adminMiddleware }, async (request: any) => getToefl(request.user.userId))
    app.get<{ Params: { key: string } }>('/toefl/items/:key', { preHandler: adminMiddleware }, async (request: any, reply) => guard(reply, () => getItem(request.user.userId, request.params.key)))
    app.post('/toefl/attempts', { preHandler: adminMiddleware }, async (request: any, reply) => guard(reply, () => saveAttempt(request.user.userId, request.body)))
}
