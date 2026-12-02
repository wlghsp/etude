import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 880: 네트워크 단원 69(소켓·ARP·브리지·터널) 쉬운 실습. 퀴즈 466(ip(7))·467(udp(7))·468(arp(7)) 뒤에 둔다 (2026-12-02, "퀴즈로 배웠으면 실습").
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md). veth 만 쓴다(브리지·GRE 모듈은 명세 범위 밖이라 쓰지 않는다).
# 비교한 세트: 760(바인드 주소·재시작 실패·소켓 파일·대기열·/proc/net/tcp·같은 MAC 다른 IP·fdb·GRE key, 모두 샘플 읽기),
#   587(ip·ss 실전 점검: TCP LISTEN·ESTAB), 565(TCP 상태), 840~844(방화벽·NAT·tc·경로, 심화), 435(ip neighbour 퀴즈).
# 새 각도: UDP 소켓을 ss -u 로 찾고 nc -u 로 보내 보기, 이웃 표에 고정 항목 넣기, 바뀐 MAC 을 replace 로 고치기, 응답 없는 이웃(FAILED) 찾기.
# 허점(받아들임): 2번은 학습자가 root 라 받은 내용 파일을 직접 쓸 수 있다. 채점은 iptables 카운터로 실제 UDP 패킷이 왔는지도 본다.

LAB = "mkdir -p /srv/lab; pkill -x nc 2>/dev/null; rm -f /srv/lab/* /tmp/*.txt; ip link set lo up"
VETH = ("ip link del eth1 2>/dev/null; ip link add eth1 type veth peer name eth1p; ip link set eth1 up; ip link set eth1p up; "
        "ip addr add 10.60.0.1/24 dev eth1")
# 무작위 UDP 포트(9100~9899) 하나와 미끼 TCP 포트 둘. 받은 내용은 /srv/lab/udp.log 에 쌓인다
UDP = (LAB + "; ip addr add 10.50.0.1/32 dev lo 2>/dev/null; "
       "p=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 800 + 9100 )); "
       "setsid sh -c \"nc -ukl 10.50.0.1 $p > /srv/lab/udp.log\" </dev/null >/dev/null 2>&1 & "
       "setsid nc -lk 10.50.0.1 8080 </dev/null >/dev/null 2>&1 & "
       "setsid nc -lk 10.50.0.1 5432 </dev/null >/dev/null 2>&1 & "
       "iptables -D INPUT -p udp -d 10.50.0.1 -j ACCEPT 2>/dev/null; iptables -I INPUT -p udp -d 10.50.0.1 -j ACCEPT; "
       "for i in 1 2 3 4 5 6 7 8 9 10; do ss -Huln | grep -q '10.50.0.1:' && break; sleep 0.2; done")
UPORT = "ss -Hulnp | awk '$4 ~ /^10\\.50\\.0\\.1:/{sub(/.*:/, \"\", $4); print $4}' | head -1"

b = SetBuilder(880, '소켓과 이웃 표 직접 다루기: UDP 포트 찾고 보내기, 고정 MAC, 바뀐 MAC 고치기, 응답 없는 이웃',
               '앞 퀴즈에서 읽은 UDP 소켓과 ARP 이웃 표를 직접 다뤄 봅니다. ss -u 로 열린 UDP 포트를 찾고 nc -u 로 메시지를 보내고, ip neigh 로 고정 MAC 을 넣고, 장비 교체로 바뀐 MAC 을 replace 로 고치고, 응답하지 않는 이웃을 찾습니다.',
               'linux-net', '네트워크', 69, 0, '📮',
               [{"title": "ip-neighbour(8)", "url": "https://man7.org/linux/man-pages/man8/ip-neighbour.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "udp(7)", "url": "https://man7.org/linux/man-pages/man7/udp.7.html"}], 880)
b.use_case = 'UDP 로 받는 서비스(로그 수집, DNS, 모니터링)가 정말 열려 있는지 보거나, 장비를 바꾼 뒤 MAC 이 어긋나 통신이 끊길 때 이웃 표를 고치는 데 써요.'

# 1
b.nt('열린 UDP 포트 찾기',
     '이 서버의 `10.50.0.1` 에서 UDP 로 받는 서비스 하나의 **포트 번호**를 `/tmp/udpport.txt` 에 적으세요. TCP 로 받는 포트도 몇 개 있으니 UDP 만 골라야 합니다.',
     '`ss -uln` 은 UDP(`-u`) 중 받는(`-l`) 소켓을 숫자로(`-n`) 보여 줍니다. Local Address:Port 열에서 콜론 뒤가 포트입니다.',
     "ss -uln\nss -Huln | awk '{print $4}' | sed 's/.*://' > /tmp/udpport.txt\n\n# -t 를 주면 TCP, -u 를 주면 UDP 만 나온다. UDP 는 연결이 없어 상태가 늘 UNCONN 이다",
     UDP,
     [chk('포트를 저장했다', '[ -s /tmp/udpport.txt ]'),
      chk('UDP 로 받는 포트와 같다', 'e=$(' + UPORT + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/udpport.txt)" = "$e" ]')])

# 2
b.nt('UDP 로 메시지 보내기',
     '`10.50.0.1` 에서 UDP 로 받는 서비스에 `hello-udp` 한 줄을 보내세요. 포트는 `ss -uln` 으로 찾습니다(1번과 다른 번호일 수 있어요).',
     '`nc -u 주소 포트` 가 UDP 로 보냅니다. 보내고 바로 끝나게 `-w1` 을 붙이고 `echo ... |` 로 내용을 넘기세요.',
     "ss -uln\np=$(ss -Huln | awk '{print $4}' | sed 's/.*://')\necho hello-udp | nc -u -w1 10.50.0.1 $p\n\n# 둘째 줄은 ss 가 보여 준 포트 번호만 변수에 담는다. 눈으로 읽은 번호를 직접 적어도 된다. UDP 는 연결을 맺지 않아서, 받는 쪽이 없어도 nc 는 오류 없이 끝날 수 있다. 받았는지는 받는 쪽에서 확인해야 한다",
     UDP,
     [chk('서비스가 hello-udp 를 받았다', 'grep -qx hello-udp /srv/lab/udp.log'),
      chk('UDP 패킷이 실제로 도착했다', "iptables -L INPUT -v -n -x | awk '$3==\"ACCEPT\" && $4==\"udp\" && $9==\"10.50.0.1\" {exit !($1>0)}'")])

# 3
b.nt('이웃 표에 고정 MAC 넣기',
     '`eth1` 쪽 이웃 `10.60.0.50` 의 MAC 을 `02:42:0a:3c:00:32` 로 **고정(permanent)** 항목으로 넣으세요. 고정 항목은 ARP 를 묻지 않고 늘 이 MAC 을 씁니다.',
     '`ip neigh add 주소 lladdr MAC dev 장치 nud permanent` 입니다. 넣은 뒤 `ip neigh show dev eth1` 로 PERMANENT 인지 보세요.',
     "ip neigh add 10.60.0.50 lladdr 02:42:0a:3c:00:32 dev eth1 nud permanent\nip neigh show dev eth1\n\n# ip neigh add 는 nud 를 생략해도 permanent 가 기본이지만, 뜻이 드러나게 적어 두는 편이 좋다. 커널이 ARP 로 스스로 배운 항목은 REACHABLE→STALE 로 바뀌며 다시 확인된다",
     LAB + '; ' + VETH,
     [chk('10.60.0.50 의 MAC 이 맞다', "ip neigh show 10.60.0.50 dev eth1 | grep -qi 'lladdr 02:42:0a:3c:00:32'"),
      chk('고정 항목이다', "ip neigh show 10.60.0.50 dev eth1 | grep -q PERMANENT")])

# 4
NOTICE = ("cat > /root/notice.txt <<'EOF'\n[공지] 10.60.0.254 라우터를 새 장비로 바꿨습니다.\n옛 MAC: 02:00:00:00:00:01\n새 MAC: 02:00:00:00:00:fe\nEOF")
b.nt('장비 교체로 바뀐 MAC 고치기',
     '`eth1` 쪽 `10.60.0.254` 의 고정 이웃 항목을 `/root/notice.txt` 에 적힌 **새 MAC** 으로 고치세요. 고정 항목이라 옛 MAC 이 그대로 남아 통신이 안 됩니다. 고친 뒤에도 고정 항목이어야 합니다.',
     '이미 있는 항목에 `ip neigh add` 를 하면 File exists 오류가 납니다. 있으면 바꾸고 없으면 만드는 `ip neigh replace` 를 쓰세요.',
     "cat /root/notice.txt\nip neigh replace 10.60.0.254 lladdr 02:00:00:00:00:fe dev eth1 nud permanent\nip neigh show 10.60.0.254 dev eth1\n\n# replace 대신 del 하고 다시 add 해도 된다. 고정 항목은 커널이 스스로 고치지 않는다",
     LAB + '; ' + VETH + '; ip neigh add 10.60.0.254 lladdr 02:00:00:00:00:01 dev eth1 nud permanent\n' + NOTICE,
     [chk('10.60.0.254 가 새 MAC 이다', "ip neigh show 10.60.0.254 dev eth1 | grep -qi 'lladdr 02:00:00:00:00:fe'"),
      chk('여전히 고정 항목이다', "ip neigh show 10.60.0.254 dev eth1 | grep -q PERMANENT")])

# 5: 무작위 주소 둘에 ping 해서 하나는 응답 없는 이웃(FAILED)으로, 하나는 고정 항목으로 둔다
FAILSET = (LAB + '; ' + VETH + "; "
           "a=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 100 + 100 )); "
           "ip neigh add 10.60.0.20 lladdr 02:00:00:00:00:14 dev eth1 nud permanent; "
           "ping -c1 -W1 10.60.0.$a >/dev/null 2>&1; "
           "for i in $(seq 1 20); do ip neigh show 10.60.0.$a dev eth1 | grep -q FAILED && break; sleep 0.5; done")
FAILED = "ip neigh show dev eth1 nud failed | awk '{print $1}'"
b.nt('응답 없는 이웃 찾기',
     '`eth1` 의 이웃 표에서 **ARP 를 물었는데 응답이 없었던** 주소 하나를 `/tmp/failed.txt` 에 적으세요. 그 주소로 보내는 패킷은 MAC 을 몰라 나가지 못합니다. 다른 주소로 ping 하지 말고 지금 표에서 찾으세요.',
     '`ip neigh show dev eth1` 의 끝에 있는 상태를 보세요. 응답이 없던 항목은 `FAILED` 로 나옵니다.',
     "ip neigh show dev eth1\nip neigh show dev eth1 | awk '/FAILED/{print $1}' > /tmp/failed.txt\n\n# INCOMPLETE 는 아직 묻는 중, FAILED 는 여러 번 물었는데 답이 없었다는 뜻이다. 장비가 꺼졌거나 다른 VLAN 에 있을 때 흔하다",
     FAILSET,
     [chk('주소를 저장했다', '[ -s /tmp/failed.txt ]'),
      chk('FAILED 상태인 이웃과 같다', 'e=$(' + FAILED + '); [ "$(echo "$e" | grep -c .)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/failed.txt)" = "$e" ]')])

b.choice('받는 쪽이 없는 UDP 포트로 보내면',
         '`echo hi | nc -u -w1 10.50.0.1 9999` 를 실행했는데 9999 에는 받는 프로그램이 없습니다. 보내는 쪽에서는 보통 어떻게 보일까요?',
         'UDP 는 보내기 전에 상대와 연결을 맺지 않습니다.',
         ['대개 오류 없이 끝나 보낸 쪽만 봐서는 모른다', '연결 거부(Connection refused) 오류로 바로 멈춘다', '상대 프로그램이 뜰 때까지 nc 가 계속 기다린다', '패킷이 TCP 로 바뀌어 한 번 더 보내진다'], 0,
         'UDP 는 연결이 없어서 보내기만 하고 끝납니다. 받는 쪽이 없으면 상대 커널이 ICMP 포트 도달 불가를 돌려줄 수 있지만, 그 오류는 다음 송수신 때에나 보이거나 아예 안 보입니다. 그래서 UDP 서비스는 받는 쪽(ss -uln, 로그)에서 확인합니다.')

b.fill('있으면 바꾸고 없으면 만들기',
       '이웃 항목이 이미 있든 없든 한 번에 MAC 을 맞추는 명령입니다. 빈칸에 들어갈 낱말을 고르세요.',
       '이미 있는 항목에 add 를 하면 File exists 오류가 납니다.',
       'ip neigh {0} 10.60.0.254 lladdr 02:00:00:00:00:fe dev eth1 nud permanent', ['replace', 'add', 'flush', 'show'], [0],
       '`replace` 는 항목이 있으면 바꾸고 없으면 새로 만듭니다. `add` 는 이미 있으면 실패하고, `flush` 는 항목을 지우며, `show` 는 보기만 합니다.')

if __name__ == '__main__':
    preview(b)
