// 함수 문제의 실행·채점 결과 (docs/specs/spec_code_editor_quests.md). 통과한 테스트는 한 줄, 틀린 테스트는 입력·기대한 값·내 값을 보인다.
import type { CodeTest } from '../api/quest'
import type { CodeExample } from '../types'
import { Values } from './FunctionTask'

const WHY: Record<string, string> = {
    wrong: '값이 달라요', error: '실행 중에 오류가 났어요', missing: 'Solution 클래스의 메서드가 없어요. 처음 코드의 이름을 그대로 두세요', type: '반환한 값을 비교할 수 없어요', skipped: '앞에서 멈춰 돌리지 않았어요',
}

function reason(t: CodeTest): string {
    if (t.why === 'timeout') return `${t.limit ?? 3}초 안에 끝나지 않았어요`
    return WHY[t.why ?? 'wrong'] ?? '통과하지 못했어요'
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
    return (
        <div className="flex flex-col gap-0.5 sm:flex-row sm:gap-3">
            <span className="shrink-0 font-sans text-label-caps leading-6 text-on-surface-variant sm:w-16">{label}</span>
            <div className="min-w-0 flex-1 whitespace-pre-wrap break-words font-mono text-code-sm leading-6 text-on-surface">{children}</div>
        </div>
    )
}

// 채점 결과: 통과하지 못한 테스트를 먼저 보이고, 통과한 것은 접어 둔다
export function GradeResults({ tests }: { tests: CodeTest[] }) {
    const passed = tests.filter((t) => t.ok).length
    return (
        <div className="space-y-2">
            <TestResults tests={tests} show={(t) => !t.ok} />
            {passed > 0 && (
                <details className="px-3">
                    <summary className="cursor-pointer font-sans text-body-md text-on-surface-variant hover:text-on-surface">통과한 테스트 {passed}개</summary>
                    <div className="-mx-3 mt-1.5"><TestResults tests={tests} show={(t) => t.ok} /></div>
                </details>
            )}
        </div>
    )
}

// examples: 예시 실행이면 화면에 이미 있는 예시 값(입력·기대한 값)을 그대로 쓴다
export function TestResults({ tests, examples, show = () => true }: { tests: CodeTest[]; examples?: CodeExample[]; show?: (t: CodeTest) => boolean }) {
    return (
        <ol className="space-y-1.5">
            {tests.map((t, i) => {
                if (!show(t)) return null
                const input = examples?.[i]?.input ?? t.input
                const want = examples?.[i]?.output ?? t.want
                const name = examples ? `예시 ${i + 1}` : t.group === '큰 입력' ? '큰 입력' : `테스트 ${i + 1}`
                const detail = !t.ok && t.why !== 'skipped' && (input || t.err)
                return (
                    <li key={i} className={detail ? 'rounded-lg border border-error/40 bg-error/5 px-3 py-2' : 'px-3'}>
                        <p className="flex flex-wrap items-center gap-x-2 font-sans text-body-md">
                            <span className={`material-symbols-outlined text-[18px] ${t.ok ? 'text-success' : t.why === 'skipped' ? 'text-on-surface-variant' : 'text-error'}`} aria-hidden="true">{t.ok ? 'check_circle' : t.why === 'skipped' ? 'remove' : 'cancel'}</span>
                            <span className="text-on-surface">{name}</span>
                            <span className={t.ok ? 'text-success' : t.why === 'skipped' ? 'text-on-surface-variant' : 'text-error'}>{t.ok ? '통과' : reason(t)}</span>
                            {t.ok && t.ms !== undefined && <span className="font-mono text-code-sm text-on-surface-variant">{t.ms.toFixed(2)}ms</span>}
                        </p>
                        {detail && (
                            <div className="mt-1.5 space-y-1">
                                {input && <Row label="입력"><Values input={input} /></Row>}
                                {input && want !== undefined && <Row label="기대한 값">{want}</Row>}
                                {t.rep !== undefined && <Row label="내 값"><span className="text-error">{t.rep}</span></Row>}
                                {t.err && <Row label="오류"><span className="text-error">{t.err.trimEnd()}</span></Row>}
                            </div>
                        )}
                        {t.out && <div className={detail ? 'mt-1' : 'mt-0.5 pl-6'}><Row label="print">{t.out.trimEnd()}</Row></div>}
                    </li>
                )
            })}
        </ol>
    )
}
