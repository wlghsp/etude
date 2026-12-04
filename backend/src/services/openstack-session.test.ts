import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import {
    createOsSession, destroyOsSession, listOsSessions, endOsSession, sweepOsSessions, installOsCredentials,
    newOsSessionName, osSessionCmd, type OsExec,
} from './openstack-session.js'

// 명세: docs/specs/spec_openstack_lab.md 3·4절, 수용 조건 5·7

const NAME = 'etude-s-abcdef12'
const PASSWORD = 'Secr3tPassw0rdSecr3tPass'
const CLOUD = {
    auth: {
        auth_url: 'http://10.250.0.1:5001/v3', username: NAME, password: PASSWORD, project_name: NAME,
        user_domain_name: 'Default', project_domain_name: 'Default',
    },
    region_name: 'RegionOne', interface: 'public', identity_api_version: 3,
}

// 관리 도구 호출을 기록하는 가짜. 동작(create/delete/list)별로 결과를 정한다.
function fakeExec(results: Partial<Record<string, { code: number | null; stdout?: string } | Error | (() => Promise<{ code: number | null; stdout?: string }>)>> = {}) {
    const calls: string[][] = []
    const exec: OsExec = async (args) => {
        calls.push(args)
        const r = results[args[0]]
        if (r instanceof Error) throw r
        const v = typeof r === 'function' ? await r() : r ?? { code: 0, stdout: args[0] === 'list' ? '[]' : '' }
        return { code: v.code, stdout: v.stdout ?? '', stderr: '' }
    }
    return { exec, calls }
}

const created = { create: { code: 0, stdout: JSON.stringify({ cloud: CLOUD }) + '\n' } }

describe('세션 이름', () => {
    it('앱은 etude-s-, 검증은 etude-v- 에 16진수 8자', () => {
        expect(newOsSessionName('s')).toMatch(/^etude-s-[a-f0-9]{8}$/)
        expect(newOsSessionName('v')).toMatch(/^etude-v-[a-f0-9]{8}$/)
        expect(newOsSessionName('s')).not.toBe(newOsSessionName('s'))
    })

    it('관리 도구 명령은 셸 없이 인자 배열이다', () => {
        expect(osSessionCmd(['create', NAME])).toEqual(['etude-os-session', 'create', NAME])
    })
})

describe('createOsSession', () => {
    let logs: string[]
    beforeEach(() => {
        logs = []
        for (const m of ['log', 'info', 'warn', 'error', 'debug'] as const) {
            vi.spyOn(console, m).mockImplementation((...a: unknown[]) => { logs.push(a.map(String).join(' ')) })
        }
    })
    afterEach(() => vi.restoreAllMocks())

    it('이름 형식이 틀리면 관리 도구를 부르지 않고 실패한다', async () => {
        for (const bad of ['etude-x-abcdef12', 'etude-s-ABCDEF12', 'etude-s-abcdef1', 'etude-s-abcdef12\n', 'etude-s-abcdef12 x', '; rm -rf /']) {
            const { exec, calls } = fakeExec(created)
            await expect(createOsSession(bad, exec)).rejects.toThrow()
            expect(calls).toEqual([])
        }
    })

    it('create <이름> 만 부르고, 결과에서 clouds.yaml 과 openrc 를 만든다', async () => {
        const { exec, calls } = fakeExec(created)
        const creds = await createOsSession(NAME, exec)
        expect(calls).toEqual([['create', NAME]])
        expect(creds.cloudsYaml).toContain('clouds:')
        expect(creds.cloudsYaml).toContain('etude:')
        expect(creds.cloudsYaml).toContain(PASSWORD)
        expect(creds.cloudsYaml).toContain('http://10.250.0.1:5001/v3')
        expect(creds.openrc).toContain(`export OS_AUTH_URL='http://10.250.0.1:5001/v3'`)
        expect(creds.openrc).toContain(`export OS_USERNAME='${NAME}'`)
        expect(creds.openrc).toContain(`export OS_PASSWORD='${PASSWORD}'`)
        expect(creds.openrc).toContain(`export OS_PROJECT_NAME='${NAME}'`)
        expect(creds.openrc).toContain(`export OS_INTERFACE='public'`)
    })

    it('관리 도구 인자에 비밀번호가 없고, 결과를 로그에 쓰지 않는다', async () => {
        const { exec, calls } = fakeExec(created)
        await createOsSession(NAME, exec)
        expect(JSON.stringify(calls)).not.toContain(PASSWORD)
        expect(logs.join('\n')).not.toContain(PASSWORD)
    })

    it('종료 코드가 0 이 아니거나 출력이 JSON 이 아니면 실패하고, 그때도 출력을 로그에 쓰지 않는다', async () => {
        const bad = fakeExec({ create: { code: 1, stdout: PASSWORD } })
        await expect(createOsSession(NAME, bad.exec)).rejects.toThrow()
        const garbage = fakeExec({ create: { code: 0, stdout: `not json ${PASSWORD}` } })
        await expect(createOsSession(NAME, garbage.exec)).rejects.toThrow()
        const noCloud = fakeExec({ create: { code: 0, stdout: '{}' } })
        await expect(createOsSession(NAME, noCloud.exec)).rejects.toThrow()
        expect(logs.join('\n')).not.toContain(PASSWORD)
    })

    it('제한 시간 안에 끝나지 않으면 실패한다', async () => {
        const { exec } = fakeExec({ create: () => new Promise(() => {}) })
        await expect(createOsSession(NAME, exec, 50)).rejects.toThrow()
    })
})

describe('destroyOsSession / listOsSessions', () => {
    it('delete <이름> 을 부르고, 0 이 아니면 실패한다', async () => {
        const ok = fakeExec()
        await destroyOsSession(NAME, ok.exec)
        expect(ok.calls).toEqual([['delete', NAME]])
        const bad = fakeExec({ delete: { code: 2 } })
        await expect(destroyOsSession(NAME, bad.exec)).rejects.toThrow()
    })

    it('이름 형식이 틀리면 delete 를 부르지 않는다', async () => {
        const { exec, calls } = fakeExec()
        await expect(destroyOsSession('quest-abc', exec)).rejects.toThrow()
        expect(calls).toEqual([])
    })

    it('list 결과를 이름과 생성 시각으로 읽는다', async () => {
        const { exec } = fakeExec({ list: { code: 0, stdout: JSON.stringify([{ name: NAME, created: 100 }, { name: 'etude-s-00000000', created: null }]) } })
        expect(await listOsSessions(exec)).toEqual([{ name: NAME, created: 100 }, { name: 'etude-s-00000000', created: null }])
    })
})

describe('installOsCredentials', () => {
    it('자격 파일 두 개를 권한 600 으로 쓰고, 내용은 Env 로만 넘긴다 (Cmd 에 비밀번호 없음)', async () => {
        const execs: any[] = []
        const container = {
            exec: vi.fn(async (opts: any) => {
                execs.push(opts)
                return { start: vi.fn(async () => {}), inspect: vi.fn(async () => ({ Running: false, ExitCode: 0 })) }
            }),
        }
        await installOsCredentials(container as any, { cloudsYaml: `clouds: ${PASSWORD}`, openrc: `export OS_PASSWORD='${PASSWORD}'` })
        expect(execs).toHaveLength(1)
        const cmd = execs[0].Cmd.join(' ')
        expect(cmd).not.toContain(PASSWORD)
        expect(cmd).toContain('/root/.config/openstack/clouds.yaml')
        expect(cmd).toContain('/root/openrc')
        expect(cmd).toContain('chmod 600')
        const env = (execs[0].Env as string[]).join('\n')
        expect(env).not.toContain(PASSWORD) // base64 로 넘긴다
        expect(Buffer.from(execs[0].Env.find((e: string) => e.startsWith('OS_CLOUDS_B64=')).slice(14), 'base64').toString()).toContain(PASSWORD)
    })

    it('쓰기 명령이 실패하면 오류', async () => {
        const container = { exec: vi.fn(async () => ({ start: vi.fn(async () => {}), inspect: vi.fn(async () => ({ Running: false, ExitCode: 1 })) })) }
        await expect(installOsCredentials(container as any, { cloudsYaml: 'x', openrc: 'y' })).rejects.toThrow()
    })
})

describe('endOsSession (세션 종료 정리)', () => {
    beforeEach(() => { vi.spyOn(console, 'warn').mockImplementation(() => {}); vi.spyOn(console, 'error').mockImplementation(() => {}) })
    afterEach(() => vi.restoreAllMocks())

    function fakeContainer(order: string[]) {
        return {
            stop: vi.fn(async () => { order.push('stop') }),
            remove: vi.fn(async () => { order.push('remove') }),
        }
    }

    it('컨테이너 중지 → delete → 컨테이너 삭제 순서', async () => {
        const order: string[] = []
        const { exec } = fakeExec({ delete: async () => { order.push('delete'); return { code: 0 } } })
        await endOsSession(NAME, fakeContainer(order) as any, exec)
        expect(order).toEqual(['stop', 'delete', 'remove'])
    })

    it('delete 가 실패해도(오류·0 이 아닌 종료 코드) 컨테이너는 지운다', async () => {
        for (const r of [new Error('boom'), { code: 2 }]) {
            const order: string[] = []
            const { exec } = fakeExec({ delete: r as any })
            await endOsSession(NAME, fakeContainer(order) as any, exec)
            expect(order).toEqual(['stop', 'remove'])
        }
    })

    it('컨테이너가 없으면(발급 중 실패) delete 만 부른다', async () => {
        const { exec, calls } = fakeExec()
        await endOsSession(NAME, null, exec)
        expect(calls).toEqual([['delete', NAME]])
    })
})

describe('sweepOsSessions (주기 정리)', () => {
    const NOW = 1_000_000 * 1000
    const sec = NOW / 1000
    beforeEach(() => { vi.spyOn(console, 'warn').mockImplementation(() => {}); vi.spyOn(console, 'error').mockImplementation(() => {}) })
    afterEach(() => vi.restoreAllMocks())

    const listing = (items: Array<{ name: string; created: number | null }>) => ({ list: { code: 0, stdout: JSON.stringify(items) } })

    it('컨테이너가 없는 세션은 지우고, 컨테이너가 있는 세션은 두고, 시각 태그 없는 세션은 유예 없이 지운다', async () => {
        const { exec, calls } = fakeExec(listing([
            { name: 'etude-s-00000001', created: sec - 3600 },
            { name: 'etude-s-00000002', created: sec - 3600 },
            { name: 'etude-s-00000003', created: null },
        ]))
        await sweepOsSessions({ exec, liveNames: async () => new Set(['etude-s-00000002']), now: NOW })
        expect(calls.filter((c) => c[0] === 'delete')).toEqual([['delete', 'etude-s-00000001'], ['delete', 'etude-s-00000003']])
    })

    it('생성 1분 이내 세션은 발급 중일 수 있어 건너뛴다', async () => {
        const { exec, calls } = fakeExec(listing([{ name: 'etude-s-00000001', created: sec - 30 }, { name: 'etude-s-00000002', created: sec - 61 }]))
        await sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })
        expect(calls.filter((c) => c[0] === 'delete')).toEqual([['delete', 'etude-s-00000002']])
    })

    it('etude-s- 가 아닌 이름(검증 세션 등)은 건드리지 않는다', async () => {
        const { exec, calls } = fakeExec(listing([{ name: 'etude-v-00000001', created: null }, { name: 'admin', created: null }]))
        await sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })
        expect(calls.filter((c) => c[0] === 'delete')).toEqual([])
    })

    it('종료 정리가 진행 중인 이름은 다시 부르지 않는다', async () => {
        let release!: () => void
        const gate = new Promise<void>((r) => { release = r })
        const { exec, calls } = fakeExec({
            ...listing([{ name: NAME, created: null }]),
            delete: async () => { await gate; return { code: 0 } },
        })
        const ending = endOsSession(NAME, null, exec)
        await sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })
        release()
        await ending
        expect(calls.filter((c) => c[0] === 'delete')).toHaveLength(1)
    })

    it('OpenStack 이 응답하지 않으면 경고만 남기고 오류를 던지지 않는다', async () => {
        const { exec } = fakeExec({ list: new Error('No such container: etude-os-admin') })
        await expect(sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })).resolves.toBeUndefined()
        expect(console.warn).toHaveBeenCalled()
    })

    it('같은 세션의 delete 가 3회 연속 실패하면 오류 수준 로그를 남긴다', async () => {
        const name = 'etude-s-0000dead'
        const { exec } = fakeExec({ ...listing([{ name, created: null }]), delete: { code: 2 } })
        for (let i = 0; i < 2; i++) await sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })
        expect(console.error).not.toHaveBeenCalled()
        await sweepOsSessions({ exec, liveNames: async () => new Set(), now: NOW })
        expect(console.error).toHaveBeenCalledWith(expect.stringContaining(name))
    })
})
