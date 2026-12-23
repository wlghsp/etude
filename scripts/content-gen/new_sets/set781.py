import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 781: 시스템 설계 단원 77 "비동기와 큐" 의 실습. redis 리스트 큐 + 셸 작업자로 "중복 처리" 와 "독약 메시지" 를 실제로 일으키고, 작업자를 고쳐 결과를 센다.
# 비교한 기존 세트(DB 에서 질의): 미들웨어 100(멱등 키 객관식·이벤트 ID 별 합계 11번·flock), 115(재시도 루프·같은 이벤트를 두 번 돌려도 한 번만 10번(done.ids 파일)),
#   데이터베이스 637(UNIQUE 로 만든 멱등 주문)·638(SKIP LOCKED 작업 큐, 데드락 재시도), 60(RPUSH/LPOP 로 작업 큐), 66·101(ack·DLQ 개념 객관식), 767·527(Redis 운영·캐시).
#   새 각도: 작업자가 "원장에 쓴 뒤 확인 전에 죽는 것" 과 "쓰기 전에 죽는 것" 을 둘 다 겪는 재전달 환경에서, 처리 전 표시(SET NX)는 유실을 만들고
#   받는 쪽(원장)을 보고 거르는 것만 맞는다는 점을 측정한다. 115:10 은 같은 입력을 두 번 읽는 파일 재실행이고 죽는 순간이 없다. 독약 메시지가 큐 앞을 막는 현상은 기존 세트에 없다.
# 샌드박스: etude-linux (Redis 6.0.16 이라 LMOVE 가 없다. RPOPLPUSH 사용, root, dash). 채점은 재전달 환경(run_all.sh)을 새 결제번호로 다시 돌려 원장의 줄 수를 센다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

REDIS_CONF = "port 6390\nbind 127.0.0.1\ndaemonize yes\ndir /srv/lab/data\nsave \"\"\nappendonly no\npidfile /srv/lab/redis.pid\nlogfile /srv/lab/redis.log\n"
RESTART = "redis-cli -p 6390 ping >/dev/null 2>&1 || { redis-server /srv/lab/redis.conf >/dev/null 2>&1; i=0; while ! redis-cli -p 6390 ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }"
CLEAN = ("redis-cli -p 6390 shutdown nosave 2>/dev/null; pkill -9 -x redis-server 2>/dev/null; rm -rf /srv/lab /tmp/dup.txt; mkdir -p /srv/lab/data; sleep 0.3; "
         + put('/srv/lab/redis.conf', REDIS_CONF) + "; " + RESTART + "; ")

RUN_ALL = """#!/bin/sh
# 작업자(worker.sh)를 돌리다가 죽으면, 처리 중이던 메시지를 큐로 되돌려(재전달) 작업자를 다시 띄운다.
# 큐가 비면 끝난다(최대 40번). 수정하지 않는다.
export LAB_SUP=1
r="redis-cli -p 6390"
i=0
while [ $i -lt 40 ]; do
  setsid -w sh /srv/lab/worker.sh
  while m=$($r rpop pay:inflight); [ -n "$m" ]; do $r rpush pay:queue "$m" >/dev/null; done
  [ "$($r llen pay:queue)" = 0 ] && break
  i=$((i+1))
done
"""
RESET = """#!/bin/sh
# 처음 상태로 되돌린다: 원장과 redis 를 비우고 payments.txt 의 결제를 큐에 다시 넣는다.
r="redis-cli -p 6390"
$r flushall >/dev/null
: > /srv/lab/ledger.txt
while read id amt; do $r lpush pay:queue "$id:$amt" >/dev/null; done < /srv/lab/payments.txt
"""
WORKER = """#!/bin/sh
# 결제 작업자: 큐(pay:queue)에서 메시지("결제번호:금액")를 꺼내 처리 중 목록(pay:inflight)에 두고,
# 결제 모듈(pay.sh)을 부른 뒤 처리 중 목록에서 지운다(처리 완료 표시).
r="redis-cli -p 6390"
while :; do
  msg=$($r rpoplpush pay:queue pay:inflight)
  [ -z "$msg" ] && break
  id=${msg%%:*}; amt=${msg#*:}
  sh /srv/lab/pay.sh "$id" "$amt"
  $r lrem pay:inflight 1 "$msg" >/dev/null
done
"""
DIE = """die() { $r incr crashes >/dev/null; set -- $(awk '{print $5, $6}' /proc/$$/stat); [ "$1" = "$2" ] && /bin/kill -9 -- "-$1"; exit 1; }
"""
PAY_DUP = """#!/bin/sh
# 결제 모듈 (수정하지 않는다): pay.sh 결제번호 금액  ->  /srv/lab/ledger.txt 에 "결제번호 금액" 한 줄을 더한다.
# 실습용 장애: 결제번호 끝의 숫자 n 이 4 의 배수이면 원장에 쓴 직후, 7 로 나눈 나머지가 3 이면(4 의 배수가 아닐 때) 원장에 쓰기 직전에,
# 그 결제를 처음 처리할 때 작업자 프로세스가 통째로 죽는다(배포·메모리 부족 같은 사고를 흉내 낸다).
[ -n "$LAB_SUP" ] || { echo "run_all.sh 로 실행하세요" >&2; exit 2; }
r="redis-cli -p 6390"
id=$1; amt=$2; n=${id##*-}
t=$($r incr "attempts:$id")
""" + DIE + """[ "$t" = 1 ] && [ $((n % 4)) != 0 ] && [ $((n % 7)) = 3 ] && die
echo "$id $amt" >> /srv/lab/ledger.txt
[ "$t" = 1 ] && [ $((n % 4)) = 0 ] && die
exit 0
"""
PAY_POISON = """#!/bin/sh
# 결제 모듈 (수정하지 않는다): pay.sh 결제번호 금액  ->  /srv/lab/ledger.txt 에 "결제번호 금액" 한 줄을 더한다.
# 오래된 모듈이라 금액이 숫자가 아니면 작업자 프로세스가 통째로 죽는다(몇 번을 다시 해도 같다).
[ -n "$LAB_SUP" ] || { echo "run_all.sh 로 실행하세요" >&2; exit 2; }
r="redis-cli -p 6390"
id=$1; amt=$2
""" + DIE + """case "$amt" in ''|*[!0-9]*) die;; esac
echo "$id $amt" >> /srv/lab/ledger.txt
exit 0
"""
MD5 = lambda s: hashlib.md5(s.encode()).hexdigest()


def base(pay, payments_cmd):
    return (CLEAN + put('/srv/lab/run_all.sh', RUN_ALL) + "; " + put('/srv/lab/reset.sh', RESET) + "; " + put('/srv/lab/worker.sh', WORKER) + "; " + put('/srv/lab/pay.sh', pay) + "; "
            + payments_cmd + "; sh /srv/lab/reset.sh")


# 결제 20건: 번호 1..20, 금액은 실행마다 다르다
PAYMENTS = "t=$(date +%s%N | cut -c1-13); : > /srv/lab/payments.txt; n=1; while [ $n -le 20 ]; do echo \"pay-$t-$n $((1000 + (n * 53 + t) % 900))\" >> /srv/lab/payments.txt; n=$((n+1)); done"
# 독약이 섞인 결제 10건: 4번 결제의 금액이 숫자가 아니다
PAYMENTS_POISON = ("t=$(date +%s%N | cut -c1-13); : > /srv/lab/payments.txt; n=1; while [ $n -le 10 ]; do a=$((1000 + (n * 53 + t) % 900)); [ $n = 4 ] && a=ERR; "
                   "echo \"pay-$t-$n $a\" >> /srv/lab/payments.txt; n=$((n+1)); done")

# ---- 채점 공통: 재전달 환경을 새 결제번호로 다시 돌린다 (임시 파일은 /srv/lab/.g* 에만 두고 끝나면 지운다)
G_HEAD = ("R='redis-cli -p 6390'; " + RESTART + "; trap 'rm -f /srv/lab/.g*; $R flushall >/dev/null 2>&1; : > /srv/lab/ledger.txt; "
          "while read i a; do $R lpush pay:queue \"$i:$a\" >/dev/null 2>&1; done < /srv/lab/payments.txt' EXIT; ")
# replay N D : 결제 N건을 새 번호로 큐에 넣고(D 번째마다 같은 메시지를 한 번 더 넣는다. 0 이면 없음) run_all.sh 를 돌린다. 기대 원장은 .gexp
G_REPLAY = ("replay() { n=$1; d=$2; tk=$(date +%s%N | cut -c1-13); $R flushall >/dev/null; : > /srv/lab/ledger.txt; : > /srv/lab/.gexp; i=1; "
            "while [ $i -le $n ]; do a=$((1000 + (i * 53 + tk) % 900)); echo \"pay-$tk-$i $a\" >> /srv/lab/.gexp; $R lpush pay:queue \"pay-$tk-$i:$a\" >/dev/null; "
            "if [ $d -gt 0 ] && [ $((i % d)) = 0 ]; then $R lpush pay:queue \"pay-$tk-$i:$a\" >/dev/null; fi; i=$((i+1)); done; "
            "timeout 8 sh /srv/lab/run_all.sh >/dev/null 2>&1; pkill -f '[s]h /srv/lab/worker.sh' 2>/dev/null; sort /srv/lab/.gexp > /srv/lab/.gexps; sort /srv/lab/ledger.txt > /srv/lab/.gled; }; ")
# replay_p N P : 독약 P 개를 섞은 결제 N건. 독약은 번호 2+k*4 번째(k=0..P-1)이고 시작 위치가 실행마다 달라진다. 기대 원장은 .gexp(정상 결제), 기대 dead 목록은 .gdead
G_REPLAY_P = ("replay_p() { n=$1; p=$2; pv=$3; tk=$(date +%s%N | cut -c1-13); $R flushall >/dev/null; : > /srv/lab/ledger.txt; : > /srv/lab/.gexp; : > /srv/lab/.gdead; s=$((2 + tk % 3)); i=1; "
              "while [ $i -le $n ]; do a=$((1000 + (i * 53 + tk) % 900)); bad=0; k=0; while [ $k -lt $p ]; do [ $i = $((s + k * 4)) ] && bad=1; k=$((k+1)); done; "
              "if [ $bad = 1 ]; then echo \"pay-$tk-$i:$pv\" >> /srv/lab/.gdead; $R lpush pay:queue \"pay-$tk-$i:$pv\" >/dev/null; "
              "else echo \"pay-$tk-$i $a\" >> /srv/lab/.gexp; $R lpush pay:queue \"pay-$tk-$i:$a\" >/dev/null; fi; i=$((i+1)); done; "
              "timeout 8 sh /srv/lab/run_all.sh >/dev/null 2>&1; pkill -f '[s]h /srv/lab/worker.sh' 2>/dev/null; sort /srv/lab/.gexp > /srv/lab/.gexps; sort /srv/lab/ledger.txt > /srv/lab/.gled; "
              "sort /srv/lab/.gdead > /srv/lab/.gdeads; $R lrange pay:dead 0 -1 | sort > /srv/lab/.gdeadl; }; ")
EXP_CRASH = "$(awk -v n=$n 'BEGIN{c=0; for(i=1;i<=n;i++) if(i%4==0||i%7==3) c++; print c}')"


def untouched(pay):
    return chk('결제 모듈과 재전달 스크립트는 그대로다',
               f"[ \"$(md5sum < /srv/lab/pay.sh | cut -d' ' -f1)\" = {MD5(pay)} ] && [ \"$(md5sum < /srv/lab/run_all.sh | cut -d' ' -f1)\" = {MD5(RUN_ALL)} ]")


b = SetBuilder(781, '결제 큐 실습: 원장에 두 번 찍히는 결제, 죽었다 살아난 작업자, 뒤의 결제를 막는 메시지 하나',
               'redis 리스트로 만든 결제 큐와 셸 작업자를 실제로 돌려 봅니다. 작업자가 결제를 처리하는 도중에 죽으면 메시지가 다시 전달되고, 그 사이 원장에 같은 결제가 두 번 찍히거나 한 건이 빠집니다. '
               '그 현상을 눈으로 확인하고, 작업자를 고쳐 같은 장애를 다시 겪게 하면서 원장의 줄 수를 세어 확인합니다. 처리할 수 없는 메시지 하나가 뒤의 결제를 모두 막는 현상도 다룹니다.',
               'linux', '시스템 설계', 77, 822, '📨',
               [{"title": "Redis RPOPLPUSH (안전한 큐 패턴)", "url": "https://redis.io/docs/latest/commands/rpoplpush/"},
                {"title": "Amazon SQS 가시성 제한 시간", "url": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html"}], 781)

# ---------------------------------------------------------------- 1 재현
T1_LEDGER = ("[ -s /tmp/dup.txt ] && [ \"$(awk '{print $1}' /srv/lab/ledger.txt | sort | uniq -d | sort | md5sum)\" = \"$(sort /tmp/dup.txt | md5sum)\" ] "
             "&& [ \"$(sort /tmp/dup.txt | uniq -d | wc -l)\" = 0 ]")
b.nt('결제 원장에 같은 결제가 두 번 찍혀 있다',
     "`/srv/lab/` 에 결제 처리 흐름이 있습니다. 큐(redis 리스트 `pay:queue`, 포트 6390)에 `결제번호:금액` 메시지 20건이 들어 있고, `worker.sh` 가 한 건씩 꺼내 결제 모듈 `pay.sh` 를 부르면 `ledger.txt`(원장)에 `결제번호 금액` 한 줄이 더해집니다. "
     "작업자가 도중에 죽으면 `run_all.sh` 가 처리 중이던 메시지를 큐로 되돌려(재전달) 작업자를 다시 띄웁니다.\n\n"
     "`sh /srv/lab/run_all.sh` 로 20건을 처리해 보세요. 이 환경은 가끔 작업자가 죽는 사고를 겪습니다. 처리가 끝난 뒤, 원장에 **두 줄 이상 찍힌 결제번호**를 모두 찾아 `/tmp/dup.txt` 에 한 줄에 하나씩 적으세요. "
     "(처음 상태로 되돌리려면 `sh /srv/lab/reset.sh`)",
     '큐가 비면 `run_all.sh` 는 끝납니다. 원장은 한 줄이 결제 한 번이니, 결제번호 칸만 뽑아 같은 값이 겹치는 것을 찾으면 됩니다.',
     "sh /srv/lab/run_all.sh        # 중간에 'Killed' 가 몇 번 보인다 (작업자가 죽었다가 다시 뜬 흔적)\n"
     "wc -l /srv/lab/ledger.txt       # 20건인데 줄은 더 많다\n"
     "awk '{print $1}' /srv/lab/ledger.txt | sort | uniq -d > /tmp/dup.txt\n"
     "cat /tmp/dup.txt\n\n"
     "# 원장에 쓴 직후 확인 표시 전에 죽은 작업자의 메시지는 재전달돼 한 번 더 처리됩니다. 쓰기 전에 죽은 메시지는 다시 처리돼도 한 줄만 남습니다.",
     base(PAY_DUP, PAYMENTS),
     [chk('/tmp/dup.txt 가 원장에서 두 번 이상 찍힌 결제번호와 같다', T1_LEDGER),
      chk('원장이 큐를 끝까지 비운 실제 실행 결과다',
          "R='redis-cli -p 6390'; [ \"$($R llen pay:queue)\" = 0 ] && [ \"$($R llen pay:inflight)\" = 0 ] && [ \"$($R --scan --pattern 'attempts:*' | wc -l)\" = 20 ] "
          "&& [ \"$($R get crashes)\" = 8 ] && [ \"$(awk '{print $1}' /srv/lab/ledger.txt | sort -u | wc -l)\" = 20 ] && [ \"$(awk '{print $1}' /srv/lab/ledger.txt | sort | uniq -c | awk '$1>2' | wc -l)\" = 0 ]")])

# ---------------------------------------------------------------- 2 고치기
b.nt('작업자가 죽었다 살아나면 원장에 같은 결제가 두 번 찍힌다',
     "같은 `/srv/lab/` 의 결제 처리 흐름입니다. 큐(`pay:queue`)의 메시지(`결제번호:금액`)를 `worker.sh` 가 꺼내 `pay.sh`(결제 모듈, 원장 `ledger.txt` 에 한 줄을 더함)를 부르고, 부른 뒤에 처리 완료를 표시합니다. 작업자가 죽으면 `run_all.sh` 가 처리 중이던 메시지를 큐로 되돌려 다시 띄웁니다.\n\n"
     "이 환경에서는 작업자가 결제를 처리하는 도중 **아무 순간에나** 죽습니다(원장에 쓰기 전에 죽기도, 쓴 뒤 완료 표시 전에 죽기도 합니다). 또 생산자의 재시도 때문에 **같은 메시지가 큐에 두 번** 들어오기도 합니다. "
     "`sh /srv/lab/run_all.sh` 를 돌려 보면 원장에 같은 결제가 두 줄 찍힙니다.\n\n"
     "`worker.sh` 만 고쳐서, 작업자가 언제 죽든 같은 메시지가 몇 번 오든 **결제마다 원장에 정확히 한 줄**(금액도 메시지의 금액 그대로)이 되게 하세요. `pay.sh` 와 `run_all.sh` 는 고치지 않습니다. 모든 결제는 `pay.sh` 를 거쳐 처리해야 합니다. (다시 해 보려면 `sh /srv/lab/reset.sh`)",
     '"이미 했다" 는 사실을 어디에 적어 두느냐가 문제입니다. 표시를 해 둔 곳과 실제 결과가 쌓이는 곳이 서로 다른 순간에 바뀌면, 그 사이에 죽었을 때 어느 쪽이 맞는지 알 수 없습니다. 실행 전에 표시를 남기는 방식은 쓰기 전에 죽은 결제가 어떻게 되는지도 따져 보세요.',
     "cat > /srv/lab/worker.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "r=\"redis-cli -p 6390\"\n"
     "while :; do\n"
     "  msg=$($r rpoplpush pay:queue pay:inflight)\n"
     "  [ -z \"$msg\" ] && break\n"
     "  id=${msg%%:*}; amt=${msg#*:}\n"
     "  grep -q \"^$id \" /srv/lab/ledger.txt || sh /srv/lab/pay.sh \"$id\" \"$amt\"\n"
     "  $r lrem pay:inflight 1 \"$msg\" >/dev/null\n"
     "done\n"
     "EOF\n"
     "sh /srv/lab/reset.sh && sh /srv/lab/run_all.sh\n"
     "sort /srv/lab/ledger.txt | awk '{print $1}' | uniq -d    # 없다\n\n"
     "# 결과가 실제로 쌓이는 곳(원장)에서 \"이미 있나\" 를 확인한 뒤에만 쓰므로, 쓴 뒤에 죽어 재전달된 메시지도 같은 메시지가 두 번 들어온 경우도 한 줄만 남습니다. 쓰기 전에 죽은 메시지는 원장에 없으니 재전달 때 정상 처리됩니다.\n"
     "# redis 에 SET key NX 로 \"처리함\" 표시를 먼저 남기는 방식은 중복은 막지만, 표시한 뒤 결제를 쓰기 전에 죽으면 재전달된 메시지가 \"이미 했다\" 로 건너뛰어져 결제가 빠집니다.\n"
     "# 표시를 결제 뒤에 남기면 쓴 직후 표시 전에 죽는 순간에 다시 중복이 생깁니다. \"진행 중 → 완료\" 두 단계 표시도 부족합니다: 진행 중 표시만 남은 채 죽으면 쓰기 전에 죽었는지 쓴 뒤에 죽었는지 표시만으로는 구별할 수 없습니다. 정답은 사실상 \"원장을 직접 확인\"입니다: 결과가 쌓이는 곳을 확인하는 것이 두 순간을 모두 막습니다(작업자가 하나일 때). 작업자가 여럿이면 원장 쪽에 UNIQUE 같은 제약이 필요합니다.",
     base(PAY_DUP, PAYMENTS),
     [untouched(PAY_DUP),
      chk('작업자가 죽는 장애를 겪어도 결제마다 원장에 정확히 한 줄이다',
          G_HEAD + G_REPLAY + "replay 24 0; cmp -s /srv/lab/.gexps /srv/lab/.gled"),
      chk('큐와 처리 중 목록이 비고 모든 결제가 결제 모듈을 거쳤다',
          G_HEAD + G_REPLAY + "replay 20 0; n=20; [ \"$($R llen pay:queue)\" = 0 ] && [ \"$($R llen pay:inflight)\" = 0 ] && [ \"$($R --scan --pattern 'attempts:*' | wc -l)\" = 20 ] && [ \"$($R get crashes)\" = " + EXP_CRASH + " ]"),
      chk('같은 메시지가 큐에 두 번 들어와도 결제마다 정확히 한 줄이다',
          G_HEAD + G_REPLAY + "replay 18 3; cmp -s /srv/lab/.gexps /srv/lab/.gled")])

# ---------------------------------------------------------------- 3 독약 메시지
b.nt('결제 한 건 때문에 뒤의 결제가 줄줄이 처리되지 않는다',
     "같은 구조의 결제 큐입니다(`worker.sh`, `pay.sh`, `run_all.sh`). 이번 큐에는 결제 10건이 들어 있는데, `sh /srv/lab/run_all.sh` 를 돌려도 원장에 일부만 찍히고 큐에 메시지가 남은 채 끝납니다.\n\n"
     "`worker.sh` 만 고쳐서, **처리할 수 없는 메시지는 큐에서 치워 따로 모아 두고**(redis 리스트 `pay:dead` 에 **원래 메시지 그대로** 넣기, 지우지 않습니다) 나머지 정상 결제는 모두 원장에 **한 줄씩** 찍히게 하세요. "
     "끝났을 때 `pay:queue` 와 `pay:inflight` 는 비어 있어야 합니다. `pay.sh` 와 `run_all.sh` 는 고치지 않습니다. (다시 해 보려면 `sh /srv/lab/reset.sh`)",
     '큐 앞에서 같은 메시지가 계속 되돌아오고 있는지 먼저 확인해 보세요. 메시지가 몇 번째 전달인지 어딘가에 세어 두면 포기할 시점을 정할 수 있습니다. 포기 기준은 너무 크면 `run_all.sh` 의 40번 제한에 걸립니다.',
     "sh /srv/lab/run_all.sh; wc -l /srv/lab/ledger.txt; redis-cli -p 6390 lrange pay:queue 0 -1   # 4번째 결제 앞에서 멈춘다\n"
     "cat > /srv/lab/worker.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "r=\"redis-cli -p 6390\"\n"
     "while :; do\n"
     "  msg=$($r rpoplpush pay:queue pay:inflight)\n"
     "  [ -z \"$msg\" ] && break\n"
     "  id=${msg%%:*}; amt=${msg#*:}\n"
     "  n=$($r incr \"tries:$id\")\n"
     "  if [ \"$n\" -gt 3 ]; then\n"
     "    $r lpush pay:dead \"$msg\" >/dev/null; $r lrem pay:inflight 1 \"$msg\" >/dev/null; continue\n"
     "  fi\n"
     "  sh /srv/lab/pay.sh \"$id\" \"$amt\"\n"
     "  $r lrem pay:inflight 1 \"$msg\" >/dev/null\n"
     "done\n"
     "EOF\n"
     "sh /srv/lab/reset.sh && sh /srv/lab/run_all.sh\n"
     "redis-cli -p 6390 lrange pay:dead 0 -1\n\n"
     "# 금액이 숫자가 아닌 메시지는 모듈이 작업자를 죽이고, 재전달돼 큐 맨 앞에 다시 놓이므로 뒤의 결제가 영영 처리되지 않습니다. 전달 횟수를 세어 몇 번 이상 실패한 메시지는 따로 모읍니다(dead letter).\n"
     "# 다른 정당한 방법: 금액이 숫자인지 모듈을 부르기 전에 검사해 곧바로 pay:dead 로 보내기 (비어 있는 금액도 숫자가 아니다. 채점은 실행마다 ERR, N/A, 12x, 빈 금액 같은 값을 바꿔 넣는다.)",
     base(PAY_POISON, PAYMENTS_POISON),
     [untouched(PAY_POISON),
      chk('정상인 결제는 모두 원장에 정확히 한 줄이다 (결제 10건 중 1건이 처리할 수 없는 메시지)',
          G_HEAD + G_REPLAY_P + "replay_p 10 1 N/A; cmp -s /srv/lab/.gexps /srv/lab/.gled"),
      chk('처리할 수 없는 메시지가 원래 모습 그대로 pay:dead 에 남아 있다',
          G_HEAD + G_REPLAY_P + "replay_p 12 2 ""; cmp -s /srv/lab/.gdeads /srv/lab/.gdeadl && [ -s /srv/lab/.gdeads ]"),
      chk('큐와 처리 중 목록이 비어 있고 나머지 결제도 모두 처리됐다',
          G_HEAD + G_REPLAY_P + "replay_p 12 2 12x; [ \"$($R llen pay:queue)\" = 0 ] && [ \"$($R llen pay:inflight)\" = 0 ] && cmp -s /srv/lab/.gexps /srv/lab/.gled")])

# ---------------------------------------------------------------- 4 객관식: 타임아웃
b.choice('작업자가 죽지 않았는데도 같은 결제가 두 번 처리된다',
         "결제 큐의 작업자는 메시지를 꺼내면 처리 중 목록에 두고, **30초 안에 완료 표시가 없으면** 작업자가 죽은 것으로 보고 메시지를 큐로 되돌립니다. 평소 처리는 2초 안에 끝나지만, 결제 대행사 응답이 느린 날에는 한 건이 **40~50초** 걸립니다. "
         "그런 날에 작업자는 멀쩡히 일하는데도 같은 메시지가 다른 작업자에게 다시 전달돼 원장에 두 번 찍힙니다. 가장 알맞은 대응은 무엇일까요?",
         '타임아웃은 "죽었다" 를 추측하는 기준입니다. 느린 것과 죽은 것을 어떻게 구별할지, 그래도 남는 중복은 어디서 막을지 나눠 생각해 보세요.',
         ['되돌리는 시간을 가장 느린 처리보다 길게(2분) 잡고, 긴 처리는 연장하고, 중복 제거는 유지한다',
          '되돌리는 시간을 5초로 줄여 죽은 작업자의 메시지를 더 빨리 되찾고, 중복은 받는 쪽에서 걸러낸다',
          '되돌리는 기능을 끄고, 작업자가 죽었을 때는 사람이 처리 중 목록을 보고 직접 다시 넣는다',
          '작업자를 두 배로 늘려 한 건의 평균 처리 시간을 줄이고, 30초를 넘기지 않게 한다'], 0,
         "되돌리는 시간(가시성 제한 시간)이 처리 시간보다 짧으면, 멀쩡히 일하는 작업자의 메시지가 다시 전달됩니다. 시간을 가장 느린 처리보다 길게 잡고, 오래 걸리는 작업은 처리 중에 시간을 늘려 가면 느린 날의 중복이 사라집니다. "
         "그래도 작업자가 진짜 죽는 경우의 재전달은 남으므로 받는 쪽의 중복 걸러내기는 유지해야 합니다. 5초로 줄이는 방법은 처리가 항상 1초 안에 끝나고 죽은 작업자의 메시지를 빨리 되찾는 것이 더 중요할 때는 맞지만, 이 상황에서는 중복이 더 늘고, 같은 결제를 두 작업자가 동시에 처리하면 받는 쪽의 확인과 쓰기 사이에서 경합해 걸러내기도 뚫립니다. "
         "재전달을 끄고 사람이 다시 넣는 방법은 하루에 몇 건 안 되는 드문 작업이라 사람이 지켜볼 수 있을 때 쓰지만, 결제 큐에서는 죽은 작업자의 메시지가 아무도 모르게 멈춥니다. "
         "작업자를 늘리는 방법은 평균을 줄일 뿐, 대행사가 느린 날의 긴 꼬리 시간은 그대로여서 같은 중복이 생깁니다. 처리량이 모자랄 때 효과가 있습니다.")

# ---------------------------------------------------------------- 5 순서: 사고 뒤 원장 정리
b.order('같은 결제가 원장에 두 번 찍힌 뒤 원장을 정리하는 순서',
        '결제 큐 사고로 원장에 같은 결제가 두 줄씩 찍힌 건이 여럿 확인됐습니다. 정리 작업을 시작하면 가장 먼저 원장 사본을 만들어 둡니다. 중복 목록은 원장을 읽어서 만들고, 그 목록이 있어야 결제 대행사 승인 내역과 대조할 수 있습니다. '
        '환불은 대조로 이중 청구가 확인된 건에만 요청하고, 원장의 중복 줄은 그 환불 요청을 기록한 뒤에 지웁니다(환불 대상을 원장 줄로 확인해야 하므로). 올바른 순서로 놓으세요.',
        '앞 단계의 결과가 있어야 할 수 있는 일인지, 되돌릴 수 없는 일은 언제 해야 하는지 보세요.',
        ['이중 청구가 확인된 건만 환불을 요청하고 기록한다',
         '원장에서 두 줄 이상 찍힌 결제번호를 찾아 목록을 만든다',
         '환불을 기록한 건의 원장 중복 줄을 하나씩 지운다',
         '원장 파일을 사본으로 백업한다',
         '목록의 결제를 결제 대행사 승인 내역과 대조해 실제 이중 청구가 있었는지 확인한다'], [3, 1, 4, 0, 2],
        "원장을 고치기 전에 사본을 만들어 두면 잘못 지워도 되돌릴 수 있습니다. 중복 목록은 원장에서 뽑고, 목록의 건이 실제로 이중 청구됐는지는 결제 대행사 승인 내역과 대조해야 알 수 있습니다(원장 줄이 두 개여도 대행사에는 한 번만 청구됐을 수 있습니다). "
        "환불은 이중 청구가 확인된 건에만 요청합니다. 원장의 중복 줄은 환불 근거로 쓰이므로 환불 요청을 기록한 다음에 지웁니다. 지우기를 먼저 하면 되돌릴 수 없고 환불 대상을 다시 가려낼 수 없습니다.")

b.use_case = '작업자가 죽었다 살아나 같은 결제가 두 번 찍혔을 때, 원인을 재현하고 중복도 유실도 없게 작업자를 고칠 수 있어요.'

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 원장에 이 결제번호가 이미 있으면 결제 모듈을 부르지 않는다
```edit /srv/lab/worker.sh
   id=${msg%%:*}; amt=${msg#*:}
-  sh /srv/lab/pay.sh "$id" "$amt"
+  grep -q "^$id " /srv/lab/ledger.txt || sh /srv/lab/pay.sh "$id" "$amt"
   $r lrem pay:inflight 1 "$msg" >/dev/null
```

sh /srv/lab/reset.sh && sh /srv/lab/run_all.sh
sort /srv/lab/ledger.txt | awk '{print $1}' | uniq -d    # 없다

# 결과가 실제로 쌓이는 곳(원장)에서 "이미 있나" 를 확인한 뒤에만 쓰므로, 쓴 뒤에 죽어 재전달된 메시지도 같은 메시지가 두 번 들어온 경우도 한 줄만 남습니다. 쓰기 전에 죽은 메시지는 원장에 없으니 재전달 때 정상 처리됩니다.
# redis 에 SET key NX 로 "처리함" 표시를 먼저 남기는 방식은 중복은 막지만, 표시한 뒤 결제를 쓰기 전에 죽으면 재전달된 메시지가 "이미 했다" 로 건너뛰어져 결제가 빠집니다.
# 표시를 결제 뒤에 남기면 쓴 직후 표시 전에 죽는 순간에 다시 중복이 생깁니다. "진행 중 → 완료" 두 단계 표시도 부족합니다: 진행 중 표시만 남은 채 죽으면 쓰기 전에 죽었는지 쓴 뒤에 죽었는지 표시만으로는 구별할 수 없습니다. 정답은 사실상 "원장을 직접 확인"입니다: 결과가 쌓이는 곳을 확인하는 것이 두 순간을 모두 막습니다(작업자가 하나일 때). 작업자가 여럿이면 원장 쪽에 UNIQUE 같은 제약이 필요합니다.''',
    3: '''sh /srv/lab/run_all.sh; wc -l /srv/lab/ledger.txt; redis-cli -p 6390 lrange pay:queue 0 -1   # 4번째 결제 앞에서 멈춘다

# 메시지마다 시도 횟수를 세어, 세 번을 넘으면 pay:dead 로 옮기고 다음 메시지로 넘어간다
```edit /srv/lab/worker.sh
   id=${msg%%:*}; amt=${msg#*:}
+  n=$($r incr "tries:$id")
+  if [ "$n" -gt 3 ]; then
+    $r lpush pay:dead "$msg" >/dev/null; $r lrem pay:inflight 1 "$msg" >/dev/null; continue
+  fi
   sh /srv/lab/pay.sh "$id" "$amt"
```

sh /srv/lab/reset.sh && sh /srv/lab/run_all.sh
redis-cli -p 6390 lrange pay:dead 0 -1

# 금액이 숫자가 아닌 메시지는 모듈이 작업자를 죽이고, 재전달돼 큐 맨 앞에 다시 놓이므로 뒤의 결제가 영영 처리되지 않습니다. 전달 횟수를 세어 몇 번 이상 실패한 메시지는 따로 모읍니다(dead letter).
# 다른 정당한 방법: 금액이 숫자인지 모듈을 부르기 전에 검사해 곧바로 pay:dead 로 보내기 (비어 있는 금액도 숫자가 아니다. 채점은 실행마다 ERR, N/A, 12x, 빈 금액 같은 값을 바꿔 넣는다.)'''
})

if __name__ == '__main__':
    preview(b)
