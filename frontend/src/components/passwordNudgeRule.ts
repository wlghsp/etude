// 비밀번호 안내 띠를 다시 띄울지 정하는 규칙 (2026-12-01). 강제하지 않는다.
// "나중에"는 이 브라우저(localStorage)에서 7일 숨긴다. 다른 PC·브라우저에서는 한 번 더 보인다.
// "이대로 쓸게요"는 계정에 저장한다(2026-12-02, docs/specs/spec_password_nudge_keep.md).
// 브라우저의 KEEP 은 서버 저장 전에 남은 값이거나 저장이 실패한 값이라, 서버로 옮긴 뒤 지운다.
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

interface NudgeState { changed: boolean; kept: boolean; guest: boolean; stored: string | null; now: number }

// 안내 띠를 띄울지: 손님 계정이 아니고(바꿀 수 없다), 안 바꿨고, 계정에 "이대로 쓸게요"가 없고, 브라우저에서 숨기지 않았을 때
export const showNudge = ({ changed, kept, guest, stored, now }: NudgeState) => !guest && !changed && !kept && !nudgeHidden(stored, now)

// 브라우저에만 남은 "이대로 쓸게요"를 계정으로 옮겨야 하는지
export const needsKeepSync = (stored: string | null, kept: boolean) => stored === KEEP && !kept
