// 레벨업 축하를 언제 띄울지 테스트 (docs/specs/spec_level_up_rewards.md 수용 조건 3). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/levelUp.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { levelUpDecision, levelSeenKey } from './levelUp.ts'

test('기억한 레벨이 없으면 띄우지 않고 지금 레벨을 기억한다', () => {
    assert.deepEqual(levelUpDecision(4, null), { celebrate: false, remember: 4 })
})

test('레벨이 올랐으면 띄우고, 지금 레벨을 기억한다', () => {
    assert.deepEqual(levelUpDecision(4, 3), { celebrate: true, remember: 4 })
    assert.deepEqual(levelUpDecision(6, 3), { celebrate: true, remember: 6 }) // 여러 레벨이 올라도 한 번
})

test('같으면 아무것도 하지 않는다', () => {
    assert.deepEqual(levelUpDecision(4, 4), { celebrate: false, remember: null })
})

test('내려갔으면 띄우지 않고 기억을 낮춘다 (다시 오를 때 축하하도록)', () => {
    assert.deepEqual(levelUpDecision(3, 5), { celebrate: false, remember: 3 })
})

test('기억은 사용자마다 따로 둔다', () => {
    assert.notEqual(levelSeenKey(7), levelSeenKey(8))
})
