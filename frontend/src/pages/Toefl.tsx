import { useEffect, useRef, useState } from 'react'
import { fetchToefl, fetchToeflItem, saveToeflAttempt, type Score, type ToeflItem, type ToeflSection } from '../api/toefl'
import { RichText } from '../components/RichText'
import { SideNav } from '../components/SideNav'
import { TopNav } from '../components/TopNav'
import { Questions, Responses, Sentences, Words } from './toefl/ReadListen'
import { Speaking, Writing } from './toefl/WriteSpeak'
import { PRIMARY, QUIET, type OnDone } from './toefl/useSpeaker'
import { draftKey } from '../toefl'

// 토플 연습: 읽기·듣기·쓰기·말하기. 관리자만 쓴다. docs/specs/spec_toefl.md

interface Props {
    onHome: () => void
    onProgress: () => void
    onLeaderboard: () => void
    onHall: () => void
    onReview: () => void
    onDrill: () => void
    onFeed: () => void
    onAdmin?: () => void
    onLogout: () => void
    onChangePassword: () => void
    userName: string
    userEmail: string
    userRole?: string
}

const ICON: Record<string, string> = { reading: '📖', listening: '🎧', writing: '✍️', speaking: '🎙️' }
const DESC: Record<string, string> = {
    reading: '단어 완성, 생활 글, 학술 지문',
    listening: '알맞은 대답, 대화, 안내 방송, 강의',
    writing: '문장 만들기, 이메일 7분, 토론 글 10분',
    speaking: '듣고 따라 말하기, 45초 인터뷰',
}

function ItemBody({ item, onDone }: { item: ToeflItem; onDone: OnDone }) {
    switch (item.kind) {
        case 'words': return <Words item={item} onDone={onDone} />
        case 'questions': return item.questions[0].say ? <Responses item={item} onDone={onDone} /> : <Questions item={item} onDone={onDone} />
        case 'sentences': return <Sentences item={item} onDone={onDone} />
        case 'writing': return <Writing item={item} onDone={onDone} />
        case 'repeat':
        case 'interview': return <Speaking item={item} onDone={onDone} />
    }
}

const scoreTone = ({ correct, total }: Score) => (correct / total >= 0.8 ? 'text-success' : 'text-gold')

export function Toefl({ onHome, onProgress, onLeaderboard, onHall, onReview, onDrill, onFeed, onAdmin, onLogout, onChangePassword, userName, userEmail, userRole }: Props) {
    const [sections, setSections] = useState<ToeflSection[] | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [item, setItem] = useState<ToeflItem | null>(null)
    const [run, setRun] = useState(0) // 같은 문제를 다시 풀 때 처음부터 새로 그린다
    const [result, setResult] = useState<Score | null>(null)
    const [loading, setLoading] = useState(false)
    const [unsaved, setUnsaved] = useState<{ correct: number; answer?: string } | null>(null) // 저장하지 못한 결과. 다시 저장할 수 있다
    const [saving, setSaving] = useState(false)
    const view = useRef(0) // 화면을 바꿀 때마다 오른다. 앞 화면의 늦은 응답은 버린다
    const resultRef = useRef<HTMLElement>(null)

    const load = () => fetchToefl().then((s) => { setSections(s); setError(null) }).catch((e: Error) => setError(e.message))
    useEffect(() => { void load() }, [])
    useEffect(() => { if (result) resultRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [result])

    const open = async (key: string) => {
        const mine = ++view.current
        setLoading(true)
        setError(null)
        try {
            const next = await fetchToeflItem(key)
            if (mine !== view.current) return
            setItem(next)
            setRun((n) => n + 1)
            setResult(null)
            setUnsaved(null)
            setSaving(false)
            window.scrollTo(0, 0)
        } catch (e) {
            if (mine === view.current) setError((e as Error).message)
        } finally {
            if (mine === view.current) setLoading(false)
        }
    }
    const done: OnDone = async (correct, answer) => {
        if (!item) return
        setResult({ correct, total: item.full })
        const mine = view.current
        setSaving(true)
        try {
            await saveToeflAttempt(item.key, correct, item.full, answer)
            if (answer !== undefined) try { localStorage.removeItem(draftKey(item.key)) } catch { /* 다음에 열면 남아 있을 수 있다 */ }
            if (mine === view.current) setUnsaved(null)
        } catch {
            if (mine === view.current) setUnsaved({ correct, answer })
        }
        if (mine === view.current) setSaving(false)
        void load()
    }
    const list = () => { view.current++; setLoading(false); setItem(null); setResult(null); window.scrollTo(0, 0); void load() }

    const section = item && sections?.find((s) => s.tasks.some((t) => t.items.some((i) => i.key === item.key)))
    return (
        <div className="dark min-h-screen bg-surface flex flex-col">
            <TopNav onHome={onHome} />
            <div className="flex flex-1 pt-14">
                <SideNav activePage="toefl" userName={userName} userEmail={userEmail} userRole={userRole} onHome={onHome} onProgress={onProgress} onLeaderboard={onLeaderboard} onHall={onHall} onReview={onReview} onDrill={onDrill} onFeed={onFeed} onAdmin={onAdmin} onLogout={onLogout} onChangePassword={onChangePassword} />
                <main className="fx-page min-w-0 flex-1 bg-surface p-4 sm:p-8 md:ml-60">
                    <div className="mx-auto w-full max-w-[820px] space-y-6">
                        {error && <p role="alert" className="font-sans text-body-md text-error">{error} 잠시 후 다시 해 주세요.</p>}

                        {!item && <>
                            <div>
                                <h1 className="font-sans text-headline-lg text-on-surface">토플 연습</h1>
                                <p className="mt-1 font-sans text-body-md text-on-surface-variant">2026년 1월에 바뀐 TOEFL iBT 형식이에요. 듣기와 말하기는 이어폰을 끼고 하면 좋아요.</p>
                            </div>
                            {!sections && !error && <div className="h-40 rounded-xl bg-surface-container animate-pulse" aria-label="불러오는 중" />}
                            {sections?.map((s) => {
                                const all = s.tasks.flatMap((t) => t.items)
                                const next = all.find((i) => i.key === s.next)
                                return (
                                    <section key={s.key} aria-label={s.title} className="rounded-2xl border border-outline-variant bg-surface-container-low p-5">
                                        <div className="flex flex-wrap items-center gap-3">
                                            <span aria-hidden="true" className="text-[26px] leading-none">{ICON[s.key]}</span>
                                            <div className="min-w-0 flex-1 basis-[180px]">
                                                <h2 className="font-sans text-headline-md text-on-surface">{s.title} <span className="font-sans text-code-sm font-normal text-on-surface-variant tabular-nums">{all.filter((i) => i.tries > 0).length} / {all.length}</span></h2>
                                                <p className="font-sans text-code-sm text-on-surface-variant">{DESC[s.key]}</p>
                                            </div>
                                            <button onClick={() => open(s.next)} disabled={loading} className={`${PRIMARY} max-w-full`}>{next?.tries ? '약한 것 다시' : '이어서 풀기'}</button>
                                        </div>
                                        <div className="mt-4 space-y-1">
                                            {s.tasks.map((t) => (
                                                <details key={t.key} className="rounded-xl px-3 py-2 open:bg-surface-container">
                                                    <summary className="cursor-pointer font-sans text-body-md font-semibold text-on-surface">{t.title} <span className="ml-1 font-normal text-on-surface-variant tabular-nums">{t.items.filter((i) => i.tries > 0).length}/{t.items.length}</span></summary>
                                                    <ul className="mt-1 grid gap-1 sm:grid-cols-2">
                                                        {t.items.map((i) => (
                                                            <li key={i.key}>
                                                                <button onClick={() => open(i.key)} disabled={loading} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-surface-container-highest transition-colors disabled:opacity-50">
                                                                    <span className="min-w-0 flex-1 truncate font-sans text-body-md text-on-surface">{i.title}</span>
                                                                    <span className={`shrink-0 font-sans text-code-sm tabular-nums ${i.last ? scoreTone(i.last) : 'text-on-surface-variant'}`}>{i.last ? `${i.last.correct}/${i.last.total}` : '새 문제'}</span>
                                                                </button>
                                                            </li>
                                                        ))}
                                                    </ul>
                                                </details>
                                            ))}
                                        </div>
                                    </section>
                                )
                            })}
                        </>}

                        {item && <>
                            <button onClick={list} className="rounded-lg px-2 py-1 font-sans text-body-md text-on-surface-variant hover:bg-surface-container-highest hover:text-on-surface">← 토플 목록</button>
                            <section className="space-y-5 rounded-2xl border border-outline-variant bg-surface-container-low p-4 sm:p-7">
                                <div><p className="font-sans text-code-sm text-info">{section?.title} · {item.task}</p><h1 className="font-sans text-headline-md text-on-surface">{item.title}</h1></div>
                                <details className="rounded-xl bg-info/10 px-4 py-3">
                                    <summary className="cursor-pointer font-sans text-body-md font-semibold text-info">푸는 요령</summary>
                                    <p className="mt-2 break-words font-sans text-body-md leading-7 text-on-surface"><RichText text={item.tip} /></p>
                                </details>
                                <ItemBody key={run} item={item} onDone={done} />
                                {result && <section ref={resultRef} aria-label="결과" className="space-y-4 rounded-2xl border border-success/40 bg-success/10 p-5">
                                    <p role="status" className="font-sans text-headline-md text-on-surface">{['writing', 'repeat', 'interview'].includes(item.kind) ? '스스로 매긴 점수' : '맞은 문제'} <span className={`tabular-nums ${scoreTone(result)}`}>{result.correct} / {result.total}</span></p>
                                    {unsaved && <div className="flex flex-wrap items-center gap-3"><p role="alert" className="font-sans text-body-md text-error">기록을 저장하지 못했어요.{unsaved.answer !== undefined && ' 쓴 글은 이 브라우저에 남아 있어요.'}</p><button onClick={() => done(unsaved.correct, unsaved.answer)} disabled={loading || saving} className={QUIET}>다시 저장하기</button></div>}
                                    <div className="flex flex-wrap gap-2">
                                        {section && section.next !== item.key && <button onClick={() => open(section.next)} disabled={loading || saving} className={PRIMARY}>다음 {section.title}</button>}
                                        <button onClick={() => open(item.key)} disabled={loading || saving} className={QUIET}>다시 풀기</button>
                                        <button onClick={list} className={QUIET}>목록으로</button>
                                    </div>
                                </section>}
                            </section>
                        </>}
                    </div>
                </main>
            </div>
        </div>
    )
}
