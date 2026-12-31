import { useEffect, useRef, useState } from 'react'
import type { Line } from '../../api/toefl'
import { NoVoiceError, speak, stopSpeaking } from '../../speech'

// 토플 화면들이 함께 쓰는 값과 소리 재생

export const PRIMARY = 'rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-6 py-3 font-sans text-body-md font-bold text-white hover:brightness-110 transition-all disabled:opacity-50'
export const QUIET = 'rounded-xl border border-outline-variant px-4 py-3 font-sans text-body-md text-on-surface-variant hover:border-info/60 hover:text-on-surface transition-colors disabled:opacity-50'

/** 문제 하나를 끝냈을 때: 맞은 수(또는 스스로 매긴 점수)와 쓴 글 */
export type OnDone = (correct: number, answer?: string) => void

const RATE_KEY = 'etude.toeflRate'
export const RATES = [0.85, 1, 1.15]
export const savedRate = () => { try { const v = Number(localStorage.getItem(RATE_KEY)); return RATES.includes(v) ? v : 1 } catch { return 1 } }
export const saveRate = (r: number) => { try { localStorage.setItem(RATE_KEY, String(r)) } catch { /* 다음에는 기본 빠르기로 돌아간다 */ } }

/** 소리 재생. 화면을 떠나면 멈춘다 */
export function useSpeaker() {
    const [playing, setPlaying] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [asText, setAsText] = useState(false) // 소리 대신 글로 보여 줄지: 목소리가 없거나, 소리가 나지 않아 글을 골랐을 때
    const alive = useRef(true)
    useEffect(() => { alive.current = true; return () => { alive.current = false; stopSpeaking() } }, [])
    /** 끝까지 들었거나 목소리가 없으면 true (다음으로 간다). 멈췄거나 소리가 잠깐 안 났으면 false (다시 들을 수 있다) */
    const play = async (lines: Line[]): Promise<boolean> => {
        setPlaying(true)
        setError(null)
        try {
            return await speak(lines, savedRate()) && alive.current
        } catch (e) {
            if (!alive.current) return false
            setError((e as Error).message)
            if (e instanceof NoVoiceError) setAsText(true)
            return e instanceof NoVoiceError
        } finally {
            if (alive.current) setPlaying(false)
        }
    }
    return { playing, error, asText, play, showText: () => { stopSpeaking(); setAsText(true) } }
}
