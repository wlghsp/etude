// 크리스마스 눈 효과. 해마다 12월 20일~31일(브라우저 로컬 날짜)에만 보인다.
// 기본은 켜져 있고, 위 막대의 테마 버튼 옆 눈송이 버튼으로 끈다 (선택은 이 브라우저에 저장).
const KEY = 'etude.snow'
const EVENT = 'etude-snow'

export function inSnowSeason(now: Date): boolean {
    return now.getMonth() === 11 && now.getDate() >= 20
}

export function snowEnabled(): boolean {
    try { return localStorage.getItem(KEY) !== 'off' } catch { return true }
}

export function toggleSnow() {
    try { localStorage.setItem(KEY, snowEnabled() ? 'off' : 'on') } catch { /* 저장 실패는 무시 */ }
    window.dispatchEvent(new Event(EVENT))
}

/** 같은 탭과 다른 탭의 변경을 모두 듣는다 */
export function subscribeSnow(cb: () => void): () => void {
    const onStorage = (e: StorageEvent) => { if (e.key === KEY) cb() }
    window.addEventListener(EVENT, cb)
    window.addEventListener('storage', onStorage)
    return () => { window.removeEventListener(EVENT, cb); window.removeEventListener('storage', onStorage) }
}
