import type { DrillItem, DrillQuestion, DrillSkill, DrillStep } from './api/drill'

// 계산 훈련 화면의 규칙 (docs/specs/spec_drill.md). 그리기는 pages/Drill.tsx 가 맡는다.

const SCALE: Record<string, number> = { 만: 1e4, 억: 1e8, 조: 1e12 }

/** '1,200' → 1200, '300만' → 3000000. 숫자가 아니면 null */
export function parseAnswer(text: string): number | null {
    const m = text.replace(/[,\s]/g, '').match(/^(\d+\.?\d*|\.\d+)(만|억|조)?$/)
    return m ? Number(m[1]) * (m[2] ? SCALE[m[2]] : 1) : null
}

const same = (a: number, b: number) => Math.abs(a - b) <= Math.max(1, Math.abs(b)) * 1e-12 // 이진 소수의 찌꺼기만 봐준다
/** 정답과 같아야 맞다. 반올림하는 단계는 반올림하기 전 값을 소수 둘째 자리까지 쓴 것도(반올림이든 버림이든) 받는다 */
export const isRight = (step: DrillStep, value: number) => same(value, step.answer)
    || (step.exact !== null && [Math.round, Math.floor].some((cut) => same(value, cut(step.exact! * 100) / 100)))

/** 답만 쓸 때 보이는 반올림 안내. 딱 떨어지는 답이면 빈 글 */
export const roundingNote = (step: DrillStep) => step.ask.match(/\(([^()]*반올림)\)$/)?.[1] ?? ''

/** 낼 문제 하나. retry 는 이 판에서 틀려 다시 나온 것 */
export interface Turn { item: DrillItem; question: DrillQuestion; retry: boolean }
export const toTurns = (items: DrillItem[]): Turn[] => items.map((item) => ({ item, question: item.question, retry: false }))

/** 틀리면 같은 유형의 다른 문제를 판 끝에 한 번만 더 넣는다 */
export const afterAnswer = (turns: Turn[], index: number, correct: boolean): Turn[] => {
    const t = turns[index]
    return correct || t.retry ? turns : [...turns, { item: t.item, question: t.item.again, retry: true }]
}

/** 트레이닝 세트 화면의 계산 훈련 카드에 붙는 글. due 는 오늘 다시 볼 유형 수(아직 모르면 null) */
export const drillCardLabel = (due: number | null) => due ? `오늘 다시 ${due}` : '짧은 한 판'

export function skillStatus(s: Pick<DrillSkill, 'box' | 'dueInDays'>): { label: string; tone: 'new' | 'due' | 'later' | 'solid' } {
    if (s.box === null || s.dueInDays === null) return { label: '처음', tone: 'new' }
    if (s.dueInDays <= 0) return { label: '오늘 다시', tone: 'due' }
    return { label: `${s.dueInDays}일 뒤`, tone: s.box >= 4 ? 'solid' : 'later' }
}
