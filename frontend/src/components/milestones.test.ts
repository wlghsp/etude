// 정답 순간의 축하 단계 계산 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/components/milestones.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { gradeMilestones } from './milestones.ts'

const range = (a: number, b: number) => new Set(Array.from({ length: b - a }, (_, i) => a + i))

test('단계의 마지막 남은 문제를 맞히면 그 단계 번호를 돌려준다', () => {
    const before = range(0, 9) // 0~8 완료, 9 만 남음
    assert.equal(gradeMilestones({ index: 9, total: 25, completedBefore: before, attempts: 1, comboBefore: 0 }).stepDone, 1)
})

test('두 번째 단계도 센다 (마지막 단계가 10문제보다 짧아도)', () => {
    const before = new Set([...range(1, 20), 20, 21, 22, 23]) // 0번은 아직 못 풀었다 (세트 전체 완료가 아님)
    assert.equal(gradeMilestones({ index: 24, total: 25, completedBefore: before, attempts: 1, comboBefore: 0 }).stepDone, 3)
})

test('단계에 남은 문제가 있으면 단계 완료가 아니다', () => {
    assert.equal(gradeMilestones({ index: 3, total: 25, completedBefore: range(0, 3), attempts: 1, comboBefore: 0 }).stepDone, null)
})

test('이미 끝낸 단계의 문제를 다시 맞혀도 다시 축하하지 않는다', () => {
    assert.equal(gradeMilestones({ index: 4, total: 25, completedBefore: range(0, 10), attempts: 1, comboBefore: 0 }).stepDone, null)
})

test('세트 전체를 끝내는 정답은 단계 축하를 하지 않는다 (세트 완료 화면이 따로 있다)', () => {
    assert.equal(gradeMilestones({ index: 24, total: 25, completedBefore: range(0, 24), attempts: 1, comboBefore: 0 }).stepDone, null)
})

test('문제가 10개 이하인 세트는 단계가 없다', () => {
    assert.equal(gradeMilestones({ index: 5, total: 10, completedBefore: new Set([0, 1, 2, 3, 4, 6, 7, 8, 9]), attempts: 1, comboBefore: 0 }).stepDone, null)
})

test('한 번에 맞힌 연속 정답이 3·5·10 과 그 뒤 10의 배수에 이르면 콤보를 알린다', () => {
    const at = (comboBefore: number) => gradeMilestones({ index: 0, total: 30, completedBefore: new Set(), attempts: 1, comboBefore }).combo
    assert.equal(at(2), 3)
    assert.equal(at(4), 5)
    assert.equal(at(9), 10)
    assert.equal(at(19), 20)
    assert.equal(at(3), null)
    assert.equal(at(0), null)
})

test('여러 번 시도해서 맞히면 콤보가 끊겨 알리지 않는다', () => {
    assert.equal(gradeMilestones({ index: 0, total: 30, completedBefore: new Set(), attempts: 2, comboBefore: 4 }).combo, null)
})
