// 크리스마스 눈이 언제 내리는지 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/snow.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { inSnowSeason } from './snow.ts'

test('12월 20일 0시부터 12월 31일 끝까지 내린다', () => {
    assert.equal(inSnowSeason(new Date(2026, 11, 20, 0, 0, 0)), true)
    assert.equal(inSnowSeason(new Date(2026, 11, 25, 12)), true)
    assert.equal(inSnowSeason(new Date(2026, 11, 31, 23, 59, 59)), true)
})

test('기간 앞뒤와 다른 달의 같은 날짜에는 내리지 않는다', () => {
    assert.equal(inSnowSeason(new Date(2026, 11, 19, 23, 59, 59)), false)
    assert.equal(inSnowSeason(new Date(2027, 0, 1, 0, 0, 0)), false)
    assert.equal(inSnowSeason(new Date(2026, 10, 25)), false)
})

test('다음 해에도 같은 기간에 다시 내린다', () => {
    assert.equal(inSnowSeason(new Date(2027, 11, 24)), true)
})
