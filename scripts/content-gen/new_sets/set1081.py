import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1081: 시스템 설계 단원 95(파생 데이터 맞추기) 실습 3 — 진짜 MariaDB 로 파생 데이터를 원본과 맞게 유지한다. 915 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 95 는 23%(퀴즈 912·913, 실습 914·915).
# 비교한 세트: 912(엇갈린 두 쓰기·순서 뒤바뀐 변경·보관 지난 변경 기록·처음 채우기 퀴즈), 913(지운 회원이 남은 검색·두 번 더한 좋아요·느린 소비자·고친 계산 확인 퀴즈),
#   914(셸 앱: 지운 상품이 남는 캐시·다시 반영하면 커지는 좋아요·다시 만들어도 남는 옛 상품), 915(셸 앱: 지워진 변경 기록·두 번 오는 좋아요·어긋난 상품만 고치기),
#   DB 분야의 트리거·생성 열 실습(트리거 단원은 감사 기록 위주). 1079(배치: 파일을 임시 파일+mv 로 바꾸기).
#   겹치지 않게: DB 안에서 파생 값을 맞게 유지하는 방법(트리거로 세는 열, 생성 열), 다시 만든 요약 표를 RENAME TABLE 로 한순간에 바꾸기,
#   updated_at 기준 증분 동기화가 같은 초의 늦은 행을 놓치는 문제, 지운 행이 파생 쪽에 남는 문제(소프트 삭제로 전파)를 다룬다.
# 샌드박스 linux-db(MariaDB 10.6). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body, files=()):
    s = DBUP + "; rm -rf /srv/lab /srv/.lab* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s + '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"

M = 'mariadb -N shop -e'
N = "n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 200 + 300 ))\n"

b = SetBuilder(1081, 'DB 안의 파생 데이터 실습: 트리거로 세는 좋아요 수, 한순간에 바꾸는 요약 표, 원본에서 계산되는 열, 같은 초에 늦게 온 행, 지운 행 전파',
               '진짜 MariaDB 로 파생 데이터를 원본과 맞게 유지합니다. 좋아요 수를 트리거로 늘 맞게 세고, 다시 만든 요약 표를 `RENAME TABLE` 로 한순간에 바꾸고, 앱이 따로 채우던 열을 원본에서 계산되는 생성 열로 바꾸고, '
               '`updated_at` 증분 동기화가 같은 초에 늦게 커밋된 행을 놓치지 않게 하고, 원본에서 지운 행이 검색용 표에 남지 않게 합니다.',
               'linux-db', '시스템 설계', 95, 0, '🔁',
               [{"title": "MariaDB: CREATE TRIGGER", "url": "https://mariadb.com/kb/en/create-trigger/"},
                {"title": "MariaDB: RENAME TABLE", "url": "https://mariadb.com/kb/en/rename-table/"},
                {"title": "MariaDB: Generated Columns", "url": "https://mariadb.com/kb/en/generated-columns/"}], 1081)
b.use_case = '좋아요 수·요약 표·검색용 표처럼 원본에서 만든 데이터가 어긋나거나, 다시 만드는 동안 비거나, 지운 것이 남을 때 DB 에서 직접 고칠 수 있어요.'

# 1 트리거
S1 = setup(N + r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE posts (id INT PRIMARY KEY, title VARCHAR(40) NOT NULL, like_count INT NOT NULL DEFAULT 0) ENGINE=InnoDB;
CREATE TABLE likes (post_id INT NOT NULL, user_id INT NOT NULL, PRIMARY KEY (post_id, user_id)) ENGINE=InnoDB;
INSERT INTO posts SELECT seq, CONCAT('post ', seq), 0 FROM seq_1_to_40;
INSERT INTO likes SELECT seq % 40 + 1, seq FROM seq_1_to_$n WHERE seq % 7 <> 0;
UPDATE posts SET like_count = id % 5;"
''')
TRUE1 = f'"$({M} "SELECT COUNT(*) FROM posts p WHERE like_count <> (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id)")" = 0'
b.nt('좋아요 수를 트리거로 늘 맞게 세기',
     '`shop.posts.like_count` 는 글마다 좋아요 수를 미리 세어 둔 열이고, 실제 좋아요는 `shop.likes`(글 번호, 사용자 번호)에 한 줄씩 있습니다. 앱 여러 곳에서 좋아요를 넣고 지우는데 `like_count` 를 고치는 곳과 안 고치는 곳이 섞여 숫자가 다 틀어졌습니다.\n\n'
     '1. 지금 `like_count` 를 실제 좋아요 수로 바로잡으세요.\n'
     '2. 앞으로는 어느 앱이 `likes` 에 넣거나 지워도 `like_count` 가 저절로 맞게 **트리거**를 거세요.',
     '`UPDATE posts p SET like_count = (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id)` 로 바로잡고, `CREATE TRIGGER 이름 AFTER INSERT ON likes FOR EACH ROW UPDATE posts SET like_count = like_count + 1 WHERE id = NEW.post_id` 와 `AFTER DELETE`(−1, `OLD.post_id`)를 만듭니다.',
     "mariadb shop <<'EOF'\nUPDATE posts p SET like_count = (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id);\n"
     "CREATE TRIGGER likes_ai AFTER INSERT ON likes FOR EACH ROW UPDATE posts SET like_count = like_count + 1 WHERE id = NEW.post_id;\n"
     "CREATE TRIGGER likes_ad AFTER DELETE ON likes FOR EACH ROW UPDATE posts SET like_count = like_count - 1 WHERE id = OLD.post_id;\nEOF\n"
     "mariadb shop -e 'INSERT INTO likes VALUES (1, 99999); SELECT id, like_count FROM posts WHERE id = 1'\n\n"
     "# 같은 표를 여러 앱이 고치면 '세는 열' 을 앱마다 맞추기 어렵다. 트리거는 같은 트랜잭션 안에서 함께 바뀌어 늘 맞는다. 다만 인기 글 한 줄에 쓰기가 몰리면 그 줄의 잠금이 병목이 되니, 그때는 나눠 센 뒤 합친다",
     S1,
     [chk('지금 like_count 가 모두 맞다', f'[ {TRUE1} ]'),
      chk('좋아요를 넣고 지워도 저절로 맞다',
          f'u=$(( $(date +%N | sed "s/^0*//") % 100000 + 900000 )); {M} "INSERT INTO likes VALUES (3, $u), (3, $u + 1), (5, $u); DELETE FROM likes WHERE post_id = 7 LIMIT 2; DELETE FROM likes WHERE post_id = 3 AND user_id = $u" && [ {TRUE1} ]')])

# 2 RENAME TABLE
REB2 = ("#!/bin/sh\n# 밤마다 일별 매출 요약 표를 처음부터 다시 만든다. 대시보드가 수시로 daily_sales 를 읽는다\n"
        "mariadb shop -e 'TRUNCATE TABLE daily_sales'\n"
        "sleep ${SLOW:-0}   # 큰 집계가 오래 걸리는 것을 흉내 낸다(지우지 마세요)\n"
        "mariadb shop -e 'INSERT INTO daily_sales SELECT DATE(ordered_at), SUM(amount), COUNT(*) FROM orders GROUP BY DATE(ordered_at)'\n")
S2 = setup(N + r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT PRIMARY KEY, ordered_at DATETIME NOT NULL, amount INT NOT NULL) ENGINE=InnoDB;
INSERT INTO orders SELECT seq, '2026-11-01' + INTERVAL (seq % 30) DAY + INTERVAL (seq % 1440) MINUTE, seq * 37 % 5000 + 100 FROM seq_1_to_$n;
CREATE TABLE daily_sales (day DATE PRIMARY KEY, total BIGINT NOT NULL, cnt INT NOT NULL) ENGINE=InnoDB;"
sh rebuild.sh
''', [('rebuild.sh', REB2)])
EXP2 = f'"$({M} "SELECT COUNT(*) FROM (SELECT DATE(ordered_at) d, SUM(amount) t, COUNT(*) c FROM orders GROUP BY d) a LEFT JOIN daily_sales s ON s.day = a.d AND s.total = a.t AND s.cnt = a.c WHERE s.day IS NULL")" = 0'
b.nt('다시 만드는 동안 요약 표가 비지 않게: 새 표를 만들어 한순간에 바꾸기',
     '`/srv/lab/rebuild.sh` 는 밤마다 `shop.daily_sales`(일별 매출 요약)를 `TRUNCATE` 하고 다시 채웁니다. 집계가 오래 걸리는 날에는 그동안 대시보드가 **빈 표**를 읽어 "매출 0원" 경보가 울립니다(`SLOW=초` 로 오래 걸리는 집계를 흉내 냅니다).\n\n'
     '`rebuild.sh` 를 고쳐서 다시 만드는 동안에도 `daily_sales` 에는 **이전의 완성된 요약**이 보이고, 끝나면 **새 요약으로 한순간에** 바뀌게 하세요. 다 끝난 뒤 남는 표는 `daily_sales` 하나여야 합니다. `sleep` 줄은 지우지 말고 새 표를 채우는 앞에 두세요.',
     '`CREATE TABLE daily_sales_new LIKE daily_sales` 로 빈 새 표를 만들어 채운 뒤, `RENAME TABLE daily_sales TO daily_sales_old, daily_sales_new TO daily_sales` 로 두 이름을 한 번에 바꾸고 옛 표를 지웁니다. 한 문장 안의 여러 이름 바꾸기는 한꺼번에 일어납니다.',
     "cat > /srv/lab/rebuild.sh <<'EOF'\n#!/bin/sh\nmariadb shop -e 'DROP TABLE IF EXISTS daily_sales_new, daily_sales_old; CREATE TABLE daily_sales_new LIKE daily_sales'\nsleep ${SLOW:-0}\n"
     "mariadb shop -e 'INSERT INTO daily_sales_new SELECT DATE(ordered_at), SUM(amount), COUNT(*) FROM orders GROUP BY DATE(ordered_at)'\n"
     "mariadb shop -e 'RENAME TABLE daily_sales TO daily_sales_old, daily_sales_new TO daily_sales; DROP TABLE daily_sales_old'\nEOF\n"
     "SLOW=2 /srv/lab/rebuild.sh & sleep 1; mariadb shop -e 'SELECT COUNT(*) FROM daily_sales'; wait\n\n"
     "# 읽는 쪽이 있는 표를 비우고 채우면 그 사이가 드러난다. 옆에 새로 만들어 이름을 바꾸면 읽는 쪽은 옛 표 아니면 새 표만 본다. 파일의 임시 파일 + mv 와 같은 생각이다",
     S2,
     [chk('다시 만드는 동안에도 요약 표가 비지 않는다',
          f's=$(grep -n "sleep.*SLOW" /srv/lab/rebuild.sh | head -1 | cut -d: -f1); i=$(grep -n -E \"INSERT|AS SELECT\" /srv/lab/rebuild.sh | tail -1 | cut -d: -f1); [ -n "$s" ] && [ -n "$i" ] && [ $s -lt $i ] || exit 1; [ "$({M} "SELECT COUNT(*) FROM daily_sales")" = 30 ] || exit 1; SLOW=2 /srv/lab/rebuild.sh >/dev/null 2>&1 & sleep 0.3; ok=1; '
          f'for i in 1 2 3 4 5 6 7 8; do c=$({M} "SELECT COUNT(*) FROM daily_sales" 2>/dev/null); [ "$c" = 30 ] || ok=0; sleep 0.2; done; wait; [ $ok = 1 ]'),
      chk('다 만든 뒤에는 새 요약이 맞고, 표는 하나만 남는다',
          f'{M} "UPDATE orders SET amount = amount + 1 WHERE id % 10 = 0" && /srv/lab/rebuild.sh >/dev/null 2>&1 && [ {EXP2} ] && [ "$({M} "SHOW TABLES LIKE \'daily\\_sales%\'")" = daily_sales ]')])

# 3 생성 열
S3 = setup(N + r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE users (id INT PRIMARY KEY, email VARCHAR(100) NOT NULL, email_lc VARCHAR(100) NULL) ENGINE=InnoDB;
INSERT INTO users SELECT seq, CONCAT(ELT(seq % 3 + 1, 'Kim', 'lee', 'PARK'), seq, '@Example.com'), NULL FROM seq_1_to_$n;
UPDATE users SET email_lc = LOWER(email) WHERE id % 4 <> 0;
UPDATE users SET email_lc = 'stale@example.com' WHERE id % 9 = 0;"
''')
GEN3 = f'"$({M} "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=\'shop\' AND TABLE_NAME=\'users\' AND COLUMN_NAME=\'email_lc\' AND EXTRA LIKE \'%GENERATED%\'")" = 1'
b.nt('앱이 따로 채우던 열을 원본에서 계산되는 열로 바꾸기',
     '`shop.users.email_lc` 는 로그인할 때 대소문자 없이 찾으려고 `LOWER(email)` 을 넣어 두는 열입니다. 그런데 앱이 회원 가입 때만 채우고 이메일을 바꿀 때는 안 고쳐서, 비어 있거나 옛 이메일인 행이 많습니다.\n\n'
     '`email_lc` 를 **`email` 에서 DB 가 계산하는 생성 열**(STORED)로 바꿔서, 누가 어떻게 `email` 을 바꿔도 늘 `LOWER(email)` 이 되게 하세요. 로그인 조회가 빠르게 **`email_lc` 에 유일 인덱스**도 거세요.',
     '`ALTER TABLE users DROP COLUMN email_lc, ADD COLUMN email_lc VARCHAR(100) AS (LOWER(email)) STORED, ADD UNIQUE KEY uq_email_lc (email_lc)` 처럼 한 문장으로 바꿀 수 있습니다. 생성 열에는 값을 직접 넣을 수 없습니다.',
     "mariadb shop -e 'ALTER TABLE users DROP COLUMN email_lc, ADD COLUMN email_lc VARCHAR(100) AS (LOWER(email)) STORED, ADD UNIQUE KEY uq_email_lc (email_lc)'\n"
     "mariadb shop -e \"UPDATE users SET email = 'New@Mail.COM' WHERE id = 1; SELECT email, email_lc FROM users WHERE id = 1\"\n\n"
     "# 같은 원본에서 계산되는 값을 앱이 따로 채우면 고치는 길이 하나만 빠져도 어긋난다. 계산을 DB 에 맡기면 어긋날 길이 사라진다. 계산이 무겁거나 여러 표에 걸치면 생성 열 대신 트리거나 변경 기록을 쓴다",
     S3,
     [chk('email_lc 가 생성 열이다', f'[ {GEN3} ]'),
      chk('모든 행과 바꾼 행의 email_lc 가 LOWER(email) 이다',
          f'{M} "UPDATE users SET email = CONCAT(\'Moved\', id, \'@NEW.io\') WHERE id % 5 = 0" && [ "$({M} "SELECT COUNT(*) FROM users WHERE NOT (email_lc <=> LOWER(email))")" = 0 ] && [ "$({M} "SELECT email_lc FROM users WHERE id = 5")" = moved5@new.io ]'),
      chk('email_lc 에 유일 인덱스가 있다', f'[ "$({M} "SELECT COUNT(DISTINCT INDEX_NAME) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=\'shop\' AND TABLE_NAME=\'users\' AND NON_UNIQUE=0 GROUP BY INDEX_NAME HAVING COUNT(*) = 1 AND MAX(COLUMN_NAME = \'email_lc\') = 1 AND MAX(SUB_PART IS NULL) = 1" | wc -l)" -ge 1 ]')])

# 4 같은 초의 늦은 행
SYNC4 = ("#!/bin/sh\n# 상품 변경을 검색용 표로 옮긴다. 마지막으로 옮긴 시각(워터마크)은 /srv/lab/wm.txt\n"
         "wm=$(cat /srv/lab/wm.txt)\n"
         "mariadb shop -e \"REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at > '$wm'\"\n"
         "new=$(mariadb -N shop -e \"SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at > '$wm'\")\n"
         "echo \"$new\" > /srv/lab/wm.txt\n")
S4 = setup(N + r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(40) NOT NULL, price INT NOT NULL, updated_at DATETIME NOT NULL, KEY (updated_at)) ENGINE=InnoDB;
CREATE TABLE search_docs (id INT PRIMARY KEY, name VARCHAR(40) NOT NULL, price INT NOT NULL) ENGINE=InnoDB;
INSERT INTO products SELECT seq, CONCAT('item ', seq), seq * 10, '2026-12-01 09:00:00' + INTERVAL (seq % 50) SECOND FROM seq_1_to_$n;"
echo '2000-01-01 00:00:00' > wm.txt
sh sync.sh
''', [('sync.sh', SYNC4)])
SAME4 = (f'{M} "SET @w = (SELECT MAX(updated_at) FROM products); INSERT INTO products VALUES ($u, \'late $u\', 1, @w); UPDATE products SET price = price + 1, updated_at = @w WHERE id = 1" && ')
MATCH4 = f'"$({M} "SELECT COUNT(*) FROM products p LEFT JOIN search_docs s ON s.id = p.id AND s.name = p.name AND s.price = p.price WHERE s.id IS NULL")" = 0'
b.nt('updated_at 증분 동기화가 같은 초에 늦게 커밋된 행을 놓친다',
     '`/srv/lab/sync.sh` 는 `shop.products` 에서 바뀐 행을 검색용 표 `shop.search_docs` 로 옮깁니다. 마지막으로 옮긴 `updated_at` 을 `/srv/lab/wm.txt` 에 두고 다음에는 그보다 **큰** 행만 가져옵니다. 그런데 가끔 검색에 안 나오는 상품이 있습니다. `updated_at` 은 초 단위라, 동기화가 지나간 뒤 **같은 초로 늦게 커밋된 행**은 다음 번에 `>` 조건에 걸리지 않기 때문입니다.\n\n'
     '`sync.sh` 를 고쳐서 같은 초에 늦게 들어온 행도 다음 동기화 때 반드시 옮겨지게 하세요. 여러 번 돌려도 결과가 같아야 합니다(행이 겹치거나 늘지 않음).',
     '워터마크와 **같은** 시각의 행까지 다시 가져오면(`>=`) 늦은 행도 잡힙니다. 이미 옮긴 행을 또 가져와도 `REPLACE`(또는 `INSERT ... ON DUPLICATE KEY UPDATE`)라 결과가 같습니다. 워터마크를 고칠 때도 같은 조건을 쓰세요.',
     "sed -i \"s/updated_at > '\\$wm'/updated_at >= '\\$wm'/g\" /srv/lab/sync.sh\ngrep -n '>=' /srv/lab/sync.sh\n"
     "mariadb shop -e \"SET @w = (SELECT MAX(updated_at) FROM products); INSERT INTO products VALUES (99999, 'late', 1, @w)\"\n/srv/lab/sync.sh; mariadb shop -e 'SELECT * FROM search_docs WHERE id = 99999'\n\n"
     "# 시각 워터마크는 '그 시각까지는 다 왔다' 는 약속인데, 커밋 순서와 시각 순서가 다르면 깨진다. 경계를 겹쳐(>= 또는 몇 초 되돌아가기) 다시 가져오고 쓰기를 멱등으로 하거나, 아예 DB 변경 기록(binlog)을 따라간다. (시각, id) 커서는 같은 시각을 나눠 읽는 데 쓰는 것이라, 늦게 커밋된 작은 id 행은 여전히 놓친다",
     S4,
     [chk('같은 초에 늦게 들어온 행과 바뀐 행이 다음 동기화 때 옮겨진다', 'u=$(( $(date +%N | sed "s/^0*//") % 100000 + 100000 )); /srv/lab/sync.sh >/dev/null 2>&1; ' + SAME4 + f'/srv/lab/sync.sh >/dev/null 2>&1 && [ {MATCH4} ]'),
      chk('여러 번 돌려도 결과가 같다', f'/srv/lab/sync.sh >/dev/null 2>&1; /srv/lab/sync.sh >/dev/null 2>&1; [ {MATCH4} ] && [ "$({M} "SELECT COUNT(*) FROM search_docs")" = "$({M} "SELECT COUNT(*) FROM products")" ]')])

# 5 지운 행 전파
DEL5 = "#!/bin/sh\n# 상품 삭제. 사용: delete.sh 상품번호\nmariadb shop -e \"DELETE FROM products WHERE id = $1\"\n"
SYNC5 = ("#!/bin/sh\n# 상품 변경을 검색용 표로 옮긴다(같은 초를 겹쳐 가져오는 워터마크 방식)\nwm=$(cat /srv/lab/wm.txt)\n"
         "mariadb shop -e \"REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at >= '$wm'\"\n"
         "new=$(mariadb -N shop -e \"SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at >= '$wm'\")\n"
         "echo \"$new\" > /srv/lab/wm.txt\n")
S5 = setup(N + r'''mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(40) NOT NULL, price INT NOT NULL, updated_at DATETIME NOT NULL, deleted_at DATETIME NULL, KEY (updated_at)) ENGINE=InnoDB;
CREATE TABLE search_docs (id INT PRIMARY KEY, name VARCHAR(40) NOT NULL, price INT NOT NULL) ENGINE=InnoDB;
INSERT INTO products SELECT seq, CONCAT('item ', seq), seq * 10, NOW() - INTERVAL 1 DAY + INTERVAL (seq % 50) SECOND, NULL FROM seq_1_to_$n;"
echo '2000-01-01 00:00:00' > wm.txt
sh sync.sh
''', [('delete.sh', DEL5), ('sync.sh', SYNC5)])
b.nt('원본에서 지운 상품이 검색에 남지 않게: 소프트 삭제로 전파하기',
     '`/srv/lab/delete.sh 번호` 가 `shop.products` 에서 행을 `DELETE` 하는데, 증분 동기화(`/srv/lab/sync.sh`)는 "바뀐 행" 만 보므로 **사라진 행**은 알 수 없어 지운 상품이 검색(`shop.search_docs`)에 계속 나옵니다. `products` 에는 아직 쓰지 않는 `deleted_at` 열이 있습니다.\n\n'
     '두 스크립트를 고치세요.\n\n'
     '- `delete.sh`: 행을 지우지 말고 `deleted_at` 과 `updated_at` 을 지금 시각으로 바꿉니다(소프트 삭제). 원본 행은 남아 있어야 합니다.\n'
     '- `sync.sh`: 삭제 표시된 행은 검색용 표에서 **지우고**, 나머지는 지금처럼 옮깁니다.',
     '삭제를 "바뀐 행" 으로 만들면 증분 동기화가 볼 수 있습니다. sync 에서는 `REPLACE ... WHERE ... AND deleted_at IS NULL` 과 `DELETE s FROM search_docs s JOIN products p ON p.id = s.id WHERE p.deleted_at IS NOT NULL` 를 함께 돌리면 됩니다.',
     "cat > /srv/lab/delete.sh <<'EOF'\n#!/bin/sh\nmariadb shop -e \"UPDATE products SET deleted_at = NOW(), updated_at = NOW() WHERE id = $1\"\nEOF\n"
     "cat > /srv/lab/sync.sh <<'EOF'\n#!/bin/sh\nwm=$(cat /srv/lab/wm.txt)\n"
     "mariadb shop -e \"REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at >= '$wm' AND deleted_at IS NULL;\n"
     "  DELETE s FROM search_docs s JOIN products p ON p.id = s.id WHERE p.updated_at >= '$wm' AND p.deleted_at IS NOT NULL\"\n"
     "new=$(mariadb -N shop -e \"SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at >= '$wm'\")\necho \"$new\" > /srv/lab/wm.txt\nEOF\n"
     "/srv/lab/delete.sh 7; /srv/lab/sync.sh; mariadb shop -e 'SELECT COUNT(*) FROM search_docs WHERE id = 7; SELECT deleted_at FROM products WHERE id = 7'\n\n"
     "# 증분 동기화는 '없어진 것' 을 볼 수 없다. 삭제도 변경으로 남기면(소프트 삭제, 묘비 행) 따라가는 쪽이 지울 수 있다. 원본 행은 보관 기간이 지나면 따로 정리한다",
     S5,
     [chk('지운 상품이 검색에서 빠지고 원본에는 표시만 남는다',
          'k=$(( $(date +%N | sed "s/^0*//") % 200 + 2 )); /srv/lab/delete.sh $k >/dev/null 2>&1; /srv/lab/delete.sh 1 >/dev/null 2>&1; /srv/lab/sync.sh >/dev/null 2>&1; '
          f'[ "$({M} "SELECT COUNT(*) FROM search_docs WHERE id IN (1, $k)")" = 0 ] && [ "$({M} "SELECT COUNT(*) FROM products WHERE id IN (1, $k) AND deleted_at IS NOT NULL")" = 2 ]'),
      chk('지우지 않은 상품과 바뀐 상품은 그대로 옮겨진다',
          f'{M} "UPDATE products SET price = price + 5, updated_at = NOW() WHERE id = 250" && /srv/lab/sync.sh >/dev/null 2>&1 && '
          f'[ "$({M} "SELECT COUNT(*) FROM products p LEFT JOIN search_docs s ON s.id = p.id AND s.price = p.price WHERE p.deleted_at IS NULL AND s.id IS NULL")" = 0 ] && '
          f'[ "$({M} "SELECT COUNT(*) FROM search_docs s JOIN products p ON p.id = s.id WHERE p.deleted_at IS NOT NULL")" = 0 ]')])

b.choice('TRUNCATE 하고 다시 채우는 요약 표',
         '요약 표를 `TRUNCATE` 한 뒤 `INSERT ... SELECT` 로 다시 채웁니다. 대시보드가 그 사이에 읽으면 무엇을 볼까요(MariaDB, InnoDB)?',
         'TRUNCATE 는 DDL 이라 트랜잭션으로 묶이지 않고 바로 확정됩니다.',
         ['빈 표', '늘 이전의 완성된 요약', 'TRUNCATE 가 끝날 때까지 오류', '새 요약이 미리 다 보인다'], 0,
         'TRUNCATE 는 바로 확정되어 그 뒤 INSERT 가 끝나기 전까지 표가 비어 보입니다. 새 표를 옆에 만들어 채운 뒤 `RENAME TABLE` 로 두 이름을 한 번에 바꾸면 읽는 쪽은 옛 요약 아니면 새 요약만 봅니다.')

b.fill('원본에서 늘 계산되는 열',
       '`email_lc` 를 `email` 에서 DB 가 계산해 디스크에 저장하는 열로 만들려 합니다. 빈칸을 고르세요.',
       '행을 쓸 때 계산해 디스크에 저장하는 생성 열 키워드입니다.',
       'ALTER TABLE users ADD COLUMN email_lc VARCHAR(100) AS (LOWER(email)) {0};',
       ['STORED', 'DEFAULT', 'NOT NULL', 'AUTO_INCREMENT'], [0],
       '`AS (식) STORED` 는 행을 쓸 때 식을 계산해 저장하는 생성 열입니다(`VIRTUAL` 은 읽을 때 계산). 생성 열에는 값을 직접 넣을 수 없어 앱이 어긋나게 채울 길이 없습니다. `DEFAULT` 는 처음 값만 정할 뿐 원본이 바뀌어도 따라가지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 새 표(daily_sales_new)에 만든 뒤 RENAME 으로 한순간에 바꾼다. 대시보드는 옛 표나 새 표를 볼 뿐 빈 표를 보지 않는다
```edit /srv/lab/rebuild.sh
 # 밤마다 일별 매출 요약 표를 처음부터 다시 만든다. 대시보드가 수시로 daily_sales 를 읽는다
-mariadb shop -e 'TRUNCATE TABLE daily_sales'
+mariadb shop -e 'DROP TABLE IF EXISTS daily_sales_new, daily_sales_old; CREATE TABLE daily_sales_new LIKE daily_sales'
 sleep ${SLOW:-0}   # 큰 집계가 오래 걸리는 것을 흉내 낸다(지우지 마세요)
-mariadb shop -e 'INSERT INTO daily_sales SELECT DATE(ordered_at), SUM(amount), COUNT(*) FROM orders GROUP BY DATE(ordered_at)'
+mariadb shop -e 'INSERT INTO daily_sales_new SELECT DATE(ordered_at), SUM(amount), COUNT(*) FROM orders GROUP BY DATE(ordered_at)'
+mariadb shop -e 'RENAME TABLE daily_sales TO daily_sales_old, daily_sales_new TO daily_sales; DROP TABLE daily_sales_old'
```

SLOW=2 /srv/lab/rebuild.sh & sleep 1; mariadb shop -e 'SELECT COUNT(*) FROM daily_sales'; wait

# 읽는 쪽이 있는 표를 비우고 채우면 그 사이가 드러난다. 옆에 새로 만들어 이름을 바꾸면 읽는 쪽은 옛 표 아니면 새 표만 본다. 파일의 임시 파일 + mv 와 같은 생각이다''',
    4: '''# "보다 큰" 을 "크거나 같은" 으로 바꿔 마지막 초를 한 번 더 가져온다. REPLACE 라 같은 행을 다시 넣어도 결과가 같다
```edit /srv/lab/sync.sh
 wm=$(cat /srv/lab/wm.txt)
-mariadb shop -e "REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at > '$wm'"
-new=$(mariadb -N shop -e "SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at > '$wm'")
+mariadb shop -e "REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at >= '$wm'"
+new=$(mariadb -N shop -e "SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at >= '$wm'")
 echo "$new" > /srv/lab/wm.txt
```

grep -n '>=' /srv/lab/sync.sh
mariadb shop -e "SET @w = (SELECT MAX(updated_at) FROM products); INSERT INTO products VALUES (99999, 'late', 1, @w)"
/srv/lab/sync.sh; mariadb shop -e 'SELECT * FROM search_docs WHERE id = 99999'

# 시각 워터마크는 '그 시각까지는 다 왔다' 는 약속인데, 커밋 순서와 시각 순서가 다르면 깨진다. 경계를 겹쳐(>= 또는 몇 초 되돌아가기) 다시 가져오고 쓰기를 멱등으로 하거나, 아예 DB 변경 기록(binlog)을 따라간다. (시각, id) 커서는 같은 시각을 나눠 읽는 데 쓰는 것이라, 늦게 커밋된 작은 id 행은 여전히 놓친다''',
    5: '''# 행을 지우지 말고 지운 시각(deleted_at)을 적는다. updated_at 도 바꿔야 동기화가 이 변경을 본다
```edit /srv/lab/delete.sh
 # 상품 삭제. 사용: delete.sh 상품번호
-mariadb shop -e "DELETE FROM products WHERE id = $1"
+mariadb shop -e "UPDATE products SET deleted_at = NOW(), updated_at = NOW() WHERE id = $1"
```

# 지우지 않은 상품만 넣고, 지운 표시가 있는 상품은 검색용 표에서 지운다
```edit /srv/lab/sync.sh
 wm=$(cat /srv/lab/wm.txt)
-mariadb shop -e "REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at >= '$wm'"
+mariadb shop -e "REPLACE INTO search_docs SELECT id, name, price FROM products WHERE updated_at >= '$wm' AND deleted_at IS NULL;
+  DELETE s FROM search_docs s JOIN products p ON p.id = s.id WHERE p.updated_at >= '$wm' AND p.deleted_at IS NOT NULL"
 new=$(mariadb -N shop -e "SELECT IFNULL(MAX(updated_at), '$wm') FROM products WHERE updated_at >= '$wm'")
```

/srv/lab/delete.sh 7; /srv/lab/sync.sh; mariadb shop -e 'SELECT COUNT(*) FROM search_docs WHERE id = 7; SELECT deleted_at FROM products WHERE id = 7'

# 증분 동기화는 '없어진 것' 을 볼 수 없다. 삭제도 변경으로 남기면(소프트 삭제, 묘비 행) 따라가는 쪽이 지울 수 있다. 원본 행은 보관 기간이 지나면 따로 정리한다'''
})

if __name__ == '__main__':
    preview(b)
