import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1116: 시스템 설계 단원 75(어림 계산과 병목) 실습 3 — 1070 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho 카드 "계속 (겹침 피해 천천히)". 단원 75 는 실습 26%(833·1070).
#   번호 1100~1149 (코디네이터 배정).
# 샌드박스 linux-db(MariaDB 10.6, redis 6.0, python3): 어림값의 재료를 진짜 DB·Redis 에서 재서 계산한다.
# 비교한 세트(new_sets·migrations·snapshot grep): 774·775(어림 계산 퀴즈), 833(로그로 평균·피크 요청 수·서버 대수·쓰기 비율), 1070(동시 처리 수·처리량 꺾임·DB 연결 수·캐시 크기),
#   559·960(DB 의 data_length 읽기), 527·794(Redis 큰 키·MEMORY USAGE), 767(INFO stats 로 적중률 구하기: 여기서는 적중률이 아니라 miss 로 DB 부하를 환산한다), 1053·828(List 큐), 548·582·1029(iostat).
#   겹치지 않게: 실제 테이블의 행당 크기로 1년 뒤 용량, used_memory 차이로 키당 메모리와 5천만 개 용량, INFO stats 적중률로 DB 부하,
#   로그 바이트로 피크 초 대역폭, 단계별 시간으로 어디를 줄여야 하나(한 단계만 줄일 때의 한계), 큐가 다 빠지는 시간만 다룬다.
# 기대값은 setup 때 /srv/.lab* 에 남기거나 채점 때 진짜 DB·Redis 에서 다시 잰다. 어림이라 허용 오차를 둔다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6491
R = f"redis-cli -p {P}"
RUP = (f"redis-cli -p {P} shutdown nosave >/dev/null 2>&1; sleep 0.3; redis-server --port {P} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
       f"i=0; while ! redis-cli -p {P} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done")
PREP = "rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab"

def py(code):
    """setup 에서 python3 코드를 돌린다"""
    return put('/srv/.lab_gen.py', code) + "; python3 /srv/.lab_gen.py; rc=$?; rm -f /srv/.lab_gen.py; [ $rc = 0 ]"

def near(f, expr, tol):
    """f 의 첫 숫자가 기대값(expr 셸 식) ±tol 비율 안인지"""
    return (f'e={expr}; a=$(grep -o "[0-9][0-9.]*" {f} 2>/dev/null | head -1); [ -n "$a" ] && [ -n "$e" ] && '
            f'awk -v a="$a" -v e="$e" -v t={tol} \'BEGIN {{ d = a - e; if (d < 0) d = -d; exit !(e > 0 && d <= e * t) }}\'')

b = SetBuilder(1116, '어림 계산 실습 3: 1년 뒤 테이블 크기, 키당 메모리, 캐시 적중률과 DB 부하, 피크 대역폭, 어디를 줄여야 하나, 큐가 빠지는 시간',
               '어림 계산의 재료를 진짜 MariaDB·Redis 와 로그에서 재어 계산합니다. 테이블의 행당 크기로 1년 뒤 용량을, used_memory 로 키 5천만 개의 메모리를, '
               'INFO stats 의 적중률로 DB 가 받을 부하를, 로그 바이트로 피크 초의 대역폭을 구하고, 단계별 시간으로 어디를 얼마나 줄여야 하는지, 밀린 큐가 언제 다 빠지는지 셉니다.',
               'linux-db', '시스템 설계', 75, 0, '🧮',
               [{"title": "MariaDB: Information Schema TABLES", "url": "https://mariadb.com/kb/en/information-schema-tables-table/"},
                {"title": "Redis INFO", "url": "https://redis.io/docs/latest/commands/info/"},
                {"title": "Amdahl's law", "url": "https://en.wikipedia.org/wiki/Amdahl%27s_law"}], 1116)
b.use_case = '디스크·메모리·대역폭을 얼마나 사야 하는지, 캐시가 DB 를 얼마나 막아 주는지, 어디를 고쳐야 빨라지는지를 숫자로 답할 수 있어요.'

# 1 1년 뒤 테이블 크기
GEN1 = r'''import random
r = random.Random()
out = ["DROP DATABASE IF EXISTS cap; CREATE DATABASE cap; USE cap;",
       "CREATE TABLE events (id BIGINT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, type VARCHAR(20) NOT NULL, payload VARCHAR(200) NOT NULL, created_at DATETIME NOT NULL, KEY ix_user (user_id), KEY ix_created (created_at)) ENGINE=InnoDB;",
       "SET autocommit=0;"]
lo = r.choice([60, 90, 120])
for _ in range(40):
    vals = ",".join(f"({r.randint(1,500000)},'{r.choice(['view','click','buy','login'])}','{'x' * r.randint(lo, lo + 60)}',NOW() - INTERVAL {r.randint(0,86400)} SECOND)" for _ in range(500))
    out.append(f"INSERT INTO events (user_id,type,payload,created_at) VALUES {vals};")
out.append("COMMIT; ANALYZE TABLE events;")
open('/srv/.lab_ev.sql', 'w').write("\n".join(out) + "\n")
'''
S1 = DBUP + "; " + PREP + "; " + py(GEN1) + " && mariadb < /srv/.lab_ev.sql >/dev/null && rm -f /srv/.lab_ev.sql"
PERROW = "$(mariadb -N -e \"SELECT (data_length + index_length) / (SELECT COUNT(*) FROM cap.events) FROM information_schema.tables WHERE table_schema='cap' AND table_name='events'\")"
EXP1 = "$(awk -v p=\"" + PERROW + "\" 'BEGIN { printf \"%.1f\", p * 1200000 * 365 / 1073741824 }')"
b.nt('지금 테이블로 1년 뒤 크기 어림하기',
     '`cap.events` 테이블에 오늘 하루치 표본 2만 건이 들어 있습니다. 서비스가 열리면 **하루 120만 건**씩 쌓이고 **1년(365일)** 지우지 않습니다.\n\n'
     '지금 테이블의 **행 하나당 크기(데이터와 인덱스를 합쳐서)** 를 재어, 1년 뒤 이 테이블이 차지할 크기를 **GiB**(1024³ 바이트) 로 어림해 `/tmp/q1.txt` 에 숫자 하나로 적으세요(소수 한 자리, ±5% 안이면 맞음).',
     '`information_schema.tables` 의 `data_length`(행 데이터)와 `index_length`(보조 인덱스)를 더하고, 행 수는 추정값인 `table_rows` 대신 `SELECT COUNT(*)` 로 셉니다. '
     '행당 크기 × 1,200,000 × 365 ÷ 1024³.',
     "mariadb -e \"SELECT data_length, index_length, table_rows, (SELECT COUNT(*) FROM cap.events) AS cnt FROM information_schema.tables WHERE table_schema='cap' AND table_name='events'\"\n"
     "p=" + PERROW + "\necho \"행당 $p 바이트\"\nawk -v p=\"$p\" 'BEGIN { printf \"%.1f\\n\", p * 1200000 * 365 / 1073741824 }' > /tmp/q1.txt; cat /tmp/q1.txt\n\n"
     "# 행당 크기는 실제 데이터로 잰다. 컬럼 크기를 더한 값보다 페이지 여유 공간·인덱스·행 머리 때문에 늘 크다\n"
     "# 여기에 복제본 수, 백업 사본, 바이너리 로그, 증가 추세(매달 늘어나는 사용자)를 곱해야 실제로 살 디스크가 나온다",
     S1,
     [chk('1년 뒤 크기(GiB)가 ±5% 안이다', near('/tmp/q1.txt', EXP1, 0.05))])

# 2 키당 메모리 → 5천만 개
GEN2 = r'''import random
r = random.Random()
with open('/srv/.lab_hset.txt', 'w') as f:
    for i in range(20000):
        f.write(f'HSET session:{r.randint(10**9, 10**10)}{i} user_id {r.randint(1, 10**6)} role member created 1796633815 ip 10.0.{i % 255}.{i % 200}\n')
'''
S2 = (RUP + "; " + PREP + "; " + R + " flushall >/dev/null; " + R + " info memory | tr -d '\\r' | sed -n 's/^used_memory://p' > /srv/lab/baseline.txt; "
      + py(GEN2) + f" && {R} < /srv/.lab_hset.txt >/dev/null && rm -f /srv/.lab_hset.txt")
USED = f"$({R} info memory | tr -d '\\r' | sed -n 's/^used_memory://p')"
EXP2 = "$(awk -v u=\"" + USED + "\" -v b=\"$(cat /srv/lab/baseline.txt)\" -v n=\"$(" + R + " dbsize)\" 'BEGIN { printf \"%.1f\", (u - b) / n * 50000000 / 1073741824 }')"
b.nt('세션 5천만 개에 Redis 메모리가 얼마나 들까',
     f'Redis(`{R}`)에 로그인 세션 해시(`session:*`) 2만 개가 들어 있습니다. 키를 넣기 전 빈 상태의 `used_memory` 는 `/srv/lab/baseline.txt` 에 적어 두었습니다.\n\n'
     '**키를 넣기 전과 후의 used_memory 차이**로 세션 하나당 메모리를 구하고, 세션이 **5천만 개**일 때 필요한 메모리를 **GiB** 로 `/tmp/q2.txt` 에 숫자 하나로 적으세요(소수 한 자리, ±5% 안이면 맞음).',
     f'`{R} info memory` 의 `used_memory`(바이트)와 `{R} dbsize`(키 수)를 씁니다. (지금 - 빈 상태) ÷ 키 수 × 50,000,000 ÷ 1024³.',
     f"b=$(cat /srv/lab/baseline.txt); u={USED}; n=$({R} dbsize)\necho \"키당 $(( (u - b) / n )) 바이트\"\n"
     "awk -v u=\"$u\" -v b=\"$b\" -v n=\"$n\" 'BEGIN { printf \"%.1f\\n\", (u - b) / n * 50000000 / 1073741824 }' > /tmp/q2.txt; cat /tmp/q2.txt\n"
     f"{R} memory usage $({R} randomkey)    # 키 하나만 재면 해시 테이블 자체의 몫이 빠져 더 작게 나온다\n\n"
     "# 실제 서버에는 이 값에 복제·fork(RDB 저장 때 쓰기 시 복사) 여유, 메모리 단편화(mem_fragmentation_ratio)를 더해 잡는다\n"
     "# 해시의 필드가 적으면 ziplist 로 작게 저장된다. 필드를 늘리거나 값이 길어지면 키당 크기가 갑자기 커진다",
     S2,
     [chk('5천만 개의 메모리(GiB)가 ±5% 안이다', near('/tmp/q2.txt', EXP2, 0.05))])

# 3 캐시 적중률 → DB 부하
GEN3 = r'''import random
r = random.Random()
p = r.choice([0.72, 0.8, 0.86, 0.91, 0.95])
with open('/srv/.lab_get.txt', 'w') as f:
    for _ in range(6000):
        f.write(f'GET product:{r.randint(1, 1000) if r.random() < p else r.randint(1001, 3000)}\n')
'''
S3 = (RUP + "; " + PREP + "; " + R + " flushall >/dev/null; " + py(GEN3)
      + f" && for i in $(seq 1 1000); do echo \"SET product:$i x$i\"; done | {R} >/dev/null && {R} config resetstat >/dev/null && {R} < /srv/.lab_get.txt >/dev/null && rm -f /srv/.lab_get.txt")
STAT = f"{R} info stats | tr -d '\\r'"
EXP3 = "$(" + STAT + " | awk -F: '/^keyspace_hits:/ {h=$2} /^keyspace_misses:/ {m=$2} END { printf \"%.0f\", 3000 * m / (h + m) }')"
b.nt('캐시 적중률로 DB 가 받을 초당 조회 수 구하기',
     f'상품 조회는 먼저 Redis(`{R}`)에서 찾고, 없으면(miss) DB 에서 읽습니다. 방금 실제 조회 기록을 흘려 보냈고 통계는 그 직전에 0 으로 돌렸습니다.\n\n'
     'Redis 의 통계로 **적중률**을 구하고, 행사 때 상품 조회가 **초당 3000건** 올 때 **DB 가 받을 초당 조회 수**를 `/tmp/q3.txt` 에 정수 하나로 적으세요(±3% 안이면 맞음). 적중률을 정수 퍼센트로 반올림하지 말고 hits·misses 값 그대로 계산하세요.',
     f'`{R} info stats` 의 `keyspace_hits`(찾음)와 `keyspace_misses`(없음)를 봅니다. DB 조회 = 3000 × misses ÷ (hits + misses).',
     f"{STAT} | grep -E '^keyspace_(hits|misses):'\n"
     f"{STAT} | awk -F: '/^keyspace_hits:/ {{h=$2}} /^keyspace_misses:/ {{m=$2}} END {{ printf \"적중률 %.1f%%\\n\", 100 * h / (h + m); printf \"%.0f\\n\", 3000 * m / (h + m) > \"/tmp/q3.txt\" }}'\ncat /tmp/q3.txt\n\n"
     "# 적중률 95% 와 90% 는 비슷해 보이지만 DB 부하는 두 배 차이다(miss 5% 대 10%). 캐시 설계는 miss 쪽으로 계산한다\n"
     "# 캐시가 비거나(재시작·만료가 한꺼번에) 적중률이 떨어지는 순간 DB 가 받을 부하도 같은 식으로 미리 본다",
     S3,
     [chk('DB 가 받을 초당 조회 수가 ±3% 안이다', near('/tmp/q3.txt', EXP3, 0.03))])

# 4 피크 초 대역폭
GEN4 = r'''import random
r = random.Random()
peak = (r.randint(1, 8), r.randint(0, 59))
rows = []
for m in range(10):
    for s in range(60):
        n = r.randint(3, 10)
        if (m, s) == peak: n = r.randint(55, 70)
        for _ in range(n):
            big = (m, s) == peak and r.random() < 0.8
            b = r.randint(300000, 700000) if big else r.randint(2000, 200000)
            rows.append(f'10:{m:02d}:{s:02d} GET /{r.choice(["img","api","video","css"])}/{r.randint(1,999)} 200 {b}')
tot = {}
for x in rows:
    t, _, _, _, b = x.split(); tot[t] = tot.get(t, 0) + int(b)
t = max(tot, key=tot.get)
open('/srv/lab/access.log', 'w').write('\n'.join(rows) + '\n')
open('/srv/.lab4', 'w').write(f'{t} {tot[t] * 8 / 1e6:.1f}\n')
'''
S4 = PREP + "; " + py(GEN4)
b.nt('로그 바이트로 가장 바쁜 1초의 대역폭 구하기',
     '`/srv/lab/access.log` 는 10분 동안의 접속 로그입니다. 한 줄은 `시각 메서드 경로 상태 응답바이트` 입니다. 회선을 얼마나 사야 하는지 보려고 합니다.\n\n'
     '응답 바이트 합이 가장 큰 **1초**를 찾아 `시각 Mbps` 를 `/tmp/q4.txt` 에 한 줄로 적으세요. Mbps 는 **초당 메가비트**(바이트 × 8 ÷ 1,000,000, 소수 한 자리)입니다. 예: `10:03:41 251.3`',
     '초마다 바이트를 더합니다: `awk \'{b[$1] += $5} END {for (t in b) print t, b[t]}\'`. 그다음 가장 큰 줄을 고르고 8 을 곱해 100만으로 나눕니다. 회선 속도는 바이트가 아니라 **비트**로 셉니다.',
     "awk '{b[$1] += $5} END {for (t in b) print t, b[t]}' /srv/lab/access.log | sort -k2 -rn | head -1 | awk '{printf \"%s %.1f\\n\", $1, $2 * 8 / 1000000}' > /tmp/q4.txt\ncat /tmp/q4.txt\n"
     "awk '{s += $5} END {printf \"평균 %.1f Mbps\\n\", s * 8 / 1000000 / 600}' /srv/lab/access.log\n\n"
     "# 평균으로 회선을 사면 피크 1초에 막힌다. 피크와 평균의 비율을 보고, 큰 응답(이미지·영상)은 CDN 으로 돌린다\n"
     "# 1초보다 짧은 순간 폭주(마이크로 버스트)는 초 단위 로그로도 안 보인다. 스위치 포트의 드롭 카운터를 함께 본다",
     S4,
     [chk('가장 바쁜 1초와 그 대역폭이 맞다',
          '[ -s /srv/.lab4 ] && read et ev < /srv/.lab4 && read at av < /tmp/q4.txt && [ "$at" = "$et" ] && awk -v a="$av" -v e="$ev" \'BEGIN { d = a - e; if (d < 0) d = -d; exit !(d <= 0.2) }\'')])

# 5 어디를 줄여야 하나
GEN5 = r'''import random, math
r = random.Random()
heavy = r.choice(['db', 'render', 'auth'])
st = {'gateway': (5, 12), 'auth': (10, 25), 'db': (40, 80), 'render': (30, 70)}
st[heavy] = (140, 230)
rows, tot, per = [], 0, {k: 0 for k in st}
n = 300
for i in range(n):
    for k, (a, b) in st.items():
        v = r.randint(a, b); per[k] += v; tot += v
        rows.append(f'req-{i:04d} {k} {v}')
r.shuffle(rows)
avg = tot / n
big = max(per, key=per.get)
need = math.ceil(avg - 200)
open('/srv/lab/spans.txt', 'w').write('\n'.join(rows) + '\n')
open('/srv/.lab5', 'w').write(f'{big} {need}\n')
'''
S5 = PREP + "; " + py(GEN5)
b.nt('응답을 200ms 로 줄이려면 어느 단계를 몇 ms 줄여야 하나',
     '`/srv/lab/spans.txt` 는 요청 300개의 단계별 처리 시간입니다. 한 줄은 `요청ID 단계 ms` 이고, 한 요청의 응답 시간은 네 단계(gateway, auth, db, render)를 더한 값입니다.\n\n'
     '지금 **평균 응답 시간**이 목표 **200ms** 보다 깁니다. 한 단계만 고칠 여력이 있습니다. **평균 시간이 가장 긴 단계**를 골라, 그 단계만 줄여서 평균 응답을 200ms 로 맞추려면 그 단계의 평균을 **몇 ms 줄여야 하는지**(올림한 정수) `단계 ms` 로 `/tmp/q5.txt` 에 적으세요. 예: `render 12`',
     '단계별 합과 전체 합을 구해 요청 수(300)로 나눕니다: `awk \'{s[$2] += $3; t += $3} END {...}\'`. 줄여야 할 양은 (평균 응답 - 200) 입니다. '
     '다른 단계는 그대로이니, 줄일 단계의 평균이 이 양보다 작으면 그 단계만으로는 목표에 못 갑니다.',
     "awk '{s[$2] += $3; t += $3; if (!($1 in q)) {q[$1] = 1; n++}} END {for (k in s) printf \"%s 평균 %.1f ms (%.0f%%)\\n\", k, s[k] / n, 100 * s[k] / t; printf \"전체 평균 %.1f ms\\n\", t / n}' /srv/lab/spans.txt\n"
     "awk '{s[$2] += $3; t += $3; if (!($1 in q)) {q[$1] = 1; n++}} END {for (k in s) if (s[k] > s[b]) b = k; x = t / n - 200; r = int(x); if (r < x) r++; print b, r}' /srv/lab/spans.txt > /tmp/q5.txt\ncat /tmp/q5.txt\n\n"
     "# 전체에서 차지하는 몫이 작은 단계는 0 으로 만들어도 거의 안 빨라진다(암달의 법칙). 먼저 가장 큰 몫을 줄인다\n"
     "# 평균 대신 p95 로 목표를 세우면 계산이 달라진다. 느린 꼬리는 대개 한 단계(DB 잠금, GC)에서 온다",
     S5,
     [chk('가장 긴 단계와 줄여야 할 ms 가 맞다(±1)',
          '[ -s /srv/.lab5 ] && read es ev < /srv/.lab5 && read as rest < /tmp/q5.txt && [ "$as" = "$es" ] && av=$(echo "$rest" | grep -o "[0-9][0-9]*" | head -1) && [ -n "$av" ] && [ "$av" -ge $((ev - 1)) ] && [ "$av" -le $((ev + 1)) ]')])

# 6 큐가 다 빠지는 시간
GEN6 = r'''import random, math
r = random.Random()
n = r.randint(120000, 200000)
c = r.choice([180, 200, 240, 300])
a = r.choice([90, 120, 150])
p0 = r.randint(10**6, 9 * 10**6)
open('/srv/lab/processed.log', 'w').write(f'2026-12-07T10:00:00 processed_total={p0}\n2026-12-07T10:05:00 processed_total={p0 + c * 300}\n')
open('/srv/.lab6', 'w').write(f'{math.ceil(n / (c - a) / 60)}\n')
open('/srv/lab/ingest_rate.txt', 'w').write(f'{a}\n')
with open('/srv/.lab_push.txt', 'w') as f:
    for i in range(0, n, 500):
        f.write('RPUSH jobs ' + ' '.join(f'job{j}' for j in range(i, min(i + 500, n))) + '\n')
'''
S6 = RUP + "; " + PREP + "; " + R + " flushall >/dev/null; " + py(GEN6) + f" && {R} < /srv/.lab_push.txt >/dev/null && rm -f /srv/.lab_push.txt"
b.nt('밀린 작업 큐가 다 빠지는 시간 구하기',
     f'장애 뒤 작업 큐(`{R}` 의 리스트 `jobs`)에 일이 밀려 있습니다. 새 작업은 **초당 일정하게** 들어오고, 일꾼들이 처리한 누적 개수는 `/srv/lab/processed.log` 에 5분 간격으로 두 번 찍혀 있습니다.\n\n'
     '새 작업이 들어오는 속도는 `/srv/lab/ingest_rate.txt` 에 있습니다. 지금 밀린 양(`LLEN`)과 일꾼의 처리 속도로 **큐가 다 빠지기까지 몇 분**인지 **올림한** 정수로 `/tmp/q6.txt` 에 적으세요(예: 13.2분이면 14).',
     '처리 속도 = (두 누적값의 차) ÷ 300초. 큐는 (처리 속도 - 들어오는 속도) 만큼만 줄어듭니다. 분 = 밀린 양 ÷ (처리 - 유입) ÷ 60, 올림.',
     f"n=$({R} llen jobs); a=$(cat /srv/lab/ingest_rate.txt)\n"
     "c=$(awk -F= 'NR == 1 {p = $2} NR == 2 {print ($2 - p) / 300}' /srv/lab/processed.log)\n"
     "echo \"밀린 $n, 처리 $c/s, 유입 $a/s\"\n"
     "awk -v n=\"$n\" -v c=\"$c\" -v a=\"$a\" 'BEGIN { x = n / (c - a) / 60; r = int(x); if (r < x) r++; print r }' > /tmp/q6.txt; cat /tmp/q6.txt\n\n"
     "# 처리 속도가 유입보다 조금만 빠르면 큐는 아주 천천히 준다. 밀린 큐를 빨리 빼려면 일꾼을 잠시 늘린다(DB 같은 뒤쪽이 버티는지 먼저 본다)\n"
     "# 유입이 처리보다 빠르면 큐는 영원히 안 빠진다. 그때는 오래된 작업을 버리거나 덜 중요한 작업을 미룬다",
     S6,
     [chk('큐가 다 빠지는 시간(분, 올림)이 맞다',
          '[ -s /srv/.lab6 ] && e=$(cat /srv/.lab6) && a=$(grep -o "[0-9][0-9]*" /tmp/q6.txt 2>/dev/null | head -1) && [ "$a" = "$e" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 단계마다 평균 시간을 본다. 요청이 300개이니 합을 300 으로 나눈다
awk '{s[$2] += $3} END {for (k in s) print k, s[k] / 300}' /srv/lab/spans.txt

# 한 요청의 평균 응답 시간
awk '{t += $3} END {print t / 300}' /srv/lab/spans.txt

# render 가 가장 길고, 평균 응답 270.68 - 200 = 70.68 를 올림하면 71 이다
echo 'render 71' > /tmp/q5.txt

# 전체에서 차지하는 몫이 작은 단계는 0 으로 만들어도 거의 안 빨라진다(암달의 법칙). 먼저 가장 큰 몫을 줄인다
# 평균 대신 p95 로 목표를 세우면 계산이 달라진다. 느린 꼬리는 대개 한 단계(DB 잠금, GC)에서 온다''',
})

if __name__ == '__main__':
    preview(b)
