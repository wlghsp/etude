import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_DOCS, TS_NOTE, put, ts_setup, q
# 세트 1709: NoSQL·시계열 단원 195(실시간 처리) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1699 는 이동 평균·이상 감지·늦은 이벤트 가르기·최신 값 upsert 였다. 여기서는 세션 창(쉬는 틈으로 나누기), 창마다 1등, 재전송 중복 막기(하이퍼테이블 고유 인덱스는 시간 열 포함),
#   들어오는 즉시 알림(트리거 + NOTIFY).
# 기대값은 setup 이 SQL 로 계산해 /var/tmp/.lab_* 에 둔다(채점 기준용, 학습자 화면에는 없음).
# 실제로 확인한 것(PG17): psql -c 'LISTEN ch' -c 'INSERT ...' 처럼 한 세션에서 이어 실행하면 커밋된 알림이 다음 명령 뒤에
#   'Asynchronous notification "ch" with payload "..." received' 로 찍힌다. 하이퍼테이블의 고유 인덱스는 파티션 열(ts)을 포함해야 한다.

DOCS = TS_DOCS + [{"title": "PostgreSQL 문서: NOTIFY", "url": "https://www.postgresql.org/docs/17/sql-notify.html"},
                  {"title": "TimescaleDB 문서: Hypertables and unique indexes", "url": "https://docs.timescale.com/use-timescale/latest/hypertables/hypertables-and-unique-indexes/"},
                  {"title": "PostgreSQL 문서: INSERT ... ON CONFLICT", "url": "https://www.postgresql.org/docs/17/sql-insert.html#SQL-ON-CONFLICT"}]
SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d " \\r" < {f} | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1709, '실시간 처리 2: 세션 창, 창마다 1등, 재전송 중복 막기, 들어오는 즉시 알림',
               '흘러 들어오는 이벤트를 다루는 패턴 네 가지를 SQL 로 해 봅니다. 쉬는 틈으로 활동을 세션으로 나누는 세션 창, 5분 창마다 가장 많이 본 페이지, '
               '같은 이벤트가 두 번 와도 한 번만 남기는 중복 막기, 값이 들어오는 순간 기준을 넘으면 바로 알리는 트리거와 NOTIFY 입니다.',
               'linux-nosql', 'NoSQL·시계열', 195, 35, '⚡', DOCS, 1709)
b.use_case = '사용자 방문 세션 분석, 실시간 인기 페이지, 메시지 재전송으로 생기는 중복, 임계값 알림처럼 실시간 데이터 파이프라인의 기본 처리를 SQL 로 직접 만들 수 있어요.'

b.choice('세 가지 창',
         '클릭 이벤트를 "사용자가 30분 넘게 쉬면 새 묶음" 으로 나누려 합니다. 이런 창을 무엇이라 하나?',
         '창 크기가 정해져 있지 않고 데이터의 쉬는 틈이 경계를 정합니다.',
         ['세션 창(틈이 경계)', '고정 창(텀블링)', '움직이는 창(슬라이딩)', '도약 창(호핑)'], 0,
         '고정 창은 겹치지 않는 같은 크기(예: 5분마다), 움직이는 창은 이벤트마다 직전 N분, 도약 창은 같은 크기가 일정 간격으로 겹치며 나아갑니다. '
         '세션 창은 사용자별로 쉬는 틈(gap)이 경계라 크기가 제각각입니다. SQL 에서는 lag 로 직전 시각과의 차이를 보고 누적 합으로 세션 번호를 매깁니다.')
b.choice('하이퍼테이블에 고유 제약 걸기',
         '이벤트 하이퍼테이블(`ts` 로 분할)에 `CREATE UNIQUE INDEX ON events (event_id)` 를 하자 오류가 납니다. 이유는?',
         '고유성 검사는 청크 하나 안에서만 할 수 있습니다.',
         ['고유 인덱스에 분할 열 ts 가 빠져 있어서다', 'event_id 가 문자열이라 고유 인덱스를 못 만든다', '하이퍼테이블은 고유 인덱스를 아예 못 만든다', '압축을 먼저 켜야 고유 인덱스를 만들 수 있다'], 0,
         '청크마다 따로 인덱스가 있어서, 여러 청크에 걸친 고유성은 보장할 수 없습니다. 그래서 고유 인덱스·기본 키에는 분할 열을 넣어야 합니다(`(event_id, ts)`). '
         '재전송된 이벤트는 같은 ts 를 들고 오므로 이 조합으로 중복을 막을 수 있습니다. ts 가 바뀌어 오는 경우는 따로 중복 테이블을 둡니다.')
b.choice('LISTEN/NOTIFY 의 한계',
         '센서 값이 기준을 넘으면 트리거가 `pg_notify` 로 알리고, 알림 서비스가 LISTEN 합니다. 맞는 설명은?',
         '알림은 큐에 쌓이는 메시지가 아닙니다.',
         ['듣고 있지 않던 동안의 알림은 받을 수 없다', '알림은 트랜잭션이 롤백돼도 전달된다', '알림은 디스크에 남아 재시작 뒤에도 온다', '알림 하나를 여러 리스너 중 하나만 받는다'], 0,
         'NOTIFY 는 커밋될 때 그 순간 LISTEN 중인 세션 모두에 전달되고, 롤백되면 버려집니다. 연결이 끊긴 동안의 알림은 사라지므로, 놓치면 안 되는 알림은 테이블에 기록하고 '
         'NOTIFY 는 "새것이 있다" 는 신호로만 써서 받는 쪽이 테이블을 다시 읽게 합니다.')
b.fill('중복이면 건너뛰며 넣기',
       '`events` 에 `(event_id, ts)` 고유 인덱스가 있습니다. 재전송으로 같은 이벤트가 와도 오류 없이 건너뛰게 넣습니다. 빈칸을 채우세요.',
       '충돌을 다루는 절과 그 동작입니다.',
       "INSERT INTO events (event_id, ts, user_id) VALUES ('e-17', '2026-12-01 10:00', 'u3')\n{0} (event_id, ts) {1};",
       ['ON CONFLICT', 'DO NOTHING', 'ON DUPLICATE KEY', 'DO UPDATE', 'IF NOT EXISTS', 'IGNORE'], [0, 1],
       '`ON CONFLICT (열) DO NOTHING` 은 고유 제약에 걸린 행만 조용히 건너뜁니다. 늦게 온 값으로 고치려면 `DO UPDATE SET ... = EXCLUDED....` 입니다. `ON DUPLICATE KEY` 는 MySQL 문법입니다.')

# ---- 실습 1: 세션 창
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE clicks(ts timestamptz NOT NULL, user_id text NOT NULL, page text NOT NULL);
SELECT create_hypertable('clicks', by_range('ts', INTERVAL '1 day'));
-- 사용자마다 활동 덩어리 몇 개(덩어리 사이 35분~3시간 쉼, 덩어리 안 1~20분 간격)
INSERT INTO clicks
SELECT t, u, 'p' || (random() * 9)::int FROM (
  WITH RECURSIVE s(u, k, t) AS (
    SELECT u, 0, '2026-12-01 08:00'::timestamptz + make_interval(mins => (random() * 60)::int) FROM unnest(ARRAY['u1', 'u2', 'u3', 'u4', 'u5']) u
    UNION ALL
    SELECT u, k + 1, t + CASE WHEN random() < 0.2 THEN make_interval(mins => 35 + (random() * 145)::int) ELSE make_interval(mins => 1 + (random() * 19)::int) END FROM s WHERE k < 40
  ) SELECT u, t FROM s) x(u, t);
-- 딱 30분 쉼(같은 세션)과 30분 1초 쉼(새 세션) 경계를 하나씩
INSERT INTO clicks SELECT max(ts) + INTERVAL '30 minutes', 'u1', 'edge' FROM clicks WHERE user_id = 'u1';
INSERT INTO clicks SELECT max(ts) + INTERVAL '30 minutes 1 second', 'u1', 'edge2' FROM clicks WHERE user_id = 'u1';
'''
ANS1 = ("SELECT user_id || ' ' || count(*) || ' ' || max(mins) FROM (SELECT user_id, sid, round(extract(epoch FROM max(ts) - min(ts)) / 60)::int AS mins FROM ("
        "SELECT user_id, ts, sum(CASE WHEN gap > INTERVAL '30 minutes' THEN 1 ELSE 0 END) OVER (PARTITION BY user_id ORDER BY ts) AS sid FROM ("
        "SELECT user_id, ts, ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) AS gap FROM clicks) g) a GROUP BY user_id, sid) b GROUP BY user_id ORDER BY user_id")
b.nt('30분 넘게 쉬면 새 세션으로 나누기',
     TS_NOTE + '\n\n`clicks(ts, user_id, page)` 를 사용자별 **세션**으로 나누세요. 같은 사용자의 직전 클릭과 **30분을 넘게**(30분 정각은 같은 세션) 떨어지면 새 세션입니다.\n\n'
     '`/srv/lab/sessions.txt` 에 사용자 순으로 `사용자 세션수 가장긴세션분` 을 적으세요. 세션 길이는 그 세션 첫 클릭부터 마지막 클릭까지, 분 단위 반올림입니다(클릭 하나면 0).\n\n예)\n```\nu1 7 95\n```',
     '`lag(ts) OVER (PARTITION BY user_id ORDER BY ts)` 로 직전 클릭과의 차이를 보고, 30분을 넘으면 1 아니면 0 을 매겨 `sum(...) OVER (... ORDER BY ts)` 로 누적하면 세션 번호가 됩니다. 창 함수 안에 창 함수를 넣을 수는 없으니 lag 는 안쪽 서브쿼리에서 먼저 계산하세요.',
     "psql -At -F' ' -c \"\nSELECT user_id, count(*), max(mins) FROM (\n  SELECT user_id, sid, round(extract(epoch FROM max(ts) - min(ts)) / 60)::int AS mins FROM (\n"
     "    SELECT user_id, ts, sum(CASE WHEN gap > INTERVAL '30 minutes' THEN 1 ELSE 0 END) OVER (PARTITION BY user_id ORDER BY ts) AS sid FROM (\n"
     "      SELECT user_id, ts, ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) AS gap FROM clicks) g) a\n  GROUP BY user_id, sid) b\nGROUP BY user_id ORDER BY user_id\" > /srv/lab/sessions.txt\ncat /srv/lab/sessions.txt\n\n"
     '# 경계 조건(초과인지 이상인지)을 분명히 정해야 결과가 흔들리지 않는다. 스트림 처리기(Flink 등)의 세션 창은 마지막 이벤트 뒤 gap 만큼 더 기다렸다 창을 닫는다',
     ts_setup(SQL1, after=f'{q(ANS1)} > /var/tmp/.lab_ans\n'),
     [chk('사용자별 세션 수와 가장 긴 세션이 맞다', SAME.format(a='.lab_ans', f='/srv/lab/sessions.txt').replace('tr -d " \\r"', 'tr -s " " | tr -d "\\r"'))])

# ---- 실습 2: 창마다 1등
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE views(ts timestamptz NOT NULL, page text NOT NULL);
SELECT create_hypertable('views', by_range('ts', INTERVAL '1 day'));
INSERT INTO views SELECT '2026-12-01 12:00'::timestamptz + make_interval(secs => (random() * 3600)::int),
  (ARRAY['home', 'search', 'cart', 'item', 'event', 'login'])[1 + floor(power(random(), 1.6) * 6)::int] FROM generate_series(1, 2500);
'''
ANS2 = ("SELECT to_char(b, 'HH24:MI') || ' ' || page || ' ' || n FROM (SELECT time_bucket('5 minutes', ts) AS b, page, count(*) AS n, "
        "row_number() OVER (PARTITION BY time_bucket('5 minutes', ts) ORDER BY count(*) DESC, page) AS r FROM views GROUP BY 1, 2) x WHERE r = 1 ORDER BY b")
b.nt('5분 창마다 가장 많이 본 페이지',
     TS_NOTE + '\n\n`views(ts, page)` 는 12:00~13:00 페이지 조회입니다. 5분 고정 창(`time_bucket(\'5 minutes\', ts)`)마다 **조회가 가장 많은 페이지 하나**를 골라 '
     '`/srv/lab/top.txt` 에 시각 순으로 `HH:MI 페이지 조회수` 를 적으세요. 조회수가 같으면 페이지 이름이 사전순으로 앞선 것을 고릅니다.\n\n예)\n```\n12:00 home 61\n12:05 search 58\n```',
     '창과 페이지로 묶어 센 뒤 `row_number() OVER (PARTITION BY 창 ORDER BY count(*) DESC, page)` 가 1 인 것만 고르세요. `DISTINCT ON (창) ... ORDER BY 창, count(*) DESC, page` 도 됩니다.',
     "psql -At -F' ' -c \"SELECT DISTINCT ON (b) to_char(b, 'HH24:MI'), page, n FROM (SELECT time_bucket('5 minutes', ts) AS b, page, count(*) AS n FROM views GROUP BY 1, 2) x ORDER BY b, n DESC, page\" > /srv/lab/top.txt\n"
     'cat /srv/lab/top.txt\n\n'
     '# 실시간 대시보드의 "지금 인기" 는 창마다 상위 N 을 계산한다. 동점 처리 규칙을 정하지 않으면 새로 고칠 때마다 1등이 바뀌어 보인다',
     ts_setup(SQL2, after=f'{q(ANS2)} > /var/tmp/.lab_ans\n'),
     [chk('창마다 1등 페이지와 조회수가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/top.txt').replace('tr -d " \\r"', 'tr -s " " | tr -d "\\r"'))])

# ---- 실습 3: 재전송 중복 막기
SQL3 = r'''SELECT setseed(:seed);
CREATE TABLE events(event_id text NOT NULL, ts timestamptz NOT NULL, user_id text NOT NULL, amount int NOT NULL);
SELECT create_hypertable('events', by_range('ts', INTERVAL '1 day'));
INSERT INTO events SELECT 'e-' || i, '2026-12-01'::timestamptz + make_interval(secs => i * 60), 'u' || (i % 7), 100 * (1 + (random() * 20)::int) FROM generate_series(1, 2000) i;
'''
MK3 = r'''psql -At -F, -c "SELECT event_id, ts, user_id, amount FROM (SELECT * FROM events WHERE random() < 0.15 UNION ALL SELECT 'e-' || i, '2026-12-01'::timestamptz + make_interval(secs => i * 60), 'u' || (i % 7), 100 * (1 + (random() * 20)::int) FROM generate_series(2001, 2300) i) x ORDER BY random()" > /tmp/b1
head -40 /tmp/b1 > /tmp/b2
cat /tmp/b1 /tmp/b2 > /srv/lab/batch.csv; rm -f /tmp/b1 /tmp/b2
psql -At -c "SELECT count(*) FROM events" > /var/tmp/.lab_n0
'''
UIX = ("SELECT count(*) FROM pg_index i JOIN pg_class c ON c.oid = i.indrelid WHERE c.relname = 'events' AND i.indisunique "
       "AND (SELECT array_agg(a.attname::text ORDER BY a.attname) FROM pg_attribute a WHERE a.attrelid = c.oid AND a.attnum = ANY(i.indkey)) = ARRAY['event_id', 'ts']")
DUP3 = "SELECT count(*) - count(DISTINCT (event_id, ts)) FROM events"
CNT3 = "SELECT count(*) FROM events WHERE event_id ~ '^e-(200[1-9]|20[1-9][0-9]|2[1-2][0-9][0-9]|2300)$'"
b.nt('재전송된 이벤트가 섞인 묶음을 한 번씩만 넣기',
     TS_NOTE + '\n\n이벤트 하이퍼테이블 `events(event_id, ts, user_id, amount)` 에 큐에서 받은 묶음 `/srv/lab/batch.csv`(머리글 없음, 위 열 순서)를 넣어야 합니다. '
     '큐가 "적어도 한 번" 전달이라 묶음에는 **이미 들어간 이벤트**와 **묶음 안에서 두 번 나온 이벤트**가 섞여 있습니다(재전송된 것은 event_id·ts 가 같음).\n'
     '1. 같은 `(event_id, ts)` 가 두 번 들어가지 못하게 고유 인덱스를 만드세요.\n2. 묶음의 새 이벤트는 모두, 한 번씩만 넣으세요.',
     '`CREATE UNIQUE INDEX ON events (event_id)` 는 하이퍼테이블에서 거부됩니다(분할 열 ts 가 빠짐). CSV 는 임시 테이블에 `\\copy` 한 뒤 `INSERT ... SELECT ... ON CONFLICT (event_id, ts) DO NOTHING` 으로 옮기세요.',
     'psql -c "CREATE UNIQUE INDEX events_uid ON events (event_id, ts)"\n'
     "psql <<'EOF'\nCREATE TEMP TABLE batch (LIKE events);\n\\copy batch FROM '/srv/lab/batch.csv' CSV\n"
     "INSERT INTO events SELECT * FROM batch ON CONFLICT (event_id, ts) DO NOTHING;\nEOF\npsql -c \"SELECT count(*), count(DISTINCT event_id) FROM events\"\n\n"
     '# 묶음 안의 중복도 ON CONFLICT 가 걸러 준다(같은 INSERT 안에서 같은 키가 두 번 오면 첫 번째만 들어가고 두 번째는 충돌로 건너뜀). DO UPDATE 였다면 같은 명령 안 두 번 고치기라 오류가 난다',
     ts_setup(SQL3, after=MK3),
     [chk('(event_id, ts) 고유 인덱스가 있다', f'[ "$({q(UIX)})" -ge 1 ]'),
      chk('중복 없이 새 이벤트 300개가 들어갔다', f'[ "$({q(DUP3)})" = 0 ] && [ "$({q(CNT3)})" = 300 ] && [ "$({q("SELECT count(*) FROM events")})" = $(( $(cat /var/tmp/.lab_n0) + 300 )) ]')])

# ---- 실습 4: 들어오는 즉시 알림
SQL4 = r'''CREATE TABLE readings(ts timestamptz NOT NULL, sensor text NOT NULL, temp double precision NOT NULL);
SELECT create_hypertable('readings', by_range('ts', INTERVAL '1 day'));
INSERT INTO readings SELECT t, 's' || (1 + (random() * 3)::int), 20 + random() * 30 FROM generate_series('2026-12-01'::timestamptz, '2026-12-01 06:00', INTERVAL '1 minute') t;
'''
NOTI = ('S=s$(( 1000 + $(od -An -N4 -tu4 /dev/urandom) % 900000 )); '
        "OUT=$(timeout 10 psql -At -c 'LISTEN temp_alert' "
        "-c \"INSERT INTO readings VALUES (now(), '$S', 85.5)\" -c \"INSERT INTO readings VALUES (now(), '$S', 79.9)\" "
        "-c \"INSERT INTO readings VALUES (now(), '$S', 80)\" -c \"INSERT INTO readings VALUES (now(), '$S', 91)\" -c 'SELECT 1' 2>&1); "
        'N=$(echo "$OUT" | grep -c "Asynchronous notification \\"temp_alert\\""); '
        'echo "$OUT" | grep -q "payload \\"$S:85.5\\"" && echo "$OUT" | grep -q "payload \\"$S:91\\"" && [ "$N" = 2 ] && '
        f'[ "$({q("SELECT count(*) FROM readings WHERE sensor = \'$S\'")})" = 4 ]')
b.nt('80도를 넘는 값이 들어오는 순간 알리기',
     TS_NOTE + '\n\n`readings(ts, sensor, temp)` 에 값이 들어올 때 **temp 가 80 을 넘으면**(80 은 아님) 채널 `temp_alert` 로 바로 알리도록 트리거를 만드세요. '
     '알림 내용(payload)은 `센서:온도` 입니다(예: `s3:85.5`). 값 넣기는 그대로 성공해야 합니다.\n\n'
     '확인: `psql -c \'LISTEN temp_alert\' -c "INSERT INTO readings VALUES (now(), \'s9\', 90)" -c \'SELECT 1\'` 하면 `Asynchronous notification "temp_alert" with payload "s9:90"` 이 찍힙니다.',
     'PL/pgSQL 트리거 함수 안에서 `IF NEW.temp > 80 THEN PERFORM pg_notify(\'temp_alert\', NEW.sensor || \':\' || NEW.temp); END IF; RETURN NEW;` 하고, '
     '`CREATE TRIGGER ... AFTER INSERT ON readings FOR EACH ROW EXECUTE FUNCTION ...` 로 겁니다.',
     "psql <<'EOF'\nCREATE FUNCTION temp_alert() RETURNS trigger LANGUAGE plpgsql AS $$\nBEGIN\n"
     "  IF NEW.temp > 80 THEN PERFORM pg_notify('temp_alert', NEW.sensor || ':' || NEW.temp); END IF;\n  RETURN NEW;\nEND $$;\n"
     "CREATE TRIGGER readings_alert AFTER INSERT ON readings FOR EACH ROW EXECUTE FUNCTION temp_alert();\nEOF\n"
     "psql -c 'LISTEN temp_alert' -c \"INSERT INTO readings VALUES (now(), 's9', 90)\" -c 'SELECT 1'\n\n"
     '# 알림은 커밋될 때 보내진다(롤백되면 없음). 하이퍼테이블의 행 트리거는 청크마다 걸려 동작한다. 놓치면 안 되면 알림을 테이블에도 남겨 두고 NOTIFY 는 깨우는 신호로만 쓴다',
     ts_setup(SQL4),
     [chk('80 초과 값 두 개만 알리고, 값은 모두 들어갔다', NOTI)])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/sessions.sql', runs=["psql -At -F' ' -f /srv/lab/sessions.sql > /srv/lab/sessions.txt; cat /srv/lab/sessions.txt"], mark='--', run=True, hint="조건에 따라 값을 고르는 식은 `CASE WHEN 조건 THEN 1 ELSE 0 END`, 30분은 `interval '30 minutes'` 입니다. `sum(is_new) OVER (PARTITION BY ... ORDER BY ...)` 는 처음부터 지금 행까지 더해 갑니다.", code=r'''
-- 실행: psql -At -F' ' -f /srv/lab/sessions.sql > /srv/lab/sessions.txt
WITH clicks_gap AS (          -- 1) 클릭마다 같은 사용자의 앞 클릭과 얼마나 떨어졌는지
  SELECT user_id, ts, ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) AS gap FROM clicks
), clicks_flag AS (           -- 2) 새 세션이 시작되는 클릭이면 1, 아니면 0
  SELECT user_id, ts,
    #[ gap 이 30분을 넘으면 1, 아니면 0 이 되는 식을 CASE 로 적는다. 첫 클릭은 gap 이 NULL 이라 0 이 된다
    #> 정각 30분은 같은 세션이므로 >= 가 아니라 > 다
    #| 0
    CASE WHEN gap > interval '30 minutes' THEN 1 ELSE 0 END
    #]
    AS is_new FROM clicks_gap
), clicks_session AS (        -- 3) 사용자마다 시각순으로 1 을 더해 가면 세션 번호가 된다
  SELECT user_id, ts,
    #[ 사용자별, 시각순으로 is_new 를 처음부터 지금까지 더한다(sum 에 OVER 를 붙인다)
    #> 1 이 나올 때마다 번호가 하나 커지고, 0 인 클릭은 앞 클릭과 같은 번호를 받는다
    #| 0
    sum(is_new) OVER (PARTITION BY user_id ORDER BY ts)
    #]
    AS session_no FROM clicks_flag
), sessions AS (              -- 4) 세션마다 길이(분)
  SELECT user_id, session_no, round(extract(epoch FROM max(ts) - min(ts)) / 60)::int AS minutes
  FROM clicks_session GROUP BY user_id, session_no
)
SELECT user_id, count(*), max(minutes) FROM sessions GROUP BY user_id ORDER BY user_id;
'''),
})

if __name__ == '__main__':
    preview(b)
