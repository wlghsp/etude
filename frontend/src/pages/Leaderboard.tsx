import { useEffect, useState } from "react"
import { fetchLeaderboard, fetchWeeklyLeaderboard, type MemberProgress, type WeeklyLeaderboard } from "../api/user"
import { TopNav } from "../components/TopNav"
import { SideNav } from "../components/SideNav"
import { LevelChip } from "../components/LevelChip"
import { MonthlyRanking } from "./MonthlyRanking"
import { weeklyNote } from "./rankingNotes"
import { barWidths } from "./rankBar"

interface Props {
    onBack: () => void
    onProgress: () => void
    onHall: () => void
    onReview: () => void
    onDrill: () => void
    onFeed: () => void
    onAdmin?: () => void
    onLogout: () => void
    onChangePassword: () => void
    userId: number
    userName: string
    userEmail: string
    userRole?: string
}

export function Leaderboard({ onBack, onProgress, onHall, onReview, onDrill, onFeed, onAdmin, onLogout, onChangePassword, userId, userName, userEmail, userRole }: Props) {
    const [rows, setRows] = useState<MemberProgress[] | null>(null) // null = 불러오는 중
    const [rowsError, setRowsError] = useState(false)
    const [weekly, setWeekly] = useState<WeeklyLeaderboard | null>(null)
    const [weeklyError, setWeeklyError] = useState(false)


    useEffect(() => {
        fetchWeeklyLeaderboard().then(setWeekly).catch(() => setWeeklyError(true))
    }, [])

    useEffect(() => {
        fetchLeaderboard().then((data) =>
            setRows(data.map(u => ({ ...u, total: Number(u.total), completed: Number(u.completed), xp: Number(u.xp) })))
        ).catch(() => setRowsError(true))
    }, [])

    // 순위는 서버가 누적 XP 순으로 준다. 세트를 하나라도 끝낸 사람만 순위에 올린다. 시작 전인 사람은 이름 없이 수만 보인다 (docs/specs/spec_progress_dashboard.md)
    const ranked = (rows ?? []).filter((u) => u.completed > 0)
    const notStarted = (rows ?? []).length - ranked.length
    // 내 줄은 회원 번호로 찾는다 (이름은 겹칠 수 있다)
    const meIndex = ranked.findIndex((u) => u.userId === userId)
    const meKnown = (rows ?? []).some((u) => u.userId === userId)
    const widths = barWidths(ranked.map((u) => u.xp)) // 막대는 가장 큰 XP 기준 상대 길이 (100을 넘지 않는다)
    const MEDALS = ['🥇', '🥈', '🥉']
    // 시상대는 2등 · 1등 · 3등 순서로 놓고, 1등을 가장 높게 세운다
    const podium = [1, 0, 2].map((i) => ({ u: ranked[i], rank: i })).filter((p) => p.u) // 기록이 있는 사람만 시상대에 오른다
    const podiumStyle = [
        { h: 'h-28', text: 'text-gold', ring: 'border-gold/60', bg: 'from-gold/25 to-gold/5' },
        { h: 'h-20', text: 'text-on-surface', ring: 'border-outline', bg: 'from-on-surface/15 to-on-surface/5' },
        { h: 'h-16', text: 'text-warning', ring: 'border-warning/60', bg: 'from-warning/25 to-warning/5' },
    ]

    return (
        <div className="dark min-h-screen bg-surface flex flex-col">
            <TopNav onHome={onBack} />
            <div className="flex flex-1 pt-14">
                <SideNav activePage="leaderboard" userName={userName} userEmail={userEmail} userRole={userRole} onHome={onBack} onProgress={onProgress} onLeaderboard={() => {}} onHall={onHall} onReview={onReview} onDrill={onDrill} onFeed={onFeed} onAdmin={onAdmin} onLogout={onLogout} onChangePassword={onChangePassword} />

                <main className="fx-page flex-1 md:ml-60 p-margin-page bg-surface overflow-y-auto">
                    <div className="flex flex-col gap-2 mb-8">
                        <h1 className="font-sans text-headline-lg text-on-surface">랭킹</h1>
                    </div>

                    <MonthlyRanking isAdmin={userRole === 'admin'} />

                    {meKnown && (
                        <div className="mb-6 flex flex-wrap items-center gap-4 rounded-xl border border-info/40 bg-gradient-to-r from-info/15 via-accent/10 to-transparent px-6 py-4">
                            <span className="text-[34px] leading-none">{meIndex >= 0 ? (MEDALS[meIndex] ?? '🏃') : '🌱'}</span>
                            <div className="min-w-0">
                                <p className="font-sans text-label-caps text-on-surface-variant">내 순위</p>
                                <p className="font-sans text-headline-md text-on-surface">{meIndex >= 0 ? `${ranked.length}명 중 ${meIndex + 1}위 · ${ranked[meIndex]!.xp} XP` : '아직 시작 전이에요'}</p>
                            </div>
                            {/* 시작 전이면 첫 세트 안내는 좁은 화면에서도 보인다 */}
                            <p className={`font-sans text-body-md text-on-surface-variant ${meIndex < 0 ? 'basis-full md:basis-auto md:ml-auto' : 'ml-auto hidden md:block'}`}>{meIndex < 0 ? '첫 세트를 끝내면 순위에 이름이 올라가요' : meIndex === 0 ? '1등이에요! 👑' : '세트를 더 끝내 XP를 모으면 순위가 올라가요'}</p>
                        </div>
                    )}

                    {podium.length > 0 && (
                        <div className="mb-8 flex items-end justify-center gap-4" aria-label="상위 3명">
                            {podium.map(({ u, rank }) => (
                                <div key={u!.userId} className="flex flex-col items-center w-40">
                                    <span className={`fx-pop text-[34px] leading-none mb-1 ${rank === 0 ? 'fx-bounce' : ''}`}>{MEDALS[rank]}</span>
                                    <span className={`font-sans text-body-md font-bold truncate max-w-full ${podiumStyle[rank]!.text}`}>{u!.userName}</span>
                                    <LevelChip level={u!.level} title={u!.title} className="mb-0.5" />
                                    <span className="font-sans text-code-sm font-bold text-gold tabular-nums">{u!.xp} XP</span>
                                    <span className="font-sans text-code-sm text-on-surface-variant mb-2 tabular-nums">{u!.completed}세트</span>
                                    <div className={`w-full ${podiumStyle[rank]!.h} rounded-t-lg border border-b-0 ${podiumStyle[rank]!.ring} bg-gradient-to-b ${podiumStyle[rank]!.bg} flex items-start justify-center pt-2`}>
                                        <span className={`font-sans text-headline-lg font-extrabold ${podiumStyle[rank]!.text}`}>{rank + 1}</span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}

                    <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] gap-6 items-start">
                        <section aria-label="누적 XP 순위">
                        <div className="bg-surface-container border border-outline-variant overflow-hidden">
                            <div className="p-4 border-b border-outline-variant bg-surface-container-high flex justify-between items-center">
                                <h3 className="font-sans text-label-caps uppercase tracking-widest text-on-surface">누적 XP · 팀원 랭킹</h3>
                            </div>

                            {rowsError && <p className="px-4 py-6 font-sans text-body-md text-error">순위를 불러오지 못했어요. 잠시 후 다시 열어 주세요.</p>}
                            {!rows && !rowsError && <div className="h-32 bg-surface-container animate-pulse" aria-label="불러오는 중" />}
                            {rows && ranked.length === 0 && (
                                <p className="px-4 py-6 font-sans text-body-md text-on-surface-variant">아직 세트를 끝낸 사람이 없어요. 첫 주인공이 되어 보세요! 🌱</p>
                            )}
                            {ranked.map((u, idx) => {
                                const width = widths[idx]!
                                return (
                                    <div key={u.userId} className={`flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-4 border-b border-outline-variant last:border-0 ${idx === meIndex ? 'bg-info/10 ring-1 ring-inset ring-info/50' : ''}`}>
                                        <span className="font-sans text-headline-md text-on-surface-variant w-8 shrink-0">{MEDALS[idx] ?? idx + 1}</span>
                                        <span className="w-32 shrink-0 min-w-0">
                                            <span className="block font-sans text-body-md font-semibold text-on-surface truncate">
                                                {u.userName}{idx === meIndex && <span className="ml-2 px-1.5 py-0.5 rounded-full bg-info/20 text-info font-sans text-[11px]">나</span>}
                                            </span>
                                            <LevelChip level={u.level} title={u.title} className="mt-0.5" />
                                        </span>
                                        {/* 좁은 화면에서는 막대가 다음 줄을 통째로 쓴다 (폭이 0 이 되지 않게) */}
                                        <div className="order-last basis-full h-2 overflow-hidden bg-surface-container-highest sm:order-none sm:basis-0 sm:flex-1">
                                            <div className="h-full bg-gradient-to-r from-info to-accent transition-all duration-500" style={{ width: `${width}%` }} />
                                        </div>
                                        <span className="ml-auto w-28 text-right shrink-0 sm:ml-0">
                                            <span className="block font-sans text-body-md font-bold text-gold tabular-nums">{u.xp} XP</span>
                                            <span className="block font-sans text-code-sm text-on-surface-variant tabular-nums">완료 {u.completed}세트</span>
                                        </span>
                                    </div>
                                )
                            })}
                            {notStarted > 0 && (
                                <p className="border-t border-outline-variant px-4 py-3 font-sans text-body-md text-on-surface-variant">🌱 아직 시작 전 {notStarted}명 · 첫 세트를 끝내면 순위에 올라가요</p>
                            )}
                        </div>
                        </section>
                        <section aria-label="이번 주 XP" className="space-y-4">
                            <h2 className="font-sans text-headline-md text-on-surface">⚡ 이번 주 XP</h2>
                            <p className="font-sans text-body-md text-on-surface-variant">최근 7일 동안 얻은 XP예요. 이번 주에 열심히 한 사람이 앞서요 ⚡</p>
                            {weeklyError && <p className="font-sans text-body-md text-error">이번 주 순위를 불러오지 못했어요. 잠시 후 다시 열어 주세요.</p>}
                            {!weekly && !weeklyError && <div className="h-32 rounded-xl bg-surface-container animate-pulse" aria-label="불러오는 중" />}
                            {weekly && weekly.entries.length === 0 && (
                                <p className="rounded-xl border border-dashed border-outline-variant px-5 py-6 font-sans text-body-lg text-on-surface">🌟 이번 주 첫 주인공이 되어 보세요! 세트를 끝내면 XP가 쌓여요.</p>
                            )}
                            {weekly && weekly.entries.length > 0 && (
                                <ol className="space-y-2">
                                    {weekly.entries.map((e, i) => (
                                        <li key={e.userId} className={`flex items-center gap-3 rounded-xl px-4 py-3 ${e.userId === userId ? 'bg-info/15 ring-1 ring-info/40' : 'bg-surface-container-low border border-outline-variant'}`}>
                                            <span className="w-8 text-center text-[22px] leading-none">{MEDALS[i] ?? <span className="font-sans text-body-md text-on-surface-variant tabular-nums">{i + 1}</span>}</span>
                                            <span className="flex-1 min-w-0 truncate font-sans text-body-md font-semibold text-on-surface">{e.userName}{e.userId === userId && <span className="ml-2 px-1.5 py-0.5 rounded-full bg-info/20 text-info font-sans text-[11px]">나</span>}</span>
                                            <span className="font-sans text-body-md font-bold text-gold tabular-nums">{e.xp} XP</span>
                                        </li>
                                    ))}
                                </ol>
                            )}
                            {weekly && weekly.entries.length > 0 && weeklyNote(weekly.me, userRole === 'admin') && (
                                <p className="rounded-xl bg-info/10 px-4 py-3 font-sans text-body-md text-on-surface">{weeklyNote(weekly.me, userRole === 'admin')}</p>
                            )}
                        </section>
                    </div>
                </main>
            </div>
        </div>
    )
}
