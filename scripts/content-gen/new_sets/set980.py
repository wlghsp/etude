import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 980: 네트워크 단원 68(ip·ss·tc) 실습. 565(TCP 연결의 일생) 뒤에 둔다 (2026-12-03, 리눅스·네트워크 책 보강 후보 1,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Kurose·Ross 3.5 TCP 연결 관리, How Linux Works 10장 — 내용은 새로 씀).
# 샌드박스 linux(비특권, perl·nc·ss·nstat). 모두 127.0.0.1 안에서 재현한다.
# 비교한 세트: 565(LISTEN·ESTAB·TIME_WAIT·CLOSE_WAIT 직접 만들기), 587(ss -ltn 의 Send-Q 한 문제), 434(ss 퀴즈),
#   418(SYN 백로그·syncookies sysctl 퀴즈), 711:8(앱 백로그가 somaxconn 에 눌린 샘플 읽기).
# 새 각도: LISTEN 소켓의 Recv-Q·Send-Q 를 살아 있는 서버로 읽기, accept 큐를 실제로 넘치게 하고 nstat 카운터로 확인,
#   남은 프로세스가 포트를 쥔 Address already in use, TIME-WAIT 과 SO_REUSEADDR(옛 소켓에 옵션이 없으면 새 옵션으로도 못 피함), 큐가 쌓이는 서버 가려내기.
# 허점(받아들임): 3번 기준값 파일은 root 인 학습자가 고칠 수 있다. 카운터 현재값보다 큰 값은 막는다.

STOP = ("pkill -x stuckd 2>/dev/null; pkill -x tinyd 2>/dev/null; pkill -x shopd 2>/dev/null; pkill -x webd 2>/dev/null; "
        "pkill -x perl 2>/dev/null; pkill -x nc 2>/dev/null; pkill -x sleep 2>/dev/null; sleep 0.5; rm -f /tmp/*.txt; ip link set lo up 2>/dev/null; true")
# accept 하지 않는 서버: 이름(comm) 을 바꿔 두고, 연결은 커널이 맺어 accept 큐에만 쌓인다
HOLD = lambda name, port, backlog: (
    "setsid perl -MIO::Socket::INET -e '$0=\"" + name + "\"; $s=IO::Socket::INET->new(Listen=>" + backlog + ",LocalAddr=>\"127.0.0.1\",LocalPort=>" + str(port)
    + ",ReuseAddr=>1) or die; sleep 100000' </dev/null >/dev/null 2>&1 &")
# 받자마자 닫는 정상 서버
SERVE = lambda port: (
    "setsid perl -MIO::Socket::INET -e '$0=\"webd\"; $SIG{CHLD}=\"IGNORE\"; $s=IO::Socket::INET->new(Listen=>64,LocalAddr=>\"127.0.0.1\",LocalPort=>" + str(port)
    + ",ReuseAddr=>1) or die; while($c=$s->accept){print $c \"ok\\n\"; close $c}' </dev/null >/dev/null 2>&1 &")
CLIENTS = lambda port, n: f"i=0; while [ $i -lt {n} ]; do (sleep 600 | nc 127.0.0.1 {port} >/dev/null 2>&1 &); i=$((i+1)); done"
WAITLISTEN = lambda port: f"for i in 1 2 3 4 5 6 7 8 9 10; do ss -Hltn \"sport = :{port}\" | grep -q . && break; sleep 0.2; done"
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"

# 1·2: 백로그(무작위 5~30)로 띄운 stuckd 에 클라이언트(무작위 2~4개)가 붙어 accept 큐에서 기다린다
QUEUE = (STOP + "; bl=" + RAND(5, 26) + "; n=" + RAND(2, 3) + "; " + HOLD('stuckd', 9200, '$bl').replace('Listen=>$bl', "Listen=>'$bl'")
         + " " + WAITLISTEN(9200) + "; " + CLIENTS(9200, '$n') + "; sleep 1")
LCOL = lambda col: "ss -Hltn 'sport = :9200' | awk '{print $" + str(col) + "}'"

b = SetBuilder(980, '서버 소켓의 대기열: 백로그와 accept 큐, 넘침 카운터, Address already in use, TIME-WAIT 과 재사용 옵션',
               '연결이 서버 프로그램에 넘어가기 전에 커널 안에서 기다리는 곳(accept 큐)을 직접 봅니다. LISTEN 소켓의 Recv-Q·Send-Q 를 읽고, 큐를 일부러 넘쳐 nstat 카운터로 확인하고, 재시작 때 나는 Address already in use 의 두 원인(남은 프로세스, TIME-WAIT)을 고치고, 큐가 쌓이는 서버를 가려냅니다.',
               'linux', '네트워크', 68, 0, '🚦',
               [{"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "listen(2)", "url": "https://man7.org/linux/man-pages/man2/listen.2.html"}, {"title": "socket(7) SO_REUSEADDR", "url": "https://man7.org/linux/man-pages/man7/socket.7.html"}], 980)
b.use_case = '접속이 몰릴 때 연결이 느려지거나 끊기는 원인이 서버 앱인지 커널 대기열인지 가리고, 재시작했더니 포트가 이미 쓰인다며 안 뜰 때 고치는 데 써요.'

# 1
b.nt('LISTEN 소켓의 Send-Q: 대기열 크기',
     '`127.0.0.1:9200` 에서 `stuckd` 라는 서버가 연결을 기다리고 있습니다. LISTEN 소켓에서 `ss -ltn` 의 **Send-Q** 는 보내는 데이터가 아니라 이 서버가 정한 **대기열(백로그) 크기**입니다. 그 값을 `/tmp/backlog.txt` 에 숫자만 적으세요.',
     '`ss -ltn` 으로 9200 줄을 찾으세요. 열 순서는 State, Recv-Q, Send-Q, Local Address:Port 입니다.',
     "ss -ltn 'sport = :9200'\nss -Hltn 'sport = :9200' | awk '{print $3}' > /tmp/backlog.txt\n\n# 서버가 listen(소켓, 백로그) 로 정한 값이 보인다. 단, 커널 한도 net.core.somaxconn 보다 크면 그 한도로 잘린다",
     QUEUE,
     [chk('값을 저장했다', '[ -s /tmp/backlog.txt ]'),
      chk('LISTEN 소켓의 Send-Q 와 같다', 'e=$(' + LCOL(3) + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/backlog.txt)" = "$e" ]')])

# 2
b.nt('LISTEN 소켓의 Recv-Q: 앱이 아직 받아 가지 않은 연결',
     '같은 `stuckd` 는 연결을 받기만 하고 프로그램이 꺼내 가지(accept) 않습니다. 핸드셰이크가 끝났는데 **앱이 꺼내 가지 않아 커널 대기열에서 기다리는 연결 수**를 `/tmp/waiting.txt` 에 숫자만 적으세요. 클라이언트 쪽 줄을 세지 말고 LISTEN 줄에서 읽으세요.',
     'LISTEN 줄의 Recv-Q 가 accept 큐에 쌓인 연결 수입니다. LISTEN 줄에서 Send-Q 와 짝을 이루는 칸을 보세요.',
     "ss -ltn 'sport = :9200'\nss -Hltn 'sport = :9200' | awk '{print $2}' > /tmp/waiting.txt\n\n# 정상 서버는 바로 꺼내 가므로 0 근처에 머문다. 0 이 아닌 값이 계속 남거나 Send-Q 에 닿으면 앱이 바쁘거나 멈춘 것이다",
     QUEUE,
     [chk('값을 저장했다', '[ -s /tmp/waiting.txt ]'),
      chk('LISTEN 소켓의 Recv-Q 와 같다', 'e=$(' + LCOL(2) + '); [ -n "$e" ] && [ "$e" != 0 ] && [ "$(tr -d "[:space:]" < /tmp/waiting.txt)" = "$e" ]')])

# 3: 백로그 1 인 tinyd 에 학습자가 여러 연결을 걸어 큐를 넘치게 한다
OVF = "nstat -asz TcpExtListenOverflows | awk '$1==\"TcpExtListenOverflows\"{print $2}'"
TINY = (STOP + "; " + HOLD('tinyd', 9201, '1') + " " + WAITLISTEN(9201) + "; " + OVF + " > /var/tmp/.ovf_base")
b.nt('대기열을 넘치게 하고 카운터로 확인하기',
     '`127.0.0.1:9201` 의 `tinyd` 는 대기열이 아주 작고(백로그 1) 연결을 꺼내 가지 않습니다. 이 서버에 **연결을 6개 이상 동시에** 걸어 대기열을 넘치게 한 뒤, 커널이 센 **대기열 넘침 횟수**(`TcpExtListenOverflows`)를 `nstat` 으로 읽어 `/tmp/overflow.txt` 에 숫자만 적으세요.',
     '연결을 열어 둔 채로 여러 개 만들려면 `sleep 300 | nc 127.0.0.1 9201 &` 을 반복문으로 돌리면 됩니다. 카운터는 `nstat -az TcpExtListenOverflows` 로 봅니다(`-a` 누적값, `-z` 0 도 표시).',
     "for i in 1 2 3 4 5 6; do sleep 300 | nc 127.0.0.1 9201 & done\nsleep 3\nss -tan | grep 9201\nnstat -az TcpExtListenOverflows\nnstat -az TcpExtListenOverflows | awk '$1==\"TcpExtListenOverflows\"{print $2}' > /tmp/overflow.txt\n\n# 대기열이 차면 리눅스는 새 연결의 SYN 을 조용히 버린다(거부 RST 를 보내지 않는다). 클라이언트는 SYN-SENT 로 남아 다시 보내므로 접속이 '느리다'·'타임아웃' 으로 보이고, 다시 보낼 때마다 카운터가 오른다",
     TINY,
     [chk('값을 저장했다', '[ -s /tmp/overflow.txt ]'),
      chk('넘침이 실제로 일어났고 값이 카운터와 맞다',
          'v=$(tr -d "[:space:]" < /tmp/overflow.txt); case "$v" in ""|*[!0-9]*) exit 1;; esac; b=$(cat /var/tmp/.ovf_base 2>/dev/null || echo 0); c=$(' + OVF + '); [ "$v" -gt "$b" ] && [ "$v" -le "$c" ]')])

# 4: 옛 프로세스가 9300 을 쥐고 있어 새 버전이 못 뜬다
SHOP = lambda ver, port: ("use IO::Socket::INET; use POSIX; $s=IO::Socket::INET->new(Listen=>64,LocalAddr=>\"0.0.0.0\",LocalPort=>" + port
                          + ",ReuseAddr=>1) or die \"shopd: bind " + port + ": $!\\n\"; exit 0 if fork; POSIX::setsid(); $0=\"shopd\"; $SIG{CHLD}=\"IGNORE\"; "
                          "open STDIN,\"</dev/null\"; open STDOUT,\">/dev/null\"; open STDERR,\">/dev/null\"; while($c=$s->accept){print $c \"" + ver + "\\n\"; close $c}")
OLDSHOP = (STOP + "; mkdir -p /opt/shop; "
           "cat > /opt/shop/shopd-v1.pl <<'PLEOF'\n" + SHOP('shop v1', '9300') + "\nPLEOF\n"
           "cat > /opt/shop/shopd-v2.pl <<'PLEOF'\n" + SHOP('shop v2', '9300') + "\nPLEOF\n"
           "cat > /root/start.sh <<'SHEOF'\n#!/bin/sh\n# 새 버전(v2) 을 띄운다\nperl /opt/shop/shopd-v2.pl && echo 'shopd v2 started'\nSHEOF\n"
           "chmod +x /root/start.sh; perl /opt/shop/shopd-v1.pl; " + WAITLISTEN(9300) + "; "
           "ss -Hltnp 'sport = :9300' | grep -o 'pid=[0-9]*' | cut -d= -f2 | head -1 > /var/tmp/.old_pid")
b.nt('Address already in use 1: 옛 프로세스가 포트를 쥐고 있다',
     '새 버전을 띄우려고 `/root/start.sh` 를 실행하면 `bind 9300: Address already in use` 로 실패합니다. 배포 때 **옛 버전(v1) 프로세스가 꺼지지 않고** 9300 을 쥐고 있기 때문입니다. 9300 을 쥔 프로세스를 찾아 끝내고 `/root/start.sh` 로 **새 버전을 띄우세요.** 접속하면 `shop v2` 가 나와야 합니다.',
     '`ss -ltnp` 의 Process 열이 포트를 쥔 프로세스 이름과 pid 를 보여 줍니다. 그 pid 를 `kill` 한 뒤 다시 실행하세요. 확인은 `nc 127.0.0.1 9300 </dev/null` 입니다.',
     "/root/start.sh\nss -ltnp 'sport = :9300'\nkill $(ss -Hltnp 'sport = :9300' | grep -o 'pid=[0-9]*' | cut -d= -f2)\nsleep 1\n/root/start.sh\nnc 127.0.0.1 9300 </dev/null\n\n# 이름만으로는 옛 것과 새 것이 구별되지 않는다(둘 다 shopd). 그래서 이름으로 pkill 하기보다 포트를 쥔 pid 를 ss -ltnp 로 찾는 편이 정확하다",
     OLDSHOP,
     [chk('옛 프로세스가 끝났다', 'p=$(cat /var/tmp/.old_pid); [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null'),
      chk('9300 에서 새 버전이 응답한다', '[ "$(nc -w 2 127.0.0.1 9300 </dev/null)" = "shop v2" ]')])

# 5: 옵션 없이 쓴 서버가 먼저 닫은 연결이 TIME-WAIT 으로 남아 재시작이 막힌다
ECHO = ("cat > /root/echo.pl <<'PLEOF'\n"
        "# 사용: perl /root/echo.pl [포트]   (기본 9400)\n"
        "use IO::Socket::INET;\n"
        "my $port = shift || 9400;\n"
        "my $s = IO::Socket::INET->new(Listen => 16, LocalAddr => '127.0.0.1', LocalPort => $port)\n"
        "    or die \"echo: bind $port: $!\\n\";\n"
        "while (my $c = $s->accept) { print $c \"bye\\n\"; close $c }\n"
        "PLEOF")
TW = (STOP + "; " + ECHO + "\n(setsid perl /root/echo.pl </dev/null >/dev/null 2>&1 &); " + WAITLISTEN(9400)
      + "; nc -w 2 127.0.0.1 9400 </dev/null >/dev/null; pkill -x perl; sleep 0.3")
RESTART = ('p=$(( 20000 + $$ % 20000 )); perl /root/echo.pl $p >/dev/null 2>&1 & s=$!; sleep 0.6; nc -w 2 127.0.0.1 $p </dev/null >/dev/null 2>&1; '
           'kill $s 2>/dev/null; sleep 0.3; timeout 1 perl /root/echo.pl $p >/dev/null 2>&1; [ $? = 124 ]')
b.nt('Address already in use 2: TIME-WAIT 과 재사용 옵션',
     '`/root/echo.pl` 서버를 껐다가 바로 다시 켜면(`perl /root/echo.pl &`) `bind 9400: Address already in use` 가 납니다. 이번에는 포트를 쥔 프로세스가 없습니다.\n\n1. 9400 을 막고 있는 소켓의 **상태 이름**(ss 에 보이는 그대로)을 `/tmp/state.txt` 에 적으세요.\n2. `/root/echo.pl` 을 고쳐 **껐다가 바로 다시 켜도 바인드되게** 하세요. 채점은 다른 포트로 켜고, 접속하고, 끄고, 바로 다시 켜 봅니다.\n\n주의: 지금 남은 소켓은 옵션 없던 옛 서버가 만든 것이라, 고친 뒤 9400 으로 바로 다시 켜도 이번 한 번은 실패할 수 있습니다(옵션은 옛 소켓과 새 소켓 모두에 있어야 통합니다). 고친 서버로 접속·종료를 한 번 한 뒤 다시 켜 보면 바로 뜹니다.\n\n(소켓은 60초쯤 뒤 사라집니다. 못 봤으면 `perl /root/echo.pl & sleep 1; nc 127.0.0.1 9400 </dev/null; kill %1` 로 다시 만들 수 있어요.)',
     '`ss -tan` 에서 9400 이 들어간 줄의 첫 열을 보세요. 서버가 먼저 닫은 연결은 서버 쪽에 남습니다. 고치는 옵션은 perl 의 `IO::Socket::INET` 에서 `ReuseAddr => 1` 입니다(소켓 옵션 SO_REUSEADDR).',
     "ss -tan | grep 9400\nss -Htan | awk '$4 ~ /:9400$/{print $1}' | head -1 > /tmp/state.txt\nsed -i 's/LocalPort => \\$port)/LocalPort => $port, ReuseAddr => 1)/' /root/echo.pl\ngrep ReuseAddr /root/echo.pl\n\n# 먼저 닫은 쪽에 TIME-WAIT 이 약 60초 남고, 그동안 SO_REUSEADDR 없이는 같은 포트에 bind 할 수 없다. 주의: 지금 남은 TIME-WAIT 은 옵션 없던 옛 소켓이라 고친 서버도 이번 한 번은 60초를 기다려야 한다. 다음 재시작부터는 바로 뜬다",
     TW,
     [chk('상태 이름을 저장했다', '[ -s /tmp/state.txt ]'),
      chk('막고 있는 소켓의 상태가 맞다', 'grep -Eqix "[[:space:]]*time[-_]wait[[:space:]]*" /tmp/state.txt'),
      chk('끄고 바로 다시 켜도 바인드된다', RESTART)])

# 6: 정상 서버 둘과 멈춘 서버 하나(무작위). 멈춘 쪽에만 연결이 쌓인다
TRIO = (STOP + "; k=" + RAND(0, 3) + "; for p in 9501 9502 9503; do "
        "if [ $p = $((9501 + k)) ]; then " + HOLD('webd', '$p', '64').replace('LocalPort=>$p', "LocalPort=>'$p'") + " else " + SERVE('$p').replace('LocalPort=>$p', "LocalPort=>'$p'") + " fi; done; "
        "for p in 9501 9502 9503; do " + WAITLISTEN('$p') + "; done; "
        "for p in 9501 9502 9503; do " + CLIENTS('$p', 3) + "; done; sleep 1")
STUCK = "ss -Hltn '( sport >= :9501 and sport <= :9503 )' | awk '$2>0{sub(/.*:/, \"\", $4); print $4}'"
b.nt('세 서버 중 멈춘 하나 가려내기',
     '`127.0.0.1` 의 9501·9502·9503 에서 이름이 같은 `webd` 셋이 돕니다. 사용자들이 "가끔 접속하면 한참 멈춘다" 고 합니다. 셋 중 **연결을 꺼내 가지 못해 대기열이 쌓이는 서버의 포트 번호**를 `/tmp/stuck.txt` 에 적으세요. 프로세스를 끄지는 마세요.',
     '프로세스는 모두 살아 있고 포트도 모두 LISTEN 입니다. 차이는 LISTEN 줄의 Recv-Q 에 있습니다.',
     "ss -ltn '( sport >= :9501 and sport <= :9503 )'\nss -Hltn '( sport >= :9501 and sport <= :9503 )' | awk '$2>0{sub(/.*:/, \"\", $4); print $4}' > /tmp/stuck.txt\n\n# 프로세스가 살아 있고 포트가 열려 있어도 앱이 accept 를 못 하면(스레드 고갈, 잠금 대기 등) Recv-Q 가 쌓인다. 상태 점검이 포트 열림만 보면 이런 장애를 놓친다",
     TRIO,
     [chk('포트를 저장했다', '[ -s /tmp/stuck.txt ]'),
      chk('대기열이 쌓인 서버와 같다', 'e=$(' + STUCK + '); [ "$(echo "$e" | grep -c .)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/stuck.txt)" = "$e" ]'),
      chk('세 서버가 모두 살아 있다', '[ "$(ss -Hltn \'( sport >= :9501 and sport <= :9503 )\' | grep -c .)" = 3 ]')])

b.choice('LISTEN 줄과 ESTAB 줄의 Recv-Q',
         '`ss -tn` 에서 Recv-Q 가 0 이 아닌 줄이 보입니다. LISTEN 줄일 때와 ESTAB 줄일 때 뜻이 어떻게 다를까요?',
         'LISTEN 소켓은 데이터를 주고받지 않습니다. 연결을 받아 넘기기만 합니다.',
         ["LISTEN 은 accept 를 기다리는 연결 수, ESTAB 은 안 읽은 바이트 수", "둘 다 커널이 받아 두었지만 앱이 아직 읽지 않은 바이트 수를 뜻한다", "LISTEN 은 지금까지 받은 바이트 수, ESTAB 은 그 소켓에 연결된 클라이언트 수", "둘 다 상대에게 보냈지만 아직 확인(ACK)받지 못한 바이트 수를 뜻한다"], 0,
         'LISTEN 소켓의 Recv-Q 는 핸드셰이크가 끝나 accept 를 기다리는 연결 수이고 Send-Q 는 그 대기열의 크기입니다. ESTAB 소켓에서는 Recv-Q 가 받았지만 앱이 아직 읽지 않은 바이트, Send-Q 가 보냈지만 상대가 확인(ACK)하지 않은 바이트입니다.')

b.choice('대기열이 꽉 찬 서버에 접속하면',
         '리눅스 기본 설정에서 서버의 accept 큐가 꽉 찼을 때 새로 접속하는 클라이언트는 보통 어떻게 겪을까요?',
         '3번 실습에서 클라이언트 소켓이 어떤 상태로 남았는지 떠올려 보세요.',
         ['커널이 SYN 을 버려 클라이언트가 재전송하며 느려지거나 타임아웃이 난다', '커널이 바로 RST 를 보내 Connection refused 가 난다', '대기열이 자동으로 두 배로 늘어나 바로 접속된다', '가장 오래 기다린 연결이 끊기고 새 연결이 들어간다'], 0,
         '리눅스는 대기열이 차면 새 SYN(또는 마지막 ACK)을 조용히 버리고 TcpExtListenOverflows·ListenDrops 를 올립니다. 클라이언트는 재전송을 기다리므로 1초, 3초, 7초처럼 늘어지는 지연이나 타임아웃을 겪습니다. 즉시 거부(RST)로 바꾸는 net.ipv4.tcp_abort_on_overflow 가 있지만 기본은 꺼져 있습니다.')

b.choice('두 개의 대기열',
         '서버 커널에는 연결이 기다리는 곳이 둘 있습니다. 클라이언트의 SYN 을 받고 SYN-ACK 를 보낸 뒤 마지막 ACK 를 기다리는 연결은 어디에 있을까요?',
         '핸드셰이크 3단계(SYN, SYN-ACK, ACK) 중 어디까지 끝났는지에 따라 기다리는 곳이 다릅니다.',
         ['SYN 큐(반쯤 열린 연결), 핸드셰이크가 끝나면 accept 큐로 옮겨진다', 'accept 큐, 앱이 accept 로 꺼내 가면 그때 서버가 ACK 를 보낸다', '소켓의 수신 버퍼, 첫 데이터가 도착하면 그때 ESTAB 이 된다', '서버에는 남지 않고 클라이언트 쪽 SYN-SENT 로만 기다린다'], 0,
         'SYN 을 받은 반쯤 열린 연결은 SYN 큐(SYN-RECV, 크기는 tcp_max_syn_backlog 영향)에, 마지막 ACK 까지 받은 연결은 accept 큐(크기는 listen 백로그와 somaxconn 중 작은 값)에 있습니다. SYN 홍수 공격은 SYN 큐를 노리고, syncookies 는 SYN 큐가 찼을 때도 연결을 받게 해 줍니다.')

b.order('접속이 가끔 멈출 때 서버 쪽 대기열 점검 순서',
        '"가끔 접속하면 몇 초 멈춘다" 는 신고를 받았습니다. 서버에서 대기열 문제인지 확인하는 순서로 놓으세요.',
        '눈에 보이는 현재 상태에서 시작해 원인, 조치 순으로 좁힙니다. 각 단계는 앞 단계의 결과가 있어야 할 수 있습니다.',
        ['앱의 처리 지연이나 백로그 설정을 고친다', 'Recv-Q 가 쌓여 있으면 nstat 의 ListenOverflows 가 오르는지 본다', 'ss -ltn 으로 해당 포트 LISTEN 줄의 Recv-Q·Send-Q 를 본다', 'ListenOverflows 가 오르면 앱이 accept 를 못 하는 이유(스레드·잠금)를 찾는다'], [2, 1, 3, 0],
        'ss -ltn 으로 Recv-Q 가 쌓인 것을 본 뒤에야 넘침 카운터를 확인할 이유가 생기고, 넘침이 확인돼야 앱이 못 꺼내 가는 이유를 찾고, 원인을 알아야 고칠 수 있습니다. 백로그만 키우면 기다리는 줄이 길어질 뿐 앱이 느린 원인은 남습니다.')

if __name__ == '__main__':
    preview(b)
