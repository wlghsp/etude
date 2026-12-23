import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1387: 가상화 단원 72(qemu-img·장치 설정·virsh 객체 명령) 쉬운 실습 — 퀴즈 460(백킹 체인: commit -b·compare·convert) 바로 뒤, 1036 앞에 둔다
#   (459 의 -U·포맷 추정, 460 의 commit -b 를 손으로 한다). 실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 퀴즈 459·460 에서만 본 것 — 켜진 VM 의 이미지는 쓰기 잠금이 걸려 -U(--force-share) 로만 읽을 수 있다, -f 를 주지 않으면 형식을 추정한다,
#   commit -b 로 체인 중간을 건너뛰어 맨 아래까지 합친다 — 를 진짜 qemu-img 로 한다.
#   1) 켜진 VM 디스크의 가상 크기·백킹 이름을 -U 로 읽기(VM 은 그대로)  2) 지금 켜진 VM 이 열고 있는 이미지(백킹 포함) 가리기
#   3) 잠금 오류가 난 디스크 늘리기: 그 VM 만 끄고 resize  4) 앞머리에 qcow2 머리말이 든 raw 디스크를 -f raw 로 변환
#   5) 외부 스냅샷 두 겹을 commit -b(또는 두 번 commit)로 맨 아래 이미지에 합치고 정의 파일을 고치기
# 겹침 점검(2026-12-22): 가상화 분야 실습 문제 제목 전체(단원 48·72), new_sets·migrations 를 grep —
#   force-share 는 584 의 빈칸 보기(오답)뿐, 'info -U'·'Failed to get'·'write lock'·잠금 실습 없음(583:2 는 같은 이미지를 쓰는 VM 을 XML 사본에서 찾는 것,
#   583:7 은 잠금 오류 객관식). qemu-nbd 는 1279(비트맵 내보내기)뿐. 'commit -b' 없음(1036:6 은 바로 아래 한 칸 commit). '-f raw' 변환은 1047:7 객관식
#   (형식을 밝히는 이유)뿐이고 1047:1 은 형식 가리기, 1132:1 은 XML 의 형식 고치기다. resize 는 1039:4(꺼진 VM)·1108:6(줄이기)이 있어 여기서는 잠금·끄기만 새롭다.
# 샌드박스 linux(etude-linux: qemu-img·qemu-io·qemu-nbd 6.2, libvirt·KVM 없음). 켜진 VM 은 이미지를 쓰기로 연 qemu-nbd 프로세스로 흉내 낸다
#   (/run/vm/이름.pid). 확인한 동작(etude-linux, 2026-12-22): qemu-nbd 가 연 이미지는 -U 없는 info·check·resize 가 'Failed to get shared "write" lock'
#   으로 실패하고 info -U 는 된다. 그 백킹 파일은 info 는 되지만 쓰기(snapshot -c·qemu-io write)는 'Failed to get "write" lock'. resize 는 -U 를 받지 않는다.
#   앞머리에 qcow2 를 담은 raw 는 -f 없이 info 하면 'file format: qcow2' 로 보이고 convert 결과가 안쪽 qcow2 크기가 된다. commit -b 는 중간 이미지를 건너뛰어
#   맨 아래에 합치고 중간 이미지는 내용이 맞지 않게 된다. python3 는 쓰지 않는다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

V = '/srv/vm'
I = f'{V}/images'
PREP = (f"umask 022; pkill -x qemu-nbd; sleep 0.3; rm -rf {V} /run/vm /tmp/*.txt /var/tmp/.lab_*; mkdir -p {I} {V}/domains /run/vm; cd {I}; "
        "R() { od -An -tu2 -N2 /dev/urandom | tr -d ' '; }; "
        "vmon() { qemu-nbd -f qcow2 -t -k /run/vm/$1.sock --fork --pid-file=/run/vm/$1.pid " + I + "/$1.qcow2 2>/dev/null; }\n")
JV = "sed -n 's/.*\"virtual-size\": \\([0-9]*\\).*/\\1/p'"

# 1: 켜진 web01(골든 위 오버레이, 골든보다 크게 만듦). 꺼진 VM 둘
S1 = PREP + r'''set -- ubuntu22 rocky9 debian12; n=$(( $(R) % 3 + 1 )); eval g=golden-\${$n}.qcow2
gs=$(( $(R) % 3 * 10 + 10 )); ws=$(( gs + $(R) % 4 * 5 + 5 ))
qemu-img create -q -f qcow2 $g ${gs}G
qemu-img create -q -f qcow2 -b $g -F qcow2 web01.qcow2 ${ws}G
qemu-io -c "write -P 0x41 0 2M" web01.qcow2 >/dev/null
qemu-img create -q -f qcow2 web02.qcow2 $(( $(R) % 5 * 10 + 20 ))G
qemu-img create -q -f qcow2 -b $g -F qcow2 api01.qcow2
vmon web01
cp /run/vm/web01.pid /var/tmp/.lab_pid
echo "$(( ws * 1073741824 )) $g" > /var/tmp/.lab_ans
'''

# 2: 켜진 VM 셋(두 골든 중 하나 위 오버레이 둘, 백킹 없는 것 하나), 꺼진 VM 둘(그중 하나는 다른 골든 위), 쓰이지 않는 옛 골든
S2 = PREP + r'''set -- web01 web02 web03 api01 api02 db01 db02 mq01 log01 ci01
k=$(( $(R) % 4 )); while [ $k -gt 0 ]; do x=$1; shift; set -- "$@" $x; k=$((k-1)); done
a=$1; b2=$2; c=$3; d=$4; e=$5
set -- ubuntu22 rocky9 debian12 alma9; k=$(( $(R) % 4 )); while [ $k -gt 0 ]; do x=$1; shift; set -- "$@" $x; k=$((k-1)); done
gA=golden-$1.qcow2; gB=golden-$2.qcow2; gC=golden-$3-old.qcow2
for g in $gA $gB $gC; do qemu-img create -q -f qcow2 $g 20G; done
qemu-img create -q -f qcow2 -b $gA -F qcow2 $a.qcow2
qemu-img create -q -f qcow2 -b $gA -F qcow2 $b2.qcow2
qemu-img create -q -f qcow2 $c.qcow2 40G
qemu-img create -q -f qcow2 -b $gB -F qcow2 $d.qcow2
qemu-img create -q -f qcow2 -b $gA -F qcow2 $e.qcow2
if [ $(( $(R) % 2 )) = 1 ]; then x=$b2; b2=$e; e=$x; fi
vmon $a; vmon $b2; vmon $c
cat /run/vm/$a.pid /run/vm/$b2.pid /run/vm/$c.pid > /var/tmp/.lab_pids
printf '%s\n' $a.qcow2 $b2.qcow2 $c.qcow2 $gA | sort > /var/tmp/.lab_ans
'''

# 3: 켜진 app02·db01. app02 디스크를 N GiB 늘려야 한다
S3 = PREP + r'''set -- app02 app03 app05 web04; n=$(( $(R) % 4 + 1 )); eval v=\${$n}
set -- db01 db02 cache01; n=$(( $(R) % 3 + 1 )); eval o=\${$n}
s=$(( $(R) % 3 * 10 + 20 )); add=$(( $(R) % 4 * 5 + 5 )); p=$(( $(R) % 60 + 33 )); off=$(( $(R) % 8 + 4 ))
qemu-img create -q -f qcow2 $v.qcow2 ${s}G
qemu-io -c "write -P $p ${off}M 2M" $v.qcow2 >/dev/null
qemu-img create -q -f qcow2 $o.qcow2 30G
vmon $v; vmon $o
printf '작업 CHG-%s: %s 의 디스크(%s.qcow2)를 %sGiB 늘린다\n- 오늘 점검 시간에 %s 는 꺼도 된다고 서비스 담당자가 허락했다\n- %s 는 같은 호스트에서 돌아가는 다른 서비스다. 끄면 안 된다\n- 게스트 안의 파티션·파일시스템 늘리기는 다음 단계에서 한다\n' $(R) $v $v $add $v $o > ../ticket.txt
echo "$v $o $(( (s + add) * 1073741824 )) $p $off" > /var/tmp/.lab_ans
cp /run/vm/$o.pid /var/tmp/.lab_pid
'''

# 4: 게스트가 디스크 앞머리에 qcow2 파일을 dd 로 써 둔 raw 디스크
S4 = PREP + r'''s=$(( $(R) % 4 * 16 + 48 )); q=$(( $(R) % 3 * 4 + 4 )); off=$(( $(R) % 16 + 24 ))
qemu-img create -q -f qcow2 /tmp/inner.qcow2 ${q}M
qemu-io -c "write -P 0x77 0 1M" /tmp/inner.qcow2 >/dev/null
truncate -s ${s}M legacy01.img
dd if=/tmp/inner.qcow2 of=legacy01.img conv=notrunc status=none
dd if=/dev/urandom of=legacy01.img bs=1M seek=$off count=2 conv=notrunc status=none
rm -f /tmp/inner.qcow2
cat > ../domains/legacy01.xml <<'EOF'
<domain type='kvm'>
  <name>legacy01</name>
  <memory unit='GiB'>2</memory>
  <devices>
    <disk type='file' device='disk'>
      <driver name='qemu' type='raw'/>
      <source file='/srv/vm/images/legacy01.img'/>
      <target dev='vda' bus='virtio'/>
    </disk>
  </devices>
</domain>
EOF
md5sum legacy01.img > /var/tmp/.lab_md5
'''

# 5: app03.qcow2 ← app03-snap1 ← app03-snap2(맨 위). VM 은 꺼져 있다
S5 = PREP + r'''set -- app03 app07 web05 erp01; n=$(( $(R) % 4 + 1 )); eval v=\${$n}
a=$(( $(R) % 8 )); b2=$(( $(R) % 8 + 10 )); c=$(( $(R) % 8 + 20 ))
qemu-img create -q -f qcow2 $v.qcow2 64M
qemu-io -c "write -P 0x11 0 32M" $v.qcow2 >/dev/null
qemu-img create -q -f qcow2 -b $v.qcow2 -F qcow2 $v-snap1.qcow2
qemu-io -c "write -P 0x22 ${a}M 2M" -c "write -P 0x23 ${b2}M 1M" $v-snap1.qcow2 >/dev/null
qemu-img create -q -f qcow2 -b $v-snap1.qcow2 -F qcow2 $v-snap2.qcow2
qemu-io -c "write -P 0x33 $((a+1))M 2M" -c "write -P 0x34 ${c}M 3M" $v-snap2.qcow2 >/dev/null
qemu-img convert -O qcow2 $v-snap2.qcow2 /var/tmp/.lab_ref.qcow2
cat > ../domains/$v.xml <<EOF
<domain type='kvm'>
  <name>$v</name>
  <memory unit='GiB'>4</memory>
  <vcpu>2</vcpu>
  <devices>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='/srv/vm/images/$v-snap2.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
EOF
printf '%s 는 지난 두 번의 작업 전에 외부 스냅샷(오버레이)을 쌓아 두었다: %s.qcow2 <- %s-snap1.qcow2 <- %s-snap2.qcow2(지금 VM 이 쓰는 맨 위)\n작업이 모두 끝나 되돌릴 일이 없다. 모든 변경을 %s.qcow2 하나에 합치고, VM 이 그 파일을 쓰게 한 뒤 스냅샷 파일 둘은 지운다\n' $v $v $v $v $v > ../ticket.txt
echo $v > /var/tmp/.lab_vm
grep -v "<source file=" ../domains/$v.xml | md5sum > /var/tmp/.lab_xml
'''

b = SetBuilder(1387, 'qemu-img 로 켜진 VM 과 꺼진 VM 의 디스크 다루기: 잠긴 이미지 -U 로 읽기, 켜진 VM 이 연 이미지, 끄고 늘리기, 형식을 밝힌 변환, 체인 맨 아래로 합치기',
               '진짜 qemu-img 로 켜진 VM 이 쓰는 디스크와 꺼진 VM 의 디스크를 구별해 다룹니다. 쓰기 잠금이 걸린 이미지를 `-U` 로 읽고, 켜진 VM 이 열고 있는 이미지를 백킹까지 가리고, '
               '잠금 오류가 난 디스크는 그 VM 만 끈 뒤 늘립니다. 앞머리가 qcow2 처럼 보이는 raw 디스크는 형식을 밝혀 변환하고, 외부 스냅샷 두 겹은 `commit -b` 로 맨 아래 이미지에 합칩니다. '
               '샌드박스에는 libvirt 가 없어 켜진 VM 은 이미지를 열어 둔 qemu-nbd 프로세스로 흉내 냅니다.',
               'linux', '가상화', 72, 0, '🧰',
               [{"title": "qemu-img 문서", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "QEMU 이미지 잠금(image locking)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html#disk-image-file-locking"},
                {"title": "qemu-nbd(8)", "url": "https://www.qemu.org/docs/master/tools/qemu-nbd.html"}], 1387)
b.use_case = '켜진 VM 의 디스크를 안전하게 들여다보고, 어떤 이미지를 지금 건드리면 안 되는지 가리고, 형식을 잘못 읽히거나 체인이 쌓인 디스크를 qemu-img 로 정리할 수 있어요.'

INTRO = (f'VM 디스크는 `{I}` 에 있습니다. 이 샌드박스에는 libvirt 가 없어, **켜진 VM 은 그 VM 의 이미지를 쓰기로 열어 둔 `qemu-nbd` 프로세스**로 흉내 냅니다'
         '(`ps -ef | grep qemu-nbd` 로 보이고, PID 는 `/run/vm/VM이름.pid` 에 있습니다). 실제 서버라면 `qemu-system-x86_64` 프로세스입니다. '
         'QEMU 는 이미지를 열 때 파일에 잠금을 걸어, 다른 프로그램이 켜진 VM 의 이미지를 함부로 열지 못하게 합니다.\n\n')

# 1
b.nt('켜진 VM 의 디스크 정보를 끄지 않고 읽기',
     INTRO + 'VM `web01` 이 켜져 있습니다. `web01.qcow2` 의 **가상 크기(바이트)** 와 **백킹 파일 이름**을 `가상크기 백킹이름` 꼴 한 줄로 `/tmp/web01_info.txt` 에 쓰세요'
     '(예: `32212254720 golden-xxx.qcow2`). **web01 은 끄지 마세요.**',
     '`qemu-img info web01.qcow2` 는 잠금 때문에 실패합니다. `qemu-img info -U 파일` 의 `-U`(`--force-share`)는 다른 프로그램이 쓰고 있어도 읽기 전용으로 여는 옵션입니다. '
     '바이트 수는 `virtual size` 줄의 괄호 안이나 `--output=json` 의 `virtual-size` 에 있습니다.',
     f"cd {I}\nps -ef | grep [q]emu-nbd\nqemu-img info web01.qcow2          # Failed to get shared \"write\" lock\nqemu-img info -U web01.qcow2\n"
     f"s=$(qemu-img info -U --output=json web01.qcow2 | {JV})\n"
     "g=$(qemu-img info -U web01.qcow2 | sed -n 's/^backing file: //p')\necho \"$s $g\" > /tmp/web01_info.txt\ncat /tmp/web01_info.txt\n\n"
     "# 오버레이의 가상 크기는 백킹(골든)과 다를 수 있다. 골든의 크기를 적으면 틀린다\n"
     "# -U 로 읽은 값은 VM 이 쓰는 도중이라 어긋날 수 있다(특히 disk size·check 결과). 가상 크기·백킹 이름처럼 잘 안 바뀌는 값을 볼 때 쓴다\n"
     "# 실제 서버에서 libvirt 를 쓴다면 virsh domblkinfo web01 vda 로 VM 에 물어볼 수도 있다",
     S1,
     [chk('적은 가상 크기와 백킹 이름이 맞다',
          'set -- $(cat /var/tmp/.lab_ans); l=$(grep -v "^[[:space:]]*$" /tmp/web01_info.txt 2>/dev/null); [ "$(printf "%s\\n" "$l" | grep -c .)" = 1 ] && '
          '[ "$(echo "$l" | awk \'{print $1}\')" = "$1" ] && [ "$(echo "$l" | awk \'{print $2}\' | sed "s:.*/::")" = "$2" ]'),
      chk('web01 은 켜진 그대로다', 'p=$(cat /var/tmp/.lab_pid); [ -n "$p" ] && kill -0 "$p" 2>/dev/null && tr "\\0" " " < /proc/$p/cmdline | grep -q "web01.qcow2"')])

# 2
b.nt('지금 켜진 VM 이 열고 있는 이미지 가리기',
     INTRO + f'`{I}` 를 정리하려 합니다. 먼저 **지금 켜진 VM 이 열고 있는 이미지 파일**을 모두 찾아, 파일 이름(경로 없이)을 한 줄에 하나씩 정렬해 `/tmp/in_use.txt` 에 쓰세요. '
     'VM 이 직접 쓰는 이미지뿐 아니라 **그 이미지의 백킹 파일**(VM 이 읽으려고 열어 둔 것)도 넣습니다. 꺼진 VM 의 이미지는 넣지 않습니다. 켜진 VM 은 끄지 마세요.',
     '켜진 VM 은 `ps` 로 찾고, 그 VM 의 이미지가 무엇을 백킹으로 쓰는지는 `qemu-img info -U --backing-chain` 으로 봅니다. '
     '백킹 파일은 읽기로만 열려 있어 `-U` 없는 `qemu-img info` 도 되니, 잠금 오류가 나는지로만 가리면 백킹 파일을 빠뜨립니다.',
     f"cd {I}\nps -ef | grep [q]emu-nbd\n"
     "for f in $(ps -eo args | grep '^qemu-nbd' | awk '{print $NF}'); do\n"
     "  qemu-img info -U --backing-chain $f | sed -n 's/^image: //p'\n"
     "done | sed 's:.*/::' | sort -u > /tmp/in_use.txt\ncat /tmp/in_use.txt\n\n"
     "# 다른 방법: ls -l /proc/PID/fd 로 프로세스가 연 파일을 본다(백킹 파일도 보인다)\n"
     "# 백킹 파일(골든 이미지)은 읽기 잠금만 걸려 있어 info 는 되지만 snapshot -c·commit 같은 쓰기는 'Failed to get \"write\" lock' 으로 막힌다\n"
     "# 꺼진 VM 이 쓰는 골든 이미지도 지우면 안 된다. 다만 그건 '지금 열려 있는가' 가 아니라 정의 파일·백킹 체인을 보고 따로 가린다",
     S2,
     [chk('켜진 VM 이 연 이미지 목록이 맞다',
          '[ -s /tmp/in_use.txt ] && [ "$(grep -v "^[[:space:]]*$" /tmp/in_use.txt | sed "s/[[:space:]]*$//; s:.*/::" | sort)" = "$(cat /var/tmp/.lab_ans)" ]'),
      chk('켜진 VM 은 그대로다', 'for p in $(cat /var/tmp/.lab_pids); do kill -0 $p 2>/dev/null || exit 1; done; [ "$(wc -l < /var/tmp/.lab_pids)" = 3 ]')])

# 3
b.nt('잠금 오류가 난 디스크를 그 VM 만 끄고 늘리기',
     INTRO + f'`{V}/ticket.txt` 의 작업을 하세요. 이 VM 은 켜져 있어 `qemu-img resize` 가 잠금 오류로 실패합니다. 허락받은 **그 VM 만 끈 뒤** 디스크의 가상 크기를 늘리세요. '
     '다른 VM 은 끄면 안 되고, 디스크의 데이터는 그대로여야 합니다. VM 을 끄는 것은 이 실습에서 `kill $(cat /run/vm/VM이름.pid)` 입니다(실제 서버라면 `virsh shutdown VM이름`). '
     '게스트 안의 파일시스템 늘리기는 하지 않고, 늘린 뒤 VM 을 **다시 켜지 않습니다**(채점에서 꺼진 채인지 봅니다).',
     '`qemu-img resize 이미지 +NG` 는 지금 크기에 N GiB 를 더합니다. 잠금은 VM 프로세스가 끝나야 풀리니, 끈 뒤 `qemu-img info`(`-U` 없이)가 되는지 먼저 확인해 보세요. '
     '`pkill qemu-nbd` 처럼 모두 끄면 다른 서비스까지 멈춥니다.',
     f"cat {V}/ticket.txt\ncd {I}\nv=$(sed -n 's/.*: \\([^ ]*\\) 의 디스크.*/\\1/p' {V}/ticket.txt); n=$(sed -n 's/.*를 \\([0-9]*\\)GiB 늘린다.*/\\1/p' {V}/ticket.txt)\n"
     "qemu-img resize $v.qcow2 +${n}G      # Failed to get \"write\" lock\n"
     "kill $(cat /run/vm/$v.pid); sleep 1\nqemu-img info $v.qcow2 | grep 'virtual size'   # 이제 잠금 없이 열린다\n"
     "qemu-img resize $v.qcow2 +${n}G\nqemu-img info $v.qcow2 | grep 'virtual size'\nps -ef | grep [q]emu-nbd    # 다른 VM 은 그대로\n\n"
     "# resize 는 -U 를 받지 않는다. 쓰기는 다른 프로그램과 나눠 할 수 없기 때문이다\n"
     "# 켠 채로 늘리려면 libvirt 의 virsh blockresize VM vda 크기 처럼 VM(QEMU) 에게 시킨다. qemu-img 로 켜진 VM 의 이미지를 고치면 깨질 수 있다\n"
     "# 늘린 뒤에는 게스트 안에서 파티션·파일시스템을 늘려야 새 공간을 쓴다",
     S3,
     [chk('대상 VM 의 디스크가 요청만큼 늘었고 데이터가 그대로다',
          f'set -- $(cat /var/tmp/.lab_ans); f={I}/$1.qcow2; [ "$(qemu-img info -U --output=json $f 2>/dev/null | {JV})" = "$3" ] && '
          'qemu-io -r -U -f qcow2 -c "read -P $4 ${5}M 2M" $f 2>&1 | grep -q "^read 2097152/2097152" && ! qemu-io -r -U -f qcow2 -c "read -P $4 ${5}M 2M" $f 2>&1 | grep -q "verification failed"'),
      chk('대상 VM 은 꺼져 있다', f'set -- $(cat /var/tmp/.lab_ans); qemu-img info {I}/$1.qcow2 >/dev/null 2>&1'),
      chk('다른 VM 은 켜진 그대로다', f'p=$(cat /var/tmp/.lab_pid); set -- $(cat /var/tmp/.lab_ans); [ -n "$p" ] && kill -0 "$p" 2>/dev/null && tr "\\0" " " < /proc/$p/cmdline | grep -q "$2.qcow2"')])

# 4
b.nt('raw 디스크를 형식을 밝혀 qcow2 로 바꾸기',
     INTRO + f'꺼진 VM `legacy01` 의 디스크 `{I}/legacy01.img` 를 qcow2 로 바꿔 `{I}/legacy01.qcow2` 를 만드세요. 정의 파일 `{V}/domains/legacy01.xml` 을 보면 이 디스크는 raw 입니다. '
     '그런데 게스트 안에서 누군가 디스크 맨 앞에 다른 qcow2 파일을 `dd` 로 써 두어, 형식을 알아서 짐작하게 두면 엉뚱하게 읽힙니다. '
     '**게스트가 보던 디스크 전체가 그대로** 들어간 qcow2 를 만드세요. 원본 `legacy01.img` 는 바꾸지 마세요.',
     '`qemu-img info legacy01.img` 의 file format 과 크기를 `ls -l` 과 견줘 보세요. qemu-img 는 `-f` 가 없으면 내용으로 형식을 짐작합니다. '
     '`convert` 에서 입력 형식은 `-f`, 출력 형식은 `-O` 입니다. 결과는 `qemu-img compare -f 형식 -F 형식 원본 결과` 로 확인합니다.',
     f"cd {I}\ngrep \"driver\" {V}/domains/legacy01.xml\nls -l legacy01.img\nqemu-img info legacy01.img | head -3    # qcow2 로 짐작하고 크기도 작다\n"
     "qemu-img convert -f raw -O qcow2 legacy01.img legacy01.qcow2\nqemu-img info legacy01.qcow2 | head -3\n"
     "qemu-img compare -f raw -F qcow2 legacy01.img legacy01.qcow2\n\n"
     "# -f 없이 convert 하면 안쪽 qcow2(몇 MiB)만 옮겨진다. 게스트 디스크의 나머지가 사라진다\n"
     "# 앞머리에 백킹 파일 이름이 든 qcow2 머리말을 써 두면 호스트의 다른 파일을 읽게 만들 수도 있다. 그래서 raw 디스크는 늘 형식을 밝혀 연다(libvirt 는 XML 의 driver type 을 쓴다)",
     S4,
     [chk('legacy01.qcow2 가 qcow2 이고 게스트가 보던 디스크와 내용이 같다',
          f'cd {I} && qemu-img info legacy01.qcow2 2>/dev/null | grep -q "^file format: qcow2" && ! qemu-img info --output=json legacy01.qcow2 | grep -q backing-filename && '
          'qemu-img compare -q -f raw -F qcow2 legacy01.img legacy01.qcow2'),
      chk('원본 legacy01.img 는 그대로다', f'cd {I} && md5sum -c --quiet /var/tmp/.lab_md5 >/dev/null 2>&1')])

# 5
b.nt('외부 스냅샷 두 겹을 맨 아래 이미지에 합치기',
     INTRO + f'`{V}/ticket.txt` 를 읽으세요. 이 VM 은 꺼져 있습니다. 체인 맨 위가 보는 내용(지금 VM 이 보는 디스크)을 **맨 아래 이미지 하나에 모두 합치고**, '
     f'정의 파일 `{V}/domains/VM이름.xml` 의 `<source file=…>` 을 그 이미지로 바꾼 뒤, 스냅샷 파일 둘을 지우세요. 정의 파일의 다른 줄은 그대로 둡니다.',
     '`qemu-img commit 오버레이` 는 바로 아래 한 칸에만 합칩니다. `-b 이미지` 를 주면 그 이미지까지 내려가 합칩니다(사이의 이미지는 쓸 수 없게 됩니다). '
     '체인은 `qemu-img info --backing-chain` 으로, 결과는 합치기 전 `convert` 로 떠 둔 사본과 `qemu-img compare` 로 확인할 수 있습니다.',
     f"cat {V}/ticket.txt\ncd {I}\nv=$(sed -n '1s/ 는 .*//p' {V}/ticket.txt)\n"
     "qemu-img info --backing-chain $v-snap2.qcow2 | grep -E '^image|^backing file:'\n"
     "qemu-img convert -O qcow2 $v-snap2.qcow2 /tmp/before.qcow2     # 비교용 사본\n"
     "qemu-img commit -b $v.qcow2 $v-snap2.qcow2\nqemu-img compare $v.qcow2 /tmp/before.qcow2\n"
     f"sed -i \"s#<source file='{I}/$v-snap2.qcow2'/>#<source file='{I}/$v.qcow2'/>#\" {V}/domains/$v.xml\n"
     f"grep source {V}/domains/$v.xml\nrm $v-snap1.qcow2 $v-snap2.qcow2 /tmp/before.qcow2\n\n"
     "# 두 번 나눠 해도 된다: commit snap2(→ snap1 에 합침), 그다음 commit snap1(→ 맨 아래에 합침)\n"
     "# commit -b 뒤 snap1 은 맨 아래가 바뀌어 내용이 맞지 않는 파일이 된다. 그래서 바로 지운다\n"
     "# 정의 파일을 고치지 않으면 VM 은 지운 snap2 를 찾다가 시작하지 못한다. 실제 서버라면 virsh edit VM이름 으로 고친다",
     S5,
     [chk('맨 아래 이미지에 맨 위가 보던 내용이 모두 합쳐졌다',
          f'v=$(cat /var/tmp/.lab_vm); f={I}/$v.qcow2; qemu-img info $f 2>/dev/null | grep -q "^file format: qcow2" && ! qemu-img info --output=json $f | grep -q backing-filename && qemu-img compare -q $f /var/tmp/.lab_ref.qcow2'),
      chk('정의 파일이 맨 아래 이미지를 가리키고 다른 줄은 그대로다',
          f'v=$(cat /var/tmp/.lab_vm); x={V}/domains/$v.xml; [ "$(grep -c "<source file=" $x)" = 1 ] && grep -q "<source file=[\'\\"]{I}/$v.qcow2[\'\\"][[:space:]]*/>" $x && '
          '[ "$(grep -v "<source file=" $x | md5sum)" = "$(cat /var/tmp/.lab_xml)" ]'),
      chk('스냅샷 파일 둘을 지웠다', f'v=$(cat /var/tmp/.lab_vm); [ ! -e {I}/$v-snap1.qcow2 ] && [ ! -e {I}/$v-snap2.qcow2 ]')])

b.choice('켜진 VM 의 디스크를 -U 로 복사하면',
         '켜진 DB VM 의 디스크를 `qemu-img convert -U -O qcow2 db01.qcow2 /backup/db01.qcow2` 로 복사해 백업으로 두려 합니다. 이 백업에 대해 맞는 것은 무엇일까요?',
         '-U 는 잠금을 비켜 갈 뿐 VM 의 쓰기를 멈추지는 않습니다.',
         ['복사하는 동안 VM 이 계속 써서 내용이 어긋날 수 있다',
          '-U 가 VM 의 쓰기를 잠시 멈춰 그 순간 그대로 복사된다',
          '읽기 전용이라 복사본도 백킹을 원본으로 갖는다',
          '쓰기 잠금이 걸린 이미지는 -U 로도 열리지 않는다'], 0,
         '`-U`(--force-share)는 다른 프로그램이 쓰는 이미지를 읽기 전용으로 열게 해 줄 뿐, VM 의 쓰기를 멈추거나 시점을 맞추지 않습니다. 복사하는 사이에 바뀐 블록이 섞여 일관되지 않은 백업이 될 수 있습니다. '
         '켜진 VM 은 VM 을 잠시 끄거나, libvirt 의 외부 스냅샷·backup 처럼 VM(QEMU) 이 시점을 맞춰 주는 방법으로 백업합니다.')

b.fill('체인 맨 아래까지 한 번에 합치기',
       '`app.qcow2 ← snap1.qcow2 ← snap2.qcow2` 체인에서 snap2 가 보는 내용을 중간 snap1 을 건너뛰어 app.qcow2 까지 한 번에 합치는 명령입니다. 빈칸을 고르세요.',
       'commit 이 기본으로는 바로 아래 한 칸에만 합친다는 점을 떠올려 보세요.',
       'qemu-img commit {0} app.qcow2 snap2.qcow2',
       ['-b', '-d', '-F', '-U'], [0],
       '`commit -b 이미지` 는 합칠 곳(BASE)을 정합니다. snap1 을 건너뛰어 app.qcow2 에 합치며, 사이의 snap1 은 내용이 맞지 않게 되므로 `-b` 는 `-d`(합친 뒤 비우지 않기)를 함께 뜻합니다. '
       '`-F` 는 백킹 형식, `-U` 는 잠금을 나눠 여는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm/images

# 켜진 VM 이라 -U 를 붙여 읽는다. virtual size 의 괄호 안 숫자와 backing file 을 본다
qemu-img info -U web01.qcow2

echo '26843545600 golden-rocky9.qcow2' > /tmp/web01_info.txt

# 오버레이의 가상 크기는 백킹(골든)과 다를 수 있다. 골든의 크기를 적으면 틀린다
# -U 로 읽은 값은 VM 이 쓰는 도중이라 어긋날 수 있다(특히 disk size·check 결과). 가상 크기·백킹 이름처럼 잘 안 바뀌는 값을 볼 때 쓴다
# 실제 서버에서 libvirt 를 쓴다면 virsh domblkinfo web01 vda 로 VM 에 물어볼 수도 있다''',
    2: EX + '''# 켜진 VM 마다 줄 맨 끝의 이미지를 본다
ps -ef | grep qemu-nbd

# 그 이미지와 아래에 깔린 백킹 파일을 끝까지 본다
qemu-img info -U --backing-chain /srv/vm/images/web01.qcow2 | grep ^image
qemu-img info -U --backing-chain /srv/vm/images/api02.qcow2 | grep ^image
qemu-img info -U --backing-chain /srv/vm/images/web03.qcow2 | grep ^image

# 나온 파일 이름을 겹치지 않게 정렬해 적는다
cat > /tmp/in_use.txt <<'EOF'
api02.qcow2
golden-rocky9.qcow2
web01.qcow2
web03.qcow2
EOF

# 다른 방법: ls -l /proc/PID/fd 로 프로세스가 연 파일을 본다(백킹 파일도 보인다)
# 백킹 파일(골든 이미지)은 읽기 잠금만 걸려 있어 info 는 되지만 snapshot -c·commit 같은 쓰기는 'Failed to get "write" lock' 으로 막힌다
# 꺼진 VM 이 쓰는 골든 이미지도 지우면 안 된다. 다만 그건 '지금 열려 있는가' 가 아니라 정의 파일·백킹 체인을 보고 따로 가린다''',
    3: EX + '''cat /srv/vm/ticket.txt
cd /srv/vm/images

# 이 VM 만 끈다. 끝날 때까지 잠깐 기다린다
kill $(cat /run/vm/app05.pid)
sleep 1

# -U 없이 열리면 잠금이 풀린 것이다
qemu-img info app05.qcow2
qemu-img resize app05.qcow2 +10G
qemu-img info app05.qcow2 | grep 'virtual size'

# 다른 VM 은 그대로 돌고 있다
ps -ef | grep qemu-nbd

# resize 는 -U 를 받지 않는다. 쓰기는 다른 프로그램과 나눠 할 수 없기 때문이다
# 켠 채로 늘리려면 libvirt 의 virsh blockresize VM vda 크기 처럼 VM(QEMU) 에게 시킨다. qemu-img 로 켜진 VM 의 이미지를 고치면 깨질 수 있다
# 늘린 뒤에는 게스트 안에서 파티션·파일시스템을 늘려야 새 공간을 쓴다''',
    5: EX + '''cat /srv/vm/ticket.txt
cd /srv/vm/images
qemu-img info --backing-chain app07-snap2.qcow2 | grep -e '^image' -e '^backing file:'

# 합친 뒤 견줄 사본을 떠 둔다
qemu-img convert -O qcow2 app07-snap2.qcow2 /tmp/before.qcow2

# 맨 위에서 맨 아래까지 한 번에 합치고, 내용이 같은지 본다
qemu-img commit -b app07.qcow2 app07-snap2.qcow2
qemu-img compare app07.qcow2 /tmp/before.qcow2

# 정의가 맨 아래 이미지를 쓰게 고치고 스냅샷 파일을 지운다
sed -i 's/app07-snap2.qcow2/app07.qcow2/' /srv/vm/domains/app07.xml
grep 'source file' /srv/vm/domains/app07.xml
rm app07-snap1.qcow2 app07-snap2.qcow2 /tmp/before.qcow2

# 두 번 나눠 해도 된다: commit snap2(→ snap1 에 합침), 그다음 commit snap1(→ 맨 아래에 합침)
# commit -b 뒤 snap1 은 맨 아래가 바뀌어 내용이 맞지 않는 파일이 된다. 그래서 바로 지운다
# 정의 파일을 고치지 않으면 VM 은 지운 snap2 를 찾다가 시작하지 못한다. 실제 서버라면 virsh edit VM이름 으로 고친다''',
})

if __name__ == '__main__':
    preview(b)
