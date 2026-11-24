// 순서 맞추기 카드 묶음의 보이는 순서 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/cardOrder.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { cardOrder } from './cardOrder.ts'

const identity = (n: number) => Array.from({ length: n }, (_, i) => i)

test('모든 카드 번호가 한 번씩 들어 있다', () => {
    for (let n = 1; n <= 8; n++) {
        for (const seed of [1, 7, 128, 9999]) {
            assert.deepEqual([...cardOrder(n, seed)].sort((a, b) => a - b), identity(n))
        }
    }
})

test('같은 문제는 열 때마다 같은 순서다', () => {
    assert.deepEqual(cardOrder(5, 4321), cardOrder(5, 4321))
})

test('카드가 둘 이상이면 저장된 순서(정답일 수 있는 순서) 그대로 보이지 않는다', () => {
    for (let n = 2; n <= 8; n++) {
        for (let seed = 1; seed <= 300; seed++) {
            assert.notDeepEqual(cardOrder(n, seed), identity(n), `n=${n} seed=${seed}`)
        }
    }
})

test('문제마다 순서가 다르다 (한 가지 배치로 고정되지 않는다)', () => {
    const seen = new Set(Array.from({ length: 50 }, (_, s) => cardOrder(5, s + 1).join(',')))
    assert.ok(seen.size > 10)
})

test('카드가 없거나 하나면 그대로다', () => {
    assert.deepEqual(cardOrder(0, 3), [])
    assert.deepEqual(cardOrder(1, 3), [0])
})
