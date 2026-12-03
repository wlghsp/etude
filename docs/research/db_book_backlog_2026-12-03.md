# 데이터베이스 분야: 책으로 찾은 빈틈 백로그 (2026-12-03)

> 목적: 사용자 책 폴더(`awesome-book-collection/Databases`)의 DB 책과 기존 데이터베이스 분야 세트를 대조해, 아직 없는 주제를 하나씩 세트로 추가한다(사용자: "일단 리스트업해놓고 하나하나 추가해 나가시죠", 2026-12-03).
> 기준: 기존 89세트(단원 30·44·45·46·20·73·74·31)의 문제 본문을 키워드로 검색해 0건이거나 거의 없는 주제만 골랐다(`코드상 확인됨`). SQL 작성, 트랜잭션·락, 백업·복제, 장애 상황집은 이미 깊어서 제외했다.
> 시스템 설계 분야와 겹치는 캐시 일관성·샤딩·복제 지연은 뺐다(시스템 설계 단원 76·79 에서 다룸).
> 책 문장은 옮기지 않는다. 개념만 가져와 쇼핑몰 예제로 새로 쓴다. 문제 내용의 기준은 세트 원본 `scripts/content-gen/new_sets/setNNN.py` 다.

## 진행 순서

추천 순서(운영·진단형 우선, 지금 `linux-db` 샌드박스로 가능한 것 먼저): 1 → 2 → 3 → 6 → 4 → 5 → 7 → 8.

| # | 주제 | 근거 책(장) | 형식 | 단원(안) | 빈틈 근거(검색) | 상태 |
|---|---|---|---|---|---|---|
| 1 | 기본 키 고르기: 자동 증가 vs 무작위 UUID, 보조 인덱스에 붙는 PK, 클러스터드 인덱스 | Database Internals 2·4장, High Performance MySQL 6·7장 | 실습 | 46 | "클러스터드" 0건, `UUID()` 0건 | 세트 960 (2026-12-03) |
| 2 | 큰 로그 표를 파티션으로 관리: 월별 RANGE 파티션, DELETE 대신 파티션 삭제, 파티션 가지치기, 유일 키 제약 | Effective MySQL Optimizing SQL Statements 3장 | 실습 | 46 | `PARTITION BY RANGE` 0건 | 세트 961 (2026-12-03) |
| 3 | performance_schema 로 가장 비싼 쿼리 찾기: 쿼리 유형별 총 시간, 읽은 행 vs 돌려준 행, 안 쓰는 인덱스 | High Performance MySQL 3장 | 실습 | 20 | `events_statements` 0건 | 세트 962 (2026-12-03) |
| 6 | 데이터 모델링 3, 나쁜 설계 고치기: 쉼표로 묶은 값, 반복 열, 계산값 저장, 업무 규칙을 제약으로 | Database Design for Mere Mortals 9~11·14·15장 | 실습 | 46 | 모델링은 525·526 뿐 | 세트 963 (2026-12-03) |
| 4 | 저장 엔진 원리: B-트리와 LSM, 페이지 분할, 쓰기·읽기 증폭, 컴팩션, 블룸 필터, 툼스톤 | Database Internals 1부, Cassandra: The Definitive Guide 6장 | 실습(LSM 을 정렬 파일로 흉내) | 46 | 엔진 내부는 87 퀴즈 일부뿐 | 세트 965 (2026-12-03) |
| 5 | Redis 고급 자료형: 비트맵, HyperLogLog, 정렬 집합 순위표, Stream 소비자 그룹 | Redis Essentials 2~4장 | 실습 | 31 | `XREAD`·`SETBIT` 0건 | 세트 964 (2026-12-03) |
| 7 | NoSQL 모델링 판단: Cassandra 쿼리 먼저 설계·파티션 키·일관성 수준, MongoDB 넣기 vs 참조 | Cassandra 5·6장, MongoDB Applied Design Patterns 1~3장 | 퀴즈 | 미정 | NoSQL 0건 | 제외(2026-12-03, 사용자: 회사에서 NoSQL 안 씀) |
| 8 | PostgreSQL 은 MariaDB 와 무엇이 다른가: VACUUM, 힙 표, 격리 수준, DDL, 연결, 문법 | PostgreSQL 13 Cookbook, Effective Indexing in Postgres, pganalyze 백서 | 퀴즈(사용자: 차이점 위주) | 20 | PostgreSQL 0건 | 세트 966 (2026-12-03). 실습은 꼭 필요해지면 새 이미지 명세부터 |

## 기록

세트를 만들 때마다 상태 칸에 세트 번호를 적는다. 세트 번호는 960~979 를 쓴다(시스템 설계 900~939, k8s 940~959). 새 단원 id 가 필요하면 110~119.
사용자 방침(2026-12-03): 깊은 주제는 퀴즈만 두지 말고 실습으로 만들 수 있으면 실습을 더한다. 4번(저장 엔진)·7번(NoSQL)도 실습 가능 범위를 먼저 본다.
점검 기록: `content_gap_2026-11-19/reviews/review_960~964.md`.
