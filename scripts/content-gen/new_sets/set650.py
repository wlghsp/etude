import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 650: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습. "처음 맡은 서버 정리하기" 이야기로, 퀴즈로만 본 mv·권한·프로세스·용량을 직접 해 본다.
# 근거: 실습 부족 점검(2026-11-24, 사용자 요청) — 리눅스 기초 바로 뒤 단원 51~56 의 58세트 중 실습이 적음.
# 비교한 기존 세트(리눅스 전 카테고리 terminal 목록 + 단원 51 퀴즈):
#   1·2·3·21·34·65(기초·권한), 10·16(오래된 로그 삭제·큰 파일 찾기·Permission denied), 7·338(tar), 44(find), 47(도움말로 쓰기),
#   226(du/df 로 큰 폴더 찾기), 229(프로세스), 232(chown 사용자:그룹·g+w), 235(nc·hostname), 335(스크립트), 644(같은 단원: 서버 정보·getent·dpkg·findmnt·PATH·ss).
# 같은 시기 형제 세트(643~657)와도 비교: 643(쓰는 중인 로그 비우기·배포 뒤 바뀐 파일), 649(timeout·xargs·CRLF 줄 찾기), 651(배포 이후 바뀐 설정 파일), 652(줄 범위 출력·setuid), 655(CRLF 를 git 에서)와 겹치지 않게 골랐다.
# 각 과제가 새로운 이유:
#   1 파일 분류   — 기존 mv 는 "이름 바꾸기"뿐. 와일드카드(*.pdf)로 확장자별 폴더에 나눠 담기 + 내용 보존 확인.
#   2 묶음에서 파일 하나만 꺼내기 — 7/338 은 전체 묶기·풀기. 여기는 목록을 보고 한 파일만 제자리에 꺼내, 손댄 다른 파일을 지키는 복구.
#   3 안 도는 스크립트 — 10/65/퀴즈는 chmod +x 만. 여기는 실행 권한과 윈도우식 줄바꿈(CRLF)이 겹친 안 도는 원인 찾기.
#      (649:7 은 설정 파일 속 CRLF 줄을 찾는 과제, 655:2 는 git 쪽 — 각자 다른 상황. 이쪽은 첫 줄 인터프리터가 깨지는 경우.)
#   4 오래된 로그 묶기 — 7/338 은 폴더 통째 묶기, 44/16 은 찾기·삭제. 여기는 "7일 넘은 것만 묶고 → 열어 확인 → 그 원본만 정리".
#   5 current 링크 바꿔 끼우기 — 2 는 링크 만들기, 641 은 깨진 링크 찾기. 여기는 배포 폴더 전환(ln -sfn)과 -n 을 빼먹을 때 생기는 함정.
#   6 사람 계정 뽑기 — 232 는 bash 쉘 필드, 235 는 hostname. 여기는 UID 범위(1000 이상) 조건 + 인자로 받은 파일에도 동작하는 한 줄.
#   7 최근/오래된 파일 — ls 정렬은 47(크기)뿐, 643:1 은 find 로 기준 이후 바뀐 파일. 여기는 ls -t 로 최신·최고(最古) 한 개.
# 학습자는 root (etude-linux, Ubuntu 22.04).

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz /tmp/.x /tmp/.p1 /tmp/.h1 /tmp/.h2 /tmp/.alt_passwd; mkdir -p /srv/lab"

HOMEDIR = CLEAN + ("; mkdir -p /srv/lab/home && cd /srv/lab/home && for f in report1.pdf report2.pdf photo1.jpg photo2.jpg photo3.jpg scan.png notes.txt data.csv; do echo \"${f%.*}\" > \"$f\"; done")

PACK = CLEAN + ("; mkdir -p /srv/lab/build/app/conf /srv/lab/build/app/bin && cd /srv/lab/build && echo 'port=8080' > app/conf/app.conf && echo 'level=info' > app/conf/log.conf && echo 'echo run-v1' > app/bin/run.sh"
                " && tar czf /srv/lab/release.tar.gz app && rm -rf /srv/lab/build && mkdir -p /srv/lab/live && cd /srv/lab/live && tar xzf /srv/lab/release.tar.gz"
                " && echo 'port=BROKEN' > app/conf/app.conf && echo 'echo run-local-edit' > app/bin/run.sh")

DEPLOY = CLEAN + ("; printf '#!/bin/bash\\r\\n# deploy helper v2\\r\\necho \"deploying build 42\" > /srv/lab/deploy.out\\r\\necho done\\r\\n' > /srv/lab/deploy.sh"
                  " && chmod 644 /srv/lab/deploy.sh")

OLDLOGS = CLEAN + ("; mkdir -p /srv/lab/logs /srv/lab/archive && cd /srv/lab/logs && for n in old1 old2 old3; do echo $n > $n.log; touch -d '30 days ago' $n.log; done"
                   " && for n in new1 new2; do echo $n > $n.log; touch -d '1 day ago' $n.log; done")

RELEASES = CLEAN + ("; mkdir -p /srv/lab/releases/v1 /srv/lab/releases/v2 && echo one > /srv/lab/releases/v1/VERSION && echo two > /srv/lab/releases/v2/VERSION"
                    " && cd /srv/lab && ln -s releases/v1 current")

PASSWD = CLEAN + ("; printf 'root:x:0:0:root:/root:/bin/bash\\nsys:x:3:3:sys:/dev:/usr/sbin/nologin\\ndeploy:x:998:998::/opt/deploy:/bin/sh\\nkim:x:1000:1000:Kim:/home/kim:/bin/bash\\n"
                  "lee:x:1001:1001:Lee:/home/lee:/bin/bash\\npark:x:1002:1002:Park:/home/park:/bin/zsh\\nsvc-backup:x:1500:1500::/srv/backup:/usr/sbin/nologin\\nnobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin\\n' > /srv/lab/passwd.sample")

CONFS = CLEAN + ("; mkdir -p /srv/lab/conf && cd /srv/lab/conf && for f in app cache db nginx old; do echo $f > $f.conf; done"
                 " && touch -d '10 days ago' app.conf && touch -d '3 days ago' cache.conf && touch -d '5 hours ago' db.conf && touch -d '2 days ago' nginx.conf && touch -d '40 days ago' old.conf")

b = SetBuilder(650, '처음 맡은 서버 정리하기: 파일 분류, 묶음에서 한 파일 복구, 안 도는 스크립트, 오래된 로그 묶기, 릴리스 링크 전환, 사람 계정 뽑기',
               '새로 맡은 서버를 하나씩 정리하는 이야기로 앞 단원의 명령을 직접 해 봅니다. 어질러진 폴더를 확장자별로 나누고, 배포 묶음에서 망가진 파일 하나만 꺼내 되살리고, 실행이 안 되는 스크립트의 원인(권한과 줄바꿈)을 찾고, 7일 넘은 로그만 묶어 확인한 뒤 정리하고, current 링크를 새 릴리스로 바꾸고, 사람 계정만 골라내고, 가장 최근에 바뀐 설정 파일을 찾습니다.',
               'linux', '리눅스', 51, 25, '🧹',
               [{"title": "mv(1)", "url": "https://man7.org/linux/man-pages/man1/mv.1.html"},
                {"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"},
                {"title": "tar(1)", "url": "https://man7.org/linux/man-pages/man1/tar.1.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}], 2)

# 1
b.nt('어질러진 폴더를 확장자별로 나누기',
     '`/srv/lab/home` 에 문서, 사진, 그 밖의 파일이 뒤섞여 있습니다. 같은 폴더 안에 `pdf` 폴더와 `images` 폴더를 만들고, `.pdf` 파일은 `pdf` 로, `.jpg` 와 `.png` 파일은 `images` 로 **옮기세요**. `.txt`, `.csv` 파일은 그대로 둡니다. (파일을 하나씩 적지 말고 `*` 를 쓰면 편합니다)',
     '`mv` 는 마지막 인자가 폴더이면 앞의 파일들을 모두 그 안으로 옮깁니다. `*.pdf` 처럼 쓰면 쉘이 맞는 파일 이름으로 펼쳐 줍니다. 옮기기 전에 폴더가 있어야 합니다.',
     "cd /srv/lab/home\nmkdir pdf images\nmv *.pdf pdf/\nmv *.jpg *.png images/\nls -R\n\n# *.pdf 는 mv 가 실행되기 전에 쉘이 report1.pdf report2.pdf 로 펼친다. 폴더 이름이 마지막 인자이므로 파일들이 그 안으로 들어간다",
     HOMEDIR, [chk('pdf 폴더에 pdf 파일만 들어 있다', '[ "$(ls /srv/lab/home/pdf 2>/dev/null | tr "\\n" " ")" = "report1.pdf report2.pdf " ]'),
               chk('images 폴더에 사진 파일이 들어 있다', '[ "$(ls /srv/lab/home/images 2>/dev/null | tr "\\n" " ")" = "photo1.jpg photo2.jpg photo3.jpg scan.png " ]'),
               chk('나머지 파일은 제자리에 있다', '[ "$(ls -p /srv/lab/home | grep -v / | tr "\\n" " ")" = "data.csv notes.txt " ]'),
               chk('파일 내용이 그대로다', 'for f in pdf/report1.pdf pdf/report2.pdf images/photo1.jpg images/photo2.jpg images/photo3.jpg images/scan.png notes.txt data.csv; do n=${f##*/}; [ "$(cat /srv/lab/home/$f 2>/dev/null)" = "${n%.*}" ] || exit 1; done')])
# 2
b.nt('묶음에서 파일 하나만 꺼내 복구하기',
     '`/srv/lab/live/app/conf/app.conf` 가 실수로 망가졌습니다. 배포 묶음 `/srv/lab/release.tar.gz` 에 원래 파일이 들어 있습니다. **그 파일 하나만** 묶음에서 꺼내 제자리에 되살리세요. `/srv/lab/live/app` 안의 다른 파일(`run.sh` 는 현장에서 손댄 것입니다)은 그대로 두어야 합니다.',
     '풀기 전에 묶음 안에 어떤 경로로 들어 있는지 먼저 목록으로 봅니다. 풀 때는 이름을 뒤에 적어 한 파일만 고르고, 풀 위치를 정하는 옵션이 필요합니다.',
     "tar tzf /srv/lab/release.tar.gz\ntar xzf /srv/lab/release.tar.gz -C /srv/lab/live app/conf/app.conf\ncat /srv/lab/live/app/conf/app.conf\n\n# 묶음 안의 경로(app/conf/app.conf)를 그대로 적어야 하고, -C 로 풀 위치를 정하면 live/app/conf/app.conf 에 덮어쓴다. 이름을 안 적으면 전부 풀려 손댄 run.sh 도 되돌아간다",
     PACK, [chk('망가진 설정이 원래 값으로 돌아왔다', '[ "$(cat /srv/lab/live/app/conf/app.conf 2>/dev/null)" = "port=8080" ]'),
            chk('손댄 다른 파일은 그대로다', '[ "$(cat /srv/lab/live/app/bin/run.sh 2>/dev/null)" = "echo run-local-edit" ]'),
            chk('엉뚱한 곳에 풀지 않았다', '[ ! -e /srv/lab/live/app/app ] && [ ! -e /srv/lab/live/app/conf/app/conf ] && [ ! -e /srv/lab/app ]')])
# 3
b.nt('실행이 안 되는 배포 스크립트 고치기',
     '동료가 윈도우 PC 에서 만들어 올린 `/srv/lab/deploy.sh` 가 있습니다. `/srv/lab/deploy.sh` 라고 직접 실행하면 오류가 납니다. 원인을 찾아 고쳐서, 이 이름으로 **그대로 실행되게** 하세요. (실행하면 `/srv/lab/deploy.out` 이 만들어집니다. 스크립트 내용은 그대로 두고 문제만 고칩니다)',
     '직접 실행해 오류 메시지를 읽어 보세요. 고칠 곳이 한 군데가 아닐 수 있습니다. 윈도우에서 만든 텍스트 파일은 줄 끝에 눈에 보이지 않는 글자가 하나 더 붙어 있곤 합니다(`cat -A 파일` 로 보입니다).',
     "/srv/lab/deploy.sh          # Permission denied\nchmod +x /srv/lab/deploy.sh\n/srv/lab/deploy.sh          # bad interpreter: /bin/bash^M\ncat -A /srv/lab/deploy.sh   # 줄마다 ^M$ 가 붙어 있다\nsed -i 's/\\r$//' /srv/lab/deploy.sh\n/srv/lab/deploy.sh && cat /srv/lab/deploy.out\n\n# 원인이 둘이다. 실행 권한(x)이 없었고, 윈도우 줄바꿈(CRLF)의 \\r 이 첫 줄 인터프리터 이름 뒤에 붙어 /bin/bash\\r 를 찾다가 실패했다",
     DEPLOY, [chk('직접 실행하면 성공한다', 'rm -f /srv/lab/deploy.out; /srv/lab/deploy.sh >/dev/null 2>&1; [ "$(cat /srv/lab/deploy.out 2>/dev/null)" = "deploying build 42" ]'),
              chk('줄 끝에 윈도우식 글자가 남아 있지 않다', '! grep -q "$(printf "\\r")" /srv/lab/deploy.sh'),
              chk('스크립트 내용은 그대로다', 'grep -qx "# deploy helper v2" /srv/lab/deploy.sh && grep -q "deploying build 42" /srv/lab/deploy.sh')])
# 4
b.nt('7일 넘은 로그만 묶고, 확인한 뒤 정리하기',
     '`/srv/lab/logs` 에 `.log` 파일이 쌓였습니다. **수정한 지 7일이 넘은 파일만** 모아 `/srv/lab/archive/old-logs.tar.gz` 로 묶으세요. 묶은 것이 잘 열리는지 확인한 뒤, 묶은 **원본만** 지웁니다. 최근 파일은 그대로 두세요.',
     '먼저 7일 넘은 파일이 어떤 것인지 눈으로 확인합니다(`find` 의 시간 조건). 묶은 파일 안을 보는 `tar` 옵션이 있고, 확인한 다음에만 지웁니다. 다 묶고 나서 지우는 순서를 지키세요.',
     "cd /srv/lab/logs\nfind . -name '*.log' -mtime +7\nfind . -name '*.log' -mtime +7 > /tmp/old.list\ntar czf /srv/lab/archive/old-logs.tar.gz -T /tmp/old.list\ntar tzf /srv/lab/archive/old-logs.tar.gz\nxargs rm < /tmp/old.list\nls\n\n# 묶고 → 열어서 확인하고 → 그다음에 지운다. tar 가 실패했는데 원본을 먼저 지우면 되돌릴 수 없다",
     OLDLOGS, [chk('묶음이 열린다', 'tar tzf /srv/lab/archive/old-logs.tar.gz >/dev/null 2>&1'),
               chk('묶음에는 7일 넘은 로그만 들어 있다', '[ "$(tar tzf /srv/lab/archive/old-logs.tar.gz 2>/dev/null | grep -v "/$" | sed "s#.*/##" | sort | tr "\\n" " ")" = "old1.log old2.log old3.log " ]'),
               chk('묶음을 풀면 내용이 살아 있다', 'rm -rf /tmp/.x; mkdir /tmp/.x; tar xzf /srv/lab/archive/old-logs.tar.gz -C /tmp/.x 2>/dev/null; for n in old1 old2 old3; do [ "$(cat $(find /tmp/.x -name $n.log) 2>/dev/null)" = "$n" ] || exit 1; done'),
               chk('묶은 원본은 지우고 최근 파일은 남았다', '[ ! -e /srv/lab/logs/old1.log ] && [ ! -e /srv/lab/logs/old2.log ] && [ ! -e /srv/lab/logs/old3.log ] && [ "$(cat /srv/lab/logs/new1.log 2>/dev/null)" = new1 ] && [ "$(cat /srv/lab/logs/new2.log 2>/dev/null)" = new2 ]')])
# 5
b.nt('current 가 새 릴리스를 가리키게 바꾸기',
     '`/srv/lab/current` 는 지금 `releases/v1` 을 가리키는 심볼릭 링크이고, 서비스는 항상 `/srv/lab/current` 로 접속합니다. 새 릴리스 `releases/v2` 로 **전환**하세요. `current` 는 계속 링크여야 하고(폴더 복사 금지), `v1` 과 `v2` 폴더는 그대로 남깁니다.',
     '이미 있는 링크 이름에 다시 `ln -s` 를 하면 오류가 나거나 엉뚱한 곳에 링크가 생길 수 있습니다. `ln --help` 에서 기존 링크를 덮어쓰는 옵션과, 이름이 폴더 링크일 때 그 안으로 들어가지 않게 하는 옵션을 찾아보세요. 엉뚱한 곳에 생긴 링크가 있으면 지우고 다시 하세요.',
     "cd /srv/lab\nln -sfn releases/v2 current\nls -l current\ncat current/VERSION\n\n# -f 는 기존 이름을 덮어쓰고, -n 은 current 가 폴더로 가는 링크여도 그 안에 만들지 않고 링크 자체를 바꾼다. -n 이 없으면 releases/v1/v2 라는 엉뚱한 링크가 생긴다. rm current && ln -s ... 도 같은 결과",
     RELEASES, [chk('current 가 링크로 남아 있다', '[ -L /srv/lab/current ]'),
                chk('current 로 열면 v2 가 보인다', '[ "$(cat /srv/lab/current/VERSION 2>/dev/null)" = two ]'),
                chk('v1 안에 엉뚱한 링크가 생기지 않았다', '[ ! -e /srv/lab/releases/v1/v2 ] && [ ! -L /srv/lab/releases/v1/v2 ] && [ "$(cat /srv/lab/releases/v1/VERSION)" = one ] && [ "$(cat /srv/lab/releases/v2/VERSION)" = two ]')])
# 6
b.nt('사람이 쓰는 계정만 뽑아 주는 한 줄',
     '서버 점검 보고서에 "사람이 쓰는 계정" 목록을 넣으려 합니다. 시스템이 쓰는 계정은 UID 가 1000 미만이고, 1000 이상 60000 미만이 사람 계정입니다(`nobody` 같은 65534 는 제외).\n\n`/tmp/humans.sh` 를 만드세요. **첫 번째 인자(`$1`)로 받은 passwd 형식의 파일**을 읽어 사람 계정의 **이름만**, 파일에 나온 순서대로 한 줄에 하나씩 출력해야 합니다. 연습용 파일은 `/srv/lab/passwd.sample` 이고, 채점은 다른 파일로도 돌려 봅니다.',
     '`/etc/passwd` 는 `:` 로 칸이 나뉘고 UID 는 셋째 칸입니다. 칸을 나누는 도구에 구분자를 알려 주세요. 숫자 크기를 비교해 줄을 고르는 데는 `cut` 보다 알맞은 도구가 있습니다. 파일 이름을 스크립트 안에 적으면 안 됩니다.',
     "cat > /tmp/humans.sh <<'EOF'\nawk -F: '$3 >= 1000 && $3 < 60000 { print $1 }' \"$1\"\nEOF\nbash /tmp/humans.sh /srv/lab/passwd.sample\n\n# awk -F: 는 구분자가 :, $3 은 UID 칸, $1 은 이름 칸. 조건이 맞는 줄만 이름을 출력한다. cut 은 칸을 뽑을 뿐 숫자 조건으로 줄을 고르지 못한다",
     PASSWD, [chk('스크립트가 있다', '[ -s /tmp/humans.sh ]'),
              chk('연습용 파일에서 사람 계정이 순서대로 나온다', 'bash /tmp/humans.sh /srv/lab/passwd.sample > /tmp/.h1 2>/dev/null < /dev/null; [ "$(tr "\\n" " " < /tmp/.h1)" = "kim lee park svc-backup " ]'),
              chk('다른 파일로 돌려도 맞게 나온다', 'printf "root:x:0:0::/root:/bin/bash\\na1:x:999:999::/x:/bin/sh\\nmina:x:1000:1000::/h:/bin/bash\\njoon:x:1234:1234::/h:/bin/bash\\nsvc:x:59999:59999::/h:/bin/sh\\nhigh:x:60000:60000::/h:/bin/sh\\nnobody:x:65534:65534::/n:/bin/false\\n" > /tmp/.alt_passwd; bash /tmp/humans.sh /tmp/.alt_passwd > /tmp/.h2 2>/dev/null < /dev/null; [ "$(tr "\\n" " " < /tmp/.h2)" = "mina joon svc " ]')])
# 7
b.nt('가장 최근에 바뀐 설정 파일 찾기',
     '장애가 나기 전에 누군가 설정을 바꿨는지 확인하려 합니다. `/srv/lab/conf` 에서 **수정한 시각이 가장 최근인 파일**의 이름을 `/tmp/newest.txt` 에, **가장 오래된 파일**의 이름을 `/tmp/oldest.txt` 에 저장하세요. (이름만, 파일은 건드리지 않습니다)',
     '`ls` 에는 이름순 대신 수정 시각순으로 정렬하는 옵션이 있고, 순서를 뒤집는 옵션도 있습니다. `-l` 로 시각을 눈으로 확인해도 됩니다. `touch` 로 파일을 건드리면 시각이 바뀌니 조심하세요.',
     "ls -lt /srv/lab/conf\nls -t /srv/lab/conf | head -n 1 > /tmp/newest.txt\nls -tr /srv/lab/conf | head -n 1 > /tmp/oldest.txt\ncat /tmp/newest.txt /tmp/oldest.txt\n\n# ls -t 는 최근 수정이 맨 위, -r 은 뒤집기. 이름순(기본)과 헷갈리기 쉽다. 파일을 열어 저장하거나 touch 하면 수정 시각이 바뀌어 조사 대상이 오염된다",
     CONFS, [chk('가장 최근 파일 이름을 저장했다', '[ "$(sed "s#.*/##" /tmp/newest.txt 2>/dev/null | tr -d " \\n")" = db.conf ]'),
             chk('가장 오래된 파일 이름을 저장했다', '[ "$(sed "s#.*/##" /tmp/oldest.txt 2>/dev/null | tr -d " \\n")" = old.conf ]'),
             chk('설정 파일은 건드리지 않았다', '[ "$(ls /srv/lab/conf | wc -l)" -eq 5 ] && [ -z "$(find /srv/lab/conf -type f -mmin -120)" ]')])
# 9
b.choice('^M 오류의 원인', '`./run.sh` 를 실행했더니 `bash: ./run.sh: /bin/bash^M: bad interpreter: No such file or directory` 가 나옵니다. `/bin/bash` 는 서버에 분명히 있습니다. 가장 알맞은 원인은?', '오류 메시지의 인터프리터 이름 끝에 붙은 글자를 잘 보세요.',
         ['첫 줄 끝에 윈도우식 줄바꿈 글자가 붙어 있다', '파일에 실행 권한(x)이 아직 없어서 실행할 수 없다', 'bash 프로그램이 이 서버에 설치되어 있지 않다', '파일 소유자가 root 가 아니라서 실행할 수 없다'], 0,
         '첫 줄의 `#!/bin/bash` 뒤에 보이지 않는 `\\r`(캐리지 리턴)이 붙어 있으면 커널은 `/bin/bash\\r` 이라는 이름의 프로그램을 찾습니다. 권한 문제였다면 `Permission denied` 가 나옵니다. `sed -i \'s/\\r$//\' 파일` 로 지웁니다.')
# 10
b.fill('덮어쓰며 링크 바꾸기', '이미 `current` 라는 이름의 폴더 링크가 있을 때, 그 안에 링크를 만들지 않고 링크 자체를 새 릴리스로 바꾸려 합니다. 빈칸을 채우세요.', '5번 실습에서 쓴 옵션을 합친 것입니다.',
       'ln -{0} releases/v2 current', ['sfn', 's', 'sf', 'sn', 'fn'], [0],
       '-s 는 심볼릭 링크, -f 는 같은 이름이 있으면 덮어쓰기, -n 은 이름이 폴더 링크여도 그 안으로 들어가지 않고 링크 자체를 대상으로 삼기입니다. -s 만 쓰면 이미 있다는 오류가 나고, -sf 만 쓰면 releases/v1 안에 v2 링크가 생기며, -sn 은 이미 있어서 실패하고, -fn 은 심볼릭 링크가 아니라 하드 링크를 만들려 합니다.')
# 11
b.order('오래된 로그를 안전하게 정리하는 순서', '7일 넘은 로그를 묶어 보관하고 원본을 정리하려 합니다. 되돌릴 수 없는 일은 맨 마지막에 하는 순서로 놓으세요.', '지우기 전에 묶음이 잘 열리는지 보는 단계가 있어야 합니다.',
        ['tar tzf 로 묶음 안의 파일 목록을 확인한다', 'find 로 7일 넘은 로그가 어떤 것인지 확인한다', '확인된 원본 로그를 삭제한다', 'tar czf 로 그 로그들을 묶는다'], [1, 3, 0, 2],
        '대상을 먼저 눈으로 확인하고, 묶고, 묶음이 열리는지 확인한 뒤에야 원본을 지웁니다. 삭제는 되돌릴 수 없으므로 마지막입니다.')

if __name__ == '__main__':
    preview(b)
