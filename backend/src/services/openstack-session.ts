import type Docker from 'dockerode'
import { randomBytes } from 'node:crypto'
import { PassThrough } from 'node:stream'
import { docker as defaultDocker } from '../plugins/docker.js'
import { execAndWait } from './container-kubeconfig.js'

// OpenStack 실습 세션. 명세: docs/specs/spec_openstack_lab.md 3·4절.
// 학습자마다 프로젝트·사용자 하나를 만들고(자기 프로젝트 권한만), 끝나면 그 프로젝트의 자원을 모두 지운다.
// 실제 작업은 etude-os-admin 컨테이너의 etude-os-session(관리자 권한)이 한다. backend 는 이름만 넘기고 결과(자격)를 받는다.
// 앱(terminal.ts)과 검증 러너(verify/docker-sandbox.ts)가 이 파일의 함수를 같이 쓴다.

export const OS_ADMIN_CONTAINER = 'etude-os-admin'
export const OS_SESSION_NAME = /^etude-[sv]-[a-f0-9]{8}$/
const APP_SESSION = /^etude-s-[a-f0-9]{8}$/
export const OS_SESSION_LABEL = 'etude.os-session'

const CREATE_TIMEOUT_MS = 30_000
// delete 는 서버 삭제를 최대 60초 기다린다. 나머지 단계까지 넉넉히
const DELETE_TIMEOUT_MS = 180_000
const LIST_TIMEOUT_MS = 30_000
const SWEEP_GRACE_MS = 60_000
const SWEEP_INTERVAL_MS = 10 * 60_000
const FAILURES_BEFORE_ERROR = 3

// 관리 도구 실행. 표준출력과 표준오류를 나눠 돌려준다. 제한 시간이 지나면 code 는 null.
export type OsExec = (args: string[], timeoutMs: number) => Promise<{ code: number | null; stdout: string; stderr: string }>

export const osSessionCmd = (args: string[]) => ['etude-os-session', ...args]

export function newOsSessionName(kind: 's' | 'v'): string {
    return `etude-${kind}-${randomBytes(4).toString('hex')}`
}

// docker exec etude-os-admin etude-os-session <인자>. 셸 없이 인자 배열로 부르고, 다중화 스트림에서 표준출력만 결과로 읽는다.
export function dockerOsExec(docker: Docker = defaultDocker, containerName = OS_ADMIN_CONTAINER): OsExec {
    return async (args, timeoutMs) => {
        const exec = await docker.getContainer(containerName).exec({ Cmd: osSessionCmd(args), AttachStdout: true, AttachStderr: true })
        const stream: NodeJS.ReadableStream = await exec.start({ hijack: true, stdin: false }) as any
        const out = new PassThrough()
        const err = new PassThrough()
        const stdout: Buffer[] = []
        const stderr: Buffer[] = []
        out.on('data', (c: Buffer) => stdout.push(c))
        err.on('data', (c: Buffer) => stderr.push(c))
        docker.modem.demuxStream(stream, out, err)
        let timer: NodeJS.Timeout | undefined
        const ended = new Promise<'end' | 'error' | 'timeout'>((resolve) => {
            stream.on('end', () => resolve('end'))
            stream.on('error', () => resolve('error'))
            timer = setTimeout(() => resolve('timeout'), timeoutMs)
        })
        const how = await ended
        clearTimeout(timer)
        const text = (b: Buffer[]) => Buffer.concat(b).toString('utf8')
        // 시간 초과·오류면 스트림을 닫고(소켓·출력 버퍼를 놓는다) 실패로 본다
        if (how !== 'end') {
            ;(stream as any).destroy?.()
            return { code: null, stdout: '', stderr: text(stderr) }
        }
        const info = await exec.inspect()
        // 아직 실행 중이면 끝난 것이 아니다 (execAndWait 와 같은 기준)
        if (info.Running) return { code: null, stdout: '', stderr: text(stderr) }
        return { code: info.ExitCode ?? null, stdout: text(stdout), stderr: text(stderr) }
    }
}

let defaultExec: OsExec | null = null
const getDefaultExec = () => (defaultExec ??= dockerOsExec())

function assertName(name: string) {
    if (!OS_SESSION_NAME.test(name) || name.length !== 16) throw new Error('OpenStack 세션 이름 형식이 올바르지 않습니다')
}

// 제한 시간을 exec 자체와 별도로 한 번 더 건다 (Docker 요청이 멈춰도 끝나게)
async function run(exec: OsExec, args: string[], timeoutMs: number) {
    let timer: NodeJS.Timeout | undefined
    const deadline = new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), timeoutMs) })
    try {
        const r = await Promise.race([exec(args, timeoutMs), deadline])
        if (r === null || r.code === null) throw new Error(`etude-os-session ${args[0]} 시간 초과`)
        return r
    } finally {
        clearTimeout(timer)
    }
}

// 표준오류는 진단용(비밀 없음)이라 첫 줄만 오류에 싣는다. 표준출력(자격)은 어디에도 싣지 않는다.
const firstLine = (s: string) => s.trim().split('\n')[0]?.slice(0, 300) ?? ''

export interface OsCredentials {
    cloudsYaml: string
    openrc: string
}

const sq = (v: unknown) => `'${String(v).replace(/'/g, `'\\''`)}'`

// create 결과의 cloud 하나로 clouds.yaml(OS_CLOUD=etude)과 openrc(같은 값의 환경 변수)를 만든다.
export function credentialFiles(cloud: any): OsCredentials {
    const a = cloud?.auth
    if (!a || typeof a.auth_url !== 'string' || typeof a.username !== 'string' || typeof a.password !== 'string') {
        throw new Error('etude-os-session create 결과에 자격이 없습니다')
    }
    // 값은 JSON 문자열로 인용한다(YAML 에서도 유효해 특수 문자 걱정이 없다)
    const q = (v: unknown) => (typeof v === 'number' ? String(v) : JSON.stringify(String(v)))
    const cloudsYaml = [
        'clouds:',
        '  etude:',
        '    auth:',
        ...['auth_url', 'username', 'password', 'project_name', 'user_domain_name', 'project_domain_name'].map((k) => `      ${k}: ${q(a[k])}`),
        `    region_name: ${q(cloud.region_name)}`,
        `    interface: ${q(cloud.interface)}`,
        `    identity_api_version: ${q(cloud.identity_api_version)}`,
        '',
    ].join('\n')
    const openrc = [
        `export OS_AUTH_URL=${sq(a.auth_url)}`,
        `export OS_USERNAME=${sq(a.username)}`,
        `export OS_PASSWORD=${sq(a.password)}`,
        `export OS_PROJECT_NAME=${sq(a.project_name)}`,
        `export OS_USER_DOMAIN_NAME=${sq(a.user_domain_name)}`,
        `export OS_PROJECT_DOMAIN_NAME=${sq(a.project_domain_name)}`,
        `export OS_REGION_NAME=${sq(cloud.region_name)}`,
        `export OS_INTERFACE=${sq(cloud.interface)}`,
        `export OS_IDENTITY_API_VERSION=${sq(cloud.identity_api_version)}`,
        '',
    ].join('\n')
    return { cloudsYaml, openrc }
}

export async function createOsSession(name: string, exec: OsExec = getDefaultExec(), timeoutMs = CREATE_TIMEOUT_MS): Promise<OsCredentials> {
    assertName(name)
    const r = await run(exec, ['create', name], timeoutMs)
    if (r.code !== 0) throw new Error(`OpenStack 세션 발급 실패 (종료 코드 ${r.code}): ${firstLine(r.stderr)}`)
    let parsed: any
    try {
        parsed = JSON.parse(r.stdout)
    } catch {
        throw new Error('etude-os-session create 출력을 읽지 못했습니다')
    }
    return credentialFiles(parsed?.cloud)
}

export async function destroyOsSession(name: string, exec: OsExec = getDefaultExec(), timeoutMs = DELETE_TIMEOUT_MS): Promise<void> {
    assertName(name)
    const r = await run(exec, ['delete', name], timeoutMs)
    if (r.code !== 0) throw new Error(`OpenStack 세션 ${name} 정리 실패 (종료 코드 ${r.code}): ${firstLine(r.stderr)}`)
}

export async function listOsSessions(exec: OsExec = getDefaultExec()): Promise<Array<{ name: string; created: number | null }>> {
    const r = await run(exec, ['list'], LIST_TIMEOUT_MS)
    if (r.code !== 0) throw new Error(`OpenStack 세션 목록 실패 (종료 코드 ${r.code}): ${firstLine(r.stderr)}`)
    const items = JSON.parse(r.stdout)
    if (!Array.isArray(items)) throw new Error('etude-os-session list 출력이 목록이 아닙니다')
    return items.map((i: any) => ({ name: String(i?.name), created: typeof i?.created === 'number' ? i.created : null }))
}

// 자격 파일 두 개(권한 600)를 쓴다. 내용은 exec 의 Env(base64)로만 넘기고 Cmd 에는 싣지 않는다 (installKubeconfig 와 같다).
export async function installOsCredentials(container: Docker.Container, creds: OsCredentials): Promise<void> {
    const b64 = (s: string) => Buffer.from(s).toString('base64')
    const code = await execAndWait(
        container,
        ['sh', '-c', 'umask 077 && mkdir -p /root/.config/openstack'
            + ' && printf %s "$OS_CLOUDS_B64" | base64 -d > /root/.config/openstack/clouds.yaml'
            + ' && printf %s "$OS_OPENRC_B64" | base64 -d > /root/openrc'
            + ' && chmod 600 /root/.config/openstack/clouds.yaml /root/openrc'],
        { env: [`OS_CLOUDS_B64=${b64(creds.cloudsYaml)}`, `OS_OPENRC_B64=${b64(creds.openrc)}`] },
    )
    if (code !== 0) throw new Error(`OpenStack 자격 파일을 컨테이너에 쓰지 못했습니다 (종료 코드 ${code})`)
}

// 정리가 진행 중인 이름. 주기 정리가 같은 이름을 동시에 부르지 않게 한다 (프로세스 안에서만 유효)
const inFlight = new Set<string>()

// 세션 종료 정리: 컨테이너 중지 → delete → 컨테이너 삭제. 컨테이너를 먼저 멈춰 돌던 명령이 새 자원을 만들지 못하게 하고,
// delete 가 실패해도 컨테이너는 지운다(남은 프로젝트는 주기 정리가 회수한다).
export async function endOsSession(
    name: string,
    container: Pick<Docker.Container, 'stop' | 'remove'> | null,
    exec: OsExec = getDefaultExec(),
): Promise<void> {
    inFlight.add(name)
    try {
        if (container) await container.stop({ t: 0 }).catch(() => {})
        await destroyOsSession(name, exec).catch((err) => console.warn(`[openstack] ${err instanceof Error ? err.message : err}`))
    } finally {
        inFlight.delete(name)
    }
    if (container) await container.remove({ force: true, v: true }).catch(() => {})
}

const failures = new Map<string, number>()
let unreachableWarned = false

// 주기 정리: 컨테이너(라벨 etude.os-session)가 없는 앱 세션 프로젝트를 지운다. 생성 1분 이내는 발급 중일 수 있어 건너뛴다.
// 검증 세션(etude-v-)은 건드리지 않는다(list 가 etude-session 태그만 돌려주고, 여기서도 이름으로 한 번 더 거른다).
export async function sweepOsSessions(deps: {
    exec?: OsExec
    liveNames: () => Promise<Set<string>>
    now?: number
}): Promise<void> {
    const exec = deps.exec ?? getDefaultExec()
    const now = deps.now ?? Date.now()
    let sessions: Awaited<ReturnType<typeof listOsSessions>>
    let live: Set<string>
    try {
        sessions = await listOsSessions(exec)
        live = await deps.liveNames()
    } catch (err) {
        // OpenStack 을 켜지 않은 서버에서 10분마다 같은 경고가 쌓이지 않게, 상태가 바뀔 때만 남긴다
        if (!unreachableWarned) console.warn(`[openstack] 세션 정리를 건너뜁니다: ${err instanceof Error ? firstLine(err.message) : err}`)
        unreachableWarned = true
        return
    }
    unreachableWarned = false
    for (const { name, created } of sessions) {
        if (!APP_SESSION.test(name) || live.has(name) || inFlight.has(name)) continue
        if (created !== null && now - created * 1000 < SWEEP_GRACE_MS) continue
        inFlight.add(name)
        try {
            await destroyOsSession(name, exec)
            failures.delete(name)
        } catch (err) {
            const n = (failures.get(name) ?? 0) + 1
            failures.set(name, n)
            const msg = err instanceof Error ? err.message : String(err)
            if (n >= FAILURES_BEFORE_ERROR) console.error(`[openstack] ${name} 정리가 ${n}회 연속 실패했습니다. 운영 가이드의 수동 절차로 정리하세요: ${msg}`)
            else console.warn(`[openstack] ${msg}`)
        } finally {
            inFlight.delete(name)
        }
    }
}

// 살아 있는 앱 세션 컨테이너의 세션 이름
export async function liveOsSessionNames(docker: Docker = defaultDocker): Promise<Set<string>> {
    const list = await docker.listContainers({ all: true, filters: JSON.stringify({ label: [OS_SESSION_LABEL] }) })
    return new Set(list.map((c) => c.Labels?.[OS_SESSION_LABEL]).filter((v): v is string => !!v))
}

// backend 기동 때 한 번, 그 뒤 10분마다. 기동을 막지 않는다.
export function startOsSweep(docker: Docker = defaultDocker): () => void {
    let running = false
    const tick = () => {
        if (running) return
        running = true
        sweepOsSessions({ liveNames: () => liveOsSessionNames(docker) })
            .catch((err) => console.warn('[openstack] 세션 정리 오류:', err))
            .finally(() => { running = false })
    }
    tick()
    const timer = setInterval(tick, SWEEP_INTERVAL_MS)
    timer.unref()
    return () => clearInterval(timer)
}
