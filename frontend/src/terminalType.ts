// 버튼이 터미널에 대신 치는 명령을 짧게 나눈다. 한 덩어리가 길면 서버가 붙여넣기로 적는다 (backend cheat-signals.ts PASTE_MIN = 30)
const CHUNK = 20

/** 치다 만 줄을 지우고(Ctrl+U) 명령을 친 뒤 Enter */
export function typeChunks(command: string): string[] {
  const chars = [...command]
  const parts: string[] = ['\x15']
  for (let i = 0; i < chars.length; i += CHUNK) parts.push(chars.slice(i, i + CHUNK).join(''))
  return [...parts, '\r']
}
