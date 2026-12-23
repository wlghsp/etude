// 함수 문제의 글 (docs/specs/spec_code_editor_quests.md): 할 일, 예시(입력·출력·설명), 제약 조건. 리트코드와 같은 순서다. 테두리 상자 없이 글만 보인다.
import { splitLimits, taskBlocks } from '../taskBlocks'
import type { CodeExample } from '../types'
import { RichText } from './RichText'

function Blocks({ text }: { text: string }) {
    return (
        <div className="space-y-3 font-sans text-body-lg leading-7 text-on-surface">
            {taskBlocks(text).map((b, i) => b.kind === 'list'
                ? <ul key={i} className="list-disc space-y-1 pl-5">{b.items.map((x, k) => <li key={k} className="break-words"><RichText text={x} /></li>)}</ul>
                : b.kind === 'heading' ? <h2 key={i} className="pt-3 text-body-lg font-bold">{b.text}</h2>
                : b.kind === 'code' ? <pre key={i} className="overflow-x-auto rounded-md bg-surface-container-highest px-3 py-2 font-mono text-code-sm leading-6">{b.text}</pre>
                : <p key={i} className="whitespace-pre-wrap break-words"><RichText text={b.text} /></p>)}
        </div>
    )
}

export function Values({ input }: { input: Array<[string, string]> }) {
    return <>{input.map(([name, value]) => <div key={name}><span className="text-on-surface-variant">{name} = </span>{value}</div>)}</>
}

function Part({ label, children }: { label: string; children: React.ReactNode }) {
    return (
        <div className="flex gap-3">
            <span className="shrink-0 font-sans font-bold text-on-surface-variant">{label}</span>
            <div className="min-w-0 flex-1">{children}</div>
        </div>
    )
}

export function FunctionTask({ text, examples }: { text: string; examples: CodeExample[] }) {
    const { task, limits } = splitLimits(text)
    return (
        <div className="space-y-6 pb-4">
            <Blocks text={task} />
            {examples.map((e, i) => (
                <section key={i} className="space-y-3">
                    <h2 className="font-sans text-body-lg font-bold text-on-surface">예시 {i + 1}</h2>
                    <div className="overflow-x-auto rounded-md bg-surface-container-highest px-3 py-2 font-mono text-code-sm leading-6 text-on-surface whitespace-pre-wrap break-words">
                        <Part label="입력"><Values input={e.input} /></Part>
                        <Part label="출력"><b>{e.output}</b></Part>
                    </div>
                    <div className="space-y-1">
                        <p className="font-sans text-body-md font-bold text-on-surface">설명</p>
                        <Blocks text={e.why} />
                    </div>
                </section>
            ))}
            {limits && <Blocks text={limits} />}
        </div>
    )
}
