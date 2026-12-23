import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q, COMMON
# 세트 1729: NoSQL·시계열 단원 195(실시간 데이터 처리) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1699·1709·1728 과 Redis Stream 운영 세트(964·1040·1208: 소비자 그룹·pending·되돌리기)를 피해
#   Stream 에서 꺼내 TimescaleDB 에 묶음으로 넣는 적재 파이프라인, 분 단위 정렬 집합으로 "최근 5분 인기" 구하기,
#   체크포인트 표로 새 행만 집계하는 증분 처리, 이벤트 시각으로 움직이는 워터마크로 창 닫기.
#   1699 실습 3 은 받은 시각(처리 시각)으로 늦음을 가렸다. 여기 실습 4 는 도착 순서와 "지금까지 본 가장 큰 이벤트 시각" 으로 워터마크를 만든다.
# 샌드박스 linux-nosql: Redis 6.0(기본 이미지) + TimescaleDB. Redis 는 1720 과 같은 방식(PID 파일)으로 띄운다. MongoDB 는 띄우지 않는다.
# 실제로 확인한 것: redis-cli --raw XREADGROUP 은 스트림 이름 한 줄 뒤에 항목마다 id·필드·값을 한 줄씩 찍고, 더 없으면 빈 줄 하나를 찍는다.
#   XINFO GROUPS 의 6.0 출력에는 lag 가 없다(7.0 부터). 실습 1 은 한 행 INSERT 수를 세려고 pg_stat_statements 를 함께 올린다(1724 와 같음).

DOCS = [{"title": "Redis 문서: Streams", "url": "https://redis.io/docs/latest/develop/data-types/streams/"},
        {"title": "Redis 문서: ZUNIONSTORE", "url": "https://redis.io/docs/latest/commands/zunionstore/"},
        {"title": "Apache Flink 문서: Timely Stream Processing (이벤트 시간·워터마크)", "url": "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/"},
        {"title": "PostgreSQL 문서: INSERT ... ON CONFLICT", "url": "https://www.postgresql.org/docs/17/sql-insert.html"}]
RNOTE = '이 터미널에는 Redis 6.0 이 `localhost:6379` 에 떠 있습니다(`redis-cli` 로 접속, 저장 꺼짐).'

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def wrap(s):
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


b = SetBuilder(1729, '실시간 처리 4: Stream 에서 묶어 적재, 최근 5분 인기, 체크포인트 증분 집계, 워터마크로 창 닫기',
               '실시간 파이프라인의 뼈대를 직접 만듭니다. Redis Stream 의 이벤트를 소비자 그룹으로 500개씩 꺼내 TimescaleDB 에 한 번에 넣고 확인(XACK)하고, '
               '분마다 정렬 집합을 두어 "최근 5분 인기 상품" 을 합치고, 체크포인트로 새로 들어온 행만 요약에 더하고, 이벤트 시각으로 움직이는 워터마크로 창을 닫으며 너무 늦은 이벤트를 가립니다.',
               'linux-nosql', 'NoSQL·시계열', 195, 37, '🌊', DOCS, 1729)
b.use_case = '메시지 스트림을 DB 로 옮기는 적재 작업, 실시간 인기 순위, 매분 도는 증분 집계, 늦게 온 이벤트 처리 규칙을 직접 만들고 설명할 수 있어요.'

b.choice('언제 XACK 하나',
         'Stream 소비자가 메시지를 꺼내 DB 에 넣습니다. **DB 에 넣기 전에** XACK 하도록 짰다면 어떤 일이 생길 수 있나?',
         'XACK 한 메시지는 pending 목록에서 빠집니다. 넣기 전에 작업자가 죽으면?',
         ['작업자가 죽으면 그 메시지가 DB 에 없는 채 사라진다', '같은 메시지가 DB 에 늘 두 번씩 들어가게 된다', 'XACK 를 먼저 하면 다른 작업자가 새 메시지를 못 꺼낸다', 'DB 가 느려지면 Stream 쓰기가 자동으로 멈춘다'], 0,
         '먼저 XACK 하면 처리 전에 죽은 메시지는 pending 에도 없어 아무도 다시 처리하지 않습니다(최대 한 번). DB 커밋 뒤에 XACK 하면 커밋과 XACK 사이에 죽었을 때 다시 처리되어 중복이 생길 수 있으므로(최소 한 번), '
         '이벤트 id 에 고유 제약을 두고 `ON CONFLICT DO NOTHING` 으로 넣어 중복을 견디게 합니다.')
b.choice('체크포인트를 저장하는 곳',
         '1분마다 "지난번 이후 새 행" 만 요약 테이블에 더하는 작업이 있습니다. 마지막으로 처리한 id(체크포인트)를 어디에, 어떻게 저장해야 하나?',
         '요약에 더한 뒤 체크포인트를 저장하기 직전에 죽으면 어떻게 될까요?',
         ['요약을 더하는 것과 같은 트랜잭션에서 DB 에 저장', '작업자의 메모리 변수에만 두고 재시작 때 0 부터', '요약을 더한 다음 작업자 서버의 파일에 따로 써 둔다', '요약보다 먼저 저장해야 빠진 행이 생기지 않는다'], 0,
         '요약 갱신과 체크포인트 갱신이 한 트랜잭션이면 둘 다 되거나 둘 다 안 되어, 다시 돌려도 같은 행을 두 번 더하지 않습니다. 따로 저장하면 그 사이에 죽었을 때 두 번 더하거나(파일이 늦음) 빠뜨립니다(먼저 저장). '
         '또 id 순서로 자를 때는 아직 커밋되지 않은 작은 id 가 나중에 보일 수 있다는 점(시퀀스는 커밋 순서가 아님)을 염두에 두고, 조금 뒤의 id 까지만 처리하는 식으로 여유를 둡니다.')
b.choice('허용 지연을 늘리면',
         '이벤트 시각 기준 1분 창을 "지금까지 본 가장 늦은 이벤트 시각 − 허용 지연" (워터마크)이 창 끝을 넘을 때 닫습니다. 허용 지연을 30초에서 5분으로 늘리면?',
         '창이 닫히는 시점과 버려지는 이벤트 수가 함께 움직입니다.',
         ['결과가 더 늦게 나오지만 버리는 늦은 이벤트가 준다', '결과가 더 빨리 나오고 늦은 이벤트도 덜 버리게 된다', '창 크기가 5분으로 바뀌어 결과가 다섯 배 커진다', '늦은 이벤트가 다음 창으로 옮겨 가서 그 창과 함께 센다'], 0,
         '워터마크가 늦게 움직이니 창이 늦게 닫혀 결과가 늦게 나오고, 그만큼 늦게 온 이벤트도 창 안에 들어옵니다. 지연과 정확도의 맞바꿈입니다. '
         '창 크기는 그대로이고, 닫힌 뒤 온 이벤트는 버리거나 따로(사이드 출력) 보정합니다. 다음 창으로 옮겨 세면 시각이 틀립니다.')
b.fill('소비자 그룹으로 500개씩 꺼내기',
       '스트림 `ingest` 의 소비자 그룹 `loader` 에서 작업자 `w1` 이 아직 아무에게도 주지 않은 새 메시지를 최대 500개 꺼냅니다. 빈칸을 채우세요.',
       '그룹으로 읽는 명령과, "새 메시지만" 을 뜻하는 특수 id 입니다.',
       "redis-cli {0} GROUP loader w1 COUNT 500 STREAMS ingest '{1}'",
       ['XREADGROUP', '>', 'XREAD', '$', 'XRANGE', '0'], [0, 1],
       '`XREADGROUP GROUP 그룹 작업자 COUNT n STREAMS 키 >` 는 그룹에 아직 전달되지 않은 메시지를 꺼내 이 작업자의 pending 에 올립니다. `>` 대신 `0` 을 주면 내 pending(이미 받았지만 XACK 안 한 것)을 다시 읽습니다. '
       '`XREAD ... $` 는 그룹 없이 "지금 이후" 새 메시지를 기다리는 것이고, `XRANGE` 는 범위를 읽기만 합니다.')

# ---- 실습 1: Stream → TimescaleDB 일괄 적재
SQL1 = r'''CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, value double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
'''
PY1 = r'''
import random, time
base = 1799625600   # 2027-01-11 00:00 UTC
tot = 0; n = 3000
out = []
for i in range(n):
    t = base + i
    v = round(random.uniform(0, 100), 2); tot += round(v * 100)
    out.append('XADD ingest * ts %s device dev-%d value %.2f' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t)), random.randint(1, 8), v))
print('\n'.join(out))
print('XGROUP CREATE ingest loader 0')
open('/var/tmp/.lab_sum', 'w').write('%d %d.%02d' % (n, tot // 100, tot % 100))
'''
SETUP1 = wrap(COMMON + REDIS +
              "tsdb-lab-start \"shared_preload_libraries = 'timescaledb,pg_stat_statements'\" >/dev/null\n"
              "psql -qAt -c \"ALTER DATABASE lab SET timezone = 'UTC'\" -c 'CREATE EXTENSION pg_stat_statements' >/dev/null\n"
              + put('/var/tmp/.s.sql', SQL1) + '\npsql -q -v ON_ERROR_STOP=1 -f /var/tmp/.s.sql >/dev/null; rm -f /var/tmp/.s.sql\n'
              + put('/var/tmp/.s.py', PY1) + '\npython3 /var/tmp/.s.py | redis-cli >/dev/null; rm -f /var/tmp/.s.py\n'
              + "redis-cli --raw XREVRANGE ingest + - COUNT 1 | head -1 > /var/tmp/.lab_last\n"
              + "psql -qAt -c 'SELECT pg_stat_statements_reset()' >/dev/null\n")
CHK1A = '[ -s /var/tmp/.lab_sum ] && [ "$(' + q("SELECT count(*) || ' ' || sum(value::numeric) FROM readings") + ')" = "$(cat /var/tmp/.lab_sum)" ]'
CHK1B = ('[ "$(redis-cli XPENDING ingest loader | head -1)" = 0 ] && '
         '[ "$(redis-cli --raw XINFO GROUPS ingest | awk \'p {print; exit} $0 == "last-delivered-id" {p = 1}\')" = "$(cat /var/tmp/.lab_last)" ]')
PSS1 = q("SELECT coalesce(sum(calls), 0) FROM pg_stat_statements WHERE query ILIKE 'insert into readings%' AND rows = calls")
b.nt('Stream 에서 500개씩 꺼내 한 번에 넣고 확인하기',
     RNOTE + ' ' + TS_NOTE + '\n\n수집기가 Redis 스트림 `ingest` 에 측정값 3,000개를 넣었습니다(필드 `ts`(ISO 시각), `device`, `value`). 소비자 그룹 `loader` 가 처음부터 읽도록 만들어져 있습니다.\n\n'
     '적재 작업자가 되어 하이퍼테이블 `readings(ts, device, value)` 로 옮기세요.\n'
     '- 그룹 `loader` 로 **500개씩** 꺼내(작업자 이름은 아무거나), 그 묶음을 DB 에 **한 번에**(COPY 나 여러 행 INSERT) 넣고, 넣은 뒤에 그 메시지들을 XACK 하세요. 더 꺼낼 것이 없을 때까지 되풀이합니다.\n'
     '- 끝나면 3,000행이 한 번씩만 들어가 있고, 그룹의 pending 은 0 이어야 합니다. 한 행짜리 INSERT 는 100번을 넘으면 안 됩니다.',
     '`redis-cli --raw XREADGROUP ...` 는 첫 줄에 스트림 이름, 그 뒤 항목마다 `id, ts, 값, device, 값, value, 값` 7줄을 찍고, 더 없으면 빈 줄 하나를 찍습니다. '
     '`tail -n +2 | paste -d" " - - - - - - -` 로 항목을 한 줄씩 만든 뒤 awk 로 CSV 를 만들어 `psql -c "\\copy readings FROM STDIN WITH (FORMAT csv)"` 에 넣고, id 들은 `XACK ingest loader id...` 로 확인합니다.',
     'while :; do\n'
     "  redis-cli --raw XREADGROUP GROUP loader w1 COUNT 500 STREAMS ingest '>' > /tmp/batch\n"
     '  [ "$(wc -l < /tmp/batch)" -gt 1 ] || break\n'
     "  tail -n +2 /tmp/batch | paste -d' ' - - - - - - - > /tmp/rows      # id ts T device D value V\n"
     "  awk '{print $3 \",\" $5 \",\" $7}' /tmp/rows | psql -q -v ON_ERROR_STOP=1 -c \"\\copy readings FROM STDIN WITH (FORMAT csv)\" || break\n"
     "  redis-cli XACK ingest loader $(awk '{print $1}' /tmp/rows) >/dev/null\n"
     'done\n'
     "psql -c 'SELECT count(*) FROM readings'; redis-cli XPENDING ingest loader\n\n"
     '# DB 에 넣은 뒤에 XACK 한다(최소 한 번). 넣고 XACK 하기 전에 죽으면 다시 처리되므로 실제로는 이벤트 id 고유 키로 중복을 막는다',
     SETUP1,
     [chk('3,000행이 한 번씩 그대로 들어갔다', CHK1A),
      chk('그룹이 끝까지 읽었고 pending 이 0 이다', CHK1B),
      chk('묶음으로 넣었다(한 행 INSERT 100번 이하)', f'n=$({PSS1}); [ -n "$n" ] && [ "$n" -le 100 ]')])

# ---- 실습 2: 최근 5분 인기 상품
PY2 = r'''
import random
m0 = 29993760 + random.randint(0, 5000)       # 분 번호(유닉스초 / 60)
prods = ['p%02d' % i for i in range(1, 21)]
ev = []
for m in range(m0, m0 + 15):
    hot = random.sample(prods, 3)
    for _ in range(random.randint(150, 250)):
        p = random.choice(hot) if random.random() < 0.4 else random.choice(prods)
        ev.append((m * 60 + random.randint(0, 59), p))
ev.sort()
open('/srv/lab/views.log', 'w').write(''.join('%d %s\n' % e for e in ev))
now = (m0 + 15) * 60 + random.randint(0, 59)
open('/srv/lab/now.txt', 'w').write('%d\n' % now)
cnt = {}
for t, p in ev:
    cnt.setdefault(t // 60, {}).setdefault(p, 0); cnt[t // 60][p] += 1
open('/var/tmp/.lab_min', 'w').write('\n'.join('%d %s %d' % (m, p, c) for m in sorted(cnt) for p, c in sorted(cnt[m].items())))
last = {}
for m in range(m0 + 10, m0 + 15):
    for p, c in cnt[m].items():
        last[p] = last.get(p, 0) + c
order = sorted(last.items(), key=lambda x: (-x[1], [-ord(ch) for ch in x[0]]))
open('/var/tmp/.lab_top', 'w').write('\n'.join('%s %d' % x for x in order))
open('/var/tmp/.lab_top3', 'w').write('\n'.join('%s %d' % x for x in order[:3]))
'''
CHK2A = ('[ -s /var/tmp/.lab_min ] && for m in $(cut -d" " -f1 /var/tmp/.lab_min | sort -u); do redis-cli --raw ZRANGE views:$m 0 -1 WITHSCORES | paste -d" " - - | sort | sed "s/^/$m /"; done > /tmp/.m2; '
         '[ "$(cat /tmp/.m2)" = "$(cat /var/tmp/.lab_min)" ] && [ "$(redis-cli --scan --pattern "views:*" | wc -l)" = 15 ]')
CHK2B = 'for k in $(redis-cli --scan --pattern "views:*"); do t=$(redis-cli TTL $k); [ "$t" -gt 0 ] && [ "$t" -le 900 ] || exit 1; done; [ -n "$(redis-cli --scan --pattern "views:*")" ]'
CHK2C = ('[ "$(redis-cli --raw ZREVRANGE top:5m 0 -1 WITHSCORES | paste -d" " - -)" = "$(cat /var/tmp/.lab_top)" ] && '
         '[ "$(awk \'NF{print $1, $2}\' /srv/lab/top3.txt)" = "$(cat /var/tmp/.lab_top3)" ]')
b.nt('분 단위 정렬 집합으로 최근 5분 인기 상품',
     RNOTE + '\n\n상품 조회 이벤트 15분치가 `/srv/lab/views.log` 에 `유닉스초 상품` 으로 있습니다. 실시간 순위를 위해 **분마다 정렬 집합 하나**를 둡니다.\n\n'
     '1. 이벤트마다 키 `views:<유닉스초를 60 으로 나눈 몫>` 의 그 상품 점수를 1 올리세요. 분 키는 모두 **900초 뒤** 사라지게 합니다.\n'
     '2. `/srv/lab/now.txt` 의 시각을 "지금" 으로 보고, 지금이 속한 분 **바로 앞 5개 분**(지금 분은 빼고)의 키를 합쳐 정렬 집합 `top:5m` 에 저장하세요.\n'
     '3. `top:5m` 의 상위 3개를 `/srv/lab/top3.txt` 에 `상품 조회수` 로 적으세요(`ZREVRANGE` 순서: 점수 높은 순, 같으면 상품 이름 역순).',
     '분 번호는 셸에서 `$((초 / 60))`. 이벤트 한 줄을 `ZINCRBY views:분 1 상품` 한 줄로 바꿔 redis-cli 에 넣으세요. 여러 정렬 집합의 점수를 더해 저장하는 명령은 `ZUNIONSTORE 목적지 키개수 키...` 입니다.',
     "awk '{printf \"ZINCRBY views:%d 1 %s\\n\", int($1 / 60), $2}' /srv/lab/views.log | redis-cli >/dev/null\n"
     'for k in $(redis-cli --scan --pattern "views:*"); do redis-cli EXPIRE $k 900 >/dev/null; done\n'
     'M=$(( $(cat /srv/lab/now.txt) / 60 ))\n'
     'redis-cli ZUNIONSTORE top:5m 5 views:$((M-5)) views:$((M-4)) views:$((M-3)) views:$((M-2)) views:$((M-1))\n'
     "redis-cli --raw ZREVRANGE top:5m 0 2 WITHSCORES | paste -d' ' - - > /srv/lab/top3.txt\ncat /srv/lab/top3.txt\n\n"
     '# 분 키는 900초 뒤 스스로 사라져 메모리가 일정하다. 매분 ZUNIONSTORE 로 최근 5분을 다시 합치면 움직이는 창 순위가 된다',
     wrap(COMMON + REDIS + put('/var/tmp/.s.py', PY2) + '\npython3 /var/tmp/.s.py; rm -f /var/tmp/.s.py\n'),
     [chk('분마다 상품별 조회 수가 맞다', CHK2A),
      chk('분 키마다 900초 만료가 걸렸다', CHK2B),
      chk('최근 5분 합계와 상위 3개가 맞다', CHK2C)])

# ---- 실습 3: 체크포인트로 증분 집계
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE events (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ts timestamptz NOT NULL DEFAULT now(), page text NOT NULL);
INSERT INTO events (page) SELECT (ARRAY['/home', '/cart', '/item', '/search', '/pay'])[1 + floor(random() * 5)::int] FROM generate_series(1, 5000);
CREATE TABLE page_counts (page text PRIMARY KEY, n bigint NOT NULL);
CREATE TABLE checkpoint (name text PRIMARY KEY, last_id bigint NOT NULL);
INSERT INTO checkpoint VALUES ('page_counts', 0);
'''
SAME3 = q("SELECT count(*) FROM (SELECT page, count(*) n FROM events GROUP BY page) a FULL JOIN page_counts p USING (page) WHERE a.n IS DISTINCT FROM p.n")
CP3 = q("SELECT (SELECT last_id FROM checkpoint WHERE name = 'page_counts') = (SELECT max(id) FROM events)")
# 채점: 체크포인트 이하의 옛 행 일부를 지우고(보존 정책 흉내) 새 행을 넣는다. 기대값 = 지금 요약 + 체크포인트 이후 행.
#   전체를 다시 세는 스크립트는 지운 행만큼 모자라 실패한다. 끝나면 지운 행을 되돌려 놓아 다시 채점해도 같다.
CP_SQL = "(SELECT last_id FROM checkpoint WHERE name = 'page_counts')"
PREP3 = ("SET client_min_messages = warning; DROP TABLE IF EXISTS lab_grade_old, lab_grade_exp; "
         f"CREATE TABLE lab_grade_old AS SELECT * FROM events WHERE id <= least(300, {CP_SQL}); "
         "DELETE FROM events WHERE id IN (SELECT id FROM lab_grade_old); "
         "INSERT INTO events (page) SELECT (ARRAY['/home', '/cart', '/new'])[1 + g % 3] FROM generate_series(1, 37) g; "
         "CREATE TABLE lab_grade_exp AS SELECT page, sum(n)::bigint n FROM (SELECT page, n FROM page_counts UNION ALL "
         f"SELECT page, count(*) FROM events WHERE id > {CP_SQL} GROUP BY page) x GROUP BY page")
SAME3B = q("SELECT count(*) FROM lab_grade_exp e FULL JOIN page_counts p USING (page) WHERE e.n IS DISTINCT FROM p.n")
UNDO3 = "INSERT INTO events OVERRIDING SYSTEM VALUE SELECT * FROM lab_grade_old; DROP TABLE lab_grade_old, lab_grade_exp"
RUN3 = (f'psql -q -v ON_ERROR_STOP=1 -c "{PREP3}" >/dev/null || exit 1; '
        'psql -q -v ON_ERROR_STOP=1 -f /srv/lab/incr.sql >/dev/null 2>&1 && psql -q -v ON_ERROR_STOP=1 -f /srv/lab/incr.sql >/dev/null 2>&1 && '
        f'[ "$({SAME3B})" = 0 ] && [ "$({CP3})" = t ]; r=$?; psql -q -c "{UNDO3}" >/dev/null 2>&1; exit $r')
b.nt('새로 들어온 행만 요약에 더하는 스크립트',
     TS_NOTE + '\n\n`events(id, ts, page)` 에 페이지 조회가 계속 쌓이고(id 는 늘어나는 번호), 요약 `page_counts(page, n)` 는 비어 있습니다. 체크포인트 표 `checkpoint(name, last_id)` 에는 `(\'page_counts\', 0)` 이 있습니다.\n\n'
     '매분 돌릴 증분 집계 스크립트 `/srv/lab/incr.sql` 을 만드세요. 한 번 돌 때마다:\n'
     '- 체크포인트 이후(`id > last_id`)의 새 행만 페이지별로 세어 `page_counts` 에 **더하고**(처음 보는 페이지는 새로 넣음),\n'
     '- 체크포인트를 처리한 마지막 id 로 옮깁니다. 둘은 **한 트랜잭션**이어야 합니다.\n\n'
     '만든 뒤 한 번 돌려 지금까지의 5,000행을 반영하세요. 채점은 새 행을 넣고 `psql -f /srv/lab/incr.sql` 을 **두 번** 연달아 돌려, 요약이 "채점 직전 요약 + 새 행" 과 같은지 봅니다(두 번째는 아무것도 더하지 않아야 함). 이미 반영한 옛 events 는 보존 정책으로 언제든 지워질 수 있으니, 전체를 다시 세는 방식은 맞지 않습니다.',
     '한 트랜잭션 안에서 체크포인트를 읽을 때 다른 실행이 같은 행을 동시에 건드리지 못하게 잠그고, 읽은 값은 psql 변수로 받아 다음 문장에 쓰면 편합니다. 처음 보는 페이지와 이미 있는 페이지를 한 문장으로 다루려면 INSERT 의 충돌 처리 절을 보세요. '
     '"지금 max(id)" 를 먼저 정해 두고 그 범위만 처리해야 도중에 들어온 행을 세고도 체크포인트에서 빠뜨리는 일이 없습니다.',
     "cat > /srv/lab/incr.sql <<'EOF'\nBEGIN;\n"
     "SELECT last_id AS from_id FROM checkpoint WHERE name = 'page_counts' FOR UPDATE \\gset\n"
     "SELECT coalesce(max(id), :from_id) AS to_id FROM events \\gset\n"
     "INSERT INTO page_counts SELECT page, count(*) FROM events WHERE id > :from_id AND id <= :to_id GROUP BY page\n"
     "  ON CONFLICT (page) DO UPDATE SET n = page_counts.n + EXCLUDED.n;\n"
     "UPDATE checkpoint SET last_id = :to_id WHERE name = 'page_counts';\nCOMMIT;\nEOF\n"
     'psql -v ON_ERROR_STOP=1 -f /srv/lab/incr.sql\n'
     "psql -c 'SELECT * FROM page_counts ORDER BY page' -c 'SELECT * FROM checkpoint'\n\n"
     '# 요약과 체크포인트가 같은 트랜잭션이라 중간에 죽어도 두 번 더하거나 빠뜨리지 않는다. 동시에 커밋 중인 작은 id 가 늦게 보일 수 있으면 max(id) 대신 조금 앞까지만 처리한다',
     ts_setup(SQL3),
     [chk('지금까지의 행이 요약에 반영됐고 체크포인트가 끝까지 왔다', f'[ -s /srv/lab/incr.sql ] && [ "$({SAME3})" = 0 ] && [ "$({CP3})" = t ]'),
      chk('새 행을 넣고 두 번 돌려도 요약이 정확하다', RUN3)])

# ---- 실습 4: 워터마크로 창 닫기
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE arrivals (seq int PRIMARY KEY, event_ts timestamptz NOT NULL, user_id int);
INSERT INTO arrivals
SELECT row_number() OVER (ORDER BY arr), ev, u FROM (
  SELECT ev, (random() * 500)::int AS u,
         ev + CASE WHEN random() < 0.05 THEN interval '1 second' * (40 + random() * 160) ELSE interval '1 second' * (random() * 8) END AS arr
  FROM (SELECT timestamptz '2027-01-12 10:00+00' + interval '1 second' * (g * 0.5 + random() * 0.5) AS ev FROM generate_series(0, 2399) g) s) x;
'''
ANS4 = ("SELECT to_char(w, 'HH24:MI') || ' ' || count(*) FILTER (WHERE NOT dropped) || ' ' || count(*) FILTER (WHERE dropped) FROM ("
        "SELECT time_bucket('1 minute', event_ts) w, coalesce(max(event_ts) OVER (ORDER BY seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) - interval '30 seconds' "
        ">= time_bucket('1 minute', event_ts) + interval '1 minute', false) dropped FROM arrivals) x "
        "WHERE w >= timestamptz '2027-01-12 10:$M:00+00' AND w < timestamptz '2027-01-12 10:$M:00+00' + interval '10 minutes' GROUP BY w ORDER BY w")
b.nt('워터마크가 지나간 창에 온 이벤트 버리기',
     TS_NOTE + '\n\n`arrivals(seq, event_ts, user_id)` 는 스트림 처리기에 **도착한 순서**(seq)대로 쌓인 클릭 이벤트입니다(`event_ts` 는 클릭한 시각, 가끔 몇 분 늦게 도착).\n\n'
     '처리기는 이벤트 시각으로 1분 창(`[분, 분+1분)`)을 만들고, 워터마크로 창을 닫습니다:\n'
     '- 이벤트 i 가 도착하기 **직전**의 워터마크 = (seq 가 i 보다 작은 이벤트들의 `event_ts` 최댓값) − 30초. 첫 이벤트 앞에는 워터마크가 없습니다.\n'
     '- 그 워터마크가 이벤트 i 의 창 끝(창 시작 + 1분) **이상**이면 창은 이미 닫혔으므로 i 는 버려집니다.\n\n'
     '`/srv/lab/minute.txt` 의 분(`MM`)부터 10개 창(10시 MM분 ~)에 대해 `/srv/lab/windows.txt` 에 `HH:MM 반영된수 버려진수` 를 창 순서대로 적으세요.',
     '"앞 행들까지의 최댓값" 은 창 함수 `max(event_ts) OVER (ORDER BY seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)` 입니다. 첫 행은 NULL 이니 버리지 않는 쪽으로 처리하세요. 창 함수 결과로 다시 묶으려면 서브쿼리로 감쌉니다.',
     'M=$(cat /srv/lab/minute.txt)\n'
     "psql -At -F' ' -c \"SELECT to_char(w, 'HH24:MI'), count(*) FILTER (WHERE NOT late), count(*) FILTER (WHERE late) FROM (\n"
     "  SELECT time_bucket('1 minute', event_ts) AS w,\n"
     "         coalesce(max(event_ts) OVER (ORDER BY seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) - interval '30 seconds' >= time_bucket('1 minute', event_ts) + interval '1 minute', false) AS late\n"
     "  FROM arrivals) x WHERE w >= timestamptz '2027-01-12 10:$M:00+00' AND w < timestamptz '2027-01-12 10:$M:00+00' + interval '10 minutes' GROUP BY w ORDER BY w\" > /srv/lab/windows.txt\n"
     'cat /srv/lab/windows.txt\n\n'
     '# 워터마크는 벽시계가 아니라 "이벤트 시각의 진행" 으로 움직인다. 데이터가 끊기면 워터마크도 멈춰 창이 닫히지 않으므로, 실제 처리기는 쉬는 입력에 시간 기반 진행(idle timeout)을 더한다',
     ts_setup(SQL4, after='printf "%02d\\n" $(( 1 + RANDOM % 8 )) > /srv/lab/minute.txt\n'),
     [chk('10개 창의 반영·버림 수가 맞다', f'M=$(cat /srv/lab/minute.txt); E=$({q(ANS4)}); [ -n "$E" ] && [ "$(awk \'NF{{print $1, $2, $3}}\' /srv/lab/windows.txt)" = "$E" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# 줄마다 "ZINCRBY views:분 1 상품" 명령을 만들어 흘려 넣는다
awk '{printf "ZINCRBY views:%d 1 %s\\n", $1 / 60, $2}' /srv/lab/views.log | redis-cli > /dev/null
for k in $(redis-cli --scan --pattern 'views:*'); do redis-cli EXPIRE $k 900; done

# 지금이 속한 분을 구하고, 바로 앞 5개 분을 합친다
cat /srv/lab/now.txt
echo $((1799818699 / 60))
redis-cli ZUNIONSTORE top:5m 5 views:29996973 views:29996974 views:29996975 views:29996976 views:29996977

redis-cli ZREVRANGE top:5m 0 2 WITHSCORES | paste -d' ' - - > /srv/lab/top3.txt
cat /srv/lab/top3.txt

# 분 키는 900초 뒤 스스로 사라져 메모리가 일정하다. 매분 ZUNIONSTORE 로 최근 5분을 다시 합치면 움직이는 창 순위가 된다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/load.sh', runs=['bash /srv/lab/load.sh', "psql -c 'SELECT count(*) FROM readings'", 'redis-cli XPENDING ingest loader'], desc=[('100번을 넘으면 안 됩니다.', '100번을 넘으면 안 됩니다.\n\n두 곳을 모두 채운 뒤 `bash /srv/lab/load.sh` 로 돌립니다. 하나만 채우고 돌려 같은 행이 두 번 들어갔다면 문제를 다시 여세요.')], hint='COPY 는 `psql -c "\\copy 테이블 FROM \'파일\' WITH (FORMAT csv)"` 모양입니다. 처리했다고 알리는 명령은 `XACK 스트림 그룹 id...` 이고 id 를 여러 개 이어 적을 수 있습니다. DB 에 넣기 전에 알리면 안 됩니다.', buttons=["psql -c 'SELECT count(*) FROM readings'", 'redis-cli XPENDING ingest loader'], code=r'''
#!/bin/bash
# 실행: bash /srv/lab/load.sh
# 스트림 ingest 에서 500개씩 꺼내 readings 에 넣는다
from=0      # 0 은 앞서 꺼냈다가 XACK 하지 못한 것, > 는 아직 아무도 꺼내지 않은 것
while true; do
  # 500개를 꺼낸다. 메시지 하나가 일곱 줄(id, ts, 시각, device, 장치, value, 값)로 나온다
  redis-cli --raw XREADGROUP GROUP loader w1 COUNT 500 STREAMS ingest "$from" > /tmp/batch
  if [ "$(wc -l < /tmp/batch)" -lt 7 ]; then                    # 꺼낼 것이 없다
    [ "$from" = 0 ] || break
    from='>'; continue
  fi
  tail -n +2 /tmp/batch | paste -d' ' - - - - - - - > /tmp/rows  # 첫 줄(스트림 이름)을 빼고 메시지마다 한 줄로
  awk '{print $3 "," $5 "," $7}' /tmp/rows > /tmp/rows.csv       # 시각,장치,값
  awk '{print $1}' /tmp/rows > /tmp/ids

  #[ /tmp/rows.csv 를 \copy 한 번으로 readings 에 넣는다. 실패하면 멈추게 끝에 || break 를 붙인다
  #> \copy 는 파일 하나를 한 번에 넣는다. 실패했는데 XACK 하면 그 묶음을 잃으므로 바로 멈춘다
  #| break
  psql -c "\copy readings FROM '/tmp/rows.csv' WITH (FORMAT csv)" || break
  #]
  #[ /tmp/ids 의 메시지를 그룹 loader 에서 처리했다고 알린다(XACK). $(cat /tmp/ids) 로 id 를 모두 넘긴다
  #> DB 에 넣은 뒤에 알려야, 넣기 전에 죽어도 pending 에 남아 다시 처리할 수 있다
  #| break
  redis-cli XACK ingest loader $(cat /tmp/ids)
  #]
done
'''),
    7: dict(file='/srv/lab/incr.sql', runs=['psql -f /srv/lab/incr.sql', "psql -c 'SELECT * FROM page_counts ORDER BY page' -c 'SELECT * FROM checkpoint'"], mark='--', desc=[('`/srv/lab/incr.sql` 을 만드세요.', '`/srv/lab/incr.sql` 을 완성하세요.'), ('만든 뒤 한 번 돌려', '두 곳을 모두 채운 뒤 한 번 돌려'), ('반영하세요. 채점은', '반영하세요(하나만 채우고 돌렸다면 수가 두 번 더해지거나 빠지니 문제를 다시 여세요). 채점은')], hint='처음 보는 page 와 이미 있는 page 를 한 문장으로 다루려면 `INSERT INTO ... SELECT ... ON CONFLICT (page) DO UPDATE SET n = ...` 를 씁니다. 이미 있는 값은 `page_counts.n`, 넣으려던 값은 `EXCLUDED.n` 입니다. 범위는 `:from_id`, `:to_id` 로 좁힙니다.', buttons=["psql -c 'SELECT * FROM page_counts ORDER BY page' -c 'SELECT * FROM checkpoint'"], code=r'''
-- 실행: psql -f /srv/lab/incr.sql
\set ON_ERROR_STOP on
BEGIN;
-- 처리할 범위를 정한다. \gset 은 결과를 변수로 받는다(아래에서 :from_id, :to_id 로 쓴다)
SELECT last_id AS from_id FROM checkpoint WHERE name = 'page_counts' FOR UPDATE \gset
SELECT coalesce(max(id), :from_id) AS to_id FROM events \gset

#[ from_id 보다 크고 to_id 이하인 events 를 page 별로 세어 page_counts 에 넣는다. 이미 있는 page 는 ON CONFLICT 로 n 에 더한다
#> 이미 있는 값은 page_counts.n, 새로 센 값은 EXCLUDED.n 이다
INSERT INTO page_counts
  SELECT page, count(*) FROM events WHERE id > :from_id AND id <= :to_id GROUP BY page
  ON CONFLICT (page) DO UPDATE SET n = page_counts.n + EXCLUDED.n;
#]
#[ 체크포인트의 last_id 를 to_id 로 옮긴다
#> 같은 트랜잭션이라 둘 다 되거나 둘 다 안 된다
UPDATE checkpoint SET last_id = :to_id WHERE name = 'page_counts';
#]
COMMIT;
'''),
    8: dict(file='/srv/lab/windows.sql', runs=["psql -At -F' ' -v mm=$(cat /srv/lab/minute.txt) -f /srv/lab/windows.sql > /srv/lab/windows.txt; cat /srv/lab/windows.txt"], mark='--', run=True, hint='앞 행들까지의 최댓값은 `max(event_ts) OVER (ORDER BY seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)` 입니다. 창 끝은 `win` 에 1분을 더한 시각이고, 워터마크가 창 끝과 같아도 창은 닫힙니다.', code=r'''
-- 실행: psql -At -F' ' -v mm=$(cat /srv/lab/minute.txt) -f /srv/lab/windows.sql > /srv/lab/windows.txt
WITH marked AS (              -- 1) 이벤트마다 자기 창의 시작과, 도착하기 직전의 워터마크
  SELECT seq, time_bucket('1 minute', event_ts) AS win,
    #[ seq 순으로 자기 앞까지(1 PRECEDING) event_ts 의 최댓값을 구해 30초를 뺀다. max() 에 OVER (ORDER BY ... ROWS BETWEEN ... AND ...) 를 붙인다
    #> 자기 자신을 넣으면 안 되므로 창을 1 PRECEDING 에서 끝낸다
    #| NULL::timestamptz
    max(event_ts) OVER (ORDER BY seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) - interval '30 seconds'
    #]
    AS watermark FROM arrivals
), judged AS (                -- 2) 창이 이미 닫혔으면 true (첫 이벤트는 워터마크가 없어 false)
  SELECT win, coalesce(
    #[ 워터마크가 창 끝(win + 1분) 이상인지 견주는 식을 적는다
    #> 창 끝에 닿는 순간 닫히므로 같을 때도 버려진다
    #| false
    watermark >= win + interval '1 minute'
    #]
    , false) AS late FROM marked
)
SELECT to_char(win, 'HH24:MI'), count(*) FILTER (WHERE NOT late), count(*) FILTER (WHERE late)
FROM judged
WHERE win >= timestamptz '2027-01-12 10:00+00' + :mm * interval '1 minute'
  AND win <  timestamptz '2027-01-12 10:00+00' + (:mm + 10) * interval '1 minute'
GROUP BY win ORDER BY win;
'''),
})

if __name__ == '__main__':
    preview(b)
