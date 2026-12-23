import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1361: 시스템 설계 단원 87(트래픽 급증과 요청 한도) 쉬운 실습 4 — 퀴즈 864 와 실습 1112 뒤에 둔다. 터미널 4개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 퀴즈 864 의 판단(1 30초 기다린 요청, 3 검색과 조회의 무게, 4 바깥 문자 API 한도와 공유 버킷,
#   5 남은 횟수 알려 주기)을 손으로 해 본다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 INCRBY·RateLimit·토큰 버킷·sms·timeout queue·기다린 시간 으로 grep):
#   865(Redis INCR 사용자 5초 5번·동시 3개·로그인 잠금), 1071(API 키 단위 stick-table·Retry-After·붐빌 때 추천 거절), 1112(백오프 재시도·map 요금제 한도·
#   유료 먼저·conn_cur·timeout http-request·413), 1025(HAProxy maxconn + timeout queue 로 줄에서 오래 기다린 요청 503), 1051:4(만료 없는 한도 카운터),
#   1253(큐 임대·고객사 돌아가며·50개씩 묶기·접수 번호), 1053(큐 함정). RateLimit 헤더는 864(퀴즈)·1051 의 말뿐이고 실습은 없다.
#   그래서 HAProxy timeout queue(1025 와 같은 도구·상황)는 빼고 앱 쪽 작업 큐로 옮겼다. 겹치지 않게:
#   (1) 바깥 API 한도(초당 10건, 넘으면 5초 차단)를 서버 여러 대가 함께 지키게 Redis 한 곳에서 초당 8건으로 세고 기다렸다 보내기(865 는 받는 쪽 거절),
#   (2) 검색 5점·조회 1점으로 INCRBY 무게 한도(865:1 은 요청마다 1),
#   (3) HAProxy 응답에 X-RateLimit-Limit·X-RateLimit-Remaining 붙이기(1071 의 stick-table 위에 set-var·sub),
#   (4) 큐에서 10초 넘게 기다린 작업은 처리하지 않고 버리는 작업자(앱이 이미 포기한 요청 버리기).
# 샌드박스 linux(etude-linux: haproxy 2.4, redis 6.0, curl, flock, sh=dash, python3 없음). Redis 6361, HAProxy 8080, 뒤 서버 etude-httpd 9001.
#   흉내 스크립트(sms_api.sh·handle.sh·run.sh)는 체크마다 원래 내용으로 다시 써 놓고 잰다.
#   HAProxy 2.4 에서 `var(txn.x) gt 10` 처럼 변수를 ACL 로 바로 비교하면 정수 비교로 동작하지 않았다(2026-12-16 확인). 풀이는 거절 줄을 그대로 두고 변수는 헤더 계산에만 쓴다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def ms():
    return '$(($(date +%s%N)/1000000))'

PORT = 6361
R = f'redis-cli -p {PORT}'
RUP = (f"{R} ping >/dev/null 2>&1 || {{ redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
       f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; }}")

b = SetBuilder(1361, '요청 한도 실습 4: 바깥 문자 API 한도를 함께 지키기, 검색은 무겁게 세기, 남은 횟수 헤더, 너무 오래 기다린 작업 버리기',
               '퀴즈 864 에서 고른 방법을 진짜 Redis·HAProxy 로 해 봅니다. 여러 서버가 바깥 문자 API 의 초당 한도를 Redis 한 곳에서 함께 세어 지키고, '
               '무거운 검색은 조회보다 큰 점수로 세고, 응답마다 남은 횟수를 헤더로 알려 주고, 앱이 이미 포기했을 만큼 오래 기다린 작업은 처리하지 않고 버립니다.',
               'linux', '시스템 설계', 87, 0, '🚦',
               [{"title": "Redis INCRBY", "url": "https://redis.io/docs/latest/commands/incrby/"},
                {"title": "HAProxy 2.4 configuration manual", "url": "https://docs.haproxy.org/2.4/configuration.html"},
                {"title": "IETF draft: RateLimit header fields for HTTP", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/"},
                {"title": "AWS Builders' Library: Using load shedding to avoid overload", "url": "https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/"}], 1361)
b.use_case = '바깥 API 한도에 걸려 발송이 끊기거나, 무거운 요청 몇 개가 서버를 붙잡거나, 클라이언트가 한도를 미리 알고 싶어 하거나, 밀린 큐가 이미 버려진 일을 처리할 때 바로 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 바깥 문자 API 한도를 함께 지키기
SMS_API = '''#!/bin/sh
# 바깥 문자 발송 API 흉내(고칠 수 없음). 사용: sms_api.sh 메시지번호   200 또는 429 를 찍는다
# 같은 1초(시계의 초) 안에 10건을 넘으면 429 를 돌려주고, 그 뒤 5초 동안 모두 거절한다. 받은 것은 api.log 에 "초 OK|REJ 번호"
D=/srv/lab/s1
exec 9>$D/.lock
flock 9
now=$(date +%s)
b=$(cat $D/.blocked 2>/dev/null || echo 0)
touch $D/api.log
if [ "$now" -lt "$b" ] || [ "$(grep -c "^$now OK " $D/api.log)" -ge 10 ]; then
  [ "$now" -lt "$b" ] || echo $((now + 5)) > $D/.blocked
  echo "$now REJ $1" >> $D/api.log; echo 429; exit 1
fi
echo "$now OK $1" >> $D/api.log
echo 200
'''
SEND = '''#!/bin/sh
# 문자 한 건 보내기. 사용: send.sh 메시지번호   서버 여러 대가 각자 이 스크립트로 보낸다
D=/srv/lab/s1
[ "$($D/sms_api.sh "$1")" = 200 ] || { echo "발송 실패 $1"; exit 1; }
'''
RUN1 = '''#!/bin/sh
# 시험용: 서버 W 대가 각자 N 건씩 동시에 보낸다. 사용: run.sh W N
# 시작이 초 경계 바로 뒤가 되게 맞춘다(초 끝에 얻은 자리가 다음 초에 API 에 닿아 겹치지 않게)
D=/srv/lab/s1
while [ "$(date +%N | cut -c1)" != 0 ]; do sleep 0.01; done
for w in $(seq 1 $1); do
  ( for j in $(seq 1 $2); do $D/send.sh m$w-$j; done ) &
done
wait
'''
P1 = (put('/srv/lab/s1/sms_api.sh', SMS_API) + '; ' + put('/srv/lab/s1/run.sh', RUN1) + '; chmod +x /srv/lab/s1/sms_api.sh /srv/lab/s1/run.sh; '
      + RUP + f'; {R} flushall >/dev/null; rm -f /srv/lab/s1/.blocked; : > /srv/lab/s1/api.log; ')
def run1(w, n):
    return (f's={ms()}; timeout 12 sh /srv/lab/s1/run.sh {w} {n} >/dev/null 2>&1; t=$(({ms()} - s)); '
            f'[ "$(grep -c " OK " /srv/lab/s1/api.log)" -eq {w * n} ] && ! grep -q " REJ " /srv/lab/s1/api.log && '
            f'[ "$(awk \'{{print $3}}\' /srv/lab/s1/api.log | sort -u | wc -l)" -eq {w * n} ] && [ $t -le 5500 ]')
b.nt('서버 여러 대가 바깥 문자 API 의 초당 한도를 함께 지키기',
     '우리는 바깥 문자 발송 API(`/srv/lab/s1/sms_api.sh 메시지번호`, 흉내)를 부릅니다. 이 API 는 **같은 1초 안에 10건을 넘으면** 429 를 돌려주고 **그 뒤 5초 동안 모두 거절**합니다. '
     '우리 서버들은 각자 `/srv/lab/s1/send.sh 메시지번호` 로 바로 부르다 보니, 합이 초당 10건을 넘어 문자가 끊깁니다(퀴즈 864).\n\n'
     f'`send.sh` 를 고쳐, 서버가 몇 대든 **Redis(`{R}`) 한 곳에서 함께 세어 초당 8건까지만**(여유를 둔 값) API 를 부르게 하세요.\n'
     '- 이번 초의 자리가 다 찼으면 버리지 말고 **잠깐 기다렸다가 다시** 자리를 얻습니다. 모든 문자가 결국 나가야 합니다.\n'
     '- 서버 대수에 따라 서버마다 쉬는 시간을 나눠 정하는 방식은 안 됩니다. 채점은 서버 4대와 8대로 각각 보내 봅니다.\n\n'
     '시험: `sh /srv/lab/s1/run.sh 4 6` (서버 4대가 6건씩 동시에), 결과는 `/srv/lab/s1/api.log`(`초 OK|REJ 번호`)에서 `REJ` 가 없는지 봅니다. '
     '다시 시험하기 전에는 `rm -f /srv/lab/s1/.blocked; : > /srv/lab/s1/api.log` 로 비웁니다. `sms_api.sh` 는 고치지 않습니다.',
     f'초마다 다른 키(예: `sms:$(date +%s)`)를 `INCR` 하면 이번 초에 몇 번째인지 알 수 있습니다. 첫 번째(값 1)일 때 몇 초짜리 `EXPIRE` 를 걸어 두고, 8 을 넘으면 `sleep 0.1` 뒤 다시 시도하는 반복문을 API 호출 앞에 두세요.',
     "cat > /srv/lab/s1/send.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/s1\n" f"R=\"{R}\"\n"
     "while :; do                                   # 이번 초의 자리 얻기(모든 서버가 같은 키를 센다)\n"
     "  s=$(date +%s)\n  n=$($R incr sms:$s)\n  [ \"$n\" = 1 ] && $R expire sms:$s 5 >/dev/null\n  [ \"$n\" -le 8 ] && break\n  sleep 0.1\ndone\n"
     "[ \"$($D/sms_api.sh \"$1\")\" = 200 ] || { echo \"발송 실패 $1\"; exit 1; }\nEOF\n"
     "rm -f /srv/lab/s1/.blocked; : > /srv/lab/s1/api.log; sh /srv/lab/s1/run.sh 4 6; awk '{print $1, $2}' /srv/lab/s1/api.log | uniq -c\n\n"
     "# 서버마다 한도를 나눠 가지면 서버 수가 바뀔 때마다 고쳐야 하고 몰린 서버만 기다린다. 한곳(Redis)에서 함께 세면 서버가 몇 대든 합이 한도를 넘지 않는다.\n"
     "# 바깥 한도에 딱 맞추지 않고 여유(8/10)를 두는 것은 시계 차이와 경계에 걸친 호출 때문이다. 실제로는 큐에 넣고 발송 작업자가 이 자리를 얻어 보낸다",
     up('s1', [('sms_api.sh', SMS_API), ('send.sh', SEND), ('run.sh', RUN1)], RUP + '; : > /srv/lab/s1/api.log'),
     [chk('서버 4대가 동시에 보내도 거절 없이 모두 나간다', P1 + run1(4, 6)),
      chk('서버 8대가 동시에 보내도 거절 없이 모두 나간다', P1 + run1(8, 3))])

# ---------------------------------------------------------------- 2 검색은 무겁게 세기
API2 = f'''#!/bin/sh
# 공개 API. 사용: api.sh 사용자 search|lookup   출력: "200 ..." 또는 429 / 400
# 사용자마다 첫 요청부터 10초 동안 30번까지 받는다
R="{R}"
u=$1; op=$2
case "$op" in search|lookup) ;; *) echo 400; exit 1;; esac
$R set rl:$u 0 EX 10 NX >/dev/null
n=$($R incr rl:$u)
if [ "$n" -gt 30 ]; then echo 429; exit 1; fi
case "$op" in
  search) echo "200 검색 결과" ;;
  lookup) echo "200 상품 정보" ;;
esac
'''
P2 = RUP + '; u=t$(od -An -N2 -tu2 /dev/urandom | tr -d " "); ' + f'{R} del rl:$u >/dev/null; '
def calls(op, k, want):
    # 같은 요청을 k 번 보내 모두 want 로 시작하는지
    return f'r=0; for i in $(seq 1 {k}); do case "$(/srv/lab/s2/api.sh $u {op} 2>/dev/null)" in {want}*) ;; *) r=1;; esac; done; [ $r = 0 ]'
b.nt('검색 한 번과 조회 한 번을 똑같이 센다: 무게로 세기',
     '`/srv/lab/s2/api.sh 사용자 search|lookup` 은 사용자마다 **첫 요청부터 10초 동안 30번**까지 받고, 넘으면 `429` 를 찍습니다(Redis 키 `rl:사용자`). '
     '그런데 조건이 많은 검색(`search`)은 상품 조회(`lookup`)보다 DB 를 훨씬 오래 써서, 검색만 30번 부르는 봇이 한도에 걸리지 않고 DB 를 바쁘게 만듭니다(퀴즈 864).\n\n'
     '`api.sh` 를 고쳐 한도를 **횟수가 아니라 점수**로 세게 하세요.\n'
     '- `search` 는 **5점**, `lookup` 은 **1점**입니다. 10초 동안 합이 **30점**을 넘는 요청은 `429` 입니다(검색만이면 6번, 조회만이면 30번까지).\n'
     '- 창(첫 요청부터 10초), 출력, `400` 처리는 그대로 둡니다.\n\n'
     '시험: `for i in $(seq 7); do /srv/lab/s2/api.sh mina search; done`',
     '요청마다 1씩 더하는 `INCR` 대신 정한 수만큼 더하는 `INCRBY 키 수` 가 있습니다(예: `redis-cli -p 6361 incrby rl:mina 5`). 요청 종류에 따라 더할 수를 먼저 변수에 정해 두세요.',
     "cat > /srv/lab/s2/api.sh <<'EOF'\n#!/bin/sh\n" f"R=\"{R}\"\n" "u=$1; op=$2\n"
     "case \"$op\" in search) w=5;; lookup) w=1;; *) echo 400; exit 1;; esac     # 요청의 무게\n"
     "$R set rl:$u 0 EX 10 NX >/dev/null\nn=$($R incrby rl:$u $w)\nif [ \"$n\" -gt 30 ]; then echo 429; exit 1; fi\n"
     "case \"$op\" in\n  search) echo \"200 검색 결과\" ;;\n  lookup) echo \"200 상품 정보\" ;;\nesac\nEOF\n"
     "for i in $(seq 7); do /srv/lab/s2/api.sh mina search; done\n\n"
     "# 요청마다 비용(무게)을 두면 같은 한도 안에서 가벼운 조회는 많이, 무거운 검색은 적게 받는다. 무게는 실제 비용(DB 시간)을 재서 정한다.\n"
     "# 거절된 요청도 점수를 쓰게 할지(이 풀이), 되돌릴지(DECRBY)는 정책이다. 거절된 요청까지 세면 계속 두드리는 클라이언트가 더 오래 막힌다",
     up('s2', [('api.sh', API2)], RUP),
     [chk('검색은 여섯 번까지 받고 일곱 번째는 429 다', P2 + calls('search', 6, 200) + ' && ' + calls('search', 1, 429)),
      chk('조회는 서른 번까지 받고 서른한 번째는 429 다', P2 + calls('lookup', 30, 200) + ' && ' + calls('lookup', 1, 429)),
      chk('조회 25번 뒤 검색 한 번은 받고 그다음 조회는 429 다', P2 + calls('lookup', 25, 200) + ' && ' + calls('search', 1, 200) + ' && ' + calls('lookup', 1, 429)),
      chk('사용자마다 따로 센다', P2 + calls('search', 6, 200) + f' && u=${{u}}b && {R} del rl:$u >/dev/null && ' + calls('search', 6, 200))])

# ---------------------------------------------------------------- 3 남은 횟수 헤더
C = '/srv/haproxy/haproxy.cfg'
STOP3 = "pkill -x haproxy 2>/dev/null; pkill -f 'bin/etude-httpd 900[1]' 2>/dev/null; sleep 0.5; rm -rf /srv/haproxy; mkdir -p /srv/haproxy"
FAST = "(nohup etude-httpd 9001 A >/dev/null 2>&1 &)"
START3 = f"sleep 1; haproxy -D -f {C} -p /run/haproxy.pid; sleep 1"
RELOAD = f"haproxy -c -q -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
CFG3 = """global
    stats socket /run/haproxy.sock mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s

backend per_key
    stick-table type string len 64 size 10k expire 10s store http_req_rate(10s)

# API 키마다 10초에 10건까지
frontend api
    bind *:8080
    http-request track-sc0 req.hdr(X-Api-Key) table per_key
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""
def hdrs(key):
    return f"curl -s -m 3 -D - -o /dev/null -H \"X-Api-Key: {key}\" http://127.0.0.1:8080/items | tr -d '\\r'"
SEQ3 = (f"r=0; for i in $(seq 1 10); do h=$({hdrs('$k')}); "
        "printf '%s\\n' \"$h\" | head -1 | grep -q ' 200 ' && printf '%s\\n' \"$h\" | grep -qix \"x-ratelimit-remaining: $((10 - i))\" && "
        "printf '%s\\n' \"$h\" | grep -qix 'x-ratelimit-limit: 10' || r=1; done; [ $r = 0 ]")
P3 = "k=k$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); "
b.nt('한도에 걸리기 전에 알 수 있게: 응답에 남은 횟수 헤더 붙이기',
     f'`{C}` 의 HAProxy(포트 8080)는 API 키(`X-Api-Key` 헤더)마다 10초에 10건까지 받고 넘으면 429 를 돌려줍니다. '
     '파트너 개발자들이 "한도에 걸려야만 한도를 안다. 미리 속도를 줄이고 싶다" 고 합니다(퀴즈 864).\n\n'
     '설정을 고쳐 **200 응답마다** 다음 두 헤더를 붙이고 반영하세요.\n'
     '- `X-RateLimit-Limit: 10`\n'
     '- `X-RateLimit-Remaining: 남은 횟수` — 그 키로 최근 10초에 받은 요청 수(이번 요청 포함)를 10 에서 뺀 값. 한 키로 연달아 보내면 9, 8, …, 0 이 되고, 11번째는 지금처럼 429 입니다.\n\n'
     f'한도(10초에 10건)와 429 동작은 그대로 둡니다. 확인: `for i in $(seq 11); do curl -s -D - -o /dev/null -H "X-Api-Key: k1" http://127.0.0.1:8080/ | grep -iE "^HTTP|ratelimit"; done`. '
     f'반영은 `{RELOAD}` 입니다.',
     '거절 줄 다음에 `http-request set-var(txn.이름) 값` 으로 지금 요청 수(`sc_http_req_rate(0)`)를 변수에 담고, `int(10),sub(txn.이름)` 처럼 변환기로 10 에서 뺀 값을 또 다른 변수에 담으세요. '
     '응답 헤더는 `http-response set-header 이름 %[var(txn.이름)]` 으로 붙입니다. 거절 줄(`deny`)은 그대로 둡니다.',
     f"sed -i 's/^    http-request deny deny_status 429 if {{ sc_http_req_rate(0) gt 10 }}$/&\\n"
     "    http-request set-var(txn.used) sc_http_req_rate(0)\\n"
     "    http-request set-var(txn.left) int(10),sub(txn.used)\\n"
     "    http-response set-header X-RateLimit-Limit 10\\n"
     f"    http-response set-header X-RateLimit-Remaining %[var(txn.left)]/' {C}\n"
     f"sed -n '/^frontend api/,/default_backend/p' {C}\n{RELOAD}\nsleep 1\n"
     "for i in $(seq 11); do curl -s -D - -o /dev/null -H \"X-Api-Key: k1\" http://127.0.0.1:8080/ | tr -d '\\r' | grep -iE '^HTTP|ratelimit-remaining' | tr '\\n' ' '; echo; done\n\n"
     "# 남은 횟수(와 초기화까지 남은 시간)를 응답마다 알려 주면 클라이언트가 한도에 닿기 전에 스스로 속도를 줄인다.\n"
     "# IETF 에서 RateLimit 헤더를 표준으로 정리하는 중이고, 지금은 X-RateLimit-* 이름을 쓰는 서비스가 많다",
     STOP3 + "; " + FAST + "; " + put(C, CFG3) + "; " + START3,
     [chk('한 키로 연달아 보내면 남은 횟수가 9 에서 0 까지 줄고 한도 헤더가 붙는다', P3 + SEQ3),
      chk('11번째 요청은 지금처럼 429 다',
          P3 + f"for i in $(seq 1 10); do {hdrs('$k')} >/dev/null; done; [ \"$({hdrs('$k')} | head -1 | cut -d' ' -f2)\" = 429 ]"),
      chk('다른 키는 따로 세어 처음부터 9 가 남는다',
          P3 + f"for i in $(seq 1 11); do {hdrs('$k')} >/dev/null; done; {hdrs('${k}x')} | grep -qix 'x-ratelimit-remaining: 9'")])

# ---------------------------------------------------------------- 4 너무 오래 기다린 작업 버리기
HANDLE = '''#!/bin/sh
# 작업 처리(흉내, 고칠 수 없음). 사용: handle.sh 작업번호   0.3초 걸리고 done.log 에 "done 번호"
sleep 0.3
echo "done $1" >> /srv/lab/s4/done.log
'''
WORKER = f'''#!/bin/sh
# 작업자. 사용: worker.sh   큐(jobs)가 빌 때까지 오래된 것부터 꺼내 처리한다. 작업 한 줄은 "넣은시각(유닉스초) 작업번호"
R="{R}"
D=/srv/lab/s4
while :; do
  job=$($R rpop jobs)
  [ -z "$job" ] && break
  set -- $job
  $D/handle.sh $2
done
'''
ENQ = f'''#!/bin/sh
# 작업 넣기. 사용: enqueue.sh 작업번호
{R} lpush jobs "$(date +%s) $1" >/dev/null
'''
P4 = (put('/srv/lab/s4/handle.sh', HANDLE) + '; chmod +x /srv/lab/s4/handle.sh; ' + RUP + f'; {R} del jobs >/dev/null; : > /srv/lab/s4/done.log; now=$(date +%s); : > /var/tmp/.lab_r87.exp; ')
# 작업 k 개를 넣는다. stale=1 이면 절반쯤은 15~59초 전에 넣은 것으로. 처리할 작업은 0~2초 전(처리 0.3초씩 밀려도 10초에 멀게)
def jobs4(k, stale):
    return (f"i=0; while [ $i -lt {k} ]; do i=$((i+1)); id=j$i$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); x=$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); "
            + ("if [ $((x % 2)) = 0 ]; then a=$((15 + x % 45)); w=drop; else a=$((x % 3)); w=done; fi; " if stale else "a=$((x % 3)); w=done; ")
            + f"{R} lpush jobs \"$((now - a)) $id\" >/dev/null; echo \"$w $id\" >> /var/tmp/.lab_r87.exp; done; ")
RUN4 = "timeout 12 /srv/lab/s4/worker.sh >/dev/null 2>&1; [ \"$(cat /srv/lab/s4/done.log)\" = \"$(cat /var/tmp/.lab_r87.exp)\" ] && [ \"$(" + R + " llen jobs)\" = 0 ]"
b.nt('줄에서 너무 오래 기다린 작업은 처리하지 말고 버리기',
     f'`/srv/lab/s4/worker.sh` 는 Redis(`{R}`) 목록 `jobs` 에서 오래된 것부터 작업을 꺼내 `handle.sh`(0.3초)로 처리합니다. 작업 한 줄은 `넣은시각(유닉스초) 작업번호` 이고 `/srv/lab/s4/enqueue.sh 번호` 로 넣습니다. '
     '요청을 보낸 앱은 **10초**가 지나면 포기하고 다시 보냅니다. 그런데 과부하로 줄이 길어지자 작업자는 이미 수십 초를 기다린, 받을 사람이 없는 작업을 처리하느라 아직 기다리는 작업까지 늦어집니다(퀴즈 864).\n\n'
     '`worker.sh` 를 고쳐 꺼낸 작업이 **넣은 지 10초가 넘었으면**(지금 − 넣은 시각 > 10) 처리하지 말고 `/srv/lab/s4/done.log` 에 `drop 작업번호` 한 줄만 남긴 뒤 다음 작업으로 넘어가게 하세요. '
     '10초 이내의 작업은 지금처럼 처리합니다(`handle.sh` 가 `done 작업번호` 를 남깁니다). 꺼내는 순서는 그대로입니다.\n\n'
     f'시험: `{R} lpush jobs "$(( $(date +%s) - 30 )) old1"; /srv/lab/s4/enqueue.sh new1; /srv/lab/s4/worker.sh; cat /srv/lab/s4/done.log`. `handle.sh` 는 고치지 않습니다.',
     '`set -- $job` 뒤에는 `$1` 이 넣은 시각, `$2` 가 작업번호입니다. `$(date +%s)` 와 빼서 비교하고, 반복문의 다음 차례로 넘어가는 것은 `continue` 입니다.',
     "cat > /srv/lab/s4/worker.sh <<'EOF'\n#!/bin/sh\n" f"R=\"{R}\"\n" "D=/srv/lab/s4\nwhile :; do\n  job=$($R rpop jobs)\n  [ -z \"$job\" ] && break\n  set -- $job\n"
     "  if [ $(( $(date +%s) - $1 )) -gt 10 ]; then\n    echo \"drop $2\" >> $D/done.log     # 앱이 이미 포기한 작업은 버린다\n    continue\n  fi\n"
     "  $D/handle.sh $2\ndone\nEOF\n"
     f": > /srv/lab/s4/done.log; {R} lpush jobs \"$(( $(date +%s) - 30 )) old1\" >/dev/null; /srv/lab/s4/enqueue.sh new1; /srv/lab/s4/worker.sh; cat /srv/lab/s4/done.log\n\n"
     "# 받는 쪽이 이미 포기한 요청을 처리하면 결과는 버려지고 서버 시간만 쓴다. 그동안 기다리는 요청까지 늦어져 모두가 포기하는 악순환이 생긴다.\n"
     "# 줄에서 기다린 시간으로 버리면(부하 버리기) 남은 처리량이 아직 기다리는 요청에 간다. HAProxy 의 timeout queue 도 같은 생각이다",
     up('s4', [('handle.sh', HANDLE), ('worker.sh', WORKER), ('enqueue.sh', ENQ)], RUP + f'; {R} del jobs >/dev/null; : > /srv/lab/s4/done.log'),
     [chk('오래 기다린 작업은 버리고 나머지는 순서대로 처리한다', P4 + jobs4(14, True) + 'grep -q "^drop" /var/tmp/.lab_r87.exp && grep -q "^done" /var/tmp/.lab_r87.exp && ' + RUN4),
      chk('10초 안쪽의 작업은 모두 처리한다', P4 + jobs4(8, False) + RUN4)])

# ---------------------------------------------------------------- 5 객관식
b.choice('X-RateLimit-Remaining: 0 을 받은 클라이언트',
         '3번처럼 응답마다 `X-RateLimit-Remaining` 이 옵니다. 파트너 앱이 방금 받은 200 응답에 `X-RateLimit-Remaining: 0` 이 붙어 있었고, 한도는 10초에 10건입니다. 이 앱이 하기에 가장 알맞은 것은?',
         '0 은 "이번 요청까지는 받았다" 는 뜻입니다. 다음 요청이 어떻게 될지 생각해 보세요.',
         ['남은 횟수가 돌아올 때까지 다음 요청을 미룬다',
          '0 은 알림일 뿐이니 같은 속도로 계속 보낸다',
          '429 를 받을 때까지 보낸 뒤 곧바로 다시 보낸다',
          'API 키를 여러 개 만들어 번갈아 보낸다'], 0,
         '남은 횟수가 0 이면 지금 보내는 요청은 429 를 받을 것이 거의 확실하므로, 창이 지나(초기화 시각을 알려 주면 그때까지) 기다리는 것이 서버와 앱 모두에 이롭습니다. 이것이 남은 횟수를 미리 알려 주는 이유입니다. '
         '같은 속도로 보내거나 429 뒤 곧바로 다시 보내면 거절만 늘고 몰림이 커집니다. 키를 여러 개 만들어 나눠 보내는 것은 한도를 피해 가는 것이라 약관 위반이 되기 쉽고 서버 보호의 뜻을 무너뜨립니다.')

# ---------------------------------------------------------------- 6 빈칸
b.fill('검색 한 번에 5점 더하기',
       '2번처럼 사용자 `mina` 의 점수 키 `rl:mina` 에 검색 한 번의 무게 5 를 더하고 더한 뒤의 값을 받으려 합니다. 빈칸을 채우세요.',
       '1 이 아니라 정한 수만큼 더하는 명령입니다.',
       f'redis-cli -p {PORT} {{0}} rl:mina 5', ['INCRBY', 'INCR', 'DECRBY', 'SETEX'], [0],
       '`INCRBY 키 수` 는 키의 정수 값에 그 수를 더하고 더한 뒤의 값을 돌려줍니다(키가 없으면 0 에서 시작). `INCR` 는 1 만 더하고 수를 받지 않으며, `DECRBY` 는 빼고, `SETEX` 는 만료와 함께 값을 덮어씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 보내기 전에 이번 초의 키(sms:초)를 1 올려 자리를 얻는다. 8 을 넘었으면 0.1초 뒤에 다시 해 본다
```edit /srv/lab/s1/send.sh
 D=/srv/lab/s1
+R="redis-cli -p 6361"
+while :; do                                   # 이번 초의 자리 얻기(모든 서버가 같은 키를 센다)
+  s=$(date +%s)
+  n=$($R incr sms:$s)
+  [ "$n" = 1 ] && $R expire sms:$s 5 >/dev/null
+  [ "$n" -le 8 ] && break
+  sleep 0.1
+done
 [ "$($D/sms_api.sh "$1")" = 200 ] || { echo "발송 실패 $1"; exit 1; }
```

rm -f /srv/lab/s1/.blocked; : > /srv/lab/s1/api.log; sh /srv/lab/s1/run.sh 4 6; awk '{print $1, $2}' /srv/lab/s1/api.log | uniq -c

# 서버마다 한도를 나눠 가지면 서버 수가 바뀔 때마다 고쳐야 하고 몰린 서버만 기다린다. 한곳(Redis)에서 함께 세면 서버가 몇 대든 합이 한도를 넘지 않는다.
# 바깥 한도에 딱 맞추지 않고 여유(8/10)를 두는 것은 시계 차이와 경계에 걸친 호출 때문이다. 실제로는 큐에 넣고 발송 작업자가 이 자리를 얻어 보낸다''',
    2: '''# 요청 종류마다 무게(w)를 정하고, 1 대신 무게만큼 올린다(INCRBY)
```edit /srv/lab/s2/api.sh
 u=$1; op=$2
-case "$op" in search|lookup) ;; *) echo 400; exit 1;; esac
+case "$op" in search) w=5;; lookup) w=1;; *) echo 400; exit 1;; esac     # 요청의 무게
 $R set rl:$u 0 EX 10 NX >/dev/null
-n=$($R incr rl:$u)
+n=$($R incrby rl:$u $w)
 if [ "$n" -gt 30 ]; then echo 429; exit 1; fi
```

for i in $(seq 7); do /srv/lab/s2/api.sh mina search; done

# 요청마다 비용(무게)을 두면 같은 한도 안에서 가벼운 조회는 많이, 무거운 검색은 적게 받는다. 무게는 실제 비용(DB 시간)을 재서 정한다.
# 거절된 요청도 점수를 쓰게 할지(이 풀이), 되돌릴지(DECRBY)는 정책이다. 거절된 요청까지 세면 계속 두드리는 클라이언트가 더 오래 막힌다''',
    3: '''# 쓴 횟수(used)와 남은 횟수(left = 10 - used)를 요청 때 변수에 담아 두고, 응답 헤더로 붙인다
```edit /srv/haproxy/haproxy.cfg
     http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
+    http-request set-var(txn.used) sc_http_req_rate(0)
+    http-request set-var(txn.left) int(10),sub(txn.used)
+    http-response set-header X-RateLimit-Limit 10
+    http-response set-header X-RateLimit-Remaining %[var(txn.left)]
     default_backend app
```

sed -n '/^frontend api/,/default_backend/p' /srv/haproxy/haproxy.cfg
haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for i in $(seq 11); do curl -s -D - -o /dev/null -H "X-Api-Key: k1" http://127.0.0.1:8080/ | tr -d '\\r' | grep -iE '^HTTP|ratelimit-remaining' | tr '\\n' ' '; echo; done

# 남은 횟수(와 초기화까지 남은 시간)를 응답마다 알려 주면 클라이언트가 한도에 닿기 전에 스스로 속도를 줄인다.
# IETF 에서 RateLimit 헤더를 표준으로 정리하는 중이고, 지금은 X-RateLimit-* 이름을 쓰는 서비스가 많다''',
    4: '''# 작업에 적힌 넣은 시각($1)부터 10초가 넘었으면 처리하지 않고 drop 으로 남긴다
```edit /srv/lab/s4/worker.sh
   set -- $job
+  if [ $(( $(date +%s) - $1 )) -gt 10 ]; then
+    echo "drop $2" >> $D/done.log     # 앱이 이미 포기한 작업은 버린다
+    continue
+  fi
   $D/handle.sh $2
```

: > /srv/lab/s4/done.log; redis-cli -p 6361 lpush jobs "$(( $(date +%s) - 30 )) old1" >/dev/null; /srv/lab/s4/enqueue.sh new1; /srv/lab/s4/worker.sh; cat /srv/lab/s4/done.log

# 받는 쪽이 이미 포기한 요청을 처리하면 결과는 버려지고 서버 시간만 쓴다. 그동안 기다리는 요청까지 늦어져 모두가 포기하는 악순환이 생긴다.
# 줄에서 기다린 시간으로 버리면(부하 버리기) 남은 처리량이 아직 기다리는 요청에 간다. HAProxy 의 timeout queue 도 같은 생각이다'''
})

if __name__ == '__main__':
    preview(b)
