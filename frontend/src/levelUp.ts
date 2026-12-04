// 레벨업 축하 팝업을 언제 띄울지 (docs/specs/spec_level_up_rewards.md). 이 브라우저에 사용자별로 "축하한 레벨"을 기억한다.

export const levelSeenKey = (userId: number) => `etude.levelSeen.${userId}`

/** current: 지금 레벨, seen: 기억한 레벨(없으면 null). remember: 기억할 레벨(바꿀 것이 없으면 null) */
export function levelUpDecision(current: number, seen: number | null): { celebrate: boolean; remember: number | null } {
    if (seen === null) return { celebrate: false, remember: current } // 언제 올랐는지 모르는 레벨은 "방금 올랐다"고 하지 않는다
    if (current > seen) return { celebrate: true, remember: current }
    if (current < seen) return { celebrate: false, remember: current } // 규칙 변경으로 내려감: 다시 오를 때 축하하도록
    return { celebrate: false, remember: null }
}

/** 기억한 레벨. 저장소를 못 쓰면 undefined (그때는 홈에서 띄우지 않는다) */
export function readLevelSeen(userId: number): number | null | undefined {
    try {
        const v = localStorage.getItem(levelSeenKey(userId))
        const n = v === null ? NaN : Number(v)
        return Number.isInteger(n) && n > 0 ? n : null
    } catch { return undefined }
}

export function rememberLevel(userId: number, level: number) {
    try { localStorage.setItem(levelSeenKey(userId), String(level)) } catch { /* 기억하지 못해도 화면은 그대로 쓴다 */ }
}
