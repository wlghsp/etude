// 효과음 재생기: 음 예약, 우선순위, 겹침 막기, 즉시 멈춤. 무엇을 언제 울릴지는 sound.ts 가 정한다.
// 우선순위가 같거나 높은 소리가 오면 앞선 소리를 끊고, 낮은 소리는 큰 소리가 도는 동안 건너뛴다.

// 테스트에서 흉내 낼 수 있게 쓰는 부분만 적는다
export interface AudioLike {
    readonly state: string
    readonly currentTime: number
    readonly destination: unknown
    resume(): Promise<void>
    createGain(): { gain: { value: number; setValueAtTime(v: number, t: number): unknown; exponentialRampToValueAtTime(v: number, t: number): unknown; cancelScheduledValues(t: number): unknown }; connect(n: never): unknown; disconnect(): void }
    createOscillator(): { type: string; frequency: { value: number }; onended: null | (() => void); connect(n: never): unknown; disconnect(): void; start(t: number): void; stop(t: number): void }
}

/** [주파수, 시작(초), 길이(초), 파형?, 크기?] */
export type Note = [number, number, number, OscillatorType?, number?]

const SAME_SOUND_GAP_SEC = 0.5 // 같은 소리가 이 안에 다시 오면 건너뛴다

/** 연속 정답 수에 따라 올릴 반음 수 (2연속부터 둘씩, 한 옥타브까지) */
export function comboSemitones(combo: number): number {
    return Math.min(12, Math.max(0, combo - 1) * 2)
}

export function createEngine(getCtx: () => AudioLike | null) {
    type Voice = { osc: ReturnType<AudioLike['createOscillator']>; g: ReturnType<AudioLike['createGain']>; end: number; prio: number }
    const voices = new Set<Voice>()
    const lastAt = new Map<string, number>()
    let used: AudioLike | null = null // 마지막으로 소리를 낸 오디오. 끈 뒤에도 이 시각으로 멈춘다

    function drop(v: Voice, now: number) {
        if (v.end > now) { try { v.osc.stop(now) } catch { /* 이미 멈춤 */ } }
        v.osc.disconnect()
        v.g.disconnect()
        voices.delete(v)
    }

    return {
        play(name: string, prio: number, notes: Note[]) {
            const ctx = getCtx()
            if (!ctx) return
            if (ctx.state !== 'running') { ctx.resume().catch(() => {}); return } // 잠긴 동안에는 예약하지 않는다 (풀린 뒤에 몰아서 울리지 않게)
            used = ctx
            const now = ctx.currentTime
            for (const v of [...voices]) if (v.end <= now) drop(v, now)
            const last = lastAt.get(name)
            if (last !== undefined && now - last < SAME_SOUND_GAP_SEC) return
            if ([...voices].some((v) => v.prio > prio)) return
            for (const v of [...voices]) drop(v, now)
            lastAt.set(name, now)
            for (const [freq, start, dur, type = 'triangle', gain = 0.07] of notes) {
                const t0 = now + start
                const osc = ctx.createOscillator()
                const g = ctx.createGain()
                osc.type = type
                osc.frequency.value = freq
                g.gain.setValueAtTime(0.0001, t0)
                g.gain.exponentialRampToValueAtTime(gain, t0 + 0.02)
                g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur)
                osc.connect(g as never)
                g.connect(ctx.destination as never)
                const v: Voice = { osc, g, end: t0 + dur + 0.05, prio }
                osc.onended = () => { osc.disconnect(); g.disconnect(); voices.delete(v) }
                osc.start(t0)
                osc.stop(v.end)
                voices.add(v)
            }
        },
        /** 울리는 소리와 예약된 소리를 모두 멈춘다 (효과음을 끌 때) */
        stopAll() {
            const now = (getCtx() ?? used)?.currentTime ?? 0
            for (const v of [...voices]) drop(v, now)
            lastAt.clear() // 다시 켰을 때 확인음이 중복 제한에 걸리지 않게
        },
    }
}
