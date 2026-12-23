import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1059: 시스템 설계 단원 86(중복 처리 막기) 실습 2 — 진짜 MariaDB 로 DB 쪽 중복 막기. 862 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 86 은 14%(퀴즈 860·861, 실습 862).
# 비교한 세트: 860(같은 이메일 계정 둘·금액 다른 같은 키·처리 중인 첫 요청·알림 세 번 퀴즈, 유일 인덱스 빈칸), 861(잠금·펜싱 퀴즈),
#   862(Redis SET NX 로 같은 요청 한 번·SADD 쿠폰·실패한 요청의 키), 1051(Redis 락·펜싱), DB 분야 687·717(업서트 문법), 1001(안전하게 바꾸기), 637(DB: 주문 request_id 중복 지우고 유일 키, 1062).
#   1번은 637 과 같은 '정리 후 유일 인덱스' 흐름이지만 가입 이메일·가장 먼저 만든 계정 남기기로 단원 86 의 맥락(가입 버튼 두 번)에서 다시 한다.
#   겹치지 않게: 이미 생긴 중복을 정리하고 유일 인덱스 걸기, 같은 결제 완료 알림을 INSERT IGNORE + ROW_COUNT 로 한 번만 반영,
#   같은 요청 키에 내용이 다른 요청 거절과 처리 중 요청 구분(DB 의 요청 키 표)을 다룬다.
# 샌드박스 linux-db(MariaDB 10.6). 학습자는 root. 채점은 학습자가 고친 스크립트를 동시에 여러 번 돌려 결과 행으로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(sql, files=()):
    s = DBUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; " + put('/srv/.lab.sql', sql) + "; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s

def q(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

b = SetBuilder(1059, '중복 처리 실습 2: 이미 생긴 중복 정리하고 유일 인덱스, 세 번 온 결제 알림, 같은 키에 다른 내용',
               '진짜 MariaDB 로 DB 쪽에서 중복을 막습니다. 이미 생긴 같은 이메일 계정을 정리한 뒤 유일 인덱스를 걸고, 결제사가 같은 알림을 여러 번 보내도 포인트가 한 번만 쌓이게 처리 기록 표를 쓰고, '
               '같은 요청 키로 내용이 다른 요청이 오거나 첫 요청이 아직 처리 중일 때를 구분해 답합니다.',
               'linux-db', '시스템 설계', 86, 0, '🔁',
               [{"title": "MariaDB: CREATE INDEX (UNIQUE)", "url": "https://mariadb.com/kb/en/create-index/"},
                {"title": "MariaDB: INSERT IGNORE", "url": "https://mariadb.com/kb/en/insert-ignore/"},
                {"title": "MariaDB: ROW_COUNT()", "url": "https://mariadb.com/kb/en/row_count/"},
                {"title": "Stripe: Idempotent requests", "url": "https://docs.stripe.com/api/idempotent_requests"}], 1059)
b.use_case = '가입·결제 알림·주문 재시도에서 같은 일이 두 번 반영될 때, DB 의 유일 제약과 처리 기록으로 한 번만 되게 고칠 수 있어요.'

# 1 이미 생긴 중복 정리하고 유일 인덱스
SQL1 = """DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(100) NOT NULL, name VARCHAR(30) NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB;
INSERT INTO users (email, name, created_at) SELECT CONCAT('u', seq, '@mail.test'), CONCAT('user', seq), NOW() - INTERVAL (500 - seq) HOUR FROM seq_1_to_@N@;
INSERT INTO users (email, name, created_at) SELECT CONCAT('u', seq * 7 % @N@ + 1, '@mail.test'), CONCAT('dup', seq), NOW() - INTERVAL seq MINUTE FROM seq_1_to_@D@;
CREATE TABLE expected AS SELECT MIN(id) id FROM users GROUP BY email;
"""
S1 = (DBUP + "; rm -rf /srv/lab /tmp/*.txt; n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 100 + 200 )); d=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 10 + 8 )); "
      + put('/srv/.lab.sql', SQL1) + "; sed -i \"s/@N@/$n/g; s/@D@/$d/\" /srv/.lab.sql; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql; "
      "mariadb shop -e 'DROP DATABASE IF EXISTS lab_answer; CREATE DATABASE lab_answer; CREATE TABLE lab_answer.keep AS SELECT id FROM shop.expected; DROP TABLE shop.expected'")
b.nt('이미 생긴 중복 계정을 정리하고 유일 인덱스 걸기',
     '`shop.users` 에 같은 이메일로 계정이 둘 생긴 경우가 있습니다(가입 버튼을 두 번 누름). 다시 생기지 않게 `email` 에 유일 인덱스를 걸려는데, 지금 걸면 중복 때문에 거절됩니다.\n\n'
     '1. 같은 이메일이 여러 개면 **가장 먼저 만들어진(가장 작은 `id`) 계정만 남기고** 나머지를 지우세요.\n'
     '2. `email` 에 이름이 `uq_users_email` 인 **유일 인덱스**를 거세요.',
     '먼저 `ALTER TABLE users ADD UNIQUE INDEX uq_users_email (email)` 을 해 보면 `Duplicate entry` 오류가 납니다. 중복은 `GROUP BY email HAVING COUNT(*) > 1` 로 봅니다. '
     '지울 행은 "같은 이메일인데 나보다 id 가 작은 행이 있는 행" 입니다(자기 조인 DELETE: `DELETE u FROM users u JOIN users v ON ...`).',
     "mariadb shop -e \"ALTER TABLE users ADD UNIQUE INDEX uq_users_email (email)\"     # Duplicate entry 오류\n"
     "mariadb shop -e \"SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1\"\n"
     "mariadb shop -e \"DELETE u FROM users u JOIN users v ON u.email = v.email AND u.id > v.id\"\n"
     "mariadb shop -e \"ALTER TABLE users ADD UNIQUE INDEX uq_users_email (email)\"\n"
     "mariadb shop -e \"INSERT INTO users (email, name, created_at) VALUES ('u1@mail.test', 'again', NOW())\"   # 이제 거절된다\n\n"
     "# 앱에서 '있는지 보고 넣기' 로는 동시에 누른 두 요청을 못 막는다. 마지막 방어선은 DB 의 유일 제약이고, 앱은 그 오류(1062)를 '이미 가입됨' 으로 바꿔 답한다.\n"
     "# 실제로는 지우기 전에 중복 계정에 딸린 주문 등을 남길 계정으로 옮기는 작업이 먼저다",
     S1,
     [chk('email 에 uq_users_email 유일 인덱스가 있다',
          '[ ' + q("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='users' AND INDEX_NAME='uq_users_email' AND COLUMN_NAME='email' AND NON_UNIQUE=0") + ' = 1 ] && [ ' + q("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='users' AND INDEX_NAME='uq_users_email'") + ' = 1 ]'),
      chk('이메일마다 가장 먼저 만든 계정만 남았다',
          '[ ' + q("SELECT COUNT(*) FROM users") + ' = ' + q("SELECT COUNT(*) FROM lab_answer.keep") + ' ] && [ ' + q("SELECT COUNT(*) FROM users u JOIN lab_answer.keep k ON k.id = u.id") + ' = ' + q("SELECT COUNT(*) FROM lab_answer.keep") + ' ]')])

# 2 세 번 온 결제 알림
SQL2 = """DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT PRIMARY KEY, user_id INT NOT NULL, amount INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;
CREATE TABLE points (user_id INT PRIMARY KEY, balance INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE processed_events (event_id VARCHAR(40) PRIMARY KEY, processed_at DATETIME NOT NULL) ENGINE=InnoDB;
INSERT INTO orders SELECT seq, seq % 5 + 1, seq * 1000, 'pending' FROM seq_1_to_50;
INSERT INTO points SELECT seq, 0 FROM seq_1_to_5;
"""
HOOK2 = ("#!/bin/sh\n# 결제 완료 알림 처리. 결제사가 같은 알림(event_id 같음)을 여러 번, 동시에도 보낼 수 있다. 사용: webhook.sh event_id 주문번호\n"
         "ev=\"$1\"; oid=\"$2\"\n"
         "mariadb shop -e \"\n"
         "START TRANSACTION;\n"
         "UPDATE orders SET status = 'paid' WHERE id = $oid;\n"
         "UPDATE points p JOIN orders o ON o.user_id = p.user_id SET p.balance = p.balance + o.amount DIV 100 WHERE o.id = $oid;\n"
         "COMMIT;\"\n"
         "echo ok\n")
S2 = setup(SQL2, [('webhook.sh', HOOK2)])
CHK2 = ("o=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 50 + 1 )); u=$(( o % 5 + 1 )); ev=evt_$(date +%N)_$o; "
        "before=$(mariadb -N shop -e \"SELECT balance FROM points WHERE user_id=$u\"); "
        "for i in 1 2 3; do /srv/lab/webhook.sh $ev $o >/dev/null 2>&1 & done; wait; /srv/lab/webhook.sh $ev $o >/dev/null 2>&1; "
        "after=$(mariadb -N shop -e \"SELECT balance FROM points WHERE user_id=$u\"); ")
b.nt('같은 결제 완료 알림이 세 번 와도 포인트는 한 번만',
     '결제사는 결제가 끝나면 `/srv/lab/webhook.sh event_id 주문번호` 를 부르는데, 응답을 못 받았다고 생각하면 **같은 `event_id` 로 다시, 때로는 동시에** 보냅니다. 지금은 올 때마다 포인트(금액의 1%)가 또 쌓입니다.\n\n'
     '`webhook.sh` 를 고쳐서 같은 `event_id` 는 몇 번이 와도 **한 번만** 반영되게 하세요. 처리한 알림은 이미 있는 `processed_events` 표(`event_id` 가 기본 키)에 남깁니다. `event_id` 가 다르면 각각 반영합니다.',
     '트랜잭션 첫 줄에서 `INSERT IGNORE INTO processed_events VALUES (\'$ev\', NOW())` 를 하면, 이미 있는 키는 조용히 건너뛰고 `ROW_COUNT()` 가 0 이 됩니다. '
     '그 뒤 UPDATE 들의 `WHERE` 에 `AND ROW_COUNT()...` 를 쓰기는 어려우니, 값을 변수에 담으세요: `SET @new = ROW_COUNT();` 그리고 UPDATE 마다 `AND @new = 1`.',
     "cat > /srv/lab/webhook.sh <<'EOF'\n#!/bin/sh\nev=\"$1\"; oid=\"$2\"\nmariadb shop -e \"\nSTART TRANSACTION;\nINSERT IGNORE INTO processed_events VALUES ('$ev', NOW());\nSET @new = ROW_COUNT();\n"
     "UPDATE orders SET status = 'paid' WHERE id = $oid AND @new = 1;\nUPDATE points p JOIN orders o ON o.user_id = p.user_id SET p.balance = p.balance + o.amount DIV 100 WHERE o.id = $oid AND @new = 1;\nCOMMIT;\"\necho ok\nEOF\n"
     "for i in 1 2 3; do /srv/lab/webhook.sh evt_1 7 & done; wait\nmariadb shop -e \"SELECT * FROM points; SELECT * FROM processed_events\"\n\n"
     "# 같은 키가 동시에 들어오면 두 번째 INSERT 는 첫 트랜잭션이 끝날 때까지 기다렸다가 건너뛴다(기본 키 잠금). 처리 기록과 반영이 한 트랜잭션이라 반쯤만 남지 않는다",
     S2,
     [chk('같은 알림을 동시에·다시 보내도 포인트는 한 번만 쌓인다', CHK2 + '[ "$after" = "$(( before + o * 1000 / 100 ))" ]'),
      chk('처리한 알림이 processed_events 에 남고 주문은 paid 다', CHK2 + '[ ' + q("SELECT COUNT(*) FROM processed_events WHERE event_id='$ev'") + ' = 1 ] && [ ' + q("SELECT status FROM orders WHERE id=$o") + ' = paid ]'),
      chk('event_id 가 다르면 따로 반영된다',
          'o=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 50 + 1 )); u=$(( o % 5 + 1 )); b0=$(mariadb -N shop -e "SELECT balance FROM points WHERE user_id=$u"); '
          '/srv/lab/webhook.sh evA_$(date +%N) $o >/dev/null 2>&1; /srv/lab/webhook.sh evB_$(date +%N) $o >/dev/null 2>&1; '
          '[ "$(mariadb -N shop -e "SELECT balance FROM points WHERE user_id=$u")" = "$(( b0 + 2 * (o * 1000 / 100) ))" ]')])

# 3 같은 키에 다른 내용, 처리 중인 첫 요청
SQL3 = """DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, item VARCHAR(30) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE idem (k VARCHAR(60) PRIMARY KEY, body_hash CHAR(32) NOT NULL, status VARCHAR(10) NOT NULL, order_id INT NULL) ENGINE=InnoDB;
"""
ORD3 = ("#!/bin/sh\n# 주문 접수. 사용: order.sh 요청키 상품 수량\n"
        "# 답: 'created 주문번호'(새로 만듦), 'replay 주문번호'(같은 요청을 다시 받음),\n"
        "#     'conflict'(같은 키인데 상품·수량이 다름), 'in_progress'(같은 키의 첫 요청이 아직 처리 중)\n"
        "k=\"$1\"; item=\"$2\"; qty=\"$3\"\n"
        "h=$(printf '%s|%s' \"$item\" \"$qty\" | md5sum | cut -c1-32)\n"
        "# 1) 키를 처리 중으로 잡는다. 이미 있으면 건너뛴다\n"
        "got=$(mariadb -N shop -e \"INSERT IGNORE INTO idem VALUES ('$k', '$h', 'processing', NULL); SELECT ROW_COUNT();\")\n"
        "if [ \"$got\" = 0 ]; then\n"
        "  # TODO: 이미 있는 키. 지금은 무조건 기존 주문 번호를 돌려준다\n"
        "  echo \"replay $(mariadb -N shop -e \"SELECT order_id FROM idem WHERE k='$k'\")\"\n"
        "  exit 0\n"
        "fi\n"
        "sleep 1.5                                 # 결제 등 오래 걸리는 일\n"
        "oid=$(mariadb -N shop -e \"INSERT INTO orders (item, qty) VALUES ('$item', $qty); SELECT LAST_INSERT_ID();\")\n"
        "mariadb shop -e \"UPDATE idem SET status = 'done', order_id = $oid WHERE k = '$k'\"\n"
        "echo \"created $oid\"\n")
S3 = setup(SQL3, [('order.sh', ORD3)])
K3 = 'k=key_$(date +%N)'
b.nt('같은 요청 키에 다른 내용, 아직 처리 중인 첫 요청 구분하기',
     '`/srv/lab/order.sh 요청키 상품 수량` 은 요청 키 표 `idem` 으로 같은 주문이 두 번 생기지 않게 합니다. 그런데 이미 있는 키면 **무조건** 기존 주문 번호를 돌려줘서 두 가지가 틀립니다.\n\n'
     '- 같은 키인데 **상품이나 수량이 다른** 요청(앱 버그)에도 엉뚱한 주문 번호를 돌려줍니다 → `conflict` 라고 답해야 합니다.\n'
     '- 첫 요청이 아직 **처리 중**(1.5초 걸림)일 때 온 두 번째 요청에 빈 주문 번호(`replay NULL`)를 돌려줍니다 → `in_progress` 라고 답해야 합니다.\n\n'
     '`order.sh` 의 "이미 있는 키" 부분(`TODO`)을 고쳐 네 가지 답(`created`, `replay 번호`, `conflict`, `in_progress`)이 맞게 나오게 하세요. 새 주문을 만드는 부분은 그대로 둡니다.',
     '이미 있는 키의 `body_hash`, `status`, `order_id` 를 한 번에 읽어 셋으로 나누세요: `read bh st oid <<EOF ... EOF` 또는 `set -- $(mariadb -N shop -e "SELECT body_hash, status, IFNULL(order_id, 0) FROM idem WHERE k=\'$k\'")`. '
     '해시가 다르면 conflict, 상태가 processing 이면 in_progress, 아니면 replay 순서로 확인합니다.',

     "cat > /tmp/fix.txt <<'EOF'\nif [ \"$got\" = 0 ]; then\n  set -- $(mariadb -N shop -e \"SELECT body_hash, status, IFNULL(order_id, 0) FROM idem WHERE k='$k'\")\n"
     "  if [ \"$1\" != \"$h\" ]; then echo conflict\n  elif [ \"$2\" = processing ]; then echo in_progress\n  else echo \"replay $3\"; fi\n  exit 0\nfi\nEOF\n"
     "awk 'FNR==NR{fix=fix $0 \"\\n\"; next} /^if \\[ \"\\$got\" = 0 \\]; then$/{printf \"%s\", fix; skip=1; next} skip && /^fi$/{skip=0; next} !skip' /tmp/fix.txt /srv/lab/order.sh > /tmp/o.sh && cat /tmp/o.sh > /srv/lab/order.sh\n"
     "/srv/lab/order.sh k1 펜 2 & sleep 0.3; /srv/lab/order.sh k1 펜 2; wait; /srv/lab/order.sh k1 펜 2; /srv/lab/order.sh k1 펜 3\n\n"
     "# 같은 키에 내용이 다르면 클라이언트 버그이므로 4xx 로 거절하고, 처리 중이면 잠시 뒤 다시 하라고(409) 답한다. Stripe 도 같은 구분을 한다(내용이 다르면 idempotency_error, 처리 중이면 409)",
     S3,
     [chk('처음 요청은 created, 끝난 뒤 같은 요청은 같은 번호로 replay', K3 + '; a=$(/srv/lab/order.sh $k 펜 2); c=$(/srv/lab/order.sh $k 펜 2); n=${a#created }; [ "$a" = "created $n" ] && [ -n "$n" ] && [ "$c" = "replay $n" ]'),
      chk('같은 키에 수량이 다르면 conflict 이고 주문이 생기지 않는다', K3 + '; /srv/lab/order.sh $k 펜 2 >/dev/null; c0=' + q("SELECT COUNT(*) FROM orders") + '; r=$(/srv/lab/order.sh $k 펜 3); [ "$r" = conflict ] && [ ' + q("SELECT COUNT(*) FROM orders") + ' = "$c0" ]'),
      chk('첫 요청이 처리 중이면 in_progress', K3 + '; /srv/lab/order.sh $k 공책 1 >/tmp/.first3 & sleep 0.5; r=$(/srv/lab/order.sh $k 공책 1); wait; f=$(cat /tmp/.first3); rm -f /tmp/.first3; [ "$r" = in_progress ] && [ "${f%% *}" = created ]')])

b.choice('결제 알림 처리 기록을 반영 뒤 따로 남기면',
         '결제 알림 처리에서 포인트를 더하는 트랜잭션을 먼저 COMMIT 하고, 그다음 별도 문장으로 `processed_events` 에 event_id 를 넣도록 짰습니다. 무엇이 문제인가요?',
         '두 문장 사이에 서버가 죽거나, 같은 알림이 동시에 두 번 들어오는 경우를 떠올려 보세요.',
         ['두 단계 사이에 죽거나 동시에 오면 기록이 없어 같은 알림을 또 반영한다', '아무 문제 없다. 순서만 다를 뿐 결과는 같다', '기록 표에 기본 키가 있어 두 번째 INSERT 가 실패하므로 안전하다', 'COMMIT 을 두 번 하면 MariaDB 가 오류를 낸다'], 0,
         '처리 기록 넣기와 반영은 한 트랜잭션이어야 하고, 기록을 먼저 넣어 이미 있으면 건너뛰어야 합니다. 반영을 먼저 커밋하면 기록을 남기기 전 재시도나 동시 요청이 "처음 보는 알림" 으로 보고 다시 더합니다. 기본 키 실패는 이미 포인트를 더한 뒤라 늦습니다.')

b.fill('이미 있으면 조용히 건너뛰는 INSERT',
       '처리한 알림을 기록할 때 같은 `event_id` 가 이미 있으면 오류 없이 건너뛰고, `ROW_COUNT()` 로 새로 넣었는지 알고 싶습니다. 빈칸을 고르세요.',
       '중복 키 오류를 무시하라는 뜻의 낱말이 INSERT 바로 뒤에 붙습니다.',
       "INSERT {0} INTO processed_events VALUES ('evt_1', NOW()); SELECT ROW_COUNT();",
       ['IGNORE', 'DELAYED', 'REPLACE', 'OR UPDATE'], [0],
       '`INSERT IGNORE` 는 기본 키·유일 키가 겹치는 행을 경고만 남기고 건너뛰며, 이때 `ROW_COUNT()` 는 0 입니다. 처음 넣으면 1 이라 "처음 처리하는 알림인지" 를 알 수 있습니다. `REPLACE` 는 지우고 다시 넣어 항상 반영되고, `DELAYED` 는 오래된 비동기 삽입, `OR UPDATE` 는 MariaDB 문법이 아닙니다(`ON DUPLICATE KEY UPDATE` 가 있습니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 알림 번호를 유일한 표(processed_events)에 넣어 본다. 새로 들어갔을 때만 @new 가 1 이고, 뒤의 두 UPDATE 는 @new 가 1 일 때만 바꾼다
```edit /srv/lab/webhook.sh
 START TRANSACTION;
-UPDATE orders SET status = 'paid' WHERE id = $oid;
-UPDATE points p JOIN orders o ON o.user_id = p.user_id SET p.balance = p.balance + o.amount DIV 100 WHERE o.id = $oid;
+INSERT IGNORE INTO processed_events VALUES ('$ev', NOW());
+SET @new = ROW_COUNT();
+UPDATE orders SET status = 'paid' WHERE id = $oid AND @new = 1;
+UPDATE points p JOIN orders o ON o.user_id = p.user_id SET p.balance = p.balance + o.amount DIV 100 WHERE o.id = $oid AND @new = 1;
 COMMIT;"
```

for i in 1 2 3; do /srv/lab/webhook.sh evt_1 7 & done; wait
mariadb shop -e "SELECT * FROM points; SELECT * FROM processed_events"

# 같은 키가 동시에 들어오면 두 번째 INSERT 는 첫 트랜잭션이 끝날 때까지 기다렸다가 건너뛴다(기본 키 잠금). 처리 기록과 반영이 한 트랜잭션이라 반쯤만 남지 않는다''',
    3: '''# "이미 있는 키" 를 다루는 두 줄을 바꾼다. 기록된 해시, 상태, 주문 번호를 함께 읽어 set -- 으로 $1 $2 $3 에 담고,
# 해시가 다르면 conflict, 아직 처리 중이면 in_progress, 끝났으면 replay 를 답한다
```edit /srv/lab/order.sh
 if [ "$got" = 0 ]; then
-  # TODO: 이미 있는 키. 지금은 무조건 기존 주문 번호를 돌려준다
-  echo "replay $(mariadb -N shop -e "SELECT order_id FROM idem WHERE k='$k'")"
+  set -- $(mariadb -N shop -e "SELECT body_hash, status, IFNULL(order_id, 0) FROM idem WHERE k='$k'")
+  if [ "$1" != "$h" ]; then echo conflict
+  elif [ "$2" = processing ]; then echo in_progress
+  else echo "replay $3"; fi
   exit 0
```

/srv/lab/order.sh k1 펜 2 & sleep 0.3; /srv/lab/order.sh k1 펜 2; wait; /srv/lab/order.sh k1 펜 2; /srv/lab/order.sh k1 펜 3

# 같은 키에 내용이 다르면 클라이언트 버그이므로 4xx 로 거절하고, 처리 중이면 잠시 뒤 다시 하라고(409) 답한다. Stripe 도 같은 구분을 한다(내용이 다르면 idempotency_error, 처리 중이면 409)''',
})

if __name__ == '__main__':
    preview(b)
