import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1044: 스토리지 단원 70 실습 — blkid 퀴즈 446(LABEL·UUID·TYPE, -o, -p) 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 27%(기준 29%). 진짜 명령 실습 우선.
# 루프 장치가 없어도 blkid -p -O 오프셋 으로 이미지 파일 안 파티션의 파일시스템을 직접 읽을 수 있다. sfdisk 로 파티션 위치를 읽고,
#   blkid 로 무엇이 들어 있는지 확인하고, GPT 종류와 내용이 어긋난 파티션(XFS 가 든 파티션의 종류가 swap)을 찾아 고치고,
#   빈 파티션에 mke2fs -E offset 으로 파일시스템을 만든다.
# 비교한 세트: 446(blkid 퀴즈), 1037(sfdisk GPT), 1020(findmnt --verify), 1006(스왑·시그니처).
# 새 각도: 파티션 테이블(겉 표시)과 파티션 안 시그니처(실제 내용)를 맞춰 보기, PARTUUID 와 UUID 구분.

D = "/root/disks"
IMG = f"{D}/server.img"
SETUP = (f"rm -rf {D} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {D} /var/tmp/.lab_w && cd {D} && truncate -s 2G server.img && "
         "printf 'label: gpt\\nsize=100MiB, type=L, name=boot\\nsize=256MiB, type=S, name=swap\\nsize=400MiB, type=L, name=data\\nsize=320MiB, type=S, name=archive\\ntype=L, name=spare\\n' | sfdisk -q server.img && "
         "st() { sfdisk -d server.img | sed -n \"s/^server.img$1 : start= *\\([0-9]*\\),.*/\\1/p\"; }; "
         "mke2fs -q -t ext4 -L boot -E offset=$(( $(st 1) * 512 )) server.img 100M && "
         "truncate -s 256M /var/tmp/.lab_w/s && mkswap -L swap0 /var/tmp/.lab_w/s >/dev/null 2>&1; "
         "dd if=/var/tmp/.lab_w/s of=server.img bs=512 seek=$(st 2) conv=notrunc,sparse status=none && "
         "mke2fs -q -t ext4 -L data -E offset=$(( $(st 3) * 512 )) server.img 400M && "
         "truncate -s 320M /var/tmp/.lab_w/x && mkfs.xfs -q -L archive /var/tmp/.lab_w/x && "
         "dd if=/var/tmp/.lab_w/x of=server.img bs=512 seek=$(st 4) conv=notrunc,sparse status=none && "
         "rm -rf /var/tmp/.lab_w && sfdisk -d server.img > /var/tmp/.lab_dump && "
         "for n in 1 2 3 4; do echo \"$n $(blkid -p -O $(( $(st $n) * 512 )) -s UUID -o value server.img)\"; done > /var/tmp/.lab_fsuuid; cd /")

def start(n):
    return f"$(sfdisk -d {IMG} 2>/dev/null | sed -n 's/^.*server.img{n} : start= *\\([0-9]*\\),.*/\\1/p')"
def ptype(n):
    return f"$(sfdisk -d {IMG} 2>/dev/null | sed -n 's/^.*server.img{n} :.*type= *\\([^,]*\\).*/\\1/p')"
def fsval(n, tag):
    return f"$(blkid -p -O $(( {start(n)} * 512 )) -s {tag} -o value {IMG} 2>/dev/null)"
def fsuuid0(n):
    return f"$(awk '$1 == {n} {{print $2}}' /var/tmp/.lab_fsuuid)"
LNX = '0FC63DAF-8483-4772-8E79-3D69D8477DE4'
SWP = '0657FD6D-A4AB-43C4-84E5-0933C84B4F4F'

b = SetBuilder(1044, 'blkid -O 로 디스크 이미지 속 파티션 확인하기: 파티션마다 든 것, UUID 로 fstab 줄, 종류와 내용이 어긋난 파티션, 종류 고치기, 빈 파티션에 만들기, PARTUUID 와 UUID',
               '루프 장치 없이 sfdisk 로 파티션 위치를 읽고 blkid -p -O 로 그 위치의 파일시스템을 직접 확인합니다. 파티션 테이블의 종류 표시와 실제 내용이 어긋난 파티션을 찾아 고치고, 빈 파티션에 mke2fs -E offset 으로 파일시스템을 만들고, PARTUUID 와 UUID 를 구분해 fstab 줄을 씁니다.',
               'linux', '스토리지', 70, 0, '🔎',
               [{"title": "blkid(8)", "url": "https://man7.org/linux/man-pages/man8/blkid.8.html"}, {"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}, {"title": "systemd-gpt-auto-generator(8)", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd-gpt-auto-generator.html"}], 1044)
b.use_case = '새로 붙인 디스크나 옮겨 온 이미지에 무엇이 들었는지 모를 때, 파티션마다 파일시스템과 UUID 를 확인해 안전하게 붙일 수 있어요.'

INTRO = (f'`{IMG}` 는 다른 서버에서 떼어 온 디스크의 이미지입니다(GPT, 파티션 다섯 개). 루프 장치를 쓸 수 없으니 '
         '`sfdisk -d` 로 파티션의 시작 섹터를 읽고, `blkid -p -O 바이트오프셋 이미지` 로 그 위치에 든 파일시스템을 확인합니다(오프셋 = 시작 섹터 × 512). '
         '`-s 태그 -o value` 를 붙이면 그 값만 나옵니다.\n\n')

# 1
b.nt('파티션마다 든 것',
     INTRO + '파티션 1~5 에 든 것의 종류(blkid 의 TYPE)를 `번호 TYPE` 형식으로 한 줄에 하나씩 `/tmp/types.txt` 에 쓰세요. 아무것도 없는 파티션은 `none` 으로 씁니다.',
     'sfdisk -d 의 파티션 줄에서 start 를 꺼내 512 를 곱하고, blkid -p -O 에 -s TYPE -o value 를 붙이세요. 아무 시그니처도 없으면 blkid 는 아무것도 출력하지 않고 2 로 끝납니다.',
     f"sfdisk -d {IMG}\nfor n in 1 2 3 4 5; do\n  s=$(sfdisk -d {IMG} | sed -n \"s/^.*server.img$n : start= *\\([0-9]*\\),.*/\\1/p\")\n  t=$(blkid -p -O $((s * 512)) -s TYPE -o value {IMG})\n  echo \"$n ${{t:-none}}\"\ndone > /tmp/types.txt\ncat /tmp/types.txt\n\n# -p 는 캐시를 쓰지 않고 직접 읽는다(low-level probe). 실제 장치라면 blkid /dev/sdb3 처럼 파티션 장치를 바로 주면 된다",
     SETUP,
     [chk('파티션마다 든 것을 바르게 적었다', f'[ "$(grep -v "^$" /tmp/types.txt 2>/dev/null | tr -s " " | sort)" = "$(printf \'1 ext4\\n2 swap\\n3 ext4\\n4 xfs\\n5 none\\n\')" ]')])

# 2
b.nt('UUID 로 fstab 줄 쓰기',
     INTRO + '이 디스크를 서버에 붙여 3번 파티션(레이블 data)을 `/data` 에 마운트하려 합니다. 파일시스템 **UUID** 로 찾는 fstab 줄 `UUID=... /data ext4 defaults 0 2` 를 `/tmp/fstab.txt` 에 쓰세요.',
     '1번처럼 3번 파티션의 오프셋을 구해 blkid -s UUID -o value 로 UUID 만 꺼내세요.',
     f"s=$(sfdisk -d {IMG} | sed -n 's/^.*server.img3 : start= *\\([0-9]*\\),.*/\\1/p')\nu=$(blkid -p -O $((s * 512)) -s UUID -o value {IMG})\necho \"UUID=$u /data ext4 defaults 0 2\" > /tmp/fstab.txt\ncat /tmp/fstab.txt\n\n# 장치 이름(/dev/sdb3)은 디스크를 붙이는 순서에 따라 바뀌니 fstab 에는 UUID 나 LABEL 을 쓴다. 다른 서버에 붙이는 디스크라면 UUID 가 그 서버의 디스크와 겹치지 않는지도 본다",
     SETUP,
     [chk('UUID 가 3번 파티션의 파일시스템 UUID 다', f'[ "$(awk \'{{print $1}}\' /tmp/fstab.txt 2>/dev/null)" = "UUID={fsuuid0(3)}" ]'),
      chk('나머지 칸이 맞다', '[ "$(awk \'{print $2, $3, $4, $5, $6}\' /tmp/fstab.txt 2>/dev/null)" = "/data ext4 defaults 0 2" ]')])

# 3
b.nt('종류와 내용이 어긋난 파티션',
     INTRO + 'GPT 의 파티션 종류는 겉에 붙인 표시일 뿐 내용과 다를 수 있습니다. **GPT 종류는 Linux swap 인데 실제로는 스왑이 아닌 것**이 든 파티션의 번호를 `/tmp/mismatch.txt` 에 쓰세요. '
     '이 디스크를 루트 디스크로 쓰면 fstab 에 스왑이 없을 때 systemd 가 종류가 swap 인 파티션을 스왑으로 켜려 할 수 있고, 사람도 종류만 보고 mkswap 을 돌릴 수 있어 위험합니다.',
     'sfdisk -d 의 type= 으로 종류(Linux swap 의 GUID 는 0657FD6D-...)를, 1번처럼 blkid 로 내용을 보고 둘을 맞춰 보세요.',
     f"for n in 1 2 3 4 5; do\n  line=$(sfdisk -d {IMG} | grep \"server.img$n :\")\n  s=$(echo \"$line\" | sed 's/.*start= *\\([0-9]*\\),.*/\\1/')\n  t=$(blkid -p -O $((s * 512)) -s TYPE -o value {IMG})\n  echo \"$line\" | grep -qi 'type={SWP}' && [ \"$t\" != swap ] && echo $n\ndone > /tmp/mismatch.txt\ncat /tmp/mismatch.txt\n\n# 4번 파티션에는 XFS(레이블 archive)가 들었는데 종류가 swap 이다. 누군가 종류만 보고 mkswap 을 돌리면 XFS 가 지워진다(swapon 은 스왑 헤더가 없어 실패할 뿐이다)",
     SETUP,
     [chk('어긋난 파티션만 적었다', '[ "$(grep -v "^$" /tmp/mismatch.txt 2>/dev/null | tr -d " ")" = 4 ]')])

# 4
b.nt('파티션 종류 고치기',
     INTRO + '3번 문제의 4번 파티션(XFS 가 든 파티션)의 GPT 종류를 **Linux filesystem** 으로 고치세요. 파티션 위치와 안의 XFS 는 그대로여야 하고, 다른 파티션은 건드리지 마세요.',
     '`sfdisk --part-type 이미지 번호 종류` 로 종류만 바꿉니다. Linux filesystem 의 줄임말은 L 입니다.',
     f"sfdisk --part-type {IMG} 4 L\nsfdisk -d {IMG} | grep server.img4\n\n# 종류를 바꿔도 파티션 안의 데이터는 그대로다. 반대로 종류만 swap 으로 바꿔서는 스왑이 되지 않는다(mkswap 이 필요하다)",
     SETUP,
     [chk('4번 종류가 Linux filesystem 이다', f'[ "{ptype(4)}" = {LNX} ]'),
      chk('4번 안의 XFS 가 그대로다', f'[ "{fsval(4, "UUID")}" = "{fsuuid0(4)}" ] && [ "{fsval(4, "TYPE")}" = xfs ]'),
      chk('다른 파티션은 그대로다', f'[ "$(sfdisk -d {IMG} 2>/dev/null | grep -v "server.img4 :" | sed "s:^.*server.img:server.img:")" = "$(grep -v "server.img4 :" /var/tmp/.lab_dump | sed "s:^.*server.img:server.img:")" ]')])

# 5
b.nt('빈 파티션에 파일시스템 만들기',
     INTRO + '5번 파티션은 비어 있습니다. 여기에 레이블 `logs` 인 **ext4** 를 만드세요. 파일시스템은 5번 파티션을 정확히 채워야 하고(넘치면 GPT 백업을 덮습니다), 다른 파티션은 건드리지 마세요.',
     'mke2fs 의 -E offset=바이트 로 시작 위치를, 마지막 인자로 크기를 줍니다. 크기는 sfdisk -d 의 size(섹터) × 512 바이트이고, 크기 인자는 단위가 없으면 KiB 로 읽으니(-b 를 주면 블록 수) 바이트 그대로 주면 파티션을 넘습니다. 바이트 ÷ 1024 뒤에 k 를 붙여 주세요.',
     f"line=$(sfdisk -d {IMG} | grep 'server.img5 :')\ns=$(echo \"$line\" | sed 's/.*start= *\\([0-9]*\\),.*/\\1/'); z=$(echo \"$line\" | sed 's/.*size= *\\([0-9]*\\),.*/\\1/')\nmke2fs -t ext4 -L logs -E offset=$((s * 512)) {IMG} $((z * 512 / 1024))k\nblkid -p -O $((s * 512)) {IMG}\n\n# 실제 장치라면 mkfs.ext4 -L logs /dev/sdb5 처럼 파티션 장치에 만들면 크기가 저절로 맞는다. 이미지 파일 안에 만들 때만 오프셋과 크기를 손으로 준다",
     SETUP,
     [chk('5번에 레이블 logs 인 ext4 가 있다', f'[ "{fsval(5, "TYPE")}" = ext4 ] && [ "{fsval(5, "LABEL")}" = logs ]'),
      chk('5번 파티션을 넘지 않고 거의 다 채운다', f's={start(5)}; z=$(sfdisk -d {IMG} | sed -n "s/^.*server.img5 :.*size= *\\([0-9]*\\),.*/\\1/p"); bc=$(dd if={IMG} bs=512 skip=$((s + 2)) count=2 status=none | od -An -t u4 -j 4 -N 4 | tr -d " "); lb=$(dd if={IMG} bs=512 skip=$((s + 2)) count=2 status=none | od -An -t u4 -j 24 -N 4 | tr -d " "); bs=$(( 1024 << lb )); [ -n "$bc" ] && [ $(( bc * bs )) -le $(( z * 512 )) ] && [ $(( bc * bs )) -ge $(( z * 512 - 4 * bs )) ]'),
      chk('다른 파티션의 파일시스템은 그대로다', f'for n in 1 2 3 4; do [ "$(blkid -p -O $(( $(sfdisk -d {IMG} | sed -n "s/^.*server.img$n : start= *\\([0-9]*\\),.*/\\1/p") * 512 )) -s UUID -o value {IMG})" = "$(awk -v n=$n \'$1 == n {{print $2}}\' /var/tmp/.lab_fsuuid)" ] || exit 1; done && [ "$(sfdisk -d {IMG} 2>/dev/null | sed "s:^.*server.img:server.img:")" = "$(sed "s:^.*server.img:server.img:" /var/tmp/.lab_dump)" ]')])

# 6
b.nt('PARTUUID 와 UUID',
     INTRO + '3번 파티션의 **PARTUUID**(GPT 가 파티션에 붙인 UUID)와 **UUID**(그 안 파일시스템의 UUID)를 차례로 한 줄에 하나씩 `/tmp/ids.txt` 에 쓰세요. 대소문자는 상관없습니다.',
     'PARTUUID 는 sfdisk -d 의 파티션 줄 uuid= 값이고, UUID 는 2번처럼 blkid 로 읽습니다.',
     f"sfdisk -d {IMG} | sed -n 's/^.*server.img3 :.*uuid=\\([^,]*\\).*/\\1/p' > /tmp/ids.txt\ns=$(sfdisk -d {IMG} | sed -n 's/^.*server.img3 : start= *\\([0-9]*\\),.*/\\1/p')\nblkid -p -O $((s * 512)) -s UUID -o value {IMG} >> /tmp/ids.txt\ncat /tmp/ids.txt\n\n# PARTUUID 는 파티션 테이블에 있어 파일시스템을 다시 만들어도 그대로고, UUID 는 mkfs 할 때마다 바뀐다. 커널 명령줄의 root=PARTUUID= 는 initramfs 없이도 찾을 수 있고, fstab 은 보통 UUID= 를 쓴다",
     SETUP,
     [chk('PARTUUID 를 첫 줄에 적었다', f'[ "$(sed -n 1p /tmp/ids.txt 2>/dev/null | tr a-f A-F | tr -d " ")" = "$(sfdisk -d {IMG} | sed -n \'s/^.*server.img3 :.*uuid=\\([^,]*\\).*/\\1/p\' | tr a-f A-F)" ]'),
      chk('UUID 를 둘째 줄에 적었다', f'[ "$(sed -n 2p /tmp/ids.txt 2>/dev/null | tr A-F a-f | tr -d " ")" = "{fsuuid0(3)}" ]')])

b.choice('GPT 종류만 바꾸면',
         '파티션의 GPT 종류를 Linux filesystem 에서 Linux swap 으로 바꿨습니다. 무엇이 달라질까요?',
         '파티션 테이블과 파티션 안의 내용이 어디에 따로 있는지 떠올려 보세요.',
         ['표시만 바뀌고 안의 내용은 그대로다', '안의 파일시스템이 스왑으로 바뀐다', '안의 데이터가 지워진다', '다음 부팅 때 자동으로 mkswap 된다'], 0,
         '종류는 GPT 항목에 적힌 GUID 일 뿐이라 바꿔도 파티션 안의 데이터는 그대로입니다. 스왑으로 쓰려면 mkswap 이 필요합니다. 다만 systemd-gpt-auto-generator(루트 디스크에서 fstab 에 스왑이 없을 때)처럼 종류를 보고 행동하는 도구와 사람이 있어, 종류와 내용이 어긋나면 사고가 날 수 있습니다.')

b.fill('캐시 없이 직접 읽기',
       'blkid 가 캐시를 쓰지 않고 장치를 직접 읽게 하려 합니다. 빈칸을 고르세요.',
       'low-level probe 를 줄인 옵션입니다.',
       "blkid {0} -O 1048576 disk.img",
       ['-p', '-c', '-l', '-g'], [0],
       '`-p` 는 캐시를 무시하고 장치를 직접 살펴(low-level probe) 시그니처를 읽습니다. `-O` 로 시작 오프셋을 줄 수 있습니다. `-c` 는 캐시 파일을 지정하고, `-l` 은 조건에 맞는 장치 하나만 찾고, `-g` 는 캐시를 정리합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 파티션마다 start 를 본다
sfdisk -d /root/disks/server.img

# start 에 512 를 곱한 위치를 하나씩 읽는다
cd /root/disks
blkid -p -O $((2048 * 512)) -s TYPE -o value server.img
blkid -p -O $((206848 * 512)) -s TYPE -o value server.img
blkid -p -O $((731136 * 512)) -s TYPE -o value server.img
blkid -p -O $((1550336 * 512)) -s TYPE -o value server.img

# 5번은 아무것도 나오지 않는다. 비어 있다는 뜻이다
blkid -p -O $((2205696 * 512)) -s TYPE -o value server.img

cat > /tmp/types.txt <<'EOF'
1 ext4
2 swap
3 ext4
4 xfs
5 none
EOF

# -p 는 캐시를 쓰지 않고 직접 읽는다(low-level probe). 실제 장치라면 blkid /dev/sdb3 처럼 파티션 장치를 바로 주면 된다''',
    2: EX + '''# 3번 파티션의 start 는 731136 이다
sfdisk -d /root/disks/server.img
blkid -p -O $((731136 * 512)) -s UUID -o value /root/disks/server.img

# 나온 UUID 를 넣어 fstab 줄을 쓴다
echo "UUID=ba45705d-5dcf-4038-b5c7-d1276dfce383 /data ext4 defaults 0 2" > /tmp/fstab.txt

# 장치 이름(/dev/sdb3)은 디스크를 붙이는 순서에 따라 바뀌니 fstab 에는 UUID 나 LABEL 을 쓴다. 다른 서버에 붙이는 디스크라면 UUID 가 그 서버의 디스크와 겹치지 않는지도 본다''',
    3: '''# 종류가 swap(0657FD6D-...)인 파티션은 2번과 4번이다
sfdisk -d /root/disks/server.img

# 두 파티션에 실제로 든 것을 본다. 2번은 swap, 4번은 xfs 다
blkid -p -O $((206848 * 512)) -s TYPE -o value /root/disks/server.img
blkid -p -O $((1550336 * 512)) -s TYPE -o value /root/disks/server.img

echo 4 > /tmp/mismatch.txt

# 4번 파티션에는 XFS(레이블 archive)가 들었는데 종류가 swap 이다. 누군가 종류만 보고 mkswap 을 돌리면 XFS 가 지워진다(swapon 은 스왑 헤더가 없어 실패할 뿐이다)''',
    5: '''# 5번 파티션은 start 2205696, size 1988575 섹터다
sfdisk -d /root/disks/server.img

# 시작 위치는 바이트로, 크기는 KiB 로 준다. 섹터 하나가 512바이트라 섹터 수를 2 로 나누면 KiB 다
mke2fs -t ext4 -L logs -E offset=$((2205696 * 512)) /root/disks/server.img $((1988575 / 2))k

blkid -p -O $((2205696 * 512)) /root/disks/server.img

# 실제 장치라면 mkfs.ext4 -L logs /dev/sdb5 처럼 파티션 장치에 만들면 크기가 저절로 맞는다. 이미지 파일 안에 만들 때만 오프셋과 크기를 손으로 준다''',
    6: EX + '''# 3번 줄의 uuid= 값이 PARTUUID 다
sfdisk -d /root/disks/server.img

# 파일시스템의 UUID 는 2번처럼 읽는다
blkid -p -O $((731136 * 512)) -s UUID -o value /root/disks/server.img

printf '%s\\n' 14CC4EFD-FA39-8942-B62B-8AB80B304FC1 14b9237f-6fba-43a5-a920-bd5e27e3fab4 > /tmp/ids.txt

# PARTUUID 는 파티션 테이블에 있어 파일시스템을 다시 만들어도 그대로고, UUID 는 mkfs 할 때마다 바뀐다. 커널 명령줄의 root=PARTUUID= 는 initramfs 없이도 찾을 수 있고, fstab 은 보통 UUID= 를 쓴다''',
})

if __name__ == '__main__':
    preview(b)
