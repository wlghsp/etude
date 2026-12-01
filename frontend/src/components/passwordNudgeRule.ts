// 비밀번호 안내 띠를 다시 띄울지 정하는 규칙 (2026-12-01). 강제하지 않는다.
// "나중에"는 이 브라우저에서 7일 숨기고, "이대로 쓸게요"는 이 브라우저에서 계속 숨긴다.
// 기억은 브라우저(localStorage)에만 둬서 다른 PC·브라우저에서는 한 번 더 보인다.
export const NUDGE_KEY = 'etude.password-nudge'
export const KEEP = 'keep'
const LATER_MS = 7 * 24 * 60 * 60 * 1000

// 저장값: KEEP 이거나 다시 띄울 시각(밀리초 숫자 문자열)
export function nudgeHidden(stored: string | null, now: number): boolean {
    if (stored === KEEP) return true
    const until = Number(stored)
    return stored !== null && Number.isFinite(until) && now < until
}

export const laterValue = (now: number) => String(now + LATER_MS)
