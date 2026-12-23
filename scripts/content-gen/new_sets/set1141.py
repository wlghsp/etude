import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1141: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 7 — 1133 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 약 26%.
# 비교한 세트: 1006(스왑 UUID·wipefs 백업·되살리기), 1017(섹터 계산·정렬 찾기·sfdisk --append·xfs_info 읽기), 1024(점검·lost+found),
#   1037(GPT 나누기·덤프로 되살리기·마지막 파티션 늘리기·식별자·종류), 1038·1048(xfsprogs·xfs_db·protofile·메타덤프·xfs_copy), 1044(blkid -O·PARTUUID),
#   1049(MBR·부팅 표시·GPT 로 바꾸기), 1106(도커, 겹침 없음), 1107(UUID·요구대로 mkfs.xfs·새 표·디스크 키운 뒤 마지막 파티션 늘리기·종류와 이름·백업),
#   1113(스왑 파일·주 슈퍼블록 복구·데이터째 옮기기), 1122(su/sw·xfs_admin -O·GPT 속성·mkswap -p), 1126(sfdisk -r·--wipe-partitions·외부 로그 XFS),
#   1133(스트라이프 폭 맞춤·백업 GPT 로 고치기·fdisk -b 4096·mkfs.xfs 설정 파일), 퀴즈 451~458, 579.
#   새 세트·마이그레이션·스냅숏에 sfdisk 'table-length:'(GPT 항목 수 줄이기), sfdisk --delete, XFS 실시간 서브볼륨(-r rtdev·rtinherit), 스왑 파일 resume_offset
#   이 없다(grep: table-length, --delete, rtdev, rtinherit, realtime, resume_offset). 1107 은 마지막 파티션을 디스크 끝으로 늘리고, 이 세트 2번은 가운데
#   파티션을 지운 자리로 앞 파티션을 늘리며 뒤 파티션 번호를 지킨다. sfdisk -b 백업 파일 되돌리기는 1006 의 wipefs 백업 되돌리기와 같은 기법이라 뺐다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2·xfsprogs 5.13, python3 있음). 마운트·losetup 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c): 'table-length: 56' 이면 sfdisk 가 "The maximal number of partitions is 56" 을 찍고 항목을 LBA 2~15 에 써서 8KiB 의 부트로더가 그대로 남는다
#   (기본 128 개면 LBA 2~33 이라 덮인다). sfdisk --delete 는 GPT 번호를 당기지 않는다(1·3 이 남음). mkfs.xfs -r rtdev= 는 reflink 를 끄고
#   (-m reflink=1 을 같이 주면 "reflink not supported with realtime devices"), 실시간 장치에는 blkid 가 아무 서명도 못 찾는다(rc 2). xfs_repair 는 -r 없이
#   실시간 서브볼륨이 있는 XFS 를 고치지 못한다. protofile 로 만든 XFS 에서 xfs_db bmap 의 startblock 은 AG 번호를 비트로 붙인 값이라(agsize 가 2의
#   거듭제곱이 아니면) 선형 블록 번호와 다르다. sfdisk -V 2.37 은 겹침을 "Partition 2 overlaps with partition 3" 처럼 번호를 하나 밀어 찍어서 겹침 실습은 뺐다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1141, '파티션 사이의 빈자리 다루기: 부트로더 자리를 피하는 GPT, 가운데 파티션 지우고 앞 파티션 늘리기, XFS 실시간 서브볼륨, 스왑 파일 resume_offset',
               '이미지 파일로 디스크 도구를 다룹니다. 디스크 8KiB 위치의 부트로더를 덮지 않게 GPT 항목 수를 줄이고, 더 안 쓰는 가운데 파티션을 지워 앞 파티션에 붙이고, '
               '메타데이터와 큰 파일 데이터를 다른 장치에 두는 XFS 를 만들고, 스왑 파일로 최대 절전 모드를 쓸 때 커널에 줄 위치를 구합니다.',
               'linux', '스토리지', 71, 0, '💽',
               [{"title": "sfdisk(8): table-length, --delete", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "mkfs.xfs(8): -r realtime section, rtinherit", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "xfs_db(8): bmap, convert, path", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"},
                {"title": "Linux kernel: Using swap files with software suspend", "url": "https://docs.kernel.org/power/swsusp-and-swap-files.html"}], 1141)
b.use_case = '부트로더와 겹치지 않는 GPT 를 만들고, 안 쓰는 파티션 자리를 옆 파티션에 붙이고, 실시간 서브볼륨 XFS 와 스왑 파일 최대 절전 설정을 다룰 수 있어요.'

# 1 부트로더 자리를 피하는 GPT
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
k=$((400 + r % 9 * 40)); bt=$(echo 32 64 128 | cut -d' ' -f$((r / 9 % 3 + 1))); g=$(echo 256 384 512 | cut -d' ' -f$((r / 27 % 3 + 1)))
truncate -s ${g}M sd.img
head -c $((k * 1024)) /dev/urandom > bootloader.bin
dd if=bootloader.bin of=sd.img bs=1024 seek=8 conv=notrunc status=none
printf '보드: 부트 ROM 이 SD 카드의 8KiB 위치(512바이트 섹터 16)부터 부트로더를 읽는다\n부트로더: 이미 sd.img 의 8KiB 위치에 써 있다(bootloader.bin 과 같은 내용, %sKiB)\n파티션 표: GPT\n1 boot %sMiB Linux filesystem (1MiB 에서 시작)\n2 rootfs 남은공간전부 Linux filesystem\n' $k $bt > plan.txt
echo "$k $bt $(md5sum < bootloader.bin | cut -d' ' -f1)" > /var/tmp/.lab_sd1''')

b.nt('8KiB 위치의 부트로더를 덮지 않는 GPT 만들기',
     f'ARM 보드용 SD 카드 이미지 `{D}/sd.img` 를 `{D}/plan.txt` 대로 GPT 로 나누세요. 이 보드의 부트 ROM 은 디스크 **8KiB 위치**에서 부트로더를 읽고, '
     '부트로더는 이미 그 자리에 써 있습니다(일부 ARM 보드, 예를 들어 Allwinner 계열이 이렇게 부팅합니다).\n\n'
     '- 부트로더가 한 바이트도 바뀌지 않아야 합니다.\n'
     '- 파티션 도구가 경고 없이 읽는 온전한 GPT 여야 합니다(부트로더를 나중에 다시 써서 GPT 를 깨뜨리면 안 됩니다).\n'
     '- boot·rootfs 는 plan.txt 의 크기·이름대로, boot 는 1MiB 에서 시작하고 rootfs 는 디스크 끝까지 씁니다.',
     'GPT 의 주 헤더는 LBA 1(512바이트 위치)에 있고, 그 뒤에 파티션 항목 배열이 옵니다. 항목은 하나에 128바이트이고 기본 128개라 16KiB 를 차지합니다. '
     '그러면 항목 배열이 몇 바이트에서 끝나는지 계산해 보세요. sfdisk 스크립트 머리의 `table-length: 개수` 로 항목 수를 줄일 수 있습니다'
     '(fdisk 라면 전문가 메뉴 `x` 의 `l`). 결과는 `sfdisk -d` 의 `table-length:` 와, 부트로더 자리를 `cmp` 로 비교해 확인하세요.',
     f"cd {D}; cat plan.txt\n"
     "bt=$(awk '$2 == \"boot\" {print $3+0}' plan.txt); k=$(stat -c %s bootloader.bin)\n"
     "# 항목 배열은 1024바이트(LBA 2)에서 시작한다. 8192바이트 앞에서 끝나려면 (8192 - 1024) / 128 = 56 개까지\n"
     "printf 'label: gpt\\ntable-length: 56\\nsize=%dMiB, type=L, name=boot\\ntype=L, name=rootfs\\n' $bt | sfdisk sd.img\n"
     "sfdisk -d sd.img\n"
     "dd if=sd.img bs=1024 skip=8 count=$((k / 1024)) status=none | cmp - bootloader.bin && echo 부트로더 그대로\n\n"
     "# 기본(128개)으로 만들면 항목 배열이 1024~17407 바이트를 써서 부트로더 앞부분을 덮는다. 그 뒤 부트로더를 다시 쓰면 이번엔 주 GPT 항목이 깨져\n"
     "# 도구가 'The primary GPT table is corrupt' 를 찍고 디스크 끝의 백업으로 읽는다. UEFI 사양은 항목 배열에 16KiB 이상을 잡게 하지만, 이런 보드는 UEFI 펌웨어가 아니고 sfdisk·fdisk·blkid 는 작은 배열도 그대로 읽는다\n"
     "# 부트로더가 128KiB 위치에 오는 보드라면 기본 GPT 로도 겹치지 않는다. 보드 문서에서 부트로더 위치부터 확인한다",
     S1,
     [chk('8KiB 위치의 부트로더가 그대로다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_sd1) && [ "$(dd if=sd.img bs=1024 skip=8 count=$1 status=none | md5sum | cut -d" " -f1)" = "$3" ]'),
      chk('주 GPT 가 온전하고, 항목 배열이 8KiB 앞에서 끝난다',
          f'cd {D} && [ "$(dd if=sd.img bs=1 skip=512 count=8 2>/dev/null)" = "EFI PART" ] && sfdisk -d sd.img >/dev/null 2>&1 && '
          '[ -z "$(sfdisk -d sd.img 2>&1 >/dev/null)" ] && set -- $(od -An -tu8 -j 584 -N8 sd.img) $(od -An -tu4 -j 592 -N8 sd.img) && '
          '[ $(($1 * 512 + $2 * $3)) -le 8192 ]'),
      chk('boot·rootfs 가 plan.txt 대로다',
          f'cd {D} && bt=$(cut -d" " -f2 /var/tmp/.lab_sd1) && d=$(sfdisk -d sd.img 2>/dev/null) && L=$(echo "$d" | sed -n "s/^last-lba: //p") && '
          '[ "$(echo "$d" | grep -c "^sd.img")" = 2 ] && '
          'echo "$d" | grep -q "^sd.img1 : start= *2048, size= *$((bt * 2048)), type=0FC63DAF-8483-4772-8E79-3D69D8477DE4,.*name=\\"boot\\"" && '
          's2=$(echo "$d" | sed -n "s/^sd.img2 : start= *\\([0-9]*\\), size= *\\([0-9]*\\), type=0FC63DAF-8483-4772-8E79-3D69D8477DE4,.*name=\\"rootfs\\".*/\\1 \\2/p") && '
          'set -- $s2 && [ "$1" = $((2048 + bt * 2048)) ] && [ $(($1 + $2 - 1)) -ge $((L - 2047)) ]')])

# 2 가운데 파티션 지우고 앞 파티션 늘리기
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
truncate -s 2G vdb.img
printf 'label: gpt\nsize=%dMiB, type=L, name=app\nsize=%dMiB, type=L, name=cache\nsize=%dMiB, type=L, name=tmp\ntype=L, name=logs\n' \
  $((300 + r % 4 * 50)) $((200 + r / 4 % 4 * 50)) $((100 + r / 16 % 4 * 50)) | sfdisk -q vdb.img
sfdisk -d vdb.img > /var/tmp/.lab_d2
printf '/dev/vdb (이 실습에서는 /srv/st/vdb.img)\n- 1 app : 계속 쓴다. 공간이 모자라다\n- 2 cache, 3 tmp : 더 안 쓴다(데이터 정리 끝남)\n- 4 logs : 계속 쓴다. 다른 서버 설정이 /dev/vdb4 와 PARTUUID 로 가리킨다\n' > notice.txt''')

b.nt('더 안 쓰는 가운데 파티션을 지워 앞 파티션에 붙이기',
     f'`{D}/vdb.img` 의 파티션 정리 메모가 `{D}/notice.txt` 에 있습니다. 더 안 쓰는 파티션을 지우고, 그 자리를 모두 **app 파티션에 붙이세요**.\n\n'
     '- app 은 **시작 위치·UUID·이름·종류가 그대로**이고, 끝이 logs 바로 앞까지 와야 합니다(안의 파일시스템은 나중에 늘립니다).\n'
     '- logs 는 **4번 그대로**, 위치·크기·UUID 도 그대로입니다. 디스크 식별자도 바꾸지 않습니다.\n'
     '- 지운 파티션 항목은 남지 않아야 합니다.',
     '`sfdisk --delete 이미지 번호...` 는 지정한 항목만 지우고, GPT 에서는 남은 파티션 번호를 당기지 않습니다. '
     '앞 파티션의 끝만 옮기려면 `sfdisk -N 번호` 에 시작은 비우고 크기만 주세요(`, +` 는 바로 뒤 빈 공간을 다 쓰라는 뜻). 표를 새로 만들면 UUID 와 번호가 바뀝니다.',
     f"cd {D}; cat notice.txt; sfdisk -d vdb.img\n"
     "sfdisk --delete vdb.img 2 3\n"
     "echo ', +' | sfdisk -N 1 vdb.img\n"
     "sfdisk -d vdb.img\n\n"
     "# 실제 서버라면 지우기 전에 lsblk·findmnt 로 2·3 이 마운트·스왑·LVM 으로 쓰이지 않는지 확인하고, 바꾼 뒤 partx -u /dev/vdb 로 커널에 알린다\n"
     "# 그 다음 app 의 파일시스템을 늘린다(XFS 는 마운트한 채 xfs_growfs, ext4 는 resize2fs). 파티션은 시작이 그대로라 데이터가 남는다\n"
     "# 번호를 당겨 logs 가 2번이 되면 /dev/vdb4 를 가리키던 설정이 깨진다. MBR 에서도 sfdisk --delete 는 주 파티션 번호를 당기지 않는다",
     S2,
     [chk('logs 가 4번 그대로이고 디스크 식별자도 같다',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>/dev/null | grep "^vdb.img4 ")" = "$(grep "^vdb.img4 " /var/tmp/.lab_d2)" ] && '
          '[ "$(sfdisk -d vdb.img 2>/dev/null | grep "^label-id:")" = "$(grep "^label-id:" /var/tmp/.lab_d2)" ]'),
      chk('cache·tmp 항목이 없고 파티션이 app·logs 둘이다',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>/dev/null | grep "^vdb.img" | cut -d" " -f1 | tr "\\n" " ")" = "vdb.img1 vdb.img4 " ]'),
      chk('app 의 시작·종류·UUID·이름이 그대로이고 logs 바로 앞까지 온다',
          f'cd {D} && d=$(sfdisk -d vdb.img 2>/dev/null) && s4=$(echo "$d" | sed -n "s/^vdb.img4 : start= *\\([0-9]*\\),.*/\\1/p") && '
          'o=$(grep "^vdb.img1 " /var/tmp/.lab_d2) && n=$(echo "$d" | grep "^vdb.img1 ") && [ -n "$s4" ] && '
          '[ "$(echo "$n" | sed "s/size= *[0-9]*, //")" = "$(echo "$o" | sed "s/size= *[0-9]*, //")" ] && '
          'set -- $(echo "$n" | sed -n "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p") && [ $(($1 + $2)) = "$s4" ]')])

# 3 XFS 실시간 서브볼륨
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
m=$(echo 256 320 384 | cut -d' ' -f$((r % 3 + 1))); h=$(echo 1 2 3 | cut -d' ' -f$((r / 3 % 3 + 1))); e=$(echo 256 1024 4096 | cut -d' ' -f$((r / 9 % 3 + 1)))
truncate -s ${m}M ssd.img; truncate -s ${h}G hdd.img
printf '영상 보관 서버 디스크 구성\n- ssd.img (%sMiB, SSD): 메타데이터(디렉터리·inode)와 작은 파일\n- hdd.img (%sGiB, HDD): 큰 영상 파일의 데이터\n- 큰 파일 데이터는 HDD 에 %sKiB 단위로 할당한다\n- 사용자가 따로 지정하지 않아도 새 파일은 모두 HDD 쪽에 놓여야 한다\n- 이름표: media\n' $m $h $e > layout.txt
echo "$((m * 256)) $((h * 262144)) $((e * 1024))" > /var/tmp/.lab_rt3''')

b.nt('메타데이터는 SSD, 큰 파일 데이터는 HDD 에 두는 XFS 만들기',
     f'영상 보관 서버의 디스크 구성이 `{D}/layout.txt` 에 있습니다. XFS 는 데이터 영역과 별도로 **실시간(realtime) 서브볼륨**을 다른 장치에 둘 수 있습니다. '
     f'`{D}/ssd.img` 를 데이터 영역(메타데이터)으로, `{D}/hdd.img` 를 실시간 서브볼륨으로 하는 XFS 를 layout.txt 대로 만드세요.',
     '`mkfs.xfs -r rtdev=장치,extsize=크기` 가 실시간 서브볼륨을 붙입니다(장치 인자는 데이터 영역 쪽). 파일은 inode 에 실시간 표시가 있어야 실시간 서브볼륨에 놓이는데, '
     '`-d rtinherit=1` 로 만들면 루트 디렉터리에 그 표시가 붙어 새 파일이 물려받습니다. `xfs_info` 의 `realtime` 줄과 '
     '`xfs_db -r -c "inode 128" -c "p core.rtinherit"` 로 확인하세요.',
     f"cd {D}; cat layout.txt\n"
     "e=$(sed -n 's/.*HDD 에 \\([0-9]*\\)KiB 단위.*/\\1/p' layout.txt)\n"
     "mkfs.xfs -L media -d rtinherit=1 -r rtdev=hdd.img,extsize=${e}k ssd.img\n"
     "xfs_info ssd.img | grep -E '^data|^realtime'\n"
     "xfs_db -r -c 'inode 128' -c 'p core.rtinherit' ssd.img\n"
     "blkid -p hdd.img; echo rc=$?   # 실시간 장치에는 서명이 없다\n\n"
     "# 마운트할 때도 mount -o rtdev=/dev/sdc /dev/sdb /media 처럼 실시간 장치를 알려 줘야 하고, xfs_repair 도 -r 장치를 줘야 한다\n"
     "# 실시간 장치는 blkid 로 아무것도 안 보여 빈 디스크로 착각하기 쉽다. 디스크 목록에 용도를 적어 두고, 덮어쓰기 전에 xfs_info 의 realtime 줄을 본다\n"
     "# 이 버전(xfsprogs 5.13)에서는 실시간 서브볼륨과 reflink 를 함께 쓸 수 없어 mkfs.xfs 가 reflink 를 끈다",
     S3,
     [chk('ssd.img 가 데이터 영역이고 hdd.img 전체가 지정한 단위의 실시간 서브볼륨이다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_rt3) && i=$(xfs_info ssd.img 2>/dev/null) && '
          'echo "$i" | grep -q "^data *= *bsize=4096 *blocks=$1," && echo "$i" | grep -q "^realtime =external *extsz=$3 blocks=$2,"'),
      chk('새 파일이 실시간 서브볼륨에 놓이게(rtinherit) 만들었고 이름표가 media 다',
          f'cd {D} && [ "$(xfs_db -r -c "inode 128" -c "p core.rtinherit" ssd.img 2>/dev/null)" = "core.rtinherit = 1" ] && '
          '[ "$(xfs_admin -l ssd.img 2>/dev/null)" = "label = \\"media\\"" ]')])

# 4 스왑 파일 resume_offset
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
g=$(echo 600 700 900 | cut -d' ' -f$((r % 3 + 1))); z=$(echo 32 48 64 | cut -d' ' -f$((r / 3 % 3 + 1)))
mkdir -p /tmp/.seed4 && cd /tmp/.seed4 && rm -f * && head -c $((2000000 + r * 30)) /dev/urandom > log1 && head -c $((100000 + r * 40)) /dev/urandom > pad
dd if=/dev/zero of=sw bs=1M count=$z status=none && chmod 600 sw && mkswap sw >/dev/null && cp sw old && mkswap old >/dev/null 2>&1
printf '/ 0 0\nd--755 0 0\nhome d--755 0 0\n$\nvar d--755 0 0\nlog d--755 0 0\nlog1 ---644 0 0 %s/log1\n$\nbackup d--755 0 0\nswapfile.old ---600 0 0 %s/old\n$\nswap d--755 0 0\nhibernate.log ---644 0 0 %s/pad\nswapfile ---600 0 0 %s/sw\n$\n$\n' \
  "$PWD" "$PWD" "$PWD" "$PWD" > proto.txt
cd /srv/st && truncate -s ${g}M root.img && mkfs.xfs -q -p /tmp/.seed4/proto.txt root.img && rm -rf /tmp/.seed4
s=$(xfs_db -r -c 'path /var/swap/swapfile' -c bmap root.img | sed -n 's/^data offset 0 startblock [0-9]* (\([0-9]*\)\/\([0-9]*\)).*/\1 \2/p')
a=$(xfs_db -r -c "convert agno ${s% *} agbno ${s#* } daddr" root.img | sed -n 's/.*(\([0-9]*\)).*/\1/p')
echo "$((a / 8)) $(xfs_admin -u root.img | sed 's/^UUID = //')" > /var/tmp/.lab_res4
printf '노트북 루트 파일시스템: /srv/st/root.img (XFS, 이 실습에서는 이미지 파일. 실제로는 /dev/nvme0n1p2)\n스왑: /var/swap/swapfile (스왑 파티션 없음)\n/var/backup/swapfile.old 는 옛 스왑 파일의 사본이다\n' > notes.txt''')

b.nt('스왑 파일로 최대 절전 모드를 쓸 때 resume_offset 구하기',
     f'노트북의 루트 XFS(`{D}/root.img`) 안에 있는 스왑 파일 `/var/swap/swapfile` 로 최대 절전 모드(hibernate)를 쓰려 합니다(`{D}/notes.txt`). '
     '커널은 깨어날 때 파일시스템을 마운트하기 전이라 파일 이름을 모르므로, 스왑이 든 **장치**와 그 안에서 **스왑 파일이 시작하는 위치**를 커널 명령줄로 받습니다.\n\n'
     f'`{D}/cmdline.txt` 에 커널 명령줄에 붙일 `resume=UUID=<루트 파일시스템 UUID> resume_offset=<값>` 을 한 줄로 쓰세요. '
     'resume_offset 은 장치 처음부터 스왑 파일의 첫 블록까지를 **4096바이트(페이지) 단위**로 센 값입니다.',
     '마운트된 시스템이라면 `filefrag -v 스왑파일` 의 첫 physical_offset 을 씁니다. 여기서는 이미지라 `xfs_db -r` 로 봅니다: `path 경로` 로 파일을 고르고 `bmap` 으로 첫 블록을 봅니다. '
     '그런데 bmap 의 `startblock` 은 할당 그룹(AG) 번호를 비트로 붙인 값이라 그대로 쓰면 안 되고, 괄호 안의 `(AG/AG안블록)` 을 '
     '`convert agno A agbno B daddr` 로 바꾸면 512바이트 섹터 번호가 나옵니다. 사본(`swapfile.old`)과 헷갈리지 마세요.',
     f"cd {D}; cat notes.txt\n"
     "xfs_db -r -c 'path /var/swap/swapfile' -c bmap root.img     # 예: data offset 0 startblock 65560 (1/24) count 16384\n"
     "s=$(xfs_db -r -c 'path /var/swap/swapfile' -c bmap root.img | sed -n 's/.*startblock [0-9]* (\\([0-9]*\\)\\/\\([0-9]*\\)).*/\\1 \\2/p')\n"
     "set -- $s; d=$(xfs_db -r -c \"convert agno $1 agbno $2 daddr\" root.img | sed -n 's/.*(\\([0-9]*\\)).*/\\1/p')\n"
     "u=$(xfs_admin -u root.img | sed 's/^UUID = //')\n"
     "echo \"resume=UUID=$u resume_offset=$((d / 8))\" > cmdline.txt; cat cmdline.txt\n"
     "dd if=root.img bs=1 skip=$((d / 8 * 4096 + 4086)) count=10 2>/dev/null; echo   # 스왑 헤더 서명 SWAPSPACE2\n\n"
     "# daddr 는 512바이트 섹터라 8 로 나누면 4096바이트 단위가 된다. AG 크기가 2의 거듭제곱이 아니면 startblock 을 그대로 쓴 값은 엉뚱한 곳을 가리킨다\n"
     "# 스왑 파일은 한 조각(count 가 파일 전체)이어야 한다. 파일을 다시 만들거나 옮기면 위치가 바뀌니 resume_offset 도 다시 구한다\n"
     "# resume= 에는 스왑 파일이 든 파일시스템(파티션)의 UUID 를 쓴다. 스왑 파일 자체의 UUID 가 아니다. GRUB 이라면 GRUB_CMDLINE_LINUX 에 넣고, 배포판 방식대로 grub 설정과 (resume 을 initramfs 가 처리하는 경우) initramfs 를 다시 만든다",
     S4,
     [chk('resume_offset 이 /var/swap/swapfile 의 첫 블록 위치(4096바이트 단위)다',
          f'[ -f {D}/cmdline.txt ] && [ "$(wc -l < {D}/cmdline.txt)" -le 1 ] && '
          f'tr -s " \\t" "\\n\\n" < {D}/cmdline.txt | grep -qx "resume_offset=$(cut -d" " -f1 /var/tmp/.lab_res4)"'),
      chk('resume 이 루트 파일시스템의 UUID 를 가리킨다',
          f'[ -f {D}/cmdline.txt ] && tr -s " \\t" "\\n\\n" < {D}/cmdline.txt | grep -qix "resume=UUID=$(cut -d" " -f2 /var/tmp/.lab_res4)"')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat plan.txt

# 항목 배열은 1024바이트에서 시작한다. 부트로더가 있는 8192바이트 앞에서 끝나려면 항목은 56개까지다
echo $(((8192 - 1024) / 128))

sfdisk sd.img <<'EOF'
label: gpt
table-length: 56
size=64MiB, type=L, name=boot
type=L, name=rootfs
EOF
sfdisk -d sd.img

# 부트로더가 그대로인지 비교한다. 아무것도 나오지 않으면 같다
cmp -n $(stat -c %s bootloader.bin) -i 8192:0 sd.img bootloader.bin

# 기본(128개)으로 만들면 항목 배열이 1024~17407 바이트를 써서 부트로더 앞부분을 덮는다. 그 뒤 부트로더를 다시 쓰면 이번엔 주 GPT 항목이 깨져
# 도구가 'The primary GPT table is corrupt' 를 찍고 디스크 끝의 백업으로 읽는다. UEFI 사양은 항목 배열에 16KiB 이상을 잡게 하지만, 이런 보드는 UEFI 펌웨어가 아니고 sfdisk·fdisk·blkid 는 작은 배열도 그대로 읽는다
# 부트로더가 128KiB 위치에 오는 보드라면 기본 GPT 로도 겹치지 않는다. 보드 문서에서 부트로더 위치부터 확인한다''',
    3: EX + '''cd /srv/st
cat layout.txt

# -r 로 실시간 장치와 할당 단위를, -d rtinherit=1 로 새 파일이 그쪽에 놓이게 한다. 맨 뒤가 데이터 영역 장치다
mkfs.xfs -L media -d rtinherit=1 -r rtdev=hdd.img,extsize=256k ssd.img

xfs_info ssd.img
xfs_db -r -c 'inode 128' -c 'p core.rtinherit' ssd.img

# 마운트할 때도 mount -o rtdev=/dev/sdc /dev/sdb /media 처럼 실시간 장치를 알려 줘야 하고, xfs_repair 도 -r 장치를 줘야 한다
# 실시간 장치는 blkid 로 아무것도 안 보여 빈 디스크로 착각하기 쉽다. 디스크 목록에 용도를 적어 두고, 덮어쓰기 전에 xfs_info 의 realtime 줄을 본다
# 이 버전(xfsprogs 5.13)에서는 실시간 서브볼륨과 reflink 를 함께 쓸 수 없어 mkfs.xfs 가 reflink 를 끈다''',
    4: EX + '''cd /srv/st
cat notes.txt

# 스왑 파일의 첫 블록을 본다. startblock 66183 (1/647) 이면 AG 1 의 647번 블록이다
xfs_db -r -c 'path /var/swap/swapfile' -c bmap root.img

# 디스크 처음부터 센 512바이트 섹터 번호로 바꾼다. 괄호 안이 10진수다
xfs_db -r -c 'convert agno 1 agbno 647 daddr' root.img

# 섹터 8개가 4096바이트다. 섹터 번호가 363576 이면 이렇다
echo $((363576 / 8))

# 루트 파일시스템의 UUID 를 보고 한 줄로 적는다
xfs_admin -u root.img
echo "resume=UUID=240b369a-7b85-4d63-b204-3680ee71a517 resume_offset=45447" > cmdline.txt

# daddr 는 512바이트 섹터라 8 로 나누면 4096바이트 단위가 된다. AG 크기가 2의 거듭제곱이 아니면 startblock 을 그대로 쓴 값은 엉뚱한 곳을 가리킨다
# 스왑 파일은 한 조각(count 가 파일 전체)이어야 한다. 파일을 다시 만들거나 옮기면 위치가 바뀌니 resume_offset 도 다시 구한다
# resume= 에는 스왑 파일이 든 파일시스템(파티션)의 UUID 를 쓴다. 스왑 파일 자체의 UUID 가 아니다. GRUB 이라면 GRUB_CMDLINE_LINUX 에 넣고, 배포판 방식대로 grub 설정과 (resume 을 initramfs 가 처리하는 경우) initramfs 를 다시 만든다''',
})

if __name__ == '__main__':
    preview(b)
