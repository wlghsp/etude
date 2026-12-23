# 세트 1282: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 11 — 1271 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 약 33.5%.
# 비교한 세트: 1006(같은 UUID 스왑·wipefs 읽기·-b 백업·되살리기), 1017, 1037(정렬 찾기·덤프로 되살리기·늘리기·식별자), 1038(xfs_repair -n·고치기),
#   1044(blkid -O·종류와 내용 어긋남), 1048(metadump·xfs_db), 1049(MBR 논리·부팅 표시·55AA 되살리기·MBR→GPT), 1107(백업으로 되살리기·늘리기),
#   1113(주 슈퍼블록이 깨진 XFS 를 사본 남기고 고치기·--move-data), 1122(part-attrs), 1126(--wipe-partitions·외부 로그), 1133(주 GPT 를 백업 GPT 로),
#   1141, 1148(하이브리드 MBR·파티션보다 커진 XFS·dblocks), 1258(발견 가능 종류·가운데 틈·확장 파티션), 1271(swsuspend·meta_uuid·큰 디스크로 표 옮기기),
#   1108(qcow2 --shrink, 파티션 없음), 1269(가상화, qcow2 늘리기), 퀴즈 451~458, 579.
#   grep(new_sets·migrations·02 스냅숏): 'wipefs -o'·'wipefs -t'(퀴즈 453 해설만), ambivalent, xfs_logprint, 'xfs_repair -L'(1038 은 -L 레이블 mkfs 뿐,
#   455 퀴즈만), '더 작은 디스크', testdisk·서명으로 파티션 표 다시 세우기 — 실습 0건.
#   겹치지 않게: 1번은 dd conv=sparse 로 통째 디스크에 쓴 뒤 남은 옛 파티션 표 서명만 wipefs -o/-t 로 골라 지운다(1006 은 시그니처 전부 지우기·되살리기,
#   1126 은 새로 나눌 때 파티션 안 옛 서명). 2번은 더 작은 디스크로 옮기며 마지막 스왑 파티션을 줄인다(1271 은 더 큰 디스크, 1108 은 파티션 없는 qcow2).
#   3번은 덤프·백업 GPT 없이 MBR 을 파일시스템 서명과 fstab 의 PARTUUID 로 다시 세운다(1037·1107 은 덤프, 1133 은 백업 GPT, 1049 는 55AA 만).
#   4번은 로그 머리를 못 찾는 XFS 를 사본을 남기고 -L 로 고친다(1113 은 주 슈퍼블록 손상, 1038 은 inode 손상으로 둘 다 -L 이 필요 없다).
# 샌드박스 linux(etude-linux, util-linux 2.37.2·xfsprogs 5.13·e2fsprogs, python3 있음, mdadm·parted·sgdisk 없음). 마운트·losetup·swapon 은 못 하므로
#   이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-e, 2026-12-15): ext4·스왑 이미지는 앞 1024바이트가 0 이라 dd bs=512 conv=sparse 로 옛 파티션 디스크에 쓰면 0 섹터의 MBR/보호 MBR 이
#   남는다. 그때 blkid -p 는 TYPE 과 함께 PTTYPE 을 보이고, sfdisk -d 는 옛 표를 그대로 찍는다(GPT 면 "The primary GPT table is corrupt, but the backup
#   appears OK" 를 찍고 디스크 끝 백업을 쓴다). wipefs 는 서명 위치를 0x1fe(dos/PMBR)·디스크 끝 - 512(gpt) 로 보여 주고, 일반 파일에서는
#   "ignoring nested ... partition table on non-whole disk device" 로 -f 없이 지우지 않는다. -f -o 로 둘을 지우면 sfdisk 가 표를 못 찾고 ext4 는 e2fsck -fn 0.
#   mkfs.xfs·mkswap·mkfs.ext4 로 직접 만들면 옛 서명을 지우므로 이 사고는 conv=sparse 같은 0 건너뛰기 복사에서 생긴다.
#   sfdisk -d 덤프를 그대로 더 작은 디스크에 넣으면 "Last LBA specified by script is out of range" 로 표를 쓰지 않는다. 옛 디스크 앞부분만 dd 로 잘라
#   넣으면 백업 GPT 가 없어 sfdisk 가 보호 MBR(type ee)만 dos 로 보인다. last-lba 와 마지막 파티션 size 를 빼고 넣으면 새 디스크 끝 - 34 까지 쓴다.
#   mkswap 2.37 은 오프셋 옵션이 없어 파티션 크기의 임시 파일에 -U -L 로 만든 뒤 dd 로 넣는다(헤더 1028 바이트의 last_page = 쪽 수 - 1).
#   blkid -p -O 로 1MiB 마다 훑으면 XFS 는 할당 그룹 첫머리의 슈퍼블록 사본도 같은 UUID·LABEL 의 xfs 로 잡힌다. xfs_db 는 4KiB 사본은 못 읽고
#   32KiB 사본은 경고("data size check failed")를 찍고도 sb 0 의 dblocks·blocksize 를 보여 준다.
#   XFS 로그 첫머리(xfs_logprint -t 의 daddr)를 무작위 바이트로 덮으면 xfs_repair -n 은 "cannot find log head/tail" 로 1, xfs_repair 는
#   "The log head and/or tail cannot be discovered. Attempt to mount the filesystem to replay the log or use the -L option" 으로 2 를 내고 멈춘다.
#   xfs_repair -L 은 로그를 새로 쓰고 끝나며 그 뒤 -n 0, xfs_logprint 는 state <CLEAN>, 루트의 파일은 그대로였다.
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1282, '옛 파티션 표와 더 작은 디스크로 옮기기: 통째 디스크 아래 남은 옛 파티션 표, 더 작은 디스크로 옮기며 스왑 줄이기, 지워진 MBR 을 서명으로 다시 세우기, 로그를 못 읽는 XFS',
               '이미지 파일로 디스크 도구를 다룹니다. 0 을 건너뛰는 복사 뒤에 남은 옛 파티션 표 서명만 골라 지우고, 더 작은 새 디스크로 옮기며 마지막 스왑 파티션을 줄이고, '
               '백업 없이 지워진 MBR 을 파티션 안 서명과 fstab 으로 다시 세우고, 로그를 읽을 수 없는 XFS 를 사본을 남긴 뒤 로그를 비워 고칩니다.',
               'linux', '스토리지', 71, 0, '🧹',
               [{"title": "wipefs(8): -o, -t, -f", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"},
                {"title": "sfdisk(8): --dump, script header", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "blkid(8): -p, -O offset", "url": "https://man7.org/linux/man-pages/man8/blkid.8.html"},
                {"title": "mkswap(8): -U, -L", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"},
                {"title": "xfs_repair(8): -L", "url": "https://man7.org/linux/man-pages/man8/xfs_repair.8.html"},
                {"title": "xfs_logprint(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_logprint.8.html"}], 1282)
b.use_case = '0 을 건너뛴 복사 뒤 남은 옛 파티션 표를 골라 지우고, 작은 디스크로 옮기며 스왑을 줄이고, 지워진 MBR 을 서명으로 되세우고, 로그가 깨진 XFS 를 고칠 수 있어요.'

# 1 통째 디스크 아래 남은 옛 파티션 표
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
pt=$(echo gpt dos | cut -d' ' -f$((r % 2 + 1))); ft=$(echo ext4 swap | cut -d' ' -f$((r / 2 % 2 + 1)))
g=$((1 + r / 4 % 2)); s=$((256 + r / 8 % 4 * 128)); l=$(echo backup scratch archive spool | cut -d' ' -f$((r / 32 % 4 + 1)))$((r % 90 + 10))
truncate -s ${g}G disk.img
printf 'label: %s\nsize=200MiB, type=L\nsize=%dMiB, type=S\ntype=L\n' $pt $((r / 128 % 3 * 128 + 256)) | sfdisk -q disk.img
w=$(mktemp -d); truncate -s ${s}M $w/new.img
if [ $ft = ext4 ]; then mkfs.ext4 -q -F -L $l $w/new.img; else mkswap -L $l $w/new.img >/dev/null 2>&1; fi
dd if=$w/new.img of=disk.img bs=512 conv=sparse,notrunc status=none; rm -rf $w
u=$(blkid -p -s UUID -o value disk.img)
echo "$ft $u $l $s" > /var/tmp/.lab_f1
tail -c +1025 disk.img | head -c $((s * 1048576 - 1024)) | md5sum | cut -d' ' -f1 > /var/tmp/.lab_m1
if [ $ft = ext4 ]; then echo "UUID=$u /srv/$l ext4 defaults 0 2"; else echo "UUID=$u none swap sw 0 0"; fi > fstab
c=mkfs.ext4; [ $ft = swap ] && c=mkswap
printf '%s\n' "# 예전에 파티션을 나눠 쓰던 디스크를 통째로 다시 쓰기로 했다" "\$ $c -L $l new.img      # ${s}MiB 이미지를 따로 만들었다" \
  '$ dd if=new.img of=/srv/st/disk.img bs=512 conv=sparse,notrunc' > history.txt
[ "$(wipefs -p -i disk.img | wc -l)" -ge 2 ] || echo 'setup: 옛 서명이 남지 않음' >&2''')

b.nt('디스크 통째로 쓴 파일시스템 아래 남은 옛 파티션 표 서명 지우기',
     f'`{D}/disk.img` 는 예전에 파티션을 나눠 쓰던 디스크입니다. 작업자가 디스크를 통째로 쓰는 새 파일시스템(또는 스왑) 이미지를 `dd ... conv=sparse` 로 '
     f'덮어썼습니다(`{D}/history.txt`, `{D}/fstab`). `conv=sparse` 는 0 으로만 된 블록을 쓰지 않고 건너뛰어서, 새 이미지에서 0 인 자리에는 옛 디스크 내용이 그대로 남습니다. '
     '그래서 지금 `sfdisk`·`blkid` 가 아직 옛 파티션 표를 봅니다.\n\n'
     '- 디스크 통째의 새 파일시스템(스왑) 서명만 남기고 **옛 파티션 표 서명을 모두 지우세요**. `wipefs disk.img` 에 서명이 하나만 보이고 sfdisk 가 파티션 표를 찾지 못해야 합니다.\n'
     '- 새 파일시스템(스왑)은 fstab 의 **UUID·레이블과 내용 그대로**여야 합니다. 다시 만들지 마세요.',
     '`wipefs 파일` 은 서명마다 종류(TYPE)와 위치(OFFSET)를 보여 줍니다. `wipefs -o 위치` 는 그 위치의 서명 하나만, `wipefs -t 종류` 는 그 종류만 지웁니다. '
     '`-a` 만 주면 새 파일시스템 서명까지 지웁니다. 일반 파일 안의 파티션 표는 `-f` 를 붙여야 지워집니다. GPT 는 디스크 끝에도 백업 헤더가 있습니다.',
     f"cd {D}; cat history.txt fstab\n"
     "wipefs disk.img; sfdisk -d disk.img; blkid -p disk.img\n"
     "for o in $(wipefs -p -i disk.img | awk -F, '$4 != \"ext4\" && $4 != \"swap\" {print $1}'); do wipefs -f -o $o disk.img; done\n"
     "wipefs disk.img; sfdisk -d disk.img; blkid -p disk.img\n\n"
     "# wipefs -p 의 칸은 위치,UUID,레이블,종류 다. 종류로 고르는 대신 wipefs -f -t dos,gpt,PMBR disk.img 도 된다\n"
     "# 옛 표가 남아 있으면 파티션 도구가 옛 파티션을 보여 주고, 누가 그 파티션에 mkfs 를 하면 새 파일시스템 한가운데를 덮는다\n"
     "# mkfs·mkswap 으로 직접 만들면 옛 서명을 지운다. 0 을 건너뛰는 복사(dd conv=sparse 등)로 쓴 디스크는 wipefs 로 한 번 더 본다",
     S1,
     [chk('옛 파티션 표 서명이 남아 있지 않다',
          f'cd {D} && [ "$(wipefs -p -i disk.img 2>/dev/null | wc -l)" = 1 ] && ! sfdisk -d disk.img >/dev/null 2>&1 && ! blkid -p -o export disk.img 2>/dev/null | grep -q "^PTTYPE="'),
      chk('새 파일시스템(스왑)의 종류·UUID·레이블이 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_f1 ] && read t u l s < /var/tmp/.lab_f1 && '
          '[ "$(blkid -p -s TYPE -o value disk.img 2>/dev/null) $(blkid -p -s UUID -o value disk.img 2>/dev/null) $(blkid -p -s LABEL -o value disk.img 2>/dev/null)" = "$t $u $l" ]'),
      chk('새 파일시스템(스왑)의 내용이 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_f1 ] && read t u l s < /var/tmp/.lab_f1 && '
          '[ "$(tail -c +1025 disk.img | head -c $((s * 1048576 - 1024)) | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_m1)" ] && '
          '{ [ $t != ext4 ] || e2fsck -fn disk.img >/dev/null 2>&1; }')])

# 2 더 작은 디스크로 옮기며 스왑 줄이기
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
a=$((320 + r % 5 * 64)); og=$((3 + r / 5 % 3)); n=$(echo 1536 2048 2560 | cut -d' ' -f$((r / 15 % 3 + 1)))
xl=data$((r % 90 + 10)); sl=swap$((r / 7 % 90 + 10))
truncate -s ${og}G old.img; truncate -s ${n}M new.img
printf 'label: gpt\nsize=%dMiB, type=L, name=data\ntype=S, name=swap\n' $a | sfdisk -q old.img
set -- $(sfdisk -d old.img | sed -n 's/^old.img[12] : start= *\([0-9]*\), size= *\([0-9]*\),.*/\1 \2/p')
w=$(mktemp -d)
for i in 1 2 3; do head -c $(( (r / (i + 3)) % 200 + 50 ))K /dev/urandom > $w/f$i; done
{ echo /dev/null; echo 0 0; echo 'd--755 0 0'; for i in 1 2 3; do echo "report$i.dat ---644 0 0 $w/f$i"; done; echo '$'; } > $w/proto
truncate -s $(($2 * 512)) $w/x; mkfs.xfs -q -L $xl -p $w/proto $w/x
dd if=$w/x of=old.img bs=1M oflag=seek_bytes seek=$(($1 * 512)) conv=sparse,notrunc status=none
truncate -s $(($4 * 512)) $w/s; mkswap -L $sl $w/s >/dev/null 2>&1
dd if=$w/s of=old.img bs=1M oflag=seek_bytes seek=$(($3 * 512)) conv=sparse,notrunc status=none
md5sum $w/x | cut -d' ' -f1 > /var/tmp/.lab_x2; rm -rf $w
echo "$1 $2 $3 $n" > /var/tmp/.lab_p2
sfdisk -d old.img > /var/tmp/.lab_d2
md5sum old.img | cut -d' ' -f1 > /var/tmp/.lab_o2
blkid -p -O $(($3 * 512)) -o export old.img | grep -E '^(UUID|LABEL)=' > /var/tmp/.lab_s2
printf 'UUID=%s /data xfs defaults 0 0\nUUID=%s none swap sw 0 0\n' $(blkid -p -O $(($1 * 512)) -s UUID -o value old.img) $(sed -n 's/^UUID=//p' /var/tmp/.lab_s2) > fstab
printf '옛 디스크: old.img (%sGiB, 옮긴 뒤 반납)\n새 디스크: new.img (%sMiB, 이미 받은 빈 디스크 — 크기는 바꿀 수 없다)\n/data(XFS)는 그대로 옮기고, 스왑은 새 디스크의 남는 공간을 전부 쓴다.\n' $og $n > move.txt''')

b.nt('더 작은 새 디스크로 옮기며 마지막 스왑 파티션 줄이기',
     f'`{D}/old.img`(GPT, 1번 data=XFS, 2번 swap)를 더 작은 새 디스크 `{D}/new.img` 로 옮깁니다(`{D}/move.txt`, `{D}/fstab`). '
     'data 파티션은 새 디스크에 들어가지만, 디스크 끝까지 잡힌 스왑 파티션은 그대로는 들어가지 않습니다.\n\n'
     '- new.img 의 **파일 크기는 바꾸지 마세요**. 새 디스크의 GPT 는 new.img 크기에 맞아야 합니다(끝의 백업 GPT·`last-lba`).\n'
     '- 파티션 1(data): old.img 와 **시작·크기·종류·이름이 같고**, 안의 XFS 가 그대로 옮겨져야 합니다.\n'
     '- 파티션 2(swap): old.img 와 **같은 자리에서 시작해 새 디스크 끝까지** 쓰고, 종류·이름은 그대로입니다. 그 안의 스왑은 fstab 과 같은 **UUID·레이블**이고 크기가 새 파티션에 맞아야 합니다.\n'
     '- old.img 는 바꾸지 마세요.',
     '`sfdisk -d old.img` 덤프를 그대로 넣으면 `last-lba:` 가 새 디스크 범위를 벗어나 거부됩니다. 이 줄과 마지막 파티션의 `size=` 를 빼면 sfdisk 가 새 디스크 끝까지 잡습니다. '
     '옛 디스크 앞부분만 dd 로 잘라 넣으면 백업 GPT 가 없는 디스크가 됩니다. 데이터는 파티션 범위만 dd 로 옮기세요(`iflag=skip_bytes,count_bytes`, `oflag=seek_bytes` 로 바이트 단위). '
     '스왑은 내용을 옮길 필요가 없으니 새 크기로 `mkswap -U UUID -L 레이블` 하면 됩니다. 루프 장치가 없으니 파티션 크기의 임시 파일에 만든 뒤 dd 로 그 자리에 넣습니다.',
     f"cd {D}; cat move.txt fstab; sfdisk -d old.img\n"
     "sfdisk -d old.img | grep -v -e '^last-lba:' -e '^device:' | sed '/^old.img2 /s/ size= *[0-9]*,//' > /tmp/new.layout\n"
     "cat /tmp/new.layout; sfdisk new.img < /tmp/new.layout\n"
     "set -- $(sfdisk -d old.img | sed -n 's/^old.img1 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p')\n"
     "dd if=old.img of=new.img bs=1M iflag=skip_bytes,count_bytes oflag=seek_bytes skip=$(($1 * 512)) seek=$(($1 * 512)) count=$(($2 * 512)) conv=sparse,notrunc\n"
     "o=$(sfdisk -d old.img | sed -n 's/^old.img2 : start= *\\([0-9]*\\),.*/\\1/p')\n"
     "u=$(blkid -p -O $((o * 512)) -s UUID -o value old.img); l=$(blkid -p -O $((o * 512)) -s LABEL -o value old.img)\n"
     "set -- $(sfdisk -d new.img | sed -n 's/^new.img2 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p')\n"
     "t=$(mktemp); truncate -s $(($2 * 512)) $t; mkswap -U $u -L $l $t\n"
     "dd if=$t of=new.img bs=1M oflag=seek_bytes seek=$(($1 * 512)) conv=sparse,notrunc; rm -f $t\n"
     "sfdisk -d new.img; blkid -p -O $(($1 * 512)) new.img\n\n"
     "# 덤프의 label-id·uuid= 는 그대로 옮겼다. 옛 디스크를 반납하기 전 두 디스크를 한 서버에 같이 붙여 둔다면 겹치지 않게 새로 받는다(1271 참고)\n"
     "# 실제 디스크에서는 데이터 파티션을 dd 대신 파일시스템 단위로 옮겨도 된다. XFS 는 줄일 수 없어서 data 파티션 크기는 그대로 둔다\n"
     "# 스왑의 UUID 를 지키면 fstab·resume= 같은 설정을 고칠 필요가 없다",
     S2,
     [chk('new.img 크기는 그대로이고 GPT 가 새 디스크 끝에 맞다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read a b c n < /var/tmp/.lab_p2 && [ "$(stat -c %s new.img)" = $((n * 1048576)) ] && '
          'e=$(sfdisk -d new.img 2>&1 >/dev/null) && [ -z "$e" ] && sfdisk -d new.img | grep -q "^label: gpt" && '
          '[ "$(sfdisk -d new.img | sed -n "s/^last-lba: //p")" = $((n * 2048 - 34)) ]'),
      chk('파티션 1 은 old.img 와 시작·크기·종류·이름이 같고 XFS 가 그대로 옮겨졌다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read a b c n < /var/tmp/.lab_p2 && '
          '[ "$(sfdisk -d new.img 2>/dev/null | grep "^new.img1 " | sed "s/^new.img1//; s/, uuid=[^,]*//")" = "$(grep "^old.img1 " /var/tmp/.lab_d2 | sed "s/^old.img1//; s/, uuid=[^,]*//")" ] && '
          '[ "$(dd if=new.img bs=1M iflag=skip_bytes,count_bytes skip=$((a * 512)) count=$((b * 512)) status=none | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_x2)" ]'),
      chk('파티션 2 는 같은 자리에서 시작해 새 디스크 끝까지 쓰고 종류·이름이 swap 이다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read a b c n < /var/tmp/.lab_p2 && x=$(sfdisk -d new.img 2>/dev/null | grep "^new.img2 ") && '
          '[ "$(sfdisk -d new.img | grep -c "^new.img")" = 2 ] && '
          'st=$(echo "$x" | sed -n "s/.*start= *\\([0-9]*\\),.*/\\1/p") && sz=$(echo "$x" | sed -n "s/.*size= *\\([0-9]*\\),.*/\\1/p") && '
          '[ "$st" = "$c" ] && [ $((st + sz - 1)) -ge $((n * 2048 - 34 - 2048)) ] && echo "$x" | grep -q "type=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F" && echo "$x" | grep -q "name=\\"swap\\""'),
      chk('파티션 2 의 스왑이 fstab 과 같은 UUID·레이블이고 크기가 파티션에 맞다',
          f'cd {D} && x=$(sfdisk -d new.img 2>/dev/null | grep "^new.img2 ") && st=$(echo "$x" | sed -n "s/.*start= *\\([0-9]*\\),.*/\\1/p") && '
          'sz=$(echo "$x" | sed -n "s/.*size= *\\([0-9]*\\),.*/\\1/p") && [ -n "$st" ] && [ "$(blkid -p -O $((st * 512)) -s TYPE -o value new.img 2>/dev/null)" = swap ] && '
          '[ "$(blkid -p -O $((st * 512)) -o export new.img 2>/dev/null | grep -E "^(UUID|LABEL)=" | sort)" = "$(sort /var/tmp/.lab_s2)" ] && '
          '[ "$(od -An -tu4 -j $((st * 512 + 1028)) -N4 new.img | tr -d " ")" = $((sz / 8 - 1)) ]'),
      chk('old.img 는 그대로다', f'cd {D} && [ -s /var/tmp/.lab_d2 ] && [ "$(sfdisk -d old.img 2>/dev/null)" = "$(cat /var/tmp/.lab_d2)" ] && [ "$(md5sum old.img | cut -c1-32)" = "$(cat /var/tmp/.lab_o2)" ]')])

# 3 지워진 MBR 을 서명으로 다시 세우기
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
id=$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
o=$(echo xsx sxx xxs | cut -d' ' -f$((r % 3 + 1))); truncate -s 2G disk.img
w=$(mktemp -d); s=$((2048 + r / 3 % 4 * 2048)); i=1; nx=0; : > /var/tmp/.lab_p3
for t in $(echo $o | sed 's/./& /g'); do
  if [ $t = x ]; then nx=$((nx + 1)); m=$((320 + (r / (i + 11)) % 4 * 32)); l=$(echo srv data | cut -d' ' -f$nx)
    truncate -s ${m}M $w/p; mkfs.xfs -q -L $l $w/p; ty=83; mp=/$l; fs=xfs
  else m=$((64 + (r / (i + 5)) % 4 * 64)); l=swap; truncate -s ${m}M $w/p; mkswap -L $l $w/p >/dev/null 2>&1; ty=82; mp=none; fs=swap; fi
  dd if=$w/p of=disk.img bs=1M oflag=seek_bytes seek=$((s * 512)) conv=sparse,notrunc status=none; rm -f $w/p
  echo "$i $s $((m * 2048)) $ty $(blkid -p -O $((s * 512)) -s UUID -o value disk.img)" >> /var/tmp/.lab_p3
  printf 'PARTUUID=%s-%02d %s %s defaults 0 0\n' $id $i $mp $fs >> fstab
  s=$((s + m * 2048 + (r / (i + 2)) % 3 * 2048)); i=$((i + 1))
done; rm -rf $w
awk '{print "start=" $2 ", size=" $3 ", type=" $4}' /var/tmp/.lab_p3 | sed "1i label: dos\nlabel-id: 0x$id" | sfdisk -q disk.img 2>/dev/null
[ "$(sfdisk -d disk.img | grep -c '^disk.img')" = 3 ] || echo 'setup: 파티션 표 실패' >&2
echo $id > /var/tmp/.lab_i3
dd if=/dev/zero of=disk.img bs=512 count=1 conv=notrunc status=none
while read n st sz ty u; do dd if=disk.img bs=1M iflag=skip_bytes,count_bytes skip=$((st * 512)) count=1048576 status=none | md5sum | cut -d' ' -f1; done < /var/tmp/.lab_p3 > /var/tmp/.lab_m3
printf '어제 작업자가 dd 의 of= 를 잘못 적어 disk.img 의 첫 섹터(MBR)를 0 으로 덮었다.\n파티션 표 덤프나 백업은 없다. 파티션 안의 데이터는 건드리지 않았다.\n파티션은 디스크 앞쪽부터 1, 2, 3 번이었고, 모두 1MiB 경계에서 시작했다. 서버의 fstab 은 fstab 파일 그대로다.\n' > incident.txt''')

b.nt('백업 없이 지워진 MBR 파티션 표를 파일시스템 서명으로 다시 세우기',
     f'`{D}/disk.img` 의 첫 섹터(MBR)가 0 으로 덮여 파티션 표가 사라졌습니다(`{D}/incident.txt`). 덤프도 백업도 없고, 단서는 파티션 안에 남은 서명과 `{D}/fstab` 뿐입니다.\n\n'
     '- 원래처럼 **MBR(dos) 파티션 표**를 다시 쓰세요. 파티션 1~3 은 디스크 앞쪽부터 차례이고 각각 **원래 시작 위치**에서 시작해야 합니다.\n'
     '- 각 파티션은 그 안의 파일시스템(스왑) **전체를 담되 다음 파티션과 겹치지 않아야** 하고, 종류는 내용에 맞아야 합니다(XFS 는 `83`, 스왑은 `82`).\n'
     '- fstab 의 `PARTUUID=` 가 그대로 맞게 **디스크 식별자**도 되살리세요.\n'
     '- 파티션 안의 내용은 바꾸지 마세요.',
     '`blkid -p -O 바이트위치 disk.img` 는 그 위치에서 시작하는 서명을 보여 줍니다. 1MiB(2048 섹터)마다 훑으세요. XFS 는 할당 그룹마다 슈퍼블록 사본이 있어 '
     '같은 UUID 가 여러 위치에서 잡힙니다. 처음 나온 곳이 시작이고, 크기만큼 건너뛰고 다음을 찾습니다. XFS 크기는 슈퍼블록의 `dblocks × blocksize` 입니다. '
     'xfs_db 는 오프셋을 받지 않으니 시작에서 32KiB 를 dd 로 떼어 `xfs_db -r -c "sb 0" -c "p dblocks blocksize" 사본` 으로 읽습니다(크기 경고는 무시). '
     '스왑 크기는 헤더 1028 바이트 자리의 4바이트(`od -An -tu4 -j 위치 -N4`) last_page 에 1 을 더한 쪽 수 × 4KiB 입니다. '
     'MBR 의 PARTUUID 는 `디스크식별자-파티션번호` 꼴이고, sfdisk 스크립트의 머리줄 `label-id: 0x...` 로 디스크 식별자를 줍니다.',
     f"cd {D}; cat incident.txt fstab\n"
     "n=$(($(stat -c %s disk.img) / 512)); s=2048; : > /tmp/found\n"
     "while [ $s -lt $n ]; do\n"
     "  t=$(blkid -p -O $((s * 512)) -s TYPE -o value disk.img 2>/dev/null); z=0\n"
     "  case \"$t\" in\n"
     "    xfs) dd if=disk.img of=/tmp/sb bs=512 skip=$s count=64 status=none\n"
     "         z=$(( $(xfs_db -r -c 'sb 0' -c 'p dblocks' /tmp/sb 2>/dev/null | sed 's/.*= //') * $(xfs_db -r -c 'sb 0' -c 'p blocksize' /tmp/sb 2>/dev/null | sed 's/.*= //') / 512 ))\n"
     "         echo \"start=$s, size=$z, type=83\" >> /tmp/found ;;\n"
     "    swap) z=$(( ($(od -An -tu4 -j $((s * 512 + 1028)) -N4 disk.img) + 1) * 8 ))\n"
     "         echo \"start=$s, size=$z, type=82\" >> /tmp/found ;;\n"
     "  esac\n"
     "  [ $z = 0 ] && z=2048; s=$(( (s + z + 2047) / 2048 * 2048 ))\n"
     "done\n"
     "cat /tmp/found\n"
     "{ echo 'label: dos'; echo \"label-id: 0x$(sed -n '1s/^PARTUUID=\\([0-9a-f]*\\)-.*/\\1/p' fstab)\"; cat /tmp/found; } | sfdisk disk.img\n"
     "sfdisk -d disk.img\n\n"
     "# 크기를 보지 않고 서명이 보이는 곳마다 파티션을 세우면 XFS 의 슈퍼블록 사본 자리에 엉뚱한 파티션이 생긴다\n"
     "# 처음부터 sfdisk -d 덤프를 디스크 밖에 남겨 두면 이런 일이 sfdisk 한 번으로 끝난다(1037·1107)\n"
     "# GPT 였다면 디스크 끝의 백업 GPT 로 먼저 고친다(1133)",
     S3,
     [chk('dos 파티션 표이고 디스크 식별자가 fstab 의 PARTUUID 와 맞다',
          f'cd {D} && [ -s /var/tmp/.lab_i3 ] && d=$(sfdisk -d disk.img 2>/dev/null) && echo "$d" | grep -q "^label: dos" && '
          '[ "$(echo "$d" | sed -n "s/^label-id: 0x//p")" = "$(cat /var/tmp/.lab_i3)" ]'),
      chk('파티션 1~3 이 원래 시작 위치에 있고 종류가 내용에 맞다',
          f'cd {D} && [ -s /var/tmp/.lab_p3 ] && [ "$(sfdisk -d disk.img 2>/dev/null | grep -c "^disk.img")" = 3 ] && '
          'while read i st sz ty u; do x=$(sfdisk -d disk.img | grep "^disk.img$i ") && echo "$x" | grep -q "start= *$st," && echo "$x" | grep -q "type=$ty$" || exit 1; done < /var/tmp/.lab_p3'),
      chk('파티션마다 안의 파일시스템(스왑)을 다 담고 서로 겹치지 않는다',
          f'cd {D} && [ -s /var/tmp/.lab_p3 ] && n=$(($(stat -c %s disk.img) / 512)) && '
          'sfdisk -d disk.img 2>/dev/null | sed -n "s/^disk.img[0-9] : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p" > /tmp/.c3 && '
          'paste -d" " /var/tmp/.lab_p3 /tmp/.c3 | while read i st sz ty u a z; do [ "$a" = "$st" ] && [ "$z" -ge "$sz" ] || exit 1; done && '
          'awk -v n=$n \'NR > 1 && $1 < pe {exit 1} {pe = $1 + $2} END {if (pe > n) exit 1}\' /tmp/.c3'),
      chk('파티션 안의 내용은 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_m3 ] && paste -d" " /var/tmp/.lab_p3 /var/tmp/.lab_m3 | while read i st sz ty u m; do '
          '[ "$(dd if=disk.img bs=1M iflag=skip_bytes,count_bytes skip=$((st * 512)) count=1048576 status=none | md5sum | cut -d" " -f1)" = "$m" ] && '
          '[ "$(blkid -p -O $((st * 512)) -s UUID -o value disk.img 2>/dev/null)" = "$u" ] || exit 1; done')])

# 4 로그를 못 읽는 XFS
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
l=vol$((r % 900 + 100)); z=$((320 + r % 4 * 64)); w=$(mktemp -d)
{ echo /dev/null; echo 0 0; echo 'd--755 0 0'; } > $w/proto
for f in orders invoices ledger audit; do head -c $(( (r / ${#f}) % 300 + 20 ))K /dev/urandom > $w/$f; echo "$f.db ---644 0 0 $w/$f" >> $w/proto; done; echo '$' >> $w/proto
truncate -s ${z}M vol.img; mkfs.xfs -q -L $l -p $w/proto vol.img; rm -rf $w
d=$(xfs_logprint -t vol.img 2>/dev/null | sed -n 's/.*daddr: *\([0-9]*\).*/\1/p')
head -c $(( (r % 8 + 4) * 32768 )) /dev/urandom | dd of=vol.img bs=512 seek=$d conv=notrunc status=none
xfs_db -r -c 'ls /' vol.img 2>/dev/null | awk '$3 == "regular" {print $(NF-1)}' | sort > /var/tmp/.lab_n4
echo "$(xfs_admin -u vol.img | sed 's/^UUID = //') $l" > /var/tmp/.lab_u4
md5sum vol.img | cut -d' ' -f1 > /var/tmp/.lab_m4
xfs_repair -n vol.img >/dev/null 2>&1 && echo 'setup: 로그가 깨지지 않음' >&2
printf '새벽에 저장 장치가 갑자기 꺼진 뒤 vol.img(%s) 를 마운트하지 못했다. 마운트로 로그를 재생해 보는 것도 실패했다.\n이 실습 환경에서는 마운트를 할 수 없다. 장부 파일(*.db)은 이 볼륨에 있다.\n' $l > ticket.txt''')

b.nt('로그를 읽을 수 없는 XFS 를 사본을 남기고 로그를 비워 고치기',
     f'`{D}/vol.img` 는 갑자기 전원이 나간 뒤 마운트되지 않는 XFS 입니다(`{D}/ticket.txt`). 마운트로 로그를 재생하는 방법은 이미 실패했습니다. '
     '`xfs_repair -n` 으로 상태를 보고, 그냥 `xfs_repair` 를 돌리면 무엇이라고 하는지 보세요.\n\n'
     f'- 고치기 전에 **지금 상태 그대로의 사본**을 `{D}/vol.img.before` 로 남기세요. 로그를 비우는 수리는 되돌릴 수 없습니다.\n'
     '- vol.img 를 고쳐 `xfs_repair -n` 이 문제 없이 끝나고 `xfs_logprint` 가 로그를 읽을 수 있게 하세요.\n'
     '- 다시 포맷하지 마세요. **UUID·레이블·루트 디렉터리의 파일**이 그대로여야 합니다.',
     '`xfs_repair` 가 로그의 머리와 꼬리를 찾지 못하면 멈추고, 마지막 오류 문장에 두 가지 길(마운트해 로그 재생, 또는 `-L`)을 적어 줍니다. '
     '`-L` 은 로그를 0 으로 만들어 그 안에 남은 변경을 버린 뒤 수리합니다. 사본은 `cp --sparse=always` 로 뜨면 희소 파일 그대로 복사됩니다. '
     '결과는 `xfs_repair -n`(종료 코드 0), `xfs_logprint -t`, `xfs_db -r -c "ls /"` 로 확인합니다.',
     f"cd {D}; cat ticket.txt\n"
     "xfs_repair -n vol.img; echo rc=$?\n"
     "xfs_repair vol.img; echo rc=$?        # 로그를 못 찾아 멈춘다(마운트 또는 -L 을 권한다)\n"
     "cp --sparse=always vol.img vol.img.before; md5sum vol.img vol.img.before\n"
     "xfs_repair -L vol.img\n"
     "xfs_repair -n vol.img; echo rc=$?\n"
     "xfs_logprint -t vol.img | head; xfs_db -r -c 'ls /' vol.img; xfs_admin -u -l vol.img\n\n"
     "# -L 은 마운트로 로그를 재생할 수 없을 때 마지막에 쓴다. 로그에 남아 있던 마지막 변경은 사라지고, 그 뒤 수리가 남은 불일치를 고친다\n"
     "# 사본이 있으면 다른 방법(새 버전 xfsprogs, 전문가 도움)을 다시 해 볼 수 있다. 메타데이터만 보내려면 xfs_metadump 를 쓴다(1048)\n"
     "# 실제 장애에서는 수리 뒤 마운트해 lost+found 와 최근에 쓴 파일을 확인한다",
     S4,
     [chk('고치기 전 상태 그대로의 사본 vol.img.before 가 있다',
          f'[ -s /var/tmp/.lab_m4 ] && [ "$(md5sum {D}/vol.img.before 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_m4)" ]'),
      chk('vol.img 가 점검을 문제 없이 통과하고 로그를 읽을 수 있다',
          f'xfs_repair -n {D}/vol.img >/dev/null 2>&1 && xfs_logprint -t {D}/vol.img 2>/dev/null | grep -q "state: <CLEAN>"'),
      chk('UUID·레이블·루트 디렉터리의 파일이 그대로다',
          f'[ -s /var/tmp/.lab_u4 ] && read u l < /var/tmp/.lab_u4 && [ "$(xfs_admin -u {D}/vol.img 2>/dev/null)" = "UUID = $u" ] && '
          f'[ "$(xfs_admin -l {D}/vol.img 2>/dev/null)" = "label = \\"$l\\"" ] && '
          f'[ "$(xfs_db -r -c "ls /" {D}/vol.img 2>/dev/null | awk \'$3 == "regular" {{print $(NF-1)}}\' | sort)" = "$(cat /var/tmp/.lab_n4)" ] && [ -s /var/tmp/.lab_n4 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /srv/st
cat move.txt fstab

# 덤프에서 last-lba, device 줄과 마지막 파티션의 size= 를 지운다. 편집기로 지워도 된다
sfdisk -d old.img > /tmp/layout
sed -i '/^last-lba/d; /^device/d; /^old.img2/s/size= *[0-9]*, //' /tmp/layout
cat /tmp/layout
sfdisk new.img < /tmp/layout

# data 파티션의 내용을 같은 자리로 옮긴다. count 는 1번의 size 다
dd if=old.img of=new.img bs=512 skip=2048 seek=2048 count=917504 conv=notrunc

# 옛 스왑의 UUID 와 레이블을 읽는다. 2번의 start 가 919552 일 때다
sfdisk -d new.img
blkid -p -O $((919552 * 512)) old.img

# 새 2번 파티션 크기의 파일에 스왑을 만들어 그 자리에 넣는다
truncate -s $((4323295 * 512)) /tmp/swap.img
mkswap -U 2b289f29-70f0-42cc-800f-84a5f6496d39 -L swap0 /tmp/swap.img
dd if=/tmp/swap.img of=new.img bs=512 seek=919552 conv=sparse,notrunc

# 덤프의 label-id·uuid= 는 그대로 옮겼다. 옛 디스크를 반납하기 전 두 디스크를 한 서버에 같이 붙여 둔다면 겹치지 않게 새로 받는다(1271 참고)
# 실제 디스크에서는 데이터 파티션을 dd 대신 파일시스템 단위로 옮겨도 된다. XFS 는 줄일 수 없어서 data 파티션 크기는 그대로 둔다
# 스왑의 UUID 를 지키면 fstab·resume= 같은 설정을 고칠 필요가 없다''',
    3: EX + '''cd /srv/st
cat incident.txt fstab

# 1MiB 마다 서명이 있는지 훑는다. 앞의 숫자가 MiB 위치다
for m in $(seq 1 2047); do blkid -p -O $((m * 1048576)) disk.img > /tmp/hit && echo "$m $(cat /tmp/hit)"; done

# 같은 UUID 가 여러 번 나오면 맨 처음 것이 시작이다. 위치 x 2048 이 시작 섹터다
# XFS 크기: 시작에서 앞부분만 떼어 dblocks 를 읽는다. 블록이 4096바이트면 dblocks x 8 이 섹터 수다
dd if=disk.img of=/tmp/sb bs=512 skip=2048 count=64
xfs_db -r -c 'sb 0' -c 'p dblocks blocksize' /tmp/sb

# 스왑 크기: 시작(386MiB 라면)에서 1028바이트 뒤의 숫자를 읽는다. 여기에 1 을 더하고 8 을 곱하면 섹터 수다
od -An -tu4 -j $((386 * 1048576 + 1028)) -N4 disk.img

# label-id 는 fstab 의 PARTUUID 앞부분이다
sfdisk disk.img <<'EOF'
label: dos
label-id: 0xc379dda0
start=2048, size=786432, type=83
start=790528, size=131072, type=82
start=921600, size=786432, type=83
EOF
sfdisk -d disk.img

# 크기를 보지 않고 서명이 보이는 곳마다 파티션을 세우면 XFS 의 슈퍼블록 사본 자리에 엉뚱한 파티션이 생긴다
# 처음부터 sfdisk -d 덤프를 디스크 밖에 남겨 두면 이런 일이 sfdisk 한 번으로 끝난다(1037·1107)
# GPT 였다면 디스크 끝의 백업 GPT 로 먼저 고친다(1133)''',
})

if __name__ == '__main__':
    preview(b)
