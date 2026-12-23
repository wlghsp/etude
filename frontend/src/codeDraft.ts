// 함수 문제의 편집기 글 (docs/specs/spec_code_editor_quests.md). 브라우저에만 사람·문제별로 남긴다 (새로고침·다시 열기에도 이어 쓰게).

const key = (userId: number, questId: number) => `etude.fn.${userId}.${questId}`
// 입력을 직접 읽던 옛 방식(2026-12-23 이전)으로 쓴 글. 그대로는 채점되지 않으므로 처음 코드 아래에 주석으로 붙여 보여 준다
const oldKey = (userId: number, questId: number) => `etude.code.${userId}.${questId}`

export function withOldDraft(starter: string, old: string | null): string {
  if (!old?.trim()) return starter
  return `${starter}\n\n# 전에 쓰던 코드예요. 이제는 위의 메서드 안쪽만 쓰면 돼요.\n${old.trimEnd().split('\n').map((l) => (l ? `# ${l}` : '#')).join('\n')}\n`
}

// 2026-12-23 에 쓰던 처음 코드(answer 두 줄이 있던 것)
const BLANK = /^(?:class Solution:\n {4}def .*:\n {4}|def solution\(.*\):\n) {4}answer = (?:\[\]|''|False|0)\n {4,8}return answer(?=\s|$)/

export function currentDraft(starter: string, saved: string): string {
  // 고치지 않고 둔 옛 처음 코드(뒤에는 주석만)는 새 처음 코드로 바꾼다
  const rest = saved.replace(BLANK, '')
  if (rest !== saved && rest.split('\n').every((l) => !l.trim() || l.startsWith('#'))) return rest.trim() ? starter + rest : starter
  // 잠깐 쓰던 `def solution(…)` 모양의 글은 채점되지 않으므로 옛 글과 같은 방법으로 남긴다
  return /^def solution\(/m.test(saved) && !/^class Solution\b/m.test(saved) ? withOldDraft(starter, saved) : saved
}

export function loadDraft(userId: number, questId: number, starter: string): string {
  try {
    const saved = localStorage.getItem(key(userId, questId))
    return saved !== null ? currentDraft(starter, saved) : withOldDraft(starter, localStorage.getItem(oldKey(userId, questId)))
  } catch { return starter }
}

export function saveDraft(userId: number, questId: number, code: string): void {
  try { localStorage.setItem(key(userId, questId), code) } catch { /* 저장 공간이 없으면 이 화면에서만 남는다 */ }
}

export function clearDraft(userId: number, questId: number): void {
  try { localStorage.removeItem(key(userId, questId)); localStorage.removeItem(oldKey(userId, questId)) } catch { /* 지울 것이 없다 */ }
}
