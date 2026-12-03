import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 972: 시스템 버전 표 실습 (단원 45 "데이터 바꾸기", 732 뒤).
# DB 2차 빈틈 F(docs/research/db_book_backlog_2026-12-03.md "2차"). `WITH SYSTEM VERSIONING`·`FOR SYSTEM_TIME` 0건.
# 새 각도: 잘못 바꾸거나 지운 행을 백업 없이 표 자체의 이력에서 되살리기.
#  1 보통 표에 시스템 버전 켜기, 바꾼 뒤 이력 확인
#  2 지난 시점의 값(AS OF)과 바뀐 횟수(ALL) 읽기
#  3 잘못된 대량 UPDATE 를 정확한 시각을 찾아 그 직전 값으로 되돌리기(그 전·후의 정상 변경은 남긴다)
#  4 실수로 지운 행만 되살리기(그 뒤의 정상 삭제·추가는 남긴다)
# 샌드박스(MariaDB 10.6.23)에서 확인: SET timestamp 로 정한 시각이 row_start/row_end 에 그대로 들어간다(이력을 setup 에서 날짜별로 만든다).
# 기대값은 생성 때 같은 이력을 파이썬으로 따라 계산한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def val(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

# ---------------------------------------------------------------- 이력 만들기
CATS = ['kbd', 'mouse', 'cable', 'monitor']
def initial():
    return {i: dict(name=f"P{i:03d}", cat=CATS[i % 4], price=1000 + (i * 37) % 50 * 100, stock=(i * 7) % 20) for i in range(1, 201)}

class Hist:
    def __init__(self):
        self.state = initial(); self.sql = []; self.snap = {}
        rows = ','.join(f"({i}, '{r['name']}', '{r['cat']}', {r['price']}, {r['stock']})" for i, r in self.state.items())
        self.at('2026-11-01 09:00:00'); self.sql.append(f"INSERT INTO products VALUES {rows};")
    def at(self, ts):
        self.sql.append(f"SET timestamp = UNIX_TIMESTAMP('{ts}');")
    def price(self, ids, f):
        for i in ids:
            self.state[i]['price'] = f(self.state[i]['price'])
            self.sql.append(f"UPDATE products SET price = {self.state[i]['price']} WHERE id = {i};")
    def mark(self, name):
        self.snap[name] = {i: dict(r) for i, r in self.state.items()}

def changed(i, d):
    return i % 5 == d % 5 and i % 4 != d % 4 and i % 6 != 0

def history(upto):
    """upto: 'base' | 'update' | 'delete'. 정상 변경은 11-05 ~ 11-25 의 날마다, 사고는 11-28 오후."""
    h = Hist()
    for d in range(5, 26):
        h.at(f'2026-11-{d:02d} 10:00:00')
        h.price([i for i in h.state if changed(i, d)], lambda p, d=d: p + (d % 4 + 1) * 100)
    if upto == 'base':
        return h
    h.at('2026-11-28 15:20:00'); h.price([4, 8], lambda p: p - 200)                      # 정상: 키보드 두 개 할인
    h.mark('before_bad')
    h.at('2026-11-28 15:27:41')                                                            # 사고: 키보드 가격을 모두 1000 으로 덮어씀(되돌릴 식이 없다)
    kbd = [i for i in h.state if h.state[i]['cat'] == 'kbd']
    for i in kbd: h.state[i]['price'] = 1000
    h.sql.append("UPDATE products SET price = 1000 WHERE category = 'kbd';")
    h.mark('bad')
    h.at('2026-11-28 15:45:00'); h.price([1, 5, 9], lambda p: p + 300)                   # 정상: 마우스 가격 조정
    if upto == 'update':
        return h
    h.at('2026-11-28 16:02:13')                                                            # 사고: 재고 적은 상품 일괄 삭제
    gone = sorted(i for i in h.state if h.state[i]['stock'] < 3)
    for i in gone: del h.state[i]
    h.sql.append("DELETE FROM products WHERE stock < 3;")
    h.gone = gone
    h.at('2026-11-28 16:30:00')                                                            # 정상: 단종 삭제, 새 상품
    assert 10 not in gone
    del h.state[10]; h.sql.append("DELETE FROM products WHERE id = 10;")
    h.state[201] = dict(name='P201', cat='kbd', price=4500, stock=10)
    h.sql.append("INSERT INTO products VALUES (201, 'P201', 'kbd', 4500, 10);")
    return h

def setup_sql(h):
    return ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
            "CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(10) NOT NULL, category VARCHAR(10) NOT NULL, price INT NOT NULL, stock INT NOT NULL) WITH SYSTEM VERSIONING; "
            + ' '.join(h.sql) + " SET timestamp = DEFAULT;")
def SETUP(h, extra=''):
    return DBUP + "; " + sqlrun(setup_sql(h)) + "; " + (extra + "; " if extra else '') + CLEAN

def digest(state):
    s = ','.join(f"{i}:{r['price']}:{r['stock']}" for i, r in sorted(state.items()))
    return hashlib.md5(s.encode()).hexdigest()
DIG_SQL = "SELECT MD5(GROUP_CONCAT(id, ':', price, ':', stock ORDER BY id SEPARATOR ',')) FROM products"

b = SetBuilder(972, '시스템 버전 표 실습: 지난 값 보기, 잘못된 UPDATE 되돌리기, 실수로 지운 행 되살리기',
               'MariaDB 의 시스템 버전 표는 행이 바뀌거나 지워질 때 예전 값을 이력으로 남기고, 언제든 "그 시각의 표" 를 SELECT 할 수 있게 해 줍니다. '
               '표에 버전을 켜 보고, 지난 시점의 값을 읽고, 백업 없이 이력만으로 잘못된 대량 UPDATE 와 실수로 지운 행을 되살립니다.',
               'linux-db', '데이터베이스', 45, 117, '🕰️',
               [{"title": "System-Versioned Tables", "url": "https://mariadb.com/kb/en/system-versioned-tables/"}], 972)
b.use_case = '가격·설정처럼 "언제 누가 무엇으로 바꿨나" 를 남겨야 하는 표를 만들 때, 잘못된 UPDATE·DELETE 를 백업 없이 되돌려야 할 때'

ENV = ('`shop.products(id, name, category, price, stock)` 표는 **시스템 버전 표**(`WITH SYSTEM VERSIONING`)입니다. 행이 바뀌거나 지워지면 예전 값이 이력으로 남고, '
       '각 행 버전이 유효했던 구간이 숨은 열 `row_start`·`row_end` 에 들어 있습니다(지금 유효한 행의 `row_end` 는 `2038-01-19 ...`). '
       '`FOR SYSTEM_TIME AS OF t` 는 `row_start <= t < row_end` 인 버전, 곧 시각 t 에 유효했던 행을 고릅니다. 상품 200개를 11월 1일에 넣은 뒤 11월 내내 가격이 바뀌어 왔습니다.\n\n')
INTRO_HINT = ('`SELECT ... FROM 표 FOR SYSTEM_TIME AS OF \'시각\'` 은 그 시각의 표를, `FOR SYSTEM_TIME ALL` 은 이력까지 모든 버전을 보여 줍니다. '
              '숨은 열은 `SELECT *` 에 나오지 않으니 `row_start, row_end` 를 이름으로 적으세요.')

# ---------------------------------------------------------------- 1 버전 켜기
COUP = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
        "CREATE TABLE coupons (id INT PRIMARY KEY, code VARCHAR(20) NOT NULL, rate INT NOT NULL); "
        "INSERT INTO coupons VALUES " + ','.join(f"({i}, 'C{i:02d}', {5 + i % 4 * 5})" for i in range(1, 21)) + ";")
R7 = 5 + 7 % 4 * 5
b.nt('보통 표에 시스템 버전 켜고 바뀐 기록 확인하기',
     '`shop.coupons(id, code, rate)` 는 할인율 표입니다. 할인율이 언제 무엇으로 바뀌었는지 남기라는 요청이 왔습니다.\n\n'
     f'1. `coupons` 표를 **시스템 버전 표**로 바꾸세요(지금 들어 있는 행은 그대로).\n'
     f'2. 그다음 7번 쿠폰의 할인율(`rate`, 지금 {R7})을 `30` 으로 바꾸세요.\n\n'
     '바꾼 뒤 7번 쿠폰의 예전 값과 지금 값이 모두 보여야 합니다.',
     '이미 있는 표에는 `ALTER TABLE 표 ADD SYSTEM VERSIONING` 으로 켭니다. 그 뒤의 UPDATE 부터 이력이 남고, `FOR SYSTEM_TIME ALL` 로 모든 버전을 봅니다.',
     "mariadb shop -e 'ALTER TABLE coupons ADD SYSTEM VERSIONING'\n"
     "mariadb shop -e 'UPDATE coupons SET rate = 30 WHERE id = 7'\n"
     "mariadb shop -e 'SELECT id, rate, row_start, row_end FROM coupons FOR SYSTEM_TIME ALL WHERE id = 7'\n\n"
     "# 버전을 켜면 숨은 열 row_start·row_end 와 이력 보관이 표에 더해진다. 버전을 켜기 전에 바꾼 값은 남지 않으니 순서가 중요하다.\n"
     "# 이력은 같은 표(파티션을 나누지 않으면 같은 파일)에 쌓이므로 자주 바뀌는 표는 크기를 지켜봐야 한다",
     DBUP + "; " + sqlrun(COUP) + "; " + CLEAN,
     [chk('coupons 가 시스템 버전 표다', "[ \"$(mariadb -N -e \"SELECT table_type FROM information_schema.tables WHERE table_schema='shop' AND table_name='coupons'\" 2>/dev/null)\" = 'SYSTEM VERSIONED' ]"),
      chk('7번 쿠폰의 지금 값과 예전 값이 모두 남아 있다',
          f"[ {val('SELECT rate FROM coupons WHERE id = 7')} = 30 ] && [ {val(f'SELECT COUNT(*) FROM coupons FOR SYSTEM_TIME ALL WHERE id = 7 AND rate = {R7}')} -ge 1 ]"),
      chk('다른 쿠폰은 그대로다', f"[ {val('SELECT COUNT(*) FROM coupons')} = 20 ] && [ {val('SELECT SUM(rate) FROM coupons WHERE id <> 7')} = {sum(5 + i % 4 * 5 for i in range(1, 21) if i != 7)} ]")])

# ---------------------------------------------------------------- 2 지난 값 읽기
HB = history('base')
def price_at(i, ts_day):
    # 11-ts_day 12:00 의 값: 그날 10:00 까지의 변경을 반영
    p = initial()[i]['price']
    for d in range(5, min(ts_day, 25) + 1):
        if changed(i, d): p += (d % 4 + 1) * 100
    return p
TID = 47
CHANGES = sum(1 for d in range(5, 26) if changed(TID, d))
assert CHANGES >= 2
CNT = sum(1 for i in range(1, 201) if any(changed(i, d) for d in range(5, 26)))
b.nt('지난 시점의 가격과 바뀐 횟수 읽기',
     ENV + f'고객 문의: "11월 15일 정오에 `P{TID:03d}`(id {TID}) 가격이 얼마였나요?"\n\n'
     f'`/tmp/q2.txt` 에 세 줄을 적으세요.\n1. 2026-11-15 12:00:00 시점의 id {TID} 가격\n2. id {TID} 의 가격이 11월 동안 **바뀐 횟수**\n'
     '3. 11월 동안 가격이 **한 번이라도 바뀐 상품 수**',
     INTRO_HINT + ' 바뀐 횟수는 버전 수에서 하나를 빼면 됩니다.',
     f"mariadb -N shop -e \"SELECT price FROM products FOR SYSTEM_TIME AS OF '2026-11-15 12:00:00' WHERE id = {TID}\" > /tmp/q2.txt\n"
     f"mariadb -N shop -e 'SELECT COUNT(*) - 1 FROM products FOR SYSTEM_TIME ALL WHERE id = {TID}' >> /tmp/q2.txt\n"
     "mariadb -N shop -e 'SELECT COUNT(*) FROM (SELECT id FROM products FOR SYSTEM_TIME ALL GROUP BY id HAVING COUNT(*) > 1) t' >> /tmp/q2.txt\n"
     "cat /tmp/q2.txt\n\n"
     "# AS OF t 는 row_start <= t < row_end 인 버전, 곧 그 시각에 유효했던 행을 돌려준다.\n"
     "# 버전이 둘 이상인 id 가 한 번이라도 바뀐 상품이다",
     SETUP(HB),
     [chk('15일 정오의 가격이 맞다', f"[ \"$(sed -n 1p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = {price_at(TID, 15)} ]"),
      chk('바뀐 횟수가 맞다', f"[ \"$(sed -n 2p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = {CHANGES} ]"),
      chk('바뀐 상품 수가 맞다', f"[ \"$(sed -n 3p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = {CNT} ]")])

# ---------------------------------------------------------------- 3 잘못된 UPDATE 되돌리기
HU = history('update')
EXP3 = {i: dict(r) for i, r in HU.state.items()}
for i, r in EXP3.items():
    if r['cat'] == 'kbd': r['price'] = HU.snap['before_bad'][i]['price']
b.nt('잘못된 대량 UPDATE 를 이력에서 되돌리기',
     ENV + '11월 28일 **오후 3시 넘어** 누군가 가격 일괄 입력 도구를 잘못 돌려 키보드(`category = \'kbd\'`) 가격이 모두 `1000` 으로 덮어써졌습니다. 같은 날 그 **전**(키보드 두 개 할인)과 **후**(마우스 가격 조정)에도 정상 변경이 있었습니다.\n\n'
     '백업은 쓰지 말고, 표의 이력에서 키보드 가격을 **잘못 바뀌기 직전 값**으로 되돌리세요. 그날의 정상 변경은 그대로 남아야 합니다.',
     INTRO_HINT + ' "3시 넘어" 는 정확한 시각이 아닙니다. 이력에서 잘못된 버전이 시작된 시각(`row_start`)을 먼저 찾고, 그 직전 시점의 표와 지금 표를 id 로 조인해 UPDATE 하세요.',
     "mariadb shop -e \"SELECT id, price, row_start, row_end FROM products FOR SYSTEM_TIME ALL\n"
     "  WHERE category = 'kbd' AND row_start >= '2026-11-28' ORDER BY row_start\"   # 15:20:00 할인, 15:27:41 모두 1000\n"
     "mariadb shop -e \"\nUPDATE products p\n  JOIN (SELECT id, price FROM products FOR SYSTEM_TIME AS OF '2026-11-28 15:27:40') old USING (id)\n"
     "   SET p.price = old.price\n WHERE p.category = 'kbd'\"\n\n"
     "# 15:00 처럼 이르게 잡으면 15:20 의 정상 할인까지 사라지고, 15:30 처럼 늦게 잡으면 이미 1000 이 된 값을 읽는다. 사고 버전의 row_start 바로 앞 시각을 써야 한다.\n"
     "# 되돌린 UPDATE 도 이력으로 남으므로, 나중에 '언제 되돌렸나' 까지 표에서 볼 수 있다",
     SETUP(HU),
     [chk('키보드 가격이 잘못 바뀌기 직전 값이고, 다른 상품과 재고는 그대로다', f"[ {val(DIG_SQL)} = {digest(EXP3)} ]")])

# ---------------------------------------------------------------- 4 지운 행 되살리기
HD = history('delete')
EXP4 = {i: dict(r) for i, r in HD.state.items()}
# 지운 시각 직전 값 = 15:45 변경까지 반영한 상태
HD2 = history('update')
for i in HD.gone: EXP4[i] = dict(HD2.state[i])
NGONE = len(HD.gone)
b.nt('실수로 지운 행만 되살리기',
     ENV + '11월 28일 **오후 4시쯤** 다른 표에 하려던 `DELETE ... WHERE stock < 3` 을 `products` 에 잘못 실행해 상품 여러 개가 사라졌습니다. '
     '그 뒤 4시 30분에는 정상 작업으로 단종 상품 하나를 지우고 새 상품 하나를 넣었습니다.\n\n'
     '실수로 지운 상품만 지워지기 직전 값(가격·재고 모두) 그대로 되살리세요. 정상 작업의 결과는 남아야 합니다. `/tmp/q4.txt` 에는 되살린 상품 수를 적으세요.',
     INTRO_HINT + ' 지워진 행은 이력에서 `row_end` 가 지운 시각인 버전으로 남습니다. 그 시각을 찾고, 그 직전 시점에는 있었는데 지금은 없는 행을 `INSERT ... SELECT` 로 넣으세요.',
     "mariadb shop -e \"SELECT row_end, COUNT(*) FROM products FOR SYSTEM_TIME ALL\n"
     "  WHERE row_end >= '2026-11-28' AND id NOT IN (SELECT id FROM products) GROUP BY row_end\"   # 16:02:13 여러 개, 16:30:00 한 개\n"
     "mariadb shop -e \"\nINSERT INTO products (id, name, category, price, stock)\n"
     "SELECT id, name, category, price, stock FROM products FOR SYSTEM_TIME AS OF '2026-11-28 16:02:12'\n"
     " WHERE id IN (SELECT id FROM products FOR SYSTEM_TIME ALL WHERE row_end = '2026-11-28 16:02:13')\"\n"
     "mariadb -N shop -e \"SELECT COUNT(*) FROM products FOR SYSTEM_TIME ALL WHERE row_end = '2026-11-28 16:02:13'\" > /tmp/q4.txt\n\n"
     "# 'AS OF 16:00 에는 있었고 지금은 없는 행' 으로 넣으면 16:30 에 정상으로 지운 단종 상품까지 살아난다. 지운 시각으로 정확히 골라야 한다.\n"
     "# 시스템 버전 표에서는 DELETE 도 행을 없애지 않고 row_end 를 닫을 뿐이라, 지운 행이 이력에 그대로 남는다",
     SETUP(HD),
     [chk('실수로 지운 상품이 직전 값으로 돌아왔고, 정상 작업의 결과는 남아 있다', f"[ {val(DIG_SQL)} = {digest(EXP4)} ]"),
      chk('되살린 상품 수가 맞다', f"[ \"$(sed -n 1p /tmp/q4.txt 2>/dev/null | tr -d ' \\r')\" = {NGONE} ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('AS OF 가 고르는 버전',
         'id 1 의 가격이 `100`(11-01 09:00 부터)에서 `150`(11-10 09:00 부터)으로 바뀌었습니다. `FOR SYSTEM_TIME AS OF \'2026-11-10 09:00:00\'` 로 id 1 을 읽으면?',
         '과제 설명에 적힌 AS OF 규칙에서 구간의 양 끝을 따져 보세요.',
         ['150 한 행', '100 한 행', '100 과 150 두 행', '행이 없다'], 0,
         'AS OF t 는 `row_start <= t < row_end` 인 버전을 고릅니다. 100 버전은 row_end 가 11-10 09:00 이라 끝을 포함하지 않으므로 빠지고, 150 버전은 그 시각에 시작하므로 들어갑니다. '
         '그래서 같은 시각에 두 버전이 함께 나오거나 아무것도 안 나오는 일은 없습니다.')
b.choice('오래된 이력 지우기',
         '자주 바뀌는 시스템 버전 표가 커져서, 1년이 지난 이력은 지우려 합니다. 맞는 방법은?',
         '보통 DELETE 가 시스템 버전 표에서 무엇을 하는지 떠올려 보세요.',
         ["DELETE HISTORY FROM 표 BEFORE SYSTEM_TIME '1년 전 시각' 을 실행한다",
          "DELETE FROM 표 WHERE row_end < '1년 전 시각' 으로 끝난 버전을 지운다",
          'OPTIMIZE TABLE 로 표를 다시 만들면 끝난 버전이 함께 정리된다',
          'ALTER TABLE 표 DROP SYSTEM VERSIONING 을 했다가 다시 켠다'], 0,
         '정해진 시각 이전 이력만 골라 지우는 기본 방법은 `DELETE HISTORY ... BEFORE SYSTEM_TIME` 입니다(권한 `DELETE HISTORY` 필요. 이력을 시간별 파티션에 나눠 두었다면 오래된 파티션을 지우는 방법도 있다). 보통 DELETE 는 지금 유효한 행에만 적용되고, 지운 행도 이력으로 남깁니다. '
         'OPTIMIZE 는 이력을 건드리지 않고, 버전을 껐다 켜면 1년 안의 이력까지 모두 사라집니다.')
b.fill('지난 시점의 표 읽기',
       '11월 15일 정오의 표를 읽는 문장을 완성하세요.',
       '특정 시각에 유효했던 버전을 고르는 키워드입니다.',
       "SELECT id, price FROM products\n  FOR SYSTEM_TIME {0} '2026-11-15 12:00:00';",
       ['AS OF', 'BEFORE', 'UNTIL', 'ALL', 'SINCE'], [0],
       '`FOR SYSTEM_TIME AS OF 시각` 은 그 시각에 유효했던 버전으로 표를 보여 줍니다. 구간은 `FROM a TO b`·`BETWEEN a AND b`, 모든 버전은 `ALL`(시각 없이)로 씁니다. `BEFORE` 는 `DELETE HISTORY` 에서만 쓰고, `UNTIL`·`SINCE` 는 없는 키워드입니다.')
b.order('잘못된 UPDATE 를 이력에서 되돌리는 순서',
        '3번 과제처럼 "오후 3시 넘어" 생긴 잘못된 UPDATE 를 되돌리는 순서로 놓으세요.',
        '각 단계가 앞 단계에서 무엇을 알아내야 할 수 있는지 따져 보세요.',
        ['사고 직전 시각으로 AS OF 조회해 되돌릴 값이 맞는지 확인한다',
         'FOR SYSTEM_TIME ALL 로 잘못된 버전이 시작된 정확한 시각을 찾는다',
         '지금 표와 AS OF 결과를 id 로 조인해 UPDATE 한다',
         '되돌린 뒤 그날의 정상 변경이 남아 있는지 이력과 비교한다'], [1, 0, 2, 3],
        '어림한 시각으로는 그 전후의 정상 변경을 함께 되돌리거나 놓치므로, 먼저 이력에서 사고 버전의 row_start 를 찾습니다. 그 직전 시각의 값을 확인한 다음 조인 UPDATE 로 되돌리고, 마지막으로 정상 변경이 남았는지 봅니다.')

if __name__ == '__main__':
    preview(b)
