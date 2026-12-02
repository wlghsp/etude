// 처음 받은 비밀번호를 아직 안 바꾼 사람에게 띄우는 안내 띠 (2026-11-30)
// 위쪽 막대(피드백·테마·소리 버튼) 아래에 띄워 버튼끼리 겹치지 않게 한다 (2026-12-01).
// 강제하지 않는다. 숨기는 규칙은 passwordNudgeRule.ts ("나중에" 이 브라우저에서 7일, "이대로 쓸게요" 계정에 저장해 계속).
interface Props {
    onChange: () => void
    onLater: () => void
    onKeep: () => void
}

export function PasswordNudge({ onChange, onLater, onKeep }: Props) {
    return (
        <div className="fixed left-1/2 top-[68px] z-40 flex w-[min(92vw,640px)] -translate-x-1/2 flex-wrap items-center justify-between gap-x-3 gap-y-2 rounded-lg border border-accent/40 bg-surface px-4 py-3 font-sans text-body-md text-on-surface shadow-lg" role="status">
            <span className="flex min-w-[14rem] flex-1 items-center gap-2">
                <span className="material-symbols-outlined text-[20px]">key</span>
                처음 받은 비밀번호를 내 비밀번호로 바꿔 두세요.
            </span>
            <span className="ml-auto flex shrink-0 gap-2">
                <button onClick={onChange} className="rounded-md bg-success px-3 py-1 font-bold text-on-primary hover:brightness-110">바꾸기</button>
                <button onClick={onLater} className="rounded-md px-3 py-1 text-on-surface-variant hover:text-on-surface">나중에</button>
                <button onClick={onKeep} className="rounded-md px-3 py-1 text-on-surface-variant hover:text-on-surface">이대로 쓸게요</button>
            </span>
        </div>
    )
}
