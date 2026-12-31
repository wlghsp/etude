// 토플 연습 화면 규칙 테스트 (docs/specs/spec_toefl.md):
//   backend/node_modules/.bin/tsx --test frontend/src/toefl.test.ts
import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import { clock, countWords, pickVoices, repeatSeconds, reviewRequest, RUBRIC, toSentences, wordRight } from './toefl.ts'

describe('토플 화면 규칙', () => {
    it('단어를 세고 빈칸을 맞춰 본다', () => {
        assert.equal(countWords(' Hi, I am  here - now.\n\n10 days '), 7)
        assert.equal(countWords(''), 0)
        assert.equal(wordRight('ves', ' VES '), true)
        assert.equal(wordRight('ves', 've'), false)
    })
    it('소리로 읽을 글을 문장으로 나누고 빠뜨리지 않는다', () => {
        assert.deepEqual(toSentences('Stop. Why? It is "fine" now!'), ['Stop.', 'Why?', 'It is "fine" now!'])
        assert.deepEqual(toSentences('no mark'), ['no mark'])
    })
    it('따라 말하는 시간은 8~12초다', () => {
        assert.equal(repeatSeconds('Put it down.'), 8)
        assert.equal(repeatSeconds(Array(30).fill('word').join(' ')), 12)
        assert.equal(clock(65), '1:05')
    })
    it('목소리: 미국 영어의 좋은 것이 먼저, 장난 목소리는 뺀다', () => {
        const v = (name: string, lang: string) => ({ name, lang })
        const all = [v('Yuna', 'ko-KR'), v('Bells', 'en-US'), v('Daniel', 'en-GB'), v('Zzz', 'en-US'), v('Samantha', 'en-US')]
        assert.deepEqual(pickVoices(all).map((x) => x.name), ['Samantha', 'Daniel'])
        assert.deepEqual(pickVoices([v('Bells', 'en-US')]).map((x) => x.name), ['Bells'])
        assert.deepEqual(pickVoices([v('Yuna', 'ko-KR')]), [])
    })
    it('AI 에게 물어볼 글에 과제·기준·답이 모두 있다', () => {
        const text = reviewRequest({ kind: 'writing', form: 'email', minutes: 7, prompt: 'Write to **Chris**.' } as never, 'Hi Chris, thanks.')
        for (const part of ['Write to Chris.', 'Hi Chris, thanks.', '3단어', RUBRIC.email[0], '1점:']) assert.ok(text.includes(part), part)
        assert.ok(Object.values(RUBRIC).every((r) => r.length === 5))
    })
})
