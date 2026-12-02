# 명세 — 네트워크 실전 실습 샌드박스 `linux-net` (1단계)

> 상태: **구현 중** (2026-12-02). 사용자 승인(2026-12-02): 1단계만 만든다(NET_ADMIN, 네트워크 없음). 여러 대를 엮는 2단계(netns)는 sysbox 도입 뒤로 미룬다. 서버 커널 패치 유지를 운영 절차로 남기고, 공개 가입을 열기 전에 이 샌드박스를 다시 검토한다.

## 배경

네트워크 분야 점검(2026-12-02, [단원 나누기 6차](spec_unit_split_round6_network.md))에서 iptables·NAT·tc·정책 라우팅 실습이 모두 샘플 출력 읽기와 명령 적기에 그친다는 점이 가장 큰 빈틈으로 나왔다. 기존 `linux` 샌드박스에 `NET_ADMIN` 이 없어서다. 네트워크만 공부하는 구성원이 "직접 해 보는" 어려운 과제를 원했다.

**결정 갱신.** 2026-11-20 결정(`lessons.md`: 비특권 샌드박스에서 못 하는 영역은 샘플 읽기 + 명령 적기로 만든다)을 네트워크 분야에 한해 바꾼다. 기존 세트는 그대로 두고, 이 샌드박스로 심화 실습을 더한다.

## 범위

- 새 샌드박스 타입 `linux-net`: 이미지 `etude-linux-net`, 컨테이너는 `NET_ADMIN` 만 더하고 네트워크는 `none`.
- 심화 실습 5세트(840~844, 모두 `b.advanced = True`): 방화벽 직접 세우기, NAT·포트 리다이렉트와 conntrack, tc 로 지연·손실 넣고 재기, 경로와 정책 라우팅, 직접 고치는 연결 장애 상황집. 세트 원본 `new_sets/set840~844.py`.
- 범위 밖: netns·veth 로 여러 대를 엮는 실습(2단계, `CAP_SYS_ADMIN` 이 필요해 sysbox 뒤로), 인터넷이 필요한 실습, `sysctl` 쓰기(컨테이너의 `/proc/sys` 는 읽기 전용).

## 설계

| 항목 | 값 | 이유 |
|---|---|---|
| 권한 | `CapAdd: ['NET_ADMIN']`, Privileged 아님, 도커 기본 seccomp·AppArmor 그대로 | iptables·nft·tc·ip route/rule/link 를 컨테이너 자신의 네트워크 네임스페이스 안에서만 바꾼다 |
| 네트워크 | `NetworkMode: 'none'` (`SANDBOX_NETWORK` 를 쓰지 않음) | 루프백만 있다. 실습 네트워크(`etude-sandbox`)·인터넷에 닿지 않으므로 주소 위조·ARP 스푸핑·스캔으로 다른 학습자나 게이트웨이를 건드릴 수 없다 |
| 자원 | `sandboxLimits('default')` (512MiB, 1 CPU, 512 pids) | linux 와 같다 |
| 실습 망 | setup 이 `dummy` 장치(`lab0` 등)에 주소를 붙인다. 클라이언트는 `nc -s 주소` 로 출발지를 고른다 | 같은 컨테이너 안이라 패킷은 모두 `lo` 로 오간다. 그래서 문제는 장치(`-i lo`)가 아니라 주소로 거르게 한다 |
| 이미지 | ubuntu:22.04 + iproute2, iptables, nftables, conntrack, tcpdump, iputils-ping, netcat-openbsd, curl, iperf3, ethtool, perl | 실습 도구. 인터넷이 없으니 실습 중 설치는 안 된다 |

앱(`terminal.ts`)과 검증 러너(`verify/docker-sandbox.ts`)는 같은 헬퍼 `netLabHost()`(`sandbox-runtime.ts`)에서 위 값을 받는다(한 곳). 컨테이너 생성 방식은 linux 기본 핸들러와 같고(`/bin/bash`, setup 실행), HostConfig 의 네트워크·권한만 다르다.

DB: `sandbox` 행 `('linux-net', 'etude-linux-net', NULL, FALSE, …)` 을 마이그레이션으로 넣는다(`NOT EXISTS`). 이미지 빌드는 `deploy.yml` 의 빌드 목록에 한 줄을 더한다.

## 위험과 대응

- **커널 공격면.** `NET_ADMIN` 은 학습자에게 nf_tables·tc·netlink 코드를 직접 열어 준다. 이 코드에서는 컨테이너 탈출로 이어진 권한 상승 취약점이 여러 번 나왔다(예: CVE-2022-1015, CVE-2023-32233, CVE-2024-1086. 보통은 사용자 네임스페이스로 이 권한을 얻는 경로였는데, 여기서는 처음부터 준다). 탈출하면 같은 호스트의 DB·`.env.prod`·다른 컨테이너가 노출된다([Privileged 격리 명세](spec_privileged_sandbox_isolation.md)의 위험과 같은 결과).
- **위협 모델.** 사용자는 사내 구성원이고 현실적인 위험은 악의보다 실수와 호기심이다([k8s 세션 권한 명세](spec_k8s_session_permissions.md)와 같음). 알려진 취약점을 일부러 쓰는 공격은 이 모델 밖이다. 다만 패치하지 않은 커널은 그 문턱을 크게 낮추므로 아래 운영 조건을 둔다.
- **운영 조건.**
  1. 서버 커널 보안 업데이트를 유지한다. 절차: [`docs/ops/guide_kernel_updates.md`](../ops/guide_kernel_updates.md). 최소 월 1회, 그리고 netfilter 관련 커널 취약점 공지가 있을 때.
  2. **공개 가입(사외 사용자)을 열기 전에 이 샌드박스를 다시 검토한다.** 선택지: sysbox(사용자 네임스페이스 안의 root) 또는 gVisor 로 옮기기, 아니면 `linux-net` 세트를 닫기.
  3. 문제가 생기면 끄는 방법: 운영 DB 에서 840~844 세트를 비공개(`is_public = FALSE`)로 한다. 코드 배포는 필요 없다. (`sandbox` 행은 세트가 외래 키로 참조해 지울 수 없다.)

## 수용 조건

1. `netLabHost()` 가 `{ CapAdd: ['NET_ADMIN'], NetworkMode: 'none' }` 을 돌려준다(단위 테스트).
2. 앱이 `linux-net` 세트의 터미널을 열면 위 HostConfig 와 기본 자원 상한, `etude=sandbox` 라벨로 컨테이너를 만든다. `SANDBOX_NETWORK` 가 있어도 `none` 이다(단위 테스트).
3. 검증 러너가 `linux-net` 을 지원하고 같은 HostConfig 를 쓴다(단위 테스트).
4. 이미지 안에서 `iptables -S`, `nft list ruleset`, `tc qdisc add dev lo root netem delay 10ms`, `ip link add lab0 type dummy`, `conntrack -L` 이 된다. 실습 컨테이너에서 바깥(게이트웨이·인터넷)으로 나가지 못한다. `검증됨` 은 로컬 도커 실측으로 적는다.
5. 840~844 의 정답이 `verify:quests` 를 통과하고, 아무것도 하지 않으면 실패한다.

## 2단계 (보류)

라우터 두세 대를 netns·veth 로 엮는 실습(비대칭 경로, 진짜 NAT 뒤 클라이언트, VXLAN)은 네임스페이스 생성에 `CAP_SYS_ADMIN` 이 필요하다. Privileged 에 가까워지므로 sysbox(`spec_privileged_sandbox_isolation.md` 조각 A) 운영 도입 뒤에 다시 연다.
