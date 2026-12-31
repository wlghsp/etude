CREATE TABLE sandbox (
  type        VARCHAR(20) PRIMARY KEY,
  image       VARCHAR(100) NOT NULL,
  binds       JSON,
  persistent  BOOLEAN NOT NULL DEFAULT FALSE,
  description TEXT
);

CREATE TABLE unit (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  category      VARCHAR(50) NOT NULL,
  title         VARCHAR(100) NOT NULL,
  display_order INT NOT NULL DEFAULT 0
);
CREATE TABLE quest_set (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  title        VARCHAR(200) NOT NULL,
  description  TEXT,
  sandbox_type VARCHAR(20) NOT NULL DEFAULT 'linux',
  category     VARCHAR(50) NOT NULL DEFAULT '기타',
  is_public    BOOLEAN NOT NULL DEFAULT TRUE,
  display_order INT NOT NULL DEFAULT 0,
  unit_id      INT NULL,
  is_review    BOOLEAN NOT NULL DEFAULT FALSE,
  icon         VARCHAR(16) NULL, -- 홈의 세트 길에 보이는 이모지 (마이그레이션으로 정한다)
  time_limit_sec INT NULL, -- 시험형 세트의 제한 시간(초). NULL 이면 제한 없음
  is_advanced  BOOLEAN NOT NULL DEFAULT FALSE, -- 심화 세트: 추천에서 뒤로, 단원 완료 판정에서 제외 (docs/specs/spec_advanced_sets.md)
  use_case     VARCHAR(255) NULL, -- 이걸 배우면 현장에서 어디에 쓰나 한 줄. 첫 문제 위와 완료 화면에 보인다 (docs/specs/spec_set_use_case.md)
  FOREIGN KEY (sandbox_type) REFERENCES sandbox(type),
  FOREIGN KEY (unit_id) REFERENCES unit(id)
);

CREATE TABLE quest (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  quest_set_id INT NOT NULL,
  order_index  INT NOT NULL DEFAULT 0,
  title        VARCHAR(200) NOT NULL,
  description  TEXT NOT NULL,
  hint         TEXT,
  solution     TEXT,
  setup_cmd    JSON,
  grade_cmd    JSON NOT NULL,
  -- 객관식 퀴즈(docs/specs/spec_quiz_sets.md): kind='choice' 이면 choices/answer_index/explanation 을 쓰고 grade_cmd 는 []
  kind         VARCHAR(10) NOT NULL DEFAULT 'terminal',
  choices      JSON NULL,
  answer_index INT NULL,
  explanation  TEXT NULL,
  -- 순서 맞추기(order)·빈칸 채우기(fill) (docs/specs/spec_question_types.md): answer_spec 은 서버 전용 정답, template 은 빈칸이 {0} {1} 로 표시된 명령 줄
  answer_spec  JSON NULL,
  template     TEXT NULL,
  -- 참고 공식 문서 링크 [{title, url}] (https 만): 문제 화면 위쪽에 보인다 (docs/specs/spec_question_docs.md)
  docs         JSON NULL,
  -- 조건별 채점(docs/specs/spec_grade_checks.md): [{label, cmd}]. 없으면 grade_cmd 하나로 채점한다.
  checks       JSON NULL,
  -- 함수 문제(docs/specs/spec_code_editor_quests.md): {file, run, starter, examples}. 있으면 터미널 대신 편집기로 푼다. file·run 은 서버 전용
  code_editor  JSON NULL,
  FOREIGN KEY (quest_set_id) REFERENCES quest_set(id)
);

CREATE TABLE user (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  email      VARCHAR(200) NOT NULL UNIQUE,
  password   VARCHAR(200) NOT NULL,
  role       ENUM('member', 'admin') NOT NULL DEFAULT 'member',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  password_changed_at DATETIME NULL, -- 본인이 비밀번호를 바꾼 시각 (관리자 초기화 시 NULL)
  password_nudge_kept_at DATETIME NULL, -- 비밀번호 안내 띠에서 "이대로 쓸게요"를 누른 시각 (관리자 초기화 시 NULL)
  is_guest   BOOLEAN NOT NULL DEFAULT FALSE -- 손님 계정: 학습자끼리 보는 순위·명예의 전당·소식·팀 목표에서 빠진다 (docs/specs/spec_guest_account.md)
);

-- 로그인 성공 기록 (docs/specs/spec_login_record.md)
CREATE TABLE login_event (
  id           BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  logged_in_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_login_event_time (logged_in_at),
  INDEX idx_login_event_user (user_id),
  FOREIGN KEY (user_id) REFERENCES user(id)
);

CREATE TABLE quest_set_access (
  quest_set_id INT NOT NULL,
  user_id      INT NOT NULL,
  granted_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (quest_set_id, user_id),
  FOREIGN KEY (quest_set_id) REFERENCES quest_set(id),
  FOREIGN KEY (user_id)      REFERENCES user(id)
);

-- 대분류 공개 제어. 행이 없으면 공개로 본다. (docs/specs/spec_visibility_categories.md)
CREATE TABLE category_setting (
  category  VARCHAR(50) PRIMARY KEY,
  is_public BOOLEAN NOT NULL DEFAULT TRUE
);
-- 분야별 XP 배율 (docs/specs/spec_xp_rules_v3.md). 표에 없는 분야는 1.0. 콘텐츠 규칙이라 새 설치용 스냅샷에 들어간다.
CREATE TABLE category_xp_weight (
  category  VARCHAR(50) PRIMARY KEY,
  xp_weight DECIMAL(3,2) NOT NULL DEFAULT 1.00
);
CREATE TABLE category_access (
  category   VARCHAR(50) NOT NULL,
  user_id    INT NOT NULL,
  granted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (category, user_id),
  FOREIGN KEY (user_id) REFERENCES user(id)
);

-- 중복 허용 — 반복 시도가 쌓이는 구조 (Phase 9 분석의 원본 데이터)
CREATE TABLE quest_attempt (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  user_id        INT NOT NULL,
  quest_id       INT NOT NULL,
  quest_set_id   INT NOT NULL,
  session_id     VARCHAR(36) NOT NULL,
  elapsed_sec    INT,
  hint_used      BOOLEAN NOT NULL DEFAULT FALSE,
  solution_used  BOOLEAN NOT NULL DEFAULT FALSE,
  passed         BOOLEAN NOT NULL DEFAULT FALSE,
  attempted_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id)      REFERENCES user(id),
  FOREIGN KEY (quest_id)     REFERENCES quest(id),
  FOREIGN KEY (quest_set_id) REFERENCES quest_set(id)
);

CREATE TABLE IF NOT EXISTS feedback (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT,
  page         VARCHAR(100),
  quest_id     INT,
  quest_set_id INT,
  body         TEXT NOT NULL,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  status       VARCHAR(10) NOT NULL DEFAULT 'new' COMMENT '처리 상태 new/checked/fixing/done (docs/specs/spec_admin_feedback.md)',
  status_changed_at DATETIME NULL COMMENT '상태를 마지막으로 바꾼 시각',
  FOREIGN KEY (user_id) REFERENCES user(id)
);

-- 피드백 스크린샷. 파일은 FEEDBACK_UPLOAD_DIR 에 두고 여기에는 서버가 만든 파일명만 둔다 (docs/specs/spec_feedback_attachments.md).
CREATE TABLE IF NOT EXISTS feedback_attachment (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  feedback_id INT NOT NULL,
  stored_name VARCHAR(100) NOT NULL,
  mime        VARCHAR(50) NOT NULL,
  size_bytes  INT NOT NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (feedback_id) REFERENCES feedback(id) ON DELETE CASCADE
);

-- 힌트·풀이 사용 기록: 서버가 힌트·풀이 글을 내줄 때 남긴다 (docs/specs/spec_anti_cheat.md)
CREATE TABLE IF NOT EXISTS quest_aid (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  quest_id     INT NOT NULL,
  quest_set_id INT NOT NULL,
  session_id   VARCHAR(36) NOT NULL,
  kind         ENUM('hint', 'solution') NOT NULL,
  used_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_quest_aid (user_id, quest_id, session_id, kind),
  KEY idx_quest_aid_set (user_id, quest_set_id)
  -- 외래 키는 두지 않는다 (set_completion 과 같은 이유: 환경마다 id 타입이 달라 맞추기 어렵고, 서버가 검증한 뒤에만 쓴다)
);

-- 터미널 붙여넣기 기록: 관리자 의심 신호용, 글자 수만 (docs/specs/spec_anti_cheat.md 4절)
CREATE TABLE IF NOT EXISTS terminal_paste (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  quest_id     INT NOT NULL,
  quest_set_id INT NOT NULL,
  chars        INT NOT NULL,
  pasted_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_terminal_paste_user (user_id, pasted_at)
);

-- 세트 완료 기록: 한 번 입장해서 세트의 모든 퀘스트를 통과하면 1건. 서버가 quest_attempt 로 확인한 뒤에만 저장한다.
CREATE TABLE IF NOT EXISTS set_completion (
  id                  INT AUTO_INCREMENT PRIMARY KEY,
  user_id             INT NOT NULL,
  quest_set_id        INT NOT NULL,
  session_id          VARCHAR(36) NOT NULL,
  completed_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  quest_count         INT NOT NULL,
  total_seconds       INT NOT NULL,
  hint_free_count     INT NOT NULL,
  solution_free_count INT NOT NULL,
  terminal_count      INT NULL COMMENT '완료할 때 세트의 실습(터미널) 문제 수 (XP 2판)',
  first_try_count     INT NULL COMMENT '첫 시도에 맞힌 문제 수 (XP 2판)',
  choice_count        INT NULL COMMENT '완료할 때 세트의 객관식 문제 수 (XP 3판)',
  detail              JSON,
  UNIQUE KEY uq_set_completion_session (user_id, quest_set_id, session_id),
  KEY idx_set_completion_set (quest_set_id)
  -- 외래 키는 두지 않는다: 기존 테이블의 id 타입(INT/BIGINT)이 환경마다 달라 맞추기 어렵고, 이 값은 서버가 검증한 뒤에만 쓴다.
);

-- 활동 피드(docs/specs/spec_activity_feed.md): 좋아요, 댓글, 소식 탭을 마지막으로 본 시각. 외래 키는 두지 않는다 (set_completion 과 같은 이유).
CREATE TABLE IF NOT EXISTS feed_like (
  completion_id INT NOT NULL,
  user_id       INT NOT NULL,
  kind          VARCHAR(10) NOT NULL DEFAULT 'like', -- 반응 종류: like, clap, strong, fire + laugh, mindblown, party, eyes (한 사람이 여러 종류를 달 수 있다)
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (completion_id, user_id, kind),
  KEY idx_feed_like_user (user_id, created_at)
);
CREATE TABLE IF NOT EXISTS feed_comment (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  completion_id INT NOT NULL,
  user_id       INT NOT NULL,
  body          VARCHAR(300) NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at    DATETIME NULL,
  KEY idx_feed_comment_completion (completion_id, created_at),
  KEY idx_feed_comment_user (user_id, created_at)
);
CREATE TABLE IF NOT EXISTS feed_seen (
  user_id INT PRIMARY KEY,
  seen_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 시간 제한 세트(시험형)의 시작 시각: 서버가 기록하고 마감을 판단한다. 외래 키는 두지 않는다 (set_completion 과 같은 이유). docs/specs/spec_units.md
CREATE TABLE IF NOT EXISTS set_run (
  user_id      INT NOT NULL,
  quest_set_id INT NOT NULL,
  session_id   VARCHAR(36) NOT NULL,
  started_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at  DATETIME NULL, -- 마감 전에 스스로 마친 시각 (docs/specs/spec_coding_interview.md)
  PRIMARY KEY (user_id, quest_set_id, session_id)
);

-- 계산 훈련의 유형별 기록 (docs/specs/spec_drill.md)
CREATE TABLE IF NOT EXISTS drill_progress (
  user_id    INT NOT NULL,
  skill      VARCHAR(40) NOT NULL,
  box        TINYINT NOT NULL DEFAULT 0 COMMENT '단계 0~5. 오를수록 오래 뒤에 다시 나온다',
  due_on     DATE NOT NULL COMMENT '다시 볼 날 (한국 날짜)',
  attempts   INT NOT NULL DEFAULT 0,
  correct    INT NOT NULL DEFAULT 0,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, skill)
  -- 외래 키는 두지 않는다 (set_completion 과 같은 이유)
);

-- 토플 연습 기록, 관리자만 쓴다 (docs/specs/spec_toefl.md)
CREATE TABLE IF NOT EXISTS toefl_attempt (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  item       VARCHAR(40) NOT NULL COMMENT '문제 key (backend/src/services/toefl)',
  correct    SMALLINT NOT NULL,
  total      SMALLINT NOT NULL,
  answer     TEXT NULL COMMENT '이메일·토론에 쓴 글',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_user_item (user_id, item, id)
  -- 외래 키는 두지 않는다 (drill_progress 와 같은 이유)
);
