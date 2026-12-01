import { exec } from 'node:child_process'
import { promisify } from 'node:util'
import { mkdirSync } from 'node:fs'
import { readdir, rm } from 'node:fs/promises'
import { homedir } from 'node:os'
import path from 'node:path'

const execAsync = promisify(exec)

const POOL_SIZE = Number(process.env.VCLUSTER_POOL_SIZE ?? 2)
const NODE_NAME = 'k3d-etude-server-0'
// 느린 서버에서 vcluster 컨트롤 플레인이 뜨는 시간이 60초를 넘길 수 있어 환경변수로 늘릴 수 있게 한다
const READY_TIMEOUT_SEC = Number(process.env.VCLUSTER_READY_TIMEOUT_SEC ?? 60)

// Colima(macOS) 환경에서 /tmp는 VM과 공유되지 않아 dockerode가 마운트할 파일을 찾지 못하고
// 빈 디렉토리를 생성해버린다. $HOME 하위는 Colima 기본 공유 대상이라 여기에 저장한다.
const KUBECONFIG_DIR = path.join(homedir(), '.etude', 'vcluster-kubeconfigs')

interface PooledVCluster {
    id: string     // vcluster 이름 (pool-{uuid})
    kubeconfigPath: string
}

const pool: PooledVCluster[] = []

// vcluster 를 지운다. vcluster 본체(Helm 릴리스)가 이미 없고 네임스페이스와 PVC 만 남은 경우 `vcluster delete` 는
// "couldn't find vcluster" 로 아무것도 지우지 못하므로, 그다음 네임스페이스를 kubectl 로 직접 지워 PVC 까지 정리한다.
// 정리 실패가 호출한 쪽을 막지 않도록 예외는 던지지 않고 로그만 남긴다.
const DELETE_TIMEOUT_MS = 120_000

// 명령이 돌아오지 않아도 정리의 다음 단계로 넘어가도록 기다림에 상한을 둔다. 상한을 넘기면 그 명령 프로세스를 죽이고
// 입출력 연결을 끊어, 멈춘 자식 프로세스가 검증 CLI 같은 호출자의 종료를 막지 않게 한다
// 명령 앞의 exec: 셸(dash)은 sh -c 의 단일 명령도 자식으로 띄우므로, 셸 자리에 명령이 바로 들어가게 해야 SIGKILL 이 실제 CLI 에 닿는다
// (2026-12-01 ubuntu:24.04 dash 0.5.12 로 확인)
function execWithin(cmd: string, ms: number): Promise<{ stdout: string; stderr: string }> {
    const running = execAsync(`exec ${cmd}`)
    const child = (running as { child?: import('node:child_process').ChildProcess }).child
    let timer: NodeJS.Timeout
    const limit = new Promise<never>((_, reject) => {
        timer = setTimeout(() => {
            child?.kill('SIGKILL')
            child?.stdout?.destroy()
            child?.stderr?.destroy()
            child?.unref()
            reject(new Error(`${cmd}: ${ms / 1000}초 안에 끝나지 않아 멈췄다`))
        }, ms)
    })
    return Promise.race([running, limit]).finally(() => clearTimeout(timer))
}

async function removeVcluster(id: string, ns: string): Promise<void> {
    await execWithin(`vcluster delete ${id} --namespace ${ns}`, DELETE_TIMEOUT_MS).catch(() => {})
    await execWithin(`kubectl delete namespace ${ns} --ignore-not-found --wait=false`, DELETE_TIMEOUT_MS).catch((err) => {
        console.error(`[vcluster] 네임스페이스 삭제 실패: ${ns}`, err)
    })
}

// owner: 만든 쪽을 이름 접두어로 남긴다. 앱의 풀은 pool, 검증 도구는 verify. 앱의 고아 정리는 vcluster-pool-* 만 지운다
export async function createVcluster(owner: 'pool' | 'verify' = 'pool'): Promise<PooledVCluster> {
    const id = `${owner}-${crypto.randomUUID().slice(0, 8)}`
    const ns = `vcluster-${id}`

    // 생성 명령 자체가 도중에 실패해도, 이후 단계(준비 대기, 포트, kubeconfig)에서 실패해도 만들다 만 vcluster 가 남아 자원을 차지하므로
    // 지우고 오류를 그대로 던진다
    try {
        await execAsync(`vcluster create ${id} --connect=false --set "controlPlane.proxy.extraSANs={${NODE_NAME}}"`)
        return await finishVcluster(id, ns)
    } catch (err) {
        await removeVcluster(id, ns)
        throw err
    }
}

async function finishVcluster(id: string, ns: string): Promise<PooledVCluster> {

    // vcluster create --connect=false는 Pod가 Ready 될 때까지 기다리지 않고 바로 반환된다.
    // 컨트롤 플레인이 뜨기 전에 kubeconfig Secret을 조회하면 빈 값이 나오므로, Ready까지 명시적으로 대기한다.
    // 반환 직후에는 Pod 리소스 자체가 아직 없을 수 있어(없으면 wait가 즉시 "no matching resources found"로 실패),
    // 생성을 먼저 기다린 뒤 Ready를 확인한다. 복수 --for 지원 여부에 의존하지 않도록 명령을 나눈다.
    await execAsync(`kubectl wait --for=create pod -l app=vcluster -n ${ns} --timeout=30s`)
    await execAsync(`kubectl wait --for=condition=ready pod -l app=vcluster -n ${ns} --timeout=${READY_TIMEOUT_SEC}s`)

    // NodePort 전환 - 랜덤 포트가 이미 다른 vcluster에 할당되어 있으면 재시도한다
    // (동시에 여러 vcluster를 생성할 때 겹칠 확률이 있어 재시도가 필요)
    const nodePort = await (async () => {
        for (let attempt = 0; attempt < 5; attempt++) {
            const candidate = 30000 + Math.floor(Math.random() * 2000)
            try {
                await execAsync(
                    `kubectl patch svc ${id} -n ${ns} -p '{"spec":{"type":"NodePort","ports":[{"name":"https","port":443,"protocol":"TCP","targetPort":8443,"nodePort":${candidate}}]}}'`
                )
                return candidate
            } catch (err) {
                if (attempt === 4) throw err
            }
        }
        throw new Error('unreachable')
    })()

    // Pod가 Ready여도 vcluster 내부적으로 kubeconfig Secret을 만드는 데 추가 시간이 걸린다.
    // Secret이 생겨도 초반엔 내용이 비어있을 수 있어, 실제로 쓸만한 내용(server: 포함)이 나올 때까지 폴링한다.
    const stdout = await (async () => {
        for (let attempt = 0; attempt < 15; attempt++) {
            const { stdout: out } = await execAsync(
                `kubectl get secret vc-${id} -n ${ns} -o jsonpath='{.data.config}' | base64 -d`
            ).catch(() => ({ stdout: '' }))
            if (out.includes('server:')) return out
            await new Promise((r) => setTimeout(r, 2000))
        }
        throw new Error(`vcluster ${id}: kubeconfig secret not ready after retries`)
    })()

    // import 시점이 아니라 실제로 파일을 쓰는 시점에 만든다 (테스트가 buildApp()만 import해도 홈 디렉토리를 건드리지 않게)
    mkdirSync(KUBECONFIG_DIR, { recursive: true })
    const kubeconfigPath = path.join(KUBECONFIG_DIR, `${id}-kubeconfig.yaml`)
    const patched = stdout.replace(
    /server: https:\/\/localhost:8443/,
    `server: https://${NODE_NAME}:${nodePort}`
    )

    await execAsync(`cat > ${kubeconfigPath} << 'EOF'\n${patched}\nEOF`)

    return { id, kubeconfigPath }
}

async function deleteVcluster(v: PooledVCluster): Promise<void> {
    const ns = `vcluster-${v.id}`
    await removeVcluster(v.id, ns)
    await rm(v.kubeconfigPath, { force: true }).catch(() => {})
}

// 이전 프로세스가 남긴 pool kubeconfig 파일을 지운다. 디렉터리가 없으면 할 일이 없고,
// 그 밖의 오류(권한, I/O)는 정리가 안 됐다는 걸 알 수 있게 로그로 남긴다.
async function cleanupOrphanKubeconfigs(): Promise<void> {
    const files = await readdir(KUBECONFIG_DIR).catch((err) => {
        if (err?.code !== 'ENOENT') console.error(`[vcluster] kubeconfig 디렉터리를 읽지 못했습니다: ${KUBECONFIG_DIR}`, err)
        return [] as string[]
    })
    await Promise.all(
        files
            .filter((f) => /^pool-.+-kubeconfig\.yaml$/.test(f))
            .map((f) => {
                const file = path.join(KUBECONFIG_DIR, f)
                return rm(file, { force: true }).catch((err) => {
                    console.error(`[vcluster] kubeconfig 삭제 실패: ${file}`, err)
                })
            })
    )
}

export async function cleanupOrphanVclusters(): Promise<void> {
    const { stdout } = await execAsync(
        `kubectl get ns -o jsonpath='{.items[*].metadata.name}'`
    ).catch(() => ({ stdout: '' }))

    // 앱의 풀이 만든 것만 지운다. 검증 도구가 같은 클러스터에서 쓰는 vcluster-verify-* 는 검증 도구가 스스로 지운다
    const orphanNamespaces = stdout.split(/\s+/).filter((ns) => ns.startsWith('vcluster-pool-'))

    await Promise.all(
        orphanNamespaces.map((ns) => {
            const id = ns.replace(/^vcluster-/, '')
            return removeVcluster(id, ns)
        })
    )

    await cleanupOrphanKubeconfigs()
}

export function getPoolSize(): number {
    return pool.length
}

// 기동 직후 첫 생성에서는 vcluster CLI 가 helm 을 내려받는다. 동시에 만들면 내려받는 중인 파일을 실행해
// "text file busy"·"permission denied" 로 실패하므로, 첫 생성 하나만 혼자 돌리고 나머지는 그게 끝날 때까지 기다렸다가 함께 돌린다.
// 첫 생성이 실패하면 기다리던 것 중 하나가 다시 첫 생성이 된다. create 는 then 안에서 불러 동기 예외도 거부로 바꾼다.
let warmed = false
let warming: Promise<unknown> | null = null
async function gated(create: () => Promise<PooledVCluster>): Promise<PooledVCluster> {
    while (!warmed) {
        if (!warming) {
            const first = Promise.resolve().then(create)
            warming = first
            try {
                const v = await first
                warmed = true
                return v
            } finally {
                warming = null
            }
        }
        await warming.catch(() => {})
    }
    return Promise.resolve().then(create)
}

const poolCreate = () => createVcluster()

// 만드는 중인 유휴 vcluster 도 자리를 차지한 것으로 센다 (채우기와 재보충이 겹쳐도 POOL_SIZE 를 넘지 않게)
let creating = 0
let stopping = false
const inflight = new Set<Promise<boolean>>()     // pool 에 넣을 생성
const requests = new Set<Promise<unknown>>()     // 요청 시 생성 (종료 때 함께 기다린다)
const room = () => POOL_SIZE - pool.length - creating
// 차례가 왔을 때 이미 종료 중이면 만들지 않는다
const unlessStopping = (create: () => Promise<PooledVCluster>) => () => {
    if (stopping) throw new Error('pool 종료 중')
    return create()
}

// 유휴 vcluster 하나를 만들어 pool 에 넣는다. 성공 여부를 돌려주고 예외는 던지지 않는다.
// 종료가 시작된 뒤에 완성된 것은 pool 에 넣지 않고 지운다.
function startOne(create: () => Promise<PooledVCluster>): Promise<boolean> {
    creating++
    const p: Promise<boolean> = gated(unlessStopping(create))
        .then(async (v) => {
            if (stopping) { await deleteVcluster(v).catch(() => {}); return false }
            pool.push(v)
            return true
        })
        .catch((err) => { console.error('[vcluster] pool 생성 실패:', err); return false })
        .finally(() => { creating--; inflight.delete(p) })
    inflight.add(p)
    return p
}

// pool 을 POOL_SIZE 까지 채운다 (차 있거나 만드는 중인 만큼은 만들지 않는다). 고아 정리는 하지 않는다 (기동 때 서버를 열기 전에 따로 한다).
// 서버를 연 뒤 뒤에서 부른다: pool 을 기다리느라 API 가 막히지 않게 (2026-12-01, 배포마다 2분 끊김).
// 실패한 만큼은 하나씩 한 번 더 시도한다. 하나가 실패해도 예외를 던지지 않는다 (assignFromPool 은 pool 이 비면 요청 시 생성한다).
export async function fillPool(create: () => Promise<PooledVCluster> = poolCreate): Promise<void> {
    if (stopping) return
    const ok = await Promise.all(Array.from({ length: Math.max(0, room()) }, () => startOne(create)))
    if (ok.every(Boolean)) return
    while (!stopping && room() > 0) {
        if (!(await startOne(create))) {
            console.error('[vcluster] pool 생성 재시도 실패. 요청 시 생성으로 대체됩니다')
            break
        }
    }
}

// 종료 때 부른다: 새 채우기·재보충·요청 시 생성을 막고, 만드는 중인 것을 잠깐(waitMs) 기다린다.
// 그 뒤 완성되는 pool 용 vcluster 는 startOne 이 지운다. 그래도 남은 것은 다음 기동의 고아 정리가 지운다.
export async function stopPool(waitMs = 5000): Promise<void> {
    stopping = true
    let timer: NodeJS.Timeout | undefined
    await Promise.race([
        Promise.allSettled([...inflight, ...requests]),
        new Promise((r) => { timer = setTimeout(r, waitMs) }),
    ])
    clearTimeout(timer)
}

export async function assignFromPool(create: () => Promise<PooledVCluster> = poolCreate): Promise<PooledVCluster> {
    let target = pool.shift()
    // 기동 직후 첫 생성이 진행 중이면 그걸 기다렸다가 pool 에서 받는다 (뒤에 줄 서서 하나 더 만드는 것보다 빠르다)
    if (!target && !warmed && inflight.size > 0) {
        await Promise.race([...inflight])
        target = pool.shift()
    }
    if (!target) { // pool이 비어 있으면 그 자리에서 생성 (fallback)
        const req = gated(unlessStopping(create))
        requests.add(req)
        try { target = await req } finally { requests.delete(req) }
    }

    // 비동기 재보충 - 응답을 기다리지 않음. 자리가 있을 때만
    if (!stopping && room() > 0) void startOne(create)

    return target
}

export async function releaseVcluster(v: PooledVCluster): Promise<void> {
    await deleteVcluster(v) // 재사용하지 않음 - 항상 삭제
}