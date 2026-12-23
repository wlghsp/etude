import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1699: NoSQL·시계열 단원 195(실시간 데이터 처리) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 2026-12-17 동료 피드백 "시계열 DB 로 실시간 데이터 처리" → Jiho "진행". 명세 docs/specs/spec_comm_nosql_sandbox.md.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC). 데이터는 고정 날짜, setseed 난수.
#   실습 4 는 setup 이 배경 수집기(셸 반복문 + psql)를 띄워 0.3초마다 값을 넣는다. PID 는 /run/tslab/gen.pid, 명령줄 확인 후 끈다.
#   수집기는 psql 이 세 번 잇달아 실패하면(다른 문제가 DB 를 새로 띄운 경우) 스스로 끝나고, 길어도 15분 뒤 끝난다.
# 실제로 확인한 것(PG17): 창 함수 RANGE BETWEEN INTERVAL '5 minutes' PRECEDING AND CURRENT ROW 가 timestamptz 순서에 동작한다.
#   트리거 함수의 INSERT ... ON CONFLICT DO UPDATE ... WHERE EXCLUDED.ts > latest.ts 로 늦게 온 옛 값이 최신 값을 덮지 않는다.
# 겹침: 1690·1698 은 저장·집계·운영이다. 여기서는 들어오는 데이터에 움직이는 창, 이상 감지, 늦게 온 데이터, 최신 값 유지를 다룬다.

DOCS = TS_DOCS[1:] + [{"title": "PostgreSQL 문서: Window Functions", "url": "https://www.postgresql.org/docs/17/functions-window.html"},
                      {"title": "PostgreSQL 문서: INSERT ... ON CONFLICT", "url": "https://www.postgresql.org/docs/17/sql-insert.html"},
                      {"title": "Apache Flink 문서: Timely Stream Processing (이벤트 시간·워터마크)", "url": "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/"}]

b = SetBuilder(1699, '실시간 처리 1: 움직이는 창, 이상 감지, 늦게 온 데이터, 최신 값 유지',
               '계속 들어오는 측정값을 그때그때 처리하는 방법을 SQL 로 해 봅니다. 최근 5분 이동 평균으로 경보 시점을 찾고, 직전 구간과 비교해 튀는 값을 잡고, '
               '이벤트 시각과 받은 시각이 다른 늦은 데이터를 가려내고, 값이 들어오는 즉시 기기별 최신 값을 갱신하는 트리거를 만듭니다.',
               'linux-nosql', 'NoSQL·시계열', 195, 30, '⚡', DOCS, 1699)
b.use_case = '모니터링·IoT 데이터에서 경보 조건, 이상값, 늦게 도착한 데이터, 최신 상태 테이블을 SQL 과 트리거로 직접 처리할 수 있어요.'

b.choice('이벤트 시각과 처리 시각',
         '모바일 앱이 비행기 모드였다가 3시간 뒤 쌓인 클릭 이벤트를 한꺼번에 보냈습니다. "시간대별 클릭 수" 를 어느 시각으로 세야 실제 사용 패턴이 나오나?',
         '이벤트가 일어난 때와 서버가 받은 때가 다릅니다.',
         ['이벤트가 일어난 시각(이벤트 시각)', '서버가 이벤트를 받은 시각(처리 시각)', '배치가 집계를 시작한 시각', 'DB 에 행이 커밋된 시각'], 0,
         '사용 패턴은 일이 일어난 시각(event time)으로 세야 맞습니다. 처리 시각(processing time)으로 세면 3시간 뒤에 클릭이 몰린 것처럼 보입니다. '
         '대신 이벤트 시각으로 세면 지난 구간에 늦게 값이 들어오므로, 얼마나 기다릴지(허용 지연, 워터마크)와 늦은 값을 어떻게 반영할지 정해야 합니다.')
b.choice('움직이는 창과 고정 창',
         '"최근 5분 평균 CPU 가 80% 를 넘으면 경보" 를 1분마다 판단합니다. 5분 단위로 딱 자른 구간(00~05, 05~10 ...)의 평균으로 판단할 때의 문제는?',
         '03분부터 08분까지 높았다면, 고정 구간 둘의 평균은 각각 어떻게 될까요?',
         ['경계에 걸친 고부하가 나뉘어 묻힌다', '고정 구간은 평균을 계산할 수 없다', '고정 구간은 늘 경보를 두 번씩 낸다', '고정 구간은 최근 값에 가중치를 더 준다'], 0,
         '고정 창(tumbling window)은 경계에 걸친 사건을 두 구간으로 나눠 평균을 낮춥니다. 움직이는 창(sliding window)은 판단 시점마다 "지금부터 5분 전까지" 를 보므로 놓치지 않습니다. '
         'SQL 에서는 `avg(cpu) OVER (ORDER BY ts RANGE BETWEEN INTERVAL \'5 minutes\' PRECEDING AND CURRENT ROW)` 로 씁니다.')
b.choice('최신 값을 빠르게',
         '기기 1만 대가 초마다 값을 보내고, 대시보드는 "기기별 지금 값" 만 1초마다 봅니다. 원본 하이퍼테이블에서 매번 `DISTINCT ON (device) ... ORDER BY device, ts DESC` 를 돌리면 느립니다. 흔한 해법은?',
         '읽기를 쓰기 때로 옮기면 어떨까요?',
         ['최신 값 테이블을 들어올 때 갱신한다', '원본 테이블의 청크 간격을 1초로 줄인다', '대시보드가 원본 전체를 캐시에 올려 둔다', '최신 값만 남기고 원본은 매번 지운다'], 0,
         '들어오는 순간(트리거나 수집기에서) 기기별 한 행짜리 테이블을 UPSERT 해 두면 대시보드는 1만 행만 읽습니다. 원본은 이력용으로 그대로 둡니다. '
         '늦게 온 옛 값이 새 값을 덮지 않게 시각을 비교해 갱신해야 합니다(실습 4).')
b.fill('이동 평균',
       '센서별로 직전 5분(현재 행 포함) 이동 평균을 구합니다. 빈칸을 채우세요.',
       '창을 나누는 절과, 값이 아니라 시간 범위로 창을 정하는 방식입니다.',
       "SELECT sensor, ts, temp,\n       avg(temp) OVER ({0} sensor ORDER BY ts\n                       {1} BETWEEN INTERVAL '5 minutes' PRECEDING AND CURRENT ROW) AS avg5\nFROM readings;",
       ['PARTITION BY', 'RANGE', 'GROUP BY', 'ROWS', 'ORDER BY', 'GROUPS'], [0, 1],
       '`PARTITION BY sensor` 로 센서마다 따로 창을 만들고, `RANGE BETWEEN INTERVAL \'5 minutes\' PRECEDING AND CURRENT ROW` 로 "현재 시각에서 5분 전까지" 를 창으로 잡습니다. '
       '`ROWS` 는 행 개수로 창을 잡아, 측정이 빠지거나 몰리면 5분이 아니게 됩니다.')

# ---- 실습 1: 이동 평균으로 경보 시점
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, sensor text NOT NULL, temp double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 hour'));
-- 센서 4개, 20초 간격(가끔 빠짐), 3시간. 한 센서만 정해진 시각부터 서서히 오른다
INSERT INTO readings
SELECT t, s, round((20 + random() * 4
        + CASE WHEN s = :'hot' AND t >= timestamptz '2026-12-01 00:00+00' + interval '1 minute' * :start
               THEN least(15, extract(epoch FROM t - (timestamptz '2026-12-01 00:00+00' + interval '1 minute' * :start)) / 60 * 0.8) ELSE 0 END)::numeric, 1)
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-01 02:59:40+00', interval '20 seconds') t,
     unnest(ARRAY['s-1', 's-2', 's-3', 's-4']) s
WHERE random() > 0.05;
'''
ANS1 = ("SELECT sensor || ' ' || to_char(ts, 'HH24:MI:SS') FROM (SELECT sensor, ts, avg(temp) OVER (PARTITION BY sensor ORDER BY ts "
        "RANGE BETWEEN INTERVAL '5 minutes' PRECEDING AND CURRENT ROW) a FROM readings) x WHERE a > 30 ORDER BY ts, sensor LIMIT 1")
b.nt('5분 이동 평균이 처음 넘은 순간 찾기',
     TS_NOTE + '\n\n하이퍼테이블 `readings(ts, sensor, temp)` 에 센서 4개의 온도가 20초 간격(가끔 빠짐)으로 3시간치 있습니다.\n\n'
     '경보 규칙은 "센서별 **직전 5분 이동 평균**(그 측정 시각 포함, 5분 전부터)이 **30 을 넘으면**" 입니다. 이 경보가 **처음** 울리는 센서와 측정 시각을 '
     '`/srv/lab/alert.txt` 에 `센서 HH:MM:SS`(UTC) 한 줄로 적으세요.',
     '창 함수에 `PARTITION BY` 와 시간 범위 `RANGE BETWEEN ...` 을 주세요(빈칸 문제). 창 함수 결과는 WHERE 에 바로 못 쓰니 서브쿼리로 감쌉니다.',
     "psql -At -c \"SELECT sensor || ' ' || to_char(ts, 'HH24:MI:SS') FROM (\n"
     "  SELECT sensor, ts, avg(temp) OVER (PARTITION BY sensor ORDER BY ts RANGE BETWEEN INTERVAL '5 minutes' PRECEDING AND CURRENT ROW) AS a\n"
     "  FROM readings) x WHERE a > 30 ORDER BY ts LIMIT 1\" > /srv/lab/alert.txt\ncat /srv/lab/alert.txt\n\n"
     '# 값 하나가 30 을 넘는 순간이 아니라 평균이 넘는 순간이라, 잠깐 튄 값에는 울리지 않는다',
     ts_setup(SQL1, vars={'hot': '"s-$(( 1 + RANDOM % 4 ))"', 'start': '"$(( 40 + RANDOM % 80 ))"'}),
     [chk('처음 경보가 울리는 센서와 시각이 맞다', f'[ "$(sed "s/[[:space:]]*$//" /srv/lab/alert.txt)" = "$({q(ANS1)})" ]')])

# ---- 실습 2: 직전 구간과 비교해 튀는 값
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE latency (ts timestamptz NOT NULL, api text NOT NULL, ms double precision);
SELECT create_hypertable('latency', by_range('ts', INTERVAL '1 hour'));
INSERT INTO latency
SELECT t, a, round((CASE a WHEN 'search' THEN 120 WHEN 'order' THEN 300 ELSE 60 END) * (0.9 + random() * 0.2))
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-01 01:59:50+00', interval '10 seconds') t,
     unnest(ARRAY['search', 'order', 'login']) a;
-- 튀는 값 몇 개(그중 일부는 같은 API 에 몰림)
UPDATE latency SET ms = ms * (4 + random() * 3)
WHERE (ts, api) IN (SELECT ts, api FROM latency WHERE ts >= timestamptz '2026-12-01 00:30+00' ORDER BY random() LIMIT :k);
'''
ANS2 = ("SELECT api || ' ' || to_char(ts, 'HH24:MI:SS') FROM (SELECT ts, api, ms, avg(ms) OVER w AS m, stddev_samp(ms) OVER w AS sd FROM latency "
        "WINDOW w AS (PARTITION BY api ORDER BY ts RANGE BETWEEN INTERVAL '10 minutes' PRECEDING AND INTERVAL '1 second' PRECEDING)) x "
        "WHERE ts >= timestamptz '2026-12-01 00:10+00' AND ms > m + 3 * sd ORDER BY ts, api")
b.nt('직전 10분보다 크게 튄 응답 시간 잡기',
     TS_NOTE + '\n\n`latency(ts, api, ms)` 에 API 3개의 응답 시간이 10초마다 2시간치 있습니다. 가끔 크게 튀는 값이 섞여 있습니다.\n\n'
     '규칙: 각 측정값을 **같은 API 의 직전 10분**(그 측정 자신은 빼고, 10분 전부터 바로 앞 측정까지)의 평균·표본표준편차와 비교해, '
     '`ms > 평균 + 3 × 표준편차` 면 이상값입니다. 00:10 이후 측정만 판단합니다(그 전은 비교할 이력이 짧음).\n\n'
     '이상값을 `/srv/lab/anomalies.txt` 에 `API HH:MM:SS` 로 시각순(같으면 API 이름순)으로 적으세요.',
     "자기 자신을 빼려면 창의 끝을 `CURRENT ROW` 대신 `INTERVAL '1 second' PRECEDING` 으로 둡니다(10초 간격이라). 표본표준편차는 `stddev_samp`. 같은 창을 두 번 쓰면 `WINDOW w AS (...)` 로 이름을 붙이세요.",
     "psql -At -c \"SELECT api || ' ' || to_char(ts, 'HH24:MI:SS') FROM (\n"
     "  SELECT ts, api, ms, avg(ms) OVER w AS m, stddev_samp(ms) OVER w AS sd FROM latency\n"
     "  WINDOW w AS (PARTITION BY api ORDER BY ts RANGE BETWEEN INTERVAL '10 minutes' PRECEDING AND INTERVAL '1 second' PRECEDING)) x\n"
     "  WHERE ts >= '2026-12-01 00:10+00' AND ms > m + 3 * sd ORDER BY ts, api\" > /srv/lab/anomalies.txt\ncat /srv/lab/anomalies.txt\n\n"
     '# 자기 자신을 창에 넣으면 튄 값이 평균·표준편차를 끌어올려 덜 잡힌다. 튄 값이 몰리면 뒤의 것은 앞의 튄 값 때문에 기준이 높아져 놓칠 수 있다',
     ts_setup(SQL2, vars={'k': '"$(( 6 + RANDOM % 6 ))"'}),
     [chk('이상값을 시각순으로 모두 찾았다', f'[ -n "$({q(ANS2)})" ] && [ "$(sed "s/[[:space:]]*$//;/^$/d" /srv/lab/anomalies.txt)" = "$({q(ANS2)})" ]')])

# ---- 실습 3: 늦게 온 데이터
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE clicks (event_ts timestamptz NOT NULL, received_ts timestamptz NOT NULL, user_id int);
SELECT create_hypertable('clicks', by_range('event_ts', INTERVAL '1 hour'));
INSERT INTO clicks
SELECT e, e + CASE WHEN random() < 0.12 THEN interval '1 second' * (150 + random() * 900) ELSE interval '1 second' * (random() * 20) END, (random() * 300)::int
FROM (SELECT timestamptz '2026-12-01 09:00+00' + interval '1 second' * (random() * 3600) AS e FROM generate_series(1, 3000)) s;
'''
ANS3 = ("SELECT to_char(m, 'HH24:MI') || ' ' || on_time || ' ' || late FROM (SELECT date_trunc('minute', event_ts) m, "
        "count(*) FILTER (WHERE received_ts < date_trunc('minute', event_ts) + interval '3 minutes') on_time, "
        "count(*) FILTER (WHERE received_ts >= date_trunc('minute', event_ts) + interval '3 minutes') late FROM clicks "
        "WHERE event_ts >= timestamptz '$F' AND event_ts < timestamptz '$F' + interval '5 minutes' GROUP BY 1) x ORDER BY m")
b.nt('제때 온 이벤트와 늦게 온 이벤트 가르기',
     TS_NOTE + '\n\n`clicks(event_ts, received_ts, user_id)` 는 클릭 이벤트입니다. `event_ts` 는 앱에서 클릭한 시각, `received_ts` 는 서버가 받은 시각입니다.\n\n'
     '실시간 집계는 1분 구간을 **구간 끝 + 2분**(= 구간 시작 + 3분)까지만 기다렸다가 확정합니다(허용 지연 2분). 그 뒤에 받은 이벤트는 "늦은 이벤트" 로 따로 보정합니다.\n\n'
     '`/srv/lab/from.txt` 시각부터 5개의 1분 구간(이벤트 시각 기준)에 대해 `/srv/lab/late.txt` 에 `HH:MM 제때 늦음` 을 구간 순서대로 적으세요. '
     '"제때" 는 구간 시작 + 3분 **전에** 받은 수, "늦음" 은 그 이후에 받은 수입니다.',
     "`count(*) FILTER (WHERE 조건)` 으로 한 번에 두 수를 셀 수 있습니다. 구간은 `date_trunc('minute', event_ts)` 나 `time_bucket('1 minute', event_ts)`.",
     'F=$(cat /srv/lab/from.txt)\n'
     "psql -At -F' ' -c \"SELECT to_char(m, 'HH24:MI'), count(*) FILTER (WHERE received_ts < m + interval '3 minutes'), count(*) FILTER (WHERE received_ts >= m + interval '3 minutes')\n"
     "  FROM (SELECT time_bucket('1 minute', event_ts) AS m, received_ts FROM clicks WHERE event_ts >= '$F' AND event_ts < timestamptz '$F' + interval '5 minutes') s\n"
     "  GROUP BY m ORDER BY m\" > /srv/lab/late.txt\ncat /srv/lab/late.txt\n\n"
     '# 이벤트 시각으로 묶되 받은 시각으로 제때·늦음을 가른다. 스트림 처리기(Flink 등)의 워터마크와 허용 지연이 같은 개념이다',
     ts_setup(SQL3, after="psql -At -c \"SELECT to_char(timestamptz '2026-12-01 09:00+00' + interval '1 minute' * $(( 5 + RANDOM % 45 )), 'YYYY-MM-DD HH24:MI:00+00')\" > /srv/lab/from.txt\n"),
     [chk('구간별 제때·늦은 수가 맞다', f'F=$(cat /srv/lab/from.txt); [ "$(awk \'NF{{print $1, $2, $3}}\' /srv/lab/late.txt)" = "$({q(ANS3)})" ]')])

# ---- 실습 4: 들어오는 즉시 최신 값 갱신
GEN = r'''#!/bin/sh
# 실습용 수집기: 0.3초마다 기기 하나의 값을 넣는다. 가끔은 몇 분 늦게 온 옛 값을 넣는다.
fails=0; end=$(( $(date +%s) + 900 ))
while [ $(date +%s) -lt $end ]; do
  d=dev-$(( 1 + $(od -An -N1 -tu1 /dev/urandom) % 6 ))
  if [ $(( $(od -An -N1 -tu1 /dev/urandom) % 5 )) = 0 ]; then off="- interval '3 minutes'"; else off=""; fi
  if psql -qAt -c "INSERT INTO readings VALUES (clock_timestamp() $off, '$d', round((random() * 100)::numeric, 1))" >/dev/null 2>&1; then fails=0; else fails=$((fails+1)); [ $fails -ge 3 ] && exit 0; fi
  sleep 0.3
done
'''
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, value double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 hour'));
INSERT INTO readings SELECT clock_timestamp() - interval '1 second' * g, 'dev-' || (1 + g % 6), round((random() * 100)::numeric, 1) FROM generate_series(1, 600) g;
'''
GEN_START = ('mkdir -p /run/tslab\n'
             'if [ -f /run/tslab/gen.pid ]; then p=$(cat /run/tslab/gen.pid); kill -0 "$p" 2>/dev/null && grep -q .lab_gen /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/tslab/gen.pid; fi\n'
             + put('/var/tmp/.lab_gen.sh', GEN) + '\nnohup sh /var/tmp/.lab_gen.sh >/dev/null 2>&1 &\necho $! > /run/tslab/gen.pid\n')
MISMATCH = ("SELECT count(*) FROM (SELECT DISTINCT ON (device) device, ts, value FROM readings ORDER BY device, ts DESC) a "
            "FULL JOIN latest l USING (device) WHERE a.ts IS DISTINCT FROM l.ts OR a.value IS DISTINCT FROM l.value")
PROBE = ("psql -qAt -c \"INSERT INTO readings VALUES (clock_timestamp() + interval '1 hour', 'probe', 42.5)\" >/dev/null && "
         "[ \"$(psql -At -c \"SELECT value FROM latest WHERE device = 'probe'\")\" = 42.5 ] && "
         "psql -qAt -c \"INSERT INTO readings VALUES (clock_timestamp() - interval '1 hour', 'probe', 7)\" >/dev/null && "
         "[ \"$(psql -At -c \"SELECT value FROM latest WHERE device = 'probe'\")\" = 42.5 ]")
IS_TBL = ('[ "$(' + q("SELECT count(*) FROM pg_class WHERE relname = 'latest' AND relkind = 'r'") + ')" = 1 ] && '
          '[ "$(' + q("SELECT count(*) FROM pg_trigger WHERE tgrelid = 'readings'::regclass AND NOT tgisinternal") + ')" -ge 1 ]')
b.nt('들어오는 즉시 기기별 최신 값 갱신하기',
     TS_NOTE + '\n\n하이퍼테이블 `readings(ts, device, value)` 에 수집기가 지금도 0.3초마다 값을 넣고 있습니다(기기 6대). 가끔은 네트워크 탓에 **몇 분 전 값이 늦게** 들어옵니다.\n\n'
     '대시보드용으로 기기마다 한 행만 있는 테이블 `latest(device text PRIMARY KEY, ts timestamptz, value double precision)` 를 만들고, '
     '`readings` 에 행이 들어올 때마다 **자동으로** 갱신되게 하세요. 늦게 온 옛 값이 더 최신 값을 덮으면 안 됩니다. 지금까지 들어온 값으로도 채워 두세요.\n\n'
     '채점은 수집기가 도는 중에 `latest` 가 `readings` 의 기기별 가장 최근(ts 가 가장 큰) 행과 같은지, 그리고 새 값·옛 값을 하나씩 넣어 봅니다.',
     '`readings` 에 `AFTER INSERT ... FOR EACH ROW` 트리거를 걸고, 트리거 함수에서 `INSERT INTO latest ... ON CONFLICT (device) DO UPDATE ... WHERE` 로 시각을 비교하세요. '
     '트리거를 건 다음에 기존 값으로 채우면(이것도 같은 UPSERT) 그 사이 들어온 값도 빠지지 않습니다.',
     "psql <<'SQL'\nCREATE TABLE latest (device text PRIMARY KEY, ts timestamptz NOT NULL, value double precision);\n"
     "CREATE FUNCTION upsert_latest() RETURNS trigger LANGUAGE plpgsql AS $$\nBEGIN\n"
     "  INSERT INTO latest VALUES (NEW.device, NEW.ts, NEW.value)\n"
     "  ON CONFLICT (device) DO UPDATE SET ts = EXCLUDED.ts, value = EXCLUDED.value WHERE EXCLUDED.ts > latest.ts;\n"
     "  RETURN NULL;\nEND $$;\n"
     "CREATE TRIGGER readings_latest AFTER INSERT ON readings FOR EACH ROW EXECUTE FUNCTION upsert_latest();\n"
     "INSERT INTO latest SELECT DISTINCT ON (device) device, ts, value FROM readings ORDER BY device, ts DESC\n"
     "  ON CONFLICT (device) DO UPDATE SET ts = EXCLUDED.ts, value = EXCLUDED.value WHERE EXCLUDED.ts > latest.ts;\nSQL\n"
     'sleep 2; psql -c "SELECT * FROM latest ORDER BY device"\n\n'
     '# 읽기를 쓰기 때로 옮겨 대시보드는 기기 수만큼만 읽는다. WHERE EXCLUDED.ts > latest.ts 가 없으면 늦게 온 옛 값이 최신 값을 덮는다',
     ts_setup(SQL4, after=GEN_START),
     [chk('latest 는 테이블이고 readings 에 트리거가 걸렸다', IS_TBL),
      chk('latest 가 기기별 가장 최근 값과 같다', f'[ "$({q(MISMATCH)} 2>/dev/null)" = 0 ]'),
      chk('새 값은 바로 반영되고 늦게 온 옛 값은 덮지 않는다', PROBE)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: EX + '''cat /srv/lab/from.txt

# 이벤트 시각으로 1분씩 묶고, 받은 시각이 구간 시작 + 3분보다 앞인지 뒤인지로 나눠 센다
psql -At -F' ' -c "
SELECT to_char(m, 'HH24:MI'),
       count(*) FILTER (WHERE received_ts < m + interval '3 minutes'),
       count(*) FILTER (WHERE received_ts >= m + interval '3 minutes')
FROM (SELECT time_bucket('1 minute', event_ts) AS m, received_ts FROM clicks) x
WHERE m >= timestamptz '2026-12-01 09:47:00+00' AND m < timestamptz '2026-12-01 09:47:00+00' + interval '5 minutes'
GROUP BY m ORDER BY m" > /srv/lab/late.txt
cat /srv/lab/late.txt

# 이벤트 시각으로 묶되 받은 시각으로 제때·늦음을 가른다. 스트림 처리기(Flink 등)의 워터마크와 허용 지연이 같은 개념이다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    8: dict(file='/srv/lab/latest.sql', runs=['psql -f /srv/lab/latest.sql', "sleep 2; psql -c 'SELECT * FROM latest ORDER BY device'"], mark='--', run=False, desc=[('지금까지 들어온 값으로도 채워 두세요.', '지금까지 들어온 값으로도 채워 두세요. 다 채운 뒤 `psql -f /srv/lab/latest.sql` 로 돌립니다.')], hint='함수 안은 `INSERT INTO latest VALUES (...) ON CONFLICT (device) DO UPDATE SET ... WHERE 새 시각 > 지금 시각` 모양입니다. 넣으려던 값은 `EXCLUDED.ts`, 지금 값은 `latest.ts` 입니다. 트리거는 `CREATE OR REPLACE TRIGGER 이름 AFTER INSERT ON 테이블 FOR EACH ROW EXECUTE FUNCTION 함수()` 입니다.', end='읽기를 쓰기 때로 옮겨 대시보드는 기기 수만큼만 읽는다. WHERE EXCLUDED.ts > latest.ts 가 없으면 늦게 온 옛 값이 최신 값을 덮는다', code=r'''
-- 실행: psql -f /srv/lab/latest.sql   (고쳐서 다시 돌려도 된다)
CREATE TABLE IF NOT EXISTS latest (device text PRIMARY KEY, ts timestamptz, value double precision);

-- readings 에 한 행이 들어올 때마다 부르는 함수. NEW 가 새로 들어온 행이다
CREATE OR REPLACE FUNCTION upsert_latest() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  #[ NEW 의 device, ts, value 를 latest 에 넣는다. 이미 있는 device 면 새 ts 가 더 늦을 때만 바꾼다(INSERT ... ON CONFLICT)
  #> EXCLUDED 는 넣으려던 값이다. 뒤의 WHERE 가 없으면 늦게 온 옛 값이 최신 값을 덮는다
  INSERT INTO latest VALUES (NEW.device, NEW.ts, NEW.value)
  ON CONFLICT (device) DO UPDATE SET ts = EXCLUDED.ts, value = EXCLUDED.value
  WHERE EXCLUDED.ts > latest.ts;
  #]
  RETURN NULL;
END $$;

#[ readings 에 행이 들어온 뒤(AFTER INSERT) 행마다 upsert_latest() 를 부르는 트리거를 만든다. 다시 돌려도 되게 CREATE OR REPLACE TRIGGER 로 쓴다
#> readings 에 행이 들어온 뒤 행마다 upsert_latest() 를 부른다. OR REPLACE 라서 다시 돌려도 오류가 나지 않는다
CREATE OR REPLACE TRIGGER readings_latest AFTER INSERT ON readings
  FOR EACH ROW EXECUTE FUNCTION upsert_latest();
#]

-- 지금까지 들어온 값으로 채운다. 트리거가 먼저 넣은 더 새로운 값은 덮지 않는다
INSERT INTO latest
  SELECT DISTINCT ON (device) device, ts, value FROM readings ORDER BY device, ts DESC
  ON CONFLICT (device) DO UPDATE SET ts = EXCLUDED.ts, value = EXCLUDED.value WHERE EXCLUDED.ts > latest.ts;
'''),
})

if __name__ == '__main__':
    preview(b)
