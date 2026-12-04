import { useEffect } from 'react'
import { Celebration } from './Celebration'
import { useModalLock } from './useModalLock'

interface Props {
    open: boolean
    userName: string
    weekXp: number
    weekCount: number
    streak: number
    onClose: () => void
    onHall: () => void
}

// 주간 MVP 가 된 사람이 홈에 들어왔을 때 한 주에 한 번 보여 주는 축하 창 (보여 줄지는 mvpCelebration.ts 가 정한다)
export function MvpCelebration({ open, userName, weekXp, weekCount, streak, onClose, onHall }: Props) {
    useModalLock(open)
    useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    }, [open, onClose])

    if (!open) return null
    return (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/70" role="dialog" aria-modal="true" aria-label="주간 MVP 축하" onClick={onClose}>
            <Celebration />
            <div className="fx-modal relative rounded-3xl border border-gold/50 bg-surface-container-low bg-gradient-to-b from-gold/15 to-transparent to-60% shadow-2xl w-full max-w-[420px] p-7 text-center" onClick={(e) => e.stopPropagation()}>
                <p className="text-[56px] leading-none">🏆</p>
                <h2 className="mt-3 font-sans text-headline-md font-extrabold text-gold">이번 주 MVP 예요!</h2>
                <p className="mt-2 font-sans text-body-md text-on-surface">{userName}님, 최근 7일 동안 {weekXp} XP를 얻었어요 · 세트 {weekCount}개{streak > 0 ? ` · 🔥 ${streak}일 연속` : ''}.</p>
                <p className="mt-1 font-sans text-body-md text-on-surface-variant">꾸준함이 실력이 됩니다. 이 기세 그대로 가 봐요!</p>
                <div className="mt-5 flex justify-center gap-2">
                    <button autoFocus onClick={onClose} className="rounded-xl bg-gold px-5 py-2 font-sans text-body-md font-bold text-surface-container-low hover:brightness-110 active:scale-[0.98] transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold/60 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-container-low">고마워요!</button>
                    <button onClick={() => { onClose(); onHall() }} className="rounded-xl border border-outline-variant px-4 py-2 font-sans text-body-md text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors">명예의 전당 보기</button>
                </div>
            </div>
        </div>
    )
}
