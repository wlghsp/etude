# 현재 상태 (세션 인계용)

> 새 세션은 이 문서와 `docs/research/content_gap_2026-11-19/lessons.md` 를 먼저 읽는다. 작업 묶음이 끝날 때마다 이 문서를 갱신한다. 마지막 갱신: 2026-11-23.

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

## 공개 준비 (2026-11-22 점검, 공개 예정 2026-11-23)

- 배포 서버: 공개 분야는 리눅스(135세트)·k8s(115세트)뿐, 나머지 8개 분야 비공개. member 계정 24개. `검증됨`(관리자 API).
- 배포 서버 실습 스모크(관리자 계정): 리눅스 세트 85 의 10번, k8s 기초 1번 모두 터미널 연결 약 10초 안, 채점 통과. `검증됨`.
- 동시 접속: 예상 최대 10명. 서버 4 vCPU/24GB, 실습 상한(리눅스 512MB, k8s 1GB)으로 메모리는 충분하다고 계산. k8s 실습을 같은 순간 5명 이상 시작하면 vcluster 풀(운영 기본 4)이 비어 60초 넘게 기다릴 수 있다. `미검증·추정`. 몰릴 것 같으면 `deploy/.env` 의 `VCLUSTER_POOL_SIZE=6`.
- 남은 확인: member 로그인 화면에서 공개 범위·닫힌 분야 차단(사용자가 직접 확인 예정).
- 이용 통계 1단계(로그인 기록): `docs/specs/spec_login_record.md`. `login_event` 이력 테이블 + `user.password_changed_at`(본인 변경 시각, 관리자 초기화 시 NULL). 독립 리뷰 PASS(Sonnet, Codex CLI 미설치로 대체). 안내 메일 전 배포 필요. 2단계(관리자 통계): `docs/specs/spec_admin_stats.md`, `GET /admin/stats` + 관리자 화면 "이용 통계" 탭, 커밋·배포 완료(956cb2b, 2026-11-23). member 만, 최근 7일은 NOW() 기준(시간대 영향 없음). Codex 리뷰 2회 반영. SQL 점검은 `scripts/check-admin-stats-sql.sh`. 값이 있는 화면은 운영에서 미확인.
- 세트 512(k8s PV·StorageClass) 로컬 검증 통과 9/9 (2026-11-23). 지난 실패는 로컬 환경(Docker·k3d 미기동, `DOCKER_HOST` 누락) 문제였다.
- 공개 분야 전체 로컬 검증(2026-11-23) `검증됨`: 리눅스 실습 63세트 515/515, k8s 실습 40세트 361/361, 퀴즈 증명 67/67. 세트 9의 2번(Vim 저장 없이 종료)은 무행동 통과 예외였으나 2026-11-23 `~/.viminfo` 에 연 기록 확인을 더해 해소(`2026-11-23_set09_vim_quit_check.sql`, 무행동·`:wq` 실패 `검증됨`). 공개 분야의 알려진 예외는 이제 없다.
  - 세트 30·31·32 는 전부 객관식이라 `verify:quests` 대상이 아니다. 목록에 넣으면 fixture 가 없어 실행 전체가 멈춘다(검증기 한계, 콘텐츠 문제 아님).
  - Colima VM 의 `fs.inotify.max_user_instances=128` 이 k3d·다른 kind 클러스터와 겹치면 모자라 systemd 실습 컨테이너가 "Too many open files" 로 바로 죽는다. 로컬에서 `colima ssh -- sudo sysctl -w fs.inotify.max_user_instances=512` 로 올려 해결(재시작하면 원래대로). 운영 서버의 값은 미확인.
- 새 설치 시드 교체(2026-11-23, 미커밋): 옛 시드가 마이그레이션과 크게 어긋나 있었다(새 설치가 단원 외래키 오류로 멈춤, 세트 55개 행 누락, 문제 271개 내용 차이). `docs/specs/spec_seed_snapshot.md` 대로 시드를 운영 콘텐츠 덤프 `backend/db/02_content_snapshot.sql`(마이그레이션 기록 포함) 하나로 바꾸고 옛 시드 541개를 지웠다. 생성기는 시드를 쓰지 않는다. 수용 조건 1·2·4·5·6 `검증됨`(운영 사본과 5개 표 같음, 새 DB 에서 migrate 0개→추가분만 적용, 새 DB 에서 세트 1·10·6·512 통과 48/48). Codex 리뷰(high) 1회 + 재검토 3회(상한) 반영. 마지막 차단 중 "시드 점검이 모든 .sql 을 실행"은 실제 초기화와 같게 하려는 의도라 반박, "--rewrite·기본 생성이 기존 마이그레이션 파일을 덮어씀"은 원래 있던 동작이라 별도 작업으로 남김(사용자 승인).
- 운영 inotify(2026-11-23): `fs.inotify.max_user_instances` 가 128 이고 root 가 이미 128 을 쓰고 있었다. 1024(감시 수 524288)로 올리고 `/etc/sysctl.d/99-etude-inotify.conf` 에 남겼다. systemd 실습 컨테이너가 2초에 running 이 됨을 확인. `검증됨`.
- 생성기 모드 분리(2026-11-23): `emit_new_sets.py` 기본 = 새 세트(같은 이름이 있으면 쓰기 전에 거부), `--rewrite` = 푸시 전 세트만(`git fetch` 후 origin/master 확인), `--sync=이름` = fixture 와 새 동기화 마이그레이션만. Codex medium 리뷰 + 재검토 2회(상한), 마지막 지적 2건(=없는 --sync, 파일럿 안내)은 반영 후 직접 실행으로 확인. `setup.sh` 에 inotify 설정 추가(리뷰 PASS).
- 로컬 DB 재구성(2026-11-23): 적용 기록 518개(저장소 590개)에 문제 id 도 운영과 9천여 건 어긋나 있어, 덤프를 스크래치에 백업한 뒤 새 설치 순서(00_schema → 02_content_snapshot → 04_users → migrate 0개)로 다시 만들었다. 학습 기록 등 로컬 테스트 데이터는 지워짐. 시드 점검 통과(로컬 = 스냅샷), 세트 1 채점 13/13. `검증됨`.
- 운영 DB 와 `00_schema.sql` 차이: 운영에는 `quest_set.unit_id` 외래키가 없다(열 순서 외 유일한 차이). 기록만 함.

## 결정 대기·미해결

- 배포(2026-11-20): `command_timeout: 15m` 반영 후 재실행(run 44706903948) 성공(7분, 미러 준비 성공 18·실패 0). 사이트 화면 확인은 모바일 앱이라 내장 브라우저를 볼 수 없어 보류. 609~617 은 커밋·푸시·배포 완료(2026-11-20, run 44750535752), 618~623 도 커밋·푸시·배포 완료(2026-11-22, 7c5d5d6, run 44991103065, 5분).

- 커밋은 사용자가 요청하면 규칙 문서(`CLAUDE.md`, `docs/STATE.md`), 콘텐츠 세트, 점검 기록 순으로 나눠 제안한다.
- 인프라 변경(`deploy.yml`, `Dockerfile.linux-systemd`, `01_sandbox.sql`+마이그레이션, `guide_*.md`, 546)은 독립 점검(읽기 전용) 결과 전부 PASS, 차단 없음(2026-11-20). 선택 권고: 베이스 이미지 `--pull`·다이제스트 고정, 이미지 크기 실측(가이드의 "약 +20MB"는 미검증), `infra/scripts/setup.sh` 의 사전 pull 목록과 가이드 대조(setup.sh 에 `ubi-init` pull·systemd 빌드 없음), `systemctl is-system-running` 을 채점에 쓰는 세트 유무. 546 생성물은 최신임을 확인.
- 배포 전 확인: Cinder 볼륨 상태값·`quota delete`(샘플 형식), 배포 호스트의 IPv6 루프백(590), ssh 클라이언트 설치 의존(589).
- 502~556 의 명세 파일은 문제 표가 남아 있다(이번에 만든 것만 표를 뺐다). 정리 여부 미결.

- 완료 조건 이름 정리(2026-11-22, 커밋·배포 완료 4136c52): 체크 이름이 정답을 드러내던 92개 세트를 고쳤다. 서버 반영은 동기화 마이그레이션 `2026-11-22_sync_gap_quests.sql`(568·582 의 빈 파일 체크 수정도 포함)로 한다. 첫 배포 뒤의 재배치(603~623, 단원 21·70)도 서버에 없어서 `2026-11-22_order_sync.sql`(모든 세트의 단원·순서 절댓값)을 함께 보낸다. 생성기에 `--sync` 옵션, 점검 스크립트 `check_check_labels.py` 추가.

- 신규 설치 시드 어긋남: 2026-11-23 스냅샷 시드로 교체해 해결(위 "공개 준비" 참고).

- 한 줄 명령 체크 보강(2026-11-22, 커밋·배포 완료 0f8d503·017c18d): 쪼갠 답·주석 답이 통과하던 29개 문제(18개 세트)에 한 줄 확인 체크를 더하고, 줄 끝 역슬래시로 이어 쓴 정답은 받도록 한 줄 명령 문제 46개(29개 세트)의 체크를 `joined()` 로 감쌌다. 서버 반영은 `2026-11-22_sync_one_line_checks.sql`(29개 세트).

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
