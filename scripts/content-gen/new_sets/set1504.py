import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1464 import boot, put
# 세트 1504: 메시지 큐 분야 단원 150(CDC 와 아웃박스), 세트 1483 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1 (실습 71%).
# 근거: 2026-12-22 조정자 지시(linux-db MariaDB binlog CDC 3, 1464·1483 과 다른 각도).
# 비교한 세트: 1123(binlog ROW·FULL 로 설정 바꾸기·커넥터 계정 권한·binlog → c/u/d·저장된 위치부터 이어 읽기), 1464(MINIMAL 이미지·큰 트랜잭션 찾기(행 수 최대 GTID)·
#   중간 DDL 열 번호·GTID 오프셋 → 파일·위치·릴레이 인덱스·시계 순서), 1483·1110(아웃박스), 1202(Connect 장애 출력), 68(CDC 퀴즈),
#   DB 분야 508·742·772(시각·위치로 binlog 재생 PITR, --rewrite-db 빈칸), 513(PURGE 로 binlog 정리 기초).
#   그래서 지시 후보 가운데 binlog_row_image(1464:1)·GTID 위치(1464:4)·큰 트랜잭션(1464:2)·시각 구간 재생(508·772)은 빼고, CDC 에서만 드러나는 새 각도를 골랐다:
#   1 전역 binlog_format 을 ROW 로 바꿔도 이미 열린 세션은 STATEMENT 로 계속 써서 커넥터가 못 받는 변경(1123:1 은 설정 바꾸기 자체),
#   2 Annotate_rows 로 특정 행을 지운 원래 SQL 과 GTID 찾기, 3 MyISAM 표는 롤백해도 행과 행 이벤트가 남는 유령 변경(1483:1 은 앱의 아웃박스 유령),
#   4 TRUNCATE 는 DDL 이라 행 삭제 이벤트가 없다(정리 작업을 고쳐 지운 행마다 이벤트), 5 활성 소비자들의 오프셋을 보고 지워도 되는 binlog 만 PURGE(513 은 개수로 정리).
#   객관식은 MIXED 형식과 CDC, 빈칸은 커넥터처럼 원격으로 binlog 읽기.
# 이 이미지(MariaDB 10.6.23)에서 확인한 것: SET SESSION binlog_format=STATEMENT 세션의 UPDATE 는 ROW 서버에서도 '#' 없는 문장으로 찍힌다.
#   MyISAM 표의 INSERT 는 트랜잭션을 ROLLBACK 해도 표에 남고 binlog 에 따로 커밋된 Write_rows 로 찍힌다. TRUNCATE TABLE 은 'GTID ... ddl' Query 이벤트 하나다.
#   binlog_annotate_row_events 는 기본 켜짐이라 행 이벤트 앞에 '#Q> 원래 SQL' 이 붙는다. InnoDB 트랜잭션의 GTID 이벤트에는 thread_id 가 없다.
# 샌드박스 linux-db(MariaDB 10.6, mysqld_safe). 기대값은 /var/tmp/.lab_* (위협 모델 안). 공통 boot 는 set1464 (binlog ROW, shop.orders·crm.orders 를 새로 만든다).

L = '/srv/lab'
POS = 'f=$(mariadb -N -e "SHOW MASTER STATUS" | cut -f1); p=$(mariadb -N -e "SHOW MASTER STATUS" | cut -f2); '
SINCE = 'cd /var/lib/mysql && mariadb-binlog -v --base64-output=DECODE-ROWS --start-position=$p $f'
KILL = "pkill -f '^sh /srv/lab/' 2>/dev/null || true\n"

# 1: 재고 앱이 연결 하나를 열어 둔 채 1초마다 재고를 바꾼다. 앱이 붙은 뒤에 전역 형식을 ROW 로 바꿨다
APP1 = '''#!/bin/sh
# 재고 앱: DB 연결 하나를 열어 두고 1초마다 재고를 바꾼다
while true; do
  echo "UPDATE shop.stock SET qty = qty - 1 WHERE sku = 'A$(( $(od -An -N1 -tu1 /dev/urandom) % 5 ))';"
  sleep 1
done | mariadb
'''
CTL1 = '''#!/bin/sh
# 재고 앱 켜기·끄기. 사용: sh /srv/lab/app_ctl.sh start|stop|restart
P=/srv/lab/stock_app.pid
stop() { [ -f $P ] && kill -9 -$(cat $P) 2>/dev/null; rm -f $P; }
start() { setsid sh /srv/lab/stock_app.sh > /srv/lab/stock_app.log 2>&1 < /dev/null & echo $! > $P; }
case "$1" in
  start) start ;;
  stop) stop ;;
  restart) stop; sleep 0.5; start ;;
  *) echo "usage: $0 start|stop|restart"; exit 1 ;;
esac
'''
S1 = boot('FULL', KILL + put(f'{L}/stock_app.sh', APP1) + '\n' + put(f'{L}/app_ctl.sh', CTL1) + r'''
mariadb -e "CREATE TABLE shop.stock(sku VARCHAR(10) PRIMARY KEY, qty INT); INSERT INTO shop.stock VALUES ('A0',1000),('A1',1000),('A2',1000),('A3',1000),('A4',1000)"
# 지난주: 서버는 STATEMENT 였고, 그때 앱이 붙었다
mariadb -e "SET GLOBAL binlog_format = STATEMENT"
sh /srv/lab/app_ctl.sh start
sleep 2.5
# 어제: 운영자가 설정 파일(90-cdc.cnf)과 전역 값을 ROW 로 바꿨다. 서버는 다시 띄우지 않았다
mariadb -e "SET GLOBAL binlog_format = ROW"
mariadb shop -e "INSERT INTO orders VALUES ($B, 'new', 10); UPDATE orders SET st = 'paid' WHERE id = $B"
sleep 1.5
echo $(( $(date +%s) - $(mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Uptime'" | cut -f2) )) > /var/tmp/.lab_boot''')

# 2: 주문 400건에 여러 사람이 바꾸고 지웠다. 그중 한 주문이 사라졌는데 어느 문장이 지웠는지 찾는다
S2 = boot('FULL', KILL + r'''mariadb shop -e "INSERT INTO orders SELECT $B + seq, ELT(1 + seq % 5, 'new','paid','cancel','hold','pending'), (seq * 37) % 1000 FROM seq_1_to_400"
python3 - $B <<'EOF'
import random, subprocess, sys
B = int(sys.argv[1])
def run(sql):
    return subprocess.run(["mariadb", "-N", "shop", "-e", sql], capture_output=True, text=True, check=True).stdout.split()
lo = random.randint(100, 300)
cands = [
    "DELETE FROM orders WHERE st = 'cancel' AND amt < %d" % random.randint(200, 500),
    "DELETE FROM orders WHERE st IN ('hold', 'pending') AND amt BETWEEN %d AND %d" % (lo, lo + random.randint(150, 300)),
    "DELETE FROM orders WHERE id BETWEEN %d AND %d" % (B + random.randint(50, 150), B + random.randint(160, 260)),
    "DELETE FROM orders WHERE st = 'new' AND amt > %d" % random.randint(600, 900),
]
random.shuffle(cands)
target = None
for sql in cands:
    before = set(int(x) for x in run("SELECT id FROM orders"))
    out = run(sql + "; SELECT @@last_gtid")
    gone = sorted(before - set(int(x) for x in run("SELECT id FROM orders")))
    run("UPDATE orders SET amt = amt + 1 WHERE id = %d" % (B + random.randint(1, 400)))
    # 이 문장만 지운 주문 하나를 고른다(다른 문장이 같은 행을 지울 수는 없다: 지운 행은 다시 없다)
    if target is None and gone:
        target = (random.choice(gone), out[-1], sql)
# 여러 문장을 한 트랜잭션에 묶은 정리도 하나 있다
run("BEGIN; DELETE FROM orders WHERE st = 'paid' AND amt < 60; UPDATE orders SET st = 'hold' WHERE st = 'new' AND amt < 80; COMMIT")
open("/var/tmp/.lab_target", "w").write("%d\n" % target[0])
open("/var/tmp/.lab_ans", "w").write("%s\n%s\n" % (target[1], target[2]))
EOF
[ -s /var/tmp/.lab_ans ] && cp /var/tmp/.lab_target /srv/lab/missing.txt''')

# 3: 쿠폰 표만 MyISAM. 결제가 실패해 롤백해도 쿠폰 행이 남는다
CHECKOUT3 = '''#!/bin/sh
# 주문하기: 주문과 쿠폰을 한 트랜잭션으로 넣는다. 사용: sh /srv/lab/checkout.sh 주문번호 ok|fail (fail 은 결제 실패라 롤백)
[ "$2" = ok ] && END=COMMIT || END=ROLLBACK
mariadb shop -e "START TRANSACTION; INSERT INTO orders VALUES ($1, 'new', 30); INSERT INTO coupons VALUES ('C$1', $1, 5); $END;"
'''
S3 = boot('FULL', KILL + put(f'{L}/checkout.sh', CHECKOUT3) + r'''
mariadb shop -e "CREATE TABLE coupons(code VARCHAR(12) PRIMARY KEY, order_id INT, amt INT) ENGINE=MyISAM"
: > /var/tmp/.lab_valid
for i in $(seq 1 24); do
  if [ $(( RANDOM % 3 )) = 0 ]; then r=fail; else r=ok; echo "C$((B+i))" >> /var/tmp/.lab_valid; fi
  sh /srv/lab/checkout.sh $((B+i)) $r
done
[ "$(mariadb -N shop -e 'SELECT COUNT(*) FROM coupons')" = 24 ]''')

# 4: 밤 정리 작업. 표 넷 가운데 몇 개는 TRUNCATE 로 비운다(어느 것인지는 문제마다 다르다)
S4 = boot('FULL', KILL + r'''for t in cart_items sessions search_tmp login_fail; do
  mariadb shop -e "CREATE TABLE $t(id INT PRIMARY KEY, v VARCHAR(20)); INSERT INTO $t SELECT seq, CONCAT('$t-', seq) FROM seq_1_to_$(( 20 + RANDOM % 30 ))"
done
T=$(printf 'cart_items\nsessions\nsearch_tmp\nlogin_fail\n' | shuf -n $(( 1 + RANDOM % 3 )))
{ echo '#!/bin/sh'; echo '# 밤 정리 작업: 하루 지난 임시 데이터를 비운다 (CDC 로 검색 색인·캐시에 이어진다)'
  for t in cart_items sessions search_tmp login_fail; do
    if echo "$T" | grep -qx $t; then echo "mariadb shop -e 'TRUNCATE TABLE $t'"; else echo "mariadb shop -e 'DELETE FROM $t'"; fi
  done; echo 'echo "nightly cleanup done"'; } > /srv/lab/nightly.sh
sh /srv/lab/nightly.sh > /dev/null''')

# 5: binlog 파일 7개와 소비자 셋. 활성 소비자의 오프셋은 문제마다 다르다
OFFS = r'''for i in 1 2 3 4 5 6; do
  mariadb shop -e "INSERT INTO orders SELECT $B + $i * 1000 + seq, 'new', seq FROM seq_1_to_50"; mariadb -e 'FLUSH BINARY LOGS'
done
mariadb shop -e "INSERT INTO orders VALUES ($B, 'new', 1)"
mkdir -p /srv/cdc
off() { f=mysql-bin.00000$2; s=$(stat -c %s /var/lib/mysql/$f); echo "{\"file\": \"$f\", \"pos\": $(( 256 + RANDOM % (s - 256) ))}" > /srv/cdc/$1.offset; }
A=$(( 3 + RANDOM % 3 )); C=$(( A + RANDOM % (8 - A) )); [ $C -gt 7 ] && C=7
if [ $(( RANDOM % 2 )) = 0 ]; then off search $A; off billing $C; else off search $C; off billing $A; fi
off audit $(( 1 + RANDOM % 2 ))
cat > /srv/cdc/consumers.conf <<EOF
# 이 서버의 binlog 를 읽는 CDC 소비자. 이름  상태  오프셋 파일
search   active   /srv/cdc/search.offset
billing  active   /srv/cdc/billing.offset
audit    retired  /srv/cdc/audit.offset    # 2026-12-01 폐기: 감사 데이터는 이제 billing 이 함께 보낸다
EOF
echo mysql-bin.00000$A > /var/tmp/.lab_first
'''
S5 = boot('FULL', KILL + OFFS)

b = SetBuilder(1504, '로그 기반 CDC 손연습 2: ROW 로 바꿨는데 빠지는 변경, 행을 지운 원래 SQL, 롤백해도 남는 MyISAM 변경, 이벤트 없는 TRUNCATE, 소비자 오프셋에 맞춘 binlog 정리',
               '로그 기반 CDC 를 운영하며 만나는 binlog 의 함정을 진짜 MariaDB 로 해 봅니다. 전역 설정을 ROW 로 바꿨는데도 이미 열린 연결의 변경이 커넥터에 안 나오는 까닭을 찾고, '
               '사라진 행을 지운 원래 SQL 을 binlog 에서 찾고, 롤백해도 표와 binlog 에 남는 MyISAM 변경과 행 이벤트를 남기지 않는 TRUNCATE 를 고치고, '
               '소비자들의 오프셋을 보고 지워도 되는 binlog 만 지웁니다.',
               'linux-db', '메시지 큐', 150, 139, '🔁',
               [{"title": "MariaDB: Binary Log Formats", "url": "https://mariadb.com/kb/en/binary-log-formats/"},
                {"title": "MariaDB: Annotate_rows_log_event (binlog_annotate_row_events)", "url": "https://mariadb.com/kb/en/annotate_rows_log_event/"},
                {"title": "MariaDB: mariadb-binlog options", "url": "https://mariadb.com/kb/en/mariadb-binlog-options/"},
                {"title": "MariaDB: PURGE BINARY LOGS", "url": "https://mariadb.com/kb/en/purge-binary-logs/"},
                {"title": "Debezium: MariaDB connector (binlog_format, TRUNCATE)", "url": "https://debezium.io/documentation/reference/stable/connectors/mariadb.html"}], 1504)
b.use_case = 'CDC 커넥터에 변경이 빠지거나 유령 변경이 나올 때 binlog 를 직접 읽어 원인(세션 형식, 비트랜잭션 표, TRUNCATE)을 찾아 고치고, 소비자 오프셋을 지키며 binlog 를 정리할 수 있어요.'

# 1
b.nt('ROW 로 바꿨는데도 커넥터에 안 나오는 변경',
     'CDC 커넥터는 binlog 의 **행 이벤트**만 읽습니다. 어제 운영자가 설정 파일과 `SET GLOBAL binlog_format = ROW` 로 형식을 ROW 로 바꿨고, 그 뒤로 주문(`shop.orders`) 변경은 커넥터에 잘 나옵니다. '
     f'그런데 재고 앱(`{L}/stock_app.sh`)이 1초마다 바꾸는 `shop.stock` 변경은 **여전히 하나도** 커넥터에 나오지 않습니다.\n\n'
     '원인을 찾아 **앞으로의 재고 변경이 행 이벤트로 기록되게** 하세요. DB 서버는 다른 서비스도 쓰므로 **다시 띄우면 안 됩니다**. '
     f'재고 앱은 `sh {L}/app_ctl.sh start|stop|restart` 로 다룹니다. 채점은 몇 초 동안 새로 기록되는 binlog 를 읽어 봅니다.\n\n'
     '`SELECT @@global.binlog_format`, `SHOW PROCESSLIST`, `mariadb-binlog -v --base64-output=DECODE-ROWS /var/lib/mysql/mysql-bin.000001 | tail -40` 이 도움이 됩니다. '
     '행 이벤트는 `### UPDATE ...` 꼴이고, 문장 그대로 기록된 것은 `#` 없이 SQL 이 찍힙니다.',
     '`binlog_format` 은 전역 값과 세션 값이 따로 있습니다. 세션 값은 언제 정해질까요? 재고 앱의 연결이 언제 열렸는지 보세요.',
     "mariadb -e \"SELECT @@global.binlog_format; SHOW PROCESSLIST\"\n"
     "cd /var/lib/mysql && mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | grep -E '^(UPDATE shop.stock|### UPDATE)' | tail -5\n"
     f"sh {L}/app_ctl.sh restart\n"
     "sleep 3; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | grep -E '^(UPDATE shop.stock|### UPDATE .shop.\\..stock.)' | tail -3\n\n"
     "# 세션의 binlog_format 은 연결할 때 전역 값을 복사한다. SET GLOBAL 은 그 뒤에 새로 연결한 세션부터 바뀌고, 이미 열린 연결은 옛 형식으로 계속 쓴다.\n"
     "# 연결 풀을 쓰는 앱은 다시 시작(또는 연결 재생성)해야 한다. 커넥터는 문장 이벤트에서 행 값을 알 수 없어 그 변경을 놓친다",
     S1,
     [chk('서버를 다시 띄우지 않고, 새 재고 변경이 행 이벤트로만 기록된다',
          '[ -s /var/tmp/.lab_boot ] && b0=$(cat /var/tmp/.lab_boot) && b1=$(( $(date +%s) - $(mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Uptime\'" | cut -f2) )) && '
          '[ $(( b1 - b0 )) -le 3 ] && [ $(( b0 - b1 )) -le 3 ] && ' + POS + 'sleep 3.5 && out=$(' + SINCE + ') && '
          'echo "$out" | grep -q "^### UPDATE \\`shop\\`.\\`stock\\`" && ! echo "$out" | grep -qi "^UPDATE shop.stock"')])

# 2
b.nt('사라진 주문을 지운 원래 SQL 찾기',
     '검색 색인을 채우는 CDC 소비자가 오늘 주문 하나에 삭제 이벤트를 받았는데, 고객은 그 주문을 취소한 적이 없다고 합니다. '
     '사라진 주문 번호는 `/srv/lab/missing.txt` 에 있습니다. 오늘 여러 사람이 `shop.orders` 에 지우기 문장을 돌렸습니다.\n\n'
     '이 주문을 지운 변경을 binlog 에서 찾아 `/tmp/culprit.txt` 에 두 줄로 쓰세요.\n'
     '1. 첫 줄: 그 변경이 든 트랜잭션의 GTID (예: `0-41-12`)\n'
     '2. 둘째 줄: 그 행을 지운 **원래 SQL 문장 그대로**(예: `DELETE FROM orders WHERE ...`)\n\n'
     '`shop.orders` 의 열 순서는 `id`, `st`, `amt` 입니다. binlog 는 `/var/lib/mysql/mysql-bin.000001` 하나입니다.',
     '행 이벤트에는 바뀐 행 값만 있고 SQL 은 없지만, 이 서버는 행 이벤트 앞에 원래 문장을 주석으로 붙여 둡니다(`#Q>` 로 시작하는 줄). '
     '`grep -n` 으로 그 주문의 `@1=번호` 줄을 찾고, 위로 올라가며 가장 가까운 `#Q>` 줄과 `GTID` 줄을 보세요.',
     f"id=$(cat {L}/missing.txt)\n"
     "cd /var/lib/mysql\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | awk -v id=$id '\n"
     "match($0, /GTID [0-9]+-[0-9]+-[0-9]+/){ g=substr($0, RSTART+5, RLENGTH-5) }\n"
     "/^#Q> /{ q=substr($0, 5) }\n"
     "/^### DELETE FROM `shop`.`orders`/{ d=1; next }\n"
     "/^### (INSERT|UPDATE)/{ d=0 }\n"
     "d && $0 == \"###   @1=\" id { print g; print q; exit }' > /tmp/culprit.txt\n"
     "cat /tmp/culprit.txt\n\n"
     "# binlog_annotate_row_events(기본 켜짐)는 행 이벤트 앞에 원래 SQL 을 Annotate_rows 이벤트로 남긴다. 행 이벤트만으로는 '누가 왜' 를 알 수 없을 때 쓴다.\n"
     "# 한 트랜잭션에 문장이 여럿이면 문장마다 #Q> 가 붙으니 그 행 바로 앞의 것을 고른다. 행 값이 FULL 로 남아야 지운 행을 번호로 찾을 수 있다",
     S2,
     [chk('GTID 가 맞다', '[ -s /var/tmp/.lab_ans ] && [ "$(sed -n 1p /tmp/culprit.txt | tr -d " \\r")" = "$(sed -n 1p /var/tmp/.lab_ans)" ]'),
      chk('원래 SQL 문장이 맞다',
          '[ -s /var/tmp/.lab_ans ] && [ "$(sed -n 2p /tmp/culprit.txt | sed "s/[[:space:]]\\{1,\\}/ /g; s/^ //; s/ *;* *$//")" = "$(sed -n 2p /var/tmp/.lab_ans)" ]')])

# 3
b.nt('롤백했는데 남는 쿠폰과 유령 이벤트',
     f'주문하기(`sh {L}/checkout.sh 주문번호 ok|fail`)는 주문과 쿠폰을 한 트랜잭션으로 넣고, 결제가 실패하면(`fail`) 롤백합니다. '
     '그런데 CDC 로 쿠폰을 받는 정산 시스템에 **주문이 없는 쿠폰** 이벤트가 계속 들어오고, `shop.coupons` 표에도 그런 쿠폰이 쌓였습니다.\n\n'
     '1. 앞으로 결제가 실패하면 쿠폰도 함께 되돌아가서 **표에도 binlog 에도 남지 않게** 하세요. `checkout.sh` 는 다른 팀 것이라 고치지 않습니다.\n'
     '2. 이미 쌓인, 주문이 없는 쿠폰은 지우세요. 주문이 있는 쿠폰은 남깁니다. (지우는 변경은 CDC 로 정산 시스템에도 전해집니다.)\n\n'
     '채점은 결제 실패와 성공 주문을 하나씩 넣어 표와 새 binlog 를 봅니다. `SHOW TABLE STATUS FROM shop`, '
     '`mariadb-binlog -v --base64-output=DECODE-ROWS /var/lib/mysql/mysql-bin.000001 | grep -B3 -A6 coupons | tail -40` 이 도움이 됩니다.',
     '롤백이 되돌릴 수 있는 것은 트랜잭션을 지원하는 저장 엔진의 변경뿐입니다. 표마다 엔진이 다를 수 있습니다. binlog 에서 쿠폰 INSERT 가 어느 트랜잭션에 따로 들어 있는지 보세요.',
     "mariadb -e 'SHOW TABLE STATUS FROM shop' | cut -f1,2\n"
     "mariadb shop -e 'DELETE c FROM coupons c LEFT JOIN orders o ON o.id = c.order_id WHERE o.id IS NULL'\n"
     "mariadb shop -e 'ALTER TABLE coupons ENGINE = InnoDB'\n"
     f"sh {L}/checkout.sh 99001 fail; mariadb shop -e 'SELECT * FROM coupons WHERE order_id = 99001'\n\n"
     "# MyISAM·Aria 같은 비트랜잭션 엔진의 변경은 롤백되지 않고, binlog 에도 따로 커밋된 행 이벤트로 남아 커넥터가 그대로 내보낸다.\n"
     "# CDC 로 내보내는 표는 InnoDB 로 둔다. 쌓인 고아 행은 DELETE 로 지워야 삭제 이벤트가 나가 받는 쪽도 맞춰진다",
     S3,
     [chk('쿠폰 표 상태가 맞고 주문이 있는 쿠폰만 남았다',
          '[ -s /var/tmp/.lab_valid ] && [ "$(mariadb -N -e "SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=\'shop\' AND TABLE_NAME=\'coupons\'")" = InnoDB ] && '
          '[ "$(mariadb -N shop -e "SELECT code FROM coupons ORDER BY code" | tr "\\n" " ")" = "$(sort /var/tmp/.lab_valid | tr "\\n" " ")" ]'),
      chk('결제가 실패하면 쿠폰이 표에도 binlog 에도 남지 않는다',
          'n=$(( 900000 + 1$(date +%N | cut -c1-4) % 9000 )) && ' + POS +
          f'sh {L}/checkout.sh $n fail >/dev/null 2>&1; sh {L}/checkout.sh $((n+1)) ok >/dev/null 2>&1; out=$(' + SINCE + '); '
          'c1=$(mariadb -N shop -e "SELECT COUNT(*) FROM coupons WHERE order_id=$n"); c2=$(mariadb -N shop -e "SELECT COUNT(*) FROM coupons WHERE order_id=$((n+1))"); '
          'mariadb shop -e "DELETE FROM coupons WHERE order_id IN ($n, $((n+1))); DELETE FROM orders WHERE id IN ($n, $((n+1)))"; '
          '[ "$c1" = 0 ] && [ "$c2" = 1 ] && ! echo "$out" | grep -A3 "^### INSERT INTO \\`shop\\`.\\`coupons\\`" | grep -q "@1=.C$n."')])

# 4
b.nt('행 삭제 이벤트를 남기지 않는 밤 정리 작업',
     f'밤 정리 작업 `{L}/nightly.sh` 는 하루 지난 임시 데이터가 든 표 넷(`cart_items`, `sessions`, `search_tmp`, `login_fail`)을 비웁니다. '
     '이 표들은 CDC 로 검색 색인·캐시에 이어지는데, 정리가 돈 뒤에도 **몇몇 표의 지운 행이 색인에 그대로** 남습니다.\n\n'
     '1. 오늘 새벽 정리가 남긴 binlog 를 보고, 어느 표의 정리가 커넥터에 행 삭제를 알리지 못했는지 확인하세요.\n'
     f'2. `{L}/nightly.sh` 를 고쳐, 네 표 모두 **지운 행마다** 커넥터가 받을 삭제 이벤트가 남게 하세요. 표를 다 비운다는 결과는 그대로여야 합니다.\n\n'
     '채점은 네 표에 행을 넣고 고친 스크립트를 `sh` 로 돌린 뒤 새 binlog 를 읽어 봅니다. binlog 는 `/var/lib/mysql/mysql-bin.000001` 하나입니다.',
     'binlog 형식이 ROW 여도 모든 변경이 행 이벤트로 남지는 않습니다. 행을 하나씩 지우는 문장과, 표를 통째로 새로 만드는 문장(DDL)이 어떻게 다르게 찍히는지 보세요.',
     "cd /var/lib/mysql && mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | grep -E '^(TRUNCATE|### DELETE)' | sort | uniq -c\n"
     f"sed -i 's/TRUNCATE TABLE /DELETE FROM /' {L}/nightly.sh\n"
     f"cat {L}/nightly.sh; sh {L}/nightly.sh\n\n"
     "# TRUNCATE 는 표를 지우고 다시 만드는 DDL 이라 ROW 형식에서도 문장 하나(Query 이벤트)로만 남는다. 행을 읽는 커넥터는 어떤 행이 사라졌는지 모른다.\n"
     "# CDC 로 이어진 표는 DELETE 로 비워 행마다 삭제 이벤트를 남긴다. 행이 아주 많으면 몇천 행씩 나눠 지워 큰 트랜잭션을 피한다",
     S4,
     [chk('고친 작업을 돌리면 네 표가 비고, 지운 행마다 삭제 이벤트가 남는다',
          'k=$(( 3 + 1$(date +%N | cut -c1-3) % 5 )) && for t in cart_items sessions search_tmp login_fail; do mariadb shop -e "INSERT INTO $t SELECT 1000 + seq, \'probe\' FROM seq_1_to_$k" || exit 1; done && ' + POS +
          f'sh {L}/nightly.sh >/dev/null 2>&1; out=$(' + SINCE + '); '
          'for t in cart_items sessions search_tmp login_fail; do [ "$(mariadb -N shop -e "SELECT COUNT(*) FROM $t")" = 0 ] || exit 1; '
          '[ "$(echo "$out" | grep -c "^### DELETE FROM \\`shop\\`.\\`$t\\`")" = $k ] || exit 1; done; ! echo "$out" | grep -qiE "^(TRUNCATE|DROP|CREATE)"')])

# 5
b.nt('소비자 오프셋을 보고 지워도 되는 binlog 만 지우기',
     'DB 서버 디스크가 binlog 로 차 가고 있습니다. 이 서버의 binlog 를 읽는 CDC 소비자 목록은 `/srv/cdc/consumers.conf` 에 있고, '
     '소비자마다 **다음에 읽을 위치**(binlog 파일과 그 안의 위치)를 오프셋 파일에 저장합니다.\n\n'
     '**지금 동작하는 어떤 소비자도 더는 읽을 필요가 없는 binlog 파일만 모두** 지우세요. 소비자가 아직 읽어야 할 파일은 하나라도 지우면 안 됩니다(그 소비자는 처음부터 다시 동기화해야 합니다). '
     '파일을 `rm` 으로 지우지 말고 서버 명령으로 지우세요.\n\n'
     '`SHOW BINARY LOGS`, `PURGE BINARY LOGS TO \'파일이름\'` (그 파일 **앞의** 파일들을 지운다)을 씁니다.',
     '폐기된 소비자의 오프셋은 볼 필요가 없습니다. 동작하는 소비자 가운데 가장 뒤처진 쪽이 지금 읽고 있는 파일부터는 남겨야 합니다.',
     "cat /srv/cdc/consumers.conf; cat /srv/cdc/*.offset\n"
     "mariadb -e 'SHOW BINARY LOGS'\n"
     "first=$(awk '$2 == \"active\" {print $3}' /srv/cdc/consumers.conf | xargs cat | sed 's/.*\"file\": \"\\([^\"]*\\)\".*/\\1/' | sort | head -1)\n"
     "echo $first\n"
     "mariadb -e \"PURGE BINARY LOGS TO '$first'\"\n"
     "mariadb -e 'SHOW BINARY LOGS'\n\n"
     "# 오프셋은 '다음에 읽을 위치' 라 그 파일은 아직 필요하다. 가장 뒤처진 활성 소비자의 파일 바로 앞까지만 지운다.\n"
     "# rm 으로 지우면 binlog 색인과 어긋난다. 평소에는 binlog_expire_logs_seconds 를 가장 느린 소비자의 지연보다 넉넉하게 둔다",
     S5,
     [chk('남은 binlog 의 첫 파일이 맞다',
          '[ -s /var/tmp/.lab_first ] && [ "$(mariadb -N -e "SHOW BINARY LOGS" | head -1 | cut -f1)" = "$(cat /var/tmp/.lab_first)" ]'),
      chk('그 뒤의 파일은 하나도 빠지지 않았다',
          'a=$(cat /var/tmp/.lab_first | sed "s/.*\\.0*//") && [ -n "$a" ] && [ "$(mariadb -N -e "SHOW BINARY LOGS" | wc -l)" = $(( 8 - a )) ] && '
          'for i in $(seq $a 7); do [ -f /var/lib/mysql/mysql-bin.00000$i ] || exit 1; done')])

b.choice('MIXED 형식에 CDC 커넥터를 붙이면',
         'binlog_format 이 MIXED 인 MariaDB 에 행 이벤트만 읽는 CDC 커넥터를 붙였습니다(커넥터가 형식 검사를 하지 않는다고 칩시다). 주문 앱은 `UPDATE orders SET st=\'paid\' WHERE id=7` 같은 평범한 문장을 씁니다. 어떻게 될까요?',
         'MIXED 는 문장마다 두 형식 가운데 하나를 고릅니다. 기본으로 어느 쪽을 쓰고, 언제 다른 쪽으로 바꾸는지 떠올려 보세요.',
         ['평범한 문장은 문장 그대로 남아, 커넥터는 이 주문 변경을 행 이벤트로 받지 못한다',
          '커넥터가 붙어 있으면 서버가 알아서 모든 변경을 행으로 남겨 ROW 와 똑같이 받는다',
          '결과가 달라질 수 있는 문장만 문장으로, 나머지는 행으로 남아 이 변경은 행으로 받는다',
          '커넥터가 문장을 자기 쪽에서 다시 실행해 바뀌기 전 값과 뒤 값을 모두 만들어 받는다'], 0,
         'MIXED 는 기본으로 문장(STATEMENT) 형식으로 쓰고, `UUID()` 나 `ORDER BY` 없는 `LIMIT` 처럼 복제본에서 결과가 달라질 수 있는 "안전하지 않은" 문장만 행 형식으로 바꿉니다. '
         '그래서 평범한 UPDATE 는 문장으로 남고, 행 이벤트만 읽는 커넥터는 어떤 행이 어떤 값으로 바뀌었는지 알 수 없습니다. 반대로 적은 보기는 순서가 뒤집혔습니다. '
         '서버는 붙은 커넥터를 보고 형식을 바꾸지 않고, 커넥터는 문장을 다시 실행하지 않습니다. 그래서 CDC 커넥터는 ROW 형식(그리고 대개 FULL 이미지)을 요구합니다.')

b.fill('커넥터처럼 다른 서버의 binlog 읽기',
       'CDC 커넥터는 DB 서버의 파일을 직접 열지 않고, 복제본처럼 서버에 접속해 binlog 를 받아 읽습니다. `mariadb-binlog` 로 같은 방식을 흉내 내려 합니다. 빈칸을 고르세요.',
       '이 도구는 기본으로 로컬 파일 경로를 읽습니다. 접속 정보를 주는 것만으로는 바뀌지 않고, 받는 곳을 바꾸는 옵션이 따로 있습니다.',
       'mariadb-binlog {0} --host=db1 --user=cdc --password -v --base64-output=DECODE-ROWS mysql-bin.000007',
       ['--read-from-remote-server', '--to-last-log', '--raw', '--stop-never'], [0],
       '`--read-from-remote-server`(줄여서 `-R`)를 주면 뒤의 이름을 로컬 파일이 아니라 서버의 binlog 로 보고, 복제 프로토콜로 받아 읽습니다(계정에 REPLICATION SLAVE 권한이 필요합니다). '
       '`--to-last-log` 는 그 뒤의 binlog 까지 이어 읽고, `--raw` 는 해석하지 않고 원본 그대로 파일로 저장하며, `--stop-never` 는 끝에 닿아도 기다리며 계속 받습니다. '
       '이 셋은 모두 원격 읽기와 함께 쓰는 옵션이라 그것만으로는 서버에서 받지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/lab/missing.txt

# GTID, 원래 SQL(#Q>), 그 번호의 행만 순서대로 본다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | grep -E 'GTID [0-9]|^#Q>|@1=1764$'

# @1=1764 바로 위의 DELETE 문장과 그 위의 GTID 를 적는다(처음 넣은 INSERT 는 아니다)
cat > /tmp/culprit.txt <<'EOF'
0-41-8
DELETE FROM orders WHERE st = 'cancel' AND amt < 318
EOF

# binlog_annotate_row_events(기본 켜짐)는 행 이벤트 앞에 원래 SQL 을 Annotate_rows 이벤트로 남긴다. 행 이벤트만으로는 '누가 왜' 를 알 수 없을 때 쓴다.
# 한 트랜잭션에 문장이 여럿이면 문장마다 #Q> 가 붙으니 그 행 바로 앞의 것을 고른다. 행 값이 FULL 로 남아야 지운 행을 번호로 찾을 수 있다''',
    4: EX + '''# 표 넷 가운데 TRUNCATE 한 줄만 남은 표는 어느 행이 지워졌는지 알 수 없다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.000001 | grep -E '^(TRUNCATE|### DELETE)' | sort | uniq -c

# 그 표도 행마다 삭제 이벤트가 남는 DELETE 로 비운다. 내 파일에 TRUNCATE 가 여러 줄이면 모두 바꾼다
```edit /srv/lab/nightly.sh
-mariadb shop -e 'TRUNCATE TABLE cart_items'
+mariadb shop -e 'DELETE FROM cart_items'
 mariadb shop -e 'DELETE FROM sessions'
 mariadb shop -e 'DELETE FROM search_tmp'
 mariadb shop -e 'DELETE FROM login_fail'
```

sh /srv/lab/nightly.sh

# TRUNCATE 는 표를 지우고 다시 만드는 DDL 이라 ROW 형식에서도 문장 하나(Query 이벤트)로만 남는다. 행을 읽는 커넥터는 어떤 행이 사라졌는지 모른다.
# CDC 로 이어진 표는 DELETE 로 비워 행마다 삭제 이벤트를 남긴다. 행이 아주 많으면 몇천 행씩 나눠 지워 큰 트랜잭션을 피한다''',
    5: EX + '''# active 인 소비자들의 오프셋 파일만 견준다. 폐기한(retired) 소비자는 뺀다
cat /srv/cdc/consumers.conf
tail -n +1 /srv/cdc/*.offset
mariadb -e 'SHOW BINARY LOGS'

# 가장 뒤처진 소비자가 읽을 mysql-bin.000003 앞까지만 지운다
mariadb -e "PURGE BINARY LOGS TO 'mysql-bin.000003'"
mariadb -e 'SHOW BINARY LOGS'

# 오프셋은 '다음에 읽을 위치' 라 그 파일은 아직 필요하다. 가장 뒤처진 활성 소비자의 파일 바로 앞까지만 지운다.
# rm 으로 지우면 binlog 색인과 어긋난다. 평소에는 binlog_expire_logs_seconds 를 가장 느린 소비자의 지연보다 넉넉하게 둔다'''
})

if __name__ == '__main__':
    preview(b)
