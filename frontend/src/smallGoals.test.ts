// 작은 끝 계산 테스트 (docs/specs/spec_small_goals.md):
//   backend/node_modules/.bin/tsx --test frontend/src/smallGoals.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { currentUnit, pathFlags, pathSections, reachedFlags } from './smallGoals.ts'
import type { SetProgress } from './api/user.ts'

const row = (id: number, unitId: number, doneAt: string | null = null, o: Partial<SetProgress> = {}) => ({
    questSetId: id, title: `세트 ${id}`, category: '리눅스', unitId, unitTitle: `단원 ${unitId}`, unitOrder: unitId, isReview: false, isAdvanced: false,
    completions: doneAt ? [{ completedAt: doneAt }] : [], retry: null, inProgress: null, ...o,
}) as unknown as SetProgress

test('9세트 단원에서 3개를 끝냈으면 3/9', () => {
    const rows = Array.from({ length: 9 }, (_, i) => row(i + 1, 1, i < 3 ? `2026-12-0${i + 1}T00:00:00Z` : null))
    assert.deepEqual(currentUnit([...rows, row(20, 2)]), { category: '리눅스', title: '단원 1', done: 3, total: 9 })
})

test('아무것도 안 끝냈으면 첫 단원의 0부터', () => {
    assert.deepEqual(currentUnit([row(1, 1), row(2, 1)]), { category: '리눅스', title: '단원 1', done: 0, total: 2 })
})

test('마지막에 끝낸 세트의 분야를 따르고, 그 분야를 다 끝냈으면 다른 분야로 간다', () => {
    const git = { category: 'Git' }
    assert.equal(currentUnit([row(1, 1), row(2, 5, '2026-12-01T00:00:00Z', git), row(3, 5, null, git)])!.category, 'Git')
    assert.equal(currentUnit([row(1, 1), row(2, 5, '2026-12-01T00:00:00Z', git)])!.category, '리눅스')
})

test('단원을 끝내면 다음 단원으로 넘어간다', () => {
    assert.deepEqual(currentUnit([row(1, 1, '2026-12-01T00:00:00Z'), row(2, 2), row(3, 2)]), { category: '리눅스', title: '단원 2', done: 0, total: 2 })
})

test('심화는 빼고 세고, 심화만 남으면 단원 전체로 센다', () => {
    const adv = { isAdvanced: true }
    assert.deepEqual(currentUnit([row(1, 1, '2026-12-01T00:00:00Z'), row(2, 1), row(3, 1, null, adv)])!.total, 2)
    const left = currentUnit([row(1, 1, '2026-12-01T00:00:00Z'), row(2, 1, '2026-12-02T00:00:00Z'), row(3, 1, null, adv)])!
    assert.deepEqual([left.done, left.total], [2, 3])
})

test('모두 끝냈거나 세트가 없으면 null', () => {
    assert.equal(currentUnit([row(1, 1, '2026-12-01T00:00:00Z')]), null)
    assert.equal(currentUnit([]), null)
})

const items = (n: number) => Array.from({ length: n }, (_, i) => ({ id: i + 1 }))
const sizes = (n: number) => pathSections(items(n), () => false).map((s) => s.items.length)

test('깃발 자리: 5세트마다, 뒤에 3세트보다 적게 남으면 세우지 않는다', () => {
    assert.deepEqual(sizes(0), [])
    assert.deepEqual(sizes(5), [5])
    assert.deepEqual(sizes(7), [7])
    assert.deepEqual(sizes(8), [5, 3])
    assert.deepEqual(sizes(11), [5, 6])
    assert.deepEqual(sizes(24), [5, 5, 5, 5, 4])
})

test('구간의 남은 수와 완료는 심화를 빼고 센다', () => {
    const list = items(8).map((s) => ({ ...s, is_advanced: s.id === 5 }))
    const [first, second] = pathSections(list, (id) => id <= 3)
    assert.deepEqual([first!.left, first!.done, second!.left], [1, false, 3])
    assert.equal(pathSections(list, (id) => id <= 4)[0]!.done, true)
})

test('깃발은 구간에서 보이는 마지막 세트 뒤에 서고, 다음 세트가 있는 구간만 here 다', () => {
    const all = items(24)
    assert.deepEqual(pathFlags(all, all, (id) => id <= 5, 6).map((f) => [f.after, f.done, f.left, f.here]), [[4, true, 0, false], [9, false, 5, true], [14, false, 5, false], [19, false, 5, false]])
})

test('끝낸 세트를 접으면 끝낸 구간의 깃발은 길에서 빠지고 수로 센다', () => {
    const all = items(24)
    const done = (id: number) => id <= 11
    const shown = all.filter((s) => !done(s.id))
    assert.deepEqual(pathFlags(all, shown, done, 12).map((f) => [f.after, f.left, f.here]), [[3, 4, true], [8, 5, false]])
    assert.equal(reachedFlags(all, done), 2)
})

test('뒤 구간이 모두 접혀 상자 바로 앞에 오는 깃발은 세우지 않는다', () => {
    const all = items(8)
    const done = (id: number) => id > 3
    assert.deepEqual(pathFlags(all, all.filter((s) => !done(s.id)), done, 1), [])
})
