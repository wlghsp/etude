# 샌드박스 네트워크 격리 명세 — 학습자 실습 컨테이너끼리 닿지 않게 한다

> 상태: 구현 완료, 로컬 실측 (2026-12-01). 운영 반영은 배포로 한다(아래 "배포").

## 배경

2026-11-27 보안 점검에서 찾은 문제다. 리눅스·DB·도커·systemd 실습 컨테이너가 모두 도커 기본 네트워크(`bridge`, docker0)에 붙는다. 기본 네트워크는 컨테이너 간 통신(ICC)이 켜져 있어서, 한 학습자의 컨테이너가 다른 학습자의 컨테이너에 IP 로 닿는다. `0.0.0.0` 에 DB 를 띄우는 세트(524·768·793)는 다른 학습자가 그 DB 에 접속할 수 있다. 서비스가 공개(2026-12-01)되어 동시에 여러 명이 실습하므로 지금 막는다.

위협 모델은 [k8s 세션 권한 명세](spec_k8s_session_permissions.md)와 같다. 사용자는 사내 구성원이고, 현실적인 위험은 악의보다 실수와 호기심이다(예: 포트 스캔 실습 중 남의 컨테이너를 건드림).

## 현황 (운영 서버에서 확인함, 2026-12-01)

| 네트워크 | 붙은 것 | 비고 |
|---|---|---|
| `bridge` (docker0, 172.17.0.0/16) | 실습 컨테이너(default·docker·docker-persistent·linux-systemd) | ICC 켜짐 |
| `etude_etude` (172.19.0.0/16) | etude-db, etude-backend, etude-nginx, etude-mirror | 실습 컨테이너는 없음. 도커가 서로 다른 bridge 네트워크 사이를 막으므로 실습 컨테이너에서 운영 DB 로는 닿지 않는다 |
| `k3d-etude` (172.18.0.0/16) | k3d 서버·LB, etude-backend, etude-mirror, k8s·k8s-isolated 실습 컨테이너 | 이 명세의 범위 밖 (아래 "범위") |

- 운영 DB 포트는 호스트 `127.0.0.1:3306` 에만 열려 있다. 실습 컨테이너 안의 127.0.0.1 은 그 컨테이너 자신이라 닿지 않는다.
- 미러(`etude-mirror`)는 호스트 `127.0.0.1:5000` 과 `172.17.0.1:5000`(docker0 게이트웨이)에 열려 있다. dind 실습은 `DOCKER_REGISTRY_MIRROR=http://172.17.0.1:5000` 으로 여기서 이미지를 받는다([미러 명세](spec_registry_mirror.md)).

## 범위

- 대상: 앱이 만드는 `default`(linux, linux-db, linux-ssh 등), `docker`, `docker-persistent`, `linux-systemd` 실습 컨테이너와 검증 러너(`verify:quests`)가 만드는 같은 종류의 컨테이너.
- 범위 밖:
  - `k8s`·`k8s-isolated` 컨테이너(`k3d-etude` 네트워크). k3d API 에 닿아야 해서 같은 방법을 쓸 수 없다. 이 네트워크에서는 학습자 컨테이너가 다른 학습자 컨테이너와 etude-backend(3001)에 닿는다. 별도 검토로 남긴다.
  - Privileged 컨테이너를 탈출하면 이 격리도 무력하다. 그 위험은 [Privileged 격리 명세](spec_privileged_sandbox_isolation.md)가 다룬다.
  - 실습 컨테이너의 인터넷 접속은 지금처럼 둔다(apt·이미지 받기 등에 쓴다).

## 설계

전용 bridge 네트워크 `etude-sandbox` 를 만들고 ICC 를 끈다. 실습 컨테이너를 이 네트워크에 붙인다.

| 항목 | 값 |
|---|---|
| 이름 | `etude-sandbox` |
| 옵션 | `com.docker.network.bridge.enable_icc=false`, `com.docker.network.bridge.enable_ip_masquerade=true`(인터넷용 NAT, 명시) |
| 주소 범위 | `10.250.0.0/22`, 게이트웨이 `10.250.0.1` (동시 컨테이너 1,000여 개까지). 서버 경로(10.0.1.0/24, 172.17~19)와 세트가 쓰는 대역 어디에도 없다. 172.30 은 세트 498 이 dind 안에 172.30.0.0/24 브리지를 만들어 미러 주소와 겹치므로 쓰지 않는다(Codex 리뷰 1차) |
| 만드는 곳 | 운영: `deploy/docker-compose.prod.yml` 의 `networks.sandbox` (유일한 운영 정의). mirror 가 이 네트워크에 붙어 있어 배포든 손으로 하는 `compose up` 이든 compose 가 네트워크를 먼저 만들고 게이트웨이 포트를 연다(Codex 재검토 1회차). 로컬: `scripts/sandbox-network.sh` (`dev-up.sh` 가 부름. 없으면 만들고, 있으면 ICC 끔·주소 범위·bridge·internal=false·NAT 꺼짐 아님을 확인, 다르면 실패) |
| 앱 설정 | 환경 변수 `SANDBOX_NETWORK`. 없으면 지금처럼 기본 `bridge` 를 쓴다. 값은 `sandbox-runtime.ts` 의 `sandboxNetworkHost()` 하나에서 읽고, 앱(`terminal.ts`)과 검증 러너(`docker-sandbox.ts`)가 같은 함수를 쓴다. 운영 값은 compose(`deploy/docker-compose.prod.yml`)가 backend 에 넣는다 |

### 도커 실습의 미러 주소 (실측으로 찾은 함정)

dind 컨테이너 안의 도커는 자기 docker0 에 바깥과 겹치지 않는 주소를 고른다.

- 지금(바깥이 172.17): 안쪽 docker0 = `172.18.0.1`, 그래서 `172.17.0.1:5000` 이 바깥 미러로 간다.
- 새 네트워크(바깥이 10.250): 안쪽 docker0 = **`172.17.0.1`**. 미러 주소 `172.17.0.1:5000` 이 dind 자기 자신을 가리켜 미러가 깨진다.

그래서 미러를 새 네트워크의 게이트웨이에도 열고(`10.250.0.1:5000`, compose 의 ports 한 줄 추가), compose 가 backend 에 넣는 `DOCKER_REGISTRY_MIRROR` 를 `http://10.250.0.1:5000` 으로 바꾼다. 기존 `172.17.0.1:5000` 바인딩은 그대로 둔다(되돌릴 때 필요).

### 로컬 실측 (colima, Docker 29, 2026-12-01) `검증됨`

ICC 를 끈 네트워크 `172.25.0.0/16` 에서:

- 같은 네트워크의 다른 컨테이너 포트: 닿지 않음
- 호스트 docker0 게이트웨이에 열린 포트(`172.17.0.1:5999`): 닿음
- 인터넷(`http://example.com`): 닿음
- dind 를 붙이면 안쪽 docker0 가 `172.17.0.1/16` 이 됨(위 함정)

## 내용에 미치는 영향

- 826(네트워크 첫 실습): 게이트웨이·IP 를 채점 때 실제 값과 비교하므로 그대로 통과한다. 보기 속 `172.17.0.1` 은 예시라 그대로 둔다.
- 533·556 등 도커 네트워크 세트: dind 안쪽 도커의 네트워크를 보므로 바깥 변경과 무관하다. 다만 안쪽 docker0 주소가 172.18 → 172.17 로 바뀐다(도커 기본값과 같아짐). 세트 원본과 마이그레이션에 172.18 을 적은 곳은 없다(grep 확인).

## 수용 조건

1. `SANDBOX_NETWORK` 가 있으면 default·docker·docker-persistent·linux-systemd 컨테이너가 그 네트워크로 만들어지고, 없으면 지금과 같다(단위 테스트).
2. 검증 러너도 같은 값을 쓴다(단위 테스트). k8s·k8s-isolated 의 네트워크는 바뀌지 않는다.
3. 로컬에서 `etude-sandbox` 로 띄운 실습 컨테이너 두 개가 서로의 포트에 닿지 않고, 인터넷에는 닿는다(실측).
4. 도커 실습이 새 네트워크에서 `10.250.0.1:5000` 미러로 이미지를 받는다(실측: 공개 도커 세트 표본 `verify:quests`).
5. `scripts/sandbox-network.sh` 를 두 번 돌려도 같은 결과이고, 같은 이름의 네트워크가 ICC 켜진 채로 있으면 실패로 알린다.

## 로컬 실측 결과 (구현 뒤, 2026-12-01)

- `scripts/sandbox-network.sh` 두 번 실행: 처음 만들고 두 번째는 확인만. ICC 켜진 같은 이름 네트워크에서는 종료 코드 1 `검증됨`.
- `etude-sandbox` 에서 HTTP 를 띄운 실습 컨테이너에 다른 실습 컨테이너가 닿지 않음(자기 자신에서는 닿음). 게이트웨이 미러 `10.250.0.1:5000` 과 인터넷(HTTPS 200)은 닿음 `검증됨`.
- `verify:quests` (`SANDBOX_NETWORK=etude-sandbox`, `DOCKER_REGISTRY_MIRROR=http://10.250.0.1:5000`, 게이트웨이에 연 임시 미러): 498(docker, dind 안에 172.30.0.0/24 브리지)·532(docker)·524(linux-db, 0.0.0.0 DB)·826(linux, 게이트웨이·IP 읽기)·10(linux-systemd) 43/43 통과. 도커 실습 이미지는 게이트웨이 미러로 받았다(manifest 요청 291건) `검증됨`.
- 세트 498 재현: dind 안에 172.30.0.0/24 브리지를 만든 뒤에도(그 게이트웨이가 172.30.0.1) 미러에 없던 이미지(hello-world)를 10.250.0.1 미러로 받음 `검증됨`.
- 스크립트: 옛 대역(172.30)·`--internal`·NAT 끈 네트워크에서 종료 코드 1 `검증됨`.
- compose 정의: 네트워크가 없는 상태에서 같은 정의의 축소 compose(`registry:2` 가 네트워크에 붙고 게이트웨이 포트 바인딩)를 `up` 하면 네트워크가 ICC 끔·NAT 켬으로 생기고, 실습 쪽에서 게이트웨이 미러는 닿고 미러 컨테이너 IP 로는 닿지 않음 `검증됨`. 운영 compose 파일 자체로도 확인: 컨테이너 이름·로컬과 겹치는 포트 2줄·상류 주소만 바꾼 사본에서 네트워크가 없는 상태로 `up --no-deps mirror` → `etude-sandbox` 가 ICC 끔·NAT 켬·10.250.0.0/22 로 생기고, 그 네트워크의 dind 가 `10.250.0.1:5000` 미러로 busybox 를 받음 `검증됨`(재검토 2회차).

## 배포 (서버 상태 변경, 사용자 승인 뒤)

설정이 compose 에 있으므로 코드 배포 한 번으로 반영된다. 서버 `.env.prod` 는 고치지 않는다.

1. compose 가 `etude-sandbox` 네트워크를 만든다(mirror 를 올릴 때).
2. compose 파일이 바뀌었으므로 mirror·backend·nginx 를 다시 맞춘다. mirror 는 `10.250.0.1:5000` 에도 열리고(받아 둔 이미지는 볼륨에 남음), backend 는 `SANDBOX_NETWORK`·새 미러 주소로 다시 만들어진다. 이때 진행 중인 실습 세션은 끊긴다(백엔드 교체와 같음).
3. 확인(서버 읽기): 새 실습 컨테이너가 `etude-sandbox` 에 붙는지(`docker inspect`), 도커 실습에서 `docker pull alpine` 이 되는지.
4. 되돌리기: compose 의 `SANDBOX_NETWORK` 줄을 지우고 `DOCKER_REGISTRY_MIRROR` 를 예전 값 `http://${MIRROR_BIND_IP:-172.17.0.1}:5000` 으로 돌려 다시 배포한다. 네트워크는 남아도 해가 없다.

### 배포 결과 (run 46789957065, 커밋 3db0545, 2026-12-02 01:51 UTC 성공)

서버에 읽기로만 접속해 확인했다(2026-12-02 02:11 UTC).

- 네트워크 `etude-sandbox`: `enable_icc=false`, 서브넷 `10.250.0.0/22`, 게이트웨이 `10.250.0.1`, IPv6 끔, internal 아님(바깥 통신 가능). `검증됨`.
- 미러 `etude-mirror`: `127.0.0.1`·`172.17.0.1`·`10.250.0.1` 세 곳의 5000 에 열려 있다(`ss -ltn` 확인). 호스트에서 `http://10.250.0.1:5000/v2/_catalog` 가 alpine·busybox·hello-world·nginx·redis·ubuntu 를 돌려준다. `검증됨`.
- 백엔드 환경: `SANDBOX_NETWORK=etude-sandbox`, `DOCKER_REGISTRY_MIRROR=http://10.250.0.1:5000`. `검증됨`.
- 실습 컨테이너: 배포 뒤 만들어진 리눅스 실습 1개(02:05 UTC)가 `etude-sandbox` 에 `10.250.0.4` 로 붙었다. 배포 전 컨테이너는 남아 있지 않다. `검증됨`(표본 1개).
- 도커 실습에서 미러로 이미지 받기: 배포 뒤 미러 기록에는 배포 때 호스트 도커가 받은 redis(요청 Host `127.0.0.1:5000`)와 확인용 curl 뿐이고, 실습 컨테이너 안의 도커가 보낸 요청은 아직 없다. `미검증`. 누군가 도커 실습에서 `docker pull alpine` 을 하면 미러 기록에 Host `10.250.0.1:5000` 요청이 남는지 다시 본다.
- nginx 는 다시 만들어지지 않았다(Up 22시간). 2단계 설명과 달리 nginx 설정은 바뀌지 않아 compose 가 건드리지 않은 것으로 보이며 동작에는 영향이 없다.
