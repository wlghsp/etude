import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1288: 네트워크 단원 47(네트워크 기초) 실습 5 — 단원 47 은 실습 32.0%. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 단원 47 전부 — 실습 826(내 주소·게이트웨이·ping 세 번·포트·curl), 567(서브넷 계산), 568(ping·traceroute·mtr 출력 읽기: TTL·손실·RTT),
#   573(라우팅 표 샘플·최장 일치·ip route get), 590(IPv6), 991(본딩), 1147(접두 길이·dev 만 있는 경로·같은 대역 두 장치, ARP 로 채점),
#   퀴즈 845·379·992·995·378. 다른 단원: 575(거부와 시간 초과 가려내기 — 샘플 출력), 840·571(REJECT 와 DROP), 804(포트별 실패 모습·::1 바인드),
#   760·517(127.0.0.1 바인드), 515(포트 충돌한 서비스 포트 바꾸기), 1250(SO_REUSEPORT·SO_BINDTODEVICE), 998(라벨·수명·scope 주소),
#   1134(ipproto·dport·uid 규칙으로 출발지 고르기, 정책 라우팅), 843(from 규칙), 996(veth MTU), 987·617(경로 MTU).
# 겹치지 않게: 1 ping 이 실패하는 세 모습(Network is unreachable / Destination Host Unreachable / 말없이 손실)을 실제 ping 으로 가리기
#   (568 은 성공한 ping 의 숫자 읽기, 575 는 TCP 샘플), 2 주 주소·보조 주소와 출발지 주소: 한 목적지에만 /32 경로 + src 로 출발지 바꾸기
#   (1134 는 정책 규칙으로 표를 고름. 여기는 연결된 대역 안의 한 서버, 규칙 없이 경로 한 줄), 3 주 주소를 지우면 보조 주소·경로까지 사라지는
#   함정을 피해 서버 주소 바꿔 달기(promote_secondaries), 4 0.0.0.0 에 열린 포트 때문에 특정 주소로 같은 포트를 못 여는 충돌을
#   주소별로 나눠 풀기(515 는 포트를 바꿈, 760·804 는 루프백·IPv6 한 서비스).
#   grep(new_sets·migrations·02 스냅숏, 2026-12-15): 'Destination Host Unreachable'·'promote_secondaries'·'주 주소'·'icmp-host' 0건.
#   같은 날 1287(단원 69: ARP·소켓·터널)과 겹치지 않게 ARP 이웃 상태·소켓 대기열·TIME_WAIT 는 다루지 않는다.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth 만 된다. /proc/sys 는 읽기 전용(sysctl 못 바꿈). iputils ping 20211215,
#   OpenBSD nc, perl, ss, iptables. 시험 컨테이너(ln-f, 2026-12-15)에서 확인한 것:
#   - 경로가 없는 주소는 ping 이 곧바로 'ping: connect: Network is unreachable' 을 내고 종료 코드 2.
#   - 같은 /24 의 없는 주소는 약 3초 뒤부터 'From 내주소 icmp_seq=N Destination Host Unreachable', 종료 코드 1.
#   - lo 에 붙인 주소로 가는 ICMP 를 INPUT DROP 하면 아무 줄 없이 100% 손실, 종료 코드 1. (같은 주소를 INPUT REJECT·OUTPUT DROP 해도 여기서는
#     메시지 없이 손실이었다 — 그래서 실습은 DROP 만 쓰고 REJECT 메시지는 주장하지 않는다)
#   - lan0 의 promote_secondaries 는 0. 주 주소를 지우면 같은 대역의 보조 주소, 연결 경로, 그 게이트웨이를 쓰던 기본 경로가 모두 사라진다.
#     운영 호스트에서는 새 네트워크 이름공간이 호스트 값을 물려받아 1 일 수 있다(미검증). 3번 풀이(flush 후 순서대로 다시 붙이기)와 채점은 0·1 어느 쪽이든 같다.
#   - ip route get 의 src 는 그 대역의 주 주소. /32 경로에 src 를 주면 그 목적지만 바뀌고, nc 로 연 SYN-SENT 소켓의 출발 주소(ss)도 그 값이다.
#     src 에 이 서버에 없는 주소를 주면 'Error: Invalid prefsrc address.'
#   - 0.0.0.0:P 가 LISTEN 이면 10.x:P 도 127.0.0.1:P 도 bind 가 'Address already in use'(SO_REUSEADDR 를 켜도). 10.x:P 가 먼저면 0.0.0.0:P 가 실패.
#     127.0.0.1:P 와 10.x:P 는 함께 열린다.
# 실제 바깥 서버가 없어 1번의 "응답하는 서버"·"방화벽이 버리는 서버" 는 lo 에 붙인 주소로 흉내 낸다(문제 글에 밝힘). 기대값은 /var/tmp/.lab_* (위협 모델 안).


def b64(s):
    return base64.b64encode(s.encode()).decode()


def put(path, text, mode='644'):
    return f"echo {b64(text)} | base64 -d > {path}; chmod {mode} {path}; "


RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
# 앞 문제의 프로세스·veth·lo 주소·방화벽 규칙·파일을 치우고 시작한다
PRE = ("pkill -f '^perl /srv/lab/' 2>/dev/null; "
       "for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "ip -4 addr flush dev lo scope global; iptables -F INPUT; while ip route del default 2>/dev/null; do :; done; "
       "rm -rf /srv/lab /run/lab /var/tmp/.lab_* /var/log/admin.log /var/log/api.log; mkdir -p /srv/lab /run/lab; ")


def veth(name):
    return f"ip link add {name} type veth peer name {name}p; ip link set {name} up; ip link set {name}p up; "


def first_addr(dev):
    return f"ip -o -4 addr show dev {dev} | awk 'NR==1{{print $4}}'"


b = SetBuilder(1288, '네트워크 기초 실습: ping 이 실패하는 세 모습, 한 서버로만 출발지 주소 바꾸기, 주 주소 바꿔 달기, 같은 포트를 주소별로 나눠 열기',
               '주소와 경로의 기본기를 실제 장치에서 다룹니다. ping 의 실패 메시지로 어디서 막혔는지 가리고, 주소가 여럿인 서버에서 나가는 출발지 주소를 '
               '고르고, 주 주소를 지우면 보조 주소까지 사라지는 함정을 피해 주소를 바꾸고, 0.0.0.0 에 열린 포트와 충돌하는 서비스를 주소별로 나눠 엽니다.',
               'linux-net', '네트워크', 47, 0, '📶',
               [{"title": "ping(8)", "url": "https://man7.org/linux/man-pages/man8/ping.8.html"},
                {"title": "ip-address(8)", "url": "https://man7.org/linux/man-pages/man8/ip-address.8.html"},
                {"title": "ip-route(8): src, ip route get", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"},
                {"title": "ip-sysctl: promote_secondaries", "url": "https://www.kernel.org/doc/html/latest/networking/ip-sysctl.html"},
                {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}], 1288)
b.use_case = 'ping 실패를 "안 된다" 대신 어디서 막혔는지로 보고하거나, 주소가 여럿인 서버의 출발지 주소를 맞추거나, 서버 주소를 바꾸거나, 포트 충돌을 주소별로 풀 때 써요.'

# 1 ping 이 실패하는 세 모습
S1 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 200 + 20)); h=$((r / 40000 % 100 + 10)); k=$((n + 1)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$h/24 dev lan0; "
      "x=$(echo ok nohost noroute timeout | cut -d' ' -f$((r / 7 % 4 + 1))); i=0; : > /var/tmp/.lab_q1; "
      "for c in ok nohost noroute timeout $x; do i=$((i + 1)); j=$(((r / (i * 13)) % 90 + 140 + i)); "
      "case $c in "
      "ok) a=10.$k.$i.$j; ip addr add $a/32 dev lo ;; "
      "timeout) a=10.$k.$i.$j; ip addr add $a/32 dev lo; iptables -A INPUT -d $a -p icmp -j DROP ;; "
      "nohost) a=10.$n.$m.$((h + i * 3)) ;; "
      "noroute) a=172.$((16 + r % 16)).$i.$j ;; esac; "
      "echo \"$a $c\" >> /var/tmp/.lab_q1; done; "
      "cut -d' ' -f1 /var/tmp/.lab_q1 | awk -v s=$r 'BEGIN{srand(s)} {print rand(), $0}' | sort -n | cut -d' ' -f2 > /srv/lab/targets.txt; true")

b.nt('ping 이 실패하는 세 모습',
     '장애 보고서에 "ping 안 됨" 이라고만 적혀 와서, 어디서 막혔는지 알 수가 없습니다. `/srv/lab/targets.txt` 의 주소 다섯 개에 '
     '이 서버에서 직접 `ping` 을 보내 보고, 결과를 아래 네 낱말 중 하나로 판정해 `/srv/lab/report.txt` 에 `주소 판정` 형식으로 한 줄씩 적으세요(순서는 상관없음).\n\n'
     '- `ok` — 응답이 온다\n'
     '- `noroute` — 이 서버에 그 목적지로 가는 경로가 없어 보내지도 못한다\n'
     '- `nohost` — 같은 대역(직접 연결된 선)으로 보냈는데 그 주소의 장비가 없다\n'
     '- `timeout` — 보내기는 했는데 아무 말 없이 답이 오지 않는다(상대나 중간 방화벽이 버리는 경우)\n\n'
     '이 실습 컨테이너는 바깥과 끊겨 있어서, 응답하는 서버와 방화벽이 버리는 서버는 `lo` 에 붙인 주소로 흉내 냈습니다. 판정은 ping 결과로 하세요.',
     '`ping -c 3 -w 5 주소` 처럼 횟수와 전체 제한 시간을 주세요. 메시지를 보세요: `connect: Network is unreachable` 은 이 서버의 경로 표 문제라 곧바로 끝나고(종료 코드 2), '
     '`From 내주소 ... Destination Host Unreachable` 은 같은 선의 상대를 못 찾았다는 뜻입니다(몇 초 걸림). 아무 줄 없이 `100% packet loss` 만 나오면 말없이 버려진 것입니다. '
     '`ip route get 주소` 로 어느 경로를 타는지도 확인할 수 있습니다.',
     "cat /srv/lab/targets.txt\n"
     "for a in $(cat /srv/lab/targets.txt); do ping -c 3 -w 5 $a; echo \"rc=$?\"; done   # 메시지를 직접 보고 판정해도 된다\n\n"
     "# 같은 판정을 한 번에 (주소마다 동시에 보내 시간을 줄인다)\n"
     "for a in $(cat /srv/lab/targets.txt); do\n"
     "  ( o=$(ping -c 3 -w 5 $a 2>&1); rc=$?\n"
     "    if [ $rc -eq 0 ]; then j=ok\n"
     "    elif echo \"$o\" | grep -q 'Network is unreachable'; then j=noroute\n"
     "    elif echo \"$o\" | grep -q 'Destination Host Unreachable'; then j=nohost\n"
     "    else j=timeout; fi\n"
     "    echo \"$a $j\" > /tmp/.ping.$a ) &\n"
     "done; wait\n"
     "cat /tmp/.ping.* > /srv/lab/report.txt; rm -f /tmp/.ping.*\n"
     "cat /srv/lab/report.txt\n\n"
     "# noroute 는 패킷이 이 서버를 떠나지도 않았다(경로 표를 고칠 일). nohost 는 같은 선에서 그 주소의 장비가 답하지 않는다(꺼짐·주소 틀림).\n"
     "# timeout 은 패킷은 나갔지만 답이 없다 — 상대 장비나 중간 방화벽 쪽을 봐야 한다",
     S1,
     [chk('다섯 주소가 모두 한 줄씩 적혀 있다',
          '[ -f /srv/lab/report.txt ] && for a in $(cut -d" " -f1 /var/tmp/.lab_q1); do '
          '[ "$(awk -v a=$a \'$1 == a\' /srv/lab/report.txt | wc -l)" -eq 1 ] || exit 1; done'),
      chk('경로가 없는 주소와 같은 선에 없는 주소를 바르게 가렸다',
          'while read a c; do case $c in noroute|nohost) '
          '[ "$(awk -v a=$a \'$1 == a {print $2}\' /srv/lab/report.txt 2>/dev/null)" = "$c" ] || exit 1 ;; esac; done < /var/tmp/.lab_q1'),
      chk('응답하는 주소와 말없이 버려지는 주소를 바르게 가렸다',
          'while read a c; do case $c in ok|timeout) '
          '[ "$(awk -v a=$a \'$1 == a {print $2}\' /srv/lab/report.txt 2>/dev/null)" = "$c" ] || exit 1 ;; esac; done < /var/tmp/.lab_q1')])

# 2 한 서버로만 출발지 주소 바꾸기
S2 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 200 + 20)); a=$((r / 40000 % 40 + 10)); b=$((a + 50 + r / 3 % 40)); d=$((b + 10 + r / 11 % 50)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$a/24 dev lan0; ip addr add 10.$n.$m.$b/24 dev lan0; ip route add default via 10.$n.$m.1; "
      "printf '이 서버 lan0 주소\\n  10.%s.%s.%s  업무용(다른 서버들의 방화벽에 이 주소로 등록됨)\\n  10.%s.%s.%s  DB 접속용(새로 받음)\\n"
      "DB 서버 10.%s.%s.%s:5432 — 방화벽이 10.%s.%s.%s 에서 오는 접속만 받는다\\n' $n $m $a $n $m $b $n $m $d $n $m $b > /srv/lab/notice.txt; "
      "echo \"$n $m $a $b $d\" > /var/tmp/.lab_q2; true")

b.nt('한 서버로만 출발지 주소 바꾸기',
     '이 서버의 `lan0` 에는 주소가 두 개 있습니다(`/srv/lab/notice.txt`). DB 서버는 방화벽에서 **DB 접속용 주소**에서 오는 접속만 받는데, '
     '이 서버가 DB 로 접속하면 업무용 주소로 나가서 막힙니다.\n\n'
     '**DB 서버로 갈 때만** 출발지가 DB 접속용 주소가 되게 하세요. 다른 서버들은 업무용 주소로 등록되어 있으니, '
     '같은 대역의 다른 서버와 바깥(기본 경로)으로는 지금처럼 업무용 주소로 나가야 합니다. 두 주소와 기본 경로는 그대로 둡니다.',
     '`ip route get DB주소` 의 `src` 가 커널이 고른 출발지입니다. 같은 대역 주소가 여럿이면 보통 `ip addr` 에 먼저 나오는 주 주소(primary)가 쓰이고, '
     '뒤의 것은 `secondary` 로 표시됩니다. 경로에는 `src 주소` 를 줄 수 있고, 목적지 하나만 고르려면 그 주소 `/32` 경로를 따로 넣으면 됩니다(가장 긴 접두가 이깁니다). '
     '대역 전체 경로의 src 를 바꾸면 다른 서버로도 바뀝니다.',
     "cat /srv/lab/notice.txt\nip addr show lan0                # 두 번째 주소에 secondary\n"
     "set -- $(cat /var/tmp/.lab_q2)   # n m a b d (안내문에서 직접 읽어도 된다)\n"
     "ip route get 10.$1.$2.$5         # src 가 업무용 주소\n"
     "ip route add 10.$1.$2.$5/32 dev lan0 src 10.$1.$2.$4\n"
     "ip route get 10.$1.$2.$5         # src 10.N.M.(DB 접속용)\n"
     "ip route get 10.$1.$2.200        # 다른 서버는 그대로 업무용\n"
     "nc -w 2 10.$1.$2.$5 5432 & sleep 0.5; ss -tn state syn-sent   # 실제 연결 시도의 출발 주소도 확인\n\n"
     "# 대역 경로(10.N.M.0/24)를 src 로 바꾸면 같은 대역의 모든 서버로 출발지가 바뀌어 다른 서버들의 방화벽에 막힌다",
     S2,
     [chk('DB 로 가는 경로의 출발지가 DB 접속용 주소다',
          'set -- $(cat /var/tmp/.lab_q2); ip route get 10.$1.$2.$5 2>/dev/null | grep -q " dev lan0 src 10\\.$1\\.$2\\.$4 "'),
      chk('실제로 DB 에 연결을 걸면 DB 접속용 주소에서 나간다',
          'set -- $(cat /var/tmp/.lab_q2); p=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 20000 + 20000 )); '
          '( nc -w 4 10.$1.$2.$5 $p </dev/null >/dev/null 2>&1 & ); i=0; s=; '
          'while [ $i -lt 15 ] && [ -z "$s" ]; do sleep 0.2; i=$((i+1)); s=$(ss -tnH state syn-sent dst 10.$1.$2.$5 "dport = :$p" | awk \'{split($3, x, ":"); print x[1]}\' | sort -u); done; '
          '[ "$s" = "10.$1.$2.$4" ]'),
      chk('다른 서버와 바깥으로는 업무용 주소로 나가고, 두 주소와 기본 경로가 그대로다',
          'set -- $(cat /var/tmp/.lab_q2); o=$(( $5 == 200 ? 201 : 200 )); '
          'ip route get 10.$1.$2.$o 2>/dev/null | grep -q " dev lan0 src 10\\.$1\\.$2\\.$3 " && '
          'ip route get 198.51.100.$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 200 + 20 )) 2>/dev/null | grep -q " via 10\\.$1\\.$2\\.1 dev lan0 src 10\\.$1\\.$2\\.$3 " && '
          '[ "$(ip -o -4 addr show dev lan0 | awk \'{print $4}\' | tr "\\n" " ")" = "10.$1.$2.$3/24 10.$1.$2.$4/24 " ]')])

# 3 주 주소 바꿔 달기: 주 주소를 지우면 보조 주소·경로까지 사라진다
S3 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 200 + 20)); a=$((r / 40000 % 40 + 10)); v=$((a + 50 + r / 3 % 40)); c=$((v + 10 + r / 11 % 50)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$a/24 dev lan0; ip addr add 10.$n.$m.$v/24 dev lan0; ip route add default via 10.$n.$m.1; "
      "printf '작업 지시\\n- 이 서버 주소를 10.%s.%s.%s 에서 10.%s.%s.%s 로 바꾼다(옛 주소는 반납).\\n"
      "- 서비스 VIP 10.%s.%s.%s 는 계속 이 서버에 붙어 있어야 한다.\\n"
      "- 바꾼 뒤 이 서버가 먼저 보내는 패킷(같은 대역·바깥 모두)의 출발지는 새 주소여야 한다.\\n- 기본 게이트웨이 10.%s.%s.1 은 그대로.\\n' "
      "$n $m $a $n $m $c $n $m $v $n $m > /srv/lab/order.txt; "
      "echo \"$n $m $a $v $c\" > /var/tmp/.lab_q3; true")

b.nt('주 주소 바꿔 달기',
     '작업 지시(`/srv/lab/order.txt`)대로 이 서버(`lan0`)의 주소를 새 주소로 바꾸세요. 같은 대역에 서비스 VIP 가 보조 주소로 붙어 있습니다.\n\n'
     '끝났을 때: 옛 주소는 없고, 새 주소와 VIP 가 `lan0` 에 있으며, 이 서버가 같은 대역의 다른 장비와 바깥으로 보내는 패킷의 출발지가 새 주소이고, '
     '기본 경로가 지시서의 게이트웨이여야 합니다.\n\n'
     '새 주소를 먼저 붙이고 옛 주소를 지우는 "당연한 순서" 로 해 본 뒤 `ip addr`·`ip route` 를 다시 확인해 보세요.',
     '같은 대역에서 처음 붙인 주소가 주 주소(primary)이고, 나중 것은 `secondary` 입니다. 주 주소를 지우면 '
     '`/proc/sys/net/ipv4/conf/lan0/promote_secondaries` 가 0 일 때는 같은 대역의 보조 주소가 모두 함께 지워지고(연결 경로와 기본 경로도 사라짐), '
     '1 일 때는 커널 문서(ip-sysctl)에 따르면 보조 주소 하나가 주 주소로 올라갑니다. 값을 먼저 확인하세요(이 컨테이너에서는 바꿀 수 없습니다). '
     '출발지는 `ip route get 주소` 의 `src` 로 확인합니다.',
     "cat /srv/lab/order.txt\ncat /proc/sys/net/ipv4/conf/lan0/promote_secondaries   # 0 이면 주 주소와 함께 보조 주소도 지워진다\n"
     "ip addr show lan0\n"
     "set -- $(cat /var/tmp/.lab_q3)   # n m a(옛) v(VIP) c(새) — 지시서에서 직접 읽어도 된다\n\n"
     "# 주 주소가 새 주소가 되도록 순서를 정해 다시 붙인다 (VIP 가 잠깐 빠지므로 실제로는 점검 시간에 한다)\n"
     "ip addr flush dev lan0\n"
     "ip addr add 10.$1.$2.$5/24 dev lan0     # 먼저 붙인 것이 주 주소\n"
     "ip addr add 10.$1.$2.$4/24 dev lan0     # VIP 는 secondary\n"
     "ip route replace default via 10.$1.$2.1   # 주소와 함께 사라진 기본 경로\n"
     "ip addr show lan0\nip route get 10.$1.$2.250        # src 새 주소\nip route get 8.8.8.8\n\n"
     "# 새 주소를 붙이고 옛 주소를 지우면: promote_secondaries=0 에서는 새 주소·VIP·기본 경로가 한꺼번에 사라지고,\n"
     "# 1 이면(커널 문서 기준) 보조 주소 하나가 주 주소로 올라가 출발지가 새 주소가 아닐 수 있다",
     S3,
     [chk('옛 주소는 없고 새 주소와 VIP 가 lan0 에 있다',
          'set -- $(cat /var/tmp/.lab_q3); l=$(ip -o -4 addr show dev lan0 | awk \'{print $4}\'); '
          '! echo "$l" | grep -qx "10\\.$1\\.$2\\.$3/24" && echo "$l" | grep -qx "10\\.$1\\.$2\\.$5/24" && echo "$l" | grep -qx "10\\.$1\\.$2\\.$4/24"'),
      chk('같은 대역의 다른 장비로 나가는 출발지가 새 주소다',
          'set -- $(cat /var/tmp/.lab_q3); ip route get 10.$1.$2.$(( $(od -An -N1 -tu1 /dev/urandom | tr -d " ") % 2 + 250 )) 2>/dev/null | grep -q " dev lan0 src 10\\.$1\\.$2\\.$5 "'),
      chk('기본 경로가 지시서 게이트웨이이고 바깥으로도 새 주소에서 나간다',
          'set -- $(cat /var/tmp/.lab_q3); [ "$(ip route show default | awk \'{print $3, $5}\')" = "10.$1.$2.1 lan0" ] && '
          'ip route get 203.0.113.$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 200 + 20 )) 2>/dev/null | grep -q " via 10\\.$1\\.$2\\.1 dev lan0 src 10\\.$1\\.$2\\.$5 "')])

# 4 같은 포트를 주소별로 나눠 열기
BANNER = '''#!/usr/bin/perl
# banner: TCP 연결마다 이름 한 줄을 보내고 닫는 작은 서버
# 사용법: banner.pl 설정파일      설정 (키 = 값)
#   name = 서비스 이름 (접속하면 이 이름을 한 줄 보낸다)
#   addr = 기다릴 주소 (0.0.0.0 이면 이 서버의 모든 주소)
#   port = 기다릴 TCP 포트
use strict; use Socket qw(:all);
my $CONF = $ARGV[0] or die "usage: banner.pl conf\\n";
my %c; open my $f, '<', $CONF or die "conf: $!\\n";
while (<$f>) { s/#.*//; $c{$1} = $2 if /^\\s*(\\w+)\\s*=\\s*(\\S+)/ }
close $f;
my $ip = inet_aton($c{addr}) or die "bad addr $c{addr}\\n";
socket(my $s, PF_INET, SOCK_STREAM, 0) or die "socket: $!\\n";
setsockopt($s, SOL_SOCKET, SO_REUSEADDR, pack('i', 1));
bind($s, pack_sockaddr_in($c{port}, $ip)) or die "$c{name}: bind $c{addr}:$c{port}: $!\\n";
listen($s, 16) or die "listen: $!\\n";
$| = 1; print "$c{name}: listening on $c{addr}:$c{port}\\n";
while (accept(my $cl, $s)) { syswrite($cl, "$c{name}\\n"); close $cl }
'''

SVC = '''#!/bin/sh
# 사용법: svc.sh start|stop|restart 이름   (설정 /srv/lab/이름.conf, 로그 /var/log/이름.log)
N=$2; C=/srv/lab/$N.conf; P=/run/lab/$N.pid; L=/var/log/$N.log
[ -n "$N" ] && [ -f "$C" ] || { echo "usage: $0 start|stop|restart 이름 (설정 /srv/lab/이름.conf)"; exit 2; }
stop() { [ -f $P ] && kill $(cat $P) 2>/dev/null; rm -f $P; sleep 0.3; }
start() { perl /srv/lab/banner.pl $C >>$L 2>&1 </dev/null & echo $! > $P; sleep 0.5; tail -n 1 $L; }
case "$1" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  *) echo "usage: $0 start|stop|restart 이름"; exit 2 ;;
esac
'''

S4 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 200 + 20)); a=$((r / 40000 % 200 + 20)); p=$((8000 + r / 7 % 900)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$a/24 dev lan0; "
      + put('/srv/lab/banner.pl', BANNER, '755') + put('/srv/lab/svc.sh', SVC, '755') +
      "printf '# 관리 화면 — 운영자가 이 서버 안에서 curl 로만 쓴다\\nname = admin-console\\naddr = 0.0.0.0\\nport = %s\\n' $p > /srv/lab/admin.conf; "
      "printf '# 새 API — 다른 서버들이 lan0 주소로 접속한다\\nname = api-server\\naddr = 10.%s.%s.%s\\nport = %s\\n' $n $m $a $p > /srv/lab/api.conf; "
      "sh /srv/lab/svc.sh start admin >/dev/null; sh /srv/lab/svc.sh start api >/dev/null; "
      "echo \"$n $m $a $p\" > /var/tmp/.lab_q4; true")

b.nt('같은 포트를 주소별로 나눠 열기',
     '이 서버에서 관리 화면(`admin`)이 포트 하나를 쓰고 있는데, 새 API(`api`)를 **같은 포트 번호**로 `lan0` 주소에 띄우려니 '
     '`Address already in use` 로 뜨지 않습니다(`/var/log/api.log`). 서비스는 `sh /srv/lab/svc.sh start|stop|restart 이름` 으로 다루고, '
     '설정은 `/srv/lab/이름.conf` 입니다.\n\n'
     '관리 화면은 운영자가 이 서버 안에서만 쓰니 `127.0.0.1` 로만 열고, API 는 `lan0` 주소로 열어 **둘 다 같은 포트에서** 돌게 하세요. '
     '포트 번호와 API 설정은 바꾸지 않습니다.',
     '`ss -ltn` 으로 그 포트를 어느 주소가 쥐고 있는지 보세요. `0.0.0.0:포트` 는 "이 서버의 모든 IPv4 주소의 그 포트" 라서, 그 뒤에는 '
     '`lan0` 주소든 `127.0.0.1` 이든 같은 포트를 따로 열 수 없습니다. 주소가 서로 다르면 같은 포트를 따로따로 열 수 있습니다. '
     '확인은 `nc -w 2 주소 포트` 로 접속하면 서비스 이름 한 줄이 옵니다.',
     "cat /var/log/api.log            # bind 10.N.M.A:P: Address already in use\n"
     "ss -ltn                         # 0.0.0.0:P 를 admin 이 쥐고 있다\n"
     "sed -i 's/^addr = 0.0.0.0$/addr = 127.0.0.1/' /srv/lab/admin.conf\n"
     "sh /srv/lab/svc.sh restart admin\nsh /srv/lab/svc.sh start api\n"
     "ss -ltn                         # 127.0.0.1:P 와 10.N.M.A:P 두 줄\n"
     "set -- $(cat /var/tmp/.lab_q4)   # n m a p (설정에서 직접 읽어도 된다)\n"
     "nc -w 2 127.0.0.1 $4 </dev/null       # admin-console\n"
     "nc -w 2 10.$1.$2.$3 $4 </dev/null     # api-server\n\n"
     "# 순서도 중요하다: api 를 먼저 띄워 두면 이번에는 0.0.0.0 으로 다시 띄운 admin 이 Address already in use 로 실패한다",
     S4,
     [chk('127.0.0.1 로 접속하면 관리 화면이 답한다',
          'set -- $(cat /var/tmp/.lab_q4); [ "$(nc -w 2 127.0.0.1 $4 </dev/null 2>/dev/null | head -n 1)" = "admin-console" ]'),
      chk('lan0 주소로 접속하면 API 가 답한다',
          'set -- $(cat /var/tmp/.lab_q4); [ "$(nc -w 2 10.$1.$2.$3 $4 </dev/null 2>/dev/null | head -n 1)" = "api-server" ]'),
      chk('그 포트를 모든 주소(0.0.0.0)로 쥔 소켓이 없고, 포트·API 설정이 그대로다',
          'set -- $(cat /var/tmp/.lab_q4); ! ss -ltnH "sport = :$4" | awk \'{print $4}\' | grep -Eq "^(0\\.0\\.0\\.0|\\*):" && '
          'grep -qx "port = $4" /srv/lab/admin.conf && grep -qx "addr = 10.$1.$2.$3" /srv/lab/api.conf && grep -qx "port = $4" /srv/lab/api.conf')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/targets.txt

''' + EX + '''# 주소마다 ping 을 보내 메시지를 본다. 다섯 주소를 하나씩 한다
ping -c 3 -w 5 10.57.60.40

# 응답이 오면 ok, 'Network is unreachable' 이면 noroute, 'Destination Host Unreachable' 이면 nohost
# 아무 말 없이 100% packet loss 만 나오면 timeout 이다. 주소마다 한 줄씩 적는다
# 아래는 두 줄만 보인 것이다. 나머지 세 주소도 같은 방법으로 적어 모두 다섯 줄이 되게 한다
echo '10.57.60.40 nohost' >> /srv/lab/report.txt
echo '172.20.5.9 noroute' >> /srv/lab/report.txt

cat /srv/lab/report.txt

# noroute 는 패킷이 이 서버를 떠나지도 않았다(경로 표를 고칠 일). nohost 는 같은 선에서 그 주소의 장비가 답하지 않는다(꺼짐·주소 틀림). timeout 은 패킷은 나갔지만 답이 없다. 상대 장비나 중간 방화벽 쪽을 봐야 한다''',
    2: '''cat /srv/lab/notice.txt
ip addr show lan0

''' + EX + '''# 지금은 DB 로 갈 때 src 가 업무용 주소다
ip route get 10.57.60.140

# DB 주소 하나(/32)로 가는 경로에만 src 로 DB 접속용 주소를 준다
ip route add 10.57.60.140/32 dev lan0 src 10.57.60.85

# DB 는 바뀌고, 다른 서버는 그대로인지 본다
ip route get 10.57.60.140
ip route get 10.57.60.200

# 대역 경로(/24)의 src 를 바꾸면 같은 대역의 모든 서버로 출발지가 바뀌어 다른 서버들의 방화벽에 막힌다''',
    3: '''cat /srv/lab/order.txt
ip addr show lan0

# 0 이면 주 주소를 지울 때 보조 주소(VIP)까지 함께 지워진다
cat /proc/sys/net/ipv4/conf/lan0/promote_secondaries

''' + EX + '''# 모두 비우고, 주 주소가 될 새 주소를 먼저 붙인 다음 VIP 를 붙인다 (VIP 가 잠깐 빠지므로 실제로는 점검 시간에 한다)
ip addr flush dev lan0
ip addr add 10.57.60.41/24 dev lan0
ip addr add 10.57.60.100/24 dev lan0

# 주소와 함께 사라진 기본 경로를 지시서의 게이트웨이로 다시 넣는다
ip route add default via 10.57.60.1

# VIP 에 secondary 가 붙고, src 가 새 주소면 된다
ip addr show lan0
ip route get 8.8.8.8

# 새 주소를 붙이고 옛 주소를 지우는 순서로 하면: promote_secondaries=0 에서는 새 주소·VIP·기본 경로가 한꺼번에 사라지고, 1 이면(커널 문서 기준) 보조 주소 하나가 주 주소로 올라가 출발지가 새 주소가 아닐 수 있다''',
    4: '''cat /var/log/api.log

# 0.0.0.0 으로 연 관리 화면이 모든 주소의 그 포트를 쥐고 있다
ss -ltnp

# 관리 화면의 addr 를 127.0.0.1 로 바꾼다
cat /srv/lab/admin.conf
sed -i 's/^addr = .*/addr = 127.0.0.1/' /srv/lab/admin.conf
sh /srv/lab/svc.sh restart admin
sh /srv/lab/svc.sh start api

# 같은 포트가 127.0.0.1 과 lan0 주소에 하나씩, 두 줄로 보인다
ss -ltn

# 순서도 중요하다: api 를 먼저 띄워 두면 이번에는 0.0.0.0 으로 다시 띄운 admin 이 Address already in use 로 실패한다''',
})

if __name__ == '__main__':
    preview(b)
