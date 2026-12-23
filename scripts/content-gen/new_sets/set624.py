import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 624: libvirt nwfilter 로 VM 의 MAC·IP 스푸핑 막기. 근거: docs/research/content_gap_2026-11-19/gap_virt.md 선택 22
# 샌드박스 linux(libvirt 없음). 필터 정의·적용 목록은 샘플로 읽고, 명령은 파일에 적고, NIC XML 은 일반 파일로 실제로 고친다.

CLEAN_TRAFFIC = """cat > /tmp/clean_traffic.xml <<'EOF'
<filter name='clean-traffic' chain='root'>
  <uuid>6d1c2a9e-3b4f-4e5a-8c7d-1f2e3a4b5c6d</uuid>
  <filterref filter='no-mac-spoofing'/>
  <filterref filter='no-ip-spoofing'/>
  <rule action='accept' direction='out' priority='-650'>
    <mac protocolid='ipv4'/>
  </rule>
  <filterref filter='allow-incoming-ipv4'/>
  <filterref filter='no-arp-spoofing'/>
  <rule action='accept' direction='inout' priority='-500'>
    <mac protocolid='arp'/>
  </rule>
  <filterref filter='no-other-l2-traffic'/>
  <filterref filter='qemu-announce-self'/>
</filter>
EOF
"""

BINDINGS = """cat > /tmp/bindings.log <<'EOF'
 Port Dev   Filter
----------------------------------
 vnet0      clean-traffic
 vnet1      clean-traffic
 vnet2      no-mac-spoofing
 vnet3      clean-traffic
EOF
cat > /tmp/web02_iflist.log <<'EOF'
 Interface   Type     Source   Model    MAC
-------------------------------------------------------------
 vnet2       bridge   br0      virtio   52:54:00:3a:1b:02
EOF
"""

NIC = """cat > /tmp/vm_net.xml <<'EOF'
    <interface type='bridge'>
      <mac address='52:54:00:3a:1b:01'/>
      <source bridge='br0'/>
      <model type='virtio'/>
    </interface>
EOF
"""

CHANGED = """cat > /tmp/db01_net.xml <<'EOF'
    <interface type='bridge'>
      <mac address='52:54:00:3a:1b:05'/>
      <source bridge='br0'/>
      <model type='virtio'/>
      <filterref filter='clean-traffic'>
        <parameter name='IP' value='192.0.2.10'/>
      </filterref>
    </interface>
EOF
cat > /tmp/guest_ip.log <<'EOF'
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000
    link/ether 52:54:00:3a:1b:05 brd ff:ff:ff:ff:ff:ff
    inet 192.0.2.20/24 brd 192.0.2.255 scope global eth0
       valid_lft forever preferred_lft forever
EOF
"""

RESET = "rm -f /tmp/*.txt /tmp/*.log /tmp/*.xml /tmp/*.j\n"
S1 = RESET + CLEAN_TRAFFIC + "true"
S2 = RESET + BINDINGS + "true"
S3 = RESET + NIC + "true"
S4 = RESET + "true"
S5 = RESET + CHANGED + "true"

# XML 구조 확인: 파일 전체를 한 번에 읽어 <interface> 안에 <filterref> 가, 그 안에 IP 매개변수가 있는지 본다 (빈 파일은 실패)
FILTER_IN_IF = r'''perl -0777 -e 'local $_ = <>; exit !(defined && m{<interface[^>]*>(?:(?!</interface>).)*<filterref filter=.clean-traffic.\s*>(?:(?!</interface>).)*</filterref>(?:(?!</interface>).)*</interface>}s)' /tmp/vm_net.xml'''
IP_IN_FILTER = r'''perl -0777 -e 'local $_ = <>; exit !(defined && m{<filterref filter=.clean-traffic.\s*>\s*<parameter name=.IP. value=.192\.0\.2\.10.\s*/>\s*</filterref>}s)' /tmp/vm_net.xml'''

b = SetBuilder(624, 'nwfilter 로 VM 스푸핑 막기: clean-traffic, 필터 적용과 확인, IP 가 바뀌면 끊기는 이유',
               'libvirt 의 nwfilter 는 VM 의 가상 NIC 에 방화벽 규칙을 걸어, VM 이 남의 MAC·IP 를 사칭(스푸핑)하지 못하게 막습니다. 대표 필터 clean-traffic 이 어떤 필터로 이루어졌는지 읽고, 어느 포트에 어떤 필터가 걸렸는지 확인하고, VM 의 NIC XML 에 필터를 붙이고, 게스트 IP 를 바꿨더니 통신이 끊긴 상황을 고칩니다. 샌드박스에는 libvirt 가 없어 출력은 샘플로 읽고 명령은 파일에 적습니다.',
               'linux', '가상화', 72, 875, '🧱',
               [{"title": "libvirt 네트워크 필터(nwfilter)", "url": "https://libvirt.org/formatnwfilter.html"}, {"title": "virsh 매뉴얼", "url": "https://www.libvirt.org/manpages/virsh.html"}], 13)

b.use_case = 'VM 이 남의 IP·MAC 을 사칭하지 못하게 막거나 IP 를 바꾼 VM 이 통신이 끊겼을 때, nwfilter 를 걸고 고칠 수 있어요.'

b.nt('clean-traffic 을 이루는 필터', '`/tmp/clean_traffic.xml` 은 `virsh nwfilter-dumpxml clean-traffic` 의 출력입니다. 필터는 직접 규칙(`<rule>`)을 갖기도 하고, `<filterref filter=\'이름\'/>` 으로 **다른 필터를 불러와** 묶기도 합니다. clean-traffic 이 불러오는 **필터의 이름**을 이름순으로 한 줄에 하나씩 `/tmp/refs.txt` 에 저장하세요. (이름만)',
     '`filterref` 가 들어 있는 줄에서 따옴표 안의 값만 꺼내 정렬하세요.',
     "grep filterref /tmp/clean_traffic.xml\nsed -n \"s/.*<filterref filter='\\([^']*\\)'.*/\\1/p\" /tmp/clean_traffic.xml | sort > /tmp/refs.txt\ncat /tmp/refs.txt\n\n# no-mac-spoofing·no-ip-spoofing·no-arp-spoofing 이 사칭을 막고, no-other-l2-traffic 이 IPv4·ARP 가 아닌 나머지 L2 트래픽을 막는다",
     S1, [chk('목록이 맞다', '[ "$(tr "\\n" " " < /tmp/refs.txt | xargs)" = "allow-incoming-ipv4 no-arp-spoofing no-ip-spoofing no-mac-spoofing no-other-l2-traffic qemu-announce-self" ]')])

b.nt('VM 에 걸린 필터 찾기', '`/tmp/bindings.log` 는 `virsh nwfilter-binding-list` 의 출력으로, 호스트의 각 가상 NIC 포트(`vnetN`)에 어떤 필터가 걸렸는지 보여 줍니다. `/tmp/web02_iflist.log` 는 VM `web02` 의 `virsh domiflist web02` 출력입니다. 두 출력을 이어서 **web02 의 NIC 에 걸린 필터 이름**을 `/tmp/web02_filter.txt` 에 저장하세요. (이름만)',
     'domiflist 의 첫 칸이 호스트 쪽 포트 이름입니다. 그 이름을 binding 목록에서 찾으세요.',
     "port=$(awk 'NR>2 && NF {print $1}' /tmp/web02_iflist.log)\nawk -v p=\"$port\" '$1==p {print $2}' /tmp/bindings.log > /tmp/web02_filter.txt\ncat /tmp/web02_filter.txt\n\n# web02 만 clean-traffic 이 아니라 MAC 사칭만 막는 필터다. IP·ARP 사칭은 막히지 않는다",
     S2, [chk('저장한 값이 맞다', '[ "$(cat /tmp/web02_filter.txt)" = no-mac-spoofing ]')])

b.nt('NIC 에 필터 붙이기', '`/tmp/vm_net.xml` 은 VM 의 `<interface>` 입니다. 이 NIC 에 `clean-traffic` 필터를 걸고, 허용할 IP 를 `192.0.2.10` 으로 알려 주려 합니다. `<model>` 줄 바로 아래(`</interface>` 앞)에 다음 세 줄을 넣으세요. 바깥 요소는 `<filterref filter=\'clean-traffic\'>` 로 열고 `</filterref>` 로 닫으며, 그 안에 `<parameter name=\'IP\' value=\'192.0.2.10\'/>` 를 둡니다. (기존 줄은 그대로)',
     '여러 줄을 넣기 어렵다면 `</interface>` 줄 앞에 넣는 방법을 생각해 보세요. 편집기로 열어 직접 적어도 됩니다.',
     "sed -i \"/<\\/interface>/i\\\\      <filterref filter='clean-traffic'>\\n        <parameter name='IP' value='192.0.2.10'/>\\n      </filterref>\" /tmp/vm_net.xml\ncat /tmp/vm_net.xml\n\n# 실제로는 virsh edit 으로 고치고 VM 을 다시 시작하면 그 NIC 포트에 필터가 걸린다. IP 를 적지 않으면 libvirt 가 VM 이 처음 쓰는 주소를 보고 배운다",
     S3, [chk('interface 안에 clean-traffic 필터가 있다', FILTER_IN_IF),
          chk('IP 매개변수가 필터 안에 있다', IP_IN_FILTER),
          chk('기존 설정이 유지됐다', 'grep -Eq "<source bridge=.br0.\\s*/>" /tmp/vm_net.xml && grep -Eq "<model type=.virtio.\\s*/>" /tmp/vm_net.xml && grep -q "52:54:00:3a:1b:01" /tmp/vm_net.xml')])

b.nt('필터 내용 보기', '어떤 필터가 무엇을 막는지 알려면 그 필터의 정의(XML)를 봐야 합니다. `clean-traffic` 필터의 정의를 출력하는 `virsh` 명령 한 줄을 `/tmp/cmd.txt` 에 적으세요. (실행하지 않습니다)',
     'virsh 의 필터 관련 하위 명령은 모두 같은 접두어로 시작합니다. 도메인 정의를 볼 때 쓰는 하위 명령 이름을 떠올려 보세요.',
     "echo 'virsh nwfilter-dumpxml clean-traffic' > /tmp/cmd.txt\ncat /tmp/cmd.txt\n\n# 목록은 nwfilter-list, 정의 바꾸기는 nwfilter-define 파일.xml(또는 nwfilter-edit), 포트별 적용 상태는 nwfilter-binding-list 로 본다",
     S4, joined('/tmp/cmd.txt', [chk('필터 정의를 출력한다', 'grep -Eq "^[[:space:]]*(sudo )?virsh( (-c|--connect)[ =][^ ]+| -[qrd])* nwfilter-dumpxml clean-traffic[[:space:]]*$" /tmp/cmd.txt'),
                                 chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/cmd.txt)" = 1 ]')]))

b.nt('IP 를 바꿨더니 끊긴 VM', '관리자가 VM `db01` 안에서 IP 를 바꾼 뒤로 db01 이 아무와도 통신하지 못합니다. `/tmp/db01_net.xml` 은 db01 의 NIC 설정이고, `/tmp/guest_ip.log` 는 게스트 안에서 본 `ip addr` 출력입니다. NIC 의 필터가 **허용하는 IP** 를 `/tmp/allowed.txt` 에, 게스트가 **지금 쓰는 IP** 를 `/tmp/current.txt` 에 저장하세요. (주소만, 접두사 길이 `/24` 는 빼고)',
     '허용 주소는 필터 안의 `parameter` 줄에, 게스트 주소는 `inet` 줄에 있습니다.',
     "sed -n \"s/.*name='IP' value='\\([^']*\\)'.*/\\1/p\" /tmp/db01_net.xml > /tmp/allowed.txt\nawk '$1==\"inet\" {split($2, a, \"/\"); print a[1]}' /tmp/guest_ip.log > /tmp/current.txt\ncat /tmp/allowed.txt /tmp/current.txt\n\n# no-ip-spoofing 은 VM 이 보내는 패킷의 출발지 IP 가 허용 주소가 아니면 버린다. 게스트 안에서 IP 만 바꾸면 사칭으로 보고 막는다",
     S5, [chk('허용 IP 가 맞다', '[ "$(cat /tmp/allowed.txt)" = 192.0.2.10 ]'), chk('게스트 IP 가 맞다', '[ "$(cat /tmp/current.txt)" = 192.0.2.20 ]')])

b.nt('필터의 허용 IP 고치기', '앞 문제의 db01 은 IP 를 계속 `192.0.2.20` 으로 쓰기로 했습니다. `/tmp/db01_net.xml` 의 필터가 게스트가 지금 쓰는 주소(`/tmp/guest_ip.log`)를 허용하도록 `IP` 매개변수의 값만 바꾸세요. (다른 줄은 그대로)',
     '값을 바꿀 줄은 하나뿐입니다. 그 줄에서 예전 주소만 새 주소로 바꾸세요.',
     "sed -i \"s/name='IP' value='192.0.2.10'/name='IP' value='192.0.2.20'/\" /tmp/db01_net.xml\ngrep -A1 filterref /tmp/db01_net.xml\n\n# 실제로는 virsh edit db01 로 고친 뒤 VM 을 다시 시작해야 새 값이 걸린다. IP 를 자주 바꾸는 VM 이면 매개변수를 빼고 libvirt 가 주소를 배우게 하는 방법도 있다",
     S5, [chk('허용 IP 가 게스트 주소다', "grep -Eq \"<parameter name=.IP. value=.192\\.0\\.2\\.20.\\s*/>\" /tmp/db01_net.xml"),
          chk('예전 주소가 남아 있지 않다', '! grep -q "192\\.0\\.2\\.10" /tmp/db01_net.xml'),
          chk('필터와 다른 설정이 유지됐다', "grep -Eq \"<filterref filter=.clean-traffic.\\s*>\" /tmp/db01_net.xml && grep -q '</filterref>' /tmp/db01_net.xml && grep -q '52:54:00:3a:1b:05' /tmp/db01_net.xml")])

b.choice('규칙의 방향', 'nwfilter 규칙의 `direction=\'out\'` 은 어느 쪽 트래픽을 가리킬까요?', '방향은 호스트가 아니라 필터가 걸린 VM 을 기준으로 봅니다.',
         ['VM 이 밖으로 내보내는 트래픽', 'VM 으로 들어오는 바깥 트래픽', '호스트가 외부로 내보내는 트래픽', '같은 호스트의 VM 끼리 오가는 트래픽'], 0,
         '`out` 은 VM 에서 나가는 트래픽, `in` 은 VM 으로 들어오는 트래픽, `inout` 은 둘 다입니다. 스푸핑 방지 규칙은 VM 이 보내는 패킷의 출발지 MAC·IP 를 보므로 주로 `out` 에 걸립니다.')

b.choice('clean-traffic 과 IPv6', 'clean-traffic 필터를 건 VM 에서 IPv4 통신은 되는데 IPv6 통신만 전혀 되지 않습니다. 원인으로 알맞은 것은?', '1번 문제에서 읽은 필터 중 IPv4·ARP 가 아닌 나머지를 다루는 것이 있었습니다.',
         ['no-other-l2-traffic 이 IPv4·ARP 외 프레임을 버린다', 'IPv6 는 하이퍼바이저가 언제나 지원하지 않는다', 'virtio NIC 모델이 IPv6 패킷을 처리하지 못한다', 'IP 매개변수에 IPv4 주소만 적어서 오류가 났다'], 0,
         'clean-traffic 은 IPv4 와 ARP 만 허용하고 no-other-l2-traffic 으로 나머지 L2 트래픽(IPv6 포함)을 버립니다. IPv6 가 필요하면 clean-traffic 대신 필요한 트래픽을 허용하는 필터를 따로 정의해 씁니다.')

b.choice('규칙의 우선순위', '한 필터 안의 규칙에 `priority` 값이 서로 다르게 붙어 있습니다. 어떤 규칙이 먼저 평가될까요?', '값의 범위는 -1000 부터 1000 까지이고, 적지 않으면 500 입니다.',
         ['priority 값이 작은 규칙이 먼저 평가된다', 'priority 값이 큰 규칙이 먼저 평가된다', 'XML 에 적힌 순서대로만 평가된다', 'drop 규칙이 값과 상관없이 먼저 평가된다'], 0,
         'nwfilter 는 priority 값이 작은 규칙부터 평가합니다. 그래서 clean-traffic 의 허용 규칙(-650, -500)은 기본값 500 인 규칙보다 앞에 놓입니다.')

b.fill('필터 목록 보기', '호스트에 정의된 네트워크 필터의 목록을 보는 `virsh` 하위 명령을 채우세요.', '필터 관련 하위 명령의 접두어에 목록을 뜻하는 말을 붙입니다.',
       'virsh {0}', ['nwfilter-list', 'net-list', 'iface-list', 'nodedev-list'], [0],
       '`nwfilter-list` 는 네트워크 필터 목록입니다. `net-list` 는 가상 네트워크, `iface-list` 는 호스트 인터페이스, `nodedev-list` 는 호스트 장치 목록입니다.')

b.order('VM 에 필터 적용하기', '실행 중인 VM 의 NIC 에 기존 필터를 처음 적용하려 합니다. 필터 이름을 아직 모르는 상태에서 시작해, **이름 확인 → 내용 확인 → 설정 → 반영 → 적용 확인** 흐름으로 올바른 순서로 놓으세요.', '이름을 알아야 내용을 볼 수 있고, 설정은 VM 이 다시 시작해야 반영됩니다.',
        ['VM 을 다시 시작한다', '도메인 XML 의 interface 에 filterref 를 넣는다', '포트별 적용 목록에서 필터가 걸렸는지 본다', '정의된 필터 목록에서 쓸 이름을 찾는다', '그 필터의 정의를 열어 무엇을 막는지 본다'], [3, 4, 1, 0, 2],
        '`nwfilter-list` 로 이름을 찾고, `nwfilter-dumpxml` 로 내용을 보고, `virsh edit` 으로 `<filterref>` 를 넣고, VM 을 다시 시작한 뒤 `nwfilter-binding-list` 로 포트에 걸렸는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# web02 의 포트 이름을 보고, 그 포트에 걸린 필터를 찾는다
cat /tmp/web02_iflist.log
grep vnet2 /tmp/bindings.log

echo no-mac-spoofing > /tmp/web02_filter.txt

# web02 만 clean-traffic 이 아니라 MAC 사칭만 막는 필터다. IP·ARP 사칭은 막히지 않는다''',
})

if __name__ == '__main__':
    preview(b)
