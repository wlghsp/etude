# 점검 기록 — 세트 971 (데이터베이스: JSON 열 실습)

- 배경: DB 2차 빈틈 E(`db_book_backlog_2026-12-03.md` "2차"). JSON 은 722:7(JSON_VALUE 로 읽어 집계)과 707(계정 정보 읽기)뿐이었다. 읽기 다음 단계로 JSON_TABLE 로 배열 펼치기, 생성 열 + 인덱스, 깨진 JSON 정리와 CHECK(JSON_VALID), JSON_SET 으로 키 하나 더하기를 실습한다. 단원 46, 747(자료형·CHECK) 뒤(`2026-12-03_gap_reorder_db_books_8.sql`).
- 샌드박스 확인(MariaDB 10.6.23): JSON_TABLE 사용 가능, VIRTUAL 생성 열 인덱스로 EXPLAIN type=ref, `JSON_SET(doc, '$.priority', true)` 는 JSON boolean, CHECK 위반은 ERROR 4025. `AS (식) INVISIBLE` 은 VIRTUAL INVISIBLE 생성 열로 받아들여진다(빈칸 보기에서 뺌).
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED(차단 1·권고 4), 재검토 1회 PASS.

## 지적과 반영

- 차단: 3번 체크 3 이 CHECK 없는 상태에서 깨진 행을 넣고 `&&` 체인이 끊겨 지우지 못함 → 두 INSERT 결과를 변수로 받고 넣어 본 행은 무조건 지운다. CHECK 없이 채점한 뒤 행 수 40 유지 확인.
- 권고 1: 3번에서 JSON_VALID 를 소개하지 않음 → 힌트에 이름·1/0·짧은 예.
- 권고 2: 순서 문제 힌트가 순서를 거의 말함 → "각 단계가 앞 단계의 어떤 결과를 필요로 하는지" 로 일반화.
- 권고 3: 빈칸 보기 `INVISIBLE` 이 실제로 통과할 수 있음 → 샌드박스에서 통과 확인, `HIDDEN`(없는 키워드)으로 바꿈.
- 권고 4: EXPLAIN awk 필드가 key_len(`$7`) → key(`$6`).

## 검증

- `검증됨`(클라우드 컨테이너, etude-linux-db): `verify:quests --set 971` 4/4, 반영 뒤 다시 4/4. `check-content.sh` 는 기존 680:9 만.
- `검증됨`(손으로 한 음성 시험): 2번 값을 한 번 복사한 보통 열 → 체크 1·3 실패. 4번 문자열 'true' → 체크 1 실패, status 까지 바꿈 → 체크 2 실패. 3번 CHECK 없이 지우기만 → 체크 3 실패, 표에 남는 행 없음.
