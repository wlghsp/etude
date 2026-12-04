# 관리자 피드백 확인 화면

## 배경

학습자가 남긴 피드백(문제 오류 신고, 불편 사항)은 `feedback` 테이블에 쌓이지만, 지금은 관리자가 스크립트(`backend/http/fetch-feedback.sh`)로 JSON 을 받아 봐야 한다(`docs/ops/guide_feedback_review.md`). 어떤 글을 이미 확인했고 고쳤는지 남는 곳이 없다. 공개 사용자를 받기 전에 피드백을 한곳에서 보고 처리 상태를 표시해 콘텐츠 품질을 관리하려고 한다 (Jiho, 2026-12-03).

## 범위

- 피드백마다 처리 상태 하나를 둔다: `new`(새 글) → `checked`(확인) → `fixing`(수정 중) → `done`(완료). 순서는 강제하지 않는다. 관리자가 어느 상태로든 바꿀 수 있다(잘못 누른 것을 되돌릴 수 있게).
- 관리자 화면에 "피드백" 탭을 더한다. 최신순 목록, 상태별 거르기(건수 표시), 글마다 상태 바꾸기, 첨부 이미지 보기.
- 기존 피드백은 모두 `new` 로 시작한다.

범위 밖: 관리자 메모, 처리 담당자·변경 이력, 작성자에게 알림, 피드백 글 삭제, 페이지 나누기(지금 건수가 적다. 수백 건이 넘으면 다시 본다).

## DB

```sql
ALTER TABLE feedback ADD COLUMN IF NOT EXISTS status VARCHAR(10) NOT NULL DEFAULT 'new';
ALTER TABLE feedback ADD COLUMN IF NOT EXISTS status_changed_at DATETIME NULL;  -- 상태를 마지막으로 바꾼 시각. 새 글은 NULL
```

값 검사는 서버가 한다(허용 값 4개). 마이그레이션 `backend/db/migrations/2026-12-03_feedback_status.sql`, 새 설치용 `00_schema.sql` 에도 같은 열을 둔다.

## API (관리자 전용, `adminMiddleware`)

- `GET /admin/feedback`: 기존 응답에 `status`, `statusChangedAt`, `questSetId`, `questId` 를 더한다. 나머지는 그대로(스크립트 호환).
- `PATCH /admin/feedback/:id/status` 본문 `{ "status": "checked" }`
  - 허용 값이 아니면 400, `id` 가 정수가 아니면 400, 없는 피드백이면 404, 성공하면 `{ ok: true }`.
  - 상태와 `status_changed_at = NOW()` 를 함께 바꾼다.

## 화면

- 관리자 화면 탭: 이용 통계 / 접근 관리 / **피드백**.
- 위에 거르기 버튼: `처리 전`(새 글+확인+수정 중, 기본값) · `새 글` · `확인` · `수정 중` · `완료` · `전체`, 각각 건수.
- 글 카드: 작성 시각, 화면(page), 세트·문제 제목(있으면 `#세트번호`), 작성자(없으면 "익명·비로그인"), 본문(줄바꿈 유지), 첨부 이미지 썸네일(누르면 크게), 상태 버튼 4개.
- 상태를 바꾸면 바로 목록에 반영하고, 실패하면 원래 상태로 돌리고 오류를 보인다.
- 폰(360px)에서도 가로로 넘치지 않는다.

## 수용 조건

1. 관리자는 `GET /admin/feedback` 에서 글마다 `status`(기본 `new`)를 받는다.
2. 관리자는 `PATCH /admin/feedback/:id/status` 로 상태를 4개 값 중 하나로 바꿀 수 있고, 다시 읽으면 바뀐 값이 나온다.
3. 허용되지 않은 값·잘못된 id 는 400, 없는 id 는 404 이고 DB 를 바꾸지 않는다.
4. member 는 403, 토큰이 없으면 401 이다.
5. 화면에서 거르기 건수가 목록과 맞고, 상태를 바꾸면 해당 글이 거르기에 맞게 옮겨 간다.
