// 하루 한 번 보이는 축하·인사 (docs/specs/spec_daily_streak.md).
// 보였는지는 브라우저 로컬 날짜로 localStorage 에 적는다. 저장이 막혀 있으면 한 번 더 보일 수 있을 뿐이다.

// 같은 브라우저를 여러 계정이 쓸 수 있어 계정마다 따로 적는다
export const greetingDayKey = (userId: number) => `etude.homeGreetingDay.${userId}`
export const firstPassDayKey = (userId: number) => `etude.firstPassDay.${userId}`

// 로컬 날짜 'YYYY-MM-DD'
export function localDay(d: Date): string {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

// completed: 서버 기준 이 계정의 완료 기록이 있는지 판단할 수 (XP 처럼 숨은 세트까지 포함한 값)
// studiedYesterday: 어제 학습했는지. 아니면 쉬는 날로 연속이 이어져도 일수 대신 다시 시작 문구를 보인다
interface HomeInput { today: string; lastShown: string | null; everShown: boolean; completed: number; streak: number; studiedYesterday: boolean }

/** 홈 인사 문구. 오늘 이미 보였으면 null */
export function homeGreetingToast({ today, lastShown, everShown, completed, streak, studiedYesterday }: HomeInput): string | null {
    if (lastShown === today) return null
    if (!everShown && completed === 0) return '환영해요! 첫 문제부터 가볍게 시작해 봐요'
    if (streak > 0 && !studiedYesterday) return '다시 왔네요! 오늘 다시 학습을 시작해요 🔥'
    if (streak > 0) return `다시 왔네요! 🔥 ${streak}일 연속 문제를 풀었어요`
    return '다시 왔네요! 오늘도 한 문제 해 볼까요?'
}

/** 오늘 첫 정답 축하 문구. 오늘 이미 보였으면 null */
export function firstPassToast({ today, lastShown, streak, studiedYesterday }: { today: string; lastShown: string | null; streak: number; studiedYesterday: boolean }): string | null {
    if (lastShown === today) return null
    if (streak > 0 && !studiedYesterday) return streak > 1 ? '🔥 오늘 다시 학습을 시작했어요!' : '🔥 오늘 학습 시작!' // 1이면 처음이거나 쉬다 돌아온 날
    return streak > 0 ? `🔥 오늘도 학습! ${streak}일 연속` : '🔥 오늘도 학습!'
}

export function readDay(key: string): string | null {
    try { return localStorage.getItem(key) } catch { return null }
}

export function markDay(key: string, day: string) {
    try { localStorage.setItem(key, day) } catch { /* 저장이 막혀 있으면 다음에 한 번 더 보일 수 있다 */ }
}
