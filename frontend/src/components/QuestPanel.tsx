import { useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import type { Quest } from '../types'
import { gradeQuest, answerChoice, revealAnswer, fetchAid, finishSet, GradeRequestError, saveCode, type CodeTest } from '../api/quest'
import { codeRunErrorMessage } from '../codeRunError'
import { editInsertText, solutionSteps, type EditLine } from '../solutionSteps'
import { useQuestTimer, formatClock, formatDuration } from './useQuestTimer'
import { useCountdown } from './useCountdown'
import type { QuestRecord } from './SetComplete'
import { ConfirmModal } from './ConfirmModal'
import { Snowfall } from './Snowfall'
import { enableSound, markSoundAsked, playFail, playGentle, playHint, playSuccess, playTick, soundAsked, soundEnabled } from '../sound'
import { gradeMilestones, STEP_SIZE } from './milestones'
import { questSteps, stepLabel, type StepState } from './questSteps'
import { FillQuestion, OrderQuestion } from './PickQuestions'
import type { GradeOrigin } from '../gradeOrigin'
import { RichText } from './RichText'
import { FunctionTask } from './FunctionTask'
import { GradeResults } from './TestResults'

// 설명 속 "완료 조건:" 문장은 본문과 떼어 박스로 보여 준다 (무엇을 하면 끝인지 한눈에 보이게)
const DONE_MARK = /완료 조건[:：]\s*/
// prominent: 퀴즈(보기 고르기)에서는 문항이 제목보다 먼저 눈에 띄게 크게 보인다.
function Description({ text, prominent = false }: { text: string; prominent?: boolean }) {
    const m = DONE_MARK.exec(text)
    const body = m ? text.slice(0, m.index).trimEnd() : text
    const done = m ? text.slice(m.index + m[0].length).trim() : ''
    return (
        <>
            {body && <p className={`font-sans text-on-surface break-words whitespace-pre-wrap ${prominent ? 'text-headline-md leading-8' : 'text-body-lg leading-7'}`}><RichText text={body} /></p>}
            {done && (
                <div className={`${body ? 'mt-3 ' : ''}rounded-lg border border-success/40 bg-success/10 px-3 py-2.5`}>
                    <span className="font-sans text-label-caps text-success flex items-center gap-1.5 mb-1"><span className="material-symbols-outlined text-[16px]">flag</span>완료 조건</span>
                    <p className="font-sans text-body-md text-on-surface leading-6 break-words whitespace-pre-wrap"><RichText text={done} /></p>
                </div>
            )}
        </>
    )
}

// 정답을 맞혔을 때 박스 위에서 한 번 떨어지는 색종이 (고정된 값이라 다시 그려도 모양이 바뀌지 않는다)
// 코드 편집기 문제에서 채점 전 저장이 실패했을 때 (안내 문구를 예시 실행과 같게 쓴다)
class CodeSaveError extends Error {
    cause: unknown
    constructor(cause: unknown) { super('code save failed'); this.cause = cause }
}

const CONFETTI_COLORS = ['bg-success', 'bg-primary', 'bg-info', 'bg-on-surface']
function Confetti() {
    return (
        <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
            {Array.from({ length: 22 }, (_, i) => (
                <span
                    key={i}
                    className={`fx-confetti-piece ${CONFETTI_COLORS[i % CONFETTI_COLORS.length]}`}
                    style={{ '--x': `${(i * 37 + 7) % 96}%`, '--d': `${(i % 7) * 0.07}s`, '--r': `${(i * 53) % 180}deg` } as React.CSSProperties}
                />
            ))}
        </div>
    )
}

interface Props {
    quest: Quest
    setId: number | null
    containerId: string
    sessionId: string
    total: number
    index: number
    completedIndices: Set<number>
    onPrev: () => void
    onNext: () => void
    onFinish: () => void
    onReset: () => void
    // origin: 채점을 요청한 세트·세션. 응답이 늦게 와도 받는 쪽이 지금 세트·세션과 대조한다 (gradeOrigin.ts)
    onComplete: (index: number, record: QuestRecord, origin: GradeOrigin) => void
    // 시간 제한 세트(시험형): 서버가 알려 준 제한과 마감 시각. 없으면 일반 세트. 마감되면 onExpire 를 부른다.
    run?: { limitSec: number; deadlineMs: number } | null
    onExpire?: () => void
    over?: boolean // 시험이 끝났는지(마감·마치기). 끝난 뒤에는 문제를 다시 열어 풀이를 본다 (docs/specs/spec_coding_interview.md)
    onFinishExam?: () => Promise<void> // 시험을 일찍 마친다. 실패하면 던진다
    hidden?: boolean // 터미널 전체보기로 이 패널이 가려져 있는지 (가려진 동안에는 효과음 안내를 본 것으로 치지 않는다)
    combo?: number // 이 문제 전까지 한 번에 맞힌 연속 수 (위 막대의 콤보와 같은 값)
    onTour?: () => void // 문제 화면 둘러보기를 다시 연다
    gradeRequest?: number // 휴대폰 터미널 쪽의 채점하기: 값이 바뀌면 채점을 시작한다 (docs/specs/spec_mobile_quest_layout.md)
    leftIndices?: Set<number> // 한 번 열었다가 풀지 않고 떠난 문제들 (진행 칸에 "건너뜀"으로 보인다)
    onJump?: (index: number) => void // 진행 칸을 눌러 그 문제로 바로 간다
    // 함수 문제(코드 편집기, docs/specs/spec_code_editor_quests.md): 채점 전에 저장할 편집기 글, 채점 결과를 그릴 편집기 아래 칸, 채점 중인지 알림
    getCode?: () => string
    saveFiles?: () => Promise<string | null> // 파일 편집기 문제: 채점 전에 저장한다. 실패하면 이유
    resultSlot?: HTMLElement | null
    onGrading?: (busy: boolean) => void
    paneControl?: ReactNode // 머리 줄 오른쪽 끝에 둘 단추 (전체보기)
}

// 진행 칸 상태별 모양. 색만으로 구분하지 않게 ✓·링·테두리를 함께 쓴다
const STEP_STYLE: Record<StepState, string> = {
    done: 'bg-success text-white hover:brightness-110',
    current: 'bg-info text-white ring-2 ring-info/50 ring-offset-2 ring-offset-surface cursor-default',
    currentDone: 'bg-success text-white ring-2 ring-info ring-offset-2 ring-offset-surface cursor-default',
    skipped: 'border-2 border-warning bg-warning/10 text-warning hover:bg-warning/20',
    todo: 'bg-surface-container-highest text-on-surface-variant hover:text-on-surface',
}

// terminal: 실습 채점인지(터미널이 있는지). 퀴즈에는 터미널·환경 초기화가 없어 안내가 다르다
function gradeErrorMessage(err: unknown, terminal: boolean): string {
    const status = err instanceof GradeRequestError ? err.status : null
    if (status === 401) return '로그인 시간이 지났어요. 다시 로그인한 뒤 이 세트를 열면 저장된 문제 다음부터 이어 갈 수 있어요.'
    if (status === 403) return terminal
        ? '터미널 연결이 끊긴 것 같아요. 터미널 아래 "다시 연결" 을 누른 뒤 다시 확인해 볼까요?'
        : '이 세트를 지금은 풀 수 없어요. 홈에서 세트를 다시 열어 주세요.'
    if (status === 404) return '이 문제를 찾지 못했어요. 세트를 다시 열어 주세요.'
    return '확인하는 중에 문제가 생겼어요. 잠시 뒤 다시 눌러 주세요. 답은 그대로 남아 있어요.'
}

// 문제 형식별 조작 도움말 (처음 만날 때 한 번). 실제 조작 방법과 같게 쓴다 (PickQuestions.tsx)
const TYPE_TIPS: Record<string, string> = {
    terminal: '오른쪽 터미널(휴대폰은 위의 터미널 탭)에 명령을 직접 치고, 다 했으면 채점하기 버튼을 눌러요.',
    choice: '알맞은 보기 하나를 고르고 정답 확인을 눌러요. 틀리면 그 보기가 지워지니 다시 골라 보세요.',
    order: '아래 카드를 순서대로 누르면 차례로 놓여요. 놓은 카드는 화살표로 자리를 바꿀 수 있어요.',
    fill: '아래 칩을 누르면 빈칸이 차례로 채워져요. 채운 빈칸을 누르면 다시 비워져요.',
}

// 틀렸을 때의 첫 줄. 탓하지 않고 다시 해 볼 마음이 들게 공감하는 말로 쓰고, 틀린 횟수에 따라 돌아가며 보여 준다.
const FAIL_LINES = ['아깝네요, 거의 다 왔어요', '괜찮아요, 여기서 많이들 헷갈려요', '한 번만 더 해 볼까요?', '천천히 다시 살펴봐요']
// 맞혔을 때의 한마디. 한 번에 맞혔는지, 여러 번 끝에 맞혔는지, 힌트·풀이의 도움을 받았는지에 맞춰 다르게 칭찬한다
function successLine(attempts: number, helped: boolean, questIndex: number): string {
    if (helped) return ['힌트를 활용해서 끝까지 풀었어요', '풀이를 따라 하며 끝까지 해냈어요. 이렇게 익히는 거예요'][questIndex % 2]!
    if (attempts > 1) return ['포기하지 않고 해냈어요!', '여러 번 해 본 만큼 오래 기억에 남아요'][questIndex % 2]!
    return ['한 번에 해냈어요! 멋져요', '깔끔해요! 이제 손에 익었어요', '바로 맞혔네요, 감이 좋아요'][questIndex % 3]!
}

export function QuestPanel({ quest, setId, containerId, sessionId, total, index, completedIndices, onPrev, onNext, onFinish, onReset, onComplete, run = null, onExpire, over = false, onFinishExam, combo = 0, onTour, hidden = false, gradeRequest = 0, leftIndices, onJump, getCode, saveFiles, resultSlot, onGrading, paneControl }: Props) {
    const timer = useQuestTimer(sessionId, quest.id)
    const left = useCountdown(run ? run.deadlineMs : null)
    const exam = run !== null || quest.timed === true // 시작 응답 전에도 서버가 붙인 표시로 시험형을 안다
    useEffect(() => { if (exam && left === 0 && !over) onExpire?.() }, [exam, left, over, onExpire])
    // 시험형 마지막 10초는 1초마다 조용히 째깍
    useEffect(() => { if (exam && run && !over && left !== null && left > 0 && left <= 10) playTick(run.deadlineMs, left) }, [exam, run, over, left])
    // 다른 문제로 넘어간 뒤 늦게 온 채점 응답은 소리를 내지 않는다 (이 화면은 문제마다 새로 만들어진다)
    const alive = useRef(true)
    useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])
    const [finalSeconds, setFinalSeconds] = useState<number | null>(null)
    // 틀린 횟수는 이 세션·문제로 기억한다 (문제를 떠났다 와도 단계별 권유가 이어지게)
    const failKey = `etude.failed.${sessionId}.${quest.id}`
    const [failedAttempts, setFailedAttemptsState] = useState(() => { try { return Number(sessionStorage.getItem(failKey) ?? 0) || 0 } catch { return 0 } })
    const setFailedAttempts = (f: (n: number) => number) => setFailedAttemptsState((n) => { const v = f(n); try { sessionStorage.setItem(failKey, String(v)) } catch { /* 이번 화면에서만 센다 */ } return v })
    // 힌트·풀이 글은 누를 때 서버에서 받는다 (서버가 그때 사용을 기록한다, docs/specs/spec_anti_cheat.md). 받은 글은 이 세션·문제로 기억한다
    const aidKey = (kind: 'hint' | 'solution') => `etude.aid.${sessionId}.${quest.id}.${kind}`
    const [aidText, setAidText] = useState<{ hint?: string; solution?: string }>(() => {
        const read = (kind: 'hint' | 'solution') => { try { return sessionStorage.getItem(aidKey(kind)) ?? undefined } catch { return undefined } }
        return { hint: read('hint'), solution: read('solution') }
    })
    const [aidError, setAidError] = useState<string | null>(null)
    const loadAid = async (kind: 'hint' | 'solution') => {
        if (aidText[kind] !== undefined) return
        setAidError(null)
        if (setId === null) { setAidError('불러오지 못했어요. 잠시 후 다시 해 보세요.'); return }
        try {
            // 화면의 시계가 먼저 끝나도 서버는 몇 초 여유를 둔다. 풀이를 열기 전에 끝냈다고 알려 바로 받게 한다
            if (kind === 'solution' && over) await finishSet(setId, sessionId)
            const text = await fetchAid(setId, { questId: quest.id, sessionId, kind })
            try { sessionStorage.setItem(aidKey(kind), text) } catch { /* 다시 열면 한 번 더 받는다 */ }
            if (alive.current) setAidText((prev) => ({ ...prev, [kind]: text }))
        } catch (err) {
            if (alive.current) setAidError(err instanceof Error ? err.message : '불러오지 못했어요. 잠시 후 다시 해 보세요.')
        }
    }
    const [hintUsed, setHintUsed] = useState(() => aidText.hint !== undefined || (() => { try { return sessionStorage.getItem(`etude.revealed.${sessionId}.${quest.id}`) !== null } catch { return false } })())
    // 풀이를 본 사실은 이 세션·문제로 브라우저에 기억한다 (문제를 떠났다 와도 풀이 사용으로 기록)
    const solutionKey = `etude.solutionUsed.${sessionId}.${quest.id}`
    const [solutionUsed, setSolutionUsed] = useState(() => { try { return sessionStorage.getItem(solutionKey) === '1' } catch { return false } })
    // 문제 / 힌트 / 풀이를 탭으로 나눈다. 힌트·풀이는 탭을 여는 순간 사용으로 기록한다 (풀이는 처음 열 때 한 번 확인).
    const [tab, setTab] = useState<'task' | 'hint' | 'solution'>('task')
    const [solutionConfirmOpen, setSolutionConfirmOpen] = useState(false)
    const hasHint = quest.has_hint === true

    const openTab = (next: 'task' | 'hint' | 'solution') => {
        if (next === 'hint' && hasHint) { setHintUsed(true); void loadAid('hint'); if (tab !== 'hint') playHint() }
        if (next === 'solution' && !solutionUsed && over) { confirmSolution(); return } // 끝난 시험의 풀이는 묻지 않고 연다
        if (next === 'solution' && !solutionUsed) { setSolutionConfirmOpen(true); return }
        if (next === 'solution') void loadAid('solution') // 이미 본 풀이를 받지 못했으면 다시 받는다 (받은 글이 있으면 바로 끝)
        setTab(next)
    }
    const confirmSolution = () => {
        setSolutionUsed(true)
        void loadAid('solution')
        try { sessionStorage.setItem(solutionKey, '1') } catch { /* 화면 표시만 잊는다 (기록은 서버가 한다) */ }
        setSolutionConfirmOpen(false)
        setTab('solution')
    }

    // 객관식 상태: 고른 번호, 이미 틀린 번호(다시 고를 수 없게), 정답을 맞힌 뒤에 받는 해설
    const isChoice = quest.kind === 'choice'
    const isOrder = quest.kind === 'order'
    const isFill = quest.kind === 'fill'
    // 처음 만나는 문제 형식이면 조작 방법을 한 줄로 알려 준다. 형식마다 한 번만, 닫으면 다시 보이지 않는다
    const isCode = Boolean(quest.editor) // 함수 문제: 문제만 왼쪽에, 실행·제출·결과는 편집기 아래에
    const tipKind = isCode ? 'code' : quest.kind // 함수 문제에는 도움말 줄을 두지 않는다
    const tipKey = `etude.typeTip.${tipKind}`
    const [typeTipSeen, setTypeTipSeen] = useState(() => { try { return localStorage.getItem(tipKey) === '1' } catch { return true } })
    const typeTip = typeTipSeen ? null : TYPE_TIPS[tipKind] ?? null
    const dismissTypeTip = () => { setTypeTipSeen(true); try { localStorage.setItem(tipKey, '1') } catch { /* 다음에 한 번 더 보일 수 있다 */ } }
    // 처음 보인 순간 본 것으로 적는다 (이번에는 그대로 보이고, 닫지 않아도 다음 문제부터는 안 보인다)
    useEffect(() => { if (typeTip) { try { localStorage.setItem(tipKey, '1') } catch { /* 다음에 한 번 더 보일 수 있다 */ } } }, [typeTip, tipKey])
    const isPick = quest.kind !== 'terminal' // 컨테이너 없이 보기에서 답을 고르는 형식 (객관식·순서 맞추기·빈칸 채우기)
    const blankCount = isFill ? new Set(quest.template?.match(/\{\d+\}/g) ?? []).size : 0
    // 순서 맞추기: 놓은 카드 번호(놓은 순서), 빈칸 채우기: 빈칸마다 고른 칩 번호. 바꾸면 이전 채점 결과는 지운다.
    const [picks, setPicks] = useState<Array<number | null>>(() => {
        try { const v = sessionStorage.getItem(`etude.revealed.${sessionId}.${quest.id}`); if (v) return JSON.parse(v).answer } catch { /* 처음부터 */ }
        return isFill ? Array(blankCount).fill(null) : []
    })
    const [pickResults, setPickResults] = useState<boolean[] | null>(null)
    const changePicks = (next: Array<number | null>) => { setPicks(next); setPickResults(null); if (result === false) setResult(null) }
    const pickReady = isOrder ? picks.length === (quest.choices?.length ?? 0) : isFill ? picks.length > 0 && picks.every((p) => p !== null) : false
    const [selected, setSelected] = useState<number | null>(null)
    const [wrongChoices, setWrongChoices] = useState<Set<number>>(new Set())
    const [explanation, setExplanation] = useState<string | null>(null)
    // 순서·빈칸 정답 보기: 2번 틀리면 정답을 칸에 채우고 해설을 보여 준다 (docs/specs/spec_question_types.md)
    // 정답을 본 사실은 이 세션·문제로 브라우저에 기억한다 (문제를 떠났다 와도 힌트 사용으로 보내고 정답·해설을 다시 보여 준다)
    const revealKey = `etude.revealed.${sessionId}.${quest.id}`
    const [revealed, setRevealed] = useState<{ answer: number[]; explanation: string | null } | null>(() => {
        try { const v = sessionStorage.getItem(revealKey); return v ? JSON.parse(v) : null } catch { return null }
    })
    const [revealError, setRevealError] = useState<string | null>(null)
    const [revealing, setRevealing] = useState(false)
    const showAnswer = async () => {
        if (setId === null || loading || revealing) return // 채점과 정답 보기를 동시에 하지 않는다
        setRevealError(null)
        setRevealing(true)
        try {
            const data = await revealAnswer(setId, { questId: quest.id, sessionId })
            try { sessionStorage.setItem(revealKey, JSON.stringify(data)) } catch { /* 기억하지 못해도 이번에는 보인다 */ }
            setHintUsed(true) // 정답을 보고 맞히면 힌트를 쓴 것으로 기록한다 (완벽 보너스만 빠진다)
            changePicks(data.answer)
            setRevealed(data)
        } catch (err) {
            setRevealError(err instanceof Error ? err.message : '정답을 불러오지 못했어요.')
        } finally {
            setRevealing(false)
        }
    }
    // 실습을 맞힌 뒤 모범 풀이 펼쳐 보기 (이미 맞혀서 기록에는 영향이 없다)
    const [modelOpen, setModelOpen] = useState(false)
    // 처음 정답을 맞혔을 때 효과음을 켜 볼지 한 번만 묻는다 (기본은 꺼짐)
    const [soundOffer, setSoundOffer] = useState(false)
    const offerSoundOnce = () => { if (alive.current && !soundEnabled() && !soundAsked()) setSoundOffer(true) }
    useEffect(() => { if (soundOffer && !hidden) markSoundAsked() }, [soundOffer, hidden]) // 실제로 보인 순간 물어본 것으로 친다 (가려져 있었다면 다시 보일 때)
    const [result, setResult] = useState<boolean | null>(null)
    // 시험형은 맞힌 문제이거나 시험이 끝난 뒤에만 풀이가 있다 (docs/specs/spec_coding_interview.md)
    const hasSolution = exam ? quest.kind === 'terminal' && (over || result === true || completedIndices.has(index)) : quest.has_solution === true
    // 정답과 함께 알릴 단계 완료·연속 정답 (없으면 null)
    const [milestone, setMilestone] = useState<{ stepDone: number | null; combo: number | null } | null>(null)
    const celebrate = (attempts: number) => {
        // 이미 푼 함수 문제를 다시 제출한 것은 연속 정답으로 치지 않는다
        if (isCode && completedIndices.has(index)) { setMilestone(null); if (alive.current) playSuccess(0, false); return }
        const m = gradeMilestones({ index, total, completedBefore: completedIndices, attempts, comboBefore: combo })
        setMilestone(m)
        if (alive.current) playSuccess(attempts === 1 ? combo + 1 : 0, m.stepDone !== null || m.combo !== null)
    }
    // 오답: 세 번째부터는 괜찮다는 부드러운 소리 (힌트를 권하는 안내가 함께 보인다)
    const missed = () => { if (alive.current) { if (failedAttempts + 1 >= 3) playGentle(); else playFail() } }
    const [loading, setLoading] = useState(false)
    const [gradeError, setGradeError] = useState<string | null>(null)
    // 조건별 채점 결과 (조건 목록이 있는 문제만). 아직 채점하지 않았으면 null, 있으면 조건 순서대로 통과 여부
    const [checkResults, setCheckResults] = useState<boolean[] | null>(null)
    // 채점 결과가 나오면 결과 칸을 화면 안으로 가져온다 (고정 줄에서 채점하면 결과가 스크롤 아래에 있을 수 있다)
    const resultRef = useRef<HTMLDivElement>(null)
    useEffect(() => {
        if (result === null && !gradeError) return
        resultRef.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' })
    }, [result, gradeError, failedAttempts])
    const [tests, setTests] = useState<CodeTest[] | null>(null) // 함수 문제의 테스트별 결과
    const checkLabels = !isPick && !isCode ? quest.check_labels : null
    const [resetConfirmOpen, setResetConfirmOpen] = useState(false)
    const [finishConfirmOpen, setFinishConfirmOpen] = useState(false)
    const [finishError, setFinishError] = useState<string | null>(null)
    const ns = containerId ? `quest-${containerId.slice(0, 8)}` : '$NS'
    const resolve = (text: string) => text.replace(/\$NS/g, ns)
    const allDone = completedIndices.size >= total
    const steps = Math.ceil(total / STEP_SIZE) // 문제가 많은 세트는 10문제씩 단계로 나눠 보여 준다 (진행 막대의 간격, 단계 표시)
    const stepStates = questSteps({ total, index, completed: completedIndices, left: leftIndices ?? new Set() })
    // 칸이 화면보다 많으면(휴대폰, 긴 세트) 지금 문제 칸이 보이게 가로로 맞춘다
    const stepsRef = useRef<HTMLElement>(null)
    useEffect(() => {
        const nav = stepsRef.current
        const cur = nav?.querySelector<HTMLElement>('[data-current]')
        if (!nav || !cur || nav.scrollWidth <= nav.clientWidth) return
        nav.scrollLeft = cur.offsetLeft - nav.clientWidth / 2 + cur.offsetWidth / 2
    }, [index])

    const grade = async () => {
        const origin: GradeOrigin = { setId, sessionId }
        if (!isCode) setTab('task') // 힌트·풀이 탭에서 채점해도 결과가 보이게 문제 탭으로 돌아온다 (함수 문제의 결과는 편집기 아래에 있다)
        setLoading(true)
        onGrading?.(true)
        setGradeError(null)
        try {
            if (isPick) {
                if (setId === null || (isChoice && selected === null) || (!isChoice && !pickReady)) return
                const data = await answerChoice(setId, { questId: quest.id, sessionId, ...(isChoice ? { choiceIndex: selected! } : { answer: picks as number[] }), elapsedSec: timer.getSeconds(), hintUsed })
                setResult(data.passed)
                setPickResults(data.results ?? null)
                if (data.passed) celebrate(failedAttempts + 1); else missed()
                if (data.passed) {
                    offerSoundOnce()
                    setExplanation(data.explanation ?? null)
                    const seconds = timer.finish()
                    setFinalSeconds(seconds)
                    onComplete(index, { seconds, hintUsed, solutionUsed: false, attempts: failedAttempts + 1 }, origin)
                } else {
                    if (isChoice) {
                        setWrongChoices((prev) => new Set(prev).add(selected!))
                        setSelected(null)
                    }
                    setFailedAttempts((n) => n + 1)
                }
                return
            }
            // 파일 편집기 문제도 저장하지 않은 글을 먼저 저장한다
            const fileError = await saveFiles?.() ?? null
            if (fileError) { setResult(null); setCheckResults(null); setGradeError(fileError); return }
            // 코드 편집기 문제는 편집기 글을 먼저 실습 환경에 저장한다. 저장이 안 되면 채점하지 않는다 (옛 파일로 채점되지 않게)
            if (quest.editor) {
                if (!getCode) throw new CodeSaveError(new Error('편집기 글을 읽을 수 없음'))
                try { await saveCode(containerId, quest.id, sessionId, getCode(), false) } catch (e) { throw new CodeSaveError(e) }
            }
            const data = await gradeQuest(containerId, quest.id, sessionId, timer.getSeconds(), hintUsed, solutionUsed)
            setResult(data.passed)
            setTests(Array.isArray(data.tests) ? data.tests : null)
            setCheckResults(Array.isArray(data.checks) ? data.checks.map((c: { passed: boolean }) => c.passed) : null)
            if (data.passed) celebrate(failedAttempts + 1); else missed()
            if (data.passed) {
                offerSoundOnce()
                const seconds = timer.finish()
                setFinalSeconds(seconds)
                onComplete(index, { seconds, hintUsed, solutionUsed, attempts: failedAttempts + 1 }, origin)
            } else {
                setFailedAttempts((n) => n + 1)
            }
        } catch (err) {
            setResult(null)
            const cause = err instanceof CodeSaveError ? err.cause : err
            if (cause instanceof GradeRequestError && cause.expired) { if (over) setGradeError('시험이 끝나 제출할 수 없어요. 다시 풀려면 세트를 새로 열어 주세요.'); else onExpire?.(); return }
            setGradeError(err instanceof CodeSaveError ? codeRunErrorMessage(err.cause) : gradeErrorMessage(err, quest.kind === 'terminal'))
        } finally {
            setLoading(false)
            onGrading?.(false)
            if (!isCode) setTab('task') // 채점 중에 탭을 바꿨어도 결과가 보이게
        }
    }

    function handleReset() {
        setResetConfirmOpen(false)
        onReset()
    }

    function handleNext() {
        onNext()
        setResult(null)
    }

    // 실습은 터미널이 연결되기 전에는 채점할 수 없다 (누르면 오류만 난다)
    const waitingTerminal = quest.kind === 'terminal' && !containerId
    const gradeDisabled = loading || revealing || (result === true && !isCode) || waitingTerminal || (isChoice && selected === null) || (!isChoice && isPick && !pickReady)
    // 패널이 새로 그려질 때(문제가 바뀔 때)의 값은 요청으로 치지 않는다
    const seenGradeRequest = useRef(gradeRequest)
    useEffect(() => {
        if (gradeRequest === seenGradeRequest.current) return
        seenGradeRequest.current = gradeRequest
        // 바깥(휴대폰 터미널 쪽) 버튼의 요청을 받아 한 번만 채점한다
        // eslint-disable-next-line react-hooks/set-state-in-effect
        if (!gradeDisabled) void grade()
    }, [gradeRequest]) // eslint-disable-line react-hooks/exhaustive-deps
    const gradeButton = (
        <button
            data-tour="grade"
            onClick={grade}
            disabled={gradeDisabled}
            className="w-full py-3 rounded-lg bg-info text-white font-sans text-label-caps hover:brightness-110 active:scale-[0.98] transition-all disabled:opacity-50 flex items-center justify-center gap-2"
        >
            <span className="material-symbols-outlined text-[16px]">check_circle</span>
            {loading ? '채점 중...' : waitingTerminal ? '터미널이 연결되면 채점할 수 있어요' : isOrder && !pickReady ? `카드를 모두 놓아 주세요 (${picks.length}/${quest.choices?.length ?? 0})` : isFill && !pickReady ? `빈칸을 모두 채워 주세요 (${picks.filter((p) => p !== null).length}/${picks.length})` : isChoice && selected === null ? '보기를 골라 주세요' : isPick ? '정답 확인' : '채점하기'}
        </button>
    )
    const prevButton = (
        <button onClick={onPrev} disabled={index === 0} className="flex items-center gap-1 font-sans text-label-caps text-info hover:underline disabled:opacity-30 disabled:no-underline disabled:cursor-default whitespace-nowrap">
            <span className="material-symbols-outlined text-[18px]">arrow_back</span>이전
        </button>
    )
    const nextButton = (
        <button
            onClick={handleNext}
            disabled={index === total - 1}
            className={`flex items-center gap-1 font-sans text-label-caps transition-colors whitespace-nowrap disabled:opacity-30 disabled:cursor-default ${completedIndices.has(index) ? 'rounded-lg bg-success px-4 py-1.5 font-bold text-on-primary hover:brightness-110' : 'text-info hover:underline'}`}
        >
            {completedIndices.has(index) ? '다음' : '건너뛰기'}<span className="material-symbols-outlined text-[18px]">arrow_forward</span>
        </button>
    )
    // 문제 이동: 풀기 전에는 "건너뛰기", 푼 뒤에는 초록 "다음"
    const navRow = <nav aria-label="문제 이동" className="flex items-center justify-between pt-1">{prevButton}{nextButton}</nav>

    // 퀴즈 키보드 조작: 1~9·A~H 로 보기 고르기, Enter 로 확인(맞힌 뒤에는 다음 문제). 입력 칸이나 열린 창이 있으면 손대지 않는다
    useEffect(() => {
        if (!isPick || tab !== 'task') return
        const onKey = (e: KeyboardEvent) => {
            if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
            const t = e.target as HTMLElement | null
            if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return
            if (document.querySelector('[role="dialog"]')) return
            if (e.key === 'Enter') {
                // 버튼·탭·링크에 초점이 있으면 그 버튼의 Enter 를 그대로 둔다
                if (t && t.closest('button, a, [role="tab"], [role="radio"]') && !(t.getAttribute('role') === 'radio')) return
                // 초점을 둔 보기가 아직 고른 보기가 아니면 Enter 는 그 보기를 고른다(다른 답이 채점되지 않게)
                const focusedChoice = t?.getAttribute('role') === 'radio' ? Number(t.dataset.choice) : NaN
                if (!Number.isNaN(focusedChoice) && focusedChoice !== selected && result !== true) { e.preventDefault(); if (!wrongChoices.has(focusedChoice)) setSelected(focusedChoice); return }
                if (result === true) { if (index < total - 1) { e.preventDefault(); handleNext() } return }
                if (!gradeDisabled) { e.preventDefault(); void grade() }
                return
            }
            if (!isChoice || result === true || loading || !quest.choices) return
            const n = /^[1-9]$/.test(e.key) ? Number(e.key) - 1 : /^[a-h]$/i.test(e.key) ? e.key.toLowerCase().charCodeAt(0) - 97 : -1
            if (n >= 0 && n < quest.choices.length && !wrongChoices.has(n)) { e.preventDefault(); setSelected(n); document.querySelector<HTMLElement>(`[data-choice="${n}"]`)?.focus() }
        }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    })

    // 채점 결과. 함수 문제는 편집기 아래 칸(resultSlot)에, 나머지는 문제 아래에 보인다
    const resultBlock = (result !== null || gradeError) && (
        <div ref={resultRef} className="space-y-4">
        {gradeError && (
            <div className="border border-error/30 bg-error/5 p-4 flex items-center gap-3">
                <span className="material-symbols-outlined text-error text-[20px]">error</span>
                <p className="font-sans text-body-md text-error">{gradeError}</p>
            </div>
        )}
        {result === false && !isCode && (
            <div key={`fail-${failedAttempts}`} className="rounded-xl border-2 border-warning/70 bg-warning/10 p-4 flex items-center gap-3">
                <span className="material-symbols-outlined text-warning text-[34px] shrink-0" style={{ fontVariationSettings: "'FILL' 1" }}>emoji_objects</span>
                <div>
                    <p className="font-sans text-body-lg font-bold text-warning">{FAIL_LINES[(Math.max(failedAttempts, 1) - 1) % FAIL_LINES.length]}</p>
                    <p className="font-sans text-body-md text-on-surface-variant">
                        {isChoice ? '틀린 선택지는 지워졌어요. 다른 선택지를 골라 보세요.' : isPick ? '빨간 칸을 눌러 바꾸고 다시 확인해 보세요. 초록 칸은 맞았어요.' : checkLabels ? '빨간 표시가 된 조건을 확인하고 다시 시도해 보세요.' : '문제에 적힌 결과가 만들어졌는지 확인하고 한 번 더 시도해 보세요.'}
                        {failedAttempts >= 2 && !hintUsed && !(isPick && !isChoice) && ' 막히면 힌트를 열어 볼 수 있어요.'}
                    </p>
                    {/* 막혀도 결국 풀 수 있게: 실습은 4번 틀리면 풀이를, 순서·빈칸은 2번 틀리면 정답 보기를 권한다 */}
                    {!isPick && !exam && failedAttempts >= 4 && !solutionUsed && hasSolution && (
                        <div className="mt-2 flex flex-wrap items-center gap-2">
                            <p className="font-sans text-body-md text-on-surface">막혀도 괜찮아요. 풀이를 보고 따라 써도 완료로 인정돼요.</p>
                            <button onClick={() => openTab('solution')} className="rounded-md bg-warning/20 px-3 py-1 font-sans text-label-caps font-bold text-warning hover:bg-warning/30">풀이 보기</button>
                        </div>
                    )}
                    {(isOrder || isFill) && !exam && failedAttempts >= 2 && !revealed && (
                        <div className="mt-2 flex flex-wrap items-center gap-2"><p className="font-sans text-body-md text-on-surface">어려우면 정답을 채워 보고, 해설을 함께 읽어 봐요.</p><button onClick={() => { void showAnswer() }} disabled={loading || revealing} className="rounded-md bg-warning/20 px-3 py-1 font-sans text-label-caps font-bold text-warning hover:bg-warning/30 disabled:opacity-40">{revealing ? '불러오는 중...' : '정답 보기'}</button></div>
                    )}
                </div>
            </div>
        )}
        {result === false && isCode && (
            <div key={`code-fail-${failedAttempts}`} className="space-y-2">
                <p className="px-3 font-sans text-body-md text-on-surface">
                    {tests?.length ? <><b>{tests.length}개 중 {tests.filter((t) => t.ok).length}개 통과.</b> 고쳐서 다시 제출해 보세요.</> : '채점을 끝내지 못했어요. 끝나지 않는 반복이 있는지 보고 다시 제출해 보세요.'}
                    {failedAttempts >= 2 && !hintUsed && !exam && ' 막히면 힌트를 열어 볼 수 있어요.'}
                    {failedAttempts >= 4 && !exam && !solutionUsed && hasSolution && <> <button onClick={() => openTab('solution')} className="font-bold text-info hover:underline">풀이 보기</button></>}
                </p>
                {tests && <GradeResults tests={tests} />}
            </div>
        )}
        {result === true && (
            <div className="fx-glow-success relative overflow-hidden rounded-2xl border border-success/30 bg-success/5 p-5">
                <Confetti />
                <div className="relative flex items-center gap-3 mb-3">
                    {/* 정답 표시: 원이 그려지고 체크가 그어진다. 단계 완료·연속 정답이면 빛 고리가 퍼진다 */}
                    <span className="relative inline-flex h-9 w-9 shrink-0 items-center justify-center text-success">
                        {milestone && (milestone.stepDone !== null || milestone.combo !== null) && <span className="fx-burst absolute inset-0 rounded-full" aria-hidden="true" />}
                        <svg viewBox="0 0 36 36" className="fx-pop h-9 w-9" aria-label="정답" role="img">
                            <circle className="fx-draw-ring" cx="18" cy="18" r="16" fill="currentColor" fillOpacity="0.15" stroke="currentColor" strokeWidth="2.5" />
                            <path className="fx-draw-check" d="M10.5 18.5l5 5L26 13" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
                        </svg>
                    </span>
                    <div>
                        <h4 className="font-sans text-body-md font-bold text-success">{successLine(failedAttempts + 1, hintUsed || solutionUsed, index)}</h4>
                        <p className="font-sans text-label-caps text-success/80">
                            {tests ? `테스트 ${tests.length}개 모두 통과` : '정답입니다'}{finalSeconds !== null && ` · 걸린 시간 ${formatDuration(finalSeconds)}`}{hintUsed && ' · 힌트로 해결'}{solutionUsed && ' · 풀이를 보고 해결'}
                        </p>
                    </div>
                </div>
                {milestone && (milestone.stepDone !== null || milestone.combo !== null) && (
                    <div className="relative mb-3 flex flex-wrap gap-2">
                        {milestone.stepDone !== null && (
                            <span className="fx-pop inline-flex items-center gap-1.5 rounded-2xl border border-sky/50 bg-gradient-to-r from-sky/20 to-info/10 px-3 py-1 font-sans text-label-caps font-bold text-sky">
                                🏁 {milestone.stepDone}단계 완료! {Math.min(milestone.stepDone * STEP_SIZE, total) - (milestone.stepDone - 1) * STEP_SIZE}문제를 모두 풀었어요
                            </span>
                        )}
                        {milestone.combo !== null && (
                            <span className="fx-pop inline-flex items-center gap-1.5 rounded-2xl border border-gold/50 bg-gradient-to-r from-gold/20 to-warning/10 px-3 py-1 font-sans text-label-caps font-bold text-gold" style={{ animationDelay: '0.15s' }}>
                                <span className={milestone.combo >= 10 ? 'fx-flame fx-flame-big' : 'fx-flame'} aria-hidden="true">🔥</span>
                                <span className={milestone.combo >= 10 ? 'fx-shine-text' : undefined} title="문제를 연속으로 한 번에 맞혔어요">{milestone.combo} Combo</span>
                            </span>
                        )}
                    </div>
                )}
                {soundOffer && (
                    <div className="relative mb-3 flex flex-wrap items-center gap-3 rounded-lg border border-success/30 bg-surface-container px-3 py-2">
                        <span className="material-symbols-outlined text-gold text-[20px]">volume_up</span>
                        <p className="flex-1 min-w-[12rem] font-sans text-body-md text-on-surface">정답 효과음(띠링!)이 있어요. 켜 볼까요? 위쪽 스피커 버튼으로 언제든 끌 수 있어요.</p>
                        <button onClick={() => { enableSound(); setSoundOffer(false) }} className="rounded-md bg-success text-on-primary px-3 py-1 font-sans text-label-caps font-bold hover:brightness-110">켜기</button>
                        <button onClick={() => { markSoundAsked(); setSoundOffer(false) }} className="rounded-md border border-outline-variant px-3 py-1 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high">괜찮아요</button>
                    </div>
                )}
                {explanation && (
                    <div className="relative mb-4 rounded-xl bg-surface/80 p-4">
                        <div className="font-sans text-label-caps text-success mb-2 flex items-center gap-1.5"><span aria-hidden="true">📖</span>해설</div>
                        <p className="font-sans text-body-md text-on-surface leading-7 break-words whitespace-pre-wrap"><RichText text={resolve(explanation)} /></p>
                    </div>
                )}
                {!isPick && !solutionUsed && hasSolution && (
                    <div className="relative mb-4">
                        <button onClick={() => { if (!modelOpen) void loadAid('solution'); setModelOpen((v) => !v) }} aria-expanded={modelOpen} className="flex items-center gap-1 font-sans text-label-caps text-success hover:underline">
                            <span className="material-symbols-outlined text-[18px]">{modelOpen ? 'expand_less' : 'expand_more'}</span>모범 풀이 보기 (다른 방법과 비교해 보세요)
                        </button>
                        {modelOpen && <div className="mt-2">{aidText.solution !== undefined ? (quest.editor ? <CodeSolution text={aidText.solution} /> : <SolutionSteps text={resolve(aidText.solution)} />) : <AidPending error={aidError} />}</div>}
                    </div>
                )}
                {index < total - 1 && !allDone
                    ? <button onClick={handleNext} className="w-full rounded-lg bg-success text-on-primary py-3 font-sans font-bold hover:brightness-110 transition-all flex items-center justify-center gap-2">
                        다음 퀘스트 <span className="material-symbols-outlined">arrow_forward</span>
                      </button>
                    : <button onClick={onFinish} className="w-full rounded-lg bg-success text-on-primary py-3 font-sans font-bold hover:brightness-110 transition-all flex items-center justify-center gap-2">
                        결과 보기 <span className="material-symbols-outlined">emoji_events</span>
                      </button>
                }
            </div>
        )}
        </div>
    )

    return (
        <div className="dark h-full flex flex-col bg-surface border-r border-outline-variant">
            {/* 머리: 진행 칸 · 시간 한 줄, 그 아래 제목. 같은 정보를 두 번 보이지 않는다 (docs/specs/spec_code_editor_quests.md "화면") */}
            {/* 진행 칸은 번호와 상태를 색과 모양으로 함께 보여 준다 (푼 문제 ✓, 지금 문제는 링, 건너뛴 문제는 주황 테두리). 누르면 그 문제로 간다 */}
            <div className="flex shrink-0 items-center gap-3 px-6 pt-3">
                <nav ref={stepsRef} aria-label="문제 진행" className="relative min-w-0 flex-1 overflow-x-auto py-1 -my-1 px-1 -mx-1">
                    <ol className="flex gap-1.5">
                        {stepStates.map((state, i) => (
                            <li key={i} className={`shrink-0 ${steps > 1 && i > 0 && i % STEP_SIZE === 0 ? 'ml-2' : ''}`}>
                                <button
                                    type="button"
                                    data-step={state}
                                    data-current={i === index || undefined}
                                    aria-current={i === index ? 'step' : undefined}
                                    aria-label={stepLabel(i, state)}
                                    title={stepLabel(i, state)}
                                    onClick={() => { if (i !== index) onJump?.(i) }}
                                    className={`flex h-7 w-7 items-center justify-center rounded-md font-sans text-code-sm font-semibold tabular-nums transition-colors duration-300 ${STEP_STYLE[state]} ${state === 'done' ? 'fx-seg-pop' : ''}`}
                                >
                                    {state === 'done' || state === 'currentDone'
                                        ? <span className="material-symbols-outlined text-[16px] font-bold" aria-hidden="true">check</span>
                                        : i + 1}
                                </button>
                            </li>
                        ))}
                    </ol>
                </nav>
                <div className="flex shrink-0 items-center gap-1">
                    {exam && over ? (
                        <span className="px-1 font-sans text-code-sm text-on-surface-variant">시험 끝</span>
                    ) : run && left !== null ? (() => {
                        const ratio = left / run.limitSec
                        const tone = left <= 60 ? 'border-error/60 bg-error/10 text-error' : ratio <= 0.2 ? 'border-warning/60 bg-warning/10 text-warning' : 'border-sky/40 bg-sky/10 text-on-surface'
                        return (
                            <div title="시험 남은 시간 (세트 전체 기준)" role="timer" aria-label={`남은 시간 ${formatClock(left)}`} className={`flex flex-col gap-1 rounded-lg border px-3 py-1.5 ${tone}`}>
                                <div className="flex items-center gap-2">
                                    <span className={`material-symbols-outlined text-[20px] ${left <= 60 ? 'animate-pulse' : ''}`}>hourglass_top</span>
                                    <span className={`font-mono text-body-lg font-semibold tabular-nums ${left <= 60 ? 'animate-pulse' : ''}`}>{formatClock(left)}</span>
                                </div>
                                <div className="h-1 rounded-full bg-black/30 overflow-hidden"><div className="h-full rounded-full bg-current transition-all duration-300" style={{ width: `${Math.round(ratio * 100)}%` }} /></div>
                            </div>
                        )
                    })() : (
                        <span title="이 문제를 푸는 데 쓴 시간 (탭이 보일 때만 셉니다)" className={`px-1 font-mono text-code-sm tabular-nums ${finalSeconds !== null ? 'text-success' : 'text-on-surface-variant'}`}>{formatClock(finalSeconds ?? timer.seconds)}</span>
                    )}
                    {onTour && <button onClick={onTour} title="화면 둘러보기" aria-label="화면 둘러보기" className="rounded-full p-1 text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface"><span className="material-symbols-outlined text-[18px]">help</span></button>}
                    {paneControl}
                </div>
            </div>
            <div className="px-6 pt-3 pb-1 shrink-0">
                <h1 className={`font-sans ${isPick ? 'truncate text-body-lg font-semibold text-on-surface-variant' : 'text-headline-lg text-on-surface'}`}>{quest.title}</h1>
            </div>

            {/* 탭: 문제 / 힌트 / 풀이 (한 번에 하나만 보여 각 내용이 길어져도 깔끔하다) */}
            <div role="tablist" data-tour="tabs" className="flex flex-wrap gap-1 px-6 border-b border-outline-variant shrink-0">
                {([
                    { id: 'task', label: '문제', icon: 'assignment', show: true },
                    { id: 'hint', label: '힌트', icon: 'lightbulb', show: !exam },
                    { id: 'solution', label: '풀이', icon: 'task_alt', show: !isPick && hasSolution },
                ] as const).filter((t) => t.show).map((t) => (
                    <button
                        key={t.id}
                        role="tab"
                        aria-selected={tab === t.id}
                        onClick={() => openTab(t.id)}
                        className={`flex items-center gap-1.5 px-4 py-2.5 -mb-px border-b-2 font-sans text-label-caps transition-colors ${tab === t.id ? 'border-info text-on-surface' : 'border-transparent text-on-surface-variant hover:text-on-surface'}`}
                    >
                        <span className={`material-symbols-outlined text-[18px] ${t.id === 'hint' && hintUsed ? 'text-gold' : t.id === 'solution' && solutionUsed ? 'text-warning' : ''}`}>{t.icon}</span>
                        {t.label}
                        {t.id === 'hint' && hintUsed && <span className="w-1.5 h-1.5 rounded-full bg-gold" aria-label="힌트 사용함" />}
                        {t.id === 'solution' && solutionUsed && <span className="w-1.5 h-1.5 rounded-full bg-warning" aria-label="풀이 사용함" />}
                    </button>
                ))}
                {exam && over && (
                    <button onClick={onFinish} className="ml-auto self-center rounded-lg px-2 py-1 flex items-center gap-1 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors">
                        <span className="material-symbols-outlined text-[16px]">flag</span>결과로 돌아가기
                    </button>
                )}
                {exam && run !== null && !over && onFinishExam && (
                    <button disabled={loading} onClick={() => { setFinishError(null); setFinishConfirmOpen(true) }} className="disabled:opacity-40 ml-auto self-center rounded-lg px-2 py-1 flex items-center gap-1 font-sans text-label-caps text-on-surface-variant hover:bg-warning/10 hover:text-warning transition-colors">
                        <span className="material-symbols-outlined text-[16px]">flag</span>마치고 풀이 보기
                    </button>
                )}
                {/* 환경 초기화는 시간 표시와 떨어진 곳에 둔다 (잘못 누르면 터미널이 재시작된다) */}
                {!isPick && !isCode && (
                    <button onClick={() => setResetConfirmOpen(true)} title="환경 초기화 (터미널을 처음 상태로)" className="ml-auto self-center rounded-lg px-2 py-1 flex items-center gap-1 font-sans text-label-caps text-on-surface-variant hover:bg-warning/10 hover:text-warning transition-colors">
                        <span className="material-symbols-outlined text-[16px]">restart_alt</span>초기화
                    </button>
                )}
            </div>

            {/* Scrollable Content */}
            {/* 퀴즈는 위에 조금 여백을 둔다 (세로 가운데는 큰 화면에서 위가 너무 비어 보여서 2026-12-01 바꿈) */}
            <div className="relative isolate flex min-h-0 flex-1 flex-col">
            <Snowfall behind />
            <div data-tour="task" className={`flex-1 overflow-y-auto ${isPick ? 'p-6 sm:px-8 sm:pb-8 sm:pt-[min(6vh,3rem)]' : 'p-6'}`}>
                {tab === 'task' && typeTip && (
                    <div className="mb-4 flex items-start gap-2 rounded-lg border border-info/40 bg-info/10 px-3 py-2">
                        <span className="material-symbols-outlined text-[18px] text-info" aria-hidden="true">tips_and_updates</span>
                        <p className="flex-1 font-sans text-body-md text-on-surface">{typeTip}</p>
                        <button onClick={dismissTypeTip} aria-label="도움말 닫기" className="text-on-surface-variant hover:text-on-surface"><span className="material-symbols-outlined text-[18px]">close</span></button>
                    </div>
                )}
                <div className={isPick ? 'space-y-6' : 'space-y-4'}>
                    {tab === 'task' && <>
                    {quest.editor ? <FunctionTask text={quest.description} examples={quest.editor.examples} /> : <div className={isPick ? 'rounded-xl border border-outline-variant border-l-4 border-l-primary bg-surface-container-low px-5 py-5' : 'rounded-xl border border-outline-variant bg-surface-container p-4'}>
                        <Description text={resolve(quest.description)} prominent={isPick} />
                    </div>}

                    {!exam && quest.first_seen && quest.first_seen.length > 0 && (
                        <div className="rounded-xl border border-info/30 bg-info/5 px-4 py-3" aria-label="이번에 처음 나오는 것">
                            <p className="font-sans text-label-caps text-info mb-2">🆕 이번에 처음 나오는 것</p>
                            <ul className="space-y-1.5">
                                {quest.first_seen.map((f) => (
                                    <li key={f.term} className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
                                        <code className="font-mono text-body-md text-on-surface">{f.term}</code>
                                        <span className="font-sans text-body-md text-on-surface-variant">{f.text}</span>
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {isChoice && quest.choices && (
                        <div role="radiogroup" aria-label="선택지" className="space-y-2">
                            {quest.choices.map((choice, i) => {
                                const isWrong = wrongChoices.has(i)
                                const isPicked = selected === i
                                const locked = result === true || loading // 채점 중에는 답을 바꾸지 못하게 잠근다
                                return (
                                    <button
                                        key={i}
                                        role="radio"
                                        data-choice={i}
                                        aria-checked={isPicked}
                                        disabled={isWrong || locked}
                                        onClick={() => setSelected(i)}
                                        className={`w-full flex items-start gap-3 text-left rounded-lg border px-4 py-3.5 transition-colors ${
                                            isPicked ? 'border-primary bg-primary/10'
                                            : isWrong ? 'border-error/40 bg-error/5 opacity-60'
                                            : 'border-outline-variant bg-surface-container hover:border-primary/60 hover:bg-surface-container-high'
                                        } disabled:cursor-default`}
                                    >
                                        <span className={`shrink-0 w-6 h-6 flex items-center justify-center font-sans text-label-caps border ${isPicked ? 'border-primary text-primary' : isWrong ? 'border-error/50 text-error' : 'border-outline-variant text-on-surface-variant'}`}>
                                            {'ABCDEFGH'[i]}
                                        </span>
                                        <span className={`flex-1 font-sans text-body-lg leading-7 break-words whitespace-pre-wrap ${isWrong ? 'line-through text-on-surface-variant' : 'text-on-surface'}`}>
                                            <RichText text={resolve(choice)} />
                                        </span>
                                        {isWrong && <span className="material-symbols-outlined text-[18px] text-error shrink-0">close</span>}
                                    </button>
                                )
                            })}
                        </div>
                    )}

                    {isOrder && quest.choices && (
                        <OrderQuestion cards={quest.choices} seed={quest.id} value={picks as number[]} onChange={changePicks} results={pickResults} locked={result === true || loading} renderText={(t) => <RichText text={resolve(t)} />} />
                    )}
                    {isFill && quest.choices && quest.template && (
                        <FillQuestion template={quest.template} chips={quest.choices} seed={quest.id} value={picks} onChange={changePicks} results={pickResults} locked={result === true || loading} />
                    )}

                    {allDone && result !== true && (
                        <button onClick={onFinish} className="w-full rounded-lg border border-success/50 bg-success/10 text-success py-3 font-sans font-bold hover:bg-success/20 transition-colors flex items-center justify-center gap-2">
                            <span className="material-symbols-outlined text-[20px]">emoji_events</span>모든 퀘스트 완료 · 결과 보기
                        </button>
                    )}

                    {/* 완료 조건 체크리스트: 채점하면 조건마다 통과(초록)/미통과(빨강)가 표시된다 */}
                    {checkLabels && (
                        <div className="rounded-xl border border-outline-variant bg-surface-container p-4">
                            <div className="flex items-center justify-between mb-3">
                                <span className="font-sans text-label-caps text-on-surface-variant flex items-center gap-1.5"><span className="material-symbols-outlined text-[16px]">fact_check</span>완료 조건</span>
                                {checkResults && <span className="font-sans text-label-caps tabular-nums text-on-surface-variant">{checkResults.filter(Boolean).length}/{checkLabels.length} 통과</span>}
                            </div>
                            <ul className="space-y-2">
                                {checkLabels.map((label, i) => {
                                    const state = checkResults ? (checkResults[i] ? 'pass' : 'fail') : 'idle'
                                    return (
                                        <li key={label} className="flex items-start gap-2.5">
                                            <span
                                                key={`${label}-${state}`}
                                                className={`material-symbols-outlined text-[20px] shrink-0 ${state === 'pass' ? 'text-success fx-pop' : state === 'fail' ? 'text-error fx-pop' : 'text-on-surface-variant'}`}
                                                style={state !== 'idle' ? { fontVariationSettings: "'FILL' 1" } : undefined}
                                            >{state === 'pass' ? 'check_circle' : state === 'fail' ? 'cancel' : 'radio_button_unchecked'}</span>
                                            <span className={`font-sans text-body-md leading-6 ${state === 'fail' ? 'text-error' : state === 'pass' ? 'text-on-surface' : 'text-on-surface-variant'}`}>{label}</span>
                                        </li>
                                    )
                                })}
                            </ul>
                        </div>
                    )}

                    {/* 참고 문서는 찾는 사람만 펼쳐 본다 */}
                    {quest.docs && (
                        <details className="group">
                            <summary className="inline-flex cursor-pointer list-none items-center gap-1 rounded font-sans text-label-caps text-on-surface-variant hover:text-on-surface [&::-webkit-details-marker]:hidden">
                                <span className="material-symbols-outlined text-[16px] transition-transform group-open:rotate-90" aria-hidden="true">chevron_right</span>참고 문서
                            </summary>
                            <ul className="mt-2 space-y-1 pl-5">
                                {quest.docs.map((d) => (
                                    <li key={d.url}><a href={d.url} target="_blank" rel="noopener noreferrer" className="font-sans text-body-md text-info hover:underline">{d.title}<span className="sr-only"> (새 탭에서 열림)</span></a></li>
                                ))}
                            </ul>
                        </details>
                    )}

                    {/* 퀴즈는 답 바로 아래에서 확인하고 이동한다 (터미널 문제는 아래 고정 줄에 둔다) */}
                    {isPick && <>
                        {gradeButton}
                        {(isOrder || isFill) && !exam && result !== true && !revealed && (
                            <div className="text-center">
                                <button onClick={() => { void showAnswer() }} disabled={loading || revealing} className="font-sans text-label-caps text-warning hover:underline disabled:opacity-40">{revealing ? '불러오는 중...' : '막혔다면 정답 보기 (두 번 시도한 뒤)'}</button>
                                {revealError && <p role="alert" className="mt-1 font-sans text-code-sm text-error">{revealError}</p>}
                            </div>
                        )}
                        {navRow}
                        {isChoice && result !== true && <p className="font-sans text-label-caps text-on-surface-variant text-center [@media(pointer:coarse)]:hidden">키보드로도 풀 수 있어요: 1~{quest.choices?.length ?? 4} 로 고르고 Enter 로 확인</p>}
                    </>}

                    {revealed && result !== true && (
                        <div className="rounded-xl border border-info/40 bg-info/10 p-4">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <p className="font-sans text-body-md font-bold text-on-surface">정답을 칸에 채워 두었어요. 해설을 읽고 "정답 확인"을 눌러 보세요.</p>
                                <button onClick={() => changePicks(revealed.answer)} disabled={loading} className="rounded-md border border-info/50 px-2 py-0.5 font-sans text-label-caps text-info hover:bg-info/10 disabled:opacity-40">정답 다시 채우기</button>
                            </div>
                            {revealed.explanation && <p className="mt-2 font-sans text-body-md text-on-surface leading-7 break-words whitespace-pre-wrap"><RichText text={resolve(revealed.explanation)} /></p>}
                        </div>
                    )}
                    {!isCode && resultBlock}
                    </>}

                    {tab === 'hint' && (
                        <div className="rounded-xl border border-gold/30 bg-gold/5 p-5">
                            <div className="font-sans text-label-caps text-gold mb-2 flex items-center gap-1.5"><span aria-hidden="true">💡</span>힌트</div>
                            {hasHint
                                ? <p className="font-sans text-body-lg text-on-surface leading-7 break-words whitespace-pre-wrap">{aidText.hint !== undefined ? <RichText text={resolve(aidText.hint)} /> : <AidPending error={aidError} />}</p>
                                : <p className="font-sans text-body-md text-on-surface-variant">이 문제에는 힌트가 없어요.</p>}
                            <button onClick={() => setTab('task')} className="mt-4 rounded-lg border border-outline-variant bg-surface px-3 py-1.5 font-sans text-label-caps text-on-surface hover:bg-surface-container-high transition-colors">문제로 돌아가기</button>
                        </div>
                    )}
                    {tab === 'hint' && isPick && navRow}

                    {tab === 'solution' && !isPick && (
                        <div className="border border-warning/40 bg-surface-container p-4">
                            <div className="font-sans text-label-caps text-warning mb-1 flex items-center gap-1.5"><span className="material-symbols-outlined text-[16px]">task_alt</span>{quest.editor ? '풀이: 코드를 읽고 직접 써 보세요' : '풀이: 한 단계씩 따라 쳐 보세요'}</div>
                            <p className="mb-3 font-sans text-code-sm text-on-surface-variant">{exam ? '세트를 새로 열면 다시 도전할 수 있어요.' : quest.editor ? '따라 해서 맞혀도 완료로 인정돼요. 코드 복사로 편집기에 붙여 넣을 수 있어요.' : '따라 해서 맞혀도 완료로 인정돼요. 명령 옆 복사 버튼으로 터미널에 붙여 넣을 수 있어요.'}</p>
                            {aidText.solution !== undefined ? (quest.editor ? <CodeSolution text={aidText.solution} /> : <SolutionSteps text={resolve(aidText.solution)} />) : <AidPending error={aidError} />}
                            <button onClick={() => setTab('task')} className="mt-4 border border-outline-variant hover:bg-surface-container-high px-3 py-1.5 font-sans text-label-caps text-on-surface transition-colors">문제로 돌아가기</button>
                        </div>
                    )}
                </div>
            </div>
            </div>
            {/* 터미널 문제: 이전 · 채점하기 · 건너뛰기를 아래 고정 줄에 모은다 (터미널에서 작업하다 바로 누를 수 있게). 함수 문제의 제출은 편집기 아래에 있다 */}
            {!isPick && (
                <nav aria-label="문제 이동" className="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-2 border-t border-outline-variant px-4 py-3">
                    {!isCode && <div className="basis-full">{gradeButton}</div>}
                    {prevButton}
                    <div className="ml-auto">{nextButton}</div>
                </nav>
            )}
            {isCode && resultSlot && createPortal(resultBlock, resultSlot)}
            <ConfirmModal
                open={solutionConfirmOpen}
                title="풀이를 볼까요?"
                message="풀이를 보고 따라 해도 완료로 인정돼요. 완벽 보너스만 빠져요. 힌트를 먼저 봐도 좋아요."
                confirmLabel="풀이 보기"
                cancelLabel="조금 더 해 볼게요"
                onConfirm={confirmSolution}
                onCancel={() => setSolutionConfirmOpen(false)}
            />
            <ConfirmModal
                open={finishConfirmOpen}
                title="여기서 마칠까요?"
                message={finishError ?? '마치면 더 제출할 수 없고, 못 푼 문제의 풀이를 볼 수 있어요. 세트를 새로 열면 다시 도전할 수 있어요.'}
                confirmLabel="마치고 풀이 보기"
                cancelLabel="계속 풀기"
                onConfirm={() => { onFinishExam?.().then(() => setFinishConfirmOpen(false)).catch(() => setFinishError('마치지 못했어요. 잠시 뒤 다시 눌러 주세요.')) }}
                onCancel={() => setFinishConfirmOpen(false)}
            />
            <ConfirmModal
                open={resetConfirmOpen}
                title="환경 초기화"
                message="환경을 초기화하면 터미널이 재시작돼요. 계속할까요?"
                confirmLabel="초기화"
                cancelLabel="취소"
                onConfirm={handleReset}
                onCancel={() => setResetConfirmOpen(false)}
            />
        </div>
    )
}

// 풀이를 단계별로 보여 준다: 설명 한 줄 + 명령 + 복사 버튼 (여러 줄을 한꺼번에 붙여 넣지 않게 단계마다)
// 힌트·풀이 글을 받는 중이거나 받지 못했을 때 (글 자리에 한 줄)
function AidPending({ error }: { error: string | null }) {
    return <span className={`font-sans text-body-md ${error ? 'text-warning' : 'text-on-surface-variant'}`}>{error ?? '불러오는 중...'}</span>
}

function SolutionSteps({ text }: { text: string }) {
    const [copied, setCopied] = useState<number | null>(null)
    const copy = (i: number, command: string) => {
        void navigator.clipboard?.writeText(command).then(() => { setCopied(i); window.setTimeout(() => setCopied((c) => (c === i ? null : c)), 1500) }).catch(() => {})
    }
    const steps = solutionSteps(text)
    return (
        <div className="space-y-3">
        {/* 파일을 고치는 단계가 있으면 통째로 터미널에 붙여 넣을 수 없다 */}
        {!steps.some((s) => s.edit) && <button onClick={() => copy(-1, text)} className="rounded-md border border-outline-variant px-2 py-0.5 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface">{copied === -1 ? '전체 복사됨' : '풀이 전체 복사'}</button>}
        <ol className="space-y-3">
            {steps.map((step, i) => (
                <li key={i} className="space-y-1">
                    {step.note && <p className="font-sans text-body-md text-on-surface"><span className="mr-1.5 font-bold text-warning tabular-nums">{i + 1}.</span>{step.note}</p>}
                    {step.command && (
                        <div className="flex items-start gap-2 rounded-lg border border-outline-variant bg-surface-container-lowest px-3 py-2">
                            {!step.note && <span className="font-sans text-label-caps font-bold text-warning tabular-nums">{i + 1}.</span>}
                            <pre className="flex-1 min-w-0 font-mono text-code-sm text-on-surface break-words whitespace-pre-wrap">{step.command}</pre>
                            <button onClick={() => copy(i, step.command)} aria-label={`${i + 1}단계 명령 복사`} className="shrink-0 rounded-md px-2 py-0.5 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface">
                                {copied === i ? '복사됨' : '복사'}
                            </button>
                        </div>
                    )}
                    {step.edit && <EditDiff file={step.edit.file} lines={step.edit.lines} copied={copied === i} onCopy={() => copy(i, editInsertText(step.edit!.lines))} />}
                </li>
            ))}
        </ol>
        </div>
    )
}

// 파일을 고치는 단계: 어느 줄을 지우고 무엇을 넣는지 색과 기호로 보인다 (docs/specs/spec_file_editor_quests.md)
const EDIT_LINE_STYLE = { ' ': 'text-on-surface-variant', '-': 'bg-error/10 text-error', '+': 'bg-success/15 text-on-surface' }
function EditDiff({ file, lines, copied, onCopy }: { file: string; lines: EditLine[]; copied: boolean; onCopy: () => void }) {
    return (
        <div className="overflow-hidden rounded-lg border border-outline-variant bg-surface-container-lowest">
            <div className="flex items-center gap-2 border-b border-outline-variant px-3 py-1.5">
                <span aria-hidden className="material-symbols-outlined text-[16px] text-on-surface-variant">edit_document</span>
                <span className="min-w-0 flex-1 break-all font-mono text-code-sm text-on-surface">{file}</span>
                {lines.some((l) => l.op === '+') && <button onClick={onCopy} aria-label="넣을 줄 복사" className="shrink-0 rounded-md px-2 py-0.5 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface">{copied ? '복사됨' : '넣을 줄 복사'}</button>}
            </div>
            <div className="py-1.5">
                {lines.map((l, i) => (
                    <div key={i} className={`flex px-3 font-mono text-code-sm ${EDIT_LINE_STYLE[l.op]}`}>
                        <span className="w-5 shrink-0 select-none font-bold">{l.op === ' ' ? '' : l.op}</span>
                        {l.op !== ' ' && <span className="sr-only">{l.op === '-' ? '지울 줄: ' : '넣을 줄: '}</span>}
                        <pre className="min-w-0 flex-1 whitespace-pre-wrap break-words">{l.text || ' '}</pre>
                    </div>
                ))}
            </div>
        </div>
    )
}

// 코드 편집기 문제의 풀이: 셸 단계가 아니라 코드 한 덩어리 (docs/specs/spec_code_editor_quests.md)
function CodeSolution({ text }: { text: string }) {
    const [copied, setCopied] = useState(false)
    const copy = () => { void navigator.clipboard?.writeText(text).then(() => { setCopied(true); window.setTimeout(() => setCopied(false), 1500) }).catch(() => {}) }
    return (
        <div className="space-y-2">
            <button onClick={copy} className="rounded-md border border-outline-variant px-2 py-0.5 font-sans text-label-caps text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface">{copied ? '복사됨' : '코드 복사'}</button>
            <pre className="overflow-x-auto rounded-lg border border-outline-variant bg-surface-container-lowest px-3 py-2 font-mono text-code-sm text-on-surface">{text}</pre>
        </div>
    )
}
