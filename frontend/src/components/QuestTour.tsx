import { useEffect, useLayoutEffect, useState } from 'react'
import { tourBox } from '../tourBox'

// 문제 화면 둘러보기: 처음 문제 화면에 들어온 사람에게 한 번만 보여 준다(자주 뜨면 피곤하다). 다시 보려면 문제 패널의 "둘러보기" 버튼을 누른다.
// 화면에서 data-tour="이름" 이 붙은 요소를 차례로 밝게 비추고, 옆에 한 줄 설명을 띄운다. 그 요소가 없는 단계(예: 퀴즈 세트의 터미널)는 건너뛴다.

export const TOUR_DONE_KEY = 'etude.questTourDone'

// quizText: 터미널이 없는 퀴즈(보기 고르기)에서, codeText: 함수 문제(편집기)에서 쓰는 문구. 없으면 text 를 쓴다
interface Step { target: string; title: string; text: string; quizTitle?: string; quizText?: string; codeTitle?: string; codeText?: string }

const STEPS: Step[] = [
    { target: 'task', title: '문제', text: '할 일과 배경이 여기 있어요. 경로·이름 같은 값은 설명에 적힌 그대로 쓰면 돼요.', quizText: '질문과 보기가 여기 있어요. 질문을 읽고 보기를 골라 답해 보세요.', codeText: '구할 것과 예시, 제약 조건이 여기 있어요. 예시마다 붙은 설명을 따라가 보면 문제가 빨리 이해돼요.' },
    { target: 'terminal', title: '터미널', text: '여기에 명령을 직접 쳐요. 문제마다 깨끗한 실습 환경이 새로 준비돼요. 망가뜨려도 괜찮아요.', codeTitle: '코드', codeText: '미리 적어 둔 메서드의 안쪽만 채워요. "코드 실행" 을 누르면 예시로 먼저 돌려 볼 수 있어요.' },
    { target: 'tabs', title: '힌트와 풀이', quizTitle: '힌트', text: '막히면 힌트부터 열어 보세요. 힌트를 보는 것도 실력이에요. 그래도 어려우면 풀이가 있어요.', quizText: '막히면 힌트를 열어 보세요. 힌트를 보는 것도 실력이에요. 답을 맞히면 해설이 나와요.' },
    { target: 'grade', title: '확인', text: '다 했으면 눌러서 확인해요. 틀려도 몇 번이든 다시 할 수 있어요.' },
]

const PAD = 6

// 같은 이름이 여러 곳에 붙을 수 있다 (휴대폰 전환 줄의 터미널 탭과 PC 의 터미널 칸). 지금 보이는 것을 고른다
const visibleTarget = (name: string) => [...document.querySelectorAll(`[data-tour="${name}"]`)].find((el) => el.getClientRects().length > 0) ?? null

export function QuestTour({ open, onClose }: { open: boolean; onClose: () => void }) {
    const steps = open ? STEPS.filter((s) => visibleTarget(s.target)) : []
    const [i, setI] = useState(0)
    const [rect, setRect] = useState<DOMRect | null>(null)
    const step = steps[Math.min(i, steps.length - 1)]
    const isCode = open && document.querySelector('[data-code-grade]') !== null
    const isQuiz = open && !document.querySelector('[data-tour="terminal"]')

    // 단계가 바뀌거나 창 크기가 바뀌면 대상 위치를 다시 잰다
    useLayoutEffect(() => {
        if (!open || !step) return
        const measure = () => setRect(visibleTarget(step.target)?.getBoundingClientRect() ?? null)
        measure()
        window.addEventListener('resize', measure)
        return () => window.removeEventListener('resize', measure)
    }, [open, step])

    useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') finish() }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    })

    function finish() {
        try { localStorage.setItem(TOUR_DONE_KEY, '1') } catch { /* 기억하지 못하면 다음에 한 번 더 보일 수 있다 */ }
        setI(0)
        onClose()
    }

    if (!open || !step || !rect) return null
    const last = i >= steps.length - 1
    // 설명 상자는 대상 아래(모자라면 위)에 두고, 좁은 화면에서는 폭을 줄여 화면 안에 넣는다
    const box = tourBox(rect, window.innerWidth, window.innerHeight)

    return (
        <div className="fixed inset-0 z-[70]" role="dialog" aria-modal="true" aria-label="문제 화면 둘러보기">
            {/* 대상만 밝게 남기고 나머지를 어둡게 덮는다 */}
            <div className="pointer-events-none fixed rounded-xl ring-2 ring-info transition-all duration-200"
                style={{ top: rect.top - PAD, left: rect.left - PAD, width: rect.width + PAD * 2, height: rect.height + PAD * 2, boxShadow: '0 0 0 9999px rgba(0,0,0,0.65)' }} />
            <div className="fixed rounded-2xl border border-outline-variant bg-surface-container-low p-4 shadow-2xl" style={{ top: box.top, left: box.left, width: box.width }}>
                <p className="font-sans text-label-caps text-info">{i + 1} / {steps.length} · {(isQuiz && step.quizTitle) || (isCode && step.codeTitle) || step.title}</p>
                <p className="mt-1 font-sans text-body-md text-on-surface leading-6">{(isQuiz && step.quizText) || (isCode && step.codeText) || step.text}</p>
                <div className="mt-3 flex items-center justify-between">
                    <button onClick={finish} className="font-sans text-label-caps text-on-surface-variant hover:text-on-surface">건너뛰기</button>
                    <div className="flex gap-2">
                        {i > 0 && <button onClick={() => setI(i - 1)} className="rounded-lg border border-outline-variant px-3 py-1.5 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high">이전</button>}
                        <button autoFocus onClick={() => (last ? finish() : setI(i + 1))} className="rounded-lg bg-info px-3 py-1.5 font-sans text-label-caps font-semibold text-white hover:brightness-110">{last ? '시작하기' : '다음'}</button>
                    </div>
                </div>
            </div>
        </div>
    )
}
