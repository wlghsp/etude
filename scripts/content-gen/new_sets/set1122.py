import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1122: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 4 — 1113 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-09 Jiho "추가 실습 세트 생성도 병행 진행"(코디네이터 전달), 2026-12-08 결정 카드 "계속". 단원 71 은 실습 19.2%.
# 비교한 세트: 1006(스왑 다시 만들기·wipefs), 1017(섹터 계산·정렬·sfdisk 스크립트·xfs_info 읽기, sunit 은 읽기만), 1107(XFS UUID·xfs_db·sfdisk 새 표·늘리기·
#   종류와 이름·백업 되살리기), 1113(구멍 없는 스왑·스왑 키우기·주 슈퍼블록 복구·swaplabel·데이터째 옮기기), 1037·1049(GPT 변환·disk-id·part-uuid),
#   1048(메타덤프·protofile·xfs_db inode), 452(스왑 우선순위), 536(스왑 파일 포맷). 겹치지 않게: RAID 청크에 맞춘 mkfs.xfs su/sw,
#   다시 포맷하지 않고 xfs_admin -O 로 bigtime·inobtcount 켜기, GPT 파티션 속성(LegacyBIOSBootable·RequiredPartition·GUID 비트),
#   64KiB 페이지 서버용 스왑(mkswap -p, 서명 위치)을 다룬다.
# 샌드박스 linux(etude-linux, xfsprogs 5.13·fdisk 는 4c4de0d 이미지부터). 마운트·swapon 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1122, '새 디스크를 용도에 맞게 준비하기: RAID 에 맞춘 XFS, 다시 포맷 없이 2038 대비, GPT 파티션 속성, 64KiB 페이지 서버용 스왑',
               '이미지 파일로 디스크 도구를 다룹니다. RAID 청크 크기와 디스크 수에 맞춰 XFS 를 만들고, 데이터를 둔 채 XFS 에 큰 타임스탬프를 켜고, '
               'GPT 파티션에 부팅·필수 속성을 붙이고, 페이지 크기가 다른 서버에서 쓸 스왑을 만듭니다.',
               'linux', '스토리지', 71, 0, '🧱',
               [{"title": "mkfs.xfs(8): su, sw", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "xfs_admin(8): -O feature", "url": "https://man7.org/linux/man-pages/man8/xfs_admin.8.html"},
                {"title": "sfdisk(8): --part-attrs", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "mkswap(8): --pagesize", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}], 1122)
b.use_case = 'RAID 위 XFS 를 성능에 맞게 만들고, 운영 중인 XFS 를 2038년 이후에도 쓰게 바꾸고, GPT 속성과 다른 페이지 크기의 스왑을 다룰 수 있어요.'

# 1 RAID 에 맞춘 XFS
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
c=$(echo 64 128 256 | cut -d' ' -f$((r % 3 + 1))); n=$((5 + r / 3 % 4)); lv=$(echo 5 6 | cut -d' ' -f$((r / 12 % 2 + 1)))
[ $lv = 5 ] && dd=$((n - 1)) || dd=$((n - 2))
printf 'RAID 레벨: %s\n디스크 수: %s\n청크(스트라이프 단위): %sKiB\n장치: /srv/st/md0.img (이 실습에서는 이미지 파일)\n' $lv $n $c > raid.txt
truncate -s 1G md0.img
echo "$((c / 4)) $((c / 4 * dd))" > /var/tmp/.lab_su''')

b.nt('RAID 청크와 디스크 수에 맞춰 XFS 만들기',
     f'`{D}/raid.txt` 에 새 RAID 장치의 구성(레벨, 디스크 수, 청크 크기)이 있습니다. 장치 `{D}/md0.img` 에 XFS 를 만들되, '
     '**스트라이프 단위와 폭을 이 RAID 에 맞게** 지정하세요(블록 크기는 기본 4KiB). 이미지 파일이라 mkfs.xfs 가 RAID 구성을 스스로 알아내지 못합니다.',
     '`mkfs.xfs -d su=청크,sw=데이터디스크수` 로 줍니다. 데이터 디스크 수는 RAID 5 면 디스크 수 − 1, RAID 6 이면 − 2 입니다(패리티 몫을 뺍니다). '
     '`xfs_info` 의 data 줄 `sunit`·`swidth` 는 블록(4KiB) 단위로 찍힙니다.',
     f"cd {D}; cat raid.txt\n"
     "lv=$(sed -n 's/^RAID 레벨: //p' raid.txt); n=$(sed -n 's/^디스크 수: //p' raid.txt); c=$(sed -n 's/^청크.*: \\([0-9]*\\)KiB/\\1/p' raid.txt)\n"
     "[ $lv = 5 ] && d=$((n - 1)) || d=$((n - 2))\n"
     "mkfs.xfs -f -d su=${c}k,sw=$d md0.img\nxfs_info md0.img | grep -o 'sunit=[0-9]* *swidth=[0-9]*' | head -1\n\n"
     "# 실제 md 장치나 LVM 위에서는 mkfs.xfs 가 구성을 읽어 알아서 맞춘다. 하드웨어 RAID 컨트롤러 뒤의 디스크는 운영체제가 구성을 모르므로 직접 준다\n"
     "# 스트라이프에 맞추면 큰 쓰기가 청크 경계를 넘지 않아, 패리티를 다시 계산하려고 읽어 오는 일(read-modify-write)이 줄어든다",
     S1,
     [chk('sunit·swidth 가 이 RAID 에 맞다',
          f'[ "$(xfs_info {D}/md0.img 2>/dev/null | sed -n "s/.*sunit=\\([0-9]*\\) *swidth=\\([0-9]*\\) blks.*/\\1 \\2/p" | head -1)" = "$(cat /var/tmp/.lab_su)" ]')])

# 2 bigtime·inobtcount 켜기
S2 = prep(r'''mkdir -p seed/data && tr -dc a-z0-9 </dev/urandom | head -c 24 > seed/data/ledger.txt
printf '/ 0 0\nd--755 0 0\ndata d--755 0 0\nledger.txt ---644 0 0 %s/seed/data/ledger.txt\n$\n$\n' "$PWD" > proto.txt
truncate -s 600M logs.img
mkfs.xfs -q -m bigtime=0,inobtcount=0 -p proto.txt logs.img
xfs_admin -u logs.img | sed 's/^UUID = //' > /var/tmp/.lab_uuid2
rm -rf seed proto.txt''')

b.nt('다시 포맷하지 않고 XFS 를 2038년 이후에도 쓰게 하기',
     f'`{D}/logs.img` 는 오래전에 만든 XFS 라 타임스탬프가 2038년 1월에서 끝납니다. 장기 보관 로그를 계속 두려면 그 뒤 날짜도 담을 수 있어야 합니다. '
     '**다시 포맷하지 말고(데이터와 UUID 를 그대로 두고)** 이 파일시스템에 **큰 타임스탬프(bigtime)** 와 **inode B+트리 개수 기록(inobtcount)** 기능을 켜세요.',
     '`xfs_info` 의 meta-data 줄에서 `bigtime=0`, `inobtcount=0` 을 봅니다. 마운트하지 않은 XFS 의 기능은 `xfs_admin -O 기능=1` 로 켭니다(안에서 xfs_repair 를 돌려 바꿉니다). '
     '여러 기능은 쉼표로 이어 한 번에 줄 수 있습니다. 끝나면 `xfs_db -r -c "ls /data" 이미지` 로 파일이 남았는지 봅니다.',
     f"cd {D}; xfs_info logs.img | grep -o 'bigtime=[01]\\|inobtcount=[01]'\n"
     "xfs_admin -O bigtime=1,inobtcount=1 logs.img\n"
     "xfs_info logs.img | grep -o 'bigtime=[01]\\|inobtcount=[01]'\nxfs_admin -u logs.img\nxfs_db -r -c 'ls /data' logs.img\n\n"
     "# bigtime 은 xfsprogs 5.10·커널 5.10 부터 생긴 기능으로 시각 범위를 2486년까지 늘린다. 켜면 그보다 옛 커널은 이 파일시스템을 마운트하지 못하니, 켜기 전에 쓰는 서버의 커널을 확인한다\n"
     "# 운영 중이라면 먼저 마운트를 풀어야 한다(xfs_admin 은 마운트된 파일시스템을 바꾸지 않는다)",
     S2,
     [chk('bigtime·inobtcount 가 켜졌다',
          f'i=$(xfs_info {D}/logs.img 2>/dev/null) && echo "$i" | grep -q "bigtime=1" && echo "$i" | grep -q "inobtcount=1"'),
      chk('다시 포맷하지 않았다(UUID 와 파일이 그대로다)',
          f'[ "$(xfs_admin -u {D}/logs.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_uuid2)" ] && xfs_db -r -c "ls /data" {D}/logs.img 2>/dev/null | grep -q "ledger.txt"')])

# 3 GPT 파티션 속성
S3 = prep(r'''truncate -s 512M disk.img
printf 'label: gpt\nfirst-lba: 2048\nsize=1MiB, type=21686148-6449-6E6F-744E-656564454649, name=bios_grub\nsize=200MiB, type=U, name=esp\nsize=200MiB, type=L, name=root\ntype=L, name=recovery\n' | sfdisk -q disk.img
sfdisk -d disk.img | grep '^disk.img' | sed 's/, *attrs="[^"]*"//' > /var/tmp/.lab_layout3''')

b.nt('GPT 파티션에 부팅·필수 속성 붙이기',
     f'`{D}/disk.img` 는 새 서버의 GPT 디스크입니다. 펌웨어와 운영 도구가 요구하는 대로 **파티션 속성**만 붙이세요(파티션 위치·크기·종류·이름은 그대로).\n\n'
     '- `root` 파티션: 옛 BIOS 방식 부트로더가 찾을 수 있게 **LegacyBIOSBootable**\n'
     '- `recovery` 파티션: 지우면 안 되는 파티션이라는 **RequiredPartition**, 그리고 OS 가 자동으로 마운트하지 않게 **63번 비트(GUID:63)**\n'
     '- 나머지 파티션은 속성 없이 둡니다.',
     '`sfdisk -l` 이나 `sfdisk -d` 로 파티션 번호와 이름을 확인합니다. `sfdisk --part-attrs 디스크 번호 "속성,속성"` 으로 쓰고, 번호만 주면 지금 속성을 읽습니다. '
     '`sfdisk -d` 결과의 `attrs="..."` 에도 보입니다.',
     f"cd {D}; sfdisk -d disk.img\n"
     "r=$(sfdisk -d disk.img | grep 'name=\"root\"' | sed 's/^disk.img\\([0-9]*\\) .*/\\1/')\n"
     "v=$(sfdisk -d disk.img | grep 'name=\"recovery\"' | sed 's/^disk.img\\([0-9]*\\) .*/\\1/')\n"
     "sfdisk --part-attrs disk.img $r LegacyBIOSBootable\nsfdisk --part-attrs disk.img $v RequiredPartition,GUID:63\nsfdisk -d disk.img | grep attrs\n\n"
     "# 0번 비트(RequiredPartition)는 '플랫폼에 꼭 필요하니 지우지 말라', 2번 비트(LegacyBIOSBootable)는 BIOS 부트로더용 표시, 48~63번은 파티션 종류마다 뜻이 정해진다\n"
     "# systemd 의 파티션 자동 찾기는 63번 비트(no-auto)가 켜진 파티션을 자동으로 마운트하지 않는다",
     S3,
     [chk('root·recovery 의 속성이 맞고 나머지는 속성이 없다',
          f'd=$(sfdisk -d {D}/disk.img 2>/dev/null) && '
          'a() { echo "$d" | grep "name=\\"$1\\"" | sed -n "s/.*attrs=\\"\\([^\\"]*\\)\\".*/\\1/p" | tr " " "\\n" | sort | tr "\\n" " " | sed "s/ $//"; }; '
          '[ "$(a root)" = "LegacyBIOSBootable" ] && [ "$(a recovery)" = "GUID:63 RequiredPartition" ] && [ -z "$(a esp)" ] && [ -z "$(a bios_grub)" ]'),
      chk('파티션 위치·크기·종류·이름은 그대로다',
          f'cd {D} && [ "$(sfdisk -d disk.img 2>/dev/null | grep "^disk.img" | sed "s/, *attrs=\\"[^\\"]*\\"//")" = "$(cat /var/tmp/.lab_layout3)" ]')])

# 4 64KiB 페이지 서버용 스왑
S4 = prep(r'''fallocate -l 256M swap-arm.img; chmod 600 swap-arm.img; mkswap -L armswap swap-arm.img >/dev/null 2>&1
echo 'target: aarch64 server, kernel page size 64KiB (getconf PAGESIZE = 65536)' > target.txt''')

b.nt('페이지 크기가 64KiB 인 서버에서 쓸 스왑 만들기',
     f'`{D}/swap-arm.img` 는 64KiB 페이지 커널을 쓰는 ARM 서버(`{D}/target.txt`)에 넣을 스왑 파일입니다. 이 x86 장비에서 그냥 `mkswap` 으로 만들었더니 그 서버에서 '
     '`swapon: swap-arm.img: swap format pagesize does not match.` 처럼 거절됩니다.\n\n'
     '이 파일을 **64KiB 페이지용 스왑**으로 다시 만드세요. 이름표(`armswap`)는 그대로 두고, 파일 크기는 바꾸지 않습니다.',
     '`mkswap` 은 기본으로 지금 장비의 페이지 크기(`getconf PAGESIZE`, 여기서는 4096)를 씁니다. `mkswap -p 65536`(`--pagesize`)으로 바꿉니다. '
     '스왑 서명 `SWAPSPACE2` 는 첫 페이지의 맨 끝 10바이트에 있으므로, 페이지 크기가 바뀌면 서명 위치도 바뀝니다(`dd ... skip=$((크기-10)) count=10`).',
     f"cd {D}; dd if=swap-arm.img bs=1 skip=$((4096 - 10)) count=10 2>/dev/null; echo\n"
     "mkswap -p 65536 -L armswap swap-arm.img\n"
     "dd if=swap-arm.img bs=1 skip=$((65536 - 10)) count=10 2>/dev/null; echo\nblkid swap-arm.img\n\n"
     "# 스왑 머리(헤더)는 첫 페이지를 통째로 쓰고 마지막 쪽 번호도 페이지 단위로 적는다. 그래서 페이지 크기가 다른 커널은 이 머리를 읽지 못한다\n"
     "# 다른 아키텍처용 이미지를 미리 만들 때는 대상 서버의 getconf PAGESIZE 를 먼저 확인한다",
     S4,
     [chk('64KiB 페이지 위치에 스왑 서명이 있고 4KiB 위치에는 없다',
          f'f={D}/swap-arm.img; [ "$(dd if=$f bs=1 skip=$((65536 - 10)) count=10 2>/dev/null)" = SWAPSPACE2 ] && [ "$(dd if=$f bs=1 skip=$((4096 - 10)) count=10 2>/dev/null)" != SWAPSPACE2 ]'),
      chk('이름표와 크기가 그대로다',
          f'[ "$(blkid -o value -s LABEL {D}/swap-arm.img 2>/dev/null)" = armswap ] && [ "$(stat -c %s {D}/swap-arm.img)" = 268435456 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat raid.txt

# su 는 청크 크기, sw 는 패리티를 뺀 디스크 수다. RAID 6 에 6개면 4 다
mkfs.xfs -f -d su=256k,sw=4 md0.img

# sunit 과 swidth 는 4KiB 블록 수다. 청크 256KiB 면 sunit=64 다
xfs_info md0.img

# 실제 md 장치나 LVM 위에서는 mkfs.xfs 가 구성을 읽어 알아서 맞춘다. 하드웨어 RAID 컨트롤러 뒤의 디스크는 운영체제가 구성을 모르므로 직접 준다
# 스트라이프에 맞추면 큰 쓰기가 청크 경계를 넘지 않아, 패리티를 다시 계산하려고 읽어 오는 일(read-modify-write)이 줄어든다''',
    3: '''cd /srv/st

# root 는 3번, recovery 는 4번이다
sfdisk -d disk.img

sfdisk --part-attrs disk.img 3 LegacyBIOSBootable
sfdisk --part-attrs disk.img 4 RequiredPartition,GUID:63

sfdisk -d disk.img | grep attrs

# 0번 비트(RequiredPartition)는 '플랫폼에 꼭 필요하니 지우지 말라', 2번 비트(LegacyBIOSBootable)는 BIOS 부트로더용 표시, 48~63번은 파티션 종류마다 뜻이 정해진다
# systemd 의 파티션 자동 찾기는 63번 비트(no-auto)가 켜진 파티션을 자동으로 마운트하지 않는다''',
})

if __name__ == '__main__':
    preview(b)
