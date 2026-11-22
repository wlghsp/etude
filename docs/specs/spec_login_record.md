# 명세 — 로그인 기록과 비밀번호 변경 시각 (2026-11-22)

## 배경

11/23~27 에 팀·타 조직 24명 내외에게 계정 안내 메일을 보내 공개한다. 공개 뒤 성과 지표(첫 접속 인원, 주간 활성 인원, 완료 세트 수, 학습 시간, 피드백 건수)를 재야 한다.

문제 시도(`quest_attempt`), 세트 시작(`set_run`), 세트 완료(`set_completion`), 피드백(`feedback`)은 이미 기록된다. 없는 것은 두 가지다.

- 로그인 시각: 첫 접속 인원, 로그인 기준 활성 인원을 셀 수 없다.
- 비밀번호 변경 여부: 공통 초기 비밀번호를 본인이 바꿨는지 알 수 없다.

이 명세는 이 두 기록만 다룬다. 관리자 통계 API·화면은 다음 조각(별도 명세)이다.

## 결정

| 항목 | 결정 | 이유 |
|---|---|---|
| 로그인 기록 방식 | 이력 테이블 `login_event` (로그인 성공마다 한 줄) | 첫 접속은 `MIN`, 지난 주별 로그인 활성 인원도 나중에 계산할 수 있다. `user` 에 첫·마지막 시각만 두면 "지금 기준 최근 7일"만 셀 수 있다. 사용자 24명이라 양은 문제없다. |
| 비밀번호 변경 시각 | `user.password_changed_at` (NULL 허용) | 본인이 바꾼 시각만 기록한다. |
| 관리자 초기화 | `password_changed_at` 를 NULL 로 되돌린다 | 관리자가 정한 비밀번호로 돌아갔으므로 "아직 본인이 안 바꿈"으로 다시 센다. |

## 제약

- **기존 데이터는 건드리지 않는다.** 마이그레이션은 테이블·컬럼 추가만 한다(UPDATE·DELETE 없음). 기존 계정의 `password_changed_at` 는 NULL 로 시작한다. 공개 전의 변경 이력은 알 수 없으므로 채우지 않는다.
- **로그인 실패는 기록하지 않는다.** 없는 이메일이 남지 않게 한다.
- **기록 실패가 로그인을 막지 않는다.** `login_event` 저장에 실패해도 토큰은 발급하고 서버 로그만 남긴다.
- **API 계약은 바뀌지 않는다.** `/auth/login`, `/me/password`, 관리자 비밀번호 초기화의 요청·응답 형식은 그대로다.
- 토큰이 24시간 유지되므로 "로그인"은 "방문"보다 적게 잡힌다. 학습 기준 활성 인원은 기존 `quest_attempt` 로 센다(다음 조각).
- 시각은 다른 테이블과 같이 DB 의 현재 시각(`NOW()` / `CURRENT_TIMESTAMP`)을 쓴다.

## 스키마

```sql
CREATE TABLE login_event (
  id           BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  logged_in_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_login_event_time (logged_in_at),
  INDEX idx_login_event_user (user_id),
  FOREIGN KEY (user_id) REFERENCES user(id)
);

ALTER TABLE user ADD COLUMN password_changed_at DATETIME NULL;
```

- 새 DB: `backend/db/00_schema.sql` 에 같은 정의를 넣는다(새 DB 는 `--baseline` 으로 마이그레이션을 건너뛴다).
- 운영 DB: `backend/db/migrations/2026-11-22_login_record.sql` (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS` 로 다시 실행해도 같다).
- 계정 삭제 기능이 없어 외래키에 `ON DELETE` 동작은 두지 않는다.

## 수용 조건

1. 로그인에 성공하면 `login_event` 에 그 사용자의 줄이 한 줄 생긴다.
2. 로그인에 실패하면(없는 이메일, 틀린 비밀번호) `login_event` 에 아무것도 쓰지 않는다.
3. `login_event` 저장이 실패해도 로그인은 성공하고 토큰을 돌려준다.
4. 본인이 비밀번호를 바꾸면(`/me/password` 성공) `password_changed_at` 이 현재 시각이 된다. 현재 비밀번호가 틀려 실패하면 비밀번호도 시각도 바뀌지 않는다.
5. 관리자가 비밀번호를 초기화하면 `password_changed_at` 이 NULL 이 된다.
6. 마이그레이션은 테이블·컬럼 추가만 하고, 다시 실행해도 오류 없이 같은 결과다. `00_schema.sql` 의 정의와 같다.
