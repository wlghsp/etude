import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1725: NoSQL·시계열 단원 193(시계열 기초와 적재) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# 겹침: 1690·1700·1724 를 피해 공간 차원(add_dimension by_hash), 시가·고가·저가·종가 봉(first·last), histogram, 시각 꼴이 다른 두 CSV(에포크 밀리초·한국 시간 문자열) 적재.
# 샌드박스 linux-nosql: ts_setup(TimescaleDB, UTC). 데이터는 고정 날짜(2027-01), 정책은 걸지 않는다.
# 실제로 확인한 것(TimescaleDB 2.32.3, PG17):
#   - add_dimension('t', by_hash('device', 4)) 뒤 timescaledb_information.dimensions 에 dimension_type Space, num_partitions 4 가 나온다.
#     2.32 는 데이터가 있는 하이퍼테이블에도 add_dimension 이 성공한다(옛 버전은 빈 테이블만). 기존 청크는 그대로, 새 청크부터 나뉜다.
#   - 이틀치 장치 20대를 1일·해시 4 로 넣으면 청크 8개.
#   - histogram(x, 20, 30, 5) 는 길이 7 배열(맨 앞 = 최솟값 미만, 맨 뒤 = 최댓값 이상).
#   - to_timestamp(ms / 1000.0) 은 밀리초를 살리고, timestamp 'YYYY-MM-DD HH:MI:SS' AT TIME ZONE 'Asia/Seoul' 은 한국 시각을 UTC 절대 시각으로 바꾼다.

DOCS = TS_DOCS[:1] + [{"title": "TimescaleDB 문서: add_dimension", "url": "https://docs.timescale.com/api/latest/hypertable/add_dimension/"},
                      {"title": "TimescaleDB 문서: first", "url": "https://docs.timescale.com/api/latest/hyperfunctions/first/"},
                      {"title": "TimescaleDB 문서: histogram", "url": "https://docs.timescale.com/api/latest/hyperfunctions/histogram/"}]

b = SetBuilder(1725, '시계열 기초 4: 공간 차원 나누기, 시가·종가 봉, 분포 히스토그램, 시각 꼴이 다른 CSV 적재',
               '하이퍼테이블을 시간에 더해 장치 해시로도 나눠 보고, 주가처럼 구간마다 처음·끝 값이 중요한 데이터를 first·last 로 봉 차트 모양으로 묶고, '
               '응답 시간 분포를 histogram 으로 한 줄에 보고, 에포크 밀리초와 한국 시간 문자열로 따로 들어온 두 CSV 를 같은 UTC 시각으로 맞춰 넣습니다.',
               'linux-nosql', 'NoSQL·시계열', 193, 22, '🕯️', DOCS, 1725)
b.use_case = '시세·센서 데이터를 봉 차트·분포로 요약하고, 시각 꼴이 제각각인 수집 파일을 UTC 로 맞춰 적재하고, 장치가 많은 테이블을 해시로 나누는 판단을 할 수 있어요.'

b.choice('공간 차원(해시)으로 나누는 때',
         '하이퍼테이블을 시간 말고 `device` 해시로도 4개씩 나눌 수 있습니다(`add_dimension`). 이렇게 나누는 것이 의미 있는 경우는?',
         '같은 시간 구간의 청크가 여러 개가 되면, 그 청크들을 어디에 둘 수 있을까요?',
         ['청크를 여러 디스크에 나눠 두고 동시에 읽고 쓸 때', '장치별 최신 값을 인덱스 없이 바로 찾고 싶을 때', '디스크 하나짜리 작은 서버에서 쿼리를 빠르게 할 때', '장치 수가 적어 청크마다 행이 너무 적을 때'], 0,
         '공간 차원은 같은 시간 구간을 해시 칸마다 다른 청크로 나눠, 테이블스페이스(디스크)를 여러 개 붙이거나 병렬로 처리할 때 이득이 있습니다. '
         '디스크 하나짜리 서버에서는 청크 수만 늘어 계획 비용이 커질 수 있어 문서도 대부분은 시간 차원만 쓰라고 권합니다. 장치별 조회는 (device, ts) 인덱스로 해결합니다.')
b.choice('first 와 min 의 차이',
         '1시간 봉의 "시가"(그 시간 첫 거래 가격)를 구하려 합니다. `min(price)` 대신 `first(price, ts)` 를 써야 하는 이유는?',
         '"처음" 은 가격이 가장 낮은 것이 아니라 시각이 가장 이른 것입니다.',
         ['시각이 가장 이른 행의 가격을 골라 준다', '가격이 가장 낮은 행을 더 빨리 찾아 준다', 'NULL 가격을 0 으로 바꿔서 계산해 준다', '구간 안 가격의 평균을 먼저 계산해 준다'], 0,
         '`first(값, 시각)` 은 시각이 가장 이른 행의 값, `last(값, 시각)` 은 가장 늦은 행의 값입니다. min·max 는 값 자체의 최소·최대라 고가·저가에 씁니다. '
         'first·last 는 구간 안 행을 모두 훑으므로 구간이 크면 (symbol, ts) 인덱스와 함께 씁니다. 같은 시각 행이 여럿이면 어느 것이 뽑힐지 정해지지 않으니 중복을 없애 둡니다.')
b.choice('histogram 결과 배열 읽기',
         '`histogram(ms, 0, 500, 5)` 가 `{3,40,25,12,6,4,10}` 을 돌려줬습니다. 맨 끝의 10 은 무엇인가?',
         '구간 5개에 더해 배열 칸이 두 개 더 있습니다.',
         ['500 이상이라 구간 밖에 놓인 값의 수', '400 이상 500 미만 구간의 값의 수', '구간 다섯 개에 들어간 값의 합계 수', '0 보다 작아 구간 밖에 놓인 값의 수'], 0,
         'histogram(값, 최소, 최대, 칸수) 는 칸수 + 2 길이 배열입니다. 맨 앞은 최소 미만, 맨 뒤는 최대 이상의 개수이고, 가운데 칸들은 (최대−최소)/칸수 폭의 구간입니다(여기서는 100ms씩). '
         '이 예에서는 500ms 넘는 느린 요청이 10건이라 꼬리가 길다는 뜻입니다.')
b.fill('1시간 봉 만들기',
       '`trades(ts, symbol, price, qty)` 에서 종목 ABC 의 1시간 봉(시가·고가·저가·종가·거래량)을 냅니다. 빈칸을 채우세요.',
       '시각이 가장 이른 값과 가장 늦은 값을 고르는 함수입니다.',
       "SELECT time_bucket('1 hour', ts) AS h,\n       {0}(price, ts) AS open, max(price) AS high, min(price) AS low,\n       {1}(price, ts) AS close, sum(qty) AS volume\nFROM trades WHERE symbol = 'ABC' GROUP BY h ORDER BY h;",
       ['first', 'last', 'min', 'max', 'lag', 'lead'], [0, 1],
       '`first(price, ts)` 가 시가, `last(price, ts)` 가 종가입니다. min·max 는 저가·고가에 쓰고, lag·lead 는 창 함수라 GROUP BY 집계 자리에 쓸 수 없습니다.')

# ---- 실습 1: 공간 차원
SQL1 = r'''CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, temp double precision);
'''
# psql 의 \copy 줄에서는 :변수 가 풀리지 않아(직접 확인) 날짜 수는 셸에서 넣는다
GEN1 = ("psql -q -c \"\\copy (SELECT t, 'dev-' || lpad(d::text, 2, '0'), round((20 + random() * 10)::numeric, 2) FROM generate_series(timestamptz '2027-01-01 00:00+00', "
        "timestamptz '2027-01-01 00:00+00' + interval '1 day' * $DAYS - interval '10 minutes', interval '10 minutes') t, generate_series(1, 24) d) TO '/srv/lab/readings.csv' WITH (FORMAT csv)\"\n")
DIM1 = q("SELECT count(*) FROM timescaledb_information.dimensions WHERE hypertable_name = 'readings' AND ((column_name = 'ts' AND dimension_type = 'Time' AND time_interval = interval '1 day') OR (column_name = 'device' AND dimension_type = 'Space' AND num_partitions = 4))")
CHK1B = ('[ "$(' + q("SELECT count(*) FROM readings") + ')" = "$(wc -l < /srv/lab/readings.csv)" ] && '
         'N=$(' + q("SELECT count(*) FROM show_chunks('readings')") + '); [ "$N" = "$(( $(cat /var/tmp/.lab_days) * 4 ))" ] && [ "$(tr -d "[:space:]" < /srv/lab/chunks.txt)" = "$N" ]')
b.nt('시간과 장치 해시로 나눈 하이퍼테이블',
     TS_NOTE + '\n\n보통 테이블 `readings(ts, device, temp)` 가 비어 있고, 넣을 데이터 `/srv/lab/readings.csv`(머리줄 없음, 장치 24대, 10분 간격, 며칠치)가 있습니다.\n\n'
     '1. `readings` 를 하이퍼테이블로 만드세요: 시간 차원 `ts` 는 청크 **1일**, 그리고 `device` 해시로 **4칸** 나누는 공간 차원을 더합니다.\n'
     '2. CSV 를 모두 넣으세요.\n'
     '3. 만들어진 청크 수를 `/srv/lab/chunks.txt` 에 숫자만 적고, 왜 그 수인지(날짜 수 × 4) 확인하세요.',
     '먼저 시간 차원(청크 간격 1일)으로 하이퍼테이블을 만들고, 그다음 공간 차원을 따로 더합니다(`add_dimension` 문서의 해시 차원 예를 보세요). 차원 설정은 `timescaledb_information.dimensions` 에서 확인합니다.',
     "psql -c \"SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'))\"\n"
     "psql -c \"SELECT add_dimension('readings', by_hash('device', 4))\"\n"
     "psql -c \"\\copy readings FROM '/srv/lab/readings.csv' WITH (FORMAT csv)\"\n"
     "psql -c \"SELECT column_name, dimension_type, time_interval, num_partitions FROM timescaledb_information.dimensions WHERE hypertable_name = 'readings'\"\n"
     "psql -At -c \"SELECT count(*) FROM show_chunks('readings')\" > /srv/lab/chunks.txt\ncat /srv/lab/chunks.txt\n\n"
     '# 하루마다 장치 해시 칸 4개라 청크가 날짜 수 × 4 다. 공간 차원은 청크를 여러 테이블스페이스에 나눠 둘 때 쓸모가 있다',
     ts_setup(SQL1, body='DAYS=$(( 3 + RANDOM % 4 )); echo $DAYS > /var/tmp/.lab_days\n', after=GEN1),
     [chk('시간 1일 + device 해시 4칸 차원이다', f'[ "$({DIM1})" = 2 ]'),
      chk('CSV 가 모두 들어갔고 청크 수를 맞게 적었다', CHK1B)])

# ---- 실습 2: 봉 차트
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE trades (ts timestamptz NOT NULL, symbol text NOT NULL, price numeric(10,2), qty int);
SELECT create_hypertable('trades', by_range('ts', INTERVAL '1 day'));
INSERT INTO trades
SELECT DISTINCT ON (symbol, ts) ts, symbol, price, qty FROM (
  SELECT timestamptz '2027-01-04 00:00+00' + interval '1 second' * floor(random() * 86400) AS ts, s AS symbol,
         round((CASE s WHEN 'ABC' THEN 100 WHEN 'XYZ' THEN 250 ELSE 40 END * (1 + (random() - 0.5) * 0.1))::numeric, 2) AS price, 1 + floor(random() * 50)::int AS qty
  FROM generate_series(1, 6000) g, unnest(ARRAY['ABC', 'XYZ', 'QQQ']) s) x
ORDER BY symbol, ts;
'''
ANS2 = ("SELECT to_char(h, 'HH24') || ' ' || o || ' ' || hi || ' ' || lo || ' ' || c || ' ' || v FROM (SELECT time_bucket('1 hour', ts) h, first(price, ts) o, max(price) hi, min(price) lo, "
        "last(price, ts) c, sum(qty) v FROM trades WHERE symbol = '$S' AND ts >= timestamptz '2027-01-04 $A:00+00' AND ts < timestamptz '2027-01-04 $A:00+00' + interval '6 hours' GROUP BY h) x ORDER BY h")
b.nt('종목의 1시간 봉 여섯 개',
     TS_NOTE + '\n\n하이퍼테이블 `trades(ts, symbol, price, qty)` 에 세 종목의 2027-01-04 하루 체결이 있습니다(종목마다 같은 시각의 체결은 없습니다).\n\n'
     '`/srv/lab/task.txt` 의 종목·시작 시(UTC, `종목 HH`)부터 **6시간** 동안 1시간 봉을 만들어 `/srv/lab/candles.txt` 에 한 줄씩 적으세요:\n'
     '`HH 시가 고가 저가 종가 거래량` (HH = 그 시간의 시, 시가 = 그 시간 첫 체결가, 종가 = 마지막 체결가, 거래량 = qty 합).',
     '시각이 가장 이른·늦은 행의 값을 고르는 TimescaleDB 집계 함수가 있습니다. 출력은 `psql -At -F\' \'` 로 공백 구분.',
     'read -r S A < /srv/lab/task.txt\n'
     "psql -At -F' ' -c \"SELECT to_char(time_bucket('1 hour', ts), 'HH24'), first(price, ts), max(price), min(price), last(price, ts), sum(qty)\n"
     "  FROM trades WHERE symbol = '$S' AND ts >= timestamptz '2027-01-04 $A:00+00' AND ts < timestamptz '2027-01-04 $A:00+00' + interval '6 hours'\n"
     "  GROUP BY 1 ORDER BY 1\" > /srv/lab/candles.txt\ncat /srv/lab/candles.txt\n\n"
     '# first·last 는 구간 안 행을 모두 훑는다. 봉을 자주 그리면 이 쿼리를 연속 집계로 만들어 둔다',
     ts_setup(SQL2, after='printf "%s %02d\\n" $(shuf -n1 -e ABC XYZ QQQ) $(( RANDOM % 18 )) > /srv/lab/task.txt\n'),
     [chk('여섯 봉의 시가·고가·저가·종가·거래량이 맞다', f'read -r S A < /srv/lab/task.txt; E=$({q(ANS2)}); [ -n "$E" ] && [ "$(awk \'NF{{print $1, $2, $3, $4, $5, $6}}\' /srv/lab/candles.txt)" = "$E" ]')])

# ---- 실습 3: histogram
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE requests (ts timestamptz NOT NULL, service text NOT NULL, ms double precision);
SELECT create_hypertable('requests', by_range('ts', INTERVAL '1 day'));
INSERT INTO requests
SELECT timestamptz '2027-01-06 00:00+00' + interval '1 second' * floor(random() * 86400), s,
       round((CASE WHEN random() < 0.06 THEN 400 + random() * 900 ELSE 20 + random() * random() * 380 END)::numeric, 1)
FROM generate_series(1, 30000) g, unnest(ARRAY['api', 'auth', 'search']) s;
'''
ANS3 = "SELECT histogram(ms, 0, 500, 5) FROM requests WHERE service = '$S' AND ts >= timestamptz '2027-01-06 $A:00+00' AND ts < timestamptz '2027-01-06 $A:00+00' + interval '1 hour'"
b.nt('한 시간 응답 시간 분포를 한 줄로',
     TS_NOTE + '\n\n하이퍼테이블 `requests(ts, service, ms)` 에 서비스 세 개의 응답 시간(밀리초)이 2027-01-06 하루치 있습니다.\n\n'
     '`/srv/lab/task.txt` 의 서비스·시(UTC, `서비스 HH`)에서 한 시간 동안의 응답 시간을 **0~500ms 를 100ms 씩 5칸**으로 나눈 분포를 TimescaleDB 의 `histogram` 으로 구해, 결과 배열을 그대로(`{a,b,...}` 꼴) `/srv/lab/hist.txt` 에 적으세요. '
     '그리고 500ms 이상인 요청 수(배열의 마지막 칸)를 `/srv/lab/slow.txt` 에 숫자만 적으세요.',
     '`histogram(값, 최소, 최대, 칸수)` 는 집계 함수라 WHERE 로 범위를 고른 뒤 한 줄을 돌려줍니다. 배열 길이는 칸수 + 2 입니다.',
     'read -r S A < /srv/lab/task.txt\n'
     "psql -At -c \"SELECT histogram(ms, 0, 500, 5) FROM requests WHERE service = '$S' AND ts >= timestamptz '2027-01-06 $A:00+00' AND ts < timestamptz '2027-01-06 $A:00+00' + interval '1 hour'\" > /srv/lab/hist.txt\n"
     "tr -d '{}' < /srv/lab/hist.txt | awk -F, '{print $NF}' > /srv/lab/slow.txt\ncat /srv/lab/hist.txt /srv/lab/slow.txt\n\n"
     '# 평균만 보면 느린 꼬리가 묻힌다. 분포를 시간마다 남겨 두면 "언제부터 꼬리가 길어졌나" 를 볼 수 있다',
     ts_setup(SQL3, after='printf "%s %02d\\n" $(shuf -n1 -e api auth search) $(( RANDOM % 24 )) > /srv/lab/task.txt\n'),
     [chk('분포 배열이 맞다', f'read -r S A < /srv/lab/task.txt; E=$({q(ANS3)}); [ -n "$E" ] && [ "$(tr -d "[:space:]" < /srv/lab/hist.txt)" = "$E" ]'),
      chk('500ms 이상 요청 수가 맞다', f'read -r S A < /srv/lab/task.txt; E=$({q(ANS3)}); [ "$(tr -d "[:space:]" < /srv/lab/slow.txt)" = "$(echo "$E" | tr -d "{{}}" | awk -F, \'{{print $NF}}\')" ]')])

# ---- 실습 4: 시각 꼴이 다른 두 CSV
PY4 = r'''
import random, time
base = 1799020800  # 2027-01-04 00:00 UTC
rows = []
app, gw = [], []
for i in range(1500):
    t_ms = (base + random.randint(0, 2 * 86400)) * 1000 + random.randint(0, 999)
    d = 'app-%d' % random.randint(1, 5); v = round(random.uniform(0, 100), 2)
    app.append('%d,%s,%.2f' % (t_ms, d, v)); rows.append((t_ms, d, v))
for i in range(1500):
    t = base + random.randint(0, 2 * 86400)
    d = 'gw-%d' % random.randint(1, 5); v = round(random.uniform(0, 100), 2)
    gw.append('%s,%s,%.2f' % (time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t + 9 * 3600)), d, v)); rows.append((t * 1000, d, v))
open('/srv/lab/app.csv', 'w').write('ts_ms,device,value\n' + '\n'.join(app) + '\n')
open('/srv/lab/gateway.csv', 'w').write('local_time_kst,device,value\n' + '\n'.join(gw) + '\n')
open('/var/tmp/.lab_rows', 'w').write('\n'.join(sorted('%d %s %.2f' % r for r in rows)))
'''
SQL4 = r'''CREATE TABLE readings (ts timestamptz NOT NULL, device text NOT NULL, value double precision);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
'''
GOT4 = q("SELECT (extract(epoch FROM ts) * 1000)::bigint || ' ' || device || ' ' || to_char(value, 'FM990.00') FROM readings")
b.nt('에포크 밀리초와 한국 시간 문자열을 같은 UTC 로',
     TS_NOTE + '\n\n두 수집원이 같은 하이퍼테이블 `readings(ts timestamptz, device, value)` 에 들어가야 할 CSV 를 따로 보냈습니다(둘 다 머리줄 있음).\n'
     '- `/srv/lab/app.csv`: `ts_ms,device,value` — `ts_ms` 는 유닉스 에포크 **밀리초**\n'
     '- `/srv/lab/gateway.csv`: `local_time_kst,device,value` — 시간대 표시가 없는 **한국 시간** 문자열(`2027-01-04 18:30:05`)\n\n'
     '두 파일의 3,000행을 모두 `readings` 에 **올바른 절대 시각**으로 넣으세요(밀리초도 살리고, 한국 시간은 UTC 로 9시간 빼서 저장되어야 합니다).',
     '형이 다른 열은 먼저 임시 테이블(`ts_ms bigint`, `local_time timestamp`)에 `\\copy` 로 넣고 `INSERT ... SELECT` 로 바꿔 옮기면 편합니다. '
     "`to_timestamp(초)` 는 소수 초를 받고, `timestamp '...' AT TIME ZONE 'Asia/Seoul'` 은 \"한국 벽시계 시각\" 을 절대 시각으로 바꿉니다. 시간대 없는 문자열을 바로 timestamptz 로 넣으면 세션 시간대(UTC)로 읽힙니다.",
     "psql -c 'CREATE TEMP TABLE a (ts_ms bigint, device text, value double precision)' \\\n"
     "     -c \"\\copy a FROM '/srv/lab/app.csv' WITH (FORMAT csv, HEADER)\" \\\n"
     "     -c 'INSERT INTO readings SELECT to_timestamp(ts_ms / 1000.0), device, value FROM a'\n"
     "psql -c 'CREATE TEMP TABLE g (local_time timestamp, device text, value double precision)' \\\n"
     "     -c \"\\copy g FROM '/srv/lab/gateway.csv' WITH (FORMAT csv, HEADER)\" \\\n"
     "     -c \"INSERT INTO readings SELECT local_time AT TIME ZONE 'Asia/Seoul', device, value FROM g\"\n"
     "psql -c 'SELECT device, min(ts), max(ts), count(*) FROM readings GROUP BY 1 ORDER BY 1'\n\n"
     '# 수집원마다 시각 꼴을 문서로 정해 두고, 적재할 때 한 번만 UTC 절대 시각으로 바꾼다. 저장은 늘 timestamptz',
     ts_setup(SQL4, after=put('/var/tmp/.s.py', PY4) + '\npython3 /var/tmp/.s.py; rm -f /var/tmp/.s.py\n'),
     [chk('3,000행이 밀리초·시간대까지 맞게 들어갔다', f'[ -s /var/tmp/.lab_rows ] && [ "$({GOT4} | sort)" = "$(sort /var/tmp/.lab_rows)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''cat /srv/lab/task.txt

# first(price, ts) 는 구간에서 시각이 가장 이른 값, last 는 가장 늦은 값이다
psql -At -F' ' -c "
SELECT to_char(time_bucket('1 hour', ts), 'HH24'), first(price, ts), max(price), min(price), last(price, ts), sum(qty)
FROM trades
WHERE symbol = 'QQQ' AND ts >= timestamptz '2027-01-04 12:00+00' AND ts < timestamptz '2027-01-04 12:00+00' + interval '6 hours'
GROUP BY 1 ORDER BY 1" > /srv/lab/candles.txt
cat /srv/lab/candles.txt

# first·last 는 구간 안 행을 모두 훑는다. 봉을 자주 그리면 이 쿼리를 연속 집계로 만들어 둔다''',
    7: EX + '''cat /srv/lab/task.txt

# histogram(값, 최소, 최대, 칸 수). 결과의 맨 앞 칸은 최소 미만, 맨 뒤 칸은 최대 이상의 수다
psql -At -c "SELECT histogram(ms, 0, 500, 5) FROM requests WHERE service = 'search' AND ts >= timestamptz '2027-01-06 21:00+00' AND ts < timestamptz '2027-01-06 21:00+00' + interval '1 hour'" > /srv/lab/hist.txt
cat /srv/lab/hist.txt

# 맨 뒤 칸을 적는다
echo 73 > /srv/lab/slow.txt

# 평균만 보면 느린 꼬리가 묻힌다. 분포를 시간마다 남겨 두면 "언제부터 꼬리가 길어졌나" 를 볼 수 있다''',
})

if __name__ == '__main__':
    preview(b)
