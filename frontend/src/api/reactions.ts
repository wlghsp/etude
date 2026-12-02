// 소식 반응 종류 (docs/specs/spec_activity_feed.md "반응"). 백엔드 services/feed.ts 의 REACTIONS 와 같은 순서.
// base 를 import 하지 않아 node 테스트에서도 불러올 수 있다.
export type Reaction = 'like' | 'clap' | 'strong' | 'fire' | 'laugh' | 'mindblown' | 'party' | 'eyes'
// 앞의 4개는 항상 보이는 기본 반응, extra 는 "+" 를 눌러야 펼쳐지는 더 보기 반응
export const REACTIONS: Array<{ kind: Reaction; icon: string; label: string; extra?: true }> = [
  { kind: 'like', icon: '❤️', label: '좋아요' },
  { kind: 'clap', icon: '👏', label: '박수' },
  { kind: 'strong', icon: '💪', label: '힘내요' },
  { kind: 'fire', icon: '🔥', label: '대단해요' },
  { kind: 'laugh', icon: '😂', label: '웃겨요', extra: true },
  { kind: 'mindblown', icon: '🤯', label: '어려워요', extra: true },
  { kind: 'party', icon: '🎉', label: '축하해요', extra: true },
  { kind: 'eyes', icon: '👀', label: '나도 해볼게요', extra: true },
]
