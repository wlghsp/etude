import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 574: tcpdump 출력 읽기. 명세: docs/specs/spec_gap_set574.md
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md). 2026-12-17 샘플 읽기에서 진짜 캡처로 바꿨다.
#   1~5: setup 이 lo 에 문서용 주소(192.0.2.50·192.0.2.53·203.0.113.10/20/30)를 붙이고 perl 로 HTTP 한 번, DNS 질의 두 번(하나는 NXDomain),
#        iptables DROP 뒤로 SYN 재전송, 닫힌 포트로 RST 를 실제로 일으키며 tcpdump 로 /srv/cap/*.pcap 을 만든다. 학습자는 tcpdump -nn -r 로 읽는다.
#        체크는 정답을 박지 않고 setup 이 남긴 같은 캡처의 사본(/var/tmp/.lab/*.pcap)을 tcpdump 로 다시 읽어 비교한다(학습자가 /srv/cap 을 지워도 흔들리지 않게).
#   6: setup 이 배경 트래픽(192.0.2.50·192.0.2.60 → 203.0.113.20 의 TCP 8080·9000, UDP 8080)을 계속 만들고, 학습자가 필터를 건 캡처를 실제로 돌려 /tmp/cap.pcap 을 만든다.
#      체크는 파일의 패킷 수(10)와 모든 패킷이 host·tcp·port 조건에 맞는지를 본다. 조건 하나를 빼면 다른 패킷이 섞여 실패한다.
#   SYN 재전송 간격과 횟수는 커널 설정(tcp_syn_linear_timeouts 등)에 따라 다르다. 그래서 3번은 수를 박지 않고 캡처를 다시 세어 비교한다(이 클라우드 커널은 1초 간격).
#   4번(RST 를 보낸 쪽 주소)은 심화 1004:4(연결을 거부한 포트)와 RST 를 다룬다는 점이 겹치지만 그대로 둔다(2026-12-17 리뷰 권고, 수용):
#     원래 세트의 개념(누가 거부했나)을 지켜야 하고, 여기서는 필터 없이 R. 줄의 방향(출발지)을 읽는 쉬운 읽기 문제, 1004:4 는 tcp[tcpflags] 필터로 골라 포트를 뽑는 문제다.
#     3번(응답 없음 → 재전송)과는 '응답이 없다 / 즉시 거부가 온다' 의 대비로 짝을 이룬다.
#   그대로 둔 것 없음(퀴즈 7~10 은 손대지 않음).

LAB = r'''use strict; use IO::Socket::INET; use Socket;
my $m = shift;
if ($m eq 'httpd') {
  my $n = shift;
  my $s = IO::Socket::INET->new(LocalAddr=>'203.0.113.10', LocalPort=>80, Listen=>1, ReuseAddr=>1) or die "listen: $!";
  my $c = $s->accept or die; while (my $l = <$c>) { last if $l =~ /^\r?\n$/ }
  $c->syswrite("HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: $n\r\nConnection: close\r\n\r\n" . ('x' x $n));
  select(undef,undef,undef,0.2); close $c;
} elsif ($m eq 'get') {
  my $c = IO::Socket::INET->new(LocalAddr=>'192.0.2.50', PeerAddr=>'203.0.113.10', PeerPort=>80, Timeout=>3) or die "conn: $!";
  $c->syswrite("GET / HTTP/1.1\r\nHost: www.example.com\r\n\r\n"); my $b; 1 while sysread($c, $b, 4096) > 0; close $c;
} elsif ($m eq 'dnsd') {
  my ($good) = @ARGV;
  my $s = IO::Socket::INET->new(LocalAddr=>'192.0.2.53', LocalPort=>53, Proto=>'udp') or die "udp: $!";
  for (1..2) {
    my $q; my $peer = $s->recv($q, 512); defined $peer or next;
    my ($id) = unpack('n', $q); my $p = 12; my @l;
    while (my $len = ord substr($q, $p, 1)) { push @l, substr($q, $p+1, $len); $p += $len + 1 }
    my $qsec = substr($q, 12, $p + 5 - 12); my $name = join('.', @l);
    my $r;
    if ($name eq $good) {
      $r = pack('nnnnnn', $id, 0x8180, 1, 2, 0, 0) . $qsec;
      $r .= pack('nnnNn', 0xc00c, 1, 1, 300, 4) . inet_aton($_) for ('192.0.2.10', '192.0.2.11');
    } else {
      my $zone = 0xc000 | (12 + 1 + length $l[0]);
      my $rd = "\3ns1" . pack('n', $zone) . "\12hostmaster" . pack('n', $zone) . pack('NNNNN', 2026121701, 3600, 600, 86400, 300);
      $r = pack('nnnnnn', $id, 0x8183, 1, 0, 1, 0) . $qsec . pack('nnnNn', $zone, 6, 1, 300, length $rd) . $rd;
    }
    $s->send($r, 0, $peer);
  }
} elsif ($m eq 'srv') {
  my $s = IO::Socket::INET->new(LocalAddr=>'203.0.113.20', LocalPort=>8080, Listen=>16, ReuseAddr=>1) or die "listen: $!";
  while (my $c = $s->accept) { my $l = <$c>; $c->syswrite("ok\n"); close $c }
} elsif ($m eq 'gen') {
  my $u = sub { my $s = IO::Socket::INET->new(LocalAddr=>'192.0.2.50', PeerAddr=>'203.0.113.20', PeerPort=>8080, Proto=>'udp') or return; $s->send("ping\n") };
  my $t = sub { my ($src, $port) = @_; my $c = IO::Socket::INET->new(LocalAddr=>$src, PeerAddr=>'203.0.113.20', PeerPort=>$port, Timeout=>1) or return;
    $c->syswrite("hello\n"); my $b; 1 while sysread($c, $b, 512) > 0; close $c };
  while (1) { $u->(); $t->('192.0.2.60', 8080); $t->('192.0.2.50', 9000); $t->('192.0.2.50', 8080); $u->(); select(undef,undef,undef,0.3) }
} elsif ($m eq 'dig') {
  for my $i (0..$#ARGV) {
    my ($id, $name) = split /:/, $ARGV[$i];
    my $s = IO::Socket::INET->new(LocalAddr=>'192.0.2.50', PeerAddr=>'192.0.2.53', PeerPort=>53, Proto=>'udp') or die;
    my $q = pack('nnnnnn', $id, 0x0100, 1, 0, 0, 0) . join('', map { chr(length) . $_ } split /\./, $name) . "\0" . pack('nn', 1, 1);
    $s->send($q); my $r; my $rin = ''; vec($rin, fileno $s, 1) = 1;
    select(my $rout = $rin, undef, undef, 2) and $s->recv($r, 512);
    select(undef,undef,undef,0.1);
  }
}
'''

PRE = ("r(){ od -An -tu2 -N2 /dev/urandom | tr -d ' '; }\n"
       "ip link set lo up; pkill -x tcpdump; pkill -x perl; rm -rf /srv/cap /var/tmp/.lab /tmp/*.txt /tmp/*.pcap; mkdir -p /srv/cap /var/tmp/.lab\n"
       "cat > /var/tmp/.lab/lab.pl <<'PLEOF'\n" + LAB + "PLEOF\n")

# 1~5 공통: 실제 트래픽을 만들며 캡처한다(약 5초)
S74 = PRE + r'''for a in 192.0.2.50 192.0.2.53 203.0.113.10 203.0.113.20 203.0.113.30; do ip addr add $a/32 dev lo 2>/dev/null; done
iptables -D INPUT -d 203.0.113.20 -p tcp --dport 8080 -j DROP 2>/dev/null; iptables -A INPUT -d 203.0.113.20 -p tcp --dport 8080 -j DROP
L=/var/tmp/.lab
for x in "http:tcp port 80" "syn:tcp port 8080" "rst:tcp port 9090" "dns:udp port 53"; do setsid tcpdump -i lo -U -nn -w $L/${x%%:*}.pcap "${x#*:}" </dev/null >/dev/null 2>&1 & done
N=$(( $(r) % 300 + 60 )); set -- old api test mail2 legacy; shift $(( $(r) % 5 )); NX=$1.example.com; I1=$(( $(r) % 50000 + 10000 )); I2=$(( I1 + $(r) % 900 + 1 ))
if [ $(( $(r) % 2 )) = 0 ]; then Q="$I1:www.example.com $I2:$NX"; else Q="$I1:$NX $I2:www.example.com"; fi
sleep 1
setsid perl $L/lab.pl httpd $N </dev/null >/dev/null 2>&1 &
setsid perl $L/lab.pl dnsd www.example.com </dev/null >/dev/null 2>&1 &
i=0; until ss -ltn | grep -q '203.0.113.10:80 ' && ss -lun | grep -q '192.0.2.53:53 ' || [ $i -ge 30 ]; do sleep 0.1; i=$((i+1)); done
perl $L/lab.pl get </dev/null >/dev/null 2>&1 &
perl $L/lab.pl dig $Q </dev/null >/dev/null 2>&1 &
nc -z -w1 -s 192.0.2.50 203.0.113.30 9090 2>/dev/null
timeout 3.5 nc -z -s 192.0.2.50 203.0.113.20 8080 2>/dev/null
sleep 0.5; pkill -x tcpdump; pkill -x perl; sleep 0.3
iptables -D INPUT -d 203.0.113.20 -p tcp --dport 8080 -j DROP
cp $L/*.pcap /srv/cap/; true'''

# 6: 배경 트래픽을 계속 만든다. 학습자가 필터를 건 캡처를 직접 돌린다
S6 = PRE + r'''for a in 192.0.2.50 192.0.2.60 203.0.113.20; do ip addr add $a/32 dev lo 2>/dev/null; done
setsid perl /var/tmp/.lab/lab.pl srv </dev/null >/dev/null 2>&1 &
sleep 0.3
setsid perl /var/tmp/.lab/lab.pl gen </dev/null >/dev/null 2>&1 &
true'''

H = '/var/tmp/.lab'

def same(f, expr, norm=''):
    """setup 이 남긴 캡처 사본을 다시 읽은 값(expr)과 학습자가 쓴 값을 비교한다. 다시 읽은 값이 비면 실패."""
    return ('v=$(' + expr + norm + '); [ -n "$v" ] && [ "$(tr -d " \\t\\n" < ' + f + norm + ')" = "$v" ]')

b = SetBuilder(574, 'tcpdump 출력 읽기: 핸드셰이크·플래그·SYN 재전송·RST·DNS',
               'tcpdump 가 보여 주는 패킷 한 줄을 읽는 연습입니다. 이 실습의 컴퓨터 안에서 실제로 오간 패킷을 담은 캡처 파일을 `tcpdump -nn -r` 로 열어, 누가 누구에게 어느 포트로 보냈는지, Flags 의 S·S.·P.·F.·R. 가 무엇인지, 응답이 오지 않고 SYN 만 재전송되는 모습과 RST 로 거부되는 모습, DNS 질의와 응답의 짝을 읽고, 마지막에는 필터를 건 캡처를 직접 돌려 봅니다.',
               'linux-net', '네트워크', 68, 834, '🔬',
               [{"title": "tcpdump 매뉴얼", "url": "https://www.tcpdump.org/manpages/tcpdump.1.html"}, {"title": "pcap-filter 매뉴얼", "url": "https://www.tcpdump.org/manpages/pcap-filter.7.html"}], 5)

RD = 'tcpdump -nn -r /srv/cap'

# 1
b.nt('접속을 시작한 쪽', '`/srv/cap/http.pcap` 은 이 컴퓨터 안에서 실제로 오간 HTTP 접속 한 번을 캡처한 파일입니다. `tcpdump -nn -r 파일` 로 열면 한 줄이 `시각 IP 출발지.포트 > 목적지.포트: Flags [...]` 모양으로 보입니다. 첫 패킷(`Flags [S]`, 연결 요청)을 보낸 **출발지 주소와 포트**(`주소.포트` 그대로)를 `/tmp/client.txt` 에 저장하세요. (값만)',
     '첫 줄의 `IP` 다음 칸입니다. 마지막 점 뒤가 포트입니다.',
     f"{RD}/http.pcap\n{RD}/http.pcap 2>/dev/null | head -1 | awk '{{print $3}}' > /tmp/client.txt\ncat /tmp/client.txt\n\n# 요청을 처음 보낸 쪽이 클라이언트다. 클라이언트 포트(실행마다 바뀌는 큰 번호)는 임시 포트이고 서버 포트(80)는 서비스 포트다",
     S74, [chk('저장한 값이 맞다', same('/tmp/client.txt', f"tcpdump -nn -r {H}/http.pcap 'tcp[tcpflags] == tcp-syn' 2>/dev/null | awk 'NR==1{{print $3}}'"))])
# 2
b.nt('HTTP 응답의 크기', '`/srv/cap/http.pcap` 에서 서버가 돌려준 HTTP 응답 패킷의 **페이로드 길이**(`length` 다음 숫자)를 `/tmp/resp_len.txt` 에 저장하세요. (숫자만) 응답 패킷은 서버(203.0.113.10)가 보낸 데이터 패킷(`P.`)입니다.',
     '서버에서 클라이언트로 가는 줄 중 길이가 0 이 아닌 줄을 찾으세요.',
     f"{RD}/http.pcap\n{RD}/http.pcap 2>/dev/null | grep ' IP 203.0.113.10.80 >' | grep 'length [1-9]' | grep -o 'length [0-9]*' | awk '{{print $2}}' > /tmp/resp_len.txt\ncat /tmp/resp_len.txt\n\n# 길이 0 패킷은 ACK 같은 제어 패킷이다. 실제 데이터가 오가는 것은 P(push) 패킷이다. 응답 길이는 헤더와 본문을 합친 값이고 실행마다 바뀐다",
     S74, [chk('저장한 값이 맞다', same('/tmp/resp_len.txt', f"tcpdump -nn -r {H}/http.pcap 'src host 203.0.113.10 and src port 80' 2>/dev/null | sed -n 's/.* length \\([1-9][0-9]*\\).*/\\1/p'"))])
# 3
b.nt('SYN 재전송 횟수', '`/srv/cap/syn.pcap` 은 203.0.113.20 의 8080 포트로 접속을 시도했지만 **캡처하던 동안** 방화벽(iptables DROP 규칙)이 요청을 버려 아무 응답도 받지 못한 모습을 담은 캡처입니다. 그 규칙은 캡처를 마친 뒤 지워서 지금은 남아 있지 않습니다(`iptables -S` 로 봐도 없습니다). 지금 상태가 아니라 파일에 담긴 그때의 패킷을 읽는 문제입니다. 같은 연결 요청(`Flags [S]`)이 **처음 한 번 뒤에 몇 번 더 재전송**됐는지 세어 숫자만 `/tmp/retrans.txt` 에 저장하세요.',
     '같은 요청이 몇 번 나타나는지 센 뒤, 그중 재전송이 몇 개인지 따져 보세요.',
     f"{RD}/syn.pcap\nN=$({RD}/syn.pcap 2>/dev/null | grep -c 'Flags \\[S\\]')\necho $((N - 1)) > /tmp/retrans.txt\ncat /tmp/retrans.txt\n\n# 출발지 포트와 seq 가 모두 같으니 같은 요청을 다시 보낸 것이다. 응답(SYN-ACK 나 RST)이 전혀 없는 것이 특징이고 접속하는 쪽은 결국 시간 초과를 본다\n# 재전송 간격은 커널 설정에 따라 다르다. 전통적으로 1, 2, 4 초로 두 배씩 늘고(지수 백오프), 최근 커널은 처음 몇 번을 1초 간격으로 보내기도 한다",
     S74, [chk('저장한 값이 맞다', same('/tmp/retrans.txt', f"n=$(tcpdump -nn -r {H}/syn.pcap 'tcp[tcpflags] == tcp-syn' 2>/dev/null | wc -l); [ $n -ge 2 ] && echo $((n - 1))"))])
# 4
b.nt('RST 를 보낸 쪽', '`/srv/cap/rst.pcap` 은 9090 포트로 접속을 시도한 캡처입니다. 연결을 **거부(`Flags [R.]`)한 쪽의 주소**(포트 제외)를 `/tmp/rst_from.txt` 에 저장하세요. (주소만)',
     '`R` 이 들어 있는 줄의 출발지입니다. 포트를 떼어 내려면 마지막 점을 기준으로 자르세요.',
     f"{RD}/rst.pcap\n{RD}/rst.pcap 2>/dev/null | grep 'Flags \\[R' | awk '{{print $3}}' | sed 's/\\.[0-9]*$//' > /tmp/rst_from.txt\ncat /tmp/rst_from.txt\n\n# SYN 에 RST 가 즉시 돌아오면 그 서버는 살아 있지만 그 포트에 듣는 프로세스가 없거나 방화벽이 REJECT 한 것이다. 재전송만 반복되는 경우와 구별된다",
     S74, [chk('저장한 값이 맞다', same('/tmp/rst_from.txt', f"tcpdump -nn -r {H}/rst.pcap 'tcp[tcpflags] & tcp-rst != 0' 2>/dev/null | awk 'NR==1{{print $3}}' | sed 's/\\.[0-9]*$//'"))])
# 5
b.nt('DNS 질의와 응답의 짝', '`/srv/cap/dns.pcap` 에는 DNS 서버(192.0.2.53)에 보낸 질의 두 건과 그 응답이 있습니다. 질의(`번호+ A? 이름.`)와 응답(`번호 ...`)은 같은 **번호(ID)** 로 짝을 이룹니다. 응답이 `NXDomain`(이름 없음)으로 끝난 질의의 **이름**을 `/tmp/nx_name.txt` 에 저장하세요. (이름만, 끝의 점은 있어도 됩니다)',
     '응답이 `NXDomain` 인 줄의 번호를 찾고, 같은 번호로 보낸 질의에서 이름을 읽으세요.',
     f"{RD}/dns.pcap\nID=$({RD}/dns.pcap 2>/dev/null | grep NXDomain | awk '{{print $6}}')\n{RD}/dns.pcap 2>/dev/null | grep \" $ID+ \" | grep -o 'A? [^ ]*' | awk '{{print $2}}' > /tmp/nx_name.txt\ncat /tmp/nx_name.txt\n\n# + 는 재귀 질의를 요청했다는 표시다. 응답의 숫자 2/0/0 은 답·권한·추가 레코드 수이고, NXDomain 응답의 0/1/0 은 답이 없고 권한(SOA) 레코드만 있다는 뜻이다",
     S74, [chk('저장한 값이 맞다', same('/tmp/nx_name.txt', f"ID=$(tcpdump -nn -r {H}/dns.pcap 2>/dev/null | awk '/NXDomain/{{print $6}}' | tr -cd 0-9); [ -n \"$ID\" ] && tcpdump -nn -r {H}/dns.pcap 2>/dev/null | awk -v id=\"$ID+\" '$6==id{{print $8}}'", " | sed 's/\\.$//'"))])
# 6
CAP = 'tcpdump -nn -r /tmp/cap.pcap'
b.nt('캡처 명령 실행하기', '이 컴퓨터에서는 지금도 여러 호스트(192.0.2.50, 192.0.2.60)가 203.0.113.20 과 TCP·UDP 패킷을 주고받고 있습니다(모두 `lo` 를 지납니다). 이 가운데 **`192.0.2.50` 호스트와 주고받는 TCP 8080 포트** 패킷만, **10개만** 잡아 `/tmp/cap.pcap` 파일에 저장하는 `tcpdump` 캡처를 직접 실행하세요. `-c 개수` 는 그 개수만큼 잡고 멈추고(예: `-c 3`), `-w 파일` 은 화면에 찍는 대신 파일로 저장합니다(예: `-w /tmp/test.pcap`). 저장한 뒤에는 파일을 이름 해석 없이 숫자로 읽어 확인해 보세요.',
     '개수 제한과 파일로 저장하는 옵션, 그리고 호스트·프로토콜·포트를 모두 고르는 필터 표현식이 필요합니다. 하나라도 빠지면 다른 패킷이 섞입니다. 필터 문법은 `man pcap-filter` 에 있습니다.',
     "tcpdump -nn -i lo -c 10 -w /tmp/cap.pcap host 192.0.2.50 and tcp port 8080\ntcpdump -nn -r /tmp/cap.pcap\n\n# 필터 없이 전체를 잡으면 양이 너무 많고 서버에 부담이 된다. 반드시 호스트·포트로 좁히고 -c 나 시간 제한을 둔다\n# 이 컴퓨터에는 192.0.2.50 의 UDP 8080·TCP 9000 과 192.0.2.60 의 TCP 8080 도 오가므로 조건 하나만 빠져도 그 패킷이 섞인다. 저장한 파일은 tcpdump -r 로 읽는다",
     S6, [chk('캡처 파일이 있다', f'{CAP} >/dev/null 2>&1'),
          chk('정해진 개수만 잡았다', f'[ "$({CAP} 2>/dev/null | wc -l)" = 10 ]'),
          chk('고른 패킷만 들어 있다', f't=$({CAP} 2>/dev/null | wc -l); m=$({CAP} "host 192.0.2.50 and tcp port 8080" 2>/dev/null | wc -l); [ "$t" -gt 0 ] && [ "$m" = "$t" ]')])
# 7
b.choice('SYN 만 반복되는 캡처', 'tcpdump 에 클라이언트가 보낸 `Flags [S]` 패킷만 1초, 2초, 4초 간격으로 늘려 가며 반복해서 보이고 서버가 보낸 패킷은 하나도 없습니다. 가장 알맞은 해석은?', '응답이 아예 없다는 것과 거부 응답이 왔다는 것의 차이를 생각해 보세요.',
         ["패킷이 중간에서 버려지거나 응답이 돌아오지 못한다", "서버 포트가 닫혀 있어 RST 로 즉시 거부당하고 있다", "연결은 이미 성공했고 데이터를 기다리는 중이다", "클라이언트가 접속을 취소하고 연결을 정상적으로 끊었다"], 0,
         '응답이 전혀 없고 SYN 이 지수 백오프로 재전송되는 것은 방화벽 DROP·경로 문제 등으로 요청이 닿지 않거나 응답이 돌아오지 못할 때의 전형적인 모습입니다. 포트가 닫혀 있다면 RST 가 즉시 돌아오고, 연결이 성공했다면 SYN-ACK 이 보입니다.')
# 8
b.choice('Flags [P.] 읽기', '캡처 한 줄에 `Flags [P.]` 가 있습니다. 이 표시가 뜻하는 것으로 가장 알맞은 것은?', '`P` 와 `.` 이 각각 무엇을 뜻하는지 `man tcpdump` 의 Flags 항목에서 찾아보세요.',
         ["데이터를 즉시 전달하라는 표시와 함께 ACK 도 담은 패킷이다", "연결을 요청하면서 동시에 상대의 연결 요청에 응답하는 핸드셰이크 패킷이다", "연결을 끊으면서 상대의 종료 요청에 마지막 ACK 를 함께 보내는 패킷이다", "오류가 나서 연결을 강제로 거부하고 상대에게 즉시 끊으라고 알리는 패킷이다"], 0,
         'P 는 PSH(받은 데이터를 바로 애플리케이션에 넘기라는 표시), `.` 은 ACK 입니다. 그래서 `[P.]` 는 실제 데이터를 실은 패킷입니다. 연결 요청은 `[S]`·`[S.]`, 종료는 `[F.]`, 강제 거부·중단은 `[R]`·`[R.]` 입니다.')
# 9
b.fill('저장한 캡처 읽기', '앞에서 `-w` 로 저장한 캡처 파일(`/tmp/cap.pcap`)을 다시 열어 내용을 읽는 옵션을 채우세요.', '파일에 쓰는 옵션(`-w`)과 짝이 되는 옵션입니다.',
       'tcpdump -nn -{0} /tmp/cap.pcap', ['r', 'i', 'c', 'e'], [0],
       '`-r` 은 저장된 캡처 파일을 읽어 출력합니다. `-i` 는 캡처할 인터페이스, `-c` 는 잡을 패킷 개수, `-e` 는 링크 계층(MAC) 헤더 출력입니다. 파일로 저장해 두면 장애 시점의 패킷을 나중에 천천히 분석할 수 있습니다.')
# 10
b.order('연결 장애를 캡처로 확인하는 순서', '클라이언트에서 특정 서버 포트로 접속이 안 되는 원인을 서버 쪽 캡처로 확인하려 합니다. 올바른 순서로 놓으세요.', '캡처를 걸어 둔 뒤에 문제를 재현해야 합니다.',
        ['저장된 캡처 파일을 열어 SYN 만 반복되는지, SYN-ACK 나 RST 가 오는지 읽는다', '대상 호스트와 포트로 좁힌 필터로 `-w` 파일에 저장하면서 캡처를 시작한다', '캡처를 멈춘다', '클라이언트에서 같은 접속을 한 번 시도해 재현한다'], [1, 3, 2, 0],
        '필터를 좁혀 캡처를 먼저 걸고, 그 상태에서 접속을 재현하면 해당 패킷만 남습니다. 재현이 끝나면 캡처를 멈추고, 쌓인 패킷에서 요청과 응답(SYN-ACK 또는 RST)이 있는지 읽어 원인을 가립니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''tcpdump -nn -r /srv/cap/http.pcap

''' + EX + '''# 203.0.113.10.80 > ... 으로 시작하고 Flags [P.] 인 줄의 length 를 적는다
echo 231 > /tmp/resp_len.txt

# 길이 0 패킷은 ACK 같은 제어 패킷이다. 실제 데이터가 오가는 것은 P(push) 패킷이다. 응답 길이는 헤더와 본문을 합친 값이고 실행마다 바뀐다''',
    3: '''tcpdump -nn -r /srv/cap/syn.pcap

# Flags [S] 인 줄의 수를 센다
tcpdump -nn -r /srv/cap/syn.pcap | grep -cF 'Flags [S]'

''' + EX + '''# 처음 한 번을 뺀 수를 적는다. 4줄이면 재전송은 3번이다
echo 3 > /tmp/retrans.txt

# 출발지 포트와 seq 가 모두 같으니 같은 요청을 다시 보낸 것이다. 응답(SYN-ACK 나 RST)이 전혀 없는 것이 특징이고 접속하는 쪽은 결국 시간 초과를 본다. 재전송 간격은 커널 설정에 따라 다르다. 전통적으로 1, 2, 4 초로 두 배씩 늘고(지수 백오프), 최근 커널은 처음 몇 번을 1초 간격으로 보내기도 한다''',
    5: '''tcpdump -nn -r /srv/cap/dns.pcap

''' + EX + '''# NXDomain 응답 줄의 번호와 같은 번호로 보낸 질의(번호 뒤에 +)를 찾아, A? 뒤의 이름을 적는다
echo test.example.com > /tmp/nx_name.txt

# + 는 재귀 질의를 요청했다는 표시다. 응답의 숫자 2/0/0 은 답·권한·추가 레코드 수이고, NXDomain 응답의 0/1/0 은 답이 없고 권한(SOA) 레코드만 있다는 뜻이다''',
})

if __name__ == '__main__':
    preview(b)
