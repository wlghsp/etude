// 효과음. 기본은 꺼져 있고, 위 막대의 스피커 버튼으로 켠다 (선택은 이 브라우저에 저장).
// Web Audio 로 합성해서 음원 파일이 없다. 재생 규칙(우선순위·겹침·즉시 멈춤)은 soundEngine.ts 가 맡는다.
import { comboSemitones, createEngine, type AudioLike, type Note } from './soundEngine'

const KEY = 'etude.sound'
const EVENT = 'etude-sound'

export function soundEnabled(): boolean {
    try { return localStorage.getItem(KEY) === 'on' } catch { return false }
}

export function setSoundEnabled(on: boolean) {
    try { localStorage.setItem(KEY, on ? 'on' : 'off') } catch { /* 저장 실패는 무시 */ }
    if (!on) engine.stopAll()
    window.dispatchEvent(new Event(EVENT))
}

/** 지금 저장된 값의 반대로 바꾼다 (다른 탭에서 바꿨어도 최신 값을 기준으로) */
export function toggleSound(): boolean {
    const next = !soundEnabled()
    setSoundEnabled(next)
    if (next) playConfirm()
    return next
}

/** 켜기 확인음. 오디오가 아직 잠겨 있으면 풀린 뒤에 한 번 울린다 (켜기 버튼에서만 쓴다) */
function playConfirm() {
    const c = audio()
    if (!c) return
    if (c.state === 'running') { playSuccess(); return }
    c.resume().then(() => { if (soundEnabled()) playSuccess() }).catch(() => {})
}

/** 효과음을 켜고 확인음을 낸다 (첫 정답의 안내에서 켜기) */
export function enableSound() {
    setSoundEnabled(true)
    playConfirm()
}

const ASKED_KEY = 'etude.sound.asked'

/** 효과음을 켜 볼지 한 번 물어봤는지 (한 번 묻고 다시 묻지 않는다) */
export function soundAsked(): boolean {
    try { return localStorage.getItem(ASKED_KEY) === '1' } catch { return true }
}

export function markSoundAsked() {
    try { localStorage.setItem(ASKED_KEY, '1') } catch { /* 저장 실패는 무시 */ }
}

/** 같은 탭의 변경과 다른 탭의 변경(storage 이벤트)을 모두 듣는다 */
export function subscribeSound(cb: () => void): () => void {
    const onStorage = (e: StorageEvent) => {
        if (e.key !== KEY) return
        if (!soundEnabled()) engine.stopAll()
        cb()
    }
    window.addEventListener(EVENT, cb)
    window.addEventListener('storage', onStorage)
    return () => { window.removeEventListener(EVENT, cb); window.removeEventListener('storage', onStorage) }
}

let ctx: AudioContext | null = null
function audio(): AudioLike | null {
    if (!soundEnabled()) return null
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!AC) return null
    ctx ??= new AC()
    return ctx as unknown as AudioLike
}
const engine = createEngine(audio)

// 브라우저는 사용자가 누르기 전에는 소리를 막는다. 켜 둔 채 다시 들어온 경우를 위해 첫 클릭·키 입력 때 오디오를 깨워 둔다.
function unlock() {
    const c = audio()
    if (c && c.state !== 'running') c.resume().catch(() => {})
}
if (typeof window !== 'undefined') {
    window.addEventListener('pointerdown', unlock, { capture: true, passive: true })
    window.addEventListener('keydown', unlock, { capture: true })
}

const up = (f: number, semis: number) => f * 2 ** (semis / 12)

/** 정답: 올라가는 세 음. 한 번에 맞힌 연속 수가 늘수록 음이 올라간다. milestone 이면 반짝임을 잇는다 */
export function playSuccess(combo = 0, milestone = false) {
    const s = comboSemitones(combo)
    const notes: Note[] = [523.25, 659.25, 783.99].map((f, i) => [up(f, s), i * 0.09, 0.22])
    if (milestone) notes.push(...[1046.5, 1318.5, 1567.98, 2093].map((f, i): Note => [f, 0.32 + i * 0.07, 0.2, 'sine', 0.05]))
    engine.play('success', 2, notes)
}

/** 오답: 부드럽게 내려가는 두 음 (탓하는 느낌이 나지 않게 낮고 작게) */
export function playFail() {
    engine.play('fail', 2, [[392, 0, 0.18, 'sine', 0.05], [329.63, 0.12, 0.28, 'sine', 0.045]])
}

/** 여러 번 막혔을 때: 괜찮다는 느낌의 한 음 (힌트를 권하는 안내와 함께) */
export function playGentle() {
    engine.play('gentle', 2, [[440, 0, 0.5, 'sine', 0.045], [554.37, 0.05, 0.55, 'sine', 0.03]])
}

/** 힌트 열기: 작은 종소리 */
export function playHint() {
    engine.play('hint', 1, [[1318.5, 0, 0.35, 'sine', 0.04], [1975.5, 0.02, 0.25, 'sine', 0.02]])
}

/** 실습 환경 준비 완료: 짧게 올라가는 두 음 */
export function playReady() {
    engine.play('ready', 1, [[659.25, 0, 0.16, 'sine', 0.045], [987.77, 0.1, 0.3, 'sine', 0.045]])
}

// 마지막으로 째깍한 (마감 시각, 남은 초). 문제를 옮겨 화면이 새로 만들어져도 같은 초에 두 번 울리지 않게 여기 둔다
let lastTick = ''
/** 시험형 마지막 10초: 남은 초마다 한 번 조용한 째깍 */
export function playTick(deadlineMs: number, left: number) {
    const key = `${deadlineMs}:${left}`
    if (key === lastTick) return
    lastTick = key
    engine.play(`tick-${left}`, 1, [[1200, 0, 0.04, 'square', 0.015]])
}

/** 세트·단원 완료: 팡파르 */
export function playFanfare() {
    engine.play('fanfare', 3, [
        ...[523.25, 659.25, 783.99, 1046.5].map((f, i): Note => [f, i * 0.12, 0.28]),
        ...[783.99, 1046.5, 1318.5].map((f, i): Note => [f, 0.55 + i * 0.1, 0.5, 'triangle', 0.06]),
    ])
}
