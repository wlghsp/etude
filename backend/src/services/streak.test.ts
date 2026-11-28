import { describe, it, expect } from 'vitest'
import { streakFromDays } from './streak.js'

// 쉬는 날 규칙 (docs/specs/spec_motivation_round1.md)
const days = (...d: string[]) => new Set(d)

describe('streakFromDays 쉬는 날', () => {
    it('하루 빠진 날은 쉬는 날로 넘어가고 세지 않는다', () => {
        expect(streakFromDays(days('2026-11-30', '2026-11-28', '2026-11-27'), '2026-11-30')).toBe(3)
    })
    it('이틀 연달아 빠지면 끊긴다', () => {
        expect(streakFromDays(days('2026-11-30', '2026-11-27'), '2026-11-30')).toBe(1)
    })
    it('오늘 아직 안 했고 어제가 비었으면 그저께부터 이어진다', () => {
        expect(streakFromDays(days('2026-11-28', '2026-11-27'), '2026-11-30')).toBe(2)
    })
    it('쉬는 날 뒤 공부한 날이 7일이 안 되어 또 빠지면 끊긴다 (날짜 순서대로 따진다)', () => {
        // 27일을 쉬는 날로 썼고 28일 하루만 공부한 뒤 29일이 또 비었다 → 30일부터 새로 1
        expect(streakFromDays(days('2026-11-30', '2026-11-28', '2026-11-26'), '2026-11-30')).toBe(1)
    })
    it('연속이 끊긴 뒤에도 7일 안에는 다시 쉴 수 없다', () => {
        // 27일 쉼 → 29일 빠져 끊김 → 1일 또 빠짐: 쉬는 날 뒤 공부한 날이 7일이 안 돼 끊긴다
        expect(streakFromDays(days('2026-11-26', '2026-11-28', '2026-11-30', '2026-12-02'), '2026-12-02')).toBe(1)
    })
    it('어제가 비었는데 쉬는 날을 이미 최근에 썼으면 0', () => {
        expect(streakFromDays(days('2026-11-28', '2026-11-26'), '2026-11-30')).toBe(0)
    })
    it('쉬는 날 뒤 7일 이상 공부했으면 다시 쉴 수 있다', () => {
        const d = days('2026-11-30', '2026-11-28', '2026-11-27', '2026-11-26', '2026-11-25', '2026-11-24', '2026-11-23', '2026-11-22', '2026-11-20')
        expect(streakFromDays(d, '2026-11-30')).toBe(9)
    })
    it('아무것도 없으면 0', () => {
        expect(streakFromDays(days(), '2026-11-30')).toBe(0)
        expect(streakFromDays(days('2026-11-27'), '2026-11-30')).toBe(0)
    })
})
