import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1148: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 8 — 1141 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 약 26%.
# 비교한 세트: 1006(스왑·wipefs), 1017(섹터 계산·정렬·sfdisk 스크립트·xfs_info), 1024(점검), 1037(GPT·덤프·늘리기·식별자), 1038(xfsprogs, 슈퍼블록 dblocks 로
#   크기 계산), 1048(xfs_db·protofile), 1049(MBR 논리 파티션 읽기·부팅 표시·55AA·MBR→GPT·오류 섹터 위치), 1107, 1113(--move-data 포함), 1122, 1126(sfdisk -r 번호 정렬),
#   1133, 1141(table-length·GPT --delete·실시간 XFS·resume_offset), 퀴즈 451~458, 579.
#   grep(new_sets·migrations·스냅숏): 하이브리드 MBR·보호 MBR 고치기(--label-nested, hybrid), xfs_db freesp, 파티션이 XFS 보다 작아진 사고,
#   MBR 논리 파티션을 지우면 뒤 번호가 당겨지는 것 — 모두 0건. 1038 은 dblocks 로 크기만 계산하고, 이 세트 3번은 그 값으로 줄어든 파티션을 되돌린다.
#   1049 1번은 논리 파티션 번호를 읽기만 하고, 1141 2번은 GPT 에서 번호가 안 당겨지는 것을 다룬다. 이 세트 4번은 MBR 논리 파티션이 당겨져 fstab 이 깨지는 경우다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2·xfsprogs 5.13, python3 있음). 마운트·losetup 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c): GPT 디스크의 MBR 에 하이브리드 항목(ee·ef·83)을 써도 sfdisk -d·fdisk -l·blkid 는 GPT 만 보여 주고, sfdisk --label-nested dos -d 에서만 보인다.
#   sfdisk -d 덤프를 같은 디스크에 다시 넣으면 GPT 는 그대로(label-id·UUID 같음), MBR 은 ee 항목 하나(1 ~ 디스크 끝)인 보호 MBR 로 다시 쓰고 0~439 바이트 부트 코드는 남긴다.
#   mkfs.xfs -p 는 내용이 넘치면 종료 코드 0 인데 깨진 XFS 를 만들 수 있어 setup 은 xfs_repair -n 으로 확인한다. xfs_db -x 로 inode 의 core.mode 를 0 으로 쓰고 xfs_repair 를 돌리면
#   그 파일의 블록이 빈 공간으로 돌아가 빈 공간을 조각낼 수 있다(lost+found 는 비어 있는 채). 붙어 있는 파일 L 개를 지우면 freesp -d 에 L×256 블록 조각 하나가 생긴다.
#   파티션보다 큰 XFS 를 잘라 낸 사본에 xfs_db 를 쓰면 "data size check failed" 를 찍고도 sb 0 의 dblocks 를 보여 준다.
#   MBR 에서 sfdisk --delete 로 논리 파티션 6 을 지우면 7·8 이 6·7 로 당겨진다(주 파티션 번호는 그대로).

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1148, '섞이고 어긋난 파티션 바로잡기: 하이브리드 MBR 을 보호 MBR 로, 빈 공간 조각 보고서, 파티션보다 커진 XFS, 논리 파티션을 지우면 당겨지는 번호',
               '이미지 파일로 디스크 도구를 다룹니다. GPT 디스크에 숨은 하이브리드 MBR 을 찾아 보호 MBR 로 되돌리고, 남은 공간은 같아도 큰 연속 공간이 있는 XFS 를 가려내고, '
               '실수로 줄인 파티션을 XFS 크기에 맞게 되돌리고, MBR 의 논리 파티션을 지울 때 바뀌는 번호에 맞춰 fstab 을 고칩니다.',
               'linux', '스토리지', 71, 0, '🧩',
               [{"title": "sfdisk(8): --label-nested, --delete", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "UEFI 사양: Protective MBR", "url": "https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html"},
                {"title": "xfs_db(8): freesp, sb", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"},
                {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"}], 1148)
b.use_case = '숨은 하이브리드 MBR 을 보호 MBR 로 되돌리고, XFS 의 빈 공간 조각을 읽고, 줄어든 파티션을 XFS 크기에 맞추고, 논리 파티션 번호가 바뀌어도 fstab 이 안 깨지게 할 수 있어요.'

# 1 하이브리드 MBR → 보호 MBR
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
e=$((100 + r % 3 * 100)); t=$((600 + r / 3 % 3 * 100)); g=$(echo 2 3 4 | cut -d' ' -f$((r / 9 % 3 + 1)))
truncate -s ${g}G disk.img
printf 'label: gpt\nsize=%dMiB, type=U, name=esp\nsize=%dMiB, type=L, name=root\ntype=L, name=data\n' $e $t | sfdisk -q disk.img
head -c 440 /dev/urandom | dd of=disk.img conv=notrunc status=none
dd if=disk.img bs=440 count=1 status=none | md5sum | cut -d' ' -f1 > /var/tmp/.lab_bc1
sfdisk -d disk.img | grep -v '^device:' > /var/tmp/.lab_gpt1
python3 - disk.img 2048 $((e * 2048)) $((2048 + e * 2048)) $(((t - 100) * 2048)) <<'PY'
import struct, sys
a = list(map(int, sys.argv[2:]))
def ent(boot, typ, start, size): return struct.pack('<B3sB3sII', boot, b'\xfe\xff\xff', typ, b'\xfe\xff\xff', start, size)
with open(sys.argv[1], 'r+b') as f:
    f.seek(446); f.write(ent(0, 0xee, 1, a[0] - 1) + ent(0, 0xef, a[0], a[1]) + ent(0x80, 0x83, a[2], a[3]) + bytes(16))
PY
printf 'disk.img (실제로는 /dev/sda): GPT 디스크. 예전에 옛 BIOS 장비에서 부팅하려고 하이브리드 MBR 을 만들었다는 기록이 있다.\n그 뒤 root 파티션을 GPT 에서 키웠다. 지금은 UEFI 로만 부팅한다.\n0~439 바이트에는 부트 코드가 있다(그대로 둘 것).\n' > notes.txt''')

b.nt('GPT 디스크에 숨은 하이브리드 MBR 을 보호 MBR 로 되돌리기',
     f'`{D}/disk.img` 는 GPT 디스크인데, 예전에 만든 **하이브리드 MBR** 이 남아 있다고 합니다(`{D}/notes.txt`). '
     'GPT 디스크의 MBR 에는 원래 디스크 전체를 덮는 `ee`(GPT 보호) 항목 하나만 있어야 합니다. 하이브리드 MBR 은 여기에 실제 파티션 몇 개를 MBR 항목으로도 적어 둔 것이라, '
     'MBR 만 읽는 도구나 펌웨어는 GPT 와 다른 범위를 보게 되고, GPT 를 바꾼 뒤에는 MBR 쪽만 옛 값으로 남습니다.\n\n'
     '- MBR 을 **보호 MBR**(첫 항목 하나가 `ee`, 섹터 1 부터 디스크 끝까지, 부팅 표시 없음, 나머지 세 항목은 비어 있음)로 되돌리세요.\n'
     '- GPT(디스크 식별자·파티션 위치·UUID·이름)는 그대로 둡니다.\n'
     '- MBR 의 0~439 바이트(부트 코드)도 그대로 둡니다.',
     '`sfdisk -d`·`fdisk -l` 은 GPT 만 보여 주니 MBR 쪽은 `sfdisk --label-nested dos -d 디스크` 로 봅니다(fdisk 라면 전문가 메뉴 `x` 의 `M`). '
     'sfdisk 는 GPT 를 쓸 때 보호 MBR 도 함께 씁니다. 지금 GPT 덤프를 그대로 다시 넣으면 어떻게 되는지 보세요. '
     '결과는 446바이트부터 16바이트씩인 MBR 항목을 `od -An -tx1 -j 446 -N 66` 으로 확인합니다.',
     f"cd {D}; cat notes.txt\n"
     "sfdisk --label-nested dos -d disk.img     # ee 말고도 ef·83(부팅 표시) 항목이 보인다. 83 의 크기는 GPT root 보다 작다(옛 값)\n"
     "sfdisk -d disk.img > gpt.dump\n"
     "sfdisk disk.img < gpt.dump                # GPT 는 같은 내용으로, MBR 은 보호 MBR 로 다시 쓴다\n"
     "sfdisk --label-nested dos -d disk.img\n"
     "od -An -tx1 -j 446 -N 66 disk.img\n\n"
     "# sfdisk 2.37 은 GPT 를 다시 쓸 때 0~439 바이트(부트 코드)를 남기고 446 바이트부터의 항목만 보호 MBR 로 바꿨다. dd 로 첫 섹터를 0 으로 지우면 부트 코드까지 사라진다\n"
     "# fdisk 로 한다면 x → M(MBR 쪽 편집) → r → d 로 다른 항목을 지우는데, 그것만으로는 디스크의 ee 항목이 1~2047 그대로다. 그때 sfdisk 는\n# 'GPT PMBR size mismatch (2047 != ...) will be corrected by write' 를 찍고 메모리에서만 고친 값을 보여 주니, 결과는 od 로 디스크 바이트를 본다\n"
     "# UEFI 사양에 맞는 GPT 디스크는 보호 MBR 만 가진다. 하이브리드 MBR 은 옛 BIOS·OS 와 함께 쓰려던 비표준 방법이다",
     S1,
     [chk('MBR 이 보호 MBR 이다(ee 항목 하나가 섹터 1 부터 디스크 끝까지, 나머지 항목 비어 있음)',
          f'cd {D} && set -- $(od -An -tu1 -j 446 -N 16 disk.img) && [ "$1" = 0 ] && [ "$5" = 238 ] && '
          '[ "$(od -An -tu4 -j 454 -N 8 disk.img | tr -s " " | sed "s/^ //; s/ $//")" = "1 $(($(stat -c %s disk.img) / 512 - 1))" ] && '
          '[ -z "$(od -An -v -tx1 -j 462 -N 48 disk.img | tr -d " 0\\n")" ] && [ "$(od -An -tx1 -j 510 -N 2 disk.img | tr -d " \\n")" = 55aa ]'),
      chk('GPT 가 그대로다', f'cd {D} && [ "$(sfdisk -d disk.img 2>/dev/null | grep -v "^device:")" = "$(cat /var/tmp/.lab_gpt1)" ]'),
      chk('0~439 바이트 부트 코드가 그대로다', f'cd {D} && [ "$(dd if=disk.img bs=440 count=1 status=none | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_bc1)" ]')])

# 2 빈 공간 조각 보고서
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
w=$(mktemp -d) && head -c 1048576 /dev/urandom > $w/one
n=44; while :; do
  { echo '/ 0 0'; echo 'd--755 0 0'; i=1; while [ $i -le $n ]; do echo "chunk$i ---644 0 0 $w/one"; i=$((i + 1)); done; echo '$'; } > $w/proto
  rm -f $w/base.img; truncate -s 48M $w/base.img
  mkfs.xfs -q -d agcount=2 -p $w/proto $w/base.img 2>/dev/null && xfs_repair -n $w/base.img >/dev/null 2>&1 && break
  n=$((n - 1)); [ $n -gt 20 ] || exit 1
done
xfs_db -r -c 'ls /' $w/base.img | awk '$NF == "(good)" && $(NF-1) ~ /^chunk/ {print $(NF-1), $2}' > $w/ino
set -- $(printf '%s\n' 2,2,2,2 3,3,2 4,2,2 5,3 6,2 8 | awk -v s=$r 'BEGIN {srand(s)} {print rand(), $0}' | sort -n | cut -d' ' -f2 | head -3)
for p in "db1 $1" "db2 $2" "db3 $3"; do
  nm=${p% *}; cp $w/base.img $nm.img; i=2; : > $w/cmd
  for L in $(echo ${p#* } | tr , ' '); do
    j=0; while [ $j -lt $L ]; do echo "inode $(awk -v f=chunk$((i + j)) '$1 == f {print $2}' $w/ino)" >> $w/cmd; echo 'write core.mode 0' >> $w/cmd; j=$((j + 1)); done
    i=$((i + L + 1))
  done
  xfs_db -x $nm.img < $w/cmd >/dev/null 2>&1; xfs_repair $nm.img >/dev/null 2>&1; xfs_repair -n $nm.img >/dev/null 2>&1 || exit 1
  echo "$nm.img $(xfs_db -r -c 'freesp -d' $nm.img | awk 'NF == 3 && $3 ~ /^[0-9]+$/ && $3 + 0 > m {m = $3 + 0} END {print m}')" >> /var/tmp/.lab_fs2
done
rm -rf $w
t=$(sort -k2 -n /var/tmp/.lab_fs2 | awk -v k=$((r / 7 % 2 + 2)) 'NR == k {print int($2 / 256)}')
awk -v t=$t '$2 >= t * 256 {print $1}' /var/tmp/.lab_fs2 | sort > /var/tmp/.lab_fit2
printf 'DB 엔진이 새 테이블 공간 파일을 %sMiB 씩 미리 할당한다. 한 조각(extent)으로 받아야 순차 읽기가 빠르다.\n후보 서버의 데이터 XFS: db1.img db2.img db3.img (이 실습에서는 작게 줄인 이미지, 블록 4KiB)\n세 서버 모두 남은 공간은 같다.\n' $t > request.txt''')

b.nt('남은 공간은 같은데 큰 연속 공간이 있는 XFS 가려내기',
     f'`{D}/request.txt` 를 보세요. 후보 서버 세 대의 XFS(`{D}/db1.img`, `db2.img`, `db3.img`)는 남은 공간이 똑같지만, 오래 쓰며 파일을 만들고 지운 탓에 빈 공간이 조각난 정도가 다릅니다.\n\n'
     f'요청한 크기의 파일을 **한 조각으로** 받을 수 있는 연속 빈 공간이 있는 이미지 이름을 `{D}/fit.txt` 에 한 줄에 하나씩(예: `db2.img`) 쓰세요.',
     '`df` 나 슈퍼블록의 남은 블록 수(`fdblocks`)로는 차이가 안 보입니다. `xfs_db -r -c "freesp -s" 이미지` 는 빈 조각을 크기 구간별로 세어 주고, '
     '`freesp -d` 는 빈 조각 하나하나를 `AG번호 시작 길이(블록)` 로 보여 줍니다. 한 조각은 할당 그룹(AG)을 넘지 못합니다. '
     '요청 크기를 블록 수로 바꿔(블록 4KiB) 비교하세요. 마운트된 시스템에서는 `xfs_spaceman -c "freesp -s" 마운트지점` 으로도 비슷한 보고서를 볼 수 있습니다(이 실습 장비에서는 확인하지 않음).',
     f"cd {D}; cat request.txt\n"
     "for i in db1.img db2.img db3.img; do xfs_db -r -c 'sb 0' -c 'p fdblocks' $i; xfs_db -r -c 'freesp -s' $i | tail -3; done\n"
     "t=$(sed -n 's/.*파일을 \\([0-9]*\\)MiB.*/\\1/p' request.txt)\n"
     "for i in db1.img db2.img db3.img; do\n"
     "  m=$(xfs_db -r -c 'freesp -d' $i | awk 'NF == 3 && $3 ~ /^[0-9]+$/ && $3 + 0 > m {m = $3 + 0} END {print m}')\n"
     "  echo \"$i 가장 큰 조각 $m 블록\"; [ $m -ge $((t * 256)) ] && echo $i >> fit.txt\n"
     "done\ncat fit.txt\n\n"
     "# 1MiB = 256 블록(4KiB). freesp -s 의 'from to' 는 구간이라 요청 크기가 구간 가운데에 걸리면 -d 로 실제 길이를 본다\n"
     "# 큰 조각이 없는 파일시스템에서는 미리 할당해도 파일이 여러 조각으로 나뉜다. 남은 공간이 넉넉해도 이렇게 나뉠 수 있다",
     S2,
     [chk('한 조각으로 받을 수 있는 이미지만 적었다',
          f'[ -f {D}/fit.txt ] && [ "$(tr -d " \\t\\r" < {D}/fit.txt | grep . | sed "s#.*/##" | sort -u)" = "$(cat /var/tmp/.lab_fit2)" ]')])

# 3 파티션보다 커진 XFS
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
a=$((150 + r % 4 * 50)); l=$((200 + r / 4 % 4 * 50)); k=$((r / 16 % 2 + 1)); d=$((16 + r / 32 % 4 * 8))
w=$(mktemp -d)
truncate -s 1G disk.img
s1=2048; s2=$((s1 + (a + 32) * 2048)); s3=$((s2 + (l + 64) * 2048))
printf 'label: gpt\nstart=%d, size=%dMiB, type=L, name=app\nstart=%d, size=%dMiB, type=L, name=logs\nstart=%d, type=L, name=data\n' $s1 $a $s2 $l $s3 | sfdisk -q disk.img
for p in "1 app" "2 logs" "3 data"; do
  n=${p% *}; set -- $(sfdisk -d disk.img | sed -n "s/^disk.img$n : start= *\([0-9]*\), size= *\([0-9]*\),.*/\1 \2/p")
  rm -f $w/fs; truncate -s $(($2 * 512)) $w/fs; mkfs.xfs -q -L ${p#* } $w/fs
  dd if=$w/fs of=disk.img bs=512 seek=$1 conv=sparse,notrunc status=none
done
rm -rf $w
sfdisk -d disk.img | grep -v '^device:' > /var/tmp/.lab_ok3
set -- $(sfdisk -d disk.img | sed -n "s/^disk.img$k : start= *\([0-9]*\), size= *\([0-9]*\),.*/\1 \2/p")
echo "$k $2" > /var/tmp/.lab_k3
echo ", $(($2 - d * 2048))" | sfdisk -q -N $k disk.img
printf 'disk.img (실제로는 /dev/sdc): 파티션 셋(app·logs·data) 모두 XFS.\n어제 작업자가 "나중에 다시 늘릴 테니" 하며 sfdisk 로 파티션 하나의 끝을 줄였다. 어느 것인지 기록이 없다.\n그 뒤로 XFS 하나가 마운트되지 않는다.\n파티션 사이의 빈 공간은 일부러 남겨 둔 예비 공간이다(쓰지 말 것).\n' > incident.txt''')

b.nt('파티션보다 커진 XFS 를 찾아 파티션 끝 되돌리기',
     f'`{D}/incident.txt` 를 보세요. `{D}/disk.img` 의 파티션 하나가 그 안의 XFS 보다 작아졌습니다. XFS 는 줄일 수 없고, 장치가 슈퍼블록에 적힌 크기보다 작으면 보통 마운트를 거부합니다.\n\n'
     '- 어느 파티션인지 찾아, 그 파티션의 **끝을 XFS 의 끝에 딱 맞게** 되돌리세요(크기가 XFS 크기와 같아야 합니다. 뒤의 예비 공간까지 늘리지 않습니다).\n'
     '- 그 파티션의 시작·종류·UUID·이름은 그대로입니다.\n'
     '- 다른 파티션과 디스크 식별자는 그대로 두고, XFS 는 다시 만들지 않습니다.',
     'XFS 의 크기는 슈퍼블록의 `dblocks`(블록 수) × `blocksize` 입니다. 이미지 안 파티션의 슈퍼블록은 `blkid -p -O 바이트오프셋` 으로 찾을 수 있고, '
     '`dd ... skip=시작섹터 count=크기` 로 파티션만 떼어 `xfs_db -r -c "sb 0" -c "p dblocks blocksize"` 를 보면 됩니다(실제 서버라면 `xfs_db -r /dev/sdc2`). '
     '파티션 크기는 `sfdisk -N 번호` 에 `, 섹터수` 를 주어 바꿉니다(시작은 비우면 그대로).',
     f"cd {D}; cat incident.txt; sfdisk -d disk.img\n"
     "for n in 1 2 3; do\n"
     "  set -- $(sfdisk -d disk.img | sed -n \"s/^disk.img$n : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p\")\n"
     "  dd if=disk.img bs=512 skip=$1 count=$2 status=none > /tmp/p$n.img\n"
     "  fs=$(xfs_db -r -c 'sb 0' -c 'p dblocks blocksize' /tmp/p$n.img 2>/dev/null | awk '{print $3}' | paste -sd' ' | awk '{print $1 * $2 / 512}')\n"
     "  echo \"$n 파티션 $2 섹터, XFS $fs 섹터\"; rm -f /tmp/p$n.img\n"
     "  [ \"$fs\" -gt \"$2\" ] && echo \"$n $fs\" > /tmp/short.txt   # 파티션보다 XFS 가 크다\n"
     "done\n"
     "set -- $(cat /tmp/short.txt)\n"
     "echo \", $2\" | sfdisk -N $1 disk.img          # 시작은 그대로, 크기를 XFS 섹터 수로\nsfdisk -d disk.img\n\n"
     "# 줄어든 쪽은 xfs_db 가 'data size check failed' 를 찍는다. 실제 서버라면 고친 뒤 partx -u /dev/sdc 로 커널에 알리고 xfs_repair -n 으로 점검한 뒤 마운트한다\n"
     "# 줄인 뒤 그 자리에 다른 파티션을 만들어 썼다면 XFS 끝부분이 덮였을 수 있다. 파티션 끝을 바꾸기 전에는 sfdisk -d 로 덤프를 남겨 둔다",
     S3,
     [chk('줄어든 파티션의 크기가 그 안 XFS 크기와 같고 시작·종류·UUID·이름이 그대로다',
          f'cd {D} && k=$(cut -d" " -f1 /var/tmp/.lab_k3) && n=$(sfdisk -d disk.img 2>/dev/null | grep "^disk.img$k ") && '
          'o=$(grep "^disk.img$k " /var/tmp/.lab_ok3) && [ "$(echo "$n" | sed "s/size= *[0-9]*, //")" = "$(echo "$o" | sed "s/size= *[0-9]*, //")" ] && '
          'set -- $(echo "$n" | sed -n "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p") && '
          'h=$(dd if=disk.img bs=512 skip=$1 count=1 status=none | od -An -tx1 -j 4 -N 16 | tr -d " \\n") && '
          '[ $(( 0x$(echo $h | cut -c9-24) * 0x$(echo $h | cut -c1-8) )) = $(($2 * 512)) ]'),
      chk('다른 파티션과 디스크 식별자가 그대로다',
          f'cd {D} && k=$(cut -d" " -f1 /var/tmp/.lab_k3) && [ "$(sfdisk -d disk.img 2>/dev/null | grep -v "^device:" | grep -v "^disk.img$k ")" = "$(grep -v "^disk.img$k " /var/tmp/.lab_ok3)" ]'),
      chk('세 XFS 가 다시 만들어지지 않았다(app·logs·data 이름표가 제자리에 있다)',
          f'cd {D} && for p in "1 app" "2 logs" "3 data"; do s=$(sfdisk -d disk.img 2>/dev/null | sed -n "s/^disk.img${{p% *}} : start= *\\([0-9]*\\),.*/\\1/p") && '
          '[ "$(blkid -p -O $((s * 512)) -s LABEL -o value disk.img 2>/dev/null)" = "${p#* }" ] || exit 1; done')])

# 4 논리 파티션을 지우면 당겨지는 번호
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
u=$((r % 2 + 5)); w=$(mktemp -d)
truncate -s 1G sdb.img
printf 'label: dos\nsize=150MiB, type=83\ntype=5\nsize=%dMiB, type=83\nsize=%dMiB, type=83\nsize=%dMiB, type=83\nsize=64MiB, type=82\n' \
  $((100 + r / 2 % 4 * 25)) $((100 + r / 8 % 4 * 25)) $((100 + r / 32 % 4 * 25)) | sfdisk -q sdb.img
for n in 1 5 6 7 8; do
  set -- $(sfdisk -d sdb.img | sed -n "s/^sdb.img$n : start= *\([0-9]*\), size= *\([0-9]*\),.*/\1 \2/p")
  rm -f $w/fs; truncate -s $(($2 * 512)) $w/fs
  if [ $n = 8 ]; then mkswap $w/fs >/dev/null 2>&1; else mkfs.xfs -q $w/fs; fi
  dd if=$w/fs of=sdb.img bs=512 seek=$1 conv=sparse,notrunc status=none
  echo "$n $1 $(blkid -p -s UUID -o value $w/fs)" >> /var/tmp/.lab_u4
done
rm -rf $w
sfdisk -d sdb.img | grep -v '^device:' > /var/tmp/.lab_d4; echo $u > /var/tmp/.lab_x4
if [ $u = 5 ]; then m5=/srv/old; m6=/srv/data; else m5=/srv/data; m6=/srv/old; fi
printf '# /etc/fstab (이 서버의 것을 옮겨 온 사본)\nUUID=6b1f0f3c-2d55-4f0e-9c7a-0c1d2e3f4a5b /         xfs   defaults          0 1\n/dev/sdb1   /srv/web   xfs   defaults          0 2\n/dev/sdb5   %s   xfs   defaults,noatime  0 2\n/dev/sdb6   %s   xfs   defaults,noatime  0 2\n/dev/sdb7   /srv/logs  xfs   defaults          0 2\n/dev/sdb8   none       swap  sw                0 0\n' $m5 $m6 > fstab
cp fstab /var/tmp/.lab_f4
printf 'sdb.img (실제로는 /dev/sdb, MBR): /srv/old 는 더 안 쓴다(데이터 옮김 끝남). 그 파티션을 지우고 fstab 에서도 뺀다.\n지운 자리는 비워 둔다. 나머지 파일시스템은 그대로 쓴다.\n' > notice.txt''')

b.nt('논리 파티션을 지우면 당겨지는 번호에 맞춰 fstab 고치기',
     f'`{D}/notice.txt` 대로 `{D}/sdb.img`(MBR)에서 `/srv/old` 의 파티션을 지우고, `{D}/fstab` 을 고치세요.\n\n'
     '- `/srv/old` 의 파티션 항목과 fstab 줄을 없앱니다. 다른 파티션의 위치·크기·종류와 디스크 식별자는 그대로입니다(빈 자리는 그대로 둡니다).\n'
     '- 남은 `/dev/sdb…` 줄은 모두 **지운 뒤에도 같은 파일시스템**을 가리키고, 앞으로 번호가 바뀌어도 깨지지 않게 `UUID=` 로 적습니다. 마운트 지점·종류·옵션·숫자 칸은 그대로입니다.\n'
     '- `/` 줄과 주석 줄은 그대로 둡니다.',
     'GPT 와 주 파티션(1~4)은 지워도 번호가 그대로지만, MBR 의 논리 파티션(5번부터)은 확장 파티션 안에 사슬로 이어져 있어 하나를 지우면 뒤 번호가 당겨집니다. '
     '그래서 **지우기 전에** 각 파티션의 파일시스템 UUID 를 적어 두세요. 이미지에서는 `blkid -p -O $((시작섹터 * 512)) -s UUID -o value 이미지` 로 읽고(실제 서버라면 `blkid /dev/sdb7`), '
     '지우기는 `sfdisk --delete 이미지 번호` 입니다. 스왑 파티션도 UUID 가 있습니다.',
     f"cd {D}; cat notice.txt fstab; sfdisk -d sdb.img\n"
     "x=$(awk '$2 == \"/srv/old\" {sub(\"/dev/sdb\", \"\", $1); print $1}' fstab)\n"
     "for n in 1 5 6 7 8; do\n"
     "  s=$(sfdisk -d sdb.img | sed -n \"s/^sdb.img$n : start= *\\([0-9]*\\),.*/\\1/p\")\n"
     "  echo \"/dev/sdb$n $(blkid -p -O $((s * 512)) -s UUID -o value sdb.img)\"\n"
     "done > uuids.txt; cat uuids.txt                 # 지우기 전에 번호와 UUID 를 짝지어 둔다\n"
     "sfdisk --delete sdb.img $x\n"
     "sfdisk -d sdb.img                               # 뒤 논리 파티션 번호가 하나씩 당겨졌다\n"
     "awk 'NR == FNR {u[$1] = $2; next} $1 ~ /^\\/dev\\/sdb/ {if ($2 == \"/srv/old\") next; $1 = \"UUID=\" u[$1]} {print}' uuids.txt fstab > fstab.new && mv fstab.new fstab\n"
     "cat fstab\n\n"
     "# 번호로 적어 둔 채 지우면 /dev/sdb7 자리에 옛 sdb8(스왑)이 오는 식으로 다른 장치를 마운트하려 들거나 부팅이 멈출 수 있다\n"
     "# 실제 서버라면 지운 뒤 partx -u /dev/sdb(또는 partprobe)로 커널에 알리고, mount -a 와 swapon -a 전에 findmnt --verify 로 fstab 을 점검한다\n"
     "# LABEL= 이나 PARTUUID= 도 번호와 무관하다. MBR 의 PARTUUID 는 '디스크식별자-번호' 꼴이라 논리 파티션을 지우면 이것도 바뀐다",
     S4,
     [chk('/srv/old 파티션만 사라지고 나머지는 위치·크기·종류와 디스크 식별자가 그대로다',
          f'cd {D} && x=$(cat /var/tmp/.lab_x4) && '
          '[ "$(sfdisk -d sdb.img 2>/dev/null | sed -n "s/^sdb.img[0-9]* : //p")" = "$(grep -v "^sdb.img$x " /var/tmp/.lab_d4 | sed -n "s/^sdb.img[0-9]* : //p")" ] && '
          '[ "$(sfdisk -d sdb.img 2>/dev/null | grep "^label-id:")" = "$(grep "^label-id:" /var/tmp/.lab_d4)" ]'),
      chk('남은 sdb 줄이 같은 파일시스템의 UUID= 로 바뀌고 /srv/old 줄이 없다',
          f'cd {D} && f=$(grep -v "^#" fstab | awk "NF") && ! echo "$f" | grep -q "/dev/sdb" && ! echo "$f" | awk "\\$2 == \\"/srv/old\\"" | grep -q . && '
          'for n in 1 5 6 7 8; do o=$(awk -v d=/dev/sdb$n "\\$1 == d" /var/tmp/.lab_f4) && m=$(echo "$o" | awk "{print \\$2}") && [ "$m" != /srv/old ] || continue; '
          'u=$(awk -v n=$n "\\$1 == n {print \\$3}" /var/tmp/.lab_u4) && '
          '[ "$(echo "$f" | awk -v m=$m "\\$2 == m" | awk "{\\$1 = \\$1; print}")" = "$(echo "$o" | awk -v u=UUID=$u "{\\$1 = u; print}")" ] || exit 1; done'),
      chk('/ 줄과 주석 줄이 그대로다',
          f'cd {D} && [ "$(grep -E "^#|^UUID=6b1f0f3c" fstab)" = "$(grep -E "^#|^UUID=6b1f0f3c" /var/tmp/.lab_f4)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /srv/st

# 파일 크기를 4KiB 블록 수로 바꾼다. 4MiB 면 1024 블록이다
cat request.txt
echo $((4 * 1024 / 4))

# 빈 조각을 길이(셋째 칸)순으로 늘어놓고 가장 큰 것만 본다
for f in db1.img db2.img db3.img; do echo $f; xfs_db -r -c 'freesp -d' $f | awk 'NF == 3' | sort -n -k3 | tail -1; done

# 가장 큰 조각이 그 블록 수 이상인 이미지를 적는다
printf '%s\\n' db2.img db3.img > fit.txt

# 1MiB = 256 블록(4KiB). freesp -s 의 'from to' 는 구간이라 요청 크기가 구간 가운데에 걸리면 -d 로 실제 길이를 본다
# 큰 조각이 없는 파일시스템에서는 미리 할당해도 파일이 여러 조각으로 나뉜다. 남은 공간이 넉넉해도 이렇게 나뉠 수 있다''',
    3: EX + '''cd /srv/st
cat incident.txt

# 파티션마다 start 와 size 를 본다
sfdisk -d disk.img

# 파티션 맨 앞의 슈퍼블록만 떼어 XFS 크기를 읽는다. start 를 바꿔 가며 세 번 한다
dd if=disk.img of=/tmp/sb bs=512 skip=2048 count=64
xfs_db -r -c 'sb 0' -c 'p dblocks blocksize' /tmp/sb

# dblocks x blocksize / 512 가 XFS 의 섹터 수다. 이 값이 파티션 size 보다 큰 것이 줄어든 파티션이다
echo $((64000 * 4096 / 512))

# 시작은 비워 두고 크기만 준다. -N 뒤가 파티션 번호다
echo ', 512000' | sfdisk -N 1 disk.img
sfdisk -d disk.img

# 줄어든 쪽은 xfs_db 가 'data size check failed' 를 찍는다. 실제 서버라면 고친 뒤 partx -u /dev/sdc 로 커널에 알리고 xfs_repair -n 으로 점검한 뒤 마운트한다
# 줄인 뒤 그 자리에 다른 파티션을 만들어 썼다면 XFS 끝부분이 덮였을 수 있다. 파티션 끝을 바꾸기 전에는 sfdisk -d 로 덤프를 남겨 둔다''',
    4: EX + '''cd /srv/st
cat notice.txt fstab

# 지우면 번호가 바뀌니 먼저 파티션마다 UUID 를 적어 둔다. start 값을 하나씩 넣는다
sfdisk -d sdb.img
for s in 2048 311296 518144 878592 1187840; do echo $s; blkid -p -O $((s * 512)) sdb.img; done

# /srv/old 의 번호를 지운다. 뒤 번호가 하나씩 당겨진다
sfdisk --delete sdb.img 6
sfdisk -d sdb.img

# 편집기로 fstab 을 열어 /srv/old 줄을 지우고 /dev/sdb… 를 적어 둔 UUID 로 바꾼다. 고친 모습은 이렇다
cat > fstab <<'EOF'
# /etc/fstab (이 서버의 것을 옮겨 온 사본)
UUID=6b1f0f3c-2d55-4f0e-9c7a-0c1d2e3f4a5b /         xfs   defaults          0 1
UUID=fd4b5c60-d006-4f33-8e47-35b754d10e41 /srv/web xfs defaults 0 2
UUID=4c31dba4-9371-491b-b2fa-4a6dd017dd74 /srv/data xfs defaults,noatime 0 2
UUID=65b1a2a2-134b-48a6-ad28-d39306eec071 /srv/logs xfs defaults 0 2
UUID=34ce1646-8e7c-4f63-896d-d817eddd3d6d none swap sw 0 0
EOF

# 번호로 적어 둔 채 지우면 /dev/sdb7 자리에 옛 sdb8(스왑)이 오는 식으로 다른 장치를 마운트하려 들거나 부팅이 멈출 수 있다
# 실제 서버라면 지운 뒤 partx -u /dev/sdb(또는 partprobe)로 커널에 알리고, mount -a 와 swapon -a 전에 findmnt --verify 로 fstab 을 점검한다
# LABEL= 이나 PARTUUID= 도 번호와 무관하다. MBR 의 PARTUUID 는 '디스크식별자-번호' 꼴이라 논리 파티션을 지우면 이것도 바뀐다''',
})

if __name__ == '__main__':
    preview(b)
