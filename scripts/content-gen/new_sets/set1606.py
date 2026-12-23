import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select
# 세트 1606: 인덱스를 새로 만들지 않고 읽는 양 줄이기 (SQL 튜닝 단원 172, 1605 뒤). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_status_created(status, created_at) 하나, status 에 CHECK (A~E). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 status BETWEEN 'B' AND 'D' AND created_at >= '2026-12-10' → Handler 합 73552 / IN ('B','C','D') → 5542 (결과 5539). 한도 10000
#  2 created_at BETWEEN '2026-12-18' AND '2026-12-19' → type=index, 500001 / status IN (A~E) 를 붙이면 range, 1421 (결과 1416). 한도 5000
#  3 status='D' AND MINUTE(created_at)=0: ICP 켬 Handler_read_next 318 (icp_attempts 20000, match 318) / 끔 20000. 채점이 그 자리에서 다시 잰다
# 1605 퀴즈의 예시(BETWEEN 'C'~'E', created_at >= 12-15, HOUR=3)와 값이 다르다(퀴즈 숫자를 옮겨 적어 통과하지 않게).

BASE = (SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); "
        "ALTER TABLE orders ADD CONSTRAINT ck_status CHECK (status IN ('A', 'B', 'C', 'D', 'E')); " + ANALYZED('orders', 'customers'))
Q1 = "SELECT COUNT(*) FROM orders WHERE status BETWEEN 'B' AND 'D' AND created_at >= '2026-12-10'"
Q2 = "SELECT COUNT(*) FROM orders WHERE created_at BETWEEN '2026-12-18' AND '2026-12-19'"
Q3 = "SELECT COUNT(memo) FROM orders WHERE status = 'D' AND MINUTE(created_at) = 0"
NEXT = ("mariadb -N shop -e \"FLUSH STATUS; {pre}" + Q3 + "; SELECT VARIABLE_VALUE FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME = 'HANDLER_READ_NEXT'\" 2>/dev/null | tail -1")
NEXT_ON = NEXT.format(pre='')
NEXT_OFF = NEXT.format(pre="SET STATEMENT optimizer_switch='index_condition_pushdown=off' FOR ")


def kv_is(path, key, shell_val):
    return f"v=\"$({shell_val})\"; [ -n \"$v\" ] && awk -v k='{key}' -v v=\"$v\" '$1==k {{n++; x=$2}} END {{exit !(n==1 && x+0==v+0)}}' {path} 2>/dev/null"


b = SetBuilder(1606, '인덱스는 그대로, 조건만 바꿔 덜 읽기: BETWEEN 을 IN 으로, 선두 열 값 붙이기, ICP 효과 재기',
               '결합 인덱스 (status, created_at) 하나만 있는 주문 50만 건 표에서, 인덱스를 새로 만들지 않고 쿼리 조건만 바꿔 읽는 양을 줄입니다. '
               '앞 열의 범위를 IN 목록으로 바꾸고, 선두 열 조건이 없는 쿼리에 선두 열의 모든 값을 붙여 스킵 스캔을 흉내 내고, ICP 를 켜고 끌 때 표를 다시 읽는 횟수가 얼마나 다른지 세션 카운터로 잽니다.',
               'linux-db', 'SQL 튜닝', 172, 20, '🎯',
               [{"title": "범위 최적화", "url": "https://mariadb.com/kb/en/range-optimizer/"},
                {"title": "Index Condition Pushdown", "url": "https://mariadb.com/kb/en/index-condition-pushdown/"},
                {"title": "SET STATEMENT", "url": "https://mariadb.com/kb/en/set-statement/"}], 1606)
b.use_case = '인덱스를 더 만들기 어려운 운영 표에서, 쿼리 조건을 같은 뜻으로 바꿔 결합 인덱스를 끝까지 쓰게 할 때'

b.nt('앞 열의 범위를 IN 목록으로',
     '`shop.orders` 에는 인덱스 `ix_status_created (status, created_at)` 가 있고, status 값은 A~E 다섯 개입니다. `~/tune/q1.sql` 의 쿼리는 인덱스를 range 로 읽는데도 많이 읽습니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`~/tune/q1.sql` 을 **같은 결과**를 내면서 실제로 읽는 행(Handler_read 합)이 **1만 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '구간 하나로 B 의 12월 10일부터 D 의 끝까지 읽으면, 사이에 있는 C 의 이른 날짜들도 지나갑니다. 앞 열을 값 하나하나로 정해 주면 구간이 어떻게 나뉠까요?',
     "cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\"   # read_next 7만여\n"
     "cat > q1.sql <<'EOF'\nSELECT COUNT(*) FROM orders WHERE status IN ('B', 'C', 'D') AND created_at >= '2026-12-10';\nEOF\n"
     "mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\"   # 값마다 12월 10일 이후만: 5천여",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('인덱스는 ix_status_created 하나 그대로다',
          "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(DISTINCT index_name ORDER BY index_name) FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = 'ix_status_created,PRIMARY' ]"),
      chk('ix_status_created 를 range 로 읽는다', plan_has('/root/tune/q1.sql', '$3=="orders" && $4=="range" && $6=="ix_status_created"')),
      chk('실제로 읽은 행이 1만 미만이다', reads_below('/root/tune/q1.sql', 10000))])

b.nt('선두 열 조건이 없는 쿼리: 스킵 스캔 흉내',
     f'`~/tune/q2.sql` 은 날짜로만 주문 수를 셉니다.\n\n```sql\n{Q2};\n```\n\n'
     '인덱스는 `(status, created_at)` 하나뿐이라 지금은 인덱스 전체를 읽습니다(type=index). MariaDB 10.6 에는 Oracle 의 INDEX SKIP SCAN 이 없습니다.\n\n'
     '`~/tune/q2.sql` 을 같은 결과를 내면서 이 인덱스를 **range** 로 읽고 실제로 읽는 행이 **5천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다. status 가 가질 수 있는 값은 표 정의에서 확인하세요.',
     '선두 열 조건이 없어서 구간을 못 잡습니다. 선두 열이 가질 수 있는 값이 몇 개로 정해져 있다면, 그 값을 모두 적은 조건을 더해도 결과는 같습니다. `SHOW CREATE TABLE` 의 CHECK 제약을 보세요.',
     "cd ~/tune\nmariadb shop -e \"SHOW CREATE TABLE orders\\G\" | grep -i check    # status IN ('A','B','C','D','E')\n"
     "cat > q2.sql <<'EOF'\nSELECT COUNT(*) FROM orders\nWHERE status IN ('A', 'B', 'C', 'D', 'E')\n  AND created_at BETWEEN '2026-12-18' AND '2026-12-19';\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # type=range, 값 다섯 개마다 날짜 구간만\n"
     "# 값 목록이 바뀌면 쿼리도 바꿔야 한다. 자주 쓰는 쿼리라면 created_at 으로 시작하는 인덱스를 따로 두는 것이 낫다",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('ix_status_created 를 range 로 읽는다', plan_has('/root/tune/q2.sql', '$3=="orders" && $4=="range" && $6=="ix_status_created"')),
      chk('실제로 읽은 행이 5천 미만이다', reads_below('/root/tune/q2.sql', 5000))])

b.nt('ICP 를 켜고 끌 때 표를 다시 읽는 횟수',
     f'`~/tune/q3.sql` 은 D 상태 주문 중 정각(0분)에 들어온 것의 메모를 셉니다.\n\n```sql\n{Q3};\n```\n\n'
     '인덱스 `(status, created_at)` 로 status 구간을 읽고, `MINUTE(created_at) = 0` 은 Index Condition Pushdown(ICP)으로 인덱스 단계에서 검사합니다. memo 는 인덱스에 없어 맞는 항목마다 표를 다시 읽습니다.\n\n'
     '같은 쿼리를 **ICP 를 켠 채로** 한 번, **이 쿼리에서만 ICP 를 끄고** 한 번 실행해서, 각각 세션의 `Handler_read_next` 값을 `/tmp/icp.txt` 에 적으세요.\n\n'
     '형식: `on 값` 한 줄, `off 값` 한 줄. 서버 전체 설정(SET GLOBAL)은 바꾸지 마세요.',
     '한 문장에만 옵티마이저 설정을 적용하는 `SET STATEMENT 변수=값 FOR 문장` 이 있습니다. ICP 는 optimizer_switch 의 한 항목입니다. 실행 직전에 FLUSH STATUS 를 잊지 마세요.',
     "cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q3.sql) SHOW SESSION STATUS LIKE 'Handler_%';\"   # icp_attempts 20000, icp_match 318, read_next 318\n"
     "mariadb shop -e \"FLUSH STATUS; SET STATEMENT optimizer_switch='index_condition_pushdown=off' FOR $(cat q3.sql) SHOW SESSION STATUS LIKE 'Handler_read_next';\"   # 20000\n"
     "on=$(" + NEXT_ON + ")\noff=$(" + NEXT_OFF + ")\nprintf 'on %s\\noff %s\\n' \"$on\" \"$off\" > /tmp/icp.txt\ncat /tmp/icp.txt\n"
     "# ICP 를 켜면 2만 항목을 인덱스에서 검사해 맞는 318 개만 표를 읽는다. 끄면 2만 번 표를 읽은 뒤 거른다",
     SETUP(BASE) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('/tmp/icp.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/icp.txt 2>/dev/null)\" = 2 ]"),
      chk('ICP 를 켰을 때 Handler_read_next 가 실제와 같다', kv_is('/tmp/icp.txt', 'on', NEXT_ON)),
      chk('ICP 를 껐을 때 Handler_read_next 가 실제와 같다', kv_is('/tmp/icp.txt', 'off', NEXT_OFF)),
      chk('서버 전체의 ICP 설정은 켜진 그대로다', "mariadb -N -e \"SELECT @@GLOBAL.optimizer_switch\" | grep -q 'index_condition_pushdown=on'")])

b.choice('IN 목록이 길어지면',
         '앞 문제처럼 선두 열의 값을 IN 으로 붙이는 기법을, 값이 2만 가지인 `cust_id` 선두 인덱스에도 쓰려고 합니다. 맞는 판단은?',
         'IN 목록의 값 하나가 인덱스 구간 하나가 됩니다. 구간마다 B-트리를 위에서부터 내려가야 합니다.',
         ['값이 많을수록 구간이 잘게 나뉘므로 어떤 경우에도 언제나 더 적게 읽는다',
          '구간마다 트리를 다시 내려가는 비용이 쌓여, 값이 많으면 전체를 읽는 편이 낫다',
          'IN 목록은 최대 5개까지만 인덱스 구간으로 바뀌고 나머지는 표에서 검사한다',
          'IN 목록이 길면 옵티마이저가 자동으로 BETWEEN 으로 합쳐서 읽기 때문에 효과가 같다'],
         1,
         'IN 의 값 하나마다 B-트리를 루트부터 내려가 구간을 찾습니다. 선두 열의 NDV 가 작을 때(상태 5개)는 몇 번만 내려가면 되지만, 2만 가지면 2만 번 내려가야 하고 각 구간이 작아 이득이 없습니다. '
         '그래서 이 기법(Oracle 의 INDEX SKIP SCAN 도 같은 원리)은 선두 열의 값이 적을 때만 씁니다. 목록이 아주 길면 MariaDB 는 index dive 대신 통계로 어림합니다(`eq_range_index_dive_limit`).')

b.fill('한 문장에만 옵티마이저 설정 적용',
       '운영 서버 전체 설정은 그대로 두고, 진단할 쿼리 하나에서만 ICP 를 끄는 문장을 완성하세요.',
       '문장 앞에 붙이는 형식입니다. 설정 이름은 여러 항목을 쉼표로 담은 변수입니다.',
       "{0} optimizer_switch = 'index_condition_pushdown=off' {1}\nSELECT COUNT(memo) FROM orders WHERE status = 'D' AND MINUTE(created_at) = 0;",
       ['SET STATEMENT', 'SET GLOBAL', 'SET SESSION', 'FOR', 'WITH', 'USING'], [0, 3],
       '`SET STATEMENT 변수=값 [, ...] FOR 문장` 은 그 문장을 실행하는 동안에만 변수를 바꾸고 끝나면 되돌립니다. 같은 세션의 다른 쿼리나 다른 접속에는 영향이 없습니다. '
       '`SET GLOBAL` 은 서버 전체(새 접속부터), `SET SESSION` 은 그 접속이 끝날 때까지 바꿉니다. optimizer_switch 에 항목 하나만 적으면 나머지 항목은 그대로 둡니다. Oracle 에서는 `/*+ OPT_PARAM(\'파라미터\' \'값\') */` 힌트가 문장 하나에만 옵티마이저 파라미터를 바꾸는 비슷한 수단입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # read_next 7만여

# BETWEEN 은 한 덩어리 범위라 그 뒤의 날짜로 읽을 구간을 좁히지 못한다. 값을 하나씩 적으면 값마다 날짜 구간만 읽는다
```edit /root/tune/q1.sql
-SELECT COUNT(*) FROM orders WHERE status BETWEEN 'B' AND 'D' AND created_at >= '2026-12-10';
+SELECT COUNT(*) FROM orders WHERE status IN ('B', 'C', 'D') AND created_at >= '2026-12-10';
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 값마다 12월 10일 이후만: 5천여''',
    2: '''mariadb shop -e "SHOW CREATE TABLE orders\\G" | grep -i check    # status IN ('A','B','C','D','E')

# 인덱스 첫 열인 status 의 값을 모두 적어 준다. 결과는 그대로이고 값마다 날짜 구간만 읽게 된다
```edit /root/tune/q2.sql
-SELECT COUNT(*) FROM orders WHERE created_at BETWEEN '2026-12-18' AND '2026-12-19';
+SELECT COUNT(*) FROM orders
+WHERE status IN ('A', 'B', 'C', 'D', 'E')
+  AND created_at BETWEEN '2026-12-18' AND '2026-12-19';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # type=range, 값 다섯 개마다 날짜 구간만

# 값 목록이 바뀌면 쿼리도 바꿔야 한다. 자주 쓰는 쿼리라면 created_at 으로 시작하는 인덱스를 따로 두는 것이 낫다''',
    3: '''# ICP 를 켠 채로(기본값) 돌린다. Handler_read_next 를 본다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_%'"

# SET STATEMENT … FOR 를 앞에 붙이면 이 쿼리에서만 꺼진다
mariadb shop -e "FLUSH STATUS; SET STATEMENT optimizer_switch='index_condition_pushdown=off' FOR $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read_next'"

printf 'on 318\\noff 20000\\n' > /tmp/icp.txt

# 켜면 2만 항목을 인덱스에서 검사해 맞는 것만 표에서 읽는다. 끄면 2만 번 표를 읽은 뒤 거른다''',
})

if __name__ == '__main__':
    preview(b)
