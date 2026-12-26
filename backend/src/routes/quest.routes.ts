import type { FastifyPluginAsync } from "fastify";
import { canAccessQuestSet, getChoiceQuest, getQuestContext, getQuests, getQuestSets, gradeQuest, judgeAnswer } from "../services/quest.js";
import { getSession } from "../services/session-registry.js";
import { recordAttempt } from "../services/progress.js";
import { recordSetCompletion } from "../services/set-completion.js";
import { checkRun, finishRun, startRun, type RunCheck } from "../services/set-run.js";
import { findResumableRun } from "../services/set-resume.js";
import { failedAttempts, isTimedSet, sessionCompleted } from "../services/answer-reveal.js";
import { aidFlags, getAidQuest, passedInSession, recordAid } from "../services/quest-aid.js";
import { docker } from '../plugins/docker.js'
import { authMiddleware } from "../plugins/auth-guard.js";

// 시간 제한 세트에서 마감 뒤(또는 시작 기록 없이) 온 요청을 거부하는 응답
const runRejection = (check: Extract<RunCheck, { ok: false }>) =>
    ({ error: check.reason === 'expired' ? '시간이 끝났어요.' : '시험이 시작되지 않았어요.', expired: check.reason === 'expired' })

export const questRoutes: FastifyPluginAsync = async (app) => {
    app.get('/quest-sets', { preHandler: authMiddleware }, async (req: any) => {
        return getQuestSets(req.user.userId, req.user.role)
    })

    app.get<{ Params: { id: string }}>('/quest-sets/:id/quests', { preHandler: authMiddleware },async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const allowed = await canAccessQuestSet(req.user.userId, req.user.role, questSetId)
        if (!allowed) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.'})
        const quests = await getQuests(questSetId)
        // 힌트·풀이 글은 어느 세트도 보내지 않는다 (getQuests). 시험형 세트는 힌트·풀이가 없다고 알리고 처음 나오는 명령 안내도 보내지 않는다
        // timed: 화면이 시작 응답을 받기 전에도 시험형임을 알게 해 정답 보기·풀이 권유를 숨긴다
        return (await isTimedSet(questSetId)) ? quests.map((q) => ({ ...q, has_hint: false, has_solution: false, first_seen: [], timed: true })) : quests
    })

    // 세트 이어 풀기 (docs/specs/spec_resume_set.md): 이 사람이 이어 풀 수 있는 세션과 푼 문제. 정답·해설은 담지 않는다.
    app.get<{ Params: { id: string } }>('/quest-sets/:id/resume', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        if (!Number.isInteger(questSetId)) return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        const allowed = await canAccessQuestSet(req.user.userId, req.user.role, questSetId)
        if (!allowed) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        return findResumableRun(req.user.userId, questSetId)
    })

    // 시간 제한 세트(시험형)의 시작. 시작 시각을 서버가 기록하고 남은 시간을 돌려준다 (제한이 없는 세트는 null).
    app.post<{ Params: { id: string }, Body: { sessionId?: string } }>('/quest-sets/:id/start', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const sessionId = req.body?.sessionId
        if (!Number.isInteger(questSetId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        const allowed = await canAccessQuestSet(req.user.userId, req.user.role, questSetId)
        if (!allowed) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        return startRun(req.user.userId, questSetId, sessionId)
    })

    // 시험을 일찍 마친다 (docs/specs/spec_coding_interview.md). 마친 뒤에는 제출할 수 없고 풀이를 볼 수 있다.
    app.post<{ Params: { id: string }, Body: { sessionId?: string } }>('/quest-sets/:id/finish', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const sessionId = req.body?.sessionId
        if (!Number.isInteger(questSetId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        if (!(await canAccessQuestSet(req.user.userId, req.user.role, questSetId))) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        const done = await finishRun(req.user.userId, questSetId, sessionId)
        if (done === 'untimed') return reply.code(404).send({ error: '시간 제한이 있는 세트가 아니에요.' })
        if (done === 'not_started') return reply.code(403).send(runRejection({ ok: false, reason: 'not_started' }))
        return { finished: true }
    })

    // 객관식 답 제출 (docs/specs/spec_quiz_sets.md). 컨테이너 없이 서버가 정답을 판정하고 채점 기록을 남긴다.
    // 정답일 때만 해설을 돌려준다 (오답일 때 정답이 드러나지 않게).
    app.post<{ Params: { id: string }, Body: { questId?: number; sessionId?: string; choiceIndex?: number; answer?: number[]; elapsedSec?: number; hintUsed?: boolean } }>(
        '/quest-sets/:id/answer', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const { questId, sessionId, choiceIndex, answer, elapsedSec } = req.body ?? {}
        if (!Number.isInteger(questSetId) || !Number.isInteger(questId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        const allowed = await canAccessQuestSet(req.user.userId, req.user.role, questSetId)
        if (!allowed) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })

        const run = await checkRun(req.user.userId, questSetId, sessionId)
        if (!run.ok) return reply.code(403).send(runRejection(run))

        const quest = await getChoiceQuest(questId as number)
        if (!quest || quest.questSetId !== questSetId || !['choice', 'order', 'fill'].includes(quest.kind)) {
            return reply.code(404).send({ error: '답을 고르는 퀘스트를 찾을 수 없습니다.' })
        }
        // 객관식은 번호 하나(choiceIndex), 순서 맞추기·빈칸 채우기는 번호 배열(answer)
        const judged = judgeAnswer(quest, quest.kind === 'choice' ? choiceIndex : answer)
        if (judged === null) return reply.code(400).send({ error: '선택한 답이 올바르지 않습니다.' })
        const { passed, results } = judged

        try {
            // 힌트 사용은 화면 값(hintUsed)이 아니라 서버 기록으로 정한다 (docs/specs/spec_anti_cheat.md). 본문 값은 옛 화면 호환으로 받기만 한다
            const aids = await aidFlags(req.user.userId, questId as number, sessionId)
            await recordAttempt(req.user.userId, questId as number, questSetId, sessionId, passed, elapsedSec, aids.hintUsed, false)
        } catch (e) { console.error('[answer] recordAttempt error:', e) }

        // 정답일 때만 해설을 준다. 순서·빈칸은 오답에도 자리별 결과를 준다 (어디가 틀렸는지 알려 주기 위해)
        return { passed, ...(results ? { results } : {}), ...(passed ? { explanation: quest.explanation } : {}) }
    })

    // 순서·빈칸 정답 보기 (docs/specs/spec_question_types.md "정답 보기"). 막혀도 결국 풀 수 있게, 이 세션에서 2번 이상 틀린 문제만.
    // 정답 보기만으로는 통과가 아니다. 화면이 정답을 칸에 채우고 학습자가 "정답 확인"을 눌러야 통과한다(힌트 사용으로 기록).
    app.post<{ Params: { id: string }, Body: { questId?: number; sessionId?: string } }>(
        '/quest-sets/:id/reveal', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const { questId, sessionId } = req.body ?? {}
        if (!Number.isInteger(questSetId) || !Number.isInteger(questId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        if (!(await canAccessQuestSet(req.user.userId, req.user.role, questSetId))) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        const run = await checkRun(req.user.userId, questSetId, sessionId)
        if (!run.ok) return reply.code(403).send(runRejection(run))
        const quest = await getChoiceQuest(questId as number)
        if (!quest || quest.questSetId !== questSetId || !['order', 'fill'].includes(quest.kind) || !quest.answerSpec) {
            return reply.code(404).send({ error: '정답을 볼 수 있는 문제가 아닙니다.' })
        }
        if (await isTimedSet(questSetId)) return reply.code(403).send({ error: '시험형 세트에서는 정답을 볼 수 없어요.' })
        if (await sessionCompleted(req.user.userId, questSetId, sessionId)) return reply.code(403).send({ error: '이미 끝낸 세트예요. 새로 시작하면 다시 풀 수 있어요.' })
        if ((await failedAttempts(req.user.userId, questId as number, sessionId)) < 2) {
            return reply.code(403).send({ error: '두 번 이상 시도한 뒤에 정답을 볼 수 있어요.' })
        }
        await recordAid(req.user.userId, questId as number, questSetId, sessionId, 'hint') // 정답을 보고 맞히면 힌트를 쓴 것 (서버가 기록)
        return { answer: quest.answerSpec, explanation: quest.explanation }
    })

    // 힌트·풀이 글 받기 (docs/specs/spec_anti_cheat.md 1절). 통과 전이면 서버가 사용을 기록한다. 이미 통과한 문제(맞힌 뒤 모범 풀이)는 기록하지 않는다.
    app.post<{ Params: { id: string }, Body: { questId?: number; sessionId?: string; kind?: string } }>(
        '/quest-sets/:id/aid', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const { questId, sessionId, kind } = req.body ?? {}
        if (!Number.isInteger(questSetId) || !Number.isInteger(questId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36
            || (kind !== 'hint' && kind !== 'solution')) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        if (!(await canAccessQuestSet(req.user.userId, req.user.role, questSetId))) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        const run = await checkRun(req.user.userId, questSetId, sessionId)
        // 시험형 세트: 힌트는 없다. 풀이는 시험이 끝났거나(마감·마치기) 이 세션에서 통과한 문제만 준다 (docs/specs/spec_coding_interview.md)
        const timedOver = !run.ok && run.reason === 'expired' && kind === 'solution'
        if (!run.ok && !timedOver) return reply.code(403).send(runRejection(run))
        if (run.ok && (await isTimedSet(questSetId)) && (kind === 'hint' || !(await passedInSession(req.user.userId, questId as number, sessionId)))) {
            return reply.code(403).send({ error: kind === 'hint' ? '시험형 세트에는 힌트가 없어요.' : '풀이는 문제를 맞히거나 시험을 마친 뒤에 볼 수 있어요.' })
        }
        const quest = await getAidQuest(questId as number)
        const text = kind === 'hint' ? quest?.hint : quest?.kind === 'terminal' ? quest.solution : null
        if (!quest || quest.questSetId !== questSetId || !text?.trim()) return reply.code(404).send({ error: '볼 수 있는 힌트나 풀이가 없어요.' })
        if (!(await passedInSession(req.user.userId, questId as number, sessionId))) {
            await recordAid(req.user.userId, questId as number, questSetId, sessionId, kind)
        }
        return { text }
    })

    // 세트 완료 기록. 이 세션에서 세트의 모든 퀘스트를 통과했는지 서버가 quest_attempt 로 직접 확인한 뒤에만 저장한다.
    app.post<{ Params: { id: string }, Body: { sessionId?: string } }>('/quest-sets/:id/complete', { preHandler: authMiddleware }, async (req: any, reply) => {
        const questSetId = Number(req.params.id)
        const sessionId = req.body?.sessionId
        if (!Number.isInteger(questSetId) || typeof sessionId !== 'string' || sessionId.length === 0 || sessionId.length > 36) {
            return reply.code(400).send({ error: '요청이 올바르지 않습니다.' })
        }
        const allowed = await canAccessQuestSet(req.user.userId, req.user.role, questSetId)
        if (!allowed) return reply.code(403).send({ error: '이 세트에 접근할 권한이 없습니다.' })
        const run = await checkRun(req.user.userId, questSetId, sessionId)
        if (!run.ok) return reply.code(403).send(runRejection(run))
        const result = await recordSetCompletion(req.user.userId, questSetId, sessionId)
        if (!result.recorded) return reply.code(409).send({ error: '이 세션에서 세트의 모든 퀘스트를 통과하지 않았습니다.' })
        return { recorded: true, xp: result.xp }
    })

    // 본인 세션의 컨테이너만, 그 세션의 세트에 속한 퀘스트만 채점한다.
    // questSetId는 body가 아니라 서버가 조회한 값(세션·DB)을 쓴다.
    app.post('/grade', { preHandler: authMiddleware }, async (req: any, reply) => {
        // hintUsed·solutionUsed 는 옛 화면이 보내지만 쓰지 않는다 (서버 기록 quest_aid 를 쓴다)
        const { containerId, questId, sessionId, elapsedSec }
            = req.body as {
                containerId: string
                questId: number
                sessionId: string
                elapsedSec?: number
            }

        const session = getSession(containerId)
        if (!session || session.userId !== req.user.userId) {
            return reply.code(403).send({ error: '이 컨테이너에 대한 권한이 없습니다.' })
        }

        const quest = await getQuestContext(questId)
        if (!quest) return reply.code(404).send({ error: '퀘스트를 찾을 수 없습니다.' })
        if (quest.questSetId !== session.questSetId) {
            return reply.code(403).send({ error: '이 세션의 세트에 속한 퀘스트가 아닙니다.' })
        }

        const run = await checkRun(req.user.userId, session.questSetId, sessionId)
        if (!run.ok) return reply.code(403).send(runRejection(run))

        const { passed, checks, tests } = await gradeQuest(containerId, questId, docker)

        try {
            // 함수 문제는 푼 뒤에도 고쳐서 다시 낼 수 있다. 그 시도는 기록하지 않는다 (처음에 맞힌 기록이 깎이지 않게)
            if (!(tests && await passedInSession(req.user.userId, questId, sessionId))) {
                const aids = await aidFlags(req.user.userId, questId, sessionId) // 힌트·풀이 사용은 서버 기록으로 (docs/specs/spec_anti_cheat.md)
                await recordAttempt(req.user.userId, questId, session.questSetId, sessionId, passed, elapsedSec, aids.hintUsed, aids.solutionUsed)
            }
        } catch (e) { console.error('[grade] recordAttempt error:', e) }

        return { passed, ...(checks ? { checks } : {}), ...(tests ? { tests } : {}) }
    })
}
