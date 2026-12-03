# 운영 가이드 — 피드백 수집 및 반영 사이클

## 목적

배포 후 팀원들이 남긴 피드백을 로컬에서 꺼내와 Claude Code와 함께 분석하고 개선 작업으로 연결하는 흐름을 정리한다.

---

## 전체 흐름

```
1. 서버에서 피드백 가져오기  →  feedback.json (로컬)
2. Claude Code와 함께 분석  →  개선 항목 정리
3. 코드 수정 + 재배포
4. 처리한 피드백의 첨부 이미지 삭제
```

---

## Step 1~2. 피드백 가져오기

관리자 로그인이 필요하다. 스크립트는 비밀번호를 인자로 받지 않고(히스토리에 남기지 않는다) 입력창에서 받는다. 환경 변수 `ETUDE_ADMIN_PASSWORD` 가 설정돼 있으면 입력창을 건너뛰므로, Claude Code 가 가져오기부터 진행할 수 있다. 이 값은 `~/.zshrc` 같은 개인 설정에만 두고 저장소·문서에는 적지 않는다. 설정하면 Claude Code 세션이 관리자 권한을 쓸 수 있게 되므로 신뢰하는 개발 PC 에서만 쓴다.

### 환경 변수로 비밀번호 설정하기 (선택, 한 번만)

입력창 없이 Claude Code 가 가져오기부터 진행하게 하려면 다음 순서로 설정한다.

1. 편집기로 `~/.zshrc` 를 열어 맨 아래에 한 줄을 추가한다.

   ```bash
   export ETUDE_ADMIN_PASSWORD='관리자 비밀번호'
   ```

   - 터미널에서 `export ...` 를 직접 입력하지 않는다. 명령이 셸 히스토리에 남는다. 반드시 파일을 편집기로 연다.
   - 비밀번호에 `'` 가 들어 있으면 `'\''` 로 바꿔 적는다.
   - `~/.zshrc` 는 저장소 밖 개인 설정이므로 커밋되지 않는다. 이 값을 저장소·문서·`.env*` 에 적지 않는다.
2. 새 터미널을 열고 값이 들어갔는지만 확인한다. 값 자체는 출력하지 않는다.

   ```bash
   [ -n "$ETUDE_ADMIN_PASSWORD" ] && echo 설정됨 || echo 없음
   ```
3. Claude Code 를 새로 시작한다. 이미 떠 있던 세션은 환경 변수를 다시 읽지 않는다.
4. 이후 "피드백 가져와서 분석해줘"라고 요청하면 `fetch-feedback.sh` 를 입력창 없이 실행한다. 서버 주소와 관리자 이메일은 요청에 함께 적는다.

해제하려면 `~/.zshrc` 에서 그 줄을 지우고 새 터미널·새 세션을 시작한다. 관리자 비밀번호를 바꾸면 이 줄도 같이 바꾼다. 이 설정이 있는 동안은 Claude Code 세션이 관리자 권한을 쓸 수 있으므로 신뢰하는 개발 PC 에서만 쓴다.

### 실행

```bash
bash backend/http/fetch-feedback.sh https://{서버 도메인} {관리자 이메일}
# 비밀번호 입력 후: 저장 완료: feedback.json (12건)
# (환경 변수를 설정했다면 입력창 없이 바로 저장된다)
```

- `feedback.json`은 저장소 루트에 생기고 `.gitignore`(`feedback*.json`)로 커밋되지 않는다. 개인 정보가 있을 수 있어 로컬에서만 읽는다.
- 저장 위치를 바꾸려면 `FEEDBACK_OUT=경로`를 앞에 붙인다.
- 건수가 `0`이면 아직 피드백이 없는 것이고, 로그인 실패 메시지가 나오면 주소·계정을 확인한다.

피드백 한 건의 필드: `id`, `userName`, `page`(제출 시점 화면), `questSetTitle`, `questTitle`, `body`, `createdAt`, `attachments`(첨부 이미지 목록), `localFiles`(내려받은 이미지의 로컬 경로), `questSetId`·`questId`, `status`(처리 상태 `new`·`checked`·`fixing`·`done`), `statusChangedAt`. 이미 `done` 인 글은 다시 분석하지 않아도 된다.

**관리자 화면 (2026-12-03):** 스크립트 없이 관리자 화면의 "피드백" 탭에서 목록·첨부 이미지를 보고 처리 상태를 바꿀 수 있다 (`docs/specs/spec_admin_feedback.md`).

**첨부 이미지:** 로그인한 사용자는 피드백에 스크린샷을 최대 3장 붙일 수 있다. 스크립트가 이미지를 `feedback_images/` 에 함께 내려받고(`.gitignore` 로 커밋되지 않는다. 저장 위치는 `FEEDBACK_IMAGES_OUT=경로`), `localFiles` 에 경로를 적어 둔다. Claude Code 에게 그 파일을 열어 보게 하면 된다. 스크린샷에 개인 정보가 있을 수 있으니 로컬에서만 읽는다.

---

## Step 3. Claude Code와 분석

`feedback.json`을 열고 요청한다:

```
feedback.json 읽고 아래 분류로 정리해줘. 근거가 된 id를 같이 적어줘.
```

분류 기준:

| 분류 | 예 | 해결 방식 |
|------|----|----------|
| 채점 오류 | "정답을 해도 실패", "이미 통과로 나옴" | 채점 검증 러너로 재현 → 퀘스트 SQL 수정 → 러너로 재검증 ([명세](../specs/spec_grading_verification.md)) |
| 지문·힌트 | "지문이 모호", "힌트가 어렵다" | 퀘스트 SQL 수정 (콘텐츠) |
| 환경·연결 | "터미널이 안 열림", "준비 중에서 멈춤" | 서버 로그 확인 → 원인 파악 후 수정. 여러 단계 거친 문제는 `troubleshooting_*.md`로 기록 |
| 화면·사용성 | "버튼을 못 찾겠다" | 프론트 수정 |
| 기능 요청 | "이런 퀘스트가 있으면" | 로드맵에 반영할지 사용자가 정한다 |

중요도는 **얼마나 많은 사람이 겪는지**와 **퀘스트를 풀 수 없게 막는지**로 정한다. 한 명의 취향 의견보다 여러 명이 겪는 막힘을 먼저 본다.

특정 화면이나 퀘스트에 집중할 때:

```
feedback.json에서 page가 "quest"인 항목만 정리해줘
```

---

## Step 4. 하나씩 고치고 반영

1. 분석 결과에서 순번을 정한다 (사용자가 최종 결정).
2. 항목마다: 재현 → 수정 → 확인 → 사용자 확인 후 커밋 (기능 변경은 사용자가 결과를 확인하기 전에 커밋하지 않는다).
3. 한 묶음이 끝나면 서버에 반영한다.

```bash
# 서버에서
cd ~/etude
git pull

# 프론트 변경 시
cd frontend && npm run build && cd ..

# 재시작 (.env.prod를 고쳤다면 반드시 --build)
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --build backend
```

배포 후에는 [배포 직후 체크리스트](guide_post_deploy_checklist.md)를 훑는다.

---

## Step 5. 처리한 이미지 삭제

피드백을 처리했으면 서버의 이미지를 지운다. 글(body)은 남는다. **지울 피드백 id 를 직접 적어야 하며** 전체 삭제는 하지 않는다.

```bash
bash backend/http/delete-feedback-images.sh https://{서버 도메인} {관리자 이메일} 12 15 21
# 비밀번호 입력 후: 피드백 12 의 이미지를 지웠습니다. ...
```

잊어도 괜찮다. 첨부 후 30일(`FEEDBACK_ATTACHMENT_RETENTION_DAYS`)이 지난 이미지는 서버가 기동할 때와 24시간마다 자동으로 지운다. 로컬에 내려받은 `feedback_images/` 는 직접 지운다.
