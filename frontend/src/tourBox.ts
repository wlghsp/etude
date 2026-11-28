// 둘러보기 설명 상자의 위치와 폭. 좁은 화면에서도 상자 전체(건너뛰기 버튼 포함)가 화면 안에 들어오게 한다.
const PAD = 6
const EDGE = 8
const MAX_WIDTH = 320
const BOX_HEIGHT = 160 // 설명 상자의 대략 높이 (위에 놓을 때 쓴다)

interface Rect { top: number; bottom: number; left: number }

export function tourBox(rect: Rect, viewportWidth: number, viewportHeight: number) {
    const width = Math.min(MAX_WIDTH, viewportWidth - EDGE * 2)
    // 대상 아래에 두고, 아래 공간이 모자라면 위에 둔다. 어느 쪽이든 화면 위·아래 끝을 넘지 않는다
    const below = rect.bottom + PAD + 10 + BOX_HEIGHT + EDGE <= viewportHeight
    const rawTop = below ? rect.bottom + PAD + 10 : rect.top - PAD - 10 - BOX_HEIGHT
    const top = Math.max(EDGE, Math.min(rawTop, viewportHeight - BOX_HEIGHT - EDGE))
    const left = Math.max(EDGE, Math.min(rect.left, viewportWidth - width - EDGE))
    return { top, left, width }
}
