# 운영 가이드 — 팀원 계정 추가

가입 화면이 없다. 관리자가 API로 직접 계정을 만들어준다. 아래 순서대로 진행한다.

> 아래 예시에서 `{...}`로 표시된 부분은 전부 실제 값으로 바꿔서 넣는다는 뜻이다. **중괄호(`{}`) 자체는 입력값에 포함하지 않는다** — 중괄호까지 그대로 붙여넣으면 그 문자 그대로가 값으로 전송되어 실패한다.

---

## 1. 관리자 토큰 발급받기

관리자 계정(admin role)으로 로그인해 JWT 토큰을 받는다.

```bash
curl -X POST https://etudequest.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "실제비밀번호"}'
```

> `실제비밀번호` 자리에 진짜 비밀번호를 그대로 넣는다. 중괄호(`{}`)는 포함하지 않는다.

응답 예시:

```json
{"token": "eyJhbGciOiJIUzI1NiIs...", "name": "관리자", "role": "admin"}
```

이 `token` 값을 이후 명령에서 계속 사용한다. 아래에서는 `$ADMIN_TOKEN`으로 표기한다.

매번 복사하기 번거로우면 셸 변수로 저장해두면 편하다 (아래 코드블록만 복사해서 실행 — `>` 기호는 포함하지 않는다):

```bash
ADMIN_TOKEN=$(curl -s -X POST https://etudequest.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "실제비밀번호"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])")
```

> `실제비밀번호` 자리에 진짜 비밀번호를 그대로 넣는다. 중괄호(`{}`)는 포함하지 않는다 — 중괄호까지 넣으면 그 문자 그대로가 비밀번호로 전송되어 로그인이 실패한다.

---

## 2. 팀원 계정 생성

### 한 명만 만들 때

```bash
curl -X POST https://etudequest.com/admin/users \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "홍길동", "email": "hong@example.com", "password": "임시비밀번호"}'
```

- `role`은 별도로 지정하지 않으며 항상 `member`로 생성된다 (관리자 계정은 DB에서 직접 관리).
- 이메일은 로그인 ID로 쓰이므로 중복되지 않게 사내 이메일을 그대로 쓰는 걸 권장.
- 팀원은 로그인 후 사이드바의 "비밀번호 변경"에서 스스로 비밀번호를 바꿀 수 있다 (Phase 7i). 임시 비밀번호는 최초 로그인용으로만 안전하게 전달하면 된다.

### 여러 명을 한 번에 만들 때 — 이름/이메일만 준비하면 공통 초기 비밀번호로 생성

명단이 여러 명이면 **이름과 이메일만** 파일로 정리해두고, 스크립트가 전원 동일한 초기 비밀번호로 계정을 생성한다. 팀원은 로그인 후 사이드바의 "비밀번호 변경"에서 스스로 바꾸면 된다 (Phase 7i) — 랜덤 비밀번호를 팀원마다 따로 만들어 개별 전달하는 것보다 훨씬 간단하고, 전달 실수/오타 위험도 적다.

`users.txt` — 한 줄에 `이름,이메일` 형식으로 준비:

```
홍길동,hong@example.com
김철수,kim@example.com
이영희,lee@example.com
```

아래 스크립트를 실행하면 `users.txt`를 한 줄씩 읽어, 전원 동일한 초기 비밀번호로 계정을 생성한다. `INITIAL_PASSWORD`는 실행 전 직접 채워 넣는다 (이 문서에는 실제 값을 적지 않는다 — 커밋되는 문서에 평문 비밀번호를 남기지 않기 위함).

```bash
INITIAL_PASSWORD="{공통 초기 비밀번호}"

while IFS=, read -r name email || [ -n "$name" ]; do
  http_code=$(curl -s -o /tmp/create_user_resp.json -w "%{http_code}" -X POST https://etudequest.com/admin/users \
    -H "Authorization: Bearer $ADMIN_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"name\": \"$name\", \"email\": \"$email\", \"password\": \"$INITIAL_PASSWORD\"}")
  if [ "$http_code" = "200" ]; then
    echo "생성됨: $name ($email)"
  else
    echo "실패 ($http_code): $name ($email) — $(cat /tmp/create_user_resp.json)"
  fi
done < users.txt
```

이메일은 DB에 `UNIQUE` 제약이 걸려 있어 중복 등록은 막히지만, 지금 백엔드가 그 실패를 별도 처리하지 않아 500 에러로 응답한다 — 위 스크립트는 HTTP 상태 코드를 확인해 성공/실패를 명확히 구분해서 출력한다. 이미 등록된 이메일이 섞여 있어도 실패한 항목만 따로 확인할 수 있다.

`|| [ -n "$name" ]`는 `users.txt` 마지막 줄에 개행문자가 없어도 그 줄을 건너뛰지 않고 처리하기 위함이다 — `read`는 개행 기준으로 줄을 읽는데, 파일이 개행 없이 끝나면 마지막 줄에서 `read`가 실패로 처리되어 루프가 그 줄을 건너뛴다.

팀원들에게 접속 주소, 본인 이메일, 초기 비밀번호를 공지하고 **최초 로그인 후 반드시 비밀번호를 변경하도록 안내한다.**

> `users.txt`는 이메일 등 개인정보가 담기므로 git으로 관리하지 않는다 — 이 저장소의 `.gitignore`에 이미 등록되어 있다.

---

## 3. 비밀번호 재설정 (필요시)

팀원이 비밀번호를 잊었거나, 임시 비밀번호를 관리자가 강제로 바꿔주고 싶을 때.

```bash
curl -X PATCH https://etudequest.com/admin/users/{userId}/password \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"password": "{새 비밀번호}"}'
```

`{userId}`는 아래 4번(계정 목록 조회)으로 확인할 수 있다.

---

## 4. 계정 목록 확인

```bash
curl https://etudequest.com/admin/users \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

`member` role인 계정만 반환된다 (admin은 목록에서 제외됨 — role만으로 모든 세트에 접근 가능해 개별 관리 대상이 아니기 때문).

---

## 5. 퀘스트 세트 접근 권한 부여 (필요시)

일부 퀘스트 세트(사내 장애/작업 사례 등)는 기본 비공개이며 관리자가 유저별로 접근을 허용해야 보인다. 브라우저에서 관리자 계정으로 로그인 후 **관리자 화면 → 퀘스트 세트 접근 관리**에서 체크박스로 처리하는 게 curl보다 편하다.

curl로 하려면:

```bash
# 세트 공개 전환
curl -X PATCH https://etudequest.com/admin/quest-sets/{setId} \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_public": true}'

# 특정 유저에게 비공개 세트 접근 허용
curl -X POST https://etudequest.com/admin/quest-sets/{setId}/access \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"userId": {userId}}'
```

---

## 팀원에게 안내할 것

계정 생성 후 팀원에게 아래를 전달한다.

- 접속 주소: `https://etudequest.com`
- 이메일(로그인 ID)
- 임시 비밀번호
- (선택) 비밀번호를 안전한 경로로 전달했는지 확인 — curl 명령/응답에 평문 비밀번호가 남으므로 터미널 기록 관리에 주의
