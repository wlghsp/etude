import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1147: 네트워크 단원 47(네트워크 기초) 실습 4 — 단원 47 은 실습 29.7%. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 단원 47 의 826(내 주소·게이트웨이 읽기), 567(서브넷 계산을 파일·셸 산술로, "게이트웨이가 서브넷 밖인 호스트" 를 파일에서 찾기),
#   568(ping·traceroute 읽기), 573(라우팅 표 샘플 읽기·최장 일치·ip route get 127.0.0.1·경로 추가 명령 적기), 590(IPv6), 991(본딩 읽기),
#   퀴즈 845·379·992·995·378. 다른 단원: 843(정적·기본·metric·정책 경로·blackhole 넣기), 844(장애 상황집), 996(veth 만들기·MTU·NO-CARRIER),
#   998(라벨·수명·scope·proto static·unreachable), 1004(tcpdump 로 RST 거부 포트 찾기), 987·617(ping -M do 로 경로 MTU), 1134, 1142(ARP 재시도 횟수·간격), 880(이웃 표).
#   겹치지 않게: 567 이 파일로만 계산한 "접두 길이와 같은 서브넷" 을 실제 장치에 적용한다 — 너무 좁은 접두라 기본 경로가
#   'Nexthop has invalid gateway' 로 거부되는 것, 너무 넓은 접두라 다른 대역 서버를 이웃으로 착각해 게이트웨이 대신 그 서버에게 ARP 를 묻는 것,
#   일부러 게이트웨이 없이 같은 선의 다른 대역으로 보내는 경로(dev 만 있는 경로), 같은 대역이 두 장치에 붙어 선이 빠진 옛 장치가 트래픽을 가져가는 것.
#   채점은 ip route get 과, 실제로 ping 을 보내며 tcpdump 로 "누구에게 ARP 를 묻는가" 를 본다. ping -M do(987·617)·RST 읽기(1004)는 다루지 않는다.
#   grep: 'invalid gateway' 는 843 의 정답 주석 한 줄뿐, 'linkdown' 도 843 주석뿐, 'dev 만 있는 경로'(ip route add 대역 dev 장치)는 0건(2026-12-15).
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth 만 된다(dummy·netns 안 됨). 게이트웨이·서버 주소는 어디에도 붙이지 않아
#   ARP 에 답이 없다(INCOMPLETE/FAILED) — 그래서 연결 성공이 아니라 "어느 장치로, 누구에게 ARP 를 묻는가" 로 채점한다.
#   실측(이 클라우드 ln-e, 2026-12-15): /28 주소에서 .1 로 기본 경로를 넣으면 'Error: Nexthop has invalid gateway.',
#   주소를 지우면 그 주소의 연결 경로와 그 게이트웨이를 쓰던 기본 경로도 함께 사라진다, 짝(veth 반대쪽)이 내려가 linkdown 이 붙은 연결 경로도
#   ignore_routes_with_linkdown=0(이 컨테이너 값)이면 계속 쓰이고 먼저 생긴 경로가 이긴다, ping 하면 tcpdump(-i 짝 장치)에 'who-has 주소 tell 내주소' 가 보인다.
# 기대값은 /var/tmp/.lab_* (학습자가 root 라 읽을 수 있다, 위협 모델 안).

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "
# 앞 문제의 veth·기본 경로·이웃 표·파일을 치우고 시작한다
PRE = ("for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "while ip route del default 2>/dev/null; do :; done; "
       "rm -rf /srv/lab /var/tmp/.lab_*; mkdir -p /srv/lab; ")


def veth(name):
    return f"ip link add {name} type veth peer name {name}p; ip link set {name} up; ip link set {name}p up; "


# ping 을 한 번 보내며 짝 장치에서 ARP 요청을 받아 적는다. $T 가 물어야 할 주소, $P 가 ping 목적지, $D 가 장치
def arp_seen(dev):
    return (f"ip neigh flush dev {dev} 2>/dev/null; f=/tmp/.arpcap.$$; : > $f; "
            f"timeout 3 tcpdump -lni {dev}p -c 1 arp > $f 2>/dev/null & sleep 0.5; ping -c1 -W1 $P >/dev/null 2>&1; wait; "
            "grep -q \"who-has $T tell\" $f; x=$?; rm -f $f; [ $x -eq 0 ]")


b = SetBuilder(1147, '서브넷과 다음 홉 실습: 좁은 접두로 막힌 기본 경로, 넓은 접두로 이웃이 된 남의 대역, 같은 선의 다른 대역, 두 장치에 붙은 같은 대역',
               '주소의 접두 길이와 경로가 "목적지에게 직접 ARP 를 물을지, 게이트웨이에게 맡길지" 를 정합니다. 실제 장치에 주소와 경로를 고쳐 넣고, '
               'ip route get 과 tcpdump 로 리눅스가 누구에게 ARP 를 묻는지 확인합니다.',
               'linux-net', '네트워크', 47, 0, '🧭',
               [{"title": "ip-address(8)", "url": "https://man7.org/linux/man-pages/man8/ip-address.8.html"},
                {"title": "ip-route(8): ip route get", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"},
                {"title": "tcpdump(1)", "url": "https://www.tcpdump.org/manpages/tcpdump.1.html"}], 1147)
b.use_case = '서버 주소를 손으로 넣었더니 기본 경로가 안 들어가거나, 다른 대역 서버만 안 닿거나, 랜카드를 바꾼 뒤 일부 주소로 못 갈 때 접두 길이와 경로부터 확인할 때 써요.'

# 1 너무 좁은 접두: 게이트웨이가 서브넷 밖이라 기본 경로가 거부된다
S1 = (PRE + RND + "n=$((r % 200 + 20)); h=$((r / 200 % 200 + 40)); p=$((27 + r / 40000 % 3)); "
      + veth('lan0') +
      "ip addr add 192.168.$n.$h/$p dev lan0; "
      "printf '사무실 망 설계표\\n대역        192.168.%s.0/24\\n게이트웨이  192.168.%s.1\\n이 서버      192.168.%s.%s (장치 lan0)\\n' $n $n $n $h > /srv/lab/net.txt; "
      "echo \"$n $h\" > /var/tmp/.lab_q1; true")

b.nt('기본 경로가 "invalid gateway" 로 거부된다',
     '새 서버 `lan0` 에 주소를 손으로 넣었습니다. 그런데 설계표(`/srv/lab/net.txt`)의 게이트웨이로 기본 경로를 넣으면 '
     '`Error: Nexthop has invalid gateway.` 가 나고, 같은 사무실의 다른 장비로도 `Network is unreachable` 입니다.\n\n'
     '원인을 찾아 **설계표대로** 고치고, 기본 경로를 넣으세요. 이 서버의 주소(마지막 숫자까지)는 설계표 그대로 써야 합니다.',
     '`ip -br addr show lan0` 의 `/숫자` 가 접두 길이입니다. 그 접두로 이 서버가 속한 서브넷의 범위를 계산해 보면 게이트웨이 `.1` 이 그 안에 드는지 알 수 있습니다. '
     '게이트웨이는 직접 닿는(같은 서브넷) 주소여야 합니다. 접두만 바꾸는 명령은 없으니 주소를 지우고 맞는 접두로 다시 붙입니다. '
     '`/24` 를 옆에 하나 더 붙이면 같은 주소가 둘 남으니 옛 것을 지우세요.',
     "cat /srv/lab/net.txt\nip -br addr show lan0          # 예: 192.168.57.70/28 → 이 서브넷은 .64~.79 라 .1 이 밖이다\n\n"
     "set -- $(cat /var/tmp/.lab_q1)   # 설계표의 세 번째 칸과 이 서버 마지막 숫자 (직접 읽어 넣어도 된다)\n"
     "a=$(ip -o -4 addr show dev lan0 | awk '{print $4}')\n"
     "ip addr del $a dev lan0\nip addr add 192.168.$1.$2/24 dev lan0\n"
     "ip route add default via 192.168.$1.1\n"
     "ip route get 8.8.8.8          # via 192.168.N.1 dev lan0\n"
     "ip route get 192.168.$1.9     # 같은 대역은 via 없이 직접\n\n"
     "# 접두가 /28 이면 같은 서브넷은 16개 주소뿐이라 .1 은 '다른 대역' 이 되고, 다른 대역에 있는 게이트웨이로는 보낼 수 없다",
     S1,
     [chk('lan0 에 설계표 주소가 /24 로 하나만 있다',
          'set -- $(cat /var/tmp/.lab_q1); [ "$(ip -o -4 addr show dev lan0 | awk \'{print $4}\')" = "192.168.$1.$2/24" ]'),
      chk('기본 경로가 설계표 게이트웨이로 lan0 를 탄다',
          'set -- $(cat /var/tmp/.lab_q1); ip route get 203.0.113.$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % 200 + 20 )) 2>/dev/null | grep -q " via 192.168.$1.1 dev lan0 "'),
      chk('같은 사무실 장비(같은 /24)는 게이트웨이 없이 직접 간다',
          'set -- $(cat /var/tmp/.lab_q1); o=$(ip route get 192.168.$1.$(( $2 == 9 ? 10 : 9 )) 2>/dev/null); echo "$o" | grep -q " dev lan0 " && ! echo "$o" | grep -q " via "')])

# 2 너무 넓은 접두: 다른 대역의 DB 를 이웃으로 착각해 DB 에게 직접 ARP 를 묻는다
S2 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 100 + 10)); k=$((m + 1 + r / 20000 % 100)); h=$((r / 3000 % 200 + 20)); d=$((r / 7 % 200 + 20)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$h/16 dev lan0; ip route add default via 10.$n.$m.1; "
      "printf '망 설계표\\n앱 서버 대역  10.%s.%s.0/24 (게이트웨이 10.%s.%s.1)\\n이 서버       10.%s.%s.%s (장치 lan0)\\nDB 대역       10.%s.%s.0/24 (라우터 너머)\\nDB 서버       10.%s.%s.%s\\n' "
      "$n $m $n $m $n $m $h $n $k $n $k $d > /srv/lab/net.txt; "
      "echo \"$n $m $h $k $d\" > /var/tmp/.lab_q2; true")

b.nt('다른 대역의 DB 만 안 닿는다',
     '이 서버(`lan0`)는 바깥과는 잘 통하는데, 라우터 너머 다른 대역에 있는 DB 서버(`/srv/lab/net.txt`)로만 못 갑니다. '
     'DB 로 `ping` 한 뒤 `ip neigh show dev lan0` 을 보면 DB 주소가 `INCOMPLETE`/`FAILED` 로 남습니다. 게이트웨이와 DB 는 멀쩡하다고 합니다.\n\n'
     '원인을 찾아 **설계표대로** 고치세요. 고친 뒤에도 기본 경로는 설계표 게이트웨이여야 하고, 이 서버의 주소(마지막 숫자까지)는 그대로입니다.',
     '`ip route get DB주소` 에 `via` 가 있는지 보세요. 없으면 리눅스는 DB 가 같은 서브넷(이웃)에 있다고 보고 DB 에게 직접 ARP 를 묻습니다. '
     '`tcpdump -ni lan0p arp` 를 켜 두고 ping 하면 `who-has 누구` 를 묻는지 보입니다(`lan0p` 는 `lan0` 의 반대쪽 끝). '
     '주소를 지우면 그 게이트웨이를 쓰던 기본 경로도 함께 사라지니 다시 넣어야 합니다.',
     "cat /srv/lab/net.txt\nip -br addr show lan0          # /16 — DB 대역까지 같은 서브넷으로 본다\n"
     "set -- $(cat /var/tmp/.lab_q2)   # n m h k d (설계표에서 직접 읽어도 된다)\n"
     "ip route get 10.$1.$4.$5         # via 가 없다\n"
     "timeout 3 tcpdump -lni lan0p -c 2 arp & sleep 0.5; ping -c1 -W1 10.$1.$4.$5; wait   # who-has DB주소\n\n"
     "ip addr del 10.$1.$2.$3/16 dev lan0\nip addr add 10.$1.$2.$3/24 dev lan0\n"
     "ip route add default via 10.$1.$2.1     # 주소를 지울 때 함께 사라졌다\n"
     "ip route get 10.$1.$4.$5         # via 10.N.M.1 dev lan0\n"
     "ip neigh flush dev lan0\ntimeout 3 tcpdump -lni lan0p -c 2 arp & sleep 0.5; ping -c1 -W1 10.$1.$4.$5; wait   # 이제 who-has 게이트웨이\n\n"
     "# 다른 서브넷의 목적지는 게이트웨이의 MAC 으로 보낸다. 그래서 ARP 로 묻는 것도 게이트웨이다",
     S2,
     [chk('lan0 에 설계표 주소가 /24 로 하나만 있다',
          'set -- $(cat /var/tmp/.lab_q2); [ "$(ip -o -4 addr show dev lan0 | awk \'{print $4}\')" = "10.$1.$2.$3/24" ]'),
      chk('기본 경로가 설계표 게이트웨이다',
          'set -- $(cat /var/tmp/.lab_q2); [ "$(ip route show default | awk \'{print $3, $5}\')" = "10.$1.$2.1 lan0" ]'),
      chk('DB 로 보내면 게이트웨이에게 ARP 를 묻는다',
          'set -- $(cat /var/tmp/.lab_q2); P=10.$1.$4.$5; T=10.$1.$2.1; ip route get $P 2>/dev/null | grep -q " via $T dev lan0 " && ' + arp_seen('lan0'))])

# 3 같은 선(스위치)에 있는 다른 대역은 게이트웨이 없이 직접
S3 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 60 + 10)); p=$((m + 61 + r / 12000 % 60)); q=$((p + 1)); h=$((r / 5000 % 200 + 20)); x=$((r / 9 % 200 + 20)); "
      + veth('lan0') +
      "ip addr add 10.$n.$m.$h/24 dev lan0; ip route add default via 10.$n.$m.1; "
      "printf '알림\\n프린터 대역 10.%s.%s.0/24 를 우리 스위치로 옮겼다(같은 선). 라우터(10.%s.%s.1)에서는 이 대역을 뺐다.\\n"
      "프린터들은 옛 주소를 그대로 쓰고, 우리 대역으로는 게이트웨이 없이 직접 답하도록 설정되어 있다.\\n"
      "회계 프린터  10.%s.%s.%s\\n파일 서버 대역 10.%s.%s.0/24 는 그대로 라우터 너머다.\\n' $n $p $n $m $n $p $x $n $q > /srv/lab/notice.txt; "
      "echo \"$n $m $h $p $x $q\" > /var/tmp/.lab_q3; true")

b.nt('같은 스위치로 옮겨 온 프린터 대역',
     '네트워크 팀 알림(`/srv/lab/notice.txt`)대로 프린터 대역이 우리 스위치(`lan0` 쪽 같은 선)로 옮겨 왔습니다. '
     '라우터에서는 그 대역 경로를 뺐기 때문에, 지금처럼 게이트웨이로 보내면 프린터에 닿지 않습니다.\n\n'
     '이 서버가 프린터 대역으로는 **게이트웨이를 거치지 않고 `lan0` 으로 직접**(프린터에게 직접 ARP 를 물어) 보내게 하세요. '
     '**`lan0` 에 주소를 더 붙이지 말고**, 기본 경로와 다른 대역(파일 서버 대역 등)으로 가는 길은 그대로 둡니다.',
     '`ip route get 프린터주소` 의 `via` 가 지금은 게이트웨이입니다. 경로에 `via` 없이 장치(`dev`)만 주면 그 대역은 "이 선에 바로 붙어 있다"(scope link)는 뜻이 됩니다. '
     '대역을 `/16` 처럼 넓게 잡으면 파일 서버 대역까지 끌려옵니다. `tcpdump -ni lan0p arp` 로 ping 할 때 누구에게 묻는지 확인하세요.',
     "cat /srv/lab/notice.txt\nset -- $(cat /var/tmp/.lab_q3)   # n m h p x q (알림에서 직접 읽어도 된다)\n"
     "ip route get 10.$1.$4.$5         # 지금은 via 10.N.M.1\n"
     "ip route add 10.$1.$4.0/24 dev lan0\n"
     "ip route get 10.$1.$4.$5         # via 없이 dev lan0\n"
     "ip route get 10.$1.$6.9          # 파일 서버 대역은 여전히 via 게이트웨이\n"
     "timeout 3 tcpdump -lni lan0p -c 1 arp & sleep 0.5; ping -c1 -W1 10.$1.$4.$5; wait   # who-has 프린터주소\n\n"
     "# 주소를 더 붙여도 직접 가지만, 그러면 이 서버가 그 대역의 주소를 하나 차지한다. 경로 한 줄이면 충분하다",
     S3,
     [chk('프린터로는 게이트웨이 없이 lan0 으로 직접 간다',
          'set -- $(cat /var/tmp/.lab_q3); o=$(ip route get 10.$1.$4.$5 2>/dev/null); echo "$o" | grep -q " dev lan0 " && ! echo "$o" | grep -q " via "'),
      chk('프린터로 보내면 프린터에게 직접 ARP 를 묻는다',
          'set -- $(cat /var/tmp/.lab_q3); P=10.$1.$4.$5; T=$P; ' + arp_seen('lan0')),
      chk('기본 경로와 파일 서버 대역은 그대로 게이트웨이로 간다',
          'set -- $(cat /var/tmp/.lab_q3); [ "$(ip route show default | awk \'{print $3, $5}\')" = "10.$1.$2.1 lan0" ] && '
          'ip route get 10.$1.$6.9 2>/dev/null | grep -q " via 10.$1.$2.1 dev lan0 "'),
      chk('lan0 에 주소를 더 붙이지 않았다',
          'set -- $(cat /var/tmp/.lab_q3); [ "$(ip -o -4 addr show dev lan0 | awk \'{print $4}\')" = "10.$1.$2.$3/24" ]')])

# 4 같은 대역이 두 장치에: 선이 빠진 옛 장치(old0)가 먼저 생긴 연결 경로로 트래픽을 가져간다
S4 = (PRE + RND + "n=$((r % 200 + 20)); m=$((r / 200 % 200 + 20)); a=$((r / 40000 % 50 + 2)); h=$((a + 60 + r / 9 % 100)); d=$((h + 1 + r / 11 % 30)); "
      + veth('old0') + veth('new0') +
      "ip addr add 10.$n.$m.$a/24 dev old0; ip addr add 10.$n.$m.$h/24 dev new0; ip link set old0p down; "
      "printf '작업 기록\\n- 랜카드 교체: old0 → new0. old0 의 선은 뽑았다. old0 장치는 다음 주 다른 용도로 다시 쓰니 지우지 않고 켜 둔다.\\n"
      "- new0 주소 10.%s.%s.%s/24 설정 완료.\\n- DB 서버 10.%s.%s.%s 는 new0 쪽 스위치에 있다.\\n' $n $m $h $n $m $d > /srv/lab/worklog.txt; "
      "echo \"$n $m $a $h $d\" > /var/tmp/.lab_q4; true")

b.nt('랜카드를 바꿨더니 같은 대역의 DB 로 못 간다',
     '작업 기록(`/srv/lab/worklog.txt`)대로 랜카드를 `old0` 에서 `new0` 으로 바꾸고 새 주소를 넣었습니다. '
     '그런데 같은 대역에 있는 DB 서버로 가는 패킷이 `new0` 으로 나가지 않습니다.\n\n'
     '원인을 찾아 없애세요. 고친 뒤 DB 로 가는 길은 `new0` 이어야 합니다. **`old0` 장치는 지우거나 끄지 말고**(켜 둔 채로) 두고, `new0` 의 주소도 그대로 둡니다.',
     '`ip route get DB주소` 로 어느 장치로 나가는지 보세요. `ip route` 에 같은 대역 줄이 두 개 있고, 하나에는 `linkdown`(선 없음)이 붙어 있을 겁니다. '
     '선이 빠져도 경로가 남아 있으면 리눅스는 보통 그 경로를 계속 쓰고, 같은 대역 경로가 둘이면 먼저 생긴 쪽이 쓰입니다. '
     '경로는 주소에서 생겼으니 경로만 지우지 말고 원인인 주소를 지우세요(경로만 지우면 장치를 다시 켤 때 돌아옵니다).',
     "cat /srv/lab/worklog.txt\nip route                       # 같은 /24 가 old0(linkdown)·new0 에 둘\n"
     "set -- $(cat /var/tmp/.lab_q4)   # n m a h d (기록에서 직접 읽어도 된다)\n"
     "ip route get 10.$1.$2.$5         # dev old0\n"
     "ip -br addr show old0\n"
     "ip addr del 10.$1.$2.$3/24 dev old0\n"
     "ip route get 10.$1.$2.$5         # dev new0\n\n"
     "# ip link set old0 down 으로도 경로는 사라지지만, 다시 켜면 옛 주소와 경로가 그대로 돌아온다",
     S4,
     [chk('DB 로 가는 길이 new0 이다',
          'set -- $(cat /var/tmp/.lab_q4); ip route get 10.$1.$2.$5 2>/dev/null | grep -q " dev new0 "'),
      chk('old0 에 그 대역 주소가 남아 있지 않다',
          'set -- $(cat /var/tmp/.lab_q4); ip link show old0 >/dev/null 2>&1 && ! ip -o -4 addr show dev old0 | grep -q " 10\\.$1\\.$2\\."'),
      chk('old0 는 지우지 않고 켜 둔 채이고, new0 주소는 그대로다',
          'set -- $(cat /var/tmp/.lab_q4); ip -o link show old0 2>/dev/null | grep -q "[<,]UP[,>]" && '
          '[ "$(ip -o -4 addr show dev new0 | awk \'{print $4}\')" = "10.$1.$2.$4/24" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/net.txt
ip -br addr show lan0

''' + EX + '''# 예를 들어 192.168.57.70/28 이면 이 서브넷은 .64~.79 라서 게이트웨이 .1 이 밖에 있다
# 잘못된 주소를 지우고, 설계표대로 /24 로 다시 붙인다
ip addr del 192.168.57.70/28 dev lan0
ip addr add 192.168.57.70/24 dev lan0

# 이제 게이트웨이가 같은 서브넷 안이라 기본 경로가 들어간다
ip route add default via 192.168.57.1
ip route get 8.8.8.8

# 접두가 /28 이면 같은 서브넷은 16개 주소뿐이라 .1 은 '다른 대역' 이 되고, 다른 대역에 있는 게이트웨이로는 보낼 수 없다''',
    2: '''cat /srv/lab/net.txt
# 접두가 /16 이다. DB 대역까지 같은 서브넷으로 본다
ip -br addr show lan0

''' + EX + '''# DB 로 가는 길에 via 가 없다. 게이트웨이를 거치지 않고 직접 보내려 한다는 뜻이다
ip route get 10.57.88.40

# 넓은 주소를 지우고 설계표대로 /24 로 다시 붙인다
ip addr del 10.57.23.70/16 dev lan0
ip addr add 10.57.23.70/24 dev lan0
# 주소를 지울 때 기본 경로도 함께 사라졌으니 다시 넣는다
ip route add default via 10.57.23.1

# 이제 via 게이트웨이가 나온다
ip route get 10.57.88.40

# 다른 서브넷의 목적지는 게이트웨이의 MAC 으로 보낸다. 그래서 ARP 로 묻는 것도 게이트웨이다''',
    3: '''cat /srv/lab/notice.txt

''' + EX + '''# 지금은 프린터로 갈 때도 via 게이트웨이다
ip route get 10.57.95.40

# via 없이 장치만 적으면 '이 선에 바로 붙어 있는 대역' 이라는 뜻이다
ip route add 10.57.95.0/24 dev lan0

# 프린터는 via 가 없어지고, 파일 서버 대역은 그대로 게이트웨이로 간다
ip route get 10.57.95.40
ip route get 10.57.96.9

# 주소를 더 붙여도 직접 가지만, 그러면 이 서버가 그 대역의 주소를 하나 차지한다. 경로 한 줄이면 충분하다''',
    4: '''cat /srv/lab/worklog.txt

# 같은 대역 줄이 old0(linkdown)과 new0 에 하나씩 있다
ip route
ip -br addr show old0

''' + EX + '''# DB 로 갈 때 선이 빠진 old0 을 쓰고 있다
ip route get 10.57.60.99

# 원인인 old0 의 옛 주소를 지우면 그 경로도 함께 사라진다
ip addr del 10.57.60.12/24 dev old0
ip route get 10.57.60.99

# ip link set old0 down 으로도 경로는 사라지지만, 다시 켜면 옛 주소와 경로가 그대로 돌아온다''',
})

if __name__ == '__main__':
    preview(b)
