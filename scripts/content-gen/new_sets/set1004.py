import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1004: 리눅스 단원 59(권한·진단·커널 설정 읽기) 쉬운 실습 — 퀴즈 429(tcpdump 필터 읽기) 뒤, 실습 517 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 428(strace)·429(tcpdump) 퀴즈 뒤에 실습이 없었다. strace 는 이미지에 없고, tcpdump 는 linux-net 이미지에 있다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md): lo 에서 setup 이 직접 트래픽을 만들며 캡처해
#   /srv/cap/day.pcap 을 남긴다(ping, nc 로 TCP 연결·거부, UDP 보내기). 값(주소·횟수·포트)은 실행마다 무작위다.
# 비교한 세트: 574(캡처 명령 적기, linux), 429(퀴즈). 실제로 tcpdump 를 돌리는 실습은 이것이 처음이다.
# 새 각도: 캡처 파일을 -r 로 읽으며 필터로 좁히기 — ICMP 종류(echo 만), 목적지 포트, 패킷 길이(greater), TCP 플래그(RST), 필터로 걸러 새 파일 쓰기(-w).
# 정답은 setup 이 /var/tmp/.lab_answer 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다.

# 트래픽: 8080 에 TCP 한 번(대화), H 로 ping N 번, 127.0.0.53:53 으로 UDP Q 번(받는 쪽이 없어 ICMP 도달 불가가 돌아온다),
#   P 로 작은 UDP, C 로 TCP 연결 시도(닫힌 포트라 RST), B 로 1200바이트 UDP, B+1 로 작은 UDP
GEN = r'''r(){ od -An -tu2 -N2 /dev/urandom | tr -d ' '; }
ip link set lo up; pkill -x tcpdump; pkill -f '^nc -l 127.0.0.1 8080'; rm -rf /srv/cap /tmp/*.txt /tmp/*.pcap /var/tmp/.lab_answer; mkdir -p /srv/cap
H=127.0.0.$(( $(r) % 200 + 20 )); N=$(( $(r) % 4 + 2 )); Q=$(( $(r) % 4 + 2 )); P=$(( $(r) % 900 + 5100 )); C=$(( $(r) % 900 + 7100 )); B=$(( $(r) % 900 + 6100 ))
setsid tcpdump -i lo -U -nn -w /srv/cap/day.pcap </dev/null >/dev/null 2>&1 &
sleep 1
setsid timeout 5 nc -l 127.0.0.1 8080 </dev/null >/dev/null 2>&1 & sleep 0.3; echo hello | nc -N 127.0.0.1 8080
ping -c $N -i 0.2 -q $H >/dev/null
i=0; while [ $i -lt $Q ]; do echo q | timeout 2 nc -u -w1 127.0.0.53 53 >/dev/null 2>&1 & i=$((i+1)); done
echo data | timeout 2 nc -u -w1 127.0.0.1 $P >/dev/null 2>&1 &
nc -z -w1 127.0.0.1 $C
head -c 1200 /dev/zero | timeout 2 nc -u -w1 127.0.0.1 $B >/dev/null 2>&1 &
echo small | timeout 2 nc -u -w1 127.0.0.1 $((B+1)) >/dev/null 2>&1 &
sleep 2.5; pkill -x tcpdump; sleep 0.5
printf '%s %s\n%s\n%s\n%s\n' $H $N $Q $B $C > /var/tmp/.lab_answer'''

def ans(line):
    return f"sed -n {line}p /var/tmp/.lab_answer"

def same(f, line):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" " " < ' + f + ' | sed "s/^ //; s/ $//")" = "$(' + ans(line) + ')" ]'

RD = "tcpdump -nn -r /srv/cap/day.pcap"

b = SetBuilder(1004, 'tcpdump 필터로 캡처 읽기: ping 만 고르기, DNS 질의 세기, 큰 패킷, 연결을 거부한 포트, 필요한 것만 새 파일로',
               '앞 퀴즈에서 본 tcpdump 필터를 실제 캡처 파일에 써 봅니다. 이 실습의 컴퓨터 안에서 오간 패킷을 담은 `/srv/cap/day.pcap` 을 `-r` 로 읽으며, ICMP 종류·포트·길이·TCP 플래그로 좁혀 답을 찾고, 필요한 패킷만 새 파일로 걸러 냅니다.',
               'linux-net', '리눅스', 59, 0, '🦈',
               [{"title": "tcpdump(1)", "url": "https://www.tcpdump.org/manpages/tcpdump.1.html"}, {"title": "pcap-filter(7)", "url": "https://www.tcpdump.org/manpages/pcap-filter.7.html"}], 1004)
b.use_case = '장애 때 떠 둔 캡처 파일에서 필요한 패킷만 골라 원인을 찾거나, 다른 팀에 넘길 캡처를 작게 줄일 때 써요.'

# 1
b.nt('ping 요청만 고르기',
     f'`/srv/cap/day.pcap` 에는 ping(ICMP echo 요청)과 그 답장, 그리고 다른 ICMP(도달 불가)가 섞여 있습니다. ping 요청을 받은 주소와 요청 횟수를 `주소 횟수` 꼴로 `/tmp/ping.txt` 에 쓰세요(예: `127.0.0.9 4`).',
     '`icmp` 만 쓰면 답장과 도달 불가까지 나옵니다. ICMP 의 종류 필드로 echo 요청만 고를 수 있습니다. 읽을 때는 `-nn -r 파일` 을 씁니다.',
     f"{RD} icmp\n{RD} 'icmp[icmptype] == icmp-echo'\n{RD} 'icmp[icmptype] == icmp-echo' 2>/dev/null | awk '{{print $5}}' | tr -d : | sort | uniq -c\n{RD} 'icmp[icmptype] == icmp-echo' 2>/dev/null | awk '{{print $5}}' | tr -d : | sort | uniq -c | awk '{{print $2, $1}}' > /tmp/ping.txt\n\n# icmp[icmptype] 는 ICMP 머리의 첫 바이트(종류)다. icmp-echo(8)는 요청, icmp-echoreply(0)는 답장이다",
     GEN,
     [chk('/tmp/ping.txt 에 주소와 횟수를 썼다', '[ -s /tmp/ping.txt ]'),
      chk('ping 요청을 받은 주소와 횟수가 맞다', same('/tmp/ping.txt', 1))])

# 2
b.nt('DNS 질의 세기',
     f'캡처에서 DNS 서버 `127.0.0.53` 의 53번 포트로 보낸 UDP 질의가 몇 개인지 세어 숫자만 `/tmp/dns.txt` 에 쓰세요. 서버가 돌려준 ICMP 패킷은 세지 않습니다.',
     '주소로만 고르면 그 주소가 보낸 ICMP 도 함께 걸립니다. 프로토콜과 목적지 포트로 좁히세요. 세는 것은 `wc -l` 로 됩니다.',
     f"{RD} host 127.0.0.53\n{RD} 'udp and dst port 53' 2>/dev/null | wc -l > /tmp/dns.txt\ncat /tmp/dns.txt\n\n# 받는 프로그램이 없는 UDP 포트로 보내면 'port unreachable' ICMP 가 돌아온다. DNS 서버가 죽었을 때 캡처에 보이는 모습이 이렇다",
     GEN,
     [chk('/tmp/dns.txt 에 숫자를 썼다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/dns.txt'),
      chk('DNS 질의 개수가 맞다', same('/tmp/dns.txt', 2))])

# 3
b.nt('큰 UDP 패킷 찾기',
     f'캡처에 1000바이트가 넘는 UDP 패킷이 하나 있습니다. 그 패킷의 목적지 포트 번호만 `/tmp/big.txt` 에 쓰세요.',
     '패킷 길이로 고르는 필터 낱말이 있습니다(less 의 반대). 프로토콜도 함께 걸어 두세요.',
     f"{RD} 'udp and greater 1000'\n{RD} 'udp and greater 1000' 2>/dev/null | awk '{{print $5}}' | sed 's/.*\\.//; s/://' > /tmp/big.txt\ncat /tmp/big.txt\n\n# greater N 은 len >= N 과 같다. MTU 를 넘는 패킷이나 큰 응답을 찾을 때 쓴다",
     GEN,
     [chk('/tmp/big.txt 에 숫자를 썼다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/big.txt'),
      chk('큰 패킷의 목적지 포트가 맞다', same('/tmp/big.txt', 3))])

# 4
b.nt('연결을 거부한 포트 찾기',
     f'캡처에서 누군가 TCP 로 연결하려다 거부당했습니다(받는 프로그램이 없는 포트). 거부한 쪽의 포트 번호만 `/tmp/refused.txt` 에 쓰세요.',
     '닫힌 포트는 SYN 에 RST 로 답합니다. TCP 플래그로 고르는 필터를 쓰세요. RST 를 보낸 쪽의 포트가 답입니다.',
     f"{RD} 'tcp[tcpflags] & tcp-rst != 0'\n{RD} 'tcp[tcpflags] & tcp-rst != 0' 2>/dev/null | awk '{{print $3}}' | sed 's/.*\\.//' > /tmp/refused.txt\ncat /tmp/refused.txt\n\n# 'Connection refused' 는 RST 를 받았다는 뜻이고, 시간 초과는 아무 답이 없다는 뜻이다. 캡처로 둘을 바로 가른다",
     GEN,
     [chk('/tmp/refused.txt 에 숫자를 썼다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/refused.txt'),
      chk('연결을 거부한 포트가 맞다', same('/tmp/refused.txt', 4))])

# 5
b.nt('필요한 패킷만 새 파일로',
     f'웹 팀에 8080 포트 대화만 넘기려고 합니다. `/srv/cap/day.pcap` 에서 TCP 8080 포트 패킷만 골라 `/tmp/web.pcap` 으로 저장하세요.',
     '`-r` 로 읽으면서 `-w` 로 쓰면, 필터에 맞는 패킷만 새 파일에 들어갑니다.',
     f"tcpdump -r /srv/cap/day.pcap -w /tmp/web.pcap 'tcp port 8080'\ntcpdump -nn -r /tmp/web.pcap\n\n# -w 로 쓴 파일은 사람이 읽는 글이 아니라 pcap 형식이다. Wireshark 로 열거나 다시 -r 로 읽는다",
     GEN,
     [chk('/tmp/web.pcap 이 캡처 파일이고 패킷이 있다', '[ "$(tcpdump -nn -r /tmp/web.pcap 2>/dev/null | grep -c .)" -gt 3 ]'),
      chk('8080 대화가 모두 들어 있다', '[ "$(tcpdump -nn -r /tmp/web.pcap 2>/dev/null | grep -c .)" = "$(tcpdump -nn -r /srv/cap/day.pcap "tcp port 8080" 2>/dev/null | grep -c .)" ]'),
      chk('다른 패킷은 들어 있지 않다', '[ "$(tcpdump -nn -r /tmp/web.pcap "not tcp port 8080" 2>/dev/null | grep -c .)" = 0 ]')])

b.choice('icmp 만 걸었을 때',
         '`tcpdump -nn icmp` 로 ping 횟수를 세려는데 숫자가 생각보다 많습니다. 가장 그럴듯한 까닭은?',
         'ICMP 에는 여러 종류가 있습니다.',
         ["echo 답장과 도달 불가 같은 다른 ICMP 도 함께 잡혔다", "tcpdump 가 수신과 송신 버퍼에서 같은 패킷을 두 번씩 센다", "ping 이 손실에 대비해 요청 패킷을 항상 두 번씩 보낸다", "icmp 필터가 같은 호스트와 주고받은 UDP 패킷까지 함께 고른다"], 0,
         '`icmp` 는 모든 ICMP 를 고릅니다. 요청만 세려면 `icmp[icmptype] == icmp-echo` 처럼 종류 필드로 좁힙니다.')

b.fill('RST 패킷만 고르기',
       'TCP RST 플래그가 켜진 패킷만 보려고 합니다. 빈칸을 고르세요.',
       'TCP 플래그 바이트를 읽고, 원하는 비트와 AND 합니다.',
       "tcpdump -nn 'tcp[tcpflags] & {0} != 0'",
       ['tcp-rst', 'tcp-syn', 'tcp-ack', 'icmp-echo'], [0],
       '`tcp[tcpflags] & tcp-rst != 0` 은 RST 비트가 켜진 패킷만 고릅니다. 연결 거부나 강제 종료를 찾을 때 씁니다.')

b.order('운영 서버에서 캡처하는 순서',
        '운영 서버의 문제를 tcpdump 로 확인하려고 합니다. 서버에 부담을 덜 주고 나중에 다시 볼 수 있게 하려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '화면에 바로 찍기보다 파일로 남기는 편이 다시 보기 좋습니다.',
        ['-r 로 파일을 읽으며 필터로 좁혀 원인을 찾는다', '인터페이스와 좁은 필터(-i, host·port)를 정한다', '-w 파일과 -c 개수 제한으로 캡처한다', '필요한 패킷만 -w 로 새 파일에 걸러 넘긴다'], [1, 2, 0, 3],
        '먼저 인터페이스와 필터를 좁혀 정하고, -w 로 파일에 쓰며 -c 로 개수를 제한합니다. 그 뒤 -r 로 여러 필터를 바꿔 가며 읽고, 넘길 것만 새 파일로 걸러 냅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# ICMP 만 본다. 답장(reply)과 도달 불가(unreachable)도 섞여 있다
tcpdump -nn -r /srv/cap/day.pcap icmp

''' + EX + '''# 요청(echo request)을 받은 주소는 > 뒤에 있다. 그 수를 센다
tcpdump -nn -r /srv/cap/day.pcap icmp | grep -c 'echo request'
echo '127.0.0.140 3' > /tmp/ping.txt

# 필터에서 바로 고르려면 'icmp[icmptype] == icmp-echo' 를 쓴다''',
})

if __name__ == '__main__':
    preview(b)
