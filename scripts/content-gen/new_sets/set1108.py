import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1108: 가상화 단원 48(가상화 기초) 실습 — 1018 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 48 은 실습 19%.
# 진짜 도구: etude-linux 의 qemu-utils(qemu-img·qemu-io, 4c4de0d, 다음 배포부터 운영 이미지에 반영). KVM·libvirt 는 없다.
# 비교한 세트(qemu-img 를 쓰는 실습 전부): 1021(sparse), 1032(고아 이미지), 1033(백킹 체인·오버레이·스냅샷 되돌리기·rebase·펴기·commit),
#   1036(씬 합계·raw→qcow2·measure·resize 늘리기·check·repair), 1039(골든 이미지 정리), 1046·1047(형식 보기·백킹 체인·vmdk/vdi 변환·amend·OVA).
#   겹치지 않게: qemu-img compare 로 복사본 검증, qemu-img map 으로 오버레이가 가진 영역, qemu-io 로 쓰고 읽어 COW 확인,
#   증분 백업용 비트맵(bitmap --add/--remove), LUKS 암호화 qcow2, --shrink 로 가상 디스크 줄이기만 다룬다.
# 샌드박스 linux(root). 이미지는 작게(수십 MiB, 줄이기만 2GiB sparse). 정답은 /var/tmp/.lab_* 에 남긴다(위협 모델 안).
# 2026-12-07 확인: qemu-img convert -B 로 만든 결과가 기대보다 커서(이 버전) 오버레이로 다시 줄이는 실습은 뺐다.

V = "/srv/vm"
PREP = f"rm -rf {V} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {V}; cd {V}\n"
RND = "$(od -An -tu2 -N2 /dev/urandom | tr -d ' ')"

# 1: 원본과 형식이 다른 복사본 넷. 하나는 내용이 다르다
S1 = PREP + r'''qemu-img create -q -f qcow2 web01.qcow2 64M
qemu-io -c "write -P 0x31 0 6M" -c "write -P 0x32 20M 2M" web01.qcow2 >/dev/null
mkdir -p copies
qemu-img convert -O raw web01.qcow2 copies/web01-a.img
qemu-img convert -O qcow2 -c web01.qcow2 copies/web01-b.qcow2
qemu-img convert -O vmdk web01.qcow2 copies/web01-c.vmdk
cp web01.qcow2 copies/web01-d.qcow2
set -- copies/web01-a.img copies/web01-b.qcow2 copies/web01-c.vmdk copies/web01-d.qcow2
k=$(( ''' + RND + r''' % 4 + 1 )); eval bad=\${$k}
off=$(( ''' + RND + r''' % 6 ))
case $bad in *.img) f=raw;; *.vmdk) f=vmdk;; *) f=qcow2;; esac
qemu-io -f $f -c "write -P 0x99 ${off}M 4k" $bad >/dev/null
basename $bad > /var/tmp/.lab_bad
'''
# 2: 골든 이미지 위의 오버레이. VM 이 몇 군데에 썼다
S2 = PREP + r'''qemu-img create -q -f qcow2 golden.qcow2 128M
qemu-io -c "write -P 0x10 0 16M" golden.qcow2 >/dev/null
qemu-img create -q -f qcow2 -b golden.qcow2 -F qcow2 vm7.qcow2
a=$(( ''' + RND + r''' % 3 + 1 )); b=$(( ''' + RND + r''' % 4 + 2 )); c=$(( ''' + RND + r''' % 2 + 1 ))
qemu-io -c "write -P 0x21 4M ${a}M" -c "write -P 0x22 40M ${b}M" -c "write -P 0x23 100M ${c}M" vm7.qcow2 >/dev/null
echo $((a+b+c)) > /var/tmp/.lab_own
'''
# 3: 베이스와 오버레이
S3 = PREP + r'''qemu-img create -q -f qcow2 base.qcow2 64M
qemu-io -c "write -P 0x10 0 32M" base.qcow2 >/dev/null
qemu-img create -q -f qcow2 -b base.qcow2 -F qcow2 vm1.qcow2
off=$(( ''' + RND + r''' % 24 + 4 ))
echo "$off" > want-offset-mib.txt; echo "$off" > /var/tmp/.lab_off
md5sum < base.qcow2 > /var/tmp/.lab_base
'''
# 4: 지난달 백업용 비트맵이 남은 디스크
S4 = PREP + r'''qemu-img create -q -f qcow2 db01.qcow2 64M
qemu-io -c "write -P 0x41 0 4M" db01.qcow2 >/dev/null
qemu-img bitmap --add db01.qcow2 inc-2026-11
qemu-io -c "write -P 0x42 8M 1M" db01.qcow2 >/dev/null
'''
# 5: 키 파일만 있다
S5 = PREP + r'''head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n' > disk.key
chmod 600 disk.key
'''
# 6: 2GiB 로 잘못 만든 디스크. 게스트는 앞 700MiB 만 쓴다
S6 = PREP + r'''qemu-img create -q -f qcow2 app01.qcow2 2G
o1=$(( ''' + RND + r''' % 600 + 50 ))
qemu-io -c "write -P 0x61 0 2M" -c "write -P 0x62 ${o1}M 1M" app01.qcow2 >/dev/null
printf 'app01 디스크 메모\n- 게스트 파티션은 디스크 앞 700MiB 안에 모두 있다(그 뒤는 쓰지 않는다)\n- 가상 크기를 1GiB 로 줄인다\n' > note.txt
echo "$o1" > /var/tmp/.lab_o1
'''

b = SetBuilder(1108, 'qemu-img·qemu-io 손연습: 복사본 검증, 오버레이가 가진 영역, 쓰기는 오버레이로, 증분 백업 비트맵, LUKS 암호화 디스크, 디스크 줄이기',
               'KVM 없이도 가상 디스크 이미지는 직접 다룰 수 있습니다. qemu-img compare 로 형식이 다른 복사본을 검증하고, qemu-img map 으로 오버레이가 직접 가진 영역을 보고, '
               'qemu-io 로 써서 쓰기가 오버레이에만 가는 것을 확인하고, 증분 백업용 비트맵을 관리하고, LUKS 로 암호화한 qcow2 를 만들고, --shrink 로 가상 디스크를 줄입니다.',
               'linux', '가상화', 48, 0, '💽',
               [{"title": "qemu-img", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "QEMU disk image formats (qcow2 encryption)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html"},
                {"title": "Dirty bitmaps and incremental backup", "url": "https://www.qemu.org/docs/master/interop/bitmaps.html"}], 1108)
b.use_case = 'VM 디스크를 옮기거나 백업할 때 내용이 같은지 확인하고, 오버레이·비트맵·암호화·크기 변경을 안전하게 처리할 수 있어요.'

b.nt('형식이 다른 복사본 중 내용이 다른 것 찾기',
     f'`{V}/web01.qcow2` 를 옮기려고 `{V}/copies/` 에 raw·압축 qcow2·vmdk·qcow2 로 복사본 넷을 만들었는데, 그중 하나가 옮기는 동안 손상됐습니다. 파일 크기나 md5 는 형식이 달라 비교할 수 없습니다. **게스트가 보는 내용**이 원본과 다른 복사본의 파일 이름(예: `web01-a.img`)을 `/tmp/bad.txt` 에 쓰세요.',
     '`qemu-img compare 원본 복사본` 은 형식이 달라도 게스트가 보는 내용을 비교합니다. 같으면 `Images are identical.`, 다르면 처음 다른 위치를 알려 줍니다(종료 코드 0/1).',
     f"cd {V}\nfor c in copies/*; do echo \"== $c\"; qemu-img compare web01.qcow2 $c; done\n"
     f"for c in copies/*; do qemu-img compare -q web01.qcow2 $c || basename $c; done > /tmp/bad.txt\ncat /tmp/bad.txt\n\n"
     "# 형식이 다르면 파일 바이트가 달라 md5 비교가 의미 없다. 옮긴 뒤에는 compare 로 내용을 확인한다\n"
     "# 크기만 다르고 늘어난 부분이 0 이면 같다고 본다(-s 를 주면 크기까지 따진다)",
     S1,
     [chk('손상된 복사본을 맞게 적었다', '[ -s /var/tmp/.lab_bad ] && [ "$(grep . /tmp/bad.txt 2>/dev/null | tr -d " \\t")" = "$(cat /var/tmp/.lab_bad)" ]')])

b.nt('오버레이가 직접 가진 데이터 크기 읽기',
     f'`{V}/vm7.qcow2` 는 `golden.qcow2` 위의 오버레이입니다. VM 이 돌면서 몇 군데에 썼습니다. 오버레이가 **직접 가진**(골든 이미지가 아니라 vm7.qcow2 에 들어 있는) 데이터가 모두 몇 MiB 인지 정수로 `/tmp/own.txt` 에 쓰세요. 파일 크기(`ls`)에는 qcow2 메타데이터가 섞여 정확하지 않습니다.',
     '`qemu-img map 이미지` 는 게스트 주소 범위마다 데이터가 어느 파일에 있는지 보여 줍니다. File 칸이 vm7.qcow2 인 줄의 Length(16진수 바이트)를 더하세요. `--output=json` 에서는 `"depth": 0` 이 이 파일 자신입니다.',
     f"cd {V}\nqemu-img map vm7.qcow2\n"
     "qemu-img map --output=json vm7.qcow2 | grep '\"depth\": 0' | grep '\"data\": true' | sed 's/.*\"length\": \\([0-9]*\\).*/\\1/' | awk '{s+=$1} END {print s/1048576}' > /tmp/own.txt\ncat /tmp/own.txt\n\n"
     "# 오버레이가 작을수록 골든 이미지를 많이 공유한다. 오버레이가 커지면 qemu-img commit 이나 새 골든 이미지를 생각한다\n"
     "# map 은 백킹 체인 전체를 따라가며 각 범위가 몇 단계 아래(depth)에서 오는지 알려 준다",
     S2,
     [chk('오버레이가 가진 크기를 맞게 적었다', '[ -s /var/tmp/.lab_own ] && [ "$(grep . /tmp/own.txt 2>/dev/null | tr -d " \\t")" = "$(cat /var/tmp/.lab_own)" ]')])

b.nt('쓰기가 오버레이로만 가는지 직접 확인하기',
     f'`{V}/vm1.qcow2` 는 `base.qcow2` 위의 오버레이입니다. qemu-io 로 vm1.qcow2 에 **바이트 값 0x7e 를 1MiB** 쓰세요. 쓰는 위치는 `{V}/want-offset-mib.txt` 에 적힌 MiB 입니다. 쓴 뒤 vm1.qcow2 에서는 그 자리가 0x7e 로 읽히고, base.qcow2 는 한 바이트도 바뀌지 않아야 합니다.',
     '`qemu-io -c "write -P 0x7e 오프셋M 1M" 이미지` 로 패턴을 쓰고, `-c "read -P 0x7e 오프셋M 1M"` 으로 그 패턴인지 확인합니다. 쓰기 전후로 `md5sum base.qcow2` 를 비교해 보세요.',
     f"cd {V}\nmd5sum base.qcow2\noff=$(cat want-offset-mib.txt)\nqemu-io -c \"write -P 0x7e ${{off}}M 1M\" vm1.qcow2\n"
     "qemu-io -c \"read -P 0x7e ${off}M 1M\" vm1.qcow2\nqemu-io -c \"read -P 0x7e ${off}M 1M\" base.qcow2    # Pattern verification failed\nmd5sum base.qcow2\n\n"
     "# 오버레이(copy-on-write)는 쓰기를 자기 파일에만 담고, 안 바뀐 곳은 백킹 파일에서 읽는다. 그래서 골든 이미지 하나를 여러 VM 이 함께 쓴다\n"
     "# 백킹 파일을 직접 고치면 그 위의 모든 오버레이가 깨진다. 백킹 파일은 읽기 전용으로 둔다",
     S3,
     [chk('vm1.qcow2 의 그 자리가 0x7e 로 읽힌다',
          f'off=$(cat /var/tmp/.lab_off); qemu-io -c "read -P 0x7e ${{off}}M 1M" {V}/vm1.qcow2 2>&1 | grep -q "^read 1048576/1048576" && ! qemu-io -c "read -P 0x7e ${{off}}M 1M" {V}/vm1.qcow2 2>&1 | grep -q "Pattern verification failed"'),
      chk('base.qcow2 는 그대로이고 vm1 은 여전히 그 위의 오버레이다',
          f'[ "$(md5sum < {V}/base.qcow2)" = "$(cat /var/tmp/.lab_base)" ] && qemu-img info {V}/vm1.qcow2 2>/dev/null | grep -q "^backing file: base.qcow2"')])

b.nt('증분 백업용 비트맵 바꿔 달기',
     f'`{V}/db01.qcow2` 에는 지난달 증분 백업 체인용 비트맵 `inc-2026-11` 이 남아 있습니다. 오늘 전체 백업을 새로 받았으니 옛 비트맵은 지우고, 오늘부터 바뀌는 블록을 기록할 비트맵 `inc-2026-12-07` 을 새로 다세요. 디스크에는 이 비트맵 하나만 남아야 합니다.',
     '`qemu-img bitmap --remove 이미지 이름`, `qemu-img bitmap --add 이미지 이름`. 목록은 `qemu-img info 이미지` 의 bitmaps 항목에 나옵니다.',
     f"cd {V}\nqemu-img info db01.qcow2\nqemu-img bitmap --remove db01.qcow2 inc-2026-11\nqemu-img bitmap --add db01.qcow2 inc-2026-12-07\nqemu-img info db01.qcow2 | sed -n '/bitmaps/,/refcount/p'\n\n"
     "# 비트맵(dirty bitmap)은 마지막 백업 뒤 바뀐 블록을 표시한다. 다음 증분 백업은 표시된 블록만 읽는다(libvirt backup-begin 이 쓰는 방식)\n"
     "# 쓸모없는 비트맵을 남겨 두면 쓰기마다 갱신 비용이 들고, 크기가 큰 디스크는 메타데이터도 커진다",
     S4,
     [chk('비트맵이 inc-2026-12-07 하나뿐이다',
          f'[ "$(qemu-img info --output=json {V}/db01.qcow2 2>/dev/null | grep "\\"name\\":" | sed "s/.*\\"name\\": *\\"\\([^\\"]*\\)\\".*/\\1/" | tr "\\n" " ")" = "inc-2026-12-07 " ]'),
      chk('디스크 내용은 그대로다', f'qemu-io -c "read -P 0x41 0 4M" -c "read -P 0x42 8M 1M" {V}/db01.qcow2 2>&1 | grep -c "^read" | grep -qx 2 && ! qemu-io -c "read -P 0x41 0 4M" -c "read -P 0x42 8M 1M" {V}/db01.qcow2 2>&1 | grep -q "verification failed"')])

b.nt('LUKS 로 암호화한 qcow2 디스크 만들기',
     f'고객 데이터를 담을 VM 디스크를 암호화해 두려 합니다. `{V}/disk.key` 파일의 내용을 비밀번호로 쓰는 **LUKS 암호화 qcow2** 디스크 `{V}/secure.qcow2`(가상 크기 1GiB)를 만드세요. 키 없이는 열리지 않고, 키 파일로는 열려야 합니다.',
     '비밀번호는 `--object secret,id=sec0,file=키파일` 로 넘기고, `-o encrypt.format=luks,encrypt.key-secret=sec0` 로 암호화합니다. 열 때도 같은 `--object` 와 `--image-opts driver=qcow2,file.filename=파일,encrypt.key-secret=sec0` 을 씁니다.',
     f"cd {V}\nqemu-img create -f qcow2 --object secret,id=sec0,file=disk.key -o encrypt.format=luks,encrypt.key-secret=sec0 secure.qcow2 1G\n"
     "qemu-img info secure.qcow2 | grep -A3 encrypted\n"
     "qemu-img info --object secret,id=sec0,file=disk.key --image-opts driver=qcow2,file.filename=secure.qcow2,encrypt.key-secret=sec0\n\n"
     "# 비밀번호를 명령줄(data=...)에 쓰면 ps·셸 기록에 남는다. 파일로 넘기고 파일 권한을 600 으로 둔다\n"
     "# libvirt 에서는 같은 비밀번호를 virsh secret 으로 등록하고 도메인 XML 의 <encryption format='luks'> 가 가리키게 한다",
     S5,
     [chk('LUKS 로 암호화된 qcow2 다',
          f'qemu-img info {V}/secure.qcow2 2>/dev/null | grep -q "^file format: qcow2" && qemu-img info {V}/secure.qcow2 2>/dev/null | grep -q "^encrypted: yes" && qemu-img info --output=json {V}/secure.qcow2 2>/dev/null | grep -q "\\"format\\": \\"luks\\""'),
      chk('disk.key 로 열리고 가상 크기가 1GiB 다',
          f'qemu-img info --object secret,id=k,file={V}/disk.key --image-opts driver=qcow2,file.filename={V}/secure.qcow2,encrypt.key-secret=k 2>/dev/null | grep -q "^virtual size: 1 GiB"'),
      chk('다른 키로는 열리지 않는다',
          f'printf wrong > /tmp/.wk; ! qemu-io --object secret,id=k,file=/tmp/.wk --image-opts driver=qcow2,file.filename={V}/secure.qcow2,encrypt.key-secret=k -c "read 0 4k" >/dev/null 2>&1')])

b.nt('너무 크게 만든 가상 디스크 줄이기',
     f'`{V}/app01.qcow2` 를 2GiB 로 잘못 만들었습니다. 메모(`{V}/note.txt`)대로 게스트는 앞 700MiB 만 씁니다. 가상 크기를 **1GiB** 로 줄이세요. 앞부분의 데이터는 그대로여야 합니다.',
     '`qemu-img resize 이미지 1G` 는 줄이는 경우 거부합니다. 뒤쪽 데이터가 사라지는 위험을 알고 한다는 뜻으로 `--shrink` 를 붙여야 합니다.',
     f"cd {V}\ncat note.txt\nqemu-img info app01.qcow2 | grep 'virtual size'\nqemu-img resize app01.qcow2 1G    # 거부된다\nqemu-img resize --shrink app01.qcow2 1G\nqemu-img info app01.qcow2 | grep 'virtual size'\n\n"
     "# 줄이기 전에 게스트 안에서 파일시스템·파티션을 먼저 줄여야 한다. 끝을 넘는 데이터는 지워진다\n"
     "# XFS 는 줄일 수 없어 이 방법을 못 쓴다. 새 디스크를 만들어 옮긴다",
     S6,
     [chk('가상 크기가 1GiB 다', f'qemu-img info {V}/app01.qcow2 2>/dev/null | grep -q "^virtual size: 1 GiB (1073741824 bytes)"'),
      chk('앞부분 데이터가 그대로다',
          f'o=$(cat /var/tmp/.lab_o1); r=$(qemu-io -c "read -P 0x61 0 2M" -c "read -P 0x62 ${{o}}M 1M" {V}/app01.qcow2 2>&1); [ "$(echo "$r" | grep -c "^read ")" = 2 ] && ! echo "$r" | grep -q "verification failed"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /srv/vm

# File 이 vm7.qcow2 인 줄의 Length 를 더해 MiB 로 바꾼다
qemu-img map vm7.qcow2
echo $(((0x100000 + 0x300000 + 0x100000) / 1048576)) > /tmp/own.txt

# 오버레이가 작을수록 골든 이미지를 많이 공유한다. 오버레이가 커지면 qemu-img commit 이나 새 골든 이미지를 생각한다
# map 은 백킹 체인 전체를 따라가며 각 범위가 몇 단계 아래(depth)에서 오는지 알려 준다''',
})

if __name__ == '__main__':
    preview(b)
