// 순서 맞추기: 놓은 카드 두 장의 자리를 맞바꾼다. 바꿀 수 없으면 null (같은 자리·빈 자리·범위 밖)
export function swapSlots(value: number[], a: number, b: number): number[] | null {
    if (a === b || a < 0 || b < 0 || a >= value.length || b >= value.length) return null
    const next = [...value]
    ;[next[a], next[b]] = [next[b]!, next[a]!]
    return next
}
