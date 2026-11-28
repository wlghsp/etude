// 둘러보기 설명 상자 위치 규칙 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/tourBox.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { tourBox } from './tourBox.ts'

const rect = (left: number, top: number, width: number, height: number) => ({ left, top, right: left + width, bottom: top + height, width, height })

test('넓은 화면에서는 320px 상자를 대상 아래 왼쪽 끝에 맞춘다', () => {
    const b = tourBox(rect(100, 100, 400, 50), 1400, 900)
    assert.deepEqual(b, { top: 166, left: 100, width: 320 })
})

test('좁은 화면에서도 상자가 화면 밖으로 나가지 않는다 (폭을 줄이고 왼쪽 8px 안쪽)', () => {
    const b = tourBox(rect(0, 100, 268, 50), 268, 800)
    assert.equal(b.width, 252)
    assert.equal(b.left, 8)
    assert.ok(b.left + b.width <= 268 - 8)
})

test('대상이 오른쪽 끝에 있으면 상자를 왼쪽으로 당긴다', () => {
    const b = tourBox(rect(1300, 100, 80, 40), 1400, 900)
    assert.equal(b.left, 1400 - 8 - 320)
})

test('아래 공간이 모자라면 대상 위에 두되 화면 위로 넘지 않는다', () => {
    const b = tourBox(rect(10, 60, 200, 700), 1400, 800)
    assert.ok(b.top >= 8)
})
