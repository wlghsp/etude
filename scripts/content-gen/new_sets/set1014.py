import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1014: 가상화 단원 48 쉬운 실습 — 퀴즈 406(CPU 설정)·407(메모리와 공유) 뒤, 퀴즈 416 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 가상화 분야 실습 비율 22%. 단원 48 은 퀴즈 380~417 이 길게 이어진다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: libvirt·virsh 는 없다. 도메인 XML 과 lscpu 출력 파일을 읽고 고치는 방식이다(1009·1010·601 과 같은 방식).
# 비교한 세트: 601(vCPU 수·메모리 크기·NIC 모델), 602(오버커밋·balloon 계산), 1009(이벤트·디스크·대역폭). CPU 고정·NUMA·hugepages 실습은 없었다.
# 새 각도(퀴즈 406·407 의 옵션): 한 NUMA 노드의 CPU 에 vCPU 하나씩 고정(vcpupin), 메모리도 같은 노드에서(numatune strict),
#   hugepages 로 받기와 필요한 2MiB 페이지 수, 최대 메모리와 시작 메모리 나누기(currentMemory), host-passthrough VM 찾기.

X = "/srv/vm/app01.xml"
Q = "['\\\"]"  # 작은따옴표나 큰따옴표 (sh 큰따옴표 안에서 ['"] 가 된다)
NQ = "[^'\\\"]"

DOMAIN = """<domain type='kvm'>
  <name>app01</name>
  <memory unit='KiB'>6291456</memory>
  <currentMemory unit='KiB'>6291456</currentMemory>
  <vcpu placement='static'>4</vcpu>
  <os>
    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>
    <boot dev='hd'/>
  </os>
  <cpu mode='host-model'/>
  <on_poweroff>destroy</on_poweroff>
  <on_reboot>restart</on_reboot>
  <on_crash>destroy</on_crash>
  <devices>
    <emulator>/usr/bin/qemu-system-x86_64</emulator>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='/var/lib/libvirt/images/app01.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <interface type='bridge'>
      <source bridge='br0'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
"""

LSCPU = """Architecture:            x86_64
CPU(s):                  32
On-line CPU(s) list:     0-31
Thread(s) per core:      2
Core(s) per socket:      8
Socket(s):               2
NUMA:
  NUMA node(s):          2
  NUMA node0 CPU(s):     0-7,16-23
  NUMA node1 CPU(s):     8-15,24-31
"""

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

SETUP = "rm -rf /srv/vm /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/vm; " + put(X, DOMAIN) + "; " + put("/srv/vm/lscpu.txt", LSCPU)
FLAT = f"tr -d '\\n' < {X}"
INTACT = f'grep -q "^</domain>" {X} && grep -q "<name>app01</name>" {X} && [ "$(grep -c "<disk " {X})" = 1 ] && [ "$(grep -c "</disk>" {X})" = 1 ]'

def attr(name):
    # 요소 문자열(줄 하나에 하나씩)에서 속성 값만 뽑는다. 속성 순서와 따옴표 종류는 상관없다
    return f"sed -n \"s/.*[[:space:]]{name}={Q}\\({NQ}*\\){Q}.*/\\1/p\""

# 메모리 값을 KiB 로 바꾸는 awk (unit 속성이 없으면 KiB)
TOKIB = "awk '{if(NF==1){u=\"\"; v=$1} else {u=$1; v=$2}; if(u==\"\"||u==\"KiB\"||u==\"k\"||u==\"K\") m=1; else if(u==\"b\"||u==\"bytes\") m=1/1024; else if(u==\"MiB\"||u==\"M\") m=1024; else if(u==\"GiB\"||u==\"G\") m=1048576; else m=-1; print v*m}'"

def mem_kib(tag):
    # <tag unit='X'>N</tag> 를 "X N" 으로 바꿔 KiB 로 계산한다
    return (f"{FLAT} | grep -o \"<{tag}[^>]*>[0-9]*</{tag}>\" | head -n 1 | "
            f"sed \"s/<{tag}[[:space:]]*unit={Q}\\({NQ}*\\){Q}[[:space:]]*>/\\1 /; s/<{tag}[[:space:]]*>/ /; s#</{tag}>##\" | " + TOKIB)

# 5: 여러 VM 의 XML. cpu mode 가 무작위다
MANY = "rm -rf /srv/vm /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/vm/qemu; awk '" + r'''
BEGIN{ srand(); split("web01 web02 db01 batch01 cache01 mon01", n, " "); split("host-model host-passthrough custom", M, " "); k=int(rand()*6)+1; ans="";
  for(i=1;i<=6;i++){ m=M[int(rand()*3)+1]; if(i==k) m="host-passthrough"; f="/srv/vm/qemu/" n[i] ".xml";
    printf "<domain type='\''kvm'\''>\n  <name>%s</name>\n  <memory unit='\''GiB'\''>%d</memory>\n  <vcpu placement='\''static'\''>%d</vcpu>\n  <os>\n    <type arch='\''x86_64'\'' machine='\''pc-q35-6.2'\''>hvm</type>\n  </os>\n", n[i], 2^(int(rand()*3)+1), 2^(int(rand()*3)+1) > f;
    if(m=="custom") printf "  <cpu mode='\''custom'\'' match='\''exact'\''>\n    <model fallback='\''forbid'\''>Cascadelake-Server</model>\n  </cpu>\n" > f;
    else if(m=="host-passthrough") printf "  <cpu mode='\''host-passthrough'\'' check='\''none'\'' migratable='\''on'\''/>\n" > f;
    else printf "  <cpu mode='\''host-model'\'' check='\''partial'\''/>\n" > f;
    printf "  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n  </devices>\n</domain>\n" > f; close(f);
    if(m=="host-passthrough") ans=ans n[i] "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1014, '도메인 XML 로 CPU·메모리 배치 고치기: vCPU 고정, 같은 NUMA 노드 메모리, hugepages, 시작 메모리, host-passthrough 찾기',
               '앞 퀴즈에서 본 cputune·numatune·memoryBacking·currentMemory·cpu mode 를 도메인 XML 에 직접 넣어 봅니다. 실제 서버에서는 같은 내용을 virsh edit 으로 고치고 VM 을 다시 시작해 반영합니다.',
               'linux', '가상화', 48, 0, '🧮',
               [{"title": "libvirt 도메인 XML: CPU 조정·메모리 백킹·NUMA", "url": "https://libvirt.org/formatdomain.html#cpu-tuning"}], 1014)
b.use_case = 'DB 나 지연에 민감한 VM 의 성능을 맞출 때, 메모리를 나중에 늘릴 여지를 둘 때, 마이그레이션이 실패할 VM 을 미리 찾을 때 써요.'

# 1
b.nt('vCPU 를 한 NUMA 노드의 CPU 에 고정하기',
     f'`{X}` 는 VM `app01`(vCPU 4개)의 도메인 XML 이고, 호스트의 `lscpu` 출력은 `/srv/vm/lscpu.txt` 에 있습니다. vCPU 0~3 을 NUMA node1 의 호스트 CPU 에 하나씩, 서로 겹치지 않게 고정하세요. 고정 설정은 CPU 조정 요소 안에 넣습니다.',
     'cputune 요소 안에 vcpu 와 cpuset 속성을 가진 요소를 vCPU 수만큼 넣습니다. node1 의 CPU 번호는 lscpu 의 NUMA 줄에 있습니다.',
     f"grep NUMA /srv/vm/lscpu.txt\nsed -i \"s#  <vcpu placement='static'>4</vcpu>#&\\n  <cputune>\\n    <vcpupin vcpu='0' cpuset='8'/>\\n    <vcpupin vcpu='1' cpuset='9'/>\\n    <vcpupin vcpu='2' cpuset='10'/>\\n    <vcpupin vcpu='3' cpuset='11'/>\\n  </cputune>#\" {X}\ngrep -A6 '<vcpu ' {X}\n\n# 실제 서버에서는 virsh vcpupin app01 0 8 --config 처럼 하나씩 넣어도 같은 XML 이 생긴다. 하이퍼스레드 짝(8 과 24)을 나눠 쓸지는 부하에 따라 정한다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('vCPU 0~3 이 모두 한 번씩 고정됐다', f"P=$({FLAT} | grep -o '<cputune>.*</cputune>' | grep -o '<vcpupin[^>]*>'); [ \"$(echo \"$P\" | grep -c .)\" = 4 ] && [ \"$(echo \"$P\" | {attr('vcpu')} | sort -n | tr '\\n' ' ')\" = '0 1 2 3 ' ]"),
      chk('고정한 CPU 가 서로 다르고 모두 node1 에 있다', f"C=$({FLAT} | grep -o '<cputune>.*</cputune>' | grep -o '<vcpupin[^>]*>' | {attr('cpuset')}); [ \"$(echo \"$C\" | grep -c .)\" = 4 ] && [ \"$(echo \"$C\" | sort -u | grep -c .)\" = 4 ] && echo \"$C\" | awk '!($0 ~ /^[0-9]+$/ && (($0>=8 && $0<=15) || ($0>=24 && $0<=31))) {{bad=1}} END {{exit bad}}'")])

# 2
b.nt('메모리도 같은 NUMA 노드에서 받기',
     f'`app01` 의 vCPU 는 이미 node1 에서 돌게 할 계획입니다. 메모리를 다른 노드에서 받으면 느려지므로, `{X}` 를 고쳐 이 VM 의 메모리를 node1 에서만 받게 하세요. 그 노드에 메모리가 모자라면 다른 노드로 넘치지 말고 실패하게 합니다.',
     'numatune 요소 안의 memory 요소에 mode 와 nodeset 을 줍니다. 넘치지 않고 실패하는 mode 는 퀴즈 407 에서 본 기본값입니다.',
     f"sed -i \"s#  <vcpu placement='static'>4</vcpu>#&\\n  <numatune>\\n    <memory mode='strict' nodeset='1'/>\\n  </numatune>#\" {X}\ngrep -A3 '<numatune>' {X}\n\n# preferred 는 모자라면 다른 노드에서 받고, interleave 는 여러 노드에 번갈아 둔다. strict 로 두면 node1 이 모자랄 때 VM 이 OOM 을 맞을 수 있으니 노드 여유를 본다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('numatune 이 메모리 노드를 정한다', f"{FLAT} | grep -o '<numatune>.*</numatune>' | grep -o '<memory[^>]*>' | {attr('nodeset')} | grep -qx 1"),
      chk('모자라도 다른 노드로 넘치지 않는다', f"M=$({FLAT} | grep -o '<numatune>.*</numatune>' | grep -o '<memory[^>]*>'); m=$(echo \"$M\" | {attr('mode')}); [ -z \"$m\" ] || [ \"$m\" = strict ]")])

# 3
b.nt('hugepages 로 메모리 받기',
     f'`app01` 의 메모리를 2MiB hugepage 로 받게 `{X}` 를 고치세요. 그리고 호스트에 미리 잡아 둬야 할 2MiB 페이지 수(이 VM 하나 몫)를 `/tmp/hugepages.txt` 에 숫자 하나로 쓰세요.',
     '메모리 백킹 요소 안에 hugepages 를 넣습니다. 페이지 수는 memory 요소의 크기(KiB)를 2MiB(2048KiB)로 나눈 값입니다.',
     f"grep '<memory ' {X}\nsed -i \"s#  <currentMemory unit='KiB'>6291456</currentMemory>#&\\n  <memoryBacking>\\n    <hugepages/>\\n  </memoryBacking>#\" {X}\necho $((6291456 / 2048)) > /tmp/hugepages.txt\ncat /tmp/hugepages.txt\n\n# 호스트에서는 sysctl vm.nr_hugepages=3072 로 잡고 /proc/meminfo 의 HugePages_Free 로 확인한다. 모자라면 VM 이 시작하지 못한다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('메모리를 hugepage 로 받는다', f"{FLAT} | grep -o '<memoryBacking>.*</memoryBacking>' | grep -Eq '<hugepages[[:space:]/>]'"),
      chk('페이지 크기를 따로 적었다면 2MiB 다', f"G=$({FLAT} | grep -o '<memoryBacking>.*</memoryBacking>' | grep -o '<page[[:space:]][^>]*>'); [ -z \"$G\" ] || [ \"$(echo \"$(echo \"$G\" | {attr('unit')}) $(echo \"$G\" | {attr('size')})\" | {TOKIB})\" = 2048 ]"),
      chk('필요한 페이지 수가 맞다', '[ "$(grep . /tmp/hugepages.txt | tr -d " \\t")" = 3072 ]')])

# 4
b.nt('최대 메모리와 시작 메모리 나누기',
     f'`app01` 은 평소에 4GiB 면 충분하지만, 바쁠 때는 재부팅 없이 6GiB 까지 늘리고 싶습니다(`virsh setmem`). `{X}` 를 고쳐 VM 이 4GiB 로 시작하고 6GiB 까지 늘릴 수 있게 하세요.',
     'memory 요소는 최대 크기, currentMemory 요소는 시작할 때 실제로 주는 크기입니다. 단위는 unit 속성으로 정합니다.',
     f"grep -i memory {X}\nsed -i \"s#<currentMemory unit='KiB'>6291456</currentMemory>#<currentMemory unit='KiB'>4194304</currentMemory>#\" {X}\ngrep -i memory {X}\n\n# 늘릴 때는 virsh setmem app01 6G --live. 게스트에 virtio balloon 드라이버가 있어야 한다. memory 자체를 늘리는 것은 재부팅이 필요하다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('최대 메모리는 6GiB 다', f'[ "$({mem_kib("memory")})" = 6291456 ]'),
      chk('시작 메모리는 4GiB 다', f'[ "$({mem_kib("currentMemory")})" = 4194304 ]')])

# 5
b.nt('다른 CPU 호스트로 옮기기 어려운 VM 찾기',
     '다음 달에 CPU 모델이 다른 새 호스트로 VM 을 라이브 마이그레이션합니다. `/srv/vm/qemu/` 의 도메인 XML 을 보고, 호스트 CPU 를 그대로 게스트에 보여 줘서 다른 CPU 로 옮기면 실패할 수 있는 VM 이름을 한 줄에 하나씩 `/tmp/passthrough.txt` 에 쓰세요.',
     'cpu 요소의 mode 를 보세요. 퀴즈 406 에서 본 세 가지 중 호스트 CPU 를 그대로 넘기는 것이 있습니다.',
     "grep -H '<cpu ' /srv/vm/qemu/*.xml\ngrep -l \"mode='host-passthrough'\" /srv/vm/qemu/*.xml | xargs -n1 basename | sed 's/\\.xml$//' > /tmp/passthrough.txt\ncat /tmp/passthrough.txt\n\n# host-model 은 libvirt 가 비슷한 모델로 맞춰 주고, custom 은 지정한 모델만 보여 줘 옮기기 쉽다. passthrough VM 은 두 호스트 CPU 가 같을 때만 옮기거나 custom 으로 바꾼다",
     MANY,
     [chk('/tmp/passthrough.txt 를 썼다', '[ -s /tmp/passthrough.txt ]'),
      chk('해당 VM 을 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < /tmp/passthrough.txt | grep . | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')])

b.choice('vCPU 와 메모리 노드가 다를 때',
         'vCPU 는 node1 CPU 에 고정했는데 numatune 을 주지 않아 메모리 대부분이 node0 에 잡혔습니다. 무엇이 문제일까요?',
         'CPU 가 다른 소켓의 메모리를 읽는 경우를 떠올려 보세요.',
         ['메모리 접근이 다른 노드를 거쳐 느려진다', 'VM 이 시작하지 못한다', 'vCPU 고정이 무시된다', 'hugepages 를 쓸 수 없게 된다'], 0,
         'NUMA 에서는 CPU 가 자기 노드의 메모리를 읽을 때 가장 빠르고, 다른 노드 메모리는 소켓 사이 연결을 거쳐 느립니다. 그래서 vCPU 를 고정할 때는 numatune 으로 메모리도 같은 노드에 둡니다.')

b.fill('실행 중인 VM 의 메모리 늘리기',
       '최대 6GiB, 시작 4GiB 로 둔 VM 을 재부팅 없이 6GiB 로 늘리려 합니다. 빈칸을 고르세요.',
       '최대값이 아니라 지금 쓰는 크기를 바꿉니다.',
       'virsh {0} app01 6G --live',
       ['setmem', 'setmaxmem', 'memtune', 'dommemstat'], [0],
       '`setmem` 은 currentMemory(지금 주는 크기)를 최대값 안에서 바꿉니다. `setmaxmem` 은 최대값을 바꾸며 보통 꺼진 VM 에만 됩니다. `memtune` 은 한도 조정, `dommemstat` 은 통계 보기입니다.')

b.order('VM 에 hugepages 쓰기',
        'VM 메모리를 2MiB hugepage 로 받게 하려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '호스트가 먼저 페이지를 잡아 두어야 VM 이 받아 갈 수 있습니다.',
        ['예약한 페이지가 확인되면 도메인 XML 에 memoryBacking 의 hugepages 를 넣는다', 'VM 메모리 크기로 필요한 페이지 수를 계산한다', 'VM 을 다시 시작하고 HugePages_Free 가 줄었는지 본다', '호스트에서 vm.nr_hugepages 로 페이지를 잡고 /proc/meminfo 로 확인한다'], [1, 3, 0, 2],
        '필요한 페이지 수를 먼저 계산하고, 호스트에 그만큼 잡아 둔 뒤 확인합니다. 그다음 XML 에 hugepages 를 넣고 VM 을 다시 시작해, 호스트의 HugePages_Free 가 그만큼 줄었는지 봅니다.')

if __name__ == '__main__':
    preview(b)
