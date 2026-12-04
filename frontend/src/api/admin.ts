import { BASE, authHeaders } from './base.js'


export interface AdminUser {
    id: number
    name: string
    email: string
    role: string
}

export interface AdminQuestSet {
    id: number
    title: string
    description: string
    sandbox_type: string
    category: string
    is_public: boolean
    accessUsers: { id: number; name: string; email: string}[]
}

export async function fetchAllUsers(): Promise<AdminUser[]> {
    const res = await fetch(`${BASE}/admin/users`, { headers: authHeaders() })
    return res.json()
}

export async function fetchAdminQuestSets(): Promise<AdminQuestSet[]> {
    const res = await fetch(`${BASE}/admin/quest-sets`, { headers: authHeaders() })
    return res.json()
}

export async function setQuestSetPublic(id: number, isPublic: boolean) {
    await fetch(`${BASE}/admin/quest-sets/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type' : 'application/json', ...authHeaders() },
        body: JSON.stringify({ is_public: isPublic})
    })
}

export async function grantAccess(questSetId: number, userId: number) {
    await fetch(`${BASE}/admin/quest-sets/${questSetId}/access`, {
        method: 'POST',
        headers: { 'Content-Type' : 'application/json', ...authHeaders() },
        body: JSON.stringify({ userId })
    })
}

export async function revokeAccess(questSetId: number, userId: number) {
    await fetch(`${BASE}/admin/quest-sets/${questSetId}/access/${userId}`, {
        method: 'DELETE',
        headers: authHeaders(),
    })
}

export interface AdminCategory {
    category: string
    setCount: number
    is_public: boolean
    accessUsers: { id: number; name: string; email: string }[]
}

// 이용 통계: 인원 수와 합계만 온다 (docs/specs/spec_admin_stats.md)
export interface AdminStats {
    generatedAt: string
    members: number
    firstLogin: number
    passwordChanged: number
    weeklyActive: { login: number; learning: number }
    completions: { total: number; last7d: number; people: number }
    learningSeconds: { total: number; last7d: number }
    byCategory: { category: string; count: number }[]
    feedback: { total: number; last7d: number }
}

export async function fetchAdminStats(): Promise<AdminStats> {
    const res = await fetch(`${BASE}/admin/stats`, { headers: authHeaders() })
    if (!res.ok) throw new Error('통계를 불러오지 못했습니다.')
    return res.json()
}

// 사용자별 이용 현황: 관리자 화면에만 보인다 (docs/specs/spec_admin_user_usage.md)
export interface UserUsage {
    userId: number; name: string; email: string
    lastLoginAt: string | null; logins7d: number
    completionsTotal: number; completions7d: number; secondsTotal: number
    categories: { category: string; count: number }[]
    lastActivityAt: string | null
}

export async function fetchUserUsage(): Promise<{ generatedAt: string; users: UserUsage[] }> {
    const res = await fetch(`${BASE}/admin/stats/users`, { headers: authHeaders() })
    if (!res.ok) throw new Error('사용자별 이용 현황을 불러오지 못했습니다.')
    return res.json()
}

// 의심 신호 (docs/specs/spec_anti_cheat.md 4절). 최근 30일, 신호가 있는 일반 계정만
export interface CheatSignal { userId: number; name: string; email: string; completions: number; fastCompletions: number; pastes: number; pastesWithoutSolution: number }
export async function fetchCheatSignals(): Promise<{ users: CheatSignal[] }> {
    const res = await fetch(`${BASE}/admin/stats/signals`, { headers: authHeaders() })
    if (!res.ok) throw new Error('의심 신호를 불러오지 못했습니다.')
    return res.json()
}

export async function fetchAdminCategories(): Promise<AdminCategory[]> {
    const res = await fetch(`${BASE}/admin/categories`, { headers: authHeaders() })
    return res.json()
}

export async function setCategoryPublic(category: string, isPublic: boolean) {
    await fetch(`${BASE}/admin/categories/${encodeURIComponent(category)}`, {
        method: 'PATCH',
        headers: { 'Content-Type' : 'application/json', ...authHeaders() },
        body: JSON.stringify({ is_public: isPublic })
    })
}

export async function grantCategoryAccess(category: string, userId: number) {
    await fetch(`${BASE}/admin/categories/${encodeURIComponent(category)}/access`, {
        method: 'POST',
        headers: { 'Content-Type' : 'application/json', ...authHeaders() },
        body: JSON.stringify({ userId })
    })
}

export async function revokeCategoryAccess(category: string, userId: number) {
    await fetch(`${BASE}/admin/categories/${encodeURIComponent(category)}/access/${userId}`, {
        method: 'DELETE',
        headers: authHeaders(),
    })
}

// 피드백 확인 화면 (docs/specs/spec_admin_feedback.md, 첨부는 docs/specs/spec_feedback_attachments.md)
export type FeedbackStatus = 'new' | 'checked' | 'fixing' | 'done'

export interface AdminFeedback {
    id: number
    userName: string | null
    page: string | null
    questSetId: number | null
    questId: number | null
    questSetTitle: string | null
    questTitle: string | null
    body: string
    createdAt: string
    status: FeedbackStatus
    statusChangedAt: string | null
    attachments: { id: number; mime: string; sizeBytes: number }[]
}

export async function fetchAdminFeedback(): Promise<AdminFeedback[]> {
    const res = await fetch(`${BASE}/admin/feedback`, { headers: authHeaders() })
    if (!res.ok) throw new Error('피드백을 불러오지 못했습니다.')
    return res.json()
}

export async function setFeedbackStatus(id: number, status: FeedbackStatus) {
    const res = await fetch(`${BASE}/admin/feedback/${id}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify({ status }),
    })
    if (!res.ok) throw new Error('상태를 바꾸지 못했습니다.')
}

// 첨부는 인증 헤더가 필요해 <img src> 로 바로 못 읽는다. 받아서 object URL 로 보여 준다 (부른 쪽이 revoke 한다)
export async function fetchFeedbackImageUrl(attachmentId: number): Promise<string> {
    const res = await fetch(`${BASE}/admin/feedback/attachments/${attachmentId}`, { headers: authHeaders() })
    if (!res.ok) throw new Error('이미지를 불러오지 못했습니다.')
    return URL.createObjectURL(await res.blob())
}
