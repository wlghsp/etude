import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1287: 네트워크 단원 69(소켓·ARP·브리지·터널) 실습 4 — 단원 69 는 실습 24.6% 로 네트워크에서 가장 낮다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 단원 69 전부 — 760(127.0.0.1 바인드·TIME_WAIT 재시작·죽은 유닉스 소켓·accept 대기열·/proc/net/tcp·같은 MAC 다른 IP·fdb 이동·GRE key),
#   880(UDP 포트 찾기·보내기·고정 MAC·바뀐 MAC replace·FAILED 이웃), 983(유닉스 소켓 권한), 1142(IP_FREEBIND·소켓별 keepalive·UDP 수신 버퍼·ip ntable ARP 재시도),
#   1250(SO_REUSEPORT·연결된 UDP 의 ECONNREFUSED·SO_BINDTODEVICE·abstract 유닉스 소켓), 616(VXLAN·WireGuard MTU), 퀴즈 466~472.
#   단원 밖: 565(TCP 상태·CLOSE_WAIT 정리), 980(LISTEN Recv-Q·Send-Q·대기열 넘침·TIME-WAIT 재사용), 982(손실·재전송 간격이 늘어나는 것 관찰),
#   617(arping 로그에서 중복 IP 읽기), 804(SO_LINGER 는 실패 모습 재료로만), 1134(ss -K), 591(gratuitous ARP 개념).
#   그래서 brief 의 후보 가운데 TIME_WAIT·대기열 넘침·CLOSE-WAIT·고정 이웃·FAILED 는 이미 있어 빼고, 겹치지 않는 넷을 골랐다:
#   1) 멀티캐스트 수신 소켓이 그룹에 엉뚱한 장치로 가입(IP_ADD_MEMBERSHIP 의 장치 주소, ip maddr, tcpdump 의 IGMP 보고)
#   2) 응답 없는 상대에게 보낸 데이터가 매달릴 때 TCP_USER_TIMEOUT 으로 예비로 넘어가기(keepalive 는 미확인 데이터가 있으면 안 도와준다)
#   3) 같은 IP 에 두 MAC 이 답하는 것을 tcpdump -e 로 잡고, 고정 항목 대신 nft arp 표로 그 MAC 의 ARP 만 막기
#   4) 옮긴 서버 주소 하나만 ip neigh add proxy 로 대신 답하기(장치 전체 proxy_arp 대신)
#   grep(new_sets·migrations·02_content_snapshot): 'ip maddr'·IP_ADD_MEMBERSHIP·USER_TIMEOUT·'table arp'·'ether saddr'·'arp saddr'·'ip neigh add proxy'·
#   'neigh show proxy'·'tcpdump -e' 모두 0건. '프록시 ARP' 는 760 의 설명 한 줄(의심 사례)과 퀴즈 468 뿐. IGMP 는 브리지 mdb 퀴즈(469·471)뿐.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN·NET_RAW, 네트워크 none). veth 만 쓴다. /proc/sys 는 읽기 전용이라 sysctl 대신 소켓 옵션·netlink(ip neigh)를 쓴다.
#   시험 컨테이너에서 gre·ipip·dummy 는 "Unknown device type", bridge·vxlan 은 만들어졌지만 운영 호스트에 모듈이 있는지 모르고
#   (dummy 에서 겪은 일, spec_linux_net_sandbox.md) 새 모듈 자동 적재는 학습자 샌드박스 권한 확대라 쓰지 않았다.
#   python3·arping·socat 없음. perl 5.34 로 AF_PACKET 소켓을 열어 "옆 장비"(ARP 응답기·ARP 를 묻는 장비·멀티캐스트 송신기)를 흉내 낸다.
#   시험 컨테이너에서 확인한 것:
#   - 그룹 가입 주소 0.0.0.0 이면 기본 경로 장치(eth1)에 가입하고 다른 장치로 들어온 그룹 패킷은 받지 못했다. 장치 주소를 주면 그 장치에 가입,
#     tcpdump 에 "igmp v3 report" 가 보이고 패킷을 받았다.
#   - 상대 쪽 INPUT 에서 버리면 ss -o 가 timer:(on,...) 로 재전송을 보이며 Send-Q 가 쌓인다. user_timeout 3000 이면 약 4초 뒤 다음 쓰기가
#     "Connection timed out" 으로 실패했다. keepalive(1초·1초·2회)만으로는 8초 동안 넘어가지 않았다. OUTPUT 에서 버리면 timer:(persist) 로 보여 INPUT 을 쓴다.
#   - 두 MAC 이 같은 IP 에 답하면 이웃 표에는 먼저 온 답이 들어갔다. nft 의 arp 표(hook input)에 ether saddr 규칙을 넣을 수 있었다.
#   - ip neigh add proxy 주소 dev lan0 뒤 lan0 쪽에서 물으면 lan0 의 MAC 으로 답했다(그 주소로 가는 경로가 다른 장치 rack2 일 때).
#     커널은 포워딩이 켜진 장치에서만 프록시 답을 한다. 시험 컨테이너는 ip_forward=1(호스트 값을 물려받음). 운영 호스트도 도커라 1 이어야 하지만 배포 후 확인한다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). PID 1 이 sleep 이라 죽인 프로세스가 좀비로 남으니 살아 있는지는 ss 로 본다.


def b64(s):
    return base64.b64encode(s.encode()).decode()


def put(path, text, mode='644'):
    return f"echo {b64(text)} | base64 -d > {path}; chmod {mode} {path}; "


RND = "r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); "
# 앞 문제의 프로세스·장치·lo 의 주소·이 세트의 iptables 규칙·arp 표를 치우고 시작한다
PRE = ("for p in $(pgrep -x perl); do kill $p 2>/dev/null; done; "
       "for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "ip link set lo up; for a in $(ip -o -4 addr show dev lo | awk '$4 !~ /^127\\./ {print $4}'); do ip addr del $a dev lo; done; "
       "iptables -S INPUT | grep -- '--comment lab1287' | sed 's/^-A //' | while read -r x; do iptables -D $x; done; "
       "for t in $(nft list tables arp 2>/dev/null | awk '{print $3}'); do nft delete table arp $t; done; "
       "rm -rf /srv/lab /run/lab /var/tmp/.lab_* /var/log/mcrecv.log /var/log/pusher.log; mkdir -p /srv/lab /run/lab; umask 022; ")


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

# AF_PACKET 소켓을 장치에 묶는 공통 부분 (옆 장비 흉내용)
PKT = '''sub ifinfo { my $d = shift; open my $f, "/sys/class/net/$d/ifindex" or die "no device $d\\n"; my $i = <$f>; chomp $i;
  open my $g, "/sys/class/net/$d/address" or die; my $m = <$g>; chomp $m; return ($i, $m) }
sub mac { pack 'H12', join '', split /:/, shift }
sub pktsock { my ($idx, $proto) = @_; socket(my $s, 17, SOCK_RAW, unpack('v', pack('n', $proto))) or die "packet socket: $!\\n";
  bind($s, pack('S n i S C C a8', 17, $proto, $idx, 0, 0, 0, '')) or die "bind: $!\\n"; return $s }
'''

b = SetBuilder(1287, '소켓·ARP 실습: 멀티캐스트 가입 장치, 응답 없는 상대와 TCP_USER_TIMEOUT, 같은 IP 에 답하는 두 MAC, 주소 하나만 프록시 ARP',
               '소켓과 ARP 가 실제로 어떻게 움직이는지 네 장면에서 다룹니다. 멀티캐스트를 엉뚱한 장치에서 기다리는 수신기를 고치고, '
               '죽은 상대에게 보낸 데이터가 몇 분씩 매달리지 않게 하고, 같은 IP 에 답하는 침입 장비를 잡아 막고, 옮긴 서버 주소 하나에만 대신 답합니다.',
               'linux-net', '네트워크', 69, 0, '📡',
               [{"title": "ip(7): IP_ADD_MEMBERSHIP", "url": "https://man7.org/linux/man-pages/man7/ip.7.html"},
                {"title": "tcp(7): TCP_USER_TIMEOUT", "url": "https://man7.org/linux/man-pages/man7/tcp.7.html"},
                {"title": "ip-neighbour(8): proxy", "url": "https://man7.org/linux/man-pages/man8/ip-neighbour.8.html"},
                {"title": "nft(8): ARP 표", "url": "https://www.netfilter.org/projects/nftables/manpage.html"}], 1287)
b.use_case = '멀티캐스트 시세·영상이 안 들어오거나, 상대 서버가 죽었는데 몇 분씩 못 알아채거나, 같은 IP 를 쓰는 장비로 통신이 오락가락하거나, 서버를 옮긴 뒤 옛 장비가 못 찾을 때 써요.'

# 1 멀티캐스트 가입 장치
MCRECV = '''#!/usr/bin/perl
# mcrecv: 멀티캐스트로 오는 시세를 받아 받은 개수를 /run/lab/mcrecv.count 에 적는 수신기
# 설정 /srv/lab/mcrecv.conf (키 = 값)
#   group = 받을 멀티캐스트 그룹 주소
#   port  = UDP 포트
#   iface = 그룹에 가입할 장치의 IPv4 주소 (IP_ADD_MEMBERSHIP 의 imr_interface. 0.0.0.0 이면 커널이 고른다)
use strict; use Socket qw(:DEFAULT IPPROTO_IP IP_ADD_MEMBERSHIP);
my $CONF = '/srv/lab/mcrecv.conf';
''' + CONF_READ + '''my $ifa = $c{iface} // '0.0.0.0';
socket(my $s, PF_INET, SOCK_DGRAM, 0) or die "socket: $!\\n";
setsockopt($s, SOL_SOCKET, SO_REUSEADDR, pack('i', 1));
bind($s, pack_sockaddr_in($c{port}, INADDR_ANY)) or die "bind :$c{port}: $!\\n";
my $ia = inet_aton($ifa) or die "bad iface $ifa\\n";
setsockopt($s, IPPROTO_IP, IP_ADD_MEMBERSHIP, pack('a4 a4', inet_aton($c{group}), $ia)) or die "join $c{group} (iface $ifa): $!\\n";
print STDERR "joined $c{group} (iface $ifa), listening on udp :$c{port}\\n";
my $n = 0;
sub put_count { open my $o, '>', '/run/lab/mcrecv.count.tmp' or return; print $o "$n\\n"; close $o; rename '/run/lab/mcrecv.count.tmp', '/run/lab/mcrecv.count' }
put_count();
while (defined recv($s, my $m, 2000, 0)) { $n++; put_count() }
'''
# 시세 회선 흉내: 장치 IF 로 그룹 G:P 의 UDP 를 간격마다 보낸다(N=0 이면 끝없이)
FEED = '''use strict; use Socket;
''' + PKT + '''my ($if, $src, $grp, $port, $n, $gap) = @ARGV;
my ($idx, $mm) = ifinfo($if); my $s = pktsock($idx, 0x0800);
my @o = split /\\./, $grp; my $dmac = pack('C6', 1, 0, 0x5e, $o[1] & 0x7f, $o[2], $o[3]);
sub cks { my $sum = 0; $sum += $_ for unpack 'n*', shift; $sum = ($sum >> 16) + ($sum & 0xffff) while $sum >> 16; return ~$sum & 0xffff }
for (my $i = 1; !$n || $i <= $n; $i++) {
  my $data = "tick $i\\n"; my $ul = 8 + length $data;
  my $ip = pack('C C n n n C C n a4 a4', 0x45, 0, 20 + $ul, $i & 0xffff, 0, 4, 17, 0, inet_aton($src), inet_aton($grp));
  substr($ip, 10, 2) = pack('n', cks($ip));
  send($s, $dmac . mac($mm) . pack('n', 0x0800) . $ip . pack('n n n n', 40000, $port, $ul, 0) . $data, 0);
  select(undef, undef, undef, $gap);
}
'''
S1 = (PRE + RND + "n=$((80 + r % 60)); g=\"239.$((r % 200 + 20)).$((r / 200 % 250)).$((r % 7 + 1))\"; p=$((5000 + r / 50 % 900)); "
      "ip link add svc0 type veth peer name svc0p; ip link add feed0 type veth peer name feed0p; "
      "for d in svc0 svc0p feed0 feed0p; do ip link set $d up; done; "
      "ip addr add 10.60.0.1/24 dev svc0; ip route add default via 10.60.0.254 dev svc0; ip addr add 10.$n.0.1/24 dev feed0; "
      + put('/srv/lab/mcrecv.pl', MCRECV) + put('/srv/lab/app.sh', app_sh('mcrecv'), '755') + put('/var/tmp/.lab_feed.pl', FEED) +
      "printf 'group = %s\\nport = %s\\niface = 0.0.0.0\\n' $g $p > /srv/lab/mcrecv.conf; "
      "printf '망 구성\\n- svc0: 서비스망(기본 경로가 이쪽)\\n- feed0: 시세 전용망. 거래소 회선이 시세를 멀티캐스트(그룹 %s, UDP %s)로 이 망에 뿌린다\\n"
      "기본 경로는 서비스가 쓰고 있으니 바꾸지 않는다.\\n' $g $p > /srv/lab/README; "
      "echo \"$n $g $p\" > /var/tmp/.lab_mc; ip route show default > /var/tmp/.lab_mc_route; "
      "setsid perl /var/tmp/.lab_feed.pl feed0p 10.$n.0.50 $g $p 0 0.4 >/dev/null 2>&1 </dev/null & "
      "/srv/lab/app.sh start >/dev/null 2>&1; true")

b.nt('시세 멀티캐스트를 못 받는 수신기',
     '`mcrecv` 는 거래소 회선이 멀티캐스트로 뿌리는 시세를 받는 수신기입니다(받은 개수는 `/run/lab/mcrecv.count`). '
     '떠 있고 오류도 없는데 개수가 0 에서 움직이지 않습니다. 망 구성은 `/srv/lab/README`, 설정은 `/srv/lab/mcrecv.conf` 에 있습니다.\n\n'
     '수신기 설정을 고쳐 **시세 전용망(`feed0`)에서 그룹에 가입해 시세를 받게** 하세요. **기본 경로는 그대로** 둡니다.',
     '먼저 `tcpdump -ni feed0 udp` 로 시세가 이 서버까지 오는지 봅니다. 장치에 그룹 패킷이 와도, 그 **장치에서** 그룹에 가입한 소켓이 없으면 커널이 버립니다. '
     '`ip maddr show` 는 장치마다 가입한 그룹을 보여 줍니다. 가입할 장치는 소켓 옵션 `IP_ADD_MEMBERSHIP` 의 장치 주소로 정하는데, '
     '`0.0.0.0` 이면 커널이 그룹 주소로 가는 경로를 보고 고릅니다. 고친 뒤 `tcpdump -ni feed0 igmp` 를 켜 두고 다시 시작하면 가입 보고가 나가는 것도 보입니다.',
     "cat /srv/lab/README /srv/lab/mcrecv.conf; tail -n 2 /var/log/mcrecv.log; cat /run/lab/mcrecv.count\n"
     "timeout 2 tcpdump -ni feed0 udp\n"
     "ip maddr show | grep -B4 \"$(sed -n 's/^group = //p' /srv/lab/mcrecv.conf)\"\n"
     "a=$(ip -4 -o addr show dev feed0 | awk '{print $4}' | cut -d/ -f1); echo $a\n"
     "sed -i \"s/^iface = .*/iface = $a/\" /srv/lab/mcrecv.conf\n"
     "/srv/lab/app.sh restart\nip maddr show dev feed0\nsleep 2; cat /run/lab/mcrecv.count\n\n"
     "# 0.0.0.0 이면 그룹으로 가는 경로(여기서는 기본 경로)의 장치 svc0 에 가입해, feed0 로 오는 시세는 받는 소켓이 없어 버려졌다\n"
     "# iface 를 그대로 두고 'ip route add 그룹/32 dev feed0' 로 경로를 줘도 feed0 에 가입한다. 장치에 묶으면 경로가 바뀌어도 흔들리지 않는다",
     S1,
     [chk('수신기가 feed0 에서 그룹에 가입했다',
          'set -- $(cat /var/tmp/.lab_mc); ip maddr show dev feed0 | awk -v g="$2" \'$1 == "inet" && $2 == g {f = 1} END {exit !f}\''),
      chk('시세가 실제로 들어와 개수가 는다',
          'set -- $(cat /var/tmp/.lab_mc); c0=$(cat /run/lab/mcrecv.count 2>/dev/null || echo 0); '
          'perl /var/tmp/.lab_feed.pl feed0p 10.$1.0.50 $2 $3 5 0.05 >/dev/null 2>&1; i=0; '
          'while [ $i -lt 15 ]; do c=$(cat /run/lab/mcrecv.count 2>/dev/null || echo 0); [ "$c" -ge $((c0 + 3)) ] && exit 0; sleep 0.2; i=$((i + 1)); done; exit 1'),
      chk('기본 경로는 그대로다', '[ "$(ip route show default)" = "$(cat /var/tmp/.lab_mc_route)" ]')])

# 2 TCP_USER_TIMEOUT
PUSHER = '''#!/usr/bin/perl
# pusher: 주문 이벤트를 소비자에게 TCP 로 0.2초마다 보낸다. 보내기가 실패하면 다른 소비자로 넘어간다(주 -> 예비 -> 주 ...)
# 설정 /srv/lab/pusher.conf (키 = 값)
#   primary, standby = 주·예비 소비자 주소
#   port             = 소비자 TCP 포트
#   keepalive        = yes | no   (SO_KEEPALIVE)
#   keepidle, keepintvl, keepcnt = TCP_KEEPIDLE(초) · TCP_KEEPINTVL(초) · TCP_KEEPCNT(회)
#   user_timeout_ms  = TCP_USER_TIMEOUT (밀리초. 0 이면 옵션을 주지 않아 커널의 재전송 한도를 따른다)
use strict; use Socket qw(:DEFAULT IPPROTO_TCP); use POSIX qw(strftime);
use constant { TCP_KEEPIDLE => 4, TCP_KEEPINTVL => 5, TCP_KEEPCNT => 6, TCP_USER_TIMEOUT => 18 };
my $CONF = '/srv/lab/pusher.conf';
''' + CONF_READ + '''$SIG{PIPE} = 'IGNORE';
sub logm { print STDERR strftime('%H:%M:%S ', localtime), @_, "\\n" }
my $i = 0;
while (1) {
  for my $role ('primary', 'standby') {
    my $a = $c{$role};
    socket(my $s, PF_INET, SOCK_STREAM, 0) or die "socket: $!\\n";
    if (($c{keepalive} // 'no') eq 'yes') {
      setsockopt($s, SOL_SOCKET, SO_KEEPALIVE, pack('i', 1));
      setsockopt($s, IPPROTO_TCP, TCP_KEEPIDLE, pack('i', $c{keepidle})) if $c{keepidle};
      setsockopt($s, IPPROTO_TCP, TCP_KEEPINTVL, pack('i', $c{keepintvl})) if $c{keepintvl};
      setsockopt($s, IPPROTO_TCP, TCP_KEEPCNT, pack('i', $c{keepcnt})) if $c{keepcnt};
    }
    if ($c{user_timeout_ms}) { setsockopt($s, IPPROTO_TCP, TCP_USER_TIMEOUT, pack('I', $c{user_timeout_ms})) or die "user_timeout: $!\\n" }
    unless (connect($s, pack_sockaddr_in($c{port}, inet_aton($a)))) { logm("connect $role $a:$c{port}: $!"); sleep 1; next }
    logm("connected to $role $a:$c{port}");
    while (1) {
      $i++;
      unless (defined syswrite($s, "order-event $i " . ('x' x 200) . "\\n")) { logm("send to $role $a failed: $!"); last }
      select(undef, undef, undef, 0.2);
    }
    close $s;
  }
}
'''
CONSUMER = '''use strict; use Socket;
my ($a, $p) = @ARGV; $SIG{CHLD} = 'IGNORE';
socket(my $l, PF_INET, SOCK_STREAM, 0) or die; setsockopt($l, SOL_SOCKET, SO_REUSEADDR, pack('i', 1));
bind($l, pack_sockaddr_in($p, inet_aton($a))) or die "bind: $!\\n"; listen($l, 64);
while (accept(my $c, $l)) { if (!fork) { close $l; 1 while sysread($c, my $b, 65536); exit } close $c }
'''
BH = '''#!/bin/sh
# 사용법: blackhole.sh on|off
#   on : 주 소비자가 전원이 나간 것처럼 아무 응답도 하지 않게 한다(그쪽 TCP 포트로 가는 패킷을 INPUT 에서 버린다)
#   off: 되돌린다
set -- "$1" $(cat /var/tmp/.lab_ut)
R="INPUT -d $2 -p tcp --dport $4 -m comment --comment lab1287 -j DROP"
while iptables -D $R 2>/dev/null; do :; done
[ "$1" = on ] && iptables -I $R
iptables -S INPUT | grep -c lab1287 | sed 's/^/blackhole rules: /'
'''
S2 = (PRE + RND + "p=$((7000 + r % 900)); L=$((3 + r / 900 % 2)); "
      "ip addr add 10.50.0.2/32 dev lo; ip addr add 10.50.0.3/32 dev lo; "
      + put('/srv/lab/pusher.pl', PUSHER) + put('/srv/lab/app.sh', app_sh('pusher'), '755') + put('/var/tmp/.lab_consumer.pl', CONSUMER)
      + put('/srv/lab/blackhole.sh', BH, '755') + put('/var/tmp/.lab_bh.sh', BH, '755') +
      "printf 'primary = 10.50.0.2\\nstandby = 10.50.0.3\\nport = %s\\nkeepalive = yes\\nkeepidle = 1\\nkeepintvl = 1\\nkeepcnt = 2\\nuser_timeout_ms = 0\\n' $p > /srv/lab/pusher.conf; "
      "printf '장애 조치 요구 사항\\n- 주 소비자가 응답 없이 멈추면(전원 나감·회선 끊김) 보낸 이벤트가 확인되지 않은 지 %s초 안에 예비 소비자로 넘어가야 한다.\\n"
      "- 잠깐 밀린 것으로 넘어가면 안 되니 2초보다 짧게 잡지 않는다.\\n"
      "- 지난번 장애 뒤 keepalive 를 1초 간격으로 켰지만 여전히 넘어가지 않았다.\\n"
      "- 시험: /srv/lab/blackhole.sh on 이 주 소비자를 멈춘 것처럼 만든다. 끝나면 off.\\n' $L > /srv/lab/policy.txt; "
      "echo \"10.50.0.2 10.50.0.3 $p $L\" > /var/tmp/.lab_ut; md5sum /srv/lab/pusher.pl | cut -d' ' -f1 > /var/tmp/.lab_ut_md5; "
      "setsid perl /var/tmp/.lab_consumer.pl 10.50.0.2 $p >/dev/null 2>&1 </dev/null & setsid perl /var/tmp/.lab_consumer.pl 10.50.0.3 $p >/dev/null 2>&1 </dev/null & "
      "sleep 0.3; /srv/lab/app.sh start >/dev/null 2>&1; true")

# 주 소비자를 멈추고 예비로 넘어가는지 본다(시작할 때 pusher 를 다시 띄워 주 소비자에 붙게 하고, 끝나면 멈춤을 푼다)
FAILOVER = ('set -- $(cat /var/tmp/.lab_ut); sh /var/tmp/.lab_bh.sh off >/dev/null; /srv/lab/app.sh restart >/dev/null 2>&1; i=0; '
            'until ss -Htn state established "( dst $1 and dport = :$3 )" | grep -q .; do i=$((i + 1)); [ $i -gt 20 ] && exit 1; sleep 0.1; done; '
            'sh /var/tmp/.lab_bh.sh on >/dev/null; ok=1; i=0; '
            'while [ $i -lt 40 ]; do if ss -Htn state established "( dst $2 and dport = :$3 )" | grep -q .; then ok=0; break; fi; sleep 0.2; i=$((i + 1)); done; '
            'sh /var/tmp/.lab_bh.sh off >/dev/null; [ $ok -eq 0 ]')

b.nt('죽은 상대에게 보낸 데이터가 몇 분씩 매달린다',
     '`pusher` 는 주문 이벤트를 주 소비자에게 TCP 로 계속 보내고, 보내기가 실패하면 예비 소비자로 넘어갑니다. '
     '그런데 주 소비자 서버가 전원이 나가면 pusher 는 몇 분이 지나도 넘어가지 않고 이벤트를 쌓기만 합니다. '
     '요구 사항과 시험 방법은 `/srv/lab/policy.txt`, 설정은 `/srv/lab/pusher.conf`, 로그는 `/var/log/pusher.log` 입니다.\n\n'
     '설정을 고쳐 **요구 사항의 시간 안에 예비 소비자로 넘어가게** 하세요. 소비자 주소·포트와 `pusher.pl` 은 그대로 둡니다. 시험이 끝나면 `blackhole.sh off` 로 되돌립니다.',
     '`blackhole.sh on` 뒤 `ss -tno state established` 를 몇 번 보세요. 주 소비자 쪽 연결의 Send-Q 가 늘고 `timer:(on,...)` 의 재전송이 이어집니다. '
     '보낸 데이터가 확인을 못 받는 동안에는 keepalive 가 할 일이 없습니다(keepalive 는 주고받을 것이 없는 연결을 살피는 기능입니다). '
     '커널은 재전송을 기본 한도까지 되풀이하는데, 이 한도는 보통 몇 분입니다. 소켓 하나에 "확인 못 받은 상태가 이만큼 이어지면 연결을 끊어라" 를 거는 옵션이 '
     '`TCP_USER_TIMEOUT`(tcp(7))입니다. 설정을 바꾼 뒤에는 다시 시작해야 새 소켓에 반영됩니다.',
     "cat /srv/lab/policy.txt /srv/lab/pusher.conf; tail -n 3 /var/log/pusher.log\n"
     "p=$(sed -n 's/^port = //p' /srv/lab/pusher.conf)\n"
     "/srv/lab/blackhole.sh on; sleep 3; ss -tno state established \"( dport = :$p )\"; tail -n 2 /var/log/pusher.log; /srv/lab/blackhole.sh off\n"
     "L=$(sed -n 's/.*지 \\([0-9]*\\)초 안에.*/\\1/p' /srv/lab/policy.txt)\n"
     "sed -i \"s/^user_timeout_ms = .*/user_timeout_ms = $((L * 1000))/\" /srv/lab/pusher.conf\n"
     "/srv/lab/app.sh restart\n"
     "/srv/lab/blackhole.sh on; sleep $((L + 2)); ss -tno state established \"( dport = :$p )\"; tail -n 3 /var/log/pusher.log; /srv/lab/blackhole.sh off\n\n"
     "# 로그에 'send to primary ... failed: Connection timed out' 뒤 'connected to standby' 가 찍힌다\n"
     "# keepalive 는 그대로 둬도 된다. 데이터가 오가지 않는 조용한 연결이 끊긴 것은 keepalive 가, 보낸 데이터가 매달린 것은 user timeout 이 잡는다\n"
     "# 너무 짧게 잡으면 잠깐의 혼잡이나 상대의 GC 멈춤에도 연결을 끊고 넘어간다",
     S2,
     [chk('user_timeout_ms 가 요구 범위(2초 이상, 요구 시간 이하)다',
          'set -- $(cat /var/tmp/.lab_ut); '
          'v=$(sed -n "s/^[[:space:]]*user_timeout_ms[[:space:]]*=[[:space:]]*\\([0-9]*\\).*/\\1/p" /srv/lab/pusher.conf | tail -n 1); '
          '[ -n "$v" ] && [ "$v" -ge 2000 ] && [ "$v" -le $(($4 * 1000)) ]'),
      chk('주 소비자가 멈추면 예비 소비자로 넘어간다', FAILOVER),
      chk('소비자 주소·포트와 pusher.pl 은 그대로다',
          'set -- $(cat /var/tmp/.lab_ut); grep -q "^primary = $1\\$" /srv/lab/pusher.conf && grep -q "^standby = $2\\$" /srv/lab/pusher.conf && '
          'grep -q "^port = $3\\$" /srv/lab/pusher.conf && [ "$(md5sum /srv/lab/pusher.pl | cut -d" " -f1)" = "$(cat /var/tmp/.lab_ut_md5)" ]')])

# 3 같은 IP 에 답하는 두 MAC
# 같은 구간의 장비들 흉내: lan0p 에서 ARP 요청을 받아 IP=MAC 표대로 답한다. MAC 이 둘이면(정상,침입) 70% 는 침입 장비가 먼저 답한다
LAN = '''use strict; use Socket;
''' + PKT + '''my ($if, @m) = @ARGV; my %t; for (@m) { my ($ip, $macs) = split /=/; $t{$ip} = [split /,/, $macs] }
my ($idx) = ifinfo($if); my $s = pktsock($idx, 0x0806);
while (1) {
  my $p = ''; defined recv($s, $p, 1500, 0) or next; next if length($p) < 42;
  my ($src, $et, $op, $sha, $spa, $tpa) = unpack 'x6 a6 n x6 n a6 a4 x6 a4', $p;
  next unless $et == 0x0806 && $op == 1; my $l = $t{inet_ntoa($tpa)} or next;
  my @a = @$l; @a = reverse @a if @a > 1 && rand() < 0.7;
  for my $m (@a) { send($s, $src . mac($m) . pack('n n n C C n', 0x0806, 1, 0x0800, 6, 4, 2) . mac($m) . $tpa . $sha . $spa, 0) }
}
'''
S3 = (PRE + RND +
      "hx() { od -An -N1 -tx1 /dev/urandom | tr -d ' '; }; "
      "G=02:1a:$(hx):$(hx):$(hx):01; GB=02:1a:$(hx):$(hx):$(hx):02; I=02:7c:$(hx):$(hx):$(hx):$(hx); H1=02:30:$(hx):$(hx):$(hx):10; H2=02:30:$(hx):$(hx):$(hx):11; "
      "pr=$((30 + r % 60)); "
      "ip link add lan0 type veth peer name lan0p; ip link set lan0 up; ip link set lan0p up; ip addr add 10.60.0.1/24 dev lan0; "
      + put('/var/tmp/.lab_lan.pl', LAN) +
      "printf '# 이름                IP            MAC\\n"
      "gw-a(keepalived MASTER) 10.60.0.254  %s\\n"
      "gw-b(keepalived BACKUP) 10.60.0.253  %s\\n"
      "app1                    10.60.0.10   %s\\n"
      "app2                    10.60.0.11   %s\\n"
      "prn-3f                  10.60.0.%s   %s\\n"
      "# prn-3f 는 3층 프린터다.\\n"
      "# 게이트웨이 10.60.0.254 는 keepalived 가 지키는 주소라 장애 때 gw-b 가 넘겨받으면 MAC 이 gw-b 의 것으로 바뀐다(gratuitous ARP 로 알린다).\\n' "
      "$G $GB $H1 $H2 $pr $I > /srv/lab/inventory.txt; "
      "echo \"$G $GB $I $H1 $H2 $pr\" > /var/tmp/.lab_dup; "
      "setsid perl /var/tmp/.lab_lan.pl lan0p 10.60.0.254=$G,$I 10.60.0.253=$GB 10.60.0.10=$H1 10.60.0.11=$H2 10.60.0.$pr=$I >/dev/null 2>&1 </dev/null & "
      "sleep 0.3; ping -c1 -W1 10.60.0.254 >/dev/null 2>&1; true")

# 이웃 항목을 지우고 그 주소로 패킷을 하나 보내 ARP 를 다시 하게 한 뒤 이웃 표의 MAC 을 찍는다
RES = ("res() { ip neigh del $1 dev lan0 2>/dev/null; ping -c1 -W1 -q $1 >/dev/null 2>&1 & sleep 0.3; "
       "ip neigh show $1 dev lan0 | awk '{for (i = 1; i < NF; i++) if ($i == \"lladdr\") print tolower($(i + 1))}'; }; ")

b.nt('게이트웨이 IP 에 답하는 장비가 둘',
     '이 서버(`lan0`, 10.60.0.1)에서 게이트웨이 `10.60.0.254` 로 가는 통신이 됐다 안 됐다 합니다. `ip neigh` 로 보면 게이트웨이의 MAC 이 볼 때마다 다를 때가 있습니다. '
     '이 구간 장비 목록은 `/srv/lab/inventory.txt` 에 있습니다.\n\n'
     '1. 같은 IP 에 답하는 장비가 둘인지 확인하고, **게이트웨이가 아닌 쪽의 MAC** 을 `/tmp/intruder.txt` 에 적으세요.\n'
     '2. 그 장비를 뽑기 전까지 **이 서버가 그 MAC 이 보내는 ARP 를 받아들이지 않게** 막아 게이트웨이 MAC 이 늘 맞게 하세요. '
     '게이트웨이 MAC 은 장애 때 바뀌므로 **고정(permanent) 이웃 항목으로 박지 않습니다**. 다른 이웃(app1·gw-b 등)은 지금처럼 ARP 로 찾아져야 합니다.',
     '`ip neigh` 에는 먼저 받아들인 답 하나만 남습니다(곧이어 온 답은 덮어쓰지 않습니다). 답을 모두 보려면 이더넷 머리까지 찍는 `tcpdump -eni lan0 arp` 를 켜 두고, '
     '`ip neigh del 10.60.0.254 dev lan0` 뒤 `ping -c1` 로 ARP 를 다시 하게 해 보세요. 한 요청에 `Reply 10.60.0.254 is-at` 이 몇 번 오는지 봅니다. '
     'iptables 는 IP 패킷만 봅니다. ARP 는 nftables 의 `arp` 표(hook `input`)에서 `ether saddr` 로 거를 수 있습니다.',
     "cat /srv/lab/inventory.txt\n"
     "timeout 3 tcpdump -eni lan0 arp & sleep 0.5\n"
     "for i in 1 2 3; do ip neigh del 10.60.0.254 dev lan0 2>/dev/null; ping -c1 -W1 -q 10.60.0.254 >/dev/null; done; wait\n"
     "# 한 요청에 두 MAC 이 답한다. 목록에서 gw-a 가 아닌 MAC 이 3층 프린터(prn-3f)다\n"
     "I=$(awk '/^prn-3f/ {print $3}' /srv/lab/inventory.txt); echo $I > /tmp/intruder.txt\n"
     "nft add table arp guard\n"
     "nft add chain arp guard input '{ type filter hook input priority 0; policy accept; }'\n"
     "nft add rule arp guard input ether saddr $I counter drop\n"
     "for i in 1 2 3 4; do ip neigh del 10.60.0.254 dev lan0; ping -c1 -W1 -q 10.60.0.254 >/dev/null; ip neigh show 10.60.0.254 dev lan0; done\n"
     "nft list table arp guard\n\n"
     "# 'arp saddr ether $I' 로 ARP 본문의 보낸이 MAC 을 봐도 된다. 프린터 자기 주소의 ARP 도 막히니 장비를 고치면 규칙을 지운다\n"
     "# 고정 항목은 ARP 를 하지 않고 적힌 MAC 만 쓰므로, keepalived 가 gw-b 로 넘어가 MAC 이 바뀌면 따라가지 못한다",
     S3,
     [chk('같은 IP 에 답한 다른 장비의 MAC 을 적었다',
          'set -- $(cat /var/tmp/.lab_dup); [ "$(tr -d "[:space:]" < /tmp/intruder.txt 2>/dev/null | tr A-F a-f)" = "$3" ]'),
      chk('게이트웨이를 고정 이웃 항목으로 넣지 않았다', '! ip neigh show 10.60.0.254 nud permanent | grep -q .'),
      chk('ARP 를 다시 해도 게이트웨이 MAC 이 늘 맞다',
          RES + 'set -- $(cat /var/tmp/.lab_dup); for k in 1 2 3 4 5; do [ "$(res 10.60.0.254)" = "$1" ] || exit 1; done'),
      chk('다른 이웃은 ARP 로 그대로 찾아진다',
          RES + 'set -- $(cat /var/tmp/.lab_dup); [ "$(res 10.60.0.253)" = "$2" ] && [ "$(res 10.60.0.10)" = "$4" ] && [ "$(res 10.60.0.11)" = "$5" ] && '
          '! ip neigh show dev lan0 nud permanent | grep -q .')])

# 4 주소 하나만 프록시 ARP
ASK = '''use strict; use Socket;
''' + PKT + '''# 사용법: ask.pl 장치 내주소 물을주소   ARP 로 "물을주소 는 누구냐" 를 묻고 2초 동안 온 답을 찍는다
my ($if, $me, $t) = @ARGV; my ($idx, $mm) = ifinfo($if); my $s = pktsock($idx, 0x0806);
send($s, "\\xff" x 6 . mac($mm) . pack('n n n C C n', 0x0806, 1, 0x0800, 6, 4, 1) . mac($mm) . inet_aton($me) . "\\0" x 6 . inet_aton($t), 0);
my $end = time + 2; my $rin = ''; vec($rin, fileno($s), 1) = 1; my $got = 0;
while ((my $left = $end - time) > 0) {
  my $r = $rin; select($r, undef, undef, $left) or last; recv($s, my $p, 1500, 0);
  my ($et, $op, $sha, $spa) = unpack 'x12 n x6 n a6 a4', $p;
  next unless $et == 0x0806 && $op == 2 && inet_ntoa($spa) eq $t;
  print "$t is-at ", join(':', unpack('(H2)6', $sha)), "\\n"; $got++;
}
print "$t: 응답 없음\\n" unless $got;
'''
PLC = '''#!/bin/sh
# 사용법: plc-ask.sh 주소   lan0 구간의 옛 장비(PLC, 10.60.0.20)가 되어 그 주소를 ARP 로 묻는다(lan0 건너편 끝 lan0p 에서 보낸다)
exec perl /var/tmp/.lab_ask.pl lan0p 10.60.0.20 "$1"
'''
S4 = (PRE + RND + "m=$((100 + r % 90)); "
      "ip link add lan0 type veth peer name lan0p; ip link add rack2 type veth peer name rack2p; "
      "for d in lan0 lan0p rack2 rack2p; do ip link set $d up; done; "
      "ip addr add 10.60.0.1/24 dev lan0; ip addr add 10.70.0.1/24 dev rack2; ip route add 10.60.0.$m/32 dev rack2; "
      + put('/var/tmp/.lab_ask.pl', ASK) + put('/srv/lab/plc-ask.sh', PLC, '755') +
      "printf '작업 기록\\n- db-old(10.60.0.%s)를 lan0 구간에서 2번 랙(rack2 구간)으로 옮겼다. 주소는 그대로 쓴다.\\n"
      "- 이 서버가 두 구간 사이의 라우터다. db-old 로 가는 경로(10.60.0.%s/32 dev rack2)는 넣어 두었다.\\n"
      "- lan0 구간의 옛 PLC 들은 설정을 바꿀 수 없고, 10.60.0.0/24 를 모두 같은 구간으로 보고 ARP 로 직접 찾는다. 그래서 db-old 를 못 찾는다.\\n"
      "- PLC 쪽에서 묻는 것은 /srv/lab/plc-ask.sh 주소 로 흉내 낼 수 있다.\\n"
      "- lan0 구간에는 아직 옮기지 않은 장비가 많다. 이 서버가 그 장비들 주소까지 대신 답하면 안 된다.\\n' $m $m > /srv/lab/README; "
      "echo $m > /var/tmp/.lab_px; ip -4 route show | md5sum | cut -d' ' -f1 > /var/tmp/.lab_px_route; true")

b.nt('옮긴 서버 주소 하나만 대신 답하기',
     '`/srv/lab/README` 의 사정으로 lan0 구간의 옛 PLC 들이 2번 랙으로 옮긴 `db-old` 를 찾지 못합니다. '
     '`/srv/lab/plc-ask.sh db-old주소` 로 물어보면 `응답 없음` 입니다.\n\n'
     '이 서버가 **lan0 쪽에서 db-old 주소를 묻는 ARP 에만** 자기 MAC 으로 대신 답하게 하세요(프록시 ARP). '
     'db-old 주소를 이 서버에 붙이면 안 되고(진짜 db-old 와 주소가 겹칩니다), **경로는 그대로**, 다른 주소는 대신 답하지 않아야 합니다.',
     '`proxy_arp` 는 장치 단위 설정이라 켜면 그 장치로 들어오는 다른 주소의 질문에도 답할 수 있습니다(이 컨테이너에서는 `/proc/sys` 가 읽기 전용이기도 합니다). '
     '주소 하나만 대신 답하게 하는 것은 이웃 표의 프록시 항목입니다: `ip neigh add proxy 주소 dev 장치`. 장치는 **질문이 들어오는 쪽**입니다. '
     '`ip neigh show proxy` 로 확인하고, `tcpdump -eni lan0 arp` 를 켠 채 `plc-ask.sh` 로 물어 답의 MAC 이 `lan0` 의 MAC 인지 봅니다.',
     "cat /srv/lab/README; m=$(cat /srv/lab/README | sed -n 's/.*db-old(\\([0-9.]*\\)).*/\\1/p'); echo $m\n"
     "/srv/lab/plc-ask.sh $m\n"
     "ip route get $m\n"
     "ip neigh add proxy $m dev lan0\n"
     "ip neigh show proxy\n"
     "/srv/lab/plc-ask.sh $m; ip -br link show lan0\n\n"
     "# 커널은 묻는 주소로 가는 경로가 질문이 들어온 장치(lan0)가 아닌 다른 장치(rack2)일 때만 프록시 항목으로 답한다\n"
     "# 커널 코드상 프록시 답은 IP 포워딩이 켜진 장치에서만 나간다(이 서버는 라우터라 켜져 있다: cat /proc/sys/net/ipv4/conf/lan0/forwarding)\n"
     "# 주소를 lo 등에 붙이면 이 서버가 db-old 행세를 하게 되어, 옮긴 진짜 db-old 와 주소가 겹친다",
     S4,
     [chk('lan0 에 db-old 주소의 프록시 항목이 있다',
          'm=$(cat /var/tmp/.lab_px); ip neigh show proxy | grep -q "^10\\.60\\.0\\.$m dev lan0 "'),
      chk('PLC 가 물으면 lan0 의 MAC 으로 답이 온다',
          'm=$(cat /var/tmp/.lab_px); o=$(perl /var/tmp/.lab_ask.pl lan0p 10.60.0.20 10.60.0.$m); '
          'echo "$o" | grep -q "is-at $(cat /sys/class/net/lan0/address)\\$"'),
      chk('db-old 주소를 이 서버에 붙이지 않았고 경로는 그대로다',
          'm=$(cat /var/tmp/.lab_px); ! ip -4 -o addr show | grep -q " 10\\.60\\.0\\.$m/" && '
          '[ "$(ip -4 route show | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_px_route)" ]'),
      chk('다른 주소는 대신 답하지 않는다',
          '[ "$(ip neigh show proxy | grep -c .)" -eq 1 ] && '
          'perl /var/tmp/.lab_ask.pl lan0p 10.60.0.20 10.60.0.99 | grep -q "응답 없음"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/README /srv/lab/mcrecv.conf

# 시세는 feed0 까지 오는데, 그룹 가입은 svc0 에 되어 있다
timeout 2 tcpdump -ni feed0 udp
ip maddr show

# feed0 의 주소를 본다
ip -br addr show feed0

''' + EX + '''# iface 를 feed0 의 주소로 바꾸고 다시 띄운다
sed -i 's/^iface = .*/iface = 10.97.0.1/' /srv/lab/mcrecv.conf
/srv/lab/app.sh restart

# 받은 개수가 늘어나면 된다
sleep 2; cat /run/lab/mcrecv.count

# 0.0.0.0 이면 그룹으로 가는 경로(여기서는 기본 경로)의 장치 svc0 에 가입해, feed0 로 오는 시세는 받는 소켓이 없어 버려졌다. iface 를 그대로 두고 'ip route add 그룹/32 dev feed0' 로 경로를 줘도 feed0 에 가입한다. 장치에 묶으면 경로가 바뀌어도 흔들리지 않는다''',
    2: '''cat /srv/lab/policy.txt
cat /srv/lab/pusher.conf

''' + EX + '''# 요구가 '4초 안에' 라면 4000 밀리초로 적고 다시 띄운다
sed -i 's/^user_timeout_ms = .*/user_timeout_ms = 4000/' /srv/lab/pusher.conf
/srv/lab/app.sh restart

# 주 소비자를 끊어 보고, 예비로 넘어가는지 로그를 본 뒤 되돌린다
/srv/lab/blackhole.sh on
sleep 6
tail -n 3 /var/log/pusher.log
/srv/lab/blackhole.sh off

# keepalive 는 그대로 둬도 된다. 데이터가 오가지 않는 조용한 연결이 끊긴 것은 keepalive 가, 보낸 데이터가 매달린 것은 user timeout 이 잡는다. 너무 짧게 잡으면 잠깐의 혼잡이나 상대의 GC 멈춤에도 연결을 끊고 넘어간다''',
    3: '''cat /srv/lab/inventory.txt

# ARP 를 5초 동안 보면서, 배운 이웃을 지우고 다시 묻게 한다
timeout 5 tcpdump -eni lan0 arp &
sleep 1
ip neigh del 10.60.0.254 dev lan0
ping -c1 -W1 10.60.0.254
wait

''' + EX + '''# 한 요청에 두 MAC 이 답한다. 목록에서 게이트웨이(gw-a)가 아닌 쪽이 범인이다
echo 02:7c:11:22:33:44 > /tmp/intruder.txt

# ARP 를 거르는 표와 체인을 만들고, 그 MAC 이 보낸 ARP 를 버린다
nft add table arp guard
nft add chain arp guard input '{ type filter hook input priority 0; policy accept; }'
nft add rule arp guard input ether saddr 02:7c:11:22:33:44 drop

# 다시 물어도 이제 게이트웨이의 MAC 만 남는다
ip neigh del 10.60.0.254 dev lan0
ping -c1 -W1 10.60.0.254
ip neigh show 10.60.0.254 dev lan0

# 고정 항목은 ARP 를 하지 않고 적힌 MAC 만 쓰므로, 장애로 gw-b 로 넘어가 MAC 이 바뀌면 따라가지 못한다. 프린터 자기 주소의 ARP 도 막히니 장비를 고치면 규칙을 지운다''',
    4: '''cat /srv/lab/README

''' + EX + '''# 지금은 응답이 없다. 주소는 README 의 db-old 주소다
/srv/lab/plc-ask.sh 10.60.0.77

# 그 주소 하나만 lan0 에서 대신 답하게 한다
ip neigh add proxy 10.60.0.77 dev lan0
ip neigh show proxy
/srv/lab/plc-ask.sh 10.60.0.77

# 커널은 묻는 주소로 가는 경로가 질문이 들어온 장치(lan0)가 아닌 다른 장치(rack2)일 때만, 그리고 IP 포워딩이 켜진 장치에서만 프록시 항목으로 답한다. 주소를 lo 등에 붙이면 이 서버가 db-old 행세를 하게 되어, 옮긴 진짜 db-old 와 주소가 겹친다''',
})

if __name__ == '__main__':
    preview(b)
