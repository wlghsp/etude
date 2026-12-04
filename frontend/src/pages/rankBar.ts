// 팀원 랭킹 막대 길이 (0~100). 가장 큰 값을 100으로 둔다.
// 첫 줄을 기준으로 삼으면, 배포 전에 열어 둔 화면이 새 서버 순서를 받을 때처럼 첫 줄이 가장 크지 않은 경우 막대가 100을 넘어 오른쪽 글자를 덮었다 (2026-12-04).
export function barWidths(values: number[]): number[] {
    const top = Math.max(0, ...values)
    return values.map((v) => (top > 0 ? Math.min(100, (v / top) * 100) : 0))
}
