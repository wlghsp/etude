// 정답을 맞힌 순간에 더 축하할 일이 있는지 정한다 (단계 완료, 연속 정답). 세트 완료 축하는 결과 화면(SetComplete)이 맡는다.

export const STEP_SIZE = 10 // 한 단계의 문제 수. 문제가 이보다 많은 세트만 단계로 나눈다.
const COMBO_MARKS = [3, 5, 10]

interface Input {
    index: number // 방금 맞힌 문제 (0부터)
    total: number
    completedBefore: Set<number> // 이번 정답 전에 끝낸 문제들
    attempts: number // 이번 문제에서 맞히기까지 시도한 횟수
    comboBefore: number // 이번 정답 전까지 한 번에 맞힌 연속 수
}

export function gradeMilestones({ index, total, completedBefore, attempts, comboBefore }: Input): { stepDone: number | null; combo: number | null } {
    const after = new Set(completedBefore).add(index)
    const step = Math.floor(index / STEP_SIZE)
    const first = step * STEP_SIZE
    const last = Math.min(total, first + STEP_SIZE)
    const stepFull = (s: Set<number>) => Array.from({ length: last - first }, (_, i) => first + i).every((i) => s.has(i))
    const stepDone = total > STEP_SIZE && after.size < total && stepFull(after) && !stepFull(completedBefore) ? step + 1 : null

    const combo = attempts === 1 ? comboBefore + 1 : 0
    const comboMark = COMBO_MARKS.includes(combo) || (combo > 10 && combo % 10 === 0) ? combo : null
    return { stepDone, combo: comboMark }
}
