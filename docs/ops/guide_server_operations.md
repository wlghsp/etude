# 운영 가이드 — 서버 운영 명령어 모음

배포된 OCI 서버(`~/etude`)에서 반복적으로 쓰는 명령어를 정리한다. 배포 자체는 [spec_phase8_deploy.md](../specs/spec_phase8_deploy.md), CI/CD는 [spec_phase8b_cicd.md](../specs/spec_phase8b_cicd.md) 참고.

모든 `docker compose` 명령은 `~/etude`(프로젝트 루트)에서 실행한다. `--project-directory .`는 `deploy/` 안의 compose 파일 내부 상대경로(`.env.prod` 등)가 프로젝트 루트 기준으로 해석되도록 하는 데 필수다.

---

## SSH 접속

```bash
ssh -i ~/.ssh/etude_oci ubuntu@{공인IP}
```

---

## 서비스 상태 확인

```bash
docker ps
docker compose -f deploy/docker-compose.prod.yml --project-directory . ps
```

## 로그 확인

```bash
# 실시간 tail
docker compose -f deploy/docker-compose.prod.yml --project-directory . logs -f backend

# 최근 N줄만
docker compose -f deploy/docker-compose.prod.yml --project-directory . logs --tail=50 backend
```

`backend` 대신 `db`, `nginx`로 바꿔서 다른 서비스 로그도 확인 가능.

---

## 재배포 (코드 변경 후 서버 반영)

### 방법 1 — GitHub Actions CI/CD (권장)

로컬 터미널에서 `gh` CLI로 브라우저 없이 바로 트리거할 수 있다.

```bash
gh workflow run deploy.yml

# 실행 상태 확인
gh run list --workflow=deploy.yml --limit 3

# 특정 실행의 상세 로그 확인 (run id는 위 목록에서 확인)
gh run view {run-id} --log
```

### 방법 2 — 서버에서 수동 실행

```bash
cd ~/etude
git pull

# 프론트 변경 시
cd frontend && npm run build && cd ..

# 서비스 재시작
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --build backend
```

nginx.conf를 변경했다면 nginx도 함께 재시작 대상에 포함 (`--build`는 불필요, nginx는 이미지 빌드 없이 설정만 마운트):

```bash
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --build backend nginx
```

### nginx.conf만 바꿨을 때

nginx.conf는 볼륨 마운트라 이미지 재빌드는 필요 없지만, Docker Compose가 파일 내용 변경을 자동으로 감지하지 못해 컨테이너를 그대로 유지하는 경우가 있다. 강제로 재생성해야 한다.

```bash
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --force-recreate nginx
```

---

## 서비스 개별 재시작

```bash
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d db
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d backend
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d nginx
```

---

## 전체 중지 / DB 초기화

```bash
# 전체 서비스 중지 (볼륨 유지)
docker compose -f deploy/docker-compose.prod.yml --project-directory . down

# DB 초기화 (주의: 데이터 전부 삭제)
docker compose -f deploy/docker-compose.prod.yml --project-directory . down -v
```

DB 를 새로 만든 뒤(초기화나 서버 재구축)에는 **회원이 접속할 수 있게 되기 전에** 다음 순서를 지킨다 ([spec_seed_snapshot.md](../specs/spec_seed_snapshot.md)). 스냅샷에는 분야 공개 설정(`category_setting`)이 없고, 설정 행이 없는 분야는 공개로 취급된다.

1. **DB 만 띄운다**: `docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d db`. 처음 뜰 때 `backend/db/` 의 시드(스키마 + 콘텐츠 스냅샷 + 계정)가 자동 실행된다. backend·nginx 는 아직 띄우지 않는다.
2. **시드 복원이 끝날 때까지 기다린다.** 초기화 중에는 TCP 를 열지 않는 임시 서버가 돌므로, TCP 로 접속해 적용 기록이 보일 때까지 기다린다.
   ```bash
   until docker exec etude-db sh -c 'mariadb -h127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -N -e "SELECT COUNT(*) FROM schema_migrations"' >/dev/null 2>&1; do sleep 2; done
   ```
3. `scripts/migrate.sh` 를 실행한다. 스냅샷의 적용 기록 뒤에 추가된 마이그레이션만 적용된다. 빼면 스냅샷 시점의 내용으로 열린다.
4. **분야 공개 범위를 DB 에 먼저 넣는다** (관리자 화면은 아직 열리지 않았다). 이전 서버의 `category_setting` 을 그대로 옮기거나, 공개할 분야만 남기고 나머지를 비공개 행으로 넣는다. 아직 공개하지 않은 새 분야(지금은 `시스템 설계`·`알고리즘`·`로드밸런서`·`관측`·`메시지 큐`·`Elasticsearch`·`배포 파이프라인`·`SQL 튜닝`·`서비스 간 통신`·`NoSQL·시계열`, `AI`, `코딩 인터뷰`, `docs/specs/spec_system_design_category.md`·`docs/specs/spec_algorithm_category.md`·`docs/specs/spec_middleware_split.md`·`docs/specs/spec_sql_tuning_category.md`·`docs/specs/spec_ai_category.md`·`docs/specs/spec_comm_nosql_sandbox.md`)는 이전 서버에 행이 없더라도 반드시 비공개 행을 넣는다.
   ```bash
   docker exec etude-db sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -e "SELECT DISTINCT category FROM quest_set"'   # 분야 목록
   docker exec etude-db sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -e "INSERT INTO category_setting (category, is_public) VALUES (\"도커\", FALSE) ON DUPLICATE KEY UPDATE is_public = FALSE"'   # 비공개로 둘 분야마다
   ```
5. backend·nginx 를 띄운 뒤 [배포 직후 체크리스트](guide_post_deploy_checklist.md)의 "0. 분야 공개 범위"로 member 계정에서 비공개 분야가 막히는지 확인한다.

---

## 디스크 정리 (도커 볼륨)

도커 실습 세션은 `docker:dind` 컨테이너를 쓰고, 이 이미지는 실행할 때마다 안쪽 도커 저장소용 **익명 볼륨**(이름이
64자리 해시)을 하나 만든다. 컨테이너를 지울 때 볼륨까지 지우지 않으면 세션마다 하나씩 쌓여 디스크가 찬다
(2026-11-19 로컬에서 848개·약 53GB 로 디스크가 100% 가 됨).

- **원인 차단:** 앱이 샌드박스 컨테이너를 지울 때 `remove({ v: true })` 로 볼륨까지 지운다 (`terminal.ts`, `plugins/docker.ts`).
- **안전망:** 배포(`deploy.yml`)가 `git pull` 직후 어느 컨테이너에도 연결 안 된 64자리 해시 이름 볼륨만 지우고, 디스크 상태(`df`, `docker system df`)를 로그에 남긴다. 이름 있는 볼륨(DB 등)은 지우지 않는다.

```bash
# 상태 확인: Local Volumes 의 RECLAIMABLE 이 크면 쌓인 것
docker system df
df -h /

# 수동 정리 (배포가 하는 것과 같다. 연결 안 된 64자리 해시 이름 볼륨만 삭제)
docker volume ls -qf dangling=true | grep -E '^[0-9a-f]{64}$' | xargs -r docker volume rm
```

`docker volume prune` 은 Docker 23 미만에서는 이름 있는 볼륨까지 지울 수 있어 쓰지 않는다.

## 유휴 클러스터 수 (vcluster 풀)

k8s 실습은 미리 만들어 둔 vcluster 를 세션에 하나씩 내준다. 내주면 빈자리를 비동기로 하나 더 만들고, 세션이 끝나면 그 vcluster 는 삭제한다.
**풀이 비어 있으면 그 자리에서 만들어서 수십 초(느린 서버에서는 60초 이상) 기다린다.** 개수는 `VCLUSTER_POOL_SIZE` 로 정하며 운영 compose 의 기본은 4 이다 (코드 기본값은 2).

고르는 기준:
- **N ≥ 한 vcluster 가 만들어지는 시간 안에 k8s 실습을 동시에 시작하는 사람 수.** 수업처럼 한꺼번에 시작하면 그만큼 필요하다.
- **N × (vcluster 하나가 쉴 때 차지하는 메모리) 가 서버 메모리의 10~15% 안.** 실습 중인 세션의 메모리는 따로다.
- 풀이 줄어드는 속도보다 채우는 속도가 느리면(동시에 여러 개를 만들면 서버가 느려진다) N 을 키워도 소용이 없다.

서버에서 재 보는 법:
```bash
free -h && nproc                                       # 서버 메모리·CPU
kubectl top pods -A | grep -E 'vcluster|NAME'          # vcluster 하나의 실제 메모리
kubectl get ns | grep -c 'vcluster-pool-'              # 지금 만들어 둔 유휴 수
docker logs etude-backend 2>&1 | grep -i vcluster | tail   # 풀 생성 실패·fallback(그 자리에서 생성) 기록
```
값을 바꾸려면 서버의 `deploy/.env` 에 `VCLUSTER_POOL_SIZE=6` 처럼 적고 재배포한다.

## k3d 클러스터

```bash
k3d cluster stop etude
k3d cluster start etude

# VM 재부팅 후에는 k3d가 자동으로 안 올라오므로 수동 시작 필요, 이후 docker compose up
```

---

## 고아 리소스 정리

```bash
# 고아 컨테이너 (etude- prefix)
docker ps -a --filter "name=etude-" --format "{{.ID}}" | xargs docker rm -f

# 고아 vcluster (Phase 10) — backend 재시작 시 initPool()이 자동으로 정리하므로 수동 정리는 보통 불필요
kubectl get ns | grep vcluster-
```

backend는 기동할 때 위 리소스와 실습 컨테이너, pool kubeconfig 파일을 전부 정리한다. 그래서 **backend가 이미 실행 중이면 두 번째 프로세스는 포트 3001 확인에서 정리 없이 종료**(exit 1)한다. 로그에 "포트 3001이 이미 사용 중이라 기동을 중단합니다"가 보이면 이미 떠 있는 backend가 있다는 뜻이니 먼저 확인한다. 단, 서로 다른 포트·컨테이너가 같은 Docker 데몬을 공유하는 이중 실행은 막지 못한다.

---

## DB 직접 접속

### 컨테이너 안에서 mysql 클라이언트로

```bash
docker exec -it etude-db mysql -u {DB_USER} -p etude
```

`.env.prod`의 `DB_USER`/`DB_PASSWORD` 값 사용.

### 로컬 DBeaver 등 GUI 클라이언트로 (SSH 터널)

기본적으로 `db` 서비스는 `127.0.0.1:3306:3306`으로 서버 로컬에만 바인딩되어 있어 외부에서 직접 접속할 수 없다. SSH 터널을 거쳐야 한다.

DBeaver 연결 설정:

| 탭 | 항목 | 값 |
|---|------|-----|
| Main | Server Host | `localhost` |
| Main | Port | `3306` |
| Main | Database | `etude` |
| Main | Username / Password | `.env.prod`의 `DB_USER`/`DB_PASSWORD` |
| SSH | Host/IP | 공인 IP |
| SSH | Port | `22` |
| SSH | User Name | `ubuntu` |
| SSH | Authentication Method | Public Key |
| SSH | Private Key | `~/.ssh/etude_oci`의 **절대경로** (예: `/Users/{계정}/.ssh/etude_oci`) |

> Private Key 경로는 `~`(물결표) 표기를 DBeaver가 자동으로 홈 디렉토리로 확장하지 못해 `private key file does not exist` 에러가 날 수 있다. 절대경로를 직접 입력하거나 파일 탐색기로 선택할 것.

---

## 퀘스트 데이터 수정 원칙

퀘스트 내용(제목/힌트/setup_cmd/grade_cmd 등)은 **마이그레이션으로만** 고친다 (`docs/ops/guide_db_migrations.md`). 배포가 `scripts/migrate.sh` 로 서버 DB 에 적용한다. 시드 파일은 고치지 않는다. 새 설치용 시드는 운영 덤프 `backend/db/02_content_snapshot.sql` 이고, 필요할 때 `scripts/seed-snapshot.sh` 로 다시 뽑는다 (`docs/specs/spec_seed_snapshot.md`).

DB를 통째로 초기화(`down -v`)하는 방식은 팀원 계정, 진행 기록(`quest_attempt`), 피드백 등 실사용 데이터가 전부 날아가므로 팀원 오픈 이후에는 쓰지 않는다.

---

## 유저 관리

[guide_user_management.md](guide_user_management.md) 참고.

---

## 퀘스트 터미널이 "환경 준비 중"에서 안 넘어갈 때

브라우저에서 퀘스트에 들어갔는데 터미널 화면이 "환경 준비 중..."에 멈춰 있으면, 아래 순서대로 확인한다. 각 단계는 "무엇을 보는 명령인지"와 "정상/비정상 기준"을 같이 적어뒀다. 사례는 [troubleshooting_2026-07-24_k8s_quest_env_prep.md](troubleshooting_2026-07-24_k8s_quest_env_prep.md) 참고.

### 1단계 — 서버 로그를 실시간으로 켜둔다

```bash
docker logs etude-backend --tail 50 -f
```

이 상태에서 브라우저로 돌아가 문제가 되는 퀘스트에 다시 들어간다. 로그에 새로 찍히는 줄을 본다.
- 아무것도 안 찍히면 → 요청이 백엔드까지 아예 안 왔다는 뜻. nginx나 네트워크 쪽 문제일 가능성.
- `terminal error: ...` 같은 에러 스택이 찍히면 → 그 메시지를 그대로 복사해서 다음 단계로.

`Ctrl+C`로 로그 tail을 멈출 수 있다.

### 2단계 — 에러 메시지로 원인 유형 판별

**`No such image: {이미지이름}:latest`** 가 보이면 → 그 이미지가 서버에 없다는 뜻.

```bash
docker images | grep etude
```

여기 목록에 에러에 나온 이미지 이름이 없으면, 해당 Dockerfile(`backend/docker/Dockerfile.*`)로 서버에서 직접 빌드해야 한다.

```bash
cd ~/etude/backend
docker build -f docker/Dockerfile.{종류} -t {이미지이름}:latest .
```

**`config: is a directory` / `no such file or directory`** 같은 kubeconfig 관련 에러가 보이면 → 환경변수(`KUBECONFIG_PATH`)가 최신 값으로 반영이 안 됐을 가능성.

```bash
docker exec etude-backend printenv KUBECONFIG_PATH
```

이 값이 `backend/.env.prod`에 적힌 값과 다르면, 재기동이 안 된 것 — 3단계로.

### 3단계 — `.env.prod`를 고쳤다면 반드시 재기동

`.env.prod` 파일 내용만 고치는 걸로는 이미 떠 있는 컨테이너에 반영되지 않는다. `--build`로 다시 띄워야 한다.

```bash
cd ~/etude
docker compose -f deploy/docker-compose.prod.yml --project-directory . up -d --build backend
```

재기동 후 다시 2단계의 `printenv` 명령으로 값이 바뀌었는지 확인하고, 브라우저에서 퀘스트를 다시 열어본다.

### 참고 — 처음 들어갈 때 로딩이 오래 걸리는 건 정상일 수 있다

k3d 클러스터나 컨테이너가 초기화되는 데 몇 초에서 수십 초 걸릴 수 있다. 로그에 에러가 안 찍히는데 그냥 느리기만 하다면 잠시 기다려본다. 1~2분 넘게 아무 반응이 없는데 로그도 조용하면 그때 1단계부터 다시 확인.
