// 함수 문제의 편집기 글 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/codeDraft.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { currentDraft, withOldDraft } from './codeDraft.ts'

test('옛 방식의 글은 처음 코드 아래에 주석으로 남긴다', () => {
  const s = withOldDraft('def solution(a):\n    return 0\n', 'import sys\n\nprint(1)\n')
  assert.ok(s.startsWith('def solution(a):\n    return 0\n'))
  assert.ok(s.endsWith('# import sys\n#\n# print(1)\n'))
})

test('옛 글이 없으면 처음 코드 그대로', () => {
  assert.equal(withOldDraft('x\n', null), 'x\n')
  assert.equal(withOldDraft('x\n', '  \n'), 'x\n')
})

test('solution 함수로 쓰던 글은 새 처음 코드 아래에 주석으로 남긴다', () => {
  const starter = 'class Solution:\n    def dedup(self, a: list[int]) -> int:\n        return 0\n'
  const s = currentDraft(starter, 'def solution(a):\n    return 1\n')
  assert.ok(s.startsWith(starter))
  assert.ok(s.endsWith('# def solution(a):\n#     return 1\n'))
  const mine = 'def solution(x):\n    return x\n\nclass Solution:\n    pass\n'
  assert.equal(currentDraft(starter, mine), mine)
  assert.equal(currentDraft(starter, ''), '')
})
