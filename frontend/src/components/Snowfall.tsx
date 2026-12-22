import { useSyncExternalStore } from 'react'
import { inSnowSeason, snowEnabled, subscribeSnow, toggleSnow } from '../snow'

/**
 * 크리스마스 기간에 천천히 내리는 눈. 클릭을 막지 않고, 메뉴·위 막대·창보다 뒤에 있다. (값은 고정식이라 다시 그려도 모양이 같다)
 * behind: 문제 풀이 화면용. 부모(relative isolate)를 채우고 글자·카드 뒤로 내린다
 */
export function Snowfall({ behind = false }: { behind?: boolean }) {
    const on = useSyncExternalStore(subscribeSnow, snowEnabled)
    if (!on || !inSnowSeason(new Date())) return null
    return (
        <div className={`pointer-events-none inset-0 overflow-hidden max-[359px]:hidden ${behind ? 'absolute -z-10' : 'fixed z-20'}`} aria-hidden="true" data-snow>
            {Array.from({ length: behind ? 24 : 36 }, (_, i) => {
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

/** 테마 버튼 옆의 눈 켜기·끄기. 눈이 내리지 않는 때(기간 밖, 움직임 줄이기 설정, 위 막대에 자리가 없는 360px 미만 폭)에는 보이지 않는다 */
export function SnowToggle() {
    const on = useSyncExternalStore(subscribeSnow, snowEnabled)
    if (!inSnowSeason(new Date())) return null
    return (
        <button
            onClick={toggleSnow}
            title={on ? '눈 끄기' : '눈 켜기'}
            aria-label={on ? '눈 끄기' : '눈 켜기'}
            className="border border-outline-variant hover:bg-surface-container-high px-2.5 py-1.5 flex items-center transition-colors max-[359px]:hidden motion-reduce:hidden"
        >
            <span className={`material-symbols-outlined text-[20px] ${on ? 'text-sky' : 'text-on-surface-variant'}`}>ac_unit</span>
        </button>
    )
}
