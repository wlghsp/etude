// 코드 편집기 문제의 편집기 글 (docs/specs/spec_code_editor_quests.md). 브라우저에만 사람·문제별로 남긴다 (새로고침·다시 열기에도 이어 쓰게).
// 출력 비교는 채점과 같은 규칙: 줄 끝 공백·\r·앞뒤 빈 줄을 무시하고 줄 단위로 비교한다 (scripts/content-gen/new_sets/algo_lab.py 의 norm).

const key = (userId: number, questId: number) => `etude.code.${userId}.${questId}`

export function loadDraft(userId: number, questId: number, starter: string): string {
  try { return localStorage.getItem(key(userId, questId)) ?? starter } catch { return starter }
}

export function saveDraft(userId: number, questId: number, code: string): void {
  try { localStorage.setItem(key(userId, questId), code) } catch { /* 저장 공간이 없으면 이 화면에서만 남는다 */ }
}

export function clearDraft(userId: number, questId: number): void {
  try { localStorage.removeItem(key(userId, questId)) } catch { /* 지울 것이 없다 */ }
}

export function normalizeOutput(s: string): string[] {
  const ls = s.replace(/\r/g, '').split('\n').map((l) => l.replace(/\s+$/, ''))
  while (ls.length && ls[ls.length - 1] === '') ls.pop()
  while (ls.length && ls[0] === '') ls.shift()
  return ls
}

export function sameOutput(a: string, b: string): boolean {
  const x = normalizeOutput(a), y = normalizeOutput(b)
  return x.length === y.length && x.every((l, i) => l === y[i])
}

