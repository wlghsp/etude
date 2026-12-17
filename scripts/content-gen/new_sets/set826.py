import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 826: 네트워크 분야 첫 터미널 실습 (단원 47 "네트워크 기초" 퀴즈 379 바로 뒤, 서브넷 손연습 567 앞. 라운드 26 초보자용). 모든 통신은 이 컨테이너 안(루프백·자기 주소)이다.
# 리눅스 분야를 안 거치고 들어온 사람도 따라오게 한 과제에 명령 하나. 새 명령은 그 자리에서 한 줄로 소개한다.
# 비교한 세트: 825(리눅스 단원 3 의 입문 실습: ss -ltnp·curl -H·-O·eth0 주소·nc -z·getent 역방향)와 소재는 겹치되 이쪽은 네트워크 분야의 첫 실습이다.
#  1 내 주소 읽기(ip -br a / hostname -I)  2 기본 게이트웨이 읽기(ip route)  3 이름 → 주소(getent hosts, /etc/hosts)
#  4 ping -c 로 횟수 정해 보내기  5 열린 포트 읽기(ss -ltn)  6 로컬 웹 서버에 curl 요청
# 퀴즈: IP 와 포트의 차이, 게이트웨이의 역할, DNS 의 역할.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(826, '네트워크 첫 실습: 내 주소·게이트웨이·ping·포트·curl',
               '내 컨테이너의 IP 주소와 게이트웨이를 읽고, 이름을 주소로 바꾸고, ping 을 보내고, 열린 포트를 찾고, curl 로 요청을 보내 봅니다. 한 과제에 명령 하나씩이라 천천히 따라 하면 돼요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요.',
               'linux', '네트워크', 47, 826, '🔌',
               [{"title": "ip(8)", "url": "https://man7.org/linux/man-pages/man8/ip.8.html"}, {"title": "ping(8)", "url": "https://man7.org/linux/man-pages/man8/ping.8.html"},
                {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "curl 사용법", "url": "https://curl.se/docs/manpage.html"}], 826)

WEB = r"""use strict; use IO::Socket::INET;
$SIG{CHLD} = 'IGNORE';
my $body = $ARGV[0] . "\n";
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 8082, Listen => 20, ReuseAddr => 1) or die "listen: $!";
while (my $c = $l->accept) {
  eval { local $SIG{ALRM} = sub { die "t\n" }; alarm 2; while (defined(my $x = <$c>)) { $x =~ s/\r?\n$//; last if $x eq ''; } alarm 0; };
  print $c "HTTP/1.1 200 OK\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
  close $c;
}
"""
LISTEN = r"""use IO::Socket::INET; $SIG{CHLD} = 'IGNORE';
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $ARGV[0], Listen => 10, ReuseAddr => 1) or die "listen: $!";
while (my $c = $l->accept) { close $c; }
"""
# 이전 상태 정리: PID 파일의 프로세스를 끄고 작업 폴더와 학습자 결과물을 비운다
CLEAN = ("for f in /srv/lab/*.pid; do [ -f $f ] && kill $(cat $f) 2>/dev/null; done; sleep 0.3; rm -rf /srv/lab /tmp/*.txt /tmp/.c826; mkdir -p /srv/lab; "
         "grep -v '\\.lab' /etc/hosts > /tmp/.h826; cat /tmp/.h826 > /etc/hosts; rm -f /tmp/.h826; "
         + put('/srv/lab/listen.pl', LISTEN) + "; " + put('/srv/lab/web.pl', WEB))
def waitport(p):
    return "for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40; do nc -z 127.0.0.1 %s && break; sleep 0.25; done" % p

# 1
b.nt('내 컨테이너의 IP 주소 읽기',
     '`/tmp/myip.txt` 에 이 컨테이너의 `eth0` IPv4 주소를 적으세요. `ip -br a` 로 인터페이스별 주소를 볼 수 있습니다.',
     '`ip -br a` 로 `eth0` 줄을 먼저 보세요(`/16` 은 범위 표시라 주소가 아님). 주소만 뽑아 주는 `hostname -I` 를 써도 됩니다. `명령 > 파일` 은 화면에 나올 출력을 그 파일에 저장해요. 눈으로 읽은 주소를 `echo 주소 > /tmp/myip.txt` 로 적어도 됩니다.',
     "ip -br a\nhostname -I > /tmp/myip.txt\ncat /tmp/myip.txt\n\n# ip -br a 는 인터페이스별 상태와 주소를 한 줄씩 보여 준다. eth0 가 이 컨테이너의 외부용 주소, lo 는 자기 자신(127.0.0.1)이다",
     "rm -f /tmp/myip.txt",
     [chk('주소를 적었다', '[ -s /tmp/myip.txt ]'),
      chk('eth0 의 주소와 같다', 'w=$(ip -4 -o addr show eth0 | sed -n \'s/.* inet \\([0-9.]*\\)\\/.*/\\1/p\' | head -1); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/myip.txt)" = "$w" ]')])

# 2
b.nt('기본 게이트웨이 읽기',
     '`/tmp/gw.txt` 에 기본 게이트웨이(바깥으로 나가는 문) 주소를 적으세요(주소만). `ip route` 에서 `default via` 로 시작하는 줄에 있습니다.',
     '가장 쉬운 길: `ip route` 를 보고 `via` 다음 주소를 `echo 주소 > /tmp/gw.txt` 로 적으세요. 명령으로 뽑으려면 `|` 가 앞 명령의 출력을 뒤 명령에 넘긴다는 것만 알면 돼요: `ip route | grep default` 는 default 가 든 줄만 고르고, `cut -d" " -f3` 는 공백으로 나눈 세 번째 칸을 꺼냅니다.',
     "ip route\nip route | grep default | cut -d' ' -f3 > /tmp/gw.txt\ncat /tmp/gw.txt\n\n# 눈으로 읽은 주소를 echo 172.17.0.1 > /tmp/gw.txt 처럼 적어도 같다 (주소는 컨테이너마다 다를 수 있다)\n# default via 172.17.0.1 dev eth0 에서 세 번째 칸이 게이트웨이다. cut -d' ' 는 구분자를 공백으로, -f3 은 3번째 칸",
     "rm -f /tmp/gw.txt",
     [chk('주소를 적었다', '[ -s /tmp/gw.txt ]'),
      chk('기본 게이트웨이와 같다', 'w=$(ip route show default | sed -n \'s/^default via \\([0-9.]*\\) .*/\\1/p\' | head -1); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/gw.txt)" = "$w" ]')])

# 3
HOSTS = CLEAN + "; printf '192.0.2.%s db.lab\\n' $(( $(date +%s) % 150 + 20 )) >> /etc/hosts"
b.nt('이름을 IP 주소로 바꿔 보기',
     '`/tmp/dbip.txt` 에 이름 `db.lab` 이 가리키는 IP 주소를 적으세요. 이 이름은 `/etc/hosts` 에 등록되어 있습니다.',
     '`getent hosts 이름` 은 이름에 맞는 주소를 찾아 "주소 이름" 한 줄로 보여 줍니다. 보이는 주소를 `echo 주소 > /tmp/dbip.txt` 로 적거나, `| cut -d" " -f1` 으로 첫 칸만 뽑아 `>` 로 저장하세요.',
     "getent hosts db.lab\ngetent hosts db.lab | cut -d' ' -f1 > /tmp/dbip.txt\ncat /tmp/dbip.txt\n\n# DNS 서버에 묻기 전에 /etc/hosts 를 먼저 본다. 그래서 이 파일에 적으면 어떤 이름이든 원하는 주소로 보낼 수 있다",
     HOSTS, [chk('주소를 적었다', '[ -s /tmp/dbip.txt ]'),
             chk('db.lab 의 주소와 같다', 'w=$(getent hosts db.lab | cut -d" " -f1); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/dbip.txt)" = "$w" ]')])

# 4
b.nt('ping 을 세 번만 보내기',
     '`127.0.0.1` 로 ping 을 **딱 3번** 보내고, 그 결과 전체를 `/tmp/ping.txt` 에 저장하세요. `ping` 은 상대가 응답하는지와 걸린 시간(time)을 확인합니다.',
     '`ping` 은 그냥 두면 계속 보냅니다. `-c 3` 처럼 `-c` 뒤에 횟수를 주면 그 수만큼 보내고 끝나요. 결과는 `>` 로 저장합니다.',
     "ping -c 3 127.0.0.1 > /tmp/ping.txt\ncat /tmp/ping.txt\n\n# -c 는 count. 마지막 줄 부근의 \"0% packet loss\" 는 유실 없이 모두 응답했다는 뜻이다",
     CLEAN, [chk('결과를 저장했다', '[ -s /tmp/ping.txt ]'),
             chk('127.0.0.1 로 3번 보내 3번 받았다', 'grep -q "^PING 127.0.0.1" /tmp/ping.txt && grep -q "3 packets transmitted, 3 received" /tmp/ping.txt'),
             chk('응답 줄에 걸린 시간이 있다', '[ "$(grep -c "time=" /tmp/ping.txt)" = 3 ]')])

# 5
PORTS = CLEAN + "; p=$(( $(date +%s) % 90 + 9300 )); (setsid perl /srv/lab/listen.pl $p </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/l.pid); " + waitport('$p')
b.nt('열려 있는 포트 찾기',
     '이 컨테이너에서 `127.0.0.1` 로 열려 있는 서버 하나의 포트(9300번대)를 찾아, 그 줄을 `/tmp/port.txt` 에 저장하세요. 열린 포트는 `ss -ltn` 으로 봅니다.',
     '`ss -ltn` 은 접속을 기다리는(listen) TCP 포트를 숫자로 보여 줍니다. `| grep :93` 을 붙이면 `:93` 이 든 줄(9300번대)만 남아요. 그 결과를 `>` 로 저장하세요.',
     "ss -ltn\nss -ltn | grep :93 > /tmp/port.txt\ncat /tmp/port.txt\n\n# -l 기다리는 것만, -t TCP, -n 숫자로. 주소:포트 칸에서 127.0.0.1:9355 의 뒷부분이 포트 번호다",
     PORTS, [chk('저장했다', '[ -s /tmp/port.txt ]'),
             chk('열린 포트 줄이 맞다', 'w=$(ss -ltn | grep -o "127.0.0.1:93[0-9]*" | head -1 | cut -d: -f2); [ -n "$w" ] && grep -q "127.0.0.1:$w" /tmp/port.txt')])

# 6
WEBUP = ("t=w$(date +%s%N | tail -c 7); (setsid perl /srv/lab/web.pl etude-$t </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/web.pid); " + waitport(8082))
b.nt('로컬 웹 서버에 요청 보내기',
     '`http://127.0.0.1:8082` 에 `curl` 로 요청을 보내고, 서버가 돌려준 내용을 `/tmp/reply.txt` 에 저장하세요. `curl` 은 주소로 요청을 보내 응답을 받아 옵니다.',
     '`curl -s 주소` 는 진행 표시 없이 응답 내용만 출력합니다(`-s` 는 silent). `>` 로 파일에 저장하세요.',
     "curl -s http://127.0.0.1:8082 > /tmp/reply.txt\ncat /tmp/reply.txt\n\n# 서버를 직접 띄운 게 아니라 이미 떠 있는 서버(포트 8082)에 접속하는 것이다. 응답 내용은 매번 달라진다",
     CLEAN + "; " + WEBUP,
     [chk('응답을 저장했다', '[ -s /tmp/reply.txt ]'),
      chk('서버가 돌려준 내용과 같다', 'w=$(curl -s -m 3 http://127.0.0.1:8082); [ -n "$w" ] && [ "$(cat /tmp/reply.txt)" = "$w" ]')])

# 퀴즈
b.choice('IP 주소와 포트의 차이',
         '`172.17.0.6:8080` 에서 `172.17.0.6` 과 `8080` 은 각각 무엇일까요?',
         '건물 주소와 호수를 떠올려 보세요.',
         ["앞은 컴퓨터를 찾는 주소, 뒤는 그 안의 서비스 번호", "앞은 서비스 이름, 뒤는 그 서비스가 놓인 컴퓨터를 찾는 번호", "둘 다 컴퓨터를 찾는 주소이고 뒤의 것은 예비용 주소", "앞은 게이트웨이 주소, 뒤는 이름을 알려 주는 DNS 서버 번호"], 0,
         'IP 주소는 네트워크에서 컴퓨터를 찾고, 포트 번호는 그 컴퓨터에서 어느 프로그램(서비스)에 연결할지 고릅니다. 건물 주소와 호수 같은 관계예요.')
b.choice('게이트웨이는 무슨 일을 할까',
         '`ip route` 에 `default via 172.17.0.1` 이 보입니다. 게이트웨이 `172.17.0.1` 의 역할은 무엇일까요?',
         '`default` 는 "다른 경로가 없을 때" 라는 뜻입니다.',
         ["바깥 네트워크로 가는 패킷을 받아 내보내는 장비", "이름을 IP 주소로 바꿔 알려 주는 DNS 서버의 주소", "내 컴퓨터로 들어오는 접속을 걸러 막아 주는 방화벽 장비", "내 컴퓨터 자기 자신을 가리키는 루프백 주소"], 0,
         '목적지가 같은 네트워크 안에 없으면 패킷은 기본 게이트웨이로 보내지고, 게이트웨이가 바깥으로 전달합니다. 이름을 주소로 바꾸는 일은 DNS 가 합니다.')
b.fill('이름을 주소로 바꿔 주는 것',
       '`db.lab` 같은 이름을 IP 주소로 바꿔 주는 서비스는 ( {0} ) 입니다. 빈칸에 알맞은 말을 고르세요.',
       '인터넷의 전화번호부에 해당합니다.',
       "이름을 주소로 바꿔 주는 것은 {0}", ['DNS', '게이트웨이', 'ping', '포트'], [0],
       'DNS 는 이름을 IP 주소로 바꿔 줍니다. 서버에 묻기 전에 `/etc/hosts` 파일을 먼저 확인하기도 합니다. 게이트웨이는 바깥으로 나가는 출입구, ping 은 응답 확인 도구입니다.')
_o = ['ip -br a 로 내 주소를 확인한다', 'ping -c 3 으로 상대가 응답하는지 본다', 'ss -ltn 으로 서버 포트가 열려 있는지 본다', 'curl -s 로 실제 요청을 보낸다']
_s = [1, 3, 0, 2]
b.order('접속이 안 될 때 확인하는 순서',
        '서버에 접속이 안 될 때는 내 쪽에서 가까운 것부터 하나씩 확인합니다. 확인 순서대로 배열하세요.',
        '내 쪽 상태를 먼저 보고, 실제 요청은 마지막에 합니다.',
        [_o[i] for i in _s], [_s.index(i) for i in range(4)],
        '내 주소가 있어야 통신이 되고, 상대가 ping 에 응답해야 길이 있다는 뜻이며, 포트가 열려 있어야 서비스에 닿고, 마지막에 curl 로 실제 요청을 확인합니다.')

if __name__ == '__main__':
    preview(b)
