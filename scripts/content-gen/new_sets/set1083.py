import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1083: 시스템 설계 단원 92(여러 서비스에 걸친 작업) 실습 3 — 진짜 MariaDB 로 2단계 커밋 정리, 예약 만료, 작업 나눠 잡기, 되돌리기 순서를 다룬다. 903 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 92 는 23%(퀴즈 900·901, 실습 902·903).
# 비교한 세트: 900(한 트랜잭션으로 못 묶을 때·되돌리는 동작·되돌릴 수 없는 단계·중간 상태 퀴즈), 901(결과 모르는 결제·늦은 승인·멈춘 흐름·2단계 커밋 퀴즈),
#   902(셸 앱: 결제 거절 시 재고 돌려놓기·메일은 마지막·돌려놓기 재시도), 903(셸 앱: 재시작으로 멈춘 주문·시간 초과 뒤 조회·취소 뒤 승인),
#   DB 분야의 잠금·SKIP LOCKED 실습(작업 큐 단원), 1059(멱등 키), 1076(큐 정책).
#   겹치지 않게: 901 이 퀴즈로 다룬 2단계 커밋을 진짜 XA 로 — 준비된 채 남은 트랜잭션을 조정자 기록대로 확정·취소, 재고 "임시 잡기(Try)" 의 만료와 남은 수량 뷰,
#   결제사 정산 파일과 주문 표를 맞추는 대사(환불·누락·금액 불일치), saga 기록에서 되돌리기 명령을 역순으로 만들기를 다룬다.
#   SKIP LOCKED 작업 나눠 잡기는 638(DB 동시성)에 있어 넣지 않았다(리뷰 지적).
# 샌드박스 linux-db(MariaDB 10.6: 연결이 끊겨도 PREPARE 된 XA 트랜잭션이 남는 것을 2026-12-05 etude-linux-db 에서 확인). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body, files=()):
    s = DBUP + "; rm -rf /srv/lab /srv/.lab* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s + '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1083, '남은 예약과 어긋난 결제 찾기 실습: 준비된 채 남은 2단계 커밋, 만료된 임시 예약, 결제사 대사, 되돌리기 역순',
               '진짜 MariaDB 로 여러 서비스에 걸친 작업의 뒷정리를 합니다. 조정자가 죽어 준비(PREPARE)된 채 잠금을 쥐고 남은 XA 트랜잭션을 조정자 기록대로 확정·취소하고, '
               '재고 임시 예약(Try)의 만료를 풀고 남은 수량을 바로 보여 주고, 결제사 정산 파일과 우리 주문을 맞춰 환불·누락·금액 불일치를 찾고, saga 기록에서 되돌리기 명령을 완료한 단계의 역순으로 만듭니다.',
               'linux-db', '시스템 설계', 92, 0, '🧾',
               [{"title": "MariaDB: XA Transactions", "url": "https://mariadb.com/kb/en/xa-transactions/"},
                {"title": "MariaDB: LOAD DATA INFILE", "url": "https://mariadb.com/kb/en/load-data-infile/"},
                {"title": "microservices.io: Saga", "url": "https://microservices.io/patterns/data/saga.html"}], 1083)
b.use_case = '여러 서비스에 걸친 주문이 중간에 멈췄을 때 남은 잠금·예약·단계를 정리하고, 되돌리기를 올바른 순서로 만들 수 있어요.'

# 1 XA
S1 = setup(r'''mariadb -e "XA RECOVER" -N | awk '{print $4}' | while read x; do [ -n "$x" ] && mariadb -e "XA ROLLBACK '$x'" || true; done
mariadb -e "DROP DATABASE IF EXISTS pay; DROP DATABASE IF EXISTS stock; CREATE DATABASE pay; CREATE DATABASE stock;
CREATE TABLE pay.charges (order_id INT PRIMARY KEY, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;
CREATE TABLE stock.items (sku INT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;
USE stock; INSERT INTO stock.items SELECT seq, 100 FROM seq_1_to_20;"
: > coordinator.log; : > /srv/.lab_exp
off=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 ))
for o in 1 2 3 4 5 6; do
  d=$(( (o + off) % 3 ))
  mariadb -e "XA START 'pay-$o'; INSERT INTO pay.charges VALUES ($o, 'paid'); XA END 'pay-$o'; XA PREPARE 'pay-$o';"
  mariadb -e "XA START 'stk-$o'; UPDATE stock.items SET qty = qty - 1 WHERE sku = $o; XA END 'stk-$o'; XA PREPARE 'stk-$o';"
  case $d in
    0) echo "$(date +%s) order=$o decision=commit" >> coordinator.log; echo "$o 1 99" >> /srv/.lab_exp ;;
    1) echo "$(date +%s) order=$o decision=abort" >> coordinator.log; echo "$o 0 100" >> /srv/.lab_exp ;;
    2) echo "$(date +%s) order=$o prepared, no decision (coordinator crashed)" >> coordinator.log; echo "$o 0 100" >> /srv/.lab_exp ;;
  esac
done
''')
EXP1 = ('while read o c q; do [ "$(mariadb -N -e "SELECT COUNT(*) FROM pay.charges WHERE order_id = $o")" = $c ] && [ "$(mariadb -N -e "SELECT qty FROM stock.items WHERE sku = $o")" = $q ] || exit 1; done < /srv/.lab_exp')
b.nt('조정자가 죽어 준비된 채 남은 2단계 커밋을 기록대로 정리하기',
     '주문마다 결제 DB(`pay`)와 재고 DB(`stock`)를 XA(2단계 커밋)로 함께 바꾸는데, 조정자가 죽어 **PREPARE 된 채** 남은 XA 트랜잭션들이 행 잠금을 쥐고 있습니다(재고를 고치려는 다른 요청이 줄줄이 기다림). 트랜잭션 이름은 `pay-주문번호`, `stk-주문번호` 이고, 조정자가 남긴 결정은 `/srv/lab/coordinator.log` 에 있습니다.\n\n'
     '`XA RECOVER` 로 남은 트랜잭션을 찾아, 결정이 `commit` 인 주문은 두 트랜잭션을 모두 **확정**, `abort` 이거나 **결정이 없는** 주문은 모두 **취소**하세요. 정리 뒤에는 준비된 채 남은 XA 트랜잭션이 없어야 합니다.',
     '`mariadb -e "XA RECOVER"` 의 마지막 열(data)이 트랜잭션 이름입니다. `XA COMMIT \'pay-1\'`, `XA ROLLBACK \'stk-2\'` 처럼 다른 연결에서 끝낼 수 있습니다. 2단계 커밋은 결정 기록이 없으면 취소로 봅니다(presumed abort): PREPARE 까지만 했다면 아직 아무도 "확정" 을 듣지 못했기 때문입니다.',
     "cd /srv/lab; cat coordinator.log; mariadb -e 'XA RECOVER'\n"
     "for x in $(mariadb -N -e 'XA RECOVER' | awk '{print $4}'); do\n  o=${x#*-}\n"
     "  if grep -q \"order=$o decision=commit\" coordinator.log; then mariadb -e \"XA COMMIT '$x'\"; else mariadb -e \"XA ROLLBACK '$x'\"; fi\ndone\n"
     "mariadb -e 'XA RECOVER; SELECT * FROM pay.charges; SELECT * FROM stock.items WHERE sku <= 6'\n\n"
     "# 2단계 커밋은 PREPARE 뒤 조정자가 사라지면 참가자가 스스로 결정할 수 없어 잠금을 쥔 채 기다린다(막힘). 조정자의 결정 기록이 단일 진실이고, 그 기록대로 정리한다. 이 막힘 때문에 서비스 사이에서는 saga 를 더 많이 쓴다",
     S1,
     [chk('준비된 채 남은 XA 트랜잭션이 없다', '[ -z "$(mariadb -N -e "XA RECOVER")" ]'),
      chk('commit 결정만 확정되고 나머지는 취소되었다', EXP1),
      chk('재고 행 잠금이 풀려 바로 고칠 수 있다', 'mariadb -N -e "SET SESSION innodb_lock_wait_timeout = 1; UPDATE stock.items SET qty = qty WHERE sku <= 6" >/dev/null 2>&1')])

# 2 예약 만료
S2 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE stock (sku INT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE reservations (id INT PRIMARY KEY, sku INT NOT NULL, qty INT NOT NULL, status ENUM('held','confirmed','released') NOT NULL, expires_at DATETIME NOT NULL, KEY (sku, status)) ENGINE=InnoDB;
INSERT INTO stock SELECT seq, 50 FROM seq_1_to_10;
INSERT INTO reservations SELECT seq, seq % 10 + 1, seq % 3 + 1, ELT(seq % 4 + 1, 'held', 'held', 'confirmed', 'released'),
  IF(seq % 5 < 2, NOW() - INTERVAL (seq % 50 + 1) MINUTE, NOW() + INTERVAL (seq % 50 + 2) HOUR) FROM seq_1_to_200;"
''')
AV2 = ('[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM stock s LEFT JOIN available_stock a ON a.sku = s.sku '
       'AND a.available = s.qty - (SELECT IFNULL(SUM(r.qty), 0) FROM reservations r WHERE r.sku = s.sku AND r.status = \'held\' AND r.expires_at > NOW()) WHERE a.sku IS NULL")" = 0 ]')
b.nt('만료된 임시 예약 풀기와 남은 수량 뷰(Try-Confirm-Cancel)',
     '주문은 먼저 재고를 **임시로 잡고**(`shop.reservations` 에 `held`, 만료 시각 `expires_at`), 결제가 되면 `confirmed` 로 바꿉니다. 결제가 끝내 오지 않은 예약은 만료되면 풀려야 하는데, 정리 작업이 없어 만료된 `held` 가 쌓여 "품절" 이 잘못 뜹니다. `stock.qty` 는 창고 수량이며, 확정(`confirmed`)된 예약은 이미 여기서 빠져 있습니다.\n\n'
     '1. 만료 시각이 지난 `held` 예약을 모두 `released` 로 바꾸세요.\n'
     '2. 상품마다 지금 팔 수 있는 수량을 보여 주는 뷰 `shop.available_stock(sku, available)` 을 만드세요. available = `qty` − (만료되지 않은 `held` 예약 수량의 합). 정리 작업이 늦어도 맞게, 뷰는 만료 시각도 직접 봐야 합니다.',
     '`UPDATE reservations SET status = \'released\' WHERE status = \'held\' AND expires_at <= NOW()` 로 풉니다. 뷰는 `stock` 에 `held AND expires_at > NOW()` 인 예약 합을 `LEFT JOIN` 하거나 상관 하위 질의로 빼고, 예약이 없으면 0 이 되게 `IFNULL` 합니다.',
     "mariadb shop <<'EOF'\nUPDATE reservations SET status = 'released' WHERE status = 'held' AND expires_at <= NOW();\n"
     "CREATE OR REPLACE VIEW available_stock AS\nSELECT s.sku, s.qty - IFNULL(SUM(r.qty), 0) AS available\nFROM stock s LEFT JOIN reservations r ON r.sku = s.sku AND r.status = 'held' AND r.expires_at > NOW()\nGROUP BY s.sku, s.qty;\nEOF\n"
     "mariadb shop -e 'SELECT * FROM available_stock'\n\n"
     "# 임시 잡기(Try)에는 반드시 만료가 있어야 한다. 그래야 결제·확정이 영영 오지 않아도 재고가 돌아온다. 정리 작업은 늦을 수 있으니 읽는 쪽도 만료 시각을 직접 본다",
     S2,
     [chk('만료된 held 예약이 남아 있지 않다', '[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM reservations WHERE status = \'held\' AND expires_at <= NOW()")" = 0 ] && [ "$(mariadb -N shop -e "SELECT COUNT(*) FROM reservations WHERE status = \'released\'")" -gt 50 ]'),
      chk('available_stock 이 맞다', AV2),
      chk('정리 전에 만료된 예약도 뷰는 빼고 센다',
          'i=$(( $(date +%N | sed "s/^0*//") % 100000 + 100000 )); mariadb shop -e "INSERT INTO reservations VALUES ($i, 3, 7, \'held\', NOW() - INTERVAL 1 MINUTE), ($i + 1, 3, 2, \'held\', NOW() + INTERVAL 1 HOUR)" && ' + AV2 +
          '; r=$?; mariadb shop -e "DELETE FROM reservations WHERE id IN ($i, $i + 1)"; [ $r = 0 ]')])

# 3 결제사 대사
S3 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT PRIMARY KEY, status ENUM('pending','paid','cancelled') NOT NULL, amount INT NOT NULL) ENGINE=InnoDB;"
awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(o=5001;o<=5300;o++){ a=(1+int(rand()*200))*100; r=rand()
    if(r<0.70){ st="paid"; cap=1; pa=a } else if(r<0.78){ st="paid"; cap=0; pa=a } else if(r<0.84){ st="paid"; cap=1; pa=a+100*(1+int(rand()*5)) }
    else if(r<0.90){ st="cancelled"; cap=1; pa=a } else if(r<0.97){ st="cancelled"; cap=0; pa=a } else { st="pending"; cap=0; pa=a }
    printf "INSERT INTO orders VALUES (%d, \047%s\047, %d);\n", o, st, a > "/srv/.lab_ins.sql"
    if(cap) printf "%d,%d,captured\n", o, pa > "provider.csv"
    if(st=="cancelled" && cap) print o, "refund" > "/srv/.lab_r"; else if(st=="paid" && !cap) print o, "missing" > "/srv/.lab_r"; else if(st=="paid" && pa!=a) print o, "mismatch" > "/srv/.lab_r" } }'
mariadb shop < /srv/.lab_ins.sql; rm -f /srv/.lab_ins.sql
sort -n /srv/.lab_r > /srv/.lab_ans3; rm -f /srv/.lab_r
''')
b.nt('결제사 정산 파일과 우리 주문을 맞춰 보기(대사)',
     '결제 단계는 시간 초과나 재시도 때문에 우리 기록과 결제사 기록이 어긋날 수 있습니다. 매일 결제사가 보내 주는 정산 파일 `/srv/lab/provider.csv`(`주문번호,금액,captured` — 실제로 돈이 빠져나간 결제만 있음)와 `shop.orders`(상태 `pending|paid|cancelled`, 금액)를 맞춰 보세요.\n\n'
     '다음 세 가지를 찾아 `주문번호 종류` 로 한 줄씩, 주문 번호 오름차순으로 `/tmp/recon.txt` 에 쓰세요.\n\n'
     '- `refund`: 우리는 `cancelled` 인데 결제사에서는 돈이 빠져나감 → 환불해야 함\n'
     '- `missing`: 우리는 `paid` 인데 결제사 파일에 없음 → 돈을 못 받았을 수 있음\n'
     '- `mismatch`: 둘 다 결제되었는데 금액이 다름\n\n'
     '`pending` 주문과 서로 맞는 주문은 쓰지 않습니다.',
     'CSV 를 표로 불러 SQL 로 맞추면 편합니다: `CREATE TABLE shop.provider_tx (order_id INT PRIMARY KEY, amount INT, state VARCHAR(10))` 를 만들고 `LOAD DATA LOCAL INFILE \'/srv/lab/provider.csv\' INTO TABLE provider_tx FIELDS TERMINATED BY \',\'` 로 불러옵니다(`mariadb --local-infile=1`). 그다음 `LEFT JOIN` 으로 세 경우를 각각 고르고 `UNION ALL` 뒤 `ORDER BY` 합니다. `awk` 로 두 파일을 맞춰도 됩니다.',
     "mariadb --local-infile=1 shop <<'EOF'\nDROP TABLE IF EXISTS provider_tx;\nCREATE TABLE provider_tx (order_id INT PRIMARY KEY, amount INT NOT NULL, state VARCHAR(10) NOT NULL);\n"
     "LOAD DATA LOCAL INFILE '/srv/lab/provider.csv' INTO TABLE provider_tx FIELDS TERMINATED BY ',';\nEOF\n"
     "mariadb -N shop <<'EOF' | tr '\\t' ' ' > /tmp/recon.txt\n"
     "SELECT id, k FROM (\n  SELECT o.id, 'refund' k FROM orders o JOIN provider_tx p ON p.order_id = o.id WHERE o.status = 'cancelled'\n"
     "  UNION ALL SELECT o.id, 'missing' FROM orders o LEFT JOIN provider_tx p ON p.order_id = o.id WHERE o.status = 'paid' AND p.order_id IS NULL\n"
     "  UNION ALL SELECT o.id, 'mismatch' FROM orders o JOIN provider_tx p ON p.order_id = o.id WHERE o.status = 'paid' AND p.amount <> o.amount\n) x ORDER BY id;\nEOF\n"
     "head /tmp/recon.txt; wc -l < /tmp/recon.txt\n\n"
     "# 서비스 사이의 결과는 결국 어긋난다. 실시간으로 다 막으려 하기보다 매일 상대 기록과 맞춰 보는 대사 작업을 두고, 종류마다 처리(환불·재조회·수동 확인)를 정해 둔다",
     S3, [chk('환불·누락·금액 불일치 주문이 모두 맞다', '[ "$(grep . /tmp/recon.txt 2>/dev/null | tr -s " \\t" "  " | sed "s/ *$//" | md5sum)" = "$(md5sum < /srv/.lab_ans3)" ]')])

# 4 되돌리기 역순
S4 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("reserve_stock charge_card create_shipment send_mail", S, " "); t=1764900000
  for(o=101;o<=160;o++){ k=1+int(rand()*4); fail=(rand()<0.5)
    for(i=1;i<=4;i++){ t+=1+int(rand()*3); if(i<k){ printf "%d order=%d step=%s status=done\n", t, o, S[i] } else if(i==k){ printf "%d order=%d step=%s status=%s\n", t, o, S[i], fail?"failed":"done" } if(i==k && fail) break } } }' > saga.log
awk '{split($2,a,"="); split($3,b,"="); split($4,c,"="); o=a[2]; if(c[2]=="done"){ n[o]++; st[o, n[o]]=b[2] } else if(c[2]=="failed") f[o]=1 }
  END{ for(o in f) for(i=n[o]; i>=1; i--) print o, "undo_" st[o, i] }' saga.log | sort -k1,1n -s > /srv/.lab_ans4
''')
b.nt('실패한 saga 의 되돌리기 명령을 완료한 단계의 역순으로 만들기',
     '주문 saga(여러 서비스의 작업을 단계로 나눠 진행하고, 실패하면 끝난 단계를 되돌리는 방식)는 `reserve_stock → charge_card → create_shipment → send_mail` 순서로 진행되고, 그 기록이 `/srv/lab/saga.log`(`시각 order=번호 step=단계 status=done|failed`)에 있습니다. 어떤 단계가 `failed` 인 주문은 **이미 끝난(done) 단계만** 되돌려야 하고, 되돌리기는 **끝난 순서의 반대**로 해야 합니다(예: 결제 취소 → 재고 풀기). 실패한 단계 자체는 되돌리지 않습니다.\n\n'
     '실패한 주문마다 되돌리기 명령 `주문번호 undo_단계` 를 한 줄씩, **주문 번호 오름차순**, 같은 주문 안에서는 **역순**으로 `/tmp/compensate.txt` 에 쓰세요. 끝난 단계가 하나도 없는 실패 주문은 줄이 없습니다.',
     '`awk` 로 주문마다 done 단계를 순서대로 배열에 모으고(`st[주문, ++n[주문]] = 단계`), failed 를 본 주문을 표시해 둔 뒤, `END` 에서 실패 주문마다 n 부터 1 까지 거꾸로 출력합니다. 주문 번호 순 정렬은 `sort -k1,1n -s`(같은 주문 안의 순서는 유지)로 합니다.',
     "awk '{split($2, a, \"=\"); split($3, b, \"=\"); split($4, c, \"=\"); o = a[2]\n  if (c[2] == \"done\") {n[o]++; st[o, n[o]] = b[2]} else if (c[2] == \"failed\") f[o] = 1}\n"
     "  END {for (o in f) for (i = n[o]; i >= 1; i--) print o, \"undo_\" st[o, i]}' /srv/lab/saga.log | sort -k1,1n -s > /tmp/compensate.txt\nhead /tmp/compensate.txt\n\n"
     "# 되돌리기는 뒤에 한 일이 앞의 일에 기대므로 역순이 안전하다(배송을 취소한 뒤 결제를 취소하고, 그 뒤 재고를 푼다). 되돌리기도 실패할 수 있으니 각 되돌리기는 멱등하게 만들고 다시 시도한다",
     S4, [chk('되돌리기 명령이 맞는 순서로 모두 있다', '[ "$(grep . /tmp/compensate.txt 2>/dev/null | tr -s " " | sed "s/ *$//" | md5sum)" = "$(md5sum < /srv/.lab_ans4)" ]')])

b.choice('결정 기록이 없는 준비된 트랜잭션',
         '조정자의 결정 기록에 주문 7 은 "prepared" 까지만 있고 commit/abort 결정이 없습니다. 참가자 DB 에는 `pay-7`, `stk-7` 이 PREPARE 된 채 남아 있습니다. 어떻게 정리해야 할까요?',
         '조정자가 "확정" 을 누구에게라도 알렸다면 기록에 남았어야 합니다.',
         ['둘 다 취소한다(결정이 없으면 취소로 본다)', '둘 다 확정한다(이미 준비되었으니)', '결제만 확정하고 재고는 취소한다', '그대로 두면 저절로 정리된다'], 0,
         '조정자는 확정을 알리기 전에 결정을 먼저 기록합니다. 기록이 없다면 아무 참가자도 확정 지시를 받지 않았으므로 모두 취소해도 어긋나지 않습니다(presumed abort). 그대로 두면 잠금을 쥔 채 영영 남고, 한쪽만 확정하면 결제와 재고가 어긋납니다.')

b.fill('준비된 채 남은 XA 트랜잭션 찾기',
       '조정자가 죽은 뒤 참가자 DB 에 PREPARE 된 채 남은 XA 트랜잭션의 이름(xid)을 보려 합니다. 빈칸을 고르세요.',
       '준비된 트랜잭션 목록을 "되찾아" 보여 주는 명령입니다.',
       "mariadb -e 'XA {0}'",
       ['RECOVER', 'END', 'PREPARE', 'START'], [0],
       '`XA RECOVER` 는 PREPARE 된 채 남은 XA 트랜잭션 목록을 보여 줍니다(data 열이 xid). 그 이름으로 다른 연결에서 `XA COMMIT` 이나 `XA ROLLBACK` 을 실행해 정리합니다. `START`·`END`·`PREPARE` 는 트랜잭션을 진행하는 단계 명령입니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/undo.awk', runs=['awk -f /srv/lab/undo.awk /srv/lab/saga.log | sort -k1,1n -s > /tmp/compensate.txt', 'head /tmp/compensate.txt'], run=True, hint='`awk` 에서 거꾸로 도는 반복은 `for (i = 5; i >= 1; i--)` 입니다. 글자를 이어 붙일 때는 `"undo_" st[order, i]` 처럼 나란히 적습니다. `sort -k1,1n -s` 는 주문 번호 순으로 놓되 같은 주문 안의 순서는 그대로 둡니다.', code=r'''
# 사용: awk -f /srv/lab/undo.awk /srv/lab/saga.log | sort -k1,1n -s
{
  split($2, a, "="); split($3, b, "="); split($4, c, "=")
  order = a[2]; step = b[2]; status = c[2]
  if (status == "done") {
    # n[주문]: 끝난 단계의 수,  st[주문, 순서]: 그 순서에 끝난 단계
    n[order]++
    st[order, n[order]] = step
  }
  #[ 상태가 failed 이면 failed[주문] = 1 로 표시한다
  #> 실패한 단계 자체는 st 에 넣지 않으니 되돌리지 않는다
  if (status == "failed") failed[order] = 1
  #]
}
END {
  for (order in failed) {
    #[ 끝난 단계를 마지막(n[주문])부터 1 까지 거꾸로 돌며 "주문번호 undo_단계" 를 찍는다
    #> 뒤에 한 일부터 되돌린다
    for (i = n[order]; i >= 1; i--) print order, "undo_" st[order, i]
    #]
  }
}
'''),
})

if __name__ == '__main__':
    preview(b)
