import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1042: 스토리지 단원 70 실습 — e2fsck 실습 1024 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 26%(기준 29%). 진짜 명령 실습 우선.
# 샌드박스 linux 에는 마운트 권한이 없지만 e2fsprogs 의 debugfs 는 이미지 파일을 직접 읽고 쓴다. ext2 이미지에서 지운 파일을
#   lsdel·ls -d 로 찾고, dump 로 꺼내고, 백업 때 남긴 체크섬과 대조해 덮어써진 것을 가려내고, undel 로 되살린다.
# 비교한 세트: 1022(debugfs 로 파일 꺼내기·바꿔 넣기), 1024(e2fsck), 577(지웠는데 공간이 안 돌아오는 파일).
# 새 각도: 지운 파일 되살리기. ext2 는 지워도 inode 의 블록 목록이 남아 되살릴 수 있다. 커널의 ext4 는 지울 때 extent 를 지워 이 방법이 거의 통하지 않는다.
# 지운 파일 셋(report.pdf·budget.xlsx·photo.jpg) 가운데 report.pdf 나 photo.jpg 하나(무작위)는 지운 뒤 그 블록이 다른 데이터로 덮어써졌다.
#   setup 이 dd 로 그 블록을 덮는다. 정답: /var/tmp/.lab_broken(덮인 이름), /var/tmp/.lab_inos(지운 inode).

R = "/root/rescue"
IMG = f"{R}/disk.img"
DFS = f"debugfs -w -f - {IMG} >/dev/null 2>&1"
SETUP = (f"rm -rf {R} /root/restore /tmp/*.txt /var/tmp/.lab_*; mkdir -p {R} /root/restore /var/tmp/.lab_src && cd /var/tmp/.lab_src && "
         f"truncate -s 64M {IMG} && mkfs.ext2 -q -F -b 4096 {IMG} && "
         "mk() { printf \"$2\" > $1; head -c $(( $(od -An -N2 -tu2 /dev/urandom) % 40000 + 20000 )) /dev/urandom >> $1; }; "
         "mk report.pdf '%%PDF-1.7\\n'; mk budget.xlsx 'PK\\003\\004'; mk photo.jpg '\\377\\330\\377\\340'; "
         "printf '회의록\\n- 백업 점검\\n' > notes.txt; "
         f"sha256sum report.pdf budget.xlsx photo.jpg notes.txt > {R}/SHA256SUMS && "
         f"printf 'mkdir docs\\nwrite report.pdf docs/report.pdf\\nwrite budget.xlsx docs/budget.xlsx\\nwrite photo.jpg docs/photo.jpg\\nwrite notes.txt docs/notes.txt\\nrm docs/report.pdf\\nrm docs/budget.xlsx\\nrm docs/photo.jpg\\n' | {DFS}; "
         "[ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ] && x=report.pdf || x=photo.jpg; echo $x > /var/tmp/.lab_broken; "
         f"ino=$(debugfs -R 'ls -d docs' {IMG} 2>/dev/null | tr -s ' ' '\\n' | grep -B2 -x \"$x\" | sed -n 's/^<\\([0-9]*\\)>$/\\1/p'); "
         f"for blk in $(debugfs -R \"blocks <$ino>\" {IMG} 2>/dev/null); do dd if=/dev/urandom of={IMG} bs=4096 seek=$blk count=1 conv=notrunc status=none; done; "
         f"debugfs -R lsdel {IMG} 2>/dev/null | awk '$2 ~ /^[0-9]+$/ {{print $1}}' | sort -n > /var/tmp/.lab_inos; "
         "cd / && rm -rf /var/tmp/.lab_src")

def sum_of(name):
    return f"$(awk -v n={name} '$2 == n {{print $1}}' {R}/SHA256SUMS)"
def dump_sum(name):
    """이미지 안 docs/name 을 꺼낸 체크섬(debugfs cat)."""
    return f"$(debugfs -R \"cat docs/{name}\" {IMG} 2>/dev/null | sha256sum | cut -d' ' -f1)"

b = SetBuilder(1042, 'debugfs 로 지운 파일 되살리기: 지운 inode 찾기, 지운 이름 보기, 이름으로 꺼내기, 덮어써진 파일 가려내기, 원래 자리에 되살리기',
               '마운트하지 않은 ext2 디스크 이미지에서 실수로 지운 파일을 debugfs 로 되살립니다. lsdel 로 지운 inode 를, ls -d 로 지운 이름을 찾고, dump 로 꺼내 백업 체크섬과 대조해 이미 덮어써진 파일을 가려내고, 온전한 파일만 undel 로 원래 자리에 되돌립니다.',
               'linux', '스토리지', 70, 0, '🛟',
               [{"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}, {"title": "ext4 디스크 구조: inode 와 블록", "url": "https://www.kernel.org/doc/html/latest/filesystems/ext4/index.html"}], 1042)
b.use_case = '파일을 실수로 지웠을 때, 디스크를 더 쓰기 전에 이미지에서 지운 파일을 찾아 온전한 것만 꺼내고 되살릴 수 있어요.'

INTRO = (f'`{IMG}` 는 누군가 `docs/` 아래 파일 몇 개를 실수로 지운 ext2 디스크의 이미지입니다. 지운 뒤에는 디스크를 내려 더 쓰지 않게 했습니다. '
         f'`{R}/SHA256SUMS` 는 지난 백업 때 남긴 원래 파일들의 체크섬입니다. '
         f'`debugfs -R "명령" {IMG}` 는 마운트하지 않고 이미지 안을 봅니다(쓰려면 -w).\n\n')

# 1
b.nt('지운 inode 찾기',
     INTRO + '이미지에서 **지운 inode 번호**를 작은 수부터 한 줄에 하나씩 `/tmp/deleted.txt` 에 쓰세요.',
     'debugfs 의 lsdel 명령은 지웠지만 아직 블록 목록이 남은 inode 를 보여 줍니다. 첫 칸이 inode 번호입니다.',
     f"debugfs -R lsdel {IMG}\ndebugfs -R lsdel {IMG} 2>/dev/null | awk '$2 ~ /^[0-9]+$/ {{print $1}}' | sort -n > /tmp/deleted.txt\ncat /tmp/deleted.txt\n\n# 파일을 지우면 디렉터리 항목과 inode 가 '쓰지 않음' 으로 표시될 뿐, 데이터 블록은 다른 파일이 쓰기 전까지 남는다. 그래서 지운 뒤에는 디스크를 더 쓰지 않는 것이 가장 중요하다",
     SETUP,
     [chk('지운 inode 를 모두, 그것만 적었다', '[ -s /tmp/deleted.txt ] && [ "$(grep -v "^$" /tmp/deleted.txt | sort -n)" = "$(cat /var/tmp/.lab_inos)" ]')])

# 2
b.nt('지운 파일 이름 보기',
     INTRO + 'lsdel 은 이름을 보여 주지 않습니다. `docs` 디렉터리에 남아 있는 **지운 항목의 이름**을 이름순으로 한 줄에 하나씩 `/tmp/names.txt` 에 쓰세요(지우지 않은 파일은 빼고).',
     "debugfs 의 `ls -d` 는 지운 항목까지 보여 주고, 지운 항목의 inode 번호는 <13> 처럼 꺾쇠로 감쌉니다.",
     f"debugfs -R 'ls -d docs' {IMG}\ndebugfs -R 'ls -d docs' {IMG} 2>/dev/null | tr -s ' ' '\\n' | grep -A2 '^<[0-9]*>$' | grep -v -e '^<' -e '^(' -e '^--$' | sort > /tmp/names.txt\ncat /tmp/names.txt\n\n# ls -d 의 한 항목은 \"inode (레코드 길이) 이름\" 이다. 지운 이름은 디렉터리 블록에 남은 흔적이라, 디렉터리에 새 파일을 만들면 덮어써질 수 있다",
     SETUP,
     [chk('지운 이름을 모두, 그것만 적었다', '[ "$(grep -v "^$" /tmp/names.txt 2>/dev/null | sort)" = "$(printf \'budget.xlsx\\nphoto.jpg\\nreport.pdf\\n\')" ]')])

# 3
b.nt('이름으로 찾아 꺼내기',
     INTRO + '가장 급한 것은 `budget.xlsx` 입니다. 이 파일을 이미지에서 꺼내 `/root/restore/budget.xlsx` 로 저장하세요. 이미지는 바꾸지 마세요(꺼내기만).',
     "2번처럼 ls -d 로 budget.xlsx 의 inode 번호를 찾고, debugfs 의 dump 명령에 <번호> 로 넘깁니다. dump 는 읽기만 하니 -w 가 필요 없습니다.",
     f"debugfs -R 'ls -d docs' {IMG}   # <번호> budget.xlsx\nino=$(debugfs -R 'ls -d docs' {IMG} 2>/dev/null | tr -s ' ' '\\n' | grep -B2 -x budget.xlsx | sed -n 's/^<\\([0-9]*\\)>$/\\1/p')\ndebugfs -R \"dump <$ino> /root/restore/budget.xlsx\" {IMG}\nsha256sum /root/restore/budget.xlsx; grep budget {R}/SHA256SUMS\n\n# 꺼낸 파일은 반드시 다른 디스크에 저장한다. 같은 디스크에 쓰면 아직 꺼내지 않은 파일의 블록을 덮어쓸 수 있다",
     SETUP,
     [chk('꺼낸 budget.xlsx 가 원래 파일과 같다', f'[ "$(sha256sum /root/restore/budget.xlsx 2>/dev/null | cut -d" " -f1)" = "{sum_of("budget.xlsx")}" ]'),
      chk('이미지에서는 여전히 지운 상태다', f'[ "$(debugfs -R lsdel {IMG} 2>/dev/null | awk \'$2 ~ /^[0-9]+$/ {{print $1}}\' | sort -n)" = "$(cat /var/tmp/.lab_inos)" ]')])

# 4
b.nt('덮어써진 파일 가려내기',
     INTRO + '지운 파일 셋(`report.pdf`·`budget.xlsx`·`photo.jpg`)을 모두 `/root/restore/` 에 원래 이름으로 꺼내고, 백업 체크섬과 대조해 **이미 다른 데이터로 덮어써져 되살릴 수 없는** 파일의 이름을 `/tmp/broken.txt` 에 쓰세요.',
     f'3번을 세 파일에 되풀이한 뒤, /root/restore 에서 sha256sum -c 로 {R}/SHA256SUMS 와 대조하세요. 꺼내지 않은 파일(notes.txt)은 --ignore-missing 으로 건너뜁니다.',
     f"for f in report.pdf budget.xlsx photo.jpg; do\n  ino=$(debugfs -R 'ls -d docs' {IMG} 2>/dev/null | tr -s ' ' '\\n' | grep -B2 -x $f | sed -n 's/^<\\([0-9]*\\)>$/\\1/p')\n  debugfs -R \"dump <$ino> /root/restore/$f\" {IMG} 2>/dev/null\ndone\ncd /root/restore && sha256sum -c --ignore-missing {R}/SHA256SUMS\nsha256sum -c --ignore-missing {R}/SHA256SUMS 2>/dev/null | awk -F': ' '$2 != \"OK\" {{print $1}}' > /tmp/broken.txt\ncat /tmp/broken.txt\n\n# 덮어써진 파일도 크기와 이름은 그대로 나와 겉보기로는 모른다. 그래서 백업 체크섬이나 파일 머리(%PDF, JPEG 의 ff d8)를 보고 판단한다",
     SETUP,
     [chk('세 파일을 모두 꺼냈다', '[ -s /root/restore/report.pdf ] && [ -s /root/restore/budget.xlsx ] && [ -s /root/restore/photo.jpg ]'),
      chk('덮어써진 파일만 적었다', '[ "$(sed \'s:.*/::\' /tmp/broken.txt 2>/dev/null | grep -v "^$")" = "$(cat /var/tmp/.lab_broken)" ]')])

# 5
b.nt('온전한 파일을 원래 자리에 되살리기',
     INTRO + '덮어써지지 않은 지운 파일들을 이미지 안의 **원래 자리(docs/ 아래 원래 이름)** 에 되살리세요. 덮어써진 파일은 되살리지 마세요(되살려도 내용이 망가져 쓸 수 없는데, 온전한 파일처럼 보여 혼란만 줍니다). 되살린 뒤 파일시스템 점검이 깨끗해야 합니다.',
     '파일마다 먼저 꺼내 체크섬으로 온전한지 확인합니다. debugfs -w 의 `undel <번호> 경로` 는 inode 와 블록을 다시 쓰는 중으로 표시하고 그 경로에 이름을 붙입니다. 끝나면 e2fsck -fn 으로 점검하세요.',
     f"mkdir -p /tmp/chk\nfor f in report.pdf budget.xlsx photo.jpg; do\n  ino=$(debugfs -R 'ls -d docs' {IMG} 2>/dev/null | tr -s ' ' '\\n' | grep -B2 -x $f | sed -n 's/^<\\([0-9]*\\)>$/\\1/p')\n  debugfs -R \"dump <$ino> /tmp/chk/$f\" {IMG} 2>/dev/null\n  (cd /tmp/chk && grep \" $f\\$\" {R}/SHA256SUMS | sha256sum -c --quiet) || continue   # 덮어써진 것은 건너뛴다\n  debugfs -w -R \"undel <$ino> docs/$f\" {IMG}\ndone\ndebugfs -R 'ls -l docs' {IMG}\ne2fsck -fn {IMG}\n\n# undel 은 지운 inode 를 되살리고 블록을 비트맵에 다시 표시한다. 내용만 덮인 블록이면 e2fsck 는 깨끗해도 파일은 쓰레기다. 블록이 이미 다른 파일에 할당됐다면 두 파일이 한 블록을 나눠 쓰게 되어 e2fsck 가 문제 삼는다",
     SETUP,
     [chk('온전한 파일들이 원래 이름으로 돌아왔고 내용이 같다', f'for f in report.pdf budget.xlsx photo.jpg; do [ "$f" = "$(cat /var/tmp/.lab_broken)" ] && continue; [ "{dump_sum("$f")}" = "$(awk -v n=$f \'$2 == n {{print $1}}\' {R}/SHA256SUMS)" ] || exit 1; done'),
      chk('덮어써진 파일은 되살리지 않았다', f'x=$(cat /var/tmp/.lab_broken); ! debugfs -R "ls docs" {IMG} 2>/dev/null | tr -s " " "\\n" | grep -qx "$x"'),
      chk('파일시스템 점검이 깨끗하다', f'e2fsck -fn {IMG} >/dev/null 2>&1')])

b.choice('지운 걸 알아챈 직후',
         '서버의 /data(ext4)에서 중요한 파일을 실수로 지운 것을 방금 알았습니다. 가장 먼저 할 일은 무엇일까요?',
         '지운 파일의 블록이 언제 사라지는지 떠올려 보세요.',
         ['/data 쓰기를 멈추고 디스크 이미지를 떠서 거기서 찾는다', '같은 /data 에 복구 도구를 설치해 바로 돌린다', 'e2fsck -y 로 파일시스템을 고친다', '파일이 다시 생기도록 서비스를 재시작한다'], 0,
         '지운 파일의 블록은 새로 쓰는 데이터에 언제든 덮어써질 수 있습니다. 먼저 그 파일시스템에 쓰는 것을 멈추고(읽기 전용으로 다시 마운트하거나 내리고) dd 등으로 이미지를 떠서 이미지에서 작업합니다. 복구 도구를 같은 디스크에 설치하거나 e2fsck 로 고치면 남은 흔적을 덮어씁니다. ext4 는 지울 때 블록 정보를 지워 debugfs 로 되살리기 어렵고, photorec 처럼 내용으로 찾는 도구를 씁니다.')

b.fill('지운 inode 목록 보기',
       'ext2 이미지에서 지운 inode 목록을 보려 합니다. 빈칸을 고르세요.',
       'debugfs 의 명령 가운데 list deleted 를 줄인 것입니다.',
       "debugfs -R {0} disk.img",
       ['lsdel', 'undel', 'dump', 'stat'], [0],
       '`lsdel` 은 지운 inode 를 보여 줍니다. `undel <번호> 경로` 는 되살리고, `dump <번호> 파일` 은 내용을 꺼내고, `stat <번호>` 는 inode 정보를 봅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 첫 칸이 inode 번호다. 마지막의 "3 deleted inodes found" 는 개수라 적지 않는다
debugfs -R lsdel /root/rescue/disk.img

printf '%s\\n' 13 14 15 > /tmp/deleted.txt

# 파일을 지우면 디렉터리 항목과 inode 가 '쓰지 않음' 으로 표시될 뿐, 데이터 블록은 다른 파일이 쓰기 전까지 남는다. 그래서 지운 뒤에는 디스크를 더 쓰지 않는 것이 가장 중요하다''',
    2: '''# 번호가 <13> 처럼 꺾쇠로 싸인 것이 지운 항목이다
debugfs -R 'ls -d docs' /root/rescue/disk.img

printf '%s\\n' budget.xlsx photo.jpg report.pdf > /tmp/names.txt

# ls -d 의 한 항목은 "inode (레코드 길이) 이름" 이다. 지운 이름은 디렉터리 블록에 남은 흔적이라, 디렉터리에 새 파일을 만들면 덮어써질 수 있다''',
    3: '''# budget.xlsx 의 번호는 <14> 다
debugfs -R 'ls -d docs' /root/rescue/disk.img
debugfs -R 'dump <14> /root/restore/budget.xlsx' /root/rescue/disk.img

# 백업 체크섬과 같은지 본다
sha256sum /root/restore/budget.xlsx
grep budget /root/rescue/SHA256SUMS

# 꺼낸 파일은 반드시 다른 디스크에 저장한다. 같은 디스크에 쓰면 아직 꺼내지 않은 파일의 블록을 덮어쓸 수 있다''',
    4: EX + '''# 지운 파일 셋의 번호를 보고 하나씩 꺼낸다
debugfs -R 'ls -d docs' /root/rescue/disk.img
debugfs -R 'dump <13> /root/restore/report.pdf' /root/rescue/disk.img
debugfs -R 'dump <14> /root/restore/budget.xlsx' /root/rescue/disk.img
debugfs -R 'dump <15> /root/restore/photo.jpg' /root/rescue/disk.img

# FAILED 가 덮어써진 파일이다. report.pdf 일 수도, photo.jpg 일 수도 있다
cd /root/restore
sha256sum -c --ignore-missing /root/rescue/SHA256SUMS

echo photo.jpg > /tmp/broken.txt

# 덮어써진 파일도 크기와 이름은 그대로 나와 겉보기로는 모른다. 그래서 백업 체크섬이나 파일 머리(%PDF, JPEG 의 ff d8)를 보고 판단한다''',
    5: EX + '''# 4번처럼 먼저 꺼내 어느 것이 덮어써졌는지 본다
mkdir -p /tmp/chk
cd /tmp/chk
debugfs -R 'ls -d docs' /root/rescue/disk.img
debugfs -R 'dump <13> report.pdf' /root/rescue/disk.img
debugfs -R 'dump <14> budget.xlsx' /root/rescue/disk.img
debugfs -R 'dump <15> photo.jpg' /root/rescue/disk.img
sha256sum -c --ignore-missing /root/rescue/SHA256SUMS

# OK 가 나온 두 파일만 되살린다. photo.jpg 가 FAILED 였다면 이렇다
debugfs -w -R 'undel <14> docs/budget.xlsx' /root/rescue/disk.img
debugfs -w -R 'undel <13> docs/report.pdf' /root/rescue/disk.img

debugfs -R 'ls -l docs' /root/rescue/disk.img
e2fsck -fn /root/rescue/disk.img

# undel 은 지운 inode 를 되살리고 블록을 비트맵에 다시 표시한다. 내용만 덮인 블록이면 e2fsck 는 깨끗해도 파일은 쓰레기다. 블록이 이미 다른 파일에 할당됐다면 두 파일이 한 블록을 나눠 쓰게 되어 e2fsck 가 문제 삼는다''',
})

if __name__ == '__main__':
    preview(b)
