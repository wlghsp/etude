// 소식 카드의 반응 버튼 표시 규칙 테스트 (2026-12-02, docs/specs/spec_activity_feed.md "반응"):
//   backend/node_modules/.bin/tsx --test frontend/src/pages/feedReactions.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { reactionButtons } from './feedReactions.ts'

const zero = { like: 0, clap: 0, strong: 0, fire: 0, laugh: 0, mindblown: 0, party: 0, eyes: 0 }

test('남의 소식: 기본 4개와 + 버튼만 보이고, 아무도 안 단 더 보기 반응은 숨는다', () => {
    assert.deepEqual(reactionButtons(zero, false, false), { kinds: ['like', 'clap', 'strong', 'fire'], plus: true })
})

test('누군가 단 더 보기 반응은 접혀 있어도 보인다', () => {
    assert.deepEqual(reactionButtons({ ...zero, party: 2 }, false, false), { kinds: ['like', 'clap', 'strong', 'fire', 'party'], plus: true })
})

test('+ 를 누르면 8개가 모두 보이고 + 는 사라진다', () => {
    assert.deepEqual(reactionButtons(zero, false, true), { kinds: ['like', 'clap', 'strong', 'fire', 'laugh', 'mindblown', 'party', 'eyes'], plus: false })
})

test('더 보기 반응이 모두 달려 있으면 + 는 필요 없다', () => {
    assert.equal(reactionButtons({ ...zero, laugh: 1, mindblown: 1, party: 1, eyes: 1 }, false, false).plus, false)
})

test('내 소식: 받은 반응만 보이고 + 는 없다', () => {
    assert.deepEqual(reactionButtons({ ...zero, clap: 1, eyes: 3 }, true, false), { kinds: ['clap', 'eyes'], plus: false })
})
