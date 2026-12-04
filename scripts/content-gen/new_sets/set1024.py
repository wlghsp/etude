import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1024: 스토리지 단원 70 쉬운 실습 — 퀴즈 444(fsck 로 파일시스템 점검하기) 바로 뒤, 퀴즈 445 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다(20.7%). 코디네이터 경유 방침: 진짜 명령 실습 우선. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: 마운트는 못 하지만 e2fsck·debugfs 는 이미지 파일에 진짜로 돈다. 손상은 setup 이 debugfs -w 로 만든다(2026-12-04 컨테이너에서 확인):
#   sif links_count 3 / clri → e2fsck -fp 가 고치고 종료 코드 1. unlink(디렉터리 항목만 지움) → -fp 는 UNEXPECTED INCONSISTENCY 로 종료 코드 4, -fy 는 lost+found 에 #inode 로 붙인다.
# 비교한 세트: 444(fsck 옵션·종료 코드 퀴즈), 579(백업 슈퍼블록 복구·fsck 출력에서 inode 찾기), 1005(손상된 이미지 찾기), 1022(debugfs cat/write).
# 새 각도: -n 으로 건드리지 않고 점검해 종료 코드 남기기, -p 로 자동으로 고칠 수 있는 것과 사람이 봐야 하는 것 나누기,
#   -y 로 고치며 기록 남기기, lost+found 에 붙은 파일을 원래 자리로 되돌리기.

I = "/srv/disks"
PREP = f"rm -rf {I} /tmp/src /tmp/*.txt /var/log/fsck-*.log /var/tmp/.lab_answer /var/tmp/.lab_img_sha; mkdir -p {I}"

# 데이터 디스크: report.txt 의 디렉터리 항목만 지워 주인 없는 inode 를 만든다
DATA = (PREP + "; mkdir -p /tmp/src/data; tok=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n'); "
        "echo \"REPORT-2026Q4 $tok\" > /tmp/src/data/report.txt; echo 'NOTES keep' > /tmp/src/data/notes.txt; "
        f"truncate -s 16M {I}/data.img; mke2fs -q -t ext4 -d /tmp/src {I}/data.img; rm -rf /tmp/src; "
        f"debugfs -w -R 'unlink /data/report.txt' {I}/data.img >/dev/null 2>&1")
S1 = DATA + f"; sha256sum {I}/data.img | cut -d' ' -f1 > /var/tmp/.lab_img_sha"
S3 = DATA

# 디스크 다섯 개: 0 깨끗함, 1 -p 가 고칠 수 있음, 2 사람이 봐야 함(주인 없는 inode)
S2 = (PREP + "; mkdir -p /tmp/src/data; echo a > /tmp/src/data/a.txt; echo b > /tmp/src/data/b.txt; "
      "set -- $(awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) 'BEGIN{srand(s); for(i=0;i<5;i++) a[i]=int(rand()*3); p=int(rand()*5); q=(p+1+int(rand()*4))%5; a[p]=2; a[q]=1; for(i=0;i<5;i++) printf \"%d \", a[i]}'); "
      "for n in web db log cache mail; do st=$1; shift; "
      f"truncate -s 8M {I}/$n.img; mke2fs -q -t ext4 -d /tmp/src {I}/$n.img; "
      f"case $st in 1) if [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ]; then debugfs -w -R 'sif /data/b.txt links_count 3' {I}/$n.img; else debugfs -w -R 'clri /data/b.txt' {I}/$n.img; fi >/dev/null 2>&1;; "
      f"2) debugfs -w -R 'unlink /data/a.txt' {I}/$n.img >/dev/null 2>&1; echo $n.img >> /var/tmp/.lab_answer;; esac; done; "
      "rm -rf /tmp/src; sort -o /var/tmp/.lab_answer /var/tmp/.lab_answer")

# 이미 고친 디스크: report·notes 둘 다 lost+found 에 #inode 로 붙어 있다
S4 = (PREP + "; mkdir -p /tmp/src/data; tok=$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \\n'); "
      "echo \"REPORT-2026Q4 $tok\" > /tmp/src/data/report.txt; echo \"REPORT-2026Q4 $tok\" > /var/tmp/.lab_answer; "
      "echo \"NOTES $(head -c 4 /dev/urandom | od -An -tx1 | tr -d ' \\n')\" > /tmp/src/data/notes.txt; "
      f"truncate -s 16M {I}/data.img; mke2fs -q -t ext4 -d /tmp/src {I}/data.img; rm -rf /tmp/src; "
      f"debugfs -w -R 'unlink /data/report.txt' {I}/data.img >/dev/null 2>&1; debugfs -w -R 'unlink /data/notes.txt' {I}/data.img >/dev/null 2>&1; "
      f"e2fsck -fy {I}/data.img >/dev/null 2>&1; true")

CLEAN = f"e2fsck -fn {I}/data.img >/dev/null 2>&1"
def dcat(path):
    return f'debugfs -R "cat {path}" {I}/data.img 2>/dev/null'

b = SetBuilder(1024, 'e2fsck 손연습: 건드리지 않고 점검하기, 자동으로 고칠 것과 사람이 볼 것 나누기, 기록 남기며 고치기, lost+found 에서 되돌리기',
               '앞 퀴즈에서 본 fsck 의 옵션과 종료 코드를 진짜 e2fsck 로 확인합니다. 마운트하지 않은 이미지 파일에 손상을 미리 만들어 두었습니다.',
               'linux', '스토리지', 70, 0, '🩺',
               [{"title": "e2fsck(8)", "url": "https://man7.org/linux/man-pages/man8/e2fsck.8.html"}, {"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}], 1024)
b.use_case = '부팅 중 fsck 가 멈췄을 때, 디스크 여러 개를 한꺼번에 점검할 때, 점검 뒤 사라진 파일이 lost+found 에 있을 때 써요.'

# 1
b.nt('건드리지 않고 점검만 하기',
     f'`{I}/data.img` 에 문제가 있다는 보고가 왔습니다. 고치기 전에 상태부터 봐야 합니다. 이미지를 전혀 바꾸지 않고 강제로 끝까지 점검한 뒤, e2fsck 의 종료 코드를 `/tmp/fsck_rc.txt` 에 숫자만 적으세요.',
     '모든 질문에 "아니요"로 답하는 옵션이 있습니다. 깨끗하다고 표시된 파일시스템도 끝까지 보게 하는 옵션도 함께 주세요. 종료 코드는 바로 다음 명령에서 $? 로 봅니다.',
     f"e2fsck -fn {I}/data.img\necho $? > /tmp/fsck_rc.txt\ncat /tmp/fsck_rc.txt\n\n# -n 은 읽기 전용으로 열어 아무것도 고치지 않는다. 종료 코드 4 는 '고치지 못한 오류가 남았다'는 뜻이다. 1 은 고쳤음, 0 은 문제없음",
     S1,
     [chk('이미지가 바뀌지 않았다', f'[ "$(sha256sum {I}/data.img | cut -d" " -f1)" = "$(cat /var/tmp/.lab_img_sha)" ]'),
      chk('종료 코드를 바르게 적었다', f'e2fsck -fn {I}/data.img >/dev/null 2>&1; rc=$?; [ "$(tr -d " \\n" < /tmp/fsck_rc.txt)" = "$rc" ]')])

# 2
b.nt('자동으로 고칠 것과 사람이 볼 것 나누기',
     f'부팅 때처럼 `{I}` 의 이미지 다섯 개를 한꺼번에 점검하려 합니다. 각 이미지를 사람에게 묻지 않고 안전한 것만 고치는 방식으로 강제 점검하세요. 그 방식으로 고치지 못하고 사람이 직접 봐야 하는 이미지의 파일 이름(예: `web.img`)을 한 줄에 하나씩 `/tmp/manual.txt` 에 적으세요.',
     '-p(preen)는 안전하게 고칠 수 있는 것만 고치고, 나머지는 "UNEXPECTED INCONSISTENCY; RUN fsck MANUALLY" 를 내며 종료 코드 4 로 끝납니다. 종료 코드에 4 가 들어 있는지는 $(( rc & 4 )) 로 봅니다.',
     f"cd {I}\nfor f in *.img; do e2fsck -fp \"$f\"; rc=$?; [ $(( rc & 4 )) -ne 0 ] && echo \"$f\" >> /tmp/manual.txt; done\ncat /tmp/manual.txt\n\n# 부팅 때 fsck 는 -p 로 돈다. 4 가 나오면 부팅이 멈추고 관리자가 -p 없이 직접 돌려야 한다. 종료 코드는 비트를 더한 값이라 1+4=5 도 가능하다",
     S2,
     [chk('사람이 봐야 할 이미지를 모두, 그것만 적었다', f'[ -s /tmp/manual.txt ] && [ "$(xargs -n1 basename < /tmp/manual.txt | sort -u)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('나머지 이미지는 깨끗하다', f'for f in {I}/*.img; do grep -qx "$(basename $f)" /var/tmp/.lab_answer && continue; e2fsck -fn $f >/dev/null 2>&1 || exit 1; done')])

# 3
b.nt('기록을 남기며 고치기',
     f'1번의 `{I}/data.img` 를 이제 고칩니다. 모든 질문에 "예"로 답하며 강제로 점검해 고치고, 화면에 나온 내용 전체(오류 메시지 포함)를 `/var/log/fsck-data.log` 에 남기세요. 나중에 무엇을 고쳤는지 확인하려는 것입니다.',
     '"예"로 답하는 옵션은 -y 입니다. 표준 출력과 표준 오류를 함께 파일로 보내세요. 고친 뒤 -n 으로 다시 점검해 종료 코드 0 을 확인합니다.',
     f"e2fsck -fy {I}/data.img > /var/log/fsck-data.log 2>&1\necho $?\ncat /var/log/fsck-data.log\ne2fsck -fn {I}/data.img; echo $?\n\n# -y 는 위험한 수정도 묻지 않고 한다. 중요한 디스크면 먼저 dd 로 이미지를 떠 두고 그 사본에서 시험한다",
     S3,
     [chk('파일시스템이 깨끗하다', CLEAN),
      chk('기록에 무엇을 고쳤는지 남았다', 'grep -q "Unattached inode" /var/log/fsck-data.log && grep -q "FILE SYSTEM WAS MODIFIED" /var/log/fsck-data.log')])

# 4
b.nt('lost+found 에서 원래 자리로 되돌리기',
     f'fsck 가 `{I}/data.img` 를 고친 뒤 `/data/report.txt` 와 `/data/notes.txt` 가 사라지고, 두 파일이 `/lost+found` 에 `#번호` 이름으로 붙었습니다. 마운트하지 않고 debugfs 로 두 파일을 원래 이름으로 `/data` 아래에 되돌리고, `/lost+found` 는 비우세요. 보고서는 내용이 `REPORT` 로 시작합니다. 파일시스템은 깨끗해야 합니다.',
     'debugfs -R "ls -l /lost+found" 로 번호를 보고, cat 으로 내용을 확인합니다. -w 로 열면 ln 으로 inode 에 새 이름을 붙이고 unlink 로 옛 이름만 뗄 수 있습니다. ln 은 링크 수를 늘리지 않으니, 새 이름을 붙이고 옛 이름을 떼면 링크 수가 맞습니다.',
     f"debugfs -R 'ls -l /lost+found' {I}/data.img\nfor n in $(debugfs -R 'ls /lost+found' {I}/data.img 2>/dev/null | grep -o '#[0-9]*' | tr -d '#'); do\n  if debugfs -R \"cat <$n>\" {I}/data.img 2>/dev/null | grep -q '^REPORT'; then name=report.txt; else name=notes.txt; fi\n  debugfs -w -R \"ln <$n> /data/$name\" {I}/data.img\n  debugfs -w -R \"unlink /lost+found/#$n\" {I}/data.img\ndone\ne2fsck -fn {I}/data.img; echo $?\n\n# 마운트할 수 있다면 mv /mnt/lost+found/#14 /mnt/data/report.txt 한 줄이면 된다. lost+found 의 파일은 이름만 잃었을 뿐 내용과 inode 는 그대로다",
     S4,
     [chk('보고서가 원래 자리에 있다', f'[ "$({dcat("/data/report.txt")})" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('메모도 원래 자리에 있다', f'{dcat("/data/notes.txt")} | grep -q "^NOTES "'),
      chk('lost+found 가 비었다', f'! debugfs -R "ls /lost+found" {I}/data.img 2>/dev/null | grep -q "#"'),
      chk('파일시스템이 깨끗하다', CLEAN)])

b.choice('fsck 가 멈추고 "RUN fsck MANUALLY" 가 나왔을 때',
         '부팅 중 fsck 가 "UNEXPECTED INCONSISTENCY; RUN fsck MANUALLY" 를 내고 멈췄습니다. 이 말의 뜻으로 맞는 것은?',
         '부팅 때 fsck 가 어떤 옵션으로 도는지 떠올려 보세요.',
         ['-p 로 안전하게 고칠 수 없는 문제가 있어 사람이 -p 없이 직접 점검해야 한다', '디스크가 물리적으로 고장 났다', '파일시스템이 마운트되어 있어 점검할 수 없다', 'fsck 가 이미 모두 고쳤으니 다시 부팅하면 된다'], 0,
         '부팅 때 fsck 는 -p(preen)로 돌아 안전한 것만 고칩니다. 판단이 필요한 문제를 만나면 종료 코드 4 로 멈추고 관리자에게 넘깁니다. 이때 e2fsck -f 로 직접 돌려 질문을 보며 고치거나, 먼저 이미지를 떠 둔 뒤 -y 를 씁니다.')

b.fill('묻지 않고 안전한 것만 고치기',
       '여러 디스크를 사람 없이 점검하되, 위험한 수정은 하지 않게 하려 합니다. 빈칸을 고르세요.',
       '부팅 스크립트가 쓰는 옵션입니다.',
       'e2fsck -f {0} /dev/vdb1',
       ['-p', '-y', '-n', '-c'], [0],
       '`-p` 는 안전한 수정만 묻지 않고 하고, 나머지는 종료 코드 4 로 멈춥니다. `-y` 는 모든 질문에 예라고 답해 위험한 수정도 합니다. `-n` 은 아무것도 고치지 않고, `-c` 는 badblocks 로 불량 블록을 찾습니다.')

if __name__ == '__main__':
    preview(b)
