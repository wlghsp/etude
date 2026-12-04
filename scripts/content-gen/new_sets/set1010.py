import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1010: 가상화 단원 72 쉬운 실습 — 퀴즈 473(virsh 로 가상 네트워크 다루기)·474(볼륨)·475(호스트 인터페이스) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 가상화 분야는 실습 비율 20%이고, 단원 72 의 퀴즈 473~475 뒤에 가상 네트워크 XML 을 다루는 실습이 없었다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: libvirt·virsh 는 없다. virsh net-list 출력과 네트워크 XML 파일을 읽고 고치는 방식이다(가상화 실습 601·609 와 같은 방식).
# 비교한 세트: 605(브리지 네트워크로 VM 연결), 609(풀·볼륨), 624(nwfilter), 584:1(MAC 으로 IP 찾기), 416·473(퀴즈).
# 새 각도: 재부팅하면 사라지는(일시) 네트워크와 자동 시작이 꺼진 네트워크 찾기, 서브넷 밖 DHCP 범위 고치기,
#   forward 를 빼 격리 네트워크 만들기, DHCP 고정 할당 넣기.
# 정답은 setup 이 /var/tmp/.lab_answer 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다.

N = "/srv/net"
Q = "['\\\"]"  # 작은따옴표나 큰따옴표 (sh 큰따옴표 안에서 ['"] 가 된다)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def same(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -d "[:space:]" < ' + f + ')" = "$(tr -d "[:space:]" < /var/tmp/.lab_answer)" ]'

PREP = f"rm -rf {N} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {N}"

# 1·2: virsh net-list --all 출력. 무작위로 하나는 일시(Persistent no), 다른 하나는 자동 시작 꺼짐
LIST = PREP + "; awk '" + r'''BEGIN{srand(); split("default backup-net dmz lab-net storage-net",n," "); a=int(rand()*5)+1; do { b=int(rand()*5)+1 } while(b==a);
  f="/srv/net/net-list.txt"; printf " Name          State    Autostart   Persistent\n----------------------------------------------\n" > f;
  for(i=1;i<=5;i++){ st="active"; au="yes"; pe="yes"; if(i==a){ au="no"; pe="no" } if(i==b){ au="no" } printf " %-13s %-8s %-11s %s\n", n[i], st, au, pe > f }
  print n[a] > "/var/tmp/.transient"; print n[b] > "/var/tmp/.autostart" }' '''
S1 = LIST + "; cp /var/tmp/.transient /var/tmp/.lab_answer"
S2 = LIST + "; cp /var/tmp/.autostart /var/tmp/.lab_answer"

# 3: DHCP 범위가 서브넷 밖이다
NET3 = """<network>
  <name>lab-net</name>
  <forward mode='nat'/>
  <bridge name='virbr10' stp='on' delay='0'/>
  <ip address='192.168.100.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='192.168.10.100' end='192.168.10.200'/>
    </dhcp>
  </ip>
</network>
"""
S3 = PREP + "; " + put(f"{N}/lab-net.xml", NET3)

# 4: 외부로 나가면 안 되는 테스트 네트워크인데 nat 로 되어 있다
NET4 = """<network>
  <name>test-isolated</name>
  <forward mode='nat'/>
  <bridge name='virbr20' stp='on' delay='0'/>
  <ip address='10.20.0.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='10.20.0.10' end='10.20.0.50'/>
    </dhcp>
  </ip>
</network>
"""
S4 = PREP + "; " + put(f"{N}/test-isolated.xml", NET4)

# 5: DB VM 이 늘 같은 주소를 받게 고정 할당을 넣는다
NET5 = """<network>
  <name>default</name>
  <forward mode='nat'/>
  <bridge name='virbr0' stp='on' delay='0'/>
  <ip address='192.168.122.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='192.168.122.100' end='192.168.122.254'/>
    </dhcp>
  </ip>
</network>
"""
S5 = PREP + "; " + put(f"{N}/default.xml", NET5)

def intact(f, name):
    return f'grep -q "<name>{name}</name>" {f} && grep -q "^</network>" {f} && [ "$(grep -c "<ip " {f})" = 1 ] && grep -q "</ip>" {f}'

b = SetBuilder(1010, 'libvirt 가상 네트워크 다루기: 사라지는 네트워크, 자동 시작, 서브넷 밖 DHCP 범위, 격리 네트워크, DHCP 고정 할당',
               '앞 퀴즈에서 본 virsh 가상 네트워크 명령과 네트워크 XML 을 직접 다뤄 봅니다. net-list 출력에서 재부팅 뒤 문제가 될 네트워크를 찾고, 네트워크 XML 의 DHCP 범위·forward·고정 할당을 고칩니다. 실제 서버에서는 같은 내용을 virsh net-edit 으로 고칩니다.',
               'linux', '가상화', 72, 0, '🕸️',
               [{"title": "libvirt 네트워크 XML 형식", "url": "https://libvirt.org/formatnetwork.html"}, {"title": "virsh 매뉴얼", "url": "https://www.libvirt.org/manpages/virsh.html"}], 1010)
b.use_case = '호스트를 재부팅했더니 VM 네트워크가 없어지거나, VM 이 주소를 못 받거나, 테스트 VM 을 외부와 끊거나, DB VM 주소를 고정할 때 써요.'

# 1
b.nt('재부팅하면 사라지는 네트워크',
     f'호스트 재부팅을 앞두고 `virsh net-list --all` 결과를 `{N}/net-list.txt` 에 남겼습니다. 이 중 정의 파일이 없어(net-create 로 만든 일시 네트워크) 재부팅하면 아예 사라지는 네트워크 이름을 `/tmp/transient.txt` 에 쓰세요.',
     'net-create 로 만든 네트워크는 실행 중에만 있고 정의가 남지 않습니다. 어느 칸이 그것을 알려 줄까요?',
     f"cat {N}/net-list.txt\nawk '$4==\"no\" {{print $1}}' {N}/net-list.txt > /tmp/transient.txt\ncat /tmp/transient.txt\n\n# 일시 네트워크는 virsh net-dumpxml 로 XML 을 받아 net-define 으로 영구 정의로 바꾼다. 영구가 아니면 autostart 도 켤 수 없다",
     S1,
     [chk('/tmp/transient.txt 에 이름을 썼다', '[ "$(grep -c . /tmp/transient.txt)" = 1 ]'),
      chk('재부팅하면 사라질 네트워크를 골랐다', same('/tmp/transient.txt'))])

# 2
b.nt('재부팅 뒤 꺼져 있을 네트워크',
     f'같은 `{N}/net-list.txt` 에서, 정의는 남지만(영구) 자동 시작이 꺼져 있어 재부팅 뒤 켜지지 않을 네트워크 이름을 `/tmp/noautostart.txt` 에 쓰세요. 일시 네트워크는 빼고 셉니다.',
     'Autostart 와 Persistent 두 칸을 함께 보세요.',
     f"cat {N}/net-list.txt\nawk '$3==\"no\" && $4==\"yes\" {{print $1}}' {N}/net-list.txt > /tmp/noautostart.txt\ncat /tmp/noautostart.txt\n\n# virsh net-autostart <이름> 으로 켠다. 그 네트워크에 붙은 VM 은 네트워크가 없으면 시작하지 못한다",
     S2,
     [chk('/tmp/noautostart.txt 에 이름을 썼다', '[ "$(grep -c . /tmp/noautostart.txt)" = 1 ]'),
      chk('자동 시작이 꺼진 영구 네트워크를 골랐다', same('/tmp/noautostart.txt'))])

# 3
b.nt('VM 이 주소를 못 받는 네트워크',
     f'`lab-net` 에 붙인 VM 이 DHCP 주소를 받지 못합니다. `{N}/lab-net.xml` 을 보면 DHCP 로 나눠 줄 범위가 네트워크의 서브넷 밖에 있습니다. 범위를 서브넷 안의 `.100` 부터 `.200` 까지로 고치세요. 게이트웨이 주소(ip address)는 그대로 둡니다.',
     'ip 요소의 address 와 netmask 가 서브넷입니다. range 의 start·end 가 그 안에 있어야 합니다.',
     f"grep -nE '<ip |<range' {N}/lab-net.xml\nsed -i \"s#<range start='192.168.10.100' end='192.168.10.200'/>#<range start='192.168.100.100' end='192.168.100.200'/>#\" {N}/lab-net.xml\ngrep -n '<range' {N}/lab-net.xml\n\n# 실제로는 virsh net-edit lab-net 으로 고치고 net-destroy·net-start 로 다시 띄운다(또는 net-update 로 실행 중에 바꾼다)",
     S3,
     [chk('XML 이 망가지지 않았다', intact(f'{N}/lab-net.xml', 'lab-net')),
      chk('범위가 서브넷 안의 .100~.200 이다', f'l=$(grep "<range" {N}/lab-net.xml); echo "$l" | grep -q "start={Q}192\\.168\\.100\\.100{Q}" && echo "$l" | grep -q "end={Q}192\\.168\\.100\\.200{Q}"'),
      chk('게이트웨이 주소는 그대로다', f'grep -q "<ip address={Q}192\\.168\\.100\\.1{Q} netmask=.255\\.255\\.255\\.0.>" {N}/lab-net.xml')])

# 4
b.nt('외부와 끊긴 테스트 네트워크',
     f'`test-isolated` 네트워크의 VM 끼리는 통신하되, 호스트 밖으로는 나가지 못하게 하려 합니다. 지금은 NAT 로 밖에 나갈 수 있습니다. `{N}/test-isolated.xml` 을 고쳐 격리 네트워크로 만드세요. VM 끼리와 호스트와의 통신, DHCP 는 그대로 둡니다.',
     '바깥으로 내보내는 방식을 정하는 요소가 있습니다. 그 요소가 아예 없으면 libvirt 는 격리 네트워크로 만듭니다.',
     f"grep -n forward {N}/test-isolated.xml\nsed -i '/<forward /d' {N}/test-isolated.xml\ncat {N}/test-isolated.xml\n\n# forward 가 없으면 VM 끼리와 호스트(virbr20 주소)까지만 통한다. route·open 은 NAT 없이 밖으로 보내는 방식이라 격리가 아니다",
     S4,
     [chk('XML 이 망가지지 않았다', intact(f'{N}/test-isolated.xml', 'test-isolated')),
      chk('밖으로 내보내는 설정이 없다', f'! grep -q "<forward" {N}/test-isolated.xml'),
      chk('DHCP 와 브리지는 그대로다', f'grep -q "<range start={Q}10\\.20\\.0\\.10{Q}" {N}/test-isolated.xml && grep -q "<bridge name={Q}virbr20{Q}" {N}/test-isolated.xml')])

# 5
b.nt('DB VM 에 늘 같은 주소 주기',
     f'`default` 네트워크에 붙은 DB VM `db01`(MAC `52:54:00:3a:1c:07`)이 재시작할 때마다 다른 주소를 받아 앱 설정이 깨집니다. `{N}/default.xml` 의 DHCP 설정에 이 VM 이 늘 `192.168.122.50` 을 받도록 고정 할당을 넣으세요. 기존 범위는 그대로 둡니다.',
     'dhcp 요소 안에 range 와 나란히, MAC·이름·주소를 속성으로 갖는 요소를 넣습니다. 고정 주소는 범위 밖에 두면 겹치지 않습니다.',
     f"sed -i \"s#      <range start='192.168.122.100' end='192.168.122.254'/>#&\\n      <host mac='52:54:00:3a:1c:07' name='db01' ip='192.168.122.50'/>#\" {N}/default.xml\nsed -n '/<dhcp>/,/<\\/dhcp>/p' {N}/default.xml\n\n# 실행 중인 네트워크에는 virsh net-update default add ip-dhcp-host \"<host mac='...' ip='...'/>\" --live --config 로 바로 넣을 수 있다",
     S5,
     [chk('XML 이 망가지지 않았다', intact(f'{N}/default.xml', 'default')),
      chk('dhcp 안에 db01 의 고정 할당이 있다', f"tr -d '\\n' < {N}/default.xml | grep -Eo '<dhcp>.*</dhcp>' | grep -Eo '<host [^>]*>' | grep -i 'mac=.52:54:00:3a:1c:07.' | grep -q \"ip={Q}192\\.168\\.122\\.50{Q}\""),
      chk('기존 범위는 그대로다', f'grep -q "<range start={Q}192\\.168\\.122\\.100{Q} end=.192\\.168\\.122\\.254./>" {N}/default.xml')])

b.choice('net-create 와 net-define',
         '`virsh net-create net.xml` 로 만든 네트워크와 `virsh net-define net.xml` 뒤 `net-start` 로 띄운 네트워크의 차이는?',
         '호스트를 재부팅한 뒤를 생각해 보세요.',
         ['net-create 로 만든 것은 정의가 남지 않아 재부팅하거나 멈추면 사라진다', '둘은 완전히 같다', 'net-define 으로 만든 것은 자동으로 autostart 가 켜진다', 'net-create 는 NAT 네트워크만 만들 수 있다'], 0,
         'net-create 는 일시(transient) 네트워크라 멈추면 정의도 사라집니다. net-define 은 정의를 남기지만 autostart 는 따로 켜야 합니다.')

b.fill('실행 중인 네트워크에 고정 할당 넣기',
       '실행 중인 default 네트워크에 DHCP 고정 할당을 넣고, 재시작 뒤에도 남게 하려 합니다. 빈칸을 고르세요.',
       '지금 실행 중인 것과 정의 파일 둘 다 바꾸는 옵션 둘입니다.',
       "virsh net-update default add ip-dhcp-host \"<host mac='52:54:00:3a:1c:07' ip='192.168.122.50'/>\" {0}",
       ['--live --config', '--force', '--current', '--persistent-only'], [0],
       '`--live` 는 실행 중인 네트워크에, `--config` 는 저장된 정의에 반영합니다. 둘 다 주어야 지금 바로 적용되고 재시작 뒤에도 남습니다.')

b.order('네트워크 XML 을 고쳐 반영하는 순서',
        '실행 중인 가상 네트워크의 DHCP 범위를 net-update 없이 고치려 합니다. 네트워크가 실행 중인 상태에서 net-edit 부터 시작한다고 할 때 알맞은 순서로 카드를 놓으세요.',
        '정의를 고친 뒤 네트워크를 다시 띄워야 반영됩니다.',
        ['virsh net-start 로 다시 띄운다', 'virsh net-edit 으로 정의를 고친다', 'virsh net-destroy 로 네트워크를 멈춘다', '붙어 있던 VM 의 NIC 를 다시 연결하거나 VM 을 재시작한다'], [1, 2, 0, 3],
        'net-edit 은 정의만 바꾸므로 net-destroy·net-start 로 다시 띄워야 반영됩니다. 네트워크를 다시 띄우면 붙어 있던 VM 의 연결이 끊기니 NIC 를 다시 연결하거나 VM 을 재시작합니다. 이 끊김이 싫으면 net-update --live 를 씁니다.')

if __name__ == '__main__':
    preview(b)
