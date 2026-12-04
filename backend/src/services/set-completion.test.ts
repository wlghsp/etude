import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { buildCompletion, recordSetCompletion, type CompletionQuest, type CompletionAttempt } from './set-completion.js'

const quests: CompletionQuest[] = [
    { questId: 12, orderIndex: 2, title: '두번째' },
    { questId: 11, orderIndex: 1, title: '첫번째' },
]
const att = (o: Partial<CompletionAttempt> & { questId: number }): CompletionAttempt =>
    ({ passed: false, elapsedSec: null, hintUsed: false, solutionUsed: false, ...o })

describe('buildCompletion', () => {
    it('모든 퀘스트에 통과한 시도가 있으면 order_index 순으로 문제별 내역과 합계를 만든다', () => {
        const c = buildCompletion(quests, [
            att({ questId: 12, passed: true, elapsedSec: 50, hintUsed: true }),
            att({ questId: 11, passed: true, elapsedSec: 30 }),
        ])

        expect(c).toMatchObject({ questCount: 2, totalSeconds: 80, hintFreeCount: 1, solutionFreeCount: 2 })
        expect(c!.detail.map((d) => d.questId)).toEqual([11, 12])
    })

    it('통과한 시도 중 가장 짧은 시간과 그 시도의 힌트·풀이를 쓰고, 시도 횟수는 그 세션의 전체 채점 수다', () => {
        const c = buildCompletion([quests[1]!], [
            att({ questId: 11, passed: false, elapsedSec: 5 }),
            att({ questId: 11, passed: true, elapsedSec: 90, solutionUsed: true }),
            att({ questId: 11, passed: true, elapsedSec: 40, hintUsed: true }),
        ])

        expect(c!.detail[0]).toMatchObject({ seconds: 40, hintUsed: true, solutionUsed: false, attempts: 3 })
    })

    it('통과하지 못한 퀘스트가 하나라도 있으면 완료가 아니다 (null)', () => {
        expect(buildCompletion(quests, [att({ questId: 11, passed: true, elapsedSec: 1 }), att({ questId: 12, passed: false })])).toBeNull()
        expect(buildCompletion(quests, [att({ questId: 11, passed: true, elapsedSec: 1 })])).toBeNull()
    })

    it('퀘스트가 없는 세트는 완료로 보지 않는다', () => {
        expect(buildCompletion([], [])).toBeNull()
    })

    it('시간이 기록되지 않은 통과 기록은 0초로 센다', () => {
        const c = buildCompletion([quests[1]!], [att({ questId: 11, passed: true, elapsedSec: null })])

        expect(c!.totalSeconds).toBe(0)
    })
})

describe('세션을 바꿔도 남는 기록 (docs/specs/spec_anti_cheat.md 2절)', () => {
    const q = [{ questId: 11, orderIndex: 1, title: 'q', kind: 'choice' }]

    it('다른 세션에서 틀린 퀴즈는 이 세션에서 첫 시도에 맞혀도 틀린 적 있음이고, 시도 수에 들어간다', () => {
        const c = buildCompletion(q, [
            att({ questId: 11, passed: false, current: false }),
            att({ questId: 11, passed: true, elapsedSec: 5 }),
        ])

        expect(c!.detail[0]).toMatchObject({ wrong: true, attempts: 2, seconds: 5 })
        expect(c!.firstTryCount).toBe(0)
    })

    it('완료 조건과 걸린 시간은 이 세션의 통과 시도만 본다', () => {
        expect(buildCompletion(q, [att({ questId: 11, passed: true, elapsedSec: 3, current: false })])).toBeNull()
        const c = buildCompletion(q, [att({ questId: 11, passed: true, elapsedSec: 3, current: false }), att({ questId: 11, passed: true, elapsedSec: 40 })])
        expect(c!.detail[0]!.seconds).toBe(40)
    })

    it('서버의 힌트·풀이 기록(다른 세션 포함)이 있으면 사용으로 남긴다', () => {
        const c = buildCompletion([...q, { questId: 12, orderIndex: 2, title: 'r', kind: 'terminal' }], [
            att({ questId: 11, passed: true }), att({ questId: 12, passed: true }),
        ], [{ questId: 11, kind: 'hint' }, { questId: 12, kind: 'solution' }])

        expect(c!.detail.map((d) => [d.hintUsed, d.solutionUsed])).toEqual([[true, false], [false, true]])
        expect(c).toMatchObject({ hintFreeCount: 1, solutionFreeCount: 1 })
    })

    it('저장할 때 이 세트를 마지막으로 끝낸 뒤의 채점·힌트 기록을 함께 읽는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1', kind: 'choice' }]] as any)
            .mockResolvedValueOnce([[
                { quest_id: 11, session_id: 'old', passed: 0, elapsed_sec: 2, hint_used: 0, solution_used: 0, aid: null },
                { quest_id: 11, session_id: 'old', passed: null, elapsed_sec: null, hint_used: 0, solution_used: 0, aid: 'hint' },
                { quest_id: 11, session_id: 'sess-1', passed: 1, elapsed_sec: 4, hint_used: 0, solution_used: 0, aid: null },
            ]] as any)
            .mockResolvedValueOnce([{ affectedRows: 0 }] as any)

        await recordSetCompletion(7, 3, 'sess-1')

        const sql = vi.mocked(db.query).mock.calls[1]![0] as string
        expect(sql).toContain('quest_aid')
        expect(sql).toContain('MAX(completed_at)')
        const params = (vi.mocked(db.query).mock.calls[2] as any)[1]
        expect(JSON.parse(params[10])[0]).toMatchObject({ wrong: true, attempts: 2, hintUsed: true })
    })
})

describe('recordSetCompletion', () => {
    beforeEach(() => vi.clearAllMocks())

    it('이 세션(사용자, 세트, 세션 ID)의 채점 기록으로 확인하고, 완료면 문제별 내역과 함께 저장한다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1' }]] as any)
            .mockResolvedValueOnce([[{ quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 0, solution_used: 0 }]] as any)
            .mockResolvedValueOnce([{}] as any)

        const r = await recordSetCompletion(7, 3, 'sess-1')

        expect(r.recorded).toBe(true)
        // 이 세션 + 이 세트를 마지막으로 끝낸 뒤의 다른 세션 (채점 기록과 힌트·풀이 기록)
        expect(vi.mocked(db.query).mock.calls[1]![1]).toEqual([7, 3, 'sess-1', 7, 3, 'sess-1', 7, 3, 'sess-1', 7, 3, 'sess-1'])
        const [insertSql, params] = vi.mocked(db.query).mock.calls[2] as any
        expect(insertSql).toContain('INSERT IGNORE INTO set_completion')
        // 사용자, 세트, 세션, 문제 수, 시간, 힌트 없이, 풀이 없이, 실습 문제 수(kind 없음 → 0), 객관식 수, 첫 시도에 맞힌 수
        expect(params.slice(0, 10)).toEqual([7, 3, 'sess-1', 1, 30, 1, 1, 0, 0, 1])
        expect(JSON.parse(params[10])[0]).toMatchObject({ questId: 11, seconds: 30 })
    })

    const row = (id: number, hintFree: number, solFree: number, o: object = {}) =>
        ({ id, quest_set_id: 3, day: '2026-10-30', quest_count: 1, hint_free_count: hintFree, solution_free_count: solFree, ...o })
    // 방금 저장한 완료의 id 는 insertId (기본: 이력의 마지막 행)
    const savedWith = (recs: any[], insertId = recs[recs.length - 1].id) => vi.mocked(db.query)
        .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1' }]] as any)
        .mockResolvedValueOnce([[{ quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 0, solution_used: 0 }]] as any)
        .mockResolvedValueOnce([{ affectedRows: 1, insertId }] as any)
        .mockResolvedValueOnce([recs] as any)

    it('새로 저장하면 이번에 얻은 XP 와 레벨(전·후)을 함께 돌려준다 (처음 + 퍼펙트 보너스)', async () => {
        savedWith([row(5, 1, 1)])

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        expect(r.xp.gain).toBe(15) // 문제 1개: 처음 10 + 퍼펙트 5
        expect(r.xp.parts).toEqual([{ key: 'base', label: '기본', xp: 10 }, { key: 'perfect', label: '퍼펙트', xp: 5 }])
        expect(r.xp.prevLevel).toMatchObject({ level: 1, xp: 0 })
        expect(r.xp.level).toMatchObject({ level: 1, xp: 15 })
    })

    it('같은 세트를 다시 끝내면 복습 보상(문제당 2)만 돌려준다', async () => {
        savedWith([row(1, 0, 0), row(2, 0, 0)])

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        expect(r.xp.gain).toBe(2)
    })

    it('실습 수·객관식 수·첫 시도 수를 저장하고, 응답의 기본·한 번에 맞히기가 그 값을 따른다 (XP 3판)', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1', kind: 'terminal' }, { id: 12, order_index: 2, title: 'q2', kind: 'choice' }]] as any)
            .mockResolvedValueOnce([[
                { quest_id: 11, passed: 0, elapsed_sec: 10, hint_used: 0, solution_used: 0 }, { quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 0, solution_used: 0 },
                { quest_id: 12, passed: 1, elapsed_sec: 5, hint_used: 0, solution_used: 0 },
            ]] as any)
            .mockResolvedValueOnce([{ affectedRows: 1, insertId: 9 }] as any)
            .mockResolvedValueOnce([[{ id: 9, quest_set_id: 3, day: '2026-10-30', quest_count: 2, hint_free_count: 2, solution_free_count: 2, terminal_count: 1, choice_count: 1, first_try_count: 1, category_weight: '1.20', is_advanced: 0 }]] as any)

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        const params = (vi.mocked(db.query).mock.calls[2] as any)[1]
        expect(params.slice(7, 10)).toEqual([1, 1, 1]) // 실습 1(q1), 객관식 1(q2), 첫 시도에 맞힌 문제 1(q2)
        expect(r.xp.parts).toEqual([{ key: 'base', label: '기본', xp: 43 }, { key: 'firstTry', label: '한 번에 맞히기', xp: 2 }, { key: 'perfect', label: '퍼펙트', xp: 10 }])
        expect(r.xp.gain).toBe(55)
        // 문제별 내역에 유형과 틀린 적 여부를 남긴다 (XP 3판: 지난 완료도 그때 유형으로 계산)
        expect(JSON.parse(params[10]).map((d: any) => [d.kind, d.wrong])).toEqual([['terminal', true], ['choice', false]])
    })

    it('다시 읽은 문제별 내역(question_stats)이 있으면 응답의 기본 XP 가 스스로 풀기·퀴즈 오답을 따른다 (XP 3판, Codex 재점검 권고)', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1', kind: 'terminal' }, { id: 12, order_index: 2, title: 'q2', kind: 'choice' }]] as any)
            .mockResolvedValueOnce([[
                { quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 1, solution_used: 0 },
                { quest_id: 12, passed: 0, elapsed_sec: 5, hint_used: 0, solution_used: 0 }, { quest_id: 12, passed: 1, elapsed_sec: 6, hint_used: 0, solution_used: 0 },
            ]] as any)
            .mockResolvedValueOnce([{ affectedRows: 1, insertId: 9 }] as any)
            .mockResolvedValueOnce([[{ id: 9, quest_set_id: 3, day: '2026-10-30', quest_count: 2, hint_free_count: 1, solution_free_count: 2, terminal_count: 1, choice_count: 1, first_try_count: 1,
                category_weight: '1.20', is_advanced: 0, question_stats: '[{"k": "terminal", "w": 0, "s": 0, "x": 1}, {"k": "choice", "w": 1, "s": 1, "x": 1}]' }]] as any)

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        // 실습(힌트 봄) 30 + 객관식(찍어서 통과) 0 = 30, × 분야 1.2 = 36
        expect(r.xp.parts.find((p: any) => p.key === 'base')).toEqual({ key: 'base', label: '기본', xp: 36 })
    })

    it('같은 사람의 다른 세션이 바로 뒤에 저장돼도, 방금 저장한 완료(insertId)의 XP 를 돌려준다', async () => {
        // 이력: 5(방금 저장, 처음 + 퍼펙트), 6(다른 세션이 뒤에 저장, 복습)
        savedWith([row(5, 1, 1), row(6, 0, 0)], 5)

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        expect(r.xp.gain).toBe(15)
        expect(r.xp.level.xp).toBe(15) // 뒤에 저장된 완료는 '이번 완료 뒤' 레벨에 넣지 않는다
    })

    it('같은 세션의 중복 요청이라 새로 저장되지 않으면 XP 를 돌려주지 않는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1' }]] as any)
            .mockResolvedValueOnce([[{ quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 0, solution_used: 0 }]] as any)
            .mockResolvedValueOnce([{ affectedRows: 0 }] as any)

        const r: any = await recordSetCompletion(7, 3, 'sess-1')

        expect(r.recorded).toBe(true)
        expect(r.xp).toBeUndefined()
    })

    it('통과하지 못한 퀘스트가 있으면 저장하지 않는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 11, order_index: 1, title: 'q1' }, { id: 12, order_index: 2, title: 'q2' }]] as any)
            .mockResolvedValueOnce([[{ quest_id: 11, passed: 1, elapsed_sec: 30, hint_used: 0, solution_used: 0 }]] as any)

        const r = await recordSetCompletion(7, 3, 'sess-1')

        expect(r).toEqual({ recorded: false })
        expect(db.query).toHaveBeenCalledTimes(2)
    })
})

describe('withUserLock', () => {
    it('같은 사람의 작업은 앞의 것이 끝난 뒤에 시작하고, 다른 사람은 기다리지 않는다', async () => {
        const { withUserLock } = await import('./set-completion.js')
        const log: string[] = []
        let releaseA!: () => void
        const a = withUserLock(1, async () => { log.push('a 시작'); await new Promise<void>((r) => { releaseA = r }); log.push('a 끝') })
        const b = withUserLock(1, async () => { log.push('b 시작') })
        const c = withUserLock(2, async () => { log.push('c 시작') })
        await c
        expect(log).toEqual(['a 시작', 'c 시작'])
        releaseA()
        await Promise.all([a, b])
        expect(log).toEqual(['a 시작', 'c 시작', 'a 끝', 'b 시작'])
    })

    it('앞의 작업이 실패해도 다음 작업은 돈다', async () => {
        const { withUserLock } = await import('./set-completion.js')
        const a = withUserLock(3, async () => { throw new Error('boom') })
        await expect(a).rejects.toThrow('boom')
        await expect(withUserLock(3, async () => 'ok')).resolves.toBe('ok')
    })
})
