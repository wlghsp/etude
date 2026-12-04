// 관리자 피드백 탭의 거르기 규칙 테스트 (docs/specs/spec_admin_feedback.md 수용 조건 5):
//   backend/node_modules/.bin/tsx --test frontend/src/pages/adminFeedback.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { FILTERS, countByFilter, matchesFilter, withStatus } from './adminFeedback.ts'

const items = [
    { id: 1, status: 'new' as const },
    { id: 2, status: 'checked' as const },
    { id: 3, status: 'fixing' as const },
    { id: 4, status: 'done' as const },
    { id: 5, status: 'new' as const },
]

test('기본 거르기는 처리 전(완료 아닌 것)이고 맨 앞이다', () => {
    assert.equal(FILTERS[0].key, 'open')
    assert.deepEqual(items.filter((f) => matchesFilter(f, 'open')).map((f) => f.id), [1, 2, 3, 5])
})

test('건수는 각 거르기의 목록 길이와 같다', () => {
    const counts = countByFilter(items)
    for (const { key } of FILTERS) assert.equal(counts[key], items.filter((f) => matchesFilter(f, key)).length, key)
    assert.deepEqual(counts, { open: 4, new: 2, checked: 1, fixing: 1, done: 1, all: 5 })
})

test('상태를 바꾸면 그 글만 바뀌고 거르기 결과가 따라 옮겨 간다', () => {
    const next = withStatus(items, 1, 'done')
    assert.equal(next.find((f) => f.id === 1)!.status, 'done')
    assert.equal(items[0].status, 'new') // 원본은 그대로
    assert.deepEqual(countByFilter(next), { open: 3, new: 1, checked: 1, fixing: 1, done: 2, all: 5 })
})
