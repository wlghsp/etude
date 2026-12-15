import { describe, it, expect } from 'vitest'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseCodeEditor, runnerCmd, type CodeEditor } from './code-run.js'

const ok = { file: '/root/algo/busiest_window.py', stdin: '1 1\n7\n', expected: '1 7', starter: 'import sys\n' }

describe('parseCodeEditor', () => {
    it('네 값이 모두 있으면 읽는다 (문자열·객체 모두)', () => {
        expect(parseCodeEditor(JSON.stringify(ok))).toEqual(ok)
        expect(parseCodeEditor(ok)).toEqual(ok)
    })
    it('없거나 모양이 틀리면 null', () => {
        expect(parseCodeEditor(null)).toBeNull()
        expect(parseCodeEditor('not json')).toBeNull()
        expect(parseCodeEditor({ ...ok, stdin: 3 })).toBeNull()
        expect(parseCodeEditor({ ...ok, starter: undefined })).toBeNull()
    })
    it('파일 경로는 /root/algo/<이름>.py 만', () => {
        for (const file of ['/etc/passwd', '/root/algo/../x.py', '/root/algo/a b.py', '/root/algo/x.sh', 'relative.py']) {
            expect(parseCodeEditor({ ...ok, file })).toBeNull()
        }
    })
})

// 컨테이너 안에서 도는 파이썬을 이 머신의 python3 로 직접 돌려 본다 (경로만 임시 폴더로)
function runLocal(code: string, stdin: string, run: boolean) {
    const dir = mkdtempSync(join(tmpdir(), 'code-run-'))
    const file = join(dir, 'sub', 'sol.py')
    const e: CodeEditor = { file, stdin, expected: '', starter: '' }
    const [cmd, ...args] = runnerCmd(e, code, run)
    const out = execFileSync(cmd, args, { encoding: 'utf8', timeout: 20000 })
    return { r: JSON.parse(out.trim().split('\n').pop()!), file }
}

describe('RUNNER (컨테이너 안 실행 스크립트)', () => {
    it('저장만: 폴더를 만들고 코드를 그대로 쓴다 (한글 포함)', () => {
        const code = "print('안녕')\n"
        const { r, file } = runLocal(code, '', false)
        expect(r).toEqual({ saved: true })
        expect(readFileSync(file, 'utf8')).toBe(code)
    })
    it('실행: 예시 입력을 표준 입력으로 주고 출력·종료 코드를 돌려준다', () => {
        const { r } = runLocal('import sys\nprint(sum(int(x) for x in sys.stdin.read().split()))\n', '1 2\n3\n', true)
        expect(r.stdout).toBe('6\n')
        expect(r.exitCode).toBe(0)
        expect(r.timedOut).toBe(false)
    })
    it('예외는 stderr 와 0 이 아닌 종료 코드로', () => {
        const { r } = runLocal('raise ValueError("bad")\n', '', true)
        expect(r.exitCode).not.toBe(0)
        expect(r.stderr).toContain('ValueError: bad')
    })
    it('5초를 넘으면 멈추고 timedOut', () => {
        const { r } = runLocal('import time\nprint("a", flush=True)\ntime.sleep(30)\n', '', true)
        expect(r.timedOut).toBe(true)
        expect(r.exitCode).toBeNull()
    }, 15000)
    it('출력은 20,000자까지만', () => {
        const { r } = runLocal('print("x" * 100000)\n', '', true)
        expect(r.stdout.length).toBe(20000)
    })
})

// 컨테이너마다 하나만: 앞 실행이 끝나기 전 두 번째 요청은 CodeBusyError, 끝나면 다시 된다
describe('saveAndRun', () => {
    it('같은 컨테이너의 동시 실행은 거절하고, 끝나면 다시 받는다', async () => {
        const { PassThrough } = await import('node:stream')
        const { saveAndRun, CodeBusyError } = await import('./code-run.js')
        let stream: InstanceType<typeof PassThrough> | null = null
        const docker = {
            getContainer: () => ({ exec: async () => ({ start: async () => (stream = new PassThrough()) }) }),
            modem: { demuxStream: (s: any, out: any) => s.on('data', (c: Buffer) => out.write(c)) },
        } as any
        const first = saveAndRun(docker, 'c1', ok, 'print(1)', false)
        await new Promise((r) => setTimeout(r, 10))
        await expect(saveAndRun(docker, 'c1', ok, 'print(1)', false)).rejects.toBeInstanceOf(CodeBusyError)
        stream!.end('{"saved": true}\n')
        await expect(first).resolves.toEqual({ saved: true })
        const again = saveAndRun(docker, 'c1', ok, 'x', true)
        await new Promise((r) => setTimeout(r, 10))
        stream!.end('{"saved": true, "stdout": "1\\n", "stderr": "", "exitCode": 0, "timedOut": false, "ms": 3}\n')
        await expect(again).resolves.toMatchObject({ saved: true, stdout: '1\n', exitCode: 0, timedOut: false })
    })
})

describe('RUNNER 시간 초과 정리', () => {
    it('자식 프로세스가 출력 파이프를 쥐고 있어도 5초 남짓에 끝난다', () => {
        const t0 = Date.now()
        const { r } = runLocal('import subprocess, time\nsubprocess.Popen(["sleep", "60"])\ntime.sleep(60)\n', '', true)
        expect(r.timedOut).toBe(true)
        expect(Date.now() - t0).toBeLessThan(9000)
    }, 20000)
})
