import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1392: 시스템 설계 단원 98(목록 나눠 보기와 ID) 쉬운 실습 3 — 퀴즈 925 뒤, 1365(실습 2) 바로 뒤(927 심화 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯"(시스템 설계 실습 비율 37.3%, 다른 비공개 분야 대부분 47% 이상),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 924·925 에서 퀴즈로만 고른 판단을 MariaDB 와 셸로 해 본다:
#   924:8(한 개 더 읽어 다음 쪽 알기, 20번째로 다음 커서), 924:4(총 건수 대신 "1000건 넘음"), 924:5·6·7(커서를 감싸고 정렬이 다른 커서 거절),
#   925:1(안쪽 번호는 그대로 두고 바깥에 보일 무작위 번호를 따로).
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep:
#   OFFSET·LIMIT 21·COUNT·FOUND_ROWS·has_more·다음 쪽·base64·커서·cursor·public·바깥·추측·주문 번호·AUTO_INCREMENT):
#   926:1·2·927:1·1705:6(Redis 정렬 집합에서 쪽 번호 대신 점수·시각:번호 커서), 506:8·657:3(DB 분야: OFFSET 을 키셋 SQL 로, 동점일 때 id),
#   1632:2(SQL 튜닝: SQL_CALC_FOUND_ROWS 를 빼고 같은 20건을 100행 안으로), 1365:1(주문 번호 차이로 주문 수 세기)·1365:2(무작위 80비트를 붙인 시간순 ID),
#   1118:3(두 샤드 AUTO_INCREMENT), 924:7(base64 빈칸).
#   겹치지 않게: 키셋 쿼리 자체는 이미 써 둔 채로 주고(506:8·926 이 다룸), 그 둘레의 API 판단만 시킨다.
#   1 쿼리 하나로 21개를 읽어 "다음 쪽 있음" 을 알고 20번째로 커서(924:8). 1632:2 는 FOUND_ROWS 튜닝이고 다음 쪽 여부는 다루지 않는다.
#   2 정확한 총 건수 대신 1001개까지만 세어 "1000+"(924:4). 3 커서를 base64 로 감싸고 정렬이 다른 커서·고친 커서는 DB 를 읽기 전에 거절(924:5·6).
#   4 외래 키가 쓰는 안쪽 번호는 두고 바깥에 보일 무작위 번호 열을 더함(925:1). 1365:2 는 새 ID 형식을 만들고, 여기는 기존 표에 바깥 번호를 덧붙인다.
# 샌드박스 linux-db(etude-linux-db: MariaDB 10.6, sh=dash, base64·od, python3 없음). DB 는 setup 이 DBUP 로 띄운다. 학습자는 root(소켓 인증).
#   `mariadb DB -e "SELECT ..."` 한 번은 Com_select 를 1 늘린다(접속 때 따로 SELECT 를 보내지 않음, 확인함). 채점은 이 값과 Handler_read_* 의 차이로 읽은 양을 본다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
SEL = "sel() { mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Com_select'\" | cut -f2; }; "
RD = "rd() { mariadb -N -e \"SHOW GLOBAL STATUS WHERE Variable_name IN ('Handler_read_next','Handler_read_rnd_next','Handler_read_prev')\" | awk '{ s += $2 } END { print s }'; }; "

# 글 표: 같은 초에 올라온 글이 많다(쪽 경계에 걸리게). likes 는 좋아요 수
POSTS = ("mariadb -e \"DROP DATABASE IF EXISTS board; CREATE DATABASE board; USE board; "
         "CREATE TABLE posts (id INT PRIMARY KEY, created INT NOT NULL, likes INT NOT NULL, title VARCHAR(40) NOT NULL, KEY k_created (created, id), KEY k_likes (likes, id)) ENGINE=InnoDB; "
         "INSERT INTO posts SELECT seq, 1765000000 + seq DIV 3 * 7, (seq * 37) % 50, CONCAT('post', seq) FROM seq_1_to_500;\"")

b = SetBuilder(1392, '목록 나눠 보기와 ID 실습 3: 건수를 세는 다음 쪽, 첫 쪽을 늦추는 총 건수, 앱이 만들어 붙이는 커서, 주문 번호를 대신할 바깥 번호',
               '앞 퀴즈에서 고른 판단을 MariaDB 와 셸로 해 봅니다. 한 개 더 읽어 다음 쪽이 있는지 알고, 총 건수 대신 1000건까지만 세고, '
               '커서를 감싸 정렬이 다른 커서를 거절하고, 외래 키가 쓰는 주문 번호는 두고 바깥에 보일 무작위 번호를 따로 둡니다.',
               'linux-db', '시스템 설계', 98, 0, '📄',
               [{"title": "MariaDB LIMIT", "url": "https://mariadb.com/kb/en/limit/"},
                {"title": "MariaDB Server Status Variables (Com_select, Handler_read_next)", "url": "https://mariadb.com/kb/en/server-status-variables/"},
                {"title": "GNU coreutils: base64", "url": "https://www.gnu.org/software/coreutils/manual/html_node/base64-invocation.html"},
                {"title": "MariaDB ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"}], 1392)
b.use_case = '목록 API 의 다음 쪽 표시와 총 건수를 가볍게 만들고, 커서를 앱이 손대지 못하게 하고, 바깥에 드러나는 주문 번호를 바꿀 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 한 개 더 읽어 다음 쪽
D1 = '/srv/lab/p1'
PAGE1 = '''#!/bin/sh
# 새 글 목록 API(흉내). 사용: page.sh [커서]   커서는 앞 쪽 응답의 next 줄 값("작성시각:글번호")
# 출력: 글마다 "글번호 제목" 한 줄(최신순 20개), 그다음 "total 전체글수", 다음 쪽이 있으면 "next 커서"
DB="mariadb -N board"
W="1=1"
if [ -n "$1" ]; then ts=${1%%:*}; id=${1#*:}; W="(created < $ts OR (created = $ts AND id < $id))"; fi
total=$($DB -e "SELECT COUNT(*) FROM posts")                 # 맨 아래 "전체 n건"
left=$($DB -e "SELECT COUNT(*) FROM posts WHERE $W")         # 커서 뒤에 남은 글 수 -> 다음 쪽이 있는지
$DB -e "SELECT id, title, created FROM posts WHERE $W ORDER BY created DESC, id DESC LIMIT 20" > /tmp/page.$$
cut -f1,2 /tmp/page.$$ | tr '\\t' ' '
echo "total $total"
if [ "$left" -gt 20 ]; then echo "next $(tail -n 1 /tmp/page.$$ | awk '{ print $3 ":" $1 }')"; fi
rm -f /tmp/page.$$
'''
S1 = DBUP + '; ' + POSTS + '; ' + up('p1', [('page.sh', PAGE1)])
SOL1 = f'''cd {D1}; ./page.sh | tail -n 3
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"; ./page.sh > /dev/null; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"   # 한 쪽에 SELECT 3번
cat > {D1}/page.sh <<'EOF'
#!/bin/sh
# 새 글 목록 API(흉내). 사용: page.sh [커서]   커서는 앞 쪽 응답의 next 줄 값("작성시각:글번호")
# 출력: 글마다 "글번호 제목" 한 줄(최신순 20개), 그다음 "more yes|no", 다음 쪽이 있으면 "next 커서"
DB="mariadb -N board"
W="1=1"
if [ -n "$1" ]; then ts=${{1%%:*}}; id=${{1#*:}}; W="(created < $ts OR (created = $ts AND id < $id))"; fi
$DB -e "SELECT id, title, created FROM posts WHERE $W ORDER BY created DESC, id DESC LIMIT 21" > /tmp/page.$$   # 한 개 더 읽는다
head -n 20 /tmp/page.$$ | cut -f1,2 | tr '\\t' ' '
if [ "$(wc -l < /tmp/page.$$)" -gt 20 ]; then
  echo "more yes"
  echo "next $(sed -n 20p /tmp/page.$$ | awk '{{ print $3 ":" $1 }}')"     # 보여 준 마지막(20번째) 글로 커서를 만든다
else
  echo "more no"
fi
rm -f /tmp/page.$$
EOF
./page.sh | tail -n 2; c=$(./page.sh | sed -n 's/^next //p'); ./page.sh $c | head -n 3
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"; ./page.sh > /dev/null; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"

# 다음 쪽이 있는지는 한 쪽보다 하나 더 읽어 보면 건수를 세지 않고 안다(21번째가 있으면 다음 쪽이 있다)
# 다음 커서는 보여 준 마지막 글(20번째)로 만들어야 21번째 글이 다음 쪽의 첫 글로 나온다
# 전체 건수 COUNT(*) 는 필터에 맞는 행을 모두 읽어서, 목록 20개보다 훨씬 오래 걸리고 DB 를 붙잡는다'''
# 채점용 데이터: 글 수 N 을 바꿔 가며(딱 맞아떨어지는 40, 하나 넘는 41, 그 밖) 같은 초 글이 많게 다시 채운다
FILL1 = ('mariadb board -e "DELETE FROM posts; INSERT INTO posts SELECT seq, 1766000000 + (seq * 7 + $r % 5) DIV 20, 0, CONCAT(\'t$r-\', seq) FROM seq_1_to_$N"; ')
WALK1 = ('i=0; c=""; : > /tmp/.p1_ids; ok=1; while [ $i -lt 10 ]; do i=$((i+1)); s0=$(sel); timeout 5 $D/page.sh $c > /tmp/.p1_out 2>/dev/null; s1=$(sel); '
         '[ $((s1 - s0)) = 1 ] || ok=0; n=$(grep -c "^[0-9][0-9]* t$r-" /tmp/.p1_out); [ "$n" -le 20 ] || ok=0; '
         'grep "^[0-9][0-9]* t$r-" /tmp/.p1_out | cut -d" " -f1 >> /tmp/.p1_ids; tail -n 2 /tmp/.p1_out > /tmp/.p1_tail; '
         'c=$(sed -n "s/^next //p" /tmp/.p1_out); '
         'if [ -n "$c" ]; then grep -qx "more yes" /tmp/.p1_out || ok=0; [ "$n" = 20 ] || ok=0; else grep -qx "more no" /tmp/.p1_out || ok=0; break; fi; done; '
         'EXP=$(mariadb -N board -e "SELECT id FROM posts ORDER BY created DESC, id DESC" | tr "\\n" " "); GOT=$(tr "\\n" " " < /tmp/.p1_ids); ')
G1 = RND + SEL + f'D={D1}; '
b.nt('다음 쪽이 있는지 알려고 쪽마다 전체 건수를 센다',
     f'새 글 목록 API `{D1}/page.sh [커서]` 는 한 쪽에 최신순 20개를 주고, 맨 아래에 `total 전체글수` 와 다음 쪽 커서(`next 작성시각:글번호`)를 붙입니다. '
     '다음 쪽이 있는지 알려고 **커서 뒤에 남은 글 수를 COUNT 로 세고**, 화면의 전체 건수도 따로 세어서 한 쪽에 DB 를 세 번 읽습니다. '
     '기획과 이야기해 보니 화면에는 전체 건수 없이 "다음 쪽이 있는지" 만 있으면 됩니다. 커서 조건과 정렬은 이미 맞게 돼 있습니다(DB `board`, 표 `posts`).\n\n'
     f'- 지금 상태 확인: `cd {D1}; ./page.sh | tail -n 3; mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Com_select\'"; ./page.sh > /dev/null; '
     'mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Com_select\'"` (`Com_select` 는 서버가 지금까지 처리한 SELECT 수라, 두 값의 차이가 한 쪽에 읽은 횟수입니다)\n\n'
     '`page.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 한 번 부를 때 DB 에 SELECT 를 **한 번만** 보냅니다(COUNT 없음).\n'
     '- 출력: 글마다 `글번호 제목` 한 줄(최대 20개), 그다음 다음 쪽이 있으면 `more yes` 와 `next 커서` 두 줄, 없으면 `more no` 한 줄. `total` 줄은 없앱니다.\n'
     '- 다음 쪽이 있다는 것은 이 쪽 20개 뒤에 글이 하나라도 더 있다는 뜻입니다. 커서 모양(`작성시각:글번호`)은 그대로입니다.\n\n'
     '- 남은 글을 세는 일을 한 문장 안에 숨기는 것(서브쿼리의 `COUNT`, `COUNT(*) OVER ()`)도 셈입니다. 한 쪽을 줄 때 DB 가 읽는 행은 그 쪽 둘레(수십 행)여야 합니다.\n\n'
     '채점은 글 수를 여러 가지로 바꿔(20의 배수 포함) 첫 쪽부터 `next` 를 따라가며, 모든 글이 순서대로 한 번씩 나오는지와 쪽마다 SELECT 수, '
     '둘째 쪽을 줄 때 읽은 행 수(`Handler_read_next` 등의 차이)를 봅니다.',
     '`LIMIT 20` 을 하나 늘려 읽으면, 받은 줄 수가 21 인지로 다음 쪽이 있는지 알 수 있습니다. 화면에는 앞의 20줄만(`head -n 20`) 보여 주세요. '
     '다음 커서를 몇 번째 줄로 만들어야 다음 쪽 첫 글이 빠지지 않는지 생각해 보세요(`sed -n 20p 파일` 은 20번째 줄만 찍습니다).',
     SOL1, S1,
     [chk('모든 글이 순서대로 한 번씩 나오고, 마지막 쪽은 more no 로 끝난다',
          G1 + 'for N in 40 41 $((45 + r % 30)); do ' + FILL1 + WALK1 + '[ $ok = 1 ] && [ "$GOT" = "$EXP" ] || { echo "N=$N"; exit 1; }; done'),
      chk('쪽마다 DB 를 한 번만, 그 쪽 둘레만 읽는다',
          G1 + RD + 'N=$((300 + r % 50)); ' + FILL1 + 's0=$(sel); timeout 5 $D/page.sh > /tmp/.p1_out 2>/dev/null; s1=$(sel); c=$(sed -n "s/^next //p" /tmp/.p1_out); '
          'a=$(rd); timeout 5 $D/page.sh $c > /dev/null 2>&1; z=$(rd); s2=$(sel); '
          '[ -n "$c" ] && [ $((s1 - s0)) = 1 ] && [ $((s2 - s1)) = 1 ] && [ $((z - a)) -le 100 ] && ! grep -q "^total" /tmp/.p1_out')])

# ---------------------------------------------------------------- 2 1000건까지만 세기
D2 = '/srv/lab/p2'
COUNT2 = '''#!/bin/sh
# 주문 관리 화면 맨 아래의 "총 n건". 사용: count.sh 상태    출력: total 건수
mariadb -N shop -e "SELECT CONCAT('total ', COUNT(*)) FROM orders WHERE status = '$1'"
'''
SHOP2 = ("mariadb -e \"DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
         "CREATE TABLE orders (id INT PRIMARY KEY, status VARCHAR(20) NOT NULL, amount INT NOT NULL, KEY k_status (status)) ENGINE=InnoDB; "
         "INSERT INTO orders SELECT seq, CASE WHEN seq % 100 = 0 THEN 'refund' WHEN seq % 7919 = 0 THEN 'hold' ELSE 'paid' END, seq % 90000 + 1000 FROM seq_1_to_80000;\"")
S2 = DBUP + '; ' + SHOP2 + '; ' + up('p2', [('count.sh', COUNT2)])
SOL2 = f'''cd {D2}; ./count.sh paid; ./count.sh refund; ./count.sh hold
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./count.sh paid; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"   # 7만 행 넘게 읽는다
cat > {D2}/count.sh <<'EOF'
#!/bin/sh
# 주문 관리 화면 맨 아래의 "총 n건". 사용: count.sh 상태    출력: total 건수 (1000건이 넘으면 total 1000+)
n=$(mariadb -N shop -e "SELECT COUNT(*) FROM (SELECT 1 FROM orders WHERE status = '$1' LIMIT 1001) t")   # 1001개까지만 읽는다
if [ "$n" -gt 1000 ]; then echo "total 1000+"; else echo "total $n"; fi
EOF
./count.sh paid; ./count.sh refund; ./count.sh hold
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./count.sh paid; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"

# 정확한 총 건수는 조건에 맞는 행을 모두 읽어야 알 수 있어, 건수가 클수록 오래 걸리고 DB 를 붙잡는다
# 화면에는 "아주 많다" 만 있으면 되니, 한도보다 하나 더(1001개)까지만 읽고 넘으면 "1000+" 로 보여 준다
# 1000건 이하는 다 읽어도 1000행이라, 작은 조건은 지금처럼 정확한 수가 나온다'''
RD2 = RD
G2 = (RND + RD2 + f'D={D2}; ST=s$r; ')
INS2 = 'mariadb shop -e "DELETE FROM orders WHERE id > 100000; INSERT INTO orders SELECT 100000 + seq, \'$ST\', 1000 FROM seq_1_to_$K"; '
b.nt('맨 아래 "총 79,190건" 때문에 주문 목록 첫 쪽이 느리다',
     f'주문 관리 화면 맨 아래에 그 상태의 총 주문 수를 보여 주는 `{D2}/count.sh 상태` 가 `COUNT(*)` 로 조건에 맞는 주문을 모두 셉니다(DB `shop`, 표 `orders`, `status` 에 인덱스 있음). '
     '주문이 많은 상태에서는 몇만 행을 읽느라 목록보다 훨씬 오래 걸립니다. 기획과 이야기해 보니 정확한 수는 1000건까지만 의미가 있고, 그보다 많으면 "아주 많다" 로 충분합니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; ./count.sh paid; ./count.sh refund; ./count.sh hold; mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Handler_read_next\'"; ./count.sh paid; '
     'mariadb -N -e "SHOW GLOBAL STATUS LIKE \'Handler_read_next\'"` (`Handler_read_next` 는 인덱스를 따라 다음 행을 읽은 횟수라, 두 값의 차이가 읽은 양입니다)\n\n'
     '`count.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 그 상태의 주문이 1000건 이하면 지금처럼 `total 정확한수`(0 이면 `total 0`), 1000건을 넘으면 `total 1000+` 를 찍습니다.\n'
     '- 주문이 아무리 많아도 DB 가 읽는 행이 주문 수만큼 늘지 않게, 1001개까지만 읽고 멈추게 합니다.\n\n'
     '채점은 처음 보는 상태로 999·1000·1001·3000건 등을 넣어 보고, 많은 쪽을 셀 때 읽은 행 수를 봅니다.',
     '`LIMIT` 은 바깥 SELECT 의 결과를 자르므로 `SELECT COUNT(*) ... LIMIT 1001` 로는 세는 양이 줄지 않습니다. '
     '먼저 행을 1001개까지만 고르는 쿼리를 만들고(`SELECT 1 FROM orders WHERE ... LIMIT 1001`), 그 결과를 감싸 세어 보세요(`SELECT COUNT(*) FROM (...) t`).',
     SOL2, S2,
     [chk('1000건 이하는 정확히, 넘으면 1000+ 로 찍는다',
          G2 + 'ok=1; for K in 0 7 999 1000 1001 3000; do if [ $K = 0 ]; then mariadb shop -e "DELETE FROM orders WHERE id > 100000"; else ' + INS2 + 'fi; '
          'o=$(timeout 5 $D/count.sh $ST 2>/dev/null); if [ $K -gt 1000 ]; then e="total 1000+"; else e="total $K"; fi; [ "$o" = "$e" ] || { ok=0; echo "K=$K got=$o"; }; done; '
          'mariadb shop -e "DELETE FROM orders WHERE id > 100000"; [ $ok = 1 ]'),
      chk('주문이 아주 많아도 다 읽지 않고 멈춘다',
          G2 + 'K=$((20000 + r % 5000)); ' + INS2 + 'a=$(rd); o=$(timeout 5 $D/count.sh $ST 2>/dev/null); z=$(rd); '
          'mariadb shop -e "DELETE FROM orders WHERE id > 100000"; [ "$o" = "total 1000+" ] && [ $((z - a)) -le 3000 ]')])

# ---------------------------------------------------------------- 3 감싼 커서, 정렬이 다른 커서 거절
D3 = '/srv/lab/p3'
LIST3 = '''#!/bin/sh
# 글 목록 API(흉내). 사용: list.sh new|top [커서]
#   new = 최신순(작성시각, 글번호), top = 좋아요순(좋아요 수, 글번호). 커서는 앞 쪽 응답의 next 줄 값 "정렬값:글번호"
# 출력: 글마다 "글번호 제목" 한 줄(20개), 다음 쪽이 있으면 "next 커서"
case "$1" in new) K=created ;; top) K=likes ;; *) echo "bad sort"; exit 2 ;; esac
W="1=1"
if [ -n "$2" ]; then v=${2%%:*}; id=${2#*:}; W="($K < $v OR ($K = $v AND id < $id))"; fi
mariadb -N board -e "SELECT id, title, $K FROM posts WHERE $W ORDER BY $K DESC, id DESC LIMIT 21" > /tmp/list.$$
head -n 20 /tmp/list.$$ | cut -f1,2 | tr '\\t' ' '
if [ "$(wc -l < /tmp/list.$$)" -gt 20 ]; then echo "next $(sed -n 20p /tmp/list.$$ | awk '{ print $3 ":" $1 }')"; fi
rm -f /tmp/list.$$
'''
S3 = DBUP + '; ' + POSTS + '; ' + up('p3', [('list.sh', LIST3)])
SOL3 = f'''cd {D3}; ./list.sh new | tail -n 1; ./list.sh top | tail -n 1
c=$(./list.sh new | sed -n 's/^next //p'); ./list.sh top $c | head -n 3     # 최신순 커서를 좋아요순에 붙이면 엉뚱한 목록이 나온다
cat > {D3}/list.sh <<'EOF'
#!/bin/sh
# 글 목록 API(흉내). 사용: list.sh new|top [커서]
#   new = 최신순(작성시각, 글번호), top = 좋아요순(좋아요 수, 글번호). 커서는 앞 쪽 응답의 next 줄 값(앱은 열어 보지 않고 그대로 돌려준다)
# 출력: 글마다 "글번호 제목" 한 줄(20개), 다음 쪽이 있으면 "next 커서"
case "$1" in new) K=created ;; top) K=likes ;; *) echo "bad sort"; exit 2 ;; esac
W="1=1"
if [ -n "$2" ]; then
  raw=$(printf '%s' "$2" | base64 -d 2>/dev/null) || {{ echo "bad cursor"; exit 2; }}
  s=$(echo "$raw" | cut -d: -f1); v=$(echo "$raw" | cut -d: -f2); id=$(echo "$raw" | cut -d: -f3)
  [ "$raw" = "$s:$v:$id" ] && [ "$s" = "$1" ] || {{ echo "bad cursor"; exit 2; }}          # 다른 정렬의 커서는 받지 않는다
  case "$v$id" in ''|*[!0-9]*) echo "bad cursor"; exit 2 ;; esac                         # 숫자가 아니면 DB 를 읽지 않는다
  [ -n "$v" ] && [ -n "$id" ] || {{ echo "bad cursor"; exit 2; }}
  W="($K < $v OR ($K = $v AND id < $id))"
fi
mariadb -N board -e "SELECT id, title, $K FROM posts WHERE $W ORDER BY $K DESC, id DESC LIMIT 21" > /tmp/list.$$
head -n 20 /tmp/list.$$ | cut -f1,2 | tr '\\t' ' '
if [ "$(wc -l < /tmp/list.$$)" -gt 20 ]; then
  echo "next $(sed -n 20p /tmp/list.$$ | awk -v s=$1 '{{ printf "%s:%s:%s", s, $3, $1 }}' | base64 -w0)"
fi
rm -f /tmp/list.$$
EOF
c=$(./list.sh new | sed -n 's/^next //p'); echo $c; echo $c | base64 -d; echo
./list.sh new $c | head -n 2; ./list.sh top $c; echo "exit $?"; ./list.sh new 1765000700:12; echo "exit $?"

# 커서가 읽히는 모양이면 앱이 쪼개 읽고 직접 만들어 보내게 되어, 서버가 커서 모양을 바꾸면 그 앱들이 깨진다
# base64 로 감싸면 앱에게는 의미 없는 글자로 보인다(누구나 풀 수는 있으니 서버는 돌려받은 값을 다시 검사하고 숨길 값은 넣지 않는다)
# 커서 안에 그것을 만든 정렬을 함께 넣고, 요청의 정렬과 다르면 DB 를 읽기 전에 거절한다'''
G3 = RND + SEL + f'D={D3}; '
ENC3 = 'enc() { printf "%s" "$1" | base64 -w0; }; '
b.nt('앱이 커서를 쪼개 고쳐 보내고, 최신순 커서를 좋아요순에 붙인다',
     f'글 목록 API `{D3}/list.sh new|top [커서]` 는 다음 쪽 커서를 `정렬값:글번호`(예: `1765000700:12`) 그대로 내려줍니다. '
     '그러자 일부 앱이 커서를 쪼개 시각을 바꿔 보내고, 어떤 앱은 최신순(`new`)에서 받은 커서를 좋아요순(`top`) 요청에 그대로 붙여 엉뚱한 목록을 받았습니다. '
     '앞으로 커서 안의 모양은 서버가 바꿀 수 있어야 합니다(DB `board`, 표 `posts`).\n\n'
     f'- 지금 상태 확인: `cd {D3}; ./list.sh new | tail -n 1; c=$(./list.sh new | sed -n \'s/^next //p\'); ./list.sh top $c | head -n 3`\n\n'
     '`list.sh` 를 고쳐 다음을 지키게 하세요. 정렬과 쪽 나누기 쿼리는 그대로 씁니다.\n\n'
     '- 내려주는 커서는 `정렬:정렬값:글번호`(예: `new:1765000700:12`)를 base64 로 감싼 한 줄입니다(`next` 뒤에 줄바꿈 없이).\n'
     '- 받은 커서를 풀어서, 모양이 `정렬:숫자:숫자` 가 아니거나 정렬이 요청과 다르거나 풀리지 않으면 **DB 를 읽지 않고** `bad cursor` 를 찍고 종료 코드 2 로 끝냅니다. '
     '감싸지 않은 옛 커서(`1765000700:12`)도 거절합니다.\n\n'
     '`printf \'%s\' 글 | base64 -w0` 은 글을 줄바꿈 없이 base64 로 감싸고, `base64 -d` 는 되돌립니다(풀 수 없는 글이면 종료 코드가 0 이 아님). '
     '채점은 첫 쪽부터 커서를 따라가 보고, 다른 정렬의 커서·고친 커서·옛 커서를 넣어 DB 를 읽었는지(`Com_select`)도 봅니다.',
     '풀린 값은 `cut -d: -f1` 처럼 `:` 로 나눠 꺼낼 수 있습니다. 나눈 조각을 다시 `$s:$v:$id` 로 이어 붙인 것이 풀린 값과 같은지 보면 조각 수가 맞는지 알 수 있고, '
     '숫자인지는 `case "$v" in \'\'|*[!0-9]*) 거절 ;; esac` 로 봅니다. 감싸는 쪽은 `awk` 로 `정렬:값:번호` 를 만든 뒤 `base64 -w0` 에 넘기면 됩니다.',
     SOL3, S3,
     [chk('감싼 커서로 두 정렬 모두 첫 쪽부터 끝까지 이어진다',
          G3 + 'ok=1; for S in new top; do case $S in new) K=created;; top) K=likes;; esac; '
          'mariadb board -e "UPDATE posts SET likes = (id * 7 + $r) % 40"; c=""; : > /tmp/.p3_ids; i=0; while [ $i -lt 30 ]; do i=$((i+1)); '
          'timeout 5 $D/list.sh $S $c > /tmp/.p3_out 2>/dev/null || { ok=0; break; }; grep "^[0-9][0-9]* post" /tmp/.p3_out | cut -d" " -f1 >> /tmp/.p3_ids; '
          'c=$(sed -n "s/^next //p" /tmp/.p3_out); [ -z "$c" ] && break; '
          'last=$(grep "^[0-9][0-9]* post" /tmp/.p3_out | tail -n 1 | cut -d" " -f1); v=$(mariadb -N board -e "SELECT $K FROM posts WHERE id = $last"); '
          '[ "$(printf "%s" "$c" | base64 -d 2>/dev/null)" = "$S:$v:$last" ] || ok=0; done; '
          'EXP=$(mariadb -N board -e "SELECT id FROM posts ORDER BY $K DESC, id DESC" | tr "\\n" " "); GOT=$(tr "\\n" " " < /tmp/.p3_ids); '
          '[ "$GOT" = "$EXP" ] || ok=0; done; mariadb board -e "UPDATE posts SET likes = (id * 37) % 50"; [ $ok = 1 ]'),
      chk('다른 정렬의 커서와 고치거나 감싸지 않은 커서는 DB 를 읽지 않고 거절한다',
          G3 + ENC3 + 'v=$((1765000000 + r % 900)); lv=$((10 + r % 30)); id=$((100 + r % 300)); ok=0; n=0; '
          'for C in $(enc "top:${lv}x:$id") $(enc top:$lv) $(enc top:$lv:$id:9) $(enc "top:0 OR 1=1:1") $(enc new:$v:$id) "$lv:$id" "%%%"; do n=$((n+1)); s0=$(sel); '
          'o=$(timeout 5 $D/list.sh top "$C" 2>/dev/null); rc=$?; s1=$(sel); [ "$o" = "bad cursor" ] && [ $rc = 2 ] && [ $s1 = $s0 ] && ok=$((ok+1)); done; '
          's0=$(sel); o=$(timeout 5 $D/list.sh new $(enc top:30:$id) 2>/dev/null); rc=$?; s1=$(sel); '
          '[ "$o" = "bad cursor" ] && [ $rc = 2 ] && [ $s1 = $s0 ] && [ $ok = $n ]'),
      chk('맞는 커서는 그 정렬의 다음 쪽을 준다',
          G3 + ENC3 + 'v=$((10 + r % 30)); id=$((100 + r % 300)); o=$(timeout 5 $D/list.sh top $(enc top:$v:$id) 2>/dev/null | grep "^[0-9][0-9]* post" | cut -d" " -f1 | tr "\\n" " "); '
          'e=$(mariadb -N board -e "SELECT id FROM posts WHERE likes < $v OR (likes = $v AND id < $id) ORDER BY likes DESC, id DESC LIMIT 20" | tr "\\n" " "); [ -n "$e" ] && [ "$o" = "$e" ]')])

# ---------------------------------------------------------------- 4 바깥에 보일 번호 따로
D4 = '/srv/lab/p4'
VIEW4 = '''#!/bin/sh
# 주문 상세 화면(/orders/번호). 사용: view.sh 번호    출력: "사용자 금액" 또는 "not found"
o=$(mariadb -N mall -e "SELECT CONCAT(user, ' ', amount) FROM orders WHERE id = '$1'")
[ -n "$o" ] && echo "$o" || echo "not found"
'''
NEW4 = '''#!/bin/sh
# 주문을 만들고 손님에게 보여 줄 주문 번호를 찍는다. 사용: new_order.sh 사용자 금액
mariadb -N mall -e "INSERT INTO orders (user, amount) VALUES ('$1', $2); SELECT LAST_INSERT_ID();"
'''
MALL4 = ("mariadb -e \"DROP DATABASE IF EXISTS mall; CREATE DATABASE mall; USE mall; "
         "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, user VARCHAR(20) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB AUTO_INCREMENT=1048001; "
         "CREATE TABLE order_items (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, item VARCHAR(20) NOT NULL, "
         "CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders (id)) ENGINE=InnoDB; "
         "INSERT INTO orders (user, amount) SELECT CONCAT('u', seq % 37), 1000 + seq * 13 % 9000 FROM seq_1_to_240; "
         "INSERT INTO order_items (order_id, item) SELECT id, CONCAT('item', id % 11) FROM orders; "
         "INSERT INTO order_items (order_id, item) SELECT id, 'gift' FROM orders WHERE id % 3 = 0;\"; "
         "mariadb -N mall -e 'SELECT COUNT(*), SUM(order_id) FROM order_items' > /var/tmp/.lab_p4_items")
S4 = DBUP + '; ' + MALL4 + '; ' + up('p4', [('view.sh', VIEW4), ('new_order.sh', NEW4)])
SOL4 = f'''cd {D4}; ./new_order.sh mina 5000; ./new_order.sh mina 7000; ./view.sh 1048241      # 번호 차이가 그 사이 주문 수다
mariadb mall -e "SHOW CREATE TABLE order_items\\G" | grep FOREIGN
mariadb mall -e "ALTER TABLE orders ADD COLUMN public_no CHAR(16) NULL"
for id in $(mariadb -N mall -e "SELECT id FROM orders WHERE public_no IS NULL"); do
  mariadb mall -e "UPDATE orders SET public_no = '$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n')' WHERE id = $id"
done
mariadb mall -e "ALTER TABLE orders MODIFY public_no CHAR(16) NOT NULL, ADD UNIQUE KEY uq_public_no (public_no)"
cat > {D4}/new_order.sh <<'EOF'
#!/bin/sh
# 주문을 만들고 손님에게 보여 줄 주문 번호(바깥 번호)를 찍는다. 사용: new_order.sh 사용자 금액
p=$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n')            # 무작위 64비트 = 16진수 16자리
mariadb -N mall -e "INSERT INTO orders (user, amount, public_no) VALUES ('$1', $2, '$p')" && echo "$p"
EOF
cat > {D4}/view.sh <<'EOF'
#!/bin/sh
# 주문 상세 화면(/orders/바깥번호). 사용: view.sh 바깥번호    출력: "사용자 금액" 또는 "not found"
o=$(mariadb -N mall -e "SELECT CONCAT(user, ' ', amount) FROM orders WHERE public_no = '$1'")
[ -n "$o" ] && echo "$o" || echo "not found"
EOF
p=$(./new_order.sh mina 5000); echo $p; ./view.sh $p; ./view.sh 1048241
mariadb mall -e "SELECT id, public_no FROM orders ORDER BY id DESC LIMIT 3"

# 연속 번호는 두 번호의 차이가 그 사이에 만든 수라, 바깥에 보이면 하루 주문 수가 드러난다
# 안쪽 연결(외래 키)은 그대로 id 를 쓰고, 바깥에 보이는 번호만 무작위로 따로 두면 표 수십 개를 고치지 않아도 된다
# 무작위 값은 /dev/urandom 에서 받는다. 겹치면 안 되니 유일 인덱스를 걸고, 기존 주문도 모두 채운 뒤 NOT NULL 로 바꾼다'''
G4 = (RND + f'D={D4}; md5ok() {{ [ "$(mariadb -N mall -e \'SELECT COUNT(*), SUM(order_id) FROM order_items\')" = "$(cat /var/tmp/.lab_p4_items)" ]; }}; ')
b.nt('경쟁사가 주문 번호 두 개의 차이로 하루 주문 수를 알아냈다',
     f'쇼핑몰의 주문 상세 주소가 `/orders/1048213` 처럼 자동 증가 주문 번호(`orders.id`)를 그대로 씁니다(`{D4}/view.sh 번호`, 주문을 만드는 `new_order.sh 사용자 금액` 은 이 번호를 손님에게 보여 줍니다). '
     '경쟁사가 아침과 저녁에 한 번씩 주문해 두 번호의 차이로 하루 주문 수를 알아냈습니다. 그런데 이 번호는 `order_items` 같은 다른 표가 외래 키로 쓰고 있어 바꾸기 어렵습니다(DB `mall`).\n\n'
     f'- 지금 상태 확인: `cd {D4}; ./new_order.sh mina 5000; ./new_order.sh mina 7000; mariadb mall -e "SHOW CREATE TABLE order_items\\G" | grep FOREIGN`\n\n'
     '안쪽 번호는 그대로 두고, 바깥에 보일 번호를 따로 두세요.\n\n'
     '- `orders` 에 열 `public_no` 를 더합니다: 16진수 소문자 16자리(무작위 64비트), 비어 있지 않음(NOT NULL), 이름이 `uq_public_no` 인 유일 인덱스. 이미 있는 주문도 모두 채웁니다.\n'
     '- `new_order.sh`: 새 주문마다 `/dev/urandom` 에서 받은 무작위 값을 `public_no` 로 넣고, 손님에게는 그 값만 찍습니다.\n'
     '- `view.sh 바깥번호`: `public_no` 로 찾습니다. 안쪽 번호(`id`)로는 찾지 못해야(`not found`) 합니다.\n'
     '- `orders.id` 와 `order_items` 의 외래 키·행은 그대로 둡니다.\n\n'
     '`od -An -N8 -tx1 /dev/urandom | tr -d \' \\n\'` 는 무작위 8바이트를 16진수 16자리로 찍습니다. '
     '열을 NOT NULL 로 더하면 기존 행에 값을 넣을 수 없으니, 먼저 비워 둘 수 있게 더하고 채운 뒤 바꾸세요.',
     '기존 주문을 채울 때는 `UPDATE ... SET public_no = \'값\' WHERE id = 번호` 를 주문마다 다른 값으로 해야 합니다. '
     '`for id in $(mariadb -N mall -e "SELECT id FROM orders WHERE public_no IS NULL"); do ...; done` 처럼 돌리면 됩니다. '
     '다 채운 뒤 `ALTER TABLE orders MODIFY 열 정의, ADD UNIQUE KEY 이름 (열)` 로 NOT NULL 과 유일 인덱스를 함께 걸 수 있습니다.',
     SOL4, S4,
     [chk('모든 주문에 서로 다른 16자리 바깥 번호가 있고, 겹침과 빈 값을 DB 가 막는다',
          G4 + 'n=$(mariadb -N mall -e "SELECT COUNT(*) FROM orders"); '
          'good=$(mariadb -N mall -e "SELECT COUNT(DISTINCT public_no) FROM orders WHERE public_no REGEXP \'^[0-9a-f]{16}$\' AND BINARY public_no = BINARY LOWER(public_no)"); '
          'nn=$(mariadb -N mall -e "SELECT IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=\'mall\' AND TABLE_NAME=\'orders\' AND COLUMN_NAME=\'public_no\'"); '
          'uq=$(mariadb -N mall -e "SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=\'mall\' AND TABLE_NAME=\'orders\' AND INDEX_NAME=\'uq_public_no\' AND NON_UNIQUE=0 AND COLUMN_NAME=\'public_no\' AND SEQ_IN_INDEX=1"); '
          'nc=$(mariadb -N mall -e "SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=\'mall\' AND TABLE_NAME=\'orders\' AND INDEX_NAME=\'uq_public_no\'"); '
          'seqish=$(mariadb -N mall -e "SELECT COUNT(*) FROM orders a JOIN orders b ON b.id = a.id + 1 WHERE CONV(b.public_no, 16, 10) - CONV(a.public_no, 16, 10) BETWEEN 0 AND 1000"); '
          '[ "$n" -ge 240 ] && [ "$good" = "$n" ] && [ "$nn" = NO ] && [ "$uq" = 1 ] && [ "$nc" = 1 ] && [ "$seqish" -le 1 ]'),
      chk('안쪽 번호와 외래 키는 그대로다',
          G4 + 'fk=$(mariadb -N mall -e "SELECT COUNT(*) FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=\'mall\' AND TABLE_NAME=\'order_items\' AND REFERENCED_TABLE_NAME=\'orders\'"); '
          'pk=$(mariadb -N mall -e "SELECT CONCAT(MIN(id), \' \', COLUMN_TYPE, \' \', EXTRA) FROM orders, information_schema.COLUMNS WHERE TABLE_SCHEMA=\'mall\' AND TABLE_NAME=\'orders\' AND COLUMN_NAME=\'id\' GROUP BY COLUMN_TYPE, EXTRA"); '
          'md5ok && [ "$fk" = 1 ] && [ "$pk" = "1048001 int(11) auto_increment" ]'),
      chk('새 주문은 무작위 바깥 번호만 알려 주고, 화면은 그 번호로만 열린다',
          G4 + 'U=w$r; A=$((1000 + r % 9000)); p1=$(timeout 5 $D/new_order.sh $U $A 2>/dev/null); p2=$(timeout 5 $D/new_order.sh $U $((A + 1)) 2>/dev/null); '
          'id1=$(mariadb -N mall -e "SELECT id FROM orders WHERE user = \'$U\' AND amount = $A"); '
          'v1=$(timeout 5 $D/view.sh "$p1" 2>/dev/null); v2=$(timeout 5 $D/view.sh "$id1" 2>/dev/null); v3=$(timeout 5 $D/view.sh "0123456789abcdef" 2>/dev/null); '
          'db1=$(mariadb -N mall -e "SELECT public_no FROM orders WHERE id = ${id1:-0}"); '
          'mariadb mall -e "DELETE FROM orders WHERE user = \'$U\'"; '
          'echo "$p1" | grep -qx "[0-9a-f]\\{16\\}" && echo "$p2" | grep -qx "[0-9a-f]\\{16\\}" && [ "$p1" != "$p2" ] && [ "$db1" = "$p1" ] && '
          '[ "$v1" = "$U $A" ] && [ "$v2" = "not found" ] && [ "$v3" = "not found" ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('다음 쪽 커서를 21번째 글로 만들면',
         '1번 실습처럼 한 쪽에 20개를 보여 주려고 21개를 읽어 다음 쪽이 있는지 압니다. 그런데 한 앱 개발자가 다음 커서를 화면에 보이지 않은 **21번째** 글로 만들었습니다. '
         '다음 쪽은 "커서 글보다 뒤" 의 20개를 줍니다. 무슨 일이 생길까요?',
         '다음 쪽은 커서 글 "다음" 부터 시작합니다. 커서 글 자신은 어느 쪽에 보였는지 따라가 보세요.',
         ['21번째 글이 어느 쪽에도 보이지 않는다',
          '21번째 글이 이 쪽과 다음 쪽에 두 번 보인다',
          '다음 쪽이 비어 있는데 more yes 가 나온다',
          '글 순서는 맞고 쪽마다 21개씩 보이게 된다'], 0,
         '21번째 글은 이 쪽에서는 잘라 내 보여 주지 않았고, 다음 쪽은 그 글 "뒤" 부터 시작하니 그 글은 어느 쪽에도 나오지 않습니다. '
         '그래서 다음 커서는 실제로 보여 준 마지막 글(20번째)로 만들어, 21번째 글이 다음 쪽의 첫 글이 되게 합니다. '
         '두 번 보이는 일은 커서를 보여 준 글보다 앞의 글로 만들 때 생기고, 쪽마다 보이는 수는 화면에서 자른 20개 그대로입니다.')
b.fill('한 쪽보다 하나 더 읽기',
       '1번 실습처럼 한 쪽에 20개를 보여 주고, 건수를 세지 않고 다음 쪽이 있는지도 알려 합니다. 빈칸에 들어갈 수를 고르세요.',
       '받은 줄 수만 보고 다음 쪽이 있는지 알 수 있어야 합니다.',
       'SELECT id, title FROM posts WHERE ... ORDER BY created DESC, id DESC LIMIT {0}',
       ['21', '20', '40', '1'], [0],
       '한 쪽(20개)보다 하나 더 읽어 21줄이 오면 다음 쪽이 있고, 20줄 이하면 이 쪽이 마지막입니다. 화면에는 앞의 20개만 보여 줍니다. '
       '`20` 이면 딱 20개가 남았을 때와 더 남았을 때를 구분할 수 없고, `40` 은 두 쪽을 읽어 낭비이며, `1` 은 한 쪽을 채우지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/p1; ./page.sh | tail -n 3
cd /srv/lab/p1 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"; ./page.sh > /dev/null; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"   # 한 쪽에 SELECT 3번

# 개수를 세는 SELECT 두 개를 없애고 20개 대신 21개를 읽는다. 21번째가 있으면 다음 쪽이 있는 것이다
```edit /srv/lab/p1/page.sh
 # 새 글 목록 API(흉내). 사용: page.sh [커서]   커서는 앞 쪽 응답의 next 줄 값("작성시각:글번호")
-# 출력: 글마다 "글번호 제목" 한 줄(최신순 20개), 그다음 "total 전체글수", 다음 쪽이 있으면 "next 커서"
+# 출력: 글마다 "글번호 제목" 한 줄(최신순 20개), 그다음 "more yes|no", 다음 쪽이 있으면 "next 커서"
 DB="mariadb -N board"
```

```edit /srv/lab/p1/page.sh
 if [ -n "$1" ]; then ts=${1%%:*}; id=${1#*:}; W="(created < $ts OR (created = $ts AND id < $id))"; fi
-total=$($DB -e "SELECT COUNT(*) FROM posts")                 # 맨 아래 "전체 n건"
-left=$($DB -e "SELECT COUNT(*) FROM posts WHERE $W")         # 커서 뒤에 남은 글 수 -> 다음 쪽이 있는지
-$DB -e "SELECT id, title, created FROM posts WHERE $W ORDER BY created DESC, id DESC LIMIT 20" > /tmp/page.$$
-cut -f1,2 /tmp/page.$$ | tr '\\t' ' '
-echo "total $total"
-if [ "$left" -gt 20 ]; then echo "next $(tail -n 1 /tmp/page.$$ | awk '{ print $3 ":" $1 }')"; fi
+$DB -e "SELECT id, title, created FROM posts WHERE $W ORDER BY created DESC, id DESC LIMIT 21" > /tmp/page.$$   # 한 개 더 읽는다
+head -n 20 /tmp/page.$$ | cut -f1,2 | tr '\\t' ' '
+if [ "$(wc -l < /tmp/page.$$)" -gt 20 ]; then
+  echo "more yes"
+  echo "next $(sed -n 20p /tmp/page.$$ | awk '{ print $3 ":" $1 }')"     # 보여 준 마지막(20번째) 글로 커서를 만든다
+else
+  echo "more no"
+fi
 rm -f /tmp/page.$$
```

cd /srv/lab/p1 && ./page.sh | tail -n 2; c=$(./page.sh | sed -n 's/^next //p'); ./page.sh $c | head -n 3
cd /srv/lab/p1 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"; ./page.sh > /dev/null; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Com_select'"

# 다음 쪽이 있는지는 한 쪽보다 하나 더 읽어 보면 건수를 세지 않고 안다(21번째가 있으면 다음 쪽이 있다)
# 다음 커서는 보여 준 마지막 글(20번째)로 만들어야 21번째 글이 다음 쪽의 첫 글로 나온다
# 전체 건수 COUNT(*) 는 필터에 맞는 행을 모두 읽어서, 목록 20개보다 훨씬 오래 걸리고 DB 를 붙잡는다''',
    2: '''cd /srv/lab/p2; ./count.sh paid; ./count.sh refund; ./count.sh hold
cd /srv/lab/p2 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./count.sh paid; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"   # 7만 행 넘게 읽는다

# 안쪽 SELECT 가 1001개에서 멈추게(LIMIT) 하고 그 수를 센다
```edit /srv/lab/p2/count.sh
 #!/bin/sh
-# 주문 관리 화면 맨 아래의 "총 n건". 사용: count.sh 상태    출력: total 건수
-mariadb -N shop -e "SELECT CONCAT('total ', COUNT(*)) FROM orders WHERE status = '$1'"
+# 주문 관리 화면 맨 아래의 "총 n건". 사용: count.sh 상태    출력: total 건수 (1000건이 넘으면 total 1000+)
+n=$(mariadb -N shop -e "SELECT COUNT(*) FROM (SELECT 1 FROM orders WHERE status = '$1' LIMIT 1001) t")   # 1001개까지만 읽는다
+if [ "$n" -gt 1000 ]; then echo "total 1000+"; else echo "total $n"; fi
```

cd /srv/lab/p2 && ./count.sh paid; ./count.sh refund; ./count.sh hold
cd /srv/lab/p2 && mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"; ./count.sh paid; mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Handler_read_next'"

# 정확한 총 건수는 조건에 맞는 행을 모두 읽어야 알 수 있어, 건수가 클수록 오래 걸리고 DB 를 붙잡는다
# 화면에는 "아주 많다" 만 있으면 되니, 한도보다 하나 더(1001개)까지만 읽고 넘으면 "1000+" 로 보여 준다
# 1000건 이하는 다 읽어도 1000행이라, 작은 조건은 지금처럼 정확한 수가 나온다''',
    4: '''cd /srv/lab/p4; ./new_order.sh mina 5000; ./new_order.sh mina 7000; ./view.sh 1048241      # 번호 차이가 그 사이 주문 수다
mariadb mall -e "SHOW CREATE TABLE order_items\\G" | grep FOREIGN
mariadb mall -e "ALTER TABLE orders ADD COLUMN public_no CHAR(16) NULL"
for id in $(mariadb -N mall -e "SELECT id FROM orders WHERE public_no IS NULL"); do
  mariadb mall -e "UPDATE orders SET public_no = '$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n')' WHERE id = $id"
done
mariadb mall -e "ALTER TABLE orders MODIFY public_no CHAR(16) NOT NULL, ADD UNIQUE KEY uq_public_no (public_no)"

# 무작위 16자리(p)를 만들어 public_no 에 넣고, 내부 번호 대신 이것을 보여 준다
```edit /srv/lab/p4/new_order.sh
 #!/bin/sh
-# 주문을 만들고 손님에게 보여 줄 주문 번호를 찍는다. 사용: new_order.sh 사용자 금액
-mariadb -N mall -e "INSERT INTO orders (user, amount) VALUES ('$1', $2); SELECT LAST_INSERT_ID();"
+# 주문을 만들고 손님에게 보여 줄 주문 번호(바깥 번호)를 찍는다. 사용: new_order.sh 사용자 금액
+p=$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n')            # 무작위 64비트 = 16진수 16자리
+mariadb -N mall -e "INSERT INTO orders (user, amount, public_no) VALUES ('$1', $2, '$p')" && echo "$p"
```

# 손님이 준 번호는 id 가 아니라 public_no 에서 찾는다
```edit /srv/lab/p4/view.sh
 #!/bin/sh
-# 주문 상세 화면(/orders/번호). 사용: view.sh 번호    출력: "사용자 금액" 또는 "not found"
-o=$(mariadb -N mall -e "SELECT CONCAT(user, ' ', amount) FROM orders WHERE id = '$1'")
+# 주문 상세 화면(/orders/바깥번호). 사용: view.sh 바깥번호    출력: "사용자 금액" 또는 "not found"
+o=$(mariadb -N mall -e "SELECT CONCAT(user, ' ', amount) FROM orders WHERE public_no = '$1'")
 [ -n "$o" ] && echo "$o" || echo "not found"
```

cd /srv/lab/p4 && p=$(./new_order.sh mina 5000); echo $p; ./view.sh $p; ./view.sh 1048241
mariadb mall -e "SELECT id, public_no FROM orders ORDER BY id DESC LIMIT 3"

# 연속 번호는 두 번호의 차이가 그 사이에 만든 수라, 바깥에 보이면 하루 주문 수가 드러난다
# 안쪽 연결(외래 키)은 그대로 id 를 쓰고, 바깥에 보이는 번호만 무작위로 따로 두면 표 수십 개를 고치지 않아도 된다
# 무작위 값은 /dev/urandom 에서 받는다. 겹치면 안 되니 유일 인덱스를 걸고, 기존 주문도 모두 채운 뒤 NOT NULL 로 바꾼다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/p3/list.sh', runs=["cd /srv/lab/p3; c=$(./list.sh new | sed -n 's/^next //p'); echo $c; echo $c | base64 -d; echo", 'cd /srv/lab/p3; c=$(./list.sh new | sed -n \'s/^next //p\'); ./list.sh new $c | head -n 2; ./list.sh top $c; echo "exit $?"; ./list.sh new 1765000700:12; echo "exit $?"'], hint='`명령 || bad` 는 명령이 실패했을 때만 `bad` 를 부릅니다. 숫자로만 되어 있는지는 `case "$v" in \'\'|*[!0-9]*) bad ;; esac` 로 봅니다. 감싸기는 `printf \'%s\' 글 | base64 -w0`, 풀기는 `printf \'%s\' 커서 | base64 -d` 입니다.', code=r'''
#!/bin/sh
# 글 목록 API(흉내). 사용: list.sh new|top [커서]
#   new = 최신순(작성시각, 글번호), top = 좋아요순(좋아요 수, 글번호). 커서는 앞 쪽 응답의 next 줄 값
# 출력: 글마다 "글번호 제목" 한 줄(20개), 다음 쪽이 있으면 "next 커서"
case "$1" in new) K=created ;; top) K=likes ;; *) echo "bad sort"; exit 2 ;; esac
bad() { echo "bad cursor"; exit 2; }
W="1=1"
if [ -n "$2" ]; then
  #[ 커서를 base64 -d 로 풀어 raw 에 담는다. 풀리지 않으면 bad 를 부른다
  #| raw=$1:$2
  raw=$(printf '%s' "$2" | base64 -d 2>/dev/null) || bad
  #]
  s=$(echo "$raw" | cut -d: -f1); v=$(echo "$raw" | cut -d: -f2); id=$(echo "$raw" | cut -d: -f3)    # 정렬, 정렬값, 글번호
  [ "$raw" = "$s:$v:$id" ] || bad                  # 조각이 셋이 아니다
  #[ 커서의 정렬(s)이 요청한 정렬($1)과 다르면 bad 를 부른다
  #> 최신순 커서의 시각을 좋아요 수로 읽으면 엉뚱한 목록이 나온다
  [ "$s" = "$1" ] || bad
  #]
  #[ v 와 id 가 숫자로만 되어 있지 않으면(빈 값 포함) bad 를 부른다
  #> 숫자가 아닌 값이 SQL 에 들어가지 않게 DB 를 읽기 전에 막는다
  case "$v" in ''|*[!0-9]*) bad ;; esac
  case "$id" in ''|*[!0-9]*) bad ;; esac
  #]
  W="($K < $v OR ($K = $v AND id < $id))"
fi
mariadb -N board -e "SELECT id, title, $K FROM posts WHERE $W ORDER BY $K DESC, id DESC LIMIT 21" > /tmp/list.$$
head -n 20 /tmp/list.$$ | cut -f1,2 | tr '\t' ' '
if [ "$(wc -l < /tmp/list.$$)" -gt 20 ]; then
  last=$(sed -n 20p /tmp/list.$$ | awk '{ print $3 ":" $1 }')          # 마지막으로 보여 준 글의 "정렬값:글번호"
  #[ "정렬:정렬값:글번호"($1:$last)를 base64 -w0 로 감싸 "next 커서" 를 찍는다
  #| echo "next $last"
  echo "next $(printf '%s' "$1:$last" | base64 -w0)"
  #]
fi
rm -f /tmp/list.$$
'''),
})

if __name__ == '__main__':
    preview(b)
