import { db } from '../../db.js'
import { KST_TODAY } from '../kst.js'
import { COMPLEXITY } from './complexity.js'
import { MATH } from './math.js'
import { PERFORMANCE } from './performance.js'
import type { Question, Rng, Skill } from './types.js'

// 계산 훈련: 유형별 문제를 그때그때 만들고, 틀린 유형이 간격을 두고 다시 나오게 한다. docs/specs/spec_drill.md

export const TRACKS = [
    { key: 'math', title: '계산 기초', skills: MATH },
    { key: 'complexity', title: '복잡도', skills: COMPLEXITY },
    { key: 'performance', title: '성능 수치', skills: PERFORMANCE },
] as const
const ALL: Skill[] = TRACKS.flatMap((t) => t.skills)

export const ROUND = 8 // 한 판의 문제 수
export const SKILL_ROUND = 5 // 유형 하나만 연습할 때
const NEW_PER_ROUND = 4
/** 단계 1~5 에서 다시 볼 때까지의 날 수 (0 은 쓰지 않는다: 틀린 유형은 오늘 다시) */
export const INTERVALS = [0, 1, 3, 7, 14, 30]

/** 한 사람의 유형 하나 기록. dueInDays 가 0 이하면 오늘 볼 것 */
export interface State { box: number; dueInDays: number }
export type States = Map<string, State>

export class DrillError extends Error {}

export function nextState(prev: State | undefined, correct: boolean): State {
    if (!correct) return { box: 0, dueInDays: 0 }
    if (prev && prev.dueInDays > 0) return prev // 날이 되기 전에 맞힌 것은 단계를 올리지 않는다
    const box = Math.min((prev?.box ?? 0) + 1, INTERVALS.length - 1)
    return { box, dueInDays: INTERVALS[box]! }
}

/** 여러 갈래의 목록을 하나씩 번갈아 잇는다 */
function interleave(lists: readonly (readonly Skill[])[]): Skill[] {
    const longest = Math.max(...lists.map((l) => l.length))
    return Array.from({ length: longest }, (_, i) => lists.flatMap((l) => l[i] ?? [])).flat()
}

/** 한 판에 낼 유형을 고른다 (같은 유형이 두 번 들어갈 수 있다) */
export function pickSkills(pool: Skill[], states: States, size = ROUND): Skill[] {
    const seen = pool.filter((s) => states.has(s.key))
    const due = seen.filter((s) => states.get(s.key)!.dueInDays <= 0).sort((a, b) => states.get(a.key)!.dueInDays - states.get(b.key)!.dueInDays).slice(0, size)
    const fresh = pool.filter((s) => !states.has(s.key)).slice(0, Math.min(NEW_PER_ROUND, size - due.length))
    const later = seen.filter((s) => states.get(s.key)!.dueInDays > 0).sort((a, b) => states.get(a.key)!.box - states.get(b.key)!.box)
    const order = [...due, ...fresh, ...fresh, ...later].slice(0, size)
    for (let i = 0; order.length < size; i++) order.push(order[i]!)
    return order
}

export interface RoundItem { skill: string; title: string; tip: string; isNew: boolean; guided: boolean; question: Question; again: Question }

/** 같은 문제인지 가리는 값. 고르기는 이름이나 숫자만 바꾸면 답을 외워 맞히니, 정답과 (숫자를 뺀) 풀이가 같으면 같은 문제로 본다 */
export const questionKey = (q: Question) => q.kind === 'number' ? q.prompt : `${q.choices[q.answerIndex]} ${q.explanation.replace(/\d[\d,.]*/g, '#')}`

/** 이 판에 없던 문제를 만든다. 문제가 몇 개뿐인 유형이면 판 안에서 겹칠 수 있지만, 바로 앞에서 틀린 문제(not)와는 늘 다르다 */
function makeFresh(skill: Skill, rng: Rng, used: Set<string>, not?: Question): Question {
    let q = skill.make(rng)
    for (let i = 0; i < 50 && used.has(questionKey(q)); i++) q = skill.make(rng)
    while (not && questionKey(q) === questionKey(not)) q = skill.make(rng)
    used.add(questionKey(q))
    return q
}

export function buildRound(skills: Skill[], states: States, rng: Rng): RoundItem[] {
    const used = new Set<string>(), shown = new Set<string>()
    return skills.map((s) => {
        const state = states.get(s.key), isNew = !state && !shown.has(s.key)
        shown.add(s.key)
        const question = makeFresh(s, rng, used)
        return { skill: s.key, title: s.title, tip: s.tip, isNew, guided: !state || state.box === 0, question, again: makeFresh(s, rng, used, question) }
    })
}

async function loadStates(userId: number): Promise<States> {
    const [rows] = await db.query(`SELECT skill, box, DATEDIFF(due_on, ${KST_TODAY}) AS due_in FROM drill_progress WHERE user_id = ?`, [userId])
    return new Map((rows as any[]).map((r) => [r.skill, { box: Number(r.box), dueInDays: Number(r.due_in) }]))
}

export async function getDrill(userId: number) {
    const states = await loadStates(userId)
    return {
        due: ALL.filter((s) => (states.get(s.key)?.dueInDays ?? 1) <= 0).length,
        tracks: TRACKS.map((t) => ({
            key: t.key, title: t.title,
            skills: t.skills.map((s) => ({ key: s.key, title: s.title, tip: s.tip, box: states.get(s.key)?.box ?? null, dueInDays: states.get(s.key)?.dueInDays ?? null })),
        })),
    }
}

export async function getRound(userId: number, want: { track?: unknown; skill?: unknown }, rng: Rng = Math.random): Promise<{ items: RoundItem[] }> {
    let skills: Skill[] | null = null, pool: Skill[] = []
    if (want.skill !== undefined) {
        const one = ALL.find((s) => s.key === want.skill)
        if (!one) throw new DrillError('없는 유형입니다.')
        skills = Array<Skill>(SKILL_ROUND).fill(one)
    } else if (want.track !== undefined) {
        const track = TRACKS.find((t) => t.key === want.track)
        if (!track) throw new DrillError('없는 갈래입니다.')
        pool = track.skills
    } else pool = interleave(TRACKS.map((t) => t.skills))
    const states = await loadStates(userId)
    return { items: buildRound(skills ?? pickSkills(pool, states), states, rng) }
}

export async function saveAnswer(userId: number, skill: unknown, correct: unknown): Promise<State> {
    if (typeof skill !== 'string' || !ALL.some((s) => s.key === skill)) throw new DrillError('없는 유형입니다.')
    if (typeof correct !== 'boolean') throw new DrillError('맞았는지(correct)를 true 나 false 로 보내 주세요.')
    const next = nextState((await loadStates(userId)).get(skill), correct)
    const dueOn = `DATE_ADD(${KST_TODAY}, INTERVAL ? DAY)`
    await db.query(
        `INSERT INTO drill_progress (user_id, skill, box, due_on, attempts, correct) VALUES (?, ?, ?, ${dueOn}, 1, ?)
         ON DUPLICATE KEY UPDATE box = VALUES(box), due_on = VALUES(due_on), attempts = attempts + 1, correct = correct + VALUES(correct)`,
        [userId, skill, next.box, next.dueInDays, correct ? 1 : 0])
    return next
}
