import { useEffect, useState } from "react"
import { fetchUserUsage, type UserUsage } from "../api/admin"
import { formatDuration } from "../components/useQuestTimer"

// 관리자 "이용 통계" 탭의 사용자별 이용 표 (docs/specs/spec_admin_user_usage.md). 관리자 화면에만 있다.

type SortKey = 'activity' | 'name' | 'completions' | 'seconds' | 'logins'

// "3시간 전"처럼 보여 준다. 정확한 시각은 title 로
function ago(iso: string | null, now: number): string {
    if (!iso) return '아직 없음'
    const min = Math.floor((now - new Date(iso).getTime()) / 60000)
    if (min < 1) return '방금'
    if (min < 60) return `${min}분 전`
    if (min < 60 * 24) return `${Math.floor(min / 60)}시간 전`
    return `${Math.floor(min / (60 * 24))}일 전`
}

const activityKey = (u: UserUsage) => u.lastActivityAt ?? u.lastLoginAt ?? ''
// 정확한 시각은 브라우저 시간대와 상관없이 한국 시간으로 보여 준다
const kst = (iso: string) => new Date(iso).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' })

// 표 머리. k 가 있으면 눌러서 그 기준으로 정렬한다
function Th({ k, sort, onSort, children, right }: { k?: SortKey; sort: SortKey; onSort: (k: SortKey) => void; children: React.ReactNode; right?: boolean }) {
    return (
        <th scope="col" className={`whitespace-nowrap px-3 py-2 font-sans text-label-caps font-semibold text-on-surface-variant ${right ? 'text-right' : 'text-left'}`}>
            {k ? <button onClick={() => onSort(k)} className={`hover:text-on-surface ${sort === k ? 'text-info' : ''}`} aria-pressed={sort === k}>{children}{sort === k ? ' ↓' : ''}</button> : children}
        </th>
    )
}

export function UserUsageTable() {
    const [users, setUsers] = useState<UserUsage[] | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [sort, setSort] = useState<SortKey>('activity')
    const [now, setNow] = useState(0)

    useEffect(() => {
        fetchUserUsage().then((r) => { setUsers(r.users); setNow(Date.now()) }).catch((e: Error) => setError(e.message))
    }, [])

    if (error) return <p className="font-sans text-body-md text-error">{error}</p>
    if (!users) return <p className="font-sans text-body-md text-on-surface-variant">불러오는 중...</p>

    const sorted = [...users].sort((a, b) => {
        if (sort === 'name') return a.name.localeCompare(b.name)
        if (sort === 'completions') return b.completionsTotal - a.completionsTotal || activityKey(b).localeCompare(activityKey(a))
        if (sort === 'seconds') return b.secondsTotal - a.secondsTotal
        if (sort === 'logins') return b.logins7d - a.logins7d
        return 0 // 기본(마지막 학습)은 서버가 정한 순서를 그대로 쓴다: 로그인한 적 있는 사람 먼저, 그 안에서 최근 활동 순
    })
    const never = users.filter((u) => !u.lastLoginAt).length


    return (
        <section className="flex flex-col gap-3">
            <h2 className="font-sans text-body-lg font-bold text-on-surface">사용자별 이용</h2>
            <p className="font-sans text-body-md text-on-surface-variant">일반 계정 {users.length}명 · 로그인 기록 없음 {never}명. 기본 순서는 로그인한 적 있는 사람을 먼저 마지막 활동(학습, 없으면 로그인) 최근 순으로, 로그인 기록이 없는 사람을 그 아래에 둡니다. 다른 열 머리를 누르면 그 기준으로 정렬합니다. 이 표는 관리자 화면에만 있습니다.</p>
            <div className="overflow-x-auto rounded-xl border border-outline-variant">
                <table className="w-full min-w-[760px] border-collapse">
                    <thead className="bg-surface-container">
                        <tr>
                            <Th k="name" sort={sort} onSort={setSort}>이름</Th>
                            <Th k="activity" sort={sort} onSort={setSort}>마지막 학습(기본 순서)</Th>
                            <Th sort={sort} onSort={setSort}>마지막 로그인</Th>
                            <Th k="logins" sort={sort} onSort={setSort} right>최근 7일 로그인</Th>
                            <Th k="completions" sort={sort} onSort={setSort} right>완료 세트 (7일)</Th>
                            <Th k="seconds" sort={sort} onSort={setSort} right>학습 시간</Th>
                            <Th sort={sort} onSort={setSort}>분야별 완료</Th>
                        </tr>
                    </thead>
                    <tbody>
                        {sorted.map((u) => (
                            <tr key={u.userId} className={`border-t border-outline-variant ${!u.lastLoginAt ? 'opacity-60' : ''}`}>
                                <td className="px-3 py-2"><p className="font-sans text-body-md text-on-surface">{u.name}</p><p className="font-sans text-code-sm text-on-surface-variant">{u.email}</p></td>
                                <td className="whitespace-nowrap px-3 py-2 font-sans text-body-md text-on-surface" title={u.lastActivityAt ? kst(u.lastActivityAt) : undefined}>{ago(u.lastActivityAt, now)}</td>
                                <td className="whitespace-nowrap px-3 py-2 font-sans text-body-md text-on-surface-variant" title={u.lastLoginAt ? kst(u.lastLoginAt) : undefined}>{ago(u.lastLoginAt, now)}</td>
                                <td className="px-3 py-2 text-right font-sans text-body-md tabular-nums text-on-surface">{u.logins7d}</td>
                                <td className="px-3 py-2 text-right font-sans text-body-md tabular-nums text-on-surface">{u.completionsTotal} <span className="text-on-surface-variant">({u.completions7d})</span></td>
                                <td className="whitespace-nowrap px-3 py-2 text-right font-sans text-body-md tabular-nums text-on-surface">{u.secondsTotal > 0 ? formatDuration(u.secondsTotal) : '-'}</td>
                                <td className="px-3 py-2 font-sans text-code-sm text-on-surface-variant">{u.categories.length > 0 ? u.categories.map((c) => `${c.category} ${c.count}`).join(' · ') : '-'}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </section>
    )
}
