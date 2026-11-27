// 다음 추천 세트와 단원 완료 판정 규칙 테스트 (docs/specs/spec_advanced_sets.md). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/nextSet.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { pickNext, unitComplete } from './nextSet.ts'

const list = [
    { id: 1, is_advanced: false },
    { id: 2, is_advanced: true },
    { id: 3, is_advanced: false },
    { id: 4, is_advanced: true },
]
const doneOf = (...ids: number[]) => (id: number) => ids.includes(id)

test('방금 끝낸 세트 다음에서 심화가 아닌 미완료 세트를 고른다 (심화는 건너뛴다)', () => {
    assert.equal(pickNext(list, doneOf(1), 1)?.id, 3)
})

test('뒤쪽에 일반 세트가 없으면 앞쪽의 일반 미완료 세트를 고른다', () => {
    assert.equal(pickNext(list, doneOf(3), 3)?.id, 1)
})

test('일반 세트를 모두 끝냈으면 심화 세트를 고른다 (방금 끝낸 세트 다음부터)', () => {
    assert.equal(pickNext(list, doneOf(1, 3), 3)?.id, 4)
    assert.equal(pickNext(list, doneOf(1, 3), 1)?.id, 2)
})

test('모두 끝냈으면 고를 세트가 없다', () => {
    assert.equal(pickNext(list, doneOf(1, 2, 3, 4), 4), undefined)
})

test('끝낸 기록이 없으면 처음부터 일반 세트를 고른다', () => {
    assert.equal(pickNext(list, doneOf(), null)?.id, 1)
})

test('단원 완료는 심화가 아닌 세트만 본다', () => {
    assert.equal(unitComplete(list, doneOf(1, 3)), true)
    assert.equal(unitComplete(list, doneOf(1, 2, 4)), false)
})

test('심화만 있는 단원은 모두 끝내야 완료다', () => {
    const adv = [{ id: 7, is_advanced: true }, { id: 8, is_advanced: true }]
    assert.equal(unitComplete(adv, doneOf(7)), false)
    assert.equal(unitComplete(adv, doneOf(7, 8)), true)
})

test('세트가 없는 단원은 완료가 아니다', () => {
    assert.equal(unitComplete([], doneOf()), false)
})
