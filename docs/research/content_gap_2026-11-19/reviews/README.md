# 새 세트 점검 기록 (빈틈 보강 라운드, 2026-11-19)

새로 만든 세트를 **독립 에이전트가 읽기 전용으로 점검**한 결과와, 그 결과를 어디에 반영했는지의 기록이다.
다음에 같은 세트를 다시 점검할 때 **이미 지적·반영된 것을 반복하지 않고**, 아래 점검 기준과 남은 사항부터 보면 된다.

## 점검 이력

| 세트 | 주제 | 점검 파일 | 반영 위치 | 실행 검증 (`verify:quests`) |
|---|---|---|---|---|
| 502·503·504 | 트랜잭션·락 / MariaDB 상황집1 / Git 인증 | [review_502-504.md](review_502-504.md) | 생성기 `gen_pilot_sets.py` 에서 직접 수정 | 통과 |
| 505·506·507 | EXPLAIN / 슬로우쿼리 / 계정·권한 | [review_505-507.md](review_505-507.md) | `new_sets/review_fixes.py` | 통과 |
| 508·509·510 | binlog PITR / SQL 함수 / JOIN·UNION | [review_508-510.md](review_508-510.md) | 위와 같음 | 통과 |
| 512 | k8s PV·PVC | [review_512.md](review_512.md) | 위와 같음 | 통과 |
| 513·514 | DB 느림·로그·디스크 / DB 복구 | [review_513-514.md](review_513-514.md) | 위와 같음 | 통과 (49개 중) |
| 515~518 | 서비스 기동 실패 / 디스크 / 접근 거부 / 패키지 실패 | [review_515-518.md](review_515-518.md) | 위와 같음 | 통과 |
| 519·520·521 | Docker 네트워크 / 볼륨 / 이미지·빌드 | [review_519-521.md](review_519-521.md) | 위와 같음 | 통과 24/24 (로컬 미러 사용) |
| 522~527 | 서브쿼리·EXISTS / 윈도·WITH / DB 보안 / 모델링 관계 / 정규화 / Redis 캐시 | [review_522-527.md](review_522-527.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set522~527.py` 직접 수정 | 통과 38/38 |
| 528~533 | 도커: 레지스트리 쓰기 / 레지스트리 오류 / 포트 공개 / compose 상황집 / 도커 보안 / 네트워크 안쪽 | [review_528-533.md](review_528-533.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set528~533.py` 직접 수정 | 통과 43/43 (로컬 미러 사용, 지적 반영 뒤 재검증 통과) |
| 534~541 | 리눅스: 디스크·파티션 / 파일시스템 / fstab·스왑 / LVM / dnf·rpm / apt·dpkg / 방화벽·SELinux 읽기 / 부팅·복구 | [review_534-541.md](review_534-541.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set534~541.py` 직접 수정 | 통과 47/47. 샌드박스 제약(mount·LVM·firewalld·SELinux 불가)으로 읽기형·샘플 출력 파일 실습이 많음 |
| 542~544 | 리눅스: sudo 위임 / ACL·특수 권한 / 계정 정책 | [review_542-544.md](review_542-544.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set542~544.py` 직접 수정 | 통과 20/20 (에이전트 보고). 542 는 setup 이 apt 로 sudo 설치(네트워크 필요) |
| 545~547 | 리눅스: 네트워크 영구 설정(샘플 읽기) / 로그 체계 / systemd 심화 | [review_545-547.md](review_545-547.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set545~547.py` 직접 수정 | 통과 19/19 (에이전트 보고). 546 은 setup 이 dnf 로 logrotate·rsyslog 설치(네트워크 필요) |
| 548~550 | 리눅스: 성능 병목 심화(샘플 읽기) / SSH 강화 / 커널 매개변수·모듈(샘플 읽기) | [review_548-550.md](review_548-550.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set548~550.py` 직접 수정 | 통과 18/18 (에이전트 보고) |
| 551·552 | 도커: 볼륨 백업·복원 / Compose 구성 | [review_551-552.md](review_551-552.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set551·552.py` 직접 수정 | 통과 15/15 (에이전트 보고, 로컬 미러). `!override` 도입 버전은 미확인이라 해설에서 뺌 |
| 553·554 | 도커: 이미지 작게·안전하게 / 로그·이벤트·자원 | [review_553-554.md](review_553-554.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set553·554.py` 직접 수정 | 통과 14/14 (에이전트 보고). 크기 검사는 `docker history` 레이어 크기 사용(저장소 종류와 무관), 샌드박스 저장소 종류는 미확인 |
| 555·556 | 도커: docker context / 네트워크 드라이버 개념 | [review_555-556.md](review_555-556.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set555·556.py` 직접 수정 | 통과 6/6 (에이전트 보고) |
| 557~564 | DB 잔여: 격리 수준 4종 / 락 종류(공유·갭·MDL) / 상태 지표 / 문자셋·시간대 / 온라인 DDL·배치 삭제 / 복제 직접 구성(mariadbd 두 개) / Redis 보안·ACL / Redis 복제 | [review_557-564.md](review_557-564.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set557~564.py` 직접 수정 | 통과 55/55 (점검 지적 반영 뒤 재검증 포함, 직접 실행: 557 7, 558 7, 559 8, 560 7, 561 7, 562 6, 563 7, 564 6). 562 는 한 컨테이너에 mariadbd 두 개를 띄워 실제 복제 구성 |
| 565~569 | 네트워크: TCP 연결의 일생 / TLS·인증서 / 서브넷 계산 / ping·traceroute·mtr 읽기 / HTTP·curl | [review_565-569.md](review_565-569.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set565~569.py` 직접 수정 | 통과 33/33(점검 지적 반영 뒤 재검증 포함). 비특권 샌드박스(NET_ADMIN 없음, iptables·tcpdump·dig 없음)라 nc·ss·openssl·curl·perl 서버와 샘플 출력으로 구성 |
| 570~574 | 네트워크: dig 출력 읽기 / iptables 규칙 / NAT·포트포워딩 / 라우팅 테이블 / tcpdump 출력 | [review_570-574.md](review_570-574.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set570~574.py` 직접 수정 | 통과 32/32(점검 지적 반영 뒤 재검증 포함). 비특권 샌드박스(NET_ADMIN 없음, iptables·tcpdump·dig 없음)라 dig·iptables·NAT·ip route·tcpdump 는 샘플 출력 읽기와 명령 작성으로 구성 |
| 575~576 | 네트워크 상황집: 방화벽·NAT·경로 / 이름·TLS·HTTP | [review_575-576.md](review_575-576.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set575·576.py` 직접 수정 | 통과 12/12(점검 지적 반영 뒤 재검증 포함). 현장에서 모은 출력(샘플)을 읽는 방식, 576:4 는 /etc/hosts 를 실제로 고침 |
| 577~582 | 스토리지: 디스크 가득 참 / 파일시스템 손연습 / 파일시스템 장애 상황집 / LVM·RAID 상태 읽기 / 백업·복원 / 디스크 I/O 성능 읽기 | [review_577-582.md](review_577-582.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set577~582.py` 직접 수정 | 통과 36/36(점검 지적 반영 뒤 재검증 포함). 비특권 샌드박스(마운트·LVM·mdadm·iostat·fio 없음)라 ext4 이미지 파일에 e2fsprogs 를 쓰는 실습과 샘플 출력 읽기로 구성 |
| 583~586 | 가상화 상황집(1·2) / OpenStack 상황집(1·2) | [review_583-586.md](review_583-586.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set583~586.py` 직접 수정 | 통과 25/25(점검 지적 반영 뒤 재검증 포함). libvirt·OpenStack 이 없는 샌드박스라 현장 출력(샘플) 읽기와 명령 작성으로 구성 |
| 587~591 | 네트워크: ip·ss 실전 / nftables·firewalld·conntrack 읽기 / ssh 터널·점프 호스트 / IPv6 기초 / 부하 분산·VIP 개념(퀴즈) | [review_587-591.md](review_587-591.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set587~591.py` 직접 수정 | 통과 24/24(실습 4세트, 지적 반영 뒤 재검증 포함). ip·ss·ssh-keygen·ping -6 은 실제로 확인, nft·firewall-cmd·conntrack 은 샘플 읽기 |
| 592~595 | 스토리지: 파일시스템 개념(퀴즈) / 매체·성능 용어(퀴즈) / Ceph 상태 읽기 / iSCSI·NFS 읽기 | [review_592-595.md](review_592-595.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set592~595.py` 직접 수정 | 통과 12/12(실습 2세트, 지적 반영 뒤 재검증 포함). Ceph·iSCSI·NFS 가 없는 샌드박스라 샘플 출력 읽기 |
| 596~598 | 스토리지: Ceph 구조(퀴즈) / 디스크 건강 점검(SMART) / LVM·RAID·NFS 장애 상황집 | [review_596-598.md](review_596-598.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set596~598.py` 직접 수정 | 통과(실습 2세트, 지적 반영 뒤 재검증 포함). smartctl·LVM·mdadm·NFS 가 없는 샌드박스라 샘플 읽기 |
| 599~602 | 가상화: 원리(퀴즈) / KVM 호스트 확인·VM 상태 읽기 / 도메인 XML 고치기 / CPU·메모리 오버커밋 계산 | [review_599-602.md](review_599-602.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set599~602.py` 직접 수정 | 통과 18/18(실습 3세트, 지적 반영 뒤 재검증 포함). libvirt 가 없는 샌드박스라 샘플 읽기·일반 파일 XML 편집으로 구성 |
| 603~608 | 가상화(virt-install·cloud-init, 스냅샷·qemu-img, 브리지, VM vs 컨테이너 퀴즈) / OpenStack(CLI·REST API, 이미지·서버 이동) | [review_603-608.md](review_603-608.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set603~608.py` 직접 수정 | 통과 30/30(실습 5세트, 지적 반영 뒤 재검증 포함). cloud-init 설정·openrc 는 일반 파일로 실제 작성, 나머지는 샘플 읽기·명령 작성 |
| 609~611 | 가상화(스토리지 풀→볼륨, 느린 VM 진단, Open vSwitch 입문) | [review_609-611.md](review_609-611.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set609~611.py` 직접 수정 | 통과 16/16. 체크 정규식 분리·힌트 일반화·qcow2 subdriver 반영 |
| 612~614 | 가상화(가상 NIC 성능, SR-IOV·패스스루, libvirt 보안) | [review_612-614.md](review_612-614.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set612~614.py` 직접 수정 | 통과 10/10. 정규식 정확화(virt_image_t·큐 수)·순서 유일성 보강 |
| 615~617 | 네트워크(iperf3, VXLAN·WireGuard, 연결 장애 상황집) | [review_615-617.md](review_615-617.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set615~617.py` 직접 수정 | 통과 16/16. 빈 파일이 통과하던 awk 체크 수정 |
| 618~620 | OpenStack(Ceph 연계, Swift ACL·tempurl, Octavia·QoS·라우터 HA) | [review_618-620.md](review_618-620.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set618~620.py` 직접 수정 | 통과 14/14. 헬스 모니터 옵션 의미·LB 명령 형식 수정 |
| 621~623 | 스토리지(LUKS, ACL·쿼터, 복제 vs 이레이저 코딩) | [review_621-623.md](review_621-623.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set621~623.py` 직접 수정 | 통과 13/13. 줄 가로지르는 결합 체크를 한 줄 파이프로 수정 |
| 624 | 가상화(nwfilter: clean-traffic, 필터 적용·확인, IP 변경 후 차단) | [review_624.md](review_624.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set624.py` 직접 수정 | 통과 6/6. 따옴표·`--connect` 변형 허용 |
| 625·626 | Git(포크·upstream 기여, 상황집 2: 병합 되돌리기·강제 push 복구·작성자·CRLF·prune·stash) | [review_625-626.md](review_625-626.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set625·626.py` 직접 수정 | 통과 12/12. 순서 고정, 빈 커밋 차단, 힌트 누설 제거 |
| 627·628 | Git(서브모듈 손연습, 팀 협업 흐름·브랜치 전략·hotfix·squash) | [review_627-628.md](review_627-628.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set627·628.py` 직접 수정 | 통과 8/8. HEAD 의 .gitmodules 확인, 힌트 누설 제거 |
| 629~631 | k8s(볼륨 마운트 상황집, DNS·Ingress 상황집, kubeconfig) | [review_629-631.md](review_629-631.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set629~631.py` 직접 수정 | 통과 20/20(로컬 k3d). Multi-Attach 교착 정정, 빈칸 복수 정답 제거, 위조 kubeconfig 차단 |
| 632·633 | k8s(Pod Security 손연습, kubectl debug 사본) | [review_632-633.md](review_632-633.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set632·633.py` 직접 수정 | 통과 11/11(로컬 k3d). 임시 컨테이너 권한 없음 → --copy-to 로 재설계 |
| 634 | DB(InnoDB 핵심 설정, mariadb-backup 절차) | [review_634.md](review_634.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set634.py` 직접 수정 | 통과 5/5. 복원 순서 고정, 힌트 누설 제거 |
| 635 | Git 인증 오류 상황집(publickey·개인키 권한·서버 키 변경·계정·키 선택) | [review_635.md](review_635.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set635.py` 직접 수정 | 통과 5/5. 컨테이너 안 sshd 로 ssh 오류 실제 재현 |
| 637 | DB 동시성 사고 재현 (1)(갱신 손실·원자적 갱신·비관적/낙관적 락·중복 주문·멱등) | [review_637.md](review_637.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set637.py` 직접 수정 | 통과 7/7. 두 세션은 백그라운드 실행으로 재현 |
| 638 | DB 동시성 사고 재현 (2)(SKIP LOCKED 작업 큐·write skew·데드락 재시도) | [review_638.md](review_638.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set638.py` 직접 수정 | 통과 5/5. 시간 기준 체크(5초)로 줄 서기 구분 |
| 639 | k8s Helm 릴리스 운영(이력·되돌리기·get values/manifest·실패 복구·--atomic·upgrade --install) | [review_639.md](review_639.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set639.py` 직접 수정 | 통과 8/8. k8s 이미지에 python3·jq 없음, 체크 15초 제한 |
| 640 | Git 되돌리기 손연습(reset 세 모드·ORIG_HEAD·--source 복원·범위 revert·revert 충돌·fsck) | [review_640.md](review_640.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set640.py` 직접 수정 | 통과 6/6 |
| 641 | 리눅스 링크·신호·날짜·백그라운드 손연습(하드 링크·inode, 깨진 링크, HUP 다시 읽기, TERM 무시, 날짜 백업, 중괄호, wait) | [review_641.md](review_641.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set641.py` 직접 수정 | 통과 8/8. wait 없는 오답이 파이프 때문에 통과하던 체크 수정 |
| 642 | 리눅스 운영 도구 손연습(좀비와 부모, renice, 서브쉘 ulimit, setgid·sticky, cron.d 줄, xargs -0, sed 구간, awk 합계) | [review_642.md](review_642.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set642.py` 직접 수정 | 통과 8/8. cron 줄 가로지르기 차단 |
| 643 | 리눅스 find·읽기·출력 서식 손연습(-newer·-empty·-prune, tail +N, truncate, dd·split, printf·seq·shuf) | [review_643.md](review_643.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set643.py` 직접 수정 | 통과 10/10 |
| 644 | 리눅스 서버에 처음 들어갔을 때(서버 정보·getent·dpkg·findmnt·.bashrc·PATH·ss) | [review_644.md](review_644.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set644.py` 직접 수정 | 통과 8/8. 확인 접속으로 nc 가 끝나도 정답이 실패하지 않게 |
| 645 | k8s 워크로드와 설정 손연습(podFailurePolicy, 이름 있는 포트, stringData, envFrom 우선순위, requests>limits 거부, DaemonSet 되돌리기, ConfigMap 반영) | [review_645.md](review_645.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set645.py` 직접 수정 | 통과 7/7(로컬 k3d). 첫 구성이 기존 실습과 겹쳐 대부분 교체 |
| 646 | k8s Pod 등급·볼륨 권한·훅·root 금지·NetworkPolicy(QoS 비교, ipBlock except, fsGroup, runAsNonRoot 시작 실패, 실패하는 postStart, egress+DNS, namespaceSelector AND podSelector) | [review_646.md](review_646.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set646.py` 직접 수정 | 통과 7/7(로컬 k3d). 중복 2문제 교체 |
| 647 | k8s Kustomize 응용(JSON 패치, secretGenerator, 해시와 롤링, diff -k, namespace·commonAnnotations, 깨진 파일 고치기, images 롤아웃) | [review_647.md](review_647.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set647.py` 직접 수정 | 통과 7/7(로컬 k3d). kustomize 없이 푸는 우회 차단 |
| 655 | Git 설정·패치·내부 구조 손연습 2(설정 값 하나만 지우기, .gitattributes 줄바꿈, apply --3way, blob 해시, update-index --cacheinfo, commit-msg 훅, gc, info/exclude) | [review_655.md](review_655.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set655.py` 직접 수정 | 통과 8/8. status 숨기기 우회 차단 |
| 656 | Git 첫 주 손연습(status -s 코드, 제목·본문 커밋, amend --no-edit, 지운 파일만 복구, git mv, show 로 옛 값, 태그에서 브랜치, ahead/behind) | [review_656.md](review_656.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set656.py` 직접 수정 | 통과 8/8 |
| 652 | 리눅스 운영 도구 손연습 2(자원 먹는 프로세스 찾기, /proc environ·cwd, vmstat 계산, 응답 시간 평균, sed 편집, setuid 점검, umask 스크립트, tee -a) | [review_652.md](review_652.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set652.py` 직접 수정 | 통과 8/8 |
| 648 | 리눅스 텍스트·파일 도구 손연습(comm, grep -P 룩비하인드·종료 코드, 증분 tar mtime/ctime, 번호 백업, mktemp+trap, 경로 쪼개기, pipefail) | [review_648.md](review_648.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set648.py` 직접 수정 | 통과 8/8 |
| 657 | DB SQL 조회 실습(NULL 함정, COALESCE, 안정적인 페이지 나누기, LIKE 이스케이프, 반열린 날짜 구간, 대소문자만 다른 철자 세기, COUNT 세 가지, NULL 정렬) | [review_657.md](review_657.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set657.py` 직접 수정 | 통과 8/8. 읽기 전용 계정으로 학습자 SQL 실행 |
| 650 | 리눅스 처음 맡은 서버 정리하기(확장자별 분류, 묶음에서 파일 하나 복구, 실행 안 되는 스크립트, 오래된 로그 묶기, current 링크 전환, 사람 계정 뽑기, 최근 바뀐 설정) | [review_650.md](review_650.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set650.py` 직접 수정 | 통과 7/7. 중복 4문제 교체·삭제 |
| 651 | 리눅스 로그 구간·curl·쉘 스크립트 손연습(두 시각 사이 로그, 리다이렉트 따라가기, JSON POST, 따옴표 버그, TERM trap 정리, ssh -G 설정 우선순위) | [review_651.md](review_651.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set651.py` 직접 수정 | 통과 6/6. 중복 실습 2개·퀴즈 2개 교체 |
| 649 | 리눅스 쉘 스크립트와 작업 제어 손연습(timeout 124·137, until 백오프, case 서비스 스크립트, set -x 디버깅, xargs -P, kill -0, CRLF 줄, base64 와 .env source) | [review_649.md](review_649.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set649.py` 직접 수정 | 통과 8/8. 낡은 PID 파일 체크 추가 |
| 654 | k8s 컨테이너 재시작 읽고 다루기(fieldRef 환경 변수, 재시작하는 컨테이너 찾기, 컨테이너만 재시작, emptyDir 로 남기기, FallbackToLogsOnError, 성급한 liveness 고치기, Available 조건) | [review_654.md](review_654.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set654.py` 직접 수정 | 통과 7/7(로컬 k3d). 프로브 꼼수 차단 |
| 653 | k8s kubectl 도구·Job·Service 손연습(요청량 합산, get --raw, StatefulSet Pod 하나만 고르는 Service, publishNotReadyAddresses, apply --prune, Job 표, 실행 중 Job parallelism) | [review_653.md](review_653.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set653.py` 직접 수정 | 통과 7/7(로컬 k3d). 한 네임스페이스 이어 풀기 확인 |
| 662 | 리눅스 로그 읽기·시각 변환·쉘 함정(오류 앞뒤 문맥, 시간대별 집계, 회전된 gz 로그 시간순, ex 로 vi 명령, epoch 와 서울 시각, 숨김 파일 glob, && || 함정) | [review_662.md](review_662.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set662.py` 직접 수정 | 통과 8/8. 샌드박스에 tzdata 없음을 설명에 명시 |
| 664 | Git 설정·패치·내부 구조 손연습 3(공용 훅 폴더로 main push 막기, bundle 전체·증분, notes, fsck 로 잃은 커밋 구조, 객체 종류 세기, packed-refs, apply --reject) | [review_664.md](review_664.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set664.py` 직접 수정 | 통과 8/8. 점검 PASS |
| 658 | 리눅스 find·읽기·출력 서식 함정(-size 올림, -mtime 경계, 쓰기 가능 파일 점검, -exec + 한 번 호출, 끝줄·끝바이트 떼기, 희소 파일 크기, 너비 맞춤, 재현되는 추첨) | [review_658.md](review_658.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set658.py` 직접 수정 | 통과 9/9 |
| 663 | Git 이력 다듬기 심화 손연습(range-diff, --autostash, rebase -x 서명, worktree 긴급 수정과 prune, 중첩 서브모듈, 태그 고정, 범위 cherry-pick -x) | [review_663.md](review_663.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set663.py` 직접 수정 | 통과 8/8. 점검 PASS 뒤 우회 2건 차단 |
| 659 | 리눅스 텍스트·파일 도구 심화 손연습 2(sort -V, 헤더 있는 다중 키 정렬, uniq -d/-u, 패치 오프셋 적용과 되돌리기, zip 제외, 깨진 gz 가리기, grep -Fwf, touch -r) | [review_659.md](review_659.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set659.py` 직접 수정 | 통과 8/8 |
| 661 | 리눅스 운영 첫 달 자주 하는 일(권한 문자열 읽기, 예외 둔 chown -R, 폴더·파일 권한 나눠 맞추기, 되살아나는 프로세스 끄기, curl 받고 sha256 검증, 두 목록 합치기, 이름 일괄 바꾸기) | [review_661.md](review_661.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set661.py` 직접 수정 | 통과 7/7. 중복 1문제 삭제 |
| 660 | 리눅스 쉘 스크립트 손연습 2(연관 배열 집계, mapfile, eval 없이 설정 읽기, wait -n 작업 제어, diff -r 과 cmp, fold·tr -s, 함수 라이브러리, local 버그) | [review_660.md](review_660.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set660.py` 직접 수정 | 통과 8/8. 동시 실행 여부를 실행 흔적과 시간으로 채점 |
| 667 | k8s Kustomize 겹치기(환경별 overlay, configMapGenerator merge, generatorOptions, replacements, components, target.labelSelector, env 목록 병합) | [review_667.md](review_667.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set667.py` 직접 수정 | 통과 7/7(로컬 k3d). 점검 PASS 뒤 우회 3건 차단 |
| 666 | k8s 워크로드와 설정 실전(Pod 빼내기, ReplicaSet 입양, Secret 타입 키, 리비전이 생기는 변경, 멈춘 Job 시작, apply 3-way 병합, ConfigMap 키 이름) | [review_666.md](review_666.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set666.py` 직접 수정 | 통과 7/7(로컬 k3d). 재시도 때 남은 RS 정리 |
| 665 | DB MariaDB 운영 실습(MAX_USER_CONNECTIONS, max_statement_time, 설정 영구화와 재시작, --where 부분 덤프, PK 없는 표 점검, AUTO_INCREMENT 확장, read_only 점검 창, KILL USER) | [review_665.md](review_665.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set665.py` 직접 수정 | 통과 8/8. 망가진 설정 파일이 다음 과제를 막지 않게 |
| 669 | 리눅스 찾기·읽기·서식 손연습 3(find -iregex, find -printf 보고서, 주인 없는 파일, -lname, -quit, wc -c 와 -m, numfmt, BOM·CRLF) | [review_669.md](review_669.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set669.py` 직접 수정 | 통과 8/8. 로케일을 명시하는 문제로 고침 |
| 673 | Git 기초 손연습 2(init -b, add -u, log --since/--until·--grep·--format, 파일 하나 diff 패치, stash push -m 나눠 치우기, remote rename) | [review_673.md](review_673.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set673.py` 직접 수정 | 통과 8/8. 점검 PASS, 초급자용 보강 |
| 674 | Git 이력 다듬기 심화 손연습 2(rebase edit 로 커밋 쪼개기, --rebase-merges, --fixup=reword, --skip, worktree lock, 서브모듈 주소 바꾸기, sparse-checkout, rebase -i --root) | [review_674.md](review_674.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set674.py` 직접 수정 | 통과 8/8 |
| 676 | 리눅스 파일 도구 손연습(tar --exclude-from·--transform, tar -tvf 읽기, --strip-components 일부 풀기, ln -r 상대 링크, paste -sd, cut -c, mv -n, 긴 옵션 직접 해석) | [review_676.md](review_676.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set676.py` 직접 수정 | 통과 8/8. 이전 채점 파일로 통과하던 체크 수정 |
| 675 | DB SQL 조회 실습 2(WHERE 와 HAVING 자리, 월별 피벗, 윈도 없이 그룹별 최신 한 건, 조합 DISTINCT, 이메일 도메인 집계, DATEDIFF 연체, FIELD 정렬, 동점 포함 상위 3) | [review_675.md](review_675.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set675.py` 직접 수정 | 통과 8/8. 셸 실행 명령으로 우회하는 구멍 차단(657 도) |
| 668 | 리눅스 운영 도구 손연습 3(awk 두 파일 합치기, awk -v 보고서, sed 블록 꺼내기·보류 공간 뒤집기·날짜 재배열, cron 다음 실행 시각, date 계산, nice 와 CPU 시간) | [review_668.md](review_668.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set668.py` 직접 수정 | 통과 8/8 |
| 677 | 리눅스 스크립트 손연습(번호 로그 회전, flock 중복 실행 막기, heredoc 설정 생성, printf %q 안전한 인용, 필수 인자와 전부 치환, PIPESTATUS, ERR trap 줄 번호, 프로세스 치환) | [review_677.md](review_677.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set677.py` 직접 수정 | 통과 8/8. 완료 조건 이름의 정답 노출 제거 |
| 672 | k8s 컨테이너·Deployment 읽고 다루기 2(ReplicaSet 만든 순서, exec 종료 코드 점검 스크립트, 재시작 순위, digest 고정, 네이티브 사이드카, selector 불일치 고치기, 바꿀 수 없는 selector 다시 만들기) | [review_672.md](review_672.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set672.py` 직접 수정 | 통과 7/7(로컬 k3d) |
| 670 | k8s Pod 수명주기·보안·네트워크 정책 손연습 2(필요한 capability 하나만, 비루트의 실제 권한, SIGTERM 못 받는 Pod, Running 과 Ready, 서비스에서만 빼기, egress 기본 거부와 허용, endPort 범위) | [review_670.md](review_670.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set670.py` 직접 수정 | 통과 7/7(로컬 k3d). 점검 PASS 뒤 채점 안정화 |
| 671 | k8s kubectl 도구 깊이 쓰기(explain --recursive 경로, 서버 dry-run 기본값, 서버만 거부하는 오류, 없어진 apiVersion, view-last-applied, backoffLimitPerIndex, auth can-i --list) | [review_671.md](review_671.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set671.py` 직접 수정 | 통과 7/7(로컬 k3d). 672 와 겹친 오류 교체 |
| 684 | Git 속성과 내부 구조 손연습(textconv diff 드라이버, merge 드라이버, export-ignore 배포본, config --type, pushInsteadOf, 저장된 파일 모드, update-index --chmod, replace --graft) | [review_684.md](review_684.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set684.py` 직접 수정 | 통과 8/8. 점검 PASS |
| 685 | Git 기록 파고들기 손연습(-G 와 -S, log -L 함수 이력, blame -w·-C, --first-parent, 지난 시점 git grep, --word-diff, 지워진 파일 되살리기) | [review_685.md](review_685.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set685.py` 직접 수정 | 통과 8/8 |
| 686 | Git 병합 손연습 2(merge --no-commit, merge-base 와 세 점 비교, 수정/삭제 충돌, octopus, squash 뒤 정리, 관계없는 이력 합치기, diff3 로 원래 값 읽기, 원격 브랜치 받기) | [review_686.md](review_686.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set686.py` 직접 수정 | 통과 8/8. 점검 PASS |
| 678 | 리눅스 한 줄씩 손연습 1(ls -l 칸 읽기, ps etime 으로 가장 오래 돈 프로세스, STOP/CONT 멈췄다 재개, pkill -u 사용자별 정리, stat -c 한 줄 보고) | [review_678.md](review_678.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set678.py` 직접 수정 | 통과 5/5. 중복 3문제 삭제 |
| 680 | 리눅스 운영 도구 손연습 4(/proc 표본으로 디스크·CPU 계산, 코어당 부하·MemAvailable 판정 스크립트, ulimit -S -t, nohup 출력 위치, sed -i.bak 되돌리기, awk 구분자 섞인 비율 보고) | [review_680.md](review_680.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set680.py` 직접 수정 | 통과 8/8. 학습자 셸이 / 에서 시작하는 점 반영 |
| 679 | 리눅스 한 줄씩 손연습 2(공개키 되살리고 등록 줄 찾기, 해시된 known_hosts, nc -z 포트 훑기, 가려진 hosts 항목, ip -o 파싱, case 확장자 분기, CSV 루프 stdin 함정, script 로 기록) | [review_679.md](review_679.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set679.py` 직접 수정 | 통과 8/8 |
| 681 | 리눅스 권한 거부·계정 정책·커널 값 진단(링크 너머 두 곳 막힘, limits.d, login.defs 와 chage, 커널 값 비교, capability 로 서비스 끄기, prlimit, pwck, sudoers.d 읽기) | [review_681.md](review_681.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set681.py` 직접 수정 | 통과 8/8. 517:4 와 겹친 문제를 새 각도로 |
| 687 | DB SQL 데이터 바꾸기 실습(UPDATE JOIN, 서브쿼리 DELETE, 최근 5건만 남기기, ORDER BY LIMIT 큐 집기, ODKU 누적, INSERT IGNORE 와 REPLACE, safe-updates, DELETE RETURNING) | [review_687.md](review_687.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set687.py` 직접 수정 | 통과 8/8. 학습자 SQL 은 DML 전용 계정으로 |
| 683 | k8s 롤아웃·Pod 스펙 2(퍼센트 롤링 업데이트 세어 보기, Recreate 와 틀린 이미지, hostname·subdomain DNS, DNS 직접 설정, 토큰 마운트, priorityClassName 거부) | [review_683.md](review_683.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set683.py` 직접 수정 | 통과 6/6(로컬 k3d). 중복 1문제 삭제 |
| 682 | k8s 워크로드와 설정 손연습(바꿀 수 없는 Secret 과 새 이름으로 교체, 멈춘 StatefulSet 풀기, 다시 만들어도 남는 볼륨, Pod 고정 DNS 이름, 폴더째 ConfigMap, CronJob Replace) | [review_682.md](review_682.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set682.py` 직접 수정 | 통과 7/7(로컬 k3d). 점검 PASS |
| 696 | Git 기초 손연습 3 (git rm -r, 새 파일 점검, main..feature, 병합 커밋 세기, 태그 시점, switch -, HEAD^2, --local) | [review_696.md](review_696.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set696.py` 직접 수정 | 실습 부족 점검 6회차, 단원 12 짝 실습 |
| 689 | 로그·쉘·텍스트 손연습 5 (파일 폭주 폴더, cd 실패, 숫자 비교 버그, 멱등 설정 줄, 대화형 설치 자동화, 큐 루프, "$@" 래퍼, 여러 줄 오류) | [review_689.md](review_689.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set689.py` 직접 수정 | 실습 부족 점검 6회차, 단원 52 짝 실습 |
| 690 | 운영 도구 손연습 5 (이웃 보호 설정, cron.daily 이름 규칙, sed 멱등 편집·줄 잇기, awk 백분위·문단 모드·칸 가리기·키별 파일 분리) | [review_690.md](review_690.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set690.py` 직접 수정 | 실습 부족 점검 6회차, 단원 53 짝 실습 |
| 693 | 찾기·읽기·서식 손연습 4 (find -L, 안 읽은 파일, csplit, 고정 길이 레코드, printf 시각 서식, du --exclude, -execdir, 로그 합계) | [review_693.md](review_693.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set693.py` 직접 수정 | 실습 부족 점검 6회차, 단원 56 짝 실습 |
| 697 | Git 설정·패치·내부 구조 손연습 5 (해시 재현, clean 필터, 저장소 밖 패치, ls-remote, 꼬리말, tag --contains, merge-file, dotfiles) | [review_697.md](review_697.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set697.py` 직접 수정 | 실습 부족 점검 6회차, 단원 50 짝 실습 |
| 688 | 한 줄씩 손연습 3 (권한만 바뀐 파일, 인자로 프로세스 고르기, 이름이 비슷한 프로세스, cp -r 중첩, chmod X, 메모리 합계, ps|grep 함정) | [review_688.md](review_688.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set688.py` 직접 수정 | 실습 부족 점검 6회차, 단원 51 짝 실습 |
| 692 | 쉘 스크립트 손연습 3 (파이프 뒤 변수, mkfifo, export -f 병렬, USR1 상태, sh 와 bash, 08 의 8진수, exec 로그) | [review_692.md](review_692.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set692.py` 직접 수정 | 실습 부족 점검 6회차, 단원 55 짝 실습 |
| 694 | 워크로드와 설정 실전 2 (키 이름 그대로의 환경 변수, 이진 ConfigMap, create|apply 갱신, patch 로 컨테이너 추가, replicas 빼기, set env -c·--keys) | [review_694.md](review_694.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set694.py` 직접 수정 | 실습 부족 점검 6회차, k8s 단원 7 짝 실습 |
| 695 | 컨테이너 실행·Deployment 읽기 3 (exec 따옴표, 종료 코드의 신호, 두 컨테이너 중 하나만, Pod 없는 Deployment, run --command, Job 으로 옮기기, attach -i) | [review_695.md](review_695.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set695.py` 직접 수정 | 실습 부족 점검 6회차, k8s 단원 64 짝 실습 |
| 691 | 텍스트·파일 도구 심화 손연습 3 (같은 체크섬의 tar.gz, 하드 링크 스냅샷, grep -L, join -v, 폴더 패치, set -e 함정, 링크로 불린 스크립트) | [review_691.md](review_691.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set691.py` 직접 수정 | 실습 부족 점검 6회차, 단원 54 짝 실습 |
| 705 | Git 병합 손연습 3 (시험 병합, merge --autostash, fetch . 로 main 당기기, 공백 충돌, 중간 커밋까지 병합, --ancestry-path, switch --orphan, 합쳐진 브랜치 정리) | [review_705.md](review_705.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set705.py` 직접 수정 | 실습 부족 점검 7회차, 단원 14 짝 실습 |
| 704 | Git 이력 다듬기 심화 손연습 3 (worktree repair, 서브모듈 push·set-branch·absorbgitdirs, filter-branch 파일·폴더, 깨진 중간 커밋, git cherry) | [review_704.md](review_704.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set704.py` 직접 수정 | 실습 부족 점검 7회차, 단원 49 짝 실습 |
| 706 | SQL 조회 실습 3 (조인 뒤 집계, 한 칸 목록, 중복 찾기, 비중, 첫 주문까지, 자연 정렬, 두 표 대조) | [review_706.md](review_706.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set706.py` 직접 수정 | 실습 부족 점검 7회차, 단원 30 짝 실습 |
| 699 | 텍스트·파일 도구 심화 손연습 4 (tar -h, --exclude-tag-all, diff -I, 경로 가두기, 머리글 split, iconv, zip 고쳐 만들기) | [review_699.md](review_699.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set699.py` 직접 수정 | 실습 부족 점검 7회차, 단원 54 짝 실습 |
| 698 | 로그·쉘·텍스트 손연습 6 (서버별 마지막 상태, getopts 요약 스크립트, 시작·종료 짝짓기, ssh 실패 IP, 파일 이름 파싱, local 이 가린 종료 코드, 탭 빈 칸) | [review_698.md](review_698.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set698.py` 직접 수정 | 실습 부족 점검 7회차, 단원 52 짝 실습 |
| 707 | MariaDB 운영 실습 2 (계정 이전, 구조만 덤프, 온전한 백업, 일반 로그, 이벤트, 변수 출처, sql_mode, 계정 잠금) | [review_707.md](review_707.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set707.py` 직접 수정 | 실습 부족 점검 7회차, 단원 20 짝 실습 |
| 700 | 찾기·읽기·서식 손연습 5 (파일마다 마지막 줄, 같은 파일의 모든 이름, 날짜 범위, 탭 들여쓰기, nl 서식, 달라진 바이트, 헤더 값 덮어쓰기, tail -F) | [review_700.md](review_700.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set700.py` 직접 수정 | 실습 부족 점검 7회차, 단원 56 짝 실습 |
| 702 | Job·kubectl 도구·Service 응용 (Indexed Job 이름 부르기, successPolicy, 점이 든 라벨, --local, apply -R, create 의 apply, 두 버전 Service) | [review_702.md](review_702.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set702.py` 직접 수정 | 실습 부족 점검 7회차, k8s 단원 62 짝 실습 |
| 701 | Pod 수명주기·보안·네트워크 정책 손연습 3 (보조 그룹, 거부된 sysctl, projected 토큰, Terminating 엔드포인트, 정책 걸림 읽기, 포트 이름, 끝나지 않는 Job) | [review_701.md](review_701.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set701.py` 직접 수정 | 실습 부족 점검 7회차, k8s 단원 61 짝 실습 |
| 703 | 롤아웃·Pod 스펙·Kustomize 응용 5 (kustomize labels, overlay 에서 빼기, 폴더 밖 파일, $(VAR) 순서, 필수 어피니티, undo 와 ConfigMap, 라벨로 재시작) | [review_703.md](review_703.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set703.py` 직접 수정 | 실습 부족 점검 7회차, k8s 단원 63 짝 실습 |
| 709 | 운영 도구 손연습 6 (PSI 판정, fd 새는 프로세스, 말일 판정, 빠진 실행, sed 첫 한 곳·설정 청소, awk 교차표·연속 실패) | [review_709.md](review_709.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set709.py` 직접 수정 | 실습 부족 점검 8회차, 단원 53 짝 실습 |
| 716 | Git 기초 손연습 4 (하위 폴더에서 전체 기록, 한글 이름, 고친 변경을 새 브랜치로, 과거 날짜, 버전 순서 태그, skip-worktree, 메시지 틀, 첫 커밋) | [review_716.md](review_716.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set716.py` 직접 수정 | 실습 부족 점검 8회차, 단원 12 짝 실습 |
| 715 | Git 설정·패치·내부 구조 손연습 6 (자격 증명 도우미, push 배포 훅, 가장 큰 객체, export-subst, fileMode, apply --directory, prepare-commit-msg, checkout -m) | [review_715.md](review_715.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set715.py` 직접 수정 | 실습 부족 점검 8회차, 단원 50 짝 실습 |
| 711 | 권한 거부·커널 값 진단 실전 (noexec 마운트, 묵은 그룹, sysctl.d 승자, 쓰기량·신원, 쓰기 감사, 파일 capability, 백로그) | [review_711.md](review_711.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set711.py` 직접 수정 | 실습 부족 점검 8회차, 단원 59 짝 실습 |
| 708 | 한 줄씩 손연습 4 (옮긴 로그 다시 열기, 같은 파일로 정렬, 폴더 뼈대 복제, 파이프 버퍼, 실행 중인 파일 교체, 같은 내용 사본, 반쯤 쓴 파일 막기) | [review_708.md](review_708.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set708.py` 직접 수정 | 실습 부족 점검 8회차, 단원 51 짝 실습 |
| 717 | SQL 데이터 바꾸기 실습 2 (표 사이 옮기기, LAST_INSERT_ID, 값 맞바꾸기, 순번 밀기, 최신값 업서트, 키 없는 표 멱등, UPDATE IGNORE, 재귀 CTE) | [review_717.md](review_717.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set717.py` 직접 수정 | 실습 부족 점검 8회차, 단원 45 짝 실습 |
| 710 | 쉘 스크립트 손연습 4 (source 뒷정리, 신호 전달 래퍼, 남의 PID 기다리기, echo 함정, 환경 변수 점검, 세션에서 떼어 내기, 정중한 중단, extglob) | [review_710.md](review_710.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set710.py` 직접 수정 | 실습 부족 점검 8회차, 단원 55 짝 실습 |
| 713 | 컨테이너 실행·Deployment 읽기 4 (기본 컨테이너, Pod 전부에서 값 모으기, 환경 변수 하나 지우기, Pod 이미지 제자리 교체, 로그 시각 간격, StartError·127, 파일이 기준인 배포) | [review_713.md](review_713.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set713.py` 직접 수정 | 실습 부족 점검 8회차, k8s 단원 64 짝 실습 |
| 712 | 설정 운영 손연습 (설정이 바뀔 때만 롤링, 큰 ConfigMap, Secret 전체 풀기, 쓰는 곳 찾기, 일괄 내렸다 올리기, Secret 끝 줄바꿈, diff 게이트) | [review_712.md](review_712.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set712.py` 직접 수정 | 실습 부족 점검 8회차, k8s 단원 7 짝 실습 |
| 714 | 클러스터 운영·보안 점검 (Service 개수 쿼터, 남은 저장 용량, 막힌 자원 읽기, PDB 와 eviction, 서버 쪽 apply 충돌, managedFields, 평문 비밀) | [review_714.md](review_714.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set714.py` 직접 수정 | 실습 부족 점검 8회차, k8s 단원 29 짝 실습 |
| 721 | Git 이력 다듬기 심화 손연습 4 (서브모듈 충돌·foreach·recurse, --submodule=log, fork-point rebase, -X theirs, --edit-todo, 태그 worktree) | [review_721.md](review_721.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set721.py` 직접 수정 | 실습 부족 점검 9회차, 단원 49 짝 실습 |
| 722 | SQL 조회 실습 4 (겹치는 예약, 빠진 번호, 둘 다 산 고객, 연속 접속, 조직도 재귀, 정규식, JSON, 소계) | [review_722.md](review_722.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set722.py` 직접 수정 | 실습 부족 점검 9회차, 단원 44 짝 실습(단원 30 에서 옮김) |
| 719 | 텍스트·파일 도구 심화 손연습 5 (sort -M·-s·-m, --ignore-missing, join -a -e, 한글 가리기, paste 레코드, --keep-newer-files, IP 순서) | [review_719.md](review_719.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set719.py` 직접 수정 | 실습 부족 점검 9회차, 단원 54 짝 실습 |
| 718 | 쉘이 먼저 펼치는 것과 끝내는 때 (따옴표 없는 find, -nt, break 2, 준비 문장 기다리기, 칸 순서 검사, pipefail 과 SIGPIPE, 두 줄 기록, sed 메타문자) | [review_718.md](review_718.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set718.py` 직접 수정 | 실습 부족 점검 9회차, 단원 52 짝 실습 |
| 720 | Pod 수명주기·보안·네트워크 정책 손연습 4 (읽기 전용 루트, 막히는 허용 정책, 같은 네임스페이스만, 쫓겨난 Pod, 기본 limit 충돌, 느린 점검, policyTypes 기본값) | [review_720.md](review_720.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set720.py` 직접 수정 | 실습 부족 점검 9회차, k8s 단원 61 짝 실습 |
| 726 | Git 병합 손연습 4 (단원 14) | [review_726.md](review_726.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set726.py` 직접 수정 | 10회차 실습 |
| 724 | 찾기·읽기·서식 손연습 6 (단원 56) | [review_724.md](review_724.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set724.py` 직접 수정 | 10회차 실습 |
| 723 | 쉘 스크립트 손연습 5 (단원 55) | [review_723.md](review_723.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set723.py` 직접 수정 | 10회차 실습 |
| 727 | MariaDB 운영 실습 3 (단원 20) | [review_727.md](review_727.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set727.py` 직접 수정 | 10회차 실습 |
| 725 | kubectl 도구·Job·자원·Service 손연습 4 (단원 62) | [review_725.md](review_725.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set725.py` 직접 수정 | 10회차 실습 |
| 731 | Git 설정·패치·내부 구조 손연습 7 (단원 50) | [review_731.md](review_731.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set731.py` 직접 수정 | 11회차 실습 |
| 732 | SQL 데이터 바꾸기 실습 3 (단원 45) | [review_732.md](review_732.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set732.py` 직접 수정 | 11회차 실습 |
| 729 | 권한·커널 진단 실습 3 (단원 59) | [review_729.md](review_729.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set729.py` 직접 수정 | 11회차 실습 |
| 728 | 운영 도구 손연습 7 (단원 53) | [review_728.md](review_728.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set728.py` 직접 수정 | 11회차 실습 |
| 730 | k8s 롤아웃·Pod 스펙·Kustomize·ConfigMap 응용 6 (단원 63) | [review_730.md](review_730.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set730.py` 직접 수정 | 11회차 실습 |
| 736 | Git 기초 손연습 5 (단원 12) | [review_736.md](review_736.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set736.py` 직접 수정 | 12회차 실습 |
| 734 | 텍스트·파일 도구 심화 손연습 8 (단원 54) | [review_734.md](review_734.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set734.py` 직접 수정 | 12회차 실습 |
| 737 | SQL 조회 실습 5 (단원 44) | [review_737.md](review_737.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set737.py` 직접 수정 | 12회차 실습 |
| 733 | 한 줄씩 손연습 5 (단원 51) | [review_733.md](review_733.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set733.py` 직접 수정 | 12회차 실습 |
| 735 | k8s 워크로드·설정 손연습 7 (단원 7) | [review_735.md](review_735.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set735.py` 직접 수정 | 12회차 실습 |
| 741 | Git 이력 다듬기 심화 손연습 5 (단원 49) | [review_741.md](review_741.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set741.py` 직접 수정 | 13회차 실습 |
| 739 | 쉘 스크립트 손연습 6 (단원 55) | [review_739.md](review_739.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set739.py` 직접 수정 | 13회차 실습 |
| 738 | 로그·쉘·텍스트 손연습 8 (단원 52) | [review_738.md](review_738.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set738.py` 직접 수정 | 13회차 실습 |
| 742 | MariaDB 백업·복구 실습 1 (단원 74) | [review_742.md](review_742.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set742.py` 직접 수정 | 13회차 실습, 재점검 1회 |
| 740 | Pod 수명주기·보안·네트워크 정책 손연습 5 (단원 61) | [review_740.md](review_740.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set740.py` 직접 수정 | 13회차 실습 |
| 746 | Git 기록 찾기 손연습 (단원 42) | [review_746.md](review_746.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set746.py` 직접 수정 | 14회차 실습 |
| 747 | MariaDB 표·인덱스 실습 1 (단원 46) | [review_747.md](review_747.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set747.py` 직접 수정 | 14회차 실습 |
| 744 | 이미지와 Dockerfile 실전 (단원 33) | [review_744.md](review_744.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set744.py` 직접 수정 | 14회차 실습 |
| 745 | Compose 운영 실습 (단원 35) | [review_745.md](review_745.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set745.py` 직접 수정 | 14회차 실습, 재점검 1회 |
| 743 | 도커 컨테이너 다루기 실전 (단원 32) | [review_743.md](review_743.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set743.py` 직접 수정 | 14회차 실습, 재점검 1회 |
| 751 | Git 되돌리기 손연습 2 (단원 17) | [review_751.md](review_751.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set751.py` 직접 수정 | 15회차 실습, 재점검 1회 |
| 748 | 도커 볼륨·네트워크 실전 (단원 34) | [review_748.md](review_748.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set748.py` 직접 수정 | 15회차 실습 |
| 752 | SQL 조회 실습 6 (단원 30) | [review_752.md](review_752.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set752.py` 직접 수정 | 15회차 실습, 재점검 1회 |
| 749 | 도커 기초 실전 (단원 5) | [review_749.md](review_749.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set749.py` 직접 수정 | 15회차 실습, 재점검 1회 |
| 757 | Git 병합 손연습 5 (단원 14) | [review_757.md](review_757.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set757.py` 직접 수정 | 16회차 실습 |
| 750 | 클러스터 운영·보안 손연습 (단원 29) | [review_750.md](review_750.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set750.py` 직접 수정 | 15회차 실습 |
| 753 | 찾기·읽기·서식 손연습 7 (단원 56) | [review_753.md](review_753.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set753.py` 직접 수정 | 16회차 실습 |
| 754 | 운영 도구 손연습 8 (단원 53) | [review_754.md](review_754.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set754.py` 직접 수정 | 16회차 실습 |
| 755 | Dockerfile·compose 읽기 실습 (단원 10) | [review_755.md](review_755.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set755.py` 직접 수정 | 16회차 실습 |
| 756 | 컨테이너 실행·Deployment 읽기 손연습 5 (단원 64) | [review_756.md](review_756.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set756.py` 직접 수정 | 16회차 실습 |
| 758 | 트랜잭션·동시성 실습 3 (단원 73) | [review_758.md](review_758.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set758.py` 직접 수정 | 16회차 실습 |
| 759 | ip·ss·tc 출력 읽기 실전 (단원 68) | [review_759.md](review_759.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set759.py` 직접 수정 | 네트워크 공개 전 보강 |
| 760 | 소켓·ARP·브리지·터널 실습 (단원 69) | [review_760.md](review_760.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set760.py` 직접 수정 | 네트워크 공개 전 보강 |
| 762 | 운영 현장 손연습 (단원 4) | [review_762.md](review_762.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set762.py` 직접 수정 | 17회차 실습 |
| 767 | Redis 운영 손연습 (단원 25) | [review_767.md](review_767.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set767.py` 직접 수정 | 17회차 실습 |
| 766 | Nginx 리버스 프록시 실습 (단원 13) | [review_766.md](review_766.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set766.py` 직접 수정 | 17회차 실습 |
| 761 | 계정 접근 막기 손연습 (단원 59) | [review_761.md](review_761.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set761.py` 직접 수정 | 17회차 실습 |
| 768 | MariaDB 운영 실습 4 (단원 20) | [review_768.md](review_768.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set768.py` 직접 수정 | 17회차 실습 |
| 763 | HPA 와 PDB 운영 손연습 (단원 9) | [review_763.md](review_763.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set763.py` 직접 수정 | 17회차 실습 |
| 764 | 인그레스 HTTPS·스토리지·서비스 연결 손연습 (단원 8) | [review_764.md](review_764.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set764.py` 직접 수정 | 17회차 실습 |
| 770 | 쉘 시작 방식에 따라 달라지는 환경 (단원 55) | [review_770.md](review_770.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set770.py` 직접 수정 | 18회차 실습 |
| 773 | 인덱스가 있는데 느린 이유 진단 (단원 46) | [review_773.md](review_773.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set773.py` 직접 수정 | 18회차 실습 |
| 769 | RPM 패키지 점검 상황집 (단원 58) | [review_769.md](review_769.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set769.py` 직접 수정 | 18회차 실습 |
| 774 | 시스템 설계 어림 계산 1 (단원 75) | [review_774.md](review_774.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set774.py` 직접 수정 | 시스템 설계 첫 세트 |
| 775 | 시스템 설계 어림 계산 2 (단원 75) | [review_775.md](review_775.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set775.py` 직접 수정 | 시스템 설계 첫 세트 |
| 772 | MariaDB 백업·복구 실습 2 (단원 74) | [review_772.md](review_772.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set772.py` 직접 수정 | 18회차 실습 |
| 779 | 시스템 설계 비동기와 큐 판단 1 (단원 77) | [review_779.md](review_779.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set779.py` 직접 수정 | 시스템 설계 |
| 780 | 시스템 설계 비동기와 큐 판단 2 (단원 77) | [review_780.md](review_780.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set780.py` 직접 수정 | 시스템 설계 |
| 776 | 시스템 설계 캐시 설계 판단 (단원 76) | [review_776.md](review_776.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set776.py` 직접 수정 | 시스템 설계 |
| 777 | 시스템 설계 캐시 장애 대응 판단 (단원 76) | [review_777.md](review_777.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set777.py` 직접 수정 | 시스템 설계 |
| 781 | 시스템 설계 결제 큐 실습 (단원 77) | [review_781.md](review_781.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set781.py` 직접 수정 | 시스템 설계 |
| 771 | kubectl 로 막힌 곳 들여다보기 (단원 62) | [review_771.md](review_771.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set771.py` 직접 수정 | 18회차 실습 |
| 778 | 시스템 설계 캐시 실습 (단원 76) | [review_778.md](review_778.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set778.py` 직접 수정 | 시스템 설계 |
| 785 | 시스템 설계 수평 확장과 상태 (단원 78) | [review_785.md](review_785.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set785.py` 직접 수정 | 시스템 설계 |
| 786 | 시스템 설계 데이터 확장과 일관성 (단원 79) | [review_786.md](review_786.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set786.py` 직접 수정 | 시스템 설계 |
| 782 | 디스크가 차는 다섯 가지 모습 (단원 4) | [review_782.md](review_782.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set782.py` 직접 수정 | 19회차 실습 |
| 789 | 시스템 설계 운영을 위한 설계 (단원 81) | [review_789.md](review_789.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set789.py` 직접 수정 | 시스템 설계 |
| 790 | 시스템 설계 작은 설계 종합 (단원 82) | [review_790.md](review_790.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set790.py` 직접 수정 | 시스템 설계 |
| 787 | 시스템 설계 장애 격리와 회복 판단 (단원 80) | [review_787.md](review_787.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set787.py` 직접 수정 | 시스템 설계 |
| 784 | 트랜잭션·동시성 실습 4 (단원 73) | [review_784.md](review_784.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set784.py` 직접 수정 | 19회차 실습 |
| 788 | 시스템 설계 장애 격리 실습 (단원 80) | [review_788.md](review_788.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set788.py` 직접 수정 | 시스템 설계 |
| 783 | 무중단 롤아웃과 정상 종료 (단원 61) | [review_783.md](review_783.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set783.py` 직접 수정 | 19회차 실습 |
| 793 | MariaDB 운영 실습 5 (단원 20) | [review_793.md](review_793.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set793.py` 직접 수정 | 20회차 실습, 리뷰 1회 |
| 795 | 장애 로그 읽고 결론 내기 (단원 52) | [review_795.md](review_795.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set795.py` 직접 수정 | 20회차 실습, 리뷰 1회 |
| 794 | Redis 운영 실습 (단원 31) | [review_794.md](review_794.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set794.py` 직접 수정 | 20회차 실습, 리뷰 1회 |
| 792 | 롤아웃 사고 풀이 (단원 63) | [review_792.md](review_792.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set792.py` 직접 수정 | 20회차 실습, 리뷰 1회 |
| 791 | 설정이 Pod 에 닿지 않을 때 (단원 7) | [review_791.md](review_791.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set791.py` 직접 수정 | 20회차 실습, 리뷰 1회 |
| 797 | 내보낸 파일 다루기 (단원 54) | [review_797.md](review_797.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set797.py` 직접 수정 | 21회차 실습, 리뷰 1회 |
| 796 | 서버가 왜 이렇게 행동하는지 읽기 (단원 51) | [review_796.md](review_796.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set796.py` 직접 수정 | 21회차 실습, 리뷰 1회 |
| 798 | k8s 첫 15분 (단원 6) | [review_798.md](review_798.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set798.py` 직접 수정 | 21회차 실습, 리뷰 1회 |
| 800 | MariaDB 백업·복구와 복제 실습 3 (단원 74) | [review_800.md](review_800.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set800.py` 직접 수정 | 21회차 실습, 리뷰 1회 |
| 804 | 연결이 이상할 때 (단원 4) | [review_804.md](review_804.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set804.py` 직접 수정 | 22회차 실습, 리뷰 1회 |
| 799 | Pod 수명주기·보안·네트워크 정책 손연습 6 (단원 61) | [review_799.md](review_799.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set799.py` 직접 수정 | 21회차 실습, 리뷰 1회 |
| 803 | 인증서·TLS 장애 대응 (단원 3) | [review_803.md](review_803.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set803.py` 직접 수정 | 22회차 실습, 리뷰 1회 |
| 802 | MariaDB 표·인덱스 실습 3 (단원 46) | [review_802.md](review_802.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set802.py` 직접 수정 | 22회차 실습, 리뷰 1회 |
| 805 | 권한 거부와 끝난 Pod 읽기 (단원 29) | [review_805.md](review_805.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set805.py` 직접 수정 | 22회차 실습, 리뷰 1회 |
| 801 | 트랜잭션·동시성 실습 5: DB 장애 상황집 2 (단원 73) | [review_801.md](review_801.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set801.py` 직접 수정 | 22회차 실습, 리뷰 1회 |
| 806 | 리눅스 실습: 성능·스케줄 진단 (cgroup cpu.stat·memory.stat·D 상태·cron 줄·겹치는 스케줄·pidstat·컨테이너 CPU 수) | [review_806.md](review_806.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set806.py` 직접 수정 | 단원 53 짝 실습 |
| 807 | 리눅스 실습: 셸 스크립트 운영 함정 (잠금 fd 상속·병렬 실행·wait -n·NUL 구분·죽은 PID 정리·재시도·stdin 소비·pipefail 정리) | [review_807.md](review_807.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set807.py` 직접 수정 | 단원 짝 실습 |
| 810 | DB 실습: GTID 복제 운영 (이을 위치·errant 거래·읽기 전용 replica·지연 측정·전환·slave_exec_mode) | [review_810.md](review_810.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set810.py` 직접 수정 | 단원 74 짝 실습, 800 다음 |
| 809 | k8s 실습: 스케줄링과 워크로드 (안 뜨는 사유 가르기·실사용량 맞춘 requests·DaemonSet affinity·Job 쿼터·StatefulSet 볼륨 템플릿·서버 dry-run 점검) | [review_809.md](review_809.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set809.py` 직접 수정 | 단원 65 짝 실습 |
| 808 | k8s 실습: 컨테이너가 뜨지 못하거나 계속 재시작할 때 (첫 줄 없는 스크립트·엔트리포인트와 args·나뉜 명령·느린 앱과 liveness·너무 이른 Ready·재시도 Job·프로브 포트 이름) | [review_808.md](review_808.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set808.py` 직접 수정 | 단원 64 짝 실습 |
| 811 | 리눅스 실습: 인증서·TLS 오류 가려 내기 (와일드카드 이름·시계 어긋남·만료 점검 스크립트·지문 대조·클라이언트 인증서·만료된 중간 인증서·.p12 묶기) | [review_811.md](review_811.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set811.py` 직접 수정 | 단원 3 짝 실습 |
| 812 | 리눅스 실습: 로그 읽고 결론 내기 2 (되풀이 폭주의 cron·버전별 에러 비율·사고 시각 접속자·자정 넘긴 로그·프록시 뒤 사용자 수·비정상 부팅·동시 처리 최대치) | [review_812.md](review_812.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set812.py` 직접 수정 | 단원 52 짝 실습 |
| 813 | k8s 실습: 메모리를 실제 값으로 읽고 고치기 (cgroup 사용량·free 가 속이는 한도·메모리 볼륨·exec 가 쓰는 몫·먼저 죽을 Pod·사본으로 환경 변수 시험) | [review_813.md](review_813.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set813.py` 직접 수정 | 단원 62 짝 실습 |
| 815 | DB 실습: 데이터가 쏠린 뒤 느려진 쿼리와 큰 표 바꾸기 (열 통계·optimizer_use_condition_selectivity·ANALYZE 오차 읽기·덮는 인덱스·VARCHAR INSTANT 경계·VIRTUAL 생성 열) | [review_815.md](review_815.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set815.py` 직접 수정 | 단원 46 짝 실습 |
| 814 | k8s 실습: 롤아웃·설정 장애 (옛 값을 쥔 프로세스·멈춘 StatefulSet·안티어피니티로 막힌 롤링·optional 로 조용한 기본값·merge patch 로 사라진 사이드카·해시 이름·immutable 설정) | [review_814.md](review_814.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set814.py` 직접 수정 | 단원 63 짝 실습 |
| 816 | 리눅스 실습: 찾기·읽기·서식 손연습 8 (-xdev 큰 파일·미래 시각 파일·한글 고정폭·하드링크 중복 정리·sticky·tar 제외·uid 재사용) | [review_816.md](review_816.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set816.py` 직접 수정 | 단원 56 짝 실습 |
| 817 | 리눅스 실습: 권한과 커널 설정 결론 내기 (겹치는 파일 한도·pam_access 순서·sysctl 최종 값·setpriv 로 권한 하나만·지울 수 있는 파일·임시 포트 겹침·계정별 프로세스 한도), 심화 | [review_817.md](review_817.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set817.py` 직접 수정 | 단원 59 짝 실습 |
| 820 | DB 실습: MariaDB 운영 6 (무시되는 설정 파일·앱 연결에만 안 남는 슬로우 로그·익명 계정·이름 조회 끈 뒤 거부·어긋난 소켓·소켓 인증 계정·표로 쌓이는 일반 로그·줄지 않는 binlog), 심화 | [review_820.md](review_820.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set820.py` 직접 수정 | 단원 20 짝 실습 |
| 818 | k8s 실습: 클러스터 운영·보안 (서비스 어카운트 토큰 경로·PodSecurity 에 막힌 Job·DNS egress 정책·정책과 targetPort·환경 변수의 비밀번호·프로세스 공유로 새는 키), 심화 | [review_818.md](review_818.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set818.py` 직접 수정 | 단원 29 짝 실습 |
| 819 | k8s 실습: 배치 작업과 가용성 (겹친 PDB·Job 과 비율 PDB·쌓인 CronJob 과 쿼터·Job 전체 마감·점검에 쫓겨난 Job·수동 실행 겹침), 심화 | [review_819.md](review_819.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set819.py` 직접 수정 | 단원 7 짝 실습 |
| 822 | 리눅스 실습: 도구 다루기 입문 (grep -L·uniq -d·wc -w·dirname·cut -c·find -iname), 쉬운 라운드 | [review_822.md](review_822.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set822.py` 직접 수정 | 단원 2 짝 실습 |
| 821 | 리눅스 실습: 첫날의 터미널 (cp -r·mv·cat 이어 붙이기·ls -R·ls -t·홈 폴더 메모), 쉬운 라운드 | [review_821.md](review_821.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set821.py` 직접 수정 | 단원 1 짝 실습 |
| 825 | 리눅스 실습: 네트워크 첫 실습 (ss -ltnp·curl -H·curl -O·ip addr·nc -z·getent hosts), 쉬운 라운드 | [review_825.md](review_825.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set825.py` 직접 수정 | 단원 3 짝 실습 |
| 823 | k8s 실습: kubectl 첫걸음 (Running 아닌 Pod·이미지 읽기·logs deploy·run·scale·Deployment 지우기), 쉬운 라운드 | [review_823.md](review_823.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set823.py` 직접 수정 | 단원 6 짝 실습 |
| 824 | k8s 실습: kubectl 손풀기 (ConfigMap 값 읽기·환경 변수 지우기·임시 Pod 로 접속·kubectl cp·롤아웃 기다리기·Service 주소), 쉬운 라운드 | [review_824.md](review_824.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set824.py` 직접 수정 | 단원 60 짝 실습 |
| 511 | k8s RBAC 읽고 판단하기(퀴즈로 대체) | 자체 점검(길이비 계산) | `new_sets/set511.py` | 샌드박스 권한 제약으로 손연습 대신 퀴즈 12문제(객관식 9·빈칸 2·순서 1)로 대체(사용자 결정 2026-11-20). 독립 점검은 받지 않음 |
| 1550~1553 | AI: LLM API 기초 1·2, 함수 호출 1·2 (linux-ai, 가짜 LLM 서버) | [review_1550-1553.md](review_1550-1553.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1550~1553.py`, 서버 `backend/docker/ai/fake_llm.py` | 통과 13/13 3회. 서버 차단 1(연결 재사용) 반영 뒤 PASS |
| 1554~1557 | AI: 임베딩·벡터 검색 1·2, RAG 1·2 (linux-ai, 임베딩 API·rag 규칙) | [review_1554-1557.md](review_1554-1557.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1554~1557.py`, 위키 `new_sets/ai_lab.py`, 서버 `backend/docker/ai/fake_llm.py` | 통과 11/11 3회. 차단 2(보기 길이, 임베딩 입력 오류) 반영 뒤 PASS |
| 1558~1559 | AI: 프롬프트와 구조화 출력 1·2 (JSON 모드, 라벨 목록, 검사·재요청, 프롬프트 주입) | [review_1558-1559.md](review_1558-1559.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1558~1559.py` | 통과 5/5 3회. PASS, 권고 3 반영 |
| 1560~1561 | AI: 에이전트 1·2 (관찰하고 다음 도구, 오류 돌려주기, 사람 확인, 실행 기록, 반복 멈춤) | [review_1560-1561.md](review_1560-1561.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1560~1561.py` | 통과 5/5 3회. PASS, 권고 4 반영 |
| 1562~1563 | AI: MCP 와 도구 권한 (JSON-RPC 직접 보내기, MCP 도구를 LLM 에 잇기, 허용 목록, 경로 검사, 도구 정의 고정) | [review_1562-1563.md](review_1562-1563.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1562~1563.py` | 통과 5/5 3회. PASS, 권고 1 반영 |
| 1564~1565 | AI: 지식 그래프 만들기 (트리플, 의존 따라가기, LLM 추출 정리, 영향 분석, 최단 경로, 스키마 검사) | [review_1564-1565.md](review_1564-1565.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1564~1565.py` | 통과 5/5 3회. PASS |
| 1566~1567 | AI: GraphRAG (local search, 경로 문장, 벡터 진입+그래프 확장, 최신 사실만, 팀 요약 global search) | [review_1566-1567.md](review_1566-1567.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1566~1567.py` | 통과 5/5 3회. PASS |
| 1568~1569 | AI: 성능 테스트와 평가 (TTFT, p95·p99, 골든 셋 회귀, 동시 요청 처리량, recall@3·MRR) | [review_1568-1569.md](review_1568-1569.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1568~1569.py` | 통과 5/5 3회. PASS, 권고 1 반영 |
| 1570~1589 | AI: 단원마다 세 번째·네 번째 세트 (단원 160~169, 퀴즈 50·실습 60) | [review_1570-1589.md](review_1570-1589.md) (끝에 `## 반영 결과`) | 세트 원본 `new_sets/set1570~1589.py` 직접 수정 | 통과 60/60 (3회 연속) |

- 지적은 **차단 / 권고 / 참고** 로 나뉘며, 차단·권고는 모두 반영했다. 참고는 조치하지 않았다.
- 점검은 **문제 텍스트·정답·checks 의 정적 점검**이고, 실제 실행은 `verify:quests` 가 맡는다 (정답 통과 + 무행동 실패).
- 반영 방식: `scripts/content-gen/new_sets/review_fixes.py` 의 `F`·`F2` (키 `(세트, 번호)`)에 수정 필드를 적고 `emit_new_sets.py --rewrite` 로 03 SQL·verify·마이그레이션·로컬 DB 를 다시 만든다. 502~504 는 생성기 본문에서 직접 고쳤다.

## 단원 안 순서 (재배치, 2026-11-19)

새 세트(502~541)는 처음에 단원 맨 끝(display_order 723~762)에 붙었고, 화면 확인에서 개념 세트가 손연습보다 뒤에 놓이는 문제가 드러나 `scripts/content-gen/reorder_gap_sets.py` 로 재배치했다.

- 단원 안 순서는 스크립트의 `UNIT_ORDER`(옛 세트의 상대 순서는 그대로, 새 세트만 선행 관계에 맞게 끼움)가 정한다. 예: SQL 2 = 141 → 331 → **510 → 522** → 372 → **523** → 374, SQL 4 = … 371 → **525 → 526** → 369 …, MariaDB 운영 = 158 → 332 → **502 → 503 → 507 → 524** → 402 …
- 선행 개념이 다른 단원에 있던 상황집 4개는 단원을 옮겼다(`UNIT_MOVE`): 515·516·518 → 단원 58(systemd·df/du·패키지 세트 뒤), 517 → 단원 59(sudo·ACL·방화벽 뒤).
- 분야(category)별 `display_order` 를 단원 순서 → 단원 안 순서대로 다시 매겼다(분야의 최솟값은 그대로라 분야 순서는 불변). 세트 id 는 그대로라 완료 기록에는 영향이 없다.
- 반영: 마이그레이션 `2026-11-19_zz_gap_reorder.sql`(이름이 가장 뒤라 `unit_set_order` 뒤에 실행됨), 시드 `05_display_order.sql`·`06_units.sql`, 로컬 DB. 새 세트를 더 만들면 `UNIT_ORDER` 에 추가해 스크립트를 다시 실행하면 된다(같은 결과가 나온다).

## 점검 기준 (매번 이것부터)

1. **정답 정확성**: 사실(버전별 동작 포함)이 맞는가. MariaDB 10.6, Ubuntu 22.04(apt 2.4), Rocky 9(systemd 252), Docker 최신.
2. **복수 정답 없음**: 객관식·빈칸에서 정답이 정확히 하나인가.
3. **순서 문제**: 정답 순서가 하나로 고정되는가(설명으로 고정), 보기 순서가 정답과 다른가.
4. **무행동 실패**: 실습은 아무것도 하지 않으면 반드시 실패하는가.
5. **힌트 누설 금지**: 힌트는 방향만. 정답 값·명령·순서 전체를 말하지 않는다. 순서 문제 힌트는 순서를 나열하지 않는다.
6. **문맥 밖 지식 (앞에서 안 배운 것을 시키지 않는다)**: 앞 문제·선행 세트에서 가르치지 않은 개념을 전제하지 않는다. 실습 풀이에 쓰는 명령·옵션은 같은 분야 앞 세트(단원 순서 → 세트 순서)에서 나왔거나, 그 문제의 설명·힌트에서 한 줄로 소개해야 한다(무엇을 하는지 + 짧은 예). 해설에서만 소개하면 늦다. 사용자 방향(2026-11-28): "앞에서 안 배운 내용으로 갑자기 뭘 하라고 그러면 당황스럽지".
7. **설명(description)**: DB 이름·경로·두 번째 세션 명령이 명시돼 있고, 손으로 칠 때 시간 안에 끝낼 수 있는가(SLEEP 길이).
8. **현장 정보 금지**: IP·도메인·센터·내부 이름 없음 (`example.com`, `192.0.2.x`, 일반 이름만).
9. **완료 조건 이름에 답을 넣지 않는다**: 실습 체크 이름(label)은 채점 전부터 화면의 "완료 조건" 상자에 보인다(`spec_grade_checks.md`). 찾아서 저장하는 문제의 값·찾아야 할 명령 이름을 넣지 말고 "저장한 값이 맞다", "목록이 맞다"처럼 쓴다. 과제가 요구하는 값을 그대로 확인하는 조건(예: "bind 가 127.0.0.1 이다" 를 설정하라는 문제)은 괜찮다. `python3 scripts/content-gen/check_check_labels.py` 로 점검한다.
10. **한 줄 명령 문제는 줄을 가로질러 통과하지 않는다**: 옵션마다 파일 전체를 따로 grep 하면 쪼갠 답·주석 답이 통과한다. "주석이 아닌 명령이 한 줄이다" 체크를 함께 두고, 줄 끝 역슬래시로 이어 쓴 답은 받도록 체크 목록을 `joined(파일, [...])` 로 감싸고 `python3 scripts/content-gen/check_one_line_answers.py` 로 점검한다(컨테이너 필요).

## 반복해서 나온 지적 유형 (생성 때 미리 피할 것)

- 힌트가 정답 값·순서를 그대로 알려 줌 (가장 많음). 힌트에는 "찾는 방법"만 적는다.
- 순서 문제에 같은 결과를 내는 다른 순서가 있음 → description 으로 순서를 하나로 고정.
- 이전에 가르치지 않은 명령·변수가 정답 보기로 등장.
- 두 번째 세션을 `SLEEP` 으로 겹치게 하는 문제에서 시간이 짧아 손으로 따라 칠 수 없음.
- k8s 학습자는 `edit`(자기 네임스페이스) 권한뿐이라 PV·RBAC 객체·`--as` 는 실습 불가 → 퀴즈·PVC 상태 실습으로 대체.
- Docker 세트는 Hub 429 로 검증이 가짜로 실패할 수 있음 → 아래 로컬 미러 사용.

## 알려진 한계·남은 사항

- 채점 한계(참고로만 기록): 502:3~5 는 SAVEPOINT 없이 같은 최종 값을 만들어도 통과, 503:5 는 한도를 올리는 해결도 통과.
- 515:8 check 강화, 520:7 check 는 선택 사항(미결).
- 512 는 학습자가 PV 를 만들 수 없어 reclaimPolicy 실습이 없다 (k8s-isolated 샌드박스 지원 필요).
- 511(RBAC)은 k8s 샌드박스 권한 제약으로 손연습을 퀴즈로 대체했다(2026-11-20 결정).
- 리눅스 스토리지·방화벽·SELinux 세트(534~541)는 비특권 샌드박스 한계로 `mount`·LVM·`firewalld`·SELinux 를 실제로 실행하지 못하고, 샘플 출력 파일을 읽는 실습과 읽기형 문제로 대체했다. 특권 샌드박스(또는 별도 환경)가 생기면 실제 실행 실습으로 교체할 후보다.
- 542(sudo)는 `Dockerfile.linux` 에 sudo 를 넣어 해결(이미지 재빌드·배포 필요, setup 의 apt 설치는 있으면 건너뜀). 546(logrotate·rsyslog)은 Rocky 이미지가 공식 이미지 그대로라 setup 이 dnf 로 설치하며 외부 접속이 없으면 실패한다(미결: 별도 Rocky 이미지 필요).
- 545·548·550 은 nmcli·iostat/sar·modprobe 가 샌드박스에 없어 샘플 출력 읽기 위주다. 544:11 의 추가 검사는 03 SQL 에만 있고 verify JSON 은 정답만 담는다.
- 새 세트는 화면(UI)에서 확인하지 않았다. 단원 안 순서는 끝에 붙였으므로 커리큘럼 재배치 때 조정이 필요할 수 있다.

## 다시 검증하려면

```bash
cd backend
npm run verify:quests -- --set 502,503,504,505,506,507,508,509,510,512,513,514,515,516,517,518
# 도커 세트는 Hub 한도(429)를 피하려고 로컬 미러를 쓴다
DOCKER_REGISTRY_MIRROR=http://host.docker.internal:5055 npm run verify:quests -- --set 519,520,521
bash ../scripts/check-content.sh
# 앞에서 안 배운 명령을 소개 없이 쓰는지 (점검 기준 6, docs/specs/spec_first_seen_terms.md)
npx tsx src/verify/untaught.ts --set 822
```

로컬 미러(`etude-mirror-local`, 포트 5055)가 없으면 `registry:2` 를 풀스루 모드로 띄운 뒤
`MIRROR_ADDR=127.0.0.1:5055 bash scripts/mirror-warm.sh` 로 이미지를 미리 받는다 (설계: `docs/specs/spec_registry_mirror.md`).

## 관련 파일

- 작성 지침(에이전트용): [brief_new_set_authoring.md](brief_new_set_authoring.md)
- 생성기·반영 스크립트: `scripts/content-gen/gen_pilot_sets.py`, `emit_new_sets.py`, `new_sets/review_fixes.py`
- 명세: `docs/specs/spec_pilot_gap_sets.md`, `spec_gap_set505~521.md`
