# 점검 기록 — 세트 970 (데이터베이스: MariaDB 반동기 복제 실습)

- 배경: DB 2차 빈틈 D(`db_book_backlog_2026-12-03.md` "2차"). 415 는 반동기 복제를 퀴즈로만 묻고 실습이 없었다. 서버 두 대 방식과 도구는 810 에서 그대로 가져왔다. 단원 74 끝, 810 뒤(`2026-12-03_gap_reorder_db_books_7.sql`).
- 샌드박스 확인(MariaDB 10.6.23): 반동기는 서버에 들어 있다. replica IO 를 멈추면 다음 커밋이 타임아웃(2000ms 일 때 2007ms)만큼 기다린 뒤 status OFF·clients 0 으로 내려가고, 이후 커밋은 약 6ms. IO 를 다시 켜면 ON 으로 돌아오고 yes_tx 가 는다. wait_point 기본값은 AFTER_COMMIT.
- 함정: docker exec 셸의 umask 0000 이면 my.cnf 가 누구나 쓸 수 있게 만들어져 mariadbd 가 무시하고 뜨지 않는다 → setup 첫머리 `umask 022`.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED(차단 1·권고 2), 재검토 1회 PASS.

## 지적과 반영

- 차단: 순서 문제에서 primary 켜기와 replica 켜기의 선후가 없어 정답이 둘 → 설명에 "primary 쪽을 먼저" 고정, 해설에 근거.
- 권고 1: 3번이 "살아 있을 때는 반동기로 확인" 을 채점하지 않아 1ms 도 통과 → 요구에 "0.1초는 기다려" 추가, 100~500ms 로 채점, 정상 상태 yes_tx 증가 조건 추가.
- 권고 2: IO 스레드 명령을 처음 쓰는 800·810 보다 앞에 놓임 → 810 뒤로 옮기고 1번 힌트에 IO 스레드와 `STOP/START SLAVE IO_THREAD` 소개.

## 검증

- `검증됨`(클라우드 컨테이너, etude-linux-db): `verify:quests --set 970` 3/3, 반영 뒤 다시 3/3.
