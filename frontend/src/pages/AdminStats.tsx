import { useEffect, useState } from "react"
import { fetchAdminStats, type AdminStats as Stats } from "../api/admin"
import { formatDuration } from "../components/useQuestTimer"
import { UserUsageTable } from "./UserUsageTable"
import { CheatSignalTable } from "./CheatSignalTable"

// 관리자 화면의 "이용 통계" 탭. 위는 합계(docs/specs/spec_admin_stats.md), 아래는 사용자별 이용 표(docs/specs/spec_admin_user_usage.md)

function Card({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
    return (
        <div className="rounded-xl border border-outline-variant bg-surface-container p-4">
            <p className="font-sans text-label-caps text-on-surface-variant">{label}</p>
            <p className="mt-1 font-sans text-headline-lg text-on-surface tabular-nums">{value}</p>
            {sub && <p className="mt-0.5 font-sans text-label-caps text-on-surface-variant">{sub}</p>}
        </div>
    )
}

export function AdminStats() {
    const [stats, setStats] = useState<Stats | null>(null)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        fetchAdminStats().then(setStats).catch((e: Error) => setError(e.message))
    }, [])

    if (error) return <p className="font-sans text-body-md text-error">{error}</p>
    if (!stats) return <p className="font-sans text-body-md text-on-surface-variant">불러오는 중...</p>

    const pct = (a: number) => (stats.members > 0 ? `전체 대비 ${Math.round((a / stats.members) * 100)}%` : undefined)
    const max = Math.max(1, ...stats.byCategory.map((c) => c.count))

    return (
        <div className="flex flex-col gap-6">
            <p className="font-sans text-body-md text-on-surface-variant">
                일반 계정(member)만 셉니다(피드백은 관리자·작성자 없는 것까지 전체). "최근 7일"은 지금 시각 기준 7일입니다. 기준 시각 {new Date(stats.generatedAt).toLocaleString('ko-KR')}
            </p>

            <section className="flex flex-col gap-3">
                <h2 className="font-sans text-body-lg font-bold text-on-surface">계정과 접속</h2>
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                    <Card label="전체 계정" value={stats.members} />
                    <Card label="첫 접속한 인원" value={stats.firstLogin} sub={pct(stats.firstLogin)} />
                    <Card label="비밀번호 바꾼 인원" value={stats.passwordChanged} sub={pct(stats.passwordChanged)} />
                    <Card label="최근 7일 로그인 인원" value={stats.weeklyActive.login} sub="로그인 유지(24시간) 때문에 실제 방문보다 적게 잡힘" />
                </div>
            </section>

            <section className="flex flex-col gap-3">
                <h2 className="font-sans text-body-lg font-bold text-on-surface">학습</h2>
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                    <Card label="최근 7일 학습 인원" value={stats.weeklyActive.learning} sub="문제를 한 번이라도 시도" />
                    <Card label="완료 세트" value={stats.completions.total} sub={`최근 7일 ${stats.completions.last7d}`} />
                    <Card label="세트를 끝낸 인원" value={stats.completions.people} sub={pct(stats.completions.people)} />
                    <Card label="학습 시간" value={formatDuration(stats.learningSeconds.total)} sub={`최근 7일 ${formatDuration(stats.learningSeconds.last7d)} · 끝낸 세트 기준`} />
                </div>
            </section>

            <section className="flex flex-col gap-3">
                <h2 className="font-sans text-body-lg font-bold text-on-surface">분야별 완료</h2>
                {stats.byCategory.length === 0
                    ? <p className="font-sans text-body-md text-on-surface-variant">아직 완료한 세트가 없습니다.</p>
                    : (
                        <ul className="flex flex-col gap-2">
                            {stats.byCategory.map((c) => (
                                <li key={c.category} className="flex items-center gap-3">
                                    <span className="w-24 shrink-0 font-sans text-body-md text-on-surface">{c.category}</span>
                                    <div className="h-3 flex-1 overflow-hidden rounded-full bg-surface-container-highest">
                                        <div className="h-full rounded-full bg-info" style={{ width: `${(c.count / max) * 100}%` }} />
                                    </div>
                                    <span className="w-10 shrink-0 text-right font-sans text-body-md tabular-nums text-on-surface">{c.count}</span>
                                </li>
                            ))}
                        </ul>
                    )}
            </section>

            <section className="flex flex-col gap-3">
                <h2 className="font-sans text-body-lg font-bold text-on-surface">피드백</h2>
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                    <Card label="피드백" value={stats.feedback.total} sub={`최근 7일 ${stats.feedback.last7d} · 관리자 포함 전체`} />
                </div>
            </section>

            <UserUsageTable />
            <CheatSignalTable />
        </div>
    )
}
