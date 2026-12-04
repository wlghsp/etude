import { publicSet } from './visibility.js'
import { db } from '../db.js'
import { DAY_MS, streakFromDays, toDay, toUtc } from './streak.js'
import { TITLES, isPerfect, levelOf, titleOf, recColumns, toRec, xpForLevel, xpOf, type CompletionRec } from './xp.js'
import { KST_TODAY, kstDay } from './kst.js'

// 경험치(XP)·레벨·배지 규칙의 기준(서버). 진행현황 화면과 소식 축하가 모두 이 규칙을 쓴다. docs/specs/spec_progress_dashboard.md

export interface SetInfo { id: number; category: string; unitId: number | null; advanced?: boolean }

export interface Badge { id: string; icon: string; title: string; desc: string; unlocked: boolean }
export const BADGES: Array<Omit<Badge, 'unlocked'>> = [
    { id: 'first', icon: '🌱', title: '첫 걸음', desc: '첫 세트를 끝냈어요' },
    { id: 'five', icon: '⚡', title: '다섯 세트', desc: '세트 5개를 끝냈어요' },
    { id: 'ten', icon: '🚀', title: '열 세트', desc: '세트 10개를 끝냈어요' },
    { id: 'twenty', icon: '🌟', title: '스무 세트', desc: '세트 20개를 끝냈어요' },
    { id: 'fifty', icon: '🏅', title: '쉰 세트', desc: '세트 50개를 끝냈어요' },
    { id: 'hundred', icon: '👑', title: '백 세트', desc: '세트 100개를 끝냈어요' },
    { id: 'summit', icon: '⛰️', title: '첫 정상', desc: '심화 세트를 하나 끝냈어요' },
    { id: 'halfway', icon: '🧭', title: '반환점', desc: '한 분야의 세트 절반을 끝냈어요 (심화는 빼고 세요)' },
    { id: 'streak3', icon: '🔥', title: '3일 연속', desc: '3일 연속으로 학습했어요' },
    { id: 'streak7', icon: '☄️', title: '7일 연속', desc: '7일 연속으로 학습했어요' },
    { id: 'perfect', icon: '💯', title: '퍼펙트', desc: '힌트와 풀이 없이 세트를 끝냈어요' },
    { id: 'unit', icon: '🎖️', title: '단원 정복', desc: '한 단원을 끝냈어요 (⛰️ 심화 세트는 빼고 세요)' },
    { id: 'category', icon: '🏆', title: '분야 정복', desc: '한 분야의 모든 세트를 끝냈어요' },
    { id: 'review', icon: '🔁', title: '복습왕', desc: '같은 세트를 3번 끝냈어요' },
    { id: 'launch', icon: '🎉', title: '첫 주 개척자', desc: '공개 첫 주(11/30~12/6)에 세트를 3번 끝냈어요' },
]

// 기간 한정 배지: 공개 첫 주에 세트를 3번 끝낸 사람. 기간이 끝나면 새로 열리지 않는다 (이미 받은 사람은 계속 가진다)
// 공개일이 2026-11-30(월)로 정해져 그 주로 옮겼다(2026-11-27). 특정 날짜에 묶인 배지는 이번 한 번만 두고 새로 만들지 않는다
const LAUNCH_WEEK = { from: '2026-11-30', to: '2026-12-06', count: 3 }

export interface LevelInfo { level: number; title: string; nextTitle: string | null; xp: number; into: number; need: number; pct: number } // nextTitle: 다음 레벨의 칭호, 더 없으면 null (spec_level_up_rewards.md)

export function levelInfo(xp: number): LevelInfo {
    const level = levelOf(xp)
    const base = xpForLevel(level)
    const need = xpForLevel(level + 1) - base
    const into = xp - base
    return { level, title: titleOf(level), nextTitle: level < TITLES.length ? TITLES[level]! : null, xp, into, need, pct: Math.round((into / need) * 100) }
}

/** 한 사람의 완료 기록(recs, id 오름차순)을 `today` 기준으로 본 상태: XP, 연속 학습일, 얻은 배지, 끝낸 단원·분야, 이번 달 끝낸 서로 다른 세트 수.
 *  studyDays: 세트 완료 말고도 학습한 날(문제를 하나라도 맞힌 날). 연속 학습일에 함께 센다 (docs/specs/spec_daily_streak.md) */
export function snapshot(recs: CompletionRec[], sets: SetInfo[], today: string, studyDays: string[] = []) {
    const monthCount = new Set(recs.filter((r) => r.day.slice(0, 7) === today.slice(0, 7)).map((r) => r.questSetId)).size // 이번 달 서로 다른 세트 수
    const doneSets = new Set(recs.map((r) => r.questSetId))
    const allDays = new Set([...recs.map((r) => r.day), ...studyDays])
    const streak = streakFromDays(allDays, today)
    const studiedYesterday = allDays.has(toDay(toUtc(today) - DAY_MS)) // 어제를 쉬는 날로 넘겨 이어졌는지 화면이 가린다 (spec_daily_streak.md)
    const counts = new Map<number, number>()
    for (const r of recs) counts.set(r.questSetId, (counts.get(r.questSetId) ?? 0) + 1)
    const doneIn = (list: SetInfo[]) => list.length > 0 && list.every((s) => doneSets.has(s.id))
    const units = new Set<number>()
    const categories = new Set<string>()
    // 단원 정복은 심화가 아닌 세트만 본다. 심화만 있는 단원은 모두 끝내야 한다 (docs/specs/spec_advanced_sets.md)
    const coreOf = (list: SetInfo[]) => { const core = list.filter((s) => !s.advanced); return core.length > 0 ? core : list }
    for (const u of new Set(sets.map((s) => s.unitId))) if (u !== null && doneIn(coreOf(sets.filter((s) => s.unitId === u)))) units.add(u)
    for (const c of new Set(sets.map((s) => s.category))) if (doneIn(sets.filter((s) => s.category === c))) categories.add(c)

    const badges = new Set<string>()
    if (doneSets.size >= 1) badges.add('first')
    if (doneSets.size >= 5) badges.add('five')
    if (doneSets.size >= 10) badges.add('ten')
    if (doneSets.size >= 20) badges.add('twenty')
    // 긴 목표 배지 (docs/specs/spec_motivation_round1.md)
    if (doneSets.size >= 50) badges.add('fifty')
    if (doneSets.size >= 100) badges.add('hundred')
    if (sets.some((s) => s.advanced && doneSets.has(s.id))) badges.add('summit')
    for (const c of new Set(sets.map((s) => s.category))) {
        const core = sets.filter((s) => s.category === c && !s.advanced)
        if (core.length > 0 && core.filter((s) => doneSets.has(s.id)).length * 2 >= core.length) { badges.add('halfway'); break }
    }
    if (streak >= 3) badges.add('streak3')
    if (streak >= 7) badges.add('streak7')
    if (recs.some(isPerfect)) badges.add('perfect')
    if (units.size > 0) badges.add('unit')
    if (categories.size > 0) badges.add('category')
    if ([...counts.values()].some((c) => c >= 3)) badges.add('review')
    if (recs.filter((r) => r.day >= LAUNCH_WEEK.from && r.day <= LAUNCH_WEEK.to).length >= LAUNCH_WEEK.count) badges.add('launch')
    return { xp: xpOf(recs), streak, studiedYesterday, badges, units, categories, monthCount }
}

export interface Gamification { xp: number; level: LevelInfo; streak: number; studiedYesterday: boolean; badges: Badge[] }

export async function getGamification(userId: number): Promise<Gamification> {
    const [todayRows] = await db.query(`SELECT ${KST_TODAY} AS today`) as any[]
    const [rows] = await db.query(`
        SELECT ${recColumns('c')}
        FROM set_completion c WHERE c.user_id = ? ORDER BY c.id`, [userId]) as any[]
    const [setRows] = await db.query(`SELECT s.id, s.category, s.unit_id, s.is_advanced FROM quest_set s WHERE ${publicSet('s')}`) as any[]
    const [passDays] = await db.query(`SELECT DISTINCT ${kstDay('attempted_at')} AS day FROM quest_attempt WHERE user_id = ? AND passed = 1`, [userId]) as any[]
    const recs: CompletionRec[] = (rows as any[]).map(toRec)
    const sets: SetInfo[] = (setRows as any[]).map((s) => ({ id: s.id, category: s.category, unitId: s.unit_id ?? null, advanced: Boolean(s.is_advanced) }))
    const snap = snapshot(recs, sets, (todayRows as any[])[0].today, (passDays as any[]).map((r) => r.day))
    return { xp: snap.xp, level: levelInfo(snap.xp), streak: snap.streak, studiedYesterday: snap.studiedYesterday, badges: BADGES.map((b) => ({ ...b, unlocked: snap.badges.has(b.id) })) }
}
