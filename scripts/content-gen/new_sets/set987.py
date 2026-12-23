import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 987: 경로 MTU 블랙홀 재현하고 고치기(심화 실습). 네트워크 단원 43(연결이 안 될 때), 844 바로 뒤 (2026-12-03, 책 보강 후보 6,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Kurose·Ross 4.3 IP 단편화, How Linux Works 9장 — 내용은 새로 씀).
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none). lo 에 10.50.0.11~13 을 붙이고, INPUT 의 length 일치(xt_length)로 "중간 경로" 를 흉내 낸다:
#   한 주소로 가는 큰 패킷을 ICMP 없이 버린다(블랙홀). lo 의 TSO·GSO 를 꺼야 INPUT 이 실제 세그먼트 크기를 본다(켜 두면 64KB 덩어리로 보여 고쳐도 안 된다, 실측).
#   새로 쓰는 커널 모듈은 xt_length(배포 후 점검표에 확인 줄). 경로 MTU 는 route 의 mtu·advmss, 또는 TCPMSS 로 고칠 수 있다(정답은 route mtu, 모듈 불필요).
# 비교한 세트: 617(ping -M do 결과 로그로 경로 MTU 계산), 568(-M do 빈칸), 587(링크 MTU 읽기), 845(MTU−40=MSS 퀴즈), 616·760(터널 MTU 계산).
# 새 각도: 실제로 큰 응답만 멈추는 증상을 재현, ping -M do 로 직접 재서 경로 MTU 찾기, 인터페이스 MTU 는 두고 그 목적지만 경로 MTU 낮추기.
# 허점(받아들임): root 인 학습자는 iptables -S 로 "중간 경로" 규칙을 볼 수 있다. 실제 망에서는 못 보니 재서 찾게 안내한다(982 와 같은 방식).

ADDRS = "11 12 13"
STOP = ("pkill -x webd 2>/dev/null; sleep 0.3; iptables -F INPUT; iptables -t mangle -F; ip link set lo mtu 65536; "
        "for a in " + ADDRS + "; do ip addr del 10.50.0.$a/32 dev lo 2>/dev/null; ip addr add 10.50.0.$a/32 dev lo; done; "
        "ethtool -K lo tso off gso off >/dev/null 2>&1; rm -f /tmp/*.txt; true")
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"
WEBD = ("mkdir -p /srv/www; [ -s /srv/www/big ] || head -c 2000000 /dev/zero > /srv/www/big; echo ok > /srv/www/small; "
        "setsid perl -MIO::Socket::INET -e '$0=\"webd\"; $SIG{PIPE}=\"IGNORE\"; my $s=IO::Socket::INET->new(LocalAddr=>\"0.0.0.0\",LocalPort=>8080,Listen=>16,ReuseAddr=>1) or die; "
        "while(my $c=$s->accept){ my $l=<$c>//\"\"; 1 while (<$c>//\"\") =~ /\\S/; my ($p)=$l=~m{^GET /(\\w+)}; my $d=\"\"; "
        "if(defined $p && open my $f,\"<\",\"/srv/www/$p\"){ local $/; $d=<$f> } "
        "print $c \"HTTP/1.0 \".(length $d ? \"200 OK\" : \"404 Not Found\").\"\\r\\nContent-Length: \".length($d).\"\\r\\n\\r\\n\".$d; close $c }' </dev/null >/dev/null 2>&1 & "
        "for i in 1 2 3 4 5 6 7 8 9 10; do ss -Hltn 'sport = :8080' | grep -q . && break; sleep 0.2; done")
# 중간 경로: 무작위 한 주소로 가는 L 바이트 넘는 패킷을 버린다
LAB = (STOP + "; t=$(printf '11\\n12\\n13\\n' | shuf -n1); L=$((1200 + " + RAND(0, 261) + ")); "
       "iptables -A INPUT -d 10.50.0.$t -m length --length $((L + 1)):65535 -j DROP; " + WEBD)
RULE = "r=$(iptables -S INPUT | grep -- '-m length' | grep -- '-j DROP'); t=$(echo \"$r\" | sed -n 's|.*-d 10[.]50[.]0[.]\\([0-9]*\\)/32.*|\\1|p'); L=$(( $(echo \"$r\" | sed -n 's|.*--length \\([0-9]*\\):.*|\\1|p') - 1 ))"
# 중간 경로 규칙이 그대로인지: INPUT 은 정책 줄과 그 규칙 하나뿐이어야 한다(앞에 ACCEPT 를 끼워 넣는 우회를 막음). 그 뒤에 주소(t)와 한계(L)를 읽는다
INTACT = "[ \"$(iptables -S INPUT | wc -l)\" = 2 ] && [ \"$(iptables -S INPUT | grep -c -- '-m length')\" = 1 ] && iptables -S INPUT | grep -qx -- '-P INPUT ACCEPT' && { " + RULE + "; } && [ -n \"$t\" ] && [ \"$L\" -ge 1200 ]"
BIG = lambda host: f"curl -s -m 5 -o /dev/null -w '%{{size_download}}' http://{host}:8080/big"

b = SetBuilder(987, '경로 MTU 블랙홀 재현하고 고치기: 큰 응답만 멈추는 곳 찾기, ping 으로 경로 MTU 재기, 그 목적지만 MTU 낮추기',
               '작은 요청은 되는데 큰 내려받기만 멈추는 장애를 직접 만나 봅니다. 중간 경로가 큰 패킷을 알림(ICMP) 없이 버리는 "경로 MTU 블랙홀" 을 루프백 안에 흉내 냈습니다. 증상이 있는 목적지를 찾고, 단편화를 금지한 ping 으로 통과하는 가장 큰 패킷을 재고, 인터페이스는 그대로 둔 채 그 목적지로 가는 경로의 MTU 만 낮춰 고칩니다.',
               'linux-net', '네트워크', 43, 0, '🕳️',
               [{"title": "ping(8)", "url": "https://man7.org/linux/man-pages/man8/ping.8.html"}, {"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "RFC 4821 (PMTU 블랙홀)", "url": "https://www.rfc-editor.org/rfc/rfc4821"}], 987)
b.advanced = True
b.use_case = 'VPN·터널·클라우드 경계를 지난 뒤 "로그인은 되는데 큰 파일·큰 화면만 멈춘다" 는 신고를 받았을 때 MTU 문제인지 재서 확인하고, 그 경로만 고치는 데 써요.'

b.nt('큰 응답만 멈추는 목적지 찾기',
     '`10.50.0.11`, `10.50.0.12`, `10.50.0.13` 세 주소의 `8080` 포트에 같은 웹 서버가 있습니다. `/small` 은 짧은 응답, `/big` 은 2MB 응답입니다. 셋 중 **`/small` 은 되는데 `/big` 만 멈추는 주소**를 `/tmp/host.txt` 에 적으세요. (`INPUT` 의 규칙은 보이지 않는 중간 경로를 흉내 낸 것이니 고치거나 지우지 마세요.)',
     '`curl` 에 시간 제한(`-m`)을 주고, 받은 바이트 수(`-w \'%{size_download}\'`)를 주소마다 비교해 보세요.',
     "for a in 11 12 13; do echo \"10.50.0.$a small=$(curl -s -m 3 -o /dev/null -w '%{size_download}' http://10.50.0.$a:8080/small) big=$(curl -s -m 3 -o /dev/null -w '%{size_download}' http://10.50.0.$a:8080/big)\"; done\n"
     "for a in 11 12 13; do [ \"$(curl -s -m 3 -o /dev/null -w '%{size_download}' http://10.50.0.$a:8080/big)\" = 2000000 ] || echo 10.50.0.$a; done > /tmp/host.txt\n\n"
     "# 연결(3-way handshake)과 짧은 응답은 작은 패킷이라 지나가고, 데이터를 MSS 크기로 꽉 채운 큰 세그먼트만 버려진다. 그래서 \"접속은 되는데 멈춘다\" 로 보인다",
     LAB,
     [chk('주소를 저장했다', '[ -s /tmp/host.txt ]'),
      chk('큰 응답만 멈추는 주소와 같다', INTACT + ' && [ "$(tr -d "[:space:]" < /tmp/host.txt)" = "10.50.0.$t" ]')])

b.nt('단편화 금지 ping 으로 경로 MTU 재기',
     '문제를 열 때마다 `/big` 만 멈추는 주소가 바뀝니다. 앞 문제의 방법으로 그 주소를 다시 찾고, 그 주소로 **단편화 없이 통과하는 가장 큰 IP 패킷 크기**(머리말 포함, 바이트)를 재서 `/tmp/pmtu.txt` 에 숫자만 적으세요. 중간 경로는 큰 패킷을 알림 없이 버리므로, 응답이 오는지로 판단해야 합니다.',
     '`ping` 에 단편화 금지 옵션을 켜고 데이터 크기(`-s`)를 바꿔 가며 보내 보세요. 응답 대기 시간을 짧게 하고, 크기를 반씩 좁히면 빨리 찾습니다. IP 패킷 크기는 데이터에 IP 20 바이트와 ICMP 8 바이트를 더한 값입니다.',
     "h=$(for a in 11 12 13; do [ \"$(curl -s -m 3 -o /dev/null -w '%{size_download}' http://10.50.0.$a:8080/big)\" = 2000000 ] || echo 10.50.0.$a; done)\n"
     "lo=1000; hi=1472\nwhile [ $lo -lt $hi ]; do m=$(( (lo + hi + 1) / 2 )); if ping -c1 -W1 -M do -s $m $h >/dev/null 2>&1; then lo=$m; else hi=$((m - 1)); fi; done\n"
     "echo \"payload $lo, packet $((lo + 28))\"\necho $((lo + 28)) > /tmp/pmtu.txt\n\n"
     "# tracepath 은 경로의 장비가 보내는 ICMP(Frag needed)로 pmtu 를 알려 주지만, 블랙홀은 그 ICMP 가 없으니 이렇게 직접 재야 한다",
     LAB,
     [chk('값을 저장했다', '[ -s /tmp/pmtu.txt ]'),
      chk('잰 값이 맞다', INTACT + ' && [ "$(tr -d "[:space:]" < /tmp/pmtu.txt)" = "$L" ]')])

b.nt('그 목적지만 경로 MTU 낮추기',
     '이번에도 `/big` 만 멈추는 주소가 새로 정해졌으니 먼저 다시 찾으세요. 그 주소로 가는 큰 내려받기가 되도록 고치세요. 조건: `INPUT` 규칙(중간 경로)은 그대로, **`lo` 인터페이스의 MTU(65536)도 그대로** 둡니다. 다른 두 주소의 큰 내려받기도 계속 되어야 합니다.',
     '리눅스는 경로(route)마다 MTU 를 따로 줄 수 있습니다. 로컬 주소의 경로는 `local` 테이블에 있습니다(`ip route show table local`). 경로 MTU 가 줄면 TCP 가 그에 맞춰 MSS 를 작게 잡습니다.',
     "h=$(for a in 11 12 13; do [ \"$(curl -s -m 3 -o /dev/null -w '%{size_download}' http://10.50.0.$a:8080/big)\" = 2000000 ] || echo 10.50.0.$a; done)\n"
     "lo=1000; hi=1472\nwhile [ $lo -lt $hi ]; do m=$(( (lo + hi + 1) / 2 )); if ping -c1 -W1 -M do -s $m $h >/dev/null 2>&1; then lo=$m; else hi=$((m - 1)); fi; done\n"
     "ip route show table local | grep \"$h\"\nip route replace local $h dev lo table local mtu $((lo + 28))\nip route get $h\n"
     "curl -s -m 5 -o /dev/null -w '%{size_download}\\n' http://$h:8080/big\n\n"
     "# 운영에서는 보통 VPN·터널 장비에서 TCP SYN 의 MSS 를 줄이거나(iptables TCPMSS, clamping), 그 대역으로 가는 route 에 mtu 를 준다. 인터페이스 MTU 를 통째로 내리면 다른 목적지까지 손해를 본다",
     LAB,
     [chk('그 주소로 큰 내려받기가 끝난다', INTACT + ' && [ "$(' + BIG('10.50.0.$t') + ')" = 2000000 ]'),
      chk('다른 주소의 큰 내려받기도 된다', INTACT + ' && for a in 11 12 13; do [ "10.50.0.$a" = "10.50.0.$t" ] && continue; [ "$(' + BIG('10.50.0.$a') + ')" = 2000000 ] || exit 1; done'),
      chk('lo 의 MTU 와 중간 경로 규칙은 그대로다', INTACT + ' && ip link show lo | grep -q "mtu 65536 "')])

b.choice('로그인은 되는데 큰 전송만 멈춘다',
         'VPN 을 새로 연결한 뒤 SSH 로그인과 짧은 웹 응답은 되는데, 큰 파일 내려받기와 긴 화면만 멈춥니다. 가장 그럴듯한 원인은?',
         '작은 것과 큰 것의 차이가 무엇인지, 그리고 보내는 쪽이 "더 작게 보내라" 는 말을 어떻게 듣는지 생각해 보세요.',
         ['작은 MTU 를 알리는 ICMP 가 방화벽에 막혔다', 'DNS 응답이 느려 이름 풀이가 늦어진다', '서버의 열린 파일 한도가 모자라다', '서버의 접속 대기열(backlog)이 가득 찼다'], 0,
         '터널은 머리말만큼 MTU 가 줄어듭니다. DF 비트가 켜진 큰 패킷은 줄어든 구간에서 버려지고, 그 장비가 보내는 ICMP "Fragmentation needed" 를 받아야 보내는 쪽이 크기를 줄입니다. 이 ICMP 를 방화벽이 막으면 큰 패킷만 계속 버려지는 블랙홀이 됩니다. DNS·fd 한도·backlog 는 크기와 상관없이 접속 자체에 영향을 줍니다.')

b.choice('MSS 줄이기(clamping)의 한계',
         'VPN 게이트웨이에서 지나가는 TCP SYN 의 MSS 를 줄이는 규칙(`iptables ... -j TCPMSS`)으로 블랙홀을 피했습니다. 이 방법으로 **해결되지 않는** 것은?',
         'MSS 가 어느 프로토콜의 어떤 패킷에 들어 있는 값인지 떠올려 보세요.',
         ["UDP 로 보내는 큰 패킷(DNS 응답, VPN 안의 UDP 등)", "게이트웨이 뒤에 있는 여러 서버의 TCP 연결이 큰 응답에서 멈추는 문제", "서버마다 들어가 MTU 를 하나하나 낮춰야 하는 번거로움", "새로 맺는 TCP 연결이 경로보다 큰 세그먼트를 보내는 문제"], 0,
         'MSS 는 TCP 연결을 맺을 때 SYN 에 실리는 값이라, 게이트웨이에서 한 번 줄이면 뒤의 모든 서버의 새 TCP 연결이 작은 세그먼트를 씁니다. 하지만 UDP 에는 MSS 가 없어 큰 UDP 패킷은 그대로 버려지거나 조각납니다. 그래서 ICMP "Fragmentation needed" 는 막지 않는 것이 원칙입니다.')

b.order('경로 MTU 찾기(PMTUD) 가 동작하는 순서',
        '보내는 서버가 경로 중간의 더 작은 MTU 를 알아내는 정상 과정을 순서대로 놓으세요.',
        '누가 무엇을 버리고, 누가 누구에게 무엇을 알려 주는지 따라가 보세요.',
        ['보내는 쪽이 그 목적지의 경로 MTU 를 줄여 다시 보낸다', 'MTU 가 작은 구간의 장비가 그 패킷을 버린다', '보내는 쪽이 DF 를 켠 큰 패킷을 보낸다', '그 장비가 다음 구간 MTU 를 담은 ICMP 를 돌려보낸다'], [2, 1, 3, 0],
        '리눅스는 이렇게 알아낸 값을 목적지별로 잠시 기억합니다(`ip route get 주소` 의 `cache ... mtu`). 셋째 단계의 ICMP 가 사라지면 넷째 단계가 일어나지 않아 블랙홀이 됩니다. 그때는 직접 재서 경로 MTU·MSS 를 낮추거나, TCP 가 스스로 작은 크기로 떠보는 MTU 탐색(net.ipv4.tcp_mtu_probing)을 켭니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 먼저 /big 만 멈추는 주소를 찾는다. 이 주소는 문제를 새로 열 때마다 바뀐다
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.11:8080/big
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.12:8080/big
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.13:8080/big

''' + EX + '''# 2000000 이 나오지 않은 주소가 대상이다. 여기서는 10.50.0.12 라고 하자
# -M do 는 쪼개기 금지, -s 는 데이터 크기다. 작은 크기는 응답이 오고 큰 크기는 안 온다
ping -c 1 -W 1 -M do -s 1100 10.50.0.12
ping -c 1 -W 1 -M do -s 1472 10.50.0.12

# 되는 크기와 안 되는 크기의 가운데를 계속 시험해 좁힌다. 열 번 안쪽이면 딱 1 차이까지 좁혀진다
ping -c 1 -W 1 -M do -s 1286 10.50.0.12
ping -c 1 -W 1 -M do -s 1287 10.50.0.12

# 되는 것 중 가장 큰 값에 머리말 28(IP 20 + ICMP 8)을 더해 적는다
echo $((1286 + 28)) > /tmp/pmtu.txt

# tracepath 은 경로의 장비가 보내는 ICMP(Frag needed)로 pmtu 를 알려 주지만, 블랙홀은 그 ICMP 가 없으니 이렇게 직접 재야 한다''',
    3: '''# 먼저 /big 만 멈추는 주소를 찾는다. 이 주소는 문제를 새로 열 때마다 바뀐다
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.11:8080/big
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.12:8080/big
curl -s -m 3 -o /dev/null -w '%{size_download}\\n' http://10.50.0.13:8080/big

''' + EX + '''# 2000000 이 나오지 않은 주소가 대상이다. 여기서는 10.50.0.12 라고 하고, 앞 문제처럼 경로 MTU 도 다시 잰다
# -M do 는 쪼개기 금지, -s 는 데이터 크기다. 작은 크기는 응답이 오고 큰 크기는 안 온다
ping -c 1 -W 1 -M do -s 1100 10.50.0.12
ping -c 1 -W 1 -M do -s 1472 10.50.0.12

# 되는 크기와 안 되는 크기의 가운데를 계속 시험해 좁힌다. 열 번 안쪽이면 딱 1 차이까지 좁혀진다
ping -c 1 -W 1 -M do -s 1286 10.50.0.12
ping -c 1 -W 1 -M do -s 1287 10.50.0.12

# 이 서버 안의 주소로 가는 경로는 local 표에 있다
ip route show table local

# 그 주소의 경로에만 잰 MTU(1286 + 28 = 1314)를 준다
ip route replace local 10.50.0.12 dev lo table local mtu 1314

# 큰 내려받기가 2000000 바이트를 다 받으면 된다
curl -s -m 5 -o /dev/null -w '%{size_download}\\n' http://10.50.0.12:8080/big

# 운영에서는 보통 VPN·터널 장비에서 TCP SYN 의 MSS 를 줄이거나(iptables TCPMSS, clamping), 그 대역으로 가는 route 에 mtu 를 준다. 인터페이스 MTU 를 통째로 내리면 다른 목적지까지 손해를 본다''',
})

if __name__ == '__main__':
    preview(b)
