// 화면 테마 (밝게 / 어둡게). 기본은 밝게(2026-12-01 사용자 결정), 어둡게는 고를 수 있다. 선택은 이 브라우저에 저장한다. 색 값은 index.css 의 --c-* 변수.
// 첫 화면이 번쩍이지 않게 index.html 이 그리기 전에 같은 키를 읽어 data-theme 을 먼저 붙인다.
export type Theme = 'dark' | 'light'

const KEY = 'etude.theme'
const EVENT = 'etude-theme'

export function currentTheme(): Theme {
    try { return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light' } catch { return 'light' }
}

export function applyTheme(t: Theme) {
    if (t === 'light') document.documentElement.dataset.theme = 'light'
    else delete document.documentElement.dataset.theme
}

export function toggleTheme(): Theme {
    const next: Theme = currentTheme() === 'light' ? 'dark' : 'light'
    try { localStorage.setItem(KEY, next) } catch { /* 저장 못 해도 이번 화면에서는 바뀐다 */ }
    applyTheme(next)
    window.dispatchEvent(new Event(EVENT))
    return next
}

/** 같은 탭과 다른 탭의 변경을 모두 듣는다 */
export function subscribeTheme(cb: () => void): () => void {
    const onStorage = (e: StorageEvent) => { if (e.key === KEY) { applyTheme(currentTheme()); cb() } }
    window.addEventListener(EVENT, cb)
    window.addEventListener('storage', onStorage)
    return () => { window.removeEventListener(EVENT, cb); window.removeEventListener('storage', onStorage) }
}

/** 터미널(xterm) 색. 어두운 테마는 화면과 같은 짙은 회색 바탕, 밝은 테마는 흰 바탕에서 읽히게 진하게 고른 색 */
export function xtermTheme(t: Theme) {
    if (t === 'dark') return { background: '#1f2126', foreground: '#e3e4e8', cursor: '#e3e4e8' }
    return {
        background: '#f7f7f8', foreground: '#1f2328', cursor: '#1f2328', cursorAccent: '#f7f7f8', selectionBackground: '#b6d6fd',
        black: '#24292f', red: '#cf222e', green: '#116329', yellow: '#7d4e00', blue: '#0550ae', magenta: '#8250df', cyan: '#1b7c83', white: '#6e7781',
        brightBlack: '#57606a', brightRed: '#a40e26', brightGreen: '#1a7f37', brightYellow: '#633c01', brightBlue: '#218bff', brightMagenta: '#a475f9', brightCyan: '#3192aa', brightWhite: '#8c959f',
    }
}
