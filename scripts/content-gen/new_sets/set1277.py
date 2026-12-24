import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1277: 시스템 설계 단원 92(여러 서비스에 걸친 작업) 실습 4 — 1083 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 92 는 실습 31%(902·903·1083).
# 비교한 세트: 900·901(퀴즈: 되돌리는 동작·되돌릴 수 없는 단계·중간 상태·결과 모름·늦은 승인·멈춘 흐름·합칠지·2단계 커밋·단계 순서),
#   902(셸 앱: 결제 거절 시 재고 돌려놓기·메일은 마지막·돌려놓기 재시도), 903(멈춘 흐름 정리·시간 초과 뒤 조회·취소 뒤 온 승인),
#   1083(XA 정리·임시 예약 만료·결제사 대사·되돌리기 역순), 1059(유일 키·INSERT IGNORE+ROW_COUNT 로 알림 한 번), 862·861(중복 요청·잠금),
#   871·1110·1128·1202(아웃박스·릴레이), 1076·1112·787·788(백오프·지터·재시도 증폭), 795·1215·1231(여러 서비스 로그·trace 전파), 1253(임대·접수 번호).
#   그래서 아웃박스 릴레이·trace 전파·백오프·예약 만료는 넣지 않았다. 겹치지 않게:
#   1 되돌리기가 "잡기 전 수량" 으로 덮어써 다른 주문의 차감을 지움 → 상대 값으로 되돌리고 한 번만(saga 의 lost update; 902·903 은 재고 +1 이 이미 맞는 앱).
#   2 참가자(TCC) 쪽: 취소가 잡기보다 먼저 온 "빈 취소" 를 성공으로 기록해 늦게 온 잡기를 거절(903:3 은 주문 서비스가 늦은 결제 승인을 받는 쪽).
#   3 결제·재고 두 응답을 어떤 순서로·여러 번·동시에 받아도 확정과 메일은 한 번(응답 합치기; 1059:2 는 같은 알림 하나의 중복).
#   4 결제(되돌리기 비싼 기준점) 뒤 단계의 일시 오류는 결제를 되돌리지 말고 앞으로 다시 시도, 끝내 안 되면 사람에게(901:6 은 순서 고르기, 902:2 는 메일 위치).
# 샌드박스 linux-db(etude-linux + MariaDB 10.6). 서비스는 셸 스크립트, 서비스마다의 DB 는 한 MariaDB 안의 데이터베이스로 흉내 낸다.
#   setup 이 DBUP 으로 MariaDB 를 띄운다. 채점은 매번 무작위 상품·주문 번호로 학습자가 고친 스크립트를 돌려 결과 행으로 판단한다(재실행 가능). 채점은 dash.
#   2·3번의 동시 실행 채점에서 고친 풀이가 통과하는 것을 2026-12-15 ldb-d 에서 확인했다. 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body, files=()):
    s = DBUP + "; rm -rf /srv/lab /srv/.lab*; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s + '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"

# 채점마다 새 번호(재실행해도 겹치지 않게)
NEW = "B=$(( $(od -An -N4 -tu4 /dev/urandom) % 900000000 + 100000000 )); "

b = SetBuilder(1277, '되돌리기와 취소의 순서 실습: 덮어쓰는 되돌리기, 먼저 온 취소, 두 응답 합치기, 결제 뒤에는 앞으로',
               '진짜 MariaDB 위의 셸 서비스들로 여러 서비스에 걸친 작업의 함정을 고칩니다. 잡기 전 수량으로 덮어써 다른 주문의 차감을 지우는 되돌리기를 고치고, '
               '잡기보다 먼저 도착한 취소를 기록해 늦게 온 잡기를 거절하고, 결제·재고 응답을 어떤 순서로 몇 번 받아도 주문 확정과 메일이 한 번만 일어나게 하고, '
               '결제 뒤 단계의 일시 오류에는 결제를 취소하지 않고 다시 시도하게 바꿉니다.',
               'linux-db', '시스템 설계', 92, 0, '🔁',
               [{"title": "microservices.io: Saga", "url": "https://microservices.io/patterns/data/saga.html"},
                {"title": "MariaDB: UPDATE (다중 표)", "url": "https://mariadb.com/kb/en/update/"},
                {"title": "MariaDB: INSERT IGNORE", "url": "https://mariadb.com/kb/en/insert-ignore/"},
                {"title": "MariaDB: ROW_COUNT", "url": "https://mariadb.com/kb/en/row_count/"}], 1277)
b.use_case = '여러 서비스에 걸친 주문에서 되돌리기가 남의 변경을 지우거나, 늦게 온 요청이 재고를 붙잡거나, 확정 메일이 두 번 가거나, 일시 오류에 결제를 취소하는 일을 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 덮어쓰는 되돌리기
STOCK1 = r'''#!/bin/sh
# 재고 서비스. 사용: stock.sh take 주문번호 상품 수량 | stock.sh release 주문번호
M="mariadb -N stock"
case "$1" in
take)
  $M -e "BEGIN; SELECT qty INTO @before FROM items WHERE sku = $3 FOR UPDATE;
         UPDATE items SET qty = qty - $4 WHERE sku = $3;
         INSERT INTO holds (order_id, sku, n, before_qty) VALUES ($2, $3, $4, @before); COMMIT;" ;;
release)
  # 주문이 잡기 전에 저장해 둔 수량으로 되돌린다
  $M -e "UPDATE items i JOIN holds h ON h.sku = i.sku SET i.qty = h.before_qty WHERE h.order_id = $2" ;;
*) echo "사용: $0 take 주문번호 상품 수량 | release 주문번호" >&2; exit 2 ;;
esac
'''
S1 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS stock; CREATE DATABASE stock; USE stock;
CREATE TABLE items (sku BIGINT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE holds (order_id BIGINT NOT NULL, sku BIGINT NOT NULL, n INT NOT NULL, before_qty INT NOT NULL,
  released TINYINT NOT NULL DEFAULT 0, PRIMARY KEY (order_id, sku)) ENGINE=InnoDB;
INSERT INTO items SELECT seq, 100 FROM seq_1_to_5;"
a=$(( $(od -An -N1 -tu1 /dev/urandom) % 5 + 2 )); c=$(( $(od -An -N1 -tu1 /dev/urandom) % 5 + 2 ))
./stock.sh take 101 1 $a; ./stock.sh take 102 1 $c; ./stock.sh release 101
''', [('stock.sh', STOCK1)])
T1 = NEW + "S=$B; mariadb stock -e \"INSERT INTO items VALUES ($S, 1000)\"; q() { mariadb -N stock -e \"SELECT qty FROM items WHERE sku = $S\"; }; "
b.nt('되돌리기가 다른 주문의 재고 차감까지 지운다',
     '재고 서비스 `/srv/lab/stock.sh` 는 주문이 재고를 잡을 때(`take`) 잡기 전 수량을 `stock.holds.before_qty` 에 적어 두고, 결제가 실패해 되돌릴 때(`release`) 그 수량으로 **덮어씁니다**. '
     '방금 주문 101 과 102 가 상품 1 을 잡은 뒤 101 만 되돌렸는데, 102 가 잡은 수량까지 재고에 돌아왔습니다(`stock.items` 와 `stock.holds` 를 비교해 보세요).\n\n'
     '`release` 를 고쳐 다음을 지키세요. `take` 와 표 구조는 그대로 둡니다.\n\n'
     '- 되돌리면 **그 주문이 잡은 수량만큼만** 재고가 늘어납니다. 그 사이 다른 주문이 잡은 수량은 그대로 빠져 있어야 합니다.\n'
     '- 같은 주문을 두 번 되돌려도(되돌리기 재시도) 재고는 **한 번만** 늘어납니다.\n'
     '- 여러 주문의 잡기·되돌리기가 **동시에** 들어와도 수량이 맞아야 합니다.\n\n'
     '채점은 새 상품을 만들어 고친 `stock.sh` 를 돌립니다. 이미 틀어진 상품 1 의 수량은 고치지 않아도 됩니다.',
     '"이전 값으로 되돌리기" 는 그 사이 다른 쪽이 바꾼 것을 지웁니다(잃어버린 갱신). 한 일의 반대인 `qty = qty + n` 으로 되돌리고, 비어 있는 `released` 열로 이미 되돌렸는지 표시하세요. '
     '두 표를 한 문장으로 바꾸는 `UPDATE items i JOIN holds h ... SET i.qty = ..., h.released = 1 WHERE ... AND h.released = 0` 은 행 잠금 안에서 함께 바뀌어 동시에 두 번 들어와도 한 번만 맞습니다.',
     "cd /srv/lab; mariadb stock -e 'SELECT * FROM items WHERE sku = 1; SELECT * FROM holds'\n"
     "sed -i 's/SET i.qty = h.before_qty WHERE h.order_id = \\$2/SET i.qty = i.qty + h.n, h.released = 1 WHERE h.order_id = $2 AND h.released = 0/' stock.sh\n"
     "grep -n 'released' stock.sh\n\n"
     "# 되돌리기는 '그때 값으로 돌려놓기' 가 아니라 '한 일의 반대' 다. 여러 saga 가 같은 재고를 동시에 바꾸므로 저장해 둔 옛 값으로 덮으면 남의 변경이 사라진다. "
     "되돌리기는 다시 시도될 수 있으니 되돌렸다는 표시를 같은 문장에서 남겨 한 번만 반영한다",
     S1,
     [chk('되돌리면 그 주문이 잡은 수량만 돌아온다',
          T1 + '/srv/lab/stock.sh take ${B}1 $S 3 && /srv/lab/stock.sh take ${B}2 $S 5 && /srv/lab/stock.sh release ${B}1 && [ "$(q)" = 995 ]'),
      chk('같은 주문을 두 번 되돌려도 한 번만 돌아온다',
          T1 + '/srv/lab/stock.sh take ${B}1 $S 3 && /srv/lab/stock.sh take ${B}2 $S 5 && /srv/lab/stock.sh release ${B}1 && /srv/lab/stock.sh release ${B}1 && [ "$(q)" = 995 ] && '
               '/srv/lab/stock.sh release ${B}2 && /srv/lab/stock.sh release ${B}2 && [ "$(q)" = 1000 ]'),
      chk('잡기와 되돌리기가 동시에 들어와도 수량이 맞다',
          T1 + 'for i in $(seq 10 29); do /srv/lab/stock.sh take $B$i $S 1 & done; wait; '
               'for i in $(seq 10 2 28); do /srv/lab/stock.sh release $B$i & /srv/lab/stock.sh release $B$i & done; wait; [ "$(q)" = 990 ]'),
      chk('take 는 그대로 잡은 수량을 뺀다',
          T1 + '/srv/lab/stock.sh take ${B}1 $S 7 && [ "$(q)" = 993 ] && [ "$(mariadb -N stock -e "SELECT CONCAT(n, \' \', before_qty) FROM holds WHERE order_id = ${B}1")" = "7 1000" ]')])

# ---------------------------------------------------------------- 2 먼저 온 취소
HOLD2 = r'''#!/bin/sh
# 창고 서비스의 임시 잡기(TCC). 지휘 서버가 부른다.
# 사용: hold.sh try 거래번호 상품 수량 | hold.sh confirm 거래번호 | hold.sh cancel 거래번호
# 종료 코드 0 이 아니면 지휘 서버는 같은 명령을 다시 보낸다.
M="mariadb -N wh"
case "$1" in
try)
  $M -e "BEGIN; INSERT INTO tcc (tx_id, sku, n, state) VALUES ('$2', $3, $4, 'tried');
         UPDATE items SET qty = qty - $4 WHERE sku = $3; COMMIT;" ;;
confirm)
  $M -e "UPDATE tcc SET state = 'confirmed' WHERE tx_id = '$2' AND state = 'tried'" ;;
cancel)
  if [ "$($M -e "SELECT COUNT(*) FROM tcc WHERE tx_id = '$2'")" = 0 ]; then
    echo "취소할 잡기가 없음: $2" >&2; exit 1
  fi
  $M -e "UPDATE items i JOIN tcc t ON t.sku = i.sku SET i.qty = i.qty + t.n, t.state = 'cancelled'
         WHERE t.tx_id = '$2' AND t.state = 'tried'" ;;
*) echo "사용: $0 try|confirm|cancel 거래번호 ..." >&2; exit 2 ;;
esac
'''
S2 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS wh; CREATE DATABASE wh; USE wh;
CREATE TABLE items (sku BIGINT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE tcc (tx_id VARCHAR(40) PRIMARY KEY, sku BIGINT NULL, n INT NOT NULL DEFAULT 0,
  state ENUM('tried','confirmed','cancelled') NOT NULL) ENGINE=InnoDB;
INSERT INTO items SELECT seq, 50 FROM seq_1_to_5;"
t=tx-$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
./hold.sh cancel $t 2>> /srv/lab/coordinator.log || echo "$(date +%s) cancel $t 실패, 다시 보냄" >> /srv/lab/coordinator.log
./hold.sh cancel $t 2>> /srv/lab/coordinator.log || echo "$(date +%s) cancel $t 실패, 다시 보냄" >> /srv/lab/coordinator.log
./hold.sh try $t 2 3
echo "$(date +%s) try $t 늦게 도착(네트워크 지연), 처리됨" >> /srv/lab/coordinator.log
''', [('hold.sh', HOLD2)])
T2 = NEW + "S=$B; mariadb wh -e \"INSERT INTO items VALUES ($S, 100)\"; q() { mariadb -N wh -e \"SELECT qty FROM items WHERE sku = $S\"; }; H=/srv/lab/hold.sh; "
b.nt('잡기보다 먼저 도착한 취소, 그 뒤에 온 잡기',
     '창고 서비스 `/srv/lab/hold.sh` 는 지휘 서버의 `try`(재고 임시 잡기) → `confirm`(확정) 또는 `cancel`(취소)을 받습니다. 지휘 서버는 `try` 가 시간 초과로 끝나면 `cancel` 을 보내고, 종료 코드가 0 이 될 때까지 다시 보냅니다. '
     '그런데 `try` 가 네트워크에서 늦어 `cancel` 이 **먼저** 도착하면, 지금 코드는 "취소할 잡기가 없음" 으로 실패해 지휘 서버가 취소를 계속 다시 보내고, '
     '뒤늦게 도착한 `try` 는 그대로 처리되어 아무도 풀지 않는 잡기가 남습니다(`/srv/lab/coordinator.log` 와 `wh.tcc`·`wh.items` 의 상품 2 를 보세요).\n\n'
     '`hold.sh` 를 고쳐 다음을 지키세요.\n\n'
     '- 잡기가 없는 거래의 `cancel` 은 **성공**(종료 코드 0)으로 끝나고, 그 거래가 취소되었다는 사실을 남깁니다.\n'
     '- 취소된 거래에 늦게 온 `try` 는 **거절**(종료 코드 0 이 아님)하고 재고를 빼지 않습니다.\n'
     '- 잡은 뒤 온 `cancel` 은 재고를 한 번만 돌려놓습니다(두 번 와도). 확정된 잡기는 `cancel` 이 와도 돌려놓지 않습니다. `confirm` 은 그대로 둡니다.\n'
     '- `try` 와 `cancel` 이 **동시에** 도착해도 결과가 맞아야 합니다.',
     '`tx_id` 가 기본 키라서, 취소를 `tcc` 에 한 줄(`state = \'cancelled\'`)로 남겨 두면 늦게 온 `try` 의 `INSERT` 는 중복 키로 실패하고 같은 트랜잭션의 재고 차감도 일어나지 않습니다. '
     '"찾아보고 없으면 넣기" 는 그 틈에 `try` 가 끼어들 수 있으니, `INSERT IGNORE INTO tcc (tx_id, state) VALUES (..., \'cancelled\')` 로 먼저 자리를 잡고, 이어서 기존 `UPDATE ... WHERE state = \'tried\'` 로 잡힌 것만 돌려놓으면 됩니다.',
     "cd /srv/lab; cat coordinator.log; mariadb wh -e 'SELECT * FROM tcc; SELECT * FROM items WHERE sku = 2'\n"
     "perl -0pi -e 's/  if \\[ \"\\$\\(\\$M -e \"SELECT COUNT.*?\\n  fi\\n/  \\$M -e \"INSERT IGNORE INTO tcc (tx_id, state) VALUES (\\x27\\$2\\x27, \\x27cancelled\\x27)\" || exit 1\\n/s' hold.sh\n"
     "sed -n '/^cancel)/,/;;/p' hold.sh\n\n"
     "# 참가자는 취소가 잡기보다 먼저 올 수 있다고 보고, 빈 취소를 성공으로 처리하되 '이 거래는 취소됨' 을 남겨 늦게 온 잡기를 막는다. "
     "남기는 일과 잡는 일이 같은 유일 키에서 부딪히게 하면 동시에 와도 둘 중 하나만 이긴다",
     S2,
     [chk('잡기가 없는 거래의 취소는 성공하고 재고는 그대로다',
          T2 + '$H cancel t$B-1 && [ "$(q)" = 100 ]'),
      chk('취소된 거래에 늦게 온 잡기는 거절되고 재고를 빼지 않는다',
          T2 + '$H cancel t$B-2 && ! $H try t$B-2 $S 4 2>/dev/null && [ "$(q)" = 100 ] && '
               '[ "$(mariadb -N wh -e "SELECT COUNT(*) FROM tcc WHERE tx_id = \'t$B-2\' AND state = \'tried\'")" = 0 ]'),
      chk('잡은 뒤 취소가 두 번 와도 한 번만 돌려놓는다',
          T2 + '$H try t$B-3 $S 4 && [ "$(q)" = 96 ] && $H cancel t$B-3 && $H cancel t$B-3 && [ "$(q)" = 100 ]'),
      chk('확정된 잡기는 취소가 와도 그대로다',
          T2 + '$H try t$B-4 $S 6 && $H confirm t$B-4 && $H cancel t$B-4; [ "$(q)" = 94 ] && '
               '[ "$(mariadb -N wh -e "SELECT state FROM tcc WHERE tx_id = \'t$B-4\'")" = confirmed ]'),
      chk('잡기와 취소가 동시에 와도 취소된 거래의 재고는 모두 돌아온다',
          T2 + 'for i in $(seq 1 30); do $H try t$B-c$i $S 1 >/dev/null 2>&1 & $H cancel t$B-c$i >/dev/null 2>&1 & done; wait; '
               '[ "$(q)" = 100 ] && [ "$(mariadb -N wh -e "SELECT COUNT(*) FROM tcc WHERE tx_id LIKE \'t$B-c%\' AND state = \'tried\'")" = 0 ]')])

# ---------------------------------------------------------------- 3 두 응답 합치기
REPLY3 = r'''#!/bin/sh
# 주문 서비스가 받는 응답 처리. 결제 서비스와 재고 서비스가 각자 끝나면 부른다.
# 사용: on_reply.sh 주문번호 pay|stock
M="mariadb -N shop"
case "$2" in
stock)
  $M -e "UPDATE orders SET stock_ok = 1 WHERE id = $1" ;;
pay)
  $M -e "UPDATE orders SET pay_ok = 1 WHERE id = $1"
  # 결제 응답은 재고 응답 뒤에 온다
  if [ "$($M -e "SELECT stock_ok FROM orders WHERE id = $1")" = 1 ]; then
    $M -e "UPDATE orders SET status = 'confirmed' WHERE id = $1"
    /srv/lab/mail.sh $1
  fi ;;
*) echo "사용: $0 주문번호 pay|stock" >&2; exit 2 ;;
esac
'''
MAIL3 = '#!/bin/sh\n# 손님에게 "주문 확정" 메일을 보낸다(되돌릴 수 없음). 보낸 기록을 남긴다\necho "$(date +%s) 주문 확정 메일 $1" >> /srv/lab/mail.log\n'
S3 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id BIGINT PRIMARY KEY, status ENUM('pending','confirmed') NOT NULL DEFAULT 'pending',
  pay_ok TINYINT NOT NULL DEFAULT 0, stock_ok TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB;
INSERT INTO orders (id) VALUES (701), (702), (703);"
: > mail.log
./on_reply.sh 701 stock; ./on_reply.sh 701 pay
./on_reply.sh 702 pay; ./on_reply.sh 702 stock
./on_reply.sh 703 stock; ./on_reply.sh 703 pay; ./on_reply.sh 703 pay
''', [('on_reply.sh', REPLY3), ('mail.sh', MAIL3)])
T3 = NEW + "R=/srv/lab/on_reply.sh; st() { mariadb -N shop -e \"SELECT status FROM orders WHERE id = $1\"; }; ml() { grep -c \" $1\\$\" /srv/lab/mail.log; }; "
b.nt('결제와 재고 응답을 둘 다 받아야 확정, 메일은 한 번',
     '주문 서비스는 결제 서비스와 재고 서비스에 동시에 일을 맡기고, 둘이 끝나면 각자 `/srv/lab/on_reply.sh 주문번호 pay|stock` 를 부릅니다. 두 응답이 다 와야 주문을 `confirmed` 로 바꾸고 `/srv/lab/mail.sh` 로 확정 메일을 보냅니다. '
     '그런데 지금 코드는 결제 응답이 늘 나중에 온다고 가정합니다. 주문 701·702·703 의 결과(`shop.orders`, `/srv/lab/mail.log`)를 보세요: 응답 순서가 바뀐 주문은 영영 확정되지 않고, 응답이 다시 온 주문은 메일이 두 번 갔습니다.\n\n'
     '`on_reply.sh` 를 고쳐, 두 응답이 **어떤 순서로** 오든, 같은 응답이 **여러 번** 오든, 두 응답이 **동시에** 오든 다음을 지키세요.\n\n'
     '- 두 응답이 모두 온 주문만 `confirmed` 가 되고, 확정 메일은 주문마다 **정확히 한 번** 갑니다.\n'
     '- 응답이 하나만 온 주문은 `pending` 으로 남고 메일이 가지 않습니다.\n\n'
     '채점은 새 주문을 만들어 고친 `on_reply.sh` 를 부르고 `mail.log` 에서 주문번호로 메일 수를 셉니다. `mail.sh` 는 그대로 둡니다.',
     '응답 종류마다 자기 열만 1 로 바꾼 뒤, 확인과 확정을 **한 문장**으로 하세요: `UPDATE orders SET status = \'confirmed\' WHERE id = ... AND pay_ok = 1 AND stock_ok = 1 AND status = \'pending\'`. '
     '이 문장이 실제로 바꾼 줄 수(`SELECT ROW_COUNT()` 를 같은 연결에서)가 1 일 때만 메일을 보내면, 동시에 두 응답이 와도 한쪽만 확정에 성공합니다. "읽어 보고 둘 다 1 이면 확정" 은 두 응답이 함께 읽으면 둘 다 보냅니다.',
     "cd /srv/lab; mariadb shop -e 'SELECT * FROM orders'; cat mail.log\n"
     "cat > on_reply.sh <<'EOF'\n#!/bin/sh\n# 주문 서비스가 받는 응답 처리. 사용: on_reply.sh 주문번호 pay|stock\nM=\"mariadb -N shop\"\n"
     "case \"$2\" in\n  pay) col=pay_ok ;;\n  stock) col=stock_ok ;;\n  *) echo \"사용: $0 주문번호 pay|stock\" >&2; exit 2 ;;\nesac\n"
     "n=$($M -e \"UPDATE orders SET $col = 1 WHERE id = $1;\n  UPDATE orders SET status = 'confirmed' WHERE id = $1 AND pay_ok = 1 AND stock_ok = 1 AND status = 'pending';\n  SELECT ROW_COUNT();\") || exit 1\n"
     "[ \"$n\" = 1 ] && /srv/lab/mail.sh $1\nexit 0\nEOF\n"
     "./on_reply.sh 702 stock; mariadb shop -e 'SELECT * FROM orders'; cat mail.log\n\n"
     "# 여러 서비스의 응답을 모으는 쪽은 응답의 순서·중복·동시 도착을 가정하지 않는다. '모두 모였다' 는 판단과 상태 바꾸기를 한 번의 조건부 갱신으로 묶고, "
     "되돌릴 수 없는 일(메일)은 그 갱신에 성공한 한 쪽만 한다",
     S3,
     [chk('결제 응답이 먼저 와도 확정되고 메일이 한 번 간다',
          T3 + 'o=${B}1; mariadb shop -e "INSERT INTO orders (id) VALUES ($o)"; $R $o pay; $R $o stock; [ "$(st $o)" = confirmed ] && [ "$(ml $o)" = 1 ]'),
      chk('재고 응답이 먼저 와도 확정되고 메일이 한 번 간다',
          T3 + 'o=${B}2; mariadb shop -e "INSERT INTO orders (id) VALUES ($o)"; $R $o stock; $R $o pay; [ "$(st $o)" = confirmed ] && [ "$(ml $o)" = 1 ]'),
      chk('같은 응답이 다시 와도 메일은 한 번이다',
          T3 + 'o=${B}3; mariadb shop -e "INSERT INTO orders (id) VALUES ($o)"; $R $o stock; $R $o pay; $R $o pay; $R $o stock; [ "$(st $o)" = confirmed ] && [ "$(ml $o)" = 1 ]'),
      chk('응답이 하나만 온 주문은 확정하지 않는다',
          T3 + 'o=${B}4; p=${B}5; mariadb shop -e "INSERT INTO orders (id) VALUES ($o), ($p)"; $R $o pay; $R $o pay; $R $p stock; '
               '[ "$(st $o)" = pending ] && [ "$(st $p)" = pending ] && [ "$(ml $o)" = 0 ] && [ "$(ml $p)" = 0 ]'),
      chk('두 응답이 동시에 여러 번 와도 주문마다 메일은 한 번이다',
          T3 + 'mariadb shop -e "INSERT INTO orders (id) SELECT ${B}00 + seq FROM seq_10_to_29"; '
               'for i in $(seq 10 29); do $R $B$i pay & $R $B$i stock & $R $B$i pay & $R $B$i stock & done; wait; '
               '[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM orders WHERE id BETWEEN ${B}10 AND ${B}29 AND status = \'confirmed\'")" = 20 ] && '
               'for i in $(seq 10 29); do [ "$(ml $B$i)" = 1 ] || exit 1; done')])

# ---------------------------------------------------------------- 4 결제 뒤에는 앞으로
SAGA4 = r'''#!/bin/sh
# 주문 흐름 지휘. 사용: saga.sh 주문번호 상품 금액
# 단계: 재고 잡기(되돌릴 수 있음) → 결제(되돌리면 수수료·손님 문의) → 배송 요청
D=/srv/lab; M="mariadb -N orders"
$M -e "INSERT INTO orders VALUES ($1, $2, $3, 'pending')" || exit 1
if ! $D/stock.sh take $2; then
  $M -e "UPDATE orders SET status = 'cancelled' WHERE id = $1"; exit 1
fi
if ! $D/pay.sh charge $1 $3; then
  $D/stock.sh release $2
  $M -e "UPDATE orders SET status = 'cancelled' WHERE id = $1"; exit 1
fi
if ! $D/ship.sh create $1; then
  $D/pay.sh refund $1
  $D/stock.sh release $2
  $M -e "UPDATE orders SET status = 'cancelled' WHERE id = $1"; exit 1
fi
$M -e "UPDATE orders SET status = 'done' WHERE id = $1"
'''
STOCK4 = r'''#!/bin/sh
# 재고 서비스. 사용: stock.sh take 상품 | stock.sh release 상품
M="mariadb -N stock"
case "$1" in
take) [ "$($M -e "UPDATE items SET qty = qty - 1 WHERE sku = $2 AND qty > 0; SELECT ROW_COUNT()")" = 1 ] || { echo "품절: $2" >&2; exit 1; } ;;
release) $M -e "UPDATE items SET qty = qty + 1 WHERE sku = $2" ;;
esac
'''
PAY4 = r'''#!/bin/sh
# 결제 서비스. 사용: pay.sh charge 주문번호 금액 | pay.sh refund 주문번호
# 한 번에 50000 원을 넘는 결제는 거절한다
M="mariadb -N pay"
case "$1" in
charge) [ "$3" -le 50000 ] || { echo "결제 거절: $2" >&2; exit 1; }
        $M -e "INSERT INTO charges VALUES ($2, $3, 'captured')" ;;
refund) $M -e "UPDATE charges SET status = 'refunded' WHERE order_id = $2" ;;
esac
'''
SHIP4 = r'''#!/bin/sh
# 배송 서비스. 사용: ship.sh create 주문번호
# 같은 주문번호로 여러 번 불러도 배송은 하나만 생긴다. 바쁠 때는 일시 오류(종료 코드 75)를 낸다
M="mariadb -N ship"
if [ "$($M -e "UPDATE faults SET remaining = remaining - 1 WHERE order_id = $2 AND remaining > 0; SELECT ROW_COUNT()")" = 1 ]; then
  echo "배송 서비스 일시 오류(잠시 뒤 다시): $2" >&2; exit 75
fi
$M -e "INSERT IGNORE INTO shipments VALUES ($2)"
'''
S4 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS orders; DROP DATABASE IF EXISTS stock; DROP DATABASE IF EXISTS pay; DROP DATABASE IF EXISTS ship;
CREATE DATABASE orders; CREATE DATABASE stock; CREATE DATABASE pay; CREATE DATABASE ship;
CREATE TABLE orders.orders (id BIGINT PRIMARY KEY, sku BIGINT NOT NULL, amount INT NOT NULL, status VARCHAR(20) NOT NULL) ENGINE=InnoDB;
CREATE TABLE stock.items (sku BIGINT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE pay.charges (order_id BIGINT PRIMARY KEY, amount INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;
CREATE TABLE ship.shipments (order_id BIGINT PRIMARY KEY) ENGINE=InnoDB;
CREATE TABLE ship.faults (order_id BIGINT PRIMARY KEY, remaining INT NOT NULL) ENGINE=InnoDB;
USE stock; INSERT INTO stock.items SELECT seq, 20 FROM seq_1_to_5;"
f=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 + 1 ))
mariadb ship -e "INSERT INTO faults VALUES (801, $f)"
./saga.sh 801 1 30000 2>> /srv/lab/saga.err || true
''', [('saga.sh', SAGA4), ('stock.sh', STOCK4), ('pay.sh', PAY4), ('ship.sh', SHIP4)])
T4 = (NEW + "S=$B; o=$B; mariadb stock -e \"INSERT INTO items VALUES ($S, 10)\"; "
      "q() { mariadb -N stock -e \"SELECT qty FROM items WHERE sku = $S\"; }; st() { mariadb -N orders -e \"SELECT status FROM orders WHERE id = $o\"; }; "
      "pst() { mariadb -N pay -e \"SELECT status FROM charges WHERE order_id = $o\"; }; shp() { mariadb -N ship -e \"SELECT COUNT(*) FROM shipments WHERE order_id = $o\"; }; ")
b.nt('결제 뒤 배송 요청의 일시 오류에 결제를 취소하지 않기',
     '주문 흐름 `/srv/lab/saga.sh 주문번호 상품 금액` 은 재고 잡기 → 결제 → 배송 요청 순서로 서비스를 부릅니다. 지금은 **어느 단계든** 실패하면 앞 단계를 모두 되돌립니다. '
     '배송 서비스(`ship.sh`)는 바쁠 때 일시 오류(종료 코드 75)를 내지만 다시 부르면 결국 되고, 같은 주문번호로 여러 번 불러도 배송은 하나만 생깁니다. '
     '그런데 이 일시 오류 때문에 결제가 환불되고 주문이 취소되어, 손님은 결제했던 주문을 처음부터 다시 해야 합니다(주문 801: `orders.orders`, `pay.charges`, `/srv/lab/saga.err`).\n\n'
     '`saga.sh` 를 고쳐 다음을 지키세요.\n\n'
     '- 결제가 된 뒤 배송 요청이 실패하면 결제·재고를 되돌리지 말고, 배송 요청을 **최대 5번까지**(처음 호출 포함) 다시 부르세요. 성공하면 주문은 `done` 입니다.\n'
     '- 5번 모두 실패하면 되돌리지 않고 주문을 `needs_attention`(사람이 볼 주문)으로 두고 끝냅니다.\n'
     '- 재고 잡기나 결제가 실패했을 때의 처리(앞 단계 되돌리고 `cancelled`)는 그대로 둡니다.\n\n'
     '채점은 일시 오류 횟수(`ship.faults`)를 정해 둔 새 주문으로 고친 `saga.sh` 를 돌립니다. 서비스 스크립트는 그대로 둡니다.',
     '결제처럼 되돌리기 비싼 단계가 성공하면, 그 뒤 단계는 "되돌리기" 가 아니라 "될 때까지 다시" 로 끝내는 편이 낫습니다(뒤 단계는 다시 불러도 안전해야 하고, 배송 서비스가 이미 그렇습니다). '
     '`i=1; while [ $i -le 5 ]; do $D/ship.sh create $1 && break; i=$((i+1)); sleep 0.2; done` 처럼 돌린 뒤 `i` 가 5 를 넘었는지로 성공을 가르면 됩니다. 셸은 dash 라 `{1..5}` 는 쓸 수 없습니다.',
     "cd /srv/lab; mariadb -e 'SELECT * FROM orders.orders; SELECT * FROM pay.charges'; cat saga.err\n"
     "cat > saga.sh <<'EOF'\n#!/bin/sh\n# 주문 흐름 지휘. 사용: saga.sh 주문번호 상품 금액\nD=/srv/lab; M=\"mariadb -N orders\"\n"
     "$M -e \"INSERT INTO orders VALUES ($1, $2, $3, 'pending')\" || exit 1\n"
     "if ! $D/stock.sh take $2; then\n  $M -e \"UPDATE orders SET status = 'cancelled' WHERE id = $1\"; exit 1\nfi\n"
     "if ! $D/pay.sh charge $1 $3; then\n  $D/stock.sh release $2\n  $M -e \"UPDATE orders SET status = 'cancelled' WHERE id = $1\"; exit 1\nfi\n"
     "# 결제가 된 뒤에는 되돌리지 않고 앞으로: 배송 요청을 최대 5번\ni=1\nwhile [ $i -le 5 ]; do\n  $D/ship.sh create $1 && break\n  i=$((i + 1)); sleep 0.2\ndone\n"
     "if [ $i -gt 5 ]; then\n  $M -e \"UPDATE orders SET status = 'needs_attention' WHERE id = $1\"; exit 1\nfi\n"
     "$M -e \"UPDATE orders SET status = 'done' WHERE id = $1\"\nEOF\n"
     "mariadb ship -e 'INSERT INTO faults VALUES (802, 2)'; ./saga.sh 802 2 20000; mariadb -e 'SELECT * FROM orders.orders WHERE id = 802'\n\n"
     "# saga 의 단계는 되돌릴 수 있는 단계 → 기준점(되돌리기 비싼 결제) → 다시 하면 되는 단계 순으로 둔다. 기준점 앞의 실패는 뒤로(되돌리기), 뒤의 실패는 앞으로(다시 시도) 복구하고, "
     "다시 해도 안 되면 자동으로 되돌리지 말고 사람에게 넘긴다",
     S4,
     [chk('배송 요청이 두 번 일시 오류를 내도 주문이 끝나고 결제는 그대로다',
          T4 + 'mariadb ship -e "INSERT INTO faults VALUES ($o, 2)"; /srv/lab/saga.sh $o $S 30000 2>/dev/null; '
               '[ "$(st)" = done ] && [ "$(pst)" = captured ] && [ "$(shp)" = 1 ] && [ "$(q)" = 9 ]'),
      chk('5번 모두 실패하면 되돌리지 않고 사람이 볼 주문으로 둔다',
          T4 + 'mariadb ship -e "INSERT INTO faults VALUES ($o, 100)"; /srv/lab/saga.sh $o $S 30000 2>/dev/null; '
               '[ "$(st)" = needs_attention ] && [ "$(pst)" = captured ] && [ "$(shp)" = 0 ] && [ "$(q)" = 9 ] && '
               '[ "$(mariadb -N ship -e "SELECT remaining FROM faults WHERE order_id = $o")" = 95 ]'),
      chk('결제가 거절되면 재고를 돌려놓고 취소한다(그대로)',
          T4 + '/srv/lab/saga.sh $o $S 90000 2>/dev/null; [ "$(st)" = cancelled ] && [ -z "$(pst)" ] && [ "$(shp)" = 0 ] && [ "$(q)" = 10 ]'),
      chk('품절이면 결제하지 않고 취소한다(그대로)',
          T4 + 'mariadb stock -e "UPDATE items SET qty = 0 WHERE sku = $S"; /srv/lab/saga.sh $o $S 30000 2>/dev/null; '
               '[ "$(st)" = cancelled ] && [ -z "$(pst)" ] && [ "$(shp)" = 0 ] && [ "$(q)" = 0 ]'),
      chk('일시 오류가 없으면 바로 끝난다',
          T4 + '/srv/lab/saga.sh $o $S 1000 2>/dev/null; [ "$(st)" = done ] && [ "$(pst)" = captured ] && [ "$(shp)" = 1 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab; mariadb stock -e 'SELECT * FROM items WHERE sku = 1; SELECT * FROM holds'

# 옛 수량(before_qty)으로 덮으면 그 뒤에 팔린 것이 사라진다. 잡았던 만큼(n)만 더하고, 이미 되돌린 줄(released = 1)은 건너뛴다
```edit /srv/lab/stock.sh
 release)
-  # 주문이 잡기 전에 저장해 둔 수량으로 되돌린다
-  $M -e "UPDATE items i JOIN holds h ON h.sku = i.sku SET i.qty = h.before_qty WHERE h.order_id = $2" ;;
+  # 잡았던 만큼 더하고 되돌렸다고 적는다. 이미 되돌린 줄은 건너뛴다
+  $M -e "UPDATE items i JOIN holds h ON h.sku = i.sku SET i.qty = i.qty + h.n, h.released = 1
+         WHERE h.order_id = $2 AND h.released = 0" ;;
```

grep -n released /srv/lab/stock.sh

# 되돌리기는 '그때 값으로 돌려놓기' 가 아니라 '한 일의 반대' 다. 여러 saga 가 같은 재고를 동시에 바꾸므로 저장해 둔 옛 값으로 덮으면 남의 변경이 사라진다. 되돌리기는 다시 시도될 수 있으니 되돌렸다는 표시를 같은 문장에서 남겨 한 번만 반영한다''',
    2: '''cd /srv/lab; cat coordinator.log; mariadb wh -e 'SELECT * FROM tcc; SELECT * FROM items WHERE sku = 2'

# 잡은 적이 없어도 실패로 끝내지 않고 "취소됨" 을 남긴다. tx_id 가 유일 키라 늦게 온 try 의 INSERT 가 막히고, 이미 잡아 둔(tried) 거래면 IGNORE 로 넘어가 아래 UPDATE 가 되돌린다
```edit /srv/lab/hold.sh
 cancel)
-  if [ "$($M -e "SELECT COUNT(*) FROM tcc WHERE tx_id = '$2'")" = 0 ]; then
-    echo "취소할 잡기가 없음: $2" >&2; exit 1
-  fi
+  $M -e "INSERT IGNORE INTO tcc (tx_id, state) VALUES ('$2', 'cancelled')" || exit 1
   $M -e "UPDATE items i JOIN tcc t ON t.sku = i.sku SET i.qty = i.qty + t.n, t.state = 'cancelled'
```

cat /srv/lab/hold.sh

# 참가자는 취소가 잡기보다 먼저 올 수 있다고 보고, 빈 취소를 성공으로 처리하되 '이 거래는 취소됨' 을 남겨 늦게 온 잡기를 막는다. 남기는 일과 잡는 일이 같은 유일 키에서 부딪히게 하면 동시에 와도 둘 중 하나만 이긴다''',
    3: '''cd /srv/lab; mariadb shop -e 'SELECT * FROM orders'; cat mail.log

# 어느 응답이 먼저 오든 자기 칸(pay_ok 또는 stock_ok)만 1 로 바꾼다. 그다음 "둘 다 1 이고 아직 pending 일 때만" 확정해 본다.
# 확정에 성공한 쪽(ROW_COUNT 가 1)만 메일을 보낸다
```edit /srv/lab/on_reply.sh
 case "$2" in
-stock)
-  $M -e "UPDATE orders SET stock_ok = 1 WHERE id = $1" ;;
-pay)
-  $M -e "UPDATE orders SET pay_ok = 1 WHERE id = $1"
-  # 결제 응답은 재고 응답 뒤에 온다
-  if [ "$($M -e "SELECT stock_ok FROM orders WHERE id = $1")" = 1 ]; then
-    $M -e "UPDATE orders SET status = 'confirmed' WHERE id = $1"
-    /srv/lab/mail.sh $1
-  fi ;;
+stock) col=stock_ok ;;
+pay) col=pay_ok ;;
 *) echo "사용: $0 주문번호 pay|stock" >&2; exit 2 ;;
 esac
+n=$($M -e "UPDATE orders SET $col = 1 WHERE id = $1;
+  UPDATE orders SET status = 'confirmed' WHERE id = $1 AND pay_ok = 1 AND stock_ok = 1 AND status = 'pending';
+  SELECT ROW_COUNT();") || exit 1
+[ "$n" = 1 ] && /srv/lab/mail.sh $1
+exit 0
```

cd /srv/lab && ./on_reply.sh 702 stock; mariadb shop -e 'SELECT * FROM orders'; cat mail.log

# 여러 서비스의 응답을 모으는 쪽은 응답의 순서·중복·동시 도착을 가정하지 않는다. '모두 모였다' 는 판단과 상태 바꾸기를 한 번의 조건부 갱신으로 묶고, 되돌릴 수 없는 일(메일)은 그 갱신에 성공한 한 쪽만 한다''',
    4: '''cd /srv/lab; mariadb -e 'SELECT * FROM orders.orders; SELECT * FROM pay.charges'; cat saga.err

# 결제가 된 뒤에는 되돌리지 말고 앞으로 간다: 배송 요청을 최대 5번 하고, 그래도 안 되면 사람이 보게 표시한다
```edit /srv/lab/saga.sh
 fi
-if ! $D/ship.sh create $1; then
-  $D/pay.sh refund $1
-  $D/stock.sh release $2
-  $M -e "UPDATE orders SET status = 'cancelled' WHERE id = $1"; exit 1
+i=1
+while [ $i -le 5 ]; do
+  $D/ship.sh create $1 && break
+  i=$((i + 1)); sleep 0.2
+done
+if [ $i -gt 5 ]; then
+  $M -e "UPDATE orders SET status = 'needs_attention' WHERE id = $1"; exit 1
 fi
```

cd /srv/lab && mariadb ship -e 'INSERT INTO faults VALUES (802, 2)'; ./saga.sh 802 2 20000; mariadb -e 'SELECT * FROM orders.orders WHERE id = 802'

# saga 의 단계는 되돌릴 수 있는 단계 → 기준점(되돌리기 비싼 결제) → 다시 하면 되는 단계 순으로 둔다. 기준점 앞의 실패는 뒤로(되돌리기), 뒤의 실패는 앞으로(다시 시도) 복구하고, 다시 해도 안 되면 자동으로 되돌리지 말고 사람에게 넘긴다''',
})

if __name__ == '__main__':
    preview(b)
