// 휴대폰 터미널 보조 키 줄이 보내는 문자열. 화면 키보드에 없는 Ctrl·Esc·Tab·방향키를 대신한다.

// Ctrl 을 켠 채 친 한 글자를 제어 문자로 바꾼다 (Ctrl+C → \x03). 바꿀 수 없으면 그대로 돌려준다.
export function withCtrl(data: string): string {
    if (data.length !== 1) return data
    const code = data.toUpperCase().charCodeAt(0)
    if (data === ' ') return '\x00'
    if (code >= 0x40 && code <= 0x5f) return String.fromCharCode(code - 0x40) // @ A~Z [ \ ] ^ _
    return data
}

export type Arrow = 'up' | 'down' | 'right' | 'left'
const ARROW_CODE: Record<Arrow, string> = { up: 'A', down: 'B', right: 'C', left: 'D' }

// 화면 앱(vim, less 등)이 켠 "응용 커서 모드"에서는 \x1bO 형식을 쓴다. xterm 이 실제 키를 처리할 때와 같다.
export function arrowKey(dir: Arrow, applicationCursor: boolean): string {
    return (applicationCursor ? '\x1bO' : '\x1b[') + ARROW_CODE[dir]
}
