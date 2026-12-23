import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put
# 세트 1604: 옵티마이저의 선택을 직접 확인하기 (SQL 튜닝 단원 171, 1603 뒤). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_status(status). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  EXPLAIN: A·B·C → ALL, D(실제 2만, 예상 41046)·E(5천) → ref ix_status. 손익분기는 비용 비교라 C(예상 10만)와 D(예상 4만) 사이에 있다.
#  optimizer_trace(status='B', 1603 의 C 예시와 다른 값): table_scan cost 101255.4 / ix_status range rows 249366 cost 299424.6957 chosen false. 비용 값은 n_rows 표본에 따라 실행마다 조금 달라
#  채점이 같은 trace 를 그 자리에서 다시 읽어 정수 부분을 비교한다.
#  PREPARE ... status = ? → EXECUTE 'C' Handler 합 500001, 'D' 20001, 'E' 5001 (EXECUTE 마다 다시 최적화). 채점도 같은 방법으로 다시 잰다.
# 데이터베이스 분야에는 optimizer_trace 를 쓰는 세트가 없다(검색 0건). 815 는 히스토그램·selectivity 설정, 802 는 FORCE INDEX·dive limit.

BASE = SHOP + "CREATE INDEX ix_status ON orders (status); " + ANALYZED('orders', 'customers')
QC = "SELECT COUNT(memo) FROM orders WHERE status = 'B'"


def trace_val(path):
    """status='B' 쿼리를 EXPLAIN 하며 남긴 optimizer_trace 에서 JSON 경로 값 하나(정수 부분)."""
    return (f"mariadb -N shop -e \"SET optimizer_trace='enabled=on'; EXPLAIN {QC}; "
            f"SELECT FLOOR(JSON_VALUE(JSON_EXTRACT(trace, '{path}'), '\\$[0]')) FROM information_schema.OPTIMIZER_TRACE\" 2>/dev/null | tail -1")


PREP = ("mariadb -N shop -e \"PREPARE s FROM 'SELECT COUNT(memo) FROM orders WHERE status = ?'; SET @v='{v}'; FLUSH STATUS; EXECUTE s USING @v; "
        "SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%'\" 2>/dev/null | tail -1")


def kv_is(path, key, shell_val):
    return f"v=\"$({shell_val})\"; [ -n \"$v\" ] && awk -v k='{key}' -v v=\"$v\" '$1==k {{n++; x=$2}} END {{exit !(n==1 && int(x)==int(v))}}' {path} 2>/dev/null"


b = SetBuilder(1604, '옵티마이저의 선택 직접 확인하기: 값마다 바뀌는 계획, optimizer_trace 비용, 준비된 문장',
               '같은 인덱스라도 값에 따라 옵티마이저는 인덱스를 쓰기도 하고 버리기도 합니다. 주문 50만 건과 status 인덱스로, 어느 값부터 풀 스캔으로 바뀌는지 찾고, '
               'optimizer_trace 에서 두 접근 방법의 비용을 읽어 왜 그렇게 골랐는지 확인하고, 준비된 문장(PREPARE)에 다른 값을 넣으면 계획이 따라 바뀌는지 읽은 행 수로 재 봅니다.',
               'linux-db', 'SQL 튜닝', 171, 20, '🔬',
               [{"title": "옵티마이저 트레이스", "url": "https://mariadb.com/kb/en/optimizer-trace-overview/"},
                {"title": "optimizer_trace 사용 예", "url": "https://mariadb.com/kb/en/optimizer-trace-guide/"},
                {"title": "PREPARE 문", "url": "https://mariadb.com/kb/en/prepare-statement/"}], 1604)
b.use_case = '"인덱스가 있는데 왜 안 타나요" 라는 질문에 값별 실행계획과 옵티마이저의 비용 비교로 답할 때'

b.nt('값마다 다른 계획: 손익분기 찾기',
     '`shop.orders`(50만 행)의 `status` 에는 인덱스 `ix_status` 가 있고, 값의 비율은 A 60%, B 25%, C 10%, D 4%, E 1% 입니다.\n\n'
     '`SELECT * FROM orders WHERE status = \'?\'` 를 다섯 값으로 하나씩 EXPLAIN 해서, **옵티마이저가 ix_status 를 쓰는 값**만 `/tmp/uses_index.txt` 에 한 줄에 하나씩 적으세요. (예: `X`)',
     '다섯 번 EXPLAIN 하는 셸 반복문을 쓰면 편합니다. type 과 key 열을 보세요.',
     "for v in A B C D E; do echo \"== $v\"; mariadb shop -e \"EXPLAIN SELECT * FROM orders WHERE status = '$v'\"; done\n"
     "# A·B·C 는 type=ALL(표 전체), D·E 는 type=ref key=ix_status. 비율이 커지면 인덱스 항목마다 표를 다시 찾는 비용이 풀 스캔보다 커진다\n"
     "printf 'D\\nE\\n' > /tmp/uses_index.txt",
     SETUP(BASE),
     [chk('/tmp/uses_index.txt 가 있다', '[ -s /tmp/uses_index.txt ]'),
      chk('인덱스를 쓰는 값 D·E 만 적었다',
          "[ \"$(sed 's/[[:space:]]//g' /tmp/uses_index.txt | grep -v '^$' | LC_ALL=C sort | tr '\\n' ' ')\" = 'D E ' ]")])

b.nt('optimizer_trace 로 비용 비교 읽기',
     '앞 문제에서 B 는 인덱스가 있는데도 표 전체를 읽었습니다. 옵티마이저가 무엇과 무엇을 비교했는지 직접 확인하려 합니다.\n\n'
     f'같은 접속에서 optimizer_trace 를 켜고 `{QC}` 를 EXPLAIN 한 뒤, 트레이스에서 **표 전체 읽기의 비용**과 **ix_status 범위 읽기의 비용**을 찾아 `/tmp/cost.txt` 에 적으세요.\n\n'
     '형식: `scan 비용` 한 줄, `ix_status 비용` 한 줄 (소수점 아래는 버려도 됩니다)',
     'optimizer_trace 는 세션 변수로 켜고, 결과는 information_schema 의 표에 남습니다. 켜는 것과 읽는 것이 같은 mariadb 접속 안에 있어야 합니다. 트레이스는 JSON 이라 `JSON_DETAILED()` 로 펼치거나 JSON_EXTRACT 의 `$**.키` 로 찾을 수 있습니다. 셸의 큰따옴표 안에서는 `\\$**.키` 처럼 `$` 앞에 `\\` 를 붙여야 그대로 넘어갑니다.',
     f"mariadb shop -e \"SET optimizer_trace='enabled=on'; EXPLAIN {QC}; SELECT JSON_DETAILED(JSON_EXTRACT(trace, '\\$**.range_analysis')) FROM information_schema.OPTIMIZER_TRACE\\G\"\n"
     "# table_scan: rows 약 50만, cost 약 10만 / range_scan_alternatives: ix_status rows 약 25만, cost 약 30만, chosen false, cause cost\n"
     f"s=$(mariadb -N shop -e \"SET optimizer_trace='enabled=on'; EXPLAIN {QC}; SELECT FLOOR(JSON_VALUE(JSON_EXTRACT(trace, '\\$**.table_scan.cost'), '\\$[0]')) FROM information_schema.OPTIMIZER_TRACE\" | tail -1)\n"
     f"r=$(mariadb -N shop -e \"SET optimizer_trace='enabled=on'; EXPLAIN {QC}; SELECT FLOOR(JSON_VALUE(JSON_EXTRACT(trace, '\\$**.range_scan_alternatives[0].cost'), '\\$[0]')) FROM information_schema.OPTIMIZER_TRACE\" | tail -1)\n"
     "printf 'scan %s\\nix_status %s\\n' \"$s\" \"$r\" > /tmp/cost.txt\ncat /tmp/cost.txt",
     SETUP(BASE),
     [chk('/tmp/cost.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/cost.txt 2>/dev/null)\" = 2 ]"),
      chk('표 전체 읽기 비용이 트레이스와 같다', kv_is('/tmp/cost.txt', 'scan', trace_val('\\$**.table_scan.cost'))),
      chk('ix_status 범위 읽기 비용이 트레이스와 같다', kv_is('/tmp/cost.txt', 'ix_status', trace_val('\\$**.range_scan_alternatives[0].cost')))])

b.nt('준비된 문장에 다른 값을 넣으면',
     '앱은 `SELECT COUNT(memo) FROM orders WHERE status = ?` 를 준비된 문장(PREPARE)으로 한 번 만들어 놓고 값만 바꿔 실행합니다. Oracle 처럼 첫 값으로 만든 계획을 계속 쓰는지, 값마다 다시 고르는지 확인하려 합니다.\n\n'
     '**한 접속 안에서** 문장을 한 번만 PREPARE 하고 `\'C\'`, `\'D\'`, `\'E\'` 로 차례로 EXECUTE 하면서, 실행마다 세션의 `Handler_read_` 값 합을 재서 `/tmp/prep.txt` 에 적으세요.\n\n'
     '형식: `C 합`, `D 합`, `E 합` 한 줄씩',
     '값은 사용자 변수(`SET @v=...`)에 넣어 `EXECUTE s USING @v` 로 넘깁니다. 실행 직전에 `FLUSH STATUS` 로 카운터를 0 으로 만드세요. 합이 50만 근처면 표 전체, 수천이면 인덱스로 읽은 것입니다.',
     "mariadb -N shop -e \"PREPARE s FROM 'SELECT COUNT(memo) FROM orders WHERE status = ?';\n"
     "  SET @v='C'; FLUSH STATUS; EXECUTE s USING @v;\n  SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';\n"
     "  SET @v='D'; FLUSH STATUS; EXECUTE s USING @v;\n  SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';\n"
     "  SET @v='E'; FLUSH STATUS; EXECUTE s USING @v;\n  SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';\"\n"
     "# 결과와 Handler 합이 번갈아 나온다: C 는 약 50만(풀 스캔), D·E 는 결과 행 수 + 1(인덱스). 같은 준비된 문장인데 값마다 계획이 다르다: MariaDB 는 EXECUTE 마다 다시 최적화한다\n"
     "c=$(" + PREP.format(v='C') + ")\nd=$(" + PREP.format(v='D') + ")\ne=$(" + PREP.format(v='E') + ")\nprintf 'C %s\\nD %s\\nE %s\\n' \"$c\" \"$d\" \"$e\" > /tmp/prep.txt\ncat /tmp/prep.txt",
     SETUP(BASE),
     [chk('/tmp/prep.txt 에 세 줄이 있다', "[ \"$(grep -c . /tmp/prep.txt 2>/dev/null)\" = 3 ]"),
      chk('C 로 실행했을 때 읽은 행 합이 실제와 같다', kv_is('/tmp/prep.txt', 'C', PREP.format(v='C'))),
      chk('D 로 실행했을 때 읽은 행 합이 실제와 같다', kv_is('/tmp/prep.txt', 'D', PREP.format(v='D'))),
      chk('E 로 실행했을 때 읽은 행 합이 실제와 같다', kv_is('/tmp/prep.txt', 'E', PREP.format(v='E')))])

b.choice('C 를 인덱스로 읽게 강제하면',
         '앞 문제들에서 `status = \'C\'` 는 풀 스캔(Handler 합 약 50만)이었습니다. `FORCE INDEX (ix_status)` 로 인덱스를 쓰게 하면 Handler_read 합은 약 5만으로 줄어듭니다. 이것으로 "강제가 더 낫다"고 결론 내려도 될까요?',
         'Handler_read 는 "몇 행을 읽었나"를 셉니다. 인덱스로 읽은 행마다 따로 일어나는 일이 이 숫자에 다 드러나는지 생각해 보세요.',
         ['그렇다. 읽은 행 수가 10분의 1 이므로 캐시 상태와 상관없이 언제나 10배 빠르다',
          '아니다. 항목마다 표를 다시 찾는 랜덤 읽기는 합에 안 드러나, 캐시에 없으면 더 느릴 수 있다',
          '그렇다. 옵티마이저 비용은 Handler_read 합으로 계산하므로 둘이 다르면 옵티마이저가 틀린 것이다',
          '아니다. FORCE INDEX 를 쓰면 결과 행이 달라질 수 있어서 비교 자체가 의미 없다'],
         1,
         'Handler_read 합은 "몇 행을 건드렸나"이고 비용은 "어떻게 건드렸나"까지 봅니다. 인덱스로 5만 건을 읽으면 항목마다 기본 키로 표를 따로 찾아가는데(랜덤 읽기), 이 페이지 읽기는 순서대로 읽는 풀 스캔보다 비쌉니다. '
         '데이터가 버퍼 풀에 다 있으면 강제가 빠를 수도 있고, 디스크에서 읽으면 훨씬 느릴 수 있습니다. 그래서 강제 힌트는 실제 운영 조건(캐시 상태)에서 재 보고 정합니다. FORCE INDEX 는 결과를 바꾸지 않습니다.')

b.fill('optimizer_trace 켜고 읽기',
       '쿼리 하나의 옵티마이저 판단 과정을 보는 순서를 완성하세요.',
       '세션 변수 이름에 trace 가 들어갑니다. 결과는 information_schema 에 있습니다.',
       "SET {0} = 'enabled=on';\nEXPLAIN SELECT COUNT(memo) FROM orders WHERE status = 'C';\nSELECT trace FROM information_schema.{1};",
       ['optimizer_trace', 'optimizer_switch', 'general_log', 'OPTIMIZER_TRACE', 'PROCESSLIST', 'SESSION_STATUS'], [0, 3],
       '`optimizer_trace` 세션 변수를 켜면 그 세션에서 마지막으로 최적화한 문장의 판단 과정이 `information_schema.OPTIMIZER_TRACE` 에 JSON 으로 남습니다(EXPLAIN 도 최적화를 하므로 쿼리를 실행하지 않고도 볼 수 있습니다). '
       '`optimizer_switch` 는 변환·접근 방법을 켜고 끄는 다른 변수입니다. 트레이스는 세션마다라 같은 접속 안에서 켜고 읽어야 합니다. 큰 트레이스가 잘리면 `optimizer_trace_max_mem_size` 를 늘립니다. Oracle 에서는 10053 이벤트 트레이스가 같은 목적입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 트레이스는 길어서 범위 읽기를 따져 본 부분(range_analysis)만 꺼내 본다. 큰따옴표 안이라 $ 앞에 \\ 를 붙인다
mariadb shop -e "SET optimizer_trace='enabled=on'; EXPLAIN SELECT COUNT(memo) FROM orders WHERE status = 'B'; SELECT JSON_DETAILED(JSON_EXTRACT(trace, '\\$**.range_analysis')) FROM information_schema.OPTIMIZER_TRACE\\G"

# 위쪽 table_scan 의 cost 가 표 전체 읽기, range_scan_alternatives 의 ix_status 에 있는 cost 가 인덱스 범위 읽기다. 소수점 아래는 버리고 적는다
printf 'scan 101002\\nix_status 298664\\n' > /tmp/cost.txt

# 옵티마이저는 ix_status 로 25만 행쯤을 읽을 것으로 예상했고(실제로는 12만 5천), 행마다 표를 다시 찾아가야 해서 더 비싸다고 봤다. chosen 이 false 이고 cause 가 cost 다''',
    3: '''# PREPARE 는 한 번만 하고, 값마다 카운터를 0 으로 만든 뒤 실행하고 합을 본다. 모두 한 접속에서 이어진다
mariadb -N shop -e "
PREPARE s FROM 'SELECT COUNT(memo) FROM orders WHERE status = ?';
SET @v='C'; FLUSH STATUS; EXECUTE s USING @v; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';
SET @v='D'; FLUSH STATUS; EXECUTE s USING @v; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';
SET @v='E'; FLUSH STATUS; EXECUTE s USING @v; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';"

# 여섯 줄이 나온다. 둘씩 짝지어 앞은 쿼리 결과, 뒤가 읽은 행의 합이다. 뒤의 값만 적는다
printf 'C 500001\\nD 20001\\nE 5001\\n' > /tmp/prep.txt

# C 는 표 전체를 읽고 D 와 E 는 인덱스로 읽는다. 같은 준비된 문장인데 계획이 다르다. MariaDB 는 EXECUTE 마다 다시 최적화한다''',
})

if __name__ == '__main__':
    preview(b)
