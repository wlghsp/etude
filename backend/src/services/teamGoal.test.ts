import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))

import { db } from '../db.js'
import { getTeamGoal, teamTarget } from './teamGoal.js'

// 팀 공동 목표 (docs/specs/spec_motivation_round1.md)
describe('teamTarget', () => {
    it('일반 계정 1명당 주 2세트, 최소 10', () => {
        expect(teamTarget(24)).toBe(48)
        expect(teamTarget(3)).toBe(10)
        expect(teamTarget(0)).toBe(10)
    })
})

describe('getTeamGoal', () => {
    beforeEach(() => vi.mocked(db.query).mockReset())

    it('이번 주 member 완료 합계·목표·참여 인원·내 수를 돌려준다', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ members: 24 }]] as any)
            .mockResolvedValueOnce([[{ user_id: 7, n: 3 }, { user_id: 8, n: 5 }]] as any)
        const g = await getTeamGoal(7)
        expect(g).toEqual({ current: 8, target: 48, contributors: 2, mine: 3 })
        const sql = String(vi.mocked(db.query).mock.calls[1]![0])
        expect(sql).toContain("role = 'member'")
        expect(sql).toContain('YEARWEEK')
    })

    it('내가 보탠 게 없으면 mine 은 0', async () => {
        vi.mocked(db.query)
            .mockResolvedValueOnce([[{ members: 3 }]] as any)
            .mockResolvedValueOnce([[]] as any)
        expect(await getTeamGoal(7)).toEqual({ current: 0, target: 10, contributors: 0, mine: 0 })
    })
})
