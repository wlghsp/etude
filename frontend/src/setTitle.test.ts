// 홈 길에 보이는 짧은 세트 이름 규칙 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/setTitle.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { shortTitle } from './setTitle.ts'

test('콜론 앞의 이름만 보여 준다', () => {
    assert.equal(shortTitle('배열과 xargs: 배열 인덱스·+=·unset, 연관 배열'), '배열과 xargs')
})

test('둘로 나뉜 세트는 (1/2) 를 붙여 구분한다', () => {
    assert.equal(shortTitle('쉘 편의 기능과 작업 제어: echo -e, jobs, fg (2/2)'), '쉘 편의 기능과 작업 제어 (2/2)')
})

test('콜론이 없으면 제목 그대로다', () => {
    assert.equal(shortTitle('리눅스 기초 1 — 파일 탐색과 생성'), '리눅스 기초 1 — 파일 탐색과 생성')
    assert.equal(shortTitle('Git 훅, archive, bundle (1/2)'), 'Git 훅, archive, bundle (1/2)')
})

test('명령 안의 콜론(공백 없이 붙은 것)은 나누지 않는다', () => {
    assert.equal(shortTitle('host:port 읽기 연습'), 'host:port 읽기 연습')
})
