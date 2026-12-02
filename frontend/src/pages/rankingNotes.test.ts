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
    assert.equal(monthlyNote(me(), 30, true), null)
})

test('이번 달 기록이 없는 회원 안내는 "나"의 이야기임을 밝힌다', () => {
    assert.match(monthlyNote(me(), 30, false)!, /^나는 이번 달에 아직/)
})

test('자격 전 회원에게 남은 세트 수를 알려 준다', () => {
    assert.match(monthlyNote(me({ completions: 4, xp: 623 }), 30, false)!, /26세트 남았어요/)
})

test('상 순위 회원', () => {
    assert.match(monthlyNote(me({ completions: 31, xp: 900, eligible: true, prizeRank: 2 }), 30, false)!, /2등/)
})
