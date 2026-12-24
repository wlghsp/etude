import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 804: 단원 4(리눅스 운영과 장애 대응)의 짝 실습. 주제 "연결이 이상할 때": 증거(파일·로그·캡처·실제 소켓)를 읽고 어디서 어떻게 막혔는지 가린다.
# 비교한 기존 세트(DB 의 리눅스·네트워크 terminal/quiz 전체 + 형제 파일 set641~set803 의 과제·퀴즈 제목):
#  18·36·81·235·570 (/etc/hosts 에 이름 등록·getent 로 해석 확인·hosts 가 DNS 를 덮는다·resolv.conf 읽기·nsswitch 의 hosts: 줄 "읽기"), 679(첫 줄이 이기는 hosts 중복 고치기), 729(마운트된 hosts 에 sed -i),
#  517(Connection refused ①②③·refused/timed out 로그 가리기), 565·18(nc -zv 거부 비교·curl 종료 코드 7), 574(tcpdump 텍스트에서 SYN 재전송 수·RST 낸 쪽·DNS 짝·핸드셰이크 읽기), 759(ss 소켓 큐·모든 주소 LISTEN),
#  379·517(127.0.0.1 로만 듣는 서버 퀴즈), 762(시각 표기·시간대가 다른 로그 맞추기), 795(로그 공백 시간), 75(chronyc 퀴즈), 649·650(timeout/retry), 662(epoch→서울·UTC).
# 이 세트의 새 점 (같은 도구·같은 상황이 위 세트에 없다):
#  1 hosts 와 DNS 가 다른 주소를 답하는 "묵은 줄" 을 전부 골라내기 — 570·679 는 이름 하나의 해석 결과나 첫 줄 고치기. 여기는 getent 로 조회 출처(files/dns)를 갈라 이름 열두 개를 대조한다(별칭 줄·중복 줄·주석 줄·DNS 에 없는 이름이 함정). dig 가 없는 이미지에서 쓰는 방법.
#  2 DNS 이름만 안 풀리는 nsswitch 줄 고치기 — 81 은 hosts: 줄을 읽기만 한다. 여기는 files 가 못 찾으면 dns 로 넘어가지 못하게 막는 조건이 걸린 줄을 직접 고치고, hosts 우선은 지킨다.
#  3 실제 소켓 여섯 개의 실패 모습을 curl 의 종료 코드·메시지로 가르기 — 517 은 refused/timed out 로그 문장 분류, 18·235 는 종료 코드 7 하나. 여기는 refused·연결 단계 무응답·연결 뒤 무응답·빈 응답·RST 를 살아 있는 포트에서 직접 구분한다.
#  4 ::1 에서만 듣는 서비스를 127.0.0.1·::1 양쪽 클라이언트가 쓰게 다시 띄우기 — 517② 는 127.0.0.1 → 자기 주소(IPv4 안에서). 여기는 주소 "종류"(IPv4/IPv6)가 다르고 이중 스택으로 듣는 방법.
#  5 localhost 가 ::1 로 먼저 풀려 첫 주소만 쓰는 옛 앱이 실패 — 서비스는 건드리지 않고 이름 풀이 순서(gai.conf·hosts)로 해결. 4 는 서버 쪽, 이 과제는 풀이 쪽.
#  6 서버 넷의 로그에서 시계가 틀어진 한 대와 틀어진 정도 구하기 — 762 는 표기·시간대(정수 시간) 변환, 795 는 공백 구간. 여기는 같은 요청이 계단식으로 찍힌 흔적에서 "받은 시각이 보낸 시각보다 이른" 모순으로 초 단위 어긋남을 계산한다.
#  7 여섯 개 캡처의 장애 위치를 가리기 — 574 는 한 캡처에서 값 하나 뽑기. 여기는 16진수 덤프(TLS 경고 레코드)와 시각 차이(핸드셰이크 왕복 vs 요청 후 응답 지연)까지 읽어 drop·refused·alert·reset·slowapp·slownet 으로 분류한다.
# 퀴즈: 서버 쪽 캡처에 SYN-ACK 재전송만 반복(574 의 quiz 는 클라이언트의 SYN 반복), curl 에서 IPv4 로만 시험하는 옵션(fill), 시계가 틀어진 서버를 가려 바로잡는 순서(order, 75 는 chronyc 읽기 quiz).
# 샌드박스(etude-linux): tcpdump·dig·nslookup·host 없음 → 캡처는 tcpdump -nn -X 모양의 샘플 파일로, DNS 는 이 컨테이너 안(127.0.0.1:53)의 작은 perl 응답기를 쓴다. 학습자는 root 라 resolv.conf·nsswitch.conf·gai.conf 는 쓸 수 있고
#  /etc/hosts 는 docker 마운트라 sed -i 가 안 된다(cat > 는 된다). 시계는 못 바꾸므로 시계 과제는 읽기·계산. IO::Socket::IP 0.41 은 ::1 바인드가 EINVAL 이라 서버는 Socket 모듈로 직접 쓴다.


SALT = 4242
def dnsip(name):
    h = SALT
    for ch in name: h = (h * 31 + ord(ch)) % 100003
    return '192.0.2.%d' % (10 + h % 200)
def section_md5(text): return hashlib.md5(text.encode()).hexdigest()

# 공통: 이전 과제가 남긴 상태(프로세스·hosts·nsswitch·resolv.conf·gai.conf)를 되돌린다. 처음 한 번 원본을 /usr/local/share/etude-orig 에 보관한다.
RESET = r"""cd /
pkill -f '^perl /srv/lab/' 2>/dev/null
mkdir -p /usr/local/share/etude-orig
for f in hosts resolv.conf nsswitch.conf gai.conf; do [ -f /usr/local/share/etude-orig/$f ] || cp /etc/$f /usr/local/share/etude-orig/$f 2>/dev/null; done
cat /usr/local/share/etude-orig/hosts > /etc/hosts
cat /usr/local/share/etude-orig/resolv.conf > /etc/resolv.conf
cat /usr/local/share/etude-orig/nsswitch.conf > /etc/nsswitch.conf
cat /usr/local/share/etude-orig/gai.conf > /etc/gai.conf 2>/dev/null
rm -rf /srv/lab; mkdir -p /srv/lab; rm -f /tmp/stale.txt /tmp/diag.txt /tmp/skew.txt /tmp/cap_class.txt
"""

# 작은 TCP 서버. 동작은 flags 비트로 정한다 (1 요청 읽기, 2 응답 쓰기, 4 RST 로 닫기, 8 닫지 않고 붙들기, 16 대기열 0 + 채워 두기)
SVC_PL = r"""use strict; use Socket qw(:all);
my ($addr, $port, $flags, $body) = @ARGV; $body //= 'hello';
my $v6 = $addr =~ /:/; my $fam = $v6 ? PF_INET6 : PF_INET;
sub sa { $v6 ? pack_sockaddr_in6($port, inet_pton(AF_INET6, $addr)) : pack_sockaddr_in($port, inet_aton($addr)) }
socket(my $l, $fam, SOCK_STREAM, 0) or die "socket: $!";
setsockopt($l, SOL_SOCKET, SO_REUSEADDR, pack('l', 1));
bind($l, sa()) or die "bind: $!";
listen($l, ($flags & 16) ? 0 : 128) or die "listen: $!";
my @keep;
if ($flags & 16) {
  for (1..3) { socket(my $c, $fam, SOCK_STREAM, 0); fcntl($c, 4, fcntl($c, 3, 0) | 2048); connect($c, sa()); push @keep, $c; }
  sleep 7200; exit;
}
while (accept(my $c, $l)) {
  if ($flags & 1) { my $rin = ''; vec($rin, fileno($c), 1) = 1; if (select(my $r = $rin, undef, undef, 1) > 0) { my $x; sysread($c, $x, 4096); } }
  if ($flags & 2) { syswrite($c, "HTTP/1.0 200 OK\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n" . $body); }
  if ($flags & 8) { push @keep, $c; next; }
  if ($flags & 4) { setsockopt($c, SOL_SOCKET, SO_LINGER, pack('ii', 1, 0)); }
  close $c;
}
"""

# 작은 DNS 응답기: example.com/net/org 아래 이름만 A 레코드(192.0.2.x)를 돌려주고 old- 로 시작하는 이름은 없는 이름(NXDOMAIN)
DNS_PL = r"""use strict; use IO::Socket::INET;
my $salt = $ENV{DNS_SALT} // 7;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 53, Proto => 'udp') or die "bind: $!";
my $buf;
while ($s->recv($buf, 512)) {
  my $id = substr($buf, 0, 2); my $p = 12; my @l;
  while (1) { my $n = ord(substr($buf, $p, 1)); last if $n == 0; push @l, substr($buf, $p + 1, $n); $p += $n + 1; }
  my $q = substr($buf, 12, $p + 5 - 12); my $qtype = unpack('n', substr($buf, $p + 1, 2));
  my $name = lc join('.', @l);
  my $known = $name =~ /\.example\.(com|net|org)$/ && $name !~ /^old-/;
  my $resp;
  if (!$known) { $resp = $id . pack('n', 0x8183) . pack('nnnn', 1, 0, 0, 0) . $q; }
  elsif ($qtype == 1) {
    my $h = $salt; $h = ($h * 31 + ord($_)) % 100003 for split //, $name;
    $resp = $id . pack('n', 0x8180) . pack('nnnn', 1, 1, 0, 0) . $q . pack('nnnNn', 0xc00c, 1, 1, 30, 4) . pack('C4', 192, 0, 2, 10 + $h % 200);
  } else { $resp = $id . pack('n', 0x8180) . pack('nnnn', 1, 0, 0, 0) . $q; }
  $s->send($resp);
}
"""

# DNS 응답기를 띄우고 resolv.conf 를 그쪽으로 돌린다 (조회 시간 제한을 짧게)
DNS_UP = r"""cat > /srv/lab/dns.pl <<'EOF'
""" + DNS_PL + r"""EOF
DNS_SALT=4242 setsid perl /srv/lab/dns.pl </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/dns.pid
printf 'nameserver 127.0.0.1\noptions timeout:1 attempts:1\n' > /etc/resolv.conf
i=0; until getent -s dns hosts probe.example.com >/dev/null 2>&1 || [ $i -ge 20 ]; do i=$((i+1)); sleep 0.3; done
"""

SVC_UP = r"""cat > /srv/lab/svc.pl <<'EOF'
""" + SVC_PL + r"""EOF
"""

# ---------- 1 묵은 hosts 줄
H1 = "# --- 서비스 주소 (여러 사람이 손으로 적음) ---\n" + "\n".join([
    "10.31.8.14\tbilling.example.com orders.example.com",
    dnsip("reports.example.com") + "\treports.example.com",
    "10.27.140.9\tsearch.example.com",
    "10.50.162.242\told-nas.example.com",
    "10.38.19.3\tmailer.example.com",
    dnsip("auth.example.com") + "\tauth.example.com",
    "# 10.22.5.5\tqueue.example.com",
    "10.44.2.2\treports.example.com",
    dnsip("mailer.example.com") + "\tmailer.example.com"]) + "\n"
H1_MD5 = section_md5(H1)
STALE_ANS = "billing.example.com\nmailer.example.com\norders.example.com\nsearch.example.com"
STALE = RESET + DNS_UP + "cat >> /etc/hosts <<'EOF'\n" + H1 + "EOF\n"

# ---------- 2 nsswitch
H2 = "# --- 사내 이름 ---\n10.30.12.34\tvault.example.net\n203.0.113.77\tintranet.example.com\n"
H2_MD5 = section_md5(H2)
NSS = RESET + DNS_UP + "perl -pi -e 's/^hosts:.*/hosts:          files [NOTFOUND=return] dns/' /etc/nsswitch.conf\ncat >> /etc/hosts <<'EOF'\n" + H2 + "EOF\n"

# ---------- 3 여섯 포트
PORTS = RESET + SVC_UP + r"""perl <<'EOP'
use strict; srand(time ^ ($$ << 2));
my @m = (3, 1, 5, 9, 16, 0);
for (my $i = $#m; $i > 0; $i--) { my $j = int rand($i + 1); @m[$i, $j] = @m[$j, $i]; }
my %u; my @p; while (@p < 6) { my $x = 20000 + int rand 9000; push @p, $x unless $u{$x}++; }
open(my $o, '>', '/srv/lab/ports.txt'); print $o "$_\n" for @p; close $o;
for my $i (0..5) { next if $m[$i] == 0; system("setsid perl /srv/lab/svc.pl 127.0.0.1 $p[$i] $m[$i] ok </dev/null >/dev/null 2>&1 & echo \$! >> /srv/lab/svc.pids"); }
EOP
sleep 1
"""

# ---------- 4 ::1 에서만 듣는 서비스
API_P = 24817
API_T = 'tok-4817-restore'
API6 = RESET + SVC_UP + f"""P={API_P}; T={API_T}
echo $P > /srv/lab/api.port; echo $T > /srv/lab/api.token
printf 'app      http://127.0.0.1:%s/\\nmonitor  http://[::1]:%s/\\n' $P $P > /srv/lab/clients.txt
setsid perl /srv/lab/svc.pl ::1 $P 3 $T </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/api.pid
sleep 1
"""

# ---------- 5 localhost 가 ::1 로 먼저 풀리는 옛 앱
OLDAPP_PL = r"""use strict; use Socket qw(:all);
my %c; open(my $f, '<', '/srv/lab/oldapp.conf') or die "conf: $!\n";
while (<$f>) { chomp; $c{$1} = $2 if /^(\w+)=(.*)$/; }
my ($err, @res) = getaddrinfo($c{host}, $c{port}, { socktype => SOCK_STREAM });
die "resolve: $err\n" if $err;
my $r = $res[0];
socket(my $s, $r->{family}, SOCK_STREAM, 0) or die "socket: $!\n";
local $SIG{ALRM} = sub { die "timeout\n" }; alarm 4;
connect($s, $r->{addr}) or die "connect failed: $!\n";
syswrite($s, "GET / HTTP/1.0\r\nHost: $c{host}\r\n\r\n");
my $buf = ''; while (sysread($s, my $x, 4096)) { $buf .= $x; }
$buf =~ s/^.*?\r\n\r\n//s; print $buf;
"""
OLDAPP_MD5 = hashlib.md5(OLDAPP_PL.encode()).hexdigest()

LOC_P = 24933
LOC_T = 'tok-4933-resolve'
LOCALH = RESET + SVC_UP + "cat > /srv/lab/oldapp.pl <<'EOF'\n" + OLDAPP_PL + f"""EOF
printf 'host=localhost\\nport=%s\\n' {LOC_P} > /srv/lab/oldapp.conf
echo {LOC_T} > /srv/lab/oldapp.token
setsid perl /srv/lab/svc.pl 127.0.0.1 {LOC_P} 3 {LOC_T} </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/svc.pid
sleep 1
"""

# ---------- 6 시계가 틀어진 서버 로그
SKEW = RESET + r"""mkdir -p /srv/lab/logs
perl <<'EOP'
use strict; use Time::Local; srand(806);
my @chain = qw(lb web app db);
my $bad = (qw(web app db))[int rand 3]; my $mag = 45 + int rand 340; my $skew = (rand() < 0.5 ? -1 : 1) * $mag;
my %off = map { $_ => (rand() - 0.5) * 0.2 } @chain; $off{lb} = 0; $off{$bad} = $skew;
my $base = timegm(0, int rand 50, 9 + int rand 8, 26, 10, 2026);
my %log = map { $_ => [] } @chain;
sub ts { my $t = shift; my @g = gmtime(int $t); return sprintf("%04d-%02d-%02d %02d:%02d:%02d.%03d", $g[5] + 1900, $g[4] + 1, $g[3], $g[2], $g[1], $g[0], int(($t - int $t) * 1000)); }
sub put { my ($h, $true, $line) = @_; my $t = $true + $off{$h}; push @{$log{$h}}, [ $t, ts($t) . " $line" ]; }
my %used; my $t0 = $base;
for my $i (1..40) {
  my $id; do { $id = sprintf("r%04x", int rand 65535) } while $used{$id}++;
  $t0 += 0.4 + rand 2.5;
  my $t = $t0; put('lb', $t, sprintf("lb  INFO  req=%s forward web", $id));
  for my $k (1..3) {
    my $lat = 0.003 + rand 0.05; $lat += 1 + rand 2 if rand() < 0.08; $t += $lat;
    my $h = $chain[$k];
    next if rand() < 0.04;
    put($h, $t, sprintf("%-3s INFO  req=%s recv from=%s", $h, $id, $chain[$k - 1]));
    if ($k < 3) { $t += 0.004 + rand 0.03; put($h, $t, sprintf("%-3s INFO  req=%s forward %s", $h, $id, $chain[$k + 1])); }
  }
  if (rand() < 0.3) { for my $h (@chain) { put($h, $t0 + rand 2, sprintf("%-3s DEBUG health ok", $h)); } }
}
for my $h (@chain) {
  open(my $o, '>', "/srv/lab/logs/$h.log") or die;
  print $o $_->[1], "\n" for sort { $a->[0] <=> $b->[0] } @{$log{$h}};
  close $o;
}
EOP
"""

# ---------- 7 캡처 여섯 개
CAPS = RESET + r"""mkdir -p /srv/lab/caps
perl <<'EOP'
use strict; use Socket qw(inet_aton); srand(807);
my @cls = qw(drop refused alert reset slowapp slownet);
for (my $i = $#cls; $i > 0; $i--) { my $j = int rand($i + 1); @cls[$i, $j] = @cls[$j, $i]; }
my %FL = (S => 0x02, A => 0x10, P => 0x08, F => 0x01, R => 0x04);
sub cksum { my $d = shift; $d .= "\0" if length($d) % 2; my $s = 0; $s += $_ for unpack('n*', $d); while ($s >> 16) { $s = ($s & 0xffff) + ($s >> 16); } return (~$s) & 0xffff; }
sub hexdump {
  my $b = substr($_[0], 0, 80); my $out = '';
  for (my $o = 0; $o < length($b); $o += 16) {
    my $ch = substr($b, $o, 16); my $hx = join(' ', unpack('(H4)*', $ch)); (my $as = $ch) =~ s/[^\x20-\x7e]/./g;
    $out .= sprintf("\t0x%04x:  %-39s  %s\n", $o, $hx, $as);
  }
  return $out;
}
my $ipid = 0x2a00 + int rand 0x1000;
sub pkt {   # (파일핸들, 시각, 출발 ip, 포트, 도착 ip, 포트, 플래그 글자들, seq, ack, win, 페이로드, 길이)
  my ($fh, $t, $sip, $sp, $dip, $dp, $fl, $seq, $ack, $win, $pay, $len) = @_;
  $pay //= ''; $len //= length $pay; $pay .= "\0" x ($len - length $pay) if $len > length $pay;
  my $bits = 0; $bits |= $FL{$_} for split //, $fl;
  my $tcp = pack('nnNNnnnn', $sp, $dp, $seq, ($fl =~ /A/ ? $ack : 0), (5 << 12) | $bits, $win, 0, 0) . $pay;
  my $ph = inet_aton($sip) . inet_aton($dip) . pack('CCn', 0, 6, length $tcp);
  substr($tcp, 16, 2) = pack('n', cksum($ph . $tcp));
  my $ip = pack('CCnnnCCn', 0x45, 0, 20 + length $tcp, $ipid++, 0x4000, 64, 6, 0) . inet_aton($sip) . inet_aton($dip);
  substr($ip, 10, 2) = pack('n', cksum($ip));
  my $sec = int $t; my $us = int(($t - $sec) * 1e6 + 0.5); if ($us >= 1000000) { $sec++; $us -= 1000000; }
  my $ts = sprintf("%02d:%02d:%02d.%06d", int($sec / 3600) % 24, int($sec / 60) % 60, $sec % 60, $us);
  my $ft = ($fl eq 'A') ? '.' : ($fl =~ /A/ ? ($fl =~ s/A//r) . '.' : $fl);
  my $sq = $len > 0 ? sprintf("seq %u:%u", $seq, $seq + $len) : sprintf("seq %u", $seq);
  my $line = sprintf("%s IP %s.%d > %s.%d: Flags [%s], %s", $ts, $sip, $sp, $dip, $dp, $ft, $sq);
  $line .= sprintf(", ack %u", $ack) if $fl =~ /A/;
  $line .= sprintf(", win %d, length %d\n", $win, $len);
  print $fh $line, hexdump($ip . $tcp);
}
my $C = '192.0.2.50'; my $S = '203.0.113.' . (10 + int rand 80);
for my $n (0..5) {
  my $class = $cls[$n]; my $letter = (qw(a b c d e f))[$n];
  open(my $fh, '>', "/srv/lab/caps/cap_$letter.txt") or die;
  print $fh "tcpdump: listening on eth0, link-type EN10MB (Ethernet), snapshot length 80 bytes\n";
  my $port = $class eq 'alert' ? 443 : 8080; my $cp = 40000 + int rand 20000;
  my $ci = int rand 4e9; my $si = int rand 4e9; my $t = 36000 + int rand 20000 + rand();
  my $req = "GET /api/items HTTP/1.1\r\nHost: shop.example.com\r\nAccept: */*\r\n\r\n"; my $rl = length $req;
  my $resp = "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " . (100 + int rand 800) . "\r\n\r\n";
  my $hello = pack('H*', '16030102000100') . pack('H*', '01fc0303') . join('', map { chr(33 + int rand 90) } 1..30); my $hl = 517;
  my $rtt = 0.0003 + rand 0.0012;
  if ($class eq 'drop') {
    pkt($fh, $t + $_, $C, $cp, $S, $port, 'S', $ci, 0, 64240) for (0, 1.0 + rand 0.01, 3.0 + rand 0.01, 7.0 + rand 0.01);
  } elsif ($class eq 'refused') {
    pkt($fh, $t, $C, $cp, $S, $port, 'S', $ci, 0, 64240);
    pkt($fh, $t + $rtt, $S, $port, $C, $cp, 'RA', 0, $ci + 1, 0);
  } else {
    $rtt = 0.35 + rand 0.5 if $class eq 'slownet';
    pkt($fh, $t, $C, $cp, $S, $port, 'S', $ci, 0, 64240);
    pkt($fh, $t + $rtt, $S, $port, $C, $cp, 'SA', $si, $ci + 1, 65160);
    my $t2 = $t + $rtt + 0.00006; pkt($fh, $t2, $C, $cp, $S, $port, 'A', $ci + 1, $si + 1, 502);
    if ($class eq 'alert') {
      $t2 += 0.0002; pkt($fh, $t2, $C, $cp, $S, $port, 'PA', $ci + 1, $si + 1, 502, $hello, $hl);
      $t2 += $rtt; pkt($fh, $t2, $S, $port, $C, $cp, 'A', $si + 1, $ci + 1 + $hl, 509);
      $t2 += 0.003 + rand 0.004; pkt($fh, $t2, $S, $port, $C, $cp, 'PA', $si + 1, $ci + 1 + $hl, 509, pack('H*', '15030300020228'), 7);
      $t2 += 0.0001; pkt($fh, $t2, $S, $port, $C, $cp, 'FA', $si + 8, $ci + 1 + $hl, 509);
      $t2 += $rtt; pkt($fh, $t2, $C, $cp, $S, $port, 'FA', $ci + 1 + $hl, $si + 9, 502);
    } else {
      $t2 += 0.0002; pkt($fh, $t2, $C, $cp, $S, $port, 'PA', $ci + 1, $si + 1, 502, $req, $rl);
      if ($class eq 'reset') {
        $t2 += $rtt + 0.0004 + rand 0.002; pkt($fh, $t2, $S, $port, $C, $cp, 'RA', $si + 1, $ci + 1 + $rl, 0);
      } else {
        my $think = $class eq 'slowapp' ? 2.4 + rand 4.4 : 0.004 + rand 0.01;
        $t2 += $rtt; pkt($fh, $t2, $S, $port, $C, $cp, 'A', $si + 1, $ci + 1 + $rl, 509);
        my $rt = $t2 + $think - ($class eq 'slowapp' ? 0 : 0); my $rlen = 140 + int rand 700;
        pkt($fh, $rt, $S, $port, $C, $cp, 'PA', $si + 1, $ci + 1 + $rl, 509, $resp, $rlen);
        $rt += $rtt; pkt($fh, $rt, $C, $cp, $S, $port, 'A', $ci + 1 + $rl, $si + 1 + $rlen, 502);
        $rt += 0.0004; pkt($fh, $rt, $S, $port, $C, $cp, 'FA', $si + 1 + $rlen, $ci + 1 + $rl, 509);
        $rt += $rtt; pkt($fh, $rt, $C, $cp, $S, $port, 'FA', $ci + 1 + $rl, $si + 2 + $rlen, 502);
      }
    }
  }
  close $fh;
}
EOP
"""

b = SetBuilder(804, '연결이 이상할 때: 오래된 hosts 줄, 이름 풀이 순서, 실패의 다섯 모습, ::1 과 127.0.0.1, 틀어진 서버 시계, 패킷 캡처로 장애 위치 가리기',
               '접속이 안 되거나 이상하게 느릴 때, 추측하지 않고 증거를 읽어 어디서 어떻게 막혔는지 가립니다. hosts 와 DNS 가 서로 다른 주소를 말하는 이름을 찾고, 이름 풀이 순서 설정을 고치고, 포트 여섯 개의 실패 모습을 curl 로 구분하고, IPv6 에서만 듣는 서비스를 양쪽에서 쓰게 하고, localhost 가 ::1 로 먼저 풀려 실패하는 옛 앱을 고치고, 로그에서 시계가 틀어진 서버를 계산하고, 패킷 캡처를 읽어 연결이 끊긴 위치를 분류합니다.',
               'linux', '리눅스', 4, 90, '🔌',
               [{"title": "nsswitch.conf(5)", "url": "https://man7.org/linux/man-pages/man5/nsswitch.conf.5.html"},
                {"title": "getent(1)", "url": "https://man7.org/linux/man-pages/man1/getent.1.html"},
                {"title": "gai.conf(5)", "url": "https://man7.org/linux/man-pages/man5/gai.conf.5.html"},
                {"title": "curl 종료 코드", "url": "https://curl.se/docs/manpage.html#EXIT"},
                {"title": "tcpdump 매뉴얼", "url": "https://www.tcpdump.org/manpages/tcpdump.1.html"}], 804)

# 1
b.nt('배포 뒤에도 몇몇 이름이 옛 서버로 간다: hosts 와 DNS 의 답이 다른 이름',
     '이 서버는 이름을 풀 때 `/etc/hosts` 를 먼저 보고 없으면 DNS 를 봅니다. 옛 서버 이전 때 손으로 적어 둔 줄이 `/etc/hosts` 에 섞여 있어서, 이름 몇 개는 DNS 가 가리키는 새 서버가 아니라 **hosts 의 옛 주소**로 갑니다. DNS 서버는 이 서버 안(`127.0.0.1`)에서 정상으로 돌고 있습니다. 이 이미지에는 `dig`·`nslookup`·`host` 가 없고 `getent` 가 있습니다.\n\n**지금 실제로 적용되는 hosts 의 주소가 DNS 의 주소와 다른 이름**을 모두 찾아 `/tmp/stale.txt` 에 **한 줄에 하나씩** 저장하세요. 아래를 지키세요.\n\n- 한 줄에 이름이 여러 개 적힌 경우 각 이름을 따로 셉니다.\n- 같은 이름이 여러 줄이면 이름이 풀린 주소 목록의 **첫 번째 주소**(앞 줄의 주소가 먼저 옵니다)로 판단합니다.\n- 주석 줄, 그리고 DNS 에 없는 이름은 제외합니다.\n- `/etc/hosts` 는 고치지 마세요(읽기만).',
     '`getent --help` 를 읽어 보세요.',
     "for n in $(awk '$1 !~ /^#/ {for (i = 2; i <= NF; i++) print $i}' /etc/hosts | sort -u); do\n  f=$(getent -s files hosts $n | awk 'NR==1 {print $1}')\n  d=$(getent -s dns hosts $n | awk 'NR==1 {print $1}')\n  [ -n \"$f\" ] && [ -n \"$d\" ] && [ \"$f\" != \"$d\" ] && echo $n\ndone > /tmp/stale.txt\ncat /tmp/stale.txt\n\n# getent -s files hosts 이름 = hosts 파일만, getent -s dns hosts 이름 = DNS 만. 두 답의 첫 주소가 다르면 hosts 줄이 DNS 를 가리고 있는 것이다. 같은 이름의 중복 줄은 위쪽(첫 줄)이 이기고, 주석 줄과 DNS 에 없는 이름(옛 NAS 같은)은 문제가 되지 않는다",
     STALE, [chk('hosts 파일은 그대로 두었다', "[ \"$(sed -n '/^# --- 서비스 주소/,$p' /etc/hosts | md5sum | cut -d' ' -f1)\" = " + H1_MD5 + " ]"),
             chk('hosts 의 주소가 DNS 와 다른 이름을 빠짐없이, 더도 덜도 아니게 적었다', "got=$(awk 'NF {print $1}' /tmp/stale.txt 2>/dev/null | sort); [ \"$got\" = \"" + STALE_ANS + "\" ]")])

# 2
b.nt('사내 이름은 풀리는데 바깥 이름만 풀리지 않는다',
     '`getent hosts vault.example.net`(`/etc/hosts` 에 있는 사내 이름)은 잘 되는데 `getent hosts www.example.com`, `getent hosts api.example.com` 은 아무것도 안 나옵니다. DNS 서버(`/etc/resolv.conf` 의 `127.0.0.1`)는 정상으로 돌고 있습니다.\n\n이름 풀이 설정을 고쳐서 **hosts 에 없는 이름은 DNS 로 풀리게** 하세요. 단, 아래는 지켜야 합니다.\n\n- `/etc/hosts` 와 `/etc/resolv.conf` 는 고치지 않습니다.\n- hosts 에도 DNS 에도 있는 이름 `intranet.example.com` 은 **hosts 의 주소**로 풀려야 합니다(hosts 우선).',
     '이름을 어느 순서로, 어떤 조건에서 다음 출처로 넘어가며 찾을지는 시스템의 이름 서비스 설정 파일 한 곳에 줄로 적혀 있습니다. 그 줄을 읽어 보세요.',
     "grep '^hosts:' /etc/nsswitch.conf\nsed -i 's/^hosts:.*/hosts:          files dns/' /etc/nsswitch.conf\ngrep '^hosts:' /etc/nsswitch.conf\ngetent hosts www.example.com vault.example.net intranet.example.com\n\n# files [NOTFOUND=return] dns 는 files 에서 \"없음\" 이면 바로 실패로 돌려주고 dns 로 넘어가지 않는다는 뜻이다. [NOTFOUND=return] 을 빼면 files 가 못 찾을 때 dns 로 넘어간다. 순서는 files 먼저라 hosts 에 있는 이름은 계속 hosts 가 이긴다",
     NSS, [chk('hosts 와 resolv.conf 는 그대로다', "[ \"$(sed -n '/^# --- 사내 이름/,$p' /etc/hosts | md5sum | cut -d' ' -f1)\" = " + H2_MD5 + " ] && grep -q '^nameserver 127.0.0.1' /etc/resolv.conf"),
           chk('hosts 에 없는 이름이 DNS 로 풀린다', "! grep -qE 'www[.]example[.]com|api[.]example[.]com' /etc/hosts && [ \"$(getent hosts www.example.com | awk 'NR==1 {print $1}')\" = " + dnsip('www.example.com') + " ] && [ \"$(getent hosts api.example.com | awk 'NR==1 {print $1}')\" = " + dnsip('api.example.com') + " ]"),
           chk('hosts 에 있는 이름은 계속 hosts 의 주소로 풀린다', "[ \"$(getent hosts vault.example.net | awk 'NR==1 {print $1}')\" = 10.30.12.34 ] && [ \"$(getent hosts intranet.example.com | awk 'NR==1 {print $1}')\" = 203.0.113.77 ]")])

# 3
b.nt('같은 서비스인데 포트마다 다르게 실패한다: 여섯 포트의 실패 모습',
     '`/srv/lab/ports.txt` 에 이 서버(`127.0.0.1`)의 포트 여섯 개가 적혀 있습니다. 같은 HTTP 서비스를 가리키지만 포트마다 **실패하는 모습이 다릅니다**(하나는 정상). `curl` 로 각 포트에 요청을 보내 모습을 가려서, `/tmp/diag.txt` 에 **한 줄에 `포트 분류`** 로 여섯 줄을 적으세요. 분류 이름은 아래 여섯 가지입니다.\n\n- `ok` : 정상 응답\n- `refused` : 연결 요청이 즉시 거절됨\n- `blackhole` : 연결 요청에 아무 답이 없어 연결 자체가 맺어지지 않음\n- `silent` : 연결은 맺어지지만 요청을 보내도 응답이 오지 않음\n- `empty` : 연결은 되고 서버가 응답 없이 연결을 정상적으로 닫음\n- `reset` : 연결은 되지만 서버가 연결을 비정상으로 끊어 버림(RST)\n\n포트는 매번 다르게 배정됩니다. 서비스를 끄거나 바꾸지 마세요.',
     '`curl` 은 실패한 이유를 종료 코드와 메시지로 구분해 줍니다. 기다리는 시간을 직접 제한하면 멈춘 곳이 연결 단계인지 응답 단계인지 메시지로 갈립니다. `nc -z` 가 "열렸다" 고 하는 포트가 모두 정상은 아닙니다.',
     "for p in $(cat /srv/lab/ports.txt); do\n  out=$(curl -sS -o /dev/null -w '%{http_code} %{time_connect}' --connect-timeout 2 -m 4 http://127.0.0.1:$p/ 2>/tmp/err.$p); rc=$?\n  case $rc in\n    0) c=ok ;;\n    7) c=refused ;;\n    52) c=empty ;;\n    56) c=reset ;;\n    28) case \"$out\" in *' 0.000000') c=blackhole ;; *) c=silent ;; esac ;;\n  esac\n  echo \"$p $c\"\ndone > /tmp/diag.txt\ncat /tmp/diag.txt\n\n# 7 = Connection refused, 52 = Empty reply from server, 56 = Connection reset by peer. 28(시간 초과)은 두 가지로 갈린다: 연결 단계에서 넘치면 \"Connection timeout after ...\"(연결 시간 time_connect 가 0), 연결 뒤 응답을 못 받으면 \"Operation timed out after ... with 0 bytes received\"(silent). nc -z 는 연결만 되면 열렸다고 하므로 silent 도 열린 포트로 보인다",
     PORTS, [chk('서비스 프로세스를 그대로 두었다', r'''[ "$(sort -u /srv/lab/ports.txt | wc -l)" -eq 6 ] && [ "$(ps -eo args= | awk '$1=="perl" && $2=="/srv/lab/svc.pl" && $3=="127.0.0.1"' | wc -l)" -eq 5 ]'''),
           chk('여섯 포트의 실패 모습을 모두 맞게 가렸다', r'''exp=$(ps -eo args= | awk '$1=="perl" && $2=="/srv/lab/svc.pl" && $3=="127.0.0.1" {c=($5==3?"ok":$5==1?"empty":$5==5?"reset":$5==9?"silent":$5==16?"blackhole":"x"); print $4, c}' | sort)
[ "$(echo "$exp" | awk '{print $2}' | sort | tr '\n' ' ')" = "blackhole empty ok reset silent " ] || exit 1
live=$(echo "$exp" | awk '{print $1}')
r=$(sort -u /srv/lab/ports.txt | while read p; do echo "$live" | grep -qx "$p" || echo "$p"; done)
[ "$(echo "$r" | wc -w)" -eq 1 ] && ! ss -ltn | grep -q ":$r " || exit 1
want=$( { echo "$exp"; echo "$r refused"; } | sort)
got=$(awk 'NF==2 {print $1, tolower($2)}' /tmp/diag.txt 2>/dev/null | sort)
[ "$want" = "$got" ]''')])

# 4
b.nt('서버 안에서 127.0.0.1 로 부르면 거절되고 [::1] 로 부르면 된다',
     '`/srv/lab/clients.txt` 에는 이 서비스를 쓰는 클라이언트 둘의 주소가 적혀 있습니다(`app` 은 IPv4 `127.0.0.1`, `monitor` 는 IPv6 `[::1]`). 서비스는 `perl /srv/lab/svc.pl 주소 포트 3 토큰` 으로 떠 있고(PID 는 `/srv/lab/api.pid`), `app` 만 `Connection refused` 입니다. 클라이언트 설정은 바꿀 수 없습니다.\n\n**서비스를 다시 띄워서** 두 주소 **모두**에서 같은 포트로 응답하게 하세요. 응답 본문이 원래 서비스의 토큰(`/srv/lab/api.token`)과 같아야 하고, 연결을 여러 번 받아도 계속 응답해야 합니다.',
     '지금 서비스가 듣는 주소를 먼저 확인하세요(주소 종류가 보입니다). 포트는 바꾸지 않습니다.',
     "ss -ltn | grep \"$(cat /srv/lab/api.port)\"\nkill $(cat /srv/lab/api.pid)\nsleep 1\nsetsid perl /srv/lab/svc.pl :: $(cat /srv/lab/api.port) 3 $(cat /srv/lab/api.token) </dev/null >/dev/null 2>&1 &\nsleep 1\ncurl -s http://127.0.0.1:$(cat /srv/lab/api.port)/; echo; curl -sg 'http://[::1]:'$(cat /srv/lab/api.port)/; echo\n\n# ::1 은 IPv6 의 루프백이라 127.0.0.1(IPv4)로는 닿지 않는다. :: 는 IPv6 의 \"모든 주소\" 이고 리눅스 기본값(bindv6only=0)에서는 IPv4 도 함께 받는 이중 스택이다(ss 에서 *:포트 로 보인다). 0.0.0.0 과 ::1 을 따로 듣는 서비스 두 개로도 같은 결과",
     API6, [chk('IPv4 주소로 응답한다', f"for i in 1 2 3; do [ \"$(curl -sf -m 3 http://127.0.0.1:{API_P}/)\" = {API_T} ] || exit 1; done"),
            chk('IPv6 주소로도 응답한다', f"for i in 1 2 3; do [ \"$(curl -sf -g -m 3 http://[::1]:{API_P}/)\" = {API_T} ] || exit 1; done")])

# 5
b.nt('curl localhost 는 되는데 옛 앱만 접속이 거절된다',
     '`/srv/lab/oldapp.pl` 은 `/srv/lab/oldapp.conf` 의 `host` 이름을 풀어 얻은 **주소 목록의 첫 번째 주소로만** 접속하는 옛 방식의 앱입니다(실패해도 다음 주소를 시도하지 않습니다). 설정의 `host=localhost` 로 접속하면 `connect failed` 가 나지만, `curl http://localhost:포트/` 는 잘 됩니다. 서비스는 사정상 `127.0.0.1` 에서만 듣게 **그대로 두어야** 하고, 앱 스크립트와 설정 파일도 고칠 수 없습니다.\n\n`perl /srv/lab/oldapp.pl` 이 서비스의 응답(토큰)을 출력하도록, **이 서버의 이름 풀이 쪽**을 고치세요. `localhost` 이름은 계속 풀려야 합니다.',
     '`/etc/hosts` 에서 `localhost` 가 어떤 주소들에 적혀 있는지 보고, 서비스가 듣는 주소와 견주세요. 주소가 여럿일 때 무엇을 먼저 줄지 정하는 규칙은 `/etc/gai.conf` 에 있고, 이름 자료(hosts)를 고쳐도 됩니다. (`getent ahosts` 나 `curl` 은 `127.0.0.1` 만 보여 줄 수 있어 이 앱이 받는 순서와 다릅니다.) 단, /etc/hosts 는 편집기 방식에 따라 저장이 거부될 수 있습니다.',
     "perl /srv/lab/oldapp.pl\nperl -e 'use Socket qw(:all); my ($e,@r)=getaddrinfo(q(localhost),q(80),{socktype=>SOCK_STREAM}); for my $x (@r){print +(getnameinfo($x->{addr},NI_NUMERICHOST))[1],qq( )} print qq(\\n)'\necho 'precedence ::ffff:0:0/96  100' >> /etc/gai.conf\nperl /srv/lab/oldapp.pl; echo\n\n# getaddrinfo 는 목적지 주소를 gai.conf 의 규칙으로 정렬한다. 기본은 IPv6 우선이라 localhost 는 ::1 이 먼저다. 위 precedence 한 줄은 IPv4 매핑 주소(::ffff:0:0/96)의 우선순위를 올려 127.0.0.1 이 먼저 오게 한다. /etc/hosts 에서 ::1 localhost 줄을 빼는 방법도 같은 결과(단 도커의 hosts 는 sed -i 가 안 되므로 cat > 로 다시 쓴다)",
     LOCALH, [chk('앱과 설정 파일은 그대로다', "[ \"$(md5sum < /srv/lab/oldapp.pl | cut -d' ' -f1)\" = " + OLDAPP_MD5 + " ] && [ \"$(cat /srv/lab/oldapp.conf)\" = \"$(printf 'host=localhost\\nport=" + str(LOC_P) + "')\" ]"),
          chk('서비스가 듣는 주소 범위는 그대로다', f"[ \"$(ss -ltn | awk '$4 ~ /:{LOC_P}$/ {{n++}} END {{print n+0}}')\" = 1 ] && ss -ltn | awk '$4 ~ /:{LOC_P}$/ {{print $4}}' | grep -qx 127.0.0.1:{LOC_P}"),
          chk('옛 앱이 서비스 응답을 받고 localhost 도 계속 풀린다', f"[ \"$(timeout 8 perl /srv/lab/oldapp.pl 2>/dev/null)\" = {LOC_T} ] && [ \"$(timeout 8 perl /srv/lab/oldapp.pl 2>/dev/null)\" = {LOC_T} ] && getent -s files hosts localhost >/dev/null && grep -Eq '^127[.]0[.]0[.]1[[:space:]].*localhost' /etc/hosts")])

# 6
b.nt('서버 넷 중 시계가 틀어진 한 대와 얼마나 틀어졌는지',
     '요청 하나는 `lb → web → app → db` 순서로 전달되고, 서버마다 자기 시계로 시각을 찍어 `/srv/lab/logs/` 에 `lb.log`, `web.log`, `app.log`, `db.log` 로 남깁니다. 로그 줄의 `req=` 뒤가 요청 번호이고, `forward 서버` 는 "다음 서버로 보냈다", `recv from=서버` 는 "받았다" 입니다. 이 중 **한 대**의 시계만 틀어져 있습니다(`lb` 시계는 정확). 시계는 바꿀 수 없고 로그로만 판단합니다. 줄이 빠진 요청과 가끔 몇 초 걸리는 요청도 섞여 있습니다.\n\n시계가 틀어진 서버의 이름과, 그 서버 시계가 `lb` 보다 **몇 초 빠른지**(느리면 음수)를 정수로 `/tmp/skew.txt` 에 `이름 초` 한 줄로 적으세요. (예: `app -120`) 전달에 걸린 시간(1초 미만) 정도의 오차는 괜찮지만 3초 이내여야 합니다.',
     '같은 요청 번호가 두 서버에 찍힌 시각을 맞대어 보세요. 보낸 시각보다 받은 시각이 한참 이르거나 늦다면 그 사이의 어느 한쪽 시계가 어긋난 것입니다. 한두 요청이 아니라 요청 전체의 전형적인 값(평균이 아니라 한가운데 값)을 쓰세요.',
     "cat > /tmp/skew.pl <<'EOF'\nuse strict; use Time::Local;\nmy %s;\nfor my $h (qw(lb web app db)) {\n  open(F, \"/srv/lab/logs/$h.log\") or die;\n  while (<F>) { next unless /^(\\d+)-(\\d+)-(\\d+) (\\d+):(\\d+):(\\d+)\\.(\\d+) \\S+\\s+\\S+\\s+req=(\\w+) (recv|forward)/; $s{$h}{$8}{$9} = timegm($6,$5,$4,$3,$2-1,$1) + \"0.$7\"; }\n}\nsub med { my @a = sort { $a <=> $b } @_; return $a[int(@a/2)]; }\nmy @c = qw(lb web app db); my $cum = 0; my ($bh, $bs) = ('', 0);\nfor my $i (1..3) {\n  my ($u, $d) = @c[$i-1, $i]; my @df;\n  for my $id (keys %{$s{$d}}) { push @df, $s{$d}{$id}{recv} - $s{$u}{$id}{forward} if defined $s{$d}{$id}{recv} && defined $s{$u}{$id}{forward}; }\n  $cum += med(@df); ($bh, $bs) = ($d, $cum) if abs($cum) > abs($bs);\n}\nprintf \"%s %d\\n\", $bh, $bs;\nEOF\nperl /tmp/skew.pl > /tmp/skew.txt\ncat /tmp/skew.txt\n\n# 각 구간(보낸 서버의 forward → 받은 서버의 recv)의 시각 차이 중앙값이 \"전달 시간 + 시계 차\" 다. 정상 구간은 0 에 가깝고, 시계가 빠른 서버로 들어가는 구간은 +차이, 그 서버가 보내는 구간은 -차이로 계단식으로 나타난다. 그래서 구간 차이를 lb 쪽부터 누적한 값이 각 서버 시계의 어긋남이다",
     SKEW, [chk('로그는 그대로다', r"""[ "$(cat /srv/lab/logs/*.log | md5sum | cut -d' ' -f1)" = 19f94e16b28ab5705e0fe7457d5e8d3b ]"""),
           chk('시계가 틀어진 서버와 어긋난 정도를 맞게 적었다', r"""read a b rest < /tmp/skew.txt 2>/dev/null; [ "$a" = web ] && [ -z "$rest" ] && awk -v g="$b" 'BEGIN { if (g !~ /^-?[0-9]+$/) exit 1; d = g + 264; if (d < 0) d = -d; exit !(d <= 3) }'""")])

# 7
b.nt('여섯 건의 접속 실패 캡처: 어디서 어떻게 끊겼나',
     '클라이언트 `192.0.2.50` 이 서버에 접속하다 실패한 여섯 건을 `tcpdump -nn -X`(패킷마다 16진수 덤프까지 출력) 로 잡아 `/srv/lab/caps/cap_a.txt` ~ `cap_f.txt` 에 저장해 두었습니다(앞 80바이트만 보존). 여섯 건은 아래 여섯 모습이 **하나씩** 정확히 들어 있고, 파일 순서는 섞여 있습니다. `/tmp/cap_class.txt` 에 **한 줄에 `파일글자 분류`**(예: `a drop`)로 여섯 줄을 적으세요.\n\n- `drop` : 서버에서 아무 응답이 없다\n- `refused` : 서버(커널)가 연결 요청을 즉시 거절했다\n- `alert` : 연결과 TLS 핸드셰이크 요청까지 갔지만 서버가 TLS 경고로 끝냈다\n- `reset` : 연결은 맺고 요청도 보냈지만 서버가 응답 대신 연결을 강제로 끊었다\n- `slowapp` : 네트워크는 빠르고 서버 프로그램이 응답을 한참 뒤에 만들었다\n- `slownet` : 서버는 곧바로 처리하지만 구간 왕복 자체가 느리다\n\nIP 헤더·TCP 헤더 20바이트씩 뒤가 페이로드(내용)입니다. TLS 레코드의 첫 바이트가 `0x15` 이면 경고(alert) 레코드입니다. 시각은 `시:분:초.마이크로초` 입니다.',
     '플래그(`S`, `S.`, `R.`, `P.`, `F.`)의 흐름과 시각 차이를 보세요. 어떤 모습은 16진수 덤프의 내용 쪽까지 읽어야 가려집니다. 느린 두 모습은 "어느 단계에서 얼마나 걸렸는가" 로 갈립니다.',
     "cat > /tmp/cls.pl <<'EOF'\nfor my $f (qw(a b c d e f)) {\n  open(F, \"/srv/lab/caps/cap_$f.txt\") or die; my @l = <F>; close F;\n  my ($syn, $synack, $cd, $sd, $rst, $al, $n) = (undef, undef, undef, undef, 0, 0, 0);\n  for my $i (0..$#l) {\n    next unless $l[$i] =~ /^(\\d\\d):(\\d\\d):(\\d\\d\\.\\d+) IP (\\S+) > \\S+: Flags \\[(\\S+)\\], .*length (\\d+)/;\n    my ($t, $src, $fl, $len) = ($1*3600+$2*60+$3, $4, $5, $6); my $fc = $src =~ /^192\\.0\\.2\\.50\\./;\n    if ($fl eq 'S') { $syn //= $t; $n++ } elsif ($fl eq 'S.') { $synack //= $t } elsif ($fl =~ /^R/ && !$fc) { $rst = 1 }\n    if ($len > 0) { if ($fc) { $cd //= $t } else { $sd //= $t; for (my $j = $i + 1; $j <= $#l && $l[$j] =~ /^\\t/; $j++) { $al = 1 if $l[$j] =~ /^\\t0x0020:  (\\S+ ){4}15/ } } }\n  }\n  my $c = !defined $synack ? ($rst ? 'refused' : 'drop') : $al ? 'alert' : $rst ? 'reset' : ($synack - $syn > 0.2) ? 'slownet' : 'slowapp';\n  print \"$f $c\\n\";\n}\nEOF\nperl /tmp/cls.pl > /tmp/cap_class.txt\ncat /tmp/cap_class.txt\n\n# SYN 만 1·2·4초 간격으로 반복 = drop(서버 쪽이 아무 응답도 안 함). SYN 직후 서버의 R. = refused. 핸드셰이크 뒤 P. 에 이어 서버의 R. = reset. 서버가 보낸 데이터 첫 바이트가 0x15 (TLS 경고 레코드) = alert. 그 밖에는 시각: SYN→SYN-ACK 가 느리면 slownet(왕복 자체가 느림), 요청 뒤 응답이 1초 넘게 걸리면 slowapp(핸드셰이크는 빨랐음)",
     CAPS, [chk('캡처 파일은 그대로다', r"""[ "$(cat /srv/lab/caps/*.txt | md5sum | cut -d' ' -f1)" = bb3f1231d5dbd6484adce05d878e6d5d ]"""),
            chk('여섯 건의 분류를 모두 맞게 적었다', r"""got=$(awk 'NF==2 {print tolower($1), tolower($2)}' /tmp/cap_class.txt 2>/dev/null | sort | tr '\n' ';'); [ "$got" = "a alert;b reset;c slowapp;d drop;e refused;f slownet;" ]""")])

# 8 quiz
b.choice('서버 쪽 캡처에 SYN-ACK 만 반복해서 찍힌다',
         '서버 `203.0.113.10:8080` 에서 `tcpdump -nn` 으로 캡처했더니, 클라이언트의 `Flags [S]` 가 한 번 들어온 뒤 서버가 보낸 `Flags [S.]` 가 1초, 2초, 4초 간격으로 반복해서 나가고, 클라이언트가 보낸 패킷은 그 뒤로 **하나도 찍히지 않습니다**. 접속은 결국 시간 초과로 끝났습니다. 가장 알맞은 해석은?',
         '캡처는 서버 컴퓨터가 받은 패킷과 보낸 패킷을 모두 보여 줍니다. 서버가 응답을 했다는 것은 무엇을 뜻하고, 그다음 패킷이 안 오는 것은 어느 쪽이 사라졌다는 뜻일까요?',
         ['연결 단계의 왕복 중 한쪽이 중간 경로(방화벽 등)에서 계속 사라지고 있다', '그 포트에서 기다리는 프로그램이 없어서 서버 커널이 요청을 받아 주지 못한다', '서버 프로그램이 접속을 꺼내 가지 않아 접속 대기열이 가득 차 요청을 버린다', '클라이언트가 응답을 받고도 접속을 원하지 않아 조용히 포기하기로 했다'], 0,
         '서버가 SYN-ACK 를 보냈다는 것은 SYN 이 서버에 닿았고 그 포트를 커널이 받아 주었다는 뜻입니다(듣는 프로그램이 없으면 RST 로 거절하고 SYN-ACK 는 없습니다). 그런데 클라이언트의 ACK 가 서버 캡처에 한 번도 나타나지 않는다면 그 ACK 가 오지 않은 것이므로, 서버가 보낸 SYN-ACK 가 클라이언트에 닿지 않았거나(돌아오는 길의 방화벽·비대칭 경로·NAT) 클라이언트가 받고도 답하지 못한 경우입니다. 반대로 클라이언트의 ACK 가 서버로 오는 길에서 막혀도 같은 모습이므로 어느 쪽 길인지는 클라이언트 쪽 캡처로 확인합니다. 대기열이 가득 찬 경우라면 클라이언트의 ACK 는 도착해 캡처에 찍힙니다. 클라이언트가 포기했다면 RST 나 FIN 이 오고, 이는 패킷이 찍힙니다.')
b.fill('IPv4 로만 접속해 보기', '`localhost` 가 IPv6 주소(`::1`)로 먼저 풀리는 환경에서, 같은 요청을 **IPv4 주소로만** 시도해 서비스가 IPv4 쪽에서 듣는지 확인하려고 합니다. 빈칸에 알맞은 옵션을 채우세요.', '`curl --help` 에서 주소 종류를 고르는 옵션을 찾아보세요. 숫자가 주소 버전입니다.',
       "curl -s {0} http://localhost:8080/", ['-4', '-6', '-g', '-k', '-L'], [0],
       '-4(--ipv4)는 이름을 풀 때 IPv4 주소만 쓰게 하고, -6 은 IPv6 만 씁니다. -g 는 주소에 쓰인 대괄호·중괄호를 패턴으로 해석하지 않게 하는 옵션이라 `http://[::1]:8080/` 처럼 IPv6 주소를 직접 적을 때 쓰고, -k 는 인증서 검증을 건너뛰고, -L 은 리다이렉트를 따라갑니다. 기본 curl 은 주소 목록을 차례로 시도해 IPv6 가 거절돼도 IPv4 로 넘어가므로 이 옵션을 써야 한쪽의 상태가 따로 보입니다.')
b.order('시계가 틀어진 서버를 찾아 바로잡는 순서',
        '여러 서버의 로그를 맞대어 보니 시각이 앞뒤가 맞지 않아, 서버 하나의 시계가 틀어진 것으로 보입니다. 가리기부터 결과 확인까지의 순서로 놓으세요. 각 카드는 앞 카드의 결과를 입력으로 씁니다. 새 요청으로 하는 확인은 모든 조치가 끝난 뒤 결과를 보는 마지막 단계입니다.',
        '각 카드의 입력이 앞 카드의 결과인지 보세요.',
        ['고친 서버를 쓰는 서비스를 다시 시작하고 그동안 어긋난 시각으로 찍힌 로그를 구분해 둔다', '같은 요청이 두 서버에 찍힌 시각을 맞대어 받은 시각이 보낸 시각보다 이른 서버를 가린다', '서버의 시계를 시각 동기화로 맞추고 어긋남이 줄었는지 동기화 상태로 확인한다', '새 요청을 보내 서버마다 찍힌 시각이 전달 순서대로 이어지는지 본다', '가린 서버에서 현재 시각을 정확한 시각과 비교해 시계가 틀어졌다고 확인한다'], [1, 4, 2, 0, 3],
        '먼저 로그의 모순(받은 시각이 보낸 시각보다 이름)으로 의심 서버를 가립니다. 그 서버에서 실제 현재 시각을 기준 시각과 비교해 시계 문제임을 확인하고, 동기화로 시계를 맞춘 뒤 확인합니다. 시계를 고쳐도 이미 어긋난 시각으로 찍힌 로그는 그대로이므로 시각에 민감한 서비스는 다시 시작하고 문제 구간의 로그를 구분해 둡니다. 마지막으로 새 요청이 서버를 거치며 시각이 순서대로 이어지는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 앱은 이름을 풀어 얻은 첫 번째 주소로만 접속한다. localhost 는 127.0.0.1 과 ::1 두 곳에 적혀 있는데, 서비스는 127.0.0.1 에서만 듣는다
perl /srv/lab/oldapp.pl
grep localhost /etc/hosts
ss -ltn

# 주소가 둘이면 기본 규칙은 IPv6(::1)를 먼저 준다. gai.conf 에 주석으로 들어 있는 "IPv4 를 먼저" 규칙을 켠다. 끝이 100 인 줄이다
```edit /etc/gai.conf
-#precedence ::ffff:0:0/96  100
+precedence ::ffff:0:0/96  100
```

perl /srv/lab/oldapp.pl

# ::ffff:0:0/96 은 IPv4 주소를 IPv6 모양으로 적은 것이다. 그 우선순위를 올려 127.0.0.1 이 먼저 오게 했다
# /etc/hosts 에서 ::1 줄의 localhost 를 빼는 방법도 같은 결과다(도커의 hosts 는 sed -i 가 안 되므로 vi 나 cat > 로 다시 쓴다)''',
    1: '''# hosts 에 적힌 이름과 주소를 본다
cat /etc/hosts

# 이름마다 hosts 의 답과 DNS 의 답을 나란히 본다 (hosts 파일에 적힌 이름을 모두 넣는다)
for n in billing orders reports search old-nas mailer auth; do
  echo "== $n"
  getent -s files hosts $n.example.com
  getent -s dns hosts $n.example.com
done

# 두 답의 첫 주소가 다른 이름만 적는다. DNS 의 답이 없는 이름은 뺀다
cat > /tmp/stale.txt <<'EOF'
billing.example.com
mailer.example.com
orders.example.com
search.example.com
EOF

# getent -s files 는 hosts 파일만, -s dns 는 DNS 만 본다. 같은 이름이 여러 줄이면 앞 줄의 주소가 쓰인다''',
    6: '''# 요청 하나를 골라 네 서버의 시각을 견준다
grep r6a3c /srv/lab/logs/*.log

# web 만 4분 넘게 뒤처져 있다. 같은 요청을 lb 가 보낸 시각과 web 이 받은 시각의 차이를 초로 구한다
echo $(( $(date -d 12:16:35 +%s) - $(date -d 12:21:00 +%s) ))

# 다른 요청으로도 같은 차이가 나는지 본다
grep r9372 /srv/lab/logs/*.log
echo 'web -265' > /tmp/skew.txt

# 요청 하나만 보면 우연히 느렸던 것일 수 있어 두세 개를 본다. 받을 때는 과거로, 넘길 때는 다시 제자리로 돌아오면 그 서버의 시계가 틀린 것이다''',
    7: '''# 파일마다 패킷 줄만 차례로 본다
cd /srv/lab/caps
grep -H IP cap_a.txt
grep -H IP cap_b.txt
grep -H IP cap_c.txt
grep -H IP cap_d.txt
grep -H IP cap_e.txt
grep -H IP cap_f.txt

# a 는 443 포트에서 서버가 7바이트만 보내고 끊었다. 그 내용의 첫 바이트를 본다 (0x0020 줄의 다섯째 묶음이 1503 이면 경고다)
grep -A3 'length 7$' cap_a.txt

# d 는 SYN 만 되풀이(drop), e 는 SYN 에 바로 R(refused), b 는 요청 뒤에 R(reset), c 는 응답만 4초 뒤(slowapp), f 는 SYN 의 답부터 0.35초(slownet)다
cat > /tmp/cap_class.txt <<'EOF'
a alert
b reset
c slowapp
d drop
e refused
f slownet
EOF

# SYN 과 SYN-ACK 사이의 시간은 커널이 답하므로 순수한 왕복 시간이다. 그것이 짧은데 응답이 늦으면 서버 프로그램이 느린 것이다''',
})

if __name__ == '__main__':
    preview(b)
