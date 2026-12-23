import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 788: 시스템 설계 단원 80 "장애 격리와 회복" 의 실습. 느린 의존 서비스(perl) 앞에서 요청 처리자가 4개뿐인 앱(perl)이 어떻게 통째로 멈추는지 재현하고,
# 호출 타임아웃(셸 스크립트), 요청 종류별 풀 분리(haproxy maxconn), 재시도 횟수 제한, 서킷 브레이커(셸 스크립트)를 직접 적용한 뒤 응답 코드·지연·의존 서비스가 받은 요청 수로 채점한다.
# 비교한 기존 세트(DB 에서 질의): 미들웨어 63(haproxy timeout 종류 구분 객관식, 터미널 없음), 115(재시도 루프 7번: 최대 5번 1초 간격 파일 채점), 645(k8s Job 의 재시도 불필요한 실패),
#   778(캐시 실습: 만료 스탬피드 호출 횟수 측정), 781(큐 실습: 중복 처리), 165·210(셸 timeout 명령 객관식). 기존 어디에도 "느린 의존 서비스가 작은 워커 풀을 고갈시켜 다른 요청을 죽이는 현상",
#   "계층을 지나며 곱해지는 재시도를 의존 서비스가 받은 요청 수로 재는 것", "서킷 브레이커 구현" 은 없다.
#   115:7 은 재시도 루프를 만드는 문제이고, 여기 4번은 의존 서비스 쪽에서 센 요청 수(증폭)와 일시 오류 복구를 함께 채점한다. 63 은 haproxy 타임아웃 이름 구분이고 여기 3번은 maxconn 으로 풀을 나누는 설정을 측정한다.
# 샌드박스: etude-linux (perl, haproxy 2.4, curl, ss 있음. root, dash). 의존 서비스(9100)·앱(9200, 워커 4)·haproxy(8080)를 /srv/lab/lab.sh 로 띄운다.
#   채점은 lab.sh up 으로 환경을 다시 띄운 뒤 curl 로 /report·/health 를 보내 응답 코드와 시간을, /srv/lab/run/dep.hits 로 의존 서비스가 받은 요청 수를 잰다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

FILES = {
    'dep.pl': r'''#!/usr/bin/perl
# 주문 정보 서비스(의존 서비스) 흉내: 127.0.0.1:9100. 수정하지 않는다.
# 상태는 /srv/lab/dep.mode 한 단어로 정한다.
#   fast : 0.1초 뒤 답한다   jitter : 0.1초 뒤 답하되 세 번에 한 번은 0.5초   slow : 거의 답하지 않는다(15분)
#   down : 바로 503 을 돌려준다                     flaky : 요청 번호(id)마다 처음 한 번만 503, 그다음부터 정상
use strict; use IO::Socket::INET; use Time::HiRes qw(sleep); use POSIX ();
$SIG{CHLD} = 'IGNORE'; $SIG{PIPE} = 'IGNORE';
my $srv = IO::Socket::INET->new(Listen => 128, LocalAddr => '127.0.0.1', LocalPort => 9100, ReuseAddr => 1, Proto => 'tcp') or die "listen: $!";
my ($n, %seen) = (0);
while (my $c = $srv->accept) {
  $n++;
  my $line = <$c>; my ($id) = ($line // '') =~ m{id=(\w+)}; $id //= 'none';
  my $mode = 'fast';
  if (open my $f, '<', '/srv/lab/dep.mode') { my $m = <$f>; if (defined $m) { chomp $m; $mode = $m if length $m } }
  my $first = !$seen{$id}++;
  if (open my $h, '>>', '/srv/lab/run/dep.hits') { print $h "$id $mode\n"; close $h }
  my $pid = fork;
  next if $pid;
  my ($code, $delay) = (200, $mode eq 'jitter' ? ($n % 3 ? 0.1 : 0.5) : 0.1);
  if ($mode eq 'slow') { $delay = 900 }
  elsif ($mode eq 'down') { ($code, $delay) = (503, 0) }
  elsif ($mode eq 'flaky') { ($code, $delay) = $first ? (503, 0) : (200, 0.1) }
  while (my $l = <$c>) { last if $l =~ /^\r?\n$/ }
  sleep $delay;
  my $body = $code == 200 ? "order-data id=$id\n" : "unavailable\n";
  print $c "HTTP/1.0 $code X\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
  POSIX::_exit(0);
}
''',
    'app.pl': r'''#!/usr/bin/perl
# 작은 웹 앱 흉내: 127.0.0.1:9200, 요청 처리자(워커) 4개가 한 번에 한 요청씩 처리한다. 수정하지 않는다.
#   /health          -> 바로 "ok"
#   /report?id=번호  -> /srv/lab/call_dep.sh 번호 를 실행해 그 출력을 돌려준다(성공하면 200, 실패하면 503)
use strict; use IO::Socket::INET; use POSIX ();
$SIG{PIPE} = 'IGNORE';
my $srv = IO::Socket::INET->new(Listen => 128, LocalAddr => '127.0.0.1', LocalPort => 9200, ReuseAddr => 1, Proto => 'tcp') or die "listen: $!";
for (1 .. 4) {
  next if fork;
  while (my $c = $srv->accept) {
    my $line = <$c> // ''; while (my $l = <$c>) { last if $l =~ /^\r?\n$/ }
    my ($path, $id) = $line =~ m{^GET (/\w+)(?:\?id=(\w+))?};
    my ($code, $body) = (404, "not found\n");
    if (($path // '') eq '/health') { ($code, $body) = (200, "ok\n") }
    elsif (($path // '') eq '/report' && defined $id) {
      my $out = `sh /srv/lab/call_dep.sh '$id' 2>/dev/null`;
      ($code, $body) = $? == 0 ? (200, $out) : (503, "dependency failed\n");
    }
    print $c "HTTP/1.0 $code X\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
    close $c;
  }
  POSIX::_exit(0);
}
wait while 1;
''',
    'lab.sh': r'''#!/bin/sh
# 실습 환경 관리. 수정하지 않는다.
#   sh /srv/lab/lab.sh up          의존 서비스·앱·앞단(haproxy)을 처음부터 다시 띄운다 (haproxy.cfg 를 고친 뒤에도 이것으로 반영)
#   sh /srv/lab/lab.sh mode 상태   의존 서비스의 상태를 바꾼다: fast | jitter | slow | down | flaky
#   sh /srv/lab/lab.sh hits        의존 서비스가 지금까지 받은 요청 수
cd /srv/lab || exit 1
case "$1" in
  up)
    pkill -f '^curl .*127.0.0.1:8080/' 2>/dev/null
    for n in dep app haproxy; do
      [ -f run/$n.pid ] && { kill -s KILL -- "-$(cat run/$n.pid)" 2>/dev/null; kill -s KILL "$(cat run/$n.pid)" 2>/dev/null; }
    done
    pkill -9 -f '^perl /srv/lab/(dep|app).pl' 2>/dev/null; pkill -9 -f '^haproxy -f /srv/lab/haproxy.cfg' 2>/dev/null; pkill -9 -f '^sh /srv/lab/call_dep.sh' 2>/dev/null
    mkdir -p run; rm -rf state; mkdir -p state; : > run/dep.hits
    [ -f dep.mode ] || echo fast > dep.mode
    setsid sh -c 'echo $$ > /srv/lab/run/dep.pid; exec perl /srv/lab/dep.pl' </dev/null >run/dep.log 2>&1 &
    setsid sh -c 'echo $$ > /srv/lab/run/app.pid; exec perl /srv/lab/app.pl' </dev/null >run/app.log 2>&1 &
    i=0; while [ $i -lt 50 ]; do
      ss -ltn | grep -q ':9100 ' && ss -ltn | grep -q ':9200 ' && break; sleep 0.1; i=$((i+1))
    done
    setsid sh -c 'echo $$ > /srv/lab/run/haproxy.pid; exec haproxy -f /srv/lab/haproxy.cfg' </dev/null >run/haproxy.log 2>&1 &
    i=0; while [ $i -lt 50 ]; do ss -ltn | grep -q ':8080 ' && break; sleep 0.1; i=$((i+1)); done
    ss -ltn | grep -q ':8080 ' || { echo "haproxy 가 뜨지 않았습니다: /srv/lab/run/haproxy.log 를 보세요" >&2; exit 1; }
    ;;
  mode) echo "$2" > dep.mode ;;
  hits) wc -l < run/dep.hits ;;
  *) echo "사용법: sh /srv/lab/lab.sh up | mode fast|jitter|slow|down|flaky | hits" >&2; exit 2 ;;
esac
''',
    'load.sh': r'''#!/bin/sh
# 부하 실험: /report 4개를 보내 놓고(의존 서비스가 멈추면 응답이 오지 않는다) /health 를 6번 부른다.
# /report 4개는 최대 2분까지 기다리도록 백그라운드에 남는다. 수정하지 않는다.
pkill -f '^curl .*127.0.0.1:8080/report' 2>/dev/null
i=1
while [ $i -le 4 ]; do
  curl -s -o /dev/null --max-time 120 "http://127.0.0.1:8080/report?id=load$i" >/dev/null 2>&1 </dev/null &
  i=$((i+1))
done
sleep 0.3
ok=0; fail=0; i=1
while [ $i -le 6 ]; do
  r=$(curl -s -o /dev/null -w '%{http_code} %{time_total}s' --max-time 2 http://127.0.0.1:8080/health)
  echo "health $i: $r"
  case "$r" in 200*) ok=$((ok+1));; *) fail=$((fail+1));; esac
  i=$((i+1))
done
echo "health 성공 $ok, 실패 $fail"
''',
    'haproxy.cfg': r'''global
    maxconn 200

defaults
    mode http
    timeout connect 1s
    timeout client  30s
    timeout server  30s
    timeout queue   30s

frontend web
    bind 127.0.0.1:8080
    default_backend app

backend app
    server a1 127.0.0.1:9200
''',
}
CALL_ORIG = r'''#!/bin/sh
# /report 가 의존 서비스(주문 정보 서비스, 127.0.0.1:9100)를 부르는 스크립트. 인자: 요청 번호
curl -sf "http://127.0.0.1:9100/data?id=$1"
'''
CALL_RETRY = r'''#!/bin/sh
# /report 가 의존 서비스(주문 정보 서비스, 127.0.0.1:9100)를 부르는 스크립트. 인자: 요청 번호
# 실패하면 바로 다시 시도한다(최대 5번). 한 번에 최대 1초까지 기다린다.
n=0
while [ $n -lt 5 ]; do
  curl -sf --max-time 1 "http://127.0.0.1:9100/data?id=$1" && exit 0
  n=$((n+1))
done
exit 1
'''
CALL_BREAKER = r'''#!/bin/sh
# /report 가 의존 서비스(주문 정보 서비스, 127.0.0.1:9100)를 부르는 스크립트. 인자: 요청 번호
# 한 번에 최대 0.5초까지 기다린다.
curl -sf --max-time 0.5 "http://127.0.0.1:9100/data?id=$1"
'''
MD5 = lambda s: hashlib.md5(s.encode()).hexdigest()

KILL_OLD = ("for n in dep app haproxy; do [ -f /srv/lab/run/$n.pid ] && { kill -s KILL -- \"-$(cat /srv/lab/run/$n.pid)\" 2>/dev/null; kill -s KILL \"$(cat /srv/lab/run/$n.pid)\" 2>/dev/null; }; done; "
            "pkill -f '^curl .*127.0.0.1:8080/' 2>/dev/null; pkill -9 -f '^sh /srv/lab/call_dep.sh' 2>/dev/null; pkill -9 -f '^perl /srv/lab/(dep|app).pl' 2>/dev/null; pkill -9 -f '^haproxy -f /srv/lab/haproxy.cfg' 2>/dev/null; ")


def base(call, mode, cfg=None):
    """실습 환경 파일을 쓰고 의존 서비스 상태(mode)로 띄운다."""
    fl = dict(FILES)
    if cfg is not None:
        fl['haproxy.cfg'] = cfg
    s = KILL_OLD + "rm -rf /srv/lab /tmp/stuck.txt; mkdir -p /srv/lab/run /srv/lab/state; "
    for name, text in fl.items():
        s += put('/srv/lab/' + name, text) + "; "
    s += put('/srv/lab/call_dep.sh', call) + "; echo " + mode + " > /srv/lab/dep.mode; sh /srv/lab/lab.sh up"
    return s


# ---- 채점 공통
G_HEAD = ("L=/srv/lab; trap 'pkill -f \"^curl .*127.0.0.1:8080/\" 2>/dev/null; rm -f $L/.g*' EXIT; "
          # rep ID 최대초: /report 를 백그라운드로 보내 "코드 시간" 한 줄을 .gr_ID 에 남긴다
          "rep() { curl -s -o $L/.gb_$1 -w '%{http_code} %{time_total}\\n' --max-time $2 \"http://127.0.0.1:8080/report?id=$1\" > $L/.gr_$1 2>/dev/null </dev/null & }; "
          # one ID: 한 요청을 끝까지 기다려 "코드 시간" 을 출력
          "one() { curl -s -o /dev/null -w '%{http_code} %{time_total}' --max-time 5 \"http://127.0.0.1:8080/report?id=$1\" 2>/dev/null </dev/null; }; "
          "hp() { curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' --max-time $1 http://127.0.0.1:8080/health 2>/dev/null </dev/null; }; "
          # waitfiles 개수 최대(0.1초 단위): .gr_ 파일에 결과 줄이 개수만큼 모일 때까지
          "waitfiles() { i=0; while [ $i -lt $2 ]; do [ \"$(cat $L/.gr_* 2>/dev/null | wc -l)\" -ge $1 ] && break; sleep 0.1; i=$((i+1)); done; }; "
          "up() { echo $1 > $L/dep.mode; sh $L/lab.sh up; }; "
          "hits() { wc -l < $L/run/dep.hits | tr -d ' '; }; ")
def GH(mode):
    """채점 머리말: 끝날 때 의존 서비스 상태를 원래대로(mode) 돌리고 환경을 다시 띄운다."""
    return G_HEAD.replace("rm -f $L/.g*'", "rm -f $L/.g*; echo " + mode + " > $L/dep.mode; sh $L/lab.sh up >/dev/null 2>&1'")


# 의존 서비스가 멈춘 채로 /report 4개를 보내 놓고 /health 를 최대 6번 부른다(처음 실패에서 멈춘다). 인자: 헬스 최대 대기초
G_EXP = ("exp_slow() { up slow; i=1; while [ $i -le 4 ]; do rep s$i 6; i=$((i+1)); done; sleep 0.3; : > $L/.gh; i=1; "
         "while [ $i -le 6 ]; do r=$(hp $1); echo \"$r\" >> $L/.gh; case \"$r\" in 200*) ;; *) break;; esac; i=$((i+1)); done; }; ")
# 파일의 모든 줄이 \"200 시간<=한도\" 인지 (줄 수 N)
G_ALL200 = "all200() { awk -v lim=$2 -v n=$3 '$1!=200 || $2>lim {bad=1} END{exit !(NR==n && !bad)}' $1; }; "


def untouched(files_md5, what):
    c = ' && '.join(f"[ \"$(md5sum < /srv/lab/{f} | cut -d' ' -f1)\" = {m} ]" for f, m in files_md5)
    return chk(what, c)


def md5s(*names, call=None, cfg=None):
    fl = dict(FILES)
    if cfg is not None:
        fl['haproxy.cfg'] = cfg
    out = [(n, MD5(fl[n])) for n in names]
    return out


b = SetBuilder(788, '장애 격리 실습: 의존 서비스가 느려지면 멀쩡한 요청까지 멈추는 앱, 타임아웃·풀 분리·재시도 제한·서킷 브레이커',
               '요청 처리자가 4개뿐인 작은 웹 앱이 느린 주문 정보 서비스를 부르는 상황을 실제로 띄웁니다. 의존 서비스가 멈추면 /report 가 처리자를 모두 붙들어 서로 상관없는 /health 까지 응답하지 못하는 현상을 확인하고, '
               '호출 타임아웃, 요청 종류별로 처리자를 나누는 풀 분리, 재시도 횟수 제한, 서킷 브레이커를 직접 적용합니다. 정답은 설계 그림이 아니라 응답 코드와 지연, 의존 서비스가 받은 요청 수 같은 측정값입니다.',
               'linux', '시스템 설계', 80, 851, '🧯',
               [{"title": "Azure Architecture Center: Bulkhead 패턴", "url": "https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead"},
                {"title": "HAProxy 2.4 설정 문서", "url": "https://docs.haproxy.org/2.4/configuration.html"}], 788)

LAB_INTRO = ("`/srv/lab/` 에 작은 서비스가 떠 있습니다. 앞단 haproxy(포트 8080)가 앱(포트 9200)으로 요청을 보내고, 앱은 **요청 처리자(워커) 4개**가 한 번에 한 요청씩 처리합니다. "
             "`/health` 는 바로 `ok` 를 돌려주고, `/report?id=번호` 는 `call_dep.sh` 를 실행해 주문 정보 서비스(포트 9100)를 부른 결과를 돌려줍니다(실패하면 503). "
             "주문 정보 서비스의 상태는 `sh /srv/lab/lab.sh mode 상태`(fast, jitter, slow, down, flaky)로 바꾸고, 환경을 처음부터 다시 띄우려면 `sh /srv/lab/lab.sh up`, 의존 서비스가 받은 요청 수는 `sh /srv/lab/lab.sh hits` 로 봅니다.")

# ---------------------------------------------------------------- 1 재현
b.nt('앱은 떠 있는데 /health 에 응답이 오지 않는다',
     LAB_INTRO + "\n\n지금 주문 정보 서비스는 요청을 받고도 거의 답하지 않는 상태(slow)입니다. `sh /srv/lab/load.sh` 를 실행하면 `/report` 4개를 보내 두고(2분까지 기다리도록 백그라운드에 남습니다) `/health` 를 6번 부릅니다. 실행해서 결과를 확인하세요.\n\n"
     "그 상태(load.sh 가 남긴 `/report` 요청들)를 그대로 둔 채, 앱 쪽에서 의존 서비스(포트 **9100**)로 열어 놓고 응답을 기다리고 있는 연결이 몇 개인지 세어 `/tmp/stuck.txt` 에 숫자만 적으세요. 상대가 받은 쪽이 아니라 앱이 연 쪽의 연결만 셉니다.",
     '연결 목록(`ss`)에는 같은 연결이 양쪽 끝으로 한 번씩 보입니다. 목적지 포트가 9100 인 것이 앱 쪽에서 연 연결입니다.',
     "sh /srv/lab/load.sh      # health 6번이 모두 시간 초과(000)\n"
     "ss -tn dport = :9100 | tail -n +2 | wc -l > /tmp/stuck.txt\n"
     "cat /tmp/stuck.txt       # 4\n\n"
     "# 요청 처리자 4개가 모두 의존 서비스의 응답을 기다리는 중이라, 의존 서비스와 상관없는 /health 도 처리자를 얻지 못해 줄을 선 채로 기다립니다.",
     base(CALL_ORIG, 'slow'),
     [chk('/report 가 남아 있는 지금 /health 가 1초 안에 응답하지 못한다',
          "hp() { curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' --max-time $1 http://127.0.0.1:8080/health 2>/dev/null </dev/null; }; r=$(hp 1); case \"$r\" in 200*) exit 1;; esac; exit 0"),
      chk('/tmp/stuck.txt 의 숫자가 지금 앱이 의존 서비스로 열어 둔 연결 수와 같다',
          "n=$(ss -tn dport = :9100 | tail -n +2 | wc -l | tr -d ' '); [ \"$n\" -ge 1 ] && [ \"$(tr -d ' \\n' < /tmp/stuck.txt 2>/dev/null)\" = \"$n\" ]")])

# ---------------------------------------------------------------- 2 타임아웃
CALL_T2_SOL = None
b.nt('의존 서비스가 멈추면 /report 가 끝없이 붙들려 있다',
     LAB_INTRO + "\n\n주문 정보 서비스는 정상일 때 보통 0.1초, 가끔 0.5초 안팎에 답합니다. 사용자 쪽 마감 때문에 `/report` 는 의존 서비스가 멈춰도 **늦어도 2.5초 안에 503 으로 응답**해야 하고, 그동안 `/health` 도 계속 2.5초 안에 성공해야 합니다. "
     "정상일 때의 `/report` 는 평소처럼 성공해야 합니다.\n\n"
     "`/srv/lab/call_dep.sh` 만 고치세요(`app.pl`, `dep.pl`, `lab.sh`, `haproxy.cfg` 는 그대로 둡니다). 시험은 `sh /srv/lab/lab.sh up` 으로 막힌 처리자를 풀고 `sh /srv/lab/load.sh` 로 할 수 있습니다.",
     '지금은 응답이 올 때까지 무한정 기다립니다. 얼마까지 기다릴지를 사용자 마감과 평소 응답 시간 사이에서 정하고, 연결을 맺는 데 걸리는 시간과 응답을 기다리는 시간이 같은지도 생각해 보세요.',
     "cat > /srv/lab/call_dep.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "curl -sf --max-time 1 \"http://127.0.0.1:9100/data?id=$1\"\n"
     "EOF\n"
     "sh /srv/lab/lab.sh up && sh /srv/lab/load.sh     # health 가 모두 200, 1초 안팎\n\n"
     "# 의존 서비스가 멈춰도 1초 뒤 curl 이 포기해 처리자가 풀립니다. 0.5초보다 크고 2초보다 작은 값이면 맞습니다(`timeout 1 curl ...` 도 같은 효과).\n"
     "# 연결 시간만 제한하는 --connect-timeout 은 소용없습니다. 연결은 바로 맺히고 응답이 안 오는 것이 문제이기 때문입니다.",
     base(CALL_ORIG, 'slow'),
     [untouched(md5s('app.pl', 'dep.pl', 'lab.sh', 'load.sh', 'haproxy.cfg'), '앱·의존 서비스·앞단 설정은 그대로다 (call_dep.sh 만 고친다)'),
      chk('의존 서비스가 멈춘 동안 /report 4개가 모두 2.5초 안에 503 으로 끝난다',
          GH('slow') + G_EXP + "exp_slow 3; waitfiles 4 8; [ \"$(cat $L/.gr_* | wc -l)\" = 4 ] && ! awk '$1!=503 || $2>2.5 {bad=1} END{exit !bad}' $L/.gr_*"),
      chk('그동안 /health 6번이 모두 2.5초 안에 성공한다',
          GH('slow') + G_EXP + G_ALL200 + "exp_slow 3; all200 $L/.gh 2.5 6"),
      chk('의존 서비스가 정상일 때는(가끔 0.5초 걸리는 응답 포함) /report 가 모두 성공한다',
          GH('slow') + G_ALL200 + "up jitter; i=1; while [ $i -le 4 ]; do rep f$i 4; i=$((i+1)); done; waitfiles 4 40; cat $L/.gr_* > $L/.gall; all200 $L/.gall 2 4 && [ \"$(hits)\" -ge 4 ]")])

# ---------------------------------------------------------------- 3 풀 분리
CFG_ORIG = FILES['haproxy.cfg']
b.nt('/report 요청이 몰려 의존 서비스가 멈추면 /health 까지 같이 멈춘다',
     LAB_INTRO + "\n\n지금 `call_dep.sh` 에는 타임아웃이 없고(이 문제에서는 그대로 둡니다) 의존 서비스는 멈춰 있습니다. 앱의 처리자 4개를 `/report` 가 모두 차지하지 못하도록 **앞단 haproxy 설정만 고쳐서** 처리자를 나누세요. "
     "조건: 앱을 거치지 않고 앞단이 직접 응답하는 방식은 안 되고, `/report` 가 동시에 쓸 수 있는 처리자는 **2개까지**이고, 자리가 없어 기다리게 된 `/report` 는 **2초 안에 503 으로 거절**됩니다. 그 결과 의존 서비스가 멈춘 동안에도 `/health` 는 1초 안에 계속 성공해야 합니다. "
     "의존 서비스가 정상일 때는 `/report` 2개를 동시에 보내도 둘 다 성공해야 합니다.\n\n"
     "`/srv/lab/haproxy.cfg` 만 고칩니다(`call_dep.sh`, `app.pl`, `dep.pl`, `lab.sh` 는 그대로). 반영은 `sh /srv/lab/lab.sh up`, 시험은 `sh /srv/lab/load.sh` 로 할 수 있습니다.",
     '요청 경로로 /report 와 나머지를 나눠 보내고, /report 쪽 서버에는 동시에 처리할 수 있는 연결 수 상한과 기다릴 수 있는 시간 상한을 두면 됩니다.',
     "cat > /srv/lab/haproxy.cfg <<'EOF'\n"
     "global\n    maxconn 200\n\n"
     "defaults\n    mode http\n    timeout connect 1s\n    timeout client  30s\n    timeout server  30s\n    timeout queue   30s\n\n"
     "frontend web\n    bind 127.0.0.1:8080\n    acl is_report path_beg /report\n    use_backend report if is_report\n    default_backend app\n\n"
     "backend app\n    server a1 127.0.0.1:9200\n\n"
     "backend report\n    timeout queue 1s\n    server a1 127.0.0.1:9200 maxconn 2\n"
     "EOF\n"
     "sh /srv/lab/lab.sh up && sh /srv/lab/load.sh     # health 6번 성공\n\n"
     "# /report 는 최대 2개만 앱에 닿고 나머지는 1초 기다리다 503 으로 거절됩니다. 앱 처리자 4개 중 2개는 /report 가 건드릴 수 없어 /health 가 바로 처리됩니다(벌크헤드).",
     base(CALL_ORIG, 'slow'),
     [untouched(md5s('app.pl', 'dep.pl', 'lab.sh', 'load.sh') + [('call_dep.sh', MD5(CALL_ORIG))], 'haproxy.cfg 말고는 처음 그대로다'),
      chk('의존 서비스가 멈춘 동안 /health 6번이 모두 1초 안에 성공한다',
          GH('slow') + G_EXP + G_ALL200 + "exp_slow 1.5; all200 $L/.gh 1 6"),
      chk('/report 4개 중 자리를 얻지 못한 요청이 2.5초 안에 503 으로 거절된다 (처리자를 붙드는 것은 2개까지)',
          GH('slow') + G_EXP + "exp_slow 1.5; waitfiles 2 30; sleep 0.3; [ \"$(cat $L/.gr_* | awk '$1==503 && $2<=2.5' | wc -l)\" -ge 2 ]"),
      chk('의존 서비스가 정상이면 /report 2개를 동시에 보내도 모두 성공한다',
          GH('slow') + G_ALL200 + "up fast; rep f1 4; rep f2 4; waitfiles 2 40; cat $L/.gr_* > $L/.gall; all200 $L/.gall 2 2 && [ \"$(hits)\" = 2 ] && [ \"$(cat $L/.gb_f1)\" = 'order-data id=f1' ] && [ \"$(cat $L/.gb_f2)\" = 'order-data id=f2' ]"),
      chk('/health 는 앱이 직접 처리한다 (앱이 멈추면 성공하지 못한다)',
          GH('slow') + "hp() { curl -s -o /dev/null -w '%{http_code}' --max-time 1 http://127.0.0.1:8080/health 2>/dev/null </dev/null; }; up fast; r=$(hp); [ \"$r\" = 200 ] || exit 1; kill -s KILL -- \"-$(cat $L/run/app.pid)\" 2>/dev/null; sleep 0.3; r=$(hp); [ \"$r\" != 200 ]")])

# ---------------------------------------------------------------- 4 재시도 증폭
b.nt('의존 서비스가 오류를 돌려주는 동안 앱이 보내는 요청이 몇 배로 늘어난다',
     LAB_INTRO + "\n\n이번 `call_dep.sh` 는 실패하면 바로 다시 시도하는 재시도(최대 5번)를 합니다. 의존 서비스가 오류(503)만 돌려주는 상태(down)에서 `/report` 10개를 보내면 의존 서비스는 몇 개의 요청을 받을까요? "
     "`sh /srv/lab/lab.sh mode down; sh /srv/lab/lab.sh up` 후 `/report` 를 보내고 `sh /srv/lab/lab.sh hits` 로 확인해 보세요.\n\n"
     "고칠 조건: 의존 서비스가 계속 오류일 때 `/report` 10개가 의존 서비스에 보내는 요청은 **10개 이상 20개 이하**여야 합니다(요청 하나당 처음 시도 1번과 재시도 최대 1번). 재시도 사이에 쉬려면 1초 안쪽으로 쉽니다. "
     "한편 요청마다 **처음 한 번만 오류**를 내고 다음부터 정상인 상태(flaky)에서는 재시도로 살아나 `/report` 10개가 모두 성공해야 합니다. `call_dep.sh` 만 고칩니다(나머지는 그대로).",
     '재시도 횟수를 줄이는 것만으로는 한 번의 일시 오류를 살릴 수 없습니다. 몇 번까지가 증폭을 허용 범위에 묶으면서 일시 오류를 살릴 수 있는지 계산해 보세요.',
     "cat > /srv/lab/call_dep.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "n=0\n"
     "while [ $n -lt 2 ]; do\n"
     "  curl -sf --max-time 1 \"http://127.0.0.1:9100/data?id=$1\" && exit 0\n"
     "  n=$((n+1)); sleep 0.2\n"
     "done\n"
     "exit 1\n"
     "EOF\n"
     "sh /srv/lab/lab.sh mode down; sh /srv/lab/lab.sh up\n"
     "i=1; while [ $i -le 10 ]; do curl -s -o /dev/null \"http://127.0.0.1:8080/report?id=r$i\" & i=$((i+1)); done; wait; sh /srv/lab/lab.sh hits     # 20\n\n"
     "# 시도 5번이면 오류인 의존 서비스는 10 × 5 = 50개를 받았습니다. 시도를 2번(재시도 1번)으로 줄이면 20개가 상한이 되고, 일시 오류(처음 한 번만 실패)는 재시도 1번으로 살아납니다. 사이에 짧게 쉬면 같은 순간에 다시 몰리는 것도 줄입니다.",
     base(CALL_RETRY, 'down'),
     [untouched(md5s('app.pl', 'dep.pl', 'lab.sh', 'load.sh', 'haproxy.cfg'), '앱·의존 서비스·앞단 설정은 그대로다 (call_dep.sh 만 고친다)'),
      chk('의존 서비스가 계속 오류일 때 /report 10개가 의존 서비스에 보내는 요청이 10개 이상 20개 이하다',
          GH('down') + "up down; tk=$(date +%s%N | cut -c1-13); i=1; while [ $i -le 10 ]; do rep d${tk}_$i 8; i=$((i+1)); done; waitfiles 10 60; h=$(hits); "
          "[ \"$(cat $L/.gr_* | wc -l)\" = 10 ] && ! awk '$1!=503 {bad=1} END{exit !bad}' $L/.gr_* && [ \"$h\" -ge 10 ] && [ \"$h\" -le 20 ]"),
      chk('요청마다 처음 한 번만 오류가 나면 재시도로 살아나 /report 10개가 모두 성공한다',
          GH('down') + G_ALL200 + "up flaky; tk=$(date +%s%N | cut -c1-13); i=1; while [ $i -le 10 ]; do rep k${tk}_$i 8; i=$((i+1)); done; waitfiles 10 60; cat $L/.gr_* > $L/.gall; all200 $L/.gall 6 10 && [ \"$(hits)\" = 20 ] && i=1 && while [ $i -le 10 ]; do [ \"$(cat $L/.gb_k${tk}_$i)\" = \"order-data id=k${tk}_$i\" ] || exit 1; i=$((i+1)); done")])

# ---------------------------------------------------------------- 5 서킷 브레이커
b.nt('의존 서비스가 멈춰 있는 내내 모든 /report 가 매번 기다렸다가 실패한다',
     LAB_INTRO + "\n\n이번 `call_dep.sh` 는 의존 서비스를 최대 0.5초만 기다리고 실패시킵니다. 의존 서비스가 멈추면 `/report` 마다 0.5초씩 낭비하고, 멈춘 서비스에도 요청을 계속 보냅니다. 간단한 서킷 브레이커를 `call_dep.sh` 에 넣으세요(상태는 `/srv/lab/state/` 폴더 아래에만 둡니다. 채점이 시작될 때 이 폴더 안을 모두 비웁니다).\n\n"
     "- **의존 서비스 호출이 연속 3번 실패**(시간 초과든 오류 응답이든)하면 **열림** 상태가 됩니다. 열림 동안(**2초**)에는 의존 서비스를 부르지 않고 `/report` 를 즉시 실패(503)시킵니다.\n"
     "- 2초가 지난 뒤 처음 들어온 요청은 의존 서비스를 한 번 시험 삼아 부르고, 성공하면 다시 정상 상태로 돌아옵니다. 실패하면 다시 열립니다.\n"
     "- 성공이 사이에 끼면 연속 실패 횟수는 처음부터 다시 셉니다. 의존 서비스가 정상일 때 `/report` 는 모두 성공해야 합니다.\n\n"
     "(`app.pl`, `dep.pl`, `lab.sh`, `haproxy.cfg` 는 그대로 둡니다. 시험은 `sh /srv/lab/lab.sh up` 후 `sh /srv/lab/lab.sh mode slow` 와 `mode fast` 를 바꿔 가며 `curl` 로 `/report?id=1` 을 부르고 `lab.sh hits` 로 의존 서비스가 받은 요청 수를 보면 됩니다.)",
     '연속 실패 횟수와 열린 시각을 파일 하나씩에 남기고, 요청이 들어올 때마다 열림 시각부터 얼마나 지났는지 확인하면 됩니다. 시각은 초 단위(`date +%s`)여도 충분합니다.',
     "cat > /srv/lab/call_dep.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "S=/srv/lab/state\n"
     "now=$(date +%s)\n"
     "if [ -f $S/open ] && [ $((now - $(cat $S/open))) -lt 2 ]; then exit 1; fi\n"
     "if curl -sf --max-time 0.5 \"http://127.0.0.1:9100/data?id=$1\"; then rm -f $S/fails $S/open; exit 0; fi\n"
     "echo x >> $S/fails\n"
     "if [ \"$(wc -l < $S/fails)\" -ge 3 ]; then date +%s > $S/open; rm -f $S/fails; fi\n"
     "exit 1\n"
     "EOF\n"
     "sh /srv/lab/lab.sh up\n"
     "for i in 1 2 3 4 5; do curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' \"http://127.0.0.1:8080/report?id=$i\"; done   # 처음 3번은 0.5초, 뒤는 바로 503\n"
     "sh /srv/lab/lab.sh hits    # 3\n\n"
     "# 열림 동안은 curl 을 부르지 않아 의존 서비스는 더 이상 요청을 받지 않고 /report 도 즉시 실패합니다. 2초 뒤 첫 요청이 시험 호출이 되어, 성공하면 상태 파일을 지워 정상으로 돌아갑니다. 성공 때 실패 횟수를 지우므로 연속 실패만 셉니다.",
     base(CALL_BREAKER, 'slow'),
     [untouched(md5s('app.pl', 'dep.pl', 'lab.sh', 'load.sh', 'haproxy.cfg'), '앱·의존 서비스·앞단 설정은 그대로다 (call_dep.sh 만 고친다)'),
      chk('연속 3번 실패한 뒤에는 의존 서비스를 부르지 않고 즉시 실패하고, 2초가 지나 서비스가 살아나면 다시 성공한다',
          GH('slow') + "up slow; k=1; while [ $k -le 3 ]; do r=$(one a$k); case \"$r\" in 503*) ;; *) exit 1;; esac; k=$((k+1)); done; [ \"$(hits)\" = 3 ] || exit 1; "
          "k=4; while [ $k -le 6 ]; do r=$(one a$k); echo \"$r\" | awk '$1==503 && $2<0.4 {ok=1} END{exit !ok}' || exit 1; k=$((k+1)); done; [ \"$(hits)\" = 3 ] || exit 1; "
          "echo fast > $L/dep.mode; sleep 2.5; r=$(one c1); case \"$r\" in 200*) ;; *) exit 1;; esac; r=$(one c2); case \"$r\" in 200*) ;; *) exit 1;; esac; [ \"$(hits)\" = 5 ]"),
      chk('중간에 성공이 끼면 연속 실패 횟수가 이어지지 않아 열리지 않는다',
          GH('slow') + "up slow; one e1 >/dev/null; one e2 >/dev/null; echo fast > $L/dep.mode; r=$(one e3); case \"$r\" in 200*) ;; *) exit 1;; esac; echo slow > $L/dep.mode; one e4 >/dev/null; one e5 >/dev/null; "
          "one e6 >/dev/null; [ \"$(hits)\" = 6 ]"),
      chk('의존 서비스가 오류(503)를 돌려줄 때도 연속 3번 실패하면 열린다',
          GH('slow') + "up down; k=1; while [ $k -le 3 ]; do r=$(one g$k); case \"$r\" in 503*) ;; *) exit 1;; esac; k=$((k+1)); done; [ \"$(hits)\" = 3 ] || exit 1; "
          "r=$(one g4); echo \"$r\" | awk '$1==503 && $2<0.4 {ok=1} END{exit !ok}' || exit 1; [ \"$(hits)\" = 3 ]"),
      chk('의존 서비스가 정상이면 /report 4개를 동시에 보내도 모두 성공한다',
          GH('slow') + G_ALL200 + "up fast; i=1; while [ $i -le 4 ]; do rep f$i 4; i=$((i+1)); done; waitfiles 4 40; cat $L/.gr_* > $L/.gall; all200 $L/.gall 2 4")])

# ---------------------------------------------------------------- 6 객관식
b.choice('앞단 haproxy 의 서버 응답 대기를 1초로 줄였는데도 /health 가 늦다',
         "/report 가 멈춘 의존 서비스 때문에 앱의 처리자 4개를 모두 붙들어 /health 가 응답하지 못합니다. 담당자가 앞단 haproxy 의 `timeout server` 를 30초에서 **1초**로 줄였더니 /report 와 /health 모두 1초 뒤 504 를 받기는 하는데, "
         "/health 는 여전히 성공하지 못합니다. 앱의 `call_dep.sh` 는 응답을 기다리는 시간이 정해져 있지 않습니다. 왜 이런 일이 생길까요?",
         '앞단이 요청을 포기하는 것과, 앱의 처리자가 일을 멈추는 것이 같은 일인지 생각해 보세요.',
         ['앞단이 연결을 끊어도 앱의 처리자는 의존 서비스의 응답을 여전히 계속 기다리고 있어서',
          '1초는 너무 짧아서 haproxy 가 정상 요청까지 모두 오류로 처리하고 있어서',
          'timeout server 는 앱이 아니라 사용자 쪽 연결에만 적용되는 설정이라서',
          'haproxy 가 504 받은 요청을 자동으로 앱에 다시 보내 처리자를 더 쓰고 있어서'], 0,
         "앞단의 timeout server 는 앞단이 기다리다 포기하는 시간일 뿐, 앱의 처리자 안에서 의존 서비스를 기다리는 호출을 끊지 않습니다. 사용자는 1초 만에 오류를 받지만 처리자 4개는 의존 서비스의 응답을 계속 붙들고 있어 /health 도 줄 서서 기다립니다(실습에서 측정한 현상). 타임아웃은 의존 서비스를 부르는 쪽에서 걸어야 처리자가 풀립니다.\n\n"
         "- 1초가 너무 짧다는 설명은 정상 응답이 2~3초 걸리는 서비스일 때 맞습니다. 여기서 /health 는 즉시 응답하는데도 실패합니다.\n"
         "- timeout server 는 앞단이 서버(앱) 응답을 기다리는 시간이고, 사용자 쪽 연결은 timeout client 입니다. 방향이 반대입니다.\n"
         "- 자동 재전송은 retries·redispatch 가 연결 실패 때 일으키는 일이고, 504 응답을 다시 보내지는 않습니다. 앞단이 재전송 설정을 가진 구성이라 해도 여기서의 원인이 아닙니다.")

# ---------------------------------------------------------------- 7 빈칸
b.fill('타임아웃 없이 처리자 4개가 모두 막히기까지',
       '처리자가 4개이고 /report 한 건이 의존 서비스의 응답을 끝없이 기다립니다. 의존 서비스가 멈춘 순간부터 /report 가 초당 **2개**씩 들어옵니다. 처리자 4개가 모두 막혀 /health 가 응답하지 못하게 되는 것은 약 몇 초 뒤일까요?',
       '막히는 처리자 수는 들어오는 요청 수와 같고, 풀려나는 처리자는 없습니다.',
       '초당 2개씩 처리자를 붙들어 가므로 4개가 모두 막히는 것은 약 {0}초 뒤다.', ['2', '20', '200', '0.2'], [0],
       "타임아웃이 없으면 풀려나는 처리자가 없어서 막히는 수는 들어오는 요청 수만큼 늘어납니다. 4 ÷ 2 = 2초입니다. 20초는 초당 0.2개일 때, 200초는 초당 0.02개일 때, 0.2초는 초당 20개일 때의 값입니다. "
       "느린 의존 서비스 하나가 몇 초 만에 서비스 전체를 멈출 수 있고, 요청이 많을수록 더 빨리 멈춥니다. 타임아웃이 T 초라면 막히는 수는 들어오는 속도 × T 에서 더 늘지 않아, 이 값이 처리자 수보다 작으면 버팁니다.")

# ---------------------------------------------------------------- 8 순서
b.order('느려진 의존 서비스 때문에 서비스가 멈췄을 때 안전장치를 적용하는 순서',
        '의존 서비스가 느려져 앱의 /health 까지 응답하지 않는 장애를 겪었습니다. 안전장치를 적용할 때 지킬 규칙입니다. 원인이 어디인지 확인하기 전에는 아무것도 바꾸지 않고, 확인하려면 먼저 증상을 수치로 남겨야 합니다. '
        '풀 분리는 타임아웃을 건 뒤에도 느린 호출이 처리자를 많이 붙드는 것이 재측정에서 보일 때만 합니다. 설정을 바꿀 때마다 같은 부하로 다시 재고, 마지막으로 서킷 브레이커 같은 자동 차단은 위 단계를 거친 뒤에 넣습니다. 올바른 순서로 놓으세요.',
        '무엇을 고치기 전에는 무엇이 필요한지, 고친 뒤에는 무엇을 해야 하는지 앞뒤를 보세요.',
        ['같은 부하로 다시 재서 타임아웃의 효과를 확인한다',
         '/health 가 응답하지 못하는 정도를 부하를 걸어 수치로 남긴다',
         '느린 호출이 처리자를 모두 붙들고 있는지 연결 목록에서 확인한다',
         '의존 서비스 호출에 타임아웃을 건다',
         '재측정에서도 처리자를 많이 붙들면 요청 종류별로 풀을 나눈다',
         '연속 실패가 쌓이면 자동으로 호출을 끊는 서킷 브레이커를 넣는다'], [1, 2, 3, 0, 4, 5],
        "수치를 남겨야 고친 뒤 효과를 비교할 수 있고, 연결 목록에서 처리자가 의존 서비스를 붙들고 있음을 확인해야 타임아웃이 맞는 처방인지 알 수 있습니다. 타임아웃을 건 뒤 같은 부하로 다시 재서 효과를 확인하고, 그래도 느린 호출이 처리자를 많이 차지하면 풀을 나눕니다. "
        "풀 분리와 서킷 브레이커는 구성이 복잡해지므로 타임아웃으로 충분하면 넣지 않습니다. 확인 없이 풀부터 나누거나 브레이커부터 넣으면 어느 장치가 효과가 있었는지 알 수 없습니다.")

b.use_case = '외부 서비스가 느려지자 멀쩡한 요청까지 멈출 때, 타임아웃과 서킷 브레이커를 직접 걸고 효과를 숫자로 확인할 수 있어요.'

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 의존 서비스를 1초까지만 기다린다
```edit /srv/lab/call_dep.sh
 # /report 가 의존 서비스(주문 정보 서비스, 127.0.0.1:9100)를 부르는 스크립트. 인자: 요청 번호
-curl -sf "http://127.0.0.1:9100/data?id=$1"
+curl -sf --max-time 1 "http://127.0.0.1:9100/data?id=$1"
```

sh /srv/lab/lab.sh up && sh /srv/lab/load.sh     # health 가 모두 200, 1초 안팎

# 의존 서비스가 멈춰도 1초 뒤 curl 이 포기해 처리자가 풀립니다. 0.5초보다 크고 2초보다 작은 값이면 맞습니다(`timeout 1 curl ...` 도 같은 효과).
# 연결 시간만 제한하는 --connect-timeout 은 소용없습니다. 연결은 바로 맺히고 응답이 안 오는 것이 문제이기 때문입니다.''',
    3: '''# 주소가 /report 로 시작하는 요청을 따로 만든 backend 로 보내고, 그쪽은 앱에 한 번에 2개까지만 보낸다(maxconn 2). 남은 처리자 2개는 /health 가 쓴다
```edit /srv/lab/haproxy.cfg
     bind 127.0.0.1:8080
+    acl is_report path_beg /report
+    use_backend report if is_report
     default_backend app
```

```edit /srv/lab/haproxy.cfg
     server a1 127.0.0.1:9200
+
+backend report
+    timeout queue 1s
+    server a1 127.0.0.1:9200 maxconn 2
```

sh /srv/lab/lab.sh up && sh /srv/lab/load.sh     # health 6번 성공

# /report 는 최대 2개만 앱에 닿고 나머지는 1초 기다리다 503 으로 거절됩니다. 앱 처리자 4개 중 2개는 /report 가 건드릴 수 없어 /health 가 바로 처리됩니다(벌크헤드).''',
    4: '''# 다섯 번을 두 번으로 줄이고, 다시 부르기 전에 0.2초 쉰다
```edit /srv/lab/call_dep.sh
 n=0
-while [ $n -lt 5 ]; do
+while [ $n -lt 2 ]; do
   curl -sf --max-time 1 "http://127.0.0.1:9100/data?id=$1" && exit 0
-  n=$((n+1))
+  n=$((n+1)); sleep 0.2
 done
```

sh /srv/lab/lab.sh mode down; sh /srv/lab/lab.sh up
i=1; while [ $i -le 10 ]; do curl -s -o /dev/null "http://127.0.0.1:8080/report?id=r$i" & i=$((i+1)); done; wait; sh /srv/lab/lab.sh hits     # 20

# 시도 5번이면 오류인 의존 서비스는 10 × 5 = 50개를 받았습니다. 시도를 2번(재시도 1번)으로 줄이면 20개가 상한이 되고, 일시 오류(처음 한 번만 실패)는 재시도 1번으로 살아납니다. 사이에 짧게 쉬면 같은 순간에 다시 몰리는 것도 줄입니다.'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/call_dep.sh', runs=['sh /srv/lab/lab.sh mode slow; for i in 1 2 3 4 5; do curl -s -o /dev/null -w \'%{http_code} %{time_total}\\n\' "http://127.0.0.1:8080/report?id=$i"; done   # 처음 3번은 0.5초, 뒤는 바로 503', 'sh /srv/lab/lab.sh hits    # 의존 서비스가 받은 요청 수'], desc=[('간단한 서킷 브레이커를 `call_dep.sh` 에 넣으세요', '간단한 서킷 브레이커를 `call_dep.sh` 에 채워 넣으세요')], code=r'''
#!/bin/sh
# /report 가 의존 서비스(주문 정보 서비스, 127.0.0.1:9100)를 부르는 스크립트. 인자: 요청 번호
# 한 번에 최대 0.5초까지 기다린다.
S=/srv/lab/state             # $S/fails = 연속 실패(한 번에 한 줄), $S/open = 열린 시각(초). 열리지 않았으면 open 이 없다
now=$(date +%s)

#[ open 파일이 있고 적힌 시각부터 2초가 안 지났으면, 의존 서비스를 부르지 않고 바로 1 로 끝낸다
if [ -f $S/open ] && [ $((now - $(cat $S/open))) -lt 2 ]; then exit 1; fi
#]
if curl -sf --max-time 0.5 "http://127.0.0.1:9100/data?id=$1"; then
  #[ 성공했다. fails 와 open 을 지워 정상 상태로 돌린다
  #> 연속 실패 횟수도 처음부터 다시 센다
  rm -f $S/fails $S/open
  #]
  exit 0
fi
echo x >> $S/fails
#[ open 이 이미 있거나(시험 호출도 실패) fails 가 3줄 이상이면, 지금 시각을 open 에 적고 fails 를 지운다
if [ -f $S/open ] || [ "$(wc -l < $S/fails)" -ge 3 ]; then date +%s > $S/open; rm -f $S/fails; fi
#]
exit 1
'''),
})

if __name__ == '__main__':
    preview(b)
