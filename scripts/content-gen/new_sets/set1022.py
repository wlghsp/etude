import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1022: 스토리지 단원 70 쉬운 실습 — 실습 1005(ext 만들고 조정하기) 뒤, 퀴즈 449 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다. 코디네이터 경유 방침: 진짜 명령 실습 우선. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: 마운트는 못 하지만 e2fsprogs(mke2fs -d·tune2fs·dumpe2fs·resize2fs -P·debugfs)는 이미지 파일에 진짜로 돈다(2026-12-04 컨테이너에서 확인).
#   mke2fs -d 로 디렉터리 내용을 이미지에 넣어 setup 을 만든다. 이미지는 truncate 로 만들어 실제 사용량이 작다.
# 비교한 세트: 1005(-N inode·-e remount-ro·점검 주기·e2fsck -fn·UUID fstab), 578(만들기·UUID·레이블·블록 크기·확장과 축소), 579(슈퍼블록 복구).
# 새 각도: ext2 에 저널 붙이기, dumpe2fs 로 블록 그룹 수 읽기, resize2fs -P 로 줄일 수 있는 한계 보기,
#   마운트하지 않고 debugfs 로 파일 꺼내기와 넣기(바꿔 넣기).

I = "/srv/img"
PREP = f"rm -rf {I} /srv/fix /tmp/*.txt /tmp/app.conf /tmp/d /var/tmp/.lab_answer; mkdir -p {I} /tmp/d/etc"

# 1: ext2 백업 디스크. 파일 하나가 들어 있다
S1 = PREP + f"; head -c 4000 /dev/urandom | base64 > /tmp/d/etc/keep.txt; truncate -s 64M {I}/backup.img; mke2fs -q -t ext2 -L BACKUP -d /tmp/d {I}/backup.img; sha256sum /tmp/d/etc/keep.txt | cut -d' ' -f1 > /var/tmp/.lab_answer; rm -rf /tmp/d"

# 2: 크기가 무작위인 ext4
S2 = PREP + f"; n=$(( $(od -An -N2 -tu2 /dev/urandom) % 700 + 200 )); truncate -s ${{n}}M {I}/data.img; mke2fs -q -t ext4 -b 4096 {I}/data.img; rm -rf /tmp/d"

# 3: 파일이 조금 들어 있는 ext4 (크기 무작위)
S3 = PREP + f"; n=$(( $(od -An -N1 -tu1 /dev/urandom) % 20 + 4 )); head -c ${{n}}M /dev/urandom > /tmp/d/etc/blob.bin; truncate -s 256M {I}/data.img; mke2fs -q -t ext4 -d /tmp/d {I}/data.img; rm -rf /tmp/d; dumpe2fs -h {I}/data.img 2>/dev/null | awk -F: '/^Block count/ {{gsub(/ /,\"\",$2); print $2}}' > /var/tmp/.lab_answer"

# 4·5: 마운트되지 않는 VM 디스크 안의 설정 파일
S4 = PREP + f"; echo \"listen=0.0.0.0:$(( $(od -An -N2 -tu2 /dev/urandom) % 50000 + 10000 ))\" > /tmp/d/etc/app.conf; echo 'mode=prod' >> /tmp/d/etc/app.conf; cp /tmp/d/etc/app.conf /var/tmp/.lab_answer; truncate -s 32M {I}/vm.img; mke2fs -q -t ext4 -d /tmp/d {I}/vm.img; rm -rf /tmp/d"
S5 = S4 + f"; mkdir -p /srv/fix; printf 'listen=0.0.0.0:8443\\nmode=prod\\ntls=on\\n' > /srv/fix/app.conf"

def dbg_cat(path, img):
    return f'debugfs -R "cat {path}" {img} 2>/dev/null'

b = SetBuilder(1022, 'e2fsprogs 로 이미지 다루기: ext2 에 저널 붙이기, 블록 그룹 수, 줄일 수 있는 한계, 마운트 없이 파일 꺼내기와 바꿔 넣기',
               'ext 파일시스템 도구(tune2fs·dumpe2fs·resize2fs·debugfs)를 이미지 파일에 직접 써 봅니다. 이 실습 환경은 마운트를 할 수 없지만, 이 도구들은 마운트하지 않은 파일시스템을 바로 다루므로 실제와 똑같이 돕니다.',
               'linux', '스토리지', 70, 0, '🧰',
               [{"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}, {"title": "tune2fs(8)", "url": "https://man7.org/linux/man-pages/man8/tune2fs.8.html"}, {"title": "resize2fs(8)", "url": "https://man7.org/linux/man-pages/man8/resize2fs.8.html"}], 1022)
b.use_case = '옛 ext2 디스크를 안전하게 쓰고 싶을 때, 디스크를 줄이기 전에 한계를 볼 때, 부팅되지 않는 VM 디스크에서 설정 파일 하나만 꺼내거나 고쳐 넣을 때 써요.'

# 1
b.nt('ext2 에 저널 붙이기',
     f'`{I}/backup.img` 는 오래된 ext2 백업 디스크입니다. 갑자기 전원이 꺼질 때마다 긴 fsck 를 해야 해서, 다시 만들지 않고 그대로 저널을 붙여 ext3 로 바꾸려 합니다. 안에 든 파일은 그대로 남아야 합니다.',
     'tune2fs 에는 저널을 더하는 옵션이 있습니다. 바꾼 뒤 blkid 로 TYPE 을 보세요.',
     f"blkid {I}/backup.img\ntune2fs -j {I}/backup.img\nblkid {I}/backup.img\ndumpe2fs -h {I}/backup.img 2>/dev/null | grep features\n\n# 저널은 마운트된 상태에서도 붙일 수 있다. ext4 기능(extents 등)까지 켜려면 tune2fs -O extents,uninit_bg,dir_index 뒤 e2fsck -fD 가 필요하고, 그 뒤로는 되돌리기 어렵다",
     S1,
     [chk('저널이 있다', f'dumpe2fs -h {I}/backup.img 2>/dev/null | grep "^Filesystem features" | grep -qw has_journal && dumpe2fs -h {I}/backup.img 2>/dev/null | grep -Eq "^Journal (inode|size):" && e2fsck -fn {I}/backup.img >/dev/null 2>&1'),
      chk('안의 파일이 그대로다', f'[ -s /var/tmp/.lab_answer ] && [ "$({dbg_cat("/etc/keep.txt", I + "/backup.img")} | sha256sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 2
b.nt('블록 그룹이 몇 개인가',
     f'`{I}/data.img` 의 ext4 는 블록을 여러 블록 그룹으로 나눠 관리합니다. 이 파일시스템의 블록 그룹 수를 `/tmp/groups.txt` 에 숫자 하나로 쓰세요.',
     'dumpe2fs 는 머리말(-h)과 그룹별 정보를 보여 줍니다. 그룹마다 "Group N:" 줄이 하나씩 있습니다. Block count 와 Blocks per group 으로 계산해도 됩니다(마지막 그룹은 작을 수 있습니다).',
     f"dumpe2fs -h {I}/data.img 2>/dev/null | grep -E 'Block count|Blocks per group'\ndumpe2fs {I}/data.img 2>/dev/null | grep -c '^Group [0-9]' > /tmp/groups.txt\ncat /tmp/groups.txt\n\n# 슈퍼블록 예비본은 일부 그룹(0, 1, 3, 5, 7, 9, 25, 27 ...)의 맨 앞에 있다. 첫 슈퍼블록이 깨지면 이 위치를 e2fsck -b 에 준다",
     S2,
     [chk('/tmp/groups.txt 를 썼다', '[ -s /tmp/groups.txt ]'),
      chk('블록 그룹 수가 맞다', f'[ "$(grep . /tmp/groups.txt | tr -d " \\t")" = "$(dumpe2fs {I}/data.img 2>/dev/null | grep -c "^Group [0-9]")" ] && [ "$(grep -c . /tmp/groups.txt)" = 1 ]')])

# 3
b.nt('얼마까지 줄일 수 있나',
     f'`{I}/data.img`(256MiB)에 든 데이터는 얼마 안 됩니다. 이 파일시스템을 줄이기 전에, resize2fs 가 계산한 줄일 수 있는 최소 크기(블록 수)를 `/tmp/minblocks.txt` 에 숫자 하나로 쓰세요. 실제로 줄이지는 마세요.',
     'resize2fs 에는 바꾸지 않고 최소 크기만 계산해 보여 주는 옵션이 있습니다(print minimum).',
     f"resize2fs -P {I}/data.img\nresize2fs -P {I}/data.img 2>/dev/null | awk -F': ' '/minimum/ {{print $2}}' > /tmp/minblocks.txt\ncat /tmp/minblocks.txt\n\n# 이 값은 블록 수다(블록 크기는 dumpe2fs -h 의 Block size). 실제로 줄일 때는 e2fsck -f 뒤 resize2fs 이미지 크기, 그다음 파티션·LV 를 줄인다. 순서를 바꾸면 데이터가 잘린다",
     S3,
     [chk('/tmp/minblocks.txt 를 썼다', '[ -s /tmp/minblocks.txt ]'),
      chk('파일시스템 크기는 그대로다', f'[ "$(dumpe2fs -h {I}/data.img 2>/dev/null | awk -F: \'/^Block count/ {{gsub(/ /,"",$2); print $2}}\')" = "$(cat /var/tmp/.lab_answer)" ] && [ -s /var/tmp/.lab_answer ]'),
      chk('최소 크기가 맞다', f'[ "$(grep . /tmp/minblocks.txt | tr -d " \\t")" = "$(resize2fs -P {I}/data.img 2>/dev/null | awk -F\': \' \'/minimum/ {{print $2}}\')" ] && [ "$(grep -c . /tmp/minblocks.txt)" = 1 ]')])

# 4
b.nt('마운트하지 않고 파일 꺼내기',
     f'부팅되지 않는 VM 의 디스크 `{I}/vm.img` 에서 설정 파일 `/etc/app.conf` 만 꺼내 보려 합니다. 이 환경은 마운트를 할 수 없습니다. 그 파일을 그대로 `/tmp/app.conf` 로 꺼내세요.',
     'debugfs 는 마운트하지 않은 ext 파일시스템 안을 돌아다니며 명령을 실행합니다. -R 로 명령 하나를 줄 수 있고, 파일 내용을 출력하는 명령이 있습니다.',
     f"debugfs -R 'ls -l /etc' {I}/vm.img\ndebugfs -R 'cat /etc/app.conf' {I}/vm.img > /tmp/app.conf\ncat /tmp/app.conf\n\n# 여러 파일이나 디렉터리째 꺼내려면 debugfs -R 'rdump /etc /tmp/out' 을 쓴다. 디스크가 깨졌을 때도 읽기만 하므로 안전한 편이다",
     S4,
     [chk('/tmp/app.conf 를 꺼냈다', '[ -s /tmp/app.conf ]'),
      chk('내용이 디스크 안의 파일과 같다', '[ -s /var/tmp/.lab_answer ] && cmp -s /tmp/app.conf /var/tmp/.lab_answer')])

# 5
b.nt('마운트하지 않고 파일 바꿔 넣기',
     f'`{I}/vm.img` 의 `/etc/app.conf` 를 고친 판 `/srv/fix/app.conf` 로 바꿔 넣으려 합니다. 마운트하지 않고 이미지 안의 `/etc/app.conf` 가 새 내용이 되게 하세요.',
     'debugfs 를 쓰기 모드(-w)로 열어야 고칠 수 있습니다. 같은 이름이 이미 있으면 쓰기(write)가 실패하니 먼저 지우세요(rm).',
     f"debugfs -w -R 'rm /etc/app.conf' {I}/vm.img\ndebugfs -w -R 'write /srv/fix/app.conf /etc/app.conf' {I}/vm.img\ndebugfs -R 'cat /etc/app.conf' {I}/vm.img\n\n# debugfs -w 는 마운트된 파일시스템에 쓰면 망가진다. 반드시 꺼진 디스크에만 쓴다. 넣은 파일의 소유자·권한은 debugfs 의 set_inode_field 나 다음 부팅 뒤 chown 으로 맞춘다",
     S5,
     [chk('이미지 안의 파일이 새 내용이다', f'{dbg_cat("/etc/app.conf", I + "/vm.img")} | cmp -s - /srv/fix/app.conf'),
      chk('파일시스템이 깨지지 않았다', f'e2fsck -fn {I}/vm.img >/dev/null 2>&1')])

b.choice('debugfs -w 를 쓰면 안 되는 때',
         'debugfs -w 로 이미지 안의 파일을 고칠 수 있습니다. 언제 쓰면 안 될까요?',
         '커널도 같은 파일시스템을 동시에 고치는 상황을 떠올려 보세요.',
         ['그 파일시스템이 마운트되어 있을 때', '이미지 파일이 희소 파일일 때', '파일시스템이 ext4 일 때', '파일 크기가 4KiB 보다 클 때'], 0,
         'debugfs -w 는 커널을 거치지 않고 디스크의 메타데이터를 직접 고칩니다. 마운트된 상태에서는 커널이 들고 있는 정보와 어긋나 파일시스템이 망가집니다. 반드시 마운트하지 않은(꺼진 VM 의) 디스크에만 씁니다.')

b.fill('쓰기 모드로 열기',
       '마운트하지 않은 이미지에 파일을 넣으려고 debugfs 를 쓰기 모드로 엽니다. 빈칸을 고르세요.',
       'write 의 첫 글자입니다.',
       'debugfs {0} -R "write /srv/fix/app.conf /etc/app.conf" /srv/img/vm.img',
       ['-w', '-c', '-f', '-b'], [0],
       '`-w` 를 주어야 debugfs 가 파일시스템을 읽기·쓰기로 엽니다. 기본은 읽기 전용입니다. `-c` 는 catastrophic 모드(비트맵을 읽지 않고 읽기 전용), `-f` 는 명령 파일, `-b` 는 블록 크기 지정입니다.')

if __name__ == '__main__':
    preview(b)
