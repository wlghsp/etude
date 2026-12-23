import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
import json
# 세트 1659: 서비스 간 통신 단원 184(타임아웃·재시도·멱등성) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1653 은 Retry-After·멱등 키·시도별 시간 제한·지수 백오프였다. 여기서는 서킷 브레이커, 전체 시간 예산 나눠 쓰기, 완전 지터 함수, 받는 쪽 중복 제거(Redis SET NX)를 다룬다.
# 채점은 학습자가 만든 스크립트를 채점 쪽에서 직접 실행해 서버 기록(http.log)·시간·출력 분포로 본다.
#   서킷 브레이커: /flaky 가 계속 503 인 상태에서 스크립트를 10번 연달아 부르면 서버에는 3번만 가고, 5초 넘게 쉰 뒤 한 번 부르면 1번 더 간다(반열림 시험).

DOCS = [{"title": "Martin Fowler: CircuitBreaker", "url": "https://martinfowler.com/bliki/CircuitBreaker.html"},
        {"title": "AWS Architecture Blog: Exponential Backoff And Jitter", "url": "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/"},
        {"title": "Redis 문서: SET (NX, EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"}]
NOTE = '이 터미널의 `http://localhost:8080` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다.'


def conf(d):
    return put(f'{L}/http.json', json.dumps(d)) + '\n'


b = SetBuilder(1659, '타임아웃·재시도·멱등성 2: 서킷 브레이커, 시간 예산, 완전 지터, 받는 쪽 중복 제거',
               '재시도가 장애를 키우지 않게 하는 장치들을 직접 만듭니다. 계속 실패하는 상대를 잠시 부르지 않는 서킷 브레이커, 여러 호출이 전체 시간 예산을 나눠 쓰는 방법, '
               '재시도가 한꺼번에 몰리지 않게 하는 완전 지터, 같은 메시지가 두 번 와도 한 번만 처리하는 받는 쪽 중복 제거입니다.',
               'linux-comm', '서비스 간 통신', 184, 45, '🛡️', DOCS, 1659)
b.use_case = '의존 서비스가 죽었을 때 재시도로 상대를 더 무너뜨리지 않고, 중복 전달된 메시지로 돈이 두 번 빠지지 않게 하는 장치를 직접 만들 수 있어요.'

b.choice('층마다 재시도하면',
         '사용자 → API → 주문 → 결제 세 층이 각자 실패하면 3번까지 시도합니다(처음 1번 + 재시도 2번). 결제 서비스가 완전히 죽었을 때, 사용자 요청 하나가 결제에 보내는 요청은 최대 몇 번인가?',
         '바깥 층이 한 번 시도할 때마다 안쪽 층이 3번씩 시도합니다.',
         ['27번', '9번', '3번', '18번'], 0,
         'API 3번 × 주문 3번 × 결제 3번 = 27번입니다. 층이 깊을수록 재시도가 곱으로 불어나 죽은 서비스를 더 두드립니다(재시도 폭풍). '
         '그래서 재시도는 한 층(보통 가장 바깥이나 가장 안쪽)에서만 하거나, 서비스마다 재시도 예산(요청의 10% 이하 등)을 두고, 서킷 브레이커로 끊습니다.')
b.choice('서킷 브레이커가 열리면',
         '결제 API 호출에 서킷 브레이커를 달았습니다. 연속 실패로 "열림" 상태가 되었을 때의 동작으로 맞는 것은?',
         '열림은 "전기가 끊긴" 상태입니다. 일정 시간이 지나면 조심스럽게 다시 시험합니다.',
         ['상대를 부르지 않고 바로 실패를 돌려준다', '실패한 요청을 큐에 모아 두었다가 나중에 보낸다', '요청을 다른 결제 서버로 자동으로 넘긴다', '재시도 횟수를 늘려 성공할 때까지 계속 부른다'], 0,
         '열림 상태에서는 상대를 부르지 않고 즉시 실패(또는 대체 응답)를 돌려줘 스레드·연결이 묶이지 않고 상대도 회복할 틈을 얻습니다. '
         '정한 시간이 지나면 반열림(half-open)으로 바꿔 몇 개만 시험하고, 성공하면 닫힘, 실패하면 다시 열림으로 갑니다.')
b.choice('받는 쪽 중복 제거가 필요한 이유',
         '메시지 큐는 "적어도 한 번" 전달을 보장합니다. 결제 완료 메시지를 받아 포인트를 적립하는 서비스가 해야 할 일로 맞는 것은?',
         '같은 메시지가 두 번 올 수 있다는 뜻입니다.',
         ['메시지 id 를 기록해 이미 처리한 것은 건너뛴다', '큐가 보장하므로 받는 쪽은 그냥 처리하면 된다', '메시지를 받을 때마다 큐에 같은 메시지를 다시 넣는다', '중복을 막으려고 ack 를 보내지 않는다'], 0,
         '"적어도 한 번" 은 처리 후 ack 전에 죽으면 같은 메시지가 다시 온다는 뜻입니다. 받는 쪽이 메시지 id 로 처리 기록을 남기고 이미 있으면 건너뛰어야(멱등 소비자) 포인트가 두 번 쌓이지 않습니다. '
         '처리와 기록을 한 트랜잭션에 묶거나, `SET id 1 NX EX` 처럼 원자적으로 기록합니다.')
b.fill('처리 기록을 원자적으로 남기기',
       '메시지 id 를 Redis 에 "처음 보는 것일 때만" 기록하고, 하루 뒤 지워지게 합니다. 처음이면 OK, 이미 있으면 nil 이 돌아옵니다. 빈칸을 채우세요.',
       '"없을 때만 쓰기" 옵션과 "초 단위 만료" 옵션입니다.',
       'redis-cli SET processed:msg-8812 1 {0} {1} 86400',
       ['NX', 'EX', 'XX', 'PX', 'GET', 'KEEPTTL'], [0, 1],
       '`NX` 는 키가 없을 때만 쓰고, `EX 초` 는 만료를 함께 정합니다. 한 명령이라 두 작업자가 동시에 같은 메시지를 받아도 한쪽만 OK 를 받습니다. '
       '`XX` 는 있을 때만, `PX` 는 밀리초 만료입니다. GET 으로 확인한 뒤 SET 하면 그 사이에 다른 작업자가 끼어들 수 있습니다.')

# ---- 실습 1: 서킷 브레이커
CALL = '''#!/bin/sh
# 결제 API 호출(실습용). 성공하면 본문을 찍고 0, 실패하면 1 로 끝난다.
curl -sf -m 2 localhost:8080/flaky
'''
CB = ('rm -f /srv/lab/breaker.state; : > /var/tmp/.cb_out; B=$(grep -c " GET /flaky" /var/log/commlab/http.log); '
      'for i in 1 2 3 4 5 6 7 8 9 10; do timeout 3 sh /srv/lab/call.sh >/dev/null 2>&1; echo $? >> /var/tmp/.cb_out; done; '
      'A=$(grep -c " GET /flaky" /var/log/commlab/http.log); [ $((A - B)) = 3 ] && ! grep -qx 0 /var/tmp/.cb_out && ! grep -qx 124 /var/tmp/.cb_out')
CB2 = ('sleep 5.5; B=$(grep -c " GET /flaky" /var/log/commlab/http.log); timeout 3 sh /srv/lab/call.sh >/dev/null 2>&1; '
       'A=$(grep -c " GET /flaky" /var/log/commlab/http.log); timeout 3 sh /srv/lab/call.sh >/dev/null 2>&1; C=$(grep -c " GET /flaky" /var/log/commlab/http.log); '
       '[ $((A - B)) = 1 ] && [ $C = $A ]')
b.nt('계속 실패하는 상대를 잠시 부르지 않는 서킷 브레이커',
     NOTE + '\n\n`/srv/lab/call.sh` 는 결제 API(`GET /flaky`)를 한 번 부르는 스크립트입니다. 지금 결제 API 는 **계속 503** 입니다. 이 스크립트에 서킷 브레이커를 넣으세요.\n'
     '- **연속 3번** 실패하면 열림: 그 뒤로는 서버를 부르지 않고 바로 1 로 끝난다.\n'
     '- 열린 지 **5초**가 지나면 다음 호출 **한 번**은 서버를 불러 본다(반열림). 성공하면 닫힘(실패 수 0), 실패하면 다시 5초 열림.\n'
     '- 성공하면 본문을 찍고 0, 실패하면 1. 상태는 **`/srv/lab/breaker.state`** 파일에 둔다(스크립트는 매번 새로 실행된다. 채점은 이 파일을 지우고 닫힘 상태에서 시작한다).\n\n'
     '채점: 스크립트를 10번 연달아 실행해 서버에 **3번만** 갔는지, 그다음 5.5초 쉬고 두 번 실행해 **첫 번째만** 서버에 갔는지 봅니다.',
     '상태 파일에 "연속 실패 수" 와 "열린 시각(date +%s)" 을 적어 두세요. 열림인지 판단: 실패 수 ≥ 3 이고 지금 - 열린 시각 < 5. 반열림 시험이 실패하면 열린 시각을 지금으로 다시 적습니다.',
     "cat > /srv/lab/call.sh <<'EOF'\n#!/bin/sh\nS=/srv/lab/breaker.state\nfails=0; opened=0\n[ -f $S ] && read fails opened < $S\nnow=$(date +%s)\n"
     'if [ "$fails" -ge 3 ] && [ $((now - opened)) -lt 5 ]; then exit 1; fi     # 열림: 부르지 않는다\n'
     'if out=$(curl -sf -m 2 localhost:8080/flaky); then echo "0 0" > $S; echo "$out"; exit 0; fi\n'
     'fails=$((fails + 1)); [ "$fails" -ge 3 ] && opened=$now\necho "$fails $opened" > $S\nexit 1\nEOF\n'
     'for i in $(seq 10); do sh /srv/lab/call.sh; echo " rc=$?"; done; grep -c /flaky /var/log/commlab/http.log   # 3\n\n'
     '# 열린 동안은 기다림 없이 실패를 돌려주니 호출한 쪽의 스레드·연결이 묶이지 않고, 상대는 회복할 틈을 얻는다',
     setup('http', body=conf({'flaky': {'fail_first': 100000, 'status': 503}}), files={f'{L}/call.sh': CALL}),
     [chk('연달아 10번 불러도 서버에는 3번만 갔다', CB),
      chk('5초 뒤에는 한 번만 시험해 본다', CB2)])

# ---- 실습 2: 시간 예산 나눠 쓰기
TWO = '''#!/bin/sh
# 사용: sh /srv/lab/two.sh <첫 호출 지연 ms> <둘째 호출 지연 ms>
# 상품 조회와 재고 조회를 차례로 부른다. 지금은 시간 제한이 없다.
curl -s "localhost:8080/slow?ms=$1" > /dev/null || exit 1
curl -s "localhost:8080/slow?ms=$2" > /dev/null || exit 1
echo done
'''
BUDGET = ('L0=$(wc -l < /var/log/commlab/http.log); run(){ S=$(date +%s%N); timeout 6 sh /srv/lab/two.sh $1 $2 >/dev/null 2>&1; rc=$?; E=$(date +%s%N); echo $rc $(( (E - S) / 1000000 )); }; '
          'set -- $(run 300 400); [ $1 = 0 ] && [ $2 -lt 1300 ] || exit 1; '
          'set -- $(run 900 900); [ $1 != 0 ] && [ $1 != 124 ] && [ $2 -lt 1900 ] && [ $2 -gt 1350 ] || exit 1; '
          'set -- $(run 1800 100); [ $1 != 0 ] && [ $1 != 124 ] && [ $2 -lt 1700 ] && '
          'B=$(tail -n +$((L0 + 1)) /var/log/commlab/http.log | grep -c "ms=100 "); [ "$B" = 0 ]')
b.nt('두 호출이 1.5초 예산을 나눠 쓰게 하기',
     NOTE + '\n\n`/srv/lab/two.sh <ms1> <ms2>` 는 느린 API(`/slow?ms=`)를 차례로 두 번 부릅니다. 이 기능 전체에 주어진 시간은 **1.5초**입니다. 다음처럼 고치세요.\n'
     '- 두 호출을 합쳐 1.5초를 넘기지 않는다. 둘째 호출은 **남은 시간만큼만** 기다린다(첫 호출이 1초 걸렸으면 둘째는 0.5초).\n'
     '- 첫 호출에서 예산을 다 써 버렸으면 둘째 호출은 **보내지 않는다**.\n- 성공하면 `done` 과 종료 코드 0, 예산을 넘기면 0이 아닌 코드.\n\n'
     '채점은 `two.sh 300 400`(성공), `two.sh 900 900`(약 1.5초에 실패), `two.sh 1800 100`(1.5초에 실패하고 둘째 호출 없음)을 실행합니다.',
     '시작 시각을 밀리초로 재 두고(`date +%s%N`), 호출마다 남은 시간을 계산해 curl `-m` 에 소수 초로 넘기세요(awk 로 나누기). 남은 시간이 0 이하면 부르지 않습니다.',
     "cat > /srv/lab/two.sh <<'EOF'\n#!/bin/sh\nstart=$(date +%s%N); budget=1500\n"
     'left() { echo $(( budget - ($(date +%s%N) - start) / 1000000 )); }\n'
     'l=$(left); curl -sf -m $(awk "BEGIN{print $l/1000}") "localhost:8080/slow?ms=$1" > /dev/null || exit 1\n'
     'l=$(left); [ $l -gt 0 ] || exit 1\ncurl -sf -m $(awk "BEGIN{print $l/1000}") "localhost:8080/slow?ms=$2" > /dev/null || exit 1\necho done\nEOF\n'
     'time sh /srv/lab/two.sh 300 400; time sh /srv/lab/two.sh 900 900\n\n'
     '# 호출마다 고정 제한(예: 각 1초)을 주면 합이 예산을 넘는다. 남은 시간을 넘겨 주는 것이 gRPC 데드라인 전파와 같은 생각이다',
     setup('http', files={f'{L}/two.sh': TWO}),
     [chk('세 경우 모두 1.5초 예산 안에서 맞게 끝난다', BUDGET)])

# ---- 실습 3: 완전 지터
JIT = ('for a in 0 1 2 3 4 5; do for i in $(seq 80); do sh /srv/lab/backoff.sh $a; done | '
       'awk -v a=$a \'{ c = 0.2 * 2 ^ a; if (c > 3) c = 3; if ($1 < 0 || $1 > c + 0.001) bad = 1; else h[int(4 * $1 / (c + 0.0011))]++; s += $1; q += $1 * $1; n++; if ($1 > mx) mx = $1; if (n == 1 || $1 < mn) mn = $1 } '
       'END { m = s / n; sd = sqrt(q / n - m * m); if (bad || n != 80 || !h[0] || !h[1] || !h[2] || !h[3] || m < c * 0.35 || m > c * 0.65 || sd < c * 0.2 || mx < c * 0.8 || mn > c * 0.2) exit 1 }\' || exit 1; done')
b.nt('완전 지터 백오프 함수 만들기',
     '재시도 대기 시간을 정하는 `/srv/lab/backoff.sh <시도번호>` 를 만드세요. 시도 번호는 0 부터이고, 기다릴 초(소수)를 한 줄로 찍어야 합니다.\n\n'
     '규칙(AWS 의 "Full Jitter"): `상한 = min(3, 0.2 × 2^시도번호)` 를 구하고, **0 과 상한 사이에서 고르게 무작위**로 고른 값을 찍는다.\n'
     '- 예: 시도 0 → 0~0.2 중 아무 값, 시도 2 → 0~0.8, 시도 5 → 0~3(상한에 걸림)\n\n'
     '채점은 시도 0~5 마다 80번씩 실행해 값의 범위, 평균(상한의 절반 근처), 퍼짐, 네 구간에 고르게 나오는지를 봅니다.',
     '`awk` 의 `srand()` 는 같은 초에 여러 번 부르면 같은 씨앗이 됩니다. 셸의 `/dev/urandom`(`od -An -N4 -tu4 /dev/urandom`)이나 `python3 -c` 의 random 을 쓰면 매번 다릅니다.',
     "cat > /srv/lab/backoff.sh <<'EOF'\n#!/bin/sh\nr=$(od -An -N4 -tu4 /dev/urandom)\n"
     'awk -v a="$1" -v r="$r" \'BEGIN { c = 0.2 * 2 ^ a; if (c > 3) c = 3; printf "%.4f\\n", c * r / 4294967296 }\'\nEOF\n'
     'for a in 0 2 5; do sh /srv/lab/backoff.sh $a; done\n\n'
     '# 모두가 같은 공식으로 기다리면 같은 순간에 다시 몰린다. 0~상한 전체에서 고르는 완전 지터는 ±20% 지터보다 재시도를 더 넓게 흩고 전체 대기 합도 짧다',
     setup(''),
     [chk('시도마다 0~상한에서 고르게 고른다', JIT)])

# ---- 실습 4: 받는 쪽 중복 제거
REDIS = r'''mkdir -p /run/commlab
if [ -f /run/commlab/redis.pid ]; then p=$(cat /run/commlab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/commlab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''
MSGS = r'''python3 - <<'PY'
import json, random
base = [{'id': 'm-%04d' % random.randint(1000, 9999) + str(k), 'user': random.choice(['u1', 'u2', 'u3']), 'points': random.randint(1, 20) * 10} for k in range(30)]
seen = set(); uniq = []
for m in base:
    if m['id'] not in seen: seen.add(m['id']); uniq.append(m)
stream = []
for m in uniq:
    stream.append(m)
    if random.random() < 0.3: stream.append(m)   # 다시 전달된 메시지
random.shuffle(stream)
open('/srv/lab/messages.jsonl', 'w').write(''.join(json.dumps(m) + '\n' for m in stream))
tot = {}
for m in uniq: tot[m['user']] = tot.get(m['user'], 0) + m['points']
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %d\n' % (u, tot.get(u, 0)) for u in ('u1', 'u2', 'u3')))
open('/var/tmp/.lab_n', 'w').write(str(len(uniq)))
PY
'''
CHK4 = ('[ "$(for u in u1 u2 u3; do echo "$u $(redis-cli GET points:$u)"; done | sed "s/ $/ 0/")" = "$(cat /var/tmp/.lab_ans)" ] && '
        '[ "$(redis-cli --scan --pattern "processed:*" | wc -l)" = "$(cat /var/tmp/.lab_n)" ] && '
        'redis-cli --scan --pattern "processed:*" | head -1 | xargs -r redis-cli TTL | awk \'$1 > 0 {f=1} END {exit !f}\'')
b.nt('두 번 온 메시지로 포인트가 두 번 쌓이지 않게',
     '이 터미널에는 Redis(`redis-cli`)가 떠 있습니다. `/srv/lab/messages.jsonl` 은 큐에서 받은 결제 완료 메시지입니다(`{"id", "user", "points"}`). '
     '큐가 "적어도 한 번" 전달이라 **같은 id 의 메시지가 두 번** 들어 있기도 합니다.\n\n'
     '메시지를 한 줄씩 처리해 사용자별 포인트를 Redis 키 `points:<user>` 에 더하세요(`INCRBY`). 조건:\n'
     '- 같은 id 는 한 번만 더한다. 처리한 id 는 `processed:<id>` 키로 기록하고 **하루(86400초) 뒤 지워지게** 한다.\n'
     '- "처리했는지 확인" 과 "기록" 은 한 명령으로 원자적으로 한다(작업자가 여럿이어도 안전하게).',
     '빈칸 문제의 `SET 키 값 NX EX 초` 가 처음이면 OK, 이미 있으면 빈 값(nil)을 돌려줍니다. OK 일 때만 INCRBY 하세요.',
     'while read -r line; do\n  id=$(echo "$line" | jq -r .id); u=$(echo "$line" | jq -r .user); p=$(echo "$line" | jq -r .points)\n'
     '  if [ "$(redis-cli SET processed:$id 1 NX EX 86400)" = OK ]; then redis-cli INCRBY points:$u $p >/dev/null; fi\ndone < /srv/lab/messages.jsonl\n'
     'for u in u1 u2 u3; do echo "$u $(redis-cli GET points:$u)"; done\n\n'
     '# 확인(GET)과 기록(SET)을 따로 하면 두 작업자가 같은 메시지를 동시에 처리할 수 있다. 실제로는 INCRBY 까지 MULTI 나 Lua 로 묶어 "기록했는데 더하기 전에 죽는" 경우도 막는다',
     setup('', after=REDIS + MSGS),
     [chk('사용자별 포인트가 중복 없이 맞고 처리 기록에 만료가 있다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# 첫 호출은 1.5초까지 기다리고 걸린 시간을 받아 둔다. 다 썼으면 여기서 끝내고, 남았으면 둘째 호출에는 남은 시간만 준다
```edit /srv/lab/two.sh
-curl -s "localhost:8080/slow?ms=$1" > /dev/null || exit 1
-curl -s "localhost:8080/slow?ms=$2" > /dev/null || exit 1
+used=$(curl -sf -m 1.5 -o /dev/null -w "%{time_total}" "localhost:8080/slow?ms=$1") || exit 1
+awk "BEGIN { exit !($used < 1.5) }" || exit 1
+left=$(awk "BEGIN { print 1.5 - $used }")
+curl -sf -m $left -o /dev/null "localhost:8080/slow?ms=$2" || exit 1
 echo done
```

time sh /srv/lab/two.sh 300 400
time sh /srv/lab/two.sh 900 900
time sh /srv/lab/two.sh 1800 100

# 호출마다 고정 제한(예: 각 1초)을 주면 합이 예산을 넘는다. 남은 시간을 넘겨 주는 것이 gRPC 데드라인 전파와 같은 생각이다''',
    7: '''# shuf 가 0~10000 가운데 하나를 고르게 뽑는다. 그 비율만큼 상한에 곱한다
cat > /srv/lab/backoff.sh <<'EOF'
#!/bin/sh
r=$(shuf -i 0-10000 -n 1)
awk "BEGIN { c = 0.2 * 2 ^ $1; if (c > 3) c = 3; print c * $r / 10000 }"
EOF
sh /srv/lab/backoff.sh 0
sh /srv/lab/backoff.sh 2
sh /srv/lab/backoff.sh 5

# 모두가 같은 공식으로 기다리면 같은 순간에 다시 몰린다. 0~상한 전체에서 고르는 완전 지터는 ±20% 지터보다 재시도를 더 넓게 흩고 전체 대기 합도 짧다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/call.sh', runs=['for i in $(seq 10); do sh /srv/lab/call.sh; done', 'grep -c /flaky /var/log/commlab/http.log', 'cat /srv/lab/breaker.state'], code=r'''
#!/bin/sh
# 결제 API 호출(실습용). 성공하면 본문을 찍고 0, 실패하면 1 로 끝난다.
S=/srv/lab/breaker.state                  # "연속 실패 수  열린 시각(초)" 한 줄
fails=0; opened=0
[ -f $S ] && read fails opened < $S
now=$(date +%s)
#[ 열려 있으면(fails 가 3 이상이고 열린 지 5초가 안 됐으면) 서버를 부르지 않고 exit 1
#> 5초가 지나면 이 조건을 지나쳐 서버를 한 번 불러 본다(반열림)
if [ "$fails" -ge 3 ] && [ $((now - opened)) -lt 5 ]; then exit 1; fi
#]
if curl -sf -m 2 localhost:8080/flaky; then
  echo "0 0" > $S                         # 성공하면 닫힌다
  exit 0
fi
#[ 실패했다. fails 를 1 늘리고, 3 이상이면 opened 에 now 를 담는다
#> 반열림에서 부른 것이 또 실패하면 opened 가 새 시각으로 바뀌어 다시 5초 동안 열린다
fails=$((fails + 1))
[ "$fails" -ge 3 ] && opened=$now
#]
echo "$fails $opened" > $S
exit 1
'''),
})

if __name__ == '__main__':
    preview(b)
