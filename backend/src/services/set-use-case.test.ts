// 세트의 "이걸 배우면" 한 줄 (docs/specs/spec_set_use_case.md 수용 조건 2)
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../db.js', () => ({ db: { query: vi.fn() } }))
import { db } from '../db.js'
import { getQuestSets } from './quest.js'

describe('GET /quest-sets 의 use_case', () => {
    beforeEach(() => vi.clearAllMocks())

    it('세트 목록 조회가 use_case 열을 읽는다', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[]] as any)
        await getQuestSets(7, 'member')
        expect(String(vi.mocked(db.query).mock.calls[0]![0])).toMatch(/qs\.use_case/)
    })

    it('문구가 있으면 그대로, 없으면 null 로 돌려준다', async () => {
        vi.mocked(db.query).mockResolvedValueOnce([[
            { id: 1, title: 'a', is_review: 0, is_advanced: 0, quest_count: '2', terminal_count: '1', use_case: '접속이 안 될 때 원인을 가려낼 수 있어요.' },
            { id: 2, title: 'b', is_review: 0, is_advanced: 0, quest_count: '2', terminal_count: '1', use_case: null },
        ]] as any)
        const [a, b] = await getQuestSets(7, 'member')
        expect(a!.use_case).toBe('접속이 안 될 때 원인을 가려낼 수 있어요.')
        expect(b!.use_case).toBeNull()
    })
})
