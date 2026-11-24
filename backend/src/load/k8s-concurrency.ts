// k8s 실습 동시 실행 부하 테스트 (docs/ops/guide_load_test_k8s.md)
// 계정 하나로 k8s 터미널을 N개 동시에 열고, 각 터미널에서 kubectl 이 응답할 때까지의 시간을 잰다.
// 사용법: ETUDE_EMAIL=... ETUDE_PASSWORD=... (또는 ETUDE_TOKEN=...) npx tsx src/load/k8s-concurrency.ts --base https://example.com --n 5 [--quest 49] [--hold 60] [--timeout 180]
// 비밀번호는 환경 변수로만 받고 어디에도 출력하지 않는다. 세션은 끝나면(또는 Ctrl+C) 모두 닫는다.
import WebSocket from 'ws'

const arg = (name: string, def?: string) => {
    const i = process.argv.indexOf(`--${name}`)
    return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : def
}
const BASE = (arg('base') ?? '').replace(/\/$/, '')
const N = Number(arg('n', '3'))
const QUEST = Number(arg('quest', '49')) // k8s 실습 첫 문제(노드 목록 확인하기)
const HOLD = Number(arg('hold', '60')) // 모두 준비된 뒤 붙잡고 있을 초
const TIMEOUT = Number(arg('timeout', '180')) // 한 세션이 준비될 때까지 기다릴 최대 초
const EMAIL = process.env.ETUDE_EMAIL
const PASSWORD = process.env.ETUDE_PASSWORD
const TOKEN = process.env.ETUDE_TOKEN // 로그인 대신 쓸 토큰 (서버에서 만든 임시 토큰)
if (!BASE || (!TOKEN && (!EMAIL || !PASSWORD)) || !Number.isInteger(N) || N < 1) {
    console.error('사용법: ETUDE_EMAIL=... ETUDE_PASSWORD=... npx tsx src/load/k8s-concurrency.ts --base <주소> --n <동시 수> [--quest 49] [--hold 60] [--timeout 180]')
    process.exit(2)
}
const WS_BASE = BASE.replace(/^http/, 'ws')

interface Result { i: number; ticketMs?: number; connectedMs?: number; readyMs?: number; error?: string; ws?: WebSocket }

async function login(): Promise<string> {
    const res = await fetch(`${BASE}/auth/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL, password: PASSWORD }) })
    if (!res.ok) throw new Error(`로그인 실패: HTTP ${res.status}`)
    return ((await res.json()) as { token: string }).token
}

// 세션 하나: 티켓 → WebSocket → 'connected' → kubectl 이 응답할 때까지
async function openSession(i: number, token: string, t0: number): Promise<Result> {
    const r: Result = { i }
    try {
        const res = await fetch(`${BASE}/terminal-sessions`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify({ questId: QUEST }) })
        if (!res.ok) throw new Error(`티켓 발급 실패: HTTP ${res.status}`)
        const { ticket } = (await res.json()) as { ticket: string }
        r.ticketMs = Date.now() - t0
        const marker = `LOADOK${i}x`
        await new Promise<void>((resolve, reject) => {
            const ws = new WebSocket(`${WS_BASE}/ws/terminal?ticket=${encodeURIComponent(ticket)}`)
            r.ws = ws
            let out = ''
            let probe: NodeJS.Timeout | undefined
            const timer = setTimeout(() => reject(new Error(`시간 초과(${TIMEOUT}초)`)), TIMEOUT * 1000)
            const done = (err?: Error) => { clearTimeout(timer); if (probe) clearInterval(probe); err ? reject(err) : resolve() }
            ws.on('message', (data) => {
                const s = data.toString()
                if (r.connectedMs === undefined && s.includes('"type":"connected"')) {
                    r.connectedMs = Date.now() - t0
                    // kubectl 이 실제로 클러스터에 닿을 때까지 3초마다 시도한다(세션 준비 직후에는 권한이 아직 퍼지지 않았을 수 있다)
                    const send = () => ws.send(`kubectl get pods >/dev/null 2>&1 && echo ${marker.slice(0, 6)}""${marker.slice(6)}\n`)
                    send(); probe = setInterval(send, 3000)
                    return
                }
                out += s
                if (out.includes(marker)) { r.readyMs = Date.now() - t0; done() }
            })
            ws.on('close', (code) => { if (r.readyMs === undefined) done(new Error(`연결이 닫힘(code ${code})`)) })
            ws.on('error', (e) => done(new Error(`WebSocket 오류: ${e.message}`)))
        })
    } catch (e) {
        r.error = (e as Error).message
    }
    return r
}

const pct = (xs: number[], p: number) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.ceil((p / 100) * s.length) - 1)] : NaN }
const sec = (ms?: number) => (ms === undefined ? '-' : (ms / 1000).toFixed(1))

async function main() {
    const token = TOKEN ?? await login()
    console.log(`동시 ${N}개, 문제 ${QUEST}, 준비 뒤 ${HOLD}초 유지, 세션당 최대 ${TIMEOUT}초 대기`)
    const t0 = Date.now()
    const results = await Promise.all(Array.from({ length: N }, (_, i) => openSession(i + 1, token, t0)))
    const closeAll = () => results.forEach((r) => { try { r.ws?.close() } catch { /* 이미 닫힘 */ } })
    process.on('SIGINT', () => { closeAll(); process.exit(130) })

    for (const r of results) console.log(`세션 ${String(r.i).padStart(2)}: 티켓 ${sec(r.ticketMs)}초, 연결 ${sec(r.connectedMs)}초, kubectl 응답 ${sec(r.readyMs)}초${r.error ? `  실패: ${r.error}` : ''}`)
    const ok = results.filter((r) => r.readyMs !== undefined).map((r) => r.readyMs!)
    console.log(`\n결과: 성공 ${ok.length}/${N}, 준비 시간 중앙값 ${sec(pct(ok, 50))}초, 95% ${sec(pct(ok, 95))}초, 최대 ${sec(Math.max(...ok, 0))}초`)

    if (ok.length > 0 && HOLD > 0) {
        console.log(`${HOLD}초 동안 세션을 유지합니다(이때 서버 자원을 보세요)...`)
        await new Promise((res) => setTimeout(res, HOLD * 1000))
    }
    closeAll()
    await new Promise((res) => setTimeout(res, 1000))
    process.exit(ok.length === N ? 0 : 1)
}

main().catch((e) => { console.error((e as Error).message); process.exit(2) })
