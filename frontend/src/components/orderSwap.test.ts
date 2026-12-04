// 순서 맞추기에서 놓은 카드끼리 자리를 바꾸는 규칙 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/components/orderSwap.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { swapSlots } from './orderSwap.ts'

test('두 자리의 카드만 서로 바뀌고 나머지는 그대로다', () => {
    assert.deepEqual(swapSlots([3, 2, 0, 1], 0, 3), [1, 2, 0, 3])
})

test('맞닿은 두 자리도 교환된다', () => {
    assert.deepEqual(swapSlots([3, 2, 0, 1], 1, 2), [3, 0, 2, 1])
})

test('같은 자리나 범위를 벗어난 자리는 바꾸지 않는다 (null)', () => {
    assert.equal(swapSlots([3, 2, 0, 1], 2, 2), null)
    assert.equal(swapSlots([3, 2, 0, 1], -1, 2), null)
    assert.equal(swapSlots([3, 2], 0, 2), null) // 아직 빈 자리로는 옮기지 않는다
})

test('원래 배열은 건드리지 않는다', () => {
    const v = [0, 1, 2]
    swapSlots(v, 0, 2)
    assert.deepEqual(v, [0, 1, 2])
})
