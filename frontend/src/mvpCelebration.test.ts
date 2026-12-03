// 주간 MVP 축하를 언제 보여 줄지 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/mvpCelebration.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { weekKey, shouldCelebrateMvp } from './mvpCelebration.ts'

const mvp = { userId: 7, userName: '홍길동', weekXp: 200, weekCount: 5, streak: 3 }

test('주 열쇠는 월요일에 바뀐다 (같은 주의 월~일은 같은 값)', () => {
    assert.equal(weekKey(new Date(2026, 10, 23)), weekKey(new Date(2026, 10, 29))) // 월~일
    assert.notEqual(weekKey(new Date(2026, 10, 29)), weekKey(new Date(2026, 10, 30))) // 일 → 다음 월
})

test('내가 MVP 이고 이번 주에 아직 안 봤으면 보여 준다', () => {
    assert.equal(shouldCelebrateMvp(mvp, 7, null, new Date(2026, 10, 24)), true)
})

test('이번 주에 이미 봤으면 다시 보여 주지 않는다 (로그인마다 뜨면 피곤하다)', () => {
    const now = new Date(2026, 10, 24)
    assert.equal(shouldCelebrateMvp(mvp, 7, weekKey(now), now), false)
})

test('다음 주에 또 MVP 면 다시 한 번 보여 준다', () => {
    assert.equal(shouldCelebrateMvp(mvp, 7, weekKey(new Date(2026, 10, 24)), new Date(2026, 11, 1)), true)
})

test('내가 MVP 가 아니거나 MVP 가 없으면 보여 주지 않는다', () => {
    assert.equal(shouldCelebrateMvp(mvp, 8, null, new Date(2026, 10, 24)), false)
    assert.equal(shouldCelebrateMvp(null, 7, null, new Date(2026, 10, 24)), false)
})
