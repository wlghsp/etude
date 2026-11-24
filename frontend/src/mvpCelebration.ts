import type { Report } from './api/user'

// 주간 MVP 축하는 한 주(월~일)에 한 번만 보여 준다. 로그인할 때마다 뜨면 피곤하다.
// MVP 는 최근 7일 기준이라 날마다 다시 계산되므로, "이번 주에 한 번이라도 MVP 였다면 처음 들어올 때 한 번" 축하한다.

// 그 날이 속한 주의 월요일 날짜(로컬 시간)를 열쇠로 쓴다. 예: '2026-11-23'
export function weekKey(d: Date): string {
  const monday = new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7))
  const mm = String(monday.getMonth() + 1).padStart(2, '0')
  const dd = String(monday.getDate()).padStart(2, '0')
  return `${monday.getFullYear()}-${mm}-${dd}`
}

export function shouldCelebrateMvp(mvp: Report['mvp'], myUserId: number, lastSeenWeek: string | null, now: Date): boolean {
  return mvp !== null && mvp.userId === myUserId && lastSeenWeek !== weekKey(now)
}

export const MVP_SEEN_KEY = 'etude.mvpCelebratedWeek'
