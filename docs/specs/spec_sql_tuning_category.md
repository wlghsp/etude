# 명세 — 새 분야: SQL 튜닝 (SQLP 수준 DB 딥다이브)

> 상태: 확정 (2026-12-17). 동료 요청 "sqlp 급으로 DB 딥다이브 가능한가요" → 사용자 "DB 딥다이브 가능할까?" → 계획안(별도 비공개 분야, MariaDB, 9단원)에 사용자 "진행".
> 새 분야·단원 체계·채점 방식이 정해지는 구조 변경이라 CLAUDE.md 의 명세 선행 대상이다.
> 관련: [spec_algorithm_category.md](spec_algorithm_category.md) (새 분야 비공개 시작 방식), [spec_grade_checks.md](spec_grade_checks.md) (조건별 채점), [db_book_backlog_2026-12-03.md](../research/db_book_backlog_2026-12-03.md) (데이터베이스 분야 보강 기록).

## 배경과 목적

- SQLP(SQL 전문가) 시험의 실무 영역은 SQL 고급 활용과 튜닝이다: 실행계획, 옵티마이저와 통계, 인덱스 액세스, 조인 방식, 쿼리 변환, 소트, 파티션·대용량 처리, 락·동시성.
- 데이터베이스 분야(단원 30·44·45·46·20·73·74·31)에는 EXPLAIN 기초(505·506), 인덱스 진단(773·802·815), PK·클러스터드(960), 파티션(961), performance_schema(962)가 있지만 "실행계획을 읽고 바꿔서 읽는 행을 줄이는" 훈련은 한두 문제씩 흩어져 있다.
- 목적은 시험 대비가 아니라 **느린 SQL 을 실행계획으로 진단하고 고치는 실무 감각**이다. 시험 용어(드라이빙 테이블, 랜덤 액세스, 부분 범위 처리 등)는 해설에서 함께 알려 준다.
- 2026-12-03 사용자 규칙 "데이터베이스 분야에 새 단원은 만들지 않는다"는 데이터베이스 분야 안의 이야기다. 이 작업은 별도 분야라 그 규칙을 바꾸지 않는다(사용자가 계획안의 "규칙 변경" 언급을 보고 진행함).

## 범위

- 새 분야 이름: `SQL 튜닝` (`quest_set.category`, `unit.category`).
- 문제 형식: 기존 객관식·빈칸·순서·터미널만. 새 API·화면·표 없음.
- 엔진: 기존 `linux-db` 샌드박스의 MariaDB 10.6 (`etude-linux` = ubuntu 22.04 의 apt 패키지, `검증됨`: 10.6.23). 새 이미지·새 자원 등급 없음.
- Oracle 기준 내용(DBMS_XPLAN, 힌트 문법, 소트 머지 조인, 라이브러리 캐시 등)은 단원마다 "Oracle 에서는" 객관식으로 차이를 다룬다. 실습은 MariaDB 로만 한다.

범위 밖: Oracle·PostgreSQL 실습(소트 머지 조인을 손으로 해 보려면 나중에 PostgreSQL 이미지를 따로 명세한다), 병렬 쿼리, 시험 문제 복제(기출 문장·표를 옮기지 않는다).

## 단원 체계

단원 id 170~178, 세트 번호 1600~1649.

| 순서 | id | 단원 | 다루는 것 |
|---|---|---|---|
| 1 | 170 | 실행계획 읽기 | EXPLAIN 열(type·key·rows·filtered·Extra), EXPLAIN FORMAT=JSON, ANALYZE(r_rows·r_filtered), 예상과 실제의 차이, Handler_read_* |
| 2 | 171 | 통계와 옵티마이저 | ANALYZE TABLE, 카디널리티, 히스토그램(PERSISTENT FOR), 선택도, optimizer_trace 로 비용 비교, 통계가 낡아 생기는 나쁜 계획 |
| 3 | 172 | 인덱스 액세스 | 결합 인덱스 열 순서(등치 → 범위), 인덱스 열 가공·형 변환으로 못 쓰는 인덱스, 커버링, ICP, 인덱스 스캔 vs 풀 스캔 손익분기, 테이블 랜덤 액세스 |
| 4 | 173 | 조인 | NL 조인과 드라이빙 순서, 조인 열 인덱스, 블록 NL·해시 조인(join_cache_level), STRAIGHT_JOIN, 아우터 조인 순서 |
| 5 | 174 | 서브쿼리와 쿼리 변환 | 세미조인 전략(FirstMatch·Materialization·LooseScan), EXISTS ↔ IN, 파생 테이블 머징, 조건 밀어 넣기, 스칼라 서브쿼리 캐시 |
| 6 | 175 | 소트·그룹·페이징 | filesort 와 인덱스 정렬, Top-N(ORDER BY LIMIT), keyset 페이징 vs OFFSET, GROUP BY 인덱스 활용, 윈도 함수 |
| 7 | 176 | 파티션과 대용량 처리 | 파티션 프루닝, 로컬 인덱스, 대량 INSERT·LOAD DATA, 나눠서 UPDATE/DELETE, 파티션 교체·삭제로 지우기 |
| 8 | 177 | 락과 동시성 | 레코드·갭·넥스트키 락, 인덱스가 없을 때 락 범위, 격리 수준과 MVCC, 데드락 읽기, SELECT ... FOR UPDATE SKIP LOCKED |
| 9 | 178 | 튜닝 종합 사례 | 느린 쿼리 로그 → 진단 → 고치기 사례 묶음 |

- 단원마다 퀴즈 세트 1(개념, Oracle 과의 차이 포함) + 실습 세트 2 안팎. 실습 문항 비율 50% 이상.
- 각 단원 첫 세트는 쉬운 퀴즈로 개념을 잡고 실습을 뒤에 둔다.

## 실습 채점 방식

1. **데이터는 setup 이 그 자리에서 만든다.** 문제마다 setup 이 새로 돈다. `gen_pilot_sets.DBUP` 으로 서버를 띄우고, `umask 022`, utf8mb4 접속, `USE db` 뒤에 `seq_1_to_N`(SEQUENCE 엔진)과 결정적인 식으로 수십만~백만 행을 넣는다(lessons.md 의 linux-db 함정). 무작위 함수는 쓰지 않는다. `검증됨`(512MiB·1 CPU 컨테이너): 서버 기동 0.6초, 100만 행 주문 표 + 5만 행 고객 표 INSERT·ANALYZE 1.9초, 메모리 160MiB, 데이터 디렉터리 258MB. 세트마다 setup 시간을 다시 잰다.
2. **통계를 고정한다.** setup 마지막에 `ANALYZE TABLE` 을 돌리고, 표마다 `STATS_SAMPLE_PAGES` 를 크게 잡는다. 인덱스 vs 풀 스캔처럼 경계가 있는 문제는 선택도를 경계에서 멀게 설계한다(실행계획이 실행마다 흔들리지 않게).
3. **시간으로 채점하지 않는다.** 실행 시간은 서버 부하에 따라 흔들린다. 채점은 다음 중 하나 이상으로 한다.
   - 실행계획: 실행하지 않는 `EXPLAIN FORMAT=JSON` 의 접근 방식(`access_type`)·사용 인덱스(`key`)·`using_filesort` 등. 1차 판정은 이것으로 한다.
   - 읽은 행: `ANALYZE FORMAT=JSON` 의 `r_rows`, 또는 세션 `Handler_read_*` 차이가 한도 아래인지. 실제로 실행하므로 EXPLAIN 판정을 통과한 뒤에만 쓰고 `max_statement_time` 을 건다.
   - 결과: 학습자 쿼리 결과가 기준 결과와 같은지(튜닝이 답을 바꾸면 실패).
   - 상태: 인덱스·통계·파티션이 정해진 모양인지(`information_schema`).
   - 세션 카운터: `FLUSH STATUS` 뒤 학습자 쿼리를 한 번 실행하고 `SHOW SESSION STATUS` 로 읽은 `Created_tmp_tables`·`Created_tmp_disk_tables` 같은 값(1638). 임시 표 크기 설정을 키우는 우회는 메모리 임시 표도 세는 `Created_tmp_tables` 로 막는다.
   - 체크 하나와 grade_cmd 전체가 각각 15초 안에 끝나야 한다. 흔한 오답 쿼리의 채점 시간을 시범 때 잰다.
4. **학습자 쿼리는 파일로 받는다.** 쿼리를 고치는 문제는 `~/tune/qN.sql` 에 쿼리 한 개를 쓰게 한다. 채점은 (a) 끝의 세미콜론 하나를 뺀 뒤 세미콜론이 없고 첫 낱말이 `SELECT`/`WITH` 인지 확인하고, (b) `SET STATEMENT max_statement_time=N FOR` 를 붙여 `START TRANSACTION READ ONLY` 안에서 실행한다. 기준 결과는 setup 이 학습자가 고칠 수 없는 곳(root 전용 폴더의 파일이나 채점 명령 안)에 두고, 학습자가 바꿀 수 있는 표에서 기대값을 다시 계산하지 않는다.
   - 예외 두 가지. (가) 해시 조인처럼 문장 하나에만 세션 변수를 바꾸는 문제는 `SET STATEMENT 변수=숫자 FOR SELECT ...` 한 문장을 받는다. 채점은 변수 이름이 정해진 것인지 보고, 숫자와 SELECT 부분을 나눠 채점 쪽에서 다시 조립한다(1609). (나) UPDATE·DELETE 를 고치는 문제는 그 문장 하나(`UPDATE`/`DELETE` 로 시작, 세미콜론 없음)를 받는다. 계획은 실행하지 않는 `EXPLAIN UPDATE/DELETE` 로 보고, 결과·읽은 행은 `START TRANSACTION` 안에서 `max_statement_time` 을 걸어 실행한 뒤 바뀐 행을 읽고 **반드시 `ROLLBACK`** 한다. 학습자가 문장을 직접 실행해 커밋했는지는 "데이터가 setup 때 그대로다" 조건으로 따로 본다. 요약 표를 채우는 `INSERT ... SELECT ... ON DUPLICATE KEY UPDATE`(또는 `REPLACE`) 한 문장도 같은 방식으로 받는다(1639).
5. **무행동 실패.** setup 직후의 상태(인덱스 없음, 느린 쿼리 파일)로는 모든 조건이 실패해야 한다(`verify:quests`). verify 는 세트 하나씩 돌린다(클라우드 메모리).
6. **채점은 상태를 바꾸지 않는다.** 채점이 `ANALYZE TABLE` 처럼 통계를 바꾸는 명령을 돌리지 않는다(verify 는 전체 채점 뒤 조건별로 다시 돈다).
7. **수치 문구는 이미지에서 잰 값만** 쓴다(lessons.md). 예상 행 수 같은 값은 채점 때 그 자리에서 다시 읽는다.

위협 모델(사내 신뢰 사용자): 학습자는 샌드박스의 root 라 기준 결과 파일도 읽을 수 있다. 막는 것은 "고칠 수 있는 데이터로 기대값을 다시 만들어 통과"까지다(알고리즘 분야와 같은 수준).

## 퀴즈 품질 기준 (이 분야에 더하는 것)

1. 실행계획을 보여 주고 묻는다. "type=ref, rows=..., Extra=..." 처럼 실제 출력 조각(이미지에서 잰 것)을 주고 해석을 묻는다.
2. Oracle 용어는 MariaDB 대응과 함께 쓴다(예: "Oracle 의 INDEX RANGE SCAN ≈ MariaDB 의 type=range").
3. 오답은 흔한 오해(인덱스는 많을수록 좋다, LIMIT 이 있으면 항상 빠르다, 서브쿼리는 항상 느리다)로 쓰고 해설에 이유를 적는다.

## 공개 방식

- 알고리즘 분야와 같다. 구조 마이그레이션 `2026-11-19_gap_set000_sql_tuning_units.sql` 이 세트보다 먼저 `category_setting ('SQL 튜닝', FALSE)` 와 단원 170~178 을 넣는다(여러 번 실행해도 같다).
- 비공개 분야가 집계로 새는 경로는 시스템 설계 때 막았다. 새 경로를 만들지 않는다.
- 새 설치(스냅샷)에는 `category_setting` 행이 없어 공개로 열리므로, 재구축·새 PC 가이드의 "공개 전 분야" 목록에 `SQL 튜닝` 을 더한다.
- 화면 아이콘·색과 XP 배율(데이터베이스는 1.2)은 공개 전에 정한다. 그때까지 기본값(1.0).

## 진행 순서

1. 이 명세와 구조 마이그레이션. 독립 리뷰.
2. 단원 1(170) 퀴즈 1 + 실습 2 시범. 독립 리뷰, `verify:quests` 3회 뒤 master.
3. 시범의 함정을 `lessons.md` 에 남기고 단원 2~9 를 이어 만든다.
