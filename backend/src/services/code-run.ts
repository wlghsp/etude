import type Docker from 'dockerode'
import { PassThrough } from 'node:stream'
import { db } from '../db.js'

// 알고리즘 함수 문제 (docs/specs/spec_code_editor_quests.md): 편집기 글을 학습자 컨테이너의 파일에 쓰고, 예시나 숨은 테스트로 solution 을 돌린다.
// 돌리고 비교하는 하네스는 콘텐츠가 갖고 있다(quest.code_editor.run, quest.checks). 여기서는 명령을 실행하고 마지막 줄의 JSON 을 읽는다.

export interface CodeExample { input: Array<[string, string]>; output: string; why: string }
export interface CodeEditor {
    file: string            // 서버 전용: 컨테이너 안 파일 경로
    run: string             // 서버 전용: 예시로 돌리는 셸 명령
    starter: string         // 처음 코드
    examples: CodeExample[] // 화면에 보일 입출력 예와 설명
}

export type CodeTestWhy = 'wrong' | 'error' | 'timeout' | 'missing' | 'type' | 'skipped'
export interface CodeTest {
    group: string   // 예시 | 숨은 | 큰 입력
    ok: boolean
    why?: CodeTestWhy
    ms?: number
    limit?: number  // 시간 초과일 때의 한도(초)
    rep?: string    // 학습자가 반환한 값
    out?: string    // 학습자가 print 로 찍은 글
    err?: string
    input?: Array<[string, string]>
    want?: string
}

export const MAX_CODE_BYTES = 64 * 1024
const MAX_OUTPUT_BYTES = 1024 * 1024 // 하네스 출력은 몇십 KB 다. 이보다 크면 정상 결과가 아니다
const EXEC_TIMEOUT_MS = 15000 // 채점 한도(quest.ts execCheck)와 같다

// 경로는 DB 값이지만 셸 없이 인자로 넘기더라도 모양을 한 번 더 좁힌다 (알고리즘 분야는 /root/algo/<이름>.py)
const FILE_RE = /^\/root\/algo\/[A-Za-z0-9_]+\.py$/

const isPair = (v: unknown): v is [string, string] => Array.isArray(v) && v.length === 2 && v.every((x) => typeof x === 'string')
const isExample = (v: any): v is CodeExample => Boolean(v) && Array.isArray(v.input) && v.input.every(isPair) && typeof v.output === 'string' && typeof v.why === 'string'

function badEditor(why: string): null {
    console.warn('[code] code_editor 를 편집기 문제로 보지 않습니다:', why)
    return null
}

export function parseCodeEditor(raw: unknown): CodeEditor | null {
    if (raw == null) return null
    try {
        const v = typeof raw === 'string' ? JSON.parse(raw) : raw
        if (!v || typeof v !== 'object') return badEditor('객체가 아님')
        const { kind, file, run, starter, examples } = v as Record<string, unknown>
        if (kind !== undefined) return null // 다른 모양의 편집기 문제 (예: kind "file")
        if (typeof file !== 'string' || !FILE_RE.test(file)) return badEditor('file 이 /root/algo/<이름>.py 가 아님')
        if (typeof run !== 'string' || typeof starter !== 'string' || !Array.isArray(examples) || !examples.every(isExample)) return badEditor('run·starter·examples 모양이 다름')
        return { file, run, starter, examples }
    } catch { return badEditor('JSON 이 깨짐') }
}

export async function getCodeEditor(questId: number): Promise<CodeEditor | null> {
    const [rows] = await db.query<any[]>('SELECT code_editor FROM quest WHERE id = ?', [questId])
    return rows.length ? parseCodeEditor(rows[0].code_editor) : null
}

// 컨테이너 안에서 코드를 파일로 쓰는 작은 파이썬 (따옴표·한글이 깨지지 않게 base64 인자로 넘긴다)
const SAVER = `import sys, os, base64
f = sys.argv[1]
os.makedirs(os.path.dirname(f), exist_ok=True)
with open(f, 'wb') as h:
    h.write(base64.b64decode(sys.argv[2]))
print('saved')
`

export function saveCmd(editor: Pick<CodeEditor, 'file'>, code: string): string[] {
    return ['python3', '-I', '-c', SAVER, editor.file, Buffer.from(code, 'utf8').toString('base64')]
}

/** 하네스가 찍은 마지막 줄 JSON 을 읽는다. 모양이 다르면 null */
export function parseTests(text: string): CodeTest[] | null {
    let v: any
    try { v = JSON.parse(text.trim().split('\n').pop() ?? '') } catch { return null }
    if (!v || !Array.isArray(v.tests) || v.tests.length === 0) return null
    if (!v.tests.every((t: any) => t && typeof t.group === 'string' && typeof t.ok === 'boolean')) return null
    return v.tests.map(cleanTest)
}

// 결과에는 학습자 코드가 만든 값이 섞여 있다. 아는 필드만, 맞는 모양일 때만 화면으로 보낸다
const WHYS: readonly unknown[] = ['wrong', 'error', 'timeout', 'missing', 'type', 'skipped'] satisfies CodeTestWhy[]
const MAX_TEXT = 4000
function cleanTest(t: any): CodeTest {
    const r: CodeTest = { group: t.group.slice(0, 20), ok: t.ok }
    if (WHYS.includes(t.why)) r.why = t.why
    for (const k of ['ms', 'limit'] as const) if (typeof t[k] === 'number') r[k] = t[k]
    for (const k of ['rep', 'out', 'err', 'want'] as const) if (typeof t[k] === 'string') r[k] = t[k].slice(0, MAX_TEXT)
    if (Array.isArray(t.input) && t.input.every(isPair)) r.input = t.input
    return r
}

export interface RunResult { saved: true; tests?: CodeTest[] }

// 다중화 스트림에서 표준출력만 모은다. 시간 안에 안 끝나면 null.
async function execCapture(docker: Docker, containerId: string, cmd: string[], timeoutMs: number): Promise<string | null> {
    const exec = await docker.getContainer(containerId).exec({ Cmd: cmd, AttachStdout: true, AttachStderr: true, Env: ['LANG=C.UTF-8'] })
    const stream: NodeJS.ReadableStream = await exec.start({ hijack: true, stdin: false }) as any
    const out = new PassThrough()
    const err = new PassThrough()
    const chunks: Buffer[] = []
    let size = 0
    out.on('data', (c: Buffer) => { size += c.length; if (size <= MAX_OUTPUT_BYTES) chunks.push(c); else (stream as any).destroy?.() })
    err.resume()
    docker.modem.demuxStream(stream, out, err)
    let timer: NodeJS.Timeout | undefined
    const how = await new Promise<'end' | 'error' | 'timeout'>((resolve) => {
        stream.on('end', () => resolve('end'))
        stream.on('error', () => resolve('error'))
        stream.on('close', () => resolve('error')) // 출력이 너무 커서 끊은 경우 ('end' 가 먼저 오면 그쪽이 이긴다)
        timer = setTimeout(() => resolve('timeout'), timeoutMs)
    })
    clearTimeout(timer)
    if (how !== 'end') { ;(stream as any).destroy?.(); return null }
    return Buffer.concat(chunks).toString('utf8')
}

/** 채점: 숨은 테스트까지 돌린다. 시간 안에 못 끝내거나 결과를 읽지 못하면 null */
export async function runTests(docker: Docker, containerId: string, cmd: string[]): Promise<CodeTest[] | null> {
    const text = await execCapture(docker, containerId, cmd, EXEC_TIMEOUT_MS)
    return text === null ? null : parseTests(text)
}

// 컨테이너마다 한 번에 하나만 (코드 실행을 여러 번 눌러 쌓이지 않게)
const busy = new Set<string>()

export class CodeBusyError extends Error {}
export class CodeRunError extends Error {}

export async function saveAndRun(docker: Docker, containerId: string, editor: CodeEditor, code: string, run: boolean): Promise<RunResult> {
    if (busy.has(containerId)) throw new CodeBusyError('busy')
    busy.add(containerId)
    try {
        const saved = await execCapture(docker, containerId, saveCmd(editor, code), EXEC_TIMEOUT_MS)
        if (saved?.trim() !== 'saved') throw new CodeRunError('not saved')
        if (!run) return { saved: true }
        const tests = await runTests(docker, containerId, ['sh', '-c', editor.run])
        if (!tests) throw new CodeRunError('no result')
        return { saved: true, tests }
    } finally {
        busy.delete(containerId)
    }
}
