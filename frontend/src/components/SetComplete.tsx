import { useEffect, useState } from 'react'
import type { Quest, QuestSet } from '../types'
import { formatDuration } from './useQuestTimer'
import { Celebration } from './Celebration'
import { fetchGoals, fetchProgress, type Goals } from '../api/user'
import { playFanfare } from '../sound'
import { fetchQuestSets, type CompletionXp } from '../api/quest'
import { pickNext, unitComplete } from '../nextSet'
import { learnLineAtDone } from '../useCase'
import { stageOf } from '../characters'
import { LevelUpCelebration } from './LevelUpCelebration'
import { readLevelSeen, rememberLevel } from '../levelUp'
import type { LevelInfo } from '../api/user'

/** 한 문제를 푼 기록 (이번에 세트에 들어와서 푼 동안의 값) */
export interface QuestRecord {
    seconds: number
    hintUsed: boolean
    solutionUsed: boolean
    attempts: number
}

interface Props {
    userId: number
    setId: number | null
    quests: Quest[]
    records: Record<number, QuestRecord>
    saveState: 'idle' | 'saving' | 'saved' | 'failed'
    xpGain: CompletionXp | null
    useCase?: string | null // 이걸 배우면 현장에서 어디에 쓰나 한 줄. 모든 문제를 끝냈을 때만 보인다 (docs/specs/spec_set_use_case.md)
    onRetrySave: () => void
    onHome: () => void
    onNext: (setId: number, sandboxType: string) => void // 다음 추천 세트를 바로 시작한다 (docs/specs/spec_advanced_sets.md)
    onReview: (index: number) => void
}

function StatCard({ icon, label, value, sub }: { icon: string; label: string; value: string; sub?: string }) {
    return (
        <div className="border border-outline-variant bg-surface-container p-4 flex-1 min-w-0">
            <div className="flex items-center gap-1.5 font-sans text-label-caps text-on-surface-variant mb-2">
                <span className="material-symbols-outlined text-[16px]">{icon}</span>{label}
            </div>
            <div className="font-sans text-headline-md text-on-surface tabular-nums">{value}</div>
            {sub && <div className="font-sans text-label-caps text-on-surface-variant mt-1">{sub}</div>}
        </div>
    )
}

export function SetComplete({ userId, setId, quests, records, saveState, xpGain, useCase, onRetrySave, onHome, onNext, onReview }: Props) {
    const total = quests.length
    // 이 세트를 처음 끝냈고 단원의 모든 세트가 완료되면 단원 완료를 축하한다
    const [unitDone, setUnitDone] = useState<{ title: string; category: string } | null>(null)
    // 이 세트를 끝낸 뒤의 오늘의 목표·이달의 도전 진행 (저장이 끝난 뒤 불러온다)
    const [goals, setGoals] = useState<Goals | null>(null)
    const done = quests.map((_, i) => records[i]).filter(Boolean)
    const allDone = done.length === total
    const totalSeconds = done.reduce((sum, r) => sum + r.seconds, 0)
    const noHint = done.filter((r) => !r.hintUsed).length
    const noSolution = done.filter((r) => !r.solutionUsed).length
    const maxSeconds = Math.max(1, ...done.map((r) => r.seconds))
    // 풀이를 봤거나 3번 이상 시도한 문제는 복습하면 좋다
    const perfect = allDone && done.every((r) => !r.hintUsed && !r.solutionUsed)
    const firstTry = allDone && done.every((r) => r.attempts === 1)

    useEffect(() => {
        if (allDone) playFanfare()
    }, [allDone])

    // 이번 완료로 레벨이 오르면 축하 창을 띄운다. 닫으면 이 레벨을 기억해 홈에서 다시 띄우지 않는다 (docs/specs/spec_level_up_rewards.md)
    const [closedLevel, setClosedLevel] = useState<LevelInfo | null>(null)
    const leveled = xpGain && xpGain.level.level > xpGain.prevLevel.level ? xpGain.level : null
    // 이미 축하한 레벨이면(복습하고 완료 화면에 다시 왔을 때 등) 다시 띄우지 않는다. 저장소를 못 쓰면 이 화면 안에서만 기억한다
    const seen = leveled ? readLevelSeen(userId) : null
    const levelUp = leveled && leveled !== closedLevel && (seen == null || leveled.level > seen) ? leveled : null
    const closeLevelUp = () => {
        if (levelUp) rememberLevel(userId, levelUp.level)
        setClosedLevel(levelUp)
    }

    useEffect(() => {
        if (!allDone || saveState !== 'saved' || setId === null) return
        let cancelled = false
        fetchProgress().then((rows) => {
            const me = rows.find((r) => r.questSetId === setId)
            if (cancelled || !me || me.unitId === null || me.completions.length !== 1) return
            const unitSets = rows.filter((r) => r.unitId === me.unitId)
            // 단원 완료는 심화가 아닌 세트만 본다 (docs/specs/spec_advanced_sets.md)
            const doneIds = new Set(rows.filter((r) => r.completions.length > 0).map((r) => r.questSetId))
            const unitList = unitSets.map((r) => ({ id: r.questSetId, is_advanced: r.isAdvanced }))
            // 이번 완료로 단원이 미완료에서 완료로 바뀐 때만 축하한다 (일반 세트를 다 끝낸 뒤 심화 세트를 끝낼 때는 다시 축하하지 않는다)
            if (!unitComplete(unitList, (id) => doneIds.has(id))) return
            if (unitComplete(unitList, (id) => id !== setId && doneIds.has(id))) return
            setUnitDone({ title: me.unitTitle ?? '', category: me.category })
            playFanfare()
        }).catch(() => { /* 단원 축하가 없어도 세트 완료는 그대로다 */ })
        return () => { cancelled = true }
    }, [allDone, saveState, setId])

    useEffect(() => {
        if (!allDone || saveState !== 'saved') return
        let cancelled = false
        fetchGoals().then((g) => { if (!cancelled) setGoals(g) }).catch(() => { /* 목표가 없어도 세트 완료는 그대로다 */ })
        return () => { cancelled = true }
    }, [allDone, saveState])

    // 다음 추천 세트: 홈과 같은 규칙(pickNext)으로 이 세트와 같은 분야에서 고른다. 저장이 끝나면 다시 고른다(방금 끝낸 세트를 완료로 센다)
    const [nextSet, setNextSet] = useState<QuestSet | null>(null)
    useEffect(() => {
        if (setId === null || !allDone || saveState !== 'saved') return // 모든 문제를 풀고 완료 기록 저장이 끝난 뒤에만 다음 세트를 고른다 (다 못 푼 세트는 홈에서 이탈 확인을 거친다)
        let cancelled = false
        Promise.all([fetchQuestSets() as Promise<QuestSet[]>, fetchProgress()]).then(([sets, rows]) => {
            const category = sets.find((s) => s.id === setId)?.category
            if (cancelled || !category) return
            const doneIds = new Set(rows.filter((r) => r.completions.length > 0).map((r) => r.questSetId))
            const list = sets.filter((s) => s.category === category)
            // 지금 세트는 후보에서 뺀다
            setNextSet(pickNext(list, (id) => id === setId || doneIds.has(id), setId) ?? null)
        }).catch(() => { /* 다음 세트를 못 골라도 홈으로는 갈 수 있다 */ })
        return () => { cancelled = true }
    }, [setId, saveState, allDone])

    const review = quests
        .map((q, i) => ({ q, i, r: records[i] }))
        .filter(({ r }) => r && (r.solutionUsed || r.attempts >= 3))

    return (
        <div className="dark h-full flex flex-col bg-surface border-r border-outline-variant overflow-y-auto">
            {allDone && <Celebration />}
            {unitDone && <Celebration count={140} seconds={8} />}
            <LevelUpCelebration level={levelUp} prevLevel={xpGain?.prevLevel.level} confetti={!allDone} onClose={closeLevelUp} />
            <div className="px-6 py-8 flex flex-col items-center text-center border-b border-outline-variant bg-gradient-to-b from-accent/10 via-transparent to-transparent">
                <div className={`relative w-24 h-24 rounded-full flex items-center justify-center mb-4 ${allDone ? 'fx-bounce bg-gradient-to-br from-gold/30 to-rose/20 ring-4 ring-gold/40' : 'bg-success/15'}`}>
                    {/* 큰 그림은 이모지로 (2026-12-01, 귀엽게). 다 맞히면 트로피, 아니면 박수 */}
                    <span aria-hidden="true" className={`text-[54px] leading-none ${allDone ? 'fx-pop' : ''}`}>{allDone ? '🏆' : '👏'}</span>
                    {allDone && <>
                        <span aria-hidden="true" className="fx-sparkle absolute -top-1 -right-2 text-[24px] leading-none">✨</span>
                        <span aria-hidden="true" className="fx-sparkle absolute -bottom-1 -left-3 text-[20px] leading-none" style={{ animationDelay: '0.5s' }}>🌟</span>
                    </>}
                </div>
                <h1 className={`font-sans text-[34px] leading-[42px] font-extrabold ${allDone ? 'fx-shine-text' : 'text-on-surface'}`}>{allDone ? '세트 완료!' : '수고하셨어요'}</h1>
                <p className="font-sans text-body-md text-on-surface-variant mt-2">
                    {allDone
                        ? `세트${setId !== null ? ` #${setId}` : ''}의 모든 퀘스트(${total}개)를 끝냈어요.`
                        : `${total}개 중 ${done.length}개를 완료했어요. 건너뛴 문제는 아래에서 다시 풀어 볼 수 있어요.`}
                </p>
                {learnLineAtDone(useCase, allDone) && (
                    <p className="mt-3 max-w-md rounded-lg border border-gold/30 bg-gold/5 px-4 py-2 font-sans text-body-md text-on-surface"><b className="text-gold">🛠️ 현장에서 이렇게 써요</b> {useCase}</p>
                )}
                {allDone && (perfect || firstTry) && (
                    <div className="mt-4 flex flex-wrap justify-center gap-2">
                        {perfect && <span className="fx-pop inline-flex items-center gap-1.5 rounded-full border border-gold/50 bg-gold/10 px-3 py-1 font-sans text-label-caps text-gold"><span className="material-symbols-outlined text-[16px]" style={{ fontVariationSettings: "'FILL' 1" }}>workspace_premium</span>퍼펙트 · 힌트·풀이 없이 모두</span>}
                        {firstTry && <span className="fx-pop inline-flex items-center gap-1.5 rounded-full border border-sky/50 bg-sky/10 px-3 py-1 font-sans text-label-caps text-sky" style={{ animationDelay: '0.15s' }}><span className="material-symbols-outlined text-[16px]" style={{ fontVariationSettings: "'FILL' 1" }}>bolt</span>전부 한 번에 성공</span>}
                    </div>
                )}
                {allDone && xpGain && xpGain.gain > 0 && (
                    <div className="fx-pop mt-5 w-full max-w-[420px] rounded-xl border border-gold/40 bg-gold/10 px-5 py-4 text-left" style={{ animationDelay: '0.2s' }}>
                        <div className="flex items-center justify-between">
                            <p className="font-sans text-label-caps text-gold">✨ 경험치</p>
                            <p className="font-sans text-headline-md text-gold tabular-nums">+{xpGain.gain} XP</p>
                        </div>
                        {xpGain.parts.length > 0 && (
                            <p className="mt-1 font-sans text-code-sm text-on-surface-variant tabular-nums" aria-label="얻은 경험치 내역">
                                {xpGain.parts.map((p, i) => <span key={p.key}>{i > 0 && ' · '}{p.label} <b className={p.key === 'base' ? 'text-on-surface' : 'text-gold'}>{i > 0 ? '+' : ''}{p.xp}</b></span>)}
                            </p>
                        )}
                        {xpGain.level.level > xpGain.prevLevel.level && (
                            <div className="fx-pop mt-2 flex items-center gap-3 rounded-lg bg-gold/10 px-3 py-2">
                                <span className="fx-bounce text-[44px] leading-none" role="img" aria-label={stageOf(xpGain.level.level).name}>{stageOf(xpGain.level.level).body}</span>
                                <div>
                                    <p className="font-sans text-body-md font-bold text-on-surface">🎉 레벨 업! Lv.{xpGain.level.level} {xpGain.level.title}</p>
                                    <p className="font-sans text-code-sm text-on-surface-variant">{stageOf(xpGain.prevLevel.level).name} → <b className="text-gold">{stageOf(xpGain.level.level).name}</b>{stageOf(xpGain.level.level).name === stageOf(xpGain.prevLevel.level).name ? '' : '(으)로 성장했어요!'}</p>
                                </div>
                            </div>
                        )}
                        <div className="mt-2 flex items-center justify-between font-sans text-code-sm text-on-surface-variant">
                            <span>Lv.{xpGain.level.level} {xpGain.level.title}</span>
                            <span className="tabular-nums">{xpGain.level.into} / {xpGain.level.need} XP</span>
                        </div>
                        <div className="mt-1 h-2.5 rounded-full bg-surface-container-highest overflow-hidden" role="progressbar" aria-valuenow={xpGain.level.pct} aria-valuemin={0} aria-valuemax={100}>
                            <div className="h-full rounded-full bg-gradient-to-r from-gold via-rose to-accent transition-all duration-700" style={{ width: `${xpGain.level.pct}%` }} />
                        </div>
                        <p className="mt-2 font-sans text-label-caps text-on-surface-variant">
                            {xpGain.level.need - xpGain.level.into > 0 ? `다음 레벨까지 ${xpGain.level.need - xpGain.level.into} XP` : ''}
                        </p>
                    </div>
                )}
                {unitDone && (
                    <div className="fx-pop mt-5 w-full max-w-[420px] rounded-md border-2 border-accent bg-accent/10 px-5 py-4" style={{ animationDelay: '0.3s' }}>
                        <p className="font-sans text-label-caps text-accent flex items-center justify-center gap-1.5"><span className="material-symbols-outlined text-[18px]" style={{ fontVariationSettings: "'FILL' 1" }}>military_tech</span>단원 완료!</p>
                        <p className="font-sans text-headline-md text-on-surface mt-1">{unitDone.category} · {unitDone.title}</p>
                        <p className="font-sans text-body-md text-on-surface-variant mt-1">이 단원을 끝냈어요. 홈에서 다음 단원을 만나 보세요.</p>
                    </div>
                )}
                {goals && (
                    <div className="fx-pop mt-5 w-full max-w-[420px] rounded-xl border border-gold/40 bg-gold/10 px-5 py-4 text-left" style={{ animationDelay: '0.5s' }}>
                        <p className="font-sans text-label-caps text-gold">🎁 오늘의 목표</p>
                        <ul className="mt-2 space-y-1">
                            {goals.today.goals.map((g) => (
                                <li key={g.key} className="flex items-center gap-2 font-sans text-body-md text-on-surface">
                                    <span className={g.done ? 'text-success' : 'text-on-surface-variant'}>{g.done ? '✅' : '⬜'}</span>
                                    <span className="flex-1">{g.title}</span>
                                    <span className="tabular-nums text-on-surface-variant">{g.current}/{g.target}</span>
                                </li>
                            ))}
                        </ul>
                        <p className="mt-3 font-sans text-body-md text-on-surface">{goals.month.done ? `🎉 ${goals.month.label}의 도전을 ${goals.month.tier ? '모두 ' : ''}완료했어요!` : `${goals.month.label}의 도전 ${goals.month.tier ? `${goals.month.tier}단계 ` : ''}${goals.month.current}/${goals.month.target} — 잘하고 있어요!`}</p>
                    </div>
                )}
                {allDone && saveState !== 'idle' && (
                    <p className={`font-sans text-label-caps mt-3 flex items-center gap-1.5 ${saveState === 'failed' ? 'text-error' : 'text-success'}`}>
                        <span className="material-symbols-outlined text-[16px]">{saveState === 'failed' ? 'error' : saveState === 'saving' ? 'sync' : 'check'}</span>
                        {saveState === 'saving' && '완료 기록을 저장하는 중...'}
                        {saveState === 'saved' && '세트 완료 기록이 저장됐어요. 내 진행현황에서 볼 수 있어요.'}
                        {saveState === 'failed' && <>완료 기록을 저장하지 못했어요. <button onClick={onRetrySave} className="underline underline-offset-2">다시 저장</button></>}
                    </p>
                )}
            </div>

            <div className="p-6 space-y-6">
                <div className="flex gap-3">
                    <StatCard icon="timer" label="총 걸린 시간" value={formatDuration(totalSeconds)} sub={done.length > 0 ? `문제당 평균 ${formatDuration(Math.round(totalSeconds / done.length))}` : undefined} />
                    <StatCard icon="lightbulb" label="힌트 없이" value={`${noHint} / ${done.length}`} />
                    <StatCard icon="task_alt" label="풀이 안 보고" value={`${noSolution} / ${done.length}`} />
                </div>

                <section>
                    <h2 className="font-sans text-label-caps text-on-surface-variant mb-3">문제별 기록</h2>
                    <ul className="border border-outline-variant divide-y divide-outline-variant">
                        {quests.map((q, i) => {
                            const r = records[i]
                            return (
                                <li key={q.id} className="px-4 py-3">
                                    <div className="flex items-center justify-between gap-3">
                                        <button onClick={() => onReview(i)} className="font-sans text-body-md text-on-surface hover:text-primary text-left truncate transition-colors">
                                            <span className="text-on-surface-variant tabular-nums mr-2">{i + 1}.</span>{q.title}
                                        </button>
                                        <span className="font-mono text-code-sm text-on-surface-variant tabular-nums shrink-0">
                                            {r ? formatDuration(r.seconds) : '미완료'}
                                        </span>
                                    </div>
                                    {r && (
                                        <div className="mt-2 flex items-center gap-2">
                                            <div className="flex-1 h-1.5 bg-surface-container-highest">
                                                <div className="h-full bg-primary" style={{ width: `${Math.max(4, Math.round((r.seconds / maxSeconds) * 100))}%` }} />
                                            </div>
                                            {r.hintUsed && <span className="font-sans text-label-caps text-on-surface-variant border border-outline-variant px-1.5">힌트</span>}
                                            {r.solutionUsed && <span className="font-sans text-label-caps text-on-surface-variant border border-outline-variant px-1.5">풀이</span>}
                                            {r.attempts > 1 && <span className="font-sans text-label-caps text-on-surface-variant border border-outline-variant px-1.5">{r.attempts}번 시도</span>}
                                        </div>
                                    )}
                                </li>
                            )
                        })}
                    </ul>
                </section>

                {review.length > 0 && (
                    <section>
                        <h2 className="font-sans text-label-caps text-on-surface-variant mb-3">복습하면 좋은 문제</h2>
                        <p className="font-sans text-body-md text-on-surface-variant mb-3">풀이를 봤거나 여러 번 시도한 문제예요. 다시 한 번 직접 풀어 보면 오래 기억에 남아요.</p>
                        <div className="flex flex-wrap gap-2">
                            {review.map(({ q, i }) => (
                                <button key={q.id} onClick={() => onReview(i)} className="border border-outline-variant hover:border-primary hover:text-primary px-3 py-1.5 font-sans text-body-md text-on-surface transition-colors">
                                    {i + 1}. {q.title}
                                </button>
                            ))}
                        </div>
                    </section>
                )}

                {nextSet && allDone && saveState === 'saved' ? (
                    <div className="space-y-2">
                        <button onClick={() => onNext(nextSet.id, nextSet.sandbox_type)} className="w-full bg-success text-on-primary py-3 px-4 font-sans font-bold hover:brightness-110 transition-all flex items-center justify-center gap-2">
                            <span className="truncate">다음 세트: {nextSet.is_advanced ? '⛰️ ' : ''}{nextSet.title}</span> <span className="material-symbols-outlined shrink-0">arrow_forward</span>
                        </button>
                        <button onClick={onHome} className="w-full border border-outline-variant text-on-surface-variant py-2 font-sans text-body-md hover:text-on-surface hover:border-on-surface-variant transition-colors flex items-center justify-center gap-2">
                            홈으로 <span className="material-symbols-outlined text-[18px]">home</span>
                        </button>
                    </div>
                ) : (
                    <button onClick={onHome} className="w-full bg-success text-on-primary py-3 font-sans font-bold hover:brightness-110 transition-all flex items-center justify-center gap-2">
                        홈으로 <span className="material-symbols-outlined">home</span>
                    </button>
                )}
            </div>
        </div>
    )
}
