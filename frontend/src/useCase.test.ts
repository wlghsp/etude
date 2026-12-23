// 세트의 "이걸 배우면" 한 줄을 어디서 보일지 (docs/specs/spec_set_use_case.md 수용 조건 3·4). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/useCase.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { learnLineAtPick, learnLineAtDone, learnLineMap } from './useCase.ts'

const line = '접속이 안 될 때 원인을 가려낼 수 있어요.'

test('세트를 고르는 곳: 문구가 있으면 문구, 없으면 설명의 첫 문장', () => {
    assert.equal(learnLineAtPick(line, '설명입니다. 둘째.'), line)
    assert.equal(learnLineAtPick(null, '설명입니다. 둘째.'), '설명입니다.')
    assert.equal(learnLineAtPick(' ', '설명'), '설명')
})

test('모든 문제를 끝낸 완료 화면에서만 보인다', () => {
    assert.equal(learnLineAtDone(line, true), line)
    assert.equal(learnLineAtDone(line, false), null)
})

test('문구가 없거나 빈 세트는 완료 화면에 보이지 않는다', () => {
    for (const v of [null, undefined, '', '   ']) {
        assert.equal(learnLineAtDone(v, true), null)
    }
})

test('세트 목록에서 세트 번호별 문구를 만든다 (목록이 아니면 null)', () => {
    const m = learnLineMap([{ id: 1, use_case: '가' }, { id: 2 }])
    assert.equal(m?.get(1), '가')
    assert.equal(m?.get(2), null)
    assert.equal(learnLineMap(null), null)
})
