import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { buildReport, getReport, streakFromDays } from './report.js'
import { publicSet } from './visibility.js'

const members = [{ id: 1, name: '가' }, { id: 2, name: '나' }, { id: 3, name: '다' }, { id: 4, name: '라' }]
const empty = { members, days: [], weekCounts: [], weekXp: [], firstTry: [], perfect: [], review: [], prevWeekCounts: [], timeSlots: [], grit: [], fieldSets: [], cheer: [], daySets: [], daySeconds: [] }
const award = (r: ReturnType<typeof buildReport>, key: string) => r.awards.find((a) => a.key === key)!
const minor = (r: ReturnType<typeof buildReport>, key: string) => r.minorAwards.find((a) => a.key === key)!

describe('streakFromDays', () => {
    it('오늘(없으면 어제)부터 하루도 빠지지 않은 날 수를 센다', () => {
        expect(streakFromDays(new Set(['2026-10-30', '2026-10-29', '2026-10-28']), '2026-10-30')).toBe(3)
        expect(streakFromDays(new Set(['2026-10-29', '2026-10-28']), '2026-10-30')).toBe(2) // 오늘 아직 안 했어도 어제까지 이어졌으면 유지
        expect(streakFromDays(new Set(['2026-10-30', '2026-10-28']), '2026-10-30')).toBe(2) // 하루 빠진 날은 쉬는 날로 넘어가 이어진다 (빠진 날은 세지 않음, spec_motivation_round1)
        expect(streakFromDays(new Set(['2026-10-27']), '2026-10-30')).toBe(0)
        expect(streakFromDays(new Set(['2026-10-01', '2026-09-30', '2026-09-29']), '2026-10-01')).toBe(3) // 달이 바뀌어도 이어진다
    })
})

describe('buildReport', () => {
    it('연속 학습왕: 현재 연속 학습일이 긴 순서이고 0일인 사람은 넣지 않는다', () => {
        const r = buildReport({
            ...empty, today: '2026-10-30',
            days: [
                { userId: 1, day: '2026-10-30' }, { userId: 1, day: '2026-10-29' }, { userId: 1, day: '2026-10-28' },
                { userId: 2, day: '2026-10-30' },
                { userId: 3, day: '2026-10-20' },
            ],
        })

        expect(award(r, 'streak').entries.map((e) => [e.userName, e.value])).toEqual([['가', 3]]) // 1일은 3일 기준 미만
    })

    it('이번 주 열공상: 랭킹의 "이번 주 XP" 와 같은 최근 7일 XP 순서, 상위 3명까지 (세트 수가 많아도 XP 가 적으면 뒤, 2026-12-03)', () => {
        const r = buildReport({ ...empty, today: '2026-10-30',
            weekCounts: [{ userId: 1, n: 9 }, { userId: 2, n: 5 }, { userId: 3, n: 4 }, { userId: 4, n: 1 }],
            weekXp: [{ userId: 1, xp: 120 }, { userId: 2, xp: 300 }, { userId: 3, xp: 200 }, { userId: 4, xp: 30 }] })

        expect(award(r, 'week').entries.map((e) => [e.userName, e.value, e.display])).toEqual([['나', 300, '300 XP'], ['다', 200, '200 XP'], ['가', 120, '120 XP']])
    })

    it('정답률 왕: 시도(문제·세션 기준 첫 시도)가 10개 미만인 사람은 넣지 않고, 높은 비율부터 보인다', () => {
        const r = buildReport({
            ...empty, today: '2026-10-30',
            firstTry: [{ userId: 1, total: 20, passed: 18 }, { userId: 2, total: 9, passed: 9 }, { userId: 3, total: 10, passed: 10 }, { userId: 4, total: 30, passed: 12 }],
        })

        expect(award(r, 'firstTry').entries.map((e) => [e.userName, e.value])).toEqual([['다', 100], ['가', 90], ['라', 40]])
    })

    it('퍼펙트 달인과 복습왕을 센다', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', perfect: [{ userId: 2, n: 3 }, { userId: 1, n: 1 }], review: [{ userId: 3, n: 4 }] })

        expect(award(r, 'perfect').entries.map((e) => [e.userName, e.value])).toEqual([['나', 3], ['가', 1]])
        expect(award(r, 'review').entries.map((e) => [e.userName, e.value])).toEqual([['다', 4]])
    })

    it('기록이 없으면 상은 있고 수상자는 비어 있다', () => {
        const r = buildReport({ ...empty, today: '2026-10-30' })

        expect(r.awards.map((a) => a.key)).toEqual(['streak', 'week', 'time', 'firstTry', 'perfect', 'review'])
        expect(r.awards.every((a) => a.entries.length === 0)).toBe(true)
        expect(r.mvp).toBeNull()
    })

    it('이번 주 MVP 는 최근 7일 XP 가 가장 많은 사람이고, 같으면 연속 학습일, 그다음 이름 순이다', () => {
        const r = buildReport({
            ...empty, today: '2026-10-30',
            weekCounts: [{ userId: 1, n: 3 }, { userId: 2, n: 3 }, { userId: 3, n: 8 }],
            weekXp: [{ userId: 1, xp: 150 }, { userId: 2, xp: 150 }, { userId: 3, xp: 100 }], // 다는 세트가 많아도 XP 가 적다
            days: [{ userId: 2, day: '2026-10-30' }, { userId: 2, day: '2026-10-29' }, { userId: 1, day: '2026-10-30' }],
        })

        expect(r.mvp).toMatchObject({ userName: '나', weekXp: 150, weekCount: 3, streak: 0 }) // 동점은 실제 연속(2일)으로 가리고, 3일 미만이라 표시는 0
    })

    it('이번 주 XP 가 없으면 MVP 도 없다', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', weekCounts: [{ userId: 1, n: 1 }], weekXp: [{ userId: 1, xp: 0 }] })

        expect(r.mvp).toBeNull()
    })
})

describe('buildReport — 최소 기준 (1일·1번 같은 값으로 상을 주지 않는다, 2026-12-02)', () => {
    it('연속 학습왕은 3일 연속부터 오르고, 없으면 기준 안내를 내려 준다', () => {
        const r = buildReport({ ...empty, today: '2026-12-02', days: [
            { userId: 1, day: '2026-11-30' }, { userId: 1, day: '2026-12-01' }, { userId: 1, day: '2026-12-02' },
            { userId: 2, day: '2026-12-01' }, { userId: 2, day: '2026-12-02' },
        ] })

        expect(award(r, 'streak').entries.map((e) => e.userName)).toEqual(['가'])
        const none = buildReport({ ...empty, today: '2026-12-02', days: [{ userId: 2, day: '2026-12-02' }] })
        expect(award(none, 'streak')).toMatchObject({ entries: [], empty: '3일 연속 학습하면 이름이 올라가요 🔥' })
    })

    it('복습왕은 2번 이상부터', () => {
        const r = buildReport({ ...empty, today: '2026-12-02', review: [{ userId: 1, n: 1 }, { userId: 2, n: 2 }] })

        expect(award(r, 'review').entries.map((e) => [e.userName, e.value])).toEqual([['나', 2]])
    })

    it('MVP 의 연속 학습일은 3일 미만이면 0 으로 내려 화면이 표시하지 않는다', () => {
        const r = buildReport({ ...empty, today: '2026-12-02', weekCounts: [{ userId: 1, n: 5 }], weekXp: [{ userId: 1, xp: 200 }], days: [{ userId: 1, day: '2026-12-02' }] })

        expect(r.mvp).toMatchObject({ userName: '가', weekXp: 200, weekCount: 5, streak: 0 })
    })
})

describe('buildReport — 소박한 상', () => {
    it('몰입상: 최근 7일 중 하루에 끝낸 서로 다른 세트 수가 가장 많은 날 기준, 10세트 이상만 (하루 19세트처럼 몰아서 푼 사람도 인정, 2026-12-02)', () => {
        const r = buildReport({ ...empty, today: '2026-12-02', daySets: [
            { userId: 1, day: '2026-12-01', n: 19 }, { userId: 1, day: '2026-12-02', n: 3 },
            { userId: 2, day: '2026-12-02', n: 10 },
            { userId: 3, day: '2026-12-02', n: 9 },               // 9세트는 기준 미만
            { userId: 4, day: '2026-11-25', n: 30 },              // 8일 전은 세지 않는다
        ] })

        expect(names(r, 'burst')).toEqual([['가', 19], ['나', 10]])
        expect(minor(r, 'burst').entries[0]!.display).toBe('19세트')
    })

    it('몰입상은 기준을 넘은 사람이 없으면 칸을 숨긴다', () => {
        const r = buildReport({ ...empty, today: '2026-12-02', daySets: [{ userId: 1, day: '2026-12-02', n: 9 }] })

        expect(r.minorAwards.some((a) => a.key === 'burst')).toBe(false)
    })

    const names = (r: ReturnType<typeof buildReport>, key: string) => minor(r, key).entries.map((e) => [e.userName, e.value])

    it('꾸준상: 최근 7일 중 학습한 날 수 (8일 전은 세지 않는다)', () => {
        const r = buildReport({
            ...empty, today: '2026-10-30',
            days: [
                { userId: 1, day: '2026-10-30' }, { userId: 1, day: '2026-10-26' }, { userId: 1, day: '2026-10-24' }, { userId: 1, day: '2026-10-23' },
                { userId: 2, day: '2026-10-29' },
            ],
        })

        expect(names(r, 'steady')).toEqual([['가', 3]]) // 1일은 꾸준하다고 하기 어려워 빠진다
    })

    it('꾸준상은 최근 7일 중 3일 이상 학습한 사람만 받는다. 아무도 없으면 기준을 알려 주는 빈 안내가 보인다 (공개 직후 1일 동점 9명이 다 뜨던 문제, 2026-12-02)', () => {
        const r = buildReport({
            ...empty, today: '2026-12-02',
            days: [{ userId: 1, day: '2026-12-01' }, { userId: 1, day: '2026-12-02' }, { userId: 2, day: '2026-12-02' }],
        })

        expect(minor(r, 'steady')).toMatchObject({ entries: [], empty: '최근 7일 중 3일 이상 학습하면 이름이 올라가요 🌱' }) // 수상자가 없어도 기준을 알려 준다
    })

    it('새벽형·올빼미·주말 열공: 해당 횟수가 있는 사람만', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', timeSlots: [{ userId: 1, dawn: 2, owl: 0, weekend: 1 }, { userId: 2, dawn: 0, owl: 3, weekend: 0 }] })

        expect(names(r, 'dawn')).toEqual([['가', 2]])
        expect(names(r, 'owl')).toEqual([['나', 3]])
        expect(names(r, 'weekend')).toEqual([['가', 1]])
    })

    it('끈기상(2문제 이상)과 응원상', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', grit: [{ userId: 3, n: 4 }, { userId: 1, n: 1 }], cheer: [{ userId: 2, n: 9 }, { userId: 1, n: 2 }] })

        expect(names(r, 'grit')).toEqual([['다', 4]]) // 1문제는 빠진다
        expect(names(r, 'cheer')).toEqual([['나', 9], ['가', 2]])
    })

    it('분야별 박사: 분야마다 하나씩, 그 분야 세트를 3개 이상 끝낸 사람만 (1~2세트로는 박사라 부르기 어렵다, 2026-12-02)', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', fieldSets: [{ userId: 1, category: '리눅스', n: 5 }, { userId: 2, category: 'k8s', n: 2 }, { userId: 3, category: '리눅스', n: 3 }, { userId: 2, category: '리눅스', n: 2 }] })

        expect(names(r, 'field:리눅스')).toEqual([['가', 5], ['다', 3]])
        expect(r.minorAwards.some((a) => a.key === 'field:k8s')).toBe(false) // 2세트뿐이라 상이 없다
        expect(r.minorAwards.some((a) => a.key === 'field:도커')).toBe(false)
    })

    it('성장상: 이번 7일 − 이전 7일 완료가 늘어난 사람만', () => {
        const r = buildReport({
            ...empty, today: '2026-10-30',
            weekCounts: [{ userId: 1, n: 5 }, { userId: 2, n: 2 }, { userId: 3, n: 1 }],
            prevWeekCounts: [{ userId: 1, n: 1 }, { userId: 2, n: 4 }],
        })

        expect(names(r, 'growth')).toEqual([['가', 4], ['다', 1]])
    })

    it('한 상에 3줄까지만 보이고, 3등과 동점이라 넘친 사람은 수(more)로만 알린다 (카드 높이를 맞춘다, 2026-12-02)', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', grit: [{ userId: 1, n: 5 }, { userId: 2, n: 2 }, { userId: 3, n: 2 }, { userId: 4, n: 2 }] })

        expect(names(r, 'grit')).toEqual([['가', 5], ['나', 2], ['다', 2]])
        expect(minor(r, 'grit').more).toBe(1) // 라도 2문제로 3등과 같다
        expect(minor(r, 'cheer')).toBeUndefined()
    })

    it('넘친 사람이 없으면 more 가 없다', () => {
        const r = buildReport({ ...empty, today: '2026-10-30', grit: [{ userId: 1, n: 2 }, { userId: 2, n: 3 }] })

        expect(minor(r, 'grit').more).toBeUndefined()
    })

    it('시간 투자상: 최근 7일(한국 시간 날짜) 풀이 시간이 긴 순서, 30분 미만은 올리지 않는다. XP 가 적어도 시간이 길면 앞선다 (2026-12-16)', () => {
        const r = buildReport({ ...empty, today: '2026-10-30',
            weekXp: [{ userId: 1, xp: 900 }, { userId: 2, xp: 100 }],
            daySeconds: [
                { userId: 1, day: '2026-10-30', sec: 1500 },                                     // 25분: 기준 미만
                { userId: 2, day: '2026-10-29', sec: 3600 }, { userId: 2, day: '2026-10-24', sec: 664 }, // 24일은 7일 안 (24~30일)
                { userId: 2, day: '2026-10-23', sec: 99999 },                                    // 8일 전은 빼고
                { userId: 3, day: '2026-10-30', sec: 1800 },
            ] })

        expect(award(r, 'time').entries.map((e) => [e.userName, e.value, e.display])).toEqual([['나', 4264, '1시간 11분'], ['다', 1800, '30분']])
    })

    it('누적 학습 시간: 모든 기간 풀이 시간 합, 1시간 이상만 소박한 상에 올린다', () => {
        const r = buildReport({ ...empty, today: '2026-10-30',
            daySeconds: [
                { userId: 1, day: '2026-01-01', sec: 18000 }, { userId: 1, day: '2026-10-30', sec: 248 },
                { userId: 2, day: '2026-10-30', sec: 3599 },
                { userId: 3, day: '2026-05-05', sec: 3600 },
            ] })

        expect(minor(r, 'timeTotal').entries.map((e) => [e.userName, e.display])).toEqual([['가', '5시간 4분'], ['다', '1시간 0분']])
    })

    it('시간 투자상은 수상자가 없으면 기준을 안내한다', () => {
        expect(award(buildReport({ ...empty, today: '2026-10-30' }), 'time').empty).toContain('30분')
    })

    it('값이 있는 상만 내려 준다 (꾸준상만 빈 안내와 함께 남는다)', () => {
        expect(buildReport({ ...empty, today: '2026-10-30' }).minorAwards.map((a) => [a.key, a.entries.length])).toEqual([['steady', 0]])
    })
})

describe('getReport', () => {
    beforeEach(() => { vi.clearAllMocks(); vi.mocked(db.query).mockResolvedValue([[]] as any) }) // 따로 정하지 않은 조회는 빈 결과

    it('연속 학습왕의 학습한 날은 세트를 끝낸 날과 문제를 맞힌 날을 함께 센다 (docs/specs/spec_daily_streak.md)', async () => {
        const rows: any[] = [
            [[{ id: 1, name: '가' }]],
            // DB 가 합쳐 준 학습한 날: 28일은 세트 완료, 29·30일은 문제만 맞힘
            [[{ user_id: 1, d: '2026-10-28' }, { user_id: 1, d: '2026-10-29' }, { user_id: 1, d: '2026-10-30' }]],
            [[{ today: '2026-10-30' }]],
        ]
        for (let k = 0; k < 12; k++) vi.mocked(db.query).mockResolvedValueOnce((rows[k] ?? [[]]) as any)

        const r = await getReport()

        const daysSql = vi.mocked(db.query).mock.calls[1]![0] as string
        expect(daysSql).toContain('FROM set_completion')
        expect(daysSql).toMatch(/FROM quest_attempt a JOIN quest_set s ON s.id = a.quest_set_id/)
        expect(daysSql).toMatch(/a.passed = 1 AND /) // 공개 세트에서 맞힌 문제만 (비공개 활동이 명예의 전당에 드러나지 않게)
        expect(r.awards.find((a) => a.key === 'streak')!.entries[0]).toMatchObject({ userName: '가', value: 3 })
    })

    it('회원 기록만 조회해 보고서를 만든다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ id: 1, name: '가' }]] as any)          // 회원
            .mockResolvedValueOnce([[{ user_id: 1, d: '2026-10-28' }, { user_id: 1, d: '2026-10-29' }, { user_id: 1, d: '2026-10-30' }]] as any) // 학습한 날
            .mockResolvedValueOnce([[{ today: '2026-10-30' }]] as any)          // DB 기준 오늘
            .mockResolvedValueOnce([[{ user_id: 1, n: 2 }]] as any)             // 최근 7일
            .mockResolvedValueOnce([[]] as any)                                 // 첫 시도 정답률
            .mockResolvedValueOnce([[]] as any)                                 // 퍼펙트
            .mockResolvedValueOnce([[]] as any)                                 // 복습
            .mockResolvedValueOnce([[{ user_id: 1, n: 1 }]] as any)             // 이전 7일
            .mockResolvedValueOnce([[{ user_id: 1, dawn: 1, owl: 0, weekend: 0 }]] as any) // 시간대
            .mockResolvedValueOnce([[]] as any)                                 // 끈기
            .mockResolvedValueOnce([[{ user_id: 1, category: '리눅스', n: 3 }]] as any) // 분야별 세트
            .mockResolvedValueOnce([[]] as any)                                 // 응원
            .mockResolvedValueOnce([[{ user_id: 1, d: '2026-10-30', n: 10 }]] as any) // 날마다 서로 다른 세트 수
            .mockResolvedValueOnce([[{ user_id: 1, d: '2026-10-30', sec: '2400' }]] as any) // 날마다 풀이 시간
            .mockResolvedValueOnce([[{ id: 1, user_id: 1, quest_set_id: 1, day: '2026-10-30', quest_count: 4, hint_free_count: 0, solution_free_count: 0 }]] as any) // 이번 주 XP 용 완료 기록

        const r = await getReport()

        expect(vi.mocked(db.query).mock.calls[0]![0]).toContain("role = 'member'")
        expect(award(r, 'streak').entries[0]).toMatchObject({ userName: '가', value: 3 })
        expect(r.mvp).toMatchObject({ userName: '가', weekCount: 2, weekXp: 40 })
        expect(award(r, 'week').entries[0]).toMatchObject({ userName: '가', value: 40, display: '40 XP' })
        // 이번 주 XP 는 랭킹의 주간 XP 와 같은 계산(회원 완료 기록, id 순)
        const xpSql = String(vi.mocked(db.query).mock.calls.at(-1)![0])
        expect(xpSql).toMatch(/role = 'member'/)
        expect(xpSql).toMatch(/ORDER BY c\.id/)
        expect(minor(r, 'dawn').entries[0]).toMatchObject({ userName: '가', value: 1 })
        // 시간대 상은 한국 시각으로 센다 (DB 는 UTC 로 기록한다. 오전 9시 KST = 0시 UTC 가 올빼미로 잡히던 문제, 2026-12-01)
        const slotSql = vi.mocked(db.query).mock.calls.map((c) => String(c[0])).find((q) => q.includes('AS owl'))!
        expect(slotSql).toContain('HOUR((completed_at + INTERVAL 9 HOUR)) >= 22')
        expect(slotSql).toContain('DAYOFWEEK((completed_at + INTERVAL 9 HOUR))')
        expect(minor(r, 'field:리눅스').entries[0]).toMatchObject({ value: 3 })
        expect(minor(r, 'burst').entries[0]).toMatchObject({ userName: '가', value: 10 })
        const burstSql = vi.mocked(db.query).mock.calls.map((c) => String(c[0])).find((q) => q.includes('COUNT(DISTINCT quest_set_id)') && q.includes('GROUP BY user_id, d'))!
        expect(burstSql).toContain('completed_at + INTERVAL 9 HOUR') // 날짜는 한국 시간
        expect(award(r, 'time').entries[0]).toMatchObject({ userName: '가', value: 2400, display: '40분' })
        // 풀이 시간은 화면이 보낸 값이라 문제당 30분으로 자른다 (탭을 열어 둔 채 자리를 비운 시간이 부풀지 않게)
        const timeSql = vi.mocked(db.query).mock.calls.map((c) => String(c[0])).find((q) => q.includes('total_seconds'))!
        expect(timeSql).toContain('LEAST(total_seconds, quest_count * 1800)')
        expect(timeSql).toContain('completed_at + INTERVAL 9 HOUR')
        // 열공상·MVP·성장상의 최근 7일(그 전 7일) 수도 서로 다른 세트 수다 (월간 순위와 같은 단위: MVP 20개 vs 월간 19세트로 어긋났던 문제, 2026-12-02)
        const weekSqls = vi.mocked(db.query).mock.calls.map((c) => String(c[0])).filter((q) => q.includes('INTERVAL 7 DAY'))
        expect(weekSqls).toHaveLength(2)
        for (const q of weekSqls) expect(q).toContain('COUNT(DISTINCT quest_set_id)')
    })

    it('분야별 박사 상은 공개 세트·공개 분야만 센다 (비공개 분야 이름이 상 이름으로 새지 않게)', async () => {
        for (let k = 0; k < 14; k++) vi.mocked(db.query).mockResolvedValueOnce((k === 2 ? [[{ today: '2026-10-30' }]] : [[]]) as any)

        await getReport()

        const fieldSql = (vi.mocked(db.query).mock.calls.map((c) => c[0] as string)).find((q) => q.includes('s.category'))!
        expect(fieldSql).toContain(publicSet('s'))
    })
})
