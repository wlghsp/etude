// 토플 연습 문제의 형식 (docs/specs/spec_toefl.md). 문제의 key 는 toefl_attempt.item 에 저장되므로 배포한 뒤에는 바꾸지 않는다.

/** 소리로 읽을 한 마디. who 가 다르면 다른 목소리로 읽는다 */
export interface Line { who: 'A' | 'B'; text: string }

/** choices[0] 이 정답이다. 내보낼 때 섞으므로 해설(why)에서 보기의 번호나 자리를 말하지 않는다 */
export interface QuestionSource { q: string; say?: string; choices: [string, string, string, string]; why: string }

export interface SentenceSource {
    context: string
    /** 맞는 순서로 적은 조각들. 화면에는 섞어서 보인다 */
    pieces: string[]
    /** 문장 끝의 부호 */
    end: '.' | '?'
    /** 다른 순서도 맞을 때 그 순서 (pieces 의 번호) */
    also?: number[][]
    why: string
}

export type ItemSource = { key: string; title: string } & (
    | { kind: 'words'; text: string; note: string }
    | { kind: 'questions'; passage?: string; audio?: Line[]; scene?: string; questions: QuestionSource[] }
    | { kind: 'sentences'; sentences: SentenceSource[] }
    | { kind: 'writing'; form: 'email' | 'discussion'; minutes: number; minWords: number; prompt: string; sample: string; points: string }
    | { kind: 'repeat'; scene: string; sentences: string[] }
    | { kind: 'interview'; scene: string; questions: Array<{ ask: string; sample: string }> }
)

export interface Task { key: string; title: string; tip: string; items: ItemSource[] }
export interface Section { key: string; title: string; tasks: Task[] }
