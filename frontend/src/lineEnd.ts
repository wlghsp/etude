/** 모든 줄이 CRLF 로 끝나는 글인지. 섞여 있으면 아니다(줄을 LF 로 나누고 CR 은 글자로 남긴다) */
export const isCrlf = (text: string) => text.includes('\r\n') && !/(^|[^\r])\n/.test(text)
