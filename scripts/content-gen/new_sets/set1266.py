import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1266: 네트워크 단원 83(이름 해석과 주소 배정) 실습 4 — 570·997·1130 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 83 은 실습 28.8%.
# 비교한 세트: 405·396·397(DNS·DHCP·dnsmasq 퀴즈, 405 에 TC 비트 개념), 570(dig 출력·hosts 가 DNS 를 덮는다·resolv.conf 읽기),
#   997(DHCP 임대·로그 읽기), 1130(답 없는 첫 DNS 서버·timeout/attempts, search·ndots, /etc/services, hosts 첫 이름·hostname -f),
#   804(단원 4: 묵은 hosts 줄·nsswitch [NOTFOUND=return]·gai.conf), 679(hosts 중복 첫 줄), 825(hosts 로 getent 역방향 한 줄),
#   81(단원 3 퀴즈: "TCP 53 을 막으면 큰 응답만 실패" 보기), 1134(ip·ss 손연습 2). 2026-12-15 grep: LOCALDOMAIN·RES_OPTIONS·options rotate·
#   UseDNS·정방향 확인(FCrDNS)·잘린 응답의 TCP 재질의 실습은 새 세트·마이그레이션·스냅숏 어디에도 없다.
# 겹치지 않게: 1 주소가 많은 이름만 안 풀리는 것(UDP 응답이 잘려 TCP 로 다시 묻는데 방화벽이 TCP 53 을 막음)을 tcpdump 로 찾아 규칙 고치기
#   (81 은 같은 현상의 퀴즈 보기 하나), 2 프로세스 환경 변수 LOCALDOMAIN 이 resolv.conf 의 search 를 덮어 한 서비스만 옛 DB 로 가는 것을
#   /proc/PID/environ 으로 찾기, 3 접속 주소를 역방향(PTR)으로 풀고 그 이름을 다시 정방향으로 풀어 맞지 않는 주소 가리기(825 는 hosts 한 줄 역방향),
#   4 options rotate 로 번갈아 묻는 DNS 서버 셋 중 옛 답을 주는 서버를 찾아 빼기(1130 Q1 은 답이 없는 서버의 시간 문제).
# 주소 배정(DHCP·SLAAC)은 이 샌드박스에서 실제 도구로 못 한다: dnsmasq·udhcpc·dhclient 가 없고, IPv6 가 꺼져 있으며(/proc/sys/net/ipv6 없음),
#   netns·unshare 는 SYS_ADMIN 이 없어 막힌다. 그래서 이 세트는 이름 해석 넷으로 채웠다.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN·NET_RAW, 네트워크 none). dig·nslookup·python3 없음 → DNS 는 이 컨테이너 안의 작은 perl 응답기
#   (10.53.0.x 를 lo 에 붙임, UDP·TCP, A·PTR, UDP 응답이 512바이트를 넘으면 답을 비우고 TC 비트를 세움). glibc 해석기·getent·tcpdump·iptables 는 진짜다.
#   실측(이 클라우드 ln-e, glibc 2.35): 주소 40개 이름은 UDP 답에 TC(tcpdump 에 "|") → TCP 53 으로 다시 묻는다. TCP 를 REJECT(tcp-reset)하면 getent 가
#   바로 rc 2, DROP 이면 2분 넘게 멈춰서 REJECT 로 둔다. lo 트래픽도 OUTPUT 을 지나며, 응답 패킷 목적지가 10.53.0.x 라 ESTABLISHED 허용이 먼저 있어야 한다.
#   LOCALDOMAIN=도메인 이 있으면 그 프로세스는 resolv.conf 의 search 대신 그 도메인을 붙인다. options rotate 면 getent 실행마다 시작 서버가 바뀌었다
#   (두 서버에 10번 조회 → 14/16 질의). getent hosts IP 는 hosts 에 없으면 PTR 을 DNS 로 묻는다. getent hosts 이름 은 주소 여러 개를 모두 찍는다.
#   /etc/hosts·resolv.conf 는 docker 마운트라 sed -i 가 안 되고 cat > 로 덮어쓴다. PID 1 이 sleep 이라 죽인 프로세스는 좀비로 남는다(채점은 cmdline 으로 본다).
# 허점(받아들임): 학습자가 root 라 기대값(/var/tmp/.lab_*)을 읽을 수 있다. 위협 모델(사내 구성원) 안이다.

# 공통: 앞 문제가 남긴 프로세스·주소·방화벽·설정 파일을 되돌린다. 처음 한 번 원본을 보관한다.
RESET = r"""cd /; umask 022
[ -f /var/tmp/.lab_pids ] && kill $(cat /var/tmp/.lab_pids) 2>/dev/null
for p in $(ps -eo pid=,args= | awk '$3 == "/srv/lab/report-agent.sh" {print $1}'); do kill $p 2>/dev/null; done
rm -f /var/tmp/.lab_* /run/report-agent.pid /var/log/report-agent.log /etc/default/report-agent
mkdir -p /usr/local/share/etude-orig
for f in hosts resolv.conf; do [ -f /usr/local/share/etude-orig/$f ] || cp /etc/$f /usr/local/share/etude-orig/$f; done
for f in hosts resolv.conf; do cat /usr/local/share/etude-orig/$f > /etc/$f; done
iptables -D OUTPUT -j EGRESS 2>/dev/null; iptables -F EGRESS 2>/dev/null; iptables -X EGRESS 2>/dev/null
for a in 2 3 4; do ip addr del 10.53.0.$a/32 dev lo 2>/dev/null; done
rm -rf /srv/lab /root/lab; mkdir -p /srv/lab /root/lab
r() { echo $(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % $1 )); }
"""

# 작은 DNS 응답기: 영역 파일 한 줄 "이름 종류 값..."(종류 A 또는 PTR). 없는 이름은 NXDOMAIN, 이름은 있는데 그 종류가 없으면 빈 NOERROR.
# UDP 답이 512바이트를 넘으면 답을 비우고 TC 비트를 세운다(클라이언트가 TCP 로 다시 묻는다). 질의 기록은 "프로토콜 이름 종류".
DNS_PL = r"""use strict; use IO::Socket::INET; use IO::Select;
my ($addr, $zone, $log) = @ARGV; $0 = "dns-$addr";
my %rr; open(my $z, '<', $zone) or die "zone: $!"; while (<$z>) { my ($n, $t, @v) = split; next unless @v; push @{$rr{lc($n) . " $t"}}, @v; } close $z;
my $u = IO::Socket::INET->new(LocalAddr => $addr, LocalPort => 53, Proto => 'udp') or die "udp: $!";
my $t = IO::Socket::INET->new(LocalAddr => $addr, LocalPort => 53, Proto => 'tcp', Listen => 8, ReuseAddr => 1) or die "tcp: $!";
sub enc { join('', map { chr(length $_) . $_ } split /\./, $_[0]) . "\0" }
sub answer { my ($buf, $proto) = @_;
  my $id = substr($buf, 0, 2); my $p = 12; my @l;
  while ($p < length $buf) { my $n = ord(substr($buf, $p, 1)); last if $n == 0; push @l, substr($buf, $p + 1, $n); $p += $n + 1; }
  my $q = substr($buf, 12, $p + 5 - 12); my $qt = unpack('n', substr($buf, $p + 1, 2)); my $name = lc join('.', @l);
  my $tn = $qt == 1 ? 'A' : $qt == 12 ? 'PTR' : $qt == 28 ? 'AAAA' : $qt;
  my $exists = grep { index($_, "$name ") == 0 } keys %rr; my $v = $rr{"$name $tn"}; my $r;
  if (!$exists) { $r = $id . pack('n', 0x8183) . pack('nnnn', 1, 0, 0, 0) . $q; }
  elsif (!$v) { $r = $id . pack('n', 0x8180) . pack('nnnn', 1, 0, 0, 0) . $q; }
  else { $r = $id . pack('n', 0x8180) . pack('nnnn', 1, scalar(@$v), 0, 0) . $q;
    for (@$v) { if ($qt == 1) { $r .= pack('nnnNn', 0xc00c, 1, 1, 30, 4) . pack('C4', split /\./); }
                else { my $d = enc($_); $r .= pack('nnnNn', 0xc00c, 12, 1, 30, length $d) . $d; } } }
  my $tc = 0; if ($proto eq 'udp' && length($r) > 512) { $r = $id . pack('n', 0x8380) . pack('nnnn', 1, 0, 0, 0) . $q; $tc = 1; }
  return ($r, "$proto $name $tn" . ($tc ? ' TC' : ''));
}
sub logit { return unless $log; open(my $o, '>>', $log); print $o "$_[0]\n"; close $o; }
my $sel = IO::Select->new($u, $t);
while (1) { for my $s ($sel->can_read) {
  if ($s == $u) { my $buf; my $peer = $u->recv($buf, 4096) or next; my ($r, $l) = answer($buf, 'udp'); $u->send($r, 0, $peer); logit($l); }
  else { my $c = $t->accept or next; my $hd;
    if (read($c, $hd, 2) == 2) { my $buf; read($c, $buf, unpack('n', $hd)); my ($r, $l) = answer($buf, 'tcp'); syswrite($c, pack('n', length $r) . $r); logit($l); }
    close $c; }
}}
"""

# dns_up 주소 영역파일 기록파일 : lo 에 주소를 붙이고 응답기를 띄운다. dns_wait N : UDP 53 을 듣는 응답기가 N 개가 될 때까지 기다린다.
DNS_FN = r"""cat > /srv/lab/dns.pl <<'EOF'
""" + DNS_PL + r"""EOF
dns_up() { ip addr add $1/32 dev lo 2>/dev/null; setsid perl /srv/lab/dns.pl $1 $2 $3 </dev/null >/dev/null 2>&1 & echo $! >> /var/tmp/.lab_pids; }
dns_wait() { i=0; until [ $(ss -Hlun 'sport = :53' | grep -c '10\.53\.0\.') -ge $1 ] || [ $i -ge 50 ]; do i=$((i+1)); sleep 0.1; done; }
"""

# ---------- 1 주소가 많은 이름과 TCP 53
TC = RESET + DNS_FN + r"""N=$(( $(r 12) + 32 )); S=$(( $(r 200) + 20 )); API=10.31.$(( $(r 200) + 20 )).$(( $(r 200) + 20 ))
echo $N > /var/tmp/.lab_n; echo $API > /var/tmp/.lab_api
{ printf 'edge-pool.corp.example A'; i=1; while [ $i -le $N ]; do printf ' 10.32.%s.%s' $S $((i + 10)); i=$((i+1)); done; echo
  echo "api.corp.example A $API"; } > /var/tmp/.lab_zone
dns_up 10.53.0.2 /var/tmp/.lab_zone ''
setsid perl -MIO::Socket::INET -e '$0 = "dns-admin"; my $s = IO::Socket::INET->new(LocalAddr => "10.53.0.2", LocalPort => 8053, Listen => 8, ReuseAddr => 1) or die; while (my $c = $s->accept) { close $c }' </dev/null >/dev/null 2>&1 &
echo $! >> /var/tmp/.lab_pids
dns_wait 1
printf 'nameserver 10.53.0.2\noptions timeout:1 attempts:1\n' > /etc/resolv.conf; md5sum /etc/resolv.conf | cut -d' ' -f1 > /var/tmp/.lab_rmd5
iptables -N EGRESS; iptables -A OUTPUT -j EGRESS
iptables -A EGRESS -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A EGRESS -d 10.53.0.2 -p udp --dport 53 -m comment --comment dns-query -j ACCEPT
iptables -A EGRESS -p tcp --dport 25 -m comment --comment no-direct-smtp -j REJECT --reject-with tcp-reset
iptables -A EGRESS -d 10.53.0.0/24 -p tcp -m comment --comment dns-range-tcp-closed -j REJECT --reject-with tcp-reset
cat > /root/lab/ticket.txt <<'EOF'
[장애] 배포 도구가 edge-pool.corp.example 을 못 찾음
- api.corp.example 같은 다른 이름은 잘 풀림
- edge-pool 은 엣지 서버 전부(30대 넘음)를 주소로 가진 이름
- 지난주 보안팀이 DNS 서버 대역(10.53.0.0/24)으로 가는 TCP 를 막는 규칙을 넣음 (DNS 는 UDP 만 쓴다고 판단)
EOF
"""

# ---------- 2 서비스 환경 변수 LOCALDOMAIN
ENV = RESET + DNS_FN + r"""NEW=10.71.$(( $(r 100) + 20 )).$(( $(r 200) + 20 )); OLD=10.70.$(( $(r 100) + 20 )).$(( $(r 200) + 20 ))
echo $NEW > /var/tmp/.lab_new; echo $OLD > /var/tmp/.lab_old
printf 'db.corp.example A %s\ndb.legacy.corp.example A %s\nwiki.corp.example A 10.71.9.9\n' $NEW $OLD > /var/tmp/.lab_zone
dns_up 10.53.0.2 /var/tmp/.lab_zone ''
dns_wait 1
printf 'nameserver 10.53.0.2\nsearch corp.example\noptions timeout:1 attempts:1\n' > /etc/resolv.conf
cat > /etc/default/report-agent <<'EOF'
# report-agent 환경 설정 (agentctl 이 읽어 환경 변수로 넘긴다)
REPORT_TARGET=db
REPORT_INTERVAL=1
# 2024 이전 이전 작업 때 임시로 넣음
LOCALDOMAIN=legacy.corp.example
TZ=Asia/Seoul
EOF
cat > /srv/lab/report-agent.sh <<'EOF'
#!/bin/sh
# 보고서 에이전트: REPORT_INTERVAL 초마다 보고서 DB 이름을 풀어 그 주소로 접속한다 (여기서는 푼 주소를 기록만 한다)
echo $$ > /run/report-agent.pid
while :; do
  echo "$(date +%T) $REPORT_TARGET -> $(getent hosts "$REPORT_TARGET" | awk '{print $1; exit}')" >> /var/log/report-agent.log
  sleep "${REPORT_INTERVAL:-1}"
done
EOF
cat > /srv/lab/agentctl <<'EOF'
#!/bin/sh
# report-agent 시작·중지 (systemd 대신 쓰는 간단한 관리 스크립트). 사용법: agentctl start|stop|restart
PIDF=/run/report-agent.pid
stop() { [ -f $PIDF ] && kill $(cat $PIDF) 2>/dev/null; rm -f $PIDF; }
start() { set -a; . /etc/default/report-agent; set +a; setsid /srv/lab/report-agent.sh </dev/null >/dev/null 2>&1 & sleep 0.3; }
case "$1" in start) start ;; stop) stop ;; restart) stop; sleep 0.2; start ;; *) echo "usage: $0 start|stop|restart"; exit 2 ;; esac
EOF
chmod 755 /srv/lab/report-agent.sh /srv/lab/agentctl
md5sum /srv/lab/report-agent.sh /srv/lab/agentctl /etc/resolv.conf /var/tmp/.lab_zone > /var/tmp/.lab_md5
/srv/lab/agentctl start
i=0; until [ -s /var/log/report-agent.log ] || [ $i -ge 30 ]; do i=$((i+1)); sleep 0.1; done
"""

# 에이전트 수: 에이전트가 $(...) 로 잠깐 띄우는 하위 셸도 args 가 같으므로, 부모가 에이전트가 아닌 것만 센다
AGENT_PS = ("ps -eo pid=,ppid=,stat=,args= | awk '$3 !~ /Z/ && $5 == \"/srv/lab/report-agent.sh\" {p[$1] = $2} "
            "END {n = 0; for (k in p) if (!(p[k] in p)) n++; print n}'")

# ---------- 3 역방향으로 풀고 다시 정방향으로
FC = RESET + DNS_FN + r"""SEED=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')
awk -v seed=$SEED 'BEGIN { srand(seed); s = int(rand() * 200) + 20; t = int(rand() * 200) + 20
  split("vpn-gw ci-runner backup01 jump01 office-nat deploy02 monitor build03", nm, " ")
  split("ok ok ok multi noptr dangling mismatch mismatch", k, " ")
  for (i = 8; i > 1; i--) { j = int(rand() * i) + 1; x = k[i]; k[i] = k[j]; k[j] = x }
  for (i = 1; i <= 8; i++) {
    ip = "10.44." s "." (i * 25 + int(rand() * 20)); name = nm[i] ".corp.example"; split(ip, o, ".")
    print ip > "/var/tmp/.lab_ips"
    if (k[i] != "noptr") print o[4] "." o[3] "." o[2] "." o[1] ".in-addr.arpa PTR " name > "/var/tmp/.lab_zone"
    if (k[i] == "ok") print name " A " ip > "/var/tmp/.lab_zone"
    if (k[i] == "multi") print name " A 10.46." t "." (i + 3) " " ip > "/var/tmp/.lab_zone"
    if (k[i] == "mismatch") print name " A 10.45." t "." (i * 25 + int(rand() * 20)) > "/var/tmp/.lab_zone"
    if (k[i] != "ok" && k[i] != "multi") print ip > "/var/tmp/.lab_bad"
  } }'
sort -o /var/tmp/.lab_bad /var/tmp/.lab_bad
dns_up 10.53.0.2 /var/tmp/.lab_zone ''
dns_wait 1
printf 'nameserver 10.53.0.2\noptions timeout:1 attempts:1\n' > /etc/resolv.conf
SEED2=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')
awk -v seed=$SEED2 'BEGIN { srand(seed) } { ip[NR] = $1 } END {
  for (n = 0; n < 14; n++) { i = (n < 8) ? n + 1 : int(rand() * 8) + 1; m = 10 + n * 3 + int(rand() * 3)
    printf "Dec 15 09:%02d:%02d web01 sshd[%d]: Accepted publickey for deploy from %s port %d ssh2\n", m, int(rand() * 60), 20000 + int(rand() * 9000), ip[i], 40000 + int(rand() * 20000) } }' /var/tmp/.lab_ips > /root/lab/auth.log
"""

# ---------- 4 옛 답을 주는 DNS 서버
STALE = RESET + DNS_FN + r"""NEW=10.81.$(( $(r 100) + 20 )).$(( $(r 200) + 20 )); OLD=10.80.$(( $(r 100) + 20 )).$(( $(r 200) + 20 )); BAD=10.53.0.$(( $(r 3) + 2 ))
echo $NEW > /var/tmp/.lab_new; echo $BAD > /var/tmp/.lab_bad
printf 'api.corp.example A %s\nwww.corp.example A 10.81.1.10\n' $NEW > /var/tmp/.lab_zone_good
printf 'api.corp.example A %s\nwww.corp.example A 10.81.1.10\n' $OLD > /var/tmp/.lab_zone_old
for a in 10.53.0.2 10.53.0.3 10.53.0.4; do
  if [ $a = $BAD ]; then dns_up $a /var/tmp/.lab_zone_old ''; else dns_up $a /var/tmp/.lab_zone_good ''; fi
done
dns_wait 3
printf '# 사내 DNS 세 대. 한 대에 몰리지 않게 번갈아 묻는다\nnameserver 10.53.0.2\nnameserver 10.53.0.3\nnameserver 10.53.0.4\noptions rotate timeout:1 attempts:1\n' > /etc/resolv.conf
"""

b = SetBuilder(1266, '이름 해석 손연습 2: 잘린 응답과 TCP 53, 서비스만 다르게 푸는 LOCALDOMAIN, 역방향·정방향 맞춰 보기, 옛 답을 주는 DNS 서버',
               '실제 glibc 해석기와 getent·tcpdump·iptables 로 이름 해석 문제를 찾아 고칩니다. 주소가 많은 이름만 안 풀리는 원인(잘린 UDP 응답과 막힌 TCP 53)을 '
               '캡처로 찾고, 셸과 서비스가 같은 이름을 다르게 푸는 이유를 프로세스 환경 변수에서 찾고, 접속 주소를 역방향으로 풀어 다시 정방향으로 맞춰 보고, '
               '번갈아 묻는 DNS 서버 중 옛 답을 주는 한 대를 가려냅니다. DNS 서버는 이 컨테이너 안의 작은 응답기이고 값은 할 때마다 바뀝니다.',
               'linux-net', '네트워크', 83, 0, '🔎',
               [{"title": "resolv.conf(5): rotate, LOCALDOMAIN", "url": "https://man7.org/linux/man-pages/man5/resolv.conf.5.html"},
                {"title": "RFC 7766: DNS over TCP", "url": "https://www.rfc-editor.org/rfc/rfc7766"},
                {"title": "getent(1)", "url": "https://man7.org/linux/man-pages/man1/getent.1.html"},
                {"title": "sshd_config(5): UseDNS", "url": "https://man7.org/linux/man-pages/man5/sshd_config.5.html"}], 1266)
b.use_case = '큰 DNS 응답만 실패하거나, 한 서비스만 옛 주소로 가거나, 접속 기록의 역방향 이름이 의심스럽거나, 가끔만 옛 주소가 나올 때 원인을 찾아 고쳐요.'

# 1
b.nt('주소가 많은 이름만 안 풀린다: 잘린 응답과 TCP 53',
     '`/root/lab/ticket.txt` 의 장애입니다. `getent hosts api.corp.example` 은 되는데 `getent hosts edge-pool.corp.example` 은 아무것도 나오지 않습니다. '
     'DNS 서버(`10.53.0.2`)에는 두 이름이 다 있습니다. 이 서버의 나가는 방화벽 규칙은 `iptables -S EGRESS` 로 볼 수 있습니다.\n'
     '1. `tcpdump -ni lo port 53` 을 켜 두고 두 이름을 풀어 보며 무엇이 다른지 확인하세요.\n'
     '2. `edge-pool.corp.example` 이 **주소 전부**로 풀리게 방화벽을 고치세요. 단, 메일 직접 발송 금지 규칙(`no-direct-smtp`)은 그대로 두고, '
     'DNS 서버의 **다른 TCP 포트**(예: 관리 포트 `8053`)는 계속 막혀 있어야 합니다. `/etc/resolv.conf` 와 DNS 서버는 건드리지 않습니다.',
     'UDP 로 보낼 DNS 응답이 512바이트를 넘으면 서버는 답을 잘라(이 실습의 서버는 답을 아예 비워) "잘렸음"(TC) 표시를 세워 보냅니다. tcpdump 에서는 응답의 질의 번호 뒤에 `|` 로 보입니다. '
     '클라이언트는 그때 같은 질의를 **TCP 53** 으로 다시 보냅니다. 규칙은 위에서부터 처음 맞는 것이 적용되니, `iptables -I EGRESS 위치 ...` 로 막는 규칙보다 앞에 허용 규칙을 넣을 수 있습니다.',
     "cat /root/lab/ticket.txt; iptables -S EGRESS\n"
     "timeout 3 tcpdump -lni lo port 53 & sleep 1\ngetent hosts api.corp.example; getent hosts edge-pool.corp.example; echo rc=$?\nsleep 2\n\n"
     "# api 의 답은 'A 10.31...' 로 오지만 edge-pool 의 A 답은 '번호| 0/0/0' (TC) 로 온다\n"
     "# 그 뒤 클라이언트가 TCP 53 으로 다시 물으려 하지만, SYN 은 방화벽(OUTPUT)에서 막혀 캡처에 안 보이고 방화벽이 만든 RST(Flags [R.])만 보인다 → dns-range-tcp-closed 규칙\n\n"
     "iptables -I EGRESS 3 -d 10.53.0.2 -p tcp --dport 53 -m comment --comment dns-query-tcp -j ACCEPT\n"
     "iptables -S EGRESS\ngetent hosts edge-pool.corp.example | wc -l\n\n"
     "# 막는 규칙을 통째로 지우면 관리 포트 8053 까지 열린다. DNS 는 UDP 와 TCP 53 을 둘 다 열어야 한다\n"
     "# (EDNS 로 UDP 크기를 키워도 그보다 큰 응답은 TCP 로 받아야 한다)",
     TC,
     [chk('edge-pool 이 주소 전부로 풀린다', '[ "$(getent hosts edge-pool.corp.example | awk \'{print $1}\' | sort -u | wc -l)" = "$(cat /var/tmp/.lab_n)" ]'),
      chk('작은 이름은 여전히 UDP 로 풀린다', 'getent hosts api.corp.example | grep -q "^$(cat /var/tmp/.lab_api)[[:space:]]"'),
      chk('메일 금지 규칙이 그대로다', 'iptables -C EGRESS -p tcp --dport 25 -m comment --comment no-direct-smtp -j REJECT --reject-with tcp-reset 2>/dev/null && iptables -C OUTPUT -j EGRESS 2>/dev/null'),
      chk('DNS 서버의 다른 TCP 포트는 막혀 있다', '! nc -z -w1 10.53.0.2 8053 2>/dev/null && ss -Hltn "sport = :8053" | grep -q "10\\.53\\.0\\.2:8053"'),
      chk('resolv.conf 는 그대로다', '[ "$(md5sum /etc/resolv.conf | cut -d" " -f1)" = "$(cat /var/tmp/.lab_rmd5)" ]')])

# 2
b.nt('셸에서는 맞는데 서비스만 옛 DB 로: LOCALDOMAIN',
     '보고서 에이전트(`/srv/lab/report-agent.sh`)는 1초마다 `db` 라는 짧은 이름을 풀어 그 주소의 DB 에 접속합니다(여기서는 `/var/log/report-agent.log` 에 푼 주소만 남깁니다). '
     '셸에서 `getent hosts db` 를 하면 새 DB 주소가 나오는데, 에이전트 기록에는 반납한 옛 DB 주소가 찍힙니다.\n'
     '에이전트가 왜 다르게 푸는지 찾아, 에이전트 설정 파일 `/etc/default/report-agent` 에서 **원인이 된 줄을 지우고** `/srv/lab/agentctl restart` 로 다시 띄워 **새 주소**로 가게 하세요. '
     '설정 파일의 다른 줄, 스크립트(`report-agent.sh`, `agentctl`), `/etc/resolv.conf` 는 그대로 둡니다. 에이전트는 하나만 떠 있어야 합니다.',
     '같은 프로그램이 다르게 동작하면 **그 프로세스의 환경**을 봅니다. 실행 중인 프로세스의 환경 변수는 `/proc/PID/environ` 에 NUL 로 구분되어 있어 `tr \'\\0\' \'\\n\'` 로 풀어 봅니다(PID 는 `/run/report-agent.pid`). '
     'glibc 해석기는 몇몇 환경 변수로 resolv.conf 설정을 프로세스마다 덮어씁니다(resolv.conf(5) 의 끝부분).',
     "tail -3 /var/log/report-agent.log; getent hosts db\n"
     "tr '\\0' '\\n' < /proc/$(cat /run/report-agent.pid)/environ\n\n"
     "# LOCALDOMAIN=legacy.corp.example 이 있다. 이 변수가 있으면 그 프로세스는 resolv.conf 의 search 대신 이 도메인을 붙인다\n"
     "LOCALDOMAIN=legacy.corp.example getent hosts db   # 셸에서도 똑같이 옛 주소가 나온다\n\n"
     "grep -v '^LOCALDOMAIN=' /etc/default/report-agent > /tmp/ra.new && cat /tmp/ra.new > /etc/default/report-agent\n"
     "/srv/lab/agentctl restart\nsleep 2.5; tail -3 /var/log/report-agent.log\n\n"
     "# 설정만 고치고 다시 띄우지 않으면 이미 떠 있는 프로세스의 환경은 바뀌지 않는다\n"
     "# resolv.conf(5) 에 따르면 RES_OPTIONS(ndots·timeout 등) 환경 변수도 같은 식으로 그 프로세스의 options 를 덮어쓴다",
     ENV,
     [chk('떠 있는 에이전트의 환경에 LOCALDOMAIN 이 없다',
          'p=$(cat /run/report-agent.pid 2>/dev/null); [ -n "$p" ] && tr "\\0" "\\n" < /proc/$p/cmdline 2>/dev/null | grep -qx /srv/lab/report-agent.sh && '
          '! tr "\\0" "\\n" < /proc/$p/environ | grep -q "^LOCALDOMAIN=" && tr "\\0" "\\n" < /proc/$p/environ | grep -qx "REPORT_TARGET=db" && [ "$(' + AGENT_PS + ')" = 1 ]'),
      chk('에이전트가 새 DB 주소로 간다',
          'L=/var/log/report-agent.log; n=$(wc -l < $L); i=0; while [ $(wc -l < $L) -lt $((n + 2)) ] && [ $i -lt 60 ]; do i=$((i+1)); sleep 0.1; done; '
          '[ $(wc -l < $L) -ge $((n + 2)) ] && [ "$(tail -n +$((n + 1)) $L | grep -cv " -> $(cat /var/tmp/.lab_new)$")" = 0 ]'),
      chk('설정 파일의 다른 줄은 그대로다',
          'F=/etc/default/report-agent; grep -qx "REPORT_TARGET=db" $F && grep -qx "REPORT_INTERVAL=1" $F && grep -qx "TZ=Asia/Seoul" $F && ! grep -Eq "^[[:space:]]*(export[[:space:]]+)?LOCALDOMAIN=" $F'),
      chk('스크립트·resolv.conf·DNS 는 그대로다', 'md5sum -c --quiet /var/tmp/.lab_md5 >/dev/null 2>&1')])

# 3
b.nt('접속 주소를 역방향으로 풀고 다시 정방향으로 맞춰 보기',
     '`/root/lab/auth.log` 는 이 서버의 sshd 접속 기록입니다. sshd 의 `UseDNS` 처럼 접속한 주소마다 다음을 확인하려 합니다.\n'
     '- 주소를 **역방향**(PTR)으로 풀어 이름을 얻고, 그 이름을 다시 **정방향**(A)으로 풀었을 때 처음 주소가 나와야 통과입니다. 이름에 주소가 여러 개면 그중 하나만 맞아도 통과입니다.\n'
     '- 역방향 이름이 없거나, 그 이름이 정방향으로 안 풀리거나, 다른 주소로만 풀리면 실패입니다.\n'
     '기록에 나온 접속 주소 중 **확인에 실패한 주소**를 한 줄에 하나씩 `/root/lab/suspect.txt` 에 적으세요(순서 무관, 중복 없이).',
     '`getent hosts 주소` 는 주소로 이름을 찾고(hosts 에 없으면 DNS 의 PTR), `getent hosts 이름` 은 이름으로 주소를 찾습니다. 이름에 주소가 여러 개면 한 줄에 하나씩 모두 나옵니다. '
     '기록 한 줄에서 주소는 `from` 다음 칸입니다. 같은 주소가 여러 번 나오니 먼저 `sort -u` 로 줄이세요.',
     "awk '{for (i = 1; i < NF; i++) if ($i == \"from\") print $(i + 1)}' /root/lab/auth.log | sort -u > /tmp/ips.txt\n"
     "for ip in $(cat /tmp/ips.txt); do\n"
     "  name=$(getent hosts $ip | awk '{print $2}')\n"
     "  if [ -z \"$name\" ] || ! getent hosts \"$name\" | awk '{print $1}' | grep -qx \"$ip\"; then echo $ip; fi\n"
     "done > /root/lab/suspect.txt\ncat /root/lab/suspect.txt\n\n"
     "# 실패는 세 가지 모습이다: PTR 이 없음, PTR 이름이 없는 이름(NXDOMAIN), PTR 이름이 다른 주소로 풀림\n"
     "# 정방향 결과의 첫 줄만 비교하면 주소가 여러 개인 이름을 잘못 실패로 친다\n"
     "# sshd 는 UseDNS yes 일 때 이런 확인을 하고, 맞지 않으면 로그에 경고를 남긴다(문구는 버전마다 다르다)",
     FC,
     [chk('실패한 주소를 모두, 그것만 적었다',
          '[ -s /root/lab/suspect.txt ] && [ "$(tr -d "\\r" < /root/lab/suspect.txt | awk "NF" | sed "s/[[:space:]]//g" | sort -u)" = "$(cat /var/tmp/.lab_bad)" ]'),
      chk('통과해야 할 주소를 넣지 않았다',
          'ok=0; for ip in $(cat /var/tmp/.lab_ips); do grep -qx "$ip" /var/tmp/.lab_bad && continue; grep -q "^[[:space:]]*$ip[[:space:]]*$" /root/lab/suspect.txt 2>/dev/null && ok=1; done; [ -f /root/lab/suspect.txt ] && [ $ok = 0 ]')])

# 4
b.nt('번갈아 묻는 DNS 서버 중 옛 답을 주는 한 대',
     '`/etc/resolv.conf` 에는 DNS 서버 세 대가 있고 `options rotate` 로 번갈아 묻습니다. 그런데 `api.corp.example` 을 여러 번 풀면 가끔 이전하기 전의 **옛 주소**가 나옵니다. '
     '세 서버 중 한 대가 옛 영역을 들고 있습니다.\n'
     '옛 답을 주는 서버를 찾아 `/etc/resolv.conf` 의 목록에서 **그 서버만** 빼세요. 나머지 두 서버와 `rotate` 는 그대로 두고, DNS 서버 프로세스는 건드리지 않습니다(그 서버는 담당 팀이 고칩니다).',
     '`for i in 1 2 3 4 5 6 7 8 9 10; do getent hosts api.corp.example; done` 로 답이 섞이는지 봅니다. 어느 서버가 어떤 답을 줬는지는 `tcpdump -ni lo port 53` 의 응답 줄(`서버주소.53 > ...: ... A 주소`)에 보입니다. '
     'dig 가 없을 때는 resolv.conf 를 잠시 서버 한 대만 남겨 하나씩 물어보는 방법도 있습니다(끝나면 되돌립니다).',
     "for i in 1 2 3 4 5 6 7 8; do getent hosts api.corp.example; done | sort | uniq -c   # 답이 섞인다\n\n"
     "# 서버마다 따로 묻는다: resolv.conf 를 잠시 그 서버 한 대만 남기고 물은 뒤 되돌린다\n"
     "cp /etc/resolv.conf /tmp/resolv.bak\n"
     "for s in $(awk '$1 == \"nameserver\" {print $2}' /tmp/resolv.bak); do\n"
     "  printf 'nameserver %s\\noptions timeout:1 attempts:1\\n' $s > /etc/resolv.conf\n"
     "  echo \"$s $(getent hosts api.corp.example | awk '{print $1; exit}')\"\n"
     "done > /tmp/ans.txt\ncat /tmp/resolv.bak > /etc/resolv.conf\ncat /tmp/ans.txt\n\n"
     "# 두 대는 같은 주소, 한 대만 다른 주소를 준다 -> 그 한 대가 옛 답 서버\n"
     "BAD=$(awk '{c[$2]++; s[$2] = $1} END {for (a in c) if (c[a] == 1) print s[a]}' /tmp/ans.txt)\n"
     "echo \"옛 답 서버: $BAD\"\n"
     "# tcpdump -ni lo port 53 을 켜고 여러 번 풀어도, 응답 줄의 보낸 쪽(10.53.0.N.53)과 A 값으로 같은 결론을 얻는다\n"
     "grep -v \"^nameserver $BAD\\$\" /etc/resolv.conf > /tmp/resolv.new && cat /tmp/resolv.new > /etc/resolv.conf\n"
     "cat /etc/resolv.conf\nfor i in 1 2 3 4 5 6; do getent hosts api.corp.example; done | sort | uniq -c",
     STALE,
     [chk('옛 답 서버를 목록에서 뺐다', '! grep -Eq "^[[:space:]]*nameserver[[:space:]]+$(sed "s/\\./\\\\./g" /var/tmp/.lab_bad)[[:space:]]*$" /etc/resolv.conf'),
      chk('나머지 두 서버와 rotate 는 그대로다',
          'n=0; for a in 10.53.0.2 10.53.0.3 10.53.0.4; do [ $a = "$(cat /var/tmp/.lab_bad)" ] && continue; grep -Eq "^[[:space:]]*nameserver[[:space:]]+$(echo $a | sed "s/\\./\\\\./g")[[:space:]]*$" /etc/resolv.conf && n=$((n+1)); done; '
          '[ $n = 2 ] && grep -Eq "^[[:space:]]*options([[:space:]].*)?[[:space:]]rotate([[:space:]]|$)" /etc/resolv.conf'),
      chk('여러 번 풀어도 새 주소만 나온다',
          'i=0; while [ $i -lt 12 ]; do [ "$(getent -s dns hosts api.corp.example | awk \'{print $1; exit}\')" = "$(cat /var/tmp/.lab_new)" ] || exit 1; i=$((i+1)); done'),
      chk('DNS 서버 세 대는 그대로 떠 있다', '[ "$(ss -Hlun "sport = :53" | grep -c "10\\.53\\.0\\.[234]:53 ")" = 3 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 접속 주소만 뽑아 중복을 없앤다 (from 다음 칸)
grep -o 'from [0-9.]*' /root/lab/auth.log | sort -u

''' + EX + '''# 주소 하나를 역방향으로 풀어 이름을 얻고, 그 이름을 다시 정방향으로 풀어 처음 주소가 나오는지 본다
getent hosts 10.44.70.25
getent hosts vpn-gw.corp.example

# 나머지 주소도 같은 방법으로 본다. 실패한 주소만 한 줄에 하나씩, 찾은 만큼 적는다 (둘째부터는 >>)
echo 10.44.70.61 > /root/lab/suspect.txt
echo 10.44.70.92 >> /root/lab/suspect.txt

# 실패는 세 가지 모습이다: 역방향에 아무것도 안 나옴, 나온 이름이 정방향으로 안 풀림, 다른 주소로만 풀림. 이름 하나에 주소가 여러 개면 모든 줄을 봐야 한다. sshd 는 UseDNS yes 일 때 이런 확인을 하고, 맞지 않으면 로그에 경고를 남긴다''',
    4: '''# 여러 번 풀면 답이 섞여 나온다
for i in 1 2 3 4 5 6; do getent hosts api.corp.example; done

# DNS 응답을 5초 동안 잡으면서 이름을 푼다. 응답 줄은 '서버주소.53 > ... A 주소' 모양이다
timeout 5 tcpdump -lni lo 'udp src port 53' > /tmp/dns.txt 2>/dev/null &
sleep 1
for i in 1 2 3 4 5 6; do getent hosts api.corp.example; done
wait
cat /tmp/dns.txt
# 답이 모두 같으면 서버 하나가 아직 안 걸린 것이니 tcpdump 줄부터 cat 줄까지 다시 한다

''' + EX + '''# 두 서버는 같은 주소를, 한 서버만 다른 주소를 준다. 그 서버의 줄만 뺀 내용으로 덮어쓴다
grep -v 'nameserver 10.53.0.3' /etc/resolv.conf > /tmp/resolv.new
cat /tmp/resolv.new > /etc/resolv.conf
cat /etc/resolv.conf

# 다시 풀면 이제 한 가지 답만 나온다
for i in 1 2 3 4 5 6; do getent hosts api.corp.example; done''',
})

if __name__ == '__main__':
    preview(b)
