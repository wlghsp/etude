import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1380: 스토리지 단원 71(스왑·XFS·파티션 도구) 쉬운 실습 13 — 퀴즈 458(fdisk 크기 표기와 시그니처) 바로 뒤에 둔다(1381 앞). 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   "퀴즈로 배웠으면 실습을 해주는 구조"(2026-12-02). 퀴즈 454(-N 미리 보기), 455(lost+found), 456(xfs_growfs: -D 는 파일시스템 블록 단위, -m inode 비율),
#   457(스크립트에는 fdisk 대신 partx)에서 배우고 아직 손으로 하지 않은 것을 다룬다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 261개 + new_sets·migrations·02 스냅숏 grep):
#   'mkfs.xfs -N' — 1258 은 다시 만들기 전 미리 보기 한 줄, 1133 은 설정 파일 채점에 쓴다. 쓰는 중인 디스크에서 -N 만으로는 거부되고 -N -f 는 쓰지 않는다는 것을
#   다루는 실습은 0건. 'xfs_growfs -D' — 퀴즈 456 과 1038 객관식 보기 뿐(실습 0). 'imax_pct'·'imaxpct'·'xfs_growfs -m' — 퀴즈 456 뿐.
#   'lost+found' — 단원 70 의 1024 가 ext4(debugfs ln·unlink 로 되돌리기), 1038·1282 는 해설에서만. XFS 의 xfs_repair 가 붙인 번호를 크기로 원래 이름에 맞추는 것은 0건
#   (1048 Q6 은 로그의 inode 번호 → 경로, 이번 것은 이름을 잃은 inode → 백업 목록). 'partx' — 리눅스 534 에 partx -s 표를 눈으로 읽어 가장 큰 파티션을 찾는 실습이 있다. 스크립트용 -g -r -o --bytes 로 목록을 뽑는 실습은 0건.
#   같은 회차 형제 세트(1372·1376·1379·1381)와도 대조했다.
# 샌드박스 linux(etude-linux, xfsprogs 5.13·util-linux 2.37.2). 마운트를 못 하므로 xfs_growfs 는 명령을 파일에 적게 하고, 나머지는 이미지 파일로 실제로 한다.
#   기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(etude-linux, 2026-12-22): mkfs.xfs -N 은 이미 XFS 가 있는 파일에서 "appears to contain an existing filesystem" 으로 종료 코드 1(아무것도 안 찍음),
#   -N -f 는 형상만 찍고 파일을 바꾸지 않는다(md5 같음). xfs_info 는 마운트하지 않은 이미지 파일도 읽는다.
#   bsize 4096·isize 512 에서 inode 한도는 floor(floor(dblocks × imax_pct / 100) / 8) × 8 × 8 개이고, 넘게 넣은 프로토 파일은 mkfs.xfs 가
#   "Inode allocation failed [28 - No space left on device]" 로 실패한다. xfs_db -x 로 하위 디렉터리 inode 의 core.mode 를 0 으로 쓰면
#   xfs_repair -n 이 1, xfs_repair 가 그 항목을 버리고(junking entry) 안의 파일을 "disconnected inode N, moving to lost+found" 로 /lost+found/N 에 붙인다.
#   partx 는 이미지 파일을 직접 읽는다(`partx -g -r -o NR,START,SIZE --bytes`).

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && umask 022 && " + body

def one_cmd(path):
    # 주석·빈 줄이 아닌 명령 줄이 하나뿐이다 (점검 기준 10)
    return f'[ "$(grep -cvE "^[[:space:]]*(#|$)" {path})" = 1 ]'

b = SetBuilder(1380, '디스크를 바꾸기 전에 확인하기: 쓰는 중인 디스크에서 mkfs 미리 보기, xfs_growfs 에 줄 블록 수, inode 한도에 닿은 XFS, lost+found 의 번호를 원래 이름으로, partx 로 파티션 목록 스크립트',
               'mkfs.xfs·xfs_repair·xfs_growfs·fdisk 퀴즈에서 본 것을 손으로 해 봅니다. 쓰는 중인 디스크를 건드리지 않고 mkfs.xfs 의 결과를 미리 보고, '
               'xfs_growfs 에 줄 크기를 파일시스템 블록으로 계산하고, inode 비율 한도에 닿은 XFS 를 슈퍼블록으로 찾고, xfs_repair 가 lost+found 에 번호로 붙인 파일을 '
               '백업 목록과 맞춰 보고, 스크립트용 파티션 목록을 partx 로 뽑습니다.',
               'linux', '스토리지', 71, 0, '🔎',
               [{"title": "mkfs.xfs(8): -N, -f", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "xfs_growfs(8): -D, -m", "url": "https://man7.org/linux/man-pages/man8/xfs_growfs.8.html"},
                {"title": "xfs_db(8): sb, inode, print", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"},
                {"title": "xfs_repair(8): lost+found", "url": "https://man7.org/linux/man-pages/man8/xfs_repair.8.html"},
                {"title": "partx(8): --show, -o, --bytes", "url": "https://man7.org/linux/man-pages/man8/partx.8.html"}], 1380)
b.use_case = '운영 디스크를 지우지 않고 mkfs 결과를 미리 보고, xfs_growfs·inode 한도를 블록 단위로 따지고, 수리 뒤 lost+found 의 파일을 찾고, 스크립트에서 파티션 목록을 안전하게 읽을 수 있어요.'

# 1 쓰는 중인 디스크에서 mkfs 미리 보기
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
z=$((640 + r % 4 * 128)); bs=$(echo 1024 2048 4096 | cut -d' ' -f$((r / 4 % 3 + 1))); ag=$((5 + r / 12 % 6))
w=$(mktemp -d); { echo /dev/null; echo 0 0; echo 'd--755 0 0'; for f in orders users; do head -c $(( (r / 72 + ${#f}) % 90 + 30 ))K /dev/urandom > $w/$f; echo "$f.db ---644 0 0 $w/$f"; done; echo '$'; } > $w/proto
truncate -s ${z}M prod.img; mkfs.xfs -q -L prod -p $w/proto prod.img; rm -rf $w
md5sum prod.img | cut -d' ' -f1 > /var/tmp/.lab_m1
t=$(mktemp); truncate -s ${z}M $t; o=$(mkfs.xfs -N -b size=$bs -d agcount=$ag $t); rm -f $t
echo "$(echo "$o" | sed -n 's/.*agsize=\([0-9]*\) blks.*/\1/p') $(echo "$o" | sed -n 's/^data .*blocks=\([0-9]*\),.*/\1/p') $(echo "$o" | sed -n 's/^log .*blocks=\([0-9]*\),.*/\1/p')" > /var/tmp/.lab_v1
printf '다음 점검 시간에 prod.img 를 비우고 아래 옵션으로 XFS 를 다시 만든다.\n  mkfs.xfs -b size=%s -d agcount=%s -L prod prod.img\n그 전에 새 형상의 값을 미리 받아 검토하려 한다. 지금은 서비스가 쓰는 중이라 이 디스크의 내용이 바뀌면 안 된다.\n' $bs $ag > plan.txt''')

b.nt('쓰는 중인 디스크를 바꾸지 않고 mkfs.xfs 결과 미리 보기',
     f'`{D}/prod.img` 는 서비스가 쓰는 중인 XFS 입니다. `{D}/plan.txt` 의 옵션으로 다음 점검 시간에 다시 만들 예정인데, 그 전에 새 형상의 값을 검토하려 합니다.\n\n'
     f'계획의 옵션을 **이 디스크(prod.img)에 그대로 주었을 때** mkfs.xfs 가 정할 값을 `{D}/preview.txt` 에 다음 꼴로 적으세요.\n'
     '```\nagsize 할당그룹하나의블록수\nblocks 데이터블록수\nlog 로그블록수\n```\n'
     '- prod.img 의 내용은 **한 바이트도 바뀌면 안 됩니다**.',
     '`mkfs.xfs -N 옵션... 장치` 처럼 `-N` 을 주면 만들지 않고 정할 값(형상)만 찍습니다. 출력의 `meta-data=` 줄에 `agsize=`, `data` 줄에 `blocks=`, `log` 줄에 `blocks=` 가 있습니다. '
     '이미 파일시스템이 있는 장치에서는 어떻게 되는지 보고, 그때 무엇을 더 주어야 하는지는 메시지를 읽으세요. `-N` 을 빼먹으면 정말로 만들어 버리니 명령을 두 번 확인합니다.',
     f"cd {D}; cat plan.txt; md5sum prod.img\n"
     "o=$(sed -n 's/^ *mkfs.xfs \\(.*\\) prod.img$/\\1/p' plan.txt); echo \"$o\"\n"
     "mkfs.xfs -N $o prod.img; echo rc=$?        # 기존 XFS 가 있어 -N 만으로는 멈춘다\n"
     "mkfs.xfs -N -f $o prod.img | tee /tmp/geo.txt   # -N 이 있으니 -f 를 주어도 쓰지 않는다\n"
     "md5sum prod.img                            # 그대로인지 확인\n"
     "{ echo \"agsize $(sed -n 's/.*agsize=\\([0-9]*\\) blks.*/\\1/p' /tmp/geo.txt)\"\n"
     "  echo \"blocks $(sed -n 's/^data .*blocks=\\([0-9]*\\),.*/\\1/p' /tmp/geo.txt)\"\n"
     "  echo \"log $(sed -n 's/^log .*blocks=\\([0-9]*\\),.*/\\1/p' /tmp/geo.txt)\"; } > preview.txt; cat preview.txt\n\n"
     "# 같은 크기의 빈 파일(truncate -s)에 -N 을 주어도 같은 값이 나온다. 실제 장치라면 장치가 알려 주는 정렬 값까지 반영되니 대상 장치에 -N 을 주는 편이 정확하다\n"
     "# agsize·blocks 는 블록 단위다. 바이트로 보려면 bsize 를 곱한다",
     S1,
     [chk('미리 본 값이 계획의 옵션으로 만든 형상과 맞다',
          f'cd {D} && [ -s /var/tmp/.lab_v1 ] && read a d l < /var/tmp/.lab_v1 && '
          '[ "$(awk \'$1 == "agsize" {print $2}\' preview.txt 2>/dev/null)" = "$a" ] && [ "$(awk \'$1 == "blocks" {print $2}\' preview.txt)" = "$d" ] && '
          '[ "$(awk \'$1 == "log" {print $2}\' preview.txt)" = "$l" ]'),
      chk('prod.img 는 한 바이트도 바뀌지 않았다',
          f'cd {D} && [ -s /var/tmp/.lab_m1 ] && [ "$(md5sum prod.img 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_m1)" ]')])

# 2 xfs_growfs 에 줄 블록 수
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
bs=$(echo 1024 2048 4096 | cut -d' ' -f$((r % 3 + 1))); s=$(echo 256 320 384 | cut -d' ' -f$((r / 3 % 3 + 1))); t=$(echo 768 1024 1280 1536 | cut -d' ' -f$((r / 9 % 4 + 1)))
truncate -s 2G data.img; mkfs.xfs -q -b size=$bs -d size=${s}m -L data data.img
echo "$((t * 1048576 / bs))" > /var/tmp/.lab_n2
printf '# /etc/fstab\nUUID=%s / xfs defaults 0 0\n/dev/vg0/data /srv/data xfs defaults 0 0\n' "$(cat /proc/sys/kernel/random/uuid)" > fstab
printf '작업 기록\n- LV /dev/vg0/data 를 2GiB 로 늘렸다(lvextend). data.img 가 그 LV 를 옮겨 둔 것이다.\n- 그 위의 XFS 는 아직 %sMiB 다. 이 XFS 를 정확히 %sMiB 로 늘린다. 남는 LV 공간은 스냅숏 여유로 비워 둔다.\n- xfs_growfs 는 마운트한 채로 돌려야 해서, 오늘 밤 작업자가 그대로 돌릴 명령 한 줄을 grow.sh 에 적어 둔다.\n' $s $t > ticket.txt''')

b.nt('xfs_growfs 에 줄 크기를 파일시스템 블록으로 계산하기',
     f'`{D}/data.img` 는 LV `/dev/vg0/data` 를 옮겨 둔 이미지이고(`{D}/fstab`, `{D}/ticket.txt`), 그 위 XFS 를 티켓의 크기로 **정확히** 늘리려 합니다. '
     'LV 끝까지 늘리면 안 됩니다. xfs_growfs 는 마운트된 파일시스템에만 쓸 수 있어 이 실습 환경에서는 돌릴 수 없으니, 작업자가 그대로 돌릴 **명령 한 줄**을 '
     f'`{D}/grow.sh` 에 적으세요. 대상은 fstab 의 마운트 지점이나 장치 이름으로 줍니다.',
     '`xfs_growfs -D 크기 대상` 의 크기는 바이트나 MiB 가 아니라 **파일시스템 블록 수**입니다. 블록 크기는 `xfs_info 이미지` 의 data 줄 `bsize=` 로 봅니다'
     '(마운트하지 않은 이미지 파일도 읽습니다). `-d` 만 주면 장치 끝까지 늘립니다.',
     f"cd {D}; cat ticket.txt fstab\n"
     "xfs_info data.img | grep -E '^data'          # bsize 와 지금 blocks\n"
     "bs=$(xfs_info data.img | sed -n 's/^data .*bsize=\\([0-9]*\\).*/\\1/p')\n"
     "t=$(sed -n 's/.*정확히 \\([0-9]*\\)MiB.*/\\1/p' ticket.txt)\n"
     "echo \"xfs_growfs -D $((t * 1024 * 1024 / bs)) /srv/data\" > grow.sh; cat grow.sh\n\n"
     "# 실제로 돌리기 전에는 xfs_growfs -n /srv/data 로 지금 형상을 다시 본다(바꾸지 않는다)\n"
     "# XFS 는 줄일 수 없으니, 블록 수를 바이트로 잘못 넣어 너무 크게 늘리면 되돌릴 수 없다",
     S2,
     joined(f'{D}/grow.sh', [
         chk('명령이 한 줄이다', f'[ -s {D}/grow.sh ] && ' + one_cmd(f'{D}/grow.sh')),
         chk('xfs_growfs 가 티켓 크기의 블록 수로 data 를 늘린다',
             f'[ -s /var/tmp/.lab_n2 ] && [ -s {D}/grow.sh ] && n=$(cat /var/tmp/.lab_n2) && grep -vE "^[[:space:]]*(#|$)" {D}/grow.sh | awk -v n=$n \'{{i = 1; if ($i == "sudo") i++; if ($i != "xfs_growfs") next; ok = 0; tg = 0; bad = 0; '
             'for (i = i + 1; i <= NF; i++) {if ($i == "-D") {i++; if ($i == n) ok++; else bad = 1} else if ($i == "-D" n) ok++; else if ($i == "-d") {} '
             'else if ($i == "/srv/data" || $i == "/srv/data/" || $i == "/dev/vg0/data" || $i == "/dev/mapper/vg0-data") tg++; else bad = 1} good = (!bad && ok == 1 && tg == 1)} END {exit !(NR == 1 && good)}\'')]))

# 3 inode 한도에 닿은 XFS
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
case $((r % 6)) in 0) roles="L n n n";; 1) roles="n L n n";; 2) roles="n n L n";; 3) roles="n n n L";; 4) roles="L n L n";; *) roles="n L n L";; esac
w=$(mktemp -d); i=1; one=0; : > /var/tmp/.lab_x3; : > fs.lines
for t in $roles; do
  mp=/srv/$(echo spool mail cache queue thumbs | cut -d' ' -f$(( (r / 6 + i) % 5 + 1)))$i
  if [ $t = L ]; then z=$(echo 192 256 | cut -d' ' -f$(( (r / (i + 6)) % 2 + 1))); p=1
  elif [ $one = 0 ]; then z=$(echo 256 384 | cut -d' ' -f$(( (r / (i + 5)) % 2 + 1))); p=1; one=1   # 한도에 닿지 않은 p=1 볼륨을 하나는 섞는다
  else z=384; p=$((2 + (r / (i + 3)) % 2)); fi
  mx=$(( z * 256 * p / 100 / 8 * 64 ))
  if [ $t = L ]; then n=$((mx - 100)); else n=$((mx * (45 + (r / (i + 1)) % 20) / 100)); fi
  { echo /dev/null; echo 0 0; echo 'd--755 0 0'; echo 'm d--755 0 0'; seq 1 $n | sed 's/.*/f& ---644 0 0 \/dev\/null/'; echo '$'; echo '$'; } > $w/p
  truncate -s ${z}M vol$i.img; mkfs.xfs -q -i maxpct=$p -p $w/p vol$i.img
  echo "UUID=$(xfs_admin -u vol$i.img | sed 's/^UUID = //') $mp xfs defaults 0 0" >> fs.lines
  [ $t = L ] && echo $mp >> /var/tmp/.lab_x3; i=$((i + 1))
done; rm -rf $w
{ echo '# /etc/fstab'; cat fs.lines; } > fstab; rm -f fs.lines
printf '증상: 몇몇 볼륨에서 df 로는 빈 공간이 넉넉한데 새 파일을 만들면 "No space left on device" 가 난다.\nvol1.img ~ vol4.img 는 fstab 의 볼륨들을 옮겨 둔 이미지다.\n조치 계획: inode 한도에 닿은 볼륨만 inode 최대 비율을 25%% 로 올린다(마운트한 채 xfs_growfs).\n' > ticket.txt''')

b.nt('inode 비율 한도에 닿은 XFS 를 찾아 한도를 올리는 명령 적기',
     f'`{D}/vol1.img` ~ `vol4.img` 는 `{D}/fstab` 의 XFS 볼륨들입니다(`{D}/ticket.txt`). 몇몇은 빈 블록이 넉넉한데도 새 파일을 만들 수 없습니다. '
     'XFS 는 inode 가 쓸 수 있는 공간을 전체의 일정 비율(imaxpct)로 묶어 두기 때문입니다.\n\n'
     '- 볼륨마다 **inode 가 차지한 공간**(icount × inodesize)이 **inode 한도**(dblocks × blocksize × imax_pct ÷ 100)의 **95% 이상**이면 한도에 닿은 것으로 봅니다.\n'
     f'- 한도에 닿은 볼륨마다 inode 최대 비율을 **25** 로 올리는 xfs_growfs 명령을 한 줄씩 `{D}/fix.sh` 에 적으세요. 대상은 fstab 의 마운트 지점입니다. '
     '닿지 않은 볼륨의 줄은 넣지 않습니다(이 실습 환경은 마운트를 못 하니 적기만 합니다).',
     '`xfs_db -r -c "sb 0" -c "p icount" 이미지` 처럼 슈퍼블록 값을 읽습니다. `p` 뒤에 `icount inodesize dblocks blocksize imax_pct` 를 한꺼번에 줘도 됩니다. '
     '파일 수가 많은 볼륨이 한도에 닿은 것은 아닙니다. 이미지와 마운트 지점은 UUID(`xfs_admin -u`)로 맞춥니다. '
     'xfs_growfs 의 `-m 비율` 이 inode 최대 비율(mkfs.xfs 의 `-i maxpct=`)을 바꿉니다.',
     f"cd {D}; cat ticket.txt fstab\n"
     ": > fix.sh\n"
     "for i in 1 2 3 4; do\n"
     "  set -- $(xfs_db -r -c 'sb 0' -c 'p icount inodesize dblocks blocksize imax_pct' vol$i.img | awk '{print $3}')\n"
     "  used=$(($1 * $2)); lim=$(($3 * $4 / 100 * $5)); echo \"vol$i icount=$1 쓴=$used 한도=$lim\"\n"
     "  if [ $((used * 100)) -ge $((lim * 95)) ]; then\n"
     "    u=$(xfs_admin -u vol$i.img | sed 's/^UUID = //'); mp=$(awk -v u=\"UUID=$u\" '$1 == u {print $2}' fstab)\n"
     "    echo \"xfs_growfs -m 25 $mp\" >> fix.sh\n"
     "  fi\n"
     "done; cat fix.sh\n\n"
     "# 한도는 비율이라 작은 볼륨일수록 일찍 닿는다. df -i 로 IFree 가 0 에 가깝고 df 의 빈 공간은 넉넉하면 이 경우를 의심한다\n"
     "# 비율을 올려도 이미 쓰는 블록을 옮기지는 않는다. 새 inode 를 그만큼 더 만들 수 있게 될 뿐이다",
     S3,
     joined(f'{D}/fix.sh', [chk('한도에 닿은 볼륨의 마운트 지점마다 계획대로 비율을 올리는 명령이 한 줄씩 있다',
          f'[ -s /var/tmp/.lab_x3 ] && [ -s {D}/fix.sh ] && {{ grep -vE "^[[:space:]]*(#|$)" {D}/fix.sh > /tmp/.fx3; true; }} && '
          'awk \'{i = 1; if ($i == "sudo") i++; if ($i != "xfs_growfs") exit 1; m = 0; t = ""; for (i = i + 1; i <= NF; i++) {if ($i == "-m") {i++; if ($i == "25") m++; else exit 1} '
          'else if ($i == "-m25") m++; else if ($i ~ /^\\//) {if (t != "") exit 1; t = $i; sub(/\\/$/, "", t)} else exit 1} if (m != 1 || t == "") exit 1; print t}\' /tmp/.fx3 > /tmp/.fx3m && '
          '[ "$(sort /tmp/.fx3m)" = "$(sort /var/tmp/.lab_x3)" ] && [ "$(wc -l < /tmp/.fx3m)" = "$(wc -l < /var/tmp/.lab_x3)" ]')]))

# 4 lost+found 의 번호를 원래 이름으로
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
w=$(mktemp -d); A=$(echo reports invoices | cut -d' ' -f$((r % 2 + 1))); B=$(echo exports archive | cut -d' ' -f$((r / 2 % 2 + 1)))
{ echo /dev/null; echo 0 0; echo 'd--755 0 0'; echo 'data d--755 0 0'; k=0
  for dd in $A $B; do echo "$dd d--755 0 0"; for f in jan feb mar apr; do k=$((k + 1)); sz=$(( (k * 7 + r % 13 + 3) * 1000 + k * 37 )); head -c $sz /dev/urandom > $w/$dd-$f
      echo "$f.csv ---644 0 0 $w/$dd-$f"; echo "/data/$dd/$f.csv $sz" >> $w/inv; done; echo '$'; done
  echo '$'; echo 'etc d--755 0 0'; head -c $((r % 900 + 100)) /dev/urandom > $w/conf; echo "app.conf ---644 0 0 $w/conf"; echo "/etc/app.conf $(stat -c %s $w/conf)" >> $w/inv; echo '$'; echo '$'; } > $w/proto
truncate -s 320M data.img; mkfs.xfs -q -L data -p $w/proto data.img
x=$(echo $A $B | cut -d' ' -f$((r / 4 % 2 + 1)))
xfs_db -r -c "ls /data/$x" data.img | awk -v d=/data/$x '$3 == "regular" {print $2, d "/" $(NF-1)}' | sort > /var/tmp/.lab_l4
awk '{print $1}' /var/tmp/.lab_l4 | sort > /var/tmp/.lab_i4
sort $w/inv > inventory.txt; rm -rf $w
xfs_db -x -c "path /data/$x" -c 'write core.mode 0' data.img >/dev/null 2>&1
xfs_admin -u data.img > /var/tmp/.lab_u4
xfs_repair -n data.img >/dev/null 2>&1 && echo 'setup: 손상이 안 됨' >&2
printf '어젯밤 저장 장치 오류 뒤 data.img 를 점검하니 디렉터리 하나가 망가져 있다. 아직 고치지 않았다.\ninventory.txt 는 사고 전날 백업 목록(경로와 바이트 크기)이다.\n' > ticket.txt''')

b.nt('xfs_repair 가 lost+found 에 번호로 붙인 파일을 원래 이름에 맞추기',
     f'`{D}/data.img` 는 디렉터리 하나가 망가진 XFS 입니다(`{D}/ticket.txt`). 고친 뒤에 어떤 파일이 이름을 잃었는지 찾아 원래 자리로 돌릴 목록을 만들려 합니다.\n\n'
     '1. `xfs_repair` 로 data.img 를 고쳐 `xfs_repair -n` 이 문제 없이 끝나게 하세요. 다시 포맷하면 안 됩니다.\n'
     f'2. 수리 뒤 `/lost+found` 에 번호 이름으로 붙은 파일마다 원래 경로를 찾아 `{D}/lost.txt` 에 `번호 원래경로` 꼴로 한 줄씩 쓰세요(예: `1234 /data/x/y.csv`). '
     f'단서는 `{D}/inventory.txt`(사고 전날 백업 목록: 경로와 바이트 크기)입니다.',
     'xfs_repair 는 어디에도 연결되지 않은 inode 를 `/lost+found` 에 inode 번호를 이름으로 붙입니다(수리 출력의 "moving to lost+found" 줄). '
     '마운트 없이 `xfs_db -r -c "ls /lost+found" data.img` 로 목록을, `xfs_db -r -c "inode 번호" -c "p core.size" data.img` 로 크기를 봅니다. '
     '`ls` 출력의 마지막 칸은 `(good)` 이라 이름은 그 앞 칸입니다. 망가진 디렉터리가 어디였는지는 수리 출력과 지금 남은 디렉터리를 비교하면 알 수 있습니다.',
     f"cd {D}; cat ticket.txt inventory.txt\n"
     "xfs_repair -n data.img; echo rc=$?\n"
     "xfs_repair data.img                          # junking entry ... , moving to lost+found 줄을 읽는다\n"
     "xfs_repair -n data.img; echo rc=$?\n"
     "xfs_db -r -c 'ls /data' data.img; xfs_db -r -c 'ls /lost+found' data.img\n"
     ": > lost.txt\n"
     "for n in $(xfs_db -r -c 'ls /lost+found' data.img | awk '$3 == \"regular\" {print $(NF-1)}'); do\n"
     "  sz=$(xfs_db -r -c \"inode $n\" -c 'p core.size' data.img | awk '{print $3}')\n"
     "  echo \"$n $(awk -v s=$sz '$2 == s {print $1}' inventory.txt)\" >> lost.txt\n"
     "done; cat lost.txt\n\n"
     "# 크기가 겹치면 내용으로 가린다: xfs_db 의 bmap 으로 블록을 찾아 dd 로 읽고 백업과 체크섬을 비교한다\n"
     "# 마운트할 수 있는 서버라면 mkdir /data/reports 뒤 mv /mnt/lost+found/번호 /data/reports/jan.csv 처럼 되돌린다",
     S4,
     [chk('data.img 가 점검을 문제 없이 통과하고 다시 포맷하지 않았다',
          f'cd {D} && [ -s /var/tmp/.lab_u4 ] && xfs_repair -n data.img >/dev/null 2>&1 && [ "$(xfs_admin -u data.img 2>/dev/null)" = "$(cat /var/tmp/.lab_u4)" ] && '
          '[ "$(xfs_db -r -c "ls /lost+found" data.img 2>/dev/null | awk \'$3 == "regular" {print $(NF-1)}\' | sort)" = "$(cat /var/tmp/.lab_i4)" ]'),
      chk('lost+found 의 번호마다 원래 경로가 맞다',
          f'cd {D} && [ -s /var/tmp/.lab_l4 ] && [ "$(awk \'NF {{print $1, $2}}\' lost.txt 2>/dev/null | sort)" = "$(cat /var/tmp/.lab_l4)" ]')])

# 5 partx 로 파티션 목록 스크립트
# 시험 디스크: 씨앗 $1 로 GPT(파티션 2~4개)와 dos(2~3개) 이미지를 디렉터리 $2 에 만든다
GEN5 = ("awk -v s=\"$1\" 'BEGIN {srand(s); n = 2 + int(rand() * 3); print \"label: gpt\"; for (i = 1; i < n; i++) printf \"size=%dMiB, type=L\\n\", 8 + int(rand() * 60); "
        "print \"type=S\"}' | sfdisk -q \"$2/g.img\" && "
        "awk -v s=\"$1\" 'BEGIN {srand(s + 7); n = 2 + int(rand() * 2); print \"label: dos\"; for (i = 1; i <= n; i++) printf \"start=%d, size=%d, type=83\\n\", 2048 + (i - 1) * 70000 + int(rand() * 200) * 8, 20000 + int(rand() * 4000)}' | sfdisk -q \"$2/d.img\"")
REF5 = "sfdisk -d \"$1\" | sed -n 's/^.*img\\([0-9]*\\) : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2 \\3/p' | awk '{print $1, $2, $3 * 512}'"
S5 = prep('''mkdir -p disks && truncate -s 256M disks/a.img disks/b.img && set -- $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') disks && ''' + GEN5.replace('g.img', 'a.img').replace('d.img', 'b.img') + '''
printf '백업 도구가 디스크마다 "번호 시작섹터 바이트크기" 목록을 받아 파티션 단위로 이미지를 뜬다.\\n지금은 fdisk -l 출력을 잘라 쓰는데, util-linux 를 올린 뒤 열 모양이 바뀌어 목록이 깨졌다.\\n' > ticket.txt''')

b.nt('스크립트에서 쓸 파티션 목록은 partx 로 뽑기',
     f'백업 도구에 넘길 파티션 목록을 만드는 스크립트 `{D}/parts.sh` 를 쓰세요(`{D}/ticket.txt`). `bash parts.sh 디스크이미지` 로 실행하면 '
     '파티션마다 `번호 시작섹터 바이트크기` 를 공백 하나로 나눠 한 줄씩, 번호 순서대로 찍습니다. 머리줄은 찍지 않습니다.\n\n'
     f'- GPT 와 MBR(dos) 디스크 모두에서 맞아야 합니다. 예시 디스크는 `{D}/disks/a.img`(GPT), `b.img`(dos)이고, 채점은 다른 디스크로도 돌려 봅니다.\n'
     '- 예: `1 2048 104857600`',
     '`fdisk -l 디스크` 의 출력은 사람이 읽으라고 만든 것이라 버전에 따라 모양이 바뀔 수 있습니다. 스크립트에는 `partx` 를 씁니다. '
     '`partx --show 디스크` 가 표를 보여 주고, `-o NR,START,SIZE` 로 열을 고르고, `--bytes` 로 크기를 바이트로, `-g` 로 머리줄을 빼고, `-r` 로 칸 맞춤 공백 없이 찍습니다.',
     f"cd {D}; cat ticket.txt\n"
     "fdisk -l disks/a.img; partx --show disks/a.img\n"
     "cat > parts.sh <<'EOF'\n"
     "#!/bin/bash\n"
     "# $1: 디스크(이미지). 파티션마다 \"번호 시작섹터 바이트크기\"\n"
     "partx -g -r -o NR,START,SIZE --bytes \"$1\"\n"
     "EOF\n"
     "bash parts.sh disks/a.img; bash parts.sh disks/b.img\n\n"
     "# -P 는 NR=\"1\" START=\"2048\" 꼴(셸 변수로 읽기 좋다), -o 에 UUID·NAME·TYPE 도 넣을 수 있다\n"
     "# 실제 디스크에서 partx -a/-u 는 커널에 파티션을 알리는 다른 기능이다. 목록만 볼 때는 --show 만 쓴다",
     S5,
     [chk('예시 디스크 두 개의 목록이 맞다',
          f'cd {D} && [ -s parts.sh ] && for x in disks/a.img disks/b.img; do set -- $x; [ "$(timeout 5 bash parts.sh $x 2>/dev/null | sed "s/[[:space:]]*$//")" = "$({REF5})" ] || exit 1; done'),
      chk('다른 GPT·dos 디스크에서도 목록이 맞다',
          f'cd {D} && [ -s parts.sh ] && d=$(mktemp -d) && truncate -s 300M $d/g.img $d/d.img && set -- $(od -An -N4 -tu4 /dev/urandom | tr -d " ") $d && {GEN5} && '
          f'for x in $d/g.img $d/d.img; do set -- $x; [ "$(timeout 5 bash parts.sh $x 2>/dev/null | sed "s/[[:space:]]*$//")" = "$({REF5})" ] || {{ rm -rf $d; exit 1; }}; done && rm -rf $d')])

b.choice('xfs_growfs 를 한 번 돌릴 수 있다면',
         'LV 를 500GiB 늘린 뒤 마운트된 `/srv/data` 의 XFS 를 늘리려 합니다. 블록 수를 계산하기 귀찮아서 늘어난 LV 끝까지 모두 쓰려 합니다. 알맞은 명령은?',
         '크기를 주지 않을 때 쓰는 옵션을 떠올리세요.',
         ['xfs_growfs -d /srv/data',
          'xfs_growfs -D 500G /srv/data',
          'xfs_growfs -n -d /srv/data',
          'xfs_repair -d /srv/data'], 0,
         '`-d` 는 데이터 영역을 장치가 허락하는 가장 큰 크기까지 늘립니다. `-D` 의 값은 파일시스템 블록 수로 읽으므로 `500G` 는 500GiB 를 뜻하지 않고, '
         '`-n` 은 형상만 보여 주고 바꾸지 않습니다. xfs_repair 는 마운트하지 않은 파일시스템을 고치는 도구입니다.')

b.fill('마운트 없이 inode 크기 읽기',
       '마운트하지 않은 XFS 이미지 `vol.img` 에서 파일 inode 263 의 크기(바이트)를 보려 합니다. 빈칸을 채우세요.',
       'inode 를 고른 뒤 그 inode 의 어느 칸을 찍을지 정합니다.',
       'xfs_db -r -c "inode 263" -c "p {0}" vol.img',
       ['core.size', 'core.nblocks', 'icount', 'dblocks'], [0],
       '`inode 번호` 로 inode 를 고르고 `p core.size` 로 파일 크기(바이트)를 찍습니다. `core.nblocks` 는 차지한 블록 수, `icount`·`dblocks` 는 슈퍼블록(sb 0)의 칸입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat plan.txt

# 계획의 옵션에 -N 을 붙이면 만들지 않고 정할 값만 보여 준다
# 이미 XFS 가 있어 -N 만으로는 멈추니 -f 도 붙인다. -N 이 있으면 -f 를 주어도 쓰지 않는다
mkfs.xfs -N -f -b size=2048 -d agcount=10 -L prod prod.img

# 첫 줄의 agsize, data 줄의 blocks, log 줄의 blocks 를 옮긴다
cat > preview.txt <<'EOF'
agsize 52429
blocks 524288
log 5120
EOF

# 같은 크기의 빈 파일(truncate -s)에 -N 을 주어도 같은 값이 나온다. 실제 장치라면 장치가 알려 주는 정렬 값까지 반영되니 대상 장치에 -N 을 주는 편이 정확하다
# agsize·blocks 는 블록 단위다. 바이트로 보려면 bsize 를 곱한다''',
    2: EX + '''cd /srv/st
cat ticket.txt fstab

# data 줄의 bsize 가 블록 크기다
xfs_info data.img

# 늘릴 크기를 바이트로 바꿔 블록 크기로 나눈다. 1536MiB, 4096바이트면 이렇다
echo $((1536 * 1024 * 1024 / 4096))

echo "xfs_growfs -D 393216 /srv/data" > grow.sh

# 실제로 돌리기 전에는 xfs_growfs -n /srv/data 로 지금 형상을 다시 본다(바꾸지 않는다)
# XFS 는 줄일 수 없으니, 블록 수를 바이트로 잘못 넣어 너무 크게 늘리면 되돌릴 수 없다''',
    3: EX + '''cd /srv/st
cat ticket.txt fstab

# 볼륨마다 UUID 와 슈퍼블록 값을 본다
for i in 1 2 3 4; do xfs_admin -u vol$i.img; xfs_db -r -c 'sb 0' -c 'p icount inodesize dblocks blocksize imax_pct' vol$i.img; done

# 한도의 몇 % 를 썼는지 구한다. icount x inodesize x 100 / (dblocks x blocksize x imax_pct / 100)
echo $((3904 * 512 * 100 / (49152 * 4096 * 1 / 100)))

# 95 이상인 볼륨만 적는다. 마운트 지점은 fstab 에서 UUID 로 찾는다
cat > fix.sh <<'EOF'
xfs_growfs -m 25 /srv/spool3
EOF

# 한도는 비율이라 작은 볼륨일수록 일찍 닿는다. df -i 로 IFree 가 0 에 가깝고 df 의 빈 공간은 넉넉하면 이 경우를 의심한다
# 비율을 올려도 이미 쓰는 블록을 옮기지는 않는다. 새 inode 를 그만큼 더 만들 수 있게 될 뿐이다''',
    4: EX + '''cd /srv/st
cat ticket.txt inventory.txt

# 고친다. junking entry 줄에 망가진 디렉터리 이름이, moving to lost+found 줄에 이름을 잃은 번호가 나온다
xfs_repair data.img
xfs_repair -n data.img

# 이름을 잃은 파일의 번호를 보고, 번호마다 크기를 읽는다
xfs_db -r -c 'ls /lost+found' data.img
xfs_db -r -c 'inode 535361' -c 'p core.size' data.img

# inventory.txt 에서 크기가 같은 경로를 찾아 번호와 짝지어 적는다
cat > lost.txt <<'EOF'
535361 /data/invoices/jan.csv
535362 /data/invoices/feb.csv
535363 /data/invoices/mar.csv
535364 /data/invoices/apr.csv
EOF

# 크기가 겹치면 내용으로 가린다: xfs_db 의 bmap 으로 블록을 찾아 dd 로 읽고 백업과 체크섬을 비교한다
# 마운트할 수 있는 서버라면 mkdir /data/reports 뒤 mv /mnt/lost+found/번호 /data/reports/jan.csv 처럼 되돌린다''',
})

if __name__ == '__main__':
    preview(b)
