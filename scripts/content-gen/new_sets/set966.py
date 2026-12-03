import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 966: PostgreSQL 은 MariaDB 와 무엇이 다른가 (단원 20 "MariaDB 운영" 끝). 퀴즈 전용(객관식·빈칸·순서).
# 책 기반 보강 백로그 8번(docs/research/db_book_backlog_2026-12-03.md). 사용자(2026-12-03): "PostgreSQL은 실습까지 필요하나? 차이점 위주로 하는건 어떨까?"
#   → MariaDB 를 배운 사람이 PostgreSQL 을 만났을 때 헷갈리는 차이만 퀴즈로 묻는다. 실습은 꼭 필요한 부분이 생기면 새 샌드박스 이미지 명세부터 쓴다.
# 근거(개념만, 문장은 옮기지 않음): PostgreSQL 13 Cookbook(psql, 자료형, 백업·연결), Effective Indexing in Postgres(힙과 인덱스, 부분 인덱스, GIN),
#   pganalyze 백서(VACUUM·autovacuum, 연결 수). 사실은 PostgreSQL·MariaDB 공식 문서로 확인한다(아래 docs).
# 비교한 세트: DB 분야 전체에서 PostgreSQL·psql·VACUUM 0건. 960(InnoDB 클러스터드 인덱스), 768(undo purge), 트랜잭션·격리 수준 세트(MariaDB 기준).
# 다루는 차이: 옛 행 버전의 위치와 VACUUM, 힙 표(클러스터드 인덱스 없음), 기본 격리 수준, 트랜잭션 안의 DDL, 접속당 프로세스와 연결 풀,
#   이름의 대소문자와 따옴표, 부분 인덱스, 업서트 문법, psql 메타 명령, IDENTITY, 이전 뒤 시퀀스 맞추기.

b = SetBuilder(966, 'PostgreSQL 은 MariaDB 와 무엇이 다른가: VACUUM, 힙 표, 격리 수준, DDL, 연결, 문법',
               'MariaDB 를 쓰던 사람이 PostgreSQL 을 만나면 같은 SQL 인데 다르게 움직이는 곳에서 걸립니다. 옛 행 버전이 어디에 쌓이고 누가 치우는지, 표가 기본 키 순서로 저장되지 않는 점, '
               '기본 격리 수준과 트랜잭션 안의 DDL, 접속마다 프로세스가 뜨는 구조, 이름의 대소문자, 부분 인덱스, 업서트와 psql 명령, 데이터를 옮긴 뒤 시퀀스를 맞추는 일까지 차이만 골라 확인합니다.',
               'quiz', '데이터베이스', 20, 140, '🐘',
               [{"title": "PostgreSQL 문서: 정기 VACUUM", "url": "https://www.postgresql.org/docs/current/routine-vacuuming.html"},
                {"title": "PostgreSQL 문서: 트랜잭션 격리", "url": "https://www.postgresql.org/docs/current/transaction-iso.html"},
                {"title": "PostgreSQL 문서: INSERT ... ON CONFLICT", "url": "https://www.postgresql.org/docs/current/sql-insert.html"},
                {"title": "PostgreSQL 문서: 부분 인덱스", "url": "https://www.postgresql.org/docs/current/indexes-partial.html"},
                {"title": "PostgreSQL 문서: psql", "url": "https://www.postgresql.org/docs/current/app-psql.html"}], 966)
b.use_case = 'MariaDB 를 쓰던 팀이 PostgreSQL 을 쓰는 시스템을 넘겨받거나 옮길 때, 같은 SQL 이 다르게 움직이는 곳을 미리 알아 둘 때'

# ---------------------------------------------------------------- 저장 구조
b.choice('UPDATE 가 많은 표가 계속 커진다',
         'PostgreSQL 에서 주문 상태를 하루 수백만 번 UPDATE 하는 표가, 행 수는 그대로인데 디스크 크기가 계속 커집니다. MariaDB(InnoDB) 에서는 같은 일을 해도 이렇게 커지지 않았습니다. 가장 알맞은 설명은?',
         '두 엔진이 UPDATE 할 때 바뀌기 전의 행 버전을 어디에 두는지 비교해 보세요.',
         ['UPDATE 는 새 행 버전을 표에 쓰고 옛 버전은 죽은 행으로 남는다. VACUUM 이 치워야 그 자리를 다시 쓴다',
          'UPDATE 는 옛 버전을 undo 로그에 쌓으므로, 오래 열린 트랜잭션을 끝내면 purge 가 표를 줄인다',
          'UPDATE 는 행을 제자리에서 고치므로 표 크기와는 무관하다. 통계가 낡은 것이니 ANALYZE 를 돌린다',
          'UPDATE 마다 WAL 이 표 파일 안에 덧붙는다. CHECKPOINT 를 하면 WAL 이 빠지며 표가 줄어든다'], 0,
         'PostgreSQL 은 MVCC 를 위해 UPDATE 때 **새 행 버전을 표(힙)에 새로 쓰고**, 옛 버전은 아무도 안 볼 때까지 표 안에 죽은 행(dead tuple)으로 남깁니다. VACUUM(보통 autovacuum)이 죽은 행 자리를 재사용 가능하게 표시해야 표가 더 커지지 않습니다. '
         '일반 VACUUM 은 파일을 줄이지 않고 자리를 다시 쓰게 할 뿐이며, 파일을 줄이는 VACUUM FULL 은 표 전체를 다시 쓰며 잠급니다. undo 로그와 purge 는 InnoDB 방식입니다(옛 버전이 표 밖에 쌓임). ANALYZE 는 통계만, CHECKPOINT 는 WAL 정리와 관계있고 표 크기와는 무관합니다.')
b.choice('기본 키 범위 조회의 습관',
         'MariaDB 에서는 `WHERE id BETWEEN 1000 AND 2000` 처럼 기본 키 범위로 읽으면 행이 붙어 있어 빨랐습니다. PostgreSQL 에서 같은 표를 만들었을 때 맞는 설명은?',
         '앞에서 본 InnoDB 의 클러스터드 인덱스(기본 키 순서로 행을 저장)를 떠올리고, PostgreSQL 표에도 같은 구조가 있는지 생각해 보세요.',
         ['표는 키 순서와 무관한 힙이고 인덱스가 행 위치를 가리킨다. CLUSTER 로 정렬해도 그 뒤 쓰기는 순서를 안 지킨다',
          '표는 InnoDB 처럼 기본 키 순서로 저장되므로 범위 조회는 MariaDB 와 똑같이 붙어 있는 페이지만 읽는다',
          '기본 키가 없으면 숨은 행 번호로 묶어 저장하고, 기본 키가 있으면 그 순서로 저장해 범위가 붙어 있다',
          '보조 인덱스마다 기본 키 값을 담으므로, 보조 인덱스로 찾으면 기본 키 인덱스를 한 번 더 따라간다'], 0,
         'PostgreSQL 의 표는 **힙**입니다. 행은 들어온 순서나 빈자리에 놓이고, 기본 키를 포함한 모든 인덱스가 행의 물리 위치(ctid)를 가리킵니다. 그래서 기본 키 범위라도 행이 여러 페이지에 흩어져 있으면 그만큼 읽습니다. '
         '`CLUSTER` 명령은 표를 한 번 인덱스 순서로 다시 쓰지만 그 뒤 쓰기는 순서를 유지하지 않습니다. 기본 키 순서 저장, 숨은 행 번호, 보조 인덱스에 붙는 기본 키는 모두 InnoDB 의 특징입니다.')

# ---------------------------------------------------------------- 트랜잭션
b.choice('같은 트랜잭션에서 같은 SELECT 를 두 번 했을 때',
         '두 DB 모두 **기본 설정**입니다. 세션 A 가 `BEGIN` 뒤 재고를 읽고, 그 사이 세션 B 가 재고를 바꾸고 COMMIT 했습니다. 세션 A 가 같은 트랜잭션에서 다시 읽으면?',
         '두 DB 의 기본 격리 수준이 무엇인지 비교해 보세요.',
         ['PostgreSQL 은 B 가 커밋한 새 값을 보고, MariaDB 는 처음 읽은 값을 그대로 본다',
          'PostgreSQL 은 처음 읽은 값을 그대로 보고, MariaDB 는 B 가 커밋한 새 값을 본다',
          '두 DB 모두 B 가 커밋한 새 값을 본다. 커밋된 값은 언제나 바로 보이기 때문이다',
          '두 DB 모두 B 의 COMMIT 이 A 의 트랜잭션이 끝날 때까지 기다리다가 반영된다'], 0,
         'PostgreSQL 의 기본 격리 수준은 **READ COMMITTED** 라서 문장마다 새 스냅숏을 잡고, 그 사이 커밋된 값을 봅니다. MariaDB(InnoDB) 의 기본은 **REPEATABLE READ** 라서 트랜잭션 안의 일반 SELECT 는 처음 잡은 스냅숏을 계속 봅니다. '
         '그래서 MariaDB 에서 "한 트랜잭션 안에서는 값이 안 바뀐다" 고 기대하던 코드는 PostgreSQL 에서 `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ` 로 스냅숏을 유지하거나, 읽은 행을 `SELECT ... FOR UPDATE` 로 잠가 다른 세션이 바꾸지 못하게 해야 합니다. 일반 읽기는 쓰기를 기다리게 하지 않습니다.')
b.choice('트랜잭션 안에서 ALTER TABLE 을 했다가 되돌리기',
         '아래를 실행하다 UPDATE 조건이 틀린 것을 알고 `ROLLBACK` 했습니다. **PostgreSQL** 에서 결과는?\n```sql\nBEGIN;\nALTER TABLE orders ADD COLUMN memo TEXT;\nUPDATE orders SET status = \'done\';\nROLLBACK;\n```',
         'MariaDB 에서는 DDL 이 트랜잭션에 어떤 영향을 주는지와 비교해 보세요.',
         ['열 추가와 UPDATE 가 모두 되돌려진다. PostgreSQL 은 대부분의 DDL 도 트랜잭션 안에서 되돌린다',
          '열 추가는 남고 UPDATE 만 되돌려진다. ALTER TABLE 이 실행 전에 앞 트랜잭션을 커밋했다',
          '열 추가와 UPDATE 가 모두 남는다. ALTER TABLE 이 암묵적으로 커밋해 ROLLBACK 할 것이 없다',
          'ALTER TABLE 이 BEGIN 안에서는 오류가 나서 실행되지 않고, UPDATE 만 되돌려진다'], 0,
         'PostgreSQL 은 `ALTER TABLE`·`CREATE TABLE`·`DROP TABLE` 같은 대부분의 DDL 을 트랜잭션 안에서 실행하고 `ROLLBACK` 으로 되돌립니다. 그래서 스키마 변경과 데이터 변경을 한 트랜잭션으로 묶어 배포할 수 있습니다(`CREATE DATABASE`, `CREATE INDEX CONCURRENTLY` 처럼 트랜잭션 안에서 못 쓰는 예외는 있음). '
         'MariaDB 에서는 DDL 이 실행 전후로 **암묵적 커밋**을 해서 BEGIN 으로 연 트랜잭션이 거기서 끝납니다. 그 뒤 UPDATE 는 autocommit 으로 바로 확정되므로, 같은 순서라면 열 추가와 UPDATE 가 모두 남고 ROLLBACK 은 되돌릴 것이 없습니다(세 번째 보기는 MariaDB 의 동작입니다).')

# ---------------------------------------------------------------- 운영
b.choice('접속이 많아지자 메모리가 모자란다',
         '앱 서버를 20대로 늘리면서 서버마다 연결 풀을 50개씩 잡았더니, PostgreSQL 서버의 메모리 사용이 크게 늘고 접속이 거절되기 시작했습니다. 알맞은 대응은?',
         'PostgreSQL 이 접속 하나를 무엇으로 처리하는지 떠올려 보세요.',
         ['접속마다 서버 프로세스가 뜨므로 PgBouncer 같은 연결 풀러로 실제 접속 수를 줄인다',
          'max_connections 를 1000 이상으로 올린다. 접속은 가벼운 스레드라 메모리 부담이 거의 없다',
          'shared_buffers 를 줄여 접속마다 나눠 쓸 메모리를 확보하고 max_connections 를 올린다',
          '접속이 거절되면 앱이 곧바로 재시도하게 한다. 접속은 잠깐씩만 쓰이므로 곧 자리가 난다'], 0,
         'PostgreSQL 은 **접속 하나마다 백엔드 프로세스 하나**를 띄웁니다. 접속 수가 수천이 되면 프로세스마다 쓰는 메모리와 문맥 전환 부담이 커집니다(MariaDB 는 접속을 스레드로 처리). '
         '그래서 앱 쪽 풀 수를 합친 만큼 max_connections 를 올리기보다 PgBouncer 같은 연결 풀러를 두어 실제 DB 접속 수를 수십~수백으로 묶는 것이 보통입니다. shared_buffers 는 데이터 캐시라 줄이면 읽기가 느려지고, 즉시 재시도는 거절을 더 늘립니다.')

# ---------------------------------------------------------------- 문법
b.choice('대문자로 만든 표 이름을 찾지 못한다',
         'MariaDB 에서 쓰던 스크립트로 `CREATE TABLE Orders (OrderId INT)` 를 실행했습니다. 그 뒤 `SELECT "OrderId" FROM "Orders";` 가 `ERROR:  relation "Orders" does not exist` 오류를 냅니다. 이유는?',
         'PostgreSQL 이 따옴표 없는 이름과 큰따옴표로 감싼 이름을 각각 어떻게 다루는지 생각해 보세요.',
         ['따옴표 없이 만든 이름은 소문자 orders 로 저장되고, 큰따옴표로 감싼 이름은 대소문자 그대로 찾는다',
          '큰따옴표는 문자열을 뜻하므로 표 이름 자리에 쓸 수 없다. 표 이름은 MariaDB 처럼 백틱으로 감싼다',
          'PostgreSQL 은 이름을 대문자로 바꿔 저장하므로 ORDERS 처럼 모두 대문자로 적어야 찾는다',
          '표가 public 이 아닌 다른 스키마에 만들어졌으므로 스키마 이름을 앞에 붙여야 찾는다'], 0,
         'PostgreSQL 은 **따옴표 없는 이름을 소문자로 바꿔** 저장합니다. 그래서 표는 `orders`, 열은 `orderid` 가 되었고, 큰따옴표로 감싼 `"Orders"` 는 대소문자를 그대로 찾으니 없는 이름이 됩니다. `SELECT orderid FROM orders` 나 `SELECT OrderId FROM Orders`(둘 다 소문자로 바뀜)는 됩니다. '
         '큰따옴표는 이름(식별자)용이고 문자열은 작은따옴표입니다. 백틱은 MariaDB 문법이라 PostgreSQL 에서는 오류입니다. 따로 정하지 않으면 새 표는 public 스키마에 만들어집니다.')
b.choice('전체의 0.1% 인 결제 대기 주문만 자주 찾는다',
         '주문 1억 건 중 `status = \'pending\'` 인 것은 약 10만 건이고, 결제 확인 작업은 이 행들만 매분 조회합니다. PostgreSQL 에서 이 조회만을 위해 만들 인덱스로 가장 알맞은 것은?',
         '모든 행을 담지 않고 조건에 맞는 행만 담는 인덱스가 있습니다.',
         ['WHERE status = \'pending\' 을 붙인 부분 인덱스. 대기 행만 담아 작고, 쓰기 부담도 적다',
          'status 열 전체에 일반 B-트리 인덱스. 1억 행 모두를 담지만 pending 도 찾을 수 있다',
          'status 열에 GIN 인덱스. 값 종류가 적은 열을 빠르게 찾도록 만든 인덱스이다',
          'status 로 표를 CLUSTER 해서 pending 행들이 디스크에 붙어 있게 만든다'], 0,
         '**부분 인덱스**(`CREATE INDEX ... ON orders (created_at) WHERE status = \'pending\'`)는 조건에 맞는 행만 담으므로 1억 행 인덱스보다 훨씬 작고, 대기가 아닌 행의 쓰기는 이 인덱스를 고치지 않습니다. 조회의 WHERE 가 인덱스 조건을 포함해야 쓰입니다. MariaDB 에는 부분 인덱스가 없습니다. '
         'GIN 은 배열·jsonb·전문 검색처럼 한 행에 값이 여러 개인 경우용입니다. CLUSTER 는 한 번 정렬할 뿐 이후 쓰기에서는 흩어집니다.')
b.fill('PostgreSQL 업서트',
       '재고 표에 같은 sku 가 있으면 수량을 더하고, 없으면 새로 넣습니다. MariaDB 의 `ON DUPLICATE KEY UPDATE qty = qty + VALUES(qty)` 를 PostgreSQL 로 바꾼 문장을 완성하세요.',
       'PostgreSQL 은 "충돌하면" 이라고 쓰고, 넣으려던 새 행은 특별한 이름으로 가리킵니다.',
       "INSERT INTO stock (sku, qty) VALUES ('A1', 5)\nON {0} (sku) DO UPDATE SET qty = stock.qty + {1}.qty;",
       ['CONFLICT', 'DUPLICATE KEY', 'EXCLUDED', 'VALUES', 'NEW'], [0, 2],
       'PostgreSQL 은 `INSERT ... ON CONFLICT (충돌 판단 열) DO UPDATE SET ...` 로 씁니다. 충돌 판단 열에는 유일 인덱스나 기본 키가 있어야 합니다. 넣으려다 막힌 새 행은 `EXCLUDED` 로, 이미 있는 행은 표 이름(`stock`)으로 가리킵니다. '
       '`ON DUPLICATE KEY` 와 `VALUES(열)` 은 MariaDB 문법이고, `NEW` 는 트리거 안에서 쓰는 이름입니다. 아무것도 안 하려면 `ON CONFLICT DO NOTHING` 입니다.')
b.fill('psql 에서 표 목록과 구조 보기',
       'PostgreSQL 클라이언트 psql 에는 `SHOW TABLES` 나 `DESCRIBE` 가 없고, 역슬래시로 시작하는 메타 명령을 씁니다. 지금 데이터베이스의 표 목록과 orders 표의 열·인덱스를 보는 명령을 완성하세요.',
       '첫 칸은 표(tables)만 골라 보는 명령, 둘째 칸은 "describe" 의 앞 글자 하나입니다.',
       '{0}            -- SHOW TABLES 대신\n{1} orders     -- DESCRIBE orders 대신',
       ['\\dt', '\\d', '\\l', '\\c', '\\x'], [0, 1],
       '`\\dt` 는 표만 골라 본 목록(인자 없는 `\\d` 는 뷰·시퀀스까지 함께 나옴), `\\d 표이름` 은 그 표의 열·자료형·인덱스·제약을 보여 줍니다. `\\l` 은 데이터베이스 목록(SHOW DATABASES), `\\c 이름` 은 다른 데이터베이스로 접속 바꾸기(USE 와 비슷하지만 새로 접속함), `\\x` 는 결과를 세로로 펼치기(MariaDB 의 `\\G`)입니다. 나갈 때는 `\\q` 입니다.')
b.fill('자동 증가 기본 키 만들기',
       'MariaDB 의 `id BIGINT AUTO_INCREMENT PRIMARY KEY` 를 PostgreSQL 의 표준 문법으로 바꾼 정의를 완성하세요.',
       'SQL 표준에서 "값을 자동으로 만들어 주는 열" 을 가리키는 말입니다.',
       'CREATE TABLE orders (\n  id BIGINT GENERATED ALWAYS AS {0} PRIMARY KEY,\n  amount INT NOT NULL\n);',
       ['IDENTITY', 'AUTO_INCREMENT', 'SERIAL', 'SEQUENCE', 'ROWID'], [0],
       '`GENERATED ALWAYS AS IDENTITY` 는 표준 SQL 의 자동 증가 열입니다. 안에서는 시퀀스가 값을 냅니다. `ALWAYS` 면 id 를 직접 넣으려 할 때 오류가 나고(`OVERRIDING SYSTEM VALUE` 를 줘야 함), `BY DEFAULT` 면 직접 넣은 값을 받아 줍니다. '
       '`AUTO_INCREMENT` 는 MariaDB 문법, `SERIAL` 은 예전부터 쓰던 PostgreSQL 축약 자료형(이 자리에는 못 씀), `ROWID` 는 다른 DB 의 개념입니다.')
b.order('MariaDB 에서 PostgreSQL 로 주문 표 옮기기',
        'MariaDB 의 주문 표를 PostgreSQL 로 옮겨 앱을 바꿉니다. 옮긴 첫날 "duplicate key value violates unique constraint" 로 주문이 막히는 일이 없도록 하는 순서로 놓으세요.',
        '기존 id 를 그대로 넣으면 자동 증가에 쓰는 시퀀스는 그 사실을 모릅니다. 시험 삽입은 무엇을 확인하려는 것인지 생각해 보세요.',
        ['시퀀스 값을 옮긴 id 의 최댓값 뒤로 맞춘다(setval)',
         '앱의 접속 대상을 PostgreSQL 로 바꾼다',
         '표 정의를 바꿔 만든다(AUTO_INCREMENT 는 IDENTITY 로, 백틱 이름은 소문자로)',
         '트랜잭션 안에서 새 주문 한 건을 시험으로 넣어 새 id 가 최댓값 다음인지 보고 ROLLBACK 한다',
         '기존 행을 id 를 포함해 그대로 옮겨 넣는다'], [2, 4, 0, 3, 1],
        '표를 PostgreSQL 문법으로 만들고, 기존 행을 **id 그대로** 넣습니다. id 를 직접 넣으면 시퀀스는 1 에 머물러 있으므로, 앱이 새 주문을 넣는 순간 1, 2, 3… 이 이미 있는 id 와 부딪칩니다. 그래서 `SELECT setval(pg_get_serial_sequence(\'orders\', \'id\'), max(id)) FROM orders;` 로 시퀀스를 최댓값 뒤로 맞춥니다. '
        '맞춘 시퀀스로 새 주문 한 건을 시험 삽입해 id 가 최댓값 다음인지 확인하고 ROLLBACK 한 다음 앱을 바꿉니다(시퀀스 값은 ROLLBACK 해도 되돌아가지 않아 id 하나가 건너뛰어지지만 문제는 없습니다). (IDENTITY 가 ALWAYS 면 id 를 직접 넣을 때 `OVERRIDING SYSTEM VALUE` 가 필요합니다. 대량으로 넣은 뒤 `ANALYZE` 로 통계를 모아 두는 것도 잊지 않습니다.)')

if __name__ == '__main__':
    preview(b)
