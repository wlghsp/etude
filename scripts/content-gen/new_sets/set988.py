import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 988: 대역폭 제한과 큐 지연(심화 실습). 네트워크 단원 68(ip·ss·tc 도구), 842 바로 뒤 (2026-12-03, 책 보강 후보 7,
#   docs/research/linux_net_books_2026-12-03.md. 참고: Network Warrior 2e 31~33장 QoS·policing·shaping — 내용은 새로 씀).
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none). 모두 127.0.0.1(lo) 안에서 iperf3·ping 으로 잰다.
# lo 를 이더넷처럼 MTU 1500, TSO·GSO 끔으로 둔다: tbf 는 burst 보다 큰 패킷을 버리므로 64KB 패킷이면 아무것도 못 지나간다(실측).
# shaping 은 tbf·htb, policing 은 iptables hashlimit(xt_hashlimit)로 한다: 클라우드 검증 커널에 act_police·sch_prio 가 없어서다(실측).
#   새로 쓰는 커널 모듈은 sch_tbf·sch_htb·xt_hashlimit(배포 후 점검표 §7 에 확인 줄).
# 비교한 세트: 842(netem 지연·손실 넣고 재기, 한 목적지만 느리게), 982(무작위 손실과 재전송), 759(tc class 출력 읽기), 437(QoS 퀴즈), 615(iperf3 사용법).
# 새 각도: tbf 로 속도 제한하고 재기, 긴 큐가 만드는 지연(bufferbloat)을 부하 중 ping 으로 재기, 속도는 두고 큐만 줄여 지연 고치기,
#   같은 속도의 shaping 과 policing 을 재전송 수로 가려내기.
# 허점(받아들임): root 인 학습자는 tc·iptables 로 설정을 읽을 수 있다. 4번은 재서 가리도록 안내하고, 찍기를 막으려고 잰 재전송 수(30 이상)도 받는다(982·987 과 같음).

STOP = ("pkill -x iperf3 2>/dev/null; pkill -x ping 2>/dev/null; sleep 0.5; tc qdisc del dev lo root 2>/dev/null; iptables -F INPUT; "
        "ip link set lo mtu 1500; ethtool -K lo tso off gso off >/dev/null 2>&1; rm -f /tmp/*.txt; true")
WAITLISTEN = lambda port: f"for i in 1 2 3 4 5 6 7 8 9 10; do ss -Hltn \"sport = :{port}\" | grep -q . && break; sleep 0.2; done"
SRV = lambda port: f"iperf3 -s -D -p {port} >/dev/null 2>&1; " + WAITLISTEN(port)
NUM = lambda f: f'v=$(tr -d "[:space:]" < {f}); case "$v" in ""|*[!0-9.]*) exit 1;; esac'
MEAS = "iperf3 -c 127.0.0.1 -p 5201 -t 2 -f m | awk '/sender/{print $7}'"
PINGAVG = "ping -c 5 -i 0.2 127.0.0.1 | awk -F/ '/^rtt/{print int($5)}'"

b = SetBuilder(988, '대역폭 제한과 큐 지연: tbf 로 속도 제한하고 재기, 부하 중 지연 재기, 큐 줄여 지연 고치기, shaping 과 policing 가리기',
               '회선 속도를 넘는 트래픽을 처리하는 두 방식, 줄 세워 늦게 보내는 shaping 과 넘는 만큼 버리는 policing 을 직접 걸고 잽니다. tbf 로 속도를 제한하고, 긴 큐가 부하 중 지연을 얼마나 키우는지(bufferbloat) ping 으로 재고, 속도는 그대로 둔 채 큐만 줄여 지연을 고치고, 같은 속도의 두 제한 중 어느 쪽이 policing 인지 재전송 수로 가려냅니다.',
               'linux-net', '네트워크', 68, 0, '🚦',
               [{"title": "tc-tbf(8)", "url": "https://man7.org/linux/man-pages/man8/tc-tbf.8.html"}, {"title": "tc-htb(8)", "url": "https://man7.org/linux/man-pages/man8/tc-htb.8.html"}, {"title": "iptables-extensions(8) hashlimit", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}], 988)
b.advanced = True
b.use_case = '"백업이 돌면 화상회의가 끊긴다" 처럼 대량 전송이 다른 트래픽을 느리게 할 때 속도 제한을 걸고, 제한 장비가 버리는지(policing) 줄 세우는지(shaping), 큐가 너무 길어 지연이 커졌는지 재서 판단하는 데 써요.'

# 1: 무작위 목표 속도
RATE = STOP + "; r=$(printf '10\\n15\\n20\\n25\\n' | shuf -n1); echo $r > /srv/target_mbit 2>/dev/null || { mkdir -p /srv; echo $r > /srv/target_mbit; }; " + SRV(5201)
b.nt('tbf 로 속도 제한하고 재기',
     '`/srv/target_mbit` 에 적힌 속도(Mbit/s)로 `lo` 에서 나가는 트래픽 전체를 **tbf** 로 제한하세요. 그다음 `127.0.0.1:5201` 의 iperf3 서버로 재서, 보낸 쪽(sender) 속도를 Mbit/s 숫자만 `/tmp/rate.txt` 에 적으세요.',
     '`tc qdisc add dev lo root tbf` 에는 속도(rate)와 한 번에 몰아 보낼 수 있는 양(burst), 큐 길이(latency 또는 limit)가 필요합니다. iperf3 는 `-f m` 으로 Mbit 단위로 보여 줍니다.',
     "r=$(cat /srv/target_mbit)\ntc qdisc add dev lo root tbf rate ${r}mbit burst 32k latency 50ms\ntc qdisc show dev lo\n"
     "iperf3 -c 127.0.0.1 -p 5201 -t 3 -f m\niperf3 -c 127.0.0.1 -p 5201 -t 3 -f m | awk '/sender/{print $7}' > /tmp/rate.txt\n\n"
     "# tbf 는 토큰이 rate 속도로 쌓이고 패킷은 토큰만큼만 나간다. burst 가 MTU 보다 작으면 패킷이 아예 못 나가고, 너무 크면 순간적으로 속도를 넘는다",
     RATE,
     [chk('lo 의 맨 위 큐가 지정 속도의 tbf 다', 'r=$(cat /srv/target_mbit); tc qdisc show dev lo | grep -q "^qdisc tbf .* root .*rate ${r}Mbit"'),
      chk('잰 속도를 저장했다', NUM('/tmp/rate.txt')),
      chk('잰 값과 지금 속도가 지정 속도 근처다', 'r=$(cat /srv/target_mbit); m=$(' + MEAS + '); v=$(tr -d "[:space:]" < /tmp/rate.txt); awk -v r=$r -v m=$m -v v=$v \'BEGIN{exit !(m > r*0.5 && m < r*1.4 && v > r*0.5 && v < r*1.4)}\'')])

# 2·3: 10Mbit 에 큐 1MB(약 0.8초 분량), 대량 전송 8개가 계속 돈다
BLOAT = (STOP + "; " + SRV(5201) + "; tc qdisc add dev lo root tbf rate 10mbit burst 16k limit 1000000; "
         "(setsid iperf3 -c 127.0.0.1 -p 5201 -P 8 -t 3600 </dev/null >/dev/null 2>&1 &); sleep 3")
b.nt('부하 중 지연 재기',
     '`lo` 는 10Mbit/s 로 제한되어 있고, 대량 전송(iperf3 클라이언트)이 계속 돌고 있습니다. 이 상태에서 `127.0.0.1` 로 ping 의 **평균 왕복 시간**을 재서 밀리초 정수로 `/tmp/rtt.txt` 에 적으세요. 대량 전송은 끄지 마세요.',
     '`ping -c 횟수 -i 간격` 의 마지막 줄 `rtt min/avg/max/mdev` 에서 둘째 값이 평균입니다. 큐 상태는 `tc -s qdisc show dev lo` 의 backlog 에서 보입니다.',
     "tc -s qdisc show dev lo\nping -c 5 -i 0.2 127.0.0.1 | tail -1\nping -c 5 -i 0.2 127.0.0.1 | awk -F/ '/^rtt/{print int($5)}' > /tmp/rtt.txt\n\n"
     "# 부하가 없으면 lo 의 ping 은 0.1ms 도 안 된다. 큐(limit 1MB)가 가득 차 있어 ping 도 그 뒤에 줄을 서므로 1MB ÷ 10Mbit/s ≈ 0.8초까지 늦어진다. 이것이 bufferbloat 다",
     BLOAT,
     [chk('값을 저장했다', NUM('/tmp/rtt.txt')),
      chk('잰 값이 부하 중 지연의 범위에 든다', 'v=$(tr -d "[:space:]" < /tmp/rtt.txt); m=$(' + PINGAVG + '); [ -n "$m" ] && [ "$m" -ge 100 ] && awk -v v=$v \'BEGIN{exit !(v >= 200 && v <= 3000)}\''),
      chk('대량 전송이 계속 돈다', '[ "$(pgrep -x iperf3 | wc -l)" -ge 2 ]')])

b.nt('속도는 두고 큐만 줄여 지연 고치기',
     '앞 문제와 같은 상태입니다. **속도 제한(10Mbit/s)과 대량 전송은 그대로 둔 채**, 부하 중 `127.0.0.1` ping 평균이 **100ms 아래**로 내려가게 고치세요.',
     '지연은 큐에 쌓인 양 ÷ 속도입니다. tbf 의 큐 길이는 `limit`(바이트)이나 `latency`(최대 대기 시간)로 정합니다. 기존 큐를 바꾸는 명령은 `tc qdisc replace` 입니다.',
     "tc qdisc show dev lo\nping -c 5 -i 0.2 127.0.0.1 | tail -1\ntc qdisc replace dev lo root tbf rate 10mbit burst 16k latency 20ms\nsleep 1\nping -c 5 -i 0.2 127.0.0.1 | tail -1\n\n"
     "# 큐를 짧게 하면 넘치는 패킷은 버려지고, TCP 는 손실을 보고 속도를 줄인다. 대신 지연이 짧게 유지된다. 실무에서는 tbf 아래에 fq_codel 처럼 대기 시간을 보고 버리는 큐를 두기도 한다",
     BLOAT,
     [chk('속도 제한이 그대로다', 'tc qdisc show dev lo | grep -q "^qdisc tbf .* root .*rate 10Mbit"'),
      chk('대량 전송이 계속 돈다', '[ "$(pgrep -x iperf3 | wc -l)" -ge 2 ]'),
      chk('부하 중 ping 평균이 100ms 아래다', 'sleep 1; m=$(' + PINGAVG + '); [ -n "$m" ] && [ "$m" -lt 100 ]')])

# 4: 두 포트를 같은 8Mbit/s 로 제한. 하나는 htb(shaping), 하나는 hashlimit(policing). 어느 포트가 어느 쪽인지는 무작위
POL = (STOP + "; set -- $(printf '5201\\n5202\\n' | shuf); " + SRV('$1') + "; " + SRV('$2') + "; "
       "tc qdisc add dev lo root handle 1: htb default 10 2>/dev/null; tc class add dev lo parent 1: classid 1:10 htb rate 1gbit 2>/dev/null; "
       "tc class add dev lo parent 1: classid 1:20 htb rate 8mbit ceil 8mbit 2>/dev/null; "
       "tc filter add dev lo parent 1: protocol ip u32 match ip dport $1 0xffff flowid 1:20; "
       "iptables -A INPUT -p tcp --dport $2 -m hashlimit --hashlimit-name pol --hashlimit-above 1mb/s --hashlimit-burst 1mb -j DROP")
POLPORT = "iptables -S INPUT | sed -n 's/.*--dport \\([0-9]*\\) .*hashlimit.*/\\1/p'"
b.nt('같은 속도 제한, 버리는 쪽 가려내기',
     '`127.0.0.1` 의 `5201`·`5202` 두 iperf3 서버로 가는 트래픽은 둘 다 약 8Mbit/s 로 제한되어 있습니다. 하나는 넘는 트래픽을 줄 세워 늦게 보내고(shaping), 하나는 넘는 만큼 버립니다(policing). iperf3 로 각각 재서 **policing 이 걸린 포트 번호**를 `/tmp/police.txt` 에, 그 포트로 잰 **재전송 수**를 `/tmp/retr.txt` 에 숫자만 적으세요.',
     'iperf3 결과의 보낸 쪽(sender) 줄에 `Retr`(재전송 수) 열이 있습니다. 버려진 패킷은 다시 보내야 합니다.',
     "iperf3 -c 127.0.0.1 -p 5201 -t 3 | grep sender\niperf3 -c 127.0.0.1 -p 5202 -t 3 | grep sender\n"
     "for p in 5201 5202; do echo \"$(iperf3 -c 127.0.0.1 -p $p -t 3 | awk '/sender/{print $9}') $p\"; done | sort -n | tail -1 > /tmp/m.txt\nawk '{print $2}' /tmp/m.txt > /tmp/police.txt; awk '{print $1}' /tmp/m.txt > /tmp/retr.txt\n\n"
     "# 속도는 비슷해도 policing 쪽은 재전송이 수백 개다. TCP 는 손실을 보고 속도를 확 줄였다가 다시 올리기를 반복하므로 속도도 들쭉날쭉하다. 통신사 회선 계약 속도는 보통 policing 으로 지키므로, 보내는 쪽에서 미리 shaping 해 두면 버려지지 않는다",
     POL,
     [chk('포트를 저장했다', '[ -s /tmp/police.txt ]'),
      chk('policing 이 걸린 포트와 같다', 'e=$(' + POLPORT + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/police.txt)" = "$e" ] && [ "$(iptables -S INPUT | wc -l)" = 2 ]'),
      chk('재전송 수를 재서 저장했다', NUM('/tmp/retr.txt') + '; [ "${v%.*}" -ge 30 ]')])

b.choice('shaping 과 policing',
         '같은 10Mbit/s 제한이라도 shaping 과 policing 은 넘치는 트래픽을 다르게 다룹니다. 알맞은 설명은?',
         '넘치는 패킷을 "잠시 맡아 두는지" "그 자리에서 처리하는지" 로 나눠 보세요.',
         ['shaping 은 큐에 두었다 늦게 보내고, policing 은 넘는 만큼 버린다', 'shaping 은 넘는 만큼 버리고, policing 은 큐에 두었다 보낸다', '둘 다 큐에 두지만 policing 이 큐를 더 길게 둔다', '둘 다 버리지만 shaping 은 ICMP 로 보낸 쪽에 알린다'], 0,
         'shaping 은 큐가 있어 짧은 몰림을 흡수하지만 그만큼 지연이 늘고, 큐가 넘치면 결국 버립니다. policing 은 큐가 없어 지연은 늘지 않지만 넘는 순간 버리므로 TCP 재전송이 많고 속도가 출렁입니다. 그래서 보통 받는 쪽(통신사)이 policing 하면 보내는 쪽에서 그보다 조금 낮게 shaping 합니다.')

b.choice('부하 중 지연이 1초 가까이 튈 때',
         '회선이 꽉 찰 때마다 ping 이 1초 가까이 늦어집니다. 큐에 수천 개의 패킷이 쌓여 있습니다. 가장 알맞은 조치는?',
         '지연은 큐에 쌓인 양을 속도로 나눈 값입니다.',
         ["큐를 짧게 줄이거나 지연을 보고 패킷을 버리는 큐를 쓴다", "손실이 없도록 큐를 더 길게 늘려 쌓인 패킷을 모두 보낸다", "TCP 재전송 시간 초과를 더 길게 해 불필요한 재전송을 줄인다", "모든 패킷의 TTL 을 크게 늘려 큐에서 버려지지 않게 한다"], 0,
         '큐가 길면 버려지는 패킷은 줄지만 모든 패킷이 그 줄 뒤에 서므로 지연이 커집니다(bufferbloat). 큐를 짧게 하거나 fq_codel 처럼 오래 기다린 패킷을 골라 버리는 큐를 쓰면, TCP 가 일찍 손실을 보고 속도를 맞춰 지연이 작게 유지됩니다. 재전송 시간·TTL 은 큐 길이와 상관없습니다.')

b.fill('tbf 의 큐 길이를 시간으로',
       '10Mbit/s 로 제한하면서, 큐에서 기다리는 시간이 50ms 를 넘지 않게 큐 길이를 정하려고 합니다. 빈칸을 채우세요.',
       'tbf 는 큐 길이를 바이트(limit)로 줄 수도, 최대 대기 시간으로 줄 수도 있습니다.',
       'tc qdisc add dev eth0 root tbf rate 10mbit burst 32k {0} 50ms', ['latency', 'delay', 'timeout', 'limit'], [0],
       '`latency` 는 패킷이 큐에서 기다릴 수 있는 최대 시간으로, tbf 가 rate 와 burst 로 limit(바이트)을 계산합니다. `limit` 은 바이트 단위라 50ms 같은 시간 값을 받지 않습니다. `delay` 는 netem 에서 지연을 더하는 옵션입니다.')

if __name__ == '__main__':
    preview(b)
