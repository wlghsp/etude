import { parseRich, type RichPart } from './richText'

// `백틱`은 코드 모양으로, **별표 두 개**는 굵게 보여 준다 (명령어·파일 경로·값과 강조를 본문과 구분하기 위해). 규칙은 richText.ts.
export function RichText({ text }: { text: string }) {
    return (
        <>
            {parseRich(text).map((part, i, parts) => {
                // ``` 로 감싼 여러 줄은 본문과 떨어진 코드 블록으로 보여 준다 (로그·오류 출력 예시)
                if (part.kind === 'code' && part.text.includes('\n'))
                    return <code key={i} className="block my-2 font-mono text-[0.92em] bg-surface-container-highest text-on-surface px-3 py-2 rounded-md whitespace-pre-wrap break-words">{part.text.replace(/^\n|\n$/g, '')}</code>
                if (part.kind === 'code')
                    return <code key={i} className="font-mono text-[0.92em] bg-surface-container-highest text-primary px-1.5 py-0.5 rounded-sm break-words">{part.text}</code>
                if (part.kind === 'strong')
                    return <strong key={i} className="font-semibold text-on-surface">{part.text}</strong>
                // 코드 블록 바로 앞뒤 줄바꿈 하나는 블록이 이미 줄을 나누므로 뺀다 (빈 줄이 두 번 생기지 않게)
                const isBlock = (p?: RichPart) => p?.kind === 'code' && p.text.includes('\n')
                let t = part.text
                if (isBlock(parts[i - 1])) t = t.replace(/^\n/, '')
                if (isBlock(parts[i + 1])) t = t.replace(/\n$/, '')
                return <span key={i}>{t}</span>
            })}
        </>
    )
}
