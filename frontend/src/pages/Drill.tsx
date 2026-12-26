import { useEffect, useRef, useState, type FormEvent } from 'react'
import { fetchDrill, fetchDrillRound, saveDrillAnswer, type DrillOverview, type DrillQuestion, type DrillScope, type DrillStep } from '../api/drill'
import { afterAnswer, isRight, parseAnswer, roundingNote, skillStatus, toTurns, type Turn } from '../drill'
import { RichText } from '../components/RichText'
import { SideNav } from '../components/SideNav'
import { TopNav } from '../components/TopNav'
import { playFail, playSuccess } from '../sound'

// 계산 훈련: 숫자와 코드가 매번 바뀌는 짧은 문제를 풀고, 틀린 유형은 간격을 두고 다시 만난다. docs/specs/spec_drill.md

interface Props {
    onHome: () => void
    onProgress: () => void
    onLeaderboard: () => void
    onHall: () => void
    onReview: () => void
    onFeed: () => void
    onAdmin?: () => void
    onLogout: () => void
    onChangePassword: () => void
    userName: string
    userEmail: string
    userRole?: string
}

const PRIMARY = 'rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-6 py-3 font-sans text-body-md font-bold text-white hover:brightness-110 transition-all disabled:opacity-50'
const QUIET = 'rounded-xl border border-outline-variant px-4 py-3 font-sans text-body-md text-on-surface-variant hover:border-info/60 hover:text-on-surface transition-colors disabled:opacity-50'
const TRACK_ICON: Record<string, string> = { math: '🔢', complexity: '📐', performance: '⏱️' }
const TRACK_DESC: Record<string, string> = {
    math: '0 이 많은 수, 단위, 퍼센트처럼 늘 쓰는 셈을 확실하게',
    complexity: '코드를 보고 시간·공간 복잡도를 가려내고, 횟수를 정확히 세기',
    performance: 'TPS, p95·p99, 동시 처리 수, 서버 대수를 직접 계산하기',
}
const TONE = { new: 'text-on-surface-variant', due: 'text-gold', later: 'text-info', solid: 'text-success' } as const

/** 단계의 식. 채점한 단계는 맞고 틀림을 함께 보인다 */
function StepLine({ step, n, right }: { step: DrillStep; n: number; right?: boolean }) {
    return (
        <li className="flex gap-3">
            <span aria-hidden="true" className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full font-sans text-[12px] font-bold ${right === undefined ? 'bg-surface-container-highest text-on-surface-variant' : right ? 'bg-success/20 text-success' : 'bg-error/20 text-error'}`}>{right === undefined ? n : right ? '✓' : '✗'}</span>
            <div className="min-w-0">
                <p className="font-sans text-code-sm text-on-surface-variant">{step.ask}{right !== undefined && <span className="sr-only">{right ? ' 맞음' : ' 틀림'}</span>}</p>
                <p className="break-words font-sans text-body-md font-semibold text-on-surface tabular-nums">{step.calc}</p>
            </div>
        </li>
    )
}

function QuestionCard({ question, guidedFirst, onAnswer, onNext, last }: { question: DrillQuestion; guidedFirst: boolean; onAnswer: (correct: boolean) => void; onNext: () => void; last: boolean }) {
    const [result, setResult] = useState<boolean | null>(null) // null 이면 아직 답하지 않았다
    const [selected, setSelected] = useState<number | null>(null)
    const [guided, setGuided] = useState(guidedFirst)
    const [marks, setMarks] = useState<boolean[]>([]) // 한 단계씩 풀 때 지금까지의 맞고 틀림
    const [text, setText] = useState('')
    const [notNumber, setNotNumber] = useState(false)
    const inputRef = useRef<HTMLInputElement>(null)
    const nextRef = useRef<HTMLButtonElement>(null)
    const done = result !== null

    useEffect(() => { if (done) nextRef.current?.focus() }, [done])

    const finish = (correct: boolean) => {
        setResult(correct)
        if (correct) playSuccess(); else playFail()
        onAnswer(correct)
    }

    const steps = question.kind === 'number' ? question.steps : []
    const oneByOne = guided && steps.length > 1
    const current = oneByOne ? steps[marks.length] : steps[steps.length - 1]

    const submitNumber = (e: FormEvent) => {
        e.preventDefault()
        if (done || !current) return
        const value = parseAnswer(text)
        setNotNumber(value === null)
        if (value === null) return
        const right = isRight(current, value)
        if (!oneByOne) return finish(right)
        const next = [...marks, right]
        setMarks(next)
        setText('')
        if (next.length === steps.length) finish(next.every(Boolean))
        else inputRef.current?.focus()
    }

    return (
        <div className="space-y-5">
            <div className="whitespace-pre-wrap break-words font-sans text-body-lg leading-8 text-on-surface"><RichText text={question.prompt} /></div>

            {question.kind === 'choice' && (
                <div role="group" aria-label="보기" className="grid gap-2 sm:grid-cols-2">
                    {question.choices.map((c, i) => {
                        const tone = !done ? 'border-outline-variant bg-surface-container-low hover:border-info/60 hover:bg-surface-container'
                            : i === question.answerIndex ? 'border-success bg-success/10' : i === selected ? 'border-error bg-error/10' : 'border-outline-variant opacity-60'
                        return (
                            <button key={c} disabled={done} onClick={() => { setSelected(i); finish(i === question.answerIndex) }} className={`rounded-xl border-2 px-4 py-3 text-left font-sans text-body-md text-on-surface transition-colors ${tone}`}>
                                {c}{done && i === question.answerIndex && <span className="ml-2 text-success">정답</span>}
                            </button>
                        )
                    })}
                </div>
            )}

            {oneByOne && marks.length > 0 && !done && (
                <ol aria-label="지금까지의 계산" className="space-y-3 border-l-2 border-outline-variant pl-3">{marks.map((m, i) => <StepLine key={i} step={steps[i]} n={i + 1} right={m} />)}</ol>
            )}

            {question.kind === 'number' && !done && current && (
                <form onSubmit={submitNumber} className="space-y-2">
                    <label htmlFor="drill-answer" className="block font-sans text-body-md font-semibold text-on-surface">
                        {oneByOne ? <><span className="mr-2 text-info tabular-nums">{marks.length + 1}단계</span>{current.ask}</> : `답${roundingNote(current) && ` (${roundingNote(current)})`}`}
                    </label>
                    <div className="flex items-center gap-2">
                        <input id="drill-answer" ref={inputRef} value={text} onChange={(e) => { setText(e.target.value); setNotNumber(false) }} inputMode="decimal" autoComplete="off" autoFocus aria-invalid={notNumber} aria-describedby={notNumber ? 'drill-answer-error' : undefined}
                            className="min-w-0 flex-1 rounded-xl border-2 border-outline-variant bg-surface-container-low px-4 py-3 font-sans text-body-lg text-on-surface tabular-nums outline-none focus:border-info sm:max-w-[260px]" />
                        {current.unit && <span className="shrink-0 font-sans text-body-md text-on-surface-variant">{current.unit}</span>}
                        <button type="submit" className={`${PRIMARY} shrink-0`}>확인</button>
                    </div>
                    {notNumber && <p id="drill-answer-error" role="alert" className="font-sans text-code-sm text-error">숫자로 써 주세요. 1,200 이나 300만처럼 써도 돼요.</p>}
                </form>
            )}

            {!done && (
                <div className="flex flex-wrap gap-2">
                    {!guided && steps.length > 1 && <button onClick={() => { setGuided(true); setText(''); setNotNumber(false); inputRef.current?.focus() }} className={QUIET}>한 단계씩 풀기</button>}
                    <button onClick={() => finish(false)} className={QUIET}>모르겠어요</button>
                </div>
            )}

            {done && (
                <div className={`space-y-4 rounded-2xl border p-5 ${result ? 'border-success/40 bg-success/10' : 'border-gold/40 bg-gold/10'}`}>
                    <p role="status" className="font-sans text-headline-md text-on-surface">{result ? '맞았어요!' : '이렇게 풀어요'}</p>
                    {steps.length > 0 && <ol aria-label="계산 과정" className="space-y-3">{steps.map((s, i) => <StepLine key={i} step={s} n={i + 1} right={marks[i]} />)}</ol>}
                    <div className="whitespace-pre-wrap break-words font-sans text-body-md leading-7 text-on-surface"><RichText text={question.explanation} /></div>
                    <button ref={nextRef} onClick={onNext} className={PRIMARY}>{last ? '결과 보기' : '다음 문제'}</button>
                </div>
            )}
        </div>
    )
}

export function Drill({ onHome, onProgress, onLeaderboard, onHall, onReview, onFeed, onAdmin, onLogout, onChangePassword, userName, userEmail, userRole }: Props) {
    const [overview, setOverview] = useState<DrillOverview | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [scope, setScope] = useState<DrillScope>({})
    const [turns, setTurns] = useState<Turn[]>([])
    const [index, setIndex] = useState(0)
    const [results, setResults] = useState<boolean[]>([])
    const [loading, setLoading] = useState(false)
    const [saveFailed, setSaveFailed] = useState(false)
    const saving = useRef<Promise<unknown>>(Promise.resolve()) // 답은 푼 차례대로 저장한다 (같은 유형의 앞뒤가 바뀌면 간격이 달라진다)

    const loadOverview = () => { fetchDrill().then((d) => { setOverview(d); setError(null) }).catch((e: Error) => setError(e.message)) }
    useEffect(loadOverview, [])

    const start = async (next: DrillScope) => {
        setLoading(true)
        setError(null)
        try {
            await saving.current // 방금 끝낸 판의 기록까지 보고 고르게 한다
            const items = await fetchDrillRound(next)
            setScope(next)
            setTurns(toTurns(items))
            setIndex(0)
            setResults([])
            setSaveFailed(false)
            window.scrollTo(0, 0)
        } catch (e) {
            setError((e as Error).message)
        } finally {
            setLoading(false)
        }
    }
    const answer = (correct: boolean) => {
        const skill = turns[index].item.skill
        saving.current = saving.current.then(() => saveDrillAnswer(skill, correct)).catch(() => setSaveFailed(true))
        setResults([...results, correct])
        setTurns(afterAnswer(turns, index, correct))
    }
    const quit = () => { setTurns([]); saving.current.then(loadOverview) }

    const turn = turns[index]
    const finished = turns.length > 0 && index >= turns.length
    const firstTries = turns.map((t, i) => ({ t, right: results[i] })).filter((x) => !x.t.retry)
    const right = firstTries.filter((x) => x.right).length
    const missed = [...new Set(firstTries.filter((x) => x.right === false).map((x) => x.t.item.title))]

    return (
        <div className="dark min-h-screen bg-surface flex flex-col">
            <TopNav onHome={onHome} />
            <div className="flex flex-1 pt-14">
                <SideNav activePage="drill" userName={userName} userEmail={userEmail} userRole={userRole} onHome={onHome} onProgress={onProgress} onLeaderboard={onLeaderboard} onHall={onHall} onReview={onReview} onDrill={() => {}} onFeed={onFeed} onAdmin={onAdmin} onLogout={onLogout} onChangePassword={onChangePassword} />
                <main className="fx-page min-w-0 flex-1 bg-surface p-4 sm:p-8 md:ml-60">
                    <div className="mx-auto w-full max-w-[820px] space-y-6">
                        {error && <p role="alert" className="font-sans text-body-md text-error">{error} 잠시 후 다시 해 주세요.</p>}

                        {turns.length === 0 && <>
                            <div>
                                <h1 className="font-sans text-headline-lg text-on-surface">계산 훈련</h1>
                                <p className="mt-1 font-sans text-body-md text-on-surface-variant">숫자가 매번 바뀌는 문제를 한 단계씩 정확히 계산해 봐요. 틀린 유형은 그 판에서 한 번 더, 맞힌 유형은 며칠 뒤에 다시 나와요.</p>
                            </div>
                            {!overview && !error && <div className="h-40 rounded-xl bg-surface-container animate-pulse" aria-label="불러오는 중" />}
                            {overview && <>
                                <section className="rounded-2xl border border-info/40 bg-gradient-to-br from-info/20 via-accent/10 to-transparent p-6">
                                    <h2 className="font-sans text-headline-md text-on-surface">{overview.due > 0 ? `오늘 다시 볼 유형 ${overview.due}개` : '골고루 한 판'}</h2>
                                    <p className="mt-1 font-sans text-body-md text-on-surface-variant">세 갈래를 섞어 8문제를 풀어요.</p>
                                    <button onClick={() => start({})} disabled={loading} className={`${PRIMARY} mt-4`}>시작하기</button>
                                </section>
                                {overview.tracks.map((t) => (
                                    <section key={t.key} aria-label={t.title} className="rounded-2xl border border-outline-variant bg-surface-container-low p-5">
                                        <div className="flex flex-wrap items-center gap-3">
                                            <span aria-hidden="true" className="text-[26px] leading-none">{TRACK_ICON[t.key] ?? '🎯'}</span>
                                            <div className="min-w-0 flex-1 basis-[180px]">
                                                <h2 className="font-sans text-headline-md text-on-surface">{t.title}</h2>
                                                <p className="font-sans text-code-sm text-on-surface-variant">{TRACK_DESC[t.key]}</p>
                                            </div>
                                            <button onClick={() => start({ track: t.key })} disabled={loading} className={QUIET}>이것만 8문제</button>
                                        </div>
                                        <ul className="mt-4 grid gap-1 sm:grid-cols-2">
                                            {t.skills.map((s) => {
                                                const st = skillStatus(s)
                                                return (
                                                    <li key={s.key}>
                                                        <button onClick={() => start({ skill: s.key })} disabled={loading} title="이 유형만 5문제 풀기" className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-surface-container-highest transition-colors disabled:opacity-50">
                                                            <span className="min-w-0 flex-1 truncate font-sans text-body-md text-on-surface">{s.title}</span>
                                                            <span className={`shrink-0 font-sans text-code-sm tabular-nums ${TONE[st.tone]}`}>{st.label}</span>
                                                        </button>
                                                    </li>
                                                )
                                            })}
                                        </ul>
                                    </section>
                                ))}
                            </>}
                        </>}

                        {turn && <>
                            <div className="flex items-center gap-3">
                                <div role="progressbar" aria-label="이번 판" aria-valuemin={0} aria-valuemax={turns.length} aria-valuenow={results.length} className="flex flex-1 gap-1">
                                    {turns.map((_, i) => <span key={i} className={`h-2 flex-1 rounded-full ${results[i] === undefined ? (i === index ? 'bg-info/60' : 'bg-surface-container-highest') : results[i] ? 'bg-success' : 'bg-gold'}`} />)}
                                </div>
                                <button onClick={quit} className="shrink-0 rounded-lg px-2 py-1 font-sans text-body-md text-on-surface-variant hover:bg-surface-container-highest hover:text-on-surface">그만하기</button>
                            </div>
                            <section className="space-y-5 rounded-2xl border border-outline-variant bg-surface-container-low p-5 sm:p-7">
                                <h1 className="font-sans text-headline-md text-on-surface">{turn.item.title}{turn.retry && <span className="ml-2 font-sans text-code-sm font-normal text-gold">숫자를 바꿔 한 번 더</span>}</h1>
                                <details key={index} open={turn.item.isNew && !turn.retry} className="rounded-xl bg-info/10 px-4 py-3">
                                    <summary className="cursor-pointer font-sans text-body-md font-semibold text-info">요령</summary>
                                    <p className="mt-2 break-words font-sans text-body-md leading-7 text-on-surface"><RichText text={turn.item.tip} /></p>
                                </details>
                                <QuestionCard key={`q${index}`} question={turn.question} guidedFirst={turn.item.guided || turn.retry} onAnswer={answer} onNext={() => { setIndex(index + 1); window.scrollTo(0, 0) }} last={index === turns.length - 1} />
                                {saveFailed && <p role="alert" className="font-sans text-code-sm text-error">기록을 저장하지 못한 문제가 있어요. 훈련은 계속할 수 있어요.</p>}
                            </section>
                        </>}

                        {finished && (
                            <section className="space-y-4 rounded-2xl border border-success/40 bg-success/10 p-6">
                                <h1 className="font-sans text-headline-lg text-on-surface">한 판 끝!{right > 0 && ` ${right}문제를 한 번에 맞혔어요`}</h1>
                                {missed.length > 0
                                    ? <p className="font-sans text-body-md leading-7 text-on-surface">곧 다시 만날 유형: {missed.join(', ')}</p>
                                    : <p className="font-sans text-body-md text-on-surface">모두 정확히 계산했어요. 잊을 만할 때 다시 나와요.</p>}
                                {saveFailed && <p role="alert" className="font-sans text-code-sm text-error">기록을 저장하지 못한 문제가 있어요.</p>}
                                <div className="flex flex-wrap gap-2">
                                    <button onClick={() => start(scope)} disabled={loading} className={PRIMARY}>한 판 더</button>
                                    <button onClick={quit} disabled={loading} className={QUIET}>목록으로</button>
                                </div>
                            </section>
                        )}
                    </div>
                </main>
            </div>
        </div>
    )
}
