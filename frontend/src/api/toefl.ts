import { BASE, authHeaders } from './base'

// 토플 연습 (docs/specs/spec_toefl.md). 관리자만 쓸 수 있다
export interface Score { correct: number; total: number }
export interface ToeflEntry { key: string; title: string; tries: number; last: Score | null }
export interface ToeflTask { key: string; title: string; tip: string; items: ToeflEntry[] }
export interface ToeflSection { key: string; title: string; next: string; tasks: ToeflTask[] }

export interface Line { who: 'A' | 'B'; text: string }
export interface WordPart { text: string; missing: string }
export interface Question { q: string; say?: string; choices: string[]; answerIndex: number; why: string }
export interface Sentence { context: string; pieces: string[]; end: string; answers: string[]; why: string }
export interface PastAnswer extends Score { answer: string; at: string }

export type ToeflItem = { key: string; title: string; full: number; task: string; tip: string; answers: PastAnswer[] } & (
  | { kind: 'words'; parts: WordPart[]; note: string }
  | { kind: 'questions'; passage?: string; audio?: Line[]; scene?: string; questions: Question[] }
  | { kind: 'sentences'; sentences: Sentence[] }
  | { kind: 'writing'; form: 'email' | 'discussion'; minutes: number; minWords: number; prompt: string; sample: string; points: string }
  | { kind: 'repeat'; scene: string; sentences: string[] }
  | { kind: 'interview'; scene: string; questions: Array<{ ask: string; sample: string }> }
)
export type ItemOf<K extends ToeflItem['kind']> = Extract<ToeflItem, { kind: K }>

export async function fetchToefl(): Promise<ToeflSection[]> {
  const res = await fetch(`${BASE}/toefl`, { headers: authHeaders() })
  if (!res.ok) throw new Error('토플 목록을 불러오지 못했습니다.')
  return (await res.json()).sections
}

export async function fetchToeflItem(key: string): Promise<ToeflItem> {
  const res = await fetch(`${BASE}/toefl/items/${encodeURIComponent(key)}`, { headers: authHeaders(), cache: 'no-store' })
  if (!res.ok) throw new Error('문제를 불러오지 못했습니다.')
  return res.json()
}

export async function saveToeflAttempt(item: string, correct: number, total: number, answer?: string): Promise<void> {
  const res = await fetch(`${BASE}/toefl/attempts`, { method: 'POST', headers: { ...authHeaders(), 'Content-Type': 'application/json' }, body: JSON.stringify({ item, correct, total, answer }) })
  if (!res.ok) throw new Error('기록을 저장하지 못했습니다.')
}
