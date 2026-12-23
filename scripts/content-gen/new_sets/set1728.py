import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1728: NoSQL·시계열 단원 195(실시간 데이터 처리) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1699(이동 평균·이상 감지·늦은 데이터·최신 값 트리거), 1709(세션 창·창마다 1등·중복 막기·NOTIFY)를 피해
#   경보 깜빡임 막기(히스테리시스), 창별 백분위수, 이벤트 보강(그 시각의 차원 값과 잇기), 누적 카운터를 리셋까지 따져 증가량으로 바꾸기.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC). 데이터는 고정 날짜(2027-01), 정책은 걸지 않는다.
# 기대값: 실습 1 은 setup 이 데이터를 psql 로 꺼내 python3 로 상태 기계를 돌려 /var/tmp/.lab_* 에 둔다. 나머지는 채점이 SQL 로 다시 계산한다.

DOCS = TS_DOCS[1:] + [{"title": "PostgreSQL 문서: Aggregate Functions (percentile_cont)", "url": "https://www.postgresql.org/docs/17/functions-aggregate.html"},
                      {"title": "PostgreSQL 문서: LATERAL 서브쿼리", "url": "https://www.postgresql.org/docs/17/queries-table-expressions.html#QUERIES-LATERAL"},
                      {"title": "PostgreSQL 문서: Window Functions", "url": "https://www.postgresql.org/docs/17/functions-window.html"}]

b = SetBuilder(1728, '실시간 처리 3: 경보 깜빡임 막기, 창별 백분위수, 그때의 위치로 보강, 리셋되는 카운터',
               '들어오는 지표로 경보·대시보드를 만들 때 자주 틀리는 네 가지를 SQL 로 바로잡습니다. 임계값 근처에서 켜졌다 꺼졌다 하는 경보를 두 임계값(히스테리시스)으로 막고, '
               '평균 대신 5분 창마다 p50·p95 를 내고, 이벤트에 "지금" 이 아닌 "그 시각" 의 장치 위치를 붙이고, 재시작으로 0 이 되는 누적 카운터에서 실제 증가량을 구합니다.',
               'linux-nosql', 'NoSQL·시계열', 195, 36, '🚨', DOCS, 1728)
b.use_case = '모니터링 경보가 깜빡이지 않게 하고, 지연 시간을 백분위수로 보고, 이벤트에 당시 차원 정보를 붙이고, 재시작이 섞인 누적 카운터로 트래픽을 정확히 계산할 수 있어요.'

b.choice('켜졌다 꺼졌다 하는 경보',
         '"온도 ≥ 80 이면 경보, 아니면 해제" 로 했더니 79.8 ↔ 80.3 을 오가는 동안 경보가 수십 번 울렸습니다. 흔한 해법은?',
         '켜는 기준과 끄는 기준을 같게 둘 필요가 있을까요?',
         ['80 이상에서 켜고 70 미만이 되어야 끈다', '경보 임계값을 80 에서 85 로 올려 둔다', '경보를 1분마다 한 번만 보내도록 묶는다', '온도 값을 정수로 반올림한 뒤 비교한다'], 0,
         '켜는 임계값과 끄는 임계값 사이에 간격을 두면(히스테리시스) 경계 근처의 흔들림으로 상태가 바뀌지 않습니다. 현재 상태(켜짐/꺼짐)를 기억해 다음 값과 함께 판단해야 합니다. '
         '임계값만 올리면 85 근처에서 같은 일이 생기고, 묶어 보내기·반올림은 깜빡임 횟수를 줄일 뿐 원인을 없애지 못합니다. "N분 동안 계속 넘으면" 같은 지속 조건도 함께 씁니다.')
b.choice('평균 응답 시간의 함정',
         '5분 평균 응답 시간이 120ms 로 평온한데 사용자 불만이 많습니다. 요청의 5% 가 2초 넘게 걸리고 있었습니다. 대시보드에 무엇을 더 그려야 하나?',
         '느린 소수의 요청은 평균에 어떻게 반영될까요?',
         ['5분 창마다 p95·p99 같은 백분위수', '5분 창마다 응답 시간을 모두 더한 합계', '5분 창마다 가장 빨랐던 요청의 응답 시간', '하루 전체를 한 번에 평균 낸 응답 시간'], 0,
         '평균은 빠른 다수에 묻혀 느린 꼬리를 숨깁니다. p95 는 "요청 95% 가 이 시간 안에 끝난다" 라 꼬리를 직접 보여 줍니다. PostgreSQL 은 `percentile_cont(0.95) WITHIN GROUP (ORDER BY ms)` 로 구합니다. '
         '창마다 계산한 백분위수는 평균처럼 다시 평균 낼 수 없으므로, 긴 구간은 원본이나 히스토그램·스케치(TimescaleDB toolkit 의 percentile_agg 등)로 다시 계산합니다.')
b.choice('누적 카운터가 갑자기 작아질 때',
         '서버가 `rx_bytes`(부팅 뒤 받은 바이트 누적값)를 15초마다 보냅니다. 한 시간 동안 받은 양을 `max(rx_bytes) - min(rx_bytes)` 로 구했더니 너무 작게 나왔습니다. 이유는?',
         '서버가 중간에 재시작하면 누적값은 어떻게 될까요?',
         ['재시작으로 0 부터 다시 세어 그 앞 증가분을 잃었다', '누적값은 15초마다 0 으로 돌아가기 때문이다', 'max·min 은 시각순으로 계산되지 않기 때문이다', '바이트 값은 정수라 평균을 내야 맞기 때문이다'], 0,
         '재시작하면 누적값이 0 근처로 떨어져 max−min 은 재시작 앞뒤를 섞어 버립니다. 이웃한 두 값의 차이를 더하되, 값이 줄었으면 "리셋" 으로 보고 새 값을 그대로 증가분으로 더합니다(Prometheus 의 increase·rate 와 같은 규칙). '
         'SQL 로는 `lag()` 로 앞 값을 구해 CASE 로 처리합니다(실습 4).')
b.fill('5분 창마다 p95',
       '`requests(ts, service, ms)` 에서 5분 창마다 응답 시간 95번째 백분위수를 구합니다. 빈칸을 채우세요.',
       '연속 분포로 백분위수를 구하는 집계와, 그 집계가 정렬 기준을 받는 절입니다.',
       "SELECT time_bucket('5 minutes', ts) AS w,\n       {0}(0.95) {1} (ORDER BY ms) AS p95\nFROM requests WHERE service = 'api'\nGROUP BY w ORDER BY w;",
       ['percentile_cont', 'WITHIN GROUP', 'percent_rank', 'OVER', 'ntile', 'FILTER'], [0, 1],
       '`percentile_cont(분율) WITHIN GROUP (ORDER BY 열)` 은 정렬한 값 사이를 보간해 백분위수를 냅니다(`percentile_disc` 는 실제 값 중 하나). '
       '`percent_rank`·`ntile` 은 행마다 순위를 매기는 창 함수(OVER)라 창마다 값 하나를 돌려주는 집계가 아닙니다.')

# ---- 실습 1: 히스테리시스 경보
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE temps (ts timestamptz NOT NULL, sensor text NOT NULL, temp double precision);
SELECT create_hypertable('temps', by_range('ts', INTERVAL '1 day'));
INSERT INTO temps
SELECT t, s, round((75 + 9 * sin(2 * pi() * extract(epoch FROM t) / (2400 + 300 * k) + k) + (random() - 0.5) * 6)::numeric, 1)
FROM generate_series(timestamptz '2027-01-07 00:00+00', timestamptz '2027-01-07 02:59:40+00', interval '20 seconds') t,
     (VALUES ('t-1', 1), ('t-2', 2), ('t-3', 3)) v(s, k);
'''
PY1 = r'''
import sys
rows = [l.rstrip('\n').split('|') for l in sys.stdin if l.strip()]
by = {}
for ts, s, v in rows:
    by.setdefault(s, []).append((ts, float(v)))
al = []; naive = 0
for s, xs in by.items():
    on = None; prev = False
    for ts, v in xs:
        hi = v >= 80
        if hi and not prev: naive += 1
        prev = hi
        if on is None and v >= 80: on = ts
        elif on is not None and v < 70: al.append((on, s, ts)); on = None
    if on is not None: al.append((on, s, '-'))
al.sort()
open('/var/tmp/.lab_alarms', 'w').write('\n'.join('%s %s %s' % (s, a, z) for a, s, z in al))
open('/var/tmp/.lab_naive', 'w').write(str(naive))
'''
AFTER1 = (put('/var/tmp/.h.py', PY1) + "\npsql -At -c \"SELECT to_char(ts, 'HH24:MI:SS'), sensor, temp FROM temps ORDER BY sensor, ts\" | python3 /var/tmp/.h.py; rm -f /var/tmp/.h.py\n")
SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} 2>/dev/null | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'
b.nt('두 임계값으로 경보 깜빡임 막기',
     TS_NOTE + '\n\n`temps(ts, sensor, temp)` 에 센서 3개의 20초 간격 온도(2027-01-07 0~3시)가 있습니다. 80 근처에서 값이 흔들립니다.\n\n'
     '센서마다 시각순으로 보면서 다음 규칙으로 경보 구간을 구하세요(처음 상태는 꺼짐):\n'
     '- 꺼짐일 때 `temp ≥ 80` 이면 그 시각에 **켜짐**\n'
     '- 켜짐일 때 `temp < 70` 이면 그 시각에 **꺼짐**(70~80 사이에서는 상태 유지)\n\n'
     '1. `/srv/lab/alarms.txt` 에 경보마다 `센서 켜진시각 꺼진시각`(시각은 `HH:MM:SS`, 끝까지 안 꺼졌으면 꺼진시각은 `-`)을 **켜진 시각순**(같으면 센서 이름순)으로 적으세요.\n'
     '2. 비교용으로, 하나의 임계값만 쓰면(80 아래 → 80 이상으로 넘어갈 때마다 경보, 첫 값이 80 이상이면 그것도 1번) 경보가 모두 몇 번 울렸을지 `/srv/lab/naive.txt` 에 숫자만 적으세요.',
     '상태를 기억해야 해서 한 줄짜리 집계로는 어렵습니다. `psql -At` 로 `HH:MM:SS|센서|온도` 를 센서·시각순으로 뽑아 awk 로 상태 기계를 돌리면 간단합니다(재귀 CTE 나 PL/pgSQL 로 해도 됩니다).',
     "psql -At -c \"SELECT to_char(ts, 'HH24:MI:SS'), sensor, temp FROM temps ORDER BY sensor, ts\" | awk -F'|' '\n"
     "  $2 != s {if (on != \"\") print s, on, \"-\"; s = $2; on = \"\"; prev = 0}\n"
     "  {hi = ($3 >= 80); if (hi && !prev) n++; prev = hi\n"
     "   if (on == \"\" && $3 >= 80) on = $1; else if (on != \"\" && $3 < 70) {print s, on, $1; on = \"\"}}\n"
     "  END {if (on != \"\") print s, on, \"-\"; print n > \"/srv/lab/naive.txt\"}' | sort -k2,2 -k1,1 > /srv/lab/alarms.txt\n"
     'cat /srv/lab/alarms.txt /srv/lab/naive.txt\n\n'
     '# 단일 임계값보다 경보 수가 크게 준다. 실제 경보 시스템(Alertmanager 등)은 "for: 5m" 같은 지속 조건도 함께 쓴다',
     ts_setup(SQL1, after=AFTER1),
     [chk('히스테리시스 경보 구간이 맞다', SAME.format(a='.lab_alarms', f='/srv/lab/alarms.txt')),
      chk('단일 임계값 경보 수가 맞다', SAME.format(a='.lab_naive', f='/srv/lab/naive.txt'))])

# ---- 실습 2: 창별 백분위수
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE requests (ts timestamptz NOT NULL, service text NOT NULL, ms double precision);
SELECT create_hypertable('requests', by_range('ts', INTERVAL '1 day'));
INSERT INTO requests
SELECT timestamptz '2027-01-08 00:00+00' + interval '1 millisecond' * floor(random() * 86400000), s,
       round((CASE WHEN random() < 0.05 THEN 800 + random() * 2500 ELSE 30 + random() * random() * 300 END)::numeric, 1)
FROM generate_series(1, 40000) g, unnest(ARRAY['api', 'search']) s;
'''
ANS2 = ("SELECT to_char(w, 'HH24:MI') || ' ' || round(p50::numeric, 1) || ' ' || round(p95::numeric, 1) FROM (SELECT time_bucket('5 minutes', ts) w, "
        "percentile_cont(0.5) WITHIN GROUP (ORDER BY ms) p50, percentile_cont(0.95) WITHIN GROUP (ORDER BY ms) p95 FROM requests "
        "WHERE service = '$S' AND ts >= timestamptz '2027-01-08 $A:00:00+00' AND ts < timestamptz '2027-01-08 $A:00:00+00' + interval '1 hour' GROUP BY w) x ORDER BY w")
CHK2 = ('read -r S A < /srv/lab/task.txt; psql -At -c "' + ANS2 + '" > /tmp/.e2; [ "$(wc -l < /tmp/.e2)" = 12 ] && awk NF /srv/lab/p.txt > /tmp/.g2 && [ "$(wc -l < /tmp/.g2)" = 12 ] && '
        'paste -d" " /tmp/.e2 /tmp/.g2 | awk \'{ if ($1 != $4) bad = 1; for (i = 2; i <= 3; i++) { d = $i - $(i + 3); if (d > 0.051 || d < -0.051) bad = 1 } } END { exit bad }\'')
b.nt('5분 창마다 p50·p95',
     TS_NOTE + '\n\n`requests(ts, service, ms)` 에 서비스 두 개의 응답 시간(밀리초)이 2027-01-08 하루치 있습니다. 5% 정도는 아주 느립니다.\n\n'
     '`/srv/lab/task.txt` 의 서비스·시(UTC, `서비스 HH`)부터 한 시간 동안, 5분 창마다 응답 시간의 **p50·p95**(연속 백분위수, 소수 첫째 자리 반올림)를 구해 '
     '`/srv/lab/p.txt` 에 `HH:MM p50 p95` 로 12줄 적으세요(HH:MM 은 창 시작).',
     '`percentile_cont(분율) WITHIN GROUP (ORDER BY ms)` 를 `time_bucket` 과 함께 GROUP BY 하세요. 같은 SELECT 에 백분위수 두 개를 함께 쓸 수 있습니다.',
     'read -r S A < /srv/lab/task.txt\n'
     "psql -At -F' ' -c \"SELECT to_char(w, 'HH24:MI'), round(p50::numeric, 1), round(p95::numeric, 1) FROM (\n"
     "  SELECT time_bucket('5 minutes', ts) AS w, percentile_cont(0.5) WITHIN GROUP (ORDER BY ms) AS p50, percentile_cont(0.95) WITHIN GROUP (ORDER BY ms) AS p95\n"
     "  FROM requests WHERE service = '$S' AND ts >= timestamptz '2027-01-08 $A:00:00+00' AND ts < timestamptz '2027-01-08 $A:00:00+00' + interval '1 hour' GROUP BY w) x ORDER BY w\" > /srv/lab/p.txt\n"
     'cat /srv/lab/p.txt\n\n'
     '# p50 은 평범한 요청, p95 는 느린 꼬리를 보여 준다. 창마다의 p95 를 다시 평균 내면 한 시간 p95 가 아니다(원본에서 다시 계산)',
     ts_setup(SQL2, after='printf "%s %02d\\n" $(shuf -n1 -e api search) $(( RANDOM % 24 )) > /srv/lab/task.txt\n'),
     [chk('12개 창의 p50·p95 가 맞다', CHK2)])

# ---- 실습 3: 그 시각의 위치로 보강
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE device_site (device text NOT NULL, valid_from timestamptz NOT NULL, site text NOT NULL, PRIMARY KEY (device, valid_from));
INSERT INTO device_site SELECT 'dev-' || d, timestamptz '2026-12-01 00:00+00', (ARRAY['seoul', 'busan', 'daegu', 'incheon'])[1 + floor(random() * 4)::int] FROM generate_series(1, 12) d;
-- 몇 대는 1월 9일 중에 다른 곳으로 옮겨졌다
INSERT INTO device_site SELECT 'dev-' || d, timestamptz '2027-01-09 00:00+00' + interval '1 minute' * floor(random() * 1440), (ARRAY['seoul', 'busan', 'daegu', 'incheon'])[1 + floor(random() * 4)::int]
FROM generate_series(1, 12) d WHERE random() < 0.6;
INSERT INTO device_site SELECT 'dev-' || d, timestamptz '2027-01-09 23:00+00', (ARRAY['seoul', 'busan', 'daegu', 'incheon'])[1 + floor(random() * 4)::int] FROM generate_series(1, 12) d WHERE d % 3 = 0
ON CONFLICT DO NOTHING;
CREATE TABLE events (ts timestamptz NOT NULL, device text NOT NULL, value double precision);
SELECT create_hypertable('events', by_range('ts', INTERVAL '1 day'));
INSERT INTO events SELECT timestamptz '2027-01-09 00:00+00' + interval '1 second' * floor(random() * 86400), 'dev-' || (1 + floor(random() * 12)::int), round((random() * 100)::numeric, 1)
FROM generate_series(1, 20000);
'''
ANS3 = ("SELECT site || ' ' || count(*) || ' ' || round(avg(value)::numeric, 1) FROM events e CROSS JOIN LATERAL (SELECT site FROM device_site s WHERE s.device = e.device AND s.valid_from <= e.ts "
        "ORDER BY valid_from DESC LIMIT 1) s WHERE e.ts >= timestamptz '2027-01-09 $A:00:00+00' AND e.ts < timestamptz '2027-01-09 $A:00:00+00' + interval '3 hours' GROUP BY site ORDER BY site")
b.nt('이벤트에 "그때" 의 위치 붙이기',
     TS_NOTE + '\n\n`events(ts, device, value)` 는 장치 12대의 2027-01-09 측정값이고, `device_site(device, valid_from, site)` 는 장치가 어느 지점에 있었는지의 이력입니다(그 시각부터 다음 이력 전까지 그 지점). 몇 대는 그날 중에 옮겨졌습니다.\n\n'
     '`/srv/lab/hour.txt` 의 시(UTC, `HH`)부터 **3시간** 동안의 이벤트를, 이벤트 시각에 장치가 있던 지점으로 묶어 `/srv/lab/sites.txt` 에 `지점 이벤트수 평균값`(평균은 소수 첫째 자리 반올림)을 지점 이름순으로 적으세요. '
     '장치의 **지금(마지막) 지점**으로 묶으면 틀립니다.',
     '이벤트마다 "그 장치의 valid_from 이 이벤트 시각 이하인 이력 중 가장 늦은 것" 을 골라야 합니다. `CROSS JOIN LATERAL (SELECT ... ORDER BY valid_from DESC LIMIT 1)` 이 이 모양입니다.',
     'A=$(cat /srv/lab/hour.txt)\n'
     "psql -At -F' ' -c \"SELECT s.site, count(*), round(avg(e.value)::numeric, 1) FROM events e\n"
     "  CROSS JOIN LATERAL (SELECT site FROM device_site d WHERE d.device = e.device AND d.valid_from <= e.ts ORDER BY d.valid_from DESC LIMIT 1) s\n"
     "  WHERE e.ts >= timestamptz '2027-01-09 $A:00:00+00' AND e.ts < timestamptz '2027-01-09 $A:00:00+00' + interval '3 hours' GROUP BY s.site ORDER BY s.site\" > /srv/lab/sites.txt\n"
     'cat /srv/lab/sites.txt\n\n'
     '# 스트림 처리에서는 이것을 "시점 조인(temporal / as-of join)" 이라 한다. 차원 테이블에 이력을 남기지 않으면 지난 이벤트를 다시 처리할 때 결과가 바뀐다',
     ts_setup(SQL3, after='printf "%02d\\n" $(( RANDOM % 21 )) > /srv/lab/hour.txt\n'),
     [chk('지점별 수와 평균이 그 시각 위치 기준으로 맞다', f'A=$(cat /srv/lab/hour.txt); E=$({q(ANS3)}); [ -n "$E" ] && [ "$(awk \'NF{{print $1, $2, $3}}\' /srv/lab/sites.txt)" = "$E" ]')])

# ---- 실습 4: 리셋되는 누적 카운터
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE counters (ts timestamptz NOT NULL, host text NOT NULL, rx_bytes bigint NOT NULL);
SELECT create_hypertable('counters', by_range('ts', INTERVAL '1 day'));
INSERT INTO counters
SELECT ts, host, sum(inc) OVER (PARTITION BY host, seg ORDER BY ts)
FROM (SELECT t AS ts, h AS host, floor(random() * 200000)::bigint AS inc,
             (CASE WHEN t >= timestamptz '2027-01-10 00:00+00' + interval '1 second' * (600 + 37 * h * :r1) THEN 1 ELSE 0 END
            + CASE WHEN h % 2 = 0 AND t >= timestamptz '2027-01-10 00:00+00' + interval '1 second' * (2400 + 29 * h * :r2) THEN 1 ELSE 0 END) AS seg
      FROM generate_series(timestamptz '2027-01-10 00:00+00', timestamptz '2027-01-10 00:59:45+00', interval '15 seconds') t, generate_series(1, 4) h) x;
UPDATE counters SET host = 'srv-' || host;
'''
ANS4 = ("SELECT host || ' ' || sum(CASE WHEN p IS NULL THEN 0 WHEN rx_bytes >= p THEN rx_bytes - p ELSE rx_bytes END) FROM "
        "(SELECT host, rx_bytes, lag(rx_bytes) OVER (PARTITION BY host ORDER BY ts) p FROM counters) x GROUP BY host ORDER BY host")
b.nt('재시작이 섞인 누적 카운터에서 증가량 구하기',
     TS_NOTE + '\n\n`counters(ts, host, rx_bytes)` 는 서버 4대가 15초마다 보낸 "부팅 뒤 받은 바이트 누적값" 한 시간치입니다. 서버들이 중간에 재시작해 값이 작은 수로 돌아간 곳이 있습니다.\n\n'
     '서버마다 이 한 시간 동안 실제로 받은 바이트(증가량)를 구해 `/srv/lab/increase.txt` 에 `서버 바이트` 로 서버 이름순으로 적으세요. 규칙(Prometheus 의 increase 와 같음):\n'
     '- 시각순으로 이웃한 두 값의 차이를 더한다.\n'
     '- 값이 앞보다 **작아졌으면** 재시작으로 보고, 새 값 전체를 그 사이의 증가분으로 더한다.\n'
     '- 첫 값 앞은 더하지 않는다.',
     '`lag(rx_bytes) OVER (PARTITION BY host ORDER BY ts)` 로 앞 값을 구하고 CASE 로 두 경우를 나눈 뒤 바깥에서 더하세요(창 함수는 집계 안에 바로 넣을 수 없어 서브쿼리로).',
     "psql -At -F' ' -c \"SELECT host, sum(CASE WHEN prev IS NULL THEN 0 WHEN rx_bytes >= prev THEN rx_bytes - prev ELSE rx_bytes END)\n"
     "  FROM (SELECT host, rx_bytes, lag(rx_bytes) OVER (PARTITION BY host ORDER BY ts) AS prev FROM counters) x GROUP BY host ORDER BY host\" > /srv/lab/increase.txt\n"
     'cat /srv/lab/increase.txt\n\n'
     '# max - min 은 재시작 앞의 증가분을 잃는다. 초당 속도(rate)는 이 증가량을 구간 길이(초)로 나눈 것이다',
     ts_setup(SQL4, vars={'r1': '$(( 1 + RANDOM % 9 ))', 'r2': '$(( 1 + RANDOM % 9 ))'}),
     [chk('서버별 증가량이 재시작까지 따져 맞다', f'E=$({q(ANS4)}); [ -n "$E" ] && [ "$(awk \'NF{{print $1, $2}}\' /srv/lab/increase.txt)" = "$E" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''cat /srv/lab/task.txt

# percentile_cont(0.95) 가 연속 백분위수 p95 다
psql -At -F' ' -c "
SELECT to_char(w, 'HH24:MI'), round(p50::numeric, 1), round(p95::numeric, 1) FROM (
  SELECT time_bucket('5 minutes', ts) AS w,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY ms) AS p50,
         percentile_cont(0.95) WITHIN GROUP (ORDER BY ms) AS p95
  FROM requests
  WHERE service = 'search' AND ts >= timestamptz '2027-01-08 16:00+00' AND ts < timestamptz '2027-01-08 16:00+00' + interval '1 hour'
  GROUP BY w) x
ORDER BY w" > /srv/lab/p.txt
cat /srv/lab/p.txt

# p50 은 평범한 요청, p95 는 느린 꼬리를 보여 준다. 창마다의 p95 를 다시 평균 내면 한 시간 p95 가 아니다(원본에서 다시 계산)''',
    7: EX + '''cat /srv/lab/hour.txt
psql -c 'SELECT * FROM device_site ORDER BY device, valid_from LIMIT 5'

# 이벤트마다 valid_from 이 이벤트 시각 이하인 이력 가운데 가장 늦은 하나를 붙인다
psql -At -F' ' -c "
SELECT s.site, count(*), round(avg(e.value)::numeric, 1)
FROM events e
CROSS JOIN LATERAL (
  SELECT site FROM device_site d
  WHERE d.device = e.device AND d.valid_from <= e.ts
  ORDER BY d.valid_from DESC LIMIT 1) s
WHERE e.ts >= timestamptz '2027-01-09 01:00+00' AND e.ts < timestamptz '2027-01-09 01:00+00' + interval '3 hours'
GROUP BY s.site ORDER BY s.site" > /srv/lab/sites.txt
cat /srv/lab/sites.txt

# 스트림 처리에서는 이것을 "시점 조인(temporal / as-of join)" 이라 한다. 차원 테이블에 이력을 남기지 않으면 지난 이벤트를 다시 처리할 때 결과가 바뀐다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/alarms.py', runs=['python3 /srv/lab/alarms.py; cat /srv/lab/alarms.txt /srv/lab/naive.txt'], run=True, hint='지금 켜져 있는 센서는 사전 `on` 에 들어 있습니다. `if sensor not in on and ...` 이면 꺼짐에서 켜짐, `elif sensor in on and ...` 이면 켜짐에서 꺼짐입니다. 70~80 사이에서는 아무것도 하지 않으면 상태가 유지됩니다.', code=r'''
# 실행: python3 /srv/lab/alarms.py
import subprocess

# 센서별, 시각순으로 읽는다. 한 줄은 "센서|HH:MM:SS|온도"
sql = "SELECT sensor, to_char(ts, 'HH24:MI:SS'), temp FROM temps ORDER BY sensor, ts"
rows = subprocess.run(['psql', '-At', '-c', sql], capture_output=True, text=True).stdout.split()

alarms = []      # (켜진 시각, 센서, 꺼진 시각)
on = {}          # 지금 켜져 있는 센서 -> 켜진 시각
naive = 0        # 임계값 하나(80)만 썼을 때 울린 횟수
prev = {}        # 센서 -> 바로 앞 온도

for row in rows:
    sensor, time, temp = row.split('|')
    temp = float(temp)
    if temp >= 80 and prev.get(sensor, 0) < 80:
        naive += 1
    prev[sensor] = temp

    #[ 꺼져 있고 temp 가 80 이상이면 on[sensor] 에 time 을 적는다. 켜져 있고 70 보다 작으면 alarms 에 (켜진 시각, 센서, time)을 넣고 on 에서 뺀다
    #> sensor in on 이 "켜져 있다" 는 뜻이다. on.pop(sensor) 는 켜진 시각을 돌려주면서 지운다. 70~80 사이면 아무 일도 하지 않는다
    if sensor not in on and temp >= 80:
        on[sensor] = time
    elif sensor in on and temp < 70:
        alarms.append((on.pop(sensor), sensor, time))
    #]

#[ 끝까지 on 에 남은 센서를 꺼진 시각 '-' 로 alarms 에 넣는다
#> 아직 울리고 있는 경보다
for sensor in on:
    alarms.append((on[sensor], sensor, '-'))
#]

with open('/srv/lab/alarms.txt', 'w') as f:
    for start, sensor, end in sorted(alarms):     # 켜진 시각, 센서 이름 순
        print(sensor, start, end, file=f)
with open('/srv/lab/naive.txt', 'w') as f:
    print(naive, file=f)
'''),
})

if __name__ == '__main__':
    preview(b)
