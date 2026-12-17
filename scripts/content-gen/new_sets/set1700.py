import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1700: NoSQL·시계열 단원 193(시계열 기초와 적재) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1690 은 CSV 적재·15분 평균·gapfill·청크 제외였다. 여기서는 장치별 마지막 값, 한국 날짜로 하루 묶기, 청크 간격 바꾸기, 끊긴 구간 찾기.
# 데이터는 고정 날짜(2026-12-01~)에 setseed 난수로 만들고, 기대값은 setup 이 /var/tmp/.lab_* 에 둔다.
# 실제로 확인한 것(2.32.3): time_bucket('1 day', ts, 'Asia/Seoul') 은 한국 자정(UTC 15:00)에서 끊는다. set_chunk_time_interval 은 새로 만드는 청크에만 적용된다.

DOCS = TS_DOCS + [{"title": "TimescaleDB 문서: last()", "url": "https://docs.timescale.com/api/latest/hyperfunctions/last/"},
                  {"title": "TimescaleDB 문서: set_chunk_time_interval", "url": "https://docs.timescale.com/api/latest/hypertable/set_chunk_time_interval/"}]

b = SetBuilder(1700, '시계열 기초 2: 장치별 마지막 값, 한국 날짜로 묶기, 청크 간격 바꾸기, 끊긴 구간',
               '시계열 테이블에서 자주 하는 네 가지를 해 봅니다. 장치마다 가장 최근 값을 뽑고, UTC 로 저장된 시각을 한국 날짜 기준으로 하루씩 묶고, '
               '이미 데이터가 든 하이퍼테이블의 청크 간격을 바꾸고, 장치가 데이터를 보내지 않은 끊긴 구간을 찾습니다.',
               'linux-nosql', 'NoSQL·시계열', 193, 20, '🕒', DOCS, 1700)
b.use_case = '"장치별 현재 상태" 화면, 한국 날짜 기준 일별 리포트, 수집이 끊긴 장치 알림처럼 시계열 데이터로 자주 만드는 쿼리를 직접 짤 수 있어요.'

b.choice('하루 묶음이 9시간 밀리는 이유',
         'DB 시간대가 UTC 인 하이퍼테이블에서 `time_bucket(\'1 day\', ts)` 로 일별 주문 수를 냈더니, 한국 시간 새벽 0~9시 주문이 전날로 잡힙니다. 원인은?',
         '하루의 경계가 어느 시간대의 자정인지 생각해 보세요.',
         ['UTC 자정으로 끊어서 한국 0~9시가 전날 UTC 다', 'timestamptz 가 한국 시간을 저장하지 못해서다', '청크 간격이 하루라서 경계가 어긋나서다', 'time_bucket 은 날짜 단위 묶기를 못 해서다'], 0,
         'timestamptz 는 절대 시각을 저장하고, 하루 단위 묶기는 기준 시간대의 자정에서 끊습니다. UTC 자정은 한국 오전 9시라 한국 0~9시는 UTC 로 전날입니다. '
         '`time_bucket(\'1 day\', ts, \'Asia/Seoul\')` 처럼 시간대를 주면 한국 자정에서 끊습니다(일광 절약 시간이 있는 지역도 맞게 처리).')
b.choice('청크 간격을 바꾸면',
         '하루 1억 행이 들어오는 하이퍼테이블의 청크 간격이 7일이라 청크가 너무 커졌습니다. `set_chunk_time_interval(\'metrics\', INTERVAL \'1 day\')` 을 실행하면?',
         '이미 만든 청크를 다시 나누는 일은 비쌉니다.',
         ['이후 새로 만드는 청크부터 1일 간격이 된다', '기존 청크가 모두 1일 단위로 다시 나뉜다', '테이블을 잠그고 데이터를 새 청크로 옮긴다', '다음 압축 작업 때 청크가 다시 만들어진다'], 0,
         '청크 간격은 새 청크를 만들 때 쓰는 설정이라 기존 청크는 그대로입니다. 기존 데이터까지 바꾸려면 새 하이퍼테이블에 다시 넣어야 합니다. '
         '흔한 기준은 "최근 청크들(인덱스 포함)이 메모리의 25% 안에 들어가는 크기" 입니다.')
b.choice('장치별 최신 값 쿼리를 빠르게',
         '장치 2만 대의 "현재 값" 화면이 `SELECT DISTINCT ON (device) ... ORDER BY device, ts DESC` 로 느립니다. 가장 먼저 해 볼 것은?',
         '장치마다 가장 최근 한 행만 찾으면 되는 모양입니다.',
         ['(device, ts DESC) 인덱스를 만든다', '청크 간격을 한 시간으로 잘게 줄인다', 'ts 컬럼 하나에만 B-tree 인덱스를 새로 만든다', '테이블 전체를 매번 다시 압축해 둔다'], 0,
         '(device, ts DESC) 인덱스가 있으면 장치마다 인덱스의 첫 항목만 읽습니다. 장치 수가 많으면 장치 목록 테이블에서 LATERAL 로 장치마다 `ORDER BY ts DESC LIMIT 1` 을 하거나, '
         '들어올 때 최신 값 테이블을 갱신(upsert)하는 방법도 씁니다(단원 195). 청크를 줄이거나 ts 인덱스만으로는 장치별 최신을 바로 찾지 못합니다.')
b.fill('한국 날짜로 하루 묶기',
       'UTC 로 저장된 `orders(ts timestamptz)` 를 한국 날짜 기준으로 하루씩 세려고 합니다. 빈칸을 채우세요.',
       '하루 간격과 시간대 이름입니다.',
       "SELECT time_bucket(INTERVAL '{0}', ts, '{1}') AS d, count(*) FROM orders GROUP BY d ORDER BY d;",
       ['1 day', 'Asia/Seoul', '1 month', 'America/New_York', 'UTC', '9 hours'], [0, 1],
       '세 번째 인자로 시간대를 주면 그 시간대의 자정에서 끊습니다. `UTC` 면 한국 오전 9시에 끊기고, `America/New_York` 은 다른 나라 자정입니다. '
       '시간대 약어보다 지역 이름(`Asia/Seoul`)이 안전합니다(일광 절약 시간이 있는 지역도 맞게 처리). `9 hours` 를 더하는 식의 계산은 경계가 어긋나기 쉽습니다.')

# ---- 실습 1: 장치별 마지막 값
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE readings(ts timestamptz NOT NULL, device text NOT NULL, temp double precision NOT NULL);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings
SELECT '2026-12-01'::timestamptz + make_interval(secs => (random() * 2 * 86400)::int), 'dev-' || lpad((1 + (random() * 7)::int)::text, 2, '0'), round((15 + random() * 20)::numeric, 1)
FROM generate_series(1, 6000);
-- 같은 장치·같은 시각이 겹치면 "가장 최근" 이 둘이 되므로 하나만 남긴다(같은 시각은 같은 청크)
DELETE FROM readings a USING readings b WHERE a.device = b.device AND a.ts = b.ts AND a.ctid < b.ctid;
'''
ANS1 = "SELECT DISTINCT ON (device) device || ',' || temp FROM readings ORDER BY device, ts DESC"
b.nt('장치마다 가장 최근 값 뽑기',
     TS_NOTE + '\n\n하이퍼테이블 `readings(ts, device, temp)` 에 장치 여러 대의 온도가 시각 순서 없이 섞여 들어 있습니다. '
     '장치마다 **가장 최근 시각의 온도**를 `/srv/lab/last.csv` 에 `장치,온도` 형식으로 장치 이름 순으로 적으세요(머리글 없음).\n\n예)\n```\ndev-01,22.4\ndev-02,31\n```',
     'TimescaleDB 의 `last(값, 시각)` 집계나 PostgreSQL 의 `DISTINCT ON (device) ... ORDER BY device, ts DESC` 를 쓰세요. `psql -At -F, -c` 로 받으면 쉼표로 나뉩니다.',
     'psql -At -F, -c "SELECT device, last(temp, ts) FROM readings GROUP BY device ORDER BY device" > /srv/lab/last.csv\ncat /srv/lab/last.csv\n\n'
     '# max(temp) 는 가장 높은 값이지 가장 최근 값이 아니다. last(temp, ts) 는 ts 가 가장 큰 행의 temp',
     ts_setup(SQL1, after=f'{q(ANS1)} > /var/tmp/.lab_ans\n'),
     [chk('장치별 최근 값이 맞다', '[ -s /var/tmp/.lab_ans ] && [ "$(tr -d " \\r" < /srv/lab/last.csv | grep .)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 2: 한국 날짜로 하루 묶기
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE orders(ts timestamptz NOT NULL, amount int NOT NULL);
SELECT create_hypertable('orders', by_range('ts', INTERVAL '7 days'));
-- 한국 0~9시(UTC 전날 15~24시)에 몰리게 만든다
INSERT INTO orders
SELECT '2026-12-01 12:00+00'::timestamptz + make_interval(days => d, hours => h, mins => (random() * 59)::int), 1000 + (random() * 9000)::int
FROM generate_series(0, 4) d, LATERAL (SELECT 3 + (random() * 14)::int AS h FROM generate_series(1, 30 + (random() * 40)::int)) x;
'''
ANS2 = ("SELECT d || ',' || count(*) || ',' || sum(amount) FROM (SELECT to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD') AS d, amount FROM orders) x GROUP BY d ORDER BY d")
b.nt('한국 날짜 기준 일별 주문 수와 금액',
     TS_NOTE + '\n\n하이퍼테이블 `orders(ts, amount)` 의 주문을 **한국 날짜(Asia/Seoul) 기준**으로 하루씩 묶어 `/srv/lab/daily.csv` 에 적으세요. 형식은 `날짜,주문 수,금액 합`, 날짜 순입니다(머리글 없음).\n\n'
     '예)\n```\n2026-12-01,12,61000\n2026-12-02,57,301200\n```\nDB 시간대는 UTC 라서 그냥 묶으면 한국 새벽 주문이 전날로 갑니다.',
     '`time_bucket(\'1 day\', ts, \'Asia/Seoul\')` 로 묶고, 날짜를 찍을 때도 `AT TIME ZONE \'Asia/Seoul\'` 로 바꾼 뒤 `to_char(..., \'YYYY-MM-DD\')` 하세요.',
     "psql -At -F, -c \"SELECT to_char(time_bucket('1 day', ts, 'Asia/Seoul') AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD') AS d, count(*), sum(amount) FROM orders GROUP BY 1 ORDER BY 1\" > /srv/lab/daily.csv\n"
     'cat /srv/lab/daily.csv\n\n'
     '# 묶는 경계(time_bucket 의 시간대)와 찍는 날짜(AT TIME ZONE) 둘 다 한국 기준이어야 한다. 하나만 바꾸면 날짜가 하루 어긋나 보인다',
     ts_setup(SQL2, after=f'{q(ANS2)} > /var/tmp/.lab_ans\n'),
     [chk('한국 날짜 기준으로 날짜·수·합이 맞다', '[ -s /var/tmp/.lab_ans ] && [ "$(tr -d " \\r" < /srv/lab/daily.csv | grep .)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 3: 청크 간격 바꾸기
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE metrics(ts timestamptz NOT NULL, host text NOT NULL, cpu double precision);
SELECT create_hypertable('metrics', by_range('ts', INTERVAL '7 days'));
INSERT INTO metrics SELECT t, 'web-' || (1 + (random() * 3)::int), round((random() * 100)::numeric, 1)
FROM generate_series('2026-11-26'::timestamptz, '2026-12-09 23:50'::timestamptz, INTERVAL '10 minutes') t;
'''
MK3 = r'''psql -At -F, -c "SELECT t, 'web-' || (1 + (random() * 3)::int), round((random() * 100)::numeric, 1) FROM generate_series('2026-12-10'::timestamptz, '2026-12-12 23:50'::timestamptz, INTERVAL '10 minutes') t" > /srv/lab/new.csv
psql -At -c "SELECT chunk_name FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' ORDER BY range_start" > /var/tmp/.lab_old
'''
CH3 = ("SELECT count(*) FILTER (WHERE range_start >= '2026-12-10' AND range_end - range_start = INTERVAL '1 day') || ' ' || "
       "count(*) FILTER (WHERE range_start >= '2026-12-10') FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics'")
OLD3 = "SELECT chunk_name FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' AND range_start < '2026-12-10' ORDER BY range_start"
b.nt('새 데이터부터 하루 청크로 받기',
     TS_NOTE + '\n\n하이퍼테이블 `metrics` 는 청크 간격이 7일인데, 데이터가 늘어 하루 간격으로 바꾸기로 했습니다. 기존 청크는 **그대로** 두고:\n'
     '1. 앞으로 만들어지는 청크의 간격을 **1일**로 바꾸고\n2. `/srv/lab/new.csv`(머리글 없음, `ts,host,cpu`)의 새 데이터 사흘 치를 `metrics` 에 넣으세요.\n\n'
     '청크는 `timescaledb_information.chunks` 에서 `range_start`, `range_end` 로 볼 수 있습니다.',
     '`SELECT set_chunk_time_interval(\'metrics\', INTERVAL \'1 day\');` 를 먼저 하고 넣어야 합니다. 넣는 순서가 바뀌면 새 데이터가 7일짜리 청크에 들어갑니다. CSV 는 `\\copy metrics FROM \'/srv/lab/new.csv\' CSV`.',
     "psql -c \"SELECT set_chunk_time_interval('metrics', INTERVAL '1 day')\"\npsql -c \"\\copy metrics FROM '/srv/lab/new.csv' CSV\"\n"
     "psql -c \"SELECT chunk_name, range_start, range_end FROM timescaledb_information.chunks WHERE hypertable_name = 'metrics' ORDER BY range_start\"\n\n"
     '# 기존 청크는 7일 그대로, 12-10 부터는 하루짜리 청크 3개가 생긴다',
     ts_setup(SQL3, after=MK3),
     [chk('새 데이터가 모두 들어갔다', f'[ "$({q("SELECT count(*) FROM metrics WHERE ts >= \'2026-12-10\'")})" = "$(grep -c . /srv/lab/new.csv)" ]'),
      chk('12-10 부터는 하루짜리 청크 3개다', f'[ "$({q(CH3)})" = "3 3" ]'),
      chk('기존 청크는 그대로다', f'[ -s /var/tmp/.lab_old ] && [ "$({q(OLD3)})" = "$(cat /var/tmp/.lab_old)" ]')])

# ---- 실습 4: 끊긴 구간 찾기
SQL4 = r'''SELECT setseed(:seed);
CREATE TABLE heartbeats(ts timestamptz NOT NULL, device text NOT NULL);
SELECT create_hypertable('heartbeats', by_range('ts', INTERVAL '1 day'));
INSERT INTO heartbeats SELECT t, d FROM generate_series('2026-12-01'::timestamptz, '2026-12-01 05:59'::timestamptz, INTERVAL '1 minute') t, unnest(ARRAY['dev-a', 'dev-b', 'dev-c', 'dev-d']) d;
-- 끊긴 구간: 장치마다 0~2개, 길이 3~25분(5분 넘는 것만 답)
CREATE TEMP TABLE g AS SELECT d, '2026-12-01'::timestamptz + make_interval(mins => 10 + k * 150 + (random() * 100)::int) AS s, 6 + (random() * 20)::int AS len
FROM unnest(ARRAY['dev-a', 'dev-b', 'dev-c', 'dev-d']) d, generate_series(0, 1) k WHERE k = 0 OR random() < 0.6;
DELETE FROM heartbeats h USING g WHERE h.device = g.d AND h.ts >= g.s AND h.ts < g.s + make_interval(mins => g.len);
'''
ANS4 = ("SELECT device || ',' || to_char(p, 'HH24:MI') || ',' || to_char(ts, 'HH24:MI') FROM (SELECT device, ts, lag(ts) OVER (PARTITION BY device ORDER BY ts) AS p FROM heartbeats) x "
        "WHERE ts - p > INTERVAL '5 minutes' ORDER BY device, ts")
b.nt('5분 넘게 신호가 끊긴 구간 찾기',
     TS_NOTE + '\n\n장치들은 1분마다 `heartbeats(ts, device)` 에 신호를 남깁니다. 신호와 다음 신호 사이가 **5분을 넘는** 곳을 모두 찾아 `/srv/lab/gaps.csv` 에 적으세요.\n'
     '형식은 `장치,끊기기 전 마지막 신호 HH:MI,다시 온 첫 신호 HH:MI`, 장치 순·시각 순(머리글 없음). 하나도 없으면 빈 파일입니다.\n\n예)\n```\ndev-a,01:12,01:30\n```',
     '`lag(ts) OVER (PARTITION BY device ORDER BY ts)` 로 같은 장치의 직전 신호 시각을 옆에 붙이고, 차이가 5분을 넘는 행만 고르세요. 시각은 `to_char(ts, \'HH24:MI\')`.',
     "psql -At -F, -c \"SELECT device, to_char(p, 'HH24:MI'), to_char(ts, 'HH24:MI') FROM (SELECT device, ts, lag(ts) OVER (PARTITION BY device ORDER BY ts) AS p FROM heartbeats) x WHERE ts - p > INTERVAL '5 minutes' ORDER BY device, ts\" > /srv/lab/gaps.csv\n"
     'cat /srv/lab/gaps.csv\n\n'
     '# 장치별로 나눠야(PARTITION BY device) 다른 장치의 신호가 끼어 끊김을 가리지 않는다. 운영에서는 이 결과로 "수집 끊김" 알림을 만든다',
     ts_setup(SQL4, after=f'{q(ANS4)} > /var/tmp/.lab_ans\n[ -s /var/tmp/.lab_ans ]\n'),
     [chk('끊긴 구간이 모두 맞다', '[ -f /srv/lab/gaps.csv ] && [ "$(tr -d " \\r" < /srv/lab/gaps.csv | grep .)" = "$(cat /var/tmp/.lab_ans)" ]')])

if __name__ == '__main__':
    preview(b)
