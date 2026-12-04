// 팀원 랭킹 막대 길이 규칙 테스트 (2026-12-04):
//   backend/node_modules/.bin/tsx --test frontend/src/pages/rankBar.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { barWidths } from './rankBar.ts'

test('막대는 가장 큰 값을 100으로 둔 상대 길이다', () => {
    assert.deepEqual(barWidths([200, 100, 50]), [100, 50, 25])
})

test('첫 줄이 가장 크지 않아도 막대는 100을 넘지 않는다 (배포 전에 연 화면과 새 서버 순서가 섞일 때)', () => {
    assert.deepEqual(barWidths([28, 30]), [(28 / 30) * 100, 100])
})

test('모두 0 이거나 비어 있으면 막대가 없다', () => {
    assert.deepEqual(barWidths([0, 0]), [0, 0])
    assert.deepEqual(barWidths([]), [])
})
