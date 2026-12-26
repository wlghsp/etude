// 랭킹 화면의 "내 상태" 안내 문구 규칙 테스트 (2026-12-02):
//   backend/node_modules/.bin/tsx --test frontend/src/pages/rankingNotes.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { weeklyNote, monthlyNote } from './rankingNotes.ts'

test('관리자는 순위 대상이 아니라 이번 주 내 안내를 보이지 않는다', () => {
    assert.equal(weeklyNote({ xp: 0, rank: null }, true), null)
})

test('순위에 있는 회원은 이번 주 내 안내가 없다', () => {
    assert.equal(weeklyNote({ xp: 50, rank: 3 }, false), null)
})

test('이번 주 XP 가 없는 회원 안내는 "나"의 이야기임을 밝힌다', () => {
    assert.match(weeklyNote({ xp: 0, rank: null }, false)!, /^나는 이번 주에 아직 XP가 없어요/)
})

test('20위 밖 회원은 내 XP 를 알려 준다', () => {
    assert.match(weeklyNote({ xp: 30, rank: null }, false)!, /30 XP/)
})

const me = (o: Partial<{ xp: number; completions: number; prizeRank: number | null; eligible: boolean }> = {}) =>
    ({ xp: 0, completions: 0, prizeRank: null, eligible: false, ...o })

test('관리자에게는 이번 달 내 안내를 보이지 않는다', () => {
    assert.equal(monthlyNote(me(), null, true), null)
})

test('이번 달 기록이 없는 회원 안내는 "나"의 이야기임을 밝힌다', () => {
    assert.match(monthlyNote(me(), null, false)!, /^나는 이번 달에 아직/)
})

test('자격 전 회원에게는 지금 단계까지 남은 세트 수를 알려 준다', () => {
    const note = monthlyNote(me({ completions: 4, xp: 623 }), { target: 10, tier: 1, tiers: 3 }, false)!
    assert.match(note, /1단계까지 6세트 남았어요/)
    assert.match(note, /623 XP/)
})

test('마지막 단계에서는 선물 자격까지 남은 세트 수를 알려 준다', () => {
    assert.match(monthlyNote(me({ completions: 24, xp: 623 }), { target: 30, tier: 3, tiers: 3 }, false)!, /선물 자격까지 6세트 남았어요/)
})

test('단계를 모르면(불러오기 실패, 방금 단계를 넘김) 남은 수 없이 XP 만 알려 준다', () => {
    for (const stage of [null, { target: 10, tier: 1, tiers: 3 }]) {
        const note = monthlyNote(me({ completions: 10, xp: 623 }), stage, false)!
        assert.match(note, /623 XP/)
        assert.doesNotMatch(note, /남았어요/)
    }
})

test('상 순위 회원', () => {
    assert.match(monthlyNote(me({ completions: 31, xp: 900, eligible: true, prizeRank: 2 }), null, false)!, /2등/)
})
