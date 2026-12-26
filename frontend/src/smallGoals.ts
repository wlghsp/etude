import { pickNext, unitComplete, type PathSet } from './nextSet'
import type { SetProgress } from './api/user'

// 큰 종점 대신 가까운 작은 끝을 보여 주기 위한 계산 (docs/specs/spec_small_goals.md)

export interface CurrentUnit { category: string; title: string | null; done: number; total: number }

/** 지금 단원: 마지막에 끝낸 세트의 분야에서 다음에 할 세트가 있는 단원. 그 분야를 다 끝냈으면 다른 분야에서 찾고, 모두 끝냈으면 null */
export function currentUnit(rows: SetProgress[]): CurrentUnit | null {
    const sets = rows.map((r) => ({ id: r.questSetId, is_advanced: r.isAdvanced, row: r }))
    const isDone = new Set(rows.filter((r) => r.completions.length > 0).map((r) => r.questSetId))
    const done = (id: number) => isDone.has(id)
    // completions 는 최근 완료가 먼저다
    const last = rows.reduce<SetProgress | null>((best, r) => (r.completions[0] && (!best || r.completions[0].completedAt > best.completions[0]!.completedAt) ? r : best), null)
    const categories = [...new Set(rows.map((r) => r.category))]
    const ordered = last ? [last.category, ...categories.filter((c) => c !== last.category)] : categories
    for (const category of ordered) {
        const next = pickNext(sets.filter((s) => s.row.category === category), done, last?.questSetId ?? null)
        if (!next) continue
        const unit = sets.filter((s) => s.row.category === category && s.row.unitId === next.row.unitId)
        const counted = next.is_advanced ? unit : unit.filter((s) => !s.is_advanced)
        return { category, title: next.row.unitTitle, done: counted.filter((s) => done(s.id)).length, total: counted.length }
    }
    return null
}

const SECTION = 5 // 깃발 사이의 세트 수
const MIN_TAIL = 3 // 마지막 깃발 뒤에 남아야 하는 최소 세트 수 (단원 상자와 너무 붙지 않게)

export interface PathSection<T> { items: T[]; left: number; done: boolean }

/** 단원의 세트를 깃발로 나눈 구간들. 마지막 구간의 끝은 깃발이 아니라 단원 상자다. left 는 구간에 남은 세트 수 (심화는 빼고 센다) */
export function pathSections<T extends PathSet>(items: T[], isDone: (id: number) => boolean): PathSection<T>[] {
    const out: PathSection<T>[] = []
    let from = 0
    while (from < items.length) {
        const to = items.length - (from + SECTION) >= MIN_TAIL ? from + SECTION : items.length
        const part = items.slice(from, to)
        const core = part.some((s) => !s.is_advanced) ? part.filter((s) => !s.is_advanced) : part
        out.push({ items: part, left: core.filter((s) => !isDone(s.id)).length, done: unitComplete(part, isDone) })
        from = to
    }
    return out
}

export interface PathFlag { after: number; left: number; done: boolean; here: boolean }

/** 길에 세울 깃발. after 는 깃발 바로 앞에 보이는 세트의 위치(shown 기준), here 는 다음에 할 세트가 있는 구간.
 *  보이는 세트가 없는(접힌) 구간과, 뒤에 보이는 세트가 없어 상자 바로 앞에 오는 깃발은 뺀다 */
export function pathFlags<T extends PathSet>(all: T[], shown: T[], isDone: (id: number) => boolean, nextId: number | null): PathFlag[] {
    return pathSections(all, isDone).slice(0, -1).flatMap((sec) => {
        const ids = new Set(sec.items.map((s) => s.id))
        const after = shown.findLastIndex((s) => ids.has(s.id))
        return after < 0 || after === shown.length - 1 ? [] : [{ after, left: sec.left, done: sec.done, here: nextId !== null && ids.has(nextId) }]
    })
}

/** 단원에서 닿은 깃발 수 */
export const reachedFlags = <T extends PathSet>(all: T[], isDone: (id: number) => boolean) => pathSections(all, isDone).slice(0, -1).filter((s) => s.done).length
