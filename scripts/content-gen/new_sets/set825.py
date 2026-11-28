import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 825: 네트워크 첫 실습 (리눅스 단원 3 "네트워크와 통신" 의 입문 실습 짝, 라운드 26 초보자용). 모든 통신은 이 컨테이너 안의 루프백이다. 과제마다 개념 하나.
# 비교한 세트: 단원 3 전체와 리눅스 분야 터미널 과제 전체(ss·curl·nc·getent·ip·hosts·services·MTU·-m 로 검색), 형제 세트 810~820.
#  4 (curl 로 요청·파일로 내려받기·열린 포트 확인), 18 (상태 코드·헤더·열린 포트·POST), 229 (포트→프로세스), 235 (ip -br a·ip route get·getent hosts 이름→IP·curl -w),
#  36 (hosts 편집·nc 이름 접속), 569 (상태 코드·POST·-m), 587 (MTU), 679 (포트 범위 훑기), 804 (포트별 실패 모습), 811 (인증서) 와 겹치지 않게 고른 새 각도:
#  1 프로세스 이름 → 포트 (229·18 은 포트→프로세스, 반대 방향)
#  2 요청 헤더 한 줄을 더해 보내기 (curl -H. 기존은 응답 헤더 읽기(18)·POST(569)뿐)
#  3 주소 끝 이름 그대로 폴더에 내려받기 (curl -O. 4 는 -o 로 이름을 직접 정하는 과제)
#  4 eth0 의 IPv4 주소 읽기 (235 는 lo 와 ip route get)
#  5 후보 포트 셋 중 열린 쪽 찾기 (679 는 범위 훑기 스크립트, 18 은 ss 로 목록, 이쪽은 하나씩 찔러 보기)
#  6 IP → 이름 거꾸로 찾기 (235 의 getent hosts 는 이름→IP)
# 퀴즈는 curl -O 의 저장 이름(156 은 -I·-v·404·종료 코드), -H 빈칸, 확인 순서(235·106·131 의 순서 문제와 소재가 다른 내려받기 흐름).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(825, '네트워크 첫 실습: 포트·주소·curl',
               '내 컨테이너 안에서 서버를 찾고, 요청을 보내고, 파일을 받아 봅니다. 한 과제에 명령 하나씩이라 천천히 따라 하면 돼요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요.',
               'linux', '리눅스', 3, 90, '🌐',
               [{"title": "curl 사용법", "url": "https://curl.se/docs/manpage.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"},
                {"title": "ip-address(8)", "url": "https://man7.org/linux/man-pages/man8/ip-address.8.html"}, {"title": "getent(1)", "url": "https://man7.org/linux/man-pages/man1/getent.1.html"}], 825)

WEB = r"""use strict; use IO::Socket::INET;
$SIG{CHLD} = 'IGNORE'; $| = 1;
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 8081, Listen => 20, ReuseAddr => 1) or die "listen: $!";
sub slurp { open(my $f, '<', $_[0]) or return undef; local $/; my $t = <$f>; close $f; return $t; }
while (my $c = $l->accept) {
  my ($line, %h);
  eval { local $SIG{ALRM} = sub { die "t\n" }; alarm 2;
    $line = <$c>;
    while (defined(my $x = <$c>)) { $x =~ s/\r?\n$//; last if $x eq ''; $h{lc $1} = $2 if $x =~ /^([^:]+):\s*(.*)$/; }
    alarm 0; };
  next unless defined $line;
  my ($m, $p) = split ' ', $line;
  my ($code, $text, $body) = (404, 'Not Found', "not found\n");
  if ($p eq '/hello') {
    if (($h{'x-course'} // '') eq 'etude') { ($code, $text, $body) = (200, 'OK', slurp('/srv/lab/site/hello.txt')); }
    else { ($code, $text, $body) = (403, 'Forbidden', "forbidden\n"); }
  } elsif ($p =~ m{^/files/([\w.-]+)$} and defined(my $t = slurp("/srv/lab/site/files/$1"))) { ($code, $text, $body) = (200, 'OK', $t); }
  print $c "HTTP/1.1 $code $text\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
  if (open(my $lg, '>>', '/srv/lab/access.log')) { print $lg "$p $code\n"; close $lg; }
  close $c;
}
"""
LISTEN = r"""use IO::Socket::INET; $SIG{CHLD} = 'IGNORE';
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $ARGV[0], Listen => 10, ReuseAddr => 1) or die "listen: $!";
while (my $c = $l->accept) { close $c; }
"""
# 이전 상태 정리: PID 파일의 프로세스를 끄고 작업 폴더와 학습자 결과물을 비운다
CLEAN = ("for f in /srv/lab/*.pid; do [ -f $f ] && kill $(cat $f) 2>/dev/null; done; sleep 0.3; rm -rf /srv/lab /srv/downloads /tmp/*.txt /tmp/.ss825 /tmp/.p825; mkdir -p /srv/lab/site/files; "
         "grep -v 'example.com' /etc/hosts > /tmp/.h825; cat /tmp/.h825 > /etc/hosts; rm -f /tmp/.h825; "
         + put('/srv/lab/listen.pl', LISTEN) + "; " + put('/srv/lab/web.pl', WEB))
def waitport(p):
    return "for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40; do nc -z 127.0.0.1 %s && break; sleep 0.25; done" % p
WEBUP = ("(setsid perl /srv/lab/web.pl </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/web.pid); " + waitport(8081))
TOKEN = "t=1$(date +%s%N | tail -c 6)"

# 1
SVC = (CLEAN + "; cp /usr/bin/perl /srv/lab/report-api; cp /usr/bin/perl /srv/lab/mail-relay; cp /usr/bin/perl /srv/lab/cache-sync; "
       "b=$(( $(date +%s) % 300 + 9100 )); r=$(( $(date +%s) % 3 )); "
       "if [ $r = 0 ]; then a=$b; m=$((b+7)); c=$((b+13)); elif [ $r = 1 ]; then a=$((b+7)); m=$((b+13)); c=$b; else a=$((b+13)); m=$b; c=$((b+7)); fi; "
       "(setsid /srv/lab/report-api /srv/lab/listen.pl $a </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/a.pid); "
       "(setsid /srv/lab/mail-relay /srv/lab/listen.pl $m </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/m.pid); "
       "(setsid /srv/lab/cache-sync /srv/lab/listen.pl $c </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/c.pid); "
       "for p in $a $m $c; do " + waitport('$p') + "; done")
b.nt('report-api 가 쓰는 포트 찾기',
     '지금 이 컨테이너에서 `report-api` 라는 이름의 서비스가 어느 포트를 열고 있는지 찾아, 포트 번호만 `/tmp/port.txt` 에 적으세요. 서비스가 몇 개 떠 있는데 포트 번호는 실행할 때마다 달라요.',
     '열려 있는(LISTEN) TCP 포트를 프로세스 이름과 함께 보여 주는 `ss` 옵션을 쓰세요. 목록에서 이름 칸을 찾으면 됩니다.',
     "ss -ltnp\nss -ltnp | grep report-api | sed 's/.*:\\([0-9]*\\) .*/\\1/' > /tmp/port.txt\ncat /tmp/port.txt\n\n# -l 열린 것만, -t TCP, -n 숫자로, -p 프로세스 이름. 위 명령은 포트 번호만 뽑아 파일에 적는다",
     SVC, [chk('포트 번호를 적었다', '[ -s /tmp/port.txt ]'),
           chk('번호가 맞다', 'ss -ltnp > /tmp/.ss825 2>/dev/null; w=$(grep \'"report-api"\' /tmp/.ss825 | sed -n \'s/.*:\\([0-9][0-9]*\\) .*/\\1/p\' | head -1); rm -f /tmp/.ss825; [ -n "$w" ] && [ "$(tr -dc 0-9 < /tmp/port.txt)" = "$w" ]')])

# 2
SITE = CLEAN + "; " + TOKEN + "; echo \"welcome-$t\" > /srv/lab/site/hello.txt; : > /srv/lab/access.log; " + WEBUP
b.nt('헤더를 붙여 보내야 열리는 주소',
     '`http://127.0.0.1:8081/hello` 에 요청하면 지금은 거절(403)됩니다. 요청에 `X-Course: etude` 헤더를 붙여 보내서 받은 본문을 `/tmp/welcome.txt` 에 저장하세요.',
     '`curl` 에는 요청에 헤더 한 줄을 더해 보내는 옵션이 있어요. 받은 내용을 파일로 저장하려면 `>` 로 넘겨도 됩니다.',
     "curl -s -H 'X-Course: etude' http://127.0.0.1:8081/hello > /tmp/welcome.txt\ncat /tmp/welcome.txt\n\n# -H 로 요청 헤더를 한 줄 더한다. 헤더가 없으면 서버가 403 forbidden 을 돌려준다",
     SITE, [chk('받은 내용을 저장했다', '[ -s /tmp/welcome.txt ]'),
            chk('서버가 정상(200)으로 응답한 요청이 있다', 'grep -qx "/hello 200" /srv/lab/access.log'),
            chk('저장한 내용이 서버가 준 본문과 같다', '[ "$(cat /tmp/welcome.txt)" = "$(cat /srv/lab/site/hello.txt)" ]')])

# 3
DL = CLEAN + "; " + TOKEN + "; printf 'month,total\\n2026-10,%s\\n2026-11,%s\\n' $t $((t+7)) > /srv/lab/site/files/sales-2026.csv; : > /srv/lab/access.log; mkdir -p /srv/downloads; " + WEBUP
b.nt('주소 끝의 이름 그대로 내려받기',
     '`http://127.0.0.1:8081/files/sales-2026.csv` 파일을 `/srv/downloads` 폴더에 **원래 이름 그대로**(`sales-2026.csv`) 내려받으세요.',
     '`curl` 의 대문자 `-O` 는 주소 끝의 파일 이름을 그대로 저장 이름으로 씁니다. 먼저 저장할 폴더로 이동해 두세요.',
     "cd /srv/downloads\ncurl -O http://127.0.0.1:8081/files/sales-2026.csv\nls -l /srv/downloads\n\n# -O 는 주소 끝 이름으로 저장, 소문자 -o 는 이름을 직접 정한다. 위 방법 대신 curl -o /srv/downloads/sales-2026.csv 주소 도 된다",
     DL, [chk('폴더에 파일이 생겼다', '[ -s /srv/downloads/sales-2026.csv ]'),
          chk('서버에서 실제로 내려받았다', 'grep -qx "/files/sales-2026.csv 200" /srv/lab/access.log'),
          chk('내용이 서버의 파일과 같다', 'cmp -s /srv/downloads/sales-2026.csv /srv/lab/site/files/sales-2026.csv')])

# 4
b.nt('eth0 의 IPv4 주소 읽기',
     '이 컨테이너의 네트워크 인터페이스 `eth0` 에 붙은 IPv4 주소를 `/tmp/myip.txt` 에 적으세요. `/16` 같은 뒤쪽 숫자는 빼고 주소만 적습니다.',
     '`ip` 명령으로 인터페이스별 주소를 볼 수 있어요. 주소 줄에서 `inet` 뒤에 있는 값을 찾으세요.',
     "ip addr show eth0\nip -4 -o addr show eth0 | sed 's/.* inet \\([0-9.]*\\)\\/.*/\\1/' > /tmp/myip.txt\ncat /tmp/myip.txt\n\n# inet 뒤가 IPv4 주소다. /16 은 같은 네트워크의 범위(넷마스크)라서 주소에는 넣지 않는다",
     "rm -f /tmp/myip.txt",
     [chk('주소를 적었다', '[ -s /tmp/myip.txt ]'),
      chk('eth0 의 주소와 같다', 'w=$(ip -4 -o addr show eth0 | sed -n \'s/.* inet \\([0-9.]*\\)\\/.*/\\1/p\' | head -1); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/myip.txt)" = "$w" ]')])

# 5
PORTS = (CLEAN + "; r=$(( $(date +%s) % 3 )); p=$((9200 + r + 1)); (setsid perl /srv/lab/listen.pl $p </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/l.pid); " + waitport('$p'))
b.nt('열려 있는 포트 하나 찾기',
     '`127.0.0.1` 의 9201, 9202, 9203 포트 중 **딱 하나만** 열려 있습니다. 열려 있는 포트 번호를 `/tmp/open.txt` 에 적으세요.',
     '`nc` 에 연결만 해 보고 끝내는 옵션이 있어요(`nc --help`). 포트를 하나씩 찔러 보고 성공하는 쪽을 찾으면 됩니다. 성공 여부는 `echo $?` 로 알 수 있어요.',
     "for p in 9201 9202 9203; do nc -z 127.0.0.1 $p && echo $p; done > /tmp/open.txt\ncat /tmp/open.txt\n\n# nc -z 는 연결만 해 보고 닫는다. 성공하면 종료 코드 0(&& 뒤가 실행됨), 닫혀 있으면 1. 포트 하나씩 직접 해 보려면 nc -z 127.0.0.1 9201; echo $?",
     PORTS, [chk('번호를 적었다', '[ -s /tmp/open.txt ]'),
             chk('열려 있는 포트가 맞다', 'o=""; for p in 9201 9202 9203; do nc -z -w1 127.0.0.1 $p >/dev/null 2>&1 && o="$o$p"; done; [ -n "$o" ] && [ "$(tr -dc 0-9 < /tmp/open.txt)" = "$o" ]')])

# 6
HOSTS = (CLEAN + "; printf '192.0.2.41 db-01.example.com db\\n192.0.2.57 backup-01.example.com backup\\n192.0.2.73 mon-01.example.com mon\\n' >> /etc/hosts")
b.nt('IP 주소로 이름 거꾸로 찾기',
     '`192.0.2.57` 주소에 등록된 호스트 이름(첫 번째 이름)을 `/tmp/name.txt` 에 적으세요. 이름은 `/etc/hosts` 에 등록되어 있어요.',
     '`getent hosts` 는 이름뿐 아니라 IP 를 넣어도 찾아 줍니다. 출력에서 IP 다음 칸이 이름이에요.',
     "getent hosts 192.0.2.57\ngetent hosts 192.0.2.57 | sed 's/^[^ ]* *\\([^ ]*\\).*/\\1/' > /tmp/name.txt\ncat /tmp/name.txt\n\n# 출력은 \"IP 이름 별칭...\" 순서다. grep 192.0.2.57 /etc/hosts 로 파일에서 바로 읽어도 된다",
     HOSTS, [chk('이름을 적었다', '[ -s /tmp/name.txt ]'),
             chk('그 주소의 이름이 맞다', 'w=$(getent hosts 192.0.2.57 | sed -n \'s/^[^ ]* *\\([^ ]*\\).*/\\1/p\'); [ -n "$w" ] && [ "$(tr -d "[:space:]" < /tmp/name.txt)" = "$w" ]')])

# 퀴즈
b.choice('127.0.0.1 은 어디일까',
         '`curl http://127.0.0.1:8081/hello` 에서 `127.0.0.1` 은 어디를 가리킬까요?',
         '`localhost` 라는 이름과 같은 주소예요.',
         ['지금 쓰는 이 컴퓨터 자신', '인터넷의 공용 DNS 서버', '같은 네트워크의 게이트웨이', '가장 가까운 웹 서버'], 0,
         '`127.0.0.1` 은 루프백 주소로 항상 자기 자신을 가리킵니다(`localhost`). 그래서 같은 컴퓨터 안의 서버를 확인할 때 씁니다.')
b.fill('요청에 헤더 한 줄 더하기',
       '서버에 요청을 보낼 때 `X-Course: etude` 헤더를 함께 보내려고 합니다. 빈칸에 알맞은 옵션을 고르세요.',
       '헤더(Header)의 첫 글자를 떠올려 보세요.',
       "curl {0} 'X-Course: etude' http://127.0.0.1:8081/hello", ['-H', '-o', '-O', '-I', '-s'], [0],
       '`-H` 는 요청 헤더를 한 줄 더합니다. `-o`·`-O` 는 파일로 저장, `-I` 는 응답 헤더만 요청, `-s` 는 진행 표시를 끄는 옵션입니다.')
_o = ['ss -ltn 으로 서버 포트가 열려 있는지 본다', 'curl -I 로 응답이 200 인지 본다', 'curl -O 로 파일을 내려받는다', 'ls -l 로 받은 파일 크기를 본다']
_s = [2, 0, 3, 1]
b.order('로컬 서버에서 파일 받기 전 확인 순서',
        '로컬 웹 서버에서 파일을 내려받으려고 합니다. 서버가 열려 있는지, 응답이 정상(200)인지, 받은 파일이 있는지 확인하는 흐름입니다. 순서대로 배열하세요.',
        '서버가 살아 있는지부터 보고, 결과물은 마지막에 확인합니다.',
        [_o[i] for i in _s], [_s.index(i) for i in range(4)],
        '포트가 열려 있어야 요청이 닿고, 응답이 200 이어야 받을 만한 파일이 있다는 뜻이며, 내려받은 뒤에야 파일 크기를 확인할 수 있습니다.')

if __name__ == '__main__':
    preview(b)
