// 코드 편집기 출력 비교 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/codeDraft.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { sameOutput, normalizeOutput } from './codeDraft.ts'

test('줄 끝 공백·\\r·앞뒤 빈 줄은 무시한다 (채점과 같은 규칙)', () => {
  assert.equal(sameOutput('4 650\n', '4 650'), true)
  assert.equal(sameOutput('\n a\r\nb  \n\n', ' a\nb'), true)
  assert.deepEqual(normalizeOutput('\n\nx \n\n'), ['x'])
})

test('줄 앞 공백·가운데 빈 줄·내용이 다르면 다르다', () => {
  assert.equal(sameOutput(' a', 'a'), false)
  assert.equal(sameOutput('a\n\nb', 'a\nb'), false)
  assert.equal(sameOutput('4 651', '4 650'), false)
  assert.equal(sameOutput('', 'x'), false)
})

test('둘 다 비면 같다', () => {
  assert.equal(sameOutput('\n', ''), true)
})
