// 랭킹 화면 아래의 "내 상태" 안내 한 줄. 순위 전체가 아니라 보는 사람 자신의 이야기라 "나는"으로 시작하고,
// 순위 대상이 아닌 관리자에게는 보이지 않는다 (관리자는 늘 0 값이라 "아직 기록이 없어요"가 순위 전체 이야기처럼 읽혔다, 2026-12-02).

/** 이번 주 XP 칸 아래 안내. null 이면 보이지 않는다 (순위 안에 있으면 내 줄이 강조되어 따로 알릴 것이 없다). */
export function weeklyNote(me: { xp: number; rank: number | null }, isAdmin: boolean): string | null {
    if (isAdmin || me.rank !== null) return null
    return me.xp > 0 ? `나는 이번 주 ${me.xp} XP를 얻었어요. 조금만 더 하면 상위권이에요! 💪` : '나는 이번 주에 아직 XP가 없어요. 세트 하나로 시작해 볼까요?'
}

/** 이달의 도전의 지금 단계 (GET /goals 의 month). 마지막 단계의 목표가 선물 자격이다 */
export interface MonthStage { target: number; tier: number; tiers: number }

/** 월간 종합 칸 아래 안내 (이번 달일 때만 부른다). 완료 수는 그 달에 끝낸 서로 다른 세트 수다. 남은 수는 지금 단계까지만 말한다 (docs/specs/spec_small_goals.md). */
export function monthlyNote(me: { xp: number; completions: number; prizeRank: number | null; eligible: boolean }, stage: MonthStage | null, isAdmin: boolean): string | null {
    if (isAdmin) return null
    if (me.prizeRank) return `지금 ${me.prizeRank}등이에요! 이대로면 선물을 받아요 🎁`
    if (me.eligible) return `선물 자격을 채웠어요 ✅ 나는 이번 달 ${me.xp} XP예요. XP 를 조금 더 모으면 3등 안에 들 수 있어요!`
    if (me.completions > 0) {
        const left = stage ? stage.target - me.completions : 0
        const goal = left > 0 ? `${stage!.tier === stage!.tiers ? '선물 자격' : `이달의 도전 ${stage!.tier}단계`}까지 ${left}세트 남았어요. 지금` : '나는 이번 달'
        return `${goal} ${me.xp} XP예요 💪`
    }
    return '나는 이번 달에 아직 끝낸 세트가 없어요. 세트 하나로 시작해 볼까요?'
}
