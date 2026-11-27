// 홈 경로에서 세트 안 진행 정도를 보여 줄지와 그 값 (docs/specs/spec_set_partial_progress.md).
// 끝낸 세트는 ✓·★ 표시가 우선이라 진행 정도를 보이지 않는다.
export interface InProgress { passed: number; total: number }

export function partialProgress(done: boolean, ip: InProgress | null | undefined): { ratio: number; label: string } | null {
    if (done || !ip || ip.total <= 0 || ip.passed <= 0) return null
    const ratio = Math.min(1, ip.passed / ip.total)
    return { ratio, label: `${Math.min(ip.passed, ip.total)}/${ip.total} 진행 중` }
}
