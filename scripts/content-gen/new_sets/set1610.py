import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1610: 서브쿼리와 쿼리 변환 개념 (SQL 튜닝 단원 174, 첫 세트·퀴즈). docs/specs/spec_sql_tuning_category.md
# 수치는 etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + orders 인덱스 ix_cust(cust_id)·ix_status_created(status, created_at)·ix_amount(amount),
# customers 인덱스 ix_region_grade(region, grade) 에서 잰 값(2026-12-17). 문항의 계획 표(ix_status_created 5000)도 이 환경의 값이다:
#  c.id IN (SELECT o.cust_id FROM orders o WHERE o.status='E' AND o.amount < 100) → <subquery2> ALL distinct_key 5000 → c eq_ref, MATERIALIZED o ref (Handler 합 5106)
#  c.region='r1' AND c.id IN (SELECT o.cust_id ... o.amount < 50) → c ref 2942 → <subquery2> eq_ref distinct_key (Materialization-lookup)
#  customers c JOIN (SELECT cust_id, SUM(amount) s FROM orders GROUP BY cust_id) t ... WHERE c.region='r1' AND c.grade='G'
#   → LATERAL DERIVED, Handler 합 13735 / split_materialized=off 면 502945
#  스칼라 서브쿼리 (SELECT COUNT(*) FROM customers c WHERE c.region = CONCAT('r', ASCII(o.status) % 17) AND c.grade='G'), o.status IN ('D','E') 2만5천 행
#   → Subquery_cache_hit 24998, miss 2, Handler 합 26968 / subquery_cache=off 면 24575002
#   같은 꼴로 o.amount 를 참조하면 miss 200 뒤 캐시를 그만 씀(hit 0)
# 데이터베이스 분야 522·657·737(NOT IN 과 NULL, 스칼라 서브쿼리 문법)과 겹치지 않게 옵티마이저가 서브쿼리를 바꾸는 방식과 비용만 다룬다.

b = SetBuilder(1610, '서브쿼리와 쿼리 변환: 세미조인 구체화, 파생 표를 고객마다 나눠 계산(LATERAL DERIVED), 스칼라 서브쿼리 캐시, Oracle 힌트와 대응',
               '옵티마이저는 쓴 그대로 실행하지 않습니다. IN 서브쿼리는 세미조인으로 바꿔 한 번만 계산해 두고(구체화), GROUP BY 파생 표는 바깥 조건에 맞는 그룹만 계산하고(LATERAL DERIVED), '
               '행마다 도는 스칼라 서브쿼리는 같은 입력의 결과를 캐시합니다. 계획에 이 변환이 어떻게 보이는지, 언제 안 되는지, Oracle 의 UNNEST·MERGE·PUSH_PRED 와 무엇이 대응하는지 정리합니다.',
               'linux-db', 'SQL 튜닝', 174, 10, '🔄',
               [{"title": "세미조인 서브쿼리 최적화", "url": "https://mariadb.com/kb/en/semi-join-subquery-optimizations/"},
                {"title": "Split Materialized 최적화(LATERAL DERIVED)", "url": "https://mariadb.com/kb/en/lateral-derived-optimization/"},
                {"title": "서브쿼리 캐시", "url": "https://mariadb.com/kb/en/subquery-cache/"}], 1610)
b.use_case = '서브쿼리가 들어간 쿼리의 계획에서 MATERIALIZED·LATERAL DERIVED·DEPENDENT SUBQUERY 를 보고 옵티마이저가 무엇을 바꿨는지, 손으로 고쳐야 하는지 판단할 때'

b.choice('<subquery2> 는 무엇인가',
         '쿼리 `SELECT COUNT(*) FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = \'E\' AND o.amount < 100)` 의 계획입니다.\n\n'
         '```\nselect_type   table        type    key                 rows\nPRIMARY       <subquery2>  ALL     NULL                5000\nPRIMARY       c            eq_ref  PRIMARY             1\nMATERIALIZED  o            ref     ix_status_created   5000\n```\n\n이 계획의 실행 방식으로 맞는 것은?',
         'MATERIALIZED 는 한 번만 계산해 임시 표로 만든다는 뜻입니다. 그다음 줄 순서(첫 줄이 드라이빙)를 보세요.',
         ['customers 5만 행을 하나씩 읽고, 행마다 서브쿼리를 다시 실행해 cust_id 가 있는지 본다',
          '서브쿼리를 한 번 돌려 중복 없는 임시 표로 만들고, 그 표를 읽으며 c 를 PK 로 찾는다',
          'orders 와 customers 를 먼저 조인한 뒤 결과에서 중복된 고객을 지운다',
          '서브쿼리 결과를 IN 목록 상수로 바꿔 c 를 range 로 한 번에 읽는다'],
         1,
         'IN 서브쿼리가 세미조인으로 바뀌고 Materialization 전략이 골라졌습니다. o 를 한 번만 읽어(MATERIALIZED) cust_id 를 중복 없는 키(distinct_key)를 가진 임시 표 `<subquery2>` 에 담고, 그 표를 드라이빙으로 읽으며 c 를 eq_ref 로 찾습니다(Materialization-scan). Handler 합은 5106 이었습니다. '
         '반대로 c 쪽 조건이 강하면(`c.region = \'r1\'` 추가) c 를 먼저 읽고 `<subquery2>` 를 `eq_ref distinct_key` 로 찾는 Materialization-lookup 이 됩니다. 행마다 서브쿼리를 다시 실행하는 것은 DEPENDENT SUBQUERY 로 표시되며 세미조인이 막혔을 때의 모습입니다. Oracle 에서는 이런 변환을 서브쿼리 Unnesting 이라 하고 `UNNEST`/`NO_UNNEST` 힌트로 조절합니다.')

b.choice('GROUP BY 파생 표를 고객 981명 몫만 계산했다',
         '```sql\nSELECT c.id, t.s FROM customers c\nJOIN (SELECT cust_id, SUM(amount) s FROM orders GROUP BY cust_id) t ON t.cust_id = c.id\nWHERE c.region = \'r1\' AND c.grade = \'G\';\n```\n\n'
         '계획에 `LATERAL DERIVED  orders  ref  ix_cust` 가 나오고 Handler 합은 13735 였습니다. `optimizer_switch=\'split_materialized=off\'` 로 끄면 502945 였습니다. 무엇이 달라졌나요?',
         '파생 표는 원래 50만 행 전체를 GROUP BY 해 5만 그룹을 만든 뒤 조인합니다. 바깥에서 필요한 그룹은 몇 개입니까?',
         ['꺼진 쪽은 파생 표를 디스크에 쓰고, 켜진 쪽은 메모리에만 만들어 읽기 수가 적게 세어졌다',
          '켜진 쪽은 고객마다 그 고객 주문만 모아 합했고, 꺼진 쪽은 5만 고객을 다 집계했다',
          '켜진 쪽은 SUM 을 인덱스에 미리 저장된 값으로 읽어 orders 를 읽지 않았다',
          '꺼진 쪽은 GROUP BY 를 두 번 실행했기 때문에 읽기 수가 정확히 두 배가 되었다'],
         1,
         'MariaDB 의 Split Materialized(계획에는 LATERAL DERIVED) 최적화는 바깥 조인 조건 `t.cust_id = c.id` 를 파생 표 안으로 밀어 넣어, c 에서 나온 고객(981명)마다 `WHERE cust_id = ?` 로 그 고객의 주문만 ix_cust 로 읽어 집계합니다. '
         '끄면 orders 50만 행을 모두 읽어 5만 그룹을 만든 뒤 981개만 씁니다. Oracle 의 조인 조건 Pushdown(`PUSH_PRED`)과 비슷합니다. 파생 표 안에 cust_id 인덱스가 있어야 효과가 있고, 바깥에서 고르는 그룹이 많으면 옵티마이저가 쓰지 않습니다.')

b.choice('스칼라 서브쿼리 캐시가 듣는 경우',
         '주문마다 도는 스칼라 서브쿼리 두 개를 비교했습니다. 두 쿼리 모두 서브쿼리는 `customers` 를 인덱스로 세는 같은 꼴이고, 바깥에서 참조하는 열만 다릅니다.\n\n'
         '(가) `(SELECT COUNT(*) FROM customers c WHERE c.region = CONCAT(\'r\', ASCII(o.status) % 17) AND c.grade = \'G\')`, 바깥 o 는 status IN (\'D\',\'E\') 2만5천 행 → Subquery_cache_hit 24998, miss 2, Handler 합 26968\n'
         '(나) 같은 꼴인데 `o.amount % 17` 을 참조, 바깥 o 는 status=\'E\' 5000 행 → hit 0, miss 200, Handler 합 4912260\n\n(나)에서 캐시가 듣지 않은 까닭은?',
         '캐시의 키는 서브쿼리가 참조하는 바깥 열의 값입니다. 식의 결과(% 17)가 아닙니다. 바깥 열의 서로 다른 값이 몇 개인지 보세요.',
         ['서브쿼리 안에 COUNT(*) 같은 집계가 있으면 결과가 바뀔 수 있어 캐시하지 않는다',
          '키가 o.amount 값이라 값마다 달라 계속 빗나갔고, 적중이 없자 캐시를 그만 썼다',
          '캐시는 바깥 행이 1만 행을 넘을 때만 켜지므로 5000행인 (나)는 대상이 아니었다',
          'CONCAT 이 들어간 조건은 결정적이지 않은 함수로 보아 캐시하지 않는다'],
         1,
         'MariaDB 의 서브쿼리 캐시는 "서브쿼리가 참조하는 바깥 열 값 → 결과"를 기억합니다. (가)는 o.status 값이 2개뿐이라 2번만 계산하고 나머지 24998 번은 캐시에서 꺼냈습니다(끄면 Handler 합 2457만). '
         '(나)는 `o.amount % 17` 이 17가지뿐이어도 캐시 키는 o.amount 값 자체라 거의 모든 행이 빗나갑니다. MariaDB 는 처음 몇백 번의 적중률이 낮으면 캐시를 그만 씁니다(miss 200, hit 0). '
         '이럴 때는 `o.amount % 17` 을 먼저 계산한 파생 표와 조인하거나, 17가지 결과를 미리 집계해 조인하는 식으로 고칩니다. Oracle 의 스칼라 서브쿼리 캐싱도 입력값 기준이라 같은 요령이 통합니다.')

b.choice('UPDATE 의 IN 서브쿼리 (MariaDB 10.6)',
         '`SELECT ... FROM orders WHERE cust_id IN (SELECT id FROM customers WHERE region = \'r1\' AND grade = \'G\')` 는 세미조인으로 바뀌어 빠릅니다. 같은 조건의 `UPDATE orders SET ... WHERE cust_id IN (같은 서브쿼리)` 는 MariaDB 10.6 에서 어떻게 실행되나요?',
         '10.6 에서 세미조인 변환은 SELECT(와 여러 표 UPDATE·DELETE 의 JOIN)에만 적용됩니다. 한 표 UPDATE·DELETE 는 어떻게 될까요?',
         ['UPDATE 도 SELECT 와 똑같이 세미조인으로 바뀌어 customers 981명부터 읽는다',
          'orders 를 모두 읽으며 행마다 서브쿼리를 실행해 그 고객인지 확인한다',
          'UPDATE 는 서브쿼리를 먼저 실행해 고객 id 를 IN 상수 목록으로 바꾼 뒤 range 로 읽는다',
          '서브쿼리가 있는 UPDATE 는 문법 오류가 나므로 반드시 JOIN 으로 써야 한다'],
         1,
         'MariaDB 10.6 은 한 표 UPDATE·DELETE 의 IN 서브쿼리를 세미조인으로 바꾸지 않아, 계획이 `orders index/ALL 50만` + `DEPENDENT SUBQUERY customers unique_subquery` 가 됩니다. 행마다 고객을 PK 로 확인하므로 50만 번 찾습니다. '
         '여러 표 UPDATE(`UPDATE customers c JOIN orders o ON ... SET o.... WHERE c.region ...`)로 바꾸면 SELECT 처럼 customers 부터 읽고 orders 를 ix_cust 로 찾습니다. 한 표 UPDATE·DELETE 의 세미조인은 MariaDB 11.1 에 들어왔습니다. 버전마다 다르니 DML 은 반드시 `EXPLAIN UPDATE` 로 계획을 확인합니다.')

b.fill('Oracle 변환 힌트와 MariaDB 스위치',
       'Oracle 에서 쿼리 변환을 막는 힌트를 MariaDB 10.6 의 `optimizer_switch` 항목으로 옮깁니다. 빈칸을 채우세요.',
       'MariaDB 는 변환마다 optimizer_switch 의 on/off 항목이 있습니다. IN 서브쿼리를 조인처럼 바꾸는 것과, 파생 표(인라인 뷰)를 바깥 쿼리에 합치는 것의 이름입니다.',
       "-- Oracle /*+ NO_UNNEST */  (서브쿼리를 풀지 않는다)\nSET STATEMENT optimizer_switch='{0}=off' FOR SELECT ...;\n"
       "-- Oracle /*+ NO_MERGE */   (인라인 뷰를 합치지 않는다)\nSET STATEMENT optimizer_switch='{1}=off' FOR SELECT ...;",
       ['semijoin', 'subquery_cache', 'in_to_exists', 'derived_merge', 'split_materialized', 'derived_with_keys'], [0, 3],
       'IN·EXISTS 서브쿼리를 세미조인으로 바꾸는 것이 `semijoin`(Oracle 의 Unnesting)이고, FROM 절 파생 표·뷰를 바깥 쿼리에 합치는 것이 `derived_merge`(Oracle 의 View Merging)입니다. '
       '`split_materialized` 는 앞 문항의 LATERAL DERIVED(조건 밀어 넣기, Oracle 의 PUSH_PRED 에 가까움), `subquery_cache` 는 스칼라 서브쿼리 캐시, `in_to_exists` 는 세미조인이 안 될 때 IN 을 행마다 도는 EXISTS 로 바꾸는 전략입니다. 운영에서는 서버 전체가 아니라 `SET STATEMENT` 로 문장 하나에만 끕니다.')

b.order('Materialization-scan 세미조인의 흐름',
        '`SELECT COUNT(*) FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = \'E\' AND o.amount < 100)` 가 첫 문항의 계획(<subquery2> → c)으로 실행됩니다. 처리 순서대로 놓으세요.',
        '서브쿼리는 한 번만 실행됩니다. 임시 표에는 중복을 막는 키가 있습니다.',
        ['임시 표를 처음부터 읽으며 cust_id 마다 c 를 PK(eq_ref)로 찾는다', 'ix_status_created 로 status=\'E\' 인 주문을 읽어 amount < 100 을 거른다',
         '찾은 고객을 센다(서브쿼리는 다시 실행하지 않는다)', '걸러진 cust_id 를 중복 없는 키(distinct_key)를 가진 임시 표에 넣는다'],
        [1, 3, 0, 2],
        '구체화(Materialization)는 서브쿼리를 한 번 실행해 결과를 중복 없는 임시 표로 만든 뒤, 그 표를 조인의 한 표처럼 씁니다. 중복이 키로 제거되므로 IN 의 뜻(고객마다 한 번)이 지켜집니다. '
        '세미조인 전략에는 이 밖에 FirstMatch(바깥 행마다 첫 짝을 찾으면 멈춤), LooseScan(서브쿼리 표의 인덱스에서 값마다 첫 항목만 읽음), DuplicateWeedout(조인한 뒤 중복 제거)이 있고, 옵티마이저가 비용으로 고릅니다.')

if __name__ == '__main__':
    preview(b)
