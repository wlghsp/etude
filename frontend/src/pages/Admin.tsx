import { Fragment, useEffect, useState } from "react"
import { TopNav } from "../components/TopNav"
import { SideNav } from "../components/SideNav"
import {
  fetchAllUsers, fetchAdminQuestSets, setQuestSetPublic, grantAccess, revokeAccess,
  fetchAdminCategories, setCategoryPublic, grantCategoryAccess, revokeCategoryAccess,
  type AdminUser, type AdminQuestSet, type AdminCategory,
} from "../api/admin"
import { AdminStats } from "./AdminStats"
import { AdminFeedback } from "./AdminFeedback"
import { ConfirmModal } from "../components/ConfirmModal"

const CATEGORY_ORDER = ['리눅스', '도커', 'k8s', 'Git', '미들웨어', '데이터베이스', '가상화', '스토리지', '네트워크', 'OpenStack', '시스템 설계', '알고리즘', '로드밸런서', '관측', '메시지 큐', 'Elasticsearch', '배포 파이프라인', 'SQL 튜닝', 'AI', '서비스 간 통신', 'NoSQL·시계열', '코딩 인터뷰']

interface Props {
    onHome: () => void
    onProgress: () => void
    onLeaderboard: () => void
    onHall: () => void
    onReview: () => void
    onDrill: () => void
    onFeed: () => void
    onLogout: () => void
    onChangePassword: () => void
    userName: string
    userEmail: string
    userRole?: string
}


export function Admin({ onHome, onProgress, onLeaderboard, onHall, onReview, onDrill, onFeed, onLogout, onChangePassword, userName, userEmail, userRole }: Props) {
    const [users, setUsers] = useState<AdminUser[]>([])
    const [sets, setSets] = useState<AdminQuestSet[]>([])
    // 브라우저 기본 확인 창 대신 쓰는 확인 모달. 확인하면 action 을 실행한다
    const [pending, setPending] = useState<{ message: string; confirmLabel: string; action: () => Promise<void> } | null>(null)
    const [categorySettings, setCategorySettings] = useState<AdminCategory[]>([])
    const [accessCategory, setAccessCategory] = useState<string | null>(null)
    const [selectedSetId, setSelectedSetId] = useState<number | null>(null)
    const [query, setQuery] = useState('')
    const [onlyPrivate, setOnlyPrivate] = useState(false)
    // 분야는 접어 두고 필요한 것만 펼친다 (세트가 수십 개라 한 줄 목록은 찾기 어렵다)
    const [open, setOpen] = useState<Record<string, boolean>>({})
    const [tab, setTab] = useState<'stats' | 'access' | 'feedback'>('stats')

    const reload = () => {
        fetchAllUsers().then(setUsers)
        fetchAdminQuestSets().then(setSets)
        fetchAdminCategories().then(setCategorySettings)
    }

    useEffect(() => { reload() }, [])

    const handleTogglePublic = async (set: AdminQuestSet) => {
        await setQuestSetPublic(set.id, !set.is_public)
        reload()
    }

    const handleToggleUser = async (setId: number, userId: number, granted: boolean) => {
        if (granted) await revokeAccess(setId, userId)
        else await grantAccess(setId, userId)
        reload()
    }

    // 분야가 비공개면 세트 공개 여부와 상관없이 일반 사용자에게 안 보인다 (관리자·접근 허용자 제외)
    const handleToggleCategory = async (category: string, isPublic: boolean) => {
        const msg = isPublic
            ? `'${category}' 분야를 공개할까요? 세트별 공개 설정에 따라 모든 사용자에게 보입니다.`
            : `'${category}' 분야를 비공개로 바꿀까요? 세트 공개 여부와 상관없이 관리자와 접근 허용자만 볼 수 있습니다.`
        setPending({ message: msg, confirmLabel: isPublic ? '공개하기' : '비공개로 바꾸기', action: async () => { await setCategoryPublic(category, isPublic); reload() } })
    }

    const handleToggleCategoryUser = async (category: string, userId: number, granted: boolean) => {
        if (granted) await revokeCategoryAccess(category, userId)
        else await grantCategoryAccess(category, userId)
        reload()
    }

    const handleBulkPublic = async (category: string, group: AdminQuestSet[], isPublic: boolean) => {
        const targets = group.filter((s) => s.is_public !== isPublic)
        if (targets.length === 0) return
        setPending({
            message: `'${category}' 분야의 세트 ${targets.length}개를 모두 ${isPublic ? '공개' : '비공개'}로 바꿀까요?`,
            confirmLabel: isPublic ? '모두 공개하기' : '모두 비공개로 바꾸기',
            action: async () => { for (const s of targets) await setQuestSetPublic(s.id, isPublic); reload() },
        })
    }

    // 검색어와 "비공개만" 필터를 적용한 뒤 분야별로 묶는다. 분야 순서는 화면 홈과 같게 고정하고, 모르는 분야는 뒤에 붙인다.
    const q = query.trim().toLowerCase()
    const filtered = sets.filter((s) => (!onlyPrivate || !s.is_public) && (!q || `#${s.id} ${s.title}`.toLowerCase().includes(q)))
    const byCategory = new Map<string, AdminQuestSet[]>()
    for (const s of sets) if (!byCategory.has(s.category)) byCategory.set(s.category, [])
    for (const s of filtered) byCategory.get(s.category)!.push(s)
    const categories = [...byCategory.keys()].sort((a, b) => {
        const ia = CATEGORY_ORDER.indexOf(a), ib = CATEGORY_ORDER.indexOf(b)
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib)
    })
    const searching = q !== '' || onlyPrivate

    return (
    <div className="dark min-h-screen bg-surface flex flex-col">
      <TopNav onHome={onHome} />
      <div className="flex flex-1 pt-14">
        <SideNav activePage="admin" userName={userName} userEmail={userEmail} userRole={userRole} onHome={onHome} onProgress={onProgress} onLeaderboard={onLeaderboard} onHall={onHall} onReview={onReview} onDrill={onDrill} onFeed={onFeed} onAdmin={onHome} onLogout={onLogout} onChangePassword={onChangePassword} />

        <main className="flex-1 min-w-0 md:ml-60 flex flex-col items-center px-gutter py-8 bg-surface">
          <div className="w-full max-w-[900px] flex flex-col gap-8">
            <div className="flex gap-2 border-b border-outline-variant" role="tablist">
              {([['stats', '이용 통계'], ['access', '접근 관리'], ['feedback', '피드백']] as const).map(([key, label]) => (
                <button
                  key={key}
                  role="tab"
                  aria-selected={tab === key}
                  onClick={() => setTab(key)}
                  className={`-mb-px border-b-2 px-4 py-2 font-sans text-body-md ${tab === key ? 'border-info text-on-surface font-bold' : 'border-transparent text-on-surface-variant hover:text-on-surface'}`}
                >{label}</button>
              ))}
            </div>

            {tab === 'stats' ? <AdminStats /> : tab === 'feedback' ? <AdminFeedback /> : (<>
            <h1 className="font-sans text-headline-lg text-on-surface">퀘스트 세트 접근 관리</h1>

            <div className="flex flex-wrap items-center gap-3">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="제목이나 번호로 찾기 (예: grep, #51)"
                className="flex-1 min-w-[220px] bg-surface-container border border-outline-variant px-3 py-2 font-sans text-body-md text-on-surface"
              />
              <label className="flex items-center gap-2 font-sans text-body-md text-on-surface-variant">
                <input type="checkbox" checked={onlyPrivate} onChange={(e) => setOnlyPrivate(e.target.checked)} />
                비공개만 보기
              </label>
            </div>

            {categories.map((category) => {
              const group = byCategory.get(category)!
              const all = sets.filter((s) => s.category === category)
              const setting = categorySettings.find((c) => c.category === category)
              const categoryPublic = setting ? setting.is_public : true
              const publicCount = all.filter((s) => s.is_public).length
              const expanded = searching ? group.length > 0 : !!open[category]
              if (searching && group.length === 0) return null
              return (
                <section key={category} className="bg-surface-container border border-outline-variant overflow-hidden">
                  <div className="flex flex-wrap items-center gap-3 px-4 py-4 bg-surface md:px-6">
                    <button
                      onClick={() => setOpen({ ...open, [category]: !open[category] })}
                      className="flex-1 min-w-[12rem] flex flex-wrap items-center gap-x-3 gap-y-1 text-left"
                    >
                      <span className="font-sans text-on-surface-variant">{expanded ? '▾' : '▸'}</span>
                      <span className="font-sans text-headline-sm text-on-surface">{category}</span>
                      <span className="font-sans text-code-sm text-on-surface-variant">
                        세트 {all.length}개 · 공개 {publicCount} · 비공개 {all.length - publicCount}
                        {searching ? ` · 검색 결과 ${group.length}` : ''}
                      </span>
                    </button>
                    <button
                      onClick={() => handleToggleCategory(category, !categoryPublic)}
                      className={`font-sans text-code-sm px-2 py-1 border ${categoryPublic ? 'text-success border-success/30 bg-success/5' : 'text-error border-error/30 bg-error/5'}`}
                    >
                      {categoryPublic ? '분야 공개' : '분야 비공개'}
                    </button>
                    {!categoryPublic && (
                      <button
                        onClick={() => setAccessCategory(accessCategory === category ? null : category)}
                        className="font-sans text-code-sm px-2 py-1 border border-outline-variant text-on-surface-variant hover:text-on-surface"
                      >
                        접근 {setting?.accessUsers.length ?? 0}명
                      </button>
                    )}
                    <button onClick={() => handleBulkPublic(category, all, true)} className="font-sans text-code-sm px-2 py-1 border border-outline-variant text-on-surface-variant hover:text-success">전체 공개</button>
                    <button onClick={() => handleBulkPublic(category, all, false)} className="font-sans text-code-sm px-2 py-1 border border-outline-variant text-on-surface-variant hover:text-error">전체 비공개</button>
                  </div>
                  {accessCategory === category && !categoryPublic && (
                    <div className="px-6 py-4 bg-surface-container-lowest border-t border-outline-variant">
                      <span className="font-sans text-label-caps text-on-surface-variant mb-2 block">분야 접근 유저 (관리자는 항상 볼 수 있음)</span>
                      <div className="flex flex-col gap-1 max-h-64 overflow-y-auto">
                        {users.map((u) => {
                          const granted = !!setting?.accessUsers.some((a) => a.id === u.id)
                          return (
                            <label key={u.id} className="flex items-center gap-2 font-sans text-body-md py-1">
                              <input type="checkbox" checked={granted} onChange={() => handleToggleCategoryUser(category, u.id, granted)} />
                              {u.name} ({u.email})
                            </label>
                          )
                        })}
                      </div>
                    </div>
                  )}
                  {expanded && (
                    <table className="w-full text-left border-collapse">
                      <thead className="bg-surface">
                        <tr>
                          <th className="px-6 py-3 font-sans text-label-caps text-on-surface-variant border-y border-outline-variant">제목</th>
                          <th className="px-6 py-3 font-sans text-label-caps text-on-surface-variant border-y border-outline-variant">공개 여부</th>
                          <th className="px-6 py-3 font-sans text-label-caps text-on-surface-variant border-y border-outline-variant">접근 유저 수</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-outline-variant">
                        {group.map((s) => (
                          <Fragment key={s.id}>
                      <tr
                        onClick={() => setSelectedSetId(selectedSetId === s.id ? null : s.id)}
                        className={`cursor-pointer hover:bg-surface-container-highest/50 ${selectedSetId === s.id ? 'bg-surface-container-highest' : ''}`}
                      >
                        <td className="px-6 py-4 font-sans text-body-md"><span className="text-on-surface-variant mr-2">#{s.id}</span>{s.title}</td>
                        <td className="px-6 py-4">
                          <button
                            onClick={(e) => { e.stopPropagation(); handleTogglePublic(s) }}
                            className={`font-sans text-code-sm px-2 py-1 border ${s.is_public ? 'text-success border-success/30 bg-success/5' : 'text-on-surface-variant border-outline-variant'}`}
                          >
                            {s.is_public ? '공개' : '비공개'}
                          </button>
                        </td>
                        <td className="px-6 py-4 font-sans text-code-sm text-on-surface-variant">
                          {s.is_public ? '-' : s.accessUsers.length}
                        </td>
                      </tr>
                      {selectedSetId === s.id && !s.is_public && (
                        <tr key={`${s.id}-access`} className="bg-surface-container-lowest">
                          <td colSpan={3} className="px-6 py-4">
                            <span className="font-sans text-label-caps text-on-surface-variant mb-2 block">접근 유저</span>
                            <div className="flex flex-col gap-1 max-h-64 overflow-y-auto">
                              {users.map((u) => {
                                const granted = s.accessUsers.some((a) => a.id === u.id)
                                return (
                                  <label key={u.id} className="flex items-center gap-2 font-sans text-body-md py-1">
                                    <input type="checkbox" checked={granted} onChange={() => handleToggleUser(s.id, u.id, granted)} />
                                    {u.name} ({u.email})
                                  </label>
                                )
                              })}
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                        ))}
                      </tbody>
                    </table>
                  )}
                </section>
              )
            })}
            {categories.every((c) => byCategory.get(c)!.length === 0) && (
              <p className="font-sans text-body-md text-on-surface-variant">조건에 맞는 세트가 없습니다.</p>
            )}
            </>)}
          </div>
        </main>
      </div>
      <ConfirmModal
        open={pending !== null}
        title="공개 범위 바꾸기"
        message={pending?.message ?? ''}
        confirmLabel={pending?.confirmLabel ?? '확인'}
        cancelLabel="취소"
        onConfirm={() => { const p = pending; setPending(null); if (p) void p.action() }}
        onCancel={() => setPending(null)}
      />
    </div>
  )
}