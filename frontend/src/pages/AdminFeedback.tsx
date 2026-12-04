import { useEffect, useState } from "react"
import { fetchAdminFeedback, fetchFeedbackImageUrl, setFeedbackStatus, type AdminFeedback as Feedback, type FeedbackStatus } from "../api/admin"
import { FILTERS, STATUSES, countByFilter, matchesFilter, withStatus, type FeedbackFilter } from "./adminFeedback"

// 관리자 화면의 "피드백" 탭: 학습자 피드백을 보고 처리 상태를 표시한다 (docs/specs/spec_admin_feedback.md)

const STATUS_STYLE: Record<FeedbackStatus, string> = {
    new: 'border-info text-info',
    checked: 'border-warning text-warning',
    fixing: 'border-accent text-accent',
    done: 'border-success text-success',
}

// 첨부 이미지 한 장. 받아 온 object URL 은 사라질 때 돌려준다
function Thumb({ id, onOpen }: { id: number; onOpen: (url: string) => void }) {
    const [url, setUrl] = useState<string | null>(null)
    const [failed, setFailed] = useState(false)
    useEffect(() => {
        let alive = true
        let made: string | null = null
        fetchFeedbackImageUrl(id)
            .then((u) => { made = u; if (alive) setUrl(u); else URL.revokeObjectURL(u) })
            .catch(() => { if (alive) setFailed(true) })
        return () => { alive = false; if (made) URL.revokeObjectURL(made) }
    }, [id])
    if (failed) return <span className="font-sans text-label-caps text-on-surface-variant">이미지 없음(보관 기간 지남)</span>
    if (!url) return <span className="h-16 w-16 rounded-lg bg-surface-container-high" />
    return (
        <button onClick={() => onOpen(url)} className="rounded-lg border border-outline-variant overflow-hidden" aria-label="이미지 크게 보기">
            <img src={url} alt="첨부 이미지" className="h-16 w-16 object-cover" />
        </button>
    )
}

function where(f: Feedback) {
    if (f.questSetId == null) return f.page ?? '-'
    const set = `#${f.questSetId} ${f.questSetTitle ?? ''}`.trim()
    return f.questTitle ? `${set} · ${f.questTitle}` : set
}

export function AdminFeedback() {
    const [items, setItems] = useState<Feedback[] | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [filter, setFilter] = useState<FeedbackFilter>(FILTERS[0].key)
    const [saving, setSaving] = useState<number | null>(null)
    const [viewing, setViewing] = useState<string | null>(null)

    useEffect(() => {
        fetchAdminFeedback().then(setItems).catch((e: Error) => setError(e.message))
    }, [])

    useEffect(() => {
        if (!viewing) return
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setViewing(null) }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    }, [viewing])

    if (error && !items) return <p className="font-sans text-body-md text-error">{error}</p>
    if (!items) return <p className="font-sans text-body-md text-on-surface-variant">불러오는 중...</p>

    // 바로 바꿔 보이고, 서버가 거절하면 원래 상태로 되돌린다
    const change = async (f: Feedback, status: FeedbackStatus) => {
        if (f.status === status || saving !== null) return
        setSaving(f.id)
        setError(null)
        setItems((cur) => cur && withStatus(cur, f.id, status))
        try {
            await setFeedbackStatus(f.id, status)
        } catch (e) {
            setItems((cur) => cur && withStatus(cur, f.id, f.status))
            setError((e as Error).message)
        } finally {
            setSaving(null)
        }
    }

    const counts = countByFilter(items)
    const shown = items.filter((f) => matchesFilter(f, filter))

    return (
        <div className="flex flex-col gap-5">
            <h1 className="font-sans text-headline-lg text-on-surface">피드백</h1>

            <div className="flex flex-wrap gap-2" role="group" aria-label="상태로 거르기">
                {FILTERS.map(({ key, label }) => (
                    <button
                        key={key}
                        onClick={() => setFilter(key)}
                        aria-pressed={filter === key}
                        className={`rounded-full border px-3 py-1 font-sans text-body-md ${filter === key ? 'border-info bg-info/15 text-on-surface font-bold' : 'border-outline-variant text-on-surface-variant hover:text-on-surface'}`}
                    >{label} <span className="tabular-nums">{counts[key]}</span></button>
                ))}
            </div>

            {error && <p className="font-sans text-body-md text-error">{error}</p>}

            {shown.length === 0 && <p className="font-sans text-body-md text-on-surface-variant">해당하는 피드백이 없습니다.</p>}

            <ul className="flex flex-col gap-3">
                {shown.map((f) => (
                    <li key={f.id} className="rounded-xl border border-outline-variant bg-surface-container p-4 flex flex-col gap-3 min-w-0">
                        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 font-sans text-label-caps text-on-surface-variant">
                            <span className={`rounded-full border px-2 py-0.5 ${STATUS_STYLE[f.status]}`}>{STATUSES.find((s) => s.key === f.status)?.label ?? f.status}</span>
                            <span className="tabular-nums">{new Date(f.createdAt).toLocaleString('ko-KR')}</span>
                            <span>{f.userName ?? '익명·비로그인'}</span>
                            <span className="break-all">{where(f)}</span>
                        </div>
                        <p className="font-sans text-body-md text-on-surface whitespace-pre-wrap break-words">{f.body}</p>
                        {f.attachments.length > 0 && (
                            <div className="flex flex-wrap gap-2">
                                {f.attachments.map((a) => <Thumb key={a.id} id={a.id} onOpen={setViewing} />)}
                            </div>
                        )}
                        <div className="flex flex-wrap gap-2" role="group" aria-label="처리 상태">
                            {STATUSES.map(({ key, label }) => (
                                <button
                                    key={key}
                                    onClick={() => change(f, key)}
                                    disabled={saving !== null}
                                    aria-pressed={f.status === key}
                                    className={`rounded-lg border px-3 py-1.5 font-sans text-body-md disabled:opacity-60 ${f.status === key ? 'border-info bg-info/15 text-on-surface font-bold' : 'border-outline-variant text-on-surface-variant hover:text-on-surface'}`}
                                >{label}</button>
                            ))}
                        </div>
                    </li>
                ))}
            </ul>

            {viewing && (
                <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/80" role="dialog" aria-modal="true" onClick={() => setViewing(null)}>
                    <img src={viewing} alt="첨부 이미지" className="max-h-full max-w-full rounded-lg" />
                </div>
            )}
        </div>
    )
}
