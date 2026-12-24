import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1118: 시스템 설계 단원 79(데이터 확장과 일관성) 실습 3 — 1057 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터) + 결정 카드 "계속 (겹침 피해 천천히)". 단원 79 는 실습 26.7%(835·1057 의 8문제).
# 비교한 세트: 786·831(퀴즈: 샤딩 키·뜨거운 샤드·두 샤드 송금·이메일 조회 표), 835(복제본 읽기), 1057(DROP PARTITION·가지치기·이메일 조회 표·뜨거운 키·송금 마저 끝내기),
#   91·59(퀴즈·설정 파일: auto_increment_increment/offset), 800·758(SEQUENCE 를 다른 목적으로 씀). 겹치지 않게:
#   디렉터리 기반 라우팅으로 판매자 하나를 다른 샤드로 옮기기, 샤드마다 상위 N 을 뽑아 합치면 틀리는 전체 순위 고치기,
#   샤드 사이에 겹치지 않는 주문 번호 만들기(방식은 자유, 동작으로 채점), 옮긴 데이터를 원본과 대조해 틀린 줄 고치기를 다룬다.
# 샌드박스 linux-db(etude-linux + MariaDB 10.6, python3). 샤드는 한 MariaDB 안의 데이터베이스 sh1·sh2·sh3 로 흉내 낸다.
# 학습자는 root. 값은 실행마다 무작위이고 기대값은 /srv/.lab* 에 남긴다(위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(py, post=''):
    # 공통 정리 뒤 python 으로 SQL 을 만들어 넣는다
    return (DBUP + "; rm -rf /srv/app /srv/.lab* /tmp/top5.txt /tmp/diff_ids.txt; mkdir -p /srv/app; "
            "mariadb -e 'SET GLOBAL auto_increment_increment=1, GLOBAL auto_increment_offset=1; "
            "DROP DATABASE IF EXISTS sh1; DROP DATABASE IF EXISTS sh2; DROP DATABASE IF EXISTS sh3; DROP DATABASE IF EXISTS meta' && "
            + put('/srv/.lab_g.py', py) + " && python3 /srv/.lab_g.py > /srv/.lab_g.sql && mariadb < /srv/.lab_g.sql; rc=$?; rm -f /srv/.lab_g.py /srv/.lab_g.sql; " + (post + "; " if post else "") + "exit $rc")

def q(db, sql):
    return f'"$(mariadb -N {db} -e "{sql}" 2>/dev/null)"'

b = SetBuilder(1118, '나눈 샤드 운영하기 실습: 판매자 하나 다른 샤드로 옮기기, 샤드 전체 순위, 겹치지 않는 주문 번호, 옮긴 데이터 대조',
               '샤드로 나눈 진짜 MariaDB 데이터베이스를 다룹니다. 라우팅 표를 따라 판매자 하나를 다른 샤드로 옮기고, 샤드마다 상위 몇 개만 뽑아 합치면 틀리는 전체 순위를 바로잡고, '
               '샤드끼리 겹치지 않는 주문 번호를 만들고, 옮긴 데이터를 원본과 줄 단위로 대조해 틀린 줄을 고칩니다.',
               'linux-db', '시스템 설계', 79, 0, '🗂️',
               [{"title": "MariaDB: INSERT ... SELECT", "url": "https://mariadb.com/kb/en/insert-select/"},
                {"title": "MariaDB: CREATE SEQUENCE", "url": "https://mariadb.com/kb/en/create-sequence/"},
                {"title": "MariaDB: AUTO_INCREMENT", "url": "https://mariadb.com/kb/en/auto_increment/"},
                {"title": "Designing Data-Intensive Applications, ch.6 Partitioning", "url": "https://dataintensive.net/"}], 1118)
b.use_case = '샤드 하나만 뜨거워 판매자를 옮기거나, 샤드를 합친 리포트 순위가 이상하거나, 샤드끼리 주문 번호가 겹칠 때 직접 고칠 수 있어요.'

# ---------- 1 판매자 하나 옮기기
G1 = r'''import random
r = random.Random()
hot = r.choice([1, 3, 5, 7, 9, 11, 13, 15, 17, 19])
print("CREATE DATABASE meta; CREATE DATABASE sh1; CREATE DATABASE sh2;")
print("CREATE TABLE meta.shard_dir (seller_id INT PRIMARY KEY, shard VARCHAR(8) NOT NULL);")
for s in (1, 2):
    print(f"CREATE TABLE sh{s}.orders (id BIGINT PRIMARY KEY, seller_id INT NOT NULL, amount INT NOT NULL, created DATE NOT NULL, KEY (seller_id));")
nid = {1: 1000000, 2: 2000000}
rows = {1: [], 2: []}
for seller in range(1, 21):
    s = 1 if seller % 2 else 2
    print(f"INSERT INTO meta.shard_dir VALUES ({seller}, 'sh{s}');")
    for _ in range(r.randint(400, 600) if seller == hot else r.randint(20, 60)):
        nid[s] += r.randint(1, 3)
        rows[s].append(f"({nid[s]},{seller},{r.randint(1, 500) * 100},'2026-{r.randint(1, 11):02d}-{r.randint(1, 28):02d}')")
for s in (1, 2):
    for i in range(0, len(rows[s]), 200):
        print(f"INSERT INTO sh{s}.orders VALUES " + ",".join(rows[s][i:i + 200]) + ";")
open("/srv/.lab_hot", "w").write(f"{hot}\n")
'''
SIG = "SELECT CONCAT(COUNT(*),':',COALESCE(SUM(CRC32(CONCAT_WS(',',id,seller_id,amount,created))),0)) FROM orders"

b.nt('뜨거운 판매자 하나를 다른 샤드로 옮기기',
     '판매자 주문은 `meta.shard_dir` 표(판매자 번호 → 샤드 이름)를 보고 샤드 `sh1`·`sh2` 의 `orders` 표에 나뉘어 있습니다. '
     '`sh1` 에 있는 판매자 하나가 행사로 주문이 몰려 `sh1` 만 바쁩니다.\n\n'
     '1. `sh1` 에서 주문이 가장 많은 판매자를 찾으세요.\n'
     '2. 그 판매자의 주문을 **하나도 빠뜨리거나 바꾸지 않고** `sh2.orders` 로 옮기고, `meta.shard_dir` 가 그 판매자를 `sh2` 로 가리키게 하고, `sh1` 에서는 지우세요.\n\n'
     '다른 판매자의 주문과 라우팅은 그대로 둡니다. 주문 번호는 이미 샤드 사이에 겹치지 않습니다.',
     '`SELECT seller_id, COUNT(*) FROM sh1.orders GROUP BY seller_id ORDER BY 2 DESC LIMIT 1` 로 찾습니다. 데이터베이스가 달라도 한 서버 안이므로 '
     '`INSERT INTO sh2.orders SELECT * FROM sh1.orders WHERE seller_id = N` 으로 복사할 수 있습니다. 복사 → 건수 대조 → 라우팅 바꾸기 → 원본 지우기 순서로 합니다.',
     "H=$(mariadb -N -e 'SELECT seller_id FROM sh1.orders GROUP BY seller_id ORDER BY COUNT(*) DESC LIMIT 1'); echo $H\n"
     "mariadb -e \"INSERT INTO sh2.orders SELECT * FROM sh1.orders WHERE seller_id=$H\"\n"
     "mariadb -N -e \"SELECT (SELECT COUNT(*) FROM sh1.orders WHERE seller_id=$H), (SELECT COUNT(*) FROM sh2.orders WHERE seller_id=$H)\"   # 같아야 한다\n"
     "mariadb -e \"UPDATE meta.shard_dir SET shard='sh2' WHERE seller_id=$H\"\n"
     "mariadb -e \"DELETE FROM sh1.orders WHERE seller_id=$H\"\n\n"
     "# 라우팅을 바꾸기 전에 원본을 지우면 그 사이 조회가 빈 결과를 본다. 복사 → 대조 → 라우팅 → 원본 삭제 순서여야 어느 순간에도 데이터가 한 곳엔 있다\n"
     "# 실제 운영에서는 복사하는 동안 들어온 쓰기를 따라잡으려고 잠깐 그 판매자 쓰기를 멈추거나 양쪽에 함께 쓴다",
     setup(G1, f'H=$(cat /srv/.lab_hot); mariadb -N sh1 -e "{SIG} WHERE seller_id=$H" > /srv/.lab_sig_hot; '
           f'mariadb -N sh1 -e "{SIG} WHERE seller_id<>$H" > /srv/.lab_sig_1; mariadb -N sh2 -e "{SIG}" > /srv/.lab_sig_2'),
     [chk('뜨거운 판매자의 주문이 모두 그대로 sh2 에 있고 sh1 에는 없다',
          f'H=$(cat /srv/.lab_hot); [ {q("sh1", "SELECT COUNT(*) FROM orders WHERE seller_id=$H")} = 0 ] && '
          f'[ {q("sh2", SIG + " WHERE seller_id=$H")} = "$(cat /srv/.lab_sig_hot)" ]'),
      chk('라우팅 표가 그 판매자만 sh2 로 바꿨다',
          f'H=$(cat /srv/.lab_hot); [ {q("meta", "SELECT shard FROM shard_dir WHERE seller_id=$H")} = sh2 ] && '
          f'[ {q("meta", "SELECT COUNT(*) FROM shard_dir WHERE seller_id<>$H AND shard=IF(seller_id%2,\'sh1\',\'sh2\')")} = 19 ]'),
      chk('다른 판매자의 주문은 그대로다',
          f'H=$(cat /srv/.lab_hot); [ {q("sh1", SIG + " WHERE seller_id<>$H")} = "$(cat /srv/.lab_sig_1)" ] && [ {q("sh2", SIG + " WHERE seller_id<>$H")} = "$(cat /srv/.lab_sig_2)" ]')])

# ---------- 2 샤드 전체 순위
G2 = r'''import random
r = random.Random()
sellers = list(range(101, 131)); r.shuffle(sellers)
x, y = sellers[0], sellers[1]
stars = [sellers[2 + 5 * k: 7 + 5 * k] for k in range(3)]
tot = {}
used = set()
def amt(lo, hi):
    while True:
        v = r.randint(lo, hi) * 10
        if v not in used:
            used.add(v); return v
print("CREATE DATABASE sh1; CREATE DATABASE sh2; CREATE DATABASE sh3;")
oid = 0
for s in (1, 2, 3):
    print(f"CREATE TABLE sh{s}.orders (id BIGINT PRIMARY KEY, seller_id INT NOT NULL, amount INT NOT NULL);")
    per = {}
    for v in sellers:
        if v == x: per[v] = amt(500, 550)
        elif v == y: per[v] = amt(440, 490)
        elif v in stars[s - 1]: per[v] = amt(900, 1000)
        else: per[v] = r.randint(1, 30) * 10
    rows = []
    for v, total in per.items():
        tot[v] = tot.get(v, 0) + total
        parts = r.randint(2, 5); left = total
        for i in range(parts):
            a = left if i == parts - 1 else r.randint(1, max(1, left // (parts - i)))
            left -= a; oid += 1
            rows.append(f"({s * 1000000 + oid},{v},{a})")
    print(f"INSERT INTO sh{s}.orders VALUES " + ",".join(rows) + ";")
'''
TOP5_BAD = r'''#!/bin/sh
# 판매자 매출 상위 5 (샤드 세 개를 합친 전체 순위). 출력: "판매자번호 매출합계" 를 매출 큰 순서로 5줄
# 샤드마다 상위 5명을 뽑아 모은 뒤 다시 상위 5명을 고른다
for s in sh1 sh2 sh3; do
  mariadb -N $s -e "SELECT seller_id, SUM(amount) t FROM orders GROUP BY seller_id ORDER BY t DESC LIMIT 5"
done | awk '{t[$1]+=$2} END {for (k in t) print k, t[k]}' | sort -k2,2nr -k1,1n | head -5
'''
TRUE5 = ("SELECT seller_id, SUM(amount) t FROM (SELECT seller_id, amount FROM sh1.orders UNION ALL SELECT seller_id, amount FROM sh2.orders "
         "UNION ALL SELECT seller_id, amount FROM sh3.orders) u GROUP BY seller_id ORDER BY t DESC, seller_id LIMIT 5")

b.nt('샤드를 합친 매출 순위가 틀리다',
     '주문은 주문 번호로 샤드 `sh1`·`sh2`·`sh3` 에 나뉘어 있어서, 한 판매자의 주문이 세 샤드에 흩어져 있습니다. '
     '`/srv/app/top5.sh` 는 **세 샤드를 합친 판매자 매출 상위 5명**을 `판매자번호 매출합계` 형식으로 매출 큰 순서대로(같으면 판매자 번호가 작은 쪽 먼저) 5줄 출력해야 합니다. '
     '그런데 재무팀이 직접 더해 본 1위 판매자가 이 리포트에는 아예 없다고 합니다.\n\n'
     '`/srv/app/top5.sh`(`sh` 로 실행합니다)를 고쳐 **언제 실행해도** 맞는 전체 순위를 출력하게 하세요(주문이 더 들어와도 맞아야 합니다).',
     '샤드마다 상위 5명만 뽑으면, 모든 샤드에서 6위쯤인 판매자는 어느 샤드에서도 뽑히지 않아 합계에서 빠집니다. 판매자별 합계는 **모든 샤드의 모든 판매자**를 더한 뒤에 순위를 매겨야 합니다. '
     '한 서버 안이므로 `UNION ALL` 로 세 샤드를 모아 `GROUP BY` 해도 되고, 샤드마다 `GROUP BY` 한 전체 결과를 awk 로 더해도 됩니다.',
     "sh /srv/app/top5.sh\n"
     "cat > /srv/app/top5.sh <<'EOF'\n#!/bin/sh\n"
     "# 샤드마다 판매자별 합계를 '전부' 받아 더한 뒤 순위를 매긴다\n"
     "for s in sh1 sh2 sh3; do\n  mariadb -N $s -e \"SELECT seller_id, SUM(amount) FROM orders GROUP BY seller_id\"\n"
     "done | awk '{t[$1]+=$2} END {for (k in t) print k, t[k]}' | sort -k2,2nr -k1,1n | head -5\nEOF\n"
     "sh /srv/app/top5.sh\n\n"
     "# 샤드마다 상위 N 만 받아 합치는 방식은 '한 판매자의 데이터가 한 샤드에만 있을 때'(판매자 번호로 나눴을 때)만 맞다\n"
     "# 데이터가 크면 샤드마다 부분 합계를 미리 쌓아 두거나(집계 테이블), 분석용 저장소로 모아서 순위를 매긴다",
     setup(G2, put('/srv/app/top5.sh', TOP5_BAD) + "; chmod +x /srv/app/top5.sh"),
     [chk('지금 데이터로 전체 상위 5명이 맞게 나온다',
          f'[ "$(sh /srv/app/top5.sh 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//")" = "$(mariadb -N -e "{TRUE5}" | tr -s " \\t" "  ")" ]'),
      chk('주문이 더 들어와도 맞는 순위가 나온다',
          'n=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); v=$((101 + n % 30)); a=$((2000 + n % 500)); '
          'mariadb -e "INSERT INTO sh1.orders VALUES (9900001, $v, $a); INSERT INTO sh2.orders VALUES (9900002, $v, $a); INSERT INTO sh3.orders VALUES (9900003, 131, 99999)"; '
          f'o=$(sh /srv/app/top5.sh 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//"); e=$(mariadb -N -e "{TRUE5}" | tr -s " \\t" "  "); '
          'mariadb -e "DELETE FROM sh1.orders WHERE id=9900001; DELETE FROM sh2.orders WHERE id=9900002; DELETE FROM sh3.orders WHERE id=9900003"; [ -n "$o" ] && [ "$o" = "$e" ]')])

# ---------- 3 겹치지 않는 주문 번호
G3 = r'''import random
r = random.Random()
print("CREATE DATABASE sh1; CREATE DATABASE sh2;")
for s in (1, 2):
    print(f"CREATE TABLE sh{s}.orders (id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY, seller_id INT NOT NULL, amount INT NOT NULL);")
    rows = ",".join(f"({r.randint(1, 50)},{r.randint(1, 500) * 100})" for _ in range(r.randint(300, 400)))
    print(f"INSERT INTO sh{s}.orders (seller_id, amount) VALUES {rows};")
'''
NEWIDS = ('mariadb -N -e "SELECT COUNT(*) FROM (SELECT id FROM sh1.orders WHERE seller_id=999 UNION ALL SELECT id FROM sh2.orders WHERE seller_id=999) n '
          'JOIN (SELECT id FROM sh1.orders UNION ALL SELECT id FROM sh2.orders) a ON a.id = n.id"')

b.nt('두 샤드의 주문 번호가 겹친다',
     '샤드 `sh1`·`sh2` 의 `orders.id` 가 각자 `AUTO_INCREMENT` 로 1 부터 올라가서, 두 샤드를 모으는 분석 작업에서 같은 주문 번호가 두 번 나옵니다. '
     '이미 만든 번호는 그대로 두고, **앞으로 두 샤드에서 새로 만드는 주문 번호가 서로, 그리고 이미 있는 번호와도 겹치지 않게** 하세요.\n\n'
     '앱은 지금처럼 `INSERT INTO orders (seller_id, amount) VALUES (...)` 로 번호 없이 넣습니다(앱 코드는 못 바꿉니다). '
     '이 실습에서는 두 샤드가 한 MariaDB 서버 안에 있어서 서버 전체 변수(`auto_increment_increment`)로는 두 샤드를 다르게 나눌 수 없습니다.',
     '방법은 여럿입니다. 샤드마다 번호 구간을 나누거나(`ALTER TABLE ... AUTO_INCREMENT = 시작값`), 샤드마다 `CREATE SEQUENCE ... START WITH .. INCREMENT BY 2` 를 만들고 '
     '`id` 의 기본값을 `NEXTVAL(시퀀스)` 로 바꿔 홀짝으로 나눌 수 있습니다(이때 `AUTO_INCREMENT` 는 떼어 냅니다). 시작값은 지금 최댓값보다 커야 합니다.',
     "mariadb -N -e 'SELECT MAX(id) FROM sh1.orders; SELECT MAX(id) FROM sh2.orders'\n"
     "# 방법 1: 구간 나누기. 둘 다 두 샤드의 기존 최댓값보다 위에서 시작해야 한다\n"
     "# (sh1 을 지금 번호에서 이어 가면, sh1 최댓값이 sh2 최댓값보다 작을 때 곧 sh2 에 이미 있는 번호와 겹친다)\n"
     "mariadb -e 'ALTER TABLE sh1.orders AUTO_INCREMENT = 1000000000; ALTER TABLE sh2.orders AUTO_INCREMENT = 2000000000'\n"
     "# 방법 2: 홀짝 시퀀스\n"
     "#   CREATE SEQUENCE sh1.order_id START WITH 1001 INCREMENT BY 2;  CREATE SEQUENCE sh2.order_id START WITH 1002 INCREMENT BY 2;\n"
     "#   ALTER TABLE sh1.orders MODIFY id BIGINT NOT NULL DEFAULT NEXTVAL(sh1.order_id);  (sh2 도 같게)\n"
     "mariadb -e 'INSERT INTO sh1.orders (seller_id, amount) VALUES (1, 100); INSERT INTO sh2.orders (seller_id, amount) VALUES (1, 100)'\n"
     "mariadb -N -e 'SELECT MAX(id) FROM sh1.orders; SELECT MAX(id) FROM sh2.orders'\n\n"
     "# 구간 나누기는 간단하지만 한 샤드가 구간을 다 쓰면 다시 나눠야 한다. 홀짝(간격·시작점)은 샤드 수가 바뀌면 다시 정해야 한다\n"
     "# 샤드 수와 무관하게 하려면 시간+샤드번호+순번을 묶은 64비트 번호(스노플레이크 방식)를 앱이나 번호 발급 서비스에서 만든다",
     setup(G3, 'mariadb -N -e "SELECT MAX(id) FROM sh1.orders" > /srv/.lab_m1; mariadb -N -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\',\',id,seller_id,amount))) FROM sh1.orders" > /srv/.lab_n1; mariadb -N -e "SELECT MAX(id) FROM sh2.orders" > /srv/.lab_m2; mariadb -N -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\',\',id,seller_id,amount))) FROM sh2.orders" > /srv/.lab_n2'),
     [chk('새 주문은 번호 없이 넣어도 두 샤드에서 서로·기존 번호와 겹치지 않는다',
          'v=""; for i in 1 2 3; do v="$v INSERT INTO sh1.orders (seller_id, amount) VALUES (999, 1); INSERT INTO sh2.orders (seller_id, amount) VALUES (999, 1);"; done; '
          'v="$v INSERT INTO sh1.orders (seller_id, amount) SELECT 999, 1 FROM sh1.seq_1_to_1000; INSERT INTO sh2.orders (seller_id, amount) SELECT 999, 1 FROM sh2.seq_1_to_1000;"; '
          'mariadb -e "$v" 2>/dev/null; ok=1; '
          '[ "$(mariadb -N -e "SELECT (SELECT COUNT(*) FROM sh1.orders WHERE seller_id=999) + (SELECT COUNT(*) FROM sh2.orders WHERE seller_id=999)")" = 2006 ] || ok=0; '
          f'[ "$({NEWIDS})" = 2006 ] || ok=0; '
          'mariadb -e "DELETE FROM sh1.orders WHERE seller_id=999; DELETE FROM sh2.orders WHERE seller_id=999"; [ $ok = 1 ]'),
      chk('이미 있던 주문 번호는 바뀌지 않았다',
          'for n in 1 2; do [ "$(mariadb -N -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\',\',id,seller_id,amount))) FROM sh$n.orders WHERE id <= $(cat /srv/.lab_m$n)")" = "$(cat /srv/.lab_n$n)" ] || exit 1; done')])

# ---------- 4 옮긴 데이터 대조
G4 = r'''import random
r = random.Random()
H = r.randint(1, 20)
print("CREATE DATABASE sh1; CREATE DATABASE sh3;")
for s in (1, 3):
    print(f"CREATE TABLE sh{s}.orders (id BIGINT PRIMARY KEY, seller_id INT NOT NULL, amount INT NOT NULL, status VARCHAR(12) NOT NULL, KEY (seller_id));")
src = []; oid = 5000
for v in range(1, 21):
    for _ in range(r.randint(150, 250) if v == H else r.randint(10, 30)):
        oid += r.randint(1, 4)
        src.append([oid, v, r.randint(1, 500) * 100, r.choice(["paid", "paid", "shipped", "done"])])
def ins(db, rows):
    for i in range(0, len(rows), 200):
        print(f"INSERT INTO {db}.orders VALUES " + ",".join(f"({a},{b},{c},'{d}')" for a, b, c, d in rows[i:i + 200]) + ";")
ins("sh1", src)
hot = [list(x) for x in src if x[1] == H]
# 복사본: 빠진 줄, 복사 뒤 원본에서 바뀐 줄(금액·상태), 복사 뒤 원본에서 지워진 줄
k = r.randint(2, 4); c = r.randint(2, 4); d = r.randint(1, 3)
pick = r.sample(range(len(hot)), k + c + d)
missing = [hot[i][0] for i in pick[:k]]
changed = [hot[i][0] for i in pick[k:k + c]]
deleted = [hot[i][0] for i in pick[k + c:]]
copy = [list(x) for x in hot if x[0] not in missing]
ins("sh3", copy)
for i in changed:
    if r.random() < 0.5: print(f"UPDATE sh1.orders SET amount=amount+100 WHERE id={i};")
    else: print(f"UPDATE sh1.orders SET status='refunded' WHERE id={i};")
for i in deleted:
    print(f"DELETE FROM sh1.orders WHERE id={i};")
# sh3 에는 원래 다른 판매자(번호 21~25) 주문도 있다
other = []
for v in range(21, 26):
    for _ in range(r.randint(10, 20)):
        oid += r.randint(1, 4); other.append([oid, v, r.randint(1, 500) * 100, "paid"])
ins("sh3", other)
open("/srv/.lab_h", "w").write(f"{H}\n")
open("/srv/.lab_diff", "w").write("\n".join(str(x) for x in sorted(missing + changed + deleted)) + "\n")
'''
SIG4 = "SELECT CONCAT(COUNT(*),':',COALESCE(SUM(CRC32(CONCAT_WS(',',id,seller_id,amount,status))),0)) FROM orders"

b.nt('옮겨 둔 판매자 데이터를 원본과 대조해 맞추기',
     '판매자 하나(`/srv/app/seller.txt` 의 번호)의 주문을 `sh1.orders` 에서 새 샤드 `sh3.orders` 로 미리 복사해 두었습니다. 복사 작업이 중간에 몇 번 재시작됐고, '
     '복사한 뒤에도 원본에서 주문이 바뀌거나(금액·상태) 지워졌습니다. 라우팅을 바꾸기 전에 대조해야 합니다.\n\n'
     '1. 그 판매자 주문 중 **원본(sh1)과 복사본(sh3)이 다른 주문 번호**(복사본에 없는 것, 내용이 다른 것, 원본에서 지워졌는데 복사본에만 남은 것)를 한 줄에 하나씩 `/tmp/diff_ids.txt` 에 쓰세요.\n'
     '2. `sh3` 에서 그 판매자의 주문이 원본과 **똑같아지게** 고치세요. `sh1` 은 건드리지 말고, `sh3` 에 있는 다른 판매자(21~25번) 주문도 그대로 둡니다.',
     '같은 서버 안이므로 두 데이터베이스를 JOIN 할 수 있습니다. 원본에만 있거나 내용이 다른 것은 `sh1.orders s LEFT JOIN sh3.orders c ON c.id = s.id` 에서 '
     '`c.id IS NULL OR (s.amount, s.status) <> (c.amount, c.status)`, 복사본에만 있는 것은 방향을 바꿔 `s.id IS NULL` 로 찾습니다. '
     '고칠 때는 `REPLACE INTO sh3.orders SELECT ...` 와 `DELETE` 를 씁니다.',
     "H=$(cat /srv/app/seller.txt)\n"
     "mariadb -N -e \"\n"
     "  SELECT s.id FROM sh1.orders s LEFT JOIN sh3.orders c ON c.id = s.id\n"
     "   WHERE s.seller_id = $H AND (c.id IS NULL OR s.amount <> c.amount OR s.status <> c.status)\n"
     "  UNION\n"
     "  SELECT c.id FROM sh3.orders c LEFT JOIN sh1.orders s ON s.id = c.id\n"
     "   WHERE c.seller_id = $H AND s.id IS NULL\n"
     "  ORDER BY 1\" > /tmp/diff_ids.txt\n"
     "cat /tmp/diff_ids.txt\n"
     "mariadb sh3 -e \"REPLACE INTO sh3.orders SELECT * FROM sh1.orders WHERE seller_id = $H;\n"
     "  DELETE c FROM sh3.orders c LEFT JOIN sh1.orders s ON s.id = c.id WHERE c.seller_id = $H AND s.id IS NULL\"\n\n"
     "# 건수만 맞춰 보면 '빠진 줄 2개 + 남은 줄 2개' 처럼 서로 상쇄돼 놓친다. 주문 번호로 맞대어 내용까지 비교해야 한다\n"
     "# 큰 표는 구간별 체크섬(예: id 범위마다 SUM(CRC32(...)))을 먼저 비교해 다른 구간만 줄 단위로 본다",
     setup(G4, f'mariadb -N sh1 -e "{SIG4}" > /srv/.lab_s1; mariadb -N sh3 -e "{SIG4} WHERE seller_id>20" > /srv/.lab_s3; cp /srv/.lab_h /srv/app/seller.txt'),
     [chk('다른 주문 번호를 정확히 적었다',
          '[ "$(grep -o "[0-9]\\+" /tmp/diff_ids.txt 2>/dev/null | sort -n | uniq)" = "$(cat /srv/.lab_diff)" ]'),
      chk('sh3 의 그 판매자 주문이 원본과 똑같다',
          f'H=$(cat /srv/.lab_h); [ {q("sh3", SIG4 + " WHERE seller_id=$H")} = {q("sh1", SIG4 + " WHERE seller_id=$H")} ] && '
          f'[ {q("sh1", "SELECT COUNT(*) FROM orders WHERE seller_id=$H")} -gt 100 ]'),
      chk('원본과 다른 판매자 주문은 그대로다',
          f'[ {q("sh1", SIG4)} = "$(cat /srv/.lab_s1)" ] && [ {q("sh3", SIG4 + " WHERE seller_id>20")} = "$(cat /srv/.lab_s3)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''mariadb -e 'SELECT seller_id, COUNT(*) FROM sh1.orders GROUP BY seller_id ORDER BY 2 DESC LIMIT 3'

# 주문이 가장 많은 판매자를 복사하고, 두 샤드의 건수가 같은지 본다
mariadb -e "INSERT INTO sh2.orders SELECT * FROM sh1.orders WHERE seller_id = 7"
mariadb -e "SELECT COUNT(*) FROM sh1.orders WHERE seller_id = 7; SELECT COUNT(*) FROM sh2.orders WHERE seller_id = 7"

# 같으면 라우팅을 바꾸고, 그다음에 원본을 지운다
mariadb -e "UPDATE meta.shard_dir SET shard = 'sh2' WHERE seller_id = 7"
mariadb -e "DELETE FROM sh1.orders WHERE seller_id = 7"

# 라우팅을 바꾸기 전에 원본을 지우면 그 사이 조회가 빈 결과를 본다. 복사 → 대조 → 라우팅 → 원본 삭제 순서여야 어느 순간에도 데이터가 한 곳엔 있다
# 실제 운영에서는 복사하는 동안 들어온 쓰기를 따라잡으려고 잠깐 그 판매자 쓰기를 멈추거나 양쪽에 함께 쓴다''',
    2: '''sh /srv/app/top5.sh

# 샤드마다 상위 5명만 받지 말고(LIMIT 5) 모두 받아서 더한 뒤 순위를 매긴다
```edit /srv/app/top5.sh
 #!/bin/sh
-# 판매자 매출 상위 5 (샤드 세 개를 합친 전체 순위). 출력: "판매자번호 매출합계" 를 매출 큰 순서로 5줄
-# 샤드마다 상위 5명을 뽑아 모은 뒤 다시 상위 5명을 고른다
+# 샤드마다 판매자별 합계를 '전부' 받아 더한 뒤 순위를 매긴다
 for s in sh1 sh2 sh3; do
-  mariadb -N $s -e "SELECT seller_id, SUM(amount) t FROM orders GROUP BY seller_id ORDER BY t DESC LIMIT 5"
+  mariadb -N $s -e "SELECT seller_id, SUM(amount) FROM orders GROUP BY seller_id"
 done | awk '{t[$1]+=$2} END {for (k in t) print k, t[k]}' | sort -k2,2nr -k1,1n | head -5
```

sh /srv/app/top5.sh

# 샤드마다 상위 N 만 받아 합치는 방식은 '한 판매자의 데이터가 한 샤드에만 있을 때'(판매자 번호로 나눴을 때)만 맞다
# 데이터가 크면 샤드마다 부분 합계를 미리 쌓아 두거나(집계 테이블), 분석용 저장소로 모아서 순위를 매긴다''',
})

if __name__ == '__main__':
    preview(b)
