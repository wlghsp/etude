# 새 PC 개발 환경 구축 가이드

다른 PC에서 레포를 받아 같은 환경으로 작업을 이어갈 때 따라 하는 순서. 기동·초기화의 세부 설명은 [guide_local_dev_env.md](guide_local_dev_env.md), DB 변경 규칙은 [guide_db_migrations.md](guide_db_migrations.md)를 본다. 지금 작업 상태와 규칙 요약은 [handoff_2026-10-31.md](handoff_2026-10-31.md).

> 이 가이드의 명령은 작성한 PC(macOS, Apple Silicon, colima)에서 쓰던 것이다. 다른 환경에서 실행해 확인한 것은 아니다(`미검증`).

## 1. 준비물

| 도구 | 비고 |
|---|---|
| Docker | colima 또는 Docker Desktop. 데몬이 실행 중이어야 한다 (`docker ps` 로 확인) |
| Node.js 20 | 작성 PC는 v20.19.6, npm 10.8.2 |
| git, gh(선택) | 푸시 인증용. 레포는 `https://github.com/wlghsp/etude.git` |
| k3d | k8s 샌드박스용 (`brew install k3d`, 작성 PC는 v5.9.0). k8s 실습을 안 쓰면 생략 가능 |
| vcluster CLI | k8s-isolated 샌드박스(학습자마다 가상 클러스터)용 (`brew install loft-sh/tap/vcluster`, 작성 PC는 0.38.0, 운영 서버는 0.35.1). 이 샌드박스 세트를 검증할 때만 필요 |
| 아키텍처 | `backend/docker/Dockerfile.k8s` 가 **arm64** kubectl 을 받는다. x86 PC 라면 이 파일의 `arm64` 를 `amd64` 로 바꿔야 한다(미검증) |

## 2. 코드 받고 의존성 설치

```bash
git clone https://github.com/wlghsp/etude.git
cd etude
(cd backend && npm install)
(cd frontend && npm install)
```

## 3. 비밀 파일 만들기 (레포에 없는 파일)

다음 파일은 `.gitignore` 로 제외돼 있어 레포에 없다. 값은 채팅·메신저로 보내지 말고 각자 만든다.

| 파일 | 만드는 법 |
|---|---|
| `backend/.env` | `cp backend/.env.example backend/.env` 후 값을 채운다. DB 값은 `backend/docker-compose.yml`(DB 이름 `etude`, 루트 비밀번호 `root`, 포트 3306)과 맞추고, `JWT_SECRET` 은 `openssl rand -hex 32` 로 만든다. `KUBECONFIG_PATH` 는 아래 5절의 `~/.kube/config-etude` |
| `backend/db/04_users.sql` | `cp backend/db/04_users.sql.example backend/db/04_users.sql` 후 로컬에서 쓸 로그인 계정으로 고친다 |
| `frontend/.env.development` | 레포에 포함돼 있다 (`VITE_API_BASE=http://localhost:3001`, `VITE_WS_BASE=ws://localhost:3001`) |

`.env*`, `04_users.sql`, `backend/db/users/users.txt`, Terraform `terraform.tfvars`·state 는 **커밋하지 않는다** (CLAUDE.md 의 민감 파일 규칙).

## 4. 샌드박스 이미지 만들기

배포 파이프라인(`.github/workflows/deploy.yml`)과 같은 명령이다. 처음 한 번, 그리고 `backend/docker/Dockerfile.*` 가 바뀔 때 다시 한다.

```bash
docker build -q -f backend/docker/Dockerfile.linux    -t etude-linux:latest    backend   # 리눅스·퀴즈 실습 (약 320MB)
docker build -q -f backend/docker/Dockerfile.linux-db -t etude-linux-db:latest backend   # MariaDB 포함 (DB 실습 세트용, 약 +280MB)
docker build -q -f backend/docker/Dockerfile.linux-net -t etude-linux-net:latest backend   # 네트워크 실전 실습(NET_ADMIN) 세트 840~844·880 용
docker build -q -f backend/docker/Dockerfile.linux-kafka -t etude-linux-kafka:latest backend   # 진짜 Kafka 실습(linux-kafka, docs/specs/spec_kafka_sandbox.md)
docker build -q -f backend/docker/Dockerfile.linux-ai -t etude-linux-ai:latest backend   # AI 실습(linux-ai, docs/specs/spec_ai_category.md)
docker build -q -f backend/docker/Dockerfile.linux-comm -t etude-linux-comm:latest backend     # 서비스 간 통신 실습(linux-comm, docs/specs/spec_comm_nosql_sandbox.md)
docker build -q -f backend/docker/Dockerfile.linux-nosql -t etude-linux-nosql:latest backend   # NoSQL·시계열 실습(linux-nosql, 같은 명세. TimescaleDB 를 소스에서 빌드해 첫 빌드가 몇 분)
docker build -q -f backend/docker/Dockerfile.linux-rabbitmq -t etude-linux-rabbitmq:latest backend   # 진짜 RabbitMQ 실습(linux-rabbitmq, docs/specs/spec_rabbitmq_sandbox.md, apt 만 써서 1분 안팎)
docker build -q -f backend/docker/Dockerfile.k8s      -t etude-k8s:latest      backend   # kubectl, helm
docker build -q -f backend/docker/Dockerfile.ssh      -t etude-ssh:latest      backend   # SSH 서버 실습
docker build -q -f backend/docker/Dockerfile.linux-systemd -t etude-linux-systemd:latest backend   # systemd 실습(Rocky 9 + logrotate·rsyslog, 약 +20MB)
```

`mariadb:11`(DB 컨테이너)과 `docker:dind`(도커 실습)는 처음 쓸 때 자동으로 받는다. `linux-db` 이미지는 `etude-linux` 위에 쌓이므로 **linux 를 먼저** 빌드한다.

## 5. 기동

```bash
scripts/dev-up.sh              # MariaDB(etude-db) + k3d 클러스터(etude). k8s 를 안 쓰면 --no-k8s
scripts/migrate.sh             # 스냅샷 뒤에 추가된 마이그레이션만 적용한다 (스냅샷 시점 그대로면 0개)
```

스냅샷에는 분야 공개 설정(`category_setting`)이 없고, 설정 행이 없는 분야는 공개로 취급된다. 새 DB 를 처음 만든 뒤 앱을 띄우기 전에, 아직 공개하지 않은 분야를 비공개 행으로 넣는다(이미 행이 있으면 그대로 둔다) (지금 공개 전 분야: `시스템 설계`·`알고리즘`·`로드밸런서`·`관측`·`메시지 큐`·`Elasticsearch`·`배포 파이프라인`·`SQL 튜닝`·`서비스 간 통신`·`NoSQL·시계열`, `AI`, `코딩 인터뷰`, `docs/specs/spec_system_design_category.md`·`docs/specs/spec_algorithm_category.md`·`docs/specs/spec_middleware_split.md`·`docs/specs/spec_sql_tuning_category.md`·`docs/specs/spec_ai_category.md`·`docs/specs/spec_comm_nosql_sandbox.md`).

```bash
docker exec etude-db sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -e "INSERT INTO category_setting (category, is_public) VALUES (\"시스템 설계\", FALSE), (\"알고리즘\", FALSE), (\"로드밸런서\", FALSE), (\"관측\", FALSE), (\"메시지 큐\", FALSE), (\"Elasticsearch\", FALSE), (\"배포 파이프라인\", FALSE), (\"SQL 튜닝\", FALSE), (\"서비스 간 통신\", FALSE), (\"NoSQL·시계열\", FALSE), (\"AI\", FALSE), (\"코딩 인터뷰\", FALSE) ON DUPLICATE KEY UPDATE category = category"'
```

`etude-db` 가 처음 만들어질 때 `backend/db/00_schema.sql`(스키마)과 `02_content_snapshot.sql`(운영 콘텐츠 덤프: 단원·세트·문제·샌드박스와 마이그레이션 적용 기록)이 자동 실행된다. `04_users.sql` 이 있으면 계정도 들어간다(민감 파일이라 저장소에 없다, `04_users.sql.example` 참고). 스냅샷에 적용 기록이 있으므로 `scripts/migrate.sh` 는 스냅샷 뒤에 추가된 마이그레이션만 적용한다 (`docs/specs/spec_seed_snapshot.md`).

로컬 DB 데이터(덤프)를 따로 전달할 필요는 없다. 세트와 문제는 레포의 SQL 에서 그대로 만들어지고, DB 안의 나머지는 이 PC 에서만 의미 있는 테스트 데이터(테스트 계정, 학습 기록)다.

k8s 실습을 쓰려면 컨테이너 안에서 닿는 kubeconfig 가 필요하다. 클러스터 `etude` 를 만든 뒤 서버 주소만 바꿔 `~/.kube/config-etude` 로 저장한다. 서버 주소가 `https://k3d-etude-server-0:6443` 이어야 한다 (생성 절차는 [../specs/spec_phase8_deploy.md](../specs/spec_phase8_deploy.md) 의 "kubeconfig 생성" 절 참고. 아래는 추정 명령이며 `미검증`).

```bash
k3d kubeconfig get etude | sed 's#https://0.0.0.0:[0-9]*#https://k3d-etude-server-0:6443#' > ~/.kube/config-etude
grep server ~/.kube/config-etude
```

백엔드와 프론트를 각각 실행한다.

```bash
cd backend  && KUBECONFIG_PATH=$HOME/.kube/config-etude npm run dev   # http://localhost:3001
cd frontend && npm run dev                                            # Vite 개발 서버
```

## 6. 점검 명령 (작업 전후에 돌린다)

```bash
scripts/check-migrations.sh                       # 마지막 배포 DB 를 흉내 내 새 마이그레이션 적용 검증
scripts/check-content.sh                          # 깨진 명령, 환경 없는 안내, 정답 범위
(cd backend && npx vitest run)                    # 백엔드 테스트 (현재 331개)
(cd backend && npm run verify:quests -- --set N)  # 실습 세트 N 의 정답이 채점을 통과하는지 (컨테이너 실행)
(cd frontend && npx tsc -b -f && npm run build)   # 프론트 타입과 빌드
```

`k8s-isolated` 세트(예: 636)를 검증할 때는 `vcluster`·`kubectl` 이 **호스트의 현재 컨텍스트**에 vcluster 를 만든다. 먼저 `kubectl config current-context` 가 `k3d-etude` 인지 확인한다(다르면 `kubectl config use-context k3d-etude`). 위 `KUBECONFIG_PATH`(`~/.kube/config-etude`)는 컨테이너용이라 이 확인을 대신하지 않는다. 검증을 Ctrl-C 로 멈추면 그 문제의 vcluster 와 컨테이너가 남는다(앱의 고아 정리는 `vcluster-pool-*` 만 지운다). 남은 것은 `vcluster list` 의 `verify-*` 를 `vcluster delete <이름> --namespace vcluster-<이름>` 으로, 컨테이너는 `docker ps -a --filter label=etude=verify` 를 보고 `docker rm -f` 로 지운다.

`verify:quests` 는 **객관식 정답은 검사하지 않는다.** 객관식은 DB 에 저장된 정답 보기 텍스트를 직접 출력해 눈으로 확인한다.

## 7. 새 세트 만드는 법

세트는 `quest_set`(세트) 행과 `quest`(문제) 행들이다. 만드는 파일은 둘이다 (시드 파일은 고치지 않는다, `docs/specs/spec_seed_snapshot.md`).

| 파일 | 내용 |
|---|---|
| `backend/db/migrations/날짜_이름.sql` | 세트·문제를 넣는 가드(`NOT EXISTS`) 있는 SQL. 로컬·운영 모두 `scripts/migrate.sh` 로 적용 |
| `backend/verify/setNNN.json` | 실습 문제의 정답 명령 (퀴즈 세트는 빈 값) |

이 파일들을 한 번에 만드는 예시 생성기가 `scripts/content-gen/` 에 있다.

- `example_quiz_set.py` — 퀴즈 세트 (객관식·빈칸·순서, 컨테이너 없음). 세트 131 을 만든 스크립트.
- `example_practice_set.py` — 실습 세트 (터미널 문제, `linux-db`). 세트 126 을 만든 스크립트.

**예시를 그대로 실행하지 않는다** (그 세트의 마이그레이션 파일을 덮어쓴다). 복사해서 `SID`, 제목, 설명, `display_order`, 단원, 아이콘, 문제 목록을 바꾼다. 아직 배포하지 않은 세트를 다시 만들려면 로컬 DB 의 그 세트 행과 `schema_migrations` 기록을 지운 뒤 생성하고 `scripts/migrate.sh` 로 다시 적용한다. 이미 배포한 세트는 고친 내용을 새 마이그레이션으로 보낸다.

문제 작성 규칙(요약, 전체는 CLAUDE.md 와 `docs/specs/spec_content_reinforcement.md`):

- 한 세트에 형식을 3종 이상 섞는다 (퀴즈 전용 세트는 객관식이 절반 이하).
- 객관식 정답은 항상 **보기 원래 위치(첫 보기)** 로 쓰고 생성기가 위치를 섞는다. 최종 위치를 정답 인덱스로 넘기면 틀린 보기가 정답이 된다 (실제 사고 사례).
- 문제·해설에 IP, 도메인, 회사·센터·기관·내부 시스템 이름 같은 현장 정보를 넣지 않는다 (예시 주소는 `192.0.2.x` 같은 문서용 대역만).
- 쉽고 친절하게. 한 문제는 한 개념, 힌트는 정답이 아니라 "찾는 방법".
