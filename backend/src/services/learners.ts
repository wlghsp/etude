/** 학습자끼리 보는 목록(랭킹·명예의 전당·소식·팀 목표)에 넣을 사람: 일반 회원이면서 손님이 아닌 사람 (docs/specs/spec_guest_account.md) */
export function rankedLearner(alias: string): string {
  return `(${alias}.role = 'member' AND ${alias}.is_guest = FALSE)`
}
