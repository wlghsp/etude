import { useState, type ReactNode } from 'react'
import type { Line } from '../../api/toefl'
import { RichText } from '../../components/RichText'
import { RUBRIC } from '../../toefl'
import { RATES, savedRate, saveRate } from './useSpeaker'

export function Text({ children, large = false }: { children: string; large?: boolean }) {
    return <div className={`whitespace-pre-wrap break-words font-sans text-on-surface ${large ? 'text-body-lg leading-8' : 'text-body-md leading-7'}`}><RichText text={children} /></div>
}

export function Panel({ title, tone = 'plain', children }: { title: string; tone?: 'plain' | 'good' | 'learn'; children: ReactNode }) {
    const look = { plain: 'border-outline-variant bg-surface-container', good: 'border-success/40 bg-success/10', learn: 'border-gold/40 bg-gold/10' }[tone]
    return (
        <section aria-label={title} className={`space-y-2 rounded-2xl border p-5 ${look}`}>
            <h2 className="font-sans text-label-caps text-on-surface-variant">{title}</h2>
            {children}
        </section>
    )
}

export function RatePicker() {
    const [rate, setRate] = useState(savedRate)
    return (
        <div role="group" aria-label="말 빠르기" className="flex flex-wrap items-center gap-1 font-sans text-code-sm text-on-surface-variant">
            <span className="mr-1">말 빠르기</span>
            {RATES.map((r) => <button key={r} aria-pressed={r === rate} onClick={() => { setRate(r); saveRate(r) }} className={`rounded-lg px-2.5 py-1 tabular-nums ${r === rate ? 'bg-info/20 font-bold text-info' : 'hover:bg-surface-container-highest'}`}>{r}배</button>)}
        </div>
    )
}

export function Transcript({ lines }: { lines: Line[] }) {
    const two = lines.some((l) => l.who === 'B') && lines.some((l) => l.who === 'A')
    return <div className="space-y-2">{lines.map((l, i) => <p key={i} className="break-words font-sans text-body-md leading-7 text-on-surface">{two && <span className={`mr-2 font-bold ${l.who === 'A' ? 'text-info' : 'text-accent'}`}>{l.who}</span>}{l.text}</p>)}</div>
}

/** 기준을 보고 0~5점을 스스로 매긴다 */
export function SelfScore({ rubric, value, onPick }: { rubric: keyof typeof RUBRIC; value: number | null; onPick: (n: number) => void }) {
    const rows = [...RUBRIC[rubric].map((text, i) => ({ n: 5 - i, text })), { n: 0, text: '답하지 못했다.' }]
    return (
        <div role="radiogroup" aria-label="스스로 매기는 점수" className="space-y-1.5">
            <p className="font-sans text-body-md font-semibold text-on-surface">몇 점일까요?</p>
            {rows.map(({ n, text }) => (
                <button key={n} role="radio" aria-checked={value === n} onClick={() => onPick(n)} className={`flex w-full gap-3 rounded-xl border-2 px-3 py-2 text-left transition-colors ${value === n ? 'border-info bg-info/10' : 'border-outline-variant bg-surface-container-low hover:border-info/60'}`}>
                    <span className="shrink-0 font-sans text-body-md font-bold text-info tabular-nums">{n}점</span>
                    <span className="min-w-0 font-sans text-code-sm leading-6 text-on-surface">{text}</span>
                </button>
            ))}
        </div>
    )
}

export function Choices({ choices, picked, answer, onPick, name }: { choices: string[]; picked: number | null; answer: number | null; onPick: (i: number) => void; name: string }) {
    return (
        <div role="radiogroup" aria-label={name} className="grid gap-2">
            {choices.map((c, i) => {
                const tone = answer === null ? (picked === i ? 'border-info bg-info/10' : 'border-outline-variant bg-surface-container-low hover:border-info/60')
                    : i === answer ? 'border-success bg-success/10' : i === picked ? 'border-error bg-error/10' : 'border-outline-variant opacity-60'
                return (
                    <button key={c} role="radio" aria-checked={picked === i} disabled={answer !== null} onClick={() => onPick(i)} className={`rounded-xl border-2 px-4 py-3 text-left font-sans text-body-md text-on-surface transition-colors ${tone}`}>
                        {c}{answer === i && <span className="ml-2 text-success">정답</span>}
                    </button>
                )
            })}
        </div>
    )
}
