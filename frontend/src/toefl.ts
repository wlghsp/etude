import type { ItemOf } from './api/toefl'

// 토플 연습 화면의 규칙 (docs/specs/spec_toefl.md). 그리기는 pages/Toefl.tsx 와 pages/toefl/ 이 맡는다.

export const countWords = (text: string) => text.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length

/** 빈칸에 쓴 글자가 맞는지. 대소문자와 앞뒤 공백은 보지 않는다 */
export const wordRight = (missing: string, typed: string) => typed.trim().toLowerCase() === missing.toLowerCase()

/** 긴 글을 한 문장씩 나눈다. 한 번에 길게 읽히면 멈추는 브라우저가 있다 */
export const toSentences = (text: string) => (text.match(/[^.?!]+[.?!]*\s*/g) ?? []).map((s) => s.trim()).filter(Boolean)

/** 따라 말하는 시간(초): 시험처럼 8~12초, 문장이 길수록 길다 */
export const repeatSeconds = (sentence: string) => Math.min(12, Math.max(8, 6 + Math.ceil(countWords(sentence) / 3)))
export const INTERVIEW_SECONDS = 45

/** 쓰던 글을 브라우저에 남겨 두는 자리. 서버에 저장된 뒤에만 지운다 */
export const draftKey = (item: string) => `etude.toeflDraft.${item}`

export const clock = (sec: number) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`

/** 스스로 매기는 기준. ETS 채점 기준(2026)을 우리말로 줄였다: 5점부터 1점까지 */
export const RUBRIC: Record<'email' | 'discussion' | 'repeat' | 'interview', string[]> = {
    email: [
        '요구를 모두 채웠고 내용이 넉넉하다. 상대에 맞는 말투이고 문장이 다양하며 실수가 거의 없다.',
        '요구를 대체로 채웠고 읽기 쉽다. 말투가 대체로 맞고 실수가 적다.',
        '뜻은 통하지만 설명이 모자라거나 문법·낱말 실수가 눈에 띈다.',
        '요구 일부가 빠졌고 실수 때문에 뜻이 흐려진다.',
        '낱말이나 짧은 구만 있어 무슨 말인지 알기 어렵다.',
    ],
    discussion: [
        '물음에 딱 맞고 까닭·예가 잘 펼쳐졌다. 문장이 다양하고 낱말이 정확하며 실수가 거의 없다.',
        '물음에 맞고 이해하기 쉽다. 까닭·예가 알맞게 있고 실수가 적다.',
        '대체로 맞지만 까닭이나 예가 모자라거나 흐리다. 실수가 눈에 띈다.',
        '토론에 보태려 했지만 설명이 거의 없거나 따라가기 어렵다.',
        '생각이 이어지지 않거나 물음과 거의 상관이 없다.',
    ],
    repeat: [
        '한 낱말도 다르지 않게 말했고 또렷하다.',
        '뜻은 그대로인데 작은 낱말 한두 개나 내용 낱말 하나가 다르다.',
        '완전한 문장이지만 빠지거나 바뀐 낱말이 여럿이다.',
        '많은 부분이 빠져 문장이 되지 않는다.',
        '몇 낱말만 말했다.',
    ],
    interview: [
        '물음에 다 답하고 내용이 넉넉하다. 자연스러운 빠르기이고 문법과 낱말이 정확하다.',
        '물음에 답했고 대체로 분명하다. 가끔 멈추지만 뜻을 알아듣는 데 문제가 없다.',
        '답은 했지만 내용이 짧거나 자주 멈춘다. 문법·낱말의 한계가 보인다.',
        '물음과 조금만 이어지고 덧붙인 내용이 거의 없다.',
        '몇 낱말만 말했거나 알아듣기 어렵다.',
    ],
}

/** AI 에게 붙여 넣을 글: 과제, 쓴 글, 기준 */
export const reviewRequest = (item: ItemOf<'writing'>, answer: string) => [
    `TOEFL iBT(2026년 형식) 쓰기 과제의 답을 채점해 줘. 아래 기준으로 0~5점을 매기고, 까닭을 우리말로 알려 줘. 고칠 문장은 "내 문장 → 고친 문장 → 까닭"으로 다섯 개까지 보여 주고, 5점이 되려면 무엇을 바꿔야 하는지 하나만 골라 줘.`,
    `[기준]\n${RUBRIC[item.form].map((r, i) => `${5 - i}점: ${r}`).join('\n')}`,
    `[과제] ${item.minutes}분\n${item.prompt.replace(/\*\*/g, '')}`,
    `[내 답] ${countWords(answer)}단어\n${answer.trim()}`,
].join('\n\n')

export interface VoiceLike { name: string; lang: string }
// 장난 목소리와 오래된 기계음 (macOS·iOS). 듣기 연습에 맞지 않는다
const ODD_VOICE = /^(Albert|Bad News|Bahh|Bells|Boing|Bubbles|Cellos|Deranged|Eddy|Flo|Fred|Good News|Grandma|Grandpa|Hysterical|Jester|Junior|Kathy|Organ|Pipe Organ|Ralph|Reed|Rocko|Sandy|Shelley|Superstar|Trinoids|Whisper|Wobble|Zarvox)\b/
const GOOD_VOICE = /Natural|Premium|Enhanced|Google|Siri|Samantha|Alex|Ava|Allison|Tom\b|Evan|Zoe|Aria|Jenny|Guy|Daniel|Karen/

/** 두 사람의 목소리를 고른다. 미국 영어의 좋은 목소리가 먼저고, 영어 목소리가 없으면 빈 배열 */
export function pickVoices<T extends VoiceLike>(voices: T[]): T[] {
    const english = voices.filter((v) => /^en([-_]|$)/i.test(v.lang))
    const usable = english.filter((v) => !ODD_VOICE.test(v.name))
    const rank = (v: T) => (GOOD_VOICE.test(v.name) ? 0 : 2) + (/^en[-_]US/i.test(v.lang) ? 0 : 1)
    return [...(usable.length ? usable : english)].sort((a, b) => rank(a) - rank(b)).slice(0, 2)
}
