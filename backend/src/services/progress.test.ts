import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { getSetProgress, getLeaderboard, retryHint, inProgressBySet } from './progress.js'

describe('getSetProgress', () => {
    beforeEach(() => { vi.clearAllMocks(); vi.mocked(db.query).mockResolvedValue([[]] as any) })

    it('볼 수 있는 세트 규칙(공개/관리자/접근 권한)으로 세트를 조회하고, 세트별 완료 기록을 최근 순으로 붙인다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1, title: 'A', category: '리눅스', unit_id: 3, unit_title: '기초', unit_order: 10, is_review: 1 }, { id: 2, title: 'B', category: 'k8s', unit_id: null, unit_title: null, unit_order: null, is_review: 0 }]] as any)
            .mockResolvedValueOnce([[
                { id: 9, quest_set_id: 1, completed_at: '2026-10-29 10:00:00', total_seconds: 120, quest_count: 3, hint_free_count: 2, solution_free_count: 3, detail: '[{"questId":1,"orderIndex":1,"title":"q","seconds":40,"hintUsed":false,"solutionUsed":false,"attempts":1}]' },
                { id: 8, quest_set_id: 1, completed_at: '2026-10-28 10:00:00', total_seconds: 200, quest_count: 3, hint_free_count: 0, solution_free_count: 3, detail: null },
            ]] as any)

        const r = await getSetProgress(7, 'member')

        const [setSql, setParams] = vi.mocked(db.query).mock.calls[0] as any
        expect(setSql).toContain('is_public = TRUE')
        expect(setSql).toContain('quest_set_access')
        expect(setParams).toEqual(['member', 7, 'member', 7]) // 세트 조건(role,userId) + 대분류 조건(role,userId)
        expect(vi.mocked(db.query).mock.calls[1]![1]).toEqual([7])
        expect(r[0]!.completions.map((c) => c.id)).toEqual([9, 8])
        expect(r[0]!.completions[0]!.detail![0]).toMatchObject({ questId: 1, seconds: 40 })
        expect(r[0]!.completions[1]!.detail).toBeNull()
        expect(r[1]!.completions).toEqual([])
        expect(r[0]!.retry).toBeNull() // 최근 완료가 힌트 2문제(<40%) 라서
        expect(r[1]!.retry).toBeNull()
    })

    it('세트가 속한 단원과 복습 여부를 함께 돌려주고, 단원이 없으면 null 이다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1, title: 'A', category: '리눅스', unit_id: 3, unit_title: '기초', unit_order: 10, is_review: 1, is_advanced: 1 }, { id: 2, title: 'B', category: 'k8s', unit_id: null, unit_title: null, unit_order: null, is_review: 0 }]] as any)
            .mockResolvedValueOnce([[]] as any)

        const r = await getSetProgress(7, 'member')

        expect(vi.mocked(db.query).mock.calls[0]![0]).toContain('LEFT JOIN unit')
        expect(r[0]).toMatchObject({ unitId: 3, unitTitle: '기초', unitOrder: 10, isReview: true, isAdvanced: true })
        expect(r[1]).toMatchObject({ unitId: null, unitTitle: null, unitOrder: null, isReview: false, isAdvanced: false })
    })

    it('문제별 내역 JSON 이 깨져 있어도 목록은 돌려준다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1, title: 'A', category: '리눅스' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, quest_set_id: 1, completed_at: '2026-10-29 10:00:00', total_seconds: 1, quest_count: 1, hint_free_count: 1, solution_free_count: 1, detail: '{깨짐' }]] as any)

        const r = await getSetProgress(7, 'member')

        expect(r[0]!.completions[0]!.detail).toBeNull()
    })
})

describe('세트 안 진행 정도 (docs/specs/spec_set_partial_progress.md)', () => {
    beforeEach(() => { vi.clearAllMocks(); vi.mocked(db.query).mockResolvedValue([[]] as any) })

    it('끝내지 않은 가장 최근 세션의 통과 수와 세트 문제 수를 inProgress 로 붙인다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[
                { id: 1, title: 'A', category: '리눅스', quest_total: 10, sandbox_type: 'linux', time_limit_sec: null },
                { id: 2, title: 'B', category: '리눅스', quest_total: 5, sandbox_type: 'linux', time_limit_sec: null },
            ]] as any)
            .mockResolvedValueOnce([[]] as any)
            .mockResolvedValueOnce([[{ quest_set_id: 1, passed: 7 }, { quest_set_id: 1, passed: 2 }]] as any)

        const r = await getSetProgress(7, 'member')

        const sessSql = vi.mocked(db.query).mock.calls[2]![0] as string
        expect(sessSql).toContain('NOT EXISTS')
        expect(sessSql).toContain('set_completion')
        expect(sessSql).toContain('MAX(a.id) DESC') // 같은 초면 이어 풀기와 같은 세션을 고른다
        expect(vi.mocked(db.query).mock.calls[2]![1]).toEqual([7, 30])
        expect(r[0]!.inProgress).toEqual({ passed: 7, total: 10 })
        expect(r[1]!.inProgress).toBeNull()
    })
})

describe('inProgressBySet', () => {
    const set = (id: number, total: number, sandbox = 'linux', limit: number | null = null) => ({ id, total, sandboxType: sandbox, timeLimitSec: limit })

    it('세트마다 첫 행(가장 최근 세션)만 쓴다', () => {
        const m = inProgressBySet([set(1, 10)], [{ quest_set_id: 1, passed: 3 }, { quest_set_id: 1, passed: 9 }])
        expect(m.get(1)).toEqual({ passed: 3, total: 10 })
    })

    it('이어 풀기 대상이 아닌 세트(시험형, docker-persistent)는 표시하지 않는다', () => {
        const m = inProgressBySet([set(1, 10, 'docker-persistent'), set(2, 10, 'linux', 600)], [{ quest_set_id: 1, passed: 3 }, { quest_set_id: 2, passed: 3 }])
        expect(m.get(1)).toBeUndefined()
        expect(m.get(2)).toBeUndefined()
    })

    it('통과 수가 문제 수를 넘으면 문제 수로 자르고, 문제가 없거나 통과가 0이면 표시하지 않는다', () => {
        const m = inProgressBySet([set(1, 4), set(2, 0), set(3, 5)], [{ quest_set_id: 1, passed: 6 }, { quest_set_id: 2, passed: 1 }, { quest_set_id: 3, passed: 0 }])
        expect(m.get(1)).toEqual({ passed: 4, total: 4 })
        expect(m.get(2)).toBeUndefined()
        expect(m.get(3)).toBeUndefined()
    })
})

describe('retryHint (다시 풀기 추천)', () => {
    const c = (questCount: number, hintFree: number, solutionFree: number) => ({ questCount, hintFreeCount: hintFree, solutionFreeCount: solutionFree })

    it('가장 최근 완료에서 힌트·풀이를 쓴 문제가 40% 이상이면 도움을 쓴 비율(%)을 돌려준다', () => {
        expect(retryHint([c(10, 5, 10)])).toEqual({ assistedPct: 50 })  // 힌트 5문제
        expect(retryHint([c(10, 10, 6)])).toEqual({ assistedPct: 40 })  // 풀이 4문제
        expect(retryHint([c(10, 7, 5)])).toEqual({ assistedPct: 50 })   // 둘 중 많이 쓴 쪽 (겹칠 수 있어 최소치)
    })

    it('40% 미만이거나 완료 기록이 없으면 추천하지 않는다 (null)', () => {
        expect(retryHint([c(10, 7, 10)])).toBeNull()
        expect(retryHint([])).toBeNull()
        expect(retryHint([c(0, 0, 0)])).toBeNull()
    })

    it('가장 최근 완료만 본다: 다시 풀어 퍼펙트가 되면 더 추천하지 않는다', () => {
        expect(retryHint([c(10, 10, 10), c(10, 0, 0)])).toBeNull()
        expect(retryHint([c(10, 2, 2), c(10, 10, 10)])).toEqual({ assistedPct: 80 })
    })
})

describe('getLeaderboard', () => {
    beforeEach(() => vi.clearAllMocks())

    // 완료 기록 한 줄 (recColumns 모양). 첫 완료 XP 는 문제 수·유형으로 정해진다
    const rec = (id: number, user_id: number, quest_set_id: number, quest_count: number, terminal_count = 0) => ({
        id, user_id, quest_set_id, day: '2026-12-01', quest_count, hint_free_count: 0, solution_free_count: 0,
        terminal_count, choice_count: quest_count - terminal_count, category_weight: 1, is_advanced: 0, question_stats: null, first_try_count: 0,
    })

    it('누적 XP 로 순위를 매기고(세트 수가 많아도 XP 가 적으면 뒤), 완료 세트 수는 같은 세트를 여러 번 끝내도 한 번으로 센다. 같으면 세트 수, 그다음 이름순', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1 }, { id: 2 }, { id: 3 }]] as any)
            .mockResolvedValueOnce([[{ id: 10, name: '나' }, { id: 13, name: '라' }, { id: 11, name: '가' }, { id: 12, name: '다' }]] as any)
            .mockResolvedValueOnce([[
                rec(1, 11, 1, 1), rec(2, 11, 2, 1), rec(3, 11, 2, 1), // 객관식 세트 2개(한 번은 다시 끝냄)
                rec(4, 13, 3, 3, 3), // 실습 세트 1개: 세트 수는 적어도 XP 가 더 많다
                rec(5, 12, 3, 3, 3),
            ]] as any)

        const r = await getLeaderboard()

        expect(r.map((u) => [u.userName, u.completed, u.total])).toEqual([['다', 1, 3], ['라', 1, 3], ['가', 2, 3], ['나', 0, 3]])
        expect(r[0]!.xp).toBeGreaterThan(r[2]!.xp)
        expect(r[0]!.xp).toBe(r[1]!.xp)
        expect(r[3]!.xp).toBe(0)
        expect(Object.keys(r[0]!).sort()).toEqual(['completed', 'level', 'title', 'total', 'userId', 'userName', 'xp']) // 세트별 목록은 담지 않는다
    })

    it('XP 는 내 레벨에 쓰는 누적 XP(xpOf)와 같은 값이고, 회원 기록만 읽는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1 }]] as any)
            .mockResolvedValueOnce([[{ id: 10, name: '가' }]] as any)
            .mockResolvedValueOnce([[rec(1, 10, 1, 3, 3), rec(2, 10, 1, 3, 3)]] as any)

        const r = await getLeaderboard()

        const { xpOf, toRec } = await import('./xp.js')
        expect(r[0]!.xp).toBe(xpOf([toRec(rec(1, 10, 1, 3, 3)), toRec(rec(2, 10, 1, 3, 3))]))
        // 이름 옆 레벨·칭호는 누적 XP 의 레벨 (docs/specs/spec_level_up_rewards.md 수용 조건 2)
        const { levelInfo } = await import('./gamification.js')
        expect(r[0]).toMatchObject({ level: levelInfo(r[0]!.xp).level, title: levelInfo(r[0]!.xp).title })
        expect(vi.mocked(db.query).mock.calls[2]![0]).toMatch(/role = 'member'/)
        expect(vi.mocked(db.query).mock.calls[2]![0]).toMatch(/ORDER BY c\.id/)
    })

    it('세트 제목·분야는 응답에 담지 않고(비공개 분야가 새지 않는다), 완료 수·순위는 모든 세트로 센다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1 }, { id: 2 }]] as any)
            .mockResolvedValueOnce([[{ id: 10, name: '가' }]] as any)
            .mockResolvedValueOnce([[rec(1, 10, 2, 1)]] as any)

        const r = await getLeaderboard()

        expect(vi.mocked(db.query).mock.calls[0]![0]).not.toMatch(/title|category/)
        expect(r[0]).toMatchObject({ userId: 10, userName: '가', completed: 1, total: 2 })
    })
})
