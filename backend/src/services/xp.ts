import { db } from '../db.js'
import { DAY_MS, streakFromDays, toDay, toUtc } from './streak.js'
import { KST_TODAY, kstDay } from './kst.js'
import { rankedLearner } from './learners.js'

// 경험치(XP)·레벨 규칙의 기준(서버 한 곳). 화면은 GET /gamification 값을 그대로 보여 준다. 배지·레벨 정보는 gamification.ts.
// docs/specs/spec_report.md "이번 주 XP 순위"

// terminalCount·choiceCount·firstTry 는 완료할 때 저장한 값 (없는 옛 기록은 0 으로 본다). docs/specs/spec_xp_rules_v2.md, spec_xp_rules_v3.md
// categoryWeight·advanced 는 읽을 때의 세트 분야 배율·심화 표시 (없으면 1·false). questions 는 완료 detail 의 문제별 유형·틀린 적·스스로 풀기 (없으면 유형 수로 계산)
/** strict: 완료 때 틀림(wrong)을 저장한 새 기록. 찍기 방지(찍은 퀴즈 0, 퍼펙트·복습·하루 3세트·연속 제외)는 이 기록에만 적용한다 */
export interface QuestionStat { kind: string; wrong: boolean; selfSolved: boolean; strict?: boolean }
export interface CompletionRec { id: number; questSetId: number; day: string; questCount: number; hintFree: number; solutionFree: number; terminalCount?: number; choiceCount?: number; firstTry?: number; categoryWeight?: number; advanced?: boolean; questions?: QuestionStat[] | undefined }

const TOP = 10

// XP 규칙 2판 (docs/specs/spec_xp_rules_v2.md), 기본은 3판 (spec_xp_rules_v3.md). 레벨·주간·월간·배지·소식 축하가 모두 이 규칙을 쓴다.
const XP_TERMINAL = 30 // 실습(터미널) 문제, 처음 끝낼 때
const XP_OTHER = 10 // 빈칸·순서 문제, 처음 끝낼 때
const XP_CHOICE = 6 // 객관식 문제, 처음 끝낼 때
const SELF_SOLVED_10 = 15 // 힌트·풀이 없이 푼 문제 ×1.5 (10분율)
const QUIZ_WRONG_10 = 0 // 틀린 적 있는 퀴즈(실습 아닌) 문제는 0: 보기를 바꿔 가며 찍으면 결국 통과하므로. 실습은 채점하며 고치는 게 정상이라 감점하지 않는다
const QUIZ_WRONG_OLD_10 = 5 // 틀림을 저장하지 않은 옛 기록(시도 수로 추정, 오타 포함)은 ×0.5 (사용자 결정 2026-12-04: 지난 기록으로 레벨을 깎지 않는다)
const GUESS_ACCURACY_10 = 7 // 퀴즈를 첫 시도에 맞힌 비율이 70% 미만인 완료는 찍은 완료로 보고 하루 3세트·연속 학습에 세지 않는다
/** 찍어서 통과한 퀴즈 문제 */
const quizWrong = (q: QuestionStat) => q.wrong && q.kind !== 'terminal'
/** 찍기 방지를 적용하는 찍은 퀴즈 (새 기록만) */
const strictWrong = (q: QuestionStat) => quizWrong(q) && q.strict === true
/** 퀴즈 정답률이 낮은(찍은) 완료. 문제별 내역이나 퀴즈가 없으면 아니다 */
const isGuessed = (r: CompletionRec) => {
    const quiz = r.questions?.filter((q) => q.kind !== 'terminal' && q.strict) ?? []
    return quiz.length > 0 && quiz.filter((q) => !q.wrong).length * 10 < quiz.length * GUESS_ACCURACY_10
}
const ADVANCED_WEIGHT_10 = 13 // 심화 세트 배율 ×1.3 을 10분율 정수로 (분야 배율은 DB 표 category_xp_weight, 소수 둘째 자리라 100분율 정수로 계산)
const XP_PERFECT = 5 // 퍼펙트, 세트마다 처음 한 번, 문제당
const XP_FIRST_TRY = 2 // 처음 끝낼 때 첫 시도에 맞힌 문제당
const XP_REVIEW = 2 // 다시 끝낼 때 문제당
const REVIEW_LIMIT = 3 // 세트마다 복습 XP 를 받는 횟수
const STREAK_STEP = 10, STREAK_MAX = 70 // 그날 첫 완료, 연속 2일째부터 10 × 연속 일수
const DAILY_NTH = 3, DAILY_BONUS = 50 // 그날 세 번째 완료

export const TITLES = ['새싹', '견습생', '실습생', '현장 요원', '숙련자', '베테랑', '엘리트', '마스터', '그랜드마스터', '레전드']
/** 레벨 n 에 필요한 누적 XP (LEVEL_XP[n-1]). Lv.10 뒤로는 LEVEL_STEP 마다 한 레벨 */
export const LEVEL_XP = [0, 100, 450, 1000, 2000, 3500, 6000, 10000, 18000, 30000]
const LEVEL_STEP = 10000

/** 퍼펙트: 힌트·풀이 없이 모든 문제를 끝냄 (XP·배지·복습 허브·소식 표시가 함께 쓴다) */
export const isPerfectCounts = (questCount: number, hintFree: number, solutionFree: number) => questCount > 0 && hintFree === questCount && solutionFree === questCount
export const isPerfect = (r: CompletionRec) => isPerfectCounts(r.questCount, r.hintFree, r.solutionFree)
/** 레벨 n 에 필요한 누적 XP */
export const xpForLevel = (n: number) => n <= LEVEL_XP.length ? LEVEL_XP[n - 1]! : LEVEL_XP[LEVEL_XP.length - 1]! + (n - LEVEL_XP.length) * LEVEL_STEP
export const levelOf = (xp: number) => { let l = 1; while (xpForLevel(l + 1) <= xp) l++; return l }
/** 레벨의 칭호. 마지막 칭호를 넘는 레벨은 마지막 칭호 */
export const titleOf = (level: number) => TITLES[Math.min(level - 1, TITLES.length - 1)]!

export interface FirstXpInput { questCount: number; terminalCount?: number; choiceCount?: number; categoryWeight?: number; advanced?: boolean; questions?: QuestionStat[] | undefined }
const kindXp = (kind: string) => (kind === 'terminal' ? XP_TERMINAL : kind === 'choice' ? XP_CHOICE : XP_OTHER)
/** 세트를 처음 끝낼 때의 기본 XP (세트 목록의 "첫 완료 +N XP" 와 같은 값). 유형별 XP 합 × 분야 배율 × 심화 배율, 한 번 반올림 */
export const firstXp = ({ questCount, terminalCount = 0, choiceCount = 0, categoryWeight = 1, advanced = false, questions }: FirstXpInput) => {
    let raw100: number // 문제 XP 합 × 100
    if (questions?.length) {
        raw100 = questions.reduce((sum, q) => sum + kindXp(q.kind) * (q.selfSolved ? SELF_SOLVED_10 : 10) * (quizWrong(q) ? (q.strict ? QUIZ_WRONG_10 : QUIZ_WRONG_OLD_10) : 10), 0)
    } else { // 문제별 내역이 없는 옛 기록: 유형 수로, 보너스·감점 없이
        const t = Math.max(0, Math.min(terminalCount, questCount))
        const c = Math.max(0, Math.min(choiceCount, questCount - t))
        raw100 = (t * XP_TERMINAL + c * XP_CHOICE + (questCount - t - c) * XP_OTHER) * 100
    }
    // 부동소수 곱(예: 50 × 0.57 = 28.499…)이 반올림 경계에서 내려가지 않게 정수로 곱하고 마지막에 한 번 반올림한다
    const scaled = raw100 * Math.round(categoryWeight * 100) * (advanced ? ADVANCED_WEIGHT_10 : 10)
    return Math.floor((scaled + 50000) / 100000)
}

export type XpPartKey = 'base' | 'perfect' | 'firstTry' | 'review' | 'streak' | 'daily'
export interface XpPart { key: XpPartKey; label: string; xp: number }
export interface XpGain { id: number; parts: XpPart[]; total: number }

/** 완료마다 얻은 XP 를 항목별로. recs 는 한 사람의 전체 완료 기록 (id 오름차순). 0 인 항목은 넣지 않는다. */
export function xpGains(recs: CompletionRec[]): XpGain[] {
    const seen = new Map<number, { perfect: boolean; reviews: number }>()
    const perDay = new Map<string, number>()
    const days = new Set<string>() // 지금까지 완료한 날 (연속 일수는 배지와 같은 계산: streak.ts)
    return recs.map((r) => {
        const parts: XpPart[] = []
        const add = (key: XpPartKey, label: string, xp: number) => { if (xp > 0) parts.push({ key, label, xp }) }
        const set = seen.get(r.questSetId)
        if (!set) {
            add('base', '기본', firstXp(r))
            add('firstTry', '한 번에 맞히기', Math.min(r.firstTry ?? 0, r.questCount) * XP_FIRST_TRY)
        } else if (set.reviews < REVIEW_LIMIT) {
            add('review', '복습', Math.max(0, r.questCount - (r.questions?.filter(strictWrong).length ?? 0)) * XP_REVIEW) // 찍은 퀴즈는 빼고
            set.reviews++
        }
        const state = set ?? { perfect: false, reviews: 0 }
        // 찍은 퀴즈가 있으면 퍼펙트 XP 없음
        if (isPerfect(r) && !r.questions?.some(strictWrong) && !state.perfect) { add('perfect', '퍼펙트', r.questCount * XP_PERFECT); state.perfect = true }
        seen.set(r.questSetId, state)

        if (isGuessed(r)) return { id: r.id, parts, total: parts.reduce((sum, p) => sum + p.xp, 0) } // 찍은 완료는 하루 3세트·연속 학습에 세지 않는다
        const nth = (perDay.get(r.day) ?? 0) + 1
        perDay.set(r.day, nth)
        if (nth === 1) {
            days.add(r.day)
            const streak = streakFromDays(days, r.day) // 기록 순서와 날짜 순서가 엇갈려도 그날까지 이어진 날 수
            if (streak >= 2) add('streak', `연속 ${streak}일`, Math.min(streak * STREAK_STEP, STREAK_MAX))
        }
        if (nth === DAILY_NTH) add('daily', `하루 ${DAILY_NTH}세트`, DAILY_BONUS)
        return { id: r.id, parts, total: parts.reduce((sum, p) => sum + p.xp, 0) }
    })
}

/** 완료 기록을 XP 계산용으로 읽는 열 (모든 곳이 같은 열을 쓴다). alias 는 set_completion 의 별칭.
 *  실습 수·객관식 수·첫 시도 수가 비어 있으면(배포 중 옛 백엔드가 저장한 기록 등) 읽을 때 채운다: 실습 수는 지금 세트 구성(완료 때 문제 수 이하),
 *  객관식 수는 지금 세트 구성(실습 뒤 남은 문제 수 이하), 첫 시도는 detail 의 attempts = 1. 분야 배율(표에 없으면 1)과 심화 표시는 지금 값을 읽는다 (3판). */
const terminalCol = (a: string) => `COALESCE(${a}.terminal_count, LEAST(${a}.quest_count, (SELECT COUNT(*) FROM quest tq WHERE tq.quest_set_id = ${a}.quest_set_id AND tq.kind = 'terminal')))`
/** 비어 있는 객관식 수의 추정 (지금 세트 구성, 실습 뒤 남은 문제 수 이하). 읽을 때·시작 때 채우기·마이그레이션이 모두 이 식을 쓴다 */
export const choiceEstimate = (a: string) => `LEAST(${a}.quest_count - ${terminalCol(a)}, (SELECT COUNT(*) FROM quest cq WHERE cq.quest_set_id = ${a}.quest_set_id AND cq.kind = 'choice'))`
export const recColumns = (a: string) => `${a}.id, ${a}.quest_set_id, ${kstDay(`${a}.completed_at`)} AS day, ${a}.quest_count, ${a}.hint_free_count, ${a}.solution_free_count,
    ${terminalCol(a)} AS terminal_count,
    COALESCE(${a}.choice_count, ${choiceEstimate(a)}) AS choice_count,
    COALESCE((SELECT w.xp_weight FROM quest_set ws JOIN category_xp_weight w ON w.category = ws.category WHERE ws.id = ${a}.quest_set_id), 1) AS category_weight,
    (SELECT aqs.is_advanced FROM quest_set aqs WHERE aqs.id = ${a}.quest_set_id) AS is_advanced,
    (SELECT JSON_ARRAYAGG(JSON_OBJECT('k', COALESCE(d.kind, q.kind), 'w', IF(COALESCE(d.wrong, d.attempts > 1), 1, 0), 's', IF(COALESCE(d.h, 0) OR COALESCE(d.s, 0), 0, 1), 'x', IF(d.wrong IS NULL, 0, 1)))
       FROM JSON_TABLE(IF(JSON_VALID(${a}.detail), ${a}.detail, '[]'), '$[*]' COLUMNS (qid INT PATH '$.questId', kind VARCHAR(10) PATH '$.kind', attempts INT PATH '$.attempts',
         wrong BOOLEAN PATH '$.wrong', h BOOLEAN PATH '$.hintUsed', s BOOLEAN PATH '$.solutionUsed')) AS d LEFT JOIN quest q ON q.id = d.qid) AS question_stats,
    COALESCE(${a}.first_try_count, IF(JSON_VALID(${a}.detail), (SELECT COUNT(*) FROM JSON_TABLE(${a}.detail, '$[*]' COLUMNS (attempts INT PATH '$.attempts')) AS ft WHERE ft.attempts = 1), 0)) AS first_try_count`
export const toRec = (r: any): CompletionRec => ({
    id: r.id, questSetId: r.quest_set_id, day: r.day, questCount: Number(r.quest_count), hintFree: Number(r.hint_free_count), solutionFree: Number(r.solution_free_count),
    terminalCount: Number(r.terminal_count ?? 0), choiceCount: Number(r.choice_count ?? 0), firstTry: Number(r.first_try_count ?? 0),
    categoryWeight: Number(r.category_weight ?? 1), advanced: Boolean(Number(r.is_advanced ?? 0)), questions: toQuestions(r.question_stats),
})
// 문제별 내역 (문자열 또는 이미 풀린 JSON). 없거나 비면 undefined: 유형 수로 계산한다. 옛 기록에서 유형을 모르면(문제가 지워짐) 빈칸·순서로 본다
const toQuestions = (v: unknown): QuestionStat[] | undefined => {
    const list = typeof v === 'string' ? JSON.parse(v) : v
    if (!Array.isArray(list) || list.length === 0) return undefined
    return list.map((q: any) => ({ kind: String(q.k ?? ''), wrong: Number(q.w) === 1, selfSolved: Number(q.s) === 1, strict: Number(q.x) === 1 }))
}

/** 이 세트를 지금 문제 수로 퍼펙트로 다시 끝낼 때 늘어나는 XP (복습·퍼펙트만, 날마다 다른 연속·하루 보너스는 뺀다).
 *  규칙을 따로 적지 않고 xpGains 에 가상의 완료를 넣어 계산한다. pastCount: 지난 완료 수, perfectBefore: 퍼펙트로 끝낸 적이 있나 */
export function perfectRetryGain(pastCount: number, perfectBefore: boolean, questCount: number): number {
    if (pastCount <= 0) return 0
    const done = (id: number, perfect: boolean): CompletionRec => ({ id, questSetId: 1, day: '2000-01-01', questCount, hintFree: perfect ? questCount : 0, solutionFree: perfect ? questCount : 0 })
    const past = Array.from({ length: pastCount }, (_, i) => done(i + 1, perfectBefore && i === 0))
    const last = xpGains([...past, done(pastCount + 1, true)]).at(-1)!
    return last.parts.filter((p) => p.key === 'review' || p.key === 'perfect').reduce((sum, p) => sum + p.xp, 0)
}

/** 누적 XP */
export function xpOf(recs: CompletionRec[]): number {
    return xpGains(recs).reduce((sum, g) => sum + g.total, 0)
}

/** 최근 7일(오늘 포함)에 끝낸 세트들이 그 시점에 늘린 XP 의 합. recs 는 한 사람의 전체 완료 기록 (id 오름차순). */
export function weeklyXp(recs: CompletionRec[], today: string): number {
    const start = toDay(toUtc(today) - 6 * DAY_MS)
    const gains = xpGains(recs)
    return recs.reduce((total, r, i) => (r.day < start || r.day > today ? total : total + gains[i]!.total), 0)
}

export interface WeeklyEntry { userId: number; userName: string; xp: number }
export interface WeeklyLeaderboard { entries: WeeklyEntry[]; me: { xp: number; rank: number | null } }

/** 회원마다 최근 7일(today 포함) XP. 랭킹의 이번 주 XP 와 명예의 전당 열공상·MVP 가 같은 값을 쓴다 (2026-12-03) */
export async function weeklyXpByUser(today: string): Promise<Map<number, number>> {
    const [rows] = await db.query(`
        SELECT c.user_id, ${recColumns('c')}
        FROM set_completion c JOIN user u ON u.id = c.user_id WHERE ${rankedLearner('u')} ORDER BY c.id`) as any[]
    const byUser = new Map<number, CompletionRec[]>()
    for (const r of rows as any[]) {
        const list = byUser.get(r.user_id) ?? []
        list.push(toRec(r))
        byUser.set(r.user_id, list)
    }
    return new Map([...byUser].map(([id, recs]) => [id, weeklyXp(recs, today)]))
}

export async function getWeeklyLeaderboard(userId: number): Promise<WeeklyLeaderboard> {
    const [members] = await db.query(`SELECT id, name FROM user WHERE ${rankedLearner('user')}`) as any[]
    const [todayRows] = await db.query(`SELECT ${KST_TODAY} AS today`) as any[]
    const xpByUser = await weeklyXpByUser((todayRows as any[])[0].today as string)
    const all = (members as any[])
        .map((m) => ({ userId: m.id as number, userName: m.name as string, xp: xpByUser.get(m.id) ?? 0 }))
        .filter((e) => e.xp > 0)
        .sort((a, b) => b.xp - a.xp || a.userName.localeCompare(b.userName))
    const entries = all.slice(0, TOP)
    const myIndex = entries.findIndex((e) => e.userId === userId)
    return { entries, me: { xp: all.find((e) => e.userId === userId)?.xp ?? 0, rank: myIndex >= 0 ? myIndex + 1 : null } }
}
