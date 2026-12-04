import type { FastifyPluginAsync } from "fastify"
import { getCheatSignals } from '../services/cheat-signals.js'
import { adminMiddleware } from "../plugins/auth-guard.js";
import { createUser, getAllUsers, resetPassword } from "../services/user.js";
import { FEEDBACK_STATUSES, getFeedbackList, setFeedbackStatus, type FeedbackStatus } from "../services/feedback.js";
import { deleteAttachment, deleteFeedbackAttachments, getAttachment } from "../services/feedback-attachments.js";
import { categoryExists, getCategoriesForAdmin, grantCategoryAccess, revokeCategoryAccess, setCategoryPublic } from "../services/category-access.js";
import { getQuestSetsForAdmin, grantQuestSetAccess, revokeQuestSetAccess, setQuestSetPublic } from "../services/quest.js";
import { getAdminStats, getUserUsage } from "../services/admin-stats.js";


export const adminRoutes: FastifyPluginAsync = async (app) => {
    app.post('/admin/users', { preHandler: adminMiddleware }, async (request) => {
        const { name, email, password } = request.body as { name: string; email: string; password: string }
        return createUser(name, email, password)
    })

    app.patch('/admin/users/:id/password', { preHandler: adminMiddleware }, async (request) => {
        const { id } = request.params as { id: string}
        const { password } = request.body as { password: string}
        await resetPassword(id, password)
        return { ok: true }
    })

    app.get('/admin/feedback', { preHandler: adminMiddleware }, async () => getFeedbackList())

    // 피드백 처리 상태 바꾸기 (docs/specs/spec_admin_feedback.md)
    app.patch<{ Params: { id: string } }>('/admin/feedback/:id/status', { preHandler: adminMiddleware }, async (request, reply) => {
        const id = Number(request.params.id)
        if (!Number.isInteger(id)) return reply.code(400).send({ error: '잘못된 번호입니다.' })
        const { status } = (request.body ?? {}) as { status?: unknown }
        if (!FEEDBACK_STATUSES.includes(status as FeedbackStatus)) return reply.code(400).send({ error: '상태 값이 올바르지 않습니다.' })
        if (!(await setFeedbackStatus(id, status as FeedbackStatus))) return reply.code(404).send({ error: '피드백을 찾을 수 없습니다.' })
        return { ok: true }
    })

    app.get<{ Params: { id: string } }>('/admin/feedback/attachments/:id', { preHandler: adminMiddleware }, async (request, reply) => {
        const id = Number(request.params.id)
        const attachment = Number.isInteger(id) ? await getAttachment(id) : null
        if (!attachment) return reply.code(404).send({ error: '첨부를 찾을 수 없습니다.' })
        return reply
            .type(attachment.mime)
            .header('X-Content-Type-Options', 'nosniff')
            .header('Content-Disposition', `attachment; filename="feedback-${attachment.feedback_id}-${attachment.id}"`)
            .send(attachment.data)
    })

    app.delete<{ Params: { id: string } }>('/admin/feedback/attachments/:id', { preHandler: adminMiddleware }, async (request, reply) => {
        const id = Number(request.params.id)
        if (!Number.isInteger(id)) return reply.code(400).send({ error: '잘못된 번호입니다.' })
        await deleteAttachment(id)
        return { ok: true }
    })

    app.delete<{ Params: { id: string } }>('/admin/feedback/:id/attachments', { preHandler: adminMiddleware }, async (request, reply) => {
        const id = Number(request.params.id)
        if (!Number.isInteger(id)) return reply.code(400).send({ error: '잘못된 번호입니다.' })
        await deleteFeedbackAttachments(id)
        return { ok: true }
    })

    app.get('/admin/users', { preHandler: adminMiddleware }, async () => getAllUsers())

    app.get('/admin/quest-sets', { preHandler: adminMiddleware }, async () => getQuestSetsForAdmin())

    app.patch<{ Params: { id: string }}>('/admin/quest-sets/:id', { preHandler: adminMiddleware }, async (request) => {
        const { id } = request.params
        const { is_public } = request.body as { is_public: boolean}
        await setQuestSetPublic(Number(id), is_public)
        return { ok: true }
    })

    app.post<{ Params: { id: string }}>('/admin/quest-sets/:id/access', { preHandler: adminMiddleware }, async (request) => {
        const { id } = request.params
        const { userId } = request.body as { userId: number}
        await grantQuestSetAccess(Number(id), userId)
        return { ok: true }
    })

    app.delete<{ Params: { id: string; userId: string }}>('/admin/quest-sets/:id/access/:userId', { preHandler: adminMiddleware }, async (request) => {
        const { id, userId } = request.params
        await revokeQuestSetAccess(Number(id), Number(userId))
        return { ok: true }
    })

    // 대분류 공개 제어 (docs/specs/spec_visibility_categories.md)
    app.get('/admin/categories', { preHandler: adminMiddleware }, async () => getCategoriesForAdmin())

    // 이용 통계: 인원 수와 합계만 (docs/specs/spec_admin_stats.md)
    app.get('/admin/stats', { preHandler: adminMiddleware }, async () => getAdminStats())
    // 관리자에게만 사용자별 이용 현황을 보여 준다 (docs/specs/spec_admin_user_usage.md)
    app.get('/admin/stats/users', { preHandler: adminMiddleware }, async () => getUserUsage())
    // 의심 신호: 서버 시각 기준 빠른 완료, 터미널 붙여넣기 (docs/specs/spec_anti_cheat.md 4절). 관리자만
    app.get('/admin/stats/signals', { preHandler: adminMiddleware }, async () => getCheatSignals())

    app.patch<{ Params: { category: string } }>('/admin/categories/:category', { preHandler: adminMiddleware }, async (request, reply) => {
        const { is_public } = (request.body ?? {}) as { is_public?: unknown }
        if (typeof is_public !== 'boolean') return reply.code(400).send({ error: 'is_public 은 true/false 여야 합니다.' })
        if (!(await categoryExists(request.params.category))) return reply.code(404).send({ error: '없는 대분류입니다.' })
        await setCategoryPublic(request.params.category, is_public)
        return { ok: true }
    })

    app.post<{ Params: { category: string } }>('/admin/categories/:category/access', { preHandler: adminMiddleware }, async (request, reply) => {
        const { userId } = (request.body ?? {}) as { userId?: unknown }
        if (!Number.isInteger(userId)) return reply.code(400).send({ error: 'userId 가 올바르지 않습니다.' })
        if (!(await categoryExists(request.params.category))) return reply.code(404).send({ error: '없는 대분류입니다.' })
        await grantCategoryAccess(request.params.category, userId as number)
        return { ok: true }
    })

    app.delete<{ Params: { category: string; userId: string } }>('/admin/categories/:category/access/:userId', { preHandler: adminMiddleware }, async (request, reply) => {
        const userId = Number(request.params.userId)
        if (!Number.isInteger(userId)) return reply.code(400).send({ error: 'userId 가 올바르지 않습니다.' })
        await revokeCategoryAccess(request.params.category, userId)
        return { ok: true }
    })


}