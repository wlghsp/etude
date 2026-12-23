import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 996: 네트워크 단원 68(ip·ss·tc 도구) 쉬운 실습. 퀴즈 438(ip link)·436(ethtool) 뒤에 둔다 (2026-12-04, 실습 비중 보강).
# 근거: 2026-12-04 측정에서 단원 68 은 실습 26%, ip link·ethtool 퀴즈 뒤에 이어지는 실습이 없었다. Jiho "실습 세트가 많아져야 하는건 맞음".
# 샌드박스 linux-net(NET_ADMIN, 네트워크 none, docs/specs/spec_linux_net_sandbox.md). veth 만 쓴다(브리지·dummy 는 명세 범위 밖).
# 비교한 세트: 587(ip -br·MTU 읽기·주소 추가 명령 적기), 759(링크 없는 인터페이스·주소 수명, 샘플 읽기), 880(veth 위 이웃 표),
#   843·844(veth 로 경로 실습, 심화), 987(lo 의 TSO·GSO 끄기, 심화), 616(VXLAN MTU 계산).
# 새 각도: veth 쌍을 직접 만들고 주소 붙이기, 양쪽 MTU 맞추기, 짝이 내려가 NO-CARRIER 인 장치 고치기,
#   이름 바꾸기(내려야 바뀐다), veth 의 GRO·TSO 끄고 확인, 켜져 있는 promisc 찾아 끄기.
# 허점(받아들임): 학습자가 root 라 채점에 쓰는 표시(장치 alias)를 직접 바꿀 수 있다. 위협 모델(사내 구성원) 안이다.

LAB = "rm -f /tmp/*.txt /var/tmp/.lab_answer; ip link set lo up; for d in $(ip -o link show type veth | awk -F': ' '{print $2}' | cut -d@ -f1); do ip link del \"$d\" 2>/dev/null; done"

def veth(a, b, up=True):
    s = f"ip link add {a} type veth peer name {b}"
    return s + (f"; ip link set {a} up; ip link set {b} up" if up else "")

def oper(d):
    return "cat /sys/class/net/" + d + "/operstate 2>/dev/null"

# 3: 세 쌍 중 무작위 하나의 짝(p 쪽)이 내려가 있다
NOCARRIER = (LAB + "; " + veth('web0', 'web0p') + "; " + veth('db0', 'db0p') + "; " + veth('log0', 'log0p') + "; "
             "set -- web0p db0p log0p; i=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 + 1 )); eval d=\\${$i}; ip link set \"$d\" down; echo \"${d%p}\" > /var/tmp/.lab_answer")
# 6: 세 장치 중 무작위 하나에 promisc 가 켜져 있다
PROMISC = (LAB + "; " + veth('eth1', 'eth1p') + "; " + veth('eth2', 'eth2p') + "; " + veth('eth3', 'eth3p') + "; "
           "set -- eth1 eth2 eth3; i=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 + 1 )); eval d=\\${$i}; ip link set \"$d\" promisc on; echo \"$d\" > /var/tmp/.lab_answer")

b = SetBuilder(996, 'ip link 와 ethtool 손연습: veth 쌍 만들기, MTU 맞추기, 링크 없는 장치 고치기, 이름 바꾸기, 오프로드 끄기, promisc 끄기',
               '앞 퀴즈에서 본 ip link 와 ethtool 을 직접 써 봅니다. 가상 랜선(veth) 쌍을 만들어 주소를 붙이고, 양쪽 MTU 를 맞추고, 짝이 내려가 링크가 없는 장치를 찾아 고치고, 장치 이름을 바꾸고, 오프로드를 끄고, 켜져 있는 promisc 를 찾아 끕니다.',
               'linux-net', '네트워크', 68, 0, '🔌',
               [{"title": "ip-link(8)", "url": "https://man7.org/linux/man-pages/man8/ip-link.8.html"}, {"title": "veth(4)", "url": "https://man7.org/linux/man-pages/man4/veth.4.html"}, {"title": "ethtool(8)", "url": "https://man7.org/linux/man-pages/man8/ethtool.8.html"}], 996)
b.use_case = '서버에 새 인터페이스를 붙이거나, 오버레이 때문에 MTU 를 맞추거나, 링크가 안 올라오는 NIC 와 패킷 캡처 뒤 남은 promisc 를 정리할 때 써요.'

# 1
b.nt('veth 쌍 만들고 주소 붙이기',
     '양 끝이 이어진 가상 랜선(veth) 쌍을 만드세요. 한쪽 이름은 `app0`, 다른 쪽은 `app0p` 입니다. 두 장치를 모두 켜고(up), `app0` 에 주소 `10.70.0.1/24` 를 붙이세요.',
     '`ip link add 이름 type veth peer name 짝이름` 으로 만들고, `ip link set 이름 up` 으로 켜고, `ip addr add 주소/길이 dev 이름` 으로 주소를 붙입니다.',
     "ip link add app0 type veth peer name app0p\nip link set app0 up\nip link set app0p up\nip addr add 10.70.0.1/24 dev app0\nip -br link\nip -br addr show app0\n\n# veth 는 한쪽에 들어간 패킷이 반대쪽으로 나오는 한 쌍이다. 두 쪽이 다 켜져야 링크가 올라온다(UP)",
     LAB,
     [chk('app0 과 app0p 가 veth 쌍이다', 'ip -d link show app0 2>/dev/null | grep -q "veth" && ip link show app0 2>/dev/null | grep -q "app0@app0p"'),
      chk('app0 의 링크가 올라왔다', '[ "$(' + oper('app0') + ')" = up ]'),
      chk('app0 에 요청한 주소가 붙었다', 'ip -o -4 addr show dev app0 2>/dev/null | grep -q " 10\\.70\\.0\\.1/24 "')])

# 2
b.nt('양쪽 MTU 맞추기',
     'veth 쌍 `vx0`·`vx0p` 위로 오버레이 트래픽을 보내야 해서, 두 장치의 MTU 를 모두 `1450` 으로 낮춰야 합니다. 양쪽 모두 바꾸세요. 한쪽만 바꾸면 큰 패킷이 반대쪽에서 버려질 수 있습니다.',
     '`ip link show 이름` 의 `mtu` 값을 보세요. `ip link set dev 이름 mtu 값` 으로 바꿉니다.',
     "ip link show vx0\nip link set dev vx0 mtu 1450\nip link set dev vx0p mtu 1450\nip link show vx0 | grep -o 'mtu [0-9]*'\nip link show vx0p | grep -o 'mtu [0-9]*'\n\n# VXLAN 은 바깥에 50바이트 머리를 더 붙여서 안쪽 MTU 를 1500-50=1450 으로 낮추는 일이 흔하다",
     LAB + "; " + veth('vx0', 'vx0p'),
     [chk('vx0 의 MTU 가 1450 이다', '[ "$(cat /sys/class/net/vx0/mtu 2>/dev/null)" = 1450 ]'),
      chk('vx0p 의 MTU 가 1450 이다', '[ "$(cat /sys/class/net/vx0p/mtu 2>/dev/null)" = 1450 ]')])

# 3
b.nt('링크가 없는 장치 찾아 고치기',
     'veth 쌍 `web0`·`db0`·`log0` 을 모두 켰는데, 그중 하나가 `NO-CARRIER`(링크 없음) 입니다. 그 장치의 이름을 `/tmp/nocarrier.txt` 에 적고, 링크가 올라오게 고치세요. 끝나면 세 장치가 모두 링크가 올라와 있어야 합니다.',
     '`ip -br link` 의 상태 열을 보세요. veth 는 두 장치가 한 쌍으로 이어져 있다는 점을 떠올려 보세요.',
     "ip -br link\nip -br link | awk '$2!=\"UP\" && $1 ~ /^(web0|db0|log0)@/ {split($1,a,\"@\"); print a[1]}' > /tmp/nocarrier.txt\ncat /tmp/nocarrier.txt\nip link set \"$(cat /tmp/nocarrier.txt)p\" up\nip -br link\n\n# veth 는 짝이 내려가 있으면 이쪽이 켜져 있어도 NO-CARRIER(상태 LOWERLAYERDOWN)다. 이쪽을 다시 켜도 소용없고 짝을 켜야 한다",
     NOCARRIER,
     [chk('장치 이름을 저장했다', '[ -s /tmp/nocarrier.txt ]'),
      chk('링크가 없던 장치를 맞게 적었다',
          'a=$(tr -d "[:space:]" < /tmp/nocarrier.txt); case "$a" in web0|db0|log0) ;; *) exit 1;; esac; '
          'grep -qx "$a" /var/tmp/.lab_answer'),
      chk('세 장치 모두 링크가 올라왔다', 'for d in web0 db0 log0; do [ "$(' + oper('"$d"') + ')" = up ] || exit 1; done')])

# 4
b.nt('장치 이름 바꾸기',
     '장치 `tmp-eth` 의 이름을 `lan1` 로 바꾸세요. 같은 장치의 이름만 바꾸는 것이라, 새로 만들면 안 됩니다(설명 `uplink` 가 붙어 있는 그 장치여야 해요). 끝나면 `lan1` 이 켜져 있어야 합니다.',
     '켜져 있는 장치는 이름을 바꿀 수 없습니다. 먼저 `ip link set 이름 down` 으로 내리고, `ip link set 이름 name 새이름` 으로 바꾼 뒤 다시 켜세요.',
     "ip link set tmp-eth down\nip link set tmp-eth name lan1\nip link set lan1 up\nip link show lan1\n\n# 켜진 채로 바꾸면 'Device or resource busy' 가 난다. 장치 설명(alias)과 번호(ifindex)는 이름이 바뀌어도 그대로다",
     LAB + "; " + veth('tmp-eth', 'tmp-ethp') + "; ip link set tmp-eth alias uplink",
     [chk('tmp-eth 라는 이름은 없다', '! ip link show tmp-eth >/dev/null 2>&1'),
      chk('lan1 은 원래 장치다(설명 uplink)', '[ "$(cat /sys/class/net/lan1/ifalias 2>/dev/null)" = uplink ]'),
      chk('lan1 의 링크가 올라왔다', '[ "$(' + oper('lan1') + ')" = up ]')])

# 5
b.nt('veth 의 오프로드 끄기',
     'tcpdump 로 `cap0` 를 보는데, 오프로드 때문에 실제 선 위와 다른 큰 패킷과 체크섬 경고가 보여 헷갈립니다. `cap0` 의 GRO(generic-receive-offload)와 TSO(tcp-segmentation-offload)를 끄세요.',
     '`ethtool -k 장치` 는 오프로드 상태를 보여 주고, 대문자 `-K` 로 바꿉니다. 짧은 이름 `gro`, `tso` 를 씁니다.',
     "ethtool -k cap0 | grep -E 'generic-receive|tcp-segmentation'\nethtool -K cap0 gro off tso off\nethtool -k cap0 | grep -E 'generic-receive|tcp-segmentation'\n\n# 소문자 -k 는 보기, 대문자 -K 는 바꾸기다. 재부팅하면 원래대로 돌아가므로 서버에서는 설정 파일로 남긴다",
     LAB + "; " + veth('cap0', 'cap0p') + "; ethtool -K cap0 gro on tso on >/dev/null 2>&1",
     [chk('GRO 가 꺼졌다', 'ethtool -k cap0 2>/dev/null | grep -q "^generic-receive-offload: off"'),
      chk('TSO 가 꺼졌다', 'ethtool -k cap0 2>/dev/null | grep -q "^tcp-segmentation-offload: off"')])

# 6
b.nt('켜져 있는 promisc 찾아 끄기',
     '누가 패킷 캡처를 하고 promisc(모든 패킷 받기) 모드를 켜 둔 채 잊었습니다. `eth1`·`eth2`·`eth3` 중 promisc 가 켜진 장치의 이름을 `/tmp/promisc.txt` 에 적고, promisc 를 끄세요. 장치는 켜 둔 채로 두세요.',
     '`ip link` 출력의 꺾쇠 안 플래그에 `PROMISC` 가 보입니다. `ip link set 이름 promisc off` 로 끕니다.',
     "ip link | grep PROMISC\nip -o link | awk -F': ' '/PROMISC/ {split($2,a,\"@\"); print a[1]}' > /tmp/promisc.txt\nip link set \"$(cat /tmp/promisc.txt)\" promisc off\nip link | grep -c PROMISC\n\n# promisc 는 자기 MAC 이 아닌 프레임까지 받는다. 캡처가 끝나면 꺼야 불필요한 처리와 오해가 없다",
     PROMISC,
     [chk('장치 이름을 저장했다', '[ -s /tmp/promisc.txt ]'),
      chk('promisc 가 켜져 있던 장치를 맞게 적었다', 'a=$(tr -d "[:space:]" < /tmp/promisc.txt); case "$a" in eth1|eth2|eth3) ;; *) exit 1;; esac; grep -qx "$a" /var/tmp/.lab_answer'),
      chk('promisc 가 켜진 장치가 없다', '! ip -o link | grep -q PROMISC'),
      chk('세 장치는 켜져 있다', 'for d in eth1 eth2 eth3; do [ "$(' + oper('"$d"') + ')" = up ] || exit 1; done')])

b.choice('켜 둔 veth 가 NO-CARRIER 일 때',
         '`ip link` 에서 veth 장치 `a0@a0p` 가 `<NO-CARRIER,BROADCAST,MULTICAST,UP>` 로 보입니다. 가장 먼저 의심할 것은 무엇일까요?',
         'UP 은 이쪽을 켰다는 뜻이고, NO-CARRIER 는 선 너머에 신호가 없다는 뜻입니다.',
         ['짝인 a0p 가 내려가 있다', 'a0 의 MTU 가 너무 크다', 'a0 에 IP 주소가 없다', 'a0 의 promisc 가 꺼져 있다'], 0,
         'veth 는 짝이 내려가 있으면 이쪽을 켜도 링크가 올라오지 않습니다(실제 NIC 라면 케이블·스위치 포트 쪽). MTU·주소·promisc 는 링크 상태와 무관합니다.')

b.fill('MTU 바꾸는 명령',
       '장치 `vx0` 의 MTU 를 1450 으로 바꾸는 명령입니다. 빈칸에 들어갈 낱말을 고르세요.',
       'ip link set 에서 쓰는 속성 이름입니다.',
       'ip link set dev vx0 {0} 1450',
       ['mtu', 'size', 'maxlen', 'txqueuelen'], [0],
       '`ip link set dev 장치 mtu 값` 으로 바꿉니다. `txqueuelen` 은 보내기 대기열 길이라 다른 값이고, `size`·`maxlen` 은 없는 속성입니다.')

b.order('켜진 장치 이름 바꾸기 순서',
        '운영 중인 서버에서 장치 `tmp-eth` 를 `lan1` 로 바꿉니다. 먼저 장치를 내리고, 이름을 바꾸고, 다시 켜고, 마지막에 확인합니다.',
        '설명에 적힌 순서대로 카드를 놓으세요.',
        ['ip link set tmp-eth name lan1', 'ip link show lan1', 'ip link set tmp-eth down', 'ip link set lan1 up'], [2, 0, 3, 1],
        '켜진 장치는 이름을 바꿀 수 없어서 `down` 이 먼저입니다. 이름을 바꾼 뒤에는 새 이름 `lan1` 으로 켜고 확인합니다. 원격 접속 중인 장치를 내리면 접속이 끊기니 콘솔에서 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 상태 칸이 UP 이 아닌 장치를 찾는다
ip -br link

''' + EX + '''# 이름은 @ 앞까지만 적는다. web0@web0p 는 web0 과 web0p 가 한 쌍이라는 뜻이다
echo web0 > /tmp/nocarrier.txt

# 내려가 있는 것은 짝이다. 짝을 켠다
ip link set web0p up
ip -br link

# veth 는 짝이 내려가 있으면 이쪽이 켜져 있어도 NO-CARRIER(상태 LOWERLAYERDOWN)다. 이쪽을 다시 켜도 소용없고 짝을 켜야 한다''',
})

if __name__ == '__main__':
    preview(b)
