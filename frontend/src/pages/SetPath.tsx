import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { QuestSet } from '../types'
import { setKind, firstXpLabel, setSizeLabel } from '../setKind'
import { Logo } from '../components/Logo'
import { MAX_WIDTH, OFFSETS, pathLayout } from './pathLayout'
import { partialProgress, type InProgress } from '../partialProgress'
import { unitComplete } from '../nextSet'
import { pathFlags } from '../smallGoals'
import { shortTitle } from '../setTitle'
import { learnLineAtPick } from '../useCase'

// 한 단원의 세트를 구불구불한 길 위의 노드로 보여 준다 (듀오링고식 + 마스코트 + 보물상자).
// 끝낸 노드는 초록색으로 채워지고 길도 초록으로 이어지며, 다음 노드에는 마스코트가 서서 기다린다.
// 단원을 모두 끝내면 길 끝의 보물상자가 열린다. 세트는 잠기지 않는다 (아무 순서로나 해도 된다).

const ROW = 118 // 노드 한 줄의 높이(px)

interface Props {
    items: QuestSet[]
    unitItems?: QuestSet[] // 단원의 모든 세트 (접어서 숨긴 세트 포함). 단원 상자 판정은 이 목록으로 한다
    hiddenDone?: number // 접어서 그리지 않은 끝낸 세트 수 (단원 상자의 진행도에만 반영)
    completedCount: Record<number, number>
    inProgress?: Record<number, InProgress> // 끝내지 않은 세션에서 푼 문제 수 (docs/specs/spec_set_partial_progress.md)
    perfectIds: Set<number> // 힌트·풀이 없이 끝낸 적이 있는 세트
    nextId: number | null // 이어서 할 세트 (마스코트가 서 있는 노드)
    firstTime: boolean // 아직 한 세트도 안 끝냈으면 "여기서 시작!", 진행 중이면 "다음은 여기!"
    tone: { nodeRing: string; ring?: string } // 분야 색 (ring 은 글자색 클래스, 진행 고리에 쓴다)
    onSelect: (id: number, sandboxType: string) => void
}

// 설명 카드(폭 300)가 길 영역 안에 들어오게 하는 왼쪽 위치
const cardLeftOf = (x: number, width: number) => Math.max(width >= MAX_WIDTH ? 8 : 0, Math.min(x - 150, width - 300, 150))

const fallbackIcon = (s: QuestSet) => (s.is_review ? '🏆' : setKind(s).icon)

// 아직 안 한 세트 동그라미는 회색 대신 파스텔 사탕색을 돌아가며 쓴다 (2026-12-01, 삭막해 보이지 않게). 클래스는 정적 문자열이어야 Tailwind 가 만든다
const CANDY = [
    'border-sky/60 bg-gradient-to-br from-sky/35 to-sky/10',
    'border-rose/60 bg-gradient-to-br from-rose/35 to-rose/10',
    'border-gold/60 bg-gradient-to-br from-gold/35 to-gold/10',
    'border-teal/60 bg-gradient-to-br from-teal/35 to-teal/10',
    'border-accent/60 bg-gradient-to-br from-accent/35 to-accent/10',
    'border-coral/60 bg-gradient-to-br from-coral/35 to-coral/10',
]

export function SetPath({ items, unitItems, hiddenDone = 0, completedCount, inProgress = {}, perfectIds, nextId, firstTime, tone, onSelect }: Props) {
    const [openId, setOpenId] = useState<number | 'chest' | null>(null)
    // 컨테이너 폭에 맞춰 길 배치를 정한다 (휴대폰에서는 좁은 배치)
    const boxRef = useRef<HTMLDivElement>(null)
    const [avail, setAvail] = useState(MAX_WIDTH)
    useLayoutEffect(() => {
        const el = boxRef.current
        if (!el) return
        const measure = () => setAvail(el.clientWidth)
        measure()
        const ro = new ResizeObserver(measure)
        ro.observe(el)
        return () => ro.disconnect()
    }, [])
    const L = pathLayout(avail)

    // 열린 설명 카드는 다른 곳을 누르거나 Esc 를 누르면 닫는다 (카드와 노드 안을 누를 때는 그대로)
    useEffect(() => {
        if (openId === null) return
        const onDown = (e: PointerEvent) => { if (!(e.target as Element).closest('[data-setpath-card],[data-setpath-node]')) setOpenId(null) }
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpenId(null) }
        document.addEventListener('pointerdown', onDown)
        window.addEventListener('keydown', onKey)
        return () => { document.removeEventListener('pointerdown', onDown); window.removeEventListener('keydown', onKey) }
    }, [openId])

    // 길의 점들: 세트마다 하나, 맨 끝에 보물상자 하나
    const n = items.length
    const pts = Array.from({ length: n + 1 }, (_, i) => ({ x: L.baseX + OFFSETS[i % OFFSETS.length]! * L.swing, y: i * ROW + ROW / 2 }))
    // 단원 상자는 심화가 아닌 세트만 센다. 심화만 있는 단원은 모두 끝내야 열린다 (docs/specs/spec_advanced_sets.md)
    const isDone = (id: number) => (completedCount[id] ?? 0) > 0
    // 접힌 세트까지 포함한 단원 전체로 판정한다 (접힘 상태에 따라 상자가 바뀌지 않게)
    const all = unitItems ?? items
    const hidden = unitItems ? 0 : hiddenDone
    const core = all.some((s) => !s.is_advanced) ? all.filter((s) => !s.is_advanced) : all
    const allDone = all.length + hidden > 0 && (all.length === 0 || unitComplete(all, isDone))
    const lastDone = items.reduce((m, s, i) => ((completedCount[s.id] ?? 0) > 0 ? i : m), -1)
    const curve = (upTo: number) => {
        let d = `M ${pts[0]!.x} ${pts[0]!.y}`
        for (let i = 1; i <= upTo; i++) {
            const a = pts[i - 1]!, b = pts[i]!
            d += ` C ${a.x} ${a.y + ROW * 0.55}, ${b.x} ${b.y - ROW * 0.55}, ${b.x} ${b.y}`
        }
        return d
    }
    const nextIndex = items.findIndex((s) => s.id === nextId)
    const height = (n + 1) * ROW
    // 긴 단원은 5세트마다 깃발을 세운다. 구간은 접힌 세트까지 포함한 단원 전체로 나누고, 깃발은 그 구간에서 보이는 마지막 세트 뒤에 둔다 (docs/specs/spec_small_goals.md)
    const flags = pathFlags(all, items, isDone, nextId).map((f) => {
        const a = pts[f.after]!, b = pts[f.after + 1]!
        return { ...f, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }
    })

    return (
        <div ref={boxRef} className="relative" style={{ width: '100%', maxWidth: MAX_WIDTH, height }}>
            <svg className="pointer-events-none absolute left-0 top-0" width={L.width} height={height} aria-hidden="true">
                <path d={curve(n)} fill="none" stroke="currentColor" strokeWidth="6" strokeLinecap="round" strokeDasharray="1 14" className="text-outline-variant" />
                {lastDone >= 0 && <path d={curve(Math.min(lastDone + 1, n))} fill="none" stroke="#22c55e" strokeWidth="8" strokeLinecap="round" opacity="0.9" />}
            </svg>

            {items.map((s, i) => {
                const count = completedCount[s.id] ?? 0
                const done = count > 0
                const perfect = perfectIds.has(s.id)
                const partial = partialProgress(done, inProgress[s.id])
                const isNext = i === nextIndex
                const open = openId === s.id
                const { x, y } = pts[i]!
                const size = isNext ? L.nodeNext : L.nodeNormal
                const cardLeft = cardLeftOf(x, L.width)
                return (
                    <div key={s.id}>
                        {isNext && !L.compact && (
                            <div className="pointer-events-none absolute z-10 flex items-center gap-1" style={{ left: x - size / 2 - 96, top: y - 26 }}>
                                <span className="fx-pop relative rounded-xl bg-white px-2.5 py-1 font-sans text-label-caps font-bold text-[#3b1fa8] shadow">
                                    {count > 0 ? '또 해 볼까?' : firstTime ? '여기서 시작!' : '다음은 여기!'}
                                    <span className="absolute -right-1 top-1/2 -translate-y-1/2 rotate-45 h-2 w-2 bg-white" />
                                </span>
                                <span className="fx-bob"><Logo size={40} className="drop-shadow-[0_0_14px_rgba(129,140,248,0.6)]" /></span>
                            </div>
                        )}
                        <button
                            data-setpath-node=""
                            onClick={() => setOpenId(open ? null : s.id)}
                            aria-expanded={open}
                            aria-label={`${s.title}${s.is_advanced ? ', 심화' : ''}, ${done ? `${count}번 끝냈어요` : partial ? partial.label : '아직 안 했어요'}${perfect ? ', 퍼펙트' : ''}${isNext ? ', 다음 추천' : ''}`}
                            className={`fx-wiggle absolute z-10 flex items-center justify-center rounded-full border-b-[7px] transition-transform active:translate-y-[3px] active:border-b-[3px] ${isNext ? 'border-[#3b1fa8] bg-gradient-to-br from-info to-accent shadow-[0_0_30px_rgba(129,140,248,0.6)] ring-4 ring-white/70' : done ? 'border-[#15803d] bg-gradient-to-br from-success to-[#4ade80]' : CANDY[i % CANDY.length]}`}
                            style={{ left: x - size / 2, top: y - size / 2, width: size, height: size }}
                        >
                            <span className={`leading-none ${isNext ? 'text-[38px]' : 'text-[30px]'} ${done || isNext ? '' : 'opacity-90'}`}>{s.icon ?? fallbackIcon(s)}</span>
                            {done && <span className={`absolute -right-1 -top-1 flex h-6 min-w-6 items-center justify-center rounded-full px-1 font-sans text-[12px] font-extrabold shadow ${perfect ? 'bg-gold text-black' : 'bg-white text-[#15803d]'}`}>{perfect ? '★' : '✓'}{count > 1 ? <span className="ml-0.5 tabular-nums">{count}</span> : null}</span>}
                        </button>
                        {partial && (
                            // 푼 비율만큼 동그라미 둘레를 채운다 (끝낸 세트에는 그리지 않는다)
                            <svg aria-hidden="true" viewBox="0 0 100 100" className={`pointer-events-none absolute z-20 -rotate-90 ${tone.ring ?? 'text-info'}`} style={{ left: x - size / 2 - 6, top: y - size / 2 - 6, width: size + 12, height: size + 12 }}>
                                <circle cx="50" cy="50" r="46" fill="none" stroke="currentColor" strokeOpacity="0.2" strokeWidth="5" />
                                <circle cx="50" cy="50" r="46" fill="none" stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeDasharray={2 * Math.PI * 46} strokeDashoffset={2 * Math.PI * 46 * (1 - partial.ratio)} />
                            </svg>
                        )}
                        <button
                            data-setpath-node=""
                            tabIndex={-1}
                            aria-hidden="true"
                            onClick={() => setOpenId(open ? null : s.id)}
                            className="absolute z-0 text-left"
                            style={{ left: x + size / 2 + 14, top: y - 18, width: L.width - 10 - (x + size / 2 + 14) }}
                        >
                            <span className={`block ${L.compact ? 'line-clamp-2 text-code-sm leading-4' : 'truncate text-body-md'} font-sans font-semibold ${done ? 'text-on-surface' : 'text-on-surface-variant'}`}>{shortTitle(s.title)}</span>
                            {partial
                                // 좁은 화면에서도 "N/M 진행 중" 이 잘리지 않게 아이콘·복습 표시 없이 진행 문구만 둔다
                                ? <span className="block whitespace-nowrap font-sans text-code-sm font-semibold text-on-surface">{s.is_advanced ? '⛰️ 심화 · ' : ''}{partial.label}</span>
                                : <span className="block truncate font-sans text-code-sm text-on-surface-variant/80">{setKind(s).icon} {s.is_advanced ? '⛰️ 심화 · ' : ''}{s.is_review ? '복습 · ' : ''}{done ? (perfect ? '퍼펙트 ★' : '끝냈어요') : isNext ? '다음 추천' : '도전해 봐요'}</span>}
                        </button>

                        {open && (
                            <div
                                data-setpath-card=""
                                className="fx-pop absolute z-30 w-[300px] max-w-[calc(100vw-4rem)] rounded-2xl border border-outline-variant bg-surface-container-low p-4 shadow-xl"
                                style={{ left: cardLeft, top: y + size / 2 + 8 }}
                            >
                                <p className="font-sans text-body-md font-semibold text-on-surface"><span className="mr-1.5 font-normal text-on-surface-variant">#{s.id}</span>{s.icon} {s.title}</p>
                                <p className="mt-1 line-clamp-4 font-sans text-code-sm leading-5 text-on-surface-variant">{learnLineAtPick(s.use_case, s.description)}</p>
                                <p className="mt-2 font-sans text-label-caps text-on-surface-variant">{setKind(s).icon} {setKind(s).label} · {setKind(s).hint}{s.is_advanced ? ' · ⛰️ 심화: 어려운 실습이에요. 막히면 힌트와 풀이를 보며 해도 돼요' : ''}{setSizeLabel(s) ? ` · ⏱ ${setSizeLabel(s)}` : ''}{!done && firstXpLabel(s) ? ` · 첫 완료 ${firstXpLabel(s)}` : ''}</p>
                                <div className="mt-3 flex items-center gap-3">
                                    <button
                                        onClick={() => onSelect(s.id, s.sandbox_type)}
                                        className="rounded-xl bg-gradient-to-r from-info to-accent px-5 py-2 font-sans text-body-md font-bold text-white shadow-[0_4px_0_0_rgba(0,0,0,0.3)] hover:brightness-110 active:translate-y-[2px] active:shadow-none transition-all"
                                    >{done ? '다시 풀기' : '시작하기'}</button>
                                    <span className={`rounded-full px-2.5 py-0.5 font-sans text-label-caps ${done ? 'bg-success/15 text-success' : 'bg-info/15 text-info'}`}>{done ? `✅ ${count}번 끝냈어요` : '✨ 처음 도전이에요'}</span>
                                </div>
                            </div>
                        )}
                    </div>
                )
            })}

            {flags.map((f) => (
                <span key={f.y} className="pointer-events-none absolute z-[5] flex -translate-y-1/2 items-center gap-1.5" style={{ left: f.x - 14, top: f.y }}>
                    <span role="img" aria-label={f.done ? '깃발에 닿았어요' : '깃발'} className={`flex h-7 w-7 items-center justify-center rounded-full border bg-surface-container text-[15px] leading-none ${f.done ? 'border-success' : 'border-outline-variant'}`}>🚩</span>
                    {f.here && !f.done && <span className="whitespace-nowrap rounded-full border border-gold/50 bg-surface-container px-2 py-0.5 font-sans text-label-caps text-gold">깃발까지 {f.left}세트</span>}
                </span>
            ))}

            {/* 길 끝의 보물상자: 이 단원의 세트를 모두 끝내면 열린다. 누르면 무슨 상자인지 알려 준다. */}
            {n + hiddenDone > 0 && (() => {
                const { x, y } = pts[n]!
                const doneCount = core.filter((s) => isDone(s.id)).length + hidden
                const total = core.length + hidden
                const open = openId === 'chest'
                return (
                    <>
                        <button
                            data-setpath-node=""
                            onClick={() => setOpenId(open ? null : 'chest')}
                            aria-expanded={open}
                            aria-label={allDone ? '단원 정복! 단원 상자를 열었어요' : `단원 상자: 세트를 모두 끝내면 열려요 (${doneCount}/${total})`}
                            className="fx-wiggle absolute z-10 flex items-center gap-3 text-left"
                            style={{ left: x - 36, top: y - 36 }}
                        >
                            <span className={`flex h-[72px] w-[72px] items-center justify-center rounded-full border-b-[7px] ${allDone ? 'fx-pop border-[#b45309] bg-gradient-to-br from-gold to-warning shadow-[0_0_34px_rgba(250,204,21,0.6)]' : 'border-black/50 bg-surface-container-high grayscale opacity-60'}`}>
                                <span className="text-[36px] leading-none">{allDone ? '🏆' : '🎁'}</span>
                            </span>
                            <span className={`whitespace-nowrap font-sans text-body-md font-bold ${allDone ? 'text-gold' : 'text-on-surface-variant/80'}`}>{allDone ? '단원 정복! 🎉' : `단원 상자 · ${doneCount}/${total}`}</span>
                        </button>
                        {open && (
                            <div data-setpath-card="" className="fx-pop absolute z-30 w-[300px] max-w-[calc(100vw-4rem)] rounded-2xl border border-outline-variant bg-surface-container-low p-4 shadow-xl" style={{ left: cardLeftOf(x, L.width), top: y + 44 }}>
                                <p className="font-sans text-body-md font-semibold text-on-surface">{allDone ? '🏆 단원 정복!' : '🎁 단원 상자'}</p>
                                <p className="mt-1 font-sans text-code-sm leading-5 text-on-surface-variant">
                                    {allDone ? '이 단원을 끝냈어요. 단원 정복 배지를 받았고, 소식에도 축하가 올라가요.' : `이 단원의 세트를 모두 끝내면 열리는 상자예요. 지금 ${doneCount}/${total}개 끝냈어요. 순서는 상관없어요.${core.length < all.length ? ' ⛰️ 심화 세트는 빼고 세요.' : ''}`}
                                </p>
                            </div>
                        )}
                    </>
                )
            })()}
        </div>
    )
}
