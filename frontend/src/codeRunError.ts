import { GradeRequestError } from './api/quest'

// 저장·예시 실행 오류 안내 (편집기 칸과 채점 전 저장이 같은 문구를 쓴다)
export function codeRunErrorMessage(err: unknown): string {
  const status = err instanceof GradeRequestError ? err.status : null
  if (err instanceof GradeRequestError && err.expired) return '시험이 끝났어요. 다시 풀려면 세트를 새로 열어 주세요.'
  if (status === 401) return '로그인 시간이 지났어요. 다시 로그인해 주세요. 코드는 이 브라우저에 남아 있어요.'
  if (status === 403) return '실행 환경 연결이 끊긴 것 같아요. "다시 연결" 을 누른 뒤 다시 해 주세요.'
  if (status === 429) return '앞의 실행이 아직 끝나지 않았어요. 잠시 뒤 다시 눌러 주세요.'
  return '실행 환경에 코드를 저장하지 못했어요. 잠시 뒤 다시 눌러 주세요. 코드는 그대로 있어요.'
}
