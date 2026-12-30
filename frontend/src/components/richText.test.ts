// 문제 본문 꾸밈 문법 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/components/richText.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { parseRich } from './richText.ts'

test('백틱 하나는 코드, 별표 두 개는 굵게', () => {
    assert.deepEqual(parseRich('`ls` 를 **꼭** 쓰세요'), [
        { kind: 'code', text: 'ls' },
        { kind: 'text', text: ' 를 ' },
        { kind: 'strong', text: '꼭' },
        { kind: 'text', text: ' 쓰세요' },
    ])
})

test('더 긴 백틱으로 감싸면 안의 백틱이 글자로 보인다 (세트 125 문항 18)', () => {
    assert.deepEqual(parseRich('SQL 에서 `order` 같은 이름을 쓸 때 ``` `order` ``` 처럼 백틱(`)으로 감쌉니다.'), [
        { kind: 'text', text: 'SQL 에서 ' },
        { kind: 'code', text: 'order' },
        { kind: 'text', text: ' 같은 이름을 쓸 때 ' },
        { kind: 'code', text: '`order`' },
        { kind: 'text', text: ' 처럼 백틱(`)으로 감쌉니다.' },
    ])
})

test('짝 없는 백틱은 글자 그대로 남는다', () => {
    assert.deepEqual(parseRich('백틱(`)은 무엇'), [{ kind: 'text', text: '백틱(`)은 무엇' }])
})

test('닫는 백틱 수가 다르면 건너뛰고 같은 수를 찾는다', () => {
    assert.deepEqual(parseRich('``a`b``'), [{ kind: 'code', text: 'a`b' }])
})

test('백틱 하나짜리 코드의 앞뒤 공백은 내용이라 그대로 둔다 (git status 의 ` M `)', () => {
    assert.deepEqual(parseRich('mixed 는 ` M `'), [{ kind: 'text', text: 'mixed 는 ' }, { kind: 'code', text: ' M ' }])
})

test('``` 코드 블록 안의 백틱도 블록 내용으로 남는다', () => {
    assert.deepEqual(parseRich("```\ntar: Removing leading `/' from member names\n```"), [
        { kind: 'code', text: "\ntar: Removing leading `/' from member names\n" },
    ])
})

test('``` 뒤에 붙인 언어 이름은 내용이 아니라서 보이지 않는다 (세트 1337)', () => {
    assert.deepEqual(parseRich('코드입니다.\n\n```python\nfor a in names:\n    print(a)\n```'), [
        { kind: 'text', text: '코드입니다.\n\n' },
        { kind: 'code', text: '\nfor a in names:\n    print(a)\n' },
    ])
})

test('언어 이름이 없는 ``` 블록의 첫 줄과 한 줄짜리 코드는 그대로 둔다', () => {
    assert.deepEqual(parseRich('```\npython\nls\n```'), [{ kind: 'code', text: '\npython\nls\n' }])
    assert.deepEqual(parseRich('```python```'), [{ kind: 'code', text: 'python' }])
    assert.deepEqual(parseRich('`a\nb`'), [{ kind: 'code', text: 'a\nb' }])
})
