import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1708: NoSQL·시계열 단원 194(연속 집계·보존·압축) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1698 은 연속 집계 만들기·늦은 데이터 refresh·청크 버리기·압축이었다. 여기서는 연속 집계 위의 연속 집계(계층), 실시간 집계(materialized_only),
#   압축된 청크 고친 뒤 다시 압축하기(부분 압축 상태), 원본 7일·시간 요약 90일로 다운샘플링하는 정책 묶음.
# 실제로 확인한 것(2.32.3): 연속 집계는 기본 materialized_only = true. 압축 청크에 UPDATE 하면 chunk.status 가 9(압축 + 부분)이 되고 compress_chunk 로 다시 1.
#   압축 청크 UPDATE 에서 ts < '날짜'::date + 1 (date 계산) 조건은 UPDATE 0 이 된다(SELECT 는 맞음). timestamptz + interval 이나 리터럴은 된다.
#   timescaledb_information.jobs 의 hypertable_name 은 연속 집계 정책이면 뷰 이름, config 에 drop_after·start_offset 이 문자열로 있다.
# 정책은 now() 기준이라 채점은 정책의 설정(jobs.config)만 본다. 데이터는 고정 날짜.

DOCS = TS_DOCS + [{"title": "TimescaleDB 문서: Hierarchical continuous aggregates", "url": "https://docs.timescale.com/use-timescale/latest/continuous-aggregates/hierarchical-continuous-aggregates/"},
                  {"title": "TimescaleDB 문서: Real-time aggregates", "url": "https://docs.timescale.com/use-timescale/latest/continuous-aggregates/real-time-aggregates/"},
                  {"title": "TimescaleDB 문서: Data retention with continuous aggregates", "url": "https://docs.timescale.com/use-timescale/latest/data-retention/data-retention-with-continuous-aggregates/"}]

b = SetBuilder(1708, '시계열 운영 2: 집계 위의 집계, 실시간 집계, 압축 청크 고치기, 다운샘플링 정책',
               '시계열 데이터를 오래 운영할 때 쓰는 네 가지를 해 봅니다. 시간 요약 위에 일 요약을 쌓는 계층 연속 집계, 아직 요약되지 않은 최신 데이터까지 보여 주는 실시간 집계, '
               '압축된 지난 데이터를 고친 뒤 다시 압축하기, 원본은 짧게·요약은 길게 남기는 정책 묶음입니다.',
               'linux-nosql', 'NoSQL·시계열', 194, 25, '🗜️', DOCS, 1708)
b.use_case = '지표 저장소를 "원본 7일, 시간 요약 90일, 일 요약 몇 년" 처럼 운영하고, 대시보드 최신 구간이 비는 문제와 지난 데이터 정정을 직접 처리할 수 있어요.'

b.choice('대시보드의 마지막 한 시간이 빈 이유',
         '시간별 연속 집계를 1시간마다 refresh 하는데, 대시보드에서 가장 최근 구간이 늘 비어 있습니다. 원본 테이블에는 데이터가 있습니다. 가장 먼저 볼 것은?',
         '연속 집계는 이미 계산해 둔 것만 보여 줄 수도, 남은 부분을 원본에서 바로 계산해 붙일 수도 있습니다.',
         ['materialized_only 가 켜져 있는지 본다', '원본 테이블의 청크 간격을 줄인다', '연속 집계를 지우고 일반 뷰로 바꾼다', 'refresh 정책의 start_offset 을 늘린다'], 0,
         '`timescaledb.materialized_only = true`(2.13 부터 기본)면 refresh 된 구간만 보입니다. false 로 바꾸면 아직 계산되지 않은 최신 구간을 원본에서 바로 계산해 합쳐 줍니다(실시간 집계). '
         '대신 그 부분은 조회 때마다 계산하므로 refresh 간격이 너무 길면 느려집니다.')
b.choice('원본보다 요약을 오래 남길 때',
         '원본은 7일 뒤 지우고 시간 요약 연속 집계는 90일 남기려 합니다. 연속 집계 refresh 정책의 `start_offset` 을 30일로 두면?',
         'refresh 는 그 구간을 원본에서 다시 계산합니다.',
         ['원본이 지워진 구간을 다시 계산해 요약도 사라진다', '30일 전 원본을 보관 정책이 지우지 못한다', '요약이 30일 뒤 자동으로 원본으로 바뀐다', '아무 문제 없고 refresh 만 조금 느려진다'], 0,
         'refresh 창이 원본 보존 기간보다 넓으면, 원본이 이미 지워진 구간을 다시 계산해 그 구간 요약이 비게 됩니다. 그래서 start_offset 은 원본 보존 기간보다 짧게 둡니다(예: 3일). '
         '보존 정책을 연속 집계에도 따로 걸어 요약의 수명을 정합니다.')
b.choice('압축된 청크를 고치면',
         'TimescaleDB 2.x 에서 압축된 지난주 청크의 값 몇 개를 UPDATE 했습니다. 그 뒤 청크 상태는?',
         '고친 행이 들어 있던 압축 묶음은 어떻게 처리될까요?',
         ['고친 묶음만 풀려 일부 압축 상태가 된다', '청크 전체가 압축이 풀린 채로 남는다', '압축 청크라 UPDATE 가 거부된다', '바로 다시 압축되어 상태가 그대로다'], 0,
         '최근 버전은 압축 청크에 쓰기를 허용하고, 고친 행이 든 묶음을 풀어 비압축 영역에 둡니다. 청크는 "압축 + 부분" 상태가 되어 그 부분만큼 공간·조회 이점을 잃습니다. '
         '압축 정책이 다음에 돌 때나 `compress_chunk` 로 다시 압축하면 정리됩니다.')
b.fill('시간 요약 위에 일 요약 쌓기',
       '시간별 연속 집계 `metrics_hourly(bucket, host, total, peak)` 위에 일별 연속 집계를 만듭니다. 빈칸을 채우세요.',
       '연속 집계를 만드는 옵션과, 아래 요약의 합계를 다시 합치는 함수입니다.',
       "CREATE MATERIALIZED VIEW metrics_daily WITH (timescaledb.{0}) AS\nSELECT time_bucket('1 day', bucket) AS day, host, {1}(total) AS total, max(peak) AS peak\nFROM metrics_hourly GROUP BY day, host;",
       ['continuous', 'sum', 'materialized', 'avg', 'compress', 'count'], [0, 1],
       '계층 연속 집계(2.9+)는 연속 집계를 원본처럼 씁니다. 합계는 다시 sum, 최댓값은 max 로 합칠 수 있지만, 평균은 평균의 평균이 틀리므로 아래 단계에 sum 과 count 를 두고 위에서 나눕니다. '
       '위 단계의 버킷은 아래 버킷의 배수여야 합니다.')

# ---- 실습 1: 계층 연속 집계
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE metrics(ts timestamptz NOT NULL, host text NOT NULL, reqs int NOT NULL, latency int NOT NULL);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, h, (random() * 100)::int, 20 + (random() * 400)::int
FROM generate_series('2026-12-01'::timestamptz, '2026-12-05 23:55', INTERVAL '5 minutes') t, unnest(ARRAY['web-1', 'web-2', 'web-3']) h;
CREATE MATERIALIZED VIEW metrics_hourly WITH (timescaledb.continuous) AS
SELECT time_bucket('1 hour', ts) AS bucket, host, sum(reqs) AS total, max(latency) AS peak FROM metrics GROUP BY bucket, host WITH NO DATA;
CALL refresh_continuous_aggregate('metrics_hourly', '2026-11-30', '2026-12-07');
'''
ISCA = "SELECT count(*) FROM timescaledb_information.continuous_aggregates WHERE view_name = 'metrics_daily' AND view_definition ILIKE '%metrics_hourly%'"
DIFF1 = ("SELECT count(*) FROM (SELECT time_bucket('1 day', ts) AS day, host, sum(reqs) AS total, max(latency) AS peak FROM metrics GROUP BY 1, 2 "
         "EXCEPT SELECT day, host, total, peak FROM metrics_daily) x")
CNT1 = "SELECT count(*) FROM metrics_daily"
b.nt('시간 요약 위에 일 요약 연속 집계 쌓기',
     TS_NOTE + '\n\n원본 `metrics(ts, host, reqs, latency)` 위에 시간별 연속 집계 `metrics_hourly(bucket, host, total, peak)` 가 있습니다(total 은 요청 합, peak 는 최대 지연). '
     '원본을 다시 읽지 않도록 **metrics_hourly 위에** 일별 연속 집계 `metrics_daily(day, host, total, peak)` 를 만들고 채우세요. 열 이름은 이대로, day 는 UTC 하루입니다.',
     '`CREATE MATERIALIZED VIEW metrics_daily WITH (timescaledb.continuous) AS SELECT time_bucket(\'1 day\', bucket) AS day, host, sum(total) AS total, max(peak) AS peak FROM metrics_hourly GROUP BY day, host;` '
     '처음 만들 때 WITH NO DATA 를 쓰면 `CALL refresh_continuous_aggregate(...)` 로 채워야 합니다.',
     "psql -c \"CREATE MATERIALIZED VIEW metrics_daily WITH (timescaledb.continuous) AS SELECT time_bucket('1 day', bucket) AS day, host, sum(total) AS total, max(peak) AS peak FROM metrics_hourly GROUP BY day, host\"\n"
     'psql -c "SELECT * FROM metrics_daily ORDER BY day, host LIMIT 6"\n\n'
     '# 일 요약을 시간 요약에서 계산하면 원본(5분 x 3대 x 5일)이 아니라 시간 요약 행만 읽는다. 원본 보존 기간이 짧아도 일 요약은 시간 요약에서 다시 계산할 수 있다',
     ts_setup(SQL1),
     [chk('metrics_daily 가 metrics_hourly 위의 연속 집계다', f'[ "$({q(ISCA)})" = 1 ]'),
      chk('일별 값이 원본으로 계산한 것과 같다', f'[ "$({q(DIFF1)})" = 0 ] && [ "$({q(CNT1)})" = 15 ]')])

# ---- 실습 2: 실시간 집계
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE orders(ts timestamptz NOT NULL, amount int NOT NULL);
SELECT create_hypertable('orders', by_range('ts', INTERVAL '1 day'));
INSERT INTO orders SELECT '2026-12-01'::timestamptz + make_interval(secs => (random() * 86400 * 2)::int), 1000 + (random() * 9000)::int FROM generate_series(1, 3000);
CREATE MATERIALIZED VIEW orders_hourly WITH (timescaledb.continuous) AS
SELECT time_bucket('1 hour', ts) AS bucket, count(*) AS n, sum(amount) AS total FROM orders GROUP BY bucket WITH NO DATA;
CALL refresh_continuous_aggregate('orders_hourly', '2026-11-30', '2026-12-03');
-- refresh 뒤에 들어온 주문(아직 요약되지 않음)
INSERT INTO orders SELECT '2026-12-03'::timestamptz + make_interval(secs => (random() * 3600 * 5)::int), 1000 + (random() * 9000)::int FROM generate_series(1, 400);
'''
MAT2 = ("SELECT 'SELECT count(*) || chr(32) || coalesce(sum(n), 0) FROM ' || quote_ident(materialization_hypertable_schema) || '.' || quote_ident(materialization_hypertable_name) "
        "FROM timescaledb_information.continuous_aggregates WHERE view_name = 'orders_hourly'")
AFTER2 = f'psql -At -c "$({q(MAT2)})" > /var/tmp/.lab_mat\n[ -s /var/tmp/.lab_mat ]\n'
OPT2 = "SELECT materialized_only FROM timescaledb_information.continuous_aggregates WHERE view_name = 'orders_hourly'"
DIFF2 = ("SELECT count(*) FROM (SELECT time_bucket('1 hour', ts) AS bucket, count(*) AS n, sum(amount) AS total FROM orders GROUP BY 1 "
         "EXCEPT SELECT bucket, n, total FROM orders_hourly) x")
b.nt('refresh 없이 최신 구간까지 보이게',
     TS_NOTE + '\n\n시간별 연속 집계 `orders_hourly(bucket, n, total)` 는 12월 3일 전까지만 refresh 되었고, 그 뒤 들어온 12월 3일 주문은 대시보드(`SELECT * FROM orders_hourly`)에 보이지 않습니다.\n\n'
     '**refresh 를 하지 않고** 연속 집계 설정만 바꿔, `orders_hourly` 를 조회하면 아직 요약되지 않은 최신 주문까지 포함된 결과가 나오게 하세요.',
     '연속 집계에는 "계산해 둔 구간만 보여 줄지" 를 정하는 옵션이 있습니다. `timescaledb_information.continuous_aggregates` 의 열과 `ALTER MATERIALIZED VIEW` 문서를 찾아보세요.',
     'psql -c "ALTER MATERIALIZED VIEW orders_hourly SET (timescaledb.materialized_only = false)"\n'
     "psql -c \"SELECT * FROM orders_hourly WHERE bucket >= '2026-12-03' ORDER BY bucket\"\n\n"
     '# 계산해 둔 구간은 요약에서, 그 뒤(워터마크 이후)는 원본에서 바로 계산해 합친다. 요약 테이블(머티리얼라이즈된 행)은 그대로다',
     ts_setup(SQL2, after=AFTER2),
     [chk('연속 집계 설정이 바뀌었다', f'[ "$({q(OPT2)})" = f ]'),
      chk('조회 결과가 원본 전체와 같다', f'[ "$({q(DIFF2)})" = 0 ]'),
      chk('refresh 는 하지 않았다(요약 테이블 그대로)', '[ -s /var/tmp/.lab_mat ] && [ "$(psql -At -c "$(' + q(MAT2) + ')")" = "$(cat /var/tmp/.lab_mat)" ]')])

# ---- 실습 3: 압축 청크 고치고 다시 압축
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE readings(ts timestamptz NOT NULL, sensor text NOT NULL, temp double precision NOT NULL);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings SELECT t, s, round((15 + random() * 10)::numeric, 1)
FROM generate_series('2026-12-01'::timestamptz, '2026-12-06 23:59', INTERVAL '1 minute') t, unnest(ARRAY['s1', 's2', 's3', 's4']) s;
ALTER TABLE readings SET (timescaledb.compress, timescaledb.compress_segmentby = 'sensor', timescaledb.compress_orderby = 'ts');
SELECT count(compress_chunk(c)) FROM show_chunks('readings', older_than => '2026-12-06'::timestamptz) c;
CREATE TABLE readings_before AS SELECT * FROM readings;
'''
AFTER3 = r'''D=$(( 2 + RANDOM % 4 )); S=s$(( 1 + RANDOM % 4 ))
echo "sensor=$S day=2026-12-0$D offset=+3.5" > /srv/lab/incident.txt
echo "$S 2026-12-0$D" > /var/tmp/.lab_inc
'''
FIX3 = ("SELECT count(*) FROM readings r JOIN readings_before b USING (ts, sensor) WHERE "
        "CASE WHEN r.sensor = '$S' AND r.ts >= '$D' AND r.ts < '$D'::date + 1 THEN abs(r.temp - (b.temp - 3.5)) > 1e-9 ELSE r.temp <> b.temp END")
CHK3A = ('read S D < /var/tmp/.lab_inc && [ -n "$D" ] && '
         f'[ "$({q(FIX3)})" = 0 ] && [ "$({q("SELECT count(*) FROM readings")})" = "$({q("SELECT count(*) FROM readings_before")})" ]')
PART3 = ("SELECT count(*) FILTER (WHERE c.status & 8 <> 0) || ' ' || count(*) FILTER (WHERE c.status & 1 = 1) FROM _timescaledb_catalog.chunk c "
         "JOIN _timescaledb_catalog.hypertable h ON h.id = c.hypertable_id WHERE h.table_name = 'readings'")
b.nt('압축된 지난 데이터를 고치고 다시 압축하기',
     TS_NOTE + '\n\n센서 하이퍼테이블 `readings(ts, sensor, temp)` 의 12-06 이전 청크는 압축되어 있습니다. 센서 하나가 하루 동안 **3.5도 높게** 잘못 쟀다는 보고가 왔습니다(`/srv/lab/incident.txt`).\n'
     '1. 그 센서의 그날(UTC 하루) 값을 모두 3.5 내려 고치세요. 다른 값은 그대로. UPDATE 뒤 찍히는 행 수(`UPDATE n`)가 하루치(1440)인지 꼭 확인하세요.\n'
     '2. 고친 뒤 **부분 압축 상태로 남은 청크가 없게** 다시 압축하세요(압축돼 있던 청크는 모두 압축 상태여야 합니다).\n\n'
     '청크 상태는 `_timescaledb_catalog.chunk` 의 `status`(1 압축, 8 부분 압축 비트)로 볼 수 있습니다.',
     '압축 청크에도 UPDATE 가 됩니다. 시간 조건은 `ts >= \'날짜\' AND ts < \'날짜\'::timestamptz + interval \'1 day\'` 처럼 쓰세요(이 버전에서 `\'날짜\'::date + 1` 처럼 date 로 계산한 조건은 압축 청크에서 0행을 고치는 것을 확인했습니다). 그 뒤 `SELECT compress_chunk(c) FROM show_chunks(\'readings\', older_than => \'2026-12-06\'::timestamptz) c;` 로 다시 압축하세요(이미 다 압축된 청크는 알림만 나옵니다).',
     'eval $(sed "s/ /\\n/g" /srv/lab/incident.txt | grep -E "^(sensor|day)=")\n'
     "psql -c \"UPDATE readings SET temp = temp - 3.5 WHERE sensor = '$sensor' AND ts >= '$day' AND ts < '$day'::timestamptz + interval '1 day'\"\n"
     "psql -c \"SELECT c.relid, c.status FROM _timescaledb_catalog.chunk c JOIN _timescaledb_catalog.hypertable h ON h.id = c.hypertable_id WHERE h.table_name = 'readings'\"\n"
     "psql -c \"SELECT compress_chunk(c) FROM show_chunks('readings', older_than => '2026-12-06'::timestamptz) c\"\n\n"
     '# 압축 청크를 고치면 그 묶음이 풀려 "부분 압축" 이 된다. 정정이 잦은 구간은 압축을 늦추고(compress_after 를 길게), 큰 정정은 모아서 한 번에 하고 다시 압축한다',
     ts_setup(SQL3, after=AFTER3),
     [chk('그날 그 센서 값만 3.5 내려갔다', CHK3A),
      chk('부분 압축 청크가 없고 지난 청크 5개가 압축돼 있다', f'[ "$({q(PART3)})" = "0 5" ]')])

# ---- 실습 4: 다운샘플링 정책 묶음
SQL4 = r'''CREATE TABLE metrics(ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
CREATE MATERIALIZED VIEW metrics_hourly WITH (timescaledb.continuous) AS
SELECT time_bucket('1 hour', ts) AS bucket, host, avg(cpu) AS cpu FROM metrics GROUP BY bucket, host WITH NO DATA;
'''
JOBS = ("SELECT string_agg(x, ' ' ORDER BY x) FROM ("
        "SELECT CASE WHEN proc_name = 'policy_retention' AND hypertable_name = 'metrics' AND (config->>'drop_after')::interval = INTERVAL '7 days' THEN 'raw7' "
        "WHEN proc_name = 'policy_retention' AND hypertable_name = 'metrics_hourly' AND (config->>'drop_after')::interval = INTERVAL '90 days' THEN 'hour90' "
        "WHEN proc_name = 'policy_refresh_continuous_aggregate' AND hypertable_name = 'metrics_hourly' AND (config->>'start_offset')::interval < INTERVAL '7 days' "
        "AND (config->>'end_offset')::interval >= INTERVAL '1 hour' AND (config->>'end_offset')::interval < (config->>'start_offset')::interval THEN 'refresh' "
        "ELSE 'other:' || proc_name END AS x FROM timescaledb_information.jobs WHERE job_id >= 1000) j")
b.nt('원본 7일, 시간 요약 90일로 남기는 정책',
     TS_NOTE + '\n\n원본 `metrics` 와 시간별 연속 집계 `metrics_hourly` 가 있습니다(정책 없음). 저장 공간을 줄이려 이렇게 운영하기로 했습니다.\n'
     '- 원본 `metrics` 는 **7일**이 지나면 지운다.\n- `metrics_hourly` 는 **90일**이 지나면 지운다.\n'
     '- `metrics_hourly` 는 정책으로 자동 refresh 한다. 이때 원본이 지워진 구간을 다시 계산해 요약이 사라지지 않게 **start_offset 을 7일보다 짧게**, 끝은 진행 중인 구간을 빼도록 **end_offset 을 1시간 이상**으로 둔다.\n\n'
     '정책은 이 세 개만 있어야 합니다.',
     '`add_retention_policy(\'테이블 또는 연속 집계\', INTERVAL \'...\')`, `add_continuous_aggregate_policy(\'metrics_hourly\', start_offset => ..., end_offset => ..., schedule_interval => ...)`. '
     '확인은 `SELECT proc_name, hypertable_name, config FROM timescaledb_information.jobs WHERE job_id >= 1000;`.',
     "psql -c \"SELECT add_retention_policy('metrics', INTERVAL '7 days')\"\n"
     "psql -c \"SELECT add_retention_policy('metrics_hourly', INTERVAL '90 days')\"\n"
     "psql -c \"SELECT add_continuous_aggregate_policy('metrics_hourly', start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '30 minutes')\"\n"
     'psql -c "SELECT proc_name, hypertable_name, config FROM timescaledb_information.jobs WHERE job_id >= 1000"\n\n'
     '# 원본 보존 7일 > refresh 창 3일 이어야 요약이 지워지지 않는다. 일 요약을 몇 년 두려면 시간 요약 위에 일 요약 연속 집계를 쌓고 그 위에도 보존 정책을 건다',
     ts_setup(SQL4),
     [chk('정책이 원본 7일·요약 90일·안전한 refresh 세 개다', f'[ "$({q(JOBS)})" = "hour90 raw7 refresh" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: EX + '''cat /srv/lab/incident.txt

# 하루치 1440행이 바뀌는지 UPDATE 뒤의 수를 본다
psql -c "UPDATE readings SET temp = temp - 3.5 WHERE sensor = 's2' AND ts >= timestamptz '2026-12-02 00:00+00' AND ts < timestamptz '2026-12-02 00:00+00' + interval '1 day'"

# 고친 청크의 status 가 부분 압축(9 = 1 + 8)으로 바뀌었다. 0 인 줄은 압축하지 않은 청크다
psql -c "SELECT relid, status FROM _timescaledb_catalog.chunk ORDER BY id"

# 압축돼 있던 구간을 다시 압축한다. 이미 압축된 청크는 그대로 지나간다
psql -c "SELECT compress_chunk(c) FROM show_chunks('readings', older_than => timestamptz '2026-12-06 00:00+00') c"

# 압축 청크를 고치면 그 묶음이 풀려 "부분 압축" 이 된다. 정정이 잦은 구간은 압축을 늦추고(compress_after 를 길게), 큰 정정은 모아서 한 번에 하고 다시 압축한다''',
})

if __name__ == '__main__':
    preview(b)
