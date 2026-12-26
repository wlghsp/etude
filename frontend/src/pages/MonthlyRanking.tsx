import { useEffect, useState } from 'react'
import { fetchGoals, fetchMonthlyLeaderboard, type MonthlyLeaderboard } from '../api/user'
import { monthlyNote, type MonthStage } from './rankingNotes'

// 월간 종합 순위. 자격(그 달 서로 다른 세트 N개 이상)을 갖춘 사람 중 XP 1~3등에게 작은 선물. 규칙의 기준은 서버 응답이다. docs/specs/spec_monthly_ranking.md
const MEDALS = ['🥇', '🥈', '🥉']

/** 'YYYY-MM' 의 한 달 전 */
const prevMonth = (m: string) => {
    const [y, mm] = m.split('-').map(Number) as [number, number]
    return mm === 1 ? `${y - 1}-12` : `${y}-${String(mm - 1).padStart(2, '0')}`
}

export function MonthlyRanking({ isAdmin = false }: { isAdmin?: boolean }) {
    const [hasPrev, setHasPrev] = useState(false) // 지난달에 기록이 없으면(공개 전 달 등) 지난달 버튼을 숨긴다
    const [current, setCurrent] = useState<string | null>(null) // 서버 기준 이번 달 (응답마다 갱신: 화면을 연 채 달이 바뀌어도 맞게)
    const [mode, setMode] = useState<'current' | 'prev'>('current') // 어느 달인지는 서버 기준 이번 달(current)에서 정한다
    const [reload, setReload] = useState(0)
    const [data, setData] = useState<MonthlyLeaderboard | null>(null)
    const [error, setError] = useState(false)
    const [stage, setStage] = useState<MonthStage | null>(null) // 이달의 도전의 지금 단계 (docs/specs/spec_small_goals.md)

    useEffect(() => {
        fetchGoals().then(({ month: { target, tier, tiers } }) => setStage(tier && tiers ? { target, tier, tiers } : null)).catch(() => { /* 단계를 몰라도 순위는 보인다 */ })
    }, [reload])

    useEffect(() => {
        let alive = true
        const load = (m?: string): Promise<void> => fetchMonthlyLeaderboard(m).then((d) => {
            if (!alive) return
            // 화면을 연 채 달이 바뀌었으면 마지막으로 안 이번 달로 계산한 '지난달'이 틀린다. 서버 기준 이번 달로 다시 계산해 다르면 다시 부른다
            if (mode === 'prev' && d.month !== prevMonth(d.current)) return load(prevMonth(d.current))
            setData(d); setError(false); setCurrent(d.current); setHasPrev(d.prevHasRecords)
        })
        load(mode === 'prev' && current ? prevMonth(current) : undefined)
            .catch(() => { if (alive) setError(true) })
        return () => { alive = false }
    }, [mode, reload]) // eslint-disable-line react-hooks/exhaustive-deps -- current 는 응답에서만 바뀌며 다시 부를 이유가 아니다

    const tab = (label: string, value: 'current' | 'prev') => (
        <button onClick={() => { setData(null); if (value === mode) setReload((n) => n + 1); else setMode(value) }} aria-pressed={value === mode}
            className={`rounded-full px-3 py-1 font-sans text-label-caps ${value === mode ? 'bg-gold/20 text-gold ring-1 ring-gold/50' : 'text-on-surface-variant hover:text-on-surface'}`}>{label}</button>
    )

    return (
        <section aria-label="월간 종합" className="mb-8 rounded-xl border border-gold/40 bg-gradient-to-br from-gold/10 via-surface-container-low to-surface-container-low p-5 space-y-4">
            <div className="flex flex-wrap items-center gap-3">
                <h2 className="font-sans text-headline-md text-on-surface">🏆 {data ? `${data.label} 종합` : '월간 종합'}{data?.final && <span className="ml-2 font-sans text-label-caps text-gold">최종</span>}</h2>
                {current && (hasPrev || mode === 'prev') && (
                    <div className="ml-auto flex gap-1">
                        {tab('이번 달', 'current')}
                        {tab('지난달', 'prev')}
                    </div>
                )}
            </div>
            {data && <p className="font-sans text-body-md text-on-surface-variant">한 달 동안 얻은 XP 순위예요. 이번 달 <b className="text-on-surface">서로 다른 세트 {data.threshold}개 이상</b> 끝낸 사람 중 XP {data.prizes}등까지 작은 선물을 드려요 🎁 (매달 1일에 새로 시작해요)</p>}
            {error && <p className="font-sans text-body-md text-error">월간 순위를 불러오지 못했어요. 잠시 후 다시 열어 주세요.</p>}
            {!data && !error && <div className="h-24 rounded-xl bg-surface-container animate-pulse" aria-label="불러오는 중" />}
            {data && (
                <p className="font-sans text-body-md text-on-surface">🎁 {data.final ? '선물 받는 사람' : '지금 선물 순위'}: {data.winners.length > 0
                    ? data.winners.map((w) => `${MEDALS[w.prizeRank! - 1]} ${w.userName}${isAdmin && w.email ? ` (${w.email})` : ''}`).join('  ')
                    : <span className="text-on-surface-variant">아직 자격({data.threshold}세트)을 채운 사람이 없어요</span>}</p>
            )}
            {data && data.entries.length === 0 && (
                <p className="rounded-xl border border-dashed border-outline-variant px-5 py-6 font-sans text-body-lg text-on-surface">🌟 {data.final ? '이 달에는 기록이 없어요.' : '이번 달 첫 주인공이 되어 보세요! 세트를 끝내면 XP가 쌓여요.'}</p>
            )}
            {data && data.entries.length > 0 && (
                <ol className="space-y-2">
                    {data.entries.map((e, i) => {
                        const isMe = data.me.rank === i + 1 // 이름이 같은 사람이 있을 수 있어 서버가 준 내 순위로 찾는다
                        return (
                        <li key={e.userId} className={`flex items-center gap-3 rounded-xl px-4 py-3 ${isMe ? 'bg-info/15 ring-1 ring-info/40' : 'bg-surface-container-low border border-outline-variant'}`}>
                            <span className="w-8 text-center font-sans text-body-md text-on-surface-variant tabular-nums">{i + 1}</span>
                            <span className="w-8 text-center text-[22px] leading-none">{e.prizeRank ? MEDALS[e.prizeRank - 1] : ''}</span>
                            <span className="flex-1 min-w-0">
                                <span className="flex items-center gap-2 min-w-0">
                                    <span className="truncate font-sans text-body-md font-semibold text-on-surface">{e.userName}</span>
                                    {isMe && <span className="shrink-0 px-1.5 py-0.5 rounded-full bg-info/20 text-info font-sans text-[11px]">나</span>}
                                    {e.prizeRank && <span className="shrink-0 px-1.5 py-0.5 rounded-full bg-gold/20 text-gold font-sans text-[11px]">🎁 선물</span>}
                                </span>
                                <span className={`block font-sans text-code-sm tabular-nums ${e.eligible ? 'text-success' : 'text-on-surface-variant'}`}>{e.eligible ? '✅ 자격 · ' : ''}완료 {e.completions}{isMe && !data.final && stage && e.completions < stage.target ? `/${stage.target}` : ''}세트</span>
                            </span>
                            <span className="w-24 text-right font-sans text-body-md font-bold text-gold tabular-nums">{e.xp} XP</span>
                        </li>
                        )
                    })}
                </ol>
            )}
            {data && !data.final && monthlyNote(data.me, stage, isAdmin) && (
                <p className="rounded-xl bg-info/10 px-4 py-3 font-sans text-body-md text-on-surface">{monthlyNote(data.me, stage, isAdmin)}</p>
            )}
        </section>
    )
}
