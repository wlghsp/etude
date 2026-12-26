import { useEffect, useState } from 'react'
import { reactionButtons } from './feedReactions'
import { REACTIONS, fetchFeed, postComment, removeComment, toggleLike, type FeedEvent, type Reaction } from '../api/feed'
import { timeAgo } from '../activity'
import { avatarTone } from '../avatar'
import { LevelChip } from '../components/LevelChip'
import { ConfirmModal } from '../components/ConfirmModal'

const CATEGORY_TEXT: Record<string, string> = { '리눅스': 'text-warning', '도커': 'text-sky', 'k8s': 'text-accent', 'Git': 'text-lime', '미들웨어': 'text-teal', '데이터베이스': 'text-rose', '가상화': 'text-coral', '스토리지': 'text-gold', '네트워크': 'text-success', 'OpenStack': 'text-info', '시스템 설계': 'text-indigo', '알고리즘': 'text-teal', '로드밸런서': 'text-sky', '관측': 'text-lime', '메시지 큐': 'text-gold', 'Elasticsearch': 'text-warning', '배포 파이프라인': 'text-coral', 'SQL 튜닝': 'text-rose', 'AI': 'text-indigo', '서비스 간 통신': 'text-success', 'NoSQL·시계열': 'text-accent', '코딩 인터뷰': 'text-coral' }
const COMMENT_MAX = 300

// 축하마다 다른 색. 키(서버가 내려 준 cheer.key)별로 고르고, 없으면 종류별 색을 쓴다.
// Tailwind 는 클래스를 문자열 그대로 찾아서 만들므로 모두 완성된 문자열로 적는다.
type Tone = { band: string; chip: string }
const tone = (c: string, t: string): Tone => ({ band: c, chip: t })
const GOLD = tone('border-gold/50 from-gold/25', 'border-gold/40 bg-gold/10 text-gold')
const VIOLET = tone('border-accent/50 from-accent/25', 'border-accent/40 bg-accent/10 text-accent')
const ROSE = tone('border-rose/50 from-rose/25', 'border-rose/40 bg-rose/10 text-rose')
const SKY = tone('border-sky/50 from-sky/25', 'border-sky/40 bg-sky/10 text-sky')
const BLUE = tone('border-info/50 from-info/25', 'border-info/40 bg-info/10 text-info')
const GREEN = tone('border-success/50 from-success/25', 'border-success/40 bg-success/10 text-success')
const LIME = tone('border-lime/50 from-lime/25', 'border-lime/40 bg-lime/10 text-lime')
const TEAL = tone('border-teal/50 from-teal/25', 'border-teal/40 bg-teal/10 text-teal')
const AMBER = tone('border-warning/50 from-warning/25', 'border-warning/40 bg-warning/10 text-warning')
const CORAL = tone('border-coral/50 from-coral/25', 'border-coral/40 bg-coral/10 text-coral')
const RED = tone('border-error/50 from-error/25', 'border-error/40 bg-error/10 text-error')
const TONE_BY_KEY: Record<string, Tone> = {
    category: GOLD, unit: VIOLET, challenge: ROSE, challenge1: ROSE, challenge2: AMBER, challenge3: GOLD, level: SKY, streak14: CORAL, streak30: RED,
    'badge:first': LIME, 'badge:five': AMBER, 'badge:ten': BLUE, 'badge:twenty': TEAL,
    'badge:streak3': CORAL, 'badge:streak7': RED, 'badge:perfect': GOLD, 'badge:review': GREEN,
}
const TONE_BY_KIND: Record<FeedEvent['cheers'][number]['kind'], Tone> = { category: GOLD, unit: VIOLET, challenge: ROSE, level: SKY, streak: CORAL, badge: GREEN }
const cheerTone = (c: FeedEvent['cheers'][number]): Tone => TONE_BY_KEY[c.key] ?? TONE_BY_KIND[c.kind]

interface Props {
    userName: string
}

/** 활동 피드: 누가 어떤 세트를 끝냈는지 소식으로 보고, 좋아요와 댓글로 응원한다. */
export function FeedTab({ userName }: Props) {
    const [events, setEvents] = useState<FeedEvent[] | null>(null)
    const [now, setNow] = useState<Date>(() => new Date(0))
    const [error, setError] = useState('')
    const [hasMore, setHasMore] = useState(false)
    const [moreLoading, setMoreLoading] = useState(false)
    const [openComments, setOpenComments] = useState<Set<number>>(new Set())
    const [morePicker, setMorePicker] = useState<number | null>(null) // "+" 로 더 보기 반응을 펼친 소식
    const [drafts, setDrafts] = useState<Record<number, string>>({})
    const [notice, setNotice] = useState<Record<number, string>>({})
    const [deleteTarget, setDeleteTarget] = useState<{ eventId: number; commentId: number } | null>(null)

    useEffect(() => {
        fetchFeed().then((list) => { setEvents(list); setHasMore(list.length >= 20); setNow(new Date()) }).catch((e) => setError(e instanceof Error ? e.message : '소식을 불러오지 못했어요.'))
    }, [])


    const patch = (id: number, fn: (e: FeedEvent) => FeedEvent) => setEvents((list) => list && list.map((e) => (e.id === id ? fn(e) : e)))
    const say = (id: number, text: string) => setNotice((n) => ({ ...n, [id]: text }))

    async function loadMore() {
        if (!events || events.length === 0) return
        setMoreLoading(true)
        try {
            const next = await fetchFeed(events[events.length - 1]!.id)
            setEvents([...events, ...next])
            setHasMore(next.length >= 20)
            setNow(new Date())
        } catch (e) { setError(e instanceof Error ? e.message : '소식을 불러오지 못했어요.') } finally { setMoreLoading(false) }
    }

    async function react(ev: FeedEvent, kind: Reaction) {
        setMorePicker(null) // 하나를 고르면 다시 접는다 (고른 반응은 수가 생겨 계속 보인다)
        // 먼저 화면을 바꾸고, 실패하면 되돌린다 (그 반응만 켜거나 끈다)
        patch(ev.id, (e) => {
            const on = e.myReactions.includes(kind)
            return {
                ...e,
                reactions: { ...e.reactions, [kind]: Math.max(0, e.reactions[kind] + (on ? -1 : 1)) },
                myReactions: on ? e.myReactions.filter((k) => k !== kind) : [...e.myReactions, kind],
            }
        })
        try {
            const r = await toggleLike(ev.id, kind)
            patch(ev.id, (e) => ({ ...e, reactions: r.counts, myReactions: r.mine }))
        } catch (e) {
            patch(ev.id, () => ev)
            say(ev.id, e instanceof Error ? e.message : '반응을 남기지 못했어요.')
        }
    }

    async function send(ev: FeedEvent) {
        const body = (drafts[ev.id] ?? '').trim()
        if (!body) return
        try {
            const c = await postComment(ev.id, body)
            patch(ev.id, (e) => ({ ...e, comments: [...e.comments, c] }))
            setDrafts((d) => ({ ...d, [ev.id]: '' }))
            say(ev.id, '')
        } catch (e) { say(ev.id, e instanceof Error ? e.message : '댓글을 쓰지 못했어요.') }
    }

    async function confirmDelete() {
        if (!deleteTarget) return
        const { eventId, commentId } = deleteTarget
        setDeleteTarget(null)
        try {
            await removeComment(commentId)
            patch(eventId, (e) => ({ ...e, comments: e.comments.filter((c) => c.id !== commentId) }))
        } catch (e) { say(eventId, e instanceof Error ? e.message : '댓글을 지우지 못했어요.') }
    }

    const toggleComments = (id: number) => setOpenComments((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n })

    if (error && !events) return <p className="font-sans text-body-md text-error">{error}</p>
    if (!events) return <div className="space-y-3 animate-pulse" aria-label="불러오는 중"><div className="h-28 rounded-xl bg-surface-container" /><div className="h-28 rounded-xl bg-surface-container" /></div>
    if (events.length === 0) {
        return (
            <div className="rounded-xl border border-dashed border-outline-variant px-6 py-10 text-center">
                <p className="text-[34px] mb-2">🌱</p>
                <p className="font-sans text-body-lg text-on-surface">아직 소식이 없어요. 세트를 끝내고 첫 소식의 주인공이 되어 보세요!</p>
            </div>
        )
    }

    return (
        <div className="space-y-4 max-w-[760px]">
            {error && <p className="font-sans text-body-md text-error">{error}</p>}
            {events.map((ev, idx) => {
                const mine = ev.userName === userName
                const open = openComments.has(ev.id)
                return (
                    <article key={ev.id} className="fx-page rounded-xl border border-outline-variant bg-surface-container-low p-5" style={{ animationDelay: `${Math.min(idx, 6) * 40}ms` }}>
                        <div className="flex items-start gap-3">
                            <span className={`w-10 h-10 shrink-0 rounded-full ${avatarTone(ev.userName)} flex items-center justify-center font-sans text-body-md font-bold text-white`}>{ev.userName.slice(0, 1)}</span>
                            <div className="flex-1 min-w-0">
                                <p className="font-sans text-body-md text-on-surface leading-6">
                                    <strong>{ev.userName}</strong><LevelChip level={ev.userLevel} title={ev.userTitle} className="ml-1 align-text-bottom" />{mine && <span className="ml-1 px-1.5 py-0.5 rounded-full bg-info/20 text-info font-sans text-[11px]">나</span>} 님이{' '}
                                    <span className={`font-semibold ${CATEGORY_TEXT[ev.category] ?? 'text-info'}`}>{ev.category}</span>{' '}
                                    <strong>#{ev.questSetId} {ev.setTitle}</strong> 을(를) 완료했어요
                                </p>
                                <p className="mt-1 font-sans text-code-sm text-on-surface-variant">{timeAgo(ev.completedAt, now)} · 문제 {ev.questCount}개</p>
                                {ev.cheers[0] && (
                                    <div className={`mt-3 flex items-center gap-3 rounded-lg border bg-gradient-to-r to-transparent px-4 py-3 ${cheerTone(ev.cheers[0]).band}`}>
                                        <span className="text-[28px] leading-none">{ev.cheers[0].icon}</span>
                                        <p className="font-sans text-body-md font-semibold text-on-surface">{mine ? '축하해요! ' : '축하해 주세요! '}{ev.cheers[0].text}</p>
                                    </div>
                                )}
                                <div className="mt-2 flex flex-wrap gap-1.5">
                                    {ev.cheers.slice(1).map((c) => <span key={c.text} className={`rounded-full border px-2.5 py-0.5 font-sans text-[12px] ${cheerTone(c).chip}`}>{c.icon} {c.text}</span>)}
                                    {ev.perfect && <span className="rounded-full border border-gold/50 bg-gold/10 px-2.5 py-0.5 font-sans text-[12px] text-gold">💯 퍼펙트</span>}
                                    {ev.isFirst && <span className="rounded-full border border-success/40 bg-success/10 px-2.5 py-0.5 font-sans text-[12px] text-success">🌱 첫 완료</span>}
                                    {ev.isReview && <span className="rounded-full border border-sky/40 bg-sky/10 px-2.5 py-0.5 font-sans text-[12px] text-sky">🔁 복습</span>}
                                </div>
                            </div>
                        </div>

                        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-outline-variant/60 pt-3">
                            <div role="group" aria-label="반응" className="flex flex-wrap items-center gap-1.5">
                                {(() => {
                                    const shown = reactionButtons(ev.reactions, mine, morePicker === ev.id)
                                    return <>
                                        {REACTIONS.filter((r) => shown.kinds.includes(r.kind)).map((r) => {
                                            const picked = ev.myReactions.includes(r.kind)
                                            const count = ev.reactions[r.kind]
                                            return (
                                                <button
                                                    key={r.kind}
                                                    onClick={() => react(ev, r.kind)}
                                                    disabled={mine}
                                                    aria-pressed={picked}
                                                    aria-label={r.label}
                                                    title={mine ? '내 소식에는 반응을 남길 수 없어요' : picked ? `${r.label} 취소` : r.label}
                                                    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1.5 font-sans text-label-caps transition-all ${picked ? 'border-rose/60 bg-rose/15 text-rose' : 'border-outline-variant text-on-surface-variant hover:border-rose/50 hover:text-rose disabled:hover:border-outline-variant disabled:hover:text-on-surface-variant'} disabled:cursor-default`}
                                                >
                                                    <span key={String(picked)} className={picked ? 'fx-pop' : ''}>{r.icon}</span>{count > 0 && <span className="tabular-nums">{count}</span>}
                                                </button>
                                            )
                                        })}
                                        {shown.plus && (
                                            <button
                                                onClick={() => setMorePicker(ev.id)}
                                                title="반응 더 보기"
                                                aria-label="반응 더 보기"
                                                className="inline-flex items-center rounded-full border border-dashed border-outline-variant px-2.5 py-1.5 font-sans text-label-caps text-on-surface-variant hover:border-rose/50 hover:text-rose transition-colors"
                                            >
                                                <span className="material-symbols-outlined text-[16px] leading-none">add_reaction</span>
                                            </button>
                                        )}
                                    </>
                                })()}
                            </div>
                            <button
                                onClick={() => toggleComments(ev.id)}
                                aria-expanded={open}
                                className="inline-flex items-center gap-1.5 rounded-full border border-outline-variant px-3 py-1.5 font-sans text-label-caps text-on-surface-variant hover:border-sky/50 hover:text-sky transition-colors"
                            >
                                💬 {ev.comments.length > 0 ? `댓글 ${ev.comments.length}` : '댓글'}
                            </button>
                        </div>

                        {open && (
                            <div className="mt-3 space-y-2">
                                {ev.comments.map((c) => (
                                    <div key={c.id} className="flex items-start gap-2.5 rounded-lg bg-surface-container px-3 py-2">
                                        <span className="w-7 h-7 shrink-0 rounded-full bg-surface-container-highest flex items-center justify-center font-sans text-code-sm font-bold text-on-surface">{c.userName.slice(0, 1)}</span>
                                        <div className="flex-1 min-w-0">
                                            <p className="font-sans text-code-sm text-on-surface-variant"><strong className="text-on-surface">{c.userName}</strong> · {timeAgo(c.createdAt, now)}</p>
                                            <p className="font-sans text-body-md text-on-surface break-words whitespace-pre-wrap">{c.body}</p>
                                        </div>
                                        {c.canDelete && (
                                            <button onClick={() => setDeleteTarget({ eventId: ev.id, commentId: c.id })} title="댓글 지우기" aria-label="댓글 지우기" className="shrink-0 text-on-surface-variant hover:text-error transition-colors">
                                                <span className="material-symbols-outlined text-[18px]">delete</span>
                                            </button>
                                        )}
                                    </div>
                                ))}
                                <div className="flex items-center gap-2">
                                    <input
                                        value={drafts[ev.id] ?? ''}
                                        onChange={(e) => setDrafts((d) => ({ ...d, [ev.id]: e.target.value }))}
                                        onKeyDown={(e) => { if (e.key === 'Enter' && !e.nativeEvent.isComposing) { e.preventDefault(); void send(ev) } }}
                                        maxLength={COMMENT_MAX}
                                        placeholder="응원의 한마디를 남겨 보세요"
                                        className="flex-1 min-w-0 bg-surface border border-outline-variant px-3 py-2 font-sans text-body-md text-on-surface placeholder:text-on-surface-variant/40 focus:outline-none focus:border-info"
                                    />
                                    <button onClick={() => void send(ev)} disabled={!(drafts[ev.id] ?? '').trim()} className="shrink-0 bg-info px-4 py-2 font-sans text-label-caps text-white hover:brightness-110 disabled:opacity-40 transition-all">보내기</button>
                                </div>
                                {(drafts[ev.id]?.length ?? 0) > COMMENT_MAX - 40 && <p className="font-sans text-[12px] text-on-surface-variant text-right tabular-nums">{drafts[ev.id]!.length}/{COMMENT_MAX}</p>}
                            </div>
                        )}
                        {notice[ev.id] && <p className="mt-2 font-sans text-code-sm text-error" role="alert">{notice[ev.id]}</p>}
                    </article>
                )
            })}
            {hasMore && (
                <button onClick={() => void loadMore()} disabled={moreLoading} className="w-full rounded-xl border border-outline-variant py-3 font-sans text-label-caps text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high transition-colors disabled:opacity-50">
                    {moreLoading ? '불러오는 중...' : '더 보기'}
                </button>
            )}
            <ConfirmModal
                open={deleteTarget !== null}
                title="댓글을 지울까요?"
                message="지운 댓글은 되돌릴 수 없어요."
                confirmLabel="지우기"
                cancelLabel="취소"
                onConfirm={() => void confirmDelete()}
                onCancel={() => setDeleteTarget(null)}
            />
        </div>
    )
}
