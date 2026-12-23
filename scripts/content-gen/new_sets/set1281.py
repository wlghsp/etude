import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1281: 스토리지 단원 70(파일시스템과 마운트 도구) 실습 4개(퀴즈 없음). 단원 70 은 실습 33.5%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
#   같은 시각 1283(같은 단원)이 따로 쓰여 이 세트는 ext4·e2fsprogs 주제만 맡는다.
# 비교한 세트(단원 70 전부): 퀴즈 592·443(mke2fs 옵션, -i 개념)·450·446·447·448·444·445(tune2fs -r·-u·-o 개념)·449·442,
#   실습 1045(mke2fs -d·-m 0·최소 크기), 1044(blkid -O 파티션), 578(만들기·UUID 읽기·레이블 바꾸기·확장·축소), 1020(findmnt --verify),
#   1024(e2fsck), 1042(debugfs 지운 파일), 1005(-N inode·-e·점검 주기·UUID fstab), 1022(저널 붙이기·블록 그룹·resize2fs -P·debugfs 꺼내기/넣기),
#   1028(busy), 577(inode 고갈 진단·예약 블록 -m 1), 1021(희소 파일), 621·622(쿼터는 repquota 샘플 읽기만), 1038·1048(XFS, 1038 은 XFS 복제 UUID),
#   1261(저널 크기·64bit·metadata_csum·e2undo·e2image). 다른 단원: 1037(sfdisk 로 디스크·파티션 UUID 만, tune2fs -U 는 주석 한 줄), 1141(filefrag 는 이름만).
# 겹치지 않게: (1) ext4 복제 이미지의 겹친 UUID 를 tune2fs -U 로 새로 주기(레이블이 달라 UUID 로 가려야 하고, 점검 안 한 지 오래라 e2fsck -f 를 먼저 요구받음).
#   (2) mke2fs -i / -T 로 inode 비율 정하기(1005 는 -N 으로 inode 를 늘리는 쪽, 여기는 큰 덩어리 파일에 맞게 줄이는 쪽. -N 으로 맞춰도 통과는 한다).
#   (3) tune2fs -O quota 를 마운트 없이 켜고 debugfs lq 로 사용자·그룹별 실제 사용량 읽기(희소 파일 때문에 겉보기 크기 합과 답이 다르다).
#   (4) debugfs ex 로 extent 를 세어 가장 조각난 파일 찾기. -O quota·lq·ex·-T largefile·inode_ratio·-i 숫자는 new_sets·migrations·02_content_snapshot 에
#   없었다(-i 는 퀴즈 443 의 개념 문항만, 2026-12-15 grep). 예약 블록 -r·-u 는 퀴즈 445 와 577·1045 의 -m 이 있어 뺐다.
# 샌드박스 linux(etude-linux, e2fsprogs 1.46.5). 마운트는 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c, 2026-12-15): mtime 이 lastcheck 보다 뒤인 ext4(metadata_csum)에 tune2fs -U random 은 "This operation requires a freshly checked filesystem"
#   으로 rc=1, e2label 은 그대로 된다. mke2fs -T largefile4 는 4GiB 에 inode 1024, 기본값은 262144. -i 2097152 는 8GiB 에 4096.
#   debugfs 1.46.5 에는 set_quota 가 없다(Command not found). lq user/group 은 tune2fs -O quota 직후 바로 사용량을 보여 준다.
#   mke2fs -d 는 희소 파일의 구멍과 uid·gid 를 그대로 담는다. debugfs write 는 빈 틈부터 채워 지운 파일 사이 2블록 구멍마다 extent 가 하나씩 생긴다.

D = '/srv/e2k'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

RR = "rr() { od -An -N2 -tu2 /dev/urandom | tr -d ' '; }\n"

b = SetBuilder(1281, 'ext4 이미지 손연습 3: 복제 이미지 UUID 새로 주기, 큰 파일용 inode 비율 정하기, 쿼터 기능 켜고 사용량 읽기, 가장 조각난 파일 찾기',
               '마운트하지 않은 ext4 이미지로 운영에서 자주 만나는 일을 합니다. 템플릿에서 복제해 UUID 가 겹친 디스크를 가려 새 UUID 를 주고, '
               '큰 덩어리 파일만 담을 디스크를 inode 비율을 정해 다시 만들고, 쿼터 기능을 켜서 사용자·그룹별 실제 사용량을 읽고, extent 를 세어 가장 조각난 파일을 찾습니다.',
               'linux', '스토리지', 70, 0, '🧰',
               [{"title": "tune2fs(8): -U, -O quota", "url": "https://man7.org/linux/man-pages/man8/tune2fs.8.html"},
                {"title": "mke2fs(8): -i, -T", "url": "https://man7.org/linux/man-pages/man8/mke2fs.8.html"},
                {"title": "mke2fs.conf(5): fs_types", "url": "https://man7.org/linux/man-pages/man5/mke2fs.conf.5.html"},
                {"title": "debugfs(8): list_quota, dump_extents", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}], 1281)
b.use_case = '복제한 디스크의 UUID 충돌을 고치고, 파일 크기에 맞게 inode 수를 정해 ext4 를 만들고, 마운트 없이 사용자별 사용량과 파일 조각을 살필 수 있어요.'

# 1 복제 이미지 UUID
S1 = prep(RR + r'''mkdir -p seed/etc && printf 'golden\n' > seed/etc/hostname
truncate -s 64M golden.img && mke2fs -q -F -t ext4 -L golden -d seed golden.img
debugfs -w -R "ssv lastcheck 20250301" golden.img >/dev/null 2>&1; debugfs -w -R "ssv mtime 20251120" golden.img >/dev/null 2>&1
pat=$(echo 11010 01101 10110 01011 10101 11001 10011 00111 | cut -d' ' -f$(( $(rr) % 8 + 1 )))
echo "golden.img 0" > list; i=1
for n in web db cache queue mail; do c=$(echo $pat | cut -c$i); i=$((i + 1)); printf '%s\n' "$n" > seed/etc/hostname; echo "vm-$n.img $c" >> list
  if [ "$c" = 1 ]; then cp golden.img vm-$n.img; e2label vm-$n.img $n
    debugfs -w -R "rm /etc/hostname" vm-$n.img >/dev/null 2>&1; debugfs -w -R "write seed/etc/hostname /etc/hostname" vm-$n.img >/dev/null 2>&1
  else truncate -s 64M vm-$n.img; mke2fs -q -F -t ext4 -L $n -d seed vm-$n.img; fi
done
while read f c; do echo "$f $c $(dumpe2fs -h $f 2>/dev/null | sed -n 's/^Filesystem UUID: *//p') $(e2label $f) $(debugfs -R 'cat /etc/hostname' $f 2>/dev/null)" >> /var/tmp/.lab_u1; done < list
[ "$(awk '{print $3}' /var/tmp/.lab_u1 | sort -u | wc -l)" -lt 6 ] || { echo 'setup: 겹친 UUID 가 없음' >&2; exit 1; }
rm -rf seed list''')

b.nt('템플릿에서 복제한 디스크의 UUID 새로 주기',
     f'`{D}/` 의 VM 디스크 이미지 다섯 개(`vm-*.img`) 가운데 몇 개는 템플릿 `golden.img` 를 **그대로 복사**해 만들었습니다. 만든 뒤 레이블만 VM 이름으로 바꿔서 '
     '이름만 보면 모두 달라 보이지만, 파일시스템 UUID 는 템플릿과 같습니다. 한 서버에 같이 붙이면 `UUID=` 로 찾는 fstab 줄이 엉뚱한 디스크를 잡습니다.\n\n'
     '템플릿과 UUID 가 같은 **복제본에만 새 UUID** 를 주세요. `golden.img` 와 처음부터 따로 만든 이미지는 **UUID 를 그대로** 두고, '
     '모든 이미지의 **레이블과 내용(`/etc/hostname`)도 그대로** 둡니다. 끝나면 여섯 이미지의 UUID 가 모두 달라야 합니다.',
     '`blkid` 나 `dumpe2fs -h` 의 `Filesystem UUID` 로 템플릿과 같은 것을 고릅니다(레이블은 믿지 않습니다). 새 UUID 는 `tune2fs -U random 이미지`. '
     '오래 점검하지 않은 파일시스템이면 tune2fs 가 거절하니 `e2fsck -fp` 로 먼저 점검합니다.',
     f"cd {D}; blkid golden.img vm-*.img\n"
     "g=$(dumpe2fs -h golden.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p')\n"
     "for f in vm-*.img; do\n"
     "  u=$(dumpe2fs -h $f 2>/dev/null | sed -n 's/^Filesystem UUID: *//p')\n"
     "  [ \"$u\" = \"$g\" ] || continue\n"
     "  echo \"복제본: $f\"\n"
     "  tune2fs -U random $f || { e2fsck -fp $f; tune2fs -U random $f; }   # 처음엔 'requires a freshly checked filesystem' 으로 거절된다\n"
     "done\n"
     "blkid golden.img vm-*.img\n\n"
     "# metadata_csum 이 켜진 ext4 는 체크섬에 UUID 가 섞여 있어, UUID 를 바꾸면 tune2fs 가 메타데이터 체크섬을 모두 다시 쓴다(그래서 점검을 먼저 요구한다)\n"
     "# 처음 만들 때 metadata_csum_seed 기능을 켜 두면 체크섬 씨앗이 따로 저장되어 UUID 만 바꿀 수 있다\n"
     "# 운영 디스크라면 마운트를 푼 뒤에 하고, 그 디스크를 UUID= 로 적은 fstab 줄도 새 UUID 로 고친다",
     S1,
     [chk('여섯 이미지의 UUID 가 모두 다르다',
          f'cd {D} && [ "$(ls golden.img vm-*.img 2>/dev/null | wc -l)" = 6 ] && '
          f'[ "$(for f in golden.img vm-*.img; do dumpe2fs -h $f 2>/dev/null | sed -n "s/^Filesystem UUID: *//p"; done | sort -u | grep -c .)" = 6 ]'),
      chk('golden 과 따로 만든 이미지는 UUID 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_u1 ] && awk \'$2==0 {{print $1, $3}}\' /var/tmp/.lab_u1 | '
          'while read f u; do [ "$(dumpe2fs -h $f 2>/dev/null | sed -n "s/^Filesystem UUID: *//p")" = "$u" ] || exit 1; done'),
      chk('레이블·내용 그대로, 점검 깨끗',
          f'cd {D} && [ -s /var/tmp/.lab_u1 ] && while read f c u l h; do [ "$(e2label $f 2>/dev/null)" = "$l" ] && '
          '[ "$(debugfs -R "cat /etc/hostname" $f 2>/dev/null)" = "$h" ] && e2fsck -fn $f >/dev/null 2>&1 || exit 1; done < /var/tmp/.lab_u1')])

# 2 inode 비율
S2 = prep(RR + r'''r=$(rr); c=$(echo 1 2 4 | cut -d' ' -f$((r % 3 + 1))); g=$(echo 4 6 8 | cut -d' ' -f$((r / 3 % 3 + 1)))
truncate -s ${g}G backup.img && mke2fs -q -F -t ext4 -L backup backup.img
k=$((g * 1024 / c * 9 / 10))
printf '백업 저장소 디스크 (%sGiB, 아직 비어 있음. 다시 만들어도 됨)\n- 백업 도구는 모든 데이터를 정확히 %sMiB 덩어리(chunk) 파일로 쓴다\n- 디스크를 다 채워도 덩어리는 최대 %s개\n- 레이블은 backup\n' $g $c $k > note.txt
echo $k > /var/tmp/.lab_k2; stat -c %s backup.img > /var/tmp/.lab_sz2''')

b.nt('큰 덩어리 파일만 담을 디스크의 inode 수 정하기',
     f'`{D}/backup.img` 는 백업 저장소로 쓸 빈 디스크입니다(`{D}/note.txt`). 기본값으로 만들어 inode 가 필요보다 수십~수백 배 많아, inode 테이블이 공간만 차지합니다. '
     '이 디스크를 **ext4 로 다시 만들어** inode 수가 **덩어리 최대 개수 이상, 그 2배 이하** 가 되게 하세요. 디스크 전체를 쓰고(이미지 파일 크기는 그대로), 레이블은 `backup` 입니다.',
     '`dumpe2fs -h` 의 `Inode count` 와 `Inode size` 를 곱하면 inode 테이블 크기입니다. mke2fs 는 `-i 바이트` 마다 inode 를 하나 만듭니다(기본 16384). '
     '`-T largefile`(1MiB 마다) · `-T largefile4`(4MiB 마다) 같은 쓰임새 이름은 `/etc/mke2fs.conf` 의 `fs_types` 에 정의되어 있습니다. 덩어리 크기에 맞는 것을 고르세요.',
     f"cd {D}; cat note.txt\n"
     "dumpe2fs -h backup.img 2>/dev/null | grep -E '^Inode count|^Inode size|^Block count|^Block size'\n"
     "grep -A2 -E 'largefile' /etc/mke2fs.conf\n"
     "c=$(sed -n 's/.*정확히 \\([0-9]*\\)MiB.*/\\1/p' note.txt)\n"
     "mke2fs -F -t ext4 -L backup -i $((c * 1048576)) backup.img   # 덩어리 하나에 inode 하나. 1MiB 면 -T largefile, 4MiB 면 -T largefile4 와 같다\n"
     "dumpe2fs -h backup.img 2>/dev/null | grep -E '^Inode count|^Block count|^Filesystem volume name'\n\n"
     "# 8GiB 를 기본값(16KiB 마다)으로 만들면 inode 524288 개 x 256바이트 = 128MiB 가 inode 테이블이다. 2MiB 마다면 4096 개, 1MiB 마다면 8192 개다\n"
     "# inode 수는 만든 뒤 늘릴 수 없다(파일시스템을 키우면 그룹마다 같은 비율로만 늘어난다). 작은 파일이 섞일 디스크에 너무 줄이면 공간이 남아도 'No space left' 가 난다\n"
     "# -N 으로 개수를 바로 줘도 된다. -i 는 디스크 크기가 달라져도 같은 비율을 쓰는 점이 다르다",
     S2,
     [chk('ext4 이고 디스크 전체를 쓴다(레이블 backup)',
          f'i={D}/backup.img; d=$(dumpe2fs -h $i 2>/dev/null) && echo "$d" | grep "^Filesystem features:" | grep -qw has_journal && '
          'echo "$d" | grep "^Filesystem features:" | grep -qw extent && [ "$(stat -c %s $i)" = "$(cat /var/tmp/.lab_sz2)" ] && '
          '[ $(( $(echo "$d" | sed -n "s/^Block count: *//p") * $(echo "$d" | sed -n "s/^Block size: *//p") )) = "$(cat /var/tmp/.lab_sz2)" ] && '
          '[ "$(echo "$d" | sed -n "s/^Filesystem volume name: *//p")" = backup ]'),
      chk('inode 수가 덩어리 최대 개수 이상, 2배 이하다',
          f'k=$(cat /var/tmp/.lab_k2) && n=$(dumpe2fs -h {D}/backup.img 2>/dev/null | sed -n "s/^Inode count: *//p") && [ -n "$n" ] && '
          '[ "$n" -ge "$k" ] && [ "$n" -le $((k * 2)) ]')])

# 3 쿼터 기능과 사용량
S3 = prep(RR + r'''b=$((2000 + $(rr) % 500)); g=$((5000 + $(rr) % 300))
set -- $(printf '%s\n' 0 7 14 21 | awk -v s=$(rr) 'BEGIN{srand(s)} {print rand(), $0}' | sort | cut -d' ' -f2)
ua=$((b + $1)); ub=$((b + $2)); uc=$((b + $3)); ud=$((b + $4))
if [ $(( $(rr) % 2 )) = 0 ]; then g1=$g; g2=$((g + 11)); else g1=$((g + 11)); g2=$g; fi
mk() { mkdir -p seed/$1; head -c $3 /dev/urandom > seed/$1/$2; chown $4:$5 seed/$1/$2; }
mk ana a1.tar 1500000 $ua $g1; mk ana a2.tar 1000000 $ua $g1
mk bo b1.dat 2000000 $ub $g2; mkdir -p seed/bo && truncate -s 300M seed/bo/vm.raw && printf x | dd of=seed/bo/vm.raw bs=1 seek=1000 conv=notrunc 2>/dev/null && chown $ub:$g2 seed/bo/vm.raw
mk cy c1.log 600000 $uc $g2; mk cy c2.log 600000 $uc $g2; mk cy c3.log 600000 $uc $g2
mk dan d1.csv 900000 $ud $g1; mk dan d2.csv 500000 $ud $g2
for d in ana bo cy dan; do chown $(ls -n seed/$d | awk 'NR==2 {print $3":"$4}') seed/$d; done
truncate -s 512M home.img && mke2fs -q -F -t ext4 -L home -d seed home.img
printf '%s\n%s\n' $ua $g2 > /var/tmp/.lab_q3; debugfs -R "cat /bo/b1.dat" home.img 2>/dev/null | sha256sum | cut -d' ' -f1 > /var/tmp/.lab_sha3
dumpe2fs -h home.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p' > /var/tmp/.lab_uuid3; rm -rf seed''')

b.nt('쿼터 기능을 켜고 사용자·그룹별 실제 사용량 읽기',
     f'`{D}/home.img` 는 홈 디렉터리 디스크입니다. 이 디스크에 사용자 쿼터를 걸려고 합니다. 마운트하기 전에 이 ext4 에 **쿼터 기능(사용자·그룹 쿼터)** 을 켜고, '
     f'그 기능이 집계한 값으로 **디스크를 가장 많이 쓰는 사용자 uid** 와 **그룹 gid** 를 찾아 `{D}/top.txt` 에 첫 줄 uid, 둘째 줄 gid 로 적으세요(숫자만).\n\n'
     '"가장 많이 쓴다" 는 파일 크기 합이 아니라 **실제로 차지한 블록** 기준입니다. 파일시스템을 다시 만들지 말고 UUID 와 데이터는 그대로 둡니다.',
     '`tune2fs -O quota` 는 숨은 쿼터 inode(`dumpe2fs -h` 의 `User quota inode`·`Group quota inode`)를 만들고 지금 사용량을 집계해 넣습니다. '
     '그 값은 마운트 없이 `debugfs -R "lq user"`·`"lq group"` 으로 볼 수 있고 `space` 열이 바이트입니다. `debugfs ls -l` 의 크기를 더하면 희소 파일에 속습니다.',
     f"cd {D}; debugfs -R 'ls -l /bo' home.img   # vm.raw 는 300MiB 로 보이지만 구멍뿐인 희소 파일\n"
     "tune2fs -O quota home.img\n"
     "dumpe2fs -h home.img 2>/dev/null | grep -i quota\n"
     "debugfs -R 'lq user' home.img; debugfs -R 'lq group' home.img\n"
     "{ debugfs -R 'lq user' home.img 2>/dev/null | awk 'NR>1 && $1 != 0' | sort -k2,2n | tail -1 | awk '{print $1}'\n"
     "  debugfs -R 'lq group' home.img 2>/dev/null | awk 'NR>1 && $1 != 0' | sort -k2,2n | tail -1 | awk '{print $1}'; } > top.txt\n"
     "cat top.txt\n\n"
     "# 마운트된 시스템이라면 mount 옵션(usrquota·grpquota 또는 quota 기능) 뒤 repquota -a 나 quota -u 로 같은 값을 본다\n"
     "# 한도는 마운트한 뒤 setquota·edquota 로 건다. 여기 debugfs 1.46.5 에는 set_quota 명령이 없다\n"
     "# 그룹 사용량은 파일의 그룹 기준이라, 사용자가 다른 그룹 소유로 만든 파일은 그쪽에 합쳐진다",
     S3,
     [chk('사용자·그룹 쿼터 기능이 켜졌다',
          f'd=$(dumpe2fs -h {D}/home.img 2>/dev/null) && echo "$d" | grep "^Filesystem features:" | grep -qw quota && '
          'echo "$d" | grep -q "^User quota inode:" && echo "$d" | grep -q "^Group quota inode:"'),
      chk('top.txt 의 uid·gid 가 맞다',
          f'[ -s /var/tmp/.lab_q3 ] && [ "$(grep . {D}/top.txt 2>/dev/null | tr -d " \\t\\r")" = "$(cat /var/tmp/.lab_q3)" ]'),
      chk('다시 만들지 않았다(UUID·데이터 그대로, 점검 깨끗)',
          f'i={D}/home.img; [ "$(dumpe2fs -h $i 2>/dev/null | sed -n "s/^Filesystem UUID: *//p")" = "$(cat /var/tmp/.lab_uuid3)" ] && '
          f'[ "$(debugfs -R "cat /bo/b1.dat" $i 2>/dev/null | sha256sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_sha3)" ] && e2fsck -fn $i >/dev/null 2>&1')])

# 4 가장 조각난 파일
S4 = prep(RR + r'''set -- $(printf '%s\n' orders users events payments sessions | awk -v s=$(rr) 'BEGIN{srand(s)} {print rand(), $0}' | sort | cut -d' ' -f2)
big=$1 frag=$2 mid=$3 s1=$4 s2=$5; h=$(( $(rr) % 5 + 12 ))
mkdir -p w && truncate -s 48M db.img && mke2fs -q -F -t ext4 -b 4096 -L dbdata db.img
mk() { head -c $2 /dev/urandom > w/$1; }
mk $big 1200000; mk $s1 40960; mk $s2 61440; mk filler 8192
{ echo "mkdir /db"; echo "mkdir /spool"; echo "write w/$big /db/$big.ibd"; echo "write w/$s1 /db/$s1.ibd"
  i=0; while [ $i -lt 40 ]; do echo "write w/filler /spool/f$i"; i=$((i + 1)); done
  i=0; while [ $i -lt 40 ]; do echo "rm /spool/f$i"; i=$((i + 2)); done; } > c1
debugfs -w -f c1 db.img >/dev/null 2>&1
mk $frag $((h * 8192)); mk $mid 307200
{ echo "write w/$frag /db/$frag.ibd"; echo "write w/$mid /db/$mid.ibd"; echo "write w/$s2 /db/$s2.ibd"; } > c2
debugfs -w -f c2 db.img >/dev/null 2>&1; rm -rf w c1 c2
for f in $big $frag $mid $s1 $s2; do echo "$f.ibd $(debugfs -R "ex /db/$f.ibd" db.img 2>/dev/null | awk 'NR>1 && $1+0==$2+0' | wc -l)"; done | sort -k2,2n > /var/tmp/.lab_ex4
[ "$(tail -1 /var/tmp/.lab_ex4 | cut -d' ' -f2)" -gt "$(tail -2 /var/tmp/.lab_ex4 | head -1 | cut -d' ' -f2)" ] || { echo 'setup: 가장 조각난 파일이 하나가 아님' >&2; exit 1; }
tail -1 /var/tmp/.lab_ex4 > /var/tmp/.lab_a4; md5sum db.img | cut -d' ' -f1 > /var/tmp/.lab_md4''')

b.nt('가장 조각난 파일 찾기',
     f'`{D}/db.img` 의 `/db` 에 있는 데이터 파일(`*.ibd`) 다섯 개 가운데 하나가 유난히 느리게 읽힌다는 보고가 왔습니다. 디스크 여기저기에 흩어진 파일일 가능성이 큽니다. '
     f'`/db` 에서 **조각(extent)이 가장 많은 파일**의 이름과 그 **조각 수**를 `{D}/frag.txt` 에 `이름 조각수` 한 줄로 적으세요(예: `orders.ibd 3`). 이미지는 바꾸지 않습니다.\n\n'
     '조각 수는 실제 데이터 블록을 가리키는 **잎(leaf) extent 의 개수**입니다(extent 트리의 색인 노드는 세지 않습니다).',
     '마운트된 파일이라면 `filefrag` 를 쓰지만, 이미지 파일에 돌리면 이미지 파일 자체의 조각을 셉니다. 마운트 없이는 `debugfs -R "ex 경로" 이미지` 를 봅니다. '
     '`Level` 열이 `0/ 1` 인 줄은 색인 노드, `1/ 1` 처럼 앞뒤가 같은 줄이 잎입니다(트리가 얕으면 `0/ 0`). 크기가 가장 큰 파일이 가장 조각난 파일은 아닙니다.',
     f"cd {D}; debugfs -R 'ls -l /db' db.img\n"
     "debugfs -R 'ex /db/orders.ibd' db.img   # 한 파일 예시: Level·Logical·Physical·Length\n"
     "for f in $(debugfs -R 'ls /db' db.img 2>/dev/null | tr ' ' '\\n' | grep '\\.ibd$'); do\n"
     "  echo \"$f $(debugfs -R \"ex /db/$f\" db.img 2>/dev/null | awk 'NR>1 && $1+0==$2+0' | wc -l)\"\n"
     "done | sort -k2,2n | tail -1 > frag.txt\n"
     "cat frag.txt\n"
     "e2fsck -fn db.img | tail -1   # 끝줄의 'non-contiguous' 비율은 조각난 파일의 비율이다\n\n"
     "# 지운 파일이 남긴 작은 빈 틈에 나중 파일이 나뉘어 들어가면 조각이 많아진다. 디스크가 거의 찼을 때 흔하다\n"
     "# 마운트된 ext4 라면 e4defrag -c 로 조각 정도를 보고 e4defrag 로 모을 수 있다(여기서는 마운트가 안 되어 하지 않는다)",
     S4,
     [chk('frag.txt 의 이름과 조각 수가 맞다',
          f'[ -s /var/tmp/.lab_a4 ] && [ "$(grep . {D}/frag.txt 2>/dev/null | tr -s " \\t" " " | sed "s/^ //;s/ $//")" = "$(cat /var/tmp/.lab_a4)" ]'),
      chk('이미지를 바꾸지 않았다',
          f'[ "$(md5sum {D}/db.img 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_md4)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/e2k

# golden.img 와 UUID 가 같은 이미지를 고른다. 레이블은 믿지 않는다
blkid golden.img vm-*.img

# 고른 이미지마다 점검한 뒤 새 UUID 를 준다
for f in vm-cache.img vm-mail.img vm-web.img; do e2fsck -fp $f; tune2fs -U random $f; done

blkid golden.img vm-*.img

# metadata_csum 이 켜진 ext4 는 체크섬에 UUID 가 섞여 있어, UUID 를 바꾸면 tune2fs 가 메타데이터 체크섬을 모두 다시 쓴다(그래서 점검을 먼저 요구한다)
# 처음 만들 때 metadata_csum_seed 기능을 켜 두면 체크섬 씨앗이 따로 저장되어 UUID 만 바꿀 수 있다
# 운영 디스크라면 마운트를 푼 뒤에 하고, 그 디스크를 UUID= 로 적은 fstab 줄도 새 UUID 로 고친다''',
    2: EX + '''cd /srv/e2k
cat note.txt
dumpe2fs -h backup.img | grep -E 'Inode count|Inode size'

# 덩어리가 4MiB 니 4MiB 마다 inode 를 하나 만든다. -F 는 이미 파일시스템이 있어도 다시 만들라는 뜻이다
mke2fs -F -t ext4 -L backup -i $((4 * 1024 * 1024)) backup.img

dumpe2fs -h backup.img | grep -E 'Inode count|volume name'

# 8GiB 를 기본값(16KiB 마다)으로 만들면 inode 524288 개 x 256바이트 = 128MiB 가 inode 테이블이다. 2MiB 마다면 4096 개, 1MiB 마다면 8192 개다
# inode 수는 만든 뒤 늘릴 수 없다(파일시스템을 키우면 그룹마다 같은 비율로만 늘어난다). 작은 파일이 섞일 디스크에 너무 줄이면 공간이 남아도 'No space left' 가 난다
# -N 으로 개수를 바로 줘도 된다. -i 는 디스크 크기가 달라져도 같은 비율을 쓰는 점이 다르다''',
    3: EX + '''cd /srv/e2k
tune2fs -O quota home.img

# space 열이 실제로 차지한 바이트다. 0번(root)을 빼고 가장 큰 줄의 번호를 본다
debugfs -R 'lq user' home.img
debugfs -R 'lq group' home.img

printf '%s\\n' 2137 5128 > top.txt

# 마운트된 시스템이라면 mount 옵션(usrquota·grpquota 또는 quota 기능) 뒤 repquota -a 나 quota -u 로 같은 값을 본다
# 한도는 마운트한 뒤 setquota·edquota 로 건다. 여기 debugfs 1.46.5 에는 set_quota 명령이 없다
# 그룹 사용량은 파일의 그룹 기준이라, 사용자가 다른 그룹 소유로 만든 파일은 그쪽에 합쳐진다''',
})

if __name__ == '__main__':
    preview(b)
