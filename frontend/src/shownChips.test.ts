// 빈칸 문제 보기 칩을 화면에 놓는 순서 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --tsconfig frontend/tsconfig.app.json --test frontend/src/shownChips.test.ts
// (--tsconfig 는 마지막 테스트가 화면 컴포넌트를 그릴 때 JSX 설정을 맞추려고 붙인다)
import test from 'node:test'
import assert from 'node:assert/strict'
import { cardOrder, shownChips } from './cardOrder.ts'

const chips = ['-n', '-c', '-u', '-z']

test('보기는 문제 id 로 섞인 순서로 놓이고, 저장 순서 그대로가 아니다', () => {
    const shown = shownChips(chips, 763)
    assert.notDeepEqual(shown.map((c) => c.text), chips)
})

test('놓인 칩마다 원래 칩 번호를 그대로 가진다 (채점은 원래 번호로 한다)', () => {
    for (const seed of [1, 42, 763, 9999]) {
        for (const c of shownChips(chips, seed)) assert.equal(chips[c.index], c.text)
        assert.deepEqual(shownChips(chips, seed).map((c) => c.index).sort(), [0, 1, 2, 3])
    }
})

test('같은 문제는 열 때마다 같은 순서다', () => {
    assert.deepEqual(shownChips(chips, 42), shownChips(chips, 42))
})

test('여러 문제에 걸쳐 첫 칩(대부분 정답)이 맨 앞에 오는 비율이 절반보다 훨씬 적다', () => {
    const first = Array.from({ length: 400 }, (_, s) => shownChips(chips, s + 1)[0]!.index === 0).filter(Boolean).length
    assert.ok(first < 400 * 0.4, `${first}/400`)
})

test('빈칸 문제 화면의 보기 버튼이 실제로 섞인 순서로 그려진다', async () => {
    const { createElement } = await import('react')
    const { renderToStaticMarkup } = await import('react-dom/server')
    const { FillQuestion } = await import('./components/PickQuestions.tsx')
    const seed = Array.from({ length: 50 }, (_, s) => s + 1).find((s) => shownChips(chips, s)[0]!.index !== 0)!
    const html = renderToStaticMarkup(createElement(FillQuestion, { template: 'rsync {0} a b', chips, seed, value: [null], onChange: () => {}, results: null, locked: false }))
    const area = html.slice(html.indexOf('aria-label="보기 칩"'))
    const buttons = [...area.matchAll(/<button[^>]*>([^<]*)<\/button>/g)].map((m) => m[1])
    assert.deepEqual(buttons, cardOrder(chips.length, seed).map((i) => chips[i]))
    assert.notEqual(buttons[0], chips[0])
})
