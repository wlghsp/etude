import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1378: 스토리지 단원 70 쉬운 실습 — 퀴즈 444(fsck 로 파일시스템 점검하기) 바로 뒤, 실습 1024 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지는 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 퀴즈 444 의 -A·-R·-N·fs_passno·유형 결정과 퀴즈 447 의 공백 이스케이프를
#   fsck 래퍼(util-linux)로 손으로 해 본다. 1024 는 e2fsck 하나를 -n·-p·-y 로 직접 돌리는 쪽이라, 여기서는 fstab 을 읽는 fsck -A 쪽만 다룬다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations 를 fsck -A, fsck -N, FSTAB_FILE, passno, fs_passno, -R, \040, "점검 순서", "공백" 으로 grep):
#   fsck -A·-N·-R 과 FSTAB_FILE 을 쓰는 실습은 없었다(444 퀴즈뿐). passno 는 1005:5·1044:2·1020 이 fstab 줄을 쓸 때 값으로만 넣는다.
#   1024 는 e2fsck -fn 종료 코드·-fp 로 사람이 볼 것 나누기·-fy 기록·lost+found, 579 는 백업 슈퍼블록, 1020 은 findmnt --verify 로 형식·LABEL 오류를 고친다.
#   fstab 의 \040(공백) 은 어느 실습에도 없었다(447 퀴즈뿐. new_sets 의 \040 은 다른 뜻의 8진 이스케이프). 빈칸은 447:4 와 5번을 되풀이하지 않게 fsck -M 으로 했다.
#   같은 회차 형제 세트: 1376(blkid), 1377(findmnt -s 로 안 붙은 마운트) — 1377 은 fstab 을 마운트 쪽에서, 여기서는 점검 쪽에서 본다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2 의 fsck, e2fsprogs 1.46.5, xfsprogs). 마운트를 못 하므로 fstab 사본의 장치 칸에 이미지 파일 경로를 적고
#   FSTAB_FILE=사본 fsck -A … 로 진짜 fsck 가 읽게 한다. 손상은 setup 이 debugfs -w 로 만든다(1024 와 같은 방법). python3 는 쓰지 않는다.
#   기대값은 /var/tmp/.lab_k* (위협 모델 안).
# 확인한 동작(2026-12-22 컨테이너): fsck 는 FSTAB_FILE 을 읽는다. -A -N 은 루트를 먼저(passno 가 0 이 아니면), 그다음 passno 작은 순으로 보이고,
#   passno 0·nfs4·tmpfs·swap 줄은 건너뛴다. -R 은 루트를 뺀다. 종류 칸이 auto 면 blkid 로 정해 fsck.ext3·fsck.xfs 처럼 고르고, 서명이 없는 auto 줄은 말없이 건너뛴다.
#   종류 칸이 ext4 면 실제 디스크가 xfs 여도 fsck.ext4 를 고른다. 마운트 지점에 공백이 그대로 있으면 "parse error at line N -- ignored" 로 그 줄을 빼고,
#   \040 으로 적으면 "-- /srv/team share]" 로 읽는다. nofail 은 블록 장치가 아닌 이미지 파일을 "없는 장치" 로 보아 건너뛰므로 쓰지 않았다.
#   sif <11> links_count 5 + ssv state 0 → fsck -A -R -p 가 고치고 종료 코드 1. 깨끗하지 않게 표시한 루트 이미지는 -R 이면 바이트 하나 안 바뀐다.

K = '/srv/fk'
PREP = f'set -e\nrm -rf {K} /var/tmp/.lab_k*; mkdir -p {K}/disks\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body):
    return put('/var/tmp/.s.sh', PREP + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


MK = r'''
mk() { truncate -s 16M "$2"; case $1 in xfs) mkfs.xfs -q -f "$2" ;; blank) : ;; *) mke2fs -q -F -t $1 "$2" ;; esac; }
'''

b = SetBuilder(1378, 'fsck -A 손연습: 부팅 때 점검 순서 읽기, passno 바로잡기, 루트 빼고 고치기, 점검 도구 고르기, 공백 든 마운트 지점',
               'fsck 퀴즈에서 본 -A·-R·-N 과 fstab 의 여섯째 칸(fs_passno)을 진짜 fsck 로 확인합니다. 디스크 이미지를 가리키는 fstab 사본을 '
               'FSTAB_FILE 로 fsck 에 읽혀, 부팅 때 무엇을 어떤 순서로 점검하는지 보고, 순서를 고치고, 루트를 빼고 고치고, 점검에서 빠진 줄을 되살립니다.',
               'linux', '스토리지', 70, 0, '🩺',
               [{"title": "fsck(8)", "url": "https://man7.org/linux/man-pages/man8/fsck.8.html"},
                {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"},
                {"title": "e2fsck(8)", "url": "https://man7.org/linux/man-pages/man8/e2fsck.8.html"}], 1378)
b.use_case = '재부팅 전에 fsck -A -N 으로 부팅 때 점검이 어떻게 돌지 미리 보고, fstab 의 passno·공백 실수로 점검이 꼬이거나 빠지는 것을 막을 수 있어요.'

ENV = f'FSTAB_FILE={K}/fstab'

# ---------------------------------------------------------------- 1 -A -N 순서
S1 = setup(MK + f'''tg=($(shuf -e /data /logs /home /srv/www /opt/app /var/lib/db | head -4))
ps=(1 2 3 $(shuf -n1 -e 1 2 3))
ps=($(printf '%s\\n' "${{ps[@]}}" | shuf))
mk ext4 {K}/disks/root.img
echo "0 /" > /var/tmp/.lab_k1
lines=("{K}/disks/root.img  /  ext4  defaults  0 1")
for k in 0 1 2 3; do n=$(echo ${{tg[$k]}} | tr / _ | sed 's/^_//'); mk $(shuf -n1 -e ext4 ext3 ext2) {K}/disks/$n.img
  lines+=("{K}/disks/$n.img  ${{tg[$k]}}  auto  defaults  0 ${{ps[$k]}}"); echo "${{ps[$k]}} ${{tg[$k]}}" >> /var/tmp/.lab_k1; done
mk ext4 {K}/disks/backup.img
lines+=("{K}/disks/backup.img  /backup  ext4  defaults  0 0")
lines+=("nas01:/export/share  /mnt/share  nfs4  defaults,_netdev  0 2")
lines+=("tmpfs  /tmp  tmpfs  size=1G  0 0")
{{ echo "# fstab 사본 (web05). 장치 칸은 이 실습용 이미지 파일"; printf '%s\\n' "${{lines[@]}}" | shuf; }} > {K}/fstab
''')
A1 = f'{K}/order.txt'
CK1 = (f"[ -s {A1} ] && awk 'NR==FNR {{r[$2]=$1; n++; next}} NF {{ if (!($1 in r) || s[$1]++) bad=1; else if (r[$1] < last) bad=1; else last=r[$1]; c++ }} "
       f"END {{ exit !(bad==0 && c==n) }}' /var/tmp/.lab_k1 {A1}")
b.nt('부팅 때 점검 순서 미리 보기',
     f'web05 서버를 재부팅하기 전에, 부팅 때 `fsck -A` 가 어떤 파일시스템을 어떤 순서로 점검할지 알고 싶습니다. 그 서버의 fstab 사본이 `{K}/fstab` 이고, '
     f'장치 칸은 이 실습용 이미지 파일을 가리킵니다. fsck 는 환경 변수 `FSTAB_FILE` 에 경로를 주면 `/etc/fstab` 대신 그 파일을 읽습니다(예: `{ENV} fsck ...`).\n\n'
     f'fsck 가 점검할 마운트 지점을 **점검하는 순서대로** `{A1}` 에 한 줄에 하나씩 적으세요. 점검하지 않는 줄은 빼고, 같은 차례에 함께 점검되는 것끼리는 순서를 따지지 않습니다. '
     '실제로 점검하지는 마세요.',
     '`fsck -A` 는 fstab 의 모든 줄을 점검하고, `fsck -N` 처럼 `-N` 을 더하면 실행하지 않고 할 일만 보여 줍니다. 보이는 순서는 fstab 줄 순서가 아닙니다. '
     '여섯째 칸(fs_passno)과 루트를 어떻게 다루는지 퀴즈에서 본 내용을 떠올리며 출력과 fstab 을 맞대어 보세요.',
     f"cat {K}/fstab\n"
     f"{ENV} fsck -A -N\n"
     f"{ENV} fsck -A -N 2>/dev/null | sed -n 's/.* -- \\(.*\\)\\] .*/\\1/p' > {A1}\ncat {A1}\n\n"
     "# 루트(/)를 맨 먼저 점검하고, 나머지는 passno 가 작은 것부터. 같은 passno 끼리는 디스크가 다르면 동시에 돈다\n"
     "# passno 0 인 줄과 nfs4·tmpfs·swap 처럼 점검할 것이 없는 종류는 건너뛴다. -N 은 아무것도 실행하지 않으므로 운영 서버에서도 안전하다",
     S1,
     [chk('점검할 것만, 차례에 맞게 적었다', CK1)])

# ---------------------------------------------------------------- 2 passno 바로잡기
S2 = setup(MK + f'''for n in root data logs scratch backup; do mk ext4 {K}/disks/$n.img; done
cat > {K}/fstab <<EOF
# fstab 사본 (db03). 장치 칸은 이 실습용 이미지 파일
{K}/disks/data.img     /data     ext4  defaults  0 1
{K}/disks/root.img     /         ext4  defaults  0 2
{K}/disks/logs.img     /var/log  ext4  defaults  0 1
{K}/disks/scratch.img  /scratch  ext4  defaults  0 0
{K}/disks/backup.img   /backup   ext4  defaults  0 2
nas01:/export/home     /home     nfs4  defaults,_netdev 0 0
EOF
awk '!/^#/ && NF {{print $1, $2, $3, $4, $5}}' {K}/fstab > /var/tmp/.lab_k2
''')
CK2_FIELDS = f'[ "$(awk \'!/^[[:space:]]*#/ && NF {{print $1, $2, $3, $4, $5}}\' {K}/fstab)" = "$(cat /var/tmp/.lab_k2)" ]'
P = lambda t: f"$(awk '!/^[[:space:]]*#/ && $2 == \"{t}\" {{print $6}}' {K}/fstab)"
b.nt('passno 바로잡기',
     f'db03 의 fstab 사본 `{K}/fstab` 은 여섯째 칸(fs_passno)이 엉망입니다. 아래 요구대로 **여섯째 칸만** 고치세요. 다른 칸과 줄 순서는 그대로 둡니다.\n\n'
     '- 루트(`/`)는 다른 것보다 먼저, 혼자 점검한다.\n'
     '- `/data`·`/var/log`·`/scratch` 는 루트 다음에 함께 점검한다.\n'
     '- `/backup` 은 평소 떼어 두는 외장 디스크라 부팅 때 점검하지 않는다.\n'
     '- `/home`(nfs4)은 지금 그대로 둔다.\n\n'
     f'고친 뒤 `{ENV} fsck -A -N` 으로 결과를 확인하세요.',
     '루트는 1, 루트 다음 차례는 2, 점검하지 않으면 0 입니다. 한 줄의 마지막 칸만 바꾸려면 편집기를 쓰거나 `awk` 로 마운트 지점(둘째 칸)을 보고 여섯째 칸을 정해 다시 쓰면 됩니다.',
     f"cd {K}; cat fstab\n"
     "awk '/^#/ || !NF {print; next} { if ($2 == \"/\") $6 = 1; else if ($2 == \"/backup\" || $3 == \"nfs4\") $6 = 0; else $6 = 2; print }' fstab > fstab.new && mv fstab.new fstab\n"
     f"cat fstab\n{ENV} fsck -A -N\n\n"
     "# 루트의 1 은 fstab(5) 의 관례다. fsck -A 는 -P 가 없으면 루트를 passno 값과 상관없이(0 만 아니면) 먼저 따로 점검한다\n"
     "# 나머지는 passno 가 작은 것부터, 같은 숫자끼리는 동시에 돌고, 0 은 부팅 점검에서 빠진다\n"
     "# 떼어 두는 디스크를 2 로 두면 그 디스크가 없을 때 부팅 점검이 실패한다. 네트워크 파일시스템은 fsck 할 것이 없어 0 으로 둔다",
     S2,
     [chk('루트가 혼자 먼저다', f'[ "{P("/")}" = 1 ]'),
      chk('데이터 디스크 셋이 루트 다음 차례에 함께다', f'[ "{P("/data")}" = 2 ] && [ "{P("/var/log")}" = 2 ] && [ "{P("/scratch")}" = 2 ]'),
      chk('외장 디스크와 nfs4 는 점검하지 않는다', f'[ "{P("/backup")}" = 0 ] && [ "{P("/home")}" = 0 ]'),
      chk('다른 칸과 줄 순서는 그대로다', CK2_FIELDS),
      chk('fsck 가 고친 파일을 오류 없이 읽는다', f'{ENV} fsck -A -N >/dev/null 2>/tmp/.k2err && ! grep -q . /tmp/.k2err')])

# ---------------------------------------------------------------- 3 -R 로 루트 빼고 고치기
S3 = setup(MK + f'''names=($(shuf -e data logs web))
for n in root ${{names[@]}}; do mk ext4 {K}/disks/$n.img; done
broken=(${{names[0]}}); if [ $((RANDOM % 2)) = 0 ]; then broken+=(${{names[1]}}); fi
for n in root ${{broken[@]}}; do debugfs -w -R 'ssv state 0' {K}/disks/$n.img >/dev/null 2>&1; done
for n in ${{broken[@]}}; do debugfs -w -R "sif <11> links_count $(shuf -n1 -i 4-9)" {K}/disks/$n.img >/dev/null 2>&1; done
cat > {K}/fstab <<EOF
# fstab 사본 (app07). 장치 칸은 이 실습용 이미지 파일
{K}/disks/root.img  /             ext4  defaults  0 1
{K}/disks/data.img  /data         ext4  defaults  0 2
{K}/disks/logs.img  /var/log      ext4  defaults  0 2
{K}/disks/web.img   /srv/www      ext4  defaults  0 2
EOF
sha256sum {K}/disks/root.img > /var/tmp/.lab_k3
''')
A3 = f'{K}/rc.txt'
b.nt('루트는 빼고 나머지만 점검해 고치기',
     f'app07 이 갑자기 꺼졌다 켜졌습니다. 루트 파일시스템은 이미 마운트되어 쓰는 중이라 건드리면 안 되고, 나머지 파일시스템만 부팅 때처럼 점검해 '
     f'**안전하게 고칠 수 있는 것은 묻지 않고 고치려** 합니다. fstab 사본은 `{K}/fstab` 이고 장치 칸은 이미지 파일입니다.\n\n'
     f'`{ENV}` 로 fsck 를 한 번 실행해 루트를 뺀 나머지를 점검·수리하고, 그 fsck 의 종료 코드를 `{A3}` 에 숫자만 적으세요. 루트 이미지는 바이트 하나도 바뀌면 안 됩니다.',
     '`fsck -A` 에 루트를 건너뛰는 옵션(앞 퀴즈)을 더하고, e2fsck 의 "안전한 것만 묻지 않고 고치기"(preen) 옵션도 함께 적으세요. fsck 가 모르는 옵션은 점검 프로그램에 넘어갑니다. '
     '먼저 `-N` 으로 대상이 맞는지 확인하고, 종료 코드는 바로 다음 명령에서 `$?` 로 봅니다.',
     f"{ENV} fsck -A -R -N\n"
     f"{ENV} fsck -A -R -p; echo $? > {A3}\ncat {A3}\n"
     f"for f in {K}/disks/*.img; do e2fsck -fn $f >/dev/null 2>&1; echo \"$f $?\"; done\n\n"
     "# -R 은 -A 와 함께 쓸 때 루트를 건너뛴다. 루트는 부팅 초기에 읽기 전용일 때 따로 점검하므로, 이미 쓰는 중인 루트를 다시 손대지 않는다\n"
     "# -p 는 fsck 가 아니라 e2fsck 의 옵션이다. 종료 코드 1 은 '오류를 고쳤다', 4 가 섞이면 사람이 직접 봐야 한다. 여러 디스크를 돌면 각 종료 코드를 OR 한 값이 나온다",
     S3,
     [chk('루트 이미지는 그대로다', 'sha256sum -c --quiet /var/tmp/.lab_k3'),
      chk('나머지 이미지가 모두 깨끗하다', f'for n in data logs web; do e2fsck -fn {K}/disks/$n.img >/dev/null 2>&1 || exit 1; done'),
      chk('적은 종료 코드가 맞다', f'[ "$(tr -d " \\n" < {A3})" = 1 ]')])

# ---------------------------------------------------------------- 4 점검 도구 고르기
S4 = setup(MK + f'''tg=($(shuf -e /data /logs /home /srv/www /opt/app))
ty=($(shuf -e ext2 ext3 xfs))
: > /var/tmp/.lab_k4
lines=()
for k in 0 1 2; do n=d$k; mk ${{ty[$k]}} {K}/disks/$n.img; lines+=("{K}/disks/$n.img  ${{tg[$k]}}  auto  defaults  0 2"); echo "${{tg[$k]}} fsck.${{ty[$k]}}" >> /var/tmp/.lab_k4; done
mk xfs {K}/disks/d3.img; lines+=("{K}/disks/d3.img  ${{tg[3]}}  ext4  defaults  0 2"); echo "${{tg[3]}} fsck.ext4" >> /var/tmp/.lab_k4
mk blank {K}/disks/d4.img; lines+=("{K}/disks/d4.img  ${{tg[4]}}  auto  defaults  0 2"); echo "${{tg[4]}} -" >> /var/tmp/.lab_k4
{{ echo "# fstab 사본 (mix01). 장치 칸은 이 실습용 이미지 파일"; printf '%s\\n' "${{lines[@]}}" | shuf; }} > {K}/fstab
sort -o /var/tmp/.lab_k4 /var/tmp/.lab_k4
''')
A4 = f'{K}/checkers.txt'
b.nt('fsck 가 고를 점검 도구 알아내기',
     f'mix01 의 fstab 사본 `{K}/fstab` 에는 종류 칸이 `auto` 인 줄과 종류를 적은 줄이 섞여 있습니다. 부팅 때 `fsck -A` 가 줄마다 **어느 점검 프로그램을 부를지** 알아내, '
     f'`{A4}` 에 `마운트지점 프로그램이름` 으로 한 줄씩 적으세요(예: `/data fsck.ext4`). fsck 가 건너뛰는 줄은 프로그램 자리에 `-` 를 씁니다. 순서는 상관없습니다.',
     'fsck 는 종류를 정한 뒤 `fsck.종류` 프로그램을 부릅니다. 무엇을 부를지는 `-N` 출력의 대괄호 안에 보입니다. '
     '종류 칸을 믿을지, 디스크를 직접 들여다볼지는 칸에 적힌 값에 달렸습니다. 출력에 없는 줄이 있으면 왜 빠졌는지 `blkid` 로 그 이미지를 확인해 보세요.',
     f"cd {K}; cat fstab\n"
     f"{ENV} fsck -A -N\n"
     f"{ENV} fsck -A -N 2>/dev/null | sed -n 's|^\\[/usr/sbin/\\(fsck\\.[a-z0-9]*\\) .* -- \\(.*\\)\\] .*|\\2 \\1|p' > {A4}\n"
     "grep -v '^#' fstab | awk '{print $2}' | while read t; do grep -q \"^$t \" checkers.txt || echo \"$t -\"; done >> checkers.txt\n"
     "cat checkers.txt\nfor f in disks/*.img; do echo \"$f $(blkid -p -s TYPE -o value $f)\"; done\n\n"
     "# 종류 칸이 auto 면 blkid 로 디스크를 읽어 정한다(ext3 이면 fsck.ext3). 서명이 없으면 부를 것이 없어 건너뛴다\n"
     "# 종류를 적어 두면 디스크를 보지 않고 그대로 믿는다. 실제로는 xfs 인데 ext4 라고 적힌 줄은 fsck.ext4 가 xfs 를 열려다 실패한다. 이런 줄은 findmnt --verify 로 미리 잡는다\n"
     "# fsck.xfs 는 아무것도 고치지 않고 끝나는 껍데기다. XFS 는 마운트할 때 로그로 복구하고, 점검·수리는 xfs_repair 로 한다",
     S4,
     [chk('줄마다 부를 프로그램이 맞다(건너뛰는 것은 -)',
          f'[ -s {A4} ] && [ "$(awk \'NF {{print $1, $2}}\' {A4} | sort)" = "$(cat /var/tmp/.lab_k4)" ]')])

# ---------------------------------------------------------------- 5 공백이 든 마운트 지점
S5 = setup(MK + f'''W=$(shuf -n1 -e "team share" "design files" "old backups" "scan inbox")
for n in root data share; do mk ext4 {K}/disks/$n.img; done
cat > {K}/fstab <<EOF
# fstab 사본 (nas02). 장치 칸은 이 실습용 이미지 파일
{K}/disks/root.img   /            ext4  defaults  0 1
{K}/disks/data.img   /srv/data    ext4  defaults  0 2
{K}/disks/share.img  /srv/$W  ext4  defaults  0 2
EOF
echo "/srv/$W" > /var/tmp/.lab_k5
printf '%s\\n' "{K}/disks/root.img /" "{K}/disks/data.img /srv/data" > /var/tmp/.lab_k5o
''')
CK5 = (f'out=$({ENV} fsck -A -N 2>&1) && ! echo "$out" | grep -q "parse error" && '
       f'echo "$out" | grep -qF -- "-- $(cat /var/tmp/.lab_k5)] fsck.ext4 {K}/disks/share.img"')
b.nt('점검에서 빠진 공백 든 마운트 지점 되살리기',
     f'nas02 에서 공유 디스크(`{K}/disks/share.img`)만 부팅 때 점검도 마운트도 되지 않습니다. fstab 사본 `{K}/fstab` 을 `{ENV} fsck -A -N` 으로 읽어 보면 원인이 보입니다.\n\n'
     '마운트 지점 이름(디렉터리 이름에 공백이 들어 있음)은 바꾸지 말고, fstab 이 그 줄을 바르게 읽도록 고치세요. 다른 줄은 그대로 둡니다.',
     'fstab 의 칸은 공백이나 탭으로 나뉩니다. 그래서 이름 안의 공백은 그대로 쓸 수 없고, 8진수 이스케이프로 적습니다(퀴즈에서 본 표기). '
     '고친 뒤 `-N` 출력에 마운트 지점이 원래 이름대로 보이는지 확인하세요.',
     f"cd {K}; {ENV} fsck -A -N   # parse error at line 4 -- ignored\n"
     "sed -i '/share.img/ s|^\\([^ ]*  *\\)\\(/srv/[a-z]*\\) \\([a-z]*\\)|\\1\\2\\\\040\\3|' fstab\n"
     f"cat fstab\n{ENV} fsck -A -N\n\n"
     "# 공백은 \\040, 탭은 \\011 로 적는다. 따옴표나 역슬래시+공백은 fstab 에서 통하지 않는다\n"
     "# 고치기 전에는 그 줄 하나만 버리고 나머지를 읽으므로, 부팅은 되는데 그 디스크만 조용히 빠진다. findmnt --verify 도 같은 줄을 parse error 로 알린다",
     S5,
     [chk('fstab 이 오류 없이 읽히고 공유 디스크 줄이 원래 이름으로 점검 대상에 있다', CK5),
      chk('다른 줄은 그대로다',
          f'[ "$(awk \'!/^[[:space:]]*#/ && NF && $1 != "{K}/disks/share.img" {{print $1, $2}}\' {K}/fstab)" = "$(cat /var/tmp/.lab_k5o)" ]')])

b.choice('fsck.xfs 가 하는 일',
         'fstab 에 XFS 파일시스템이 passno 2 로 적혀 있어, 부팅 때 `fsck -A` 가 `fsck.xfs` 를 부릅니다. 이때 일어나는 일로 알맞은 것은?',
         'XFS 는 메타데이터 로그를 어디서 다시 적용하는지 떠올려 보세요.',
         ['점검·수리 없이 끝난다. 로그 복구는 마운트 때, 수리는 xfs_repair 로',
          'xfs_repair -n 과 같이 디스크 전체를 읽어 오류를 찾아 화면에 보고한다',
          'e2fsck -p 처럼 안전한 오류만 찾아 묻지 않고 바로 고친다',
          'XFS 는 fsck 대상이 아니라서 fsck -A 가 오류를 내고 멈춘다'], 0,
         'fsck.xfs 는 fsck -A 의 흐름을 맞추려는 껍데기 스크립트라 보통은 아무것도 하지 않고 0 으로 끝납니다. XFS 는 마운트할 때 로그를 다시 적용해 일관성을 맞추고, '
         '실제 점검·수리는 마운트를 내린 뒤 xfs_repair(-n 은 점검만)로 합니다. 그래서 XFS 의 passno 는 보통 0 으로 둡니다.')
b.fill('마운트된 것은 건너뛰고 점검하기',
       '운영 중인 서버에서 fstab 의 파일시스템을 `fsck -A` 로 한꺼번에 점검하되, **지금 마운트되어 쓰는 중인 것은 건드리지 않고** 마운트되지 않은 것만 점검하려 합니다. 빈칸을 고르세요.',
       '루트만 빼는 옵션과는 다릅니다. 루트가 아니어도 마운트되어 있으면 건너뛰어야 합니다.',
       'fsck -A {0} -p',
       ['-M', '-R', '-N', '-P'], [0],
       '`-M` 은 마운트된 파일시스템을 점검하지 않고 그 몫의 종료 코드를 0 으로 둡니다. `-R` 은 루트 하나만 뺄 뿐 마운트된 /data 같은 것은 그대로 점검하고, '
       '`-N` 은 아무것도 실행하지 않으며, `-P` 는 루트도 다른 파일시스템과 함께 동시에 점검합니다(fsck(8)).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''cd /srv/fk
cat fstab

# 줄마다 맨 끝 숫자만 바꾼다. 편집기로 열어 고쳐도 된다
sed -i '/ \\/data /s/[0-9]$/2/' fstab
sed -i '/ \\/ /s/[0-9]$/1/' fstab
sed -i '/ \\/var\\/log /s/[0-9]$/2/' fstab
sed -i '/ \\/scratch /s/[0-9]$/2/' fstab
sed -i '/ \\/backup /s/[0-9]$/0/' fstab

cat fstab
FSTAB_FILE=/srv/fk/fstab fsck -A -N

# 루트의 1 은 fstab(5) 의 관례다. fsck -A 는 -P 가 없으면 루트를 passno 값과 상관없이(0 만 아니면) 먼저 따로 점검한다
# 나머지는 passno 가 작은 것부터, 같은 숫자끼리는 동시에 돌고, 0 은 부팅 점검에서 빠진다
# 떼어 두는 디스크를 2 로 두면 그 디스크가 없을 때 부팅 점검이 실패한다. 네트워크 파일시스템은 fsck 할 것이 없어 0 으로 둔다''',
    4: EX + '''cd /srv/fk
cat fstab

# 대괄호 안에 부를 프로그램과 마운트 지점이 나온다
FSTAB_FILE=/srv/fk/fstab fsck -A -N

# 출력에 없는 줄은 디스크에 서명이 있는지 본다. 아무것도 안 나오면 fsck 가 건너뛰는 것이다
blkid disks/*.img

cat > checkers.txt <<'EOF'
/srv/www fsck.ext4
/home fsck.ext2
/opt/app fsck.ext3
/data fsck.xfs
/logs -
EOF

# 종류 칸이 auto 면 blkid 로 디스크를 읽어 정한다(ext3 이면 fsck.ext3). 서명이 없으면 부를 것이 없어 건너뛴다
# 종류를 적어 두면 디스크를 보지 않고 그대로 믿는다. 실제로는 xfs 인데 ext4 라고 적힌 줄은 fsck.ext4 가 xfs 를 열려다 실패한다. 이런 줄은 findmnt --verify 로 미리 잡는다
# fsck.xfs 는 아무것도 고치지 않고 끝나는 껍데기다. XFS 는 마운트할 때 로그로 복구하고, 점검·수리는 xfs_repair 로 한다''',
})

if __name__ == '__main__':
    preview(b)
