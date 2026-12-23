import { describe, it, expect, vi } from 'vitest'
import { execFileSync } from 'node:child_process'
import { chmodSync, mkdtempSync, mkdirSync, readFileSync, statSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { PassThrough } from 'node:stream'
import type Docker from 'dockerode'
import { MAX_FILE_BYTES, parseFileEditor, readFile, READ_SH, SAVE_SH, versionOf } from './file-edit.js'

const ok = { kind: 'file', files: ['/srv/lab/rag.py'], runs: ['python3 /srv/lab/rag.py "질문"'] }

describe('parseFileEditor', () => {
    it('올바른 값은 그대로, 글(JSON)로 와도 읽는다', () => {
        expect(parseFileEditor(ok)).toEqual(ok)
        expect(parseFileEditor(JSON.stringify(ok))).toEqual(ok)
        expect(parseFileEditor({ kind: 'file', files: ['/srv/a'] })).toEqual({ kind: 'file', files: ['/srv/a'], runs: [] })
    })
    it('함수 문제(kind 없음)와 빈 값은 null', () => {
        expect(parseFileEditor(null)).toBeNull()
        expect(parseFileEditor({ file: '/root/algo/x.py', starter: '' })).toBeNull()
        expect(parseFileEditor('{')).toBeNull()
    })
    it('벗어난 경로·줄바꿈 든 명령은 거절한다', () => {
        vi.spyOn(console, 'warn').mockImplementation(() => {})
        for (const f of ['/srv/../etc/shadow', 'srv/a', '/proc/1/environ', '/srv/a b', '/srv/', '/srv/a;id', '/dev/zero']) expect(parseFileEditor({ ...ok, files: [f] })).toBeNull()
        expect(parseFileEditor({ ...ok, files: [] })).toBeNull()
        expect(parseFileEditor({ ...ok, runs: ['ls\nrm -rf /'] })).toBeNull()
    })
})

// 컨테이너에서 도는 셸 조각을 실제 sh 로 돌려 본다
describe('읽기·저장 셸 조각', () => {
    const dir = mkdtempSync(join(tmpdir(), 'file-edit-'))
    const sh = (script: string, ...args: string[]) => execFileSync('sh', ['-c', script, 'sh', ...args], { encoding: 'utf8', env: { PATH: process.env.PATH, LC_ALL: 'C' } })
    const save = (f: string, text: string, version: string) => sh(SAVE_SH, f, Buffer.from(text).toString('base64'), version).trim()

    it('한글·줄 끝·마지막 줄바꿈 유무를 지키고 실행 권한이 남는다', () => {
        const f = join(dir, 'a.py')
        const before = '한글\r\n\tx = "$HOME `id` \\n"\n끝 줄바꿈 없음'
        writeFileSync(f, before); chmodSync(f, 0o755)
        const out = sh(READ_SH, f)
        expect(out.startsWith('ok\n')).toBe(true)
        expect(Buffer.from(out.slice(3), 'base64').toString()).toBe(before)
        const after = before + '\n새 줄 $(id)\n\n'
        expect(save(f, after, versionOf(Buffer.from(before)))).toBe('saved')
        expect(readFileSync(f, 'utf8')).toBe(after)
        expect(statSync(f).mode & 0o777).toBe(0o755)
    })
    it('읽은 뒤 바뀐 파일은 덮어쓰지 않는다', () => {
        const f = join(dir, 'b.txt')
        writeFileSync(f, '터미널에서 고침')
        expect(save(f, '편집기 글', versionOf(Buffer.from('옛 내용')))).toBe('changed')
        expect(save(f, '편집기 글', '')).toBe('changed')
        expect(readFileSync(f, 'utf8')).toBe('터미널에서 고침')
    })
    it('없는 파일은 none, 처음 저장하면 폴더까지 만든다', () => {
        const f = join(dir, 'new/deep/c.txt')
        expect(sh(READ_SH, f).trim()).toBe('none')
        expect(save(f, '', '')).toBe('saved')
        expect(readFileSync(f, 'utf8')).toBe('')
    })
    it('폴더·장치·너무 큰 파일은 다루지 않고, 한도에 딱 맞는 글은 저장된다', () => {
        mkdirSync(join(dir, 'd')); symlinkSync('/dev/zero', join(dir, 'z'))
        const big = join(dir, 'big'); writeFileSync(big, 'x'.repeat(MAX_FILE_BYTES + 1))
        for (const f of [join(dir, 'd'), join(dir, 'z'), big]) expect(sh(READ_SH, f).trim()).toBe('unsupported')
        expect(save(join(dir, 'z'), 'x', '')).toBe('unsupported')
        expect(save(join(dir, 'max'), 'y'.repeat(MAX_FILE_BYTES), '')).toBe('saved')
        expect(statSync(join(dir, 'max')).size).toBe(MAX_FILE_BYTES)
    })
})

describe('readFile', () => {
    it('출력이 끝없이 오면 끊고 실패한다 (서버 메모리를 채우지 않게)', async () => {
        const stream = new PassThrough()
        const docker = {
            getContainer: () => ({ exec: async () => ({ start: async () => stream }) }),
            modem: { demuxStream: (s: PassThrough, out: PassThrough) => { s.on('data', (c) => out.write(c)) } },
        } as unknown as Docker
        const read = readFile(docker, 'c', '/srv/lab/a')
        const timer = setInterval(() => { if (!stream.destroyed) stream.write(Buffer.alloc(64 * 1024)) }, 1)
        await expect(read).rejects.toThrow('output too large')
        clearInterval(timer)
        expect(stream.destroyed).toBe(true)
    })
})
