import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { levelInfo, BADGES, snapshot, getGamification } from './gamification.js'
import type { CompletionRec } from './xp.js'
import type { SetInfo } from './feed-cheers.js'

const sets: SetInfo[] = [{ id: 1, category: '리눅스', unitId: 1 }, { id: 2, category: '리눅스', unitId: 1 }, { id: 3, category: '도커', unitId: 5 }]
let nid = 1
const rec = (setId: number, day: string, o: Partial<CompletionRec> = {}): CompletionRec =>
    ({ id: nid++, questSetId: setId, day, questCount: 4, hintFree: 0, solutionFree: 0, ...o })

describe('levelInfo', () => {
    it('다음 레벨의 칭호를 준다. 칭호가 더 없으면 null (docs/specs/spec_level_up_rewards.md 수용 조건 1)', () => {
        expect(levelInfo(0).nextTitle).toBe('견습생')
        expect(levelInfo(18000).level).toBe(9)
        expect(levelInfo(18000).nextTitle).toBe('레전드')
        expect(levelInfo(30000).nextTitle).toBeNull()
        expect(levelInfo(90000).nextTitle).toBeNull()
    })
    it('레벨 2 는 100 XP, 3 은 450 XP, 이번 레벨에서 쌓은 값과 필요한 값과 비율을 돌려준다', () => {
        expect(levelInfo(0)).toMatchObject({ level: 1, title: '새싹', into: 0, need: 100, pct: 0 })
        expect(levelInfo(275)).toMatchObject({ level: 2, title: '견습생', into: 175, need: 350, pct: 50 })
        expect(levelInfo(450).level).toBe(3)
    })

    it('호칭 목록을 넘어서는 레벨은 마지막 호칭을 쓴다', () => {
        expect(levelInfo(50 * 30 * 29).title).toBe('레전드')
    })
})

describe('badges', () => {
    it('배지 15종이 정의돼 있고 id 가 겹치지 않는다', () => {
        expect(BADGES).toHaveLength(15)
        expect(new Set(BADGES.map((b) => b.id)).size).toBe(15)
    })

    it('공개 첫 주(11/30~12/6)에 세트를 3번 끝내면 첫 주 개척자 배지가 열린다', () => {
        nid = 1
        const inWeek = snapshot([rec(1, '2026-11-30'), rec(2, '2026-12-02'), rec(1, '2026-12-06')], sets, '2026-12-06')
        expect(inWeek.badges.has('launch')).toBe(true)
        const two = snapshot([rec(1, '2026-11-30'), rec(2, '2026-12-02')], sets, '2026-12-06')
        expect(two.badges.has('launch')).toBe(false)
        // 기간 밖의 완료는 세지 않는다 (공개 전 11/29, 기간이 끝난 12/7 이후)
        const outside = snapshot([rec(1, '2026-11-29'), rec(2, '2026-12-07'), rec(1, '2026-12-08')], sets, '2026-12-08')
        expect(outside.badges.has('launch')).toBe(false)
    })

    it('완료 기록이 없으면 모두 잠겨 있다', () => {
        expect(snapshot([], sets, '2026-10-30').badges.size).toBe(0)
    })

    it('단원을 모두 끝내면 단원 정복, 분야를 모두 끝내면 분야 정복 배지가 열린다', () => {
        nid = 1
        const unit = snapshot([rec(1, '2026-10-30'), rec(2, '2026-10-30')], sets, '2026-10-30')
        expect(unit.badges.has('unit')).toBe(true)
        expect(unit.badges.has('category')).toBe(true) // 리눅스(세트 1·2)를 모두 끝냄
        expect(snapshot([rec(1, '2026-10-30')], sets, '2026-10-30').badges.has('unit')).toBe(false)
        // 심화 세트는 단원 정복에 넣지 않는다. 단원이 심화만이면 모두 끝내야 한다 (docs/specs/spec_advanced_sets.md)
        const withAdv: SetInfo[] = [{ id: 1, category: '리눅스', unitId: 1 }, { id: 2, category: '리눅스', unitId: 1, advanced: true }, { id: 9, category: '도커', unitId: 9, advanced: true }]
        expect(snapshot([rec(1, '2026-10-30')], withAdv, '2026-10-30').badges.has('unit')).toBe(true)
        expect(snapshot([rec(9, '2026-10-30')], [withAdv[2]!], '2026-10-30').badges.has('unit')).toBe(true)
        expect(snapshot([rec(2, '2026-10-30')], withAdv, '2026-10-30').badges.has('unit')).toBe(false)
    })

    // 긴 목표 배지 (docs/specs/spec_motivation_round1.md)
    it('세트 50·100개를 끝내면 쉰 세트·백 세트 배지가 열린다', () => {
        nid = 1
        const many: SetInfo[] = Array.from({ length: 120 }, (_, i) => ({ id: 1000 + i, category: '리눅스', unitId: 1 }))
        const done = (n: number) => many.slice(0, n).map((s) => rec(s.id, '2026-10-30'))
        expect(snapshot(done(49), many, '2026-10-30').badges.has('fifty')).toBe(false)
        expect(snapshot(done(50), many, '2026-10-30').badges.has('fifty')).toBe(true)
        expect(snapshot(done(99), many, '2026-10-30').badges.has('hundred')).toBe(false)
        expect(snapshot(done(100), many, '2026-10-30').badges.has('hundred')).toBe(true)
    })

    it('심화 세트를 하나 끝내면 첫 정상, 한 분야 일반 세트 절반을 끝내면 반환점 배지가 열린다', () => {
        nid = 1
        const list: SetInfo[] = [
            { id: 1, category: '리눅스', unitId: 1 }, { id: 2, category: '리눅스', unitId: 1 },
            { id: 3, category: '리눅스', unitId: 2 }, { id: 4, category: '리눅스', unitId: 2 },
            { id: 5, category: '리눅스', unitId: 2, advanced: true },
        ]
        expect(snapshot([rec(5, '2026-10-30')], list, '2026-10-30').badges.has('summit')).toBe(true)
        expect(snapshot([rec(1, '2026-10-30')], list, '2026-10-30').badges.has('summit')).toBe(false)
        expect(snapshot([rec(1, '2026-10-30')], list, '2026-10-30').badges.has('halfway')).toBe(false)
        expect(snapshot([rec(1, '2026-10-30'), rec(3, '2026-10-30')], list, '2026-10-30').badges.has('halfway')).toBe(true) // 일반 4개 중 2개
        expect(snapshot([rec(1, '2026-10-30'), rec(5, '2026-10-30')], list, '2026-10-30').badges.has('halfway')).toBe(false) // 심화는 세지 않는다
    })
})

describe('getGamification', () => {
    beforeEach(() => { vi.clearAllMocks(); vi.mocked(db.query).mockResolvedValue([[]] as any) })

    it('본인의 완료 기록으로 XP·레벨·배지·연속일을 만든다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([[
                { id: 1, quest_set_id: 1, day: '2026-10-29', quest_count: 10, hint_free_count: 10, solution_free_count: 10 },
                { id: 2, quest_set_id: 2, day: '2026-10-30', quest_count: 10, hint_free_count: 0, solution_free_count: 0 },
            ]] as any)
            .mockResolvedValueOnce([[{ id: 1, category: '리눅스', unit_id: 1 }, { id: 2, category: '리눅스', unit_id: 1 }]] as any)

        const g = await getGamification(7)

        expect(vi.mocked(db.query).mock.calls[1]![1]).toEqual([7])
        expect(g.xp).toBe(10 * 10 + 10 * 5 + 10 * 10 + 20) // 두 세트 처음 끝냄 200 + 퍼펙트 50 + 연속 2일 20
        expect(g.level.level).toBe(2)
        expect(g.streak).toBe(2)
        expect(g.badges.find((b) => b.id === 'first')).toMatchObject({ unlocked: true, title: '첫 걸음' })
        expect(g.badges.find((b) => b.id === 'perfect')!.unlocked).toBe(true)
        expect(g.badges.find((b) => b.id === 'ten')!.unlocked).toBe(false)
        expect(g.badges).toHaveLength(15)
    })

    it('문제를 하나라도 맞힌 날도 연속 학습일에 넣는다 (docs/specs/spec_daily_streak.md)', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([[{ id: 1, quest_set_id: 1, day: '2026-10-27', quest_count: 10, hint_free_count: 0, solution_free_count: 0 }]] as any)
            .mockResolvedValueOnce([[{ id: 1, category: '리눅스', unit_id: 1 }]] as any)
            .mockResolvedValueOnce([[{ day: '2026-10-28' }, { day: '2026-10-29' }, { day: '2026-10-30' }]] as any)

        const g = await getGamification(7)

        const daySql = vi.mocked(db.query).mock.calls[3]![0] as string
        expect(daySql).toContain('quest_attempt')
        expect(daySql).toMatch(/passed = 1/)
        expect(vi.mocked(db.query).mock.calls[3]![1]).toEqual([7])
        expect(g.streak).toBe(4) // 27(세트 완료) + 28·29·30(문제만 맞힘)
        expect(g.badges.find((b) => b.id === 'streak3')!.unlocked).toBe(true)
    })

    it('어제 학습했는지 함께 돌려준다: 어제를 쉬는 날로 넘겨 연속이 이어져도 studiedYesterday 는 false (팝업이 일수 대신 다시 시작 문구를 고른다)', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([[]] as any)
            .mockResolvedValueOnce([[{ id: 1, category: '리눅스', unit_id: 1 }]] as any)
            .mockResolvedValueOnce([[{ day: '2026-10-27' }, { day: '2026-10-28' }]] as any)
        const rested = await getGamification(7)
        expect(rested.streak).toBe(2) // 29 를 쉬는 날로 넘겨 27·28 이 이어진다
        expect(rested.studiedYesterday).toBe(false)

        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)
            .mockResolvedValueOnce([[]] as any)
            .mockResolvedValueOnce([[{ id: 1, category: '리눅스', unit_id: 1 }]] as any)
            .mockResolvedValueOnce([[{ day: '2026-10-28' }, { day: '2026-10-29' }]] as any)
        expect((await getGamification(7)).studiedYesterday).toBe(true)
    })
})
