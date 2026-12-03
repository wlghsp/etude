# 리눅스·네트워크 책으로 콘텐츠 보강 후보 (2026-12-03)

## 배경·범위

사용자 요청(2026-12-03): 책 폴더의 리눅스·네트워크 책을 확인해 더 보강할 분야를 목록으로 만들고, 추천 순서대로 하나씩 진행한다. 깊은 주제는 **만들 수 있는 한 실습으로** 만든다(퀴즈만으로 두지 않는다).

- 책 내용은 옮기지 않고 주제·관점만 참고해 새로 쓴다.
- 문제 내용의 유일한 출처는 세트 원본 `scripts/content-gen/new_sets/setNNN.py` 다. 이 문서에는 문제 표를 두지 않는다.
- 세트 번호는 **980~999**, 새 단원이 필요하면 단원 id **120~129** 를 쓴다(다른 책 보강: 시스템 설계 904~939·단원 92~99, k8s 940~959·100~109, DB 960~979·110~119). 쓰기 전에 `git fetch` 후 `new_sets` 와 마이그레이션을 다시 확인한다.
- k8s 네트워크(kube-proxy·CNI 등)는 k8s 책 작업이 맡는다. 여기서는 다루지 않는다.
- 샌드박스 한계: `linux-net` 은 `NET_ADMIN` 만 있고 네트워크 none, 장치는 `lo` 와 `veth` 뿐이다. **netns 로 여러 대를 엮는 실습은 sysbox 뒤(2단계)** 라 후보에서 뺐다. `/proc/sys` 는 읽기 전용이라 sysctl 쓰기 실습도 안 된다.

## 참고한 책 (`awesome-book-collection`)

| 약칭 | 책 | 쓸 만한 부분 |
|---|---|---|
| HLW | How Linux Works 3판 (Brian Ward, 2021) | 3장 장치·sysfs, 5~6장 부팅·init, 7장 로그·시간·cron·at·사용자 타이머·PAM, 8장 프로세스·스레드·lsof·cgroup, 9~10장 네트워크 설정·서비스·소켓·유닉스 소켓 |
| KR | Computer Networking: A Top-Down Approach 8판 (Kurose·Ross, 2021) | 2장 HTTP 캐시·조건부 요청·소켓 프로그래밍, 3장 신뢰 전송·흐름 제어·혼잡 제어, 4장 IP·단편화, 5장 라우팅 알고리즘·OSPF·BGP, 6장 스위치·데이터센터 |
| NW | Network Warrior 2판 (Donahue, 2011) | 2~8장 스위치·VLAN·트렁크·링크 집계·스패닝 트리, 10~11장 라우팅 프로토콜·관리 거리·재분배, 31~33장 QoS·혼잡 판단, 38장 NTP, 39장 장애 |
| NPA | Network Programmability and Automation (O'Reilly, 2018) | 5~6장 데이터 형식·템플릿, 부록 A macvlan·netns — **자동화 분야(로드맵)로 넘긴다** |
| 기타 | Networking Fundamentals(Packt), Networking All-in-One For Dummies, OS 교과서들, `mqtt/` | 기초 범위가 지금 세트와 겹치거나(기초 책), 우리 실무와 멀다(MQTT·무선·통신 회선) |

## 지금 세트와 비교한 결과

로컬 MariaDB 에 스냅샷과 마이그레이션을 모두 적용해 조회했다(`코드상 확인됨`, 2026-12-03 master `6cc1786`).

- **리눅스 201세트(단원 14개)**: 파일·텍스트·쉘·권한·systemd·디스크·로그는 실습까지 충분하다(오히려 과밀). cgroup 은 729·806 에서 샘플 읽기로 이미 깊게 다룬다.
- **네트워크 54세트(단원 7개)**: 주소·경로·DNS·TLS·방화벽·NAT·tc·장애 상황집이 있고, 빈틈 보고서(`gap_network.md`) 백로그는 거의 다 만들어졌다.
- 키워드로 찾은 빈 곳(문제 본문·해설·setup 전체 검색, 0~2건):
  - 리눅스: 스레드(`ps -L`, `/proc/PID/task`), 유닉스 도메인 소켓과 소켓 활성화(`.socket` 유닛), 일회성 예약(`at`, `systemd-run`), 장치 파일·sysfs·udev, initramfs·커널 명령줄, chrony 읽기.
  - 네트워크: TCP 신뢰 전송·흐름 제어·혼잡 제어(418 은 sysctl 옵션 퀴즈뿐), listen 큐 넘침(`nstat` ListenOverflows, ss Recv-Q), `SO_REUSEADDR`, HTTP 캐시·조건부 요청(ETag·304)·연결 재사용, 경로 MTU 발견(PMTUD), QoS(shaping·policing), 라우팅 프로토콜(OSPF·BGP·관리 거리 0건), 스패닝 트리·링크 집계 운영(378 에 개념 몇 줄뿐), 데이터센터 구조(spine-leaf·ECMP).

## 후보 목록

환경 열: `linux` = 기본 실습(ubuntu, perl·nc·ss·nstat 있음, python 없음), `systemd` = `linux-systemd`(rocky, systemd 가 PID 1), `net` = `linux-net`(심화, NET_ADMIN).

| # | 주제 | 책·장 | 형식 | 환경 | 채우는 빈틈 |
|---|---|---|---|---|---|
| 1 | 서버 소켓의 대기열: listen 백로그와 accept 큐, `ss -lnt` 의 Recv-Q·Send-Q, `nstat` 의 넘침 카운터, 재시작 때 `Address already in use` 와 `SO_REUSEADDR` | KR 3.5, HLW 10장 | 실습 | linux | 711 의 한 문제·418 퀴즈뿐, 직접 넘치게 해 보는 실습 없음 |
| 2 | TCP 는 어떻게 믿을 만하게 보내나: 순서 번호·ACK, 흐름 제어(rwnd), 혼잡 창(cwnd)·느린 시작·빠른 재전송, CUBIC 과 BBR | KR 3.4~3.7 | 퀴즈 + 심화 실습(지연·손실을 넣고 `ss -ti` 의 rtt·cwnd·retrans 읽기, iperf3 처리량 비교) | net | 개념 0건, 418 은 옵션 이름 퀴즈 |
| 3 | 유닉스 도메인 소켓과 소켓 활성화: `nc -U`, `ss -x`, 소켓 파일 권한으로 막기, `.socket` 유닛이 연결을 받아 서비스를 띄우는 흐름 | HLW 10.9~10.10, 6.3 | 실습 | linux + systemd | 0건 (도커 소켓 권한 문제의 바탕) |
| 4 | HTTP 캐시와 조건부 요청: Cache-Control·max-age, ETag·If-None-Match 와 304, Last-Modified, 연결 재사용(keep-alive), HTTP/2·3 개념 | KR 2.2 | 실습(작은 perl 서버) + 퀴즈 몇 문제 | linux | 569 는 상태 코드·헤더·리다이렉트까지, 캐시 0건 |
| 5 | 스레드와 열린 파일 깊게: `ps -eLf`·`/proc/PID/task`, 스레드 수 한도(pids.max), `lsof -p`·`-i`·`+L1`, fd 한도와 `Too many open files` | HLW 8.1~8.4 | 실습 | linux | 스레드 0건, lsof 는 단편적 |
| 6 | 경로 MTU 와 단편화: DF 비트, `ping -M do -s`, `tracepath` 의 pmtu, 큰 패킷만 실패하는 증상 재현 | KR 4.3, HLW 9장 | 심화 실습 | net (`lo` MTU 를 줄여 재현) | 617 에 샘플 읽기 한 문제뿐 |
| 7 | 대역폭 제어: shaping(tbf) 과 policing(police) 의 차이, 큐 길이와 지연, 혼잡한지 판단하기 | NW 31~33장 | 심화 실습 | net | 437 퀴즈·842 netem 뿐 |
| 8 | 한 번만 예약하기: `systemd-run --on-active`·`--on-calendar`, 일시 타이머, `list-timers`, 사용자 타이머와 linger, at 와의 차이 | HLW 7.6~7.8 | 실습 | systemd | at·systemd-run 거의 0건 |
| 9 | 장치 파일과 sysfs: 문자·블록 장치와 major·minor, `/sys/class/net` 에서 링크 상태·카운터 읽기, `dd` 로 이미지 다루기, udev 규칙 읽기 | HLW 3장 | 실습 + 퀴즈 몇 문제 | linux | udev·sysfs 0건 |
| 10 | 스위치 운영: 스패닝 트리·브로드캐스트 스톰, 트렁크·네이티브 VLAN, 링크 집계(LACP)·`/proc/net/bonding` 읽기, 속도·이중 모드 불일치 | NW 2~8장, KR 6.4 | 퀴즈 + 샘플 읽기 | linux | 378 개념 몇 줄뿐 (실제 스위치·본딩 모듈 없음) |
| 11 | 라우팅 프로토콜: 거리 벡터와 링크 상태, OSPF 영역, BGP 의 AS·경로 선택, 관리 거리, 재분배 루프 | KR 5.2~5.4, NW 10~11장 | 퀴즈 | quiz | 0건 (실습은 netns·FRR 이 필요해 2단계) |
| 12 | 부팅 깊게: 커널 명령줄, GRUB 기본값, initramfs, rescue·emergency target, 루트 비밀번호 복구 순서 | HLW 5~6장 | 퀴즈 + 샘플 읽기 | quiz 또는 linux | 541 기본뿐 (부트로더가 없어 실제 부팅 실습 불가) |
| 13 | 시간 동기화: chrony `tracking`·`sources` 읽기, 시간 차이가 부르는 장애(TLS·Kerberos·로그 순서), 시간대 | HLW 7.5, NW 38장 | 퀴즈 + 샘플 읽기 | linux | 75·806 에 몇 줄뿐 |
| 14 | 데이터센터 네트워크: spine-leaf, 오버서브스크립션, ECMP, 이중화 설계 | KR 6.6, NW 35장 | 퀴즈 | quiz | 0건 |

만들지 않는 것: 네트워크 자동화(YAML·Jinja·API, NPA) → 로드맵의 **자동화 분야**에서 다룬다. 여러 대 라우팅·VRRP 실습(netns 필요, 2단계). 무선·통신 회선·VoIP·MQTT(실무 거리). k8s 네트워크(k8s 책 작업).

## 추천 순서

1. **1 → 2** : 운영에서 자주 겪고(연결 폭주·느린 전송) 지금 가장 비어 있는 TCP 쪽부터.
2. **3 → 4 → 5** : 기본 실습 환경에서 바로 되는 리눅스·HTTP 실습.
3. **6 → 7** : `linux-net` 심화 실습.
4. **8 → 9** : systemd·장치 실습.
5. **10 → 11 → 12 → 13 → 14** : 실습이 어려워 퀴즈·샘플 읽기로 만드는 개념 세트.

세트마다 기존 방식대로 원본 작성 → 생성기 → 독립 점검(읽기 전용) → `verify:quests` 3회(정답 통과·무행동 실패) → 커밋. 쉬운 실습은 해당 단원의 관련 퀴즈 뒤에, 심화는 단원 끝 심화 구간에 둔다.

## 진행 기록

| 세트 | 후보 | 상태 |
|---|---|---|
| 980 | 1 서버 소켓 대기열 (단원 68, 565 뒤) | 독립 점검 반영, verify 3회 6/6, master f31b3f0 |
| 981·982 | 2 TCP 신뢰 전송 퀴즈 + 손실·흐름 제어 심화 실습(linux-net, 손실은 iptables statistic) | 독립 점검 반영, verify 3회 6/6, master 1ae529d |
| 983 | 3 유닉스 도메인 소켓 (단원 69, 880 뒤). 남은 소켓 파일은 760 과 겹쳐 빼고 폴더 권한으로 | 독립 점검 PASS, verify 3회 5/5, master e94330d |
| 984 | 3 systemd 소켓 활성화 (리눅스 단원 58, 547 뒤) | 독립 점검 PASS 반영, verify 3회 5/5(기반 Rocky 이미지) |
| 985 | 4 HTTP 캐시·조건부 요청 (네트워크 단원 84, 569 뒤) | 독립 점검 지적 반영, verify 3회 6/6 |
| 986 | 5 스레드와 열린 파일 (리눅스 단원 53, 652 뒤). 681·728·548 과 겹치는 각도는 빼고 TID↔덤프, 한도 대비 사용률, fd 누수로 | 재검토 PASS, verify 3회 4/4, master c15c80c |
| 987 | 6 경로 MTU 블랙홀 (네트워크 단원 43, 844 뒤, 심화, linux-net). INPUT `-m length` 로 블랙홀, lo TSO·GSO 끔 | 독립 점검 PASS 반영, verify 3회 3/3, master ecd4484 |
| 988 | 7 대역폭 제한과 큐 지연 (네트워크 단원 68, 842 뒤, 심화, linux-net). tbf·htb 로 shaping, hashlimit 로 policing | 독립 점검 PASS 반영, verify 3회 4/4, master 1a28109 |
| 989 | 8 systemd 타이머 운영 (리눅스 단원 58, 984 뒤). 실패한 예약 작업, 달력 표현식, Unit= 오타, 임시 예약 취소 | 재검토 PASS, verify 4/4(기반 Rocky 이미지), master 01f51f4 |
| 990 | 9 장치 파일과 sysfs (리눅스 단원 59, 761 뒤). 장치 번호, /sys 보고 스크립트, /dev/full 쓰기 실패, udev 규칙 읽기 | 독립 점검 PASS 반영, verify 4/4, master 9f5d38b |
| 991 | 10 스위치·링크 운영 읽기 (네트워크 단원 47, 378 뒤). 본딩·LACP·이중 모드·MAC 플래핑 표본 + STP·스톰·네이티브 VLAN 퀴즈 | 독립 점검 PASS 반영, verify 4/4, master 139d1f8 |
| 992 | 11 라우팅 프로토콜 퀴즈 (네트워크 단원 47, 573 뒤) | 독립 점검 PASS 반영, master 343134e |
| 993 | 12 부팅 깊게 (리눅스 단원 59, 541 뒤). 루트 장치 추적, fstab nofail, initramfs 빠진 모듈 + GRUB(grubby)·rd.break 퀴즈 | 재검토 PASS, verify 3/3 |
| 994 | 13 시간 동기화 읽기 (리눅스 단원 59, 993 뒤). tracking 앞섬·늦음, sources 의 Reach 0·거짓 시계, ppm 하루 오차 + slew/step·Kerberos·timedatectl 퀴즈 | 점검 PASS, verify 3/3 |
| 995 | 14 데이터센터 망 설계 퀴즈 (네트워크 단원 47, 992 뒤). spine-leaf, 오버서브스크립션 계산, ECMP 흐름 해시, spine 점검 순서, 이중 연결, BFD, DC 의 BGP | 점검 PASS(권고 3 반영) |
