// 함수 문제의 글 (docs/specs/spec_code_editor_quests.md): 할 일, 제한사항, 입출력 예와 풀이. 테두리 상자 없이 글만 보인다.
import { taskBlocks } from '../taskBlocks'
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

export function FunctionTask({ text, examples }: { text: string; examples: CodeExample[] }) {
    return (
        <div className="space-y-6 pb-4">
            <Blocks text={text} />
            {examples.map((e, i) => (
                <section key={i} className="space-y-3">
                    <h2 className="font-sans text-body-lg font-bold text-on-surface">입출력 예 {i + 1}</h2>
                    <div className="overflow-x-auto rounded-md bg-surface-container-highest px-3 py-2 font-mono text-code-sm leading-6 text-on-surface whitespace-pre-wrap break-words">
                        <Values input={e.input} />
                        <div className="mt-1 border-t border-outline-variant pt-1"><span className="text-on-surface-variant">return </span><b>{e.output}</b></div>
                    </div>
                    <Blocks text={e.why} />
                </section>
            ))}
        </div>
    )
}
