import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 997: 네트워크 단원 83(이름 해석과 주소 배정) 쉬운 실습. 퀴즈 396(DHCP 동작) 뒤, 397(dnsmasq, 심화 퀴즈) 앞에 둔다 (2026-12-04, 실습 비중 보강).
# 근거: 2026-12-04 측정에서 단원 83 은 실습 15%(4세트 중 실습 1), DHCP 퀴즈 둘 뒤에 실습이 없었다. Jiho "실습 세트가 많아져야 하는건 맞음".
# 샌드박스 linux: 실습 컨테이너는 DHCP 를 받지도 주지도 않고 dnsmasq 도 없다. 그래서 현장에서 모은 파일(클라이언트 임대 파일,
#   dnsmasq 임대 표, DHCP 서버·클라이언트 로그)을 읽는 방식이다. 값(주소·MAC·시각)은 실행마다 awk 로 무작위로 만든다.
# 비교한 세트: 584:1(virsh net-dhcp-leases 에서 MAC 으로 IP, 가상화), 585(OpenStack DHCP 상황), 570(dig·resolv.conf), 396·397(퀴즈).
# 새 각도: dhclient 임대 파일의 마지막 블록에서 주소·게이트웨이, 서버 임대 표에서 먼저 끝나는 임대, 호스트 이름으로 주소 찾기,
#   DISCOVER 만 하고 주소를 못 받은 장비, DECLINE 된 충돌 주소, 허가 없는 DHCP 서버 찾기.
# 정답은 setup 이 /var/tmp/.dhcp_answer 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다.

D = "/tmp/dhcp"
PREP = "rm -rf " + D + " /tmp/*.txt /var/tmp/.dhcp_answer; mkdir -p " + D
ANS = "cat /var/tmp/.dhcp_answer 2>/dev/null"

def same(f):
    return '[ -s /var/tmp/.dhcp_answer ] && [ "$(tr -d "[:space:]" < ' + f + ')" = "$(tr -d "[:space:]" < /var/tmp/.dhcp_answer)" ]'

# awk 로 무작위 MAC·주소를 만드는 공통 함수 (mawk 도 됨)
AWKLIB = r'''function hx(){return sprintf("%02x", int(rand()*256))}
function mac(){return "52:54:00:" hx() ":" hx() ":" hx()}'''

# 1: dhclient 임대 파일. 블록 셋이 시간 순으로 쌓였고 맨 아래가 지금 쓰는 임대다
LEASES = PREP + "; awk '" + AWKLIB + r'''
BEGIN{srand(); n=3; for(i=1;i<=n;i++){ net=int(rand()*200)+10; ip="10." net ".0." int(rand()*200)+20; gw="10." net ".0.1";
  d=10+i; printf "lease {\n  interface \"eth0\";\n  fixed-address %s;\n  option subnet-mask 255.255.255.0;\n  option routers %s;\n  option dhcp-lease-time 3600;\n  option domain-name-servers %s;\n  renew %d 2026/12/%02d 02:00:00;\n  rebind %d 2026/12/%02d 02:22:30;\n  expire %d 2026/12/%02d 02:30:00;\n}\n", ip, gw, gw, (d-6)%7, d, (d-6)%7, d, (d-6)%7, d > "/tmp/dhcp/dhclient.eth0.leases";
  if(i==n) printf "%s\n%s\n", ip, gw > "/var/tmp/.dhcp_answer" } }' '''

# 2·3: dnsmasq 임대 표 (만료 epoch, MAC, IP, 호스트 이름, 클라이언트 ID)
TABLE = PREP + "; awk '" + AWKLIB + r'''
BEGIN{srand(); split("web-01 web-02 db-01 printer-3f nas-01 cam-lobby", h, " "); base=1796000000; first=""; min=0;
  for(i=1;i<=6;i++){ e=base+int(rand()*86400); ip="192.168.40." (i*17+int(rand()*10));
    printf "%d %s %s %s *\n", e, mac(), ip, h[i] > "/tmp/dhcp/dnsmasq.leases";
    if(min==0 || e<min){min=e; first=h[i]} if(h[i]=="printer-3f") pip=ip }
  print first > "/var/tmp/.dhcp_answer"; print pip > "/var/tmp/.dhcp_printer" }' '''

# 4: 서버 로그. 장비 넷 중 하나는 DISCOVER 만 반복하고 "no address available" 로 주소를 못 받는다
NOADDR = PREP + "; awk '" + AWKLIB + r'''
BEGIN{srand(); bad=int(rand()*4)+1; t=0;
  for(i=1;i<=4;i++){ m[i]=mac(); }
  for(r=1;r<=3;r++) for(i=1;i<=4;i++){ t+=int(rand()*20)+1; ts=sprintf("Dec  4 09:%02d:%02d", int(t/60)%60, t%60);
    if(i==bad){ printf "%s gw dnsmasq-dhcp[812]: DHCPDISCOVER(eth1) %s no address available\n", ts, m[i] }
    else if(r==1){ ip="10.30.0." (100+i);
      printf "%s gw dnsmasq-dhcp[812]: DHCPDISCOVER(eth1) %s\n%s gw dnsmasq-dhcp[812]: DHCPOFFER(eth1) %s %s\n%s gw dnsmasq-dhcp[812]: DHCPREQUEST(eth1) %s %s\n%s gw dnsmasq-dhcp[812]: DHCPACK(eth1) %s %s\n", ts, m[i], ts, ip, m[i], ts, ip, m[i], ts, ip, m[i] } }
  print m[bad] > "/var/tmp/.dhcp_answer" }' > /tmp/dhcp/dnsmasq.log'''

# 5: 클라이언트가 받은 주소가 이미 쓰이고 있어 DECLINE 한 기록
DECLINE = PREP + "; awk '" + AWKLIB + r'''
BEGIN{srand(); n=5; bad=int(rand()*n)+1;
  for(i=1;i<=n;i++){ ip="172.20.8." (int(rand()*40)+10+i*40); mm=mac(); ts=sprintf("Dec  4 10:%02d:%02d", i*3, int(rand()*60));
    printf "%s dhcp01 dhcpd[921]: DHCPOFFER on %s to %s via eth0\n", ts, ip, mm;
    printf "%s dhcp01 dhcpd[921]: DHCPREQUEST for %s (172.20.8.2) from %s via eth0\n", ts, ip, mm;
    printf "%s dhcp01 dhcpd[921]: DHCPACK on %s to %s via eth0\n", ts, ip, mm;
    if(i==bad){ printf "%s dhcp01 dhcpd[921]: DHCPDECLINE of %s from %s via eth0: abandoned\n", ts, ip, mm;
                printf "%s dhcp01 dhcpd[921]: Abandoning IP address %s: declined.\n", ts, ip; print ip > "/var/tmp/.dhcp_answer" } } }' > /tmp/dhcp/dhcpd.log'''

# 6: 클라이언트 로그. 정식 서버 10.10.0.1 말고 다른 서버도 OFFER 를 보냈다
ROGUE = PREP + "; awk '" + AWKLIB + r'''
BEGIN{srand(); sub3=int(rand()*200)+20; rog="192.168." sub3 ".1"; k=int(rand()*3)+1;
  for(i=1;i<=3;i++){ ts=sprintf("Dec  4 11:0%d:1%d", i, i);
    printf "%s pc-07 dhclient[1544]: DHCPDISCOVER on eth0 to 255.255.255.255 port 67 interval 3\n", ts;
    printf "%s pc-07 dhclient[1544]: DHCPOFFER of 10.10.0.%d from 10.10.0.1\n", ts, 50+i;
    if(i==k) printf "%s pc-07 dhclient[1544]: DHCPOFFER of 192.168.%d.%d from %s\n", ts, sub3, 100+i, rog;
    printf "%s pc-07 dhclient[1544]: DHCPREQUEST for 10.10.0.%d on eth0 to 255.255.255.255 port 67\n", ts, 50+i;
    printf "%s pc-07 dhclient[1544]: DHCPACK of 10.10.0.%d from 10.10.0.1\n", ts, 50+i }
  print rog > "/var/tmp/.dhcp_answer" }' > /tmp/dhcp/dhclient.log'''

b = SetBuilder(997, 'DHCP 기록 읽기: 지금 쓰는 임대, 먼저 끝나는 임대, 이름으로 주소 찾기, 주소를 못 받은 장비, 충돌 주소, 허가 없는 DHCP 서버',
               '앞 퀴즈에서 배운 DHCP 흐름(DISCOVER·OFFER·REQUEST·ACK)과 임대를 현장 기록으로 확인합니다. 클라이언트 임대 파일, dnsmasq 임대 표, DHCP 서버·클라이언트 로그를 읽어 주소·게이트웨이를 찾고, 주소를 못 받은 장비와 충돌 주소, 허가 없는 DHCP 서버를 가려냅니다. 실습 컨테이너에는 DHCP 서버가 없어 모은 파일(샘플)을 읽는 방식이고, 값은 할 때마다 바뀝니다.',
               'linux', '네트워크', 83, 0, '🏷️',
               [{"title": "dhclient.leases(5)", "url": "https://man7.org/linux/man-pages/man5/dhclient.leases.5.html"}, {"title": "dnsmasq(8)", "url": "https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html"}, {"title": "RFC 2131 DHCP", "url": "https://www.rfc-editor.org/rfc/rfc2131"}], 997)
b.use_case = '서버나 장비가 IP 를 못 받거나 이상한 주소를 받을 때, 임대 기록과 DHCP 로그로 원인(주소 고갈, 충돌, 엉뚱한 DHCP 서버)을 가려내는 데 써요.'

# 1
b.nt('지금 쓰는 임대의 주소와 게이트웨이',
     '`/tmp/dhcp/dhclient.eth0.leases` 는 이 서버의 DHCP 클라이언트가 받은 임대를 시간 순으로 쌓은 파일입니다. 지금 쓰는 임대(파일 맨 아래 블록)의 주소(`fixed-address`)를 첫 줄에, 기본 게이트웨이(`option routers`)를 둘째 줄에 적어 `/tmp/lease.txt` 로 저장하세요.',
     '`lease { ... }` 블록이 여러 개입니다. 맨 아래 블록의 `fixed-address` 와 `option routers` 줄에서 값만 뽑고, 끝의 세미콜론은 빼세요.',
     "cat /tmp/dhcp/dhclient.eth0.leases\nawk '/fixed-address/ {ip=$2} /option routers/ {gw=$3} END {print ip; print gw}' /tmp/dhcp/dhclient.eth0.leases | tr -d ';' > /tmp/lease.txt\ncat /tmp/lease.txt\n\n# dhclient 는 새 임대를 파일 끝에 덧붙인다. 그래서 마지막 블록이 지금 쓰는 임대이고, 위쪽은 지난 기록이다",
     LEASES,
     [chk('두 줄을 저장했다', '[ "$(grep -c . /tmp/lease.txt 2>/dev/null)" = 2 ]'),
      chk('마지막 임대의 주소와 게이트웨이와 같다', same('/tmp/lease.txt'))])

# 2
b.nt('가장 먼저 끝나는 임대',
     '`/tmp/dhcp/dnsmasq.leases` 는 DHCP 서버(dnsmasq)의 임대 표입니다. 한 줄이 장비 하나이고, 칸은 순서대로 만료 시각(epoch 초), MAC, IP, 호스트 이름, 클라이언트 ID 입니다. 임대가 가장 먼저 끝나는 장비의 호스트 이름을 `/tmp/first.txt` 에 적으세요.',
     '첫 칸이 숫자인 만료 시각이니 숫자로 정렬(`sort -n`)하면 맨 위가 가장 먼저 끝나는 임대입니다. 네 번째 칸이 호스트 이름입니다.',
     "cat /tmp/dhcp/dnsmasq.leases\nsort -n /tmp/dhcp/dnsmasq.leases | head -1 | awk '{print $4}' > /tmp/first.txt\ncat /tmp/first.txt\n\n# 사람이 읽는 시각으로 보려면 date -d @1796000000 처럼 바꾼다. 클라이언트는 보통 임대 시간의 절반(T1)이 지나면 갱신을 시작한다",
     TABLE,
     [chk('이름을 저장했다', '[ -s /tmp/first.txt ]'),
      chk('가장 먼저 끝나는 임대의 호스트 이름과 같다', same('/tmp/first.txt'))])

# 3
b.nt('호스트 이름으로 받은 주소 찾기',
     '같은 임대 표(`/tmp/dhcp/dnsmasq.leases`)에서 프린터 `printer-3f` 가 받은 IP 주소를 `/tmp/printer.txt` 에 적으세요. 인쇄가 안 된다는 연락을 받고 프린터 주소부터 확인하는 상황입니다.',
     '호스트 이름이 네 번째 칸에 있습니다. `awk` 로 네 번째 칸이 `printer-3f` 인 줄의 세 번째 칸을 출력하세요.',
     "awk '$4==\"printer-3f\" {print $3}' /tmp/dhcp/dnsmasq.leases > /tmp/printer.txt\ncat /tmp/printer.txt\n\n# grep printer-3f 로 줄을 찾아 눈으로 읽어도 된다. 현장 표에는 printer-3f-old 처럼 이름이 비슷한 장비가 흔해서 칸을 정확히 비교하는 편이 안전하다",
     TABLE,
     [chk('주소를 저장했다', '[ -s /tmp/printer.txt ]'),
      chk('printer-3f 의 주소와 같다', '[ "$(tr -d "[:space:]" < /tmp/printer.txt)" = "$(tr -d "[:space:]" < /var/tmp/.dhcp_printer)" ]')])

# 4
b.nt('주소를 못 받은 장비 찾기',
     '`/tmp/dhcp/dnsmasq.log` 는 DHCP 서버 로그입니다. 장비 넷 중 하나는 DISCOVER 만 되풀이하고 끝내 주소(ACK)를 받지 못했습니다. 그 장비의 MAC 주소를 `/tmp/noaddr.txt` 에 적으세요.',
     '정상 장비는 DISCOVER → OFFER → REQUEST → ACK 순서로 줄이 이어집니다. 주소를 못 받은 장비의 DISCOVER 줄 끝에는 이유가 함께 찍혀 있습니다.',
     "cat /tmp/dhcp/dnsmasq.log\ngrep 'no address available' /tmp/dhcp/dnsmasq.log | awk '{print $7}' | sort -u > /tmp/noaddr.txt\ncat /tmp/noaddr.txt\n\n# no address available 은 주소 범위(dhcp-range)가 다 찼다는 뜻이다. 오래된 임대를 정리하거나 범위를 넓히거나 임대 시간을 줄인다",
     NOADDR,
     [chk('MAC 을 저장했다', '[ -s /tmp/noaddr.txt ]'),
      chk('주소를 못 받은 장비의 MAC 과 같다', same('/tmp/noaddr.txt'))])

# 5
b.nt('충돌로 거절된 주소 찾기',
     '`/tmp/dhcp/dhcpd.log` 는 다른 DHCP 서버(ISC dhcpd)의 로그입니다. 한 클라이언트가 받은 주소를 확인해 보니 이미 누가 쓰고 있어서 그 주소를 거절(DECLINE)했습니다. 이 충돌 주소를 `/tmp/conflict.txt` 에 적으세요. 이 주소를 고정 IP 로 쓰는 장비를 찾아야 합니다.',
     '클라이언트는 받은 주소를 ARP 로 확인하고, 이미 응답하는 장비가 있으면 DHCPDECLINE 을 보냅니다. 그 줄의 `of` 뒤가 주소입니다.',
     "grep DHCPDECLINE /tmp/dhcp/dhcpd.log\ngrep DHCPDECLINE /tmp/dhcp/dhcpd.log | awk '{print $8}' > /tmp/conflict.txt\ncat /tmp/conflict.txt\n\n# 서버는 거절된 주소를 abandoned 로 표시해 한동안 다시 주지 않는다. 근본 해결은 그 주소를 고정 IP 로 쓰는 장비를 찾아 DHCP 범위 밖으로 옮기는 것이다",
     DECLINE,
     [chk('주소를 저장했다', '[ -s /tmp/conflict.txt ]'),
      chk('거절된 주소와 같다', same('/tmp/conflict.txt'))])

# 6
b.nt('허가 없는 DHCP 서버 찾기',
     'PC `pc-07` 이 가끔 엉뚱한 대역(192.168.x.x)의 주소를 제안받습니다. 이 망의 정식 DHCP 서버는 `10.10.0.1` 하나뿐입니다. `/tmp/dhcp/dhclient.log` 에서 정식 서버가 아닌데 OFFER 를 보낸 서버의 주소를 `/tmp/rogue.txt` 에 적으세요.',
     'DHCPOFFER 줄은 `DHCPOFFER of 제안한주소 from 보낸서버` 모양입니다. `from` 뒤의 서버 주소 중 `10.10.0.1` 이 아닌 것을 찾으세요.',
     "grep DHCPOFFER /tmp/dhcp/dhclient.log\ngrep DHCPOFFER /tmp/dhcp/dhclient.log | awk '{print $NF}' | sort -u | grep -vx '10.10.0.1' > /tmp/rogue.txt\ncat /tmp/rogue.txt\n\n# 누군가 연결한 공유기 같은 허가 없는 DHCP 서버다. 클라이언트는 먼저 온 OFFER 를 받으므로 가끔 잘못된 주소를 받는다. 스위치의 DHCP snooping 으로 막는다",
     ROGUE,
     [chk('서버 주소를 저장했다', '[ -s /tmp/rogue.txt ]'),
      chk('허가 없는 서버의 주소와 같다', same('/tmp/rogue.txt'))])

b.choice('no address available 이 찍힐 때',
         'DHCP 서버 로그에 `DHCPDISCOVER(eth1) 52:54:00:aa:bb:cc no address available` 이 계속 찍힙니다. 가장 먼저 볼 것은 무엇일까요?',
         '서버가 줄 주소가 없다는 뜻입니다.',
         ['주소 범위가 임대로 다 찼는지', '클라이언트의 DNS 서버 설정', '서버의 기본 게이트웨이', '클라이언트의 MTU'], 0,
         '주소 범위(dnsmasq 의 dhcp-range, dhcpd 의 range)가 임대로 다 차면 새 장비에게 줄 주소가 없습니다. 임대 표를 보고 오래된 임대를 정리하거나, 범위를 넓히거나, 임대 시간을 줄입니다.')

b.fill('임대 표를 만료 순으로 보기',
       'dnsmasq 임대 표는 첫 칸이 만료 시각(epoch 초)입니다. 가장 먼저 끝나는 임대가 맨 위에 오게 정렬하는 명령입니다. 빈칸을 고르세요.',
       '숫자로 정렬하는 옵션입니다.',
       'sort {0} /var/lib/misc/dnsmasq.leases | head -3',
       ['-n', '-r', '-u', '-k4'], [0],
       '`sort -n` 은 숫자 크기로 정렬해 가장 작은(가장 이른) 만료 시각이 위에 옵니다. `-r` 은 거꾸로, `-u` 는 중복 제거, `-k4` 는 네 번째 칸(호스트 이름) 기준이라 원하는 결과가 아닙니다.')

b.order('주소를 받은 뒤 충돌을 알아채는 흐름',
        '클라이언트가 DHCP 로 주소를 받았는데 이미 다른 장비가 그 주소를 쓰고 있었습니다. 서버의 ACK 부터 서버가 그 주소를 쓰지 않게 표시하기까지 일어나는 일을 순서대로 놓으세요.',
        '클라이언트는 주소를 쓰기 전에 한 번 확인합니다.',
        ['클라이언트가 DHCPDECLINE 을 보낸다', '서버가 DHCPACK 으로 주소를 준다', '서버가 그 주소를 abandoned 로 표시한다', '클라이언트가 ARP 로 그 주소에 응답하는 장비가 있는지 확인한다'], [1, 3, 0, 2],
        'ACK 를 받은 클라이언트는 주소를 쓰기 전에 ARP 로 확인하고(RFC 2131 권장), 응답이 오면 DECLINE 을 보냅니다. 서버는 그 주소를 abandoned 로 두고 한동안 주지 않으며, 클라이언트는 DISCOVER 부터 다시 시작합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 파일 끝에 가장 최근 임대가 있다
tail -12 /tmp/dhcp/dhclient.eth0.leases

''' + EX + '''# fixed-address 를 첫 줄에, option routers 를 둘째 줄에 적는다 (끝의 세미콜론은 뺀다)
echo 10.57.0.120 > /tmp/lease.txt
echo 10.57.0.1 >> /tmp/lease.txt

# dhclient 는 새 임대를 파일 끝에 덧붙인다. 그래서 마지막 블록이 지금 쓰는 임대이고, 위쪽은 지난 기록이다''',
})

if __name__ == '__main__':
    preview(b)
