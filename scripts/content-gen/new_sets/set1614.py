import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1614: 파티션과 대용량 처리 개념 (SQL 튜닝 단원 176, 첫 세트·퀴즈). docs/specs/spec_sql_tuning_category.md
# 수치는 etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 의 orders 를 월별 RANGE COLUMNS(created_at) 파티션 13개(p01~p12, pmax)로 복사한
# orders_p(PRIMARY KEY (id, created_at), KEY ix_cust (cust_id)) 에서 잰 값(2026-12-17):
#  WHERE id = 12345 → EXPLAIN PARTITIONS partitions 13개 전부, ref PRIMARY, rows 13, Handler 합 14
#  WHERE cust_id = 7 → 13개 파티션, ref ix_cust, Handler 합 23
#  WHERE DATE(created_at) BETWEEN '2026-12-01' AND '2026-12-31' → 13개 전부, ALL 500001(가지치기 안 됨) / created_at >= '2026-12-01' AND < '2027-01-01' → p12 하나, 26926
#  월·상태별 집계(GROUP BY DATE_FORMAT(created_at,'%Y-%m'), status) → Handler 합 1000122, 60행 / 요약 표(PK ym, status)에서 읽으면 61
# 데이터베이스 분야 961(월 파티션 만들기·DROP PARTITION·MAXVALUE 나누기)·1057(가공한 조건을 범위로 바꿔 한 달만 읽기)·561(배치 삭제)과 겹치지 않게
# 파티션 키가 없는 조회의 비용, 로컬 인덱스와 유일 키 제약(Oracle 글로벌 인덱스와 차이), 대량 적재·요약 표를 다룬다.

b = SetBuilder(1614, '파티션과 대용량 처리: 파티션 키 없는 조회, 로컬 인덱스와 유일 키, 대량 적재, 요약 표',
               '파티션은 "조건에 파티션 키가 있을 때" 읽을 범위를 줄여 주지만, 키가 없는 조회는 오히려 파티션 수만큼 인덱스를 찾아야 합니다. '
               'MariaDB 의 인덱스는 모두 파티션마다 따로 만드는 로컬 인덱스라, 파티션 키가 들어가지 않은 유일 키는 만들 수 없습니다. 큰 표에 한 달치를 넣는 방법과, 매번 수십만 행을 다시 세는 집계를 요약 표로 바꾸는 방법까지 정리합니다.',
               'linux-db', 'SQL 튜닝', 176, 10, '🧱',
               [{"title": "파티션 가지치기", "url": "https://mariadb.com/kb/en/partition-pruning-and-selection/"},
                {"title": "파티션 제약", "url": "https://mariadb.com/kb/en/partitioning-limitations/"},
                {"title": "EXCHANGE PARTITION", "url": "https://mariadb.com/kb/en/alter-table/#exchange-partition"}], 1614)
b.use_case = '큰 표를 파티션으로 나눌지, 나눈 표의 조회·적재·집계를 어떻게 할지 정할 때'

b.choice('id 로 한 건 찾는데 13번 찾았다',
         '월별 파티션 13개로 나눈 `orders_p` 의 기본 키는 `(id, created_at)` 입니다. `SELECT * FROM orders_p WHERE id = 12345` 의 `EXPLAIN PARTITIONS` 는 partitions 칸에 13개가 모두 나오고 rows 는 13, Handler 합은 14 였습니다. 까닭은?',
         '파티션을 고르는 기준은 created_at 입니다. id 만으로 이 행이 몇 월 파티션에 있는지 알 수 있을까요?',
         ['기본 키가 (id, created_at) 라서 id 만으로는 키를 쓸 수 없어 각 파티션을 처음부터 읽었다',
          '조건에 파티션 키가 없어 어느 파티션인지 몰라, 파티션마다 기본 키 인덱스를 한 번씩 찾았다',
          'MariaDB 는 파티션 표의 기본 키를 하나로 합쳐 두지만 통계가 파티션별이라 13으로 보였다',
          'id 가 12345 인 행이 실제로 13개 파티션에 하나씩 들어 있었다'],
         1,
         '가지치기는 조건에 파티션 키(created_at)가 있을 때만 됩니다. id 만 주면 어느 달인지 알 수 없어 13개 파티션 각각의 기본 키 B-트리를 한 번씩 찾아 내려갑니다(type 은 ref, 파티션마다 한 번). 파티션이 많을수록 이런 조회가 느려집니다. '
         '그래서 파티션 키는 "대부분의 조회와 삭제가 그 키로 범위를 정하는" 열로 고르고, id 로만 찾는 화면이 많다면 id → created_at 을 알 수 있게(예: id 에 날짜를 넣거나 조회 표를 두거나) 설계합니다.')

b.choice('이메일을 유일하게 하려는데',
         '회원 표를 가입 월 기준 RANGE 파티션으로 나눴습니다(기본 키는 `(id, joined_at)`). 그 뒤 `ALTER TABLE members ADD UNIQUE KEY uk_email (email)` 을 실행하자 "A UNIQUE INDEX must include all columns in the table\'s partitioning function" 오류가 났습니다. Oracle 과 비교한 설명으로 맞는 것은?',
         'MariaDB 의 파티션 표 인덱스는 파티션마다 따로 있습니다. 다른 파티션에 같은 email 이 있는지 한 인덱스로 확인할 수 있을까요?',
         ['MariaDB 도 Oracle 처럼 표 전체에 걸친 글로벌 인덱스를 만들 수 있지만, UNIQUE 만 이름을 달리 써야 한다',
          'MariaDB 는 로컬 인덱스뿐이라 파티션 키 없는 유일 키를 못 지키고, Oracle 은 글로벌 인덱스로 된다',
          '두 DB 모두 파티션 표에는 유일 키를 만들 수 없어 앱에서 중복을 막아야 한다',
          'email 이 VARCHAR 라서 파티션 함수에 넣을 수 없기 때문이고, CHAR 로 바꾸면 된다'],
         1,
         'MariaDB(InnoDB)의 파티션 표는 파티션마다 독립된 표처럼 인덱스를 따로 가집니다(로컬 인덱스). 유일 키에 파티션 키가 없으면 다른 파티션의 같은 값을 확인할 방법이 없어 만들 수 없습니다. 그래서 기본 키도 `(id, created_at)` 처럼 파티션 키를 넣어야 했습니다. '
         'Oracle 은 표 전체를 하나로 덮는 글로벌 인덱스로 유일성을 지킬 수 있습니다(대신 파티션을 지우면 글로벌 인덱스 정리가 필요). MariaDB 에서는 이메일만 담은 별도 표에 UNIQUE 를 두는 식으로 해결합니다.')

b.choice('DATE() 로 감싼 범위',
         '같은 파티션 표에서 12월 합계를 구합니다. 두 조건은 같은 행을 고릅니다.\n\n'
         '- (가) `WHERE DATE(created_at) BETWEEN \'2026-12-01\' AND \'2026-12-31\'` → partitions 13개 전부, ALL 500001\n'
         '- (나) `WHERE created_at >= \'2026-12-01\' AND created_at < \'2027-01-01\'` → partitions p12 하나, Handler 합 26926\n\n(가)가 모든 파티션을 읽은 까닭은?',
         '파티션 경계는 created_at 값 자체로 정해져 있습니다. 옵티마이저가 DATE(created_at) 의 범위를 created_at 의 범위로 바꿔 생각해 줄까요?',
         ['BETWEEN 은 끝값을 포함해서 1월 1일 0시 행이 있을 수 있어 pmax 까지 봐야 하기 때문이다',
          '파티션 키를 함수로 감싸면 어느 파티션 범위인지 계산하지 못해 가지치기를 못 했다',
          'DATE() 는 시간대에 따라 값이 달라지는 함수라 MariaDB 가 결과를 캐시하지 않기 때문이다',
          '(가)는 문자열 비교로 바뀌어 형 변환 때문에 인덱스와 파티션을 모두 못 썼다'],
         1,
         '파티션 가지치기는 인덱스 범위와 같은 원리로, 조건이 파티션 키 열 자체의 범위일 때 됩니다. `DATE(created_at)` 처럼 감싸면 각 파티션의 경계와 비교할 수 없어 13개를 다 읽습니다. '
         '그래서 날짜 조건은 `>= 시작 AND < 다음 날(또는 다음 달)` 의 반열린 범위로 씁니다(23:59:59 같은 끝값 문제도 없음). 인덱스 열을 함수로 감싸면 인덱스를 못 쓰는 것과 같은 규칙이 파티션에도 그대로 적용됩니다.')

b.choice('한 달치 50만 행을 큰 표에 넣는 방법',
         '월별 파티션 표에 다음 달 데이터 50만 행을 넣어야 합니다. 서비스가 그 표를 계속 읽고 씁니다. 가장 부담이 적은 방법은?',
         '한 문장으로 50만 행을 넣는 INSERT ... SELECT 는 하나의 큰 트랜잭션입니다. 파티션은 통째로 바꿔 끼울 수 있습니다.',
         ['INSERT ... SELECT 한 문장으로 넣는다. 한 번에 끝나므로 가장 빠르고 잠금도 짧다',
          '같은 구조의 빈 표에 적재·검증하고 EXCHANGE PARTITION 으로 맞바꾼다',
          '파티션을 모두 없애고(REMOVE PARTITIONING) 넣은 다음 다시 파티션을 만든다',
          'autocommit 을 끄고 한 행씩 INSERT 한 뒤 마지막에 한 번 COMMIT 한다'],
         1,
         '`ALTER TABLE 큰표 EXCHANGE PARTITION p WITH TABLE 적재표` 는 데이터를 복사하지 않고 두 표의 저장 공간(테이블스페이스)을 맞바꾸므로, 적재는 서비스와 떨어진 표에서 하고 큰 표에는 순간만 메타데이터 잠금이 걸립니다. 두 표의 열·인덱스 정의가 같아야 합니다. '
         '50만 행 INSERT ... SELECT 는 언두 로그가 크게 쌓이고 오래 걸리며 실패하면 되돌리는 데도 시간이 듭니다. 한 행씩 넣고 마지막에 커밋하는 것도 같은 큰 트랜잭션입니다. Oracle 도 같은 이름(EXCHANGE PARTITION)으로 이 방법을 씁니다.')

b.fill('파티션 하나만 골라 읽기',
       '12월 파티션의 행만 세고, 그 파티션에 실제로 무엇이 있는지 확인합니다. 빈칸을 채우세요.',
       'FROM 의 표 이름 뒤에 파티션 이름을 직접 적는 구문과, 파티션별 정보를 담은 information_schema 표입니다.',
       "SELECT COUNT(*) FROM orders_p {0} (p12);\n"
       "SELECT PARTITION_NAME, TABLE_ROWS FROM information_schema.{1}\nWHERE TABLE_SCHEMA = 'shop' AND TABLE_NAME = 'orders_p';",
       ['PARTITION', 'USE PARTITION', 'SUBPARTITION', 'PARTITIONS', 'TABLES', 'STATISTICS'], [0, 3],
       '`FROM 표 PARTITION (p12)` 는 그 파티션만 읽는 명시적 파티션 선택입니다(조건과 관계없이 그 파티션만). `information_schema.PARTITIONS` 는 파티션마다 이름·경계·행 수(TABLE_ROWS 는 통계 추정치)를 보여 줍니다. '
       '정확한 행 수가 필요하면 PARTITION 절로 COUNT 를 셉니다. Oracle 에서는 `FROM orders_p PARTITION (p12)` 로 같은 일을 하고, 파티션 정보는 USER_TAB_PARTITIONS 뷰에 있습니다.')

b.order('대시보드 집계를 요약 표로 바꾸는 순서',
        '대시보드가 1분마다 `orders` 50만 행을 월·상태별로 다시 집계합니다(Handler 합 약 100만). 같은 결과를 요약 표에서 읽도록 바꿉니다. 순서대로 놓으세요.',
        '요약 표는 먼저 만들고 채워야 읽을 수 있고, 처음 채운 뒤에는 새로 생긴 주문만 더해 갱신합니다.',
        ['대시보드 쿼리를 요약 표 SELECT 로 바꾼다', '요약 표 sales_month(ym, status, cnt, total, PRIMARY KEY (ym, status))를 만든다',
         '밤마다 어제 주문만 집계해 INSERT ... ON DUPLICATE KEY UPDATE 로 더한다', 'INSERT ... SELECT ... GROUP BY 로 지금까지의 주문을 한 번 채운다'],
        [1, 3, 0, 2],
        '집계 결과를 미리 저장한 요약 표(Oracle 에서는 머티리얼라이즈드 뷰로 자동화할 수 있음)를 만들고, 한 번 전체를 채운 뒤 대시보드가 그 표를 읽게 바꿉니다. 이 예에서는 60행만 읽게 됩니다. '
        '이후에는 새 주문만 집계해 `ON DUPLICATE KEY UPDATE cnt = cnt + VALUES(cnt), total = total + VALUES(total)` 로 더합니다. 요약 표는 갱신 주기만큼 늦으므로, 화면이 그 늦음을 받아들일 수 있는지가 먼저입니다. 지난 주문의 상태가 바뀌는 업무라면 갱신 방식을 따로 정해야 합니다.')

if __name__ == '__main__':
    preview(b)
