// 함수 문제의 오른쪽 칸 (docs/specs/spec_code_editor_quests.md): 편집기, 결과, 처음 코드로·코드 실행·제출.
// 채점 자체는 문제 칸(QuestPanel)이 하고 결과를 resultRef 칸에 그린다. 여기 "제출"은 onGrade 로 채점을 부탁만 한다.
import { lazy, Suspense, useState } from 'react'
import { saveCode, type CodeTest } from '../api/quest'
import { codeRunErrorMessage } from '../codeRunError'
import type { CodeExample } from '../types'
import { TestResults } from './TestResults'

const CodeEditor = lazy(() => import('./CodeEditor'))

interface Props {
    questId: number
    examples: CodeExample[]
    code: string
    onCodeChange: (code: string) => void
    onResetCode: () => void
    containerId: string // 실행 환경이 준비되기 전에는 빈 문자열
    lost: boolean // 실행 환경 연결이 끊겼는지
    onReconnect: () => void
    sessionId: string
    onGrade: () => void
    grading: boolean
    closed: boolean // 완료 화면이 떠 있는지 (채점할 문제 칸이 없어 제출을 잠근다)
    resultRef: (el: HTMLDivElement | null) => void // 채점 결과가 그려질 칸
    fontSize: number
}

export function CodePane({ questId, examples, code, onCodeChange, onResetCode, containerId, lost, onReconnect, sessionId, onGrade, grading, closed, resultRef, fontSize }: Props) {
    const [running, setRunning] = useState(false)
    const [tests, setTests] = useState<CodeTest[] | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [view, setView] = useState<'run' | 'grade'>('grade') // 아래 칸에 보일 것: 예시 실행 결과 | 채점 결과
    const [confirmReset, setConfirmReset] = useState(false)
    const ready = containerId !== ''
    const busy = running || grading

    async function run() {
        if (!ready || busy) return
        setRunning(true)
        setView('run')
        setTests(null)
        setError(null)
        try {
            setTests((await saveCode(containerId, questId, sessionId, code, true)).tests ?? [])
        } catch (e) {
            setError(codeRunErrorMessage(e))
        } finally {
            setRunning(false)
        }
    }

    return (
        <div className="flex h-full min-h-0 flex-col">
            <div className="min-h-[9rem] flex-1">
                <Suspense fallback={<p className="p-4 font-sans text-body-md text-on-surface-variant">편집기를 불러오고 있어요…</p>}>
                    <CodeEditor value={code} onChange={onCodeChange} fontSize={fontSize} label="파이썬 코드 편집기" />
                </Suspense>
            </div>
            <div className="max-h-[50%] shrink-0 overflow-auto border-t border-outline-variant bg-surface empty:hidden" role="status" aria-live="polite">
                {busy && <p className="px-4 py-3 font-sans text-body-md text-on-surface-variant">{running ? '예시로 실행하고 있어요…' : '채점하고 있어요…'}</p>}
                {!busy && view === 'run' && (error
                    ? <p className="px-4 py-3 font-sans text-body-md text-error">{error}</p>
                    : tests && <div className="py-3 pr-2 pl-1"><TestResults tests={tests} examples={examples} /></div>)}
                <div ref={resultRef} className={busy || view === 'run' ? 'hidden' : 'p-3 empty:hidden'} />
            </div>
            {lost && (
                <p className="flex shrink-0 items-center gap-2 border-t border-outline-variant bg-warning/10 px-4 py-2 font-sans text-body-md text-on-surface">
                    실행 환경 연결이 끊겼어요. 코드는 그대로 있어요.
                    <button onClick={onReconnect} className="rounded-md px-2 py-0.5 font-bold text-info hover:bg-info/10">다시 연결</button>
                </p>
            )}
            <div className="flex shrink-0 items-center gap-2 border-t border-outline-variant bg-surface p-2">
                {confirmReset ? (
                    <span className="flex items-center gap-1 font-sans text-label-caps">
                        <span className="text-on-surface-variant">쓴 코드를 지울까요?</span>
                        <button onClick={() => { setConfirmReset(false); setTests(null); setError(null); onResetCode() }} className="rounded-md px-2 py-1.5 text-error hover:bg-error/10">지우기</button>
                        <button onClick={() => setConfirmReset(false)} className="rounded-md px-2 py-1.5 text-on-surface-variant hover:bg-surface-container-high">취소</button>
                    </span>
                ) : (
                    <button onClick={() => setConfirmReset(true)} className="rounded-md px-2 py-2 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface">처음 코드로</button>
                )}
                <div className="ml-auto flex items-center gap-2">
                    {!ready && !lost && <span className="font-sans text-code-sm text-on-surface-variant max-sm:hidden">실행 환경 준비 중…</span>}
                    <button onClick={() => { void run() }} disabled={!ready || busy} className="rounded-lg border border-info px-4 py-2 font-sans text-label-caps text-info hover:bg-info/10 disabled:opacity-50">코드 실행</button>
                    <button
                        data-code-grade
                        data-tour="grade"
                        onClick={() => { setView('grade'); onGrade() }}
                        disabled={!ready || busy || closed}
                        className="rounded-lg bg-info px-4 py-2 font-sans text-label-caps text-white hover:brightness-110 disabled:opacity-50"
                    >제출</button>
                </div>
            </div>
        </div>
    )
}
