// 함수 문제 글 나누기 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/taskBlocks.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { splitLimits, taskBlocks } from './taskBlocks.ts'

test('문단·소제목·목록·코드 블록을 차례로 나눈다', () => {
  assert.deepEqual(taskBlocks('첫 줄\n둘째 줄\n\n**제약 조건**\n\n- 가\n- 나\n\n```\n 0  1\n\n 2\n```\n\n끝'), [
    { kind: 'text', text: '첫 줄\n둘째 줄' },
    { kind: 'heading', text: '제약 조건' },
    { kind: 'list', items: ['가', '나'] },
    { kind: 'code', text: ' 0  1\n\n 2' },
    { kind: 'text', text: '끝' },
  ])
})

test('문단 바로 뒤의 목록, 문장 속 굵은 글씨, 닫히지 않은 코드 블록', () => {
  assert.deepEqual(taskBlocks('설명\n- 가\n**굵게** 이어지는 말'), [
    { kind: 'text', text: '설명' }, { kind: 'list', items: ['가'] }, { kind: 'text', text: '**굵게** 이어지는 말' },
  ])
  assert.deepEqual(taskBlocks('```\nabc'), [{ kind: 'code', text: 'abc' }])
  assert.deepEqual(taskBlocks(''), [])
})

test('맨 끝의 제약 조건을 떼어 예시 뒤에 보일 수 있게 한다', () => {
  assert.deepEqual(splitLimits('할 일\n\n- 규칙\n\n**제약 조건**\n\n- 가\n- 나'), { task: '할 일\n\n- 규칙', limits: '**제약 조건**\n\n- 가\n- 나' })
  assert.deepEqual(splitLimits('할 일'), { task: '할 일', limits: '' })
})
