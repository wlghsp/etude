import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1018: 가상화 단원 48 쉬운 실습 — 퀴즈 395(libvirt 마이그레이션) 뒤, 퀴즈 406 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 가상화 분야 실습 비율 22%. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: libvirt·virsh 는 없다. virsh domjobinfo 출력, 오류 기록, 도메인 XML 을 읽고 고치는 방식이다(1009·1010·1014 와 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 395(퀴즈: p2p·터널링·--copy-storage-all 등 옵션), 584(상황집: 마이그레이션 명령 적기·공유 스토리지 없는 마이그레이션 개념).
# 새 각도: domjobinfo 로 메모리가 더럽혀지는 속도와 대역폭을 비교해 끝날지 판단하기, "Unsafe migration" 오류를 디스크 cache 로 고치기,
#   디스크가 공유 스토리지 밖에 있어 스토리지까지 옮겨야 하는 VM 찾기.

V = "/srv/vm"
PREP = f"rm -rf {V} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {V}/qemu"
Q = "['\\\"]"  # 작은따옴표나 큰따옴표 (sh 큰따옴표 안에서 ['"] 가 된다)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t" | tr A-Z a-z)" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'

# 1: domjobinfo. dirty rate 를 MiB/s 로 바꿔 대역폭과 비교한다
JOB = PREP + "; awk '" + r'''
BEGIN{ srand(); bw=80+int(rand()*60); conv=(rand()<0.5); d=conv? bw-25-int(rand()*30) : bw+20+int(rand()*60); pages=d*256; mp=30+rand()*30; mr=2+rand()*6;
  f="/srv/vm/domjobinfo.txt";
  printf "Job type:         Unbounded\nOperation:        Outgoing migration\nTime elapsed:     %d       ms\nData processed:   %.3f GiB\nData remaining:   %.3f GiB\nData total:       32.008 GiB\n", 120000+int(rand()*200000), mp+0.01, mr > f;
  printf "Memory processed: %.3f GiB\nMemory remaining: %.3f GiB\nMemory total:     32.008 GiB\nMemory bandwidth: %d.000 MiB/s\nDirty rate:       %d        pages/s\nPage size:        4096         bytes\nIteration:        %d\nPostcopy requests: 0\nConstant pages:   %d\nNormal pages:     %d\nExpected downtime: %d         ms\nSetup time:       41           ms\n", mp, mr, bw, pages, 8+int(rand()*20), 1200000+int(rand()*900000), 7000000+int(rand()*3000000), 300+int(rand()*5000) > f;
  print d "\n" (conv? "yes" : "no") > "/var/tmp/.lab_answer" }' '''

DOMAIN = """<domain type='kvm'>
  <name>erp01</name>
  <memory unit='GiB'>16</memory>
  <vcpu placement='static'>8</vcpu>
  <os>
    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>
  </os>
  <devices>
    <emulator>/usr/bin/qemu-system-x86_64</emulator>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2' cache='writeback' io='threads'/>
      <source file='/var/lib/libvirt/shared/erp01.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <interface type='bridge'>
      <source bridge='br0'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
"""
ERR = """$ virsh migrate --live --persistent erp01 qemu+ssh://kvm02/system
error: Unsafe migration: Migration may lead to data corruption if disks use cache other than none or directsync
"""
X = f"{V}/erp01.xml"
S2 = PREP + "; " + put(X, DOMAIN) + "; " + put(f"{V}/migrate-error.txt", ERR)

# 3: 여러 VM 의 디스크 위치. 공유 스토리지는 /var/lib/libvirt/shared 하나다
MANY = PREP + "; " + put(f"{V}/mounts.txt", "kvm-nfs01:/export/vmstore /var/lib/libvirt/shared nfs4 rw,relatime,vers=4.1,hard,proto=tcp 0 0\n") + "; awk '" + r'''
function disk(f, p, dev) { printf "    <disk type='\''file'\'' device='\''disk'\''>\n      <driver name='\''qemu'\'' type='\''qcow2'\'' cache='\''none'\''/>\n      <source file='\''%s'\''/>\n      <target dev='\''%s'\'' bus='\''virtio'\''/>\n    </disk>\n", p, dev > f }
BEGIN{ srand(); split("web01 web02 db01 batch01 cache01 mon01", n, " "); k=int(rand()*6)+1; ans="";
  for(i=1;i<=6;i++){ f="/srv/vm/qemu/" n[i] ".xml"; r=int(rand()*4); if(i==k) r=1; if(i==(k%6)+1) r=0;
    printf "<domain type='\''kvm'\''>\n  <name>%s</name>\n  <devices>\n", n[i] > f;
    disk(f, "/var/lib/libvirt/" ((r==1)? "images" : "shared") "/" n[i] ".qcow2", "vda");
    if(r==2) disk(f, "/var/lib/libvirt/images/" n[i] "-data.qcow2", "vdb");
    if(r==3) printf "    <disk type='\''file'\'' device='\''cdrom'\''>\n      <source file='\''/var/lib/libvirt/shared/iso/tools.iso'\''/>\n      <target dev='\''sda'\'' bus='\''sata'\''/>\n      <readonly/>\n    </disk>\n" > f;
    printf "  </devices>\n</domain>\n" > f; close(f);
    if(r==1 || r==2) ans=ans n[i] "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1018, 'libvirt 마이그레이션 손연습: 라이브 마이그레이션이 끝날지 읽기, Unsafe migration 고치기, 스토리지까지 옮길 VM 찾기',
               '앞 퀴즈에서 본 라이브 마이그레이션을 실제 출력과 설정으로 다뤄 봅니다. 이 실습 환경에는 libvirt 가 없어서, virsh 출력·오류 기록·도메인 XML 을 읽고 고칩니다.',
               'linux', '가상화', 48, 0, '🚚',
               [{"title": "libvirt 마이그레이션", "url": "https://libvirt.org/migration.html"}, {"title": "virsh(1)", "url": "https://libvirt.org/manpages/virsh.html"}], 1018)
b.use_case = '호스트 점검 전에 VM 을 옮기다 마이그레이션이 끝나지 않거나 바로 거부될 때, 공유 스토리지에 없는 디스크 때문에 옮기기 실패할 VM 을 미리 찾을 때 써요.'

# 1
b.nt('진행 중인 라이브 마이그레이션 읽기',
     f'DB VM 의 라이브 마이그레이션이 생각보다 오래 걸리고 있습니다. 진행 중에 받은 `virsh domjobinfo` 출력이 `{V}/domjobinfo.txt` 에 있습니다. `/tmp/converge.txt` 첫 줄에 게스트가 메모리를 더럽히는 속도를 MiB/s 정수로, 둘째 줄에 지금 대역폭으로 결국 끝날 수 있으면 `yes`, 아니면 `no` 를 쓰세요.',
     '더럽혀지는 속도는 Dirty rate(초당 페이지 수)에 Page size 를 곱한 값입니다. 1 MiB 는 1048576 바이트입니다. 보내는 속도(Memory bandwidth)보다 더럽혀지는 속도가 빠르면 남은 양이 줄지 않습니다.',
     f"cat {V}/domjobinfo.txt\nawk '/^Dirty rate/ {{d=$3}} /^Page size/ {{p=$3}} /^Memory bandwidth/ {{bw=$3}} END {{m=d*p/1048576; print m; print (m < bw)? \"yes\" : \"no\"}}' {V}/domjobinfo.txt > /tmp/converge.txt\ncat /tmp/converge.txt\n\n# 끝나지 않으면 --auto-converge(vCPU 를 늦춰 더럽히는 속도를 낮춤)나 --postcopy 를 쓰거나, virsh migrate-setspeed 로 대역폭을 늘리거나,\n# virsh migrate-setmaxdowntime 으로 허용 정지 시간을 늘린다. 쓰기가 많은 배치 작업이 끝난 뒤에 옮기는 것도 방법이다",
     JOB,
     [chk('/tmp/converge.txt 가 두 줄이다', '[ "$(grep -c . /tmp/converge.txt)" = 2 ]'),
      chk('더럽히는 속도가 맞다', first_line('/tmp/converge.txt', 1)),
      chk('끝날 수 있는지 판단이 맞다', first_line('/tmp/converge.txt', 2))])

# 2
b.nt('Unsafe migration 오류 고치기',
     f'`erp01` 을 옮기려 하자 `{V}/migrate-error.txt` 의 오류로 바로 거부됐습니다. 디스크는 이미 공유 스토리지(NFS)에 있습니다. `{X}` 를 고쳐 이 오류 없이 옮길 수 있게 하세요. 디스크 형식과 다른 설정은 그대로 둡니다.',
     '오류 문장이 허용하는 값을 말해 줍니다. 디스크 driver 요소의 cache 속성을 보세요.',
     f"cat {V}/migrate-error.txt\nsed -i \"s/cache='writeback'/cache='none'/\" {X}\ngrep '<driver' {X}\n\n# writeback 이면 출발 호스트의 페이지 캐시에 아직 디스크로 안 간 쓰기가 남아 있을 수 있다. 도착 호스트가 그 전 내용을 읽으면 데이터가 깨진다.\n# 실제로는 virsh edit erp01 로 고치고 VM 을 껐다 켜야 반영된다(--unsafe 로 검사를 건너뛰는 것은 권하지 않는다)",
     S2,
     [chk('XML 이 망가지지 않았다', f'grep -q "^</domain>" {X} && grep -q "<name>erp01</name>" {X} && [ "$(grep -c "<disk " {X})" = 1 ]'),
      chk('디스크 cache 가 마이그레이션에 안전한 값이다', f"c=$(tr -d '\\n' < {X} | grep -o '<driver[^>]*>' | sed -n \"s/.*[[:space:]]cache={Q}\\([^'\\\"]*\\){Q}.*/\\1/p\"); [ \"$c\" = none ] || [ \"$c\" = directsync ]"),
      chk('디스크 형식과 원본 경로는 그대로다', f'grep -Eq "<driver[^>]*type={Q}qcow2{Q}" {X} && grep -q "/var/lib/libvirt/shared/erp01.qcow2" {X}')])

# 3
b.nt('스토리지까지 옮겨야 하는 VM 찾기',
     f'kvm01 의 VM 을 모두 kvm02 로 옮깁니다. 두 호스트가 함께 쓰는 공유 스토리지는 `{V}/mounts.txt` 에 있는 NFS 하나뿐입니다. `{V}/qemu/` 의 도메인 XML 을 보고, 디스크(device=\'disk\') 중 하나라도 공유 스토리지 밖에 있어 `--copy-storage-all` 없이는 옮길 수 없는 VM 이름을 한 줄에 하나씩 `/tmp/copy.txt` 에 쓰세요.',
     'disk 요소의 device 가 disk 인 것만 보세요. source file 경로가 NFS 마운트 지점 아래인지 확인합니다. 디스크가 둘인 VM 도 있습니다.',
     f"cat {V}/mounts.txt\nfor f in {V}/qemu/*.xml; do tr -d '\\n' < $f | grep -o \"<disk type='file' device='disk'>[^/]*<driver[^>]*>[[:space:]]*<source file='[^']*'\" | grep -o \"file='[^']*'\" | grep -qv \"file='/var/lib/libvirt/shared/\" && basename $f .xml; done > /tmp/copy.txt\ncat /tmp/copy.txt\n\n# 이런 VM 은 virsh migrate --live --copy-storage-all ... 로 디스크까지 복사하며 옮긴다. 디스크 크기만큼 시간이 걸리고, 도착 호스트에 같은 경로의 빈 이미지가 미리 있어야 한다",
     MANY,
     [chk('/tmp/copy.txt 를 썼다', '[ -s /tmp/copy.txt ]'),
      chk('해당 VM 을 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < /tmp/copy.txt | grep . | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')])

b.choice('auto-converge 가 하는 일',
         '라이브 마이그레이션에 `--auto-converge` 를 붙였습니다. 끝나지 않던 마이그레이션이 어떻게 끝나게 될까요?',
         '메모리를 더럽히는 쪽을 늦추는 방법입니다.',
         ['게스트 vCPU 를 점점 느리게 해 메모리를 더럽히는 속도를 낮춘다', '네트워크 대역폭을 자동으로 늘린다', '게스트를 잠깐 멈추고 메모리 전체를 한 번에 보낸다', '도착 호스트에서 먼저 실행하고 필요한 페이지를 나중에 받는다'], 0,
         'auto-converge 는 마이그레이션이 진척이 없으면 게스트 vCPU 를 점점 제한해 더럽히는 속도를 보내는 속도 아래로 낮춥니다. 그동안 게스트가 느려집니다. 도착 쪽에서 먼저 실행하고 페이지를 나중에 받는 것은 post-copy(--postcopy) 입니다.')

b.fill('진행 중인 마이그레이션 보기',
       '라이브 마이그레이션이 얼마나 남았는지, 대역폭과 Dirty rate 가 얼마인지 보려 합니다. 빈칸을 고르세요.',
       '도메인(dom)의 작업(job) 정보입니다.',
       'virsh {0} db01',
       ['domjobinfo', 'dominfo', 'domstats', 'domjobabort'], [0],
       '`virsh domjobinfo` 는 진행 중인 작업(마이그레이션·저장 등)의 처리량, 남은 양, 대역폭, Dirty rate 를 보여 줍니다. `--completed` 를 붙이면 끝난 작업의 결과(실제 정지 시간 등)를 봅니다. `domjobabort` 는 작업을 취소합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/vm/domjobinfo.txt

# Dirty rate × Page size 를 MiB 로 바꾼다
echo $((15360 * 4096 / 1048576))

# Memory bandwidth 가 이 값보다 크면 yes, 작으면 no 다
cat > /tmp/converge.txt <<'EOF'
60
yes
EOF

# 끝나지 않으면 --auto-converge(vCPU 를 늦춰 더럽히는 속도를 낮춤)나 --postcopy 를 쓰거나, virsh migrate-setspeed 로 대역폭을 늘리거나,
# virsh migrate-setmaxdowntime 으로 허용 정지 시간을 늘린다. 쓰기가 많은 배치 작업이 끝난 뒤에 옮기는 것도 방법이다''',
    3: EX + '''# 공유 스토리지가 붙은 위치는 /var/lib/libvirt/shared 다
cat /srv/vm/mounts.txt

# 디스크 종류와 그 아래 파일 경로를 본다. device='cdrom' 은 세지 않는다
grep -h -e '<name>' -e '<disk ' -e 'source file' /srv/vm/qemu/*.xml

# shared 밖의 디스크가 하나라도 있는 VM 을 적는다
cat > /tmp/copy.txt <<'EOF'
batch01
db01
mon01
EOF

# 이런 VM 은 virsh migrate --live --copy-storage-all ... 로 디스크까지 복사하며 옮긴다. 디스크 크기만큼 시간이 걸리고, 도착 호스트에 같은 경로의 빈 이미지가 미리 있어야 한다''',
})

if __name__ == '__main__':
    preview(b)
