// 파일 편집기 문제의 편집기 칸 (docs/specs/spec_file_editor_quests.md): 파일 이름(여럿이면 탭), 편집기, 실행 명령.
// 실행은 저장한 뒤 onRun 으로 터미널에 맡긴다. 채점은 문제 칸이 하고, 그 전에 saveRef 의 함수로 저장을 부탁한다.
import { lazy, Suspense, useCallback, useEffect, useRef, useState, type RefObject } from 'react'
import { readLabFile, saveLabFile } from '../api/quest'
import { fileErrorMessage, isFileChanged, isFileUnsupported } from '../fileError'
import { isCrlf } from '../lineEnd'
import { clearFileDraft, loadFileDraft, saveFileDraft } from '../fileDraft'

const CodeEditor = lazy(() => import('./CodeEditor'))

interface FileState { text: string; saved: string; version: string } // saved: 실습 환경에 있는 내용

interface Props {
    userId: number
    questId: number
    containerId: string // 실습 환경이 준비되기 전에는 빈 문자열
    sessionId: string
    files: string[]
    runs: string[]
    onRun: (command: string) => void
    saveRef: RefObject<(() => Promise<string | null>) | null> // 채점 전에 부른다: 저장하지 못했으면 이유를 돌려준다
    fontSize: number
}

const nameOf = (path: string) => path.slice(path.lastIndexOf('/') + 1)

export function FilePane({ userId, questId, containerId, sessionId, files, runs, onRun, saveRef, fontSize }: Props) {
    const [states, setStates] = useState<Record<number, FileState>>({})
    const [active, setActive] = useState(0)
    const [error, setError] = useState<string | null>(null)
    const [unsupported, setUnsupported] = useState<ReadonlySet<number>>(new Set()) // 편집기로 열 수 없는 파일의 번호
    const [conflict, setConflict] = useState<number | null>(null) // 터미널에서도 바뀐 파일의 번호
    const [saving, setSaving] = useState(false)
    const [resolving, setResolving] = useState(false)
    const alive = useRef(true) // 문제를 옮긴 뒤 늦게 끝난 저장이 새 문제의 터미널에 명령을 치지 않게
    useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])
    // 저장이 기다리는 사이에도 최신 글을 보도록 화면 값과 함께 둔다
    const latest = useRef(states)
    const put = useCallback((i: number, s: FileState) => {
        latest.current = { ...latest.current, [i]: s }
        setStates(latest.current)
    }, [])

    const target = useCallback((file: number) => ({ containerId, questId, sessionId, file }), [containerId, questId, sessionId])

    // 실습 환경의 내용을 읽는다. 저장하지 않은 글은 그 파일이 그대로일 때만 이어 쓴다
    const load = useCallback(async (i: number) => {
        let r: Awaited<ReturnType<typeof readLabFile>>
        try { r = await readLabFile(target(i)) } catch (e) {
            if (!isFileUnsupported(e)) throw e
            setUnsupported((prev) => new Set(prev).add(i))
            return
        }
        setUnsupported((prev) => new Set([...prev].filter((n) => n !== i)))
        const draft = loadFileDraft(userId, questId, i, r.version)
        if (draft === null) clearFileDraft(userId, questId, i)
        put(i, { text: draft ?? r.text, saved: r.text, version: r.version })
    }, [target, userId, questId, put])

    useEffect(() => {
        if (!containerId) return
        let off = false
        void Promise.all(files.map((_, i) => load(i))).then(() => { if (!off) setError(null) }).catch((e) => { if (!off) setError(fileErrorMessage(e)) })
        return () => { off = true }
    }, [containerId, files, load])

    const dirty = (i: number) => { const s = states[i]; return s !== undefined && s.text !== s.saved }

    async function saveOne(i: number): Promise<string | null> {
        const s = latest.current[i]
        if (!s || s.text === s.saved) return null
        try {
            const { version } = await saveLabFile(target(i), s.text, s.version)
            const now = latest.current[i]!
            put(i, { text: now.text, saved: s.text, version })
            if (now.text === s.text) clearFileDraft(userId, questId, i)
            else saveFileDraft(userId, questId, i, { version, text: now.text })
            return null
        } catch (e) {
            if (isFileChanged(e)) { setConflict(i); setActive(i) }
            return fileErrorMessage(e)
        }
    }

    const busy = useRef<Promise<string | null> | null>(null)
    // 저장이 겹치면 앞의 저장이 끝난 뒤 이어서 한다 (같은 version 으로 두 번 보내면 뒤의 것이 거절된다)
    async function saveAll(): Promise<string | null> {
        const run = (busy.current ?? Promise.resolve(null)).then(async () => {
            for (let i = 0; i < files.length; i++) {
                // 처음 읽기가 실패했으면 여기서 다시 읽는다. 편집기로 열 수 없는 파일에는 저장할 글도 없으니 지나간다
                if (!latest.current[i]) {
                    try { await load(i) } catch (e) { return fileErrorMessage(e) }
                }
                const err = await saveOne(i)
                if (err) return err
            }
            return null
        })
        busy.current = run
        setSaving(true)
        const err = await run
        if (busy.current === run) { busy.current = null; setSaving(false) }
        setError(err)
        if (!err) setConflict(null)
        return err
    }
    useEffect(() => {
        saveRef.current = saveAll
        return () => { saveRef.current = null }
    })

    // 터미널에서 고쳤을 수 있다: 저장 안 한 글이 없으면 편집기에 돌아올 때 새 내용을 읽는다
    function refresh() {
        if (!containerId || busy.current) return
        const i = active, before = latest.current[i]
        if (!before || before.text !== before.saved) return
        readLabFile(target(i)).then((r) => {
            if (latest.current[i] === before && r.version !== before.version) put(i, { text: r.text, saved: r.text, version: r.version })
        }).catch(() => { /* 저장할 때 다시 알려 준다 */ })
    }

    async function resolve(keepMine: boolean) {
        if (conflict === null || resolving) return
        const i = conflict
        setResolving(true)
        try {
            const r = await readLabFile(target(i))
            if (keepMine) {
                put(i, { text: latest.current[i]!.text, saved: r.text, version: r.version })
                setConflict(null)
                await saveAll()
            } else {
                clearFileDraft(userId, questId, i)
                put(i, { text: r.text, saved: r.text, version: r.version })
                setConflict(null)
                setError(null)
            }
        } catch (e) { setError(fileErrorMessage(e)) } finally { setResolving(false) }
    }

    async function run(command: string) {
        if (await saveAll() || !alive.current) return
        onRun(command)
    }

    const s = states[active]
    const path = files[active]!
    const lineEnd = s && isCrlf(s.saved) ? '\r\n' : '\n'
    return (
        <div data-file-pane className="flex h-full min-h-0 flex-col">
            <div className="flex shrink-0 items-center gap-1 border-b border-outline-variant bg-surface px-2 py-1">
                <div role="tablist" aria-label="고칠 파일" className="flex min-w-0 flex-1 gap-1 overflow-x-auto">
                    {files.map((f, i) => (
                        <button
                            key={f}
                            role="tab"
                            aria-selected={i === active}
                            title={f}
                            onClick={() => setActive(i)}
                            className={`flex shrink-0 items-center gap-1.5 rounded-md px-2 py-1 font-mono text-code-sm ${i === active ? 'bg-surface-container-high text-on-surface' : 'text-on-surface-variant hover:text-on-surface'}`}
                        >
                            {files.length === 1 ? f : nameOf(f)}
                            {dirty(i) && <span className="h-2 w-2 rounded-full bg-warning" title="저장하지 않은 글이 있어요" aria-label="저장하지 않음" />}
                        </button>
                    ))}
                </div>
                <button onClick={() => { void saveAll() }} disabled={!s || saving || !files.some((_, i) => dirty(i))} className="shrink-0 rounded-md px-3 py-1 font-sans text-label-caps text-info hover:bg-info/10 disabled:opacity-40">{saving ? '저장 중' : '저장'}</button>
            </div>
            {conflict !== null ? (
                <div role="alert" className="flex shrink-0 flex-wrap items-center gap-2 border-b border-outline-variant bg-warning/10 px-3 py-2 font-sans text-body-md text-on-surface">
                    <span>{nameOf(files[conflict]!)} 이 터미널에서도 바뀌었어요. 어느 쪽을 쓸까요?</span>
                    <button onClick={() => { void resolve(false) }} disabled={resolving} className="rounded-md px-2 py-0.5 font-bold text-info hover:bg-info/10">터미널 내용 불러오기</button>
                    <button onClick={() => { void resolve(true) }} disabled={resolving} className="rounded-md px-2 py-0.5 font-bold text-info hover:bg-info/10">내 글로 덮어쓰기</button>
                </div>
            ) : null}
            {error && <p role="alert" className="shrink-0 border-b border-outline-variant bg-error/5 px-3 py-2 font-sans text-body-md text-error">{error}{!s && <button onClick={() => { setError(null); load(active).catch((e) => setError(fileErrorMessage(e))) }} className="ml-2 rounded-md px-2 py-0.5 font-bold text-info hover:bg-info/10">다시 불러오기</button>}</p>}
            <div className="min-h-0 flex-1">
                {s
                    ? <Suspense fallback={<p className="p-4 font-sans text-body-md text-on-surface-variant">편집기를 불러오고 있어요…</p>}>
                        <CodeEditor
                            key={`${active}-${lineEnd}`}
                            value={s.text}
                            onChange={(text) => {
                                const cur = latest.current[active]!
                                put(active, { ...cur, text })
                                if (text === cur.saved) clearFileDraft(userId, questId, active)
                                else saveFileDraft(userId, questId, active, { version: cur.version, text })
                            }}
                            fontSize={fontSize}
                            label={`${path} 편집기`}
                            plain={!path.endsWith('.py')}
                            lineEnd={lineEnd}
                            wrap
                            indent={path.endsWith('.py') ? 4 : 2}
                            onSave={() => { void saveAll() }}
                            onFocus={refresh}
                        />
                    </Suspense>
                    : unsupported.has(active)
                    ? <p className="p-4 font-sans text-body-md text-on-surface">편집기로 열 수 없는 파일이에요. 터미널에서 고쳐 주세요.</p>
                    : !error && <p className="p-4 font-sans text-body-md text-on-surface-variant">파일을 불러오고 있어요…</p>}
            </div>
            {runs.length > 0 && (
                <div className="max-h-28 shrink-0 space-y-1 overflow-y-auto border-t border-outline-variant bg-surface px-2 py-1.5">
                    {runs.map((r) => (
                        <div key={r} className="flex items-center gap-2">
                            <button onClick={() => { void run(r) }} disabled={!s || saving} aria-label={`실행: ${r}`} className="shrink-0 rounded-md border border-info px-3 py-1 font-sans text-label-caps text-info hover:bg-info/10 disabled:opacity-40">실행</button>
                            <code className="min-w-0 flex-1 truncate font-mono text-code-sm text-on-surface-variant" title={r}>{r}</code>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}
