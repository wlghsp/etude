import { describe, it, expect } from 'vitest'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { PassThrough } from 'node:stream'
import { CodeBusyError, CodeRunError, parseCodeEditor, parseTests, saveAndRun, saveCmd } from './code-run.js'

const ok = {
    file: '/root/algo/swapped_logs.py', run: 'echo hi', starter: 'def solution(logs):\n',
    examples: [{ input: [['logs', '[2, 1]']] as Array<[string, string]>, output: '1', why: '2 가 먼저' }],
}

describe('parseCodeEditor', () => {
    it('네 값이 모두 있으면 읽는다 (문자열·객체 모두)', () => {
        expect(parseCodeEditor(JSON.stringify(ok))).toEqual(ok)
        expect(parseCodeEditor(ok)).toEqual(ok)
    })
    it('없거나 모양이 틀리면 null (옛 표준 입력 방식 포함)', () => {
        expect(parseCodeEditor(null)).toBeNull()
        expect(parseCodeEditor('not json')).toBeNull()
        expect(parseCodeEditor({ file: ok.file, stdin: '1', expected: '1', starter: '' })).toBeNull()
        expect(parseCodeEditor({ ...ok, starter: undefined })).toBeNull()
        expect(parseCodeEditor({ ...ok, examples: [{ input: [['a']], output: '1', why: '' }] })).toBeNull()
    })
    it('다른 모양의 편집기 문제(kind)는 함수 문제로 보지 않는다', () => {
        expect(parseCodeEditor({ ...ok, kind: 'file' })).toBeNull()
    })
    it('파일 경로는 /root/algo/<이름>.py 만', () => {
        for (const file of ['/etc/passwd', '/root/algo/../x.py', '/root/algo/a b.py', '/root/algo/x.sh', 'relative.py']) {
            expect(parseCodeEditor({ ...ok, file })).toBeNull()
        }
    })
})

describe('saveCmd', () => {
    it('폴더를 만들고 코드를 그대로 쓴다 (한글·따옴표 포함)', () => {
        const file = join(mkdtempSync(join(tmpdir(), 'code-run-')), 'sub', 'sol.py')
        const code = `def solution(a):\n    return '안녕 "$HOME"'\n`
        const [cmd, ...args] = saveCmd({ file }, code)
        expect(execFileSync(cmd!, args, { encoding: 'utf8' }).trim()).toBe('saved')
        expect(readFileSync(file, 'utf8')).toBe(code)
    })
})

describe('parseTests', () => {
    it('마지막 줄의 JSON 을 읽는다', () => {
        expect(parseTests('noise\n{"tests": [{"group": "예시", "ok": true}]}\n')).toEqual([{ group: '예시', ok: true }])
    })
    it('읽을 수 없거나 비면 null (통과로 치지 않게)', () => {
        for (const t of ['', 'x', '{}', '{"tests": []}', '{"tests": [{"ok": 1}]}']) expect(parseTests(t)).toBeNull()
    })
})

describe('parseTests 가 화면으로 보내는 것', () => {
    it('아는 필드만, 맞는 모양일 때만 남기고 긴 글은 자른다', () => {
        const t = { group: '숨은', ok: false, why: 'hack', ms: 'x', err: 'e'.repeat(9000), rep: { a: 1 }, input: [['n', 3]], secret: 1 }
        const [r] = parseTests(JSON.stringify({ tests: [t] }))!
        expect(r).toEqual({ group: '숨은', ok: false, err: 'e'.repeat(4000) })
    })
})

describe('saveAndRun', () => {
    // 실행할 때마다 스트림을 하나씩 내준다. finish(글) 이 그 실행을 끝낸다
    function fakeDocker() {
        const cmds: string[][] = []
        let stream: PassThrough | null = null
        const docker = {
            getContainer: () => ({ exec: async (o: { Cmd: string[] }) => { cmds.push(o.Cmd); return { start: async () => (stream = new PassThrough()) } } }),
            modem: { demuxStream: (s: any, out: any) => s.on('data', (c: Buffer) => out.write(c)) },
        } as any
        const finish = async (text: string) => { await new Promise((r) => setTimeout(r, 10)); stream!.end(text) }
        return { docker, cmds, finish }
    }
    it('저장하고, run 이면 예시 명령을 돌려 테스트 결과를 돌려준다', async () => {
        const { docker, cmds, finish } = fakeDocker()
        const p = saveAndRun(docker, 'c1', ok, 'x', true)
        await finish('saved\n')
        await finish('{"tests": [{"group": "예시", "ok": false, "why": "wrong"}]}\n')
        await expect(p).resolves.toEqual({ saved: true, tests: [{ group: '예시', ok: false, why: 'wrong' }] })
        expect(cmds[1]).toEqual(['sh', '-c', 'echo hi'])
    })
    it('같은 컨테이너의 동시 실행은 거절하고, 끝나면 다시 받는다', async () => {
        const { docker, finish } = fakeDocker()
        const first = saveAndRun(docker, 'c1', ok, 'x', false)
        await expect(saveAndRun(docker, 'c1', ok, 'x', false)).rejects.toBeInstanceOf(CodeBusyError)
        await finish('saved\n')
        await expect(first).resolves.toEqual({ saved: true })
        const again = saveAndRun(docker, 'c1', ok, 'x', false)
        await finish('saved\n')
        await expect(again).resolves.toEqual({ saved: true })
    })
    it('출력이 1MB 를 넘으면 끊고 오류', async () => {
        const { docker, finish } = fakeDocker()
        const p = saveAndRun(docker, 'c1', ok, 'x', true)
        const checked = expect(p).rejects.toBeInstanceOf(CodeRunError)
        await finish('saved\n')
        await finish('x'.repeat(1024 * 1024 + 1) + '\n{"tests": [{"group": "예시", "ok": true}]}\n')
        await checked
    })
    it('저장이 안 되면 실행하지 않고 오류', async () => {
        const { docker, cmds, finish } = fakeDocker()
        const p = saveAndRun(docker, 'c1', ok, 'x', true)
        const checked = expect(p).rejects.toBeInstanceOf(CodeRunError)
        await finish('')
        await checked
        expect(cmds.length).toBe(1)
    })
})
