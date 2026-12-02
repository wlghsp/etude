// 문제 진행 칸의 상태 계산 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/components/questSteps.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { questSteps, stepLabel } from './questSteps.ts'

test('푼 문제는 done, 지금 문제는 current, 나머지는 todo', () => {
    const s = questSteps({ total: 4, index: 1, completed: new Set([0]), left: new Set([0]) })
    assert.deepEqual(s, ['done', 'current', 'todo', 'todo'])
})

test('풀지 않고 떠난 문제는 skipped 로 남는다', () => {
    const s = questSteps({ total: 4, index: 2, completed: new Set([0]), left: new Set([0, 1]) })
    assert.deepEqual(s, ['done', 'skipped', 'current', 'todo'])
})

test('푼 문제로 돌아가 보고 있으면 current 이면서 푼 것도 안다 (currentDone)', () => {
    const s = questSteps({ total: 3, index: 0, completed: new Set([0]), left: new Set([0]) })
    assert.deepEqual(s, ['currentDone', 'todo', 'todo'])
})

test('건너뛴 문제로 돌아오면 skipped 가 아니라 current 다', () => {
    const s = questSteps({ total: 3, index: 1, completed: new Set(), left: new Set([0, 1]) })
    assert.deepEqual(s, ['skipped', 'current', 'todo'])
})

test('건너뛴 뒤에 풀면 done 이다', () => {
    const s = questSteps({ total: 3, index: 2, completed: new Set([1]), left: new Set([1]) })
    assert.deepEqual(s, ['todo', 'done', 'current'])
})

test('칸 이름은 번호와 상태를 함께 읽어 준다', () => {
    assert.equal(stepLabel(0, 'done'), '1번 문제, 풀었어요')
    assert.equal(stepLabel(2, 'current'), '3번 문제, 지금 푸는 중')
    assert.equal(stepLabel(2, 'currentDone'), '3번 문제, 지금 보는 중 (풀었어요)')
    assert.equal(stepLabel(4, 'skipped'), '5번 문제, 건너뛰었어요')
    assert.equal(stepLabel(5, 'todo'), '6번 문제, 아직 안 풀었어요')
})
