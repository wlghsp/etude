// 채점 요청을 보낸 곳(세트·세션). 응답이 늦게 와도 지금 보고 있는 세트·세션과 같을 때만 완료로 반영한다.
// 같은 세트 안에서 다른 문제로 옮긴 경우는 요청한 문제 번호가 그대로 맞으므로 반영한다.
// 세트를 새로 여는 동안은 세션이 비어 있다(App 이 비운다). 그때 도착한 응답은 반영하지 않는다.
export interface GradeOrigin { setId: number | null; sessionId: string }

export function isSameGradeOrigin(origin: GradeOrigin, current: GradeOrigin): boolean {
    return origin.setId !== null && origin.sessionId !== '' && origin.setId === current.setId && origin.sessionId === current.sessionId
}
