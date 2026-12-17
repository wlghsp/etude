import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 648: 단원 54(텍스트·파일 도구 심화)의 짝 실습. 퀴즈로만 본 comm·grep -P·grep 종료 코드·tar 증분·cp 백업·mktemp·${변수 치환}·pipefail 을 터미널에서 직접 해 본다.
# 비교한 기존 리눅스 터미널 세트(리눅스 카테고리 전체 목록 조회):
#  - 480 (grep -E·-o·-vc·-nw, sort -k·-h, uniq -c, join, sha256sum -c): 8번 grep -P 는 룩비하인드로 "필드 값만" 꺼내고 target_user= 같은 비슷한 이름을 걸러낸다(-o 단순 추출과 다름). comm 은 480 의 join 과 달리 집합 차이/교집합이다.
#  - 370 (diff·patch·cmp -s·ln): 패치는 순서 문제(order)로만 다루고 터미널 과제는 겹치지 않게 했다.
#  - 338 (tar czf·tzf·xzf -C·--exclude, gzip -k, cp -p, sha256sum, 날짜 백업명): 4번은 "마지막 백업 이후 바뀐 파일만" 증분(--newer-mtime / find -newer)으로 ctime 함정까지 다룬다.
#  - 335·479 (set -e/-eu, trap EXIT, 인자 처리): 이번 pipefail 은 "파이프 중간 실패가 가려지는" 문제 하나에 집중하고, 6번 mktemp -d 는 479 의 trap 과 달리 안전한 임시 폴더 이름이 핵심이다.
#  - 641~644 (링크·신호·날짜 / find·dd·split / sed·awk·시스템 정보 / 환경변수): 7번 ${p##*/}·${p%/*} 는 확장자 바꾸기(35번)·기본값 ${V:-}(350)와 달리 경로를 폴더/이름으로 쪼개는 것이다.
#  - 17·34·35·47~50·341·344 (grep 기본 옵션, 종료 코드 exit N, $?): 3번은 grep 의 종료 코드 0/1/2 를 구분해 스크립트 결과로 쓰는 것이다.
#  - 5번 cp --backup=numbered 는 cp -p(338)·cp 기본(1)·rename(1)과 겹치지 않는다.
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU grep 3.7, tar 1.34, perl 있음). 체크는 모두 dash 로 돌고, 스크립트는 bash 로 실행한다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz /tmp/.t_* /tmp/.o* /tmp/.e* /tmp/.lst /tmp/tmp.*; mkdir -p /srv/lab"

LISTS = CLEAN + ("; cd /srv/lab && printf 'nginx\\ncurl\\nvim\\ngit\\nopenssl\\ntar\\nhtop\\njq\\nrsync\\ntmux\\nzip\\nlogrotate\\n' > web1.txt"
                 " && printf 'curl\\ngit\\nnginx\\nopenssl\\nvim\\ntmux\\njq\\nunzip\\nlsof\\nstrace\\nhtop\\n' > web2.txt")

AUTHLOG = CLEAN + """; cat > /srv/lab/auth.log <<'EOF'
2026-11-20 09:01:12 INFO login ok user=alice ip=192.0.2.10
2026-11-20 09:02:40 WARN login failed user=bob ip=192.0.2.21 reason=badpass
2026-11-20 09:02:55 WARN login failed user=bob ip=192.0.2.21 reason=badpass
2026-11-20 09:04:03 WARN login failed for target_user=root by user=mallory ip=198.51.100.7
2026-11-20 09:05:31 INFO login ok user=carol ip=192.0.2.33
2026-11-20 09:07:18 WARN login failed user=dave_2 ip=192.0.2.45 reason=locked
2026-11-20 09:08:50 WARN login failed for target_user=admin by user=mallory ip=198.51.100.7
2026-11-20 09:09:02 INFO logout user=alice ip=192.0.2.10
EOF"""

SITE = CLEAN + ("; mkdir -p /srv/lab/site/css /srv/lab/site/img /srv/lab/site/conf && cd /srv/lab/site"
                " && echo '<html>' > index.html && echo 'a{}' > css/app.css && echo png > img/logo.png && echo 'port=80' > conf/site.conf && echo memo > notes.txt"
                " && touch -d '2026-01-10 12:00' index.html css/app.css img/logo.png conf/site.conf notes.txt"
                " && touch -d '2026-01-15 12:00' /srv/lab/last_backup.stamp"
                " && touch -d '2026-01-20 12:00' css/app.css conf/site.conf"
                " && chmod 600 notes.txt")

DEPLOY = CLEAN + ("; mkdir -p /srv/lab/live /srv/lab/release && cd /srv/lab"
                  " && echo 'workers=1' > 'live/app.conf.~1~' && echo 'workers=2' > live/app.conf && echo 'workers=8' > release/app.conf")

ORDERS = CLEAN + "; printf 'id,item,qty\\n1,pen,10\\n2,ink,3\\n3,pad,7\\n4,tape,2\\n5,clip,50\\n' > /srv/lab/orders.csv"

BACKUP = CLEAN + """; mkdir -p /srv/lab/data && seq 1 50 > /srv/lab/data/a.txt; cat > /srv/lab/backup.sh <<'EOF'
#!/bin/bash
# 사용법: backup.sh 폴더
tar cf - "$1" | gzip > /tmp/backup.tar.gz
echo "backup ok"
EOF
chmod +x /srv/lab/backup.sh"""

b = SetBuilder(648, '텍스트·파일 도구 손연습: 목록 비교(comm), grep 룩비하인드와 종료 코드, 증분 tar, 번호 백업, 안전한 임시 폴더, 경로 쪼개기, 파이프 실패 잡기',
               '앞 단원에서 퀴즈로 본 텍스트·파일 도구를 실제 상황에서 직접 써 봅니다. 두 서버의 패키지 목록 비교, 로그에서 필드 값만 정확히 꺼내기, grep 종료 코드로 점검 스크립트 만들기, 마지막 백업 이후 바뀐 파일만 묶기, 덮어쓰기 전에 번호 붙은 백업 남기기, mktemp 로 안전한 임시 폴더 쓰기, 경로를 폴더와 이름으로 쪼개기, 파이프 중간의 실패를 놓치는 백업 스크립트 고치기를 합니다.',
               'linux', '리눅스', 54, 58, '🧰',
               [{"title": "comm(1)", "url": "https://man7.org/linux/man-pages/man1/comm.1.html"},
                {"title": "grep(1)", "url": "https://man7.org/linux/man-pages/man1/grep.1.html"},
                {"title": "GNU tar: Incremental Dumps", "url": "https://www.gnu.org/software/tar/manual/html_node/Incremental-Dumps.html"},
                {"title": "mktemp(1)", "url": "https://man7.org/linux/man-pages/man1/mktemp.1.html"},
                {"title": "Bash: Shell Parameter Expansion", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html"}], 3)

# 1
b.nt('두 서버의 패키지 목록 비교하기 (comm)',
     '웹 서버 두 대의 설치 패키지 목록이 `/srv/lab/web1.txt`, `/srv/lab/web2.txt` 에 있습니다(한 줄에 패키지 하나, **정렬되어 있지 않습니다**). 원본 파일은 고치지 마세요.\n\n1. `web1` 에만 있는 패키지를 `/tmp/only_web1.txt` 에\n2. 두 서버에 **모두** 있는 패키지를 `/tmp/both.txt` 에\n\n저장하세요. 둘 다 정렬된 상태의 한 줄에 하나씩입니다.',
     '두 정렬된 목록을 줄 단위로 비교해 "왼쪽에만 / 오른쪽에만 / 둘 다" 세 갈래로 나누는 명령이 있습니다. 입력이 정렬되어 있어야 한다는 점에 주의하세요.',
     "sort /srv/lab/web1.txt > /tmp/a.sorted\nsort /srv/lab/web2.txt > /tmp/b.sorted\ncomm -23 /tmp/a.sorted /tmp/b.sorted > /tmp/only_web1.txt\ncomm -12 /tmp/a.sorted /tmp/b.sorted > /tmp/both.txt\ncat /tmp/only_web1.txt; echo ---; cat /tmp/both.txt\n\n# comm 은 3열(1열: 파일1에만, 2열: 파일2에만, 3열: 둘 다)로 나누고, -1 -2 -3 은 그 열을 숨긴다. -23 이면 1열만, -12 면 3열만 남는다. 정렬 안 된 입력에 쓰면 결과가 틀리고 경고가 나온다",
     LISTS, [chk('web1 에만 있는 목록이 맞다', 'grep -vxFf /srv/lab/web2.txt /srv/lab/web1.txt | sort > /tmp/.e1; [ -s /tmp/.e1 ] && cmp -s /tmp/.e1 /tmp/only_web1.txt'),
             chk('공통 목록이 맞다', 'grep -xFf /srv/lab/web2.txt /srv/lab/web1.txt | sort > /tmp/.e2; [ -s /tmp/.e2 ] && cmp -s /tmp/.e2 /tmp/both.txt'),
             chk('원본 목록은 그대로다', '[ "$(wc -l < /srv/lab/web1.txt)" -eq 12 ] && [ "$(wc -l < /srv/lab/web2.txt)" -eq 11 ]')])
# 2
b.nt('로그에서 필드 값만 정확히 꺼내기 (grep -P)',
     '`/srv/lab/auth.log` 에서 **로그인에 실패한**(`login failed`) 줄의 `user=` 뒤에 오는 **계정 이름만**(`user=` 글자는 빼고) 뽑아, 중복 없이 정렬해 한 줄에 하나씩 `/tmp/failed_users.txt` 에 저장하세요.\n\n일부 줄에는 공격 대상 계정을 뜻하는 `target_user=` 도 있습니다. 그건 포함하면 안 됩니다.',
     '`grep -o` 에 Perl 호환 정규식 옵션을 쓰면 "이 글자 바로 뒤"를 조건으로만 쓰고 결과에는 넣지 않는 문법(룩비하인드)을 쓸 수 있습니다. 단어 경계를 함께 생각해 보세요.',
     "grep 'login failed' /srv/lab/auth.log | grep -oP '\\buser=\\K\\w+' | sort -u > /tmp/failed_users.txt\ncat /tmp/failed_users.txt\n\n# (?<=\\buser=)\\w+ 로 써도 같다. \\b 가 있어서 target_user= 의 user= 는 앞이 글자(_)라 경계가 아니므로 맞지 않는다. \\K 는 \"여기까지는 결과에서 버려라\"는 뜻",
     AUTHLOG, [chk('목록을 저장했다', '[ -s /tmp/failed_users.txt ]'),
               chk('실패한 계정만 정확히 들어 있다', r"""perl -ne 'print "$1\n" if /login failed/ && /\buser=(\w+)/' /srv/lab/auth.log | sort -u > /tmp/.e1; cmp -s /tmp/.e1 /tmp/failed_users.txt""")])
# 3
b.nt('grep 종료 코드로 점검 스크립트 만들기',
     'SSH 설정 점검 스크립트 `/tmp/sshcheck.sh` 를 만드세요. 설정 파일 경로를 첫 번째 인자로 받아, 줄 맨 앞에서 시작하는 `PermitRootLogin no` 가 있는지 `grep` 으로 확인합니다.\n\n| 상황 | 출력(그대로) | 종료 코드 |\n|---|---|---|\n| 그 줄이 있다 | `OK` | 0 |\n| 파일은 있는데 그 줄이 없다(`#` 로 주석 처리된 줄, `yes` 도 포함) | `NEEDS FIX` | 1 |\n| 파일이 없다 | `ERROR` | 2 |\n\n출력은 위 한 단어뿐이어야 합니다(grep 이 찾은 줄이 화면에 섞이면 안 됩니다). 채점은 여러 설정 파일로 스크립트를 실행해 봅니다.',
     '`grep` 은 찾으면 0, 못 찾으면 1, 파일을 못 여는 등 오류면 2 로 끝납니다. 출력은 조용히 하는 옵션을 쓰고, 종료 코드를 바로 변수에 담아 갈라 보세요.',
     "cat > /tmp/sshcheck.sh <<'EOF'\n#!/bin/bash\ngrep -qs '^PermitRootLogin no' \"$1\"\nrc=$?\nif [ $rc -eq 0 ]; then\n  echo OK\n  exit 0\nelif [ $rc -eq 1 ]; then\n  echo 'NEEDS FIX'\n  exit 1\nelse\n  echo ERROR\n  exit 2\nfi\nEOF\nbash /tmp/sshcheck.sh /etc/hostname; echo \"rc=$?\"\nbash /tmp/sshcheck.sh /no/such; echo \"rc=$?\"\n\n# -q 는 출력 없이 종료 코드만, -s 는 파일 오류 메시지를 숨긴다. $? 는 바로 다음 명령이 지우므로 rc 에 먼저 담아 둔다. 1(못 찾음)과 2(오류)를 구분하는 것이 요점",
     CLEAN, [chk('스크립트가 있고 grep 을 쓴다', "[ -s /tmp/sshcheck.sh ] && grep -v '^[[:space:]]*#' /tmp/sshcheck.sh | grep -q grep"),
             chk('설정이 맞으면 OK 와 종료 코드 0', "printf 'Port 22\\nPermitRootLogin no\\n' > /tmp/.t_ok.conf; bash /tmp/sshcheck.sh /tmp/.t_ok.conf > /tmp/.o1 2>/dev/null; r=$?; [ \"$r\" -eq 0 ] && [ \"$(cat /tmp/.o1)\" = OK ]"),
             chk('주석 처리됐거나 yes 면 NEEDS FIX 와 종료 코드 1', "printf '#PermitRootLogin no\\nPort 22\\n' > /tmp/.t_c.conf; printf 'PermitRootLogin yes\\n' > /tmp/.t_y.conf; bash /tmp/sshcheck.sh /tmp/.t_c.conf > /tmp/.o1 2>/dev/null; r1=$?; bash /tmp/sshcheck.sh /tmp/.t_y.conf > /tmp/.o2 2>/dev/null; r2=$?; [ \"$r1\" -eq 1 ] && [ \"$r2\" -eq 1 ] && [ \"$(cat /tmp/.o1)\" = 'NEEDS FIX' ] && [ \"$(cat /tmp/.o2)\" = 'NEEDS FIX' ]"),
             chk('파일이 없으면 ERROR 와 종료 코드 2', "rm -f /tmp/.t_none.conf; bash /tmp/sshcheck.sh /tmp/.t_none.conf > /tmp/.o1 2>/dev/null; r=$?; [ \"$r\" -eq 2 ] && [ \"$(cat /tmp/.o1)\" = ERROR ]")])
# 4
b.nt('마지막 백업 이후 바뀐 파일만 묶기',
     '`/srv/lab/site` 는 웹 사이트 폴더이고, `/srv/lab/last_backup.stamp` 는 마지막 백업을 한 시각을 수정 시각으로 가진 빈 표시 파일입니다. 그 뒤에 **내용이 바뀐 파일만** 골라 `/tmp/incr.tar.gz` 로 묶으세요(증분 백업).\n\n백업 뒤에 내용이 바뀌지 않은 파일은 들어가면 안 됩니다. (묶인 목록에 `site/`, `site/img/` 같은 폴더 항목이 보이는 것은 정상입니다.)',
     'tar 에는 "어느 시각 이후" 것만 담는 옵션이 둘 있습니다. 하나는 파일 상태(권한·소유자·이름 변경 등)가 바뀐 시각까지 새것으로 치고, 다른 하나는 내용이 바뀐 시각만 봅니다. find 로 목록을 만들어 tar 에 넘겨도 됩니다.',
     "cd /srv/lab\ntar czf /tmp/incr.tar.gz --newer-mtime=/srv/lab/last_backup.stamp site\ntar tzf /tmp/incr.tar.gz\n\n# 같은 뜻의 다른 방법: find site -type f -newer /srv/lab/last_backup.stamp > /tmp/list.txt; tar czf /tmp/incr.tar.gz -T /tmp/list.txt\n# --newer(-N)는 mtime 뿐 아니라 ctime 도 본다. ctime 은 내용뿐 아니라 touch·chmod·chown·mv 처럼 파일 상태가 바뀔 때마다 갱신되므로, 파일을 복사·복원·권한 정리한 서버에서는 거의 모든 파일이 새것으로 잡혀 증분의 의미가 없어진다. 내용이 바뀐 시각(mtime)을 보는 --newer-mtime 이나 find -newer 를 쓴다. 폴더 항목(site/, site/img/)이 목록에 보이는 것은 정상이다",
     SITE, [chk('증분 백업 파일이 있다', 'tar tzf /tmp/incr.tar.gz > /tmp/.lst 2>/dev/null && [ -s /tmp/.lst ]'),
            chk('바뀐 파일이 들어 있다', 'tar tzf /tmp/incr.tar.gz > /tmp/.lst 2>/dev/null; grep -q "css/app.css" /tmp/.lst && grep -q "conf/site.conf" /tmp/.lst'),
            chk('바뀌지 않은 파일은 없다', 'tar tzf /tmp/incr.tar.gz > /tmp/.lst 2>/dev/null; [ -s /tmp/.lst ] && ! grep -q "index.html" /tmp/.lst && ! grep -q "logo.png" /tmp/.lst && ! grep -q "notes.txt" /tmp/.lst')])
# 5
b.nt('덮어쓰기 전에 번호 붙은 백업 남기기',
     '`/srv/lab/release/app.conf` 를 운영 폴더에 배포합니다. `/srv/lab/live/app.conf`(현재 설정)를 **덮어쓰되**, 덮어쓰기 직전의 내용은 `app.conf.~2~` 처럼 **번호가 붙은 백업**으로 남기세요. `live` 에는 이미 예전 배포 때 만든 `app.conf.~1~` 이 있고, 이것은 그대로 남아야 합니다.',
     '`cp` 와 `mv` 모두 덮어쓰기 전에 원본을 보관하는 옵션이 있습니다. 보관 이름을 `~` 하나 붙이는 방식과 번호를 매기는 방식 중에서 고를 수 있습니다.',
     "cp --backup=numbered /srv/lab/release/app.conf /srv/lab/live/app.conf\nls -l /srv/lab/live/\ncat /srv/lab/live/app.conf\n\n# -b 는 기본 방식(existing)이라 번호 백업이 이미 있으면 번호를 이어 가고(여기서는 같은 결과), 없으면 app.conf~ 하나만 만들어 바로 앞 것까지만 보관한다. numbered 는 항상 .~1~ .~2~ ... 로 계속 쌓이고, 이미 있는 번호는 건드리지 않는다. mv --backup=numbered 도 같은 방식이다",
     DEPLOY, [chk('새 설정이 배포됐다', 'grep -qx "workers=8" /srv/lab/live/app.conf'),
              chk('덮어쓰기 직전 내용이 번호 백업으로 남았다', '[ "$(cat "/srv/lab/live/app.conf.~2~" 2>/dev/null)" = "workers=2" ]'),
              chk('예전 백업은 그대로다', '[ "$(cat "/srv/lab/live/app.conf.~1~" 2>/dev/null)" = "workers=1" ]')])
# 6
b.nt('mktemp 로 안전한 임시 폴더 쓰기',
     '`/tmp/count.sh` 를 만드세요. 다음을 순서대로 합니다.\n\n1. 임시 **폴더**를 안전하게 만들고 그 경로를 `dir=경로` 한 줄로 출력\n2. `/srv/lab/orders.csv` 를 그 폴더로 복사\n3. 복사본의 줄 수를 `lines=숫자` 한 줄로 출력\n4. 끝나면 임시 폴더를 **지움**\n\n고정된 이름(`/tmp/work` 등)을 쓰면 안 됩니다. 채점은 스크립트를 두 번 실행해 폴더 이름이 매번 다른지, 끝난 뒤 남아 있지 않은지 봅니다.',
     '임시 파일·폴더 이름을 예측 불가능하게 만들어 주는 전용 명령이 있습니다(폴더용 옵션 포함). 정리는 마지막에 `rm` 으로 해도 되지만, 쉘이 종료할 때 실행할 명령을 걸어 두는 `trap` 이면 도중에 멈춰도 정리됩니다.',
     "cat > /tmp/count.sh <<'EOF'\n#!/bin/bash\nwork=$(mktemp -d)\ntrap 'rm -rf \"$work\"' EXIT\necho \"dir=$work\"\ncp /srv/lab/orders.csv \"$work/\"\necho \"lines=$(wc -l < \"$work/orders.csv\")\"\nEOF\nbash /tmp/count.sh\nbash /tmp/count.sh\nls /tmp\n\n# mktemp -d 는 /tmp/tmp.랜덤 같은 이름의 폴더를 권한 700 으로 만든다. /tmp/work 같은 고정 이름은 남이 미리 만들어 둔 링크로 바꿔치기(심볼릭 링크 공격)당할 수 있고, 두 번 동시에 실행하면 서로 덮어쓴다. trap ... EXIT 는 정상 종료와 오류 종료 모두에서 정리한다",
     ORDERS, [chk('스크립트가 mktemp 로 폴더를 만든다', "grep -v '^[[:space:]]*#' /tmp/count.sh | grep -Eq 'mktemp( +[^|;&)]*)? +(-[a-zA-Z]*d[a-zA-Z]*|--directory)( |$|\"|`|\\))'"),
              chk('실행할 때마다 다른 폴더 경로를 출력한다', "bash /tmp/count.sh > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/count.sh > /tmp/.o2 2>/dev/null </dev/null; d1=$(sed -n 's/^dir=//p' /tmp/.o1); d2=$(sed -n 's/^dir=//p' /tmp/.o2); [ -n \"$d1\" ] && [ -n \"$d2\" ] && [ \"$d1\" != \"$d2\" ]"),
              chk('복사본의 줄 수를 출력한다', "bash /tmp/count.sh > /tmp/.o1 2>/dev/null </dev/null; grep -qx 'lines=6' /tmp/.o1"),
              chk('끝나면 임시 폴더가 남지 않는다', "bash /tmp/count.sh > /tmp/.o1 2>/dev/null </dev/null; d1=$(sed -n 's/^dir=//p' /tmp/.o1); [ -n \"$d1\" ] && [ ! -e \"$d1\" ] && [ -z \"$(ls -d /tmp/tmp.* 2>/dev/null)\" ]")])
# 7
b.nt('경로를 폴더와 이름으로 쪼개기 (${ } 치환)',
     '`/tmp/split_paths.sh` 를 만드세요. 첫 번째 인자로 받은 파일에 한 줄에 하나씩 파일 경로가 들어 있습니다. 각 줄을 `폴더,확장자를 뗀 이름` 으로 바꿔 출력하세요.\n\n예: `/var/log/app/error.2026-11-01.log` → `/var/log/app,error.2026-11-01`\n\n`basename`, `dirname`, `sed`, `awk`, `cut` 같은 **외부 명령 없이** 쉘의 변수 치환(`${변수...}`)만 쓰세요. 폴더 이름에 점이 든 경로(`/home/kim/my.notes/todo.txt`)도 맞아야 합니다. 채점은 다른 입력 파일로도 실행해 봅니다.',
     '쉘 변수는 값의 앞쪽에서 패턴을 잘라내는 치환(`#`, `##`)과 뒤쪽에서 잘라내는 치환(`%`, `%%`)이 있습니다. 가장 짧게 자르는지, 가장 길게 자르는지가 갈립니다. 파일 이름만 먼저 얻은 다음 그 이름에서 확장자를 떼는 순서로 생각해 보세요.',
     "cat > /tmp/split_paths.sh <<'EOF'\n#!/bin/bash\nwhile read -r p; do\n  dir=${p%/*}\n  file=${p##*/}\n  echo \"$dir,${file%.*}\"\ndone < \"$1\"\nEOF\nprintf '/var/log/app/error.2026-11-01.log\\n/home/kim/my.notes/todo.txt\\n' > /tmp/p.txt\nbash /tmp/split_paths.sh /tmp/p.txt\n\n# ${p%/*}: 뒤에서 가장 짧게 \"/뭐든\" 을 자르면 폴더. ${p##*/}: 앞에서 가장 길게 \"뭐든/\" 을 자르면 파일 이름. ${file%.*}: 뒤에서 가장 짧게 \".뭐든\" 을 자르면 마지막 확장자만 떨어진다. 전체 경로에 ${p%.*} 를 쓰면 my.notes 의 점에서 잘못 잘린다",
     CLEAN, [chk('스크립트가 있고 변수 치환을 쓴다', "[ -s /tmp/split_paths.sh ] && grep -v '^[[:space:]]*#' /tmp/split_paths.sh | grep -Eq '\\$\\{[A-Za-z_]+(##|%)'"),
             chk('쉘 안에서만 처리한다', "[ -s /tmp/split_paths.sh ] && ! grep -v '^[[:space:]]*#' /tmp/split_paths.sh | grep -Eq '(^|[^A-Za-z0-9_])(basename|dirname|sed|awk|cut|perl)([^A-Za-z0-9_]|$)'"),
             chk('여러 경로를 맞게 쪼갠다', "printf '/var/log/app/error.2026-11-01.log\\n/srv/data/report.final.txt\\n/etc/hosts.log\\n/home/kim/my.notes/todo.txt\\n' > /tmp/.t_p1; printf '/var/log/app,error.2026-11-01\\n/srv/data,report.final\\n/etc,hosts\\n/home/kim/my.notes,todo\\n' > /tmp/.e1; bash /tmp/split_paths.sh /tmp/.t_p1 > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.e1 /tmp/.o1"),
             chk('다른 입력에서도 맞다', "printf '/opt/a/b/c.d.e.log\\n/tmp/z/readme.txt\\n' > /tmp/.t_p2; printf '/opt/a/b,c.d.e\\n/tmp/z,readme\\n' > /tmp/.e2; bash /tmp/split_paths.sh /tmp/.t_p2 > /tmp/.o2 2>/dev/null </dev/null; cmp -s /tmp/.e2 /tmp/.o2")])
# 8
b.nt('파이프 중간의 실패 놓치지 않기 (pipefail)',
     '`/srv/lab/backup.sh 폴더` 는 폴더를 tar 로 묶어 gzip 으로 압축하는 백업 스크립트입니다. 그런데 없는 폴더를 주어도 `backup ok` 를 출력하고 성공(종료 코드 0)으로 끝납니다(`bash /srv/lab/backup.sh /srv/lab/nodir; echo $?` 로 확인해 보세요).\n\n스크립트를 고쳐서 tar 가 실패하면 **`backup ok` 를 출력하지 않고 0 이 아닌 종료 코드**로 끝나게 하세요. 정상 폴더에서는 지금처럼 동작해야 합니다.',
     '파이프라인의 종료 코드는 기본적으로 맨 마지막 명령의 것입니다. 중간 명령이 실패해도 파이프 전체를 실패로 치게 만드는 쉘 옵션이 있고, 실패가 나면 스크립트를 멈추게 하는 옵션과 같이 써야 다음 줄이 실행되지 않습니다.',
     "sed -i '2i set -eo pipefail' /srv/lab/backup.sh\ncat /srv/lab/backup.sh\nbash /srv/lab/backup.sh /srv/lab/nodir; echo \"rc=$?\"\nbash /srv/lab/backup.sh /srv/lab/data; echo \"rc=$?\"\n\n# tar 는 2 로 실패해도 파이프의 끝인 gzip 이 성공(0)이라 전체가 성공으로 보였다. pipefail 이 있으면 파이프의 종료 코드가 \"마지막으로 실패한 명령의 것\"이 되고, set -e 가 그 실패에서 스크립트를 끝낸다. 한쪽만 있으면 echo 가 계속 실행된다",
     BACKUP, [chk('파이프 중간 실패를 잡는 방식을 쓴다', "grep -v '^[[:space:]]*#' /srv/lab/backup.sh | grep -Eq 'pipefail|PIPESTATUS'"),
              chk('정상 폴더는 backup ok 와 종료 코드 0, 압축 파일도 정상', "rm -f /tmp/backup.tar.gz; bash /srv/lab/backup.sh /srv/lab/data > /tmp/.o1 2>/dev/null </dev/null; r=$?; [ \"$r\" -eq 0 ] && grep -qx 'backup ok' /tmp/.o1 && gzip -t /tmp/backup.tar.gz"),
              chk('없는 폴더는 backup ok 없이 실패로 끝난다', "rm -f /tmp/backup.tar.gz; bash /srv/lab/backup.sh /srv/lab/nodir > /tmp/.o2 2>/dev/null </dev/null; r=$?; [ \"$r\" -ne 0 ] && ! grep -q 'backup ok' /tmp/.o2")])
# 9
b.choice('grep 으로 IP 를 셌는데 숫자가 너무 많다', '`grep -c 192.0.2.5 access.log` 로 접속 횟수를 셌더니 실제보다 많이 나왔고, 줄을 확인해 보니 `192x0y2z5` 같은 엉뚱한 줄도 있었습니다. 원인과 올바른 해결은?', '정규식에서 점(.)이 무엇을 뜻하는지 떠올려 보세요.',
         ["점(.)이 \"아무 글자 한 개\"라서 다른 글자가 낀 줄도 맞는다. -F 로 글자 그대로 찾는다", "-c 는 맞는 줄이 아니라 맞은 글자 수를 세는 옵션이라서 많이 나온다. -n 으로 바꿔 줄 번호로 센다", "기본 정규식이라 점이 아무 글자로 해석된다. -E 를 붙여 확장 정규식으로 바꾸면 점이 글자 그대로 취급된다", "grep 은 기본적으로 기호를 느슨하게 비교해서 그렇다. -s 를 붙여 글자를 엄격하게 비교하게 한다"], 0,
         '정규식의 점은 줄바꿈이 아닌 아무 글자 한 개를 뜻합니다. -F(고정 문자열)는 정규식 해석 없이 글자 그대로 찾고, 점을 \\. 로 쓰는 방법도 있습니다. -E 에서도 점은 여전히 아무 글자이고, -c 는 맞는 줄 수를 셉니다. 참고로 192.0.2.50 같은 접두사 일치까지 막으려면 -w 를 함께 씁니다.')
# 10
b.fill('같은 낱말이 연달아 두 번 나오는 줄', '문서에서 "the the" 처럼 같은 낱말이 연달아 두 번 쓰인 줄을 찾으려고 합니다. 앞의 괄호가 잡은 낱말을 다시 가리키는 역참조를 채우세요.', '첫 번째 괄호 묶음을 가리키는 표기입니다.',
       "grep -nE '\\b([A-Za-z]+) {0}\\b' README.md", ['\\1', '\\2', '$1', '&', '[1]'], [0],
       '`\\1` 은 첫 번째 괄호가 실제로 맞춘 글자와 같은 글자를 뜻합니다. `([A-Za-z]+) \\1` 은 "낱말, 공백, 같은 낱말" 이라서 the the 는 맞고 the then 은 맞지 않습니다(뒤의 \\b 가 낱말 끝을 확인). $1 은 쉘이나 perl 치환 쪽 표기이고 & 는 sed 치환에서 맞은 전체를 뜻합니다.')
# 11
b.order('패치로 설정 변경 배포하기', '개발 PC 에서 고친 설정 파일을 서버의 원본에 패치로 반영하려고 합니다. 안전하게 진행하는 순서로 놓으세요.', '서버에 실제로 손대기 전에 확인할 일이 하나 있습니다.',
        ['patch < fix.patch 로 서버의 파일에 실제로 적용한다', 'diff -u 원본 수정본 > fix.patch 로 변경분을 패치 파일로 만든다', 'patch --dry-run < fix.patch 로 문제없이 적용되는지만 시험한다', 'fix.patch 를 서버로 옮긴다'], [1, 3, 2, 0],
        '변경분(diff -u)을 만들고, 서버로 옮긴 뒤, --dry-run 으로 파일을 건드리지 않고 시험한 다음, 마지막에 실제로 적용합니다. 서버의 원본이 그사이 달라졌다면 dry-run 단계에서 어긋남이 드러나므로 파일이 반쯤 고쳐지는 일을 막을 수 있습니다.')

if __name__ == '__main__':
    preview(b)
