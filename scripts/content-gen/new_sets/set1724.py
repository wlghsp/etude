import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q, COMMON
# 세트 1724: NoSQL·시계열 단원 193(시계열 기초와 적재) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1690(CSV 들여오기·time_bucket·locf·청크 제외), 1700(장치별 최신 값·한국 날짜·청크 간격·끊긴 구간), 1709(ON CONFLICT 중복 막기).
#   여기서는 적재 방식(한 줄씩 INSERT 대 COPY), 좁은 표를 넓은 표로, (device, ts) 인덱스로 Filter 를 Index Cond 로 바꾸기, gapfill 의 interpolate.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC). 데이터는 고정 날짜(2027-01), 정책은 걸지 않는다.
# 실제로 확인한 것(TimescaleDB 2.32.3, PG17):
#   - 빈 DB 에서도 TimescaleDB 작업 스케줄러가 초당 한 번쯤 트랜잭션을 커밋해 pg_stat_database.xact_commit 으로는 "한 줄씩 넣었는지" 를 가릴 수 없다.
#     그래서 실습 1 은 tsdb-lab-start 에 pg_stat_statements 를 함께 올리고, 한 행짜리 INSERT 호출 수를 본다.
#   - (ts DESC) 기본 인덱스만 있으면 device 조건은 Filter, (device, ts DESC) 인덱스를 만들면 청크마다 Index Cond: ((device = ...) AND (ts >= ...)) 가 된다(57만 행).
#   - interpolate(avg(...)) 는 time_bucket_gapfill 의 빈 구간을 앞뒤 값으로 선형 보간한다.

DOCS = TS_DOCS + [{"title": "TimescaleDB 문서: time_bucket_gapfill 과 interpolate", "url": "https://docs.timescale.com/api/latest/hyperfunctions/gapfilling/time_bucket_gapfill/"},
                  {"title": "PostgreSQL 문서: Populating a Database (COPY)", "url": "https://www.postgresql.org/docs/17/populate.html"}]

b = SetBuilder(1724, '시계열 기초 3: COPY 로 적재, 좁은 표를 넓은 표로, 장치·시각 인덱스, 빈 구간 보간',
               '시계열 데이터를 넣고 꺼내는 기본기를 더 다집니다. 한 줄씩 INSERT 하는 대신 COPY 로 빠르게 넣고, 지표 이름이 행으로 들어간 좁은 표를 열로 펼친 넓은 표로 바꾸고, '
               '장치·시각 조건 쿼리가 인덱스를 제대로 타게 하고, 수집이 빈 구간을 앞뒤 값으로 보간해 채웁니다.',
               'linux-nosql', 'NoSQL·시계열', 193, 21, '📥', DOCS, 1724)
b.use_case = '센서·지표 데이터를 대량으로 빠르게 넣고, 대시보드가 쓰기 좋은 표 모양으로 바꾸고, 장치별 조회를 인덱스로 빠르게 하고, 빈 구간을 보간한 차트를 만들 수 있어요.'

b.choice('한 줄씩 넣기가 느린 이유',
         '센서 값 100만 줄을 `INSERT INTO readings VALUES (...)` 100만 번(자동 커밋)으로 넣었더니 몇십 분이 걸렸습니다. COPY(또는 여러 행 INSERT)로 바꾸면 빨라지는 가장 큰 이유는?',
         '한 줄마다 되풀이되는 일이 무엇인지 생각해 보세요(왕복, 구문 분석, 커밋).',
         ['줄마다 드는 왕복·분석·커밋을 한 번에 몰아서 한다', 'COPY 는 인덱스를 만들지 않고 나중에 몰아서 만든다', 'COPY 는 WAL 을 쓰지 않아 디스크 쓰기가 없다', 'COPY 는 하이퍼테이블의 청크를 하나로 합쳐 넣는다'], 0,
         '한 줄짜리 INSERT 는 줄마다 클라이언트-서버 왕복, 구문 분석·계획, 커밋(WAL flush)을 되풀이합니다. COPY 는 한 문장으로 많은 줄을 흘려보내 이 비용을 한 번만 냅니다. '
         '인덱스는 COPY 때도 줄마다 갱신되고, WAL 도 씁니다(로그를 안 남기는 것은 UNLOGGED 테이블 등 따로). 하이퍼테이블은 COPY 때도 시각에 맞는 청크로 나눠 넣습니다.')
b.choice('좁은 표와 넓은 표',
         '지표를 `metrics_long(ts, host, metric, value)` 처럼 지표 이름을 행으로 두는 좁은 표와, `metrics_wide(ts, host, cpu, mem, disk)` 처럼 열로 두는 넓은 표 중에서 고릅니다. 넓은 표가 유리한 경우는?',
         '"CPU 와 메모리가 함께 높았던 순간" 을 각 모양에서 어떻게 찾는지 떠올려 보세요.',
         ['지표 종류가 정해져 있고 여러 지표를 함께 본다', '지표 종류가 날마다 새로 생기고 이름도 자주 바뀐다', '지표마다 수집 주기가 제각각이라 시각이 다르다', '지표마다 서로 다른 장치에서 따로따로 들어온다'], 0,
         '넓은 표는 같은 시각의 여러 지표가 한 행이라 `WHERE cpu > 90 AND mem > 90` 처럼 바로 함께 보고, 압축도 열마다 잘 됩니다. 대신 지표가 늘면 열을 추가해야 합니다. '
         '좁은 표는 새 지표를 행으로 넣기만 하면 되고 주기가 달라도 되지만, 함께 보려면 피벗(GROUP BY + FILTER)이나 조인이 필요합니다.')
b.choice('빈 구간 채우기 방식',
         '10분 평균 온도 차트에서 수집이 30분 끊긴 구간을 채웁니다. 온도처럼 천천히 변하는 값에서 `locf` 대신 `interpolate` 를 고르는 이유는?',
         '끊기기 직전 값을 그대로 이어 그리는 것과, 앞뒤 값을 직선으로 잇는 것의 차이입니다.',
         ['앞뒤 값을 직선으로 이어 계단 없이 그린다', '빈 구간을 0 으로 채워 끊긴 것이 잘 보인다', '빈 구간의 원본 행을 다시 수집해 채운다', '앞뒤 구간의 평균 하나로 모든 칸을 채운다'], 0,
         '`locf` 는 마지막 값을 그대로 이어 계단 모양이 되고, `interpolate` 는 앞 값과 뒤 값을 시간 비율로 이어 줍니다(뒤 값이 있어야 함). '
         '천천히 변하는 값은 보간이 자연스럽고, 상태값(켜짐/꺼짐)이나 마지막 설정값은 locf 가 맞습니다. 원본을 다시 가져오지는 않으며, 보간한 값은 측정값이 아니라는 점을 차트에 표시하는 것이 좋습니다.')
b.fill('빈 10분 구간을 보간하기',
       '`readings(ts, device, temp)` 에서 장치 d-3 의 10분 평균을 내고, 데이터가 없는 10분 구간은 앞뒤 값으로 보간합니다. 빈칸을 채우세요.',
       '빈 구간도 행으로 만들어 주는 묶기 함수와, 선형 보간 함수입니다.',
       "SELECT {0}('10 minutes', ts) AS b, {1}(avg(temp)) AS temp\nFROM readings\nWHERE device = 'd-3' AND ts >= '2027-01-05 00:00+00' AND ts < '2027-01-05 06:00+00'\nGROUP BY b ORDER BY b;",
       ['time_bucket_gapfill', 'interpolate', 'time_bucket', 'locf', 'date_trunc', 'coalesce'], [0, 1],
       '`time_bucket_gapfill` 은 WHERE 의 시각 범위 안 모든 구간을 행으로 만들고(데이터 없는 구간은 NULL), `interpolate(avg(temp))` 가 그 NULL 을 앞뒤 값으로 선형 보간합니다. '
       '`time_bucket` 은 데이터가 있는 구간만 돌려주고, `locf` 는 직전 값을 그대로 이으며, `coalesce` 로는 앞뒤 값을 알 수 없습니다.')


def ts_setup_pss(sql, after=''):
    """tsdb-lab-start 에 pg_stat_statements 를 함께 올리고(한 행 INSERT 호출 수를 세려고) sql 을 넣는다. 나머지는 ts_setup 과 같다."""
    s = COMMON + ("tsdb-lab-start \"shared_preload_libraries = 'timescaledb,pg_stat_statements'\" >/dev/null\n"
                  "psql -qAt -c \"ALTER DATABASE lab SET timezone = 'UTC'\" -c 'CREATE EXTENSION pg_stat_statements' >/dev/null\n")
    s += put('/var/tmp/.s.sql', sql) + '\nSEED=0.$(( RANDOM % 9000 + 1000 ))\npsql -q -v ON_ERROR_STOP=1 -v seed=$SEED -f /var/tmp/.s.sql >/dev/null\nrm -f /var/tmp/.s.sql\n'
    s += after + "psql -qAt -c 'SELECT pg_stat_statements_reset()' >/dev/null\n"
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# ---- 실습 1: COPY 로 적재
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, temp double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
CREATE TABLE src AS SELECT timestamptz '2027-01-01 00:00+00' + interval '10 seconds' * g AS ts, 'd-' || (1 + d) AS device, round((15 + random() * 15)::numeric, 2)::float8 AS temp
FROM generate_series(0, 9999) g, generate_series(0, 4) d;
\copy (SELECT * FROM src ORDER BY ts, device) TO '/srv/lab/readings.csv' WITH (FORMAT csv, HEADER)
\pset format unaligned
\pset tuples_only on
\o /var/tmp/.lab_sum
SELECT count(*) || ' ' || sum(temp::numeric) FROM src;
\o
DROP TABLE src;
'''
SLOW = '''#!/bin/sh
# 사용: sh /srv/lab/load_slow.sh <줄수>   CSV 앞에서부터 <줄수> 줄을 한 줄에 INSERT 하나씩(자동 커밋) 넣는다
N=${1:?줄수}
tail -n +2 /srv/lab/readings.csv | head -n "$N" | while IFS=, read -r ts dev temp; do
  echo "INSERT INTO readings VALUES ('$ts', '$dev', $temp);"
done | psql -q
'''
PSS1 = q("SELECT coalesce(sum(calls), 0) FROM pg_stat_statements WHERE query ILIKE 'insert into readings%' AND rows = calls")
CHK1A = '[ -s /var/tmp/.lab_sum ] && [ "$(' + q("SELECT count(*) || ' ' || sum(temp::numeric) FROM readings") + ')" = "$(sed -n 1p /var/tmp/.lab_sum)" ]'
b.nt('CSV 5만 줄을 COPY 로 넣기',
     TS_NOTE + '\n\n빈 하이퍼테이블 `readings(ts, device, temp)` 에 넣을 CSV `/srv/lab/readings.csv`(머리줄 + 5만 줄)가 있습니다. '
     '`/srv/lab/load_slow.sh <줄수>` 는 앞에서부터 한 줄에 INSERT 하나씩 넣는 기존 스크립트입니다.\n\n'
     '1. 비교해 보세요: `time sh /srv/lab/load_slow.sh 1000` 으로 1,000줄이 몇 초 걸리는지 보고, 그 행은 지우세요(`TRUNCATE readings`).\n'
     '2. 5만 줄 **모두**를 `COPY`(psql 의 `\\copy`)로 넣으세요. 한 줄씩 넣는 INSERT 는 합쳐서 1,500번을 넘으면 안 됩니다(이 서버는 pg_stat_statements 로 셉니다).\n'
     '3. 행 수가 50000 인지 확인하세요.',
     "psql 안에서 `\\copy 테이블 FROM '파일' WITH (FORMAT csv, HEADER)` 는 클라이언트의 파일을 읽어 서버로 흘려보냅니다(서버 쪽 `COPY ... FROM '파일'` 은 서버 권한이 필요). "
     '걸린 시간은 `\\timing on` 이나 셸의 `time` 으로 봅니다.',
     's=$(date +%s%N); sh /srv/lab/load_slow.sh 1000; echo "1000줄 한 줄씩: $(( ($(date +%s%N) - s) / 1000000 )) ms"   # 대화형 bash 라면 time 을 써도 된다\n'
     "psql -c 'TRUNCATE readings'\n"
     "s=$(date +%s%N); psql -c \"\\copy readings FROM '/srv/lab/readings.csv' WITH (FORMAT csv, HEADER)\"; echo \"5만 줄 COPY: $(( ($(date +%s%N) - s) / 1000000 )) ms\"\n"
     "psql -c 'SELECT count(*) FROM readings'\n\n"
     '# 1,000줄 한 줄씩보다 5만 줄 COPY 가 더 빠르다. 앱에서는 여러 행 INSERT(VALUES 여러 개)나 드라이버의 COPY 지원을 쓴다',
     ts_setup_pss(SQL1, after=put('/srv/lab/load_slow.sh', SLOW) + '\n'),
     [chk('5만 줄이 모두 그대로 들어갔다', CHK1A),
      chk('한 줄씩 INSERT 는 1,500번 이하였다', f'n=$({PSS1}); [ -n "$n" ] && [ "$n" -le 1500 ]')])

# ---- 실습 2: 좁은 표를 넓은 표로
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE metrics_long (ts timestamptz NOT NULL, host text NOT NULL, metric text NOT NULL, value double precision);
SELECT create_hypertable('metrics_long', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics_long
SELECT t, h, m, round((CASE m WHEN 'cpu' THEN 30 + random() * 70 WHEN 'mem' THEN 40 + random() * 60 ELSE 20 + random() * 50 END)::numeric, 1)
FROM generate_series(timestamptz '2027-01-02 00:00+00', timestamptz '2027-01-03 23:59+00', interval '1 minute') t,
     unnest(ARRAY['web-1', 'web-2', 'db-1', 'cache-1']) h, unnest(ARRAY['cpu', 'mem', 'disk']) m
WHERE random() > 0.03;
'''
IS_HT2 = q("SELECT count(*) FROM timescaledb_information.hypertables WHERE hypertable_name = 'metrics_wide'")
DIFF2 = q("SELECT count(*) FROM ((SELECT ts, host, cpu, mem, disk FROM metrics_wide EXCEPT ALL SELECT ts, host, max(value) FILTER (WHERE metric = 'cpu'), "
          "max(value) FILTER (WHERE metric = 'mem'), max(value) FILTER (WHERE metric = 'disk') FROM metrics_long GROUP BY ts, host) UNION ALL "
          "(SELECT ts, host, max(value) FILTER (WHERE metric = 'cpu'), max(value) FILTER (WHERE metric = 'mem'), max(value) FILTER (WHERE metric = 'disk') "
          "FROM metrics_long GROUP BY ts, host EXCEPT ALL SELECT ts, host, cpu, mem, disk FROM metrics_wide)) d")
ANS2 = q("SELECT count(*) FROM (SELECT ts, host FROM metrics_long GROUP BY ts, host HAVING max(value) FILTER (WHERE metric = 'cpu') > 90 AND max(value) FILTER (WHERE metric = 'mem') > 90) x")
b.nt('지표 이름이 행인 표를 열로 펼치기',
     TS_NOTE + '\n\n하이퍼테이블 `metrics_long(ts, host, metric, value)` 에 서버 4대의 1분 간격 지표(`metric` 은 cpu·mem·disk) 이틀치가 있습니다. 가끔 한 지표가 빠진 시각도 있습니다.\n\n'
     '1. 넓은 하이퍼테이블 `metrics_wide(ts timestamptz NOT NULL, host text NOT NULL, cpu double precision, mem double precision, disk double precision)` 를 만드세요(청크 1일).\n'
     '2. `metrics_long` 의 모든 (ts, host) 를 한 행으로 넣으세요. 빠진 지표는 NULL 입니다.\n'
     '3. 넓은 표에서 **cpu 와 mem 이 둘 다 90 보다 큰** 행 수를 `/srv/lab/both.txt` 에 숫자만 적으세요.',
     '(ts, host) 로 묶고 `max(value) FILTER (WHERE metric = \'cpu\')` 처럼 지표마다 한 열을 만드세요. `INSERT INTO metrics_wide SELECT ...` 한 문장이면 됩니다.',
     "psql -c \"CREATE TABLE metrics_wide (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision, mem double precision, disk double precision)\"\n"
     "psql -c \"SELECT create_hypertable('metrics_wide', by_range('ts', INTERVAL '1 day'))\"\n"
     "psql -c \"INSERT INTO metrics_wide SELECT ts, host, max(value) FILTER (WHERE metric = 'cpu'), max(value) FILTER (WHERE metric = 'mem'), max(value) FILTER (WHERE metric = 'disk')\n"
     "  FROM metrics_long GROUP BY ts, host\"\n"
     "psql -At -c 'SELECT count(*) FROM metrics_wide WHERE cpu > 90 AND mem > 90' > /srv/lab/both.txt\ncat /srv/lab/both.txt\n\n"
     '# 넓은 표는 같은 시각의 지표가 한 행이라 조건을 바로 함께 건다. 좁은 표였다면 매번 이 피벗을 해야 한다',
     ts_setup(SQL2),
     [chk('metrics_wide 가 하이퍼테이블이다', f'[ "$({IS_HT2})" = 1 ]'),
      chk('모든 (ts, host) 가 한 행씩 같은 값으로 들어갔다', f'[ "$({q("SELECT count(*) FROM metrics_wide")})" -gt 0 ] && [ "$({DIFF2})" = 0 ]'),
      chk('cpu·mem 이 함께 높은 행 수가 맞다', f'[ "$(tr -d "[:space:]" < /srv/lab/both.txt)" = "$({ANS2})" ]')])

# ---- 실습 3: (device, ts) 인덱스
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, temp double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings SELECT t, 'd-' || d, round((20 + random() * 10)::numeric, 2)
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-10 23:59+00', interval '1 minute') t, generate_series(1, 40) d;
ANALYZE readings;
'''
QRY3 = "SELECT * FROM readings WHERE device = '$D' AND ts >= timestamptz '2027-01-10 12:00+00' ORDER BY ts DESC LIMIT 20"
IDX3 = q("SELECT count(*) FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = i.indkey[0] "
         "JOIN pg_attribute c ON c.attrelid = i.indrelid AND c.attnum = i.indkey[1] WHERE i.indrelid = 'readings'::regclass AND a.attname = 'device' AND c.attname = 'ts'")
PLAN3 = f'D=$(cat /srv/lab/device.txt); psql -At -c "EXPLAIN (costs off) {QRY3}" > /tmp/.p3; grep -q "Index Cond: ((device = " /tmp/.p3 && ! grep -q "Filter: (device = " /tmp/.p3'
ANS3 = "D=$(cat /srv/lab/device.txt); [ \"$(tr -d '[:space:]' < /srv/lab/max.txt)\" = \"$(psql -At -c \"SELECT max(temp) FROM readings WHERE device = '$D' AND ts >= timestamptz '2027-01-10 12:00+00'\")\" ]"
b.nt('장치 조건이 Filter 에서 Index Cond 로',
     TS_NOTE + '\n\n하이퍼테이블 `readings(ts, device, temp)` 에 장치 40대의 1분 간격 값 열흘치(약 57만 행, 청크 1일)가 있고, 하이퍼테이블이 기본으로 만든 `(ts DESC)` 인덱스만 있습니다. 대시보드가 다음 쿼리를 자주 돌립니다(장치는 `/srv/lab/device.txt`).\n'
     '```\n' + QRY3.replace("'$D'", "'<장치>'") + '\n```\n'
     '1. `EXPLAIN` 으로 지금 계획을 보세요. 장치 조건이 `Filter:` 로 나옵니다(시각 인덱스로 읽은 뒤 다른 장치 행을 버림).\n'
     '2. 장치 조건과 시각 조건이 모두 인덱스 조건(`Index Cond:`)이 되도록 `readings` 에 인덱스를 만드세요.\n'
     '3. 그 장치의 1월 10일 12시(UTC) 이후 최고 온도를 `/srv/lab/max.txt` 에 숫자만 적으세요.',
     '같은 값으로 찾는 열(장치)을 앞에, 범위·정렬 열(시각)을 뒤에 둔 복합 인덱스를 만드세요. 하이퍼테이블에 만든 인덱스는 모든 청크에 함께 만들어집니다.',
     'D=$(cat /srv/lab/device.txt)\n'
     f'psql -c "EXPLAIN (costs off) {QRY3}"\n'
     "psql -c 'CREATE INDEX readings_device_ts ON readings (device, ts DESC)'\n"
     f'psql -c "EXPLAIN (costs off) {QRY3}"\n'
     "psql -At -c \"SELECT max(temp) FROM readings WHERE device = '$D' AND ts >= timestamptz '2027-01-10 12:00+00'\" > /srv/lab/max.txt\ncat /srv/lab/max.txt\n\n"
     '# 장치가 많을수록 차이가 커진다. 처음부터 장치별 조회가 주라면 create_hypertable 전에 (device, ts DESC) 인덱스를 계획에 넣는다',
     ts_setup(SQL3, after='echo "d-$(( 1 + RANDOM % 40 ))" > /srv/lab/device.txt\n'),
     [chk('readings 에 (device, ts) 순서의 인덱스가 있다', f'[ "$({IDX3})" -ge 1 ]'),
      chk('그 쿼리에서 장치 조건이 Index Cond 로 쓰인다', PLAN3),
      chk('최고 온도를 맞게 적었다', ANS3)])

# ---- 실습 4: interpolate
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, temp double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings
SELECT t, 'd-' || d, round((18 + d + 4 * sin(extract(epoch FROM t) / 5000.0) + random())::numeric, 2)
FROM generate_series(timestamptz '2027-01-05 00:00+00', timestamptz '2027-01-05 23:59+00', interval '1 minute') t, generate_series(1, 4) d
WHERE NOT (d = :dev AND ((t >= timestamptz '2027-01-05 00:00+00' + interval '10 minutes' * :g1 AND t < timestamptz '2027-01-05 00:00+00' + interval '10 minutes' * (:g1 + 3))
                      OR (t >= timestamptz '2027-01-05 00:00+00' + interval '10 minutes' * :g2 AND t < timestamptz '2027-01-05 00:00+00' + interval '10 minutes' * (:g2 + 2))));
'''
ANS4 = ("SELECT to_char(b, 'HH24:MI') || ' ' || round(v::numeric, 2) FROM (SELECT time_bucket_gapfill('10 minutes', ts) b, interpolate(avg(temp)) v FROM readings "
        "WHERE device = '$D' AND ts >= timestamptz '$F' AND ts < timestamptz '$F' + interval '4 hours' GROUP BY b) x ORDER BY b")
CHK4 = ('F=$(sed -n 1p /srv/lab/task.txt); D=$(sed -n 2p /srv/lab/task.txt); psql -At -c "' + ANS4 + '" > /tmp/.e4; [ "$(wc -l < /tmp/.e4)" = 24 ] && '
        'awk \'NF\' /srv/lab/filled.txt > /tmp/.g4 && [ "$(wc -l < /tmp/.g4)" = 24 ] && '
        'paste -d" " /tmp/.e4 /tmp/.g4 | awk \'{ if ($1 != $3) bad = 1; d = $2 - $4; if (d > 0.006 || d < -0.006) bad = 1 } END { exit bad }\'')
b.nt('수집이 끊긴 10분 구간을 보간해 채우기',
     TS_NOTE + '\n\n하이퍼테이블 `readings(ts, device, temp)` 에 장치 4대의 1분 간격 온도(2027-01-05 하루치)가 있습니다. 한 장치는 중간에 수집이 두 번 끊겼습니다.\n\n'
     '`/srv/lab/task.txt` 의 첫 줄은 시작 시각(UTC), 둘째 줄은 장치입니다. 그 장치의 시작 시각부터 **4시간** 동안 10분 구간 평균을 내되, 데이터가 없는 구간은 앞뒤 구간 평균으로 **선형 보간**해 채우세요.\n'
     '`/srv/lab/filled.txt` 에 구간마다 `HH:MM 값`(값은 소수 둘째 자리로 반올림) 24줄을 시각 순서로 적으세요.',
     "`time_bucket_gapfill` 과 `interpolate` 를 함께 씁니다. 반올림·시각 꼴 바꾸기는 gapfill 쿼리를 서브쿼리로 감싼 바깥에서 하세요(`round(interpolate(...))` 처럼 안에서 감싸면 오류).",
     'F=$(sed -n 1p /srv/lab/task.txt); D=$(sed -n 2p /srv/lab/task.txt)\n'
     "psql -At -F' ' -c \"SELECT to_char(b, 'HH24:MI'), round(v::numeric, 2) FROM (\n"
     "  SELECT time_bucket_gapfill('10 minutes', ts) AS b, interpolate(avg(temp)) AS v FROM readings\n"
     "  WHERE device = '$D' AND ts >= timestamptz '$F' AND ts < timestamptz '$F' + interval '4 hours' GROUP BY b) x ORDER BY b\" > /srv/lab/filled.txt\n"
     'cat /srv/lab/filled.txt\n\n'
     '# 보간은 끊긴 구간 앞뒤에 값이 있어야 한다. 범위 처음이나 끝이 비면 interpolate 에 앞·뒤 값을 구하는 서브쿼리를 인자로 줄 수 있다',
     ts_setup(SQL4, vars={'dev': '$DEV', 'g1': '$G1', 'g2': '$((G1 + 8 + RANDOM % 5))'},
              body='DEV=$(( 1 + RANDOM % 4 )); S=$(( 6 + RANDOM % 80 )); G1=$(( S + 3 + RANDOM % 4 ))\n',
              after="psql -At -c \"SELECT to_char(timestamptz '2027-01-05 00:00+00' + interval '10 minutes' * $S, 'YYYY-MM-DD HH24:MI:00+00')\" > /srv/lab/task.txt\necho d-$DEV >> /srv/lab/task.txt\n"),
     [chk('24구간 값이 보간까지 맞다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 한 줄씩 1000줄이 걸리는 시간을 보고 지운다
time sh /srv/lab/load_slow.sh 1000
psql -c 'TRUNCATE readings'

# 5만 줄을 COPY 한 번으로 넣는다
time psql -c "\\copy readings FROM '/srv/lab/readings.csv' WITH (FORMAT csv, HEADER)"
psql -c 'SELECT count(*) FROM readings'

# 1,000줄 한 줄씩보다 5만 줄 COPY 가 더 빠르다. 앱에서는 여러 행 INSERT(VALUES 여러 개)나 드라이버의 COPY 지원을 쓴다''',
    7: EX + '''cat /srv/lab/device.txt
psql -c "EXPLAIN (costs off) SELECT * FROM readings WHERE device = 'd-5' AND ts >= timestamptz '2027-01-10 12:00+00' ORDER BY ts DESC LIMIT 20"

# 같음 조건인 device 를 앞에, 정렬과 범위에 쓰는 ts 를 뒤에 둔다
psql -c 'CREATE INDEX ON readings (device, ts DESC)'
psql -c "EXPLAIN (costs off) SELECT * FROM readings WHERE device = 'd-5' AND ts >= timestamptz '2027-01-10 12:00+00' ORDER BY ts DESC LIMIT 20"

psql -At -c "SELECT max(temp) FROM readings WHERE device = 'd-5' AND ts >= timestamptz '2027-01-10 12:00+00'" > /srv/lab/max.txt
cat /srv/lab/max.txt

# 장치가 많을수록 차이가 커진다. 처음부터 장치별 조회가 주라면 create_hypertable 전에 (device, ts DESC) 인덱스를 계획에 넣는다''',
    8: EX + '''cat /srv/lab/task.txt

# time_bucket_gapfill 이 빈 구간의 줄을 만들고 interpolate 가 앞뒤 값으로 채운다
psql -At -F' ' -c "
SELECT to_char(b, 'HH24:MI'), round(v::numeric, 2) FROM (
  SELECT time_bucket_gapfill('10 minutes', ts) AS b, interpolate(avg(temp)) AS v FROM readings
  WHERE device = 'd-3' AND ts >= timestamptz '2027-01-05 01:00:00+00' AND ts < timestamptz '2027-01-05 01:00:00+00' + interval '4 hours'
  GROUP BY b) x
ORDER BY b" > /srv/lab/filled.txt
cat /srv/lab/filled.txt

# 보간은 끊긴 구간 앞뒤에 값이 있어야 한다. 범위 처음이나 끝이 비면 interpolate 에 앞·뒤 값을 구하는 서브쿼리를 인자로 줄 수 있다''',
})

if __name__ == '__main__':
    preview(b)
