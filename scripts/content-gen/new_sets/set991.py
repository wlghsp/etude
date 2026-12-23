import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 991: 스위치·링크 운영 읽기. 네트워크 단원 47(네트워크 기초), 378(VLAN·브리지·본딩·MTU 퀴즈) 뒤 (2026-12-03, 책 보강 후보 10,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Network Warrior 2e 2~8장, Kurose·Ross 6.4 — 내용은 새로 씀).
# 샌드박스 linux. 실제 스위치·본딩 모듈이 없어 /proc/net/bonding·ethtool·스위치 로그 표본을 무작위로 만들어 읽는다(표본 모양은 새로 씀).
# 비교한 세트: 378(VLAN·트렁크·본딩 모드·miimon 개념 퀴즈), 469·470(bridge 명령 퀴즈), 845(계층·장비). 상태 파일·카운터·로그를 읽고 판단하는 문제는 없었다.
# 새 각도: active-backup 본딩에서 지금 쓰는 쪽과 자주 끊기는 쪽, LACP 묶음에 못 들어간 링크, 속도·이중 모드 불일치 징후, MAC 플래핑으로 고리 찾기,
#   퀴즈로 스패닝 트리·브로드캐스트 스톰·네이티브 VLAN.

CLEAN = "rm -rf /srv/lab; mkdir -p /srv/lab; rm -f /tmp/*.txt; true"
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"
VAL = lambda f: f'"$(tr -d "[:space:]" < {f})"'

# 1: active-backup. 지금 쓰는 쪽과 링크 실패가 많은 쪽은 서로 무작위
AB = (CLEAN + "; set -- $(printf 'ens1f0\\nens1f1\\n' | shuf); a=$1; set -- $(printf 'ens1f0\\nens1f1\\n' | shuf); f=$1; "
      "for s in ens1f0 ens1f1; do if [ $s = $f ]; then eval c_$s=" + RAND(5, 20) + "; else eval c_$s=" + RAND(0, 2) + "; fi; done; "
      "{ echo 'Ethernet Channel Bonding Driver: v5.14'; echo; echo 'Bonding Mode: fault-tolerance (active-backup)'; echo 'Primary Slave: None'; "
      "echo \"Currently Active Slave: $a\"; echo 'MII Status: up'; echo 'MII Polling Interval (ms): 100'; echo 'Up Delay (ms): 0'; echo 'Down Delay (ms): 0'; "
      "for s in ens1f0 ens1f1; do eval c=\\$c_$s; echo; echo \"Slave Interface: $s\"; echo 'MII Status: up'; echo 'Speed: 10000 Mbps'; echo 'Duplex: full'; "
      "echo \"Link Failure Count: $c\"; echo \"Permanent HW addr: 3c:fd:fe:a1:0${s#ens1f}:5e\"; echo 'Slave queue ID: 0'; done; } > /srv/lab/bond0")
b = SetBuilder(991, '스위치·링크 운영 읽기: 본딩 상태, LACP 에 못 들어간 링크, 속도·이중 모드 불일치, MAC 플래핑으로 고리 찾기',
               '서버와 스위치 사이 링크 문제를 상태 파일과 로그로 읽어 냅니다. /proc/net/bonding 에서 지금 쓰는 링크와 자주 끊기는 링크를 찾고, LACP 묶음에 들어가지 못한 링크를 가리고, 속도·이중 모드가 어긋난 링크를 카운터로 알아보고, 스위치 로그의 MAC 플래핑에서 고리(루프)를 의심할 주소를 찾습니다. 스패닝 트리와 네이티브 VLAN 은 퀴즈로 다룹니다.',
               'linux', '네트워크', 47, 0, '🔀',
               [{"title": "Linux bonding 문서", "url": "https://www.kernel.org/doc/Documentation/networking/bonding.txt"}, {"title": "ethtool(8)", "url": "https://man7.org/linux/man-pages/man8/ethtool.8.html"}, {"title": "IEEE 802.1Q (위키백과)", "url": "https://en.wikipedia.org/wiki/IEEE_802.1Q"}], 991)
b.use_case = '"이중화했는데 가끔 끊긴다", "링크를 둘 묶었는데 속도가 하나만큼만 나온다", "어느 순간 망 전체가 느려졌다" 같은 신고를 서버 쪽 상태 파일과 스위치 로그로 좁히는 데 써요.'

b.nt('active-backup 본딩 읽기',
     '`/srv/lab/bond0` 은 서버에서 뜬 `/proc/net/bonding/bond0` 의 내용입니다. **지금 트래픽을 받고 있는 링크**를 `/tmp/active.txt` 에, **링크가 가장 자주 끊긴 링크**를 `/tmp/flaky.txt` 에 인터페이스 이름만 적으세요.',
     '맨 위 묶음 정보에 지금 쓰는 쪽이 한 줄로 나오고, 아래 `Slave Interface:` 마다 그 링크의 끊긴 횟수가 있습니다.',
     "cat /srv/lab/bond0\nawk -F': ' '/^Currently Active Slave/{print $2}' /srv/lab/bond0 > /tmp/active.txt\n"
     "awk -F': ' '/^Slave Interface/{s=$2} /^Link Failure Count/{print $2, s}' /srv/lab/bond0 | sort -n | tail -1 | awk '{print $2}' > /tmp/flaky.txt\n\n"
     "# active-backup 은 한 번에 한 링크만 쓰고, 끊기면 다른 쪽으로 넘긴다. Link Failure Count 가 계속 느는 링크는 케이블·SFP·스위치 포트를 점검한다. 넘어간 뒤 원래 쪽으로 돌아오지 않는 것이 기본이다(primary 를 정하지 않았을 때)",
     AB,
     [chk('두 값을 저장했다', '[ -s /tmp/active.txt ] && [ -s /tmp/flaky.txt ]'),
      chk('지금 쓰는 링크가 맞다', '[ ' + VAL('/tmp/active.txt') + ' = "$(awk -F": " \'/^Currently Active Slave/{print $2}\' /srv/lab/bond0)" ]'),
      chk('자주 끊긴 링크가 맞다', '[ ' + VAL('/tmp/flaky.txt') + ' = "$(awk -F": " \'/^Slave Interface/{s=$2} /^Link Failure Count/{print $2, s}\' /srv/lab/bond0 | sort -n | tail -1 | awk \'{print $2}\')" ]')])

# 2: 802.3ad. 셋 중 하나만 다른 aggregator(상대 응답 없음)
LACP = (CLEAN + "; set -- $(printf 'ens2f0\\nens2f1\\nens3f0\\n' | shuf); odd=$1; ag=" + RAND(1, 3) + "; "
        "{ echo 'Ethernet Channel Bonding Driver: v5.14'; echo; echo 'Bonding Mode: IEEE 802.3ad Dynamic link aggregation'; echo 'Transmit Hash Policy: layer3+4 (1)'; "
        "echo 'MII Status: up'; echo; echo '802.3ad info'; echo 'LACP active: on'; echo 'LACP rate: fast'; echo 'Aggregator selection policy (ad_select): stable'; echo; "
        "echo 'Active Aggregator Info:'; echo \"	Aggregator ID: $ag\"; echo '	Number of ports: 2'; echo '	Partner Mac Address: 00:1c:73:5a:10:02'; "
        "for s in ens2f0 ens2f1 ens3f0; do echo; echo \"Slave Interface: $s\"; echo 'MII Status: up'; echo 'Speed: 25000 Mbps'; "
        "if [ $s = $odd ]; then echo \"Aggregator ID: $((ag + 3))\"; echo 'details partner lacp pdu:'; echo '    system mac address: 00:00:00:00:00:00'; echo '    oper key: 1'; echo '    port state: 1'; "
        "else echo \"Aggregator ID: $ag\"; echo 'details partner lacp pdu:'; echo '    system mac address: 00:1c:73:5a:10:02'; echo '    oper key: 32769'; echo '    port state: 61'; fi; done; } > /srv/lab/bond1")
ODD = "ag=$(awk '/Active Aggregator Info/{f=1} f && /Aggregator ID/{print $3; exit}' /srv/lab/bond1); awk -v ag=$ag '/^Slave Interface/{s=$3} /^Aggregator ID/{if ($3 != ag) print s}' /srv/lab/bond1"
b.nt('LACP 묶음에 못 들어간 링크',
     '`/srv/lab/bond1` 은 링크 셋을 LACP(802.3ad)로 묶은 본딩의 상태입니다. 링크는 셋 다 up 인데 속도가 두 개만큼만 나옵니다. **실제로 묶음에 들어가지 못한 링크**를 `/tmp/odd.txt` 에 적으세요.',
     '본딩은 같은 상대와 협상된 링크끼리 하나의 묶음(aggregator)을 만들고, 그중 하나만 실제로 씁니다. 지금 쓰는 묶음의 번호와 링크마다의 번호, 상대(partner) 정보를 비교해 보세요.',
     "cat /srv/lab/bond1\n" + ODD.replace("$ag", "$ag") + " > /tmp/odd.txt\ncat /tmp/odd.txt\n\n"
     "# 상대 시스템 MAC 이 00:00:00:00:00:00 이면 스위치에서 LACP 응답(LACPDU)을 받지 못한 것이다. 그 스위치 포트가 포트 채널에 안 들어가 있거나 다른 스위치에 꽂혔을 때 흔하다. MII 가 up 이어도 묶음에서는 빠진다",
     LACP,
     [chk('이름을 저장했다', '[ -s /tmp/odd.txt ]'),
      chk('빠진 링크가 맞다', 'e=$(' + ODD + '); [ -n "$e" ] && [ ' + VAL('/tmp/odd.txt') + ' = "$e" ]')])

# 3: 세 링크의 ethtool 요약과 오류 카운터. 하나는 반이중(늦은 충돌), 하나는 100Mb 로 떨어짐
DUP = (CLEAN + "; set -- $(printf 'eno1\\neno2\\neno3\\n' | shuf); half=$1; slow=$2; "
       "for i in eno1 eno2 eno3; do sp=1000; du=Full; an=on; lc=0; crc=" + RAND(0, 3) + "; "
       "[ $i = $half ] && { sp=100; du=Half; lc=" + RAND(300, 900) + "; }; [ $i = $slow ] && sp=100; "
       "printf 'Settings for %s:\\n\\tSpeed: %sMb/s\\n\\tDuplex: %s\\n\\tAuto-negotiation: %s\\n\\tLink detected: yes\\n' $i $sp $du $an; "
       "printf '\\tstats: rx_crc_errors: %s  tx_late_collisions: %s\\n\\n' $crc $lc; done > /srv/lab/links.txt")
HALF = "awk '/^Settings for/{i=$3; sub(\":\",\"\",i)} /Duplex: Half/{print i}' /srv/lab/links.txt"
SLOW = "awk '/^Settings for/{i=$3; sub(\":\",\"\",i)} /Speed: 100Mb/{s=i} /Duplex: Full/{if (s == i) print i}' /srv/lab/links.txt"
b.nt('속도·이중 모드가 어긋난 링크',
     '`/srv/lab/links.txt` 는 서버의 1G 링크 셋을 `ethtool` 과 통계로 정리한 것입니다. 스위치 쪽 포트 설정은 아직 확인하지 못했습니다. **이중 모드가 어긋나 오류가 쌓이는 링크**를 `/tmp/half.txt` 에, 이중 모드는 정상인데 **속도만 떨어져 붙은 링크**를 `/tmp/slow.txt` 에 적으세요.',
     '상대가 자동 협상을 끄고 속도·이중 모드를 고정하면, 이쪽은 협상 응답을 못 받아 속도만 알아내고 반이중으로 붙습니다(100Mb 이하에서). 반이중 쪽에는 늦은 충돌(late collision)이 쌓이고, 전이중으로 고정된 상대(스위치) 쪽에는 CRC 오류가 쌓입니다.',
     "cat /srv/lab/links.txt\n" + HALF + " > /tmp/half.txt\n" + SLOW + " > /tmp/slow.txt\n\n"
     "# 이중 모드 불일치는 링크가 up 이고 ping 도 되지만, 부하가 걸리면 느려지고 오류 카운터가 늘어서 찾기 어렵다. 양쪽을 모두 자동 협상으로 두거나 모두 같은 값으로 고정한다. 1G 링크가 100Mb 로 붙으면 케이블(8가닥 중 일부 불량)을 먼저 의심한다",
     DUP,
     [chk('두 값을 저장했다', '[ -s /tmp/half.txt ] && [ -s /tmp/slow.txt ]'),
      chk('이중 모드가 어긋난 링크가 맞다', '[ ' + VAL('/tmp/half.txt') + ' = "$(' + HALF + ')" ]'),
      chk('속도가 떨어진 링크가 맞다', '[ ' + VAL('/tmp/slow.txt') + ' = "$(' + SLOW + ')" ]')])

# 4: 스위치 로그. VM 이동처럼 한 번 옮긴 MAC 들 사이에 두 포트를 오가는 MAC 하나
FLAP = (CLEAN + "; m=$(printf '52:54:00:%02x:%02x:%02x' " + RAND(16, 200) + " " + RAND(16, 200) + " " + RAND(16, 200) + "); p1=" + RAND(1, 12) + "; p2=$((p1 + 12)); "
        "{ for k in 1 2 3; do printf '10:%02d:%02d MAC 52:54:00:aa:0%d:%02d vlan 20 moved from port %d to port %d\\n' $((10 + k)) " + RAND(10, 49) + " $k " + RAND(10, 90) + " $((k + 30)) $((k + 40)); done; "
        "for k in 1 2 3 4 5 6 7 8; do if [ $((k % 2)) = 1 ]; then a=$p1; z=$p2; else a=$p2; z=$p1; fi; printf '11:02:%02d MAC %s vlan 10 moved from port %d to port %d\\n' $((k * 3)) $m $a $z; done; } | sort > /srv/lab/switch.log")
FLAPMAC = "awk '{print $3}' /srv/lab/switch.log | sort | uniq -c | sort -n | tail -1 | awk '{print $2}'"
b.nt('MAC 플래핑으로 고리 의심하기',
     '어느 순간 망이 느려졌고, 스위치 로그 `/srv/lab/switch.log` 에 "MAC 이 포트를 옮겼다" 는 기록이 쌓였습니다. 서버(VM)를 다른 곳으로 옮기면 한 번 옮겨지는 것은 정상입니다. **두 포트 사이를 계속 오가는 MAC 주소**를 `/tmp/flap.txt` 에 적으세요.',
     'MAC 주소별로 기록이 몇 번인지 세어 보세요(`awk` 로 MAC 칸만 뽑고 `sort | uniq -c`).',
     "cat /srv/lab/switch.log\n" + FLAPMAC + " > /tmp/flap.txt\ngrep \"$(cat /tmp/flap.txt)\" /srv/lab/switch.log | head -3\n\n"
     "# 같은 MAC 이 두 포트를 번갈아 보이면 프레임이 고리를 돌고 있다는 신호다(스패닝 트리가 막지 못한 루프, 잘못 꽂은 케이블, 두 포트에 다리 놓은 서버 등). 그 두 포트 중 하나를 내려 고리를 끊고 원인을 찾는다",
     FLAP,
     [chk('주소를 저장했다', '[ -s /tmp/flap.txt ]'),
      chk('오가는 MAC 이 맞다', 'e=$(' + FLAPMAC + '); [ ' + VAL('/tmp/flap.txt') + ' = "$e" ]')])

b.choice('스패닝 트리가 하는 일',
         '스위치 둘을 케이블 두 가닥으로 이어 이중화했습니다. 스패닝 트리 프로토콜(STP)이 이 구성에서 하는 일은?',
         '이더넷 프레임에는 TTL 이 없어서, 고리가 생기면 프레임이 사라지지 않고 계속 돕니다.',
         ["고리가 생기지 않게 한 가닥을 막아 두고 장애 때 연다", "두 가닥에 트래픽을 반씩 나눠 보내 대역폭을 두 배로 쓴다", "BPDU 로 두 스위치의 MAC 표를 서로 복사해 같게 맞춘다", "끊긴 가닥을 감지해 관리자에게 알리고 트래픽은 그대로 둔다"], 0,
         'STP 는 스위치끼리 BPDU 를 주고받아 루트를 정하고, 고리를 만드는 포트를 차단(blocking) 상태로 둡니다. 쓰던 길이 끊기면 막아 둔 포트를 열어 다시 잇습니다. 두 가닥을 함께 쓰려면 링크 집계(LACP)로 하나의 논리 링크로 묶어야 합니다.')

b.choice('브로드캐스트 스톰',
         '누군가 같은 스위치의 두 포트를 케이블로 이어 버렸고, 그 포트들에는 스패닝 트리가 꺼져 있었습니다. 곧바로 나타날 증상으로 가장 알맞은 것은?',
         '브로드캐스트 프레임은 들어온 포트를 뺀 모든 포트로 복사되어 나갑니다.',
         ['브로드캐스트가 끝없이 불어나 망 전체가 마비된다', '그 두 포트만 서로 통신이 안 된다', '해당 VLAN 의 DHCP 만 주소를 못 준다', '스위치가 두 포트를 자동으로 묶어 속도가 오른다'], 0,
         '고리에서 브로드캐스트·모르는 목적지 프레임은 복사되며 계속 돌고 불어나(브로드캐스트 스톰) 링크와 스위치 CPU 를 가득 채웁니다. MAC 표도 같은 주소가 여러 포트를 오가며 흔들립니다(4번 실습의 플래핑). 포트에 BPDU 가드·스톰 컨트롤을 두어 막습니다.')

b.choice('네이티브 VLAN 이 어긋날 때',
         '트렁크로 이은 두 스위치에서 한쪽은 네이티브 VLAN 이 1, 다른 쪽은 99 입니다. 무슨 일이 생길까요?',
         '네이티브 VLAN 의 프레임은 트렁크에서 태그 없이 나갑니다. 받는 쪽은 태그 없는 프레임을 어디에 넣을까요?',
         ["태그 없는 프레임이 상대에서 다른 VLAN 으로 섞인다", "트렁크가 바로 끊기고 모든 VLAN 이 멈춘다", "태그 있는 VLAN 끼리 섞여 서로 다른 VLAN 사이에 통신된다", "두 스위치가 협상해 큰 쪽 번호인 99 로 네이티브 VLAN 을 맞춘다"], 0,
         '네이티브 VLAN 프레임은 태그 없이 보내고, 받는 쪽은 태그 없는 프레임을 자기 네이티브 VLAN 으로 넣습니다. 그래서 VLAN 1 의 프레임이 상대 쪽 VLAN 99 로 새어 들어갑니다. 태그 있는 VLAN 은 영향이 없어 눈치채기 어렵고, 보안상(VLAN 넘나들기)으로도 위험해 양쪽을 맞추고 쓰지 않는 번호로 둡니다.')

b.fill('본딩 상태 파일 위치',
       '서버에서 본딩 `bond0` 의 모드, 지금 쓰는 링크, 링크별 실패 횟수를 한 번에 보는 명령입니다. 빈칸을 채우세요.',
       '커널 드라이버 이름이 그대로 폴더 이름입니다. 1번 실습의 파일이 원래 있던 곳입니다.',
       'cat /proc/net/{0}/bond0', ['bonding', 'bond', 'team', 'lacp'], [0],
       '본딩 드라이버는 `/proc/net/bonding/본딩이름` 에 상태를 보여 줍니다. 설정 값은 `/sys/class/net/bond0/bonding/` 아래 파일로도 읽고 바꿀 수 있습니다. team 은 다른 방식(teamd)의 링크 묶기입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/bond0

''' + EX + '''# 지금 쓰는 링크: 위쪽의 Currently Active Slave 줄
echo ens1f0 > /tmp/active.txt
# 자주 끊긴 링크: Slave Interface 묶음마다 있는 Link Failure Count 가 큰 쪽
echo ens1f1 > /tmp/flaky.txt

# active-backup 은 한 번에 한 링크만 쓰고, 끊기면 다른 쪽으로 넘긴다. Link Failure Count 가 계속 느는 링크는 케이블·SFP·스위치 포트를 점검한다. 넘어간 뒤 원래 쪽으로 돌아오지 않는 것이 기본이다(primary 를 정하지 않았을 때)''',
    2: '''cat /srv/lab/bond1

# 필요한 줄만 골라 보면 비교하기 쉽다. 맨 위 Aggregator ID 가 지금 쓰는 묶음의 번호다
grep -E 'Slave Interface|Aggregator ID|system mac' /srv/lab/bond1

''' + EX + '''# 맨 위 번호와 Aggregator ID 가 다른 링크를 적는다
echo ens2f1 > /tmp/odd.txt

# 상대 시스템 MAC 이 00:00:00:00:00:00 이면 스위치에서 LACP 응답(LACPDU)을 받지 못한 것이다. 그 스위치 포트가 포트 채널에 안 들어가 있거나 다른 스위치에 꽂혔을 때 흔하다. MII 가 up 이어도 묶음에서는 빠진다''',
    3: '''cat /srv/lab/links.txt

''' + EX + '''# Duplex: Half 이고 tx_late_collisions 가 큰 링크
echo eno2 > /tmp/half.txt
# Duplex: Full 인데 Speed 가 100Mb/s 인 링크
echo eno3 > /tmp/slow.txt

# 이중 모드 불일치는 링크가 up 이고 ping 도 되지만, 부하가 걸리면 느려지고 오류 카운터가 늘어서 찾기 어렵다. 양쪽을 모두 자동 협상으로 두거나 모두 같은 값으로 고정한다. 1G 링크가 100Mb 로 붙으면 케이블(8가닥 중 일부 불량)을 먼저 의심한다''',
    4: '''# 앞의 몇 줄에서 MAC 이 몇 번째 칸인지 본다
head -5 /srv/lab/switch.log

# 셋째 칸(MAC)만 뽑아 같은 것끼리 센다. 유독 많이 나온 MAC 이 맨 아래에 온다
awk '{print $3}' /srv/lab/switch.log | sort | uniq -c | sort -n

''' + EX + '''# 맨 아래 MAC 을 적는다
echo 52:54:00:aa:bb:cc > /tmp/flap.txt

# 같은 MAC 이 두 포트를 번갈아 보이면 프레임이 고리를 돌고 있다는 신호다(스패닝 트리가 막지 못한 루프, 잘못 꽂은 케이블, 두 포트에 다리 놓은 서버 등). 그 두 포트 중 하나를 내려 고리를 끊고 원인을 찾는다''',
})

if __name__ == '__main__':
    preview(b)
