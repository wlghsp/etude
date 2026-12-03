import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react'
import { cardOrder, shownChips } from '../cardOrder'
import { swapSlots } from './orderSwap'

// 순서 맞추기·빈칸 채우기: 누르기만으로 풀 수 있다 (끌기 없이도 되고 키보드로도 된다). 정답은 서버만 안다. docs/specs/spec_question_types.md
// 카드·칩은 `백틱`(코드)과 **굵게** 표기를 쓸 수 있도록 부모가 넘긴 renderText 로 그린다.

type Render = (text: string) => ReactNode

const slotTone = (result: boolean | undefined) =>
    result === undefined ? 'border-outline-variant bg-surface-container' : result ? 'border-success bg-success/10' : 'border-error bg-error/10'

interface OrderProps {
    cards: string[] // 저장된 카드 글 (정답 순서와 같을 수 있어 묶음은 seed 로 섞어 보인다)
    seed: number // 묶음을 섞는 씨앗 (문제 id). 같은 문제는 늘 같은 순서
    value: number[] // 지금까지 놓은 카드 번호 (놓은 순서)
    onChange: (next: number[]) => void
    results: boolean[] | null // 틀렸을 때 자리별 정답 여부
    locked: boolean
    renderText: Render
}

export function OrderQuestion({ cards, seed, value, onChange, results, locked, renderText }: OrderProps) {
    const remaining = cardOrder(cards.length, seed).filter((i) => !value.includes(i))
    // 누르기로 교환: 고른 카드를 카드 번호로 기억한다 (자리가 바뀌거나 빠져도 엉뚱한 카드가 골라진 채 남지 않게)
    const [picked, setPicked] = useState<number | null>(null)
    const pickedSlot = picked === null ? -1 : value.indexOf(picked)
    // 끌어서 교환: 마우스·펜은 카드 어디서나, 터치는 손잡이에서만 (카드 본문에서는 화면이 스크롤되게)
    // 끄는 카드는 위아래로만 CSS translate 로 옮긴다 (transform 은 fx-pop 애니메이션이 덮어쓰고, 옆으로 밀면 폰 화면이 가로로 넘친다)
    const [drag, setDrag] = useState<{ from: number; over: number | null; dy: number } | null>(null)
    const suppressClick = useRef(false)
    // 끄는 도중 잠기거나(정답·로딩) 화면에서 빠지면 교환하지 않고 리스너를 걷는다
    const lockedRef = useRef(locked)
    const stopDrag = useRef<(() => void) | null>(null)
    useEffect(() => { lockedRef.current = locked }, [locked])
    useEffect(() => () => stopDrag.current?.(), [])

    const swap = (a: number, b: number) => {
        const next = swapSlots(value, a, b)
        if (next) onChange(next)
    }
    const tap = (slot: number) => {
        if (locked) return
        if (suppressClick.current) { suppressClick.current = false; return }
        if (pickedSlot === -1) setPicked(value[slot]!)
        else { if (pickedSlot !== slot) swap(pickedSlot, slot); setPicked(null) }
    }
    const startDrag = (e: ReactPointerEvent, slot: number) => {
        if (locked || e.button !== 0) return
        const target = e.target as HTMLElement
        if (target.closest('[data-no-drag]')) return
        if (e.pointerType === 'touch' && !target.closest('[data-drag-handle]')) return
        if (target.closest('[data-drag-handle]')) e.preventDefault()
        stopDrag.current?.() // 두 번째 손가락 등으로 다시 시작하면 앞의 끌기는 버린다
        const x0 = e.clientX, y0 = e.clientY
        let moved = false
        const slotAt = (x: number, y: number) => {
            const el = document.elementFromPoint(x, y)?.closest<HTMLElement>('[data-order-slot]')
            const s = el ? Number(el.dataset.orderSlot) : NaN
            return Number.isInteger(s) && s !== slot && s < value.length ? s : null
        }
        const onMove = (ev: PointerEvent) => {
            const dx = ev.clientX - x0, dy = ev.clientY - y0
            if (!moved && Math.hypot(dx, dy) < 6) return
            moved = true
            setDrag({ from: slot, over: slotAt(ev.clientX, ev.clientY), dy })
        }
        const detach = () => {
            window.removeEventListener('pointermove', onMove)
            window.removeEventListener('pointerup', onUp)
            window.removeEventListener('pointercancel', onCancel)
            stopDrag.current = null
        }
        const finish = (ev: PointerEvent, drop: boolean) => {
            detach()
            setDrag(null)
            if (!moved) return
            suppressClick.current = true
            setTimeout(() => { suppressClick.current = false }, 0) // 놓은 뒤 따라오는 click 하나만 무시한다
            setPicked(null)
            const over = drop && !lockedRef.current ? slotAt(ev.clientX, ev.clientY) : null
            if (over !== null) swap(slot, over)
        }
        const onUp = (ev: PointerEvent) => finish(ev, true)
        const onCancel = (ev: PointerEvent) => finish(ev, false)
        window.addEventListener('pointermove', onMove)
        window.addEventListener('pointerup', onUp)
        window.addEventListener('pointercancel', onCancel)
        stopDrag.current = detach
    }
    return (
        <div className="space-y-4">
            <ol aria-label="놓은 순서" className="space-y-2">
                {cards.map((_, slot) => {
                    const card = value[slot]
                    const dragging = drag?.from === slot
                    const ring = drag?.over === slot || pickedSlot === slot ? 'ring-2 ring-info ring-offset-1 ring-offset-surface' : ''
                    return (
                        <li key={slot} className="flex items-center gap-3">
                            <span className="w-6 shrink-0 text-center font-sans text-label-caps text-on-surface-variant tabular-nums">{slot + 1}</span>
                            {card === undefined ? (
                                <span className="flex-1 rounded-lg border-2 border-dashed border-outline-variant px-4 py-3 font-sans text-code-sm text-on-surface-variant">여기에 놓아요</span>
                            ) : (
                                <div
                                    data-order-slot={slot}
                                    onPointerDown={(e) => startDrag(e, slot)}
                                    onClick={() => tap(slot)}
                                    style={dragging ? { translate: `0 ${drag.dy}px` } : undefined}
                                    className={`fx-pop flex flex-1 select-none items-center gap-1 rounded-lg border-2 py-1 pl-1 pr-1 ${dragging ? 'pointer-events-none relative z-10 shadow-lg' : 'transition-[color,background-color,border-color,box-shadow]'} ${slotTone(results?.[slot])} ${ring} ${locked ? '' : 'cursor-grab active:cursor-grabbing'}`}
                                >
                                    <span data-drag-handle className={`material-symbols-outlined rounded-md p-1.5 text-[20px] text-on-surface-variant/60 ${locked ? '' : 'touch-none'}`} aria-hidden="true">drag_indicator</span>
                                    <button
                                        type="button"
                                        disabled={locked}
                                        aria-pressed={pickedSlot === slot}
                                        className="min-w-0 flex-1 cursor-[inherit] rounded-md px-1 py-1.5 text-left font-sans text-body-md text-on-surface disabled:cursor-default"
                                    >{renderText(cards[card]!)}</button>
                                    <button
                                        type="button"
                                        data-no-drag
                                        onClick={(e) => { e.stopPropagation(); setPicked(null); onChange(value.filter((_, i) => i !== slot)) }}
                                        disabled={locked}
                                        aria-label="빼기"
                                        title="빼기"
                                        className="rounded-md p-1.5 text-on-surface-variant hover:bg-surface-container-highest hover:text-on-surface disabled:opacity-25 disabled:hover:bg-transparent transition-colors"
                                    >
                                        <span className="material-symbols-outlined text-[20px]">close</span>
                                    </button>
                                </div>
                            )}
                        </li>
                    )
                })}
            </ol>
            {value.length >= 2 && !locked && (
                <p aria-live="polite" className="font-sans text-code-sm text-on-surface-variant">
                    {pickedSlot === -1 ? '카드를 끌어 다른 카드에 놓거나, 두 카드를 차례로 누르면 자리가 바뀌어요.' : '바꿀 카드를 누르세요. 같은 카드를 다시 누르면 취소돼요.'}
                </p>
            )}
            {remaining.length > 0 && (
                <div aria-label="카드 묶음" className="flex flex-wrap gap-2 border-t border-outline-variant/60 pt-4">
                    {remaining.map((i) => (
                        <button
                            key={i}
                            onClick={() => { setPicked(null); onChange([...value, i]) }}
                            disabled={locked}
                            className="rounded-lg border border-outline-variant bg-surface-container-high px-4 py-2.5 font-sans text-body-md text-on-surface shadow-[0_3px_0_0_rgba(0,0,0,0.3)] hover:border-info/60 active:translate-y-[2px] active:shadow-none transition-all"
                        >{renderText(cards[i]!)}</button>
                    ))}
                </div>
            )}
        </div>
    )
}

interface FillProps {
    template: string // 빈칸이 {0}, {1} … 로 표시된 명령 줄
    chips: string[] // 저장된 칩 (정답 칩이 맨 앞인 문제가 대부분이라 보기는 seed 로 섞어 보인다)
    seed: number // 보기를 섞는 씨앗 (문제 id). 같은 문제는 늘 같은 순서
    value: Array<number | null> // 빈칸마다 고른 칩 번호 (아직이면 null)
    onChange: (next: Array<number | null>) => void
    results: boolean[] | null
    locked: boolean
}

export function FillQuestion({ template, chips, seed, value, onChange, results, locked }: FillProps) {
    const used = value.filter((v): v is number => v !== null)
    const place = (chip: number) => {
        const slot = value.indexOf(null)
        if (slot === -1) return
        onChange(value.map((v, i) => (i === slot ? chip : v)))
    }
    return (
        <div className="space-y-4">
            <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-outline-variant bg-surface-container-lowest px-4 py-4 font-mono text-code-sm leading-8 text-on-surface">
                {template.split(/(\{\d+\})/g).map((part, i) => {
                    const m = /^\{(\d+)\}$/.exec(part)
                    if (!m) return <span key={i}>{part}</span>
                    const slot = Number(m[1])
                    const chip = value[slot]
                    return (
                        <button
                            key={i}
                            onClick={() => chip !== null && chip !== undefined && onChange(value.map((v, j) => (j === slot ? null : v)))}
                            disabled={locked || chip === null || chip === undefined}
                            aria-label={chip === null || chip === undefined ? `빈칸 ${slot + 1}` : `빈칸 ${slot + 1}: ${chips[chip]}. 누르면 비워요`}
                            className={`mx-0.5 inline-flex min-w-[64px] justify-center rounded-md border-2 px-2 align-middle font-mono transition-colors ${chip === null || chip === undefined ? 'border-dashed border-outline text-on-surface-variant' : `fx-pop ${slotTone(results?.[slot])}`} disabled:cursor-default`}
                        >{chip === null || chip === undefined ? '＿＿' : chips[chip]}</button>
                    )
                })}
            </pre>
            <div aria-label="보기 칩" className="flex flex-wrap gap-2">
                {shownChips(chips, seed).map(({ index: i, text }) => (
                    <button
                        key={i}
                        onClick={() => place(i)}
                        disabled={locked || used.includes(i) || !value.includes(null)}
                        className="rounded-full border border-info/40 bg-info/10 px-4 py-1.5 font-mono text-code-sm font-semibold text-info shadow-[0_3px_0_0_rgb(var(--c-info)/0.3)] hover:bg-info/20 active:translate-y-[2px] active:shadow-none transition-all disabled:opacity-35 disabled:shadow-none"
                    >{text}</button>
                ))}
            </div>
        </div>
    )
}
