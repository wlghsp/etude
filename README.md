# Etude

인프라·DevOps 실무를 브라우저에서 직접 손으로 익히는 사내 실습 트레이닝 플랫폼입니다.

로그인하면 분야별 실습·퀴즈 세트가 나오고, 실습 문제는 브라우저 안의 터미널에서 실제 리눅스 컨테이너·Docker·k8s 환경을 다루며 풉니다. 서버가 결과를 자동으로 채점하고, 푼 만큼 XP·레벨·랭킹으로 쌓여 학습을 이어가게 합니다.

> 사내 구성원을 위해 운영 중인 서비스의 소스입니다. 가입 화면은 없고 계정은 관리자가 만듭니다.

---

## 주요 기능

- **브라우저 터미널 실습** — xterm.js + WebSocket 으로 문제마다 새로 뜨는 샌드박스 컨테이너에 접속합니다. 문제의 준비 명령(`setup_cmd`)이 환경을 만들고, 채점 명령(`grade_cmd`)이 결과를 확인합니다.
- **퀴즈** — 객관식, 빈칸 채우기, 순서 맞추기. 실습 세트와 섞여 단원 순서대로 나옵니다.
- **XP·레벨·랭킹** — 문제 유형·분야·난이도에 따라 XP 를 주고, 월간 랭킹과 명예의 전당으로 보여 줍니다. 힌트·풀이를 보지 않고 풀면 더 받고, 한 번이라도 틀린 퀴즈 문제는 XP 를 받지 못합니다.
- **연속 학습·소식** — 매일 학습 기록(스트릭), 레벨업·세트 완료 축하, 동료의 완료 소식과 반응.
- **관리자 화면** — 계정·세트 공개 범위 관리, 이용 통계, 학습자 피드백 처리.

## 분야

분야(카테고리) 아래 단원이 있고, 단원 아래 세트(문제 묶음)가 있습니다. 분야마다 공개 여부를 운영 DB 의 `category_setting` 테이블로 정하며, 이 글을 쓴 시점(2026-12)에 학습자에게 열려 있는 분야는 아래와 같습니다.

| 분야 | 다루는 것 (예) |
|------|----------------|
| 리눅스 | 파일·권한·프로세스, 텍스트 처리, 쉘 스크립트, systemd·운영과 장애 대응 |
| k8s | kubectl 기초, 워크로드와 설정, 스토리지·네트워크, Helm, 클러스터 운영·트러블슈팅 |
| 데이터베이스 | SQL, MariaDB 운영, 트랜잭션·동시성, 백업·복구와 복제, Redis |
| 도커 | 컨테이너 다루기, 이미지와 Dockerfile, 네트워크·볼륨, Compose, 문제 해결 |
| Git | 기초, 브랜치와 병합, 원격과 협업, 되돌리기와 복구, 이력 다듬기 |
| 네트워크 | 연결 문제 진단, 이름 해석, 웹·TLS, 방화벽·NAT·라우팅, ip·ss·tc 도구 |

다른 분야(미들웨어, 스토리지, 가상화 등)는 콘텐츠를 준비 중이며 공개 전입니다.

---

## 스택

| 영역 | 기술 |
|------|------|
| 프론트엔드 | React + TypeScript (Vite), Tailwind CSS — `frontend/` |
| 백엔드 | Node.js + Fastify + TypeScript — `backend/` |
| 터미널 | xterm.js + WebSocket |
| 샌드박스 | Docker 컨테이너 (dockerode), Docker-in-Docker, k3d·vcluster |
| DB | MariaDB 11 |
| 인증 | JWT + bcrypt |
| 배포 | Oracle Cloud(OCI) VM + Docker Compose + nginx, GitHub Actions, Terraform |

## 저장소 구조

```
backend/
  src/              API·WebSocket 서버, 채점, 샌드박스 관리
  db/               00_schema.sql(스키마), 02_content_snapshot.sql(콘텐츠 스냅샷), migrations/
  docker/           샌드박스 이미지 Dockerfile (linux, linux-db, linux-net, linux-systemd, k8s, ssh)
  verify/           실습 세트 정답 검증용 데이터
frontend/src/       pages/(화면), components/(공용 컴포넌트), api/(API 호출)
deploy/             운영 compose, nginx 설정
infra/terraform/    OCI 인프라
scripts/            로컬 기동, 마이그레이션, 콘텐츠 생성·점검 스크립트
docs/               제품 기획, 명세, 운영 가이드, 개념 설명
```

---

## 로컬 실행

자세한 절차와 문제 해결은 [docs/ops/guide_new_pc_setup.md](docs/ops/guide_new_pc_setup.md) 와 [docs/ops/guide_local_dev_env.md](docs/ops/guide_local_dev_env.md) 에 있습니다. 아래는 요약입니다.

### 사전 요구사항

- Node.js 20
- Docker
- (k8s 실습을 쓸 때) k3d

### 1. 설정 파일

```bash
cp backend/.env.example backend/.env                 # DB 접속 정보, JWT_SECRET
cp backend/db/04_users.sql.example backend/db/04_users.sql   # 로컬 로그인 계정 (bcrypt 해시로 바꾼다)
```

### 2. 샌드박스 이미지

```bash
docker build -f backend/docker/Dockerfile.linux -t etude-linux:latest backend
```

DB·네트워크·k8s·SSH 실습용 이미지는 [guide_new_pc_setup.md](docs/ops/guide_new_pc_setup.md) 의 "샌드박스 이미지 만들기" 를 참고합니다.

### 3. DB 기동과 마이그레이션

```bash
scripts/dev-up.sh --no-k8s   # MariaDB(etude-db). k3d 클러스터까지 띄우려면 옵션 없이
scripts/migrate.sh           # 스냅샷 뒤에 추가된 마이그레이션 적용
```

DB 컨테이너가 처음 만들어질 때 `backend/db/` 의 SQL(스키마 → 콘텐츠 스냅샷 → 계정)이 파일명 순서로 자동 실행됩니다.

### 4. 백엔드와 프론트엔드

```bash
cd backend && npm install && npm run dev     # http://localhost:3001
# k8s 실습을 쓰면 컨테이너에서 닿는 kubeconfig 를 준다: KUBECONFIG_PATH=$HOME/.kube/config-etude npm run dev
cd frontend && npm install && npm run dev    # Vite 개발 서버
```

k8s 실습용 kubeconfig 만드는 법은 [guide_local_dev_env.md](docs/ops/guide_local_dev_env.md) 의 "k8s 샌드박스를 쓸 때" 를 참고합니다.

### 테스트·점검

```bash
(cd backend && npm test)                             # 백엔드 단위 테스트 (vitest)
(cd backend && npm run verify:quests -- --set N)     # 실습 세트 N 의 정답이 채점을 통과하는지 (컨테이너 실행)
(cd frontend && npm run build)                       # 프론트 타입 검사·빌드
```

---

## 콘텐츠는 어떻게 관리하나

- 문제와 세트는 DB(`quest_set`, `quest`)에 있고, 바꿀 때는 `backend/db/migrations/` 의 마이그레이션으로만 바꿉니다.
- 새 설치는 운영 콘텐츠 덤프 `backend/db/02_content_snapshot.sql` 로 시작합니다 (`scripts/seed-snapshot.sh` 로 다시 뽑으며 손으로 고치지 않습니다).
- 새 세트의 원본은 `scripts/content-gen/new_sets/setNNN.py` 이고, 생성기가 마이그레이션과 검증 데이터를 만듭니다.

## 문서

- [`docs/STATE.md`](docs/STATE.md) — 현재 진행 상태
- [`docs/product/okestro_training_platform.md`](docs/product/okestro_training_platform.md) — 제품 기획·요구사항
- [`docs/etude_dev_plan.md`](docs/etude_dev_plan.md) — 아키텍처와 개발 계획
- [`docs/specs/`](docs/specs/) — 기능별 명세
- [`docs/ops/`](docs/ops/) — 운영 가이드와 트러블슈팅 기록
- [`docs/glossary/`](docs/glossary/) — 개념 설명 (터미널 흐름, WebSocket, Docker-in-Docker 등)
- [`CLAUDE.md`](CLAUDE.md) — 개발 방식과 설계 원칙 (AI 구현 + 독립 리뷰)
