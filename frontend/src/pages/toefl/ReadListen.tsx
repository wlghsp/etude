import { Fragment, useEffect, useRef, useState } from 'react'
import type { ItemOf, Line, Question } from '../../api/toefl'
import { playFail, playSuccess } from '../../sound'
import { wordRight } from '../../toefl'
import { Choices, Panel, RatePicker, Text, Transcript } from './parts'
import { PRIMARY, QUIET, useSpeaker, type OnDone } from './useSpeaker'

// 토플의 고르기와 채우기: 단어 완성, 글·소리를 보고 듣고 고르기, 문장 만들기 (docs/specs/spec_toefl.md)

export function Words({ item, onDone }: { item: ItemOf<'words'>; onDone: OnDone }) {
    const blanks = item.parts.filter((p) => p.missing)
    const [typed, setTyped] = useState<string[]>(() => blanks.map(() => ''))
    const [checked, setChecked] = useState(false)
    const inputs = useRef<Array<HTMLInputElement | null>>([])
    const go = (i: number) => inputs.current[i]?.focus()
    const check = () => {
        const correct = blanks.filter((b, i) => wordRight(b.missing, typed[i])).length
        setChecked(true)
        if (correct === blanks.length) playSuccess(); else playFail()
        onDone(correct)
    }
    const numbers = item.parts.map((p, i) => p.missing ? item.parts.slice(0, i).filter((x) => x.missing).length : -1)
    return (
        <div className="space-y-5">
            <p className="break-words font-sans text-body-lg leading-[2.6rem] text-on-surface">
                {item.parts.map((p, i) => {
                    const n = numbers[i]
                    if (n < 0) return <Fragment key={i}>{p.text}</Fragment>
                    const right = wordRight(p.missing, typed[n])
                    return (
                        <span key={i} className="whitespace-nowrap">
                            {p.text}
                            {checked ? <strong className={right ? 'text-success' : 'text-error'} aria-label={right ? `${p.missing} 맞음` : `정답 ${p.missing}, 쓴 답 ${typed[n] || '없음'}`}>{p.missing}</strong>
                                : <input ref={(el) => { inputs.current[n] = el }} value={typed[n]} maxLength={p.missing.length} aria-label={`${n + 1}번 빈칸, ${p.text} 뒤 ${p.missing.length}글자`}
                                    autoFocus={n === 0} autoComplete="off" autoCapitalize="off" autoCorrect="off" spellCheck={false}
                                    onChange={(e) => { const v = e.target.value.replace(/[^A-Za-z]/g, ''); setTyped(typed.map((t, k) => (k === n ? v : t))); if (v.length === p.missing.length) go(n + 1) }}
                                    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); go(n + 1) } else if (e.key === 'Backspace' && !typed[n]) { e.preventDefault(); go(n - 1) } }}
                                    style={{ width: `calc(${p.missing.length}ch * 1.15 + 10px)` }}
                                    className="mx-0.5 rounded-md border-b-2 border-info bg-info/10 px-1 py-0.5 font-mono text-body-md text-on-surface outline-none focus:bg-info/25" />}
                        </span>
                    )
                })}
            </p>
            {!checked && <button onClick={check} className={PRIMARY}>채점하기</button>}
            {checked && <>
                {blanks.some((b, i) => !wordRight(b.missing, typed[i])) && (
                    <Panel title="틀린 빈칸" tone="learn">
                        <ul className="space-y-1">{blanks.map((b, i) => !wordRight(b.missing, typed[i]) && <li key={i} className="font-sans text-body-md text-on-surface"><strong>{b.text}{b.missing}</strong> <span className="text-on-surface-variant">(쓴 답: {typed[i] ? b.text + typed[i] : '없음'})</span></li>)}</ul>
                    </Panel>
                )}
                <Panel title="눈여겨볼 것" tone="good"><Text>{item.note}</Text></Panel>
            </>}
        </div>
    )
}

/** 글이나 소리 하나에 딸린 문제들. 모두 고른 뒤 한꺼번에 채점한다 */
export function Questions({ item, onDone }: { item: ItemOf<'questions'>; onDone: OnDone }) {
    const [heard, setHeard] = useState(!item.audio)
    const [picks, setPicks] = useState<Array<number | null>>(() => item.questions.map(() => null))
    const [checked, setChecked] = useState(false)
    const speaker = useSpeaker()
    const check = () => {
        const correct = item.questions.filter((q, i) => picks[i] === q.answerIndex).length
        setChecked(true)
        if (correct === item.questions.length) playSuccess(); else playFail()
        onDone(correct)
    }
    const listen = async () => { if (await speaker.play(item.audio!)) setHeard(true) }
    return (
        <div className="space-y-6">
            {item.scene && <p className="font-sans text-body-md text-on-surface-variant">{item.scene}</p>}
            {item.passage && <div className="rounded-2xl border border-outline-variant bg-surface-container-lowest p-5"><Text large>{item.passage}</Text></div>}
            {!heard && (
                <div className="space-y-3 rounded-2xl border border-info/40 bg-info/10 p-5">
                    <p role="status" className="font-sans text-body-lg text-on-surface">{speaker.playing ? '듣는 중이에요. 종이에 낱말 몇 개만 적어 보세요.' : '시험처럼 한 번만 들려줘요. 다 들으면 문제가 보여요.'}</p>
                    <RatePicker />
                    <button onClick={listen} disabled={speaker.playing} className={PRIMARY}>{speaker.playing ? '듣는 중…' : '듣기 시작'}</button>
                    <PlayError speaker={speaker} onText={() => setHeard(true)} />
                </div>
            )}
            {heard && speaker.asText && <NoSound message={speaker.error} lines={item.audio!} />}
            {heard && item.questions.map((q, i) => (
                <div key={i} className="space-y-3">
                    <h2 className="break-words font-sans text-body-lg font-semibold text-on-surface"><span className="mr-2 text-info tabular-nums">{i + 1}.</span>{q.q}</h2>
                    <Choices name={q.q} choices={q.choices} picked={picks[i]} answer={checked ? q.answerIndex : null} onPick={(n) => setPicks(picks.map((p, k) => (k === i ? n : p)))} />
                    {checked && <Panel title="해설" tone={picks[i] === q.answerIndex ? 'good' : 'learn'}><Text>{q.why}</Text></Panel>}
                </div>
            ))}
            {heard && !checked && <button onClick={check} disabled={picks.includes(null)} className={PRIMARY}>{picks.includes(null) ? `${picks.filter((p) => p === null).length}문제 남았어요` : '채점하기'}</button>}
            {checked && item.audio && <Panel title="대본"><Transcript lines={item.audio} /><Replay speaker={speaker} lines={item.audio} /></Panel>}
        </div>
    )
}

/** 소리가 잠깐 나지 않았을 때: 듣기 단추는 그대로 두고, 글로 볼 수도 있게 한다 */
export function PlayError({ speaker, onText }: { speaker: ReturnType<typeof useSpeaker>; onText: () => void }) {
    if (!speaker.error || speaker.playing) return null
    return <div className="flex flex-wrap items-center gap-3"><p role="alert" className="font-sans text-body-md text-error">{speaker.error} 한 번 더 눌러 보세요.</p><button onClick={() => { speaker.showText(); onText() }} className={QUIET}>글로 보기</button></div>
}
function NoSound({ message, lines }: { message: string | null; lines: Line[] }) {
    return <Panel title="소리 대신 글로 보기" tone="learn">{message && <p role="alert" className="font-sans text-body-md text-on-surface">{message}</p>}<Transcript lines={lines} /></Panel>
}
export function Replay({ speaker, lines, rate = true }: { speaker: ReturnType<typeof useSpeaker>; lines: Line[]; rate?: boolean }) {
    return <div className="flex flex-wrap items-center gap-3 pt-1"><button onClick={() => speaker.play(lines)} disabled={speaker.playing} className={QUIET}>{speaker.playing ? '듣는 중…' : '다시 듣기'}</button>{rate && <RatePicker />}</div>
}

/** 한마디를 듣고 바로 고르기. 문제마다 소리가 있다 */
export function Responses({ item, onDone }: { item: ItemOf<'questions'>; onDone: OnDone }) {
    const [index, setIndex] = useState(0)
    const [correct, setCorrect] = useState(0)
    const next = (right: boolean) => {
        const sum = correct + (right ? 1 : 0)
        setCorrect(sum)
        setIndex(index + 1)
        if (index + 1 === item.questions.length) onDone(sum)
    }
    const q = item.questions[index]
    if (!q) return null
    return <>
        <Steps total={item.questions.length} index={index} />
        <Response key={index} q={q} last={index + 1 === item.questions.length} onNext={next} />
    </>
}
function Response({ q, last, onNext }: { q: Question; last: boolean; onNext: (right: boolean) => void }) {
    const speaker = useSpeaker()
    const [heard, setHeard] = useState(false)
    const [picked, setPicked] = useState<number | null>(null)
    const lines: Line[] = [{ who: 'A', text: q.say! }]
    const listen = async () => { if (await speaker.play(lines)) setHeard(true) }
    const pick = (i: number) => { setPicked(i); if (i === q.answerIndex) playSuccess(); else playFail() }
    const done = picked !== null
    return (
        <div className="space-y-5">
            {!heard && <div className="space-y-3 rounded-2xl border border-info/40 bg-info/10 p-5">
                <p className="font-sans text-body-lg text-on-surface">한마디를 한 번만 듣고, 가장 알맞은 대답을 고르세요.</p>
                <RatePicker />
                <button onClick={listen} disabled={speaker.playing} autoFocus className={PRIMARY}>{speaker.playing ? '듣는 중…' : '듣기'}</button>
                <PlayError speaker={speaker} onText={() => setHeard(true)} />
            </div>}
            {heard && !done && speaker.asText && <NoSound message={speaker.error} lines={lines} />}
            {heard && <Choices name={q.q} choices={q.choices} picked={picked} answer={done ? q.answerIndex : null} onPick={pick} />}
            {done && <Panel title="들은 말과 해설" tone={picked === q.answerIndex ? 'good' : 'learn'}>
                <p className="font-sans text-body-lg font-semibold text-on-surface">{q.say}</p>
                <Text>{q.why}</Text>
                <Replay speaker={speaker} lines={lines} />
                <button onClick={() => onNext(picked === q.answerIndex)} autoFocus className={PRIMARY}>{last ? '결과 보기' : '다음'}</button>
            </Panel>}
        </div>
    )
}

export function Steps({ total, index }: { total: number; index: number }) {
    return (
        <div role="progressbar" aria-label="진행" aria-valuemin={0} aria-valuemax={total} aria-valuenow={index} className="mb-5 flex items-center gap-3">
            <div className="flex flex-1 gap-1">{Array.from({ length: total }, (_, i) => <span key={i} className={`h-2 flex-1 rounded-full ${i < index ? 'bg-success' : i === index ? 'bg-info/60' : 'bg-surface-container-highest'}`} />)}</div>
            <span className="font-sans text-code-sm text-on-surface-variant tabular-nums">{index + 1} / {total}</span>
        </div>
    )
}

export function Sentences({ item, onDone }: { item: ItemOf<'sentences'>; onDone: OnDone }) {
    const [index, setIndex] = useState(0)
    const [correct, setCorrect] = useState(0)
    const [order, setOrder] = useState<number[]>([])
    const [right, setRight] = useState<boolean | null>(null)
    const nextRef = useRef<HTMLButtonElement>(null)
    useEffect(() => { if (right !== null) nextRef.current?.focus() }, [right])
    const s = item.sentences[index]
    if (!s) return null
    const last = index + 1 === item.sentences.length
    const check = () => {
        const ok = s.answers.includes(order.map((i) => s.pieces[i]).join(' '))
        setRight(ok)
        if (ok) { playSuccess(); setCorrect(correct + 1) } else playFail()
    }
    const next = () => { setIndex(index + 1); setOrder([]); setRight(null); if (last) onDone(correct) }
    const TILE = 'rounded-lg border-2 px-3 py-2 font-sans text-body-md text-on-surface transition-colors disabled:cursor-default'
    return (
        <div className="space-y-5">
            <Steps total={item.sentences.length} index={index} />
            <p className="break-words font-sans text-body-lg text-on-surface">{s.context}</p>
            <div aria-label="만든 문장" className="flex min-h-[64px] flex-wrap items-center gap-2 rounded-2xl border-2 border-dashed border-outline-variant p-3">
                {order.length === 0 && <span className="font-sans text-body-md text-on-surface-variant">아래 조각을 순서대로 누르세요</span>}
                {order.map((p) => <button key={p} disabled={right !== null} onClick={() => setOrder(order.filter((x) => x !== p))} className={`${TILE} ${right === null ? 'border-info bg-info/10' : right ? 'border-success bg-success/10' : 'border-error bg-error/10'}`}>{s.pieces[p]}</button>)}
                {order.length > 0 && <span className="font-sans text-headline-md text-on-surface">{s.end}</span>}
            </div>
            {right === null && <>
                <div aria-label="남은 조각" className="flex flex-wrap gap-2">
                    {s.pieces.map((p, i) => !order.includes(i) && <button key={i} onClick={() => setOrder([...order, i])} className={`${TILE} border-outline-variant bg-surface-container-low hover:border-info/60`}>{p}</button>)}
                </div>
                <button onClick={check} disabled={order.length < s.pieces.length} className={PRIMARY}>확인</button>
            </>}
            {right !== null && <Panel title={right ? '맞았어요' : '이렇게 이어져요'} tone={right ? 'good' : 'learn'}>
                {!right && <p className="break-words font-sans text-body-lg font-semibold text-on-surface">{s.answers[0]}{s.end}</p>}
                <Text>{s.why}</Text>
                <button ref={nextRef} onClick={next} className={PRIMARY}>{last ? '결과 보기' : '다음'}</button>
            </Panel>}
        </div>
    )
}
