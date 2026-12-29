// 계산 훈련: 문제 생성기와 다시 나오는 간격 (docs/specs/spec_drill.md 의 수용 조건 1~3)
import { describe, expect, it, vi } from 'vitest'
vi.mock('../../db.js', () => ({ db: { query: vi.fn() } }))
import { buildRound, INTERVALS, questionKey, nextState, pickSkills, ROUND, TRACKS, type States } from './index.js'
import { costOf, LIMIT_CASES } from './complexity.js'
import { percentile } from './performance.js'
import { clean, josa, type Rng } from './types.js'

/** 씨앗이 같으면 늘 같은 수를 내는 난수 (mulberry32) */
const seeded = (seed: number): Rng => () => {
    seed = (seed + 0x6D2B79F5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}
const ALL = TRACKS.flatMap((t) => [...t.skills])
const SEEDS = Array.from({ length: 400 }, (_, i) => i + 1)

describe('문제 생성기', () => {
    it('유형 이름은 겹치지 않고 표의 열(40자)에 들어간다', () => {
        expect(new Set(ALL.map((s) => s.key)).size).toBe(ALL.length)
        expect(ALL.every((s) => s.key.length <= 40 && s.title && s.tip)).toBe(true)
    })

    it('유형 이름은 바뀌거나 사라지지 않는다 (배포하면 drill_progress.skill 에 저장된다)', () => {
        const shipped = 'zeros units percent powers sums change divide loops count hidden space recursion twovars structure limit ops scale measure halving memory tps percentile tailcount average combine peak little capacity servers saturation fanout availability bandwidth split fraction compound original combos crossover doubling btree path cache backlog retention retry speedup burn'
        expect(ALL.map((s) => s.key).sort()).toEqual(shipped.split(' ').sort())
    })

    /** 유형의 숫자 문제를 여러 개 만들어, 굵게 쓴 수와 답을 돌려준다 */
    const solved = (key: string) => SEEDS.flatMap((seed) => {
        const q = ALL.find((s) => s.key === key)!.make(seeded(seed))
        return q.kind === 'number' ? [{ prompt: q.prompt, nums: [...q.prompt.matchAll(/\*\*([\d,]+)/g)].map((m) => Number(m[1]!.replace(/,/g, ''))), answer: q.steps.at(-1)!.answer }] : []
    })
    it('배열에 하나씩 넣으며 실제로 옮긴 수를 세면 답과 같다', () => {
        for (const { prompt, nums, answer } of solved('doubling')) {
            const twice = prompt.includes('두 배'), n = nums.at(-1)!, start = nums[0]!
            let room = start, moved = 0
            for (let have = 0; have < n; have++) if (have === room) { moved += have; room = twice ? room * 2 : room + start }
            expect(moved, prompt).toBe(answer)
        }
    })
    it('밀린 일을 1초씩 흉내 내면 답과 같은 때에 비워진다', () => {
        for (const { prompt, nums, answer } of solved('backlog').slice(0, 40)) {
            const [does, comes, minutes, after] = nums as [number, number, number, number]
            let left = 0, sec = 0
            for (let i = 0; i < minutes * 60; i++) left += comes - does
            while (left > 0) { left -= does - after; sec++ }
            expect(sec / 60, prompt).toBeCloseTo(answer, 6)
        }
    })

    it.each(ALL.map((s) => [s.key, s] as const))('%s: 어떤 씨앗에서도 풀 수 있는 문제가 나온다', (_, skill) => {
        const prompts = new Set<string>(), keys = new Set<string>()
        for (const seed of SEEDS) {
            const q = skill.make(seeded(seed))
            prompts.add(q.prompt)
            keys.add(questionKey(q))
            const text = JSON.stringify(q)
            expect(text).not.toMatch(/undefined|NaN|Infinity|\d\.\d{7}/)
            expect(q.explanation.length).toBeGreaterThan(0)
            if (q.kind === 'choice') {
                expect([3, 4]).toContain(q.choices.length)
                expect(new Set(q.choices).size).toBe(q.choices.length)
                expect(q.choices[q.answerIndex]).toBeDefined()
            } else {
                expect(q.steps.length).toBeGreaterThan(0)
                for (const s of q.steps) {
                    expect(Number.isFinite(s.answer)).toBe(true)
                    expect(s.answer).toBeGreaterThan(0)
                    expect(s.ask.includes('반올림)')).toBe(s.exact !== null)
                    if (['건', '개', '번', '대', '번째'].includes(s.unit)) expect(Number.isInteger(s.answer)).toBe(true)
                }
            }
        }
        expect(prompts.size).toBeGreaterThanOrEqual(8)
        expect(keys.size).toBeGreaterThanOrEqual(2) // 하나뿐이면 다시 낼 다른 문제를 찾지 못해 끝나지 않는다
    })

    it('풀이에 적은 식을 다시 계산하면 그 단계의 답이 나온다', () => {
        let checked = 0
        for (const skill of ALL) for (const seed of SEEDS) {
            const q = skill.make(seeded(seed))
            if (q.kind !== 'number') continue
            for (const s of q.steps) {
                const m = s.calc.match(/^([\d,.\s+\-×÷()]+) = ([\d,.]+)$/)
                if (!m) continue
                const left = m[1]!.replace(/,/g, '').replace(/×/g, '*').replace(/÷/g, '/')
                const value = Function(`return (${left})`)() as number
                expect(Math.abs(value - Number(m[2]!.replace(/,/g, ''))), `${skill.key}: ${s.calc}`).toBeLessThan(0.006)
                expect(Math.abs(value - s.answer), `${skill.key}: ${s.calc}`).toBeLessThanOrEqual(1e-6)
                checked++
            }
        }
        expect(checked).toBeGreaterThan(5000)
    })

    it('"이 크기에 되는 방법"의 정답은 한도 안이고, 더 무거운 보기는 한도를 5배 넘게 넘는다', () => {
        for (const c of LIMIT_CASES) {
            const at = costOf(c.answer, c.n)
            expect(at).toBeLessThanOrEqual(1e7)
            for (const w of c.wrong) { const x = costOf(w, c.n); expect(x < at || x > 5e7).toBe(true) }
        }
    })

    it('백분위는 최근접 순위로 센다', () => {
        const v = Array.from({ length: 20 }, (_, i) => (i + 1) * 10).reverse()
        expect([50, 90, 95, 100].map((p) => percentile(v, p))).toEqual([100, 180, 190, 200])
    })

    it('조사는 숫자를 읽는 소리에 맞춘다', () => {
        expect([josa('4', '은/는'), josa('13', '은/는'), josa('1,000', '을/를'), josa('8', '으로/로'), josa('16', '으로/로'), josa('5', '이라/라')]).toEqual(['4는', '13은', '1,000을', '8로', '16으로', '5라'])
        expect(clean(0.1 + 0.2)).toBe(0.3)
    })
})

describe('다시 나오는 간격', () => {
    it('제날에 맞힐 때마다 1·3·7·14·30일 뒤로 밀리고 거기서 멈춘다', () => {
        let s = nextState(undefined, true)
        const days = [s.dueInDays]
        for (let i = 0; i < 5; i++) { s = nextState({ ...s, dueInDays: 0 }, true); days.push(s.dueInDays) }
        expect(days).toEqual([1, 3, 7, 14, 30, 30])
        expect(INTERVALS).toHaveLength(6)
    })
    it('날이 되기 전에 맞히면 그대로, 늦게 맞혀도 한 단계만 오른다', () => {
        expect(nextState({ box: 2, dueInDays: 2 }, true)).toEqual({ box: 2, dueInDays: 2 })
        expect(nextState({ box: 2, dueInDays: -40 }, true)).toEqual({ box: 3, dueInDays: 7 })
    })
    it('틀리면 언제든 처음 단계로, 오늘 다시', () => {
        expect(nextState({ box: 5, dueInDays: 20 }, false)).toEqual({ box: 0, dueInDays: 0 })
        expect(nextState(undefined, false)).toEqual({ box: 0, dueInDays: 0 })
    })
})

describe('한 판 고르기', () => {
    const keys = (states: States) => pickSkills(ALL, states).map((s) => s.key)
    it('처음 온 사람은 새 유형 4개를 두 번씩, 서로 다른 문제로 만난다', () => {
        const picked = keys(new Map())
        expect(picked).toHaveLength(ROUND)
        expect(picked.slice(0, 4)).toEqual(picked.slice(4))
        expect(new Set(picked).size).toBe(4)
        for (const seed of SEEDS.slice(0, 50)) {
            const items = buildRound(pickSkills(ALL, new Map()), new Map(), seeded(seed))
            expect(items.map((i) => i.isNew)).toEqual([true, true, true, true, false, false, false, false])
            expect(items.every((i) => i.guided)).toBe(true)
            const prompts = items.flatMap((i) => [i.question.prompt, i.again.prompt])
            expect(new Set(prompts).size).toBe(prompts.length)
        }
    })
    it('이름이나 숫자만 바꾼 고르기 문제는 같은 문제로 본다', () => {
        const q = (prompt: string, answer: string, explanation: string) => ({ kind: 'choice' as const, prompt, choices: [answer], answerIndex: 0, explanation })
        expect(questionKey(q('for x in logs', 'O(n)', '늘 5번'))).toBe(questionKey(q('for x in users', 'O(n)', '늘 24번')))
        expect(questionKey(q('a', 'p95', '99%'))).not.toBe(questionKey(q('a', 'p99', '99%')))
    })
    it('유형 하나만 되풀이해도 다시 나오는 문제는 틀린 문제와 다르다', () => {
        for (const skill of ALL) for (const seed of SEEDS.slice(0, 8))
            for (const i of buildRound(Array(5).fill(skill), new Map(), seeded(seed))) expect(questionKey(i.again), skill.key).not.toBe(questionKey(i.question))
    })
    it('다시 볼 날이 된 것이 오래된 것부터, 그다음 새 유형이 나온다', () => {
        const states: States = new Map([[ALL[5]!.key, { box: 1, dueInDays: 0 }], [ALL[9]!.key, { box: 2, dueInDays: -3 }], [ALL[1]!.key, { box: 1, dueInDays: 1 }]])
        const picked = keys(states)
        expect(picked.slice(0, 2)).toEqual([ALL[9]!.key, ALL[5]!.key])
        expect(picked.slice(2, 6).every((k) => !states.has(k))).toBe(true)
        expect(picked).not.toContain(ALL[1]!.key)
    })
    it('밀린 것이 많으면 그것만으로 한 판, 다 익힌 사람도 단계가 낮은 것부터 한 판을 채운다', () => {
        const due: States = new Map(ALL.map((s, i) => [s.key, { box: 1, dueInDays: -i }]))
        expect(new Set(keys(due)).size).toBe(ROUND)
        const later: States = new Map(ALL.map((s, i) => [s.key, { box: i === 7 ? 1 : 5, dueInDays: 9 }]))
        expect(keys(later)).toHaveLength(ROUND)
        expect(keys(later)[0]).toBe(ALL[7]!.key)
    })
    it('틀렸던 유형(단계 0)은 단계별로, 익힌 유형은 바로 답을 쓰게 낸다', () => {
        const states: States = new Map([['tps', { box: 0, dueInDays: 0 }], ['little', { box: 2, dueInDays: 0 }]])
        const pick = ALL.filter((s) => states.has(s.key))
        expect(buildRound(pick, states, seeded(1)).map((i) => [i.skill, i.guided, i.isNew])).toEqual([['tps', true, false], ['little', false, false]])
    })
})
