# 명세 — OpenStack 실습 환경 `openstack` (공유 미니 클라우드)

> 상태: **초안 3판** (2026-12-03). 사용자 결정(2026-12-03): 가벼운 방식 세 가지 중 "공유 미니 클라우드"를 고름. 명세 진행 승인("명세 진행"). 독립 리뷰 1차(차단 4, 권고 9)와 2차(차단 0, 권고 5)를 반영했다. 구현은 사용자 확인 뒤 조각 단위로 한다.

## 배경

OpenStack 분야 23세트(353~364, 384~392, 412, 413)는 전부 퀴즈이고 터미널 실습이 0개다([빈틈 분석](../research/content_gap_2026-11-19/gap_openstack.md) "가장 큰 빈틈 1"). `openstack` 명령 출력 읽기, 오류를 보고 원인 찾기, 직접 만들고 고치기를 해 볼 곳이 없다. 사용자는 실습이 가능한 주제는 실습을 붙이기를 원한다.

DevStack 이나 학습자마다 한 벌씩 띄우는 방식은 서버(OCI A1, arm64, 4코어/24GB, 디스크 여유 약 23GB)에 무겁다. 그래서 **OpenStack 제어부를 서버에 한 벌만 띄우고, 학습자마다 프로젝트·계정을 따로 주는** 방식을 쓴다. OpenStack 자체가 프로젝트 단위 멀티테넌시라 격리와 쿼터가 기본으로 된다. VM 은 만들지 않는다(Nova 가짜 드라이버).

### PoC 결과 (2026-12-03, 클라우드 컨테이너 x86)

파일: 프로젝트 공유 폴더 `openstack-lab/poc/`, 결과 `openstack-lab/poc_result_2026-12-03.md`.

`검증됨`:

- OpenStack 2026.2 패키지(keystone 30, glance 33, placement 16, nova 34, neutron 29)를 PyPI 휠로 설치. x86 에서는 컴파일러 없이 된다.
- 대기 메모리 합계 약 1.4GB(conductor·scheduler 워커 1개), 10명 동시 사용(네트워크·서브넷·서버 2대 생성·삭제) 최대 약 2.3GB(CLI 컨테이너 포함), 10명 모두 성공, 1인당 46~53초.
- 처음부터 기동(DB 초기화 포함) 약 90초. 이미지 918MB. `openstack server list` 1회 약 1.5초(대부분 CLI 시작 시간).
- member 역할 학습자로 키페어·네트워크·서브넷·라우터·외부 게이트웨이·보안그룹 규칙·서버 생성(ACTIVE)·정지(SHUTOFF)·플로팅 IP·포트 목록·삭제가 됐다. 쿼터 초과(`Quota exceeded for cores, instances, ram`)와 403(`compute service list`, `user list`)이 그대로 난다. 다른 학습자 서버는 안 보이고, 남의 프로젝트로 로그인하면 401 이다.

arm64 재확인 (조각 0, 2026-12-04, Mac Studio·colima) `검증됨`: 빌드 79초, 이미지 안 `aarch64`, 940MB. 소스에서 만든 패키지는 `simplegeneric`·`ovs` 둘이고 모두 순수 파이썬이라 컴파일러가 필요 없다. 학습자 시나리오 통과(ACTIVE→SHUTOFF, 네트워크·라우터·플로팅 IP, 쿼터 초과, 403 두 개), 기동 84초, 5분 대기 메모리 합계 1,506MiB(neutron 220, conductor 204, db 171, nova-api 165 순), 동시 10명 전원 성공(1인당 33~43초, 총 80초). 운영 서버 compose 는 v5.3.0 이라 `include`(2.20+)와 `env_file` 의 `required: false`(2.24+)를 모두 지원한다.

`미검증` (PoC 는 compose 안에서 끝점 하나(`keystone:5000`)로만 돌렸다):

- 게이트웨이를 거치는 학습자 경로, public/internal 끝점 분리, Glance 정책·가져오기 제한·용량 상한, 이 명세의 쿼터 수치, 관리자가 비활성 사용자의 프로젝트 자원을 지우는 정리 흐름, 가짜 드라이버가 보고하는 자원 총량.

PoC 에서 겪은 함정 (구현에서 그대로 쓴다):

- Nova 는 `--nic none` 서버도 조회할 때 Neutron 을 부른다. Neutron 없이 Nova 만 띄우면 서버 조회가 500 이다. 그래서 Neutron(API)은 필수다.
- Neutron 은 포트를 묶어 줄 메커니즘 드라이버가 없으면 서버가 ERROR(binding failed)가 된다. 데이터 플레인 없이 모든 포트를 묶었다고 답하는 15줄짜리 자체 ML2 드라이버(`etude_fake`)를 쓴다. Neutron 의 테스트용 드라이버(`neutron.tests…`)는 쓰지 않는다.
- oslo.config 가 gunicorn 의 명령줄 인자를 자기 인자로 읽어 실패한다. WSGI 앱을 불러오기 전에 `sys.argv` 를 비우는 작은 래퍼를 쓴다.
- conductor·scheduler 는 기본 워커 수가 CPU 수라서 1로 고정해야 메모리가 약 300MB 줄어든다.
- nova-compute 의 `host` 를 고정값(`compute1`)으로 둔다. 컨테이너가 다시 만들어져 호스트명이 바뀌면 낡은 compute 노드가 남는다. 새 compute 는 `cell_v2 discover_hosts`(등록 단계)와 `discover_hosts_in_cells_interval` 로 셀에 붙는다.
- Glance 는 선언한 디스크 포맷과 실제 내용이 다르면 업로드를 거부한다(실습 소재로 쓸 수 있다).

## 범위

- OpenStack 제어부: Keystone, Glance(파일 저장), Placement, Nova(api·conductor·scheduler·compute, 가짜 드라이버), Neutron(API 서버만, ML2 + `etude_fake`), MariaDB, RabbitMQ.
- 새 샌드박스 타입 `openstack`: 학습자 컨테이너에 `openstack` CLI 가 있고, 세션마다 학습자 전용 프로젝트·계정이 발급된다.
- 세션 발급·정리, 고아 정리, 검증 러너 지원, 서버 반영 절차.
- 범위 밖:
  - VM 접속·ping·콘솔, 패킷이 흐르는 네트워크, namespace(qrouter·qdhcp) 디버깅. 가짜 드라이버라 실체가 없다.
  - Cinder(볼륨), Swift, Heat, Horizon. 필요하면 별도 명세로 더한다.
  - 관리자 운영 명령(`compute service list`, 호스트 disable, `hypervisor stats` 등). 공유 환경이라 학습자에게 관리자 권한을 줄 수 없다. 관리자 화면 출력은 기존처럼 샘플 읽기 문제로 둔다.
  - 실습 세트 자체. 세트는 기존 콘텐츠 절차(`setNNN.py` → 생성기 → `verify:quests`)로 따로 만든다(아래 "세트 설계 제약").

## 설계

### 1. 제어부

| 항목 | 값 | 이유 |
|---|---|---|
| 소스 위치 | `deploy/openstack/`: `compose.yml`(os-* 서비스 정의 한 곳), `Dockerfile`(제어부), `Dockerfile.client`(학습자), `upper-constraints.txt`(2026.2 고정 커밋에서 받아 저장), `public.env`(게이트웨이 주소·공개 포트, 비밀 아님, 유일한 정의), `etc/`(서비스별 설정 템플릿), `bin/`(`etude-os-run`·`etude-os-db-sync`·`etude-os-register`·`etude-os-session`·`etude-os-health`·WSGI 래퍼), `etude_fake/`, `test/`(`learner.sh`·`accept.sh`) | `infra/` 는 Terraform·서버 준비용이라 두지 않는다. 로컬 compose(`backend/docker-compose.yml`)는 `include` 로, 운영은 `deploy.yml` 이 프로젝트 `etude-os` 로 직접 같은 정의를 읽는다("서버 반영 순서" 참고). 두 이미지가 같은 `upper-constraints.txt` 를 쓴다 |
| 이미지 | `etude-openstack`(제어부, `python:3.12-slim` + 5개 서비스 + `python-openstackclient`·`openstacksdk`·`gunicorn`·`PyMySQL`·`etude_fake`), `etude-openstack-client`(학습자, 아래 4절) | 서비스마다 이미지를 나누지 않는다. kolla 이미지는 arm64 태그가 일정하지 않아 직접 빌드한다 |
| 서비스(컨테이너 이름) | `etude-os-db`(MariaDB, 버퍼풀 64MB, performance_schema 끔), `etude-os-mq`(RabbitMQ), `etude-os-keystone`, `etude-os-glance`, `etude-os-placement`, `etude-os-nova-api`, `etude-os-nova-conductor`, `etude-os-nova-scheduler`, `etude-os-nova-compute`, `etude-os-neutron`, `etude-os-admin`(관리 도구만, 3절), 1회성 `etude-os-db-sync`, `etude-os-register` | 기존 `etude-` 접두어 규칙 |
| 기동 순서 | ① db·mq healthy → ② `etude-os-db-sync`(DB·DB 계정 생성, 각 서비스 `db sync`, Fernet·credential 키, Keystone bootstrap, cell0·cell1) 완료 → ③ API 서비스들(healthcheck: 각자 `/` 버전 문서 200) → ④ `etude-os-register`(서비스 사용자·역할·카탈로그, `discover_hosts`, 공용 플레이버·이미지·외부망) 완료. compose `depends_on` 의 `service_healthy`·`service_completed_successfully` 로 정의한다 | DB 작업은 API 전에, 등록은 API 뒤에만 된다. ②④ 모두 이미 있으면 건너뛰어 여러 번 돌려도 같은 결과다 |
| API 실행 | gunicorn 1워커 4스레드 | PoC 기준 |
| 메모리 상한 | 서비스마다 `mem_limit`: 기본 256MB, db·neutron·nova-conductor 384MB(대기 중 200MB 이상), admin 768MB(세션 도구 파이썬 프로세스가 동시에 여러 개 돈다). 상한 합계 약 3.6GB, 실사용은 대기 1.6~1.7GB | 한 서비스 폭주가 서버 전체에 번지지 않게. 조각 1 부하 점검에서 admin 256MB 는 10명 동시 발급 때 OOM 으로 죽어 올렸다 |
| 데이터 | 볼륨 `etude-os-db-data`, `etude-os-glance-images`, `etude-os-keystone-keys`, `etude-os-nova-state`(compute 노드 UUID) | 재배포해도 유지. 모두 지우고 다시 올리면 깨끗한 상태로 돌아간다. Nova 드라이버는 `fake.FakeDriverWithoutFakeNodes`: 기본 `FakeDriver` 는 노드 UUID 를 프로세스마다 새로 만들어 compute 를 다시 만들거나 재시작하면 `No local node identity` 로 기동을 거부한다(조각 2에서 발견). 이 드라이버는 `/var/lib/nova/compute_id` 에 한 번 쓴 UUID 를 계속 쓴다 |
| 공용 자원 | 플레이버 `m1.tiny`(1/512MB/1GB), `m1.small`(1/1024MB/2GB), 공개 이미지 `cirros`(작은 raw 파일), 외부망 `public`(flat, `198.18.0.0/22`, DHCP 없음) | 학습자 권한으로는 플레이버·공개 이미지·외부망을 만들 수 없으므로 미리 둔다. 외부망은 /22(약 1,000개)로 학습자당 최대 4개(라우터 게이트웨이 2 + 플로팅 IP 2)를 넉넉히 담는다 |
| 비밀 | `deploy/.env.openstack`(커밋하지 않음, `.gitignore` 에 명시): 관리자·서비스·DB·RabbitMQ 비밀번호(모두 무작위 32자). DB root·RabbitMQ 비밀번호는 볼륨을 처음 만들 때만 적용되므로 바꾸려면 볼륨을 지우고 다시 올린다. compose 가 os-* 서비스에만 넣는다. backend·학습자 컨테이너는 받지 않는다. RabbitMQ 기본 `guest` 계정은 쓰지 않는다 | |

### 2. 네트워크

학습자 컨테이너가 닿아야 하는 것은 공개 API 네 개뿐이다. DB·RabbitMQ·Placement·관리 도구는 닿으면 안 된다.

| 네트워크 | 붙는 것 | 비고 |
|---|---|---|
| `etude-os` (`internal: true`) | os-* 전부 | 서비스끼리는 이름(`etude-os-keystone:5000` 등)으로 부른다. 인터넷 불필요 |
| `etude-os-edge` (일반 bridge) | 공개 API 네 개(keystone·nova-api·glance·neutron)만 | 도커는 `internal` 망에만 붙은 컨테이너의 포트를 열지 못한다. 포트를 열기 위한 망이고 다른 컨테이너는 붙이지 않는다 |
| `etude-sandbox` (기존, ICC 꺼짐) | 학습자 `openstack` 컨테이너 | 컨테이너끼리 막혀 있어 API 컨테이너를 여기에 붙이는 방식은 안 된다 |

공개 API 는 미러와 같은 방식으로 실습 네트워크 게이트웨이에 연다. 호스트 `0.0.0.0` 에는 열지 않는다.

| 서비스 | 게이트웨이 포트 → 컨테이너 포트 |
|---|---|
| Keystone | `10.250.0.1:5001` → 5000 (`:5000` 은 레지스트리 미러가 쓴다, [네트워크 격리 명세](spec_sandbox_network_isolation.md)) |
| Nova | `10.250.0.1:8774` → 8774 |
| Glance | `10.250.0.1:9292` → 9292 |
| Neutron | `10.250.0.1:9696` → 9696 |

- 게이트웨이 주소와 위 포트는 `deploy/openstack/compose.yml` 의 환경 변수(`OS_PUBLIC_HOST`, `OS_PORT_*`) 한 곳에서 정하고, 포트 게시와 `etude-os-register` 의 카탈로그 public URL 이 같은 변수를 읽는다. 운영 compose 의 "네트워크 이름·게이트웨이를 바꾸면 함께 바꿀 곳" 주석에 이 변수를 더한다.
- 카탈로그: `public` 끝점 = `http://<OS_PUBLIC_HOST>:<포트>`, `internal` 끝점 = `http://etude-os-<서비스>:<포트>`. 서비스 간 호출(keystonemiddleware, nova→glance·neutron·placement, neutron→nova 알림 끔)은 모두 `interface = internal` / `valid_interfaces = internal` 로 내부망만 쓴다. 학습자 CLI 는 기본값(`public`)을 쓴다.
- `etude-sandbox` 의 다른 실습(linux 등) 컨테이너도 이 포트에 닿는다. 계정 없이는 버전 문서만 보이므로 받아들인다.
- **게이트웨이 주소가 먼저 있어야 한다.** 포트를 `10.250.0.1` 에 게시하려면 `etude-sandbox` 망이 먼저 만들어져 있어야 한다. 운영: 공개 API 네 서비스에 `depends_on: mirror` 를 두어, 미러가 붙은 `etude-sandbox` 가 compose 로 먼저 생기게 한다(미러와 같은 방식). 로컬: `deploy/openstack/compose.yml` 은 `etude-sandbox` 를 `external` 로 선언하고, `scripts/openstack-dev-up.sh` 가 `sandbox-network.sh` 를 먼저 부른다. 조각 1에서 미러를 내린 상태로 os-* 만 올려 이 순서를 확인한다.
- 로컬: `scripts/sandbox-network.sh` 가 만드는 로컬 실습 네트워크 게이트웨이를 `OS_PUBLIC_HOST` 로 준다. `SANDBOX_NETWORK` 가 없는 로컬 환경은 지원하지 않는다.

### 3. 세션 발급과 정리

k8s 세션 권한([spec_k8s_session_permissions.md](spec_k8s_session_permissions.md))과 같은 모양이다: **backend 가 관리자 쪽 도구를 부르고, 학습자에게는 자기 프로젝트 권한만 준다.**

**관리 도구.** `etude-os-admin` 컨테이너(같은 이미지, `sleep infinity`, `etude-os` 망)에 `etude-os-session`(openstacksdk, 한 프로세스에서 끝낸다)이 있다. backend 는 이미 가진 도커 소켓으로 `docker exec etude-os-admin etude-os-session <동작> [이름]` 만 부른다. 인자는 배열로 넘긴다(셸 없음). **비밀번호는 인자에 싣지 않는다**: 무작위 비밀번호는 스크립트 안에서 만들고, 결과는 표준출력의 JSON 한 줄로만 돌려준다. 진단 메시지는 표준오류로 분리하고, backend 는 dockerode 의 다중화 스트림을 나눠 표준출력만 읽는다. backend 는 결과를 로그에 쓰지 않는다.

**이름.** 앱 세션 `etude-s-<hex 8>`(프로젝트 태그 `etude-session`), 검증 러너 `etude-v-<hex 8>`(태그 `etude-verify`). 스크립트는 `^etude-[sv]-[a-f0-9]{8}$` 만 받는다. 앱의 고아 정리는 `etude-session` 만 건드려, 로컬에서 검증 중에 backend 를 재시작해도 검증 프로젝트가 지워지지 않는다.

**`create <이름>`.** 프로젝트(태그 `etude-session`(또는 `etude-verify`)와 생성 시각 태그 `etude-t-<epoch 초>` 를 만드는 호출 하나에 함께 붙인다. Keystone 프로젝트에는 생성 시각 필드가 없어서 직접 남긴다) → 사용자(무작위 24자) → `member` 역할 → 쿼터 → `{"cloud": {…clouds.yaml 내용…}}` 출력. 하나라도 실패하면 스크립트 스스로 `delete` 를 한 번 시도하고 실패로 끝난다.

**`delete <이름>`.** 관리자 권한으로 프로젝트 ID 를 걸러 지운다. 각 단계는 없으면 건너뛰고, 지우는 중 404(이미 없음)는 성공으로 본다. 그래서 여러 번, 또는 두 곳에서 동시에 불러도 안전하다(부분 생성 상태 포함).

1. 사용자 비활성화(그 사용자의 토큰이 즉시 무효가 되어 이후 새 자원이 생기지 않는다)
2. 서버 삭제, 최대 60초 대기(넘으면 실패로 끝나고 나중에 다시 정리된다)
3. 플로팅 IP → 라우터 인터페이스·게이트웨이 → 라우터 → 포트 → 서브넷 → 네트워크 → 보안그룹(`default` 포함) → 프로젝트 소유 이미지 → 그 사용자의 키페어
4. 남은 자원 재확인(서버·포트·네트워크·라우터·플로팅 IP·이미지 수가 모두 0). 0 이 아니면 실패로 끝난다(사용자·프로젝트를 지우지 않아야 다음 정리가 찾을 수 있다)
5. Nova·Neutron 쿼터 행 삭제 → 사용자 → 프로젝트

관리자 토큰으로 비활성 사용자의 프로젝트 자원을 지우는 흐름은 PoC 에서 확인하지 않았다(`미검증`, 조각 1에서 확인).

**`list`.** `etude-session` 태그 프로젝트의 이름과 `etude-t-` 태그의 생성 시각(JSON 한 줄). 시각 태그가 없거나 읽을 수 없는 프로젝트는 시각 없음으로 돌려주고, 주기 정리는 이를 유예 없이 정리 대상으로 본다(태그는 프로젝트를 만드는 호출에 함께 붙으므로 정상 발급 중에는 생기지 않는다).

**쿼터(학습자당).** 인스턴스 5, vCPU 5, RAM 2560MB, 키페어 5, 네트워크 3, 서브넷 3, 라우터 2, 포트 20, 플로팅 IP 2, 보안그룹 5, 보안그룹 규칙 30. Glance `user_storage_quota` 50MB, `image_size_cap` 50MB. 가짜 드라이버가 보고하는 자원 총량이 `동시 학습자 수 × 쿼터` 보다 큰지 조각 1에서 확인한다(`미검증`).

**정책 보강.**
- Glance `communitize_image` 를 관리자 전용으로: member 가 이미지를 `community` 로 올려 다른 학습자 목록에 보이게 하지 못한다.
- Glance `enabled_import_methods = [glance-direct]`: `web-download` 로 Glance 가 바깥 URL 을 대신 가져오게 하지 못한다. 학습자는 `image create --file` 로 올린다.
- 네트워크 RBAC(`network rbac create`)로 자기 네트워크를 다른 프로젝트에 공유하는 것은 해가 적어 그대로 둔다.
- Keystone 실패 잠금(`lockout_failure_attempts`)은 **켜지 않는다.** 잠금은 사용자 단위라 학습자가 알려진 이름(`admin`, `nova` 등)에 틀린 비밀번호를 보내 관리자·서비스 계정을 잠그면 발급·정리·서비스 간 호출이 모두 멈춘다. 학습자 계정은 무작위 24자이고 세션이 끝나면 사라지며, 관리자·서비스 비밀번호는 무작위 32자라서 위협 모델상 무차별 대입은 현실적이지 않다.

### 4. 샌드박스 `openstack` (backend)

- DB: `sandbox` 행 `('openstack', 'etude-openstack-client', NULL, FALSE, 'OpenStack CLI 실습 …')` 을 마이그레이션으로 넣는다(`NOT EXISTS`).
- 학습자 이미지 `etude-openstack-client`: `ubuntu:24.04` + 기본 도구(vim·less·curl·jq·iproute2·ping·nc·bash-completion) + 가상환경 `/opt/osc` 의 `python-openstackclient`(같은 `upper-constraints.txt`), `openstack` 자동완성. `deploy/openstack/Dockerfile.client`. `etude-linux`(우분투 22.04, 파이썬 3.10)는 2026.2 클라이언트가 지원하지 않아 쓰지 않는다(약 480MB).
- `openstack-session.ts` 한 곳에 발급(`createOsSession`), 정리(`destroyOsSession`), 목록, 고아 정리, 자격 파일 만들기를 둔다. 앱과 검증 러너가 같은 함수를 쓴다(k8s 와 같음). `clouds.yaml` 과 `/root/openrc` 는 같은 함수가 `create` 결과 하나에서 만든다.
- 터미널 핸들러 `handleOpenstackTerminal`(`terminal.ts`):
  1. 이름을 정하고 **정리 작업을 먼저 등록**한다(`ctx.track`): 컨테이너가 있으면 중지 → `delete` → 컨테이너 삭제. `delete` 가 실패해도 컨테이너는 지운다(남은 프로젝트는 아래 주기 정리가 회수).
  2. `create`(제한 시간 30초). 실패·시간 초과면 "OpenStack 실습 환경이 준비되지 않았습니다"로 끝나고 1의 정리가 돈다.
  3. 컨테이너를 `etude-sandbox` 망, `sandboxLimits('default')`, 라벨 `etude=sandbox`·`etude.os-session=<이름>`, `Env` 에 `SANDBOX_ENV` + `OS_CLOUD=etude` 로 만들고 시작한다.
  4. `/root/.config/openstack/clouds.yaml`, `/root/openrc` 를 권한 600 으로 쓴다. 기존 kubeconfig 주입(`container-kubeconfig.ts`)과 같이 내용은 exec 의 `Env` 로 넘기고 `Cmd` 에는 싣지 않는다(exec 기록은 호스트 접근자만 본다). setup 실행.
- **정리 순서를 바꾼 이유.** k8s 는 네임스페이스 삭제 한 번으로 안의 것이 함께 지워지지만, OpenStack 정리는 여러 단계다. 탭을 닫는 순간 돌던 `server create --wait` 가 이미 지나간 단계의 자원을 새로 만들면 영구 고아가 된다. 그래서 컨테이너를 먼저 멈추고, `delete` 첫 단계에서 사용자를 비활성화해 토큰을 끊는다.
- **채점.** `OS_CLOUD` 가 컨테이너 환경 변수라 채점 명령(`docker exec`)도 학습자 권한으로 바로 `openstack …` 을 쓴다. 관리자 API 를 쓰지 않는다. `$NS` 같은 치환은 두지 않는다(이름이 필요 없게 문제를 짠다). 학습자가 자기 자격 파일을 지우거나 비밀번호를 바꾸면 이후 채점은 인증 실패로 틀림 처리된다(자기 계정 한정, 받아들임).
- **주기 정리.** backend 기동 시 한 번, 그리고 10분마다: `list` 결과 중 `etude.os-session=<이름>` 라벨의 컨테이너가 없는 프로젝트를 `delete` 한다(생성 1분 이내 프로젝트는 발급 중일 수 있어 건너뛴다). 같은 이름의 정리가 이미 진행 중이면(종료 정리 포함, 프로세스 안의 진행 중 집합으로 확인) 건너뛴다. OpenStack 이 응답하지 않으면 경고 로그만 남기고 다음 주기에 다시 한다. backend 기동을 막지 않는다. 같은 프로젝트의 `delete` 가 3회 연속 실패하면(예: 서버가 ERROR 에서 풀리지 않음) 오류 수준 로그를 남기고, 운영 가이드의 수동 절차(`etude-os-session delete` 수동 실행, 관리자 `server set --state error` 뒤 강제 삭제)로 처리한다.

### 5. 검증 러너

`verify/docker-sandbox.ts` 에 `openstack` 프로필을 더한다: `openstack-session.ts` 로 문제마다 `etude-v-` 프로젝트를 만들고 끝나면 지운다. 컨테이너 라벨은 기존처럼 `etude=verify`. 로컬 제어부는 `backend/docker-compose.yml` 의 `openstack` 프로필로 띄운다(`scripts/openstack-dev-up.sh`).

### 6. 세트 설계 제약

- 학습자 권한 setup 으로는 플레이버·공개 이미지·외부망·쿼터를 바꿀 수 없다. 1절의 공용 자원과 학습자 쿼터 안에서 문제를 짠다. 쿼터 초과 문제는 학습자 쿼터(예: 인스턴스 5)를 실제로 넘기게 한다.
- 관리자 출력(서비스·하이퍼바이저·호스트)은 샘플 파일 읽기로 낸다.

## 위험과 대응

- **위협 모델.** [k8s 세션 권한 명세](spec_k8s_session_permissions.md)와 같다. 사용자는 사내 구성원이고 현실적인 위험은 실수와 호기심이다.
- **발급 시간 초과 뒤 프로젝트가 잠시 남을 수 있다.** 30초가 지나도 관리 도구의 `create` 는 계속 돈다. 이어지는 종료 정리의 `delete` 가 그보다 먼저 끝나면 그 뒤 만들어진 프로젝트는 주기 정리(10분, 유예 1분)가 회수한다. 비밀번호는 학습자에게 전달되지 않았으므로 노출은 없다(조각 2 리뷰 권고 2, 수용).
- **DB 볼륨과 `etude-os-nova-state` 는 한 쌍이다.** 한쪽만 지우면 compute 노드 UUID 가 DB 와 어긋나 compute 가 뜨지 않는다. 초기화는 `openstack-dev-up.sh --reset` 처럼 둘을 함께 지운다(운영 가이드에 적는다, 조각 3).
- **공유 제어부라 한 명이 느리게 만들 수 있다.** 반복문으로 API 를 두드리면 다른 학습자 응답이 늦어진다. 쿼터가 만들 수 있는 양을, gunicorn 스레드 수가 동시 처리량을 막는다. 속도 제한은 두지 않는다(위협 모델 밖). 서비스별 `mem_limit` 로 서버 전체에는 번지지 않게 한다.
- **권한.** 학습자는 자기 프로젝트의 `member` 다. `openstack` 학습자 컨테이너는 비특권이고 새 capability 가 없다(`linux` 와 같은 수준). 새 공격면은 OpenStack API(파이썬 웹 서비스)이고 커널 공격면은 늘지 않는다.
- **비밀의 범위.** 관리자·서비스·DB·MQ 비밀번호는 os-* 컨테이너 안에만 있다. 단, 같은 서버의 Privileged 샌드박스(docker, docker-persistent, linux-systemd)를 탈출하면 호스트의 다른 컨테이너 환경을 읽을 수 있다는 기존 위험([Privileged 격리 명세](spec_privileged_sandbox_isolation.md))은 이 비밀에도 해당한다. 새 위험이 아니라 기존 위험이 다루는 대상이 늘어난 것이다.
- **디스크.** 제어부 이미지 약 1GB + 학습자 이미지 + mariadb·rabbitmq 이미지. Glance 업로드는 학습자당 50MB, 세션이 끝나면 지운다. DB 의 삭제된 행이 쌓이므로 월 1회 `nova-manage db archive_deleted_rows --purge`, `glance-manage db purge --age_in_days 7` 을 운영 절차에 넣는다.
- **유지 보수 비용.** 서비스 10여 개가 늘어난다. 버전은 고정하고, 올릴 때는 수용 조건 시나리오로 다시 확인한다. 업그레이드 주기는 반년으로 본다(`미검증·추정`).
- **끄는 방법.** ① 세트 비공개: `UPDATE quest_set SET is_public = FALSE WHERE sandbox_type = 'openstack';` ② 메모리 회수: `docker compose --profile openstack stop` 으로 os-* 서비스를 멈춘다(학습자 터미널은 4절의 오류로 끝나고, 다른 샌드박스는 영향이 없다). 코드 배포는 필요 없다.
- **공개 가입 전 재검토.** 사외 사용자에게 열기 전에 속도 제한, 계정 잠금(관리자·서비스 계정 제외 옵션 `ignore_lockout_failure_attempts` 와 함께), 이미지 업로드 허용 여부를 다시 본다.

## 서버 반영 순서

- os-* 서비스는 compose 프로필 `openstack` 에 둔다. 운영은 운영 compose(`deploy/docker-compose.prod.yml`)에 넣지 않고, 같은 정의를 따로 부른다: `docker compose -f deploy/openstack/compose.yml --env-file deploy/openstack/public.env -p etude-os --profile openstack`. 운영 compose 는 `--project-directory .` 로 불려 include 경로의 기준이 compose 버전마다 다를 수 있고(서버 v5.3.0 에서 미검증), 어긋나면 OpenStack 을 끈 상태에서도 기존 배포 전체가 깨지기 때문이다(조각 3 리뷰 권고 1). 로컬은 `backend/docker-compose.yml` 의 include 를 그대로 쓴다. 프로필을 켜지 않으면 지금 배포와 똑같이 동작한다. `.env.openstack` 은 `env_file` 의 `required: false` 로 읽어, 파일이 없어도 기존 서비스 배포가 실패하지 않는다.
- **켜는 기준은 비밀번호 파일 하나다** (조각 3에서 `COMPOSE_PROFILES` 대신 정했다: 서버의 `.env` 가 어느 경로에서 읽히는지에 기대지 않고, 켜기·끄기가 파일 하나로 끝난다). `deploy.yml` 은 `deploy/.env.openstack` 이 있을 때만 `etude-openstack`·`etude-openstack-client` 를 빌드하고 위 명령으로 `up -d --no-build --wait` 한다. 선택 기능이라 핵심 반영(백엔드·nginx·미러)이 모두 끝난 뒤, 성공 기록 직전에 둔다. 실패하면 배포는 실패로 끝나지만 핵심 반영은 이미 끝난 상태다. 두 이미지는 `BUILDX_NO_DEFAULT_ATTESTATIONS=1` 로 빌드해 같은 내용이면 이미지 ID 가 바뀌지 않게 한다. 파일이 없으면 학습자 이미지도 빌드하지 않는다(디스크 약 1.4GB 절약).
- 첫 반영: ① 사용자가 서버에서 `scripts/openstack-secrets.sh` 로 `deploy/.env.openstack` 을 만든다 ② 배포 ③ `deploy/openstack/test/accept.sh --prod`(학습자 시나리오·격리·정리·메모리). 절차: [guide_openstack_lab.md](../ops/guide_openstack_lab.md).
- 실패 시: os-* 를 `stop` 하고 파일을 `deploy/.env.openstack.off` 로 옮긴다(다음 배포가 다시 켜지 않음). 세트는 공개 설정으로 닫는다.

## 구현 순서 (조각)

**조각 2 결과 (2026-12-04, 클라우드 x86)** `검증됨`: `backend/src/services/openstack-session.ts`(발급·정리·목록·주기 정리·자격 파일), `terminal.ts` 의 `handleOpenstackTerminal`, `verify` 의 `openstack` 프로필, 마이그레이션 `2026-11-19_gap_sandbox_openstack.sql`(세트 마이그레이션보다 앞에 오도록 조각 4에서 이름을 바꿈), `Dockerfile.client`. 단위 테스트(수용 조건 5·7) 포함 전체 643개 통과. 실제 제어부·DB·도커로 앱 경로(연결 3~5초, 학습자 권한 서버 ACTIVE, openrc, 권한 600, 관리자·서비스 비밀 없음, 관리 API 403, 종료 뒤 컨테이너·프로젝트 없음), 주기 정리(1분 유예 뒤 고아 정리), 검증 러너(정답 통과·무행동 실패)를 확인했다(조건 8·9). 확인 스크립트: `/mnt/project-files/openstack-lab/slice2_live_check.ts`. 수용 점검에 "compute 재생성 뒤 up"(1-2)을 더했다.

**조각 1 결과 (2026-12-04, 클라우드 x86)** `검증됨`: `deploy/openstack/test/accept.sh` 40개 통과(초기화 재실행, 학습자 시나리오, 포트 노출, 메모리 1692MiB(기동 18분 뒤), 프로젝트 격리·정리, 이름 검사, admin 15회 인증 실패 뒤 발급). 건너뜀 2개: 미러가 없어 5000 확인 생략, 가짜 드라이버가 빨라 BUILD 중 삭제는 ACTIVE 에서 삭제로 대신했다. 10명 동시(세션 발급 → 망·서버 2대 → 정리) 모두 성공, 피크 메모리 약 1.7GB. 독립 리뷰 1회(`/mnt/project-files/openstack-lab/review_slice1_r1.md`) 지적을 반영했다. 발견한 함정: Neutron 은 관리자가 `project_id` 로 보안그룹을 걸러 조회하면 그 프로젝트의 `default` 그룹을 다시 만든다(전체를 받아 걸러야 한다), 보호된 이미지는 보호를 풀어야 지워진다, 켜지지 않은 확장(trunk) 목록은 404 다. 


0. **arm64 빌드와 compose 기능 확인** (완료, 위 "arm64 재확인"): Mac Studio(arm64)에서 PoC 이미지를 빌드하고 시나리오를 한 번 돌린다. 운영 서버의 compose 버전이 `include` 와 `env_file` 의 `required: false` 를 지원하는지 확인한다. 어느 쪽이든 안 되면 이 명세를 고친다.
1. **제어부**: `deploy/openstack/` 전부, 로컬 compose 프로필, `etude-os-session`. 수용 조건 1~4, 6, 9(일부).
2. **세션 발급·샌드박스**: `openstack-session.ts`, `handleOpenstackTerminal`, 주기 정리, 학습자 이미지, `sandbox` 마이그레이션, 검증 러너 프로필. 수용 조건 5~8.
3. **운영 반영 준비** (완료, master): 운영 compose 는 그대로 두고 `deploy.yml` 이 비밀번호 파일 유무로 켠다, `deploy.yml`, `.env.openstack` 안내, 배포 후 점검표·운영 가이드(시작·정지·초기화·DB 정리). 수용 조건 10.
4. **첫 실습 세트** (완료, master): 1060(서버)·1061(네트워크)·1062(쿼터·오류). 문제 내용은 세트 원본 `scripts/content-gen/new_sets/set1060~1062.py` 에만 둔다. 제약: 채점은 체크 전체가 15초 안에 끝나야 해 openstack 호출을 문제당 3번 이하로 둔다(한 번 약 1.6초). 여러 자원을 만드는 setup 은 `new_sets/os_lab.py` 로 openstacksdk 한 번에 만든다(명령 5번 약 15초 → 약 4초). 학습자는 외부망 `public` 에 서버를 바로 붙일 수 없고(ERROR), 라우터 게이트웨이 포트를 볼 수 없다. 이미지에 `ssh-keygen` 이 없다.

## 수용 조건

1. 로컬에서 `scripts/openstack-dev-up.sh` 로 제어부가 뜨고, `etude-os-db-sync`·`etude-os-register` 를 두 번째로 돌려도 오류 없이 끝나며 카탈로그 끝점 수·플레이버·이미지·외부망 수가 같다.
2. **학습자 이미지로 `etude-sandbox` 망에 붙은 컨테이너에서, `OS_CLOUD=etude`(public 끝점)만으로** 학습자 시나리오 스크립트(PoC `learner.sh` 를 옮긴 것)가 통과한다: 키페어, 네트워크·서브넷·라우터·외부 게이트웨이, 보안그룹 규칙, 서버 생성 ACTIVE·정지 SHUTOFF·삭제, 플로팅 IP, 6번째 서버 생성이 `Quota exceeded for instances` 를 포함한 오류, `compute service list`·`user list` 가 403.
3. 같은 위치에서 `10.250.0.1` 의 5001·8774·9292·9696 은 닿고, `10.250.0.1` 의 3306·5672·8778 과 `etude-os`·`etude-os-edge` 망의 다른 컨테이너 주소(DB·MQ·Placement·admin)는 연결이 실패한다. `10.250.0.1:5000`(미러)은 그대로 동작한다.
4. 기동 5분 뒤 `docker stats --no-stream` 의 os-* 메모리 합계가 2GB 이하다.
5. `openstack-session.ts` 단위 테스트(가짜 exec): 이름 형식이 틀리면 exec 를 부르지 않고 실패한다. exec `Cmd` 에 비밀번호가 없다(자격 파일 내용은 `Env` 로만, k8s 와 같음). 결과를 로그에 쓰지 않는다. 정리 작업은 `create` 전에 등록되고 순서는 중지 → `delete` → 삭제다. `create` 가 실패·시간 초과여도 `delete` 와 컨테이너 삭제가 불린다. `delete` 가 실패해도 컨테이너는 지운다.
6. 학습자 A 의 자격으로 학습자 B 의 서버 `show`·`stop`·`delete`, B 의 네트워크 `show`·`delete`, B 의 이미지 `show`·`delete` 가 모두 실패한다(네트워크 RBAC 공유는 예외로 시험하지 않는다). A 가 `community` 이미지를 만들거나 `web-download` 가져오기를 하면 거부된다. A 의 세션이 끝나면 `list` 에 A 가 없고, 관리자로 본 A 프로젝트 ID 의 서버·포트·네트워크·라우터·플로팅 IP·보안그룹·이미지·쿼터 행이 0 이다. `delete` 를 두 번 불러도 두 번째가 성공한다. 서버 생성 중(`--wait`)에 세션을 끝내도 위 결과가 같다.
7. 컨테이너가 없는 `etude-session` 프로젝트는 backend 기동 시와 주기 정리에서 지워지고, `etude-verify` 프로젝트와 생성 1분 이내 프로젝트는 지워지지 않는다. `etude-t-` 태그가 없는 컨테이너 없는 프로젝트는 지워진다. 종료 정리가 진행 중인 이름은 주기 정리가 다시 부르지 않는다. OpenStack 이 꺼진 상태로 backend 를 기동해도 기동은 성공하고 경고 로그만 남는다.
8. 검증 러너가 `openstack` 세트를 돌릴 수 있다(시험 세트 하나로 정답 통과·무행동 실패).
9. 학습자 컨테이너에서 `env`, `/root` 아래 파일, `ps` 에 자기 계정 외의 비밀(관리자·서비스·DB·MQ)이 없다. 자격 파일 두 개는 권한 600 이다. 학습자 컨테이너에서 `admin` 에 틀린 비밀번호로 15번 인증한 뒤에도 `create` 가 성공한다.
10. 운영 서버와 같은 arm64 에서 이미지가 빌드되고 조건 2·4 를 다시 확인한다. 동시 10명 시나리오(PoC `load.sh`)가 모두 성공한다. `deploy/.env.openstack` 없이 배포하면 기존 서비스만 올라간다. arm64 의 조건 2·4·동시 10명 재확인은 운영에서 켠 뒤 `accept.sh --prod` 와 부하 시나리오로 한다(조각 3까지는 x86 클라우드 결과뿐).
