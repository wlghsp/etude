// 토플 연습 문제의 모양 (docs/specs/spec_toefl.md 의 수용 조건 2~4)
import { describe, it, expect, vi } from 'vitest'
vi.mock('../../db.js', () => ({ db: { query: vi.fn() } }))
import { fullMarks, makeBlanks, nextItem, present, SECTIONS } from './index.js'

const TASKS = SECTIONS.flatMap((s) => s.tasks)
const items = (task: string) => TASKS.find((t) => t.key === task)!.items as any[]
const ALL = TASKS.flatMap((t) => t.items) as any[]
const words = (s: string) => s.split(/\s+/).filter(Boolean).length

describe('토플 문제', () => {
    it('네 영역이 있고 key 는 서로 다르며 표에 들어간다', () => {
        expect(SECTIONS.map((s) => s.key)).toEqual(['reading', 'listening', 'writing', 'speaking'])
        const keys = ALL.map((i) => i.key)
        expect(new Set(keys).size).toBe(keys.length)
        expect(keys.every((k) => k.length <= 40)).toBe(true)
    })
    it('단어 완성: 빈칸 10개, 첫 문장은 그대로, 이으면 원래 글', () => {
        for (const i of items('words')) {
            const parts = makeBlanks(i.text)
            const blanks = parts.filter((p) => p.missing)
            expect(blanks, i.key).toHaveLength(10)
            expect(parts.map((p) => p.text + p.missing).join('')).toBe(i.text)
            expect(parts[0]!.text.startsWith(i.text.slice(0, i.text.search(/[.?!]\s/) + 1))).toBe(true)
            for (const b of blanks) expect([0, 1]).toContain(b.missing.length - b.text.length)
            expect(words(i.text)).toBeGreaterThanOrEqual(65)
            expect(words(i.text)).toBeLessThanOrEqual(100)
        }
    })
    it('고르기: 서로 다른 보기 4개와 해설, 섞어도 정답 번호가 맞는다', () => {
        for (const i of ALL.filter((x) => x.kind === 'questions')) {
            const shown = present(i) as any
            i.questions.forEach((q: any, n: number) => {
                expect(new Set(q.choices).size, `${i.key} ${n}`).toBe(4)
                expect(q.why).toBeTruthy()
                expect(q.why).not.toMatch(/[1-4①-④] ?번 보기|[첫두세네] ?번째 보기/)
                expect(shown.questions[n].choices[shown.questions[n].answerIndex]).toBe(q.choices[0])
            })
        }
    })
    it('정답이 가장 긴 보기인 문제는 유형마다 절반을 넘지 않는다', () => {
        for (const t of TASKS) {
            const qs = (t.items as any[]).filter((i) => i.kind === 'questions').flatMap((i) => i.questions)
            const longest = qs.filter((q) => q.choices.slice(1).every((c: string) => c.length < q.choices[0].length))
            expect(longest.length / Math.max(1, qs.length), `${t.key} ${longest.length}/${qs.length}`).toBeLessThanOrEqual(0.5)
        }
    })
    it('시험의 분량을 따른다', () => {
        for (const i of items('academic')) { expect(words(i.passage), i.key).toBeGreaterThanOrEqual(150); expect(words(i.passage), i.key).toBeLessThanOrEqual(230); expect(i.questions).toHaveLength(5) }
        for (const i of items('talk')) { const n = words(i.audio.map((l: any) => l.text).join(' ')); expect(n, i.key).toBeGreaterThanOrEqual(100); expect(n, i.key).toBeLessThanOrEqual(250); expect(i.questions).toHaveLength(4) }
        for (const i of items('sentence')) expect(i.sentences).toHaveLength(10)
        for (const i of items('repeat')) expect(i.sentences).toHaveLength(7)
        for (const i of items('interview')) expect(i.questions).toHaveLength(4)
        for (const i of [...items('email'), ...items('discussion')]) expect(words(i.sample), i.key).toBeGreaterThanOrEqual(i.minWords)
        for (const q of items('interview').flatMap((i) => i.questions)) { expect(words(q.sample)).toBeGreaterThanOrEqual(70); expect(words(q.sample)).toBeLessThanOrEqual(125) }
    })
    it('듣기에는 모두 소리가 있다', () => {
        for (const t of ['response', 'conversation', 'announcement', 'talk']) for (const i of items(t)) expect(Boolean(i.audio) || i.questions.every((q: any) => q.say), i.key).toBe(true)
    })
    it('문장 만들기: 맞는 순서로는 내지 않고, 맞는 순서가 답에 있다', () => {
        for (const i of items('sentence')) for (const [n, s] of (present(i) as any).sentences.entries()) {
            expect(s.answers[0]).toBe(i.sentences[n].pieces.join(' '))
            expect([...s.pieces].sort()).toEqual([...i.sentences[n].pieces].sort())
            expect(s.pieces.join(' ')).not.toBe(s.answers[0])
        }
    })
})

describe('다음에 풀 것', () => {
    const section = SECTIONS[0]!
    it('유형이 번갈아 나오고, 다 하면 비율이 가장 낮은 것이다', () => {
        const done = new Map<string, any>()
        const seen: string[] = []
        for (let n = 0; n < 3; n++) { const k = nextItem(section, done); seen.push(k); done.set(k, { last: { correct: 1, total: 2 } }) }
        expect(seen).toEqual(['r-words-1', 'r-daily-1', 'r-acad-1'])
        for (const i of section.tasks.flatMap((t) => t.items)) done.set(i.key, { last: { correct: fullMarks(i), total: fullMarks(i) } })
        done.set('r-daily-2', { last: { correct: 1, total: 3 } })
        expect(nextItem(section, done)).toBe('r-daily-2')
    })
})
