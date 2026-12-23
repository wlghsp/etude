import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1423: 네트워크 단원 69(소켓·ARP·브리지·터널) 쉬운 실습 — 이웃 표와 링크 계층 주소. 실습 5개(퀴즈 없음). 퀴즈 468(arp(7)) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 빈틈 채우기(/tmp/fill/brief.md, 코디네이터 배정 1423·1424).
# 비교한 세트: 단원 69 전부 — 760(바인드 주소·재시작·죽은 유닉스 소켓·대기열·/proc/net/tcp·같은 MAC 다른 IP·fdb 이동·GRE key, 샘플 읽기),
#   880(UDP 포트·고정 이웃 add·바뀐 MAC replace·FAILED 이웃 "찾기"), 983(유닉스 소켓 권한), 1142(IP_FREEBIND·keepalive·UDP 수신 버퍼·ip ntable ARP 재시도),
#   1250(SO_REUSEPORT·UDP ECONNREFUSED·SO_BINDTODEVICE·abstract 소켓), 1287(멀티캐스트 가입·TCP_USER_TIMEOUT·같은 IP 두 MAC·ip neigh proxy), 616, 퀴즈 466~472.
#   단원 밖: 1147(게이트웨이 대신 상대에게 ARP 를 묻는 접두 길이·linkdown 옛 장치), 996(veth 만들기·MTU·NO-CARRIER·이름 바꾸기·promisc), 998, 991(MAC 플래핑 읽기).
#   겹치지 않게 고른 것: 880:5 는 FAILED 를 "찾기"만 했다 → 여기서는 상태로 거른 flush(FAILED 만 지우고 배운 항목·고정 항목은 남기기).
#   880:3·4 의 고정 항목 add·replace 와 달리 "이웃 항목은 장치마다 따로" 라는 점(엉뚱한 장치에 넣은 고정 항목).
#   새 각도: 복제 VM 의 MAC 충돌을 찾아 장치 MAC 바꾸기(ip link set address), ARP 가 꺼진 장치(NOARP) 찾아 켜기, 컨테이너의 eth0@ifN 으로 호스트 쪽 veth 찾기.
#   grep(new_sets): 'arp off'·'nud failed' flush·'link set .* address'·'iflink' 0건(2026-12-22). 'NOARP' 는 760 의 샘플 한 줄뿐.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth 만 쓴다(브리지·GRE 등 다른 모듈은 운영 호스트에 있는지 몰라 쓰지 않는다).
#   이 컨테이너(로컬 도커, 2026-12-22)에서 확인한 것:
#   - 아무 nud 없이 `ip neigh flush dev 장치` 는 STALE·REACHABLE·FAILED 를 지우고 PERMANENT 만 남겼다. `nud failed` 를 주면 FAILED 만 지웠다.
#   - 응답 없는 주소로 ping -W1 하면 약 3초 뒤 FAILED 가 되고, 그 뒤로도 남아 있었다(이 커널·이 호스트의 이웃 수 기준).
#   - 켜져 있는 veth 의 MAC 을 `ip link set dev X address 02:..` 로 바로 바꿀 수 있었다. 멀티캐스트 MAC(첫 바이트 홀수)은 'Cannot assign requested address'.
#   - `ip link set X arp off` 뒤 ping 하면 짝 장치의 tcpdump -e 에 ARP 요청 없이 목적지 MAC 이 자기 MAC 인 IP 패킷이 보였고, 이웃 표에는 아무것도 없었다.
#   - 이웃 항목은 장치와 함께 저장된다. mgmt0 에 넣은 10.60.0.x 고정 항목은 lan0 으로 나가는 패킷에 쓰이지 않았다(lan0p 에 who-has, lan0 쪽 FAILED).
#   - 기본 네트워크 컨테이너 안에서는 `ip -br link` 가 `eth0@if164` 처럼 짝의 번호를 보이고, `cat /sys/class/net/eth0/iflink` 도 164 였다.
# 기대값은 /var/tmp/.lab_* (학습자가 root 라 읽을 수 있다, 위협 모델 안).

# 앞 문제의 장치·이웃 표·파일을 치우고 시작한다
PRE = ("for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "ip link set lo up; rm -rf /srv/lab /var/tmp/.lab_* /tmp/*.txt; mkdir -p /srv/lab; umask 022; "
       "mk() { od -An -N5 -tx1 /dev/urandom | awk '{printf \"02:%s:%s:%s:%s:%s\\n\",$1,$2,$3,$4,$5}'; }; "
       "rn() { od -An -N2 -tu2 /dev/urandom | tr -d ' '; }; ")


def veth(name, peer=None):
    peer = peer or name + 'p'
    return f"ip link add {name} type veth peer name {peer}; ip link set {name} up; ip link set {peer} up; "


b = SetBuilder(1423, '이웃 표와 링크 주소 손보기: 실패 항목만 비우기, 겹친 MAC, 꺼진 ARP, 엉뚱한 장치의 고정 항목, 컨테이너 veth 짝',
               'ARP 이웃 표와 장치의 MAC 을 직접 손봅니다. 응답 없던 이웃만 골라 지우고, 복제한 VM 의 MAC 충돌을 고치고, '
               '실수로 ARP 를 끈 장치를 찾아 켜고, 다른 장치에 들어간 고정 항목을 바로잡고, 컨테이너의 eth0@ifN 으로 호스트 쪽 veth 를 찾습니다.',
               'linux-net', '네트워크', 69, 150, '📮',
               [{"title": "ip-neighbour(8)", "url": "https://man7.org/linux/man-pages/man8/ip-neighbour.8.html"},
                {"title": "ip-link(8)", "url": "https://man7.org/linux/man-pages/man8/ip-link.8.html"},
                {"title": "arp(7)", "url": "https://man7.org/linux/man-pages/man7/arp.7.html"},
                {"title": "veth(4)", "url": "https://man7.org/linux/man-pages/man4/veth.4.html"}], 1423)
b.use_case = '장애 뒤 이웃 표를 정리하거나, VM 을 복제한 뒤 MAC 이 겹쳐 통신이 오락가락하거나, 스크립트 실수로 ARP 가 꺼졌거나, 컨테이너가 어느 veth 로 붙었는지 찾을 때 써요.'

# 1 FAILED 만 지우기
# 배운 항목(STALE)이 운영 호스트의 이웃 GC 로 사라지지 않게 lan0 의 gc_stale 을 늘린다(추가 보완). extern_learn 은 쓰지 않는다:
#   iproute2 5.15 의 flush 는 extern_learn 항목에 nud 필터를 적용하지 않아 `flush nud failed` 가 그 항목까지 지웠다(이 컨테이너에서 확인).
FAILSET = (PRE + veth('lan0') + "ip addr add 10.60.0.1/24 dev lan0; ip ntable change name arp_cache dev lan0 gc_stale 3600000 2>/dev/null; "
           "g=$(( $(rn) % 5 + 250 )); m=$(mk); ip neigh add 10.60.0.$g lladdr $m dev lan0 nud permanent; echo \"10.60.0.$g $m\" >> /var/tmp/.lab_keep; "
           "s=$(( $(rn) % 20 + 10 )); m=$(mk); ip neigh add 10.60.0.$s lladdr $m dev lan0 nud stale; echo \"10.60.0.$s $m\" >> /var/tmp/.lab_keep; "
           "s=$(( $(rn) % 20 + 40 )); m=$(mk); ip neigh add 10.60.0.$s lladdr $m dev lan0 nud stale; echo \"10.60.0.$s $m\" >> /var/tmp/.lab_keep; "
           "k=$(( $(rn) % 3 + 3 )); i=0; while [ $i -lt $k ]; do a=$(( 100 + i * 25 + $(rn) % 20 )); ping -c1 -W1 10.60.0.$a >/dev/null 2>&1 & i=$((i+1)); done; "
           "for i in $(seq 1 24); do [ \"$(ip neigh show dev lan0 nud failed | grep -c .)\" -ge $k ] && break; sleep 0.5; done")
b.nt('응답 없던 이웃만 비우기',
     '스위치 장애가 지나간 뒤 `lan0` 의 이웃 표에 ARP 를 물었는데 답이 없던 항목(`FAILED`)이 여럿 남았습니다. '
     '**`FAILED` 항목만** 지우세요. 게이트웨이의 고정 항목(`PERMANENT`)과 ARP 로 이미 배워 둔 항목(`STALE`)은 그대로 남아야 합니다. '
     '배운 항목까지 지우면 그 상대와 다시 통신할 때 ARP 부터 새로 물어야 합니다.',
     '`ip neigh flush` 는 장치(`dev`)와 상태(`nud`)로 지울 항목을 거를 수 있습니다. 상태를 주지 않으면 어떤 항목까지 지워지는지 `man ip-neighbour` 의 flush 부분을 먼저 보세요.',
     "ip neigh show dev lan0\nip neigh flush dev lan0 nud failed\nip neigh show dev lan0\n\n"
     "# nud 없이 ip neigh flush dev lan0 만 하면 FAILED 와 함께 STALE·REACHABLE 같은 배운 항목도 지워지고 PERMANENT 만 남는다. "
     "ip neigh del 주소 dev lan0 으로 하나씩 지워도 된다",
     FAILSET,
     [chk('FAILED 항목이 남지 않았다', '[ -s /var/tmp/.lab_keep ] && [ -z "$(ip neigh show dev lan0 nud failed)" ]'),
      chk('고정 항목과 배운 항목이 그대로다', 'n=0; c=0; while read a m; do c=$((c+1)); ip neigh show $a dev lan0 | grep -qi "lladdr $m" || n=1; done < /var/tmp/.lab_keep; [ $n = 0 ] && [ $c = 3 ]'),
      chk('고정 항목은 여전히 고정이다', 'read a m < /var/tmp/.lab_keep; ip neigh show $a dev lan0 | grep -q PERMANENT')])

# 2 복제 VM 의 MAC 충돌
VMS = [('web01', '2024-05-02'), ('db01', '2025-01-14'), ('log01', '2025-09-30'), ('app02', '2026-12-21')]
INV = ("printf '%s\\n' '# VM 목록 (이 실습에서는 VM 의 랜카드를 이 서버의 장치로 흉내 낸다. 장치 이름 = VM 이름, 짝은 이름-sw)' "
       "'VM      만든 날' " + ' '.join(f"'{n:<7} {d}'" for n, d in VMS) + " > /srv/lab/vms.txt; ")
MACSET = (PRE + ''.join(veth(n, n + '-sw') for n, _ in VMS) + INV +
          "i=$(( $(rn) % 4 )); j=$(( (i + 1 + $(rn) % 3) % 4 )); [ $i -gt $j ] && { t=$i; i=$j; j=$t; }; "
          "set -- " + ' '.join(n for n, _ in VMS) + "; k=0; for n in \"$@\"; do eval v$k=$n; k=$((k+1)); done; "
          "eval o=\\$v$i; eval c=\\$v$j; m=$(mk); "
          "for n in \"$@\"; do if [ $n = $o ] || [ $n = $c ]; then ip link set dev $n address $m; else ip link set dev $n address $(mk); fi; done; "
          "echo \"$o $c $m\" > /var/tmp/.lab_dup; "
          "for n in \"$@\"; do [ $n = $o ] || [ $n = $c ] || echo \"$n $(cat /sys/class/net/$n/address)\"; done > /var/tmp/.lab_other")
MAC_OF = "cat /sys/class/net/$1/address"
b.nt('복제한 VM 의 MAC 충돌 고치기',
     '어떤 VM 을 복제해 새 VM 을 만들면서 랜카드 MAC 까지 그대로 복사되어, 같은 스위치에 **MAC 이 같은 장치 둘**이 생겼습니다. '
     '스위치가 그 MAC 의 포트를 이리저리 옮겨 배우면서 두 VM 모두 통신이 오락가락합니다. VM 목록은 `/srv/lab/vms.txt` 에 있습니다.\n\n'
     'MAC 이 겹치는 두 장치를 찾아, 그중 **나중에 만든 VM(복제본)** 의 MAC 을 다른 어느 장치와도 겹치지 않는 새 유니캐스트 MAC 으로 바꾸세요. '
     '원본 VM 과 나머지 장치의 MAC 은 그대로 둡니다.',
     '`ip -br link` 셋째 칸이 장치의 MAC 입니다. MAC 은 `ip link set dev 장치 address 새MAC` 으로 바꿉니다. '
     '직접 지어 쓰는 MAC 은 첫 바이트를 `02` 처럼 두면(로컬 관리 주소) 제조사가 나눠 준 주소와 겹치지 않습니다.',
     "ip -br link | sort -k3\ncat /srv/lab/vms.txt\n# 겹친 MAC 과, 그 MAC 을 쓰는 장치 중 만든 날이 늦은 쪽(vms.txt 아래쪽)을 고른다\n"
     "dup=$(for n in $(awk 'NR>2 {print $1}' /srv/lab/vms.txt); do cat /sys/class/net/$n/address; done | sort | uniq -d)\n"
     "clone=$(for n in $(awk 'NR>2 {print $1}' /srv/lab/vms.txt); do [ \"$(cat /sys/class/net/$n/address)\" = \"$dup\" ] && echo $n; done | tail -1)\n"
     "ip link set dev $clone address 02:00:00:aa:bb:01\nip -br link\n\n"
     "# 첫 바이트가 홀수인 MAC(멀티캐스트)은 장치 주소로 쓸 수 없어 Cannot assign requested address 가 난다. "
     "실제 VM 이라면 복제본 VM 의 설정(가상 랜카드 MAC)도 함께 바꿔야 다시 켤 때 되돌아가지 않는다",
     MACSET,
     [chk('원본 VM 의 MAC 은 그대로다', 'read o c m < /var/tmp/.lab_dup; [ "$(cat /sys/class/net/$o/address)" = "$m" ]'),
      chk('복제본의 MAC 이 바뀌었고 어느 장치와도 겹치지 않는다',
          'read o c m < /var/tmp/.lab_dup; x=$(cat /sys/class/net/$c/address); [ -n "$x" ] && [ "$x" != "$m" ] && '
          '[ "$(cat /sys/class/net/*/address | grep -cx "$x")" = 1 ]'),
      chk('나머지 장치의 MAC 은 그대로다', 'n=0; c=0; while read d a; do c=$((c+1)); [ "$(cat /sys/class/net/$d/address)" = "$a" ] || n=1; done < /var/tmp/.lab_other; [ $n = 0 ] && [ $c = 2 ]')])

# 3 ARP 가 꺼진 장치
NOTE3 = ("printf '%s\\n' '[작업 기록] 장치 설정 스크립트를 새 판으로 돌렸다.' "
         "'- vip0 은 서비스 주소만 붙여 두는 장치라 원래부터 ARP 를 꺼 두고 쓴다(이건 의도한 것).' "
         "'- 그런데 돌린 뒤로 서비스망(svc0)이나 백업망(bk0) 중 한쪽 상대와 통신이 안 된다는 연락이 왔다.' "
         "'- svc0 쪽 상대 10.61.0.20, bk0 쪽 상대 10.62.0.20' > /srv/lab/worklog.txt; ")
ARPSET = (PRE + veth('svc0') + veth('bk0') + veth('vip0') +
          "ip addr add 10.61.0.1/24 dev svc0; ip addr add 10.62.0.1/24 dev bk0; ip addr add 10.63.0.10/32 dev vip0; ip link set vip0 arp off; "
          "if [ $(( $(rn) % 2 )) = 0 ]; then w=svc0; o=bk0; else w=bk0; o=svc0; fi; ip link set $w arp off; echo \"$w $o\" > /var/tmp/.lab_arp; " + NOTE3)
NOARP = 'ip -o link show dev "$1" | grep -q "[<,]NOARP[,>]"'
b.nt('실수로 ARP 를 끈 장치 찾아 켜기',
     '`/srv/lab/worklog.txt` 의 작업 뒤로 서비스망과 백업망 가운데 한쪽 상대와 통신이 되지 않습니다. '
     '스크립트가 `vip0` 말고 다른 장치의 ARP 까지 꺼 버린 것으로 보입니다. 이 실습에서는 상대가 실제로 없어 `ping` 은 고친 뒤에도 실패합니다. 장치 플래그로 확인하세요.\n\n'
     '**ARP 가 잘못 꺼진 장치**를 찾아 다시 켜세요. `vip0` 은 ARP 가 꺼진 채로 둬야 하고, 장치의 주소와 켜짐 상태는 바꾸지 않습니다.',
     '`ip -br link` 나 `ip link show` 의 꺾쇠(`<...>`) 안 플래그를 보세요. ARP 를 쓰지 않는 장치에는 따로 표시가 붙습니다. '
     '켜고 끄는 것은 `ip link set dev 장치 arp on|off` 입니다.',
     "ip -br link\ncat /srv/lab/worklog.txt\n# vip0 말고 NOARP 가 붙은 장치를 골라 ARP 를 켠다\n"
     "w=$(ip -o link | grep NOARP | awk -F': ' '{print $2}' | cut -d@ -f1 | grep -vx vip0)\nip link set dev $w arp on\nip -br link\n\n"
     "# ARP 가 꺼진 장치로 ping 하면 짝 장치(bk0p)의 tcpdump -e 에 ARP 요청이 없고, 목적지 MAC 이 자기 MAC 인 IP 패킷만 보인다. "
     "켠 뒤에는 who-has 요청이 먼저 나간다",
     ARPSET,
     [chk('잘못 꺼진 장치의 ARP 가 켜졌다', 'read w o < /var/tmp/.lab_arp; set -- $w; ! { ' + NOARP + '; }'),
      chk('vip0 은 여전히 ARP 가 꺼져 있다', '[ -s /var/tmp/.lab_arp ] && set -- vip0 && ' + NOARP),
      chk('다른 장치는 ARP 가 켜져 있고 세 장치 모두 켜져 있다',
          'read w o < /var/tmp/.lab_arp; set -- $o; ! { ' + NOARP + '; } && for d in svc0 bk0 vip0; do ip -o link show dev $d | grep -q "[<,]UP[,>]" || exit 1; done')])

# 4 엉뚱한 장치에 넣은 고정 항목
NOTE4 = ("printf '%s\\n' '[작업 기록] 게이트웨이 MAC 을 고정했다(ARP 위조 대비). 게이트웨이:' \"  주소 10.60.0.$g  MAC $m\" "
         "'실행한 명령은 아래와 같다.' \"  ip neigh add 10.60.0.$g lladdr $m dev mgmt0 nud permanent\" "
         "'그런데 게이트웨이로 ping 하면 여전히 ARP 를 묻다가 실패한다.' > /srv/lab/worklog.txt; ")
DEVSET = (PRE + veth('lan0') + veth('mgmt0') + "ip addr add 10.60.0.1/24 dev lan0; ip addr add 10.70.0.1/24 dev mgmt0; "
          "g=$(( $(rn) % 5 + 250 )); m=$(mk); ip neigh add 10.60.0.$g lladdr $m dev mgmt0 nud permanent; echo \"10.60.0.$g $m\" > /var/tmp/.lab_gw; " + NOTE4 +
          "ping -c1 -W1 10.60.0.$g >/dev/null 2>&1; for i in $(seq 1 12); do ip neigh show 10.60.0.$g dev lan0 | grep -q FAILED && break; sleep 0.5; done")
b.nt('다른 장치에 들어간 게이트웨이 고정 항목 바로잡기',
     '게이트웨이 MAC 을 고정 항목으로 넣었다는데도(`/srv/lab/worklog.txt`) 게이트웨이로 `ping` 하면 여전히 ARP 를 묻다가 실패합니다. '
     '이웃 항목은 IP 주소만이 아니라 **장치**와 함께 저장됩니다.\n\n'
     '게이트웨이로 가는 패킷이 실제로 나가는 장치에 작업 기록의 MAC 으로 **고정 항목**이 있게 하고, 엉뚱한 장치에 들어간 항목은 지우세요.',
     '`ip route get 게이트웨이주소` 로 어느 장치로 나가는지 보고, `ip neigh show 게이트웨이주소` 로 항목이 어느 장치에 있는지 비교하세요. '
     '이미 FAILED 항목이 있는 장치에 `add` 하면 File exists 가 날 수 있습니다.',
     "cat /srv/lab/worklog.txt\ngw=$(awk '$1==\"주소\" {print $2}' /srv/lab/worklog.txt); mac=$(awk '$1==\"주소\" {print $4}' /srv/lab/worklog.txt)\n"
     "ip route get $gw      # dev lan0 으로 나간다\nip neigh show $gw     # 고정 항목은 dev mgmt0 에 있고 lan0 쪽은 FAILED\n"
     "ip neigh del $gw dev mgmt0\nip neigh replace $gw lladdr $mac dev lan0 nud permanent\nip neigh show $gw\n\n"
     "# 커널은 lan0 으로 나갈 때 lan0 의 이웃 표만 본다. 그래서 mgmt0 에 넣은 항목은 쓰이지 않고 lan0 에서 계속 ARP 를 묻는다",
     DEVSET,
     [chk('나가는 장치(lan0)에 고정 항목이 있고 MAC 이 맞다', 'read a m < /var/tmp/.lab_gw; ip neigh show $a dev lan0 | grep -qi "lladdr $m .*PERMANENT"'),
      chk('엉뚱한 장치(mgmt0)에는 그 주소 항목이 없다', 'read a m < /var/tmp/.lab_gw; [ -z "$(ip neigh show $a dev mgmt0)" ]'),
      chk('게이트웨이로 가는 길은 그대로 lan0 이다', 'read a m < /var/tmp/.lab_gw; ip route get $a | grep -q "dev lan0 "')])

# 5 컨테이너의 eth0@ifN 으로 호스트 쪽 veth 찾기
CTRS = ['web', 'api', 'db', 'cache']
VPAIR = (PRE + "k=0; for c in " + ' '.join(CTRS) + "; do h=veth$(od -An -N4 -tx1 /dev/urandom | tr -d ' ' | cut -c1-7); "
         "ip link add $h type veth peer name ceth$k; ip link set $h up; ip link set ceth$k up; echo \"$c $h\" >> /var/tmp/.lab_pairs; k=$((k+1)); done; "
         "t=$(( $(rn) % 4 + 1 )); line=$(sed -n ${t}p /var/tmp/.lab_pairs); c=${line%% *}; h=${line#* }; echo \"$h\" > /var/tmp/.lab_host; "
         "n=$(cat /sys/class/net/$h/ifindex); "
         "printf '%s\\n' \"[문의] $c 컨테이너만 응답이 느립니다. 호스트에서 그 컨테이너 쪽 veth 에 tcpdump 를 걸어 보고 싶습니다.\" "
         "\"컨테이너 안에서 본 결과:\" \"  \\$ ip -br link\" \"  lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>\" "
         "\"  eth0@if$n        UP             (생략)\" "
         "'(이 실습에서는 컨테이너 쪽 끝을 ceth0~ceth3 으로 같은 서버에 두었고, 어느 것이 어느 컨테이너인지는 모릅니다)' > /srv/lab/ticket.txt")
b.nt('컨테이너의 eth0@ifN 으로 호스트 쪽 veth 찾기',
     '컨테이너는 veth 쌍 한쪽을 자기 `eth0` 으로, 다른 쪽을 호스트(보통 브리지에 붙은 `vethXXXX`)에 둡니다. '
     '짝이 다른 네임스페이스에 있으면 `ip link` 는 짝의 이름 대신 `@if번호` 로 **짝 장치의 번호(ifindex)** 를 보여 줍니다.\n\n'
     '`/srv/lab/ticket.txt` 의 컨테이너에 연결된 **호스트 쪽 veth 이름**을 `/tmp/hostveth.txt` 에 적으세요.',
     '`ip -o link` 의 맨 앞 숫자가 그 장치의 ifindex 입니다. 장치 하나의 번호는 `/sys/class/net/장치/ifindex` 에도 있습니다.',
     "cat /srv/lab/ticket.txt       # eth0@if번호 의 번호를 본다\nn=$(grep -o 'eth0@if[0-9]*' /srv/lab/ticket.txt | sed 's/.*@if//')\n"
     "ip -o link | awk -F': ' -v n=$n '$1==n {print $2}' | cut -d@ -f1 > /tmp/hostveth.txt\ncat /tmp/hostveth.txt\n\n"
     "# 같은 네임스페이스라 ip link 는 짝 이름을 @뒤에 그대로 보여 준다(vethxxxx@ceth2). 컨테이너 안에서는 짝이 호스트에 있어 @if번호 로 보인다. "
     "ethtool -S 장치 의 peer_ifindex 로도 짝 번호를 볼 수 있다",
     VPAIR,
     [chk('장치 이름을 저장했다', '[ -s /tmp/hostveth.txt ]'),
      chk('그 컨테이너의 호스트 쪽 veth 와 같다', 'e=$(cat /var/tmp/.lab_host); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/hostveth.txt)" = "$e" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''cat /srv/lab/vms.txt

# 셋째 칸(MAC)으로 정렬하면 같은 MAC 두 줄이 붙어 나온다
ip -br link | sort -k3

''' + EX + '''# 둘 중 vms.txt 에서 만든 날이 늦은 쪽의 MAC 을 바꾼다. 장치 이름은 @ 앞까지만 쓴다
ip link set dev db01 address 02:00:00:aa:bb:01
ip -br link

# 첫 바이트가 홀수인 MAC(멀티캐스트)은 장치 주소로 쓸 수 없어 Cannot assign requested address 가 난다. 실제 VM 이라면 복제본 VM 의 설정(가상 랜카드 MAC)도 함께 바꿔야 다시 켤 때 되돌아가지 않는다''',
    3: '''cat /srv/lab/worklog.txt

# <...> 안에 NOARP 가 있는 장치를 찾는다. vip0 은 일부러 꺼 둔 것이라 뺀다
ip -br link | grep NOARP

''' + EX + '''# 남은 장치의 ARP 를 다시 켠다. 장치 이름은 @ 앞까지만 쓴다
ip link set dev bk0 arp on
ip -br link

# ARP 가 꺼진 장치로 ping 하면 짝 장치의 tcpdump -e 에 ARP 요청이 없고, 목적지 MAC 이 자기 MAC 인 IP 패킷만 보인다. 켠 뒤에는 who-has 요청이 먼저 나간다''',
    4: '''cat /srv/lab/worklog.txt

''' + EX + '''# 게이트웨이로는 lan0 으로 나가는데, 고정 항목은 mgmt0 에 들어 있다
ip route get 10.60.0.254
ip neigh show 10.60.0.254

# 잘못 넣은 것을 지우고, 기록에 적힌 MAC 을 lan0 에 고정으로 넣는다
ip neigh del 10.60.0.254 dev mgmt0
ip neigh replace 10.60.0.254 lladdr 02:00:00:12:34:56 dev lan0 nud permanent
ip neigh show 10.60.0.254

# 커널은 lan0 으로 나갈 때 lan0 의 이웃 표만 본다. 그래서 mgmt0 에 넣은 항목은 쓰이지 않고 lan0 에서 계속 ARP 를 묻는다''',
    5: '''# eth0@if 뒤의 번호를 본다
cat /srv/lab/ticket.txt

''' + EX + '''# 호스트에서 줄 맨 앞 번호가 그 번호인 장치를 찾는다
ip -o link | grep '^42:'

# 이름은 @ 앞까지만 적는다
echo veth3fa2b1 > /tmp/hostveth.txt

# 같은 네임스페이스라 ip link 는 짝 이름을 @뒤에 그대로 보여 준다. 컨테이너 안에서는 짝이 호스트에 있어 @if번호 로 보인다. ethtool -S 장치 의 peer_ifindex 로도 짝 번호를 볼 수 있다''',
})

if __name__ == '__main__':
    preview(b)
