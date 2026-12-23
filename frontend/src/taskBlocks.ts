// 함수 문제 글을 문단·목록·소제목·코드 블록으로 나눈다 (docs/specs/spec_code_editor_quests.md).
// 빈 줄이 문단을 가르고, "- " 로 시작하는 줄은 목록, "**제목**" 한 줄은 소제목, ``` 로 감싼 줄들은 코드 블록이다.
export type TaskBlock = { kind: 'text' | 'heading' | 'code'; text: string } | { kind: 'list'; items: string[] }

export function taskBlocks(text: string): TaskBlock[] {
  const out: TaskBlock[] = []
  let para: string[] = []
  const flush = () => { if (para.length) out.push({ kind: 'text', text: para.join('\n') }); para = [] }
  const lines = text.split('\n')
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!
    if (line.startsWith('```')) {
      flush()
      const end = lines.findIndex((l, k) => k > i && l.startsWith('```'))
      const stop = end < 0 ? lines.length : end
      out.push({ kind: 'code', text: lines.slice(i + 1, stop).join('\n') })
      i = stop
    } else if (line.trim() === '') {
      flush()
    } else if (line.startsWith('- ')) {
      flush()
      const last = out[out.length - 1]
      if (last?.kind === 'list' && lines[i - 1]?.startsWith('- ')) last.items.push(line.slice(2))
      else out.push({ kind: 'list', items: [line.slice(2)] })
    } else {
      const head = /^\*\*([^*]+)\*\*$/.exec(line)
      if (head && para.length === 0 && (lines[i + 1] ?? '').trim() === '') out.push({ kind: 'heading', text: head[1]! })
      else para.push(line)
    }
  }
  flush()
  return out
}
