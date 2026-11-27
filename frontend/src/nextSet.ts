// 다음 추천 세트와 단원 완료 판정 (docs/specs/spec_advanced_sets.md). 홈과 세트 완료 화면이 함께 쓴다.

export interface PathSet { id: number; is_advanced?: boolean }

/** 방금 끝낸 세트(lastSetId) 다음부터 찾고, 없으면 처음부터 찾는다. 심화가 아닌 세트를 먼저 고르고, 다 끝냈으면 심화 세트를 고른다. */
export function pickNext<T extends PathSet>(list: T[], isDone: (id: number) => boolean, lastSetId: number | null): T | undefined {
    const after = lastSetId != null ? list.findIndex((s) => s.id === lastSetId) : -1
    const find = (ok: (s: T) => boolean) => list.slice(after + 1).find(ok) ?? list.find(ok)
    return find((s) => !isDone(s.id) && !s.is_advanced) ?? find((s) => !isDone(s.id))
}

/** 단원 완료: 심화가 아닌 세트를 모두 끝냈는가. 심화만 있는 단원은 모두 끝내야 한다. */
export function unitComplete(sets: PathSet[], isDone: (id: number) => boolean): boolean {
    if (sets.length === 0) return false
    const core = sets.filter((s) => !s.is_advanced)
    return (core.length > 0 ? core : sets).every((s) => isDone(s.id))
}
