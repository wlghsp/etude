import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 759: 단원 68(ip·ss·tc 도구 다루기)의 짝 실습. 퀴즈로만 본 ip 주소 수명(lft)·링크 플래그, ss 소켓 큐·요약·재전송 필드, tc 클래스·필터를 실제 출력처럼 읽어 본다.
# 비특권 샌드박스(NET_ADMIN 없음)라 주소·링크·qdisc 를 바꿀 수 없다. ip/ss 로 읽을 수 있는 것(소켓·큐)은 실제로 만들어 읽고,
# 권한이 필요한 장비 출력(ip addr 수명, ip link 플래그, ss -ti, tc class/filter)은 실행마다 값이 바뀌는 샘플 파일을 읽고 답하게 한다.
# 비교한 세트(같은 카테고리 터미널 전체):
#  - 587(ip -br 로 주소 읽기·MTU·LISTEN 포트 목록·ESTAB 만들기·ss -p 프로세스·주소 추가 명령 적기): 여기는 주소 "수명(preferred_lft)"과 링크 "플래그(UP/LOWER_UP)", 바인드 주소별 노출, 큐(Recv-Q), ss -s 합계로 간다.
#  - 565(TCP 상태 LISTEN/ESTAB/TIME_WAIT/CLOSE_WAIT 만들기·정리): CLOSE_WAIT 정리와 달리 ESTAB 이면서 읽지 않아 Recv-Q 가 쌓인 소켓을 찾아 끝낸다.
#  - 573(경로 읽기)·617(수신 오류·TIME_WAIT 개수·손실률)·574(tcpdump)·615/616(iperf3·VXLAN): ss -ti 의 retrans 필드(현재/누계)와 tc class/filter 는 없다.
#  - 571/572/588(iptables·nftables 규칙), 590(IPv6 주소): 해당 없음. 760 형제 세트(소켓·ARP·브리지·터널, 단원 69)와는 겹치지 않게 ARP·브리지·터널은 다루지 않는다.
# 새로운 점: 1) 우선 사용 시간이 끝난 주소 2) UP 인데 LOWER_UP 없는 링크 3) 모든 주소로 열린 LISTEN(0.0.0.0 / * / [::]) 4) ss -s estab 은 소켓 수(연결 수의 2배)
#            5) 읽지 않는 클라이언트(Recv-Q) 6) retrans 현재/누계 7) tc u32 필터 16진 포트 -> flowid -> 클래스 rate 8) netem 지연·손실 명령.
# 학습자는 root (etude-linux). 프로세스 이름 지정은 pkill -x 로만 한다(-f 로 자기 명령줄을 죽이지 않게).

CLEAN = ("pkill -x nc 2>/dev/null; pkill -x 'agent-.*' 2>/dev/null; pkill -x feed-hub 2>/dev/null; pkill -x perl 2>/dev/null; pkill -x sleep 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.txt.j /tmp/*.pl; mkdir -p /srv/lab; sleep 0.3")


def gen(name, code):
    """perl 생성기를 임시 파일로 쓰고 실행한 뒤 지운다 (학습자가 생성 규칙을 읽지 못하게)."""
    return f"cat > /tmp/{name}.pl <<'GENEOF'\n{code}\nGENEOF\nperl /tmp/{name}.pl; rm -f /tmp/{name}.pl"


R = r"""use List::Util qw(shuffle);
srand(time ^ ($$ << 8));
sub r { return $_[0] + int(rand($_[1] - $_[0] + 1)); }
sub mac { return sprintf("52:54:00:%02x:%02x:%02x", r(0,255), r(0,255), r(0,255)); }
"""

# ---- 1. ip addr 샘플
GEN_ADDR = R + r"""
my @o = shuffle(11..199);
my ($a1, $a2, $a3, $a4, $a5) = @o;
my $v1 = r(3000, 86000);
my $vd = r(120, 900);
my $vs = r(30, 90);
my $v6 = r(2000, 7000);
my @sec = shuffle(
  ["192.0.2.$a2/24", "brd 192.0.2.255 ", "scope global secondary deprecated dynamic", "eth0:old", "${vd}sec", "0sec"],
  ["192.0.2.$a3/24", "brd 192.0.2.255 ", "scope global secondary dynamic", "eth0:tmp", "${vs}sec", "${vs}sec"],
  ["192.0.2.$a4/32", "", "scope global secondary", "eth0:vip", "forever", "forever"]);
sub ent { my ($ad, $brd, $fl, $lab, $v, $p) = @_; print "    inet $ad $brd$fl $lab\n       valid_lft $v preferred_lft $p\n"; }
open(STDOUT, ">", "/srv/lab/ip_addr.txt");
print "1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000\n";
print "    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00\n";
print "    inet 127.0.0.1/8 scope host lo\n       valid_lft forever preferred_lft forever\n";
print "    inet6 ::1/128 scope host \n       valid_lft forever preferred_lft forever\n";
print "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000\n";
print "    link/ether " . mac() . " brd ff:ff:ff:ff:ff:ff\n";
ent("192.0.2.$a1/24", "brd 192.0.2.255 ", "scope global dynamic", "eth0", "${v1}sec", "${v1}sec");
ent(@$_) for @sec;
print "    inet6 fe80::5054:ff:fe12:3456/64 scope link \n       valid_lft forever preferred_lft forever\n";
print "3: eth1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000\n";
print "    link/ether " . mac() . " brd ff:ff:ff:ff:ff:ff\n";
ent("198.51.100.$a5/24", "brd 198.51.100.255 ", "scope global", "eth1", "forever", "forever");
print "    inet6 2001:db8:10::$a5/64 scope global temporary deprecated dynamic \n       valid_lft ${v6}sec preferred_lft 0sec\n";
print "    inet6 2001:db8:10::5054:ff:fe9a:bc01/64 scope global dynamic mngtmpaddr \n       valid_lft 2591000sec preferred_lft 604600sec\n";
close(STDOUT);
"""
S1 = CLEAN + "\n" + gen('g1', GEN_ADDR)

# ---- 2. ip link 샘플
GEN_LINK = R + r"""
my @p = shuffle(qw(eno1 eno2 ens3f0 ens3f1 enp5s0 enp6s0));
my $vid = r(10, 300);
my @e;
push @e, [$p[0], "NO-CARRIER,BROADCAST,MULTICAST,UP", "mq", "state DOWN"];
push @e, [$p[1], "NO-CARRIER,BROADCAST,MULTICAST,UP", "mq", "state DOWN"];
push @e, ["$p[0].$vid\@$p[0]", "NO-CARRIER,BROADCAST,MULTICAST,UP", "noqueue", "state LOWERLAYERDOWN"];
push @e, [$p[2], "BROADCAST,MULTICAST,M-DOWN", "mq", "state DOWN"];
push @e, [$p[3], "BROADCAST,MULTICAST,M-DOWN", "mq", "state DOWN"];
push @e, [$p[4], "BROADCAST,MULTICAST,UP,LOWER_UP", "mq", "state UP"];
push @e, [$p[5], "BROADCAST,MULTICAST,SLAVE,UP,LOWER_UP", "mq master bond0", "state UP"];
push @e, ["bond0", "BROADCAST,MULTICAST,MASTER,UP,LOWER_UP", "noqueue", "state UP"];
@e = shuffle(@e);
unshift @e, ["lo", "LOOPBACK,UP,LOWER_UP", "noqueue", "state UNKNOWN"];
open(STDOUT, ">", "/srv/lab/ip_link.txt");
my $i = 0;
for my $x (@e) {
  $i++;
  my ($n, $f, $q, $s) = @$x;
  my $mtu = $n eq "lo" ? 65536 : 1500;
  print "$i: $n: <$f> mtu $mtu qdisc $q $s mode DEFAULT group default qlen 1000\n";
  if ($n eq "lo") { print "    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00\n"; }
  else { print "    link/ether " . mac() . " brd ff:ff:ff:ff:ff:ff\n"; }
}
close(STDOUT);
"""
S2 = CLEAN + "\n" + gen('g2', GEN_LINK)

# ---- 3. 바인드 주소가 다른 LISTEN 6개
GEN_LISTEN = R + r"""
my @p = (shuffle(9300..9899))[0..5];
my @c = ("nc -l -k 0.0.0.0 $p[0]", "nc -l -k $p[1]", "nc -6 -l -k :: $p[2]", "nc -l -k 127.0.0.1 $p[3]", "nc -l -k 127.0.0.2 $p[4]", "nc -6 -l -k ::1 $p[5]");
system("setsid $_ </dev/null >/dev/null 2>&1 &") for shuffle(@c);
"""
S3 = CLEAN + "\n" + gen('g3', GEN_LISTEN) + "\nsleep 0.8\ntrue"

# ---- 4. ss -s 합계와 접속자 수
LISTENER = "setsid perl -MIO::Socket::INET -e '$l=IO::Socket::INET->new(Listen=>128,LocalAddr=>\"127.0.0.1\",LocalPort=>$ARGV[0],ReuseAddr=>1) or die; sleep 100000' {p} </dev/null >/dev/null 2>&1 &"
S4 = (CLEAN + "\n" + LISTENER.format(p=9210) + "\n" + LISTENER.format(p=9211) + "\n"
      "sleep 0.5\n"
      "n=$(date +%N | sed 's/^0*//'); n=${n:-0}\n"
      "K=$((3 + n % 5)); M=$((1 + n / 7 % 4))\n"
      "i=0; while [ $i -lt $K ]; do (sleep 3000 | nc 127.0.0.1 9210 >/dev/null 2>&1 &) </dev/null >/dev/null 2>&1; i=$((i+1)); done\n"
      "i=0; while [ $i -lt $M ]; do (sleep 3000 | nc 127.0.0.1 9211 >/dev/null 2>&1 &) </dev/null >/dev/null 2>&1; i=$((i+1)); done\n"
      "sleep 1\ntrue")

# ---- 5. 읽지 않는 클라이언트
HUB = r"""use IO::Socket::INET;
$0 = 'feed-hub';
my $l = IO::Socket::INET->new(Listen=>5, LocalAddr=>'127.0.0.1', LocalPort=>9320, ReuseAddr=>1) or die;
my @c;
for (1..3) { my $s = $l->accept; print $s ('x' x 3000); $s->flush; push @c, $s; }
sleep 100000;"""
W_READ = r"""use IO::Socket::INET;
my $s = IO::Socket::INET->new(PeerAddr=>'127.0.0.1', PeerPort=>9320) or die;
$0 = 'NAME';
my $b; while (sysread($s, $b, 4096)) {}"""
W_STUCK = r"""use IO::Socket::INET;
my $s = IO::Socket::INET->new(PeerAddr=>'127.0.0.1', PeerPort=>9320) or die;
$0 = 'NAME';
sleep 100000;"""
S5 = (CLEAN + "\ncat > /srv/lab/h.pl <<'HEOF'\n" + HUB + "\nHEOF\n"
      "cat > /srv/lab/wr.pl <<'WEOF'\n" + W_READ + "\nWEOF\n"
      "cat > /srv/lab/ws.pl <<'WEOF'\n" + W_STUCK + "\nWEOF\n"
      "setsid perl /srv/lab/h.pl </dev/null >/dev/null 2>&1 &\n"
      "sleep 0.5\n"
      "n=$(date +%N | sed 's/^0*//'); n=${n:-0}; s=$((n % 3)); i=0\n"
      "for w in agent-logs agent-metrics agent-cache; do\n"
      "  if [ $i -eq $s ]; then f=ws; else f=wr; fi\n"
      "  sed \"s/NAME/$w/\" /srv/lab/$f.pl > /srv/lab/run$i.pl\n"
      "  setsid perl /srv/lab/run$i.pl </dev/null >/dev/null 2>&1 &\n"
      "  sleep 0.4; i=$((i+1))\n"
      "done\n"
      "sleep 1\nrm -f /srv/lab/*.pl\ntrue")

# ---- 6. ss -ti 샘플
GEN_TI = R + r"""
my @peers = (shuffle(10..90))[0..5];
my @ports = (shuffle(443, 5432, 6379, 9092, 8080, 3306, 9200))[0..5];
my @loc = (shuffle(30000..60000))[0..5];
my @row;
my $tT = r(18, 60); my $tC = r(0, 2);
push @row, { rtt => r(30, 90), cwnd => r(1, 3), rto => r(400, 1600), C => $tC, T => $tT, u => r(1, 3) };
push @row, { rtt => r(5, 20), cwnd => r(8, 10), rto => 204, C => r(4, 6), T => r(7, 12), u => r(4, 6) };
push @row, { rtt => r(180, 320), cwnd => r(10, 14), rto => 404, C => 0, T => 0, u => 0 };
push @row, { rtt => r(2, 9), cwnd => r(10, 20), rto => 204, C => 0, T => r(1, 3), u => 0 };
push @row, { rtt => r(2, 9), cwnd => r(10, 20), rto => 204, C => 0, T => 0, u => 0 };
push @row, { rtt => r(2, 9), cwnd => r(10, 20), rto => 204, C => 0, T => 0, u => 0 };
@row = shuffle(@row);
open(STDOUT, ">", "/srv/lab/ss_ti.txt");
print "State Recv-Q Send-Q Local Address:Port    Peer Address:Port\n";
for my $i (0..5) {
  my $x = $row[$i];
  my $sent = r(200000, 9000000);
  print "ESTAB 0      0      203.0.113.7:$loc[$i]  192.0.2.$peers[$i]:$ports[$i]\n";
  my $retr = ($x->{C} || $x->{T}) ? " retrans:$x->{C}/$x->{T}" : "";
  my $br = $x->{T} ? " bytes_retrans:" . ($x->{T} * 1448) : "";
  printf "\t cubic wscale:7,7 rto:%d rtt:%d/%.1f ato:40 mss:1448 pmtu:1500 rcvmss:1448 advmss:1448 cwnd:%d bytes_sent:%d%s bytes_acked:%d segs_out:%d segs_in:%d send %.1fMbps lastsnd:%d lastrcv:%d lastack:%d delivered:%d busy:%dms unacked:%d%s rcv_space:14480 minrtt:%d\n",
    $x->{rto}, $x->{rtt}, $x->{rtt} / 4, $x->{cwnd}, $sent, $br, $sent - 1448 * $x->{u}, int($sent / 1448), int($sent / 2896),
    $x->{cwnd} * 1448 * 8 / $x->{rtt} / 1000, r(4, 900), r(4, 900), r(4, 900), int($sent / 1448), r(1000, 90000), $x->{u}, $retr, int($x->{rtt} * 0.8);
}
close(STDOUT);
"""
S6 = CLEAN + "\n" + gen('g6', GEN_TI)

# ---- 7. tc class/filter 샘플
GEN_TC = R + r"""
my @ports = (shuffle(3306, 5432, 6379, 8080, 8443, 9092, 9200, 27017))[0..2];
my @cls = (10, 20, 30);
my @rates = (shuffle(qw(1Mbit 2Mbit 5Mbit 10Mbit 20Mbit 50Mbit 512Kbit 256Kbit)))[0..2];
my $ceil = (shuffle(qw(100Mbit 90Mbit 80Mbit)))[0];
my @perm = shuffle(0..2);
open(STDOUT, ">", "/srv/lab/tc_class.txt");
print "class htb 1:1 root rate 100Mbit ceil 100Mbit burst 1600b cburst 1600b \n";
for my $i (shuffle(0..2)) {
  print "class htb 1:$cls[$i] parent 1:1 leaf $cls[$i]: prio $i rate $rates[$i] ceil $ceil burst 1600b cburst 1600b \n";
}
close(STDOUT);
open(STDOUT, ">", "/srv/lab/tc_filter.txt");
my $n = 0;
sub filt { my ($c, $m) = @_; my $pref = ++$n; my $h = sprintf("%x", 0x800 + $pref - 1);
  print "filter parent 1: protocol ip pref $pref u32 chain 0 \n";
  print "filter parent 1: protocol ip pref $pref u32 chain 0 fh $h: ht divisor 1 \n";
  print "filter parent 1: protocol ip pref $pref u32 chain 0 fh $h\::800 order 2048 key ht $h bkt 0 flowid 1:$c not_in_hw \n";
  print "  match $m at 20\n"; }
my $ti = r(0, 2);
my @f; my ($pd, $ps);
do {
  @f = shuffle((map { ["d", $_] } 0..2), (map { ["s", $_] } 0..2));
  for my $k (0..5) { $pd = $k if $f[$k][0] eq "d" && $f[$k][1] == $ti; $ps = $k if $f[$k][0] eq "s" && $f[$k][1] == $ti; }
} while ($ps > $pd);
for my $x (@f) { my ($t, $i) = @$x;
  if ($t eq "d") { filt($cls[$perm[$i]], sprintf("0000%04x/0000ffff", $ports[$i])); }
  else { filt($cls[($perm[$i] + 1) % 3], sprintf("%04x0000/ffff0000", $ports[$i])); } }
close(STDOUT);
open(STDOUT, ">", "/srv/lab/port.txt");
print $ports[$ti] . "\n";
close(STDOUT);
"""
S7 = CLEAN + "\n" + gen('g7', GEN_TC)

S8 = CLEAN

b = SetBuilder(759, 'ip·ss·tc 출력 읽기 실전: 주소 수명, 링크 플래그, 노출된 포트, 쌓이는 큐, 재전송, 트래픽 클래스',
               '장애 때 ip·ss·tc 출력에서 정말 봐야 할 한 줄을 찾는 연습입니다. 우선 사용 시간이 끝난 주소와 링크가 빠진 인터페이스를 장비 출력에서 찾고, 모든 주소로 열려 있는 포트와 연결 합계, 읽지 않아 데이터가 쌓이는 소켓을 직접 만든 환경에서 읽습니다. 재전송이 많은 연결과 포트가 가는 트래픽 클래스의 속도는 샘플 출력에서 읽고, 지연·손실을 거는 tc 명령은 파일에 적습니다. 샌드박스에는 네트워크 설정 권한이 없어서 장비 출력은 샘플 파일로 제공하며, 값은 실행마다 바뀝니다.',
               'linux', '네트워크', 68, 90, '🧭',
               [{"title": "ip 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/ip.8.html"}, {"title": "ss 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "tc 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/tc.8.html"}], 759)

# 1
b.nt('우선 사용 시간이 끝난 IPv4 주소',
     '`/srv/lab/ip_addr.txt` 는 어느 서버에서 `ip addr show` 로 뽑아 둔 출력입니다. 주소 아래에는 `valid_lft`(유효 시간)와 `preferred_lft`(우선 사용 시간)가 있고, 우선 사용 시간이 끝난 주소는 갱신이 멈췄다는 신호입니다(IPv6 에서는 새 연결의 출발 주소로 피하지만 IPv4 에서는 그대로 쓰일 수 있습니다). 이렇게 **우선 사용 시간이 끝난 IPv4 주소** 하나를 출력에 보이는 `주소/접두어` 그대로 `/tmp/old_ip.txt` 에 한 줄로 저장하세요.',
     '주소 줄과 시간 줄은 두 줄로 나뉘어 있습니다. IPv6 에도 비슷한 주소가 섞여 있습니다.',
     "cat /srv/lab/ip_addr.txt\nawk '/^ +inet6 /{a=\"\"} /^ +inet /{a=$2} /preferred_lft 0sec/{if (a != \"\") print a} /valid_lft/{a=\"\"}' /srv/lab/ip_addr.txt > /tmp/old_ip.txt\ncat /tmp/old_ip.txt\n\n# preferred_lft 가 0 이 되면 deprecated 표시가 붙는다. 갱신(DHCP 등)이 멈췄다는 신호다. IPv6 는 새 연결의 출발 주소로 피하지만 IPv4 는 그대로 고를 수 있어 눈에 띄는 경고 없이 지나치기 쉽다. valid_lft 까지 끝나면 커널이 주소를 지운다",
     S1, joined('/tmp/old_ip.txt', [
         chk('한 줄에 주소 하나를 저장했다', '[ "$(grep -c . /tmp/old_ip.txt)" = 1 ]'),
         chk('저장한 주소가 맞다', r"""perl -e 'open F,"/srv/lab/ip_addr.txt"; my (@d,$a); while(<F>){ if(/^\s+inet6 /){$a=undef} elsif(/^\s+inet (\S+) /){$a=$1} elsif(/^\s+valid_lft \S+ preferred_lft (\S+)/){ push @d,$a if $a && $1 eq "0sec"; $a=undef } } open G,"/tmp/old_ip.txt"; my @g; while(<G>){ s/^\s+|\s+$//g; push @g,$_ if length } exit(!(@d==1 && @g==1 && do{ $g[0] eq $d[0] })) '""")]))
# 2
b.nt('켜 두었는데 링크가 없는 인터페이스',
     '`/srv/lab/ip_link.txt` 는 `ip link` 출력입니다. 첫 줄의 `<...>` 안에는 플래그가 들어 있습니다. 관리자가 켜 둔 상태(`UP`)이지만 물리적인 링크 신호는 올라오지 않은(`LOWER_UP` 이 없는) 인터페이스의 **이름을 모두**, 한 줄에 하나씩 `/tmp/nolink.txt` 에 저장하세요. 이름 뒤 `@` 부분은 빼고 적습니다.',
     '`UP` 과 `LOWER_UP` 은 서로 다른 플래그입니다. `state` 칸만으로는 관리자가 내린 것과 링크가 없는 것을 구분하기 어렵습니다.',
     "cat /srv/lab/ip_link.txt\nawk '/^[0-9]+: /{n=$2; sub(/:$/,\"\",n); sub(/@.*/,\"\",n); f=$3; if (f ~ /[<,]UP[,>]/ && f !~ /LOWER_UP/) print n}' /srv/lab/ip_link.txt | sort > /tmp/nolink.txt\ncat /tmp/nolink.txt\n\n# UP 은 관리자가 올렸다는 뜻(ip link set up), LOWER_UP 은 아래 계층(케이블·부모 장치)이 살아 있다는 뜻이다. 켜 두었는데 케이블이 빠지면 NO-CARRIER 가 붙고(vlan 같은 위 장치는 state LOWERLAYERDOWN), 관리자가 내린 장치는 UP 이 없고 state DOWN 이다. 둘 다 state 가 DOWN 처럼 보여도 플래그로 구분한다",
     S2, [chk('입력 파일을 바꾸지 않았다', 'grep -q "^1: lo: " /srv/lab/ip_link.txt'),
          chk('저장한 이름이 맞다', r"""perl -e 'open F,"/srv/lab/ip_link.txt"; my @e; while(<F>){ if(/^\d+: ([^:\s@]+)(?:\@\S+)?: <([^>]*)>/){ my ($n,$f)=($1,$2); my %h=map{$_=>1}split /,/,$f; push @e,$n if $h{UP} && !$h{LOWER_UP}; } } @e=sort @e; open G,"/tmp/nolink.txt"; my @g; while(<G>){ s/^\s+|\s+$//g; push @g,$_ if length } @g=sort @g; exit(!(@e>0 && "@e" eq "@g"))'""")])
# 3
b.nt('모든 주소로 열려 있는 LISTEN 포트',
     '이 서버에는 연습용 서버 여섯 개가 서로 다른 주소에 묶여(bind) TCP 포트에서 연결을 기다리고 있습니다. 어떤 것은 이 서버 안에서만, 어떤 것은 어느 네트워크 주소로 들어와도 받습니다. **모든 주소로 연결을 받는 포트**만 오름차순으로 한 줄에 하나씩 `/tmp/ports_open.txt` 에 저장하세요. (숫자만)',
     '`ss` 의 Local Address 칸을 읽어 보세요. 모든 주소를 뜻하는 표기가 한 가지만 있지 않습니다.',
     "ss -ltn\nss -ltnH | awk '$4 ~ /^(0\\.0\\.0\\.0|\\*|\\[::\\]):/ {n=split($4,a,\":\"); print a[n]}' | sort -n > /tmp/ports_open.txt\ncat /tmp/ports_open.txt\n\n# 127.0.0.1 이나 [::1] 에만 묶인 포트는 바깥에서 닿지 않는다. 0.0.0.0(IPv4 전부), [::] 와 *(IPv6 전부, 보통 IPv4 도 함께)는 모든 주소로 받는다",
     S3, [chk('연습용 서버가 모두 살아 있다', '[ "$(ss -ltnp | grep -c \'"nc"\')" -ge 6 ]'),
          chk('저장한 포트 목록이 맞다', "ss -ltnH | awk '{print $4}' | grep -E '^(0\\.0\\.0\\.0|\\*|\\[::\\]):' | sed 's/.*://' | sort -n > /tmp/.exp3.out; tr -d ' \\r' < /tmp/ports_open.txt > /tmp/.got3.out; [ -s /tmp/.exp3.out ] && cmp -s /tmp/.exp3.out /tmp/.got3.out; r=$?; rm -f /tmp/.exp3.out /tmp/.got3.out; exit $r")])
# 4
b.nt('ss -s 의 숫자와 실제 접속자 수',
     '9210 포트의 서비스에는 클라이언트가 여러 개 접속해 있고, 9211 포트의 다른 서비스에도 접속자가 있습니다(모두 이 서버 안에서 맺은 연결입니다). 두 가지를 저장하세요. (1) `ss -s` 의 TCP 요약에 나오는 **estab 값**을 `/tmp/estab.txt` 에, (2) 지금 **9210 서비스에 접속해 있는 클라이언트 수**를 `/tmp/clients.txt` 에. 숫자만 적습니다.',
     '한 연결은 양쪽 끝에 소켓이 하나씩 있습니다. `ss` 의 상태·포트 조건 필터를 쓰면 한쪽 끝만 골라 셀 수 있습니다.',
     "ss -s\nss -s | awk '/^TCP:/{for (i=1;i<=NF;i++) if ($i==\"(estab\") {gsub(/,/,\"\",$(i+1)); print $(i+1)}}' > /tmp/estab.txt\nss -tnH state established '( sport = :9210 )' | wc -l > /tmp/clients.txt\ncat /tmp/estab.txt /tmp/clients.txt\n\n# 같은 서버 안의 연결은 클라이언트 끝과 서버 끝이 모두 소켓이라 estab 은 연결 수의 두 배로 나온다. 한쪽(sport = 서버 포트)만 골라야 접속자 수가 된다",
     S4, [chk('두 서비스의 접속이 그대로 살아 있다', '[ "$(ss -tnH state established "( sport = :9210 )" | wc -l)" -ge 3 ] && [ "$(ss -tnH state established "( sport = :9211 )" | wc -l)" -ge 1 ]'),
          chk('estab 값이 맞다', "ss -s | awk '/^TCP:/{for (i=1;i<=NF;i++) if ($i==\"(estab\") {gsub(/,/,\"\",$(i+1)); print $(i+1)}}' > /tmp/.exp4.out; tr -d ' \\r\\n' < /tmp/estab.txt > /tmp/.got4.out; echo >> /tmp/.got4.out; [ -s /tmp/.exp4.out ] && cmp -s /tmp/.exp4.out /tmp/.got4.out; r=$?; rm -f /tmp/.exp4.out /tmp/.got4.out; exit $r"),
          chk('접속자 수가 맞다', "ss -tnH state established '( sport = :9210 )' | wc -l | tr -d ' ' > /tmp/.exp4.out; tr -d ' \\r\\n' < /tmp/clients.txt > /tmp/.got4.out; echo >> /tmp/.got4.out; [ -s /tmp/.exp4.out ] && cmp -s /tmp/.exp4.out /tmp/.got4.out; r=$?; rm -f /tmp/.exp4.out /tmp/.got4.out; exit $r")])
# 5
b.nt('데이터를 읽지 않아 쌓이는 클라이언트',
     '`feed-hub` 가 클라이언트 세 개(`agent-logs`, `agent-metrics`, `agent-cache`)에 데이터를 보냈는데, 그중 하나는 받은 데이터를 읽지 않고 가만히 있어 소켓에 쌓아 두고 있습니다. `ss` 로 찾아서 **그 프로세스만** 종료하세요. `feed-hub` 와 나머지 둘은 그대로 두어야 합니다.',
     '연결이 ESTAB 이어도 수신 큐(Recv-Q)가 계속 0 이 아닌 소켓은 앱이 읽어 가지 않는 것입니다. 프로세스까지 보여 주는 옵션이 필요합니다.',
     "ss -tnp\npid=$(ss -tnpH | awk '$2 > 0 {print $6}' | sed 's/.*pid=\\([0-9]*\\).*/\\1/')\necho $pid\nkill $pid\nss -tnp\n\n# Recv-Q 가 쌓이는 쪽이 읽지 않는 쪽이다. 서버(feed-hub) 쪽 소켓은 Recv-Q 가 0 이라 서버를 의심하면 안 된다. 쌓인 채로 두면 상대의 전송 창이 닫혀 서버 쪽 Send-Q 도 막힌다",
     S5, [chk('feed-hub 는 그대로 살아 있다', 'pgrep -x feed-hub >/dev/null'),
          chk('프로세스를 하나만 종료했다', '[ "$(pgrep -c -x \'agent-.*\')" = 2 ] && [ "$(ss -tnpH state established | grep -c \'"agent-\')" = 2 ]'),
          chk('받은 데이터를 쌓아 두는 소켓이 없다', 'i=0; n=1; while [ $i -lt 6 ]; do ss -tnH > /tmp/.q5.out; n=$(awk \'$2 > 0 {c++} END {print c+0}\' /tmp/.q5.out); [ "$n" = 0 ] && break; sleep 0.5; i=$((i+1)); done; rm -f /tmp/.q5.out; [ "$n" = 0 ]')])
# 6
b.nt('재전송을 가장 많이 겪은 연결',
     '`/srv/lab/ss_ti.txt` 는 `ss -ti` 로 뽑은 연결 목록입니다. 연결마다 두 줄이고, 둘째 줄의 정보에 재전송 필드가 있습니다. 재전송을 **누계로 가장 많이** 겪은 연결의 **상대 주소:포트**(Peer Address:Port 칸의 값 그대로)를 `/tmp/bad_peer.txt` 에 한 줄로 저장하세요.',
     '재전송 필드의 슬래시 앞 숫자는 지금 아직 회복하지 못한 재전송 수입니다. 뒤 숫자는 무엇일지 생각해 보세요. 재전송이 없는 연결은 그 필드가 아예 없습니다.',
     "cat /srv/lab/ss_ti.txt\nawk '/^ESTAB/{p=$5} /retrans:/{match($0,/retrans:[0-9]+\\/[0-9]+/); split(substr($0,RSTART+8,RLENGTH-8),a,\"/\"); if (a[2]+0 > m) {m=a[2]+0; best=p}} END{print best}' /srv/lab/ss_ti.txt > /tmp/bad_peer.txt\ncat /tmp/bad_peer.txt\n\n# retrans:현재/누계 — 앞은 지금 아직 회복하지 못한 재전송 수, 뒤는 연결이 시작된 뒤의 누적이다. 누계가 크면 그 경로에서 패킷이 자주 사라지는 것이고, rtt 만 큰 연결은 느릴 뿐 손실은 아니다",
     S6, [chk('입력 파일을 바꾸지 않았다', 'grep -q "^State Recv-Q" /srv/lab/ss_ti.txt'),
          chk('저장한 주소가 맞다', r"""perl -e 'open F,"/srv/lab/ss_ti.txt"; my ($p,%t); while(<F>){ if(/^ESTAB\s+\d+\s+\d+\s+\S+\s+(\S+)/){$p=$1} elsif(/retrans:(\d+)\/(\d+)/ && $p){ $t{$p}=$2 } } my @s=sort {$t{$b}<=>$t{$a}} keys %t; open G,"/tmp/bad_peer.txt"; my @g; while(<G>){ s/^\s+|\s+$//g; push @g,$_ if length } exit(!(@s>1 && $t{$s[0]}>$t{$s[1]} && @g==1 && $g[0] eq $s[0]))'""")])
# 7
b.nt('포트가 가는 트래픽 클래스의 보장 속도',
     '`/srv/lab/tc_class.txt` 는 `tc class show`, `/srv/lab/tc_filter.txt` 는 `tc filter show` 출력입니다. `/srv/lab/port.txt` 에 적힌 포트가 **목적지 포트**인 트래픽은 어느 클래스로 보내지는지 필터에서 찾고, 그 클래스에 **보장된 속도(rate)** 를 출력에 보이는 표기 그대로 `/tmp/rate.txt` 에 저장하세요. (예: `20Mbit`)',
     'u32 필터의 `match` 값은 16진수이고 `at 20` 은 TCP 헤더 첫 4바이트(출발·목적지 포트)를 가리킵니다. 슬래시 뒤 마스크가 어느 쪽 포트를 보는지 보세요. 클래스에는 rate 와 ceil 이 따로 있습니다.',
     "cat /srv/lab/port.txt\nhex=$(printf '%04x' $(cat /srv/lab/port.txt))\nflow=$(awk -v h=\"0000$hex/0000ffff\" '/flowid/{f=$0} index($0, \"match \" h \" at 20\"){print f}' /srv/lab/tc_filter.txt | sed 's/.*flowid \\(1:[0-9]*\\).*/\\1/')\necho $flow\ngrep \"^class htb $flow \" /srv/lab/tc_class.txt | sed 's/.* rate \\([^ ]*\\) .*/\\1/' > /tmp/rate.txt\ncat /tmp/rate.txt\n\n# match 00001f90/0000ffff at 20 은 목적지 포트 8080 이다(마스크 0000ffff 가 아래 두 바이트). 1f900000/ffff0000 은 출발 포트라 같은 숫자여도 다른 클래스를 가리킨다. rate 는 보장, ceil 은 남는 대역을 빌려 쓸 때의 상한이다",
     S7, [chk('입력 파일을 바꾸지 않았다', 'grep -q "^class htb 1:1 root" /srv/lab/tc_class.txt && [ "$(grep -c flowid /srv/lab/tc_filter.txt)" = 6 ]'),
          chk('저장한 속도가 맞다', r"""perl -e 'open P,"/srv/lab/port.txt"; my $port=<P>; chomp $port; my $hex=sprintf("0000%04x",$port); open F,"/srv/lab/tc_filter.txt"; my ($f,$flow); while(<F>){ if(/flowid 1:(\d+)/){$f=$1} elsif(/match ([0-9a-f]{8})\/([0-9a-f]{8}) at 20/ && $1 eq $hex && $2 eq "0000ffff"){$flow=$f} } open C,"/srv/lab/tc_class.txt"; my $rate; while(<C>){ $rate=$1 if $flow && /^class htb 1:$flow .* rate (\S+) ceil/ } open G,"/tmp/rate.txt"; my @g; while(<G>){ s/^\s+|\s+$//g; push @g,$_ if length } exit(!($rate && @g==1 && lc($g[0]) eq lc($rate)))'""")])
# 8
b.nt('이미 붙어 있는 지연 설정 바꾸기',
     '`eth0` 의 root qdisc 로 이미 `netem delay 100ms loss 5%` 가 붙어 있는데, 시험 조건이 바뀌어 **200ms 지연과 2% 손실**로 고쳐야 합니다. qdisc 를 지우지 않고 그 자리에서 값을 바꾸는 **`tc` 명령 한 줄**을 `/tmp/netem.txt` 에 적으세요. 샌드박스에서는 qdisc 를 바꿀 권한이 없어 실행하지 않고 파일에만 적습니다. (줄 끝에 `#` 주석을 붙여도 됩니다)',
     '이미 있는 노드에 같은 방식으로 다시 붙이면 어떻게 되는지 생각해 보세요. 하위 동작은 만들기, 바꾸기, 지우기 외에도 있습니다.',
     "echo 'tc qdisc change dev eth0 root netem delay 200ms loss 2%' > /tmp/netem.txt\ncat /tmp/netem.txt\n\n# add 는 이미 있으면 File exists 로 실패한다. change 는 있는 qdisc 의 값을 바꾸고, replace 는 있으면 바꾸고 없으면 만든다. 확인은 tc qdisc show dev eth0",
     S8, joined('/tmp/netem.txt', [
         chk('한 줄 명령이다', '[ "$(grep -c . /tmp/netem.txt)" = 1 ]'),
         chk('기존 qdisc 의 값을 바꾸는 명령이다', r"""perl -e 'open F,"/tmp/netem.txt"; my $l=<F>; $l =~ s/\s+#.*$//; $l =~ s/^\s+|\s+$//g; my @t=split " ", $l; shift @t if @t && $t[0] eq "sudo"; exit 1 unless @t>=8 && join(" ",@t[0..5]) =~ /^tc qdisc (change|replace) dev eth0 root$/; splice(@t,0,6); if(@t && $t[0] eq "handle"){ shift @t; my $h=shift @t; exit 1 unless defined $h && $h =~ /^\d+:\d*$/ } exit 1 unless @t && $t[0] eq "netem"; shift @t; my %h; while(@t){ my $k=shift @t; if($k eq "delay"){ $h{d}=shift @t } elsif($k eq "loss"){ my $v=shift @t; $v=shift @t if defined $v && $v eq "random"; $h{l}=$v } else { exit 1 } } exit(!(defined $h{d} && $h{d} =~ /^200(\.0+)?ms$/ && defined $h{l} && $h{l} =~ /^2(\.0+)?%?$/))'""")]))
# 9
b.choice('tc -s 의 backlog', '`tc -s qdisc show dev eth0` 출력에 `backlog 4380b 3p` 라는 줄이 있습니다. 이 줄이 뜻하는 것으로 가장 알맞은 것은?', '지금 이 순간의 값인지, 지금까지 쌓인 합계인지 구분해 보세요.',
         ['지금 큐에서 전송을 기다리는 데이터가 4380바이트, 3개 패킷이다', '지금까지 큐가 가득 차서 버린 데이터가 4380바이트, 3개 패킷이다', '이 큐가 한 번에 담을 수 있는 최대 크기가 4380바이트, 3개 패킷이다', '지난 1초 동안 전송을 마친 데이터가 4380바이트, 3개 패킷이다'], 0,
         '`backlog` 는 지금 큐에 쌓여 전송을 기다리는 양(바이트와 패킷 수)입니다. 값이 계속 큰 채로 줄지 않으면 보내는 속도가 못 따라가는 것입니다. 버려진 패킷은 같은 출력의 `(dropped N, overlimits N requeues N)` 에 누계로 나오고, 큐의 최대 크기는 `limit` 설정입니다.')
# 10
b.fill('ip 출력을 JSON 으로', '스크립트가 `lo` 의 주소 정보를 파싱하기 쉽도록 `ip` 가 **JSON 형식**으로 출력하게 하려 합니다. 빈칸을 채우세요.', '`ip` 의 출력 형식 옵션은 한 글자씩입니다. JSON 은 어느 글자일지 생각해 보세요.',
       'ip -{0} addr show lo', ['j', 'o', 'c', 's'], [0],
       '`-j`(`-json`)는 JSON, `-o`(`-oneline`)는 한 인터페이스를 한 줄로, `-c`(`-color`)는 색을, `-s`(`-stats`)는 통계를 더합니다. 한 줄 형식은 awk·grep 으로, JSON 은 jq 같은 도구로 다루기 좋습니다.')
# 11
b.order('지연을 걸어 시험하는 절차', '서버의 `eth0` 에 시험용 지연을 걸어 상대 서비스의 반응을 보려 합니다. 원칙은 세 가지입니다. 바꾸기 전에 지금 상태를 남겨 둔다. 시험이 끝나야 지연을 걷어 낸다. 마지막에는 원래대로 돌아왔는지 확인한다. 올바른 순서로 놓으세요.', '각 단계가 바로 앞 단계의 결과를 필요로 하는지 따져 보세요.',
        ['`tc qdisc del dev eth0 root` 로 지연을 걷어 낸다', '`tc qdisc show dev eth0` 로 지금 붙어 있는 qdisc 를 기록해 둔다', '`tc qdisc show dev eth0` 로 처음 기록과 같아졌는지 확인한다', '`ping` 으로 왕복 시간이 늘어났는지 확인한다', '`tc qdisc add dev eth0 root netem delay 100ms` 로 지연을 건다'], [1, 4, 3, 0, 2],
        '변경 전에 상태를 기록해 두어야 나중에 같은지 비교할 수 있습니다. 지연을 건 뒤 ping 으로 효과를 확인하고, 시험이 끝나면 root qdisc 를 지워 원래대로 돌립니다. 마지막 확인은 처음 기록과 비교하는 것입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/ip_addr.txt

# preferred_lft 0sec 인 줄과 바로 윗줄(주소)만 골라 본다
grep -B1 'preferred_lft 0sec' /srv/lab/ip_addr.txt

''' + EX + '''# inet6 가 아니라 inet 으로 시작하는 쪽이 IPv4 주소다
echo 192.0.2.77/24 > /tmp/old_ip.txt

# preferred_lft 가 0 이 되면 deprecated 표시가 붙는다. 갱신(DHCP 등)이 멈췄다는 신호다. IPv6 는 새 연결의 출발 주소로 피하지만 IPv4 는 그대로 고를 수 있어 눈에 띄는 경고 없이 지나치기 쉽다. valid_lft 까지 끝나면 커널이 주소를 지운다''',
    2: '''# 플래그가 있는 줄만 본다
grep '<' /srv/lab/ip_link.txt

# 그중 LOWER_UP 이 없는 줄만 남기고, 다시 UP 이 있는 줄만 남긴다 (M-DOWN 만 있는 줄이 빠진다)
grep '<' /srv/lab/ip_link.txt | grep -v LOWER_UP | grep 'UP>'

''' + EX + '''# 남은 줄의 이름을 적는다. eno1.120@eno1 은 @ 앞까지만 적는다
printf 'eno1\\neno1.120\\nens3f0\\n' > /tmp/nolink.txt

# UP 은 관리자가 올렸다는 뜻(ip link set up), LOWER_UP 은 아래 계층(케이블·부모 장치)이 살아 있다는 뜻이다. 켜 두었는데 케이블이 빠지면 NO-CARRIER 가 붙고(vlan 같은 위 장치는 state LOWERLAYERDOWN), 관리자가 내린 장치는 UP 이 없고 state DOWN 이다''',
    3: '''ss -ltn

''' + EX + '''# Local Address 가 0.0.0.0, * 또는 [::] 인 줄의 포트만 작은 것부터 적는다. 127.0.0.x 와 [::1] 은 뺀다
printf '9312\\n9455\\n9701\\n' > /tmp/ports_open.txt

# 127.0.0.x 나 [::1] 에만 묶인 포트는 바깥에서 닿지 않는다. 0.0.0.0(IPv4 전부), [::] 와 *(IPv6 전부, 보통 IPv4 도 함께)는 모든 주소로 받는다''',
    4: '''# TCP: 줄의 괄호 안 estab 뒤 숫자
ss -s

# 서버 쪽 소켓(출발 포트가 9210)만 고르면 한 줄이 접속자 한 명이다
ss -tnH state established '( sport = :9210 )' | wc -l

''' + EX + '''# 읽은 두 값을 적는다
echo 14 > /tmp/estab.txt
echo 5 > /tmp/clients.txt

# 같은 서버 안의 연결은 클라이언트 끝과 서버 끝이 모두 소켓이라 estab 은 연결 수의 두 배로 나온다. 한쪽(sport = 서버 포트)만 골라야 접속자 수가 된다''',
    5: '''# -p 는 프로세스까지 보여 준다. Recv-Q 가 0 이 아닌 줄을 찾는다
ss -tnp

''' + EX + '''# 그 줄의 users:(("agent-...",pid=숫자)) 에서 pid 를 읽어 종료한다
kill 1234

ss -tnp

# Recv-Q 가 쌓이는 쪽이 읽지 않는 쪽이다. 서버(feed-hub) 쪽 소켓은 Recv-Q 가 0 이라 서버를 의심하면 안 된다. 쌓인 채로 두면 상대의 전송 창이 닫혀 서버 쪽 Send-Q 도 막힌다''',
    6: '''# 재전송 필드가 있는 줄과 바로 윗줄(주소)을 함께 보되, 필요한 부분만 뽑는다
grep -oE '^ESTAB.*| retrans:[0-9]+/[0-9]+' /srv/lab/ss_ti.txt

''' + EX + '''# retrans:앞/뒤 에서 뒤 숫자(누계)가 가장 큰 것의 바로 윗줄에서, 마지막 칸(상대 주소:포트)을 적는다
echo 192.0.2.41:5432 > /tmp/bad_peer.txt

# retrans:현재/누계 — 앞은 지금 아직 회복하지 못한 재전송 수, 뒤는 연결이 시작된 뒤의 누적이다. 누계가 크면 그 경로에서 패킷이 자주 사라지는 것이고, rtt 만 큰 연결은 느릴 뿐 손실은 아니다''',
    7: '''# 포트 번호를 네 자리 16진수로 바꾼다. 8080 이면 1f90 이다
cat /srv/lab/port.txt
printf '%04x\\n' $(cat /srv/lab/port.txt)

''' + EX + '''# 목적지 포트는 뒤 네 자리다. 바로 윗줄의 flowid 가 가는 클래스다
grep -B1 'match 00001f90/0000ffff' /srv/lab/tc_filter.txt

# 그 클래스 줄에서 rate 뒤의 값을 적는다 (ceil 이 아니다)
grep 'class htb 1:20 ' /srv/lab/tc_class.txt
echo 20Mbit > /tmp/rate.txt

# match 00001f90/0000ffff at 20 은 목적지 포트 8080 이다(마스크 0000ffff 가 아래 두 바이트). 1f900000/ffff0000 은 출발 포트라 같은 숫자여도 다른 클래스를 가리킨다. rate 는 보장, ceil 은 남는 대역을 빌려 쓸 때의 상한이다''',
})

if __name__ == '__main__':
    preview(b)
