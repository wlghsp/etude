// 풀이(solution)를 따라 칠 단계로 나눈다: 주석 줄은 다음 명령의 설명, 명령은 한 단계씩.
// 한 줄씩 붙여 넣으면 깨지는 것은 한 단계로 묶는다: 줄 끝 역슬래시 이어 쓰기, heredoc(<<EOF … EOF, 어느 줄에서 시작해도),
// 여러 줄에 걸친 블록(do … done, then … fi, case … esac, { … }, ( … )). 셸 문법을 다 해석하지는 않으므로 화면은 "전체 복사"도 함께 둔다.

// 파일을 고치는 단계는 ```edit <경로> … ``` 블록이다 (docs/specs/spec_file_editor_quests.md): 줄 첫 글자 ' ' 그대로, '-' 지울 줄, '+' 넣을 줄.

export interface EditLine { op: ' ' | '-' | '+'; text: string }
export interface SolutionStep { note: string; command: string; edit?: { file: string; lines: EditLine[] } }

// 따옴표가 줄을 넘어 열려 있는지: 작은따옴표·큰따옴표 짝을 줄 단위로 이어 센다 (주석 # 뒤는 무시)
function quoteState(line: string, open: "'" | '"' | null): "'" | '"' | null {
    for (let i = 0; i < line.length; i++) {
        const c = line[i]!
        if (open === "'") { if (c === "'") open = null; continue }
        if (open === '"') { if (c === '\\') { i++; continue } if (c === '"') open = null; continue }
        if (c === '\\') { i++; continue }
        if (c === '#' && (i === 0 || /\s/.test(line[i - 1]!))) break
        if (c === "'" || c === '"') open = c
    }
    return open
}

// 블록을 여는 말과 닫는 말의 개수 차이 (따옴표 안의 단어까지 세는 단순 계산)
function depthDelta(line: string): number {
    const code = line.replace(/\s#.*$/, '').replace(/'[^']*'|"[^"]*"/g, '')
    const count = (re: RegExp) => (code.match(re) ?? []).length
    const opens = count(/(^|[;\s])(do|then)(?=$|[;\s])/g) - count(/(^|[;\s])elif(?=[;\s])/g) + count(/(^|[;\s])case(?=\s)/g)
        + count(/\{\s*$/g) + count(/\(\s*$/g)
    const closes = count(/(^|[;\s])(done|fi|esac)(?=$|[;\s)])/g) + count(/^\s*\}/g) + count(/^\s*\)/g)
    return opens - closes
}

export function solutionSteps(solution: string): SolutionStep[] {
    const lines = solution.replace(/\r\n/g, '\n').split('\n')
    const steps: SolutionStep[] = []
    let notes: string[] = []
    let i = 0
    while (i < lines.length) {
        const line = lines[i]!
        const trimmed = line.trim()
        if (trimmed === '') { i++; continue }
        if (trimmed.startsWith('#')) { notes.push(trimmed.replace(/^#+\s*/, '')); i++; continue }
        const editOpen = /^```edit (\S+)$/.exec(trimmed)
        const editEnd = editOpen ? lines.indexOf('```', i + 1) : -1
        if (editOpen && editEnd > 0) {
            const body = lines.slice(i + 1, editEnd).map((l): EditLine => {
                const op = l[0] === '-' || l[0] === '+' ? l[0] : ' '
                return { op, text: l.slice(1) }
            })
            steps.push({ note: notes.join(' '), command: '', edit: { file: editOpen[1]!, lines: body } })
            notes = []
            i = editEnd + 1
            continue
        }
        const block: string[] = []
        let depth = 0
        let heredoc: { mark: string; dash: boolean } | null = null
        let quote: "'" | '"' | null = null
        while (i < lines.length) {
            const cur = lines[i++]!
            block.push(cur)
            if (heredoc !== null) {
                // << 는 줄 전체가 끝 표시와 같아야 하고, <<- 는 앞쪽 탭만 지우고 비교한다
                if ((heredoc.dash ? cur.replace(/^\t+/, '') : cur) !== heredoc.mark) continue
                heredoc = null // 끝 표시 줄: 열린 블록이 없으면 여기서 단계가 끝난다
                if (depth > 0) continue
                break
            }
            const wasQuoted = quote !== null
            quote = quoteState(cur, quote)
            if (wasQuoted || quote !== null) { if (quote !== null) continue } // 여러 줄 따옴표 안은 끝날 때까지 한 단계
            depth += depthDelta(cur)
            const here = /<<(-?)\s*(['"]?)([A-Za-z_][\w.-]*)\2/.exec(cur)
            if (here) { heredoc = { mark: here[3]!, dash: here[1] === '-' }; continue }
            if (/\\$/.test(cur)) continue
            if (depth > 0) continue
            break
        }
        steps.push({ note: notes.join(' '), command: block.join('\n') })
        notes = []
    }
    if (notes.length > 0) steps.push({ note: notes.join(' '), command: '' })
    return steps
}

/** 고치는 단계에서 복사할 글: 넣을 줄만. 지우기만 하는 단계면 빈 글 */
export const editInsertText = (lines: EditLine[]) => lines.filter((l) => l.op === '+').map((l) => l.text).join('\n')
