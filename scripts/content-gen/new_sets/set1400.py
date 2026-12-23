import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1400: 리눅스 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스) 실습 전용 세트(터미널 5, 퀴즈 없음). 쉬운 난이도. 뒤에 둘 세트: 127(파일과 폴더 명령 한 줄씩 1/2, display_order 36).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md). 형제 세트 1401(같은 단원, 권한·링크)과 나눠 만든다.
# 비교한 세트(리눅스 터미널 문제 제목 1037개 전부 + 단원 51 의 퀴즈·실습 본문):
#   127·259(rm·mv·cp 기본 퀴즈), 1·2·21·65(rm·chmod·chown·umask 기초), 347·642·661(공백이 든 이름, find -print0), 641(하드 링크와 inode),
#   10·65·661(chmod 600·755, 폴더·파일 권한 나눠 맞추기), 688(권한만 바뀐 파일, chmod X), 733(chown 뒤 setuid, 옛 UID 소유권), 652(umask 스크립트),
#   517·681(nobody 로 Permission denied 원인 찾기, 링크 너머 막힌 폴더), 515(서비스 기동 실패), 678(ls -l 칸·etime·STOP/CONT·pkill -u·stat -c),
#   229·3·16(ps·pgrep·kill 기초), 652(/proc environ·cwd), 796(HUP·락·남은 그룹), 708(옮긴 로그에 쓰는 프로세스).
# 겹치지 않게 고른 것:
#   1 이름이 '-' 로 시작해 rm 이 옵션으로 읽는 파일 지우기(`--`, `./`). 공백 이름(347·642·661)과 다른 함정이다.
#     738:8(퀴즈: - 로 시작하는 파일이 든 폴더에서 rm * 의 결과 예측)과는 결과를 고르는 것 대 직접 골라 지우는 것으로 각도가 다르다.
#   2 칠 수 없는 제어 문자가 든 이름을 inode 번호로 지우기(find -inum -delete). 641 은 하드 링크의 inode 를 보는 것뿐이다.
#   3 새 설정 파일의 소유자·그룹·권한을 옛 파일과 똑같이 맞추기(chown/chmod --reference). 기존 chown·chmod 문제는 값을 직접 준다.
#   4 chmod -R 777 사고를 미리 남긴 권한 기록대로 되돌리기(while read). 661 은 규칙(폴더 755·파일 644)으로 맞추는 쪽이다.
#   5 로그를 못 쓰는 프로세스가 어느 계정으로 도는지 ps 로 읽고 로그 폴더 주인만 맞추기. 517 은 학습자 자신의 접근, 515 는 systemd 기동 실패다.
# 샌드박스 linux(etude-linux, Ubuntu 22.04, 학습자 root, sh=dash, file·pstree 없음). 다른 계정 시험은 runuser.
# 무작위 값(이름 번호·제어 문자·소유자·권한·계정)은 setup 이 정하고 기대값은 /var/tmp/.lab1400_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# pgrep/pkill -f 패턴은 ^bash 로 고정해 setup·채점 셸(sh -c ...)과 맞지 않게 한다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


RND = 'R=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); '
CLEAN = ("pkill -9 -f '^bash /srv/lab/app/bin/' 2>/dev/null; sleep 0.2; rm -rf /srv/lab /var/tmp/.lab1400_*; umask 022; mkdir -p /srv/lab; chmod 755 /srv/lab; ")

# 1 이름이 - 로 시작하는 파일
S1 = CLEAN + RND + (
    "D=/srv/lab/upload; mkdir -p $D; cd $D; "
    "for f in backup-$R.tmp old.log n.txt report-$R.csv .keep; do echo keep-$f > ./$f; done; "
    "set -- -backup-$R.tmp --old.log -n; k=$(( R % 2 )); [ $k = 0 ] && set -- -backup-$R.tmp --old.log; "
    "for f in \"$@\"; do echo junk > ./$f; done; "
    "md5sum -- backup-$R.tmp old.log n.txt report-$R.csv .keep > /var/tmp/.lab1400_1")

# 2 칠 수 없는 이름 — 제어 문자가 섞인 report.csv
S2 = CLEAN + RND + (
    "D=/srv/lab/export; mkdir -p $D; cd $D; "
    "printf 'id,amount\\n1,%s\\n' $R > report.csv; echo 'monthly summary' > summary.txt; "
    "c=$(( R % 5 + 1 )); bad=$(printf \"report\\\\00$c.csv\"); printf 'broken\\n' > \"$bad\"; "
    "md5sum report.csv summary.txt > /var/tmp/.lab1400_2; touch -d '2026-11-30 09:15:00' report.csv summary.txt; stat -c '%i %y %n' report.csv summary.txt > /var/tmp/.lab1400_2i")

# 3 같은 소유자·그룹·권한으로 맞추기
S3 = CLEAN + RND + (
    "id appsvc >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin appsvc; "
    "set -- appsvc www-data daemon; i=$(( R % 3 + 1 )); eval U=\\${$i}; "
    "set -- appsvc adm www-data; i=$(( R / 3 % 3 + 1 )); eval G=\\${$i}; "
    "set -- 640 600 660 604; i=$(( R / 9 % 4 + 1 )); eval M=\\${$i}; "
    "D=/srv/lab/conf; mkdir -p $D; cd $D; "
    "printf 'port=8080\\nworkers=4\\n' > app.conf; chown $U:$G app.conf; chmod $M app.conf; "
    "printf 'port=8080\\nworkers=%s\\n' $(( R % 7 + 5 )) > app.conf.new; chmod 644 app.conf.new; "
    "echo \"$U $G $M\" > /var/tmp/.lab1400_3; md5sum app.conf app.conf.new > /var/tmp/.lab1400_3m")

# 4 권한 기록으로 되돌리기
S4 = CLEAN + RND + (
    "D=/srv/lab/site; mkdir -p $D/css $D/bin $D/private $D/upload; cd $D; "
    "echo '<h1>hi</h1>' > index.html; echo 'body{}' > css/main.css; printf '#!/bin/sh\\necho deploy\\n' > bin/deploy.sh; "
    "printf '#!/bin/sh\\necho backup\\n' > bin/backup.sh; echo 'KEY' > private/key.pem; echo 'pw' > private/db.pass; echo x > upload/.gitkeep; "
    "pick() { n=$2; set -- $1; i=$(( n % $# + 1 )); eval echo \\${$i}; }; "
    "chmod $(pick '755 750' $R) .; chmod $(pick '755 750 700' $((R/2))) bin; chmod 700 private; chmod $(pick '755 775 770' $((R/5))) upload; chmod 755 css; "
    "chmod $(pick '644 640' $((R/7))) index.html css/main.css; chmod $(pick '755 750 700' $((R/11))) bin/deploy.sh; chmod $(pick '750 700 755' $((R/13))) bin/backup.sh; "
    "chmod 600 private/key.pem; chmod $(pick '600 640' $((R/17))) private/db.pass; chmod $(pick '644 664 640' $((R/19))) upload/.gitkeep; "
    "find . -printf '%m %p\\n' | sort -k2 > /srv/lab/perms-before.txt; cp /srv/lab/perms-before.txt /var/tmp/.lab1400_4; "
    "chmod -R 777 $D")

# 5 로그를 못 쓰는 서비스
WRITER = '#!/bin/bash\n# 보고서 서비스: 0.3초마다 로그 한 줄\nwhile :; do echo "$(date +%s) report tick" >> /srv/lab/app/logs/report.log 2>/dev/null; sleep 0.3; done\n'
CLEANER = '#!/bin/bash\n# 정리 서비스: 1초마다 임시 파일을 지운다\nwhile :; do rm -f /srv/lab/app/tmp/*.part 2>/dev/null; sleep 1; done\n'
S5 = CLEAN + RND + (
    "for u in rptsvc syncsvc mailsvc; do id $u >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin $u; done; "
    "set -- rptsvc syncsvc mailsvc; i=$(( R % 3 + 1 )); eval U=\\${$i}; j=$(( i % 3 + 1 )); eval V=\\${$j}; "
    "mkdir -p /srv/lab/app/bin /srv/lab/app/logs /srv/lab/app/tmp; chmod 777 /srv/lab/app/tmp; "
    + put('/srv/lab/app/bin/report.sh', WRITER) + "; " + put('/srv/lab/app/bin/cleaner.sh', CLEANER) + "; "
    "chmod 755 /srv/lab/app/bin/*.sh; md5sum /srv/lab/app/bin/report.sh > /var/tmp/.lab1400_5m; "
    "setsid runuser -u $U -- bash /srv/lab/app/bin/report.sh </dev/null >/dev/null 2>&1 & "
    "setsid runuser -u $V -- bash /srv/lab/app/bin/cleaner.sh </dev/null >/dev/null 2>&1 & "
    "for k in 1 2 3 4 5 6 7 8 9 10; do p=$(pgrep -o -f '^bash /srv/lab/app/bin/report.sh'); [ -n \"$p\" ] && break; sleep 0.2; done; "
    "echo $p > /var/tmp/.lab1400_5p; echo $U > /var/tmp/.lab1400_5u")

ALIVE5 = ('p=$(cat /var/tmp/.lab1400_5p); [ -n "$p" ] && [ -d /proc/$p ] && ! grep -q "^[0-9]* ([^)]*) Z" /proc/$p/stat '
          '&& tr "\\0" " " < /proc/$p/cmdline | grep -q "^bash /srv/lab/app/bin/report.sh"')

b = SetBuilder(1400, '한 줄씩 손연습 6: 대시로 시작하는 이름, inode 로 지우기, 같은 권한으로 맞추기, 권한 기록으로 되돌리기, 로그를 못 쓰는 서비스',
               '파일·권한·프로세스 명령을 현장에서 자주 만나는 상황에 한 줄씩 써 봅니다. rm 이 옵션으로 읽어 버리는 이름과 칠 수 없는 이름을 지우고, '
               '새 설정 파일을 옛 파일과 같은 소유자·권한으로 맞추고, 실수로 바꾼 권한을 기록대로 되돌리고, 로그를 못 쓰는 서비스가 어느 계정으로 도는지 찾아 고칩니다.',
               'linux', '리눅스', 51, 36, '🧰',
               [{"title": "rm(1)", "url": "https://man7.org/linux/man-pages/man1/rm.1.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "chown(1)", "url": "https://man7.org/linux/man-pages/man1/chown.1.html"},
                {"title": "chmod(1)", "url": "https://man7.org/linux/man-pages/man1/chmod.1.html"},
                {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"}], 1400)
b.use_case = '이상한 이름의 파일을 안전하게 지우고, 권한·소유자를 다른 파일이나 기록에 맞춰 되돌리고, 서비스 계정 권한 문제를 ps 로 찾아 고칠 수 있어요.'

# 1
b.nt('이름이 - 로 시작하는 파일 지우기',
     '업로드 폴더 `/srv/lab/upload` 에 이름이 `-` 로 시작하는 쓰레기 파일이 생겼습니다. `rm -backup-...tmp` 처럼 치면 `rm` 이 이름을 **옵션**으로 읽어 오류가 납니다.\n\n'
     '이름이 `-` 로 시작하는 파일만 **모두** 지우세요. 이름이 비슷한 다른 파일(`backup-...tmp`, `old.log` 등)과 숨김 파일은 그대로 두어야 합니다.',
     '`ls -A` 로 먼저 목록을 보세요. 많은 명령은 "여기서부터는 옵션이 아니다"라는 표시를 받습니다(`man rm` 맨 아래). 이름 앞에 경로를 붙여 `-` 로 시작하지 않게 하는 방법도 있습니다.',
     "cd /srv/lab/upload\nls -A\nrm -- -*          # -- 뒤는 모두 파일 이름으로 읽는다\n# rm ./-*        # 이렇게 경로를 붙여도 된다\nls -A\n\n"
     "# rm -backup-1.tmp 는 -b, -a ... 같은 옵션 묶음으로 읽혀 'invalid option' 이 난다. -- 나 ./ 로 이름임을 알려 준다",
     S1, [chk('- 로 시작하는 파일이 남지 않았다', '[ -d /srv/lab/upload ] && [ -z "$(ls -A /srv/lab/upload | grep "^-")" ]'),
          chk('다른 파일과 숨김 파일은 그대로다', 'cd /srv/lab/upload && md5sum -c --quiet /var/tmp/.lab1400_1 >/dev/null 2>&1 && [ "$(ls -A | wc -l)" = 5 ]')])

# 2
b.nt('칠 수 없는 이름의 파일을 inode 번호로 지우기',
     '`/srv/lab/export` 를 `ls` 로 보면 `report.csv` 옆에 `\'report\'$\'\\001\'\'.csv\'` 처럼 따옴표와 `$\'...\'` 로 감싼 이상한 이름이 하나 더 있습니다. 이름 가운데에 **화면에 보이지 않는 제어 문자**가 섞인 깨진 파일이고(숫자는 실행마다 다를 수 있습니다), `ls` 는 그런 글자를 이렇게 바꿔 적어 보여 줍니다. 이 표기를 그대로 옮겨 치기는 번거롭고 틀리기 쉽습니다.\n\n'
     '깨진 파일만 지우세요. 진짜 `report.csv` 와 `summary.txt` 는 **그 파일 그대로**(지웠다 새로 만들지 말고) 남겨야 합니다.\n\n'
     '파일에는 이름과 따로 **inode 번호**가 있습니다. 이름을 칠 수 없을 때는 이 번호로 파일을 고를 수 있습니다.',
     '`ls` 에 inode 번호를 함께 보여 주는 옵션이 있습니다. 번호를 알았으면 `find` 에서 inode 번호로 고르는 조건과 찾은 것을 지우는 동작을 찾아보세요(`man find`).',
     "cd /srv/lab/export\nls -li                       # 맨 앞 칸이 inode 번호\n"
     "n=$(ls -i | grep report | grep -v ' report.csv$' | awk '{print $1}')   # 화면에서는 눈으로 번호를 고르면 된다\n"
     "find . -maxdepth 1 -inum \"$n\" -delete\nls -li\n\n# 이름이 아니라 inode 번호로 골랐으니 이름에 무슨 글자가 섞였든 상관없다. 지우기 전에 -delete 를 빼고 먼저 찾기만 해 보면 안전하다",
     S2, [chk('깨진 파일이 없어졌다', 'cd /srv/lab/export && [ "$(ls -A | wc -l)" = 2 ]'),
          chk('진짜 보고서와 요약은 그 파일 그대로다', 'cd /srv/lab/export && md5sum -c --quiet /var/tmp/.lab1400_2 >/dev/null 2>&1 && [ "$(stat -c "%i %y %n" report.csv summary.txt)" = "$(cat /var/tmp/.lab1400_2i)" ]')])

# 3
b.nt('새 설정 파일을 옛 파일과 같은 소유자·권한으로 맞추기',
     '`/srv/lab/conf/app.conf` 를 바꿀 새 파일 `app.conf.new` 를 root 로 만들었더니 소유자·그룹이 root 이고 권한이 `644` 입니다. 바꿔 넣기 전에 **소유자, 그룹, 권한을 `app.conf` 와 똑같이** 맞춰야 합니다.\n\n'
     '`app.conf.new` 의 세 가지를 `app.conf` 와 같게 만드세요. 두 파일의 **내용**과 `app.conf` 자체는 바꾸지 않습니다. (아직 이름을 바꿔 넣지는 않습니다)',
     '`ls -l` 로 두 파일을 비교해 보세요. 값을 읽어 옮겨 적어도 되지만, `chown` 과 `chmod` 에는 **다른 파일의 값을 그대로 따라 하게** 하는 옵션이 있습니다(`man chown`).',
     "cd /srv/lab/conf\nls -l app.conf app.conf.new\nchown --reference=app.conf app.conf.new\nchmod --reference=app.conf app.conf.new\nls -l app.conf app.conf.new\n\n"
     "# --reference 는 소유자·그룹(chown), 권한(chmod)을 기준 파일에서 그대로 가져온다. 값을 손으로 옮겨 적다 생기는 실수가 없다",
     S3, [chk('새 파일의 소유자·그룹·권한이 옛 파일과 같다', '[ "$(stat -c "%U %G %a" /srv/lab/conf/app.conf.new 2>/dev/null)" = "$(cat /var/tmp/.lab1400_3)" ]'),
          chk('옛 파일과 두 파일의 내용은 그대로다', 'cd /srv/lab/conf && md5sum -c --quiet /var/tmp/.lab1400_3m >/dev/null 2>&1 && [ "$(stat -c "%U %G %a" app.conf)" = "$(cat /var/tmp/.lab1400_3)" ]')])

# 4
b.nt('chmod -R 777 사고를 권한 기록대로 되돌리기',
     '누군가 `chmod -R 777 /srv/lab/site` 를 실행해 사이트 폴더의 모든 파일·폴더 권한이 `777` 이 됐습니다. 다행히 사고 전에 남겨 둔 권한 기록 `/srv/lab/perms-before.txt` 가 있습니다.\n\n'
     '기록 파일은 한 줄에 `권한 경로` 꼴이고, 경로는 `/srv/lab/site` 안에서 본 상대 경로(`./bin/deploy.sh` 처럼)입니다. 이 기록대로 **모든 파일과 폴더의 권한을 되돌리세요.** 파일을 지우거나 새로 만들지 않습니다.',
     '`cat` 으로 기록을 먼저 보세요. 한 줄씩 읽어 두 칸을 변수로 나눠 받는 반복문(`while read 변수1 변수2`)을 쓰면 줄 수가 많아도 한 번에 됩니다. 경로가 상대 경로이니 어느 폴더에서 실행할지 생각해 보세요.',
     "cat /srv/lab/perms-before.txt\ncd /srv/lab/site\nwhile read m f; do chmod \"$m\" \"$f\"; done < /srv/lab/perms-before.txt\nfind . -printf '%m %p\\n' | sort -k2 | diff - /srv/lab/perms-before.txt && echo 같다\n\n"
     "# chmod -R 755 같은 한 번의 명령으로는 private(700)·key.pem(600)처럼 서로 다른 권한을 되살릴 수 없다. 큰 작업 전에 find -printf '%m %p' 로 권한을 남겨 두면 이렇게 되돌릴 수 있다",
     S4, [chk('모든 파일·폴더의 권한이 기록과 같다', 'cd /srv/lab/site && find . -printf "%m %p\\n" | sort -k2 | cmp -s - /var/tmp/.lab1400_4')])

# 5
b.nt('로그를 못 쓰는 서비스: 어느 계정으로 도는지 보고 폴더 주인 맞추기',
     '보고서 서비스 `/srv/lab/app/bin/report.sh` 가 백그라운드에서 돌고 있는데 `/srv/lab/app/logs/report.log` 가 생기지 않습니다. 서비스는 root 가 아닌 **서비스 계정**으로 돌고 있어서 root 소유의 `logs` 폴더에 쓸 수 없기 때문입니다.\n\n'
     '서비스가 **어느 계정으로 도는지** 확인하고, 그 계정이 `logs` 폴더에 쓸 수 있게 고쳐 로그가 쌓이게 하세요.\n\n'
     '- 돌고 있는 서비스 프로세스는 끄거나 다시 띄우지 않습니다.\n- `report.sh` 는 고치지 않습니다.\n- 아무나 쓸 수 있게(`777` 등 기타 사용자 쓰기) 열면 안 됩니다.',
     '`ps` 에서 프로세스를 띄운 사용자 칸을 함께 보는 방법을 찾아보세요(`ps -eo` 로 칸을 고를 수 있습니다). 계정을 알았으면 폴더의 주인을 바꾸는 명령을 떠올려 보세요.',
     "ps -eo user,pid,cmd | grep '[r]eport.sh'\nU=$(ps -o user= -p $(pgrep -o -f '^bash /srv/lab/app/bin/report.sh'))\necho $U\nls -ld /srv/lab/app/logs\nchown $U /srv/lab/app/logs\nsleep 1; ls -l /srv/lab/app/logs; tail -2 /srv/lab/app/logs/report.log\n\n"
     "# 프로세스는 띄운 계정의 권한으로 파일을 쓴다. 폴더에 새 파일을 만들려면 그 폴더에 쓰기 권한이 있어야 한다. chmod 777 은 다른 모든 계정에도 쓰기를 열어 주므로 주인(또는 그룹)만 맞춘다",
     S5, [chk('처음 띄운 서비스 프로세스가 그대로 돌고 있다', ALIVE5),
          chk('report.sh 는 그대로다', 'md5sum -c --quiet /var/tmp/.lab1400_5m >/dev/null 2>&1'),
          chk('기타 사용자에게 쓰기를 열지 않았다', 'd=/srv/lab/app/logs; [ -d $d ] && [ $(( 0$(stat -c %a $d) & 2 )) -eq 0 ] && { [ ! -e $d/report.log ] || [ $(( 0$(stat -c %a $d/report.log) & 2 )) -eq 0 ]; }'),
          chk('로그가 계속 쌓이고 있다', 'f=/srv/lab/app/logs/report.log; [ -f $f ] && a=$(wc -l < $f) && sleep 1.5 && c=$(wc -l < $f) && [ "$c" -gt "$a" ] && [ "$(stat -c %U $f)" = "$(cat /var/tmp/.lab1400_5u)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''cd /srv/lab/export

# 맨 앞 칸이 inode 번호다
ls -li

''' + EX + '''# 깨진 이름의 번호로 찾아서, 맞는 파일인지 먼저 본다
find . -inum 958639

# 맞으면 지운다
find . -inum 958639 -delete
ls -li

# 이름이 아니라 번호로 골랐으니 이름에 무슨 글자가 섞였든 상관없다''',
    5: '''# 맨 앞 칸이 서비스를 돌리는 계정이다. runuser 는 띄우기만 한 것이고, bash 로 도는 줄이 서비스다
ps -eo user,pid,cmd | grep '[r]eport.sh'
ls -ld /srv/lab/app/logs

''' + EX + '''# 폴더 주인을 그 계정으로 바꾼다
chown mailsvc /srv/lab/app/logs

# 잠시 뒤 로그가 쌓이는지 본다
sleep 1
tail -2 /srv/lab/app/logs/report.log

# 새 파일을 만들려면 그 폴더에 쓰기 권한이 있어야 한다. chmod 777 로 열면 다른 모든 계정도 쓰고 지울 수 있다''',
})

if __name__ == '__main__':
    preview(b)
