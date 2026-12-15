import type Docker from 'dockerode'
import { PassThrough } from 'node:stream'
import { db } from '../db.js'

// 코드 편집기 문제 (docs/specs/spec_code_editor_quests.md): 편집기 글을 학습자 컨테이너의 파일에 쓰고, 원하면 예시 입력으로 돌린다.
// 채점은 기존 /grade 가 한다. 여기서는 저장과 예시 실행만 한다.

export interface CodeEditor {
    file: string     // 서버 전용: 컨테이너 안 파일 경로
    stdin: string    // 예시 입력 (화면에 공개)
    expected: string // 예시 출력 (화면에 공개)
    starter: string  // 처음 코드 (화면에 공개)
}

export const MAX_CODE_BYTES = 64 * 1024
export const RUN_TIMEOUT_SEC = 5
const OUTPUT_LIMIT = 20000
const EXEC_TIMEOUT_MS = (RUN_TIMEOUT_SEC + 5) * 1000

// 경로는 DB 값이지만 셸 없이 인자로 넘기더라도 모양을 한 번 더 좁힌다 (알고리즘 분야는 /root/algo/<이름>.py)
const FILE_RE = /^\/root\/algo\/[A-Za-z0-9_]+\.py$/

export function parseCodeEditor(raw: unknown): CodeEditor | null {
    if (raw == null) return null
    try {
        const v = typeof raw === 'string' ? JSON.parse(raw) : raw
        if (!v || typeof v !== 'object') return null
        const { file, stdin, expected, starter } = v as Record<string, unknown>
        if (typeof file !== 'string' || !FILE_RE.test(file)) { console.warn('[code] code_editor 의 file 이 /root/algo/<이름>.py 가 아니라 편집기 문제로 보지 않습니다:', file); return null }
        if (typeof stdin !== 'string' || typeof expected !== 'string' || typeof starter !== 'string') return null
        return { file, stdin, expected, starter }
    } catch { return null }
}

export async function getCodeEditor(questId: number): Promise<CodeEditor | null> {
    const [rows] = await db.query<any[]>('SELECT code_editor FROM quest WHERE id = ?', [questId])
    return rows.length ? parseCodeEditor(rows[0].code_editor) : null
}

// 컨테이너 안에서 도는 작은 파이썬. 파일을 쓰고, run 이면 예시 입력으로 돌려 결과를 JSON 한 줄로 찍는다.
// -I 로 돌려 학습자 폴더의 같은 이름 모듈(json.py 등)을 읽지 않는다. 학습자 코드는 터미널과 같은 사용자로 돈다.
export const RUNNER = `import sys, os, base64, json, subprocess, time
f, run = sys.argv[1], sys.argv[4] == '1'
code, inp = base64.b64decode(sys.argv[2]), base64.b64decode(sys.argv[3])
d = os.path.dirname(f)
os.makedirs(d, exist_ok=True)
with open(f, 'wb') as h:
    h.write(code)
if not run:
    print(json.dumps({'saved': True})); sys.exit(0)
L = ${OUTPUT_LIMIT}
def txt(b):
    return (b or b'').decode('utf-8', 'replace')[:L]
t = time.time()
p = subprocess.Popen(['python3', f], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=d, start_new_session=True)
try:
    out, err = p.communicate(inp, timeout=${RUN_TIMEOUT_SEC})
    r = {'stdout': txt(out), 'stderr': txt(err), 'exitCode': p.returncode, 'timedOut': False}
except subprocess.TimeoutExpired:
    # 학습자 코드가 만든 자식 프로세스까지 프로세스 그룹째 끝낸다 (파이프를 쥔 손자가 남아 기다리지 않게)
    try:
        os.killpg(p.pid, 9)
    except OSError:
        pass
    out, err = p.communicate()
    r = {'stdout': txt(out), 'stderr': txt(err), 'exitCode': None, 'timedOut': True}
r['saved'] = True
r['ms'] = int((time.time() - t) * 1000)
print(json.dumps(r))
`

const b64 = (s: string) => Buffer.from(s, 'utf8').toString('base64')

export function runnerCmd(editor: CodeEditor, code: string, run: boolean): string[] {
    return ['python3', '-I', '-c', RUNNER, editor.file, b64(code), b64(editor.stdin), run ? '1' : '0']
}

export interface RunResult {
    saved: true
    stdout?: string
    stderr?: string
    exitCode?: number | null
    timedOut?: boolean
    ms?: number
}

// 다중화 스트림에서 표준출력만 모은다. 시간 안에 안 끝나면 null.
async function execCapture(docker: Docker, containerId: string, cmd: string[], timeoutMs: number): Promise<string | null> {
    const exec = await docker.getContainer(containerId).exec({ Cmd: cmd, AttachStdout: true, AttachStderr: true, Env: ['LANG=C.UTF-8'] })
    const stream: NodeJS.ReadableStream = await exec.start({ hijack: true, stdin: false }) as any
    const out = new PassThrough()
    const err = new PassThrough()
    const chunks: Buffer[] = []
    out.on('data', (c: Buffer) => chunks.push(c))
    err.resume()
    docker.modem.demuxStream(stream, out, err)
    let timer: NodeJS.Timeout | undefined
    const how = await new Promise<'end' | 'error' | 'timeout'>((resolve) => {
        stream.on('end', () => resolve('end'))
        stream.on('error', () => resolve('error'))
        timer = setTimeout(() => resolve('timeout'), timeoutMs)
    })
    clearTimeout(timer)
    if (how !== 'end') { ;(stream as any).destroy?.(); return null }
    return Buffer.concat(chunks).toString('utf8')
}

// 컨테이너마다 한 번에 하나만 (예시 실행을 여러 번 눌러 쌓이지 않게)
const busy = new Set<string>()

export class CodeBusyError extends Error {}
export class CodeRunError extends Error {}

export async function saveAndRun(docker: Docker, containerId: string, editor: CodeEditor, code: string, run: boolean): Promise<RunResult> {
    if (busy.has(containerId)) throw new CodeBusyError('busy')
    busy.add(containerId)
    try {
        const text = await execCapture(docker, containerId, runnerCmd(editor, code, run), EXEC_TIMEOUT_MS)
        if (text === null) throw new CodeRunError('timeout')
        const line = text.trim().split('\n').pop() ?? ''
        let r: any
        try { r = JSON.parse(line) } catch { throw new CodeRunError('bad output') }
        if (!r || r.saved !== true) throw new CodeRunError('not saved')
        if (!run) return { saved: true }
        return {
            saved: true,
            stdout: String(r.stdout ?? ''),
            stderr: String(r.stderr ?? ''),
            exitCode: typeof r.exitCode === 'number' ? r.exitCode : null,
            timedOut: r.timedOut === true,
            ms: typeof r.ms === 'number' ? r.ms : 0,
        }
    } finally {
        busy.delete(containerId)
    }
}
