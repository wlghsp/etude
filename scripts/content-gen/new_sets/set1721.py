import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1721: NoSQL·시계열 단원 191(Redis 자료구조로 모델링) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1695·1705·1720 과 단원 31(964 비트맵 출석·HLL, 1051 락·재고, 83 Lua 원자성·요청 제한)을 피해
#   접속 중 사용자(정렬 집합 + 시각), 안 읽은 메시지 수(읽은 위치 해시 + ZCOUNT), 최고 기록만 올리는 Lua, BITFIELD 로 작은 카운터 수만 개를 다룬다.
# 샌드박스 linux-nosql 의 redis-server 6.0.16(직접 확인): ZADD GT/LT(6.2)가 없어 "클 때만 갱신" 은 Lua 로 한다. BITFIELD 의 기본 넘침 처리는 WRAP 이다.
# setup 은 1720 과 같다(PID 파일로 앞 Redis 를 끄고 새로 띄움, python3 가 명령과 기대값을 만든다).

DOCS = [{"title": "Redis 문서: Sorted sets", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
        {"title": "Redis 문서: Scripting with Lua", "url": "https://redis.io/docs/latest/develop/interact/programmability/eval-intro/"},
        {"title": "Redis 문서: BITFIELD", "url": "https://redis.io/docs/latest/commands/bitfield/"}]
NOTE = '이 터미널에는 Redis 6.0 이 `localhost:6379` 에 떠 있습니다(`redis-cli` 로 접속, 저장 꺼짐).'

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def setup(py=''):
    s = COMMON + REDIS
    if py:
        s += put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py > /var/tmp/.s.redis\nredis-cli < /var/tmp/.s.redis >/dev/null\nrm -f /var/tmp/.s.py /var/tmp/.s.redis\n'
    s += 'redis-cli CONFIG RESETSTAT >/dev/null\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} 2>/dev/null | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1721, 'Redis 모델링 4: 접속 중인 사용자, 안 읽은 메시지 수, 최고 기록만 올리는 Lua, 비트필드 카운터',
               '채팅·게임 서비스에서 Redis 로 자주 만드는 모델 네 가지입니다. 마지막 신호 시각을 점수로 둔 정렬 집합으로 접속 중인 사용자를 세고, '
               '읽은 위치만 저장해 안 읽은 메시지 수를 계산하고, 6.0 에 없는 "클 때만 갱신" 을 Lua 스크립트로 만들고, 사용자 1만 명의 작은 카운터를 문자열 하나에 BITFIELD 로 담습니다.',
               'linux-nosql', 'NoSQL·시계열', 191, 67, '💬', DOCS, 1721)
b.use_case = '접속 표시, 채팅 안 읽은 수 배지, 최고 기록 갱신, 사용자별 하루 시도 횟수 같은 기능을 Redis 로 메모리 적게, 경쟁 조건 없이 만들 수 있어요.'

b.choice('읽고 계산하고 쓰는 사이에 끼어든 변경',
         '포인트를 `GET` 으로 읽어 앱에서 계산한 뒤 `SET` 으로 씁니다. 두 서버가 동시에 하면 한쪽 변경이 사라집니다. Lua 를 쓰지 않고 막는 Redis 의 방법은?',
         '키가 바뀌었으면 트랜잭션을 실행하지 않게 하는 명령이 있습니다.',
         ['WATCH 로 지켜보다가 바뀌면 EXEC 가 실패해 다시 한다', 'MULTI 로 묶으면 GET 결과로 계산까지 서버가 해 준다', 'SET 에 NX 를 붙이면 앞의 값이 바뀐 것을 서버가 알아챈다', 'GET 대신 GETSET 을 쓰면 두 서버가 차례로 기다린다'], 0,
         '`WATCH key` 후 값을 읽고 계산해 `MULTI … EXEC` 를 보내면, 그사이 다른 클라이언트가 key 를 바꾼 경우 EXEC 가 nil 을 돌려주고 아무것도 실행하지 않습니다(낙관적 잠금). 앱은 처음부터 다시 합니다. '
         'MULTI 안의 명령은 EXEC 때 한꺼번에 실행될 뿐 중간 결과로 계산할 수 없고, NX 는 "키가 없을 때만" 이며, GETSET 은 기다림과 상관없습니다.')
b.choice('모든 접속 상태를 키 하나에',
         '사용자 2천만 명의 마지막 접속 시각을 정렬 집합 키 **하나**(`online`)에 넣었습니다. Redis Cluster 로 옮기려 할 때 가장 큰 문제는?',
         'Cluster 는 키 단위로 슬롯을 나눕니다. 키 하나는 어디에 있을까요?',
         ['키 하나가 한 노드에만 있어 부하와 메모리가 몰린다', '정렬 집합은 Cluster 에서 쓸 수 없는 자료구조다', '멤버가 많으면 ZADD 가 키 전체를 다시 정렬한다', '키 하나에는 멤버를 100만 개까지만 넣을 수 있다'], 0,
         'Cluster 는 키 이름으로 슬롯(노드)을 정하므로 큰 키 하나는 나뉘지 않고 한 노드의 메모리·CPU 를 다 씁니다. 지울 때도 오래 막습니다(`UNLINK` 로 뒤에서 지움). '
         '그래서 `online:{사용자id % 64}` 처럼 여러 키로 나누고 셀 때 합칩니다. ZADD 는 skiplist 라 O(log N) 이고, 멤버 수 한도는 약 40억입니다.')
b.choice('BITFIELD 카운터가 넘칠 때',
         '사용자별 하루 시도 횟수를 `BITFIELD tries INCRBY u8 #<id> 1` 로 셉니다(부호 없는 8비트). 어떤 사용자가 하루에 300번 시도하면 그 칸의 값은?',
         'BITFIELD 의 기본 넘침 처리(OVERFLOW)가 무엇인지 생각해 보세요.',
         ['기본값 WRAP 이라 한 바퀴 돌아 44 가 된다', '칸이 자동으로 16비트로 늘어나 300 이 된다', '255 에서 멈추고 그 뒤의 증가는 모두 무시된다', '오류가 나고 그 사용자 칸은 0 으로 되돌아간다'], 0,
         'BITFIELD 의 기본 넘침 처리는 `WRAP` 이라 u8 은 256 으로 나눈 나머지(300 → 44)가 됩니다. 한도에서 멈추게 하려면 `OVERFLOW SAT`(255 에서 멈춤), 넘치면 아무것도 하지 않고 nil 을 받으려면 `OVERFLOW FAIL` 을 '
         '`INCRBY` 앞에 둡니다. 칸 크기는 자동으로 늘지 않습니다.')
b.fill('키와 인자를 나눠 Lua 실행',
       '점수가 지금보다 클 때만 바꾸는 스크립트를 키 하나(`best`)와 인자 둘(사용자, 점수)로 실행합니다. 빈칸을 채우세요.',
       '스크립트를 실행하는 명령과, 뒤따르는 이름 중 몇 개가 키인지 알려 주는 수입니다.',
       "redis-cli {0} \"local c = redis.call('ZSCORE', KEYS[1], ARGV[1])\n  if not c or tonumber(ARGV[2]) > tonumber(c) then return redis.call('ZADD', KEYS[1], ARGV[2], ARGV[1]) end\n  return 0\" {1} best u7 530",
       ['EVAL', '1', 'EXEC', '2', 'SCRIPT', '0'], [0, 1],
       '`EVAL 스크립트 키개수 키... 인자...` 에서 키 개수 1 이면 `best` 는 `KEYS[1]`, 그 뒤 `u7`·`530` 은 `ARGV[1]`·`ARGV[2]` 가 됩니다. 키를 KEYS 로 넘겨야 Cluster 에서 키가 있는 노드로 보내집니다. '
       '스크립트는 다른 명령이 끼어들지 못하게 한 번에 실행되므로 읽고 비교하고 쓰는 사이의 경쟁이 없습니다. `redis-cli --eval 파일 키 , 인자` 로 파일을 실행할 수도 있습니다.')

# ---- 실습 1: 접속 중인 사용자
PY1 = r'''
import random
now = 1800000000 + random.randint(0, 10**6)
users = random.sample(range(1, 5000), 400)
last = {u: now - random.randint(30, 900) for u in users}
for u, t in last.items():
    print('ZADD online %d u%d' % (t, u))
beats = []
for u in random.sample(users, 60) + random.sample(range(5000, 6000), 20):
    t = now - random.randint(0, 25)
    beats.append((u, t)); last[u] = t
open('/srv/lab/beats.txt', 'w').write(''.join('u%d %d\n' % bt for bt in beats))
open('/srv/lab/now.txt', 'w').write('%d\n' % now)
keep = {u: t for u, t in last.items() if t >= now - 300}
open('/var/tmp/.lab_keep', 'w').write('\n'.join('u%d %d' % (u, t) for u, t in sorted(keep.items(), key=lambda x: (x[1], 'u%d' % x[0]))))
open('/var/tmp/.lab_n', 'w').write('%d %d' % (len(keep), sum(1 for t in keep.values() if t >= now - 60)))
'''
b.nt('최근 신호로 접속 중인 사용자 세기',
     NOTE + '\n\n정렬 집합 `online` 에 사용자마다 마지막 신호(하트비트) 시각이 점수(유닉스 초)로 있습니다. 실습에서는 "지금" 을 `/srv/lab/now.txt` 의 시각으로 정합니다.\n\n'
     '1. 방금 들어온 신호 `/srv/lab/beats.txt`(`사용자 시각`)를 반영하세요(새 사용자도 있습니다).\n'
     '2. 지금으로부터 **300초보다 오래전**(시각 < 지금 − 300)에 마지막 신호를 보낸 사용자를 한 명령으로 지우세요.\n'
     '3. `/srv/lab/count.txt` 에 `남은사용자수 최근60초안의사용자수` 를 한 줄로 적으세요(60초 안 = 시각 ≥ 지금 − 60).',
     '점수 범위로 지우는 명령과 세는 명령이 있습니다. 경계를 빼려면 점수 앞에 `(` 를 붙입니다.',
     'N=$(cat /srv/lab/now.txt)\n'
     "awk '{print \"ZADD online\", $2, $1}' /srv/lab/beats.txt | redis-cli >/dev/null\n"
     'redis-cli ZREMRANGEBYSCORE online -inf "($((N - 300))"\n'
     'echo "$(redis-cli ZCARD online) $(redis-cli ZCOUNT online $((N - 60)) +inf)" > /srv/lab/count.txt\ncat /srv/lab/count.txt\n\n'
     '# 신호가 올 때마다 ZADD 로 시각을 덮고, 주기적으로 ZREMRANGEBYSCORE 로 오래된 사용자를 치운다. 접속 수는 ZCOUNT 한 번이다',
     setup(PY1),
     [chk('신호가 반영됐고 300초 넘은 사용자만 지워졌다', '[ "$(redis-cli --raw ZRANGE online 0 -1 WITHSCORES | paste -d" " - - | awk \'{print $1, $2}\')" = "$(cat /var/tmp/.lab_keep)" ]'),
      chk('두 수를 맞게 적었다', SAME.format(a='.lab_n', f='/srv/lab/count.txt'))])

# ---- 실습 2: 안 읽은 메시지 수
PY2 = r'''
import random
rooms = ['r1', 'r2', 'r3']
users = ['amy', 'ben', 'cat', 'dan', 'eve', 'fay']
seq = 0; msgs = {r: [] for r in rooms}
for _ in range(240):
    seq += random.randint(1, 3); r = random.choice(rooms)
    msgs[r].append(seq); print('ZADD room:%s:msgs %d m%d' % (r, seq, seq))
read = {}
for r in rooms:
    for u in users:
        if random.random() < 0.8:
            pos = random.choice(msgs[r][:-3]); read[(r, u)] = pos
            print('HSET room:%s:read %s %d' % (r, u, pos))
me = random.choice(users)
open('/srv/lab/me.txt', 'w').write(me + '\n')
lines = ['%s %d' % (r, sum(1 for s in msgs[r] if s > read.get((r, me), 0))) for r in rooms]
open('/var/tmp/.lab_unread', 'w').write('\n'.join(lines))
open('/var/tmp/.lab_max', 'w').write(' '.join(str(msgs[r][-1]) for r in rooms))
open('/var/tmp/.lab_others', 'w').write('\n'.join('%s %s %d' % (r, u, read[(r, u)]) for r in rooms for u in users if u != me and (r, u) in read))
'''
CHK2B = ('M=$(cat /srv/lab/me.txt); set -- $(cat /var/tmp/.lab_max); '
         '[ "$(redis-cli HGET room:r1:read $M)" = "$1" ] && [ "$(redis-cli HGET room:r2:read $M)" = "$2" ] && [ "$(redis-cli HGET room:r3:read $M)" = "$3" ] && '
         'M=$(cat /srv/lab/me.txt); for r in r1 r2 r3; do redis-cli --raw HGETALL room:$r:read | paste -d" " - - | grep -v "^$M " | sed "s/^/$r /"; done > /tmp/.ro; '
         '[ "$(sort /tmp/.ro)" = "$(sort /var/tmp/.lab_others)" ]')
b.nt('방마다 안 읽은 메시지 수 배지',
     NOTE + '\n\n채팅방 r1·r2·r3 의 메시지가 정렬 집합 `room:<방>:msgs` 에 있습니다(점수 = 메시지 번호, 클수록 나중). 사용자마다 "어디까지 읽었는지" 는 해시 `room:<방>:read` 의 필드(사용자 → 마지막으로 읽은 메시지 번호)에 있습니다. 필드가 없으면 하나도 안 읽은 것입니다.\n\n'
     '`/srv/lab/me.txt` 의 사용자에 대해:\n'
     '1. 방마다 안 읽은 메시지 수를 `/srv/lab/unread.txt` 에 `방 수` 로 r1, r2, r3 순서대로 적으세요.\n'
     '2. 그다음 이 사용자가 세 방을 모두 열어 봤다고 하고, 읽은 위치를 방마다 **가장 최근 메시지 번호**로 바꾸세요(다른 사용자의 읽은 위치는 그대로).',
     '읽은 번호보다 큰 점수를 세면 됩니다(`ZCOUNT 키 (번호 +inf`). 필드가 없으면 0 으로 보세요. 가장 최근 메시지의 점수는 `ZREVRANGE 키 0 0 WITHSCORES` 로 얻습니다.',
     'M=$(cat /srv/lab/me.txt)\n'
     'for r in r1 r2 r3; do p=$(redis-cli HGET room:$r:read $M); echo "$r $(redis-cli ZCOUNT room:$r:msgs "(${p:-0}" +inf)"; done > /srv/lab/unread.txt\n'
     'cat /srv/lab/unread.txt\n'
     'for r in r1 r2 r3; do top=$(redis-cli --raw ZREVRANGE room:$r:msgs 0 0 WITHSCORES | tail -1); redis-cli HSET room:$r:read $M $top >/dev/null; done\n\n'
     '# 메시지마다 "읽음" 을 저장하지 않고 사용자별 위치 하나만 저장한다. 안 읽은 수는 ZCOUNT 한 번(O(log N))이다',
     setup(PY2),
     [chk('방별 안 읽은 수가 맞다', SAME.format(a='.lab_unread', f='/srv/lab/unread.txt')),
      chk('그 사용자의 읽은 위치만 방마다 최신으로 바뀌었다', CHK2B)])

# ---- 실습 3: 최고 기록만 올리는 Lua
PY3 = r'''
import random
users = ['p%02d' % i for i in range(1, 41)]
best = {}
for u in random.sample(users, 30):
    best[u] = random.randint(100, 900); print('ZADD best %d %s' % (best[u], u))
new = [(random.choice(users), random.randint(50, 1000)) for _ in range(200)]
open('/srv/lab/new.txt', 'w').write(''.join('%s %d\n' % n for n in new))
for u, s in new:
    if u not in best or s > best[u]:
        best[u] = s
open('/var/tmp/.lab_best', 'w').write('\n'.join('%s %d' % (u, best[u]) for u in sorted(best)))
'''
LUA_T = ('[ -s /srv/lab/best.lua ] && redis-cli DEL t:chk >/dev/null && '
         'redis-cli --eval /srv/lab/best.lua t:chk , a 50 >/dev/null && [ "$(redis-cli ZSCORE t:chk a)" = 50 ] && '
         'redis-cli --eval /srv/lab/best.lua t:chk , a 30 >/dev/null && [ "$(redis-cli ZSCORE t:chk a)" = 50 ] && '
         'redis-cli --eval /srv/lab/best.lua t:chk , a 70 >/dev/null && [ "$(redis-cli ZSCORE t:chk a)" = 70 ] && '
         'redis-cli --eval /srv/lab/best.lua t:chk , a 100 >/dev/null && [ "$(redis-cli ZSCORE t:chk a)" = 100 ] && '
         'redis-cli --eval /srv/lab/best.lua t:chk , b 9 >/dev/null && [ "$(redis-cli ZSCORE t:chk b)" = 9 ] && redis-cli DEL t:chk >/dev/null')
b.nt('기록이 더 높을 때만 바꾸는 스크립트',
     NOTE + '\n\n정렬 집합 `best` 에 선수별 최고 기록이 있습니다. 새 경기 결과 `/srv/lab/new.txt`(`선수 점수`, 200줄)를 반영해야 하는데, **지금 기록보다 높을 때만** 바꿔야 합니다(처음 나온 선수는 그대로 넣음). '
     '6.2 의 `ZADD ... GT` 는 이 서버(6.0)에 없습니다.\n\n'
     '1. Lua 스크립트 `/srv/lab/best.lua` 를 만드세요: `redis-cli --eval /srv/lab/best.lua <키> , <선수> <점수>` 로 부르면 그 키에서 위 규칙대로 바꿉니다.\n'
     '2. 그 스크립트로 `new.txt` 를 모두 반영하세요.',
     '`KEYS[1]` 이 키, `ARGV[1]`·`ARGV[2]` 가 선수·점수입니다. `redis.call(\'ZSCORE\', ...)` 는 없으면 false 를 돌려주고, 값은 문자열이라 `tonumber` 로 비교합니다. 점수 비교를 앱에서 하면 읽고 쓰는 사이에 다른 결과가 끼어들 수 있습니다.',
     "cat > /srv/lab/best.lua <<'EOF'\nlocal cur = redis.call('ZSCORE', KEYS[1], ARGV[1])\n"
     "if (not cur) or tonumber(ARGV[2]) > tonumber(cur) then\n  return redis.call('ZADD', KEYS[1], ARGV[2], ARGV[1])\nend\nreturn 0\nEOF\n"
     'while read -r u s; do redis-cli --eval /srv/lab/best.lua best , $u $s >/dev/null; done < /srv/lab/new.txt\n'
     'redis-cli ZREVRANGE best 0 4 WITHSCORES\n\n'
     '# 스크립트는 한 번에 실행돼 다른 명령이 끼어들지 못한다. 많이 부를 때는 SCRIPT LOAD 후 EVALSHA 로 스크립트 본문을 매번 보내지 않는다',
     setup(PY3),
     [chk('best 가 선수마다 가장 높은 기록이다', '[ "$(redis-cli --raw ZRANGE best 0 -1 WITHSCORES | paste -d" " - - | sort)" = "$(cat /var/tmp/.lab_best)" ]'),
      chk('best.lua 가 높을 때만 바꾸고 새 선수는 넣는다', LUA_T),
      chk('스크립트로 반영했다(EVAL 호출이 200번 이상)', 'n=$(redis-cli INFO commandstats | tr -d "\\r" | sed -n "s/^cmdstat_eval\\(sha\\)\\{0,1\\}:calls=\\([0-9]*\\).*/\\2/p" | awk \'{s += $1} END {print s + 0}\'); [ "$n" -ge 200 ]')])

# ---- 실습 4: BITFIELD 카운터
PY4 = r'''
import random
ev = [random.randint(0, 9999) for _ in range(6000)] + [9999]
heavy = random.sample(range(0, 9999), 3)
for h in heavy:
    ev += [h] * random.randint(270, 330)
random.shuffle(ev)
open('/srv/lab/tries.log', 'w').write(''.join('%d\n' % u for u in ev))
c = [0] * 10000
for u in ev:
    c[u] = min(255, c[u] + 1)
open('/var/tmp/.lab_bytes', 'wb').write(bytes(c))
q = sorted(random.sample(range(10000), 4) + heavy)
open('/srv/lab/ask.txt', 'w').write(''.join('%d\n' % u for u in q))
open('/var/tmp/.lab_ask', 'w').write('\n'.join('%d %d' % (u, c[u]) for u in q))
'''
b.nt('사용자 1만 명의 시도 횟수를 문자열 하나에',
     NOTE + '\n\n오늘 시도 기록 `/srv/lab/tries.log` 에 사용자 id(0~9999)가 시도마다 한 줄씩 있습니다. 사용자마다 키를 만들지 않고 문자열 키 `tries` 하나에 사용자당 **부호 없는 8비트** 칸으로 셉니다(`#id` 번째 칸).\n\n'
     '1. 기록을 모두 `tries` 에 반영하세요. 칸은 255 에서 **멈춰야** 합니다(한 바퀴 돌아 작은 수가 되면 안 됨). 다 하면 `STRLEN tries` 는 10000 입니다.\n'
     '2. `/srv/lab/ask.txt` 의 사용자들의 횟수를 `/srv/lab/ask_out.txt` 에 `id 횟수` 로 같은 순서대로 적으세요.',
     '`BITFIELD 키 OVERFLOW <방식> INCRBY u8 #칸 1` 입니다. 넘침 방식의 기본값이 무엇인지 문서에서 확인하세요. 기록 한 줄을 명령 한 줄로 바꿔 redis-cli 에 넣으면 됩니다. 읽을 때는 `BITFIELD 키 GET u8 #칸`.',
     "awk '{print \"BITFIELD tries OVERFLOW SAT INCRBY u8 #\" $1 \" 1\"}' /srv/lab/tries.log | redis-cli >/dev/null\n"
     'redis-cli STRLEN tries\n'
     'while read -r u; do echo "$u $(redis-cli BITFIELD tries GET u8 "#$u")"; done < /srv/lab/ask.txt > /srv/lab/ask_out.txt\ncat /srv/lab/ask_out.txt\n\n'
     '# 1만 명 × 1바이트 = 10KB 문자열 하나. 하루가 지나면 키 이름에 날짜를 넣어 새로 쓰고 EXPIRE 로 옛 키를 버린다',
     setup(PY4),
     [chk('tries 의 칸이 모두 맞다(255 에서 멈춤)', '[ "$(redis-cli STRLEN tries)" = 10000 ] && redis-cli --raw GET tries | head -c 10000 | cmp -s - /var/tmp/.lab_bytes'),
      chk('물어본 사용자의 횟수를 적었다', SAME.format(a='.lab_ask', f='/srv/lab/ask_out.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/now.txt
head -3 /srv/lab/beats.txt

# "사용자 시각" 을 "ZADD online 시각 사용자" 로 바꿔 흘려 넣는다
awk '{print "ZADD online", $2, $1}' /srv/lab/beats.txt | redis-cli > /dev/null

# 지금 - 300 = 1800725094 보다 작은 것을 지운다. ( 는 그 값을 빼고라는 뜻이다
redis-cli ZREMRANGEBYSCORE online -inf '(1800725094'

# 남은 사용자 수와 최근 60초(지금 - 60 = 1800725334 이상)의 수를 한 줄로 적는다
echo $(redis-cli ZCARD online) $(redis-cli ZCOUNT online 1800725334 +inf) > /srv/lab/count.txt
cat /srv/lab/count.txt

# 신호가 올 때마다 ZADD 로 시각을 덮고, 주기적으로 ZREMRANGEBYSCORE 로 오래된 사용자를 치운다. 접속 수는 ZCOUNT 한 번이다''',
    6: EX + '''cat /srv/lab/me.txt

# 방마다 어디까지 읽었는지 본다. 빈 값이면 0 으로 본다
for r in r1 r2 r3; do redis-cli HGET room:$r:read eve; done

# 그 번호보다 뒤의 메시지를 센다
redis-cli ZCOUNT room:r1:msgs '(16' +inf
redis-cli ZCOUNT room:r2:msgs '(328' +inf
redis-cli ZCOUNT room:r3:msgs '(343' +inf

cat > /srv/lab/unread.txt <<'EOF'
r1 75
r2 22
r3 26
EOF

# 방마다 마지막 메시지 번호(점수)를 보고 그 값으로 읽은 위치를 바꾼다
for r in r1 r2 r3; do redis-cli ZREVRANGE room:$r:msgs 0 0 WITHSCORES; done
redis-cli HSET room:r1:read eve 448
redis-cli HSET room:r2:read eve 460
redis-cli HSET room:r3:read eve 459

# 메시지마다 "읽음" 을 저장하지 않고 사용자별 위치 하나만 저장한다. 안 읽은 수는 ZCOUNT 한 번(O(log N))이다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    7: dict(file='/srv/lab/best.lua', runs=['while read u s; do redis-cli --eval /srv/lab/best.lua best , $u $s; done < /srv/lab/new.txt > /dev/null', 'redis-cli ZREVRANGE best 0 4 WITHSCORES'], mark='--', desc=[('를 만드세요: ', '를 완성하세요: ')], hint="조건은 `A or B` 로 잇습니다. 처음 나온 선수면 `cur` 가 false 이고, 점수는 글자라 `tonumber()` 로 바꿔 견줍니다('99' > '100' 은 글자로는 참입니다).", code=r'''
-- 사용: redis-cli --eval /srv/lab/best.lua <키> , <선수> <점수>
-- KEYS[1] 은 키, ARGV[1] 은 선수, ARGV[2] 는 새 점수다. ARGV 는 글자라 크기를 견주려면 tonumber() 로 바꾼다
local cur = redis.call('ZSCORE', KEYS[1], ARGV[1])   -- 지금 기록. 처음 나온 선수면 false
#[ 처음 나온 선수이거나 새 점수가 지금 기록보다 높을 때만 ZADD 하도록 조건을 고친다
#> cur 가 없으면(not) 바로 넣고, 있으면 둘 다 수로 바꿔 견준다
#| if false then
if (not cur) or tonumber(ARGV[2]) > tonumber(cur) then
#]
  return redis.call('ZADD', KEYS[1], ARGV[2], ARGV[1])
end
return 0
'''),
})

if __name__ == '__main__':
    preview(b)
