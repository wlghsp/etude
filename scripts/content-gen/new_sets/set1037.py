import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1037: 스토리지 단원 21 실습 — fdisk·sfdisk·xfs_info 출력 실습 1017 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 24%(기준 29%). Jiho 가 2026-12-04 etude-linux 이미지에
#   fdisk(sfdisk 포함)·xfsprogs·qemu-utils 를 더하는 것을 승인해(진행) 진짜 sfdisk 로 이미지 파일의 GPT 를 다룬다. sfdisk 는 보통 파일에도
#   파티션 테이블을 쓸 수 있어 루프 장치나 마운트 권한이 필요 없다. 이미지는 truncate 로 만든 희소 파일이라 공간을 거의 쓰지 않는다.
# 비교한 세트: 457·458(fdisk 퀴즈), 1017(출력만 읽고 계산), 1026(MBR 이미지에서 파티션 꺼내기).
# 새 각도: sfdisk 스크립트로 GPT 만들기, 1MiB 정렬 확인, 지워진 테이블을 덤프로 되살리기, 마지막 파티션 늘리기, 복제한 디스크의 식별자 바꾸기,
#   파티션 종류·이름 바꾸기. 모든 변경은 sfdisk -d 덤프로 채점한다.
# data.img 의 파티션 셋 가운데 무작위 하나는 시작이 1MiB(2048 섹터) 경계에서 63 섹터 밀려 있다(옛 DOS 방식). /var/tmp/.lab_k 에 번호.

D = "/root/disks"
SETUP = (f"rm -rf {D} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {D} && cd {D} && "
         "truncate -s 4G new.img && truncate -s 2G data.img old.img && truncate -s 3G grow.img && "
         # data.img: 세 파티션, 하나는 63 섹터 밀림
         "k=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 + 1 )); echo $k > /var/tmp/.lab_k; "
         "s1=2048; s2=411648; s3=2459648; eval \"s$k=\\$(( s$k + 63 ))\"; "
         "printf 'label: gpt\\nstart=%s, size=%s, type=L, name=boot\\nstart=%s, size=%s, type=L, name=root\\nstart=%s, type=L, name=home\\n' "
         "$s1 $(( s2 - s1 )) $s2 $(( s3 - s2 )) $s3 | sfdisk -q data.img && "
         # old.img: 테이블을 덤프로 남긴 뒤 앞뒤 GPT 를 0 으로 지운다. 둘째 파티션 안의 데이터는 남는다
         "printf 'label: gpt\\nsize=512MiB, type=L, name=var\\ntype=L, name=srv\\n' | sfdisk -q old.img && sfdisk -d old.img > old.sfdisk && "
         "printf 'SRV-DATA-%s' $(od -An -N4 -tx4 /dev/urandom | tr -d ' ') > /var/tmp/.lab_mark && "
         "off=$(sed -n 's/^old.img2 : start= *\\([0-9]*\\),.*/\\1/p' old.sfdisk) && "
         "dd if=/var/tmp/.lab_mark of=old.img bs=512 seek=$off conv=notrunc status=none && "
         "dd if=/dev/zero of=old.img bs=512 count=34 conv=notrunc status=none && "
         "dd if=/dev/zero of=old.img bs=512 seek=$(( 2*1024*1024*2 - 33 )) count=33 conv=notrunc status=none && "
         # grow.img: 1G 두 개, 뒤는 비어 있음
         "printf 'label: gpt\\nsize=1GiB, type=L, name=app\\nsize=1GiB, type=L, name=data\\n' | sfdisk -q grow.img && "
         "sfdisk -d grow.img > /var/tmp/.lab_grow && "
         # clone.img: data.img 를 그대로 복제한 디스크
         f"cp --sparse=always data.img clone.img && sfdisk -d {D}/data.img > /var/tmp/.lab_data && cd /")

# sfdisk -d 의 파티션 줄에서 n 번 파티션의 key 값
def part(img, n, key):
    return f"$(sfdisk -d {D}/{img} 2>/dev/null | sed -n 's/^.*{img}{n} :.*{key}= *\\([^,]*\\).*/\\1/p' | tr -d '\" ')"
def label(img, key):
    return f"$(sfdisk -d {D}/{img} 2>/dev/null | sed -n 's/^{key}: *//p')"
EFI = 'C12A7328-F81F-11D2-BA4B-00A0C93EC93B'
LNX = '0FC63DAF-8483-4772-8E79-3D69D8477DE4'
LVM = 'E6D6D379-F507-44C2-A23C-238F2A3DF928'
SWP = '0657FD6D-A4AB-43C4-84E5-0933C84B4F4F'
# 위치(start·size)만 남긴 덤프
def geom(src):
    return f"$({src} 2>/dev/null | sed -n 's/^[^:]*\\([0-9]\\) : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2 \\3/p')"
DATA_SAME = chk('data.img 는 그대로다', f'[ "$(sfdisk -d {D}/data.img 2>/dev/null)" = "$(cat /var/tmp/.lab_data)" ]')

b = SetBuilder(1037, 'sfdisk 로 GPT 파티션 다루기: 스크립트로 나누기, 정렬 안 된 파티션 찾기, 지워진 테이블 되살리기, 마지막 파티션 늘리기, 복제 디스크 식별자 바꾸기, 종류 바꾸기',
               '진짜 sfdisk 로 디스크 이미지 파일의 GPT 파티션 테이블을 다룹니다. 스크립트로 파티션을 나누고, 1MiB 경계에 맞지 않는 파티션을 찾고, 덤프로 지워진 테이블을 되살리고, 마지막 파티션을 늘리고, 복제한 디스크의 식별자와 파티션 종류를 바꿉니다.',
               'linux', '스토리지', 21, 0, '🧩',
               [{"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}, {"title": "GPT 파티션 종류 GUID", "url": "https://en.wikipedia.org/wiki/GUID_Partition_Table#Partition_type_GUIDs"}, {"title": "fdisk(8): 정렬", "url": "https://man7.org/linux/man-pages/man8/fdisk.8.html"}], 1037)
b.use_case = '새 디스크를 나누거나 파티션 테이블이 지워졌거나 복제한 디스크가 부팅을 헷갈릴 때, sfdisk 로 테이블을 만들고 되살리고 고칠 수 있어요.'

INTRO = (f'`{D}` 의 `.img` 파일은 디스크 이미지입니다. sfdisk 는 장치 대신 이미지 파일에도 바로 씁니다. '
         '`sfdisk -l 파일` 은 사람이 읽는 목록, `sfdisk -d 파일` 은 다시 넣을 수 있는 덤프(스크립트)를 보여 줍니다. 섹터는 512바이트입니다.\n\n')

# 1
b.nt('스크립트로 GPT 나누기',
     INTRO + '`new.img`(4GiB, 비어 있음)에 **GPT** 파티션 테이블을 만들고 다음처럼 나누세요.\n\n'
     '1. 512MiB, 종류 EFI System, 이름 `efi`\n2. 2GiB, 종류 Linux filesystem, 이름 `root`\n3. 남은 공간 전부, 종류 Linux LVM, 이름 `data`',
     'sfdisk 는 표준 입력으로 스크립트를 받습니다. 첫 줄 `label: gpt` 뒤에 파티션마다 `size=..., type=..., name=...` 한 줄씩. 종류는 줄임말(U·L)이나 GUID 로 줄 수 있고, 줄임말이 없는 종류는 `sfdisk -T` 로 GUID 를 찾습니다. size 를 빼면 남은 공간 전부입니다.',
     f"sfdisk -T | grep -i -e 'efi system' -e 'linux lvm'\nprintf 'label: gpt\\nsize=512MiB, type=U, name=efi\\nsize=2GiB, type=L, name=root\\ntype={LVM}, name=data\\n' | sfdisk {D}/new.img\nsfdisk -l {D}/new.img\n\n# start 를 적지 않으면 sfdisk 가 1MiB(2048 섹터) 경계에 맞춰 놓는다. GPT 는 디스크 끝에도 사본(백업 GPT)을 두어 마지막 33 섹터는 쓸 수 없다",
     SETUP,
     [chk('GPT 이고 파티션이 셋이다', f'[ "{label("new.img", "label")}" = gpt ] && [ $(sfdisk -d {D}/new.img 2>/dev/null | grep -c "^{D}/new.img[0-9]") = 3 ]'),
      chk('1번은 512MiB EFI System, 이름 efi', f'[ "{part("new.img", 1, "size")}" = 1048576 ] && [ "{part("new.img", 1, "type")}" = {EFI} ] && [ "{part("new.img", 1, "name")}" = efi ]'),
      chk('2번은 2GiB Linux filesystem, 이름 root', f'[ "{part("new.img", 2, "size")}" = 4194304 ] && [ "{part("new.img", 2, "type")}" = {LNX} ] && [ "{part("new.img", 2, "name")}" = root ]'),
      chk('3번은 끝까지 쓰는 Linux LVM, 이름 data', f'[ "{part("new.img", 3, "type")}" = {LVM} ] && [ "{part("new.img", 3, "name")}" = data ] && [ $(( {part("new.img", 3, "start")} + {part("new.img", 3, "size")} - 1 )) = "{label("new.img", "last-lba")}" ]'),
      chk('모든 파티션이 1MiB 경계에서 시작한다', ' && '.join(f'[ -n "{part("new.img", n, "start")}" ] && [ $(( {part("new.img", n, "start")} % 2048 )) = 0 ]' for n in (1, 2, 3)))])

# 2
b.nt('정렬 안 된 파티션 찾기',
     INTRO + '`data.img` 의 파티션 가운데 시작 섹터가 **1MiB(2048 섹터) 경계에 맞지 않는** 파티션의 번호를 `/tmp/unaligned.txt` 에 한 줄에 하나씩 쓰세요. '
     '이런 파티션은 SSD·RAID 에서 쓰기 하나가 두 블록에 걸쳐 느려질 수 있습니다.',
     '`sfdisk -d` 의 파티션 줄에서 start 값을 꺼내 2048 로 나눈 나머지를 보세요.',
     f"sfdisk -d {D}/data.img\nsfdisk -d {D}/data.img | awk -F'[ ,=]+' '/^\\/.*: start/ {{n = substr($1, length($1)); if ($4 % 2048) print n}}' > /tmp/unaligned.txt\ncat /tmp/unaligned.txt\n\n# 옛 도구는 63 섹터부터 시작했다(실린더 경계). 4KiB 물리 섹터 디스크에서는 시작이 8 의 배수가 아니면 fdisk 가 경고하고, 요즘 도구는 더 넉넉한 1MiB 에 맞춘다. 정렬은 파티션을 다시 만들어야 고칠 수 있다",
     SETUP,
     [chk('맞지 않는 파티션 번호를 모두, 그것만 적었다', '[ "$(grep -v "^$" /tmp/unaligned.txt 2>/dev/null | sed "s/.*[^0-9]\\([0-9]\\)$/\\1/" | sort -u)" = "$(cat /var/tmp/.lab_k)" ]')])

# 3
b.nt('지워진 파티션 테이블 되살리기',
     INTRO + '누군가 `old.img` 의 앞뒤 GPT 를 지워 파티션이 보이지 않습니다. 다행히 지우기 전에 떠 둔 덤프 `old.sfdisk` 가 있습니다. 덤프로 **파티션 테이블을 되살리세요**. 파티션 안의 데이터는 그대로 있으니 데이터를 건드리지 마세요.',
     'sfdisk 는 -d 로 뜬 덤프를 표준 입력으로 그대로 받아 같은 테이블을 씁니다. 파티션 테이블만 쓰고 파티션 안의 데이터는 건드리지 않습니다.',
     f"sfdisk -l {D}/old.img   # 파티션이 없다\nsfdisk {D}/old.img < {D}/old.sfdisk\nsfdisk -l {D}/old.img\n\n# 덤프에는 디스크 식별자(label-id)와 파티션 UUID 까지 들어 있어 fstab·부트로더가 쓰는 PARTUUID 도 그대로 돌아온다. 디스크를 바꾸기 전에는 sfdisk -d 로 덤프를 떠 두자",
     SETUP,
     [chk('파티션 위치·종류·UUID 가 덤프와 같다', f'[ "$(sfdisk -d {D}/old.img 2>/dev/null | grep "^{D}/old.img\\|^old.img" | sed "s:^.*old.img::")" = "$(grep "^old.img" {D}/old.sfdisk | sed "s:^old.img::")" ]'),
      chk('디스크 식별자도 덤프와 같다', f'[ -n "{label("old.img", "label-id")}" ] && [ "{label("old.img", "label-id")}" = "$(sed -n \'s/^label-id: *//p\' {D}/old.sfdisk)" ]'),
      chk('둘째 파티션 안의 데이터가 남아 있다', f'm=$(cat /var/tmp/.lab_mark); [ "$(dd if={D}/old.img bs=512 skip={part("old.img", 2, "start")} count=1 status=none 2>/dev/null | head -c ${{#m}})" = "$m" ]')])

# 4
b.nt('마지막 파티션 늘리기',
     INTRO + '`grow.img` 는 3GiB 디스크인데 파티션 둘(각 1GiB)만 있고 뒤가 비어 있습니다. **2번 파티션을 디스크 끝까지 늘리세요**. 시작 위치가 바뀌면 안의 데이터를 잃으니 시작은 그대로 두고(파티션 UUID·이름도 그대로), 1번 파티션은 건드리지 마세요.',
     'sfdisk 의 -N 번호 는 파티션 하나만 고칩니다. 스크립트 줄 `, +` 는 "시작은 그대로, 크기는 쓸 수 있는 만큼" 이라는 뜻입니다.',
     f"sfdisk -l {D}/grow.img\necho ', +' | sfdisk -N 2 {D}/grow.img\nsfdisk -l {D}/grow.img\n\n# 파티션을 늘린 뒤에는 그 안의 파일시스템도 늘려야 한다(ext4 는 resize2fs, XFS 는 마운트한 채 xfs_growfs). 실제 디스크라면 growpart 나 parted resizepart 도 쓴다",
     SETUP,
     [chk('2번이 디스크 끝까지 간다', f'[ $(( {part("grow.img", 2, "start")} + {part("grow.img", 2, "size")} - 1 )) = "{label("grow.img", "last-lba")}" ]'),
      chk('2번의 시작·UUID·이름은 그대로다', f'[ -n "{part("grow.img", 2, "start")}" ] && [ "$(sfdisk -d {D}/grow.img 2>/dev/null | grep "grow.img2 " | sed "s:^.*grow.img2::; s/size= *[0-9]*,//")" = "$(grep "^grow.img2 " /var/tmp/.lab_grow | sed "s:^grow.img2::; s/size= *[0-9]*,//")" ]'),
      chk('1번 파티션은 그대로다', f'[ "$(sfdisk -d {D}/grow.img 2>/dev/null | grep "grow.img1 " | sed "s:^.*grow.img1::")" = "$(grep "^grow.img1 " /var/tmp/.lab_grow | sed "s:^grow.img1::")" ]')])

# 5
b.nt('복제한 디스크의 식별자 바꾸기',
     INTRO + '`clone.img` 는 `data.img` 를 통째로 복제한 디스크라 **디스크 식별자(label-id)와 파티션 UUID 가 모두 같습니다**. 두 디스크를 한 서버에 붙이면 PARTUUID 로 찾는 부트로더·fstab 이 엉뚱한 쪽을 고를 수 있습니다. '
     'clone.img 의 디스크 식별자와 **모든 파티션의 UUID** 를 새 무작위 값으로 바꾸세요. 파티션 위치는 바꾸지 말고, data.img 는 건드리지 마세요.',
     '`sfdisk --disk-id 파일 새값` 은 디스크 식별자를, `sfdisk --part-uuid 파일 번호 새값` 은 파티션 UUID 를 바꿉니다. 새 UUID 는 /proc/sys/kernel/random/uuid 에서 읽을 수 있습니다.',
     f"sfdisk --disk-id {D}/clone.img $(cat /proc/sys/kernel/random/uuid)\nfor n in 1 2 3; do sfdisk --part-uuid {D}/clone.img $n $(cat /proc/sys/kernel/random/uuid); done\nsfdisk -d {D}/clone.img\n\n# 파일시스템 안의 UUID(blkid 의 UUID)는 따로다. ext4 는 tune2fs -U, XFS 는 xfs_admin -U 로 바꾼다. XFS 는 같은 UUID 를 가진 파일시스템을 두 번째로 마운트하지 않는다",
     SETUP,
     [chk('디스크 식별자가 data.img 와 다르다', f'a="{label("clone.img", "label-id")}"; [ -n "$a" ] && [ "$a" != "$(sed -n \'s/^label-id: *//p\' /var/tmp/.lab_data)" ]'),
      chk('파티션 UUID 가 모두 data.img 와 겹치지 않는다', ' && '.join(f'u="{part("clone.img", n, "uuid")}" && [ -n "$u" ] && ! grep -qi "uuid=$u" /var/tmp/.lab_data' for n in (1, 2, 3)) + f' && [ $(sfdisk -d {D}/clone.img | sed -n "s/.*uuid=\\([^,]*\\).*/\\1/p" | sort -u | wc -l) = 3 ]'),
      chk('파티션 위치는 그대로다', f'[ "{geom(f"sfdisk -d {D}/clone.img")}" = "{geom("cat /var/tmp/.lab_data")}" ]'),
      DATA_SAME])

# 6
b.nt('파티션 종류와 이름 바꾸기',
     INTRO + '`clone.img` 의 3번 파티션(home)을 스왑으로 쓰기로 했습니다. 3번 파티션의 **종류를 Linux swap** 으로, **이름을 `swap`** 으로 바꾸세요. 위치는 바꾸지 말고, data.img 는 건드리지 마세요.',
     '`sfdisk --part-type 파일 번호 종류` 와 `sfdisk --part-label 파일 번호 이름` 을 씁니다. Linux swap 의 줄임말은 S 입니다.',
     f"sfdisk --part-type {D}/clone.img 3 S\nsfdisk --part-label {D}/clone.img 3 swap\nsfdisk -l {D}/clone.img\n\n# 종류는 표시일 뿐 안의 내용을 바꾸지 않는다. 실제로 스왑으로 쓰려면 mkswap 으로 스왑 영역을 만들어야 하고, systemd 는 GPT 종류가 swap 인 파티션을 자동으로 켜기도 한다",
     SETUP,
     [chk('3번 종류가 Linux swap 이다', f'[ "{part("clone.img", 3, "type")}" = {SWP} ]'),
      chk('3번 이름이 swap 이다', f'[ "{part("clone.img", 3, "name")}" = swap ]'),
      chk('파티션 위치는 그대로다', f'[ "{geom(f"sfdisk -d {D}/clone.img")}" = "{geom("cat /var/tmp/.lab_data")}" ]'),
      DATA_SAME])

b.choice('파티션 테이블을 다시 써도 데이터가 남는 이유',
         'GPT 가 지워진 디스크에 예전 sfdisk 덤프를 그대로 다시 쓰자 파티션 안의 파일시스템이 멀쩡히 돌아왔습니다. 왜일까요?',
         '파티션 테이블이 디스크의 어디에 무엇을 적는지 떠올려 보세요.',
         ['테이블은 위치만 적고 데이터는 건드리지 않는다', 'sfdisk 가 지워진 데이터를 되살려 준다', '덤프 안에 파일시스템 내용도 들어 있다', '파일시스템이 테이블을 다시 만들어 준다'], 0,
         'GPT 는 디스크 앞(LBA 1~33)과 끝(마지막 33 섹터)에 파티션의 위치·종류·UUID 만 적습니다. 파티션 안의 데이터는 그대로이므로 같은 위치로 다시 적으면 파일시스템이 그대로 보입니다. 위치가 한 섹터라도 다르면 파일시스템을 찾지 못하니 덤프를 그대로 써야 합니다.')

b.fill('한 파티션만 고치기',
       '3번 파티션만 시작은 그대로 두고 쓸 수 있는 공간 끝까지 늘리려 합니다. 빈칸을 고르세요.',
       '파티션 번호를 지정하는 옵션입니다.',
       "echo ', +' | sfdisk {0} 3 disk.img",
       ['-N', '-d', '-l', '-T'], [0],
       '`-N 번호` 는 그 파티션 줄만 바꾸고 나머지는 그대로 둡니다. `-d` 는 덤프, `-l` 은 목록, `-T` 는 알고 있는 파티션 종류 목록입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 파티션마다 start 를 본다
sfdisk -d /root/disks/data.img

# 2048 로 나눈 나머지가 0 이 아니면 맞지 않는 것이다
echo $((411711 % 2048))

echo 2 > /tmp/unaligned.txt

# 옛 도구는 63 섹터부터 시작했다(실린더 경계). 4KiB 물리 섹터 디스크에서는 시작이 8 의 배수가 아니면 fdisk 가 경고하고, 요즘 도구는 더 넉넉한 1MiB 에 맞춘다. 정렬은 파티션을 다시 만들어야 고칠 수 있다''',
})

if __name__ == '__main__':
    preview(b)
