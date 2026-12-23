import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1376: 스토리지 단원 70 쉬운 실습 — 퀴즈 446(blkid 로 장치 식별하기) 바로 뒤, 실습 1044 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지는 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 퀴즈 446 에서 배운 -o export·-o value·-s·-t 토큰 검색·-p·종료 코드 2 와 8 을 손으로 해 본다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations 를 blkid -o export, blkid -t, -o device, ambivalent, AMBIVALENT, 종료 코드 2·8,
#   "서명이 두", "모호", "빈 디스크" 로 grep):
#   blkid -p -s TYPE/UUID/LABEL -o value 로 값 하나 읽기는 578·579·1026·1027·1044·1049·1126·1133·1138·1148·1258·1271·1282 에 많다(-O 오프셋은 1044 등).
#   534 는 blkid -p 의 PTTYPE 비교, 1006·1282(단원 71)는 wipefs 로 서명을 읽고 지운다. 1020 은 blkid 캐시로 fstab 의 LABEL= 을 푼다.
#   -s 여러 개일 때 -o value 의 줄 순서(태그마다 따로 읽어 고치기), -t 토큰으로 이미지 고르기(-o device), 종료 코드 2(아무 서명 없음)와
#   8(-p 의 ambivalent result) 으로 디스크 가리기는 어느 실습에도 없었다. 1282:5 의 -o export 는 오프셋 위치의 값을 읽는 데 한 번 쓴 것뿐이다.
#   같은 회차 형제 세트: 1377(findmnt), 1378(fsck -A·fstab) — blkid 는 쓰지 않는다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2 의 blkid, e2fsprogs, xfsprogs, sfdisk). 마운트는 못 하므로 이미지 파일에 mke2fs·mkfs.xfs·mkswap·sfdisk 로 서명을 만든다.
#   python3 는 쓰지 않는다(setup 은 bash 스크립트). 기대값은 /var/tmp/.lab_b* (학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 확인한 동작(2026-12-22 컨테이너): 서명이 없는 파일은 blkid·blkid -p 모두 출력 없이 종료 코드 2. xfs 로 만든 파일의 1024~2047 바이트에 ext 슈퍼블록을 덮으면
#   blkid 는 출력 없이 2, blkid -p 는 "ambivalent result" 와 함께 8, blkid -p -o udev 는 ID_FS_AMBIVALENT=filesystem:xfs filesystem:ext4:1.0 을 낸다.
#   (swap 서명을 ext4·xfs 와 겹쳐도 모호하다고 하지 않아 쓰지 않았다.) GPT 만 있는 파일은 blkid 도 PTTYPE 을 보이고 0.
#   -o value -s TYPE -s UUID 는 -s 순서가 아니라 탐색 순서(LABEL, UUID, …, TYPE)로 줄을 낸다. -t LABEL=값 은 정확히 같은 값만 고르고 없으면 2.
#   blkid -o export 는 레이블의 공백만 \ 로 이스케이프하고 ; 는 그대로 내서, 레이블이 x;id 인 이미지를 eval 하면 id 가 실행된다(리뷰 지적, 컨테이너에서 재현). 그래서 1번은 eval 을 쓰지 않는다.
#   블록 장치가 아닌 이미지 파일도 blkid 캐시에 오르지만 내용이 바뀌면 다시 읽는다(tune2fs -L 뒤 -t 로 확인).

B = '/srv/blk'
PREP = f'set -e\nrm -rf {B} /var/tmp/.lab_b*; mkdir -p {B}\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body):
    return put('/var/tmp/.s.sh', PREP + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# 이미지 만들기 도우미(bash). mk 종류 파일 [레이블]
MK = r'''
mk() {
  truncate -s 16M "$2"; chmod 600 "$2"
  case $1 in
    ext2|ext3|ext4) if [ -n "$3" ]; then mke2fs -q -F -t $1 -L "$3" "$2"; else mke2fs -q -F -t $1 "$2"; fi ;;
    xfs) if [ -n "$3" ]; then mkfs.xfs -q -f -L "$3" "$2"; else mkfs.xfs -q -f "$2"; fi ;;
    swap) if [ -n "$3" ]; then mkswap -L "$3" "$2" >/dev/null 2>&1; else mkswap "$2" >/dev/null 2>&1; fi ;;
    gpt) echo 'label: gpt' | sfdisk -q "$2" ;;
    blank) : ;;
    amb-*) mkfs.xfs -q -f "$2"; t=/var/tmp/.amb.$$; truncate -s 16M $t; mke2fs -q -F -t ${1#amb-} $t
           dd if=$t of="$2" bs=1024 skip=1 seek=1 count=1 conv=notrunc 2>/dev/null; rm -f $t ;;
  esac
}
'''

b = SetBuilder(1376, 'blkid 손연습: 태그마다 값 읽기, 레이블·UUID 로 이미지 고르기, 빈 디스크 가리기, 서명이 둘인 디스크',
               'blkid 퀴즈에서 본 출력 형식·토큰 검색·저수준 탐색·종료 코드를 디스크 이미지 파일에 직접 써 봅니다. 줄이 밀리는 목록 스크립트를 고치고, '
               '레이블과 UUID 로 이미지를 고르고, 포맷해도 되는 빈 디스크와 blkid 가 아무것도 보여 주지 않는 "서명이 둘인" 디스크를 가립니다.',
               'linux', '스토리지', 70, 0, '🏷️',
               [{"title": "blkid(8)", "url": "https://man7.org/linux/man-pages/man8/blkid.8.html"},
                {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}], 1376)
b.use_case = '새로 붙은 디스크가 비어 있는지, 어떤 디스크가 fstab 의 UUID·레이블과 맞는지를 blkid 로 빠르게 가리고, 스크립트에서 blkid 출력을 안전하게 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 -o export
INV = '''#!/bin/bash
# 디스크 이미지마다 한 줄: 파일이름 종류 UUID 레이블 (값이 없으면 -)
for f in "$@"; do
  vals=$(blkid -o value -s TYPE -s UUID -s LABEL "$f")
  type=$(echo "$vals" | sed -n 1p)
  uuid=$(echo "$vals" | sed -n 2p)
  label=$(echo "$vals" | sed -n 3p)
  echo "$(basename "$f") ${type:--} ${uuid:--} ${label:--}"
done
'''
S1 = setup(MK + f'''mkdir -p {B}/img
mk ext4 {B}/img/app.img app$RANDOM; mk xfs {B}/img/logs.img; mk swap {B}/img/swap.img sw$RANDOM; mk blank {B}/img/new.img
''' + put(f'{B}/inventory.sh', INV) + f'\nchmod +x {B}/inventory.sh\n')

CK1 = ('d=/var/tmp/.g1; rm -rf $d; mkdir -p $d; n=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); '
       'for f in b e s w x; do truncate -s 16M $d/$f$n.img; done; chmod 600 $d/*; '
       'mke2fs -q -t ext2 $d/b$n.img && mkswap -L sw$n $d/s$n.img >/dev/null 2>&1 && mke2fs -q -t ext4 -L web$n $d/w$n.img && mkfs.xfs -q $d/x$n.img && '
       'exp=$(for f in $d/*.img; do t=$(blkid -p -s TYPE -o value $f); u=$(blkid -p -s UUID -o value $f); l=$(blkid -p -s LABEL -o value $f); '
       'echo "${f##*/} ${t:--} ${u:--} ${l:--}"; done); '
       f'got=$(cd /tmp && timeout 10 bash {B}/inventory.sh $d/*.img 2>/dev/null | awk \'{{$1=$1; print}}\'); rm -rf $d; [ -n "$exp" ] && [ "$got" = "$exp" ]')
b.nt('줄이 밀리는 디스크 목록 스크립트 고치기',
     f'`{B}/inventory.sh` 는 인자로 받은 디스크 이미지마다 `파일이름 종류 UUID 레이블` 을 한 줄씩 찍는 스크립트입니다(값이 없으면 `-`). '
     f'그런데 `bash {B}/inventory.sh {B}/img/*.img` 로 돌려 보면 종류 칸에 UUID 가 들어가거나 레이블 자리에 종류가 들어가는 등 줄마다 칸이 밀립니다.\n\n'
     '스크립트를 고쳐, 어떤 이미지를 주어도 칸이 맞게 하세요. 아무 서명도 없는 이미지는 `파일이름 - - -` 입니다. '
     '채점은 레이블이 있는 것·없는 것·스왑·빈 이미지를 새로 만들어 한 번에 넘겨 보고, 칸 사이 공백 수는 따지지 않습니다.',
     '`-o value` 는 값만 한 줄씩 내는데, 그 순서는 `-s` 를 준 순서가 아니고, 없는 값은 줄 자체가 빠집니다. 줄 위치에 기대지 않고 값마다 어느 태그인지 알 수 있게 읽는 방법을 찾아보세요. '
     '`blkid -o export` 출력을 `eval` 로 셸 변수로 바꾸는 방법은 쓰지 마세요. 레이블에 `;` 같은 글자가 있으면 명령으로 실행될 수 있습니다.',
     f"blkid -o value -s TYPE -s UUID -s LABEL {B}/img/app.img   # 줄 순서가 -s 순서가 아니다\n"
     f"blkid -o export {B}/img/app.img\n"
     f"cat > {B}/inventory.sh <<'EOF'\n"
     "#!/bin/bash\n"
     "# 디스크 이미지마다 한 줄: 파일이름 종류 UUID 레이블 (값이 없으면 -)\n"
     "for f in \"$@\"; do\n"
     "  type=$(blkid -s TYPE -o value \"$f\")     # 태그마다 따로 물으면 줄 순서에 기대지 않는다\n"
     "  uuid=$(blkid -s UUID -o value \"$f\")\n"
     "  label=$(blkid -s LABEL -o value \"$f\")\n"
     "  echo \"$(basename \"$f\") ${type:--} ${uuid:--} ${label:--}\"\n"
     "done\n"
     "EOF\n"
     f"bash {B}/inventory.sh {B}/img/*.img\n\n"
     "# 한 번에 읽고 싶으면 blkid -o export 출력을 while IFS='=' read -r k v 로 이름과 값으로 나눠 case 로 고른다(값의 공백은 앞에 \\ 가 붙어 온다)\n"
     "# blkid -o export 를 eval 하지 않는다: 공백은 \\ 로 이스케이프하지만 ; 같은 글자는 그대로 내서, 레이블이 x;id 이면 id 가 실행된다",
     S1,
     [chk('새 이미지들로 돌린 결과의 칸이 모두 맞다', CK1),
      chk('스크립트가 blkid 로 값을 읽는다', f'grep -v "^[[:space:]]*#" {B}/inventory.sh | grep -q blkid')])

# ---------------------------------------------------------------- 2 -t LABEL / TYPE
S2 = setup(MK + f'''mkdir -p {B}/disks
W=$(shuf -n1 -e backup archive media scratch reports)
labels=("$W" "$W-old" "${{W}}2" "old-$W" "swap" "data")
types=(ext4 xfs ext4 ext2 ext4 xfs)
types[0]=$(shuf -n1 -e ext4 xfs ext2)
nums=($(seq 1 9 | shuf))
: > /var/tmp/.lab_b2s
for i in 0 1 2 3 4 5; do f={B}/disks/disk0${{nums[$i]}}.img; mk ${{types[$i]}} $f "${{labels[$i]}}"; done
echo disk0${{nums[0]}}.img > /var/tmp/.lab_b2; echo "$W" > /var/tmp/.lab_b2w
for i in 6 7; do f={B}/disks/disk0${{nums[$i]}}.img; if [ $((RANDOM % 2)) = 0 ]; then mk swap $f; else mk swap $f "sw-$W"; fi; echo disk0${{nums[$i]}}.img >> /var/tmp/.lab_b2s; done
mk blank {B}/disks/disk0${{nums[8]}}.img
sort -o /var/tmp/.lab_b2s /var/tmp/.lab_b2s
printf '복원에 쓸 디스크의 레이블: %s\\n' "$W" > {B}/README
(cd {B}/disks && sha256sum *.img) > /var/tmp/.lab_b2sum
''')
A2, A2b = f'{B}/found.txt', f'{B}/swaps.txt'
NAMES = "awk 'NF {n=$1; sub(/.*\\//, \"\", n); print n}' "
b.nt('레이블과 종류로 디스크 이미지 고르기',
     f'`{B}/disks/` 에 디스크 이미지가 아홉 개 있습니다. 레이블이 비슷한 것이 여럿입니다.\n\n'
     f'1. `{B}/README` 에 적힌 레이블과 **정확히 같은** 레이블을 가진 이미지의 경로를 `{A2}` 에 적으세요.\n'
     f'2. 파일시스템 종류(TYPE)가 **스왑**인 이미지를 모두 `{A2b}` 에 한 줄에 하나씩 적으세요.\n\n'
     '경로는 전체 경로나 파일 이름 어느 쪽이든 됩니다. 이미지는 바꾸지 마세요.',
     '`blkid -t 이름=값` 은 그 토큰을 가진 장치만 골라 보여 줍니다. 찾을 파일들을 뒤에 함께 주고, `-o device` 를 붙이면 경로만 나옵니다. '
     '`grep` 으로 고르면 비슷한 레이블이나 레이블에 든 글자까지 걸리니 결과를 원래 출력과 대조해 보세요.',
     f"cat {B}/README; W=$(sed 's/.*: //' {B}/README)\n"
     f"blkid {B}/disks/*.img\n"
     f"blkid -t LABEL=\"$W\" -o device {B}/disks/*.img > {A2}\n"
     f"blkid -t TYPE=swap -o device {B}/disks/*.img > {A2b}\n"
     f"cat {A2} {A2b}\n\n"
     "# blkid | grep \"$W\" 는 $W-old·old-$W 까지, grep swap 은 레이블이 swap 인 ext4 까지 걸린다. -t 는 그 토큰 값이 정확히 같은 것만 고른다\n"
     "# 찾는 것이 하나도 없으면 아무것도 출력하지 않고 종료 코드 2 로 끝나 스크립트의 if 에 그대로 쓸 수 있다",
     S2,
     [chk('레이블로 고른 이미지가 맞다', f'[ -s {A2} ] && [ "$(grep -c . {A2})" = 1 ] && [ "$({NAMES}{A2})" = "$(cat /var/tmp/.lab_b2)" ]'),
      chk('스왑 이미지 목록이 맞다', f'[ -s {A2b} ] && [ "$({NAMES}{A2b} | sort -u)" = "$(cat /var/tmp/.lab_b2s)" ] && [ "$(grep -c . {A2b})" = 2 ]'),
      chk('이미지는 그대로다', f'[ "$(ls {B}/disks | wc -l)" = 9 ] && cd {B}/disks && sha256sum -c --quiet /var/tmp/.lab_b2sum >/dev/null 2>&1')])

# ---------------------------------------------------------------- 3 -t UUID 로 fstab 줄과 맞추기
S3 = setup(MK + f'''mkdir -p {B}/disks
types=(ext4 xfs ext4 ext2 xfs swap ext4 xfs)
nums=($(seq 1 8 | shuf))
for i in 0 1 2 3 4 5 6 7; do mk ${{types[$i]}} {B}/disks/disk0${{nums[$i]}}.img; done
targets=($(shuf -e /data /logs /backup /srv/www))
pick=($(printf '%s\\n' 0 1 2 3 4 6 7 | shuf | head -3))
: > /var/tmp/.lab_b3
{{ echo '# /etc/fstab (db02) — 디스크를 옮겨 단 뒤 가져온 것'
for k in 0 1 2; do i=${{pick[$k]}}; f={B}/disks/disk0${{nums[$i]}}.img
  u=$(blkid -p -s UUID -o value $f)
  echo "UUID=$u  ${{targets[$k]}}  $(blkid -p -s TYPE -o value $f)  defaults  0 2"
  echo "${{targets[$k]}} disk0${{nums[$i]}}.img" >> /var/tmp/.lab_b3
done
u=$(cat /proc/sys/kernel/random/uuid)
echo "UUID=$u  ${{targets[3]}}  ext4  defaults  0 2"
echo "${{targets[3]}} -" >> /var/tmp/.lab_b3
}} > {B}/fstab.tmp
{{ head -1 {B}/fstab.tmp; tail -n +2 {B}/fstab.tmp | shuf; }} > {B}/fstab; rm -f {B}/fstab.tmp
sort -o /var/tmp/.lab_b3 /var/tmp/.lab_b3
''')
A3 = f'{B}/map.txt'
b.nt('fstab 의 UUID 가 가리키는 이미지 찾기',
     f'다른 서버에서 디스크를 옮겨 달았습니다. 그 서버의 `{B}/fstab` 은 장치를 모두 `UUID=` 로 가리킵니다. '
     f'`{B}/disks/` 의 이미지 가운데 각 줄의 UUID 를 가진 것을 찾아, `{A3}` 에 한 줄에 하나씩 `마운트지점 파일이름` 으로 적으세요(예: `/data disk03.img`). '
     '맞는 이미지가 없는 줄은 파일 이름 자리에 `-` 를 씁니다. 순서는 상관없습니다.',
     '`blkid -t UUID=값 -o device 파일들` 은 그 UUID 를 가진 파일만 보여 주고, 하나도 없으면 아무것도 내지 않고 종료 코드 2 로 끝납니다. '
     'fstab 에서 UUID 와 마운트 지점은 첫째·둘째 칸입니다.',
     f"cd {B}; grep -v '^#' fstab\n"
     "grep -v '^#' fstab | while read spec target rest; do\n"
     "  dev=$(blkid -t \"$spec\" -o device disks/*.img) || dev=-\n"
     "  echo \"$target ${dev##*/}\"\n"
     "done > map.txt\ncat map.txt\n\n"
     "# -t 에는 fstab 의 첫 칸(UUID=…)을 그대로 줄 수 있다. 장치를 적지 않으면 blkid 는 캐시와 /proc/partitions 의 블록 장치만 찾으므로 이미지 파일은 뒤에 적어 준다\n"
     "# 맞는 것이 없는 줄은 그 디스크가 아직 안 붙었거나 다시 포맷돼 UUID 가 바뀐 것이다. 부팅 전에 nofail 을 붙이거나 줄을 고친다",
     S3,
     [chk('줄마다 찾은 이미지가 맞다(없는 것은 -)',
          f'[ -s {A3} ] && [ "$(awk \'NF {{n=$2; sub(/.*\\//, "", n); print $1, n}}\' {A3} | sort)" = "$(cat /var/tmp/.lab_b3)" ]')])

# ---------------------------------------------------------------- 4 빈 디스크 가리기 (종료 코드 2 와 -p)
S4 = setup(MK + f'''mkdir -p {B}/new
nb=$(shuf -n1 -e 1 2)
kinds=(gpt amb-ext4 $(shuf -n1 -e ext4 xfs) swap blank)
[ $nb = 2 ] && kinds+=(blank)
nums=($(seq 1 ${{#kinds[@]}} | shuf))
: > /var/tmp/.lab_b4
for i in "${{!kinds[@]}}"; do f=new${{nums[$i]}}.img; mk ${{kinds[$i]}} {B}/new/$f; [ ${{kinds[$i]}} = blank ] && echo $f >> /var/tmp/.lab_b4; done
sort -o /var/tmp/.lab_b4 /var/tmp/.lab_b4
(cd {B}/new && sha256sum *.img) > /var/tmp/.lab_b4sha
''')
A4 = f'{B}/blank.txt'
b.nt('포맷해도 되는 빈 디스크 가리기',
     f'`{B}/new/` 에 새로 받은 디스크 이미지들이 있습니다. 이 중 **어떤 서명(파일시스템·스왑·파티션 표)도 없어서** 바로 포맷해도 되는 것만 골라 '
     f'`{A4}` 에 파일 이름을 한 줄에 하나씩 적으세요. 이미지는 바꾸지 마세요.\n\n'
     '앞 사람은 "`blkid` 를 돌려 아무것도 안 나오면 빈 디스크" 라고 적어 두었습니다. 그 방법이 맞는지 확인해 보세요.',
     'blkid 는 아무것도 못 찾으면 종료 코드 2 로 끝납니다. 그런데 평소의 blkid 는 결과가 애매하면 그냥 아무것도 보여 주지 않습니다. '
     '`-p` (저수준 탐색)는 캐시를 쓰지 않고 장치를 직접 읽으며, 애매한 경우를 따로 알려 줍니다. 이미지마다 두 방법의 출력과 종료 코드 `$?` 를 비교해 보세요.',
     f"cd {B}/new\n"
     "for f in *.img; do blkid $f >/dev/null; a=$?; blkid -p $f >/dev/null 2>&1; p=$?; echo \"$f blkid=$a blkid-p=$p\"; done\n"
     "for f in *.img; do blkid -p $f >/dev/null 2>&1; [ $? = 2 ] && echo $f; done > ../blank.txt\n"
     "cat ../blank.txt\n\n"
     "# 종료 코드 2 = 찾은 것이 없음. 그런데 평소 blkid 는 서명이 둘이라 판정하지 못한 디스크(ambivalent)도 출력 없이 2 로 끝난다\n"
     "# blkid -p 는 그런 디스크에 'ambivalent result' 를 알리고 8 로 끝난다. 포맷 전 확인은 -p 로 하고, 의심되면 wipefs -n 으로 서명 목록을 본다",
     S4,
     [chk('빈 디스크 목록이 맞다', f'[ -s {A4} ] && [ "$({NAMES}{A4} | sort -u)" = "$(cat /var/tmp/.lab_b4)" ] && [ "$(grep -c . {A4})" = "$(grep -c . /var/tmp/.lab_b4)" ]'),
      chk('이미지는 그대로다', f'cd {B}/new && sha256sum -c --quiet /var/tmp/.lab_b4sha && [ "$(ls *.img | wc -l)" = "$(grep -c . /var/tmp/.lab_b4sha)" ]')])

# ---------------------------------------------------------------- 5 서명이 둘인 디스크
S5 = setup(MK + f'''mkdir -p {B}/new
e1=$(shuf -n1 -e ext2 ext3 ext4); e2=$(shuf -n1 -e ext2 ext3 ext4)
kinds=(amb-$e1 amb-$e2 ext4 xfs blank)
nums=($(seq 1 5 | shuf))
: > /var/tmp/.lab_b5
for i in "${{!kinds[@]}}"; do f=old${{nums[$i]}}.img; mk ${{kinds[$i]}} {B}/new/$f
  case ${{kinds[$i]}} in amb-*) echo "$f $(printf '%s\\n' xfs ${{kinds[$i]#amb-}} | sort | tr '\\n' ' ' | sed 's/ $//')" >> /var/tmp/.lab_b5 ;; esac; done
sort -o /var/tmp/.lab_b5 /var/tmp/.lab_b5
(cd {B}/new && sha256sum *.img) > /var/tmp/.lab_b5sha
''')
A5 = f'{B}/ambivalent.txt'
b.nt('blkid 가 아무것도 보여 주지 않는 디스크의 서명 읽기',
     f'`{B}/new/` 의 이미지 몇 개는 `blkid` 로 보면 아무것도 나오지 않는데 비어 있지도 않습니다. 예전에 한 파일시스템을 지우지 않고 다른 파일시스템을 만들어 '
     '**서명이 둘** 남은 디스크입니다.\n\n'
     f'이런 이미지마다 `{A5}` 에 `파일이름 종류 종류` 로 한 줄씩 적으세요(예: `old9.img btrfs ext4`, 종류 두 개의 순서는 상관없음). 이미지는 바꾸지 마세요.',
     '`blkid -p` 는 이런 디스크에 "ambivalent result" 를 알리고 종료 코드 8 로 끝납니다. 어떤 서명들이 겹쳤는지는 `-o udev` 출력의 `ID_FS_AMBIVALENT` 줄이나 '
     '`wipefs -n 파일`(지우지 않고 서명 목록만 보기)로 볼 수 있습니다.',
     f"cd {B}/new\n"
     "for f in *.img; do blkid -p $f >/dev/null 2>&1; echo \"$f rc=$?\"; done\n"
     "for f in *.img; do\n"
     "  blkid -p $f >/dev/null 2>&1; [ $? = 8 ] || continue\n"
     "  echo \"$f $(blkid -p -o udev $f | sed -n 's/^ID_FS_AMBIVALENT=//p' | tr ' ' '\\n' | cut -d: -f2 | tr '\\n' ' ')\"\n"
     "done > ../ambivalent.txt\ncat ../ambivalent.txt\nwipefs -n old*.img\n\n"
     "# 두 서명 가운데 어느 쪽이 진짜 데이터인지는 blkid 가 정하지 못한다. 쓰던 쪽을 확인한 뒤(데이터를 꺼내 보거나 점검 도구로) 남은 서명을 wipefs -o 오프셋 으로 지운다\n"
     "# 처음부터 이런 디스크를 만들지 않으려면 다른 파일시스템으로 바꿀 때 wipefs -a 로 옛 서명을 먼저 지운다",
     S5,
     [chk('서명이 둘인 이미지와 그 종류가 맞다',
          f'[ -s {A5} ] && [ "$(awk \'NF {{n=$1; sub(/.*\\//, "", n); a=$2; c=$3; if (a > c) {{ t=a; a=c; c=t }} print n, a, c}}\' {A5} | sort)" = "$(cat /var/tmp/.lab_b5)" ]'),
      chk('이미지는 그대로다', f'cd {B}/new && sha256sum -c --quiet /var/tmp/.lab_b5sha')])

b.choice('서명이 둘인 디스크를 다시 쓰기 전에',
         '`blkid -p data.img` 가 "ambivalent result (probably more filesystems on the device)" 를 내고 종료 코드 8 로 끝났습니다. 이 디스크를 다시 쓰려 할 때 가장 알맞은 순서는?',
         '두 서명 중 어느 쪽에 데이터가 있는지는 blkid 가 알려 주지 않습니다.',
         ['wipefs -n 으로 서명 목록을 보고, 쓰던 쪽을 확인한 뒤 남은 서명만 지운다',
          'blkid 가 판정을 못 했으니 쓰던 데이터가 없는 것으로 보고 바로 mkfs 한다',
          'blkid -c /dev/null 로 캐시 없이 다시 보면 한 가지로 정해진다',
          'fstab 에 TYPE=auto 로 적어 두면 커널이 알맞은 쪽을 고른다'], 0,
         'ambivalent 는 서로 다른 파일시스템 서명이 한 장치에 함께 있다는 뜻입니다. 어느 쪽이 쓰던 것인지 모르므로 wipefs -n 으로 서명과 위치를 보고, '
         '데이터를 확인한 뒤 남은 서명을 wipefs -o 오프셋 으로 지웁니다. 판정을 못 했다고 비어 있는 것은 아니고, 캐시를 끄거나 auto 로 적어도 서명은 그대로 둘입니다.')
b.fill('레이블로 이미지 경로만 뽑기',
       '`disks/` 의 이미지 가운데 레이블이 정확히 `backup` 인 것의 **경로만** 출력하려 합니다. 빈칸을 채우세요.',
       '출력 형식을 정하는 `-o` 의 값 가운데, 태그 대신 장치 이름만 내는 것입니다.',
       'blkid -t LABEL=backup -o {0} disks/*.img',
       ['device', 'value', 'export', 'udev'], [0],
       '`-o device` 는 조건에 맞는 장치(여기서는 파일) 이름만 한 줄씩 냅니다. `value` 는 태그 값만, `export` 는 `이름=값` 줄을, `udev` 는 `ID_FS_*` 줄을 냅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cd /srv/blk
cat fstab

# 이미지마다 UUID 를 보고 fstab 의 UUID 와 맞춰 본다
blkid disks/*.img

cat > map.txt <<'EOF'
/backup -
/data disk03.img
/srv/www disk01.img
/logs disk06.img
EOF

# 이미지가 많으면 blkid -t UUID=값 -o device disks/*.img 로 하나씩 찾는다. 이미지 파일은 뒤에 적어 주어야 한다
# 맞는 것이 없는 줄은 그 디스크가 아직 안 붙었거나 다시 포맷돼 UUID 가 바뀐 것이다. 부팅 전에 nofail 을 붙이거나 줄을 고친다''',
    5: EX + '''cd /srv/blk/new

# -p 로 직접 읽으면 서명이 겹친 이미지에 ambivalent result 라고 나온다
blkid -p *.img

# 지우지 않고(-n) 서명 목록만 본다. 이름이 두 번 나오는 이미지가 답이다
wipefs -n *.img

cat > ../ambivalent.txt <<'EOF'
old2.img xfs ext4 
old5.img xfs ext3
EOF

# 두 서명 가운데 어느 쪽이 진짜 데이터인지는 blkid 가 정하지 못한다. 쓰던 쪽을 확인한 뒤(데이터를 꺼내 보거나 점검 도구로) 남은 서명을 wipefs -o 오프셋 으로 지운다
# 처음부터 이런 디스크를 만들지 않으려면 다른 파일시스템으로 바꿀 때 wipefs -a 로 옛 서명을 먼저 지운다''',
})

if __name__ == '__main__':
    preview(b)
