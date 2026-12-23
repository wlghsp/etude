import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1695: NoSQL·시계열 단원 191(Redis 자료구조로 모델링) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 겹침 조회(2026-12-17 로컬 DB): Redis 단원 31 에 캐시 패턴(527), 락(1051), 비트맵·HyperLogLog·순위표·Stream(964), 운영·복제 세트가 있다.
#   그래서 이 세트는 "데이터를 Redis 자료구조로 어떻게 담는가" 에 집중한다: 집합으로 만든 보조 인덱스, 정렬 집합 시간 인덱스와 길이 제한,
#   JSON 문자열을 해시로 옮기기, 집합 연산으로 관계 묻기.
# 샌드박스 linux-nosql(기본 이미지의 redis-server 6.0). setup 이 PID 파일로 앞 Redis 를 끄고 저장 없이 새로 띄운 뒤 python3 로 만든 명령을 redis-cli 로 넣는다.
#   기대값은 setup 의 python3 가 따로 계산해 /var/tmp/.lab_ans 에 둔다.

DOCS = [{"title": "Redis 문서: Data types", "url": "https://redis.io/docs/latest/develop/data-types/"},
        {"title": "Redis 문서: Secondary indexing", "url": "https://redis.io/docs/latest/develop/interact/search-and-query/indexing/"},
        {"title": "Redis 문서: Sorted sets", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"}]
NOTE = '이 터미널에는 Redis 가 `localhost:6379` 에 떠 있습니다(`redis-cli` 로 접속, 저장 꺼짐).'

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def setup(py):
    """Redis 를 새로 띄우고 py(파이썬)가 찍는 redis 명령을 넣는다. py 는 기대값을 /var/tmp/.lab_ans 에 쓴다."""
    s = COMMON + REDIS + put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py > /var/tmp/.s.redis\nredis-cli < /var/tmp/.s.redis >/dev/null\nrm -f /var/tmp/.s.py /var/tmp/.s.redis\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


ANS = 'open("/var/tmp/.lab_ans", "w").write'

b = SetBuilder(1695, 'Redis 모델링 1: 집합 보조 인덱스, 정렬 집합 타임라인, 해시로 옮기기, 관계 묻기',
               '키·값 저장소인 Redis 에서 "어떻게 찾을지" 를 먼저 정하고 자료구조를 고르는 모델링을 합니다. '
               '집합으로 태그 인덱스를 만들어 교집합으로 찾고, 정렬 집합으로 길이가 정해진 타임라인을 만들고, JSON 문자열을 해시로 옮겨 필드 하나만 바꾸고, 팔로우 관계를 집합 연산으로 묻습니다.',
               'linux-nosql', 'NoSQL·시계열', 191, 60, '🧱', DOCS, 1695)
b.use_case = 'Redis 에 태그 검색·타임라인·프로필·팔로우 같은 데이터를 담을 때, 조회 방식에 맞는 자료구조와 키 이름을 골라 설계할 수 있어요.'

b.choice('Redis 에서 "어떻게 찾을지" 가 먼저인 이유',
         '관계형 DB 는 테이블을 먼저 만들고 나중에 WHERE 로 아무 컬럼이나 찾습니다. Redis 로 상품을 담을 때 "가격 1만~2만 원 상품 찾기" 가 필요하다면?',
         'Redis 는 키로 값을 찾습니다. 값 안의 필드로 찾는 기능은 기본으로 없습니다.',
         ['가격을 점수로 한 정렬 집합을 따로 만들어 둔다', '상품 해시를 모두 SCAN 해서 값을 비교하면 된다', 'GET 에 가격 범위를 조건으로 주면 된다', '키 이름에 가격을 넣고 KEYS 로 찾으면 된다'], 0,
         'Redis 는 조회 방식마다 그에 맞는 구조(보조 인덱스)를 직접 만들어 같이 갱신합니다. 가격 범위면 `ZADD idx:price 가격 상품id` 후 `ZRANGEBYSCORE`. '
         'SCAN·KEYS 로 전체를 훑으면 데이터가 늘수록 느려지고 KEYS 는 서버를 멈춥니다. 그래서 쓰기 때 인덱스도 함께 바꿔야 하고(MULTI 나 Lua 로 묶기), 찾는 방식이 늘수록 쓰기 비용이 늘어납니다.')
b.choice('JSON 문자열과 해시',
         '사용자 프로필을 `SET user:7 \'{"name":..,"points":120,...}\'` 처럼 JSON 문자열로 두었는데, 포인트만 자주 바뀝니다. 해시(`HSET user:7 name .. points 120`)로 바꾸면 좋은 점은?',
         '포인트 하나를 올리려면 지금은 무엇을 읽고 써야 하는지 보세요.',
         ['HINCRBY 로 필드 하나를 원자적으로 바꾼다', '해시는 만료 시간을 필드마다 따로 준다', '해시는 값이 자동으로 JSON 검증을 거친다', '해시로 바꾸면 키 개수가 반으로 줄어든다'], 0,
         'JSON 문자열은 포인트 하나를 바꾸려 해도 전체를 읽고 고쳐 다시 써야 하고, 두 클라이언트가 동시에 하면 한쪽 변경이 사라집니다. '
         '해시는 `HINCRBY user:7 points 10` 처럼 필드 하나를 서버에서 원자적으로 바꾸고, 필요한 필드만 `HGET`·`HMGET` 으로 읽습니다. 만료는 키 단위입니다(필드별 만료는 7.4 부터).')
b.choice('끝없이 커지는 키',
         '사용자별 활동 기록을 `ZADD feed:사용자 시각 활동id` 로 계속 넣기만 했더니 메모리가 계속 늘었습니다. 화면은 최근 50개만 보여 줍니다. 알맞은 설계는?',
         '정렬 집합에서 순위 범위로 지우는 명령이 있습니다.',
         ['넣을 때마다 순위로 50개 밖을 잘라 낸다', '키 전체에 하루 만료를 걸어 통째로 지운다', '활동 기록을 문자열 하나에 이어 붙인다', '정렬 집합 대신 집합(SET)에 넣는다'], 0,
         '`ZADD` 다음에 `ZREMRANGEBYRANK feed:u 0 -51` 을 하면 점수(시각)가 큰 50개만 남습니다(MULTI 로 묶음). 길이가 정해진 키는 메모리를 예측할 수 있습니다. '
         '키 전체 만료는 오래 활동한 사용자의 최근 기록까지 지우고, 집합은 순서가 없습니다.')
b.fill('태그 두 개를 모두 가진 상품',
       '태그마다 상품 id 집합(`tag:eco`, `tag:sale` ...)을 두었습니다. 두 태그를 모두 가진 상품을 찾아 새 집합에 저장하고 60초 뒤 지워지게 합니다. 빈칸을 채우세요.',
       '교집합을 구해 저장하는 명령과, 키에 남은 수명을 정하는 명령입니다.',
       'redis-cli {0} tmp:eco+sale tag:eco tag:sale\nredis-cli {1} tmp:eco+sale 60\nredis-cli SMEMBERS tmp:eco+sale',
       ['SINTERSTORE', 'EXPIRE', 'SUNIONSTORE', 'PERSIST', 'SDIFFSTORE', 'TTL'], [0, 1],
       '`SINTERSTORE 목적지 키...` 는 교집합을 구해 목적지에 저장합니다(`SINTER` 는 결과만 돌려줌). 결과를 페이지로 나눠 보거나 정렬할 때 저장해 두면 편합니다. '
       '`EXPIRE 키 초` 로 임시 결과가 쌓이지 않게 합니다. 합집합은 `SUNIONSTORE`, 차집합은 `SDIFFSTORE` 입니다.')

# ---- 실습 1: 집합 보조 인덱스로 찾기
PY1 = r'''
import random
tags = ['eco', 'sale', 'new', 'pro', 'mini']
prods = {}
for i in range(1, 301):
    t = [x for x in tags if random.random() < 0.35]
    prods[i] = dict(name='p%03d' % i, price=random.randint(5, 300) * 100, tags=t)
    print('HSET product:%d name %s price %d' % (i, prods[i]['name'], prods[i]['price']))
    for x in t:
        print('SADD tag:%s %d' % (x, i))
a, c = random.sample(['eco', 'sale', 'new', 'pro'], 2)
open('/srv/lab/tags.txt', 'w').write('%s %s\n' % (a, c))
hit = sorted((p['price'], p['name']) for p in prods.values() if a in p['tags'] and c in p['tags'])
''' + ANS + r'''(''.join('%s %d\n' % (n, pr) for pr, n in hit))
'''
b.nt('두 태그를 모두 가진 상품을 인덱스로 찾기',
     NOTE + '\n\n상품은 해시 `product:<id>`(필드 `name`, `price`)에 있고, 태그별로 상품 id 를 담은 집합 `tag:<태그>` 가 인덱스로 있습니다.\n\n'
     '`/srv/lab/tags.txt` 의 두 태그를 **모두** 가진 상품을 찾아 `/srv/lab/hit.txt` 에 `name price` 로 한 줄씩, **가격이 싼 순서**(가격이 같으면 name 순)로 적으세요. '
     '`KEYS`·`SCAN` 으로 상품 전체를 훑지 마세요(인덱스로 찾는 것이 목적).',
     '두 집합의 교집합으로 id 를 얻고, id 마다 `HMGET product:id name price` 로 값을 가져와 셸에서 정렬하면 됩니다(`sort -k2 -n`).',
     'set -- $(cat /srv/lab/tags.txt)\n'
     'for id in $(redis-cli SINTER tag:$1 tag:$2); do redis-cli --raw HMGET product:$id name price | paste -sd" "; done | sort -k2,2n -k1,1 > /srv/lab/hit.txt\n'
     'cat /srv/lab/hit.txt\n\n'
     '# 정렬까지 Redis 에서 하려면 가격 정렬 집합 idx:price 를 두고 ZINTERSTORE 로 교집합과 점수를 함께 얻는다',
     setup(PY1),
     [chk('두 태그를 가진 상품을 가격순으로 모두 적었다', '[ -s /var/tmp/.lab_ans ] && [ "$(awk \'NF{print $1, $2}\' /srv/lab/hit.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans | sed "/^$/d")" ]'),
      chk('전체를 훑지 않았다(KEYS·SCAN 호출 없음)', '! redis-cli INFO commandstats | grep -qE "^cmdstat_(keys|scan):"')])

# ---- 실습 2: 길이가 정해진 타임라인
PY2 = r'''
import random
base = 1796000000
ev = sorted(random.sample(range(base, base + 86400), 180))
for k, t in enumerate(ev):
    print('ZADD feed:u7 %d act-%d' % (t, k + 1))
N = random.choice([30, 40, 50])
lo = ev[-N + 5]; hi = ev[-6]
open('/srv/lab/task.txt', 'w').write('keep=%d from=%d to=%d\n' % (N, lo, hi))
keep = ev[-N:]
''' + ANS + r'''(''.join('act-%d\n' % (ev.index(t) + 1) for t in keep if lo <= t <= hi))
open('/var/tmp/.lab_keep', 'w').write(''.join('act-%d\n' % (ev.index(t) + 1) for t in keep))
'''
b.nt('최근 것만 남기는 타임라인',
     NOTE + '\n\n사용자 u7 의 활동이 정렬 집합 `feed:u7` 에 있습니다(점수 = 유닉스 시각 초, 멤버 = 활동 id). 너무 많이 쌓였습니다.\n'
     '1. `/srv/lab/task.txt` 의 `keep` 개수만큼 **가장 최근** 활동만 남기고 나머지를 지우세요(한 명령으로).\n'
     '2. 남은 활동 중 시각이 `from` 이상 `to` 이하인 활동 id 를 **오래된 순서**로 `/srv/lab/range.txt` 에 한 줄씩 적으세요.',
     '순위는 점수가 작은 것(오래된 것)이 0 입니다. 음수 순위는 끝(최근)에서 셉니다. 범위 조회는 점수로 하는 명령이 따로 있습니다.',
     'eval $(tr " " "\\n" < /srv/lab/task.txt | sed "s/^/T_/")    # T_keep, T_from, T_to\n'
     'redis-cli ZREMRANGEBYRANK feed:u7 0 $(( -T_keep - 1 ))\nredis-cli ZCARD feed:u7\n'
     'redis-cli --raw ZRANGEBYSCORE feed:u7 $T_from $T_to > /srv/lab/range.txt\ncat /srv/lab/range.txt\n\n'
     '# ZREMRANGEBYRANK key 0 -(N+1) 은 최근 N 개만 남긴다. 실제로는 ZADD 와 함께 MULTI 로 묶어 넣을 때마다 자른다',
     setup(PY2),
     [chk('가장 최근 keep 개만 남았다', '[ "$(redis-cli --raw ZRANGE feed:u7 0 -1)" = "$(cat /var/tmp/.lab_keep | sed "/^$/d")" ]'),
      chk('시각 범위의 활동을 오래된 순으로 적었다', '[ -s /srv/lab/range.txt ] && [ "$(sed "/^$/d" /srv/lab/range.txt)" = "$(sed "/^$/d" /var/tmp/.lab_ans)" ]')])

# ---- 실습 3: JSON 문자열을 해시로
PY3 = r'''
import json, random
users = {}
for i in range(1, 41):
    u = dict(name='user%d' % i, city=random.choice(['Seoul', 'Busan', 'Daegu']), points=random.randint(0, 500))
    users[i] = u
    print("SET user:%d '%s'" % (i, json.dumps(u, separators=(',', ':'))))
w = random.randint(1, 40); add = random.randint(10, 90)
open('/srv/lab/task.txt', 'w').write('user=%d add=%d\n' % (w, add))
users[w]['points'] += add
''' + ANS + r'''(''.join('%d %s %s %d\n' % (i, u['name'], u['city'], u['points']) for i, u in sorted(users.items())))
'''
CHK3 = ('for i in $(seq 1 40); do [ "$(redis-cli TYPE user:$i)" = hash ] || exit 1; '
        'echo "$i $(redis-cli --raw HMGET user:$i name city points | paste -sd" ")"; done > /tmp/.h && '
        '[ "$(cat /tmp/.h)" = "$(sed "/^$/d" /var/tmp/.lab_ans)" ] && [ "$(redis-cli HLEN user:1)" = 3 ]')
b.nt('JSON 문자열 프로필을 해시로 옮기기',
     NOTE + '\n\n사용자 40명(`user:1` ~ `user:40`)의 프로필이 JSON 문자열로 저장돼 있습니다(`{"name":..,"city":..,"points":..}`).\n'
     '1. 40개 키를 모두 **같은 이름의 해시**(필드 `name`, `city`, `points`)로 바꾸세요. 값은 그대로.\n'
     '2. 그다음 `/srv/lab/task.txt` 의 사용자 포인트를 `add` 만큼 **해시 필드만** 올리세요.',
     '문자열 키에 바로 HSET 을 하면 WRONGTYPE 오류가 납니다. 값을 읽어 `jq` 로 필드를 꺼내고, 키를 지운 뒤 해시로 다시 쓰세요(MULTI·EXEC 로 묶으면 중간 상태가 보이지 않습니다).',
     'for i in $(seq 1 40); do\n  j=$(redis-cli --raw GET user:$i)\n'
     '  printf "MULTI\\nDEL user:%s\\nHSET user:%s name %s city %s points %s\\nEXEC\\n" $i $i "$(echo "$j" | jq -r .name)" "$(echo "$j" | jq -r .city)" "$(echo "$j" | jq -r .points)" | redis-cli >/dev/null\n'
     'done\n'
     'U=$(sed -E "s/.*user=([0-9]+).*/\\1/" /srv/lab/task.txt); A=$(sed -E "s/.*add=([0-9]+).*/\\1/" /srv/lab/task.txt)\n'
     'redis-cli HINCRBY user:$U points $A\nredis-cli HGETALL user:$U\n\n'
     '# 이제 포인트 하나를 바꿀 때 문서 전체를 읽고 쓸 필요가 없고, 동시에 올려도 값이 사라지지 않는다',
     setup(PY3),
     [chk('40명 모두 같은 값의 해시이고 포인트가 올랐다', CHK3)])

# ---- 실습 4: 집합 연산으로 관계 묻기
PY4 = r'''
import random
n = 30
fol = {i: set(random.sample([j for j in range(1, n + 1) if j != i], random.randint(3, 9))) for i in range(1, n + 1)}
for i, s in fol.items():
    print('SADD following:%d %s' % (i, ' '.join(map(str, sorted(s)))))
    pass
fans = {i: {j for j in fol if i in fol[j]} for i in fol}
for i, s in fans.items():
    if s:
        print('SADD followers:%d %s' % (i, ' '.join(map(str, sorted(s)))))
me = random.randint(1, n)
open('/srv/lab/me.txt', 'w').write('%d\n' % me)
mutual = sorted(fol[me] & fans[me])
rec = sorted(set().union(*[fol[x] for x in fol[me]]) - fol[me] - {me})
''' + ANS + r'''('mutual ' + ' '.join(map(str, mutual)) + '\nrec ' + ' '.join(map(str, rec)) + '\n')
'''
b.nt('맞팔로우와 친구의 친구 추천',
     NOTE + '\n\n팔로우 관계가 집합 두 종류로 있습니다: `following:<id>`(그 사람이 팔로우하는 id), `followers:<id>`(그 사람을 팔로우하는 id).\n\n'
     '`/srv/lab/me.txt` 의 사용자에 대해 다음 두 줄을 `/srv/lab/rel.txt` 에 적으세요(id 는 작은 순서, 공백으로 구분).\n'
     '```\nmutual <서로 팔로우하는 id들>\nrec <내가 팔로우하는 사람들이 팔로우하는 사람 중, 내가 아직 팔로우하지 않았고 나 자신도 아닌 id들>\n```',
     '맞팔로우는 두 집합의 교집합입니다. 추천은 "팔로우하는 사람들의 following 합집합" 에서 내 following 과 나를 빼면 됩니다(`SUNIONSTORE` 다음 `SDIFF`). 결과는 `sort -n | paste -sd" "` 로 정리하세요.',
     'M=$(cat /srv/lab/me.txt)\n'
     'echo "mutual $(redis-cli SINTER following:$M followers:$M | sort -n | paste -sd" ")" > /srv/lab/rel.txt\n'
     'redis-cli SUNIONSTORE tmp:fof $(redis-cli SMEMBERS following:$M | sed "s/^/following:/") >/dev/null\n'
     'redis-cli SADD tmp:me $M >/dev/null\n'
     'echo "rec $(redis-cli SDIFF tmp:fof following:$M tmp:me | sort -n | paste -sd" ")" >> /srv/lab/rel.txt\n'
     'redis-cli DEL tmp:fof tmp:me >/dev/null\ncat /srv/lab/rel.txt\n\n'
     '# 관계를 양쪽 방향 집합으로 함께 저장해 두면(쓰기 두 번) 어느 쪽 질문이든 집합 연산 한 번으로 답한다',
     setup(PY4),
     [chk('맞팔로우 목록이 맞다', '[ "$(grep "^mutual" /srv/lab/rel.txt | tr -s " " | sed "s/ *$//")" = "$(grep "^mutual" /var/tmp/.lab_ans | sed "s/ *$//")" ]'),
      chk('추천 목록이 맞다', '[ "$(grep "^rec" /srv/lab/rel.txt | tr -s " " | sed "s/ *$//")" = "$(grep "^rec" /var/tmp/.lab_ans | sed "s/ *$//")" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/tags.txt

# 두 집합에 모두 든 id 를 찾는다
redis-cli SINTER tag:sale tag:pro

# 위에서 본 id 마다 이름과 가격만 읽어 가격순(같으면 이름순)으로 적는다
for id in $(redis-cli SINTER tag:sale tag:pro); do echo $(redis-cli HMGET product:$id name price); done | sort -k2,2n -k1,1 > /srv/lab/hit.txt
cat /srv/lab/hit.txt

# 정렬까지 Redis 에서 하려면 가격 정렬 집합 idx:price 를 두고 ZINTERSTORE 로 교집합과 점수를 함께 얻는다''',
    6: EX + '''cat /srv/lab/task.txt

# 순위는 오래된 것이 0 번, 가장 최근이 -1 번이다. 최근 30 개를 남기려면 0 번부터 -31 번까지 지운다
redis-cli ZREMRANGEBYRANK feed:u7 0 -31
redis-cli ZCARD feed:u7

# 점수(시각) 범위로 꺼낸다. 작은 점수부터 나온다
redis-cli ZRANGEBYSCORE feed:u7 1796069874 1796080762 > /srv/lab/range.txt
cat /srv/lab/range.txt

# ZREMRANGEBYRANK key 0 -(N+1) 은 최근 N 개만 남긴다. 실제로는 ZADD 와 함께 MULTI 로 묶어 넣을 때마다 자른다''',
    7: EX + '''# 한 명의 모양을 본다
redis-cli --raw GET user:1

# 값을 변수에 받아 둔 뒤 문자열 키를 지우고, 같은 이름의 해시로 넣는다
for i in $(seq 1 40); do
  j=$(redis-cli --raw GET user:$i)
  redis-cli DEL user:$i
  redis-cli HSET user:$i name "$(echo "$j" | jq -r .name)" city "$(echo "$j" | jq -r .city)" points "$(echo "$j" | jq -r .points)"
done > /dev/null
redis-cli HGETALL user:1

cat /srv/lab/task.txt
redis-cli HINCRBY user:8 points 37

# 이제 포인트 하나를 바꿀 때 문서 전체를 읽고 쓸 필요가 없고, 동시에 올려도 값이 사라지지 않는다
# 운영 중이라면 DEL 과 HSET 을 MULTI/EXEC 로 묶어, 그 사이에 키가 없는 순간이 보이지 않게 한다''',
    8: EX + '''cat /srv/lab/me.txt

# 내가 팔로우하고 나를 팔로우하는 사람
redis-cli SINTER following:17 followers:17 | sort -n | paste -sd' '

# 첫 줄에 내가 팔로우하는 사람이 나온다. 그 id 마다 following:id 를 하나씩 적어 모두 합친 뒤(몇 명인지는 사람마다 다르다), 이미 팔로우한 사람을 뺀다
redis-cli SMEMBERS following:17 | sort -n | paste -sd' '
redis-cli SUNIONSTORE tmp:fof following:1 following:3 following:20 following:21 following:26 following:27 following:29
redis-cli SDIFF tmp:fof following:17 | sort -n | paste -sd' '
redis-cli DEL tmp:fof

# 나온 두 줄을 적는다. 둘째 줄에서 나 자신(17)은 뺀다
cat > /srv/lab/rel.txt <<'EOF'
mutual 3 21
rec 2 4 5 6 7 8 9 10 11 13 14 16 18 19 22 23 24 25 28 30
EOF

# 관계를 양쪽 방향 집합으로 함께 저장해 두면(쓰기 두 번) 어느 쪽 질문이든 집합 연산 한 번으로 답한다''',
})

if __name__ == '__main__':
    preview(b)
