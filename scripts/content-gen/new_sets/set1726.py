import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1726: NoSQL·시계열 단원 194(연속 집계·다운샘플링·보존·압축) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1698(연속 집계·늦은 데이터 refresh·보존·압축률), 1708(계층 집계·실시간 집계·압축 청크 고치기·다운샘플링 정책)을 피해
#   작업(job) 실패 찾아 고치기, 보존 정책이 연속 집계를 지우는 함정, 늦게 오는 데이터에 맞춘 압축 시점, 오래된 청크를 다른 테이블스페이스로 옮기기.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC).
# 실제로 확인한 것(TimescaleDB 2.32.3, PG17):
#   - add_job 으로 건 작업은 곧바로 한 번 돌고, 실패하면 timescaledb_information.job_stats 의 last_run_status = Failed, job_errors 에 sqlerrcode·err_message 가 남는다.
#     실패하면 간격을 늘려 가며 다시 시도한다(첫 재시도는 5초쯤 뒤). CALL run_job(id) 은 현재 세션에서 돌 뿐 job_stats 를 바꾸지 않는다. alter_job(id, next_start => now()) 은 스케줄러가 곧바로 돌린다.
#   - 원본 20일치에 연속 집계(1일)를 다 채운 뒤 보존 정책(7일)을 돌리고, start_offset 30일인 갱신 정책을 돌리면 지워진 원본 구간의 집계 행이 사라진다(63행 → 24행).
#     start_offset 을 보존 기간보다 짧게 두면 남는다. jobs 뷰의 hypertable_name 은 연속 집계 정책이면 뷰 이름(metrics_daily)이다. 그래서 실습 2 는 now() 기준 데이터를 쓴다(보존이 now() 기준이라).
#   - move_chunk 는 reorder_index 를 주지 않으면 "there is no previously clustered index" 로 실패한다. reorder_index 에는 하이퍼테이블 인덱스 이름을 준다.

DOCS = TS_DOCS[:1] + [{"title": "TimescaleDB 문서: Jobs (add_job·alter_job)", "url": "https://docs.timescale.com/use-timescale/latest/jobs/"},
                      {"title": "TimescaleDB 문서: Continuous aggregates 와 data retention", "url": "https://docs.timescale.com/use-timescale/latest/data-retention/data-retention-with-continuous-aggregates/"},
                      {"title": "PostgreSQL 문서: Tablespaces", "url": "https://www.postgresql.org/docs/17/manage-ag-tablespaces.html"}]

b = SetBuilder(1726, '시계열 운영 3: 실패한 작업 고치기, 보존이 지우는 요약 지키기, 늦은 데이터와 압축 시점, 오래된 청크 옮기기',
               '정책과 작업이 백그라운드에서 도는 시계열 DB 를 운영합니다. 조용히 실패하던 작업을 job_errors 로 찾아 고치고, 보존 정책과 연속 집계 갱신 창이 겹쳐 요약이 지워지는 함정을 막고, '
               '늦게 도착하는 데이터를 보고 압축 시점을 정하고, 오래된 청크를 느린 디스크(테이블스페이스)로 옮깁니다.',
               'linux-nosql', 'NoSQL·시계열', 194, 26, '🛠️', DOCS, 1726)
b.use_case = '시계열 DB 의 백그라운드 작업·보존·압축 정책이 서로 부딪히거나 조용히 실패할 때 원인을 찾아 고치고, 디스크를 계층으로 나눠 쓸 수 있어요.'

b.choice('조용히 실패한 작업 찾기',
         'add_job 으로 건 "매시 요약" 작업이 며칠째 아무것도 만들지 않았는데 아무 경고도 없었습니다. 실패 여부와 오류 문구를 어디서 보나?',
         'TimescaleDB 는 작업마다 실행 통계와 오류 기록을 정보 뷰로 보여 줍니다.',
         ['timescaledb_information.job_stats 와 job_errors', 'pg_stat_activity 에 지금 실행 중인 백그라운드 쿼리 목록', 'timescaledb_information.hypertables 의 청크 수 변화', 'pg_stat_user_tables 의 마지막 VACUUM·ANALYZE 시각'], 0,
         '`job_stats` 에는 작업마다 last_run_status(Success/Failed), total_failures, next_start 가 있고, `job_errors`(그리고 `job_history`)에는 실패 시각·sqlerrcode·err_message 가 남습니다. '
         '실패한 작업은 지워지지 않고 간격을 늘려 다시 시도하므로, 이 뷰를 모니터링해 경보를 거는 것이 좋습니다. pg_stat_activity 는 지금 도는 것만 보입니다.')
b.choice('보존 정책 뒤 사라진 요약',
         '원본은 7일 보존, 일 요약 연속 집계는 몇 년 남기려 했습니다. 그런데 갱신 정책의 start_offset 을 30일로 두었더니 7일 지난 요약이 사라졌습니다. 이유는?',
         '갱신은 "그 구간의 원본으로 요약을 다시 계산" 하는 일입니다. 원본이 없는 구간을 다시 계산하면?',
         ['원본이 지워진 구간을 다시 계산해 빈 결과로 덮었다', '보존 정책이 연속 집계 테이블에도 함께 걸렸다', 'start_offset 이 길면 요약을 30일만 남긴다', '연속 집계는 원본 청크를 참조만 해서 함께 지워진다'], 0,
         '갱신 정책은 [now − start_offset, now − end_offset] 구간을 원본에서 다시 계산합니다. 원본이 지워진 구간이 그 안에 있으면 "행 없음" 으로 다시 계산돼 요약도 사라집니다. '
         '그래서 start_offset 을 보존 기간(drop_after)보다 짧게 두어 지워질 원본을 다시 계산하지 않게 합니다. 요약 자체는 별도 하이퍼테이블에 저장됩니다.')
b.choice('압축한 청크에 늦은 데이터가 들어오면',
         '`compress_after => 1 hour` 로 압축 정책을 걸었는데, 장치들이 끊겼다가 반나절 늦게 값을 몰아 보내는 일이 잦습니다. 무슨 일이 생기나?',
         '압축된 청크에도 늦은 행이 들어갈 수는 있습니다. 그 대가를 생각해 보세요.',
         ['압축 청크에 쓰기가 몰려 느려지고 다시 압축할 일이 생긴다', '압축된 청크에는 쓸 수 없어 늦은 데이터가 모두 거부된다', '늦은 데이터는 자동으로 새 청크로 옮겨져서 아무 문제가 없다', '압축 정책이 늦은 데이터를 기다렸다가 한꺼번에 압축한다'], 0,
         '압축 청크에 들어온 행은 압축되지 않은 영역에 따로 쌓이고(쓰기 때 고유 제약 확인 등 비용이 큼), 정책이 다음에 그 청크를 다시 압축해야 합니다. '
         '그래서 compress_after 는 데이터가 늦게 올 수 있는 최대 시간보다 길게 잡습니다(실습 3). 옛 버전(2.10 이하)은 압축 청크에 INSERT 는 됐지만 UPDATE·DELETE 가 안 됐습니다.')
b.fill('작업 잠시 멈추기',
       '작업 1003 이 장애를 일으켜 고칠 때까지 멈추려 합니다(지우지 않고). 빈칸을 채우세요.',
       '작업 설정을 바꾸는 함수와, 일정에서 빼는 값입니다.',
       'SELECT {0}(1003, scheduled => {1});',
       ['alter_job', 'false', 'run_job', 'true', 'delete_job', 'NULL'], [0, 1],
       '`alter_job(작업id, scheduled => false)` 는 작업을 남겨 둔 채 일정에서 뺍니다. 다시 켜려면 `scheduled => true`, 곧바로 한 번 돌리려면 `next_start => now()` 를 줍니다. '
       '`run_job` 은 지금 세션에서 한 번 실행하는 프로시저(CALL)이고, `delete_job` 은 작업을 지웁니다.')

# ---- 실습 1: 실패한 작업
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision, errors int);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, h, round((10 + random() * 90)::numeric, 1), floor(random() * 5)::int
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-03 23:59+00', interval '1 minute') t, unnest(ARRAY['web-1', 'web-2', 'db-1']) h;
CREATE TABLE hourly_max (h timestamptz, host text, max_cpu double precision, PRIMARY KEY (h, host));
CREATE TABLE daily_errors (d date, host text, errors bigint, PRIMARY KEY (d, host));
CREATE TABLE host_peak (host text PRIMARY KEY, peak double precision);
'''
# 셋 중 하나만 망가뜨린다: 없는 열(42703) 또는 없는 테이블(42P01)
BODY1 = r'''K=$(( RANDOM % 3 )); C1=cpu; T2=daily_errors; C3=cpu
case $K in 0) C1=cpu_pct; E=42703;; 1) T2=daily_error; E=42P01;; 2) C3=cpu_max; E=42703;; esac
echo "$(( 1000 + K )) $E" > /var/tmp/.lab_ans
'''
PROCS1 = r'''CREATE PROCEDURE rollup_hourly(job_id int, config jsonb) LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO hourly_max SELECT time_bucket('1 hour', ts), host, max(@C1@) FROM metrics GROUP BY 1, 2
  ON CONFLICT (h, host) DO UPDATE SET max_cpu = EXCLUDED.max_cpu;
END $$;
CREATE PROCEDURE count_errors(job_id int, config jsonb) LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO @T2@ SELECT time_bucket('1 day', ts)::date, host, sum(errors) FROM metrics GROUP BY 1, 2
  ON CONFLICT (d, host) DO UPDATE SET errors = EXCLUDED.errors;
END $$;
CREATE PROCEDURE peak_per_host(job_id int, config jsonb) LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO host_peak SELECT host, max(@C3@) FROM metrics GROUP BY 1
  ON CONFLICT (host) DO UPDATE SET peak = EXCLUDED.peak;
END $$;
SELECT add_job('rollup_hourly', '1 hour');
SELECT add_job('count_errors', '1 hour');
SELECT add_job('peak_per_host', '1 hour');
'''
# psql 은 달러 인용 안의 :변수 를 풀지 않아 프로시저 본문은 sed 로 바꿔 넣는다
WAIT1 = put('/var/tmp/.p.sql', PROCS1) + r'''
sed -e "s/@C1@/$C1/" -e "s/@T2@/$T2/" -e "s/@C3@/$C3/" /var/tmp/.p.sql | psql -q -v ON_ERROR_STOP=1 >/dev/null; rm -f /var/tmp/.p.sql
J=$(cut -d' ' -f1 /var/tmp/.lab_ans)
i=0; until [ "$(psql -At -c "SELECT total_failures FROM timescaledb_information.job_stats WHERE job_id = $J")" -ge 1 ] 2>/dev/null; do i=$((i+1)); [ $i -lt 100 ] || exit 1; sleep 0.2; done
i=0; until [ "$(psql -At -c "SELECT count(*) FROM timescaledb_information.job_stats WHERE job_id >= 1000 AND total_runs >= 1")" = 3 ]; do i=$((i+1)); [ $i -lt 100 ] || exit 1; sleep 0.2; done
'''
RUN1 = ('J=$(cut -d" " -f1 /var/tmp/.lab_ans); R=$(psql -At -c "SELECT total_runs FROM timescaledb_information.job_stats WHERE job_id = $J"); '
        '[ -n "$R" ] && psql -qAt -c "SELECT alter_job($J, next_start => now())" >/dev/null && '
        'i=0; until [ "$(psql -At -c "SELECT total_runs FROM timescaledb_information.job_stats WHERE job_id = $J")" -gt "$R" ]; do i=$((i+1)); [ $i -lt 40 ] || exit 1; sleep 0.2; done; '
        '[ "$(psql -At -c "SELECT last_run_status FROM timescaledb_information.job_stats WHERE job_id = $J")" = Success ]')
DATA1 = ('[ "$(' + q("SELECT count(*) FROM (SELECT time_bucket('1 hour', ts) h, host, max(cpu) m FROM metrics GROUP BY 1, 2) x JOIN hourly_max USING (h, host) WHERE max_cpu = m") + ')" = 216 ] && '
         '[ "$(' + q("SELECT count(*) FROM (SELECT time_bucket('1 day', ts)::date d, host, sum(errors) e FROM metrics GROUP BY 1, 2) x JOIN daily_errors USING (d, host) WHERE errors = e") + ')" = 9 ] && '
         '[ "$(' + q("SELECT count(*) FROM (SELECT host, max(cpu) m FROM metrics GROUP BY 1) x JOIN host_peak USING (host) WHERE peak = m") + ')" = 3 ]')
b.nt('조용히 실패하는 작업을 찾아 고치기',
     TS_NOTE + '\n\n`metrics(ts, host, cpu, errors)` 를 요약하는 사용자 정의 작업 셋이 `add_job` 으로 걸려 있습니다(프로시저 `rollup_hourly` → `hourly_max`, `count_errors` → `daily_errors`, `peak_per_host` → `host_peak`). 그중 하나가 매번 실패하고 있습니다.\n\n'
     '1. 실패하는 작업의 id 와 오류 코드(sqlerrcode)를 찾아 `/srv/lab/failed.txt` 에 `작업id 오류코드` 한 줄로 적으세요.\n'
     '2. 그 프로시저를 고치세요(작업은 지우지 말고 그대로 둡니다). 대상 테이블의 열 이름·테이블 이름이 정답입니다.\n'
     '3. 작업이 스케줄러에서 **성공**하도록 다시 돌리고, 요약 테이블 셋이 모두 채워졌는지 확인하세요.',
     '`timescaledb_information.job_stats`·`job_errors` 를 보세요. 프로시저 본문은 `\\sf 이름` 으로 보고 `CREATE OR REPLACE PROCEDURE` 로 고칩니다. '
     '실패한 작업은 실패가 쌓일수록 다음 시도가 뒤로 밀리니 `alter_job(작업id, next_start => now())` 로 당기세요(`CALL run_job` 은 내 세션에서 돌 뿐 작업 통계가 바뀌지 않습니다).',
     "psql -c 'SELECT job_id, proc_name, last_run_status, total_failures FROM timescaledb_information.job_stats JOIN timescaledb_information.jobs USING (job_id) WHERE job_id >= 1000'\n"
     "psql -At -F' ' -c 'SELECT job_id, sqlerrcode FROM timescaledb_information.job_errors ORDER BY start_time DESC LIMIT 1' > /srv/lab/failed.txt\ncat /srv/lab/failed.txt\n"
     "psql -c 'SELECT err_message FROM timescaledb_information.job_errors ORDER BY start_time DESC LIMIT 1'\n"
     '# 오류가 가리키는 프로시저를 대상 테이블에 맞게 다시 만든다(셋 모두 다시 만들어도 같다)\n'
     "psql -c \"CREATE OR REPLACE PROCEDURE rollup_hourly(job_id int, config jsonb) LANGUAGE plpgsql AS \\$\\$ BEGIN\n"
     "  INSERT INTO hourly_max SELECT time_bucket('1 hour', ts), host, max(cpu) FROM metrics GROUP BY 1, 2 ON CONFLICT (h, host) DO UPDATE SET max_cpu = EXCLUDED.max_cpu; END \\$\\$\"\n"
     "psql -c \"CREATE OR REPLACE PROCEDURE count_errors(job_id int, config jsonb) LANGUAGE plpgsql AS \\$\\$ BEGIN\n"
     "  INSERT INTO daily_errors SELECT time_bucket('1 day', ts)::date, host, sum(errors) FROM metrics GROUP BY 1, 2 ON CONFLICT (d, host) DO UPDATE SET errors = EXCLUDED.errors; END \\$\\$\"\n"
     "psql -c \"CREATE OR REPLACE PROCEDURE peak_per_host(job_id int, config jsonb) LANGUAGE plpgsql AS \\$\\$ BEGIN\n"
     "  INSERT INTO host_peak SELECT host, max(cpu) FROM metrics GROUP BY 1 ON CONFLICT (host) DO UPDATE SET peak = EXCLUDED.peak; END \\$\\$\"\n"
     'J=$(cut -d" " -f1 /srv/lab/failed.txt)\n'
     'psql -c "SELECT alter_job($J, next_start => now())"\nsleep 2\n'
     "psql -c \"SELECT job_id, last_run_status, total_runs FROM timescaledb_information.job_stats WHERE job_id = $J\"\n\n"
     '# 실패한 작업은 지워지지 않고 간격을 늘려 재시도한다. job_stats 의 last_run_status 를 모니터링해 경보를 걸어 두자',
     ts_setup(SQL1, body=BODY1, after=WAIT1),
     [chk('실패한 작업 id 와 오류 코드를 맞게 적었다', '[ -s /var/tmp/.lab_ans ] && [ "$(awk \'NF{print $1, $2}\' /srv/lab/failed.txt)" = "$(cat /var/tmp/.lab_ans)" ]'),
      chk('작업 세 개가 그대로 있고 고친 작업이 스케줄러에서 성공한다', f'[ "$({q("SELECT count(*) FROM timescaledb_information.jobs WHERE job_id IN (1000, 1001, 1002)")})" = 3 ] && {RUN1}'),
      chk('요약 테이블 셋이 원본과 맞게 채워졌다', DATA1)])

# ---- 실습 2: 보존과 연속 집계 갱신 창
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, h, round((10 + random() * 90)::numeric, 1)
FROM generate_series(date_trunc('day', now()) - interval '20 days', now() - interval '5 minutes', interval '10 minutes') t, unnest(ARRAY['web-1', 'web-2', 'db-1']) h;
CREATE MATERIALIZED VIEW metrics_daily WITH (timescaledb.continuous) AS
  SELECT time_bucket('1 day', ts) AS day, host, avg(cpu) AS avg_cpu, count(*) AS n FROM metrics GROUP BY day, host WITH NO DATA;
CALL refresh_continuous_aggregate('metrics_daily', NULL, now() - interval '1 hour');
SELECT add_continuous_aggregate_policy('metrics_daily', start_offset => INTERVAL '30 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '1 hour');
SELECT add_retention_policy('metrics', drop_after => INTERVAL '7 days', initial_start => now() + interval '1 day');
'''
SNAP2 = "SELECT day || '|' || host || '|' || n || '|' || round(avg_cpu::numeric, 4) FROM metrics_daily WHERE day < date_trunc('day', now()) - interval '9 days' ORDER BY day, host"
AFTER2 = ("psql -At -c \"" + SNAP2 + "\" > /var/tmp/.lab_old\n"
          "psql -At -c \"SELECT max(day) FROM metrics_daily WHERE day < date_trunc('day', now()) - interval '9 days'\" > /var/tmp/.lab_cut\n")
CAGGJ = q("SELECT job_id FROM timescaledb_information.jobs WHERE proc_name = 'policy_refresh_continuous_aggregate' AND hypertable_name = 'metrics_daily'")
CHK2A = q("SELECT count(*) FROM timescaledb_information.jobs WHERE proc_name = 'policy_retention' AND hypertable_name = 'metrics' AND (config->>'drop_after')::interval = interval '7 days'")
CHK2B = q("SELECT count(*) FROM metrics WHERE ts < now() - interval '8 days'")
CHK2C = ('J=$(' + CAGGJ + '); [ -n "$J" ] && [ "$(psql -At -c "SELECT (config->>\'start_offset\')::interval < interval \'7 days\' FROM timescaledb_information.jobs WHERE job_id = $J")" = t ] && '
         'psql -q -c "CALL run_job($J)" >/dev/null 2>&1 && '
         'C=$(cat /var/tmp/.lab_cut) && [ -s /var/tmp/.lab_old ] && [ "$(psql -At -c "' + SNAP2.replace("date_trunc('day', now()) - interval '9 days'", "timestamptz '$C' + interval '1 hour'") + '")" = "$(cat /var/tmp/.lab_old)" ]')
b.nt('보존 정책이 일 요약까지 지우지 않게',
     TS_NOTE + '\n\n`metrics`(청크 1일)에 지금부터 20일 전까지의 지표가 있고, 연속 집계 `metrics_daily`(1일·host 별 `avg_cpu`, `n`)가 다 채워져 있습니다. 걸린 정책:\n'
     '- `metrics_daily` 갱신 정책: start_offset **30일**, end_offset 1시간, 1시간마다\n'
     '- `metrics` 보존 정책: drop_after **7일**(아직 한 번도 돌지 않음, 내일 처음 돔)\n\n'
     '이대로면 보존이 7일 지난 원본을 지운 뒤 갱신이 그 구간을 다시 계산해 **일 요약까지 사라집니다**. 요약은 오래 남겨야 합니다.\n'
     '1. 갱신 정책의 start_offset 을 보존 기간보다 **짧게**(예: 3일) 바꾸세요. 갱신 정책은 남아 있어야 합니다.\n'
     '2. 보존 정책은 그대로 두고 지금 한 번 돌려 7일 지난 원본을 지우세요(`CALL run_job(작업id)`).\n'
     '3. 갱신 정책을 돌려도 7일 지난 일 요약이 그대로인지 확인하세요(채점도 갱신 정책을 한 번 돌려 봅니다).',
     '정책은 `timescaledb_information.jobs` 에 있습니다. 갱신 정책은 지우고 다시 거는 방법(`remove_continuous_aggregate_policy` → `add_continuous_aggregate_policy`)이나 '
     "`alter_job(id, config => jsonb_set(config, '{start_offset}', '\"3 days\"'))` 로 바꿀 수 있습니다.",
     "psql -c \"SELECT job_id, proc_name, hypertable_name, config FROM timescaledb_information.jobs WHERE job_id >= 1000\"\n"
     "psql -c \"SELECT remove_continuous_aggregate_policy('metrics_daily')\"\n"
     "psql -c \"SELECT add_continuous_aggregate_policy('metrics_daily', start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '1 hour')\"\n"
     "R=$(psql -At -c \"SELECT job_id FROM timescaledb_information.jobs WHERE proc_name = 'policy_retention' AND hypertable_name = 'metrics'\")\n"
     'psql -c "CALL run_job($R)"\n'
     "psql -c \"SELECT min(ts) FROM metrics\" -c \"SELECT count(*), min(day) FROM metrics_daily\"\n\n"
     '# 원본이 지워진 구간은 다시 계산하지 않아야 요약이 남는다. 규칙: 갱신 start_offset < 보존 drop_after',
     ts_setup(SQL2, after=AFTER2),
     [chk('보존 정책(7일)은 그대로이고 한 번 돌아 7일 지난 원본이 지워졌다', f'[ "$({CHK2A})" = 1 ] && [ "$({CHK2B})" = 0 ]'),
      chk('갱신 정책이 보존보다 짧은 창으로 남아 있고, 돌려도 옛 일 요약이 그대로다', CHK2C)])

# ---- 실습 3: 늦은 데이터와 압축 시점
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, value double precision, received_at timestamptz NOT NULL);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings
SELECT t, d, round((random() * 100)::numeric, 2),
       t + CASE WHEN d = :'late' AND random() < 0.2 THEN interval '1 second' * (3600 * :h + floor(random() * 3500)) ELSE interval '1 second' * floor(random() * 30) END
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-07 23:59+00', interval '1 minute') t, unnest(ARRAY['dev-1', 'dev-2', 'dev-3', 'dev-4']) d;
'''
POL3 = q("SELECT count(*) FROM timescaledb_information.jobs WHERE proc_name = 'policy_compression' AND hypertable_name = 'readings' AND (config->>'compress_after')::interval = interval '$H hours'")
SEG3 = q("SELECT count(*) FROM timescaledb_information.compression_settings WHERE hypertable_name = 'readings' AND attname = 'device' AND segmentby_column_index = 1")
b.nt('가장 늦게 오는 데이터보다 늦게 압축하기',
     TS_NOTE + '\n\n`readings(ts, device, value, received_at)` 의 `ts` 는 측정 시각, `received_at` 은 서버가 받은 시각입니다. 한 장치는 가끔 오프라인이었다가 몇 시간 늦게 몰아서 보냅니다.\n\n'
     '압축된 청크에 늦은 데이터가 들어오지 않도록, 압축 정책의 `compress_after` 를 **가장 늦게 온 데이터의 지연**(received_at − ts 의 최댓값)보다 길게 정하려 합니다.\n'
     '1. 지연의 최댓값을 시간 단위로 **올림**한 값 H 를 `/srv/lab/hours.txt` 에 숫자만 적으세요(예: 지연 최댓값 13:20:05 → 14).\n'
     '2. `readings` 에 압축을 켜고(segmentby `device`, orderby `ts DESC`), `compress_after` 가 정확히 `H hours` 인 압축 정책을 거세요.',
     '`max(received_at - ts)` 는 interval 입니다. `extract(epoch FROM ...)` 로 초로 바꿔 3600 으로 나누고 `ceil` 하세요. 압축 설정은 `ALTER TABLE ... SET (timescaledb.compress, ...)`, 정책은 `add_compression_policy`.',
     "H=$(psql -At -c 'SELECT ceil(extract(epoch FROM max(received_at - ts)) / 3600)::int FROM readings'); echo $H > /srv/lab/hours.txt\n"
     "psql -c \"ALTER TABLE readings SET (timescaledb.compress, timescaledb.compress_segmentby = 'device', timescaledb.compress_orderby = 'ts DESC')\"\n"
     "psql -c \"SELECT add_compression_policy('readings', compress_after => INTERVAL '$H hours')\"\n"
     "psql -c \"SELECT job_id, config FROM timescaledb_information.jobs WHERE proc_name = 'policy_compression'\"\n\n"
     '# 지연 분포는 수집 경로가 바뀌면 달라진다. 주기적으로 max(received_at - ts) 를 보고 compress_after 를 다시 맞춘다',
     ts_setup(SQL3, vars={'late': '$LATE', 'h': '$LH'}, body='LATE=dev-$(( 1 + RANDOM % 4 )); LH=$(( 5 + RANDOM % 20 ))\n'),
     [chk('지연 최댓값을 시간 단위로 올림해 적었다', 'H=$(' + q("SELECT ceil(extract(epoch FROM max(received_at - ts)) / 3600)::int FROM readings") + '); [ -n "$H" ] && [ "$(tr -d "[:space:]" < /srv/lab/hours.txt)" = "$H" ]'),
      chk('segmentby device 로 압축을 켰다', f'[ "$({SEG3})" = 1 ]'),
      chk('compress_after 가 그 시간인 압축 정책이 있다', 'H=$(tr -d "[:space:]" < /srv/lab/hours.txt); [ -n "$H" ] && [ "$(' + POL3 + ')" = 1 ]')])

# ---- 실습 4: 오래된 청크를 다른 테이블스페이스로
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, h, round((random() * 100)::numeric, 1)
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-10 23:59+00', interval '1 minute') t, unnest(ARRAY['web-1', 'web-2', 'db-1']) h;
'''
TS4 = ("SELECT string_agg(c.chunk_name || ':' || coalesce(c.chunk_tablespace, '-'), ' ' ORDER BY c.range_start) FROM timescaledb_information.chunks c WHERE c.hypertable_name = 'metrics'")
EXP4 = ("SELECT string_agg(c.chunk_name || ':' || CASE WHEN c.range_end <= timestamptz '$C' THEN 'cold' ELSE '-' END, ' ' ORDER BY c.range_start) FROM timescaledb_information.chunks c WHERE c.hypertable_name = 'metrics'")
IDX4 = ("SELECT count(*) FROM timescaledb_information.chunks c JOIN pg_index i ON i.indrelid = format('%I.%I', c.chunk_schema, c.chunk_name)::regclass "
        "JOIN pg_class ic ON ic.oid = i.indexrelid LEFT JOIN pg_tablespace t ON t.oid = ic.reltablespace "
        "WHERE c.hypertable_name = 'metrics' AND c.range_end <= timestamptz '$C' AND coalesce(t.spcname, '-') <> 'cold'")
b.nt('오래된 청크를 느린 디스크로 옮기기',
     TS_NOTE + '\n\n`metrics`(청크 1일)에 2027-01-01 ~ 01-10 지표가 있습니다. 빠른 디스크가 모자라 오래된 청크를 느리고 큰 디스크(이 실습에서는 폴더 `/srv/cold`)로 옮기려 합니다.\n'
     '1. `/srv/cold` 에 테이블스페이스 `cold` 를 만드세요(폴더는 비어 있어야 하고 postgres 사용자가 주인이어야 합니다).\n'
     '2. `/srv/lab/cut.txt` 시각(UTC 자정) **이전에 끝나는** 청크를 인덱스까지 모두 `cold` 로 옮기세요. 그 뒤 청크는 기본 테이블스페이스에 그대로 둡니다.\n'
     '3. 행 수가 그대로인지 확인하세요.',
     "TimescaleDB 의 `move_chunk(chunk => ..., destination_tablespace => ..., index_destination_tablespace => ..., reorder_index => ...)` 를 `show_chunks('metrics', older_than => ...)` 와 함께 쓰세요. "
     "reorder_index 를 빼면 \"no previously clustered index\" 오류가 납니다(하이퍼테이블 인덱스 이름, 예: `metrics_ts_idx`). 청크 테이블과 인덱스를 `ALTER ... SET TABLESPACE` 로 하나씩 옮겨도 됩니다.",
     'mkdir -p /srv/cold && chown postgres:postgres /srv/cold\n'
     "psql -c \"CREATE TABLESPACE cold LOCATION '/srv/cold'\"\n"
     'C=$(cat /srv/lab/cut.txt)\n'
     "psql -c \"SELECT move_chunk(chunk => c, destination_tablespace => 'cold', index_destination_tablespace => 'cold', reorder_index => 'metrics_ts_idx')\n"
     "  FROM show_chunks('metrics', older_than => timestamptz '$C') c\"\n"
     "psql -c \"SELECT chunk_name, range_start, chunk_tablespace FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' ORDER BY range_start\"\n\n"
     '# 옮기는 동안 그 청크는 잠긴다(move_chunk 는 읽기를 오래 막지 않게 새로 만든 뒤 바꿔 끼운다). 새 청크는 계속 빠른 디스크에 생긴다',
     ts_setup(SQL4, body='rm -rf /srv/cold\n', after='D=$(( 3 + RANDOM % 5 )); echo "2027-01-0${D} 00:00:00+00" > /srv/lab/cut.txt; psql -At -c "SELECT count(*) FROM metrics" > /var/tmp/.lab_rows\n'),
     [chk('테이블스페이스 cold 가 /srv/cold 에 있다', '[ "$(' + q("SELECT pg_tablespace_location(oid) FROM pg_tablespace WHERE spcname = 'cold'") + ')" = /srv/cold ]'),
      chk('cut 이전 청크만 cold 에 있다', f'C=$(cat /srv/lab/cut.txt); [ "$({q(TS4)})" = "$(psql -At -c "{EXP4}")" ]'),
      chk('옮긴 청크의 인덱스도 cold 에 있고 행 수가 그대로다', f'C=$(cat /srv/lab/cut.txt); [ "$(psql -At -c "{IDX4}")" = 0 ] && [ "$({q("SELECT count(*) FROM metrics")})" = "$(cat /var/tmp/.lab_rows)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 실패한 작업의 id, 오류 코드, 오류 글을 본다
psql -c 'SELECT job_id, proc_name, sqlerrcode, err_message FROM timescaledb_information.job_errors ORDER BY start_time DESC LIMIT 3'
echo '1001 42P01' > /srv/lab/failed.txt

# 실패하는 작업은 문제를 열 때마다 다르다. 위 결과의 proc_name 을 \\sf 로 열어, 그 프로시저가 읽는 metrics 와 넣는 테이블을 \\d 로 견준다
# 넣는 테이블은 rollup_hourly 는 hourly_max, count_errors 는 daily_errors, peak_per_host 는 host_peak 다
psql -c '\\sf count_errors' -c '\\d metrics' -c '\\d daily_errors'

# 아래는 count_errors 가 실패한 예다. 다른 프로시저면 \\sf 가 보여 준 글을 붙여 넣고 틀린 이름 하나만 고친 뒤, 끝에 ; 를 붙여 실행한다
psql <<'EOF'
CREATE OR REPLACE PROCEDURE count_errors(job_id int, config jsonb) LANGUAGE plpgsql AS $$ BEGIN
  INSERT INTO daily_errors SELECT time_bucket('1 day', ts)::date, host, sum(errors) FROM metrics GROUP BY 1, 2
  ON CONFLICT (d, host) DO UPDATE SET errors = EXCLUDED.errors;
END $$;
EOF

# 지금 바로 다시 돌게 하고 성공했는지 본다. 1001 자리에는 위에서 적은 작업 id 를 넣는다
psql -c 'SELECT alter_job(1001, next_start => now())'
sleep 3; psql -c 'SELECT job_id, last_run_status FROM timescaledb_information.job_stats WHERE job_id >= 1000'
psql -c 'SELECT count(*) FROM daily_errors'

# 실패한 작업은 지워지지 않고 간격을 늘려 재시도한다. job_stats 의 last_run_status 를 모니터링해 경보를 걸어 두자''',
    6: EX + '''# 보존 작업(policy_retention)의 id 를 봐 둔다
psql -c 'SELECT job_id, proc_name, config FROM timescaledb_information.jobs WHERE job_id >= 1000'

# 갱신 정책을 start_offset 3일로 다시 건다
psql -c "SELECT remove_continuous_aggregate_policy('metrics_daily')"
psql -c "SELECT add_continuous_aggregate_policy('metrics_daily', start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '1 hour')"

# 이제 보존 작업을 돌린다. 원본은 7일치만 남고 일 요약은 그대로다
psql -c 'CALL run_job(1001)'
psql -c 'SELECT min(ts) FROM metrics' -c 'SELECT count(*), min(day) FROM metrics_daily'

# 원본이 지워진 구간은 다시 계산하지 않아야 요약이 남는다. 규칙: 갱신 start_offset < 보존 drop_after''',
    7: EX + '''psql -c 'SELECT max(received_at - ts) FROM readings'

# 12:58:15 을 시간으로 올림하면 13 이다(앞에 1 day 가 붙어 있으면 24 를 더한다)
echo 13 > /srv/lab/hours.txt

psql -c "ALTER TABLE readings SET (timescaledb.compress, timescaledb.compress_segmentby = 'device', timescaledb.compress_orderby = 'ts DESC')"
psql -c "SELECT add_compression_policy('readings', compress_after => INTERVAL '13 hours')"
psql -c "SELECT job_id, config FROM timescaledb_information.jobs WHERE proc_name = 'policy_compression'"

# 지연 분포는 수집 경로가 바뀌면 달라진다. 주기적으로 max(received_at - ts) 를 보고 compress_after 를 다시 맞춘다''',
    8: EX + '''# 폴더의 주인을 postgres 로 바꾸고 테이블스페이스를 만든다
mkdir -p /srv/cold; chown postgres:postgres /srv/cold
psql -c "CREATE TABLESPACE cold LOCATION '/srv/cold'"

# move_chunk 는 청크를 순서대로 새로 쓰므로 기준 인덱스(reorder_index)가 필요하다. 이름을 봐 둔다
psql -c '\\d metrics'

cat /srv/lab/cut.txt
psql -c "SELECT move_chunk(chunk => c, destination_tablespace => 'cold', index_destination_tablespace => 'cold', reorder_index => 'metrics_ts_idx')
  FROM show_chunks('metrics', older_than => timestamptz '2027-01-07 00:00:00+00') c"
psql -c "SELECT chunk_name, range_start, chunk_tablespace FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' ORDER BY range_start"

# 옮기는 동안 그 청크는 잠긴다(move_chunk 는 읽기를 오래 막지 않게 새로 만든 뒤 바꿔 끼운다). 새 청크는 계속 빠른 디스크에 생긴다''',
})

if __name__ == '__main__':
    preview(b)
