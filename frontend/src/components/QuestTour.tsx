import { useEffect, useLayoutEffect, useState } from 'react'

// 문제 화면 둘러보기: 처음 문제 화면에 들어온 사람에게 한 번만 보여 준다(자주 뜨면 피곤하다). 다시 보려면 문제 패널의 "둘러보기" 버튼을 누른다.
// 화면에서 data-tour="이름" 이 붙은 요소를 차례로 밝게 비추고, 옆에 한 줄 설명을 띄운다. 그 요소가 없는 단계(예: 퀴즈 세트의 터미널)는 건너뛴다.

export const TOUR_DONE_KEY = 'etude.questTourDone'

interface Step { target: string; title: string; text: string }

const STEPS: Step[] = [
    { target: 'task', title: '문제', text: '할 일과 배경이 여기 있어요. 경로·이름 같은 값은 설명에 적힌 그대로 쓰면 돼요.' },
    { target: 'terminal', title: '터미널', text: '여기에 명령을 직접 쳐요. 문제마다 깨끗한 실습 환경이 새로 준비돼요. 망가뜨려도 괜찮아요.' },
    { target: 'tabs', title: '힌트와 풀이', text: '막히면 힌트부터 열어 보세요. 힌트를 보는 것도 실력이에요. 그래도 어려우면 풀이가 있어요.' },
    { target: 'grade', title: '확인', text: '다 했으면 눌러서 확인해요. 틀려도 몇 번이든 다시 할 수 있어요.' },
]

const PAD = 6

export function QuestTour({ open, onClose }: { open: boolean; onClose: () => void }) {
    const steps = open ? STEPS.filter((s) => document.querySelector(`[data-tour="${s.target}"]`)) : []
    const [i, setI] = useState(0)
    const [rect, setRect] = useState<DOMRect | null>(null)
    const step = steps[Math.min(i, steps.length - 1)]

    // 단계가 바뀌거나 창 크기가 바뀌면 대상 위치를 다시 잰다
    useLayoutEffect(() => {
        if (!open || !step) return
        const measure = () => setRect(document.querySelector(`[data-tour="${step.target}"]`)?.getBoundingClientRect() ?? null)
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
    // 설명 상자는 대상 아래에 두고, 아래 공간이 모자라면 위에 둔다
    const below = rect.bottom + 180 < window.innerHeight
    const boxTop = below ? rect.bottom + PAD + 10 : Math.max(8, rect.top - PAD - 10 - 160)
    const boxLeft = Math.min(Math.max(8, rect.left), window.innerWidth - 328)

    return (
        <div className="fixed inset-0 z-[70]" role="dialog" aria-modal="true" aria-label="문제 화면 둘러보기">
            {/* 대상만 밝게 남기고 나머지를 어둡게 덮는다 */}
            <div className="pointer-events-none fixed rounded-xl ring-2 ring-info transition-all duration-200"
                style={{ top: rect.top - PAD, left: rect.left - PAD, width: rect.width + PAD * 2, height: rect.height + PAD * 2, boxShadow: '0 0 0 9999px rgba(0,0,0,0.65)' }} />
            <div className="fixed w-[320px] rounded-2xl border border-outline-variant bg-surface-container-low p-4 shadow-2xl" style={{ top: boxTop, left: boxLeft }}>
                <p className="font-sans text-label-caps text-info">{i + 1} / {steps.length} · {step.title}</p>
                <p className="mt-1 font-sans text-body-md text-on-surface leading-6">{step.text}</p>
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
