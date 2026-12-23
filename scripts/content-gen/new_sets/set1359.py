import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1359: 시스템 설계 단원 76(캐시) 쉬운 실습 5 — 퀴즈 777(캐시 장애 대응 판단) 과 실습 1276 뒤에 둔다. 터미널 4개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 777 의 판단(핫 키·만료 몰림·없는 번호·경보 지표)을 손으로 해 본다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 hot key·evicted_keys·keyspace_hits·SISMEMBER·EXPIRE·jitter·흩뜨·없는 번호 로 grep):
#   778(심화): 1 만료 순간 잠금, 2 배치가 채우는 키에 TTL 흩뜨리기(배치 스크립트 고치기), 3 같은 없는 번호의 반복 조회 → 없음 캐시(1~120초),
#     4 만료 직전 미리 채우기, 5 배포 직후 워밍업, 7 evicted_keys 빈칸 퀴즈.
#   767:1 누적 적중률 계산해 파일에 적기, 1116:3 적중률로 DB 부하 어림, 1276(목록 MGET·논리/물리 만료·검색 키·write-through 경쟁),
#   1057(--hotkeys·LFU), 1080(SCAN 으로 지우기), 827(만료·쓰기 때 지우기).
#   겹치지 않게: (1) 핫 키를 복사본 4개(product:번호:0~3)로 나눠 무작위로 읽고 바꿀 때 모두 지우기 — 777:4 해설의 복사본 방식(어느 세트에도 실습 없음),
#   (2) 적중률·쫓겨난 키를 "누적"이 아니라 "지난번 점검 뒤 구간"으로 재서 경보를 정하는 점검 스크립트(767:1 은 누적 숫자 하나),
#   (3) 무작위 번호 봇: 없음 캐시(778:3)로는 못 막으니 존재하는 번호 집합(SISMEMBER)으로 DB 앞에서 거르기, 집합이 없으면 거르지 않기,
#   (4) 이미 같은 초에 만료되게 들어가 있는 키 묶음을 찾아 값은 두고 EXPIRE 로만 흩뜨리기(778:2 는 배치를 고쳐 처음부터 흩뜨리는 문제).
# 샌드박스 linux(etude-linux: redis 6.0, sh=dash, awk=mawk, python3 없음). Redis 는 6359 포트로 setup 이 새로 띄운다.
#   흉내 원본(db.sh·add.sh)은 체크마다 원래 내용으로 다시 써 놓고 잰다. 채점 기대값은 /var/tmp/.lab_c59* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6359
R = f'redis-cli -p {PORT}'
L = '/srv/lab'
V = '/var/tmp/.lab_c59'

def up(files=(), body=''):
    s = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {L} {V}*; mkdir -p {L}; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'{L}/{n}', x) + f'; chmod +x {L}/{n}'
    if body:
        s += '; ' + put(f'{V}_s.sh', f'set -e\nR="{R}"\nL={L}\n' + body) + f'; sh {V}_s.sh; rc=$?; rm -f {V}_s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1359, '캐시 실습 5: 핫 키를 복사본으로 나누기, 구간 적중률과 쫓겨난 키로 경보, 없는 번호는 DB 앞에서 거르기, 같은 초에 몰린 만료 흩뜨리기',
               '진짜 Redis 로 캐시 장애를 손으로 막아 봅니다. 한 키에 몰린 읽기를 복사본 네 개로 나누고, 적중률과 쫓겨난 키 수를 지난번 점검 뒤 구간으로 재서 경보를 정하고, '
               '무작위 번호로 조회하는 봇을 존재하는 번호 집합으로 DB 앞에서 거르고, 같은 초에 만료되게 들어가 있는 키 묶음을 찾아 만료만 흩뜨립니다.',
               'linux', '시스템 설계', 76, 0, '🗂️',
               [{"title": "Redis INFO", "url": "https://redis.io/docs/latest/commands/info/"},
                {"title": "Redis SISMEMBER", "url": "https://redis.io/docs/latest/commands/sismember/"},
                {"title": "Redis EXPIRE", "url": "https://redis.io/docs/latest/commands/expire/"},
                {"title": "AWS Builders' Library: 캐싱 과제와 전략", "url": "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/"}], 1359)
b.use_case = '특가 상품 하나에 읽기가 몰려 Redis 한 대가 버거울 때, 캐시 경보를 정할 때, 없는 번호 조회가 DB 를 때릴 때, 한꺼번에 만료될 키를 미리 흩뜨릴 때 바로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 핫 키 복사본
DB1 = f'''#!/bin/sh
# 원본 DB 흉내(고치지 마세요). 사용: db.sh 번호   호출마다 calls.log 에 한 줄
echo "call $1" >> {L}/calls.log
sleep 0.05
cat {L}/db/$1 2>/dev/null || exit 2
'''
APP1 = f'''#!/bin/sh
# 상품 상세. 사용: app.sh get 번호 | app.sh set 번호 새값
R="{R}"
D={L}
id=$2
case "$1" in
get)
  v=$($R get product:$id)
  if [ -z "$v" ]; then
    v=$($D/db.sh $id) || exit 1
    $R set product:$id "$v" EX 60 >/dev/null
  fi
  echo "$v" ;;
set)
  printf '%s\\n' "$3" > $D/db/$id
  $R del product:$id >/dev/null ;;
esac
'''
SET1 = ('for i in $(seq 1 20); do echo "id=$i price=$(( $(od -An -N2 -tu2 /dev/urandom) % 90 * 100 + 1000 ))" > $L/db/$i; done\n')
P1 = (put(f'{L}/db.sh', DB1) + f'; chmod +x {L}/db.sh; : > {L}/calls.log; '
      f'id=$(( $(od -An -N2 -tu2 /dev/urandom) % 20 + 1 )); dbv=$(cat {L}/db/$id); {R} del product:$id product:$id:0 product:$id:1 product:$id:2 product:$id:3 >/dev/null; ')
REPL = 'product:$id:0 product:$id:1 product:$id:2 product:$id:3'
b.nt('특가 상품 하나에 읽기가 몰린다: 복사본 네 개로 나눠 읽기',
     f'`{L}/app.sh get 번호` 는 상품 상세를 Redis(`{R}`)의 `product:번호` 에 60초 캐시하고, `{L}/app.sh set 번호 새값` 은 원본(`{L}/db/번호`)을 바꾸고 그 키를 지웁니다. '
     '오늘 특가 상품 하나에 읽기가 몰려, 그 키 하나를 가진 Redis 한 대만 바쁩니다(Redis Cluster 에서는 키 하나가 늘 한 샤드에만 있습니다). '
     '퀴즈 777 의 해설처럼 키를 **복사본 네 개**로 나눠 읽기를 흩뜨리려 합니다.\n\n'
     f'`{L}/app.sh` 를 고쳐 다음처럼 동작하게 하세요.\n'
     '1. `get` 은 `product:번호:0` ~ `product:번호:3` 가운데 **하나를 무작위로 골라** 읽습니다. 비어 있으면 원본(`db.sh`)에서 가져와 **그 복사본에** 60초 만료로 넣습니다.\n'
     '2. `set` 은 원본을 바꾼 뒤 **복사본 네 개를 모두** 지웁니다. 바꾼 뒤에는 어느 복사본을 골라도 새 값이 보여야 합니다.\n'
     '3. 출력은 지금처럼 값 한 줄입니다. 원본 흉내 `db.sh`(호출마다 `calls.log` 에 한 줄)는 고치지 않습니다.\n\n'
     f'확인: `for i in $(seq 40); do {L}/app.sh get 7; done >/dev/null; for i in 0 1 2 3; do {R} ttl product:7:$i; done`',
     '`shuf -i 0-3 -n 1` 은 0~3 가운데 수 하나를 무작위로 찍습니다(예: `n=$(shuf -i 0-3 -n 1)`). 키 이름을 변수로 한 번 만들어 두면 GET 과 SET 이 같은 복사본을 씁니다. `DEL` 은 키 여러 개를 한 번에 받습니다.',
     f"cat > {L}/app.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nD={L}\nid=$2\ncase \"$1\" in\nget)\n"
     "  k=product:$id:$(shuf -i 0-3 -n 1)         # 복사본 하나를 무작위로\n"
     "  v=$($R get $k)\n  if [ -z \"$v\" ]; then\n    v=$($D/db.sh $id) || exit 1\n    $R set $k \"$v\" EX 60 >/dev/null\n  fi\n  echo \"$v\" ;;\n"
     "set)\n  printf '%s\\n' \"$3\" > $D/db/$id\n"
     "  $R del product:$id:0 product:$id:1 product:$id:2 product:$id:3 >/dev/null ;;   # 복사본을 모두 지운다\nesac\nEOF\n"
     f"for i in $(seq 40); do {L}/app.sh get 7; done | sort | uniq -c; for i in 0 1 2 3; do {R} ttl product:7:$i; done\n\n"
     "# 복사본 키는 이름이 달라 Cluster 에서 서로 다른 슬롯(샤드)에 흩어진다. 대가는 메모리 N 배와, 바꿀 때 N 개를 모두 지워야 한다는 것.\n"
     "# 복사본이 따로 채워지므로 잠깐 서로 다른 값이 보일 수 있다(만료 안의 낡은 값을 받아들일 때만 쓴다). 앱 서버 안의 1초 로컬 캐시도 같은 목적의 방법이다",
     up([('db.sh', DB1), ('app.sh', APP1)], 'mkdir -p $L/db\n' + SET1),
     [chk('읽기가 네 복사본에 고루 나뉜다',
          P1 + f'for i in 0 1 2 3; do {R} set product:$id:$i "m$i" EX 60 >/dev/null; done; '
          f'for n in $(seq 1 100); do {L}/app.sh get $id 2>/dev/null; done > {V}.o1; [ "$(wc -l < {V}.o1)" -eq 100 ] && '
          f'for i in 0 1 2 3; do [ "$(grep -cx "m$i" {V}.o1)" -ge 10 ] || exit 1; done'),
      chk('비어 있는 복사본은 원본 값으로 60초 동안 채운다',
          P1 + f'r=0; for n in $(seq 1 30); do [ "$({L}/app.sh get $id 2>/dev/null)" = "$dbv" ] || r=1; done; [ $r = 0 ] || exit 1; '
          f'c=0; for i in 0 1 2 3; do v=$({R} get product:$id:$i); [ -z "$v" ] && continue; [ "$v" = "$dbv" ] || exit 1; '
          f't=$({R} ttl product:$id:$i); [ "$t" -ge 1 ] && [ "$t" -le 60 ] || exit 1; c=$((c + 1)); done; '
          f'[ $c -ge 2 ] && [ "$(grep -c "^call $id$" {L}/calls.log)" -eq $c ]'),
      chk('값을 바꾸면 어느 복사본을 읽어도 새 값이 보인다',
          P1 + f'for i in 0 1 2 3; do {R} set product:$id:$i "$dbv" EX 60 >/dev/null; done; nv="id=$id price=$(( $(od -An -N2 -tu2 /dev/urandom) % 90 * 100 + 20000 ))"; '
          f'{L}/app.sh set $id "$nv" >/dev/null 2>&1; [ "$(cat {L}/db/$id)" = "$nv" ] || exit 1; r=0; '
          f'for n in $(seq 1 40); do [ "$({L}/app.sh get $id 2>/dev/null)" = "$nv" ] || r=1; done; [ $r = 0 ]')])

# ---------------------------------------------------------------- 2 구간 적중률과 쫓겨난 키로 경보
# 조회 h 번(맞음)과 m 번(못 찾음)을 만든다
def traffic(h, m):
    return (f"{R} set warm:k v >/dev/null; yes 'GET warm:k' | head -n {h} | {R} >/dev/null; "
            f"yes 'GET warm:nokey' | head -n {m} | {R} >/dev/null; ")
STAT = f"{R} info stats | tr -d '\\r' | awk -F: '$1==\"keyspace_hits\"{{h=$2}} $1==\"keyspace_misses\"{{m=$2}} $1==\"evicted_keys\"{{e=$2}} END{{print h, m, e}}'"
# 기준: 누적은 적중률이 나쁘게(약 25%) 만들어 두고 check.sh 를 한 번 돌린다. 그다음 구간 트래픽을 만들고 기대값을 계산해 둔다
BASE2 = (f"{R} config set maxmemory 0 >/dev/null; {R} flushall >/dev/null; {R} config resetstat >/dev/null; rm -f {L}/last.txt; "
         + traffic(60, 180) + f"sh {L}/check.sh >/dev/null 2>&1; set -- $({STAT}); h0=$1; m0=$2; e0=$3; ")
def judge(want):
    # check.sh 출력 한 줄을 읽어 첫 낱말·적중률(±0.1)·쫓겨난 수·종료 코드를 본다
    return (f"set -- $({STAT}); dh=$(($1 - h0)); dm=$(($2 - m0)); de=$(($3 - e0)); exp=$(awk -v h=$dh -v m=$dm 'BEGIN{{printf \"%.1f\", h * 100 / (h + m)}}'); "
            f"out=$(sh {L}/check.sh 2>/dev/null); rc=$?; [ \"$(printf '%s\\n' \"$out\" | grep -c .)\" -eq 1 ] || exit 1; "
            "set -- $out; w=$1; hr=$(printf '%s\\n' \"$out\" | sed -n 's/.*hit_ratio=\\([0-9.]*\\).*/\\1/p'); ev=$(printf '%s\\n' \"$out\" | sed -n 's/.*evicted=\\([0-9]*\\).*/\\1/p'); "
            f"[ \"$w\" = {want} ] && [ -n \"$hr\" ] && [ \"$ev\" = \"$de\" ] && awk -v a=\"$hr\" -v b=\"$exp\" 'BEGIN{{d=a-b; exit !(d <= 0.11 && d >= -0.11)}}' && "
            + ("[ $rc -eq 0 ]" if want == 'OK' else "[ $rc -ne 0 ]"))
RND = "x=$(od -An -N2 -tu2 /dev/urandom); "
EVICT = (f"u=$({R} info memory | tr -d '\\r' | sed -n 's/^used_memory:\\([0-9]*\\)$/\\1/p'); {R} config set maxmemory-policy allkeys-lru >/dev/null; "
         f"{R} config set maxmemory $((u + 300000)) >/dev/null; "
         f"seq 1 2000 | awk '{{printf \"SET fill:%d %0500d EX 600\\n\", $1, 0}}' | {R} >/dev/null; {R} config set maxmemory 0 >/dev/null; ")
b.nt('캐시 점검 스크립트: 지난번 점검 뒤의 적중률과 쫓겨난 키로 경보 정하기',
     f'캐시 Redis(`{R}`)를 1분마다 점검하는 스크립트 `{L}/check.sh` 를 만드세요. 퀴즈 777 에서 본 것처럼, 메모리가 차서 **쫓겨난 키(`evicted_keys`)** 가 늘기 시작하면 적중률이 무너지기 전에 알려야 하고, 적중률이 떨어진 것도 알려야 합니다.\n\n'
     '`INFO stats` 의 `keyspace_hits`·`keyspace_misses`·`evicted_keys` 는 서버가 뜬 뒤 **계속 쌓이는 누적값**이라, 그대로 나누면 몇 주치 숫자에 묻혀 방금 떨어진 적중률이 드러나지 않습니다. 그래서 **지난번 점검 뒤에 늘어난 만큼(구간)** 으로 잽니다.\n\n'
     f'- `sh {L}/check.sh` 로 실행합니다. 지금 세 값을 읽어 `{L}/last.txt` 에 남기고, 다음 실행은 그 차이로 계산합니다(`last.txt` 가 없으면 지난번 값을 모두 0 으로 봅니다).\n'
     '- 구간 적중률 = 늘어난 hits ÷ (늘어난 hits + 늘어난 misses) × 100, **소수 첫째 자리**까지.\n'
     '- **구간에 쫓겨난 키가 하나라도 있거나 구간 적중률이 90 미만**이면 경보입니다.\n'
     '- 출력은 한 줄 `상태 hit_ratio=적중률 evicted=구간에쫓겨난수` 이고, 상태는 경보면 `ALERT`(종료 코드 1), 아니면 `OK`(종료 코드 0)입니다. 예: `ALERT hit_ratio=97.5 evicted=12`\n\n'
     f'채점은 늘 조회가 있는 구간으로 시험합니다. 시험할 때는 `{R} get 아무키` 로 조회를 만들고 두 번 실행해 보세요.',
     '`INFO` 출력 줄 끝에는 `\\r` 이 붙어 있어 `tr -d \'\\r\'` 로 지우고 읽는 것이 안전합니다. `awk -F:` 로 `이름:값` 을 나누고, 소수 계산과 `printf "%.1f"` 도 awk 로 할 수 있습니다. 지난번 값은 세 수를 한 줄에 적어 두고 `read` 로 읽으면 간단합니다.',
     f"cat > {L}/check.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nS={L}/last.txt\n"
     "set -- $($R info stats | tr -d '\\r' | awk -F: '$1==\"keyspace_hits\"{h=$2} $1==\"keyspace_misses\"{m=$2} $1==\"evicted_keys\"{e=$2} END{print h, m, e}')\n"
     "h=$1; m=$2; e=$3; h0=0; m0=0; e0=0\n[ -f $S ] && read h0 m0 e0 < $S\necho \"$h $m $e\" > $S             # 다음 점검의 기준\n"
     "awk -v dh=$((h - h0)) -v dm=$((m - m0)) -v de=$((e - e0)) 'BEGIN{\n  r = (dh + dm) ? dh * 100 / (dh + dm) : 100\n"
     "  s = (de > 0 || r < 90) ? \"ALERT\" : \"OK\"\n  printf \"%s hit_ratio=%.1f evicted=%d\\n\", s, r, de\n  exit s == \"ALERT\" }'\nEOF\n"
     f"sh {L}/check.sh; {R} set a 1 >/dev/null; for i in 1 2 3; do {R} get a >/dev/null; done; {R} get nokey >/dev/null; sh {L}/check.sh; echo rc=$?\n\n"
     "# allkeys-lru 에서는 오래 안 쓴 키부터 밀려나 처음에는 적중률이 거의 그대로다. 쫓겨난 키 수가 먼저 알려 주고, 적중률은 사용자 영향을 직접 잰다.\n"
     "# 누적값은 늘 '최근 구간의 차이'로 본다. 서버가 다시 뜨면 누적값이 0 으로 돌아가므로 실제 점검에서는 차이가 음수인 경우도 처리한다",
     up(),
     [chk('구간 적중률이 좋으면 누적이 나빠도 OK 와 맞는 값을 낸다',
          BASE2 + RND + traffic('$((190 + x % 60))', '$((2 + x % 5))') + judge('OK')),
      chk('구간 적중률이 90 미만이면 ALERT 로 실패 코드를 낸다',
          BASE2 + RND + traffic('$((120 + x % 40))', '$((25 + x % 15))') + judge('ALERT')),
      chk('적중률이 좋아도 구간에 쫓겨난 키가 있으면 ALERT 와 그 수를 낸다',
          BASE2 + RND + EVICT + traffic('$((300 + x % 60))', '$((1 + x % 3))') + f"[ \"$({R} info stats | tr -d '\\r' | sed -n 's/^evicted_keys://p')\" -gt \"$e0\" ] && " + judge('ALERT'))])

# ---------------------------------------------------------------- 3 없는 번호 거르기
DB3 = f'''#!/bin/sh
# 원본 DB 흉내(고치지 마세요). 사용: db.sh 번호   호출마다 calls.log 에 한 줄. 없는 번호면 종료 코드 2
echo "call $1" >> {L}/calls.log
sleep 0.1
cat {L}/db/$1 2>/dev/null || exit 2
'''
ADD3 = f'''#!/bin/sh
# 상품 등록(고치지 마세요). 사용: add.sh 번호 값   원본에 쓰고 존재하는 번호 집합 product:ids 에 넣는다
printf '%s\\n' "$2" > {L}/db/$1
{R} sadd product:ids $1 >/dev/null
'''
APP3 = f'''#!/bin/sh
# 상품 조회. 사용: app.sh 번호   없는 상품이면 "없음" 과 종료 코드 2
R="{R}"
D={L}
id=$1
v=$($R get p:$id)
if [ -z "$v" ]; then
  v=$($D/db.sh $id)
  if [ $? = 2 ]; then echo 없음; exit 2; fi
  $R set p:$id "$v" EX 300 >/dev/null
fi
echo "$v"
'''
SET3 = ('mkdir -p $L/db\nshuf -i 1-999999 -n 150 > ' + V + '.ids\n'
        'while read i; do echo "item$i" > $L/db/$i; done < ' + V + '.ids\n'
        'sed "s/^/SADD product:ids /" ' + V + '.ids | $R >/dev/null\n')
P3 = (put(f'{L}/db.sh', DB3) + '; ' + put(f'{L}/add.sh', ADD3) + f'; chmod +x {L}/db.sh {L}/add.sh; '
      f'[ "$({R} scard product:ids)" -ge 150 ] || {{ sed "s/^/SADD product:ids /" {V}.ids | {R} >/dev/null; }}; : > {L}/calls.log; '
      f'id=$(shuf -n 1 {V}.ids); {R} del p:$id >/dev/null; ')
b.nt('무작위 번호로 조회하는 봇: 없는 번호를 DB 앞에서 거르기',
     f'`{L}/app.sh 번호` 는 상품을 Redis(`{R}`)의 `p:번호` 에 캐시하고, 없으면 원본(`{L}/db.sh`, 0.1초, 호출마다 `{L}/calls.log` 에 한 줄)에 묻습니다. 없는 상품이면 `없음` 을 찍고 종료 코드 2 로 끝납니다. '
     '상품 번호는 1~999999 사이에 드문드문 있습니다.\n\n'
     '봇이 번호를 **무작위로 바꿔 가며** 조회해 매번 원본까지 갑니다. 같은 번호가 거의 다시 오지 않으니 "없음" 을 캐시해 봐야 적중하지 않습니다(퀴즈 777). '
     f'다행히 상품 등록 스크립트 `{L}/add.sh 번호 값` 이 등록할 때마다 번호를 Redis **집합 `product:ids`** 에 넣어 두었습니다(지금은 아무도 이 집합을 보지 않습니다).\n\n'
     f'`{L}/app.sh` 를 고쳐 다음처럼 동작하게 하세요.\n'
     '1. `product:ids` 에 없는 번호는 **캐시도 원본도 부르지 않고** `없음`, 종료 코드 2 로 끝냅니다. "없음" 을 캐시에 넣지도 않습니다.\n'
     '2. 집합에 있는 번호는 지금처럼 캐시를 거쳐 값을 줍니다.\n'
     '3. Redis 를 다시 띄워 **집합 `product:ids` 가 아예 없으면** 모든 번호를 막지 말고 거르기를 건너뛰어 지금처럼 원본에 묻습니다.\n\n'
     '`db.sh` 와 `add.sh` 는 고치지 않습니다.',
     '집합에 값이 들어 있는지는 `SISMEMBER 키 값` 이 1 또는 0 으로 알려 줍니다(예: `redis-cli -p 6359 sismember product:ids 42`). 키가 있는지는 `EXISTS 키` 로 봅니다. 두 확인을 캐시 조회보다 앞에 두세요.',
     f"cat > {L}/app.sh <<'EOF'\n#!/bin/sh\nR=\"{R}\"\nD={L}\nid=$1\n"
     "if [ \"$($R exists product:ids)\" = 1 ] && [ \"$($R sismember product:ids $id)\" = 0 ]; then\n"
     "  echo 없음; exit 2                       # 없는 번호는 DB 앞에서 끝낸다\nfi\n"
     "v=$($R get p:$id)\nif [ -z \"$v\" ]; then\n  v=$($D/db.sh $id)\n  if [ $? = 2 ]; then echo 없음; exit 2; fi\n  $R set p:$id \"$v\" EX 300 >/dev/null\nfi\necho \"$v\"\nEOF\n"
     f": > {L}/calls.log; for i in 5 77 123456 999998; do {L}/app.sh $i; done; wc -l < {L}/calls.log\n\n"
     "# 번호 공간이 넓고 무작위면 '없음' 캐시는 키만 쌓이고 적중하지 않는다. 존재하는 번호 목록(이번처럼 집합, 수가 아주 많으면 블룸 필터)으로 먼저 거른다.\n"
     "# 목록이 사라졌을 때 모두 막으면(fail-closed) 정상 상품까지 안 보이므로, 이 경우는 거르기를 건너뛰고(fail-open) 목록을 다시 채운다",
     up([('db.sh', DB3), ('add.sh', ADD3), ('app.sh', APP3)], SET3),
     [chk('없는 번호 40개는 원본을 부르지 않고 없음으로 끝난다',
          P3 + f'shuf -i 1-999999 -n 60 | grep -vxF -f {V}.ids | head -n 40 > {V}.miss; k0=$({R} dbsize); r=0; '
          f'while read n; do o=$({L}/app.sh $n 2>/dev/null </dev/null); c=$?; [ $c -eq 2 ] && [ "$o" = 없음 ] || r=1; done < {V}.miss; '
          f'[ $r = 0 ] && [ ! -s {L}/calls.log ] && [ "$({R} dbsize)" -eq "$k0" ]'),
      chk('있는 번호는 값을 주고 두 번째부터는 캐시에서 준다',
          P3 + f'[ "$({L}/app.sh $id 2>/dev/null)" = "item$id" ] && [ "$({L}/app.sh $id 2>/dev/null)" = "item$id" ] && [ "$(wc -l < {L}/calls.log)" -eq 1 ]'),
      chk('새로 등록한 상품도 바로 보인다',
          P3 + f'n=$(shuf -i 1-999999 -n 1); while grep -qx $n {V}.ids; do n=$(shuf -i 1-999999 -n 1); done; {L}/add.sh $n "new$n"; echo $n >> {V}.ids; '
          f'[ "$({L}/app.sh $n 2>/dev/null)" = "new$n" ]'),
      chk('번호 집합이 없으면 거르지 않고 원본에 묻는다',
          P3 + f'{R} del product:ids >/dev/null; n=$(shuf -i 1-999999 -n 1); while grep -qx $n {V}.ids; do n=$(shuf -i 1-999999 -n 1); done; '
          f'o=$({L}/app.sh $id 2>/dev/null); o2=$({L}/app.sh $n 2>/dev/null); c2=$?; '
          f'sed "s/^/SADD product:ids /" {V}.ids | {R} >/dev/null; '
          f'[ "$o" = "item$id" ] && [ $c2 -eq 2 ] && [ "$(wc -l < {L}/calls.log)" -eq 2 ]')])

# ---------------------------------------------------------------- 4 같은 초에 몰린 만료 찾아 흩뜨리기
# 묶음 4개, 200개씩. 하나(무작위)는 한순간에 같은 TTL(3600~5399초)로, 나머지는 7200~10799초 사이 제각각(풀이가 오래 걸려도 키가 만료되지 않게). 만료 시각(지금+TTL)과 값 해시를 남긴다
GEN4 = r'''set -- $(printf 'session\nbanner\nrank\ncoupon\nreview\nstock\n' | shuf -n 4); bad=$1
T=$(( $(od -An -N2 -tu2 /dev/urandom) % 1800 + 3600 ))
for p in "$@"; do
  awk -v p=$p -v bad=$bad -v T=$T -v s="$(od -An -N4 -tu4 /dev/urandom)" 'BEGIN{srand(s); for (i = 1; i <= 200; i++) printf "SET %s:%d v%d%d EX %d\n", p, i, i, int(rand() * 100000), (p == bad ? T : 7200 + int(rand() * 3600)) }'
done | $R >/dev/null
echo $bad > ''' + V + r'''.bad
for p in "$@"; do echo $p; done > ''' + V + r'''.pfx
'''
# 키·TTL 를 한 번에 읽어 "키 만료시각" 으로 (TTL 은 파이프 한 번으로 읽는다)
def snap(pat, out):
    return (f"{R} --scan --pattern \"{pat}\" | sort > {out}.k; now=$(date +%s); sed 's/^/TTL /' {out}.k | {R} > {out}.t; "
            f"paste -d' ' {out}.k {out}.t | awk -v n=$now '{{print $1, n + $2}}' > {out}; ")
VALS = f"for p in $(cat {V}.pfx); do {R} --scan --pattern \"$p:*\"; done | sort | sed 's/^/GET /' | {R} | md5sum | cut -d' ' -f1"
REC4 = snap('*:*', V + '.exp0') + f"{VALS} > {V}.val0\n"
P4 = f"bad=$(cat {V}.bad); "
b.nt('한두 시간 뒤 같은 초에 만료될 키 묶음을 찾아 만료만 흩뜨리기',
     f'Redis(`{R}`)에는 `묶음이름:번호` 모양의 캐시 키가 네 묶음, 200개씩 있습니다. 그중 **한 묶음**은 배치가 한순간에 같은 만료 시간(한두 시간)으로 채워서, 그때가 되면 200개가 **같은 초에 한꺼번에 비고** 원본이 튈 것입니다(퀴즈 777 의 만료 몰림). '
     '나머지 묶음은 만료 시각이 이미 제각각입니다.\n\n'
     '배치는 내일 고치기로 하고, 지금 들어 있는 키를 손보세요.\n'
     '1. 만료가 한 초에 몰린 묶음을 찾습니다.\n'
     '2. 그 묶음의 키마다 남은 시간을 **지금 남은 시간 이상, 지금 남은 시간 + 300초 이하** 의 무작위 값으로 다시 겁니다. 같은 초에 만료되는 키가 20개를 넘지 않게 하고, 가장 늦은 것과 가장 이른 것의 차이는 150초 이상이 되게 합니다.\n'
     '3. **값은 다시 쓰지 않습니다**(만료만 바꿉니다). 다른 묶음의 키와 만료는 건드리지 않습니다.\n\n'
     '`KEYS` 대신 `--scan` 을 쓰세요.',
     '`redis-cli --scan --pattern \'묶음:*\'` 으로 키 이름을 받고, 이름 앞에 `TTL ` 을 붙여 다시 `redis-cli` 에 넣으면 남은 시간을 한꺼번에 읽을 수 있습니다. `sort | uniq -c` 로 같은 값이 몇 개인지 셉니다. 만료만 바꾸는 명령은 `EXPIRE 키 초` 입니다.',
     f"for p in session banner rank coupon review stock; do echo \"$p $({R} --scan --pattern \"$p:*\" | sed 's/^/TTL /' | {R} | sort | uniq -c | sort -rn | head -1)\"; done\n"
     "# 같은 TTL 이 가장 많이 겹친 묶음(200개 가까이)이 범인이다\n"
     f"bad=$(for p in session banner rank coupon review stock; do echo \"$p $({R} --scan --pattern \"$p:*\" | sed 's/^/TTL /' | {R} | sort | uniq -c | sort -rn | awk 'NR==1{{print $1}}')\"; done | sort -k2,2n | tail -1 | cut -d' ' -f1); echo $bad\n"
     f"{R} --scan --pattern \"$bad:*\" > /tmp/k; sed 's/^/TTL /' /tmp/k | {R} > /tmp/t\n"
     f"paste -d' ' /tmp/k /tmp/t | awk 'BEGIN{{srand()}} {{print \"EXPIRE\", $1, $2 + int(rand() * 301)}}' | {R} | sort | uniq -c\n"
     f"{R} --scan --pattern \"$bad:*\" | sed 's/^/TTL /' | {R} | sort | uniq -c | sort -rn | head -3\n\n"
     "# 값을 다시 쓰지 않고 EXPIRE 로 만료만 옮기면 캐시를 비우지 않고 몰림을 미리 흩뜨릴 수 있다. 남은 시간을 줄이지 않고 늘리기만 하면 지금보다 일찍 비는 키가 생기지 않는다.\n"
     "# 근본 해결은 채우는 쪽(배치)이 처음부터 TTL 에 무작위 값을 더하는 것이다",
     up(body=GEN4 + REC4),
     [chk('키 수와 값은 그대로다',
          f'[ "$({VALS})" = "$(cat {V}.val0)" ] && [ "$({R} dbsize)" -eq 800 ]'),
      chk('다른 묶음의 만료 시각은 그대로다',
          P4 + snap('*:*', V + '.exp1') + f'grep -v "^$bad:" {V}.exp0 > {V}.o0; grep -v "^$bad:" {V}.exp1 > {V}.o1; '
          f'[ "$(wc -l < {V}.o1)" -eq 600 ] && join {V}.o0 {V}.o1 | awk \'{{d=$3-$2; if (d > 3 || d < -3) bad=1}} END{{exit !(NR==600 && !bad)}}\''),
      chk('몰렸던 묶음의 만료가 줄지 않고 300초 안에서 흩어졌다',
          P4 + snap('$bad:*', V + '.b1') + f'grep "^$bad:" {V}.exp0 > {V}.b0; '
          f'join {V}.b0 {V}.b1 | awk \'{{d=$3-$2; if (d < -3 || d > 303) bad=1; c[$3]++; if (NR==1 || $3<lo) lo=$3; if ($3>hi) hi=$3}} '
          f'END{{for (k in c) if (c[k] > 20) bad=1; exit !(NR==200 && !bad && hi - lo >= 150)}}\'')])

# ---------------------------------------------------------------- 5 객관식
b.choice('적중률 경보를 서버가 뜬 뒤의 누적값으로 걸면',
         '캐시 Redis 가 3주째 떠 있고, 그동안 `keyspace_hits` 가 약 20억, `keyspace_misses` 가 약 4천만 쌓였습니다(누적 적중률 98%). 오늘 10분 전부터 배포 실수로 거의 모든 조회가 캐시를 놓칩니다(초당 2천 건). '
         '경보는 "누적 hits ÷ (누적 hits + 누적 misses) 가 90% 미만" 입니다. 어떻게 될까요?',
         '10분 동안 늘어난 misses 를 3주치 누적값과 견주어 보세요.',
         ['누적값에 묻혀 적중률이 98% 근처에 머물러 경보가 거의 울리지 않는다',
          '10분 안에 누적 적중률이 90% 아래로 떨어져 경보가 바로 울린다',
          'Redis 가 누적값을 1분마다 0 으로 돌려 경보가 정확히 울린다',
          '누적값은 misses 를 세지 않아 적중률이 늘 100% 로 보인다'], 0,
         '10분 동안 늘어난 misses 는 2,000 × 600 = 120만 건으로 누적 4천만에 비해 작아, 누적 적중률은 98% 에서 거의 움직이지 않습니다. 그래서 점검할 때마다 지난번 값과의 차이(구간)로 적중률을 잽니다. '
         'Redis 는 누적값을 스스로 0 으로 돌리지 않고(재시작이나 `CONFIG RESETSTAT` 때만), `keyspace_misses` 는 못 찾은 조회를 셉니다. 서버가 막 떠서 누적값이 작다면 누적값으로도 빨리 드러나지만, 오래 뜬 서버일수록 늦어집니다.')

# ---------------------------------------------------------------- 6 빈칸
b.fill('존재하는 번호 집합에 들어 있는지 묻기',
       '3번처럼 상품 번호가 집합 `product:ids` 에 들어 있는지 물어, 없으면 원본에 가지 않으려 합니다. 들어 있으면 1, 없으면 0 을 돌려주는 명령으로 빈칸을 채우세요.',
       '집합(Set) 명령은 S 로 시작합니다. 값 하나를 주고 들어 있는지만 묻는 명령입니다.',
       f'redis-cli -p {PORT} {{0}} product:ids 42', ['SISMEMBER', 'SMEMBERS', 'SCARD', 'EXISTS'], [0],
       '`SISMEMBER 키 값` 은 값이 집합에 있으면 1, 없으면 0 을 돌려줍니다. `SMEMBERS` 는 집합 전체를 돌려줘 큰 집합에서는 느리고, `SCARD` 는 원소 수, `EXISTS` 는 키(집합 자체)가 있는지만 알려 줍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 읽을 때는 복사본 0~3 중 하나를 무작위로 고르고, 가격을 바꿀 때는 네 개를 모두 지운다
```edit /srv/lab/app.sh
 get)
-  v=$($R get product:$id)
+  k=product:$id:$(shuf -i 0-3 -n 1)         # 복사본 하나를 무작위로
+  v=$($R get $k)
   if [ -z "$v" ]; then
     v=$($D/db.sh $id) || exit 1
-    $R set product:$id "$v" EX 60 >/dev/null
+    $R set $k "$v" EX 60 >/dev/null
   fi
```

```edit /srv/lab/app.sh
   printf '%s\\n' "$3" > $D/db/$id
-  $R del product:$id >/dev/null ;;
+  $R del product:$id:0 product:$id:1 product:$id:2 product:$id:3 >/dev/null ;;   # 복사본을 모두 지운다
 esac
```

for i in $(seq 40); do /srv/lab/app.sh get 7; done | sort | uniq -c; for i in 0 1 2 3; do redis-cli -p 6359 ttl product:7:$i; done

# 복사본 키는 이름이 달라 Cluster 에서 서로 다른 슬롯(샤드)에 흩어진다. 대가는 메모리 N 배와, 바꿀 때 N 개를 모두 지워야 한다는 것.
# 복사본이 따로 채워지므로 잠깐 서로 다른 값이 보일 수 있다(만료 안의 낡은 값을 받아들일 때만 쓴다). 앱 서버 안의 1초 로컬 캐시도 같은 목적의 방법이다''',
    3: '''# 캐시를 보기 전에, 있는 상품 번호의 집합(product:ids)에 이 번호가 있는지 먼저 묻는다. 집합이 사라졌으면(exists 가 0) 거르지 않고 통과시킨다
```edit /srv/lab/app.sh
 id=$1
+if [ "$($R exists product:ids)" = 1 ] && [ "$($R sismember product:ids $id)" = 0 ]; then
+  echo 없음; exit 2                       # 없는 번호는 DB 앞에서 끝낸다
+fi
 v=$($R get p:$id)
```

: > /srv/lab/calls.log; for i in 5 77 123456 999998; do /srv/lab/app.sh $i; done; wc -l < /srv/lab/calls.log

# 번호 공간이 넓고 무작위면 '없음' 캐시는 키만 쌓이고 적중하지 않는다. 존재하는 번호 목록(이번처럼 집합, 수가 아주 많으면 블룸 필터)으로 먼저 거른다.
# 목록이 사라졌을 때 모두 막으면(fail-closed) 정상 상품까지 안 보이므로, 이 경우는 거르기를 건너뛰고(fail-open) 목록을 다시 채운다''',
    4: EX + '''# 어떤 묶음이 있는지 본다
redis-cli -p 6359 --scan | cut -d: -f1 | sort | uniq -c

# 묶음마다 남은 시간(TTL)이 같은 키가 가장 많이 몇 개인지 본다. 200 에 가까운 묶음이 몰린 묶음이다
for p in $(redis-cli -p 6359 --scan | cut -d: -f1 | sort -u); do echo "$p $(redis-cli -p 6359 --scan --pattern "$p:*" | sed 's/^/TTL /' | redis-cli -p 6359 | sort | uniq -c | sort -rn | head -1)"; done

# 그 묶음의 키마다 지금 남은 시간에 0~300 의 무작위 수를 더해 다시 건다
for k in $(redis-cli -p 6359 --scan --pattern 'review:*'); do redis-cli -p 6359 expire $k $(( $(redis-cli -p 6359 ttl $k) + RANDOM % 301 )) > /dev/null; done
redis-cli -p 6359 --scan --pattern 'review:*' | sed 's/^/TTL /' | redis-cli -p 6359 | sort | uniq -c | sort -rn | head -3

# 값을 다시 쓰지 않고 EXPIRE 로 만료만 옮기면 캐시를 비우지 않고 몰림을 미리 흩뜨릴 수 있다. 남은 시간을 줄이지 않고 늘리기만 하면 지금보다 일찍 비는 키가 생기지 않는다.
# 근본 해결은 채우는 쪽(배치)이 처음부터 TTL 에 무작위 값을 더하는 것이다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/check.sh', runs=['sh /srv/lab/check.sh; redis-cli -p 6359 set a 1 >/dev/null; for i in 1 2 3; do redis-cli -p 6359 get a >/dev/null; done; redis-cli -p 6359 get nokey >/dev/null; sh /srv/lab/check.sh; echo rc=$?'], desc=[('스크립트 `/srv/lab/check.sh` 를 만드세요.', '스크립트 `/srv/lab/check.sh` 를 완성하세요.')], hint='`echo "$info" | awk -F: \'$1 == "이름" {print $2}\'` 로 값 하나를 꺼냅니다. 늘어난 만큼은 `$((이번 - 지난번))` 입니다. 셸의 `[ ]` 는 소수를 비교하지 못하니 `적중 * 100 < 전체 * 90` 처럼 정수끼리 비교합니다.', code=r'''
#!/bin/sh
# 캐시 점검. 1분마다 부른다. 사용: sh check.sh
R="redis-cli -p 6359"
S=/srv/lab/last.txt                                  # 지난번 점검의 세 값
info=$($R info stats | tr -d '\r')                   # "이름:값" 이 한 줄에 하나씩

#[ info 에서 keyspace_hits, keyspace_misses, evicted_keys 의 값을 h, m, e 에 담는다(awk -F:)
#> awk -F: 는 줄을 콜론으로 나눈다. 첫 칸이 이름, 둘째 칸이 값이다
#| h=0; m=0; e=0
h=$(echo "$info" | awk -F: '$1 == "keyspace_hits" {print $2}')
m=$(echo "$info" | awk -F: '$1 == "keyspace_misses" {print $2}')
e=$(echo "$info" | awk -F: '$1 == "evicted_keys" {print $2}')
#]

h0=0; m0=0; e0=0
[ -f $S ] && read h0 m0 e0 < $S                      # 지난번 값. 처음이면 모두 0
echo "$h $m $e" > $S                                 # 이번 값은 다음 점검이 쓴다

#[ 지난번 뒤에 늘어난 만큼을 dh(적중), dm(실패), de(쫓겨난 키)에 담는다
#> 누적값을 그대로 쓰면 몇 주치 숫자에 묻혀 방금 떨어진 적중률이 보이지 않는다
#| dh=$h; dm=$m; de=$e
dh=$((h - h0)); dm=$((m - m0)); de=$((e - e0))
#]
ratio=$(awk -v h=$dh -v m=$dm 'BEGIN {printf "%.1f", (h + m) ? h * 100 / (h + m) : 100}')

st=OK; rc=0
#[ de 가 0 보다 크거나 적중률이 90 미만이면 st=ALERT, rc=1 로 바꾼다. 소수 비교 대신 dh * 100 과 (dh + dm) * 90 을 비교한다
if [ $de -gt 0 ] || [ $((dh * 100)) -lt $(((dh + dm) * 90)) ]; then st=ALERT; rc=1; fi
#]
echo "$st hit_ratio=$ratio evicted=$de"
exit $rc
'''),
})

if __name__ == '__main__':
    preview(b)
