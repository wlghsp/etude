import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 575: 연결 장애 상황집(2) 방화벽·NAT·경로. 명세: docs/specs/spec_gap_set575.md
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none = lo 만, veth 쌍 가능, /proc/sys 읽기 전용). 2026-12-17 샘플 출력 읽기를 진짜 명령 실습으로 바꿨다.
# 1~4·6 은 setup 이 실제 상태(lo 주소, perl 서버, iptables 규칙·카운터, nat DNAT 와 conntrack 항목, 틀린 게이트웨이를 가리키는 veth 기본 경로, tcpdump 캡처 파일)를 만들고 학습자는 curl·iptables·conntrack·ip route·tcpdump 로 읽거나 고친다.
# 5 는 원래 방식(R 에서 뽑아 온 sysctl 출력 읽기)으로 둔다: 컨테이너는 sysctl 을 쓸 수 없고 ip_forward 값이 호스트·커널에 따라 1 이라 "전달이 꺼진 라우터" 를 만들 수 없다.
# 6 의 SYN 은 정책 경로로 veth 한쪽 끝에서 다른 끝으로 보낸다. 관찰한 것은 "서버 쪽 인터페이스로 나가지 않는다" 까지다(커널이 어느 단계에서 왜 버리는지는 확인하지 않았다). 정답(인터페이스·출발 포트)은 setup 이 /var/tmp/.lab_answer 에 남기고 체크는 그것을 읽는다.
# 4 는 심화 843 의 "기본 경로 넣기" 와 겹치지 않게 "이미 있는 기본 경로가 틀린 게이트웨이를 가리킴" 을 ip route get 으로 찾아 바로잡는다.
# 심화(840 방화벽 세우기, 841 NAT, 843 경로, 1004 tcpdump 필터)와 겹치지 않게 이 세트는 "읽고 원인 짚기" 중심이다. 주소는 문서용 대역만 쓴다.

R2 = '$(( $(od -An -N1 -tu1 /dev/urandom) % 2 ))'
R3 = '$(( $(od -An -N1 -tu1 /dev/urandom) % 3 ))'
R6 = '$(( $(od -An -N1 -tu1 /dev/urandom) % 6 ))'
def LO(*addrs):
    return 'ip link set lo up; for a in ' + ' '.join(addrs) + '; do ip addr add $a/32 dev lo 2>/dev/null; done; '
def SRV(addr, port):
    """접속하면 한 줄을 보내고 닫는 서버"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"" + addr + "\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"ok\\n\"; close $c}' >/dev/null 2>&1 & ")
def HOLD(addr, port):
    """연결을 받아 쥐고 있는 서버 (ESTABLISHED 를 만들려고)"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"" + addr + "\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){push @k,$c}' >/dev/null 2>&1 & ")

# 1: 8080·8443·9000 중 하나는 정상, 하나는 듣는 프로세스 없음(거부), 하나는 서버가 듣지만 DROP(시간 초과). 배치는 무작위
S1 = (LO('192.0.2.20') + 'case ' + R6 + ' in 0) o=8080 d=8443;; 1) o=8080 d=9000;; 2) o=8443 d=8080;; 3) o=8443 d=9000;; 4) o=9000 d=8080;; *) o=9000 d=8443;; esac; '
      + SRV('192.0.2.20', "'$o'") + SRV('192.0.2.20', "'$d'")
      + 'iptables -A INPUT -d 192.0.2.20 -p tcp --dport $d -j DROP; sleep 0.5')
# 체크가 nc 로 다시 접속해 거부·시간 초과를 가린다
def PORT_IS(kind):
    test = 'echo "$o" | grep -qi refused' if kind == 'refused' else '[ $rc -ne 0 ] && ! echo "$o" | grep -qi refused'
    return ('r=; for p in 8080 8443 9000; do o=$(timeout 4 nc -zv -w 2 192.0.2.20 $p 2>&1); rc=$?; ' + test + ' && r="$r$p"; done; '
            '[ -n "$r" ] && [ "$(tr -d \' \\n\' < /tmp/' + kind + '_port.txt 2>/dev/null)" = "$r" ]')

# 2: INPUT 규칙. 8443 을 막는 진짜 DROP(203.0.113.0/24), 쓰이지 않는 DROP(198.51.100.0/24), ssh 허용의 순서는 무작위. 맨 아래에 8443 허용
S2 = (LO('192.0.2.20', '192.0.2.30', '203.0.113.77', '203.0.113.78') + SRV('192.0.2.20', 8443)
      + "A='-s 203.0.113.0/24 -d 192.0.2.20 -p tcp --dport 8443 -j DROP'; B='-s 198.51.100.0/24 -p tcp --dport 8443 -j DROP'; C='-s 192.0.2.0/24 -p tcp --dport 22 -j ACCEPT'; "
      + 'case ' + R6 + ' in 0) set -- A B C;; 1) set -- A C B;; 2) set -- B A C;; 3) set -- B C A;; 4) set -- C A B;; *) set -- C B A;; esac; '
      + 'iptables -A INPUT -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT; for x; do eval "iptables -A INPUT \\$$x"; done; '
      + 'iptables -A INPUT -p tcp --dport 8443 -j ACCEPT; sleep 0.5; iptables -Z INPUT; '
      + '( timeout 2 nc -z -w 1 -s 203.0.113.77 192.0.2.20 8443 & ); ( timeout 2 nc -z -w 1 -s 203.0.113.78 192.0.2.20 8443 & ); '
      + 'nc -z -w 1 -s 192.0.2.30 192.0.2.20 8443; sleep 1.2')

# 3: nat OUTPUT 의 DNAT 두 개. 8443 → 192.0.2.20:443 은 그 서버의 INPUT DROP 으로 응답이 없다(UNREPLIED). 2222 → 192.0.2.21:22 는 정상.
# 클라이언트 수 2~4 는 무작위. 각 클라이언트는 같은 출발 포트로 짧게(-w 2) 계속 다시 시도한다. conntrack SYN_SENT 항목은 같은 튜플의 재전송으로 남은 시간(120초)이 늘지 않으므로, 만료되면 2초 안에 다음 시도가 새 항목을 만든다
S3 = (LO('203.0.113.10', '192.0.2.20', '192.0.2.21', '203.0.113.88') + HOLD('192.0.2.21', 22)
      + 'iptables -t nat -A OUTPUT -d 203.0.113.10 -p tcp --dport 8443 -j DNAT --to-destination 192.0.2.20:443; '
      + 'iptables -t nat -A OUTPUT -d 203.0.113.10 -p tcp --dport 2222 -j DNAT --to-destination 192.0.2.21:22; '
      + 'iptables -A INPUT -d 192.0.2.20 -p tcp --dport 443 -j DROP; sleep 0.5; '
      + 'n=$((2 + ' + R3 + ')); i=1; while [ $i -le $n ]; do a=203.0.113.10$i; ip addr add $a/32 dev lo; '
      + 'nohup sh -c "while :; do nc -z -w 2 -p 5100$i -s $a 203.0.113.10 8443; sleep 0.2; done" >/dev/null 2>&1 & i=$((i+1)); done; '
      + "nohup sh -c 'sleep 100000 | nc -s 203.0.113.88 203.0.113.10 2222' >/dev/null 2>&1 & echo $n > /var/tmp/.lab_answer; sleep 1")

# 4: veth 로 eth0(192.0.2.50/24). 기본 경로가 이미 있지만 틀린 게이트웨이(같은 대역에서 응답 없는 이웃, 또는 대역 밖 주소를 onlink 로)를 가리킨다. 어느 것인지는 무작위
S4 = ('ip link set lo up; ip link add eth0 type veth peer name eth0p; ip link set eth0 up; ip link set eth0p up; ip addr add 192.0.2.50/24 dev eth0; '
      'case ' + R3 + ' in 0) g=192.0.2.254; ip route add default via $g;; 1) g=192.0.2.10; ip route add default via $g;; *) g=198.51.100.1; ip route add default via $g dev eth0 onlink;; esac; '
      'echo $g > /var/tmp/.lab_answer')

S5 = """cat > /tmp/sysctl.log <<'EOF'
net.ipv4.ip_forward = 0
net.ipv4.conf.all.rp_filter = 1
net.ipv4.tcp_syncookies = 1
EOF
true"""

# 6: veth 두 쌍 eth0·eth1. 클라이언트 쪽이 어느 것인지는 무작위. 클라이언트 쪽 짝(ethNp)에서 192.0.2.20:443 으로 SYN 을 보내고 두 인터페이스를 동시에 캡처한다
S6 = ('ip link set lo up; ip link add eth0 type veth peer name eth0p; ip link add eth1 type veth peer name eth1p; '
      'for d in eth0 eth0p eth1 eth1p; do ip link set $d up; done; '
      'if [ ' + R2 + ' = 0 ]; then c=eth0; s=eth1; else c=eth1; s=eth0; fi; '
      'ip addr add 203.0.113.1/24 dev $c; ip addr add 192.0.2.1/24 dev $s; ip addr add 203.0.113.77/32 dev ${c}p; '
      'ip rule add from 203.0.113.77 table 100; ip route add default dev ${c}p table 100; '
      'ip neigh replace 192.0.2.20 lladdr $(cat /sys/class/net/$c/address) dev ${c}p nud permanent; '
      'rm -f /tmp/cap_eth0.pcap /tmp/cap_eth1.pcap; '
      'for i in 0 1; do nohup tcpdump -i eth$i -U -nn -w /tmp/cap_eth$i.pcap tcp >/dev/null 2>&1 & done; k=0; while [ $k -lt 30 ] && { [ ! -s /tmp/cap_eth0.pcap ] || [ ! -s /tmp/cap_eth1.pcap ]; }; do sleep 0.1; k=$((k+1)); done; sleep 0.2; '
      'p=$((40000 + $(od -An -N2 -tu2 /dev/urandom) % 20000)); echo "$c $p" > /var/tmp/.lab_answer; '
      'timeout 3 nc -z -w 2 -p $p -s 203.0.113.77 192.0.2.20 443; pkill -INT -x tcpdump; '
      'k=0; while [ $k -lt 20 ] && pgrep -x tcpdump >/dev/null; do sleep 0.1; k=$((k+1)); done; true')
ANS6 = 'set -- $(cat /var/tmp/.lab_answer 2>/dev/null); [ -n "$2" ] && '

b = SetBuilder(575, '연결 장애 상황집(2): 방화벽·NAT·경로 — 거부와 시간 초과, 규칙 순서, 응답 없는 DNAT, 틀린 게이트웨이',
               '"접속이 안 된다"는 신고를 받고 방화벽·NAT·경로 중 어디가 원인인지 좁히는 상황집입니다. 실습 서버에 실제로 걸린 방화벽 규칙과 NAT, 연결 추적 표, 경로, 캡처 파일을 curl·iptables·conntrack·ip route·tcpdump 로 직접 확인하고 원인을 한 줄씩 짚어 냅니다. 커널 설정(sysctl)은 바꿀 수 없어 라우터에서 뽑아 온 출력을 읽습니다.',
               'linux-net', '네트워크', 43, 835, '🚧',
               [{"title": "iptables 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "ip-route 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}], 5)

# 1
b.nt('거부와 시간 초과 가려내기', '이 실습 서버의 주소 `192.0.2.20` 의 `8080`·`8443`·`9000` 세 포트 중 일부로 접속이 안 된다는 신고가 왔습니다. 하나는 정상이고, 하나는 곧바로 거부되고, 하나는 응답 없이 시간 초과입니다. `curl` 로 직접 접속해 보고(제한 시간을 짧게) 아래를 저장하세요. (포트 번호만)\n- `/tmp/refused_port.txt` : 즉시 **거부(refused)** 된 포트\n- `/tmp/timeout_port.txt` : **시간 초과**된 포트 (패킷이 중간에서 버려지는 방화벽·경로 문제를 의심하는 쪽)',
     '세 포트에 각각 접속해 보고 오류 번호와 문구를 비교하세요. 제한 시간 옵션이 없으면 시간 초과 쪽은 한참 기다립니다.',
     "for p in 8080 8443 9000; do curl -sS -m 3 -o /dev/null http://192.0.2.20:$p/ 2>&1 | sed \"s/^/$p /\"; done > /tmp/curl.out\ncat /tmp/curl.out\ngrep refused /tmp/curl.out | cut -d' ' -f1 > /tmp/refused_port.txt\ngrep 'timed out' /tmp/curl.out | cut -d' ' -f1 > /tmp/timeout_port.txt\ncat /tmp/refused_port.txt /tmp/timeout_port.txt\n\n# (7) Connection refused: 서버에 닿았지만 그 포트에 듣는 프로세스가 없다(커널이 RST 로 답함). (28) timed out: 아무 응답이 없다. 정상 포트는 둘 중 어느 쪽에도 들지 않는다(이 서버는 HTTP 가 아닌 한 줄을 보내므로 curl 이 다른 오류를 낼 수 있다). 이 서버에서는 iptables -S INPUT 에 시간 초과 포트의 DROP 규칙이 보인다",
     S1, [chk('거부된 포트가 맞다', PORT_IS('refused')), chk('시간 초과 포트가 맞다', PORT_IS('timeout'))])
# 2
b.nt('8443 을 막는 규칙 찾기', '8443 을 직접 듣는 이 서버(`192.0.2.20`)에 `203.0.113.0/24` 대역의 클라이언트가 접속하면 시간 초과가 납니다. 방금 카운터를 0 으로 비운 뒤 몇몇 클라이언트가 접속을 시도했습니다. 이 서버의 `INPUT` 체인 규칙을 **번호와 카운터를 함께** 출력해 보세요. 규칙은 **위에서부터 검사**되고, 걸린 규칙의 `pkts` 가 늘어납니다. 그 접속을 **실제로 막고 있는 규칙의 번호**를 `/tmp/block_rule.txt` 에 저장하세요. (번호만)',
     '`iptables -L` 에 카운터와 줄 번호를 보여 주는 옵션을 더하세요. 8443 을 다루는 규칙이 여럿입니다. 출발지 대역과 카운터를 함께 보세요.',
     "iptables -L INPUT -n -v --line-numbers\niptables -L INPUT -n -v --line-numbers | awk '$4==\"DROP\" && $2!=\"0\" && /dpt:8443/ {print $1}' > /tmp/block_rule.txt\ncat /tmp/block_rule.txt\n\n# 203.0.113.0/24 의 8443 을 버리는 DROP 의 pkts 가 올라가 있다. 맨 아래 8443 ACCEPT 도 카운터가 있지만 다른 대역(192.0.2.30)에서 온 것이다. 198.51.100.0/24 DROP 은 0 이라 이 장애와 무관하다. 허용 규칙을 추가했는데도 안 될 때 위쪽 차단 규칙을 의심한다",
     S2, [chk('저장한 번호가 맞다', "n=$(iptables -L INPUT -n --line-numbers | awk '$2==\"DROP\" && $5==\"203.0.113.0/24\" && /dpt:8443/ {print $1}'); [ -n \"$n\" ] && [ \"$(tr -d ' \\n' < /tmp/block_rule.txt 2>/dev/null)\" = \"$n\" ]")])
# 3
b.nt('응답이 안 오는 DNAT 연결', '이 서버는 바깥 주소 `203.0.113.10` 의 `8443` 을 안쪽 서버 `192.0.2.20:443` 으로, `2222` 를 `192.0.2.21:22` 로 넘기는 포트포워딩(DNAT)을 합니다. 외부 클라이언트(`203.0.113.101`~`203.0.113.109` 중 몇 대)에서 8443 접속이 안 된다는 신고가 있습니다. 연결 추적 표(conntrack)를 직접 보세요. 요청은 변환되어 나갔지만 **응답이 한 번도 돌아오지 않은 연결**에는 `[UNREPLIED]` 가 붙습니다. 이 외부 클라이언트들의 그런 연결이 **몇 개**인지 숫자만 `/tmp/unreplied.txt` 에 저장하세요. (직접 접속해 보며 생긴 연결은 세지 않습니다)',
     '연결 추적 표를 TCP 만 출력해 특정 표시가 들어간 줄을 세면 됩니다. 한 줄에 원래 방향과 응답 방향이 함께 나옵니다.',
     "conntrack -L -p tcp\nconntrack -L -p tcp 2>/dev/null | grep UNREPLIED | grep -c 'src=203\\.0\\.113\\.10[1-9] ' > /tmp/unreplied.txt\ncat /tmp/unreplied.txt\n\n# 8443 줄은 SYN_SENT [UNREPLIED] 이고 응답 방향이 src=192.0.2.20 sport=443 이다. 요청은 안쪽 서버로 번역되어 갔지만 응답이 오지 않았다(여기서는 안쪽 서버의 INPUT DROP, iptables -S INPUT 로 보인다). 응답 경로가 NAT 장비를 거치지 않을 때도 같은 모습이다. 2222 연결은 ESTABLISHED [ASSURED] 로 정상이다",
     S3, [chk('저장한 개수가 맞다', 'n=$(cat /var/tmp/.lab_answer 2>/dev/null); [ "$n" -gt 0 ] && [ "$(tr -d \' \\n\' < /tmp/unreplied.txt 2>/dev/null)" = "$n" ]')])
# 4
b.nt('틀린 게이트웨이 찾아 고치기', '이 서버(`eth0`, `192.0.2.50/24`)에서 `203.0.113.50` 으로 가는 접속이 안 됩니다. 기본 경로는 **이미 있습니다**. `ip route get 203.0.113.50` 으로 이 목적지에 실제로 쓰이는 경로를 확인하고 아래를 하세요.\n- `/tmp/bad_gw.txt` : 지금 그 목적지로 갈 때 쓰이는 **게이트웨이 주소** (주소만, 고치기 전에 저장)\n- 이 대역의 진짜 게이트웨이는 `192.0.2.1` 입니다. 기본 경로가 이 게이트웨이를 가리키게 **실제로 바로잡으세요**. 기본 경로는 하나만 남아야 합니다.',
     '`ip route get` 결과의 `via` 뒤 주소가 `eth0` 대역 안에 있는지, 이웃 표(`ip neigh`)에서 응답하는지 보세요. 같은 목적지의 경로가 이미 있으면 그냥 추가할 수 없습니다.',
     "ip route\nip route get 203.0.113.50      # 203.0.113.50 via <틀린 주소> dev eth0 src 192.0.2.50\nip route get 203.0.113.50 | grep -o 'via [^ ]*' | cut -d' ' -f2 > /tmp/bad_gw.txt\nping -c 1 -W 1 203.0.113.50; ip neigh   # 같은 대역의 틀린 주소면 FAILED/INCOMPLETE\nip route replace default via 192.0.2.1 dev eth0\nip route get 203.0.113.50      # via 192.0.2.1 dev eth0 src 192.0.2.50\n\n# 경로 자체는 있어 'Network is unreachable' 은 나지 않는다. 게이트웨이가 대역 밖이면(onlink 로 억지로 넣은 경우) 오타를, 대역 안인데 이웃이 FAILED 면 없는 장비를 가리키는 것이다. add 는 'File exists' 로 거절되므로 replace 하거나 지우고 넣는다. 실제 서버에서는 netplan·NetworkManager 설정의 게이트웨이도 고쳐야 재부팅 뒤 되살아나지 않는다",
     S4, [chk('저장한 게이트웨이가 맞다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -d \' \\n\' < /tmp/bad_gw.txt 2>/dev/null)" = "$(tr -d \' \\n\' < /var/tmp/.lab_answer)" ]'),
          chk('기본 경로가 하나이고 바른 게이트웨이를 가리킨다', '[ "$(ip route show default | wc -l)" = 1 ] && ip route show default | grep -Eq "via 192\\.0\\.2\\.1( |$)"'),
          chk('목적지로 가는 경로가 그 게이트웨이를 쓴다', 'ip route get 203.0.113.50 2>/dev/null | grep -Eq "via 192\\.0\\.2\\.1 dev eth0"')])
# 5
b.nt('전달이 꺼진 라우터', '서버 R 을 두 대역 사이의 라우터로 쓰는데 통신이 안 됩니다. R 에서 뽑아 온 커널 설정 일부가 `/tmp/sysctl.log` 에 있습니다. (이 실습 서버는 커널 설정을 바꿀 수 없어 R 의 출력을 읽습니다) 라우터로 동작하지 못하게 하는 **설정 이름(키)** 을 `/tmp/key.txt` 에 저장하세요. (키 전체, 값은 제외)',
     '자기 앞이 아닌 패킷을 다른 곳으로 넘겨 주는 기능과 관련된 키를 찾으세요.',
     "cat /tmp/sysctl.log\ngrep 'ip_forward' /tmp/sysctl.log | awk '{print $1}' > /tmp/key.txt\ncat /tmp/key.txt\n\n# ip_forward=0 이면 라우터·NAT 장비로 쓸 수 없다. 켜려면 sysctl -w 또는 /etc/sysctl.d 에 net.ipv4.ip_forward = 1 을 둔다",
     S5, [chk('저장한 값이 맞다', '[ "$(cat /tmp/key.txt)" = net.ipv4.ip_forward ]')])
# 6
b.nt('패킷이 사라진 지점', '이 서버를 라우터로 쓰고 있습니다. 두 인터페이스 `eth0`·`eth1` 중 하나는 클라이언트 쪽, 다른 하나는 서버 쪽입니다. 클라이언트 `203.0.113.77` 이 `192.0.2.20:443` 에 접속하는 동안 두 인터페이스에서 **같은 시간에** 캡처한 파일이 있습니다: `eth0` 은 `/tmp/cap_eth0.pcap`, `eth1` 은 `/tmp/cap_eth1.pcap`. 캡처 파일을 읽어 아래를 저장하세요. 요청이 한쪽에만 보이면 라우터 안에서 사라졌다고 판단할 수 있습니다.\n- `/tmp/seen_on.txt` : 클라이언트의 접속 요청(SYN)이 **보이는 인터페이스** 이름 (이름만)\n- `/tmp/src_port.txt` : 그 요청의 **출발 포트** (숫자만)',
     '`tcpdump` 는 저장된 캡처 파일을 읽는 옵션이 있습니다. 두 파일을 각각 읽어 어느 쪽에 패킷이 있는지 보고, 주소 뒤에 붙은 포트를 읽으세요.',
     "tcpdump -nn -r /tmp/cap_eth0.pcap\ntcpdump -nn -r /tmp/cap_eth1.pcap\nfor i in 0 1; do [ \"$(tcpdump -nn -r /tmp/cap_eth$i.pcap 2>/dev/null | wc -l)\" -gt 0 ] && echo eth$i; done > /tmp/seen_on.txt\ntcpdump -nn -r /tmp/cap_$(cat /tmp/seen_on.txt).pcap 2>/dev/null | head -1 | awk '{print $3}' | awk -F. '{print $NF}' > /tmp/src_port.txt\ncat /tmp/seen_on.txt /tmp/src_port.txt\n\n# 클라이언트 쪽 인터페이스에는 203.0.113.77.<출발 포트> > 192.0.2.20.443 SYN 이 재전송되며 같은 출발 포트로 들어오는데 서버 쪽 캡처에는 아무것도 없다. 이 캡처로 알 수 있는 것은 '라우터 안에서 서버 쪽으로 나가지 않았다' 까지다. 원인 후보는 라우팅 결정(경로 없음)·ip_forward=0·FORWARD 체인 DROP·rp_filter 등이고, 어느 것인지는 경로·규칙·커널 설정을 따로 확인해야 한다. 이렇게 인터페이스별로 캡처하면 사라진 지점을 좁힐 수 있다",
     S6, [chk('저장한 인터페이스가 맞다', ANS6 + '[ "$(tr -d \' \\n\' < /tmp/seen_on.txt 2>/dev/null)" = "$1" ]'),
          chk('저장한 출발 포트가 맞다', ANS6 + '[ "$(tr -d \' \\n\' < /tmp/src_port.txt 2>/dev/null)" = "$2" ]')])
# 7
b.choice('외부에서만 시간 초과', '서버 안에서 `curl localhost:8443` 은 되고 `ss -ltn` 에도 `0.0.0.0:8443` 이 LISTEN 으로 보입니다. 그런데 다른 대역의 클라이언트에서는 IP 주소로 접속해도 시간 초과가 납니다. 다음에 확인할 것으로 가장 알맞은 것은?', '서버 안에서의 결과와 바깥에서의 결과가 다른 이유를 생각해 보세요.',
         ["서버와 중간 장비의 방화벽 규칙과 라우팅 경로를 확인한다", "서비스가 깨졌을 수 있으니 패키지를 지우고 다시 설치해 본다", "서버의 디스크와 메모리 여유, 프로세스 수 한도를 확인한다", "클라이언트의 DNS 서버 설정과 이름 해석 결과를 확인한다"], 0,
         '서버 안에서는 되고 포트도 LISTEN 이면 애플리케이션은 정상입니다. 외부에서만 시간 초과가 나는 것은 패킷이 서버에 닿지 못하거나 응답이 돌아오지 못하는 것이므로 INPUT 규칙·카운터, 중간 방화벽, 경로를 차례로 확인합니다. IP 주소로 접속해도 시간 초과이므로 이름 해석과는 무관합니다.')
# 8
b.choice('UNREPLIED 가 쌓일 때의 의미', 'NAT 장비의 conntrack 에 `[UNREPLIED]` 상태의 연결이 계속 쌓입니다. 이 표시가 뜻하는 것으로 가장 알맞은 것은?', '요청과 응답 중 어느 쪽이 확인되지 않았는지 생각해 보세요.',
         ["요청은 전달됐지만 되돌아오는 응답을 아직 보지 못했다", "요청이 NAT 장비에 도착하지 못해 기록만 남았다", "연결이 정상적으로 맺어져 양쪽이 데이터를 주고받고 있다", "연결이 정상적으로 종료되어 conntrack 에서 정리되고 있다"], 0,
         '`[UNREPLIED]` 는 한 방향(요청)만 본 상태입니다. 목적지가 응답하지 않거나, 응답이 NAT 장비를 거치지 않고 다른 길로 가거나, 중간에서 막힌 경우에 쌓입니다. 정상 연결은 `[ASSURED]` 가 붙고 양방향이 확인됩니다.')
# 9
b.fill('연결 시간 제한 옵션', '접속이 거부되는지 시간 초과인지 가리려면 **연결을 맺는 단계에서 최대 5초만** 기다리게 해야 합니다. 빈칸에 들어갈 curl 옵션을 채우세요.', 'TCP 를 맺는 단계의 제한 시간을 정하는 옵션을 찾아 보세요.',
       'curl -sS --{0} 5 http://192.0.2.20:8443/', ['connect-timeout', 'max-filesize', 'proxy-header', 'connect-to'], [0],
       '`--connect-timeout` 은 TCP 연결을 맺는 단계에 쓰는 최대 시간입니다. `--max-filesize` 는 받을 파일의 최대 크기, `--proxy-header` 는 프록시로 보낼 헤더, `--connect-to` 는 연결할 대상 주소를 바꾸는 옵션입니다. 짧게 제한해 두면 시간 초과를 빨리 확인할 수 있습니다.')
# 10
b.order('접속 불가 점검 순서', '클라이언트에서 서버 포트로 접속이 안 됩니다. 접속하는 쪽에서 확인하는 것에서 시작해 서버 안쪽 확인으로 좁혀 가려 합니다. 올바른 순서로 놓으세요. (`ping` 은 ICMP 가 허용된 환경을 전제하고, 서버 안쪽에서는 서비스가 듣고 있는지를 방화벽보다 먼저 봅니다. 듣고 있지 않으면 방화벽을 볼 이유가 없기 때문입니다.)', '서버에 로그인하지 않고 볼 수 있는 것부터 시작합니다.',
        ['서버에서 `ss -ltn` 으로 그 포트가 LISTEN 인지 확인한다', '클라이언트에서 `ping` 으로 서버까지 도달하는지 확인한다', '서버의 방화벽 규칙과 카운터를 확인한다', '클라이언트에서 `curl` 로 거부인지 시간 초과인지 확인한다'], [1, 3, 0, 2],
        'ICMP 로 서버까지 도달하는지 보고, curl 로 거부인지 시간 초과인지 구분합니다. 서버 안쪽에서는 포트가 LISTEN 인지 먼저 확인하고(듣고 있지 않으면 거부의 원인), 그다음에 방화벽 규칙을 봅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''iptables -L INPUT -n -v --line-numbers

''' + EX + '''# DROP 이고 dpt:8443 인 줄 중 pkts 가 0 이 아닌 줄의 번호(맨 앞 칸)를 적는다
echo 3 > /tmp/block_rule.txt

# 203.0.113.0/24 의 8443 을 버리는 DROP 의 pkts 가 올라가 있다. 맨 아래 8443 ACCEPT 도 카운터가 있지만 다른 대역(192.0.2.30)에서 온 것이다. 198.51.100.0/24 DROP 은 0 이라 이 장애와 무관하다. 허용 규칙을 추가했는데도 안 될 때 위쪽 차단 규칙을 의심한다''',
})

if __name__ == '__main__':
    preview(b)
