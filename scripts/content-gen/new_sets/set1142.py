import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1142: 네트워크 단원 69(소켓·ARP·브리지) 실습 4 — 단원 69 는 실습 19.7%. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 760(127.0.0.1 바인드·TIME_WAIT 재시작·죽은 유닉스 소켓·accept 대기열·/proc/net/tcp·같은 MAC·fdb 이동·GRE key),
#   880(UDP 포트 찾기·보내기·고정 MAC·바뀐 MAC·FAILED 이웃), 983(유닉스 소켓 파일·nc -U·권한), 616(VXLAN·WireGuard MTU),
#   퀴즈 466·467·468(ip·udp·arp man 페이지), 418(tcp 옵션 퀴즈, keepalive 기본값만), 817(ip_local_port_range·reserved_ports), 998(ip addr·route).
#   겹치지 않게: IP_FREEBIND 로 아직 없는 VIP 에 bind, sysctl 대신 소켓별 TCP_KEEPIDLE·INTVL·CNT 를 ss -o 타이머로 확인,
#   UDP 수신 버퍼 넘침(ss -uam skmem 의 rb·d, nstat UdpRcvbufErrors)을 SO_RCVBUF 로 고치고 몰아치기로 확인,
#   ip ntable 로 장치 하나의 ARP 요청 횟수·간격을 바꾸고 tcpdump 로 센다. (FREEBIND·skmem·RcvbufErrors·mcast_probes 는 grep 0건)
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth 만 된다(dummy·netns 안 됨). /proc/sys 는 읽기 전용으로 마운트되어
#   sysctl -w 가 "Read-only file system" 으로 실패한다(시험 컨테이너에서 확인). 그래서 커널 기본값 대신 소켓 옵션·netlink(ip ntable)로 바꾼다.
#   python3·socat 없음, perl 5.34(Socket 에 TCP_KEEPIDLE·IP_FREEBIND 상수 있음)·OpenBSD nc·tcpdump·nstat 있음.
#   시험 컨테이너에서 lo 로 1000바이트 UDP 한 개가 수신 버퍼 2304바이트를 차지했고, SO_RCVBUF 값은 두 배로 잡혀 rmem_max(여기 4MiB)에서 잘렸다.
#   4번: ip ntable 의 retrans 는 jiffies 로 반올림되어 250 을 주면 252 로 읽혔다(HZ 250). 간격은 200·500ms 만 쓰고 ±10ms 를 허용한다.
#   3번은 운영 호스트 rmem_max 가 기본값(212992)이어도 버퍼가 425984 라 몰아치기 160개(약 368640)가 들어가게 크기를 잡았다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). PID 1 이 sleep 이라 죽인 프로세스가 좀비로 남으니 살아 있는지는 ss 로 본다.


def b64(s):
    return base64.b64encode(s.encode()).decode()


RND = "r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); "
# 앞 문제의 프로세스·장치·lo 의 VIP 를 치우고 시작한다
PRE = ("for p in $(pgrep -x perl); do kill $p 2>/dev/null; done; "
       "for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "ip link set lo up; for a in $(ip -o -4 addr show dev lo | awk '$4 !~ /^127\\./ {print $4}'); do ip addr del $a dev lo; done; "
       "rm -rf /srv/lab /run/lab /var/tmp/.lab_* /var/log/vipd.log /var/log/feeder.log /var/log/collector.log; mkdir -p /srv/lab /run/lab; ")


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


def put(path, text, mode='644'):
    return f"echo {b64(text)} | base64 -d > {path}; chmod {mode} {path}; "


CONF_READ = '''my %c; open my $f, '<', $CONF or die "conf: $!\\n";
while (<$f>) { s/#.*//; $c{$1} = $2 if /^\\s*(\\w+)\\s*=\\s*(\\S+)/ }
close $f;
'''

b = SetBuilder(1142, '소켓 옵션과 ARP 재시도 실습: 아직 없는 VIP 에 bind, 소켓별 keepalive, UDP 수신 버퍼 넘침, ARP 요청 횟수·간격',
               '커널 기본값을 바꿀 수 없을 때 소켓 하나, 장치 하나만 골라 동작을 바꿉니다. 장애 조치 전이라 아직 없는 VIP 에서 기다리게 하고, '
               '방화벽이 끊기 전에 keepalive 가 돌게 하고, UDP 로그가 몰려올 때 사라지는 원인을 수신 버퍼에서 찾아 고치고, ARP 를 더 오래 묻게 합니다.',
               'linux-net', '네트워크', 69, 0, '🔌',
               [{"title": "ip(7): IP_FREEBIND", "url": "https://man7.org/linux/man-pages/man7/ip.7.html"},
                {"title": "tcp(7): TCP_KEEPIDLE, TCP_KEEPINTVL, TCP_KEEPCNT", "url": "https://man7.org/linux/man-pages/man7/tcp.7.html"},
                {"title": "socket(7): SO_RCVBUF", "url": "https://man7.org/linux/man-pages/man7/socket.7.html"},
                {"title": "ss(8): -m, -o", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"},
                {"title": "ip-ntable(8)", "url": "https://man7.org/linux/man-pages/man8/ip-ntable.8.html"}], 1142)
b.use_case = 'VIP 가 오기 전에 서비스를 띄우고, 방화벽이 유휴 연결을 끊는 망에서 keepalive 를 맞추고, UDP 로그 유실과 ARP 를 자주 놓치는 장비를 다룰 때 써요.'

# 1 IP_FREEBIND: 아직 이 서버에 없는 VIP 에서 기다리기
VIPD = '''#!/usr/bin/perl
# vipd: VIP 로 들어오는 TCP 연결에 인사 한 줄을 보내는 작은 서비스
# 설정 /srv/lab/vipd.conf (키 = 값)
#   listen   = 기다릴 IPv4 주소
#   port     = 포트
#   freebind = yes | no   (기본 no. yes 이면 bind 전에 IP_FREEBIND 소켓 옵션을 켠다)
use strict; use Socket qw(:all);
my $CONF = '/srv/lab/vipd.conf';
''' + CONF_READ + '''socket(my $s, PF_INET, SOCK_STREAM, 0) or die "socket: $!\\n";
setsockopt($s, SOL_SOCKET, SO_REUSEADDR, pack('i', 1));
setsockopt($s, IPPROTO_IP, IP_FREEBIND, pack('i', 1)) or die "freebind: $!\\n" if ($c{freebind} // 'no') eq 'yes';
bind($s, pack_sockaddr_in($c{port}, inet_aton($c{listen}))) or die "bind $c{listen}:$c{port}: $!\\n";
listen($s, 64) or die "listen: $!\\n";
print STDERR "listening on $c{listen}:$c{port}\\n";
while (accept(my $cl, $s)) { syswrite $cl, "vipd ok\\n"; close $cl }
'''
S1 = (PRE + RND + "n=$((r % 200 + 20)); v=10.200.$n.$((r / 200 % 200 + 20)); p=$((8400 + r % 100)); "
      "ip link add svc0 type veth peer name svc0p; ip link set svc0 up; ip link set svc0p up; ip addr add 10.200.$n.2/24 dev svc0; "
      + put('/srv/lab/vipd.pl', VIPD) + put('/srv/lab/app.sh', app_sh('vipd'), '755') +
      "printf 'listen = %s\\nport = %s\\n' $v $p > /srv/lab/vipd.conf; "
      "printf 'svc0 의 VIP %s 는 keepalived 가 이 서버를 MASTER 로 올릴 때 붙인다. vipd 는 그 전에 미리 떠 있어야 한다.\\n' $v > /srv/lab/README; "
      "echo \"$v $p\" > /var/tmp/.lab_vip; md5sum /srv/lab/vipd.pl | cut -d' ' -f1 > /var/tmp/.lab_vipd_md5; "
      "/srv/lab/app.sh start >/dev/null 2>&1; true")

b.nt('아직 없는 VIP 에서 미리 기다리기',
     '`vipd` 는 keepalived 가 관리하는 VIP 에서만 연결을 받아야 하는 서비스입니다(`/srv/lab/README`, 설정 `/srv/lab/vipd.conf`). '
     '이 서버는 지금 대기(BACKUP) 쪽이라 VIP 가 붙어 있지 않고, 그래서 `/srv/lab/app.sh start` 를 하면 '
     '`Cannot assign requested address` 로 죽습니다(`/var/log/vipd.log`). 장애 조치 때 VIP 가 붙자마자 연결을 받으려면 지금부터 떠 있어야 합니다.\n\n'
     '**VIP 를 직접 붙이지 말고**, **VIP 주소 하나에서만** 기다리게(`0.0.0.0` 은 안 됩니다) vipd 를 띄우세요. 프로그램(`vipd.pl`)은 고치지 않습니다.',
     '`ss -tln` 으로 지금 무엇이 떠 있는지, 로그로 bind 오류를 봅니다. 리눅스는 보통 이 서버에 없는 주소로 bind 하면 `EADDRNOTAVAIL` 을 돌려줍니다. '
     '소켓 하나에만 이를 풀어 주는 옵션이 `IP_FREEBIND` 입니다(ip(7)). vipd.pl 첫머리 주석에서 설정 키를 찾아 켜고 다시 띄운 뒤, '
     '`ss -tln` 에 VIP 주소로 LISTEN 이 보이는지 확인하세요. 시험 삼아 VIP 를 붙여 봤다면 꼭 다시 떼세요.',
     "cat /var/log/vipd.log; head -6 /srv/lab/vipd.pl\n"
     "echo 'freebind = yes' >> /srv/lab/vipd.conf\n/srv/lab/app.sh restart\nss -tlnp\n\n"
     "# 직접 확인: VIP 를 잠깐 붙이면 다시 띄우지 않아도 바로 받는다\n"
     "set -- $(sed -n 's/^listen = //p;s/^port = //p' /srv/lab/vipd.conf)\n"
     "ip addr add $1/32 dev lo; nc -w2 $1 $2; ip addr del $1/32 dev lo\n\n"
     "# 같은 일을 서버 전체에 켜는 것이 sysctl net.ipv4.ip_nonlocal_bind 다. 서버의 모든 프로그램에 적용되므로 필요한 서비스에만 켜려면 소켓 옵션이 낫다\n"
     "# systemd 소켓 단위(.socket)에서는 FreeBind=yes 가 같은 옵션이다",
     S1,
     [chk('VIP 주소에서만 LISTEN 한다',
          'set -- $(cat /var/tmp/.lab_vip); [ "$(ss -tlnH "sport = :$2" | awk \'{print $4}\')" = "$1:$2" ]'),
      chk('VIP 를 붙이지 않았고 vipd.pl 은 그대로다',
          'set -- $(cat /var/tmp/.lab_vip); ! ip -o -4 addr show | grep -q " $1/" && '
          '[ "$(md5sum /srv/lab/vipd.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_vipd_md5)" ]'),
      chk('VIP 가 붙으면 다시 띄우지 않아도 바로 응답한다',
          'set -- $(cat /var/tmp/.lab_vip); ip -o -4 addr show | grep -q " $1/" && exit 1; '
          'ip addr add $1/32 dev lo 2>/dev/null; r=$(nc -w2 $1 $2 </dev/null 2>/dev/null); ip addr del $1/32 dev lo 2>/dev/null; [ "$r" = "vipd ok" ]')])

# 2 소켓별 keepalive
HOLD = '''#!/usr/bin/perl
# quoted: 시세 서버 흉내. 연결을 받아 두고 아무것도 보내지 않는다
use strict; use IO::Socket::INET;
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $ARGV[0], Listen => 64, ReuseAddr => 1) or die "$!\\n";
my @c; while (my $c = $l->accept) { push @c, $c }
'''
FEEDER = '''#!/usr/bin/perl
# feeder: 시세 서버에 TCP 로 붙어 있다가 값이 오면 받아 적는 클라이언트
# 설정 /srv/lab/feeder.conf (키 = 값). 적지 않은 keepalive 값은 커널 기본값을 쓴다.
use strict; use Socket qw(:all); use IO::Socket::INET;
my $CONF = '/srv/lab/feeder.conf';
''' + CONF_READ + '''my $s = IO::Socket::INET->new(PeerAddr => $c{server}, PeerPort => $c{port}) or die "connect $c{server}:$c{port}: $!\\n";
if (($c{keepalive} // 'no') eq 'yes') {
    setsockopt($s, SOL_SOCKET, SO_KEEPALIVE, pack('i', 1)) or die "keepalive: $!\\n";
    setsockopt($s, IPPROTO_TCP, TCP_KEEPIDLE, pack('i', $c{keepidle})) or die "keepidle: $!\\n" if $c{keepidle};
    setsockopt($s, IPPROTO_TCP, TCP_KEEPINTVL, pack('i', $c{keepintvl})) or die "keepintvl: $!\\n" if $c{keepintvl};
    setsockopt($s, IPPROTO_TCP, TCP_KEEPCNT, pack('i', $c{keepcnt})) or die "keepcnt: $!\\n" if $c{keepcnt};
}
print STDERR "connected to $c{server}:$c{port}\\n";
while (defined(my $l = <$s>)) { }
print STDERR "server closed\\n";
'''
FEEDCONF = '''# feeder 설정
server = 127.0.0.1
port = PORT
keepalive = yes
# keepidle  = 마지막으로 주고받은 뒤 첫 탐지 패킷까지 쉬는 시간(초)
# keepintvl = 탐지 패킷 사이 간격(초)
# keepcnt   = 응답 없이 보낼 탐지 패킷 수
'''
S2 = (PRE + RND + "q=$((9500 + r % 100)); f=$(echo 300 420 600 900 | cut -d' ' -f$((r / 100 % 4 + 1))); d=$((f + 60 * (r / 400 % 3))); "
      + put('/srv/lab/quoted.pl', HOLD) + put('/srv/lab/feeder.pl', FEEDER) + put('/srv/lab/app.sh', app_sh('feeder'), '755') +
      put('/srv/lab/feeder.conf', FEEDCONF) + "sed -i \"s/PORT/$q/\" /srv/lab/feeder.conf; "
      "printf '방화벽: 아무것도 오가지 않은 TCP 연결은 %s초 뒤 표에서 지운다(알림 없이 버림).\\n"
      "요구: 시세 서버가 죽으면 마지막 통신 뒤 %s초 안에 feeder 가 알아채야 한다.\\n"
      "탐지 패킷 하나쯤 잃어도 끊지 않게 keepcnt 는 3 이상으로 한다.\\n' $f $d > /srv/lab/policy.txt; "
      "echo \"$q $f $d\" > /var/tmp/.lab_ka; "
      "perl /srv/lab/quoted.pl $q >/dev/null 2>&1 </dev/null & sleep 0.3; /srv/lab/app.sh start >/dev/null 2>&1; true")

# ss -o 의 keepalive 남은 시간(119min, 4min35sec, 58sec, 1.2sec, 300ms)을 초로
KA_LEFT = ("ss -tnoH state established \"( dport = :$1 )\" | sed -n 's/.*timer:(keepalive,\\([^,]*\\),.*/\\1/p' | "
           "awk '{ s = 0; t = $0; if (t ~ /min/) { split(t, a, \"min\"); s = a[1] * 60; t = a[2] } "
           "if (t ~ /ms$/) t = 0; else sub(/sec$/, \"\", t); print int(s + t) }'")
KV = "v() { sed -n \"s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\\([0-9]*\\).*/\\1/p\" /srv/lab/feeder.conf | tail -n 1; }; "

b.nt('방화벽이 끊기 전에 keepalive 가 돌게 하기',
     '`feeder` 는 시세 서버에 TCP 로 붙어 몇 시간씩 아무것도 받지 않고 기다리기도 합니다. 그 사이 방화벽이 유휴 연결을 조용히 지워, '
     '나중에 오는 시세를 못 받는 일이 생깁니다. 방화벽 규칙과 요구 사항은 `/srv/lab/policy.txt` 에 있습니다.\n\n'
     '설정에 `keepalive = yes` 는 이미 있는데도 막히지 않았습니다. 이 서버는 커널 기본값(`sysctl`)을 바꿀 수 없으니(직접 해 보세요), '
     '**feeder 의 소켓에만** keepalive 시간을 policy 에 맞게 주고(`/srv/lab/feeder.conf`) 다시 띄우세요(`/srv/lab/app.sh restart`).',
     '`ss -tno state established` 의 `timer:(keepalive,…)` 에 다음 탐지까지 남은 시간이 보입니다. 지금 값이 커널 기본 '
     '`net.ipv4.tcp_keepalive_time`(7200초)인지 보세요. 첫 탐지는 keepidle 이 방화벽 시간보다 짧아야 연결이 지워지기 전에 나가고, '
     '죽은 상대를 알아채기까지는 `keepidle + keepintvl × keepcnt` 초가 걸립니다(tcp(7)). 다시 띄운 뒤 타이머가 바뀌었는지 확인하세요.',
     "cat /srv/lab/policy.txt; ss -tno state established; sysctl -w net.ipv4.tcp_keepalive_time=300 || echo 'sysctl 은 막혀 있다'\n"
     "f=$(sed -n 's/^방화벽: .* \\([0-9]*\\)초 뒤.*/\\1/p' /srv/lab/policy.txt); d=$(sed -n 's/.*마지막 통신 뒤 \\([0-9]*\\)초 안에.*/\\1/p' /srv/lab/policy.txt)\n"
     "i=$((f - 60)); n=$(((d - i) / 3))\n"
     "printf 'keepidle = %s\\nkeepintvl = %s\\nkeepcnt = 3\\n' $i $n >> /srv/lab/feeder.conf\n"
     "/srv/lab/app.sh restart\nss -tno state established\n\n"
     "# TCP_KEEPIDLE·TCP_KEEPINTVL·TCP_KEEPCNT 는 그 소켓에만 적용되고 sysctl 의 tcp_keepalive_* 보다 우선한다\n"
     "# SO_KEEPALIVE 를 켜기만 하면 기본 7200초를 써서, 1시간 안팎으로 유휴 연결을 지우는 방화벽·NAT 뒤에서는 아무 도움이 되지 않는다",
     S2,
     [chk('설정 값이 policy 를 지킨다',
          'set -- $(cat /var/tmp/.lab_ka); f=$2; d=$3; ' + KV +
          'i=$(v keepidle); n=$(v keepintvl); c=$(v keepcnt); [ -n "$i" ] && [ -n "$n" ] && [ -n "$c" ] && '
          '[ "$i" -gt 0 ] && [ "$n" -gt 0 ] && [ "$i" -lt "$f" ] && [ "$c" -ge 3 ] && [ $((i + n * c)) -le "$d" ] && '
          'grep -q "^[[:space:]]*keepalive[[:space:]]*=[[:space:]]*yes" /srv/lab/feeder.conf'),
      chk('feeder 의 연결에 새 keepalive 시간이 적용됐다',
          'set -- $(cat /var/tmp/.lab_ka); ' + KV + 'i=$(v keepidle); n=$(v keepintvl); [ -n "$i" ] || exit 1; [ -n "$n" ] && [ "$n" -gt "$i" ] && i=$n; '
          '[ "$(ss -tnoH state established "( dport = :$1 )" | wc -l)" -eq 1 ] || exit 1; '
          't=$(' + KA_LEFT + '); [ -n "$t" ] && [ "$t" -le $((i + 1)) ]')])

# 3 UDP 수신 버퍼 넘침
COLL = '''#!/usr/bin/perl
# collector: 장비들이 UDP 로 보내는 로그를 한 줄씩 받아 처리하는 수집기
# 설정 /srv/lab/collector.conf (키 = 값)
#   port   = 받을 UDP 포트(127.0.0.1)
#   rcvbuf = 수신 버퍼 크기(바이트). SO_RCVBUF 소켓 옵션으로 준다
use strict; use Socket qw(:all); use IO::Socket::INET;
my $CONF = '/srv/lab/collector.conf';
''' + CONF_READ + '''my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $c{port}, Proto => 'udp') or die "bind: $!\\n";
setsockopt($s, SOL_SOCKET, SO_RCVBUF, pack('i', $c{rcvbuf})) or die "rcvbuf: $!\\n" if $c{rcvbuf};
print STDERR "listening on udp 127.0.0.1:$c{port} rcvbuf=$c{rcvbuf}\\n";
my $n = 0;
open my $z, '>', '/run/lab/collector.count'; print $z "0\n"; close $z;
while (defined $s->recv(my $m, 65535)) {
    $n++;
    open my $o, '>', '/run/lab/collector.count.tmp'; print $o "$n\\n"; close $o; rename '/run/lab/collector.count.tmp', '/run/lab/collector.count';
    select(undef, undef, undef, 0.002);   # 한 줄을 해석해 저장하는 데 2ms 쯤 걸린다
}
'''
BURST = '''#!/usr/bin/perl
# burst: 장비 묶음이 한꺼번에 보내는 로그를 흉내 낸다 (1000바이트 UDP 를 COUNT 개 몰아서)
use strict; use IO::Socket::INET;
my $s = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => PORT, Proto => 'udp') or die "$!\\n";
$s->send(sprintf('%-999s', "log $_") . "\\n") for 1 .. COUNT;
'''
SEND = "perl -MIO::Socket::INET -e '$s = IO::Socket::INET->new(PeerAddr => q(127.0.0.1), PeerPort => $ARGV[0], Proto => q(udp)) or die; $s->send(q(x) x 1000) for 1 .. $ARGV[1]'"
S3 = (PRE + RND + "u=$((5140 + r % 50)); n=$((100 + r / 50 % 61)); "
      + put('/srv/lab/collector.pl', COLL) + put('/srv/lab/app.sh', app_sh('collector'), '755') + put('/srv/lab/burst.pl', BURST) +
      "sed -i \"s/PORT/$u/; s/COUNT/$n/\" /srv/lab/burst.pl; printf 'port = %s\\nrcvbuf = 16384\\n' $u > /srv/lab/collector.conf; "
      "echo \"$u $n\" > /var/tmp/.lab_udp; md5sum /srv/lab/collector.pl | cut -d' ' -f1 > /var/tmp/.lab_coll_md5; "
      "/srv/lab/app.sh start >/dev/null 2>&1; sleep 0.3; perl /srv/lab/burst.pl; true")

b.nt('몰려오는 UDP 로그가 사라지는 수집기 고치기',
     '`collector` 는 장비들이 UDP 로 보내는 로그를 받습니다. 장비들은 로그를 모았다가 한꺼번에 보내는데(`perl /srv/lab/burst.pl` 이 한 번 몰아치기를 흉내 냅니다), '
     '수집기 쪽 줄 수(`/run/lab/collector.count`)가 보낸 것보다 적습니다. 보내는 쪽과 lo 에는 문제가 없습니다.\n\n'
     '줄이 어디서 사라지는지 커널 통계와 소켓 정보로 확인하고, `/srv/lab/collector.conf` 를 고쳐 **몰아치기 한 번(burst.pl 의 개수, 한 개 1000바이트)이 와도 하나도 잃지 않게** 하세요. '
     '메모리 정책상 `rcvbuf` 는 **1MiB(1048576) 이하**로 둡니다. collector.pl 은 고치지 않습니다.',
     '`nstat -az | grep -i udp` 의 `UdpRcvbufErrors`, `ss -uamn` 의 `skmem:(r…,rb…,…,d…)` 를 봅니다. `rb` 는 수신 버퍼 한도, `r` 은 지금 쌓인 양, `d` 는 버퍼가 차서 버린 개수입니다. '
     '`burst.pl` 을 돌리고 `r` 이 몇 개에 얼마나 늘었는지 보면 한 개가 버퍼에서 실제로 차지하는 크기(내용 1000바이트보다 큽니다)를 알 수 있습니다. '
     'SO_RCVBUF 로 준 값은 커널이 두 배로 잡고, `net.core.rmem_max` 에서 잘립니다.',
     "nstat -az | grep -i 'UdpInErrors\\|UdpRcvbufErrors'\nss -uamn\nperl /srv/lab/burst.pl; ss -uamn\n"
     "sed -i 's/^rcvbuf = .*/rcvbuf = 262144/' /srv/lab/collector.conf\n/srv/lab/app.sh restart\n"
     "perl /srv/lab/burst.pl; sleep 1; ss -uamn; cat /run/lab/collector.count\n\n"
     "# 이 컨테이너에서 lo 로 온 1000바이트 UDP 는 하나에 2304바이트를 차지했다. 16384 를 주면 rb 32768 이라 14개쯤만 들어간다\n"
     "# 262144 를 주면 rb 524288(rmem_max 가 212992 인 서버라면 425984)로 160개 몰아치기가 들어간다\n"
     "# 버린 데이터그램은 UdpRcvbufErrors·UdpInErrors 와 소켓의 d 로만 남고, 보낸 쪽은 오류를 받지 않는다",
     S3,
     [chk('수집기가 설정한 버퍼로 다시 떴고 rcvbuf 는 1MiB 이하다',
          'set -- $(cat /var/tmp/.lab_udp); c=$(sed -n "s/^[[:space:]]*rcvbuf[[:space:]]*=[[:space:]]*\\([0-9]*\\).*/\\1/p" /srv/lab/collector.conf | tail -n 1); '
          '[ -n "$c" ] && [ "$c" -le 1048576 ] || exit 1; m=$(cat /proc/sys/net/core/rmem_max); [ "$c" -gt "$m" ] && c=$m; '
          '[ "$(ss -uamnH "sport = :$1" | grep -o "rb[0-9]*" | head -n 1)" = "rb$((c * 2))" ] && '
          '[ "$(md5sum /srv/lab/collector.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_coll_md5)" ]'),
      chk('몰아치기 한 번을 하나도 잃지 않고 받는다',
          'set -- $(cat /var/tmp/.lab_udp); '
          'd0=$(ss -uamnH "sport = :$1" | sed -n "s/.*,d\\([0-9]*\\)).*/\\1/p" | head -n 1); [ -n "$d0" ] || exit 1; '
          'c0=$(cat /run/lab/collector.count 2>/dev/null || echo 0); ' + SEND + ' $1 $2; '
          'i=0; while [ $i -lt 40 ]; do c=$(cat /run/lab/collector.count 2>/dev/null || echo 0); [ $((c - c0)) -ge $2 ] && break; sleep 0.2; i=$((i + 1)); done; '
          'd1=$(ss -uamnH "sport = :$1" | sed -n "s/.*,d\\([0-9]*\\)).*/\\1/p" | head -n 1); [ "$d1" = "$d0" ] && [ $((c - c0)) -eq $2 ]')])

# 4 장치 하나의 ARP 요청 횟수·간격
S4 = (PRE + RND + "n=$((r % 200 + 20)); t=$(echo 200 500 | cut -d' ' -f$((r / 200 % 2 + 1))); w=$((2 + r / 600 % 3)); k=$((w * 1000 / t)); "
      "ip link add uplink0 type veth peer name sw0; ip link add mgmt0 type veth peer name mgmt0p; "
      "for d in uplink0 sw0 mgmt0 mgmt0p; do ip link set $d up; done; ip addr add 10.$n.0.1/24 dev uplink0; ip addr add 172.31.$n.1/24 dev mgmt0; "
      "printf 'uplink0 건너편의 무선 브리지 장비는 ARP 요청을 자주 놓치고 늦게 답한다.\\n"
      "uplink0 에서 이웃을 찾을 때는 브로드캐스트 ARP 요청을 %sms 간격으로 보내고, %s초 동안 답이 없을 때 포기하게 한다.\\n"
      "mgmt0 등 다른 장치는 지금 값 그대로 둔다.\\n' $t $w > /srv/lab/request.txt; "
      "echo \"$n $t $w $k\" > /var/tmp/.lab_arp; ip ntable show name arp_cache dev mgmt0 2>/dev/null | tr -s ' ' '\\n' | grep -A1 -x -e retrans -e mcast_probes | tr '\\n' ' ' > /var/tmp/.lab_arp_mgmt; true")

b.nt('ARP 를 자주 놓치는 장비 쪽만 더 오래 묻기',
     '`uplink0` 건너편 장비가 ARP 요청을 자주 놓쳐서, 리눅스가 몇 번 묻다가 금방 포기하고(이웃 상태 `FAILED`) 패킷을 버립니다. '
     '요구 사항은 `/srv/lab/request.txt` 에 있습니다. **uplink0 에서만** ARP 요청 간격과 횟수를 요구대로 바꾸세요. '
     '이 서버는 `/proc/sys` 가 읽기 전용이라 `sysctl` 로는 바뀌지 않습니다.',
     '장치별 이웃 표 값은 `ip ntable show name arp_cache dev 장치` 로 보고 `ip ntable change name arp_cache dev 장치 …` 로 바꿉니다(netlink 로 바꾸므로 sysctl 이 막혀도 됩니다). '
     '아직 MAC 을 모르는 이웃에는 `retrans`(ms) 간격으로 브로드캐스트 요청을 `mcast_probes` 번 보내고 포기합니다. sysctl 이름으로는 '
     '`net.ipv4.neigh.장치.retrans_time_ms`·`mcast_solicit` 입니다. 확인은 `tcpdump -ni sw0 arp` 를 띄워 두고 uplink0 쪽 없는 주소로 `ping -I uplink0` 하면 요청이 몇 번, 어떤 간격으로 나가는지 보입니다.',
     "cat /srv/lab/request.txt; ip ntable show name arp_cache dev uplink0\n"
     "t=$(sed -n 's/.*요청을 \\([0-9]*\\)ms 간격.*/\\1/p' /srv/lab/request.txt); w=$(sed -n 's/.*, \\([0-9]*\\)초 동안.*/\\1/p' /srv/lab/request.txt)\n"
     "ip ntable change name arp_cache dev uplink0 retrans $t mcast_probes $((w * 1000 / t))\n"
     "ip ntable show name arp_cache dev uplink0\n\n"
     "# 직접 세 보기 (마지막 요청 뒤 retrans 만큼 더 기다리고 FAILED 가 된다)\n"
     "a=$(ip -o -4 addr show dev uplink0 | awk '{print $4}' | cut -d/ -f1 | sed 's/\\.1$/.99/')\n"
     "timeout $((w + 2)) tcpdump -lni sw0 arp 2>/dev/null & sleep 0.5; ping -c1 -W1 -I uplink0 $a >/dev/null; wait; ip neigh show dev uplink0\n\n"
     "# 운영 서버라면 같은 값을 /etc/sysctl.d/ 의 net.ipv4.neigh.uplink0.retrans_time_ms·mcast_solicit 로 남겨 재부팅 뒤에도 유지한다\n"
     "# ucast_probes 는 이미 MAC 을 아는 이웃을 다시 확인할 때(PROBE) 유니캐스트로 묻는 횟수라 처음 찾을 때의 횟수와는 다르다",
     S4,
     [chk('uplink0 의 retrans·mcast_probes 가 요구와 같다',
          'set -- $(cat /var/tmp/.lab_arp); o=$(ip ntable show name arp_cache dev uplink0 2>/dev/null); '
          'x=$(echo "$o" | sed -n "s/.* retrans \\([0-9]*\\) .*/\\1/p"); [ -n "$x" ] && [ $((x - $2)) -le 10 ] && [ $(($2 - x)) -le 10 ] && echo "$o" | grep -q " mcast_probes $4 "'),
      chk('uplink0 에서 실제로 그 간격·횟수로 묻고 포기한다',
          'set -- $(cat /var/tmp/.lab_arp); a=10.$1.0.$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 150 + 100 )); '
          'ip neigh flush dev uplink0 2>/dev/null; f=/tmp/.arpcap.$$; : > $f; '
          'timeout $(($3 + 2)) tcpdump -lni sw0 arp > $f 2>/dev/null & sleep 0.5; ping -c1 -W1 -I uplink0 $a >/dev/null 2>&1; wait; '
          'k=$(grep -c "who-has $a tell" $f); rm -f $f; [ "$k" -eq "$4" ] && ip neigh show dev uplink0 | grep -q "^$a .*FAILED"'),
      chk('다른 장치(mgmt0)의 값은 그대로다',
          """[ -s /var/tmp/.lab_arp_mgmt ] && [ "$(ip ntable show name arp_cache dev mgmt0 2>/dev/null | tr -s ' ' '\\n' | grep -A1 -x -e retrans -e mcast_probes | tr '\\n' ' ')" = "$(cat /var/tmp/.lab_arp_mgmt)" ]""")])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /var/log/vipd.log

# 프로그램 머리의 설명에서 '없는 주소에도 bind' 를 허용하는 키를 찾는다
head -6 /srv/lab/vipd.pl

echo 'freebind = yes' >> /srv/lab/vipd.conf
/srv/lab/app.sh restart
ss -tlnp

# 같은 일을 서버 전체에 켜는 것이 sysctl net.ipv4.ip_nonlocal_bind 다. 서버의 모든 프로그램에 적용되므로 필요한 서비스에만 켜려면 소켓 옵션이 낫다. systemd 소켓 단위(.socket)에서는 FreeBind=yes 가 같은 옵션이다''',
    2: '''cat /srv/lab/policy.txt
# timer:(keepalive, ...) 에 남은 시간이 7200초 가까이로 보인다
ss -tno state established

''' + EX + '''# 지킬 것은 두 가지다: keepidle 은 방화벽 시간보다 짧게, keepidle + keepintvl × keepcnt 는 알아채야 하는 시간 이하로
# 예를 들어 방화벽이 600초 뒤에 지우고 600초 안에 알아채야 한다면 480 + 40 × 3 = 600초로 맞출 수 있다
echo 'keepidle = 480' >> /srv/lab/feeder.conf
echo 'keepintvl = 40' >> /srv/lab/feeder.conf
echo 'keepcnt = 3' >> /srv/lab/feeder.conf

/srv/lab/app.sh restart
ss -tno state established

# TCP_KEEPIDLE·TCP_KEEPINTVL·TCP_KEEPCNT 는 그 소켓에만 적용되고 sysctl 의 tcp_keepalive_* 보다 우선한다. SO_KEEPALIVE 를 켜기만 하면 기본 7200초를 써서, 1시간 안팎으로 유휴 연결을 지우는 방화벽·NAT 뒤에서는 아무 도움이 되지 않는다''',
    4: '''cat /srv/lab/request.txt
ip ntable show name arp_cache dev uplink0

''' + EX + '''# 500ms 간격으로 4초 동안이면 4000 ÷ 500 = 8번이다. retrans 가 간격(ms), mcast_probes 가 횟수다
ip ntable change name arp_cache dev uplink0 retrans 500 mcast_probes 8
ip ntable show name arp_cache dev uplink0

# 운영 서버라면 같은 값을 /etc/sysctl.d/ 의 net.ipv4.neigh.uplink0.retrans_time_ms·mcast_solicit 로 남겨 재부팅 뒤에도 유지한다. ucast_probes 는 이미 MAC 을 아는 이웃을 다시 확인할 때(PROBE) 유니캐스트로 묻는 횟수라 처음 찾을 때의 횟수와는 다르다''',
})

if __name__ == '__main__':
    preview(b)
