import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1401: 리눅스 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스) 실습 전용 세트(터미널 5, 퀴즈 없음). 쉬운 난이도. 뒤에 둘 세트: 129(권한, 프로세스, 용량, 텍스트 도구 한 줄씩 1/2, display_order 39).
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(/tmp/fill/brief.md). 형제 세트 1400(같은 단원, 이상한 이름·--reference·권한 기록·서비스 계정)과 나눠 만든다.
# 비교한 세트(리눅스 터미널 문제 제목 1037개 전부 + 단원 51 의 퀴즈·실습 본문):
#   129·260(rwx·디렉터리 x·chmod·kill 퀴즈), 10·65·232(chmod 600·755·g+w, chown 사용자:그룹), 517(nobody 의 Permission denied 네 가지: 소유자·모드·그룹·윗길 x),
#   681(링크 너머 막힌 폴더, "훑어보지는 못하고 통과만"), 642·543(setgid·sticky 공유 폴더), 515·16(실행 권한이 없을 때 — x 가 빠진 경우),
#   2·370(ln -s·readlink), 338(cp -a), 688(cp -r 중첩), 724(구조 그대로 복사), 733(부모 잃은 워커, master 는 두고 워커만·pkill -P), 728(프로세스 그룹 우선순위 renice -g),
#   641(kill HUP/9), 229(kill·pkill), 678(STOP/CONT·pkill -u), 661:4(setsid 로 띄운 스크립트+자식을 kill -- -PGID 로 끄기),
#   711(감사 스크립트: 소유자 칸이 먼저 적용되는 것을 test -w 로 확인하는 스크립트 작성), 517③(그룹에 속하지 않아 거부).
# 겹치지 않게 고른 것:
#   1 고칠 수는 있지만 지우거나 새로 만들 수는 없게(파일 쓰기 권한 대 폴더 쓰기 권한). 642 는 sticky 로 남의 파일 삭제만 막는 공유 폴더다.
#   2 x 는 있는데 r 이 없어 남이 실행 못 하는 쉘 스크립트(--x). 515·16 은 x 가 빠진 경우다. 실행 파일(바이너리)은 711 로도 실행되는 것을 이 이미지에서 확인했다.
#   3 링크가 섞인 폴더를 통째로 다른 계정 소유로 바꾸되 링크 너머 원본은 그대로(chown -R 은 링크 자체를 바꾸고, 링크를 직접 주면 원본이 바뀐다).
#   4 링크 대신 실제 내용이 들어간 백업 사본 만들기(cp -L / -rL). 338(cp -a)·724 는 구조를 그대로 두는 복사다.
#   5 주인인데 못 여는 파일: 소유자·그룹·기타 중 맞는 칸 하나만 적용되어, 그룹 칸이 더 넓어도 소유자는 소유자 칸을 따른다(chmod u=g 또는 u=값).
#     711 은 같은 규칙을 감사 스크립트로 뽑는 문제, 517③ 은 그룹에 없어 거부되는 경우다. (처음 고른 kill -- -PGID 는 661:4 와 겹쳐 리뷰에서 교체했다.
#     프로세스 쪽 다른 후보 pkill -P(733)·renice -g(728)·prlimit(681)·USR1(692)·timeout(649)·kill -9(229)도 이미 있다)
# 샌드박스 linux(etude-linux, Ubuntu 22.04, 학습자 root, sh=dash). 다른 계정 시험은 runuser(test -r/-w 는 access(2)로 실제 권한을 본다).
# 무작위 값(토큰·5번 파일 모드)은 setup 이 정하고 기대값은 /var/tmp/.lab1401_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).


RND = 'R=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); '
CLEAN = ("rm -rf /srv/lab /var/tmp/.lab1401_*; umask 022; mkdir -p /srv/lab; chmod 755 /srv/lab; ")
RU = 'runuser -u'
USERS = ("getent group ops >/dev/null || groupadd ops; for u in kim park; do id $u >/dev/null 2>&1 || useradd -M -s /bin/sh -G ops $u; done; "
         "id lee >/dev/null 2>&1 || useradd -M -s /bin/sh lee; ")

# 1 고칠 수는 있어도 지우지는 못하게
S1 = CLEAN + (
    USERS + "D=/srv/lab/conf; mkdir -p $D; printf 'timeout: 30\\n' > $D/settings.yml; printf '/api: backend\\n' > $D/routes.yml; "
    "chown -R root:ops $D; chmod 2775 $D; chmod 644 $D/settings.yml $D/routes.yml")
F1 = '/srv/lab/conf'

# 2 x 만 있고 r 이 없는 스크립트
S2 = CLEAN + RND + (
    "mkdir -p /srv/lab/bin; printf '#!/bin/bash\\necho \"report ok %s\"\\n' $R > /srv/lab/bin/report.sh; chmod 711 /srv/lab/bin/report.sh; "
    "echo \"report ok $R\" > /var/tmp/.lab1401_2; md5sum /srv/lab/bin/report.sh > /var/tmp/.lab1401_2m")

# 3 링크가 섞인 폴더를 통째로 다른 계정 소유로
S3 = CLEAN + RND + (
    "id deploy >/dev/null 2>&1 || useradd -M -s /bin/sh deploy; "
    "mkdir -p /srv/lab/secret /srv/lab/shared/img /srv/lab/www/assets; "
    "echo \"db_pass=$R\" > /srv/lab/secret/db.conf; chmod 600 /srv/lab/secret/db.conf; echo png > /srv/lab/shared/img/logo.png; "
    "echo '<h1>shop</h1>' > /srv/lab/www/index.html; echo 'app()' > /srv/lab/www/assets/app.js; "
    "ln -s /srv/lab/secret/db.conf /srv/lab/www/db.conf; ln -s /srv/lab/shared/img /srv/lab/www/img; "
    "find /srv/lab/www -type l -printf '%p %l\\n' | sort > /var/tmp/.lab1401_3")

# 4 링크 대신 실제 내용이 든 백업
S4 = CLEAN + RND + (
    "mkdir -p /srv/lab/shared/static /srv/lab/release /srv/lab/backup; "
    "printf 'env: prod\\nbuild: %s\\n' $R > /srv/lab/shared/config.yml; echo \"body{color:#$R}\" > /srv/lab/shared/static/style.css; echo 'logo' > /srv/lab/shared/static/logo.svg; "
    "printf 'print(\"app %s\")\\n' $R > /srv/lab/release/app.py; "
    "ln -s /srv/lab/shared/config.yml /srv/lab/release/config.yml; ln -s /srv/lab/shared/static /srv/lab/release/static; "
    "cd /srv/lab/release && find -L . -type f -exec md5sum {} + | sort -k2 > /var/tmp/.lab1401_4")

# 5 주인인데 못 여는 파일
S5 = CLEAN + USERS + RND + (
    "set -- 060 040 260; i=$(( R % 3 + 1 )); eval M=\\${$i}; "
    "D=/srv/lab/team; mkdir -p $D; chmod 755 $D; printf '# 4분기 계획\\n- 담당: kim\\n- 예산: %s\\n' $R > $D/plan.txt; "
    "chown kim:ops $D/plan.txt; chmod $M $D/plan.txt; md5sum $D/plan.txt > /var/tmp/.lab1401_5m; "
    "case $M in 040) echo 'r -' ;; *) echo 'r w' ;; esac > /var/tmp/.lab1401_5")
F5 = '/srv/lab/team/plan.txt'
ACC5 = f'acc() {{ a=-; {RU} $1 -- test -r {F5} && a=r; b=-; {RU} $1 -- test -w {F5} && b=w; echo "$a $b"; }}; '

b = SetBuilder(1401, '한 줄씩 손연습 7: 고칠 수는 있어도 지울 수는 없게, 읽기 권한 없는 스크립트, 링크 너머는 그대로 둔 chown, 링크 대신 내용을 담은 백업, 주인인데 못 여는 파일',
               '권한·링크 명령을 한 줄씩 써 보며 헷갈리기 쉬운 지점을 직접 확인합니다. 파일 쓰기와 폴더 쓰기 권한의 차이, 쉘 스크립트에 읽기 권한이 필요한 이유, '
               '심볼릭 링크가 섞인 폴더의 소유자 바꾸기와 복사, 그룹 칸이 더 넓어도 주인은 소유자 칸을 따르는 규칙을 다룹니다.',
               'linux', '리눅스', 51, 39, '🧰',
               [{"title": "chmod(1)", "url": "https://man7.org/linux/man-pages/man1/chmod.1.html"},
                {"title": "chown(1)", "url": "https://man7.org/linux/man-pages/man1/chown.1.html"},
                {"title": "cp(1)", "url": "https://man7.org/linux/man-pages/man1/cp.1.html"},
                {"title": "id(1)", "url": "https://man7.org/linux/man-pages/man1/id.1.html"},
                {"title": "path_resolution(7): 권한 확인 순서", "url": "https://man7.org/linux/man-pages/man7/path_resolution.7.html"}], 1401)
b.use_case = '팀이 고칠 수만 있게 권한을 나누고, 링크가 섞인 폴더를 안전하게 chown·백업하고, 주인인데 못 여는 파일의 원인을 권한 칸으로 읽어 고칠 수 있어요.'

# 1
b.nt('고칠 수는 있어도 지우거나 새로 만들 수는 없게',
     '`/srv/lab/conf` 의 설정 파일 `settings.yml`, `routes.yml` 을 `ops` 그룹 팀원(`kim`, `park`)이 고칠 수 있어야 합니다. 그런데 지금은 거꾸로 되어 있습니다. 팀원이 파일 **내용은 못 고치는데**, 폴더 안의 파일을 **지우거나 새 파일을 만들 수는 있습니다**.\n\n'
     '아래처럼 바꾸세요.\n\n- `ops` 팀원: 두 파일의 내용을 고칠 수 있다. 폴더 안 파일을 지우거나 새로 만들 수는 **없다**. 폴더 목록은 볼 수 있다.\n- 팀 밖 사용자(예: `lee`): 읽기만 할 수 있다.\n\n'
     'root 는 권한을 무시하니 확인은 `runuser -u kim -- 명령` 처럼 그 계정으로 해 보세요. (예: `runuser -u kim -- rm /srv/lab/conf/routes.yml` 은 지금 "쓰기 금지 파일을 지울까요?" 하고 묻는데, `y` 라고 답하면 실제로 지워지니 `n` 으로 답하거나 쳐 보지 마세요)',
     '파일을 지우거나 새로 만드는 것은 **폴더**의 쓰기 권한이 정하고, 파일 내용을 고치는 것은 **파일**의 쓰기 권한이 정합니다. `ls -ld` 로 폴더, `ls -l` 로 파일 권한을 각각 읽어 보세요.',
     "ls -ld /srv/lab/conf; ls -l /srv/lab/conf\nchmod g-w /srv/lab/conf                                   # 폴더: 그룹은 들어가고 읽기만\nchmod g+w /srv/lab/conf/settings.yml /srv/lab/conf/routes.yml  # 파일: 그룹이 내용 수정\n"
     "ls -ld /srv/lab/conf; ls -l /srv/lab/conf\nrunuser -u kim -- sh -c 'echo \"# kim\" >> /srv/lab/conf/settings.yml' && echo 고치기 됨\nrunuser -u kim -- touch /srv/lab/conf/new.yml || echo 새 파일 막힘\n\n"
     "# 폴더의 w 는 '이름 목록'을 바꾸는 권한(만들기·지우기·이름 바꾸기)이고, 파일의 w 는 내용을 바꾸는 권한이다. 그래서 읽기 전용 파일도 폴더에 w 가 있으면 지워진다",
     S1, [chk('ops 팀원이 두 파일을 고칠 수 있다', f'cd {F1} && [ -f settings.yml ] && [ -f routes.yml ] && for u in kim park; do {RU} $u -- test -w {F1}/settings.yml && {RU} $u -- test -w {F1}/routes.yml || exit 1; done'),
          chk('ops 팀원이 폴더 안에서 지우거나 만들 수 없다', f'for u in kim park; do ! {RU} $u -- test -w {F1} && {RU} $u -- ls {F1} >/dev/null 2>&1 || exit 1; done'),
          chk('팀 밖 사용자는 읽기만 한다', f'{RU} lee -- test -r {F1}/settings.yml && {RU} lee -- test -r {F1}/routes.yml && ! {RU} lee -- test -w {F1}/settings.yml && ! {RU} lee -- test -w {F1}/routes.yml && ! {RU} lee -- test -w {F1}')])

# 2
b.nt('실행 권한이 있는데도 남이 못 돌리는 스크립트',
     '공용 보고 스크립트 `/srv/lab/bin/report.sh` 는 `ls -l` 로 보면 기타 사용자에게도 `x`(실행) 권한이 있습니다. 그런데 일반 계정으로 돌리면 `Permission denied` 가 납니다.\n\n'
     '```\nrunuser -u nobody -- /srv/lab/bin/report.sh\n```\n\n'
     '모든 사용자가 이 스크립트를 **실행할 수 있게** 고치세요. 단, 스크립트 내용은 바꾸지 않고, 소유자는 root 그대로, root 말고는 아무도 **고칠 수 없어야** 합니다.',
     '`ls -l` 로 권한 9글자를 다시 읽어 보세요. 쉘 스크립트는 커널이 바로 실행하는 것이 아니라 `bash` 가 파일을 **열어 읽어서** 실행합니다.',
     "ls -l /srv/lab/bin/report.sh            # -rwx--x--x\nchmod 755 /srv/lab/bin/report.sh        # 또는 chmod go+r\nls -l /srv/lab/bin/report.sh\nrunuser -u nobody -- /srv/lab/bin/report.sh\n\n"
     "# 스크립트는 bash 가 내용을 읽어야 돌 수 있어 x 와 함께 r 도 필요하다. 777 처럼 w 까지 열면 누구나 스크립트를 바꿔 다른 사람이 돌릴 때 끼어들 수 있다",
     S2, [chk('일반 계정이 스크립트를 실행할 수 있다', '[ "$(runuser -u nobody -- /srv/lab/bin/report.sh 2>/dev/null)" = "$(cat /var/tmp/.lab1401_2)" ]'),
          chk('내용·소유자는 그대로고 root 만 고칠 수 있다', 'f=/srv/lab/bin/report.sh; md5sum -c --quiet /var/tmp/.lab1401_2m >/dev/null 2>&1 && [ "$(stat -c %U $f)" = root ] && [ $(( 0$(stat -c %a $f) & 022 )) -eq 0 ] && [ $(( 0$(stat -c %a $f) & 055 )) -eq 45 ] && ! runuser -u nobody -- test -w $f')])

# 3
b.nt('링크가 섞인 폴더를 통째로 deploy 소유로, 링크 너머는 그대로',
     '배포 담당 계정이 `/srv/lab/www` 를 관리하게 되어, 이 폴더와 그 안의 **모든 것**(하위 폴더·파일·심볼릭 링크 자체까지)의 소유자를 `deploy` 로 바꿔야 합니다.\n\n'
     '그런데 `www` 안에는 바깥을 가리키는 심볼릭 링크가 있습니다(`db.conf` → `/srv/lab/secret/db.conf`, `img` → `/srv/lab/shared/img`). **링크가 가리키는 원본 쪽(`/srv/lab/secret`, `/srv/lab/shared`)은 root 소유 그대로** 남아야 합니다. 링크는 지우거나 바꾸지 말고 그대로 두세요.',
     '`ls -l` 로 링크를 보면 링크 자체의 소유자가 보입니다. `chown` 이 링크를 만났을 때 링크 자체를 바꾸는지, 링크가 가리키는 원본을 바꾸는지는 옵션과 사용 방식에 따라 다릅니다(`man chown` 의 `-h`, `-R` 과 함께 쓰는 `-H -L -P`).',
     "ls -lR /srv/lab/www\nchown -R deploy /srv/lab/www\nls -lR /srv/lab/www\nls -l /srv/lab/secret/db.conf; ls -ld /srv/lab/shared/img\n\n"
     "# chown -R 은 기본(-P)으로 링크를 따라가지 않고 링크 자체의 소유자를 바꾼다. 반대로 chown deploy /srv/lab/www/db.conf 처럼 링크를 직접 주면 -h 없이는 원본(secret/db.conf)이 바뀐다",
     S3, [chk('www 안의 모든 것이 deploy 소유다', '[ -d /srv/lab/www ] && [ -z "$(find /srv/lab/www ! -user deploy)" ] && [ "$(find /srv/lab/www | wc -l)" -ge 6 ]'),
          chk('링크는 그대로 남아 있다', '[ "$(find /srv/lab/www -type l -printf "%p %l\\n" | sort)" = "$(cat /var/tmp/.lab1401_3)" ]'),
          chk('링크 너머 원본은 root 소유 그대로다', '[ -f /srv/lab/secret/db.conf ] && [ -z "$(find /srv/lab/secret /srv/lab/shared ! -user root)" ]')])

# 4
b.nt('링크 대신 실제 내용이 들어간 백업 만들기',
     '`/srv/lab/release` 를 다른 서버로 옮기려고 백업 사본을 만듭니다. 그런데 `release` 안의 `config.yml` 과 `static` 은 `/srv/lab/shared` 를 가리키는 **심볼릭 링크**라서, 링크째 복사하면 옮긴 서버에서는 가리킬 원본이 없어 깨집니다.\n\n'
     '`/srv/lab/backup/release` 에 `release` 의 사본을 만들되, 링크 대신 **링크가 가리키는 실제 내용**이 파일·폴더로 들어가게 하세요. 사본 안에는 심볼릭 링크가 하나도 없어야 합니다. 원본 `release` 의 링크는 그대로 둡니다.',
     '`ls -l /srv/lab/release` 로 링크를 확인하세요. `cp` 에는 복사할 때 링크를 따라가 원본 내용을 복사하게 하는 옵션이 있습니다(`man cp` 에서 dereference). 폴더째 복사하는 옵션과 함께 씁니다.',
     "ls -l /srv/lab/release\ncp -rL /srv/lab/release /srv/lab/backup/\nfind /srv/lab/backup/release -type l          # 아무것도 안 나오면 링크 없음\nls -lR /srv/lab/backup/release\n\n"
     "# cp -r·cp -a 는 링크를 링크째 복사한다. -L 은 링크를 따라가 가리키는 파일·폴더의 내용을 복사한다",
     S4, [chk('사본이 있고 링크가 하나도 없다', 'd=/srv/lab/backup/release; [ -d $d ] && [ ! -L $d ] && [ -z "$(find $d -type l)" ]'),
          chk('사본에 실제 내용이 모두 들어 있다', 'cd /srv/lab/backup/release && md5sum -c --quiet /var/tmp/.lab1401_4 >/dev/null 2>&1 && [ "$(find . -type f | wc -l)" = "$(wc -l < /var/tmp/.lab1401_4)" ]'),
          chk('원본의 링크는 그대로다', '[ -L /srv/lab/release/config.yml ] && [ -L /srv/lab/release/static ]')])

# 5
b.nt('내 파일인데 주인만 못 연다',
     '`/srv/lab/team/plan.txt` 는 `kim` 이 만든 팀 문서이고 그룹은 `ops` 입니다. 같은 `ops` 팀원 `park` 은 이 파일을 잘 여는데, 정작 주인인 `kim` 은 `Permission denied` 가 납니다. `kim` 도 `ops` 그룹에 들어 있습니다.\n\n'
     '```\nrunuser -u kim -- cat /srv/lab/team/plan.txt\nrunuser -u park -- cat /srv/lab/team/plan.txt\n```\n\n'
     '`kim` 이 이 파일을 `park` 과 **똑같은 만큼** 다룰 수 있게 고치세요(`park` 이 읽기만 되면 읽기만, 읽고 쓰기가 되면 둘 다).\n\n'
     '- 소유자(`kim`)·그룹(`ops`)과 내용은 바꾸지 않습니다.\n- `park` 의 권한은 지금 그대로 둡니다.\n- 팀 밖 사용자(예: `lee`)는 지금처럼 읽지도 쓰지도 못해야 합니다.',
     '`ls -l` 의 권한 9글자는 소유자·그룹·기타 세 칸입니다. 파일을 열 때 세 칸이 모두 더해지는지, 아니면 나에게 맞는 칸 **하나만** 보는지 생각해 보세요. `id kim` 으로 그룹도 확인해 보세요.',
     "ls -l /srv/lab/team/plan.txt          # 예: ----rw---- 1 kim ops\nid kim\nchmod u=g /srv/lab/team/plan.txt     # 소유자 칸을 그룹 칸과 똑같이(그룹이 r-- 면 u=r, rw- 면 u=rw 와 같다)\n"
     "ls -l /srv/lab/team/plan.txt\nrunuser -u kim -- cat /srv/lab/team/plan.txt\n\n"
     "# 주인이면 소유자 칸만 보고 그룹 칸은 보지 않는다. 주인이 아닐 때만 그룹 칸, 그것도 아니면 기타 칸을 본다. 그래서 kim 이 ops 그룹이어도 소유자 칸에 필요한 권한(r 등)이 없으면 못 연다",
     S5, [chk('kim 이 park 과 같은 만큼 파일을 다룬다', ACC5 + '[ "$(acc kim)" = "$(cat /var/tmp/.lab1401_5)" ] && [ "$(acc park)" = "$(cat /var/tmp/.lab1401_5)" ]'),
          chk('소유자·그룹·내용은 그대로고 팀 밖은 못 연다', ACC5 + f'[ "$(stat -c "%U %G" {F5} 2>/dev/null)" = "kim ops" ] && md5sum -c --quiet /var/tmp/.lab1401_5m >/dev/null 2>&1 && [ "$(acc lee)" = "- -" ]')])

if __name__ == '__main__':
    preview(b)
