import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1021: 스토리지 단원 70 쉬운 실습 — 실습 577(디스크가 가득 찼을 때) 뒤, 퀴즈 442 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다(19%). 코디네이터 경유 방침: 진짜 명령을 쓰는 실습을 우선. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: truncate·fallocate·dd·cp·du·stat 는 진짜로 돈다(overlay 위에서 구멍 뚫기 --dig-holes 와 미리 잡기도 되는 것을 2026-12-04 컨테이너에서 확인).
#   크기는 작게(실제로 쓰는 공간 64MiB 이하) 잡아 샌드박스 디스크를 아낀다.
# 비교한 세트: 577(가장 큰 곳·inode·지워도 안 줄어드는 공간·예약 블록), 658 의 한 문항(구멍 난 이미지의 겉보기 크기와 실제 용량 읽기).
# 새 각도: 구멍 난(희소) 파일 고르기, 공간을 쓰지 않고 큰 이미지 만들기, 공간을 미리 잡아 두기, 구멍을 살려 복사하기, 0 으로 찬 곳을 구멍으로 바꾸기.

V = "/srv/vm"
PREP = f"rm -rf {V} /srv/new /srv/backup /tmp/*.txt /var/tmp/.lab_answer /var/tmp/.lab_inode; mkdir -p {V} /srv/new /srv/backup"

# 1: 이미지 다섯 개. 무작위로 둘 이상이 희소 파일이다
IMGS = PREP + "; " + r'''for n in web01 web02 db01 batch01 mon01; do if [ $(od -An -N1 -tu1 /dev/urandom) -lt 128 ]; then truncate -s 512M /srv/vm/$n.img; dd if=/dev/urandom of=/srv/vm/$n.img bs=1M count=1 conv=notrunc status=none; echo $n >> /var/tmp/.lab_answer; else dd if=/dev/urandom of=/srv/vm/$n.img bs=1M count=6 status=none; fi; done; [ -s /var/tmp/.lab_answer ] || { truncate -s 512M /srv/vm/db01.img; echo db01 > /var/tmp/.lab_answer; }; if [ $(grep -c . /var/tmp/.lab_answer) = 5 ]; then rm -f /srv/vm/mon01.img; dd if=/dev/urandom of=/srv/vm/mon01.img bs=1M count=6 status=none; sed -i '/^mon01$/d' /var/tmp/.lab_answer; fi'''

def blocks_bytes(f):
    return f"$(( $(stat -c %b {f}) * $(stat -c %B {f}) ))"

# 4: 구멍 난 원본
SRC = PREP + f"; truncate -s 256M {V}/app.img; dd if=/dev/urandom of={V}/app.img bs=1M count=2 seek=10 conv=notrunc status=none; sha256sum {V}/app.img | cut -d' ' -f1 > /var/tmp/.lab_answer"

# 5: 0 으로 꽉 채운 파일(진짜로 32MiB 를 쓴다)
ZERO = PREP + f"; dd if=/dev/zero of={V}/zeros.img bs=1M count=32 status=none; dd if=/dev/urandom of={V}/zeros.img bs=1M count=1 conv=notrunc status=none; sync; sha256sum {V}/zeros.img | cut -d' ' -f1 > /var/tmp/.lab_answer; stat -c %i {V}/zeros.img > /var/tmp/.lab_inode"

b = SetBuilder(1021, '희소 파일과 실제 사용량 손연습: 구멍 난 이미지 고르기, 공간 없이 큰 이미지 만들기, 미리 잡기, 구멍 살려 복사하기, 0 을 구멍으로',
               '디스크 이미지·DB 파일처럼 큰 파일은 겉보기 크기와 실제로 쓰는 공간이 다를 수 있습니다. truncate·fallocate·cp·du·stat 로 직접 만들고 확인해 봅니다. 모두 실제로 도는 명령입니다.',
               'linux', '스토리지', 70, 0, '🕳️',
               [{"title": "fallocate(1)", "url": "https://man7.org/linux/man-pages/man1/fallocate.1.html"}, {"title": "truncate(1)", "url": "https://man7.org/linux/man-pages/man1/truncate.1.html"}], 1021)
b.use_case = 'VM 이미지를 만들거나 옮길 때 디스크를 아끼고, 디스크가 갑자기 차는 이유(구멍이 채워짐)를 이해하고, DB 파일 공간을 미리 잡아 둘 때 써요.'

# 1
b.nt('구멍 난 이미지 고르기',
     f'`{V}/` 에 VM 이미지 다섯 개가 있습니다. `ls -l` 로는 크기가 제각각인데, 그중 겉보기 크기보다 실제로 디스크를 훨씬 적게 쓰는(구멍이 많은) 파일이 있습니다. 실제 사용량이 겉보기 크기의 절반도 안 되는 이미지의 이름(확장자 빼고)을 한 줄에 하나씩 `/tmp/sparse.txt` 에 쓰세요.',
     'du 는 실제로 쓰는 블록을, du --apparent-size 나 ls -l 은 겉보기 크기를 보여 줍니다.',
     f"du -k {V}/*.img; du -k --apparent-size {V}/*.img\nfor f in {V}/*.img; do a=$(stat -c %s $f); u=$(( $(stat -c %b $f) * $(stat -c %B $f) )); [ $((u * 2)) -lt $a ] && basename $f .img; done > /tmp/sparse.txt\ncat /tmp/sparse.txt\n\n# 구멍(hole)은 읽으면 0 이 나오지만 디스크 블록을 차지하지 않는다. 나중에 게스트가 그 자리에 쓰면 그만큼 실제 사용량이 는다",
     IMGS,
     [chk('/tmp/sparse.txt 를 썼다', '[ -s /tmp/sparse.txt ]'),
      chk('구멍이 많은 이미지를 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < /tmp/sparse.txt | sed "s/\\.img$//" | grep . | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')])

# 2
b.nt('공간을 쓰지 않고 큰 이미지 만들기',
     '새 VM 에 줄 20GiB 짜리 원시(raw) 디스크 이미지 `/srv/new/disk.img` 를 만드세요. 지금 디스크 공간은 거의 쓰지 않아야 합니다(실제 사용량 1MiB 미만).',
     '파일 크기만 늘리고 블록은 잡지 않는 명령이 있습니다. dd 로 0 을 채우면 20GiB 를 진짜로 씁니다.',
     "truncate -s 20G /srv/new/disk.img\nls -l /srv/new/disk.img; du -k /srv/new/disk.img\n\n# qemu-img create -f raw 도 같은 일을 한다. 디스크가 겉보기 크기만큼 비어 있지 않으면 나중에 게스트가 쓸 때 호스트 디스크가 가득 찰 수 있다(오버커밋)",
     PREP,
     [chk('/srv/new/disk.img 가 20GiB 다', '[ "$(stat -c %s /srv/new/disk.img 2>/dev/null)" = 21474836480 ]'),
      chk('실제 사용량이 1MiB 미만이다', f'[ -f /srv/new/disk.img ] && [ {blocks_bytes("/srv/new/disk.img")} -lt 1048576 ]')])

# 3
b.nt('공간을 미리 잡아 두기',
     'DB 가 쓸 48MiB 짜리 파일 `/srv/new/db.img` 를 만들되, 나중에 디스크가 모자라 쓰기가 실패하지 않도록 지금 블록을 실제로 모두 잡아 두세요. 0 을 일일이 쓰지 않고 빠르게 잡는 방법을 쓰면 좋습니다.',
     '블록을 미리 할당(allocate)하는 명령이 있습니다. 크기는 -l 로 줍니다.',
     "fallocate -l 48M /srv/new/db.img\nls -l /srv/new/db.img; du -k /srv/new/db.img\n\n# fallocate 는 0 을 쓰지 않고 파일시스템에 블록만 예약해 빠르다(ext4·XFS 지원). 지원하지 않는 파일시스템이면 dd 로 0 을 써야 한다",
     PREP,
     [chk('/srv/new/db.img 가 48MiB 다', '[ "$(stat -c %s /srv/new/db.img 2>/dev/null)" = 50331648 ]'),
      chk('블록이 실제로 모두 잡혀 있다', f'[ -f /srv/new/db.img ] && [ {blocks_bytes("/srv/new/db.img")} -ge 50331648 ]')])

# 4
b.nt('구멍을 살려 복사하기',
     f'`{V}/app.img` 는 겉보기 256MiB 지만 실제로는 2MiB 남짓 쓰는 이미지입니다. 이것을 `/srv/backup/app.img` 로 복사하되, 복사본도 구멍을 살려 실제 사용량이 4MiB 미만이 되게 하세요. 내용은 원본과 똑같아야 합니다.',
     'cp 에는 구멍을 어떻게 다룰지 정하는 옵션이 있습니다. 복사한 뒤 du 로 확인하세요.',
     f"cp --sparse=always {V}/app.img /srv/backup/app.img\ndu -k {V}/app.img /srv/backup/app.img\ncmp {V}/app.img /srv/backup/app.img && echo same\n\n# 요즘 cp 는 기본(auto)으로도 구멍을 찾아 살리지만, 파이프(cat·ssh)나 옛 도구를 거치면 구멍이 0 으로 채워진다. rsync 는 -S, tar 는 -S 를 준다",
     SRC,
     [chk('복사본이 원본과 같다', '[ -s /var/tmp/.lab_answer ] && [ "$(sha256sum /srv/backup/app.img 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('복사본의 실제 사용량이 4MiB 미만이다', f'[ -f /srv/backup/app.img ] && [ {blocks_bytes("/srv/backup/app.img")} -lt 4194304 ]')])

# 5
b.nt('0 으로 찬 곳을 구멍으로 바꾸기',
     f'`{V}/zeros.img` 는 32MiB 를 진짜로 쓰고 있지만 앞 1MiB 말고는 모두 0 입니다. 파일을 새로 만들지 말고 그 자리에서 0 인 부분을 구멍으로 바꿔 실제 사용량을 2MiB 미만으로 줄이세요. 내용(읽었을 때의 값)은 그대로여야 합니다.',
     'fallocate 에는 0 으로 찬 곳을 찾아 구멍을 뚫는 옵션이 있습니다. 옵션 목록(fallocate --help)을 보세요.',
     f"du -k {V}/zeros.img\nfallocate --dig-holes {V}/zeros.img\ndu -k {V}/zeros.img\n\n# 원본을 지키며 공간을 되찾는 방법이다. VM 이미지는 디스크에 discard='unmap' 을 켜고(virtio-scsi·virtio-blk) 게스트 안에서 fstrim 을 하면 지운 공간이 호스트에서도 구멍이 된다",
     ZERO,
     [chk('내용은 그대로다', '[ -s /var/tmp/.lab_answer ] && [ "$(sha256sum /srv/vm/zeros.img 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('같은 파일을 그 자리에서 고쳤다', '[ -s /var/tmp/.lab_inode ] && [ "$(stat -c %i /srv/vm/zeros.img 2>/dev/null)" = "$(cat /var/tmp/.lab_inode)" ]'),
      chk('실제 사용량이 2MiB 미만이다', f'[ {blocks_bytes("/srv/vm/zeros.img")} -lt 2097152 ]')])

b.choice('구멍 난 이미지가 위험해지는 때',
         '호스트 디스크 100GiB 에 겉보기 50GiB 짜리 희소 이미지 VM 을 세 대 올렸습니다. 지금은 실제로 30GiB 만 씁니다. 무엇을 조심해야 할까요?',
         '게스트는 자기 디스크가 50GiB 라고 믿습니다.',
         ['게스트들이 데이터를 채우면 호스트 디스크가 먼저 가득 차 VM 이 멈출 수 있다', '희소 이미지는 읽기 성능이 절반으로 떨어진다', '희소 이미지는 스냅샷을 만들 수 없다', '아무 문제 없다. 겉보기 크기는 의미가 없다'], 0,
         '희소 이미지는 공간을 나중에 쓰는 만큼 잡습니다. 겉보기 합계(150GiB)가 호스트 디스크(100GiB)보다 크면, 게스트들이 채워 가다 호스트가 먼저 가득 차 쓰기가 실패하고 VM 이 멈출 수 있습니다. 그래서 실제 사용량을 감시하거나 공간을 미리 잡습니다.')

b.fill('겉보기 크기로 보기',
       'du 로 파일의 실제 사용량이 아니라 ls -l 처럼 겉보기 크기를 보려 합니다. 빈칸을 고르세요.',
       '겉으로 보이는(apparent) 크기입니다.',
       'du -h {0} /srv/vm/app.img',
       ['--apparent-size', '--inodes', '--summarize', '--dereference'], [0],
       '`du --apparent-size` 는 블록 사용량 대신 파일 크기(겉보기)를 셉니다. 두 값을 비교하면 구멍이 얼마나 있는지 알 수 있습니다. `--inodes` 는 inode 수, `-s` 는 합계만, `-L` 은 링크를 따라갑니다.')

if __name__ == '__main__':
    preview(b)
