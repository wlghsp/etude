import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1130: 네트워크 단원 83(이름 해석과 주소 배정) 실습 4 — 570·997 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 83 은 실습 23.6%.
# 비교한 세트: 405·396·397(DNS·DHCP·dnsmasq 퀴즈), 570(dig 출력 읽기·hosts 가 DNS 를 덮는다·resolv.conf 의 첫 서버와 ndots "읽기"),
#   997(DHCP 임대·로그 읽기), 804(단원 4: 묵은 hosts 줄·nsswitch [NOTFOUND=return] 고치기·gai.conf 로 localhost 순서), 679(hosts 중복 첫 줄),
#   576(ndots:5 로그에서 NXDOMAIN 세기, 읽기), 683·494(k8s dnsConfig·ndots), 195(docker --hostname 퀴즈에 hostname -f 한 보기).
# 겹치지 않게: 응답 없는 첫 DNS 서버 때문에 느린 해석을 재고 timeout·attempts(또는 순서)로 고치기, search·ndots 를 직접 고쳐
#   짧은 이름과 바깥 이름의 질의 순서를 DNS 서버 기록으로 확인하기, /etc/services 의 포트 이름(첫 줄이 이긴다)을 고쳐 이름으로 접속하는
#   점검 스크립트 살리기, hosts 줄의 첫 이름이 정식 이름이 되는 규칙으로 hostname -f·-i 고치기. 모두 실제 glibc 해석기·getent·nc 로 확인한다.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). dig·python3 없음 → DNS 는 이 컨테이너 안의 작은 perl 응답기(10.53.0.x 를 lo 에 붙임).
#   /etc/hosts·resolv.conf 는 docker 마운트라 sed -i 가 안 되고 cat > 로 덮어쓴다. /etc/services 는 보통 파일. 호스트 이름은 못 바꾼다(SYS_ADMIN 없음).
#   실측(이 클라우드 ln-e): 기본값(timeout 5·attempts 2)에서 첫 서버가 답하지 않으면 getent hosts 가 약 10초(AAAA·A 각 5초),
#   timeout:1 attempts:1 이면 약 2초, 순서를 바꾸면 바로. getent hosts 는 AAAA 를 먼저 묻는다.
# 허점(받아들임): 학습자가 root 라 기대값(/var/tmp/.lab_*)을 읽을 수 있다. 위협 모델(사내 구성원) 안이다.

# 공통: 앞 문제가 남긴 프로세스·주소·설정 파일을 되돌린다. 처음 한 번 원본을 보관한다.
RESET = r"""cd /; umask 022
[ -f /var/tmp/.lab_pids ] && kill $(cat /var/tmp/.lab_pids) 2>/dev/null
rm -f /var/tmp/.lab_* /tmp/before.txt
mkdir -p /usr/local/share/etude-orig
for f in hosts resolv.conf services; do [ -f /usr/local/share/etude-orig/$f ] || cp /etc/$f /usr/local/share/etude-orig/$f; done
for f in hosts resolv.conf services; do cat /usr/local/share/etude-orig/$f > /etc/$f; done
ip addr del 10.53.0.1/32 dev lo 2>/dev/null; ip addr del 10.53.0.2/32 dev lo 2>/dev/null
rm -rf /srv/lab /root/lab; mkdir -p /srv/lab /root/lab
r() { echo $(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % $1 )); }
"""

# 작은 DNS 응답기: 영역 파일(이름 주소)에 있는 이름만 A 레코드로 답하고, 없으면 NXDOMAIN. 받은 질의는 기록 파일에 "이름 종류" 로 남긴다.
DNS_PL = r"""use strict; use IO::Socket::INET;
my ($addr, $zone, $log) = @ARGV; $0 = "dns-$addr";
my %rr; open(my $z, '<', $zone) or die "zone: $!"; while (<$z>) { my ($n, $ip) = split; $rr{lc $n} = $ip if $ip; } close $z;
my $s = IO::Socket::INET->new(LocalAddr => $addr, LocalPort => 53, Proto => 'udp') or die "bind: $!";
my $buf;
while ($s->recv($buf, 512)) {
  my $id = substr($buf, 0, 2); my $p = 12; my @l;
  while (1) { my $n = ord(substr($buf, $p, 1)); last if $n == 0; push @l, substr($buf, $p + 1, $n); $p += $n + 1; }
  my $q = substr($buf, 12, $p + 5 - 12); my $qtype = unpack('n', substr($buf, $p + 1, 2));
  my $name = lc join('.', @l);
  if ($log) { open(my $o, '>>', $log); print $o "$name ", ($qtype == 1 ? 'A' : $qtype == 28 ? 'AAAA' : $qtype), "\n"; close $o; }
  my $ip = $rr{$name}; my $resp;
  if (!defined $ip) { $resp = $id . pack('n', 0x8183) . pack('nnnn', 1, 0, 0, 0) . $q; }
  elsif ($qtype == 1) { $resp = $id . pack('n', 0x8180) . pack('nnnn', 1, 1, 0, 0) . $q . pack('nnnNn', 0xc00c, 1, 1, 30, 4) . pack('C4', split /\./, $ip); }
  else { $resp = $id . pack('n', 0x8180) . pack('nnnn', 1, 0, 0, 0) . $q; }
  $s->send($resp);
}
"""

DNS_UP = r"""ip addr add 10.53.0.2/32 dev lo
cat > /srv/lab/dns.pl <<'EOF'
""" + DNS_PL + r"""EOF
setsid perl /srv/lab/dns.pl 10.53.0.2 /var/tmp/.lab_zone /srv/lab/query.log </dev/null >/dev/null 2>&1 &
echo $! >> /var/tmp/.lab_pids
"""

# ---------- 1 응답 없는 첫 DNS 서버
SLOW = RESET + r"""ip addr add 10.53.0.1/32 dev lo
IP=10.20.$(( $(r 200) + 20 )).$(( $(r 200) + 20 )); echo $IP > /var/tmp/.lab_ip
printf 'git.corp.example %s\nwiki.corp.example 10.20.9.9\n' $IP > /var/tmp/.lab_zone
""" + DNS_UP + r"""setsid perl -MIO::Socket::INET -e '$0 = "dns-10.53.0.1"; my $s = IO::Socket::INET->new(LocalAddr => "10.53.0.1", LocalPort => 53, Proto => "udp") or die; sleep 86400' </dev/null >/dev/null 2>&1 &
echo $! > /var/tmp/.lab_ns1pid; cat /var/tmp/.lab_ns1pid >> /var/tmp/.lab_pids
printf 'nameserver 10.53.0.2\noptions timeout:1 attempts:1\n' > /etc/resolv.conf
i=0; until getent -s dns hosts wiki.corp.example >/dev/null 2>&1 || [ $i -ge 30 ]; do i=$((i+1)); sleep 0.3; done
printf 'nameserver 10.53.0.1\nnameserver 10.53.0.2\n' > /etc/resolv.conf
"""

SLOW_CHK = ('s=$(date +%s%N); out=$(timeout 4 getent hosts git.corp.example); e=$(date +%s%N); '
            '[ $(( (e - s) / 1000000 )) -lt 3000 ] && echo "$out" | grep -q "^$(cat /var/tmp/.lab_ip)[[:space:]]"')

# ---------- 2 search·ndots
SEARCH = RESET + r"""L=10.20.$(( $(r 200) + 20 )).$(( $(r 200) + 20 )); W=10.21.$(( $(r 200) + 20 )).$(( $(r 200) + 20 )); C=10.30.$(( $(r 200) + 20 )).$(( $(r 200) + 20 ))
echo $L > /var/tmp/.lab_ledger; echo $W > /var/tmp/.lab_wiki
printf 'ledger.svc.corp.example %s\nwiki.corp.example %s\ncdn.partner.example.net %s\n' $L $W $C > /var/tmp/.lab_zone
""" + DNS_UP + r"""i=0; until [ -s /srv/lab/query.log ] || [ $i -ge 30 ]; do printf 'nameserver 10.53.0.2\noptions timeout:1 attempts:1\n' > /etc/resolv.conf; getent -s dns hosts wiki.corp.example >/dev/null 2>&1; i=$((i+1)); sleep 0.3; done
: > /srv/lab/query.log
printf '# 파드 템플릿에서 옮겨 온 설정\nnameserver 10.53.0.2\nsearch corp.example\noptions ndots:5 timeout:1 attempts:1\n' > /etc/resolv.conf
"""

# ---------- 3 /etc/services 포트 이름
SVC = RESET + r"""P1=$(( 7000 + $(r 300) )); P2=$(( 7300 + $(r 300) )); P3=$(( 7600 + $(r 300) )); OLD=$(( 6000 + $(r 900) ))
echo $P1 > /var/tmp/.lab_p1; echo $P2 > /var/tmp/.lab_p2
for x in "billing-api $P1" "ledger-api $P2" "report-batch $P3"; do set -- $x
  setsid perl -MIO::Socket::INET -e '$0 = $ARGV[0]; my $s = IO::Socket::INET->new(LocalAddr => "127.0.0.1", LocalPort => $ARGV[1], Listen => 16, ReuseAddr => 1) or die; while (my $c = $s->accept) { close $c }' $1 $2 </dev/null >/dev/null 2>&1 &
  echo $! >> /var/tmp/.lab_pids
done
printf '\n# --- 사내 서비스 ---\nledger-api\t%s/tcp\t\t\t# 장부 API\n' $OLD >> /etc/services
cat > /srv/lab/health.sh <<'EOF'
#!/bin/sh
# 사내 API 점검: 포트 번호 대신 서비스 이름으로 접속해 본다 (/etc/services 에서 번호를 찾는다)
for s in billing-api ledger-api; do
  if nc -z -w1 127.0.0.1 "$s" 2>/dev/null; then echo "$s OK"; else echo "$s FAIL"; fail=1; fi
done
exit ${fail:-0}
EOF
chmod 755 /srv/lab/health.sh; md5sum /srv/lab/health.sh | cut -d' ' -f1 > /var/tmp/.lab_md5
sleep 0.5
"""

# ---------- 4 hosts 의 첫 이름과 hostname -f
FQDN = r"""N=$(( $(r 8) + 1 )); D=dc$N.corp.example; OLDA=10.61.$(( $(r 100) + 10 )).$(( $(r 200) + 20 )); NEWA=10.62.$(( $(r 100) + 10 )).$(( $(r 200) + 20 )); DBA=10.62.$(( $(r 100) + 120 )).$(( $(r 200) + 20 ))
H=$(hostname); echo "$H.$D" > /var/tmp/.lab_fqdn; echo $NEWA > /var/tmp/.lab_newa; echo $DBA > /var/tmp/.lab_dba; echo $D > /var/tmp/.lab_dom
printf '%s\t%s %s.%s\n%s\tdb01.%s db01\n' $OLDA $H $H $D $DBA $D >> /etc/hosts
printf '서버 이전 안내\n- 이 서버의 새 주소: %s (옛 주소 %s 는 반납)\n- 도메인: %s\n- 호스트 이름은 그대로 둔다\n' $NEWA $OLDA $D > /root/lab/notice.txt
"""
FQDN = RESET + FQDN

b = SetBuilder(1130, '이름 해석 손연습: 답 없는 첫 DNS 서버, search 와 ndots, /etc/services 의 포트 이름, hosts 의 첫 이름과 hostname -f',
               '앞 실습에서 읽어 본 resolv.conf·hosts 를 직접 고쳐 실제 해석기가 어떻게 바뀌는지 확인합니다. 답하지 않는 첫 DNS 서버 때문에 느려진 해석을 재고 고치고, search·ndots 로 짧은 이름과 바깥 이름의 질의 순서를 바로잡고, /etc/services 의 포트 이름을 고쳐 이름으로 접속하는 점검을 살리고, hosts 줄의 첫 이름이 정식 이름이 되는 규칙으로 hostname -f 를 고칩니다. DNS 서버는 이 컨테이너 안의 작은 응답기이고 값은 할 때마다 바뀝니다.',
               'linux-net', '네트워크', 83, 0, '🏷️',
               [{"title": "resolv.conf(5)", "url": "https://man7.org/linux/man-pages/man5/resolv.conf.5.html"}, {"title": "services(5)", "url": "https://man7.org/linux/man-pages/man5/services.5.html"},
                {"title": "hosts(5)", "url": "https://man7.org/linux/man-pages/man5/hosts.5.html"}, {"title": "hostname(1)", "url": "https://man7.org/linux/man-pages/man1/hostname.1.html"}], 1130)
b.use_case = 'DNS 서버 하나가 죽어 모든 접속이 몇 초씩 늦거나, 짧은 이름이 안 풀리거나, 포트 이름·호스트 FQDN 이 틀려 점검·설치 스크립트가 멈출 때 써요.'

# 1
b.nt('답하지 않는 첫 DNS 서버 때문에 느린 해석',
     '이 서버의 `/etc/resolv.conf` 에는 DNS 서버가 두 대(`10.53.0.1`, `10.53.0.2`) 적혀 있습니다. 첫 서버 `10.53.0.1` 이 질의를 받고도 답하지 않는 상태라서, 이름 하나 푸는 데 한참 걸립니다.\n'
     '1. 지금 `getent hosts git.corp.example` 이 몇 초 걸리는지 재서 **정수 초**만 `/tmp/before.txt` 에 적으세요.\n'
     '2. 첫 서버는 점검이 끝나면 돌아오니 **목록에서 빼지 말고**(그 서버 프로세스도 건드리지 마세요), 이 이름이 **3초 안에** 풀리게 `/etc/resolv.conf` 를 고치세요.',
     '재는 것은 `time getent hosts git.corp.example` 의 `real` 값입니다. 해석기는 기본으로 한 서버에 5초(`timeout`)를 기다리고, 목록을 2바퀴(`attempts`) 돕니다. `getent hosts` 는 IPv6(AAAA)와 IPv4(A)를 따로 물어 기다림이 두 번 생깁니다. `options` 줄로 기다림을 줄이거나 서버 순서를 바꿀 수 있습니다. 이 파일은 docker 가 마운트한 것이라 `sed -i` 는 안 되고 `cat >`·`>>` 나 편집기로 고칩니다.',
     "s=$(date +%s); getent hosts git.corp.example; e=$(date +%s)\necho $((e - s)) > /tmp/before.txt\ncat /tmp/before.txt\n\n"
     "# 터미널에서는 time getent hosts git.corp.example 의 real 값(약 10초)을 봐도 된다\n"
     "# AAAA 질의가 첫 서버에서 5초 기다리고 둘째 서버로 넘어가고, A 질의도 같은 일을 되풀이해 5초 + 5초가 된다\n"
     "printf 'options timeout:1 attempts:1\\n' >> /etc/resolv.conf\n"
     "cat /etc/resolv.conf\ngetent hosts git.corp.example\n\n"
     "# 이제 한 서버에 1초만 기다려 약 2초에 풀린다. nameserver 두 줄의 순서를 바꿔도 된다(바로 풀린다)\n"
     "# 다만 순서를 바꾸면 10.53.0.2 가 멈췄을 때 같은 일이 생기니, 짧은 timeout 과 같이 쓰는 경우가 많다",
     SLOW,
     [chk('처음 걸린 시간을 적었다', 'v=$(tr -dc 0-9 < /tmp/before.txt 2>/dev/null); [ -n "$v" ] && [ "$v" -ge 9 ] && [ "$v" -le 11 ]'),
      chk('두 DNS 서버가 목록에 그대로 있다',
          'grep -Eq "^[[:space:]]*nameserver[[:space:]]+10\\.53\\.0\\.1[[:space:]]*$" /etc/resolv.conf && grep -Eq "^[[:space:]]*nameserver[[:space:]]+10\\.53\\.0\\.2[[:space:]]*$" /etc/resolv.conf && ss -Hlun "sport = :53" | grep -q "10\\.53\\.0\\.1:53 "'),
      chk('이름이 3초 안에 맞는 주소로 풀린다', SLOW_CHK)])

# 2
b.nt('짧은 이름은 풀리고 바깥 이름은 바로 묻게: search 와 ndots',
     '파드 템플릿에서 옮겨 온 `/etc/resolv.conf` 때문에 두 가지 문제가 있습니다. DNS 서버 `10.53.0.2` 가 받은 질의는 `/srv/lab/query.log` 에 한 줄씩(이름과 종류) 쌓이니 고치기 전후를 비교해 보세요.\n'
     '- 짧은 이름 `ledger`(실제 이름 `ledger.svc.corp.example`)가 풀리지 않습니다. `wiki`(실제 `wiki.corp.example`)는 지금처럼 계속 풀려야 합니다.\n'
     '- 바깥 이름 `cdn.partner.example.net` 을 물으면 회사 도메인을 붙인 엉뚱한 이름부터 묻습니다. 이 이름은 **처음부터 그대로** 묻게 하세요.\n'
     'DNS 서버는 그대로 두고 `/etc/resolv.conf` 만 고칩니다. (채점은 `/etc/hosts` 를 거치지 않고 DNS 로만 해석합니다)',
     '`search` 줄에는 짧은 이름에 차례로 붙여 볼 도메인을 여러 개 적을 수 있습니다. `ndots:N` 은 "이름에 점이 N개보다 적으면 search 도메인부터 붙여 본다" 는 뜻이고, 점이 그 이상이면 이름 그대로 먼저 묻습니다. 바깥 이름의 점 개수를 세어 보세요.',
     ": > /srv/lab/query.log; getent hosts cdn.partner.example.net; cat /srv/lab/query.log\n"
     "# 점 3개 < ndots 5 라서 cdn.partner.example.net.corp.example 부터 묻는다\n\n"
     "printf 'nameserver 10.53.0.2\\nsearch svc.corp.example corp.example\\noptions ndots:1 timeout:1 attempts:1\\n' > /etc/resolv.conf\n"
     "getent hosts ledger; getent hosts wiki\n"
     ": > /srv/lab/query.log; getent hosts cdn.partner.example.net; cat /srv/lab/query.log\n\n"
     "# search 의 순서대로 ledger.svc.corp.example → ledger.corp.example 를 붙여 본다\n"
     "# ndots 1~3 이면 점 3개짜리 바깥 이름은 그대로 먼저 묻는다. 그 이름에 답이 없을 때만 search 를 붙여 본다\n# (이 이름은 IPv6 주소가 없어 AAAA 질의는 search 를 붙인 이름까지 물어본 뒤 끝난다)",
     SEARCH,
     [chk('ledger 가 DNS 로 풀린다', 'getent -s dns hosts ledger 2>/dev/null | grep -q "^$(cat /var/tmp/.lab_ledger)[[:space:]]"'),
      chk('wiki 도 DNS 로 풀린다', 'getent -s dns hosts wiki 2>/dev/null | grep -q "^$(cat /var/tmp/.lab_wiki)[[:space:]]"'),
      chk('바깥 이름은 그대로 먼저 묻는다',
          ': > /srv/lab/query.log; getent -s dns hosts cdn.partner.example.net >/dev/null 2>&1; sleep 0.2; [ "$(head -1 /srv/lab/query.log | cut -d" " -f1)" = cdn.partner.example.net ]')])

# 3
b.nt('포트 이름으로 접속하는 점검 스크립트 살리기',
     '`/srv/lab/health.sh` 는 사내 API 두 개(`billing-api`, `ledger-api`)에 **포트 번호 대신 서비스 이름**으로 접속해 보는 점검 스크립트입니다. 이름은 `/etc/services` 에서 번호로 바뀝니다. 지금 실행하면 둘 다 FAIL 입니다.\n'
     '두 API 는 이 서버에서 실제로 떠 있고 프로세스 이름이 서비스 이름과 같습니다. 각자 듣는 포트를 찾아 `/etc/services` 를 고쳐 `health.sh` 가 둘 다 OK 가 되게 하세요. 스크립트는 고치지 않습니다.',
     '듣고 있는 포트와 프로세스는 `ss -ltnp` 로 봅니다. `/etc/services` 한 줄은 `이름<탭>포트/프로토콜` 모양이고, `getent services 이름/tcp` 로 해석 결과를 확인할 수 있습니다. 같은 이름이 두 줄이면 **위에 있는 줄**이 쓰입니다.',
     "/srv/lab/health.sh; ss -ltnp\ngetent services ledger-api/tcp   # 옛 번호가 나온다\n"
     "P1=$(ss -ltnp | grep '\"billing-api\"' | awk '{print $4}' | cut -d: -f2)\n"
     "P2=$(ss -ltnp | grep '\"ledger-api\"' | awk '{print $4}' | cut -d: -f2)\n"
     "grep -v '^ledger-api[[:space:]]' /etc/services > /tmp/services.new\n"
     "printf 'billing-api\\t%s/tcp\\nledger-api\\t%s/tcp\\n' $P1 $P2 >> /tmp/services.new\n"
     "cat /tmp/services.new > /etc/services\n"
     "getent services billing-api/tcp; getent services ledger-api/tcp\n/srv/lab/health.sh\n\n"
     "# 옛 ledger-api 줄을 두고 새 줄만 아래에 더하면 위의 옛 줄이 이겨 여전히 FAIL 이다\n"
     "# 번호를 이름으로 바꾼 뒤에는 ss -lt(숫자 옵션 -n 없이)에도 127.0.0.1:billing-api 처럼 이름으로 보인다",
     SVC,
     [chk('billing-api 가 맞는 포트로 풀린다', '[ "$(getent services billing-api/tcp | awk \'{print $2}\')" = "$(cat /var/tmp/.lab_p1)/tcp" ]'),
      chk('ledger-api 가 맞는 포트로 풀린다', '[ "$(getent services ledger-api/tcp | awk \'{print $2}\')" = "$(cat /var/tmp/.lab_p2)/tcp" ]'),
      chk('점검 스크립트가 그대로이고 둘 다 OK', '[ "$(md5sum /srv/lab/health.sh | cut -d" " -f1)" = "$(cat /var/tmp/.lab_md5)" ] && /srv/lab/health.sh >/dev/null'),
      chk('표준 서비스 이름은 그대로다', '[ "$(getent services ssh/tcp | awk \'{print $2}\')" = 22/tcp ] && [ "$(getent services https/tcp | awk \'{print $2}\')" = 443/tcp ]')])

# 4
b.nt('hostname -f 가 FQDN 을 내게: hosts 줄의 첫 이름',
     '설치 스크립트가 `hostname -f`(정식 이름, FQDN)와 `hostname -i`(이 서버 주소)를 읽어 설정을 만듭니다. 그런데 지금 `hostname -f` 가 짧은 이름만 내고, `hostname -i` 는 반납한 옛 주소를 냅니다.\n'
     '`/root/lab/notice.txt` 의 이전 안내대로 `/etc/hosts` 를 고쳐 `hostname -f` 가 `호스트이름.도메인`, `hostname -d` 가 도메인, `hostname -i` 가 새 주소를 내게 하세요. 호스트 이름 자체는 바꾸지 않고, 같은 파일의 다른 줄(`localhost`, `db01`)은 그대로 둡니다.',
     '`hostname -f` 는 호스트 이름을 `/etc/hosts` 에서 찾아 **그 줄의 첫 이름**을 정식 이름으로 씁니다. 뒤의 이름들은 별칭입니다. `/etc/hosts` 는 docker 가 마운트한 파일이라 `sed -i` 는 안 되니, 고친 내용을 임시 파일에 만들어 `cat 임시파일 > /etc/hosts` 로 덮어쓰세요.',
     "cat /root/lab/notice.txt; cat /etc/hosts; hostname -f; hostname -i\n"
     "H=$(hostname)\n"
     "A=$(grep '새 주소' /root/lab/notice.txt | sed 's/.*새 주소: *\\([0-9.]*\\).*/\\1/')\n"
     "D=$(grep '도메인' /root/lab/notice.txt | awk '{print $NF}')\n"
     "grep -v \"[[:space:]]$H[[:space:]]\" /etc/hosts | grep -v \"[[:space:]]$H\\$\" > /tmp/hosts.new\n"
     "printf '%s\\t%s.%s %s\\n' \"$A\" \"$H\" \"$D\" \"$H\" >> /tmp/hosts.new\ncat /tmp/hosts.new > /etc/hosts\n"
     "hostname -f; hostname -d; hostname -i\n\n"
     "# 고치기 전 줄은 '옛주소 짧은이름 FQDN' 순서라 짧은 이름이 정식 이름이 됐다. 'FQDN 짧은이름' 순서로 적어야 한다",
     FQDN,
     [chk('hostname -f 가 FQDN 이다', '[ "$(hostname -f 2>/dev/null)" = "$(cat /var/tmp/.lab_fqdn)" ] && [ "$(hostname -d 2>/dev/null)" = "$(cat /var/tmp/.lab_dom)" ]'),
      chk('hostname -i 가 새 주소다', '[ "$(hostname -i 2>/dev/null | xargs)" = "$(cat /var/tmp/.lab_newa)" ]'),
      chk('localhost 와 db01 줄은 그대로다',
          'getent hosts localhost | grep -q "^127\\.0\\.0\\.1[[:space:]]" && [ "$(getent hosts db01.$(cat /var/tmp/.lab_dom) | awk \'{print $1}\')" = "$(cat /var/tmp/.lab_dba)" ] && [ "$(hostname)" = "$(cut -d. -f1 /var/tmp/.lab_fqdn)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''/srv/lab/health.sh

# 두 API 가 실제로 듣는 포트를 본다 (맨 오른쪽 칸이 프로세스 이름)
ss -ltnp

# ledger-api 가 옛 번호로 적혀 있다
grep -n ledger-api /etc/services

''' + EX + '''# ledger-api 의 옛 번호를 ss 에서 본 번호로 바꾼다
sed -i 's/^ledger-api.*/ledger-api 7345\\/tcp/' /etc/services
# billing-api 는 줄이 없으니 파일 끝에 더한다
echo 'billing-api 7120/tcp' >> /etc/services

/srv/lab/health.sh

# 옛 ledger-api 줄을 두고 새 줄만 아래에 더하면 위의 옛 줄이 이겨 여전히 FAIL 이다. 번호를 이름으로 바꾼 뒤에는 ss -lt(숫자 옵션 -n 없이)에도 127.0.0.1:billing-api 처럼 이름으로 보인다''',
    4: '''cat /root/lab/notice.txt
cat /etc/hosts
hostname
hostname -f

# 이 서버 이름이 든 옛 줄을 뺀 나머지를 임시 파일에 담는다. $(hostname) 자리에는 이 서버의 이름이 들어간다
grep -v "$(hostname)" /etc/hosts > /tmp/hosts.new

''' + EX + '''# 새 줄을 '새 주소  정식이름(호스트이름.도메인)  짧은이름' 순서로 더한다. 주소와 도메인은 안내문의 값이다
echo "10.62.45.77 $(hostname).dc3.corp.example $(hostname)" >> /tmp/hosts.new

# 만든 내용으로 덮어쓰고 확인한다
cat /tmp/hosts.new > /etc/hosts
hostname -f; hostname -d; hostname -i

# 고치기 전 줄은 '옛주소 짧은이름 정식이름' 순서라 짧은 이름이 정식 이름이 됐다. 첫 이름이 정식 이름이다''',
})

if __name__ == '__main__':
    preview(b)
