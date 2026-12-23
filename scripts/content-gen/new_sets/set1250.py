import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1250: 네트워크 단원 69(소켓·ARP·브리지) 실습 4 — 단원 69 는 실습 22%. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 760(127.0.0.1 바인드·TIME_WAIT 재시작·죽은 유닉스 소켓 파일·accept 대기열·/proc/net/tcp·같은 MAC·fdb·GRE key),
#   880(UDP 포트 찾기·보내기·고정 MAC·바뀐 MAC·FAILED 이웃), 983(유닉스 소켓 파일·nc -U·파일/폴더 권한·클라이언트 세기),
#   616(VXLAN·WireGuard MTU), 1142(IP_FREEBIND·소켓별 keepalive·UDP 수신 버퍼·ip ntable ARP 재시도),
#   퀴즈 466·467·468(ip·udp·arp man 페이지), 435(ip neigh 퀴즈), 409(ip rule oif 퀴즈), 1004(tcpdump 로 port unreachable 찾기), 804(실패 모습 진단).
#   겹치지 않게: SO_REUSEPORT 로 두 프로세스가 한 TCP 포트를 나눠 받기, UDP 소켓을 connect 해야 ICMP 포트 도달 불가가
#   ECONNREFUSED 로 돌아오는 점을 헬스체크에 쓰기, SO_BINDTODEVICE 로 같은 대역의 두 장치 중 관리망 쪽으로만 보내기,
#   파일이 없는 추상(abstract) 유닉스 소켓을 ss -xlp 의 @이름으로 찾아 붙기.
#   (grep: REUSEPORT·BINDTODEVICE·ECONNREFUSED·abstract·'연결된 UDP' 모두 0건. 880 의 UDP 퀴즈 한 줄은 "오류가 안 보일 수 있다" 개념만 다룬다)
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth 만 된다. /proc/sys 는 읽기 전용이라 sysctl 대신 소켓 옵션을 쓴다.
#   python3·socat·arping 없음, perl 5.34(Socket 에 SO_REUSEPORT 있음, SO_BINDTODEVICE 상수는 없어 리눅스 값 25 를 쓴다)·OpenBSD nc·tcpdump·ss.
#   시험 컨테이너에서 확인한 것: SO_REUSEADDR 만 켠 두 번째 TCP 리스너는 "Address already in use", 둘 다 SO_REUSEPORT 를 켜면 30 연결이 15·15 로 나뉨.
#   연결 안 한 UDP 소켓은 닫힌 포트로 보내도 select 가 시간 초과로 끝나고, connect 한 소켓은 recv 가 곧바로 ECONNREFUSED(111).
#   같은 /24 가 두 장치에 있으면 metric 이 낮은 uplink0 경로로 나가고, SO_BINDTODEVICE(mgmt0) 를 주면 mgmt0 로 소스 주소도 mgmt0 것으로 나감.
#   nc(1.218-4ubuntu1) -U @이름 은 파일 경로로 여겨 "No such file or directory" 로 실패했다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). PID 1 이 sleep 이라 죽인 프로세스가 좀비로 남으니 살아 있는지는 ss 로 본다.


def b64(s):
    return base64.b64encode(s.encode()).decode()


RND = "r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); "
# 앞 문제의 프로세스·장치를 치우고 시작한다
PRE = ("for p in $(pgrep -x perl); do kill $p 2>/dev/null; done; "
       "for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "rm -rf /srv/lab /run/lab /var/tmp/.lab_* /var/log/worker.*.log /var/log/trapd.log; mkdir -p /srv/lab /run/lab; ")


def put(path, text, mode='644'):
    return f"echo {b64(text)} | base64 -d > {path}; chmod {mode} {path}; "


def app_sh(name):
    return f'''#!/bin/sh
# 사용법: app.sh start|stop|restart   ({name} 서비스, 로그 /var/log/{name}.log)
N={name}; P=/run/lab/$N.pid; L=/var/log/$N.log
stop() {{ [ -f $P ] && kill $(cat $P) 2>/dev/null; rm -f $P; sleep 0.3; }}
start() {{ perl /srv/lab/$N.pl >>$L 2>&1 </dev/null & echo $! > $P; sleep 0.5; tail -n 1 $L; }}
case "$1" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  *) echo "usage: $0 start|stop|restart"; exit 2 ;;
esac
'''


CONF_READ = '''my %c; open my $f, '<', $CONF or die "conf: $!\\n";
while (<$f>) { s/#.*//; $c{$1} = $2 if /^\\s*(\\w+)\\s*=\\s*(\\S+)/ }
close $f;
'''

b = SetBuilder(1250, '소켓 동작 실습: 한 포트를 두 프로세스가 나눠 받기, UDP 헬스체크의 연결 거부, 장치에 묶어 보내기, 파일 없는 유닉스 소켓',
               '소켓 옵션 하나로 동작이 바뀌는 네 장면을 직접 다룹니다. 두 번째 작업 프로세스를 같은 포트에 띄우고, 죽은 UDP 에이전트를 바로 알아채게 하고, '
               '같은 대역이 두 장치에 있을 때 관리망 쪽으로만 보내고, ls 로는 안 보이는 유닉스 소켓을 찾아 붙습니다.',
               'linux-net', '네트워크', 69, 0, '🔌',
               [{"title": "socket(7): SO_REUSEPORT, SO_BINDTODEVICE", "url": "https://man7.org/linux/man-pages/man7/socket.7.html"},
                {"title": "udp(7): 오류 처리", "url": "https://man7.org/linux/man-pages/man7/udp.7.html"},
                {"title": "unix(7): abstract 소켓 주소", "url": "https://man7.org/linux/man-pages/man7/unix.7.html"},
                {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}], 1250)
b.use_case = '한 포트에 작업 프로세스를 여럿 띄우거나, UDP 헬스체크가 죽은 상대를 늦게 알아채거나, 같은 대역의 망이 둘이거나, 소켓 파일 없이 뜨는 데몬에 붙어야 할 때 써요.'

# 1 SO_REUSEPORT
WORKER = '''#!/usr/bin/perl
# worker: TCP 연결마다 "worker 번호 pid" 한 줄을 돌려주는 작업 프로세스
# 사용법: worker.pl 번호      설정 /srv/lab/worker.conf (키 = 값)
#   port      = 기다릴 TCP 포트 (0.0.0.0)
#   reuseaddr = yes | no   (SO_REUSEADDR)
#   reuseport = yes | no   (SO_REUSEPORT, 기본 no)
use strict; use Socket qw(:all);
my $CONF = '/srv/lab/worker.conf';
''' + CONF_READ + '''my $id = $ARGV[0] // 1;
socket(my $s, PF_INET, SOCK_STREAM, 0) or die "socket: $!\\n";
setsockopt($s, SOL_SOCKET, SO_REUSEADDR, pack('i', 1)) if ($c{reuseaddr} // 'no') eq 'yes';
setsockopt($s, SOL_SOCKET, SO_REUSEPORT, pack('i', 1)) or die "reuseport: $!\\n" if ($c{reuseport} // 'no') eq 'yes';
bind($s, pack_sockaddr_in($c{port}, INADDR_ANY)) or die "worker $id bind :$c{port}: $!\\n";
listen($s, 64) or die "listen: $!\\n";
print STDERR "worker $id listening on :$c{port}\\n";
while (accept(my $cl, $s)) { syswrite $cl, "worker $id $$\\n"; close $cl }
'''
WAPP = '''#!/bin/sh
# 사용법: app.sh start|stop|restart 번호   (worker 번호마다 하나씩, 로그 /var/log/worker.번호.log)
I=${2:-1}; P=/run/lab/worker.$I.pid; L=/var/log/worker.$I.log
stop() { [ -f $P ] && kill $(cat $P) 2>/dev/null; rm -f $P; sleep 0.3; }
start() { perl /srv/lab/worker.pl $I >>$L 2>&1 </dev/null & echo $! > $P; sleep 0.5; tail -n 1 $L; }
case "$1" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  *) echo "usage: $0 start|stop|restart 번호"; exit 2 ;;
esac
'''
S1 = (PRE + RND + "p=$((8100 + r % 100)); "
      + put('/srv/lab/worker.pl', WORKER) + put('/srv/lab/app.sh', WAPP, '755') +
      "printf 'port = %s\\nreuseaddr = yes\\nreuseport = no\\n' $p > /srv/lab/worker.conf; "
      "echo $p > /var/tmp/.lab_wport; md5sum /srv/lab/worker.pl | cut -d' ' -f1 > /var/tmp/.lab_worker_md5; "
      "/srv/lab/app.sh start 1 >/dev/null 2>&1; true")

# 40번 연결해 받은 답의 서로 다른 pid 수
SPREAD = ("perl -MIO::Socket::INET -e 'for (1 .. 40) { my $s = IO::Socket::INET->new(PeerAddr => q(127.0.0.1), PeerPort => $ARGV[0], Timeout => 1) or next; "
          "my $l = <$s>; print $l if defined $l }' $(cat /var/tmp/.lab_wport) | awk '$1 == \"worker\" {print $3}' | sort -u | wc -l")

b.nt('한 포트에 작업 프로세스 둘 띄우기',
     '`worker` 는 한 프로세스가 연결을 하나씩 처리합니다. 바빠져서 같은 포트에 두 번째 프로세스를 띄워 연결을 나눠 받으려고 '
     '`/srv/lab/app.sh start 2` 를 했더니 `Address already in use` 로 죽습니다(`/var/log/worker.2.log`). 설정(`/srv/lab/worker.conf`)에는 `reuseaddr = yes` 가 이미 있습니다.\n\n'
     '**포트는 그대로 두고** worker 1·2 가 **같은 포트에서 함께 LISTEN** 하며 들어오는 연결을 나눠 받게 하세요. 프로그램(`worker.pl`)은 고치지 않습니다.',
     '`ss -tlnp "sport = :포트"` 로 몇 개의 소켓이 듣고 있는지 봅니다. SO_REUSEADDR 는 TIME_WAIT 가 남은 포트를 다시 쓰게 해 줄 뿐, '
     '리눅스에서 LISTEN 소켓 둘을 같은 포트에 두게 하지는 않습니다. 그 일을 하는 옵션이 `SO_REUSEPORT`(socket(7))이고, '
     '**그 포트에 묶이는 모든 소켓이** 켜야 합니다. 이미 떠 있는 worker 1 의 소켓은 옵션 없이 만들어졌다는 점을 생각하세요. '
     '확인은 `nc 127.0.0.1 포트` 를 여러 번 해서 답의 번호가 섞여 나오는지 봅니다.',
     "cat /var/log/worker.1.log; /srv/lab/app.sh start 2; cat /srv/lab/worker.conf\n"
     "sed -i 's/^reuseport = .*/reuseport = yes/' /srv/lab/worker.conf\n"
     "/srv/lab/app.sh restart 1\n/srv/lab/app.sh start 2\n"
     "p=$(sed -n 's/^port = //p' /srv/lab/worker.conf); ss -tlnp \"sport = :$p\"\n"
     "for i in 1 2 3 4 5 6 7 8; do nc -w1 127.0.0.1 $p </dev/null; done\n\n"
     "# 커널이 연결마다 두 소켓 중 하나를 골라 그 소켓의 대기열에 넣는다. 그래서 한쪽이 바빠도 그쪽 몫의 연결은 그쪽에서 기다린다\n"
     "# socket(7): 같은 포트를 나누려면 모든 프로세스의 실효 uid 가 같아야 한다(다른 사용자가 포트를 가로채지 못하게 하는 장치)",
     S1,
     [chk('같은 포트에서 worker 프로세스 둘이 LISTEN 한다',
          'p=$(cat /var/tmp/.lab_wport); [ "$(ss -tlnpH "sport = :$p" | grep -o "pid=[0-9]*" | sort -u | wc -l)" -eq 2 ] && '
          '[ "$(ss -tlnH "sport = :$p" | wc -l)" -eq 2 ]'),
      chk('연결이 두 프로세스에 나뉘어 들어간다', '[ "$(' + SPREAD + ')" -eq 2 ]'),
      chk('포트와 worker.pl 은 그대로다',
          'grep -q "^[[:space:]]*port[[:space:]]*=[[:space:]]*$(cat /var/tmp/.lab_wport)[[:space:]]*$" /srv/lab/worker.conf && '
          '[ "$(md5sum /srv/lab/worker.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_worker_md5)" ]')])

# 2 UDP connect 와 ICMP 포트 도달 불가
AGENT = '''#!/usr/bin/perl
# agent: UDP "ping" 에 "pong" 으로 답하는 감시 에이전트 흉내. 사용법: agent.pl 포트 지연ms
use strict; use IO::Socket::INET;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $ARGV[0], Proto => 'udp') or die "$!\\n";
while (my $peer = $s->recv(my $m, 100)) { select(undef, undef, undef, ($ARGV[1] // 0) / 1000); $s->send('pong', 0, $peer) }
'''
UCHK = '''#!/usr/bin/perl
# udpcheck: 에이전트에 UDP "ping" 을 보내고 "pong" 을 기다리는 헬스체크
# 사용법: udpcheck.pl 포트     (에이전트는 127.0.0.1)
# 결과: OK(종료 0) / DOWN(종료 2, 상대가 연결을 거부) / UNKNOWN(종료 3, 시간 안에 답이 없음)
# 설정 /srv/lab/udpcheck.conf (키 = 값)
#   timeout = 답을 기다리는 시간(초, 소수 가능)
#   connect = yes | no   (yes 이면 보내기 전에 소켓을 connect() 한다. no 이면 sendto 로 주소를 주며 보낸다)
use strict; use Socket qw(:all);
my $CONF = '/srv/lab/udpcheck.conf';
''' + CONF_READ + '''my $port = $ARGV[0] or die "usage: udpcheck.pl 포트\\n";
my $to = $c{timeout} // 5;
socket(my $s, PF_INET, SOCK_DGRAM, 0) or die "socket: $!\\n";
my $dst = pack_sockaddr_in($port, inet_aton('127.0.0.1'));
if (($c{connect} // 'no') eq 'yes') { connect($s, $dst) or die "connect: $!\\n"; send($s, 'ping', 0) }
else { send($s, 'ping', 0, $dst) }
vec(my $r = '', fileno($s), 1) = 1;
if (select($r, undef, undef, $to) > 0) {
    if (defined recv($s, my $m, 100, 0)) { print "OK $port\\n"; exit 0 }
    if ($!{ECONNREFUSED}) { print "DOWN $port (refused)\\n"; exit 2 }
    print "ERROR $port ($!)\\n"; exit 4;
}
print "UNKNOWN $port (no reply in ${to}s)\\n"; exit 3;
'''
S2 = (PRE + RND + "a=$((7100 + r % 300)); b=$((a + 1)); c=$((a + 2)); d=$((300 + r / 300 % 5 * 100)); "
      + put('/srv/lab/agent.pl', AGENT) + put('/srv/lab/udpcheck.pl', UCHK, '755') +
      "printf 'timeout = 5\\nconnect = no\\n' > /srv/lab/udpcheck.conf; "
      "printf 'web1 %s\\nweb2 %s\\ndb1 %s\\n' $a $b $c > /srv/lab/agents.txt; "
      "printf '감시 정책\\n- 에이전트 프로세스가 죽었으면 바로 DOWN 으로 알린다(UNKNOWN 은 \"다음 주기에 다시 보기\"라 알림이 늦다).\\n"
      "- 살아 있는 에이전트는 바쁠 때 최대 %sms 늦게 답한다. 이것은 OK 여야 한다.\\n"
      "- 점검 한 번은 2초 안에 끝나야 한다.\\n' $d > /srv/lab/policy.txt; "
      "echo \"$c $d\" > /var/tmp/.lab_udpchk; md5sum /srv/lab/udpcheck.pl | cut -d' ' -f1 > /var/tmp/.lab_udpchk_md5; "
      "perl /srv/lab/agent.pl $a 20 >/dev/null 2>&1 </dev/null & perl /srv/lab/agent.pl $b $d >/dev/null 2>&1 </dev/null & sleep 0.3; true")

# 지금 쓰지 않는 UDP 포트 하나
FREEP = ('q=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 2000 + 40000 )); '
         'while ss -ulnH "sport = :$q" | grep -q .; do q=$((q + 1)); done; ')
MS = "ms() { echo $(( $(date +%s%N) / 1000000 )); }; "

b.nt('죽은 UDP 에이전트를 바로 알아채는 헬스체크',
     '`/srv/lab/udpcheck.pl 포트` 는 감시 에이전트(`/srv/lab/agents.txt`)에 UDP 로 ping 을 보내 답을 확인합니다. '
     '그런데 프로세스가 죽은 에이전트도 5초를 기다린 뒤 `UNKNOWN` 으로만 나와, 감시 시스템이 알림을 늦게 보냅니다. 정책은 `/srv/lab/policy.txt` 에 있습니다.\n\n'
     '`/srv/lab/udpcheck.conf` 를 고쳐 **죽은 에이전트는 곧바로 `DOWN`**, **늦게 답하는 에이전트는 `OK`**, **답이 없으면 2초 안에 `UNKNOWN`** 이 되게 하세요. udpcheck.pl 은 고치지 않습니다.',
     '세 에이전트에 지금 설정으로 돌려 보고 `ss -ulnp` 로 누가 떠 있는지 봅니다. 받는 프로그램이 없는 UDP 포트로 보내면 상대 커널이 ICMP 포트 도달 불가를 돌려줍니다'
     '(`tcpdump -ni lo icmp` 로 보입니다). 그런데 udp(7)에 따르면 이 오류는 **connect() 한 소켓**에만 다음 송수신의 `ECONNREFUSED` 로 전달됩니다. '
     '주소를 매번 주며 보내는 소켓은 오류를 받지 못해 시간 초과만 남습니다. timeout 은 정책의 늦은 답과 2초 사이로 잡습니다.',
     "cat /srv/lab/policy.txt /srv/lab/agents.txt; ss -ulnp\n"
     "for p in $(awk '{print $2}' /srv/lab/agents.txt); do /srv/lab/udpcheck.pl $p; echo \"  (종료 코드 $?)\"; done\n"
     "printf 'timeout = 1.5\\nconnect = yes\\n' > /srv/lab/udpcheck.conf\n"
     "for p in $(awk '{print $2}' /srv/lab/agents.txt); do /srv/lab/udpcheck.pl $p; echo \"  (종료 코드 $?)\"; done\n\n"
     "# timeout 만 줄이면 죽은 에이전트는 여전히 UNKNOWN 이고, 너무 줄이면 늦게 답하는 web2 까지 UNKNOWN 이 된다\n"
     "# 에이전트가 다른 서버에 있고 중간 방화벽이 ICMP 를 막는다면 connect 해도 오류가 오지 않아 UNKNOWN 으로 남는다",
     S2,
     [chk('설정이 정책 범위 안이고 udpcheck.pl 은 그대로다',
          'set -- $(cat /var/tmp/.lab_udpchk); '
          't=$(sed -n "s/^[[:space:]]*timeout[[:space:]]*=[[:space:]]*\\([0-9.]*\\).*/\\1/p" /srv/lab/udpcheck.conf | tail -n 1); '
          '[ -n "$t" ] && awk -v t="$t" -v d="$2" \'BEGIN { exit !(t * 1000 > d && t < 2) }\' && '
          '[ "$(md5sum /srv/lab/udpcheck.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_udpchk_md5)" ]'),
      chk('죽은 에이전트는 1초 안에 DOWN 이다',
          MS + FREEP + 's=$(ms); o=$(/srv/lab/udpcheck.pl $q); rc=$?; e=$(( $(ms) - s )); '
          '[ "$rc" -eq 2 ] && echo "$o" | grep -q "^DOWN" && [ "$e" -lt 1000 ]'),
      chk('늦게 답하는 에이전트는 OK, 답 없는 에이전트는 2초 안에 UNKNOWN 이다',
          MS + 'set -- $(cat /var/tmp/.lab_udpchk); ' + FREEP +
          'perl /srv/lab/agent.pl $q $2 >/dev/null 2>&1 </dev/null & k=$!; sleep 0.3; o=$(/srv/lab/udpcheck.pl $q); rc=$?; kill $k 2>/dev/null; '
          '[ "$rc" -eq 0 ] || exit 1; q=$((q + 1)); '
          'perl /srv/lab/agent.pl $q 60000 >/dev/null 2>&1 </dev/null & k=$!; sleep 0.3; '
          's=$(ms); o=$(/srv/lab/udpcheck.pl $q); rc=$?; e=$(( $(ms) - s )); kill $k 2>/dev/null; '
          '[ "$rc" -eq 3 ] && [ "$e" -lt 2200 ]')])

# 3 SO_BINDTODEVICE
TRAPD = '''#!/usr/bin/perl
# trapd: 감시 서버로 0.3초마다 UDP 하트비트를 보내는 에이전트
# 설정 /srv/lab/trapd.conf (키 = 값)
#   target = 감시 서버 주소
#   port   = 감시 서버 UDP 포트
#   device = 보낼 네트워크 장치 이름 (비우면 라우팅 표가 고른다. 주면 SO_BINDTODEVICE 로 소켓을 그 장치에 묶는다)
use strict; use Socket qw(:all);
my $CONF = '/srv/lab/trapd.conf';
''' + CONF_READ + '''use constant SO_BINDTODEVICE => 25;   # Perl Socket 모듈에 상수가 없어 리눅스 값을 직접 쓴다
socket(my $s, PF_INET, SOCK_DGRAM, 0) or die "socket: $!\\n";
if ($c{device}) { setsockopt($s, SOL_SOCKET, SO_BINDTODEVICE, $c{device}) or die "bindtodevice $c{device}: $!\\n" }
my $dst = pack_sockaddr_in($c{port}, inet_aton($c{target}));
print STDERR "sending heartbeats to $c{target}:$c{port}" . ($c{device} ? " via $c{device}" : '') . "\\n";
for (my $n = 1; ; $n++) { send($s, "trapd alive $n", 0, $dst) or print STDERR "send: $!\\n"; select(undef, undef, undef, 0.3) }
'''
STATE3 = ("{ ip -4 route show; ip rule show; ip -4 -o addr show dev uplink0; ip -4 -o addr show dev mgmt0; "
          "ip neigh show nud permanent | sort; } 2>&1 | sed 's/ valid_lft.*//' | md5sum | cut -d' ' -f1")
S3 = (PRE + RND + "n=$((r % 200 + 20)); p=$((9100 + r / 200 % 200)); "
      "ip link add uplink0 type veth peer name up0p; ip link add mgmt0 type veth peer name mg0p; "
      "for d in uplink0 up0p mgmt0 mg0p; do ip link set $d up; done; "
      "ip addr add 10.$n.0.1/24 dev uplink0; ip addr add 10.$n.0.2/24 dev mgmt0 metric 100; "
      "ip neigh add 10.$n.0.50 lladdr 02:00:0a:00:00:50 dev uplink0 nud permanent; ip neigh add 10.$n.0.50 lladdr 02:00:0a:01:00:50 dev mgmt0 nud permanent; "
      + put('/srv/lab/trapd.pl', TRAPD) + put('/srv/lab/app.sh', app_sh('trapd'), '755') +
      "printf 'target = 10.%s.0.50\\nport = %s\\ndevice =\\n' $n $p > /srv/lab/trapd.conf; "
      "printf '서비스망(uplink0)과 관리망(mgmt0)은 합병 전 사정으로 둘 다 10.%s.0.0/24 를 쓴다.\\n"
      "감시 서버 10.%s.0.50 은 관리망(mgmt0) 쪽에 있다. 서비스망에도 같은 주소의 다른 장비가 있다.\\n"
      "라우팅 표·주소·정책 규칙(ip rule)·고정 이웃 항목은 서비스가 쓰고 있으니 바꾸지 않는다.\\n' $n $n > /srv/lab/README; "
      "echo \"$n $p\" > /var/tmp/.lab_btd; md5sum /srv/lab/trapd.pl | cut -d' ' -f1 > /var/tmp/.lab_trapd_md5; "
      + STATE3 + " > /var/tmp/.lab_btd_state; " +
      "/srv/lab/app.sh start >/dev/null 2>&1; true")

b.nt('같은 대역이 두 장치에 있을 때 관리망으로만 보내기',
     '`trapd` 는 감시 서버로 하트비트를 보내는데, 감시 서버는 하트비트를 하나도 받지 못하고 있습니다. 망 구성은 `/srv/lab/README` 에 있습니다. '
     '`up0p`·`mg0p` 는 각각 서비스망·관리망 스위치 쪽 끝이라 거기서 `tcpdump` 로 어느 망으로 나가는지 볼 수 있습니다.\n\n'
     '**라우팅 표·주소·ip rule·고정 이웃 항목은 그대로 두고**, trapd 의 하트비트만 **관리망(mgmt0)으로** 나가게 하세요(`/srv/lab/trapd.conf`, `/srv/lab/app.sh restart`). trapd.pl 은 고치지 않습니다.',
     '`ip route get 감시서버주소` 로 커널이 어느 장치를 고르는지 봅니다. 같은 대역 경로가 둘이면 metric 이 낮은 쪽 하나만 쓰입니다. '
     '`ip route get 감시서버주소 oif mgmt0` 처럼 나갈 장치를 정해 주면 결과가 달라집니다. 소켓 하나를 장치에 묶는 옵션이 `SO_BINDTODEVICE`(socket(7))이고, '
     '묶인 소켓은 그 장치의 경로만 씁니다. trapd.pl 첫머리 주석에서 설정 키를 찾으세요.',
     "cat /srv/lab/README; t=$(sed -n 's/^target = //p' /srv/lab/trapd.conf)\n"
     "ip route; ip route get $t; ip route get $t oif mgmt0\n"
     "timeout 2 tcpdump -lni up0p udp\n"
     "sed -i 's/^device =.*/device = mgmt0/' /srv/lab/trapd.conf\n/srv/lab/app.sh restart\n"
     "timeout 2 tcpdump -c 3 -lni mg0p udp\n\n"
     "# 소스 주소도 mgmt0 의 주소(…0.2)로 바뀐다\n"
     "# 같은 일을 프로그램 밖에서 하려면 VRF 장치나 ip rule 로 경로를 나눈다. 이 실습은 규칙을 바꾸지 않는 조건이라 소켓 옵션을 쓴다",
     S3,
     [chk('하트비트가 관리망(mgmt0)으로만 나간다',
          'set -- $(cat /var/tmp/.lab_btd); f=/tmp/.btd.$$; : > $f.m; : > $f.u; '
          'timeout 1.5 tcpdump -lni mg0p "udp and dst host 10.$1.0.50 and dst port $2" > $f.m 2>/dev/null & '
          'timeout 1.5 tcpdump -lni up0p "udp and dst port $2" > $f.u 2>/dev/null & wait; '
          'm=$(grep -c "10.$1.0.2\\.[0-9]* > 10.$1.0.50.$2" $f.m); u=$(grep -c . $f.u); rm -f $f.m $f.u; [ "$m" -ge 2 ] && [ "$u" -eq 0 ]'),
      chk('라우팅 표·주소·ip rule·고정 이웃과 trapd.pl 은 그대로다',
          '[ "$(' + STATE3 + ')" = "$(cat /var/tmp/.lab_btd_state)" ] && '
          '[ "$(md5sum /srv/lab/trapd.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_trapd_md5)" ]')])

# 4 추상(abstract) 유닉스 소켓
LOCKD = '''#!/usr/bin/perl
# lockd: 유닉스 소켓으로 "status" 를 받으면 상태 한 줄을 돌려주는 잠금 데몬
# 사용법: lockd.pl 환경이름 소켓주소 토큰
#   소켓주소가 @ 로 시작하면 파일을 만들지 않는 abstract 주소(첫 바이트가 NUL)로 bind 한다 (unix(7))
use strict; use Socket qw(:all);
my ($env, $addr, $token) = @ARGV;
(my $raw = $addr) =~ s/^@/\\0/;
socket(my $s, PF_UNIX, SOCK_STREAM, 0) or die "socket: $!\\n";
bind($s, pack_sockaddr_un($raw)) or die "bind $addr: $!\\n";
listen($s, 16) or die "listen: $!\\n";
while (accept(my $cl, $s)) {
    my $q = <$cl> // ''; chomp $q;
    syswrite $cl, $q eq 'status' ? "lockd $env token $token holders 0\\n" : "error unknown command\\n";
    close $cl;
}
'''
LOCKCTL = '''#!/usr/bin/perl
# lockctl: lockd 에 명령을 보낸다. 사용법: lockctl.pl status
# 설정 /srv/lab/lockctl.conf (키 = 값)
#   socket = lockd 소켓 주소. 파일 경로이거나, @ 로 시작하면 abstract 주소
use strict; use Socket qw(:all);
my $CONF = '/srv/lab/lockctl.conf';
''' + CONF_READ + '''(my $raw = $c{socket}) =~ s/^@/\\0/;
socket(my $s, PF_UNIX, SOCK_STREAM, 0) or die "socket: $!\\n";
connect($s, pack_sockaddr_un($raw)) or die "connect $c{socket}: $!\\n";
syswrite $s, ($ARGV[0] // 'status') . "\\n";
print while <$s>;
'''
LK = "h() { od -An -N4 -tx4 /dev/urandom | tr -d ' '; }; "
S4 = (PRE + LK + "ap=lockd-$(h); as=lockd-$(h); tp=$(h); ts=$(h); "
      + put('/srv/lab/lockd.pl', LOCKD) + put('/srv/lab/lockctl.pl', LOCKCTL, '755') +
      "printf 'socket = /run/lockd/lockd.sock\\n' > /srv/lab/lockctl.conf; mkdir -p /run/lockd; "
      "printf 'lockd 를 새 판으로 올린 뒤 lockctl 이 붙지 못한다. 새 판은 소켓 파일을 만들지 않는다고 한다.\\n"
      "운영 lockd 의 PID 는 /run/lab/lockd.pid 에 있다. 같은 서버에 시험용(staging) lockd 도 떠 있다.\\n"
      "운영 lockd 는 잠금을 들고 있으니 다시 띄우지 않는다.\\n' > /srv/lab/README; "
      "perl /srv/lab/lockd.pl staging @$as $ts >/dev/null 2>&1 </dev/null & "
      "perl /srv/lab/lockd.pl prod @$ap $tp >/dev/null 2>&1 </dev/null & echo $! > /run/lab/lockd.pid; "
      "echo \"$ap $tp $!\" > /var/tmp/.lab_lockd; md5sum /srv/lab/lockctl.pl /srv/lab/lockd.pl > /var/tmp/.lab_lockd_md5; sleep 0.3; true")

b.nt('파일이 없는 유닉스 소켓 찾아 붙기',
     '`lockd` 를 새 판으로 올린 뒤 `perl /srv/lab/lockctl.pl status` 가 `connect /run/lockd/lockd.sock: No such file or directory` 로 실패합니다. '
     '`ls /run/lockd` 를 봐도 비어 있고, 사정은 `/srv/lab/README` 에 있습니다.\n\n'
     '**운영 lockd 를 다시 띄우지 말고** `/srv/lab/lockctl.conf` 를 고쳐 lockctl 이 **운영** lockd 에 붙어 상태를 받아 오게 하세요. 프로그램(`lockctl.pl`·`lockd.pl`)은 고치지 않습니다.',
     '유닉스 소켓은 파일 경로 말고도 첫 바이트가 NUL 인 "abstract" 주소로 bind 할 수 있습니다(unix(7)). 이런 소켓은 파일 시스템에 아무것도 남기지 않아 '
     '`ls`·`find` 로는 안 보이고, `ss -xlp` 에는 `@이름` 으로 나옵니다. `-p` 의 pid 를 README 의 PID 와 맞춰 운영 쪽을 고르세요. '
     '이 서버의 `nc -U @이름` 은 @ 를 파일 이름으로 여겨 붙지 못하니 lockctl 로 확인합니다(설정 주석을 보세요).',
     "cat /srv/lab/README; ss -xlp | grep -i lockd\n"
     "pid=$(cat /run/lab/lockd.pid); a=$(ss -xlpH | grep \"pid=$pid,\" | awk '{print $5}')\n"
     "echo \"socket = $a\" > /srv/lab/lockctl.conf\nperl /srv/lab/lockctl.pl status\n\n"
     "# abstract 소켓은 파일이 없으니 파일 권한(chmod·chown)으로 막을 수 없다. unix(7) 대로 같은 네트워크 네임스페이스 안의 이름이라, 이름을 알면 붙을 수 있다\n"
     "# 대신 소켓이 모두 닫히면 이름도 사라져(unix(7)) 소켓 파일만 남는 일은 생기지 않는다",
     S4,
     [chk('lockctl status 가 운영 lockd 의 답을 받아 온다',
          'set -- $(cat /var/tmp/.lab_lockd); [ "$(perl /srv/lab/lockctl.pl status 2>/dev/null)" = "lockd prod token $2 holders 0" ]'),
      chk('운영 lockd 는 다시 띄우지 않았고 프로그램은 그대로다',
          'set -- $(cat /var/tmp/.lab_lockd); ss -xlpH | grep "@$1 " | grep -q "pid=$3," && md5sum -c --quiet /var/tmp/.lab_lockd_md5 >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/worker.conf

# reuseport 를 켜고, 옵션 없이 떠 있는 1번도 다시 띄운 뒤 2번을 띄운다
sed -i 's/^reuseport = .*/reuseport = yes/' /srv/lab/worker.conf
/srv/lab/app.sh restart 1
/srv/lab/app.sh start 2

# 같은 포트에 LISTEN 이 두 줄 보인다
ss -tlnp

''' + EX + '''# 여러 번 접속하면 두 번호가 섞여 나온다. 포트는 worker.conf 의 port 값이다
for i in 1 2 3 4 5 6; do nc -w1 127.0.0.1 8145 </dev/null; done

# 커널이 연결마다 두 소켓 중 하나를 골라 그 소켓의 대기열에 넣는다. 그래서 한쪽이 바빠도 그쪽 몫의 연결은 그쪽에서 기다린다. 같은 포트를 나누려면 모든 프로세스의 실효 uid 가 같아야 한다(다른 사용자가 포트를 가로채지 못하게 하는 장치)''',
    4: '''cat /srv/lab/README

# lockd 가 듣는 유닉스 소켓을 본다. README 의 운영 PID 와 pid= 가 같은 줄이 운영이다
ss -xlp | grep lockd

''' + EX + '''# 그 줄의 @ 로 시작하는 이름을 @ 까지 그대로 적는다
echo 'socket = @lockd-1a2b3c4d' > /srv/lab/lockctl.conf
perl /srv/lab/lockctl.pl status

# abstract 소켓은 파일이 없으니 파일 권한(chmod·chown)으로 막을 수 없다. 같은 네트워크 네임스페이스 안의 이름이라, 이름을 알면 붙을 수 있다. 대신 소켓이 모두 닫히면 이름도 사라져 소켓 파일만 남는 일은 생기지 않는다''',
})

if __name__ == '__main__':
    preview(b)
