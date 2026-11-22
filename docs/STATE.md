# 현재 상태 (세션 인계용)

> 새 세션은 이 문서와 `docs/research/content_gap_2026-11-19/lessons.md` 를 먼저 읽는다. 작업 묶음이 끝날 때마다 이 문서를 갱신한다. 마지막 갱신: 2026-11-20.

## 지금 하는 일

빈틈 보강: 빈틈 보고서(`docs/research/content_gap_2026-11-19/gap_*.md`)의 항목을 세트로 만들고, 독립 점검(읽기 전용)을 받아 지적을 반영하고, `verify:quests` 로 재검증한다. 방식과 기준은 `reviews/README.md`, 결정과 시행착오는 `lessons.md`.

## 진행 현황

| 구간 | 내용 | 상태 |
|---|---|---|
| 502~556 | 빈틈 세트와 점검 | 커밋됨 (`1f0f1fa`) |
| 557~564 | DB(격리·락·복제·Redis) | 점검·재검증 완료, 미커밋 |
| 565~576 | 네트워크 | 점검·재검증 완료, 미커밋 |
| 577~582 | 스토리지 | 점검·재검증 완료, 미커밋 |
| 583~586 | 가상화·OpenStack 상황집 | 점검·재검증 완료, 미커밋 |
| 587~591 | 네트워크 권장(N14~N19) | 점검 반영·재검증 완료, 미커밋 |
| 592~598 | 스토리지(파일시스템·매체 개념, Ceph·iSCSI·NFS 읽기, Ceph 구조, SMART, LVM·RAID 장애 상황집) | 점검 반영·재검증 완료, 미커밋 |
| 599~602 | 가상화(원리, KVM 호스트 확인, 도메인 XML, 오버커밋 계산) | 점검 반영·재검증 완료, 커밋·푸시·배포됨 |
| 621~623 | 스토리지(LUKS, ACL·쿼터, 복제 vs 이레이저 코딩) | 커밋·배포 완료(2026-11-22) |
| 618~620 | OpenStack(Ceph 연계, Swift ACL·tempurl, Octavia·QoS·라우터 HA) | 커밋·배포 완료(2026-11-22) |
| 615~617 | 네트워크(iperf3, VXLAN·WireGuard, 연결 장애 상황집) | 점검 반영·재검증 완료, 미커밋·미배포 |
| 609~614 | 가상화(스토리지 풀, 느린 VM, OVS, 가상 NIC 성능, SR-IOV, libvirt 보안) | 점검 반영·재검증 완료, 미커밋·미배포 |
| 603~608 | 가상화(virt-install·cloud-init, 스냅샷, 브리지, 개념) + OpenStack(CLI·API, 이미지·서버 이동) | 커밋·푸시·배포 완료(2026-11-20) |
| 511 | k8s RBAC | 퀴즈로 대체 완료, 독립 점검 없음, 미커밋 |

## 결정 대기·미해결

- 배포(2026-11-20): `command_timeout: 15m` 반영 후 재실행(run 44706903948) 성공(7분, 미러 준비 성공 18·실패 0). 사이트 화면 확인은 모바일 앱이라 내장 브라우저를 볼 수 없어 보류. 609~617 은 커밋·푸시·배포 완료(2026-11-20, run 44750535752), 618~623 도 커밋·푸시·배포 완료(2026-11-22, 7c5d5d6, run 44991103065, 5분).

- 커밋은 사용자가 요청하면 규칙 문서(`CLAUDE.md`, `docs/STATE.md`), 콘텐츠 세트, 점검 기록 순으로 나눠 제안한다.
- 인프라 변경(`deploy.yml`, `Dockerfile.linux-systemd`, `01_sandbox.sql`+마이그레이션, `guide_*.md`, 546)은 독립 점검(읽기 전용) 결과 전부 PASS, 차단 없음(2026-11-20). 선택 권고: 베이스 이미지 `--pull`·다이제스트 고정, 이미지 크기 실측(가이드의 "약 +20MB"는 미검증), `infra/scripts/setup.sh` 의 사전 pull 목록과 가이드 대조(setup.sh 에 `ubi-init` pull·systemd 빌드 없음), `systemctl is-system-running` 을 채점에 쓰는 세트 유무. 546 생성물은 최신임을 확인.
- 배포 전 확인: Cinder 볼륨 상태값·`quota delete`(샘플 형식), 배포 호스트의 IPv6 루프백(590), ssh 클라이언트 설치 의존(589).
- 502~556 의 명세 파일은 문제 표가 남아 있다(이번에 만든 것만 표를 뺐다). 정리 여부 미결.

- 완료 조건 이름 정리(2026-11-22, 미커밋·미배포): 체크 이름이 정답을 드러내던 92개 세트를 고쳤다. 서버 반영은 동기화 마이그레이션 `2026-11-22_sync_gap_quests.sql`(568·582 의 빈 파일 체크 수정도 포함)로 한다. 첫 배포 뒤의 재배치(603~623, 단원 21·70)도 서버에 없어서 `2026-11-22_order_sync.sql`(모든 세트의 단원·순서 절댓값)을 함께 보낸다. 생성기에 `--sync` 옵션, 점검 스크립트 `check_check_labels.py` 추가.

- 신규 설치 시드 어긋남(확인 필요, 2026-11-22): `05_display_order.sql` 의 82줄이 실제 순서(`2026-11-22_order_sync.sql`)와 다르다. 새 DB 는 `--baseline` 으로 마이그레이션을 실행하지 않으므로 새로 설치하면 세트 순서가 운영과 다를 수 있다. 원인 미확인.

- 한 줄 명령 체크 보강(2026-11-22, 미커밋·미배포): 쪼갠 답·주석 답이 통과하던 29개 문제(18개 세트)에 한 줄 확인 체크를 더하고, 줄 끝 역슬래시로 이어 쓴 정답은 받도록 한 줄 명령 문제 46개(29개 세트)의 체크를 `joined()` 로 감쌌다. 서버 반영은 `2026-11-22_sync_one_line_checks.sql`(29개 세트).

## 다음 후보 작업

1. 가상화 남은 세트(`gap_virt.md`): 22·23 복습(보류), 선택 22 nwfilter, 23 증분 백업, 24 Windows·UEFI(필요도 낮음). 가상화 핵심은 사실상 완료.
2. OpenStack 남은 세트(`gap_openstack.md`): F3 CLI 기초, F15 REST API·토큰, F13 이미지 만들기·변환, F14 서버 이동 절차, F16 Ceph 연계 등.
3. 스토리지: 큰 항목과 P3(621~623)까지 완료, 단원 21·70 순서 등록도 완료(2026-11-21). 남은 것은 P1-7 일부, P2-3·P2-4 등 선택.
4. 네트워크 선택 항목은 N20~N22 까지 모두 완료(615~617). OpenStack 은 F19(업그레이드·DB)·F20(Horizon)만 후순위로 남았다.
5. 새 세트의 화면 확인(단원 순서, 모바일 폭). 단원 안 순서는 `reorder_gap_sets.py` 의 `UNIT_ORDER` 로 조정한다.

## 알아 둘 것

- 검증: `cd backend && DOCKER_HOST=unix:///Users/jihochoi/.colima/default/docker.sock npm run verify:quests -- --set N,...`, 콘텐츠 점검: `bash scripts/check-content.sh`.
- 세트 재생성: `python3 scripts/content-gen/emit_new_sets.py --rewrite N...`, 순서 반영: `python3 scripts/content-gen/reorder_gap_sets.py`.
- 비특권 샌드박스에서 못 하는 영역은 샘플 출력 읽기로 만든다(`lessons.md` 1장).
- 민감 파일(`.env*`, `backend/db/04_users.sql`, `backend/db/users/users.txt`, Terraform tfvars·state)은 출력·커밋하지 않는다.
