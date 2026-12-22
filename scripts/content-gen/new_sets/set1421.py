import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1421: 데이터베이스 단원 30(SQL 1 · 조회) 쉬운 실습 — 창고 재고표에서 골라 보고 줄 세우기. 실습 5개, 퀴즈 없음. 세트 329(조건과 정렬 2/2) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(리드 배정). 단원 30 의 실습은 126(구경하기)·657·675·752(함정·심화) 뿐이라, 126 다음 단계의 쉬운 손연습이 없다.
# 샌드박스 linux-db(etude-linux-db, MariaDB 10.6). setup 이 매번 RAND() 로 재고 40행을 새로 만들어 답이 실행마다 다르다.
# 비교한 세트(데이터베이스 터미널 전체 제목 grep): 126(SHOW·DESCRIBE·LIMIT·열 고르기·별명·-N·DATABASE()), 366(WHERE·ORDER BY LIMIT·BETWEEN·COUNT/SUM·GROUP BY·HAVING·JOIN),
#   369:7(LIKE 앞부분 고정과 인덱스), 747:7(도메인 LIKE 와 인덱스), 372:5·522:3(IN 서브쿼리), 657(NULL·동점 페이지·LIKE 글자 %·날짜 범위·대소문자·COUNT 세 가지·NULL 정렬),
#   675·752(묶기 전후·피벗·만 나이·주 단위 등), 509(함수), 139·329(조건·정렬 개념 퀴즈).
# 겹치지 않게 고른 것: 1 IN 상수 목록(터미널은 IN 서브쿼리뿐), 2 가운데 포함 LIKE 와 AND(369·747 은 인덱스 각도, 657 은 글자 % 이스케이프),
#   3 WHERE 뒤 DISTINCT 목록(터미널에 DISTINCT 손연습 없음), 4 방향이 다른 정렬 기준 두 개 + 동점 기준(366:2 는 한 기준, 657:3 은 동점 페이지),
#   5 계산한 열에 별명 붙여 그 별명으로 정렬하고 상위 N(126:6 은 열 이름 별명만).
# 채점: 학습자 SQL 파일을 SELECT 권한만 있는 계정으로 실행해 정답 쿼리 결과와 비교하고, 새 행을 끼워 넣어 한 번 더 비교한다(손으로 적은 답 차단).
#   setup 때 표 체크섬을 /var/tmp/.lab_stock_sum 에 남겨, 데이터를 고쳐 결과를 맞추는 우회를 막는다.
DB = 'stock'
SETSQL = ("DROP DATABASE IF EXISTS stock; CREATE DATABASE stock CHARACTER SET utf8mb4; USE stock; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON stock.* TO 'chkro'@'localhost'; "
 "CREATE TABLE items (id INT PRIMARY KEY, sku VARCHAR(20) NOT NULL, name VARCHAR(40) NOT NULL, category VARCHAR(20) NOT NULL, "
 "warehouse CHAR(3) NOT NULL, qty INT NOT NULL, unit_price INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TEMPORARY TABLE r AS SELECT seq AS id, FLOOR(RAND()*10) AS k, FLOOR(RAND()*5) AS w, IF(RAND()<0.2, 0, 1+FLOOR(RAND()*80)) AS q, (1+FLOOR(RAND()*40))*1000 AS p FROM seq_1_to_40; "
 "INSERT INTO items SELECT id, CONCAT('SKU-', LPAD(id, 4, '0')), "
 "ELT(k+1, 'usb-c cable 1m', 'hdmi cable 2m', 'lan cable 5m', 'wireless mouse', 'keyboard', 'monitor 24in', 'monitor 27in', 'headset', 'charger 65w', 'webcam'), "
 "ELT(k+1, 'cable', 'cable', 'cable', 'input', 'input', 'display', 'display', 'audio', 'power', 'video'), "
 "ELT(w+1, 'ICN', 'PUS', 'TAE', 'KWJ', 'DJN'), q, p FROM r; "
 # 정답이 비지 않게 몇 행은 정해 둔다(나머지는 무작위)
 "UPDATE items SET name = 'lan cable 5m', category = 'cable', qty = 0 WHERE id = 7; "
 "UPDATE items SET name = 'hdmi cable 2m', category = 'cable', qty = 0, warehouse = 'TAE' WHERE id = 31; "
 "UPDATE items SET qty = 3, warehouse = 'KWJ' WHERE id = 12; "
 "UPDATE items SET name = 'hdmi cable 2m', category = 'cable', qty = 25 WHERE id = 19;")
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = (DBUP + "; " + put('/var/tmp/.lab_stock.sql', SETSQL) + "; mariadb < /var/tmp/.lab_stock.sql && "
         "mariadb -N stock -e 'CHECKSUM TABLE items' > /var/tmp/.lab_stock_sum; " + CLEAN)
RESET = "DELETE FROM items WHERE id>=9000;"
DATA_SAME = chk('재고표의 데이터가 처음 그대로다', "mariadb -N stock -e 'CHECKSUM TABLE items' | cmp -s - /var/tmp/.lab_stock_sum")

def same(label, qf, ref, extra=None, srt=False):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 되돌린다 (세트 657 과 같은 방식)."""
    pre = put('/tmp/chk_ref.sql', ref) + '; rm -f /tmp/chk_a.out /tmp/chk_b.out; '
    run = (f"mariadb -N {DB} < /tmp/chk_ref.sql > /tmp/chk_b.out; if grep -Eiq '^[[:space:]]*([\\][!.]|(system|source)([^a-z0-9_]|$))' {qf}; then : > /tmp/chk_a.out; "
           f"else mariadb --binary-mode -uchkro -N {DB} < {qf} > /tmp/chk_a.out 2>/dev/null; fi; ")
    if srt: run += "sort /tmp/chk_a.out -o /tmp/chk_a.out; sort /tmp/chk_b.out -o /tmp/chk_b.out; "
    cmpc = "[ -s /tmp/chk_b.out ] && cmp -s /tmp/chk_a.out /tmp/chk_b.out"
    if extra is None:
        return chk(label, pre + run + cmpc)
    return chk(label, pre + put('/tmp/chk_extra.sql', extra) + f"; mariadb {DB} < /tmp/chk_extra.sql; " + run + cmpc + f"; r=$?; mariadb {DB} -e '{RESET}'; [ $r = 0 ]")

def row(i, name, cat, wh, q, p): return f"({i},'SKU-{i}','{name}','{cat}','{wh}',{q},{p})"

b = SetBuilder(1421, 'SQL 조회 기초 실습: 목록으로 고르기, 글자 포함 찾기, 중복 없이 보기, 두 기준 정렬, 계산한 열',
               '창고 재고표(`stock.items`)에서 현업 요청을 받아 SELECT 문을 직접 써 봅니다. 여러 창고를 IN 목록으로 고르기, 이름에 특정 글자가 들어간 상품 찾기, 조건에 맞는 창고를 DISTINCT 로 한 번씩만 보기, 방향이 다른 정렬 기준 두 개, 수량×단가처럼 계산한 열에 이름을 붙여 상위 몇 개만 보기까지 다룹니다. 재고 데이터는 문제를 열 때마다 새로 만들어지고, 채점은 저장한 SQL 을 직접 실행해 정답과 비교합니다.',
               'linux-db', '데이터베이스', 30, 93, '🔍',
               [{"title": "SELECT", "url": "https://mariadb.com/kb/en/select/"}, {"title": "IN", "url": "https://mariadb.com/kb/en/in/"}, {"title": "LIKE", "url": "https://mariadb.com/kb/en/like/"}, {"title": "ORDER BY", "url": "https://mariadb.com/kb/en/order-by/"}], 3)
b.use_case = '재고·주문 표에서 "이 창고들만", "이름에 cable 이 들어간 것", "창고 목록만", "분류별로 비싼 순", "재고 금액 상위 5개" 같은 요청을 SELECT 한 문장으로 바로 뽑아 줄 수 있어요.'
COMMON = ('\n\n`stock` 데이터베이스의 `items` 표를 씁니다. 먼저 `mariadb stock -e "DESCRIBE items"` 와 `mariadb stock -e "SELECT * FROM items LIMIT 5"` 로 열과 값을 보세요. '
          '재고 값은 문제를 열 때마다 새로 만들어집니다.\n\n쿼리를 파일로 저장하면 채점이 `mariadb -N stock < 파일` 로 직접 실행해 정답 쿼리의 결과와 비교합니다. '
          '먼저 `mariadb stock < 파일` 로 실행해 결과를 확인해 보세요. 결과 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다.')
# 1
b.nt('세 창고의 상품만 고르기: IN 목록',
     '물류팀이 **부산(`PUS`), 대구(`TAE`), 광주(`KWJ`)** 세 창고에 있는 상품의 `id` 를 뽑아 달라고 했습니다. 창고 코드는 `warehouse` 열에 있습니다.\n\n'
     '세 창고 중 하나에 있는 상품의 `id` 만 뽑는 SQL 을 `/tmp/q1.sql` 에 저장하세요. (한 줄에 id 하나, 순서는 상관없음)' + COMMON,
     '여러 값 중 하나와 같은지 볼 때는 `=` 를 OR 로 여러 번 잇는 대신 값 목록을 괄호에 넣어 한 번에 비교하는 연산자가 있습니다. 문자열 값은 작은따옴표로 감쌉니다.',
     "cat > /tmp/q1.sql <<'EOF'\nSELECT id FROM items WHERE warehouse IN ('PUS', 'TAE', 'KWJ');\nEOF\nmariadb -N stock < /tmp/q1.sql\n\n"
     "# warehouse = 'PUS' OR warehouse = 'TAE' OR warehouse = 'KWJ' 와 같다. 값이 늘어나도 IN 목록에 쉼표로 더하면 된다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q1.sql ]'), DATA_SAME,
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q1.sql', "SELECT id FROM items WHERE warehouse='PUS' OR warehouse='TAE' OR warehouse='KWJ'", srt=True),
             same('새 상품이 들어와도 같다', '/tmp/q1.sql', "SELECT id FROM items WHERE warehouse='PUS' OR warehouse='TAE' OR warehouse='KWJ'",
                  extra="INSERT INTO items VALUES " + ','.join([row(9001, 'mouse', 'input', 'KWJ', 5, 9000), row(9002, 'mouse', 'input', 'ICN', 5, 9000), row(9003, 'mouse', 'input', 'GMP', 5, 9000), row(9004, 'mouse', 'input', 'PUS', 5, 9000)]) + ";", srt=True)])
# 2
b.nt('이름에 cable 이 들어간 품절 상품: LIKE 와 AND',
     '구매 담당자가 **품절된 케이블**을 다시 주문하려 합니다. 상품 이름(`name`) 어딘가에 `cable` 이 들어 있고, 재고 수량(`qty`)이 **0** 인 상품을 찾아야 합니다. '
     '이름은 `usb-c cable 1m`, `lan cable 5m` 처럼 앞뒤에 다른 글자가 붙어 있습니다.\n\n'
     '두 조건을 모두 만족하는 상품의 `id` 와 `name` 을 뽑는 SQL 을 `/tmp/q2.sql` 에 저장하세요. (열 두 개, 순서는 상관없음)' + COMMON,
     '`=` 는 글자가 통째로 같아야 참입니다. 글자 일부만 맞춰 보는 연산자에서 `%` 는 "아무 글자 0개 이상"입니다. 앞뒤 어디에 붙어도 되게 쓰고, 두 조건은 AND 로 잇습니다.',
     "cat > /tmp/q2.sql <<'EOF'\nSELECT id, name FROM items WHERE name LIKE '%cable%' AND qty = 0;\nEOF\nmariadb -N stock < /tmp/q2.sql\n\n"
     "# LIKE 'cable%' 는 cable 로 시작하는 이름만 찾아 usb-c cable 1m 을 놓친다. category = 'cable' 도 지금은 같아 보이지만 요청은 이름 기준이다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q2.sql ]'), DATA_SAME,
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q2.sql', "SELECT id, name FROM items WHERE INSTR(name,'cable')>0 AND qty=0", srt=True),
             same('새 상품이 들어와도 같다', '/tmp/q2.sql', "SELECT id, name FROM items WHERE INSTR(name,'cable')>0 AND qty=0",
                  extra="INSERT INTO items VALUES " + ','.join([row(9001, 'cable tie 100p', 'misc', 'ICN', 0, 3000), row(9002, 'audio cable', 'audio', 'PUS', 0, 5000),
                                                                row(9003, 'usb-c cable 1m', 'cable', 'TAE', 4, 7000), row(9004, 'webcam', 'video', 'KWJ', 0, 9000)]) + ";", srt=True)])
# 3
b.nt('재고가 바닥나는 창고 목록: DISTINCT',
     '재고 수량(`qty`)이 **10개 미만**인 상품이 하나라도 있는 창고에 점검을 나가려 합니다. 그냥 `SELECT warehouse FROM items WHERE qty < 10` 으로 뽑으면 같은 창고가 상품 수만큼 여러 번 나옵니다.\n\n'
     '그런 창고의 코드(`warehouse`)를 **한 번씩만**, 코드의 **알파벳 순서**로 뽑는 SQL 을 `/tmp/q3.sql` 에 저장하세요. (한 줄에 창고 코드 하나)' + COMMON,
     'SELECT 바로 뒤에 붙여 같은 행을 한 번만 남기게 하는 키워드가 있습니다. 정렬은 ORDER BY 로 따로 지정합니다.',
     "cat > /tmp/q3.sql <<'EOF'\nSELECT DISTINCT warehouse FROM items WHERE qty < 10 ORDER BY warehouse;\nEOF\nmariadb -N stock < /tmp/q3.sql\n\n"
     "# WHERE 로 먼저 행을 고르고, DISTINCT 가 고른 행에서 같은 값을 하나로 줄인다. GROUP BY warehouse 로도 같은 목록이 나온다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q3.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q3.sql', "SELECT warehouse FROM items WHERE qty < 10 GROUP BY warehouse ORDER BY warehouse"),
             same('새 창고가 생겨도 같다', '/tmp/q3.sql', "SELECT warehouse FROM items WHERE qty < 10 GROUP BY warehouse ORDER BY warehouse",
                  extra="INSERT INTO items VALUES " + ','.join([row(9001, 'mouse', 'input', 'GMP', 2, 9000), row(9002, 'mouse', 'input', 'GMP', 1, 9000),
                                                                row(9003, 'mouse', 'input', 'ULS', 10, 9000), row(9004, 'mouse', 'input', 'AAA', 9, 9000)]) + ";")])
# 4
REF4 = "SELECT id, category, unit_price FROM items ORDER BY category ASC, unit_price DESC, id DESC"
b.nt('분류별로 비싼 것부터: 방향이 다른 정렬 기준 두 개',
     '가격표를 출력하려 합니다. 상품을 **분류(`category`) 알파벳 순서**로 모으고, 같은 분류 안에서는 **단가(`unit_price`)가 비싼 것부터** 보여야 합니다. '
     '분류와 단가가 모두 같으면 **`id` 가 큰 것**이 먼저입니다.\n\n'
     '모든 상품의 `id`, `category`, `unit_price` 를 이 순서로 뽑는 SQL 을 `/tmp/q4.sql` 에 저장하세요. (열 세 개, 순서까지 맞아야 함)' + COMMON,
     'ORDER BY 뒤에 기준을 쉼표로 여러 개 적을 수 있고, 방향(오름차순·내림차순)은 **기준마다 따로** 붙습니다. 방향을 안 적으면 오름차순입니다.',
     "cat > /tmp/q4.sql <<'EOF'\nSELECT id, category, unit_price FROM items ORDER BY category, unit_price DESC, id DESC;\nEOF\nmariadb -N stock < /tmp/q4.sql\n\n"
     "# ORDER BY category, unit_price DESC 에서 DESC 는 unit_price 에만 붙는다. 같은 값끼리는 맨 뒤 id DESC 로 id 가 큰 것부터 놓는다. id 를 빼면 같은 값끼리의 순서는 정해지지 않는다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q4.sql ]'), DATA_SAME,
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q4.sql', REF4),
             same('새 상품이 들어와도 같다', '/tmp/q4.sql', REF4,
                  extra="INSERT INTO items VALUES " + ','.join([row(9003, 'mouse', 'input', 'ICN', 5, 41000), row(9001, 'mouse', 'input', 'ICN', 5, 41000), row(9006, 'mouse', 'input', 'ICN', 5, 41000), row(9005, 'mouse', 'input', 'ICN', 5, 41000),
                                                                row(9002, 'mouse', 'aaa', 'ICN', 5, 1), row(9004, 'mouse', 'zzz', 'ICN', 5, 99000)]) + ";")])
# 5
REF5 = "SELECT sku, qty*unit_price FROM items ORDER BY 2 DESC, id DESC LIMIT 5"
b.nt('재고 금액 상위 5개: 계산한 열에 이름 붙이기',
     '재무팀이 **재고 금액(수량 × 단가)이 가장 큰 상품 5개**를 보고 싶어 합니다. 표에는 재고 금액 열이 따로 없어서 `qty` 와 `unit_price` 를 곱해 만들어야 합니다.\n\n'
     '각 상품의 `sku` 와 재고 금액(`qty * unit_price`)을 뽑되, 재고 금액 열에 **`stock_value`** 라는 이름을 붙이고 **그 이름으로** 큰 순서대로 정렬해 위의 5개만 남기세요. '
     '재고 금액이 같으면 `id` 가 큰 것이 먼저입니다. SQL 을 `/tmp/q5.sql` 에 저장하세요. (열 두 개, 순서까지 맞아야 함)' + COMMON,
     'SELECT 목록에는 열 이름뿐 아니라 계산식도 쓸 수 있고, `AS 이름` 으로 결과 열에 이름을 붙이면 ORDER BY 에서 그 이름을 쓸 수 있습니다. 개수는 맨 끝에서 제한합니다.',
     "cat > /tmp/q5.sql <<'EOF'\nSELECT sku, qty * unit_price AS stock_value FROM items ORDER BY stock_value DESC, id DESC LIMIT 5;\nEOF\nmariadb stock < /tmp/q5.sql\n\n"
     "# 제목 줄에 stock_value 가 보인다. ORDER BY 에서 별명 stock_value 로 정렬하고, 같은 금액은 id DESC 로 id 가 큰 것부터 놓은 뒤 LIMIT 5 로 위 5개만 남긴다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q5.sql ]'), DATA_SAME,
             chk('재고 금액 열 이름이 stock_value 다',
                 "if grep -Eiq '^[[:space:]]*([\\][!.]|(system|source)([^a-z0-9_]|$))' /tmp/q5.sql; then false; else mariadb --binary-mode -uchkro stock < /tmp/q5.sql 2>/dev/null | head -1 | grep -q \"$(printf '^sku\\tstock_value$')\"; fi"),
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q5.sql', REF5),
             same('새 상품이 들어와도 같다', '/tmp/q5.sql', REF5,
                  extra="INSERT INTO items VALUES " + ','.join([row(i, 'monitor 27in', 'display', 'ICN', 99, 99000) for i in (9003, 9007, 9001, 9008, 9004, 9006, 9002, 9009)]
                                                               + [row(9005, 'monitor 24in', 'display', 'TAE', 1, 999000)]) + ";")])  # 여덟이 같은 금액으로 위 5자리를 다툰다(동점 기준 확인)

if __name__ == '__main__':
    preview(b)
