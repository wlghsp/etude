import { REACTIONS, type Reaction } from '../api/reactions.ts'

/**
 * 소식 카드에 보일 반응 버튼과 "+" 버튼 여부.
 * 기본 반응은 늘 보이고, 더 보기 반응은 누군가 달았거나 펼쳤을 때만 보인다.
 * 내 소식에는 반응을 남길 수 없으니 받은 반응만 보이고 "+" 도 없다.
 */
export function reactionButtons(counts: Record<Reaction, number>, mine: boolean, expanded: boolean): { kinds: Reaction[]; plus: boolean } {
    if (mine) return { kinds: REACTIONS.filter((r) => counts[r.kind] > 0).map((r) => r.kind), plus: false }
    const kinds = REACTIONS.filter((r) => !r.extra || expanded || counts[r.kind] > 0).map((r) => r.kind)
    return { kinds, plus: kinds.length < REACTIONS.length }
}
