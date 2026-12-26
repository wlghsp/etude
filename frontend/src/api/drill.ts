import { BASE, authHeaders } from './base'

// 계산 훈련 (docs/specs/spec_drill.md)
export interface DrillStep { ask: string; unit: string; answer: number; exact: number | null; calc: string }
export type DrillQuestion =
  | { kind: 'choice'; prompt: string; choices: string[]; answerIndex: number; explanation: string }
  | { kind: 'number'; prompt: string; steps: DrillStep[]; explanation: string }

export interface DrillItem { skill: string; title: string; tip: string; isNew: boolean; guided: boolean; question: DrillQuestion; again: DrillQuestion }
export interface DrillSkill { key: string; title: string; tip: string; box: number | null; dueInDays: number | null }
export interface DrillOverview { due: number; tracks: Array<{ key: string; title: string; skills: DrillSkill[] }> }
/** 한 판의 범위: 갈래 하나, 유형 하나, 둘 다 없으면 섞어서 */
export interface DrillScope { track?: string; skill?: string }

export async function fetchDrill(): Promise<DrillOverview> {
  const res = await fetch(`${BASE}/drill`, { headers: authHeaders() })
  if (!res.ok) throw new Error('훈련 목록을 불러오지 못했습니다.')
  return res.json()
}

export async function fetchDrillRound(scope: DrillScope): Promise<DrillItem[]> {
  const query = new URLSearchParams(scope as Record<string, string>).toString()
  const res = await fetch(`${BASE}/drill/round${query && `?${query}`}`, { headers: authHeaders(), cache: 'no-store' })
  if (!res.ok) throw new Error('문제를 불러오지 못했습니다.')
  return (await res.json()).items
}

export async function saveDrillAnswer(skill: string, correct: boolean): Promise<void> {
  const res = await fetch(`${BASE}/drill/answers`, { method: 'POST', headers: { ...authHeaders(), 'Content-Type': 'application/json' }, body: JSON.stringify({ skill, correct }) })
  if (!res.ok) throw new Error('기록을 저장하지 못했습니다.')
}
