import { GradeRequestError } from './api/quest'

/** 읽은 뒤 터미널에서 파일이 바뀌어 저장이 거절됐는지 */
export const isFileChanged = (err: unknown) => err instanceof GradeRequestError && err.status === 409

/** 편집기로 열 수 없는 파일(너무 크거나 글이 아님)인지 */
export const isFileUnsupported = (err: unknown) => err instanceof GradeRequestError && err.status === 422

// 파일 편집기의 읽기·저장 오류 안내
export function fileErrorMessage(err: unknown): string {
  const status = err instanceof GradeRequestError ? err.status : null
  if (err instanceof GradeRequestError && err.expired) return '시험이 끝났어요. 다시 풀려면 세트를 새로 열어 주세요.'
  if (status === 400) return '파일이 너무 커서 저장하지 못했어요 (64KB 까지).'
  if (status === 401) return '로그인 시간이 지났어요. 다시 로그인해 주세요. 쓴 글은 이 브라우저에 남아 있어요.'
  if (status === 403) return '실습 환경 연결이 끊긴 것 같아요. 다시 연결하면 파일이 처음 내용으로 돌아가니, 쓰던 글을 복사해 둔 뒤 터미널의 "다시 연결" 을 눌러 주세요.'
  if (status === 409) return '터미널에서도 이 파일이 바뀌었어요. 편집기에서 어느 쪽을 쓸지 골라 주세요.'
  if (status === 422) return '편집기로 열 수 없는 파일이에요. 터미널에서 확인해 주세요.'
  return '실습 환경과 연결이 흔들렸어요. 잠시 뒤 다시 해 주세요. 쓴 글은 그대로 있어요.'
}
