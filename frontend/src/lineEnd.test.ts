// 실행: backend/node_modules/.bin/tsx --tsconfig frontend/tsconfig.app.json --test frontend/src/lineEnd.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { isCrlf } from './lineEnd.ts'

test('모든 줄이 CRLF 일 때만 CRLF 파일이다', () => {
  assert.equal(isCrlf('a\r\nb\r\n'), true)
  assert.equal(isCrlf('a\r\n\r\nb'), true)
  assert.equal(isCrlf('a\r\nb\n'), false)
  assert.equal(isCrlf('\na\r\n'), false)
  assert.equal(isCrlf('a\nb'), false)
  assert.equal(isCrlf(''), false)
})
