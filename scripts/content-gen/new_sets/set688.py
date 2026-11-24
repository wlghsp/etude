import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 688: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습 3. 퀴즈로 본 cp -r·chmod·ps·kill·파이프를 "사고가 나기 쉬운 지점"에서 직접 해 본다.
# 비교한 기존 세트: 리눅스 terminal 전체(DB 687개) + 형제 파일 641~687 의 제목 전부, 같은 단원 짝 실습 644·650·661·678.
#  - 1 권한만 바뀐 파일 찾기: 44·347·659(mtime 만 다룸)·643(find -newer)·658(find -perm) 과 달리 mtime 과 ctime 을 비교(stat %Y %Z)해 "내용은 그대로, 권한만 바뀐" 파일을 가린다. 내용이 바뀐 파일(둘 다 최근)이 함정.
#  - 2 같은 이름·다른 인자 프로세스 하나만 끄기: 661:4(setsid 런처·PID 파일·그룹/자식 정리) 와 달리 이름(comm)이 모두 같은 jobworker 4개를 명령줄 인자로만 구분한다(--queue=billing 과 --queue=billing-retry, 앞부분이 같아 pkill -f billing 은 둘 다 끈다). 641(HUP/9)·642(좀비)·678(-u) 도 PID 파일·이름·사용자 기준이다.
#  - 3 이름 일부만 같은 프로세스 가려 끄기: 229(pkill 이름 종료)·3(이름으로 종료)·678(pkill -u 사용자) 와 달리 이름 전체가 같은 것만 고른다(report vs report-archive).
#  - 4 cp -r 의 폴더 속 폴더 함정: 1·338(cp -a)·347(-exec cp -t)·676(tar) 과 달리 목적지가 이미 있을 때 생기는 중첩과 * 가 놓치는 숨김 파일을 고친다.
#  - 5 chmod 기호 모드 X: 65(o-w 기호 모드)·232(g+w)·661(755/644 숫자 + find 분리) 와 달리 파일마다 다른 소유자 권한을 보존한 채 g=rX,o= 한 번에.
#  - 6 같은 이름 프로세스의 메모리 합계: 652·27·229(가장 큰 한 개 기록) 와 달리 이름별 RSS 합계(VSZ 와 다른 이름 프로세스는 제외).
#  - 7 ps|grep 이 자기 자신을 세는 함정: 3(특정 프로세스만 찾기)·229 와 달리 개수를 정확히 출력하는 스크립트(정확한 개수 + 프로세스가 늘어도 맞아야 함).
# 학습자는 root (etude-linux, Ubuntu 22.04). sleep/perl 을 이름만 바꿔 복사해 프로세스 이름을 만든다. 프로세스 확인은 좀비를 죽은 것으로 보는 helper(/srv/lab/alive.sh)를 쓴다.

CLEAN = ("pkill -9 -f '^/srv/lab/bin/' 2>/dev/null; pkill -9 -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /srv/lab-x /tmp/*.txt /tmp/*.sh /tmp/.*.out; mkdir -p /srv/lab/bin; chmod 755 /srv/lab; "
         "cp /usr/bin/perl /srv/lab/bin/jobworker; cp /bin/sleep /srv/lab/bin/report; cp /bin/sleep /srv/lab/bin/report-archive; cp /bin/sleep /srv/lab/bin/indexer; "
         "cp /usr/bin/perl /srv/lab/bin/memworker; cp /usr/bin/perl /srv/lab/bin/cachewarm; "
         "printf '#!/bin/sh\\nps -ww -eo stat=,args= | awk -v p=\"$1\" '\"'\"'$1 !~ /^Z/ { sub(/^[^ ]+ +/, \"\"); if ($0 ~ p) f = 1 } END { exit !f }'\"'\"'\\n' > /srv/lab/alive.sh; chmod +x /srv/lab/alive.sh")

# 1: 파일 6개. 만든 직후 같은 시각, 1초 뒤 세 개는 권한만 바꾸고 한 개는 내용을 바꾼다.
CONF = CLEAN + ("; mkdir /srv/lab/conf && cd /srv/lab/conf && for f in app.ini db.ini cache.ini auth.ini mail.ini log.ini; do echo \"[$f]\" > $f; done; "
                "sleep 1.2; chmod 640 db.ini; chmod 600 auth.ini; chmod 666 mail.ini; echo 'level=debug' >> log.ini; "
                "stat -c '%n %a' /srv/lab/conf/* > /srv/lab/.modes0; stat -c '%n %Y %Z' /srv/lab/conf/* > /srv/lab/.stat0")

# 2: 이름이 같은 jobworker 4개, 인자(--queue=...)만 다르다. perl 복사본이라 인자 앞에 -e 코드가 붙는다.
QUEUE = CLEAN + ("; for q in mail billing billing-retry search; do setsid /srv/lab/bin/jobworker -e 'sleep 3600' -- --queue=$q </dev/null >/dev/null 2>&1 & done; sleep 1")

# 3: report 3개, 이름이 report- 로 시작하는 report-archive 2개
NAMES = CLEAN + ("; for n in 7401 7402 7403; do setsid /srv/lab/bin/report $n </dev/null >/dev/null 2>&1 & done; "
                 "for n in 7411 7412; do setsid /srv/lab/bin/report-archive $n </dev/null >/dev/null 2>&1 & done; sleep 1")

# 4: 원본 폴더(숨김 파일·숨김 폴더 포함)와, 이미 폴더 속에 폴더가 생겨 버린 목적지
CPSRC = CLEAN + ("; mkdir -p /srv/lab/etc-src/conf.d /srv/lab/etc-src/.secret /srv/lab/stage/current && cd /srv/lab/etc-src && "
                 "echo 'port=8080' > app.conf && echo 'a=1' > conf.d/a.conf && echo 'b=2' > conf.d/b.conf && echo 'KEY=example' > .env && echo 'token-example' > .secret/token && "
                 "cp -r /srv/lab/etc-src /srv/lab/stage/current && "
                 "(find . -type f | sort | xargs sha256sum; find . | sort) > /srv/lab/.src.sum")

# 5: 소유자 권한이 제각각인 웹 폴더
WEB = CLEAN + ("; mkdir -p /srv/lab/web/html /srv/lab/web/private /srv/lab/web/bin && cd /srv/lab/web && "
               "echo 'hi' > html/index.html; echo 'body{}' > html/style.css; echo 'x' > html/.htaccess; echo 'k' > private/key.pem; echo 'n' > private/notes.txt; "
               "printf '#!/bin/sh\\n' > bin/deploy.sh; printf '#!/bin/sh\\n' > bin/restart.sh; printf '#!/bin/sh\\n' > bin/backup.sh; echo r > README; "
               "chmod 664 html/index.html; chmod 666 html/style.css; chmod 600 html/.htaccess; chmod 600 private/key.pem; chmod 640 private/notes.txt; "
               "chmod 744 bin/deploy.sh; chmod 775 bin/restart.sh; chmod 700 bin/backup.sh; chmod 644 README; "
               "chmod 775 html; chmod 700 private; chmod 755 bin; chmod 755 /srv/lab/web; "
               "find /srv/lab/web -printf '%p %m\\n' > /srv/lab/.web.orig")

# 6: memworker 3개(메모리 크기가 다름) + 이름이 다른 cachewarm. 샌드박스 메모리 한도(512MiB)를 고려해 작게
MEM = CLEAN + ("; printf '#!/bin/sh\\nps -C memworker -o rss= | awk '\"'\"'{s += $1} END {print s + 0}'\"'\"'\\n' > /srv/lab/rss.sh; chmod +x /srv/lab/rss.sh; "
               "for n in 10 20 30; do setsid /srv/lab/bin/memworker -e '$x = \"a\" x ('$n' * 1000000); sleep 3600' </dev/null >/dev/null 2>&1 & done; "
               "setsid /srv/lab/bin/cachewarm -e '$x = \"a\" x 20000000; sleep 3600' </dev/null >/dev/null 2>&1 & "
               "for i in $(seq 1 50); do [ \"$(/srv/lab/rss.sh)\" -gt 62000 ] && break; sleep 0.2; done; sleep 0.5")

# 7: indexer 3개. 확인 스크립트는 이름이 아니라 comm 으로 센다(체크 명령줄에 이름이 안 들어가게 helper 사용)
CNT = CLEAN + ("; for n in 7501 7502 7503; do setsid /srv/lab/bin/indexer $n </dev/null >/dev/null 2>&1 & done; "
               "printf '#!/bin/sh\\nps -eo stat=,comm= | awk '\"'\"'$1 !~ /^Z/ && $2 == \"indexer\" {n++} END {print n + 0}'\"'\"'\\n' > /srv/lab/cnt.sh; chmod +x /srv/lab/cnt.sh; "
               "printf '#!/bin/sh\\n/srv/lab/bin/indexer 7599 </dev/null >/dev/null 2>&1 &\\np=$!\\nsleep 1\\nbash /tmp/count.sh > /tmp/.c2.out 2>/dev/null </dev/null\\nkill $p\\nwait $p 2>/dev/null\\n' > /srv/lab/t7.sh; chmod +x /srv/lab/t7.sh; "
               "sleep 1")

b = SetBuilder(688, '한 줄씩 손연습 3: 권한만 바뀐 파일, 같은 이름 프로세스를 인자로 구분하기, 이름이 비슷한 프로세스, cp -r 중첩, chmod X, 메모리 합계, ps|grep 함정',
               '앞 단원에서 한 줄씩 읽어 본 복사·권한·프로세스·파이프 명령을, 실수하기 쉬운 지점에서 직접 해 봅니다. 내용은 그대로인데 권한만 바뀐 파일을 시각 두 개로 가려내고, 이름이 비슷한 프로세스 중 정확히 하나만 끄고, 이름이 같고 인자만 다른 프로세스 중 하나만 끄고, cp -r 이 폴더 속에 폴더를 만드는 함정과 숨김 파일 누락을 고치고, 소유자 권한을 보존한 채 그룹·기타 권한을 한 번에 정리하고, 같은 이름 프로세스의 메모리 합계를 구하고, ps 와 grep 이 자기 자신까지 세는 함정을 피하는 스크립트를 만듭니다.',
               'linux', '리눅스', 51, 28, '🕵️',
               [{"title": "stat(1)", "url": "https://man7.org/linux/man-pages/man1/stat.1.html"},
                {"title": "kill(1)", "url": "https://man7.org/linux/man-pages/man1/kill.1.html"},
                {"title": "pgrep(1)", "url": "https://man7.org/linux/man-pages/man1/pgrep.1.html"},
                {"title": "chmod(1)", "url": "https://man7.org/linux/man-pages/man1/chmod.1.html"},
                {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"}], 688)

# 1
b.nt('내용은 그대로, 권한만 바뀐 파일 찾기',
     '`/srv/lab/conf` 의 설정 파일 6개 중 일부가 사고 뒤에 손을 탔습니다. 그중 **내용은 그대로인데 권한(또는 소유자)만 바뀐** 파일의 이름을 한 줄에 하나씩 `/tmp/permchanged.txt` 에 저장하세요. (내용을 고친 파일은 제외, 파일은 건드리지 말고 조사만 합니다)',
     '`ls -l` 의 날짜는 파일 내용을 마지막으로 바꾼 시각입니다. 파일에는 시각이 몇 가지 더 있고, `stat` 으로 모두 볼 수 있습니다. 권한을 바꿀 때 갱신되는 시각과 내용이 바뀔 때 갱신되는 시각을 비교해 보세요.',
     "cd /srv/lab/conf\nstat -c '%n 수정=%y 변경=%z' *\nfor f in *; do\n  if [ $(stat -c %Z $f) -gt $(stat -c %Y $f) ]; then echo $f; fi\ndone > /tmp/permchanged.txt\ncat /tmp/permchanged.txt\n\n# 내용을 쓰면 수정 시각(mtime)과 변경 시각(ctime)이 함께 바뀌고, chmod·chown 은 ctime 만 바꾼다. 그래서 ctime 이 mtime 보다 늦은 파일이 '내용은 그대로, 상태만 바뀐' 파일이다",
     CONF, [chk('목록을 저장했다', '[ -s /tmp/permchanged.txt ]'),
            chk('권한만 바뀐 파일이 정확히 골라졌다', 'while read n y z; do [ "$z" -gt "$y" ] && echo "${n##*/}"; done < /srv/lab/.stat0 | sort > /tmp/.exp.out; sed "s#.*/##" /tmp/permchanged.txt | grep -v "^$" | sort -u | cmp -s - /tmp/.exp.out'),
            chk('파일은 건드리지 않았다', '[ "$(stat -c "%n %a" /srv/lab/conf/*)" = "$(cat /srv/lab/.modes0)" ] && [ "$(stat -c "%n %Y %Z" /srv/lab/conf/*)" = "$(cat /srv/lab/.stat0)" ]')])
# 2
b.nt('이름이 같은 프로세스를 인자로 구분해 하나만 끄기',
     '`jobworker` 라는 같은 이름의 프로세스가 큐마다 하나씩 4개 돌고 있습니다(`--queue=mail`, `--queue=billing`, `--queue=billing-retry`, `--queue=search`). 이름은 모두 같고 **명령줄 인자**만 다릅니다.\n\n`--queue=billing` 큐의 프로세스 **하나만** 끝내세요. 나머지 세 개(`billing-retry` 포함)는 그대로 두어야 합니다.',
     '프로세스 이름만으로는 넷을 구분할 수 없습니다. `pgrep` 과 `pkill` 에는 이름이 아니라 전체 명령줄에서 찾게 하는 옵션이 있고, 패턴은 정규식입니다. 끄기 전에 `pgrep` 으로 정확히 하나만 고르는지 확인하세요.',
     "pgrep -af jobworker                      # 네 개가 모두 보인다\npgrep -af -- '--queue=billing'           # billing-retry 까지 둘이 나온다\npgrep -af -- '--queue=billing$'          # 정확히 하나\npkill -f -- '--queue=billing$'\nsleep 1; pgrep -af jobworker\n\n# -f 는 전체 명령줄에서 찾는다. 패턴 끝의 $ 로 billing-retry 를 제외한다. 패턴이 -- 로 시작하므로 앞에 -- 를 줘서 옵션으로 읽히지 않게 한다",
     QUEUE, [chk('billing 큐의 프로세스가 끝났다', '! /srv/lab/alive.sh "^/srv/lab/bin/jobworker .*--queue=billing$"'),
             chk('다른 세 큐의 프로세스는 그대로다', 'for q in mail billing-retry search; do /srv/lab/alive.sh "^/srv/lab/bin/jobworker .*--queue=$q$" || exit 1; done')])
# 3
b.nt('이름이 비슷한 프로세스 중 정확히 하나만 끄기',
     '서버에 `report` 프로세스 3개(`report 7401~7403`)가 돌고 있는데, 이름이 `report-` 로 시작하는 `report-archive` 2개도 함께 돌고 있습니다. **`report` 만 모두** 끄고, `report-archive` 는 그대로 두세요. (이름의 일부만 같은 프로세스까지 끄면 안 됩니다)',
     '`pgrep` 과 `pkill` 은 이름을 정규식처럼 찾아서 일부만 겹쳐도 고릅니다. `man pgrep` 에서 이름 매칭 방식을 바꾸는 옵션을 찾아보고, 끄기 전에 `pgrep` 으로 대상이 맞는지 먼저 확인해 보세요.',
     "pgrep -l report            # report 와 report-archive 가 모두 나온다\npgrep -lx report           # 이름이 정확히 report 인 것만\npkill -x report\nsleep 1; pgrep -l report\n\n# -x 는 이름 전체가 같아야 고른다. pkill report 는 report-archive 까지 끝낸다. 지우기 전에 같은 조건으로 pgrep 해 보는 습관이 사고를 막는다",
     NAMES, [chk('report 가 모두 끝났다', '! /srv/lab/alive.sh "^/srv/lab/bin/report [0-9]+$"'),
             chk('report-archive 는 그대로다', '[ "$(ps -eo stat=,args= | awk \'$1 !~ /^Z/ && $2 ~ /report-archive$/ {n++} END {print n+0}\')" = 2 ]')])
# 4
b.nt('cp -r 이 폴더 속에 폴더를 만들었을 때',
     '`/srv/lab/etc-src` 의 설정을 `/srv/lab/stage/current` 에 **똑같이** 올리려고 `cp -r /srv/lab/etc-src /srv/lab/stage/current` 를 했더니, 설정 파일이 `current` 안에 바로 놓이지 않고 `current/etc-src/…` 로 한 겹 더 들어가 버렸습니다.\n\n`/srv/lab/stage/current` 가 `etc-src` 와 **내용이 완전히 같아지게** 고치세요. (숨김 파일과 숨김 폴더도 포함입니다. 원본은 그대로 두고, `current` 는 폴더로 남아야 합니다)',
     '`cp -r 원본 목적지` 는 목적지가 이미 있는 폴더이면 그 안에 원본 폴더를 통째로 넣습니다. 폴더의 내용만 넣으려면 원본 경로를 어떻게 쓸지 생각해 보세요. `*` 로 옮기면 이름이 점으로 시작하는 파일이 빠집니다. `diff -r` 로 두 폴더를 비교할 수 있습니다.',
     "ls -A /srv/lab/stage/current\nrm -rf /srv/lab/stage/current/etc-src\ncp -r /srv/lab/etc-src/. /srv/lab/stage/current/\ndiff -r /srv/lab/etc-src /srv/lab/stage/current && echo same\n\n# 원본 끝에 /. 를 붙이면 '폴더 자체'가 아니라 '안의 내용(숨김 포함)'을 복사한다. cp -r etc-src/* 는 .env 와 .secret 을 놓친다",
     CPSRC, [chk('current 가 폴더이고 원본과 같다', '[ -d /srv/lab/stage/current ] && [ ! -L /srv/lab/stage/current ] && diff -r /srv/lab/etc-src /srv/lab/stage/current >/dev/null 2>&1'),
             chk('원본은 그대로다', 'cd /srv/lab/etc-src && (find . -type f | sort | xargs sha256sum; find . | sort) > /tmp/.src2.out && cmp -s /tmp/.src2.out /srv/lab/.src.sum')])
# 5
b.nt('소유자 권한은 두고 그룹·기타만 정리하기',
     '`/srv/lab/web` 아래 폴더와 파일의 권한이 제각각입니다(소유자 권한도 파일마다 다릅니다). 다음 규칙으로 **전체**를 정리하세요.\n\n- **소유자** 권한은 지금 그대로 둡니다.\n- **그룹** 은 읽기만 가능해야 합니다. 단, 폴더와 소유자가 실행할 수 있는 파일은 그룹도 실행(폴더는 들어가기)이 가능해야 합니다. 그 밖의 파일에는 그룹 실행 권한을 주지 않습니다.\n- **그 밖의 사용자** 는 아무 권한도 없어야 합니다.\n\n(숨김 파일과 `/srv/lab/web` 폴더 자체도 포함입니다)',
     '기호 모드는 `u`·`g`·`o` 뒤에 `=` 로 그 칸의 권한을 통째로 정합니다. `man chmod` 의 설명 중 "실행 권한이 이미 있거나 폴더일 때만" 주는 글자가 따로 있습니다. `-R` 로 전체에 적용할 수 있습니다.',
     "chmod -R g=rX,o= /srv/lab/web\nfind /srv/lab/web -printf '%m %p\\n' | sort -k2\n\n# X(대문자)는 폴더이거나 누군가 이미 실행할 수 있는 파일에만 x 를 준다. x 는 모든 파일에 실행을 주고, 755 같은 숫자는 소유자 권한을 덮어쓴다",
     WEB, [chk('모든 항목이 규칙대로다', '( while read p m; do u=${m%??}; want="${u}$(( (u & 1) + 4 ))0"; [ "$(stat -c %a "$p")" = "$want" ] || exit 1; done < /srv/lab/.web.orig )'),
           chk('파일이 모두 남아 있다', '[ "$(find /srv/lab/web | wc -l)" = "$(wc -l < /srv/lab/.web.orig)" ]')])
# 6
b.nt('같은 이름 프로세스의 실제 메모리 합계',
     '`memworker` 라는 이름의 프로세스가 3개 돌고 있습니다(이름이 다른 `cachewarm` 도 하나 돌고 있습니다). `memworker` 3개가 **실제로 차지한 물리 메모리**의 합계를 **KB 단위 숫자만** `/tmp/memsum.txt` 에 저장하세요. (프로세스는 끄지 마세요. 아주 작은 오차만 허용됩니다)',
     '`ps` 의 메모리 칸은 한 가지가 아닙니다. `man ps` 에서 실제 물리 메모리에 올라온 크기를 뜻하는 칸이 어느 것인지 확인하세요. 이름으로 고르는 옵션과 칸을 직접 고르는 옵션이 있고, 합계는 `awk` 로 낼 수 있습니다.',
     "ps -C memworker -o pid,vsz,rss,comm\nps -C memworker -o rss= | awk '{s += $1} END {print s}' > /tmp/memsum.txt\ncat /tmp/memsum.txt\n\n# RSS 가 실제로 물리 메모리에 올라온 크기(KB), VSZ 는 예약한 주소 공간이라 다른 값이다. -C 는 정확한 이름으로 고르므로 cachewarm 은 빠진다. ps aux | grep 으로 합칠 때는 grep 자신의 줄이 섞이지 않게 한다",
     MEM, [chk('숫자만 저장했다', 'grep -Eq "^[0-9]+$" /tmp/memsum.txt 2>/dev/null && [ "$(grep -c . /tmp/memsum.txt)" = 1 ]'),
           chk('memworker 3개의 RSS 합계와 맞다', 'e=$(/srv/lab/rss.sh); v=$(tr -d " \\r\\n" < /tmp/memsum.txt 2>/dev/null); [ "$e" -gt 50000 ] && [ -n "$v" ] && [ "$v" -ge $((e * 995 / 1000)) ] && [ "$v" -le $((e * 1005 / 1000)) ]'),
           chk('프로세스는 그대로 돌고 있다', '[ "$(ps -C memworker -o pid= | wc -l)" = 3 ]')])
# 7
b.nt('ps | grep 이 자기 자신까지 세는 함정',
     '동료가 `ps aux | grep indexer | wc -l` 로 `indexer` 프로세스 개수를 세는 스크립트를 썼는데, 실제보다 **하나 더** 나온다고 합니다. 지금 `indexer` 는 3개가 돌고 있습니다. 직접 확인해 보세요.\n\n`/tmp/count.sh` 를 만드세요. 실행하면 **지금 돌고 있는 `indexer` 프로세스의 개수만** 출력해야 합니다. (프로세스가 늘거나 줄어도 맞아야 합니다. 채점은 스크립트를 실행해 3일 때와 4일 때를 봅니다)',
     '`grep indexer` 는 `indexer` 라는 글자가 든 줄을 모두 찾는데, 그 `grep` 프로세스의 명령줄에도 같은 글자가 들어 있습니다. 이를 피하는 방법은 여러 가지입니다. 이름으로 프로세스를 고르는 명령이 따로 있고, 글자를 살짝 비틀어 쓰는 관용구도 있습니다.',
     "ps aux | grep indexer | wc -l     # 4 로 나온다 (grep 자신 포함)\ncat > /tmp/count.sh <<'EOF'\npgrep -c -x indexer\nEOF\nbash /tmp/count.sh\n\n# 다른 방법: ps aux | grep '[i]ndexer' | wc -l (정규식 [i]ndexer 는 명령줄에 쓴 글자 '[i]ndexer' 와 맞지 않아 grep 자신이 빠진다), ps -C indexer -o pid= | wc -l",
     CNT, [chk('스크립트가 있다', '[ -s /tmp/count.sh ]'),
           chk('돌고 있는 개수(3)를 숫자만 출력한다', 'bash /tmp/count.sh > /tmp/.c1.out 2>/dev/null </dev/null; [ "$(tr -d " \\r\\n" < /tmp/.c1.out)" = "$(/srv/lab/cnt.sh)" ] && [ "$(grep -c . /tmp/.c1.out)" = 1 ] && [ "$(/srv/lab/cnt.sh)" = 3 ]'),
           chk('하나 늘어도 맞다(4)', '/srv/lab/t7.sh; [ "$(tr -d " \\r\\n" < /tmp/.c2.out)" = 4 ]')])
# 8
b.choice('권한만 바꿨을 때 바뀌는 시각', '파일 내용은 건드리지 않고 `chmod 600 file` 만 실행했습니다. `stat file` 로 보면 어떤 시각이 바뀔까요?', '1번 실습에서 두 시각을 비교해 어떤 파일이 "권한만 바뀐" 파일인지 가렸습니다.',
         ['상태 변경 시각(Change)만 바뀌고 수정 시각(Modify)은 그대로다', '수정 시각(Modify)과 상태 변경 시각(Change)이 모두 바뀐다', '수정 시각(Modify)만 바뀌고 상태 변경 시각(Change)은 그대로다', '접근 시각(Access)만 바뀌고 나머지는 그대로다'], 0,
         '파일 내용을 쓰면 수정 시각(mtime)과 상태 변경 시각(ctime)이 함께 바뀝니다. 권한·소유자·링크 수 같은 inode 정보만 바꾸면 ctime 만 바뀝니다. 그래서 ctime 이 mtime 보다 늦은 파일은 "내용은 그대로인데 상태만 바뀐" 파일입니다. ctime 은 사용자가 임의로 되돌릴 수 없어 사고 조사에 쓰입니다.')
# 9
b.fill('실행 권한을 필요한 곳에만', '폴더에는 들어갈 수 있게 실행 권한을 주되, 일반 파일에는 실행 권한이 새로 붙지 않게 그룹에 읽기를 주려고 합니다. 빈칸을 채우세요.', '5번 실습에서 쓴 글자입니다.',
       'chmod -R g=r{0},o= /srv/web', ['X', 'x', 's', 'w', 't'], [0],
       '대문자 X 는 대상이 폴더이거나 이미 누군가 실행할 수 있는 파일일 때만 x 를 줍니다. 소문자 x 는 모든 파일에 실행 권한을 줘서 설정 파일까지 실행 가능하게 만듭니다. s 는 setuid/setgid, t 는 sticky 비트이고, w 는 쓰기입니다.')
# 10
b.order('같은 이름의 프로세스 중 하나만 끄는 순서', '이름이 같은 프로세스 여러 개 중 하나만 끄려고 합니다. 끄기 전에 대상을 확실히 하고 끈 뒤에도 결과를 확인하는, 안전한 순서로 놓으세요.', '끄는 명령에 쓸 패턴이 맞는지 확인하는 단계가 어디에 들어갈까요?',
        ['pkill -f 에 방금 확인한 패턴 그대로 주어 끈다', 'pgrep 으로 같은 이름 프로세스의 명령줄을 모두 본다', '남은 프로세스가 의도한 것들인지 pgrep 으로 다시 확인한다', '패턴을 좁혀 pgrep 결과가 끌 대상 하나뿐인지 확인한다'], [1, 3, 0, 2],
        '이름이 같으면 명령줄 인자로 구분합니다. 먼저 전체 명령줄을 보고, 패턴을 좁혀 정확히 하나만 고르는지 pgrep 으로 확인한 뒤, 확인한 패턴 그대로 pkill 합니다. 패턴이 너무 넓으면 billing-retry 처럼 앞부분이 같은 다른 프로세스까지 끝납니다. 마지막에 남은 것을 다시 확인합니다.')

if __name__ == '__main__':
    preview(b)
