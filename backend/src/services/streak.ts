// 연속 학습일 계산 (명예의 전당·소식 축하가 함께 쓴다)

export const toUtc = (day: string) => { const [y, m, d] = day.split('-').map(Number); return Date.UTC(y!, m! - 1, d!) }
export const DAY_MS = 24 * 60 * 60 * 1000
export const toDay = (ms: number) => new Date(ms).toISOString().slice(0, 10)

export const REST_EVERY = 7 // 쉬는 날을 다시 쓰려면 그사이 공부한 날이 이만큼 있어야 한다

/** 오늘(없으면 어제)까지 이어진 공부한 날 수.
 *  하루만 빠진 날은 앞뒤로 공부했으면 "쉬는 날"로 넘어가 이어진다(세지는 않는다). 쉬는 날은 7일에 한 번까지, 이틀 연달아 빠지면 끊긴다.
 *  쉬는 날을 쓸 수 있는지는 날짜 순서대로 따진다 (뒤에서부터 따지면 7일 조건이 어긋난다). docs/specs/spec_motivation_round1.md */
export function streakFromDays(days: Set<string>, today: string): number {
    const end = toUtc(today)
    const list = [...days].map(toUtc).filter((t) => t <= end).sort((a, b) => a - b)
    let streak = 0
    let sinceRest = Infinity // 마지막 쉬는 날 이후 공부한 날 수 (아직 안 썼으면 무한)
    let last: number | null = null
    for (const t of list) {
        const gap = last === null ? Infinity : Math.round((t - last) / DAY_MS) - 1
        if (gap === 0) { streak++; sinceRest++ }
        else if (gap === 1 && sinceRest >= REST_EVERY) { streak++; sinceRest = 1 }
        else { streak = 1; sinceRest++ } // 연속이 끊겨도 쉬는 날 제한은 이어진다 (끊었다 바로 또 쉬지 못하게)
        last = t
    }
    if (last === null) return 0
    const away = Math.round((end - last) / DAY_MS)
    if (away <= 1) return streak // 오늘 또는 어제까지 공부했다
    if (away === 2 && sinceRest >= REST_EVERY) return streak // 어제가 비었지만 쉬는 날로 넘어갈 수 있다 (오늘 하면 이어진다)
    return 0
}
