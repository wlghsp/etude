// 비밀번호 안내 띠를 다시 띄울지 정하는 규칙 테스트 (2026-12-01):
//   backend/node_modules/.bin/tsx --test frontend/src/components/passwordNudgeRule.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { nudgeHidden, laterValue, KEEP } from './passwordNudgeRule.ts'

const DAY = 24 * 60 * 60 * 1000
const now = Date.UTC(2026, 11, 1, 5, 0, 0)

test('기록이 없으면 안내를 띄운다', () => {
    assert.equal(nudgeHidden(null, now), false)
})

test('"나중에"를 누르면 7일 동안 숨긴다', () => {
    const v = laterValue(now)
    assert.equal(nudgeHidden(v, now + 6 * DAY), true)
    assert.equal(nudgeHidden(v, now + 7 * DAY), false)
})

test('"이대로 쓸게요"를 누르면 계속 숨긴다', () => {
    assert.equal(nudgeHidden(KEEP, now + 365 * DAY), true)
})

test('알 수 없는 값이면 안내를 띄운다', () => {
    assert.equal(nudgeHidden('abc', now), false)
})
