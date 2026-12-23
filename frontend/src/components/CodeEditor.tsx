// 파이썬 코드 편집기 (docs/specs/spec_code_editor_quests.md). CodeMirror 6 을 쓰고, 코드 편집기 문제에서만 불러온다(lazy import).
// 값은 부모가 들고 있고(value/onChange), 바깥에서 값이 바뀌면(처음 코드로) 편집기 글을 바꾼다.
import { useEffect, useRef } from 'react'
import { EditorView, basicSetup } from 'codemirror'
import { keymap } from '@codemirror/view'
import { Compartment, EditorState } from '@codemirror/state'
import { indentWithTab } from '@codemirror/commands'
import { indentUnit } from '@codemirror/language'
import { python } from '@codemirror/lang-python'
import { oneDark } from '@codemirror/theme-one-dark'
import { currentTheme, subscribeTheme } from '../theme'

interface Props {
    value: string
    onChange: (code: string) => void
    fontSize: number
    label: string // 화면 읽기 프로그램에 알릴 이름
    plain?: boolean // 파이썬이 아닌 파일 (색을 입히지 않는다)
    lineEnd?: '\n' | '\r\n' // 줄을 나누는 글자. 정하면 다른 줄 끝 글자는 있는 그대로 둔다 (실습 파일을 열기만 해도 바뀌지 않게). 만든 뒤에는 바뀌지 않는다
    wrap?: boolean // 긴 줄을 접어 보인다
    indent?: number // Tab 으로 들여 쓸 칸 수
    onSave?: () => void // ⌘S·Ctrl+S
    onFocus?: () => void
}

const sizeTheme = (px: number) => EditorView.theme({
    '&': { height: '100%', fontSize: `${px}px` },
    '.cm-scroller': { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', lineHeight: '1.5' },
})

export default function CodeEditor({ value, onChange, fontSize, label, plain, lineEnd, wrap, indent, onSave, onFocus }: Props) {
    const host = useRef<HTMLDivElement>(null)
    const view = useRef<EditorView | null>(null)
    const onChangeRef = useRef(onChange)
    useEffect(() => { onChangeRef.current = onChange }, [onChange])
    const onSaveRef = useRef(onSave)
    const onFocusRef = useRef(onFocus)
    useEffect(() => { onSaveRef.current = onSave; onFocusRef.current = onFocus }, [onSave, onFocus])
    const themeSlot = useRef(new Compartment())
    const sizeSlot = useRef(new Compartment())

    useEffect(() => {
        const v = new EditorView({
            parent: host.current!,
            state: EditorState.create({
                doc: value,
                extensions: [
                    basicSetup,
                    keymap.of([indentWithTab]), // Tab 은 들여쓰기 (Esc 다음 Tab 은 초점 이동: CodeMirror 기본)
                    ...(onSave ? [keymap.of([{ key: 'Mod-s', preventDefault: true, run: () => { onSaveRef.current?.(); return true } }])] : []),
                    ...(onFocus ? [EditorView.domEventHandlers({ focus: () => { onFocusRef.current?.() } })] : []),
                    ...(lineEnd ? [EditorState.lineSeparator.of(lineEnd), EditorView.clipboardInputFilter.of((t) => t.replace(/\r\n?|\n/g, lineEnd))] : []),
                    ...(wrap ? [EditorView.lineWrapping] : []),
                    ...(plain ? [] : [python()]),
                    ...(indent ? [indentUnit.of(' '.repeat(indent))] : []),
                    EditorState.tabSize.of(4),
                    themeSlot.current.of(currentTheme() === 'dark' ? oneDark : []),
                    sizeSlot.current.of(sizeTheme(fontSize)),
                    EditorView.contentAttributes.of({ 'aria-label': label, autocapitalize: 'off', autocorrect: 'off', spellcheck: 'false' }),
                    EditorView.updateListener.of((u) => { if (u.docChanged) onChangeRef.current(u.state.sliceDoc()) }),
                ],
            }),
        })
        view.current = v
        const off = subscribeTheme(() => v.dispatch({ effects: themeSlot.current.reconfigure(currentTheme() === 'dark' ? oneDark : []) }))
        return () => { off(); v.destroy(); view.current = null }
        // 편집기는 한 번만 만든다. 값·글꼴 변경은 아래 효과들이 반영한다
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])

    // 바깥에서 값이 바뀐 경우(처음 코드로)만 글을 바꾼다. 타이핑으로 바뀐 값은 이미 같다
    useEffect(() => {
        const v = view.current
        if (v && v.state.sliceDoc() !== value) v.dispatch({ changes: { from: 0, to: v.state.doc.length, insert: value } })
    }, [value])

    useEffect(() => {
        view.current?.dispatch({ effects: sizeSlot.current.reconfigure(sizeTheme(fontSize)) })
    }, [fontSize])

    return <div ref={host} className="h-full min-h-0 overflow-hidden" />
}
