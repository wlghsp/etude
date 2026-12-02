// 휴대폰 터미널 보조 키가 보내는 문자열 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/terminalKeys.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { withCtrl, arrowKey } from './terminalKeys.ts'

test('Ctrl 을 켜고 글자를 치면 제어 문자로 바뀐다 (대소문자 상관없이)', () => {
    assert.equal(withCtrl('c'), '\x03')
    assert.equal(withCtrl('C'), '\x03')
    assert.equal(withCtrl('d'), '\x04')
    assert.equal(withCtrl('z'), '\x1a')
    assert.equal(withCtrl('a'), '\x01')
})

test('Ctrl 과 기호: [ 는 Esc, \\ 는 SIGQUIT, 스페이스·@ 는 NUL', () => {
    assert.equal(withCtrl('['), '\x1b')
    assert.equal(withCtrl('\\'), '\x1c')
    assert.equal(withCtrl(' '), '\x00')
    assert.equal(withCtrl('@'), '\x00')
})

test('제어 문자가 없는 입력(숫자, 여러 글자, 한글)은 그대로 보낸다', () => {
    assert.equal(withCtrl('1'), '1')
    assert.equal(withCtrl('ls'), 'ls')
    assert.equal(withCtrl('가'), '가')
})

test('방향키는 터미널 모드에 따라 다른 문자열을 보낸다 (vim·less 같은 화면 앱은 O 형식)', () => {
    assert.equal(arrowKey('up', false), '\x1b[A')
    assert.equal(arrowKey('down', false), '\x1b[B')
    assert.equal(arrowKey('right', false), '\x1b[C')
    assert.equal(arrowKey('left', false), '\x1b[D')
    assert.equal(arrowKey('up', true), '\x1bOA')
    assert.equal(arrowKey('left', true), '\x1bOD')
})
