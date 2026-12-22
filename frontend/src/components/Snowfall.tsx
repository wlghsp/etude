import { useSyncExternalStore } from 'react'
import { inSnowSeason, snowEnabled, subscribeSnow, toggleSnow } from '../snow'

const COUNT = 36

/** 크리스마스 기간에 화면 위로 천천히 내리는 눈. 클릭을 막지 않고, 메뉴·위 막대·창보다 뒤에 있다. (값은 고정식이라 다시 그려도 모양이 같다) */
export function Snowfall() {
    const on = useSyncExternalStore(subscribeSnow, snowEnabled)
    if (!on || !inSnowSeason(new Date())) return null
    return (
        <div className="pointer-events-none fixed inset-0 z-20 overflow-hidden" aria-hidden="true" data-snow>
            {Array.from({ length: COUNT }, (_, i) => {
                const flake = i % 3 === 0 // 셋 중 하나는 결정 모양, 나머지는 작은 알갱이
                const seconds = 14 + ((i * 5) % 12)
                return (
                    <span
                        key={i}
                        // 휴대폰 폭에서는 절반만 내린다
                        className={`fx-snow ${flake ? 'fx-snow-flake' : 'fx-snow-dot'} ${i % 2 ? 'max-md:hidden' : ''}`}
                        style={{
                            '--x': `${(i * 37 + 5) % 100}%`,
                            '--s': `${(flake ? 13 : 4) + (i % 4) * 1.5}px`,
                            '--o': 0.35 + (i % 3) * 0.15,
                            '--t': `${seconds}s`,
                            '--d': `-${(i * 7) % seconds}s`, // 처음부터 화면에 고루 퍼져 있게 한다
                            '--dx': `${((i * 29) % 100) - 50}px`,
                        } as React.CSSProperties}
                    >
                        {flake && '\u2744\uFE0E'}
                    </span>
                )
            })}
        </div>
    )
}

/** 옆 메뉴의 눈 켜기·끄기. 눈이 내리지 않는 때(기간 밖, 움직임 줄이기 설정)에는 보이지 않는다 */
export function SnowToggle() {
    const on = useSyncExternalStore(subscribeSnow, snowEnabled)
    if (!inSnowSeason(new Date())) return null
    return (
        <button onClick={toggleSnow} className="mx-1 flex w-[calc(100%-0.5rem)] items-center gap-3 rounded-xl px-4 py-2.5 text-on-surface-variant hover:bg-surface-container-highest hover:text-on-surface transition-colors motion-reduce:hidden">
            <span className="material-symbols-outlined text-[22px]">ac_unit</span>
            <span className="font-sans text-body-md">{on ? '눈 끄기' : '눈 켜기'}</span>
        </button>
    )
}
