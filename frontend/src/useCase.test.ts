// 세트의 "이걸 배우면" 한 줄을 어디서 보일지 (docs/specs/spec_set_use_case.md 수용 조건 3·4). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/useCase.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { learnLineAtStart, learnLineAtDone, learnLineMap } from './useCase.ts'

const line = '접속이 안 될 때 원인을 가려낼 수 있어요.'

test('첫 문제에서만 보이고, 닫으면 사라진다', () => {
    assert.equal(learnLineAtStart(line, 0, false), line)
    assert.equal(learnLineAtStart(line, 1, false), null)
    assert.equal(learnLineAtStart(line, 0, true), null)
})

test('모든 문제를 끝낸 완료 화면에서만 보인다', () => {
    assert.equal(learnLineAtDone(line, true), line)
    assert.equal(learnLineAtDone(line, false), null)
})

test('문구가 없거나 빈 세트는 어디에도 보이지 않는다', () => {
    for (const v of [null, undefined, '', '   ']) {
        assert.equal(learnLineAtStart(v, 0, false), null)
        assert.equal(learnLineAtDone(v, true), null)
    }
})

test('세트 목록에서 세트 번호별 문구를 만든다 (목록이 아니면 null)', () => {
    const m = learnLineMap([{ id: 1, use_case: '가' }, { id: 2 }])
    assert.equal(m?.get(1), '가')
    assert.equal(m?.get(2), null)
    assert.equal(learnLineMap(null), null)
})
