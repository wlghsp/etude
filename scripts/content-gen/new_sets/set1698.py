import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1698: NoSQL·시계열 단원 194(연속 집계·다운샘플링·보존·압축) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-nosql: ts_setup(tsdb-lab-start, DB 시간대 UTC). 데이터는 고정 날짜(2026-12-01~)에 setseed 난수. now() 에 기대지 않는다.
# 실제로 확인한 것(TimescaleDB 2.32.3, PG17): 연속 집계 기본값 materialized_only = true 라, 이미 집계한 구간에 늦게 들어온 행은 refresh 전까지 안 보인다.
#   refresh_continuous_aggregate(뷰, 시작, 끝) 으로 그 구간을 다시 집계한다. ALTER TABLE ... SET (timescaledb.compress, compress_segmentby, compress_orderby) 와
#   compress_chunk(show_chunks(older_than => ...)) 가 동작하고(2.18 부터 columnstore 라는 새 이름도 있음), drop_chunks(older_than => 시각) 은 지운 청크 수를 돌려준다.
#   add_retention_policy 는 jobs 의 config 에 drop_after 를 남긴다. 10일치 1분 간격 4대 데이터 압축 368kB → 192kB.

DOCS = TS_DOCS[:1] + [{"title": "TimescaleDB 문서: Continuous aggregates", "url": "https://docs.timescale.com/use-timescale/latest/continuous-aggregates/"},
                      {"title": "TimescaleDB 문서: Data retention", "url": "https://docs.timescale.com/use-timescale/latest/data-retention/"},
                      {"title": "TimescaleDB 문서: Compression (hypercore)", "url": "https://docs.timescale.com/use-timescale/latest/compression/"}]

# 4대 × 10일 × 1분 간격 지표. 하이퍼테이블 청크 1일
BASE = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision, mem double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics
SELECT t, h, round((20 + random() * 60)::numeric, 1), round((30 + random() * 50)::numeric, 1)
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-10 23:59+00', interval '1 minute') t,
     unnest(ARRAY['api-1', 'api-2', 'db-1', 'web-1']) h;
ANALYZE metrics;
'''

b = SetBuilder(1698, '시계열 운영 1: 연속 집계, 늦게 온 데이터, 보존 정책, 압축',
               '쌓이기만 하는 시계열 데이터를 오래 운영하는 방법을 TimescaleDB 로 해 봅니다. 시간 단위 요약을 미리 계산해 두는 연속 집계를 만들고, '
               '늦게 들어온 값 때문에 틀린 요약을 다시 계산하고, 오래된 원본을 청크 단위로 버리고, 지난 데이터를 열 방향으로 압축합니다.',
               'linux-nosql', 'NoSQL·시계열', 194, 20, '🗜️', DOCS, 1698)
b.use_case = '지표·센서 데이터가 몇 달치 쌓여도 대시보드가 빠르고 디스크가 버티도록, 요약 테이블·보존 기간·압축 정책을 직접 설계하고 걸 수 있어요.'

b.choice('연속 집계가 일반 구체화 뷰와 다른 점',
         'PostgreSQL 의 일반 구체화 뷰(MATERIALIZED VIEW)로 시간별 평균을 만들어 두면 REFRESH 할 때마다 전체를 다시 계산합니다. TimescaleDB 연속 집계는?',
         '새 데이터는 대부분 최근 구간에만 들어옵니다.',
         ['바뀐 구간만 골라 다시 집계한다', '원본이 바뀌는 즉시 트리거로 모든 행을 다시 계산한다', '집계 결과를 저장하지 않고 매번 원본에서 계산한다', '원본 테이블을 지우고 집계 결과로 바꿔 놓는다'], 0,
         '연속 집계는 원본의 어느 구간이 바뀌었는지 기록해 두었다가 refresh 때 그 구간만 다시 계산합니다(증분). 그래서 몇 달치 데이터라도 갱신 비용이 작습니다. '
         '갱신 주기와 범위는 `add_continuous_aggregate_policy` 로 정합니다.')
b.choice('DELETE 대신 청크를 버리는 이유',
         '90일이 지난 지표를 지우려고 매일 밤 `DELETE FROM metrics WHERE ts < now() - interval \'90 days\'` 를 돌렸더니 오래 걸리고 디스크도 바로 줄지 않았습니다. TimescaleDB 에서 권하는 방법은?',
         '하이퍼테이블은 시간 구간별 청크(자식 테이블)로 나뉘어 있습니다.',
         ['오래된 청크를 drop_chunks 로 통째로 버린다', 'DELETE 뒤에 VACUUM FULL 을 매일 돌린다', 'ts 에 인덱스를 하나 더 만들어 DELETE 를 빠르게 한다', '지울 행을 표시하는 열을 두고 조회에서 거른다'], 0,
         '`drop_chunks` 는 범위가 통째로 지난 청크(테이블)를 DROP 하므로 행 단위 삭제·WAL·VACUUM 이 없고 디스크가 바로 돌아옵니다. '
         '`add_retention_policy` 로 걸어 두면 백그라운드 작업이 주기적으로 버립니다. 청크 간격이 하루면 하루 단위로 버려집니다.')
b.choice('압축할 때 segmentby',
         '`metrics(ts, host, cpu)` 를 압축하며 `compress_segmentby = \'host\'` 를 주었습니다. 이 설정의 효과로 맞는 것은?',
         '압축된 청크는 여러 행을 열 방향 묶음으로 저장합니다. 묶음을 무엇으로 나눌지 정하는 설정입니다.',
         ['host 별 묶음이라 조건에 맞는 묶음만 푼다', 'host 열만 압축하고 나머지 열은 그대로 둔다', 'host 마다 하이퍼테이블을 따로 만든다', '같은 host 의 중복 행을 하나로 합친다'], 0,
         '같은 segmentby 값의 행이 한 묶음(보통 최대 1,000행)으로 열 방향 저장됩니다. `WHERE host = \'api-1\'` 은 해당 묶음만 풀어 읽어 빠릅니다. '
         '자주 거르는 열(기기 id·호스트)을 segmentby 로, 시간을 orderby 로 두는 것이 보통입니다. 압축된 청크는 쓰기가 느리므로 지난 구간만 압축합니다.')
b.fill('정책 걸기',
       '시간별 요약을 30분마다 갱신하고, 원본은 90일 지나면 버리는 정책입니다. 빈칸을 채우세요.',
       '연속 집계 갱신 정책 함수와 보존 정책 함수입니다.',
       "SELECT {0}('metrics_hourly',\n  start_offset => INTERVAL '3 hours', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '30 minutes');\n\n"
       "SELECT {1}('metrics', drop_after => INTERVAL '90 days');",
       ['add_continuous_aggregate_policy', 'add_retention_policy', 'refresh_continuous_aggregate', 'drop_chunks', 'add_compression_policy', 'add_job'], [0, 1],
       '`add_continuous_aggregate_policy` 는 [now - start_offset, now - end_offset) 구간을 schedule_interval 마다 다시 집계합니다. end_offset 을 두면 아직 들어오는 중인 최근 구간은 건드리지 않습니다. '
       '`add_retention_policy` 는 drop_after 보다 오래된 청크를 주기적으로 버립니다. `refresh_continuous_aggregate`·`drop_chunks` 는 한 번만 실행하는 함수입니다.')

# ---- 실습 1: 연속 집계 만들기
CAGG = q("SELECT count(*) FROM timescaledb_information.continuous_aggregates WHERE view_name = 'metrics_hourly' AND hypertable_name = 'metrics'")
CHK1 = ('H=$(cat /srv/lab/hour.txt); '
        '[ "$(' + q("SELECT count(*) FROM metrics_hourly") + ')" = 960 ] && '
        '[ "$(tr -d "[:space:]" < /srv/lab/top.txt)" = "$(psql -At -c "SELECT host FROM metrics WHERE ts >= \'$H\' AND ts < timestamptz \'$H\' + interval \'1 hour\' GROUP BY host ORDER BY max(cpu) DESC, host LIMIT 1")" ]')
COLS1 = ('H=$(cat /srv/lab/hour.txt); [ "$(psql -At -c "SELECT count(*) FROM metrics_hourly h JOIN (SELECT host, avg(cpu) a, max(cpu) m FROM metrics '
         'WHERE ts >= \'$H\' AND ts < timestamptz \'$H\' + interval \'1 hour\' GROUP BY host) r USING (host) '
         'WHERE h.bucket = \'$H\' AND abs(h.avg_cpu - r.a) < 0.001 AND h.max_cpu = r.m")" = 4 ]')
b.nt('시간별 요약을 연속 집계로 만들기',
     TS_NOTE + '\n\n하이퍼테이블 `metrics(ts, host, cpu, mem)` 에 서버 4대의 1분 간격 지표 10일치(2026-12-01 ~ 12-10)가 있습니다.\n'
     '1. 연속 집계 `metrics_hourly` 를 만드세요: 1시간 구간(`bucket`)·host 별 `avg(cpu)`(이름 `avg_cpu`)와 `max(cpu)`(이름 `max_cpu`).\n'
     '2. 10일 전체가 집계되게 채우세요(행 960개 = 240시간 × 4대).\n'
     '3. 연속 집계로 `/srv/lab/hour.txt` 의 시각(UTC 정시)에 `max_cpu` 가 가장 높은 host 를 `/srv/lab/top.txt` 에 적으세요(같으면 이름순 앞).',
     '`CREATE MATERIALIZED VIEW 이름 WITH (timescaledb.continuous) AS SELECT time_bucket(...) ... GROUP BY ... WITH NO DATA;` 로 만들고 '
     "`CALL refresh_continuous_aggregate('이름', '시작', '끝');` 으로 채웁니다(WITH DATA 로 만들면 만들면서 채움).",
     "psql -c \"CREATE MATERIALIZED VIEW metrics_hourly WITH (timescaledb.continuous) AS\n"
     "  SELECT time_bucket('1 hour', ts) AS bucket, host, avg(cpu) AS avg_cpu, max(cpu) AS max_cpu\n"
     "  FROM metrics GROUP BY bucket, host WITH NO DATA\"\n"
     "psql -c \"CALL refresh_continuous_aggregate('metrics_hourly', '2026-12-01', '2026-12-11')\"\n"
     'H=$(cat /srv/lab/hour.txt)\n'
     "psql -At -c \"SELECT host FROM metrics_hourly WHERE bucket = '$H' ORDER BY max_cpu DESC, host LIMIT 1\" > /srv/lab/top.txt\ncat /srv/lab/top.txt\n\n"
     '# 대시보드는 원본 57,600행 대신 요약 960행을 읽는다. 원본을 지워도(보존 정책) 요약은 남길 수 있다',
     ts_setup(BASE, after="psql -At -c \"SELECT to_char(timestamptz '2026-12-01 00:00+00' + interval '1 hour' * $(( RANDOM % 240 )), 'YYYY-MM-DD HH24:00+00')\" > /srv/lab/hour.txt\n"),
     [chk('metrics 위의 연속 집계 metrics_hourly 가 있다', f'[ "$({CAGG})" = 1 ]'),
      chk('10일이 모두 집계됐고 답이 맞다', CHK1),
      chk('열 bucket·avg_cpu·max_cpu 가 원본과 맞다', COLS1)])

# ---- 실습 2: 늦게 들어온 데이터
SQL2 = BASE + r'''
CREATE MATERIALIZED VIEW metrics_hourly WITH (timescaledb.continuous) AS
  SELECT time_bucket('1 hour', ts) AS bucket, host, avg(cpu) AS avg_cpu, max(cpu) AS max_cpu, count(*) AS n
  FROM metrics GROUP BY bucket, host WITH NO DATA;
CALL refresh_continuous_aggregate('metrics_hourly', '2026-12-01', '2026-12-11');
-- 수집기가 막혔다가 몇 시간 늦게 보낸 값(이미 집계된 구간)
INSERT INTO metrics SELECT timestamptz '2026-12-01 00:00+00' + interval '1 hour' * :lh + interval '1 minute' * g + interval '30 seconds', :'lhost', 95 + g % 5, 50
FROM generate_series(0, 19) g;
'''
CHK2 = ('LH=$(cat /var/tmp/.lab_late); '
        '[ "$(psql -At -c "SELECT n FROM metrics_hourly WHERE bucket = \'$LH\' AND host = \'$(cat /var/tmp/.lab_host)\'")" = 80 ] && '
        '[ "$(tr -d "[:space:]" < /srv/lab/max.txt)" = "$(psql -At -c "SELECT max(cpu) FROM metrics WHERE ts >= \'$LH\' AND ts < timestamptz \'$LH\' + interval \'1 hour\' AND host = \'$(cat /var/tmp/.lab_host)\'")" ]')
b.nt('늦게 들어온 값이 빠진 요약 고치기',
     TS_NOTE + '\n\n`metrics` 와 연속 집계 `metrics_hourly`(1시간·host 별 `avg_cpu`, `max_cpu`, 행 수 `n`)가 있고 10일치가 이미 집계돼 있습니다. '
     '그런데 수집기 하나가 막혔다가 지난 시간의 값을 **늦게** 보냈습니다. 원본에는 들어갔지만 요약에는 아직 안 보입니다.\n\n'
     '`/srv/lab/late.txt` 의 host·시각(UTC 정시) 구간이 그 구간입니다.\n'
     '1. 요약의 그 구간을 원본과 맞게 다시 계산하세요(10일 전체를 다시 만들지 말고, 필요한 구간만).\n'
     '2. 고친 요약에서 그 host·구간의 `max_cpu` 를 `/srv/lab/max.txt` 에 숫자만 적으세요.',
     '이 연속 집계는 이미 집계한 결과만 보여 줍니다(`materialized_only`). 원본에서 그 구간의 행 수를 세어 요약의 `n` 과 비교해 보세요. 다시 계산하는 프로시저에 구간을 줄 수 있습니다.',
     'read -r HOST LH < /srv/lab/late.txt\n'
     "psql -c \"SELECT n, max_cpu FROM metrics_hourly WHERE bucket = '$LH' AND host = '$HOST'\"   # n 60, 늦은 값 없음\n"
     "psql -c \"SELECT count(*), max(cpu) FROM metrics WHERE ts >= '$LH' AND ts < timestamptz '$LH' + interval '1 hour' AND host = '$HOST'\"   # 80\n"
     "psql -c \"CALL refresh_continuous_aggregate('metrics_hourly', timestamptz '$LH', timestamptz '$LH' + interval '1 hour')\"\n"
     "psql -At -c \"SELECT max_cpu FROM metrics_hourly WHERE bucket = '$LH' AND host = '$HOST'\" > /srv/lab/max.txt\ncat /srv/lab/max.txt\n\n"
     '# 정책의 start_offset 이 늦게 오는 데이터를 덮을 만큼 길어야 자동으로 고쳐진다. materialized_only = false(실시간 집계)면 아직 집계 안 된 최근 구간만 원본에서 더해 준다',
     ts_setup(SQL2, vars={'lh': '"$LH_I"', 'lhost': '"$LHOST"'},
              body='LH_I=$(( 24 + RANDOM % 200 )); LHOST=$(shuf -n1 -e api-1 api-2 db-1 web-1)\n',
              after='psql -At -c "SELECT to_char(timestamptz \'2026-12-01 00:00+00\' + interval \'1 hour\' * $LH_I, \'YYYY-MM-DD HH24:00+00\')" > /var/tmp/.lab_late\n'
                    'echo $LHOST > /var/tmp/.lab_host; echo "$LHOST $(cat /var/tmp/.lab_late)" > /srv/lab/late.txt\n'),
     [chk('그 구간의 요약이 원본 80행을 반영한다', CHK2)])

# ---- 실습 3: 보존 — 청크 단위로 버리고 정책 걸기
CHK3_OLD = q("SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' AND range_end <= timestamptz '$(cat /var/tmp/.lab_cut)'")
CHK3_KEEP = ('[ "$(' + q("SELECT count(*) FROM metrics WHERE ts >= timestamptz '$(cat /var/tmp/.lab_cut)'") + ')" = "$(cat /var/tmp/.lab_keep)" ] && '
             '[ "$(' + q("SELECT count(*) FROM metrics WHERE ts < timestamptz '$(cat /var/tmp/.lab_cut)'") + ')" = 0 ]')
CHK3_POL = q("SELECT count(*) FROM timescaledb_information.jobs WHERE proc_name = 'policy_retention' AND hypertable_name = 'metrics' AND (config->>'drop_after')::interval = interval '30 days'")
b.nt('오래된 지표를 청크째 버리고 보존 정책 걸기',
     TS_NOTE + '\n\n`metrics`(청크 1일)에 2036년 12월 1~10일 지표가 있습니다(보존 정책이 지금 시각 기준으로 돌아도 실습 데이터를 건드리지 않게 먼 미래 날짜로 두었습니다). 디스크가 모자라 `/srv/lab/cut.txt` 의 시각(UTC 자정) **이전** 데이터를 지금 바로 버려야 합니다.\n'
     '1. 그 이전 데이터를 **행 단위 DELETE 없이** 청크째 버리세요. 그 이후 데이터는 한 행도 잃으면 안 됩니다.\n'
     '2. 앞으로는 30일 지난 데이터가 자동으로 버려지도록 `metrics` 에 보존 정책을 거세요.',
     "`SELECT show_chunks('metrics', older_than => 시각)` 으로 버려질 청크를 먼저 보고, 같은 인자로 `drop_chunks` 를 부르세요. 정책 목록은 `timescaledb_information.jobs` 에 있습니다.",
     'C=$(cat /srv/lab/cut.txt)\n'
     "psql -c \"SELECT show_chunks('metrics', older_than => timestamptz '$C')\"\n"
     "psql -c \"SELECT drop_chunks('metrics', older_than => timestamptz '$C')\"\n"
     "psql -c \"SELECT add_retention_policy('metrics', drop_after => INTERVAL '30 days')\"\n"
     "psql -c \"SELECT job_id, proc_name, config FROM timescaledb_information.jobs WHERE hypertable_name = 'metrics'\"\n\n"
     '# 청크 범위가 cut 에 딱 맞아 남는 데이터 손실이 없다. cut 이 하루 중간이면 그 청크는 통째로 남는다(청크 단위로만 버린다)',
     ts_setup(BASE.replace('2026-12-', '2036-12-'), after=r'''D=$(( 2 + RANDOM % 5 )); C="2036-12-0${D} 00:00:00+00"; echo "$C" > /srv/lab/cut.txt; echo "$C" > /var/tmp/.lab_cut
psql -At -c "SELECT count(*) FROM metrics WHERE ts >= timestamptz '$C'" > /var/tmp/.lab_keep
'''),
     [chk('cut 이전 청크가 없어졌다', f'[ "$({CHK3_OLD})" = 0 ]'),
      chk('cut 이후 데이터는 그대로이고 이전 데이터는 없다', CHK3_KEEP),
      chk('30일 보존 정책이 걸렸다', f'[ "$({CHK3_POL})" = 1 ]')])

# ---- 실습 4: 지난 청크 압축
SEG = q("SELECT count(*) FROM timescaledb_information.compression_settings WHERE hypertable_name = 'metrics' AND attname = 'host' AND segmentby_column_index = 1")
ORD = q("SELECT count(*) FROM timescaledb_information.compression_settings WHERE hypertable_name = 'metrics' AND attname = 'ts' AND orderby_column_index = 1 AND orderby_asc = false")
CMP = ('[ "$(' + q("SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' AND is_compressed AND range_end <= timestamptz '2026-12-08'") + ')" = 7 ] && '
       '[ "$(' + q("SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' AND is_compressed AND range_start >= timestamptz '2026-12-08'") + ')" = 0 ]')
ROWS = '[ "$(' + q("SELECT count(*) FROM metrics") + ')" = 57600 ]'
RATIO = ('R=$(' + q("SELECT round(before_compression_total_bytes::numeric / after_compression_total_bytes, 1) FROM hypertable_compression_stats('metrics')") + '); '
         '[ -n "$R" ] && awk -v a="$(tr -d "[:space:]" < /srv/lab/ratio.txt)" -v r="$R" \'BEGIN{exit !(a != "" && a - r < 0.15 && r - a < 0.15)}\'')
b.nt('지난 일주일을 압축하기',
     TS_NOTE + '\n\n`metrics`(청크 1일, 12월 1~10일)의 지난 데이터를 압축하려 합니다. 조회는 대부분 `WHERE host = ...` 에 최근순입니다.\n'
     '1. 압축 설정: 묶는 열(segmentby)은 `host`, 묶음 안 정렬(orderby)은 `ts` 내림차순.\n'
     '2. **12월 8일 0시(UTC) 이전** 청크만 압축하세요(8일 이후는 아직 쓰이는 중이라 그대로).\n'
     '3. 압축된 청크 전체(하이퍼테이블 통계 기준)의 압축 전 크기 ÷ 압축 후 크기를 소수 첫째 자리까지 `/srv/lab/ratio.txt` 에 적으세요(예: `2.4`).',
     "`ALTER TABLE metrics SET (timescaledb.compress, timescaledb.compress_segmentby = '...', timescaledb.compress_orderby = '...')` 다음 "
     "`SELECT compress_chunk(c) FROM show_chunks('metrics', older_than => ...) c;` 크기는 `hypertable_compression_stats('metrics')` 에 있습니다.",
     "psql -c \"ALTER TABLE metrics SET (timescaledb.compress, timescaledb.compress_segmentby = 'host', timescaledb.compress_orderby = 'ts DESC')\"\n"
     "psql -c \"SELECT compress_chunk(c) FROM show_chunks('metrics', older_than => timestamptz '2026-12-08 00:00+00') c\"\n"
     "psql -c \"SELECT chunk_name, range_start, is_compressed FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' ORDER BY range_start\"\n"
     "psql -At -c \"SELECT round(before_compression_total_bytes::numeric / after_compression_total_bytes, 1) FROM hypertable_compression_stats('metrics')\" > /srv/lab/ratio.txt\ncat /srv/lab/ratio.txt\n\n"
     '# 압축해도 같은 SQL 로 읽힌다(행 수 그대로). 자동으로 하려면 add_compression_policy(\'metrics\', INTERVAL \'7 days\') 를 건다(now() 기준이라 이 실습의 고정 날짜 데이터에는 걸지 않는다)',
     ts_setup(BASE),
     [chk('segmentby host, orderby ts DESC 로 설정했다', f'[ "$({SEG})" = 1 ] && [ "$({ORD})" = 1 ]'),
      chk('12월 8일 이전 청크 7개만 압축됐다', CMP),
      chk('데이터는 한 행도 줄지 않았다', ROWS),
      chk('압축 비율을 맞게 적었다', RATIO)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''psql -c "CREATE MATERIALIZED VIEW metrics_hourly WITH (timescaledb.continuous) AS
  SELECT time_bucket('1 hour', ts) AS bucket, host, avg(cpu) AS avg_cpu, max(cpu) AS max_cpu
  FROM metrics GROUP BY bucket, host WITH NO DATA"

# 끝 시각은 포함되지 않으므로 마지막 날 다음 날까지 준다
psql -c "CALL refresh_continuous_aggregate('metrics_hourly', '2026-12-01', '2026-12-11')"
psql -c 'SELECT count(*) FROM metrics_hourly'

cat /srv/lab/hour.txt
psql -At -c "SELECT host FROM metrics_hourly WHERE bucket = '2026-12-07 07:00+00' ORDER BY max_cpu DESC, host LIMIT 1" > /srv/lab/top.txt
cat /srv/lab/top.txt

# 대시보드는 원본 57,600행 대신 요약 960행을 읽는다. 원본을 지워도(보존 정책) 요약은 남길 수 있다''',
    6: EX + '''cat /srv/lab/late.txt

# 요약의 행 수(n)와 원본의 행 수가 다르다. 늦게 온 값이 요약에 없다
psql -c "SELECT n, max_cpu FROM metrics_hourly WHERE bucket = '2026-12-06 02:00+00' AND host = 'api-1'"
psql -c "SELECT count(*), max(cpu) FROM metrics WHERE host = 'api-1' AND ts >= '2026-12-06 02:00+00' AND ts < timestamptz '2026-12-06 02:00+00' + interval '1 hour'"

# 그 한 시간만 다시 계산한다
psql -c "CALL refresh_continuous_aggregate('metrics_hourly', timestamptz '2026-12-06 02:00+00', timestamptz '2026-12-06 02:00+00' + interval '1 hour')"
psql -At -c "SELECT max_cpu FROM metrics_hourly WHERE bucket = '2026-12-06 02:00+00' AND host = 'api-1'" > /srv/lab/max.txt
cat /srv/lab/max.txt

# 정책의 start_offset 이 늦게 오는 데이터를 덮을 만큼 길어야 자동으로 고쳐진다. materialized_only = false(실시간 집계)면 아직 집계 안 된 최근 구간만 원본에서 더해 준다''',
    7: EX + '''cat /srv/lab/cut.txt

# 지울 청크를 먼저 보고, 같은 조건으로 버린다
psql -c "SELECT show_chunks('metrics', older_than => timestamptz '2036-12-03 00:00:00+00')"
psql -c "SELECT drop_chunks('metrics', older_than => timestamptz '2036-12-03 00:00:00+00')"

psql -c "SELECT add_retention_policy('metrics', drop_after => INTERVAL '30 days')"
psql -c "SELECT job_id, proc_name, config FROM timescaledb_information.jobs WHERE hypertable_name = 'metrics'"

# 청크 범위가 cut 에 딱 맞아 남는 데이터 손실이 없다. cut 이 하루 중간이면 그 청크는 통째로 남는다(청크 단위로만 버린다)''',
})

if __name__ == '__main__':
    preview(b)
