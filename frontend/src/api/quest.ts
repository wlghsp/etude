import { BASE, authHeaders } from './base'
import type { LevelInfo } from './user'

export async function fetchQuestSets() {
  return fetch(`${BASE}/quest-sets`, { headers: authHeaders() }).then((r) => r.json())
}

export async function fetchQuests(setId: number) {
  return fetch(`${BASE}/quest-sets/${setId}/quests`, { headers: authHeaders() }).then((r) => r.json())
}

// 채점 요청이 HTTP 오류로 끝났을 때. 화면이 상태 코드별로 안내 문구를 고른다.
export class GradeRequestError extends Error {
  status: number
  expired: boolean // 시간 제한 세트에서 마감이 지나 거부됐을 때
  constructor(status: number, expired = false) {
    super(`grade failed: ${status}`)
    this.status = status
    this.expired = expired
  }
}

async function requestError(r: Response) {
  const body = await r.json().catch(() => null)
  return new GradeRequestError(r.status, Boolean(body?.expired))
}

export async function gradeQuest(
  containerId: string,
  questId: number,
  sessionId: string,
  elapsedSec: number,
  hintUsed: boolean,
  solutionUsed: boolean,
) {
  return fetch(`${BASE}/grade`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ containerId, questId, sessionId, elapsedSec, hintUsed, solutionUsed }),
  }).then(async (r) => {
    if (!r.ok) throw await requestError(r)
    return r.json()
  })
}

// 함수 문제: 편집기 글을 실습 환경에 저장하고, run 이면 예시로 돌린다 (docs/specs/spec_code_editor_quests.md)
export interface CodeTest {
  group: string // 예시 | 숨은 | 큰 입력
  ok: boolean
  why?: 'wrong' | 'error' | 'timeout' | 'missing' | 'type' | 'skipped'
  ms?: number
  limit?: number
  rep?: string // 내가 반환한 값
  out?: string // print 로 찍은 글
  err?: string
  input?: Array<[string, string]> // 처음 틀린 숨은 테스트에만 온다
  want?: string
}
export interface CodeRunResult { saved: true; tests?: CodeTest[] }
export async function saveCode(containerId: string, questId: number, sessionId: string, code: string, run: boolean): Promise<CodeRunResult> {
  const r = await fetch(`${BASE}/code`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ containerId, questId, sessionId, code, run }),
  })
  if (!r.ok) throw await requestError(r)
  return r.json()
}

// 파일 편집기 문제: 실습 환경의 파일을 읽고 저장한다 (docs/specs/spec_file_editor_quests.md). file 은 문제의 files 번호
interface LabFileTarget { containerId: string; questId: number; sessionId: string; file: number }
async function postFile<T>(path: 'read' | 'save', body: object): Promise<T> {
  const r = await fetch(`${BASE}/file/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(body),
  })
  if (!r.ok) throw await requestError(r)
  return r.json()
}
export const readLabFile = (t: LabFileTarget) => postFile<{ text: string; version: string }>('read', t)
export const saveLabFile = (t: LabFileTarget, text: string, version: string) => postFile<{ version: string }>('save', { ...t, text, version })

// 세트 완료 기록을 저장한다. 서버가 이 세션의 채점 기록으로 직접 확인한 뒤에만 저장하고, 같은 세션의 중복 요청은 한 번만 저장된다.
// 새로 저장했을 때만 이번에 얻은 XP 와 레벨 변화(전·후)가 함께 온다.
// XP 는 항목별(parts)로 온다: 기본·퍼펙트·한 번에 맞히기·복습·연속 학습·하루 3세트. gain 은 parts 의 합 (docs/specs/spec_xp_rules_v2.md)
export interface XpPart { key: 'base' | 'perfect' | 'firstTry' | 'review' | 'streak' | 'daily'; label: string; xp: number }
export interface CompletionXp {
  gain: number
  parts: XpPart[]
  prevLevel: LevelInfo
  level: LevelInfo
}
export async function completeSet(setId: number, sessionId: string): Promise<CompletionXp | null> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/complete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ sessionId }),
  })
  if (!r.ok) throw await requestError(r)
  const xp = (await r.json()).xp
  // 배포 중 옛 서버가 응답하면 parts 가 없다. 빈 목록으로 맞춰 화면이 합계만 보이게 한다
  return xp ? { ...xp, parts: Array.isArray(xp.parts) ? xp.parts : [] } : null
}

// 객관식 답 제출. 서버가 정답을 판정하고, 정답일 때만 해설을 돌려준다.
export async function answerChoice(
  setId: number,
  // 객관식은 choiceIndex, 순서 맞추기·빈칸 채우기는 answer(번호 배열)
  body: { questId: number; sessionId: string; choiceIndex?: number; answer?: number[]; elapsedSec: number; hintUsed: boolean },
): Promise<{ passed: boolean; results?: boolean[]; explanation?: string | null }> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/answer`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(body),
  })
  if (!r.ok) throw await requestError(r)
  return r.json()
}

// 순서·빈칸 정답 보기: 이 세션에서 2번 이상 틀린 문제만 (docs/specs/spec_question_types.md "정답 보기")
export async function revealAnswer(setId: number, body: { questId: number; sessionId: string }): Promise<{ answer: number[]; explanation: string | null }> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/reveal`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(body),
  })
  if (!r.ok) {
    // 서버가 알려 주는 이유(두 번 시도 전, 시험형, 끝낸 세트)를 그대로 보여 준다
    const j = await r.json().catch(() => ({}))
    throw new Error(j.error ?? '정답을 불러오지 못했어요. 잠시 후 다시 해 보세요.')
  }
  return r.json()
}

// 힌트·풀이 글 받기 (docs/specs/spec_anti_cheat.md). 문제를 맞히기 전이면 서버가 이때 사용을 기록한다
export async function fetchAid(setId: number, body: { questId: number; sessionId: string; kind: 'hint' | 'solution' }): Promise<string> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/aid`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(body),
  })
  if (!r.ok) {
    const j = await r.json().catch(() => ({}))
    throw new Error(j.error ?? '불러오지 못했어요. 잠시 후 다시 해 보세요.')
  }
  return (await r.json()).text
}

// 시간 제한 세트(시험형)를 시작한다. 시작 시각은 서버가 기록하고, 제한이 없는 세트는 null 을 돌려준다.
// 이어 풀 세션 (docs/specs/spec_resume_set.md). 없으면 sessionId 가 null 이다.
export interface ResumePassed { questId: number; seconds: number; hintUsed: boolean; solutionUsed: boolean; attempts: number }
export interface ResumeRun { sessionId: string | null; passed: ResumePassed[] }

export async function fetchResume(setId: number): Promise<ResumeRun> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/resume`, { headers: authHeaders() })
  if (!r.ok) throw await requestError(r)
  return r.json()
}

// 시간 제한 세트를 마감 전에 마친다 (docs/specs/spec_coding_interview.md). 그 뒤에는 제출할 수 없고 풀이를 볼 수 있다
export async function finishSet(setId: number, sessionId: string): Promise<void> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/finish`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ sessionId }),
  })
  if (!r.ok) throw await requestError(r)
}

export async function startSet(setId: number, sessionId: string): Promise<{ limitSec: number | null; remainingSec: number | null }> {
  const r = await fetch(`${BASE}/quest-sets/${setId}/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ sessionId }),
  })
  if (!r.ok) throw await requestError(r)
  return r.json()
}
