import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1080: 시스템 설계 단원 76(캐시) 실습 3 — 진짜 Redis 와 HAProxy 캐시로 캐시 운영 문제를 고친다. 778 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 76 은 24%(퀴즈 776·777, 실습 827·778).
# 비교한 세트: 776·777(퀴즈), 827(만료 붙이기·값이 바뀌면 지우기·사람마다 다른 키), 778(만료 순간 몰림·TTL 흩뜨리기·없는 키·만료 직전·배포 직후),
#   767(적중률·큰 키·메모리 정책·cache-aside 도입), 102(OOM·slowlog 등 진단), 1051(Redis 락·펜싱·요청 한도·재고).
#   겹치지 않게: KEYS 대신 SCAN 으로 한 상품의 캐시만 지우기(비슷한 번호는 남기기), 지운 직후 느린 읽기가 옛 값을 다시 넣는 경쟁을 버전으로 막기,
#   조회수를 모아 두었다가 DB 에 넘길 때 그 사이 늘어난 수를 잃지 않기(RENAME/MULTI), HAProxy 캐시를 정적 파일에만 켜기(개인 장바구니가 남에게 보이지 않게)를 다룬다.
# 샌드박스 linux(etude-linux: redis 6.0, haproxy 2.4, perl, curl). HAProxy 2.4 캐시는 Cache-Control max-age 가 있는 200 응답을 저장한다(2026-12-05 etude-linux 에서 확인).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6461
R = f'redis-cli -p {PORT}'

def up(files=(), body=''):
    s = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', f'set -e\ncd /srv/lab\nR="{R}"\n' + body) + '; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1080, '캐시 지우기와 옛 값 막기 실습: 한 상품의 캐시만 지우기, 옛 값이 다시 들어오는 경쟁, 모아 둔 조회수 잃지 않기, 정적 파일만 캐시하기',
               '진짜 Redis 와 HAProxy 캐시로 캐시 운영 문제를 고칩니다. 서버를 멈추게 하는 `KEYS` 대신 `SCAN` 으로 한 상품의 캐시만 지우고, 지운 직후 느린 읽기가 옛 값을 다시 넣는 경쟁을 버전으로 막고, '
               '조회수를 Redis 에 모았다가 DB 로 넘길 때 그 사이 늘어난 수를 잃지 않게 하고, HAProxy 캐시를 정적 파일에만 켜서 개인 장바구니가 남에게 보이지 않게 합니다.',
               'linux', '시스템 설계', 76, 0, '⚡',
               [{"title": "Redis SCAN", "url": "https://redis.io/docs/latest/commands/scan/"},
                {"title": "Redis RENAME", "url": "https://redis.io/docs/latest/commands/rename/"},
                {"title": "HAProxy 2.4 cache", "url": "https://docs.haproxy.org/2.4/configuration.html#6"}], 1080)
b.use_case = '캐시를 지우다 Redis 를 멈추게 하거나, 옛 가격이 다시 보이거나, 조회수가 새거나, 남의 장바구니가 보이는 사고를 막을 수 있어요.'

# 1 SCAN + UNLINK
S1 = up(body=r'''n=0
for p in $(seq 1 1500); do echo "SET product:$p:price $p"; echo "SET product:$p:stock 1"; done > /tmp/.lab_cmd
for k in $(seq 1 400); do echo "SET product:42:review:$k r$k"; echo "SET product:420:review:$k r$k"; done >> /tmp/.lab_cmd
$R < /tmp/.lab_cmd >/dev/null; rm -f /tmp/.lab_cmd
$R dbsize > /srv/.lab_total
$R config resetstat >/dev/null
''')
b.nt('KEYS 없이 상품 42 의 캐시만 모두 지우기',
     f'상품 42 의 정보가 바뀌어 그 상품의 캐시(`product:42:` 로 시작하는 키, 리뷰까지 수백 개)를 모두 지워야 합니다. 예전에 `KEYS product:42:*` 로 지웠다가, 키가 수백만 개인 운영 Redis 가 몇 초 멈춰 모든 요청이 밀린 적이 있습니다. Redis 는 `{R}` 입니다.\n\n'
     '**`KEYS` 를 쓰지 않고** `product:42:` 로 시작하는 키를 모두 지우세요. `product:420:` 처럼 번호가 42 로 시작하는 다른 상품의 키는 남겨야 합니다.',
     f'`{R} --scan --pattern \'product:42:*\'` 는 SCAN 으로 조금씩 나눠 훑어 서버를 멈추지 않습니다. 나온 키를 `xargs {R} unlink` 로 지우면 큰 값도 백그라운드에서 풀어 줍니다. 패턴 끝의 `:` 덕분에 420 은 걸리지 않습니다.',
     f"{R} --scan --pattern 'product:42:*' | xargs -r -n 100 {R} unlink\n{R} --scan --pattern 'product:42:*' | wc -l; {R} exists product:420:price\n\n"
     "# KEYS 는 모든 키를 한 번에 훑어 그동안 다른 명령이 기다린다. SCAN 은 커서로 나눠 훑는다. 지울 키가 많으면 UNLINK 로 메모리 해제를 백그라운드에 맡긴다. 한 상품의 키를 자주 통째로 지운다면 키 이름에 버전을 넣어 바꾸는 방법도 있다",
     S1,
     [chk('상품 42 의 키가 하나도 없다', f'[ "$({R} --scan --pattern "product:42:*" | wc -l)" = 0 ] && [ "$({R} exists product:42:price)" = 0 ]'),
      chk('다른 상품(420 등)의 키는 그대로다', f'[ "$({R} dbsize)" = $(( $(cat /srv/.lab_total) - 402 )) ] && [ "$({R} get product:420:review:7)" = r7 ] && [ "$({R} get product:4:price)" = 4 ]'),
      chk('KEYS 를 쓰지 않았다', f'! {R} info commandstats | grep -q "^cmdstat_keys:"')])

# 2 버전으로 경쟁 막기
READ2 = (f"#!/bin/sh\n# 가격 읽기(cache-aside). 캐시에 없으면 DB 를 읽어 넣는다. DB 는 /srv/lab/db/price.txt(\"버전 가격\")\nR=\"{R}\"\n"
         "c=$($R get price:p1)\nif [ -n \"$c\" ]; then echo \"${c#*:}\"; exit 0; fi\n"
         "set -- $(cat /srv/lab/db/price.txt)\nsleep ${DELAY:-0}   # DB 가 느린 순간을 흉내 낸다\n"
         "$R set price:p1 \"$1:$2\" ex 600 >/dev/null\necho \"$2\"\n")
WRITE2 = (f"#!/bin/sh\n# 가격 바꾸기. 사용: write.sh 새가격. DB 의 버전을 하나 올리고 캐시는 지운다\nR=\"{R}\"\n"
          "set -- $(cat /srv/lab/db/price.txt) \"$1\"\necho \"$(($1 + 1)) $3\" > /srv/lab/db/price.txt\n$R del price:p1 >/dev/null\n")
S2 = up([('read.sh', READ2), ('write.sh', WRITE2)], 'mkdir -p db; echo "5 100" > db/price.txt\n')
RACE2 = ("grep -q 'sleep ${{DELAY' /srv/lab/read.sh && " f'echo "5 100" > /srv/lab/db/price.txt; {R} del price:p1 >/dev/null; DELAY=1 /srv/lab/read.sh >/dev/null & sleep 0.3; /srv/lab/write.sh {{p}} >/dev/null; wait; ')
b.nt('지운 직후 느린 읽기가 옛 가격을 다시 넣는 경쟁 막기',
     '가격을 바꾸면 `write.sh` 가 DB(`/srv/lab/db/price.txt`, `버전 가격`)를 고치고 캐시를 지웁니다. 그런데 가끔 옛 가격이 10분 동안 보입니다. 순서는 이렇습니다: ① 캐시가 빈 순간 `read.sh` 가 DB 에서 옛 가격을 읽음 → ② 그 사이 `write.sh` 가 새 가격을 쓰고 캐시를 지움 → ③ 느리게 돌아온 `read.sh` 가 옛 가격을 캐시에 넣음. `DELAY=1 read.sh` 로 느린 읽기를 흉내 낼 수 있습니다(이 `sleep` 줄은 지우지 마세요).\n\n'
     '캐시 값에 붙은 **버전**(`버전:가격`)을 이용해, 캐시에 있는 값보다 **버전이 낮은 값은 넣지 못하게** 하세요. 두 스크립트를 모두 고쳐도 됩니다. 평소처럼 캐시가 비었을 때 읽으면 DB 값이 채워져야 하고, 출력(가격만 한 줄)은 그대로입니다.',
     '"비교하고 넣기" 는 한 번에 일어나야 해서 Lua 스크립트(`EVAL`)가 맞습니다. 캐시 값의 버전을 읽어 새 버전보다 크거나 같으면 넣지 않습니다. 그리고 `write.sh` 가 캐시를 지우기만 하면 비교할 기준이 없으니, **새 버전 값을 같은 방식으로 넣게** 바꿉니다.',
     "cat > /srv/lab/vset.lua <<'EOF'\nlocal cur = redis.call('GET', KEYS[1])\nif cur then\n  local v = tonumber(string.match(cur, '^(%d+):'))\n  if v and v >= tonumber(ARGV[1]) then return 0 end\nend\n"
     "redis.call('SET', KEYS[1], ARGV[1] .. ':' .. ARGV[2], 'EX', 600)\nreturn 1\nEOF\n"
     f"sed -i 's#^$R set price:p1 \"$1:$2\" ex 600 >/dev/null#$R --eval /srv/lab/vset.lua price:p1 , \"$1\" \"$2\" >/dev/null#' /srv/lab/read.sh\n"
     f"sed -i 's#^$R del price:p1 >/dev/null#set -- $(cat /srv/lab/db/price.txt); $R --eval /srv/lab/vset.lua price:p1 , \"$1\" \"$2\" >/dev/null#' /srv/lab/write.sh\n"
     "DELAY=1 /srv/lab/read.sh & sleep 0.3; /srv/lab/write.sh 300; wait; /srv/lab/read.sh\n\n"
     "# 지우기만 하는 cache-aside 는 '읽기가 늦게 끝나는' 순간에 옛 값을 되살린다. 값에 버전을 붙여 낮은 버전을 거절하거나, 짧은 지연 뒤 한 번 더 지우거나(이중 삭제), DB 변경 기록으로 캐시를 갱신한다",
     S2,
     [chk('느린 읽기가 끼어도 새 가격이 보인다', RACE2.format(p=200) + '[ "$(/srv/lab/read.sh)" = 200 ]'),
      chk('한 번 더 바꿔도 맞다', RACE2.format(p=250) + '/srv/lab/write.sh 260 >/dev/null; [ "$(/srv/lab/read.sh)" = 260 ]'),
      chk('캐시가 비었으면 DB 값으로 채운다', f'echo "9 777" > /srv/lab/db/price.txt; {R} del price:p1 >/dev/null; [ "$(/srv/lab/read.sh)" = 777 ] && {R} get price:p1 | grep -q 777 && [ "$(/srv/lab/read.sh)" = 777 ]')])

# 3 모아 둔 조회수
FLUSH3 = (f"#!/bin/sh\n# 1분마다 돈다. Redis 해시 views 에 모인 조회수를 DB(/srv/lab/db/views.txt 에 \"상품 수\" 줄로 덧붙임)로 넘기고 비운다\nR=\"{R}\"\n"
          "$R hgetall views | paste - - | tr '\\t' ' ' | grep . >> /srv/lab/db/views.txt\n"
          "sleep ${GAP:-0}   # DB 쓰기가 느린 순간을 흉내 낸다\n$R del views >/dev/null\n")
S3 = up([('flush.sh', FLUSH3)], 'mkdir -p db; : > db/views.txt\n')
LOAD3 = ("grep -q 'sleep ${GAP' /srv/lab/flush.sh && " f': > /srv/lab/db/views.txt; {R} del views views:flush >/dev/null; '
         f'(i=0; while [ $i -lt 60 ]; do {R} hincrby views p$((i % 3)) 1 >/dev/null; sleep 0.02; i=$((i + 1)); done) & '
         'for k in 1 2 3; do GAP=0.3 /srv/lab/flush.sh >/dev/null 2>&1; done; wait; /srv/lab/flush.sh >/dev/null 2>&1; ')
b.nt('모아 둔 조회수를 DB 로 넘기는 사이 늘어난 수 잃지 않기',
     f'조회할 때마다 `HINCRBY views 상품 1` 로 Redis 에 모았다가, `/srv/lab/flush.sh` 가 1분마다 모인 수를 DB(`/srv/lab/db/views.txt` 에 `상품 수` 줄을 덧붙임)로 넘기고 `views` 를 지웁니다. 그런데 DB 합계가 실제 조회수보다 적습니다. 읽은 뒤 지우기 전 사이에 늘어난 수가 함께 지워지기 때문입니다(`GAP=초` 로 그 사이를 늘릴 수 있습니다. 이 `sleep` 줄은 지우지 마세요).\n\n'
     f'`flush.sh` 를 고쳐서 넘기는 동안 조회수가 계속 늘어도 **하나도 잃지 않게** 하세요. 같은 수를 두 번 넘겨도 안 됩니다. Redis 는 `{R}` 입니다.',
     '`RENAME views views:flush` 는 한순간에 이름을 바꿔서, 그 뒤의 `HINCRBY` 는 새 `views` 에 쌓입니다. 바꾼 쪽(`views:flush`)을 넘기고 지우면 됩니다. 모인 게 없으면 RENAME 이 오류를 내니 확인하세요. `MULTI` 안에서 `HGETALL` 과 `DEL` 을 함께 실행하는 방법도 있습니다.',
     "cat > /srv/lab/flush.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6461\"\n"
     "if [ \"$($R exists views:flush)\" = 0 ]; then $R rename views views:flush >/dev/null 2>&1 || exit 0; fi\n"
     "$R hgetall views:flush | paste - - | tr '\\t' ' ' | grep . >> /srv/lab/db/views.txt\nsleep ${GAP:-0}\n$R del views:flush >/dev/null\nEOF\n"
     "redis-cli -p 6461 hincrby views p1 5; /srv/lab/flush.sh; cat /srv/lab/db/views.txt\n\n"
     "# '읽고 지우기' 사이에 들어온 쓰기는 사라진다. 이름 바꾸기나 MULTI 로 한 번에 떼어 내고, 떼어 낸 것은 DB 에 넘긴 뒤 지운다. 넘기다 죽어도 views:flush 가 남아 다음에 이어서 넘긴다(DB 에 쓴 직후 죽으면 두 번 넘어갈 수 있어, 정확히 한 번이 필요하면 DB 쪽에 멱등 키를 둔다)",
     S3,
     [chk('넘기는 동안 늘어난 조회수까지 모두 DB 에 있다', LOAD3 + 'awk \'{s += $2} END {exit !(s == 60)}\' /srv/lab/db/views.txt'),
      chk('상품별 합도 맞다', LOAD3 + '[ "$(awk \'{s[$1] += $2} END {for (k in s) print k, s[k]}\' /srv/lab/db/views.txt | sort | paste -sd,)" = "p0 20,p1 20,p2 20" ]')])

# 4 HAProxy 캐시
C4 = "/srv/haproxy/haproxy.cfg"
BACK_PL = ('use IO::Socket::INET; $SIG{CHLD}="IGNORE"; my $s=IO::Socket::INET->new(LocalPort=>9021,Listen=>50,ReuseAddr=>1) or die; '
           'while(my $c=$s->accept){ if(!fork){ my $r=<$c>; my ($p)=$r=~/^\\S+ (\\S+)/; my ($u,$l)=("guest"); '
           'while(defined($l=<$c>)){ last if $l=~/^\\r?$/; $u=$1 if $l=~/^Cookie:.*user=(\\w+)/i } '
           'open(my $f,">>","/srv/hits.log"); print $f "$p\\n"; close $f; '
           'my $b = $p=~m{^/api/cart} ? "cart of $u" : "file $p"; '
           'print $c "HTTP/1.1 200 OK\\r\\nContent-Type: text/plain\\r\\nCache-Control: max-age=60\\r\\nContent-Length: ".length($b)."\\r\\nConnection: close\\r\\n\\r\\n$b"; close $c; exit } close $c }\n')
CFG4 = """global
    stats socket /run/haproxy.sock mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s

frontend web
    bind *:8080
    default_backend app

backend app
    server a1 127.0.0.1:9021
"""
S4 = ("pkill -x haproxy 2>/dev/null; pkill -f '^perl /srv/back.pl' 2>/dev/null; sleep 0.5; rm -rf /srv/haproxy /srv/hits.log /tmp/*.txt; mkdir -p /srv/haproxy; "
      + put('/srv/back.pl', BACK_PL) + "; nohup perl /srv/back.pl >/dev/null 2>&1 & "
      + put(C4, CFG4) + f"; sleep 1; haproxy -D -f {C4} -p /run/haproxy.pid; sleep 1; curl -s -o /dev/null localhost:8080/static/app.js")
HITS = 'grep -c "^{p}$" /srv/hits.log 2>/dev/null'
b.nt('HAProxy 캐시를 정적 파일에만 켜기: 남의 장바구니가 보이지 않게',
     f'앞단 HAProxy(`{C4}`)에 캐시를 켜서 `/static/` 파일 요청이 뒤 서버까지 가지 않게 하려 합니다. 문제는 뒤 서버(다른 팀 담당이라 고칠 수 없음)가 **모든 응답에** `Cache-Control: max-age=60` 을 붙인다는 것입니다. 캐시를 그냥 켜면 `/api/cart`(쿠키 `user=` 에 따라 다른 장바구니)도 저장되어 다음 손님에게 남의 장바구니가 보입니다.\n\n'
     'HAProxy 캐시를 설정해 `/static/` 으로 시작하는 요청은 캐시에서 주고(같은 파일은 1분 동안 뒤 서버에 한 번만), `/api/` 요청은 **캐시에 넣지도 꺼내지도 않게** 하세요. 바꾼 뒤 HAProxy 를 다시 읽히세요(`haproxy -c` 로 검사 후 `-sf` 로 재시작). 뒤 서버가 받은 요청은 `/srv/hits.log` 에 한 줄씩 남습니다.',
     '`cache 이름` 구역(`total-max-size 메가바이트`, `max-age 초`)을 만들고, frontend 에 `http-request cache-use 이름 if 조건` 과 `http-response cache-store 이름 if 조건` 을 둡니다. 조건은 `{ path_beg /static/ }` 입니다. 응답 쪽에서는 요청 경로를 바로 볼 수 없으니 `http-request set-var(txn.static) bool(1) if { path_beg /static/ }` 로 기억해 두고 `if { var(txn.static) -m bool }` 로 씁니다.',
     f"cat > {C4} <<'EOF'\nglobal\n    stats socket /run/haproxy.sock mode 600 level admin\n\ndefaults\n    mode http\n    timeout connect 2s\n    timeout client 30s\n    timeout server 30s\n\n"
     "cache static\n    total-max-size 16\n    max-age 60\n\nfrontend web\n    bind *:8080\n    http-request set-var(txn.static) bool(1) if { path_beg /static/ }\n"
     "    http-request cache-use static if { var(txn.static) -m bool }\n    http-response cache-store static if { var(txn.static) -m bool }\n    default_backend app\n\nbackend app\n    server a1 127.0.0.1:9021\nEOF\n"
     f"haproxy -c -f {C4} && haproxy -D -f {C4} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\nsleep 1\n"
     "for i in 1 2 3; do curl -s localhost:8080/static/app.js; echo; done; curl -s -H 'Cookie: user=mina' localhost:8080/api/cart; echo; curl -s -H 'Cookie: user=jun' localhost:8080/api/cart; echo\nsort /srv/hits.log | uniq -c\n\n"
     "# 공유 캐시(앞단·CDN)는 사람마다 다른 응답을 저장하면 사고가 난다. 뒤 서버가 개인 응답에 Cache-Control: private(또는 no-store)을 붙이는 것이 근본 해결이고, 앞단에서는 캐시할 경로를 허용 목록으로 좁혀 이중으로 막는다",
     S4,
     [chk('같은 정적 파일은 뒤 서버에 한 번만 간다',
          'f=/static/x$(date +%N).css; for i in 1 2 3 4; do [ "$(curl -s -m 3 localhost:8080$f)" = "file $f" ] || exit 1; done; [ "$(' + HITS.format(p='$f') + ')" = 1 ]'),
      chk('장바구니는 손님마다 자기 것이고 늘 뒤 서버로 간다',
          'n0=$(' + HITS.format(p='/api/cart') + '); for u in mina jun mina jun; do [ "$(curl -s -m 3 -H "Cookie: user=$u" localhost:8080/api/cart)" = "cart of $u" ] || exit 1; done; [ $(( $(' + HITS.format(p='/api/cart') + ') - n0 )) = 4 ]'),
      chk('다른 /api/ 요청도 캐시하지 않는다', 'p=/api/me$(date +%N); curl -s -m 3 -o /dev/null localhost:8080$p; curl -s -m 3 -o /dev/null localhost:8080$p; [ "$(' + HITS.format(p='$p') + ')" = 2 ]')])

b.choice('운영 Redis 에서 KEYS 를 쓰면',
         '키가 500만 개인 운영 Redis 에서 `KEYS product:*` 를 실행했습니다. 그동안 다른 앱들의 `GET` 요청은 어떻게 될까요?',
         'Redis 는 명령을 한 줄로 서서 하나씩 처리합니다.',
         ['KEYS 가 끝날 때까지 모두 기다린다', '다른 스레드에서 따로 처리되어 영향이 없다', 'KEYS 가 자동으로 SCAN 으로 바뀐다', 'GET 이 KEYS 보다 먼저 끼어든다'], 0,
         'Redis 는 명령을 한 스레드에서 차례로 실행하므로 모든 키를 훑는 KEYS 가 끝날 때까지 다른 명령이 멈춥니다. SCAN 은 커서로 조금씩 나눠 훑어서 그 사이에 다른 명령이 처리됩니다.')

b.fill('공유 캐시에 저장되면 안 되는 응답',
       '뒤 서버가 로그인한 사람의 장바구니 응답에 붙여야 할 헤더입니다. 브라우저에는 저장해도 되지만 앞단·CDN 같은 공유 캐시에는 저장하면 안 됩니다. 빈칸을 고르세요.',
       '"이 사람만의 것" 이라는 뜻의 지시어입니다.',
       'Cache-Control: {0}, max-age=0',
       ['private', 'public', 'immutable', 'stale-while-revalidate=30'], [0],
       '`private` 는 브라우저 같은 개인 캐시에만 저장하라는 뜻이라 공유 캐시는 저장하지 않습니다. `public` 은 반대로 공유 캐시 저장을 허용하고, `immutable` 은 바뀌지 않는다는 뜻, `stale-while-revalidate` 는 만료 뒤에도 잠시 옛 값을 주라는 뜻입니다. 아예 어디에도 저장하지 않으려면 `no-store` 를 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# views 를 한순간에 views:flush 로 이름을 바꿔 떼어 낸 뒤, 떼어 낸 것만 넘기고 지운다. 그 사이의 새 조회수는 새 views 에 쌓인다. 앞 실행이 남긴 views:flush 가 있으면 그것부터 넘긴다
```edit /srv/lab/flush.sh
 R="redis-cli -p 6461"
-$R hgetall views | paste - - | tr '\\t' ' ' | grep . >> /srv/lab/db/views.txt
+if [ "$($R exists views:flush)" = 0 ]; then $R rename views views:flush >/dev/null 2>&1 || exit 0; fi
+$R hgetall views:flush | paste - - | tr '\\t' ' ' | grep . >> /srv/lab/db/views.txt
 sleep ${GAP:-0}   # DB 쓰기가 느린 순간을 흉내 낸다
-$R del views >/dev/null
+$R del views:flush >/dev/null
```

redis-cli -p 6461 hincrby views p1 5; /srv/lab/flush.sh; cat /srv/lab/db/views.txt

# '읽고 지우기' 사이에 들어온 쓰기는 사라진다. 이름 바꾸기나 MULTI 로 한 번에 떼어 내고, 떼어 낸 것은 DB 에 넘긴 뒤 지운다. 넘기다 죽어도 views:flush 가 남아 다음에 이어서 넘긴다(DB 에 쓴 직후 죽으면 두 번 넘어갈 수 있어, 정확히 한 번이 필요하면 DB 쪽에 멱등 키를 둔다)''',
    4: '''# 캐시 칸(cache static)을 만들고, 주소가 /static/ 으로 시작하는 요청에만 쓰고(cache-use) 담는다(cache-store). 응답 때는 주소를 볼 수 없어서 요청 때 표시(txn.static)를 남긴다
```edit /srv/haproxy/haproxy.cfg
 
+cache static
+    total-max-size 16
+    max-age 60
+
 frontend web
     bind *:8080
+    http-request set-var(txn.static) bool(1) if { path_beg /static/ }
+    http-request cache-use static if { var(txn.static) -m bool }
+    http-response cache-store static if { var(txn.static) -m bool }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for i in 1 2 3; do curl -s localhost:8080/static/app.js; echo; done; curl -s -H 'Cookie: user=mina' localhost:8080/api/cart; echo; curl -s -H 'Cookie: user=jun' localhost:8080/api/cart; echo
sort /srv/hits.log | uniq -c

# 공유 캐시(앞단·CDN)는 사람마다 다른 응답을 저장하면 사고가 난다. 뒤 서버가 개인 응답에 Cache-Control: private(또는 no-store)을 붙이는 것이 근본 해결이고, 앞단에서는 캐시할 경로를 허용 목록으로 좁혀 이중으로 막는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/vset.sh', runs=['DELAY=1 /srv/lab/read.sh & sleep 0.3; /srv/lab/write.sh 300; wait; /srv/lab/read.sh   # 마지막 줄이 300'], also=[('/srv/lab/read.sh', '\n#!/bin/sh\n# 가격 읽기(cache-aside). 캐시에 없으면 DB 를 읽어 넣는다. DB 는 /srv/lab/db/price.txt("버전 가격")\nR="redis-cli -p 6461"\nc=$($R get price:p1)\nif [ -n "$c" ]; then echo "${c#*:}"; exit 0; fi\nset -- $(cat /srv/lab/db/price.txt)\nsleep ${DELAY:-0}   # DB 가 느린 순간을 흉내 낸다\n#[ 캐시에 바로 넣지 말고 /srv/lab/vset.sh 버전 가격 으로 넣는다($1 = 버전, $2 = 가격)\n#| $R set price:p1 "$1:$2" ex 600 >/dev/null\n/srv/lab/vset.sh "$1" "$2"\n#]\necho "$2"\n'), ('/srv/lab/write.sh', '\n#!/bin/sh\n# 가격 바꾸기. 사용: write.sh 새가격. DB 의 버전을 하나 올리고 캐시도 바꾼다\nR="redis-cli -p 6461"\nset -- $(cat /srv/lab/db/price.txt) "$1"             # $1 = 지금 버전, $2 = 지금 가격, $3 = 새 가격\necho "$(($1 + 1)) $3" > /srv/lab/db/price.txt\n#[ 캐시를 지우지 말고, 올린 버전($1 + 1)과 새 가격을 /srv/lab/vset.sh 로 넣는다\n#> 지우기만 하면 비교할 버전이 없어서, 늦게 돌아온 읽기의 옛 값을 막을 수 없다\n#| $R del price:p1 >/dev/null\n/srv/lab/vset.sh "$(($1 + 1))" "$3"\n#]\n')], hint='Lua 에서 "있고, 크거나 같다" 는 `cur and have >= 수` 입니다. `ARGV[1]` 은 글자라 `tonumber(ARGV[1])` 로 숫자로 바꿔 비교합니다. `write.sh` 가 캐시를 지우기만 하면 비교할 기준이 없으니, 새 버전 값을 같은 방식으로 넣게 바꿉니다.', desc=[('두 스크립트를 모두 고쳐도 됩니다.', '버전을 비교해 넣는 일은 새 스크립트 `/srv/lab/vset.sh` 가 맡고, 두 스크립트가 이것을 부르게 합니다.')], code=r'''
#!/bin/sh
# 캐시에 "버전:가격" 을 넣는다. 캐시의 버전이 더 높거나 같으면 넣지 않는다. 사용: vset.sh 버전 가격
R="redis-cli -p 6461"
# Redis 안에서 한 번에 도는 Lua. cur = 지금 캐시 값(없으면 false), have = 그 버전, ARGV[1] = 넣으려는 버전
#[ 넣지 않을 조건을 SKIP 에 Lua 로 적는다: cur 가 있고 have 가 넣으려는 버전 이상일 때(숫자로 바꾸는 함수는 tonumber)
#> 느리게 돌아온 읽기가 가져온 옛 버전은 여기서 걸러진다
#| SKIP="false"
SKIP="cur and have >= tonumber(ARGV[1])"
#]
LUA="local cur = redis.call('GET', KEYS[1])
local have = cur and tonumber(string.match(cur, '^%d+')) or 0
if $SKIP then return 0 end
redis.call('SET', KEYS[1], ARGV[1] .. ':' .. ARGV[2], 'EX', 600)
return 1"
$R eval "$LUA" 1 price:p1 "$1" "$2" >/dev/null
'''),
})

if __name__ == '__main__':
    preview(b)
