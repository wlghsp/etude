import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1705: NoSQL·시계열 단원 191(Redis 자료구조로 모델링) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1695 는 집합 보조 인덱스·타임라인 길이 제한·해시·집합 연산이었다. Redis 단원 31 에 캐시(527)·락(1051)·비트맵·HLL·순위표·Stream(964)이 있어 피한다.
#   여기서는 정렬 집합의 다른 쓰임 세 가지(움직이는 창 요청 제한, 점수 커서로 페이지 넘기기, 사전순 자동 완성)와 위치 인덱스(GEO)를 다룬다.
# 샌드박스 linux-nosql 의 redis-server 6.0: GEOSEARCH(6.2)가 없어 GEORADIUS 를 쓴다. ZRANGE ... BYLEX 통합 문법(6.2)도 없어 ZRANGEBYLEX.
# 1695 와 같은 방식: setup 이 PID 파일로 앞 Redis 를 끄고 새로 띄운 뒤 python3 가 만든 명령을 넣고, 기대값은 python3 가 따로 계산한다.

DOCS = [{"title": "Redis 문서: Sorted sets", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
        {"title": "Redis 문서: GEORADIUS", "url": "https://redis.io/docs/latest/commands/georadius/"},
        {"title": "Redis 문서: ZRANGEBYLEX", "url": "https://redis.io/docs/latest/commands/zrangebylex/"}]
NOTE = '이 터미널에는 Redis 6.0 이 `localhost:6379` 에 떠 있습니다(`redis-cli` 로 접속, 저장 꺼짐).'

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def setup(py='', files=None):
    """Redis 를 새로 띄우고 py(파이썬)가 찍는 redis 명령을 넣는다. py 는 기대값을 /var/tmp/.lab_* 에 쓴다."""
    s = COMMON + REDIS
    for p, t in (files or {}).items():
        s += put(p, t) + '\n'
    if py:
        s += put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py > /var/tmp/.s.redis\nredis-cli < /var/tmp/.s.redis >/dev/null\nrm -f /var/tmp/.s.py /var/tmp/.s.redis\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1705, 'Redis 모델링 2: 움직이는 창 요청 제한, 커서로 페이지 넘기기, 사전순 자동 완성, 위치 검색',
               '정렬 집합(sorted set)을 점수로 찾는 인덱스로 쓰는 세 가지 모델과 위치 인덱스를 다룹니다. 시각을 점수로 둔 움직이는 창 요청 제한, '
               '점수를 커서로 쓰는 페이지 넘기기, 점수를 모두 0 으로 두고 사전순으로 찾는 자동 완성, 좌표로 가까운 곳을 찾는 GEO 입니다.',
               'linux-nosql', 'NoSQL·시계열', 191, 65, '🧭', DOCS, 1705)
b.use_case = 'API 요청 제한, 알림함 무한 스크롤, 검색창 자동 완성, "내 주변 매장" 같은 기능을 Redis 자료구조로 직접 만들 수 있어요.'

b.choice('고정 창 요청 제한의 빈틈',
         '"1분에 100번" 을 `INCR user:1:<분>` + `EXPIRE` 로 제한합니다(분이 바뀌면 새 키). 이 방식의 약점은?',
         '분이 바뀌는 순간 앞뒤를 생각해 보세요.',
         ['분 경계 앞뒤로 짧은 시간에 200번까지 통과한다', '같은 분 안에서 100번을 넘어도 막지 못한다', '키가 지워지지 않아 메모리가 계속 는다', 'INCR 은 원자적이지 않아 횟수가 틀린다'], 0,
         '00:59 에 100번, 01:00 에 100번이면 2초 사이 200번이 통과합니다. 정렬 집합에 요청 시각을 점수로 넣고 "지금 - 60초" 보다 오래된 것을 지운 뒤 개수를 세면 '
         '어느 시점에서 보든 최근 60초를 셉니다(움직이는 창). 대신 요청마다 원소가 하나씩 생겨 메모리를 더 씁니다.')
b.choice('알림함 페이지 넘기기',
         '알림을 시각을 점수로 한 정렬 집합에 넣고 최신순 20개씩 보여 줍니다. `ZREVRANGE key 20 39`(위치 기반) 대신 "마지막으로 본 점수" 를 커서로 쓰는 이유는?',
         '보는 동안 새 알림이 들어오면 위치가 밀립니다.',
         ['새 알림이 들어와도 겹치거나 빠지지 않는다', '위치 기반은 20개 넘게 한 번에 못 준다', '점수 커서를 쓰면 메모리를 덜 쓴다', '위치 기반은 정렬 집합에서 쓸 수 없다'], 0,
         '위치(오프셋)로 넘기면 그사이 앞에 새 알림이 끼어 다음 쪽에 이미 본 알림이 다시 나옵니다. `ZREVRANGEBYSCORE key (마지막점수 -inf LIMIT 0 20` 처럼 점수로 이어 받으면 밀리지 않습니다. '
         '점수가 같은 원소가 있을 수 있으면 점수를 유일하게(시각 + 일련번호) 만듭니다. SQL 의 keyset 페이지와 같은 생각입니다.')
b.choice('점수를 모두 0 으로 두는 정렬 집합',
         '검색어 자동 완성을 위해 낱말을 모두 점수 0 으로 정렬 집합에 넣었습니다. 이렇게 하는 이유는?',
         '점수가 같으면 정렬 집합은 원소를 무엇으로 정렬할까요?',
         ['점수가 같으면 사전순이라 앞글자 범위로 찾는다', '점수 0 은 메모리를 쓰지 않아 저장이 싸다', '점수가 0 이면 TTL 이 자동으로 붙는다', '점수 0 인 원소는 해시보다 빨리 찾아진다'], 0,
         '점수가 같은 원소는 바이트 사전순으로 정렬되고, `ZRANGEBYLEX key [ab (ab\\xff` 처럼 범위로 "ab" 로 시작하는 것을 찾을 수 있습니다. '
         '인기순을 함께 쓰려면 낱말마다 점수를 따로 두는 다른 정렬 집합을 쓰거나, 접두어별 상위 N 을 미리 계산해 둡니다.')
b.fill('사전순 앞글자 찾기',
       '점수가 모두 0 인 정렬 집합 `words` 에서 "red" 로 시작하는 낱말을 최대 5개 찾습니다. 빈칸을 채우세요.',
       '사전순 범위 명령과, 범위 끝을 "red 로 시작하는 가장 큰 값" 보다 크게 잡는 방법입니다.',
       '127.0.0.1:6379> {0} words "[red" "{1}" LIMIT 0 5',
       ['ZRANGEBYLEX', '(red\\xff', 'ZRANGEBYSCORE', '(red', 'ZREVRANGE', '+'], [0, 1],
       '`[` 는 포함, `(` 는 제외 경계입니다. 끝을 `(red\\xff`(red 뒤에 가장 큰 바이트)로 잡으면 red 로 시작하는 것까지만 나옵니다. redis-cli 의 대화형 프롬프트(와 표준 입력)는 큰따옴표 안의 `\\xff` 를 바이트 0xff 로 바꾸지만, '
       '셸 인자로 줄 때는 글자 그대로 넘어가므로 `printf \'\\377\'` 로 바이트를 만들어 붙입니다. '
       '`+` 로 끝을 열면 red 뒤 모든 낱말이 나와 엉뚱한 것이 섞이고, `(red` 로 끝을 막으면 "red" 보다 작은 것만이라 아무것도 나오지 않습니다. 앞글자 뒤에 가장 큰 바이트를 붙이면 "다음 앞글자" 를 따로 계산하지 않아도 됩니다.')

# ---- 실습 1: 움직이는 창 요청 제한
RL = ('for u in u1 u2; do redis-cli --scan --pattern "*$u*" | xargs -r redis-cli DEL >/dev/null; done; '
      'R=""; for i in 1 2 3 4 5 6 7; do R="$R$(timeout 3 sh /srv/lab/allow.sh u1 2>/dev/null | tr -d "\\r\\n ")"; done; '
      'R2=$(timeout 3 sh /srv/lab/allow.sh u2 2>/dev/null | tr -d "\\r\\n "); '
      '[ "$R" = "allowallowallowallowallowdenydeny" ] && [ "$R2" = allow ] && '
      'K=$(redis-cli --scan --pattern "*u1*" | head -1) && [ -n "$K" ] && T=$(redis-cli PTTL "$K") && [ "$T" -gt 0 ] && [ "$T" -le 3500 ] && '
      'sleep 3.2 && [ "$(timeout 3 sh /srv/lab/allow.sh u1 2>/dev/null | tr -d "\\r\\n ")" = allow ]')
ALLOW = '''#!/bin/sh
# 사용: sh /srv/lab/allow.sh <사용자>
# 사용자별로 "최근 3초 동안 5번까지" 만 허용해야 한다. 허용이면 allow, 막으면 deny 를 찍는다.
# 지금은 아무것도 세지 않고 늘 허용한다.
echo allow
'''
b.nt('최근 3초 동안 5번까지만 허용하기',
     NOTE + '\n\n`/srv/lab/allow.sh <사용자>` 를 고쳐 사용자마다 **최근 3초(움직이는 창) 동안 5번까지만** 허용하세요. 허용하면 `allow`, 넘으면 `deny` 를 찍습니다.\n'
     '- 거절된 요청은 세지 않는다.\n- 키는 사용자 이름이 들어가게 짓고(예: `rl:u1`), 쓰지 않으면 사라지게 만료를 건다(창과 같은 3초, 채점은 3.5초 이하를 봅니다).\n\n'
     '채점은 같은 사용자로 7번 연달아 부르고(5번 allow, 2번 deny), 다른 사용자로 한 번, 3.2초 쉰 뒤 다시 부릅니다.',
     '정렬 집합에 요청 시각(밀리초)을 점수로 넣습니다. 순서: `ZREMRANGEBYSCORE 키 0 (지금-3000)` 로 오래된 것 지우기 → `ZCARD` 로 세기 → 5 미만이면 `ZADD 키 지금 고유값` 하고 allow. '
     '만료는 `PEXPIRE 키 3000`. 지금 밀리초는 `date +%s%3N`.',
     "cat > /srv/lab/allow.sh <<'EOF'\n#!/bin/sh\nK=rl:$1; now=$(date +%s%3N)\nredis-cli ZREMRANGEBYSCORE $K 0 \"($((now - 3000))\" >/dev/null\n"
     'n=$(redis-cli ZCARD $K)\nif [ "$n" -lt 5 ]; then\n  redis-cli ZADD $K $now "$now-$$" >/dev/null; redis-cli PEXPIRE $K 3000 >/dev/null; echo allow\nelse\n  echo deny\nfi\nEOF\n'
     'for i in 1 2 3 4 5 6 7; do sh /srv/lab/allow.sh u1; done\n\n'
     '# 원소 값에 PID 를 붙인 것은 같은 밀리초 요청이 하나로 합쳐지지 않게 하려는 것. 지우기·세기·넣기 사이에 다른 요청이 끼면 6번이 통과할 수 있어 운영에서는 MULTI 나 Lua 로 묶는다',
     setup(files={f'{L}/allow.sh': ALLOW}),
     [chk('5번 허용·2번 거절, 사용자별로 따로, 3초 뒤 다시 허용', RL)])

# ---- 실습 2: 점수 커서로 페이지 넘기기
PY2 = r'''
import random
t0 = 1797000000000
items = []
t = t0
for i in range(57):
    t += random.randint(1000, 90000)
    items.append((t, 'n%03d' % i))
for s, m in items:
    print('ZADD inbox:u7 %d %s' % (s, m))
newest = sorted(items, reverse=True)
open('/var/tmp/.lab_p1', 'w').write('\n'.join(m for s, m in newest[:10]))
open('/var/tmp/.lab_p2', 'w').write('\n'.join(m for s, m in newest[10:20]))
open('/var/tmp/.lab_new', 'w').write(str(t + 5000))
'''
PAGE = '''#!/bin/sh
# 사용: sh /srv/lab/page.sh [커서]
# 알림함 inbox:u7 을 최신순 10개씩 보여 준다. 첫 줄부터 알림 10개, 마지막 줄은 "next <다음 커서>".
# 지금은 쪽 번호(0, 1, 2 ...)를 커서로 쓴다.
P=${1:-0}
redis-cli ZREVRANGE inbox:u7 $((P * 10)) $((P * 10 + 9))
echo "next $((P + 1))"
'''
CHK2 = ('timeout 3 sh /srv/lab/page.sh 2>/dev/null | tr -d "\\r" > /var/tmp/.lab_o1; '
        '[ "$(head -10 /var/tmp/.lab_o1)" = "$(cat /var/tmp/.lab_p1)" ] && C=$(tail -1 /var/tmp/.lab_o1 | sed -n "s/^next //p") && [ -n "$C" ] && '
        'N=$(cat /var/tmp/.lab_new); redis-cli ZADD inbox:u7 $N fresh-$N $((N + 1)) fresh2-$N >/dev/null; '
        'timeout 3 sh /srv/lab/page.sh "$C" 2>/dev/null | tr -d "\\r" > /var/tmp/.lab_o2; '
        'redis-cli ZREM inbox:u7 fresh-$N fresh2-$N >/dev/null; '
        '[ "$(head -10 /var/tmp/.lab_o2)" = "$(cat /var/tmp/.lab_p2)" ]')
b.nt('새 알림이 와도 밀리지 않는 다음 쪽',
     NOTE + '\n\n알림함은 정렬 집합 `inbox:u7`(점수는 밀리초 시각, 서로 다름)이고, `/srv/lab/page.sh [커서]` 가 최신순 10개씩 보여 줍니다. 마지막 줄은 `next <다음 커서>` 입니다. '
     '지금은 쪽 번호를 커서로 써서, 첫 쪽을 본 뒤 새 알림이 두 개 오면 다음 쪽에 **이미 본 알림이 다시** 나옵니다.\n\n'
     '`page.sh` 를 고쳐 커서를 **마지막으로 보여 준 알림의 점수**로 바꾸세요. 커서 없이 부르면 가장 최신부터, 커서를 주면 그 점수보다 오래된 것부터 10개입니다. 출력 형식(알림 이름 한 줄씩, 마지막 줄 `next 커서`)은 그대로입니다.',
     '`ZREVRANGEBYSCORE inbox:u7 "(커서" -inf WITHSCORES LIMIT 0 10` 은 커서 점수보다 작은 것부터 10개를 점수와 함께 줍니다. `(` 는 그 값을 빼라는 뜻입니다. 첫 쪽은 최댓값 `+inf`.',
     "cat > /srv/lab/page.sh <<'EOF'\n#!/bin/sh\nC=${1:-+inf}; [ \"$C\" = \"+inf\" ] || C=\"($C\"\n"
     'redis-cli ZREVRANGEBYSCORE inbox:u7 "$C" -inf WITHSCORES LIMIT 0 10 > /tmp/page\n'
     "awk 'NR % 2 == 1' /tmp/page\necho \"next $(awk 'NR % 2 == 0' /tmp/page | tail -1)\"\nEOF\n"
     'sh /srv/lab/page.sh; sh /srv/lab/page.sh "$(sh /srv/lab/page.sh | tail -1 | cut -d" " -f2)"\n\n'
     '# 커서가 "어디까지 봤나" 를 값으로 들고 있어서 앞에 새 원소가 끼어도 다음 쪽이 밀리지 않는다. 점수가 같은 원소가 있으면 점수에 일련번호를 섞어 유일하게 만든다',
     setup(PY2, files={f'{L}/page.sh': PAGE}),
     [chk('첫 쪽, 그리고 새 알림이 온 뒤의 다음 쪽이 맞다', CHK2)])

# ---- 실습 3: 사전순 자동 완성
PY3 = r'''
import random
base = ['redis', 'redshift', 'react', 'reactor', 'readme', 'recall', 'record', 'redux', 'reduce', 'refactor', 'region', 'regex', 'release', 'replica', 'request', 'retry',
        'mongo', 'mysql', 'kafka', 'kube', 'kernel', 'cache', 'cluster', 'shard', 'stream', 'search', 'session', 'schema', 'scale', 'scan', 'red', 'redo', 'reddit', 'redact']
words = sorted(set(base + [random.choice(['re', 'red', 'sc', 'ka']) + ''.join(random.choice('abcdeilmnorst') for _ in range(random.randint(2, 6))) for _ in range(40)]))
P = random.choice(['red', 'rea', 'sc', 're', 'ka'])
while sum(1 for w in words if w.startswith(P)) < 3:
    P = random.choice(['red', 'rea', 'sc', 're'])
print('SADD words:set ' + ' '.join(words))
open('/srv/lab/prefix.txt', 'w').write(P + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join([w for w in words if w.startswith(P)][:5]))
'''
CHK3A = '[ "$(redis-cli TYPE words)" = zset ] && [ "$(redis-cli ZCARD words)" = "$(redis-cli SCARD words:set)" ] && [ "$(redis-cli ZRANGEBYSCORE words "(0" +inf LIMIT 0 1)" = "" ] && [ "$(redis-cli ZRANGEBYSCORE words -inf "(0" LIMIT 0 1)" = "" ]'
b.nt('앞글자로 낱말 5개 자동 완성',
     NOTE + '\n\n검색어 낱말이 집합 `words:set` 에 들어 있습니다. 자동 완성을 만들려 합니다.\n'
     '1. 낱말을 모두 **점수 0** 으로 정렬 집합 `words` 에 옮기세요.\n'
     '2. `/srv/lab/prefix.txt` 의 앞글자로 시작하는 낱말을 사전순으로 **최대 5개** 찾아 `/srv/lab/suggest.txt` 에 한 줄씩 적으세요(정렬 집합 `words` 에서 찾기).',
     "옮기기: `redis-cli SMEMBERS words:set` 결과마다 `ZADD words 0 낱말`. 찾기: `ZRANGEBYLEX words '[시작' '(끝' LIMIT 0 5` 입니다. `[` 는 그 값을 포함하고 `(` 는 뺍니다. 끝은 앞글자의 마지막 글자를 알파벳 다음 글자로 바꾼 것입니다(예: `ab` 로 시작하는 낱말은 `ac` 보다 앞).",
     'redis-cli SMEMBERS words:set | while read -r w; do redis-cli ZADD words 0 "$w" >/dev/null; done\n'
     'P=$(cat /srv/lab/prefix.txt); FF=$(printf \'\\377\')      # 바이트 0xff\nredis-cli ZRANGEBYLEX words "[$P" "($P$FF" LIMIT 0 5 > /srv/lab/suggest.txt\ncat /srv/lab/suggest.txt\n\n'
     '# 집합(SET)은 순서가 없어 앞글자 범위로 찾을 수 없다. 점수가 같은 정렬 집합은 사전순 B-트리처럼 쓰인다',
     setup(PY3),
     [chk('words 가 모든 낱말을 점수 0 으로 담은 정렬 집합이다', CHK3A),
      chk('앞글자로 시작하는 낱말 5개가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/suggest.txt'))])

# ---- 실습 4: 가까운 매장 찾기
PY4 = r'''
import random, math
lon0, lat0 = 127.0276, 37.4979   # 강남역 부근
stores = []
for i in range(40):
    lon = lon0 + random.uniform(-0.05, 0.05); lat = lat0 + random.uniform(-0.04, 0.04)
    stores.append(('s%02d' % i, lon, lat))
opens = [random.choice(['1', '1', '1', '0']) for _ in stores]
opens[0] = '1'
for (n, lon, lat), o in zip(stores, opens):
    print('HSET store:%s lon %.6f lat %.6f open %s' % (n, lon, lat, o))
# 내 위치는 영업 중인 매장 하나 가까이(반경 안에 적어도 하나는 있게)
a = random.choice([s for s, o in zip(stores, opens) if o == '1'])
ulon = a[1] + random.uniform(-0.006, 0.006); ulat = a[2] + random.uniform(-0.005, 0.005)
open('/srv/lab/me.txt', 'w').write('%.6f %.6f\n' % (ulon, ulat))
open('/var/tmp/.lab_stores', 'w').write(''.join('%s %.6f %.6f\n' % s for s in stores))
'''
# 기대값은 Redis 의 GEORADIUS 결과와 같게(거리 계산 방식 차이를 피하려고) 채점 때 임시 키로 다시 계산한다
CHK4 = ('read UL UA < /srv/lab/me.txt; redis-cli DEL tmp:geo >/dev/null; '
        'O=0; while read -r n lo la; do if [ "$(redis-cli HGET store:$n open)" = 1 ]; then redis-cli GEOADD tmp:geo $lo $la $n >/dev/null; O=$((O + 1)); fi; done < /var/tmp/.lab_stores; '
        'E=$(redis-cli GEORADIUS tmp:geo $UL $UA 2 km ASC COUNT 5 | tr "\\n" " "); redis-cli DEL tmp:geo >/dev/null; '
        '[ -n "$E" ] && [ "$(tr -d "\\r" < /srv/lab/near.txt | grep . | tr "\\n" " ")" = "$E" ] && '
        '[ "$(redis-cli TYPE stores:geo)" = zset ] && [ "$(redis-cli ZCARD stores:geo)" = "$O" ]')
b.nt('2km 안의 영업 중인 매장 가까운 순 5곳',
     NOTE + '\n\n매장 정보가 해시 `store:<id>`(`lon`, `lat`, `open` 1/0)로 흩어져 있습니다. 위치로 찾을 수 있게:\n'
     '1. **영업 중(open = 1)** 인 매장만 GEO 인덱스 `stores:geo` 에 넣으세요(원소 이름은 매장 id, 예: `s07`).\n'
     '2. `/srv/lab/me.txt` 의 내 위치(`경도 위도`)에서 **2km 안**의 매장을 **가까운 순 최대 5곳** 찾아 id 를 `/srv/lab/near.txt` 에 한 줄씩 적으세요.',
     '`GEOADD 키 경도 위도 이름` (경도가 먼저). 찾기는 Redis 6.0 이라 `GEORADIUS 키 경도 위도 2 km ASC COUNT 5` 입니다(6.2 부터는 GEOSEARCH). 해시 목록은 `redis-cli --scan --pattern "store:*"`.',
     'for k in $(redis-cli --scan --pattern "store:*"); do\n  set -- $(redis-cli HMGET $k lon lat open)\n  [ "$3" = 1 ] && redis-cli GEOADD stores:geo $1 $2 ${k#store:} >/dev/null\ndone\n'
     'read UL UA < /srv/lab/me.txt\nredis-cli GEORADIUS stores:geo $UL $UA 2 km ASC COUNT 5 > /srv/lab/near.txt\nredis-cli GEORADIUS stores:geo $UL $UA 2 km WITHDIST ASC COUNT 5\n\n'
     '# GEO 는 위치를 52비트 geohash 점수로 바꾼 정렬 집합이라 TYPE 이 zset 이다. 영업 여부처럼 자주 바뀌는 조건은 인덱스에서 빼고 넣는(ZREM) 방식으로 맞춘다',
     setup(PY4),
     [chk('영업 중 매장으로 2km 안 가까운 순 5곳이 맞다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''# 커서가 없으면 +inf(가장 최신부터), 있으면 "(점수"(그 점수는 빼고 더 오래된 것부터)로 시작한다
# WITHSCORES 를 붙이면 이름과 점수가 한 줄씩 번갈아 나온다. 홀수 줄이 이름이고, 마지막 줄이 다음 커서가 된다
```edit /srv/lab/page.sh
-P=${1:-0}
-redis-cli ZREVRANGE inbox:u7 $((P * 10)) $((P * 10 + 9))
-echo "next $((P + 1))"
+if [ -n "$1" ]; then start="($1"; else start="+inf"; fi
+redis-cli ZREVRANGEBYSCORE inbox:u7 "$start" -inf WITHSCORES LIMIT 0 10 > /tmp/page
+awk 'NR % 2 == 1' /tmp/page
+echo "next $(tail -n 1 /tmp/page)"
```

# 첫 쪽의 next 뒤에 나온 커서로 다음 쪽을 본다
sh /srv/lab/page.sh
sh /srv/lab/page.sh $(sh /srv/lab/page.sh | tail -n 1 | cut -d' ' -f2)

# 커서가 "어디까지 봤나" 를 값으로 들고 있어서 앞에 새 원소가 끼어도 다음 쪽이 밀리지 않는다. 점수가 같은 원소가 있으면 점수에 일련번호를 섞어 유일하게 만든다''',
    7: EX + '''# 낱말마다 ZADD 명령을 만들어 redis-cli 에 흘려 넣는다
redis-cli SMEMBERS words:set | sed 's/^/ZADD words 0 /' | redis-cli > /dev/null
redis-cli ZCARD words

# red 로 시작하는 낱말은 사전순으로 red 이상, ree 미만이다. ree 는 마지막 글자 d 를 알파벳 다음 글자 e 로 바꾼 것이다. [ 는 그 값을 포함하고 ( 는 뺀다
cat /srv/lab/prefix.txt
redis-cli ZRANGEBYLEX words '[red' '(ree' LIMIT 0 5 > /srv/lab/suggest.txt
cat /srv/lab/suggest.txt

# 집합(SET)은 순서가 없어 앞글자 범위로 찾을 수 없다. 점수가 같은 정렬 집합은 사전순 B-트리처럼 쓰인다''',
    8: EX + '''# 매장마다 open 을 보고, 1 이면 위치를 GEO 인덱스에 넣는다
for id in $(redis-cli --scan --pattern 'store:*' | cut -d: -f2); do
  if [ "$(redis-cli HGET store:$id open)" = 1 ]; then
    redis-cli GEOADD stores:geo $(redis-cli HMGET store:$id lon lat) $id
  fi
done > /dev/null

# 내 위치에서 2km 안을 가까운 순으로 5곳까지 찾는다
cat /srv/lab/me.txt
redis-cli GEORADIUS stores:geo 127.080556 37.490636 2 km ASC COUNT 5 > /srv/lab/near.txt
cat /srv/lab/near.txt

# GEO 는 위치를 52비트 geohash 점수로 바꾼 정렬 집합이라 TYPE 이 zset 이다. 영업 여부처럼 자주 바뀌는 조건은 인덱스에서 빼고 넣는(ZREM) 방식으로 맞춘다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/allow.sh', runs=['for i in 1 2 3 4 5 6 7; do sh /srv/lab/allow.sh u1; done'], end='거절된 요청은 넣지 않으므로 세지 않는다. 지우기, 세기, 넣기 사이에 다른 요청이 끼면 6번이 통과할 수 있어 운영에서는 Lua 스크립트로 묶는다', hint='`ZREMRANGEBYSCORE 키 0 "(값"` 은 값보다 작은 점수를 지우고, `ZCARD 키` 는 개수를 셉니다. `ZADD 키 점수 이름` 으로 넣고 `PEXPIRE 키 밀리초` 로 만료를 겁니다. 명령 결과를 변수에 넣는 모양은 `n=$(명령)` 입니다.', code=r'''
#!/bin/sh
# 사용: sh /srv/lab/allow.sh <사용자>
# 사용자별로 "최근 3초 동안 5번까지" 만 허용한다. 허용이면 allow, 막으면 deny 를 찍는다.
# 정렬 집합 하나에 허용한 요청을 담는다: 점수 = 요청 시각(밀리초)
K=rl:$1
now=$(date +%s%3N)
old=$((now - 3000))

#[ K 에서 점수가 old 보다 작은(3초가 지난) 요청을 지운다(ZREMRANGEBYSCORE)
#> 점수가 0 부터 old 앞까지인 것을 지운다. 괄호는 그 값을 뺀다는 뜻이다
redis-cli ZREMRANGEBYSCORE $K 0 "($old" > /dev/null
#]
#[ n 에 남은 요청 수를 넣는다(ZCARD)
#> 지난 것을 지운 뒤 남은 수가 최근 3초의 요청 수다
#| n=0
n=$(redis-cli ZCARD $K)
#]
if [ "$n" -lt 5 ]; then
  #[ 이번 요청을 점수 now, 이름 "$now-$$" 로 넣고(ZADD), 키가 3000 밀리초 뒤 사라지게 한다(PEXPIRE)
  #> 이름에 프로세스 번호($$)를 붙여, 같은 밀리초에 온 두 요청이 하나로 합쳐지지 않게 한다
  redis-cli ZADD $K $now "$now-$$" > /dev/null
  redis-cli PEXPIRE $K 3000 > /dev/null
  #]
  echo allow
else
  echo deny
fi
'''),
})

if __name__ == '__main__':
    preview(b)
