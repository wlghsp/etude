// 효과음 재생 규칙 테스트 (Codex 리뷰 2026-11-30 차단 1~3). node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --test frontend/src/soundEngine.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { createEngine, comboSemitones, type AudioLike } from './soundEngine.ts'

// 흉내 낸 Web Audio: 만든 소리마다 시작·정지 시각을 기록한다
function fakeAudio(state: 'running' | 'suspended' = 'running') {
    const voices: Array<{ start: number; stop: number | null; stoppedEarly: boolean; disconnected: boolean }> = []
    let resumed = 0
    const endeds: Array<() => void> = []
    const ctx: AudioLike = {
        get state() { return state },
        currentTime: 10,
        resume: async () => { resumed++; state = 'running' },
        destination: {},
        createGain: () => ({ gain: { value: 1, setValueAtTime() {}, exponentialRampToValueAtTime() {}, cancelScheduledValues() {} }, connect: (n: unknown) => n, disconnect() {} }),
        createOscillator: () => {
            const v = { start: 0, stop: null as number | null, stoppedEarly: false, disconnected: false }
            voices.push(v)
            const osc: { onended: null | (() => void) } & Record<string, unknown> = {
                type: 'sine', frequency: { value: 0 }, onended: null as null | (() => void),
                connect: (n: unknown) => n,
                disconnect() { v.disconnected = true },
                start(t: number) { v.start = t },
                stop(t: number) { if (v.stop !== null && t < v.stop) v.stoppedEarly = true; v.stop = t },
            }
            endeds.push(() => osc.onended?.())
            return osc as unknown as ReturnType<AudioLike['createOscillator']>
        },
    }
    return { ctx, voices, resumed: () => resumed, ended: () => endeds.forEach((f) => f()) }
}

test('끄면 이미 예약된 음까지 바로 멈춘다', () => {
    const a = fakeAudio()
    const e = createEngine(() => a.ctx)
    e.play('fanfare', 3, [[523, 0, 0.3], [784, 0.75, 0.5]])
    e.stopAll()
    assert.ok(a.voices.every((v) => v.stoppedEarly))
})

test('오디오가 잠겨 있으면 음을 예약하지 않고 다시 열기를 시도한다', () => {
    const a = fakeAudio('suspended')
    const e = createEngine(() => a.ctx)
    e.play('success', 2, [[523, 0, 0.2]])
    assert.equal(a.voices.length, 0)
    assert.equal(a.resumed(), 1)
})

test('더 큰 축하가 오면 앞선 짧은 소리를 끊고, 작은 소리는 큰 축하 위에 겹치지 않는다', () => {
    const a = fakeAudio()
    const e = createEngine(() => a.ctx)
    e.play('success', 2, [[523, 0, 0.2]])
    e.play('fanfare', 3, [[523, 0, 0.3]])
    assert.equal(a.voices[0]!.stoppedEarly, true)
    e.play('hint', 1, [[1318, 0, 0.2]])
    assert.equal(a.voices.length, 2) // 팡파르가 도는 동안 힌트 종소리는 건너뛴다
})

test('같은 소리가 짧은 사이에 두 번 오면 한 번만 낸다 (세트·단원 팡파르 겹침)', () => {
    const a = fakeAudio()
    const e = createEngine(() => a.ctx)
    e.play('fanfare', 3, [[523, 0, 0.3]])
    e.play('fanfare', 3, [[523, 0, 0.3]])
    assert.equal(a.voices.length, 1)
})

test('끝난 음은 onended 에서 연결을 정리한다', () => {
    const a = fakeAudio()
    const e = createEngine(() => a.ctx)
    e.play('tick', 1, [[1000, 0, 0.03]])
    a.ended()
    assert.equal(a.voices[0]!.disconnected, true)
})

test('설정을 먼저 꺼서 오디오를 못 얻어도, 쓰던 오디오의 지금 시각으로 예약 음을 멈춘다', () => {
    const a = fakeAudio()
    let on = true
    const e = createEngine(() => (on ? a.ctx : null))
    e.play('fanfare', 3, [[523, 0.75, 0.5]])
    on = false
    e.stopAll()
    assert.equal(a.voices[0]!.stop, 10) // currentTime
})

test('끈 뒤에는 같은 소리 중복 제한을 지워, 곧바로 다시 켜도 확인음이 난다', () => {
    const a = fakeAudio()
    const e = createEngine(() => a.ctx)
    e.play('success', 2, [[523, 0, 0.2]])
    e.stopAll()
    e.play('success', 2, [[523, 0, 0.2]])
    assert.equal(a.voices.length, 2)
})

test('연속 정답이 늘수록 정답음이 반음 둘씩 올라가고 한 옥타브에서 멈춘다', () => {
    assert.equal(comboSemitones(0), 0)
    assert.equal(comboSemitones(1), 0)
    assert.equal(comboSemitones(2), 2)
    assert.equal(comboSemitones(4), 6)
    assert.equal(comboSemitones(20), 12)
})
