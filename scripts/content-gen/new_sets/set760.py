import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 760: 소켓·ARP·브리지·터널 상황 실습 (단원 69 "소켓·ARP·브리지·터널" 의 실습 짝).
# 샌드박스 linux(비특권: 브리지·터널·netns 를 만들 수 없음). 소켓은 이 컨테이너 안에서 직접 만들고 읽고, ARP·브리지·터널은 실제 출력 모양 그대로의 샘플을 읽는다.
# 비교한 기존 세트(겹침 없음을 확인):
#  - 565 (nc·ss 로 LISTEN/ESTAB/TIME_WAIT/CLOSE_WAIT 를 만들고 읽기·CLOSE_WAIT 프로세스 종료): 여기서는 상태를 읽는 게 아니라 "서비스를 고치는" 쪽이다.
#    1번(바인드 주소를 바꿔 바깥에서 접속되게)·2번(TIME_WAIT 이 남은 채 재시작하려면 SO_REUSEADDR)·3번(유닉스 소켓 파일 stale)·4번(LISTEN 큐 가득 참, Recv-Q 대 Send-Q)은 565 에 없는 각도.
#    5번은 ss 가 아니라 /proc/net/tcp 의 16진수 덤프를 해독한다(565 는 ss 출력만 읽음).
#  - 587 (ip -br·ss -ltn·ss -p 로 읽기, Send-Q 는 객관식만): 4번은 실제 가득 찬 큐를 비교해 찾는 실습이다.
#  - 617 (arping 으로 같은 IP 에 MAC 둘, 오류 카운터, 경로 MTU, TIME_WAIT 개수): 6번은 반대 방향(MAC 하나에 IP 여럿 = 게이트웨이 사칭 의심)이고 ip neigh 형식이다.
#  - 616 (VXLAN·WireGuard MTU 계산·명령 적기): 8번은 GRE 양 끝 key 불일치를 ip -d link 출력 두 벌에서 이름이 다른 장비끼리 짝지어 찾는 일이다.
#  - 573 (경로/게이트웨이), 574 (캡처 읽기), 575·576 (연결 장애 상황집), 590 (IPv6) 와 겹치지 않는다. 브리지 fdb·MAC 이동(7번)은 네트워크 분야 전체에서 처음이다.
#  - 형제 세트 641~759: 네트워크 범주는 759(ip/ss/tc 도구) 뿐이며 이쪽은 소켓 생성·ARP·브리지·터널 쪽이라 다룬다.
# 객관식·빈칸·순서도 466(소켓 기본)·468(ARP)·469(브리지)·472(터널)·565·617 의 제목과 다른 각도로 골랐다.

# 모든 문제 공통: 이전 문제의 프로세스·파일을 정리하고 작업 폴더를 새로 만든다.
SS = "pkill -x perl >/dev/null 2>&1; pkill -x nc >/dev/null 2>&1; pkill -x sleep >/dev/null 2>&1; sleep 0.3; rm -rf /srv/lab /run/lab /tmp/*.txt /tmp/*.out /tmp/*.pl /tmp/s.* /tmp/g.*; mkdir -p /srv/lab /run/lab"

# 1: 루프백에만 열린 앱
S1 = SS + r"""
t=$(date +%s%N | cut -c8-18)
printf 'listen_addr=127.0.0.1\nlisten_port=9320\nbanner=svc-%s\n' "$t" > /srv/lab/app.conf
grep -v '^listen_addr=' /srv/lab/app.conf | md5sum | cut -c1-32 > /srv/lab/.app.sig
cat > /srv/lab/app.pl <<'EOF'
use IO::Socket::INET;
open F, '/srv/lab/app.conf' or die; while (<F>) { chomp; ($k, $v) = split /=/, $_, 2; $c{$k} = $v } close F;
open P, '>/srv/lab/app.pid'; print P $$; close P;
$s = IO::Socket::INET->new(Listen => 20, LocalAddr => $c{listen_addr}, LocalPort => $c{listen_port}, ReuseAddr => 1) or die "bind: $!\n";
while ($x = $s->accept) { print $x "$c{banner}\n"; close $x }
EOF
cat > /srv/lab/app.sh <<'EOF'
#!/bin/sh
case "$1" in
  start) setsid perl /srv/lab/app.pl </dev/null >>/srv/lab/app.log 2>&1 & ;;
  stop) [ -f /srv/lab/app.pid ] && kill $(cat /srv/lab/app.pid); rm -f /srv/lab/app.pid ;;
  restart) sh "$0" stop; sleep 0.5; sh "$0" start ;;
  *) echo "usage: $0 start|stop|restart"; exit 1 ;;
esac
EOF
sh /srv/lab/app.sh start
sleep 1
true"""

# 2: SO_REUSEADDR
S2 = SS + r"""
cat > /srv/lab/greeter.pl <<'EOF'
use IO::Socket::INET; $| = 1;
$s = IO::Socket::INET->new(Listen => 5, LocalAddr => '127.0.0.1', LocalPort => 9310) or die "bind: $!\n";
while ($c = $s->accept) { print $c "hello from greeter\n"; close $c }
EOF
perl -MIO::Socket::INET -e '$s = IO::Socket::INET->new(Listen => 5, LocalAddr => "127.0.0.1", LocalPort => 9310, ReuseAddr => 1) or die; $c = $s->accept; print $c "hello from greeter\n"; close $c' </dev/null >/dev/null 2>&1 &
sleep 0.6
nc -w 2 127.0.0.1 9310 </dev/null >/dev/null 2>&1
sleep 0.4
true"""

# 3: stale 유닉스 소켓
S3 = SS + r"""
cat > /srv/lab/sockd.pl <<'EOF'
use IO::Socket::UNIX; $p = $ARGV[0]; ($n) = $p =~ m{([^/]+)\.sock$};
$s = IO::Socket::UNIX->new(Local => $p, Listen => 5) or die "sockd: $p: $!\n";
while ($c = $s->accept) { print $c "pong $n pid=$$\n"; close $c }
EOF
for n in queue cache auth metrics; do
  setsid perl /srv/lab/sockd.pl /run/lab/$n.sock </dev/null >/dev/null 2>&1 &
done
sleep 0.8
k=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 4 + 1 ))
dead=$(echo "queue cache auth metrics" | cut -d' ' -f$k)
: > /srv/lab/.sig
for n in queue cache auth metrics; do
  nc -U -w 2 /run/lab/$n.sock </dev/null > /tmp/s.$n 2>/dev/null
  md5sum < /tmp/s.$n | cut -c1-32 >> /srv/lab/.sig
  if [ "$n" = "$dead" ]; then kill -9 $(sed 's/.*pid=//' /tmp/s.$n); fi
done
rm -f /tmp/s.*
sleep 0.3
true"""

# 4: accept 큐
S4 = SS + r"""
cat > /srv/lab/svc.pl <<'EOF'
use IO::Socket::INET;
$s = IO::Socket::INET->new(Listen => $ENV{BL}, LocalAddr => '127.0.0.1', LocalPort => $ENV{PORT}, ReuseAddr => 1) or die;
sleep 7200;
EOF
base=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 3000 + 9500 ))
r=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 4 ))
for j in 0 1 2 3; do
  port=$(( base + ( (j + r) % 4 ) * 7 ))
  case $j in 0) bl=4; cl=8;; 1) bl=128; cl=9;; 2) bl=1; cl=0;; 3) bl=6; cl=2;; esac
  PORT=$port BL=$bl setsid perl /srv/lab/svc.pl </dev/null >/dev/null 2>&1 &
  sleep 0.4
  k=0
  while [ $k -lt $cl ]; do
    setsid sh -c "sleep 7200 | nc 127.0.0.1 $port" </dev/null >/dev/null 2>&1 &
    k=$((k+1))
  done
done
sleep 1.5
true"""

# 5: /proc/net/tcp 덤프
S5 = SS + r"""
cat > /tmp/gen.pl <<'EOF'
srand(time ^ ($$ << 8));
%u = ();
sub rp { my $p; do { $p = 2000 + int(rand(58000)) } while ($u{$p}++); $p }
sub ip { my @o = split /\./, shift; sprintf("%02X%02X%02X%02X", reverse @o) }
$me = ip("192.0.2.5");
$cw = rp(); $cw2 = rp(); $cw3 = rp(); $est = rp(); $tw = rp(); $fw = rp();
@r = ();
sub row { my ($lp, $rip, $rport, $st) = @_; push @r, [sprintf("%s:%04X", $me, $lp), sprintf("%s:%04X", ip($rip), $rport), $st] }
for $p ($cw, $cw2, $cw3, $est, $tw, $fw) { push @r, ["00000000:" . sprintf("%04X", $p), "00000000:0000", 10] }
sub cli { "198.51.100." . (10 + int(rand(80))) }
sub eph { 32768 + int(rand(28000)) }
row($cw, cli(), eph(), 8) for 1 .. 6;
row($cw2, cli(), eph(), 8) for 1 .. 3;
row($cw3, cli(), eph(), 8) for 1 .. 2;
row($est, cli(), eph(), 1) for 1 .. 11;
row($tw, cli(), eph(), 6) for 1 .. 9;
row($fw, cli(), eph(), 5) for 1 .. 4;
row(eph(), "203.0.113.9", 443, 8) for 1 .. 2;
@r = map { $_->[1] } sort { $a->[0] <=> $b->[0] } map { [rand(), $_] } @r;
print "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n";
$i = 0;
for (@r) { printf("%4d: %s %s %02X %08X:%08X %02X:%08X %08X %5d %8d %d 1 0000000000000000 100 0 0 10 0\n", $i++, $_->[0], $_->[1], $_->[2], 0, 0, 0, 0, 0, ($_->[2] == 10 ? 0 : 1000), 0, 10000000 + int(rand(80000000))) }
EOF
perl /tmp/gen.pl > /srv/lab/proc_net_tcp.txt
rm -f /tmp/gen.pl
true"""

# 6: ip neigh 샘플
S6 = SS + r"""
cat > /tmp/gen.pl <<'EOF'
srand(time ^ ($$ << 8));
sub mac { sprintf("52:54:00:%02x:%02x:%02x", int(rand(256)), int(rand(256)), int(rand(256))) }
%used = (); @L = ();
sub pick { my ($lo, $hi) = @_; my $n; do { $n = $lo + int(rand($hi - $lo + 1)) } while ($used{$n}++); $n }
$used{1} = 1;
$gw = mac();
@st = qw(REACHABLE STALE DELAY);
sub ent { my ($n, $m) = @_; push @L, "192.0.2.$n dev eth0 lladdr $m " . $st[int(rand(3))] }
push @L, "192.0.2.1 dev eth0 lladdr $gw REACHABLE";
ent(pick(20, 99), $gw); ent(pick(100, 250), $gw); ent(pick(2, 19), $gw) if rand() < 0.5;
ent(pick(100, 250), $gw) if rand() < 0.5;
($pre, $last) = $gw =~ /^(.*):(..)$/; $near = sprintf("%s:%02x", $pre, (hex($last) + 1) % 256);
ent(pick(20, 250), $near);
$vm = mac(); ent(pick(20, 250), $vm); ent(pick(20, 250), $vm);
ent(pick(2, 250), mac()) for 1 .. 7;
for (1 .. 2) { push @L, "192.0.2." . pick(2, 250) . " dev eth0  FAILED" }
@L = map { $_->[1] } sort { $a->[0] <=> $b->[0] } map { [rand(), $_] } @L;
print "$_\n" for @L;
EOF
perl /tmp/gen.pl > /srv/lab/neigh.txt
rm -f /tmp/gen.pl
true"""

# 7: 브리지 fdb 두 시점
S7 = SS + r"""
cat > /tmp/gen.pl <<'EOF'
srand(time ^ ($$ << 8));
sub mac { sprintf("52:54:00:%02x:%02x:%02x", int(rand(256)), int(rand(256)), int(rand(256))) }
@ports = map { "veth$_" } 0 .. 5;
@perm = ();
for $p (@ports, "br0") {
  $m = mac();
  push @perm, "$m dev $p vlan 1 master br0 permanent", "$m dev $p master br0 permanent";
  push @perm, "33:33:00:00:00:01 dev $p self permanent", "01:00:5e:00:00:01 dev $p self permanent" if $p ne "br0";
}
push @perm, "33:33:00:00:00:01 dev br0 self permanent";
%u = (); sub um { my $m; do { $m = mac() } while ($u{$m}++); $m }
@macs = map { um() } 1 .. 12;
%b = map { $_ => $ports[int(rand(6))] } @macs;
%a = %b;
@mv = @macs[0 .. 2];
for $m (@mv) { do { $np = $ports[int(rand(6))] } while ($np eq $b{$m}); $a{$m} = $np }
delete $a{$macs[3]}; delete $a{$macs[4]};
$n1 = um(); $n2 = um(); $a{$n1} = $ports[int(rand(6))]; $a{$n2} = $ports[int(rand(6))];
sub shuf { map { $_->[1] } sort { $a->[0] <=> $b->[0] } map { [rand(), $_] } @_ }
sub dump_ { my ($f, $h) = @_; open O, ">$f"; print O "$_\n" for shuf(@perm, map { "$_ dev $h->{$_} master br0" } keys %$h); close O }
dump_("/srv/lab/fdb_0900.txt", \%b);
dump_("/srv/lab/fdb_0910.txt", \%a);
EOF
perl /tmp/gen.pl
rm -f /tmp/gen.pl
true"""

# 9: GRE 터널 양 끝
S9 = SS + r"""
cat > /tmp/gen.pl <<'EOF'
srand(time ^ ($$ << 8));
sub key { my $k = shift; sprintf("%d.%d.%d.%d", ($k >> 24) & 255, ($k >> 16) & 255, ($k >> 8) & 255, $k & 255) }
sub shuf { map { $_->[1] } sort { $a->[0] <=> $b->[0] } map { [rand(), $_] } @_ }
@hq = shuf(qw(tun-seoul tun-busan tun-daegu tun-jeju tun-incheon tun-gwangju));
@hq = @hq[0 .. 4];
@pn = shuf(qw(gre1 gre2 gre3 gre4 gre5));
%bad = map { $_ => 1 } (shuf(0 .. 4))[0 .. 1];
$tt = (grep { !$bad{$_} } shuf(0 .. 4))[0];
open A, ">/srv/lab/hq_tunnels.txt"; open B, ">/srv/lab/peer_tunnels.txt";
@ord = shuf(0 .. 4);
for $i (0 .. 4) {
  $rem = "198.51.100." . (11 + $i); $loc = "192.0.2.1";
  $k = 100 + int(rand(9000)); $k2 = $bad{$i} ? $k + 1 + int(rand(50)) : $k;
  $ta = ($i % 2) ? "64" : "inherit"; $tb = ($i == $tt) ? ($ta eq "64" ? "inherit" : "255") : $ta;
  $mtua = ($i % 2) ? 1476 : 1472; $mtub = ($i == $tt) ? 1400 : $mtua;
  $na = 3 + $i * 2; $nb = 4 + int(rand(30));
  $ba[$i] = "$na: $hq[$i]\@NONE: <POINTOPOINT,NOARP,UP,LOWER_UP> mtu $mtua qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000\n    link/gre $loc peer $rem promiscuity 0 minmtu 0 maxmtu 0 \n    gre remote $rem local $loc ttl $ta ikey " . key($k) . " okey " . key($k) . " addrgenmode eui64 numtxqueues 1 numrxqueues 1 gso_max_size 65536 gso_max_segs 65535 \n";
  $bb[$i] = "$nb: $pn[$i]\@NONE: <POINTOPOINT,NOARP,UP,LOWER_UP> mtu $mtub qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000\n    link/gre $rem peer $loc promiscuity 0 minmtu 0 maxmtu 0 \n    gre remote $loc local $rem ttl $tb ikey " . key($k2) . " okey " . key($k2) . " addrgenmode eui64 numtxqueues 1 numrxqueues 1 gso_max_size 65536 gso_max_segs 65535 \n";
}
print A $ba[$_] for shuf(0 .. 4);
print B $bb[$_] for shuf(0 .. 4);
EOF
perl /tmp/gen.pl
rm -f /tmp/gen.pl
true"""

b = SetBuilder(760, '소켓·ARP·브리지·터널 실습: 바인드 주소, 재시작 실패, 죽은 소켓, 대기열, MAC 이동, GRE key',
               '소켓은 이 컨테이너에서 직접 만들어 고치고, 권한이 필요한 ARP·브리지·터널은 실제 출력 모양의 샘플을 읽습니다. 루프백에만 열린 앱을 바깥에서 접속되게 열고, TIME_WAIT 때문에 재시작이 막히는 서버를 고치고, 죽은 유닉스 소켓 파일을 찾아 복구하고, accept 대기열이 가득 찬 포트를 가려내고, /proc/net/tcp 덤프를 해독하고, ARP 표에서 게이트웨이 MAC 을 쓰는 의심 IP 를 찾고, 브리지 fdb 두 시점에서 포트를 옮긴 MAC 과 GRE 터널 양 끝의 key 불일치를 찾습니다.',
               'linux', '네트워크', 69, 90, '🔌',
               [{"title": "ip(7) 소켓", "url": "https://man7.org/linux/man-pages/man7/ip.7.html"}, {"title": "unix(7) 소켓", "url": "https://man7.org/linux/man-pages/man7/unix.7.html"}, {"title": "/proc/net/tcp 형식", "url": "https://docs.kernel.org/networking/proc_net_tcp.html"}, {"title": "bridge 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/bridge.8.html"}], 760)

# 1
b.nt('같은 서버에서는 되는데 바깥에서는 거절되는 앱',
     '`/srv/lab/app.sh` (`start`·`stop`·`restart`)로 관리하는 앱이 TCP 포트 `9320` 에서 연결을 기다립니다. 같은 서버 안에서는 접속이 되는데, **다른 서버에서 접속하면 거절**된다는 신고입니다. 이 컨테이너의 **`eth0` 주소로 접속해도**(`nc 주소 9320`) 앱의 응답 한 줄이 오도록 고치고 서비스에 반영하세요. 설정은 `/srv/lab/app.conf` 에 있고, 포트와 배너 값은 바꾸면 안 됩니다.',
     '`ss -ltn` 의 `Local Address` 열을 읽고, 그 값을 정하는 설정 줄이 어느 것인지 찾아 보세요. 설정은 프로세스를 다시 시작해야 반영됩니다.',
     "ss -ltn | grep 9320\nsed -i 's/^listen_addr=.*/listen_addr=0.0.0.0/' /srv/lab/app.conf\nsh /srv/lab/app.sh restart\nsleep 1\nss -ltn | grep 9320\nnc -w 2 $(ip -4 -o addr show eth0 | awk '{print $4}' | cut -d/ -f1 | head -1) 9320 </dev/null\n\n# 127.0.0.1:9320 은 같은 서버 안에서만 닿고, 0.0.0.0:9320(모든 주소)이면 eth0 주소로도 받는다. 모든 주소에 여는 것이 부담스러우면 eth0 주소만 적어도 된다",
     S1, [chk('이 서버의 eth0 주소로 접속해도 응답이 온다', 'ip=$(ip -4 -o addr show eth0 | awk \'{print $4}\' | cut -d/ -f1 | head -1); [ -n "$ip" ] || exit 1; timeout 4 nc -w 3 "$ip" 9320 </dev/null >/tmp/g.o1 2>/dev/null; b=$(sed -n "s/^banner=//p" /srv/lab/app.conf); r=1; [ "$(cat /tmp/g.o1)" = "$b" ] && [ -n "$b" ] && r=0; rm -f /tmp/g.o1; exit $r'),
          chk('9320 을 받는 것이 원래 앱 프로세스다', 'pids=$(ss -ltnpH "( sport = :9320 )" | grep -o "pid=[0-9]*" | cut -d= -f2 | sort -u); [ -n "$pids" ] || exit 1; for pid in $pids; do tr "\\0" " " < /proc/$pid/cmdline | grep -q "perl /srv/lab/app.pl" || exit 1; done'),
          chk('포트와 배너 설정은 그대로다', '[ "$(grep -v "^listen_addr=" /srv/lab/app.conf | md5sum | cut -c1-32)" = "$(cat /srv/lab/.app.sig)" ]')])
# 2
b.nt('재시작하면 Address already in use',
     '`/srv/lab/greeter.pl` 은 `127.0.0.1:9310` 에서 접속자에게 인사말 한 줄을 보내고 **서버가 먼저 연결을 닫는** 작은 서버입니다. 방금 접속자 한 명을 받고 내려간 직후라서, 곧바로 `perl /srv/lab/greeter.pl` 로 다시 올리면 `Address already in use` 로 죽는다는 신고입니다. 운영에서는 1분씩 기다릴 수 없습니다. 재현은 이렇게 합니다. 서버를 띄우고, 접속을 하나 받게 한 뒤, 서버를 내리고 곧바로 다시 올려 봅니다. (재현에 띄운 서버는 끝나면 꺼 두세요. 채점이 직접 띄웁니다.) **직전 연결의 흔적이 남아 있어도 바로 다시 뜨도록** 스크립트를 고치세요. (포트와 인사말 동작은 그대로)',
     '서버를 띄우고 `nc 127.0.0.1 9310` 으로 접속한 뒤 서버를 내리고 `ss -tan` 으로 9310 이 들어간 소켓의 상태를 보세요. 그 상태가 남아 있는 동안 같은 포트를 다시 쥐려면 소켓을 만들 때 걸어야 하는 설정이 있습니다.',
     "ss -tan | grep 9310\nsed -i 's/LocalPort => 9310)/LocalPort => 9310, ReuseAddr => 1)/' /srv/lab/greeter.pl\nperl /srv/lab/greeter.pl &\np=$!\nsleep 1\nnc -w 2 127.0.0.1 9310 </dev/null\nkill $p\n\n# 먼저 닫은 쪽(여기서는 서버)에 TIME-WAIT 소켓이 남고, 그 포트를 다시 bind 하려면 SO_REUSEADDR 가 필요하다. TIME-WAIT 자체를 없애는 것이 아니라 그 포트에 새 서버가 뜨는 것을 허용하는 옵션이다",
     S2, [chk('직전 연결의 흔적이 남은 상태에서도 곧바로 다시 뜬다',
              'pkill -f "^perl /srv/lab/[g]reeter.pl"; sleep 0.3; r=1; perl /srv/lab/greeter.pl >/tmp/g.e1 2>&1 & p=$!; i=0; while [ $i -lt 20 ]; do ss -ltnH "( sport = :9310 )" | grep -q . && break; sleep 0.2; i=$((i+1)); done; timeout 3 nc -w 2 127.0.0.1 9310 </dev/null >/tmp/g.o1 2>/dev/null; kill $p 2>/dev/null; wait $p 2>/dev/null; sleep 0.3; perl /srv/lab/greeter.pl >/tmp/g.e2 2>&1 & q=$!; i=0; while [ $i -lt 20 ]; do ss -ltnH "( sport = :9310 )" | grep -q . && break; sleep 0.2; i=$((i+1)); done; timeout 3 nc -w 2 127.0.0.1 9310 </dev/null >/tmp/g.o2 2>/dev/null; grep -q "^hello" /tmp/g.o2 && grep -q "^hello" /tmp/g.o1 && r=0; kill $q 2>/dev/null; wait $q 2>/dev/null; rm -f /tmp/g.*; exit $r')])
# 3
S3Q = 'for n in queue cache auth metrics; do timeout 3 nc -U -w 2 /run/lab/$n.sock </dev/null >/tmp/s.$n 2>/dev/null; done; '
b.nt('소켓 파일만 남은 서비스 찾아 살리기',
     '`/run/lab` 아래에 서비스 네 개가 유닉스 도메인 소켓(`*.sock`)을 열어 둡니다. 그중 하나가 비정상 종료되어 **소켓 파일만 남고 받는 프로세스는 없는 상태**인데, 어느 것인지 모릅니다. 죽은 서비스를 찾아 **그 서비스만** 다시 살리세요. 살아 있는 나머지 셋은 건드리지 않아야 합니다. (서비스는 `perl /srv/lab/sockd.pl 소켓경로` 로 띄우며, 그 경로에 파일이 이미 있으면 `Address already in use` 로 실패합니다.)',
     '파일이 있다는 것과 누군가 받고 있다는 것은 다릅니다. 폴더의 파일 목록과, 실제로 연결해 보거나 듣고 있는 유닉스 소켓 목록을 견줘 보세요.',
     "ss -xl | grep /run/lab\nfor f in /run/lab/*.sock; do\n  if ! nc -U -w 2 $f </dev/null >/dev/null 2>&1; then\n    echo stale: $f\n    rm -f $f\n    setsid perl /srv/lab/sockd.pl $f </dev/null >/dev/null 2>&1 &\n  fi\ndone\nsleep 1\nss -xl | grep /run/lab\n\n# 죽은 소켓 파일에 연결하면 Connection refused 가 난다(파일은 있는데 받는 쪽이 없음). 프로세스가 죽어도 소켓 파일은 저절로 지워지지 않으므로 지운 뒤에 다시 띄운다",
     S3, [chk('네 서비스가 모두 응답한다', S3Q + 'r=0; for n in queue cache auth metrics; do grep -Eq "^pong $n pid=[0-9]+$" /tmp/s.$n || r=1; done; rm -f /tmp/s.*; exit $r'),
          chk('살아 있던 세 서비스는 그대로다', S3Q + 'o=0; for n in queue cache auth metrics; do h=$(md5sum < /tmp/s.$n | cut -c1-32); grep -qx "$h" /srv/lab/.sig && o=$((o+1)); done; rm -f /tmp/s.*; [ "$o" -eq 3 ]'),
          chk('응답하는 쪽이 실제 서비스 프로그램이다', S3Q + 'r=0; for n in queue cache auth metrics; do pid=$(sed "s/.*pid=//" /tmp/s.$n); [ -n "$pid" ] && tr "\\0" " " < /proc/$pid/cmdline 2>/dev/null | grep -q "sockd.pl /run/lab/$n.sock" || r=1; done; rm -f /tmp/s.*; exit $r')])
# 4
b.nt('연결을 못 받아 대기열이 가득 찬 앱',
     '이 서버에서는 앱 네 개가 서로 다른 TCP 포트에서 연결을 기다리고(LISTEN) 있습니다. 그중 한 앱은 연결을 받아 주지 못해서 **accept 대기열이 한도까지 가득 차** 새 연결이 밀리고 있습니다. 그 앱의 **포트 번호**를 `/tmp/full_port.txt` 에 저장하세요. (숫자만)',
     '`ss -ltn` 에서 LISTEN 소켓의 `Recv-Q` 와 `Send-Q` 는 각각 무엇을 뜻하는지 떠올려 보세요. 쌓인 수가 가장 큰 앱이 꼭 가득 찬 앱은 아닙니다.',
     "ss -ltn\nss -ltnH | awk '$2>$3 {n=split($4,a,\":\"); print a[n]}' > /tmp/full_port.txt\ncat /tmp/full_port.txt\n\n# LISTEN 소켓에서 Recv-Q 는 accept 를 기다리는 연결 수, Send-Q 는 그 대기열의 한도(backlog)다. Recv-Q 가 Send-Q 를 넘으면 가득 찬 것이다. 한도가 큰 서버는 많이 쌓여도 여유가 있다",
     S4, [chk('저장한 포트가 가득 찬 앱의 포트다', 'exp=$(ss -ltnH | awk \'$2>$3 {n=split($4,a,":"); print a[n]}\'); [ "$(echo "$exp" | wc -w)" -eq 1 ] && [ "$(tr -d " \\n" < /tmp/full_port.txt)" = "$exp" ]')])
# 5
b.nt('/proc/net/tcp 덤프에서 방치된 연결 찾기',
     '`/srv/lab/proc_net_tcp.txt` 는 문제가 난 서버에서 가져온 `/proc/net/tcp` 복사본입니다. 주소와 포트는 16진수이고 상태(`st`)도 코드로 적혀 있습니다. (`01` ESTABLISHED, `06` TIME_WAIT, `08` CLOSE_WAIT) 연결을 닫지 않고 방치해 **CLOSE_WAIT 소켓이 가장 많이 쌓인 서버 쪽(로컬) 포트**를 **10진수**로 `/tmp/cw_port.txt` 에 저장하세요. (숫자만)',
     '`local_address` 는 `IP:포트` 모양이고 IP 와 포트 모두 16진수입니다. 상대 쪽 포트가 아니라 로컬 포트를 세어야 하고, 열에서 상태가 있는 칸을 정확히 고르세요.',
     "perl -ane 'next unless $F[3] eq \"08\"; ($h) = $F[1] =~ /:(\\w+)$/; $c{hex $h}++; END { ($m) = sort { $c{$b} <=> $c{$a} } keys %c; print \"$m\\n\" }' /srv/lab/proc_net_tcp.txt > /tmp/cw_port.txt\ncat /tmp/cw_port.txt\n\n# 로컬 포트의 16진수를 hex 로 10진수로 바꿨다. CLOSE_WAIT 은 상대가 먼저 닫았는데 이쪽 앱이 close 하지 않은 소켓이라 그 포트의 앱이 연결을 정리하지 않는 것이다",
     S5, [chk('저장한 포트가 맞다', 'exp=$(perl -ane \'next unless $F[3] eq "08"; ($h) = $F[1] =~ /:(\\w+)$/; $c{hex $h}++; END { ($m) = sort { $c{$b} <=> $c{$a} } keys %c; print "$m" }\' /srv/lab/proc_net_tcp.txt); [ -n "$exp" ] && [ "$(tr -d " \\n" < /tmp/cw_port.txt)" = "$exp" ]')])
# 6
b.nt('게이트웨이와 MAC 이 같은 다른 IP',
     '`/srv/lab/neigh.txt` 는 서버의 `ip neigh` 출력입니다. 게이트웨이 `192.0.2.1` 의 MAC 을 **다른 IP 들이 같이 쓰고** 있으면 ARP 스푸핑이나 잘못된 프록시 ARP 를 의심해야 합니다. 게이트웨이를 뺀 **같은 MAC 을 가진 IP** 를 마지막 숫자 기준 **숫자 오름차순**으로 한 줄에 하나씩 `/tmp/suspects.txt` 에 저장하세요. (IP 만)',
     '게이트웨이 줄에서 MAC 이 어느 칸에 있는지 먼저 확인하세요. `FAILED` 줄에는 MAC 이 없고, MAC 이 비슷하기만 한 줄도 있습니다.',
     "gw=$(awk '$1==\"192.0.2.1\"{for(i=1;i<=NF;i++) if($i==\"lladdr\") print $(i+1)}' /srv/lab/neigh.txt)\nawk -v gw=\"$gw\" '$1!=\"192.0.2.1\"{for(i=1;i<=NF;i++) if($i==\"lladdr\" && $(i+1)==gw) print $1}' /srv/lab/neigh.txt | sort -t. -k4 -n > /tmp/suspects.txt\ncat /tmp/suspects.txt\n\n# 한 MAC 에 IP 가 여럿 보이는 것이 항상 공격은 아니다(가상화 호스트·프록시 ARP). 하지만 게이트웨이의 MAC 을 다른 호스트가 주장한다면 중간자 공격의 전형이다",
     S6, [chk('의심 IP 목록이 맞다', 'gw=$(awk \'$1=="192.0.2.1"{for(i=1;i<=NF;i++) if($i=="lladdr") print $(i+1)}\' /srv/lab/neigh.txt); exp=$(awk -v gw="$gw" \'$1!="192.0.2.1"{for(i=1;i<=NF;i++) if($i=="lladdr" && $(i+1)==gw) print $1}\' /srv/lab/neigh.txt | sort -t. -k4 -n); [ -n "$exp" ] && [ "$(cat /tmp/suspects.txt)" = "$exp" ]')])
# 7
b.nt('브리지 학습 표에서 포트를 옮긴 MAC',
     '`/srv/lab/fdb_0900.txt` 와 `/srv/lab/fdb_0910.txt` 는 같은 브리지 `br0` 에서 9시와 9시 10분에 뜬 `bridge fdb show` 출력입니다. 같은 MAC 이 다른 포트에서 보이면 가상머신 이동이나 L2 루프를 의심합니다. **두 시점 모두에 있는 학습된(동적) MAC 중 포트가 바뀐 것**을 MAC 오름차순으로 한 줄에 하나씩 `/tmp/moved.txt` 에 저장하세요. (MAC 만)',
     '모든 줄이 학습된 항목은 아닙니다. 줄 끝에 붙은 단어를 보고, 브리지·포트가 스스로 가진 항목과 학습된 항목을 가려내세요.',
     "perl -e 'for $f (\"0900\", \"0910\") { open F, \"/srv/lab/fdb_$f.txt\"; while (<F>) { next if /permanent|self/; ($m, $d) = /^(\\S+) dev (\\S+)/; $h{$f}{$m} = $d } } for $m (sort keys %{$h{\"0900\"}}) { print \"$m\\n\" if exists $h{\"0910\"}{$m} && $h{\"0910\"}{$m} ne $h{\"0900\"}{$m} }' > /tmp/moved.txt\ncat /tmp/moved.txt\n\n# 33:33:00:00:00:01 같은 줄은 포트마다 있는 permanent·self 항목이라 건너뛴다. 학습된 MAC 이 포트 사이를 오가면 그 MAC 이 두 경로로 보인다는 뜻이다",
     S7, [chk('옮긴 MAC 목록이 맞다', 'exp=$(perl -e \'for $f ("0900", "0910") { open F, "/srv/lab/fdb_$f.txt"; while (<F>) { next if /permanent|self/; ($m, $d) = /^(\\S+) dev (\\S+)/; $h{$f}{$m} = $d } } for $m (sort keys %{$h{"0900"}}) { print "$m\\n" if exists $h{"0910"}{$m} && $h{"0910"}{$m} ne $h{"0900"}{$m} }\'); [ -n "$exp" ] && [ "$(cat /tmp/moved.txt)" = "$exp" ]')])
# 8
GRE = r"""cat > /tmp/gre.pl <<'EOF'
sub rd { my ($f, $byl) = @_; my (%h, $n); open F, $f; while (<F>) { $n = $1 if /^\d+: ([^\@:]+)\@/; if (/^\s+gre remote (\S+) local (\S+) .*ikey (\S+) okey (\S+)/) { $h{$byl ? $2 : $1} = [$n, "$3/$4"] } } \%h }
$x = rd("/srv/lab/hq_tunnels.txt", 0); $y = rd("/srv/lab/peer_tunnels.txt", 1);
for $r (keys %$x) { print "$x->{$r}[0]\n" if $x->{$r}[1] ne $y->{$r}[1] }
EOF
"""
b.nt('GRE 터널 양 끝의 key 가 다른 터널',
     '본사 라우터에서 `ip -d link show` 로 본 GRE 터널 5개가 `/srv/lab/hq_tunnels.txt`, 지점 장비 쪽에서 본 같은 출력을 모은 것이 `/srv/lab/peer_tunnels.txt` 입니다. 장비마다 터널 이름은 제각각이고, 짝은 **본사 터널의 `remote` 가 지점 터널의 `local`** 인 것입니다. 양 끝의 **GRE key 가 다르면** 통신이 되지 않습니다. key 가 상대와 다른 터널의 **본사 쪽 이름**을 이름 오름차순으로 한 줄에 하나씩 `/tmp/bad_tunnels.txt` 에 저장하세요. (이번 장애의 원인은 key 하나뿐입니다)',
     '이름으로 짝을 맞출 수 없으니 터널 줄에서 두 끝 주소를 기준으로 짝을 지으세요. 비교할 값은 key 가 적힌 부분입니다.',
     GRE + "perl /tmp/gre.pl | sort > /tmp/bad_tunnels.txt\ncat /tmp/bad_tunnels.txt\n\n# ttl·mtu 가 달라도 터널은 동작하지만 key 가 다르면 받는 쪽이 맞는 터널을 찾지 못해 패킷이 전달되지 않는다. 이름은 장비 안에서만 의미가 있고 터널의 정체는 (local, remote, key) 로 정해진다",
     S9, [chk('key 가 다른 터널 목록이 맞다', 'cat > /tmp/gre.pl <<\'EOF\'\nsub rd { my ($f, $byl) = @_; my (%h, $n); open F, $f; while (<F>) { $n = $1 if /^\\d+: ([^\\@:]+)\\@/; if (/^\\s+gre remote (\\S+) local (\\S+) .*ikey (\\S+) okey (\\S+)/) { $h{$byl ? $2 : $1} = [$n, "$3/$4"] } } \\%h }\n$x = rd("/srv/lab/hq_tunnels.txt", 0); $y = rd("/srv/lab/peer_tunnels.txt", 1);\nfor $r (keys %$x) { print "$x->{$r}[0]\\n" if $x->{$r}[1] ne $y->{$r}[1] }\nEOF\nexp=$(perl /tmp/gre.pl | sort); rm -f /tmp/gre.pl; [ -n "$exp" ] && [ "$(cat /tmp/bad_tunnels.txt)" = "$exp" ]')])
b.choice('살아 있는 서비스의 소켓 파일을 rm 하면', '유닉스 도메인 소켓으로 listen 중인 서비스가 정상 동작 중인데, 누군가 실수로 그 소켓 파일(`/run/app/app.sock`)을 `rm` 으로 지웠습니다. 이후에 벌어지는 일로 알맞은 것은?', '파일 이름과 이미 열려 있는 소켓은 별개의 것입니다. 새로 연결하려는 쪽이 무엇으로 찾아가는지 생각해 보세요.',
         ['프로세스는 살아 있고 새 연결은 No such file', '서비스 프로세스가 곧바로 종료되면서 소켓도 닫혀 버림', '파일이 지워져도 같은 경로의 새 연결이 문제없이 받아짐', '커널이 지워진 소켓 파일을 알아서 다시 만들어 놓음'], 0,
         '유닉스 소켓의 경로는 연결하려는 쪽이 찾아가는 이름일 뿐이고, 이미 listen 중인 소켓은 프로세스가 계속 쥐고 있습니다. 파일을 지워도 프로세스는 죽지 않지만 새 클라이언트는 경로를 찾지 못해 No such file or directory 로 실패하고, 서비스 재시작 전까지 복구되지 않습니다. 반대로 프로세스가 죽었는데 파일이 남으면 Connection refused 가 나고 재시작 때 Address already in use 가 납니다.')
b.choice('같은 MAC 이 포트 사이를 오간다', '브리지의 학습 표(fdb)를 몇 분 간격으로 보니 같은 MAC 이 한 포트에서 다른 포트로 계속 번갈아 옮겨 다니며 학습됩니다. 가장 먼저 의심할 것은?', '한 MAC 이 두 경로로 동시에 보이는 상황입니다.',
         ['L2 루프이거나 같은 MAC 의 장비가 둘 있음', '브리지의 ageing 시간이 너무 길게 설정되어 있음', '해당 호스트의 IP 주소가 DHCP 로 갑자기 바뀜', '포트마다 MTU 가 달라 큰 패킷이 잘려 나감'], 0,
         '학습 표는 프레임이 들어온 포트에 MAC 을 대응시킵니다. 같은 MAC 이 두 포트로 번갈아 들어오면 프레임이 루프를 돌거나(STP 미동작·케이블 오결선) 같은 MAC 을 가진 장비가 둘 있다는 뜻입니다. 가상머신 이동 직후 한 번 옮겨 가는 것은 정상이지만 계속 반복되면 문제입니다. ageing 시간·IP 변경·MTU 는 이런 MAC 의 왕복 이동과 무관합니다.')
b.fill('/proc/net/tcp 의 LISTEN 코드', '`/proc/net/tcp` 의 `st` 열은 TCP 상태를 16진수 코드로 적습니다. 연결을 기다리는 LISTEN 소켓의 코드를 채우세요.', '코드는 16진수라 숫자와 A~F 글자가 섞일 수 있습니다. LISTEN 소켓은 상대 주소가 `00000000:0000` 인 줄입니다.',
       '`st` 열이 {0} 이면 LISTEN, `01` 이면 ESTABLISHED', ['0A', '0B', '10', '00'], [0],
       'LISTEN 은 0A(10), CLOSING 은 0B(11), 00 은 정의되지 않은 값입니다. 10 진수 10 을 16진수 두 자리로 쓴 것이 0A 이고, 주소·포트도 같은 16진수 표기입니다. LISTEN 소켓은 상대 주소가 00000000:0000 이어서 쉽게 구분됩니다.')
b.order('같은 서브넷 호스트에 처음 ping 할 때', '같은 서브넷의 `192.0.2.20` 에 **처음으로** `ping` 을 보냅니다. 목적지의 MAC 을 아직 모르는 상태에서 일어나는 일을 순서대로 놓으세요. 각 단계는 바로 앞 단계의 결과가 있어야 시작할 수 있습니다.', '경로를 정해야 누구의 MAC 이 필요한지 알고, 물어봐야 대답이 오고, 대답이 와야 보낼 수 있습니다.',
        ['192.0.2.20 이 자기 MAC 을 담아 요청한 호스트에게만 응답한다', '목적지가 같은 서브넷이라 게이트웨이가 아닌 목적지 자신의 MAC 이 필요하다고 판단한다', '응답의 MAC 을 ARP 캐시에 저장하고 그 MAC 앞으로 ICMP 요청을 보낸다', 'ARP 캐시에 항목이 없어 그 IP 의 주인을 찾는 요청을 브로드캐스트한다'], [1, 3, 0, 2],
        '먼저 라우팅 결정으로 이번 프레임의 다음 목적지(직접 전달이므로 목적지 자신)가 정해지고, 그 MAC 이 캐시에 없으면 ARP 요청을 브로드캐스트합니다. 해당 호스트가 유니캐스트로 응답하면 그 MAC 을 캐시에 저장하고, 이후에야 ICMP 프레임을 그 MAC 앞으로 보냅니다. 같은 서브넷이 아니면 ARP 로 묻는 대상은 게이트웨이입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''head -3 /srv/lab/proc_net_tcp.txt

# 넷째 칸(st)이 08 인 줄만 골라 둘째 칸(로컬 주소:포트)을 같은 것끼리 센다
awk '$4 == "08" {print $2}' /srv/lab/proc_net_tcp.txt | sort | uniq -c | sort -n

''' + EX + '''# 맨 아래 줄의 콜론 뒤(포트)는 16진수다. 앞에 0x 를 붙여 10진수로 바꾼다
echo $((0x1F90))
echo 8080 > /tmp/cw_port.txt

# CLOSE_WAIT 은 상대가 먼저 닫았는데 이쪽 앱이 close 하지 않은 소켓이라 그 포트의 앱이 연결을 정리하지 않는 것이다''',
    6: '''# 게이트웨이의 MAC 을 본다
grep '^192.0.2.1 ' /srv/lab/neigh.txt

''' + EX + '''# 그 MAC 을 쓰는 줄을 모두 찾는다
grep 52:54:00:1a:2b:3c /srv/lab/neigh.txt

# 게이트웨이를 뺀 IP 를 마지막 숫자가 작은 것부터 적는다
printf '192.0.2.35\\n192.0.2.140\\n' > /tmp/suspects.txt

# 한 MAC 에 IP 가 여럿 보이는 것이 항상 공격은 아니다(가상화 호스트·프록시 ARP). 하지만 게이트웨이의 MAC 을 다른 호스트가 주장한다면 중간자 공격의 전형이다''',
    7: '''# 고정 항목(permanent)을 빼고 MAC 순서로 정렬해, 'MAC 과 포트' 만 남긴 파일을 시각마다 만든다
grep -v permanent /srv/lab/fdb_0900.txt | cut -d' ' -f1-3 | sort > /tmp/a.txt
grep -v permanent /srv/lab/fdb_0910.txt | cut -d' ' -f1-3 | sort > /tmp/b.txt

# 두 파일의 다른 줄만 본다. < 는 9시, > 는 9시 10분이다
diff /tmp/a.txt /tmp/b.txt

''' + EX + '''# < 와 > 양쪽에 모두 나온 MAC 이 포트를 옮긴 것이다. 한쪽에만 있으면 사라졌거나 새로 생긴 것이라 뺀다
printf '52:54:00:0a:11:22\\n52:54:00:5b:33:44\\n52:54:00:c7:55:66\\n' > /tmp/moved.txt

# 33:33:00:00:00:01 같은 줄은 포트마다 있는 permanent·self 항목이라 건너뛴다. 학습된 MAC 이 포트 사이를 오가면 그 MAC 이 두 경로로 보인다는 뜻이다''',
    8: '''# 터널 이름과, 양 끝 주소·key 가 적힌 줄만 골라 본다 (ikey·okey 가 key 다)
grep -E '^[0-9]+:|ikey' /srv/lab/hq_tunnels.txt
grep -E '^[0-9]+:|ikey' /srv/lab/peer_tunnels.txt

''' + EX + '''# 본사 줄의 remote 주소를 지점 쪽에서 local 로 찾아 key 를 비교한다. 다섯 개를 차례로 본다
grep 'local 198.51.100.12 ' /srv/lab/peer_tunnels.txt

# key 가 다른 터널의 본사 쪽 이름을 이름순으로 적는다
printf 'tun-busan\\ntun-daegu\\n' > /tmp/bad_tunnels.txt

# ttl·mtu 가 달라도 터널은 동작하지만 key 가 다르면 받는 쪽이 맞는 터널을 찾지 못해 패킷이 전달되지 않는다. 이름은 장비 안에서만 의미가 있고 터널의 정체는 (local, remote, key) 로 정해진다''',
})

if __name__ == '__main__':
    preview(b)
