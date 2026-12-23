import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1261: 스토리지 단원 70(파일시스템과 마운트 도구) 실습 4개(퀴즈 없음). 단원 70 은 실습 32.4%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 1020(findmnt --verify), 1021(희소 파일), 1022(ext2 에 저널 붙이기·블록 그룹 수·resize2fs -P·debugfs 꺼내기/넣기),
#   1024(e2fsck 점검·고치기·lost+found), 1005(-N inode·errors=remount-ro·점검 주기·UUID fstab), 1042(debugfs 지운 파일),
#   1045(mke2fs -d·예약 블록·최소 크기·read-only 기능), 578(만들기·레이블·확장과 축소), 1046(e2image 는 이름만, debugfs 로 게스트 정리),
#   1048(XFS 메타덤프), 1122·1126·1133·1141·1148·1258(단원 71 XFS·파티션·스왑), 퀴즈 445(tune2fs 저널 옵션 개념).
# 겹치지 않게: 이미 있는 저널을 지우고 다른 크기로 다시 만들기(1022 는 없는 저널 붙이기), resize2fs -b 로 64bit 변환과 metadata_csum 켜기
#   (오래 점검 안 한 파일시스템이라 e2fsck -f 를 먼저 요구받음), -z 로 남긴 undo 파일을 e2undo 로 거꾸로 되돌리기,
#   e2image 메타데이터 백업 가운데 쓸 수 있는 것을 골라 e2image -I 로 망가진 inode 테이블 되살리기. 네 명령(e2undo·e2image -I·resize2fs -b·tune2fs -J size)은
#   new_sets·migrations·02_content_snapshot 어디에도 없었다(2026-12-15 grep).
# 샌드박스 linux(etude-linux, e2fsprogs 1.46.5). 마운트는 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-c): tune2fs -J size 는 저널이 있으면 "already has a journal" 로 거절. mtime 이 lastcheck 보다 뒤면 resize2fs -b 와 tune2fs -O metadata_csum 이
#   e2fsck -f 를 먼저 요구. e2undo 를 순서 거꾸로 주면 "Lifetime write counter does not match" 로 거절. e2image 일반 백업은 debugfs -i 로 inode 는 읽히지만
#   디렉터리 블록은 담지 않아 ls 는 안 된다(stat <번호> 는 된다).

D = '/srv/e2'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1261, 'ext4 이미지 손연습 2: 저널 크기 바꾸기, 64bit 와 메타데이터 체크섬 켜기, undo 파일로 되돌리기, 메타데이터 백업으로 inode 테이블 되살리기',
               '마운트하지 않은 ext4 이미지로 e2fsprogs 의 덜 쓰는 도구를 다룹니다. 이미 있는 저널의 크기를 바꾸고, 오래된 파일시스템을 다시 만들지 않고 64bit·체크섬으로 올리고, '
               'undo 파일로 지난 작업을 되돌리고, e2image 메타데이터 백업으로 망가진 inode 테이블을 되살립니다.',
               'linux', '스토리지', 70, 0, '🧰',
               [{"title": "tune2fs(8): -J, -O", "url": "https://man7.org/linux/man-pages/man8/tune2fs.8.html"},
                {"title": "resize2fs(8): -b, -z", "url": "https://man7.org/linux/man-pages/man8/resize2fs.8.html"},
                {"title": "e2undo(8)", "url": "https://man7.org/linux/man-pages/man8/e2undo.8.html"},
                {"title": "e2image(8): -I", "url": "https://man7.org/linux/man-pages/man8/e2image.8.html"}], 1261)
b.use_case = '데이터를 둔 채 ext4 의 저널·64bit·체크섬을 바꾸고, 잘못한 작업을 undo 파일로 되돌리고, 메타데이터 백업으로 망가진 파일시스템을 살릴 수 있어요.'

# 1 저널 크기 바꾸기
S1 = prep(r'''r=$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); j=$(echo 8 16 32 | cut -d' ' -f$((r % 3 + 1)))
mkdir -p seed/data && tr -dc a-z0-9 </dev/urandom | head -c 4096 > seed/data/ledger.txt
truncate -s 512M meta.img && mke2fs -q -F -t ext4 -b 4096 -J size=$j -d seed meta.img
printf '메타데이터 쓰기(작은 파일 생성·삭제)가 많아 저널이 자주 가득 찹니다.\n조치: 저널을 지금 크기의 4배로 늘린다. 데이터와 UUID 는 그대로 둔다.\n' > note.txt
echo "$((j * 4))" > /var/tmp/.lab_j1; sha256sum seed/data/ledger.txt | cut -d' ' -f1 > /var/tmp/.lab_sha1
dumpe2fs -h meta.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p' > /var/tmp/.lab_uuid1; rm -rf seed''')

b.nt('이미 있는 저널의 크기 바꾸기',
     f'`{D}/meta.img` 는 작은 파일을 많이 만들고 지우는 서버의 ext4 입니다. 운영 메모(`{D}/note.txt`)대로 **저널을 지금 크기의 4배**로 바꾸세요. '
     '파일시스템을 다시 만들지 말고 **데이터(`/data/ledger.txt`)와 UUID 는 그대로** 둡니다.',
     '`dumpe2fs -h` 의 `Total journal size` 가 지금 저널 크기입니다. `tune2fs -J size=MiB` 는 저널이 이미 있으면 거절하니, '
     '`tune2fs -O ^has_journal` 로 먼저 저널을 없애고 새 크기로 다시 만듭니다. 끝나면 `e2fsck -fn` 으로 확인합니다.',
     f"cd {D}; cat note.txt\n"
     "cur=$(dumpe2fs -h meta.img 2>/dev/null | sed -n 's/^Total journal size: *\\([0-9]*\\)M$/\\1/p'); echo \"지금 ${cur}MiB\"\n"
     "tune2fs -J size=$((cur * 4)) meta.img || true   # 저널이 있어 거절된다\n"
     "tune2fs -O ^has_journal meta.img\n"
     "tune2fs -J size=$((cur * 4)) meta.img\n"
     "dumpe2fs -h meta.img 2>/dev/null | grep -i 'journal size\\|^Filesystem UUID'\ne2fsck -fn meta.img\n\n"
     "# 운영 중이라면 마운트를 풀고 한다. 저널을 없애기 전에 저널에 아직 반영 안 된 내용이 있으면(needs_recovery) 먼저 반영돼야 한다\n"
     "# 저널이 크면 몰아치는 메타데이터 쓰기를 더 오래 받아 둘 수 있지만, 비정상 종료 뒤 되살릴(replay) 양도 커진다",
     S1,
     [chk('저널이 지금 크기의 4배다',
          f'd=$(dumpe2fs -h {D}/meta.img 2>/dev/null) && echo "$d" | grep -q "^Filesystem features:.*has_journal" && '
          f'[ "$(echo "$d" | sed -n "s/^Total journal size: *\\([0-9]*\\)M$/\\1/p")" = "$(cat /var/tmp/.lab_j1)" ]'),
      chk('다시 만들지 않았다(UUID·데이터 그대로, 점검 깨끗)',
          f'i={D}/meta.img; [ "$(dumpe2fs -h $i 2>/dev/null | sed -n "s/^Filesystem UUID: *//p")" = "$(cat /var/tmp/.lab_uuid1)" ] && '
          f'[ "$(debugfs -R "cat /data/ledger.txt" $i 2>/dev/null | sha256sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_sha1)" ] && e2fsck -fn $i >/dev/null 2>&1')])

# 2 64bit·metadata_csum
S2 = prep(r'''mkdir -p seed/srv && head -c 30000 /dev/urandom | base64 > seed/srv/archive.b64
truncate -s 256M arch.img && mke2fs -q -F -t ext4 -O ^metadata_csum,^64bit -d seed arch.img
debugfs -w -R "ssv lastcheck 20240301" arch.img >/dev/null 2>&1; debugfs -w -R "ssv mtime 20251120" arch.img >/dev/null 2>&1; debugfs -w -R "ssv mnt_count 9" arch.img >/dev/null 2>&1
sha256sum seed/srv/archive.b64 | cut -d' ' -f1 > /var/tmp/.lab_sha2
dumpe2fs -h arch.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p' > /var/tmp/.lab_uuid2; rm -rf seed''')

b.nt('다시 만들지 않고 64bit 와 메타데이터 체크섬 켜기',
     f'`{D}/arch.img` 는 몇 해 전에 만든 보관용 ext4 입니다. 이 디스크를 나중에 16TiB 보다 크게 키우고, 메타데이터 손상을 바로 알아채게 하려 합니다. '
     '**다시 만들지 말고(데이터와 UUID 는 그대로)** 이 파일시스템에 **64bit** 와 **metadata_csum** 기능을 켜세요.',
     '`dumpe2fs -h` 의 `Filesystem features` 와 `Group descriptor size` 를 봅니다. 블록 번호가 32비트면 4KiB 블록에서 2^32 × 4KiB = 16TiB 가 끝입니다. '
     '64bit 변환은 tune2fs 가 아니라 `resize2fs -b` 가 합니다. 체크섬은 `tune2fs -O metadata_csum`. 둘 다 오래 점검하지 않은 파일시스템이면 '
     '`e2fsck -f` 를 먼저 하라고 거절합니다.',
     f"cd {D}; dumpe2fs -h arch.img 2>/dev/null | grep -i '^Filesystem features\\|descriptor size\\|Last checked\\|Last mount time'\n"
     "resize2fs -b arch.img || true   # 점검이 먼저라고 거절된다\n"
     "e2fsck -fp arch.img   # 터미널이 없는 스크립트에서는 -p(안전한 것만 자동) 나 -y 를 붙인다\n"
     "resize2fs -b arch.img\n"
     "tune2fs -O metadata_csum arch.img\n"
     "dumpe2fs -h arch.img 2>/dev/null | grep -i '^Filesystem features\\|descriptor size\\|Checksum type'\ne2fsck -fn arch.img\n\n"
     "# 64bit 를 켜면 그룹 설명자가 32바이트에서 64바이트가 되어, resize2fs 가 설명자 블록 자리를 넓히려고 블록을 옮긴다. 운영 디스크라면 먼저 백업한다\n"
     "# 64bit 없이 metadata_csum 을 켜면 tune2fs 가 '64-bit filesystem support is not enabled. The larger fields afforded by this feature enable\n"
     "#   full-strength checksumming. Run resize2fs -b to rectify.' 라고 안내한다(64bit 의 넓은 필드가 있어야 체크섬을 온전히 담는다). 그래서 64bit 를 먼저 켰다",
     S2,
     [chk('64bit 와 metadata_csum 이 켜졌다',
          f'f=$(dumpe2fs -h {D}/arch.img 2>/dev/null | grep "^Filesystem features:") && echo "$f" | grep -qw 64bit && echo "$f" | grep -qw metadata_csum'),
      chk('다시 만들지 않았다(UUID·데이터 그대로, 점검 깨끗)',
          f'i={D}/arch.img; [ "$(dumpe2fs -h $i 2>/dev/null | sed -n "s/^Filesystem UUID: *//p")" = "$(cat /var/tmp/.lab_uuid2)" ] && '
          f'[ "$(debugfs -R "cat /srv/archive.b64" $i 2>/dev/null | sha256sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_sha2)" ] && e2fsck -fn $i >/dev/null 2>&1')])

# 3 e2undo 로 거꾸로 되돌리기
S3 = prep(r'''mkdir -p seed/app undo && tr -dc a-z0-9 </dev/urandom | head -c 2048 > seed/app/config.yml
truncate -s 128M app.img && mke2fs -q -F -t ext4 -b 4096 -L appdata -d seed app.img; rm -rf seed
head -c 134217728 app.img | md5sum | cut -d' ' -f1 > /var/tmp/.lab_md5
u=$(dumpe2fs -h app.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p'); echo "UUID=$u /srv/app ext4 defaults 0 2" > fstab.line
tune2fs -z undo/tune2fs-app.img.e2undo -U random app.img >/dev/null 2>&1
truncate -s 256M app.img; resize2fs -z undo/resize2fs-app.img.e2undo app.img >/dev/null 2>&1
[ -s undo/tune2fs-app.img.e2undo ] && [ -s undo/resize2fs-app.img.e2undo ] || { echo 'setup: undo 파일이 만들어지지 않음' >&2; exit 1; }
[ "$(dumpe2fs -h app.img 2>/dev/null | sed -n 's/^Filesystem UUID: *//p')" != "$u" ] || { echo 'setup: UUID 가 바뀌지 않음' >&2; exit 1; }
[ "$(dumpe2fs -h app.img 2>/dev/null | sed -n 's/^Block count: *//p')" = 65536 ] || { echo 'setup: resize2fs 가 늘리지 않음' >&2; exit 1; }
printf '%s\n' '# 어젯밤 작업 기록 (위에서부터 한 순서)' \
  '23:10 tune2fs -z undo/tune2fs-app.img.e2undo -U random app.img' \
  '23:12 truncate -s 256M app.img' \
  '23:12 resize2fs -z undo/resize2fs-app.img.e2undo app.img' \
  '09:00 (아침) 서버가 fstab.line 의 UUID 로 디스크를 찾지 못함 -> 두 작업을 모두 되돌리기로 함' > worklog.txt''')

b.nt('undo 파일로 어젯밤 작업 되돌리기',
     f'어젯밤 누군가 `{D}/app.img` 에 두 가지 작업을 했습니다(`{D}/worklog.txt`). 다행히 두 명령 모두 `-z` 로 **undo 파일**(`{D}/undo/`)을 남겼습니다. '
     f'UUID 가 바뀌어 `{D}/fstab.line` 으로 디스크를 찾지 못하니, **두 작업을 모두 되돌려** 파일시스템을 어젯밤 작업 전과 똑같이(첫 128MiB 가 바이트 단위로 같게) 만드세요.',
     '`e2undo undo파일 장치` 로 되돌리고, `-n` 을 붙이면 바꾸지 않고 시험만 합니다. undo 파일은 그 작업 직후의 슈퍼블록과 맞을 때만 적용되므로, '
     '**나중에 한 작업부터 거꾸로** 되돌려야 합니다. 이미지 파일 길이는 e2undo 가 바꾸지 않지만 채점은 첫 128MiB 만 봅니다.',
     f"cd {D}; cat worklog.txt\n"
     "e2undo undo/tune2fs-app.img.e2undo app.img || true   # 순서가 틀려 거절된다(쓰기 횟수가 맞지 않음)\n"
     "e2undo undo/resize2fs-app.img.e2undo app.img\n"
     "e2undo undo/tune2fs-app.img.e2undo app.img\n"
     "dumpe2fs -h app.img 2>/dev/null | grep '^Filesystem UUID\\|^Block count'; cat fstab.line\n"
     "truncate -s 128M app.img   # 파일 길이도 원래대로(선택)\n\n"
     "# undo 파일은 그 작업이 덮어쓴 블록의 옛 내용만 담는다. 그래서 그 뒤에 다른 것이 바뀌었으면 맞지 않는다고 거절한다(억지로 하려면 -f)\n"
     "# tune2fs·resize2fs·e2fsck·mke2fs·debugfs 가 -z 를 받는다. 위험한 작업 전에 undo 파일을 남기는 습관을 들인다",
     S3,
     [chk('첫 128MiB 가 어젯밤 작업 전과 똑같다',
          f'[ "$(head -c 134217728 {D}/app.img 2>/dev/null | md5sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_md5)" ]')])

# 4 e2image 메타데이터 백업으로 inode 테이블 되살리기
S4 = prep(r'''mkdir -p seed/data more bak && : > /var/tmp/.lab_sums
for n in 1 2 3 4 5; do f=inv-$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')-$n.bin; head -c $((20000 + n * 3000)) /dev/urandom > seed/data/$f
  echo "$f $(sha256sum seed/data/$f | cut -d' ' -f1)" >> /var/tmp/.lab_sums; done
for f in $(ls seed/data | tail -2); do mv seed/data/$f more/; done
truncate -s 64M ledger.img && mke2fs -q -F -t ext4 -b 4096 -d seed ledger.img
e2image ledger.img bak/meta-1211.e2i >/dev/null 2>&1
for f in $(ls more); do debugfs -w -R "write more/$f /data/$f" ledger.img >/dev/null 2>&1; done
e2image ledger.img bak/meta-1212.e2i >/dev/null 2>&1
t=$(dumpe2fs ledger.img 2>/dev/null | sed -n 's/^ *Inode table at \([0-9]*\)-.*/\1/p' | head -1)
dd if=/dev/zero of=ledger.img bs=4096 seek=$t count=2 conv=notrunc 2>/dev/null
e2image ledger.img bak/meta-1213.e2i >/dev/null 2>&1
touch -d '2026-12-11 02:00' bak/meta-1211.e2i; touch -d '2026-12-12 02:00' bak/meta-1212.e2i; touch -d '2026-12-13 02:00' bak/meta-1213.e2i
rm -rf seed more''')

b.nt('메타데이터 백업으로 망가진 inode 테이블 되살리기',
     f'`{D}/ledger.img` 의 첫 inode 테이블 앞부분(블록 두 개)이 0 으로 덮였습니다. 루트 디렉터리부터 읽히지 않아 `/data` 의 파일 다섯 개가 보이지 않습니다. '
     f'데이터 블록은 멀쩡하고, 매일 새벽 `e2image` 로 떠 둔 **메타데이터 백업** 셋이 `{D}/bak/` 에 있습니다(마지막 백업은 손상 뒤에 돌았습니다).\n\n'
     '**알맞은 백업을 골라** 메타데이터를 되돌려, `/data` 의 파일 다섯 개가 모두 원래 내용으로 읽히고 `e2fsck -fn` 이 깨끗하게 만드세요.',
     '`e2fsck -fy` 로 고치면 inode 를 잃은 파일은 돌아오지 않습니다. 백업을 고를 때: `debugfs -i -R "stat <2>" 백업` 으로 루트 inode(2번)가 살아 있는지, '
     '`dumpe2fs -i -h 백업` 의 `Free inodes` 가 지금 이미지(`dumpe2fs -h`, 슈퍼블록은 멀쩡함)와 같은지 봅니다. '
     '고른 백업은 `e2image -I 이미지 백업` 으로 되돌립니다.',
     f"cd {D}; e2fsck -fn ledger.img | head -5; ls -l bak/\n"
     "dumpe2fs -h ledger.img 2>/dev/null | grep '^Free inodes'\n"
     "for f in bak/*.e2i; do echo \"== $f\"; dumpe2fs -i -h $f 2>/dev/null | grep '^Free inodes'; debugfs -i -R 'stat <2>' $f 2>/dev/null | head -1; done\n"
     "# 1211 은 파일 둘이 생기기 전(Free inodes 가 더 많다), 1213 은 손상 뒤(루트 inode 가 비어 있다) -> 1212\n"
     "e2image -I ledger.img bak/meta-1212.e2i\n"
     "e2fsck -fn ledger.img; debugfs -R 'ls -l /data' ledger.img\n\n"
     "# e2image -I 는 백업의 메타데이터를 통째로 덮어쓴다. 백업 뒤에 생기거나 바뀐 파일의 메타데이터는 사라지니, 마지막 변경 뒤의 백업일 때만 쓴다\n"
     "# 덮어쓰기 전에 지금 이미지를 복사해 두거나 undo 파일을 남기는 편이 안전하다",
     S4,
     [chk('파일 다섯 개가 모두 원래 내용으로 읽힌다',
          f'i={D}/ledger.img; while read f s; do [ "$(debugfs -R "cat /data/$f" $i 2>/dev/null | sha256sum | cut -d" " -f1)" = "$s" ] || exit 1; done < /var/tmp/.lab_sums'),
      chk('e2fsck -fn 이 깨끗하다', f'e2fsck -fn {D}/ledger.img >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/e2
cat note.txt

# 지금 저널 크기를 본다. 32M 이면 4배는 128 이다
dumpe2fs -h meta.img | grep 'journal size'

# 저널을 없애고 새 크기로 다시 만든다
tune2fs -O ^has_journal meta.img
tune2fs -J size=128 meta.img

dumpe2fs -h meta.img | grep 'journal size'
e2fsck -fn meta.img

# 운영 중이라면 마운트를 풀고 한다. 저널을 없애기 전에 저널에 아직 반영 안 된 내용이 있으면(needs_recovery) 먼저 반영돼야 한다
# 저널이 크면 몰아치는 메타데이터 쓰기를 더 오래 받아 둘 수 있지만, 비정상 종료 뒤 되살릴(replay) 양도 커진다''',
    2: '''cd /srv/e2
dumpe2fs -h arch.img | grep -E 'features|descriptor size|Last checked'

# 오래 점검하지 않은 파일시스템이라 점검부터 해야 바꿀 수 있다
e2fsck -fp arch.img
resize2fs -b arch.img
tune2fs -O metadata_csum arch.img

dumpe2fs -h arch.img | grep -E 'features|descriptor size|Checksum type'
e2fsck -fn arch.img

# 64bit 를 켜면 그룹 설명자가 32바이트에서 64바이트가 되어, resize2fs 가 설명자 블록 자리를 넓히려고 블록을 옮긴다. 운영 디스크라면 먼저 백업한다
# 64bit 없이 metadata_csum 을 켜면 tune2fs 가 '64-bit filesystem support is not enabled. The larger fields afforded by this feature enable
#   full-strength checksumming. Run resize2fs -b to rectify.' 라고 안내한다(64bit 의 넓은 필드가 있어야 체크섬을 온전히 담는다). 그래서 64bit 를 먼저 켰다''',
})

if __name__ == '__main__':
    preview(b)
