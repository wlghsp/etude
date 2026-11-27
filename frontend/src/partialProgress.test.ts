// 홈 경로의 세트 안 진행 정도 표시 규칙 테스트 (docs/specs/spec_set_partial_progress.md). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/partialProgress.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { partialProgress } from './partialProgress.ts'

test('끝내지 않은 세트에 진행 기록이 있으면 비율과 "푼 수/전체 진행 중" 글자를 준다', () => {
    assert.deepEqual(partialProgress(false, { passed: 3, total: 10 }), { ratio: 0.3, label: '3/10 진행 중' })
})

test('끝낸 세트는 진행 표시를 하지 않는다 (✓·★ 표시가 우선)', () => {
    assert.equal(partialProgress(true, { passed: 3, total: 10 }), null)
})

test('진행 기록이 없거나 비정상이면 표시하지 않는다', () => {
    assert.equal(partialProgress(false, null), null)
    assert.equal(partialProgress(false, undefined), null)
    assert.equal(partialProgress(false, { passed: 0, total: 10 }), null)
    assert.equal(partialProgress(false, { passed: 3, total: 0 }), null)
})

test('비율은 0~1 사이로 자른다', () => {
    assert.equal(partialProgress(false, { passed: 12, total: 10 })!.ratio, 1)
})
