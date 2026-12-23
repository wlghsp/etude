import { useEffect, useRef, useState, useSyncExternalStore, type RefObject } from "react";
import { Terminal as XTerm } from '@xterm/xterm'
import { FitAddon } from "@xterm/addon-fit";
import '@xterm/xterm/css/xterm.css'
import { issueTerminalTicket, terminalSocketUrl } from '../api/terminal'
import { ETUDE_BANNER } from '../banner'
import { LoadingScreen } from './LoadingScreen'
import { elapsedLabel } from '../waitHint'
import { currentTheme, subscribeTheme, xtermTheme } from '../theme'
import { withCtrl, arrowKey, type Arrow } from '../terminalKeys'
import { typeChunks } from '../terminalType'

// 휴대폰 보조 키 줄 (화면 키보드에 없거나 찾기 어려운 키)
type HelperKey = 'esc' | 'tab' | 'ctrl' | Arrow | '|' | '~'
const HELPER_KEYS: { key: HelperKey; label: string; title: string }[] = [
    { key: 'esc', label: 'Esc', title: 'Esc' },
    { key: 'tab', label: 'Tab', title: 'Tab (자동 완성)' },
    { key: 'ctrl', label: 'Ctrl', title: 'Ctrl: 누른 뒤 글자 하나 (예: C 를 치면 Ctrl+C)' },
    { key: 'left', label: '←', title: '왼쪽' },
    { key: 'up', label: '↑', title: '위 (이전 명령)' },
    { key: 'down', label: '↓', title: '아래 (다음 명령)' },
    { key: 'right', label: '→', title: '오른쪽' },
    { key: '|', label: '|', title: '파이프 |' },
    { key: '~', label: '~', title: '홈 디렉터리 ~' },
]

export type TerminalStatus = 'connecting' | 'connected' | 'ended'

interface Props {
    questId: number
    fontSize: number
    onConnected: (containerId: string) => void
    // 연결 상태가 바뀔 때 (상위의 로딩·상태 표시용). 연결을 만들지 못했거나 끊기면 'ended'
    onStatus: (status: TerminalStatus) => void
    waitHint?: string // 기다리는 동안 보여 줄 예상 시간 (실습 종류마다 다르다)
    typeRef?: RefObject<((command: string) => void) | null> // 바깥 버튼이 명령을 대신 칠 때 부른다 (파일 편집기의 실행)
    onRetry?: () => void // 연결이 끊기거나 실패했을 때 "다시 연결" 버튼이 부른다 (환경을 새로 준비한다)
}

export function Terminal({ questId, fontSize, onConnected, onStatus, waitHint, typeRef, onRetry }: Props) {
    const containerRef = useRef<HTMLDivElement>(null)
    const [loading, setLoading] = useState(true)
    const [failed, setFailed] = useState(false) // 연결이 끊겼거나 준비에 실패했다 → 다시 연결 버튼을 띄운다
    const [waited, setWaited] = useState(0)
    useEffect(() => {
        if (!loading) return
        const t = setInterval(() => setWaited((n) => n + 1), 1000)
        return () => clearInterval(t)
    }, [loading])
    // 연결 effect는 한 번만 실행되므로, 글꼴 크기 변경은 ref로 살아 있는 터미널에 전달한다
    const termRef = useRef<XTerm | null>(null)
    const resizeRef = useRef<() => void>(() => {})
    const sendRef = useRef<(data: string) => void>(() => {}) // 보조 키 줄이 서버로 보낸다
    // 휴대폰 보조 키의 Ctrl: 켜 두면 다음에 친 한 글자를 Ctrl+글자로 보내고 꺼진다
    const [ctrlOn, setCtrlOn] = useState(false)
    const ctrlRef = useRef(false)
    const setCtrl = (on: boolean) => { ctrlRef.current = on; setCtrlOn(on) }
    const initialFontSize = useRef(fontSize)
    const theme = useSyncExternalStore(subscribeTheme, currentTheme)
    const initialTheme = useRef(theme)

    useEffect(() => {
        if (!termRef.current) return
        termRef.current.options.theme = xtermTheme(theme)
        termRef.current.options.minimumContrastRatio = theme === 'light' ? 4.5 : 1 // 밝은 바탕에서 옅은 색(배너 등)을 읽히게 진하게 보정
    }, [theme])

    useEffect(() => {
        if (!termRef.current) return
        termRef.current.options.fontSize = fontSize
        resizeRef.current() // 칸 수가 바뀌므로 맞춰 다시 계산하고 서버에도 알린다
    }, [fontSize])

    useEffect(() => {
        const term = new XTerm({ cursorBlink: true, fontSize: initialFontSize.current, fontFamily: 'monospace', lineHeight: 1.2, theme: xtermTheme(initialTheme.current), minimumContrastRatio: initialTheme.current === 'light' ? 4.5 : 1 })
        const fitAddon = new FitAddon()
        term.loadAddon(fitAddon)
        term.open(containerRef.current!)
        fitAddon.fit()
        term.write(ETUDE_BANNER)

        onStatus('connecting')

        // ticket을 받은 뒤에야 연결하므로 ws는 나중에 생긴다. 그 전에 언마운트되면 연결하지 않는다.
        let ws: WebSocket | null = null
        let cancelled = false

        const sendResize = () => {
            fitAddon.fit()
            if (!ws || ws.readyState !== WebSocket.OPEN) return
            const { cols, rows } = term
            ws.send(JSON.stringify({ type: 'resize', cols, rows }))
        }


        termRef.current = term
        resizeRef.current = sendResize

        // 브라우저 창 크기 변경 대응
        // 폭을 끌어 조절하는 동안 프레임마다 서버로 보내지 않도록 한 프레임에 한 번만 맞춘다
        let raf = 0
        const resizeObserver = new ResizeObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(sendResize) })
        resizeObserver.observe(containerRef.current!)

        const connect = (ticket: string) => {
            const socket = new WebSocket(terminalSocketUrl(ticket))
            ws = socket
            socket.binaryType = 'arraybuffer'

            // WebSocket 연결 성공 시 최소 1회
            socket.onopen = () => sendResize()

            socket.onmessage = (e) => {
                // binary면 터미널 출력, string이면 JSON 메시지
                if (e.data instanceof ArrayBuffer) {
                    term.write(new Uint8Array(e.data))
                    return
                }

                try {
                    const msg = JSON.parse(e.data)
                    if (msg.type === 'connected') {
                        onConnected(msg.containerId)
                    onStatus('connected')
                        setLoading(false)
                        // onopen 시점의 resize는 백엔드 핸들러 등록 전이라 유실될 수 있어 다시 보낸다
                        sendResize()
                    }
                } catch {
                    term.write(e.data)
                }
            }

            // 서버가 연결을 거부하거나 끊으면(무효 ticket, heartbeat 실패 등) 스피너를 계속 돌리지 않는다
            socket.onclose = () => {
                if (cancelled) return
                setLoading(false)
                setFailed(true)
                setCtrl(false)
                onStatus('ended')
                term.write('\r\n\x1b[33m연결이 끊겼어요. 아래 "다시 연결" 을 누르면 실습 환경을 새로 준비해요.\x1b[0m\r\n')
            }
        }

        issueTerminalTicket(questId)
            .then((ticket) => { if (!cancelled) connect(ticket) })
            .catch(() => {
                if (cancelled) return
                setLoading(false)
                setFailed(true)
                onStatus('ended')
                term.write('\r\n\x1b[33m터미널을 준비하지 못했어요. 아래 "다시 연결" 을 눌러 보세요. 계속 안 되면 다시 로그인해 주세요.\x1b[0m\r\n')
            })

        const send = (data: string) => {
            if (ws && ws.readyState === WebSocket.OPEN) ws.send(data)
        }
        sendRef.current = send

        term.onData((data) => {
            // xterm 이 스스로 보내는 응답(포커스 보고 \x1b[I 등)은 Ctrl 을 쓰지 않고 그대로 보낸다
            if (ctrlRef.current && !data.startsWith('\x1b')) {
                setCtrl(false)
                data = withCtrl(data)
            }
            send(data)
        })

        // 클립보드 접근은 보안 컨텍스트(https, localhost)에서만 되고 권한이 막힐 수 있어 실패해도 터미널은 계속 쓴다
        const copySelection = () => {
            const text = term.getSelection()
            if (text) navigator.clipboard.writeText(text).catch(() => {})
        }

        // 드래그로 선택하면 바로 복사한다
        term.onSelectionChange(() => { if (term.hasSelection()) copySelection() })

        term.attachCustomKeyEventHandler((e) => {
            if (e.type !== 'keydown' || !e.ctrlKey || e.altKey || e.metaKey) return true
            const key = e.key.toLowerCase()
            // Ctrl+Shift+C: 복사. 브라우저 기본 동작(개발자 도구 선택기)은 막는다
            if (e.shiftKey && key === 'c') {
                e.preventDefault()
                copySelection()
                return false
            }
            // Ctrl+Shift+V: xterm이 제어 문자를 보내지 않게만 하고, 붙여넣기는 브라우저의 paste 이벤트를 xterm이 처리한다
            if (e.shiftKey && key === 'v') return false
            // 선택이 있을 때 Ctrl+C는 복사만 하고 중단 신호(SIGINT)는 보내지 않는다
            if (!e.shiftKey && key === 'c' && term.hasSelection()) {
                copySelection()
                term.clearSelection()
                return false
            }
            return true
        })

        return () => {
            termRef.current = null
            resizeRef.current = () => {}
            sendRef.current = () => {}
            cancelled = true
            ws?.close()
            term.dispose()
            resizeObserver.disconnect()
        }
    }, []) // eslint-disable-line react-hooks/exhaustive-deps

    useEffect(() => {
        if (!typeRef) return
        typeRef.current = (command) => { for (const part of typeChunks(command)) sendRef.current(part); termRef.current?.scrollToBottom() }
        return () => { typeRef.current = null }
    }, [typeRef])

    // 보조 키: Ctrl 이 켜져 있었으면 끈다 (Ctrl+방향키 같은 조합은 다루지 않는다)
    const pressKey = (key: HelperKey) => {
        if (key === 'ctrl') {
            // 켜면 화면 키보드를 띄워 바로 글자를 칠 수 있게 터미널에 초점을 준다
            setCtrl(!ctrlRef.current)
            termRef.current?.focus()
            return
        }
        setCtrl(false)
        const appCursor = termRef.current?.modes.applicationCursorKeysMode ?? false
        sendRef.current(key === 'esc' ? '\x1b' : key === 'tab' ? '\t' : key === '|' || key === '~' ? key : arrowKey(key, appCursor))
    }

    return (
        <div className="flex flex-1 min-h-0 flex-col">
        <div className="relative flex-1 min-h-0" style={{ background: xtermTheme(theme).background }}>
            {/* 터미널 칸의 남은 높이만큼만 쓴다. 화면 높이(100vh)로 두면 휴대폰처럼 칸이 낮을 때 아래 줄(입력 줄)이 잘린다 */}
            <div ref={containerRef} className="absolute inset-0" style={{ padding: '4px' }} />
            {loading && (
                <div className="absolute inset-0 flex items-center justify-center bg-surface-container-lowest/90">
                    <LoadingScreen message="터미널을 연결하고 있어요" sub={[waitHint ?? '', elapsedLabel(waited)]} />
                </div>
            )}
            {failed && onRetry && (
                <div className="absolute inset-x-0 bottom-6 flex justify-center">
                    <button onClick={onRetry} className="flex items-center gap-2 rounded-xl bg-info px-5 py-3 font-sans text-body-md font-bold text-white shadow-2xl hover:brightness-110">
                        <span className="material-symbols-outlined text-[20px]">refresh</span>다시 연결
                    </button>
                </div>
            )}
        </div>
        {/* 휴대폰 화면 키보드에 없는 키. 누를 때 터미널의 초점을 빼앗지 않아야 키보드가 내려가지 않는다 */}
        {!loading && !failed && (
            <div data-terminal-keys role="toolbar" aria-label="터미널 보조 키" className="md:hidden flex shrink-0 gap-1 border-t border-outline-variant bg-surface px-2 py-1.5">
                {HELPER_KEYS.map((k) => {
                    const pressed = k.key === 'ctrl' ? ctrlOn : undefined
                    return <button
                        key={k.key}
                        type="button"
                        title={k.title}
                        aria-label={k.title}
                        aria-pressed={pressed}
                        onPointerDown={(e) => e.preventDefault()}
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={() => pressKey(k.key)}
                        className={`h-10 min-w-0 flex-1 rounded-md border font-mono text-[12px] select-none transition-colors ${pressed ? 'border-info bg-info text-white' : 'border-outline-variant bg-surface-container text-on-surface active:bg-surface-container-high'}`}
                    >{k.label}</button>
                })}
            </div>
        )}
        </div>
    )
}