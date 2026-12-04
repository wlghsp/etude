import { BASE, authHeaders } from './base'

export interface CompletionQuestDetail {
  questId: number
  orderIndex: number
  title: string
  seconds: number
  hintUsed: boolean
  solutionUsed: boolean
  attempts: number
}

// 세트를 한 번 완료한 기록 (사용자에게 보이는 기록의 단위). detail 은 예전에 이전된 기록에는 없다.
export interface CompletionRecord {
  id: number
  completedAt: string
  totalSeconds: number
  questCount: number
  hintFreeCount: number
  solutionFreeCount: number
  detail: CompletionQuestDetail[] | null
}

export interface SetProgress {
  questSetId: number
  title: string
  category: string
  unitId: number | null
  unitTitle: string | null
  unitOrder: number | null
  isReview: boolean
  isAdvanced: boolean
  completions: CompletionRecord[] // 최근 완료가 먼저
  retry: { assistedPct: number } | null // 다시 풀기 추천 (가장 최근 완료에서 힌트·풀이를 많이 쓴 세트)
  inProgress: { passed: number; total: number } | null // 끝내지 않은 가장 최근 세션에서 푼 문제 수 (docs/specs/spec_set_partial_progress.md)
}

// 리더보드 한 줄: 완료 수만 담는다 (세트별 목록은 2026-11-27 뺐다, docs/specs/spec_progress_dashboard.md)
export interface MemberProgress {
  userId: number
  userName: string
  total: number
  completed: number
  xp: number // 누적 XP (순위 기준)
  level: number // 이름 옆 레벨·칭호 (docs/specs/spec_level_up_rewards.md)
  title: string
}

export async function fetchProgress(): Promise<SetProgress[]> {
  const res = await fetch(`${BASE}/progress`, { headers: authHeaders() })
  if (!res.ok) throw new Error('진행현황을 불러오지 못했습니다.')
  return res.json()
}

export async function fetchLeaderboard(): Promise<MemberProgress[]> {
  const res = await fetch(`${BASE}/leaderboard`, { headers: authHeaders() })
  if (!res.ok) throw new Error('순위를 불러오지 못했습니다.')
  return res.json()
}

// 명예의 전당: 칭찬할 만한 사람들만 높은 순서로 온다 (docs/specs/spec_report.md)
export interface ReportEntry { userId: number; userName: string; value: number; display: string }
export interface ReportAward { key: string; icon: string; title: string; desc: string; entries: ReportEntry[]; empty?: string /* 수상자가 없을 때 안내 */; more?: number /* 소박한 상: 3등 동점으로 넘친 수 */ }
export interface Report {
  awards: ReportAward[]
  minorAwards: ReportAward[]
  mvp: { userId: number; userName: string; weekXp: number; weekCount: number; streak: number } | null // 최근 7일 XP 가 가장 많은 사람
}

export async function fetchReport(): Promise<Report> {
  const res = await fetch(`${BASE}/report`, { headers: authHeaders() })
  if (!res.ok) throw new Error('명예의 전당을 불러오지 못했습니다.')
  return res.json()
}

export interface Goal { key: string; title: string; current: number; target: number; done: boolean }
export interface Goals {
  today: { goals: Goal[]; hoursLeft: number }
  // 이달의 도전은 단계형(10 → 20 → 30회). tier: 지금 단계, cleared: 채운 단계 수, done: 모든 단계를 채움
  // tier·tiers·cleared 는 배포 중 옛 서버 응답에는 없다(그때는 단계 없이 예전 문구를 보인다)
  month: { label: string; current: number; target: number; tier?: number; tiers?: number; cleared?: number; done: boolean; daysLeft: number }
}

export async function fetchGoals(): Promise<Goals> {
  const res = await fetch(`${BASE}/goals`, { headers: authHeaders() })
  if (!res.ok) throw new Error('목표를 불러오지 못했습니다.')
  return res.json()
}

// 팀 공동 목표 (docs/specs/spec_motivation_round1.md)
export interface TeamGoal { current: number; target: number; contributors: number; mine: number }

export async function fetchTeamGoal(): Promise<TeamGoal> {
  const res = await fetch(`${BASE}/team-goal`, { headers: authHeaders() })
  if (!res.ok) throw new Error('팀 목표를 불러오지 못했어요.')
  return res.json()
}

export interface ReviewItem { questSetId: number; title: string; category: string; reason: string; gainXp: number | null }
export interface Review { pick: ReviewItem | null; retry: ReviewItem[]; reviewSets: ReviewItem[]; stale: ReviewItem[] }

export async function fetchReview(): Promise<Review> {
  const res = await fetch(`${BASE}/review`, { headers: authHeaders() })
  if (!res.ok) throw new Error('복습 목록을 불러오지 못했습니다.')
  return res.json()
}

export interface WeeklyEntry { userId: number; userName: string; xp: number }
export interface WeeklyLeaderboard { entries: WeeklyEntry[]; me: { xp: number; rank: number | null } }

export async function fetchWeeklyLeaderboard(): Promise<WeeklyLeaderboard> {
  const res = await fetch(`${BASE}/leaderboard/weekly`, { headers: authHeaders() })
  if (!res.ok) throw new Error('이번 주 순위를 불러오지 못했습니다.')
  return res.json()
}

// 월간 종합 순위 (그 달 XP, 자격·상 규칙의 기준은 서버). docs/specs/spec_monthly_ranking.md
export interface MonthlyEntry { userId: number; userName: string; xp: number; completions: number; eligible: boolean; prizeRank: number | null }
export interface MonthlyLeaderboard {
  month: string; label: string; threshold: number; prizes: number; final: boolean
  current: string // 서버 기준 이번 달
  prevHasRecords: boolean // 지난달에 기록이 있는지 (없으면 지난달 버튼을 숨긴다)
  entries: MonthlyEntry[]
  winners: Array<MonthlyEntry & { email?: string }> // 상 순위 1~3 전원 (상위 20명 밖이어도). email 은 관리자에게만
  me: { xp: number; completions: number; rank: number | null; eligible: boolean; prizeRank: number | null }
}

export async function fetchMonthlyLeaderboard(month?: string): Promise<MonthlyLeaderboard> {
  const res = await fetch(`${BASE}/leaderboard/monthly${month ? `?month=${encodeURIComponent(month)}` : ''}`, { headers: authHeaders() })
  if (!res.ok) throw new Error('월간 순위를 불러오지 못했습니다.')
  return res.json()
}

// XP·레벨·배지·연속 학습일: 규칙의 기준은 서버이고 화면은 그대로 보여 준다.
export interface Badge { id: string; icon: string; title: string; desc: string; unlocked: boolean }
export interface LevelInfo { level: number; title: string; nextTitle: string | null; xp: number; into: number; need: number; pct: number }
export interface Gamification { xp: number; level: LevelInfo; streak: number; studiedYesterday: boolean; badges: Badge[] }

export async function fetchGamification(): Promise<Gamification> {
  const res = await fetch(`${BASE}/gamification`, { headers: authHeaders() })
  if (!res.ok) throw new Error('레벨과 배지를 불러오지 못했습니다.')
  return res.json()
}
