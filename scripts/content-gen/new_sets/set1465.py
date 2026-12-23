import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1465: 메시지 큐 분야 단원 149(RabbitMQ 와 Redis 큐 운영), 세트 1208 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1 (실습 75%).
# 근거: 2026-12-17 사용자 "분야 내용이 많이 안 채워진 것 같은데 채워 주도록" (코디네이터 전달). 단원 149 의 Redis 큐 실습은 1040(Stream 그룹)·1053(List 큐)·1208(Stream 운영) 뿐이다.
# 비교한 세트: 1053(RPOPLPUSH 로 안전하게 꺼내기, done.log 로 processing 되살리기, Pub/Sub 받는 수, LTRIM 상한, 시각이 된 작업을 Lua 로 한꺼번에 jobs 로 옮기기, 가장 긴 큐),
#   1040·1208(Stream 그룹·pending·MAXLEN·사라진 스트림), 1012·1205·1368(RabbitMQ), 1051(SET NX 락), 1085:1(내용 해시로 10초 창 중복 막기), 1057·1359(LFU·쫓겨난 캐시 키 세기).
#   새 각도: 우선순위 큐의 같은 점수 사전순 함정(점수에 순번 섞기), 여러 작업자가 지연 작업 하나를 동시에 가져가는 경쟁(로그로 찾고 Lua 로 하나씩 꺼내기 — 1053:5 의 한꺼번에 옮기기와 다름),
#   allkeys-lru 가 큐 키를 통째로 지우는 함정, 한 연결로 보내기(파이프라인), 하트비트 값·TTL 로 죽은 작업자 찾아 그 작업만 되살리기(1053:2 는 done.log 로 판단),
#   대기 중인 동안만 같은 작업을 막는 표시 키(SET NX EX, 작업자가 꺼낼 때 지움 — 1085 의 시간 창과 다름).
# 샌드박스 linux(진짜 redis-server 6.0, 포트 6395). 6.2 명령(LMOVE·GETDEL·ZADD GT)은 쓰지 않는다. 기대값은 /var/tmp/.lab_* (학습자가 root 라 읽을 수 있지만 위협 모델 안).

R = "redis-cli -p 6395"
L = '/srv/lab'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def bashck(script):
    """체크를 bash 로 돌린다(채점은 dash 라 bash 문법을 쓰는 긴 체크는 이렇게 넘긴다)."""
    return f"echo {base64.b64encode(script.encode()).decode()} | base64 -d | bash"


COMMON = r'''set -e
cd /
R="redis-cli -p 6395"
redis-cli -p 6395 shutdown nosave >/dev/null 2>&1 || true
for i in $(seq 1 20); do redis-cli -p 6395 ping >/dev/null 2>&1 || break; sleep 0.2; done
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
printf 'port 6395\nsave ""\nappendonly no\ndaemonize yes\n' > /srv/lab/redis.conf
'''
START = r'''redis-server /srv/lab/redis.conf >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
'''


def setup(body, conf=''):
    script = COMMON + conf + START + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


b = SetBuilder(1465, 'Redis 작업 큐 운영 손연습: 우선순위, 동시에 꺼내는 지연 작업, 큐를 지우는 메모리 정책, 파이프라인, 하트비트, 중복 작업 막기',
               'Redis 로 만든 작업 큐를 운영하다 만나는 일을 진짜 Redis 로 해 봅니다. 같은 우선순위 안에서 순서가 뒤섞이는 정렬 집합 큐를 고치고, '
               '여러 작업자가 같은 지연 작업을 동시에 가져간 흔적을 찾아 하나씩만 꺼내게 하고, 메모리 정책이 큐를 통째로 지운 일을 찾아 막습니다. '
               '천 개 단위 작업을 한 연결로 넣고, 하트비트로 죽은 작업자만 골라 작업을 되살리고, 대기 중인 같은 작업이 또 쌓이지 않게 합니다.',
               'linux', '메시지 큐', 149, 0, '📬',
               [{"title": "Redis Sorted Set", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
                {"title": "Redis EVAL (Lua 스크립트)", "url": "https://redis.io/docs/latest/commands/eval/"},
                {"title": "Redis key eviction (maxmemory-policy)", "url": "https://redis.io/docs/latest/develop/reference/eviction/"},
                {"title": "Redis pipelining", "url": "https://redis.io/docs/latest/develop/use/pipelining/"},
                {"title": "Redis SET (NX, EX)", "url": "https://redis.io/docs/latest/commands/set/"}], 1465)
b.use_case = 'Redis 로 만든 작업 큐에서 순서가 뒤섞이거나, 같은 작업이 두 번 돌거나, 큐가 통째로 사라지거나, 죽은 작업자의 작업이 묶일 때 원인을 찾고 고칠 수 있어요.'

# 1 우선순위 큐: 같은 점수는 사전순
S1 = setup(r'''cat > /srv/lab/enqueue.sh <<'EOF'
#!/bin/bash
# 사용법: enqueue.sh 우선순위(0~9, 작을수록 먼저) 작업이름
redis-cli -p 6395 ZADD jobs "$1" "$2" >/dev/null
EOF
cat > /srv/lab/worker.sh <<'EOF'
#!/bin/bash
# 가장 급한 작업 하나를 꺼내 이름을 출력한다. 없으면 1 로 끝난다
j=$(redis-cli -p 6395 ZPOPMIN jobs | head -1)
[ -n "$j" ] || exit 1
echo "$j"
EOF
chmod +x /srv/lab/enqueue.sh /srv/lab/worker.sh
: > /srv/lab/enqueued.log
for i in $(seq 1 14); do
  p=$(( 1 + RANDOM % 3 )); j="job-$(( RANDOM % 900 + 100 ))-$i"
  echo "$p $j" >> /srv/lab/enqueued.log; $R ZADD jobs $p "$j" >/dev/null
done
awk '{print NR, $0}' /srv/lab/enqueued.log | sort -s -n -k2,2 -k1,1 | cut -d' ' -f3 > /var/tmp/.lab_t1
[ "$(cat /var/tmp/.lab_t1)" != "$($R ZRANGE jobs 0 -1)" ] || exit 1''')

CK1B = r'''R="redis-cli -p 6395"
$R RENAME jobs jobs:keep >/dev/null 2>&1; $R GET jobs:seq > /var/tmp/.seq; $R DEL jobs jobs:seq >/dev/null
ok=1
for x in "5 zeta" "5 alpha" "1 mid" "5 kilo" "9 aaa" "1 beta" "5 able" "0 zz" "5 delta" "1 able2" "5 omega" "5 bravo"; do bash /srv/lab/enqueue.sh $x >/dev/null 2>&1; done
got=$(for i in $(seq 1 12); do bash /srv/lab/worker.sh 2>/dev/null; done | tr '\n' ' ')
[ "$got" = "zz mid beta able2 zeta alpha kilo able delta omega bravo aaa " ] || ok=0
$R DEL jobs jobs:seq >/dev/null; $R RENAME jobs:keep jobs >/dev/null 2>&1
s=$(cat /var/tmp/.seq); [ -n "$s" ] && $R SET jobs:seq "$s" >/dev/null; rm -f /var/tmp/.seq
[ $ok = 1 ]'''

b.nt('같은 우선순위 안에서 순서가 뒤섞이는 우선순위 큐',
     f'작업 큐를 Sorted Set `jobs` 로 만들었습니다. `{L}/enqueue.sh 우선순위 작업이름` 이 우선순위(0~9, 작을수록 급함)를 점수로 넣고, `{L}/worker.sh` 가 `ZPOPMIN` 으로 점수가 가장 작은 작업을 꺼냅니다. '
     '그런데 "같은 우선순위끼리는 먼저 들어온 것이 먼저 나가야 하는데 순서가 제멋대로"라는 신고가 들어왔습니다.\n\n'
     f'1. `enqueue.sh` 를 고쳐, 꺼내는 순서가 **우선순위가 작은 것부터, 같은 우선순위 안에서는 넣은 순서대로** 가 되게 하세요. 사용법과 `worker.sh` 는 그대로 둡니다. 1초 안에 여러 개를 넣어도 순서가 지켜져야 합니다.\n'
     f'2. 지금 `jobs` 에 남은 작업도 같은 규칙으로 나가게 바로잡으세요. 들어온 순서는 `{L}/enqueued.log`(`우선순위 작업이름`, 들어온 순서)에 있습니다. 작업을 더하거나 빼지 마세요.\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '`ZRANGE jobs 0 -1 WITHSCORES` 로 지금 순서를 보세요. Sorted Set 은 점수가 같으면 **멤버 이름의 사전순**으로 줄을 세웁니다. '
     '점수 하나에 우선순위와 순번을 함께 담으면 됩니다(예: `우선순위 × 아주 큰 수 + 순번`). 순번은 `INCR` 로 매기면 여러 서버가 동시에 넣어도 겹치지 않습니다. 시각(초)은 1초 안에서 같아집니다.',
     f"{R} ZRANGE jobs 0 -1 WITHSCORES | paste - - | head\n"
     f"cat > {L}/enqueue.sh <<'EOF'\n#!/bin/bash\n# 사용법: enqueue.sh 우선순위(0~9, 작을수록 먼저) 작업이름\n"
     "n=$(redis-cli -p 6395 INCR jobs:seq)\nredis-cli -p 6395 ZADD jobs $(( $1 * 1000000000000 + n )) \"$2\" >/dev/null\nEOF\n"
     f"{R} DEL jobs; n=0\nwhile read p j; do n=$((n+1)); {R} ZADD jobs $(( p * 1000000000000 + n )) \"$j\" >/dev/null; done < {L}/enqueued.log\n"
     f"{R} SET jobs:seq $n          # 새 작업의 순번이 기존 뒤에 오게\n{R} ZRANGE jobs 0 -1\n\n"
     "# 점수가 같으면 이름 사전순이라 job-120 이 job-95 보다 먼저 나간다. 점수 = 우선순위 × 10^12 + 순번 이면 2^53 안에서 정확하다\n"
     "# 우선순위마다 List 를 두고 BRPOP high normal low 로 꺼내는 방법도 있지만, 급한 큐가 계속 차면 낮은 큐는 굶는다",
     S1,
     [chk('지금 남은 작업이 우선순위, 넣은 순서대로 줄을 섰다',
          f'[ "$({R} ZRANGE jobs 0 -1 | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_t1)" ]'),
      chk('새로 넣는 작업도 우선순위, 넣은 순서대로 나간다', bashck(CK1B))])

# 2 지연 작업을 여러 작업자가 동시에 가져간다
TAKE = r'''#!/bin/bash
# 시각이 된 지연 작업 하나를 가져와 이름을 출력한다. 없으면 1 로 끝난다 (작업자 여러 대가 동시에 돌린다)
R='redis-cli -p 6395'
j=$($R ZRANGEBYSCORE delayed -inf "$(date +%s)" LIMIT 0 1)
[ -n "$j" ] || exit 1
$R ZREM delayed "$j" >/dev/null
echo "$j"
'''
S2 = setup(put('/srv/lab/take.sh', TAKE) + r'''
chmod +x /srv/lab/take.sh
now=$(date +%s)
for i in $(seq 1 30); do $R ZADD delayed $(( now - 4000 + i * 37 )) "mail-$(( 1000 + i * 7 + RANDOM % 7 ))" >/dev/null; done
for i in 1 2 3; do $R ZADD delayed $(( now + 86400 + i )) "later-$i" >/dev/null; done
python3 - <<'PY'
import random
names = ['job-%d' % random.randint(10000, 99999) for _ in range(60)]
names = list(dict.fromkeys(names))
logs = {w: [] for w in 'abc'}
dup = set()
t = 0
for n in names:
    t += random.randint(1, 4)
    k = 1
    if random.random() < 0.15:
        k = random.choice([2, 2, 3]); dup.add(n)
    for w in random.sample('abc', k):
        logs[w].append((t + random.randint(0, 1), n))
if not dup:
    n = names[0]; dup.add(n); logs['a'].append((1, n)); logs['b'].append((1, n))
for w, rows in logs.items():
    rows.sort()
    with open('/srv/lab/worker-%s.log' % w, 'w') as f:
        for s, n in rows:
            f.write('2026-12-16T03:%02d:%02d %s\n' % (s // 60 % 60, s % 60, n))
open('/var/tmp/.lab_t2', 'w').write('\n'.join(sorted(dup)) + '\n')
PY''')

CK2 = r'''R="redis-cli -p 6395"
$R RENAME delayed delayed:keep >/dev/null 2>&1
now=$(date +%s); for i in $(seq 1 80); do echo "ZADD delayed $(( now - 500 + i )) t$i"; done | $R >/dev/null
$R ZADD delayed $(( now + 9999 )) fut1 $(( now + 9998 )) fut2 >/dev/null
rm -rf /var/tmp/.ck2; mkdir -p /var/tmp/.ck2
for w in 1 2 3 4 5 6 7 8; do ( for k in $(seq 1 40); do bash /srv/lab/take.sh 2>/dev/null || break; done > /var/tmp/.ck2/$w ) & done; wait
ok=1
[ "$(cat /var/tmp/.ck2/* | grep -c .)" = 80 ] || ok=0
[ "$(cat /var/tmp/.ck2/* | sort -u | grep -c '^t[0-9]*$')" = 80 ] || ok=0
[ "$($R ZRANGE delayed 0 -1 | tr '\n' ' ')" = "fut2 fut1 " ] || ok=0
for i in 1 2 3; do $R ZADD delayed $(( now - 100 + i )) "o$i" >/dev/null; done
[ "$(for i in 1 2 3 4; do bash /srv/lab/take.sh 2>/dev/null; done | tr '\n' ' ')" = "o1 o2 o3 " ] || ok=0
bash /srv/lab/take.sh >/dev/null 2>&1 && ok=0
[ "$($R ZCARD delayed)" = 2 ] || ok=0
$R DEL delayed >/dev/null; $R RENAME delayed:keep delayed >/dev/null 2>&1; rm -rf /var/tmp/.ck2
[ $ok = 1 ]'''

b.nt('두 작업자가 함께 가져간 지연 작업',
     f'시각이 된 지연 작업(Sorted Set `delayed`, 점수 = 실행할 유닉스 초)을 작업자 서버 세 대가 `{L}/take.sh` 로 하나씩 가져가 실행합니다. '
     '그런데 같은 메일이 두 번, 세 번 나갔다는 신고가 들어왔습니다.\n\n'
     f'1. 어제 작업자 로그 `{L}/worker-a.log`, `worker-b.log`, `worker-c.log`(형식: `시각 작업이름`)에서 **둘 이상의 작업자가 실행한** 작업 이름을, 사전순으로 한 줄에 하나씩 `/tmp/dups.txt` 에 쓰세요.\n'
     '2. `take.sh` 를 고쳐 여러 작업자가 동시에 돌려도 **한 작업은 한 작업자만** 가져가게 하세요. 시각이 된 작업 중 가장 이른 것 하나를 가져와 이름을 출력하고, '
     '가져갈 것이 없으면 아무것도 출력하지 않고 1 로 끝나는 동작은 그대로입니다. 채점에서 작업자 여러 개를 동시에 돌려 봅니다.\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '1번은 로그를 합쳐 작업 이름만 잘라 `sort | uniq -d` 하면 됩니다. '
     '2번은 "고르기(`ZRANGEBYSCORE`)"와 "지우기(`ZREM`)" 사이에 다른 작업자가 끼어드는 것이 원인입니다. 둘을 `EVAL` 의 Lua 스크립트 하나로 묶으면 Redis 가 그 사이에 다른 명령을 실행하지 않습니다.',
     f"for w in a b c; do awk -v w=$w '{{print $2, w}}' {L}/worker-$w.log; done | sort -u | cut -d' ' -f1 | sort | uniq -d > /tmp/dups.txt\ncat /tmp/dups.txt\n"
     f"cat > {L}/take.sh <<'EOF'\n#!/bin/bash\n"
     "j=$(redis-cli -p 6395 EVAL \"local j = redis.call('zrangebyscore', KEYS[1], '-inf', ARGV[1], 'LIMIT', 0, 1)[1]\n"
     "if j then redis.call('zrem', KEYS[1], j) return j end return false\" 1 delayed \"$(date +%s)\")\n"
     "[ -n \"$j\" ] || exit 1\necho \"$j\"\nEOF\n"
     f"for i in 1 2 3; do bash {L}/take.sh; done\n\n"
     "# Lua 스크립트는 Redis 안에서 끝까지 한 번에 돈다. ZREM 이 1 을 돌려준 작업자만 실행하게 하는 방법(가져가기 경쟁)도 맞지만,\n"
     "# 그 경우에도 가져간 뒤 실행 전에 죽으면 작업을 잃으니, 잃으면 안 되는 작업은 processing 목록에 옮겨 두고 실행한다",
     S2,
     [chk('여러 작업자가 실행한 작업 목록이 맞다',
          '[ -f /tmp/dups.txt ] && [ "$(sed "s/[[:space:]]//g" /tmp/dups.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t2)" ]'),
      chk('동시에 돌려도 작업마다 한 번씩만, 이른 것부터 가져가고 아직 안 된 작업은 남긴다', bashck(CK2))])

# 3 maxmemory-policy 가 큐를 지운다
S3 = setup(r'''for t in 1 2 3 4 5; do
  $R FLUSHALL >/dev/null; $R CONFIG SET maxmemory 0 >/dev/null; $R CONFIG RESETSTAT >/dev/null
  : > /srv/lab/queues.txt
  for q in mail sms push export report billing invoice webhook; do
    echo "queue:$q" >> /srv/lab/queues.txt
    seq 1 $(( 40 + RANDOM % 40 )) | sed "s/^/RPUSH queue:$q $q-job-/" | $R >/dev/null
  done
  seq 1 1500 | awk '{printf "SET cache:page:%d %0400d EX 3600\n", $1, 0}' | $R >/dev/null
  sleep 2
  for q in $(shuf -n 4 /srv/lab/queues.txt); do $R LLEN $q >/dev/null; done
  u=$($R INFO memory | tr -d '\r' | sed -n 's/^used_memory:\([0-9]*\)$/\1/p')
  $R CONFIG SET maxmemory $(( u + 100000 )) >/dev/null
  seq 1501 3000 | awk '{printf "SET cache:page:%d %0400d EX 3600\n", $1, 0}' | $R >/dev/null
  lost=$(while read q; do if [ "$($R EXISTS $q)" = 0 ]; then echo $q; fi; done < /srv/lab/queues.txt)
  n=$(echo "$lost" | grep -c . || true)
  [ $n -ge 1 ] && [ $n -le 6 ] && break
done
[ $n -ge 1 ] && [ $n -le 6 ] || exit 1
echo "$lost" | sort > /var/tmp/.lab_t3
while read q; do if [ "$($R EXISTS $q)" = 1 ]; then echo "$q $($R LLEN $q)"; fi; done < /srv/lab/queues.txt > /var/tmp/.lab_t3k''',
           conf='printf "maxmemory 64mb\\nmaxmemory-policy allkeys-lru\\n" >> /srv/lab/redis.conf\n')

CK3 = r'''R="redis-cli -p 6395"
ok=1
p=$($R CONFIG GET maxmemory-policy | sed -n 2p)
case "$p" in volatile-*) ;; *) ok=0;; esac
f=$(grep -E '^[[:space:]]*maxmemory-policy[[:space:]]' /srv/lab/redis.conf | tail -1 | awk '{print $2}')
[ "$f" = "$p" ] || ok=0
$R RPUSH queue:probe x1 x2 >/dev/null
seq 1 4000 | awk '{printf "SET cache:probe:%d %0400d EX 3600\n", $1, 0}' | $R >/dev/null 2>&1
[ "$($R LLEN queue:probe)" = 2 ] || ok=0
[ "$($R EXISTS cache:probe:4000)" = 1 ] || ok=0
while read q n; do [ "$($R LLEN $q)" = "$n" ] || ok=0; done < /var/tmp/.lab_t3k
$R DEL queue:probe >/dev/null; $R --scan --pattern 'cache:probe:*' | sed 's/^/DEL /' | $R >/dev/null
[ $ok = 1 ]'''

b.nt('메모리가 차자 통째로 사라진 큐',
     f'작업 큐(`queue:*` 목록)와 페이지 캐시(`cache:*`, 모두 만료 시간이 있음)를 Redis 한 대(`{R}`, 설정 파일 `{L}/redis.conf`)에 함께 둡니다. '
     '오늘 캐시가 늘어 메모리 상한에 닿은 뒤로 몇몇 큐의 작업이 **한꺼번에** 사라졌습니다. 큐 목록은 `/srv/lab/queues.txt` 에 있습니다.\n\n'
     '1. 사라진 큐 키 이름을 사전순으로 한 줄에 하나씩 `/tmp/lost.txt` 에 쓰세요.\n'
     '2. 앞으로 메모리가 차도 **큐 키는 지워지지 않고, 캐시는 계속 쓸 수 있게**(오래된 캐시는 쫓겨나도 됩니다) 메모리 정책을 바꾸고, 다시 시작해도 유지되게 설정 파일에도 남기세요. 메모리 상한과 남은 큐는 건드리지 마세요.',
     '`INFO stats` 의 `evicted_keys`, `CONFIG GET maxmemory*` 를 보세요. `allkeys-*` 정책은 만료 시간이 없는 키도 쫓아냅니다. 쫓겨날 때는 목록 안의 원소가 아니라 **키 전체**가 사라집니다. '
     '`volatile-*` 정책은 만료 시간이 있는 키만, `noeviction` 은 아무것도 쫓아내지 않고 쓰기를 거부합니다. 실행 중인 설정을 파일에 남기는 명령은 `CONFIG REWRITE` 입니다.',
     f"R='{R}'\n$R CONFIG GET maxmemory-policy\n$R INFO stats | grep evicted_keys\n"
     "while read q; do [ \"$($R EXISTS $q)\" = 0 ] && echo $q; done < /srv/lab/queues.txt | sort > /tmp/lost.txt\ncat /tmp/lost.txt\n"
     f"$R CONFIG SET maxmemory-policy volatile-lru\n$R CONFIG REWRITE\ngrep maxmemory {L}/redis.conf\n\n"
     "# 큐와 캐시를 한 Redis 에 두면 캐시를 위한 allkeys-lru 가 큐를 통째로 지운다. 큐는 만료 시간 없이 두고 volatile-lru 로 캐시만 쫓겨나게 한다\n"
     "# noeviction 은 큐는 지키지만 메모리가 차면 캐시와 새 작업 쓰기까지 거부한다. 큐만 두는 Redis 에 알맞고, 가장 좋은 것은 큐와 캐시를 다른 Redis 로 나누는 것이다",
     S3,
     [chk('사라진 큐 목록이 맞다', '[ -f /tmp/lost.txt ] && [ "$(sed "s/[[:space:]]//g" /tmp/lost.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_t3)" ]'),
      chk('메모리가 차도 큐 키는 남고 캐시는 계속 쓰이며, 정책이 설정 파일에도 있다', bashck(CK3))])

# 4 파이프라인
GEN4 = r'''python3 -c "
import random
print('\n'.join('exp-%d-%d' % (i, random.randint(100, 999)) for i in range(1, 3001)))" > /srv/lab/batch.txt'''
S4 = setup(r'''cat > /srv/lab/enqueue-batch.sh <<'EOF'
#!/bin/bash
# /srv/lab/batch.txt 의 작업(한 줄에 하나)을 순서대로 jobs 목록 끝에 넣는다
while read -r j; do
  redis-cli -p 6395 RPUSH jobs "$j" >/dev/null
done < /srv/lab/batch.txt
EOF
chmod +x /srv/lab/enqueue-batch.sh
''' + GEN4 + r'''
$R RPUSH jobs old-1 old-2 >/dev/null
{ echo old-1; echo old-2; cat /srv/lab/batch.txt; } > /var/tmp/.lab_t4''')

CK4 = r'''R="redis-cli -p 6395"
$R RENAME jobs jobs:keep >/dev/null 2>&1; cp /srv/lab/batch.txt /var/tmp/.b4
python3 -c "
import random
print('\n'.join('chk-%d-%d' % (i, random.randint(100, 999)) for i in range(1, 5001)))" > /srv/lab/batch.txt
$R RPUSH jobs first >/dev/null
a=$($R INFO stats | tr -d '\r' | sed -n 's/^total_connections_received:\([0-9]*\)$/\1/p')
s=$(date +%s%N); timeout 8 bash /srv/lab/enqueue-batch.sh >/dev/null 2>&1; e=$(date +%s%N)
b=$($R INFO stats | tr -d '\r' | sed -n 's/^total_connections_received:\([0-9]*\)$/\1/p')
ok=1
[ $(( b - a )) -le 5 ] || ok=0
[ $(( (e - s) / 1000000 )) -le 5000 ] || ok=0
[ "$($R LRANGE jobs 0 -1 | md5sum)" = "$({ echo first; cat /srv/lab/batch.txt; } | md5sum)" ] || ok=0
$R DEL jobs >/dev/null; $R RENAME jobs:keep jobs >/dev/null 2>&1; cp /var/tmp/.b4 /srv/lab/batch.txt; rm -f /var/tmp/.b4
[ $ok = 1 ]'''

b.nt('작업 3000 개를 넣는 데 한참 걸리는 스크립트',
     f'매일 밤 `{L}/enqueue-batch.sh` 가 `{L}/batch.txt` 의 내보내기 작업 수천 개를 `jobs` 목록 끝에 넣습니다. 그런데 작업 하나마다 `redis-cli` 를 새로 띄워 '
     '연결을 맺고 응답을 기다리느라 오래 걸리고, 그동안 Redis 에 연결이 수천 번 들어옵니다.\n\n'
     f'1. 스크립트를 고쳐 **연결 몇 개(5개 이하)로** 모든 작업을 같은 순서로 넣게 하세요. 넣는 결과(목록 끝에 파일 순서대로)는 그대로여야 합니다. 채점에서 5000 줄짜리 파일로 돌려 봅니다.\n'
     '2. 고친 스크립트로 지금 `batch.txt` 의 작업을 넣으세요.\n\n'
     f'Redis 는 `{R}` 로 접속합니다. 작업 이름에는 빈칸이 없습니다.',
     '`redis-cli` 는 표준 입력으로 명령을 여러 줄 받으면 **한 연결**로 차례로 보냅니다. `sed` 로 줄마다 `RPUSH jobs ` 를 붙여 흘려 보내면 됩니다. '
     '더 빠르게는 Redis 프로토콜로 만든 입력을 `redis-cli --pipe` 로 보낼 수 있습니다. 연결 수는 `INFO stats` 의 `total_connections_received` 로 셉니다.',
     f"R='{R}'\n$R INFO stats | grep total_connections_received\n"
     f"cat > {L}/enqueue-batch.sh <<'EOF'\n#!/bin/bash\n# /srv/lab/batch.txt 의 작업을 순서대로 jobs 목록 끝에 넣는다(한 연결로)\n"
     "sed 's/^/RPUSH jobs /' /srv/lab/batch.txt | redis-cli -p 6395 >/dev/null\nEOF\n"
     f"bash {L}/enqueue-batch.sh\n$R LLEN jobs\n$R INFO stats | grep total_connections_received\n\n"
     "# 명령마다 연결·왕복을 하면 네트워크 왕복 시간이 작업 수만큼 쌓인다. 한 연결로 몰아 보내면(파이프라인) 왕복을 거의 없앤다\n"
     "# 응용에서는 클라이언트의 pipeline() 을 쓰되, 한 번에 수만 개를 쌓으면 응답이 메모리에 쌓이니 1000 개쯤씩 끊어 보낸다",
     S4,
     [chk('지금 batch.txt 의 작업이 기존 작업 뒤에 순서대로 들어갔다',
          f'[ "$({R} LRANGE jobs 0 -1 | md5sum)" = "$(md5sum < /var/tmp/.lab_t4)" ]'),
      chk('고친 스크립트는 연결 5개 이하로, 같은 순서로 넣는다', bashck(CK4))])

# 5 하트비트로 죽은 작업자 찾기
GEN5 = r'''# 인자: 출력 접두사. 작업자 5명의 processing 목록과 하트비트를 만들고, 기대값을 $1.dead / $1.jobs / $1.alive 에 남긴다
P=$1; now=$(date +%s); : > $P.dead; : > $P.alive; : > $P.req
kinds=$(printf 'fresh\nfresh\nnokey\nstale\nfresh_nottl\n' | shuf)
i=0
for k in $kinds; do i=$((i+1)); w="w$(( RANDOM % 90 + 10 ))$i"
  for n in $(seq 1 $(( 2 + RANDOM % 3 ))); do $R RPUSH jobs:processing:$w "$w-task-$n" >/dev/null; done
  case $k in
    fresh) $R SET hb:$w $(( now - RANDOM % 8 )) EX 30 >/dev/null; echo $w >> $P.alive;;
    fresh_nottl) $R SET hb:$w $(( now - RANDOM % 5 )) >/dev/null; echo $w >> $P.alive;;
    nokey) echo $w >> $P.dead;;
    stale) $R SET hb:$w $(( now - 600 - RANDOM % 3000 )) >/dev/null; echo $w >> $P.dead;;
  esac
done
for w in $(cat $P.dead); do $R LRANGE jobs:processing:$w 0 -1 >> $P.req; done
sort -o $P.dead $P.dead'''
S5 = setup(put('/var/tmp/.gen5.sh', 'R="redis-cli -p 6395"\n' + GEN5) + r'''
$R RPUSH jobs keep-1 keep-2 >/dev/null
bash /var/tmp/.gen5.sh /var/tmp/.lab_t5; rm -f /var/tmp/.gen5.sh
{ echo keep-1; echo keep-2; cat /var/tmp/.lab_t5.req; } | sort > /var/tmp/.lab_t5.jobs
for w in $(cat /var/tmp/.lab_t5.alive); do echo "$w $($R LRANGE jobs:processing:$w 0 -1 | tr '\n' ,)"; done > /var/tmp/.lab_t5.keep''')

CK5 = r'''R="redis-cli -p 6395"
for k in $($R --scan --pattern 'jobs:processing:*') $($R --scan --pattern 'hb:*') jobs; do $R RENAME $k ck5keep:$k >/dev/null; done
''' + GEN5.replace('$1', '/var/tmp/.ck5') .replace('P=/var/tmp/.ck5;', 'P=/var/tmp/.ck5;') + r'''
ok=1
timeout 10 bash /srv/lab/reap.sh >/dev/null 2>&1 || ok=0
[ "$($R LRANGE jobs 0 -1 | sort | tr '\n' ' ')" = "$(sort /var/tmp/.ck5.req | tr '\n' ' ')" ] || ok=0
for w in $(cat /var/tmp/.ck5.dead); do [ "$($R EXISTS jobs:processing:$w)" = 0 ] || ok=0; done
for w in $(cat /var/tmp/.ck5.alive); do [ "$($R LLEN jobs:processing:$w)" -ge 2 ] || ok=0; done
for k in $($R --scan --pattern 'jobs:processing:*') $($R --scan --pattern 'hb:*') jobs; do $R DEL $k >/dev/null; done
for k in $($R --scan --pattern 'ck5keep:*'); do $R RENAME $k "${k#ck5keep:}" >/dev/null; done
rm -f /var/tmp/.ck5.*
[ $ok = 1 ]'''

b.nt('하트비트로 죽은 작업자만 골라 작업 되살리기',
     '작업자는 작업을 꺼내면서 자기 목록 `jobs:processing:<이름>` 에 옮겨 두고, 10초마다 하트비트 키 `hb:<이름>` 에 **지금 유닉스 초**를 씁니다. '
     '새 버전은 `SET hb:<이름> 초 EX 30` 으로 쓰지만, 아직 남은 옛 버전 작업자는 만료 시간 없이 `SET` 만 합니다.\n\n'
     f'`{L}/reap.sh` 를 만드세요. 실행하면:\n\n'
     '- **하트비트 키가 없거나, 값이 지금보다 30초 넘게 오래된** 작업자를 죽은 것으로 봅니다.\n'
     '- 죽은 작업자의 processing 목록에 있는 작업을 모두 `jobs` 로 되돌리고 그 processing 목록을 지웁니다.\n'
     '- 살아 있는 작업자의 목록은 건드리지 않습니다. 같은 작업이 두 번 들어가면 안 됩니다.\n\n'
     f'만든 뒤 지금 상태에도 한 번 실행하세요. 채점에서 다른 작업자들로 다시 돌려 봅니다. Redis 는 `{R}` 로 접속합니다.',
     '작업자 이름은 `--scan --pattern \'jobs:processing:*\'` 로 찾습니다. 키가 있다는 것만으로는 살아 있다고 볼 수 없습니다(만료 없는 옛 키). `GET` 값과 `date +%s` 를 비교하세요. '
     '목록을 통째로 옮길 때는 `RPOPLPUSH 원본 jobs` 를 원본이 빌 때까지 되풀이하면 중간에 죽어도 작업을 잃지 않습니다.',
     f"cat > {L}/reap.sh <<'EOF'\n#!/bin/bash\nR='redis-cli -p 6395'; now=$(date +%s)\n"
     "for k in $($R --scan --pattern 'jobs:processing:*'); do\n  w=${k#jobs:processing:}; t=$($R GET hb:$w)\n"
     "  if [ -z \"$t\" ] || [ $(( now - t )) -gt 30 ]; then\n    echo \"죽은 작업자: $w\"\n"
     "    while [ -n \"$($R RPOPLPUSH $k jobs)\" ]; do :; done\n  fi\ndone\nEOF\n"
     f"bash {L}/reap.sh\n{R} LRANGE jobs 0 -1\n\n"
     "# 키가 남아 있는지만 보면 만료 없이 쓴 옛 하트비트에 속는다. 값(마지막 신호 시각)을 함께 본다. 서버 시계가 다르면 Redis 의 TIME 을 기준으로 쓴다\n"
     "# RPOPLPUSH 로 하나씩 옮기면 목록이 비는 순간 키가 저절로 사라진다. 판단과 옮기기 사이에 작업자가 살아나는 경쟁은 Lua 로 묶어 막는다",
     S5,
     [chk('지금 죽은 작업자의 작업만 jobs 로 돌아왔다',
          f'[ "$({R} LRANGE jobs 0 -1 | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_t5.jobs)" ] && '
          f'for w in $(cat /var/tmp/.lab_t5.dead); do [ "$({R} EXISTS jobs:processing:$w)" = 0 ] || exit 1; done && '
          f'while read w l; do [ "$({R} LRANGE jobs:processing:$w 0 -1 | tr "\\n" ,)" = "$l" ] || exit 1; done < /var/tmp/.lab_t5.keep'),
      chk('다른 작업자들로 돌려도 죽은 작업자만 골라 되살린다', bashck(CK5))])

# 6 대기 중인 같은 작업 막기
S6 = setup(r'''cat > /srv/lab/enqueue.sh <<'EOF'
#!/bin/bash
# 사용법: enqueue.sh 사용자ID  -> 그 사용자의 보고서를 다시 만드는 작업을 jobs 에 넣는다
redis-cli -p 6395 RPUSH jobs "report:$1" >/dev/null
EOF
cat > /srv/lab/worker.sh <<'EOF'
#!/bin/bash
# 작업 하나를 꺼내 처리한다(처리는 done.log 에 적는 것으로 흉내 낸다). 없으면 1 로 끝난다
j=$(redis-cli -p 6395 LPOP jobs)
[ -n "$j" ] || exit 1
echo "$j" >> /srv/lab/done.log
EOF
chmod +x /srv/lab/enqueue.sh /srv/lab/worker.sh; : > /srv/lab/done.log
for i in $(seq 1 40); do $R RPUSH jobs "report:$(( 101 + RANDOM % 4 ))" >/dev/null; done''')

CK6 = r'''R="redis-cli -p 6395"
$R RENAME jobs ck6keep >/dev/null 2>&1; cp /srv/lab/done.log /var/tmp/.d6; : > /srv/lab/done.log
u=$(( 7000 + RANDOM % 999 )); ok=1
for i in 1 2 3; do bash /srv/lab/enqueue.sh $u >/dev/null 2>&1; done
bash /srv/lab/enqueue.sh $((u+1)) >/dev/null 2>&1
[ "$($R LRANGE jobs 0 -1 | tr '\n' ' ')" = "report:$u report:$((u+1)) " ] || ok=0
t=$($R --scan --pattern "*$u*" | while read k; do [ "$($R TYPE $k)" = string ] && $R TTL $k; done | head -1)
[ -n "$t" ] && [ "$t" -gt 0 ] || ok=0
bash /srv/lab/worker.sh >/dev/null 2>&1
[ "$(cat /srv/lab/done.log)" = "report:$u" ] || ok=0
bash /srv/lab/enqueue.sh $u >/dev/null 2>&1; bash /srv/lab/enqueue.sh $u >/dev/null 2>&1
[ "$($R LRANGE jobs 0 -1 | tr '\n' ' ')" = "report:$((u+1)) report:$u " ] || ok=0
for i in 1 2 3 4 5 6 7 8 9 10; do bash /srv/lab/enqueue.sh $((u+2)) >/dev/null 2>&1 & done; wait
[ "$($R LRANGE jobs 0 -1 | grep -c "^report:$((u+2))$")" = 1 ] || ok=0
for k in $($R --scan --pattern "*$u*") $($R --scan --pattern "*$((u+1))*") $($R --scan --pattern "*$((u+2))*") jobs; do $R DEL $k >/dev/null; done
$R RENAME ck6keep jobs >/dev/null 2>&1; cp /var/tmp/.d6 /srv/lab/done.log; rm -f /var/tmp/.d6
[ $ok = 1 ]'''

b.nt('버튼을 여러 번 눌러 쌓인 같은 보고서 작업',
     f'"보고서 다시 만들기" 버튼을 누를 때마다 `{L}/enqueue.sh 사용자ID` 가 `jobs` 에 `report:사용자ID` 를 넣고, `{L}/worker.sh` 가 하나씩 꺼내 만듭니다. '
     '사용자가 버튼을 연달아 눌러 같은 작업이 수십 개 쌓였습니다. 이미 **기다리는 중인** 같은 작업이 있으면 또 넣을 필요가 없습니다.\n\n'
     '`enqueue.sh`·`worker.sh` 를 고쳐서:\n\n'
     '- 같은 사용자의 작업이 `jobs` 에서 기다리는 동안에는 몇 번을 불러도 하나만 들어가게 하세요. 동시에 여러 번 불려도 마찬가지입니다.\n'
     '- 작업자가 그 작업을 **꺼낸 뒤**에 다시 누르면 새 작업이 들어가야 합니다(만드는 도중 바뀐 내용을 반영하려면).\n'
     '- 표시를 남긴다면, 작업자가 죽어 표시가 영원히 남는 일이 없게 만료 시간을 거세요.\n\n'
     f'사용법과 처리 결과(done.log)는 그대로입니다. 이미 쌓인 작업은 그대로 두어도 됩니다. Redis 는 `{R}` 로 접속합니다.',
     '`LPOS`·목록 훑기로 "이미 있나"를 묻고 넣으면, 묻기와 넣기 사이에 다른 호출이 끼어듭니다. 사용자마다 표시 키를 두고 **없을 때만** 만드는 `SET 키 값 NX EX 초` 의 결과(`OK` 인지)로 넣을지 정하세요. '
     '작업자는 꺼낸 바로 다음에 그 표시를 지웁니다.',
     f"cat > {L}/enqueue.sh <<'EOF'\n#!/bin/bash\nR='redis-cli -p 6395'\n"
     "[ \"$($R SET queued:report:$1 1 NX EX 600)\" = OK ] || exit 0    # 이미 기다리는 중\n$R RPUSH jobs \"report:$1\" >/dev/null\nEOF\n"
     f"cat > {L}/worker.sh <<'EOF'\n#!/bin/bash\nR='redis-cli -p 6395'\nj=$($R LPOP jobs)\n[ -n \"$j\" ] || exit 1\n"
     "$R DEL \"queued:$j\" >/dev/null       # 꺼냈으니 이제 새 요청은 다시 넣는다\necho \"$j\" >> /srv/lab/done.log\nEOF\n"
     f"bash {L}/enqueue.sh 9; bash {L}/enqueue.sh 9; {R} LRANGE jobs -3 -1\n\n"
     "# 표시를 처리 끝난 뒤에 지우면, 만드는 도중 들어온 요청이 버려져 바뀐 내용이 반영되지 않는다. 꺼낼 때 지운다\n"
     "# 만료 시간은 큐가 가장 밀렸을 때의 대기 시간보다 길게 잡는다. 짧으면 기다리는 중에 표시가 풀려 중복이 다시 생긴다",
     S6,
     [chk('기다리는 동안 같은 작업은 하나만 들어가고, 꺼낸 뒤에는 다시 들어간다', bashck(CK6))])

# 7 객관식: 굶는 낮은 우선순위
b.choice('BRPOP 으로 나눈 우선순위 큐에서 오래 기다리는 낮은 큐',
         '우선순위마다 List 를 하나씩 두고, 작업자가 `BRPOP jobs:high jobs:normal jobs:low 5` 로 꺼냅니다. 평소에는 잘 돌다가, 하루 종일 `jobs:high` 에 작업이 꾸준히 들어온 날 '
         '`jobs:low` 의 작업이 몇 시간째 그대로였습니다. 가장 알맞은 설명과 대처는 무엇인가요?',
         'BRPOP 이 여러 키 중 어디서 꺼내는지 떠올려 보세요.',
         ['BRPOP 은 적힌 순서로 비어 있지 않은 첫 키에서 꺼내 high 가 차 있으면 low 는 굶는다. low 를 맡는 작업자를 따로 둔다',
          'BRPOP 은 세 키를 돌아가며 하나씩 꺼내므로 low 가 밀린 것은 작업자 수가 부족해서다. 작업자 수만 늘리면 세 큐가 같은 속도로 줄어든다',
          'BRPOP 의 제한 시간 5초가 지나면 low 는 건너뛰도록 되어 있다. 제한 시간을 0 으로 바꾸면 low 까지 끝없이 기다리며 차례로 꺼낸다',
          'low 큐의 키가 만료 시간이 지나 읽을 수 없는 상태가 된 것이다. jobs:low 에 PERSIST 를 걸어 만료를 없애면 작업자가 다시 꺼내 간다'], 0,
         '`BRPOP` 은 적힌 순서대로 키를 보고 **비어 있지 않은 첫 키**에서 꺼냅니다. 그래서 high 가 계속 차 있으면 low 는 영원히 차례가 오지 않습니다(굶주림). '
         '가끔 순서를 바꿔 low 를 먼저 적거나, low 만 맡는 작업자를 따로 두거나, 오래 기다린 작업의 우선순위를 올려 줍니다. 돌아가며 꺼내지 않으므로 작업자만 늘려서는 비율이 바뀌지 않고, '
         '제한 시간은 모든 키가 비었을 때 기다리는 시간일 뿐입니다. 목록 키에 만료가 걸려 있었다면 키가 통째로 사라졌을 것입니다.')

# 8 빈칸
b.fill('막고 기다리며 가장 급한 작업 꺼내기',
       '작업자가 Sorted Set `jobs` 에서 점수가 가장 작은 작업을 꺼내되, 비어 있으면 바쁘게 다시 묻지 않고 **최대 5초 동안 기다리게** 하려 합니다. 빈칸을 고르세요.',
       '목록의 BRPOP 처럼, 막고 기다리는 명령은 이름이 B 로 시작합니다.',
       '{0} jobs {1}',
       ['BZPOPMIN', '5', 'ZPOPMIN', 'BZPOPMAX', '5000', 'BRPOP'], [0, 1],
       '`BZPOPMIN 키 초` 는 점수가 가장 작은 멤버를 꺼내고, 비어 있으면 지정한 초만큼 기다립니다(0 이면 끝없이). 시간 단위는 초라 5000 은 80분이 넘습니다. '
       '`ZPOPMIN` 은 기다리지 않고 바로 빈 결과를 돌려주고, `BZPOPMAX` 는 가장 큰 점수를, `BRPOP` 은 List 에서 꺼냅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''redis-cli -p 6395 ZRANGE jobs 0 -1 WITHSCORES | paste - - | head

# 넣을 때마다 1씩 느는 순번을 점수 뒤쪽에 더한다. 우선순위에는 큰 수를 곱해 순번이 넘보지 못하게 한다
```edit /srv/lab/enqueue.sh
-redis-cli -p 6395 ZADD jobs "$1" "$2" >/dev/null
+n=$(redis-cli -p 6395 INCR jobs:seq)
+redis-cli -p 6395 ZADD jobs $(( $1 * 1000000000000 + n )) "$2" >/dev/null
```

# 남은 작업은 비우고, 들어온 순서대로 고친 스크립트로 다시 넣는다
redis-cli -p 6395 DEL jobs; while read p j; do bash /srv/lab/enqueue.sh $p $j; done < /srv/lab/enqueued.log
redis-cli -p 6395 ZRANGE jobs 0 -1

# 점수가 같으면 이름 사전순이라 job-120 이 job-95 보다 먼저 나간다. 점수 = 우선순위 × 10^12 + 순번 이면 2^53 안에서 정확하다
# 우선순위마다 List 를 두고 BRPOP high normal low 로 꺼내는 방법도 있지만, 급한 큐가 계속 차면 낮은 큐는 굶는다''',
    2: '''# 작업자마다 작업 이름을 한 번씩만 남기고(sort -u), 합쳤을 때 겹치는 이름을 찾는다(uniq -d)
cd /srv/lab; for w in a b c; do cut -d' ' -f2 worker-$w.log | sort -u; done | sort | uniq -d > /tmp/dups.txt
cat /tmp/dups.txt

# ZREM 은 지운 개수를 돌려준다. 1 을 받은 작업자만 가져가고, 0 이면 남이 먼저 가져갔으니 다음 작업을 본다
```edit /srv/lab/take.sh
-j=$($R ZRANGEBYSCORE delayed -inf "$(date +%s)" LIMIT 0 1)
-[ -n "$j" ] || exit 1
-$R ZREM delayed "$j" >/dev/null
+while :; do
+  j=$($R ZRANGEBYSCORE delayed -inf "$(date +%s)" LIMIT 0 1)
+  [ -n "$j" ] || exit 1
+  [ "$($R ZREM delayed "$j")" = 1 ] && break
+done
```

bash /srv/lab/take.sh

# 보기(ZRANGEBYSCORE)와 지우기(ZREM) 사이에 다른 작업자가 끼어들 수 있다. 지우기는 하나만 성공하므로 그 결과로 주인을 정한다. 두 명령을 Lua 스크립트(EVAL)로 묶어 한 번에 돌리는 방법도 맞다
# 어느 쪽이든 가져간 뒤 실행 전에 죽으면 작업을 잃으니, 잃으면 안 되는 작업은 processing 목록에 옮겨 두고 실행한다''',
    4: '''redis-cli -p 6395 INFO stats | grep total_connections_received

# 줄마다 앞에 'RPUSH jobs ' 를 붙여 redis-cli 하나에 모두 흘려 보낸다. 표준 입력의 한 줄이 명령 하나가 된다
```edit /srv/lab/enqueue-batch.sh
-while read -r j; do
-  redis-cli -p 6395 RPUSH jobs "$j" >/dev/null
-done < /srv/lab/batch.txt
+sed 's/^/RPUSH jobs /' /srv/lab/batch.txt | redis-cli -p 6395 >/dev/null
```

# 한 번만 돌린다. 연결 수가 거의 늘지 않아야 한다
bash /srv/lab/enqueue-batch.sh; redis-cli -p 6395 LLEN jobs; redis-cli -p 6395 INFO stats | grep total_connections_received

# 명령마다 연결·왕복을 하면 네트워크 왕복 시간이 작업 수만큼 쌓인다. 한 연결로 몰아 보내면(파이프라인) 왕복을 거의 없앤다
# 응용에서는 클라이언트의 pipeline() 을 쓰되, 한 번에 수만 개를 쌓으면 응답이 메모리에 쌓이니 1000 개쯤씩 끊어 보낸다''',
    6: '''# NX 는 키가 없을 때만 쓰므로, 먼저 표시를 남긴 한 번만 OK 를 받는다. 표시는 600초 뒤 저절로 사라진다
```edit /srv/lab/enqueue.sh
+[ "$(redis-cli -p 6395 SET queued:report:$1 1 NX EX 600)" = OK ] || exit 0
 redis-cli -p 6395 RPUSH jobs "report:$1" >/dev/null
```

# 작업을 꺼낸 바로 뒤에 표시를 지워, 이제부터 온 요청은 다시 들어가게 한다
```edit /srv/lab/worker.sh
 [ -n "$j" ] || exit 1
+redis-cli -p 6395 DEL "queued:$j" >/dev/null
```

# 두 번 불러도 하나만 들어간다
bash /srv/lab/enqueue.sh 9; bash /srv/lab/enqueue.sh 9; redis-cli -p 6395 LRANGE jobs -3 -1

# 표시를 처리 끝난 뒤에 지우면, 만드는 도중 들어온 요청이 버려져 바뀐 내용이 반영되지 않는다. 꺼낼 때 지운다
# 만료 시간은 큐가 가장 밀렸을 때의 대기 시간보다 길게 잡는다. 짧으면 기다리는 중에 표시가 풀려 중복이 다시 생긴다'''
}, no_run=[4])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/reap.sh', runs=['bash /srv/lab/reap.sh', 'redis-cli -p 6395 LRANGE jobs 0 -1'], desc=[('`/srv/lab/reap.sh` 를 만드세요. 실행하면:', '쓰다 만 `/srv/lab/reap.sh` 의 TODO 두 곳을 채우세요. 실행하면:'), ('만든 뒤 지금 상태에도', '채운 뒤 지금 상태에도')], code=r'''
#!/bin/bash
# 죽은 작업자의 processing 목록에 남은 작업을 jobs 로 되돌린다
R='redis-cli -p 6395'
now=$(date +%s)

for key in $($R --scan --pattern 'jobs:processing:*'); do
  name=${key#jobs:processing:}   # 작업자 이름
  beat=$($R GET hb:$name)        # 마지막 하트비트(유닉스 초). 키가 없으면 빈 값
  dead=no
  #[ beat 가 비었거나, now 와 beat 의 차이가 30초를 넘으면 dead=yes 로 바꾼다
  #> 만료 없이 쓴 옛 하트비트는 키가 남아 있으니 값(시각)까지 본다
  if [ -z "$beat" ] || [ $((now - beat)) -gt 30 ]; then dead=yes; fi
  #]
  [ $dead = yes ] || continue
  echo "죽은 작업자: $name"
  #[ key 목록이 빌 때까지 작업을 하나씩 jobs 로 옮긴다(옮길 것이 없으면 RPOPLPUSH 는 빈 값을 준다)
  #> 하나씩 한 명령으로 옮기면 중간에 멈춰도 작업을 잃지 않는다. 목록은 비면 저절로 사라진다
  while [ -n "$($R RPOPLPUSH $key jobs)" ]; do :; done
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
