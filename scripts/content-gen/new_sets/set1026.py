import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1026: 스토리지 단원 21 쉬운 실습 — 실습 581(tar 백업·복원) 바로 뒤, 실습 598 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 낮다. 코디네이터 경유 방침: 진짜 명령 실습 우선, 미들웨어는 다른 스레드가 맡고 이 스레드는 스토리지·가상화.
#   번호: 1026~1039 는 이 스레드, 1040~1059 는 미들웨어 공개 준비 스레드(2026-12-04 나눔).
# 샌드박스 linux: 마운트는 못 하지만 dd·gzip·split·sha256sum·blkid·e2fsck·debugfs 는 이미지 파일에 진짜로 돈다(2026-12-04 컨테이너에서 확인:
#   앞 4KiB 를 0 으로 덮으면 blkid 가 못 알아보고, 백업해 둔 앞부분을 dd conv=notrunc 로 다시 쓰면 원래 UUID 로 돌아온다).
# 비교한 세트: 581(tar 전체·증분·체크섬·부분 복원), 1006(wipefs 백업으로 시그니처 되살리기), 1021(희소 파일), 1022(debugfs).
# 새 각도: 블록 이미지 단위 백업(dd | gzip)과 검증, 망가진 앞부분만 dd 로 되돌리기, 크기 제한 매체에 나눠 담기(split)와 합쳐 검증,
#   gzip -t 와 체크섬으로 쓸 수 없는 백업 가려내기, 디스크 이미지에서 섹터 위치로 파티션 하나만 꺼내기(skip·count).

D = "/srv/disks"
B = "/backup"
R = "/restore"
PREP = f"rm -rf {D} {B} {R} /tmp/src /tmp/*.txt /var/tmp/.lab_answer /var/tmp/.lab_gz_sums; mkdir -p {D} {B} {R} /tmp/src/etc"
# 내용이 매번 달라지게 무작위 파일을 넣은 ext4 이미지
def mkfs(path, mb, extra=""):
    return (f"head -c $(( $(od -An -N2 -tu2 /dev/urandom) % 2000 + 500 ))K /dev/urandom > /tmp/src/etc/blob.bin; echo 'listen=8080' > /tmp/src/etc/app.conf; "
            f"truncate -s {mb}M {path}; mke2fs -q -t ext4 {extra} -d /tmp/src {path}")

S1 = PREP + "; " + mkfs(f"{D}/app.img", 24) + "; rm -rf /tmp/src"
S2 = (PREP + "; " + mkfs(f"{D}/app.img", 24) + "; rm -rf /tmp/src; "
      f"dd if={D}/app.img of={B}/app-head.bin bs=1M count=1 status=none; blkid -s UUID -o value {D}/app.img > /var/tmp/.lab_answer; "
      f"sha256sum {D}/app.img | cut -d' ' -f1 >> /var/tmp/.lab_answer; dd if=/dev/zero of={D}/app.img bs=4096 count=1 conv=notrunc status=none")
S3 = PREP + "; " + mkfs(f"{D}/app.img", 24) + f"; rm -rf /tmp/src; sha256sum {D}/app.img | cut -d' ' -f1 > /var/tmp/.lab_answer"
# 백업 네 개 중 하나는 gzip 이 끝에서 잘렸고, 하나는 체크섬을 뜬 뒤 이미지가 바뀌었다
S4 = (PREP + "; set -- $(awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) 'BEGIN{srand(s); p=int(rand()*4); q=(p+1+int(rand()*3))%4; print p, q}'); "
      "i=0; for n in web db log mail; do "
      + mkfs(f"/tmp/$n.img", 8) + f"; (cd /tmp && sha256sum $n.img) >> {B}/SHA256SUMS; "
      f"if [ $i = $2 ]; then printf 'CORRUPT-BLOCK-%s' $n | dd of=/tmp/$n.img bs=1 seek=2000000 conv=notrunc status=none; echo $n.img.gz >> /var/tmp/.lab_answer; fi; "
      f"gzip -c /tmp/$n.img > {B}/$n.img.gz; rm -f /tmp/$n.img; "
      f"if [ $i = $1 ]; then s=$(stat -c %s {B}/$n.img.gz); truncate -s $(( s * 2 / 3 )) {B}/$n.img.gz; echo $n.img.gz >> /var/tmp/.lab_answer; fi; "
      "i=$((i+1)); done; rm -rf /tmp/src; sort -o /var/tmp/.lab_answer /var/tmp/.lab_answer; "
      f"(cd {B} && sha256sum *.img.gz) > /var/tmp/.lab_gz_sums")
# 디스크 이미지 안 무작위 위치의 파티션
S5 = (PREP + "; st=$(( ($(od -An -N1 -tu1 /dev/urandom) % 8 + 1) * 2048 )); sz=$(( ($(od -An -N1 -tu1 /dev/urandom) % 3 + 2) * 16384 )); "
      + mkfs("/tmp/p.img", "$(( sz / 2048 ))", "-L DATA") + "; rm -rf /tmp/src; "
      f"truncate -s 120M {D}/disk.img; dd if=/tmp/p.img of={D}/disk.img bs=512 seek=$st conv=notrunc status=none; "
      f"sha256sum /tmp/p.img | cut -d' ' -f1 > /var/tmp/.lab_answer; rm -f /tmp/p.img; "
      f"printf 'label: dos\\nunit: sectors\\nsector-size: 512\\n\\n{D}/disk.img1 : start= %8d, size= %8d, type=83\\n' $st $sz > {D}/disk.layout")

b = SetBuilder(1026, '디스크 이미지 백업과 복원 손연습: dd 와 gzip 으로 뜨고 검증하기, 망가진 앞부분만 되돌리기, 나눠 담고 합치기, 쓸 수 없는 백업 가려내기, 파티션 하나만 꺼내기',
               '파일 단위(tar)가 아닌 블록 이미지 단위 백업을 dd·gzip·split·sha256sum 으로 진짜로 해 봅니다. 디스크 대신 이미지 파일을 씁니다.',
               'linux', '스토리지', 21, 0, '💽',
               [{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"}], 1026)
b.use_case = 'VM 디스크나 장비 디스크를 통째로 보관할 때, 파티션 테이블이나 슈퍼블록이 망가졌을 때, 크기 제한이 있는 매체로 큰 이미지를 옮길 때 써요.'

# 1
b.nt('이미지를 압축해 뜨고 체크섬 남기기',
     f'`{D}/app.img` 는 마운트되지 않은 데이터 디스크입니다. 통째로 읽어 gzip 으로 압축한 백업을 `{B}/app.img.gz` 로 만들고, 원본 이미지의 SHA-256 을 `sha256sum` 출력 형식 그대로 `{B}/app.img.sha256` 에 남기세요.',
     'dd 로 읽은 내용을 파이프로 gzip 에 넘기면 중간 파일 없이 압축됩니다. 체크섬은 압축 전 원본 기준입니다.',
     f"dd if={D}/app.img bs=4M status=progress | gzip -c > {B}/app.img.gz\n(cd {D} && sha256sum app.img) > {B}/app.img.sha256\nzcat {B}/app.img.gz | sha256sum\ncat {B}/app.img.sha256\n\n# 실제 디스크는 if=/dev/sdb 처럼 장치를 읽는다. 쓰는 중인 파일시스템을 뜨면 일관성이 깨지니 언마운트하거나 스냅샷에서 뜬다",
     S1,
     [chk('압축 백업을 풀면 원본과 같다', f'[ "$(zcat {B}/app.img.gz 2>/dev/null | sha256sum | cut -d" " -f1)" = "$(sha256sum {D}/app.img | cut -d" " -f1)" ]'),
      chk('체크섬 파일이 원본 해시를 담고 있다', f'[ "$(cut -d" " -f1 {B}/app.img.sha256 2>/dev/null)" = "$(sha256sum {D}/app.img | cut -d" " -f1)" ]'),
      chk('백업이 원본보다 작다', f'[ $(stat -c %s {B}/app.img.gz) -lt $(stat -c %s {D}/app.img) ]')])

# 2
b.nt('망가진 앞부분만 되돌리기',
     f'누군가 `{D}/app.img` 의 맨 앞 4KiB 를 0 으로 덮어 써서 `blkid` 가 아무것도 알아보지 못합니다. 다행히 작업 전에 앞 1MiB 를 `{B}/app-head.bin` 으로 떠 두었고, 그 뒤로 이 디스크에 쓴 것은 없습니다. 이미지 크기와 나머지 내용은 그대로 둔 채 앞부분만 되돌려, 원래 UUID 의 ext4 로 보이고 점검도 깨끗하게 하세요.',
     'dd 는 기본으로 출력 파일을 쓴 데까지 잘라 버립니다. 이미 있는 파일의 일부만 덮어쓰려면 잘라 내지 않게 하는 conv 옵션이 필요합니다.',
     f"blkid {D}/app.img; echo $?\nls -l {D}/app.img\ndd if={B}/app-head.bin of={D}/app.img bs=4096 count=1 conv=notrunc\nls -l {D}/app.img\nblkid {D}/app.img\ne2fsck -fn {D}/app.img\n\n# conv=notrunc 를 빼면 이미지가 4KiB 로 잘려 나머지 데이터를 잃는다. 앞 1MiB 에는 파티션 테이블(MBR·GPT)과 ext 슈퍼블록이 들어 있어 큰 작업 전에 떠 두면 좋다",
     S2,
     [chk('이미지 크기가 그대로다', f'[ $(stat -c %s {D}/app.img) = $((24*1024*1024)) ]'),
      chk('원래 UUID 의 ext4 로 보인다', f'[ "$(blkid -p -s UUID -o value {D}/app.img)" = "$(sed -n 1p /var/tmp/.lab_answer)" ] && [ "$(blkid -p -s TYPE -o value {D}/app.img)" = ext4 ]'),
      chk('내용이 망가지기 전과 같다', f'[ "$(sha256sum {D}/app.img | cut -d" " -f1)" = "$(sed -n 2p /var/tmp/.lab_answer)" ] && e2fsck -fn {D}/app.img >/dev/null 2>&1')])

# 3
b.nt('나눠 담고 다시 합쳐 검증하기',
     f'`{D}/app.img`(24MiB)를 한 파일이 10MiB 를 넘을 수 없는 매체로 옮겨야 합니다. 이미지를 10MiB 이하 조각으로 나눠 `{B}/parts/` 에 `app.img.part.` 로 시작하는 이름으로 두세요. 그다음 옮긴 쪽이라고 생각하고 조각을 합쳐 `{R}/app.img` 를 만든 뒤 원본과 같은지 확인하세요.',
     'split 은 크기(-b)와 이름 앞부분을 받아 aa·ab·ac 순으로 조각을 만듭니다. 그 이름 순서대로 cat 하면 원래 파일이 됩니다.',
     f"mkdir -p {B}/parts\nsplit -b 10M {D}/app.img {B}/parts/app.img.part.\nls -l {B}/parts\n(cd {D} && sha256sum app.img) > {B}/parts/app.img.sha256\ncat {B}/parts/app.img.part.* > {R}/app.img\n(cd {R} && sha256sum -c {B}/parts/app.img.sha256)\n\n# 조각과 함께 체크섬 파일도 옮겨야 받는 쪽에서 sha256sum -c 로 검증할 수 있다. 조각 이름의 순서가 곧 합칠 순서다",
     S3,
     [chk('조각이 여러 개이고 모두 10MiB 이하다', f'n=$(ls {B}/parts/app.img.part.* 2>/dev/null | wc -l); [ $n -ge 3 ] && ! find {B}/parts -name "app.img.part.*" -size +10240k | grep -q .'),
      chk('조각을 이름 순서로 합치면 원본이다', f'[ "$(cat {B}/parts/app.img.part.* | sha256sum | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('옮긴 쪽 이미지가 원본과 같다', f'[ "$(sha256sum {R}/app.img 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 4
b.nt('쓸 수 없는 백업 가려내기',
     f'`{B}` 에 디스크 네 개의 압축 백업(`*.img.gz`)과, 백업할 때 원본 이미지로 뜬 체크섬 목록 `{B}/SHA256SUMS` 가 있습니다. 복원 훈련 전에 점검해 보니 몇 개가 문제라고 합니다. 압축 파일이 깨졌거나, 풀리기는 하지만 내용이 체크섬과 다른 백업의 파일 이름(예: `web.img.gz`)을 한 줄에 하나씩 `/tmp/bad.txt` 에 적으세요. 백업 파일은 고치거나 지우지 않습니다.',
     'gzip -t 는 풀지 않고 압축 파일이 온전한지 검사합니다. 내용 비교는 zcat 으로 풀어 sha256sum 한 값을 SHA256SUMS 의 같은 이름 줄과 맞춰 봅니다.',
     f"cd {B}\nfor f in *.img.gz; do\n  n=${{f%.gz}}\n  if ! gzip -t \"$f\" 2>/dev/null; then echo \"$f\" >> /tmp/bad.txt; continue; fi\n  h=$(zcat \"$f\" | sha256sum | cut -d' ' -f1)\n  grep -q \"^$h  $n$\" SHA256SUMS || echo \"$f\" >> /tmp/bad.txt\ndone\ncat /tmp/bad.txt\n\n# 백업은 복원해 봐야 쓸 수 있는지 안다. 적어도 압축 검사와 체크섬 비교는 정기적으로 돌린다",
     S4,
     [chk('문제 있는 백업을 모두, 그것만 적었다', f'[ -s /tmp/bad.txt ] && [ "$(xargs -n1 basename < /tmp/bad.txt | sort -u)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('백업 파일이 그대로 남아 있다', f'[ $(ls {B}/*.img.gz | wc -l) = 4 ] && (cd {B} && sha256sum -c --quiet /var/tmp/.lab_gz_sums >/dev/null 2>&1)')])

# 5
b.nt('디스크 이미지에서 파티션 하나만 꺼내기',
     f'`{D}/disk.img` 는 파티션 하나가 든 디스크 이미지이고, 파티션 위치는 `{D}/disk.layout`(sfdisk --dump 형식, 단위는 512바이트 섹터)에 있습니다. 그 파티션만 정확히 꺼내 `{R}/data.img` 로 만드세요. 꺼낸 이미지는 그 자체로 ext4 파일시스템이어야 합니다.',
     'dd 의 skip 은 입력에서 건너뛸 블록 수, count 는 복사할 블록 수입니다. 블록 크기(bs)를 섹터 크기와 맞추면 layout 의 숫자를 그대로 쓸 수 있습니다.',
     f"cat {D}/disk.layout\nst=$(awk -F'[=,]' '/start=/{{gsub(/ /,\"\"); print $2}}' {D}/disk.layout)\nsz=$(awk -F'[=,]' '/size=/{{gsub(/ /,\"\"); print $4}}' {D}/disk.layout)\ndd if={D}/disk.img of={R}/data.img bs=512 skip=$st count=$sz\nblkid {R}/data.img\ne2fsck -fn {R}/data.img\n\n# 실제 장비에서는 losetup -P 나 kpartx 로 파티션을 장치로 보이게 할 수 있지만, 권한이 없거나 다른 곳으로 옮길 때는 dd 의 skip·count 로 잘라 낸다",
     S5,
     [chk('크기가 파티션 크기와 같다', f'sz=$(sed -n "s/.*size= *\\([0-9]*\\).*/\\1/p" {D}/disk.layout); [ "$(stat -c %s {R}/data.img 2>/dev/null)" = $((sz*512)) ]'),
      chk('ext4 로 보이고 점검이 깨끗하다', f'[ "$(blkid -p -s TYPE -o value {R}/data.img 2>/dev/null)" = ext4 ] && e2fsck -fn {R}/data.img >/dev/null 2>&1'),
      chk('파티션 내용과 똑같다', f'[ "$(sha256sum {R}/data.img | cut -d" " -f1)" = "$(cat /var/tmp/.lab_answer)" ]')])

b.choice('dd 로 기존 파일 일부만 덮어쓸 때',
         '`dd if=head.bin of=disk.img bs=4096 count=1` 을 실행했더니 24MiB 이던 disk.img 가 4KiB 가 되었습니다. 무엇이 빠졌을까요?',
         '출력 파일을 어떻게 여는지에 관한 옵션입니다.',
         ['conv=notrunc', 'conv=sync', 'oflag=direct', 'status=progress'], 0,
         'dd 는 일반 파일에 쓸 때 기본으로 쓴 끝에서 파일을 잘라 냅니다. `conv=notrunc` 를 주면 잘라 내지 않고 그 자리만 덮어씁니다. 장치 파일(/dev/sdb)은 잘리지 않지만, 이미지 파일을 다룰 때는 꼭 챙겨야 합니다. `conv=sync` 는 모자란 입력 블록을 0 으로 채우는 옵션입니다.')

b.fill('디스크 이미지에서 2048 섹터부터 꺼내기',
       '섹터 2048 에서 시작해 크기 409600 섹터인 파티션을 이미지에서 꺼내려 합니다. 빈칸을 고르세요.',
       '입력 쪽에서 건너뛰는 옵션과 복사할 양을 정하는 옵션입니다.',
       'dd if=disk.img of=part1.img bs=512 {0}=2048 {1}=409600',
       ['skip', 'count', 'seek', 'ibs'], [0, 1],
       '`skip` 은 입력에서 건너뛸 블록 수, `count` 는 복사할 블록 수입니다. `seek` 은 출력 쪽에서 건너뛰는 것이라, 거꾸로 파티션 자리에 이미지를 써 넣을 때 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 파티션의 start 와 size 를 본다. 단위는 512바이트 섹터다
cat /srv/disks/disk.layout

# 블록 크기를 512 로 맞추면 start 를 skip 에, size 를 count 에 그대로 쓸 수 있다
dd if=/srv/disks/disk.img of=/restore/data.img bs=512 skip=6144 count=32768

# ext4 로 보이고 점검이 깨끗하면 제대로 꺼낸 것이다
blkid /restore/data.img
e2fsck -fn /restore/data.img

# 실제 장비에서는 losetup -P 나 kpartx 로 파티션을 장치로 보이게 할 수 있지만, 권한이 없거나 다른 곳으로 옮길 때는 dd 의 skip·count 로 잘라 낸다''',
})

if __name__ == '__main__':
    preview(b)
