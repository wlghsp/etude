// 실습 환경을 기다릴 때 보여 줄 예상 시간 문구 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/waitHint.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { waitHint, elapsedLabel } from './waitHint.ts'

test('k8s 실습은 오래 걸린다고 미리 알려 준다', () => {
    assert.match(waitHint('k8s'), /10~30초/)
    assert.match(waitHint('k8s-isolated'), /30초~1분/)
})

test('도커·DB 실습은 조금 걸린다고 알려 준다', () => {
    assert.match(waitHint('docker'), /10~20초/)
    assert.match(waitHint('linux-db'), /10~20초/)
})

test('일반 리눅스는 금방이라고 알려 준다', () => {
    assert.match(waitHint('linux'), /몇 초/)
    assert.match(waitHint('모르는 종류'), /몇 초/)
})

test('기다린 시간은 5초부터 보여 준다', () => {
    assert.equal(elapsedLabel(3), '')
    assert.equal(elapsedLabel(12), '12초째 준비하고 있어요')
})

test('오래 걸리면 안심시키는 말을 덧붙인다', () => {
    assert.match(elapsedLabel(45), /조금 더 걸리고 있어요/)
})
