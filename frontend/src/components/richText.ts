// 문제 본문의 간단한 꾸밈 문법을 조각으로 나눈다.
// - 코드: CommonMark 처럼 같은 개수의 백틱으로 연다/닫는다. 백틱을 글자로 보이려면 ``` `order` ``` 처럼 더 긴 백틱으로 감싼다.
//   백틱 두 개 이상으로 감쌌고 안쪽 양 끝이 모두 공백이면 한 칸씩 떼어 낸다 (백틱 하나짜리는 `M ` 처럼 공백도 내용이라 그대로 둔다).
//   짝이 없는 백틱은 글자 그대로 둔다.
// - 굵게: **별표 두 개**
// - 코드 블록: ```python 처럼 여는 백틱 세 개 이상에 바로 붙인 언어 이름은 떼고 내용만 남긴다.
export type RichPart = { kind: 'text' | 'code' | 'strong'; text: string }

export function parseRich(text: string): RichPart[] {
    const parts: RichPart[] = []
    let buf = ''
    let i = 0
    const flush = () => { if (buf) { parts.push({ kind: 'text', text: buf }); buf = '' } }
    while (i < text.length) {
        if (text[i] === '`') {
            let n = 0
            while (text[i + n] === '`') n++
            const close = findRun(text, i + n, n)
            if (close < 0) { buf += text.slice(i, i + n); i += n; continue }
            let code = text.slice(i + n, close)
            if (n > 2) code = code.replace(/^[A-Za-z][\w+-]*(?=\n)/, '')
            if (n > 1 && code.length > 2 && code.startsWith(' ') && code.endsWith(' ') && code.trim()) code = code.slice(1, -1)
            flush()
            parts.push({ kind: 'code', text: code })
            i = close + n
            continue
        }
        if (text.startsWith('**', i)) {
            const end = text.indexOf('**', i + 2)
            const inner = end < 0 ? '' : text.slice(i + 2, end)
            if (inner && !inner.includes('*')) {
                flush()
                parts.push({ kind: 'strong', text: inner })
                i = end + 2
                continue
            }
        }
        buf += text[i]
        i++
    }
    flush()
    return parts
}

// from 부터 정확히 n 개짜리 백틱 덩어리를 찾는다 (더 길거나 짧은 덩어리는 건너뛴다).
function findRun(text: string, from: number, n: number): number {
    let j = from
    while (j < text.length) {
        if (text[j] !== '`') { j++; continue }
        let m = 0
        while (text[j + m] === '`') m++
        if (m === n) return j
        j += m
    }
    return -1
}
