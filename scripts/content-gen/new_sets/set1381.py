import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1381: 스토리지 단원 71(스왑·XFS·파티션 도구) 쉬운 실습 14 — 1380 바로 뒤(퀴즈 458 fdisk 크기 표기와 시그니처 다음)에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   "퀴즈로 배웠으면 실습을 해주는 구조"(2026-12-02). 퀴즈 457(섹터 0 의 파티션 표, -x 자세히 보기)과 458(+/− 크기, K·M·G 와 KB·MB, +섹터 수는 시작+크기로
#   엄격히 계산, -B 첫 섹터 보호)에서 배우고 아직 손으로 하지 않은 fdisk 쓰임을 다룬다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 261개 + new_sets·migrations·02 스냅숏 grep):
#   'protect-boot'·'fdisk -B' — 퀴즈 458 뿐(실습 0). 1141 은 GPT 항목 표를 옮겨 8KiB 자리의 부트로더를 피하는 것이고, 이번 것은 MBR 앞 440바이트 부트 코드를 지킨다.
#   '-NG'(끝에서 거꾸로 재기)·디스크 끝 여유 남기기 — 0건(1258 은 가운데 빈 틈, 1271·1282 는 디스크 크기 바꾸기). '+섹터 수' 가 N+1 이 되는 것 — 0건.
#   '+[0-9]*GB'·10^N 단위 — 스토리지 실습 0건(퀴즈 458 뿐). 'Allocated partition entries'·'table-length' — 0건(1133 은 백업 GPT 로 고치기,
#   1037·1107 은 sfdisk -d 덤프로 되살리기. 이번 것은 fdisk -x 로 자리를 읽어 날 섹터를 백업한다).
#   같은 회차 형제 세트(1372·1376·1379·1380)와도 대조했다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2). 이미지 파일에 fdisk 를 그대로 쓴다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(etude-linux, 2026-12-22): fdisk 에서 o(새 dos 표)·g(새 GPT)를 하면 첫 섹터 앞 440바이트가 0 이 되고, fdisk -B 로 열면 그대로 남는다.
#   sfdisk 로 새 표를 써도 440바이트는 남는다. GPT 에서 마지막 섹터를 -1G 로 주면 파티션 끝 다음 섹터 = 디스크 섹터 수 − 1GiB(4·6GiB 에서 확인).
#   마지막 섹터를 +1000000 으로 주면 size=1000001 이 된다(+섹터 수는 시작+N 을 끝으로 잡는다). +4GB 는 4,000,000,000 바이트를 1MiB 로 맞춰 7813120 섹터,
#   +4G 는 8388608 섹터. sfdisk 의 'table-length: 248' 머리줄로 만든 GPT 는 fdisk -x 에 "Allocated partition entries: 248", "Last LBA: 디스크끝 − 63" 으로 보인다.

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && umask 022 && " + body

def parts(img):
    # sfdisk -d 의 파티션 줄을 "번호 시작 크기 종류" 로
    return f"sfdisk -d {img} 2>/dev/null | sed -n 's/^.*img\\([0-9]*\\) : start= *\\([0-9]*\\), size= *\\([0-9]*\\), type=\\([0-9A-Fa-f-]*\\).*/\\1 \\2 \\3 \\4/p'"

b = SetBuilder(1381, '섹터까지 맞춰 파티션 나누기: 부트 코드를 지키며 새 파티션 표, 디스크 끝에 여유 남기기, 정확한 섹터 수의 파티션, GB 와 GiB, GPT 가 놓인 자리 백업',
               'fdisk 퀴즈에서 본 크기 표기와 옵션을 이미지 파일에 직접 써 봅니다. MBR 의 부트 코드를 지키며 파티션 표를 새로 만들고, 디스크 끝에서 거꾸로 재어 여유를 남기고, '
               '+섹터 수가 어떻게 계산되는지 확인하며 정확한 크기의 파티션을 만들고, 10^N 단위 때문에 작게 만든 파티션을 고치고, fdisk -x 로 GPT 가 놓인 자리를 읽어 백업합니다.',
               'linux', '스토리지', 71, 0, '📐',
               [{"title": "fdisk(8): -B, size notation, -x", "url": "https://man7.org/linux/man-pages/man8/fdisk.8.html"},
                {"title": "sfdisk(8): --dump", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}], 1381)
b.use_case = '부트 디스크의 파티션 표를 새로 짜고, SSD 끝에 여유를 남기고, 펌웨어처럼 크기가 정해진 파티션을 만들고, GPT 를 날 섹터로 백업할 수 있어요.'

# 1 부트 코드를 지키며 새 파티션 표
S1 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
p=$(echo 256 512 768 1024 | cut -d' ' -f$((r % 4 + 1))); truncate -s 2G disk.img
head -c 440 /dev/urandom > /tmp/.bc; printf 'GRUB \000Geom\000Hard Disk\000Read\000 Error\r\n\000' | dd of=/tmp/.bc bs=1 seek=370 conv=notrunc status=none
printf 'label: dos\nsize=300MiB, type=83\nsize=600MiB, type=82\ntype=83\n' | sfdisk -q disk.img
dd if=/tmp/.bc of=disk.img conv=notrunc status=none; rm -f /tmp/.bc
head -c 440 disk.img | md5sum | cut -d' ' -f1 > /var/tmp/.lab_b1; echo $p > /var/tmp/.lab_p1
printf '이 디스크의 첫 섹터에는 BIOS 부트로더 코드(앞 440바이트)가 있다. 이 서버에서는 부트로더를 다시 설치할 수 없다.\n새 파티션 계획(MBR, 기존 파티션은 모두 버린다)\n  1번: 첫 1MiB 경계에서 시작, %sMiB, 종류 83(Linux)\n  2번: 1번 바로 뒤부터 디스크 끝까지, 종류 8e(Linux LVM)\n' $p > plan.txt''')

b.nt('부트 코드를 지키며 파티션 표를 새로 만들기',
     f'`{D}/disk.img` 는 BIOS 로 부팅하는 서버의 디스크입니다. 첫 섹터 앞 440바이트에 부트로더 코드가 있고, 이 서버에서는 부트로더를 다시 설치할 수 없습니다. '
     f'`{D}/plan.txt` 의 계획대로 파티션을 새로 짜세요.\n\n'
     '- 결과는 MBR(dos) 파티션 표에 계획의 두 파티션만 있어야 합니다(시작·크기·종류).\n'
     '- 첫 섹터 앞 **440바이트(부트 코드)는 한 바이트도 바뀌면 안 됩니다**.',
     'fdisk 에서 `o` 로 새 dos 파티션 표를 만들면 첫 섹터의 앞부분도 지웁니다. `fdisk -B 디스크` 로 열면 새 표를 만들 때 첫 섹터의 시작을 지우지 않습니다. '
     '바꾸기 전후로 `head -c 440 disk.img | md5sum` 을 비교해 보세요. 크기는 `+512M` 처럼 주고, 종류는 `t` 로 바꿉니다.',
     f"cd {D}; cat plan.txt; sfdisk -d disk.img; head -c 440 disk.img | md5sum\n"
     "p=$(sed -n 's/.*1번:.*, \\([0-9]*\\)MiB,.*/\\1/p' plan.txt)\n"
     "printf 'o\\nn\\np\\n1\\n\\n+%sM\\nn\\np\\n2\\n\\n\\nt\\n2\\n8e\\nw\\n' $p | fdisk -B disk.img\n"
     "sfdisk -d disk.img; head -c 440 disk.img | md5sum\n\n"
     "# -B 없이 o 를 하면 440바이트가 0 이 되어, 재부팅 때 BIOS 가 이 디스크에서 아무것도 실행하지 못한다\n"
     "# sfdisk 로 새 표를 써도 부트 코드는 남는다. 디스크 식별자(440~443바이트)는 새로 정해지니 PARTUUID 를 쓰는 fstab 이 있으면 확인한다",
     S1,
     [chk('첫 섹터 앞 440바이트가 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_b1 ] && [ "$(head -c 440 disk.img | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_b1)" ]'),
      chk('dos 표에 계획의 두 파티션만 있다',
          f'cd {D} && [ -s /var/tmp/.lab_p1 ] && p=$(cat /var/tmp/.lab_p1) && n=$(($(stat -c %s disk.img) / 512)) && sfdisk -d disk.img 2>/dev/null | grep -q "^label: dos" && '
          f'[ "$({parts("disk.img")})" = "$(printf "1 2048 %s 83\\n2 %s %s 8e" $((p * 2048)) $((2048 + p * 2048)) $((n - 2048 - p * 2048)))" ]')])

# 2 디스크 끝에 여유 남기기
S2 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
g=$(echo 4 6 8 | cut -d' ' -f$((r % 3 + 1))); k=$((1 + r / 3 % 2)); truncate -s ${g}G ssd.img
echo "$g $k" > /var/tmp/.lab_k2
printf '새 SSD(ssd.img, %sGiB)를 데이터용으로 나눈다.\n- GPT, Linux 파티션 하나. 시작은 fdisk 기본값(첫 1MiB 경계).\n- 쓰기 성능을 위해 디스크 끝 %sGiB 는 어떤 파티션에도 넣지 않고 비워 둔다(오버 프로비저닝). 그보다 많이 비워도 안 된다.\n' $g $k > plan.txt''')

b.nt('디스크 끝에서 거꾸로 재어 여유 공간 남기기',
     f'새 SSD `{D}/ssd.img` 를 `{D}/plan.txt` 대로 나누세요. 파티션은 하나이고, **디스크 끝의 정해진 크기만큼을 정확히** 비워 둡니다.\n\n'
     '- GPT, Linux filesystem 종류의 파티션 하나, 시작은 첫 1MiB 경계(섹터 2048)입니다.\n'
     '- 파티션 끝 바로 다음 섹터부터 디스크 끝까지가 계획의 크기(GiB)와 **정확히 같아야** 합니다.',
     'fdisk 의 마지막 섹터 입력에서 `+크기` 는 시작 섹터부터 재고, `-크기` 는 디스크 끝 쪽에서 거꾸로 잽니다. '
     '만든 뒤에는 `sfdisk -d` 의 start·size 로 **디스크 섹터 수 − (start + size)** 가 계획한 크기(GiB × 2097152 섹터)와 같은지 꼭 확인하세요.',
     f"cd {D}; cat plan.txt\n"
     "k=$(sed -n 's/.*디스크 끝 \\([0-9]*\\)GiB.*/\\1/p' plan.txt)\n"
     "printf 'g\\nn\\n1\\n\\n-%sG\\nw\\n' $k | fdisk ssd.img\n"
     "sfdisk -d ssd.img\n"
     "set -- $(sfdisk -d ssd.img | sed -n 's/^ssd.img1 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p')\n"
     "echo \"비운 섹터: $(( $(stat -c %s ssd.img) / 512 - $1 - $2 )) = $((k * 2097152)) 이어야 한다\"\n\n"
     "# 비워 둔 자리를 한 번도 쓰지 않았거나 blkdiscard 로 비웠다면 SSD 컨트롤러가 여유 블록으로 쓴다\n"
     "# 늘릴 일이 생기면 나중에 파티션 끝을 늘려 쓸 수도 있다(1107·1141)",
     S2,
     [chk('GPT 에 Linux 파티션 하나가 섹터 2048 에서 시작한다',
          f'cd {D} && sfdisk -d ssd.img 2>/dev/null | grep -q "^label: gpt" && x=$({parts("ssd.img")}) && [ "$(echo "$x" | wc -l)" = 1 ] && '
          'echo "$x" | grep -q "^1 2048 [0-9]* 0FC63DAF-8483-4772-8E79-3D69D8477DE4$"'),
      chk('디스크 끝에 계획한 크기가 정확히 비어 있다',
          f'cd {D} && [ -s /var/tmp/.lab_k2 ] && read g k < /var/tmp/.lab_k2 && [ "$(stat -c %s ssd.img)" = $((g * 1073741824)) ] && '
          f'set -- $({parts("ssd.img")}) && [ $(($2 + $3)) = $((g * 2097152 - k * 2097152)) ]')])

# 3 정확한 섹터 수의 파티션
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
n=$((20001 + r % 30000)); truncate -s 512M disk.img; head -c $((n * 512)) /dev/urandom > fw.bin
md5sum fw.bin | cut -d' ' -f1 > /var/tmp/.lab_f3; echo $n > /var/tmp/.lab_n3
printf '장비 제조사 지침\n- 1번 파티션: 섹터 2048 에서 시작, fw.bin 과 정확히 같은 크기(섹터 수), 종류 da(Non-FS data). 크기가 1섹터라도 다르면 펌웨어가 이미지를 거부한다.\n- fw.bin 을 1번 파티션에 그대로 쓴다.\n- 2번 파티션: 1번 뒤 첫 1MiB 경계에서 시작해 디스크 끝까지, 종류 83.\n- MBR(dos) 파티션 표.\n' > vendor.txt''')

b.nt('펌웨어 이미지와 정확히 같은 섹터 수의 파티션 만들기',
     f'`{D}/vendor.txt` 의 지침대로 `{D}/disk.img` 를 나누고 `{D}/fw.bin` 을 1번 파티션에 쓰세요. 1번 파티션의 크기는 fw.bin 과 **섹터 하나까지 정확히** 같아야 합니다.\n\n'
     '- 1번: 섹터 2048 에서 시작, fw.bin 크기(섹터 수), 종류 `da`. 안에 fw.bin 의 내용이 그대로 있어야 합니다.\n'
     '- 2번: 1번 뒤 첫 1MiB(2048섹터) 경계에서 시작해 디스크 끝까지, 종류 `83`.',
     'fw.bin 의 섹터 수는 바이트 크기 ÷ 512 입니다. fdisk 의 마지막 섹터 입력에 `+섹터수` 를 주면 장치 정렬 없이 그대로 계산하는데, 끝 섹터를 어떻게 잡는지는 '
     '만든 뒤 `sfdisk -d` 의 size 로 꼭 확인하세요. 끝 섹터 번호를 직접 넣어도 됩니다. 파티션에 쓰는 것은 `dd ... seek=시작섹터 conv=notrunc` 입니다.',
     f"cd {D}; cat vendor.txt; n=$(( $(stat -c %s fw.bin) / 512 )); echo \"fw.bin: $n 섹터\"\n"
     "printf 'o\\nn\\np\\n1\\n2048\\n+%s\\nn\\np\\n2\\n\\n\\nt\\n1\\nda\\nw\\n' $((n - 1)) | fdisk disk.img   # +N 은 N+1 섹터가 된다\n"
     "sfdisk -d disk.img\n"
     "dd if=fw.bin of=disk.img bs=512 seek=2048 conv=notrunc\n"
     "dd if=disk.img bs=512 skip=2048 count=$n status=none | md5sum; md5sum fw.bin\n\n"
     "# +100M 같은 크기 표기는 장치 정렬에 맞춰 끝을 잡지만, +섹터 수는 '시작 + 그 수' 를 끝 섹터로 잡아 크기가 하나 더 커진다\n"
     "# sfdisk 스크립트라면 start=2048, size=N 으로 정확히 줄 수 있다",
     S3,
     [chk('1번 파티션이 섹터 2048 에서 fw.bin 과 같은 크기, 종류 da 다',
          f'cd {D} && [ -s /var/tmp/.lab_n3 ] && n=$(cat /var/tmp/.lab_n3) && sfdisk -d disk.img 2>/dev/null | grep -q "^label: dos" && '
          f'[ "$({parts("disk.img")} | grep "^1 ")" = "1 2048 $n da" ]'),
      chk('1번 파티션 안에 fw.bin 이 그대로 있다',
          f'cd {D} && [ -s /var/tmp/.lab_f3 ] && n=$(cat /var/tmp/.lab_n3) && [ "$(dd if=disk.img bs=512 skip=2048 count=$n status=none | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_f3)" ]'),
      chk('2번 파티션이 다음 1MiB 경계에서 디스크 끝까지, 종류 83 이다',
          f'cd {D} && [ -s /var/tmp/.lab_n3 ] && n=$(cat /var/tmp/.lab_n3) && t=$(($(stat -c %s disk.img) / 512)) && s=$(( (2048 + n + 2047) / 2048 * 2048 )) && '
          f'[ "$({parts("disk.img")} | grep -c .)" = 2 ] && [ "$({parts("disk.img")} | grep "^2 ")" = "2 $s $((t - s)) 83" ]')])

# 4 GB 와 GiB
S4 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
g=$((3 + r % 3)); id=$(od -An -N4 -tx4 /dev/urandom | tr -d ' '); truncate -s $((g + 2))G disk.img
printf 'label: dos\nlabel-id: 0x%s\nsize=512MiB, type=83\n' $id | sfdisk -q disk.img
printf 'n\np\n2\n\n+%sGB\nw\n' $g | fdisk disk.img >/dev/null 2>&1
truncate -s ${g}G rootfs.img; mkfs.ext4 -q -F -L rootfs rootfs.img
sfdisk -d disk.img | grep -e '^label-id' -e '^disk.img1 ' > /var/tmp/.lab_d4
sfdisk -d disk.img | sed -n 's/^disk.img2 : start= *\([0-9]*\),.*/\1/p' > /var/tmp/.lab_s4
printf '# /etc/fstab (대상 서버)\nPARTUUID=%s-01 /boot ext4 defaults 0 2\nPARTUUID=%s-02 / ext4 defaults 0 1\n' $id $id > fstab
printf '작업 지시서(동료가 따라 한 것)\n1. fdisk disk.img → n, p, 2, (기본 시작), +%sGB → w\n2. dd if=rootfs.img of=(2번 파티션)\n\n결과: 2단계에서 "No space left on device" 로 끝까지 쓰지 못했다.\n' $g > runbook.txt''')

b.nt('GB 로 만들어 작아진 파티션을 이미지 크기에 맞게 다시 만들기',
     f'동료가 `{D}/runbook.txt` 대로 2번 파티션을 만들고 `{D}/rootfs.img` 를 쓰려 했는데 공간이 모자랐습니다. '
     '2번 파티션을 rootfs.img 가 꼭 맞게 들어가도록 다시 만드세요.\n\n'
     '- 2번 파티션의 **시작 섹터는 그대로**, 크기는 rootfs.img 와 **정확히 같게**, 종류는 83 입니다.\n'
     f'- `{D}/fstab` 이 `PARTUUID=` 로 두 파티션을 가리키니, **디스크 식별자와 1번 파티션은 그대로** 둡니다.\n'
     '- rootfs.img 를 파티션에 쓰는 것까지는 하지 않아도 됩니다.',
     'fdisk 의 크기 표기에서 `K`·`M`·`G` 는 1024 단위(KiB·MiB·GiB)이고, `KB`·`MB`·`GB` 는 1000 단위입니다. '
     '`ls -l` 이나 `stat -c %s` 로 rootfs.img 의 바이트 수를 보고, 2번 파티션을 지운 뒤(`d`) 같은 시작으로 다시 만드세요(`n`). 파티션을 지우고 다시 만들어도 안의 데이터는 그대로입니다.',
     f"cd {D}; cat runbook.txt fstab; sfdisk -d disk.img; ls -l rootfs.img\n"
     "echo \"2번 크기: $(( $(sfdisk -d disk.img | sed -n 's/^disk.img2 .*size= *\\([0-9]*\\),.*/\\1/p') * 512 )) 바이트, 이미지: $(stat -c %s rootfs.img) 바이트\"\n"
     "g=$(( $(stat -c %s rootfs.img) / 1073741824 ))\n"
     "printf 'd\\n2\\nn\\np\\n2\\n\\n+%sG\\nw\\n' $g | fdisk disk.img\n"
     "sfdisk -d disk.img\n\n"
     "# +4GB 는 4,000,000,000 바이트라 4GiB(4,294,967,296 바이트)보다 약 7% 작다. fdisk 문서는 10^N 접미사를 하위 호환용으로만 받는다고 한다\n"
     "# dos 표의 PARTUUID 는 디스크식별자-파티션번호 라서 같은 번호로 다시 만들면 fstab 을 고칠 필요가 없다. GPT 라면 파티션마다 UUID 가 새로 생긴다",
     S4,
     [chk('2번 파티션이 같은 자리에서 시작해 rootfs.img 와 크기가 같고 종류가 83 이다',
          f'cd {D} && [ -s /var/tmp/.lab_s4 ] && s=$(cat /var/tmp/.lab_s4) && [ "$({parts("disk.img")} | grep "^2 ")" = "2 $s $(($(stat -c %s rootfs.img) / 512)) 83" ]'),
      chk('디스크 식별자와 1번 파티션이 그대로이고 파티션은 둘이다',
          f'cd {D} && [ -s /var/tmp/.lab_d4 ] && [ "$(sfdisk -d disk.img 2>/dev/null | grep -e "^label-id" -e "^disk.img1 ")" = "$(cat /var/tmp/.lab_d4)" ] && [ "$({parts("disk.img")} | grep -c .)" = 2 ]')])

# 5 GPT 가 놓인 자리 백업
S5 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
t=$(echo 128 160 248 256 | cut -d' ' -f$((r % 4 + 1))); g=$((1 + r / 4 % 2)); truncate -s ${g}G disk.img
printf 'label: gpt\ntable-length: %s\nsize=%sMiB, type=U, name=esp\nsize=%sMiB, type=S, name=swap\ntype=L, name=root\n' $t $((100 + r % 3 * 100)) $((128 + r / 3 % 3 * 64)) | sfdisk -q disk.img
e=$((t * 128 / 512)); n=$((g * 2097152))
echo "$((2 + e)) $((e + 1))" > /var/tmp/.lab_g5
head -c $(( (2 + e) * 512 )) disk.img | md5sum | cut -d' ' -f1 > /var/tmp/.lab_h5
tail -c $(( (e + 1) * 512 )) disk.img | md5sum | cut -d' ' -f1 > /var/tmp/.lab_t5
printf '파티션을 다시 짜기 전에 GPT 를 바이트 그대로 되돌릴 수 있게 남겨 둔다.\n- gpt-head.bin: 디스크 맨 앞(섹터 0, 보호 MBR)부터 주 GPT 파티션 항목 표의 끝까지\n- gpt-tail.bin: 백업 파티션 항목 표의 시작부터 디스크 마지막 섹터(백업 GPT 헤더)까지\n- 둘 다 그 범위만, 더 넣지도 빼지도 않는다.\n' > plan.txt''')

b.nt('fdisk -x 로 GPT 가 놓인 자리를 읽어 날 섹터로 백업하기',
     f'`{D}/disk.img` 의 파티션을 다시 짜기 전에, GPT 를 바이트 그대로 되돌릴 수 있도록 **GPT 가 기록된 섹터만** 파일로 떠 두려 합니다(`{D}/plan.txt`).\n\n'
     f'- `{D}/gpt-head.bin`: 섹터 0(보호 MBR)부터 **주 파티션 항목 표의 마지막 섹터까지**\n'
     f'- `{D}/gpt-tail.bin`: **백업 파티션 항목 표의 첫 섹터부터** 디스크 마지막 섹터(백업 GPT 헤더)까지\n'
     '- 이 디스크의 파티션 항목 수는 흔한 128 개가 아닐 수 있습니다. 짐작하지 말고 읽어서 정하세요. disk.img 는 바꾸지 않습니다.',
     '`fdisk -x 디스크` 는 GPT 의 자리 정보를 보여 줍니다. `Partition entries LBA`(주 항목 표가 시작하는 섹터), `Allocated partition entries`(항목 수, 항목 하나는 128바이트), '
     '`Alternative LBA`(백업 헤더 섹터) 를 읽으세요. 항목 표의 섹터 수는 항목 수 × 128 ÷ 512 이고, 백업 항목 표는 백업 헤더 바로 앞에 있습니다. '
     '`dd if=디스크 of=파일 bs=512 skip=시작섹터 count=섹터수` 로 뜹니다.',
     f"cd {D}; cat plan.txt; fdisk -x disk.img | head -12\n"
     "p=$(fdisk -x disk.img | sed -n 's/^Partition entries LBA: //p'); e=$(fdisk -x disk.img | sed -n 's/^Allocated partition entries: //p')\n"
     "a=$(fdisk -x disk.img | sed -n 's/^Alternative LBA: //p'); s=$((e * 128 / 512)); echo \"항목 표 $s 섹터, 주 표 $p, 백업 헤더 $a\"\n"
     "dd if=disk.img of=gpt-head.bin bs=512 count=$((p + s))\n"
     "dd if=disk.img of=gpt-tail.bin bs=512 skip=$((a - s)) count=$((s + 1))\n"
     "ls -l gpt-head.bin gpt-tail.bin\n\n"
     "# 되돌릴 때: dd if=gpt-head.bin of=disk.img conv=notrunc; dd if=gpt-tail.bin of=disk.img bs=512 seek=$((a - s)) conv=notrunc\n"
     "# 크기가 다른 디스크로 옮길 때는 백업 헤더 자리가 달라지므로 이 백업이 아니라 sfdisk -d 덤프를 쓴다\n"
     "# 보호 MBR 의 부트 코드까지 바이트 그대로 남는다는 점이 sfdisk -d 덤프와 다르다",
     S5,
     [chk('gpt-head.bin 이 섹터 0 부터 주 항목 표 끝까지와 같다',
          f'cd {D} && [ -s /var/tmp/.lab_h5 ] && read h t < /var/tmp/.lab_g5 && [ "$(stat -c %s gpt-head.bin 2>/dev/null)" = $((h * 512)) ] && [ "$(md5sum < gpt-head.bin | cut -d" " -f1)" = "$(cat /var/tmp/.lab_h5)" ]'),
      chk('gpt-tail.bin 이 백업 항목 표 시작부터 마지막 섹터까지와 같다',
          f'cd {D} && [ -s /var/tmp/.lab_t5 ] && read h t < /var/tmp/.lab_g5 && [ "$(stat -c %s gpt-tail.bin 2>/dev/null)" = $((t * 512)) ] && [ "$(md5sum < gpt-tail.bin | cut -d" " -f1)" = "$(cat /var/tmp/.lab_t5)" ]'),
      chk('disk.img 의 GPT 는 그대로다',
          f'cd {D} && [ -s /var/tmp/.lab_g5 ] && read h t < /var/tmp/.lab_g5 && [ "$(head -c $((h * 512)) disk.img | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_h5)" ] && '
          '[ "$(tail -c $((t * 512)) disk.img | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_t5)" ]')])

b.choice('MBR 첫 섹터 안의 자리',
         'MBR 디스크의 첫 섹터(512바이트)를 `dd` 로 떠서 보고 있습니다. 주 파티션 네 칸의 정보가 들어 있는 자리는 어디일까요?',
         '부트 코드 440바이트와 디스크 식별자 뒤를 생각해 보세요.',
         ['446~509 바이트(16바이트 칸 네 개)',
          '0~439 바이트(부트 코드 자리)',
          '510~511 바이트(55 AA 서명 자리)',
          '440~445 바이트(식별자 뒤 여분)'], 0,
         'MBR 첫 섹터는 0~439 바이트 부트 코드, 440~443 디스크 식별자, 444~445 예비, 446~509 주 파티션 칸 네 개(16바이트씩), 510~511 의 55 AA 서명으로 되어 있습니다. '
         'fdisk 가 새 표를 만들 때는 디스크 식별자(440~443)와 파티션 칸·서명(446~511)을 쓰고 기본으로는 첫 섹터 앞부분도 지우는데, -B 를 주면 그 앞부분(부트 코드)을 지우지 않습니다.')

b.fill('정확히 1000 섹터짜리 파티션',
       'fdisk 에서 섹터 2048 에 시작하는 파티션을 **정확히 1000 섹터**로 만들려 합니다. 마지막 섹터 입력에 무엇을 넣어야 할까요?',
       '끝 섹터도 파티션에 들어갑니다. `+N` 이 끝 섹터를 어디로 잡는지 생각해 보세요.',
       'Last sector, +/-sectors or +/-size (2048-...): {0}',
       ['+999', '+1000', '+1001', '1000'], [0],
       '`+N` 은 끝 섹터를 시작+N 으로 잡아 크기가 N+1 섹터가 됩니다. 1000 섹터면 `+999`(끝 섹터 3047)를 넣거나 끝 섹터 번호 `3047` 을 직접 넣습니다. '
       '`1000` 은 끝 섹터 번호로 읽혀 시작보다 앞이라 받아들여지지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st
cat plan.txt
head -c 440 disk.img | md5sum

# sfdisk 는 새 표를 써도 앞 440바이트의 부트 코드를 남긴다. 한 줄이 파티션 하나고, 크기를 비우면 끝까지다
sfdisk disk.img <<'EOF'
label: dos
size=256MiB, type=83
type=8e
EOF

# 앞에서 본 값과 같으면 부트 코드가 그대로다
head -c 440 disk.img | md5sum

# fdisk 로 한다면 fdisk -B disk.img 로 열어 o, n, n, t, w 를 차례로 친다. -B 없이 o 를 하면 440바이트가 0 이 되어, 재부팅 때 BIOS 가 이 디스크에서 아무것도 실행하지 못한다
# 디스크 식별자(440~443바이트)는 새로 정해지니 PARTUUID 를 쓰는 fstab 이 있으면 확인한다''',
    2: EX + '''cd /srv/st
cat plan.txt

# fdisk ssd.img 로 열어 g(새 GPT), n(새 파티션), 엔터, 엔터, -2G(끝에서 2GiB 앞까지), w(저장)를 차례로 친다
# 아래는 같은 글쇠를 한 번에 넣는 방법이다
printf 'g\\nn\\n\\n\\n-2G\\nw\\n' | fdisk ssd.img

# 디스크 섹터 수에서 start + size 를 빼면 비운 섹터 수다. 1GiB 는 2097152 섹터다
sfdisk -d ssd.img

# 비워 둔 자리를 한 번도 쓰지 않았거나 blkdiscard 로 비웠다면 SSD 컨트롤러가 여유 블록으로 쓴다
# 늘릴 일이 생기면 나중에 파티션 끝을 늘려 쓸 수도 있다(1107·1141)''',
    5: EX + '''cd /srv/st
cat plan.txt

# Partition entries LBA, Allocated partition entries, Alternative LBA 를 본다
fdisk -x disk.img

# 항목 하나가 128바이트라 한 섹터에 4개 들어간다. 항목 160개면 160 / 4 = 40 섹터다
# 앞쪽은 항목 표가 시작하는 섹터 2 에 표 크기를 더한 만큼, 뒤쪽은 백업 헤더 앞의 표와 헤더 한 섹터다
dd if=disk.img of=gpt-head.bin bs=512 count=$((2 + 160 / 4))
dd if=disk.img of=gpt-tail.bin bs=512 skip=$((4194303 - 160 / 4)) count=$((160 / 4 + 1))

# 되돌릴 때는 dd if=gpt-head.bin of=disk.img conv=notrunc 처럼 같은 자리에 다시 쓴다. 뒤쪽 파일은 seek 에 위의 skip 값을 준다
# 크기가 다른 디스크로 옮길 때는 백업 헤더 자리가 달라지므로 이 백업이 아니라 sfdisk -d 덤프를 쓴다
# 보호 MBR 의 부트 코드까지 바이트 그대로 남는다는 점이 sfdisk -d 덤프와 다르다''',
})

if __name__ == '__main__':
    preview(b)
