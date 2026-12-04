// 로그인 유지 규칙 (docs/specs/spec_session_expiry.md):
//   backend/node_modules/.bin/tsx --test frontend/src/api/sessionRule.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { tokenExpired, shouldRefresh, refreshOutcome, IDLE_MS, REFRESH_EVERY_MS } from './sessionRule.ts'

const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url')
const tok = (exp: number) => `${b64({ alg: 'HS256' })}.${b64({ exp })}.sig`

test('exp 가 지난 토큰은 만료', () => {
  const now = 1_000_000_000_000
  assert.equal(tokenExpired(tok(now / 1000 - 1), now), true)
  assert.equal(tokenExpired(tok(now / 1000 + 60), now), false)
})

test('토큰이 없거나 읽을 수 없으면 만료', () => {
  assert.equal(tokenExpired('', 0), true)
  assert.equal(tokenExpired('garbage', 0), true)
})

test('최근에 쓰고 있고 연장한 지 10분이 넘었을 때만 연장', () => {
  const now = 10 * IDLE_MS
  assert.equal(shouldRefresh({ now, lastActivity: now - 1000, lastRefresh: now - REFRESH_EVERY_MS - 1 }), true)
  assert.equal(shouldRefresh({ now, lastActivity: now - 1000, lastRefresh: now - 1000 }), false)
  assert.equal(shouldRefresh({ now, lastActivity: now - IDLE_MS - 1, lastRefresh: now - REFRESH_EVERY_MS - 1 }), false)
})

test('연장 응답은 요청 때 토큰이 그대로일 때만 반영한다', () => {
  assert.equal(refreshOutcome({ sent: 'a', current: 'a', cancelled: false, result: 'b' }), 'set')
  assert.equal(refreshOutcome({ sent: 'a', current: 'a', cancelled: false, result: null }), 'expire')
  // 요청 중 로그아웃(토큰 지움) 또는 다른 계정으로 재로그인
  assert.equal(refreshOutcome({ sent: 'a', current: '', cancelled: false, result: 'b' }), 'ignore')
  assert.equal(refreshOutcome({ sent: 'a', current: 'c', cancelled: false, result: null }), 'ignore')
  // 화면이 정리됨(로그아웃으로 훅 해제)
  assert.equal(refreshOutcome({ sent: 'a', current: 'a', cancelled: true, result: 'b' }), 'ignore')
})
