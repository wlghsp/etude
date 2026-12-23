import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1278: 네트워크 단원 68(ip·ss·tc 도구 다루기) 실습 — 실습 4개(퀴즈 없음). 단원 68 은 실습 31%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 587(ip·ss 실전 점검), 759(출력 읽기: 주소 수명·플래그·Recv-Q·retrans·tc class 샘플), 434(ss 퀴즈: 상태·포트 필터),
#   565(TCP 상태 만들기·CLOSE_WAIT 정리), 980(백로그), 982(ss -ti·손실), 996(veth·MTU·NO-CARRIER·promisc), 998(주소 라벨·수명·scope·
#   proto static·unreachable), 1134(ss -K·route save/restore·ip rule), 842(netem)·988(tbf·htb shaping vs hashlimit), 437(tc 퀴즈),
#   617(ip -s link 샘플 읽기), 843·844(경로·metric·replace), 1142·1250(소켓 동작).
#   겹치지 않게: 1) ss 상태 필터(close-wait)와 src·dport 를 함께 써서 루프백에서 양 끝이 두 번 잡히는 함정을 피해 세기(1134 는 -K 로 끊기,
#   565 는 상태 만들기), 2) ip -s link 두 번 떠서 누적이 아니라 지금 초당 패킷으로 가장 바쁜 장치 찾기(617 은 샘플의 오류 카운터),
#   3) ip -ts monitor route 로 잠깐 생겼다 사라지는 경로와 주기를 잡고 그 원인 프로세스 멈추기, 4) tc -s class 의 dropped 로 버리는
#   htb 클래스를 찾아 tc class change 로 그 클래스만 올리기(988 은 tbf·htb 로 제한을 거는 쪽, 759 는 샘플에서 rate 읽기).
#   grep 결과(2026-12-15): 'ip monitor'·'ip -ts'·'tc -s class'·'state close-wait'·'class change' 는 new_sets·migrations·스냅샷에 없었다.
# 샌드박스 linux-net(etude-linux-net, NET_ADMIN, --network none). veth 쌍 한쪽에 주소와 고정 이웃(nud permanent)을 넣어 그쪽으로 UDP 를
#   보내면 실제로 장치를 지나간다(상대 쪽은 받아서 버린다). 클라우드 검증 커널의 qdisc 는 htb·tbf·pfifo·bfifo 만 있고 분류기는 u32 만 있다(실측).
#   htb 잎에 pfifo limit 30 을 달아야 버림(dropped)이 생긴다: 기본 잎 큐는 txqueuelen(1000) 이라 UDP 소켓 버퍼가 먼저 막힌다(실측).
#   PID 1 이 sleep 이라 죽은 프로세스는 좀비로 남는다: 살아 있는지는 /proc/PID/stat 의 상태(Z 아님)로 본다. 기대값은 /var/tmp/.lab_1278_* (위협 모델 안).
#   시험 컨테이너에 다른 실습의 프로세스·주소가 남아 있을 수 있어 정리는 이 세트가 만든 것(/usr/local/lib/lab1278, /opt/netagent, 장치 이름)만 한다.

L = '/usr/local/lib/lab1278'
CLEAN = (f"pkill -f '^perl {L}/' 2>/dev/null; pkill -f '^sh /opt/netagent/' 2>/dev/null; "
         "for d in uplink1 uplink2 uplink3 uplink4 wan0; do ip link del $d 2>/dev/null; done; ip addr flush dev lo to 10.66.0.0/16 2>/dev/null; "
         f"rm -rf {L} /opt/netagent /var/tmp/.lab_1278_* /tmp/db_conns.txt /tmp/busy.txt /tmp/flap.txt /tmp/drop_class.txt; mkdir -p {L}; ip link set lo up; sleep 0.3; "
         "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); ")
ALIVE = 'alive() { [ -r /proc/$1/stat ] && [ "$(cut -d")" -f2 /proc/$1/stat | awk \'{print $1}\')" != Z ]; }; '

b = SetBuilder(1278, 'ip·ss·tc 손연습 3: 상태로 거른 DB 연결 세기, 지금 가장 바쁜 장치, 잠깐 생겼다 사라지는 경로, 패킷을 버리는 tc 클래스',
               'ss 의 상태 필터와 주소·포트 조건으로 한쪽 끝의 연결만 세고, ip -s link 를 두 번 떠서 지금 가장 많이 보내는 장치를 찾습니다. '
               'ip monitor 로 잠깐 생겼다 사라지는 경로와 그 주기를 잡아 원인을 멈추고, tc -s class 의 dropped 로 패킷을 버리는 클래스를 찾아 그 클래스만 고칩니다.',
               'linux-net', '네트워크', 68, 0, '📡',
               [{"title": "ss(8): STATE-FILTER, EXPRESSION", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"},
                {"title": "ip(8): -s, -ts", "url": "https://man7.org/linux/man-pages/man8/ip.8.html"},
                {"title": "ip-monitor(8)", "url": "https://man7.org/linux/man-pages/man8/ip-monitor.8.html"},
                {"title": "tc-htb(8)", "url": "https://man7.org/linux/man-pages/man8/tc-htb.8.html"}], 1278)
b.use_case = 'DB 연결이 어느 상태로 몇 개 남았는지, 지금 어느 회선이 바쁜지, 누가 경로를 몰래 넣었다 빼는지, 어떤 트래픽이 큐에서 버려지는지를 명령으로 바로 확인할 때 써요.'

# 1 ss 상태 필터 + src·dport
CONNS = r'''use IO::Socket::INET; my (%L, @k);
for my $p (5432, 6379) { $L{$p} = IO::Socket::INET->new(LocalAddr=>"127.0.0.1", LocalPort=>$p, Listen=>256, ReuseAddr=>1) or die "listen $p: $!" }
for (@ARGV) { my ($a, $p, $e, $w) = split /:/;
  for my $i (1 .. $e + $w) { my $c = IO::Socket::INET->new(PeerAddr=>"127.0.0.1", PeerPort=>$p, LocalAddr=>$a) or die "conn: $!"; push @k, $c;
    my $s = $L{$p}->accept; if ($i <= $w) { close $s } else { push @k, $s } } }
open my $f, ">", "/var/tmp/.lab_1278_ready"; close $f; sleep 3600 while 1;'''
S1 = CLEAN + f"cat > {L}/conns.pl <<'EOF'\n{CONNS}\nEOF\n" + r'''E=$((3 + r % 7)); W=$((2 + r / 7 % 5))
e2=$((2 + r / 37 % 4)); w2=$((1 + r / 151 % 3)); e3=$((2 + r / 557 % 5)); w3=$((1 + r / 2003 % 3))
(setsid perl ''' + L + r'''/conns.pl 127.0.0.12:5432:$E:$W 127.0.0.11:5432:$e2:$w2 127.0.0.12:6379:$e3:$w3 >/dev/null 2>&1 &)
i=0; while [ $i -lt 50 ] && [ ! -f /var/tmp/.lab_1278_ready ]; do sleep 0.1; i=$((i+1)); done
echo "$E $W" > /var/tmp/.lab_1278_q1'''

K1 = 'set -- $(cat /var/tmp/.lab_1278_q1); '
b.nt('앱 서버에서 DB 로 간 연결을 상태별로 세기',
     '이 서버에는 DB(`127.0.0.1:5432`)와 캐시(`127.0.0.1:6379`)가 떠 있고, 여러 앱 서버가 붙어 있습니다'
     '(이 실습에서는 앱 서버를 같은 장비의 `127.0.0.11`, `127.0.0.12` 주소로 흉내 냈습니다). '
     'DB 쪽에서 먼저 끊었는데 앱이 소켓을 닫지 않아 `CLOSE-WAIT` 로 남은 연결이 있다는 신고입니다.\n\n'
     '**앱 서버 `127.0.0.12` 에서 DB 의 5432 포트로 맺은 연결**을 앱 쪽 소켓 기준으로 세어 `/tmp/db_conns.txt` 에 두 줄로 적으세요.\n\n'
     '- 첫째 줄: `ESTABLISHED` 상태인 연결 수 (숫자만)\n'
     '- 둘째 줄: `CLOSE-WAIT` 상태인 연결 수 (숫자만)\n\n'
     '연결이 같은 장비 안에 있어서 `ss` 에는 한 연결이 앱 쪽과 DB 쪽 소켓 두 줄로 보입니다. 앱 쪽 소켓만 세세요.',
     '`ss -tn state 상태이름` 으로 상태를 고르고, 뒤에 `src 주소` 와 `"( dport = :5432 )"` 를 붙이면 출발지가 그 주소이고 목적지 포트가 5432 인 소켓, '
     '즉 앱 쪽 소켓만 남습니다. 상태 이름은 `established`, `close-wait` 처럼 소문자로 씁니다. `-H` 는 머리줄을 빼서 `wc -l` 로 세기 좋습니다. '
     '`grep 127.0.0.12 | grep 5432` 로 세면 DB 쪽 소켓(상대가 127.0.0.12)까지 함께 잡힐 수 있습니다.',
     "ss -tan | head                              # 같은 연결이 두 줄로 보이는 것 확인\n"
     "e=$(ss -Htn state established src 127.0.0.12 '( dport = :5432 )' | wc -l)\n"
     "w=$(ss -Htn state close-wait src 127.0.0.12 '( dport = :5432 )' | wc -l)\n"
     "printf '%s\\n%s\\n' \"$e\" \"$w\" > /tmp/db_conns.txt\n"
     "cat /tmp/db_conns.txt\n\n"
     "# DB 쪽 소켓은 src 가 127.0.0.1:5432 라서 위 필터에 걸리지 않는다\n"
     "# CLOSE-WAIT 는 상대가 FIN 을 보냈는데 이쪽 앱이 아직 close 하지 않은 상태다. 앱이 닫을 때까지 남는다",
     S1,
     [chk('첫째 줄: 127.0.0.12 → 5432 ESTABLISHED 수가 맞다',
          K1 + '[ "$(sed -n 1p /tmp/db_conns.txt 2>/dev/null | tr -d " \\r")" = "$1" ]'),
      chk('둘째 줄: 127.0.0.12 → 5432 CLOSE-WAIT 수가 맞다',
          K1 + '[ "$(sed -n 2p /tmp/db_conns.txt 2>/dev/null | tr -d " \\r")" = "$2" ]')])

# 2 ip -s link 두 번 떠서 지금 바쁜 장치
TX = r'''use IO::Socket::INET; my @s;
for (@ARGV) { my ($d, $n) = split /:/; push @s, [IO::Socket::INET->new(Proto=>"udp", PeerAddr=>"$d:9") || die, $n] }
my $x = "x" x 64; while (1) { for my $t (@s) { send($t->[0], $x, 0) for 1 .. $t->[1] } select(undef, undef, undef, 0.1) }'''
S2 = CLEAN + f"cat > {L}/tx.pl <<'EOF'\n{TX}\nEOF\n" + r'''for n in 1 2 3 4; do ip link add uplink$n type veth peer name sw$n; ip link set uplink$n up; ip link set sw$n up
  ip addr add 10.78.$n.1/24 dev uplink$n; ip neigh replace 10.78.$n.2 lladdr 02:00:00:00:00:0$n dev uplink$n nud permanent; done
B=$((1 + r % 4)); O=$((1 + (B + r / 4 % 3) % 4))
perl -MIO::Socket::INET -e '$s=IO::Socket::INET->new(Proto=>"udp",PeerAddr=>shift) or die; send($s,"x"x64,0) for 1..300000' 10.78.$O.2:9
a=""; for n in 1 2 3 4; do if [ $n = $B ]; then c=60; else c=$((3 + (r / (n * 13)) % 12)); fi; a="$a 10.78.$n.2:$c"; done
(setsid perl ''' + L + r'''/tx.pl $a >/dev/null 2>&1 &)
echo "uplink$B" > /var/tmp/.lab_1278_q2'''

b.nt('지금 가장 많이 보내는 장치 찾기',
     '이 서버에는 회선이 넷(`uplink1`~`uplink4`) 있습니다. 모니터링에 "지금 한 회선으로 트래픽이 몰린다"는 경보가 떴습니다. '
     '회선마다 무엇을 보내는지는 모르지만, 커널이 장치마다 세는 카운터로 찾을 수 있습니다.\n\n'
     '**지금 초당 보내는(TX) 패킷이 가장 많은 회선**을 찾아 `/tmp/busy.txt` 에 두 줄로 적으세요.\n\n'
     '- 첫째 줄: 장치 이름 (예: `uplink1`)\n'
     '- 둘째 줄: 그 장치가 지금 초당 보내는 패킷 수 (정수, 대략이면 됩니다)\n\n'
     '카운터는 장치가 생긴 뒤로 쌓인 값입니다. 예전에 한꺼번에 많이 보낸 장치가 있을 수 있습니다.',
     '`ip -s link show dev 장치` 의 `TX:` 아래 `packets` 가 지금까지 보낸 패킷 수입니다. 이 값은 쌓이기만 하므로 가장 큰 값이 지금 바쁜 장치라는 뜻은 아닙니다. '
     '몇 초 간격으로 두 번 읽어 차이를 간격(초)으로 나누면 지금의 초당 패킷 수가 됩니다. '
     '같은 값이 `/sys/class/net/장치/statistics/tx_packets` 에도 있습니다.',
     "ip -s link show | grep -A1 TX:             # 누적값: 가장 큰 장치가 지금 바쁜 장치는 아니다\n"
     "for d in uplink1 uplink2 uplink3 uplink4; do echo \"$d $(cat /sys/class/net/$d/statistics/tx_packets)\"; done > /tmp/a\n"
     "sleep 2\n"
     "for d in uplink1 uplink2 uplink3 uplink4; do echo \"$d $(cat /sys/class/net/$d/statistics/tx_packets)\"; done > /tmp/b\n"
     "paste /tmp/a /tmp/b | awk '{print $1, int(($4 - $2) / 2)}' | sort -k2 -n | tail -1 | tr ' ' '\\n' > /tmp/busy.txt\n"
     "cat /tmp/busy.txt",
     S2,
     [chk('첫째 줄: 지금 가장 바쁜 장치를 골랐다',
          '[ "$(sed -n 1p /tmp/busy.txt 2>/dev/null | tr -d " \\r")" = "$(cat /var/tmp/.lab_1278_q2)" ]'),
      chk('둘째 줄: 초당 패킷 수가 지금 잰 값과 30% 안에서 맞다',
          'd=$(cat /var/tmp/.lab_1278_q2); v=$(sed -n 2p /tmp/busy.txt 2>/dev/null | tr -d " \\r"); case "$v" in ""|*[!0-9]*) exit 1;; esac; '
          'a=$(cat /sys/class/net/$d/statistics/tx_packets); sleep 2; z=$(cat /sys/class/net/$d/statistics/tx_packets); '
          'awk -v v=$v -v p=$(( (z - a) / 2 )) \'BEGIN{ d = v - p; if (d < 0) d = -d; exit !(p > 0 && d <= p * 0.3) }\'')])

# 3 ip -ts monitor route 로 깜빡이는 경로와 주기 잡기
S3 = CLEAN + r'''ip link add uplink1 type veth peer name sw1; ip link set uplink1 up; ip link set sw1 up; ip addr add 10.78.1.1/24 dev uplink1
T=$((2 + r % 3)); P=10.$((80 + r / 3 % 60)).$((r / 211 % 250)).0/24; H=10.66.$((r / 7 % 250)).$((1 + r / 1999 % 250))
mkdir -p /opt/netagent
o=$((r / 13 % 3)); i=0; for n in a b c; do if [ $i = $o ]; then F=$n; fi; i=$((i+1)); done
for n in a b c; do
  if [ $n = $F ]; then printf 'while :; do\n  ip route add %s dev uplink1 2>/dev/null\n  sleep 0.3\n  ip route del %s dev uplink1 2>/dev/null\n  sleep %s.7\ndone\n' $P $P $((T - 1)) > /opt/netagent/agent-$n.sh
  elif [ $n = a ] || { [ $F = a ] && [ $n = b ]; }; then printf 'while :; do\n  ip addr replace %s/32 dev lo valid_lft 30 preferred_lft 30\n  sleep 5\ndone\n' $H > /opt/netagent/agent-$n.sh
  else printf 'while :; do\n  date +%%s > /var/tmp/netagent-heartbeat\n  sleep 4\ndone\n' > /opt/netagent/agent-$n.sh; fi
done
for n in a b c; do (setsid sh /opt/netagent/agent-$n.sh >/dev/null 2>&1 &); done
sleep 0.3; for n in a b c; do pgrep -f "^sh /opt/netagent/agent-$n.sh" | head -1 > /var/tmp/.lab_1278_pid_$n; done
echo "$P $T $F" > /var/tmp/.lab_1278_q3'''

K3 = 'set -- $(cat /var/tmp/.lab_1278_q3); '
b.nt('잠깐 생겼다 사라지는 경로 잡기',
     '"몇 초에 한 번씩 어떤 대역으로 가는 연결이 엉뚱한 회선으로 샌다"는 신고입니다. 그런데 `ip route` 를 쳐 보면 이상한 경로가 보이지 않습니다. '
     '`/opt/netagent/` 의 관리 에이전트 셋(`agent-a.sh`, `agent-b.sh`, `agent-c.sh`) 중 하나가 경로를 잠깐 넣었다가 빼는 것으로 보입니다.\n\n'
     '1. 잠깐 생겼다 사라지는 **경로의 대역**(예: `10.1.2.0/24`)을 `/tmp/flap.txt` 첫째 줄에, 그 경로가 **다시 생기는 주기(초, 정수)**를 둘째 줄에 적으세요.\n'
     '2. 그 경로를 넣고 빼는 **에이전트 프로세스만** 멈추세요. 나머지 두 에이전트는 그대로 둡니다.\n'
     '3. 멈춘 뒤 그 경로가 남아 있으면 지우세요.',
     '`ip monitor route` 는 경로 표가 바뀔 때마다 한 줄씩 찍고, 지워질 때는 앞에 `Deleted` 를 붙입니다. '
     '`ip -ts monitor route` 처럼 `-ts` 를 주면 줄마다 시각이 붙어 주기를 잴 수 있습니다. 몇 초 동안만 받아 두려면 `timeout 10 ip -ts monitor route` 처럼 씁니다. '
     '찾은 대역으로 `/opt/netagent/` 의 스크립트를 찾고, `ps -eo pid,args` 로 그 스크립트를 돌리는 프로세스를 찾습니다.',
     "ip route                                      # 대부분의 순간에는 보이지 않는다\n"
     "timeout 10 ip -ts monitor route | tee /tmp/mon.log\n"
     "p=$(grep -v Deleted /tmp/mon.log | awk '{print $2}' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')\n"
     "# 같은 대역이 다시 생긴 시각 둘의 차이 = 주기\n"
     "grep -v Deleted /tmp/mon.log | grep \" $p \" | sed 's/^\\[[^T]*T\\([^]]*\\)\\].*/\\1/' | head -2 \\\n"
     "  | awk -F: '{t = $1 * 3600 + $2 * 60 + $3; if (NR == 2) printf \"%d\\n\", t - s + 0.5; s = t}' > /tmp/period\n"
     "printf '%s\\n%s\\n' \"$p\" \"$(cat /tmp/period)\" > /tmp/flap.txt; cat /tmp/flap.txt\n"
     "f=$(grep -l \"$p\" /opt/netagent/*.sh); echo \"$f\"\n"
     "ps -eo pid,args | grep \"[s]h $f\"\n"
     "kill $(ps -eo pid,args | awk -v f=\"$f\" '$2 == \"sh\" && $3 == f {print $1}')\n"
     "sleep 0.5; ip route del \"$p\" 2>/dev/null; ip route",
     S3,
     [chk('첫째 줄: 깜빡이는 경로의 대역이 맞다',
          K3 + '[ "$(sed -n 1p /tmp/flap.txt 2>/dev/null | tr -d " \\r")" = "$1" ]'),
      chk('둘째 줄: 다시 생기는 주기(초)가 맞다',
          K3 + '[ "$(sed -n 2p /tmp/flap.txt 2>/dev/null | tr -d " \\r")" = "$2" ]'),
      chk('경로를 넣고 빼던 에이전트가 멈췄고, 그 경로가 남아 있지 않다',
          ALIVE + K3 + '! alive "$(cat /var/tmp/.lab_1278_pid_$3)" && sleep 1 && ! ip route show "$1" | grep -q .'),
      chk('나머지 두 에이전트는 살아 있다',
          ALIVE + K3 + 'for n in a b c; do [ $n = $3 ] && continue; alive "$(cat /var/tmp/.lab_1278_pid_$n)" || exit 1; done')])

# 4 tc -s class 로 버리는 htb 클래스 찾고 그 클래스만 올리기
UDP = r'''use IO::Socket::INET; my @s = map { IO::Socket::INET->new(Proto=>"udp", PeerAddr=>"10.79.0.2:$_") || die } @ARGV;
my $x = "x" x 1000; while (1) { for my $s (@s) { send($s, $x, 0) for 1 .. 20 } select(undef, undef, undef, 0.1) }'''
S4 = CLEAN + f"cat > {L}/udp.pl <<'EOF'\n{UDP}\nEOF\n" + r'''ip link add wan0 type veth peer name isp0; ip link set wan0 up; ip link set isp0 up
ip addr add 10.79.0.1/24 dev wan0; ip neigh replace 10.79.0.2 lladdr 02:00:00:00:00:79 dev wan0 nud permanent
S=$((1 + r % 3)); SR=$((800 + r / 3 % 3 * 200))kbit
tc qdisc add dev wan0 root handle 1: htb default 30
for c in 1 2 3; do if [ $c = $S ]; then rt=$SR; else rt=4mbit; fi
  tc class add dev wan0 parent 1: classid 1:${c}0 htb rate $rt ceil $rt
  tc qdisc add dev wan0 parent 1:${c}0 handle ${c}0: pfifo limit 30
  tc filter add dev wan0 parent 1: protocol ip prio 1 u32 match ip dport 500$c 0xffff flowid 1:${c}0; done
(setsid perl ''' + L + r'''/udp.pl 5001 5002 5003 >/dev/null 2>&1 &)
echo "1:${S}0" > /var/tmp/.lab_1278_q4
tc qdisc show dev wan0 > /var/tmp/.lab_1278_q4_qdisc; tc filter show dev wan0 > /var/tmp/.lab_1278_q4_filter
for c in 1 2 3; do [ $c = $S ] || tc class show dev wan0 classid 1:${c}0; done > /var/tmp/.lab_1278_q4_others
i=0; while [ $i -lt 30 ] && ! tc -s class show dev wan0 classid 1:${S}0 | grep -q 'dropped [1-9]'; do sleep 0.2; i=$((i+1)); done'''

DROPS = "tc -s class show dev wan0 | sed -n 's/.*dropped \\([0-9]*\\).*/\\1/p' | awk '{s += $1} END{print s + 0}'"
b.nt('패킷을 버리는 tc 클래스 찾아 그 클래스만 올리기',
     '회선 `wan0` 에는 `htb` 로 나눈 클래스 셋(`1:10`, `1:20`, `1:30`)이 있고, 목적지 포트로 트래픽을 나눠 담습니다. '
     '세 종류 트래픽은 모두 비슷한 양(약 1.6Mbit/s)으로 나가는데, 그중 하나만 데이터가 군데군데 빠진다는 신고입니다.\n\n'
     '1. `tc` 통계로 **패킷을 버리고 있는 클래스**를 찾아 classid(예: `1:10`)를 `/tmp/drop_class.txt` 에 적으세요.\n'
     '2. 그 클래스의 **`rate` 와 `ceil` 을 다른 두 클래스와 같은 `4mbit`** 로 바꿔 더는 버리지 않게 하세요.\n\n'
     '다른 두 클래스, 필터, 클래스마다 달린 `pfifo` 큐(limit 30)는 그대로 둡니다. 클래스를 새로 만들지 말고 이미 있는 클래스의 값만 바꾸세요.',
     '`tc -s class show dev wan0` 는 클래스마다 `Sent`, `dropped`, `overlimits` 와 지금 쌓인 `backlog` 를 보여 줍니다. 누적값이라 몇 초 뒤 다시 보고 늘어나는 쪽을 찾습니다. '
     '`tc -s qdisc show dev wan0` 의 잎 큐(`pfifo`)에서도 같은 dropped 를 볼 수 있습니다. '
     '이미 있는 클래스의 값은 `tc class change dev 장치 parent 1: classid 그클래스 htb rate ... ceil ...` 로 바꿉니다.',
     "tc -s class show dev wan0\n"
     "sleep 2; tc -s class show dev wan0           # dropped 가 늘어나는 클래스, rate 가 낮은 클래스 확인\n"
     "c=$(tc -s class show dev wan0 | awk '/^class/{id=$3} /dropped [1-9]/{print id}')\n"
     "echo \"$c\" > /tmp/drop_class.txt\n"
     "tc class change dev wan0 parent 1: classid \"$c\" htb rate 4mbit ceil 4mbit\n"
     "sleep 2; tc -s class show dev wan0           # 그 클래스의 dropped 가 더 늘지 않는다",
     S4,
     [chk('버리던 클래스를 찾아 적었다',
          '[ "$(sed -n 1p /tmp/drop_class.txt 2>/dev/null | tr -d " \\r")" = "$(cat /var/tmp/.lab_1278_q4)" ]'),
      chk('그 클래스의 rate 와 ceil 이 4Mbit 다',
          'tc class show dev wan0 classid "$(cat /var/tmp/.lab_1278_q4)" | grep -q "rate 4Mbit ceil 4Mbit "'),
      chk('트래픽이 계속 나가는데 1.5초 동안 어느 클래스도 버리지 않는다',
          f'a=$({DROPS}); s=$(cat /sys/class/net/wan0/statistics/tx_packets); sleep 1.5; z=$({DROPS}); t=$(cat /sys/class/net/wan0/statistics/tx_packets); '
          '[ "$z" = "$a" ] && [ $((t - s)) -gt 100 ]'),
      chk('다른 두 클래스, 필터, 잎 큐는 그대로다',
          'S=$(cut -d: -f2 /var/tmp/.lab_1278_q4); for c in 10 20 30; do [ $c = $S ] || tc class show dev wan0 classid 1:$c; done | cmp -s - /var/tmp/.lab_1278_q4_others '
          '&& tc filter show dev wan0 | cmp -s - /var/tmp/.lab_1278_q4_filter && tc qdisc show dev wan0 | cmp -s - /var/tmp/.lab_1278_q4_qdisc')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 같은 연결이 앱 쪽과 DB 쪽, 두 줄로 보인다
ss -tan

# 앱 쪽 소켓만 고른다: 출발지가 127.0.0.12 이고 목적지 포트가 5432
ss -Htn state established src 127.0.0.12 '( dport = :5432 )' | wc -l
ss -Htn state close-wait src 127.0.0.12 '( dport = :5432 )' | wc -l

''' + EX + '''# 나온 두 숫자를 차례로 적는다
printf '6\\n3\\n' > /tmp/db_conns.txt

# DB 쪽 소켓은 src 가 127.0.0.1:5432 라서 위 필터에 걸리지 않는다. CLOSE-WAIT 는 상대가 FIN 을 보냈는데 이쪽 앱이 아직 close 하지 않은 상태다. 앱이 닫을 때까지 남는다''',
    2: '''# 장치마다 지금까지 보낸 패킷 수를, 10초 간격으로 두 번 읽는다
grep . /sys/class/net/uplink*/statistics/tx_packets; sleep 10; grep . /sys/class/net/uplink*/statistics/tx_packets

''' + EX + '''# 10초 동안 늘어난 수를 10으로 나눈 값이 초당 패킷 수다. 가장 많이 늘어난 장치를 적는다
echo uplink3 > /tmp/busy.txt
echo $(((305990 - 300010) / 10)) >> /tmp/busy.txt
cat /tmp/busy.txt

# 누적값이 가장 큰 장치가 지금 바쁜 장치는 아니다. 예전에 한꺼번에 많이 보냈을 수 있다''',
    3: '''# 대부분의 순간에는 이상한 경로가 보이지 않는다
ip route

# 10초 동안 경로가 바뀌는 순간을 시각과 함께 받아 적는다
timeout 10 ip -ts monitor route

''' + EX + '''# Deleted 가 없는 줄이 생긴 순간이다. 같은 대역이 다시 생길 때까지의 시간(초)이 주기다
printf '10.95.17.0/24\\n3\\n' > /tmp/flap.txt

# 그 대역을 다루는 스크립트를 찾고, 그것을 돌리는 프로세스의 번호를 본다
grep -l 10.95.17.0 /opt/netagent/*.sh
ps -eo pid,args | grep agent-

# 그 프로세스만 끝내고, 경로가 남아 있으면 지운다
kill 1234
ip route
ip route del 10.95.17.0/24''',
    4: '''# 몇 초 간격으로 두 번 보고, dropped 가 늘어나는 클래스를 찾는다. 그 클래스만 rate 가 낮다
tc -s class show dev wan0; sleep 3; tc -s class show dev wan0

''' + EX + '''# 찾은 클래스를 적는다
echo 1:20 > /tmp/drop_class.txt

# 그 클래스의 rate 와 ceil 만 다른 클래스와 같게 바꾼다
tc class change dev wan0 parent 1: classid 1:20 htb rate 4mbit ceil 4mbit

# 이제 dropped 가 더 늘지 않는다
tc -s class show dev wan0; sleep 3; tc -s class show dev wan0''',
})

if __name__ == '__main__':
    preview(b)
