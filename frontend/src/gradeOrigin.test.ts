// 늦게 도착한 채점 응답을 어디에 반영할지 정하는 규칙 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/gradeOrigin.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { isSameGradeOrigin } from './gradeOrigin.ts'

test('요청을 보낸 세트·세션이 지금과 같으면 반영한다 (다른 문제로 옮겼어도 그 문제 번호는 맞다)', () => {
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: 's1' }, { setId: 7, sessionId: 's1' }), true)
})

test('응답을 기다리는 사이 다른 세트를 열었으면 반영하지 않는다', () => {
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: 's1' }, { setId: 8, sessionId: 's2' }), false)
})

test('같은 세트라도 나갔다가 다시 열어 새 세션이 되었으면 반영하지 않는다', () => {
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: 's1' }, { setId: 7, sessionId: 's9' }), false)
})

test('세트를 닫아 지금 세트가 없으면 반영하지 않는다', () => {
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: 's1' }, { setId: null, sessionId: '' }), false)
})

test('세트를 다시 여는 중이라 지금 세션이 아직 비어 있으면 반영하지 않는다', () => {
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: 's1' }, { setId: 7, sessionId: '' }), false)
    assert.equal(isSameGradeOrigin({ setId: 7, sessionId: '' }, { setId: 7, sessionId: '' }), false)
})
