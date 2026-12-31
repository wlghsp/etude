import { db } from '../../db.js'
import { listening } from './listening.js'
import { reading } from './reading.js'
import { speaking } from './speaking.js'
import type { ItemSource, Section } from './types.js'
import { writing } from './writing.js'

// 토플 연습 (docs/specs/spec_toefl.md). 누가 쓸 수 있는지는 라우터가 막는다.
export const SECTIONS: Section[] = [reading, listening, writing, speaking]
const ITEMS = new Map(SECTIONS.flatMap((s) => s.tasks).flatMap((t) => t.items.map((item) => [item.key, { task: t, item }] as const)))

export const MAX_ANSWER = 10_000
export class ToeflError extends Error {
    status: number
    constructor(message: string, status = 400) { super(message); this.status = status }
}

export interface WordPart { text: string; missing: string }
const BLANKS = 10

/** 온전한 문단에서 빈칸을 만든다. 첫 문장은 그대로 두고, 그 뒤로 두 단어에 하나씩 뒤쪽 절반을 지운다. */
export function makeBlanks(text: string): WordPart[] {
    const first = text.search(/[.?!]\s/) + 1
    const parts: WordPart[] = [{ text: text.slice(0, first), missing: '' }]
    let count = 0
    let blanks = 0
    for (const token of text.slice(first).split(/(\s+)/)) {
        const m = token.match(/^([A-Za-z]{2,})([.,;:?!]*)$/)
        if (m && ++count % 2 === 0 && blanks < BLANKS) {
            blanks++
            const word = m[1]!
            const keep = Math.floor(word.length / 2)
            parts.push({ text: word.slice(0, keep), missing: word.slice(keep) }, { text: m[2]!, missing: '' })
        } else parts.push({ text: token, missing: '' })
    }
    // 빈칸 없는 이웃 조각은 하나로 잇는다
    return parts.reduce<WordPart[]>((out, p) => {
        const prev = out[out.length - 1]
        if (!p.missing && prev && !prev.missing) prev.text += p.text
        else if (p.text || p.missing) out.push({ ...p })
        return out
    }, [])
}

/** 0..n-1 을 섞은 순서 */
export function shuffled(n: number, random: () => number = Math.random): number[] {
    const order = Array.from({ length: n }, (_, i) => i)
    for (let i = n - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1))
        ;[order[i], order[j]] = [order[j]!, order[i]!]
    }
    return order
}

/** 이 문제의 만점. 스스로 매기는 것은 답 하나에 5점 */
export function fullMarks(item: ItemSource): number {
    switch (item.kind) {
        case 'words': return BLANKS
        case 'questions': return item.questions.length
        case 'sentences': return item.sentences.length
        case 'writing': return 5
        case 'repeat': return item.sentences.length * 5
        case 'interview': return item.questions.length * 5
    }
}

/** 화면에 보낼 모양: 빈칸을 만들고 보기와 조각을 섞는다 */
export function present(item: ItemSource) {
    if (item.kind === 'words') {
        const { text, ...rest } = item
        return { ...rest, parts: makeBlanks(text) }
    }
    if (item.kind === 'questions') return {
        ...item,
        questions: item.questions.map(({ choices, ...q }) => {
            const order = shuffled(choices.length)
            return { ...q, choices: order.map((i) => choices[i]!), answerIndex: order.indexOf(0) }
        }),
    }
    if (item.kind === 'sentences') return {
        ...item,
        sentences: item.sentences.map(({ pieces, also = [], ...s }) => {
            let order = shuffled(pieces.length)
            while (order.every((v, i) => v === i)) order = shuffled(pieces.length) // 이미 맞는 순서로는 내지 않는다
            const join = (o: number[]) => o.map((i) => pieces[i]).join(' ')
            return { ...s, pieces: order.map((i) => pieces[i]!), answers: [join(pieces.map((_, i) => i)), ...also.map(join)] }
        }),
    }
    return item
}

interface Row { id: number; item: string; correct: number; total: number }

export async function getToefl(userId: number) {
    const [rows] = await db.query('SELECT id, item, correct, total FROM toefl_attempt WHERE user_id = ? ORDER BY id', [userId]) as unknown as [Row[]]
    const done = new Map<string, { tries: number; last: { correct: number; total: number } }>()
    for (const r of rows) done.set(r.item, { tries: (done.get(r.item)?.tries ?? 0) + 1, last: { correct: r.correct, total: r.total } })
    return {
        sections: SECTIONS.map((s) => ({
            key: s.key,
            title: s.title,
            next: nextItem(s, done),
            tasks: s.tasks.map((t) => ({
                key: t.key, title: t.title, tip: t.tip,
                items: t.items.map((i) => ({ key: i.key, title: i.title, tries: done.get(i.key)?.tries ?? 0, last: done.get(i.key)?.last ?? null })),
            })),
        })),
    }
}

/** 안 해 본 것을 유형이 번갈아 나오게 고르고(각 유형의 첫째, 둘째, …), 모두 했으면 마지막 점수 비율이 가장 낮은 것 */
export function nextItem(section: Section, done: Map<string, { last: { correct: number; total: number } }>): string {
    const most = Math.max(...section.tasks.map((t) => t.items.length))
    const order = Array.from({ length: most }, (_, n) => section.tasks.flatMap((t) => t.items[n]?.key ?? [])).flat()
    const fresh = order.find((key) => !done.has(key))
    if (fresh) return fresh
    const rate = (key: string) => { const { correct, total } = done.get(key)!.last; return correct / total }
    return order.reduce((low, key) => (rate(key) < rate(low) ? key : low))
}

export async function getItem(userId: number, key: string) {
    const found = ITEMS.get(key)
    if (!found) throw new ToeflError('없는 문제입니다.', 404)
    const [answers] = found.item.kind === 'writing'
        ? await db.query('SELECT answer, correct, total, created_at AS at FROM toefl_attempt WHERE user_id = ? AND item = ? AND answer IS NOT NULL ORDER BY id DESC LIMIT 5', [userId, key]) as unknown as [unknown[]]
        : [[]]
    return { ...present(found.item), full: fullMarks(found.item), task: found.task.title, tip: found.task.tip, answers }
}

export async function saveAttempt(userId: number, body: any) {
    const found = ITEMS.get(body?.item)
    if (!found) throw new ToeflError('없는 문제입니다.')
    const { correct, total, answer = null } = body
    if (total !== fullMarks(found.item) || !Number.isInteger(correct) || correct < 0 || correct > total) throw new ToeflError('결과가 올바르지 않습니다.')
    if (answer !== null && (typeof answer !== 'string' || answer.length > MAX_ANSWER || found.item.kind !== 'writing')) throw new ToeflError('쓴 글이 올바르지 않습니다.')
    await db.query('INSERT INTO toefl_attempt (user_id, item, correct, total, answer) VALUES (?, ?, ?, ?, ?)', [userId, found.item.key, correct, total, answer])
    return { ok: true }
}
