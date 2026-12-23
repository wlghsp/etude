import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1258: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 9 — 1148 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 약 30%.
# 비교한 세트: 1006, 1017, 1037(복제 디스크 식별자·종류와 이름), 1038(옵션 정해 XFS·UUID 바꾸기), 1044(파티션 종류 고치기, gpt-auto 언급), 1048, 1049(MBR 확장·논리 읽기),
#   1107(요구대로 mkfs.xfs: AG 수·블록·reflink), 1113, 1122(part-attrs GUID:63), 1126, 1133(mkfs.xfs 설정 파일·-N·relocate), 1141, 1148, 퀴즈 451~458, 579.
#   grep(new_sets·migrations·스냅숏): 'Linux home'·'server data'·4F68BCE3(발견 가능 파티션 종류 GUID), 'sfdisk -F'·list-free, 'mkfs.xfs ... -m uuid=',
#   inodesize·-i size=·dirblklog·-n size=·logblocks·-l size=, 확장 파티션 늘리기 — 모두 0건.
#   겹치지 않게: 1044 는 종류를 L 로 바꾸는 것만, 1122 는 속성 비트만 다룬다. 이 세트 1번은 systemd 발견 가능 파티션 종류(root 아키텍처·home·srv·swap)를 내용에 맞춰 붙인다.
#   1107·1038 은 AG 수·블록 크기·reflink 로 만들고, 2번은 inode·디렉터리 블록·로그 크기를 바꿔 다시 만들면서 UUID·레이블을 지킨다(-m uuid=).
#   3번은 sfdisk --append 가 가운데 틈이 아닌 마지막 파티션 뒤에 놓는 것을 보고 -F 로 틈을 골라 start= 를 준다. 4번은 MBR 확장 파티션을 늘려 논리 파티션(스왑)을 더한다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2·xfsprogs 5.13, python3 있음, parted·sgdisk 없음). 마운트·losetup 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c): sfdisk --part-type 은 GUID 와 'Linux server data' 같은 이름, H(home) 줄임말을 받는다. sfdisk -d 는 GUID 를 대문자로 찍는다.
#   GPT 에 가운데 틈이 있어도 echo 'size=..' | sfdisk --append 는 마지막 파티션 뒤에 새 파티션을 놓았다. sfdisk -F 는 틈마다 Start End Sectors Size 를 찍는다.
#   mkfs.xfs 5.13: -i size 최대 2048, -n size 최대 64k, -l size=1m 은 너무 작다고 거부. -N 은 이미 XFS 가 있는 파일에도 -f 없이 설정만 찍고 0 으로 끝난다.
#   -m uuid= 와 -L 로 옛 UUID·레이블을 그대로 줄 수 있다(xfs_admin -U·-L 로 나중에 바꿔도 같다).
#   MBR 의 주 파티션 칸 넷이 다 차고 확장 파티션이 꽉 차 있으면 --append 는 'No free sectors available' 로 실패하고, echo ', +' | sfdisk -N 확장번호 는
#   바로 뒤 빈 공간까지 확장 파티션을 늘린다. 그 뒤 --append 하면 논리 파티션 7 이 옛 확장 끝에서 1MiB 뒤에 생긴다. mkswap 은 파일 크기/쪽 크기 - 1 을 1028바이트(u32)에 적는다.

D = '/srv/pt'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

GL = '0FC63DAF-8483-4772-8E79-3D69D8477DE4'

b = SetBuilder(1258, '이미 쓰는 디스크의 구성 바꾸기: systemd 가 찾는 파티션 종류, UUID 를 지키며 XFS 다시 만들기, 가운데 빈 틈에 파티션 넣기, 확장 파티션 늘려 스왑 더하기',
               '이미지 파일로 디스크 도구를 다룹니다. 파티션 내용에 맞춰 systemd 가 알아보는 GPT 종류를 붙이고, 메타데이터가 많은 용도에 맞게 XFS 를 다시 만들되 UUID·레이블은 지키고, '
               '디스크 끝 공간은 남긴 채 가운데 빈 틈에 새 파티션을 넣고, 칸이 다 찬 MBR 디스크에서 확장 파티션을 늘려 스왑 파티션을 더합니다.',
               'linux', '스토리지', 71, 0, '🧩',
               [{"title": "systemd-gpt-auto-generator(8)", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd-gpt-auto-generator.html"},
                {"title": "UAPI: Discoverable Partitions Specification", "url": "https://uapi-group.org/specifications/specs/discoverable_partitions_specification/"},
                {"title": "sfdisk(8): --part-type, -F, --append, -N", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "mkfs.xfs(8)", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}], 1258)
b.use_case = 'systemd 가 파티션 종류로 root·home·srv·swap 을 찾게 하고, UUID 를 지키며 XFS 를 다시 만들고, 빈 틈을 골라 파티션을 넣고, MBR 확장 파티션을 늘려 스왑을 더할 수 있어요.'

# 1 발견 가능 파티션 종류
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
if [ $((r % 2)) = 0 ]; then arch=x86_64; rg=4F68BCE3-E8CD-4DB1-96E7-FBCAF984B709; else arch=aarch64; rg=B921B045-1DF0-41C3-AF44-4C6F280D3FAE; fi
w=$(mktemp -d)
truncate -s 1G disk.img
set -- $(printf '%s\n' root home srv swap backup | awk -v s=$r 'BEGIN {srand(s)} {print rand(), $0}' | sort -n | cut -d' ' -f2)
{ echo 'label: gpt'; echo 'size=64MiB, type=U, name=esp'
  for x in "$@"; do case $x in root) echo 'size=240MiB, type=L';; swap) echo 'size=64MiB, type=L';; backup) echo 'size=160MiB, type=H';; *) echo 'size=160MiB, type=L';; esac; done; } | sfdisk -q disk.img
n=2; for x in "$@"; do
  set -- $(sfdisk -d disk.img | sed -n "s/^disk.img$n : start= *\([0-9]*\), size= *\([0-9]*\),.*/\1 \2/p")
  rm -f $w/fs; truncate -s $(($2 * 512)) $w/fs
  if [ $x = swap ]; then mkswap $w/fs >/dev/null 2>&1; else mkfs.xfs -q -L $x $w/fs; fi
  dd if=$w/fs of=disk.img bs=512 seek=$1 conv=sparse,notrunc status=none
  case $x in root) g=$rg;; home) g=933AC7E1-2EB4-4F13-B844-0E14E2AEF915;; srv) g=3B8F8425-20E0-4F3B-907F-1A25A76F98E8;; swap) g=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F;; *) g=0FC63DAF-8483-4772-8E79-3D69D8477DE4;; esac
  echo "$n $x $g" >> /var/tmp/.lab_t1; n=$((n + 1))
done
rm -rf $w
sfdisk -d disk.img | grep -v '^device:' | sed 's/type=[0-9A-F-]*, //' > /var/tmp/.lab_d1
sfdisk -d disk.img | grep '^disk.img1 ' > /var/tmp/.lab_e1
printf 'disk.img (실제로는 새 서버의 시스템 디스크 /dev/nvme0n1)\narch: %s\n/etc/fstab 없이 systemd-gpt-auto-generator 가 파티션 종류를 보고 루트·/home·/srv·스왑을 찾게 한다.\nbackup 파티션은 사람이 필요할 때만 손으로 마운트한다(자동으로 마운트되면 안 됨).\n' $arch > notes.txt''')

b.nt('systemd 가 파티션 종류로 root·home·srv·swap 을 찾게 하기',
     f'`{D}/disk.img` 는 fstab 없이 부팅할 서버의 디스크입니다(`{D}/notes.txt`). systemd 의 **발견 가능 파티션(Discoverable Partitions)** 규칙은 GPT 파티션 **종류 GUID** 로 역할을 정합니다. '
     '흔한 `Linux filesystem` 종류는 아무 역할도 아니라 자동으로 마운트되지 않습니다.\n\n'
     '- 파티션 2~6 의 **내용**을 보고 루트·`/home`·`/srv`·스왑 파티션에 맞는 종류를 붙이세요. 루트는 `notes.txt` 의 아키텍처용 종류여야 합니다.\n'
     '- `backup` 파티션은 자동으로 마운트되면 안 되니 `Linux filesystem` 종류로 둡니다(지금 종류가 맞는지 보세요).\n'
     '- 파티션 위치·크기·UUID·이름, ESP(1번)와 디스크 식별자는 그대로 둡니다.',
     '파티션마다 든 것은 `blkid -p -O $((시작섹터 * 512)) 이미지` 로 봅니다(TYPE·LABEL). 종류 목록은 `sfdisk --list-types --label gpt` 에 있고, '
     '`sfdisk --part-type 이미지 번호 GUID` 로 종류만 바꿉니다(`"Linux home"` 같은 이름도 받습니다). 루트 종류는 아키텍처마다 GUID 가 다릅니다.',
     f"cd {D}; cat notes.txt; sfdisk -l disk.img\n"
     "sfdisk --list-types --label gpt | grep -E 'Linux (root \\((x86-64|ARM-64)\\)|home|server data|swap|filesystem)'\n"
     "case $(sed -n 's/^arch: //p' notes.txt) in aarch64) R=B921B045-1DF0-41C3-AF44-4C6F280D3FAE ;; *) R=4F68BCE3-E8CD-4DB1-96E7-FBCAF984B709 ;; esac\n"
     "for n in 2 3 4 5 6; do\n"
     "  s=$(sfdisk -d disk.img | sed -n \"s/^disk.img$n : start= *\\([0-9]*\\),.*/\\1/p\")\n"
     "  t=$(blkid -p -O $((s * 512)) -s TYPE -o value disk.img); l=$(blkid -p -O $((s * 512)) -s LABEL -o value disk.img)\n"
     "  echo \"$n $t $l\"\n"
     "  case \"$t:$l\" in\n"
     "    swap:*) g=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F ;;     # Linux swap\n"
     "    xfs:root) g=$R ;;                                      # Linux root (x86-64 또는 ARM-64)\n"
     "    xfs:home) g=933AC7E1-2EB4-4F13-B844-0E14E2AEF915 ;;    # Linux home\n"
     "    xfs:srv) g=3B8F8425-20E0-4F3B-907F-1A25A76F98E8 ;;     # Linux server data\n"
     f"    *) g={GL} ;;          # Linux filesystem(역할 없음)\n"
     "  esac\n"
     "  sfdisk -q --part-type disk.img $n $g\n"
     "done\nsfdisk -l disk.img\n\n"
     "# backup 은 처음에 'Linux home' 종류였다. 그대로 두면 이 파티션이 /home 후보가 된다\n"
     "# 사양상 /home·/srv 는 루트와 같은 디스크에 있고 fstab 에 그 마운트 지점이 없을 때 자동으로 마운트되고, 루트는 커널 명령줄에 root= 가 없을 때 찾는다(이 실습 장비에서 부팅해 보지는 않음)\n"
     "# 같은 종류가 한 디스크에 둘 있으면 어느 것을 쓸지 모호해지니 역할마다 하나씩만 둔다",
     S1,
     [chk('루트·/home·/srv·스왑 파티션에 맞는 종류가 붙었다(루트는 notes.txt 의 아키텍처용)',
          f'cd {D} && while read n x g; do [ $x = backup ] && continue; '
          '[ "$(sfdisk -d disk.img 2>/dev/null | sed -n "s/^disk.img$n : .*type=\\([0-9A-Fa-f-]*\\).*/\\1/p" | tr a-f A-F)" = "$g" ] || exit 1; done < /var/tmp/.lab_t1'),
      chk('backup 파티션은 Linux filesystem 종류다',
          f'cd {D} && n=$(awk \'$2 == "backup" {{print $1}}\' /var/tmp/.lab_t1) && '
          f'[ "$(sfdisk -d disk.img 2>/dev/null | sed -n "s/^disk.img$n : .*type=\\([0-9A-Fa-f-]*\\).*/\\1/p" | tr a-f A-F)" = {GL} ]'),
      chk('위치·크기·UUID·이름·ESP·디스크 식별자가 그대로다',
          f'cd {D} && [ "$(sfdisk -d disk.img 2>/dev/null | grep -v "^device:" | sed "s/type=[0-9A-Fa-f-]*, //")" = "$(cat /var/tmp/.lab_d1)" ] && '
          '[ "$(sfdisk -d disk.img 2>/dev/null | grep "^disk.img1 ")" = "$(cat /var/tmp/.lab_e1)" ]')])

# 2 UUID·레이블을 지키며 XFS 다시 만들기
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
i=$(echo 1024 2048 | cut -d' ' -f$((r % 2 + 1))); k=$(echo 16 32 64 | cut -d' ' -f$((r / 2 % 3 + 1))); l=$(echo 64 96 128 | cut -d' ' -f$((r / 6 % 3 + 1)))
lb=mq$(printf %04d $((r % 10000)))
truncate -s 2G spool.img && mkfs.xfs -q -L $lb spool.img
u=$(xfs_admin -u spool.img | sed 's/^UUID = //')
echo "$u $lb $i $k $l" > /var/tmp/.lab_x2
printf '# /etc/fstab\nUUID=%s /var/spool/mq xfs defaults,noatime 0 2\n' $u > fstab
printf 'spool.img (실제로는 /dev/sdd1): 메일 큐 서버의 큐 XFS. 지금은 기본값으로 만들어져 있다. 안의 데이터는 이미 다른 서버로 옮겼다(지워도 됨).\n다시 만들 때 요구 사항:\n- 디렉터리 하나에 파일이 수백만 개 생긴다 → 디렉터리 블록 %dKiB\n- 파일마다 확장 속성(xattr)을 여러 개 붙인다 → inode 크기 %d바이트\n- 작은 메타데이터 쓰기가 아주 많다 → 내부 로그 %dMiB\n- 데이터 블록은 4KiB 그대로\nfstab 은 UUID 로, 모니터링은 레이블로 이 파일시스템을 찾는다.\n' $k $i $l > request.txt''')

b.nt('메타데이터가 많은 용도에 맞게 XFS 를 다시 만들되 UUID·레이블은 그대로',
     f'`{D}/request.txt` 대로 `{D}/spool.img` 의 XFS 를 **다시 만드세요**(데이터는 지워도 됩니다).\n\n'
     '- 디렉터리 블록 크기, inode 크기, 내부 로그 크기가 요구값이어야 합니다. 데이터 블록은 4KiB 입니다.\n'
     f'- `{D}/fstab` 이 UUID 로, 모니터링이 레이블로 찾으니 **UUID 와 레이블은 지금 것 그대로**여야 합니다(fstab 은 고치지 않습니다).',
     'mkfs.xfs 의 `-i size=`(inode), `-n size=`(디렉터리 블록, naming), `-l size=`(로그)를 봅니다. 만들기 전에 `-N` 을 붙이면 실제로 쓰지 않고 결과 설정만 보여 줍니다. '
     '다시 만들면 새 UUID 가 생기니, 먼저 `xfs_admin -u -l` 로 옛 값을 적어 두고 `-m uuid=` 와 `-L` 로 주거나, 만든 뒤 `xfs_admin -U`·`-L` 로 되돌립니다. '
     '이미 XFS 가 있는 곳에 만들려면 `-f` 가 필요합니다. 확인은 `xfs_info` 나 `xfs_db -r -c "sb 0" -c "p inodesize dirblklog logblocks"`.',
     f"cd {D}; cat request.txt fstab; xfs_info spool.img\n"
     "set -- $(sed -n 's/.*디렉터리 블록 \\([0-9]*\\)KiB.*/\\1/p; s/.*inode 크기 \\([0-9]*\\)바이트.*/\\1/p; s/.*내부 로그 \\([0-9]*\\)MiB.*/\\1/p' request.txt)\n"
     "u=$(xfs_admin -u spool.img | sed 's/^UUID = //'); l=$(xfs_admin -l spool.img | sed 's/^label = \"\\(.*\\)\"$/\\1/'); echo \"$u $l\"   # 옛 값을 먼저 적어 둔다\n"
     "mkfs.xfs -N -f -b size=4096 -n size=${1}k -i size=$2 -l size=${3}m -L \"$l\" -m uuid=$u spool.img   # 미리 보기(쓰지 않음)\n"
     "mkfs.xfs -q -f -b size=4096 -n size=${1}k -i size=$2 -l size=${3}m -L \"$l\" -m uuid=$u spool.img\n"
     "xfs_info spool.img; xfs_admin -u -l spool.img\n\n"
     "# naming bsize 가 디렉터리 블록, meta-data isize 가 inode, log blocks × bsize 가 로그 크기다. sb 의 dirblklog 는 블록 크기의 2의 거듭제곱 배(16KiB 면 2)\n"
     "# 큰 inode 는 확장 속성을 inode 안에 담을 여지가 커진다. 디렉터리 블록·inode 크기는 만든 뒤 바꿀 수 없어 이렇게 다시 만든다\n"
     "# 이 버전에서 -i size 는 2048, -n size 는 64k 까지 받았다. UUID 를 그대로 주는 것은 옛 파일시스템을 지우고 새로 만들 때만 한다(두 장치가 같은 UUID 를 가지면 안 된다)",
     S2,
     [chk('디렉터리 블록·inode·로그 크기가 요구값이고 데이터 블록이 4KiB 다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_x2) && v=$(xfs_db -r -c "sb 0" -c "p blocksize inodesize dirblklog logblocks" spool.img 2>/dev/null | awk "{{print \\$3}}" | paste -sd" ") && '
          'set -- $3 $4 $5 $v && [ $4 = 4096 ] && [ $5 = $1 ] && [ $(($4 << $6)) = $(($2 * 1024)) ] && [ $(($7 * $4)) = $(($3 * 1048576)) ]'),
      chk('UUID 와 레이블이 예전 그대로다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_x2) && [ "$(xfs_admin -u spool.img 2>/dev/null)" = "UUID = $1" ] && [ "$(xfs_admin -l spool.img 2>/dev/null)" = "label = \\"$2\\"" ]'),
      chk('XFS 가 온전하고 fstab 은 그대로다',
          f'cd {D} && xfs_repair -n spool.img >/dev/null 2>&1 && set -- $(cat /var/tmp/.lab_x2) && [ "$(grep -v "^#" fstab)" = "UUID=$1 /var/spool/mq xfs defaults,noatime 0 2" ]')])

# 3 가운데 빈 틈에 파티션 넣기
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
x=$(echo 40 48 56 64 | cut -d' ' -f$((r % 4 + 1))); a=$((16 + r / 4 % 4 * 16)); c=$((a + 16 + r / 16 % 3 * 16))
set -- $(printf '%s\n' $((x - 8)) $((x + a)) $((x + c)) | awk -v s=$r 'BEGIN {srand(s)} {print rand(), $0}' | sort -n | cut -d' ' -f2)
truncate -s 2G disk.img
s=1; p=1; { echo 'label: gpt'
  for g in "256 $1" "200 $2" "200 $3" "300 0"; do z=${g% *}; q=${g#* }
    echo "start=$((s * 2048)), size=${z}MiB, type=L, name=vol$p"
    [ "$q" = $((x + a)) ] && echo $(((s + z) * 2048)) > /var/tmp/.lab_s3
    s=$((s + z + q)); p=$((p + 1)); done; } | sfdisk -q disk.img
echo $x > /var/tmp/.lab_n3
sfdisk -d disk.img | grep -v '^device:' > /var/tmp/.lab_d3
printf 'disk.img (실제로는 /dev/sdb, GPT): 빌드 캐시용 새 파티션을 하나 만든다.\n- 이름 cache, 크기 %dMiB, 종류 Linux filesystem\n- 디스크 끝의 빈 공간은 vol4 를 나중에 키우려고 남겨 둔다(쓰지 말 것)\n- 예전에 파티션을 지워 생긴 가운데 빈 틈 가운데 cache 가 들어가는 가장 작은 틈의 맨 앞에 둔다(큰 틈은 다음을 위해 남김)\n' $x > request.txt''')

b.nt('디스크 끝은 남기고 가운데 빈 틈에 새 파티션 넣기',
     f'`{D}/request.txt` 대로 `{D}/disk.img` 에 `cache` 파티션을 더하세요. 이 디스크에는 예전에 지운 파티션 자리가 빈 틈으로 남아 있습니다.\n\n'
     '- `cache` 는 요청한 크기·종류이고, **들어갈 수 있는 가장 작은 가운데 틈의 맨 앞**에서 시작해야 합니다. 디스크 끝 빈 공간은 쓰지 않습니다.\n'
     '- 다른 파티션(vol1~vol4)과 디스크 식별자는 그대로 두고, 파티션은 `cache` 하나만 더합니다.',
     '`sfdisk -F 이미지`(`--list-free`)는 빈 틈마다 시작·끝 섹터와 크기를 보여 줍니다. '
     '`echo "size=..." | sfdisk --append 이미지` 에 시작을 주지 않으면 sfdisk 가 자리를 고르니, 어디에 놓이는지 먼저 사본에 해 보세요. 시작은 `start=섹터` 로 줄 수 있습니다.',
     f"cd {D}; cat request.txt; sfdisk -l disk.img\n"
     "sfdisk -F disk.img                       # 가운데 틈 셋과 끝의 큰 공간\n"
     "x=$(sed -n 's/.*크기 \\([0-9]*\\)MiB.*/\\1/p' request.txt)\n"
     "s=$(sfdisk -F disk.img | awk -v n=$((x * 2048)) '$1 ~ /^[0-9]+$/ && $3 >= n {print $3, $1}' | sort -n | head -1 | cut -d' ' -f2)\n"
     "echo \"start=$s, size=${x}MiB, type=L, name=cache\" | sfdisk --append disk.img\n"
     "sfdisk -d disk.img; sfdisk -F disk.img\n\n"
     "# 끝 공간은 -F 의 마지막 줄이고, 그보다 작은 가운데 틈만 sort 에서 앞에 온다(끝 공간이 가장 크다)\n"
     "# 시작을 주지 않으면 sfdisk 2.37 은 가운데 틈이 아니라 마지막 파티션(vol4) 뒤에 놓았다. 그러면 vol4 를 키울 수 없게 된다\n"
     "# GPT 는 번호와 디스크 위의 순서가 따로라 cache 는 비어 있는 다음 번호(5)를 받는다. 번호를 디스크 순서로 맞추려면 sfdisk -r",
     S3,
     [chk('cache 파티션이 요청한 크기·종류로, 가장 작은 맞는 틈의 맨 앞에 있다',
          f'cd {D} && l=$(sfdisk -d disk.img 2>/dev/null | grep \'name="cache"\') && [ $(echo "$l" | grep -c .) = 1 ] && '
          'set -- $(echo "$l" | sed -n "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\), type=\\([0-9A-F-]*\\),.*/\\1 \\2 \\3/p") && '
          f'[ "$1" = "$(cat /var/tmp/.lab_s3)" ] && [ "$2" = $(($(cat /var/tmp/.lab_n3) * 2048)) ] && [ "$3" = {GL} ]'),
      chk('vol1~vol4 와 디스크 식별자가 그대로이고 더해진 파티션은 cache 하나다',
          f'cd {D} && [ "$(sfdisk -d disk.img 2>/dev/null | grep -v "^device:" | grep -v \'name="cache"\')" = "$(cat /var/tmp/.lab_d3)" ]')])

# 4 확장 파티션을 늘려 논리 파티션(스왑) 더하기
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
g=$((160 + r % 4 * 20)); x=$((g - 40 + r / 4 % 3 * 10)); a=$(((1 + 100 + 300 + g) * 2048))
truncate -s 1G sdb.img
printf 'label: dos\nsize=100MiB, type=83\nsize=300MiB, type=5\nstart=%d, size=200MiB, type=83\nstart=%d, size=100MiB, type=83\nsize=%dMiB, type=83\ntype=83\n' \
  $a $((a + 200 * 2048)) $((100 + r / 16 % 3 * 20)) | sfdisk -q sdb.img
sfdisk -d sdb.img | grep -v '^device:' > /var/tmp/.lab_d4
u=$(cat /proc/sys/kernel/random/uuid)
echo "$x $u $(getconf PAGESIZE) $a" > /var/tmp/.lab_x4
printf '# /etc/fstab (sdb 부분)\n/dev/sdb1   /srv/app   xfs   defaults   0 2\n/dev/sdb3   /srv/db    xfs   defaults   0 2\n/dev/sdb4   /srv/logs  xfs   defaults   0 2\n/dev/sdb5   /srv/web   xfs   defaults   0 2\n/dev/sdb6   /srv/cache xfs   defaults   0 2\n# 새 스왑(파티션은 아직 없음)\nUUID=%s   none   swap   sw   0 0\n' $u > fstab
cp fstab /var/tmp/.lab_f4
printf 'sdb.img (실제로는 /dev/sdb, MBR): 메모리가 모자라 %dMiB 스왑 파티션을 더한다.\nfstab 에는 동료가 새 스왑 줄을 미리 넣어 두었다(UUID 그대로 쓸 것, fstab 은 고치지 않음).\n있는 파티션은 모두 쓰는 중이라 옮기거나 크기를 바꾸면 안 된다.\n' $x > notice.txt''')

b.nt('칸이 다 찬 MBR 디스크에서 확장 파티션을 늘려 스왑 파티션 더하기',
     f'`{D}/notice.txt` 대로 `{D}/sdb.img`(MBR)에 스왑 파티션을 더하세요. 그냥 파티션을 더하려 하면 실패합니다. 왜 실패하는지부터 보세요.\n\n'
     '- 새 파티션은 요청한 크기(MiB)이고 종류는 `82`(Linux swap)입니다.\n'
     f'- 그 파티션에 스왑 영역을 만들되 UUID 는 `{D}/fstab` 의 새 스왑 줄에 적힌 값이어야 하고, 스왑 영역 크기가 파티션 크기와 맞아야 합니다.\n'
     '- 있는 파티션(1·3·4·5·6)의 위치·크기·종류와 디스크 식별자, 확장 파티션의 시작, `fstab` 은 그대로 둡니다.',
     'MBR 의 칸은 넷뿐이고 하나는 확장(extended, 종류 5) 파티션입니다. 더 나누려면 확장 파티션 **안에** 논리 파티션을 만들어야 하는데, 확장 파티션이 꽉 차 있으면 자리가 없습니다. '
     '`sfdisk -F` 로 빈 공간이 어디 있는지 보고, 확장 파티션 바로 뒤라면 `sfdisk -N 확장번호` 에 `, +` 를 주어 끝을 늘릴 수 있습니다. '
     '스왑 영역은 실제 서버라면 `mkswap -U UUID /dev/sdb7` 이고, 이미지에서는 파티션 크기의 파일에 `mkswap -U` 를 한 뒤 `dd ... seek=시작섹터 conv=notrunc` 로 넣습니다. 확인은 `blkid -p -O 바이트오프셋`.',
     f"cd {D}; cat notice.txt fstab; sfdisk -l sdb.img\n"
     "x=$(sed -n 's/.*모자라 \\([0-9]*\\)MiB.*/\\1/p' notice.txt)\n"
     "echo \"size=${x}MiB, type=82\" | sfdisk --no-act --append sdb.img   # 'No free sectors available' — 주 칸 넷이 다 찼고 확장 파티션도 꽉 찼다\n"
     "sfdisk -F sdb.img                        # 확장 파티션(2) 바로 뒤에 빈 공간이 있다\n"
     "echo ', +' | sfdisk -N 2 sdb.img         # 확장 파티션 끝을 다음 파티션(3) 앞까지 늘린다. 시작은 그대로\n"
     "echo \"size=${x}MiB, type=82\" | sfdisk --append sdb.img   # 이번에는 확장 안의 논리 파티션 7 이 된다\n"
     "set -- $(sfdisk -d sdb.img | sed -n 's/^sdb.img7 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p')\n"
     "u=$(awk '$3 == \"swap\" {sub(\"UUID=\", \"\", $1); print $1}' fstab)\n"
     "t=$(mktemp); truncate -s $(($2 * 512)) $t; mkswap -U $u $t; dd if=$t of=sdb.img bs=512 seek=$1 conv=sparse,notrunc status=none; rm -f $t\n"
     "blkid -p -O $(($1 * 512)) sdb.img; sfdisk -l sdb.img\n\n"
     "# 논리 파티션 앞에는 EBR(사슬의 다음 칸을 적는 섹터)이 놓여 옛 확장 끝에서 1MiB 뒤에 시작했다\n"
     "# 실제 서버라면 partx -a /dev/sdb(또는 partprobe)로 커널에 알리고 mkswap -U UUID /dev/sdb7, swapon -a 로 켠다\n"
     "# 빈 공간이 확장 파티션 바로 뒤가 아니면 이 방법이 안 된다. 칸 문제를 근본적으로 없애려면 GPT 로 옮긴다",
     S4,
     [chk('요청한 크기의 종류 82 논리 파티션이 하나 생겼고 확장 파티션의 시작은 그대로다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_x4) && l=$(sfdisk -d sdb.img 2>/dev/null | grep "type=82") && [ $(echo "$l" | grep -c .) = 1 ] && '
          'echo "$l" | grep -q "^sdb.img\\([5-9]\\|[1-9][0-9]\\) " && [ "$(echo "$l" | sed -n "s/.*size= *\\([0-9]*\\),.*/\\1/p")" = $(($1 * 2048)) ] && '
          '[ "$(sfdisk -d sdb.img | sed -n "s/^sdb.img2 : start= *\\([0-9]*\\),.*type=5$/\\1/p")" = "$(sed -n "s/^sdb.img2 : start= *\\([0-9]*\\),.*/\\1/p" /var/tmp/.lab_d4)" ]'),
      chk('새 파티션에 fstab 의 UUID 로 스왑 영역이 있고 크기가 파티션과 맞다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_x4) && u=$2 && p=$3 && l=$(sfdisk -d sdb.img 2>/dev/null | grep "type=82") && '
          'set -- $(echo "$l" | sed -n "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p") && [ -n "$2" ] && '
          '[ "$(blkid -p -O $(($1 * 512)) -s TYPE -o value sdb.img 2>/dev/null)" = swap ] && [ "$(blkid -p -O $(($1 * 512)) -s UUID -o value sdb.img 2>/dev/null)" = "$u" ] && '
          '[ "$(od -An -tu4 -j $(($1 * 512 + 1028)) -N 4 sdb.img | tr -d " ")" = $(($2 * 512 / p - 1)) ]'),
      chk('있는 파티션·디스크 식별자·fstab 이 그대로다',
          f'cd {D} && [ "$(sfdisk -d sdb.img 2>/dev/null | grep -v "^device:" | grep -v "^sdb.img2 " | grep -v "type=82")" = "$(grep -v "^sdb.img2 " /var/tmp/.lab_d4)" ] && '
          'cmp -s fstab /var/tmp/.lab_f4')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/pt
cat notes.txt

# 파티션마다 든 것을 본다. start 값을 하나씩 넣는다
sfdisk -d disk.img
for s in 133120 460800 591872 919552 1411072; do echo $s; blkid -p -O $((s * 512)) disk.img; done

# 붙일 수 있는 종류 이름을 본다
sfdisk --list-types --label gpt | grep Linux

# 레이블이 root, home, srv, backup 인 파티션과 스왑 파티션의 번호에 맞는 종류를 붙인다. ARM 이면 Linux root (ARM-64) 다
sfdisk --part-type disk.img 5 "Linux root (x86-64)"
sfdisk --part-type disk.img 4 "Linux home"
sfdisk --part-type disk.img 2 "Linux server data"
sfdisk --part-type disk.img 3 "Linux swap"
sfdisk --part-type disk.img 6 "Linux filesystem"
sfdisk -l disk.img

# backup 은 처음에 'Linux home' 종류였다. 그대로 두면 이 파티션이 /home 후보가 된다
# 사양상 /home·/srv 는 루트와 같은 디스크에 있고 fstab 에 그 마운트 지점이 없을 때 자동으로 마운트되고, 루트는 커널 명령줄에 root= 가 없을 때 찾는다(이 실습 장비에서 부팅해 보지는 않음)
# 같은 종류가 한 디스크에 둘 있으면 어느 것을 쓸지 모호해지니 역할마다 하나씩만 둔다''',
    2: EX + '''cd /srv/pt
cat request.txt

# 지금 UUID 와 레이블을 적어 둔다
xfs_admin -u -l spool.img

# -n 은 디렉터리 블록, -i 는 inode, -l 은 로그 크기다. 옛 UUID 와 레이블을 그대로 준다
mkfs.xfs -f -n size=16k -i size=1024 -l size=64m -m uuid=25e916ec-5f66-4993-bcb7-ac68a65bbf3c -L mq0417 spool.img

xfs_info spool.img
xfs_admin -u -l spool.img

# naming bsize 가 디렉터리 블록, meta-data isize 가 inode, log blocks × bsize 가 로그 크기다. sb 의 dirblklog 는 블록 크기의 2의 거듭제곱 배(16KiB 면 2)
# 큰 inode 는 확장 속성을 inode 안에 담을 여지가 커진다. 디렉터리 블록·inode 크기는 만든 뒤 바꿀 수 없어 이렇게 다시 만든다
# 이 버전에서 -i size 는 2048, -n size 는 64k 까지 받았다. UUID 를 그대로 주는 것은 옛 파일시스템을 지우고 새로 만들 때만 한다(두 장치가 같은 UUID 를 가지면 안 된다)''',
    3: EX + '''cd /srv/pt
cat request.txt

# 빈 틈을 본다. 맨 아래는 디스크 끝 공간이라 쓰지 않는다
sfdisk -F disk.img

# 요청한 크기가 들어가는 가장 작은 틈의 Start 를 준다. 56MiB 는 56 x 2048 = 114688 섹터다
echo 'start=1722368, size=56MiB, type=L, name=cache' | sfdisk --append disk.img
sfdisk -d disk.img

# 시작을 주지 않으면 sfdisk 2.37 은 가운데 틈이 아니라 마지막 파티션(vol4) 뒤에 놓았다. 그러면 vol4 를 키울 수 없게 된다
# GPT 는 번호와 디스크 위의 순서가 따로라 cache 는 비어 있는 다음 번호(5)를 받는다. 번호를 디스크 순서로 맞추려면 sfdisk -r''',
    4: EX + '''cd /srv/pt
cat notice.txt fstab

# 빈 공간이 확장 파티션(2번) 바로 뒤에 있다. 확장 파티션을 그만큼 늘린다
sfdisk -d sdb.img
sfdisk -F sdb.img
echo ', +' | sfdisk -N 2 sdb.img

# 이제 확장 파티션 안에 논리 파티션 7번이 만들어진다. start 를 봐 둔다
echo 'size=180MiB, type=82' | sfdisk --append sdb.img
sfdisk -d sdb.img

# 같은 크기의 파일에 fstab 의 UUID 로 스왑을 만들어 7번 파티션 자리에 넣는다
truncate -s 180M /tmp/swap.img
mkswap -U 5509c9cf-0707-46d9-bbb5-3718c7ce8186 /tmp/swap.img
dd if=/tmp/swap.img of=sdb.img bs=512 seek=823296 conv=notrunc
blkid -p -O $((823296 * 512)) sdb.img

# 논리 파티션 앞에는 EBR(사슬의 다음 칸을 적는 섹터)이 놓여 옛 확장 끝에서 1MiB 뒤에 시작했다
# 실제 서버라면 partx -a /dev/sdb(또는 partprobe)로 커널에 알리고 mkswap -U UUID /dev/sdb7, swapon -a 로 켠다
# 빈 공간이 확장 파티션 바로 뒤가 아니면 이 방법이 안 된다. 칸 문제를 근본적으로 없애려면 GPT 로 옮긴다''',
})

if __name__ == '__main__':
    preview(b)
