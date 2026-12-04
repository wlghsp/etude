import { stageOf } from '../characters'

/** 이름 옆에 붙는 레벨·칭호 칩 (소식, 랭킹). docs/specs/spec_level_up_rewards.md */
export function LevelChip({ level, title, className = '' }: { level: number; title: string; className?: string }) {
    return (
        <span className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full border border-gold/40 bg-gold/10 px-2 py-0.5 font-sans text-[11px] font-semibold text-gold ${className}`}>
            <span aria-hidden="true">{stageOf(level).body}</span>Lv.{level} {title}
        </span>
    )
}
