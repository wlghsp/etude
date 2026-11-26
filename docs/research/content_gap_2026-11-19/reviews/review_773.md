# 점검 기록 — 세트 773 (데이터베이스: 인덱스가 있는데 느린 이유 진단하기)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 4) → 반영. 작성은 서브에이전트(Sonnet). 18회차(DB 운영 보강, SQL 작성 대신 실행 계획 진단). 단원 46 짝 실습.
- 근거: 505·506·513·559·560·747 과 대조. JOIN 열의 문자 집합 불일치로 인덱스가 후보에서 빠짐, ORDER BY LIMIT 오판을 실제 읽은 행으로 확인, 설정 파일의 index_merge=off, MyISAM DISABLE KEYS 와 InnoDB IGNORED 인덱스, 복합 인덱스 가운데 열 건너뛰기가 새롭다. 채점은 학습자 SQL 을 실행하지 않고 EXPLAIN·Handler 읽기 수·결과 동일성·데이터 해시로 한다.
- 차단: 1번 서버 설정(cset_narrowing)만으로 표를 고치지 않고 통과, 1번 해설의 EXPLAIN 설명이 실측과 다름, 2번 데이터를 고쳐 통과(무결성 체크에 시각·본문 없음), 4번 해설의 "지웠다 다시 만들어도 꺼진 상태 유지"가 거짓.
- 권고: 순서 문제 설명이 순서를 풀어 씀, 2번 설명이 원인을 드러냄, 6번 rows 수치, 560 과의 연결.
- 사실 확인(10.6.23 실측): 문자 집합이 다른 JOIN 은 type ALL·possible_keys NULL, cset_narrowing=on 이면 ref 로 바뀜, OR 는 index_merge union, DISABLE KEYS 는 SHOW INDEX Comment 에만 보이고 SHOW CREATE TABLE 에는 안 보임, DROP 뒤 ADD KEY 는 정상 인덱스, Handler 합계는 병렬 부하에서도 안정.

## 반영 결과

- 1번에 두 닉네임 열의 문자 집합이 같은지 보는 체크를 더해 cset_narrowing 만 켜는 방법은 실패한다. 해설에 cset_narrowing 을 임시 완화책으로 소개하고 EXPLAIN 설명을 실측(type ALL, possible_keys NULL)으로 고쳤다. 560 의 변환과 연결했다.
- 2·5번 무결성 체크에 created_at 과 본문 열의 CRC 합계를 넣어 데이터를 고치는 꼼수가 실패한다(실측).
- 4번 해설을 "지웠다 다시 만들면 정상 인덱스, 기존 인덱스를 둔 채 하나 더 만들거나 REPAIR·OPTIMIZE·FORCE 로는 풀리지 않음"으로 바로잡았다.
- 2번 설명에서 원인 표현을 빼고, 6번 rows 를 약 30만으로 고쳤다.
- 검증: verify 3회 연속 통과 5·실패 0, check_check_labels 0건.
