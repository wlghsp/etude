# 명세 — 새 설치 시드를 운영 콘텐츠 스냅샷으로 교체 (2026-11-23)

## 배경

DB 를 만드는 길이 둘이다. 운영 서버는 처음 한 번 시드(`backend/db/*.sql`)로 만든 뒤 마이그레이션만 받아 왔고, 새 설치(새 PC, 서버 재구축)는 시드로 만든다. `migrate.sh --baseline` 은 "시드가 이미 최신"이라고 보고 마이그레이션을 실행하지 않고 적용됨으로만 기록한다. 그런데 시드가 최신인지 확인하는 장치가 없었고, 마이그레이션으로만 고친 내용이 쌓여 2026-11-23 점검에서 다음이 드러났다.

- 새 설치가 중간에 멈춘다: `06_units.sql` 이 `11_new_set_order.sql` 에서 만드는 단원 49~72 를 먼저 참조한다(외래키 오류, `6d41778` 부터). 세트 511·570~623 의 행이 `02`·`06`·`08` 에 없다(`d83a461` 에서 569 까지만 커밋됨).
- 멈춘 곳을 고쳐도 내용이 다르다: 세트 11개(제목·아이콘), 문제 271개(퀴즈 형식 추가 220개, 보기·해설 수정 약 50개). 11/19 전후의 내용 수정 마이그레이션(`quiz_format_variety`, `review_fixes*`, `set_titles` 등)이 시드에 반영되지 않았다. 세트 238~334 는 `03` 파일 없이 `10_split_sets.sql` 이 나눠 만들어 내용이 여러 파일에 흩어져 있다.
- 로컬 DB 도 운영과 22곳(세트 2~14 의 문구, 샌드박스 설명) 다르다. 운영이 최신이다.

시드를 고쳐 따라가는 방식은 내용 하나를 고칠 때마다 마이그레이션과 시드 여러 파일을 함께 고쳐야 해서 다시 어긋난다.

## 결정

새 설치의 콘텐츠를 **운영 DB 의 덤프 한 파일**(`backend/db/02_content_snapshot.sql`)로 만든다.

- 스냅샷에 담는 것: `unit`, `sandbox`, `quest_set`, `quest`, `category_xp_weight`(분야별 XP 배율, 2026-12-03 XP 3판) 의 모든 행(문제 id 포함)과 `schema_migrations`(그 시점까지 적용된 마이그레이션 이름).
- `schema_migrations` 를 담으므로 새 DB 는 자기가 어느 마이그레이션까지 반영됐는지 안다. 새 DB 에서 평소처럼 `scripts/migrate.sh` 를 실행하면 스냅샷 뒤에 추가된 마이그레이션만 적용된다. `--baseline` 은 더 쓰지 않는다(옛 DB 를 위해 남겨 두되 가이드에서 뺀다).
- 콘텐츠 변경은 지금처럼 마이그레이션(빈틈 세트는 원본 `setNNN.py` → 생성기)으로만 한다. **시드 파일은 고치지 않는다.** 스냅샷은 배포 뒤 필요할 때 다시 뽑는다(덤프 명령 하나).
- 시드로 남는 파일: `00_schema.sql`(스키마), `02_content_snapshot.sql`(콘텐츠), `04_users.sql`(계정, 민감 파일이라 저장소에 없음). `01_sandbox.sql`, `02_quest_set.sql`, `03_quest_set*.sql`, `05`~`12`, `update_*.sql` 은 지운다(내용은 git 기록과 마이그레이션에 남는다).

## 범위

- `scripts/seed-snapshot.sh`: 콘텐츠 표와 마이그레이션 기록을 덤프해 표준 출력으로 낸다. 로컬 DB 컨테이너 기준이고, `--ssh <대상>` 이면 서버의 DB 컨테이너에서 뽑는다(서버 주소는 저장소에 적지 않는다).
- 시드 파일 정리(위 목록), `12_order_sync.sql` 링크 제거.
- `scripts/check-seed-drift.sh`: 시드만으로 만든 DB 를 기준 DB 와 비교(마이그레이션 기록은 이름만 비교).
- `scripts/check-migrations.sh`: 기준 커밋의 시드 전체(계정 제외)로 DB 를 만들고, 그 DB 의 `schema_migrations` 에 없는 마이그레이션만 이름순으로 적용한다.
- 생성기(`scripts/content-gen/`)가 시드 파일(`02`·`03`·`05`·`06`·`08`·`10`)을 쓰지 않게 한다. 마이그레이션과 검증 fixture 만 쓴다.
- 문서: `CLAUDE.md` 단일 출처 표, `docs/ops/guide_db_migrations.md`, `docs/ops/guide_new_pc_setup.md`, `infra/scripts/setup.sh` 의 시드 참조.

## 제약

- 스냅샷에 계정·학습 기록·로그인 기록·피드백·공개 범위 설정(`category_setting` 등)을 넣지 않는다. 설정 행이 없는 분야는 공개로 취급되므로, 새 DB 의 공개 범위는 **backend·nginx 를 띄우기 전에 DB 에 넣는다**(절차: `docs/ops/guide_server_operations.md` "전체 중지 / DB 초기화"). 서비스를 연 뒤에는 관리자 화면 "접근 관리"에서 확인하고, 이후 변경도 그 화면에서 한다.
- 서버에서는 읽기(덤프)만 한다.
- 스키마는 이번에 바꾸지 않는다. 운영 DB 에 `quest_set.unit_id` 외래키가 없고 `00_schema.sql` 에는 있는 차이는 기록만 한다.

## 수용 조건

1. `00_schema.sql` + 스냅샷만으로 만든 DB 의 `unit`·`sandbox`·`quest_set`·`quest`·`category_xp_weight`(2026-12-03 추가) 가 운영 덤프와 열 단위로 같다(`check-seed-drift.sh` 를 운영 덤프를 넣은 DB 기준으로 실행해 통과).
2. 그 새 DB 에서 `scripts/migrate.sh` 를 실행하면 0개가 적용되고, 스냅샷 뒤에 추가된 마이그레이션이 있으면 그것만 적용된다.
3. `scripts/check-migrations.sh <이 변경의 커밋>` 이 통과한다.
4. 스냅샷 파일에 콘텐츠 표(`unit`·`sandbox`·`quest_set`·`quest`·`category_xp_weight`)와 `schema_migrations` 외의 표가 없다.
5. 생성기에 시드 파일을 쓰는 코드가 없다.
6. 새 DB 에서 공개 분야 실습 세트 일부(리눅스·k8s·systemd 각 1개 이상)가 `verify:quests` 를 통과한다.
