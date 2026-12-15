// 처음 나오는 명령 안내 (docs/specs/spec_first_seen_terms.md).
// 학습 순서(단원 → 세트 → 문제)에서 이 문제의 풀이에 처음 나오는 명령·옵션을 찾아 사전의 한 줄 뜻과 함께 돌려준다.
import { db } from '../db.js'
// 사전의 유일한 출처. JSON 으로 가져와야 빌드(tsc)가 dist 로 함께 옮긴다.
import glossaryData from '../data/command-glossary.json' with { type: 'json' }

export type Glossary = Record<string, string>
export interface FirstSeen { term: string; text: string }
export interface PathQuest { setId: number; questId: number; kind: string; solution: string; text: string; isPublic: boolean }

const MAX_SHOWN = 5
// 둘째 낱말까지가 명령 이름인 것 (예: kubectl get)
const SUBCOMMANDS = new Set(['kubectl', 'helm', 'git', 'docker', 'systemctl', 'apt-get'])
// 대시 하나에 긴 이름을 쓰는 명령 (예: find -name). 글자마다 나누지 않는다.
const LONG_SINGLE_DASH = new Set(['find', 'openssl', 'ip'])
// 조각 맨 앞에 와도 명령이 아닌 것: 건너뛰고 다음 낱말을 본다
const PREFIX = new Set(['if', 'while', 'until', '!', 'then', 'do', 'else', 'elif', 'time', 'sudo', 'exec'])
// 조각 전체가 셸 문법인 것
const SYNTAX = new Set(['for', 'case', 'esac', 'in', 'done', 'fi', 'function', 'return', 'local', 'export', 'set', 'unset', 'exit', 'break', 'continue', 'shift', 'read', 'eval', 'trap', 'wait', 'source', '.', 'true', 'false', ':', 'test', '[', '[[', ']]', '{', '}', '(', ')'])
// 붙여 쓴 옵션이 한 덩어리로 뜻을 갖는 명령 (rpm -qf 의 f 는 혼자 쓰면 뜻이 다르다). 나누지 않는다.
const KEEP_COMBINED = new Set(['rpm'])
// 셋째 낱말까지가 명령 이름인 것 (예: docker image prune, kubectl rollout status)
const TWO_LEVEL = new Set(['docker image', 'docker container', 'docker network', 'docker volume', 'docker system', 'docker compose', 'docker builder', 'docker buildx', 'docker context', 'kubectl rollout', 'kubectl config', 'kubectl auth', 'git stash', 'git remote', 'git worktree', 'git submodule', 'helm repo'])
// 하위 명령 앞에 오는, 값을 받는 옵션 (예: git -C 폴더 log, kubectl -n 이름공간 get)
const GLOBAL_VALUE: Record<string, string[]> = { git: ['-C', '-c'], kubectl: ['-n', '--namespace', '--context', '--kubeconfig'], docker: ['-H', '--context'], helm: ['-n', '--namespace'] }
// 이미지·컨테이너 이름 뒤는 컨테이너 안에서 돌 명령이라 옵션을 더 읽지 않는 것
const INNER_COMMAND = new Set(['docker run', 'docker exec', 'docker create', 'docker container run', 'docker container exec', 'docker compose exec', 'docker compose run'])
// docker run·exec 에서 다음 낱말을 값으로 받는 옵션 (값 다음의 첫 낱말이 이미지·컨테이너 이름)
const DOCKER_VALUE = new Set(['-e', '--env', '-v', '--volume', '-p', '--publish', '--name', '-w', '--workdir', '-u', '--user', '--network', '--net', '--network-alias', '--entrypoint', '-l', '--label', '--mount', '-m', '--memory', '--memory-swap', '--cpus', '--cpu-shares', '--cpuset-cpus', '--restart', '-h', '--hostname', '--add-host', '--env-file', '--platform', '--pull', '--log-driver', '--log-opt', '--ulimit', '--cap-add', '--cap-drop', '--device', '--tmpfs', '--security-opt', '--pid', '--ipc', '--health-cmd', '--health-interval', '--health-retries', '--health-timeout', '--health-start-period', '--stop-signal', '--stop-timeout', '--pids-limit', '--dns', '--expose', '--link', '--shm-size', '--sysctl', '--volumes-from', '--runtime', '--userns', '--group-add', '--label-file', '--oom-score-adj', '--blkio-weight', '--device-read-bps', '--device-write-bps', '--uts', '--cgroupns', '--cgroup-parent', '--detach-keys', '--ip', '--ip6', '--cidfile', '--mac-address', '--cpu-quota', '--cpu-period', '--memory-reservation', '--isolation'])
// docker compose 하위 명령 앞에서 값을 받는 옵션
const COMPOSE_VALUE = new Set(['-f', '--file', '-p', '--project-name', '--env-file', '--profile', '--project-directory', '--ansi', '--progress', '--parallel'])
// 숫자 한 글자가 옵션 이름인 것 (head -5 처럼 숫자가 값인 것과 구분한다)
const DIGIT_OPTS = new Set(['xargs -0', 'ls -1'])
// 신호 이름·번호를 옵션 자리에 쓰는 명령 (kill -TERM, kill -9)
const SIGNAL_CMDS = new Set(['kill', 'pkill', 'killall'])
// 다음 낱말을 값으로 받는 옵션 (값이 대시로 시작하거나 명령처럼 보여도 옵션·명령으로 보지 않는다)
const VALUE_OPTS: Record<string, string[]> = {
  xargs: ['-n', '-I', '-P', '-d', '-L', '-s', '-a', '-E'],
  grep: ['-e', '-f', '-m'],
  sed: ['-e', '-f'],
  awk: ['-F', '-v', '-f'],
}

// 뒤에 오는 명령을 실행하는 감싸는 명령. 자기 옵션 다음의 첫 낱말부터 다시 명령으로 본다 (값: 다음 낱말을 값으로 받는 옵션, skip: 명령 앞에 오는 위치 인자 수)
const WRAPPERS: Record<string, { value: string[]; skip?: number }> = {
  nohup: { value: [] },
  setsid: { value: [] },
  setpriv: { value: [] },
  stdbuf: { value: [] },
  'systemd-run': { value: ['-u', '--unit', '-p', '--property', '--on-active', '--on-calendar', '-E', '--setenv'] },
  nice: { value: ['-n', '--adjustment'] },
  timeout: { value: ['-s', '--signal', '-k', '--kill-after'], skip: 1 },
  runuser: { value: ['-u', '--user', '-g', '--group', '-G', '--supp-group'] },
  env: { value: ['-u', '--unset', '-C', '--chdir'] },
}
// 붙여 쓴 글자 뒤가 값인 짧은 옵션 (mariadb -uappuser 의 -u, git merge -Xours 의 -X)
const ATTACHED_VALUE: Record<string, string> = { mariadb: 'uphPSDO', mysql: 'uphPSDO', 'mariadb-dump': 'uphPSDO', mysqldump: 'uphPSDO', 'git merge': 'Xs', 'git rebase': 'Xs', 'git cherry-pick': 'Xm' }
// 첫 위치 인자(스크립트 파일) 뒤는 스크립트에 넘기는 인자라 옵션으로 읽지 않는 것
const SCRIPT_RUNNERS = new Set(['bash', 'sh', 'python3', 'python', 'perl', 'node'])

const isCommand = (w: string) => /^[a-z][a-z0-9._+-]*$/.test(w)

/** 풀이 전체를 한 글자씩 훑어 따옴표 안 글자(줄을 넘어도), 주석, heredoc 본문을 버린다. 큰따옴표 안의 $( ) 는 명령이라 남긴다. */
function maskQuotesAndComments(src: string): string {
  let out = ''
  let i = 0
  const heredocs: string[] = [] // 이 줄에서 연 heredoc 의 구분자들. 줄이 끝나면 차례로 본문을 건너뛴다
  while (i < src.length) {
    const c = src[i]!
    if (c === '\n' && heredocs.length) {
      out += '\n'
      i++
      for (const delim of heredocs.splice(0)) {
        while (i < src.length) {
          const nl = src.indexOf('\n', i)
          const line = src.slice(i, nl < 0 ? src.length : nl)
          i = nl < 0 ? src.length : nl + 1
          if (line.trim() === delim) break
        }
      }
      continue
    }
    if (c === '<' && src.startsWith('<<', i) && src[i + 2] !== '<') {
      const m = /^<<-?\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\1/.exec(src.slice(i))
      if (m) { heredocs.push(m[2]!); out += ' '; i += m[0].length; continue }
    }
    if (c === '\\') { out += src.slice(i, i + 2); i += 2; continue }
    if (c === "'") {
      const end = src.indexOf("'", i + 1)
      i = end < 0 ? src.length : end + 1
      out += ' Q '
      continue
    }
    if (c === '"') {
      let j = i + 1
      while (j < src.length && src[j] !== '"') j += src[j] === '\\' ? 2 : 1
      const inner = [...src.slice(i + 1, j).matchAll(/\$\(([^()]*)\)/g)].map((m) => m[1]!)
      out += inner.length ? ' ; ' + inner.join(' ; ') + ' ; ' : ' Q '
      i = j + 1
      continue
    }
    if (c === '#' && (i === 0 || /\s/.test(src[i - 1]!))) {
      const nl = src.indexOf('\n', i)
      i = nl < 0 ? src.length : nl
      continue
    }
    out += c
    i++
  }
  return out
}

function optionKeys(base: string, tok: string, has: (k: string) => boolean): string[] {
  if (tok.startsWith('--')) {
    const name = tok.split('=')[0]!
    return /^--[a-z][a-z0-9-]*$/.test(name) ? [`${base} ${name}`] : []
  }
  if (LONG_SINGLE_DASH.has(base.split(' ')[0]!)) {
    const name = tok.match(/^-([A-Za-z][A-Za-z0-9_]*)/)?.[1]
    return name ? [`${base} -${name}`] : []
  }
  if (DIGIT_OPTS.has(`${base} ${tok}`)) return [`${base} ${tok}`]
  const letters = tok.match(/^-([A-Za-z]+)/)?.[1]
  if (!letters) return []
  if (letters.length === 1) return [`${base} -${letters}`]
  const attached = ATTACHED_VALUE[base]
  if (attached) {
    const keys: string[] = []
    for (const ch of letters) { keys.push(`${base} -${ch}`); if (attached.includes(ch)) break }
    return keys
  }
  const whole = `${base} -${letters}`
  if (KEEP_COMBINED.has(base) || has(whole)) return [whole]
  return [...letters].map((ch) => `${base} -${ch}`)
}

function segmentTerms(words: string[], has: (k: string) => boolean, out: string[]): void {
  let i = 0
  while (i < words.length && (PREFIX.has(words[i]!) || /^[A-Za-z_][A-Za-z0-9_]*=/.test(words[i]!))) i++
  const cmd = words[i]
  if (!cmd || SYNTAX.has(cmd) || !isCommand(cmd)) return
  let base = cmd
  i++
  const globals = GLOBAL_VALUE[cmd] ?? []
  while (SUBCOMMANDS.has(cmd) && words[i]?.startsWith('-')) i += globals.includes(words[i]!) ? 2 : 1
  const sub = words[i]
  if (SUBCOMMANDS.has(cmd) && sub && /^[a-z][a-z-]*$/.test(sub)) { base = `${cmd} ${sub}`; i++ }
  if (base === 'docker compose') while (words[i]?.startsWith('-')) i += COMPOSE_VALUE.has(words[i]!) ? 2 : 1
  const sub2 = words[i]
  if (TWO_LEVEL.has(base) && sub2 && /^[a-z][a-z-]*$/.test(sub2)) { base = `${base} ${sub2}`; i++ }
  out.push(base)
  let skipped = 0
  for (; i < words.length; i++) {
    const w = words[i]!
    if (INNER_COMMAND.has(base)) {
      if (!w.startsWith('-')) return // 이미지·컨테이너 이름. 그 뒤는 컨테이너 안 명령이다
      out.push(...optionKeys(base, w, has))
      if (DOCKER_VALUE.has(w)) i++
      continue
    }
    const wrap = WRAPPERS[cmd]
    if (wrap) {
      if (w === '--') { segmentTerms(words.slice(i + 1), has, out); return }
      if (w.startsWith('-')) { out.push(...optionKeys(base, w, has)); if (wrap.value.includes(w)) i++; continue }
      if (cmd === 'env' && /^[A-Za-z_][A-Za-z0-9_]*=/.test(w)) continue
      if (skipped < (wrap.skip ?? 0)) { skipped++; continue }
      segmentTerms(words.slice(i), has, out); return
    }
    if (SCRIPT_RUNNERS.has(cmd) && !w.startsWith('-')) return
    if (SIGNAL_CMDS.has(cmd) && /^-(SIG)?[A-Z0-9]+$/.test(w)) continue
    if (cmd === 'kubectl' && w === '--') { segmentTerms(words.slice(i + 1), has, out); return }
    if (cmd === 'find' && (w === '-exec' || w === '-execdir')) { out.push(`${base} ${w}`); segmentTerms(words.slice(i + 1).filter((x) => x !== '{}' && x !== '\\;' && x !== '+'), has, out); return }
    if (cmd === 'xargs' && !w.startsWith('-')) { segmentTerms(words.slice(i), has, out); return }
    if (w.startsWith('-')) {
      out.push(...optionKeys(base, w, has))
      if (VALUE_OPTS[cmd]?.includes(w)) i++
    }
  }
}

/** 풀이(또는 명령 한 줄)에서 명령과 옵션을 나온 순서대로 한 번씩 뽑는다. has: 사전에 통째로 있는 이름인지 */
export function extractTerms(solution: string, has: (k: string) => boolean): string[] {
  const out: string[] = []
  for (const line of maskQuotesAndComments(solution).split('\n')) {
    for (const seg of line.split(/\|\||&&|\||;|\$\(|`|\)/)) segmentTerms(seg.trim().split(/\s+/).filter(Boolean), has, out)
  }
  return [...new Set(out)]
}

/** 설명·힌트에서 백틱으로 감싼 명령 */
function textTerms(text: string, has: (k: string) => boolean): string[] {
  return [...text.matchAll(/`([^`\n]+)`/g)].flatMap((m) => extractTerms(m[1]!, has))
}

function walk(path: PathQuest[], setId: number, g: Glossary, visit: (q: PathQuest, fresh: string[]) => void): void {
  const has = (k: string) => Object.hasOwn(g, k)
  const seen = new Set<string>()
  for (const q of path) {
    const terms = extractTerms(q.solution, has)
    if (q.setId === setId && q.kind === 'terminal') visit(q, terms.filter((t) => !seen.has(t)))
    if (q.isPublic || q.setId === setId) for (const t of [...terms, ...textTerms(q.text, has)]) seen.add(t)
  }
}

/** 세트의 실습 문제마다 처음 나오는 것(사전에 뜻이 있는 것, 최대 5개) */
export function firstSeenForSet(path: PathQuest[], setId: number, g: Glossary): Map<number, FirstSeen[]> {
  const res = new Map<number, FirstSeen[]>()
  walk(path, setId, g, (q, fresh) => {
    res.set(q.questId, fresh.filter((t) => Object.hasOwn(g, t)).slice(0, MAX_SHOWN).map((term) => ({ term, text: g[term]! })))
  })
  return res
}

const wordIn = (word: string, text: string) =>
  new RegExp(`(^|[^A-Za-z0-9_-])${word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[^A-Za-z0-9_-])`).test(text)

/** 그 문제의 설명·힌트가 이 명령을 소개했는지.
 *  백틱 안 명령은 뽑아낸 명령·옵션 그대로 대조하고, 글에서는 명령을 낱말로, 옵션은 "명령 옵션" 또는 "명령 의 옵션" 처럼 명령 바로 뒤에 붙여 쓴 것만 친다. */
function mentioned(term: string, text: string, has: (k: string) => boolean): boolean {
  if (textTerms(text, has).includes(term)) return true
  const parts = term.split(' ')
  const opt = parts[parts.length - 1]!
  if (!opt.startsWith('-')) return wordIn(term, text)
  const esc = (w: string) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const base = parts.slice(0, -1).join(' ')
  return new RegExp(`(^|[^A-Za-z0-9_-])${esc(base)}\\s*(의|에|에서|에는|에서는)?\\s+${esc(opt)}($|[^A-Za-z0-9_-])`).test(text)
}

/** 점검 명령용: 처음 나오는데 사전에도 없고 그 문제의 설명·힌트에도 없는 것 */
export function untaughtForSet(path: PathQuest[], setId: number, g: Glossary): Array<{ questId: number; terms: string[] }> {
  const res: Array<{ questId: number; terms: string[] }> = []
  walk(path, setId, g, (q, fresh) => {
    const terms = fresh.filter((t) => !Object.hasOwn(g, t) && !mentioned(t, q.text, (k) => Object.hasOwn(g, k)))
    if (terms.length) res.push({ questId: q.questId, terms })
  })
  return res
}

export function loadGlossary(): Glossary {
  return glossaryData as Glossary
}

/** 세트가 속한 분야의 학습 순서. 세트 순서·공개 여부가 바뀌어도 따라가도록 잠깐만 기억한다. */
const CACHE_MS = 10 * 60 * 1000
const pathCache = new Map<string, { at: number; path: PathQuest[] }>()

export async function loadPath(questSetId: number): Promise<PathQuest[]> {
  const [cat] = await db.query('SELECT category FROM quest_set WHERE id = ?', [questSetId])
  const category = (cat as any[])[0]?.category
  if (category === undefined) return []
  const hit = pathCache.get(category)
  if (hit && Date.now() - hit.at < CACHE_MS) return hit.path
  const [rows] = await db.query(
    `SELECT s.id AS setId, q.id AS questId, q.kind,
            -- 코드 편집기 문제의 풀이는 셸 명령이 아니라 파이썬 코드다 (docs/specs/spec_code_editor_quests.md)
            IF(q.code_editor IS NULL, COALESCE(q.solution, ''), '') AS solution,
            CONCAT(COALESCE(q.description, ''), '\n', COALESCE(q.hint, '')) AS text, s.is_public AS isPublic
     FROM quest q JOIN quest_set s ON s.id = q.quest_set_id LEFT JOIN unit u ON u.id = s.unit_id
     WHERE s.category = ?
     ORDER BY COALESCE(u.display_order, 9999), s.display_order, s.id, q.order_index`,
    [category]
  )
  const path = (rows as any[]).map((r) => ({ ...r, isPublic: Boolean(r.isPublic) })) as PathQuest[]
  pathCache.set(category, { at: Date.now(), path })
  return path
}

export async function firstSeenFor(questSetId: number): Promise<Map<number, FirstSeen[]>> {
  return firstSeenForSet(await loadPath(questSetId), questSetId, loadGlossary())
}
