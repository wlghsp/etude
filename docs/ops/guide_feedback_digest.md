# 운영 가이드 — 매일 아침 피드백 정리

매일 09:00 (KST) 예약 작업이 새 피드백을 정리해 프로젝트 채팅에 올린다 (Jiho, 2026-12-04). 클라우드 세션은 운영 사이트에 닿지 못해서, GitHub Actions 가 운영 서버에서 피드백을 읽어 결과 파일로 넘긴다.

## 흐름

1. 예약 작업이 `Feedback digest` 워크플로(`.github/workflows/feedback-digest.yml`)를 `ref=master` 로 실행한다.
2. 워크플로는 배포와 같은 시크릿(`SSH_HOST`·`SSH_USER`·`SSH_PRIVATE_KEY`)으로 서버에 ssh 접속해 `etude-db` 컨테이너에서 `scripts/feedback-digest/query.sql` 을 돌린다.
3. 결과 `feedback.json` 을 artifact `feedback-digest` 로 올린다 (3일 보존). 로그에는 건수만 찍는다.
4. 예약 작업이 artifact 를 내려받아 요약한다.

## 지키는 것

- **읽기만 한다.** 쿼리는 `START TRANSACTION READ ONLY` 안에서 돈다 (쓰기는 ERROR 1792 로 막힌다). 이 방어선은 SQL 파일에 있으므로 쿼리를 고칠 때도 읽기 전용 트랜잭션을 유지한다. 계정은 DB root 이다 (신뢰된 단일 개발자·비공개 저장소 기준. 더 조이려면 SELECT 전용 계정).
- **이메일은 내보내지 않는다.** 작성자는 이름만. 본문에 학습자가 쓴 개인 정보가 있을 수 있으니 artifact 는 짧게 보존한다.

## 결과 파일 (`feedback.json`)

배열 한 개. 범위는 최근 8일 글과 아직 `done` 이 아닌 글. 필드: `id`, `createdAtUtc`(UTC, `...Z`), `page`, `status`, `questSetId`, `questSetTitle`, `questId`, `questTitle`, `userName`(익명이면 null), `body`, `attachments`(첨부 이미지 수).

## 수동 실행

```bash
gh api -X POST repos/wlghsp/etude/actions/workflows/feedback-digest.yml/dispatches -f ref=master
```
