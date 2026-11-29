// 처음 나오는 명령 점검 (docs/specs/spec_first_seen_terms.md).
//   npx tsx src/verify/untaught.ts --set 822
// 세트의 실습 문제마다 학습 순서상 처음 나오는 명령을 보여 주고, 사전에도 없고 그 문제의 설명·힌트에도 없는 것이 있으면 실패한다.
import { db } from '../db.js'
import { firstSeenForSet, loadGlossary, loadPath, untaughtForSet } from '../services/first-seen.js'

const arg = process.argv.indexOf('--set')
const setId = Number(process.argv[arg + 1])
if (arg < 0 || !Number.isInteger(setId)) {
  console.error('사용법: npx tsx src/verify/untaught.ts --set 세트번호')
  process.exit(2)
}
const path = await loadPath(setId)
if (!path.some((p) => p.setId === setId)) {
  console.error(`세트 ${setId} 을(를) 찾지 못했습니다. 번호와 로컬 DB 를 확인하세요.`)
  await db.end()
  process.exit(2)
}
const g = loadGlossary()
const shown = firstSeenForSet(path, setId, g)
const missing = new Map(untaughtForSet(path, setId, g).map((u) => [u.questId, u.terms]))
let n = 0
for (const q of path.filter((p) => p.setId === setId && p.kind === 'terminal')) {
  n++
  const box = shown.get(q.questId) ?? []
  const miss = missing.get(q.questId) ?? []
  console.log(`${miss.length ? '✗' : '✓'} 문제 ${n} (#${q.questId})  안내: ${box.map((b) => b.term).join(', ') || '없음'}${miss.length ? `  | 소개 필요: ${miss.join(', ')}` : ''}`)
}
if (n === 0) console.log('실습 문제가 없는 세트입니다(퀴즈만 있음). 점검할 것이 없습니다.')
const bad = [...missing.values()].flat().length
console.log(bad ? `\n소개가 없는 처음 나오는 명령 ${bad}개: 설명·힌트에 한 줄로 소개하거나 backend/src/data/command-glossary.json 에 뜻을 더하세요.` : '\n모두 소개되어 있습니다.')
await db.end()
process.exit(bad ? 1 : 0)
