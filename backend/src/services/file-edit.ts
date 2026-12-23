import { createHash } from 'node:crypto'
import { PassThrough } from 'node:stream'
import type Docker from 'dockerode'
import { db } from '../db.js'

// 파일 편집기 문제 (docs/specs/spec_file_editor_quests.md): 학습자 컨테이너의 정해진 파일을 읽고 저장한다.
// 실행은 학습자 터미널이 하고 채점은 기존 /grade 가 한다. 여기서 임의 명령을 받지 않는다.

export interface FileEditor {
    kind: 'file'
    files: string[] // 편집기에 열 파일 (컨테이너 안 절대 경로)
    runs: string[]  // "실행" 버튼이 터미널에 대신 쳐 줄 한 줄 명령
}

export const MAX_FILE_BYTES = 64 * 1024
const EXEC_TIMEOUT_MS = 10_000
const MAX_OUTPUT_BYTES = 128 * 1024 // 64KiB 의 base64 와 상태 줄

const FILE_RE = /^\/(srv|root|home|opt|etc|var|tmp)(\/[A-Za-z0-9._-]+)+$/
const goodFile = (f: unknown): f is string => typeof f === 'string' && FILE_RE.test(f) && !f.split('/').includes('..')
const goodRun = (r: unknown): r is string => typeof r === 'string' && r.trim() !== '' && !/[\x00-\x1f\x7f]/.test(r)

export function parseFileEditor(raw: unknown): FileEditor | null {
    if (raw == null) return null
    let v: any
    try { v = typeof raw === 'string' ? JSON.parse(raw) : raw } catch { return null }
    if (!v || typeof v !== 'object' || v.kind !== 'file') return null
    const files = v.files, runs = v.runs ?? []
    if (!Array.isArray(files) || files.length < 1 || files.length > 4 || !files.every(goodFile)
        || !Array.isArray(runs) || runs.length > 5 || !runs.every(goodRun)) {
        console.warn('[file] code_editor 의 files·runs 가 올바르지 않아 파일 문제로 보지 않습니다:', JSON.stringify(v).slice(0, 300))
        return null
    }
    return { kind: 'file', files, runs }
}

export async function getFileEditor(questId: number): Promise<FileEditor | null> {
    const [rows] = await db.query<any[]>('SELECT code_editor FROM quest WHERE id = ?', [questId])
    return rows.length ? parseFileEditor(rows[0].code_editor) : null
}

export const versionOf = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex')

// python3 가 없는 샌드박스에서도 돌도록 sh·base64·sha256sum 만 쓴다. 값은 모두 인자로 넘긴다(셸이 다시 풀지 않는다).
export const READ_SH = `f=$1
if [ ! -e "$f" ] && [ ! -L "$f" ]; then echo none; exit 0; fi
if [ ! -f "$f" ]; then echo unsupported; exit 0; fi
if [ "$(wc -c < "$f")" -gt ${MAX_FILE_BYTES} ]; then echo unsupported; exit 0; fi
echo ok
head -c ${MAX_FILE_BYTES} "$f" | base64`

// 지금 내용이 읽었을 때와 같을 때만 쓴다. 덮어쓰기(>)라 권한·소유자가 그대로다
export const SAVE_SH = `f=$1
cur=
if [ -e "$f" ] || [ -L "$f" ]; then
  if [ ! -f "$f" ]; then echo unsupported; exit 0; fi
  cur=$(sha256sum < "$f" | cut -d ' ' -f 1)
fi
if [ "$cur" != "$3" ]; then echo changed; exit 0; fi
mkdir -p "$(dirname "$f")" && printf %s "$2" | base64 -d > "$f" && echo saved`

export class FileChangedError extends Error {}
export class FileUnsupportedError extends Error {}

async function execText(docker: Docker, containerId: string, cmd: string[]): Promise<string> {
    const exec = await docker.getContainer(containerId).exec({ Cmd: cmd, AttachStdout: true, AttachStderr: true, Env: ['LC_ALL=C'] })
    const stream: NodeJS.ReadableStream = await exec.start({ hijack: true, stdin: false }) as any
    const out = new PassThrough(), err = new PassThrough()
    const chunks: Buffer[] = []
    // 컨테이너 안의 head·base64 는 학습자가 바꿀 수 있다. 출력이 끝없이 와도 서버 메모리를 채우지 않게 끊는다
    let size = 0
    out.on('data', (c: Buffer) => {
        size += c.length
        if (size > MAX_OUTPUT_BYTES) { ;(stream as any).destroy?.(new Error('output too large')); return }
        chunks.push(c)
    })
    err.resume()
    docker.modem.demuxStream(stream, out, err)
    let timer: NodeJS.Timeout | undefined
    try {
        await new Promise<void>((resolve, reject) => {
            stream.on('end', () => resolve())
            stream.on('error', reject)
            timer = setTimeout(() => reject(new Error('timeout')), EXEC_TIMEOUT_MS)
        })
    } catch (e) {
        ;(stream as any).destroy?.()
        throw e
    } finally {
        clearTimeout(timer)
    }
    return Buffer.concat(chunks).toString('utf8')
}

export async function readFile(docker: Docker, containerId: string, path: string): Promise<{ text: string; version: string }> {
    const out = await execText(docker, containerId, ['sh', '-c', READ_SH, 'sh', path])
    const cut = out.indexOf('\n')
    const status = cut < 0 ? out : out.slice(0, cut)
    if (status === 'none') return { text: '', version: '' }
    if (status === 'unsupported') throw new FileUnsupportedError(path)
    if (status !== 'ok') throw new Error('bad output')
    const bytes = Buffer.from(out.slice(cut + 1), 'base64')
    // 글이 아닌 파일을 글로 바꿔 저장하면 망가진다
    let text: string
    try { text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes) } catch { throw new FileUnsupportedError(path) }
    return { text, version: versionOf(bytes) }
}

export async function saveFile(docker: Docker, containerId: string, path: string, text: string, version: string): Promise<{ version: string }> {
    const bytes = Buffer.from(text, 'utf8')
    const status = (await execText(docker, containerId, ['sh', '-c', SAVE_SH, 'sh', path, bytes.toString('base64'), version])).trim()
    if (status === 'changed') throw new FileChangedError(path)
    if (status === 'unsupported') throw new FileUnsupportedError(path)
    if (status !== 'saved') throw new Error('not saved')
    return { version: versionOf(bytes) }
}
