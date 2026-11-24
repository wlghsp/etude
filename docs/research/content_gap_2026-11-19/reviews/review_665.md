# 점검 기록 — 세트 665 (DB: MariaDB 운영 실습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 3, 권고 6). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 3회차. MariaDB 10.6 사실(MAX_USER_CONNECTIONS, max_statement_time, read_only 를 넘는 권한, KILL USER, my_print_defaults 그룹, --where)은 직접 실행해 확인.
- 근거: 단원 20(MariaDB 운영 기초, 7세트 중 실습 3). 502·507·513·524·559·634·109 와 대조.

## 반영 결과

- 차단 665:3 연쇄: 학습자가 잘못된 설정 파일을 남기면 다음 setup 의 서버 기동이 30초 기다리다 실패해 이후 과제가 모두 막혔다. setup 첫머리에서 그 파일부터 지운다(524 FIXBIND 와 같은 방식).
- 차단 665:2: 폭주 쿼리(큰 seq 합계)가 부하에서 15초를 넘기고 서버 쪽에서 계속 돌았다. 고정 시간 `SELECT SLEEP(3)` 으로.
- 차단 665:10: `--single-transaction` 빈칸이 109·415·91·59 와 겹쳐 `SET STATEMENT max_statement_time = 2 FOR ...` 로 교체.
- 665:6 MEDIUMINT 허용, 665:9 보기 길이, 665:1 두 접속이 열릴 때까지 확인 후 세 번째 시도, 665:3 [mariadb-10.6]·[mysqld-10.6] 그룹 허용.
- 재검증: 실습 8/8 통과(무행동 실패). 망가진 설정 파일 뒤 다음 과제 정상 확인.
- 교훈: 서버 설정을 바꾸는 DB 실습은 setup 첫머리에서 학습자가 남긴 설정 파일부터 지운다.
