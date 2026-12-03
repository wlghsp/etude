import { describe, it, expect, vi } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { levelOf, weeklyXp, getWeeklyLeaderboard, type CompletionRec } from './xp.js'

let nid = 1
const rec = (setId: number, day: string, o: Partial<CompletionRec> = {}): CompletionRec =>
    ({ id: nid++, questSetId: setId, day, questCount: 4, hintFree: 0, solutionFree: 0, ...o })

describe('levelOf', () => {
    it('누적 XP 100 에서 Lv.2, 450 에서 Lv.3 이 된다 (2판 레벨 표)', () => {
        expect([levelOf(0), levelOf(99), levelOf(100), levelOf(449), levelOf(450)]).toEqual([1, 1, 2, 2, 3])
    })
})

describe('weeklyXp', () => {
    it('최근 7일(오늘 포함) 완료가 그때 늘린 XP 만 더하고, 일주일 넘은 완료는 세지 않는다', () => {
        nid = 1
        const recs = [rec(1, '2026-10-20'), rec(2, '2026-10-25'), rec(3, '2026-10-30')]

        // 오늘 포함 7일 = 10-24 ~ 10-30: 세트 2 (40 XP) + 세트 3 (40 XP)
        expect(weeklyXp(recs, '2026-10-30')).toBe(80)
    })

    it('같은 세트를 다시 끝내면 복습(문제당 2), 처음 퍼펙트가 되면 퍼펙트 보너스가 늘어난 만큼만 센다', () => {
        nid = 1
        const recs = [rec(1, '2026-10-20'), rec(1, '2026-10-29', { hintFree: 4, solutionFree: 4 })]

        // 두 번째 완료: 복습 4×2 + 퍼펙트 보너스 4×5 = 28 (날이 이어지지 않아 연속 보너스는 없다)
        expect(weeklyXp(recs, '2026-10-30')).toBe(28)
    })

    it('기록이 없으면 0', () => {
        expect(weeklyXp([], '2026-10-30')).toBe(0)
    })
})

describe('getWeeklyLeaderboard', () => {
    const row = (id: number, user: number, set: number, day: string) => ({ id, user_id: user, quest_set_id: set, day, quest_count: 4, hint_free_count: 0, solution_free_count: 0 })

    it('회원의 이번 주 XP 를 높은 순으로 돌려주고 XP 0 인 사람은 넣지 않는다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }, { id: 2, name: '나' }, { id: 3, name: '다' }]] as any) // 회원
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([[row(1, 1, 1, '2026-10-29'), row(2, 2, 1, '2026-10-30'), row(3, 2, 2, '2026-10-30'), row(4, 3, 1, '2026-10-01')]] as any)

        const r = await getWeeklyLeaderboard(1)

        expect(r.entries.map((e) => [e.userName, e.xp])).toEqual([['나', 80], ['가', 40]])
        expect(r.me).toEqual({ xp: 40, rank: 2 })
    })

    it('내가 상위 10명 밖이면 rank 는 null 이고 XP 만 돌려준다 (낮은 순위는 드러내지 않는다)', async () => {
        const members = Array.from({ length: 12 }, (_, i) => ({ id: i + 1, name: `m${i + 1}` }))
        // 1~11번은 세트 2개(80 XP), 12번(나)은 세트 1개(40 XP)
        const rows = members.flatMap((m, i) => i < 11
            ? [row(i * 2 + 1, m.id, 1, '2026-10-30'), row(i * 2 + 2, m.id, 2, '2026-10-30')]
            : [row(100, m.id, 1, '2026-10-30')])
        vi.mocked(db.query)
            .mockResolvedValueOnce([members] as any)
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([rows] as any)

        const r = await getWeeklyLeaderboard(12)

        expect(r.entries).toHaveLength(10)
        expect(r.me).toEqual({ xp: 40, rank: null })
    })
})

// XP 규칙 2판 (docs/specs/spec_xp_rules_v2.md 수용 조건 1~3)
import { xpGains, xpOf, firstXp, LEVEL_XP, perfectRetryGain } from './xp.js'

describe('XP 규칙 2판', () => {
    const r = (setId: number, day: string, o: Partial<CompletionRec> = {}): CompletionRec =>
        ({ id: nid++, questSetId: setId, day, questCount: 10, hintFree: 0, solutionFree: 0, terminalCount: 0, firstTry: 0, ...o })
    const parts = (recs: CompletionRec[], i: number) => Object.fromEntries(xpGains(recs)[i]!.parts.map((p) => [p.key, p.xp]))

    // XP 규칙 3판 (docs/specs/spec_xp_rules_v3.md 수용 조건 1·2)
    it('기본(3판): 문제별 내역이 없으면 유형 수로 실습 30, 빈칸·순서 10, 객관식 6 (유형 수가 없는 옛 기록은 0 으로 본다)', () => {
        nid = 1
        expect(parts([r(1, '2026-11-01', { terminalCount: 4, choiceCount: 3 })], 0)).toEqual({ base: 4 * 30 + 3 * 10 + 3 * 6 })
        expect(parts([r(1, '2026-11-01', { terminalCount: undefined, choiceCount: undefined })], 0)).toEqual({ base: 100 })
        expect(firstXp({ questCount: 10, terminalCount: 4, choiceCount: 3 })).toBe(168)
        expect(firstXp({ questCount: 3, terminalCount: 9, choiceCount: 2 })).toBe(90) // 실습 수가 문제 수보다 클 수 없다
        expect(firstXp({ questCount: 5, terminalCount: 2, choiceCount: 9 })).toBe(2 * 30 + 3 * 6) // 객관식 수는 남은 문제 수를 넘지 않는다
    })

    it('기본(3판): 문제별로 스스로 풀면(힌트·풀이 안 봄) ×1.5, 퀴즈를 틀린 적 있으면 ×0.5, 실습은 틀려도 감점 없음', () => {
        const q = (kind: string, wrong: boolean, selfSolved: boolean) => ({ kind, wrong, selfSolved })
        expect(firstXp({ questCount: 1, questions: [q('terminal', true, true)] })).toBe(45)
        expect(firstXp({ questCount: 1, questions: [q('terminal', true, false)] })).toBe(30)
        expect(firstXp({ questCount: 1, questions: [q('choice', true, false)] })).toBe(3)
        expect(firstXp({ questCount: 1, questions: [q('choice', true, true)] })).toBe(5) // 6 × 1.5 × 0.5 = 4.5
        expect(firstXp({ questCount: 2, questions: [q('fill', false, true), q('order', true, false)] })).toBe(15 + 5)
        // 문제별 내역이 있으면 유형 수보다 내역을 따른다
        expect(firstXp({ questCount: 2, terminalCount: 0, choiceCount: 2, questions: [q('terminal', false, false), q('choice', false, false)] })).toBe(36)
        nid = 1
        expect(parts([r(1, '2026-11-01', { questCount: 1, questions: [q('terminal', false, true)], categoryWeight: 1.3, advanced: true })], 0)).toEqual({ base: 76 }) // 45 × 1.69 = 76.05
    })

    it('기본(3판): 분야 배율과 심화 ×1.3 을 곱하고 완료마다 한 번 반올림한다', () => {
        nid = 1
        expect(parts([r(1, '2026-11-01', { questCount: 1, terminalCount: 1, categoryWeight: 1.3, advanced: true })], 0)).toEqual({ base: 51 }) // 50.7
        expect(parts([r(1, '2026-11-01', { questCount: 1, choiceCount: 1, categoryWeight: 0.8 })], 0)).toEqual({ base: 5 }) // 4.8
        expect(firstXp({ questCount: 3, terminalCount: 0, choiceCount: 3, categoryWeight: 0.8 })).toBe(14) // 14.4: 문제마다 반올림하면 15
        expect(firstXp({ questCount: 2, terminalCount: 2, choiceCount: 0, advanced: true })).toBe(78)
        expect(firstXp({ questCount: 5, categoryWeight: 0.57 })).toBe(29) // 50 × 0.57 = 28.5: 부동소수 곱(28.4999…)으로 내림되지 않는다
        expect(firstXp({ questCount: 1, choiceCount: 0, categoryWeight: 0.75, advanced: true, questions: [{ kind: 'fill', wrong: false, selfSolved: false }] })).toBe(10) // 10 × 0.75 × 1.3 = 9.75
    })

    it('배율은 기본에만 붙고 복습·퍼펙트·한 번에 맞히기에는 붙지 않는다 (수용 조건 2)', () => {
        nid = 1
        const w = { categoryWeight: 1.3, advanced: true, hintFree: 10, solutionFree: 10 }
        const recs = [r(1, '2026-11-01', { ...w, firstTry: 10 }), r(1, '2026-11-01', w)]
        expect(parts(recs, 0)).toEqual({ base: 169, firstTry: 20, perfect: 50 })
        expect(parts(recs, 1)).toEqual({ review: 20 })
    })

    it('퍼펙트는 세트마다 처음 한 번 문제당 5, 한 번에 맞히기는 처음 끝낼 때만 문제당 2', () => {
        nid = 1
        const p = { hintFree: 10, solutionFree: 10 }
        const recs = [r(1, '2026-11-01', { firstTry: 7 }), r(1, '2026-11-01', { ...p, firstTry: 10 }), r(1, '2026-11-01', p)]

        expect(parts(recs, 0)).toEqual({ base: 100, firstTry: 14 })
        expect(parts(recs, 1)).toEqual({ review: 20, perfect: 50 }) // 처음 퍼펙트는 복습 때여도 붙는다, 한 번에 맞히기는 처음 끝낼 때만
        expect(parts(recs, 2)).toMatchObject({ review: 20, daily: 50 }) // 퍼펙트는 다시 붙지 않는다, 그날 세 번째 완료
        expect(parts(recs, 2).perfect).toBeUndefined()
    })

    it('복습은 세트마다 3번까지 문제당 2', () => {
        nid = 1
        const days = ['2026-11-01', '2026-11-03', '2026-11-05', '2026-11-07', '2026-11-09']
        const recs = days.map((d) => r(1, d))

        expect(xpGains(recs).map((g) => g.parts.find((p) => p.key === 'review')?.xp ?? 0)).toEqual([0, 20, 20, 20, 0])
    })

    it('연속 학습: 그날 첫 완료에 2일째부터 10 × 연속 일수, 최대 70. 이틀 연달아 쉬면 다시 1일', () => {
        nid = 1
        const days = ['2026-11-01', '2026-11-02', '2026-11-02', '2026-11-03', '2026-11-06', '2026-11-07']
        const recs = days.map((d, i) => r(100 + i, d))
        const streak = xpGains(recs).map((g) => g.parts.find((p) => p.key === 'streak')?.xp ?? 0)

        expect(streak).toEqual([0, 20, 0, 30, 0, 20])
        nid = 1
        const long = Array.from({ length: 10 }, (_, i) => r(200 + i, `2026-11-${String(i + 1).padStart(2, '0')}`))
        expect(xpGains(long).map((g) => g.parts.find((p) => p.key === 'streak')?.xp ?? 0).slice(5)).toEqual([60, 70, 70, 70, 70])
    })

    it('연속 학습은 배지와 같이 하루만 빠진 날을 쉬는 날로 넘긴다 (7일에 한 번, streak.ts)', () => {
        nid = 1
        const recs = ['2026-11-01', '2026-11-02', '2026-11-04', '2026-11-05'].map((d, i) => r(300 + i, d))

        expect(xpGains(recs).map((g) => g.parts.find((p) => p.key === 'streak')?.xp ?? 0)).toEqual([0, 20, 30, 40])
    })

    it('연속 학습은 기록 id 순서와 날짜 순서가 엇갈려도 배지와 같은 연속 일수로 센다', () => {
        nid = 1
        const recs = ['2026-11-01', '2026-11-03', '2026-11-02', '2026-11-04'].map((d, i) => r(400 + i, d))

        // 11-03 기록 때는 11-02 가 비어 쉬는 날로 넘어가 2일, 11-02 기록은 그날까지 2일, 11-04 는 4일
        expect(xpGains(recs).map((g) => g.parts.find((p) => p.key === 'streak')?.xp ?? 0)).toEqual([0, 20, 20, 40])
    })

    it('복습 허브의 예상 XP 는 같은 규칙으로, 지금 문제 수로 계산한다(복습·퍼펙트만)', () => {
        expect(perfectRetryGain(1, false, 12)).toBe(12 * 2 + 12 * 5) // 복습 + 첫 퍼펙트
        expect(perfectRetryGain(2, true, 10)).toBe(10 * 2) // 이미 퍼펙트
        expect(perfectRetryGain(4, true, 10)).toBe(0) // 복습 한도(3번)도 지남
        expect(perfectRetryGain(4, false, 10)).toBe(50) // 퍼펙트만
    })

    it('하루 3세트: 그날 세 번째 완료에만 50 (네 번째부터는 없다)', () => {
        nid = 1
        const recs = Array.from({ length: 4 }, (_, i) => r(300 + i, '2026-11-01'))

        expect(xpGains(recs).map((g) => g.parts.find((p) => p.key === 'daily')?.xp ?? 0)).toEqual([0, 0, 50, 0])
    })

    it('xpOf 는 항목 합계의 합이고, 완료마다 parts 합이 total 이다', () => {
        nid = 1
        const recs = [r(1, '2026-11-01', { terminalCount: 3, firstTry: 5 }), r(2, '2026-11-02'), r(1, '2026-11-02', { hintFree: 10, solutionFree: 10 })]
        const gains = xpGains(recs)

        for (const g of gains) expect(g.total).toBe(g.parts.reduce((s, p) => s + p.xp, 0))
        expect(xpOf(recs)).toBe(gains.reduce((s, g) => s + g.total, 0))
        expect(gains.every((g) => g.parts.every((p) => p.xp > 0 && p.label.length > 0))).toBe(true)
    })

    it('레벨 표: 100·450·1000·2000·3500·6000·10000·18000·30000, Lv.10 뒤로는 10000 마다', () => {
        expect(LEVEL_XP).toEqual([0, 100, 450, 1000, 2000, 3500, 6000, 10000, 18000, 30000])
        expect([levelOf(0), levelOf(99), levelOf(100), levelOf(449), levelOf(450), levelOf(29999), levelOf(30000), levelOf(39999), levelOf(40000), levelOf(55000)])
            .toEqual([1, 1, 2, 2, 3, 9, 10, 10, 11, 12])
    })
})
