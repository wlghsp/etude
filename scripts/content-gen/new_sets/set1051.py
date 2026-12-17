import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1051: 미들웨어 단원 27(동시성·이벤트) 실습 — 동시성 상황집 115 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 미들웨어 분야 실습 문항 비율 25.9%(공개 기준 29%), 단원 27 은 24%. 번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 샌드박스 linux: 이미지의 진짜 redis-server(6.0)로 여러 프로세스가 같이 쓰는 분산 락·펜싱 토큰·요청 제한·재고 차감을 직접 만든다.
#   Redis 6.0 이라 SET 의 GET 옵션·EXPIRE NX·FUNCTION 은 없다. 6.2 이상 명령을 풀이에 쓰지 않는다.
# 비교한 세트: 100(파일 락·mkdir 락·멱등 키 합계, 한 컴퓨터 안), 115(stale pid 파일·재시도·중복 처리), 1040(Redis Stream), 767(Redis 운영).
#   겹치지 않게 "여러 서버가 공유하는 Redis 위의 락" 만 다룬다: 토큰으로 잡기, 내 락만 지우기, 펜싱 토큰, 만료 없는 카운터 사고, 경쟁으로 초과 판매, 만료 없는 락 정리.
# 채점은 학습자가 쓴 스크립트를 여러 번(일부는 동시에) 실행해 결과를 본다.

R = "redis-cli -p 6392"
L = '/srv/lab'
# 명령별 호출 수(INFO commandstats). cs eval evalsha -> 두 명령의 calls 합
CS = "cs() { redis-cli -p 6392 INFO commandstats | tr -d '\\r' | awk -F'[:=,]' -v w=\" $* \" 'index(w, \" \" substr($1, 9) \" \") && $1 ~ /^cmdstat_/ {n += $3} END {print n + 0}'; }; "

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

COMMON = r'''set -e
cd /
R="redis-cli -p 6392"
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
redis-cli -p 6392 shutdown nosave >/dev/null 2>&1 || true
redis-server --port 6392 --save "" --appendonly no --daemonize yes >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
'''

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

S1 = setup('')
S2 = setup('')
S3 = setup('')
S4 = setup(r'''cat > /srv/lab/ratelimit.sh <<'EOF'
#!/bin/bash
# 사용법: ratelimit.sh 사용자  -> 이번 요청을 받으면 종료 0, 거절하면 1
# 규칙: 사용자마다 10초 창 안에서 5번까지
n=$(redis-cli -p 6392 INCR "rl:$1")
[ "$n" -le 5 ]
EOF
chmod +x /srv/lab/ratelimit.sh
$R SET rl:alice 999 >/dev/null; $R SET rl:dave 41 >/dev/null
$R SET session:alice "u-$RANDOM" EX 86400 >/dev/null
''')
S5 = setup(r'''cat > /srv/lab/buy.sh <<'EOF'
#!/bin/bash
# 사용법: buy.sh  -> 재고가 있으면 하나 팔고 종료 0, 없으면 1
s=$(redis-cli -p 6392 GET stock)
if [ "$s" -gt 0 ]; then
  sleep 0.1   # 결제 확인을 흉내 낸 지연
  redis-cli -p 6392 SET stock $(( s - 1 )) >/dev/null
  exit 0
fi
exit 1
EOF
chmod +x /srv/lab/buy.sh; $R SET stock 10 >/dev/null
''')
S6 = setup(r''': > /var/tmp/.lab_stale; : > /var/tmp/.lab_live
for n in report billing sync mail export backup index; do
  if [ $(( RANDOM % 2 )) = 0 ]; then $R SET lock:$n "w$RANDOM" >/dev/null; echo lock:$n >> /var/tmp/.lab_stale
  else $R SET lock:$n "w$RANDOM" PX $(( 86400000 + RANDOM )) >/dev/null; echo lock:$n >> /var/tmp/.lab_live; fi
done
[ -s /var/tmp/.lab_stale ] || { $R SET lock:cleanup w1 >/dev/null; echo lock:cleanup >> /var/tmp/.lab_stale; }
[ -s /var/tmp/.lab_live ] || { $R SET lock:rebuild w2 PX 86400000 >/dev/null; echo lock:rebuild >> /var/tmp/.lab_live; }
$R SET config:mode blue >/dev/null; $R SET session:kim "s$RANDOM" >/dev/null; $R SET locked_users 3 >/dev/null
''')

b = SetBuilder(1051, 'Redis 로 만드는 분산 락과 동시성 제어: 토큰으로 잡기, 내 락만 풀기, 펜싱 토큰, 요청 제한 사고, 초과 판매 막기, 만료 없는 락 정리',
               '여러 서버가 같은 Redis 를 함께 쓸 때 생기는 동시성 문제를 진짜 Redis 로 겪어 봅니다. 토큰과 만료 시간으로 락을 잡고, 남의 락을 지우지 않게 '
               '확인과 삭제를 한 번에 하고, 락이 만료된 뒤 늦게 도착한 쓰기를 펜싱 토큰으로 막습니다. 만료 없이 쌓인 요청 제한 카운터, 동시에 사면 초과 판매되는 재고, '
               '앱이 죽으며 남긴 만료 없는 락도 직접 고칩니다. 채점은 여러분이 쓴 스크립트를 여러 번, 일부는 동시에 실행해 봅니다.',
               'linux', '데이터베이스', 31, 0, '🔒',
               [{"title": "SET (NX, PX)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis 분산 락 패턴", "url": "https://redis.io/docs/latest/develop/use/patterns/distributed-locks/"},
                {"title": "EVAL (Lua 스크립트)", "url": "https://redis.io/docs/latest/commands/eval/"},
                {"title": "INCR 와 요청 제한 패턴", "url": "https://redis.io/docs/latest/commands/incr/"},
                {"title": "How to do distributed locking (펜싱 토큰)", "url": "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html"}], 1051)
b.use_case = '여러 서버가 같은 작업·재고·카운터를 동시에 건드릴 때, Redis 로 락·요청 제한·원자적 차감을 안전하게 만들고 사고를 고칠 수 있어요.'

# 1
b.nt('토큰과 만료 시간으로 락 잡는 스크립트',
     f'여러 서버의 정산 작업이 동시에 돌지 않게 Redis 락을 씁니다. `{L}/acquire.sh` 를 만드세요.\n\n'
     f'- 사용법: `bash {L}/acquire.sh 토큰` (토큰은 작업자마다 다른 문자열)\n'
     '- 키 `lock:billing` 이 **없을 때만** 값을 토큰으로 넣고, **30초 뒤 저절로 풀리게** 합니다. 잡았으면 종료 코드 0, 이미 누가 잡고 있으면 1 입니다.\n'
     '- "있는지 확인" 과 "넣기" 사이에 다른 서버가 끼어들 수 없게 **명령 하나로** 하세요(채점은 SETNX·EXPIRE·EXISTS·GET 을 따로 부르는지도 봅니다).\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '`SET` 하나에 "없을 때만" 과 "밀리초 만료" 옵션을 함께 줄 수 있습니다. 성공하면 `OK` 를 돌려주고, 이미 있으면 빈 값(nil)을 돌려줍니다.',
     f"cat > {L}/acquire.sh <<'EOF'\n#!/bin/bash\n[ \"$(redis-cli -p 6392 SET lock:billing \"$1\" NX PX 30000)\" = OK ]\nEOF\n"
     f"bash {L}/acquire.sh w1; echo $?\nbash {L}/acquire.sh w2; echo $?\n{R} GET lock:billing\n{R} PTTL lock:billing\n{R} DEL lock:billing\n\n"
     "# SETNX 뒤에 EXPIRE 를 따로 부르면 그 사이에 앱이 죽을 때 만료 없는 락이 남는다. SET ... NX PX 한 명령이면 함께 된다.\n"
     "# 값에 토큰을 넣는 까닭은 다음 문제(내 락만 풀기)에서 쓴다",
     S1,
     [chk('스크립트가 있다', f'[ -f {L}/acquire.sh ]'),
      chk('비어 있으면 명령 하나(SET NX)로 잡고, 토큰이 값으로 들어간다', CS + f'{R} DEL lock:billing >/dev/null; t=a$RANDOM; a=$(cs setnx expire pexpire exists get); bash {L}/acquire.sh $t >/dev/null 2>&1 && [ "$(cs setnx expire pexpire exists get)" = "$a" ] && [ "$({R} GET lock:billing)" = "$t" ]'),
      chk('이미 잡혀 있으면 1 로 끝나고 값을 바꾸지 않는다', f'{R} SET lock:billing other PX 30000 >/dev/null; ! bash {L}/acquire.sh b$RANDOM >/dev/null 2>&1 && [ "$({R} GET lock:billing)" = other ]'),
      chk('30초 뒤 저절로 풀린다', f'{R} DEL lock:billing >/dev/null; bash {L}/acquire.sh c$RANDOM >/dev/null 2>&1; t=$({R} PTTL lock:billing); [ "$t" -gt 25000 ] && [ "$t" -le 30000 ]; r=$?; {R} DEL lock:billing >/dev/null; exit $r')])

# 2
b.nt('내 락만 푸는 스크립트',
     f'작업이 끝나면 락을 풀어야 합니다. 그런데 작업이 30초를 넘기면 락이 만료되어 다른 작업자가 잡을 수 있고, 그때 그냥 `DEL` 하면 **남의 락**을 지우게 됩니다.\n\n'
     f'`{L}/release.sh` 를 만드세요. `bash {L}/release.sh 토큰` 은 `lock:billing` 의 값이 **그 토큰일 때만** 지우고 종료 0, 아니면 지우지 않고 1 로 끝납니다. '
     '값 확인과 삭제 사이에 락이 바뀔 수 없게 **Redis 안에서 한 번에** 하세요.',
     '`GET` 으로 확인한 뒤 `DEL` 을 따로 부르면 그 사이에 락이 만료되고 남이 잡을 수 있습니다. Redis 는 Lua 스크립트를 `EVAL` 로 받아 다른 명령 없이 한 번에 실행합니다. 키는 `KEYS[1]`, 값은 `ARGV[1]` 로 넘깁니다.',
     f"cat > {L}/release.sh <<'EOF'\n#!/bin/bash\n"
     "n=$(redis-cli -p 6392 EVAL \"if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end\" 1 lock:billing \"$1\")\n"
     "[ \"$n\" = 1 ]\nEOF\n"
     f"{R} SET lock:billing w2 PX 30000\nbash {L}/release.sh w1; echo $?   # 1, 남의 락\nbash {L}/release.sh w2; echo $?   # 0\n\n"
     "# Lua 스크립트가 도는 동안 Redis 는 다른 명령을 처리하지 않는다. 그래서 확인과 삭제 사이에 끼어들 틈이 없다",
     S2,
     [chk('확인과 삭제를 Redis 안에서 한 번에 한다(EVAL)', CS + f'{R} SET lock:billing q PX 30000 >/dev/null; a=$(cs eval evalsha); bash {L}/release.sh q >/dev/null 2>&1; [ "$(cs eval evalsha)" -gt "$a" ]'),
      chk('남의 토큰으로는 지우지 못하고 1 로 끝난다', f'{R} SET lock:billing w$RANDOM PX 30000 >/dev/null; v=$({R} GET lock:billing); ! bash {L}/release.sh x$RANDOM >/dev/null 2>&1 && [ "$({R} GET lock:billing)" = "$v" ]'),
      chk('내 토큰이면 지우고 0 으로 끝난다', f'{R} SET lock:billing m$RANDOM PX 30000 >/dev/null; v=$({R} GET lock:billing); bash {L}/release.sh "$v" >/dev/null 2>&1 && [ "$({R} EXISTS lock:billing)" = 0 ]'),
      chk('락이 없으면 1 로 끝난다', f'{R} DEL lock:billing >/dev/null; ! bash {L}/release.sh z$RANDOM >/dev/null 2>&1')])

# 3
b.nt('늦게 도착한 쓰기를 펜싱 토큰으로 막기',
     '락을 잡은 작업자가 오래 멈췄다 깨어나면, 그사이 락은 만료되어 다른 작업자가 같은 데이터를 바꿨을 수 있습니다. 늦게 깬 작업자의 쓰기가 새 값을 덮어쓰지 않게, '
     '락을 잡을 때마다 1씩 커지는 번호(펜싱 토큰)를 받고, **저장하는 쪽**이 지금까지 본 가장 큰 번호보다 작거나 같은 번호의 쓰기를 거절하게 합니다.\n\n'
     f'`{L}/write.sh` 를 만드세요. `bash {L}/write.sh 번호 값` 은 해시 `ledger` 의 `fence` 보다 번호가 **클 때만** `fence` 를 그 번호로, `value` 를 그 값으로 바꾸고 종료 0, '
     '아니면 아무것도 바꾸지 않고 1 로 끝납니다. `ledger` 가 없으면 `fence` 는 0 으로 봅니다. 비교와 쓰기는 Redis 안에서 한 번에 하세요.',
     '앞 문제처럼 `EVAL` 을 씁니다. `HGET` 결과가 없으면 Lua 에서 `false` 가 되니 `or 0` 으로 0 을 줍니다. 숫자 비교 전에 `tonumber` 로 바꾸세요(문자열 비교면 "10" < "9" 가 됩니다).',
     f"cat > {L}/write.sh <<'EOF'\n#!/bin/bash\n"
     "s=\"local cur = tonumber(redis.call('hget', KEYS[1], 'fence') or 0)\n"
     "if tonumber(ARGV[1]) > cur then redis.call('hset', KEYS[1], 'fence', ARGV[1], 'value', ARGV[2]) return 1 end\nreturn 0\"\n"
     "[ \"$(redis-cli -p 6392 EVAL \"$s\" 1 ledger \"$1\" \"$2\")\" = 1 ]\nEOF\n"
     f"bash {L}/write.sh 33 new; echo $?\nbash {L}/write.sh 32 old; echo $?   # 늦게 깬 작업자: 거절\n{R} HGETALL ledger\n\n"
     "# 번호는 락을 잡을 때 INCR fence:billing 처럼 받는다. 락 만료 시간만으로는 멈춘 작업자를 막을 수 없어서, 저장하는 쪽에서 번호로 거른다",
     S3,
     [chk('스크립트가 있다', f'[ -f {L}/write.sh ]'),
      chk('처음 쓰기와 더 큰 번호의 쓰기는 받아들인다',
          f'{R} DEL ledger >/dev/null; bash {L}/write.sh 9 a >/dev/null 2>&1 && bash {L}/write.sh 10 b >/dev/null 2>&1 && [ "$({R} HGET ledger value)" = b ] && [ "$({R} HGET ledger fence)" = 10 ]'),
      chk('작거나 같은 번호의 쓰기는 거절하고 값을 지킨다',
          f'{R} DEL ledger >/dev/null; bash {L}/write.sh 12 keep >/dev/null 2>&1; ! bash {L}/write.sh 9 old >/dev/null 2>&1 && ! bash {L}/write.sh 12 dup >/dev/null 2>&1 && '
          f'[ "$({R} HGET ledger value)" = keep ] && [ "$({R} HGET ledger fence)" = 12 ]'),
      chk('비교와 쓰기를 Redis 안에서 한 번에 한다(EVAL)', CS + f'{R} DEL ledger >/dev/null; a=$(cs eval evalsha); bash {L}/write.sh 3 z >/dev/null 2>&1; [ "$(cs eval evalsha)" -gt "$a" ]')])

# 4
b.nt('영원히 막힌 사용자 풀기: 만료 없는 요청 제한 카운터',
     f'"사용자마다 10초에 5번까지" 요청 제한을 `{L}/ratelimit.sh` 로 하고 있는데, 몇몇 사용자는 며칠째 계속 거절당합니다.\n\n'
     '1) 스크립트를 고쳐, 사용자마다 **첫 요청부터 10초 창** 안에서 5번까지 받고 그 뒤로는 거절하며, 창이 끝나면 카운터가 저절로 사라지게 하세요. 사용법과 종료 코드는 그대로입니다.\n'
     '2) 이미 만료 없이 남아 영원히 막고 있는 요청 제한 카운터(`rl:*`)를 정리하세요. 요청 제한과 상관없는 키는 건드리지 마세요.',
     '`INCR` 은 키가 없으면 0 에서 시작해 만들지만 만료 시간은 붙이지 않습니다. 카운터가 1 이 된 순간(창의 첫 요청)에 만료를 거세요. 만료가 없는 키는 `TTL` 이 -1 입니다.',
     f"{R} --scan --pattern 'rl:*' | while read k; do echo \"$k $({R} TTL $k)\"; done\n"
     f"cat > {L}/ratelimit.sh <<'EOF'\n#!/bin/bash\nn=$(redis-cli -p 6392 INCR \"rl:$1\")\n"
     "[ \"$n\" = 1 ] && redis-cli -p 6392 EXPIRE \"rl:$1\" 10 >/dev/null\n[ \"$n\" -le 5 ]\nEOF\n"
     f"{R} --scan --pattern 'rl:*' | while read k; do [ \"$({R} TTL \"$k\")\" = -1 ] && {R} DEL \"$k\"; done\n"
     f"for i in 1 2 3 4 5 6; do bash {L}/ratelimit.sh alice; echo $?; done\n{R} TTL rl:alice\n\n"
     "# INCR 과 EXPIRE 사이에 앱이 죽으면 또 만료 없는 키가 남을 수 있다. 더 단단하게 하려면 둘을 EVAL 한 번으로 묶거나 MULTI/EXEC 로 보낸다.\n"
     "# Redis 7 이상이면 EXPIRE 키 10 NX(만료가 없을 때만)도 쓸 수 있다",
     S4,
     [chk('만료 없이 남은 요청 제한 카운터가 없다', f'! {R} --scan --pattern "rl:*" | while read k; do [ "$({R} TTL "$k")" = -1 ] && echo "$k"; done | grep -q .'),
      chk('다른 키는 그대로다', f'[ "$({R} EXISTS session:alice)" = 1 ]'),
      chk('새 사용자는 5번까지 받고 6번째는 거절한다',
          f'u=t$(date +%N); ok=0; for i in 1 2 3 4 5; do bash {L}/ratelimit.sh $u >/dev/null 2>&1 && ok=$((ok+1)); done; [ $ok = 5 ] && ! bash {L}/ratelimit.sh $u >/dev/null 2>&1'),
      chk('카운터는 10초 안에 사라진다', f'u=e$(date +%N); bash {L}/ratelimit.sh $u >/dev/null 2>&1; t=$({R} TTL rl:$u); [ "$t" -ge 1 ] && [ "$t" -le 10 ]')])

# 5
b.nt('동시에 사면 초과 판매되는 재고 고치기',
     f'한정 판매 상품의 재고가 Redis 키 `stock` 에 있습니다. `{L}/buy.sh` 는 재고가 있으면 하나 팔고 종료 0, 없으면 1 로 끝납니다. 손님이 몰리면 재고보다 많이 팔립니다.\n\n'
     f'`buy.sh` 를 고쳐 **여러 손님이 동시에 실행해도** 판매 건수(종료 0 의 수)가 처음 재고와 정확히 같고, 다 팔린 뒤 `stock` 이 0 으로 끝나게 하세요. 사용법과 종료 코드는 그대로입니다. '
     f'(직접 시험하려면 `{R} SET stock 10` 뒤에 여러 개를 `&` 로 동시에 실행해 보세요.)',
     '읽고(GET) 계산해서 쓰는(SET) 사이에 다른 손님도 같은 값을 읽습니다(잃어버린 갱신). 읽기와 빼기를 한 명령으로 하는 `DECR` 은 뺀 뒤의 값을 돌려줍니다. 0 보다 작아졌으면 판 것이 아니니 되돌려 놓으세요.',
     f"cat > {L}/buy.sh <<'EOF'\n#!/bin/bash\nn=$(redis-cli -p 6392 DECR stock)\n"
     "if [ \"$n\" -ge 0 ]; then exit 0; fi\nredis-cli -p 6392 INCR stock >/dev/null   # 못 판 몫은 되돌린다\nexit 1\nEOF\n"
     f"{R} SET stock 10\nrm -f /tmp/sold; for i in $(seq 30); do (bash {L}/buy.sh && echo x >> /tmp/sold) & done; wait\nwc -l < /tmp/sold; {R} GET stock\n\n"
     "# Lua 로 'GET 해서 0 보다 크면 DECR' 을 한 번에 해도 된다. WATCH/MULTI/EXEC(낙관적 락)도 방법이지만 몰릴수록 재시도가 늘어난다",
     S5,
     [chk('동시에 30명이 사도 재고만큼만 팔린다',
          f'{R} SET stock 10 >/dev/null; rm -f /tmp/.sold; for i in $(seq 30); do (bash {L}/buy.sh >/dev/null 2>&1 && echo x >> /tmp/.sold) & done; wait; '
          f'[ "$(cat /tmp/.sold 2>/dev/null | wc -l)" = 10 ] && [ "$({R} GET stock)" = 0 ]'),
      chk('한 번 더 해도 같다',
          f's=$(( 3 + $(od -An -N1 -tu1 /dev/urandom) % 6 )); {R} SET stock $s >/dev/null; rm -f /tmp/.sold; for i in $(seq 20); do (bash {L}/buy.sh >/dev/null 2>&1 && echo x >> /tmp/.sold) & done; wait; '
          f'[ "$(cat /tmp/.sold 2>/dev/null | wc -l)" = $s ] && [ "$({R} GET stock)" = 0 ]'),
      chk('재고가 0 이면 팔지 않는다', f'{R} SET stock 0 >/dev/null; ! bash {L}/buy.sh >/dev/null 2>&1 && [ "$({R} GET stock)" = 0 ]')])

# 6
b.nt('앱이 죽으며 남긴 만료 없는 락 정리',
     '예전 버전 앱이 `SETNX` 로만 락을 잡다가 죽어서, 만료 시간이 없는 락이 남아 몇몇 작업이 영영 시작되지 못합니다. 지금 버전이 잡은 락은 만료 시간이 있습니다.\n\n'
     f'`lock:` 으로 시작하는 키 가운데 **만료 시간이 없는 것만** 지우세요. 만료 시간이 있는 락과 `lock:` 으로 시작하지 않는 키는 그대로 둡니다. Redis 는 `{R}` 로 접속합니다.',
     '운영 Redis 에서 `KEYS` 는 모든 키를 한 번에 훑어 서버를 멈추게 할 수 있어 `SCAN`(redis-cli 의 `--scan --pattern`)을 씁니다. 키마다 `TTL` 이 -1 이면 만료가 없는 키입니다.',
     f"{R} --scan --pattern 'lock:*' | while read k; do echo \"$k $({R} TTL \"$k\")\"; done\n"
     f"{R} --scan --pattern 'lock:*' | while read k; do [ \"$({R} TTL \"$k\")\" = -1 ] && {R} DEL \"$k\"; done\n"
     f"{R} --scan --pattern 'lock:*'\n\n"
     "# 확인(TTL)과 삭제(DEL) 사이에 그 키가 새 락으로 바뀔 수 있다. 앱을 멈춘 정비 시간에 하거나, Lua 로 'TTL 이 -1 이면 DEL' 을 한 번에 한다",
     S6,
     [chk('만료 없는 락이 모두 지워졌다', f'for k in $(cat /var/tmp/.lab_stale); do [ "$({R} EXISTS $k)" = 0 ] || exit 1; done'),
      chk('만료 시간이 있는 락은 남았다', f'for k in $(cat /var/tmp/.lab_live); do [ "$({R} EXISTS $k)" = 1 ] || exit 1; done'),
      chk('lock: 이 아닌 키는 그대로다', f'[ "$({R} EXISTS config:mode session:kim locked_users)" = 3 ]')])

b.choice('락 값에 토큰을 넣는 까닭',
         '분산 락을 `SET lock:job 1 NX PX 30000` 처럼 값 `1` 로 잡고, 끝나면 `DEL lock:job` 으로 풀고 있습니다. 어떤 사고가 날 수 있나요?',
         '작업이 30초보다 오래 걸린 경우를 떠올려 보세요.',
         ["내 락이 만료된 뒤 남이 잡은 락을 내가 지워, 세 번째 작업자까지 동시에 들어온다", "두 작업자가 같은 밀리초에 SET NX 를 보내면 원자성이 깨져 둘 다 OK 를 받고 함께 들어온다", "PX 로 건 만료 키가 DEL 뒤에도 만료 목록에 남아, 작업이 반복될수록 Redis 메모리가 계속 늘어난다", "DEL 이 키를 지우는 동안 Redis 전체가 잠겨, 작업자가 많으면 다른 명령이 모두 멈춘다"], 0,
         '값이 모두 같으면 누구의 락인지 모릅니다. 내 락이 만료되고 B 가 잡은 뒤 내가 DEL 하면 B 의 락이 사라지고 C 가 또 들어옵니다. 작업자마다 다른 토큰을 넣고, 값이 내 토큰일 때만 지웁니다(Lua 로 한 번에). SET NX 는 원자적이라 두 명이 동시에 OK 를 받지는 않습니다.')

b.fill('없을 때만 잡고 30초 뒤 풀리는 락',
       '키 `lock:job` 이 없을 때만 내 토큰으로 넣고 30초 뒤 저절로 사라지게 하려 합니다. 빈칸을 고르세요.',
       '"없을 때만" 과 "밀리초 단위 만료" 옵션입니다.',
       'SET lock:job w1-8f3a {0} {1} 30000',
       ['NX', 'PX', 'XX', 'EX', 'KEEPTTL'], [0, 1],
       '`NX` 는 키가 없을 때만, `PX` 는 밀리초 만료입니다(`EX` 면 초 단위라 30000초가 됩니다). `XX` 는 있을 때만이라 반대이고, `KEEPTTL` 은 기존 만료를 유지하는 옵션입니다.')

if __name__ == '__main__':
    preview(b)
