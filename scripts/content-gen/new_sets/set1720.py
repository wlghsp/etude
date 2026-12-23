import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1720: NoSQL·시계열 단원 191(Redis 자료구조로 모델링) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1695(집합 인덱스·타임라인·해시·관계), 1705(요청 제한·커서·자동 완성·GEO), 단원 31 의 964(출석 비트맵·HLL·주간 순위표 ZUNIONSTORE)·1051(락·재고)·927(같은 점수에서 끊기는 목록 페이지).
#   여기서는 동점을 정하는 합성 점수, 작은 값을 해시 버킷에 모아 메모리 줄이기, 시간 버킷 카운터 키, 어긋난 보조 인덱스를 SCAN 으로 다시 맞추기.
# 샌드박스 linux-nosql 의 redis-server 6.0.16(직접 확인): 작은 해시는 ziplist 인코딩(7.0 부터 listpack), hash-max-ziplist-entries 기본 512 로 설정돼 있다(이미지 기본).
#   키 2만 개(값 0~999)를 해시 버킷 200개로 옮기면 used_memory 가 약 2.09MB → 1.30MB(빈 서버 약 0.86MB).
# 1695 와 같은 방식: setup 이 PID 파일로 앞 Redis 를 끄고 새로 띄운 뒤 python3 가 만든 명령을 넣고, 기대값은 python3 가 따로 계산한다.

DOCS = [{"title": "Redis 문서: Sorted sets", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
        {"title": "Redis 문서: Memory optimization", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/memory-optimization/"},
        {"title": "Redis 문서: SCAN", "url": "https://redis.io/docs/latest/commands/scan/"}]
NOTE = '이 터미널에는 Redis 6.0 이 `localhost:6379` 에 떠 있습니다(`redis-cli` 로 접속, 저장 꺼짐).'

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def setup(py='', before='', after=''):
    """Redis 를 새로 띄우고 py(파이썬)가 찍는 redis 명령을 넣는다. py 는 기대값을 /var/tmp/.lab_* 에 쓴다."""
    s = COMMON + REDIS + before
    if py:
        s += put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py > /var/tmp/.s.redis\nredis-cli < /var/tmp/.s.redis >/dev/null\nrm -f /var/tmp/.s.py /var/tmp/.s.redis\n'
    s += after + 'redis-cli CONFIG RESETSTAT >/dev/null\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} 2>/dev/null | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1720, 'Redis 모델링 3: 동점 순위표, 해시 버킷으로 메모리 줄이기, 시간 버킷 카운터, 어긋난 인덱스 고치기',
               'Redis 로 모델링할 때 자주 부딪히는 네 가지를 직접 해 봅니다. 점수가 같을 때 먼저 달성한 사람이 앞서도록 합성 점수를 만들고, '
               '작은 값 수만 개를 해시 버킷에 모아 메모리를 줄이고, 시간 단위 키로 조회수를 세어 일정 기간 뒤 저절로 사라지게 하고, 원본과 어긋난 보조 인덱스를 SCAN 으로 훑어 다시 맞춥니다.',
               'linux-nosql', 'NoSQL·시계열', 191, 66, '🏅', DOCS, 1720)
b.use_case = '게임·이벤트 순위표의 동점 처리, 수많은 작은 값의 메모리 절약, 시간대별 조회수 집계, 원본과 어긋난 Redis 인덱스 복구를 직접 할 수 있어요.'

b.choice('같은 점수일 때 먼저 달성한 사람을 위로',
         '퀴즈 대회 순위표를 `ZADD board 점수 사용자id` 로 만들었습니다. 점수가 같으면 **먼저 다 푼 사람**이 위에 와야 하는데, 지금은 동점자가 사용자 id 순서로 나옵니다. 알맞은 방법은?',
         '정렬 집합은 점수가 같으면 멤버를 무엇으로 정렬할까요? 점수 하나에 두 기준을 함께 담을 수 있습니다.',
         ['점수와 달성 시각을 한 숫자로 합쳐 점수로 쓴다', 'ZADD 에 NX 를 붙여 먼저 넣은 사람이 앞서게 한다', '같은 점수는 넣은 순서대로 정렬되니 그대로 둔다', 'ZREVRANGE 에 WITHSCORES 를 붙여 시각순으로 본다'], 0,
         '정렬 집합은 점수가 같으면 멤버를 바이트 사전순으로 정렬합니다(넣은 순서가 아님). 그래서 `점수 × 10^10 + (9999999999 − 달성 시각초)` 처럼 '
         '큰 자리에 점수, 작은 자리에 "빠를수록 큰 값" 을 넣은 합성 점수를 씁니다. 점수는 배정밀도 실수라 2^53(약 9×10^15)까지만 정수가 정확하니 자릿수를 계산해야 합니다. '
         'NX 는 "없을 때만 추가" 라 순서와 상관없고, WITHSCORES 는 점수를 함께 보여 줄 뿐입니다.')
b.choice('작은 값 수만 개를 해시에 모으면 메모리가 주는 이유',
         '`rate:<id>` 문자열 키 2만 개를 `rateb:<id/100>` 해시 200개(필드 `<id%100>`)로 옮겼더니 메모리가 크게 줄었습니다. 가장 큰 이유는?',
         '`OBJECT ENCODING rateb:3` 을 쳐 보면 무엇이 나올지 생각해 보세요. 키 하나마다 붙는 비용도 있습니다.',
         ['작은 해시는 압축된 연속 배열(ziplist)로 저장된다', '해시 필드의 값은 서버가 자동으로 gzip 으로 압축한다', '해시로 모으면 만료 시간 정보가 필드마다 빠진다', '해시는 디스크에 내려 두고 필요할 때만 메모리로 읽는다'], 0,
         '키마다 사전 항목·객체 머리말·만료 정보 같은 고정 비용이 붙습니다. 필드 수와 값 길이가 `hash-max-ziplist-entries`·`hash-max-ziplist-value` 보다 작은 해시는 '
         '포인터 없이 한 덩어리 배열(ziplist, 7.0 부터 listpack)에 들어가 훨씬 작습니다. 대신 필드 조회가 배열을 훑는 O(N) 이라 버킷 크기를 한도 안으로 유지하고, 만료는 키(버킷) 단위로만 걸립니다. gzip·디스크 저장은 Redis 가 하지 않습니다.')
b.choice('SCAN 으로 키를 훑을 때',
         '운영 중인 Redis 에서 `product:*` 키를 모두 훑어 처리하려고 `KEYS` 대신 `SCAN 0 MATCH product:* COUNT 500` 을 커서가 0 이 될 때까지 반복합니다. 맞는 설명은?',
         'SCAN 은 서버를 오래 막지 않는 대신 무엇을 보장하고 무엇을 보장하지 않을까요?',
         ['같은 키가 두 번 나올 수 있어 처리가 중복을 견뎌야 한다', 'COUNT 500 이면 한 번에 정확히 500개씩 돌려준다', '커서를 도는 동안 새로 생긴 키도 반드시 모두 나온다', 'MATCH 로 거르면 서버가 그 키들만 골라 읽어 빠르다'], 0,
         'SCAN 은 처음부터 끝까지 있던 키는 적어도 한 번 돌려주지만, 해시 테이블이 커지거나 줄면 같은 키를 또 줄 수 있습니다. 그래서 처리(인덱스 다시 넣기 등)는 여러 번 해도 같은 결과가 나와야 합니다. '
         'COUNT 는 한 번에 볼 양의 힌트일 뿐이고, 도는 중에 생긴 키는 나올 수도 안 나올 수도 있으며, MATCH 는 가져온 뒤에 거르는 것이라 훑는 양은 같습니다.')
b.fill('내 앞뒤 순위 보기',
       '순위표 `board` 에서 사용자 `u42` 의 순위(0 부터, 높은 점수가 0)를 구한 뒤, 그 앞뒤 두 명씩을 점수와 함께 봅니다(순위가 10 이었다면). 빈칸을 채우세요.',
       '높은 점수부터 센 순위를 주는 명령과, 점수를 함께 받는 옵션입니다.',
       'redis-cli {0} board u42          # 10\nredis-cli ZREVRANGE board 8 12 {1}',
       ['ZREVRANK', 'WITHSCORES', 'ZRANK', 'ZSCORE', 'BYSCORE', 'LIMIT'], [0, 1],
       '`ZREVRANK` 는 높은 점수부터 센 순위(0 부터)를, `ZRANK` 는 낮은 점수부터 센 순위를 줍니다. `ZREVRANGE 키 시작 끝 WITHSCORES` 로 그 순위 범위를 점수와 함께 받습니다. '
       '`ZSCORE` 는 점수만 주고, `BYSCORE`·`LIMIT` 은 점수 범위 조회(`ZREVRANGEBYSCORE`)에 쓰는 말입니다(6.2 의 ZRANGE 통합 문법은 6.0 에 없음).')

# ---- 실습 1: 동점 순위표
PY1 = r'''
import random
users = random.sample(range(100, 1000), 150)
ts = random.sample(range(1797000000, 1797000000 + 7200), 150)
rows = [('u%d' % u, random.randint(10, 22), t) for u, t in zip(users, ts)]
open('/srv/lab/results.txt', 'w').write(''.join('%s %d %d\n' % r for r in rows))
order = sorted(rows, key=lambda r: (-r[1], r[2]))
open('/var/tmp/.lab_order', 'w').write('\n'.join(r[0] for r in order))
me = random.choice(order[20:120])
open('/srv/lab/me.txt', 'w').write(me[0] + '\n')
open('/var/tmp/.lab_rank', 'w').write(str(order.index(me) + 1))
'''
b.nt('점수가 같으면 먼저 푼 사람이 앞서는 순위표',
     NOTE + '\n\n`/srv/lab/results.txt` 에 퀴즈 결과가 `사용자 점수 다푼시각(유닉스 초)` 으로 150줄 있습니다. 점수는 10~22 라 동점이 많습니다.\n\n'
     '1. 정렬 집합 `board` 를 만드세요(멤버 = 사용자). `ZREVRANGE board 0 -1` 이 **점수가 높은 순, 같으면 먼저 푼(시각이 작은) 순**으로 나와야 합니다.\n'
     '2. `/srv/lab/me.txt` 사용자의 등수(1등부터)를 `ZREVRANK` 로 구해 `/srv/lab/rank.txt` 에 숫자만 적으세요.',
     '점수가 같으면 정렬 집합은 멤버 이름 사전순입니다. 점수 하나에 "점수" 와 "먼저 풀수록 커지는 값" 을 서로 겹치지 않는 자릿수로 나눠 담으면 됩니다(시각이 몇 자리인지 보세요). '
     '큰 수를 awk 로 찍을 때는 `%d` 대신 `%.0f` 를 쓰세요(mawk 의 %d 는 큰 수를 자릅니다).',
     'awk \'{printf "ZADD board %.0f %s\\n", $2 * 1e10 + (9999999999 - $3), $1}\' /srv/lab/results.txt | redis-cli >/dev/null\n'
     'redis-cli ZREVRANGE board 0 4 WITHSCORES\n'
     'echo $(( $(redis-cli ZREVRANK board $(cat /srv/lab/me.txt)) + 1 )) > /srv/lab/rank.txt\ncat /srv/lab/rank.txt\n\n'
     '# 합성 점수는 5×10^11 정도라 2^53 안이다. 화면에 원래 점수를 보일 때는 점수 / 10^10 의 정수 부분을 쓴다',
     setup(PY1),
     [chk('board 가 점수 높은 순, 동점은 먼저 푼 순이다', '[ "$(redis-cli ZCARD board)" = 150 ] && [ "$(redis-cli --raw ZREVRANGE board 0 -1)" = "$(cat /var/tmp/.lab_order)" ]'),
      chk('등수를 맞게 적었다', SAME.format(a='.lab_rank', f='/srv/lab/rank.txt'))])

# ---- 실습 2: 해시 버킷
PY2 = r'''
import random
vals = [random.randint(0, 999) for _ in range(20000)]
for i, v in enumerate(vals):
    print('SET rate:%d %d' % (i, v))
q = random.randint(0, 19999)
open('/srv/lab/id.txt', 'w').write('%d\n' % q)
open('/var/tmp/.lab_val', 'w').write(str(vals[q]))
open('/var/tmp/.lab_vals', 'w').write('\n'.join(map(str, vals)) + '\n')
'''
MEM = "redis-cli INFO memory | tr -d '\\r' | sed -n 's/^used_memory://p'"
CHK2A = ('[ "$(redis-cli DBSIZE)" = 200 ] && for k in 0 57 123 199; do [ "$(redis-cli TYPE rateb:$k)" = hash ] && [ "$(redis-cli OBJECT ENCODING rateb:$k)" = ziplist ] && [ "$(redis-cli HLEN rateb:$k)" = 100 ] || exit 1; done && '
         'for b in $(seq 0 199); do echo "HVALS rateb:$b"; done | redis-cli > /tmp/.hv && '
         'for b in $(seq 0 199); do echo "HKEYS rateb:$b"; done | redis-cli > /tmp/.hk && '
         'paste -d" " /tmp/.hk /tmp/.hv > /tmp/.hkv && awk \'{print NR-1, $0}\' /var/tmp/.lab_vals > /tmp/.exp && '
         'awk \'NR==FNR{e[$1]=$2; next} {b=int((FNR-1)/100); id=b*100+$1; if (!(id in e) || e[id] != $2) bad=1; n++} END{exit (bad || n != 20000)}\' /tmp/.exp /tmp/.hkv')
CHK2B = ('B=$(cat /var/tmp/.lab_base); F=$(cat /var/tmp/.lab_full); N=$(' + MEM + '); '
         '[ -n "$B" ] && [ -n "$F" ] && [ "$((N - B))" -lt "$(( (F - B) / 2 ))" ]')
b.nt('작은 값 2만 개를 해시 버킷 200개로 옮기기',
     NOTE + '\n\n사용자별 요금 등급이 문자열 키 `rate:0` ~ `rate:19999` 로 2만 개 있습니다(값은 0~999). 키가 너무 많아 메모리를 줄이려 합니다.\n\n'
     '1. 모두 해시 `rateb:<id 를 100 으로 나눈 몫>` 의 필드 `<id 를 100 으로 나눈 나머지>` 로 옮기세요(예: `rate:12345` → `HSET rateb:123 45 값`). 원래 `rate:*` 키는 모두 지웁니다. 다 하면 키는 200개입니다.\n'
     '2. `INFO memory` 의 `used_memory` 가 줄었는지 확인하세요(데이터 몫이 절반 아래로 줄어야 합니다).\n'
     '3. `/srv/lab/id.txt` 의 id 값을 새 구조에서 읽어 `/srv/lab/val.txt` 에 적으세요.',
     "`seq 0 19999 | sed 's/^/GET rate:/'` 로 명령 2만 줄을 만들어 `redis-cli` 에 표준 입력으로 넣으면 값이 id 순서대로 한 줄씩 나옵니다. 줄 번호에서 1 을 뺀 것이 id 이니, awk 의 `NR` 로 `HSET` 명령을 만들어 다시 넣으세요. `OBJECT ENCODING rateb:0` 이 무엇인지도 보세요.",
     "redis-cli INFO memory | grep '^used_memory:'\n"
     'seq 0 19999 > /tmp/ids\n'
     "awk '{print \"GET rate:\" $1}' /tmp/ids | redis-cli > /tmp/vals\n"
     "paste -d' ' /tmp/ids /tmp/vals | awk '{printf \"HSET rateb:%d %d %s\\n\", int($1 / 100), $1 % 100, $2}' | redis-cli >/dev/null\n"
     "awk '{print \"DEL rate:\" $1}' /tmp/ids | redis-cli >/dev/null\n"
     "redis-cli DBSIZE; redis-cli OBJECT ENCODING rateb:0; redis-cli INFO memory | grep '^used_memory:'\n"
     'I=$(cat /srv/lab/id.txt); redis-cli HGET rateb:$((I / 100)) $((I % 100)) > /srv/lab/val.txt\ncat /srv/lab/val.txt\n\n'
     '# 버킷 하나가 hash-max-ziplist-entries(이 서버 512)를 넘으면 일반 해시로 바뀌어 이득이 사라진다. 만료는 버킷 단위로만 걸 수 있다',
     setup(PY2, before=MEM + ' > /var/tmp/.lab_base\n', after=MEM + ' > /var/tmp/.lab_full\n'),
     [chk('해시 버킷 200개에 2만 개 값이 그대로 옮겨졌고 원래 키는 없다', CHK2A),
      chk('데이터가 쓰는 메모리가 절반 아래로 줄었다', CHK2B),
      chk('새 구조에서 읽은 값을 적었다', SAME.format(a='.lab_val', f='/srv/lab/val.txt'))])

# ---- 실습 3: 시간 버킷 카운터
PY3 = r'''
import random, time
pages = ['/home', '/cart', '/search', '/item', '/help']
base = 1798761600 + 3600 * random.randint(0, 400)
ev = sorted((base + random.randint(0, 6 * 3600 - 1), random.choice(pages)) for _ in range(1500))
open('/srv/lab/views.log', 'w').write(''.join('%d %s\n' % e for e in ev))
cnt = {}
for t, p in ev:
    k = time.strftime('%Y%m%d%H', time.gmtime(t))
    cnt.setdefault(k, {}).setdefault(p, 0); cnt[k][p] += 1
keys = sorted(cnt)
open('/var/tmp/.lab_cnt', 'w').write(''.join('%s %s %d\n' % (k, p, cnt[k][p]) for k in keys for p in sorted(cnt[k])))
pg = random.choice(pages); a = random.randint(0, 2); z = random.randint(a + 2, 5)
open('/srv/lab/task.txt', 'w').write('page=%s from=%s to=%s\n' % (pg, keys[a], keys[z]))
open('/var/tmp/.lab_sum', 'w').write(str(sum(cnt[k].get(pg, 0) for k in keys[a:z + 1])))
'''
CHK3A = ('[ -s /var/tmp/.lab_cnt ] && redis-cli --scan --pattern "pv:*" | sort > /tmp/.pk && [ "$(wc -l < /tmp/.pk)" = "$(cut -d" " -f1 /var/tmp/.lab_cnt | sort -u | wc -l)" ] && '
         'while read -r k p n; do [ "$(redis-cli HGET pv:$k $p)" = "$n" ] || exit 1; done < /var/tmp/.lab_cnt && '
         '[ "$(for k in $(cat /tmp/.pk); do redis-cli HLEN $k; done | awk \'{s += $1} END {print s + 0}\')" = "$(wc -l < /var/tmp/.lab_cnt)" ]')
CHK3B = 'for k in $(redis-cli --scan --pattern "pv:*"); do t=$(redis-cli TTL $k); [ "$t" -gt 160000 ] && [ "$t" -le 172800 ] || exit 1; done; [ -n "$(redis-cli --scan --pattern "pv:*")" ]'
b.nt('시간대별 조회수를 시간 버킷 키에 세기',
     NOTE + '\n\n`/srv/lab/views.log` 에 페이지 조회가 `유닉스초 페이지` 로 1,500줄 있습니다(6시간 남짓).\n\n'
     '1. 시간(UTC)마다 해시 하나 `pv:<YYYYMMDDHH>` 를 두고, 필드 = 페이지, 값 = 그 시간의 조회 수가 되게 세세요(예: `pv:2027010309` 의 `/cart`).\n'
     '2. 모든 `pv:*` 키는 **이틀(172800초) 뒤** 저절로 사라지게 하세요.\n'
     '3. `/srv/lab/task.txt` 의 페이지가 `from` 시간부터 `to` 시간까지(둘 다 포함) 받은 조회 수 합을 Redis 에서 읽어 `/srv/lab/sum.txt` 에 적으세요.',
     '시각을 `date -u -d @초 +%Y%m%d%H` 나 awk 의 `strftime("%Y%m%d%H", 초, 1)` 로 바꿔 `HINCRBY` 명령을 만드세요. '
     '실제 서비스라면 조회가 올 때마다 `HINCRBY` 와 `EXPIRE` 를 함께 보냅니다. 합은 시간 키를 하나씩 `HGET` 해서 더합니다.',
     "awk '{printf \"HINCRBY pv:%s %s 1\\n\", strftime(\"%Y%m%d%H\", $1, 1), $2}' /srv/lab/views.log | redis-cli >/dev/null\n"
     'for k in $(redis-cli --scan --pattern "pv:*"); do redis-cli EXPIRE $k 172800 >/dev/null; done\n'
     'eval $(tr " " "\\n" < /srv/lab/task.txt | sed "s/^/T_/")    # T_page, T_from, T_to\n'
     'for k in $(redis-cli --scan --pattern "pv:*" | sort); do h=${k#pv:}; [ "$h" -ge "$T_from" ] && [ "$h" -le "$T_to" ] && redis-cli HGET $k $T_page; done | awk \'{s += $1} END {print s + 0}\' > /srv/lab/sum.txt\n'
     'cat /srv/lab/sum.txt\n\n'
     '# 키 이름에 시간을 넣으면 오래된 통계를 EXPIRE 로 키째 버릴 수 있고, 한 키가 끝없이 커지지 않는다',
     setup(PY3),
     [chk('시간별 해시의 페이지별 조회 수가 맞다', CHK3A),
      chk('pv:* 키마다 이틀짜리 만료가 걸렸다', CHK3B),
      chk('기간 합을 맞게 적었다', SAME.format(a='.lab_sum', f='/srv/lab/sum.txt'))])

# ---- 실습 4: 어긋난 보조 인덱스 고치기
PY4 = r'''
import random
cats = ['book', 'food', 'toy', 'tool']
ids = random.sample(range(1, 2000), 260)
prod = {i: [random.randint(10, 900) * 100, random.choice(cats)] for i in ids}
idx = {i: list(v) for i, v in prod.items()}
gone = random.sample(ids, 15)
for i in gone:
    del prod[i]                                   # 지웠는데 인덱스에는 남음
alive = [i for i in ids if i in prod]
for i in random.sample(alive, 20):
    prod[i][0] += random.randint(1, 50) * 100     # 가격만 바뀜
for i in random.sample(alive, 12):
    prod[i][1] = random.choice([c for c in cats if c != prod[i][1]])   # 분류만 바뀜
new = random.sample([i for i in range(2000, 2600)], 10)
for i in new:
    prod[i] = [random.randint(10, 900) * 100, random.choice(cats)]     # 인덱스에 빠짐
for i, (p, c) in prod.items():
    print('HSET product:%d price %d cat %s' % (i, p, c))
for i, (p, c) in idx.items():
    print('ZADD idx:price %d %d' % (p, i)); print('SADD idx:cat:%s %d' % (c, i))
for k in range(1, 6):
    print('SET session:%d x' % k)
open('/var/tmp/.lab_price', 'w').write('\n'.join('%d %d' % (i, prod[i][0]) for i in sorted(prod)))
for c in cats:
    open('/var/tmp/.lab_cat_' + c, 'w').write('\n'.join(str(i) for i in sorted(i for i in prod if prod[i][1] == c)))
'''
CHK4A = ('[ "$(redis-cli --raw ZRANGE idx:price 0 -1 WITHSCORES | paste -d" " - - | sort -n)" = "$(cat /var/tmp/.lab_price)" ]')
CHK4B = ('for c in book food toy tool; do [ "$(redis-cli --raw SMEMBERS idx:cat:$c | sort -n)" = "$(cat /var/tmp/.lab_cat_$c)" ] || exit 1; done; '
         '[ "$(redis-cli --scan --pattern "idx:cat:*" | wc -l)" = 4 ] && [ "$(redis-cli --scan --pattern "session:*" | wc -l)" = 5 ]')
CHK4C = '! redis-cli INFO commandstats | grep -q "^cmdstat_keys:"'
b.nt('원본과 어긋난 보조 인덱스를 SCAN 으로 다시 맞추기',
     NOTE + '\n\n상품은 해시 `product:<id>`(필드 `price`, `cat`)에 있고, 보조 인덱스가 둘 있습니다: 가격순 정렬 집합 `idx:price`(점수 = 가격, 멤버 = id), 분류별 집합 `idx:cat:<분류>`(분류는 book·food·toy·tool).\n\n'
     '앱 버그로 인덱스가 원본과 어긋났습니다: 지운 상품이 인덱스에 남았고, 바뀐 가격·분류가 반영되지 않았고, 새 상품이 빠졌습니다.\n'
     '- 인덱스 두 종류가 지금 있는 `product:*` 해시와 **정확히** 맞게 고치세요.\n'
     '- 운영 중이라 `KEYS` 는 쓰지 마세요(`SCAN` 으로 훑기). 다른 키(`session:*`)는 건드리지 마세요.',
     '`redis-cli --scan --pattern \'product:*\'` 는 SCAN 커서를 끝까지 돌려 줍니다. 인덱스를 처음부터 다시 만드는 것이 가장 확실합니다(새 키에 만들고 `RENAME` 으로 바꿔 끼우면 비는 순간도 없습니다).',
     'for k in $(redis-cli --scan --pattern "product:*"); do\n'
     '  set -- $(redis-cli --raw HMGET $k price cat); id=${k#product:}\n'
     '  echo "ZADD tmp:price $1 $id"; echo "SADD tmp:cat:$2 $id"\n'
     'done | redis-cli >/dev/null\n'
     'redis-cli RENAME tmp:price idx:price\n'
     'for c in book food toy tool; do redis-cli EXISTS tmp:cat:$c | grep -q 1 && redis-cli RENAME tmp:cat:$c idx:cat:$c || redis-cli DEL idx:cat:$c; done\n'
     'redis-cli ZCARD idx:price\n\n'
     '# 앞으로는 상품을 바꿀 때 해시와 인덱스를 MULTI/EXEC(또는 Lua)로 함께 바꿔야 다시 어긋나지 않는다. SCAN 은 같은 키를 두 번 줄 수 있지만 ZADD·SADD 는 여러 번 해도 같다',
     setup(PY4),
     [chk('가격 인덱스가 상품 해시와 정확히 맞다', CHK4A),
      chk('분류 인덱스가 정확히 맞고 다른 키는 그대로다', CHK4B),
      chk('KEYS 를 쓰지 않았다', CHK4C)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''head -3 /srv/lab/results.txt

# 점수를 10^10 배로 키우고, 빈 아랫자리에 "먼저 풀수록 큰 수"(9999999999 - 시각)를 더해 점수 하나로 만든다
awk '{printf "ZADD board %.0f %s\\n", $2 * 10000000000 + (9999999999 - $3), $1}' /srv/lab/results.txt | redis-cli > /dev/null
redis-cli ZREVRANGE board 0 4

# ZREVRANK 는 0 부터 센다. 68 이 나오면 69 등이다
cat /srv/lab/me.txt
redis-cli ZREVRANK board u306
echo 69 > /srv/lab/rank.txt

# 합성 점수는 5×10^11 정도라 2^53 안이다. 화면에 원래 점수를 보일 때는 점수 / 10^10 의 정수 부분을 쓴다''',
    6: EX + '''redis-cli INFO memory | grep '^used_memory:'

# 2만 번 따로 부르면 느리니, 명령을 줄로 만들어 redis-cli 에 한꺼번에 흘려 넣는다. 먼저 값을 모두 읽는다
seq 0 19999 | sed 's/^/GET rate:/' | redis-cli > /tmp/vals

# 줄 번호 - 1 이 id 다. 100 으로 나눈 몫이 키, 나머지가 필드가 된다
awk '{id = NR - 1; printf "HSET rateb:%d %d %s\\n", id / 100, id % 100, $1}' /tmp/vals | redis-cli > /dev/null
redis-cli HGET rateb:123 45; redis-cli GET rate:12345

# 두 값이 같으면 원래 키를 지운다
seq 0 19999 | sed 's/^/DEL rate:/' | redis-cli > /dev/null
redis-cli DBSIZE
redis-cli INFO memory | grep '^used_memory:'

# id 의 앞자리(100 으로 나눈 몫)가 키, 끝 두 자리(나머지)가 필드다. 13301 이면 rateb:133 의 1 이다
cat /srv/lab/id.txt
redis-cli HGET rateb:133 1 > /srv/lab/val.txt

# 버킷 하나가 hash-max-ziplist-entries(이 서버 512)를 넘으면 일반 해시로 바뀌어 이득이 사라진다. 만료는 버킷 단위로만 걸 수 있다''',
    7: EX + '''head -3 /srv/lab/views.log

# 줄마다 "HINCRBY pv:시간 페이지 1" 명령을 만들어 흘려 넣는다. strftime 의 마지막 1 은 UTC 라는 뜻이다
awk '{print "HINCRBY pv:" strftime("%Y%m%d%H", $1, 1), $2, 1}' /srv/lab/views.log | redis-cli > /dev/null
redis-cli --scan --pattern 'pv:*' | sort

# 키마다 이틀 뒤 사라지게 한다
for k in $(redis-cli --scan --pattern 'pv:*'); do redis-cli EXPIRE $k 172800; done

# from 부터 to 까지의 시간을 적어 그 페이지의 수를 읽고 더한다
cat /srv/lab/task.txt
for h in 2027011220 2027011221 2027011222; do redis-cli HGET pv:$h /item; done | awk '{s += $1} END {print s}' > /srv/lab/sum.txt
cat /srv/lab/sum.txt

# 키 이름에 시간을 넣으면 오래된 통계를 EXPIRE 로 키째 버릴 수 있고, 한 키가 끝없이 커지지 않는다''',
    8: '''# 인덱스는 원본에서 언제든 다시 만들 수 있다. 어긋난 것을 찾아다니지 말고 비운 뒤 다시 채운다
redis-cli DEL idx:price idx:cat:book idx:cat:food idx:cat:toy idx:cat:tool

for id in $(redis-cli --scan --pattern 'product:*' | cut -d: -f2); do
  redis-cli ZADD idx:price $(redis-cli HGET product:$id price) $id
  redis-cli SADD idx:cat:$(redis-cli HGET product:$id cat) $id
done > /dev/null

# 원본 수와 인덱스 수가 같은지 본다
redis-cli --scan --pattern 'product:*' | wc -l
redis-cli ZCARD idx:price

# 비운 뒤 다 채울 때까지는 검색 결과가 모자란다. 멈출 수 없는 서비스라면 임시 키(tmp:price)에 채운 뒤 RENAME 으로 한 번에 바꾼다
# 앞으로는 상품을 바꿀 때 해시와 인덱스를 MULTI/EXEC(또는 Lua)로 함께 바꿔야 다시 어긋나지 않는다''',
})

if __name__ == '__main__':
    preview(b)
