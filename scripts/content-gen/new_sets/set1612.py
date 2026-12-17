import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1612: 소트·그룹·페이징 개념 (SQL 튜닝 단원 175, 첫 세트·퀴즈). docs/specs/spec_sql_tuning_category.md
# 수치는 etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_status_created(status, created_at), ix_cust_created(cust_id, created_at),
# ix_region_grade(customers) 에서 잰 값(2026-12-17). status='B' 는 125001 행:
#  WHERE status='B' ORDER BY amount DESC, id LIMIT 10     → Handler 합 125002, ANALYZE r_used_priority_queue true, Sort_priority_queue_sorts 1, Sort_merge_passes 0
#  같은 쿼리 LIMIT 100000                                 → 125002, r_used_priority_queue false, r_buffer_size 2047Kb, Sort_merge_passes 1
#  WHERE status='B' ORDER BY created_at DESC LIMIT 20     → Extra "Using where; Using index"(filesort 없음), Handler 합 20, Sort_rows 0
#  WHERE status='B' ORDER BY amount DESC LIMIT 20         → "Using index condition; Using filesort", 125002
#  (status, amount) 인덱스: ORDER BY amount DESC, id DESC LIMIT 10 → filesort 없음, Handler 합 10 / amount DESC, id → Using filesort, 125002
#  SELECT amount % 10 AS k, COUNT(*) FROM orders GROUP BY k → "Using temporary; Using filesort" / ORDER BY NULL 를 붙이면 "Using temporary"
#  고객별 최근 3건(ROW_NUMBER() OVER (PARTITION BY cust_id ...))을 파생 표로 만들고 바깥에서 customers 981명과 조인 → LATERAL DERIVED o ref ix_cust_created, Handler 합 78482
# 데이터베이스 분야 773(가운데 열·ORDER BY LIMIT 진단)·768/802(sort_buffer·Sort_merge_passes)·506/657/924/926(keyset 페이징)·523(윈도 함수 문법)과 겹치지 않게
# Top-N 정렬(우선순위 큐), 부분 범위 처리, GROUP BY 의 암묵 정렬, 윈도 함수 파생 표의 LATERAL, Oracle ROWNUM 과 정렬 순서를 다룬다.

b = SetBuilder(1612, '소트·그룹·페이징: Top-N 정렬, 정렬 없이 앞 20건만 읽기, GROUP BY 의 숨은 정렬, 그룹별 상위 N, Oracle ROWNUM',
               '정렬은 읽은 행을 모두 모은 뒤에야 첫 행을 낼 수 있어 비쌉니다. 인덱스 순서대로 읽으면 정렬도 없고 LIMIT 만큼만 읽고 멈출 수 있습니다(부분 범위 처리). '
               '정렬을 피할 수 없을 때 LIMIT 이 작으면 MariaDB 는 전체를 정렬하지 않고 상위 N 개만 유지하는 우선순위 큐를 씁니다. GROUP BY 의 숨은 정렬, 그룹별 상위 N 을 윈도 함수로 구할 때의 계획, Oracle ROWNUM 의 함정까지 정리합니다.',
               'linux-db', 'SQL 튜닝', 175, 10, '🔢',
               [{"title": "filesort 와 우선순위 큐", "url": "https://mariadb.com/kb/en/filesort-with-small-limit-and-optimizer-trace/"},
                {"title": "ORDER BY 최적화", "url": "https://mariadb.com/kb/en/order-by/"},
                {"title": "윈도 함수", "url": "https://mariadb.com/kb/en/window-functions-overview/"}], 1612)
b.use_case = '목록·순위 화면의 ORDER BY ... LIMIT 쿼리가 느릴 때 정렬을 없앨 수 있는지, 없앨 수 없다면 정렬 비용을 줄일 수 있는지 판단할 때'

b.choice('정렬 없이 20건만 읽은 쿼리',
         '인덱스는 `(status, created_at)` 입니다. status=\'B\' 는 125001 행입니다.\n\n```sql\n-- (가) Extra: Using where; Using index          Handler 합 20\n'
         'SELECT id FROM orders WHERE status = \'B\' ORDER BY created_at DESC LIMIT 20;\n-- (나) Extra: Using index condition; Using filesort  Handler 합 125002\n'
         'SELECT id FROM orders WHERE status = \'B\' ORDER BY amount DESC LIMIT 20;\n```\n\n(가)가 20행만 읽고 끝난 까닭은?',
         '인덱스 안에서 status=\'B\' 구간은 created_at 순서로 정렬돼 있습니다. 그 구간을 뒤에서부터 읽으면 무엇이 먼저 나올까요?',
         ['(가)는 결과를 쿼리 캐시에서 꺼냈고 (나)는 처음 실행이라 표를 읽었다',
          '인덱스 구간이 이미 created_at 순이라 뒤에서 20개만 읽고 멈췄다',
          '(가)는 id 만 고르므로 커버링이 되었고, 커버링이면 LIMIT 만큼만 읽는다',
          'DESC 정렬은 인덱스를 거꾸로 읽어 행 수 통계만 보고 답을 만든다'],
         1,
         '(가)는 인덱스 순서가 ORDER BY 와 같아 정렬이 필요 없고(filesort 없음), 인덱스를 뒤에서부터 읽어 20개를 얻자 멈췄습니다. 이렇게 결과의 앞부분만 읽고 멈추는 것을 SQLP 에서는 **부분 범위 처리**라고 합니다(Oracle 계획의 COUNT STOPKEY, 정렬 생략은 INDEX RANGE SCAN DESCENDING). '
         '(나)는 amount 순서를 알려면 B 행을 전부 읽어 정렬해야 합니다. 커버링(Using index)은 표를 다시 읽지 않는다는 뜻일 뿐, 정렬이 필요하면 커버링이어도 다 읽습니다.')

b.choice('LIMIT 10 과 LIMIT 100000 의 정렬',
         '`SELECT id, amount FROM orders WHERE status = \'B\' ORDER BY amount DESC, id LIMIT N` 을 ANALYZE 로 실행했습니다. 둘 다 125002 행을 읽었습니다.\n\n'
         '- LIMIT 10: `r_used_priority_queue: true`, Sort_merge_passes 0\n- LIMIT 100000: `r_used_priority_queue: false`, `r_buffer_size: 2047Kb`, Sort_merge_passes 1\n\n차이를 바르게 설명한 것은?',
         '상위 10개만 필요하면 정렬 내내 무엇만 들고 있으면 될까요? 10만 개를 들고 있으려면 정렬 버퍼가 얼마나 필요할까요?',
         ['LIMIT 10 은 인덱스로 정렬을 건너뛰었고, LIMIT 100000 만 정렬했다',
          'LIMIT 10 은 상위 10개만 든 큐를 썼고, 100000 은 전부 정렬해 병합했다',
          '둘 다 전체를 정렬했지만 LIMIT 10 은 내보내는 결과가 적어서 병합할 필요가 없었다',
          'LIMIT 100000 은 결과가 크므로 정렬을 두 번(오름차순·내림차순) 했다'],
         1,
         'LIMIT 이 작으면 MariaDB 는 125001 행을 읽으면서 상위 10개만 든 우선순위 큐(힙)를 유지합니다(`Sort_priority_queue_sorts`). 메모리가 적게 들고 디스크 병합이 없습니다. 읽는 행 수는 같습니다. '
         'LIMIT 이 크면 일반 정렬을 하고, 정렬할 데이터가 `sort_buffer_size`(기본 2MB)를 넘어 나눠 정렬한 뒤 병합합니다(Sort_merge_passes 1). Oracle 은 같은 경우를 `SORT ORDER BY STOPKEY` 로 보여 줍니다.')

b.choice('GROUP BY 에 붙은 filesort',
         '`SELECT amount % 10 AS k, COUNT(*) FROM orders GROUP BY k` 의 Extra 는 `Using temporary; Using filesort` 였고, 끝에 `ORDER BY NULL` 을 붙이자 `Using temporary` 만 남았습니다. 이 동작으로 맞는 것은?',
         'GROUP BY 만 쓴 쿼리의 결과가 어떤 순서로 나오는지, MariaDB 가 그 순서를 보장하는지 생각해 보세요.',
         ['GROUP BY 는 항상 정렬로만 그룹을 만들 수 있어서 ORDER BY NULL 은 아무 효과가 없다',
          'GROUP BY 결과를 그룹 순으로 정렬해 주므로, 필요 없으면 ORDER BY NULL 로 뺀다',
          'ORDER BY NULL 은 NULL 그룹을 맨 앞에 두라는 뜻이라 정렬 방법이 바뀌었을 뿐이다',
          'filesort 는 임시 표를 디스크에 쓴다는 뜻이고 ORDER BY NULL 은 메모리에 쓰게 한다'],
         1,
         'MariaDB 는 GROUP BY 에 ORDER BY 가 없어도 결과를 그룹 열 순서로 정렬해 돌려줍니다(MySQL 8.0 은 이 암묵 정렬을 없앴습니다). 임시 표로 그룹을 만든 뒤 한 번 더 정렬하는 셈이라, 화면에서 순서가 필요 없으면 `ORDER BY NULL` 로 정렬을 뺍니다. '
         'filesort 는 디스크를 쓴다는 뜻이 아니라 "인덱스 순서가 아닌 별도 정렬"이라는 뜻입니다. Oracle 도 10g 부터 GROUP BY 에 HASH GROUP BY 를 써서 정렬을 보장하지 않으므로, 순서가 필요하면 ORDER BY 를 꼭 써야 합니다.')

b.choice('Oracle ROWNUM 으로 최근 10건',
         'Oracle 에서 최근 주문 10건을 뽑으려고 아래 (가)를 썼더니 결과가 최근 10건이 아니었습니다. 바르게 고친 것은?\n\n'
         '```sql\n-- (가)\nSELECT * FROM orders WHERE ROWNUM <= 10 ORDER BY created_at DESC;\n```',
         'ROWNUM 은 WHERE 를 통과하는 순간 행에 붙는 번호이고, ORDER BY 는 그 뒤에 적용됩니다.',
         ['SELECT * FROM orders WHERE ROWNUM <= 10 ORDER BY created_at DESC NULLS LAST, id DESC',
          'SELECT * FROM (SELECT * FROM orders ORDER BY created_at DESC) WHERE ROWNUM <= 10',
          'SELECT * FROM orders WHERE ROWNUM BETWEEN 1 AND 10 ORDER BY created_at DESC, id DESC',
          'SELECT * FROM orders ORDER BY created_at DESC, ROWNUM WHERE ROWNUM <= 10'],
         1,
         '(가)는 아무 순서로 읽은 처음 10행에 번호를 붙여 거른 뒤 그 10행만 정렬합니다. 정렬을 먼저 하는 인라인 뷰 안에 ORDER BY 를 두고 바깥에서 ROWNUM 으로 잘라야 합니다. 인덱스 `(created_at)` 이 있으면 Oracle 은 이를 INDEX FULL SCAN DESCENDING + COUNT STOPKEY 로 10건만 읽습니다(부분 범위 처리). '
         '12c 부터는 `ORDER BY created_at DESC FETCH FIRST 10 ROWS ONLY` 로 쓸 수 있고, MariaDB 의 `ORDER BY ... LIMIT 10` 은 처음부터 정렬 뒤에 자르므로 이 함정이 없습니다.')

b.fill('그룹별 최근 N 건',
       '고객별 최근 주문 3건을 윈도 함수로 구합니다. 빈칸을 채우세요.',
       '그룹마다 번호를 1부터 다시 매기는 함수와, 그룹을 나누는 절입니다.',
       "SELECT t.cust_id, t.id, t.created_at\nFROM (SELECT o.cust_id, o.id, o.created_at,\n             {0}() OVER ({1} o.cust_id ORDER BY o.created_at DESC, o.id DESC) AS rn\n      FROM orders o) t\n"
       "JOIN customers c ON c.id = t.cust_id\nWHERE c.region = 'r1' AND c.grade = 'G' AND t.rn <= 3;",
       ['ROW_NUMBER', 'RANK', 'COUNT', 'PARTITION BY', 'GROUP BY', 'ORDER BY'], [0, 3],
       '`ROW_NUMBER() OVER (PARTITION BY cust_id ORDER BY ...)` 는 고객마다 1, 2, 3… 을 매기고 바깥에서 `rn <= 3` 으로 거릅니다. RANK 는 동점이면 같은 번호라 3건이 넘을 수 있습니다. '
       '이 쿼리는 파생 표가 주문 50만 건 전부에 번호를 매기는 것처럼 보이지만, MariaDB 10.6 은 고객 조인 조건을 파생 표 안으로 밀어 넣어(계획의 LATERAL DERIVED) 981명의 주문만 `(cust_id, created_at)` 인덱스로 읽었습니다(Handler 합 78482). 서브쿼리 단원에서 본 split materialized 가 윈도 함수 파생 표에도 적용된 것입니다.')

b.order('LIMIT 10 정렬(우선순위 큐)의 흐름',
        '`SELECT id, amount FROM orders WHERE status = \'B\' ORDER BY amount DESC, id LIMIT 10` 이 우선순위 큐로 정렬됩니다(r_used_priority_queue: true). 처리 순서대로 놓으세요.',
        '큐에는 언제나 지금까지 본 행 가운데 상위 10개만 남습니다. 결과는 모든 행을 다 본 뒤에야 확정됩니다.',
        ['큐의 10개를 amount 내림차순으로 정리해 결과로 보낸다', 'ix_status_created 로 status=\'B\' 행을 하나씩 읽는다',
         '읽은 행을 큐에 넣고, 큐가 10개를 넘으면 가장 작은 행을 버린다', 'B 구간 125001 행을 다 읽을 때까지 되풀이한다'],
        [1, 2, 3, 0],
        '우선순위 큐(힙)는 상위 10개만 들고 있다가 더 큰 값이 오면 가장 작은 것과 바꿉니다. 125001 행을 모두 읽어야 하는 것은 일반 정렬과 같지만, 메모리에 10개만 두므로 정렬 버퍼가 넘칠 일이 없고 비교도 적습니다. '
        '읽는 행 수까지 줄이려면 정렬 순서와 같은 인덱스로 부분 범위 처리를 해야 합니다. `(status, amount)` 인덱스를 만들고 `ORDER BY amount DESC, id DESC` 로 방향을 맞추면 인덱스를 뒤에서 읽어 10행에서 멈춥니다(Handler 합 10). `amount DESC, id` 처럼 방향이 섞이면 같은 인덱스로도 filesort 가 남아 125002 행을 읽었습니다. MariaDB 10.6 에는 내림차순 인덱스가 없어(10.8 부터) 섞인 방향을 인덱스로 맞출 수 없습니다.')

if __name__ == '__main__':
    preview(b)
