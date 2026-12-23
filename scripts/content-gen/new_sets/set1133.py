import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1133: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 6 — 1126 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 71 은 실습 약 24%.
# 비교한 세트: 1006(스왑·wipefs), 1017(섹터 계산·1MiB 정렬 찾기·sfdisk 스크립트·xfs_info 읽기), 1037(GPT 나누기·정렬 찾기·덤프로 되살리기·늘리기·식별자·종류),
#   1049(MBR), 1107(XFS UUID·요구대로 mkfs.xfs·새 표·늘리기·종류·덤프 백업으로 되살리기), 1113(스왑 파일·XFS 주 슈퍼블록 복구·데이터째 옮기기),
#   1122(mkfs.xfs su/sw·xfs_admin -O·GPT 속성·mkswap -p), 1126(sfdisk -r·--wipe-partitions·외부 로그 XFS), 1038·1048(xfsprogs·xfs_db), 1044(blkid -O),
#   579(ext 슈퍼블록), 퀴즈 451~458. 새 세트·마이그레이션·스냅숏에 sfdisk 의 grain 머리줄, 주 GPT 가 깨졌을 때 백업 GPT 로 다시 쓰기("primary GPT
#   table is corrupt"), fdisk -b 4096(4KiB 논리 섹터 디스크용 GPT), mkfs.xfs -c options=(설정 파일)은 없다. 겹치지 않게 이 넷을 다룬다.
#   1017·1037 은 1MiB 경계를 '찾기'만 하고, 이 세트 1번은 1MiB 의 배수가 아닌 RAID 스트라이프 폭에 맞춰 '나누기'다. 1037·1107 의 되살리기는
#   sfdisk -d 덤프를 쓰고, 이 세트 2번은 덤프 없이 디스크 끝의 백업 GPT 로 고친다.
# 샌드박스 linux(etude-linux, xfsprogs 5.13·util-linux 2.37). 마운트·losetup 은 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-a): sfdisk 2.37 에는 --sector-size 가 없고 스크립트의 'sector-size: 4096' 머리줄은 받기만 하고 512 로 쓴다. fdisk -b 4096 은 4KiB 섹터
#   GPT 를 쓰고(헤더가 4096바이트 자리), 그때 옛 512 섹터 GPT 의 앞뒤 헤더를 0 으로 지운다. 512 로 읽으면 blkid -p 가 PTTYPE="PMBR" 만 본다.
#   sfdisk 'grain:' 은 시작을 grain 배수에 두고 크기를 가장 가까운 grain 배수로 맞춰(100MiB→99MiB, grain 3MiB) 요청보다 작아질 수 있다.
#   주 GPT 를 덮어쓰면 sfdisk·fdisk 가 "The primary GPT table is corrupt, but the backup appears OK, so that will be used." 를 찍고,
#   sfdisk -d 덤프를 다시 넣거나 fdisk 에서 w 만 하면 앞뒤를 모두 다시 쓴다(label-id·파티션 UUID 그대로).
#   mkfs.xfs 5.13 설정 파일은 [log] size·[naming] size 값을 깨진 문자열로 읽어 실패하고, 이름표(label)는 받지 않으며,
#   설정 파일과 같은 옵션을 명령줄에 또 주면 "-m bigtime option respecified" 로 멈춘다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1133, '디스크 구조에 맞춘 GPT 와 XFS: RAID 스트라이프 폭에 맞춘 파티션, 망가진 주 GPT 를 백업으로 고치기, 4KiB 섹터 디스크용 GPT, mkfs.xfs 설정 파일',
               '이미지 파일로 디스크 도구를 다룹니다. RAID 스트라이프 폭 경계에 맞춰 파티션을 나누고, 앞부분이 덮어써진 GPT 를 디스크 끝의 백업으로 고치고, '
               '논리 섹터가 4KiB 인 디스크에 맞는 GPT 를 만들고, 여러 디스크에 같은 XFS 설정을 쓰도록 mkfs.xfs 설정 파일을 만듭니다.',
               'linux', '스토리지', 71, 0, '🧮',
               [{"title": "sfdisk(8): input format, grain", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "fdisk(8): -b sector-size", "url": "https://man7.org/linux/man-pages/man8/fdisk.8.html"},
                {"title": "mkfs.xfs(8): -c options=", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "UEFI 사양: GPT 헤더와 백업 GPT", "url": "https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html"}], 1133)
b.use_case = 'RAID 스트라이프에 맞게 파티션을 나누고, 앞부분이 망가진 GPT 를 백업으로 고치고, 4KiB 섹터 디스크용 GPT 와 표준 XFS 설정 파일을 만들 수 있어요.'

# 1 RAID 스트라이프 폭에 맞춘 파티션
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
c=$(echo 256 512 | cut -d' ' -f$((r % 2 + 1))); d=$(echo 3 5 6 | cut -d' ' -f$((r / 2 % 3 + 1))); w=$((c * d * 2))
a=$((200 + r / 6 % 8 * 50)); while :; do m=$((a * 2048 % w)); [ $m -gt 0 ] && [ $m -lt $((w / 2)) ] && break; a=$((a + 1)); done
p=$((900 + r / 48 % 6 * 100)); while :; do m=$((p * 2048 % w)); [ $m -gt 0 ] && [ $m -lt $((w / 2)) ] && break; p=$((p + 1)); done
printf 'RAID 레벨: 6\n디스크 수: %s\n청크: %sKiB\n장치: /srv/st/array.img (이 실습에서는 이미지 파일)\n' $((d + 2)) $c > raid.txt
printf '번호 이름 최소크기 종류\n1 db %sMiB Linux filesystem\n2 wal %sMiB Linux filesystem\n3 data 남은공간전부 Linux filesystem\n' $a $p > plan.txt
truncate -s 4G array.img
echo "$w $a $p" > /var/tmp/.lab_r1''')

b.nt('RAID 스트라이프 폭에 맞춰 파티션 나누기',
     f'하드웨어 RAID 6 장치 `{D}/array.img` 를 `{D}/plan.txt` 대로 GPT 로 나누세요(RAID 구성은 `{D}/raid.txt`). '
     'XFS 를 su/sw 로 스트라이프에 맞춰 만들어도, 파티션이 스트라이프 경계에서 시작하지 않으면 그 맞춤이 통째로 어긋납니다.\n\n'
     '- **모든 파티션의 시작**이 RAID 의 **스트라이프 폭**(청크 × 데이터 디스크 수) 경계에 있어야 합니다.\n'
     '- db·wal 은 plan.txt 의 **최소 크기 이상**이되, 최소 크기보다 스트라이프 폭 하나 이상 크지는 않게 합니다.\n'
     '- data 는 남은 공간을 디스크 끝까지 씁니다. 이름은 plan.txt 대로입니다.',
     'RAID 6 의 데이터 디스크 수는 디스크 수 − 2 입니다. 도구의 기본 정렬은 1MiB(2048 섹터)라, 스트라이프 폭이 1MiB 의 배수가 아니면 맞지 않습니다. '
     'sfdisk 스크립트 머리에 `grain: 크기`(예: `grain: 1536KiB`)를 주면 시작을 그 배수에 둡니다. 다만 크기도 가장 가까운 grain 배수로 맞춰 '
     '**요청보다 작아질 수 있으니**, 크기는 스트라이프 폭의 배수로 올려서 주고(`size=` 에 단위 없이 쓰면 섹터 수) `sfdisk -d` 로 확인하세요.',
     f"cd {D}; cat raid.txt plan.txt\n"
     "n=$(sed -n 's/^디스크 수: //p' raid.txt); c=$(sed -n 's/^청크: \\([0-9]*\\)KiB/\\1/p' raid.txt)\n"
     "w=$((c * (n - 2) * 2))   # 스트라이프 폭(섹터)\n"
     "a=$(awk '$2 == \"db\" {print $3+0}' plan.txt); p=$(awk '$2 == \"wal\" {print $3+0}' plan.txt)\n"
     "up() { echo $(( ($1 * 2048 + w - 1) / w * w )); }   # MiB 를 스트라이프 폭 배수의 섹터 수로 올림\n"
     "printf 'label: gpt\\ngrain: %dKiB\\nsize=%d, type=L, name=db\\nsize=%d, type=L, name=wal\\ntype=L, name=data\\n' $((w / 2)) $(up $a) $(up $p) | sfdisk -q array.img\n"
     "sfdisk -d array.img | grep '^array' | awk -v w=$w '{s=$4; sub(\",\",\"\",s); print $1, s, s % w}'\n\n"
     "# 예: 청크 512KiB × 데이터 디스크 6 = 3MiB(6144 섹터). 기본값 1MiB 경계에서 시작하면 XFS 의 su/sw 정렬이 RAID 스트라이프와 1MiB 씩 어긋나\n"
     "# 큰 쓰기도 스트라이프 하나를 통째로 채우지 못하고, RAID 가 패리티를 다시 계산하려고 옛 데이터를 읽어 오는 일(read-modify-write)이 늘어난다",
     S1,
     [chk('모든 파티션이 스트라이프 폭 경계에서 시작한다',
          f'cd {D} && w=$(cut -d" " -f1 /var/tmp/.lab_r1) && l=$(sfdisk -d array.img 2>/dev/null | sed -n "s/^array.img[0-9]* : start= *\\([0-9]*\\),.*/\\1/p") && '
          '[ "$(echo "$l" | grep -c .)" = 3 ] && for s in $l; do [ $((s % w)) = 0 ] || exit 1; done'),
      chk('db·wal 크기가 최소 이상·스트라이프 폭 하나 안이고, data 가 디스크 끝까지 가며, 세 파티션이 Linux filesystem 종류다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_r1) && w=$1 && d=$(sfdisk -d array.img 2>/dev/null) && '
          'f() { echo "$d" | grep "^array.img$1 " | grep "name=\\"$2\\"" | sed -n "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p"; } && '
          'set -- $(f 1 db) $(f 2 wal) $(f 3 data) $w $2 $3 && [ $# = 9 ] && '
          '[ $2 -ge $(($8 * 2048)) ] && [ $2 -lt $(($8 * 2048 + $7)) ] && [ $4 -ge $(($9 * 2048)) ] && [ $4 -lt $(($9 * 2048 + $7)) ] && '
          '[ $(($5 + $6 - 1)) = "$(echo "$d" | sed -n "s/^last-lba: //p")" ] && [ "$(echo "$d" | grep "^array.img" | grep -c "type=0FC63DAF-8483-4772-8E79-3D69D8477DE4")" = 3 ]')])

# 2 망가진 주 GPT
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
truncate -s 1G vdb.img
printf 'label: gpt\nsize=%dMiB, type=U, name=esp\nsize=%dMiB, type=L, name=root\ntype=L, name=data\n' $((100 + r % 3 * 50)) $((300 + r / 3 % 3 * 50)) | sfdisk -q vdb.img
sfdisk -d vdb.img | grep -v '^device:' > /var/tmp/.lab_gpt2
head -c 16896 /dev/urandom | dd of=vdb.img bs=512 seek=1 conv=notrunc status=none''')

b.nt('앞부분이 덮어써진 GPT 를 디스크 끝의 백업으로 고치기',
     f'설치 스크립트가 부트로더 이미지를 엉뚱한 디스크 `{D}/vdb.img` 의 두 번째 섹터부터 써 버려, 디스크 앞쪽의 **주 GPT(헤더와 파티션 항목)** 가 망가졌습니다. '
     '파티션 표 덤프는 따로 받아 두지 않았습니다.\n\n'
     '파티션 도구가 경고 없이 읽도록 **주 GPT 를 되살리세요**. 디스크 식별자(label-id)와 파티션의 위치·크기·종류·이름·UUID 는 지금과 똑같아야 합니다.',
     '`sfdisk -l` 이나 `fdisk -l` 이 무엇이라고 경고하는지 읽어 보세요. GPT 는 디스크 맨 끝에 백업 헤더와 파티션 항목을 한 벌 더 둡니다. '
     '도구가 백업으로 읽어 들인 표를 **다시 쓰기만** 하면 앞뒤가 모두 새로 쓰입니다(`sfdisk -d` 로 뜬 것을 다시 넣거나, fdisk 에서 바꾸는 것 없이 `w`). '
     '새 표를 처음부터 만들면 UUID 들이 바뀝니다.',
     f"cd {D}; sfdisk -l vdb.img | head -3\n"
     "sfdisk -d vdb.img > /root/vdb.sfdisk     # 경고와 함께 백업 GPT 로 읽은 표\n"
     "sfdisk vdb.img < /root/vdb.sfdisk\n"
     "sfdisk -d vdb.img                        # 경고가 사라졌는지\n"
     "dd if=vdb.img bs=1 skip=512 count=8 2>/dev/null; echo   # 두 번째 섹터의 헤더 서명 EFI PART\n\n"
     "# fdisk 로는 printf 'w\\n' | fdisk vdb.img 처럼 아무것도 바꾸지 않고 쓰기만 해도 된다\n"
     "# 반대로 디스크 끝(백업 GPT)이 망가진 경우도 같은 방법으로 고친다. 디스크를 키운 뒤 백업이 옛 끝에 남은 경우는 sfdisk --relocate gpt-bak-std\n"
     "# 고친 뒤에는 sfdisk -d 로 덤프를 떠 두면 다음에 앞뒤가 다 망가져도 되살릴 수 있다",
     S2,
     [chk('주 GPT 가 온전하다(경고가 없고, 두 번째 섹터에 헤더가 있다)',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>&1 >/dev/null | grep -ci corrupt)" = 0 ] && sfdisk -d vdb.img >/dev/null 2>&1 && '
          '[ "$(dd if=vdb.img bs=1 skip=512 count=8 2>/dev/null)" = "EFI PART" ]'),
      chk('디스크 식별자와 파티션 위치·크기·종류·이름·UUID 가 원래와 같다',
          f'cd {D} && [ "$(sfdisk -d vdb.img 2>/dev/null | grep -v "^device:")" = "$(cat /var/tmp/.lab_gpt2)" ]')])

# 3 4KiB 섹터 디스크용 GPT
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
a=$(echo 64 96 128 | cut -d' ' -f$((r % 3 + 1))); g=$(echo 16 32 48 | cut -d' ' -f$((r / 3 % 3 + 1)))
s2=$(( (1 + a + g) * 2048 ))
truncate -s 512M vdc.img
printf 'label: gpt\nstart=2048, size=%d, type=L, name=boot\nstart=%d, type=L, name=data\n' $((a * 2048)) $s2 | sfdisk -q vdc.img
z=$(sfdisk -d vdc.img | sed -n 's/^vdc.img2 : start= *[0-9]*, size= *\([0-9]*\),.*/\1/p')
fb=$(( (z * 512 - 1048576) / 4096 * 4096 ))
mke2fs -q -t ext4 -L data -E offset=$((s2 * 512)) vdc.img $((fb / 1024))k
u=$(blkid -p -O $((s2 * 512)) -s UUID -o value vdc.img)
echo "$((a * 1048576)) $((s2 * 512)) $fb $u" > /var/tmp/.lab_4k3''')

b.nt('4KiB 섹터 디스크에 쓸 이미지의 GPT 다시 만들기',
     f'`{D}/vdc.img` 를 **논리 섹터가 4096바이트인 디스크(4Kn)** 에 그대로 옮겨 쓰려 합니다. 그런데 이 이미지의 GPT 는 512바이트 섹터 기준이라, '
     '4Kn 디스크에서는 파티션이 하나도 보이지 않습니다. 안의 파일시스템(data 파티션의 ext4)은 그대로 둬야 합니다.\n\n'
     '**4096바이트 섹터 기준의 GPT** 로 다시 만들되, `boot`·`data` 두 파티션이 **지금과 같은 바이트 위치**에서 시작하게 하세요. '
     'boot 는 크기도 지금과 같게, data 는 디스크 끝까지 쓰고, 이름도 지금대로 둡니다.',
     '512 섹터 기준 시작 섹터 × 512 = 바이트 위치이고, 4096 섹터로는 그 값을 4096 으로 나눈 번호입니다. sfdisk 2.37 에는 섹터 크기를 정하는 옵션이 없지만, '
     '`fdisk -b 4096` 은 이미지를 4096바이트 섹터 디스크로 보고 읽고 씁니다(확인도 `fdisk -b 4096 -l`). 이름은 fdisk 전문가 메뉴(`x` → `n`)에서 붙입니다. '
     '`blkid -p -O 바이트오프셋` 으로 새 data 파티션 자리에서 ext4 가 보이는지 확인하세요.',
     f"cd {D}; sfdisk -d vdc.img | grep '^vdc'\n"
     "s1=$(sfdisk -d vdc.img | sed -n 's/^vdc.img1 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p')\n"
     "s2=$(sfdisk -d vdc.img | sed -n 's/^vdc.img2 : start= *\\([0-9]*\\),.*/\\1/p')\n"
     "set -- $s1; b1=$(($1 / 8)); e1=$(($1 / 8 + $2 / 8 - 1)); b2=$((s2 / 8))   # 512 섹터 8개 = 4096 섹터 1개\n"
     "printf 'g\\nn\\n1\\n%d\\n%d\\nn\\n2\\n%d\\n\\nx\\nn\\n1\\nboot\\nn\\n2\\ndata\\nr\\nw\\n' $b1 $e1 $b2 | fdisk -b 4096 vdc.img\n"
     "fdisk -b 4096 -l -o Device,Start,End,Sectors,Name vdc.img\n"
     "blkid -p -O $((b2 * 4096)) vdc.img\nblkid -p vdc.img   # 512 섹터로 읽으면 보호용 MBR(PMBR)만 보인다\n\n"
     "# GPT 의 위치 값은 모두 섹터 번호라, 섹터 크기가 다른 디스크에서는 헤더(LBA 1)부터 다른 바이트에 있다. 그래서 dd 로 옮긴 512 섹터 GPT 는 4Kn 디스크에서 읽히지 않는다\n"
     "# fdisk 가 새 표를 쓸 때 옛 512 섹터 GPT 의 앞뒤 헤더를 지운다. 이미지 빌드 도구라면 대상 디스크의 논리 섹터 크기(lsblk -o NAME,LOG-SEC)를 먼저 확인한다",
     S3,
     [chk('4096 섹터로 읽으면 boot·data 가 원래 바이트 위치에 있다',
          f'cd {D} && set -- $(cat /var/tmp/.lab_4k3) && '
          't=$(fdisk -b 4096 -l -o Device,Start,Sectors,Name vdc.img 2>/dev/null | grep "^vdc.img[0-9]") && '
          '[ "$(echo "$t" | wc -l)" = 2 ] && set -- $1 $2 $3 $(echo "$t" | head -1) $(echo "$t" | tail -1) && '
          '[ "$4 $(($5 * 4096)) $(($6 * 4096)) $7" = "vdc.img1 1048576 $1 boot" ] && [ "$8 $(($9 * 4096)) ${11}" = "vdc.img2 $2 data" ] && [ $((${10} * 4096)) -ge $3 ]'),
      chk('새 data 파티션 자리에서 원래 ext4 가 보인다',
          f'cd {D} && s=$(fdisk -b 4096 -l -o Device,Start vdc.img 2>/dev/null | sed -n "s/^vdc.img2 *\\([0-9]*\\)$/\\1/p") && [ -n "$s" ] && '
          '[ "$(blkid -p -O $((s * 4096)) -s UUID -o value vdc.img 2>/dev/null)" = "$(cut -d" " -f4 /var/tmp/.lab_4k3)" ]'),
      chk('512 섹터 기준의 옛 GPT 가 남아 있지 않다',
          f'[ "$(blkid -p -s PTTYPE -o value {D}/vdc.img 2>/dev/null)" = PMBR ]')])

# 4 mkfs.xfs 설정 파일
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
p=$(echo 5 10 15 | cut -d' ' -f$((r % 3 + 1)))
truncate -s 1G data1.img data2.img
printf 'XFS 표준 (4Kn 디스크 서버)\n- 섹터 크기 4096 (디스크의 논리 섹터가 4KiB)\n- 큰 타임스탬프(bigtime) 켬\n- inode B+트리 개수 기록(inobtcount) 켬\n- 역매핑 B+트리(rmapbt) 켬\n- inode 가 쓸 수 있는 공간 비율(imaxpct) %s%%\n이름표는 디스크마다 다르니 설정 파일에 넣지 않는다\n' $p > standard.txt
echo $p > /var/tmp/.lab_p4''')

X = (r'o=$(printf "%s\n" "$o") && echo "$o" | grep -q "sectsz=4096" && echo "$o" | grep -q "bigtime=1" && echo "$o" | grep -q "inobtcount=1" && '
     r'echo "$o" | grep -q "rmapbt=1" && echo "$o" | grep -q "imaxpct=$(cat /var/tmp/.lab_p4)$"')

b.nt('여러 디스크에 같은 XFS 표준을 쓰는 mkfs.xfs 설정 파일',
     f'새 서버들의 데이터 디스크를 모두 `{D}/standard.txt` 의 표준대로 만들려 합니다. 사람마다 옵션을 빠뜨리지 않게, 표준을 **mkfs.xfs 설정 파일** '
     f'`{D}/xfs-4kn.conf` 로 만들고 그 파일로 디스크를 만드세요.\n\n'
     f'- `xfs-4kn.conf` 하나만으로 standard.txt 의 다섯 가지가 모두 적용되어야 합니다.\n'
     f'- 그 설정 파일로 `{D}/data1.img`(이름표 `data1`), `{D}/data2.img`(이름표 `data2`)에 XFS 를 만듭니다.',
     '`mkfs.xfs -c options=파일` 이 설정 파일을 읽습니다. 형식은 `[metadata]`, `[inode]`, `[sector]` 같은 절 아래에 `옵션=값` 을 한 줄씩 적는 것으로, '
     '명령줄의 `-m bigtime=1` 은 `[metadata]` 절의 `bigtime=1`, `-s size=` 는 `[sector]` 절의 `size=` 입니다. 이름표는 설정 파일에 넣을 수 없어 명령줄 `-L` 로 줍니다. '
     '`mkfs.xfs -N -c options=파일 이미지` 는 쓰지 않고 결과만 보여 줍니다.',
     f"cd {D}; cat standard.txt\np=$(sed -n 's/.*(imaxpct) \\([0-9]*\\)%.*/\\1/p' standard.txt)\n"
     "printf '[metadata]\\nbigtime=1\\ninobtcount=1\\nrmapbt=1\\n\\n[inode]\\nmaxpct=%s\\n\\n[sector]\\nsize=4096\\n' $p > xfs-4kn.conf\ncat xfs-4kn.conf\n"
     "mkfs.xfs -N -c options=xfs-4kn.conf data1.img\n"
     "mkfs.xfs -c options=xfs-4kn.conf -L data1 data1.img\nmkfs.xfs -c options=xfs-4kn.conf -L data2 data2.img\n"
     "xfs_admin -l data1.img; xfs_admin -l data2.img\n\n"
     "# 설정 파일에 적은 옵션을 명령줄에 또 주면(예: -m bigtime=0) xfsprogs 5.13 은 '-m bigtime option respecified' 로 멈춘다. 바꾸려면 설정 파일을 고친다\n"
     "# 같은 원리로 배포판은 옛 커널과 맞는 설정 파일을 함께 내기도 한다. 이 버전에서는 [log] size·[naming] size 를 설정 파일로 주면 값을 잘못 읽어 실패하니 명령줄로 준다\n"
     "# 4Kn 디스크에 sectsz=512 로 만든 XFS 는 그 디스크에서 마운트되지 않는다. 섹터 크기는 만들 때만 정할 수 있다",
     S4,
     [chk('설정 파일 하나만으로 표준 다섯 가지가 적용된다',
          f't=/tmp/.mk$(od -An -N4 -tu4 /dev/urandom | tr -d " ").img; truncate -s 1G $t; o=$(mkfs.xfs -N -c options={D}/xfs-4kn.conf $t 2>&1); rm -f $t; ' + X),
      chk('data1·data2 가 표준대로, 이름표를 붙여 만들어졌다',
          f'for n in 1 2; do f={D}/data$n.img; o=$(xfs_info $f 2>/dev/null) && ' + X +
          ' && [ "$(xfs_admin -l $f 2>/dev/null)" = "label = \\"data$n\\"" ] || exit 1; done')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat raid.txt plan.txt

# RAID 6 에 7개면 데이터 디스크는 5개다. 스트라이프 폭은 512KiB x 5 = 2560KiB, 섹터로는 5120 이다
# 크기는 최소 크기(MiB)를 섹터로 바꾼 뒤 폭의 배수로 올린다. 201MiB 와 901MiB 면 이렇다
echo $(((201 * 2048 + 5119) / 5120 * 5120))
echo $(((901 * 2048 + 5119) / 5120 * 5120))

# grain 이 시작 위치를 폭의 배수에 맞춘다
sfdisk array.img <<'EOF'
label: gpt
grain: 2560KiB
size=414720, type=L, name=db
size=1848320, type=L, name=wal
type=L, name=data
EOF
sfdisk -d array.img

# 기본값인 1MiB 경계에서 시작하면 XFS 의 su/sw 정렬이 RAID 스트라이프와 어긋나, 큰 쓰기도 스트라이프 하나를 통째로 채우지 못한다
# 그러면 RAID 가 패리티를 다시 계산하려고 옛 데이터를 읽어 오는 일(read-modify-write)이 늘어난다''',
    3: EX + '''cd /srv/st

# 지금 시작과 크기를 본다. 512바이트 섹터 8개가 4096바이트 섹터 하나니 모두 8 로 나눈다
sfdisk -d vdc.img
echo $((2048 / 8)) $(((2048 + 196608) / 8 - 1)) $((264192 / 8))

# fdisk -b 4096 vdc.img 로 열어 한 줄씩 친다. g 새 GPT, n 새 파티션(번호, 시작, 끝), x 전문가 메뉴, n 이름, r 돌아가기, w 저장
# data 의 끝은 빈 줄(엔터)로 두면 디스크 끝까지다
fdisk -b 4096 vdc.img <<'EOF'
g
n
1
256
24831
n
2
33024

x
n
1
boot
n
2
data
r
w
EOF

fdisk -b 4096 -l vdc.img
blkid -p -O $((33024 * 4096)) vdc.img

# GPT 의 위치 값은 모두 섹터 번호라, 섹터 크기가 다른 디스크에서는 헤더(LBA 1)부터 다른 바이트에 있다. 그래서 dd 로 옮긴 512 섹터 GPT 는 4Kn 디스크에서 읽히지 않는다
# fdisk 가 새 표를 쓸 때 옛 512 섹터 GPT 의 앞뒤 헤더를 지운다. 이미지 빌드 도구라면 대상 디스크의 논리 섹터 크기(lsblk -o NAME,LOG-SEC)를 먼저 확인한다''',
    4: EX + '''cd /srv/st
cat standard.txt

# 명령줄의 -m bigtime=1 은 [metadata] 아래 bigtime=1 이 된다. 섹터 크기는 [sector], inode 공간 비율은 [inode] 에 적는다
cat > xfs-4kn.conf <<'EOF'
[metadata]
bigtime=1
inobtcount=1
rmapbt=1

[inode]
maxpct=5

[sector]
size=4096
EOF

mkfs.xfs -c options=xfs-4kn.conf -L data1 data1.img
mkfs.xfs -c options=xfs-4kn.conf -L data2 data2.img

# 설정 파일에 적은 옵션을 명령줄에 또 주면(예: -m bigtime=0) xfsprogs 5.13 은 '-m bigtime option respecified' 로 멈춘다. 바꾸려면 설정 파일을 고친다
# 같은 원리로 배포판은 옛 커널과 맞는 설정 파일을 함께 내기도 한다. 이 버전에서는 [log] size·[naming] size 를 설정 파일로 주면 값을 잘못 읽어 실패하니 명령줄로 준다
# 4Kn 디스크에 sectsz=512 로 만든 XFS 는 그 디스크에서 마운트되지 않는다. 섹터 크기는 만들 때만 정할 수 있다''',
})

if __name__ == '__main__':
    preview(b)
