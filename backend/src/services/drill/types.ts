// 계산 훈련의 문제 모양과 생성기가 함께 쓰는 도구. docs/specs/spec_drill.md

/** 계산 한 단계: 무엇을 구하나(ask), 식과 값(calc), 정답. 마지막 단계의 값이 문제의 답이다. exact 는 반올림하는 단계의 반올림하기 전 값(아니면 null) */
export interface Step { ask: string; unit: string; answer: number; exact: number | null; calc: string }

export type Question =
    | { kind: 'choice'; prompt: string; choices: string[]; answerIndex: number; explanation: string }
    | { kind: 'number'; prompt: string; steps: Step[]; explanation: string }

/** 0 이상 1 미만의 수. 시험에서는 씨앗이 정해진 것을 넣는다 */
export type Rng = () => number

export interface Skill {
    key: string // drill_progress.skill 에 저장된다. 한 번 배포하면 바꾸지 않는다
    title: string
    tip: string
    make: (rng: Rng) => Question
}

export const int = (rng: Rng, min: number, max: number) => min + Math.floor(rng() * (max - min + 1))
export const pick = <T>(rng: Rng, list: readonly T[]): T => list[Math.floor(rng() * list.length)]!

export function shuffle<T>(rng: Rng, list: readonly T[]): T[] {
    const out = [...list]
    for (let i = out.length - 1; i > 0; i--) {
        const j = Math.floor(rng() * (i + 1))
        ;[out[i], out[j]] = [out[j]!, out[i]!]
    }
    return out
}

/** 1234567.891 → '1,234,567.89' (소수는 최대 digits 자리) */
export const fmt = (n: number, digits = 2) => n.toLocaleString('en-US', { maximumFractionDigits: digits })

/** 딱 떨어지지 않아 반올림해 보이는 값에는 '약' 을 붙인다 */
export const about = (n: number, digits = 2) => Math.abs(Number(n.toFixed(digits)) - n) < 1e-9 ? fmt(n, digits) : `약 ${fmt(n, digits)}`

/** 0 이 많은 수를 우리말 단위로: 3000000 → '300만' */
export const big = (n: number) => n >= 1e16 ? `${fmt(n / 1e16)}경` : n >= 1e12 ? `${fmt(n / 1e12)}조` : n >= 1e8 ? `${fmt(n / 1e8)}억` : n >= 1e4 ? `${fmt(n / 1e4, 4)}만` : fmt(n)

export const block = (text: string) => `\n\n\`\`\`\n${text}\n\`\`\``

/** 보기를 섞어서 고르기 문제를 만든다 */
export function choice(rng: Rng, prompt: string, answer: string, wrong: string[], explanation: string): Question {
    const choices = shuffle(rng, [answer, ...wrong])
    return { kind: 'choice', prompt, choices, answerIndex: choices.indexOf(answer), explanation }
}

/** 0.1 + 0.2 같은 이진 소수의 찌꺼기를 뗀다 */
export const clean = (n: number) => Number(n.toFixed(6))

/** 딱 떨어지는 값을 구하는 단계. 어림한 답은 틀린 것으로 본다 */
export const step = (ask: string, unit: string, answer: number, calc: string): Step => ({ ask, unit, answer: clean(answer), exact: null, calc })

/** 나누어떨어지지 않는 값을 반올림해 구하는 단계. 어느 자리까지인지 ask 에 덧붙인다. 반올림하기 전의 값도 받는다 */
export const rounded = (ask: string, unit: string, answer: number, digits: 0 | 1, calc: string): Step =>
    ({ ask: `${ask} (${digits === 0 ? '일의 자리까지 반올림' : '소수 첫째 자리까지 반올림'})`, unit, answer: Number(answer.toFixed(digits)), exact: clean(answer), calc })

/** 숫자를 직접 구하는 문제. 단계를 차례로 밟으면 답이 나온다 */
export const number = (prompt: string, steps: Step[], explanation: string): Question => ({ kind: 'number', prompt, steps, explanation })

/** 느리게 늘어나는 것부터. 복잡도 보기는 늘 이 순서로 보인다 */
export const GROWTH = ['O(1)', 'O(log n)', 'O(√n)', 'O(n)', 'O(n log n)', 'O(n²)', 'O(n² log n)', 'O(n³)', 'O(2ⁿ)'] as const
export type Growth = typeof GROWTH[number]

/** 복잡도 고르기: 보기를 늘어나는 순서로 놓는다 */
export function growthChoice(prompt: string, answer: Growth, wrong: Growth[], explanation: string): Question {
    const choices = GROWTH.filter((g) => g === answer || wrong.includes(g))
    return { kind: 'choice', prompt, choices, answerIndex: choices.indexOf(answer), explanation }
}

/** 숫자 뒤의 조사: josa('4', '은/는') → '4는'. 숫자를 읽었을 때의 받침으로 고른다 ('이라/라', '으로/로' 포함) */
export function josa(text: string, pair: '은/는' | '을/를' | '이라/라' | '으로/로'): string {
    const last = text.at(-1)!
    const vowel = '2459조'.includes(last) || (pair === '으로/로' && '178'.includes(last)) // 일·칠·팔 뒤에는 '로'
    return text + pair.split('/')[vowel ? 1 : 0]
}
