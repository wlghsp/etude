import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1276: 시스템 설계 단원 76(캐시) 실습 4 — 1080 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 76 은 실습 30%(776·777 퀴즈, 827·778·1080 실습).
# 비교한 세트: 776·777(캐시 판단 퀴즈: 777 에 "논리 만료·물리 보관을 나눠 원본 장애 때 낡은 값" 보기와 stale-if-error 빈칸),
#   827(만료 붙이기·값이 바뀌면 지우기·사람마다 다른 키), 778(만료 순간 잠금·TTL 흩뜨리기·없는 번호 캐시·만료 직전 미리 채우기·배포 직후 미리 채우기),
#   1080(SCAN 으로 한 상품만 지우기·지운 직후 느린 읽기가 옛 값을 넣는 경쟁(버전)·조회수 RENAME·HAProxy 정적 캐시),
#   527(캐시 입문), 767(적중률·큰 키·메모리 정책), 102(Redis 진단), 1057(--hotkeys·LFU), 1116(용량 어림), 914·915(파생 데이터·어긋난 것만 고치기),
#   1117:4(로컬 캐시 무효화 구독), 1051(락), 1253(묶어 보내기, 큐). 핫 키·TTL 흩뜨리기·없는 키·잠금·메모리 정책은 이미 있어 뺐다.
#   겹치지 않게: (1) 목록 한 페이지의 키를 하나씩 GET 하던 것을 MGET 한 번 + 빠진 것만 DB 질의 한 번(IN)으로 묶기,
#   (2) 777 퀴즈의 판단을 손으로: 갱신 기한(논리 만료)과 Redis 보관(물리 만료)을 나눠 DB 점검 중에는 낡은 값으로 버티기,
#   (3) 질의 문자열을 그대로 키로 써서 순서·utm 값만 달라도 놓치는 캐시 → 결과를 정하는 값만으로 키 만들기,
#   (4) 두 쓰기가 겹칠 때 write-through(SET) 가 DB 와 다른 값을 한 시간 남기는 경쟁 → 쓰기 때 지우기. 827:2 는 쓰기 때 캐시를 아예 안 건드리는 문제,
#       1080:2 는 지운 뒤 느린 "읽기" 가 옛 값을 넣는 경쟁이고, 여기는 "쓰기 두 개" 의 순서가 DB 와 캐시에서 뒤바뀌는 경쟁이다.
# 샌드박스 linux-db(etude-linux-db: MariaDB 10.6, redis 6.0, sh=dash, awk=gawk). 새 컨테이너는 MariaDB 가 꺼져 있어 setup 이 DBUP 으로 띄운다.
#   Redis 는 6476 포트로 setup 이 새로 띄운다. 앱 계정 shop 은 c76 에 SELECT·UPDATE 만. 2번의 "DB 점검" 은 ALTER USER ... ACCOUNT LOCK 으로 흉내 낸다
#   (잠긴 계정은 ERROR 4151 로 접속 실패, 2026-12-15 ldb-c 에서 확인). DB 질의 수는 SHOW GLOBAL STATUS 의 Com_select 차이로 센다(-e 한 번에 1 증가 확인).
#   기대값·준비 스크립트는 /var/tmp/.lab_c76* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def md5_of(s): return hashlib.md5(s.encode()).hexdigest()

PORT = 6476
R = f'redis-cli -p {PORT}'
DBA = 'mariadb -N -ushop -pS3cret c76'
L = '/srv/lab'
SEL = "$(mariadb -N -e 'show global status like \"Com_select\"' | cut -f2)"

def up(files=(), body=''):
    s = (DBUP + f"; {R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {L} /var/tmp/.lab_c76*; mkdir -p {L}; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
         "mariadb -e \"DROP DATABASE IF EXISTS c76; CREATE DATABASE c76; USE c76; "
         "CREATE TABLE products (id INT PRIMARY KEY, category INT NOT NULL, name VARCHAR(20) NOT NULL, price INT NOT NULL); "
         "INSERT INTO products SELECT seq, 1 + FLOOR(RAND() * 6), CONCAT('item', seq), 1000 + FLOOR(RAND() * 9000) FROM seq_1_to_500; "
         "DROP USER IF EXISTS shop@localhost; CREATE USER shop@localhost IDENTIFIED BY 'S3cret'; GRANT SELECT, UPDATE ON c76.* TO shop@localhost\"")
    for n, x in files:
        s += '; ' + put(f'{L}/{n}', x) + f'; chmod +x {L}/{n}'
    if body:
        s += '; ' + put('/var/tmp/.lab_c76_s.sh', f'set -e\nR="{R}"\n' + body) + '; sh /var/tmp/.lab_c76_s.sh; rc=$?; rm -f /var/tmp/.lab_c76_s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1276, '목록 캐시와 버티는 캐시 실습: 목록 캐시를 한 번에 읽기, DB 점검 중에도 낡은 값으로 버티기, 같은 검색을 같은 키로, 겹친 가격 수정이 남긴 옛 캐시',
               '진짜 MariaDB 앞에 Redis 캐시를 둔 작은 셸 앱을 고칩니다. 목록 한 페이지의 캐시를 키마다 따로 읽던 것을 한 번에 읽고 빠진 것만 DB 에 한 번 묻게 바꾸고, '
               '갱신 기한과 보관 기간을 나눠 DB 점검 중에도 낡은 가격으로 응답하고, 질의 문자열을 그대로 키로 써서 놓치던 캐시를 결과를 정하는 값만으로 묶고, '
               '가격 수정 두 건이 겹칠 때 캐시에 옛 가격이 남는 경쟁을 재현해 고칩니다.',
               'linux-db', '시스템 설계', 76, 0, '🗂️',
               [{"title": "Redis MGET", "url": "https://redis.io/docs/latest/commands/mget/"},
                {"title": "Redis pipelining", "url": "https://redis.io/docs/latest/develop/use/pipelining/"},
                {"title": "AWS Builders' Library: 캐싱 과제와 전략", "url": "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/"},
                {"title": "MariaDB: ACCOUNT LOCK", "url": "https://mariadb.com/kb/en/account-locking/"}], 1276)
b.use_case = '목록 페이지가 캐시 왕복 때문에 느리거나, DB 점검 때 캐시가 있는데도 에러가 나거나, 적중률이 이유 없이 낮거나, 가격을 바꿨는데 옛 값이 남을 때 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 MGET + IN 으로 묶기
APP1 = f'''#!/bin/sh
# 목록 페이지용 가격 조회. 사용: prices.sh 상품번호...   출력: "번호 가격" 한 줄씩, 받은 순서대로
R="{R}"
DB="{DBA}"
for id in "$@"; do
  p=$($R get price:$id)
  if [ -z "$p" ]; then
    p=$($DB -e "SELECT price FROM products WHERE id = $id")
    $R set price:$id "$p" EX 300 >/dev/null
  fi
  echo "$id $p"
done
'''
# 준비: 캐시를 비우고 120개 번호를 뽑아 그중 약 절반만 캐시(DB 값 + 1, 캐시 값을 믿는지 보려고). 기대 출력·빠진 번호를 남긴다
PREP1 = f'''#!/bin/sh
R="{R}"; D=/var/tmp/.lab_c76
$R flushall >/dev/null
seq 1 500 | shuf -n 120 > $D.ids
mariadb -N c76 -e "SELECT id, price FROM products" > $D.db
awk -v s="$(od -An -N4 -tu4 /dev/urandom)" 'BEGIN{{srand(s)}} NR==FNR{{p[$1]=$2; next}} {{ if (rand() < 0.5) print "C", $1, p[$1] + 1; else print "M", $1, p[$1] }}' $D.db $D.ids > $D.plan
grep -q '^C' $D.plan && grep -q '^M' $D.plan
awk '$1=="C"{{print "SET price:" $2, $3, "EX 600"}}' $D.plan | $R >/dev/null
awk '{{print $2, $3}}' $D.plan > $D.exp
'''
P1 = f'sh /var/tmp/.lab_c76_prep1.sh || exit 1; '
GETS = f"$({R} info commandstats | sed -n 's/^cmdstat_get:calls=\\([0-9]*\\).*/\\1/p')"
b.nt('목록 한 페이지에 Redis 를 120번 묻는다: 한 번에 읽고 빠진 것만 DB 에 한 번',
     f'상품 목록 한 페이지는 상품 120개의 가격을 보여 줍니다. `{L}/prices.sh 번호 번호 ...` 는 번호마다 Redis(`{R}`)의 `price:번호` 를 따로 `GET` 하고, 없으면 MariaDB(`c76.products`)에 따로 묻고 300초 캐시합니다. '
     '그래서 한 페이지에 Redis 왕복 120번, 캐시가 반쯤 비면 DB 질의 60번이 생겨 페이지가 느립니다.\n\n'
     f'`{L}/prices.sh` 를 고쳐서 출력은 그대로 두고 다음처럼 동작하게 하세요.\n'
     '1. 캐시는 **한 번에** 읽습니다(키마다 `GET` 하지 않기).\n'
     '2. 캐시에 없는 상품만 모아 **DB 질의 한 번**으로 가져옵니다.\n'
     '3. 가져온 가격은 지금처럼 `price:번호` 에 **300초** 만료로 넣습니다.\n'
     '4. 캐시에 있는 값은 DB 와 잠깐 달라도 그대로 씁니다(지금과 같은 cache-aside).\n\n'
     f'출력은 지금처럼 받은 순서대로 `번호 가격` 한 줄씩입니다. 번호는 모두 있는 상품입니다. 시험용 번호 120개는 `{L}/page.txt` 에 있습니다(`sh /var/tmp/.lab_c76_prep1.sh` 를 돌리면 캐시를 반쯤 채운 처음 상태로 돌아갑니다).',
     '여러 키를 한 번에 읽는 Redis 명령은 없는 키 자리에 빈 값을 돌려줍니다. 번호 목록과 줄 단위로 나란히 붙이면 어느 번호가 빠졌는지 보입니다. SQL 의 `IN (...)` 으로 빠진 번호를 한 번에 묻고, 여러 `SET` 줄은 `redis-cli` 표준 입력으로 한꺼번에 보낼 수 있습니다.',
     f"cat > {L}/prices.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nDB=\"{DBA}\"\nt=$(mktemp -d)\nprintf '%s\\n' \"$@\" > $t/ids\n"
     "$R mget $(sed 's/^/price:/' $t/ids) > $t/cached          # 한 번에. 없는 키는 빈 줄\n"
     "paste -d' ' $t/ids $t/cached > $t/pairs                  # \"번호 가격\", 빠진 번호는 \"번호 \"\n"
     "miss=$(awk 'NF==1{printf \"%s%s\", s, $1; s=\",\"}' $t/pairs)\n: > $t/db\n"
     "if [ -n \"$miss\" ]; then\n  $DB -e \"SELECT id, price FROM products WHERE id IN ($miss)\" > $t/db   # 빠진 것만 한 번에\n"
     "  awk '{print \"SET price:\" $1, $2, \"EX 300\"}' $t/db | $R >/dev/null           # 한 연결로 몰아서 채우기\nfi\n"
     "awk 'NR==FNR{p[$1]=$2; next} NF==1{print $1, p[$1]; next} {print}' $t/db $t/pairs\nrm -rf $t\nEOF\n"
     f"sh /var/tmp/.lab_c76_prep1.sh; {L}/prices.sh $(cat {L}/page.txt) | head -3; {R} info commandstats | grep -E 'cmdstat_(get|mget):'\n\n"
     "# 키마다 GET 하면 Redis 가 빨라도 요청마다 네트워크 왕복이 붙는다. MGET(또는 파이프라인)으로 왕복을 한 번으로 줄이고,\n"
     "# 빠진 것도 IN 으로 한 번에 가져온다. 한 번에 묶는 키 수는 수백 개 정도로 나눠 Redis 를 오래 붙잡지 않게 한다",
     up([('prices.sh', APP1)], put('/var/tmp/.lab_c76_prep1.sh', PREP1) + '\nsh /var/tmp/.lab_c76_prep1.sh\n' + f'cp /var/tmp/.lab_c76.ids {L}/page.txt\n'),
     [chk('출력이 받은 순서대로 맞고 캐시에 있던 값은 캐시 값을 쓴다',
          P1 + f'[ "$({L}/prices.sh $(cat /var/tmp/.lab_c76.ids) 2>/dev/null)" = "$(cat /var/tmp/.lab_c76.exp)" ]'),
      chk('한 페이지를 읽는 동안 키마다 GET 하지 않고 DB 질의는 한 번뿐이다',
          P1 + f'g={GETS}; s={SEL}; out=$({L}/prices.sh $(cat /var/tmp/.lab_c76.ids) 2>/dev/null); g2={GETS}; s2={SEL}; '
          '[ "${g2:-0}" -eq "${g:-0}" ] && [ $((s2 - s)) -eq 1 ] && [ "$out" = "$(cat /var/tmp/.lab_c76.exp)" ]'),
      chk('빠졌던 상품은 DB 가격으로 300초 캐시된다',
          P1 + f'{L}/prices.sh $(cat /var/tmp/.lab_c76.ids) >/dev/null 2>&1; r=0; '
          f'awk \'$1=="M"{{print $2, $3}}\' /var/tmp/.lab_c76.plan > /var/tmp/.lab_c76.m; '
          f'while read id p; do [ "$({R} get price:$id)" = "$p" ] && t=$({R} ttl price:$id) && [ "$t" -ge 290 ] && [ "$t" -le 300 ] || r=1; done < /var/tmp/.lab_c76.m; exit $r')])

# ---------------------------------------------------------------- 2 갱신 기한과 보관 기간 나누기
APP2 = f'''#!/bin/sh
# 상품 가격 조회. 사용: price.sh 상품번호
R="{R}"
DB="{DBA}"
id=$1
p=$($R get p:$id)
if [ -n "$p" ]; then echo "$p"; exit 0; fi
p=$($DB -e "SELECT price FROM products WHERE id = $id") || exit 1
$R set p:$id "$p" EX 60 >/dev/null
echo "$p"
'''
UNLOCK = "mariadb -e 'ALTER USER shop@localhost ACCOUNT UNLOCK'"
LOCK = "mariadb -e 'ALTER USER shop@localhost ACCOUNT LOCK'"
ID2 = (UNLOCK + "; id=$(( $(od -An -N4 -tu4 /dev/urandom) % 500 + 1 )); now=$(date +%s); "
       "dbp=$(mariadb -N c76 -e \"SELECT price FROM products WHERE id = $id\"); old=$((dbp + 7)); ")
b.nt('DB 점검 10분 동안 캐시가 있는데도 가격 조회가 실패한다',
     f'`{L}/price.sh 상품번호` 는 가격을 Redis(`{R}`)의 `p:상품번호` 에 60초 캐시합니다. 어제 MariaDB 가 10분 점검하는 동안, 60초가 지나 캐시가 사라진 상품마다 조회가 실패했습니다. '
     '가격은 평소에는 1분 안의 값이어야 하지만, **DB 에 닿지 못할 때는 1시간 안의 낡은 값을 주는 편이 실패보다 낫다**고 정했습니다.\n\n'
     f'`{L}/price.sh` 를 고쳐서 캐시 값을 `갱신기한 가격` 모양(예: `1765790000 15900`, 갱신기한은 유닉스 초)으로 쓰고 다음처럼 동작하게 하세요.\n'
     '1. 값을 넣을 때 갱신기한은 **지금 + 60초**, Redis 보관 만료(`EX`)는 **3600초**입니다.\n'
     '2. 갱신기한 전이면 DB 에 묻지 않고 캐시 가격을 줍니다.\n'
     '3. 갱신기한이 지났으면 DB 에서 새로 가져와 다시 넣습니다. 이때 **DB 에 닿지 못하면 캐시의 낡은 가격을 출력하고 성공(종료 코드 0)으로** 끝냅니다. 캐시 값은 지우지 않습니다.\n'
     '4. 캐시에 아예 없을 때 DB 에 닿지 못하면 지금처럼 실패(0 이 아닌 종료 코드)입니다.\n\n'
     '출력은 지금처럼 가격 한 줄입니다(낡은 값이라는 알림은 표준 오류로 내도 됩니다). '
     f'점검은 `{LOCK}` 로 앱 계정을 잠가 흉내 낼 수 있고, `{UNLOCK}` 로 풉니다.',
     '"언제 새로 가져올까" 와 "언제 버릴까" 를 한 만료로 정하면 둘 중 하나를 포기해야 합니다. 갱신 기한은 값 안에, 버리는 시점은 Redis 만료에 두세요. DB 질의의 종료 코드로 닿았는지 알 수 있습니다. `set -- $v` 로 값을 두 칸으로 나눌 수 있습니다.',
     f"cat > {L}/price.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nDB=\"{DBA}\"\nid=$1; now=$(date +%s); old=\n"
     "v=$($R get p:$id)\nif [ -n \"$v\" ]; then\n  set -- $v                                   # $1 갱신기한, $2 가격\n"
     "  if [ \"$now\" -lt \"$1\" ]; then echo \"$2\"; exit 0; fi\n  old=$2\nfi\n"
     "if p=$($DB -e \"SELECT price FROM products WHERE id = $id\" 2>/dev/null) && [ -n \"$p\" ]; then\n"
     "  $R set p:$id \"$((now + 60)) $p\" EX 3600 >/dev/null     # 갱신은 60초 뒤, 보관은 1시간\n  echo \"$p\"; exit 0\nfi\n"
     "if [ -n \"$old\" ]; then echo \"DB 에 닿지 못해 낡은 가격을 줍니다\" >&2; echo \"$old\"; exit 0; fi\nexit 1\nEOF\n"
     f"{L}/price.sh 7; {R} get p:7; {R} set p:7 \"1 $({R} get p:7 | cut -d' ' -f2)\" EX 3600; {LOCK}; {L}/price.sh 7; echo rc=$?; {UNLOCK}\n\n"
     "# 논리 만료(갱신 기한)와 물리 만료(보관 기간)를 나누면 평소의 신선도와 장애 때의 가용성을 함께 지킬 수 있다. HTTP 의 stale-if-error 와 같은 생각이다.\n"
     "# 낡은 값을 줄 때는 로그·지표로 남겨 장애가 가려지지 않게 한다",
     up([('price.sh', APP2)]),
     [chk('갱신기한 전이면 DB 에 묻지 않고 캐시 가격을 준다',
          ID2 + f'{R} set p:$id "$((now + 40)) $old" EX 3600 >/dev/null; s={SEL}; out=$({L}/price.sh $id 2>/dev/null); s2={SEL}; [ "$out" = "$old" ] && [ "$s2" -eq "$s" ]'),
      chk('갱신기한이 지났고 DB 에 닿으면 DB 가격으로 바꾸고 갱신기한은 60초 뒤, 보관은 1시간이다',
          ID2 + f'{R} set p:$id "$((now - 5)) $old" EX 3600 >/dev/null; out=$({L}/price.sh $id 2>/dev/null); set -- $({R} get p:$id); t=$({R} ttl p:$id); '
          '[ "$out" = "$dbp" ] && [ "$2" = "$dbp" ] && [ "$1" -ge $((now + 55)) ] && [ "$1" -le $((now + 62)) ] && [ "$t" -ge 3500 ] && [ "$t" -le 3600 ]'),
      chk('갱신기한이 지났는데 DB 점검 중이면 낡은 가격을 주고 성공으로 끝난다(캐시도 남는다)',
          ID2 + f'{R} set p:$id "$((now - 5)) $old" EX 3600 >/dev/null; {LOCK}; out=$({L}/price.sh $id 2>/dev/null); rc=$?; {UNLOCK}; '
          f'[ $rc -eq 0 ] && [ "$out" = "$old" ] && [ "$({R} get p:$id | cut -d" " -f2)" = "$old" ]'),
      chk('캐시에 없으면 DB 에서 가져와 같은 모양으로 넣는다',
          ID2 + f'{R} del p:$id >/dev/null; out=$({L}/price.sh $id 2>/dev/null); set -- $({R} get p:$id); t=$({R} ttl p:$id); '
          '[ "$out" = "$dbp" ] && [ "$2" = "$dbp" ] && [ "$1" -ge $((now + 55)) ] && [ "$1" -le $((now + 62)) ] && [ "$t" -ge 3500 ]'),
      chk('캐시에도 없고 DB 점검 중이면 실패로 끝난다',
          ID2 + f'{R} del p:$id >/dev/null; {LOCK}; {L}/price.sh $id >/dev/null 2>&1; rc=$?; {UNLOCK}; [ $rc -ne 0 ]')])

# ---------------------------------------------------------------- 3 결과를 정하는 값만으로 키 만들기
APP3 = f'''#!/bin/sh
# 상품 검색. 사용: search.sh '질의 문자열'    예: search.sh 'category=3&sort=price&page=2'
# category(기본 1), sort(price 또는 name, 그 밖이면 id), page(기본 1, 한 쪽에 5개). 그 밖의 값은 쓰지 않는다
R="{R}"
DB="{DBA}"
q="$1"
key="search:$q"
v=$($R get "$key")
if [ -n "$v" ]; then printf '%s\\n' "$v"; exit 0; fi
param() {{ printf '%s\\n' "$q" | tr '&' '\\n' | sed -n "s/^$1=//p" | head -1; }}
c=$(param category); s=$(param sort); pg=$(param page)
case "$c" in ''|*[!0-9]*) c=1;; esac
case "$s" in price|name) ;; *) s=id;; esac
case "$pg" in ''|*[!0-9]*|0) pg=1;; esac
v=$($DB -e "SELECT id, name, price FROM products WHERE category = $c ORDER BY $s, id LIMIT 5 OFFSET $(( (pg - 1) * 5 ))") || exit 1
printf '%s' "$v" | $R -x setex "$key" 300 >/dev/null
printf '%s\\n' "$v"
'''
# 접속 기록: 같은 검색이 순서·추적 값(utm_*, ref)·기본값 생략만 다르게 섞여 온다. 실제 서로 다른 검색 수를 남긴다
GEN3 = r'''awk -v s="$(od -An -N4 -tu4 /dev/urandom)" 'BEGIN{srand(s);
 split("price name -", S, " "); split("1 2 -", P, " ");
 for (i = 0; i < 120; i++) {
  c = 1 + int(rand() * 4); so = S[1 + int(rand() * 3)]; pg = P[1 + int(rand() * 3)];
  n = 0; a[++n] = "category=" c;
  if (so != "-") a[++n] = "sort=" so; else if (rand() < 0.3) a[++n] = "sort=id";
  if (pg != "-") a[++n] = "page=" pg;
  if (rand() < 0.5) a[++n] = "utm_source=" (rand() < 0.5 ? "mail" : "ad");
  if (rand() < 0.3) a[++n] = "utm_campaign=w" int(rand() * 50);
  if (rand() < 0.2) a[++n] = "ref=app";
  for (k = n; k > 1; k--) { r = 1 + int(rand() * k); t = a[k]; a[k] = a[r]; a[r] = t }
  line = a[1]; for (k = 2; k <= n; k++) line = line "&" a[k]; print line
  eff = c "|" (so == "-" ? "id" : so) "|" (pg == "-" ? 1 : pg); E[eff] = 1 }
 m = 0; for (e in E) m++; print m > "/var/tmp/.lab_c76.n3" }' > /srv/lab/requests.txt
'''
def EXP3(c, s, p):
    return f"$(mariadb -N c76 -e \"SELECT id, name, price FROM products WHERE category = {c} ORDER BY {s}, id LIMIT 5 OFFSET $(( ({p} - 1) * 5 ))\")"
RND3 = (f"{R} flushall >/dev/null; x=$(od -An -N4 -tu4 /dev/urandom); c=$(( x % 5 + 1 )); c2=$(( c + 1 )); "
        "if [ $(( x / 7 % 2 )) = 0 ]; then s=price; else s=name; fi; p=$(( x / 11 % 2 + 1 )); ")
b.nt('같은 검색인데 캐시 적중률이 바닥이다: 결과를 정하는 값만으로 키 만들기',
     f'`{L}/search.sh \'질의 문자열\'` 는 상품 검색 결과를 Redis(`{R}`)에 300초 캐시하는데, 키가 `search:질의 문자열 그대로`입니다. '
     f'그런데 실제 요청(`{L}/requests.txt`, 120건)을 보면 같은 검색이 값의 순서만 다르거나, 광고 추적 값(`utm_source`, `utm_campaign`)이나 `ref` 가 붙거나, 기본값(`sort=id`, `page=1`)을 생략한 채로 옵니다. '
     '결과는 같은데 키가 달라 거의 매번 DB 까지 갑니다.\n\n'
     f'`{L}/search.sh` 를 고쳐서 **검색 결과를 정하는 값(category·sort·page, 기본값을 채운 뒤)이 같으면 같은 키**를, 다르면 다른 키를 쓰게 하세요. '
     '출력과 검색 결과는 지금과 같아야 합니다.\n\n'
     f'확인은 `{R} flushall` 뒤 `while read q; do {L}/search.sh "$q" >/dev/null; done < {L}/requests.txt` 를 돌리고 `{R} dbsize` 나 `info stats` 의 `keyspace_hits` 를 보세요.',
     '질의 문자열을 그대로 쓰지 말고, 스크립트가 이미 뽑아 둔 값(기본값이 채워진 category·sort·page)으로 키를 만들면 순서·추적 값·생략이 저절로 사라집니다. 키를 만드는 줄이 값을 뽑는 줄보다 뒤에 와야 합니다.',
     f"cat > {L}/search.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nDB=\"{DBA}\"\nq=\"$1\"\n"
     "param() { printf '%s\\n' \"$q\" | tr '&' '\\n' | sed -n \"s/^$1=//p\" | head -1; }\n"
     "c=$(param category); s=$(param sort); pg=$(param page)\n"
     "case \"$c\" in ''|*[!0-9]*) c=1;; esac\ncase \"$s\" in price|name) ;; *) s=id;; esac\ncase \"$pg\" in ''|*[!0-9]*|0) pg=1;; esac\n"
     "key=\"search:c=$c:s=$s:p=$pg\"                 # 결과를 정하는 값만, 기본값을 채운 뒤\n"
     "v=$($R get \"$key\")\nif [ -n \"$v\" ]; then printf '%s\\n' \"$v\"; exit 0; fi\n"
     "v=$($DB -e \"SELECT id, name, price FROM products WHERE category = $c ORDER BY $s, id LIMIT 5 OFFSET $(( (pg - 1) * 5 ))\") || exit 1\n"
     "printf '%s' \"$v\" | $R -x setex \"$key\" 300 >/dev/null\nprintf '%s\\n' \"$v\"\nEOF\n"
     f"{R} flushall; while read q; do {L}/search.sh \"$q\" >/dev/null; done < {L}/requests.txt; {R} dbsize; {R} info stats | grep keyspace_\n\n"
     "# 캐시 키는 응답을 바꾸는 입력만으로, 정해진 모양(순서·기본값·대소문자)으로 만든다. 빠뜨리면 남의 결과가 섞이고, 더 넣으면 적중률이 떨어진다.\n"
     "# CDN 의 캐시 키 설정에서 질의 문자열 중 일부만 키에 넣는 것도 같은 생각이다",
     up([('search.sh', APP3)], GEN3),
     [chk('순서·utm·ref 만 다른 네 요청은 DB 를 한 번만 부르고 같은 결과를 준다',
          RND3 + f'e="{EXP3("$c", "$s", "$p")}"; s0={SEL}; r=0; '
          f'for q in "category=$c&sort=$s&page=$p" "page=$p&utm_source=mail&category=$c&sort=$s" "sort=$s&utm_campaign=w$x&page=$p&category=$c&ref=app" "ref=app&page=$p&sort=$s&category=$c"; do '
          f'[ "$({L}/search.sh "$q" 2>/dev/null)" = "$e" ] || r=1; done; s1={SEL}; [ $r = 0 ] && [ $((s1 - s0)) -eq 1 ]'),
      chk('기본값을 적은 요청과 생략한 요청은 같은 키를 쓴다',
          RND3 + f'e="{EXP3("$c", "id", "1")}"; s0={SEL}; [ "$({L}/search.sh "category=$c" 2>/dev/null)" = "$e" ] && '
          f'[ "$({L}/search.sh "page=1&category=$c&sort=id" 2>/dev/null)" = "$e" ] && s1={SEL} && [ $((s1 - s0)) -eq 1 ]'),
      chk('category·sort·page 가 다르면 각자 맞는 결과를 준다',
          RND3 + f'[ "$({L}/search.sh "category=$c&sort=price&page=$p" 2>/dev/null)" = "{EXP3("$c", "price", "$p")}" ] && '
          f'[ "$({L}/search.sh "category=$c&sort=name&page=$p" 2>/dev/null)" = "{EXP3("$c", "name", "$p")}" ] && '
          f'[ "$({L}/search.sh "category=$c&sort=name&page=$((3 - p))" 2>/dev/null)" = "{EXP3("$c", "name", "$((3 - p))")}" ] && '
          f'[ "$({L}/search.sh "category=$c2&page=$p&sort=name" 2>/dev/null)" = "{EXP3("$c2", "name", "$p")}" ]'),
      chk('requests.txt 120건을 돌리면 DB 질의 수가 서로 다른 검색 수와 같다',
          f'{R} flushall >/dev/null; s0={SEL}; while read q; do {L}/search.sh "$q" >/dev/null 2>&1; done < {L}/requests.txt; s1={SEL}; '
          '[ $((s1 - s0)) -eq "$(cat /var/tmp/.lab_c76.n3)" ]')])

# ---------------------------------------------------------------- 4 겹친 쓰기와 write-through
READ4 = f'''#!/bin/sh
# 가격 읽기(cache-aside). 사용: price.sh 상품번호
R="{R}"
DB="{DBA}"
p=$($R get price:$1)
if [ -z "$p" ]; then
  p=$($DB -e "SELECT price FROM products WHERE id = $1") || exit 1
  $R set price:$1 "$p" EX 3600 >/dev/null
fi
echo "$p"
'''
WRITE4 = f'''#!/bin/sh
# 가격 바꾸기. 사용: set_price.sh 상품번호 새가격
R="{R}"
DB="{DBA}"
id=$1; new=$2
$DB -e "UPDATE products SET price = $new WHERE id = $id" || exit 1
sleep "${{DELAY:-0}}"     # 검색 색인 갱신 같은 뒤처리. 가끔 1초쯤 걸린다
$R set price:$id "$new" EX 3600 >/dev/null     # 캐시도 새 가격으로 (write-through)
'''
PRE4 = (f"chmod +x {L}/set_price.sh; id=$(( $(od -An -N4 -tu4 /dev/urandom) % 500 + 1 )); a=$(( $(od -An -N4 -tu4 /dev/urandom) % 9000 + 1000 )); bb=$((a + 1)); "
        f"{L}/price.sh $id >/dev/null || exit 1; ")
DBP4 = "$(mariadb -N c76 -e \"SELECT price FROM products WHERE id = $id\")"
b.nt('가격 수정 두 건이 겹치자 캐시에 옛 가격이 한 시간 남는다',
     f'`{L}/set_price.sh 상품번호 새가격` 은 DB 가격을 바꾸고, 뒤처리를 한 다음, 캐시 `price:상품번호` 에도 새 가격을 넣습니다(write-through). 읽기는 `{L}/price.sh 상품번호` 가 캐시를 먼저 보고 없으면 DB 에서 가져와 한 시간 캐시합니다. '
     '어제 운영자 둘이 같은 상품의 가격을 거의 동시에 고쳤는데, DB 에는 나중 가격이 들어갔고 화면에는 앞선 가격이 한 시간 동안 보였습니다.\n\n'
     f'먼저 재현해 보세요: `DELAY=1 {L}/set_price.sh 7 1111 & sleep 0.3; {L}/set_price.sh 7 2222; wait` 뒤 DB 의 가격과 `{L}/price.sh 7` 을 비교합니다.\n\n'
     f'`{L}/set_price.sh` 를 고쳐서 **두 수정이 어떤 순서로 겹쳐도 끝난 뒤 읽는 가격이 DB 와 같게** 하세요. DB 를 바꾸는 줄과 뒤처리(`sleep` 줄)는 그대로 두고, `{L}/price.sh` 는 고치지 않습니다.',
     'DB 에 쓴 순서와 캐시에 쓴 순서가 같다는 보장이 없습니다. 쓰는 쪽이 캐시에 "값" 을 넣지 않으면 순서가 뒤바뀔 일도 없습니다. 다음 읽기가 DB 에서 채우게 해 보세요.',
     f"sed -i 's|^\\$R set price:\\$id \"\\$new\" EX 3600 >/dev/null.*|$R del price:$id >/dev/null     # 값을 넣지 않고 지운다. 다음 읽기가 DB 에서 채운다|' {L}/set_price.sh\n"
     f"cat {L}/set_price.sh\n"
     f"DELAY=1 {L}/set_price.sh 7 1111 & sleep 0.3; {L}/set_price.sh 7 2222; wait; mariadb -N c76 -e 'SELECT price FROM products WHERE id = 7'; {L}/price.sh 7\n\n"
     "# write-through 로 캐시에 값을 넣으면, 겹친 두 쓰기의 DB 순서(A→B)와 캐시 순서(B→A)가 뒤바뀌어 옛 값이 TTL 동안 남는다.\n"
     "# 쓰기 때 지우면(delete-on-write) 캐시에는 늘 DB 에서 읽은 값만 들어간다. 지운 직후 느린 읽기가 옛 값을 넣는 경쟁은 남으므로 TTL·버전·지연 삭제로 함께 막는다.\n"
     "# 쓰기 쪽이 DB 를 다시 읽어 SET 하는 방법도 이 재현은 통과하지만, 다시 읽은 뒤 SET 하기 전에 다른 쓰기가 끼면 또 어긋난다",
     up([('price.sh', READ4), ('set_price.sh', WRITE4)]),
     [chk('앞선 수정이 늦게 끝나도 끝난 뒤 읽는 가격이 DB(나중 가격)와 같다',
          PRE4 + f'(DELAY=1 {L}/set_price.sh $id $a >/dev/null 2>&1 &); sleep 0.3; DELAY=0 {L}/set_price.sh $id $bb >/dev/null 2>&1; sleep 1.2; '
          f'd={DBP4}; [ "$d" = "$bb" ] && [ "$({L}/price.sh $id)" = "$d" ]'),
      chk('수정 한 건 뒤에는 바로 새 가격이 보인다',
          PRE4 + f'DELAY=0 {L}/set_price.sh $id $a >/dev/null 2>&1; [ "{DBP4}" = "$a" ] && [ "$({L}/price.sh $id)" = "$a" ]'),
      chk('DB 를 바꾸는 줄과 뒤처리 sleep 줄은 그대로다',
          f'grep -q \'^\\$DB -e "UPDATE products SET price = \\$new WHERE id = \\$id" || exit 1$\' {L}/set_price.sh && grep -q \'^sleep "\\${{DELAY:-0}}"\' {L}/set_price.sh'),
      chk('읽기 스크립트는 그대로다', f"[ \"$(md5sum < {L}/price.sh | cut -d' ' -f1)\" = {md5_of(READ4)} ]")])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 키를 만드는 줄을 세 값(category, sort, page)이 정해진 뒤로 옮기고, 질의 문자열 대신 그 세 값으로 만든다
```edit /srv/lab/search.sh
 q="$1"
-key="search:$q"
-v=$($R get "$key")
-if [ -n "$v" ]; then printf '%s\\n' "$v"; exit 0; fi
 param() { printf '%s\\n' "$q" | tr '&' '\\n' | sed -n "s/^$1=//p" | head -1; }
```

```edit /srv/lab/search.sh
 case "$pg" in ''|*[!0-9]*|0) pg=1;; esac
+key="search:c=$c:s=$s:p=$pg"                 # 결과를 정하는 값만, 기본값을 채운 뒤
+v=$($R get "$key")
+if [ -n "$v" ]; then printf '%s\\n' "$v"; exit 0; fi
 v=$($DB -e "SELECT id, name, price FROM products WHERE category = $c ORDER BY $s, id LIMIT 5 OFFSET $(( (pg - 1) * 5 ))") || exit 1
```

redis-cli -p 6476 flushall; while read q; do /srv/lab/search.sh "$q" >/dev/null; done < /srv/lab/requests.txt; redis-cli -p 6476 dbsize; redis-cli -p 6476 info stats | grep keyspace_

# 캐시 키는 응답을 바꾸는 입력만으로, 정해진 모양(순서·기본값·대소문자)으로 만든다. 빠뜨리면 남의 결과가 섞이고, 더 넣으면 적중률이 떨어진다.
# CDN 의 캐시 키 설정에서 질의 문자열 중 일부만 키에 넣는 것도 같은 생각이다''',
    4: '''# 새 가격을 캐시에 넣는 대신 지운다
```edit /srv/lab/set_price.sh
 sleep "${DELAY:-0}"     # 검색 색인 갱신 같은 뒤처리. 가끔 1초쯤 걸린다
-$R set price:$id "$new" EX 3600 >/dev/null     # 캐시도 새 가격으로 (write-through)
+$R del price:$id >/dev/null     # 값을 넣지 않고 지운다. 다음 읽기가 DB 에서 채운다
```

cat /srv/lab/set_price.sh
DELAY=1 /srv/lab/set_price.sh 7 1111 & sleep 0.3; /srv/lab/set_price.sh 7 2222; wait; mariadb -N c76 -e 'SELECT price FROM products WHERE id = 7'; /srv/lab/price.sh 7

# write-through 로 캐시에 값을 넣으면, 겹친 두 쓰기의 DB 순서(A→B)와 캐시 순서(B→A)가 뒤바뀌어 옛 값이 TTL 동안 남는다.
# 쓰기 때 지우면(delete-on-write) 캐시에는 늘 DB 에서 읽은 값만 들어간다. 지운 직후 느린 읽기가 옛 값을 넣는 경쟁은 남으므로 TTL·버전·지연 삭제로 함께 막는다.
# 쓰기 쪽이 DB 를 다시 읽어 SET 하는 방법도 이 재현은 통과하지만, 다시 읽은 뒤 SET 하기 전에 다른 쓰기가 끼면 또 어긋난다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/prices.sh', runs=["sh /var/tmp/.lab_c76_prep1.sh; /srv/lab/prices.sh $(cat /srv/lab/page.txt) | head -3; redis-cli -p 6476 info commandstats | grep -E 'cmdstat_(get|mget):'"], desc=[('그래서 한 페이지에', '원래 스크립트로는 한 페이지에')], hint='여러 키를 한 번에 읽는 명령은 `redis-cli MGET 키 키 ...` 이고, `$(cat 파일)` 로 파일의 키를 모두 넘길 수 있습니다. DB 는 `$DB -e "SELECT ... WHERE id IN ($miss)"` 로 묻습니다. 여러 줄의 `SET` 은 `awk \'{print "SET ..."}\' 파일 | redis-cli` 처럼 표준 입력으로 보냅니다.', code=r'''
#!/bin/sh
# 목록 페이지용 가격 조회. 사용: prices.sh 상품번호...   출력: "번호 가격" 한 줄씩, 받은 순서대로
R="redis-cli -p 6476"
DB="mariadb -N -ushop -pS3cret c76"
t=$(mktemp -d)
printf '%s\n' "$@" > $t/ids                          # 받은 번호, 한 줄에 하나
sed 's/^/price:/' $t/ids > $t/keys                   # 키 이름 price:번호

#[ $t/keys 의 키를 MGET 한 번으로 읽어 $t/cached 에 담는다
#> MGET 은 키 순서대로 값을 주고, 없는 키 자리에는 빈 줄을 준다. 120번 묻던 것이 한 번이 된다
#| : > $t/cached
$R mget $(cat $t/keys) > $t/cached
#]
paste -d' ' $t/ids $t/cached > $t/pairs              # "번호 가격". 캐시에 없으면 가격 자리가 비어 있다
miss=$(awk 'NF == 1 {print $1}' $t/pairs | paste -sd, -)   # 빠진 번호를 쉼표로 이은 것 (예: 3,8,15)

: > $t/db
if [ -n "$miss" ]; then
  #[ 빠진 번호의 id 와 price 를 WHERE id IN ($miss) 로 한 번에 읽어 $t/db 에 담는다
  #| :
  $DB -e "SELECT id, price FROM products WHERE id IN ($miss)" > $t/db
  #]
  #[ $t/db 의 줄마다 "SET price:번호 가격 EX 300" 을 awk 로 만들어 redis-cli 에 파이프로 한꺼번에 보낸다
  #> redis-cli 는 표준 입력으로 들어온 명령을 한 연결로 차례차례 보낸다
  awk '{print "SET price:" $1, $2, "EX 300"}' $t/db | $R >/dev/null
  #]
fi
# 받은 순서대로 찍는다. 가격이 빠진 줄은 DB 에서 읽은 값으로 채운다
awk 'FILENAME == ARGV[1] {p[$1] = $2; next} NF == 1 {print $1, p[$1]; next} {print}' $t/db $t/pairs
rm -rf $t
'''),
    2: dict(file='/srv/lab/price.sh', runs=['/srv/lab/price.sh 7; redis-cli -p 6476 get p:7', '/srv/lab/price.sh 7 >/dev/null; redis-cli -p 6476 set p:7 "1 $(redis-cli -p 6476 get p:7 | cut -d\' \' -f2)" EX 3600; mariadb -e \'ALTER USER shop@localhost ACCOUNT LOCK\'; /srv/lab/price.sh 7; echo rc=$?; mariadb -e \'ALTER USER shop@localhost ACCOUNT UNLOCK\'   # 기한이 지난 값 + DB 점검: 낡은 가격, rc=0'], code=r'''
#!/bin/sh
# 상품 가격 조회. 사용: price.sh 상품번호
R="redis-cli -p 6476"
DB="mariadb -N -ushop -pS3cret c76"
id=$1; now=$(date +%s); old=
v=$($R get p:$id)                    # 캐시 값은 "갱신기한 가격"
if [ -n "$v" ]; then
  set -- $v                          # $1 = 갱신기한, $2 = 가격
  #[ 지금(now)이 갱신기한 전이면 가격을 찍고 끝낸다(종료 코드 0)
  if [ "$now" -lt "$1" ]; then echo "$2"; exit 0; fi
  #]
  old=$2                             # 기한이 지났어도 버리지 않고 들고 있는다
fi
if p=$($DB -e "SELECT price FROM products WHERE id = $id" 2>/dev/null) && [ -n "$p" ]; then
  #[ p:$id 에 "갱신기한 가격" 을 넣는다. 갱신기한은 지금 + 60, 보관 만료(EX)는 3600
  #> 새로 가져올 때(60초)와 버릴 때(1시간)를 따로 정한다
  $R set p:$id "$((now + 60)) $p" EX 3600 >/dev/null
  #]
  echo "$p"; exit 0
fi
#[ DB 에 닿지 못했다. 들고 있는 낡은 가격(old)이 있으면 찍고 0 으로 끝낸다
if [ -n "$old" ]; then echo "$old"; exit 0; fi
#]
exit 1
'''),
})

if __name__ == '__main__':
    preview(b)
