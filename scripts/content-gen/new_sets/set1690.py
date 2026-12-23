import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1690: NoSQL·시계열 단원 193(시계열 기초와 적재) 첫 세트, 분야 시범. 객관식 2 + 빈칸 1 + 실습 4.
# 근거: 2026-12-17 동료 피드백 "시계열 DB 학습과 그걸로 실시간 데이터 처리" → Jiho "진행". 명세 docs/specs/spec_comm_nosql_sandbox.md.
# 샌드박스 linux-nosql: setup 이 tsdb-lab-start 로 PostgreSQL 17 + TimescaleDB 2.32 를 새로 띄우고(DB lab, 시간대 UTC) 데이터를 넣는다.
#   데이터는 고정 날짜(2026-12-01~)에 setseed 난수로 만든다. now() 를 쓰지 않아 늦게 풀어도 답이 같다. 기대값은 setup 이 /var/tmp/.lab_* 에 둔다.
# 실제로 확인한 것(2.32.3): round(locf(...)) 는 "locf must be toplevel function call" 오류라 서브쿼리로 감싼다.
#   create_hypertable('t', by_range('ts', INTERVAL '1 day')) 의 청크는 UTC 자정 경계. time_bucket('15 minutes') 는 정시 경계.
#   time_bucket_gapfill 은 WHERE 에 시간 범위가 있어야 한다. 상수 범위 조건이면 EXPLAIN 에 겹치는 청크만 나온다(청크 제외).
# 겹침: 새 분야라 기존 세트 없음. 관측 분야의 Prometheus 세트는 PromQL 이고 SQL 로 다루는 시계열 DB 는 없다.

b = SetBuilder(1690, '시계열 기초 1: 하이퍼테이블, time_bucket, 빈 구간, 청크',
               '센서·서버 지표처럼 시간 순서로 계속 쌓이는 데이터를 TimescaleDB(PostgreSQL 확장)로 다룹니다. '
               '보통 테이블을 시간 기준으로 자동 분할하는 하이퍼테이블을 만들어 데이터를 넣고, time_bucket 으로 구간 집계를 하고, '
               '데이터가 빈 구간을 채우고, 시간 조건이 필요한 청크만 읽게 하는지 실행 계획으로 확인합니다.',
               'linux-nosql', 'NoSQL·시계열', 193, 10, '📈', TS_DOCS, 1690)
b.use_case = '서버 지표·센서 값처럼 시간으로 쌓이는 데이터를 SQL 로 저장하고 5분·15분 단위로 묶어 보는 대시보드 쿼리를 직접 짤 수 있어요.'

b.choice('시계열 DB 가 시간으로 나눠 저장하는 이유',
         '센서 값이 초마다 들어오고, 조회는 대부분 "최근 몇 시간" 이며, 석 달 지난 데이터는 지웁니다. 이런 데이터를 시간 구간별 조각(청크)으로 나눠 저장하면 좋은 점으로 가장 알맞은 것은?',
         '쓰기·읽기·삭제가 모두 시간 기준이라는 점을 떠올려 보세요.',
         ['최근 청크만 읽고 오래된 청크는 통째로 버린다', '행마다 시각이 있어 기본 키와 인덱스가 필요 없다', '같은 시각에 들어온 중복 값이 저절로 하나로 합쳐진다', '조인 없이도 다른 테이블의 값과 시간으로 묶여 보인다'], 0,
         '들어오는 데이터는 늘 최근 청크에 붙고, "최근 몇 시간" 조회는 그 시간과 겹치는 청크만 읽으면 됩니다(청크 제외). 오래된 데이터는 행을 하나씩 DELETE 하지 않고 청크(테이블)를 통째로 버립니다. '
         '중복을 합치거나 기본 키를 없애 주지는 않습니다.')
b.choice('청크 간격을 정하는 기준',
         '하이퍼테이블의 청크 간격(chunk_time_interval)을 정할 때 TimescaleDB 문서가 권하는 기준으로 맞는 것은?',
         '지금 쓰고 있는 청크가 어디에 있어야 쓰기·읽기가 빠를지 생각해 보세요.',
         ['최근 청크와 그 인덱스가 메모리에 들어갈 크기', '청크 수가 늘지 않도록 1년처럼 길게 잡는다', '청크 하나에 행이 딱 100만 개씩 들어가게 한다', '디스크 파일 하나의 최대 크기에 꼭 맞춘다'], 0,
         '쓰기와 최근 데이터 조회가 몰리는 청크(인덱스 포함)가 메모리에 들어가야 빠릅니다. 문서는 대략 메모리의 25% 안에 최근 청크가 들어가는 간격을 권합니다(기본 7일). '
         '너무 길면 청크가 메모리를 넘고 오래된 데이터를 늦게 지우게 되며, 너무 짧으면 청크가 많아져 계획 비용이 커집니다.')
b.fill('5분 단위 평균',
       '`metrics(ts, host, cpu)` 에서 최근 한 시간을 5분 단위로 묶어 평균 CPU 를 보는 쿼리입니다. 빈칸을 채우세요.',
       'TimescaleDB 의 구간 함수 이름과, 묶은 값으로 나누는 절입니다.',
       "SELECT {0}('5 minutes', ts) AS bucket, avg(cpu)\nFROM metrics\nWHERE ts > now() - interval '1 hour'\n{1} bucket\nORDER BY bucket;",
       ['time_bucket', 'GROUP BY', 'date_trunc', 'PARTITION BY', 'interval', 'ORDER BY'], [0, 1],
       '`time_bucket(\'5 minutes\', ts)` 는 시각을 5분 경계로 내려 같은 구간을 같은 값으로 만듭니다. 그 값으로 `GROUP BY` 하면 구간별 집계가 됩니다. '
       '`date_trunc` 는 분·시처럼 정해진 단위로만 자를 수 있어 5분·15분 같은 간격에는 time_bucket 을 씁니다.')

# ---- 실습 1: CSV 를 하이퍼테이블로 들여오기
SQL1 = r'''SELECT setseed(:seed);
CREATE TEMP TABLE src AS
SELECT t AS ts, 'sensor-' || (1 + floor(random() * 6))::int AS sensor, round((18 + random() * 12)::numeric, 1) AS temp
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-01 00:00+00' + (:days || ' days')::interval - interval '1 minute',
                     interval '7 minutes') t;
\copy src TO '/srv/lab/readings.csv' CSV HEADER
'''
S1 = ts_setup(SQL1, vars={'days': '$(( 3 + RANDOM % 3 ))'}, after='echo $(( $(wc -l < /srv/lab/readings.csv) - 1 )) > /var/tmp/.lab_n\n')
CNT = q("SELECT count(*) FROM show_chunks('readings')")
DIM = q("SELECT count(*) FROM timescaledb_information.dimensions WHERE hypertable_name = 'readings' AND column_name = 'ts' AND time_interval = interval '1 day'")
b.nt('CSV 를 하이퍼테이블로 들여오기',
     TS_NOTE + '\n\n`/srv/lab/readings.csv` 에 센서 측정값이 있습니다(머리줄 `ts,sensor,temp`).\n\n'
     '1. 테이블 `readings`(ts `timestamptz NOT NULL`, sensor `text`, temp `double precision`)를 만들고, **청크 간격 1일**의 하이퍼테이블로 바꾸세요.\n'
     '2. CSV 를 모두 넣으세요(`\\copy` 는 psql 이 파일을 읽어 넣는 명령).\n'
     '3. 만들어진 **청크 수**를 `/srv/lab/chunks.txt` 에 숫자만 적으세요.\n\n'
     '하이퍼테이블 만들기: `SELECT create_hypertable(\'테이블\', by_range(\'시간 열\', INTERVAL \'간격\'));` 청크 목록: `SELECT show_chunks(\'테이블\');`',
     'CSV 가 며칠에 걸쳐 있는지 보면 청크 수를 어림할 수 있습니다. \\copy 에는 CSV HEADER 를 붙입니다.',
     'psql -c "CREATE TABLE readings (ts timestamptz NOT NULL, sensor text, temp double precision)"\n'
     'psql -c "SELECT create_hypertable(\'readings\', by_range(\'ts\', INTERVAL \'1 day\'))"\n'
     'psql -c "\\copy readings FROM \'/srv/lab/readings.csv\' CSV HEADER"\n'
     'psql -At -c "SELECT count(*) FROM show_chunks(\'readings\')" > /srv/lab/chunks.txt\ncat /srv/lab/chunks.txt\n\n'
     '# 하이퍼테이블은 겉으로는 테이블 하나지만 안에서는 하루치씩 청크(자식 테이블)로 나뉘어 저장된다',
     S1,
     [chk('readings 가 청크 간격 1일의 하이퍼테이블이다', f'[ "$({DIM})" = 1 ]'),
      chk('CSV 의 행이 모두 들어갔다', f'[ -s /var/tmp/.lab_n ] && [ "$({q("SELECT count(*) FROM readings")})" = "$(cat /var/tmp/.lab_n)" ]'),
      chk('chunks.txt 가 실제 청크 수와 같다', f'[ "$(tr -d "[:space:]" < {L}/chunks.txt)" = "$({CNT})" ]')])

# ---- 실습 2: 15분 구간 평균이 가장 높은 구간
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE metrics (ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '1 hour'));
INSERT INTO metrics
SELECT t, h, round((25 + random() * 30
        + CASE WHEN h = 'web-2' AND t >= timestamptz '2026-12-01 00:00+00' + (:spike * 15 || ' minutes')::interval
                              AND t <  timestamptz '2026-12-01 00:00+00' + (:spike * 15 + 15 || ' minutes')::interval THEN 25 ELSE 0 END)::numeric, 1)
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-01 03:59:30+00', interval '30 seconds') t,
     unnest(ARRAY['web-1', 'web-2', 'web-3']) h;
'''
ANS2 = ("SELECT to_char(time_bucket('15 minutes', ts), 'HH24:MI') FROM metrics WHERE host = 'web-2' "
        "GROUP BY 1 ORDER BY avg(cpu) DESC LIMIT 1")
S2 = ts_setup(SQL2, vars={'spike': '$(( RANDOM % 16 ))'}, after=f'{q(ANS2)} > /var/tmp/.lab_peak\ngrep -qE "^[0-9]{{2}}:[0-9]{{2}}$" /var/tmp/.lab_peak\n')
b.nt('15분 구간 평균이 가장 높은 때',
     TS_NOTE + '\n\n하이퍼테이블 `metrics(ts, host, cpu)` 에 2026-12-01 00:00~04:00(UTC) 의 서버 세 대 CPU 사용률이 30초마다 있습니다. '
     '`web-2` 가 잠깐 바빴다고 합니다.\n\n`web-2` 의 CPU 를 **15분 구간**으로 묶어 평균을 냈을 때 **평균이 가장 높은 구간의 시작 시각**을 `HH:MM` 형식(예: `01:45`)으로 `/srv/lab/peak.txt` 에 적으세요.',
     'time_bucket 으로 묶고 평균 내림차순으로 정렬해 첫 줄을 보세요. 시각만 뽑으려면 to_char(값, \'HH24:MI\') 를 씁니다.',
     'psql -c "SELECT time_bucket(\'15 minutes\', ts) AS b, round(avg(cpu)::numeric, 1) FROM metrics WHERE host = \'web-2\' GROUP BY b ORDER BY 2 DESC LIMIT 3"\n'
     f'{q(ANS2)} > /srv/lab/peak.txt\ncat /srv/lab/peak.txt\n\n'
     '# 30초 값 그대로 보면 들쭉날쭉해 언제 바빴는지 안 보인다. 구간으로 묶어 평균을 내면 흐름이 보인다',
     S2,
     [chk('peak.txt 가 HH:MM 형식이다', f'grep -qxE "[0-9]{{2}}:[0-9]{{2}}" {L}/peak.txt'),
      chk('가장 바빴던 15분 구간과 같다', f'[ "$(tr -d "[:space:]" < {L}/peak.txt)" = "$(cat /var/tmp/.lab_peak)" ]')])

# ---- 실습 3: 데이터가 빈 구간을 직전 값으로 채우기
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE temps (ts timestamptz NOT NULL, sensor text NOT NULL, temp double precision);
SELECT create_hypertable('temps', by_range('ts', INTERVAL '1 day'));
INSERT INTO temps
SELECT t, 'room-7', round((20 + random() * 6)::numeric, 1)
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-01 01:59+00', interval '2 minutes') t
WHERE NOT (t >= timestamptz '2026-12-01 00:00+00' + (:g1 * 10 || ' minutes')::interval AND t < timestamptz '2026-12-01 00:00+00' + (:g1 * 10 + 10 || ' minutes')::interval)
  AND NOT (t >= timestamptz '2026-12-01 00:00+00' + (:g2 * 10 || ' minutes')::interval AND t < timestamptz '2026-12-01 00:00+00' + (:g2 * 10 + 20 || ' minutes')::interval);
'''
GF = ("SELECT to_char(b, 'HH24:MI'), round(v::numeric, 1) FROM (SELECT time_bucket_gapfill('10 minutes', ts) AS b, locf(avg(temp)) AS v FROM temps "
      "WHERE sensor = 'room-7' AND ts >= '2026-12-01 00:00+00' AND ts < '2026-12-01 02:00+00' GROUP BY 1) s ORDER BY 1")
S3 = ts_setup(SQL3, vars={'g1': '$(( 1 + RANDOM % 4 ))', 'g2': '$(( 6 + RANDOM % 4 ))'}, after=f'psql -AtF, -c "{GF}" > /var/tmp/.lab_gf\n[ "$(wc -l < /var/tmp/.lab_gf)" = 12 ]\n')
b.nt('빈 구간을 직전 값으로 채운 10분 표',
     TS_NOTE + '\n\n`temps` 에 센서 `room-7` 의 온도가 2분마다 있는데, 수집기가 두 번 멈춰 **값이 없는 구간**이 있습니다. '
     '그래프가 끊기지 않게 2026-12-01 00:00~02:00(UTC) 를 **10분 구간 12개**로 묶어 평균을 내고, 값이 없는 구간은 **직전 구간의 값**으로 채우세요.\n\n'
     '결과를 `/srv/lab/filled.csv` 에 12줄, `구간 시작(HH:MM),평균(소수 첫째 자리 반올림)` 형식으로 저장하세요. 예: `00:10,22.4`\n\n'
     'TimescaleDB 에는 빈 구간도 행으로 만들어 주는 구간 함수와, 빈 값을 직전 값으로 채우는 함수가 있습니다(문서의 hyperfunctions). `psql -AtF, -c "..."` 는 머리줄 없이 쉼표로 구분해 찍습니다.',
     '그냥 time_bucket 으로 묶으면 빈 구간은 행 자체가 없어 12줄이 안 됩니다. time_bucket_gapfill(WHERE 에 시간 범위가 있어야 함)과 locf 를 보세요. 둘 다 다른 함수로 감쌀 수 없어서 반올림·시각 모양은 서브쿼리 바깥에서 바꿉니다.',
     f'psql -AtF, -c "{GF}" > /srv/lab/filled.csv\ncat /srv/lab/filled.csv\n\n'
     '# time_bucket_gapfill 이 빈 구간의 행을 만들고, locf(last observation carried forward)가 직전 값을 끌어온다. interpolate() 를 쓰면 앞뒤 값으로 보간한다',
     S3,
     [chk('12줄이다', f'[ "$(grep -c . {L}/filled.csv)" = 12 ]'),
      chk('구간과 값이 모두 맞다(빈 구간은 직전 값)', f'[ -s /var/tmp/.lab_gf ] && [ "$(tr -d " \\r" < {L}/filled.csv | grep .)" = "$(cat /var/tmp/.lab_gf)" ]')])

# ---- 실습 4: 시간 조건이 읽는 청크
SQL4 = r'''CREATE TABLE events (ts timestamptz NOT NULL, kind text, val int);
SELECT create_hypertable('events', by_range('ts', INTERVAL '6 hours'));
INSERT INTO events SELECT t, 'tick', (extract(epoch FROM t)::bigint % 97)::int
FROM generate_series(timestamptz '2026-12-01 00:00+00', timestamptz '2026-12-02 23:59+00', interval '5 minutes') t;
ANALYZE events;
'''
S4 = ts_setup(SQL4, after=r'''H=$(( 1 + RANDOM % 40 )); [ $(( H % 6 )) = 0 ] && H=$(( H + 1 ))
FROM=$(date -u -d "2026-12-01 00:00 UTC + $H hours" '+%Y-%m-%d %H:%M'); TO=$(date -u -d "2026-12-01 00:00 UTC + $(( H + 5 )) hours" '+%Y-%m-%d %H:%M')
echo "$FROM" > /srv/lab/from.txt; echo "$TO" > /srv/lab/to.txt
psql -At -c "SELECT chunk_name FROM timescaledb_information.chunks WHERE hypertable_name = 'events' AND range_start < '$TO+00' AND range_end > '$FROM+00' ORDER BY 1" > /var/tmp/.lab_chunks
[ -s /var/tmp/.lab_chunks ]
''')
b.nt('시간 조건이 읽는 청크 찾기',
     TS_NOTE + '\n\n하이퍼테이블 `events` 는 6시간마다 청크가 나뉘어 이틀치(청크 8개)가 들어 있습니다. '
     '아래 쿼리가 **실제로 읽는 청크 이름**을 실행 계획으로 찾아 `/srv/lab/chunks.txt` 에 한 줄에 하나씩 적으세요(이름순).\n\n'
     '```sql\nSELECT count(*) FROM events\nWHERE ts >= \'<from.txt 의 시각>+00\' AND ts < \'<to.txt 의 시각>+00\';\n```\n\n'
     '시각은 `/srv/lab/from.txt`·`/srv/lab/to.txt` 에 있습니다. 청크 이름은 `_hyper_1_3_chunk` 처럼 생겼고, `EXPLAIN` 을 앞에 붙이면 계획이 나옵니다.',
     '청크가 몇 개인지와 각 청크의 시간 범위는 timescaledb_information.chunks 에서도 볼 수 있습니다. 계획에 나온 청크와 범위를 비교해 보세요.',
     'F=$(cat /srv/lab/from.txt); T=$(cat /srv/lab/to.txt)\n'
     'psql -c "EXPLAIN SELECT count(*) FROM events WHERE ts >= \'$F+00\' AND ts < \'$T+00\'"\n'
     'psql -At -c "EXPLAIN SELECT count(*) FROM events WHERE ts >= \'$F+00\' AND ts < \'$T+00\'" | grep -oE "_hyper_[0-9]+_[0-9]+_chunk" | sort -u > /srv/lab/chunks.txt\n'
     'cat /srv/lab/chunks.txt\n\n'
     '# 시간 조건이 상수면 계획을 세울 때 겹치지 않는 청크를 빼 버린다(청크 제외). 8개 중 겹치는 것만 읽는다',
     S4,
     [chk('chunks.txt 가 있다', f'[ -s {L}/chunks.txt ]'),
      chk('계획이 읽는 청크와 정확히 같다', f'[ "$(grep -oE "_hyper_[0-9]+_[0-9]+_chunk" {L}/chunks.txt | sort -u)" = "$(cat /var/tmp/.lab_chunks)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: EX + '''cat /srv/lab/from.txt /srv/lab/to.txt

# 계획에 나오는 _hyper_ 이름이 실제로 읽는 청크다. 빠짐없이 한 줄에 하나씩 적는다. 시간 범위에 따라 하나만 나오기도 하고 둘이 나오기도 한다
psql -c "EXPLAIN SELECT count(*) FROM events WHERE ts >= '2026-12-01 02:00+00' AND ts < '2026-12-01 07:00+00'"

cat > /srv/lab/chunks.txt <<'EOF'
_hyper_1_1_chunk
_hyper_1_2_chunk
EOF

# 시간 조건이 상수면 계획을 세울 때 겹치지 않는 청크를 빼 버린다(청크 제외). 8개 중 겹치는 것만 읽는다''',
})

if __name__ == '__main__':
    preview(b)
