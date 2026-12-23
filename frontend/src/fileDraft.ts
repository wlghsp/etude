// 파일 편집기 문제에서 저장하지 않은 글 (docs/specs/spec_file_editor_quests.md). 브라우저에만 사람·문제·파일별로 남긴다.
// 글을 고치기 시작한 파일의 version 을 함께 두고, 다시 열었을 때 실습 파일이 그 version 그대로일 때만 이어 쓴다.

export interface FileDraft { version: string; text: string }

const key = (userId: number, questId: number, file: number) => `etude.file.${userId}.${questId}.${file}`

export function loadFileDraft(userId: number, questId: number, file: number, version: string): string | null {
  try {
    const d = JSON.parse(localStorage.getItem(key(userId, questId, file)) ?? 'null') as FileDraft | null
    return d && d.version === version && typeof d.text === 'string' ? d.text : null
  } catch { return null }
}

export function saveFileDraft(userId: number, questId: number, file: number, draft: FileDraft): void {
  try { localStorage.setItem(key(userId, questId, file), JSON.stringify(draft)) } catch { /* 저장 공간이 없으면 이 화면에서만 남는다 */ }
}

export function clearFileDraft(userId: number, questId: number, file: number): void {
  try { localStorage.removeItem(key(userId, questId, file)) } catch { /* 지울 것이 없다 */ }
}
