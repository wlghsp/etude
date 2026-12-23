import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1126: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 5 — 1122 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 21.6%.
# 비교한 세트: 1006(스왑 다시 만들기·wipefs 로 서명 읽기·지우기), 1017(섹터 계산·sfdisk 스크립트·xfs_info 의 log 줄 읽기만), 1037(GPT 나누기·정렬·
#   되살리기·늘리기·식별자·종류), 1049(MBR), 1107(XFS UUID·요구대로 mkfs.xfs·새 표·늘리기·종류·백업), 1113(스왑 파일·주 슈퍼블록 복구·데이터째 옮기기),
#   1122(su/sw·bigtime·파티션 속성·mkswap -p), 1038·1048(xfsprogs·xfs_db), 1044(blkid -O), 퀴즈 451~458. 새 세트·마이그레이션·스냅숏에
#   sfdisk -r(--reorder), --wipe-partitions, mkfs.xfs -l logdev 로 만들기, xfs_repair -l 은 없다(logdev 는 1017 의 xfs_info 읽기와 퀴즈 454 에만).
#   겹치지 않게: 번호가 디스크 순서와 어긋난 GPT 바로잡기, 다시 나눌 때 새 파티션에 남는 옛 서명 지우기, 외부 로그를 둔 XFS 만들기,
#   외부 로그 XFS 를 맞는 로그 장치로 고치기를 다룬다.
# 샌드박스 linux(etude-linux, xfsprogs 5.13·util-linux 2.37). 마운트·losetup 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-a): 다른 파일시스템의 외부 로그로 xfs_repair 를 돌리면 "mismatched uuid in log" 를 찍고도 그대로 진행해, 데이터 쪽 슈퍼블록 UUID 가
#   로그의 UUID 로 바뀌고 이후 점검에서 AG 헤더·inode 마다 UUID 불일치가 난다. sfdisk 는 스크립트로 새로 나눌 때 "Partition #2 contains a xfs signature."
#   만 찍고 서명을 남긴다(--wipe-partitions always 면 지운다). sfdisk -r 은 파티션 UUID 를 그대로 둔다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1126, '파티션 번호와 외부 로그 XFS: 파티션 번호를 디스크 순서로, 다시 나눌 때 남는 옛 서명, 외부 로그 XFS 만들기와 맞는 로그로 고치기',
               '이미지 파일로 디스크 도구를 다룹니다. 번호가 뒤섞인 GPT 를 위치는 그대로 두고 바로잡고, 디스크를 다시 나눌 때 옛 파일시스템 서명이 남지 않게 하고, '
               '로그를 다른 장치에 둔 XFS 를 만들고, 그런 XFS 를 맞는 로그 장치로 점검·수리합니다.',
               'linux', '스토리지', 71, 0, '🪵',
               [{"title": "sfdisk(8): --reorder, --wipe-partitions", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "mkfs.xfs(8): -l logdev", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "xfs_repair(8): -l logdev", "url": "https://man7.org/linux/man-pages/man8/xfs_repair.8.html"},
                {"title": "blkid(8): -p, -O offset", "url": "https://man7.org/linux/man-pages/man8/blkid.8.html"}], 1126)
b.use_case = '파티션 번호를 위치 그대로 정리하고, 디스크를 다시 나눌 때 옛 서명 함정을 피하고, 외부 로그 XFS 를 만들고 맞는 로그로 안전하게 고칠 수 있어요.'

# 1 파티션 번호를 디스크 순서로
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
p=$(echo 3142 2413 4312 3421 2341 4123 | cut -d' ' -f$((r % 6 + 1)))
a=$((100 + r / 6 % 4 * 50)); c=$((200 + r / 24 % 3 * 100))
s1=2048; s2=$((s1 + a * 2048)); s3=$((s2 + 400 * 2048)); s4=$((s3 + c * 2048))
n() { echo $p | cut -c$1; }
truncate -s 2G vdb.img
{ echo 'label: gpt'
  echo "vdb.img$(n 1) : start=$s1, size=$((a * 2048)), type=U, name=esp"
  echo "vdb.img$(n 2) : start=$s2, size=$((400 * 2048)), type=L, name=root"
  echo "vdb.img$(n 3) : start=$s3, size=$((c * 2048)), type=L, name=home"
  echo "vdb.img$(n 4) : start=$s4, size=262144, type=S, name=swap"; } | sfdisk -q vdb.img
sfdisk -d vdb.img | grep '^vdb.img' | sed 's/^vdb.img[0-9]* *: *//' | sort > /var/tmp/.lab_parts1''')

b.nt('번호가 뒤섞인 GPT 를 디스크 순서대로 바로잡기',
     f'`{D}/vdb.img` 는 파티션을 지우고 다시 만들기를 거듭해, 파티션 번호가 디스크 위의 순서와 어긋나 있습니다(`fdisk -l` 이 '
     '"Partition table entries are not in disk order." 라고 알립니다). 설치 스크립트가 `vdb1` 을 맨 앞 파티션으로 여기고 있어 번호를 정리하려 합니다.\n\n'
     '**파티션 위치·크기·종류·이름·파티션 UUID 는 그대로 두고**, 번호만 디스크 앞쪽부터 1, 2, 3, 4 가 되게 바꾸세요.',
     '`sfdisk -d` 로 번호와 시작 섹터(`start=`)를 비교해 봅니다. 지우고 다시 만들면 파티션 UUID 가 새로 생깁니다. '
     'sfdisk 에는 시작 위치 순서대로 번호를 다시 매기는 옵션(`-r`, `--reorder`)이 있습니다.',
     f"cd {D}; fdisk -l vdb.img | tail -6\n"
     "sfdisk -r vdb.img\n"
     "sfdisk -d vdb.img | grep '^vdb'\n\n"
     "# 파티션 표의 항목 순서만 바꾸고, 위치와 파티션 UUID(PARTUUID)는 그대로다. 그래서 PARTUUID·UUID 로 적은 fstab 은 영향이 없다\n"
     "# 반대로 /dev/vdb2 처럼 번호로 적은 설정(fstab, 부트로더, 스크립트)은 가리키는 곳이 바뀌니 함께 고친다",
     S1,
     [chk('번호가 디스크 앞쪽부터 1, 2, 3, 4 순서다',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>/dev/null | grep "^vdb.img" | sed -n "s/^vdb.img\\([0-9]*\\) *: *start= *\\([0-9]*\\),.*/\\1 \\2/p" | sort -n -k2 | cut -d" " -f1 | tr -d "\\n")" = 1234 ]'),
      chk('위치·크기·종류·이름·UUID 는 그대로다',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>/dev/null | grep "^vdb.img" | sed "s/^vdb.img[0-9]* *: *//" | sort)" = "$(cat /var/tmp/.lab_parts1)" ]')])

# 2 다시 나눌 때 남는 옛 서명
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
m=$((32 + r % 3 * 32))
truncate -s 512M disk.img
printf 'label: gpt\nsize=%dMiB, type=S, name=swap\nsize=300MiB, type=L, name=data\n' $m | sfdisk -q disk.img
s2=$((2048 + m * 2048))
fallocate -l ${m}M /tmp/.s.img && mkswap /tmp/.s.img >/dev/null 2>&1 && dd if=/tmp/.s.img of=disk.img bs=1M seek=1 conv=notrunc status=none
truncate -s 300M /tmp/.x.img && mkfs.xfs -q /tmp/.x.img && dd if=/tmp/.x.img of=disk.img bs=512 seek=$s2 conv=notrunc status=none
rm -f /tmp/.s.img /tmp/.x.img
printf 'label: gpt\nsize=%dMiB, type=L, name=boot\ntype=E6D6D379-F507-44C2-A23C-238F2A3DF928, name=pv\n' $m > plan.sfdisk
truncate -s 512M /tmp/.p.img && sfdisk -q /tmp/.p.img < plan.sfdisk && (cd /tmp && sfdisk -d .p.img | grep '^.p.img' | sed 's/^.p.img//; s/, *uuid=[^,]*//') > /var/tmp/.lab_layout2
rm -f /tmp/.p.img''')

b.nt('디스크를 다시 나눌 때 옛 파일시스템 서명이 남지 않게 하기',
     f'`{D}/disk.img` 는 예전에 스왑과 XFS 데이터로 쓰던 디스크입니다. 이제 `{D}/plan.sfdisk` 대로 **boot**(새로 포맷할 파티션)와 **pv**(LVM 물리 볼륨)로 다시 나누려 합니다.\n\n'
     '그냥 나누면 새 파티션이 옛 파티션과 같은 자리에서 시작해, 새 파티션 안에 **옛 스왑·XFS 서명이 그대로 남습니다**(`blkid -p` 로 새 pv 파티션 자리를 보면 xfs 라고 나옵니다). plan.sfdisk 대로 나누되, **새 파티션들 안에 옛 서명이 남지 않게** 하세요.',
     'sfdisk 로 나눌 때 출력에 "Partition #N contains a ... signature." 가 보이는지 봅니다. 스크립트로 나눌 때는 기본으로 이 서명을 지우지 않습니다. '
     '`sfdisk --wipe-partitions always` 를 주면 새로 만든 파티션 안의 서명을 지웁니다. '
     '확인은 `blkid -p -O 바이트오프셋 disk.img`(오프셋 = 시작 섹터 × 512)로 각 파티션 자리를 직접 살펴봅니다(아무것도 없으면 종료 코드 2). '
     '`wipefs -a disk.img` 는 디스크 맨 앞뒤의 파티션 표 서명만 보고, 파티션 안쪽은 보지 않습니다.',
     f"cd {D}; sfdisk -d disk.img | grep '^disk'\n"
     "for s in $(sfdisk -d disk.img | sed -n 's/.*start= *\\([0-9]*\\),.*/\\1/p'); do blkid -p -O $((s * 512)) disk.img; done\n"
     "sfdisk --wipe-partitions always disk.img < plan.sfdisk\n"
     "for s in $(sfdisk -d disk.img | sed -n 's/.*start= *\\([0-9]*\\),.*/\\1/p'); do blkid -p -O $((s * 512)) disk.img; echo \"start=$s rc=$?\"; done\n\n"
     "# 그냥 sfdisk disk.img < plan.sfdisk 로 나누면 'Partition #2 contains a xfs signature.' 만 찍고 서명은 남긴다\n"
     "# 이미 그렇게 나눴다면 파티션 자리의 서명을 따로 지운다. 실제 장치라면 wipefs -a /dev/sdX2 처럼 파티션 장치에 대고 지운다",
     S2,
     [chk('plan.sfdisk 대로 나뉘었다',
          f'cd {D} && [ "$(sfdisk -d disk.img 2>/dev/null | grep "^disk.img" | sed "s/^disk.img//; s/, *uuid=[^,]*//")" = "$(cat /var/tmp/.lab_layout2)" ]'),
      chk('새 파티션 안에 옛 서명이 남아 있지 않다',
          f'cd {D} && l=$(sfdisk -d disk.img 2>/dev/null | sed -n "s/^disk.img[0-9]* *: *start= *\\([0-9]*\\),.*/\\1/p") && [ -n "$l" ] && '
          'for s in $l; do blkid -p -O $((s * 512)) disk.img >/dev/null 2>&1; [ $? = 2 ] || exit 1; done')])

# 3 외부 로그를 둔 XFS 만들기
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
ls=$(echo 32 48 64 | cut -d' ' -f$((r % 3 + 1))); lb=$(echo mail01 mail02 queue01 queue02 | cut -d' ' -f$((r / 3 % 4 + 1)))
truncate -s 1G data.img; truncate -s 256M nvme-log.img
printf '데이터 장치: /srv/st/data.img (HDD RAID)\n로그 장치: /srv/st/nvme-log.img (NVMe 파티션)\n로그 크기: %sMiB\n이름표: %s\n' $ls $lb > request.txt
echo "$((ls * 256)) $lb" > /var/tmp/.lab_req3''')

b.nt('로그를 빠른 장치에 둔 XFS 만들기',
     f'메일 서버의 데이터는 느린 HDD RAID 에 두고, 작은 쓰기가 몰리는 XFS 로그(저널)는 NVMe 에 따로 두기로 했습니다. '
     f'`{D}/request.txt` 의 요구대로 데이터 장치 `{D}/data.img` 에 XFS 를 만들되, **로그는 `{D}/nvme-log.img` 에 요구한 크기로** 두고 이름표를 붙이세요.',
     '`mkfs.xfs -l logdev=로그장치,size=크기` 로 외부 로그를 지정합니다. '
     '`xfs_info data.img` 의 log 줄에 `external` 과 `blocks=`(4KiB 단위)가 보입니다. '
     '`blkid nvme-log.img` 는 외부 로그를 `TYPE="xfs_external_log"` 로, 그 `LOGUUID` 를 데이터 쪽 UUID 와 같게 보여 줍니다.',
     f"cd {D}; cat request.txt\n"
     "ls=$(sed -n 's/^로그 크기: \\([0-9]*\\)MiB/\\1/p' request.txt); lb=$(sed -n 's/^이름표: //p' request.txt)\n"
     "mkfs.xfs -f -L $lb -l logdev=nvme-log.img,size=${ls}m data.img\n"
     "xfs_info data.img | grep '^log'\nblkid data.img nvme-log.img\n\n"
     "# 외부 로그 XFS 는 마운트할 때도 로그 장치를 알려 줘야 한다: mount -o logdev=/dev/nvme0n1p3 /dev/sdb /var/mail (fstab 네 번째 칸에도 logdev=)\n"
     "# 외부 로그를 쓰는 XFS 는 마운트할 때 logdev= 로 그 로그 장치를 함께 줘야 한다",
     S3,
     [chk('로그가 외부에 요구한 크기로 있다',
          f'cd {D} && i=$(xfs_info data.img 2>/dev/null) && echo "$i" | grep -q "^log *=external" && '
          '[ "$(echo "$i" | sed -n "s/^log .*blocks=\\([0-9]*\\),.*/\\1/p")" = "$(cut -d" " -f1 /var/tmp/.lab_req3)" ]'),
      chk('로그 장치가 이 파일시스템의 것이고 이름표가 맞다',
          f'cd {D} && u=$(blkid -o value -s UUID data.img 2>/dev/null) && [ -n "$u" ] && '
          '[ "$(blkid -o value -s LOGUUID nvme-log.img 2>/dev/null)" = "$u" ] && '
          '[ "$(blkid -o value -s LABEL data.img 2>/dev/null)" = "$(cut -d" " -f2 /var/tmp/.lab_req3)" ]')])

# 4 외부 로그 XFS 를 맞는 로그로 고치기
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
truncate -s 600M sdb.img; truncate -s 64M sdc1.img sdc2.img; truncate -s 300M /tmp/.o.img
if [ $((r % 2)) = 0 ]; then mine=sdc1.img; other=sdc2.img; else mine=sdc2.img; other=sdc1.img; fi
mkfs.xfs -q -l logdev=$mine,size=32m sdb.img
mkfs.xfs -q -l logdev=$other,size=32m /tmp/.o.img; rm -f /tmp/.o.img
xfs_db -x -l $mine -c 'inode 128' -c "write core.nlinkv2 $((5 + r % 7))" sdb.img >/dev/null 2>&1
printf '/dev/sdb   = /srv/st/sdb.img  (데이터)\n/dev/sdc1  = /srv/st/sdc1.img (NVMe 로그 파티션)\n/dev/sdc2  = /srv/st/sdc2.img (NVMe 로그 파티션)\n' > devices.txt
echo "$mine $(blkid -o value -s UUID sdb.img)" > /var/tmp/.lab_log4''')

b.nt('외부 로그 XFS 를 맞는 로그 장치로 점검하고 고치기',
     f'`{D}/sdb.img` 는 로그를 NVMe 에 따로 둔 XFS 입니다. 그런데 NVMe 에는 로그 파티션이 둘(`sdc1.img`, `sdc2.img`, `{D}/devices.txt`) 있고, '
     '하나는 다른 서버의 파일시스템 것입니다. 디렉터리 링크 수가 어긋난 손상이 있어 고쳐야 합니다.\n\n'
     '**이 파일시스템의 로그 장치를 찾아** `xfs_repair` 로 점검하고 고치세요. 파일시스템 UUID 는 바뀌면 안 됩니다.',
     '`xfs_repair -n sdb.img` 만 주면 "This filesystem has an external log. Specify log device with the -l option." 으로 멈춥니다. '
     '`blkid` 로 각 로그 파티션의 `LOGUUID` 와 데이터 쪽 `UUID` 를 맞춰 보세요. 먼저 `xfs_repair -n -l 로그 sdb.img` 로 무엇을 고칠지 본 뒤 `-n` 없이 고칩니다. '
     '남의 로그를 주면 xfs_repair 는 "mismatched uuid in log" 를 찍고도 멈추지 않고 진행합니다.',
     f"cd {D}; blkid sdb.img sdc1.img sdc2.img\n"
     "u=$(blkid -o value -s UUID sdb.img)\n"
     "for l in sdc1.img sdc2.img; do [ \"$(blkid -o value -s LOGUUID $l)\" = \"$u\" ] && log=$l; done; echo \"log=$log\"\n"
     "xfs_repair -n -l $log sdb.img 2>&1 | grep -i nlink\n"
     "xfs_repair -l $log sdb.img >/dev/null 2>&1\n"
     "xfs_repair -n -l $log sdb.img >/dev/null 2>&1 && echo clean; blkid sdb.img\n\n"
     "# 이 이미지에서 남의 로그(다른 쪽 sdc)로 xfs_repair 를 돌려 보면, 데이터 쪽 슈퍼블록 UUID 가 그 로그의 UUID 로 바뀌고\n"
     "# 다시 점검할 때 AG 헤더와 inode 마다 UUID 가 안 맞는다는 오류가 쏟아진다. 외부 로그를 줄 때는 LOGUUID 부터 맞춰 본다",
     S4,
     [chk('맞는 로그로 점검하면 고칠 것이 없다',
          f'cd {D} && xfs_repair -n -l "$(cut -d" " -f1 /var/tmp/.lab_log4)" sdb.img >/dev/null 2>&1'),
      chk('파일시스템 UUID 와 로그의 짝이 그대로다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_log4) && [ "$(blkid -o value -s UUID sdb.img 2>/dev/null)" = "$2" ] && '
          '[ "$(blkid -o value -s LOGUUID $1 2>/dev/null)" = "$2" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cd /srv/st
cat request.txt

# 데이터 장치를 맨 뒤에, 로그 장치와 크기는 -l 에 준다
mkfs.xfs -f -L queue02 -l logdev=nvme-log.img,size=32m data.img

xfs_info data.img
blkid data.img nvme-log.img

# 외부 로그 XFS 는 마운트할 때도 로그 장치를 알려 줘야 한다: mount -o logdev=/dev/nvme0n1p3 /dev/sdb /var/mail (fstab 네 번째 칸에도 logdev=)
# 외부 로그를 쓰는 XFS 는 마운트할 때 logdev= 로 그 로그 장치를 함께 줘야 한다''',
    4: EX + '''cd /srv/st

# LOGUUID 가 sdb.img 의 UUID 와 같은 쪽이 이 파일시스템의 로그다
blkid sdb.img sdc1.img sdc2.img

# sdc2.img 쪽이 맞았다고 하자. sdc1.img 라면 아래 세 줄을 모두 바꾼다. 남의 로그를 주면 멈추지 않고 망가뜨린다
# 무엇을 고칠지 먼저 보고(-n), 고친 뒤 다시 확인한다
xfs_repair -n -l sdc2.img sdb.img
xfs_repair -l sdc2.img sdb.img
xfs_repair -n -l sdc2.img sdb.img

# 이 이미지에서 남의 로그(다른 쪽 sdc)로 xfs_repair 를 돌려 보면, 데이터 쪽 슈퍼블록 UUID 가 그 로그의 UUID 로 바뀌고
# 다시 점검할 때 AG 헤더와 inode 마다 UUID 가 안 맞는다는 오류가 쏟아진다. 외부 로그를 줄 때는 LOGUUID 부터 맞춰 본다''',
})

if __name__ == '__main__':
    preview(b)
