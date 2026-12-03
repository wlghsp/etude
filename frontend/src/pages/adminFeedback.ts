// 관리자 피드백 탭의 상태·거르기 규칙 (docs/specs/spec_admin_feedback.md). 화면 없이 테스트할 수 있게 따로 둔다
import type { FeedbackStatus } from '../api/admin.ts'
export type FeedbackFilter = FeedbackStatus | 'open' | 'all'

export const STATUSES: { key: FeedbackStatus; label: string }[] = [
    { key: 'new', label: '새 글' },
    { key: 'checked', label: '확인' },
    { key: 'fixing', label: '수정 중' },
    { key: 'done', label: '완료' },
]

// 첫 항목이 기본 거르기다
export const FILTERS: { key: FeedbackFilter; label: string }[] = [
    { key: 'open', label: '처리 전' },
    ...STATUSES,
    { key: 'all', label: '전체' },
]

export function matchesFilter(item: { status: FeedbackStatus }, filter: FeedbackFilter): boolean {
    if (filter === 'all') return true
    if (filter === 'open') return item.status !== 'done'
    return item.status === filter
}

export function countByFilter(items: { status: FeedbackStatus }[]): Record<FeedbackFilter, number> {
    const counts = Object.fromEntries(FILTERS.map(({ key }) => [key, 0])) as Record<FeedbackFilter, number>
    for (const item of items) for (const { key } of FILTERS) if (matchesFilter(item, key)) counts[key]++
    return counts
}

export function withStatus<T extends { id: number; status: FeedbackStatus }>(items: T[], id: number, status: FeedbackStatus): T[] {
    return items.map((f) => (f.id === id ? { ...f, status } : f))
}
