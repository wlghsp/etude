import type { Line } from './api/toefl'
import { pickVoices, toSentences } from './toefl'

// 브라우저의 읽어 주기로 영어를 들려준다 (docs/specs/spec_toefl.md). 한 번에 하나만 읽는다.

/** 영어 목소리가 아예 없다. 다시 해도 같으니 글로 보여 준다 */
export class NoVoiceError extends Error {}

let turn = 0 // 새로 읽거나 멈추면 오른다. 앞서 읽던 것은 자기 차례가 지난 것을 보고 끝낸다

/** 목소리 목록은 늦게 올 수 있어 잠깐 기다린다 */
async function englishVoices(): Promise<SpeechSynthesisVoice[]> {
    if (!('speechSynthesis' in window)) return []
    const now = pickVoices(speechSynthesis.getVoices())
    if (now.length) return now
    await new Promise<void>((resolve) => {
        const done = () => { clearTimeout(timer); speechSynthesis.removeEventListener('voiceschanged', done); resolve() }
        const timer = setTimeout(done, 1500)
        speechSynthesis.addEventListener('voiceschanged', done)
    })
    return pickVoices(speechSynthesis.getVoices())
}

export function stopSpeaking() {
    turn++
    if ('speechSynthesis' in window) speechSynthesis.cancel()
}

/** 끝까지 읽으면 true, 도중에 멈췄으면 false. 읽을 수 없으면 던진다 */
export async function speak(lines: Line[], rate: number): Promise<boolean> {
    stopSpeaking()
    const mine = turn
    const voices = await englishVoices()
    if (mine !== turn) return false
    if (!voices.length) throw new NoVoiceError('이 브라우저에는 영어 목소리가 없어요. 크롬이나 사파리에서 열면 들을 수 있어요.')
    for (const line of lines) {
        const second = line.who === 'B'
        for (const sentence of toSentences(line.text)) {
            const u = new SpeechSynthesisUtterance(sentence)
            u.voice = second ? voices[1] ?? voices[0] : voices[0]
            u.lang = u.voice.lang
            u.rate = rate
            if (second && voices.length < 2) u.pitch = 0.75 // 목소리가 하나뿐이면 높낮이로 가른다
            await new Promise<void>((resolve, reject) => {
                // 끝났다는 알림이 오지 않는 브라우저가 있어 넉넉히 기다린 뒤 넘어간다. 시작한 적도 없으면 소리가 나지 않은 것이다
                let started = false
                u.onstart = () => { started = true }
                const timer = setTimeout(() => { if (started || mine !== turn) { resolve(); return } speechSynthesis.cancel(); reject(new Error('소리를 내지 못했어요.')) }, (4 + sentence.split(' ').length) * 1000 / rate)
                u.onend = () => { clearTimeout(timer); resolve() }
                u.onerror = (e) => {
                    clearTimeout(timer)
                    if (mine !== turn || e.error === 'canceled' || e.error === 'interrupted') resolve()
                    else reject(new Error('소리를 내지 못했어요.'))
                }
                speechSynthesis.speak(u)
            })
            if (mine !== turn) return false
        }
    }
    return true
}
