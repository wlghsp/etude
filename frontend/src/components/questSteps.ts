// 문제 진행 칸마다의 상태. 학습자가 "지금 어디고, 어디까지 풀었고, 무엇을 건너뛰었는지" 한눈에 보게 한다.
// done: 푼 문제 · current: 지금 푸는 문제 · currentDone: 푼 문제로 돌아와 보는 중
// skipped: 풀지 않고 떠난 문제 · todo: 아직 열지 않은 문제

export type StepState = 'done' | 'current' | 'currentDone' | 'skipped' | 'todo'

interface Input {
    total: number
    index: number // 지금 문제 (0부터)
    completed: Set<number> // 푼 문제
    left: Set<number> // 한 번 열었다가 다른 문제로 옮겨 간 문제
}

export function questSteps({ total, index, completed, left }: Input): StepState[] {
    return Array.from({ length: total }, (_, i) => {
        if (i === index) return completed.has(i) ? 'currentDone' : 'current'
        if (completed.has(i)) return 'done'
        return left.has(i) ? 'skipped' : 'todo'
    })
}

const STATE_TEXT: Record<StepState, string> = {
    done: '풀었어요',
    current: '지금 푸는 중',
    currentDone: '지금 보는 중 (풀었어요)',
    skipped: '건너뛰었어요',
    todo: '아직 안 풀었어요',
}

export function stepLabel(i: number, state: StepState): string {
    return `${i + 1}번 문제, ${STATE_TEXT[state]}`
}
