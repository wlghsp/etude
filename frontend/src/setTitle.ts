// 홈 길에 보이는 짧은 세트 이름: "주제: 다루는 내용 나열" 에서 주제만 남긴다.
// 둘로 나뉜 세트는 끝의 (1/2) 를 붙여 구분한다. 전체 제목은 노드를 눌렀을 때의 설명 칸에 그대로 보인다.
export function shortTitle(title: string): string {
    const cut = title.indexOf(': ')
    if (cut <= 0) return title
    const part = title.match(/\s\((\d+\/\d+)\)$/)
    return title.slice(0, cut) + (part ? ` (${part[1]})` : '')
}
