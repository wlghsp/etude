import { useState, useEffect, useRef, type CSSProperties } from 'react'
import { Terminal, type TerminalStatus } from './components/Terminal'
import { useTerminalFontSize } from './components/useTerminalFontSize'
import { FeedbackButton } from './components/FeedbackButton'
import { QuestPanel } from './components/QuestPanel'
import { FilePane } from './components/FilePane'
import { CodePane } from './components/CodePane'
import { clearDraft, loadDraft, saveDraft } from './codeDraft'
import { isSameGradeOrigin, type GradeOrigin } from './gradeOrigin'
import { SetComplete, type QuestRecord } from './components/SetComplete'
import { SetSelect } from './pages/SetSelect'
import { Progress } from './pages/Progress'
import { Leaderboard } from './pages/Leaderboard'
import { Feed } from './pages/Feed'
import { Hall } from './pages/Hall'
import { Review } from './pages/Review'
import { Drill } from './pages/Drill'
import { Toefl } from './pages/Toefl'
import { Admin } from './pages/Admin'
import type { Quest } from './types'
import { fetchQuests, fetchQuestSets, fetchResume, completeSet, finishSet, startSet, type CompletionXp } from './api/quest'
import { learnLineMap } from './useCase'
import { fetchMe, fetchPasswordStatus, keepPasswordNudge, token } from './api/auth'
import { useSessionKeepAlive } from './useSessionKeepAlive'
import { Login } from './pages/Login'
import { ChangePasswordModal } from './components/ChangePasswordModal'
import { PasswordNudge } from './components/PasswordNudge'
import { KEEP, NUDGE_KEY, laterValue, needsKeepSync, showNudge } from './components/passwordNudgeRule'
import { playReady } from './sound'
import { ConfirmModal } from './components/ConfirmModal'
import { waitHint } from './waitHint'
import { QuestTour, TOUR_DONE_KEY } from './components/QuestTour'
import { LoadingScreen } from './components/LoadingScreen'
import { Snowfall, SnowToggle } from './components/Snowfall'
import { SoundToggle } from './components/SoundToggle'
import { ThemeToggle } from './components/ThemeToggle'
import { Logo } from './components/Logo'
import { SplitHandle, SPLIT_DEFAULT } from './components/SplitHandle'
import { DailyToast } from './components/DailyToast'
import { fetchGamification } from './api/user'
import { firstPassDayKey, firstPassToast, localDay, markDay, readDay } from './dailyGreeting'



const TERMINAL_STATUS_VIEW: Record<TerminalStatus, { dot: string; label: string }> = {
  connecting: { dot: 'bg-info animate-pulse', label: '연결 중' },
  connected: { dot: 'bg-success', label: '연결됨' },
  ended: { dot: 'bg-error', label: '연결 끊김' },
}

type Page = 'home' | 'progress' | 'leaderboard' | 'hall' | 'review' | 'drill' | 'toefl' | 'feed' | 'admin'

// 한쪽 패널을 화면 가득 크게 보거나 되돌리는 버튼 (Esc 로도 되돌린다)
function PaneToggle({ active, onClick }: { active: boolean; onClick: () => void }) {
  return (
    <button onClick={onClick} aria-pressed={active} title={active ? '원래 크기로 (Esc)' : '전체보기'} className="max-md:hidden rounded p-1 text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors">
      <span className="material-symbols-outlined text-[18px]">{active ? 'close_fullscreen' : 'open_in_full'}</span>
    </button>
  )
}

// 실습 환경을 이보다 오래 기다렸을 때만 준비 완료 소리를 낸다
const READY_SOUND_AFTER_MS = 1500

// "이대로 쓸게요"를 계정에 저장하고, 성공하면 브라우저의 KEEP 은 지운다(서버 값이 기준). 실패하면 KEEP 을 남겨 다음 접속 때 다시 옮긴다.
async function saveKeepToAccount() {
  await keepPasswordNudge()
  try { if (localStorage.getItem(NUDGE_KEY) === KEEP) localStorage.removeItem(NUDGE_KEY) } catch { /* 지우지 못해도 서버 값이 기준이다 */ }
}

function App() {
  const [selectedSetId, setSelectedSetId] = useState<number | null>(null)
  const [quests, setQuests] = useState<Quest[]>([])
  const [questIndex, setQuestIndex] = useState(0)
  // 연결된 터미널: 어느 터미널(termKey)에 연결됐는지와 컨테이너 ID. 지금 문제의 터미널이 아니면 아직 준비 중이다.
  const [conn, setConn] = useState<{ key: string; id: string } | null>(null)
  const [sandboxType, setSandboxType] = useState<string>('linux')
  const [user, setUser] = useState<{id: number; name: string; email: string; role: string} | null>(null)
  const [authChecked, setAuthChecked] = useState(false)
  const [page, setPage] = useState<Page>('home')
  const [completedIndices, setCompletedIndices] = useState<Set<number>>(new Set())
  // 한 번 열었다가 다른 문제로 옮겨 간 문제 (풀지 않았으면 진행 칸에 "건너뜀"으로 보인다). 세트가 바뀌면 비운다.
  const [leftIndices, setLeftIndices] = useState<Set<number>>(new Set())
  // 이번에 세트에 들어와서 푼 기록 (세트 완료 화면에서 보여 준다). 세트가 바뀌면 비운다.
  const [records, setRecords] = useState<Record<number, QuestRecord>>({})
  const [resumeNotice, setResumeNotice] = useState<string | null>(null) // 이어 풀기로 들어왔을 때의 안내
  // 이 세트를 배우면 현장에서 어디에 쓰나 한 줄 (docs/specs/spec_set_use_case.md). 완료 화면에서 보인다. 어느 세트의 값인지 함께 둬서 다른 세트를 열면 저절로 빈다
  const [useCaseOf, setUseCaseOf] = useState<{ setId: number; text: string | null } | null>(null)
  const [tourOpen, setTourOpen] = useState(false) // 문제 화면 둘러보기 (처음 한 번 자동, 그 뒤로는 ? 버튼으로만)
  // 문제를 연속으로 한 번에 맞힌 횟수 (틀렸다가 맞히면 끊긴다)
  const [combo, setCombo] = useState(0)
  // 오늘 첫 정답 축하 (docs/specs/spec_daily_streak.md). 문제를 넘겨도 사라지지 않게 문제 화면 바깥에 둔다.
  // 요청은 "이번 세트 화면 진입"에 묶는다. 응답이 왔을 때 화면을 떠났거나(같은 세트로 다시 들어온 것도 다른 진입) 자정을 넘겼으면 보이지도 적지도 않는다.
  const [dailyToast, setDailyToast] = useState<{ message: string; entry: string; userId: number; day: string } | null>(null)
  const pendingCheer = useRef<string | null>(null) // 같은 진입·같은 날의 중복 요청만 막는다
  const cheerEntry = useRef('')
  // entry: 채점을 시작한 화면 진입. 늦게 온 채점 응답이 다른 진입에서 축하를 띄우지 않게 한다
  const cheerFirstPassToday = (userId: number, entry: string) => {
    const today = localDay(new Date())
    const key = `${entry}|${today}`
    if (!entry || entry !== cheerEntry.current || pendingCheer.current === key || readDay(firstPassDayKey(userId)) === today) return
    pendingCheer.current = key
    fetchGamification()
      .then((g) => {
        if (cheerEntry.current !== entry || localDay(new Date()) !== today) return
        const msg = firstPassToast({ today, lastShown: readDay(firstPassDayKey(userId)), streak: g.streak, studiedYesterday: g.studiedYesterday })
        if (msg) setDailyToast({ message: msg, entry, userId, day: today }) // 보인 날짜는 화면에 그려진 뒤에 적는다
      })
      .catch(() => { /* 연속 일수를 못 받으면 보이지 않고, 다음 정답에서 다시 시도한다 */ })
      .finally(() => { if (pendingCheer.current === key) pendingCheer.current = null })
  }
  const [summaryOpen, setSummaryOpen] = useState(false)
  // 문제 목록을 못 불러왔을 때 안내와 다시 불러오기 (loadTry 를 올리면 다시 요청한다)
  const [questsError, setQuestsError] = useState(false)
  const [loadTry, setLoadTry] = useState(0)
  // 시간 제한 세트(시험형): 서버가 기록한 시작 시각 기준의 마감. 없으면 일반 세트. 마감되면 결과 화면으로 넘어간다.
  const [run, setRun] = useState<{ limitSec: number; deadlineMs: number } | null>(null)
  const [expired, setExpired] = useState(false) // 시험이 끝났다 (마감되었거나 스스로 마쳤다)
  const [finishedEarly, setFinishedEarly] = useState(false)
  // 문제 풀이 화면의 카드 레이아웃: 문제 패널의 폭 비율(기억해 둔다)과 한쪽만 크게 보는 전체보기
  const [splitPct, setSplitPct] = useState<number>(() => {
    try { const v = Number(localStorage.getItem('etude.split')); return v >= 25 && v <= 70 ? v : SPLIT_DEFAULT } catch { return SPLIT_DEFAULT }
  })
  const [maximized, setMaximized] = useState<null | 'task' | 'terminal'>(null)
  // 휴대폰 폭(md 미만)에서는 문제와 터미널을 탭으로 바꿔 가며 한쪽만 크게 본다 (docs/specs/spec_mobile_quest_layout.md). 문제가 바뀌면 문제 쪽부터 보인다
  const [mobilePane, setMobilePane] = useState<'task' | 'file' | 'terminal'>('task') // file 은 파일 편집기 문제에만 있다
  const [codeGrading, setCodeGrading] = useState(false) // 함수 문제를 채점하는 중인지
  const paneScope = `${selectedSetId}|${questIndex}`
  const [paneScopeSeen, setPaneScopeSeen] = useState(paneScope)
  if (paneScope !== paneScopeSeen) { setPaneScopeSeen(paneScope); setMobilePane('task'); setCodeGrading(false) }
  // 터미널 쪽의 채점하기: 값을 올리면 문제 패널이 채점을 시작한다
  const [gradeRequest, setGradeRequest] = useState(0)
  // 함수 문제 (docs/specs/spec_code_editor_quests.md): 편집기 글(문제별, 브라우저에 남긴다), 채점 결과가 그려질 칸
  const [codeResultEl, setCodeResultEl] = useState<HTMLDivElement | null>(null)
  const [codeState, setCodeState] = useState<{ questId: number; code: string } | null>(null)
  // 파일 편집기 문제 (docs/specs/spec_file_editor_quests.md): 채점 전 저장, 실행 명령을 터미널에 치기
  const saveFilesRef = useRef<(() => Promise<string | null>) | null>(null)
  const typeRef = useRef<((command: string) => void) | null>(null)
  const panesRef = useRef<HTMLElement>(null)
  useEffect(() => { try { localStorage.setItem('etude.split', String(Math.round(splitPct))) } catch { /* 기억하지 못해도 화면은 그대로다 */ } }, [splitPct])
  // 처음 문제 화면에 들어온 사람에게만 둘러보기를 한 번 띄운다. 화면이 자리 잡은 뒤에 띄워야 위치를 바로 잰다
  useEffect(() => {
    if (selectedSetId === null || quests.length === 0) return
    let done = true
    try { done = localStorage.getItem(TOUR_DONE_KEY) === '1' } catch { /* 기억할 수 없으면 띄우지 않는다 */ }
    if (done) return
    const t = setTimeout(() => setTourOpen(true), 800)
    return () => clearTimeout(t)
  }, [selectedSetId, quests.length])
  useEffect(() => {
    if (!maximized) return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setMaximized(null) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [maximized])
  // 세트 완료 기록 저장 상태 (모든 퀘스트를 통과하면 서버에 한 번 저장한다)
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved' | 'failed'>('idle')
  const [xpGain, setXpGain] = useState<CompletionXp | null>(null)
  const [sessionId, setSessionId] = useState('')
  // 지금 보고 있는 세트·세션. 늦게 도착한 채점 응답이 이 값과 같을 때만 완료로 반영한다
  const currentOrigin = useRef<GradeOrigin>({ setId: null, sessionId: '' })
  currentOrigin.current = { setId: selectedSetId, sessionId }
  // 세트 화면 진입마다 새 번호를 준다 (계정·세트·세션이 바뀌거나 화면을 떠났다 오면 새 진입). 진입이 바뀌면 떠 있던 축하도 닫는다
  const questScope = user && selectedSetId !== null && page === 'home' ? `${user.id}|${selectedSetId}|${sessionId}` : ''
  const [scopeSeen, setScopeSeen] = useState(questScope)
  const [entrySeq, setEntrySeq] = useState(0)
  if (questScope !== scopeSeen) { setScopeSeen(questScope); setEntrySeq((n) => n + 1); setDailyToast(null) }
  const questEntry = questScope ? `${questScope}#${entrySeq}` : ''
  useEffect(() => { cheerEntry.current = questEntry }, [questEntry])
  const [resetKey, setResetKey] = useState(0)
  const termFont = useTerminalFontSize()
  const [terminalStatus, setTerminalStatus] = useState<TerminalStatus>('connecting')
  const connectingSince = useRef<number | null>(null) // Terminal 이 연결을 시작할 때 connecting 을 먼저 알린다
  const [changePasswordOpen, setChangePasswordOpen] = useState(false)
  const openChangePassword = () => setChangePasswordOpen(true)
  // 처음 받은 비밀번호를 안 바꿨으면 홈에 안내 띠를 띄운다. 규칙은 passwordNudgeRule.ts.
  // 상태를 못 받으면 띄우지 않는다(passwordChanged 기본값 true).
  const [passwordChanged, setPasswordChanged] = useState(true)
  const [passwordKept, setPasswordKept] = useState(false)
  const [passwordGuest, setPasswordGuest] = useState(false) // 손님 계정은 비밀번호를 바꿀 수 없다 (docs/specs/spec_guest_account.md)
  const [nudgeStored, setNudgeStored] = useState<string | null>(() => { try { return localStorage.getItem(NUDGE_KEY) } catch { return null } })
  const [nudgeNow] = useState(() => Date.now()) // "나중에" 기한은 화면을 연 시각으로 본다
  const refreshPasswordStatus = () => {
    fetchPasswordStatus().then((r) => {
      setPasswordChanged(r.changed)
      setPasswordKept(r.kept)
      setPasswordGuest(r.guest)
      let stored: string | null = null
      try { stored = localStorage.getItem(NUDGE_KEY) } catch { /* 읽지 못하면 옮길 것이 없다 */ }
      setNudgeStored(stored) // 새로고침 없이 계정을 바꿔도 지금 브라우저 값으로 판단한다
      if (needsKeepSync(stored, r.kept)) saveKeepToAccount().then(() => setPasswordKept(true)).catch(() => {})
    }).catch(() => {})
  }
  const closeChangePassword = () => { setChangePasswordOpen(false); refreshPasswordStatus() }
  const hidePasswordNudge = (value: string) => { setNudgeStored(value); try { localStorage.setItem(NUDGE_KEY, value) } catch { /* 저장 못 해도 이번 화면에서는 닫힌다 */ } }
  const keepNudge = () => { hidePasswordNudge(KEEP); saveKeepToAccount().then(() => setPasswordKept(true)).catch(() => {}) }

  // 화면 이동을 브라우저 기록에 남긴다 (뒤로가기가 앱을 떠나지 않고 앱 안의 이전 화면으로 가게).
  // 이 앱은 URL 대신 상태로 화면을 바꾸므로, 이동할 때마다 pushState 하고 popstate 에서 상태를 맞춘다.
  const navigate = (nextPage: Page, setId: number | null = null) => {
    // 문제 화면에서 홈으로 나올 때는 새 기록을 쌓지 않고 문제 화면 기록을 되돌린다 (뒤로가기를 눌렀을 때와 같은 흐름).
    // 되돌린 뒤 popstate 에서 상태가 맞춰지고, 일부만 푼 세트라면 거기서 확인을 받는다.
    if (nextPage === 'home' && setId === null && selectedSetId !== null && history.state?.setId != null) {
      history.back()
      return
    }
    history.pushState({ page: nextPage, setId }, '')
    setPage(nextPage)
    setSelectedSetId(setId)
  }
  // 세트 화면에서 나갈 때 확인이 필요한지 (일부만 풀었고 아직 완료 기록이 없는 경우)와 안내 문구
  const leaveGuardRef = useRef<{ inSet: number | null; message: string | null }>({ inSet: null, message: null })
  useEffect(() => {
    // 이어 풀 수 있는 세트(시험형·docker-persistent 가 아님)는 나가도 푼 문제가 저장되므로 경고하지 않는다
    const resumable = run === null && sandboxType !== 'docker-persistent'
    const partial = !resumable && selectedSetId !== null && quests.length > 0 && completedIndices.size > 0 && completedIndices.size < quests.length
    leaveGuardRef.current = {
      inSet: selectedSetId,
      message: partial ? `이 세트에서 나가면 지금까지 푼 ${completedIndices.size}/${quests.length}개가 기록되지 않아요. (세트를 한 번에 끝까지 풀어야 완료로 기록돼요) 나갈까요?` : null,
    }
  }, [selectedSetId, quests.length, completedIndices, run, sandboxType])
  const leaveBypassRef = useRef(false)
  const [leaveMessage, setLeaveMessage] = useState<string | null>(null)
  // 세트에서 나갈지 묻는 창이 열려 있는 동안에는 알림을 보이지 않는다(창의 클릭·Esc 와 겹치지 않게). 계속 풀기로 돌아오면 다시 보인다
  const shownToast = dailyToast && dailyToast.entry === questEntry && leaveMessage === null ? dailyToast : null
  useEffect(() => { if (shownToast) markDay(firstPassDayKey(shownToast.userId), shownToast.day) }, [shownToast])
  useEffect(() => {
    history.replaceState({ page: 'home', setId: null }, '')
    const onPop = (e: PopStateEvent) => {
      const guard = leaveGuardRef.current
      if (leaveBypassRef.current) {
        leaveBypassRef.current = false // 나가기로 확인한 뒤 다시 건 뒤로가기이므로 한 번만 통과시킨다
      } else if (guard.inSet !== null && guard.message) {
        history.pushState({ page: 'home', setId: guard.inSet }, '') // 일단 문제 화면에 머물고, 모달에서 나가기를 고르면 다시 뒤로 간다
        setLeaveMessage(guard.message)
        return
      }
      const st = e.state as { page?: Page; setId?: number | null } | null
      if (st?.setId != null) {
        // 앞으로가기로 문제 화면에 돌아오려는 경우: 터미널 환경은 복원할 수 없으므로 홈으로 보낸다
        history.replaceState({ page: 'home', setId: null }, '')
        setPage('home')
        setSelectedSetId(null)
        return
      }
      setPage(st?.page ?? 'home')
      setSelectedSetId(null)
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])
  // 새로고침·탭 닫기도 같은 경우에 한 번 물어본다
  useEffect(() => {
    const onBeforeUnload = (e: BeforeUnloadEvent) => {
      if (leaveGuardRef.current.message) { e.preventDefault(); e.returnValue = '' }
    }
    window.addEventListener('beforeunload', onBeforeUnload)
    return () => window.removeEventListener('beforeunload', onBeforeUnload)
  }, [])

  const userId = user?.id
  useEffect(() => { if (userId) refreshPasswordStatus() }, [userId])

  useEffect(() => {
    fetchMe()
      .then(setUser)
      .catch(() => {})
      .finally(() => setAuthChecked(true))
  }, [])

  // 로그아웃·만료: 다시 로그인하면 보던 화면이 아니라 트레이닝 세트 목록부터 보이게 화면도 처음으로 돌린다
  const signOut = () => {
    token.clear()
    setUser(null)
    history.replaceState({ page: 'home', setId: null }, '')
    setPage('home')
    setSelectedSetId(null)
    setLeaveMessage(null)
  }

  // 로그인 유지: 쓰는 동안 연장, 만료되면 로그인 화면으로 (docs/specs/spec_session_expiry.md)
  useSessionKeepAlive(!!user, signOut)
  
  const useCase = useCaseOf && useCaseOf.setId === selectedSetId ? useCaseOf.text : null

  useEffect(() => {
    // 세트를 새로 열면 새 세션이 정해질 때까지 세션을 비운다. 그 사이 이전 세션의 늦은 채점 응답이 반영되지 않게 한다 (gradeOrigin.ts)
    setSessionId('')
    if (selectedSetId === null) return
    let cancelled = false
    // "이걸 배우면" 한 줄은 문제와 따로 받아, 오는 대로 현재 세트에 보인다 (docs/specs/spec_set_use_case.md).
    // 문제 열기를 막지 않는다. 못 읽으면 띠만 안 보인다. 계정마다 보이는 세트가 달라 매번 새로 읽는다.
    fetchQuestSets()
      .then((sets: unknown) => { if (!cancelled) setUseCaseOf({ setId: selectedSetId, text: learnLineMap(sets)?.get(selectedSetId) ?? null }) })
      .catch(() => {})
    fetchQuests(selectedSetId)
      .then(async (data: Quest[]) => {
        if (!Array.isArray(data)) throw new Error('문제 목록이 아니다')
        // 지난번에 다 끝내지 못한 세션이 있으면 이어 푼다 (docs/specs/spec_resume_set.md). 조회에 실패하면 새로 시작한다.
        const resume = await fetchResume(selectedSetId).catch(() => null)
        if (cancelled) return
        const indexOfQuest = new Map(data.map((q, i) => [q.id, i]))
        const resumedRecords: Record<number, QuestRecord> = {}
        for (const p of resume?.sessionId ? resume.passed : []) {
          const i = indexOfQuest.get(p.questId)
          if (i !== undefined) resumedRecords[i] = { seconds: p.seconds, hintUsed: p.hintUsed, solutionUsed: p.solutionUsed, attempts: p.attempts }
        }
        const resumedCount = Object.keys(resumedRecords).length
        const resumed = resume?.sessionId != null && resumedCount > 0
        const firstUnsolved = data.findIndex((_, i) => !resumedRecords[i])
        setQuests(data)
        setQuestIndex(resumed && firstUnsolved >= 0 ? firstUnsolved : 0)
        setCompletedIndices(resumed ? new Set(Object.keys(resumedRecords).map(Number)) : new Set())
        setLeftIndices(new Set())
        setRecords(resumed ? resumedRecords : {})
        setSummaryOpen(resumed && firstUnsolved < 0) // 다 풀었는데 완료 저장 직전에 닫은 경우: 아래의 완료 저장 흐름이 이어서 저장한다
        setResumeNotice(resumed ? `지난번에 푼 ${resumedCount}/${data.length}개를 이어서 풀어요.` : null)
        setSaveState('idle')
        setXpGain(null)
        const sid = resumed ? resume!.sessionId! : `${Date.now()}-${Math.random().toString(36).slice(2)}`
        setSessionId(sid)
        setMaximized(null)
        setRun(null)
        setExpired(false)
        setFinishedEarly(false)
        startSet(selectedSetId, sid)
          .then((r) => { if (!cancelled && r.limitSec !== null && r.remainingSec !== null) setRun({ limitSec: r.limitSec, deadlineMs: Date.now() + r.remainingSec * 1000 }) })
          .catch(() => { /* 시작 기록에 실패하면 일반 세트처럼 둔다 (시험형이면 서버가 제출을 거부한다) */ })
      })
      .catch(() => { if (!cancelled) setQuestsError(true) })
    return () => { cancelled = true }
  }, [selectedSetId, loadTry])

  // 문제 사이를 옮길 때는 떠나는 문제를 기록한다 (진행 칸의 "건너뜀")
  function goToQuest(i: number) {
    setLeftIndices((prev) => new Set(prev).add(questIndex))
    setQuestIndex(i)
  }

  // 결과 화면은 문제 칸에 그린다. 코드 칸만 보고 있었어도 결과가 보이게 한다
  function openSummary() { setSummaryOpen(true); setMobilePane('task'); setMaximized(null) }
  function handleExpire() { setExpired(true); openSummary() }
  async function handleFinishExam() {
    if (selectedSetId === null) return
    const origin = { setId: selectedSetId, sessionId }
    await finishSet(selectedSetId, sessionId)
    if (!isSameGradeOrigin(origin, currentOrigin.current)) return // 기다리는 사이 다른 세트를 열었다
    setFinishedEarly(true)
    handleExpire()
  }

  // replace: 결과 화면에서 다음 세트로 넘어갈 때는 지금 세트의 방문 기록을 바꿔 끼운다 (뒤로 가면 처음 들어온 화면으로 돌아가게)
  function handleSetSelect(id: number, sandboxType: string, replace = false) {
    setCombo(0)
    if (replace) history.replaceState({ page: 'home', setId: id }, '')
    else history.pushState({ page: 'home', setId: id }, '')
    setPage('home') // 복습 같은 다른 화면에서 세트를 고를 때도 문제 화면으로 넘어가도록 (page 가 남아 있으면 그 화면이 계속 그려진다)
    setSelectedSetId(id)
    setSummaryOpen(false) // 결과 화면에서 다음 세트로 넘어갈 때 이전 결과 화면을 닫는다 (docs/specs/spec_advanced_sets.md)
    setQuestsError(false)
    // 이전 세트의 퀘스트로 터미널이 마운트되면 서버가 잘못된 세트로 세션을 만든다. 새 목록이 올 때까지 비운다.
    setQuests([])
    setQuestIndex(0)
    setSandboxType(sandboxType)
    setConn(null)
  }

  // 세트의 모든 퀘스트를 통과하면 완료 기록을 저장한다. 서버가 이 세션의 채점 기록으로 확인하고, 같은 세션의 중복 요청은 한 번만 저장된다.
  useEffect(() => {
    if (saveState !== 'idle' || selectedSetId === null || !sessionId) return
    if (quests.length === 0 || completedIndices.size < quests.length) return
    setSaveState('saving')
    // 응답이 늦게 와도 저장을 요청한 세트·세션이 지금 화면일 때만 반영한다 (다른 세트로 넘어간 뒤 그 세트의 저장 상태를 덮어쓰지 않게)
    const origin = { setId: selectedSetId, sessionId }
    const sameOrigin = () => isSameGradeOrigin(origin, currentOrigin.current)
    completeSet(selectedSetId, sessionId).then((xp) => { if (sameOrigin()) { setXpGain(xp); setSaveState('saved') } }).catch(() => { if (sameOrigin()) setSaveState('failed') })
  }, [saveState, selectedSetId, sessionId, quests.length, completedIndices])

  // 토큰 검증 전 - 빈 화면 (깜박임 방지)
  if (!authChecked) return null

  // 비로그인 - 로그인 화면
  if (!user) return <Login onLogin={(u) => setUser(u)} />

  const handleLogout = signOut

  if (page === 'progress') return <>
    <Progress onBack={() => navigate('home')} onLeaderboard={() => navigate('leaderboard')} onHall={() => navigate('hall')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="progress" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'leaderboard') return <>
    <Leaderboard onBack={() => navigate('home')} onProgress={() => navigate('progress')} onHall={() => navigate('hall')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userId={user.id} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="leaderboard" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'review') return <>
    <Review onHome={() => navigate('home')} onSelect={handleSetSelect} onDrill={() => navigate('drill')} onProgress={() => navigate('progress')} onLeaderboard={() => navigate('leaderboard')} onHall={() => navigate('hall')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="review" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'drill') return <>
    <Drill onHome={() => navigate('home')} onProgress={() => navigate('progress')} onLeaderboard={() => navigate('leaderboard')} onHall={() => navigate('hall')} onReview={() => navigate('review')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="drill" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'toefl') {
    if (user.role !== 'admin') { setPage('home'); return null } // 관리자만 (서버도 막는다)
    return <>
      <Toefl onDrill={() => navigate('drill')} onHome={() => navigate('home')} onProgress={() => navigate('progress')} onLeaderboard={() => navigate('leaderboard')} onHall={() => navigate('hall')} onReview={() => navigate('review')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
      <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
    </>
  }
  if (page === 'hall') return <>
    <Hall onHome={() => navigate('home')} onProgress={() => navigate('progress')} onLeaderboard={() => navigate('leaderboard')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onFeed={() => navigate('feed')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="hall" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'feed') return <>
    <Feed onHome={() => navigate('home')} onProgress={() => navigate('progress')} onLeaderboard={() => navigate('leaderboard')} onHall={() => navigate('hall')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onAdmin={() => navigate('admin')} onLogout={handleLogout} onChangePassword={openChangePassword} userName={user.name} userEmail={user.email} userRole={user.role} />
    <FeedbackButton page="feed" />
    <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
  </>
  if (page === 'admin') {
    if (user.role !== 'admin') { setPage('home'); return null }
    return <>
      <Admin
        onHome={() => navigate('home')}
        onProgress={() => navigate('progress')}
        onLeaderboard={() => navigate('leaderboard')}
        onHall={() => navigate('hall')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onFeed={() => navigate('feed')}
        onLogout={handleLogout}
        onChangePassword={openChangePassword}
        userName={user.name}
        userEmail={user.email}
        userRole={user.role}
      />
      <FeedbackButton page="admin" />
      <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
    </>
  }

  if (selectedSetId === null) {
    return <>
      <SetSelect
          onSelect={handleSetSelect}
          onProgress={() => navigate('progress')}
          onLeaderboard={() => navigate('leaderboard')}
          onHall={() => navigate('hall')} onReview={() => navigate('review')} onDrill={() => navigate('drill')} onToefl={() => navigate('toefl')} onFeed={() => navigate('feed')}
          onAdmin={() => navigate('admin')}
          onLogout={handleLogout}
          onChangePassword={openChangePassword}
          userId={user.id} userName={user.name}
          userEmail={user.email}
          userRole={user.role}
      />
      <FeedbackButton page="home" />
      {showNudge({ changed: passwordChanged, kept: passwordKept, guest: passwordGuest, stored: nudgeStored, now: nudgeNow }) && !changePasswordOpen && <PasswordNudge onChange={openChangePassword} onLater={() => hidePasswordNudge(laterValue(Date.now()))} onKeep={keepNudge} />}
      <ChangePasswordModal open={changePasswordOpen} onClose={closeChangePassword} guest={passwordGuest} />
    </>
  }

  const quest = quests[questIndex] ?? null
  const isQuiz = sandboxType === 'quiz'
  // 터미널 창: 지금 문제가 터미널 문제일 때만 (docs/specs/spec_quest_layout_and_home.md). docker-persistent 는 컨테이너 상태가 이어지므로 항상 둔다.
  const showTerminal = !isQuiz && (sandboxType === 'docker-persistent' || !quest || quest.kind === 'terminal')
  const termKey = `${sandboxType === 'docker-persistent' ? `set-${selectedSetId}` : questIndex}-${resetKey}`
  const containerId = conn?.key === termKey ? conn.id : ''
  const preparing = showTerminal && conn?.key !== termKey
  const codeQuest = showTerminal && quest?.editor ? quest : null
  const fileQuest = showTerminal && quest?.file_editor ? quest : null
  const code = codeQuest ? (codeState?.questId === codeQuest.id ? codeState.code : loadDraft(user.id, codeQuest.id, codeQuest.editor!.starter)) : ''

  return (
    <div className="dark h-dvh flex flex-col bg-surface overflow-hidden relative">
      {/* TopNav */}
      <header className="flex items-center w-full px-gutter h-14 bg-surface border-b border-outline-variant shrink-0">
        <button onClick={() => navigate('home')} className="flex items-center gap-2 font-sans text-body-lg font-bold tracking-tighter text-on-surface hover:text-primary transition-colors">
          <Logo size={26} />
          Etude
        </button>
        {isQuiz && (
          <span className="ml-4 hidden sm:inline font-sans text-label-caps text-on-surface-variant border border-outline-variant px-2 py-0.5">개념 퀴즈 · 터미널 없이 푸는 문제예요</span>
        )}
        <div className="ml-auto flex items-center gap-3">
          {combo >= 2 && (
            <span key={combo} className="fx-pop inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-full border border-gold/50 bg-gradient-to-r from-gold/20 to-warning/10 px-3 py-1 font-sans text-label-caps text-gold" title="문제를 연속으로 한 번에 맞혔어요">
              🔥 {combo} Combo
            </span>
          )}
          <FeedbackButton inline page="quest" questId={quest?.id} questSetId={selectedSetId} />
          <SnowToggle />
          <ThemeToggle />
          <SoundToggle />
        </div>
      </header>
      {questsError && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-surface/90 px-6" role="alert">
          <div className="max-w-sm rounded-2xl border border-outline-variant bg-surface-container-low p-6 text-center">
            <p className="font-sans text-body-lg font-semibold text-on-surface">문제를 불러오지 못했어요</p>
            <p className="mt-2 font-sans text-body-md text-on-surface-variant">잠깐 연결이 흔들린 것 같아요. 다시 불러와 볼까요? 푼 기록은 그대로 있어요.</p>
            <div className="mt-5 flex justify-center gap-2">
              <button onClick={() => { setQuestsError(false); setLoadTry((n) => n + 1) }} className="rounded-lg bg-info px-4 py-2 font-sans text-body-md font-bold text-white hover:brightness-110">다시 불러오기</button>
              <button onClick={() => { setQuestsError(false); navigate('home') }} className="rounded-lg border border-outline-variant px-4 py-2 font-sans text-body-md text-on-surface-variant hover:text-on-surface">홈으로</button>
            </div>
          </div>
        </div>
      )}
      {/* 휴대폰 폭(md 미만)에서는 문제를 위, 터미널을 아래로 쌓는다. 폭 조절 손잡이는 md 이상에서만 쓴다 */}
      <main ref={panesRef} className={!showTerminal ? 'relative isolate flex flex-1 overflow-hidden' : `flex flex-1 flex-col gap-3 md:flex-row md:gap-0 overflow-hidden bg-surface-container-lowest ${maximized ? 'p-0' : 'p-3'}`}>
        {!showTerminal && <Snowfall behind />}
        {showTerminal && (
          <div role="tablist" aria-label="문제와 터미널 전환" className="md:hidden flex shrink-0 gap-1 rounded-xl border border-outline-variant bg-surface p-1">
            {(fileQuest ? ['task', 'file', 'terminal'] as const : ['task', 'terminal'] as const).map((pane) => (
              <button
                key={pane}
                role="tab"
                data-mobile-pane={pane}
                data-tour={pane === 'terminal' ? 'terminal' : undefined}
                aria-selected={mobilePane === pane}
                onClick={() => setMobilePane(pane)}
                className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 font-sans text-label-caps transition-colors ${mobilePane === pane ? 'bg-info text-white' : 'text-on-surface-variant hover:text-on-surface'}`}
              >
                <span className="material-symbols-outlined text-[18px]">{pane === 'task' ? 'assignment' : pane === 'file' ? 'edit_document' : codeQuest ? 'code' : 'terminal'}</span>
                {pane === 'task' ? '문제' : pane === 'file' ? '파일' : codeQuest ? '코드' : '터미널'}
                {pane === 'terminal' && <span className={`w-2 h-2 rounded-full ${TERMINAL_STATUS_VIEW[terminalStatus].dot}`} aria-label={TERMINAL_STATUS_VIEW[terminalStatus].label}></span>}
              </button>
            ))}
          </div>
        )}
        <section
          className={!showTerminal
            ? 'w-full max-w-3xl mx-auto flex flex-col bg-gradient-to-b from-accent/10 via-transparent to-transparent'
            : `flex flex-col overflow-hidden border border-outline-variant bg-surface w-full md:w-[var(--task-w)] ${maximized === 'task' ? 'flex-1' : 'flex-1 min-h-0 md:flex-initial md:h-auto'} ${maximized ? 'rounded-none' : 'rounded-2xl'} ${maximized === 'terminal' ? 'md:hidden' : ''} ${mobilePane !== 'task' ? 'max-md:hidden' : ''}`}
          style={!showTerminal ? undefined : { '--task-w': maximized === 'task' ? '100%' : `calc(${splitPct}% - 6px)` } as CSSProperties}
        >
          {resumeNotice && !summaryOpen && (
            <div className="mx-6 mt-4 flex items-center justify-between gap-2 rounded-lg border border-accent/40 bg-accent/10 px-4 py-3 font-sans text-body-md text-on-surface" role="status">
              <span className="flex items-center gap-2"><span className="material-symbols-outlined text-[20px]">history</span>{resumeNotice}</span>
              <button onClick={() => setResumeNotice(null)} className="shrink-0 text-on-surface-variant hover:text-on-surface" aria-label="안내 닫기"><span className="material-symbols-outlined text-[18px]">close</span></button>
            </div>
          )}
          {summaryOpen && expired && (
            <div className="mx-6 mt-4 flex items-center gap-2 rounded-lg border border-warning/50 bg-warning/10 px-4 py-3 font-sans text-body-md text-warning" role="status">
              <span className="material-symbols-outlined text-[20px]">{finishedEarly ? 'flag' : 'hourglass_bottom'}</span>{finishedEarly ? '여기까지 풀고 마쳤어요.' : '시간이 끝났어요.'} 아래에서 문제를 누르면 풀이를 볼 수 있어요.
            </div>
          )}
          {summaryOpen
            ? <SetComplete
                userId={user.id}
                setId={selectedSetId}
                quests={quests}
                records={records}
                saveState={saveState}
                xpGain={xpGain}
                useCase={useCase}
                onRetrySave={() => setSaveState('idle')}
                onHome={() => navigate('home')}
                onNext={(id, sandbox) => handleSetSelect(id, sandbox, true)}
                examOver={expired}
                onReview={(i) => { setQuestIndex(i); setSummaryOpen(false) }}
              />
            : quest && (
            <QuestPanel
              onTour={() => setTourOpen(true)}
              key={quest.id}
              hidden={maximized === 'terminal' || mobilePane !== 'task'}
              gradeRequest={gradeRequest}
              quest={quest}
              setId={selectedSetId}
              containerId={containerId}
              sessionId={sessionId}
              total={quests.length}
              index={questIndex}
              completedIndices={completedIndices}
              leftIndices={leftIndices}
              onPrev={() => goToQuest(questIndex - 1)}
              onNext={() => goToQuest(questIndex + 1)}
              onJump={goToQuest}
              getCode={codeQuest ? () => code : undefined}
              saveFiles={fileQuest ? async () => saveFilesRef.current?.() ?? null : undefined}
              resultSlot={codeQuest ? codeResultEl : null}
              onGrading={setCodeGrading}
              paneControl={showTerminal ? <PaneToggle active={maximized === 'task'} onClick={() => setMaximized(maximized === 'task' ? null : 'task')} /> : null}
              onFinish={openSummary}
              run={run}
              onExpire={handleExpire}
              over={expired}
              onFinishExam={handleFinishExam}
              combo={combo}
              onReset={() => setResetKey(k => k + 1)}
              onComplete={(i, record, origin) => {
                // 응답을 기다리는 사이 다른 세트를 열거나 세트를 나갔다 다시 열어 세션이 바뀌었으면 늦게 온 결과를 반영하지 않는다
                if (!isSameGradeOrigin(origin, currentOrigin.current)) return
                // 이미 푼 함수 문제를 다시 제출해 통과한 것은 새 기록이 아니다 (시간·콤보를 덮어쓰지 않게)
                if (codeQuest && completedIndices.has(i)) return
                setCompletedIndices(prev => new Set(prev).add(i))
                setRecords(prev => ({ ...prev, [i]: record }))
                setCombo(c => (record.attempts === 1 ? c + 1 : 0))
                if (user) cheerFirstPassToday(user.id, questEntry)
              }}
            />
          )}
        </section>
        {showTerminal && !maximized && <SplitHandle value={splitPct} onChange={setSplitPct} containerRef={panesRef} />}
        {showTerminal && (
          <section data-tour="terminal" className={`relative flex flex-1 min-w-0 min-h-0 flex-col overflow-hidden border border-outline-variant bg-surface-container-lowest ${maximized ? 'rounded-none' : 'rounded-2xl'} ${maximized === 'task' ? 'md:hidden' : ''} ${mobilePane === 'task' ? 'max-md:hidden' : ''}`}>
            <div className="h-9 border-b border-outline-variant flex items-center px-4 bg-surface justify-between shrink-0">
              <div className="flex items-center gap-4">
                <span className="font-sans text-label-caps text-on-surface flex items-center gap-2">
                  <span className="material-symbols-outlined text-[16px]">{codeQuest ? 'code' : 'terminal'}</span> {codeQuest ? '파이썬 3' : fileQuest ? '파일과 터미널' : '터미널'}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1">
                  <button
                    onClick={termFont.smaller}
                    disabled={!termFont.canSmaller}
                    title="글꼴 작게"
                    className="border border-outline-variant bg-surface px-2 py-0.5 font-sans text-label-caps text-on-surface hover:bg-surface-container-high disabled:opacity-30"
                  >A−</button>
                  <button
                    onClick={termFont.larger}
                    disabled={!termFont.canLarger}
                    title="글꼴 크게"
                    className="border border-outline-variant bg-surface px-2 py-0.5 font-sans text-label-caps text-on-surface hover:bg-surface-container-high disabled:opacity-30"
                  >A+</button>
                </div>
                {!codeQuest && <>
                  <span className={`w-2 h-2 rounded-full ${TERMINAL_STATUS_VIEW[terminalStatus].dot}`}></span>
                  <span className="font-sans text-label-caps text-on-surface-variant">{TERMINAL_STATUS_VIEW[terminalStatus].label}</span>
                </>}
                <PaneToggle active={maximized === 'terminal'} onClick={() => setMaximized(maximized === 'terminal' ? null : 'terminal')} />
              </div>
            </div>
            {codeQuest && (
              <div className="min-h-0 flex-1">
                <CodePane
                  key={codeQuest.id}
                  questId={codeQuest.id}
                  examples={codeQuest.editor!.examples}
                  code={code}
                  onCodeChange={(c) => { setCodeState({ questId: codeQuest.id, code: c }); saveDraft(user.id, codeQuest.id, c) }}
                  onResetCode={() => { clearDraft(user.id, codeQuest.id); setCodeState({ questId: codeQuest.id, code: codeQuest.editor!.starter }) }}
                  containerId={containerId}
                  lost={terminalStatus === 'ended'}
                  onReconnect={() => setResetKey(k => k + 1)}
                  sessionId={sessionId}
                  onGrade={() => setGradeRequest((n) => n + 1)}
                  grading={codeGrading}
                  closed={summaryOpen}
                  resultRef={setCodeResultEl}
                  fontSize={Math.max(14, termFont.fontSize)}
                />
              </div>
            )}
            {/* 파일 편집기 문제: 위는 편집기, 아래는 터미널. 휴대폰에서는 탭으로 하나씩 본다 */}
            {fileQuest && (
              <div className={`min-h-0 flex-1 border-b border-outline-variant ${mobilePane === 'terminal' ? 'max-md:hidden' : ''}`}>
                <FilePane
                  key={`${termKey}-${fileQuest.id}`}
                  userId={user.id}
                  questId={fileQuest.id}
                  containerId={containerId}
                  sessionId={sessionId}
                  files={fileQuest.file_editor!.files}
                  runs={fileQuest.file_editor!.runs}
                  onRun={(command) => { setMobilePane((p) => (p === 'file' ? 'terminal' : p)); typeRef.current?.(command.replace(/\$NS/g, `quest-${containerId.slice(0, 8)}`)) }}
                  saveRef={saveFilesRef}
                  fontSize={Math.max(14, termFont.fontSize)}
                />
              </div>
            )}
            {/* 함수 문제에서도 터미널은 숨긴 채 연결해 둔다 (실행 환경이 터미널 연결에 묶여 있다) */}
            <div className={codeQuest ? 'hidden' : fileQuest ? `flex min-h-0 flex-1 flex-col ${mobilePane === 'file' ? 'max-md:hidden' : ''}` : 'contents'}>
            {quest
              ? <Terminal
                  key={termKey}
                  questId={quest.id}
                  fontSize={termFont.fontSize}
                  onConnected={(id) => setConn({ key: termKey, id })}
                  waitHint={waitHint(sandboxType)}
                  typeRef={typeRef}
                  onRetry={() => setResetKey(k => k + 1)}
                  onStatus={(status) => {
                    // 실습 환경을 기다린 끝에 연결되면 짧은 준비 완료 소리 (금방 붙은 연결은 조용히)
                    if (status === 'connecting') connectingSince.current = Date.now()
                    if (status === 'connected' && connectingSince.current !== null && Date.now() - connectingSince.current > READY_SOUND_AFTER_MS) playReady()
                    if (status !== 'connecting') connectingSince.current = null
                    setTerminalStatus(status)
                    if (status === 'ended') setConn({ key: termKey, id: '' })
                  }}
                />
              : null
            }
            {/* 휴대폰 터미널 쪽: 채점하면 문제 쪽으로 돌아가 결과를 본다 (docker-persistent 세트의 객관식 문제처럼 터미널로 채점하지 않는 문제에서는 없다) */}
            {quest?.kind === 'terminal' && (
              <div className="md:hidden shrink-0 border-t border-outline-variant bg-surface p-2">
                <button
                  data-mobile-grade
                  onClick={() => { setMobilePane('task'); if (!completedIndices.has(questIndex)) setGradeRequest((n) => n + 1) }}
                  disabled={!containerId && !completedIndices.has(questIndex)}
                  className="w-full py-3 rounded-lg bg-info text-white font-sans text-label-caps hover:brightness-110 active:scale-[0.98] transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  <span className="material-symbols-outlined text-[18px]">{completedIndices.has(questIndex) ? 'assignment' : 'check_circle'}</span>
                  {completedIndices.has(questIndex) ? '결과 보기' : containerId ? '채점하기' : '터미널이 연결되면 채점할 수 있어요'}
                </button>
              </div>
            )}
            </div>
            {preparing && !codeQuest && (
              <div className="absolute inset-0 flex items-center justify-center bg-surface/90 z-50">
                <LoadingScreen message="실습 환경을 준비하고 있어요" sub={[waitHint(sandboxType)]} />
              </div>
            )}
          </section>
        )}
      </main>
      <QuestTour open={tourOpen} onClose={() => setTourOpen(false)} />
      <DailyToast message={shownToast?.message ?? null} onClose={() => setDailyToast(null)} />
      <ConfirmModal
        open={leaveMessage !== null}
        title="세트에서 나갈까요?"
        message={leaveMessage ?? ''}
        confirmLabel="나가기"
        cancelLabel="계속 풀기"
        onConfirm={() => { leaveBypassRef.current = true; setLeaveMessage(null); history.back() }}
        onCancel={() => setLeaveMessage(null)}
      />
    </div>
  )
}

export default App
