// 세트의 "이걸 배우면" 한 줄을 어디서 보일지 (docs/specs/spec_set_use_case.md). 문구가 없는 세트는 어디에도 보이지 않는다.
function text(useCase: string | null | undefined): string | null {
    return useCase && useCase.trim() ? useCase : null
}

/** 세트를 고르는 곳(홈의 다음 세트, 세트 길의 카드). 문구가 없으면 세트 설명의 첫 문장 */
export function learnLineAtPick(useCase: string | null | undefined, description: string): string {
    return text(useCase) ?? description.split(/(?<=[.。])\s/)[0]!
}

/** 세트 완료 화면. 모든 문제를 끝냈을 때만 */
export function learnLineAtDone(useCase: string | null | undefined, allDone: boolean): string | null {
    return allDone ? text(useCase) : null
}

/** 세트 목록에서 세트 번호별 문구. 목록이 아니면 null (못 읽음) */
export function learnLineMap(sets: unknown): Map<number, string | null> | null {
    if (!Array.isArray(sets)) return null
    return new Map(sets.map((s: { id: number; use_case?: string | null }) => [s.id, s.use_case ?? null]))
}
