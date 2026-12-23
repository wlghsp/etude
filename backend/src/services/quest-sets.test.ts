import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { getQuestSets } from './quest.js'

describe('getQuestSets', () => {
    beforeEach(() => vi.clearAllMocks())

    it('세트마다 문제 수(quest_count)를 숫자로 돌려준다 (화면의 "첫 완료 시 +N XP" 계산용)', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[{ id: 1, title: 'a', is_review: 0, is_advanced: 1, quest_count: '12', terminal_count: '4', choice_count: '5', code_count: '3', category_weight: '1.30' }]] as any)

        const [s] = await getQuestSets(7, 'member')

        expect(s).toMatchObject({ id: 1, is_review: false, is_advanced: true, quest_count: 12, terminal_count: 4, code_count: 3, first_xp: Math.round((4 * 30 + 3 * 10 + 5 * 6) * 1.3 * 1.3) }) // 실습 30, 빈칸·순서 10, 객관식 6 × 분야 × 심화 (XP 3판)
        expect(String(vi.mocked(db.query).mock.calls[0]![0])).toContain('quest_count')
    })
})
