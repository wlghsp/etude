import { useEffect, useRef, useState } from 'react'
import type { ItemOf, Line } from '../../api/toefl'
import { useCountdown } from '../../components/useCountdown'
import { clock, countWords, draftKey, INTERVIEW_SECONDS, repeatSeconds, reviewRequest } from '../../toefl'
import { Panel, RatePicker, SelfScore, Text } from './parts'
import { PRIMARY, QUIET, useSpeaker, type OnDone } from './useSpeaker'
import { PlayError, Replay, Steps } from './ReadListen'

// 토플의 쓰기(이메일·토론)와 말하기. 점수는 기준을 보고 스스로 매긴다 (docs/specs/spec_toefl.md)

export function Writing({ item, onDone }: { item: ItemOf<'writing'>; onDone: OnDone }) {
    const draft = draftKey(item.key)
    const [text, setText] = useState(() => { try { return localStorage.getItem(draft) ?? '' } catch { return '' } })
    const [deadline, setDeadline] = useState<number | null>(null)
    const [submitted, setSubmitted] = useState(false)
    const [score, setScore] = useState<number | null>(null)
    const [saved, setSaved] = useState(false)
    const [copied, setCopied] = useState<string | null>(null)
    const left = useCountdown(submitted ? null : deadline)
    const n = countWords(text)
    const write = (v: string) => { setText(v); try { localStorage.setItem(draft, v) } catch { /* 이번 화면에서만 남는다 */ } }
    const copy = async () => {
        try { await navigator.clipboard.writeText(reviewRequest(item, text)); setCopied('복사했어요. 쓰는 AI 에 붙여 넣으세요.') } catch { setCopied('복사하지 못했어요. 브라우저의 클립보드 허용을 확인해 주세요.') }
    }
    const finish = () => {
        setSaved(true)
        onDone(score!, text) // 쓰던 글은 서버에 저장된 뒤에 pages/Toefl.tsx 가 지운다
    }
    return (
        <div className="space-y-5">
            <div className="rounded-2xl border border-outline-variant bg-surface-container-lowest p-5"><Text large>{item.prompt}</Text></div>
            {deadline === null && <>
                {text && <p className="font-sans text-body-md text-gold">지난번에 쓰다 만 글이 있어요. 시작하면 이어서 쓸 수 있어요.</p>}
                <button onClick={() => setDeadline(Date.now() + item.minutes * 60_000)} className={PRIMARY}>{item.minutes}분 재고 쓰기 시작</button>
            </>}
            {deadline !== null && !submitted && (
                <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 font-sans text-body-md tabular-nums">
                        <span className={n >= item.minWords ? 'text-success' : 'text-on-surface-variant'}>{n}단어 <span className="text-code-sm">({item.minWords}단어 이상을 권해요)</span></span>
                        <span role="timer" className={`font-bold ${left !== null && left <= 60 ? 'text-warning' : 'text-on-surface'}`}>{left === 0 ? '시간이 다 됐어요' : clock(left ?? 0)}</span>
                    </div>
                    <textarea value={text} onChange={(e) => write(e.target.value)} aria-label="내 답" autoFocus rows={13} maxLength={10_000} spellCheck={false} autoCorrect="off" autoCapitalize="off" className="w-full rounded-2xl border-2 border-outline-variant bg-surface-container-low p-4 font-sans text-body-lg leading-7 text-on-surface outline-none focus:border-info" />
                    {left === 0 && <p role="status" className="font-sans text-body-md text-warning">시험이라면 여기까지예요. 쓰던 문장만 마저 끝내도 괜찮아요.</p>}
                    <button onClick={() => setSubmitted(true)} disabled={n === 0} className={PRIMARY}>다 썼어요</button>
                </div>
            )}
            {submitted && <>
                <Panel title={`내 답 (${n}단어)`}><p className="whitespace-pre-wrap break-words font-sans text-body-md leading-7 text-on-surface">{text}</p></Panel>
                <div className="flex flex-wrap items-center gap-3"><button onClick={copy} className={QUIET}>AI 에게 채점받을 글 복사</button>{copied && <span role="status" className="font-sans text-code-sm text-on-surface-variant">{copied}</span>}</div>
                <Panel title="모범 답" tone="good"><p className="whitespace-pre-wrap break-words font-sans text-body-md leading-7 text-on-surface">{item.sample}</p></Panel>
                <Panel title="무엇이 좋은가" tone="learn"><Text>{item.points}</Text></Panel>
                {!saved && <><SelfScore rubric={item.form} value={score} onPick={setScore} /><button onClick={finish} disabled={score === null} className={PRIMARY}>저장하기</button></>}
            </>}
            {item.answers.length > 0 && (deadline === null || submitted) && (
                <details className="rounded-2xl border border-outline-variant p-4">
                    <summary className="cursor-pointer font-sans text-body-md font-semibold text-on-surface">전에 쓴 답 {item.answers.length}개</summary>
                    <div className="mt-3 space-y-4">{item.answers.map((a, i) => <div key={i} className="border-l-2 border-outline-variant pl-3"><p className="font-sans text-code-sm text-on-surface-variant">{new Date(a.at).toLocaleDateString('ko-KR')} · {a.correct}점</p><p className="whitespace-pre-wrap break-words font-sans text-body-md leading-7 text-on-surface">{a.answer}</p></div>)}</div>
                </details>
            )}
        </div>
    )
}

type Mic = MediaStream | 'none'

export function Speaking({ item, onDone }: { item: ItemOf<'repeat'> | ItemOf<'interview'>; onDone: OnDone }) {
    const steps = item.kind === 'repeat'
        ? item.sentences.map((s) => ({ say: s, seconds: repeatSeconds(s), sample: null }))
        : item.questions.map((q) => ({ say: q.ask, seconds: INTERVIEW_SECONDS, sample: q.sample }))
    const [mic, setMic] = useState<Mic | null>(null)
    const [asking, setAsking] = useState(false)
    const [index, setIndex] = useState(0)
    const [sum, setSum] = useState(0)
    const alive = useRef(true)
    const stream = useRef<MediaStream | null>(null)
    useEffect(() => { alive.current = true; return () => { alive.current = false; stream.current?.getTracks().forEach((t) => t.stop()) } }, [])
    const started = useRef(false) // 허용 창을 기다리다 녹음 없이 시작했으면 늦게 온 마이크는 바로 끈다
    const withoutMic = () => { started.current = true; setMic('none') }
    const start = async () => {
        setAsking(true)
        try {
            const s = await navigator.mediaDevices.getUserMedia({ audio: true })
            if (!alive.current || started.current) { s.getTracks().forEach((t) => t.stop()); return }
            started.current = true
            stream.current = s
            setMic(s)
        } catch {
            if (alive.current && !started.current) withoutMic() // 마이크가 없거나 허락하지 않아도 시간만 재며 연습한다
        }
    }
    const next = (score: number) => {
        const total = sum + score
        setSum(total)
        setIndex(index + 1)
        if (index + 1 === steps.length) { stream.current?.getTracks().forEach((t) => t.stop()); onDone(total) }
    }
    if (mic === null) return (
        <div className="space-y-4">
            <Text large>{item.scene}</Text>
            <p className="font-sans text-body-md text-on-surface-variant">녹음은 이 브라우저에서만 다시 듣고, 어디에도 보내거나 저장하지 않아요.</p>
            <RatePicker />
            <div className="flex flex-wrap gap-2">
                <button onClick={start} disabled={asking} className={PRIMARY}>마이크 켜고 시작</button>
                <button onClick={withoutMic} className={QUIET}>녹음 없이 시작</button>
            </div>
        </div>
    )
    const step = steps[index]
    if (!step) return null
    return <>
        <Steps total={steps.length} index={index} />
        {mic === 'none' && <p role="status" className="mb-4 font-sans text-code-sm text-warning">녹음 없이 시간만 재요. 소리 내어 말해 보세요.</p>}
        <SpeakStep key={index} say={step.say} seconds={step.seconds} sample={step.sample} mic={mic} last={index + 1 === steps.length} onNext={next} />
    </>
}

function SpeakStep({ say, seconds, sample, mic, last, onNext }: { say: string; seconds: number; sample: string | null; mic: Mic; last: boolean; onNext: (score: number) => void }) {
    const speaker = useSpeaker()
    const [phase, setPhase] = useState<'ready' | 'speaking' | 'review'>('ready')
    const [deadline, setDeadline] = useState<number | null>(null)
    const [url, setUrl] = useState<string | null>(null)
    const [score, setScore] = useState<number | null>(null)
    const recorder = useRef<MediaRecorder | null>(null)
    const timer = useRef<ReturnType<typeof setTimeout>>(undefined)
    const alive = useRef(true)
    const left = useCountdown(deadline)
    const lines: Line[] = [{ who: 'A', text: say }]

    useEffect(() => { alive.current = true; return () => { alive.current = false; clearTimeout(timer.current); if (recorder.current?.state === 'recording') recorder.current.stop() } }, [])
    useEffect(() => () => { if (url) URL.revokeObjectURL(url) }, [url])

    const stop = () => {
        clearTimeout(timer.current)
        if (recorder.current?.state === 'recording') recorder.current.stop()
        setDeadline(null)
        setPhase('review')
    }

    const begin = async () => { if (await speaker.play(lines)) answer() }
    const answer = () => {
        if (mic !== 'none') try {
            const chunks: Blob[] = []
            const r = new MediaRecorder(mic)
            r.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data) }
            r.onstop = () => { if (alive.current && chunks.length) setUrl(URL.createObjectURL(new Blob(chunks, { type: r.mimeType }))) }
            r.start()
            recorder.current = r
        } catch { /* 녹음하지 못해도 시간은 잰다 */ }
        setDeadline(Date.now() + seconds * 1000)
        setPhase('speaking')
        timer.current = setTimeout(stop, seconds * 1000)
    }

    return (
        <div className="space-y-5">
            {phase === 'ready' && <div className="space-y-3 rounded-2xl border border-info/40 bg-info/10 p-5">
                <p role="status" className="font-sans text-body-lg text-on-surface">{speaker.playing ? '잘 들으세요. 끝나면 바로 말할 차례예요.' : sample ? `질문이 끝나면 ${seconds}초 동안 답하세요.` : `들은 문장을 그대로 따라 하세요. ${seconds}초예요.`}</p>
                <button onClick={begin} disabled={speaker.playing} autoFocus className={PRIMARY}>{speaker.playing ? '듣는 중…' : '듣기'}</button>
                <PlayError speaker={speaker} onText={answer} />
            </div>}
            {phase === 'speaking' && <div className="space-y-3 rounded-2xl border border-rose/50 bg-rose/10 p-5 text-center">
                {speaker.asText && <p className="font-sans text-body-lg font-semibold text-on-surface">{say}</p>}
                <p className="font-sans text-body-lg text-on-surface"><span aria-hidden="true" className="mr-2 inline-block h-3 w-3 animate-pulse rounded-full bg-rose" />지금 말하세요</p>
                <p role="timer" className="font-sans text-[40px] font-bold leading-none text-on-surface tabular-nums">{left ?? seconds}</p>
                <button onClick={stop} className={QUIET}>다 말했어요</button>
            </div>}
            {phase === 'review' && <>
                {url && <Panel title="내 녹음"><audio controls src={url} className="w-full" /></Panel>}
                <Panel title={sample ? '질문' : '원래 문장'}><p className="break-words font-sans text-body-lg font-semibold text-on-surface">{say}</p><Replay speaker={speaker} lines={lines} /></Panel>
                {sample && <Panel title="모범 답" tone="good"><Text>{sample}</Text><Replay speaker={speaker} lines={[{ who: 'B', text: sample }]} rate={false} /></Panel>}
                <SelfScore rubric={sample ? 'interview' : 'repeat'} value={score} onPick={setScore} />
                <button onClick={() => onNext(score!)} disabled={score === null} className={PRIMARY}>{last ? '결과 보기' : '다음'}</button>
            </>}
        </div>
    )
}
