export interface Quest {
  timed?: boolean // 시험형 세트의 문제면 true (서버가 붙인다, 풀이도 오지 않는다)
  id: number
  title: string
  description: string
  // 힌트·풀이 글은 오지 않는다. 있는지만 알고, 글은 누를 때 fetchAid 로 받는다 (서버가 사용을 기록, docs/specs/spec_anti_cheat.md)
  has_hint: boolean
  has_solution: boolean
  setup_cmd: string[] | null
  // 객관식이면 'choice' 와 선택지 (정답과 해설은 서버만 안다)
  kind: 'terminal' | 'choice' | 'order' | 'fill' // order: 순서 맞추기(choices=섞인 카드), fill: 빈칸 채우기(choices=칩)
  choices: string[] | null
  docs: Array<{ title: string; url: string }> | null // 참고할 공식 문서 링크 (https)
  template: string | null // 빈칸 채우기의 명령 줄 틀 ({0}, {1} 이 빈칸)
  // 조건별 채점 결과를 보여 줄 조건의 이름들 (없으면 null)
  check_labels: string[] | null
  // 실습 문제에서 학습 순서상 처음 나오는 명령과 한 줄 뜻 (docs/specs/spec_first_seen_terms.md)
  first_seen?: Array<{ term: string; text: string }>
  // 함수 문제면 입출력 예와 처음 코드 (docs/specs/spec_code_editor_quests.md). 아니면 null
  editor?: { examples: CodeExample[]; starter: string } | null
  // 파일 편집기 문제면 고칠 파일과 실행 명령 (docs/specs/spec_file_editor_quests.md). 아니면 null
  file_editor?: { files: string[]; runs: string[] } | null
}

export interface CodeExample { input: Array<[string, string]>; output: string; why: string }

export interface QuestSet {
  id: number
  title: string
  description: string
  sandbox_type: string
  category: string
  is_review: boolean
  is_advanced: boolean // 심화 세트: 추천에서 뒤로, 단원 완료 판정에서 제외 (docs/specs/spec_advanced_sets.md)
  time_limit_sec: number | null
  icon: string | null // 홈의 세트 길에 보이는 이모지
  use_case: string | null // 이걸 배우면 현장에서 어디에 쓰나 한 줄 (docs/specs/spec_set_use_case.md)
  unit_id: number | null
  unit_title: string | null
  unit_order: number | null
  quest_count: number
  terminal_count: number // 실습 문제 수, 함수 문제 포함 (세트 라벨을 실제 구성으로 정한다)
  code_count?: number // 그중 편집기로 푸는 함수 문제 수
  first_xp: number // 처음 끝내면 얻는 XP (서버가 계산)
}