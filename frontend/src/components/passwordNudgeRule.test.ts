// 비밀번호 안내 띠를 다시 띄울지 정하는 규칙 테스트 (2026-12-01):
//   backend/node_modules/.bin/tsx --test frontend/src/components/passwordNudgeRule.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { nudgeHidden, laterValue, KEEP, showNudge, needsKeepSync } from './passwordNudgeRule.ts'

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

// 서버 저장 (docs/specs/spec_password_nudge_keep.md 수용 조건 6)
const base = { changed: false, kept: false, guest: false, stored: null as string | null, now }

test('안 바꿨고 서버·브라우저 기록이 없으면 띄운다', () => {
    assert.equal(showNudge(base), true)
})

test('서버가 kept 이면 브라우저 기록이 없어도 띄우지 않는다', () => {
    assert.equal(showNudge({ ...base, kept: true }), false)
})

test('비밀번호를 바꿨으면 띄우지 않는다', () => {
    assert.equal(showNudge({ ...base, changed: true }), false)
})

test('"나중에" 기한 안이면 띄우지 않는다', () => {
    assert.equal(showNudge({ ...base, stored: laterValue(now) }), false)
})

test('브라우저에 keep 이 있고 서버가 kept 가 아니면 옮긴다', () => {
    assert.equal(needsKeepSync(KEEP, false), true)
    assert.equal(needsKeepSync(KEEP, true), false)
    assert.equal(needsKeepSync(null, false), false)
    assert.equal(needsKeepSync(laterValue(now), false), false)
})

// 손님 계정은 비밀번호를 바꿀 수 없으므로 안내를 띄우지 않는다 (docs/specs/spec_guest_account.md)
test('손님 계정이면 띄우지 않는다', () => {
    assert.equal(showNudge({ ...base, guest: true }), false)
})
