import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1360: 시스템 설계 단원 80(장애 격리와 회복) 쉬운 실습 2 — 실습 836 뒤(심화 788 앞)에 둔다. 터미널 4개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 퀴즈 787 의 판단(1 타임아웃 예산, 3 계층 재시도 곱, 5 브레이커 최소 요청 수, 9 열어 둘까 닫을까)을
#   836(타임아웃·기본값·재시도 3번)을 막 끝낸 사람이 한두 줄 고쳐 해 본다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 fail-open·열어 둘·deadline·마감·TRIES·재시도·브레이커·최소 요청 수 로 grep):
#   788(심화): 2 타임아웃, 3 haproxy 로 /report 처리자 2개 분리(풀 분리), 4 한 계층의 재시도 5번 → 최대 1번, 5 연속 3번 실패로 여는 브레이커(2초 열림·반열림) 를 처음부터 만들기.
#   836: 1 timeout 1, 2 실패하면 기본값, 3 결제 재시도 3번까지. 1076:1 백오프·지터, 1112:1 Retry-After 재시도, 1223 오류율로 되돌리기(배포).
#   그래서 풀 분리(788:3 과 같은 도구·상황)와 "연속 실패로 여는 브레이커 만들기"(788:5)는 뺐다. 겹치지 않게:
#   (1) 한도 확인 Redis 가 죽으면 열어 두고(fail-open), 권한 확인이 죽거나 느리면 닫기(fail-closed) — 787:9 의 손연습, 어느 세트에도 실습 없음,
#   (2) 세 계층이 각자 재시도해 곱해지는 DB 호출 수를 재고 재시도를 한 계층에만 남기기(788:4 는 한 계층의 횟수 줄이기),
#   (3) 앞에서 쓴 시간을 빼고 남은 마감을 다음 호출의 타임아웃과 헤더(X-Deadline-Ms)로 넘기기(836:1 은 고정 1초),
#   (4) 이미 있는 실패율 브레이커가 새벽에 표본 몇 건으로 열리는 문제에 최소 요청 수 조건 더하기(787:5 의 손연습, 788:5 와 규칙이 다르다).
# 샌드박스 linux(etude-linux: redis 6.0, perl, curl, sh=dash, python3 없음). 의존 서비스는 셸 스크립트와 perl 서버로 흉내 내고,
#   채점은 흉내 스크립트를 원래 내용으로 다시 써 놓고(836 과 같은 방식) 출력·종료 코드·호출 수·걸린 시간으로 본다. 기대값은 /var/tmp/.lab_g80* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def ms():
    return '$(($(date +%s%N)/1000000))'

PORT = 6360
R = f'redis-cli -p {PORT}'
V = '/var/tmp/.lab_g80'

b = SetBuilder(1360, '장애 격리 실습 2: 한도 확인은 열어 두고 권한 확인은 닫기, 계층마다 곱해지는 재시도, 남은 마감 넘기기, 새벽에 열리는 브레이커',
               '836 에서 넣은 타임아웃·재시도를 한 걸음 더 씁니다. 확인 서비스가 죽었을 때 요청을 통과시킬지 막을지 확인마다 정하고, 세 계층이 각자 재시도해 DB 호출이 곱해지는 것을 재서 한 계층으로 줄이고, '
               '앞에서 쓴 시간을 뺀 남은 마감을 다음 호출에 넘기고, 표본이 적은 새벽에 우연한 실패로 열리는 서킷 브레이커에 최소 요청 수를 더합니다.',
               'linux', '시스템 설계', 80, 0, '🧯',
               [{"title": "AWS Builders' Library: Timeouts, retries, and backoff with jitter", "url": "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/"},
                {"title": "gRPC: Deadlines", "url": "https://grpc.io/docs/guides/deadlines/"},
                {"title": "Martin Fowler: CircuitBreaker", "url": "https://martinfowler.com/bliki/CircuitBreaker.html"},
                {"title": "timeout(1)", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"}], 1360)
b.use_case = '확인용 서비스가 죽었을 때 통과시킬지 막을지 정하고, 재시도 폭주와 마감을 넘긴 호출, 새벽에 괜히 열리는 브레이커를 바로 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 열어 둘까 닫을까
AUTHZ = '''#!/bin/sh
# 권한 확인 서비스(흉내, 고칠 수 없음). 사용: authz.sh 사용자 고객번호
# 종료 코드 0 = 볼 수 있음, 1 = 볼 수 없음, 그 밖 = 확인 서비스 오류. 상태는 authz.mode (ok, down, slow)
D=/srv/lab/g1
case "$(cat $D/authz.mode 2>/dev/null)" in
  down) echo "authz: 503 Service Unavailable" >&2; exit 3 ;;
  slow) sleep 30 ;;
esac
grep -qx "$1 $2" $D/acl
'''
GATE = f'''#!/bin/sh
# API 앞단 확인. 사용: gate.sh 사용자 고객번호   출력: 200(통과) 403(권한 없음) 429(한도 넘음) 503(확인 불가) 중 하나
R="{R}"
D=/srv/lab/g1
u=$1; c=$2
# 1) 한도 확인: 사용자마다 1분에 100번
n=$($R incr rl:$u 2>/dev/null)
if [ -z "$n" ]; then echo 503; exit 1; fi
[ "$n" = 1 ] && $R expire rl:$u 60 >/dev/null
if [ "$n" -gt 100 ]; then echo 429; exit 1; fi
# 2) 권한 확인: 이 사용자가 이 고객 정보를 볼 수 있는가
$D/authz.sh $u $c
if [ $? = 1 ]; then echo 403; exit 1; fi
echo 200
'''
RUP = (f"{R} ping >/dev/null 2>&1 || {{ redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
       f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; }}")
RDOWN = f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3"
LAB1 = f'''#!/bin/sh
# 시험 도우미. 사용: lab.sh redis up|down   lab.sh authz ok|down|slow
case "$1 $2" in
  "redis up") {RUP} ;;
  "redis down") {RDOWN} ;;
  "authz "*) echo "$2" > /srv/lab/g1/authz.mode ;;
esac
'''
# 사용자·고객 번호를 매번 바꾼다. u 는 c1 을 볼 수 있고 c2 는 못 본다
P1 = (put('/srv/lab/g1/authz.sh', AUTHZ) + '; chmod +x /srv/lab/g1/authz.sh; ' + RUP + '; '
      'u=u$(od -An -N2 -tu2 /dev/urandom | tr -d " "); c1=c$(shuf -i 100-499 -n 1); c2=c$(shuf -i 500-999 -n 1); '
      f'echo "$u $c1" > /srv/lab/g1/acl; echo ok > /srv/lab/g1/authz.mode; {R} del rl:$u >/dev/null; ')
def gate(args, want, ok):
    return (f'o=$(timeout 5 /srv/lab/g1/gate.sh {args} 2>/dev/null); rc=$?; [ "$(printf "%s\\n" "$o" | head -1)" = {want} ] && '
            + ('[ $rc -eq 0 ]' if ok else '[ $rc -ne 0 ]'))
b.nt('한도 확인 Redis 가 죽으면 열어 두고, 권한 확인이 죽으면 닫기',
     '`/srv/lab/g1/gate.sh 사용자 고객번호` 는 API 앞에서 두 가지를 확인하고 `200`(통과), `403`(권한 없음), `429`(한도 넘음), `503`(확인 불가) 가운데 하나를 찍습니다(200 만 종료 코드 0).\n'
     f'- **한도 확인**: Redis(`{R}`)로 사용자마다 1분에 100번까지 셉니다. 뒤의 서버는 평소 부하가 처리 한도의 30% 라 이 확인이 잠깐 없어도 버팁니다.\n'
     '- **권한 확인**: `/srv/lab/g1/authz.sh 사용자 고객번호` 가 이 사용자가 이 고객 정보를 볼 수 있는지 판정합니다(종료 코드 0 볼 수 있음, 1 볼 수 없음, 그 밖은 확인 서비스 오류).\n\n'
     '지금은 거꾸로 되어 있습니다. Redis 가 죽으면 모든 요청이 503 으로 막히고, 권한 확인 서비스가 죽으면 **아무나 통과**합니다. 퀴즈 787 처럼 확인마다 기본 동작을 정해 `gate.sh` 를 고치세요.\n'
     '1. Redis 에 닿지 못하면 한도 확인을 **건너뛰고 통과**시킵니다(fail-open). 권한 확인은 그대로 합니다.\n'
     '2. 권한 확인이 오류를 내거나 **1초 안에 답하지 않으면** `503` 으로 **막습니다**(fail-closed).\n'
     '3. 정상일 때의 `200`·`403`·`429` 는 지금과 같습니다.\n\n'
     '시험 도우미: `sh /srv/lab/g1/lab.sh redis down` / `redis up`, `sh /srv/lab/g1/lab.sh authz down` / `slow` / `ok`. 볼 수 있는 짝은 `/srv/lab/g1/acl` 에 있습니다. `authz.sh` 는 고치지 않습니다.',
     'Redis 쪽은 값을 못 받았을 때(`-z "$n"`) 끝내지 말고 다음 단계로 넘어가게 바꾸면 됩니다. 권한 쪽은 836 에서 쓴 `timeout 1` 로 부르고, 종료 코드를 0·1·그 밖으로 나눠 보세요(`timeout` 이 멈추면 124).',
     "cat > /srv/lab/g1/gate.sh <<'EOF'\n#!/bin/sh\n" f"R=\"{R}\"\n" "D=/srv/lab/g1\nu=$1; c=$2\n"
     "n=$($R incr rl:$u 2>/dev/null)\nif [ -n \"$n\" ]; then\n  [ \"$n\" = 1 ] && $R expire rl:$u 60 >/dev/null\n  if [ \"$n\" -gt 100 ]; then echo 429; exit 1; fi\n"
     "else\n  echo '한도 확인 불가: 통과시킴' >&2          # fail-open: 잠깐 한도가 없어도 뒤가 버틴다\nfi\n"
     "timeout 1 $D/authz.sh $u $c; rc=$?\nif [ $rc = 1 ]; then echo 403; exit 1; fi\n"
     "if [ $rc != 0 ]; then echo 503; exit 1; fi      # fail-closed: 확인 못 하면 막는다\necho 200\nEOF\n"
     "sh /srv/lab/g1/lab.sh redis down; /srv/lab/g1/gate.sh $(cat /srv/lab/g1/acl); sh /srv/lab/g1/lab.sh redis up\n"
     "sh /srv/lab/g1/lab.sh authz down; /srv/lab/g1/gate.sh $(cat /srv/lab/g1/acl); sh /srv/lab/g1/lab.sh authz ok\n\n"
     "# 통과의 피해(잠깐 한도 없음)가 막힘의 피해(모든 사용자 거절)보다 작으면 열어 두고, 통과의 피해(남의 고객 정보 유출)가 크면 닫는다.\n"
     "# 열어 둔 동안은 로그·지표로 알리고, 뒤 서버가 이미 한도 근처라면 서버 안의 단순한 지역 한도를 대신 쓴다",
     up('g1', [('authz.sh', AUTHZ), ('gate.sh', GATE), ('lab.sh', LAB1)],
        RUP + "; echo 'kim c101' > /srv/lab/g1/acl; echo ok > /srv/lab/g1/authz.mode"),
     [chk('모두 정상일 때 통과·권한 없음·한도 넘음이 그대로다',
          P1 + gate('$u $c1', 200, True) + ' && ' + gate('$u $c2', 403, False) + f' && {R} set rl:$u 100 EX 60 >/dev/null && ' + gate('$u $c1', 429, False)),
      chk('한도 확인 Redis 가 죽어도 권한 있는 요청은 통과하고 권한 없는 요청은 막힌다',
          P1 + RDOWN + '; ' + gate('$u $c1', 200, True) + ' && ' + gate('$u $c2', 403, False) + '; r=$?; ' + RUP + '; exit $r'),
      chk('권한 확인이 오류를 내면 503 으로 막는다',
          P1 + 'echo down > /srv/lab/g1/authz.mode; ' + gate('$u $c1', 503, False) + '; r=$?; echo ok > /srv/lab/g1/authz.mode; exit $r'),
      chk('권한 확인이 답하지 않으면 2초 안에 503 으로 막는다',
          P1 + f'echo slow > /srv/lab/g1/authz.mode; s={ms()}; ' + gate('$u $c1', 503, False) + f' && [ $(({ms()} - s)) -lt 2000 ]; r=$?; '
          'echo ok > /srv/lab/g1/authz.mode; pkill -x sleep 2>/dev/null; exit $r')])

# ---------------------------------------------------------------- 2 계층마다 곱해지는 재시도
def layer(name, what, nxt):
    return f'''#!/bin/sh
# {what}. 사용: {name}.sh 요청번호   아래 계층이 실패하면 다시 부른다
TRIES=@{name}@
i=0
while [ $i -lt $TRIES ]; do
  i=$((i + 1))
  out=$(/srv/lab/g2/{nxt} "$1") && {{ echo "$out"; exit 0; }}
done
exit 1
'''
DB2 = '''#!/bin/sh
# DB 흉내(고칠 수 없음). 사용: db.sh 요청번호   호출마다 calls.log 에 한 줄. 상태는 db.mode (ok, down, flaky)
D=/srv/lab/g2
echo "$1" >> $D/calls.log
case "$(cat $D/db.mode 2>/dev/null)" in
  down) exit 1 ;;
  flaky) [ -e $D/seen.$1 ] || { touch $D/seen.$1; exit 1; } ;;
esac
echo "row-$1"
'''
SET2 = ("w=$(shuf -i 2-4 -n 1); a=$(shuf -i 2-4 -n 1); d=$(shuf -i 2-4 -n 1); "
        "sed -i \"s/@web@/$w/\" /srv/lab/g2/web.sh; sed -i \"s/@api@/$a/\" /srv/lab/g2/api.sh; sed -i \"s/@dal@/$d/\" /srv/lab/g2/dal.sh; "
        f"echo $((w * a * d)) > {V}.n2; echo ok > /srv/lab/g2/db.mode; : > /srv/lab/g2/calls.log")
P2 = (put('/srv/lab/g2/db.sh', DB2) + '; chmod +x /srv/lab/g2/db.sh; rm -f /srv/lab/g2/seen.*; : > /srv/lab/g2/calls.log; '
      'id=r$(od -An -N2 -tu2 /dev/urandom | tr -d " "); ')
def run2(mode):
    return f'echo {mode} > /srv/lab/g2/db.mode; o=$(timeout 10 /srv/lab/g2/web.sh $id 2>/dev/null); rc=$?; echo ok > /srv/lab/g2/db.mode; c=$(grep -cx "$id" /srv/lab/g2/calls.log); '
b.nt('세 계층이 각자 재시도하자 DB 호출이 곱으로 늘어난다',
     '요청은 `/srv/lab/g2/web.sh` → `api.sh` → `dal.sh` → `db.sh`(DB 흉내) 순서로 내려가고, 세 계층이 모두 아래가 실패하면 **각자 정해 둔 횟수(`TRIES`)만큼** 다시 부릅니다. '
     '`db.sh` 는 불릴 때마다 `/srv/lab/g2/calls.log` 에 요청번호를 한 줄 남기고, 상태는 `/srv/lab/g2/db.mode`(`ok`, `down`, `flaky`: 요청마다 첫 번째만 실패)로 바꿉니다.\n\n'
     '1. 먼저 재 보세요. `echo down > /srv/lab/g2/db.mode; : > /srv/lab/g2/calls.log; /srv/lab/g2/web.sh r1; wc -l < /srv/lab/g2/calls.log` 로 **요청 하나가 DB 를 몇 번 부르는지** 세어 그 수를 `/srv/lab/g2/answer.txt` 에 숫자만 적으세요(고치기 전에 잽니다).\n'
     '2. 재시도를 **한 계층에만** 남겨, DB 가 멈췄을 때 요청 하나가 DB 를 **정확히 3번**(처음 1번 + 다시 2번) 부르게 고치세요. 나머지 두 계층은 한 번만 부릅니다.\n'
     '3. 한 번만 실패하는 일시 오류(`flaky`)는 여전히 재시도로 살아나 `row-요청번호` 를 찍어야 합니다.\n\n'
     '`db.sh` 는 고치지 않습니다. 마치면 `echo ok > /srv/lab/g2/db.mode` 로 돌려 두세요.',
     '퀴즈 787 처럼 시도 횟수는 계층마다 **곱해집니다**. 세 파일 첫머리의 `TRIES=` 값을 보세요. 재시도를 어디에 둘지는 같은 요청을 다시 보내도 안전한지 아는 층, 보통 DB 에 가장 가까운 층입니다.',
     "grep -H '^TRIES=' /srv/lab/g2/web.sh /srv/lab/g2/api.sh /srv/lab/g2/dal.sh\n"
     "echo down > /srv/lab/g2/db.mode; : > /srv/lab/g2/calls.log; /srv/lab/g2/web.sh r1; wc -l < /srv/lab/g2/calls.log > /srv/lab/g2/answer.txt; cat /srv/lab/g2/answer.txt\n"
     "sed -i 's/^TRIES=.*/TRIES=1/' /srv/lab/g2/web.sh /srv/lab/g2/api.sh      # 위 두 계층은 한 번만\n"
     "sed -i 's/^TRIES=.*/TRIES=3/' /srv/lab/g2/dal.sh                         # DB 에 가장 가까운 층만 3번\n"
     ": > /srv/lab/g2/calls.log; /srv/lab/g2/web.sh r2; wc -l < /srv/lab/g2/calls.log\n"
     "echo flaky > /srv/lab/g2/db.mode; /srv/lab/g2/web.sh r3; echo ok > /srv/lab/g2/db.mode\n\n"
     "# 3 계층이 3 번씩이면 3 × 3 × 3 = 27 배가 된다. DB 가 잠깐 느려진 순간 부하가 수십 배로 불어나 회복을 막는다.\n"
     "# 재시도는 한 층에만 두고, 위층은 아래층의 실패를 그대로 전한다",
     up('g2', [('web.sh', layer('web', '웹 계층', 'api.sh')), ('api.sh', layer('api', 'API 계층', 'dal.sh')),
               ('dal.sh', layer('dal', '데이터 접근 계층', 'db.sh')), ('db.sh', DB2)], SET2),
     [chk('적어 둔 DB 호출 수가 고치기 전의 값과 같다',
          f'[ "$(tr -d " \\n" < /srv/lab/g2/answer.txt 2>/dev/null)" = "$(cat {V}.n2)" ]'),
      chk('DB 가 멈추면 요청 하나가 DB 를 정확히 3번 부르고 실패로 끝난다',
          P2 + run2('down') + '[ $rc -ne 0 ] && [ "$c" -eq 3 ]'),
      chk('한 번만 실패하는 오류는 재시도로 살아난다',
          P2 + run2('flaky') + '[ $rc -eq 0 ] && [ "$o" = "row-$id" ] && [ "$c" -eq 2 ]'),
      chk('DB 가 정상이면 한 번만 부른다',
          P2 + run2('ok') + '[ $rc -eq 0 ] && [ "$o" = "row-$id" ] && [ "$c" -eq 1 ]')])

# ---------------------------------------------------------------- 3 남은 마감 넘기기
# 재고 서비스(perl, 9380): 받은 X-Deadline-Ms 를 seen.log 에 적고, stock.mode 가 slow 면 5초 뒤 답한다
STOCK_PL = r'''use IO::Socket::INET; $SIG{CHLD} = 'IGNORE';
my $s = IO::Socket::INET->new(LocalPort => 9380, Listen => 50, ReuseAddr => 1) or die;
while (my $c = $s->accept) {
  if (fork) { close $c; next }
  my $d = 'none'; my $l;
  while (defined($l = <$c>)) { last if $l =~ /^\r?$/; $d = $1 if $l =~ /^X-Deadline-Ms:\s*(\S+)/i }
  open my $f, '>>', '/srv/lab/g3/seen.log'; print $f "$d\n"; close $f;
  open my $m, '<', '/srv/lab/g3/stock.mode'; my $mode = <$m> // 'fast'; close $m;
  sleep 5 if $mode =~ /slow/;
  print $c "HTTP/1.0 200 OK\r\nContent-Length: 8\r\n\r\nstock=12";
  close $c; exit 0;
}
'''
ORDER = '''#!/bin/sh
# 주문 조회. 사용: order.sh 주문번호   게이트웨이는 이 요청을 2초(2000ms)에 포기한다
D=/srv/lab/g3
start=$(($(date +%s%N)/1000000))                 # 시작 시각(ms)
sleep $(cat $D/work.sec)                          # 주문 정보 읽기. 날마다 0.3~0.9초
s=$(curl -s -m 3 "http://127.0.0.1:9380/stock?order=$1") || { echo "재고 확인 실패"; exit 1; }
echo "주문 $1 $s"
'''
START3 = ("pkill -f '^perl /srv/lab/g3/stock.pl' 2>/dev/null; sleep 0.2; " + put('/srv/lab/g3/stock.pl', STOCK_PL) +
          "; echo fast > /srv/lab/g3/stock.mode; echo 0.5 > /srv/lab/g3/work.sec; : > /srv/lab/g3/seen.log; "
          "(setsid perl /srv/lab/g3/stock.pl </dev/null >/dev/null 2>&1 &); "
          "i=0; while ! curl -s -m 1 -o /dev/null http://127.0.0.1:9380/ && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; : > /srv/lab/g3/seen.log")
# 재고는 빠르게 되돌리고, 하는 일 시간 0.30~0.89초 무작위. 서버가 죽어 있으면 다시 띄운다. 느린 재고 체크는 0.9초로 고정해 고정 -m 2 오답(약 2.9초)이 늘 걸리게 한다
P3 = ("echo fast > /srv/lab/g3/stock.mode; curl -s -m 1 -o /dev/null http://127.0.0.1:9380/ || { (setsid perl /srv/lab/g3/stock.pl </dev/null >/dev/null 2>&1 &); sleep 0.5; }; "
      "w=$(shuf -i 30-89 -n 1); echo 0.$w > /srv/lab/g3/work.sec; : > /srv/lab/g3/seen.log; id=o$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); ")
b.nt('앞에서 쓴 시간을 빼고 남은 마감을 재고 호출에 넘기기',
     '`/srv/lab/g3/order.sh 주문번호` 는 주문 정보를 읽은 뒤(0.3~0.9초, `work.sec`) 재고 서비스(`http://127.0.0.1:9380/stock`)를 부릅니다. 게이트웨이는 이 요청을 **2초**에 포기하는데, '
     '재고 호출의 타임아웃이 늘 3초(`curl -m 3`)라서 재고가 느린 날에는 2초를 훌쩍 넘겨 매달리고, 게이트웨이가 이미 포기한 요청을 재고 서비스는 끝까지 처리합니다.\n\n'
     '`order.sh` 를 고쳐 **시작부터 2초 안에** 끝나게 하세요.\n'
     '1. 재고를 부르기 직전에 **남은 시간(ms) = 2000 − 지금까지 쓴 시간** 을 계산합니다.\n'
     '2. 재고 호출의 타임아웃을 그 남은 시간으로 잡고, 남은 시간을 요청 헤더 **`X-Deadline-Ms: 남은ms`** 로 함께 보내 재고 서비스도 알게 합니다.\n'
     '3. 재고가 정상이면 지금처럼 `주문 번호 stock=12` 를, 시간 안에 못 받으면 `재고 확인 실패` 를 찍고 실패(0 이 아닌 종료 코드)로 끝납니다.\n\n'
     '재고 서비스가 받은 헤더 값은 `/srv/lab/g3/seen.log` 에 한 줄씩 남습니다. 느린 재고는 `echo slow > /srv/lab/g3/stock.mode`, 되돌리기는 `echo fast > /srv/lab/g3/stock.mode` 입니다.',
     '시작 시각은 이미 `start` 에 ms 로 있습니다. 같은 식으로 지금 시각을 구해 빼면 쓴 시간입니다. `curl -m` 은 소수 초를 받고(예: `-m 1.25`), 헤더는 `-H "이름: 값"` 으로 붙입니다. ms 를 초로 바꾸는 소수 계산은 `awk` 로 할 수 있습니다.',
     "cat > /srv/lab/g3/order.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/g3\nstart=$(($(date +%s%N)/1000000))\nsleep $(cat $D/work.sec)\n"
     "left=$((2000 - ($(date +%s%N)/1000000 - start)))   # 남은 마감(ms)\n"
     "if [ $left -le 0 ]; then echo \"재고 확인 실패\"; exit 1; fi\n"
     "sec=$(awk -v l=$left 'BEGIN{printf \"%.3f\", l / 1000}')\n"
     "s=$(curl -s -m $sec -H \"X-Deadline-Ms: $left\" \"http://127.0.0.1:9380/stock?order=$1\") || { echo \"재고 확인 실패\"; exit 1; }\n"
     "echo \"주문 $1 $s\"\nEOF\n"
     "/srv/lab/g3/order.sh a1; tail -1 /srv/lab/g3/seen.log\n"
     "echo slow > /srv/lab/g3/stock.mode; s=$(date +%s%N); /srv/lab/g3/order.sh a2; echo $(( ($(date +%s%N) - s) / 1000000 ))ms; echo fast > /srv/lab/g3/stock.mode\n\n"
     "# 고정 타임아웃은 앞에서 쓴 시간을 모른다. 남은 마감을 넘기면 각 단계가 '전체 마감' 안에서만 기다리고,\n"
     "# 받은 쪽도 남은 시간이 자기 처리 시간보다 짧으면 일을 시작하지 않고 바로 포기할 수 있다(gRPC 의 deadline 전파와 같은 생각)",
     up('g3', [('order.sh', ORDER)], START3),
     [chk('재고가 정상이면 주문과 재고를 찍고 남은 시간을 헤더로 넘긴다',
          P3 + 'o=$(timeout 5 /srv/lab/g3/order.sh $id 2>/dev/null); rc=$?; sleep 0.2; d=$(tail -1 /srv/lab/g3/seen.log); e=$((2000 - w * 10)); '
          '[ $rc -eq 0 ] && [ "$o" = "주문 $id stock=12" ] && [ "$(wc -l < /srv/lab/g3/seen.log)" -eq 1 ] && '
          'case "$d" in *[!0-9]*|"") false;; *) [ "$d" -le $((e + 10)) ] && [ "$d" -ge $((e - 250)) ];; esac'),
      chk('재고가 느리면 마감 2초 무렵에 실패로 끝난다',
          P3 + f'w=90; echo 0.90 > /srv/lab/g3/work.sec; echo slow > /srv/lab/g3/stock.mode; s={ms()}; o=$(timeout 8 /srv/lab/g3/order.sh $id 2>/dev/null); rc=$?; t=$(({ms()} - s)); echo fast > /srv/lab/g3/stock.mode; '
          '[ $rc -ne 0 ] && [ "$o" = "재고 확인 실패" ] && [ $t -lt 2500 ] && [ $t -ge $((w * 10)) ]')])

# ---------------------------------------------------------------- 4 새벽에 열리는 브레이커
CALL4 = '''#!/bin/sh
# 추천 서비스 호출 + 서킷 브레이커. 사용: call.sh
# 결과마다 results 에 "유닉스초 ok|fail" 한 줄을 남기고, 최근 10초의 실패율이 50% 이상이면 열려서 추천을 부르지 않는다
D=/srv/lab/g4
now=$(date +%s)
touch $D/results
set -- $(awk -v now=$now '$1 > now - 10 { n++; if ($2 == "fail") f++ } END { print n + 0, f + 0 }' $D/results)
n=$1; f=$2
if [ $n -gt 0 ] && [ $((f * 100 / n)) -ge 50 ]; then
  echo "503 브레이커 열림"; exit 1
fi
if r=$(timeout 1 $D/reco.sh); then
  echo "$now ok" >> $D/results; echo "추천: $r"
else
  echo "$now fail" >> $D/results; echo "503 추천 실패"; exit 1
fi
'''
RECO4 = '''#!/bin/sh
# 추천 서비스(흉내, 고칠 수 없음). 호출마다 calls.log 에 한 줄. 상태는 reco.mode (ok, down)
D=/srv/lab/g4
echo call >> $D/calls.log
[ "$(cat $D/reco.mode 2>/dev/null)" = down ] && exit 1
echo "마우스, 손목 받침"
'''
# 최근 10초 안의 결과 n 줄(그중 f 줄 실패)을 만든다. 오래된 줄(20초 전)도 섞는다
def results(n, f, old=0):
    return (f"now=$(date +%s); : > /srv/lab/g4/results; i=0; while [ $i -lt {old} ]; do echo \"$((now - 20)) fail\" >> /srv/lab/g4/results; i=$((i+1)); done; "
            f"i=0; while [ $i -lt {n} ]; do if [ $i -lt {f} ]; then s=fail; else s=ok; fi; echo \"$((now - i % 5)) $s\" >> /srv/lab/g4/results; i=$((i+1)); done; ")
P4 = (put('/srv/lab/g4/reco.sh', RECO4) + '; chmod +x /srv/lab/g4/reco.sh; echo ok > /srv/lab/g4/reco.mode; : > /srv/lab/g4/calls.log; x=$(shuf -i 0-4 -n 1); ')
CALLED = 'o=$(timeout 5 /srv/lab/g4/call.sh 2>/dev/null); rc=$?; c=$(wc -l < /srv/lab/g4/calls.log); '
b.nt('새벽에 표본 몇 건으로 열리는 서킷 브레이커: 최소 요청 수 더하기',
     '`/srv/lab/g4/call.sh` 는 추천 서비스(`reco.sh`)를 부르는 서킷 브레이커입니다. 결과마다 `/srv/lab/g4/results` 에 `유닉스초 ok|fail` 한 줄을 남기고, '
     '**최근 10초의 실패율이 50% 이상**이면 열려서 추천을 부르지 않고 `503 브레이커 열림` 을 찍습니다.\n\n'
     '낮에는 10초에 수백 건이라 잘 맞지만, 새벽에는 10초에 몇 건뿐이라 정상인 추천 서비스가 우연히 3건 중 2건만 실패해도 브레이커가 열려 새벽 사용자가 추천을 못 봅니다(퀴즈 787).\n\n'
     '`call.sh` 를 고쳐 **최근 10초의 결과가 20건 이상일 때만** 실패율로 열지 말지 판단하게 하세요. 20건이 안 되면 실패율과 상관없이 추천을 부릅니다. '
     '나머지(10초 창, 50% 기준, `results` 줄 모양, 출력)는 그대로 둡니다. `reco.sh` 는 고치지 않고, 상태는 `/srv/lab/g4/reco.mode`(`ok`, `down`)로 바꿉니다.\n\n'
     '시험: `now=$(date +%s); for i in 1 2 3; do echo "$now fail"; done > /srv/lab/g4/results; /srv/lab/g4/call.sh`',
     '열지 말지 정하는 `if` 줄을 찾아 보세요. 창 안의 결과 수는 이미 `n` 에 들어 있습니다. `[ 조건 ] && [ 조건 ]` 으로 조건을 하나 더 붙일 수 있습니다.',
     "sed -i 's/^if \\[ \\$n -gt 0 \\] &&/if [ $n -ge 20 ] \\&\\&/' /srv/lab/g4/call.sh\n"
     "grep -n '^if \\[ \\$n' /srv/lab/g4/call.sh\n"
     "now=$(date +%s); for i in 1 2 3; do echo \"$now fail\"; done > /srv/lab/g4/results; /srv/lab/g4/call.sh\n\n"
     "# 표본이 작으면 실패율은 우연에 크게 흔들린다. 최소 요청 수를 채운 뒤에만 비율로 판단한다.\n"
     "# 대가로 요청이 적은 시간대의 장애는 늦게 감지되므로 그 시간대 알림은 따로 건다",
     up('g4', [('call.sh', CALL4), ('reco.sh', RECO4)], 'echo ok > /srv/lab/g4/reco.mode; : > /srv/lab/g4/results; : > /srv/lab/g4/calls.log'),
     [chk('최근 결과가 적으면 실패가 많아도 추천을 부른다',
          P4 + results('$((3 + x))', '$((2 + x))') + CALLED + '[ $rc -eq 0 ] && [ "$o" = "추천: 마우스, 손목 받침" ] && [ "$c" -eq 1 ] && [ "$(tail -1 /srv/lab/g4/results | cut -d" " -f2)" = ok ]'),
      chk('20건 이상이고 실패율이 50% 이상이면 부르지 않고 바로 막는다',
          P4 + results('$((20 + x))', '$((15 + x))') + CALLED + '[ $rc -ne 0 ] && [ "$o" = "503 브레이커 열림" ] && [ "$c" -eq 0 ]'),
      chk('20건 이상이어도 실패율이 50% 미만이면 부른다',
          P4 + results('$((24 + x))', '$((5 + x))') + CALLED + '[ $rc -eq 0 ] && [ "$c" -eq 1 ]'),
      chk('10초보다 오래된 결과는 세지 않는다',
          P4 + results('$((4 + x))', '$((4 + x))', 30) + 'echo down > /srv/lab/g4/reco.mode; ' + CALLED + 'echo ok > /srv/lab/g4/reco.mode; '
          '[ $rc -ne 0 ] && [ "$o" = "503 추천 실패" ] && [ "$c" -eq 1 ] && [ "$(tail -1 /srv/lab/g4/results | cut -d" " -f2)" = fail ]')])

# ---------------------------------------------------------------- 5 객관식
b.choice('남은 마감이 자기 처리 시간보다 짧을 때 받은 쪽의 동작',
         '3번처럼 재고 서비스가 요청 헤더로 남은 마감을 받습니다. 재고 서비스의 처리는 늘 0.4초쯤 걸리는데, 어떤 요청에 `X-Deadline-Ms: 50` 이 왔습니다. 가장 알맞은 동작은?',
         '부른 쪽이 50ms 뒤에도 답을 기다리고 있을지 생각해 보세요.',
         ['일을 시작하지 않고 바로 실패를 돌려준다',
          '끝까지 처리해 0.4초 뒤에 결과를 돌려준다',
          '헤더를 무시하고 처리한 뒤 결과를 캐시에 넣어 둔다',
          '처리 시간을 벌기 위해 응답을 두 번 나눠 보낸다'], 0,
         '부른 쪽은 50ms 뒤에 포기하므로, 0.4초 걸려 만든 결과는 받을 사람이 없고 자원만 씁니다. 남은 마감이 처리 시간보다 짧으면 바로 실패를 돌려주는 것이 마감 전파의 목적입니다. '
         '끝까지 처리하는 것은 마감을 모를 때의 동작이고, 결과를 캐시에 넣는 것은 곧 같은 요청이 다시 올 때만 의미가 있으며, 응답을 나눠 보내도 부른 쪽의 마감은 늘지 않습니다.')

# ---------------------------------------------------------------- 6 빈칸
b.fill('남은 시간을 요청 헤더로 붙이기',
       '재고 서비스를 부를 때 남은 마감 1200ms 를 `X-Deadline-Ms` 헤더로 보내고, 1.2초 안에 답이 없으면 멈추려 합니다. 빈칸을 채우세요.',
       '하나는 요청 헤더를 붙이는 옵션, 하나는 전체 시간 한도를 정하는 옵션입니다.',
       'curl -s {0} 1.2 {1} "X-Deadline-Ms: 1200" http://127.0.0.1:9380/stock', ['-m', '-H', '-d', '-o'], [0, 1],
       '`-m 초` (`--max-time`)는 연결부터 응답까지 전체 시간 한도이고 소수 초도 받습니다. `-H "이름: 값"` 은 요청 헤더를 붙입니다. `-d` 는 요청 본문을 보내고(POST 가 됩니다), `-o` 는 응답을 파일로 저장합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 한도 확인이 안 되면(n 이 비었음) 알림만 남기고 통과시킨다. 권한 확인은 1초까지만 기다리고, 0(허용)과 1(거절)이 아닌 결과는 확인하지 못한 것이니 막는다
```edit /srv/lab/g1/gate.sh
 u=$1; c=$2
-# 1) 한도 확인: 사용자마다 1분에 100번
 n=$($R incr rl:$u 2>/dev/null)
-if [ -z "$n" ]; then echo 503; exit 1; fi
-[ "$n" = 1 ] && $R expire rl:$u 60 >/dev/null
-if [ "$n" -gt 100 ]; then echo 429; exit 1; fi
-# 2) 권한 확인: 이 사용자가 이 고객 정보를 볼 수 있는가
-$D/authz.sh $u $c
-if [ $? = 1 ]; then echo 403; exit 1; fi
+if [ -n "$n" ]; then
+  [ "$n" = 1 ] && $R expire rl:$u 60 >/dev/null
+  if [ "$n" -gt 100 ]; then echo 429; exit 1; fi
+else
+  echo '한도 확인 불가: 통과시킴' >&2          # fail-open: 잠깐 한도가 없어도 뒤가 버틴다
+fi
+timeout 1 $D/authz.sh $u $c; rc=$?
+if [ $rc = 1 ]; then echo 403; exit 1; fi
+if [ $rc != 0 ]; then echo 503; exit 1; fi      # fail-closed: 확인 못 하면 막는다
 echo 200
```

sh /srv/lab/g1/lab.sh redis down; /srv/lab/g1/gate.sh $(cat /srv/lab/g1/acl); sh /srv/lab/g1/lab.sh redis up
sh /srv/lab/g1/lab.sh authz down; /srv/lab/g1/gate.sh $(cat /srv/lab/g1/acl); sh /srv/lab/g1/lab.sh authz ok

# 통과의 피해(잠깐 한도 없음)가 막힘의 피해(모든 사용자 거절)보다 작으면 열어 두고, 통과의 피해(남의 고객 정보 유출)가 크면 닫는다.
# 열어 둔 동안은 로그·지표로 알리고, 뒤 서버가 이미 한도 근처라면 서버 안의 단순한 지역 한도를 대신 쓴다''',
    2: EX + '''grep -H '^TRIES=' /srv/lab/g2/web.sh /srv/lab/g2/api.sh /srv/lab/g2/dal.sh
echo down > /srv/lab/g2/db.mode; : > /srv/lab/g2/calls.log; /srv/lab/g2/web.sh r1; wc -l < /srv/lab/g2/calls.log > /srv/lab/g2/answer.txt; cat /srv/lab/g2/answer.txt

# 맨 위 계층의 재시도를 없앤다(1번만 부른다)
```edit /srv/lab/g2/web.sh
 # 웹 계층. 사용: web.sh 요청번호   아래 계층이 실패하면 다시 부른다
-TRIES=4
+TRIES=1
 i=0
```

# 가운데 계층도 한 번만 부른다
```edit /srv/lab/g2/api.sh
 # API 계층. 사용: api.sh 요청번호   아래 계층이 실패하면 다시 부른다
-TRIES=4
+TRIES=1
 i=0
```

# DB 에 가장 가까운 층만 재시도하게 3번으로 둔다
```edit /srv/lab/g2/dal.sh
 # 데이터 접근 계층. 사용: dal.sh 요청번호   아래 계층이 실패하면 다시 부른다
-TRIES=2
+TRIES=3
 i=0
```

echo down > /srv/lab/g2/db.mode; : > /srv/lab/g2/calls.log; /srv/lab/g2/web.sh r2; wc -l < /srv/lab/g2/calls.log
echo flaky > /srv/lab/g2/db.mode; /srv/lab/g2/web.sh r3; echo ok > /srv/lab/g2/db.mode

# 3 계층이 3 번씩이면 3 × 3 × 3 = 27 배가 된다. DB 가 잠깐 느려진 순간 부하가 수십 배로 불어나 회복을 막는다.
# 재시도는 한 층에만 두고, 위층은 아래층의 실패를 그대로 전한다''',
    3: '''# 재고를 부르기 직전에, 2000ms 에서 지금까지 쓴 시간을 뺀 남은 마감(left)을 구한다. 그만큼만 기다리고(-m 은 초 단위라 1000 으로 나눈다) 헤더로도 알려 준다
```edit /srv/lab/g3/order.sh
 D=/srv/lab/g3
-start=$(($(date +%s%N)/1000000))                 # 시작 시각(ms)
-sleep $(cat $D/work.sec)                          # 주문 정보 읽기. 날마다 0.3~0.9초
-s=$(curl -s -m 3 "http://127.0.0.1:9380/stock?order=$1") || { echo "재고 확인 실패"; exit 1; }
+start=$(($(date +%s%N)/1000000))
+sleep $(cat $D/work.sec)
+left=$((2000 - ($(date +%s%N)/1000000 - start)))   # 남은 마감(ms)
+if [ $left -le 0 ]; then echo "재고 확인 실패"; exit 1; fi
+sec=$(awk -v l=$left 'BEGIN{printf "%.3f", l / 1000}')
+s=$(curl -s -m $sec -H "X-Deadline-Ms: $left" "http://127.0.0.1:9380/stock?order=$1") || { echo "재고 확인 실패"; exit 1; }
 echo "주문 $1 $s"
```

/srv/lab/g3/order.sh a1; tail -1 /srv/lab/g3/seen.log
echo slow > /srv/lab/g3/stock.mode; s=$(date +%s%N); /srv/lab/g3/order.sh a2; echo $(( ($(date +%s%N) - s) / 1000000 ))ms; echo fast > /srv/lab/g3/stock.mode

# 고정 타임아웃은 앞에서 쓴 시간을 모른다. 남은 마감을 넘기면 각 단계가 '전체 마감' 안에서만 기다리고,
# 받은 쪽도 남은 시간이 자기 처리 시간보다 짧으면 일을 시작하지 않고 바로 포기할 수 있다(gRPC 의 deadline 전파와 같은 생각)''',
    4: '''# 실패율을 보기 전에 요청이 20건 이상인지 먼저 본다
```edit /srv/lab/g4/call.sh
 n=$1; f=$2
-if [ $n -gt 0 ] && [ $((f * 100 / n)) -ge 50 ]; then
+if [ $n -ge 20 ] && [ $((f * 100 / n)) -ge 50 ]; then
   echo "503 브레이커 열림"; exit 1
```

grep -n '^if \\[ \\$n' /srv/lab/g4/call.sh
now=$(date +%s); for i in 1 2 3; do echo "$now fail"; done > /srv/lab/g4/results; /srv/lab/g4/call.sh

# 표본이 작으면 실패율은 우연에 크게 흔들린다. 최소 요청 수를 채운 뒤에만 비율로 판단한다.
# 대가로 요청이 적은 시간대의 장애는 늦게 감지되므로 그 시간대 알림은 따로 건다'''
})

if __name__ == '__main__':
    preview(b)
