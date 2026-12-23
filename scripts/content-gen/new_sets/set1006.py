import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1006: 스토리지 단원 71(스왑·XFS·파티션 도구) 쉬운 실습 — 퀴즈 451(mkswap)·452(swapon)·453(wipefs) 뒤, 454(mkfs.xfs) 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야는 실습 비율 15%로 가장 낮고, 단원 71 은 퀴즈 여덟 개(451~458) 뒤에 실습 579 하나뿐이다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: swapon·mount 는 권한이 없어 못 하지만, 이미지 파일에 mkswap·wipefs·blkid·dd 는 쓸 수 있다(xfs·fdisk 도구는 이미지에 없다).
# 비교한 세트: 534·535·578(ext4 만들기·blkid·레이블), 579(정체를 모르는 디스크 식별), 577(공간), 536(스왑 파일 만들기·권한 600·mkswap). wipefs 실습은 처음이다.
# 새 각도: 표시가 지워진 스왑을 fstab 이 가리키는 UUID·레이블 그대로 다시 만들기(mkswap -U·-L, 536 은 새로 만들기만), wipefs 로 시그니처 종류와 위치 읽기, 백업(-b)을 남기며 지우기, 실수로 지운 시그니처를 백업으로 되살리기.

D = "/srv/wipe"
def prep():
    return f"rm -rf {D} /srv/swap /tmp/sig.txt /root/wipefs-*.bak /var/tmp/.wipe_answer; mkdir -p {D}"
def rnd2():
    return "$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 2 ))"

# 1: fstab 이 UUID 로 가리키는 스왑 이미지. 누군가 표시를 지웠다(백업 없음). 원래 UUID 를 남긴다
S1 = (prep() + "; mkdir -p /srv/swap && truncate -s 64M /srv/swap/swap.img && chmod 600 /srv/swap/swap.img && mkswap -L swap1 /srv/swap/swap.img >/dev/null 2>&1; "
      + "u=$(blkid -s UUID -o value /srv/swap/swap.img); echo $u > /var/tmp/.wipe_answer; echo \"UUID=$u none swap defaults 0 0\" > /srv/swap/fstab; wipefs -q -a /srv/swap/swap.img")
# 2: 옛 디스크 이미지. 무작위로 ext4 또는 스왑 시그니처가 있다. 정답(종류 위치)을 남긴다
S2 = (prep() + f"; truncate -s 32M {D}/old.img; if [ {rnd2()} = 0 ]; then mke2fs -q -t ext4 {D}/old.img; else mkswap {D}/old.img >/dev/null 2>&1; fi; "
      + f"wipefs {D}/old.img | awk 'NR==2 {{print $3, $2}}' > /var/tmp/.wipe_answer")
# 3: 다시 쓸 디스크. ext4 시그니처가 남아 있다
S3 = prep() + f"; truncate -s 32M {D}/reuse.img; mke2fs -q -t ext4 -L oldlogs {D}/reuse.img"
# 4: 데이터 디스크의 시그니처를 백업을 남기고 실수로 지웠다. 원래 UUID 를 남긴다
S4 = (prep() + f"; mkdir -p /tmp/.seed && echo 'orders 2026-12' > /tmp/.seed/marker.txt; truncate -s 32M {D}/data.img; mke2fs -q -t ext4 -L data -d /tmp/.seed {D}/data.img; rm -rf /tmp/.seed; blkid -s UUID -o value {D}/data.img > /var/tmp/.wipe_answer; "
      + f"cd /root && wipefs -q -a -b {D}/data.img")

b = SetBuilder(1006, '스왑과 시그니처 다루기: 같은 UUID 로 스왑 다시 만들기, 남은 시그니처 읽기, 백업 남기며 지우기, 실수로 지운 것 되살리기',
               '앞 퀴즈에서 본 mkswap 과 wipefs 를 디스크 이미지 파일에 직접 써 봅니다. fstab 이 가리키는 UUID 그대로 스왑을 다시 만들고, 다시 쓸 디스크에 남은 파일시스템 표시(시그니처)를 읽고, 백업을 남기며 지우고, 실수로 지운 것을 백업으로 되살립니다.',
               'linux', '스토리지', 71, 0, '🧽',
               [{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}, {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}], 1006)
b.use_case = '표시가 지워진 스왑을 fstab 을 고치지 않고 되살리거나, 다른 용도로 쓰던 디스크를 다시 쓰기 전에 남은 흔적을 지우고, 잘못 지웠을 때 되살리는 데 써요.'

# 1
b.nt('fstab 이 가리키는 스왑 다시 만들기',
     '`/srv/swap/swap.img` 는 `/srv/swap/fstab` 의 줄이 UUID 로 가리키는 스왑 영역인데, 누군가 표시를 지워 `blkid` 가 알아보지 못합니다(백업은 없습니다). 스왑 영역을 다시 만들되, fstab 을 고치지 않아도 되게 원래 UUID 와 레이블 `swap1` 을 그대로 쓰세요. 이 실습 환경은 `swapon` 권한이 없으니 만드는 데까지만 합니다.',
     'mkswap 을 그냥 다시 하면 새 UUID 가 생겨 fstab 줄이 맞지 않게 됩니다. mkswap 에는 UUID 와 레이블을 정해 주는 옵션이 있습니다. 원래 UUID 는 fstab 에 있습니다.',
     "cat /srv/swap/fstab\nblkid /srv/swap/swap.img; echo $?\nu=$(sed -n 's/^UUID=\\([^ ]*\\).*/\\1/p' /srv/swap/fstab)\nmkswap -U $u -L swap1 /srv/swap/swap.img\nblkid /srv/swap/swap.img\n\n# 스왑을 다시 만들면 UUID 가 바뀌어 부팅 때 swap 이 안 붙는다. 같은 UUID 로 만들거나, 새 UUID 로 fstab 을 고친다",
     S1,
     [chk('스왑 영역으로 알아본다', '[ "$(blkid -s TYPE -o value /srv/swap/swap.img)" = swap ]'),
      chk('fstab 이 가리키는 UUID 그대로다', '[ -s /var/tmp/.wipe_answer ] && [ "$(blkid -s UUID -o value /srv/swap/swap.img)" = "$(cat /var/tmp/.wipe_answer)" ]'),
      chk('레이블이 swap1 이다', '[ "$(blkid -s LABEL -o value /srv/swap/swap.img)" = swap1 ]')])

# 2
b.nt('남아 있는 시그니처 읽기',
     f'다시 쓰려는 옛 디스크 `{D}/old.img` 에 이전 용도의 표시(시그니처)가 남아 있습니다. 지우지 말고 어떤 종류의 시그니처가 어느 위치(오프셋)에 있는지 `종류 오프셋` 꼴로 `/tmp/sig.txt` 에 쓰세요(예: `xfs 0x0`).',
     'wipefs 를 옵션 없이 실행하면 지우지 않고 찾은 시그니처를 보여 줍니다. 표의 OFFSET·TYPE 칸을 보세요.',
     f"wipefs {D}/old.img\nwipefs {D}/old.img | awk 'NR==2 {{print $3, $2}}' > /tmp/sig.txt\ncat /tmp/sig.txt\n\n# ext4 의 표시(매직 넘버 53 ef)는 0x438, 4KiB 페이지 스왑의 표시(SWAPSPACE2)는 0xff6 에 있다. 이 몇 바이트만 지워도 blkid 가 알아보지 못한다",
     S2,
     [chk('시그니처를 지우지 않았다', f'[ -n "$(blkid -s TYPE -o value {D}/old.img)" ]'),
      chk('종류와 오프셋이 맞다', '[ -s /var/tmp/.wipe_answer ] && [ "$(tr -s " \\t\\n" " " < /tmp/sig.txt | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.wipe_answer)" ]')])

# 3
b.nt('백업을 남기며 시그니처 지우기',
     f'`{D}/reuse.img` 를 새 용도로 쓰려고 남은 시그니처를 모두 지우려 합니다. 혹시 잘못된 디스크일 때 되살릴 수 있게, 지운 바이트의 백업 파일을 `/root` 에 남기며 지우세요.',
     'wipefs 에는 모두 지우는 옵션과, 지우기 전에 백업 파일을 남기는 옵션이 있습니다. 백업 파일은 실행한 사용자의 홈 폴더에 생깁니다. 지우기 전에 `-n` 으로 무엇이 지워질지 먼저 보세요.',
     f"wipefs -n -a {D}/reuse.img\nwipefs -a -b {D}/reuse.img\nls /root/wipefs-*\nblkid {D}/reuse.img; echo $?\n\n# 백업 파일 이름에 장치 이름과 오프셋이 들어 있다(wipefs-reuse.img-0x00000438.bak). 운영 디스크라면 지우기 전에 장치 이름을 두 번 확인한다",
     S3,
     [chk('시그니처가 남아 있지 않다', f'[ -z "$(blkid -s TYPE -o value {D}/reuse.img)" ] && [ -z "$(wipefs {D}/reuse.img 2>/dev/null)" ]'),
      chk('/root 에 지운 바이트의 백업이 있다', 'f=$(ls /root/wipefs-reuse.img-0x*.bak 2>/dev/null | head -1); [ -n "$f" ] && [ "$(od -An -tx1 "$f" | tr -d " \\n")" = 53ef ]')])

# 4
b.nt('실수로 지운 시그니처 되살리기',
     f'동료가 `{D}/data.img` 를 다른 디스크로 착각해 `wipefs -a -b` 로 시그니처를 지웠습니다. 다행히 `/root` 에 백업 파일이 남아 있습니다. 백업을 원래 자리에 다시 써서 `blkid` 가 원래 UUID 의 ext4 로 알아보게 하세요. 데이터 영역은 지워지지 않았습니다.',
     '백업 파일 이름 끝의 0x... 가 지운 자리(바이트 오프셋)입니다. dd 로 그 자리에 백업 내용을 쓰되, 이미지의 나머지를 잘라 내면 안 됩니다.',
     f"ls /root/wipefs-data.img-*\nblkid {D}/data.img; echo $?\nf=$(ls /root/wipefs-data.img-0x*.bak)\noff=${{f##*-0x}}; off=${{off%.bak}}\ndd if=$f of={D}/data.img bs=1 seek=$((0x$off)) conv=notrunc\nblkid {D}/data.img\n\n# wipefs 는 표시 몇 바이트만 지우므로, 그 바이트만 되돌리면 파일시스템이 그대로 살아난다. notrunc 가 없으면 dd 가 이미지를 잘라 버린다",
     S4,
     [chk('이미지 크기가 그대로다', f'[ "$(stat -c %s {D}/data.img)" = 33554432 ]'),
      chk('ext4 로 다시 알아본다', f'[ "$(blkid -s TYPE -o value {D}/data.img)" = ext4 ]'),
      chk('원래 UUID 그대로다', f'[ -s /var/tmp/.wipe_answer ] && [ "$(blkid -s UUID -o value {D}/data.img)" = "$(cat /var/tmp/.wipe_answer)" ]'),
      chk('안의 데이터가 그대로 읽힌다', f'[ "$(debugfs -R "cat /marker.txt" {D}/data.img 2>/dev/null)" = "orders 2026-12" ]')])

b.choice('wipefs -a 가 지우는 것',
         '`wipefs -a /dev/sdb1` 을 실행했습니다. 그 파티션에 있던 파일들은 어떻게 될까요?',
         'wipefs 가 몇 바이트를 지웠다고 알려 주는지 보세요.',
         ['데이터는 남고, 파일시스템을 알아보게 하는 표시 몇 바이트만 지워진다', '파티션 전체가 0 으로 덮인다', '파일은 남지만 디렉터리 구조가 지워진다', '파티션 테이블까지 지워져 디스크가 비어 보인다'], 0,
         'wipefs 는 매직 넘버 같은 표시 몇 바이트만 지웁니다. 데이터는 그대로라 표시만 되돌리면 살아나지만, 보안 삭제에는 쓸 수 없습니다. 파티션 테이블은 그 파티션이 아닌 디스크 전체(/dev/sdb)에 할 때 지워집니다.')

b.fill('지우기 전에 무엇이 지워질지 보기',
       '디스크의 시그니처를 모두 지우기 전에, 실제로는 지우지 않고 무엇이 지워질지만 보려 합니다. 빈칸을 고르세요.',
       '많은 도구에서 "실행하지 않고 보여만 주기" 옵션은 같은 글자입니다.',
       'wipefs {0} -a /dev/sdb',
       ['-n', '-f', '-b', '-q'], [0],
       '`-n`(--no-act)은 실제로 쓰지 않고 지울 것만 보여 줍니다. `-f` 는 강제, `-b` 는 백업 남기기, `-q` 는 조용히입니다.')

b.order('다른 용도로 쓰던 디스크를 다시 쓰는 순서',
        '예전에 다른 서버에서 쓰던 디스크를 새 스왑 영역으로 다시 쓰려 합니다. 안전한 순서로 카드를 놓으세요.',
        '되돌릴 수 있는 길을 남겨 두고 지웁니다.',
        ['mkswap 으로 새 스왑 영역을 만든다', 'wipefs 로 남은 시그니처를 읽어 맞는 디스크인지 확인한다', 'blkid 로 swap 으로 보이는지 확인한다', 'wipefs -a -b 로 백업을 남기며 지운다'], [1, 3, 0, 2],
        '먼저 남은 시그니처로 맞는 디스크인지 확인하고, 백업을 남기며 지운 뒤, 새 스왑 영역을 만들고, blkid 로 결과를 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/swap/fstab

# fstab 에 적힌 UUID 를 -U 로, 레이블을 -L 로 준다
mkswap -U 1cfcb625-cecb-45f5-92b3-88bb52a3b706 -L swap1 /srv/swap/swap.img
blkid /srv/swap/swap.img

# 스왑을 다시 만들면 UUID 가 바뀌어 부팅 때 swap 이 안 붙는다. 같은 UUID 로 만들거나, 새 UUID 로 fstab 을 고친다''',
    2: EX + '''# 옵션 없이 치면 지우지 않고 보여 주기만 한다. TYPE 과 OFFSET 칸을 본다
wipefs /srv/wipe/old.img

echo "swap 0xff6" > /tmp/sig.txt

# ext4 의 표시(매직 넘버 53 ef)는 0x438, 4KiB 페이지 스왑의 표시(SWAPSPACE2)는 0xff6 에 있다. 이 몇 바이트만 지워도 blkid 가 알아보지 못한다''',
    4: '''# 백업 파일 이름 끝의 0x00000438 이 지운 자리다
ls /root/wipefs-data.img-*

# 그 자리에 백업 내용을 다시 쓴다
dd if=/root/wipefs-data.img-0x00000438.bak of=/srv/wipe/data.img bs=1 seek=$((0x438)) conv=notrunc
blkid /srv/wipe/data.img

# wipefs 는 표시 몇 바이트만 지우므로, 그 바이트만 되돌리면 파일시스템이 그대로 살아난다. notrunc 가 없으면 dd 가 이미지를 잘라 버린다''',
})

if __name__ == '__main__':
    preview(b)
