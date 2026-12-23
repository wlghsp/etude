import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1424: 네트워크 단원 69(소켓·ARP·브리지·터널) 쉬운 실습 — 소켓 옵션과 소켓 다루기를 nc·ss 로. 실습 5개(퀴즈 없음). 퀴즈 467(udp(7)) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 빈틈 채우기(/tmp/fill/brief.md, 코디네이터 배정 1423·1424).
# 비교한 세트: 단원 69 전부 — 760(바인드 주소·재시작·죽은 유닉스 소켓·대기열·/proc/net/tcp, 샘플 읽기), 880(ss -u 로 UDP 포트 찾기·nc -u 로 보내기),
#   983(유닉스 소켓), 1142(IP_FREEBIND·소켓별 keepalive·UDP 수신 버퍼), 1250(SO_REUSEPORT·연결된 UDP 의 ECONNREFUSED·SO_BINDTODEVICE·abstract),
#   1287(멀티캐스트 가입·TCP_USER_TIMEOUT), 퀴즈 466(ip(7) 브로드캐스트 개념)·467(udp(7) connect 개념).
#   단원 밖: 565(TCP 상태·CLOSE_WAIT), 587(ss -ltnp 로 포트 쥔 프로세스), 980(대기열·TIME-WAIT), 982(ss -ti), 1134(ss -K), 1278(DB 연결을 상태별로 세기),
#   1288(출발지 주소 고르기·주소별로 포트 나눠 열기), 986(리눅스: /proc 로 fd 누수 프로세스 찾기), 759(ss -s).
#   겹치지 않게 고른 것: 1250:2 는 연결된 UDP 소켓이 "오류를 받는" 쪽, 여기서는 연결된 UDP 수신 소켓이 "정해진 상대 말고는 버리는" 쪽(ss 의 Peer 열, nc -s -p).
#   986 은 /proc fd 수로 누수를 찾았고, 여기서는 ss -tnp 로 "연결을 가장 많이 쥔 프로세스" 를 세어 그 프로세스만 멈춘다.
#   새 각도: SO_BROADCAST(nc -b, 없으면 Permission denied), IP_TOS 로 DSCP 표시(nc -T), 반쯤 닫기(shutdown, nc -N/-q)로 EOF 를 기다리는 서버에서 답 받기.
#   grep(new_sets): 'nc -b'·'nc -T'·'dscp'·'nc -N'·'ss -uan' 0건, 'Permission denied' 브로드캐스트 0건(2026-12-22).
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, 네트워크 none). veth·lo 만 쓴다. 판정은 nft 카운터(1287·840 과 같은 nf_tables)와 서버가 쓴 로그로 한다.
#   이 컨테이너(로컬 도커, 2026-12-22)에서 확인한 것:
#   - nc -u 로 서브넷 브로드캐스트 주소에 보내면 'connect to ... (udp) failed: Permission denied', -b 를 주면 나가고 짝 장치에 ff:ff:ff:ff:ff:ff 로 보이며,
#     같은 서버의 0.0.0.0 에서 받는 nc -ukl 도 받았다. 255.255.255.255 는 기본 경로가 없어 실패했다.
#   - nc -T ef 와 -T 0xb8 은 nft 의 'ip dscp ef' 에 걸렸고, -T 46 은 걸리지 않았다(TOS 바이트 46 으로 들어가 DSCP 46 이 아니다).
#   - perl 로 connect 해 둔 UDP 수신 소켓은 ss -uan 에 ESTAB 와 Peer 주소:포트로 보이고, 그 주소·포트에서 보낸 것만 받았다(다른 출발지는 UdpNoPorts).
#   - EOF 를 받은 뒤 답하는 서버에 'echo X | nc 주소 포트' 는 답 없이 멈췄고, -N·-q0·-q1 은 답을 받았다(이 Debian nc 는 -q 도 입력이 끝나면 쓰기 쪽을 닫는다).
# 기대값은 /var/tmp/.lab_* (학습자가 root 라 읽을 수 있다, 위협 모델 안).


def b64(s):
    return base64.b64encode(s.encode()).decode()


def put(path, text, mode='644'):
    return f"echo {b64(text)} | base64 -d > {path}; chmod {mode} {path}; "


# 앞 문제의 프로세스·장치·lo 주소·이 세트의 nft 표·파일을 치우고 시작한다
PRE = ("for p in $(pgrep -x perl) $(pgrep -x nc) $(pgrep -x dbsim) $(pgrep -f '^worker-'); do kill $p 2>/dev/null; done; "
       "for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done; "
       "ip link set lo up; for a in $(ip -o -4 addr show dev lo | awk '$4 !~ /^127\\./ {print $4}'); do ip addr del $a dev lo; done; "
       "nft delete table ip lab1424 2>/dev/null; "
       "rm -rf /srv/lab /run/lab /var/tmp/.lab_* /var/log/lab /tmp/*.txt; mkdir -p /srv/lab /run/lab /var/log/lab; umask 022; "
       "rn() { od -An -N2 -tu2 /dev/urandom | tr -d ' '; }; ")
NFT = "nft add table ip lab1424; nft add chain ip lab1424 in '{ type filter hook input priority -5; }'; "


def wait_port(proto, port):
    f = '-Huln' if proto == 'udp' else '-Hltn'
    return f"for i in $(seq 1 25); do ss {f} | grep -q \":{port} \" && break; sleep 0.2; done; "


b = SetBuilder(1424, '소켓 옵션 손으로 써 보기: 브로드캐스트 허용, DSCP 표시, 정해진 상대만 받는 UDP, 연결을 쥔 프로세스, 반쯤 닫기',
               'nc 와 ss 로 소켓 옵션과 소켓 동작을 직접 다룹니다. 브로드캐스트로 보낼 때 필요한 허용, 음성 패킷의 DSCP 표시, '
               '상대 하나에 connect 해 둔 UDP 수신기, 연결을 놓지 않는 프로세스 찾기, 보내기를 끝냈다고 알려야 답하는 서버를 차례로 해 봅니다.',
               'linux-net', '네트워크', 69, 148, '🔌',
               [{"title": "ip(7): SO_BROADCAST·IP_TOS", "url": "https://man7.org/linux/man-pages/man7/ip.7.html"},
                {"title": "udp(7): connect", "url": "https://man7.org/linux/man-pages/man7/udp.7.html"},
                {"title": "shutdown(2)", "url": "https://man7.org/linux/man-pages/man2/shutdown.2.html"},
                {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}], 1424)
b.use_case = '장비 찾기용 브로드캐스트를 보내거나, QoS 표시가 붙었는지 시험하거나, 특정 상대만 받는 UDP 수신기를 시험하거나, 연결을 새게 하는 프로세스를 찾거나, nc 로 보낸 요청에 답이 안 올 때 써요.'

# 1 브로드캐스트
BCAST = (PRE + "ip link add lan0 type veth peer name lan0p; ip link set lan0 up; ip link set lan0p up; "
         "o=$(( $(rn) % 30 + 60 )); pl=$(( $(rn) % 4 + 24 )); ip addr add 10.$o.0.1/$pl brd + dev lan0; "
         "brd=$(ip -o -4 addr show dev lan0 | awk '{for(i=1;i<=NF;i++) if($i==\"brd\") print $(i+1)}'); "
         "p=$(( $(rn) % 800 + 9100 )); echo \"$brd $p\" > /var/tmp/.lab_bc; "
         "printf '%s\\n' '# 장비 찾기(discovery) 안내' \"- lan0 쪽 장비들은 UDP $p 포트에서 찾기 신호를 기다린다\" "
         "'- 찾기 신호는 lan0 서브넷의 브로드캐스트 주소로 보낸다(255.255.255.255 아님)' '- 신호 내용: hello-lan 한 줄' > /srv/lab/discovery.txt; "
         "setsid sh -c \"exec nc -ukl $p >> /var/log/lab/discover.log\" </dev/null >/dev/null 2>&1 & " + NFT +
         "nft add rule ip lab1424 in ip daddr $brd udp dport $p counter; " + wait_port('udp', '$p'))
BC_CNT = ("read brd p < /var/tmp/.lab_bc; nft list chain ip lab1424 in | awk -v d=\"$brd\" -v p=\"$p\" "
          "'$0 ~ (\"daddr \" d \" udp dport \" p \" \") {for(i=1;i<=NF;i++) if($i==\"packets\") n=$(i+1)} END{exit !(n>0)}'")
b.nt('브로드캐스트로 장비 찾기 신호 보내기',
     '`/srv/lab/discovery.txt` 대로 `lan0` 서브넷의 **브로드캐스트 주소**로 UDP 찾기 신호 `hello-lan` 한 줄을 보내세요. '
     '주소를 맞게 적어도 그냥 `nc -u` 로 보내면 오류가 납니다. 오류를 보고 원인을 찾아 보내세요.',
     '브로드캐스트 주소는 `ip addr show lan0` 의 `brd` 뒤에 있습니다. 소켓이 브로드캐스트로 보내려면 따로 허용(SO_BROADCAST)을 켜야 합니다. 먼저 옵션 없이 보내 오류를 확인하고, `nc -h` 에서 브로드캐스트 허용 옵션을 찾아보세요.',
     "cat /srv/lab/discovery.txt\nip -4 addr show lan0          # inet ... brd 10.x.x.x\n"
     "brd=$(ip -o -4 addr show dev lan0 | awk '{for(i=1;i<=NF;i++) if($i==\"brd\") print $(i+1)}')\n"
     "p=$(awk '/포트/ {for(i=1;i<=NF;i++) if($i ~ /^[0-9]+$/) print $i}' /srv/lab/discovery.txt)\n"
     "echo hello-lan | nc -u -w1 $brd $p       # Permission denied\necho hello-lan | nc -u -b -w1 $brd $p\n\n"
     "# 리눅스는 SO_BROADCAST 를 켜지 않은 소켓이 브로드캐스트 주소로 보내는 것을 EACCES(Permission denied) 로 막는다. "
     "-b 가 그 옵션을 켠다. 브로드캐스트 프레임은 목적지 MAC ff:ff:ff:ff:ff:ff 로 나가고, 같은 서버에서 0.0.0.0 으로 기다리는 소켓도 받는다",
     BCAST,
     [chk('찾기 신호가 서비스에 도착했다', 'grep -qx hello-lan /var/log/lab/discover.log'),
      chk('브로드캐스트 주소로 보낸 패킷이다', BC_CNT)])

# 2 DSCP 표시
DSCP = (PRE + "ip addr add 10.50.0.1/32 dev lo; p=$(( $(rn) % 800 + 5100 )); echo \"$p\" > /var/tmp/.lab_ds; "
        "printf '%s\\n' '# 음성 게이트웨이 QoS 정책' \"- 음성 게이트웨이 10.50.0.1 UDP $p\" "
        "'- 망 장비는 DSCP 가 EF(Expedited Forwarding, 46) 인 패킷만 음성 우선 큐에 넣는다' "
        "'- 시험: voice-test 한 줄을 EF 표시로 보내 우선 큐 카운터가 오르는지 본다' > /srv/lab/qos.txt; "
        "setsid sh -c \"exec nc -ukl 10.50.0.1 $p >> /var/log/lab/voice.log\" </dev/null >/dev/null 2>&1 & " + NFT +
        "nft add rule ip lab1424 in udp dport $p ip dscp ef counter comment voice-ef; nft add rule ip lab1424 in udp dport $p counter comment voice-all; " + wait_port('udp', '$p'))
EF_CNT = ("nft list chain ip lab1424 in | awk '/voice-ef/ {for(i=1;i<=NF;i++) if($i==\"packets\") n=$(i+1)} END{exit !(n>0)}'")
b.nt('음성 시험 패킷에 DSCP EF 표시해 보내기',
     '`/srv/lab/qos.txt` 의 음성 게이트웨이에 `voice-test` 한 줄을 UDP 로 보내되, 망 장비가 우선 큐에 넣도록 IP 머리의 **DSCP 를 EF** 로 표시해 보내세요. '
     '이 서버의 nft 표 `lab1424` 가 EF 로 표시된 패킷(`voice-ef`)과 전체 패킷(`voice-all`)을 따로 셉니다(`nft list table ip lab1424`).',
     'IP 머리의 TOS 바이트 위쪽 6비트가 DSCP 입니다. `nc -T` 가 보내는 패킷의 TOS 값을 정합니다. 받는 값의 형식(DSCP 이름인지 숫자인지)은 `man nc` 에서 보세요. '
     '보낸 뒤 두 카운터를 비교해 표시가 붙었는지 확인하세요.',
     "cat /srv/lab/qos.txt\np=$(awk '/UDP/ {print $NF}' /srv/lab/qos.txt | head -1)\n"
     "echo voice-test | nc -u -T ef -w1 10.50.0.1 $p\nnft list table ip lab1424      # voice-ef 의 packets 가 1 이상\n\n"
     "# -T 는 ef·af41·cs5 같은 DSCP 이름이나 TOS 바이트 값(0xb8)을 받는다. -T 46 은 TOS 바이트를 46 으로 두어 DSCP 46 이 되지 않는다(EF 는 46 을 왼쪽으로 2비트 민 0xb8). "
     "프로그램에서는 setsockopt(IP_TOS) 로 같은 값을 준다",
     DSCP,
     [chk('음성 게이트웨이가 voice-test 를 받았다', 'grep -qx voice-test /var/log/lab/voice.log'),
      chk('EF 로 표시된 패킷이 도착했다', '[ -s /var/tmp/.lab_ds ] && ' + EF_CNT)])

# 3 정해진 상대에게서만 받는 UDP 수신기
RELAY = r'''#!/usr/bin/perl
# metricd: 집계기 한 대에서 오는 측정값만 받는 수신기. 받은 줄은 /var/log/lab/metricd.log 에 쌓는다
# 설정 /srv/lab/metricd.conf: listen = 받을 주소:포트, peer = 받을 상대 주소:포트
use strict; use Socket;
my %c; open my $f, '<', '/srv/lab/metricd.conf' or die "conf: $!\n";
while (<$f>) { s/#.*//; $c{$1} = $2 if /^\s*(\w+)\s*=\s*(\S+)/ } close $f;
my ($la, $lp) = split /:/, $c{listen}; my ($pa, $pp) = split /:/, $c{peer};
socket(my $s, PF_INET, SOCK_DGRAM, 0) or die "socket: $!\n";
bind($s, pack_sockaddr_in($lp, inet_aton($la))) or die "bind $c{listen}: $!\n";
# 상대를 connect 로 정해 두면 커널이 다른 출발지(주소·포트)에서 온 데이터그램을 이 소켓에 넘기지 않는다
connect($s, pack_sockaddr_in($pp, inet_aton($pa))) or die "connect $c{peer}: $!\n";
open my $o, '>>', '/var/log/lab/metricd.log' or die; select $o; $| = 1;
while (defined recv($s, my $m, 2000, 0)) { print $o $m }
'''
UDPSET = (PRE + "for a in 1 2 3 4 5 6 7 8 9; do ip addr add 10.50.0.$a/32 dev lo; done; "
          "lp=$(( $(rn) % 800 + 8100 )); pa=$(( $(rn) % 7 + 3 )); pp=$(( $(rn) % 2000 + 40000 )); "
          + put('/srv/lab/metricd.pl', RELAY) +
          "printf 'listen = 10.50.0.1:%s\\npeer = 10.50.0.%s:%s\\n' $lp $pa $pp > /srv/lab/metricd.conf; "
          "printf '%s\\n' '# metricd 는 설정 파일을 읽은 뒤 지웠다(배포 도구가 그렇게 한다). 지금 값은 떠 있는 소켓에서 확인한다' > /srv/lab/metricd.conf.README; "
          "setsid perl /srv/lab/metricd.pl </dev/null >>/var/log/lab/metricd.err 2>&1 & "
          + wait_port('udp', '$lp') + "rm -f /srv/lab/metricd.conf; echo \"$lp 10.50.0.$pa $pp\" > /var/tmp/.lab_peer; " + NFT +
          # 로그에 직접 적는 우회를 막으려고 정해진 상대에서 온 패킷을 따로 센다
          "nft add rule ip lab1424 in ip saddr 10.50.0.$pa udp sport $pp ip daddr 10.50.0.1 udp dport $lp counter comment from-peer")
b.nt('정해진 상대에게서만 받는 UDP 수신기에 시험 값 넣기',
     '`metricd` 는 UDP 소켓을 집계기 한 대에 `connect` 해 두어, **그 상대의 주소와 포트에서 온 데이터그램만** 받습니다. '
     '집계기가 고장 나서, 이 서버에서 집계기 자리를 흉내 내 `metric-ok` 한 줄을 넣어 보려고 합니다. 설정 파일은 남아 있지 않습니다(`/srv/lab/metricd.conf.README`). '
     '집계기 주소는 이 서버의 `lo` 에 붙어 있습니다.\n\n'
     'metricd 가 `metric-ok` 를 받게 보내세요(받은 줄은 `/var/log/lab/metricd.log`). metricd 는 다시 띄우지 않습니다.',
     '`ss -uanp` 로 perl(metricd) 소켓을 찾으면 Local 열에 받는 주소:포트, Peer 열에 정해 둔 상대가 보입니다. '
     'nc 는 출발 주소를 `nc -s`, 출발 포트를 `nc -p` 로 정해 보낼 수 있습니다.',
     "ss -uanp | grep perl          # ESTAB 10.50.0.1:받는포트  10.50.0.x:상대포트\n"
     "set -- $(ss -Huanp | awk '/perl/ {print $4, $5}' | tr ':' ' ')     # 받는주소 받는포트 상대주소 상대포트\n"
     "echo metric-ok | nc -u -w1 -s $3 -p $4 $1 $2\ncat /var/log/lab/metricd.log\n\n"
     "# 출발지를 정하지 않고 보내면 커널이 그 데이터그램을 metricd 에 넘기지 않고 버린다(nstat 의 UdpNoPorts 가 오른다). "
     "UDP 소켓에 connect 하면 상태가 ESTAB 로 보이지만, TCP 처럼 상대와 주고받는 것은 없고 커널이 상대를 기억해 둘 뿐이다",
     UDPSET,
     [chk('metricd 가 metric-ok 를 받았다', 'grep -qx metric-ok /var/log/lab/metricd.log'),
      chk('정해진 상대의 주소·포트에서 보낸 패킷이 도착했다',
          "[ -s /var/tmp/.lab_peer ] && nft list chain ip lab1424 in | awk '/from-peer/ {for(i=1;i<=NF;i++) if($i==\"packets\") n=$(i+1)} END{exit !(n>0)}'"),
      chk('metricd 는 처음 띄운 그대로다',
          'read lp pa pp < /var/tmp/.lab_peer; ss -Huanp | grep perl | grep -q "10.50.0.1:$lp .*$pa:$pp "')])

# 4 연결을 쥔 프로세스
SRV = r'''#!/usr/bin/perl
# 붙는 연결을 받아 쥐고만 있는 서버(DB 흉내)
use strict; use Socket;
my $port = shift;
socket(my $l, PF_INET, SOCK_STREAM, 0) or die; setsockopt($l, SOL_SOCKET, SO_REUSEADDR, 1);
bind($l, pack_sockaddr_in($port, inet_aton('10.50.0.1'))) or die "bind: $!\n"; listen($l, 256) or die;
$0 = 'dbsim'; my @keep;
while (1) { accept(my $c, $l) or next; push @keep, $c }
'''
CLI = r'''#!/usr/bin/perl
# 작업자 흉내: 이름, 연결 수를 받아 DB 로 연결을 열어 두고 기다린다
use strict; use Socket;
my ($name, $n, $port) = @ARGV; $0 = "worker-$name"; my @s;
for (1 .. $n) { socket(my $s, PF_INET, SOCK_STREAM, 0) or die; connect($s, pack_sockaddr_in($port, inet_aton('10.50.0.1'))) or die "connect: $!\n"; push @s, $s; }
sleep 7200;
'''
LEAKSET = (PRE + "ip addr add 10.50.0.1/32 dev lo; p=$(( $(rn) % 800 + 6100 )); "
           + put('/srv/lab/dbsim.pl', SRV) + put('/srv/lab/worker.pl', CLI) +
           "setsid perl /srv/lab/dbsim.pl $p </dev/null >/dev/null 2>&1 & echo $! > /var/tmp/.lab_srv; " + wait_port('tcp', '$p') +
           "L=$(( $(rn) % 4 )); i=0; : > /var/tmp/.lab_workers; for w in report sync mail billing; do "
           "if [ $i = $L ]; then n=$(( $(rn) % 20 + 25 )); else n=$(( $(rn) % 3 + 2 )); fi; "
           "setsid perl /srv/lab/worker.pl $w $n $p </dev/null >/dev/null 2>&1 & echo \"$w $! $n\" >> /var/tmp/.lab_workers; "
           "[ $i = $L ] && echo $! > /var/tmp/.lab_leak; i=$((i+1)); done; echo $p > /var/tmp/.lab_port; "
           "for k in $(seq 1 40); do t=0; while read w pid n; do t=$((t+n)); done < /var/tmp/.lab_workers; "
           "[ \"$(ss -Htn state established \"( dport = :$p )\" | grep -c .)\" -ge $t ] && break; sleep 0.25; done; "
           "printf '%s\\n' \"DB(10.50.0.1:$p) 쪽에서 '연결 수가 한도에 가깝다' 는 경고가 왔습니다.\" "
           "'작업자 프로세스(worker-*) 가운데 하나가 연결을 닫지 않고 계속 쥐고 있는 것으로 보입니다.' > /srv/lab/alert.txt")
CONNS = "ss -Htnp state established \"( dport = :$p )\" | grep -c \"pid=$pid,\""
b.nt('DB 연결을 쥐고 놓지 않는 프로세스 멈추기',
     '`/srv/lab/alert.txt` 처럼 DB 연결 수가 한도에 가깝습니다. 이 서버에서 DB 로 연결을 연 프로세스들 가운데 **연결을 가장 많이 쥐고 있는 프로세스**를 찾아 멈추세요. '
     '다른 작업자와 DB(`dbsim`)는 그대로 둬야 합니다.',
     '`ss -tnp` 는 연결마다 그 소켓을 가진 프로세스를 `users:((\"이름\",pid=번호,...))` 로 보여 줍니다. '
     '`state established` 와 `\"( dport = :포트 )\"` 로 DB 쪽 연결만 거른 뒤 pid 별로 세어 보세요.',
     "cat /srv/lab/alert.txt\np=$(grep -o '10.50.0.1:[0-9]*' /srv/lab/alert.txt | cut -d: -f2)\n"
     "ss -Htnp state established \"( dport = :$p )\" | grep -o 'pid=[0-9]*' | sort | uniq -c | sort -rn\n"
     "pid=$(ss -Htnp state established \"( dport = :$p )\" | grep -o 'pid=[0-9]*' | sort | uniq -c | sort -rn | awk 'NR==1 {sub(/pid=/, \"\", $2); print $2}')\n"
     "ps -o pid,args -p $pid\nkill $pid\nsleep 1; ss -Htnp state established \"( dport = :$p )\" | grep -o 'pid=[0-9]*' | sort | uniq -c\n\n"
     "# 프로세스가 끝나면 커널이 그 소켓을 모두 닫는다. ss -K 로 연결만 끊으면 프로그램이 다시 연결을 열 수 있으니, 새는 원인(프로그램)을 멈추거나 고친다. "
     "ss 의 sport·dport 거르기는 따옴표로 감싼 괄호 안에 쓴다",
     LEAKSET,
     [chk('연결을 가장 많이 쥔 프로세스가 멈췄다',
          'pid=$(cat /var/tmp/.lab_leak); p=$(cat /var/tmp/.lab_port); [ -n "$pid" ] && [ "$(' + CONNS + ')" = 0 ] && '
          '{ [ ! -d /proc/$pid ] || awk \'{exit !($3=="Z")}\' /proc/$pid/stat; }'),
      chk('다른 작업자의 연결은 그대로다',
          'L=$(cat /var/tmp/.lab_leak); p=$(cat /var/tmp/.lab_port); c=0; while read w pid n; do [ "$pid" = "$L" ] && continue; c=$((c+1)); '
          '[ "$(' + CONNS + ')" = "$n" ] || exit 1; done < /var/tmp/.lab_workers; [ $c = 3 ]'),
      chk('DB 는 떠 있다', 'p=$(cat /var/tmp/.lab_port); ss -Hltn | grep -q "10.50.0.1:$p "')])

# 5 반쯤 닫기
INV = r'''#!/usr/bin/perl
# invd: 요청을 끝까지(상대가 보내기를 마칠 때까지) 받은 뒤에 답하는 조회 서버
use strict; use Socket;
my $port = shift;
socket(my $l, PF_INET, SOCK_STREAM, 0) or die; setsockopt($l, SOL_SOCKET, SO_REUSEADDR, 1);
bind($l, pack_sockaddr_in($port, inet_aton('10.50.0.1'))) or die "bind: $!\n"; listen($l, 16) or die;
while (1) {
  accept(my $c, $l) or next;
  my $req = ''; my $buf; while (sysread($c, $buf, 4096)) { $req .= $buf }   # 0 바이트(EOF)가 올 때까지 읽는다
  open my $t, '<', '/var/tmp/.lab_tok'; my $tok = <$t>; chomp $tok; close $t;
  if ($req =~ /^REPORT\r?\n?$/) { syswrite($c, "inventory report\nhosts=42 racks=7\nreport-id=$tok\n") } else { syswrite($c, "ERR unknown request\n") }
  close $c;
}
'''
HALF = (PRE + "ip addr add 10.50.0.1/32 dev lo; p=$(( $(rn) % 800 + 7100 )); od -An -N6 -tx1 /dev/urandom | tr -d ' \\n' > /var/tmp/.lab_tok; "
        + put('/srv/lab/invd.pl', INV) + "setsid perl /srv/lab/invd.pl $p </dev/null >/dev/null 2>&1 & " + wait_port('tcp', '$p') +
        "printf '%s\\n' \"# 자산 조회 서버 invd (10.50.0.1:$p)\" '- 요청 REPORT 한 줄을 보내면 보고서를 돌려준다' "
        "'- 요청을 다 보냈다는 신호를 받아야 답한다' '- 지금은 echo REPORT | nc 10.50.0.1 포트 가 답 없이 멈춘다고 한다' > /srv/lab/invd.txt")
b.nt('보내기를 끝냈다고 알려야 답하는 서버',
     '`/srv/lab/invd.txt` 의 조회 서버에 `REPORT` 를 보내 받은 보고서 전체를 `/tmp/report.txt` 에 저장하세요. '
     '`echo REPORT | nc 주소 포트` 는 답 없이 멈춥니다(Ctrl+C 로 끊으세요). 서버는 고치지 않습니다.',
     '서버는 상대가 보내기를 마쳤다는 신호(TCP 의 FIN, 읽는 쪽에서는 EOF)를 기다립니다. 연결 전체를 닫으면 답을 받을 수 없으니 **쓰는 쪽만** 닫아야 합니다(shutdown). '
     '`nc -h` 에서 입력이 끝난 뒤 소켓을 어떻게 할지 정하는 옵션을 찾아보세요.',
     "cat /srv/lab/invd.txt\np=$(grep -o '10.50.0.1:[0-9]*' /srv/lab/invd.txt | cut -d: -f2)\n"
     "echo REPORT | nc -N 10.50.0.1 $p > /tmp/report.txt\ncat /tmp/report.txt\n\n"
     "# -N 은 입력이 끝나면 shutdown(SHUT_WR) 으로 쓰는 쪽만 닫아 FIN 을 보내고, 받는 쪽은 열어 둔 채 답을 기다린다. "
     "이 nc 에서는 -q 0 도 입력이 끝나면 쓰는 쪽을 닫아 같은 답을 받았다. 옵션 없이 쓰면 nc 는 입력이 끝나도 연결을 그대로 둬서 서버와 서로 기다린다",
     HALF,
     [chk('보고서를 저장했다', '[ -s /tmp/report.txt ]'),
      chk('서버가 준 보고서다', 't=$(cat /var/tmp/.lab_tok); [ -n "$t" ] && grep -qx "report-id=$t" /tmp/report.txt && grep -q "^hosts=" /tmp/report.txt')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/lab/discovery.txt

# brd 뒤의 주소가 이 서브넷의 브로드캐스트 주소다
ip addr show lan0

''' + EX + '''# 그냥 보내면 Permission denied 가 난다. 주소와 포트는 위에서 읽은 값이다
echo hello-lan | nc -u -w1 10.75.0.127 9345

# -b 를 붙이면 브로드캐스트를 허용하고 보낸다
echo hello-lan | nc -u -b -w1 10.75.0.127 9345

# 리눅스는 SO_BROADCAST 를 켜지 않은 소켓이 브로드캐스트 주소로 보내는 것을 EACCES(Permission denied) 로 막는다. -b 가 그 옵션을 켠다. 브로드캐스트 프레임은 목적지 MAC ff:ff:ff:ff:ff:ff 로 나가고, 같은 서버에서 0.0.0.0 으로 기다리는 소켓도 받는다''',
    2: '''cat /srv/lab/qos.txt

''' + EX + '''# -T ef 가 DSCP 를 EF 로 표시한다. 포트는 안내문의 값이다
echo voice-test | nc -u -T ef -w1 10.50.0.1 5432

# voice-ef 의 packets 가 1 이상이면 된다
nft list table ip lab1424

# -T 는 ef·af41·cs5 같은 DSCP 이름이나 TOS 바이트 값(0xb8)을 받는다. -T 46 은 TOS 바이트를 46 으로 두어 DSCP 46 이 되지 않는다(EF 는 46 을 왼쪽으로 2비트 민 0xb8). 프로그램에서는 setsockopt(IP_TOS) 로 같은 값을 준다''',
    3: '''# perl 줄의 Local 이 받는 주소:포트, Peer 가 정해 둔 상대의 주소:포트다
ss -uanp

''' + EX + '''# -s 와 -p 로 출발 주소·포트를 그 상대와 똑같이 맞춰 보낸다. 끝의 두 값은 받는 주소와 포트다
echo metric-ok | nc -u -w1 -s 10.50.0.4 -p 7201 10.50.0.1 8345

cat /var/log/lab/metricd.log

# 출발지를 정하지 않고 보내면 커널이 그 데이터그램을 metricd 에 넘기지 않고 버린다(nstat 의 UdpNoPorts 가 오른다). UDP 소켓에 connect 하면 상태가 ESTAB 로 보이지만, TCP 처럼 상대와 주고받는 것은 없고 커널이 상대를 기억해 둘 뿐이다''',
    4: '''cat /srv/lab/alert.txt

''' + EX + '''# DB 포트로 맺은 연결을 프로세스별로 센다. 포트는 알림의 값이다
ss -Htnp state established '( dport = :5433 )' | grep -o 'pid=[0-9]*' | sort | uniq -c

# 가장 많이 쥔 pid 가 무엇인지 확인하고 멈춘다
ps -o pid,args -p 1234
kill 1234
ss -Htnp state established '( dport = :5433 )'

# 프로세스가 끝나면 커널이 그 소켓을 모두 닫는다. ss -K 로 연결만 끊으면 프로그램이 다시 연결을 열 수 있으니, 새는 원인(프로그램)을 멈추거나 고친다. ss 의 sport·dport 거르기는 따옴표로 감싼 괄호 안에 쓴다''',
    5: '''cat /srv/lab/invd.txt

''' + EX + '''# -N 은 입력이 끝나면 '보내기 끝' 을 알린다. 포트는 안내문의 값이다
echo REPORT | nc -N 10.50.0.1 7345 > /tmp/report.txt
cat /tmp/report.txt

# -N 은 입력이 끝나면 shutdown(SHUT_WR) 으로 쓰는 쪽만 닫아 FIN 을 보내고, 받는 쪽은 열어 둔 채 답을 기다린다. 옵션 없이 쓰면 nc 는 입력이 끝나도 연결을 그대로 둬서 서버와 서로 기다린다''',
})

if __name__ == '__main__':
    preview(b)
