import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 572: NAT·포트포워딩 읽기. 명세: docs/specs/spec_gap_set572.md
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none). 2026-12-17: 샘플 출력 읽기를 실제 상태 읽기로 바꿨다. setup 이 nat 규칙을 넣고 lo 주소로 접속을 일으켜 conntrack 항목을 만든다.
# 바깥 손님은 lo 주소(203.0.113.x)로 흉내 내므로 5·6번의 DNAT 는 PREROUTING 과 같은 규칙을 nat OUTPUT 에도 둔다(이 서버 안에서 나간 연결은 PREROUTING 을 지나지 않음).
# 3번은 컨테이너의 ip_forward 를 그대로 읽는다(값은 커널·도커 설정에 따라 0/1, 체크가 /proc 에서 다시 읽음). 4번은 /proc/sys 가 읽기 전용이라 sysctl 을 쓸 수 없어 설정 한 줄을 적는 원래 방식으로 둔다.
# 비교한 세트: 841(NAT 직접 넣기, conntrack 의 응답 방향 실제 목적지, nat 카운터). 여기서는 넣어 둔 규칙·연결 표를 읽고 확인만 한다.

ADDR = "ip link set lo up; for a in 203.0.113.10 192.0.2.20 192.0.2.21 192.0.2.99; do ip addr add $a/32 dev lo 2>/dev/null; done"
RULES = ("iptables -t nat -F; iptables -F; conntrack -F 2>/dev/null; "
         "iptables -t nat -A PREROUTING -d 203.0.113.10/32 -p tcp --dport 8443 -j DNAT --to-destination 192.0.2.20:443; "
         "iptables -t nat -A PREROUTING -d 203.0.113.10/32 -p tcp --dport 2222 -j DNAT --to-destination 192.0.2.21:22; "
         "iptables -t nat -A POSTROUTING -s 192.0.2.0/24 -o eth0 -j MASQUERADE")
# 이 서버 안에서 흉내 낸 바깥 손님의 연결에도 같은 포트포워딩이 걸리게 한다
LOCAL = ("iptables -t nat -A OUTPUT -d 203.0.113.10/32 -p tcp --dport 8443 -j DNAT --to-destination 192.0.2.20:443; "
         "iptables -t nat -A OUTPUT -d 203.0.113.10/32 -p tcp --dport 2222 -j DNAT --to-destination 192.0.2.21:22")
CLEAN = "rm -f /tmp/*.txt /tmp/*.log /tmp/*.conf /tmp/*.j"
def HOLD(addr, port):
    """연결을 받아 닫지 않고 쥐고 있는 서버 (ESTABLISHED 를 만들려고)"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"" + addr + "\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){push @k,$c}' >/dev/null 2>&1 &")
def SRV(addr, port):
    """접속하면 한 줄을 보내고 먼저 닫는 서버 (TIME_WAIT 를 만들려고)"""
    return ("nohup perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\"" + addr + "\",LocalPort=>" + str(port)
            + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"ok\\n\"; close $c}' >/dev/null 2>&1 &")
def KEEP(src, dst, port):
    """출발지 src 로 dst:port 에 붙어 연결을 열어 둔다"""
    return f"ip addr add {src}/32 dev lo 2>/dev/null; nohup sh -c \"sleep infinity | nc -s {src} {dst} {port}\" >/dev/null 2>&1 &"

S_RULES = CLEAN + '; ' + ADDR + '; ' + RULES
# 5: 서로 다른 두 손님이 각각 8443·2222 로 들어온 연결
S_CONN = (S_RULES + '; ' + LOCAL + '; ' + HOLD('192.0.2.20', 443) + ' ' + HOLD('192.0.2.21', 22) + ' sleep 0.5; '
          'set -- $(shuf -i 60-99 -n 2); '
          + KEEP('203.0.113.$1', '203.0.113.10', 8443) + ' ' + KEEP('203.0.113.$2', '203.0.113.10', 2222) + ' sleep 1')
# 6: 열린 연결 2~4개(ESTABLISHED) + 닫힌 연결 하나(TIME_WAIT, 120초 뒤 빠짐) + 응답 없는 연결 하나(SYN_SENT).
#    nc -w 100 로 한 출발 포트에서 오래 시도하게 두었을 때는 재전송·재시도에도 SYN_SENT 의 남은 시간(120초)이 늘지 않아 만료 뒤 십여 초 표에서 빠졌다(2026-12-17 관찰).
#    그래서 출발 포트 둘(51099, 51039)로 60초 엇갈려 2초마다 다시 시도해, 늦게 풀어도 ESTABLISHED 가 아닌 항목이 늘 하나 이상 남게 한다
S_STATE = (S_RULES + '; ' + LOCAL + '; ' + HOLD('192.0.2.20', 443) + ' ' + SRV('192.0.2.21', 22) + ' '
           'iptables -A INPUT -d 192.0.2.99 -p tcp -j DROP; sleep 0.5; '
           'for i in $(seq 1 $(shuf -i 2-4 -n 1)); do ' + KEEP('203.0.113.$((60 + i))', '203.0.113.10', 8443) + ' done; '
           'timeout 3 nc -w 2 192.0.2.21 22 </dev/null >/dev/null 2>&1; '
           'for d in 0 60; do nohup sh -c "sleep $d; while :; do nc -z -w 2 -p $((51099 - d)) 192.0.2.99 443; sleep 0.2; done" >/dev/null 2>&1 & done; sleep 1')

b = SetBuilder(572, 'NAT와 포트포워딩 읽기: MASQUERADE·DNAT·ip_forward·conntrack',
               '내부망 서버가 외부로 나가거나 외부에서 내부 서버로 들어오게 하는 NAT 장비의 설정을 읽는 연습입니다. 실습 서버에 실제로 걸려 있는 nat 규칙에서 MASQUERADE 가 적용되는 내부 대역과 포트포워딩(DNAT)의 목적지를 찾고, 패킷 전달을 켜는 ip_forward 값을 확인하고, 연결 추적(conntrack) 테이블을 직접 읽어 해석합니다.',
               'linux-net', '네트워크', 47, 832, '🔀',
               [{"title": "iptables 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "Netfilter NAT 안내", "url": "https://www.netfilter.org/documentation/HOWTO/NAT-HOWTO.html"}], 5)

# 1
b.nt('MASQUERADE 대상 대역', '이 서버를 NAT 장비로 쓰려고 nat 표에 규칙을 넣어 두었습니다. 내부 서버가 외부로 나갈 때 출발지 주소를 장비의 바깥 주소로 바꾸는 규칙이 `POSTROUTING` 체인의 `MASQUERADE` 입니다. nat 표의 규칙을 직접 보고 **이 규칙이 적용되는 출발지 대역**(`-s` 값)을 `/tmp/inside.txt` 에 저장하세요. (값만)',
     'iptables 는 기본으로 filter 표를 보여 줍니다. 표를 고르는 옵션과, 규칙을 넣을 때 쓴 형식 그대로 보여 주는 옵션을 찾아 보세요.',
     "iptables -t nat -S\niptables -t nat -S POSTROUTING | grep -- '-j MASQUERADE' | grep -o -- '-s [0-9./]*' | awk '{print $2}' > /tmp/inside.txt\ncat /tmp/inside.txt\n\n# 192.0.2.0/24. 내부 대역의 사설 주소는 외부에서 되돌아올 수 없어 장비의 바깥 주소로 바꿔 나간다. 응답이 오면 conntrack 이 기억해 둔 원래 주소로 되돌린다",
     S_RULES, [chk('저장한 값이 MASQUERADE 규칙의 출발지 대역과 같다', "v=$(iptables -t nat -S POSTROUTING | awk '/-j MASQUERADE/ {for (i = 1; i < NF; i++) if ($i == \"-s\") print $(i + 1)}' | head -1); [ -n \"$v\" ] && [ \"$(cat /tmp/inside.txt 2>/dev/null)\" = \"$v\" ]")])
# 2
b.nt('포트포워딩 목적지', '외부에서 장비의 바깥 주소 `203.0.113.10` 의 **8443** 포트로 들어온 접속은 내부의 어떤 서버·포트로 전달될까요? 이 서버의 nat 표에서 해당 `DNAT` 규칙을 찾아 **`--to-destination` 값**(`주소:포트`)을 `/tmp/fwd.txt` 에 저장하세요. (값만)',
     '포트포워딩은 들어오는 패킷의 목적지를 바꾸므로 nat 표의 `PREROUTING` 체인에 있습니다. 규칙이 여럿이니 8443 을 가진 줄을 고르세요.',
     "iptables -t nat -S PREROUTING\niptables -t nat -S PREROUTING | grep 'dport 8443' | grep -o 'to-destination [0-9.:]*' | awk '{print $2}' > /tmp/fwd.txt\ncat /tmp/fwd.txt\n\n# 192.0.2.20:443. DNAT 는 PREROUTING 에서 목적지를 바꾼다. 바깥 8443 이 내부 서버의 443 으로 가므로 바깥 포트와 내부 포트가 달라도 된다. iptables -t nat -L PREROUTING -n 으로 보면 to: 뒤에 같은 값이 나온다",
     S_RULES, [chk('저장한 값이 8443 DNAT 규칙의 목적지와 같다', "v=$(iptables -t nat -S PREROUTING | awk '/--dport 8443 / {for (i = 1; i < NF; i++) if ($i == \"--to-destination\") print $(i + 1)}' | head -1); [ -n \"$v\" ] && [ \"$(cat /tmp/fwd.txt 2>/dev/null)\" = \"$v\" ]")])
# 3
b.nt('패킷 전달(ip_forward) 값', '리눅스는 `net.ipv4.ip_forward` 가 0 이면 **자기 앞으로 온 패킷만** 처리하고, 다른 곳으로 전달하려면 1 이어야 합니다. NAT 장비로 쓰려면 먼저 이 값을 확인합니다. **이 실습 서버의** `ip_forward` 값을 직접 읽어 `/tmp/fwd_val.txt` 에 저장하세요. (숫자만)',
     '커널 매개변수는 `sysctl` 로 읽습니다. `/proc/sys/` 아래 같은 이름의 파일로도 볼 수 있습니다. 값만 남기는 옵션이 있습니다.',
     "sysctl net.ipv4.ip_forward\nsysctl -n net.ipv4.ip_forward > /tmp/fwd_val.txt\ncat /tmp/fwd_val.txt\n\n# 같은 값이 /proc/sys/net/ipv4/ip_forward 에 있다. 0 이면 이 서버는 라우터·NAT 장비로 동작하지 못한다. 포트포워딩 규칙이 있어도 패킷이 전달되지 않아 접속이 안 된다",
     CLEAN, [chk('저장한 값이 이 서버의 ip_forward 값과 같다', 'v=$(cat /proc/sys/net/ipv4/ip_forward); [ -n "$v" ] && [ "$(cat /tmp/fwd_val.txt 2>/dev/null)" = "$v" ]')])
# 4
b.nt('재부팅 후에도 유지되게 설정 적기', '`ip_forward` 를 지금 켜는 것은 `sysctl -w` 로 되지만 재부팅하면 사라집니다. 영구 설정은 `/etc/sysctl.d/` 아래 `.conf` 파일에 `키 = 값` 한 줄로 적습니다. 이 실습 서버는 `/proc/sys` 가 읽기 전용이라 커널 값을 바꿀 수 없으니 **그 파일에 들어갈 한 줄**을 `/tmp/99-forward.conf` 에 적으세요. (`ip_forward` 를 켜는 설정)',
     '`키 = 값` 한 줄입니다. 켜는 값이 무엇인지는 앞 문제의 `ip_forward` 설명을 떠올려 보세요.',
     "echo 'net.ipv4.ip_forward = 1' > /tmp/99-forward.conf\ncat /tmp/99-forward.conf\n\n# 실제 서버라면 /etc/sysctl.d/99-forward.conf 에 두고 sysctl --system 으로 적용한다. 확인은 sysctl net.ipv4.ip_forward 또는 cat /proc/sys/net/ipv4/ip_forward 다",
     CLEAN, joined('/tmp/99-forward.conf', [chk('ip_forward 를 켜는 설정을 한 줄만 적었다', '[ "$(grep -Ec "^[[:space:]]*net[./]ipv4[./]ip_forward[[:space:]]*=" /tmp/99-forward.conf)" = 1 ] && grep -Eq "^net\\.ipv4\\.ip_forward[[:space:]]*=[[:space:]]*1[[:space:]]*$" /tmp/99-forward.conf')]))
# 5
b.nt('연결 추적 줄 읽기', '바깥 손님 두 명이 장비의 바깥 주소 `203.0.113.10` 으로 접속해 지금 연결이 열려 있습니다. 한 명은 8443(웹), 다른 한 명은 2222(ssh) 포트포워딩을 탔습니다. 연결 추적 표(conntrack)의 한 줄은 **원래 방향**(`src dst sport dport`)과 **응답 방향**(두 번째 `src dst ...`)을 함께 보여 줍니다. 표를 직접 보고 **8443 으로 들어온 연결을 시작한 손님의 주소**(그 줄의 첫 `src=` 값)를 `/tmp/client.txt` 에 저장하세요. (주소만)\n\n이 실습은 바깥 손님을 이 서버의 lo 주소로 흉내 내므로, 같은 포트포워딩 규칙을 nat 표의 `OUTPUT` 에도 넣어 두었습니다.',
     '연결 추적 표를 보는 도구는 `conntrack` 입니다. 원래 방향의 `dport=8443` 인 줄을 고르고, 한 줄에 `src=` 가 두 번 나오니 앞의 것을 고르세요.',
     "conntrack -L\nconntrack -L 2>/dev/null | grep 'dport=8443 ' | grep -o 'src=[0-9.]*' | head -1 | cut -d= -f2 > /tmp/client.txt\ncat /tmp/client.txt\n\n# 응답 방향의 dst 도 같은 손님이다. 응답 방향의 src(192.0.2.20)가 실제 내부 서버이고, 원래 방향의 dst(203.0.113.10)는 손님이 접속한 NAT 장비의 바깥 주소다",
     S_CONN, [chk('저장한 주소가 8443 연결을 시작한 손님이다', "c=$(conntrack -L 2>/dev/null | grep 'dport=8443 ' | grep -o 'src=[0-9.]*' | head -1 | cut -d= -f2); [ -n \"$c\" ] && [ \"$(tr -d ' \\n' < /tmp/client.txt 2>/dev/null)\" = \"$c\" ]")])
# 6
b.nt('연결 상태 집계', '이 서버의 연결 추적 표에는 열려 있는 연결과 응답을 못 받은 연결이 섞여 있습니다(막 닫힌 연결도 잠시 남아 있다가 빠집니다). 표를 직접 보고 **상태가 `ESTABLISHED` 인 연결이 몇 개**인지 세어 숫자만 `/tmp/est.txt` 에 저장하세요. 연결 추적 테이블이 가득 차는 장애에서는 상태별 개수가 첫 단서가 됩니다.',
     '`conntrack` 으로 표를 본 뒤, 특정 단어가 포함된 줄의 개수를 세는 옵션을 찾아 보세요. 표 전체 줄 수와는 다릅니다.',
     "conntrack -L\nconntrack -L 2>/dev/null | grep -c ESTABLISHED > /tmp/est.txt\ncat /tmp/est.txt\n\n# 나머지는 SYN_SENT [UNREPLIED](응답 없는 연결, 계속 다시 시도해 남아 있다)이고, 빨리 풀면 TIME_WAIT(막 닫힌 연결)도 보인다. TIME_WAIT 항목은 nf_conntrack_tcp_timeout_time_wait(이 서버 120초)가 지나면 표에서 빠진다. 테이블이 가득 차면 새 연결이 버려진다(nf_conntrack: table full, dropping packet). 전체 개수는 conntrack -C 로 센다",
     S_STATE, [chk('저장한 값이 지금 ESTABLISHED 연결 수와 같다', "n=$(conntrack -L 2>/dev/null | grep -c ESTABLISHED); [ \"$n\" -ge 1 ] && [ \"$(tr -d ' \\n' < /tmp/est.txt 2>/dev/null)\" = \"$n\" ]")])
# 7
b.choice('포트포워딩이 안 되는 원인', '외부에서 8443 으로 접속하면 내부 서버(192.0.2.20)의 로그에는 접속이 찍히는데 클라이언트는 응답을 받지 못합니다. 내부 서버의 기본 게이트웨이는 NAT 장비가 아닌 다른 라우터입니다. 가장 알맞은 원인은?', '응답 패킷이 어느 길로 돌아가는지 따라가 보세요.',
         ["응답이 NAT 장비를 거치지 않아 주소가 되돌려지지 않는다", "NAT 장비가 요청 패킷에 DNAT 규칙을 적용하지 못해 엉뚱한 곳으로 보냈다", "내부 서버가 요청을 받지 못해 응답을 만들지 않았다", "클라이언트가 포트 번호를 잘못 알아 다른 서비스로 접속하고 있다"], 0,
         '요청은 NAT 장비에서 목적지가 변환되어 내부 서버에 도달했습니다(서버 로그에 찍힘). 그런데 응답이 다른 게이트웨이로 나가면 출발지가 내부 주소 그대로라 클라이언트가 모르는 주소의 응답으로 버립니다. 내부 서버의 게이트웨이를 NAT 장비로 하거나 출발지도 함께 변환(SNAT·MASQUERADE)해야 합니다.')
# 8
b.choice('PREROUTING 과 POSTROUTING', '`DNAT` 규칙은 PREROUTING 체인에, `MASQUERADE` 규칙은 POSTROUTING 체인에 둡니다. 이렇게 나뉘는 이유로 가장 알맞은 것은?', '라우팅 결정이 패킷 경로의 어느 지점에서 일어나는지 생각해 보세요.',
         ["목적지는 라우팅 결정 전에, 출발지는 나가기 직전에 바꾸기 때문이다", "두 체인은 처리 속도를 고르게 나누려고 들어오는 패킷과 나가는 패킷에 번갈아 쓰는 것이다", "출발지 변환은 서버로 들어오는 패킷에만 적용되므로 라우팅이 끝난 뒤 다시 걸러야 하기 때문이다", "DNAT 와 MASQUERADE 는 서로 충돌해서 커널이 같은 체인에 둘 수 없게 막는 규칙이라서다"], 0,
         '목적지를 바꾸면 그 결과로 어디로 보낼지(라우팅)가 달라지므로 라우팅 결정 전인 PREROUTING 에서 바꿉니다. 출발지는 나가는 인터페이스가 정해진 뒤 나가기 직전인 POSTROUTING 에서 바꾸는 것이 자연스럽습니다.')
# 9
b.fill('MASQUERADE 를 두는 체인', '내부망(192.0.2.0/24)이 바깥 인터페이스 `eth0` 로 나갈 때 출발지를 장비 주소로 바꾸는 규칙입니다. 빈칸에 들어갈 체인 이름을 채우세요.', '패킷이 나가기 직전에 거치는 체인입니다.',
       'iptables -t nat -A {0} -s 192.0.2.0/24 -o eth0 -j MASQUERADE', ['POSTROUTING', 'PREROUTING', 'INPUT', 'FORWARD'], [0],
       '`-o eth0`(나가는 인터페이스)는 라우팅이 끝난 뒤에야 정해지므로 PREROUTING 에서는 쓸 수 없고, MASQUERADE 는 POSTROUTING 에서만 쓸 수 있는 타깃입니다. INPUT 은 장비 자신에게 오는 패킷용, FORWARD 는 nat 테이블에 없는 체인입니다.')
# 10
b.order('포트포워딩된 패킷의 이동 순서', '외부 클라이언트가 NAT 장비의 바깥 주소로 보낸 패킷이 내부 서버에 도착하기까지 장비 안에서 거치는 처리를 순서대로 놓으세요.', '주소를 바꾸는 시점과 허용 여부를 판단하는 시점의 선후를 생각해 보세요.',
        ['PREROUTING 에서 목적지 주소를 변환한다(DNAT)', 'FORWARD 체인에서 허용 여부를 판단한다', 'POSTROUTING 에서 필요하면 출발지를 변환한다', '패킷이 NAT 장비의 바깥 인터페이스로 도착한다'], [3, 0, 1, 2],
        '들어온 패킷은 먼저 PREROUTING 에서 목적지가 변환되고, 새 목적지를 보고 라우팅 결정이 내려져 FORWARD 에서 허용 여부를 따진 뒤, 나가기 직전 POSTROUTING 에서 출발지 변환이 필요하면 적용됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 8443 으로 들어온 연결의 줄만 본다
conntrack -L 2>/dev/null | grep 'dport=8443'

''' + EX + '''# 그 줄의 첫 src= 값이 손님의 주소다
echo 203.0.113.71 > /tmp/client.txt

# 응답 방향의 dst 도 같은 손님이다. 응답 방향의 src(192.0.2.20)가 실제 내부 서버이고, 원래 방향의 dst(203.0.113.10)는 손님이 접속한 NAT 장비의 바깥 주소다''',
})

if __name__ == '__main__':
    preview(b)
