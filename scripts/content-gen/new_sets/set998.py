import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 998: 네트워크 단원 68(ip·ss·tc 도구) 쉬운 실습. 퀴즈 419(ip address 깊게)·434(ss) 와 실습 587(ip·ss 실전 점검) 뒤에 둔다 (2026-12-04, 실습 비중 보강).
# 근거: 2026-12-04 측정에서 단원 68 은 실습 26%. 419 의 주소 라벨·수명(lft)·scope 와 408 의 경로 타입·proto 를 직접 다루는 실습이 없었다.
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md). veth 만 쓴다.
# 비교한 세트: 587(ip -br 로 주소 읽기·주소 추가 명령 적기), 759(주소 수명 샘플 읽기), 843(정적·기본·metric·정책·blackhole, 심화), 573(라우팅 표 샘플).
# 새 각도: 라벨 붙인 두 번째 주소, 옮길 옛 주소를 지우지 않고 deprecated 로 두기, 저절로 사라지는 임시 주소, scope host 주소 찾기,
#   손으로 넣은 경로(proto static)만 골라 지우기, unreachable 경로로 바로 거부하기. 843 의 blackhole 과 달리 unreachable 은 오류를 돌려준다.
# 허점(받아들임): 학습자가 root 라 정답 파일(/var/tmp/.lab_answer)을 읽을 수 있다. 위협 모델(사내 구성원) 안이다.

LAB = "rm -f /tmp/*.txt /var/tmp/.lab_answer; ip link set lo up; for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done"
APP = LAB + "; ip link add app0 type veth peer name app0p; ip link set app0 up; ip link set app0p up"

def addr_line(a):
    return "ip -o -4 addr show dev app0 2>/dev/null | grep ' " + a.replace('.', '\\.') + "/24 '"

# 4: 세 장치에 주소를 하나씩 붙이고, 그중 무작위 하나만 scope host
SCOPE = (LAB + "; for d in s1 s2 s3; do ip link add $d type veth peer name ${d}p; ip link set $d up; ip link set ${d}p up; done; "
         "k=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 + 1 )); "
         "for i in 1 2 3; do a=10.81.$i.$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 200 + 20 )); "
         "if [ $i = $k ]; then ip addr add $a/24 dev s$i scope host; echo $a > /var/tmp/.lab_answer; else ip addr add $a/24 dev s$i; fi; done")
# 5: 연결 경로(kernel) 외에 손으로 넣은 경로 둘(proto static)과 설정 도구가 넣은 경로 하나(proto boot)
ROUTES = (LAB + "; ip link add wan1 type veth peer name wan1p; ip link set wan1 up; ip link set wan1p up; ip addr add 203.0.113.10/24 dev wan1; "
          "ip route add 192.0.2.0/24 via 203.0.113.254 proto static; ip route add 198.18.0.0/15 via 203.0.113.253 proto static; "
          "ip route add 100.64.0.0/10 via 203.0.113.252")

b = SetBuilder(998, 'ip address·ip route 손연습: 라벨 붙인 주소, deprecated 로 두기, 저절로 사라지는 주소, scope host, 손으로 넣은 경로만 지우기, unreachable',
               '앞 퀴즈에서 본 ip address 의 라벨·수명·scope 와 ip route 의 proto·경로 타입을 직접 써 봅니다. 두 번째 주소에 라벨을 붙이고, 옮길 옛 주소를 지우지 않고 deprecated 로 두고, 정해진 시간 뒤 사라지는 주소를 붙이고, 이 서버 안에서만 쓰는 주소를 찾고, 손으로 넣은 경로만 골라 지우고, 막을 대역을 unreachable 로 바로 거부합니다.',
               'linux-net', '네트워크', 68, 0, '🗺️',
               [{"title": "ip-address(8)", "url": "https://man7.org/linux/man-pages/man8/ip-address.8.html"}, {"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}], 998)
b.use_case = '한 NIC 에 주소를 더 붙이거나 주소를 옮길 때, 그리고 누가 넣었는지 모를 경로를 정리하거나 특정 대역을 막을 때 써요.'

# 1
b.nt('라벨 붙인 두 번째 주소',
     '장치 `app0` 에 서비스용 두 번째 주소 `10.80.0.2/24` 를 붙이되, 라벨을 `app0:api` 로 주세요. 라벨이 있으면 `ip addr show label app0:api` 처럼 이 주소만 골라 볼 수 있습니다.',
     '`ip addr add 주소/길이 dev 장치 label 라벨` 입니다. 라벨은 장치 이름으로 시작해야 하고 보통 `장치:이름` 모양을 씁니다.',
     "ip addr add 10.80.0.2/24 dev app0 label app0:api\nip addr show label app0:api\n\n# 라벨은 옛 ifconfig 의 eth0:1 같은 별칭 장치를 흉내 낸 것이다. 실제 장치는 app0 하나이고 주소에 이름표만 붙는다",
     APP,
     [chk('app0 에 주소가 붙었다', addr_line('10.80.0.2')),
      chk('주소의 라벨이 맞다', 'ip -o -4 addr show label app0:api 2>/dev/null | grep -q " 10\\.80\\.0\\.2/24 "')])

# 2
b.nt('옮길 옛 주소를 deprecated 로 두기',
     '`app0` 에는 옛 주소 `10.80.0.10/24` 와 새 주소 `10.80.0.20/24` 가 있습니다. 옛 주소는 아직 붙어 있는 연결 때문에 바로 지울 수 없어서, 지우지 않고 "더는 권하지 않는(deprecated)" 상태로 두려고 합니다. 옛 주소의 preferred_lft 를 0 으로 바꾸세요. 두 주소 모두 붙어 있어야 합니다.',
     '주소를 지우고 다시 붙이지 않아도 `ip addr change` 로 수명 값만 바꿀 수 있습니다. 바꾼 뒤 `ip addr show dev app0` 에 `deprecated` 가 보이는지 확인하세요.',
     "ip addr change 10.80.0.10/24 dev app0 preferred_lft 0\nip addr show dev app0\n\n# preferred_lft 가 0 이 되면 주소에 deprecated 표시가 붙는다. valid_lft 가 남아 있는 동안 주소는 그대로 살아 있어 기존 연결은 유지된다",
     APP + "; ip addr add 10.80.0.10/24 dev app0; ip addr add 10.80.0.20/24 dev app0",
     [chk('옛 주소가 deprecated 다', addr_line('10.80.0.10') + ' | grep -q deprecated'),
      chk('새 주소는 deprecated 가 아니다', addr_line('10.80.0.20') + ' >/dev/null && ! ' + addr_line('10.80.0.20') + ' | grep -q deprecated'),
      chk('옛 주소는 영구 주소 그대로다', addr_line('10.80.0.10') + ' | grep -q "valid_lft forever"')])

# 3
b.nt('저절로 사라지는 임시 주소',
     '시연을 위해 `app0` 에 `10.80.0.50/24` 를 잠깐만 붙이려고 합니다. 잊고 두어도 5분(300초) 뒤 저절로 사라지게, 수명을 300초로 주고 붙이세요.',
     '`ip addr add` 뒤에 `valid_lft 초 preferred_lft 초` 를 붙입니다. preferred_lft 는 valid_lft 보다 클 수 없습니다.',
     "ip addr add 10.80.0.50/24 dev app0 valid_lft 300 preferred_lft 300\nip addr show dev app0\n\n# valid_lft 가 0 이 되면 커널이 주소를 지운다. 기본값은 forever 다",
     APP,
     [chk('app0 에 주소가 붙었다', addr_line('10.80.0.50')),
      chk('5분 안에 사라지게 수명을 줬다', 'v=$(' + addr_line('10.80.0.50') + ' | sed -n "s/.*valid_lft \\([0-9]*\\)sec.*/\\1/p"); [ -n "$v" ] && [ "$v" -gt 0 ] && [ "$v" -le 300 ]')])

# 4
b.nt('이 서버 안에서만 쓰는 주소 찾기',
     '장치 `s1`·`s2`·`s3` 에 주소가 하나씩 붙어 있습니다. 그중 하나는 scope 가 `host` 라서 이 서버 안에서만 쓰이고 밖으로는 쓰이지 않습니다. 그 주소(길이 `/24` 없이)를 `/tmp/hostscope.txt` 에 적으세요.',
     '`ip -o addr` 의 각 줄에 `scope global`, `scope host` 처럼 scope 가 보입니다. lo 의 127.0.0.1 도 host 이니 s1~s3 에서 찾으세요.',
     "ip -o -4 addr show scope host\nip -o -4 addr show scope host | awk '$2 ~ /^s[123]$/ {split($4,a,\"/\"); print a[1]}' > /tmp/hostscope.txt\ncat /tmp/hostscope.txt\n\n# 127.0.0.1 처럼 루프백 주소가 대표적인 scope host 다. global 은 어디로든 쓰이고, link 는 같은 링크 안에서만 쓰인다",
     SCOPE,
     [chk('주소를 저장했다', '[ -s /tmp/hostscope.txt ]'),
      chk('scope host 주소와 같다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -d "[:space:]" < /tmp/hostscope.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_answer)" ]')])

# 5
b.nt('손으로 넣은 경로만 지우기',
     '이 서버의 경로 표에는 장치에 주소를 붙일 때 커널이 만든 경로, 사람이 `proto static` 으로 넣은 경로, 그리고 다른 경로가 섞여 있습니다. 사람이 `proto static` 으로 넣은 경로만 모두 지우세요. 다른 경로는 그대로 두어야 합니다.',
     '`ip route show` 는 proto 로 걸러 볼 수 있고, 걸러 낸 경로를 한꺼번에 지우는 서브명령도 있습니다. 하나씩 `ip route del` 해도 됩니다.',
     "ip route\nip route show proto static\nip route flush proto static\nip route\n\n# proto 는 경로를 누가 넣었는지 적는 꼬리표다(kernel 은 주소를 붙일 때 자동, boot 는 ip route 기본값, static 은 사람이 표시). 정리할 때 다른 경로를 건드리지 않게 이 꼬리표로 고른다",
     ROUTES,
     [chk('proto static 경로가 없다', '[ -z "$(ip route show proto static)" ]'),
      chk('커널이 만든 연결 경로는 남아 있다', 'ip route show proto kernel | grep -q "^203\\.0\\.113\\.0/24 dev wan1"'),
      chk('다른 경로는 남아 있다', 'ip route show | grep -q "^100\\.64\\.0\\.0/10 via 203\\.0\\.113\\.252"')])

# 6
b.nt('막을 대역을 바로 거부하기',
     '보안 점검 결과 이 서버는 `10.99.0.0/16` 대역에 절대 보내면 안 됩니다. 이 대역으로 보내려 하면 기다리지 않고 바로 "갈 수 없음" 오류가 나게 경로를 넣으세요. 다른 목적지는 그대로입니다.',
     '경로에는 타입이 있습니다. `ip route add 타입 대역` 처럼 쓰고, 보내는 쪽에 "닿을 수 없음" 오류를 돌려주는 타입을 고르세요. 넣은 뒤 `ip route get 10.99.1.1` 로 확인합니다.',
     "ip route add unreachable 10.99.0.0/16\nip route get 10.99.1.1\n\n# ip route get 이 'No route to host' 로 답한다. unreachable 은 보내는 프로그램에 바로 이 오류(EHOSTUNREACH)를 돌려준다. blackhole 은 조용히 버려서 상대가 응답할 때까지 기다리게 되고, prohibit 은 '관리상 금지' 오류를 준다",
     LAB + "; ip link add wan1 type veth peer name wan1p; ip link set wan1 up; ip link set wan1p up; ip addr add 203.0.113.10/24 dev wan1; ip route add default via 203.0.113.254",
     [chk('10.99.0.0/16 이 unreachable 경로다', 'ip route show type unreachable | grep -q "^unreachable 10\\.99\\.0\\.0/16"'),
      chk('그 대역으로는 바로 오류가 난다', 'ip route get 10.99.1.1 2>&1 | grep -qi "no route to host"'),
      chk('다른 목적지는 기본 경로로 간다', 'ip route get 8.8.8.8 2>/dev/null | grep -q "via 203\\.0\\.113\\.254 dev wan1"')])

b.choice('preferred_lft 가 0 이 된 주소',
         '`ip addr` 에 `inet 10.80.0.10/24 ... deprecated` 와 `valid_lft forever preferred_lft 0sec` 이 보입니다. 이 주소는 지금 어떤 상태일까요?',
         'valid 와 preferred 두 수명의 뜻을 나눠 생각해 보세요.',
         ["붙어 있고 기존 연결도 되지만, 새로 쓰기를 권하지 않는 상태다", "이미 지워져 목록에 표시만 남았고, 기존 연결도 곧바로 끊긴 상태다", "곧 다른 주소로 자동으로 바뀌며, 그때까지 새 연결에만 쓰이는 상태다", "scope 가 바뀌어 이 서버 안에서만 쓸 수 있게 된 상태다"], 0,
         'valid_lft 는 주소가 살아 있는 시간, preferred_lft 는 새 연결에 쓰기를 권하는 시간입니다. preferred 가 끝나면 deprecated 표시가 붙지만 주소는 valid_lft 동안 그대로 있어 기존 연결이 유지됩니다. 이 서버 안에서만 쓰이는 것은 scope host 입니다.')

b.fill('수명을 정해 주소 붙이기',
       '`app0` 에 10분 뒤 사라지는 주소를 붙이는 명령입니다. 빈칸에 들어갈 낱말을 고르세요.',
       '주소가 살아 있는 시간을 정하는 낱말입니다.',
       'ip addr add 10.80.0.60/24 dev app0 {0} 600 preferred_lft 600',
       ['valid_lft', 'expire', 'timeout', 'ttl'], [0],
       '`valid_lft` 가 주소의 수명(초)이고, 다 되면 커널이 주소를 지웁니다. 나머지 낱말은 ip address 의 옵션이 아닙니다.')

b.order('주소를 새 주소로 옮기는 순서',
        '서비스 주소를 `10.80.0.10` 에서 `10.80.0.20` 으로 옮깁니다. 먼저 새 주소를 붙이고, 옛 주소를 deprecated 로 두고, 옛 주소로 붙은 연결이 끝나기를 확인한 뒤, 마지막에 옛 주소를 지웁니다.',
        '설명에 적힌 순서대로 카드를 놓으세요.',
        ['ip addr change 10.80.0.10/24 dev app0 preferred_lft 0', 'ip addr del 10.80.0.10/24 dev app0', 'ss -tn src 10.80.0.10 으로 남은 연결을 본다', 'ip addr add 10.80.0.20/24 dev app0'], [3, 0, 2, 1],
        '새 주소를 먼저 붙여 두면 끊김이 없고, 옛 주소를 deprecated 로 두면 기존 연결은 살린 채 정리를 준비할 수 있습니다. `ss` 로 옛 주소의 연결이 없어진 것을 본 뒤에 지웁니다.')

if __name__ == '__main__':
    preview(b)
