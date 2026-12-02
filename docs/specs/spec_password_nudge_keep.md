# 명세 — "이대로 쓸게요"를 서버에 저장 (2026-12-02)

## 배경

처음 받은 비밀번호를 안 바꾼 학습자에게 홈에서 안내 띠를 띄운다(2026-11-30, `PasswordNudge.tsx`). 띠의 "이대로 쓸게요"는 다시 띄우지 않겠다는 뜻인데, 지금은 브라우저 `localStorage`(`etude.password-nudge` = `keep`)에만 저장한다(`passwordNudgeRule.ts`). 그래서 다른 PC·브라우저·시크릿 창에서 들어오면 다시 뜬다. 학습자는 "분명히 안 보겠다고 했는데 또 뜬다"고 느낀다.

또 이 키는 사용자를 구분하지 않아서, 같은 브라우저에서 다른 계정으로 로그인하면 앞 사람의 선택을 따라간다.

## 범위

- "이대로 쓸게요"를 계정에 저장해 어느 기기에서도 다시 뜨지 않게 한다.
- 이미 이 브라우저에서 "이대로 쓸게요"를 누른 사람의 선택을 서버로 한 번 옮긴다.

범위 밖:

- "나중에"(7일 숨김)는 지금처럼 브라우저에만 둔다. 잠깐 미루는 선택이라 다른 기기에서 한 번 더 보이는 비용이 작고, 서버에 두면 시각 컬럼과 만료 규칙이 하나 더 생긴다.
- 관리자 통계에 "이대로 쓸게요" 인원을 넣지 않는다(필요하면 별도 작업).
- 비밀번호 변경을 강제하지 않는다(기존 방침 그대로).

## 결정

| 항목 | 결정 | 이유 |
|---|---|---|
| 저장 위치 | `user.password_nudge_kept_at DATETIME NULL` | 누른 시각이 남으면 나중에 통계에도 쓸 수 있다. 불리언보다 정보가 많고 비용은 같다. `password_changed_at` 과 같은 모양. |
| 관리자 초기화 | `password_nudge_kept_at` 도 NULL 로 되돌린다 | 관리자가 새 임시 비밀번호를 줬으므로 "바꾸세요" 안내를 다시 받는 게 맞다. `password_changed_at` 을 NULL 로 되돌리는 것과 같은 이유. |
| 본인이 비밀번호를 바꿈 | `password_nudge_kept_at` 은 건드리지 않는다 | 바꾼 사람에게는 어차피 띠가 뜨지 않는다(`changed = true`). |
| 읽기 API | 기존 `GET /me/password-status` 응답에 `kept: boolean` 을 더한다 | 화면이 이미 이 호출로 띠를 띄울지 정한다. 새 호출을 만들지 않는다. 필드 추가라 기존 호출자는 영향 없다. |
| 쓰기 API | `PUT /me/password-nudge/keep` (본문 없음, 응답 `{ ok: true }`) | 본인 계정에만 쓴다(토큰의 사용자). 여러 번 불러도 결과가 같다(이미 값이 있으면 시각을 바꾸지 않는다). |
| 기존 브라우저 기록 옮기기 | 화면이 상태를 받았을 때 `localStorage` 가 `keep` 이고 서버가 `kept: false` 이면 쓰기 API 를 한 번 부르고, 성공하면 `localStorage` 의 `keep` 을 지운다 | 이미 누른 사람이 다른 기기에서 다시 보지 않게 한다. 지운 뒤에는 서버 값만 기준이 된다(단일 출처). |
| 옮기기의 한계 | 다른 계정이 남긴 `keep` 도 지금 로그인한 계정으로 옮겨진다 | 키에 사용자 구분이 없던 기존 한계다. 계정 공유 PC 는 드물고, 결과는 안내 띠 하나가 안 뜨는 것뿐이다. |

## 동작 (화면)

띠는 다음이 모두 참일 때만 뜬다.

1. 서버 `changed` 가 `false`
2. 서버 `kept` 가 `false`
3. 브라우저의 "나중에" 기한이 지났거나 없음
4. 비밀번호 바꾸기 창이 닫혀 있음

"이대로 쓸게요"를 누르면 띠를 바로 닫고 쓰기 API 를 부른다. 실패하면 이번 화면에서는 닫힌 채로 두고, 다음 접속 때 다시 뜬다(브라우저에 `keep` 을 남겨 두어 다음 접속 때 옮기기를 다시 시도한다).

상태 호출이 실패하면 지금처럼 띠를 띄우지 않는다(`passwordChanged` 기본값 `true` 유지).

## 스키마

```sql
ALTER TABLE user ADD COLUMN IF NOT EXISTS password_nudge_kept_at DATETIME NULL;
```

- 새 DB: `backend/db/00_schema.sql` 의 `user` 에 같은 컬럼을 넣는다.
- 운영 DB: `backend/db/migrations/2026-12-02_password_nudge_keep.sql`. 컬럼 추가만 한다(UPDATE·DELETE 없음). 기존 계정은 NULL 로 시작한다. 다시 실행해도 같다.

## API 계약

| 호출 | 인증 | 요청 | 응답 |
|---|---|---|---|
| `GET /me/password-status` | 로그인 | 없음 | `{ changed: boolean, kept: boolean }` (`kept` 추가) |
| `PUT /me/password-nudge/keep` | 로그인 | 없음 | `{ ok: true }`. 토큰 없음·만료는 기존 인증 미들웨어대로 401 |

## 수용 조건

1. `PUT /me/password-nudge/keep` 를 부르면 그 사용자의 `password_nudge_kept_at` 이 현재 시각이 되고, 다른 사용자의 값은 바뀌지 않는다.
2. 이미 값이 있는 사용자가 다시 부르면 성공(`{ ok: true }`)하고 시각은 처음 값 그대로다.
3. 토큰 없이 부르면 401 이고 DB 는 바뀌지 않는다.
4. `GET /me/password-status` 는 `kept` 를 돌려준다(값이 있으면 `true`, NULL 이면 `false`). `changed` 는 기존과 같다.
5. 관리자가 비밀번호를 초기화하면 `password_nudge_kept_at` 이 NULL 이 된다.
6. 화면: 서버 `kept: true` 이면 브라우저 기록이 없어도 띠가 뜨지 않는다. 브라우저에 `keep` 이 있고 서버가 `kept: false` 이면 쓰기 API 를 한 번 부르고, 성공하면 브라우저의 `keep` 을 지운다. (띠 표시 판단은 순수 함수로 빼서 테스트한다.)
7. 마이그레이션은 컬럼 추가만 하고 다시 실행해도 오류가 없다. `00_schema.sql` 의 정의와 같다.

## 검증

- 백엔드: vitest(라우트·서비스, 기존 `password-status.routes.test.ts`·`login-record.test.ts` 방식의 메모리 DB).
- 화면 규칙: `tsx --test frontend/src/components/passwordNudgeRule.test.ts`.
- 운영: 배포 뒤 마이그레이션 적용 기록 확인, 한 계정으로 두 브라우저에서 띠가 한 번만 뜨는지 사용자 확인(`미검증·추정` 으로 남긴다).
