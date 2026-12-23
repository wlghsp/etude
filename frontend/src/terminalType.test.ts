// 실행: backend/node_modules/.bin/tsx --tsconfig frontend/tsconfig.app.json --test frontend/src/terminalType.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { typeChunks } from './terminalType.ts'

test('명령을 30글자보다 짧게 나눠 보내고, 이어 붙이면 원래 명령이다', () => {
  const cmd = 'python3 /srv/lab/rag.py "환불은 며칠 안에 되나요? 배송비는 누가 내나요?"'
  const parts = typeChunks(cmd)
  assert.equal(parts[0], '\x15')
  assert.equal(parts.at(-1), '\r')
  assert.ok(parts.every((p) => p.length < 30))
  assert.equal(parts.slice(1, -1).join(''), cmd)
})
