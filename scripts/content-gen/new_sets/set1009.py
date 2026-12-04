import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1009: 가상화 단원 72(가상화 심화) 쉬운 실습 — 퀴즈 461(이벤트 동작)·462(disk 요소)·463(disk driver)·464·465(인터페이스) 뒤, 473 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 가상화 분야는 실습 비율 20%이고, 단원 72 는 퀴즈 열 개(459~475)가 이어진 뒤에야 실습이 나온다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: libvirt·virsh 는 없다. 도메인 XML 파일을 직접 고치는 방식이다(가상화 실습 601·604·609 와 같은 방식).
#   실제 서버에서는 virsh edit 이나 virsh define 으로 같은 내용을 넣는다.
# 비교한 세트: 601(vCPU·메모리·NIC 모델 virtio·디스크 경로·깨진 XML·영구 정의), 604(스냅샷·qemu-img), 609(풀·볼륨), 584(상황집).
# 새 각도(퀴즈 461~465 의 옵션): on_crash 덤프 뒤 재시작, on_reboot 이 destroy 라 재부팅하면 꺼지는 VM,
#   DB 용 디스크 driver(cache none·io native·discard unmap), 없는 ISO 때문에 못 뜨는 VM(startupPolicy optional), NIC 대역폭 제한.

X = "/srv/vm/db01.xml"
Q = "['\\\"]"  # 작은따옴표나 큰따옴표 (sh 큰따옴표 안에서 ['"] 가 된다)

DOMAIN = """<domain type='kvm'>
  <name>db01</name>
  <memory unit='GiB'>8</memory>
  <vcpu placement='static'>4</vcpu>
  <os>
    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>
    <boot dev='hd'/>
  </os>
  <on_poweroff>destroy</on_poweroff>
  <on_reboot>destroy</on_reboot>
  <on_crash>destroy</on_crash>
  <devices>
    <emulator>/usr/bin/qemu-system-x86_64</emulator>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='/var/lib/libvirt/images/db01.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <disk type='file' device='cdrom'>
      <driver name='qemu' type='raw'/>
      <source file='/var/lib/libvirt/iso/tools-2024.iso'/>
      <target dev='sda' bus='sata'/>
      <readonly/>
    </disk>
    <interface type='bridge'>
      <mac address='52:54:00:3a:1c:07'/>
      <source bridge='br0'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
"""

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

SETUP = "rm -rf /srv/vm; mkdir -p /srv/vm; " + put(X, DOMAIN)
FLAT = f"tr -d '\\n' < {X}"
INTACT = f'grep -q "^</domain>" {X} && grep -q "<name>db01</name>" {X} && [ "$(grep -c "<disk " {X})" = 2 ] && [ "$(grep -c "</disk>" {X})" = 2 ]'

def tag(name, value):
    return f'grep -Eq "^[[:space:]]*<{name}>{value}</{name}>[[:space:]]*$" {X}'

b = SetBuilder(1009, '도메인 XML 로 VM 동작 고치기: 죽으면 덤프 뒤 재시작, 재부팅하면 꺼지는 VM, DB 용 디스크 설정, 없는 ISO, NIC 대역폭 제한',
               '앞 퀴즈에서 본 libvirt 이벤트 동작·디스크 driver·startupPolicy·대역폭 설정을 도메인 XML 에 직접 넣어 봅니다. 실제 서버에서는 같은 내용을 virsh edit 으로 고칩니다.',
               'linux', '가상화', 72, 0, '🧩',
               [{"title": "libvirt 도메인 XML 형식", "url": "https://libvirt.org/formatdomain.html"}], 1009)
b.use_case = 'VM 이 죽거나 재부팅한 뒤 돌아오지 않을 때, DB VM 의 디스크 성능을 맞출 때, ISO 하나 때문에 VM 이 안 뜰 때, VM 하나가 네트워크를 독차지할 때 써요.'

# 1
b.nt('게스트가 죽으면 덤프 남기고 다시 시작',
     f'`{X}` 는 DB VM `db01` 의 도메인 XML 입니다. 게스트 커널이 죽으면(crash) 지금은 VM 이 그냥 꺼집니다. 원인을 볼 수 있게 메모리 덤프를 남긴 뒤 다시 시작하도록 바꾸세요.',
     'on_crash 요소가 받는 값 중에 덤프와 재시작을 함께 하는 것이 있습니다. 퀴즈에서 본 값을 떠올려 보세요.',
     f"grep -n '<on_' {X}\nsed -i 's#<on_crash>destroy</on_crash>#<on_crash>coredump-restart</on_crash>#' {X}\ngrep -n '<on_' {X}\n\n# 실제 서버에서는 virsh edit db01 로 고친다. 덤프는 /var/lib/libvirt/qemu/dump 에 쌓이니 디스크 공간도 본다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('죽으면 덤프 뒤 다시 시작한다', tag('on_crash', 'coredump-restart'))])

# 2
b.nt('재부팅하면 꺼져 버리는 VM',
     f'게스트 안에서 `reboot` 을 하면 `db01` 이 다시 켜지지 않고 꺼진 채로 남습니다. `{X}` 를 고쳐 게스트가 재부팅하면 VM 도 다시 시작되게 하세요. 전원 끄기(poweroff) 동작은 그대로 둡니다.',
     '게스트가 재부팅할 때의 동작을 정하는 요소를 찾으세요. 지금 값은 VM 을 없애는(꺼 버리는) 동작입니다.',
     f"grep -n '<on_' {X}\nsed -i 's#<on_reboot>destroy</on_reboot>#<on_reboot>restart</on_reboot>#' {X}\ngrep -n '<on_' {X}\n\n# 설치용으로 잠깐 on_reboot 을 destroy 로 두는 경우가 있는데(설치 뒤 자동 재부팅 막기), 설치가 끝나면 restart 로 되돌려야 한다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('재부팅하면 다시 시작한다', tag('on_reboot', 'restart')),
      chk('전원 끄기 동작은 그대로다', tag('on_poweroff', 'destroy'))])

# 3
b.nt('DB 용 디스크 설정',
     f'`db01` 의 첫 디스크(`vda`)에 DB 가 돕니다. DB 가 자기 캐시를 쓰므로 호스트 페이지 캐시를 거치지 않게(cache none), 비동기 입출력은 리눅스 네이티브 AIO 로(io native), 게스트가 지운 블록을 이미지 파일에서도 돌려받게(discard unmap) `vda` 의 `driver` 요소를 고치세요. 형식(qcow2)은 그대로입니다. CD-ROM 디스크는 건드리지 않습니다.',
     '호스트 캐시·비동기 입출력·discard 는 모두 disk 의 driver 요소 속성으로 정합니다. 고칠 줄이 qcow2 디스크의 것인지 확인하세요.',
     f"grep -n '<driver' {X}\nsed -i \"s#<driver name='qemu' type='qcow2'/>#<driver name='qemu' type='qcow2' cache='none' io='native' discard='unmap'/>#\" {X}\ngrep -n '<driver' {X}\n\n# cache=none 은 O_DIRECT 로 호스트 캐시를 건너뛰어 DB 의 이중 캐시를 없애고, 정전 때 안전성도 좋다. discard=unmap 은 게스트의 fstrim 이 이미지 크기를 줄이게 한다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('vda 디스크가 캐시 없이 네이티브 AIO 를 쓴다', f'l=$(grep "<driver[^>]*qcow2" {X}); echo "$l" | grep -q "cache={Q}none{Q}" && echo "$l" | grep -q "io={Q}native{Q}"'),
      chk('지운 블록을 이미지에 돌려준다', f'grep "<driver[^>]*qcow2" {X} | grep -q "discard={Q}unmap{Q}"'),
      chk('CD-ROM 디스크는 그대로다', f'grep "<driver" {X} | grep -q "type={Q}raw{Q}"')])

# 4
b.nt('없는 ISO 때문에 못 뜨는 VM',
     f'도구 ISO(`tools-2024.iso`)를 정리하며 지웠더니 `db01` 이 `Cannot access storage file` 오류로 시작하지 못합니다. ISO 를 되살리지 않고, CD-ROM 의 파일이 없으면 그 장치만 비운 채 VM 이 뜨도록 `{X}` 의 CD-ROM `source` 를 고치세요.',
     'disk 의 source 요소에는 파일이 없을 때 어떻게 할지 정하는 속성이 있습니다. 퀴즈 462 에서 본 값 중 "없으면 빼고 시작" 하는 것을 고르세요.',
     f"grep -n 'tools-2024.iso' {X}\nsed -i \"s#<source file='/var/lib/libvirt/iso/tools-2024.iso'/>#<source file='/var/lib/libvirt/iso/tools-2024.iso' startupPolicy='optional'/>#\" {X}\ngrep -n 'startupPolicy' {X}\n\n# optional 은 파일이 없으면 그 디스크를 빼고 시작한다. 시작 실패를 막을 뿐이니, 필요 없는 ISO 는 virsh change-media 로 아예 빼 두는 편이 깔끔하다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('ISO 가 없으면 빼고 시작한다', f'grep "tools-2024.iso" {X} | grep -q "startupPolicy={Q}optional{Q}"'),
      chk('DB 디스크에는 넣지 않았다', f'! grep "db01.qcow2" {X} | grep -q startupPolicy')])

# 5
b.nt('VM 하나가 네트워크를 독차지할 때',
     f'`db01` 의 백업 작업이 브리지 대역을 다 써서 같은 호스트의 다른 VM 이 느려집니다. `db01` 의 NIC 에서 나가는(outbound) 트래픽을 평균 10240 KiB/s 로 제한하는 설정을 `{X}` 의 `interface` 안에 넣으세요.',
     'interface 안에 대역폭 요소를 두고, 그 안에 방향별 요소를 둡니다. 방향은 VM 쪽에서 본 것입니다.',
     f"sed -i \"s#      <model type='virtio'/>#      <model type='virtio'/>\\n      <bandwidth>\\n        <outbound average='10240'/>\\n      </bandwidth>#\" {X}\nsed -n '/<interface/,/<\\/interface>/p' {X}\n\n# outbound 는 VM 이 내보내는 쪽, inbound 는 VM 이 받는 쪽이다. 실제로는 호스트의 tc 규칙으로 걸리며, 실행 중에는 virsh domiftune 으로도 바꿀 수 있다",
     SETUP,
     [chk('XML 이 망가지지 않았다', INTACT),
      chk('interface 안에 bandwidth 가 있다', f'{FLAT} | grep -Eq "<interface[^>]*>.*<bandwidth>.*</bandwidth>.*</interface>"'),
      chk('나가는 트래픽을 평균 10240 으로 제한한다', f'{FLAT} | grep -Eo "<bandwidth>.*</bandwidth>" | grep -Eq "<outbound[^>]*average={Q}10240{Q}"')])

b.choice('on_reboot 을 destroy 로 두는 때',
         '`<on_reboot>destroy</on_reboot>` 를 일부러 두는 가장 흔한 경우는?',
         'VM 이 처음 만들어질 때를 떠올려 보세요.',
         ['OS 설치가 끝난 뒤 자동 재부팅으로 설치 매체에서 다시 부팅되는 것을 막을 때', 'DB VM 의 성능을 높일 때', '라이브 마이그레이션을 할 때', '스냅샷을 만들 때'], 0,
         '설치 마지막의 재부팅에서 VM 을 끄면, 설치 매체를 빼고 부팅 순서를 바꾼 뒤 켤 수 있습니다. 설치가 끝나면 restart 로 되돌립니다.')

b.fill('호스트 캐시를 건너뛰는 디스크',
       'DB VM 의 디스크가 호스트 페이지 캐시를 거치지 않게 하려 합니다. 빈칸을 고르세요.',
       'O_DIRECT 로 여는 캐시 모드입니다.',
       "<driver name='qemu' type='qcow2' cache='{0}'/>",
       ['none', 'writeback', 'unsafe', 'directsync'], [0],
       '`none` 은 호스트 캐시를 건너뛰고(O_DIRECT) 쓰기 완료는 게스트의 flush 에 맡깁니다. `writeback` 은 호스트 캐시를 쓰고, `unsafe` 는 flush 를 무시해 정전에 위험하며, `directsync` 는 매번 동기 쓰기라 느립니다.')

b.order('실행 중인 VM 의 XML 을 바꾸는 순서',
        '실행 중인 VM 의 디스크 driver 설정을 바꾸려 합니다. 알맞은 순서로 카드를 놓으세요.',
        'driver 설정은 다음 시작부터 반영됩니다.',
        ['VM 을 끄고 다시 켠다', 'virsh dumpxml 로 지금 정의를 백업한다', 'virsh edit 으로 고치고 저장한다(저장할 때 XML 을 검증한다)', 'virsh dumpxml 로 바뀐 값을 확인한다'], [1, 2, 0, 3],
        '먼저 지금 정의를 파일로 남기고, virsh edit 으로 고칩니다(저장할 때 XML 검증). 디스크 driver 는 다음 시작부터 반영되므로 VM 을 끄고 켠 뒤 dumpxml 로 확인합니다. reboot 은 같은 QEMU 프로세스라 반영되지 않습니다.')

if __name__ == '__main__':
    preview(b)
