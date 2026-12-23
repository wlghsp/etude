import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1727: NoSQL·시계열 단원 194(연속 집계·다운샘플링·보존·압축) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1698(압축 비율 하나 재기·segmentby host), 1708, 1726 을 피해 segmentby 후보를 직접 재서 고르기, 청크별 크기로 튀는 날 찾기,
#   reorder(같은 장치 행을 디스크에 모으기), 연속 집계 자체를 압축하기.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC). 데이터는 고정 날짜(2027-01), 지금(now) 기준 정책이 데이터를 건드리지 않는다.
# 실제로 확인한 것(TimescaleDB 2.32.3, PG17):
#   - 장치 200대 × 하루 1분 간격(28.8만 행, 약 17MB): segmentby region(4종) 약 2.97MB, device_id 약 2.41MB, 없음 약 2.97MB. 같은 설정이면 다시 압축해도 크기가 거의 같다.
#     압축을 푼 뒤 ALTER TABLE ... SET (timescaledb.compress_segmentby = ...) 로 바꾸고 다시 compress_chunk 하면 새 설정이 쓰인다.
#   - pg_total_relation_size('하이퍼테이블') 은 부모만 재서 16kB 쯤이다. 크기는 hypertable_size·chunks_detailed_size 로 본다.
#   - reorder_chunk(청크, 인덱스) 뒤 그 청크 인덱스의 pg_index.indisclustered 가 true 가 된다. add_reorder_policy 는 곧바로 돌지 않았다(4초 안).
#   - ALTER MATERIALIZED VIEW 연속집계 SET (timescaledb.compress = true) 가 되고(orderby 기본값은 버킷·GROUP BY 열), show_chunks(연속집계) 로 청크를 압축할 수 있다.

DOCS = TS_DOCS[:1] + [{"title": "TimescaleDB 문서: Compression (hypercore)", "url": "https://docs.timescale.com/use-timescale/latest/compression/"},
                      {"title": "TimescaleDB 문서: chunks_detailed_size", "url": "https://docs.timescale.com/api/latest/hypertable/chunks_detailed_size/"},
                      {"title": "TimescaleDB 문서: add_reorder_policy", "url": "https://docs.timescale.com/api/latest/hypertable/add_reorder_policy/"}]

b = SetBuilder(1727, '시계열 운영 4: segmentby 재서 고르기, 청크 크기 보기, reorder 로 모으기, 연속 집계 압축',
               '저장 공간과 읽기 속도를 숫자로 보며 운영합니다. 압축 묶음 열(segmentby) 후보를 직접 압축해 크기를 비교해 고르고, 청크별 크기로 데이터가 튄 날을 찾고, '
               '같은 장치의 행을 디스크에 모으는 reorder 를 걸고, 오래 남길 연속 집계도 압축합니다.',
               'linux-nosql', 'NoSQL·시계열', 194, 27, '📦', DOCS, 1727)
b.use_case = '시계열 테이블의 압축 설정을 감이 아니라 측정으로 고르고, 디스크를 갑자기 먹은 청크를 찾고, 장치별 조회와 오래 남는 요약의 저장 비용을 줄일 수 있어요.'

b.choice('하이퍼테이블 크기가 16kB 로 나올 때',
         '데이터가 수 GB 인 하이퍼테이블 `metrics` 에 `SELECT pg_size_pretty(pg_total_relation_size(\'metrics\'))` 를 했더니 16 kB 가 나왔습니다. 이유는?',
         '하이퍼테이블의 행은 실제로 어디에 저장될까요?',
         ['행은 청크(자식 테이블)에 있고 부모는 비어 있다', '압축된 데이터는 크기 계산에서 빠지기 때문이다', 'pg_total_relation_size 는 인덱스만 재기 때문이다', '통계가 오래돼 ANALYZE 를 해야 맞게 나온다'], 0,
         '하이퍼테이블은 껍데기(부모)이고 행은 청크 테이블들에 있습니다. PostgreSQL 함수는 부모만 재므로, 전체는 `hypertable_size(\'metrics\')`, 나눠 보려면 `hypertable_detailed_size`·`chunks_detailed_size` 를 씁니다. '
         '압축된 청크도 이 함수들에 포함되고, ANALYZE 와는 상관없습니다.')
b.choice('segmentby 로 고를 열',
         '장치 200대가 1분마다 값을 보내고, 대부분의 조회는 `WHERE device_id = ?` 입니다. 압축할 때 segmentby 로 알맞은 열은?',
         '같은 묶음 안의 값들이 서로 비슷할수록 압축이 잘 되고, 조회 조건으로 묶음을 건너뛸 수 있으면 읽기도 빨라집니다.',
         ['조회 조건이고 묶음마다 행이 넉넉한 device_id', '값이 거의 겹치지 않는 고유한 측정 id 열 reading_id', '값이 네 종류뿐이라 묶음 하나가 아주 큰 region', '모든 행마다 값이 다른 시각 열인 ts 그 자체'], 0,
         'segmentby 열의 값마다 행을 묶어 열별로 압축합니다. device_id 는 조회 조건이라 다른 장치 묶음을 통째로 건너뛰고, 한 장치의 값이 비슷해 압축도 잘 됩니다(실습 1 에서 직접 잽니다). '
         '고유 id 처럼 값이 너무 많으면 묶음이 작아져 압축이 안 되고, 값이 너무 적은 열은 묶음 안에 여러 장치가 섞입니다. 시각은 보통 orderby 에 둡니다.')
b.choice('reorder 가 빠르게 하는 쿼리',
         '`(host, ts DESC)` 인덱스로 청크를 reorder 했습니다(그 순서대로 행을 디스크에 다시 씀). 무엇이 빨라지나?',
         '같은 host 의 행들이 디스크 여기저기 흩어져 있을 때와 붙어 있을 때 읽는 페이지 수를 생각해 보세요.',
         ['한 host 의 시간 범위를 읽을 때 페이지를 덜 읽는다', '새 행을 넣을 때 인덱스 갱신이 필요 없어진다', '청크를 압축할 때 segmentby 설정이 필요 없어진다', '여러 host 의 평균을 낼 때 집계가 미리 된다'], 0,
         '시각순으로 들어온 행은 host 가 섞여 저장돼, 한 host 의 하루치를 읽어도 거의 모든 페이지를 건드립니다. reorder(CLUSTER 와 비슷)는 인덱스 순서로 다시 써서 한 host 의 행을 붙여 둡니다. '
         '다시 쓰는 동안 그 청크를 잠그므로, 쓰기가 끝난 오래된 청크에만 합니다(add_reorder_policy 도 그렇게 고름). 인덱스 갱신·집계와는 상관없습니다.')
b.fill('가장 큰 청크 세 개',
       '하이퍼테이블 `metrics` 의 청크를 크기(인덱스·TOAST 포함) 순으로 세 개 봅니다. 빈칸을 채우세요.',
       '청크마다 크기를 나눠 돌려주는 함수와, 그중 모두 더한 크기 열입니다.',
       "SELECT chunk_name, {0}\nFROM {1}('metrics')\nORDER BY 2 DESC LIMIT 3;",
       ['total_bytes', 'chunks_detailed_size', 'table_bytes', 'hypertable_size', 'row_count', 'pg_relation_size'], [0, 1],
       '`chunks_detailed_size(하이퍼테이블)` 은 청크마다 table_bytes·index_bytes·toast_bytes·total_bytes 를 돌려줍니다. table_bytes 는 테이블 본체만이라 인덱스가 큰 청크를 놓칩니다. '
       '`hypertable_size` 는 전체 합 하나만 돌려주고, `pg_relation_size` 는 PostgreSQL 함수라 청크 목록을 돌려주지 않습니다.')

# ---- 실습 1: segmentby 후보 재기
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE events (ts timestamptz NOT NULL, device_id int NOT NULL, region text NOT NULL, value double precision);
SELECT create_hypertable('events', by_range('ts', INTERVAL '1 day'));
INSERT INTO events SELECT t, d, 'r' || (d % 4), round((50 + 20 * sin(d + extract(epoch FROM t) / 3600.0) + random())::numeric, 2)
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-01 23:59+00', interval '1 minute') t, generate_series(1, 200) d;
'''
MEAS = ("psql -qAt -c \"ALTER TABLE events SET (timescaledb.compress, timescaledb.compress_segmentby = '$1', timescaledb.compress_orderby = 'ts DESC')\" "
        "-c \"SELECT count(compress_chunk(c)) FROM show_chunks('events') c\" >/dev/null 2>&1\n"
        "  echo \"$1 $(psql -At -c \"SELECT after_compression_total_bytes FROM hypertable_compression_stats('events')\")\" >> /var/tmp/.lab_sizes\n"
        "  psql -qAt -c \"SELECT count(decompress_chunk(c)) FROM show_chunks('events') c\" >/dev/null\n")
AFTER1 = ('meas() {\n  ' + MEAS + '}\nmeas region; meas device_id\npsql -qAt -c "ALTER TABLE events SET (timescaledb.compress = false)" >/dev/null\n')
SIZES1 = ('[ -s /var/tmp/.lab_sizes ] && awk \'NR == FNR {e[$1] = $2; next} NF {g[$1] = $2} END {for (k in e) {if (!(k in g)) exit 1; d = g[k] - e[k]; if (d < 0) d = -d; if (d > e[k] * 0.05) exit 1}}\' /var/tmp/.lab_sizes /srv/lab/sizes.txt')
SEG1 = q("SELECT count(*) FROM timescaledb_information.compression_settings WHERE hypertable_name = 'events' AND attname = 'device_id' AND segmentby_column_index = 1")
CMP1 = ('[ "$(' + q("SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = 'events' AND NOT is_compressed") + ')" = 0 ] && '
        '[ "$(' + q("SELECT count(*) FROM events") + ')" = 288000 ]')
b.nt('segmentby 후보 둘을 압축해 보고 고르기',
     TS_NOTE + '\n\n하이퍼테이블 `events(ts, device_id, region, value)` 에 장치 200대(지역 4곳)의 1분 간격 값 하루치(28.8만 행)가 있습니다. 압축 묶음 열(segmentby)을 `region` 과 `device_id` 중에서 **재 보고** 고르려 합니다(orderby 는 둘 다 `ts DESC`).\n\n'
     '1. 후보마다: 그 설정으로 압축을 켜고 모든 청크를 압축한 뒤, `hypertable_compression_stats` 의 압축 후 크기(`after_compression_total_bytes`)를 적고, 다시 압축을 푸세요.\n'
     '   `/srv/lab/sizes.txt` 에 `region 바이트` 와 `device_id 바이트` 두 줄로 적습니다.\n'
     '2. 더 작은 쪽으로 설정하고 모든 청크를 압축된 상태로 두세요.',
     "`ALTER TABLE events SET (timescaledb.compress, timescaledb.compress_segmentby = '...', timescaledb.compress_orderby = 'ts DESC')` → "
     "`SELECT compress_chunk(c) FROM show_chunks('events') c` → 크기 보기 → `decompress_chunk` 로 풀기. 압축이 풀린 상태에서 segmentby 를 바꿉니다.",
     ': > /srv/lab/sizes.txt\n'
     'for s in region device_id; do\n'
     "  psql -q -c \"ALTER TABLE events SET (timescaledb.compress, timescaledb.compress_segmentby = '$s', timescaledb.compress_orderby = 'ts DESC')\"\n"
     "  psql -q -c \"SELECT compress_chunk(c) FROM show_chunks('events') c\"\n"
     "  echo \"$s $(psql -At -c \"SELECT after_compression_total_bytes FROM hypertable_compression_stats('events')\")\" >> /srv/lab/sizes.txt\n"
     "  psql -q -c \"SELECT decompress_chunk(c) FROM show_chunks('events') c\"\n"
     'done\ncat /srv/lab/sizes.txt\n'
     "psql -q -c \"ALTER TABLE events SET (timescaledb.compress_segmentby = 'device_id')\"\n"
     "psql -c \"SELECT compress_chunk(c) FROM show_chunks('events') c\"\n\n"
     '# 한 장치의 값이 서로 비슷해 device_id 로 묶은 쪽이 더 작다. 조회도 WHERE device_id = ? 로 다른 묶음을 건너뛴다',
     ts_setup(SQL1, after=AFTER1),
     [chk('두 후보의 압축 후 크기를 재서 적었다', SIZES1),
      chk('segmentby 가 device_id 이다', f'[ "$({SEG1})" = 1 ]'),
      chk('모든 청크가 압축됐고 행은 그대로다', CMP1)])

# ---- 실습 2: 청크 크기
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision, note text);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, 'h' || h, round((random() * 100)::numeric, 1), NULL
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-10 23:59+00', interval '1 minute') t, generate_series(1, 4) h;
-- 하루는 디버그 로그가 켜져 값이 몰렸다
INSERT INTO metrics SELECT timestamptz '2027-01-01 00:00+00' + interval '1 day' * :burst + interval '1 second' * g, 'h' || (1 + g % 4), round((random() * 100)::numeric, 1), md5(g::text) || md5((g + 1)::text)
FROM generate_series(0, 86399) g;
ANALYZE metrics;
'''
BIG2 = q("SELECT chunk_name FROM chunks_detailed_size('metrics') ORDER BY total_bytes DESC LIMIT 1")
DAY2 = q("SELECT to_char(range_start, 'YYYY-MM-DD') FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' AND chunk_name = '$N'")
PCT2 = q("SELECT round(100.0 * total_bytes / hypertable_size('metrics')) FROM chunks_detailed_size('metrics') WHERE chunk_name = '$N'")
CHK2 = (f'N=$({BIG2}); D=$({DAY2}); P=$({PCT2}); set -- $(cat /srv/lab/big.txt 2>/dev/null); '
        '[ "$1" = "$N" ] && [ "$2" = "$D" ] && [ -n "$3" ] && [ $(( $3 - P )) -le 1 ] && [ $(( P - $3 )) -le 1 ]')
b.nt('디스크를 갑자기 먹은 청크 찾기',
     TS_NOTE + '\n\n`metrics`(청크 1일, 2027-01-01 ~ 01-10)의 디스크가 예상보다 큽니다. 어느 날 디버그 로그가 켜져 데이터가 몰렸다고 합니다.\n\n'
     '청크별 크기(인덱스·TOAST 포함 전체)를 보고 가장 큰 청크를 찾아 `/srv/lab/big.txt` 에 한 줄로 적으세요:\n'
     '`청크이름 그청크의시작날짜(YYYY-MM-DD) 하이퍼테이블전체에서차지하는비율(%, 반올림 정수)`\n'
     '예: `_hyper_1_4_chunk 2027-01-04 37`',
     '청크마다 크기를 돌려주는 TimescaleDB 함수와 전체 크기 함수를 쓰세요. 청크의 시간 범위는 `timescaledb_information.chunks` 에 있습니다(`USING (chunk_name)` 으로 이으면 됨). `pg_total_relation_size(\'metrics\')` 는 부모만 잽니다.',
     "psql -c \"SELECT chunk_name, pg_size_pretty(total_bytes) FROM chunks_detailed_size('metrics') ORDER BY total_bytes DESC LIMIT 3\"\n"
     "psql -At -F' ' -c \"SELECT s.chunk_name, to_char(c.range_start, 'YYYY-MM-DD'), round(100.0 * s.total_bytes / hypertable_size('metrics'))\n"
     "  FROM chunks_detailed_size('metrics') s JOIN timescaledb_information.chunks c USING (chunk_name) ORDER BY s.total_bytes DESC LIMIT 1\" > /srv/lab/big.txt\n"
     'cat /srv/lab/big.txt\n\n'
     '# 청크 크기를 날마다 기록해 두면 수집 쪽 이상(로그 폭주, 중복 전송)을 디스크가 차기 전에 잡는다',
     ts_setup(SQL2, vars={'burst': '$(( 1 + RANDOM % 8 ))'}),
     [chk('가장 큰 청크와 날짜, 비율을 맞게 적었다', CHK2)])

# ---- 실습 3: reorder
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 day'));
INSERT INTO metrics SELECT t, 'h' || h, round((random() * 100)::numeric, 1)
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-08 23:59+00', interval '1 minute') t, generate_series(1, 6) h;
CREATE INDEX metrics_host_ts ON metrics (host, ts DESC);
ANALYZE metrics;
'''
CL3 = ("SELECT count(*) FROM timescaledb_information.chunks c JOIN pg_index i ON i.indrelid = format('%I.%I', c.chunk_schema, c.chunk_name)::regclass "
       "JOIN pg_class ic ON ic.oid = i.indexrelid WHERE c.hypertable_name = 'metrics' AND c.range_end <= timestamptz '2027-01-07' AND ic.relname LIKE '%metrics_host_ts' AND i.indisclustered")
POL3 = q("SELECT count(*) FROM timescaledb_information.jobs WHERE proc_name = 'policy_reorder' AND hypertable_name = 'metrics' AND config->>'index_name' = 'metrics_host_ts'")
b.nt('지난 청크를 host 순으로 다시 쓰고 정책 걸기',
     TS_NOTE + '\n\n`metrics`(청크 1일, 2027-01-01 ~ 01-08)에 host 6대의 지표가 시각순으로 섞여 저장돼 있고, 인덱스 `metrics_host_ts (host, ts DESC)` 가 있습니다. 조회는 대부분 "한 host 의 며칠치" 입니다.\n\n'
     '1. **2027-01-07 이전에 끝나는** 청크(쓰기가 끝난 청크)를 `metrics_host_ts` 순서로 다시 쓰세요(reorder).\n'
     '2. 앞으로 새 청크도 자동으로 그렇게 되도록 `metrics` 에 reorder 정책을 거세요(인덱스 `metrics_host_ts`).',
     "`reorder_chunk(청크, 인덱스이름)` 을 `show_chunks('metrics', older_than => ...)` 와 함께 쓰고, 정책은 `add_reorder_policy`. 다시 쓴 청크는 그 인덱스가 \"clustered\" 로 표시됩니다(`pg_index.indisclustered`).",
     "psql -c \"SELECT reorder_chunk(c, 'metrics_host_ts') FROM show_chunks('metrics', older_than => timestamptz '2027-01-07') c\"\n"
     "psql -c \"SELECT add_reorder_policy('metrics', 'metrics_host_ts')\"\n"
     "psql -c \"SELECT job_id, config FROM timescaledb_information.jobs WHERE proc_name = 'policy_reorder'\"\n\n"
     '# reorder 는 청크를 새로 써서 바꿔 끼우므로 잠깐 잠그고 디스크를 두 배 쓴다. 정책은 가장 최근 청크(쓰는 중)는 건드리지 않는다',
     ts_setup(SQL3),
     [chk('2027-01-07 이전 청크 6개가 host 인덱스 순으로 다시 쓰였다', f'[ "$({q(CL3)})" = 6 ]'),
      chk('metrics_host_ts 로 reorder 정책이 걸렸다', f'[ "$({POL3})" = 1 ]')])

# ---- 실습 4: 연속 집계 압축
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 hour'));
INSERT INTO metrics SELECT t, 'h' || h, round((random() * 100)::numeric, 1)
FROM generate_series(timestamptz '2027-01-01 00:00+00', timestamptz '2027-01-03 23:59+00', interval '1 minute') t, generate_series(1, 5) h;
CREATE MATERIALIZED VIEW metrics_5m WITH (timescaledb.continuous) AS
  SELECT time_bucket('5 minutes', ts) AS bucket, host, avg(cpu) AS avg_cpu, max(cpu) AS max_cpu FROM metrics GROUP BY bucket, host WITH NO DATA;
CALL refresh_continuous_aggregate('metrics_5m', '2027-01-01', '2027-01-04');
'''
MAT4 = "(SELECT materialization_hypertable_name FROM timescaledb_information.continuous_aggregates WHERE view_name = 'metrics_5m')"
EN4 = q("SELECT compression_enabled FROM timescaledb_information.continuous_aggregates WHERE view_name = 'metrics_5m'")
ALL4 = ('[ "$(' + q(f"SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = {MAT4}") + ')" -ge 1 ] && '
        '[ "$(' + q(f"SELECT count(*) FROM timescaledb_information.chunks WHERE hypertable_name = {MAT4} AND NOT is_compressed") + ')" = 0 ] && '
        '[ "$(' + q("SELECT count(*) || ' ' || round(sum(avg_cpu)::numeric, 3) FROM metrics_5m") + ')" = "$(cat /var/tmp/.lab_cagg)" ]')
POL4 = q("SELECT count(*) FROM timescaledb_information.jobs WHERE proc_name = 'policy_compression' AND hypertable_name = 'metrics_5m' AND (config->>'compress_after')::interval = interval '30 days'")
b.nt('오래 남길 5분 요약도 압축하기',
     TS_NOTE + '\n\n원본 `metrics` 위에 5분 연속 집계 `metrics_5m`(bucket, host, avg_cpu, max_cpu)가 사흘치 채워져 있습니다. 원본은 곧 지우고 이 요약은 몇 년 남길 예정이라 요약도 압축하려 합니다.\n'
     '1. `metrics_5m` 에 압축을 켜세요.\n'
     '2. `metrics_5m` 의 청크를 **모두** 지금 압축하세요. 요약을 조회한 결과(행 수·값)는 그대로여야 합니다.\n'
     '3. 앞으로는 30일 지난 요약이 자동으로 압축되게 `metrics_5m` 에 압축 정책(compress_after 30일)을 거세요.',
     "연속 집계는 `ALTER MATERIALIZED VIEW 이름 SET (timescaledb.compress = true)` 로 압축을 켭니다. `show_chunks('metrics_5m')` 는 연속 집계의 청크를 돌려주고, `add_compression_policy` 에도 연속 집계 이름을 그대로 줍니다.",
     "psql -c 'ALTER MATERIALIZED VIEW metrics_5m SET (timescaledb.compress = true)'\n"
     "psql -c \"SELECT compress_chunk(c) FROM show_chunks('metrics_5m') c\"\n"
     "psql -c \"SELECT add_compression_policy('metrics_5m', compress_after => INTERVAL '30 days')\"\n"
     "psql -c \"SELECT view_name, compression_enabled FROM timescaledb_information.continuous_aggregates\"\n\n"
     '# 요약은 행 수가 적어도 몇 년 쌓이면 커진다. 갱신 정책이 다시 계산하는 구간(start_offset)보다 오래된 구간만 압축되게 compress_after 를 더 길게 둔다',
     ts_setup(SQL4, after="psql -At -c \"SELECT count(*) || ' ' || round(sum(avg_cpu)::numeric, 3) FROM metrics_5m\" > /var/tmp/.lab_cagg\n"),
     [chk('metrics_5m 에 압축이 켜졌다', f'[ "$({EN4})" = t ]'),
      chk('요약의 청크가 모두 압축됐고 조회 결과는 그대로다', ALL4),
      chk('30일 압축 정책이 요약에 걸렸다', f'[ "$({POL4})" = 1 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# 큰 청크부터 본다. 맨 위가 범인이다
psql -c "SELECT chunk_name, total_bytes FROM chunks_detailed_size('metrics') ORDER BY total_bytes DESC LIMIT 3"

# 그 청크의 시작 날짜와 하이퍼테이블 전체 크기를 본다
psql -c "SELECT chunk_name, range_start FROM timescaledb_information.chunks WHERE chunk_name = '_hyper_1_3_chunk'"
psql -c "SELECT hypertable_size('metrics')"

# 비율(%)을 구해 반올림한다
awk 'BEGIN {print 14745600 * 100 / 18964480}'

echo '_hyper_1_3_chunk 2027-01-03 78' > /srv/lab/big.txt

# 청크 크기를 날마다 기록해 두면 수집 쪽 이상(로그 폭주, 중복 전송)을 디스크가 차기 전에 잡는다''',
})

if __name__ == '__main__':
    preview(b)
