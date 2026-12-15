// 코드 편집기 문제의 오른쪽 칸 (docs/specs/spec_code_editor_quests.md): 편집기, 예시로 실행, 채점하기, 처음 코드로, 실행 결과.
// 채점 자체는 문제 칸(QuestPanel)이 한다. 여기 "채점하기"는 onGrade 로 채점을 부탁만 한다.
import { lazy, Suspense, useState } from 'react'
import { saveCode, type CodeRunResult } from '../api/quest'
import { sameOutput } from '../codeDraft'
import { codeRunErrorMessage } from '../codeRunError'

const CodeEditor = lazy(() => import('./CodeEditor'))

interface Props {
    questId: number
    expected: string
    code: string
    onCodeChange: (code: string) => void
    onResetCode: () => void
    containerId: string // 실습 환경이 준비되기 전에는 빈 문자열
    sessionId: string
    onGrade: () => void
    graded: boolean // 이미 통과한 문제면 채점 대신 결과 보기
    fontSize: number
}

function Output({ title, text, tone }: { title: string; text: string; tone?: 'error' }) {
    return (
        <div className="min-w-0 flex-1">
            <p className="mb-1 font-sans text-label-caps text-on-surface-variant">{title}</p>
            <pre className={`max-h-40 overflow-auto rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 font-mono text-code-sm whitespace-pre-wrap break-words ${tone === 'error' ? 'text-error' : 'text-on-surface'}`}>{text || ' '}</pre>
        </div>
    )
}

export function CodePane({ questId, expected, code, onCodeChange, onResetCode, containerId, sessionId, onGrade, graded, fontSize }: Props) {
    const [running, setRunning] = useState(false)
    const [result, setResult] = useState<CodeRunResult | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [confirmReset, setConfirmReset] = useState(false)
    const ready = containerId !== ''

    async function run() {
        if (!ready || running) return
        setRunning(true)
        setError(null)
        try {
            setResult(await saveCode(containerId, questId, sessionId, code, true))
        } catch (e) {
            setResult(null)
            setError(codeRunErrorMessage(e))
        } finally {
            setRunning(false)
        }
    }

    const out = result?.stdout ?? ''
    const verdict = result === null ? null
        : result.timedOut ? { ok: false, text: '5초 안에 끝나지 않았어요' }
        : result.exitCode !== 0 ? { ok: false, text: '실행 중에 오류가 났어요' }
        : sameOutput(out, expected) ? { ok: true, text: '예시와 같아요' } : { ok: false, text: '예시와 달라요' }

    return (
        <div className="flex h-full min-h-0 flex-col">
            <div className="flex-1 min-h-0">
                <Suspense fallback={<p className="p-4 font-sans text-body-md text-on-surface-variant">편집기를 불러오고 있어요…</p>}>
                    <CodeEditor value={code} onChange={onCodeChange} fontSize={fontSize} label="파이썬 코드 편집기" />
                </Suspense>
            </div>
            <div className="shrink-0 border-t border-outline-variant bg-surface">
                {(result || error) && (
                    <div className="max-h-[45vh] overflow-auto px-3 pt-3 space-y-2" role="status" aria-live="polite">
                        {error && <p className="font-sans text-body-md text-error">{error}</p>}
                        {verdict && (
                            <p className={`flex items-center gap-1.5 font-sans text-body-md font-bold ${verdict.ok ? 'text-success' : 'text-warning'}`}>
                                <span className="material-symbols-outlined text-[18px]">{verdict.ok ? 'check_circle' : 'info'}</span>
                                {verdict.text}
                                {result?.ms !== undefined && !result.timedOut && <span className="font-normal text-on-surface-variant">· {result.ms}ms</span>}
                            </p>
                        )}
                        {result && (
                            <div className="flex flex-col gap-2 sm:flex-row">
                                <Output title="내 출력" text={out} />
                                <Output title="예시 출력" text={expected} />
                            </div>
                        )}
                        {result?.stderr && <Output title="오류 메시지" text={result.stderr.slice(-3000)} tone="error" />}
                        {verdict?.ok && <p className="font-sans text-[13px] leading-5 text-on-surface-variant">예시는 맞았어요. 채점은 숨은 입력과 큰 입력으로도 확인해요.</p>}
                    </div>
                )}
                {!result && !error && (
                    <p className="px-3 pt-2 font-sans text-[13px] leading-5 text-on-surface-variant">예시로 실행하면 예시 입력으로 돌려 출력을 비교해 줘요. 입력은 표준 입력(<code className="font-mono">sys.stdin</code>)으로 들어와요.</p>
                )}
                <div className="flex items-center gap-2 p-2">
                    {confirmReset ? (
                        <span className="flex items-center gap-1 font-sans text-label-caps">
                            <span className="text-on-surface-variant">처음 코드로 되돌릴까요?</span>
                            <button onClick={() => { setConfirmReset(false); setResult(null); setError(null); onResetCode() }} className="rounded-md px-2 py-1.5 text-error hover:bg-error/10">되돌리기</button>
                            <button onClick={() => setConfirmReset(false)} className="rounded-md px-2 py-1.5 text-on-surface-variant hover:bg-surface-container-high">취소</button>
                        </span>
                    ) : (
                        <button onClick={() => setConfirmReset(true)} className="rounded-md px-2 py-2 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface" title="처음 받은 코드로 되돌려요">
                            처음 코드로
                        </button>
                    )}
                    <div className="ml-auto flex items-center gap-2">
                        <button
                            onClick={run}
                            disabled={!ready || running}
                            className="flex items-center gap-1 rounded-lg border border-info px-3 py-2 font-sans text-label-caps text-info hover:bg-info/10 disabled:opacity-50"
                        >
                            <span className="material-symbols-outlined text-[18px]">play_arrow</span>
                            {running ? '실행 중…' : ready ? '예시로 실행' : '실행 환경 준비 중'}
                        </button>
                        <button
                            data-code-grade
                            onClick={onGrade}
                            disabled={(!ready && !graded) || running}
                            className="flex items-center gap-1 rounded-lg bg-info px-3 py-2 font-sans text-label-caps text-white hover:brightness-110 disabled:opacity-50"
                        >
                            <span className="material-symbols-outlined text-[18px]">{graded ? 'assignment' : 'check_circle'}</span>
                            {graded ? '결과 보기' : '채점하기'}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
