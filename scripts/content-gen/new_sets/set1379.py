import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1379: 스토리지 단원 71(스왑·XFS·파티션 도구) 쉬운 실습 12 — 퀴즈 454(mkfs.xfs 로 XFS 만들기) 바로 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   "퀴즈로 배웠으면 실습을 해주는 구조"(2026-12-02). 퀴즈 452(swapon: -p 우선순위·fstab pri=·-a 와 noauto·-e 와 nofail·--show/-s)와
#   454(mkfs.xfs: -f 기존 파일시스템 감지, -L 12자 한도)에서 배우고 아직 손으로 하지 않은 것을 다룬다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 261개 + new_sets·migrations·02 스냅숏 grep):
#   'pri=' 'swapon -p' — 퀴즈 452 뿐(실습 0). 'proc/swaps' — 퀴즈 452 해설 뿐. 'xfs_admin -L' — 0건(레이블 바꾸기는 단원 70 의 578 이 ext4 e2label).
#   'noauto'·'nofail' — 단원 70·리눅스 fstab 세트(1020·1044·536 등)가 마운트 줄에서 다룬다. 스왑 줄의 noauto(swapon -a 제외)·nofail(없는 장치 건너뛰기)은 0건.
#   'MemAvailable' — 리눅스·시스템 설계(메모리 읽기)에 있으나 "끌 수 있는 스왑 고르기"(swapoff 전 여유 계산)는 0건.
#   'appears to contain an existing filesystem'·'mkfs.xfs -f' 로 맞는 디스크만 다시 만들기 — 0건(1258 은 -f 로 UUID 를 지키며 다시 만들기, 1126 은 새로 나눌 때 옛 서명).
#   같은 회차 형제 세트(1372·1376·1380·1381) 와도 대조: 1376(단원 70, blkid) 은 레이블로 찾기만 하고 바꾸지 않는다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2·xfsprogs 5.13). swapon·swapoff·마운트는 못 하므로 fstab·/proc 사본과 이미지 파일로 한다.
#   기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(etude-linux, 2026-12-22): xfs_admin -L 은 13자 이상을 받으면 "truncating label length from 13 to 12" 를 찍고 앞 12자로 쓴다
#   (mkfs.xfs -L 은 13자를 Invalid value 로 거부). mkfs.xfs 는 ext4·xfs 가 있는 파일에 "appears to contain an existing filesystem (ext4)" 와
#   "Use the -f option to force overwrite." 로 종료 코드 1. mkswap 을 dos/gpt 표가 있는 통째 디스크에 하면 "don't erase bootbits sectors
#   (dos partition table detected). Use -f to force." 를 찍고 스왑은 만들되 첫 섹터의 표를 남긴다(wipefs 에 swap 과 dos 가 함께 보임).
#   findmnt --verify 는 스왑 줄의 pri=·noauto 를 따지지 않으므로 채점은 awk 로 옵션을 나눠 본다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && umask 022 && " + body

# fstab 을 비교용으로 고르게 펴는 awk. 주석·빈 줄을 빼고, 스왑 줄의 옵션에서 이름이 주어진 옵션(정규식 X)을 뺀 뒤 여섯 칸을 한 칸 띄어 찍는다
def norm(x):
    return ("awk '!/^[[:space:]]*#/ && NF {if ($3 == \"swap\") {n = split($4, a, \",\"); o = \"\"; "
            "for (i = 1; i <= n; i++) if (a[i] !~ /^(" + x + ")$/) o = o (o == \"\" ? \"\" : \",\") a[i]; $4 = o} print $1, $2, $3, $4, $5, $6}'")

b = SetBuilder(1379, '스왑 고르기와 XFS 레이블: 빠른 스왑부터 쓰게 하기, 부팅 때 켜지 않을 스왑, 지금 끌 수 있는 스왑 고르기, XFS 레이블 바꾸기, 쓰던 디스크에 XFS 다시 만들기',
               'swapon 과 mkfs.xfs 퀴즈에서 본 것을 손으로 해 봅니다. fstab 의 스왑 줄에 우선순위·noauto·nofail 을 알맞게 적고, '
               '/proc/meminfo 와 /proc/swaps 사본으로 지금 끌 수 있는 스왑을 고르는 스크립트를 쓰고, XFS 레이블을 12자 한도에 맞춰 바꾸고, '
               '기존 파일시스템이 있는 디스크 가운데 맞는 디스크에만 XFS 를 다시 만듭니다.',
               'linux', '스토리지', 71, 0, '🔀',
               [{"title": "swapon(8): -p, -a, -e, --show", "url": "https://man7.org/linux/man-pages/man8/swapon.8.html"},
                {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"},
                {"title": "proc(5): /proc/meminfo, /proc/swaps", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "xfs_admin(8): -L, -l", "url": "https://man7.org/linux/man-pages/man8/xfs_admin.8.html"},
                {"title": "mkfs.xfs(8): -f, -L", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"}], 1379)
b.use_case = '스왑이 여러 개인 서버에서 빠른 스왑부터 쓰게 하고, 끄기 전에 메모리 여유를 따지고, XFS 레이블을 바꾸고, 쓰던 디스크를 골라 다시 포맷할 수 있어요.'

# 1 빠른 스왑부터 쓰게 하기 (pri=)
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
k=$((r % 3)); i=0; : > /var/tmp/.lab_p1; : > sw.lines
printf 'NAME ROTA   SIZE\n' > lsblk.txt
for d in sda sdb sdc; do
  u=$(cat /proc/sys/kernel/random/uuid)
  if [ $i = $k ]; then printf '%-4s %4s %6s\n' $d 0 $(echo 894.3G 447.1G | cut -d' ' -f$((r / 3 % 2 + 1))) >> lsblk.txt; echo "$u ssd" >> /var/tmp/.lab_p1
  else printf '%-4s %4s %6s\n' $d 1 $(echo 3.6T 1.8T | cut -d' ' -f$((r / 6 % 2 + 1))) >> lsblk.txt; echo "$u hdd" >> /var/tmp/.lab_p1; fi
  echo "/dev/${d}2: UUID=\"$u\" TYPE=\"swap\"" >> blkid.txt
  o=$(echo sw defaults | cut -d' ' -f$(( (r / (i + 12)) % 2 + 1)))
  [ $i = $(( (k + 1 + r / 24 % 2) % 3 )) ] && o="$o,pri=$(( r / 48 % 3 * 5 + 5 ))"
  echo "UUID=$u none swap $o 0 0" >> sw.lines; i=$((i + 1))
done
{ echo '# /etc/fstab'; echo "UUID=$(cat /proc/sys/kernel/random/uuid) / xfs defaults 0 0"; echo "UUID=$(cat /proc/sys/kernel/random/uuid) /boot xfs defaults 0 0"
  if [ $((r / 96 % 2)) = 0 ]; then cat sw.lines; else sort -r sw.lines; fi; } > fstab; rm -f sw.lines
''' + norm('pri=.*') + r''' fstab | sort > /var/tmp/.lab_f1
printf '# 이 서버의 스왑은 디스크 세 개에 하나씩 있다 (lsblk -d -o NAME,ROTA,SIZE, blkid 결과를 옮겨 둔 것)\n# ROTA 1 = 회전 디스크(HDD), 0 = SSD\n' > note.txt''')

b.nt('빠른 디스크의 스왑부터 쓰게 fstab 에 우선순위 주기',
     f'이 서버에는 디스크 세 개에 스왑 파티션이 하나씩 있습니다. `{D}/lsblk.txt` 와 `{D}/blkid.txt` 는 서버에서 옮겨 온 출력이고, `{D}/fstab` 이 서버의 /etc/fstab 사본입니다. '
     '지금은 우선순위가 제멋대로라 커널이 느린 HDD 스왑부터 채웁니다.\n\n'
     '부팅 때 `swapon -a` 가 다음처럼 켜도록 fstab 의 스왑 줄을 고치세요.\n'
     '- **SSD 위의 스왑**을 가장 먼저 씁니다(우선순위가 가장 높음).\n'
     '- **HDD 위의 두 스왑**은 서로 **같은 우선순위**로 두어 커널이 번갈아 쓰게 하고, SSD 스왑보다 낮게 둡니다.\n'
     '- 우선순위는 swapon 이 받는 범위 안의 값으로 각 스왑 줄에 하나씩 적습니다. 그 밖의 옵션·값·줄은 그대로 둡니다.',
     'fstab 의 스왑 줄은 넷째 칸(옵션)에 `pri=숫자` 를 붙여 우선순위를 줍니다(`sw,pri=10`). swapon 의 우선순위는 0~32767 이고 숫자가 클수록 먼저 씁니다. '
     '`lsblk` 의 ROTA 가 0 인 디스크가 SSD 입니다. 어느 스왑 줄이 어느 디스크인지는 UUID 로 맞춥니다. 이미 붙은 `pri=` 가 있으면 바꾸고 하나만 남기세요.',
     f"cd {D}; cat note.txt lsblk.txt blkid.txt fstab\n"
     "ssd=$(awk 'NR > 1 && $2 == 0 {print $1}' lsblk.txt)\n"
     "u=$(sed -n \"s|^/dev/${ssd}2: UUID=\\\"\\([^\\\"]*\\)\\\".*|\\1|p\" blkid.txt); echo \"SSD 스왑: $ssd $u\"\n"
     "awk -v u=\"UUID=$u\" '!/^#/ && $3 == \"swap\" {sub(/,pri=[0-9]+/, \"\", $4); $4 = $4 \",pri=\" ($1 == u ? 100 : 10)} {print}' fstab > /tmp/fstab.new && cat /tmp/fstab.new > fstab\n"
     "cat fstab\n\n"
     "# 우선순위가 같은 스왑은 커널이 돌아가며(라운드 로빈) 쓴다. 디스크 두 개에 나눠 쓰면 HDD 쓰기가 한쪽에 몰리지 않는다\n"
     "# 우선순위를 주지 않으면 커널이 켠 순서대로 -2, -3 처럼 음수 값을 매겨 먼저 켠 것부터 쓴다\n"
     "# 실제 서버에서는 swapoff -a && swapon -a 로 다시 켜고 swapon --show 의 PRIO 칸으로 확인한다",
     S1,
     [chk('SSD 스왑의 우선순위가 가장 높고 HDD 두 스왑은 서로 같다',
          f'cd {D} && [ -s /var/tmp/.lab_p1 ] && awk \'NR == FNR {{role[$1] = $2; next}} /^[[:space:]]*#/ || NF == 0 {{next}} '
          '$3 == "swap" {u = $1; sub(/^UUID=/, "", u); if (!(u in role) || seen[u]++) bad = 1; n = split($4, a, ","); c = 0; p = ""; '
          'for (i = 1; i <= n; i++) if (a[i] ~ /^pri=/) {c++; p = substr(a[i], 5)} '
          'if (c != 1 || p !~ /^[0-9]+$/ || p + 0 > 32767) bad = 1; ns++; if (role[u] == "ssd") s = p + 0; else h[++nh] = p + 0} '
          'END {exit !(!bad && ns == 3 && nh == 2 && h[1] == h[2] && s > h[1])}\' /var/tmp/.lab_p1 fstab'),
      chk('우선순위 말고는 fstab 의 줄과 값이 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_f1 ] && [ "$({norm("pri=.*")} fstab | sort)" = "$(cat /var/tmp/.lab_f1)" ]')])

# 2 부팅 때 켜지 않을 스왑, 없어도 되는 스왑 (noauto, nofail)
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
m=$(cat /proc/sys/kernel/random/uuid); e=$(cat /proc/sys/kernel/random/uuid); f=/var/swap/emergency-$((r % 90 + 10)).swap
x=$(echo 'iSCSI LUN' 'USB 디스크' | cut -d' ' -f$((r / 90 % 2 * 2 + 1))-$((r / 90 % 2 * 2 + 2)))
mo=sw; [ $((r / 180 % 2)) = 1 ] && mo=sw,noauto
echo "UUID=$m $f UUID=$e" > /var/tmp/.lab_p2
A="UUID=$m none swap $mo 0 0"; B="$f none swap sw 0 0"; C="UUID=$e none swap defaults 0 0"
{ echo '# /etc/fstab'; echo "UUID=$(cat /proc/sys/kernel/random/uuid) / xfs defaults 0 0"
  case $((r / 360 % 3)) in 0) printf '%s\n%s\n%s\n' "$A" "$B" "$C";; 1) printf '%s\n%s\n%s\n' "$C" "$A" "$B";; *) printf '%s\n%s\n%s\n' "$B" "$C" "$A";; esac; } > fstab
''' + norm('noauto|nofail') + r''' fstab | sort > /var/tmp/.lab_f2
printf '스왑 정리 계획\n- UUID=%s : 주 스왑(로컬 디스크 파티션). 부팅 때마다 켜져 있어야 한다.\n- %s : 비상용 스왑 파일. 평소에는 꺼 두고, 메모리가 모자랄 때만 사람이 swapon 경로 로 켠다.\n- UUID=%s : %s 위의 스왑. 부팅 때 그 장치가 아직 없거나 떨어져 있으면 건너뛰고 부팅을 이어 가야 한다.\n' "$m" "$f" "$e" "$x" > plan.txt''')

b.nt('부팅 때 켜지 않을 스왑과 없어도 되는 스왑을 fstab 에 적기',
     f'`{D}/plan.txt` 는 이 서버 스왑 세 개의 쓰임새이고, `{D}/fstab` 은 서버의 /etc/fstab 사본입니다. 부팅 때 `swapon -a` 가 계획대로 동작하도록 fstab 의 스왑 줄 옵션을 고치세요.\n\n'
     '- 비상용 스왑 파일: 부팅 때 **켜지지 않아야** 합니다. 그래도 fstab 에는 남겨 두어 필요할 때 `swapon 경로` 만으로 켤 수 있게 합니다.\n'
     '- 외부 장치 위의 스왑: 부팅 때 그 장치가 없어도 **오류 없이 건너뛰게** 합니다. 장치가 있으면 부팅 때 켜져야 합니다.\n'
     '- 주 스왑: 부팅 때 **반드시 켜져야** 하고, 없으면 조용히 넘어가지 않고 부팅에서 바로 드러나야 합니다.\n'
     '- 옵션만 고치고, 줄을 지우거나 다른 값을 바꾸지 마세요.',
     '`swapon -a` 는 fstab 의 스왑 줄을 모두 켜되 옵션에 `noauto` 가 있는 줄은 건너뜁니다. 옵션 `nofail` 은 `swapon -e` 처럼 없는 장치를 조용히 건너뛰게 합니다. '
     '옵션은 넷째 칸에 쉼표로 이어 적습니다(`sw,noauto`). 계획에 맞지 않게 이미 붙어 있는 옵션이 있는지도 보세요.',
     f"cd {D}; cat plan.txt fstab\n"
     "m=$(sed -n 's/^- \\(UUID=[^ ]*\\) : 주 스왑.*/\\1/p' plan.txt); f=$(sed -n 's/^- \\([^ ]*\\) : 비상용.*/\\1/p' plan.txt)\n"
     "e=$(sed -n 's/^- \\(UUID=[^ ]*\\) : .* 위의 스왑.*/\\1/p' plan.txt); echo \"$m $f $e\"\n"
     "awk -v m=\"$m\" -v f=\"$f\" -v e=\"$e\" '!/^#/ && $3 == \"swap\" {sub(/,noauto/, \"\", $4); if ($1 == f) $4 = $4 \",noauto\"; if ($1 == e) $4 = $4 \",nofail\"} {print}' fstab > /tmp/fstab.new && cat /tmp/fstab.new > fstab\n"
     "cat fstab\n\n"
     "# noauto 줄도 fstab 에 남겨 두면 어느 파일이 비상용 스왑인지 기록이 된다. 켤 때는 swapon /var/swap/... 처럼 경로를 준다\n"
     "# nofail 이 없으면 부팅 때 systemd 가 그 장치를 기다리고(기본 90초), 끝내 없으면 그 스왑 유닛이 실패로 남는다. 주 스왑에는 nofail 을 붙이지 않아 문제를 알아채게 한다\n"
     "# 실제 서버에서는 swapon -a 를 다시 돌리고 swapon --show 로 비상용 스왑이 빠졌는지 본다",
     S2,
     [chk('비상용 스왑 파일은 swapon -a 로 켜지지 않는다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read m f e < /var/tmp/.lab_p2 && awk -v k="$f" \'!/^[[:space:]]*#/ && $1 == k && $3 == "swap" {{n++; if (("," $4 ",") ~ /,noauto,/) ok++}} END {{exit !(n == 1 && ok == 1)}}\' fstab'),
      chk('외부 장치 위의 스왑은 없으면 건너뛰고 있으면 켜진다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read m f e < /var/tmp/.lab_p2 && awk -v k="$e" \'!/^[[:space:]]*#/ && $1 == k && $3 == "swap" {{n++; if (("," $4 ",") ~ /,nofail,/ && ("," $4 ",") !~ /,noauto,/) ok++}} END {{exit !(n == 1 && ok == 1)}}\' fstab'),
      chk('주 스왑은 부팅 때 켜지고 없으면 드러난다',
          f'cd {D} && [ -s /var/tmp/.lab_p2 ] && read m f e < /var/tmp/.lab_p2 && awk -v k="$m" \'!/^[[:space:]]*#/ && $1 == k && $3 == "swap" {{n++; if (("," $4 ",") !~ /,noauto,/ && ("," $4 ",") !~ /,nofail,/) ok++}} END {{exit !(n == 1 && ok == 1)}}\' fstab'),
      chk('옵션 말고는 fstab 의 줄과 값이 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_f2 ] && [ "$({norm("noauto|nofail")} fstab | sort)" = "$(cat /var/tmp/.lab_f2)" ]')])

# 3 지금 끌 수 있는 스왑 고르기 (/proc/meminfo, /proc/swaps)
# 시험 입력 만들기: 씨앗 s 로 meminfo·swaps 를 디렉터리 d 에 쓴다. 스왑 하나는 반드시 MemAvailable 보다 적게, 하나는 많이 쓰게 한다
GEN3 = ("awk -v s=\"$1\" -v d=\"$2\" -v e=\"$3\" 'BEGIN {srand(s); t = int(4000000 + rand() * 60000000); av = int(t * (0.05 + rand() * 0.5)); "
        "printf \"MemTotal:       %8d kB\\nMemFree:        %8d kB\\nMemAvailable:   %8d kB\\nBuffers:        %8d kB\\nCached:         %8d kB\\nSwapCached:     %8d kB\\n\", "
        "t, int(av * 0.3), av, int(av * 0.05), int(av * 0.5), int(rand() * 90000) > (d \"/meminfo\"); "
        "n = 2 + int(rand() * 3); lo = 1 + int(rand() * n); hi = lo % n + 1; "
        "printf \"Filename\\t\\t\\t\\tType\\t\\tSize\\t\\tUsed\\t\\tPriority\\n\" > (d \"/swaps\"); "
        "for (i = 1; i <= n; i++) {if (rand() < 0.5) {f = \"/dev/sd\" substr(\"bcdef\", i, 1) int(1 + rand() * 3); y = \"partition\"} else {f = \"/swap/s\" int(rand() * 900 + 100) \".img\"; y = \"file\"} "
        "z = int(av * 3 + rand() * 8000000); if (i == lo) u = int(av * rand() * 0.95); else if (i == hi) u = (e == 1 ? av : int(av * (1.05 + rand()))); "
        "else {k = int(rand() * 3); u = (k == 0 ? 0 : (k == 1 ? int(av * rand() * 0.95) : int(av * (1.05 + rand()))))} "
        "printf \"%-40s%s\\t%d\\t%s%d\\t%s%d\\n\", f, y, z, (z < 10000000 ? \"\\t\" : \"\"), u, (u < 10000000 ? \"\\t\" : \"\"), -2 - i > (d \"/swaps\")}}'")
REF3 = "awk 'NR == FNR {if ($1 == \"MemAvailable:\") m = $2; next} FNR > 1 && NF >= 5 && $4 + 0 < m + 0 {print $1}'"
S3 = prep('''mkdir -p sample && set -- $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') sample && ''' + GEN3 + '''
printf '# sample/meminfo, sample/swaps 는 서버의 /proc/meminfo, /proc/swaps 를 그대로 옮겨 둔 것이다\\n' > sample/README''')

b.nt('지금 swapoff 해도 되는 스왑을 고르는 스크립트',
     f'스왑을 끄면(`swapoff`) 그 스왑에 나가 있던 페이지를 모두 메모리로 다시 읽어 와야 합니다. 메모리 여유가 모자라면 swapoff 가 오래 걸리다 실패하거나 OOM 킬러가 프로세스를 죽입니다.\n\n'
     f'두 파일을 받아 **지금 끄면 안전한 스왑의 이름(Filename)** 을 한 줄에 하나씩 찍는 스크립트 `{D}/can-swapoff.sh` 를 만드세요. '
     '`bash can-swapoff.sh MEMINFO파일 SWAPS파일` 로 실행하며, 첫째 인자는 /proc/meminfo 꼴, 둘째 인자는 /proc/swaps 꼴 파일입니다.\n\n'
     '- 각 스왑을 **하나씩 따로** 따져서, 그 스왑의 Used 가 MemAvailable 보다 **작으면** 안전한 것으로 봅니다(같거나 크면 빼세요).\n'
     '- 이름은 SWAPS 파일에 나온 순서대로 찍고, 안전한 것이 없으면 아무것도 찍지 않습니다. 머리줄은 찍지 않습니다.\n'
     f'- 예시 입력은 `{D}/sample/` 에 있습니다. 채점은 다른 값의 입력으로도 돌려 봅니다.',
     '/proc/swaps 는 첫 줄이 머리줄이고, 그 아래 줄마다 Filename·Type·Size·Used·Priority 가 공백(탭)으로 나뉩니다. Size·Used 는 KiB 단위입니다. '
     '/proc/meminfo 의 `MemAvailable:` 줄 둘째 칸도 kB(KiB) 입니다. awk 로 두 파일을 차례로 읽으면 됩니다(`NR == FNR` 이면 첫 파일). '
     '`swapon --show` 는 /proc/swaps 를 표로 보여 주는 명령이라 칸의 뜻이 같습니다.',
     f"cd {D}; cat sample/meminfo sample/swaps\n"
     "cat > can-swapoff.sh <<'EOF'\n"
     "#!/bin/bash\n"
     "# $1: /proc/meminfo 꼴, $2: /proc/swaps 꼴. 지금 끌 수 있는 스왑 이름을 찍는다\n"
     "awk 'NR == FNR { if ($1 == \"MemAvailable:\") avail = $2; next }\n"
     "     FNR > 1 && NF >= 5 && $4 + 0 < avail + 0 { print $1 }' \"$1\" \"$2\"\n"
     "EOF\n"
     "bash can-swapoff.sh sample/meminfo sample/swaps\n"
     "bash can-swapoff.sh /proc/meminfo /proc/swaps   # 이 실습 환경에는 켜진 스왑이 없어 아무것도 안 나온다\n\n"
     "# MemFree 가 아니라 MemAvailable 을 본다. 페이지 캐시처럼 바로 돌려받을 수 있는 메모리까지 셈한 값이다\n"
     "# 둘 이상을 차례로 끌 때는 앞의 스왑을 끈 만큼 MemAvailable 이 줄어드니 하나씩 끄고 다시 본다\n"
     "# 실제 서버에서는 swapon --show=NAME,USED --bytes 와 free -k 로 같은 판단을 한다",
     S3,
     [chk('예시 입력에서 고른 스왑이 맞다',
          f'cd {D} && [ -s can-swapoff.sh ] && [ -s sample/swaps ] && o=$(timeout 5 bash can-swapoff.sh sample/meminfo sample/swaps 2>/dev/null | sed "s/[[:space:]]*$//") && '
          f'[ "$o" = "$({REF3} sample/meminfo sample/swaps)" ]'),
      chk('다른 입력 세 가지(경계값 포함)에서도 고른 스왑이 맞다',
          f'cd {D} && [ -s can-swapoff.sh ] && d=$(mktemp -d) && for k in 1 2 3; do set -- $(od -An -N4 -tu4 /dev/urandom | tr -d " ") $d $k && {GEN3} && '
          f'o=$(timeout 5 bash can-swapoff.sh $d/meminfo $d/swaps 2>/dev/null | sed "s/[[:space:]]*$//") && [ "$o" = "$({REF3} $d/meminfo $d/swaps)" ] || {{ rm -rf $d; exit 1; }}; done && rm -rf $d')])

# 4 XFS 레이블 바꾸기 (12자 한도)
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
L=$(echo pg-wal-archive:pgwal-arch backup-nightly:bk-nightly metrics-store:metrics-st archive-cold-01:arch-cold01 | cut -d' ' -f$((r % 4 + 1)))
S=$(echo pg-data-main:pgdata mail-spool:mailspool build-cache:bcache logs-2026:logs26 | cut -d' ' -f$((r / 4 % 4 + 1)))
ml=/srv/$(echo ${L%%:*} | cut -d- -f1-2); ms=/srv/$(echo ${S%%:*} | cut -d- -f1)
w=$(mktemp -d); { echo /dev/null; echo 0 0; echo 'd--755 0 0'; for f in a b c; do head -c $(( (r / 16 + ${#f}) % 50 + 10 ))K /dev/urandom > $w/$f; echo "$f.dat ---644 0 0 $w/$f"; done; echo '$'; } > $w/proto
for v in vol1 vol2; do truncate -s 160M $v.img; mkfs.xfs -q -L data -p $w/proto $v.img; done; rm -rf $w
if [ $((r / 64 % 2)) = 0 ]; then lv=vol1; sv=vol2; else lv=vol2; sv=vol1; fi
ul=$(xfs_admin -u $lv.img | sed 's/^UUID = //'); us=$(xfs_admin -u $sv.img | sed 's/^UUID = //')
echo "$lv ${L#*:} $ml $ul" > /var/tmp/.lab_p4; echo "$sv ${S%%:*} $ms $us" >> /var/tmp/.lab_p4
for v in vol1 vol2; do echo "$v $(xfs_admin -u $v.img) $(xfs_db -r -c 'ls /' $v.img | awk '$3 == "regular" {print $(NF-1)}' | sort | tr '\n' ' ')"; done > /var/tmp/.lab_u4
{ echo '# 새 레이블 계획. 디스크는 UUID 로 확인한다'
  printf '%-38s %-14s %-16s %s\n' UUID '마운트 지점' '레이블' '레이블이 한도를 넘을 때 쓸 짧은 이름'
  if [ $((r / 128 % 2)) = 0 ]; then printf '%-38s %-14s %-16s %s\n' $ul $ml ${L%%:*} ${L#*:} $us $ms ${S%%:*} ${S#*:}
  else printf '%-38s %-14s %-16s %s\n' $us $ms ${S%%:*} ${S#*:} $ul $ml ${L%%:*} ${L#*:}; fi; } > plan.txt
printf '# /etc/fstab\nLABEL=data %s xfs defaults,noatime 0 0\nLABEL=data %s xfs defaults 0 0\n' $ml $ms > fstab
cp fstab /var/tmp/.lab_f4''')

b.nt('XFS 레이블을 한도에 맞춰 바꾸고 fstab 맞추기',
     f'`{D}/vol1.img` 와 `{D}/vol2.img` 는 따로 만든 XFS 인데 레이블이 둘 다 `data` 라서, `{D}/fstab` 의 `LABEL=data` 두 줄이 어느 디스크를 가리킬지 알 수 없습니다. '
     f'`{D}/plan.txt` 의 계획대로 레이블을 나누세요.\n\n'
     '- 각 디스크(UUID 로 확인)에 계획의 레이블을 주되, 계획의 레이블이 **XFS 레이블 한도를 넘으면 짧은 이름**을 씁니다.\n'
     '- fstab 의 두 줄이 각자 마운트 지점에 맞는 디스크를 `LABEL=` 로 가리키게 고칩니다. 그 밖의 칸은 그대로 둡니다.\n'
     '- 다시 포맷하지 마세요. **UUID 와 안의 파일**이 그대로여야 합니다.',
     '`xfs_admin -l 이미지` 는 레이블을, `xfs_admin -u 이미지` 는 UUID 를 보여 줍니다. `xfs_admin -L 새레이블 이미지` 는 마운트하지 않은 XFS 의 레이블을 바꿉니다. '
     'XFS 레이블은 12자까지입니다. mkfs.xfs 는 긴 레이블을 거부하지만 xfs_admin 은 어떻게 하는지, 바꾼 뒤 `xfs_admin -l` 로 꼭 확인하세요.',
     f"cd {D}; cat plan.txt fstab\n"
     "for v in vol1 vol2; do echo \"$v $(xfs_admin -u $v.img) $(xfs_admin -l $v.img)\"; done\n"
     "awk 'NR > 2' plan.txt | while read u mp lab short; do\n"
     "  [ ${#lab} -le 12 ] || lab=$short\n"
     "  for v in vol1 vol2; do [ \"$(xfs_admin -u $v.img)\" = \"UUID = $u\" ] && xfs_admin -L \"$lab\" $v.img; done\n"
     "  sed -i \"s|^LABEL=[^ ]* $mp |LABEL=$lab $mp |\" fstab\n"
     "done\n"
     "for v in vol1 vol2; do xfs_admin -l -u $v.img; done; cat fstab\n\n"
     "# xfs_admin -L 은 12자를 넘는 레이블을 경고 한 줄만 찍고 앞 12자로 잘라 쓴다. 그대로 fstab 에 긴 이름을 적으면 부팅 때 장치를 못 찾는다\n"
     "# 같은 레이블이 둘이면 LABEL= 이 어느 디스크를 가리킬지 정해져 있지 않다. 복제·재사용 디스크는 레이블과 UUID 를 함께 확인한다\n"
     "# 마운트한 XFS 의 레이블은 xfs_io -c 'label -s 새이름' /마운트지점 으로도 바꿀 수 있다",
     S4,
     [chk('두 디스크의 레이블이 계획(한도 반영)대로다',
          f'cd {D} && [ -s /var/tmp/.lab_p4 ] && while read v lab mp u; do '
          '[ -n "$lab" ] && [ "$(xfs_admin -l $v.img 2>/dev/null)" = "label = \\"$lab\\"" ] || exit 1; done < /var/tmp/.lab_p4'),
      chk('fstab 의 두 줄이 마운트 지점에 맞는 레이블을 가리킨다',
          f'cd {D} && [ -s /var/tmp/.lab_p4 ] && while read v lab mp u; do l=$(xfs_admin -l $v.img 2>/dev/null | sed "s/^label = \\"\\(.*\\)\\"$/\\1/"); '
          '[ -n "$l" ] && [ "$l" = "$lab" ] && [ "$(awk -v m="$mp" \'!/^[[:space:]]*#/ && $2 == m {print $1}\' fstab)" = "LABEL=$l" ] || exit 1; done < /var/tmp/.lab_p4 && '
          '[ "$(awk \'!/^[[:space:]]*#/ && NF {$1 = ""; print}\' fstab)" = "$(awk \'!/^[[:space:]]*#/ && NF {$1 = ""; print}\' /var/tmp/.lab_f4)" ]'),
      chk('두 디스크의 UUID 와 안의 파일이 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_u4 ] && [ "$(for v in vol1 vol2; do echo "$v $(xfs_admin -u $v.img 2>/dev/null) $(xfs_db -r -c \'ls /\' $v.img 2>/dev/null | awk \'$3 == "regular" {{print $(NF-1)}}\' | sort | tr \'\\n\' \' \')"; done)" = "$(cat /var/tmp/.lab_u4)" ]')])

# 5 쓰던 디스크에 XFS 다시 만들기 (-f)
S5 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
case $((r % 6)) in 0) o="x e b";; 1) o="x b e";; 2) o="e x b";; 3) o="e b x";; 4) o="b x e";; *) o="b e x";; esac
w=$(mktemp -d); { echo /dev/null; echo 0 0; echo 'd--755 0 0'; for f in pkgs index; do head -c $(( (r / 6 + ${#f}) % 80 + 20 ))K /dev/urandom > $w/$f; echo "$f.db ---644 0 0 $w/$f"; done; echo '$'; } > $w/proto
i=1; for t in $o; do truncate -s 128M disk$i.img
  case $t in x) mkfs.xfs -q -L repo$((r % 90 + 10)) -p $w/proto disk$i.img;; e) mkfs.ext4 -q -F -L olddata disk$i.img; echo $i > /var/tmp/.lab_t5;; b) :;; esac
  i=$((i + 1)); done; rm -rf $w
t=$(cat /var/tmp/.lab_t5); u=$(blkid -p -s UUID -o value disk$t.img)
for i in 1 2 3; do echo "$i $(md5sum disk$i.img | cut -d' ' -f1)"; done > /var/tmp/.lab_m5
printf '작업 요청\n- 반납된 디스크(옛 ext4, UUID=%s)는 이제 비워도 된다. 이 디스크에 XFS 를 새로 만들고 레이블은 scratch 로 한다.\n- 다른 디스크는 건드리지 않는다. 쓰는 중인 디스크도 있고, 다른 작업에 쓰려고 비워 둔 새 디스크도 있다.\n' "$u" > ticket.txt''')

b.nt('쓰던 디스크를 골라 XFS 다시 만들기',
     f'`{D}/disk1.img` ~ `disk3.img` 가운데 하나는 반납되어 비워도 되는 옛 ext4 디스크입니다(`{D}/ticket.txt`). '
     '그 디스크에만 **XFS 를 새로 만들고 레이블을 `scratch`** 로 주세요.\n\n'
     '- 디스크는 티켓의 UUID 로 확인합니다. 나머지 두 디스크(쓰는 중인 디스크, 다른 작업용으로 비워 둔 새 디스크)는 **한 바이트도 바꾸지 마세요**.\n'
     '- mkfs.xfs 가 거부하면 그 메시지를 읽고, 그 디스크가 정말 비워도 되는 디스크인지 다시 확인한 뒤 진행합니다.',
     '`blkid -p 이미지` 로 디스크마다 종류·UUID·레이블을 봅니다. mkfs.xfs 는 이미 파일시스템이나 파티션 표가 있어 보이는 장치에는 쓰지 않고 멈춥니다. '
     '덮어써도 된다는 것을 확인했으면 `mkfs.xfs -f` 처럼 `-f` 를 붙여 강제로 덮어씁니다. 레이블은 `-L` 로 줍니다.',
     f"cd {D}; cat ticket.txt\n"
     "for i in 1 2 3; do echo \"disk$i: $(blkid -p disk$i.img)\"; done\n"
     "u=$(sed -n 's/.*UUID=\\([0-9a-f-]*\\).*/\\1/p' ticket.txt)\n"
     "for i in 1 2 3; do [ \"$(blkid -p -s UUID -o value disk$i.img)\" = \"$u\" ] && t=disk$i.img; done; echo \"대상: $t\"\n"
     "mkfs.xfs -L scratch $t; echo rc=$?     # 옛 ext4 가 있어 -f 없이는 멈춘다\n"
     "mkfs.xfs -f -L scratch $t\n"
     "for i in 1 2 3; do echo \"disk$i: $(blkid -p disk$i.img)\"; done\n\n"
     "# -f 는 '이 장치를 덮어써도 된다' 는 확인이다. 습관처럼 붙이면 쓰는 중인 디스크를 지우는 사고가 난다. 늘 UUID·레이블로 대상을 먼저 확인한다\n"
     "# 아무 서명이 없는 새 디스크에는 -f 없이도 만들어진다. 그래서 비워 둔 새 디스크를 잘못 고르면 경고 없이 바로 포맷된다",
     S5,
     [chk('티켓의 디스크가 레이블 scratch 인 XFS 다',
          f'cd {D} && [ -s /var/tmp/.lab_t5 ] && t=$(cat /var/tmp/.lab_t5) && [ "$(blkid -p -s TYPE -o value disk$t.img 2>/dev/null)" = xfs ] && '
          f'[ "$(blkid -p -s LABEL -o value disk$t.img 2>/dev/null)" = scratch ] && xfs_repair -n disk$t.img >/dev/null 2>&1'),
      chk('다른 두 디스크는 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_m5 ] && t=$(cat /var/tmp/.lab_t5) && while read i m; do [ $i = $t ] || [ "$(md5sum disk$i.img 2>/dev/null | cut -d" " -f1)" = "$m" ] || exit 1; done < /var/tmp/.lab_m5')])

b.choice('파티션 표가 있는 통째 디스크에 mkswap',
         '파티션을 나눠 쓰던 디스크 `/dev/sdc` 를 통째로 스왑으로 쓰려고 `mkswap /dev/sdc` 를 실행했더니 '
         '"don\'t erase bootbits sectors (dos partition table detected). Use -f to force." 경고가 나왔습니다. 이 상태로 디스크에는 무엇이 남을까요?',
         'mkswap 이 디스크 첫 블록을 어떻게 다루는지 떠올려 보세요.',
         ['스왑 영역은 만들어지고 첫 섹터의 옛 파티션 표도 그대로 남는다',
          '파티션 표가 있어서 스왑을 만들지 않고 아무것도 바꾸지 않는다',
          '옛 파티션 표와 파티션 안의 데이터가 모두 함께 지워진다',
          '스왑 영역이 디스크 전체가 아니라 첫 파티션 안에만 만들어진다'], 0,
         'mkswap 은 디스크 레이블이 있는 장치의 첫 블록은 지우지 않습니다(-f 를 주면 지웁니다). 그래서 스왑 서명과 옛 파티션 표가 함께 남아 '
         'wipefs 에 swap 과 dos 가 같이 보이고, 파티션 도구는 아직 옛 파티션을 보여 줍니다. 누군가 그 옛 파티션에 mkfs 를 하면 스왑 한가운데를 덮게 되니, '
         '통째로 쓸 디스크는 먼저 wipefs 로 파티션 표를 지우거나 -f 로 만듭니다.')

b.fill('마운트하지 않은 XFS 의 레이블 바꾸기',
       '마운트하지 않은 XFS `/dev/sdb1` 의 레이블을 `archive` 로 바꾸려 합니다. 빈칸을 채우세요.',
       '소문자 옵션은 지금 값을 보여 주기만 합니다.',
       'xfs_admin {0} archive /dev/sdb1',
       ['-L', '-l', '-U', '-u'], [0],
       '`xfs_admin -L 레이블` 이 레이블을 바꿉니다. `-l` 은 지금 레이블을, `-u` 는 지금 UUID 를 보여 주고, `-U` 는 UUID 를 바꿉니다. '
       'XFS 레이블은 12자까지라 더 긴 값은 잘려 들어가니 바꾼 뒤 `-l` 로 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st

# ROTA 가 0 인 디스크가 SSD 다. 그 디스크에 있는 스왑의 UUID 를 본다
cat lsblk.txt blkid.txt fstab

# 편집기로 fstab 을 열어 스왑 줄의 옵션만 고친다. SSD 스왑은 pri=100, HDD 스왑 둘은 pri=10. 고친 모습은 이렇다
cat > fstab <<'EOF'
# /etc/fstab
UUID=72dcbc0a-5eef-4ae8-915b-2ca53697a5c1 / xfs defaults 0 0
UUID=83d5ff6c-fd2a-45c0-a201-19c1b703992a /boot xfs defaults 0 0
UUID=dcbe6c26-ebbb-4ece-a5a4-46d47a07afab none swap sw,pri=100 0 0
UUID=c1e8d46e-5e23-42ab-a1b5-4a7762902f06 none swap defaults,pri=10 0 0
UUID=a199a847-0502-4f65-819e-9daf1765965b none swap defaults,pri=10 0 0
EOF

# 우선순위가 같은 스왑은 커널이 돌아가며(라운드 로빈) 쓴다. 디스크 두 개에 나눠 쓰면 HDD 쓰기가 한쪽에 몰리지 않는다
# 우선순위를 주지 않으면 커널이 켠 순서대로 -2, -3 처럼 음수 값을 매겨 먼저 켠 것부터 쓴다
# 실제 서버에서는 swapoff -a && swapon -a 로 다시 켜고 swapon --show 의 PRIO 칸으로 확인한다''',
    2: EX + '''cd /srv/st
cat plan.txt fstab

# 편집기로 fstab 을 열어 옵션만 고친다. 비상용 파일에는 noauto, USB 스왑에는 nofail 을 붙인다
# 주 스왑에 noauto 가 붙어 있으면 뗀다. 고친 모습은 이렇다
cat > fstab <<'EOF'
# /etc/fstab
UUID=bcf6a2dd-c549-4143-87c5-b3306c24a6f1 / xfs defaults 0 0
/var/swap/emergency-41.swap none swap sw,noauto 0 0
UUID=5cfa66fc-259f-4c2f-b537-cca8d4405285 none swap defaults,nofail 0 0
UUID=bf65e4ca-31c2-4ca2-83da-98687ec2aba8 none swap sw 0 0
EOF

# noauto 줄도 fstab 에 남겨 두면 어느 파일이 비상용 스왑인지 기록이 된다. 켤 때는 swapon /var/swap/... 처럼 경로를 준다
# nofail 이 없으면 부팅 때 systemd 가 그 장치를 기다리고(기본 90초), 끝내 없으면 그 스왑 유닛이 실패로 남는다. 주 스왑에는 nofail 을 붙이지 않아 문제를 알아채게 한다
# 실제 서버에서는 swapon -a 를 다시 돌리고 swapon --show 로 비상용 스왑이 빠졌는지 본다''',
    3: '''cd /srv/st
cat sample/meminfo sample/swaps

# 첫째 파일에서 MemAvailable 값을 꺼내고, 둘째 파일에서 Used(넷째 칸)가 그보다 작은 줄의 이름을 찍는다
cat > can-swapoff.sh <<'EOF'
#!/bin/bash
avail=$(awk '/^MemAvailable:/ {print $2}' "$1")
awk -v avail="$avail" 'NR > 1 && $4 < avail {print $1}' "$2"
EOF

bash can-swapoff.sh sample/meminfo sample/swaps

# MemFree 가 아니라 MemAvailable 을 본다. 페이지 캐시처럼 바로 돌려받을 수 있는 메모리까지 셈한 값이다
# 둘 이상을 차례로 끌 때는 앞의 스왑을 끈 만큼 MemAvailable 이 줄어드니 하나씩 끄고 다시 본다
# 실제 서버에서는 swapon --show=NAME,USED --bytes 와 free -k 로 같은 판단을 한다''',
    4: EX + '''cd /srv/st
cat plan.txt fstab

# 이미지마다 UUID 를 보고 계획의 어느 줄인지 찾는다
xfs_admin -u vol1.img
xfs_admin -u vol2.img

# 레이블이 12자를 넘으면 짧은 이름을 준다
xfs_admin -L pgwal-arch vol1.img
xfs_admin -L build-cache vol2.img

# 편집기로 fstab 을 열어 LABEL= 뒤만 고친다. 고친 모습은 이렇다
cat > fstab <<'EOF'
# /etc/fstab
LABEL=pgwal-arch /srv/pg-wal xfs defaults,noatime 0 0
LABEL=build-cache /srv/build xfs defaults 0 0
EOF

# xfs_admin -L 은 12자를 넘는 레이블을 경고 한 줄만 찍고 앞 12자로 잘라 쓴다. 그대로 fstab 에 긴 이름을 적으면 부팅 때 장치를 못 찾는다
# 같은 레이블이 둘이면 LABEL= 이 어느 디스크를 가리킬지 정해져 있지 않다. 복제·재사용 디스크는 레이블과 UUID 를 함께 확인한다
# 마운트한 XFS 의 레이블은 xfs_io -c 'label -s 새이름' /마운트지점 으로도 바꿀 수 있다''',
    5: EX + '''cd /srv/st
cat ticket.txt

# 티켓의 UUID 를 가진 이미지를 찾는다
blkid -p disk1.img disk2.img disk3.img

# 옛 ext4 가 있어 -f 없이는 멈춘다. UUID 가 맞는지 다시 보고 -f 를 붙인다
mkfs.xfs -f -L scratch disk1.img
blkid -p disk1.img disk2.img disk3.img

# -f 는 '이 장치를 덮어써도 된다' 는 확인이다. 습관처럼 붙이면 쓰는 중인 디스크를 지우는 사고가 난다. 늘 UUID·레이블로 대상을 먼저 확인한다
# 아무 서명이 없는 새 디스크에는 -f 없이도 만들어진다. 그래서 비워 둔 새 디스크를 잘못 고르면 경고 없이 바로 포맷된다''',
})

if __name__ == '__main__':
    preview(b)
