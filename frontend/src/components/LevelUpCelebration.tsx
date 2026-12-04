import { useEffect } from 'react'
import { Celebration } from './Celebration'
import { useModalLock } from './useModalLock'
import { stageOf } from '../characters'
import type { LevelInfo } from '../api/user'

interface Props {
    level: LevelInfo | null // null 이면 닫힘
    prevLevel?: number // 알면 캐릭터 성장 줄을 보인다
    confetti?: boolean // 뒤 화면이 이미 꽃가루를 뿌리면 false
    onClose: () => void
}

// 레벨이 오르면 띄우는 축하 창. 언제 띄울지는 levelUp.ts 가 정한다 (docs/specs/spec_level_up_rewards.md)
export function LevelUpCelebration({ level, prevLevel, confetti = true, onClose }: Props) {
    const open = level !== null
    useModalLock(open)
    useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    }, [open, onClose])

    if (!level) return null
    const stage = stageOf(level.level)
    const grew = prevLevel !== undefined && stageOf(prevLevel).name !== stage.name
    const left = level.need - level.into
    return (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/70" role="dialog" aria-modal="true" aria-label="레벨 업 축하" onClick={onClose}>
            {confetti && <Celebration />}
            <div className="fx-modal relative rounded-3xl border border-gold/50 bg-surface-container-low bg-gradient-to-b from-gold/15 to-transparent to-60% shadow-2xl w-full max-w-[420px] p-7 text-center" onClick={(e) => e.stopPropagation()}>
                <p className="fx-bounce text-[64px] leading-none" role="img" aria-label={stage.name}>{stage.body}</p>
                <p className="mt-3 font-sans text-label-caps text-gold">🎉 레벨 업!</p>
                <h2 className="mt-1 font-sans text-headline-md font-extrabold text-gold">Lv.{level.level} {level.title}</h2>
                <p className="mt-2 font-sans text-body-md text-on-surface">칭호 <b>'{level.title}'</b>을(를) 달았어요.</p>
                {grew && <p className="mt-1 font-sans text-body-md text-on-surface-variant">{stageOf(prevLevel!).name} → <b className="text-gold">{stage.name}</b>(으)로 성장했어요!</p>}
                <p className="mt-3 rounded-lg bg-gold/10 px-3 py-2 font-sans text-code-sm text-on-surface-variant">
                    {level.nextTitle ? <>다음 칭호 <b className="text-on-surface">'{level.nextTitle}'</b>까지 <span className="tabular-nums">{left}</span> XP</> : '최고 칭호예요! 👑'}
                </p>
                <button autoFocus onClick={onClose} className="mt-5 rounded-xl bg-gold px-6 py-2 font-sans text-body-md font-bold text-surface-container-low hover:brightness-110 active:scale-[0.98] transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold/60 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-container-low">좋아요!</button>
            </div>
        </div>
    )
}
