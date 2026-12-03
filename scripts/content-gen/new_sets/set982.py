import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 982: TCP 손실·흐름 제어·재전송을 직접 일으켜 보기(심화 실습). 네트워크 단원 68, 퀴즈 981 바로 뒤 (2026-12-03, 책 보강 후보 2,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Kurose·Ross 3.4~3.7 — 내용은 새로 씀).
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md). 모두 127.0.0.1(lo) 안에서 한다.
# 손실은 netem 대신 iptables 의 statistic 일치(무작위로 버리기)로 넣는다: 클라우드 검증 커널에 sch_netem 이 없어서다.
#   새로 쓰는 커널 모듈은 xt_statistic 하나(배포 후 점검표에 확인 줄을 더한다). 지연은 넣지 않는다(842 가 netem 으로 다룬다).
# 비교한 세트: 842(netem 지연·손실 넣고 ping·iperf3 로 재기), 615(iperf3 사용법), 418(TCP sysctl 퀴즈), 980(Recv-Q·Send-Q), 840(iptables 기본).
# 새 각도: ss -ti 의 혼잡 제어 이름, 읽지 않는 수신자로 흐름 제어(창 0) 재현, 무작위 손실로 재전송 카운터·처리량 하락 확인,
#   응답이 끊긴 연결의 RTO 지수 백오프, 연결마다 혼잡 제어 고르기.
# 허점(받아들임): 3번 기준값 파일과 4번 JSON 파일은 root 인 학습자가 고칠 수 있다. 3번은 카운터 현재값과, 4번은 규칙 카운터와 함께 본다.

STOP = ("pkill -x iperf3 2>/dev/null; pkill -x perl 2>/dev/null; pkill -x nc 2>/dev/null; pkill -x sleep 2>/dev/null; sleep 0.5; "
        "iptables -F INPUT; iptables -F OUTPUT; iptables -P INPUT ACCEPT; tc qdisc del dev lo root 2>/dev/null; rm -f /tmp/*.txt /tmp/*.json; ip link set lo up; true")
WAITLISTEN = lambda port: f"for i in 1 2 3 4 5 6 7 8 9 10; do ss -Hltn \"sport = :{port}\" | grep -q . && break; sleep 0.2; done"
IPERF = STOP + "; iperf3 -s -D -p 5201 >/dev/null 2>&1; " + WAITLISTEN(5201)
RETR = "nstat -asz TcpRetransSegs | awk '$1==\"TcpRetransSegs\"{print $2}'"
NUM = lambda f: f'v=$(tr -d "[:space:]" < {f}); case "$v" in ""|*[!0-9]*) exit 1;; esac'
LOSSRULE = "iptables -S INPUT | grep -- '--dport 5201' | grep -- 'statistic' | grep -q -- '-j DROP'"

b = SetBuilder(982, 'TCP 손실·흐름 제어 직접 일으키기: ss -ti 읽기, 읽지 않는 수신자, 무작위 손실과 재전송, RTO 백오프, 혼잡 제어 고르기',
               '앞 퀴즈의 원리를 실제 연결로 확인합니다. ss -ti 로 연결의 혼잡 제어를 읽고, 데이터를 읽지 않는 수신자로 흐름 제어를 재현하고, iptables 로 패킷을 무작위로 버려 재전송과 처리량 하락을 재고, 응답이 끊긴 연결의 재전송 간격이 늘어나는 것을 보고, 연결마다 혼잡 제어 알고리즘을 고릅니다.',
               'linux-net', '네트워크', 68, 0, '📉',
               [{"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "iperf3(1)", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/iperf3.1.html"}, {"title": "iptables-extensions(8) statistic", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}], 982)
b.advanced = True
b.use_case = '"전송이 느리다" 는 신고를 받았을 때 손실(재전송)인지, 받는 쪽이 못 읽는 것인지, 상대가 응답을 멈춘 것인지 ss 와 카운터로 가려내는 데 써요.'

# 1: 천천히 보내는 클라이언트 하나가 계속 붙어 있다
SLOWCLIENT = IPERF + "; setsid iperf3 -c 127.0.0.1 -p 5201 -b 1M -t 3600 </dev/null >/dev/null 2>&1 & sleep 2"
CC = "ss -Htin 'dport = :5201' | awk '!/^ESTAB/{print $1; exit}'"
b.nt('ss -ti 로 연결 들여다보기',
     '`127.0.0.1:5201` 의 iperf3 서버에 클라이언트 하나가 천천히 데이터를 보내고 있습니다. `ss -ti` 는 연결마다 TCP 내부 값(혼잡 제어 이름, rtt, rto, cwnd, 재전송 수 등)을 한 줄 더 보여 줍니다. 이 클라이언트 연결(목적지 포트 5201)이 쓰는 **혼잡 제어 알고리즘 이름**을 `/tmp/cc.txt` 에 적으세요.',
     '`ss -tin` 으로 보고, 목적지 포트 필터로 클라이언트 쪽만 고르세요. 알고리즘 이름은 ESTAB 줄 아래 들여 쓴 정보 줄에 있습니다.',
     "ss -tin 'dport = :5201'\nss -Htin 'dport = :5201' | awk '!/^ESTAB/{print $1; exit}' > /tmp/cc.txt\n\n# 같은 줄의 rtt:평균/편차, rto, cwnd(세그먼트 수), retrans:현재/누적 이 981 퀴즈의 값들이다. 기본 알고리즘은 /proc/sys/net/ipv4/tcp_congestion_control 에서 읽을 수 있다",
     SLOWCLIENT,
     [chk('이름을 저장했다', '[ -s /tmp/cc.txt ]'),
      chk('연결이 쓰는 알고리즘과 같다', 'e=$(' + CC + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/cc.txt)" = "$e" ]')])

# 2: 받기만 하고 읽지 않는 수신자에게 20MB 를 보낸다
FLOW = (STOP + "; setsid perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>5,LocalAddr=>\"127.0.0.1\",LocalPort=>9600,ReuseAddr=>1) or die; while($c=$s->accept){push @k,$c}' </dev/null >/dev/null 2>&1 & "
        + WAITLISTEN(9600) + "; (head -c 20000000 /dev/zero | setsid nc 127.0.0.1 9600 >/dev/null 2>&1 &); sleep 3")
RQ = "ss -Htn 'sport = :9600' | awk '/^ESTAB/{print $2; exit}'"
SQ = "ss -Htn 'dport = :9600' | awk '/^ESTAB/{print $3; exit}'"
b.nt('읽지 않는 수신자: 흐름 제어',
     '`127.0.0.1:9600` 의 수신 프로그램은 연결을 받기만 하고 **데이터를 읽지 않습니다.** 보내는 쪽(nc)은 20MB 를 보내려다 멈춰 있습니다.\n\n1. 수신 쪽 소켓(출발 포트 9600)에 **앱이 읽지 않고 쌓인 바이트 수**를 `/tmp/recvq.txt` 에\n2. 보내는 쪽 소켓(목적지 포트 9600)에 **아직 보내지 못하고 쌓인 바이트 수**를 `/tmp/sendq.txt` 에\n\n숫자만 적으세요.',
     '980 에서 본 것처럼 ESTAB 줄의 Recv-Q 는 받았지만 앱이 안 읽은 바이트, Send-Q 는 보냈지만 확인받지 못했거나 아직 못 보낸 바이트입니다. `sport` 와 `dport` 필터로 두 쪽을 나눠 보세요.',
     "ss -tn '( sport = :9600 or dport = :9600 )'\nss -Htn 'sport = :9600' | awk '/^ESTAB/{print $2}' > /tmp/recvq.txt\nss -Htn 'dport = :9600' | awk '/^ESTAB/{print $3}' > /tmp/sendq.txt\nss -tin 'dport = :9600'\n\n# 수신 버퍼가 차면 받는 쪽은 창을 0 으로 광고하고(흐름 제어), 보내는 쪽은 송신 버퍼에 쌓다가 write 가 막힌다. 손실이 아니라서 재전송 수는 늘지 않는다",
     FLOW,
     [chk('두 값을 저장했다', '[ -s /tmp/recvq.txt ] && [ -s /tmp/sendq.txt ]'),
      chk('수신 쪽 값이 맞다', 'e=$(' + RQ + '); [ -n "$e" ] && [ "$e" != 0 ] && [ "$(tr -d "[:space:]" < /tmp/recvq.txt)" = "$e" ]'),
      chk('보내는 쪽 값이 맞다', 'e=$(' + SQ + '); [ -n "$e" ] && [ "$e" != 0 ] && [ "$(tr -d "[:space:]" < /tmp/sendq.txt)" = "$e" ]')])

# 3: 학습자가 무작위 손실 규칙을 넣고 짧게 전송해 재전송 수를 읽는다
LOSS = IPERF + "; " + RETR + " > /var/tmp/.retr_base"
b.nt('무작위 손실 넣고 재전송 세기',
     '5201 로 가는 TCP 패킷의 **5%를 무작위로 버리는** 규칙을 INPUT 에 넣고, `iperf3 -c 127.0.0.1 -t 3` 으로 3초 동안 보낸 뒤 결과의 sender 줄에 나온 **재전송 수(Retr)** 를 `/tmp/retr.txt` 에 적으세요. 규칙은 지우지 말고 두세요.\n\n무작위로 버리는 규칙은 `-m statistic --mode random --probability 0.05` 를 붙여 만듭니다. 예: `iptables -A INPUT -p tcp --dport 포트 -m statistic --mode random --probability 0.05 -j DROP`',
     'iperf3 결과 맨 아래 두 줄 중 sender 줄의 Retr 열입니다. 규칙이 실제로 패킷을 버렸는지는 `iptables -L INPUT -v -n` 의 pkts 로 확인합니다.',
     "iptables -A INPUT -p tcp --dport 5201 -m statistic --mode random --probability 0.05 -j DROP\niperf3 -c 127.0.0.1 -t 3\niperf3 -c 127.0.0.1 -t 3 | awk '/sender/{print $(NF-1)}' > /tmp/retr.txt\niptables -L INPUT -v -n\nnstat -az TcpRetransSegs\n\n# 두 번째 iperf3 는 숫자만 뽑으려고 한 번 더 돌린 것이다. 눈으로 읽은 값을 적어도 된다. 버린 패킷만큼 보내는 쪽이 다시 보내고(Retr), 손실을 혼잡 신호로 보아 창을 줄여 처리량이 크게 떨어진다",
     LOSS,
     [chk('무작위로 버리는 규칙이 있다', LOSSRULE),
      chk('규칙이 실제로 패킷을 버렸다', "iptables -L INPUT -v -n -x | awk '$3==\"DROP\" && /statistic/ && /dpt:5201/{if($1>0) f=1} END{exit !f}'"),
      chk('저장한 재전송 수가 카운터와 맞는다',
          NUM('/tmp/retr.txt') + '; b=$(cat /var/tmp/.retr_base 2>/dev/null || echo 0); c=$(' + RETR + '); [ "$v" -gt 0 ] && [ "$v" -le $((c - b)) ]')])

# 4: 손실 있는 결과와 없는 결과를 JSON 으로 남겨 비교한다
BPS = lambda f: ("perl -MJSON::PP -e 'local $/; open F, \"<" + f + "\" or exit 1; my $j = decode_json(<F>); print int($j->{end}{sum_sent}{bits_per_second})'")
RTS = lambda f: ("perl -MJSON::PP -e 'local $/; open F, \"<" + f + "\" or exit 1; my $j = decode_json(<F>); print int($j->{end}{sum_sent}{retransmits})'")
b.nt('손실이 처리량을 얼마나 깎나',
     '같은 3초 전송을 **손실 규칙이 있을 때와 없을 때** 한 번씩 해서 결과를 JSON 으로 남기세요(`iperf3 -J` 는 결과를 JSON 으로 출력합니다).\n\n1. 앞 문제(3번)와 같은 5% 손실 규칙(`-m statistic --mode random --probability 0.05`)을 넣고 `iperf3 -c 127.0.0.1 -t 3 -J > /tmp/lossy.json`\n2. 규칙을 지우고 `iperf3 -c 127.0.0.1 -t 3 -J > /tmp/clean.json`\n\n끝났을 때 손실 규칙은 남아 있지 않아야 합니다. 손실 없는 쪽이 눈에 띄게(세 배 넘게) 빨라야 합니다. 두 번째 실행이 `server is busy` 로 실패하면 몇 초 뒤 다시 하세요.',
     '규칙은 넣을 때 쓴 `-A` 를 `-D` 로 바꾸면 지워집니다. 두 파일의 `end.sum_sent.bits_per_second` 를 비교해 보세요.',
     "iptables -A INPUT -p tcp --dport 5201 -m statistic --mode random --probability 0.05 -j DROP\niperf3 -c 127.0.0.1 -t 3 -J > /tmp/lossy.json\niptables -D INPUT -p tcp --dport 5201 -m statistic --mode random --probability 0.05 -j DROP\niperf3 -c 127.0.0.1 -t 3 -J > /tmp/clean.json\ngrep -A8 '\"sum_sent\"' /tmp/lossy.json /tmp/clean.json | grep -E 'bits_per_second|retransmits'\n\n# 5% 만 버려도 손실 기반 혼잡 제어(CUBIC)는 창을 거듭 줄여 처리량이 몇 분의 일로 떨어진다. 손실이 있는 경로에서 BBR 이 덜 느려지는 이유다(981)",
     IPERF,
     [chk('두 결과 파일이 있다', '[ -s /tmp/lossy.json ] && [ -s /tmp/clean.json ]'),
      chk('손실 있는 전송에 재전송이 있었다', 'r=$(' + RTS('/tmp/lossy.json') + ') && [ "$r" -gt 0 ]'),
      chk('손실 없는 전송이 세 배 넘게 빠르다', 'l=$(' + BPS('/tmp/lossy.json') + ') && c=$(' + BPS('/tmp/clean.json') + ') && [ "$l" -gt 0 ] && [ "$c" -gt $((l * 3)) ]'),
      chk('손실 규칙이 남아 있지 않다', '! ' + LOSSRULE)])

# 5: 1초마다 한 줄 보내는 연결이 있다. 학습자가 그 포트를 막아 응답을 끊는다
TICK = (STOP + "; setsid perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Listen=>5,LocalAddr=>\"127.0.0.1\",LocalPort=>9700,ReuseAddr=>1) or die; while($c=$s->accept){while(<$c>){}}' </dev/null >/dev/null 2>&1 & "
        + WAITLISTEN(9700) + "; (setsid sh -c 'while true; do echo tick; sleep 1; done | nc 127.0.0.1 9700' </dev/null >/dev/null 2>&1 &); sleep 1")
BACKOFF = "ss -Htin 'dport = :9700' | grep -o 'backoff:[0-9]*' | head -1 | cut -d: -f2"
b.nt('응답이 끊긴 연결: 재전송 간격이 늘어난다',
     '`127.0.0.1:9700` 으로 1초마다 한 줄씩 보내는 연결이 있습니다. 9700 으로 가는 TCP 패킷을 **모두 버리는** 규칙을 INPUT 에 넣어 상대가 갑자기 사라진 것처럼 만드세요. 10초쯤 기다린 뒤 `ss -tin` 으로 이 연결(목적지 포트 9700)을 보고, 재전송 간격을 몇 번 두 배로 늘렸는지 나타내는 **backoff 값**을 `/tmp/backoff.txt` 에 숫자만 적으세요. 규칙은 그대로 두세요.',
     '모두 버리는 규칙은 statistic 없이 `-p tcp --dport 9700 -j DROP` 입니다. backoff 는 확인이 안 올 때만 `ss -ti` 줄에 나타나고, 같은 줄의 rto 도 함께 커집니다.',
     "iptables -A INPUT -p tcp --dport 9700 -j DROP\nsleep 10\nss -tin 'dport = :9700'\nss -Htin 'dport = :9700' | grep -o 'backoff:[0-9]*' | cut -d: -f2 > /tmp/backoff.txt\n\n# 확인이 안 오면 RTO 를 두 배씩 늘려 다시 보낸다(200ms → 400ms → 800ms …). 이 횟수가 tcp_retries2(기본 15, 약 15분)에 닿으면 연결을 끊는다. 상대가 사라진 연결이 한참 뒤에야 오류가 나는 이유다",
     TICK,
     [chk('모두 버리는 규칙이 있다', "iptables -S INPUT | grep -- '--dport 9700' | grep -v statistic | grep -q -- '-j DROP'"),
      chk('저장한 값이 지금 연결의 값을 넘지 않는다', NUM('/tmp/backoff.txt') + '; e=$(' + BACKOFF + '); [ -n "$e" ] && [ "$v" -ge 2 ] && [ "$v" -le "$e" ]')])

# 6: 연결마다 혼잡 제어 고르기 (reno 는 커널에 늘 들어 있다)
b.nt('연결마다 혼잡 제어 고르기',
     '혼잡 제어 알고리즘은 시스템 기본값과 달리 **연결마다** 고를 수 있습니다. iperf3 는 `-C 이름` 으로 고릅니다. `reno` 를 쓰는 클라이언트를 `-b 1M -t 600` 으로 띄워 **백그라운드에서 계속 돌게** 하세요(서버는 `127.0.0.1:5201`).',
     '`iperf3 -c 주소 -C 알고리즘 -b 1M -t 600 &` 처럼 끝에 `&` 를 붙입니다. 띄운 뒤 `ss -tin` 으로 그 연결의 첫 낱말을 확인하세요.',
     "iperf3 -c 127.0.0.1 -C reno -b 1M -t 600 > /dev/null &\nsleep 2\nss -tin 'dport = :5201'\n\n# 쓸 수 있는 목록은 /proc/sys/net/ipv4/tcp_available_congestion_control 에 있다. 시스템 기본값을 바꾸는 sysctl 은 이 실습 환경에서 읽기 전용이지만, 프로그램이 소켓 옵션(TCP_CONGESTION)으로 연결마다 고르는 것은 된다",
     IPERF,
     [chk('reno 를 쓰는 iperf3 연결이 있다', "ss -Htin 'dport = :5201' | grep -q '^[[:space:]]*reno '")])

b.choice('재전송이 많은데 Recv-Q 는 비어 있다',
         '느리다는 서버에서 `ss -ti` 를 보니 retrans 누적이 계속 늘고, 수신 쪽 Recv-Q 는 늘 0 입니다. 가장 먼저 의심할 곳은?',
         '흐름 제어 문제라면 수신 쪽 버퍼가 차 있어야 합니다.',
         ['두 서버 사이 경로에서 패킷이 버려지고 있다', '받는 쪽 앱이 데이터를 읽지 않고 있다', '서버의 listen 대기열이 꽉 찼다', '보내는 쪽 앱이 write 를 너무 늦게 한다'], 0,
         '재전송이 늘고 수신 버퍼는 비어 있다면 데이터가 중간에서 사라지는 것이라 경로의 손실(혼잡한 링크, 오류 난 포트, 방화벽 정책)을 봅니다. 받는 앱이 안 읽으면 Recv-Q 가 차고 재전송은 늘지 않습니다(2번). listen 대기열은 새 연결의 문제이고, 앱이 늦게 쓰면 재전송이 아니라 빈 시간이 생깁니다.')

b.order('"전송이 느리다" 를 TCP 쪽에서 좁히는 순서',
        '파일 전송이 느리다는 신고를 받았습니다. 보내는 서버에서 TCP 관점으로 원인을 좁히는 순서로 놓으세요.',
        '한 연결의 상세에서 시스템 전체로 넓혀 가는 방향을 생각해 보세요. 각 단계는 앞 단계의 결과가 있어야 할 수 있습니다.',
        ['원인에 따라 경로·수신 앱·창 크기 중 하나를 고친다', 'nstat 의 TcpRetransSegs 가 시간이 지나며 오르는지 본다', 'ss -ti 로 그 연결의 rtt·cwnd·retrans 와 양쪽 큐를 본다', '재전송이 늘면 손실 구간을, 수신 큐가 차면 받는 앱을 조사한다'], [2, 1, 3, 0],
        '그 연결의 상태(ss -ti: rtt 가 긴지, 재전송이 있는지, 어느 쪽 큐가 찼는지) → 시스템 전체에서 재전송이 계속 느는지(nstat) → 손실이면 경로(mtr·장비 카운터), 수신 큐면 받는 앱을 조사 → 고치기 순입니다.')

if __name__ == '__main__':
    preview(b)
