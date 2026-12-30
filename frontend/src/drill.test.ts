// 계산 훈련 화면 규칙 테스트 (docs/specs/spec_drill.md):
//   backend/node_modules/.bin/tsx --test frontend/src/drill.test.ts
import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import { afterAnswer, drillCardLabel, isRight, parseAnswer, roundingNote, skillStatus, toTurns } from './drill.ts'
import type { DrillItem, DrillStep } from './api/drill.ts'

const step = (answer: number, exact: number | null = null, ask = '얼마인가요?'): DrillStep => ({ ask, unit: '', answer, exact, calc: '' })
const item = (skill: string): DrillItem => {
    const q = (prompt: string) => ({ kind: 'number' as const, prompt, steps: [step(1)], explanation: '' })
    return { skill, title: skill, tip: '', isNew: false, guided: false, question: q(`${skill} 1`), again: q(`${skill} 2`) }
}

describe('숫자 답', () => {
    it('쉼표와 만·억 단위를 받고, 숫자가 아니면 채점하지 않는다', () => {
        assert.deepEqual(['1,200', ' 43.2 ', '.5', '300만', '1.5억', '0'].map(parseAnswer), [1200, 43.2, 0.5, 3_000_000, 150_000_000, 0])
        assert.deepEqual(['', '약 100', '1.2.3', '-3', '10ms', '만'].map(parseAnswer), [null, null, null, null, null, null])
    })
    it('딱 떨어지는 답은 어림값을 받지 않고, 반올림하는 답은 반올림한 값과 그 전 값만 받는다', () => {
        assert.equal(isRight(step(576), 576), true)
        assert.equal(isRight(step(576), 575), false)
        assert.equal(isRight(step(0.3), 0.1 + 0.2), true)
        assert.equal(isRight(step(579, 578.703704), 578.7), true)
        assert.equal(isRight(step(579, 578.703704), 579), true)
        assert.equal(isRight(step(579, 578.703704), 578), false)
        assert.equal(isRight(step(579, 578.703704), 579.2), false)
        assert.equal(isRight(step(3.3, 3.333333), 3.33), true)
        assert.equal(isRight(step(3.3, 3.333333), 3.34), false)
        assert.equal(isRight(step(6.7, 6.666667), 6.66), true) // 버려서 쓴 것
        assert.equal(isRight(step(7.5, 7.5), 7.509), false)
        assert.equal(isRight(step(160_000_000_000), 160_000_000_100), false)
        assert.equal(isRight(step(160_000_000_000), 160_000_000_000), true)
    })
    it('반올림 안내는 반올림하는 단계에만 있다', () => {
        assert.equal(roundingNote(step(579, 578.7, '얼마인가요? (일의 자리까지 반올림)')), '일의 자리까지 반올림')
        assert.equal(roundingNote(step(5, null, '몇 번인가요? (몫)')), '')
    })
})

describe('한 판', () => {
    it('틀린 유형은 다른 문제로 판 끝에 한 번만 더 나온다', () => {
        const turns = toTurns([item('a'), item('b')])
        assert.equal(afterAnswer(turns, 0, true), turns)
        const more = afterAnswer(turns, 0, false)
        assert.deepEqual(more.map((t) => t.question.prompt), ['a 1', 'b 1', 'a 2'])
        assert.equal(afterAnswer(more, 2, false).length, 3)
    })
    it('분야 목록의 카드는 다시 볼 유형이 있을 때만 그 수를 말한다', () => {
        assert.deepEqual([3, 0, null].map(drillCardLabel), ['오늘 다시 3', '짧은 한 판', '짧은 한 판'])
    })
    it('유형의 상태를 말로 바꾼다', () => {
        assert.deepEqual(skillStatus({ box: null, dueInDays: null }), { label: '처음', tone: 'new' })
        assert.deepEqual(skillStatus({ box: 2, dueInDays: -3 }), { label: '오늘 다시', tone: 'due' })
        assert.deepEqual(skillStatus({ box: 2, dueInDays: 3 }), { label: '3일 뒤', tone: 'later' })
        assert.deepEqual(skillStatus({ box: 5, dueInDays: 30 }), { label: '30일 뒤', tone: 'solid' })
    })
})
