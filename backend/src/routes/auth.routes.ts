import type { FastifyPluginAsync } from "fastify";
import { authMiddleware } from "../plugins/auth-guard.js";
import { login, refreshToken } from "../services/auth.js";
import { GuestPasswordError, changeOwnPassword, getPasswordStatus, keepPasswordNudge } from "../services/user.js";

export const authRoutes: FastifyPluginAsync = async (app) => {
    app.post('/auth/login', async (request, reply) => {
        const { email, password } = request.body as { email: string; password: string }
        try {
            return await login(email, password)
        } catch (e: any) {
            return reply.code(401).send({ error: e.message })
        }
    })

    app.post('/auth/refresh', { preHandler: authMiddleware }, async (request: any) => {
        return { token: refreshToken(request.user) }
    })

    app.get('/me', { preHandler: authMiddleware }, async (request: any) => {
        return request.user
    })

    app.get('/me/password-status', { preHandler: authMiddleware }, async (request: any) => {
        return getPasswordStatus(request.user.userId)
    })

    app.put('/me/password-nudge/keep', { preHandler: authMiddleware }, async (request: any) => {
        await keepPasswordNudge(request.user.userId)
        return { ok: true }
    })

     app.patch('/me/password', { preHandler: authMiddleware }, async (request: any, reply) => {
        const { currentPassword, newPassword } = request.body as { currentPassword: string; newPassword: string }
        try {
            await changeOwnPassword(request.user.userId, currentPassword, newPassword)
            return { ok: true }
        } catch (e: any) {
            if (e instanceof GuestPasswordError) return reply.code(403).send({ error: e.message })
            return reply.code(401).send({ error: e.message })
        }
    })

}