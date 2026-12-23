import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1134: 네트워크 단원 68(ip·ss·tc 도구 다루기) 실습 4 — 실습 4개(퀴즈 없음). 단원 68 은 실습 29.7%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 587(ip·ss 실전 점검), 998(주소 라벨·수명·scope, proto static 경로만 지우기, unreachable), 565·980(TCP 상태·백로그),
#   982(ss -ti·손실), 842(netem)·988(tbf·htb·hashlimit), 759(출력 읽기), 434(ss 퀴즈: 상태·포트 필터), 409(ip rule 퀴즈: 순서·기본 규칙),
#   843(정책 라우팅: from 출발지 → 표 100, blackhole), 844(막힌 정책 라우팅 고치기), 987(경로 MTU), 1130(이름 해석, 단원 83).
#   겹치지 않게: ss -K 로 서버를 살려 둔 채 한 주소의 연결만 끊기, ip route save 바이너리 백업을 ip route restore 로 되살리기,
#   출발지가 아닌 ipproto·dport·to 로 고르는 규칙, uidrange 규칙과 규칙 순서(pref)를 다룬다. 843 의 from 규칙·blackhole 은 다시 묻지 않는다.
#   grep 으로 'ss -K'·'route restore'·'uidrange'·'ipproto' 는 new_sets·migrations·스냅샷 어디에도 없었다(2026-12-15).
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, --network none). 루프백만 쓴다: lo 에 출구 주소를 더 붙이고 'default dev lo src 주소' 경로로
#   회선을 흉내 낸다. 바깥 주소로 nc 를 걸면 SYN-SENT 소켓의 출발 주소(ss)로 어느 표를 탔는지 보인다(실측). tc 동작(act_gact)·flower 는 클라우드 커널에 없어 쓰지 않았다.
#   ss -K 는 커널의 CONFIG_INET_DIAG_DESTROY 가 필요하다(클라우드 검증 커널에서 동작 확인). 운영 커널에서도 배포 전 확인한다.
#   PID 1 이 sleep 이라 죽은 프로세스는 좀비로 남는다: 살아 있는지는 /proc/PID/stat 의 상태(Z 아님)로 본다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

D = '/srv/net'
CLEAN = (f"[ -f /var/tmp/.lab_pids ] && kill $(cat /var/tmp/.lab_pids) 2>/dev/null; rm -rf {D} /var/tmp/.lab_*; mkdir -p {D}; "
         "ip rule show | sed -n 's/^\\([0-9]*\\):.*/\\1/p' | while read p; do if [ \"$p\" -gt 0 ] && [ \"$p\" -lt 32766 ]; then ip rule del pref \"$p\"; fi; done; "
         "for t in 100 300 310 320 main; do ip route flush table $t 2>/dev/null; done; ip -4 addr flush dev lo scope global; "
         "r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); ")

b = SetBuilder(1134, 'ip·ss 손연습 2: 한 주소의 연결만 끊기(ss -K), 경로 표 백업 되살리기, 포트로 고르는 정책 라우팅, 사용자별 경로와 규칙 순서',
               '서버를 다시 켜지 않고 한 클라이언트 주소의 연결만 ss -K 로 끊고, ip route save 로 떠 둔 바이너리 백업으로 경로 표를 되살립니다. '
               '출발지가 아니라 프로토콜·목적지 포트·사용자로 고르는 ip rule 을 넣고, 이미 있는 규칙과의 순서(pref)를 맞춥니다.',
               'linux-net', '네트워크', 68, 0, '🔀',
               [{"title": "ss(8): -K, --kill", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"},
                {"title": "ip-route(8): save, restore", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"},
                {"title": "ip-rule(8): ipproto, dport, uidrange", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}], 1134)
b.use_case = '연결을 붙잡고 놓지 않는 클라이언트만 끊거나, 실수로 지운 경로 표를 백업에서 되살리거나, 특정 포트·사용자의 트래픽만 다른 회선으로 보낼 때 써요.'

# 1 ss -K
S1 = CLEAN + r'''P=$((15000 + r % 900)); B=127.0.0.$((21 + r / 7 % 30)); NB=$((12 + r % 7))
perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(LocalAddr=>"127.0.0.1",LocalPort=>shift,Listen=>128,ReuseAddr=>1) or die; while($c=$s->accept){push @k,$c}' $P >/dev/null 2>&1 &
echo $! >> /var/tmp/.lab_pids
i=0; while [ $i -lt 30 ] && ! ss -Hltn "sport = :$P" | grep -q .; do sleep 0.1; i=$((i+1)); done
cl() { perl -MIO::Socket::INET -e '($p,$a,$n)=@ARGV; for(1..$n){push @s, IO::Socket::INET->new(PeerAddr=>"127.0.0.1",PeerPort=>$p,LocalAddr=>$a) or die} sleep 3600' $P $1 $2 >/dev/null 2>&1 & echo $! >> /var/tmp/.lab_pids; }
G=0; for a in 11 12 13 14; do n=$((2 + (r / a) % 3)); cl 127.0.0.$a $n; G=$((G + n)); done
cl $B $NB; echo $! > /var/tmp/.lab_badpid
i=0; while [ $i -lt 50 ] && [ "$(ss -Htn state established "( sport = :$P )" | grep -c .)" != $((G + NB)) ]; do sleep 0.1; i=$((i+1)); done
echo "$B $G $P" > /var/tmp/.lab_k1
printf '프록시 포트: %s\n' $P > /srv/net/task1.txt'''

KB = "set -- $(cat /var/tmp/.lab_k1); "
b.nt('한 클라이언트 주소가 붙잡은 연결만 끊기',
     f'이 서버의 프록시(포트는 `{D}/task1.txt`)가 연결을 더 받지 못할 만큼 붙잡혀 있습니다. 클라이언트 주소 하나가 연결을 잔뜩 열어 두고 놓지 않기 때문입니다.\n\n'
     '**연결을 가장 많이 잡은 클라이언트 주소를 찾아, 그 주소의 연결만 서버 쪽에서 끊으세요.**\n\n'
     '- 프록시를 다시 켜면 다른 클라이언트의 연결까지 끊깁니다. 프록시 프로세스는 그대로 둡니다.\n'
     '- 클라이언트는 다른 서버에 있다고 생각하세요(이 실습에서는 같은 장비의 `127.0.0.x` 주소로 흉내 냈습니다). 클라이언트 프로세스는 죽이지 않습니다.',
     '`ss -tn state established "( sport = :포트 )"` 로 이 포트에 붙은 연결을 보고, 상대 주소 칸을 잘라 `sort | uniq -c` 로 셉니다. '
     '`ss -K` 는 필터에 맞는 소켓을 커널에서 바로 닫습니다(root 권한과 커널 지원이 필요합니다). 같은 필터에 `dst 주소` 를 더해 그 주소만 고릅니다.',
     f"P=$(sed -n 's/^프록시 포트: //p' {D}/task1.txt)\n"
     "ss -Htn state established \"( sport = :$P )\" | awk '{print $4}' | sed 's/:[0-9]*$//' | sort | uniq -c | sort -rn\n"
     "bad=$(ss -Htn state established \"( sport = :$P )\" | awk '{print $4}' | sed 's/:[0-9]*$//' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')\n"
     "ss -K -tn state established \"( sport = :$P )\" dst $bad\n"
     "ss -tn state established \"( sport = :$P )\"\n\n"
     "# ss -K 는 맞은 소켓을 닫으면서 상대에게 RST 를 보낸다. 그래서 클라이언트 쪽 소켓도 함께 끝난다\n"
     "# 필터 없이 ss -K -t 를 치면 이 서버의 TCP 연결이 모두 끊긴다. 먼저 -K 없이 같은 필터로 목록을 보고 나서 -K 를 붙인다",
     S1,
     [chk('그 클라이언트 주소의 연결이 하나도 남지 않았다',
          KB + '[ "$(ss -Htn state established "( src $1 or dst $1 )" | grep -c .)" = 0 ]'),
      chk('프록시는 그대로이고 다른 클라이언트의 연결은 모두 남았다',
          KB + 'ss -Hltn "sport = :$3" | grep -q . && [ "$(ss -Htn state established "( sport = :$3 and not dst $1 )" | grep -c .)" = "$2" ]'),
      chk('클라이언트 프로세스는 죽이지 않았다',
          'p=$(cat /var/tmp/.lab_badpid) && [ -r /proc/$p/stat ] && [ "$(cut -d")" -f2 /proc/$p/stat | awk \'{print $1}\')" != Z ]')])

# 2 ip route save / restore
S2 = CLEAN + r'''a=$((20 + r % 60)); c=$((100 + r / 3 % 100)); m=$((5 + r % 9))
ip route add 10.$a.0.0/16 dev lo table 100
ip route add blackhole 10.$((a + 1)).0.0/16 table 100
ip route add unreachable 10.$c.1.0/24 table 100 metric $m
ip route add prohibit 172.16.$((r % 200)).0/24 table 100
ip route add 10.$c.2.0/24 dev lo table 100 mtu 1400
mkdir -p /var/backups; ip route save table 100 > /var/backups/route-table100.bin
ip route show table 100 > /var/tmp/.lab_rt100
ip route flush table 100
ip route add blackhole 10.$a.0.0/16 table 100
ip route add 10.99.0.0/16 dev lo table 100
printf '점검 전 백업: /var/backups/route-table100.bin (ip route save table 100 으로 뜬 것)\n' > /srv/net/task2.txt'''

b.nt('ip route save 백업으로 경로 표 되살리기',
     f'점검 작업 전에 경로 표 100 을 `ip route save table 100` 으로 `/var/backups/route-table100.bin` 에 떠 두었습니다. '
     '그런데 작업 스크립트가 표 100 을 비우고 엉뚱한 경로 두 줄을 넣었습니다.\n\n'
     '**표 100 을 백업한 그대로 되살리세요.** 백업에 없는 경로는 남으면 안 됩니다.',
     '백업 파일은 사람이 읽는 글이 아니라 netlink 메시지를 그대로 담은 바이너리입니다. `ip route showdump < 파일` 로 내용을 보고, `ip route restore < 파일` 로 다시 넣습니다. '
     '이미 같은 키(목적지·metric 등)의 경로가 있으면 restore 는 `File exists` 를 내고 그 줄을 건너뜁니다.',
     "ip route show table 100\nip route showdump < /var/backups/route-table100.bin\n"
     "ip route flush table 100\nip route restore < /var/backups/route-table100.bin\nip route show table 100\n\n"
     "# restore 는 백업에 든 표 번호(여기서는 100)로 되돌려 넣는다. 지금 있는 경로를 지우지는 않으므로 먼저 비운다\n"
     "# save 파일은 바이너리라 사람이 읽거나 고칠 수 없다. 사람이 고치거나 오래 보관할 설정은 ip route show 출력이나 설정 파일로 남긴다",
     S2,
     [chk('표 100 이 백업과 똑같다',
          '[ "$(ip route show table 100)" = "$(cat /var/tmp/.lab_rt100)" ]')])

# 3 ipproto·dport·to 로 고르는 규칙
S3 = CLEAN + r'''x=$((r % 200 + 20)); A=10.20.$x.11; Bs=10.30.$x.22
set -- 443 8443 9443; shift $((r % 3)); PT=$1
set -- 198.51.100 203.0.113 192.0.2; shift $((r / 3 % 3)); NET=$1
ip addr add $A/32 dev lo; ip addr add $Bs/32 dev lo
ip route add default dev lo src $A
ip route add default dev lo src $Bs table 300
echo "$A $Bs $PT $NET" > /var/tmp/.lab_k3
printf '기본 회선(main 표) 출구 주소: %s\n제휴사 전용 회선(표 300) 출구 주소: %s\n제휴사 API: %s.0/24, TCP %s\n' $A $Bs $NET $PT > /srv/net/task3.txt'''

K3 = "set -- $(cat /var/tmp/.lab_k3); "
def via3(dst, proto, port, want):
    return (K3 + f'[ "$(ip route get {dst} ipproto {proto} dport {port} 2>/dev/null | sed -n \'s/.* src \\([0-9.]*\\).*/\\1/p\' | head -1)" = "{want}" ]')

b.nt('제휴사 API 로 가는 TCP 만 전용 회선으로',
     f'이 서버에는 회선이 둘 있습니다(`{D}/task3.txt`). 제휴사 방화벽은 전용 회선의 출구 주소만 허용합니다. 표 300 에는 전용 회선으로 나가는 기본 경로가 이미 있습니다.\n\n'
     '**제휴사 API 대역의 그 TCP 포트로 가는 연결만** 표 300 을 쓰게 하는 `ip rule` 을 넣으세요. 나머지는 지금처럼 main 표(기본 회선)로 나가야 합니다.\n\n'
     '- 같은 대역이라도 다른 포트는 기본 회선\n- 같은 포트라도 UDP(예: QUIC)는 기본 회선\n- 다른 대역의 같은 포트도 기본 회선',
     '`ip rule add` 는 출발지(`from`) 말고도 목적지(`to`), 프로토콜(`ipproto tcp`), 목적지 포트(`dport`)로 고를 수 있습니다. 포트만 주면 UDP 도 걸립니다. '
     '`ip route get 주소 ipproto tcp dport 포트` 로 어느 표·출구 주소를 타는지 미리 봅니다.',
     f"cat {D}/task3.txt\nNET=$(sed -n 's/^제휴사 API: \\([0-9.]*\\)\\.0\\/24.*/\\1/p' {D}/task3.txt); PT=$(sed -n 's/^제휴사 API: .*TCP //p' {D}/task3.txt)\n"
     "ip rule add to $NET.0/24 ipproto tcp dport $PT lookup 300 pref 1000\nip rule show\n"
     "ip route get $NET.7 ipproto tcp dport $PT\nip route get $NET.7 ipproto udp dport $PT\n\n"
     "# 실제 연결도 확인한다: 응답이 없는 곳이라 SYN-SENT 로 남는 동안 ss 로 출발 주소를 본다\n"
     "(timeout 2 nc $NET.7 $PT </dev/null >/dev/null 2>&1 &); sleep 0.3; ss -tn state syn-sent\n\n"
     "# 규칙은 pref 가 작은 것부터 본다. 선택자를 여러 개 주면 모두 맞아야 그 규칙을 탄다\n"
     "# 재부팅하면 ip rule 은 사라진다. 운영에서는 쓰는 네트워크 설정 도구(NetworkManager 의 ipv4.routing-rules 등)에 같은 규칙을 적어 둔다",
     S3,
     [chk('제휴사 대역의 그 TCP 포트는 전용 회선 주소로 나간다', via3('$4.7', 'tcp', '$3', '$2')),
      chk('같은 대역의 다른 포트, 같은 포트의 UDP, 다른 대역은 기본 회선으로 나간다',
          K3 + 'o=$(echo 192.0.2 198.51.100 203.0.113 | tr " " "\\n" | grep -v "^$4$" | head -1); '
          'for q in "$4.7 tcp 22" "$4.7 udp $3" "$o.7 tcp $3"; do set -- $q $(cat /var/tmp/.lab_k3); '
          '[ "$(ip route get $1 ipproto $2 dport $3 2>/dev/null | sed -n \'s/.* src \\([0-9.]*\\).*/\\1/p\' | head -1)" = "$4" ] || exit 1; done'),
      chk('실제 TCP 연결이 전용 회선 주소에서 출발한다',
          K3 + 'timeout 2 nc $4.7 $3 </dev/null >/dev/null 2>&1 & sleep 0.4; ss -Htn state syn-sent "( dport = :$3 )" dst $4.7 | grep -q " $2:"; s=$?; wait; exit $s')])

# 4 uidrange 와 규칙 순서
S4 = CLEAN + r'''x=$((r % 200 + 20)); A=10.20.$x.11; C=10.40.$x.33; Dd=10.50.$x.44
set -- backup list irc; shift $((r % 3)); U=$1
ip addr add $A/32 dev lo; ip addr add $C/32 dev lo; ip addr add $Dd/32 dev lo
ip route add default dev lo src $A
ip route add default dev lo src $C table 320
ip route add default dev lo src $Dd table 310
ip rule add ipproto tcp dport 873 lookup 320 pref 1000
echo "$A $C $Dd $(id -u $U) $U" > /var/tmp/.lab_k4
printf '백업 계정: %s\n백업망(표 310) 출구 주소: %s\nrsync 전용 회선(표 320) 출구 주소: %s\n기본 회선(main) 출구 주소: %s\n' $U $Dd $C $A > /srv/net/task4.txt'''

K4 = "set -- $(cat /var/tmp/.lab_k4); "
def via4(uid, port, want, proto='tcp'):
    return (f'[ "$(ip route get 198.18.0.9 uid {uid} ipproto {proto} dport {port} 2>/dev/null | sed -n \'s/.* src \\([0-9.]*\\).*/\\1/p\' | head -1)" = "{want}" ]')

b.nt('백업 계정의 트래픽은 모두 백업망으로',
     f'백업 프로그램은 `{D}/task4.txt` 의 계정으로 돌고, 그 계정이 내는 트래픽은 **모두** 백업망(표 310)으로 나가야 합니다. 그 계정의 rsync(TCP 873)도 마찬가지입니다.\n\n'
     '그런데 이미 "모든 rsync 는 표 320 으로" 라는 규칙이 있습니다(`ip rule show`). 이 규칙은 다른 계정을 위해 그대로 둬야 합니다.\n\n'
     '**백업 계정(그 계정 하나만)의 트래픽을 표 310 으로 보내는 규칙을 넣으세요.**',
     '`ip rule add uidrange 시작-끝 lookup 표` 는 소켓을 만든 사용자의 UID 로 고릅니다. UID 는 `id -u 계정` 으로 봅니다. '
     '규칙은 pref 가 작은 것부터 보고 처음 맞은 규칙에서 멈춥니다. 확인은 `ip route get 주소 uid UID ipproto tcp dport 873` 으로 합니다.',
     f"cat {D}/task4.txt; ip rule show\nU=$(sed -n 's/^백업 계정: //p' {D}/task4.txt); id=$(id -u $U)\n"
     "ip rule add uidrange $id-$id lookup 310 pref 900\nip rule show\n"
     "ip route get 198.18.0.9 uid $id ipproto tcp dport 873\nip route get 198.18.0.9 uid 0 ipproto tcp dport 873\n"
     "(timeout 2 runuser -u $U -- nc 198.18.0.9 873 </dev/null >/dev/null 2>&1 &); sleep 0.3; ss -tn state syn-sent\n\n"
     "# pref 를 주지 않으면 ip rule add 는 지금 있는 가장 앞 규칙(0 제외)보다 1 작은 번호를 쓴다. 순서가 중요하면 pref 를 직접 적는다\n"
     "# uidrange 는 그 사용자가 만든 소켓에만 걸린다. 그 사용자의 요청을 대신 처리하는 다른 데몬(root 로 도는 프록시 등)의 트래픽은 걸리지 않는다",
     S4,
     [chk('백업 계정의 rsync 와 다른 연결(UDP 포함)이 백업망 주소로 나간다', K4 + via4('$4', '873', '$3') + ' && ' + via4('$4', '443', '$3') + ' && ' + via4('$4', '53', '$3', 'udp')),
      chk('다른 계정은 그대로다(rsync 는 표 320, 그 밖은 기본 회선)',
          K4 + via4('0', '873', '$2') + ' && ' + via4('$(($4 - 1))', '873', '$2') + ' && ' + via4('$(($4 + 1))', '443', '$1')),
      chk('rsync 규칙(pref 1000)은 지우지 않았다',
          'ip rule show pref 1000 | grep -q "ipproto tcp dport 873 lookup 320"'),
      chk('백업 계정으로 낸 실제 연결이 백업망 주소에서 출발한다',
          K4 + 'timeout 2 runuser -u $5 -- nc 198.18.0.9 873 </dev/null >/dev/null 2>&1 & sleep 0.4; ss -Htn state syn-sent "( dport = :873 )" dst 198.18.0.9 | grep -q " $3:"; s=$?; wait; exit $s')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/net/task1.txt

''' + EX + '''# 이 포트에 붙은 연결을 본다. 넷째 칸이 클라이언트 주소다
ss -tn state established '( sport = :15230 )'

# 클라이언트 주소별로 센다 (콜론 앞까지 잘라 같은 것끼리)
ss -Htn state established '( sport = :15230 )' | awk '{print $4}' | cut -d: -f1 | sort | uniq -c

# 가장 많은 주소만 dst 로 골라 끊는다. 먼저 -K 없이 같은 조건으로 목록을 확인하면 안전하다
ss -K -tn state established '( sport = :15230 )' dst 127.0.0.35
ss -tn state established '( sport = :15230 )'

# ss -K 는 맞은 소켓을 닫으면서 상대에게 RST 를 보낸다. 그래서 클라이언트 쪽 소켓도 함께 끝난다. 필터 없이 ss -K -t 를 치면 이 서버의 TCP 연결이 모두 끊긴다''',
    3: '''cat /srv/net/task3.txt

''' + EX + '''# 안내문의 대역과 TCP 포트를 넣어 규칙을 만든다. to 는 목적지, dport 는 목적지 포트, lookup 은 볼 표다
ip rule add to 198.51.100.0/24 ipproto tcp dport 8443 lookup 300 pref 1000
ip rule show

# TCP 는 전용 회선 주소로, UDP 는 기본 회선 주소로 나가는지 src 를 본다
ip route get 198.51.100.7 ipproto tcp dport 8443
ip route get 198.51.100.7 ipproto udp dport 8443

# 규칙은 pref 가 작은 것부터 본다. 선택자를 여러 개 주면 모두 맞아야 그 규칙을 탄다. 재부팅하면 ip rule 은 사라진다. 운영에서는 쓰는 네트워크 설정 도구(NetworkManager 의 ipv4.routing-rules 등)에 같은 규칙을 적어 둔다''',
    4: '''cat /srv/net/task4.txt
ip rule show

''' + EX + '''# 안내문의 계정이 몇 번 사용자인지 본다
id -u backup

# 그 번호 하나만 고르는 규칙을, 이미 있는 rsync 규칙(1000)보다 작은 pref 로 넣는다
ip rule add uidrange 34-34 lookup 310 pref 900
ip rule show

# 백업 계정은 백업망, root 는 rsync 회선으로 나가는지 src 를 본다
ip route get 198.18.0.9 uid 34 ipproto tcp dport 873
ip route get 198.18.0.9 uid 0 ipproto tcp dport 873

# pref 를 주지 않으면 ip rule add 는 지금 있는 가장 앞 규칙(0 제외)보다 1 작은 번호를 쓴다. 순서가 중요하면 pref 를 직접 적는다. uidrange 는 그 사용자가 만든 소켓에만 걸린다. 그 사용자의 요청을 대신 처리하는 다른 데몬(root 로 도는 프록시 등)의 트래픽은 걸리지 않는다''',
})

if __name__ == '__main__':
    preview(b)
