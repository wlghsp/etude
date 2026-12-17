# 명세: 서비스 간 통신·NoSQL·시계열 분야와 실습 샌드박스 `linux-comm`·`linux-nosql`

## 배경·범위·제약

- 배경: 동료 피드백(2026-12-17, Jiho 전달) "네트워크는 통신 방식을 더 다뤄야 한다", "시계열 DB 학습과 그걸로 실시간 데이터 처리". Jiho 가 같은 날 "NoSQL도 필요하긴하지"라고 해 2026-12-03 의 "NoSQL 은 회사에서 안 써서 제외" 결정을 바꿨다. 안(분야 2개, 새 이미지 2개)에 Jiho "진행"(2026-12-17).
- 범위:
  1. 새 비공개 분야 **서비스 간 통신** (단원 180~185, 세트 1650~1689)과 샌드박스 `linux-comm`.
  2. 새 비공개 분야 **NoSQL·시계열** (단원 186~195, 세트 1690~1749)과 샌드박스 `linux-nosql`, 자원 등급 `nosql`.
  3. 이 문서는 구조(이미지·등급·단원·번호)만 정한다. 문제 내용의 유일한 출처는 세트 원본 `scripts/content-gen/new_sets/setNNNN.py` 다.
- 범위 밖: HTTP/3 실습(Ubuntu 22.04 curl 은 HTTP/3 를 못 한다. 퀴즈로만), Kafka(메시지 큐 분야 `linux-kafka`), Cassandra 실습(JVM 이 학습자당 1GB 를 넘는다. 모델링 퀴즈로만), MongoDB 샤딩, 분야 공개(Jiho 가 보고 정한다).
- 제약: 운영 서버는 ARM64 4 OCPU / 23GB, 같은 호스트에 DB·backend·k3d. 학습자 권한은 늘리지 않는다(Privileged·NET_ADMIN 없음, 기본 실습 네트워크 `etude-sandbox`). 실습 서버는 모두 컨테이너 안 `127.0.0.1` 에만 묶는다. 외부 API 키·인터넷 접속 없이 돈다.

## 결정

### 1. 분야와 단원

분야는 둘 다 처음부터 비공개다(`category_setting.is_public = FALSE`). 비공개 행과 단원은 마이그레이션 한 파일(`2026-11-19_gap_set000_comm_nosql_units.sql`)이 만든다. 이름을 `gap_set000` 으로 둔 것은 이 분야 세트 마이그레이션(`2026-11-19_gap_setNNNN.sql`)보다 먼저 적용되게 하려는 것이다(SQL 튜닝 분야와 같은 방식, lessons.md "비공개 분야 빈틈 채우기": 세트가 단원보다 먼저 적용되면 `unit_id` 가 NULL 이 된다).

| 단원 | 분야 | 제목 | 실습 도구 |
|---|---|---|---|
| 180 | 서비스 간 통신 | HTTP/1.1 과 HTTP/2 | curl `--http1.1`/`--http2`, h2load, HAProxy ALPN |
| 181 | 서비스 간 통신 | gRPC | grpcurl(리플렉션·proto), 데드라인·상태 코드, 스트리밍 |
| 182 | 서비스 간 통신 | 실시간 전달: 폴링·롱 폴링·SSE·WebSocket | curl, `python3 -m websockets` |
| 183 | 서비스 간 통신 | 메시지 기반 통신 | redis-cli PUBLISH/SUBSCRIBE, Streams·소비자 그룹 |
| 184 | 서비스 간 통신 | 타임아웃·재시도·멱등성 | curl `--max-time`/`--retry`, 실패 주입 서버, 멱등 키 |
| 185 | 서비스 간 통신 | 통신 방식 고르기 (HTTP/3·QUIC 포함) | 종합 |
| 186 | NoSQL·시계열 | NoSQL 고르기 | 퀴즈 중심(모델 종류, CAP·PACELC) |
| 187 | NoSQL·시계열 | MongoDB 문서 모델링과 CRUD | mongosh |
| 188 | NoSQL·시계열 | MongoDB 인덱스와 explain | mongosh `explain('executionStats')` |
| 189 | NoSQL·시계열 | MongoDB 집계 파이프라인 | mongosh `aggregate` |
| 190 | NoSQL·시계열 | MongoDB 복제셋과 쓰기 보장 | `mongo-lab-start --replset 3`, writeConcern·readPreference·장애 조치 |
| 191 | NoSQL·시계열 | Redis 자료구조로 모델링 | redis-cli (해시·정렬 집합·TTL·HyperLogLog) |
| 192 | NoSQL·시계열 | 와이드 컬럼 모델링 (Cassandra) | 퀴즈·출력 읽기 |
| 193 | NoSQL·시계열 | 시계열 기초와 적재 | psql: 하이퍼테이블·청크·`time_bucket` |
| 194 | NoSQL·시계열 | 연속 집계·다운샘플링·보존·압축 | 연속 집계·갱신 정책·보존 정책·압축 |
| 195 | NoSQL·시계열 | 실시간 데이터 처리 | 들어오는 데이터에 최근 구간 집계·이상 감지·늦게 온 데이터 |

- 기존 콘텐츠와 겹침: Redis 캐시·큐는 미들웨어에서 나뉜 분야(메시지 큐 단원 149 등)에 있다. 183·191 을 만들 때 그 세트 제목을 먼저 조회해 같은 각도를 피한다. Prometheus TSDB 는 관측 분야에 있다. 193~195 는 SQL 로 다루는 시계열 DB 자체에 집중한다.
- 실습 비율 목표: 두 분야 모두 45% 이상(알고리즘 분야와 같은 기준). 세트 원본 규칙은 기존과 같다(문제 형식 3종 이상, verify 정답 통과·무행동 실패).

### 2. 이미지 `etude-linux-comm` (`backend/docker/Dockerfile.linux-comm`)

- `etude-linux` 위에 python3·aiohttp(apt), nghttp2-client(nghttp·h2load), openssl, jq, grpcurl 1.9.3(GitHub 릴리스, 아키텍처별 sha256 고정), PyPI 패키지(grpcio·grpcio-tools·grpcio-reflection 1.68.1, protobuf 5.29.3, websockets 13.1; `requirements.txt` 에 아키텍처별 해시 고정, `--require-hashes --no-deps`).
- apt 의 python3-grpcio 1.30 은 클라우드 컨테이너에서 `grpc.server()` 가 CPU 를 쓰며 멈췄다(`검증됨`, 1.68.1 은 0.1초에 뜸). apt 의 python3-websockets 10.1 의 명령줄 클라이언트는 Python 3.10 에서 깨진다(`loop` 인자). 그래서 둘은 PyPI 판을 쓴다.
- 실습 서버는 이미지가 띄우지 않는다. 퀘스트 setup 이 `comm-lab-start [http] [grpc] [tls]` 를 부른다. 서버 코드는 `backend/docker/comm/`(`http_server.py`·`grpc_server.py`·`proto/inventory.proto`). kafka-lab-start 와 같은 방식: PID 파일로 끄고(명령줄 패턴 금지), 기록을 지우고, 포트가 열릴 때까지 15초 기다리고, 죽으면 로그 끝을 찍고 1.
  - `http` 127.0.0.1:8080 (aiohttp, HTTP/1.1): 주문 이벤트를 `event_ms` 마다 만든다. 같은 이벤트를 짧은 폴링 `/events?after=`, 롱 폴링 `/events/wait`, SSE `/stream`(id·retry·Last-Event-ID 이어 받기·15초 ping), WebSocket `/ws`(subscribe·ping 메시지)로 받는다. `/slow?ms=`, `/flaky`(처음 N번 실패, Retry-After), `POST /orders`(Idempotency-Key, "만들고 나서 504" 주입), `/stats`.
  - `grpc` 127.0.0.1:50051 (평문): `lab.Inventory` 의 단항·서버 스트리밍·클라이언트 스트리밍·양방향 메서드 4개, 리플렉션 켬. 데이터는 setup 이 `/srv/lab/items.json` 에 둔다.
  - `tls` 127.0.0.1:8443: HAProxy 가 자체 서명 인증서로 TLS 를 풀고 ALPN `h2,http/1.1` 을 받아 8080 으로 넘긴다. 127.0.0.1:8081 은 평문 h2(prior knowledge). 요청 기록(프로토콜 버전 포함)은 `/var/log/commlab/tls.out`.
  - 채점 근거가 되는 기록: `/var/log/commlab/{http,events,orders,grpc,ws}.log`. 학습자가 root 라 고칠 수 있지만 위협 모델 안이다(기존 실습과 같음). 기대값은 setup 이 `/var/tmp/.lab_*` 에 둔다.
- 자원 등급은 `default`(512MiB·CPU 1·프로세스 512). `comm-lab-start http grpc tls` 는 약 1초. HTTP/2 한 연결에 0.5초 요청 6개를 동시에 보내면 0.51초, HTTP/1.1 한 연결은 3.0초(`h2load`, 실습 180 의 근거). 측정(클라우드, 이 상한): 세 서버를 모두 띄우고 h2load·grpcurl·WebSocket 을 돌린 뒤 약 71MiB. `검증됨`(클라우드), 운영 ARM 은 `미검증`.

### 3. 이미지 `etude-linux-nosql` (`backend/docker/Dockerfile.linux-nosql`)

- `etude-linux` 위에 PostgreSQL 17(PGDG apt, 키 지문 확인) + TimescaleDB 2.32.3, MongoDB 8.0.40 서버 + mongosh 2.14.4(MongoDB 공식 apt, 키 지문 확인). Redis 는 기본 이미지에 있다.
- TimescaleDB 는 두 단계 빌드로 소스에서 만든다(태그와 커밋을 함께 고정). 이유: 연속 집계·압축·보존 정책 작업은 Timescale License 부분이라 PGDG 의 Apache 판 패키지에는 없고, Timescale 의 apt 저장소(packagecloud)는 받는 곳이 서명된 CDN 주소로 바뀌어 클라우드에서 확인할 수 없었다.
- 라이선스: Timescale License(TSL)·SSPL(MongoDB)은 사내 학습용 설치에는 문제가 없다. 공개 서비스로 바꿀 때 "DB 를 서비스로 제공"에 해당하는지 다시 본다(공개 준비 목록에 추가).
- 서버는 퀘스트 setup 이 띄운다.
  - `tsdb-lab-start [추가 설정 줄...]`: `/srv/pg` 를 새로 initdb(trust 인증, 127.0.0.1), shared_buffers 32MB·max_connections 20·fsync off, `timescaledb` 미리 올림·텔레메트리 끔, DB `lab` 에 확장 설치. 학습자는 `psql` 만 치면 된다(이미지 ENV `PGHOST=127.0.0.1 PGUSER=postgres PGDATABASE=lab`). 연속 집계 갱신·보존 정책은 백그라운드 작업자가 실제로 돈다.
  - `mongo-lab-start [--replset N]`: 단일 mongod 127.0.0.1:27017, 또는 복제셋 rs0 (27017~27019, 27017 우선순위 2). WiredTiger 캐시 0.25GB(최소값), 진단 데이터 수집 끔. 복제셋은 27017 이 primary 가 될 때까지 기다린다. PID 파일로 끈다.
- 자원 등급 `nosql`: 메모리 1024MiB(스왑 없음)·CPU 1·프로세스 1024. 세트 원본 규칙: 한 문제에서 PostgreSQL 과 MongoDB 를 함께 띄우지 않고, 복제셋 문제의 데이터는 측정 범위(1만 건 안팎) 안에 둔다(3노드 캐시 상한 합이 0.75GB 라 훨씬 많이 넣으면 상한에 닿을 수 있다).
- 측정(클라우드 amd64, 1024MiB·CPU 1 상한, `검증됨`. 운영 ARM 은 `미검증`):
  - `tsdb-lab-start` 약 0.9초. 10만 행 하이퍼테이블·연속 집계 갱신·갱신 정책·압축·보존 정책 뒤 cgroup 최고 약 154MiB(페이지 캐시 포함).
  - `mongo-lab-start` 단일 약 0.3초, `--replset 3` 약 3.4초(선거 시간 제한 2초, 하트비트 0.5초로 설정; 기본 10초면 약 12초). primary 를 죽이면 약 2.2초 뒤 새 primary.
  - 복제셋 3노드 + mongosh 로 1만 건 넣기(w:majority)·인덱스·집계·explain 뒤 `docker stats` 약 432MiB(RSS 약 212MiB + 활성 캐시), cgroup 최고 약 823MiB 는 mongod 실행 파일 3개를 읽은 페이지 캐시가 대부분이라 상한에 닿으면 회수된다.
  - 이미지 크기 약 1.54GB(압축 약 371MB). mongod·mongosh 가 대부분이다.
- `mongo-lab-start` 는 끌 때 바로 SIGKILL 한다(데이터를 곧 지우므로). 정상 종료를 기다리면 복제셋 primary 가 secondary 를 10초까지 기다려 다시 띄우는 데 20초가 걸렸다.

### 4. 앱·검증·배포 연결

- `sandbox` 테이블 행 2개(`linux-comm` → `etude-linux-comm`, `linux-nosql` → `etude-linux-nosql`, binds 없음, persistent 아님). 마이그레이션 `2026-11-19_a_sandbox_linux_comm_nosql.sql`(세트 파일보다 먼저 돌게 `2026-11-19_a_`, NOT EXISTS 가드).
- `terminal.ts`: 두 타입 모두 기본 핸들러, 기본 실습 네트워크. `linux-comm` 은 `default`, `linux-nosql` 은 `nosql` 등급.
- 검증 러너 `verify/cli.ts`: `linux-comm` 은 `{}`, `linux-nosql` 은 `NOSQL_PROFILE`(`limitClass: 'nosql'`).
- `deploy.yml` 이 다른 실습 이미지처럼 매번 빌드한다. 캐시 없는 첫 빌드는 TimescaleDB 컴파일 때문에 ARM 4코어에서 몇 분 걸릴 수 있다(`미검증`). `scripts/clean-test-containers.sh`·`docs/ops/guide_new_pc_setup.md`·배포 뒤 점검 목록에도 넣는다.

## 수용 조건

1. `sandboxLimits('nosql')` 는 메모리 1024MiB·스왑 없음·CPU 1·프로세스 1024 이고, 다른 등급 값은 그대로다.
2. 앱에서 `linux-comm` 터미널은 `etude-linux-comm` 이미지·`default` 상한, `linux-nosql` 은 `etude-linux-nosql`·`nosql` 상한으로, 기본 실습 네트워크에 권한 추가 없이 만들어진다.
3. 검증 러너가 두 타입을 앱과 같은 상한으로 돌린다.
4. `nosql` 등급 측정: 복제셋 3노드를 띄우고 mongosh 로 1만 건 넣기·집계를 한 메모리(`docker stats`, 회수할 수 없는 쪽)와, TimescaleDB 에 10만 행 넣고 연속 집계를 갱신한 최고 메모리를 이 문서에 적는다. 상한은 그 값의 1.5배 이상이다(432MiB×1.5 < 1024MiB).
5. 마이그레이션은 여러 번 돌려도 `sandbox` 행이 하나씩이고, 단원 16개가 한 번만 생기며, 두 분야는 비공개다.
6. 각 `*-lab-start` 는 두 번 연달아 불러도 앞 서버를 끄고 새로 띄우며, 학습자 셸·setup 셸을 죽이지 않는다.
7. 시범 세트(통신 1개, NoSQL·시계열 1개)는 진짜 도구로 풀고 verify 3회 연속 통과(정답 통과·무행동 실패).

## 남은 일

- 클라우드에서는 프록시 때문에 apt 를 https 로 바꾸고 프록시 CA 를 넣은 Dockerfile 변형으로 빌드한다. 원본 Dockerfile 그대로의 빌드는 Mac Studio 나 운영 배포 때 처음 확인된다(`미검증`).
- 새 설치용 스냅샷에는 운영 배포 뒤 `scripts/seed-snapshot.sh` 를 다시 돌려야 새 행과 세트가 들어간다.
- 운영 ARM 서버에서 빌드 시간, 서버 뜨는 시간, 메모리를 재서 이 문서에 적는다(배포는 사용자 승인).
