import { useEffect, useRef } from 'react'

// 화면 위쪽에 잠깐 보였다 사라지는 알림 (하루 한 번 축하·인사, docs/specs/spec_daily_streak.md). 누르거나 Esc 로 바로 닫힌다.
export function DailyToast({ message, onClose }: { message: string | null; onClose: () => void }) {
    // 부모가 다시 그려져 onClose 가 새 함수가 돼도 닫히는 시점은 처음 보인 때부터 2.8초로 그대로 둔다
    const close = useRef(onClose)
    useEffect(() => { close.current = onClose })
    useEffect(() => {
        if (!message) return
        const timer = window.setTimeout(() => close.current(), 2800)
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close.current() }
        window.addEventListener('keydown', onKey)
        return () => { window.clearTimeout(timer); window.removeEventListener('keydown', onKey) }
    }, [message])

    return (
        <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-0 top-4 z-[70] flex justify-center px-4">
            {message && (
                <button
                    onClick={onClose}
                    className="fx-toast pointer-events-auto rounded-full border border-gold/50 bg-surface-container-high px-5 py-2.5 font-sans text-body-md font-bold text-on-surface shadow-xl"
                >{message}</button>
            )}
        </div>
    )
}
