# 점검 기록 — 세트 969 (데이터베이스: Redis Cluster 실습)

- 배경: DB 2차 빈틈 C(`db_book_backlog_2026-12-03.md` "2차"). 401 은 해시 슬롯·해시 태그를 퀴즈로만 묻고 Cluster 실습이 없었다. 단원 31, 968 뒤(`2026-12-03_gap_reorder_db_books_6.sql`).
- 샌드박스 확인: etude-linux(Redis 6.0.16) 한 컨테이너에 cluster-enabled 노드 여섯을 띄워 `redis-cli --cluster create ... --cluster-replicas 1` 이 1초 안에 끝남. `cluster-config-file` 은 `--dir` 기준 상대 경로여야 한다(폴더를 붙이면 시작 실패).
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 2).

## 지적과 반영

- 권고 1: 순서 문제의 check 카드가 add-node 직후에도 놓일 수 있음 → "슬롯을 다 옮긴 뒤 check" 로 고정.
- 권고 2: 1·4번에서 `redis-cli --cluster` 하위 명령 묶음을 소개하지 않음 → 힌트에 한 줄 추가(답 명령은 노출하지 않음).
- 참고 반영: 4번 슬롯 수 조건에 최대 5초 다시 확인을 더함.

## 검증

- `검증됨`(클라우드 컨테이너, etude-linux): `verify:quests --set 969` 4/4 두 번, 반영 뒤 다시 4/4. 첫 실행은 1번의 첫 조건이 클러스터 생성 직후 `cluster_state` 가 아직 ok 가 아니어서 실패 → 다시 확인 루프 추가.
- 키 `order:2026:777` 은 슬롯 11842(세 번째 주인)라 7000 에서 실제로 MOVED 가 난다. 기대 슬롯은 CRC16(XMODEM) % 16384 로 계산.
