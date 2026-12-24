import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1398: 시스템 설계 단원 79(데이터 확장과 일관성) 쉬운 실습 — 1118(데이터 확장 실습 3) 뒤에 둔다. 근거 퀴즈는 786(읽기 경로·샤딩 키·시간 파티션).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 시스템 설계는 실습 비율 37.3% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 단원 79 퀴즈(786·831)에서 손으로 해 보지 않은 것을 고름.
#   1 샤딩 키 후보마다 실제 데이터로 쏠림 재기(786:3, 786:10 "후보 키의 분포를 실제 데이터로") 2 16개 샤드에 모두 묻는 질의의 느린 비율(786:4)
#   3 뜨거운 키 하나의 쓰기를 버킷 키로 여러 샤드에 흩기(786:5) 4 나머지 방식으로 샤드를 4개에서 8개로 늘리며 옮길 행만 옮기기(786:6 해설 "절반이 옮겨 간다")
#   5 논리 조각 64개 배치표에 서버를 더하며 조각만 조금 옮기기(786:6)
# 겹침 점검(2026-12-22): 분야 전체 실습 제목 300개(DB) + new_sets·migrations·02_content_snapshot 을 grep
#   (샤딩 키, shard, % 8, 버킷, bucket, 논리 조각, 가상 노드, fan-out, 모든 샤드, p99, 꼬리, 옮겨지는 비율, cksum).
#   - 1057:4 는 이미 바쁜 샤드에서 뜨거운 키 찾기, 1118:1 은 판매자 하나를 다른 샤드로 옮기기(디렉터리 갱신), 여기 1 은 나누기 전에 키 후보를 고르는 측정이다.
#   - 1359:1(단원 76)은 읽기가 몰린 캐시 키를 복사본 넷으로 나눠 읽기, 여기 3 은 쓰기가 몰린 카운터를 버킷으로 나눠 쓰고 읽을 때 합친다.
#   - 1077:3 은 일관된 해시 링의 이동 비율 계산, 1077:6 은 그 원리 빈칸이다. 여기 4 는 나머지 방식으로 실제 행을 옮기고, 5 는 미리 만든 조각 배치표를 고친다(링 아님).
#   - 1568:8(AI)·1176(알고리즘)은 지연 백분위, 여기 2 는 여러 샤드 중 하나만 느려도 전체가 느린 비율(요청 단위 최댓값)이다.
#   - 뺀 후보: 두 지역 장바구니 병합(1289:2 와 같음), 이메일 조회 표(1057:3), 반만 끝난 송금(1057:5), 3년 뒤 샤드 수 계산(1116:1 어림과 비슷).
#   - 같은 회차 형제 세트 1395·1396·1397(단원 93·77·78)과 주제가 겹치지 않는다.
# 샌드박스 linux-db(etude-linux + MariaDB 10.6, redis 6.0). setup 은 DBUP 으로 MariaDB 를 띄운다. 기대값 사본은 /var/tmp/.lab_* (위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RND = "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"
P1, P2 = 6451, 6452

def setup(body, db=False, redis=False):
    s = ''
    if db:
        s += 'umask 022; ' + DBUP + '; '
    s += f"redis-cli -p {P1} shutdown nosave >/dev/null 2>&1; redis-cli -p {P2} shutdown nosave >/dev/null 2>&1; rm -rf /srv/lab /var/tmp/.lab_* /tmp/shard_load.txt /tmp/shard_key.txt /tmp/slow.txt /tmp/moved.txt /tmp/move_plan.txt; mkdir -p /srv/lab"
    if redis:
        for p in (P1, P2):
            s += f"; redis-server --port {p} --save '' --appendonly no --daemonize yes >/dev/null; i=0; while ! redis-cli -p {p} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done"
    s += '; ' + put('/var/tmp/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]"
    return s

b = SetBuilder(1398, '샤딩 키 고르고 샤드 늘리기 실습: 샤딩 키 후보 재기, 모든 샤드에 묻는 질의의 느린 비율, 뜨거운 카운터 나눠 쓰기, 샤드 4개를 8개로, 논리 조각 배치표',
               '데이터를 여러 샤드로 나누는 결정을 실제 데이터로 해 봅니다. 샤딩 키 후보마다 가장 바쁜 샤드가 받을 몫을 SQL 로 재고, 모든 샤드에 묻는 질의가 하나만 느려도 느려지는 비율을 로그로 재고, '
               '한 키에 몰린 쓰기를 버킷 키로 두 샤드에 흩고, 나머지 방식으로 샤드를 4개에서 8개로 늘리며 옮겨야 할 행만 옮기고, '
               '논리 조각 배치표에 서버를 더하며 조각 몇 개만 옮깁니다.',
               'linux-db', '시스템 설계', 79, 0, '🧱',
               [{"title": "MariaDB: GROUP BY", "url": "https://mariadb.com/kb/en/group-by/"},
                {"title": "MariaDB: INSERT ... SELECT", "url": "https://mariadb.com/kb/en/insert-select/"},
                {"title": "The Tail at Scale (Dean & Barroso, CACM 2013)", "url": "https://research.google/pubs/the-tail-at-scale/"},
                {"title": "Vitess: Sharding (keyspace ID ranges)", "url": "https://vitess.io/docs/reference/features/sharding/"}], 1398)
b.use_case = '샤딩을 시작하기 전에 키를 데이터로 고르고, 샤드를 늘릴 때 옮길 데이터를 줄이고, 한 키에 몰린 쓰기를 흩는 일을 직접 할 수 있어요.'

# ---------- 1 샤딩 키 후보마다 쏠림 재기
# 주문 2만 건. 실행마다 '큰 구매 계정(user 4242)' 또는 '인기 판매자(seller 7)' 가 30% 를 만든다. 최근 7일(2026-06-13~19)이 6천 건쯤
MK1 = r"""hot=$(( RND % 2 )); s=$(( RND % 30000 + 1 ))
mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT PRIMARY KEY, user_id INT NOT NULL, seller_id INT NOT NULL, created_at DATETIME NOT NULL);
INSERT INTO orders SELECT seq,
  IF($hot = 1 AND RAND($s) < 0.3, 4242, 1 + FLOOR(RAND($s + 1) * 50000)),
  IF($hot = 0 AND RAND($s + 2) < 0.3, 7, 1 + FLOOR(RAND($s + 3) * 2000)),
  IF(seq > 14000, '2026-06-13' + INTERVAL FLOOR(RAND($s + 4) * 7 * 86400) SECOND, '2026-01-01' + INTERVAL FLOOR(RAND($s + 5) * 163 * 86400) SECOND)
FROM seq_1_to_20000;"
mariadb -N shop -e "SELECT 'user_id', ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY user_id % 8) t
UNION ALL SELECT 'seller_id', ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY seller_id % 8) t
UNION ALL SELECT 'month', ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY DATE_FORMAT(created_at, '%Y%m')) t" > /var/tmp/.lab_exp1
""".replace('RND', RND)
b.nt('주문을 샤드 8개로 나누기 전에: 샤딩 키 후보마다 가장 바쁜 샤드의 몫 재기',
     '`shop.orders`(주문 2만 건, 열 `user_id`·`seller_id`·`created_at`)를 샤드 8개로 나누려 합니다. 후보는 셋입니다.\n\n'
     '- `user_id`: `user_id % 8` 번 샤드\n- `seller_id`: `seller_id % 8` 번 샤드\n- `month`: 주문이 생긴 달(`YYYYMM`)마다 샤드 하나\n\n'
     '샤드가 버티는지는 **새 주문(쓰기)이 몰리는 곳**이 정합니다. **최근 7일(`created_at >= \'2026-06-13\'`) 주문**만 보고, 후보마다 **가장 많이 받는 샤드가 최근 7일 주문의 몇 %** 를 받는지 '
     '반올림한 정수로 `/tmp/shard_load.txt` 에 `후보 비율` 모양으로 위 순서대로 세 줄 쓰세요(예: `user_id 13`). '
     '그리고 그 값이 가장 작은 후보 이름 하나를 `/tmp/shard_key.txt` 에 쓰세요.\n\n'
     '- 접속: `mariadb shop`. 데이터는 실행마다 다르니 추측하지 말고 재세요.',
     '샤드 번호로 묶어 세기는 `SELECT user_id % 8 AS s, COUNT(*) FROM orders WHERE created_at >= \'2026-06-13\' GROUP BY s` 입니다. 달은 `DATE_FORMAT(created_at, \'%Y%m\')` 로 묶습니다. '
     '가장 바쁜 샤드의 몫은 `MAX(c) / SUM(c)` 이고, 서브쿼리 `SELECT ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM ... GROUP BY ...) t` 로 한 번에 구할 수 있습니다.',
     "cd /tmp\nfor k in 'user_id:user_id % 8' 'seller_id:seller_id % 8' \"month:DATE_FORMAT(created_at, '%Y%m')\"; do\n"
     "  n=${k%%:*}; e=${k#*:}\n"
     "  v=$(mariadb -N shop -e \"SELECT ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY $e) t\")\n"
     "  echo \"$n $v\"\ndone > /tmp/shard_load.txt\ncat /tmp/shard_load.txt\nsort -k2,2n /tmp/shard_load.txt | head -1 | cut -d' ' -f1 > /tmp/shard_key.txt; cat /tmp/shard_key.txt\n\n"
     "# 고르게 퍼지면 가장 바쁜 샤드도 1/8(13% 쯤)이다. 한 계정이나 판매자가 30% 를 만들면 그 키를 고른 샤드 하나가 40% 가까이 받는다. "
     "달 단위 키는 새 주문이 모두 이번 달 샤드 하나로 가서 100% 다. 키는 질의 모양(무엇으로 찾는가)과 이 측정을 함께 보고 정한다",
     setup(MK1, db=True),
     [chk('후보마다 가장 바쁜 샤드의 몫이 맞다',
          '[ "$(sed "s/[[:space:]]*$//" /tmp/shard_load.txt | grep -v "^$" | wc -l)" = 3 ] && '
          'awk \'NR==FNR{e[$1]=$2; next} {if (!($1 in e) || $2+0 < e[$1]-1 || $2+0 > e[$1]+1 || $2 !~ /^[0-9]+$/) bad=1; n++; seen[$1]=1} '
          'END{exit !(n==3 && !bad && seen["user_id"] && seen["seller_id"] && seen["month"])}\' /var/tmp/.lab_exp1 /tmp/shard_load.txt'),
      chk('가장 고른 후보를 골랐다',
          '[ "$(tr -d " \\n" < /tmp/shard_key.txt)" = "$(sort -k2,2n /var/tmp/.lab_exp1 | head -1 | cut -f1)" ]')])

# ---------- 2 모든 샤드에 묻는 질의의 느린 비율
# 요청 2000 개 × 샤드 16 곳. 샤드 응답은 1% 쯤이 느리다(201ms 이상). 줄은 섞여 있다
MK2 = r"""awk -v s=RND 'BEGIN{srand(s); n=2000; for (r=1; r<=n; r++) { mx=0; for (k=0; k<16; k++) {
  ms=(rand() < 0.011) ? 201 + int(rand() * 800) : 8 + int(rand() * 80); t++; if (ms > 200) sl++; if (ms > mx) mx=ms;
  printf "%.6f req-%05d shard-%02d %d\n", rand(), r, k, ms > "/var/tmp/.lab_raw" } if (mx > 200) rs++ }
  printf "shard %.1f\nrequest %.1f\n", 100*sl/t, 100*rs/n > "/var/tmp/.lab_exp2" }'
sort -n /var/tmp/.lab_raw | cut -d' ' -f2- > /srv/lab/fanout.log; rm -f /var/tmp/.lab_raw
""".replace('RND', RND)
b.nt('"상품별 판매량" 은 샤드 16곳에 모두 묻는다: 느린 응답이 몇 배로 늘었는지 재기',
     '주문은 사용자 ID 로 샤드 16곳에 나뉘어 있어서, "상품별 판매량" 질의는 16곳에 모두 묻고 **모든 응답이 와야** 합쳐서 답합니다. '
     '`/srv/lab/fanout.log` 는 이 질의 2000번의 샤드별 응답 기록이고, 한 줄은 `요청번호 샤드 응답ms`(예: `req-00017 shard-03 42`)입니다. 여러 요청의 줄이 섞여 있습니다.\n\n'
     '두 값을 소수 첫째 자리까지(%) 구해 `/tmp/slow.txt` 에 이 모양 그대로 두 줄로 쓰세요.\n\n'
     '```\nshard 샤드응답 가운데 200ms 를 넘은 비율\nrequest 요청 가운데 200ms 를 넘은 비율\n```\n\n'
     '- 요청 하나의 응답 시간은 그 요청의 **16개 샤드 응답 가운데 가장 느린 것**입니다.\n- "넘은" 은 200 보다 큰 것입니다.',
     '샤드 응답 비율은 `awk \'$3 > 200 {s++} END {printf "%.1f\\n", 100*s/NR}\'` 처럼 셉니다. 요청 단위는 `awk \'{if ($3 > m[$1]) m[$1]=$3} END {for (r in m) ...}\'` 로 요청마다 가장 큰 값을 먼저 모은 뒤 셉니다.',
     "cd /srv/lab\nawk '$3 > 200 {s++} {if ($3 > m[$1]) m[$1] = $3} END {for (r in m) {n++; if (m[r] > 200) q++}; "
     "printf \"shard %.1f\\nrequest %.1f\\n\", 100*s/NR, 100*q/n}' fanout.log > /tmp/slow.txt\ncat /tmp/slow.txt\n\n"
     "# 한 곳이 느릴 확률이 p 면, 16곳이 모두 빠를 확률은 (1-p)^16 이다. 1% 가 약 15% 가 된다. 여러 샤드에 걸치는 질의가 잦으면 "
     "미리 집계한 표를 한 곳에 따로 두거나, 늦은 샤드 하나에 같은 질의를 한 번 더 보내 먼저 온 답을 쓰는(hedged request) 방법을 쓴다",
     setup(MK2),
     [chk('두 비율이 맞다',
          '[ "$(grep -c . /tmp/slow.txt)" = 2 ] && awk \'NR==FNR{e[$1]=$2; next} {if (!($1 in e) || $2+0 < e[$1]-0.1 || $2+0 > e[$1]+0.1) bad=1; n++} END{exit !(n==2 && !bad)}\' /var/tmp/.lab_exp2 /tmp/slow.txt')])

# ---------- 3 뜨거운 카운터를 버킷으로 나눠 쓰기
ROUTE3 = f"""#!/bin/sh
# 키가 사는 샤드의 Redis 포트를 출력한다. 사용: sh /srv/lab/route.sh 키   (고치지 않습니다)
h=$(printf %s "$1" | cksum | cut -d' ' -f1)
echo $(( {P1} + h % 2 ))
"""
LIKE3 = """#!/bin/sh
# 좋아요 한 번. 사용: sh /srv/lab/like.sh 글번호
k=likes:post:$1
redis-cli -p $(sh /srv/lab/route.sh $k) incr $k > /dev/null
"""
COUNT3 = """#!/bin/sh
# 좋아요 수 읽기. 사용: sh /srv/lab/count.sh 글번호
k=likes:post:$1
v=$(redis-cli -p $(sh /srv/lab/route.sh $k) get $k)
echo ${v:-0}
"""
MK3 = (put('/srv/lab/route.sh', ROUTE3) + '\n' + put('/srv/lab/like.sh', LIKE3) + '\n' + put('/srv/lab/count.sh', COUNT3) + '\n'
       'chmod +x *.sh\nfor i in $(seq 1 30); do sh like.sh 7; done\nmd5sum route.sh > /var/tmp/.lab_md5\n')
# 채점: 버킷 키가 두 샤드에 2~6개씩 나뉘는 새 글 번호를 고르고 좋아요 240번
PICK3 = ('cd /srv/lab && while :; do p=' + RND + RND + '; c=0; for i in 0 1 2 3 4 5 6 7; do [ "$(sh route.sh likes:post:$p:$i)" = ' + str(P1) + ' ] && c=$((c + 1)); done; '
         '[ $c -ge 2 ] && [ $c -le 6 ] && break; done; i=0; while [ $i -lt 240 ]; do i=$((i + 1)); sh like.sh $p; done; ')
SUM3 = ('t=0; for q in 0 1 2 3 4 5 6 7; do k=likes:post:$p:$q; if [ "$(sh route.sh $k)" = {port} ]; then v=$(redis-cli -p {port} get $k); t=$((t + ${{v:-0}})); fi; done; ')
b.nt('인기 글 하나의 좋아요가 샤드 하나에 몰린다: 버킷 키로 두 샤드에 나눠 쓰기',
     f'좋아요 수는 키 `likes:post:글번호` 하나에 `INCR` 로 셉니다. 키는 `route.sh` 가 정한 샤드(Redis 포트 {P1} 또는 {P2})에 사는데, 인기 글 하나에 좋아요가 몰리면 그 키가 사는 샤드 하나만 바빠집니다.\n\n'
     '`like.sh` 와 `count.sh` 를 고쳐서 한 글의 좋아요를 **버킷 8개로 나눠** 쓰게 하세요.\n\n'
     '- `like.sh 글번호`: 0~7 가운데 **무작위 버킷** b 를 골라 키 `likes:post:글번호:b` 를, 그 키가 사는 샤드(`route.sh 키`)에서 1 올립니다.\n'
     '- `count.sh 글번호`: 버킷 8개를 각자 사는 샤드에서 읽어 **합계**를 출력합니다(없으면 0).\n'
     '- `route.sh` 는 고치지 않습니다. 옛 키(`likes:post:글번호`)에 이미 있는 수는 신경 쓰지 않습니다(채점은 새 글로 봅니다).\n\n'
     '- 확인: `for i in $(seq 40); do sh /srv/lab/like.sh 9; done; sh /srv/lab/count.sh 9; for p in 6451 6452; do redis-cli -p $p --scan --pattern "likes:post:9:*"; done`',
     '`sh -c` 로 도는 셸(dash)에는 `$RANDOM` 이 없습니다. 무작위 버킷은 `b=$(( $(od -An -N2 -tu2 /dev/urandom) % 8 ))` 처럼 만듭니다. '
     '합계는 `for b in 0 1 2 3 4 5 6 7` 를 돌며 버킷마다 `route.sh` 로 포트를 정해 `GET` 한 값을 더합니다.',
     "cd /srv/lab\ncat > like.sh <<'EOF'\n#!/bin/sh\nb=$(( $(od -An -N2 -tu2 /dev/urandom) % 8 ))\nk=likes:post:$1:$b\n"
     "redis-cli -p $(sh /srv/lab/route.sh $k) incr $k > /dev/null\nEOF\n"
     "cat > count.sh <<'EOF'\n#!/bin/sh\nt=0\nfor b in 0 1 2 3 4 5 6 7; do\n  k=likes:post:$1:$b\n"
     "  v=$(redis-cli -p $(sh /srv/lab/route.sh $k) get $k)\n  t=$((t + ${v:-0}))\ndone\necho $t\nEOF\n"
     "for i in $(seq 40); do sh like.sh 9; done; sh count.sh 9\nfor p in 6451 6452; do redis-cli -p $p --scan --pattern 'likes:post:9:*'; done\n\n"
     "# 키 하나는 샤드 하나에만 산다. 키 뒤에 버킷 번호를 붙이면 같은 글의 쓰기가 버킷 수만큼 흩어져 여러 샤드에 나뉜다. "
     "대가는 읽을 때 버킷을 모두 모아 더해야 한다는 것이라, 쓰기가 몰리고 읽기는 덜 잦은 카운터에 맞다(읽기가 몰리면 반대로 복사본을 늘린다)",
     setup(MK3, redis=True),
     [chk('새 글의 좋아요를 빠짐없이 센다', PICK3 + '[ "$(sh count.sh $p)" = 240 ]'),
      chk('좋아요가 버킷 키로 두 샤드에 나뉘어 쓰이고 옛 키는 쓰지 않는다',
          PICK3 + SUM3.format(port=P1) + 'a=$t; ' + SUM3.format(port=P2) + 'c=$t; '
          f'[ $((a + c)) = 240 ] && [ $a -ge 36 ] && [ $c -ge 36 ] && [ "$(redis-cli -p {P1} exists likes:post:$p)" = 0 ] && [ "$(redis-cli -p {P2} exists likes:post:$p)" = 0 ] && '
          f'[ "$( {{ redis-cli -p {P1} --scan --pattern "likes:post:$p:*"; redis-cli -p {P2} --scan --pattern "likes:post:$p:*"; }} | wc -l)" -ge 6 ]'),
      chk('route.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# ---------- 4 샤드 4개를 8개로 (나머지 방식)
MK4 = r"""s=$(( RND % 30000 + 1 ))
for k in 0 1 2 3 4 5 6 7; do mariadb -e "DROP DATABASE IF EXISTS sh$k; CREATE DATABASE sh$k; CREATE TABLE sh$k.users (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, points INT NOT NULL)"; done
mariadb -e "DROP DATABASE IF EXISTS stage; CREATE DATABASE stage; USE stage; CREATE TABLE u (id INT PRIMARY KEY, name VARCHAR(20), points INT);
INSERT IGNORE INTO u SELECT 1 + FLOOR(RAND($s) * 900000), CONCAT('u', seq), FLOOR(RAND($s + 1) * 5000) FROM seq_1_to_4000"
for k in 0 1 2 3; do mariadb -e "INSERT INTO sh$k.users SELECT * FROM stage.u WHERE id % 4 = $k"; done
mariadb -N -e "SELECT MD5(GROUP_CONCAT(CONCAT_WS(',', id, name, points) ORDER BY id SEPARATOR ';')) FROM stage.u" > /var/tmp/.lab_md4
mariadb -N -e "SELECT COUNT(*) FROM stage.u WHERE id % 8 >= 4" > /var/tmp/.lab_mv4
mariadb -e "DROP DATABASE stage"
""".replace('RND', RND)
ALL4 = ' UNION ALL '.join(f"SELECT {k} k, id, name, points FROM sh{k}.users" for k in range(8))
b.nt('샤드를 4개에서 8개로: 나머지 방식에서 옮겨야 하는 행만 옮기기',
     '사용자는 지금 `id % 4` 번 샤드에 있습니다(데이터베이스 `sh0`~`sh3` 의 `users` 표). 사용자가 늘어 샤드를 8개로 늘리기로 했고, 빈 `sh4`~`sh7` 을 만들어 두었습니다. 앞으로는 `id % 8` 번 샤드에 둡니다.\n\n'
     '1. 모든 사용자가 `sh(id % 8)` 에 있게 옮기세요. 옮긴 행은 원래 샤드에서 지우고, 내용(`id`·`name`·`points`)은 바꾸지 않습니다.\n'
     '2. 옮긴 행의 수를 `/tmp/moved.txt` 에 숫자 하나로 쓰세요.\n\n'
     '- 접속: `mariadb`. 다른 데이터베이스의 표는 `sh4.users` 처럼 이름을 붙여 씁니다.',
     '`id % 4 = k` 인 사용자의 `id % 8` 은 `k` 아니면 `k + 4` 입니다. 그래서 샤드 k 에서 `id % 8 = k + 4` 인 행만 `INSERT INTO sh(k+4).users SELECT * FROM shk.users WHERE ...` 로 복사하고 같은 조건으로 `DELETE` 합니다. '
     '옮기기 전에 그 조건의 `COUNT(*)` 를 더해 두면 옮긴 수입니다.',
     "n=0\nfor k in 0 1 2 3; do\n  j=$((k + 4))\n  c=$(mariadb -N -e \"SELECT COUNT(*) FROM sh$k.users WHERE id % 8 = $j\")\n"
     "  mariadb -e \"START TRANSACTION; INSERT INTO sh$j.users SELECT * FROM sh$k.users WHERE id % 8 = $j; DELETE FROM sh$k.users WHERE id % 8 = $j; COMMIT;\"\n"
     "  n=$((n + c))\ndone\necho $n > /tmp/moved.txt\nfor k in 0 1 2 3 4 5 6 7; do mariadb -N -e \"SELECT $k, COUNT(*) FROM sh$k.users\"; done; cat /tmp/moved.txt\n\n"
     "# 나머지 방식은 샤드 수를 바꾸면 많은 키의 자리가 바뀐다. 4 → 8 은 두 배라 정확히 절반쯤만 옮기면 되지만, 4 → 5 처럼 늘리면 약 80% 가 옮겨 간다. "
     "그래서 처음부터 서버보다 훨씬 많은 논리 조각으로 나눠 두고, 서버를 늘릴 때는 조각 몇 개만 옮기는 방법을 쓴다(다음 실습)",
     setup(MK4, db=True),
     [chk('모든 사용자가 id % 8 번 샤드에 하나씩 있고 내용이 그대로다',
          f'[ "$(mariadb -N -e "SELECT COUNT(*) FROM ({ALL4}) t WHERE id % 8 <> k")" = 0 ] && '
          f'[ "$(mariadb -N -e "SELECT MD5(GROUP_CONCAT(CONCAT_WS(\',\', id, name, points) ORDER BY id SEPARATOR \';\')) FROM ({ALL4}) t")" = "$(cat /var/tmp/.lab_md4)" ]'),
      chk('옮긴 행의 수가 맞다', '[ "$(tr -d " \\n" < /tmp/moved.txt)" = "$(cat /var/tmp/.lab_mv4)" ]')])

# ---------- 5 논리 조각 배치표에 서버 더하기
MK5 = r"""awk -v s=RND 'BEGIN{srand(s); for (i=0; i<64; i++) a[i]="db" (1 + int(i/16)); for (i=63; i>0; i--) {j=int(rand()*(i+1)); t=a[i]; a[i]=a[j]; a[j]=t}
  print "# 논리 조각 번호(사용자 ID 해시 % 64) 와 그 조각이 사는 DB 서버" > "/srv/lab/shardmap.txt"; for (i=0; i<64; i++) print i, a[i] > "/srv/lab/shardmap.txt"}'
cp /srv/lab/shardmap.txt /var/tmp/.lab_map0
""".replace('RND', RND)
b.nt('논리 조각 64개를 서버 4대에 나눠 둔 배치표에 서버 db5 더하기',
     '사용자는 해시를 64로 나눈 **논리 조각**으로 나뉘고, 조각마다 사는 서버가 배치표 `/srv/lab/shardmap.txt`(한 줄에 `조각번호 서버`, db1~db4 가 16개씩)에 있습니다. '
     '서버 `db5` 를 더해 부하를 나누려 합니다. 조각을 옮기는 동안은 그 조각의 데이터를 복사해야 하니 **옮기는 조각은 가장 적게** 하려 합니다.\n\n'
     '1. `shardmap.txt` 를 고쳐서 서버 다섯 대가 **각각 12개 또는 13개** 조각을 맡게 하되, 옮기는 조각 수가 가장 적게 하세요. 바꾸는 줄은 `db5` 로 옮겨 가는 조각뿐이고, 다른 조각은 원래 서버 그대로입니다. 줄 순서와 첫 줄 주석은 그대로 둡니다.\n'
     '2. 옮긴 조각을 `/tmp/move_plan.txt` 에 `조각번호 옛서버 db5` 모양으로 조각 번호 순서대로 한 줄씩 쓰세요(이 목록대로 데이터를 복사합니다).\n\n'
     '- 확인: `grep -v "^#" /srv/lab/shardmap.txt | awk \'{print $2}\' | sort | uniq -c`',
     "64 ÷ 5 = 12.8 이니 한 서버만 12개, 나머지는 13개입니다. 옮겨 가는 조각은 모두 db5 가 받으니, db5 가 맡는 수가 곧 옮기는 수입니다. 옮기는 수가 가장 적으려면 다섯 대 가운데 누가 12개가 되어야 하는지 먼저 정하고, db1~db4 에서 몇 개씩 빼면 되는지 세어 보세요. `grep -m3 ' db1$' 파일` 은 db1 이 맡은 조각을 앞에서 3개만 보여 줍니다.",
     "cd /srv/lab\ncp shardmap.txt /tmp/shardmap.old\n"
     "awk 'BEGIN{q[\"db1\"]=3; q[\"db2\"]=3; q[\"db3\"]=3; q[\"db4\"]=3} /^#/ {print; next} q[$2] > 0 {q[$2]--; $2=\"db5\"} {print}' /tmp/shardmap.old > shardmap.txt\n"
     "paste -d' ' /tmp/shardmap.old shardmap.txt | awk '!/^#/ && $2 != $4 {print $1, $2, $4}' > /tmp/move_plan.txt\n"
     "grep -v '^#' shardmap.txt | awk '{print $2}' | sort | uniq -c; wc -l < /tmp/move_plan.txt\n\n"
     "# db5 가 받는 수가 곧 옮기는 수라, 새 서버 db5 를 12개로 두고 db1~db4 에서 3개씩(13개씩 남김) 옮기는 것이 가장 적다(12개). db5 를 13개로 두면 13개를 옮긴다\n"
     "# 조각이 서버보다 훨씬 많으면 서버를 더할 때 조각 일부만 옮기면 된다. 64개를 4대 → 5대로 나누면 조각 12개(약 20%)만 옮긴다. "
     "같은 일을 '해시 % 서버 수' 로 하면 약 80% 의 사용자가 자리를 옮긴다. 조각 수는 앞으로 늘릴 서버 수보다 넉넉하게 처음부터 정해 둔다(나중에 바꾸기 어렵다)",
     setup(MK5),
     [chk('서버 다섯 대가 12~13개씩 맡고, 바뀐 조각은 모두 db5 로 갔으며 옮긴 수가 가장 적다',
          'cd /srv/lab && [ "$(head -1 shardmap.txt)" = "$(head -1 /var/tmp/.lab_map0)" ] && [ "$(grep -vc "^#" shardmap.txt)" = 64 ] && '
          'paste -d" " /var/tmp/.lab_map0 shardmap.txt | awk \'!/^#/ { if ($1 != $3) bad=1; if ($2 != $4 && $4 != "db5") bad=1; c[$4]++ } '
          'END { for (s in c) { k++; if (c[s] < 12 || c[s] > 13) bad=1 } exit !(!bad && k == 5 && c["db5"] == 12) }\''),
      chk('옮긴 조각 목록이 배치표의 변화와 같다',
          'cd /srv/lab && [ "$(paste -d" " /var/tmp/.lab_map0 shardmap.txt | awk \'!/^#/ && $2 != $4 {print $1, $2, $4}\')" = "$(sed "s/[[:space:]]*$//" /tmp/move_plan.txt | grep -v "^$")" ] && [ -s /tmp/move_plan.txt ]')])

# ---------- 퀴즈
b.choice('샤드 16곳에 묻는 판매량 질의가 하루 수만 번이라면',
         '2번 실습처럼 "상품별 판매량" 을 샤드 16곳에 모두 묻다 보니 느린 응답 비율이 한 샤드의 열 배가 넘었습니다. 이 질의는 관리 화면에서 하루 수만 번 불리고, 몇 분 전 값이어도 괜찮습니다. '
         '가장 알맞은 개선은 무엇일까요?',
         '느린 샤드 하나를 피하는 것보다, 16곳에 묻는 일 자체를 줄일 수 있는지 생각해 보세요.',
         ['판매량을 미리 집계한 표를 한 곳에 두고 몇 분마다 갱신해서, 관리 화면은 샤드 16곳 대신 그 표만 읽는다',
          '샤드를 16곳에서 32곳으로 늘려 샤드마다 맡는 데이터를 줄이면 질의마다 느린 응답이 덜 나오게 된다',
          '질의의 시간 제한을 200ms 로 줄여서 그 안에 답하지 못한 샤드는 빼고 나머지 응답만 합쳐서 보여 준다',
          '주문을 사용자 ID 대신 상품 ID 로 다시 나눠서 판매량 질의가 늘 샤드 한 곳만 보게 데이터를 옮긴다'], 0,
         '몇 분 늦어도 되는 집계를 자주 읽으면, 집계를 미리 만들어 한 곳에 두는 것이 16곳에 묻는 일 자체를 없앱니다. '
         '샤드를 늘리면 물어야 할 곳이 늘어 느린 응답 비율이 오히려 커집니다. 늦은 샤드를 빼고 합치면 판매량이 틀린 값이 됩니다(근사값이 괜찮은 화면이라면 쓸 수 있습니다). '
         '상품 ID 로 다시 나누면 이 질의는 빨라지지만, 질의의 대부분인 "사용자의 주문 목록" 이 모든 샤드에 묻게 됩니다.')

b.fill('샤드 1의 행 가운데 새 샤드로 갈 것',
       '4번 실습처럼 `id % 4` 에서 `id % 8` 로 바꿉니다. `sh1` 에 있는 사용자 가운데 새 샤드 `sh5` 로 옮겨야 하는 행을 고르는 조건의 빈칸을 고르세요.',
       '`id % 4 = 1` 인 수를 8로 나눈 나머지가 될 수 있는 값을 떠올려 보세요.',
       'INSERT INTO sh5.users SELECT * FROM sh1.users WHERE id % 8 = {0};',
       ['5', '1', '4', '9'], [0],
       '`id % 4 = 1` 인 사용자의 `id % 8` 은 1 또는 5 입니다. 1 인 사용자는 `sh1` 에 그대로 있고, 5 인 사용자만 `sh5` 로 옮깁니다. 그래서 샤드마다 대략 절반이 옮겨 갑니다. '
       '`1` 을 고르면 남아야 할 행을 옮기고, `4` 는 `sh0` 에서 옮길 행의 조건이며, 8로 나눈 나머지는 0~7 이라 `9` 는 될 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''mariadb shop -e "SELECT ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY user_id % 8) t"
mariadb shop -e "SELECT ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY seller_id % 8) t"
mariadb shop -e "SELECT ROUND(100 * MAX(c) / SUM(c)) FROM (SELECT COUNT(*) c FROM orders WHERE created_at >= '2026-06-13' GROUP BY DATE_FORMAT(created_at, '%Y%m')) t"

# 나온 값 셋을 순서대로 적고, 가장 작은 후보를 고른다
printf 'user_id 13\\nseller_id 39\\nmonth 100\\n' > /tmp/shard_load.txt
echo user_id > /tmp/shard_key.txt

# 고르게 퍼지면 가장 바쁜 샤드도 1/8(13% 쯤)이다. 한 계정이나 판매자가 30% 를 만들면 그 키를 고른 샤드 하나가 40% 가까이 받는다. 달 단위 키는 새 주문이 모두 이번 달 샤드 하나로 가서 100% 다. 키는 질의 모양(무엇으로 찾는가)과 이 측정을 함께 보고 정한다''',
    2: EX + '''# 샤드 응답 가운데 200ms 를 넘은 비율
awk '$3 > 200 {s++} END {printf "%.1f\\n", 100 * s / NR}' /srv/lab/fanout.log

# 요청 가운데 비율: 느린 응답이 하나라도 든 요청 번호를 겹치지 않게 센다. 요청은 모두 2000개다
awk '$3 > 200 {print $1}' /srv/lab/fanout.log | sort -u | wc -l | awk '{printf "%.1f\\n", 100 * $1 / 2000}'

printf 'shard 1.0\\nrequest 15.6\\n' > /tmp/slow.txt

# 한 곳이 느릴 확률이 p 면, 16곳이 모두 빠를 확률은 (1-p)^16 이다. 1% 가 약 15% 가 된다. 여러 샤드에 걸치는 질의가 잦으면 미리 집계한 표를 한 곳에 따로 두거나, 늦은 샤드 하나에 같은 질의를 한 번 더 보내 먼저 온 답을 쓰는(hedged request) 방법을 쓴다''',
    3: '''# 0~7 가운데 무작위 버킷을 골라 키 뒤에 붙인다. 버킷마다 키가 달라 두 샤드로 나뉜다
```edit /srv/lab/like.sh
 # 좋아요 한 번. 사용: sh /srv/lab/like.sh 글번호
-k=likes:post:$1
+b=$(( $(od -An -N2 -tu2 /dev/urandom) % 8 ))
+k=likes:post:$1:$b
 redis-cli -p $(sh /srv/lab/route.sh $k) incr $k > /dev/null
```

# 버킷 8개를 각자 사는 샤드에서 읽어 더한다
```edit /srv/lab/count.sh
 # 좋아요 수 읽기. 사용: sh /srv/lab/count.sh 글번호
-k=likes:post:$1
-v=$(redis-cli -p $(sh /srv/lab/route.sh $k) get $k)
-echo ${v:-0}
+t=0
+for b in 0 1 2 3 4 5 6 7; do
+  k=likes:post:$1:$b
+  v=$(redis-cli -p $(sh /srv/lab/route.sh $k) get $k)
+  t=$((t + ${v:-0}))
+done
+echo $t
```

cd /srv/lab && for i in $(seq 40); do sh like.sh 9; done; sh count.sh 9
for p in 6451 6452; do redis-cli -p $p --scan --pattern 'likes:post:9:*'; done

# 키 하나는 샤드 하나에만 산다. 키 뒤에 버킷 번호를 붙이면 같은 글의 쓰기가 버킷 수만큼 흩어져 여러 샤드에 나뉜다. 대가는 읽을 때 버킷을 모두 모아 더해야 한다는 것이라, 쓰기가 몰리고 읽기는 덜 잦은 카운터에 맞다(읽기가 몰리면 반대로 복사본을 늘린다)''',
    5: '''cd /srv/lab && cp shardmap.txt /tmp/shardmap.old

# db5 를 12개로 두면 옮기는 조각이 가장 적다. 네 서버에서 3개씩 고른다
for s in db1 db2 db3 db4; do grep -m3 " $s$" /tmp/shardmap.old; done | sort -n > /tmp/pick.txt
cat /tmp/pick.txt

# 고른 줄 끝에 db5 를 붙이면 옮길 목록이다
sed 's/$/ db5/' /tmp/pick.txt > /tmp/move_plan.txt

# 배치표에서 그 줄들의 서버만 db5 로 바꾼다. 12줄이니 편집기로 직접 고쳐도 된다
while read n s; do sed -i "s/^$n $s$/$n db5/" shardmap.txt; done < /tmp/pick.txt
grep -v '^#' shardmap.txt | awk '{print $2}' | sort | uniq -c; diff /tmp/shardmap.old shardmap.txt | grep -c '^>'

# db5 가 받는 수가 곧 옮기는 수라, 새 서버 db5 를 12개로 두고 db1~db4 에서 3개씩(13개씩 남김) 옮기는 것이 가장 적다(12개). db5 를 13개로 두면 13개를 옮긴다
# 조각이 서버보다 훨씬 많으면 서버를 더할 때 조각 일부만 옮기면 된다. 64개를 4대 → 5대로 나누면 조각 12개(약 20%)만 옮긴다. 같은 일을 '해시 % 서버 수' 로 하면 약 80% 의 사용자가 자리를 옮긴다. 조각 수는 앞으로 늘릴 서버 수보다 넉넉하게 처음부터 정해 둔다(나중에 바꾸기 어렵다)''',
})

if __name__ == '__main__':
    preview(b)
