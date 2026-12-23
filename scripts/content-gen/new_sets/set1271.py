import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1271: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 10 — 1258 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 1006(같은 UUID 로 스왑 다시 만들기·wipefs), 1017, 1037(복제 디스크 식별자 바꾸기·마지막 파티션 늘리기), 1038(xfs_admin -U generate,
#   퀴즈 해설에 restore 한 줄), 1048(blockget·blockuse), 1049, 1107(UUID 를 fstab 값으로·디스크 키운 뒤 last-lba), 1113(swaplabel·복제 스왑 UUID),
#   1122, 1126, 1133(백업 GPT·relocate 언급), 1141(bmap·convert), 1148(freesp -d·하이브리드 MBR), 1258, 퀴즈 451~458, 579.
#   grep(new_sets·migrations·스냅숏): xfs_db 'agf N'·freeblks·'agi'·freecount, swsuspend·S1SUSPEND, meta_uuid·META_UUID 실습, 'sfdisk -d ... | sfdisk'
#   로 다른 크기 디스크에 표 옮기기 — 모두 0건(restore 는 1038 퀴즈 해설뿐). 겹치지 않게: 1번은 AG 마다 빈 블록을 읽어 꽉 찬 AG 와 그 원인 디렉터리를 찾고
#   (1148 은 freesp 로 조각 크기만 본다), 2번은 최대 절전 이미지 서명이 남은 스왑을 알아보고 되돌린다(1006 은 서명 없이 UUID 만 맞춘다),
#   3번은 meta_uuid 로 원래 UUID 를 찾아 되돌린다(1107 은 fstab 에 값이 있다), 4번은 RAID 디스크 교체 때 큰 새 디스크에 표를 옮기며 last-lba·식별자 함정을 피한다
#   (1037 은 같은 크기 복제본의 식별자만, 1107 은 같은 디스크를 키운 경우).
# 샌드박스 linux(etude-linux, util-linux 2.37·xfsprogs 5.13, python3 있음). 마운트·losetup·swapon 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c): mkfs.xfs -p 프로토 파일의 최상위 디렉터리는 AG 마다 하나씩 돌아가며 놓이고, 그 안 파일도 같은 AG 에 놓였다.
#   xfs_db 'agf N' 의 freeblks, 'ls /' 의 inode 번호, 'convert ino 번호 agno' 로 AG 를 구할 수 있다.
#   스왑 헤더의 4086 바이트(쪽 크기 4KiB)에 S1SUSPEND 를 쓰면 blkid 는 TYPE="swsuspend"(LABEL·UUID 는 그대로)로 보고 swaplabel 은 "not a valid swap partition" 으로 거부한다.
#   mkswap 은 "warning: wiping old swsuspend signature" 를 찍고 다시 만든다(-U·-L 로 UUID·레이블 유지).
#   xfs_admin -U generate 를 v5 XFS 에 하면 META_UUID 기능이 켜지고 sb 의 meta_uuid 에 처음 UUID 가 남는다. xfs_admin -U restore 나 -U 처음값 은 uuid 를
#   되돌리고 META_UUID 를 끈다(meta_uuid 0). sfdisk -d 를 그대로 더 큰 디스크에 넣으면 label-id·파티션 UUID 가 같아지고 last-lba 도 옛 값이라
#   sfdisk -F 가 빈 공간 0 을 찍는다(백업 헤더는 새 디스크 끝에 놓인다). label-id·last-lba·uuid 를 빼고 넣으면 새 값과 새 디스크 끝 - 34 의 last-lba 가 된다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1271, 'XFS 와 스왑의 숨은 문제 찾기: 꽉 찬 AG 찾기, 최대 절전 흔적이 남은 스왑, meta_uuid 로 원래 UUID 되돌리기, 더 큰 교체 디스크에 파티션 표 옮기기',
               '이미지 파일로 디스크 도구를 다룹니다. XFS 의 할당 그룹마다 남은 블록을 읽어 꽉 찬 AG 와 원인 디렉터리를 찾고, 최대 절전 이미지 서명이 남은 스왑을 '
               'UUID 를 지키며 되돌리고, 실수로 바꾼 XFS UUID 를 메타데이터에 남은 값으로 되돌리고, RAID 디스크를 더 큰 디스크로 바꿀 때 파티션 표를 안전하게 옮깁니다.',
               'linux', '스토리지', 71, 0, '🧭',
               [{"title": "xfs_db(8): agf, agi, ls, convert", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"},
                {"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"},
                {"title": "Linux kernel: Swap suspend", "url": "https://docs.kernel.org/power/swsusp.html"},
                {"title": "xfs_admin(8): -U restore", "url": "https://man7.org/linux/man-pages/man8/xfs_admin.8.html"},
                {"title": "sfdisk(8): --dump", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}], 1271)
b.use_case = 'XFS 에서 꽉 찬 AG 와 원인을 찾고, 최대 절전 흔적이 남은 스왑을 되돌리고, 바뀐 XFS UUID 를 원래대로 돌리고, 더 큰 교체 디스크에 파티션 표를 옮길 수 있어요.'

# 1 꽉 찬 AG 찾기
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
ag=$(echo 4 6 8 | cut -d' ' -f$((r % 3 + 1))); big=$((384 / ag * 6 / 10)); k=$((r / 3 % ag + 1))
set -- $(printf '%s\n' www logs mail db cache spool builds media | awk -v s=$r 'BEGIN {srand(s)} {print rand(), $0}' | sort -n | cut -d' ' -f2 | head -$ag)
w=$(mktemp -d); { echo /dev/null; echo 0 0; echo 'd--755 0 0'; } > $w/proto
i=1; for d in "$@"; do
  if [ $i = $k ]; then m=$big; else m=$((1 + (r / (i + 7)) % 6)); fi
  head -c $((m * 1048576)) /dev/urandom > $w/f$i
  printf '%s d--755 0 0\nfile1 ---644 0 0 %s/f%s\n$\n' $d $w $i >> $w/proto; i=$((i + 1))
done; echo '$' >> $w/proto
truncate -s 384M data.img; mkfs.xfs -q -d agcount=$ag -p $w/proto data.img; rm -rf $w
a=$(for i in $(seq 0 $((ag - 1))); do echo "$(xfs_db -r -c "agf $i" -c 'p freeblks' data.img | sed 's/.*= //') $i"; done | sort -n | head -1 | cut -d' ' -f2)
xfs_db -r -c 'ls /' data.img | awk '$3 == "directory" && $NF == "(good)" && $(NF-1) != "." && $(NF-1) != ".." {print $2, $(NF-1)}' | while read ino nm; do
  echo "$(xfs_db -r -c "convert ino $ino agno" data.img | sed 's/^0x[0-9a-f]* (\([0-9]*\))/\1/') $nm"; done > /var/tmp/.lab_m1
[ $(grep -c "^$a " /var/tmp/.lab_m1) = 1 ] || echo 'setup: AG 하나에 디렉터리 둘' >&2
grep "^$a " /var/tmp/.lab_m1 > /var/tmp/.lab_a1
md5sum data.img | cut -d' ' -f1 > /var/tmp/.lab_s1
printf '모니터링 경고: data.img(XFS, 할당 그룹 %s개)의 할당 그룹 하나만 빈 블록이 다른 그룹보다 눈에 띄게 적습니다.\n전체로는 빈 공간이 넉넉합니다. 최상위 디렉터리마다 다른 팀이 씁니다: %s\n' $ag "$*" > alert.txt''')

b.nt('할당 그룹(AG)마다 빈 블록을 읽어 꽉 찬 AG 와 원인 디렉터리 찾기',
     f'`{D}/data.img` 는 XFS 이미지입니다(`{D}/alert.txt`). 전체로는 공간이 남는데 **할당 그룹(AG) 하나만** 빈 블록이 눈에 띄게 적다는 경고가 왔습니다. '
     'XFS 는 보통 새 디렉터리를 AG 마다 돌아가며 놓고, 그 안의 파일은 디렉터리가 있는 AG 에 먼저 놓습니다.\n\n'
     f'- **빈 블록이 가장 적은 AG 번호**와, 그 AG 에 놓인 **최상위 디렉터리 이름**을 찾아 `{D}/answer.txt` 에 `AG번호 디렉터리` 한 줄로 적으세요(예: `3 logs`).\n'
     '- 마운트할 수 없으니 `xfs_db -r` 로 읽기만 하고, data.img 는 바꾸지 마세요.',
     'AG 마다 빈 공간 정보는 AGF 헤더에 있습니다. `xfs_db -r -c "agf 번호" -c "p freeblks" 파일` 을 0 부터 AG 수 - 1 까지 돌립니다(AG 수는 `xfs_info` 나 `sb 0` 의 agcount). '
     '디렉터리의 inode 번호는 `xfs_db -r -c "ls /" 파일` 의 둘째 칸이고, `-c "convert ino 번호 agno"` 가 그 inode 가 든 AG 를 알려 줍니다.',
     f"cd {D}; cat alert.txt\n"
     "n=$(xfs_db -r -c 'sb 0' -c 'p agcount' data.img | sed 's/.*= //')\n"
     "for i in $(seq 0 $((n - 1))); do echo \"$i $(xfs_db -r -c \"agf $i\" -c 'p freeblks' data.img)\"; done\n"
     "a=$(for i in $(seq 0 $((n - 1))); do echo \"$(xfs_db -r -c \"agf $i\" -c 'p freeblks' data.img | sed 's/.*= //') $i\"; done | sort -n | head -1 | cut -d' ' -f2)\n"
     "xfs_db -r -c 'ls /' data.img\n"
     "xfs_db -r -c 'ls /' data.img | awk '$3 == \"directory\" && $(NF-1) != \".\" && $(NF-1) != \"..\" {print $2, $(NF-1)}' | while read ino nm; do\n"
     "  g=$(xfs_db -r -c \"convert ino $ino agno\" data.img | sed 's/^0x[0-9a-f]* (\\([0-9]*\\))/\\1/')\n"
     "  [ \"$g\" = \"$a\" ] && echo \"$a $nm\" > answer.txt\n"
     "done\ncat answer.txt\n\n"
     "# 빈 공간이 AG 하나에 몰려 부족하면 그 디렉터리 아래 새 파일이 다른 AG 로 흩어지거나 조각나기 쉽다. 큰 데이터는 디렉터리를 나눠 여러 AG 에 퍼지게 한다\n"
     "# 'agi 번호' 의 count·freecount 는 같은 방법으로 AG 마다 inode 수를 보여 준다",
     S1,
     [chk('answer.txt 의 AG 번호가 빈 블록이 가장 적은 AG 다',
          f'[ -s /var/tmp/.lab_a1 ] && [ "$(awk \'NR==1 {{print $1}}\' {D}/answer.txt 2>/dev/null)" = "$(cut -d" " -f1 /var/tmp/.lab_a1)" ]'),
      chk('answer.txt 의 디렉터리가 그 AG 에 놓인 최상위 디렉터리다',
          f'[ -s /var/tmp/.lab_a1 ] && [ "$(awk \'NR==1 {{print $2}}\' {D}/answer.txt 2>/dev/null | tr -d /)" = "$(cut -d" " -f2 /var/tmp/.lab_a1)" ]'),
      chk('data.img 는 바뀌지 않았다', f'[ "$(md5sum {D}/data.img | cut -d" " -f1)" = "$(cat /var/tmp/.lab_s1)" ]')])

# 2 최대 절전 흔적이 남은 스왑
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
h=$(echo 1 2 3 12 13 23 | cut -d' ' -f$((r % 6 + 1)))
for i in 1 2 3; do
  truncate -s $((32 + (r / (i + 5)) % 4 * 16))M swap$i.img; chmod 600 swap$i.img
  mkswap -L sw$i-$((r % 90 + 10)) swap$i.img >/dev/null 2>&1
  echo "swap$i.img $(blkid -s UUID -o value swap$i.img) $(blkid -s LABEL -o value swap$i.img) $(stat -c %s swap$i.img)" >> /var/tmp/.lab_b2
  case $h in *$i*) printf 'S1SUSPEND\0' | dd of=swap$i.img bs=1 seek=4086 conv=notrunc status=none ;; *) md5sum swap$i.img >> /var/tmp/.lab_c2 ;; esac
done
awk '{print "UUID=" $2, "none swap sw 0 0"}' /var/tmp/.lab_b2 > fstab
printf '어제 노트북 이미지를 서버 디스크로 옮겨 오면서 최대 절전 상태에서 떠 온 스왑 이미지가 섞였습니다.\n그 상태로 되살아나면 안 됩니다. fstab 은 UUID 로 스왑을 찾습니다.\n' > notes.txt''')

b.nt('최대 절전 이미지 서명이 남은 스왑을 UUID 를 지키며 되돌리기',
     f'`{D}/swap1.img`~`swap3.img` 는 스왑 영역입니다(`{D}/notes.txt`, `{D}/fstab`). 그 가운데 일부는 **최대 절전(hibernate) 이미지가 들어 있다는 서명**이 남아 있어 '
     '보통 스왑으로 보이지 않습니다. 이런 영역은 `swaplabel` 같은 도구가 스왑으로 받지 않습니다.\n\n'
     '- 최대 절전 서명이 남은 영역을 찾아 **다시 보통 스왑**으로 만드세요(옛 최대 절전 이미지는 버립니다).\n'
     '- fstab 이 UUID 로 찾으니 세 영역 모두 **UUID 와 레이블이 지금과 같아야** 합니다.\n'
     '- 서명이 정상인 영역은 건드리지 마세요(내용이 그대로여야 합니다).',
     '`blkid -p 파일` 의 TYPE 이 `swap` 이 아니라 `swsuspend` 면 최대 절전 서명입니다(UUID·LABEL 은 여전히 보입니다). '
     '`mkswap -U UUID -L 레이블 파일` 로 같은 UUID·레이블의 스왑을 다시 만들 수 있습니다. 서명 자리는 4KiB 쪽의 끝 10바이트(4086)입니다.',
     f"cd {D}; cat notes.txt fstab\n"
     "for f in swap1.img swap2.img swap3.img; do blkid -p $f; done\n"
     "for f in swap1.img swap2.img swap3.img; do\n"
     "  [ \"$(blkid -p -s TYPE -o value $f)\" = swsuspend ] || continue\n"
     "  u=$(blkid -p -s UUID -o value $f); l=$(blkid -p -s LABEL -o value $f)\n"
     "  mkswap -U $u -L $l $f\n"
     "done\n"
     "for f in swap1.img swap2.img swap3.img; do blkid -p $f; done\n\n"
     "# mkswap 은 'wiping old swsuspend signature' 경고를 찍고 서명을 지운다.\n"
     "# 최대 절전 이미지를 만든 뒤 디스크 내용이 바뀌었다면 그 이미지로 되살아나면 안 된다(파일시스템이 깨질 수 있다). 부트 설정의 resume= 도 함께 본다",
     S2,
     [chk('세 영역 모두 보통 스왑(TYPE=swap)이다',
          f'cd {D} && for i in 1 2 3; do [ "$(blkid -p -s TYPE -o value swap$i.img 2>/dev/null)" = swap ] || exit 1; done'),
      chk('세 영역의 UUID·레이블·크기가 처음과 같다',
          f'cd {D} && [ -s /var/tmp/.lab_b2 ] && while read f u l s; do [ "$(blkid -p -s UUID -o value $f) $(blkid -p -s LABEL -o value $f) $(stat -c %s $f)" = "$u $l $s" ] || exit 1; done < /var/tmp/.lab_b2'),
      chk('서명이 정상이던 영역은 내용이 그대로다', f'cd {D} && md5sum -c --quiet /var/tmp/.lab_c2 >/dev/null 2>&1')])

# 3 meta_uuid 로 원래 UUID 되돌리기
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
l=vol$((r % 900 + 100))
truncate -s 320M data.img; mkfs.xfs -q -L $l data.img
xfs_admin -u data.img | sed 's/^UUID = //' > /var/tmp/.lab_u3
cp --sparse=always data.img copy.img
xfs_admin -U generate copy.img >/dev/null
xfs_admin -U generate data.img >/dev/null; xfs_admin -U generate data.img >/dev/null
xfs_admin -u copy.img | sed 's/^UUID = //' > /var/tmp/.lab_c3
echo $l > /var/tmp/.lab_l3
printf '%s\n' '$ xfs_admin -U generate copy.img      # 복제본에 새 UUID — 맞게 한 것' \
  '$ xfs_admin -U generate data.img      # 실수: 원본에 했다' '$ xfs_admin -U generate data.img      # 또 실수' > history.txt
printf '백업 서버는 data.img 를 처음 만들 때의 파일시스템 UUID 로 알아봅니다. 그 값을 적어 둔 곳은 없습니다.\ncopy.img 는 다른 서버에서 쓰고 있는 복제본이라 지금 UUID 를 유지해야 합니다.\n' > notes.txt''')

b.nt('메타데이터에 남은 값으로 XFS 의 원래 UUID 되돌리기',
     f'`{D}/history.txt` 를 보면 복제본 `copy.img` 에 새 UUID 를 주면서 원본 `{D}/data.img` 에도 실수로 `xfs_admin -U generate` 를 두 번 했습니다(`{D}/notes.txt`). '
     '원래 UUID 는 어디에도 적어 두지 않았습니다.\n\n'
     '- data.img 의 UUID 를 **처음 만들 때의 값**으로 되돌리세요. 되돌린 뒤에는 UUID 를 바꿔서 켜진 **META_UUID 기능도 꺼져** 있어야 합니다.\n'
     '- copy.img 는 지금 UUID 를 유지하고, data.img 의 레이블·내용은 그대로 둡니다(다시 포맷하지 마세요).',
     'v5 XFS 는 UUID 를 바꿔도 메타데이터 블록마다 박힌 처음 UUID 를 고쳐 쓰지 않고, 슈퍼블록의 `meta_uuid` 에 남겨 둡니다. '
     '`xfs_db -r -c "sb 0" -c "p uuid meta_uuid" -c version 파일` 로 볼 수 있고, `xfs_admin -U` 에는 이 값으로 되돌리는 낱말이 있습니다.',
     f"cd {D}; cat history.txt notes.txt\n"
     "xfs_db -r -c 'sb 0' -c 'p uuid meta_uuid' -c version data.img\n"
     "xfs_db -r -c 'sb 0' -c 'p uuid meta_uuid' copy.img\n"
     "xfs_admin -U restore data.img\n"
     "xfs_db -r -c 'sb 0' -c 'p uuid meta_uuid' -c version data.img\n\n"
     "# meta_uuid 에 적힌 값을 그대로 xfs_admin -U 에 줘도 같은 결과다(META_UUID 가 꺼진다)\n"
     "# META_UUID 는 incompat 기능이라 이 기능을 모르는 오래된 커널·도구는 그런 XFS 를 마운트하지 않는다. copy.img 의 meta_uuid 도 처음 UUID 라 원본과 구별할 때는 uuid 를 본다",
     S3,
     [chk('data.img 의 UUID 가 처음 만들 때의 값이다',
          f'[ -s /var/tmp/.lab_u3 ] && [ "$(xfs_admin -u {D}/data.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_u3)" ]'),
      chk('data.img 에 META_UUID 기능이 꺼져 있다',
          f'v=$(xfs_db -r -c version {D}/data.img 2>/dev/null) && echo "$v" | grep -q V5 && ! echo "$v" | grep -q META_UUID'),
      chk('data.img 는 같은 레이블의 성한 XFS 다', f'[ "$(xfs_admin -l {D}/data.img 2>/dev/null)" = "label = \\"$(cat /var/tmp/.lab_l3)\\"" ] && xfs_repair -n {D}/data.img >/dev/null 2>&1'),
      chk('copy.img 의 UUID 는 그대로다', f'[ -s /var/tmp/.lab_c3 ] && [ "$(xfs_admin -u {D}/copy.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_c3)" ]')])

# 4 더 큰 교체 디스크에 파티션 표 옮기기
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
g=2; e=$(echo 128 256 512 | cut -d' ' -f$((r / 2 % 3 + 1))); bt=$((512 + r / 6 % 4 * 256))
truncate -s ${g}G sda.img; truncate -s $((g * 2))G sdb.img
printf 'label: gpt\nsize=%dMiB, type=U, name=esp\nsize=%dMiB, type=R, name=md-boot\ntype=R, name=md-root\n' $e $bt | sfdisk -q sda.img
[ $(sfdisk -d sda.img | grep -c '^sda.img') = 3 ] || echo 'setup: sda.img 파티션 표 실패' >&2
sfdisk -d sda.img > /var/tmp/.lab_d4
printf 'md0 = sda2 + sdb2 (RAID1, /boot)\nmd1 = sda3 + sdb3 (RAID1, /)\nsdb 가 고장 나 더 큰 새 디스크로 바꿨다(sdb.img, 아직 빈 디스크).\n새 디스크의 남는 공간은 나중에 다른 용도로 쓸 예정이다.\n' > raid.txt''')

b.nt('RAID 디스크를 더 큰 디스크로 바꿀 때 파티션 표 옮기기',
     f'RAID1 의 한쪽 디스크가 고장 나 두 배 크기의 새 디스크로 바꿨습니다(`{D}/raid.txt`). 살아 있는 `{D}/sda.img` 의 파티션 표를 새 디스크 `{D}/sdb.img` 에 옮기세요.\n\n'
     '- sdb.img 의 파티션 1~3 은 sda.img 와 **시작·크기·종류·이름이 같아야** 합니다(RAID 짝이 같은 크기여야 합니다).\n'
     '- 두 디스크가 한 서버에 붙으니 **디스크 식별자(label-id)와 파티션 UUID 는 sda.img 와 달라야** 합니다.\n'
     '- 새 디스크의 남는 공간을 나중에 쓸 수 있게, sdb.img 의 GPT 가 **새 디스크 끝까지** 쓸 수 있는 범위를 가져야 합니다.\n'
     '- sda.img 는 바꾸지 마세요.',
     '`sfdisk -d sda.img` 덤프를 그대로 `sfdisk sdb.img` 에 넣으면 무엇이 같이 옮겨지는지 보세요. 덤프의 `label-id:`·`last-lba:` 머리줄과 줄마다의 `uuid=` 는 '
     '빼면 sfdisk 가 새로 정합니다. 결과는 `sfdisk -d sdb.img` 와 `sfdisk -F sdb.img`(남은 공간)로 확인합니다.',
     f"cd {D}; cat raid.txt; sfdisk -d sda.img\n"
     "sfdisk -d sda.img | grep -v -e '^label-id:' -e '^last-lba:' -e '^device:' | sed 's/, uuid=[^,]*//' > /tmp/sdb.layout\n"
     "cat /tmp/sdb.layout\nsfdisk sdb.img < /tmp/sdb.layout\n"
     "sfdisk -d sdb.img; sfdisk -F sdb.img\n\n"
     "# 덤프를 그대로 넣으면 label-id·UUID 가 같아지고 last-lba 도 옛 디스크 끝이라 sfdisk -F 가 남은 공간 0 을 보여 준다\n"
     "# 그 뒤 mdadm --manage /dev/md0 --add /dev/sdb2 처럼 새 파티션을 RAID 에 넣어 다시 맞춘다(이 실습 밖)",
     S4,
     [chk('sdb.img 의 파티션 1~3 이 sda.img 와 시작·크기·종류·이름이 같다',
          f'cd {D} && x="$(sfdisk -d sdb.img 2>/dev/null | grep "^sdb.img" | sed "s/^sdb.img//; s/, uuid=[^,]*//")" && [ -n "$x" ] && '
          '[ "$x" = "$(grep "^sda.img" /var/tmp/.lab_d4 | sed "s/^sda.img//; s/, uuid=[^,]*//")" ]'),
      chk('디스크 식별자·파티션 UUID 가 sda.img 와 겹치지 않는다',
          f'cd {D} && sfdisk -d sdb.img >/tmp/.c4 2>/dev/null && i=$(sed -n "s/^label-id: //p" /tmp/.c4) && [ -n "$i" ] && ! grep -qi "$i" /var/tmp/.lab_d4 && '
          '[ $(grep -c "uuid=" /tmp/.c4) = 3 ] && for u in $(sed -n "s/.*uuid=\\([^,]*\\).*/\\1/p" /tmp/.c4); do ! grep -qi "$u" /var/tmp/.lab_d4 || exit 1; done'),
      chk('sdb.img 의 GPT 가 새 디스크 끝까지 쓸 수 있다(last-lba)',
          f'cd {D} && [ "$(sfdisk -d sdb.img 2>/dev/null | sed -n "s/^last-lba: //p")" = "$(( $(stat -c %s sdb.img) / 512 - 34 ))" ]'),
      chk('sda.img 는 그대로다', f'cd {D} && [ -s /var/tmp/.lab_d4 ] && [ "$(sfdisk -d sda.img 2>/dev/null)" = "$(cat /var/tmp/.lab_d4)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat alert.txt

# AG 마다 빈 블록 수를 본다. 눈에 띄게 적은 것을 찾는다
for i in 0 1 2 3 4 5 6 7; do echo "AG $i"; xfs_db -r -c "agf $i" -c 'p freeblks' data.img; done

# 최상위 디렉터리의 inode 번호(둘째 칸)를 보고, 번호마다 어느 AG 인지 묻는다
xfs_db -r -c 'ls /' data.img
xfs_db -r -c 'convert ino 131200 agno' data.img

echo "0 www" > answer.txt

# 빈 공간이 AG 하나에 몰려 부족하면 그 디렉터리 아래 새 파일이 다른 AG 로 흩어지거나 조각나기 쉽다. 큰 데이터는 디렉터리를 나눠 여러 AG 에 퍼지게 한다
# 'agi 번호' 의 count·freecount 는 같은 방법으로 AG 마다 inode 수를 보여 준다''',
})

if __name__ == '__main__':
    preview(b)
