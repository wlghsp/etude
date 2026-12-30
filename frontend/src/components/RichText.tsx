import { parseRich, type RichPart } from './richText'

// `백틱`은 코드 모양으로, **별표 두 개**는 굵게 보여 준다 (명령어·파일 경로·값과 강조를 본문과 구분하기 위해). 규칙은 richText.ts.
export function RichText({ text }: { text: string }) {
    return (
        <>
            {parseRich(text).map((part, i, parts) => {
                // ``` 로 감싼 여러 줄은 본문과 떨어진 코드 블록으로 보여 준다 (코드·로그·오류 출력 예시). 글자 크기는 둘레 글과 상관없이 같다
                if (part.kind === 'code' && part.text.includes('\n'))
                    return <code key={i} className="block my-3 rounded-lg border border-outline-variant bg-surface-container-lowest px-4 py-3 font-mono text-code-sm leading-6 tracking-normal text-on-surface whitespace-pre-wrap break-words">{part.text.replace(/^\n|\n$/g, '')}</code>
                if (part.kind === 'code')
                    return <code key={i} className="font-mono text-[0.92em] bg-surface-container-highest text-primary px-1.5 py-0.5 rounded-sm break-words">{part.text}</code>
                if (part.kind === 'strong')
                    return <strong key={i} className="font-semibold text-on-surface">{part.text}</strong>
                // 코드 블록 바로 앞뒤 줄바꿈은 블록이 이미 줄과 간격을 나누므로 뺀다 (뒤쪽 빈 줄까지 빼야 위아래 간격이 같다)
                const isBlock = (p?: RichPart) => p?.kind === 'code' && p.text.includes('\n')
                let t = part.text
                if (isBlock(parts[i - 1])) t = t.replace(/^\n{1,2}/, '')
                if (isBlock(parts[i + 1])) t = t.replace(/\n$/, '')
                return <span key={i}>{t}</span>
            })}
        </>
    )
}
