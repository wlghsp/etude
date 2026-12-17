import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 637: 앱에서 생기는 동시성 사고 재현 (1). 백로그: docs/research/content_gap_2026-11-19/gap_db.md 의 "앱 동시성 보강"
# 선행: 502(트랜잭션·락), 557(격리 수준), 558(락 종류). 두 세션은 557 처럼 백그라운드 실행(&)과 wait 로 만든다.
# 재현용 '고장 난 앱 코드'는 /opt/shop 에 넣어 두고, 학습자는 /tmp 에 고친 사본을 만든다(문제마다 /tmp 는 비워진다).

def put(path, text):
    """읽기 쉬운 원문을 base64 로 실어 파일로 만든다 (셸 따옴표가 겹치지 않게)"""
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

BUY_NAIVE = """#!/bin/bash
# 상품 1번을 하나 판다: 재고를 읽고, 앱에서 1을 빼고, 그 값을 다시 쓴다 (sleep 은 앱의 처리 시간)
S=$(mariadb -N shop -e 'SELECT stock FROM products WHERE id=1')
sleep 2
mariadb shop -e "UPDATE products SET stock=$((S-1)) WHERE id=1"
echo sold >> /opt/shop/sold.log
"""
COUPON_NAIVE = """#!/bin/bash
# 쿠폰 WELCOME 을 아직 아무도 안 썼으면 사용 기록을 남기고 사용 처리한다. 사용법: use_coupon.sh 사용자이름
# SELECT SLEEP(2) 는 앱의 처리 시간이다(지우지 않는다)
mariadb shop -e "START TRANSACTION;
SELECT used INTO @u FROM coupons WHERE code='WELCOME';
SELECT SLEEP(2);
INSERT INTO redemptions (code, who) SELECT 'WELCOME', '$1' FROM DUAL WHERE @u = 0;
UPDATE coupons SET used = 1 WHERE code='WELCOME';
COMMIT;" >/dev/null
"""
KILL = "for id in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\"); do mariadb -e \"KILL $id\" >/dev/null 2>&1; done"
SHOP = (DBUP + "; " + KILL + """; mariadb -e 'DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(20), stock INT, price INT, version INT NOT NULL DEFAULT 0) ENGINE=InnoDB;
INSERT INTO products VALUES (1,"pen",10,1000,0);
CREATE TABLE coupons (code VARCHAR(20) PRIMARY KEY, used TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB;
INSERT INTO coupons VALUES ("WELCOME",0);
CREATE TABLE redemptions (id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(20), who VARCHAR(20)) ENGINE=InnoDB;
CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, request_id VARCHAR(40) NOT NULL, item VARCHAR(20)) ENGINE=InnoDB;
INSERT INTO orders (request_id,item) VALUES ("req-1","pen"),("req-1","pen"),("req-2","cup"),("req-3","ink"),("req-3","ink"),("req-3","ink");'; """
        + "mkdir -p /opt/shop; rm -f /opt/shop/sold.log; " + put('/opt/shop/buy_naive.sh', BUY_NAIVE) + "; " + put('/opt/shop/use_coupon.sh', COUPON_NAIVE) + "; " + CLEAN)
# 7번: 중복을 정리하고 UNIQUE 를 건 상태에서 시작
SHOP_UQ = SHOP + "; mariadb shop -e 'DELETE o1 FROM orders o1 JOIN orders o2 ON o1.request_id=o2.request_id AND o1.id>o2.id; ALTER TABLE orders ADD UNIQUE KEY uq_request (request_id)'"
Q = lambda sql: f'mariadb -N shop -e "{sql}"'
STOCK = Q('SELECT stock FROM products WHERE id=1')

b = SetBuilder(637, '동시성 사고 재현 (1): 갱신 손실, 원자적 갱신, 비관적 락과 낙관적 락, 중복 주문',
               '두 요청이 동시에 들어올 때 앱에서 실제로 생기는 사고를 직접 만들고 고칩니다. 재고가 덜 줄어드는 갱신 손실, 한 문장으로 끝내는 원자적 갱신과 품절 처리, 쿠폰이 두 번 쓰이는 문제를 SELECT ... FOR UPDATE(비관적 락)로 막기, version 열로 충돌을 알아채는 낙관적 락, 버튼을 두 번 눌러 생긴 중복 주문을 UNIQUE 와 멱등 처리로 막기까지 다룹니다. 백엔드 개발에서 자주 만나는 주제입니다.',
               'linux-db', '데이터베이스', 20, 570, '🏁',
               [{"title": "SELECT ... FOR UPDATE", "url": "https://mariadb.com/kb/en/for-update/"}, {"title": "INSERT ... ON DUPLICATE KEY UPDATE", "url": "https://mariadb.com/kb/en/insert-on-duplicate-key-update/"}, {"title": "ROW_COUNT", "url": "https://mariadb.com/kb/en/row_count/"}], 2)

# 1
b.nt('재고가 덜 줄었다: 갱신 손실 재현',
     '쇼핑몰 `shop` 의 상품 1번(`pen`) 재고는 10개입니다. `/opt/shop/buy_naive.sh` 는 상품을 하나 파는 앱 코드를 흉내 낸 것입니다. **재고를 읽고 → 앱에서 1을 빼고 → 그 값을 다시 씁니다.** (`cat` 으로 열어 보세요)\n\n두 손님이 **동시에** 산 상황을 만드세요. 이 스크립트 두 개를 백그라운드로 함께 실행하고(`&`), 둘 다 끝나기를 기다린(`wait`) 뒤, 남은 재고를 `/tmp/lost.txt` 에 저장하세요. (값만)\n\n두 개가 팔렸는데(`/opt/shop/sold.log` 두 줄) 재고는 몇 개 줄었나요?\n\n(연습으로 스크립트를 더 돌렸다면 **초기화** 버튼으로 처음 상태로 돌린 뒤 다시 해 주세요.)',
     '`bash /opt/shop/buy_naive.sh & bash /opt/shop/buy_naive.sh & wait` 처럼 한 줄에 이어 쓰면 동시에 시작합니다. 재고는 `mariadb -N shop -e \'SELECT stock FROM products WHERE id=1\'` 로 읽습니다.',
     "cat /opt/shop/buy_naive.sh\nbash /opt/shop/buy_naive.sh & bash /opt/shop/buy_naive.sh & wait\nmariadb -N shop -e 'SELECT stock FROM products WHERE id=1' > /tmp/lost.txt\ncat /tmp/lost.txt /opt/shop/sold.log\n\n# 두 개 팔렸는데 재고는 9. 둘 다 10을 읽고 각자 9를 썼기 때문에 한쪽의 변경이 덮였다(갱신 손실, lost update)",
     SHOP, [chk('두 번 팔렸다', '[ "$(wc -l < /opt/shop/sold.log)" -eq 2 ]'), chk('남은 재고를 저장했다', f'[ "$(cat /tmp/lost.txt)" = "$({STOCK})" ]'), chk('갱신 손실이 재현됐다', f'[ "$({STOCK})" = 9 ]')])
# 2
b.nt('한 문장으로 줄이기: 원자적 갱신',
     '1번의 문제는 "읽기"와 "쓰기" 사이에 다른 요청이 끼어드는 것입니다. 계산을 앱이 아니라 **DB 의 UPDATE 한 문장 안에서** 하면 InnoDB 가 행 락으로 차례를 지켜 줍니다.\n\n상품 1번의 재고를 **1 줄이는** 스크립트 `/tmp/buy.sh` 를 만드세요. 재고를 미리 읽지(SELECT) 말고 UPDATE 한 문장으로 끝냅니다.\n\n채점은 재고를 정해 둔 뒤 `/tmp/buy.sh` 를 여러 개 동시에 실행해, 실행한 수만큼 정확히 줄었는지 봅니다.',
     '앱이 계산한 숫자를 넣지 말고, SET 에서 **지금 값을 기준으로** 계산하게 적습니다. 파일은 `echo "mariadb shop -e \'UPDATE ...\'" > /tmp/buy.sh` 나 편집기로 만듭니다.',
     "echo \"mariadb shop -e 'UPDATE products SET stock = stock - 1 WHERE id = 1'\" > /tmp/buy.sh\nfor i in 1 2 3 4 5; do bash /tmp/buy.sh & done; wait\nmariadb -N shop -e 'SELECT stock FROM products WHERE id=1'\n\n# 10 → 5. UPDATE 는 행에 배타 락을 걸고 '지금 값'을 읽어 계산하므로 동시에 들어와도 차례로 적용된다",
     SHOP, [chk('스크립트가 있다', '[ -s /tmp/buy.sh ]'), chk('재고를 미리 읽지 않는다', '! grep -v "^[[:space:]]*#" /tmp/buy.sh | grep -qi select'),
            chk('한 번 실행하면 정확히 1 줄어든다', Q('UPDATE products SET stock=5 WHERE id=1') + '; bash /tmp/buy.sh >/dev/null 2>&1; [ "$(' + STOCK + ')" = 4 ]'),
            chk('동시에 4번 실행하면 정확히 4 줄어든다', Q('UPDATE products SET stock=7 WHERE id=1') + '; for i in 1 2 3 4; do bash /tmp/buy.sh >/dev/null 2>&1 & done; wait; [ "$(' + STOCK + ')" = 3 ]')])
# 3
b.nt('마지막 한 개: 품절 처리',
     '재고가 **1개** 남았을 때 세 사람이 동시에 사면 어떻게 될까요? 2번 방식 그대로면 재고가 -2 가 됩니다.\n\n`/tmp/buy_one.sh` 를 만드세요. 재고가 남아 있을 때만 1 줄이고, **실제로 줄였으면 `ok`, 못 줄였으면 `soldout`** 을 출력합니다. 이번에도 재고를 미리 읽지 않습니다.\n\n채점은 재고를 1로 두고 세 개를 동시에 실행해, `ok` 한 번·`soldout` 두 번이 나오고 재고가 0 인지 봅니다.',
     '"재고가 남아 있다"는 조건을 따로 확인하지 말고 UPDATE 자체에 넣으세요. 실제로 바뀐 행이 몇 개인지는 같은 접속에서 바로 물어볼 수 있습니다(참고 문서의 함수, 1 이면 줄였다·0 이면 못 줄였다).',
     "cat > /tmp/buy_one.sh <<'EOF'\nR=$(mariadb -N shop -e 'UPDATE products SET stock = stock - 1 WHERE id = 1 AND stock > 0; SELECT ROW_COUNT()')\n[ \"$R\" = 1 ] && echo ok || echo soldout\nEOF\nmariadb shop -e 'UPDATE products SET stock=1 WHERE id=1'\nfor i in 1 2 3; do bash /tmp/buy_one.sh & done; wait\n\n# 조건을 WHERE 에 넣으면 '확인'과 '차감'이 한 문장이라 끼어들 틈이 없다. 바뀐 행 수(ROW_COUNT, 앱에서는 affected rows)로 성공 여부를 판단한다",
     SHOP, [chk('스크립트가 있고 재고를 미리 읽지 않는다', '[ -s /tmp/buy_one.sh ] && ! grep -qi "select stock" /tmp/buy_one.sh'),
            chk('세 명이 동시에 사면 한 명만 ok', Q('UPDATE products SET stock=1 WHERE id=1') + '; : > /tmp/r3.out; for i in 1 2 3; do bash /tmp/buy_one.sh >> /tmp/r3.out 2>/dev/null & done; wait; [ "$(grep -cx ok /tmp/r3.out)" = 1 ] && [ "$(grep -cx soldout /tmp/r3.out)" = 2 ]'),
            chk('재고가 0 이다(음수가 아니다)', f'[ "$({STOCK})" = 0 ]')])
# 4
b.nt('쿠폰이 두 번 쓰였다: 비관적 락(FOR UPDATE)',
     '`/opt/shop/use_coupon.sh` 는 "한 번만 쓸 수 있는 쿠폰" 코드입니다. 트랜잭션 안에서 사용 여부를 읽고, 안 썼으면 사용 기록(`redemptions`)을 남깁니다. 그런데 두 사람이 동시에 쓰면 **기록이 두 개** 생깁니다. (먼저 `bash /opt/shop/use_coupon.sh a & bash /opt/shop/use_coupon.sh b & wait` 로 확인해 보세요)\n\n이 파일을 `/tmp/use_coupon.sh` 로 복사해, 읽을 때 행을 잠그는 `SELECT ... FOR UPDATE` 를 써서, 동시에 실행해도 **한 사람만** 쓰게 고치세요. 처리 시간을 흉내 낸 `SELECT SLEEP(2)` 는 그대로 둡니다.',
     'REPEATABLE READ 의 일반 SELECT 는 스냅샷을 읽어서 둘 다 "안 썼음"을 봅니다(557 의 5번). 읽을 때부터 행을 잠그면 두 번째 요청은 첫 요청이 커밋할 때까지 기다렸다가 최신 값을 읽습니다.',
     "cp /opt/shop/use_coupon.sh /tmp/use_coupon.sh\nsed -i \"/SELECT used/ s/;$/ FOR UPDATE;/\" /tmp/use_coupon.sh\ngrep -n 'FOR UPDATE' /tmp/use_coupon.sh\n\n# SELECT used INTO @u FROM coupons WHERE code='WELCOME' FOR UPDATE;\n# 비관적 락: 충돌이 날 것이라 보고 읽는 순간 잠근다. 두 번째 요청은 기다렸다가 used=1 을 읽어 기록을 남기지 않는다",
     SHOP, [chk('고친 파일에 처리 시간이 그대로 있다', 'grep -q "SLEEP(2)" /tmp/use_coupon.sh'), chk('읽을 때 행을 잠근다', 'grep -qi "for update" /tmp/use_coupon.sh'),
            chk('두 사람이 동시에 써도 기록은 하나', Q('UPDATE coupons SET used=0; DELETE FROM redemptions') + '; bash /tmp/use_coupon.sh a & bash /tmp/use_coupon.sh b & wait; [ "$(' + Q('SELECT COUNT(*) FROM redemptions') + ')" = 1 ]')])
# 5
b.nt('먼저 저장한 사람이 이긴다: 낙관적 락(version)',
     '관리자 두 명이 상품 가격 수정 화면을 동시에 열었습니다. 둘 다 같은 `version` 을 보고 수정했는데, 나중에 저장한 사람이 앞사람의 수정을 모르고 덮어쓰면 안 됩니다. 이번에는 락 대신 **`version` 열**로 충돌을 알아챕니다.\n\n`/tmp/edit_price.sh 새가격 읽은version` 을 만드세요. 상품 1번의 `version` 이 **화면을 열 때 읽은 값과 같을 때만** 가격을 바꾸고 `version` 을 1 올립니다. 바꿨으면 `ok`, 이미 누가 바꿨으면 `conflict` 를 출력합니다.\n\n(지금 상품 1번의 version 은 `SELECT version FROM products WHERE id=1` 로 볼 수 있습니다.)',
     '저장할 때 "version 이 내가 읽은 값과 같다"를 UPDATE 의 조건으로 넣고, 같은 문장에서 version 도 올립니다. 성공 여부는 3번과 같은 방법으로 판단합니다. 인자는 `$1`(가격), `$2`(읽은 version).',
     "cat > /tmp/edit_price.sh <<'EOF'\nR=$(mariadb -N shop -e \"UPDATE products SET price = $1, version = version + 1 WHERE id = 1 AND version = $2; SELECT ROW_COUNT()\")\n[ \"$R\" = 1 ] && echo ok || echo conflict\nEOF\nbash /tmp/edit_price.sh 1200 0   # ok\nbash /tmp/edit_price.sh 1500 0   # conflict (version 이 이미 1)\n\n# 낙관적 락: 충돌이 드물다고 보고 잠그지 않는다. 저장할 때 version 이 바뀌었으면 실패로 알리고 다시 읽게 한다",
     SHOP, [chk('스크립트가 있다', '[ -s /tmp/edit_price.sh ]'),
            chk('같은 version 으로 두 번 저장하면 ok 다음 conflict', Q('UPDATE products SET price=1000, version=3 WHERE id=1') + '; [ "$(bash /tmp/edit_price.sh 1200 3 2>/dev/null)" = ok ] && [ "$(bash /tmp/edit_price.sh 1500 3 2>/dev/null)" = conflict ]'),
            chk('먼저 저장한 가격만 남고 version 이 1 올랐다', Q('UPDATE products SET price=1000, version=3 WHERE id=1') + '; bash /tmp/edit_price.sh 1200 3 >/dev/null 2>&1; bash /tmp/edit_price.sh 1500 3 >/dev/null 2>&1; [ "$(' + Q('SELECT CONCAT(price,\\",\\",version) FROM products WHERE id=1') + ')" = "1200,4" ]')])
# 6
b.nt('두 번 눌린 주문: 중복 정리하고 UNIQUE 걸기',
     '주문 버튼을 두 번 누르면 같은 요청 번호(`request_id`)의 주문이 여러 개 생겼습니다. `orders` 를 보세요.\n\n1. 같은 `request_id` 의 주문은 **id 가 가장 작은 것 하나만** 남기고 지우세요.\n2. 다시는 생기지 않게 `request_id` 에 **`uq_request`** 라는 이름의 UNIQUE 제약을 거세요.\n\n(중복이 남아 있으면 UNIQUE 를 걸 때 1062 오류가 납니다.)',
     '같은 테이블을 두 번 이어 붙이는 DELETE 를 씁니다: `DELETE o1 FROM orders o1 JOIN orders o2 ON o1.request_id = o2.request_id AND o1.id > o2.id`. 먼저 같은 조건의 SELECT 로 지울 행을 확인하세요.',
     "mariadb shop -e 'SELECT request_id, COUNT(*) FROM orders GROUP BY request_id HAVING COUNT(*) > 1'\nmariadb shop -e 'DELETE o1 FROM orders o1 JOIN orders o2 ON o1.request_id = o2.request_id AND o1.id > o2.id'\nmariadb shop -e 'ALTER TABLE orders ADD UNIQUE KEY uq_request (request_id)'\n\n# 앱에서 '이미 있나 SELECT 로 확인 후 INSERT' 는 1번과 같은 이유로 동시 요청을 못 막는다. 중복 방지는 DB 제약이 마지막 방어선이다",
     SHOP, [chk('요청마다 가장 먼저 들어온 주문만 남았다', '[ "$(' + Q('SELECT GROUP_CONCAT(id ORDER BY id) FROM orders') + ')" = "1,3,4" ]'),
            chk('request_id 하나에 uq_request UNIQUE 가 있다', '[ "$(' + Q("SELECT CONCAT(COUNT(*),',',MIN(column_name),',',MAX(non_unique)) FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders' AND index_name='uq_request'") + ')" = "1,request_id,0" ]')])
# 7
b.nt('다시 보내도 괜찮게: 멱등 주문',
     '이제 `orders.request_id` 에 UNIQUE 가 있습니다. 그런데 네트워크가 끊겨 앱이 **같은 요청을 다시 보내면** INSERT 가 `ERROR 1062 Duplicate entry` 로 실패해 사용자에게 오류가 보입니다.\n\n`/tmp/order.sh 요청번호 상품` 을 만드세요. 같은 요청번호로 여러 번 불러도 **오류 없이(종료 코드 0) 끝나고 주문은 하나**, 내용은 **처음 요청 그대로** 남아야 합니다.',
     '중복 키를 만났을 때 오류 대신 다른 동작을 하게 하는 INSERT 문법이 있습니다(참고 문서). 중복이면 **아무 열도 바꾸지 않게** 적으세요. `INSERT IGNORE` 도 되지만 중복 말고 다른 오류까지 경고로 바꿔 숨기므로 조심해서 씁니다.',
     "cat > /tmp/order.sh <<'EOF'\nmariadb shop -e \"INSERT INTO orders (request_id, item) VALUES ('$1', '$2') ON DUPLICATE KEY UPDATE id = id\"\nEOF\nbash /tmp/order.sh req-9 pen; bash /tmp/order.sh req-9 pen; echo $?\nmariadb shop -e \"SELECT * FROM orders WHERE request_id='req-9'\"\n\n# 멱등(idempotent): 같은 요청을 몇 번 보내도 결과가 한 번 보낸 것과 같다. 결제·주문 API 는 요청 번호(멱등 키)와 UNIQUE 로 이것을 보장한다",
     SHOP_UQ, [chk('스크립트가 있다', '[ -s /tmp/order.sh ]'),
               chk('같은 요청을 세 번 보내도 모두 성공한다', 'bash /tmp/order.sh req-71 cup && bash /tmp/order.sh req-71 cup && bash /tmp/order.sh req-71 book'),
               chk('주문은 하나이고 처음 내용 그대로다', '[ "$(' + Q("SELECT CONCAT(COUNT(*),',',MIN(item)) FROM orders WHERE request_id='req-71'") + ')" = "1,cup" ]'),
               chk('다른 요청은 새 주문이 된다', 'bash /tmp/order.sh req-72 ink && [ "$(' + Q("SELECT COUNT(*) FROM orders WHERE request_id='req-72'") + ')" = 1 ]')])
# 8
b.choice('REPEATABLE READ 인데 왜 갱신 손실이 났나', '1번 실습은 기본 격리 수준(REPEATABLE READ)에서 했는데도 재고가 덜 줄었습니다. "격리 수준을 올리면 해결되나요?"라는 질문에 답하려면 원인부터 알아야 합니다. 원인으로 가장 알맞은 것은?', '두 요청이 UPDATE 에 넣은 값이 어디서 계산됐는지 보세요.',
         ["앱이 미리 읽은 옛 값으로 계산해 덮어썼다. 격리 수준은 무엇이 보이는지를 정할 뿐 이런 덮어쓰기는 막지 못하므로 원자적 갱신이나 락으로 막는다", "REPEATABLE READ 는 쓰기를 막지 않으므로 SERIALIZABLE 로 올리면 앱 코드를 그대로 두어도 항상 해결된다", "autocommit 이 켜져 있어서다. 꺼 두기만 하면 두 요청의 UPDATE 가 한 트랜잭션처럼 차례로 처리되어 옛 값으로 덮어쓰는 일이 사라진다", "products 에 인덱스가 없어 행 락이 걸리지 않았기 때문이다. 인덱스를 추가하면 두 UPDATE 가 서로 기다리게 되어 해결된다"], 0,
         '두 요청은 각자 10을 읽고 앱에서 9를 계산해 `SET stock=9` 로 썼습니다. DB 는 두 UPDATE 를 차례로 정확히 실행했을 뿐이고, 틀린 값은 앱이 계산했습니다. 해결은 계산을 DB 안으로 옮기거나(`stock = stock - 1`), 읽을 때 잠그거나(`FOR UPDATE`), version 으로 충돌을 알아채는 것입니다. SERIALIZABLE 은 읽기와 쓰기를 **한 트랜잭션으로 묶었을 때만** 데드락으로 한쪽을 실패시키는 식으로 막고(그래도 앱이 재시도를 처리해야 하고 동시성이 크게 떨어집니다), 1번처럼 문장마다 자동 커밋되는 코드에서는 막지 못합니다. id 는 PRIMARY KEY 라 행 락은 정상으로 걸렸습니다.')
# 9
b.choice('비관적 락과 낙관적 락 고르기', '관리자 몇 명이 상품 설명을 고치는 화면입니다. 화면을 열어 둔 채 몇 분씩 편집하기도 하고, 두 사람이 같은 상품을 동시에 고치는 일은 드뭅니다. 어떤 방식이 알맞을까요?', '화면을 열어 두는 몇 분 동안 DB 락을 잡고 있으면 어떻게 될지 생각해 보세요.',
         ['낙관적 락: version 을 함께 읽어 두고 저장할 때 바뀌었으면 알려 준다',
          '비관적 락: 화면을 열 때 SELECT ... FOR UPDATE 로 잠그고 저장할 때 커밋한다',
          '락 없이 마지막에 저장한 사람의 내용으로 덮어쓴다',
          'SERIALIZABLE 로 바꿔 모든 읽기를 잠근다'], 0,
         '충돌이 드물고 "생각하는 시간"이 긴 작업은 낙관적 락이 맞습니다. 사용자가 화면을 보는 동안 트랜잭션과 락을 잡고 있으면 다른 요청이 줄줄이 기다리고 커넥션도 묶입니다(558 의 메타데이터 락 사고와 같은 모양). 반대로 재고 차감·쿠폰처럼 **짧고 충돌이 잦은** 작업은 원자적 갱신이나 비관적 락이 맞습니다. 낙관적 락은 실패했을 때 다시 읽고 재시도하거나 사용자에게 알리는 처리가 꼭 필요합니다.')
# 10
b.fill('재고 차감을 한 문장으로', '동시에 여러 요청이 와도 재고가 음수가 되지 않게 1 줄이는 문장을 완성하세요.', '계산은 현재 값을 기준으로, 조건은 WHERE 에.',
       'UPDATE products SET stock = {0} WHERE id = 1 AND {1};', ['stock - 1', 'stock > 0', '9', 'stock >= 0', 'stock = stock'], [0, 1],
       '`stock - 1` 은 UPDATE 가 행을 잠근 뒤의 **현재 값**으로 계산되고, `stock > 0` 은 남아 있을 때만 줄이게 합니다. 바뀐 행 수가 0 이면 품절입니다. `stock >= 0` 이면 0 에서 한 번 더 줄어 -1 이 됩니다. `9` 처럼 앱이 계산한 값을 넣으면 갱신 손실이 다시 생깁니다.')
# 11
b.order('낙관적 락 저장 흐름', 'version 열을 쓰는 낙관적 락으로 수정 화면을 만들 때의 흐름입니다. 올바른 순서로 놓으세요.', '충돌 여부는 UPDATE 가 끝난 뒤에야 알 수 있습니다.',
        ['바뀐 행 수가 0 이면 "다른 사람이 먼저 고쳤습니다"를 알리고 다시 읽게 한다', '화면을 열 때 내용과 version 을 함께 읽는다',
         'UPDATE ... SET 내용, version = version + 1 WHERE id = ? AND version = 읽은값', '사용자가 화면에서 내용을 고친다', '바뀐 행 수(affected rows)를 확인한다'], [1, 3, 2, 4, 0],
        '읽기 → 편집 → version 을 조건으로 저장 → 바뀐 행 수 확인 → 0 이면 충돌 처리 순서입니다. 편집하는 동안 락을 잡지 않는 것이 핵심이고, 대신 저장 때 version 이 다르면 실패를 앱이 처리해야 합니다. JPA 의 @Version 같은 기능이 이 흐름을 대신 해 줍니다.')

if __name__ == '__main__':
    preview(b)
