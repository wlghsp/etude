import { setKind, firstXpLabel, setSizeLabel } from '../setKind'
import { stageOf } from '../characters'
import { useEffect, useState } from "react";
import type { QuestSet } from "../types";
import { fetchQuestSets } from "../api/quest";
import { pickNext, unitComplete } from '../nextSet'
import { reachedFlags } from '../smallGoals'
import { shortTitle } from '../setTitle'
import { learnLineAtPick } from '../useCase'
import { fetchGamification, fetchGoals, fetchProgress, fetchReport, fetchTeamGoal, type Gamification, type Goals, type LevelInfo, type Report, type TeamGoal } from "../api/user";
import { fetchDrill } from "../api/drill";
import { drillCardLabel } from "../drill";
import { MvpCelebration } from "../components/MvpCelebration";
import { LevelUpCelebration } from "../components/LevelUpCelebration";
import { levelUpDecision, readLevelSeen, rememberLevel } from "../levelUp";
import { MVP_SEEN_KEY, shouldCelebrateMvp, weekKey } from "../mvpCelebration";
import { SideNav } from "../components/SideNav";
import { TopNav } from "../components/TopNav";
import { defaultOpenGroupIndex, groupByUnit } from "../units";
import { groupCategories } from "../categoryGroups";
import { SetPath } from "./SetPath";
import { Logo } from "../components/Logo";
import { ProgressRing } from "../components/ProgressRing";
import { homeGreeting } from "../greeting";
import { partialProgress, type InProgress } from "../partialProgress";
import { greetingDayKey, homeGreetingToast, localDay, markDay, readDay } from "../dailyGreeting";
import { DailyToast } from "../components/DailyToast";

interface Props {
    onSelect: (setId: number, sandboxType: string) => void
    onProgress: () => void
    onLeaderboard: () => void
    onHall: () => void
    onReview: () => void
    onDrill: () => void
    onToefl: () => void
    onFeed: () => void
    onAdmin?: () => void
    onLogout: () => void
    onChangePassword: () => void
    userId: number
    userName: string
    userEmail: string
    userRole?: string
}

// 분야마다 포인트 색을 달리해 화면이 한 가지 색(검정·회색)으로만 보이지 않게 한다
const CATEGORY_META: Record<string, { icon: string; text: string; border: string; ring: string; grad: string; bar: string; nodeRing: string }> = {
    '리눅스': { icon: '🐧', text: 'text-warning', border: 'border-warning/60', ring: 'text-warning', grad: 'from-warning/15', bar: 'from-warning/70', nodeRing: 'ring-warning/60' },
    '도커':   { icon: '🐳', text: 'text-sky', border: 'border-sky/60', ring: 'text-sky', grad: 'from-sky/15', bar: 'from-sky/70', nodeRing: 'ring-sky/60' },
    'k8s':    { icon: '☸️', text: 'text-accent', border: 'border-accent/60', ring: 'text-accent', grad: 'from-accent/15', bar: 'from-accent/70', nodeRing: 'ring-accent/60' },
    'Git':    { icon: '🌿', text: 'text-lime', border: 'border-lime/60', ring: 'text-lime', grad: 'from-lime/15', bar: 'from-lime/70', nodeRing: 'ring-lime/60' },
    '미들웨어': { icon: '🧩', text: 'text-teal', border: 'border-teal/60', ring: 'text-teal', grad: 'from-teal/15', bar: 'from-teal/70', nodeRing: 'ring-teal/60' },
    '데이터베이스': { icon: '🗄️', text: 'text-rose', border: 'border-rose/60', ring: 'text-rose', grad: 'from-rose/15', bar: 'from-rose/70', nodeRing: 'ring-rose/60' },
    '가상화':  { icon: '🖥️', text: 'text-coral', border: 'border-coral/60', ring: 'text-coral', grad: 'from-coral/15', bar: 'from-coral/70', nodeRing: 'ring-coral/60' },
    '스토리지': { icon: '💾', text: 'text-gold', border: 'border-gold/60', ring: 'text-gold', grad: 'from-gold/15', bar: 'from-gold/70', nodeRing: 'ring-gold/60' },
    '네트워크': { icon: '🌐', text: 'text-success', border: 'border-success/60', ring: 'text-success', grad: 'from-success/15', bar: 'from-success/70', nodeRing: 'ring-success/60' },
    'OpenStack': { icon: '☁️', text: 'text-info', border: 'border-info/60', ring: 'text-info', grad: 'from-info/15', bar: 'from-info/70', nodeRing: 'ring-info/60' },
    '시스템 설계': { icon: '🏗️', text: 'text-indigo', border: 'border-indigo/60', ring: 'text-indigo', grad: 'from-indigo/15', bar: 'from-indigo/70', nodeRing: 'ring-indigo/60' },
    // 비공개로 시작한 분야 (공개 전 준비 2026-12-21). 색은 기존 팔레트를 다시 쓴다
    '알고리즘': { icon: '🧮', text: 'text-teal', border: 'border-teal/60', ring: 'text-teal', grad: 'from-teal/15', bar: 'from-teal/70', nodeRing: 'ring-teal/60' },
    '로드밸런서': { icon: '⚖️', text: 'text-sky', border: 'border-sky/60', ring: 'text-sky', grad: 'from-sky/15', bar: 'from-sky/70', nodeRing: 'ring-sky/60' },
    '관측': { icon: '🔭', text: 'text-lime', border: 'border-lime/60', ring: 'text-lime', grad: 'from-lime/15', bar: 'from-lime/70', nodeRing: 'ring-lime/60' },
    '메시지 큐': { icon: '📨', text: 'text-gold', border: 'border-gold/60', ring: 'text-gold', grad: 'from-gold/15', bar: 'from-gold/70', nodeRing: 'ring-gold/60' },
    'Elasticsearch': { icon: '🔎', text: 'text-warning', border: 'border-warning/60', ring: 'text-warning', grad: 'from-warning/15', bar: 'from-warning/70', nodeRing: 'ring-warning/60' },
    '배포 파이프라인': { icon: '🚀', text: 'text-coral', border: 'border-coral/60', ring: 'text-coral', grad: 'from-coral/15', bar: 'from-coral/70', nodeRing: 'ring-coral/60' },
    'SQL 튜닝': { icon: '⚡', text: 'text-rose', border: 'border-rose/60', ring: 'text-rose', grad: 'from-rose/15', bar: 'from-rose/70', nodeRing: 'ring-rose/60' },
    'AI': { icon: '🤖', text: 'text-indigo', border: 'border-indigo/60', ring: 'text-indigo', grad: 'from-indigo/15', bar: 'from-indigo/70', nodeRing: 'ring-indigo/60' },
    '서비스 간 통신': { icon: '📡', text: 'text-success', border: 'border-success/60', ring: 'text-success', grad: 'from-success/15', bar: 'from-success/70', nodeRing: 'ring-success/60' },
    'NoSQL·시계열': { icon: '📈', text: 'text-accent', border: 'border-accent/60', ring: 'text-accent', grad: 'from-accent/15', bar: 'from-accent/70', nodeRing: 'ring-accent/60' },
    '코딩 인터뷰': { icon: '🎤', text: 'text-coral', border: 'border-coral/60', ring: 'text-coral', grad: 'from-coral/15', bar: 'from-coral/70', nodeRing: 'ring-coral/60' },
}
const DEFAULT_META = { icon: '📁', text: 'text-info', border: 'border-info/60', ring: 'text-info', grad: 'from-info/15', bar: 'from-info/70', nodeRing: 'ring-info/60' }

interface Stats {
    completed: number // 완료한 세트 수
    total: number
    streak: number // 연속 학습일 (오늘 또는 어제까지 이어진 날 수)
    lastCategory: string | null // 가장 최근에 세트를 끝낸 분야
    lastSetId: number | null // 가장 최근에 끝낸 세트 (추천은 그 다음부터 이어진다)
    lastAt: Date | null // 가장 최근에 세트를 끝낸 시각 (인사 문구용)
    level: LevelInfo // 경험치와 레벨
}

// 한 단원에서 끝낸 세트가 이 수 이상이면 접는다
const COLLAPSE_DONE_FROM = 3

export function SetSelect({ onSelect, onProgress, onLeaderboard, onHall, onReview, onDrill, onToefl, onFeed, onAdmin, onLogout, onChangePassword, userId, userName, userEmail, userRole }: Props) {
    const [sets, setSets] = useState<QuestSet[]>([])
    // 세트별 완료 횟수. 세트 완료만 기록으로 보여 주고, 문제별 진행은 보여 주지 않는다.
    const [completedCount, setCompletedCount] = useState<Record<number, number>>({})
    // 사용자가 직접 펼치거나 접은 분야만 기억하고, 그 밖에는 "이어서 학습할 분야"를 펼쳐 둔다
    const [chosen, setChosen] = useState<string | null>(() => { try { return localStorage.getItem('etude.category') } catch { return null } })
    const [openGroup, setOpenGroup] = useState<string | null | undefined>(undefined) // 휴대폰에서 펼친 분야 묶음. undefined 면 고른 분야의 묶음, null 이면 모두 접음
    const [stats, setStats] = useState<Stats | null>(null)
    const [goals, setGoals] = useState<Goals | null>(null)
    const [drillDue, setDrillDue] = useState<number | null>(null) // 계산 훈련에서 오늘 다시 볼 유형 수
    const [team, setTeam] = useState<TeamGoal | null>(null)
    const [expandedUnits, setExpandedUnits] = useState<Set<string>>(new Set()) // 완료 세트를 펼쳐 둔 단원
    const [toggledUnits, setToggledUnits] = useState<Set<string>>(new Set()) // 기본 펼침/접힘을 뒤집은 단원
    const [perfectIds, setPerfectIds] = useState<Set<number>>(new Set()) // 힌트·풀이 없이 끝낸 적이 있는 세트
    const [inProgress, setInProgress] = useState<Record<number, InProgress>>({}) // 끝내지 않은 세션에서 푼 문제 수
    const [greeting, setGreeting] = useState<string | null>(null) // 하루 한 번 홈 인사 (docs/specs/spec_daily_streak.md)
    const [mvp, setMvp] = useState<Report['mvp']>(null) // 내가 이번 주 MVP 면 축하 창을 한 번 띄운다
    const [levelUp, setLevelUp] = useState<LevelInfo | null>(null) // 이 브라우저에서 아직 축하하지 않은 레벨 업 (docs/specs/spec_level_up_rewards.md)
    const [reportDone, setReportDone] = useState(false) // MVP 여부를 알기 전에는 레벨 업 창을 열지 않는다 (열렸다가 MVP 창으로 바뀌며 깜빡이지 않게)

    useEffect(() => {
        fetchReport().then((r) => {
            let seen: string | null = null
            try { seen = localStorage.getItem(MVP_SEEN_KEY) } catch { /* 기억하지 못하면 이번에 보여 준다 */ }
            if (shouldCelebrateMvp(r.mvp, userId, seen, new Date())) setMvp(r.mvp)
        }).catch(() => { /* 축하를 못 띄워도 홈은 그대로 쓴다 */ }).finally(() => setReportDone(true))
    }, [userId])
    const closeMvp = () => {
        setMvp(null)
        try { localStorage.setItem(MVP_SEEN_KEY, weekKey(new Date())) } catch { /* 다음 방문에 한 번 더 보일 수 있다 */ }
    }

    useEffect(() => {
        let left = false // 응답 전에 홈을 떠났으면 인사를 보이지도, 보인 것으로 적지도 않는다
        fetchQuestSets().then(setSets)
        fetchGoals().then(setGoals).catch(() => { /* 목표가 없어도 세트는 고를 수 있다 */ })
        fetchDrill().then((d) => setDrillDue(d.due)).catch(() => { /* 수를 몰라도 계산 훈련은 열 수 있다 */ })
        fetchTeamGoal().then(setTeam).catch(() => { /* 팀 목표가 없어도 세트는 고를 수 있다 */ })
        const noLevel: Gamification = { xp: 0, level: { level: 1, title: '새싹', nextTitle: null, xp: 0, into: 0, need: 100, pct: 0 }, streak: 0, studiedYesterday: false, badges: [] }
        const gamiReq = fetchGamification()
        // 하루 한 번 홈 인사는 연속 일수·XP 만 있으면 된다. 진행 현황 조회와 따로 판단한다
        gamiReq.then((gami) => {
            if (left) return
            // 레벨 업 축하: 기억한 레벨보다 올랐으면 한 번 띄운다. 저장소를 못 쓰면 매번 뜨지 않게 생략한다
            const seen = readLevelSeen(userId)
            if (seen !== undefined) {
                const d = levelUpDecision(gami.level.level, seen)
                if (d.celebrate) setLevelUp(gami.level)
                else if (d.remember !== null) rememberLevel(userId, d.remember)
            }
            const today = localDay(new Date())
            const lastShown = readDay(greetingDayKey(userId))
            const hello = homeGreetingToast({ today, lastShown, everShown: lastShown !== null, completed: gami.xp, streak: gami.streak, studiedYesterday: gami.studiedYesterday })
            if (hello) { markDay(greetingDayKey(userId), today); setGreeting(hello) }
        }).catch(() => { /* 연속 일수를 못 받으면 인사를 생략한다 */ })
        Promise.all([fetchProgress(), gamiReq.catch(() => noLevel)]).then(([rows, gami]) => {
            const map: Record<number, number> = {}
            rows.forEach(r => { map[r.questSetId] = r.completions.length })
            setCompletedCount(map)
            setInProgress(Object.fromEntries(rows.filter((r) => r.inProgress).map((r) => [r.questSetId, r.inProgress!])))
            setPerfectIds(new Set(rows.filter((r) => r.completions.some((c) => c.questCount > 0 && c.hintFreeCount === c.questCount && c.solutionFreeCount === c.questCount)).map((r) => r.questSetId)))

            // 이번 주 완료·마지막 분야는 완료 기록에서 계산하고, 연속 학습일·레벨은 서버 값을 쓴다 (연속 학습일은 문제를 맞힌 날도 센다)
            const all = rows.flatMap((r) => r.completions.map((c) => ({ at: new Date(c.completedAt), category: r.category, setId: r.questSetId })))
            const latest = all.reduce<{ at: Date; category: string; setId: number } | null>((best, c) => (!best || c.at > best.at ? c : best), null)
            setStats({
                completed: rows.filter((r) => r.completions.length > 0).length,
                total: rows.length,
                streak: gami.streak,
                lastCategory: latest?.category ?? null,
                lastSetId: latest?.setId ?? null,
                lastAt: latest?.at ?? null,
                level: gami.level,
            })
        }).catch(() => { /* 완료 표시가 없어도 세트는 고를 수 있다 */ })
        return () => { left = true }
    }, [userId])

    const grouped = sets.reduce<Record<string, QuestSet[]>>((acc, s) => {
        if (!acc[s.category]) acc[s.category] = []
        acc[s.category].push(s)
        return acc
    }, {})

    // 이어서 학습할 세트: 가장 최근에 끝낸 분야(없으면 첫 분야)에서 아직 안 끝낸 첫 세트, 그 분야가 모두 끝났으면 다른 분야에서
    const categoryOrder = Object.keys(grouped)
    const startCategory = stats?.lastCategory && grouped[stats.lastCategory] ? stats.lastCategory : categoryOrder[0]
    // 추천은 "방금 끝낸 세트 다음"으로 이어진다. 앞쪽에 건너뛴 세트가 있어도 거기로 되돌리지 않는다 (세트는 잠기지 않는다). 뒤에 안 한 세트가 없으면 처음부터 찾는다.
    // 심화 세트는 일반 세트를 다 끝낸 뒤에 추천한다 (docs/specs/spec_advanced_sets.md)
    const isDoneId = (id: number) => (completedCount[id] ?? 0) > 0
    const nextIn = (category: string) => pickNext(grouped[category] ?? [], isDoneId, stats?.lastSetId ?? null)
    const recommendedCategory = startCategory && nextIn(startCategory) ? startCategory : categoryOrder.find((c) => nextIn(c))
    const nextSet = recommendedCategory ? nextIn(recommendedCategory) : undefined
    // 분야 카드로 고른 분야 (고른 적이 없으면 이어서 학습할 분야). 마지막으로 고른 분야는 기억해 둔다.
    const selectedCategory = chosen && grouped[chosen] ? chosen : (recommendedCategory ?? categoryOrder[0])
    // 위의 큰 카드는 지금 고른 분야의 다음 세트를 보여 준다. 고른 분야를 다 끝냈을 때만 다른 분야의 다음 세트로 안내한다.
    const heroSet = selectedCategory ? nextIn(selectedCategory) : undefined
    const otherNext = nextSet && nextSet.category !== selectedCategory ? nextSet : undefined
    const categoryStarted = (grouped[selectedCategory] ?? []).some((s) => (completedCount[s.id] ?? 0) > 0)

    // 탭을 눌러 구경하는 것은 기억하지 않는다. 세트에 들어갈 때만 그 분야를 "마지막에 풀던 분야"로 기억한다 (docs/specs/spec_quest_layout_and_home.md).
    function chooseCategory(category: string) { setChosen(category); setOpenGroup(undefined) }
    function enterSet(setId: number, sandboxType: string) {
        const category = sets.find((s) => s.id === setId)?.category
        if (category) { try { localStorage.setItem('etude.category', category) } catch { /* 기억하지 못해도 화면은 그대로다 */ } }
        onSelect(setId, sandboxType)
    }

    return (
        <div className="dark min-h-screen bg-surface flex flex-col">
            <TopNav onHome={() => {}} />

            <div className="flex flex-1 pt-14">
                <SideNav activePage="home" userName={userName} userEmail={userEmail} userRole={userRole} onHome={() => {}} onProgress={onProgress} onLeaderboard={onLeaderboard} onHall={onHall} onReview={onReview} onDrill={onDrill} onFeed={onFeed} onAdmin={onAdmin} onLogout={onLogout} onChangePassword={onChangePassword} />

                <main className="fx-page flex-1 min-w-0 md:ml-60 p-4 sm:p-8 bg-surface bg-[radial-gradient(ellipse_at_top_right,rgba(167,139,250,0.14),transparent_55%),radial-gradient(ellipse_at_bottom_left,rgba(56,189,248,0.08),transparent_50%)]">
                    <div className="max-w-[1000px] mx-auto space-y-8">
                        {(stats || team) && (
                            <section aria-label="내 상태" className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-outline-variant bg-gradient-to-r from-accent/15 via-info/10 to-transparent px-4 py-3">
                                {stats && (
                                    <button onClick={onProgress} title="내 진행현황 보기" className="flex flex-wrap items-center gap-x-3 gap-y-1 text-left min-w-0">
                                        <span className="font-sans text-body-md font-semibold text-on-surface truncate">안녕하세요, {userName}님 👋</span>
                                        <span className="rounded-full border border-gold/40 bg-gold/10 px-2.5 py-0.5 font-sans text-label-caps text-gold">{stageOf(stats.level.level).body} Lv.{stats.level.level} {stats.level.title}</span>
                                        {stats.streak > 0 && <span title="하루쯤 쉬어도 이어져요 (7일에 한 번)" className="font-sans text-label-caps text-gold">🔥 {stats.streak}일 연속</span>}
                                        {goals && <span className="font-sans text-label-caps text-on-surface-variant tabular-nums">🎁 오늘 목표 {goals.today.goals.filter((g) => g.done).length}/{goals.today.goals.length} · {goals.month.label} 도전 {goals.month.tier ? `${goals.month.tier}단계 ` : ''}{goals.month.current}/{goals.month.target}</span>}
                                    </button>
                                )}
                                {/* 팀 공동 목표: 경쟁이 아니라 함께 채우는 목표 (docs/specs/spec_motivation_round1.md) */}
                                {team && (
                                    <span className="font-sans text-label-caps text-on-surface-variant tabular-nums" title={`이번 주 ${team.contributors}명이 함께했어요`}>
                                        {team.current >= team.target
                                            ? `🎉 팀 목표 달성! 이번 주 ${team.current}세트 · 내가 ${team.mine}개`
                                            : `🤝 팀 이번 주 ${team.current}/${team.target} 세트 · 내가 ${team.mine}개`}
                                    </span>
                                )}
                            </section>
                        )}
                        {/* 세트 목록이 오기 전에는 nextSet 이 비어 "모두 끝냈어요"가 잠깐 보이므로, 목록이 온 뒤에만 그린다 */}
                        {stats && sets.length > 0 && (heroSet ? (
                            <section aria-label="다음 세트" className="relative overflow-hidden rounded-3xl border border-outline-variant bg-gradient-to-br from-info/15 via-primary/10 to-transparent px-5 py-5 md:px-8 md:py-6">
                                {/* 강조색은 시작 버튼 하나로 모으고, 보상(첫 완료 XP)만 금색으로 남긴다. 버튼은 흰 글자 대비 4.5:1 이상인 진한 파랑→보라 */}
                                <div className="flex flex-col md:flex-row md:items-center gap-4 md:gap-6">
                                    <Logo size={48} className="shrink-0" />
                                    <div className="min-w-0 flex-1">
                                        <p className="font-sans text-label-caps text-on-surface-variant">{homeGreeting({ lastAt: stats.lastAt, streak: stats.streak, completed: stats.completed, lastSetTitle: (() => { const t = sets.find((s) => s.id === stats.lastSetId)?.title; return t ? shortTitle(t) : null })(), now: new Date() })}{stats.completed === 0 && ' · 막히면 힌트를 열어도 괜찮아요'}</p>
                                        <h2 className="mt-1 font-sans text-headline-lg text-on-surface">{heroSet.title}</h2>
                                        <p className="mt-1 font-sans text-label-caps text-on-surface-variant">{setKind(heroSet).icon} {setKind(heroSet).label} · {setKind(heroSet).hint}{heroSet.is_advanced ? ' · ⛰️ 심화' : ''}{setSizeLabel(heroSet) && ` · ⏱ ${setSizeLabel(heroSet)}`}{partialProgress((completedCount[heroSet.id] ?? 0) > 0, inProgress[heroSet.id]) && <span className="text-on-surface"> · {partialProgress(false, inProgress[heroSet.id])!.label}</span>}{(completedCount[heroSet.id] ?? 0) === 0 && firstXpLabel(heroSet) && <span className="text-gold"> · 첫 완료 {firstXpLabel(heroSet)}</span>}</p>
                                        <p className="mt-1 line-clamp-2 font-sans text-body-md text-on-surface-variant">{learnLineAtPick(heroSet.use_case, heroSet.description)}</p>
                                    </div>
                                    <button
                                        onClick={() => enterSet(heroSet.id, heroSet.sandbox_type)}
                                        className="w-full md:w-auto shrink-0 rounded-2xl bg-gradient-to-r from-blue-600 to-violet-600 px-7 py-3.5 font-sans text-body-lg font-extrabold text-white shadow-[0_5px_0_0_rgba(0,0,0,0.3)] hover:brightness-110 active:translate-y-[3px] active:shadow-[0_2px_0_0_rgba(0,0,0,0.3)] transition-all"
                                    >{categoryStarted ? '이어서 하기' : '시작하기'} →</button>
                                </div>
                            </section>
                        ) : otherNext ? (
                            <section aria-label="다음 세트" className="rounded-3xl border border-success/40 bg-success/10 px-6 py-6 text-center">
                                <p className="font-sans text-headline-md text-on-surface">🎉 {selectedCategory} 분야를 모두 끝냈어요!</p>
                                <button onClick={() => chooseCategory(otherNext.category)} className="mt-3 font-sans text-label-caps text-info hover:underline">{otherNext.category}에서 이어서 하기 →</button>
                            </section>
                        ) : (
                            <section aria-label="다음 세트" className="rounded-3xl border border-success/40 bg-success/10 px-6 py-6 text-center">
                                <p className="font-sans text-headline-md text-on-surface">🎉 모든 세트를 끝냈어요!</p>
                                <p className="mt-1 font-sans text-body-md text-on-surface-variant">원하면 복습으로 더 단단하게 다져 볼 수 있어요.</p>
                                <button onClick={onReview} className="mt-3 font-sans text-label-caps text-info hover:underline">복습 보러 가기 →</button>
                            </section>
                        ))}
                        <div className="space-y-2 md:space-y-3">
                            {/* 계산 훈련은 세트가 아니라 따로 여는 화면이지만, 분야를 고르는 자리에서 함께 보이게 한다 (docs/specs/spec_drill.md) */}
                            {sets.length > 0 && (
                                <button onClick={onDrill} title="숫자가 매번 바뀌는 계산·복잡도·성능 수치 문제" className="flex items-center gap-2 rounded-lg border-2 border-primary/50 bg-gradient-to-br from-primary/15 to-transparent px-3 py-1.5 text-left transition-all hover:border-primary">
                                    <span aria-hidden="true" className="text-[20px] leading-none">🎯</span>
                                    <span className="font-sans text-body-md font-bold text-on-surface">계산 훈련</span>
                                    <span className={`font-sans text-code-sm tabular-nums ${drillDue ? 'font-bold text-primary' : 'text-on-surface-variant'}`}>{drillCardLabel(drillDue)}</span>
                                    <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-on-surface-variant">chevron_right</span>
                                </button>
                            )}
                            {/* 토플 연습은 관리자만 쓴다 (docs/specs/spec_toefl.md) */}
                            {userRole === 'admin' && (
                                <button onClick={onToefl} title="읽기·듣기·쓰기·말하기 (관리자만 보여요)" className="flex items-center gap-2 rounded-lg border-2 border-teal/50 bg-gradient-to-br from-teal/15 to-transparent px-3 py-1.5 text-left transition-all hover:border-teal">
                                    <span aria-hidden="true" className="text-[20px] leading-none">🎧</span>
                                    <span className="font-sans text-body-md font-bold text-on-surface">토플 연습</span>
                                    <span className="font-sans text-code-sm text-on-surface-variant">네 영역</span>
                                    <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-on-surface-variant">chevron_right</span>
                                </button>
                            )}
                            {/* 분야가 늘어도 찾기 쉽게 묶는다. PC 는 묶음마다 한 줄로 모두 펼치고, 휴대폰은 한 묶음만 펼친다 (docs/specs/spec_category_groups.md) */}
                            {groupCategories(categoryOrder).map((group) => {
                                const open = openGroup === undefined ? group.categories.includes(selectedCategory) : openGroup === group.name
                                return (
                                    <div key={group.name} className="md:flex md:items-start md:gap-4">
                                        <button
                                            onClick={() => setOpenGroup(open ? null : group.name)}
                                            aria-expanded={open}
                                            className="flex w-full items-center gap-2 rounded-lg border border-outline-variant bg-surface-container-low px-3 py-2.5 text-left md:hidden"
                                        >
                                            <span className="shrink-0 font-sans text-body-md font-bold text-on-surface">{group.name}</span>
                                            <span className="min-w-0 flex-1 truncate font-sans text-code-sm text-on-surface-variant">{!open && (group.categories.includes(selectedCategory) ? `지금 보는 분야: ${selectedCategory}` : group.categories.join(', '))}</span>
                                            <span aria-hidden="true" className="material-symbols-outlined text-[20px] text-on-surface-variant">{open ? 'expand_less' : 'expand_more'}</span>
                                        </button>
                                        <span aria-hidden="true" className="hidden w-28 shrink-0 pt-2.5 font-sans text-label-caps text-on-surface-variant md:block">{group.name}</span>
                                        <div role="tablist" aria-label={`${group.name} 분야`} className={`${open ? 'flex' : 'hidden'} flex-wrap gap-2 pt-2 md:flex md:min-w-0 md:flex-1 md:pt-0`}>
                                            {group.categories.map((category) => {
                                                const items = grouped[category]
                                                const meta = CATEGORY_META[category] ?? DEFAULT_META
                                                const catDone = items.filter((s) => (completedCount[s.id] ?? 0) > 0).length
                                                const catPct = items.length > 0 ? Math.round((catDone / items.length) * 100) : 0
                                                // 탭에는 세트 수(예: 4/135) 대신 단원 진행을 보여 준다. 분모가 크면 끝이 안 보여 의욕이 꺾인다
                                                const units = groupByUnit(items, (s) => ({ unitId: s.unit_id, unitTitle: s.unit_title, unitOrder: s.unit_order }))
                                                const unitsDone = units.filter((u) => unitComplete(u.items, isDoneId)).length
                                                const nextHere = nextIn(category)
                                                const selected = category === selectedCategory
                                                return (
                                                    <button
                                                        key={category}
                                                        role="tab"
                                                        aria-selected={selected}
                                                        title={nextHere ? `다음: #${nextHere.id} ${nextHere.title}` : '모두 끝냈어요! 🎉'}
                                                        onClick={() => chooseCategory(category)}
                                                        className={`relative flex items-center gap-2 overflow-hidden rounded-lg border-2 px-3 py-1.5 text-left transition-all ${selected ? `bg-gradient-to-br ${meta.grad} to-transparent ${meta.border} shadow-[0_0_24px_rgba(129,140,248,0.15)]` : 'bg-surface-container-low border-outline-variant hover:border-outline'}`}
                                                    >
                                                        <span className="text-[20px] leading-none">{meta.icon}</span>
                                                        <h2 className={`font-sans text-body-md font-bold ${selected ? meta.text : 'text-on-surface'}`}>{category}</h2>
                                                        <span className="font-sans text-code-sm text-on-surface-variant tabular-nums" title={`끝낸 단원 ${unitsDone}/${units.length} · 세트 ${catDone}/${items.length}`}>{unitsDone}/{units.length}</span>
                                                        <span aria-hidden className="absolute inset-x-0 bottom-0 h-[3px] bg-white/10"><span className={`block h-full bg-current ${selected ? meta.ring : 'text-outline'}`} style={{ width: `${catPct}%` }} /></span>
                                                    </button>
                                                )
                                            })}
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                        {Object.entries(grouped).filter(([category]) => category === selectedCategory).map(([category, items]) => {
                            const meta = CATEGORY_META[category] ?? DEFAULT_META
                            return (
                                <section key={category} role="tabpanel">

                                    {(
                                        <div className="space-y-8">
                                            {(() => {
                                              const groups = groupByUnit(items, (s) => ({ unitId: s.unit_id, unitTitle: s.unit_title, unitOrder: s.unit_order }))
                                              // 내가 보는 단원(추천 세트가 있는 단원)만 기본으로 펼치고, 나머지는 머리글만 보이게 접어 둔다
                                              const openIdx = defaultOpenGroupIndex(groups, heroSet?.id ?? null, (s) => (completedCount[s.id] ?? 0) > 0)
                                              return groups.map((g, gi) => {
                                                const done = g.items.filter((s) => (completedCount[s.id] ?? 0) > 0).length
                                                // 단원 진행·완료 표시는 심화가 아닌 세트만 센다 (docs/specs/spec_advanced_sets.md)
                                                const coreItems = g.items.some((s) => !s.is_advanced) ? g.items.filter((s) => !s.is_advanced) : g.items
                                                const coreDone = coreItems.filter((s) => isDoneId(s.id)).length
                                                const unitDone = unitComplete(g.items, isDoneId)
                                                // 끝낸 세트가 3개 이상이면 접어서 다음에 할 세트가 먼저 보이게 한다 (펼치면 전부 보인다)
                                                const unitKey = `${category}-${g.unitId ?? 'none'}`
                                                const flagsReached = reachedFlags(g.items, isDoneId) // 접으면 길에서 안 보이는 깃발을 수로 알린다
                                                const collapsible = done >= COLLAPSE_DONE_FROM
                                                const collapsed = collapsible && !expandedUnits.has(unitKey)
                                                const unitOpen = gi === openIdx !== toggledUnits.has(unitKey) // 단원 없는 묶음도 "기타 세트" 머리글로 접고 편다
                                                const shown = collapsed ? g.items.filter((s) => (completedCount[s.id] ?? 0) === 0) : g.items
                                                return (
                                                    <div key={g.unitId ?? 'none'}>
                                                        {(
                                                            <button
                                                                type="button"
                                                                onClick={() => setToggledUnits((prev) => { const next = new Set(prev); if (next.has(unitKey)) next.delete(unitKey); else next.add(unitKey); return next })}
                                                                aria-expanded={unitOpen}
                                                                className={`flex w-full items-center gap-3 ${unitOpen ? 'mb-4' : ''} rounded-2xl border border-outline-variant bg-surface-container-low px-4 py-3 text-left transition-colors hover:border-outline`}
                                                            >
                                                                <ProgressRing value={Math.round((coreDone / coreItems.length) * 100)} size={36} stroke={4} className={unitDone ? 'text-success' : 'text-primary'}>
                                                                    {unitDone
                                                                        ? <span className="material-symbols-outlined text-[18px] text-success" style={{ fontVariationSettings: "'FILL' 1" }}>check</span>
                                                                        : <span className="font-sans text-[10px] font-bold text-on-surface-variant tabular-nums">{coreDone}/{coreItems.length}</span>}
                                                                </ProgressRing>
                                                                <h3 className="font-sans text-body-lg font-semibold text-on-surface">{g.title ?? '기타 세트'}</h3>
                                                                {unitDone && <span className="px-2 py-0.5 rounded-full border border-success/50 bg-success/10 font-sans text-label-caps text-success">완료</span>}
                                                                <span className="material-symbols-outlined ml-auto text-[22px] text-on-surface-variant" aria-hidden="true">{unitOpen ? 'expand_less' : 'expand_more'}</span>
                                                            </button>
                                                        )}
                                                        {unitOpen && collapsible && (
                                                            <button
                                                                onClick={() => setExpandedUnits((prev) => { const next = new Set(prev); if (next.has(unitKey)) next.delete(unitKey); else next.add(unitKey); return next })}
                                                                className="mb-3 font-sans text-label-caps text-info hover:underline"
                                                            >{collapsed ? `✅ 끝낸 ${done}개${flagsReached > 0 ? ` · 🚩 깃발 ${flagsReached}개` : ''} 펼치기` : '끝낸 세트 접기'}</button>
                                                        )}
                                                        {unitOpen && <SetPath items={shown} unitItems={g.items} hiddenDone={g.items.length - shown.length} completedCount={completedCount} inProgress={inProgress} perfectIds={perfectIds} nextId={heroSet?.id ?? null} firstTime={(stats?.completed ?? 0) === 0} tone={meta} onSelect={enterSet} />}
                                                    </div>
                                                )
                                              })
                                            })()}
                                        </div>
                                    )}
                                </section>
                            )
                        })}
                    </div>
                </main>
            </div>
            <DailyToast message={greeting} onClose={() => setGreeting(null)} />
            {/* MVP 와 레벨 업 창은 겹치지 않게: MVP 를 닫은 뒤에 레벨 업 */}
            <LevelUpCelebration level={reportDone && mvp === null ? levelUp : null} onClose={() => { if (levelUp) rememberLevel(userId, levelUp.level); setLevelUp(null) }} />
            <MvpCelebration open={mvp !== null} userName={userName} weekXp={mvp?.weekXp ?? 0} weekCount={mvp?.weekCount ?? 0} streak={mvp?.streak ?? 0} onClose={closeMvp} onHall={onHall} />
        </div>
    )
}
