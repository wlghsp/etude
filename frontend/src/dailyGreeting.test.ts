// 하루 한 번 축하·인사 규칙 테스트 (docs/specs/spec_daily_streak.md). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/dailyGreeting.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { homeGreetingToast, firstPassToast } from './dailyGreeting.ts'

const today = '2026-11-27'

test('홈 인사: 같은 날 이미 보였으면 다시 보이지 않는다', () => {
    assert.equal(homeGreetingToast({ today, lastShown: today, everShown: true, completed: 3, streak: 2, studiedYesterday: true }), null)
})

test('홈 인사: 처음 온 사람(완료 없음, 본 적 없음)은 환영 문구', () => {
    assert.equal(homeGreetingToast({ today, lastShown: null, everShown: false, completed: 0, streak: 0, studiedYesterday: false }), '환영해요! 첫 문제부터 가볍게 시작해 봐요')
})

test('홈 인사: 연속 학습 중이면 일수를, 아니면 다시 온 인사를 보인다', () => {
    assert.equal(homeGreetingToast({ today, lastShown: '2026-11-26', everShown: true, completed: 3, streak: 4, studiedYesterday: true }), '다시 왔네요! 🔥 4일 연속 문제를 풀었어요')
    assert.equal(homeGreetingToast({ today, lastShown: '2026-11-20', everShown: true, completed: 3, streak: 0, studiedYesterday: false }), '다시 왔네요! 오늘도 한 문제 해 볼까요?')
})

test('홈 인사: 완료가 없어도 인사를 본 적 있으면 환영 대신 다시 온 인사', () => {
    assert.equal(homeGreetingToast({ today, lastShown: '2026-11-26', everShown: true, completed: 0, streak: 1, studiedYesterday: true }), '다시 왔네요! 🔥 1일 연속 문제를 풀었어요')
})

test('오늘 첫 정답 축하: 오늘 아직 안 보였으면 연속 일수로 축하하고, 이미 보였으면 null', () => {
    assert.equal(firstPassToast({ today, lastShown: '2026-11-26', streak: 5, studiedYesterday: true }), '🔥 오늘도 학습! 5일 연속')
    assert.equal(firstPassToast({ today, lastShown: today, streak: 5, studiedYesterday: true }), null)
    assert.equal(firstPassToast({ today, lastShown: null, streak: 2, studiedYesterday: true }), '🔥 오늘도 학습! 2일 연속')
    assert.equal(firstPassToast({ today, lastShown: null, streak: 1, studiedYesterday: false }), '🔥 오늘 학습 시작!')
})

test('오늘 첫 정답 축하: 서버 연속 일수가 0 이면 바꾸지 않고 일수를 빼고 축하한다', () => {
    assert.equal(firstPassToast({ today, lastShown: null, streak: 0, studiedYesterday: false }), '🔥 오늘도 학습!')
})

test('어제 학습하지 않았으면 쉬는 날로 연속이 이어져도 일수를 보이지 않고 다시 시작 문구를 보인다', () => {
    assert.equal(homeGreetingToast({ today, lastShown: '2026-11-25', everShown: true, completed: 3, streak: 2, studiedYesterday: false }), '다시 왔네요! 오늘 다시 학습을 시작해요 🔥')
    assert.equal(firstPassToast({ today, lastShown: '2026-11-25', streak: 3, studiedYesterday: false }), '🔥 오늘 다시 학습을 시작했어요!')
})
