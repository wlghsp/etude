// 서버에 닿지 못했거나(배포 중·꺼짐) JSON 이 아닌 응답(nginx 502 페이지 등)이면 영문 파싱 오류 대신 안내를 보인다 (2026-12-01)
export const SERVER_DOWN_MESSAGE = '서버에 잠시 연결할 수 없어요. 1~2분 뒤 다시 시도해 주세요.'

/** 요청을 보내 JSON 을 읽는다. 실패 응답이면 서버가 준 error 문구로, 연결·형식 문제면 안내 문구로 던진다 */
export async function requestJson(send: () => Promise<Response>): Promise<any> { // eslint-disable-line @typescript-eslint/no-explicit-any
    const res = await send().catch(() => { throw new Error(SERVER_DOWN_MESSAGE) })
    const data = await res.json().catch(() => null)
    if (!data) throw new Error(SERVER_DOWN_MESSAGE)
    if (!res.ok) throw new Error(data.error ?? SERVER_DOWN_MESSAGE)
    return data
}
