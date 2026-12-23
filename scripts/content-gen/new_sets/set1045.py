import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1045: 스토리지 단원 70 실습 — mke2fs 퀴즈 443(-t·-b·-m·-i·-N·-L) 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 27%(기준 29%). 진짜 명령 실습 우선.
# 마운트 없이 디렉터리 내용을 담은 ext4 이미지를 만든다(mke2fs -d). 배포용 데이터 이미지(정적 사이트·모델 파일·VM 의 데이터 디스크)를
#   빌드 서버에서 만들 때 쓰는 방식이다. 만들고, 뺄 것을 빼고, debugfs rdump 로 꺼내 원본과 비교하고, 예약 블록을 없애고,
#   resize2fs -M 으로 최소 크기로 줄여 파일도 자르고, read-only 기능을 켠다.
# 비교한 세트: 443(mke2fs 옵션 퀴즈), 578·1005(파일시스템 만들기·조정), 1022(debugfs 로 꺼내기·바꿔 넣기).
# 새 각도: 디렉터리에서 이미지 만들기(-d), 빌드 결과 검증(rdump + diff -r), 최소 크기로 줄여 배포 크기 줄이기, read-only 기능.

SRC = "/srv/site"
B = "/root/build"
SETUP = (f"rm -rf {SRC} {B} /root/check /tmp/*.txt /var/tmp/.lab_*; mkdir -p {SRC}/img {SRC}/css {SRC}/tmp {B} && cd {SRC} && "
         "printf '<h1>사내 위키</h1>\\n' > index.html && printf 'body{margin:0}\\n' > css/site.css && "
         "for i in 1 2 3; do head -c $(( $(od -An -N2 -tu2 /dev/urandom) * 4 + 50000 )) /dev/urandom > img/photo$i.png; done && "
         "head -c 6000000 /dev/urandom > tmp/build-cache.bin && printf 'debug=1\\n' > tmp/dev.env && "
         "printf '#!/bin/sh\\necho deploy\\n' > deploy.sh && chmod 755 deploy.sh && ln -s index.html home.html && cd /")

IMG1, IMG2 = f"{B}/site.img", f"{B}/site-clean.img"
def dfs(img, cmd):
    return f"debugfs -R \"{cmd}\" {img} 2>/dev/null"
def hdr(img, key):
    return f"$(dumpe2fs -h {img} 2>/dev/null | sed -n 's/^{key}: *//p')"

b = SetBuilder(1045, 'mke2fs -d 로 데이터 이미지 만들기: 디렉터리째 담기, 뺄 것 빼고 담기, 꺼내 원본과 비교, 예약 블록 없애기, 최소 크기로 줄이기, 읽기 전용 표시',
               '마운트하지 않고 디렉터리 내용을 그대로 담은 ext4 이미지를 mke2fs -d 로 만듭니다. 캐시를 빼고 담고, debugfs rdump 로 꺼내 원본과 비교하고, 예약 블록을 없애고, resize2fs -M 으로 최소 크기로 줄여 파일까지 자르고, read-only 기능을 켜 배포용 이미지를 완성합니다.',
               'linux', '스토리지', 70, 0, '📦',
               [{"title": "mke2fs(8): -d", "url": "https://man7.org/linux/man-pages/man8/mke2fs.8.html"}, {"title": "resize2fs(8)", "url": "https://man7.org/linux/man-pages/man8/resize2fs.8.html"}, {"title": "debugfs(8): rdump", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}], 1045)
b.use_case = '정적 파일이나 데이터를 이미지 하나로 묶어 VM·서버에 배포할 때, 마운트 없이 만들고 검증하고 크기를 줄일 수 있어요.'

INTRO = (f'`{SRC}` 는 사내 위키의 정적 파일입니다(`tmp/` 는 빌드 캐시라 배포하지 않습니다). 이것을 ext4 이미지 파일로 묶어 여러 서버에 배포하려 합니다. '
         f'이미지는 `{B}` 에 만들고, 마운트할 수 없으니 이미지 안은 `debugfs -R "ls -l 경로" 이미지` 로 봅니다.\n\n')

# 1
b.nt('디렉터리째 이미지에 담기',
     INTRO + f'`{SRC}` 전체를 담은 **64MiB ext4 이미지** `{IMG1}` 을 만드세요. 레이블은 `site` 입니다.',
     'truncate 로 64M 짜리 빈 파일을 만들고, mke2fs 의 -d 디렉터리 로 그 내용을 채운 파일시스템을 만듭니다. -L 은 레이블입니다.',
     f"truncate -s 64M {IMG1}\nmke2fs -t ext4 -L site -d {SRC} {IMG1}\ndebugfs -R 'ls -l /' {IMG1}\n\n# -d 는 일반 파일·디렉터리·심볼릭 링크와 권한·소유자를 그대로 옮긴다. 마운트하고 cp 하는 것과 결과는 같지만 root 권한이나 루프 장치가 필요 없어 빌드 서버·CI 에서 쓰기 좋다",
     SETUP,
     [chk('64MiB ext4 이미지이고 레이블이 site 다', f'[ $(stat -c %s {IMG1} 2>/dev/null) = 67108864 ] && [ "{hdr(IMG1, "Filesystem volume name")}" = site ]'),
      chk('원본의 파일이 들어 있다', f'{dfs(IMG1, "cat /index.html")} | grep -q 위키 && {dfs(IMG1, "ls /img")} | grep -q photo3.png && {dfs(IMG1, "ls /tmp")} | grep -q build-cache.bin')])

# 2
b.nt('뺄 것 빼고 담기',
     INTRO + f'빌드 캐시 `tmp/` 는 빼고 나머지만 담은 64MiB ext4 이미지 `{IMG2}`(레이블 `site`)를 만드세요. 원본 `{SRC}` 는 바꾸지 마세요.',
     'mke2fs -d 에는 뺄 것을 고르는 옵션이 없습니다. 담을 것만 임시 디렉터리에 복사해(cp -a 는 권한·링크를 그대로) 그 디렉터리를 -d 로 주세요.',
     f"rm -rf /tmp/stage && cp -a {SRC} /tmp/stage && rm -rf /tmp/stage/tmp\ntruncate -s 64M {IMG2}\nmke2fs -t ext4 -L site -d /tmp/stage {IMG2}\ndebugfs -R 'ls /' {IMG2}\n\n# tar --exclude 로 묶었다가 풀어도 된다. 비밀값(.env)이나 캐시가 이미지에 들어가면 이미지를 받는 모든 서버에 퍼지니, 담기 전에 무엇이 들어가는지 확인한다",
     SETUP,
     [chk('tmp 는 빠졌다', f'[ -s {IMG2} ] && {dfs(IMG2, "ls /")} | grep -q index.html && ! {dfs(IMG2, "ls /")} | tr -s " " "\\n" | grep -qx tmp'),
      chk('나머지는 다 들어 있다', f'{dfs(IMG2, "ls /img")} | grep -q photo1.png && {dfs(IMG2, "ls /css")} | grep -q site.css && {dfs(IMG2, "stat /home.html")} | grep -q "Type: symlink"'),
      chk('원본은 그대로다', f'[ -s {SRC}/tmp/build-cache.bin ] && [ -f {SRC}/tmp/dev.env ]')])

# 3
b.nt('꺼내서 원본과 비교하기',
     INTRO + f'배포 전에 이미지 내용이 원본과 같은지 확인하려 합니다. tmp/ 를 뺀 이미지 `{IMG2}` 를 만들고(2번처럼), 그 안의 내용을 통째로 `/root/check` 디렉터리에 꺼낸 뒤, '
     '원본(tmp 제외)과 비교한 `diff -r` 출력(다른 점)을 `/tmp/diff.txt` 에 쓰세요. lost+found 는 비교에서 빼세요. 다른 점이 없으면 빈 파일이어야 합니다.',
     "debugfs 의 rdump 경로 대상디렉터리 는 이미지 안 디렉터리를 통째로 꺼냅니다. diff -r 의 -x 이름 은 그 이름을 비교에서 뺍니다.",
     f"rm -rf /tmp/stage && cp -a {SRC} /tmp/stage && rm -rf /tmp/stage/tmp\ntruncate -s 64M {IMG2} && mke2fs -q -t ext4 -L site -d /tmp/stage {IMG2}\nmkdir -p /root/check && debugfs -R 'rdump / /root/check' {IMG2}\ndiff -r -x lost+found -x tmp {SRC} /root/check > /tmp/diff.txt\necho \"diff 종료 코드 $?\"; cat /tmp/diff.txt\n\n# rdump 는 이미지의 / 아래 항목을 /root/check 아래에 꺼낸다. 체크섬 목록(sha256sum)을 이미지와 함께 배포하면 받는 쪽도 같은 방법으로 검증할 수 있다",
     SETUP,
     [chk('이미지에서 꺼냈다', f'[ -f /root/check/index.html ] && [ -f /root/check/img/photo2.png ] && [ -d /root/check/lost+found ] && debugfs -R "stat /index.html" {IMG2} 2>/dev/null | grep -q "^Inode:" && ! debugfs -R "stat /tmp" {IMG2} 2>/dev/null | grep -q "^Inode:"'),
      chk('꺼낸 내용이 원본(tmp 제외)과 같다', f'diff -r -x lost+found -x tmp {SRC} /root/check >/dev/null 2>&1'),
      chk('비교 결과가 비어 있다', '[ -f /tmp/diff.txt ] && [ ! -s /tmp/diff.txt ]')])

# 4
b.nt('예약 블록 없애기',
     INTRO + f'ext4 는 기본으로 블록의 5% 를 root 용으로 남겨 둡니다. 읽기만 하는 데이터 이미지에는 필요 없습니다. `{IMG1}`(전체를 담은 이미지, 1번처럼)을 만들되 **예약 블록이 0** 이 되게 하세요. 레이블은 `site` 입니다.',
     'mke2fs 의 -m 은 예약 비율(%)입니다. 이미 만든 이미지라면 tune2fs -m 0 으로도 바꿀 수 있습니다. dumpe2fs -h 의 Reserved block count 로 확인하세요.',
     f"truncate -s 64M {IMG1}\nmke2fs -t ext4 -L site -m 0 -d {SRC} {IMG1}\ndumpe2fs -h {IMG1} | grep -i 'reserved block count'\n\n# 예약 블록은 디스크가 가득 차도 root 의 데몬과 관리자가 일할 공간이자 조각 모음 여유다. 루트 파일시스템이나 로그 디스크에서는 남겨 두고, 큰 데이터 디스크·읽기 전용 이미지에서는 줄인다",
     SETUP,
     [chk('예약 블록이 0 이다', f'[ "{hdr(IMG1, "Reserved block count")}" = 0 ]'),
      chk('레이블이 site 이고 내용이 들어 있다', f'[ "{hdr(IMG1, "Filesystem volume name")}" = site ] && {dfs(IMG1, "cat /index.html")} | grep -q 위키')])

# 5
b.nt('최소 크기로 줄이기',
     INTRO + f'64MiB 는 너무 큽니다. `{IMG2}`(tmp 제외, 2번처럼)를 만든 뒤 **파일시스템을 가능한 최소 크기로 줄이고**, 이미지 **파일도 파일시스템 크기에 맞게 잘라** 배포 크기를 줄이세요. 줄인 뒤 점검(e2fsck -fn)이 깨끗해야 합니다.',
     'resize2fs -M 은 최소 크기로 줄입니다(먼저 e2fsck -f 로 점검해야 합니다). 줄인 뒤 dumpe2fs -h 의 Block count × Block size 가 파일시스템 크기이니 truncate -s 로 파일을 그 크기로 자르세요.',
     f"rm -rf /tmp/stage && cp -a {SRC} /tmp/stage && rm -rf /tmp/stage/tmp\ntruncate -s 64M {IMG2} && mke2fs -q -t ext4 -L site -d /tmp/stage {IMG2}\ne2fsck -f -y {IMG2}\nresize2fs -M {IMG2}\nbc=$(dumpe2fs -h {IMG2} 2>/dev/null | sed -n 's/^Block count: *//p'); bs=$(dumpe2fs -h {IMG2} 2>/dev/null | sed -n 's/^Block size: *//p')\ntruncate -s $((bc * bs)) {IMG2}\nls -l {IMG2}; e2fsck -fn {IMG2}\n\n# 받는 쪽에서는 디스크(또는 LV)에 dd 로 쓴 뒤 resize2fs 로 장치 크기만큼 다시 늘린다. 파일시스템보다 파일을 먼저 자르면 끝부분 데이터가 사라지니 순서가 중요하다",
     SETUP,
     [chk('파일 크기가 파일시스템 크기와 같고 64MiB 보다 훨씬 작다', f'bc={hdr(IMG2, "Block count")}; bs={hdr(IMG2, "Block size")}; [ -n "$bc" ] && [ $(stat -c %s {IMG2}) = $((bc * bs)) ] && [ $((bc * bs)) -lt 33554432 ]'),
      chk('점검이 깨끗하고 내용이 남아 있다', f'e2fsck -fn {IMG2} >/dev/null 2>&1 && {dfs(IMG2, "ls /img")} | grep -q photo3.png')])

# 6
b.nt('읽기 전용으로 표시하기',
     INTRO + f'배포한 이미지를 서버가 실수로 쓰지 못하게 하려 합니다. `{IMG2}`(tmp 제외, 2번처럼)를 만들고 ext4 의 **read-only 기능**을 켜세요. 이 기능이 켜진 파일시스템은 커널이 읽기 전용으로만 마운트합니다.',
     'tune2fs -O 기능이름 으로 파일시스템 기능을 켭니다. dumpe2fs -h 의 Filesystem features 줄로 확인하세요.',
     f"rm -rf /tmp/stage && cp -a {SRC} /tmp/stage && rm -rf /tmp/stage/tmp\ntruncate -s 64M {IMG2} && mke2fs -q -t ext4 -L site -d /tmp/stage {IMG2}\ntune2fs -O read-only {IMG2}\ndumpe2fs -h {IMG2} | grep features\n\n# mount -o ro 는 마운트할 때의 선택이라 잊으면 쓸 수 있다. read-only 기능은 파일시스템에 적혀 있어 rw 로 마운트하려 해도 거부된다. 고치려면 tune2fs -O ^read-only 로 끈다",
     SETUP,
     [chk('read-only 기능이 켜져 있다', f'dumpe2fs -h {IMG2} 2>/dev/null | grep "^Filesystem features" | tr -s " " "\\n" | grep -qx read-only'),
      chk('tmp 는 빠지고 내용은 들어 있다', f'{dfs(IMG2, "ls /")} | grep -q index.html && ! {dfs(IMG2, "ls /")} | tr -s " " "\\n" | grep -qx tmp')])

b.choice('resize2fs -M 과 truncate 순서',
         '데이터 이미지 파일을 작게 만들려 합니다. 어떤 순서가 맞을까요?',
         '파일 끝을 잘랐을 때 그 자리에 무엇이 있었는지 떠올려 보세요.',
         ['e2fsck -f, resize2fs -M, 그다음 truncate', 'truncate, 그다음 resize2fs -M', 'truncate, 그다음 e2fsck -y', 'resize2fs -M 만 하면 파일도 준다'], 0,
         'resize2fs -M 은 데이터를 앞쪽으로 옮기고 파일시스템 크기를 줄이지만 이미지 파일 길이는 그대로 둡니다. 그래서 줄인 뒤 truncate 로 파일을 파일시스템 크기에 맞춰 자릅니다. 먼저 자르면 끝부분의 데이터와 메타데이터를 잃습니다. resize2fs 는 줄이기 전에 e2fsck -f 로 점검된 상태를 요구합니다.')

b.fill('디렉터리에서 이미지 채우기',
       '/srv/site 의 내용을 담은 ext4 를 site.img 에 만들려 합니다. 빈칸을 고르세요.',
       '디렉터리를 주는 mke2fs 옵션입니다.',
       "mke2fs -t ext4 {0} /srv/site site.img",
       ['-d', '-D', '-L', '-E'], [0],
       '`-d 디렉터리` 는 그 내용을 새 파일시스템에 채웁니다. `-L` 은 레이블, `-E` 는 확장 옵션(offset 등), `-D` 는 direct I/O 로 쓰는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# tmp 를 뺀 복사본으로 이미지를 만든다(2번과 같다)
rm -rf /tmp/stage
cp -a /srv/site /tmp/stage
rm -rf /tmp/stage/tmp
truncate -s 64M /root/build/site-clean.img
mke2fs -t ext4 -L site -d /tmp/stage /root/build/site-clean.img

# 점검한 뒤 최소 크기로 줄인다. 마지막 줄에 줄어든 블록 수가 나온다
e2fsck -f /root/build/site-clean.img
resize2fs -M /root/build/site-clean.img

# 파일을 블록 수 x 블록 크기(4k = 4096)로 자른다
truncate -s $((2202 * 4096)) /root/build/site-clean.img
e2fsck -fn /root/build/site-clean.img

# 받는 쪽에서는 디스크(또는 LV)에 dd 로 쓴 뒤 resize2fs 로 장치 크기만큼 다시 늘린다. 파일시스템보다 파일을 먼저 자르면 끝부분 데이터가 사라지니 순서가 중요하다''',
})

if __name__ == '__main__':
    preview(b)
