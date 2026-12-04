// 로그인 유지 (docs/specs/spec_session_expiry.md): 쓰는 동안은 토큰을 연장하고, 만료되면 열린 화면도 로그인 화면으로 보낸다.
import { useEffect, useRef } from 'react'
import { refreshTokenApi, token } from './api/auth'
import { refreshOutcome, shouldRefresh, tokenExpired } from './api/sessionRule'

export function useSessionKeepAlive(loggedIn: boolean, onExpired: () => void) {
  const onExpiredRef = useRef(onExpired)
  useEffect(() => { onExpiredRef.current = onExpired })

  useEffect(() => {
    if (!loggedIn) return
    let lastActivity = Date.now()
    let lastRefresh = 0 // 첫 입력에서 바로 연장한다 (새로고침 직후 남은 시간이 짧을 수 있다)
    let refreshing = false
    let cancelled = false

    const expireIfNeeded = () => {
      if (tokenExpired(token.get(), Date.now())) { onExpiredRef.current(); return true }
      return false
    }
    const maybeRefresh = () => {
      if (refreshing || expireIfNeeded()) return
      if (!shouldRefresh({ now: Date.now(), lastActivity, lastRefresh })) return
      refreshing = true
      lastRefresh = Date.now()
      const sent = token.get()
      refreshTokenApi()
        .then((t) => {
          const outcome = refreshOutcome({ sent, current: token.get(), cancelled, result: t })
          if (outcome === 'set' && t) token.set(t)
          else if (outcome === 'expire') onExpiredRef.current()
        })
        .catch(() => { /* 네트워크·서버 오류는 다음 입력 때 다시 연장한다 */ })
        .finally(() => { refreshing = false })
    }
    const onActivity = () => { lastActivity = Date.now(); maybeRefresh() }
    const onVisible = () => { if (document.visibilityState === 'visible') expireIfNeeded() }

    const events = ['keydown', 'pointerdown', 'touchstart'] as const
    events.forEach((e) => window.addEventListener(e, onActivity, { capture: true, passive: true }))
    document.addEventListener('visibilitychange', onVisible)
    const timer = window.setInterval(expireIfNeeded, 60 * 1000)
    return () => {
      cancelled = true
      events.forEach((e) => window.removeEventListener(e, onActivity, { capture: true }))
      document.removeEventListener('visibilitychange', onVisible)
      window.clearInterval(timer)
    }
  }, [loggedIn])
}
