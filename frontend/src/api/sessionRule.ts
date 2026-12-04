// 로그인 유지 규칙 (docs/specs/spec_session_expiry.md). 서버 기준(미사용 2시간, 최대 12시간)에 맞춰 화면이 따라간다.
export const IDLE_MS = 2 * 60 * 60 * 1000
export const REFRESH_EVERY_MS = 10 * 60 * 1000

// 토큰의 exp 가 지났는지. 서명은 서버가 검사하므로 여기서는 만료 시각만 읽는다.
export function tokenExpired(t: string, now: number): boolean {
  try {
    const part = t.split('.')[1]
    const json = atob(part.replace(/-/g, '+').replace(/_/g, '/'))
    const exp = JSON.parse(json).exp
    return typeof exp !== 'number' || exp * 1000 <= now
  } catch {
    return true
  }
}

// 최근 2시간 안에 입력이 있었고, 마지막 연장 뒤 10분이 지났을 때만 연장한다.
export function shouldRefresh(s: { now: number; lastActivity: number; lastRefresh: number }): boolean {
  return s.now - s.lastActivity < IDLE_MS && s.now - s.lastRefresh > REFRESH_EVERY_MS
}

// 연장 응답을 어떻게 반영할지. 요청 사이에 로그아웃·재로그인·화면 정리가 있었으면 무시한다 (로그아웃한 토큰을 되살리지 않게).
export function refreshOutcome(s: { sent: string; current: string; cancelled: boolean; result: string | null }): 'set' | 'expire' | 'ignore' {
  if (s.cancelled || s.sent !== s.current) return 'ignore'
  return s.result ? 'set' : 'expire'
}
