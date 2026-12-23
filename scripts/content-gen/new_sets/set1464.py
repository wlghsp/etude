import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1464: 메시지 큐 분야 단원 150(CDC 와 아웃박스), 세트 1123 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1 (실습 75%).
# 근거: 2026-12-17 사용자 "분야 내용이 많이 안 채워진 것 같은데 채워 주도록" (코디네이터 전달). 단원 150 은 68(퀴즈)·1110·1123·1202·1207 뿐이다.
# 비교한 세트: 1123(binlog ROW·FULL 설정, 커넥터 계정 권한, binlog → c/u/d 이벤트, 파일·위치 오프셋부터 이어 읽기), 1110(한 트랜잭션에 쓰기, 릴레이, 중복 없는 재전송,
#   보낸 행 정리, 키로 파티션, 릴레이 지연), 1202(Connect 상태·내부 토픽·지워진 binlog), 1207(Kafka 트랜잭션), 68(CDC 개념 퀴즈), 742(MINIMAL 퀴즈·-vv).
#   새 각도: MINIMAL 이미지라 before 값이 없는 변경을 처음부터 상태를 쌓아 되살리기, 커넥터를 막은 큰 트랜잭션(행 수와 이벤트 수가 다름) 찾기,
#   중간 DDL 로 열 번호가 바뀐 뒤 스키마 맞추기, GTID 오프셋을 파일·위치로 바꾸기(10.6 mariadb-binlog 는 GTID 시작을 못 받음),
#   릴레이 폴링 쿼리에 맞는 인덱스, 시계가 다른 앱 서버 때문에 created_at 순서로 보내면 깨지는 aggregate 순서.
# 샌드박스 linux-db(MariaDB 10.6, mysqld_safe 로 띄움). 기대값은 /var/tmp/.lab_* (학습자가 root 라 읽을 수 있지만 위협 모델 안).

CNFD = '/etc/mysql/mariadb.conf.d'
L = '/srv/lab'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def boot(image, body):
    """서버를 binlog ROW·image 로 다시 띄우고 shop·crm 을 새로 만든 뒤 body(bash)를 실행한다."""
    script = r'''umask 022
mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done
rm -f ''' + CNFD + r'''/9*.cnf /var/tmp/.lab_* /tmp/*.txt; rm -rf /srv/lab /srv/cdc; mkdir -p /srv/lab /srv/cdc
printf '[mysqld]\nlog_bin=/var/lib/mysql/mysql-bin\nserver_id=41\nbinlog_format=ROW\nbinlog_row_image=''' + image + r'''\n' > ''' + CNFD + r'''/90-cdc.cnf
chmod 644 ''' + CNFD + r'''/90-cdc.cnf
setsid nohup mysqld_safe </dev/null >/dev/null 2>&1 &
for i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done
mariadb -e 'RESET MASTER; DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS crm; CREATE DATABASE shop; CREATE DATABASE crm;
CREATE TABLE shop.orders(id INT PRIMARY KEY, st VARCHAR(10), amt INT); CREATE TABLE crm.orders LIKE shop.orders' || exit 1
B=$(( RANDOM % 8000 + 1000 ))
''' + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


FILES = "$(sed 's#.*/##' /var/lib/mysql/mysql-bin.index)"
DEC = "cd /var/lib/mysql && mariadb-binlog -v --base64-output=DECODE-ROWS " + FILES

b = SetBuilder(1464, 'CDC·아웃박스 장애 손연습: MINIMAL 이미지의 빠진 이전 값, 커넥터를 막은 큰 트랜잭션, 중간에 바뀐 스키마, GTID 오프셋, 릴레이 인덱스와 순서',
               '로그 기반 CDC 와 폴링 아웃박스를 운영하다 만나는 일을 진짜 MariaDB 로 해 봅니다. binlog 에 바뀌기 전 값이 없을 때 상태 변화를 되살리고, '
               '커넥터를 오래 붙잡은 큰 트랜잭션을 찾고, 중간에 열이 생긴 표의 변경 이벤트를 맞는 열로 읽고, GTID 로 저장된 위치를 binlog 파일·위치로 바꿉니다. '
               '아웃박스 쪽에서는 릴레이 폴링 쿼리에 맞는 인덱스를 달고, 앱 서버 시계 차이로 깨진 이벤트 순서를 바로잡습니다.',
               'linux-db', '메시지 큐', 150, 0, '🔁',
               [{"title": "MariaDB: binlog_row_image", "url": "https://mariadb.com/kb/en/replication-and-binary-log-system-variables/#binlog_row_image"},
                {"title": "MariaDB: Global Transaction ID", "url": "https://mariadb.com/kb/en/gtid/"},
                {"title": "MariaDB: mariadb-binlog options", "url": "https://mariadb.com/kb/en/mariadb-binlog-options/"},
                {"title": "Debezium: Outbox Event Router", "url": "https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html"}], 1464)
b.use_case = 'CDC 커넥터가 이상한 이벤트를 내거나 멈췄을 때 binlog 를 직접 읽어 원인을 찾고, 폴링 아웃박스 릴레이를 빠르고 순서 있게 고칠 수 있어요.'

# 1 MINIMAL 이미지: 처음부터 상태를 쌓아 이전 값 되살리기
S1 = boot('MINIMAL', r'''mariadb <<SQL
INSERT INTO shop.orders VALUES ($B+1,'new',10),($B+2,'new',20),($B+3,'new',30);
UPDATE shop.orders SET st='paid' WHERE id=$B+1;
UPDATE shop.orders SET amt=amt+5 WHERE id=$B+2;
INSERT INTO crm.orders VALUES ($B+1,'lead',0);
FLUSH BINARY LOGS;
UPDATE shop.orders SET st='new', amt=31 WHERE id=$B+3;
UPDATE shop.orders SET st='shipped' WHERE id=$B+1;
INSERT INTO shop.orders VALUES ($B+4,'paid',40);
UPDATE crm.orders SET st='won' WHERE id=$B+1;
UPDATE shop.orders SET st='cancel' WHERE id IN ($B+2,$B+4);
DELETE FROM shop.orders WHERE id=$B+3;
SQL
printf '%s new paid\n%s paid shipped\n%s new cancel\n%s paid cancel\n' $((B+1)) $((B+1)) $((B+2)) $((B+4)) > /var/tmp/.lab_t1''')

b.nt('MINIMAL binlog 에서 주문 상태 변화 되살리기',
     '정산팀이 "주문 상태가 무엇에서 무엇으로 바뀌었는지" 이벤트를 원합니다. 그런데 이 서버는 `binlog_row_image=MINIMAL` 이라, UPDATE 행 이벤트에는 '
     '**키(`@1`)와 문장이 바꾼 열만** 남고 바뀌기 전 값은 없습니다. 지난 일은 설정을 바꿔도 되돌릴 수 없으니, binlog 를 **처음부터**(표가 비어 있던 때부터) 따라가며 상태를 쌓아 되살립니다.\n\n'
     '`shop.orders`(열 순서: `id`, `st`, `amt`)에서 `st` 가 **실제로 다른 값으로 바뀐** UPDATE 만, 일어난 순서대로 `/tmp/transitions.txt` 에 한 줄에 하나씩 쓰세요.\n\n'
     '- 형식: `id 이전상태 새상태` (따옴표 없이, 예: `1201 new paid`)\n'
     '- `st` 를 건드리지 않은 UPDATE, 같은 값으로 다시 쓴 UPDATE 는 넣지 않습니다. 다른 DB 의 같은 이름 표도 넣지 않습니다.',
     '`mariadb-binlog -v --base64-output=DECODE-ROWS 파일...` 로 모든 binlog 파일(`/var/lib/mysql/mysql-bin.index` 순서)을 읽습니다. '
     'INSERT 의 `### SET` 아래 `@2` 가 처음 상태입니다. MINIMAL UPDATE 는 `### WHERE` 아래에 `@1` 만, `### SET` 아래에 바꾼 열만 있습니다. '
     'awk 에서 `id → 지금 상태` 를 배열에 기억해 두면 됩니다.',
     "cd /var/lib/mysql\nmariadb-binlog -v --base64-output=DECODE-ROWS $(sed 's#.*/##' mysql-bin.index) | grep -A6 'shop`.`orders' | head -40\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS $(sed 's#.*/##' mysql-bin.index) | awk '\n"
     "/^### (INSERT INTO|UPDATE|DELETE FROM) /{op=$2; t=($NF==\"`shop`.`orders`\"); part=\"\"; next}\n"
     "!t {next}\n"
     "/^### (SET|WHERE)$/{part=$2; next}\n"
     "/^###   @1=/{ if (op==\"INSERT\" || part==\"WHERE\") { id=$0; sub(/.*@1=/, \"\", id) }; next }\n"
     "/^###   @2=/{ v=$0; sub(/.*@2=/, \"\", v); gsub(/\\047/, \"\", v)\n"
     "  if (op==\"INSERT\") st[id]=v\n"
     "  else if (op==\"UPDATE\" && part==\"SET\") { if (st[id]!=v) print id, st[id], v; st[id]=v } }' > /tmp/transitions.txt\n"
     "cat /tmp/transitions.txt\n\n"
     "# MINIMAL 은 binlog 를 작게 하지만, 커넥터가 보내는 UPDATE 이벤트의 before 가 비어 '무엇에서 바뀌었나'를 받는 쪽이 알 수 없다\n"
     "# 처음부터 다시 쌓는 방법은 binlog 가 처음부터 남아 있을 때만 된다. 상태 변화가 필요하면 커넥터를 붙이기 전에 FULL 로 바꿔 둔다",
     S1,
     [chk('st 가 실제로 바뀐 UPDATE 만 순서대로, 이전·새 상태와 함께 담겼다',
          '[ -f /tmp/transitions.txt ] && [ "$(sed "s/[[:space:]]\\{1,\\}/ /g; s/ $//" /tmp/transitions.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t1)" ]')])

# 2 커넥터를 막은 큰 트랜잭션
S2 = boot('FULL', r'''for k in 0 1 2 3 4; do mariadb shop -e "INSERT INTO orders SELECT seq, 'new', seq % 90 FROM seq_$((k*400+1))_to_$((k*400+400))"; done
mariadb -e 'FLUSH BINARY LOGS'
BIG=$(( 600 + RANDOM % 900 ))
G=$(mariadb -N shop -e "UPDATE orders SET st='hold' WHERE id <= $BIG; SELECT @@last_gtid")
{ echo 'BEGIN;'; for i in $(seq 1 60); do echo "UPDATE orders SET amt=amt+1 WHERE id=$((1500 + i));"; done; echo 'COMMIT;'; } | mariadb shop
mariadb crm -e "INSERT INTO orders SELECT seq, 'lead', 0 FROM seq_1_to_450"
mariadb shop -e "BEGIN; UPDATE orders SET amt=0; ROLLBACK"
mariadb -e 'FLUSH BINARY LOGS'
D=$(( 100 + RANDOM % 400 ))
mariadb shop -e "DELETE FROM orders WHERE id > $(( 2000 - D ))"
echo "$G $BIG" > /var/tmp/.lab_t2''')

SOL2 = (DEC + " | awk '\n"
                  "match($0, /GTID [0-9]+-[0-9]+-[0-9]+/){ g=substr($0, RSTART+5, RLENGTH-5) }\n"
                  "/^# Number of rows: /{ n[g]+=$NF; e[g]++ }\n"
                  "END{ for (k in n) print k, n[k], e[k] }' | sort -k2,2nr | head -5    # GTID 행수 문장수\n"
                  + DEC + " | awk '\n"
                  "match($0, /GTID [0-9]+-[0-9]+-[0-9]+/){ g=substr($0, RSTART+5, RLENGTH-5) }\n"
                  "/^# Number of rows: /{ n[g]+=$NF }\n"
                  "END{ for (k in n) print k, n[k] }' | sort -k2,2nr | head -1 > /tmp/bigtx.txt\ncat /tmp/bigtx.txt\n\n"
                  "# 문장 60개짜리 트랜잭션은 이벤트가 많아도 행은 적다. 커넥터·복제본을 붙잡는 것은 행 수(=보낼 메시지 수)다\n"
                  "# 대량 UPDATE·DELETE 는 몇천 행씩 나눠 커밋하면 커넥터·복제 지연과 Kafka 메시지 폭주가 줄어든다")

b.nt('커넥터를 오래 붙잡은 큰 트랜잭션 찾기',
     '어젯밤 CDC 커넥터 지연이 갑자기 몇 분으로 튀었습니다. 커넥터는 트랜잭션 하나를 다 읽어야 다음으로 넘어가므로, 한 트랜잭션이 바꾼 행이 많으면 그만큼 붙잡힙니다.\n\n'
     '이 서버의 binlog 전부에서 **바꾼 행 수(모든 표 합계)가 가장 많은 트랜잭션**의 GTID 와 그 행 수를 `GTID 행수` 꼴로 `/tmp/bigtx.txt` 에 쓰세요(예: `0-41-17 1234`).',
     'binlog 를 `-v` 로 읽으면 트랜잭션마다 `GTID 0-41-N` 줄이 먼저 나오고, 행을 바꾼 문장마다 `# Number of rows: N` 줄이 붙습니다. '
     '문장이 많은 트랜잭션은 이 줄도 많으니, 줄 수가 아니라 **N 을 GTID 별로 더하세요**. 롤백한 트랜잭션은 binlog 에 없습니다.',
     SOL2,
     S2,
     [chk('가장 많은 행을 바꾼 트랜잭션과 그 행 수다',
          '[ -f /tmp/bigtx.txt ] && [ "$(sed "s/[[:space:]]\\{1,\\}/ /g; s/^ //; s/ $//" /tmp/bigtx.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t2)" ]')])
# 3 중간 DDL
S3 = boot('FULL', r'''mariadb <<SQL
INSERT INTO shop.orders VALUES ($B+1,'new',10),($B+2,'new',20);
UPDATE shop.orders SET st='paid' WHERE id=$B+1;
ALTER TABLE shop.orders ADD COLUMN channel VARCHAR(8) NOT NULL DEFAULT 'web' AFTER id;
ALTER TABLE crm.orders ADD COLUMN memo VARCHAR(20);
FLUSH BINARY LOGS;
INSERT INTO shop.orders VALUES ($B+3,'app','new',30);
UPDATE shop.orders SET st='paid', channel='app' WHERE id=$B+2;
DELETE FROM shop.orders WHERE id=$B+1;
INSERT INTO crm.orders VALUES ($B+4,'lead',0,'x');
UPDATE shop.orders SET st='shipped' WHERE id IN ($B+2,$B+3);
SQL
printf 'c %s new\nc %s new\nu %s paid\nc %s new\nu %s paid\nd %s paid\nu %s shipped\nu %s shipped\n' $((B+1)) $((B+2)) $((B+1)) $((B+3)) $((B+2)) $((B+1)) $((B+2)) $((B+3)) > /var/tmp/.lab_t3''')

b.nt('중간에 열이 생긴 표의 변경 이벤트 읽기',
     '`shop.orders` 의 변경 이벤트를 binlog 에서 직접 뽑는 작은 도구가, 어느 날부터 상태 자리에 `web`·`app` 같은 엉뚱한 값을 내기 시작했습니다. '
     '행 이벤트에는 열 이름이 없고 **열 번호(`@1`, `@2`...)만** 있는데, 그사이 누군가 표에 열을 더했습니다.\n\n'
     'binlog 전부에서 `shop.orders` 의 행 변경을 일어난 순서대로 `/tmp/events.txt` 에 `연산 id 상태` 꼴로 쓰세요.\n\n'
     '- 연산: INSERT `c`, UPDATE `u`, DELETE `d`. 상태는 `st` 열 값(따옴표 없이)\n'
     '- `c`·`u` 는 바뀐 뒤 값, `d` 는 지워지기 전 값\n'
     '- 여러 행을 한 문장으로 바꿨으면 행마다 한 줄. 다른 DB 의 같은 이름 표는 넣지 않습니다.',
     '`SHOW CREATE TABLE shop.orders` 는 **지금** 구조일 뿐입니다. binlog 에서 `ALTER TABLE` 문(쿼리 이벤트)이 어디서 나오는지 찾아, 그 앞과 뒤에서 `st` 가 몇 번째 열인지 따로 정하세요. '
     'binlog 는 이 서버의 binlog 설정이 FULL 이라 UPDATE 에 `WHERE`(전)와 `SET`(후) 모두 행 전체가 있습니다.',
     "cd /var/lib/mysql\nmariadb-binlog -v --base64-output=DECODE-ROWS $(sed 's#.*/##' mysql-bin.index) | grep -n 'ALTER TABLE'\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS $(sed 's#.*/##' mysql-bin.index) | awk -v c=2 '\n"
     "/^ALTER TABLE shop\\.orders /{ c=3 }          # channel 이 id 뒤에 들어와 st 가 @2 → @3\n"
     "/^### (INSERT INTO|UPDATE|DELETE FROM) /{op=($2==\"INSERT\")?\"c\":($2==\"UPDATE\")?\"u\":\"d\"; t=($NF==\"`shop`.`orders`\"); part=\"\"; next}\n"
     "!t {next}\n"
     "/^### (SET|WHERE)$/{part=$2; next}\n"
     "/^###   @1=/{ id=$0; sub(/.*@1=/, \"\", id); next }\n"
     "$0 ~ \"^###   @\" c \"=\" { v=$0; sub(/.*@[0-9]+=/, \"\", v); gsub(/\\047/, \"\", v)\n"
     "  if ((op==\"d\" && part==\"WHERE\") || (op!=\"d\" && part==\"SET\")) print op, id, v }' > /tmp/events.txt\n"
     "cat /tmp/events.txt\n\n"
     "# 그래서 Debezium 같은 커넥터는 DDL 을 따로 기록해 두고(스키마 히스토리 토픽) 행 이벤트를 그 시점의 구조로 읽는다. 히스토리를 잃으면 커넥터가 시작하지 못한다\n"
     "# 열을 끝에 더하면(AFTER 없이) 앞 열 번호가 그대로라 이런 깨짐이 줄어든다",
     S3,
     [chk('shop.orders 변경이 그 시점의 열로 읽혀 순서대로 담겼다',
          '[ -f /tmp/events.txt ] && [ "$(sed "s/[[:space:]]\\{1,\\}/ /g; s/ $//" /tmp/events.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t3)" ]')])

# 4 GTID 오프셋 → 파일·위치
S4 = boot('FULL', r'''ins() { mariadb -N shop -e "$1; SELECT @@last_gtid"; }
for i in 1 2 3; do ins "INSERT INTO orders VALUES ($B+$i,'new',$i)" >/dev/null; done
mariadb -e 'FLUSH BINARY LOGS'
: > /var/tmp/.g
for i in 4 5 6 7 8 9; do
  if [ $(( i % 2 )) = 0 ]; then g=$(ins "INSERT INTO orders VALUES ($B+$i,'new',$i)")
  else g=$(mariadb -N shop -e "BEGIN; UPDATE orders SET amt=amt+1 WHERE id<=$B+$i; INSERT INTO orders VALUES ($B+$i,'new',$i); COMMIT; SELECT @@last_gtid"); fi
  [ $i -le 8 ] && echo "$g" >> /var/tmp/.g
done
F=$(mariadb -N -e 'SHOW MASTER STATUS' | cut -f1)
mariadb -e 'FLUSH BINARY LOGS'
for i in 10 11 12; do ins "INSERT INTO orders VALUES ($B+$i,'new',$i)" >/dev/null; done
K=$(shuf -n1 /var/tmp/.g); rm -f /var/tmp/.g
printf '{"connector":"shop-cdc","gtids":"%s","server_id":41}\n' "$K" > /srv/cdc/offset.json
P=$(mariadb -N -e "SHOW BINLOG EVENTS IN '$F'" | awk -F'\t' -v g="GTID $K" 'index($6, g) && $6 ~ (g "$") {f=1; next} f && $3=="Xid" {print $5; exit}')
[ -n "$P" ] || exit 1
echo "$F $P" > /var/tmp/.lab_t4''')

b.nt('GTID 로 저장된 오프셋을 binlog 파일·위치로 바꾸기',
     '커넥터는 마지막으로 처리를 마친 트랜잭션을 GTID 로 `/srv/cdc/offset.json` 에 저장해 두었습니다. 그 다음부터 binlog 를 손으로 다시 읽어 보려는데, '
     '이 서버의 `mariadb-binlog`(10.6)는 GTID 로 시작 위치를 받지 못하고 **파일 이름과 바이트 위치**만 받습니다.\n\n'
     '저장된 GTID 트랜잭션이 **끝난 바로 다음 위치**(그 트랜잭션의 COMMIT 이벤트가 끝나는 곳)를 `파일이름 위치` 꼴로 `/tmp/startpos.txt` 에 쓰세요 '
     '(예: `mysql-bin.000002 1234`, 파일 이름은 경로 없이).',
     '`SHOW BINARY LOGS;` 로 파일 목록을, `SHOW BINLOG EVENTS IN \'파일\';` 로 이벤트를 봅니다. `Info` 에 `BEGIN GTID 0-41-N` 이 있는 줄이 트랜잭션의 시작이고, '
     '그 뒤 처음 나오는 `Xid`(COMMIT) 줄의 `End_log_pos` 가 끝난 위치입니다. 맞는지는 `SELECT BINLOG_GTID_POS(\'파일\', 위치);` 가 저장된 GTID 를 돌려주는지로 확인할 수 있습니다.',
     "cat /srv/cdc/offset.json\nK=$(sed 's/.*\"gtids\":\"\\([^\"]*\\)\".*/\\1/' /srv/cdc/offset.json); echo $K\n"
     "for f in $(mariadb -N -e 'SHOW BINARY LOGS' | cut -f1); do\n"
     "  mariadb -N -e \"SHOW BINLOG EVENTS IN '$f'\" | awk -F'\\t' -v g=\"GTID $K\" '$6 ~ (g \"$\") {s=1; next} s && $3==\"Xid\" {print $1, $5; exit}'\n"
     "done > /tmp/startpos.txt\ncat /tmp/startpos.txt\n"
     "set -- $(cat /tmp/startpos.txt); mariadb -N -e \"SELECT BINLOG_GTID_POS('$1', $2)\"    # 저장된 GTID 가 나와야 한다\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS --start-position=$2 /var/lib/mysql/$1 | grep -m3 GTID   # 여기서부터 다음 트랜잭션\n\n"
     "# GTID 는 서버·파일이 바뀌어도(장애 조치, binlog 순환) 같은 트랜잭션을 가리켜서 커넥터 오프셋으로 파일·위치보다 튼튼하다\n"
     "# 'BEGIN GTID 0-41-5' 와 '0-41-15' 를 헷갈리지 않게 끝까지 일치하는지 본다",
     S4,
     [chk('저장된 트랜잭션이 끝난 바로 다음 파일·위치다',
          '[ -f /tmp/startpos.txt ] && [ "$(sed "s/[[:space:]]\\{1,\\}/ /g; s/^ //; s/ $//; s#.*/##" /tmp/startpos.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t4)" ]')])

# 5 릴레이 폴링 쿼리 인덱스
S5 = boot('FULL', r'''U=$(( 60 + RANDOM % 30 ))
mariadb shop <<SQL
SET sql_log_bin=0;
CREATE TABLE outbox(id BIGINT AUTO_INCREMENT PRIMARY KEY, aggregate_id INT NOT NULL, type VARCHAR(30) NOT NULL, payload VARCHAR(200) NOT NULL,
  created_at DATETIME(3) NOT NULL, sent_at DATETIME(3) NULL);
INSERT INTO outbox(aggregate_id, type, payload, created_at, sent_at)
  SELECT seq % 5000, 'OrderPaid', CONCAT('{"order":', seq % 5000, '}'), NOW(3) - INTERVAL (60000 - seq) SECOND, NOW(3) - INTERVAL (60000 - seq) SECOND + INTERVAL 1 SECOND FROM seq_1_to_60000;
INSERT INTO outbox(aggregate_id, type, payload, created_at, sent_at)
  SELECT seq, 'OrderPlaced', CONCAT('{"order":', seq, '}'), NOW(3), NULL FROM seq_1_to_$U;
SQL
cat > /srv/lab/relay-query.sql <<'EOF'
-- 릴레이가 1초마다 도는 쿼리 (바꾸지 않는다)
SELECT id, aggregate_id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100;
EOF
echo "$(( 60000 + U )) $U" > /var/tmp/.lab_t5''')

HR = ("r=$(mariadb -N shop -e \"FLUSH STATUS; SELECT id, aggregate_id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100; SHOW SESSION STATUS LIKE 'Handler_read%'\" 2>/dev/null "
      "| awk '$1 ~ /^Handler_read/ {s+=$2} END {print s+0}')")
b.nt('릴레이 폴링 쿼리에 맞는 인덱스 달기',
     '폴링 아웃박스 릴레이가 1초마다 `/srv/lab/relay-query.sql` 의 쿼리로 안 보낸 이벤트를 가져갑니다. 아웃박스(`shop.outbox`)에 보낸 행이 6만 개 넘게 쌓이자 '
     '이 쿼리가 매번 표 전체를 읽어 DB CPU 를 잡아먹습니다(안 보낸 행은 수십 개뿐입니다).\n\n'
     '**쿼리는 그대로 두고** 인덱스를 더해서, 이 쿼리가 읽는 행이 1000 개 이하가 되게 하세요. 행을 지우거나 바꾸면 안 됩니다(정리는 따로 합니다).',
     '`EXPLAIN 쿼리` 의 `type`·`key`·`rows` 를 봅니다. `FLUSH STATUS; 쿼리; SHOW SESSION STATUS LIKE \'Handler_read%\';` 를 한 연결에서 돌리면 실제로 읽은 행 수를 셀 수 있습니다. '
     'InnoDB 보조 인덱스에는 기본 키가 뒤에 붙어 있다는 점을 떠올리세요.',
     "mariadb shop -e \"EXPLAIN SELECT id, aggregate_id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100\"\n"
     "mariadb shop -e \"FLUSH STATUS; SELECT COUNT(*) FROM (SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100) t; SHOW SESSION STATUS LIKE 'Handler_read%'\"\n"
     "mariadb shop -e \"ALTER TABLE outbox ADD INDEX ix_unsent (sent_at), ALGORITHM=INPLACE, LOCK=NONE\"\n"
     "mariadb shop -e \"EXPLAIN SELECT id, aggregate_id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100\"   # key=ix_unsent, type=ref\n\n"
     "# (sent_at) 인덱스 안에서 NULL 인 항목은 기본 키(id) 순서로 붙어 있어 ORDER BY id 를 정렬 없이 앞에서 100개만 읽는다\n"
     "# LOCK=NONE 은 인덱스를 만드는 동안에도 앱이 계속 쓰게 해 준다. 운영 아웃박스에서는 이렇게 온라인으로 건다",
     S5,
     [chk('안 보낸 행 수와 전체 행 수가 그대로다',
          '[ "$(mariadb -N shop -e "SELECT CONCAT(COUNT(*), \' \', SUM(sent_at IS NULL)) FROM outbox" 2>/dev/null)" = "$(cat /var/tmp/.lab_t5)" ]'),
      chk('릴레이 쿼리가 읽는 행이 1000 개 이하다', HR + ' && [ "$r" -gt 0 ] && [ "$r" -le 1000 ]')])

# 6 시계가 다른 앱 서버와 릴레이 순서
RELAY = r'''#!/bin/bash
# 아웃박스 릴레이: 안 보낸 이벤트를 50개씩 브로커로 보낸다(여기서는 published.log 에 한 줄씩 쓰는 것으로 흉내 낸다)
# published.log 형식: outbox_id aggregate_id type
mariadb -N shop -e "SELECT id, aggregate_id, type FROM outbox WHERE sent_at IS NULL ORDER BY created_at LIMIT 50" |
while IFS=$'\t' read -r id agg type; do
  echo "$id $agg $type" >> /srv/lab/published.log
  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
done
'''
S6 = boot('FULL', put('/srv/lab/relay.sh', RELAY) + r'''
chmod +x /srv/lab/relay.sh; : > /srv/lab/published.log
while :; do
  awk -v s=$RANDOM 'BEGIN{srand(s); for(i=1;i<=80;i++){a=201+int(rand()*10); t=i-((rand()<0.15)?8:0); printf "%d %d %d OrderUpdated\n", t, i+5000, a}}' | sort -s -n -k1,1 | cut -d' ' -f2- > /srv/lab/published-2026-12-16.log
  awk '{ if (($2 in m) && $1 < m[$2]) bad[$2]=1; if (!($2 in m) || $1 > m[$2]) m[$2]=$1 } END { for (k in bad) print k }' /srv/lab/published-2026-12-16.log | sort -n > /var/tmp/.lab_t6
  n=$(wc -l < /var/tmp/.lab_t6); [ $n -ge 1 ] && [ $n -le 8 ] && break
done
mariadb shop <<SQL
CREATE TABLE outbox(id BIGINT AUTO_INCREMENT PRIMARY KEY, aggregate_id INT NOT NULL, type VARCHAR(30) NOT NULL, created_at DATETIME(3) NOT NULL, sent_at DATETIME(3) NULL);
INSERT INTO outbox(id, aggregate_id, type, created_at)
  SELECT 6000 + seq, 301 + seq % 7, 'OrderUpdated', TIMESTAMP('2026-12-17 09:00:00') + INTERVAL seq SECOND - INTERVAL IF(seq % 5 = 0, 9, 0) SECOND FROM seq_1_to_120;
SQL''')

CK6 = ("mariadb shop -e \"RENAME TABLE outbox TO outbox_keep; CREATE TABLE outbox LIKE outbox_keep; "
       "INSERT INTO outbox(id, aggregate_id, type, created_at) SELECT seq, seq % 4, 'T', TIMESTAMP('2026-12-17 10:00:00') + INTERVAL ((seq * 7) % 60) SECOND FROM seq_1_to_60\" 2>/dev/null && "
       "cp /srv/lab/published.log /var/tmp/.pl && : > /srv/lab/published.log && "
       "{ for i in 1 2 3; do timeout 10 bash /srv/lab/relay.sh >/dev/null 2>&1; done; "
       "ok=0; [ \"$(wc -l < /srv/lab/published.log)\" = 60 ] && [ \"$(cut -d' ' -f1 /srv/lab/published.log | sort -n | uniq | wc -l)\" = 60 ] && "
       "awk '{ if (($2 in m) && $1 < m[$2]) bad=1; m[$2]=$1 } END { exit bad }' /srv/lab/published.log && ok=1; "
       "mariadb shop -e 'DROP TABLE outbox; RENAME TABLE outbox_keep TO outbox'; cp /var/tmp/.pl /srv/lab/published.log; [ $ok = 1 ]; }")
b.nt('시계가 다른 앱 서버 때문에 뒤바뀐 이벤트 순서',
     '주문 서비스가 앱 서버 두 대에서 돌고, 아웃박스 행의 `created_at` 은 **각 앱 서버의 시계**로 적힙니다. 한 대의 시계가 몇 초 늦어서, '
     '같은 주문(aggregate)의 이벤트가 소비자에게 뒤바뀐 순서로 도착한다는 신고가 들어왔습니다. 릴레이는 `/srv/lab/relay.sh` 입니다.\n\n'
     '1. 어제 보낸 기록 `/srv/lab/published-2026-12-16.log`(형식: `outbox_id aggregate_id type`, 보낸 순서)에서, 같은 aggregate 의 이벤트가 '
     '**outbox_id 순서와 다르게** 나간 적이 있는 aggregate_id 를 작은 것부터 한 줄에 하나씩 `/tmp/broken.txt` 에 쓰세요. '
     '(`outbox_id` 는 DB 가 넣은 순서대로 매긴 번호라, 같은 aggregate 안에서는 이 순서가 맞는 순서입니다.)\n'
     '2. 릴레이를 고쳐 **같은 aggregate 의 이벤트가 늘 outbox_id 순서로** 나가게 하세요(출력 형식·50개씩은 그대로). 채점에서 다른 데이터로 돌려 봅니다.\n'
     '3. 고친 릴레이로 `shop.outbox` 에 남은 이벤트를 모두 보내세요.',
     '1번은 aggregate 마다 지금까지 본 가장 큰 id 를 기억하고, 그보다 작은 id 가 나오면 그 aggregate 를 표시하는 awk 로 셀 수 있습니다. '
     '2번은 릴레이가 무엇을 기준으로 정렬하는지 보세요. 시계 값은 서버마다 다를 수 있지만, 자동 증가 키는 DB 한 곳에서 매깁니다.',
     "awk '{ if (($2 in m) && $1 < m[$2]) bad[$2]=1; if (!($2 in m) || $1 > m[$2]) m[$2]=$1 } END { for (k in bad) print k }' /srv/lab/published-2026-12-16.log | sort -n > /tmp/broken.txt\n"
     "cat /tmp/broken.txt\n"
     "sed -i 's/ORDER BY created_at/ORDER BY id/' /srv/lab/relay.sh\n"
     "for i in 1 2 3; do bash /srv/lab/relay.sh; done\nmariadb -N shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'\n\n"
     "# 앱 서버의 시각은 서로 어긋날 수 있어 순서의 기준이 못 된다. 같은 DB 가 매기는 자동 증가 id(또는 aggregate 별 버전 번호)로 정렬한다\n"
     "# 다만 id 는 INSERT 때 매겨지고 커밋은 나중일 수 있어, 동시에 커밋되는 경우 작은 id 가 늦게 보이기도 한다. 그래서 받는 쪽은 aggregate 버전으로도 확인한다",
     S6,
     [chk('순서가 뒤바뀌어 나간 aggregate 목록이 맞다',
          '[ -f /tmp/broken.txt ] && [ "$(sed "s/[[:space:]]//g" /tmp/broken.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t6)" ]'),
      chk('남은 이벤트를 모두 한 번씩 보냈다',
          '[ "$(mariadb -N shop -e "SELECT CONCAT(COUNT(*), \' \', SUM(sent_at IS NULL)) FROM outbox" 2>/dev/null)" = "120 0" ] && '
          '[ "$(awk \'$1 > 6000 && $1 <= 6120\' /srv/lab/published.log | cut -d" " -f1 | sort -n | uniq | wc -l)" = 120 ] && '
          '[ "$(awk \'$1 > 6000 && $1 <= 6120\' /srv/lab/published.log | wc -l)" = 120 ]'),
      chk('고친 릴레이는 다른 데이터에서도 aggregate 마다 id 순서로 보낸다', CK6)])

# 7 객관식
b.choice('INSERT 하자마자 지우는 아웃박스',
         'Debezium 의 아웃박스 방식에서 주문 서비스는 주문과 `outbox` 행을 한 트랜잭션에 INSERT 하고, **같은 트랜잭션 안에서 바로 그 outbox 행을 DELETE** 합니다. '
         '그래서 `outbox` 표는 늘 비어 있는데도 이벤트는 빠짐없이 Kafka 로 나갑니다. 왜 그런가요?',
         '커넥터가 무엇을 읽는지 떠올려 보세요. 표인가요, 로그인가요?',
         ['커넥터는 표가 아니라 binlog 를 읽는데, 커밋된 트랜잭션의 INSERT 행 이벤트가 binlog 에 그대로 남기 때문이다',
          '커넥터가 outbox 표를 1초마다 폴링하면서, 행이 지워지기 전에 트랜잭션 안의 행까지 읽어 가기 때문이다',
          'MariaDB 가 같은 트랜잭션에서 INSERT 뒤 DELETE 된 행은 binlog 에 아무것도 남기지 않고 따로 커넥터에 넘기기 때문이다',
          '같은 트랜잭션의 DELETE 는 커밋 때 binlog 에서 빠지고, INSERT 행 이벤트만 남도록 서버가 합쳐 주기 때문이다'], 0,
         '로그 기반 CDC 는 표의 지금 모습이 아니라 binlog 에 커밋된 행 이벤트를 읽습니다. INSERT 와 DELETE 이벤트가 둘 다 binlog 에 남고, 아웃박스 라우터는 INSERT(생성) 이벤트만 메시지로 바꾸고 DELETE 는 버립니다. '
         '그래서 표를 비워 둬도 이벤트는 나가고, 보낸 행을 지우는 정리 작업도 필요 없습니다. 폴링 릴레이는 다른 트랜잭션의 커밋 전 행을 볼 수 없고, MariaDB 는 행 이벤트를 합치거나 빼지 않습니다.')

# 8 빈칸
b.fill('GTID 세 부분 읽기',
       'MariaDB 의 GTID `0-41-1207` 에서 각 숫자가 뜻하는 것을 고르세요.',
       '`server_id` 는 이 세트의 서버에서 41 이었습니다.',
       '`0` 은 {0}, `41` 은 {1}, `1207` 은 {2} 이다.',
       ['도메인 ID', '그 트랜잭션을 처음 쓴 서버의 server_id', '도메인 안에서 하나씩 늘어나는 순번', 'binlog 파일 번호', '그 트랜잭션이 바꾼 행 수'], [0, 1, 2],
       'MariaDB GTID 는 `도메인-서버-순번` 입니다. 도메인은 독립된 복제 흐름을 나누는 번호(보통 0), 가운데는 트랜잭션을 처음 쓴 서버의 server_id, 마지막은 그 도메인 안에서 늘어나는 순번입니다. '
       '파일 번호나 행 수와는 상관이 없어서, 장애 조치로 서버나 binlog 파일이 바뀌어도 같은 트랜잭션을 가리킵니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# shop.orders 의 행 이벤트만 순서대로 본다. @1 은 id, @2 는 st 다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.00000? | grep -A6 '^### .*`shop`.`orders`$'

# INSERT 의 @2 를 처음 상태로 적어 두고, UPDATE 의 SET 에 @2 가 있을 때마다 '이전 새' 를 견준다. 값이 같거나 @2 가 없으면 넘어간다

cat > /tmp/transitions.txt <<'EOF'
5031 new paid
5031 paid shipped
5032 new cancel
5034 paid cancel
EOF

# MINIMAL 은 binlog 를 작게 하지만, 커넥터가 보내는 UPDATE 이벤트의 before 가 비어 '무엇에서 바뀌었나'를 받는 쪽이 알 수 없다
# 처음부터 다시 쌓는 방법은 binlog 가 처음부터 남아 있을 때만 된다. 상태 변화가 필요하면 커넥터를 붙이기 전에 FULL 로 바꿔 둔다''',
    2: EX + '''# GTID 와 문장별 행 수만 뽑는다. uniq -c 는 똑같이 이어진 줄을 묶어 앞에 개수를 붙인다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.00000? | grep -oE 'GTID [0-9-]+|Number of rows: [0-9]+' | uniq -c

# '60 Number of rows: 1' 은 1행짜리 문장이 60번이라는 뜻이라 60행이다. GTID 마다 이렇게 모두 더해 가장 큰 것을 적는다

echo '0-41-12 605' > /tmp/bigtx.txt

# 문장 60개짜리 트랜잭션은 이벤트가 많아도 행은 적다. 커넥터·복제본을 붙잡는 것은 행 수(=보낼 메시지 수)다
# 대량 UPDATE·DELETE 는 몇천 행씩 나눠 커밋하면 커넥터·복제 지연과 Kafka 메시지 폭주가 줄어든다''',
    3: EX + '''# 열을 더한 ALTER 와 shop.orders 의 행 이벤트를 함께 순서대로 본다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.00000? | grep -E -A9 '^ALTER TABLE shop|^### .*`shop`.`orders`$'

# ALTER 앞에서는 st 가 @2 이고, channel 이 id 뒤에 들어온 뒤로는 @3 이다
# INSERT 와 UPDATE 는 SET 아래 값을, DELETE 는 WHERE 아래 값을 적는다

cat > /tmp/events.txt <<'EOF'
c 3107 new
c 3108 new
u 3107 paid
c 3109 new
u 3108 paid
d 3107 paid
u 3108 shipped
u 3109 shipped
EOF

# 그래서 Debezium 같은 커넥터는 DDL 을 따로 기록해 두고(스키마 히스토리 토픽) 행 이벤트를 그 시점의 구조로 읽는다. 히스토리를 잃으면 커넥터가 시작하지 못한다
# 열을 끝에 더하면(AFTER 없이) 앞 열 번호가 그대로라 이런 깨짐이 줄어든다''',
    4: EX + '''cat /srv/cdc/offset.json

# 파일마다 이벤트 목록에서 그 GTID 를 찾는다. 뒤에 나오는 COMMIT 줄의 End_log_pos(다섯째 칸)가 답이다
mariadb -e 'SHOW BINARY LOGS'
for f in 1 2 3; do mariadb -e "SHOW BINLOG EVENTS IN 'mysql-bin.00000$f'" | grep -A8 'GTID 0-41-12$'; done
echo 'mysql-bin.000002 1354' > /tmp/startpos.txt

# 그 위치를 GTID 로 바꿔 보면 저장된 GTID 가 나와야 한다
mariadb -e "SELECT BINLOG_GTID_POS('mysql-bin.000002', 1354)"

# GTID 는 서버·파일이 바뀌어도(장애 조치, binlog 순환) 같은 트랜잭션을 가리켜서 커넥터 오프셋으로 파일·위치보다 튼튼하다
# 'BEGIN GTID 0-41-5' 와 '0-41-15' 를 헷갈리지 않게 끝까지 일치하는지 본다''',
    6: EX + '''# 왼쪽은 나간 순서, 오른쪽은 outbox_id 순서로 aggregate 끼리 모은다. 다르게 나온 줄의 둘째 칸이 순서가 깨진 aggregate 다
cd /srv/lab; diff <(sort -s -n -k2,2 published-2026-12-16.log) <(sort -n -k2,2 -k1,1 published-2026-12-16.log)
cat > /tmp/broken.txt <<'EOF'
203
208
210
EOF

# 앱 서버 시계 대신 DB 가 매긴 번호로 정렬한다
```edit /srv/lab/relay.sh
-mariadb -N shop -e "SELECT id, aggregate_id, type FROM outbox WHERE sent_at IS NULL ORDER BY created_at LIMIT 50" |
+mariadb -N shop -e "SELECT id, aggregate_id, type FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 50" |
```

# 한 번에 50개씩 나가니 남은 것이 0 이 될 때까지 돌린다
bash /srv/lab/relay.sh; mariadb shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'
bash /srv/lab/relay.sh; mariadb shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'
bash /srv/lab/relay.sh; mariadb shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'

# 앱 서버의 시각은 서로 어긋날 수 있어 순서의 기준이 못 된다. 같은 DB 가 매기는 자동 증가 id(또는 aggregate 별 버전 번호)로 정렬한다
# 다만 id 는 INSERT 때 매겨지고 커밋은 나중일 수 있어, 동시에 커밋되는 경우 작은 id 가 늦게 보이기도 한다. 그래서 받는 쪽은 aggregate 버전으로도 확인한다'''
})

if __name__ == '__main__':
    preview(b)
