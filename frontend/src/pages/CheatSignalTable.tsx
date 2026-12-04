import { useEffect, useState } from "react"
import { fetchCheatSignals, type CheatSignal } from "../api/admin"

// 관리자 "이용 통계" 탭의 의심 신호 표 (docs/specs/spec_anti_cheat.md 4절). 관리자 화면에만 있다. 신호는 판정이 아니다.

export function CheatSignalTable() {
    const [users, setUsers] = useState<CheatSignal[] | null>(null)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        fetchCheatSignals().then((r) => setUsers(r.users)).catch((e: Error) => setError(e.message))
    }, [])

    const num = 'px-3 py-2 text-right font-sans text-body-md tabular-nums'
    return (
        <section className="flex flex-col gap-3">
            <h2 className="font-sans text-body-lg font-bold text-on-surface">의심 신호 (최근 30일)</h2>
            <p className="font-sans text-body-md text-on-surface-variant">신호는 판정이 아니에요. 빠른 완료는 서버 시각으로 잰 풀이 시간이 문제당 5초 미만인 완료, 붙여넣기는 터미널에 30자 이상을 한 번에 넣은 횟수예요. 풀이를 보고 복사 버튼으로 붙여 넣는 건 정상이라 "풀이 없이"를 따로 셉니다.</p>
            {error ? <p className="font-sans text-body-md text-error">{error}</p>
                : !users ? <p className="font-sans text-body-md text-on-surface-variant">불러오는 중...</p>
                : users.length === 0 ? <p className="font-sans text-body-md text-on-surface-variant">신호 없음</p>
                : (
                <div className="overflow-x-auto rounded-xl border border-outline-variant">
                    <table className="w-full min-w-[560px] border-collapse">
                        <thead className="bg-surface-container">
                            <tr className="font-sans text-label-caps font-semibold text-on-surface-variant">
                                <th scope="col" className="px-3 py-2 text-left">이름</th>
                                <th scope="col" className="px-3 py-2 text-right">완료</th>
                                <th scope="col" className="px-3 py-2 text-right">빠른 완료</th>
                                <th scope="col" className="px-3 py-2 text-right">붙여넣기</th>
                                <th scope="col" className="px-3 py-2 text-right">풀이 없이 붙여넣기</th>
                            </tr>
                        </thead>
                        <tbody>
                            {users.map((u) => (
                                <tr key={u.userId} className="border-t border-outline-variant">
                                    <td className="px-3 py-2"><p className="font-sans text-body-md text-on-surface">{u.name}</p><p className="font-sans text-code-sm text-on-surface-variant">{u.email}</p></td>
                                    <td className={`${num} text-on-surface`}>{u.completions}</td>
                                    <td className={`${num} ${u.fastCompletions > 0 ? 'font-bold text-warning' : 'text-on-surface-variant'}`}>{u.fastCompletions}</td>
                                    <td className={`${num} text-on-surface`}>{u.pastes}</td>
                                    <td className={`${num} ${u.pastesWithoutSolution > 0 ? 'font-bold text-warning' : 'text-on-surface-variant'}`}>{u.pastesWithoutSolution}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </section>
    )
}
