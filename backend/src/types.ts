export interface QuestSet {
  id: number
  title: string
  description: string
  sandbox_type: string
  category: string
  is_review: boolean
  time_limit_sec: number | null
  icon: string | null // 홈의 세트 길에 보이는 이모지
  use_case: string | null // 이걸 배우면 현장에서 어디에 쓰나 한 줄 (docs/specs/spec_set_use_case.md)
  unit_id: number | null
  unit_title: string | null
  unit_order: number | null
}

export interface Quest {
  id: number
  title: string
  description: string
  has_hint: boolean // 힌트·풀이 글은 보내지 않는다. 글은 POST /quest-sets/:id/aid (docs/specs/spec_anti_cheat.md)
  has_solution: boolean
  setup_cmd: string[] | null
  // 객관식이면 'choice' 와 선택지만 내보낸다. 정답과 해설은 서버만 안다 (docs/specs/spec_quiz_sets.md).
  kind: 'terminal' | 'choice'
  choices: string[] | null
  // 조건별 채점 결과를 보여 줄 조건의 이름들 (없으면 null)
  check_labels: string[] | null
  // 실습 문제에서 학습 순서상 처음 나오는 명령과 한 줄 뜻 (docs/specs/spec_first_seen_terms.md)
  first_seen: Array<{ term: string; text: string }>
  // 함수 문제의 공개 값 (docs/specs/spec_code_editor_quests.md). 파일 경로와 실행 명령은 보내지 않는다. 편집기 문제가 아니면 null
  editor: { examples: Array<{ input: Array<[string, string]>; output: string; why: string }>; starter: string } | null
  // 파일 편집기 문제의 고칠 파일과 실행 명령 (docs/specs/spec_file_editor_quests.md). 아니면 null
  file_editor: { files: string[]; runs: string[] } | null
}