import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 677: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 — 스크립트를 직접 써서 돌려 보는 8개 과제.
# 비교한 기존 세트(리눅스 터미널 전체 + 형제 파일 643~667):
#  - 479(인자 "$@"·shift·getopts·set -eu·배열·연관 배열·read here-string·local·trap EXIT), 649(timeout·재시도·case 서비스·set -x·xargs -P·PID 파일·CRLF·base64+source),
#    660(연관 배열 집계·mapfile·key=value 읽기·wait -n·diff -r·fold·함수 라이브러리·local 버그) 는 모두 피했다.
#  - 1 번호 회전 스크립트: 546(logrotate 설정 도구)·648(cp --backup=numbered) 과 달리 도구 없이 .1→.2→.3 로 밀고 가장 오래된 것을 지우는 스크립트를 직접 쓰고, 빈 칸(일부 세대 없음)까지 견딘다.
#  - 2 flock 중복 실행 방지: 123 은 cron 줄에 flock 을 붙이는 문제, 651 은 trap 으로 lock 파일을 치우는 문제. 여기는 스크립트 안에서 flock -n 으로 두 번째 실행을 종료 코드 9 로 즉시 끝내는 가드를 쓴다(락은 프로세스가 죽으면 자동 해제 → 남는 lock 파일 정리 불필요).
#  - 3 heredoc: 335 는 heredoc 으로 첫 스크립트 만들기. 여기는 변수가 펼쳐지는 줄과 $remote_addr 가 글자 그대로 남아야 하는 줄이 한 파일에 섞인 설정 생성(따옴표 EOF 와 \$ 선택).
#  - 4 printf %q: 이름에 공백·따옴표·*·$( ) 가 든 파일을 지우는 스크립트를 "생성"할 때의 안전한 인용(648 은 경로 쪼개기·pipefail, 649 는 base64 — 인용 주제 없음).
#  - 5 ${1:?}·${s//a/b}: 350 은 ${NAME:-guest} 기본값, 648 은 ${var%/*} 경로 쪼개기. 여기는 필수 인자 오류와 전부 치환.
#  - 6 PIPESTATUS: 648 은 pipefail 로 종료 코드 하나만 얻는다. 여기는 단계마다의 종료 코드를 배열로 모아 기록한다.
#  - 7 trap ERR + $LINENO: 479/651 은 trap EXIT/TERM. 여기는 실패한 줄 번호를 남긴다(줄이 밀려도 맞아야 함).
#  - 8 프로세스 치환 <( ): 370 은 파일 두 개 diff, 648 은 comm 으로 패키지 목록 비교(파일 기준). 여기는 "명령 두 개의 출력"을 임시 파일 없이 비교한다.
#  - 객관식 read -p 프롬프트, 빈칸 noclobber 덮어쓰기(>|), 순서 가드 스크립트 작성 순서는 위 세트에 없는 소재다.
# 샌드박스(etude-linux, Ubuntu 22.04, bash 5.1): flock 있음, python3·crontab 없음. 학습자는 root. 모든 스크립트는 bash 로 실행한다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/site.flat; mkdir -p /srv/lab"

ROT = CLEAN + r"""
mkdir -p /srv/lab/logs && cd /srv/lab/logs
echo cur > app.log; echo o1 > app.log.1; echo o2 > app.log.2; echo o3 > app.log.3"""

FLOCK = CLEAN + r"""
cat > /srv/lab/job.sh <<'EOF'
#!/bin/bash
echo "start $$" >> /srv/lab/runs.log
sleep 3
echo "end $$" >> /srv/lab/runs.log
EOF
chmod +x /srv/lab/job.sh"""

HEREDOC = CLEAN

QUOTE = CLEAN + r"""
mkdir -p /srv/lab/data && cd /srv/lab/data
touch 'my report.txt' "it's.txt" plain.txt keep.txt
printf '%s\n' 'my report.txt' "it's.txt" plain.txt > /srv/lab/names.txt"""

SLUG = CLEAN

PIPE = CLEAN + r"""
printf '#!/bin/sh\necho hi\nexit 0\n' > /srv/lab/s1.sh
printf '#!/bin/sh\ncat\nexit 3\n' > /srv/lab/s2.sh
printf '#!/bin/sh\ncat > /dev/null\nexit 0\n' > /srv/lab/s3.sh
chmod +x /srv/lab/s1.sh /srv/lab/s2.sh /srv/lab/s3.sh"""

ETL = CLEAN + r"""
printf 'b,2\na,1\nc,3\n' > /srv/lab/src.csv
cat > /srv/lab/etl.sh <<'EOF'
#!/bin/bash
set -e
echo "extract"
cp /srv/lab/src.csv /srv/lab/work.csv
echo "transform"
sort /srv/lab/work.csv -o /srv/lab/work.csv
echo "load"
cp /srv/lab/work.csv /srv/lab/nodir/out.csv
echo "done"
EOF"""

LISTS = CLEAN + r"""
printf '#!/bin/sh\nprintf "nginx\\ncurl\\nvim\\n"\n' > /srv/lab/list_a.sh
printf '#!/bin/sh\nprintf "vim\\ngit\\ncurl\\n"\n' > /srv/lab/list_b.sh
chmod +x /srv/lab/list_a.sh /srv/lab/list_b.sh"""

b = SetBuilder(677, '스크립트 손연습: 번호 회전, 중복 실행 막기, 설정 생성, 안전한 인용, 필수 인자, 파이프 종료 코드, 실패 줄 번호, 프로세스 치환',
               '앞 단원에서 한 줄씩 본 쉘 스크립트 기법을 직접 짜서 돌려 봅니다. 로그를 번호로 밀어 보관하는 회전 스크립트, flock 으로 두 번째 실행을 바로 끝내는 가드, 변수가 펼쳐지는 줄과 글자 그대로 남는 줄이 섞인 설정 생성, 이름이 까다로운 파일을 지우는 스크립트의 안전한 생성, 필수 인자와 전체 치환, 파이프 단계별 종료 코드 기록, 실패한 줄 번호를 남기는 trap, 임시 파일 없는 명령 출력 비교를 다룹니다.',
               'linux', '리눅스', 55, 78, '📜',
               [{"title": "Bash Reference: Shell Parameter Expansion", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html"},
                {"title": "Bash Reference: Process Substitution", "url": "https://www.gnu.org/software/bash/manual/html_node/Process-Substitution.html"},
                {"title": "flock(1)", "url": "https://man7.org/linux/man-pages/man1/flock.1.html"},
                {"title": "Bash Reference: Redirections", "url": "https://www.gnu.org/software/bash/manual/html_node/Redirections.html"}], 3)

# 1
ROT_PRE = r"""d=/srv/lab/logs; rm -rf $d; mkdir -p $d; cd $d; """
b.nt('번호로 밀어 보관하는 로그 회전 스크립트',
     '`/srv/lab/logs/app.log` 를 **3세대까지만 보관**하는 회전 스크립트 `/srv/lab/rotate.sh` 를 만드세요(도구 없이 직접). 실행하면 다음처럼 됩니다.\n\n- `app.log.2` → `app.log.3`, `app.log.1` → `app.log.2`, `app.log` → `app.log.1` 로 한 칸씩 밀기 (가장 오래된 `app.log.3` 은 사라짐)\n- 새 빈 `app.log` 를 만들어 두기\n- 일부 세대가 없는 상태(예: `app.log.2` 없음)에서도 오류 없이 끝나야 함\n\n스크립트는 `bash /srv/lab/rotate.sh` 로 실행되며, 어느 디렉터리에서 실행해도 동작해야 합니다.',
     '밀 때 순서가 중요합니다. 어느 쪽부터 옮겨야 앞의 파일을 덮어쓰지 않을지 생각하고, 없는 파일은 건너뛰게 만드세요.',
     "cat > /srv/lab/rotate.sh <<'EOF'\n#!/bin/bash\ncd /srv/lab/logs || exit 1\nrm -f app.log.3\n[ -e app.log.2 ] && mv app.log.2 app.log.3\n[ -e app.log.1 ] && mv app.log.1 app.log.2\n[ -e app.log ] && mv app.log app.log.1\n: > app.log\nexit 0\nEOF\nbash /srv/lab/rotate.sh\nls -l /srv/lab/logs\n\n# 오래된 쪽부터 옮겨야 덮어쓰지 않는다. [ -e x ] && mv ... 는 마지막 줄이 거짓이면 종료 코드가 1 이 되므로 끝에 exit 0 을 둔다(또는 if 문). 운영에서는 logrotate 가 같은 일을 한다",
     ROT, [chk('3세대가 꽉 찬 상태에서 한 칸씩 밀리고 가장 오래된 것이 사라진다',
               ROT_PRE + r'''echo cur > app.log; echo o1 > app.log.1; echo o2 > app.log.2; echo o3 > app.log.3
cd /; bash /srv/lab/rotate.sh >/dev/null 2>&1 || exit 1
[ "$(cat $d/app.log.1)" = cur ] && [ "$(cat $d/app.log.2)" = o1 ] && [ "$(cat $d/app.log.3)" = o2 ] && [ ! -e $d/app.log.4 ] && ! grep -rqx o3 $d && [ -f $d/app.log ] && [ ! -s $d/app.log ]'''),
           chk('일부 세대가 없어도 오류 없이 밀린다',
               ROT_PRE + r'''echo cur > app.log; echo o1 > app.log.1
cd /; bash /srv/lab/rotate.sh >/dev/null 2>&1 || exit 1
[ "$(cat $d/app.log.1)" = cur ] && [ "$(cat $d/app.log.2)" = o1 ] && [ ! -e $d/app.log.3 ] && [ -f $d/app.log ] && [ ! -s $d/app.log ]'''),
           chk('연속으로 두 번 돌려도 이어서 밀린다',
               ROT_PRE + r'''echo cur > app.log
cd /; bash /srv/lab/rotate.sh >/dev/null 2>&1 || exit 1
echo new > $d/app.log
bash /srv/lab/rotate.sh >/dev/null 2>&1 || exit 1
[ "$(cat $d/app.log.1)" = new ] && [ "$(cat $d/app.log.2)" = cur ] && [ ! -s $d/app.log ]''')])
# 2
FL_PRE = r"""[ -f /srv/lab/guard.sh ] || exit 1; : > /srv/lab/runs.log; """
b.nt('두 번째 실행은 바로 끝내는 가드 스크립트',
     '`/srv/lab/job.sh` 는 시작과 끝을 `/srv/lab/runs.log` 에 적고 3초 걸리는 작업입니다. cron 이 겹쳐 실행해도 한 번에 하나만 돌도록, `job.sh` 를 감싸는 `/srv/lab/guard.sh` 를 만드세요(`job.sh` 는 고치지 마세요).\n\n- 이미 실행 중이면 기다리지 말고 **종료 코드 9** 로 즉시 끝나기\n- 아무도 실행 중이 아니면 `job.sh` 를 실행하고 정상 종료(0)\n- **`flock`** 을 쓰기\n\n스크립트는 `bash /srv/lab/guard.sh` 로 실행됩니다.',
     'flock 에는 잠글 수 없으면 기다리지 않고 포기하게 하는 옵션과, 그때의 종료 코드를 정하는 옵션이 있습니다. 락은 파일이 아니라 열린 파일 기술자에 걸립니다.',
     "cat > /srv/lab/guard.sh <<'EOF'\n#!/bin/bash\nexec flock -n -E 9 /srv/lab/job.lock /srv/lab/job.sh\nEOF\nbash /srv/lab/guard.sh &\nsleep 1; bash /srv/lab/guard.sh; echo rc=$?\nwait\n\n# -n 은 기다리지 않고 실패, -E 는 그 경우의 종료 코드. 락은 프로세스가 끝나면 커널이 자동으로 풀어 주므로 죽은 실행이 lock 을 남겨도 막히지 않는다. exec 9>file; flock -n 9 || exit 9 형태도 같다",
     FLOCK, [chk('실행 중일 때 다시 실행하면 1초 안에 종료 코드 9 로 끝나고 작업은 한 번만 시작된다',
                 FL_PRE + r'''setsid bash /srv/lab/guard.sh </dev/null >/dev/null 2>&1 &
sleep 1
t0=$(date +%s%N); bash /srv/lab/guard.sh >/dev/null 2>&1; rc=$?; t1=$(date +%s%N)
n=0; while [ $n -lt 25 ] && ! grep -q '^end' /srv/lab/runs.log; do sleep 0.2; n=$((n+1)); done
sleep 0.4
[ $rc -eq 9 ] && [ $(( (t1-t0)/1000000 )) -lt 1500 ] && [ "$(grep -c '^start' /srv/lab/runs.log)" -eq 1 ]'''),
             chk('실행 중이던 쪽이 강제로 죽은 뒤에는 다시 실행되고 정상 종료한다',
                 FL_PRE + r'''setsid bash /srv/lab/guard.sh </dev/null >/dev/null 2>&1 &
p=$!
sleep 0.7
kill -9 -$p 2>/dev/null; kill -9 $p 2>/dev/null
sleep 0.3
bash /srv/lab/guard.sh >/dev/null 2>&1; rc=$?
[ $rc -eq 0 ] && [ "$(grep -c '^start' /srv/lab/runs.log)" -eq 2 ] && [ "$(grep -c '^end' /srv/lab/runs.log)" -eq 1 ]'''),
             chk('flock 을 사용했고 job.sh 는 그대로다',
                 r'''[ -f /srv/lab/guard.sh ] && grep -v '^[[:space:]]*#' /srv/lab/guard.sh | grep -q 'flock' && [ "$(grep -c . /srv/lab/job.sh)" -eq 4 ]''')])
# 3
HD_RUN = r"""[ -f /srv/lab/mkconf.sh ] || exit 1; rm -f /srv/lab/site.conf; """
HD_FLAT = r"""sed 's/^[ \t]*//' /srv/lab/site.conf > /tmp/site.flat; """
b.nt('변수는 펼치고 nginx 변수는 그대로 남기는 설정 생성',
     '환경 변수 `SITE_PORT`, `SITE_NAME` 값으로 `/srv/lab/site.conf` 를 만드는 스크립트 `/srv/lab/mkconf.sh` 를 쓰세요. 파일 내용은 아래와 같아야 합니다(들여쓰기는 자유).\n\n```\nserver {\n    listen <SITE_PORT 값>;\n    server_name <SITE_NAME 값>;\n    proxy_set_header X-Real-IP $remote_addr;\n    return 301 https://$host$request_uri;\n}\n```\n\n앞 두 줄은 **변수 값으로 펼쳐지고**, `$remote_addr`, `$host`, `$request_uri` 는 nginx 변수라 **글자 그대로** 남아야 합니다. 스크립트는 `SITE_PORT=8081 SITE_NAME=a.example.com bash /srv/lab/mkconf.sh` 처럼 실행됩니다.',
     'heredoc 에서 끝말(EOF)을 따옴표로 감싸는지 여부가 변수 펼침 여부를 정합니다. 따옴표 없이 쓴다면 펼치지 말아야 할 달러 기호는 어떻게 할지 생각하세요.',
     "cat > /srv/lab/mkconf.sh <<'EOS'\n#!/bin/bash\ncat > /srv/lab/site.conf <<EOF\nserver {\n    listen ${SITE_PORT};\n    server_name ${SITE_NAME};\n    proxy_set_header X-Real-IP \\$remote_addr;\n    return 301 https://\\$host\\$request_uri;\n}\nEOF\nEOS\nSITE_PORT=8081 SITE_NAME=a.example.com bash /srv/lab/mkconf.sh\ncat /srv/lab/site.conf\n\n# <<EOF 는 변수를 펼치므로 \\$ 로 막아야 하고, <<'EOF' 는 전부 글자 그대로라 변수도 안 펼쳐진다. 변수 줄과 리터럴 줄이 섞이면 따옴표 없는 EOF + \\$ 가 편하다",
     HEREDOC, [chk('SITE_PORT·SITE_NAME 값이 바뀌어도 그대로 반영된다(두 가지 값으로 시험)',
                   HD_RUN + r'''SITE_PORT=8081 SITE_NAME=a.example.com bash /srv/lab/mkconf.sh >/dev/null 2>&1 || exit 1
''' + HD_FLAT + r'''grep -Fxq 'listen 8081;' /tmp/site.flat && grep -Fxq 'server_name a.example.com;' /tmp/site.flat || exit 1
rm -f /srv/lab/site.conf; SITE_PORT=9443 SITE_NAME=b.example.org bash /srv/lab/mkconf.sh >/dev/null 2>&1 || exit 1
''' + HD_FLAT + r'''grep -Fxq 'listen 9443;' /tmp/site.flat && grep -Fxq 'server_name b.example.org;' /tmp/site.flat'''),
               chk('nginx 변수는 글자 그대로 남아 있다',
                   HD_RUN + r'''SITE_PORT=8081 SITE_NAME=a.example.com bash /srv/lab/mkconf.sh >/dev/null 2>&1 || exit 1
''' + HD_FLAT + r'''grep -Fxq 'proxy_set_header X-Real-IP $remote_addr;' /tmp/site.flat && grep -Fxq 'return 301 https://$host$request_uri;' /tmp/site.flat'''),
               chk('server { } 블록으로 감싸져 있다',
                   HD_RUN + r'''SITE_PORT=8081 SITE_NAME=a.example.com bash /srv/lab/mkconf.sh >/dev/null 2>&1 || exit 1
''' + HD_FLAT + r'''[ "$(head -n 1 /tmp/site.flat)" = 'server {' ] && [ "$(tail -n 1 /tmp/site.flat)" = '}' ] && [ "$(wc -l < /tmp/site.flat)" -eq 6 ]''')])
# 4
Q_PRE = r"""D=/srv/lab/data; rm -rf $D /srv/lab/pwned /srv/lab/cleanup.sh; mkdir -p $D; cd $D
touch 'x y.log' 'q"q.log' "o'k.log" '*.log' '$(touch /srv/lab/pwned).log' z.log 'keep me.log'
printf '%s\n' 'x y.log' 'q"q.log' "o'k.log" '*.log' '$(touch /srv/lab/pwned).log' > /srv/lab/names.txt
cd /; [ -f /srv/lab/gen.sh ] || exit 1; bash /srv/lab/gen.sh >/dev/null 2>&1 || exit 1
cd $D && bash /srv/lab/cleanup.sh >/dev/null 2>&1; """
b.nt('까다로운 이름의 파일을 지우는 스크립트를 안전하게 생성하기',
     '`/srv/lab/names.txt` 에는 지울 파일 이름이 **한 줄에 하나**씩 있고, 파일들은 `/srv/lab/data` 에 있습니다. 이름에는 공백, 따옴표, `*`, `$( )` 같은 문자가 들어 있을 수 있습니다. 이 목록으로 삭제 스크립트 `/srv/lab/cleanup.sh` 를 **만들어 주는** 스크립트 `/srv/lab/gen.sh` 를 쓰세요.\n\n- `cleanup.sh` 는 `/srv/lab/data` 에서 `bash /srv/lab/cleanup.sh` 로 실행되고, 목록의 파일만 정확히 지웁니다(목록에 없는 파일은 그대로).\n- 이름에 든 `*` 가 다른 파일로 펼쳐지거나 `$( )` 가 실행되면 안 됩니다.\n- `gen.sh` 는 `names.txt` 의 내용이 바뀌어도 동작해야 합니다.',
     '쉘이 다시 읽어도 같은 글자로 해석되도록 문자열에 백슬래시를 붙여 주는 방법이 printf 와 변수 확장 양쪽에 있습니다. 한 줄씩 읽을 때 앞뒤 공백과 백슬래시가 사라지지 않게 read 옵션도 챙기세요.',
     "cat > /srv/lab/gen.sh <<'EOF'\n#!/bin/bash\n: > /srv/lab/cleanup.sh\nwhile IFS= read -r name; do\n  printf 'rm -- %q\\n' \"$name\" >> /srv/lab/cleanup.sh\ndone < /srv/lab/names.txt\nEOF\nbash /srv/lab/gen.sh\ncat /srv/lab/cleanup.sh\n\n# printf %q 는 이름을 쉘이 그대로 읽는 형태로 인용한다(bash 의 ${name@Q} 도 가능). IFS= read -r 로 줄을 있는 그대로 읽는다. rm -- 는 -로 시작하는 이름 방어",
     QUOTE, [chk('목록의 파일만 정확히 지워지고 나머지는 남는다(공백·따옴표·* 이름 포함)',
                 Q_PRE + r'''[ ! -e 'x y.log' ] && [ ! -e 'q"q.log' ] && [ ! -e "o'k.log" ] && [ ! -e '$(touch /srv/lab/pwned).log' ] && [ "$(ls -A | sort | tr '\n' ,)" = 'keep me.log,z.log,' ]'''),
             chk('이름 속 $( ) 가 실행되지 않았다',
                 Q_PRE + r'''[ ! -e /srv/lab/pwned ] && [ -f /srv/lab/cleanup.sh ] && [ "$(ls -A | wc -l)" -eq 2 ]'''),
             chk('names.txt 가 바뀌면 결과도 따라 바뀐다',
                 r'''D=/srv/lab/data; rm -rf $D /srv/lab/cleanup.sh; mkdir -p $D; cd $D
touch 'a b.cfg' 'c.cfg' 'keep.cfg' 'back\slash.cfg'
printf '%s\n' 'a b.cfg' 'back\slash.cfg' > /srv/lab/names.txt
cd /; [ -f /srv/lab/gen.sh ] || exit 1; bash /srv/lab/gen.sh >/dev/null 2>&1 || exit 1
cd $D && bash /srv/lab/cleanup.sh >/dev/null 2>&1
[ ! -e 'a b.cfg' ] && [ ! -e 'back\slash.cfg' ] && [ -e c.cfg ] && [ -e keep.cfg ]''')])
# 5
b.nt('필수 인자와 전부 치환',
     '컨테이너 이미지 이름을 파일 이름에 쓸 수 있게 바꾸는 스크립트 `/srv/lab/slug.sh` 를 만드세요.\n\n- 첫 번째 인자에서 **모든** `/` 와 `:` 를 `-` 로 바꿔 한 줄로 출력합니다. 예: `registry.example.com/team/app:1.2` → `registry.example.com-team-app-1.2`\n- 인자가 없거나 빈 문자열이면 **표준 출력에는 아무것도 쓰지 말고**, 표준 오류에 오류 메시지를 내고 0 이 아닌 코드로 종료합니다.\n\n스크립트는 `bash /srv/lab/slug.sh IMAGE` 로 실행됩니다.',
     '변수 확장 중에는 "값이 없으면 오류를 내고 멈추는" 형태가 있고, 패턴을 전부 바꾸는 형태도 있습니다. 첫 번째만 바꾸는 것과 전부 바꾸는 것의 차이를 확인하세요.',
     "cat > /srv/lab/slug.sh <<'EOF'\n#!/bin/bash\nimg=${1:?사용법: slug.sh IMAGE}\nimg=${img//\\//-}\nimg=${img//:/-}\necho \"$img\"\nEOF\nbash /srv/lab/slug.sh registry.example.com/team/app:1.2\nbash /srv/lab/slug.sh; echo rc=$?\n\n# ${1:?msg} 는 1번 인자가 비었거나 없으면 msg 를 표준 오류로 내고 종료. ${v//패턴/바꿀것} 은 전부, ${v/패턴/바꿀것} 은 첫 번째만 바꾼다. / 는 \\/ 로 쓴다. tr '/:' '--' 같은 방법도 결과는 같다",
     SLUG, [chk('모든 / 와 : 가 - 로 바뀐다',
                r'''[ -f /srv/lab/slug.sh ] && [ "$(bash /srv/lab/slug.sh registry.example.com/team/app:1.2 2>/dev/null)" = registry.example.com-team-app-1.2 ] && [ "$(bash /srv/lab/slug.sh a/b/c:d:e 2>/dev/null)" = a-b-c-d-e ] && [ "$(bash /srv/lab/slug.sh nginx 2>/dev/null)" = nginx ]'''),
            chk('인자가 없으면 오류 메시지는 표준 오류로, 종료 코드는 0 이 아니다',
                r'''[ -f /srv/lab/slug.sh ] && bash /srv/lab/slug.sh </dev/null >/srv/lab/o1 2>/srv/lab/e1; r1=$?; [ $r1 -ne 0 ] && [ ! -s /srv/lab/o1 ] && [ -s /srv/lab/e1 ]'''),
            chk('빈 문자열 인자도 같게 처리한다',
                r'''[ -f /srv/lab/slug.sh ] && bash /srv/lab/slug.sh '' </dev/null >/srv/lab/o2 2>/srv/lab/e2; r2=$?; [ $r2 -ne 0 ] && [ ! -s /srv/lab/o2 ] && [ -s /srv/lab/e2 ]''')])
# 6
PP = r"""w() { printf '#!/bin/sh\n%s\nexit %s\n' "$2" "$3" > /srv/lab/s$1.sh; chmod +x /srv/lab/s$1.sh; }
run() { w 1 'echo hi' $1; w 2 cat $2; w 3 'cat >/dev/null' $3; rm -f /srv/lab/codes.txt; bash /srv/lab/watch.sh >/dev/null 2>&1; echo $? > /srv/lab/rc.out; }
[ -f /srv/lab/watch.sh ] || exit 1; """
b.nt('파이프 단계마다의 종료 코드 기록하기',
     '`/srv/lab/s1.sh | /srv/lab/s2.sh | /srv/lab/s3.sh` 라는 세 단계 파이프라인이 있습니다. 쉘은 보통 **마지막 단계**의 종료 코드만 알려 줘서 가운데가 실패해도 모르고 지나갑니다. 이 파이프라인을 실행한 뒤 **세 단계의 종료 코드를 공백으로 구분해 한 줄**로 `/srv/lab/codes.txt` 에 적는 스크립트 `/srv/lab/watch.sh` 를 만드세요(예: `0 3 0`).\n\n- 하나라도 0 이 아니면 `watch.sh` 자신도 **0 이 아닌 코드**로 끝나고, 모두 0 이면 0 으로 끝나야 합니다.\n- 각 단계 스크립트가 어떤 코드를 낼지는 시험 때마다 달라집니다.\n\n스크립트는 `bash /srv/lab/watch.sh` 로 실행됩니다.',
     'bash 에는 방금 실행한 파이프라인의 각 단계 종료 코드를 담는 배열 변수가 있습니다. 다음 명령을 실행하면 덮어써지니 곧바로 다른 변수에 옮겨 두세요.',
     "cat > /srv/lab/watch.sh <<'EOF'\n#!/bin/bash\n/srv/lab/s1.sh | /srv/lab/s2.sh | /srv/lab/s3.sh\ncodes=(\"${PIPESTATUS[@]}\")\necho \"${codes[*]}\" > /srv/lab/codes.txt\nfor c in \"${codes[@]}\"; do [ \"$c\" -ne 0 ] && exit 1; done\nexit 0\nEOF\nbash /srv/lab/watch.sh; echo rc=$?; cat /srv/lab/codes.txt\n\n# PIPESTATUS 는 직전 파이프라인의 단계별 코드 배열이다. 다음 명령(심지어 echo)이 실행되면 값이 바뀌므로 바로 복사한다. set -o pipefail 은 \"하나라도 실패면 실패\"라는 한 값만 주고 어느 단계인지는 알려 주지 않는다",
     PIPE, [chk('단계별 종료 코드가 순서대로 기록된다(두 가지 조합으로 시험)',
                PP + r'''run 0 3 0; [ "$(echo $(cat /srv/lab/codes.txt))" = '0 3 0' ] || exit 1
run 2 0 5; [ "$(echo $(cat /srv/lab/codes.txt))" = '2 0 5' ]'''),
            chk('모두 성공이면 0 으로 끝난다',
                PP + r'''run 0 0 0; [ "$(echo $(cat /srv/lab/codes.txt))" = '0 0 0' ] && [ "$(cat /srv/lab/rc.out)" = 0 ]'''),
            chk('세 스크립트를 하나의 파이프라인으로 이어 실행했다',
                r'''[ -f /srv/lab/watch.sh ] && grep -v '^[[:space:]]*#' /srv/lab/watch.sh | grep -Eq 'PIPESTATUS|s1\.sh[^|]*\|[^|]*s2\.sh[^|]*\|[^|]*s3\.sh' '''),
            chk('가운데 단계만 실패해도 0 이 아닌 코드로 끝난다',
                PP + r'''run 0 3 0; [ "$(cat /srv/lab/rc.out)" != 0 ] && [ "$(echo $(cat /srv/lab/codes.txt))" = '0 3 0' ]''')])
# 7
def ET(k):
    return r"""[ -f /srv/lab/etl.sh ] || exit 1
rm -rf /srv/lab/err.log /srv/lab/nodir /srv/lab/etl_t.sh /srv/lab/etl.out
{ i=0; while [ $i -lt %d ]; do echo '# pad'; i=$((i+1)); done; cat /srv/lab/etl.sh; } > /srv/lab/etl_t.sh
n=$(grep -n '^cp .*nodir/out.csv' /srv/lab/etl_t.sh | head -n 1 | cut -d: -f1); [ -n "$n" ] || exit 1
bash /srv/lab/etl_t.sh > /srv/lab/etl.out 2>&1; rc=$?; """ % k

b.nt('실패한 줄 번호를 남기는 ERR trap',
     '`/srv/lab/etl.sh` 는 extract → transform → load 순으로 도는 스크립트이고, 마지막 load 단계(`nodir` 폴더가 없어서)에서 실패합니다. 이 스크립트를 고쳐, **어떤 명령이든 실패하면** 실패한 줄 번호를 `/srv/lab/err.log` 에 `FAILED at line 번호` 형태로 한 줄 남기고 **0 이 아닌 코드로 즉시 끝나게** 하세요.\n\n- 실패하는 `cp` 줄과 `nodir` 는 고치지 마세요(실패 자체는 그대로 둡니다).\n- 줄 번호는 하드코딩하지 말고 실제 실패한 줄이어야 합니다. 채점은 파일 앞에 줄을 몇 개 끼워 넣고 돌려 번호가 따라 움직이는지 봅니다.\n- 마지막의 `done` 은 출력되면 안 됩니다.\n\n스크립트는 `bash /srv/lab/etl.sh` 로 실행됩니다.',
     '명령이 실패할 때 실행할 코드를 걸어 두는 trap 신호가 따로 있습니다. 현재 줄 번호를 담는 변수는 trap 안에서 평가돼야 실패한 줄을 가리킵니다(따옴표 종류를 주의).',
     "cat > /srv/lab/etl.sh <<'EOF'\n#!/bin/bash\nset -e\ntrap 'echo \"FAILED at line $LINENO\" >> /srv/lab/err.log; exit 1' ERR\necho \"extract\"\ncp /srv/lab/src.csv /srv/lab/work.csv\necho \"transform\"\nsort /srv/lab/work.csv -o /srv/lab/work.csv\necho \"load\"\ncp /srv/lab/work.csv /srv/lab/nodir/out.csv\necho \"done\"\nEOF\nbash /srv/lab/etl.sh; echo rc=$?; cat /srv/lab/err.log\n\n# trap '...' ERR 의 핸들러 문자열은 작은따옴표로 감싸야 $LINENO 가 정의할 때가 아니라 실패할 때 평가된다. 함수 안 실패까지 잡으려면 set -E(errtrace)도 필요. exit 1 이 없으면 set -e 가 없을 때 계속 진행한다",
     ETL, [chk('실패한 줄의 번호가 err.log 에 남는다(줄이 밀려도 따라간다)',
               ET(2) + r'''grep -Eq "line $n([^0-9]|$)" /srv/lab/err.log || exit 1
''' + ET(5) + r'''grep -Eq "line $n([^0-9]|$)" /srv/lab/err.log'''),
           chk('실패하면 0 이 아닌 코드로 끝나고 load 까지는 갔다가 done 은 나오지 않는다',
               ET(3) + r'''[ $rc -ne 0 ] && grep -qx extract /srv/lab/etl.out && grep -qx load /srv/lab/etl.out && ! grep -qx done /srv/lab/etl.out'''),
           chk('실패하는 cp 줄은 그대로다',
               r'''[ "$(grep -c '^cp /srv/lab/work.csv /srv/lab/nodir/out.csv$' /srv/lab/etl.sh)" -eq 1 ] && [ ! -d /srv/lab/nodir ]''')])
# 8
PS = r"""[ -f /srv/lab/onlyb.sh ] || exit 1
cat > /srv/lab/list_a.sh <<'EOF'
#!/bin/sh
printf 'zeta\nalpha\nmike\nalpha\n'
EOF
cat > /srv/lab/list_b.sh <<'EOF'
#!/bin/sh
printf 'mike\nomega\nbravo\nomega\nalpha\n'
EOF
chmod +x /srv/lab/list_a.sh /srv/lab/list_b.sh; : > /srv/lab/o.out; """
b.nt('두 명령의 출력을 임시 파일 없이 비교하기',
     '`/srv/lab/list_a.sh` 와 `/srv/lab/list_b.sh` 는 각각 설치된 패키지 이름을 (정렬 안 된 채, 중복도 있을 수 있게) 출력합니다. **B 에만 있는** 이름을 **중복 없이 정렬해서** 한 줄씩 출력하는 스크립트 `/srv/lab/onlyb.sh` 를 만드세요.\n\n- 두 목록을 **임시 파일에 저장하지 마세요**. 두 명령의 출력을 **bash 문법으로 바로** 비교 도구에 넘겨야 합니다(채점이 `/tmp`, `/var/tmp`, `/srv/lab` 의 파일 수 변화와 스크립트의 bash 전용 문법 사용을 봅니다).\n- 목록 내용은 시험 때마다 바뀝니다.\n\n스크립트는 `bash /srv/lab/onlyb.sh` 로 실행됩니다.',
     '명령의 출력을 파일 이름처럼 다른 명령에 넘겨 주는 bash 문법이 있습니다. 두 입력을 받아 한쪽에만 있는 줄을 가려내는 도구는 입력이 정렬돼 있어야 합니다.',
     "cat > /srv/lab/onlyb.sh <<'EOF'\n#!/bin/bash\ncomm -13 <(/srv/lab/list_a.sh | sort -u) <(/srv/lab/list_b.sh | sort -u)\nEOF\nbash /srv/lab/onlyb.sh\n\n# <(명령) 은 그 출력을 읽을 수 있는 /dev/fd/N 경로로 바꿔 준다. 파이프는 입력이 하나뿐이라 두 개를 동시에 넘기려면 프로세스 치환이 필요하다. comm -13 은 1열(A만)·3열(공통)을 숨겨 B에만 있는 줄만 남긴다",
     LISTS, [chk('B 에만 있는 이름이 중복 없이 정렬되어 나온다(목록을 바꿔 두 번 시험)',
                 PS + r'''bash /srv/lab/onlyb.sh > /srv/lab/o.out 2>/dev/null || exit 1
[ "$(cat /srv/lab/o.out)" = "$(printf 'bravo\nomega')" ] || exit 1
printf '#!/bin/sh\nprintf "c2\\nb2\\na2\\n"\n' > /srv/lab/list_a.sh
printf '#!/bin/sh\nprintf "d2\\nc2\\na2\\ne2\\n"\n' > /srv/lab/list_b.sh
bash /srv/lab/onlyb.sh > /srv/lab/o.out 2>/dev/null; [ "$(cat /srv/lab/o.out)" = "$(printf 'd2\ne2')" ]'''),
             chk('임시 파일을 만들지 않고 두 명령의 출력을 바로 비교했다',
                 PS + r'''c0=$(find /tmp /var/tmp /srv/lab -type f | wc -l)
bash /srv/lab/onlyb.sh > /srv/lab/o.out 2>/dev/null
c1=$(find /tmp /var/tmp /srv/lab -type f | wc -l)
[ "$c0" -eq "$c1" ] && grep -v '^[[:space:]]*#' /srv/lab/onlyb.sh | grep -q '<('
''')])
# 9
b.choice('입력을 파이프로 넘기면 read -p 프롬프트는?', '배포 스크립트에 `read -t 5 -p "계속할까요? [y/N] " ans` 가 있습니다. 자동 테스트에서 `echo y | ./deploy.sh` 로 실행하면 어떻게 동작할까요?', '프롬프트는 사람이 보라고 터미널에 찍는 것입니다. 입력이 어디서 오는지에 따라 달라질 수 있습니다.',
         ['입력 y 는 읽히지만 프롬프트 글자는 화면에 출력되지 않는다', '프롬프트가 출력되고 5초를 기다린 뒤에야 y 가 읽힌다', '파이프로는 입력을 받을 수 없어 read 가 곧바로 실패한다', '프롬프트가 출력되지만 파이프로 들어온 y 는 무시되고 빈 값이 된다'], 0,
         'read -p 의 프롬프트는 입력이 터미널일 때만 출력됩니다. 파이프나 파일로 입력이 들어오면 입력은 정상적으로 읽히고 프롬프트만 나오지 않아서, 자동 실행 로그에 질문이 안 보입니다. -t 는 입력이 없을 때 기다리는 한도이며, 파이프로 y 가 이미 있으면 기다리지 않고 읽습니다(시간 초과 시에는 128 보다 큰 종료 코드로 돌아옵니다).')
# 10
b.fill('이미 있는 파일을 일부러 덮어쓰기', '`set -o noclobber` 를 켜 두면 리다이렉션이 기존 파일을 덮어쓰지 못합니다. 이 상태에서 **한 번만 일부러** 기존 파일을 덮어쓰려고 합니다. 빈칸을 채우세요.', 'noclobber 를 끄지 않고도 이번 한 번만 허용하는 연산자가 있습니다. 보통 `>` 에 문자가 하나 붙은 모양입니다.',
       "set -o noclobber\necho one > a.txt\necho two {0} a.txt", ['>|', '>>', '2>', '&>', '>&'], [0],
       '>| 는 noclobber 가 켜져 있어도 강제로 덮어쓰는 연산자입니다. >> 는 덮어쓰지 않고 이어 쓰며, 2> 는 표준 오류, &> 는 표준 출력과 오류를 함께 보내는 것이라 noclobber 를 우회하지 못합니다. >& 는 출력을 다른 기술자로 복제하는 문법입니다.')
# 11
b.order('중복 실행을 막는 작업 스크립트의 구조', '"작업 이름" 인자를 받아 임시 파일을 쓰며 일하는 cron 스크립트를 짭니다. **잘못된 입력은 락을 잡기 전에 먼저** 걸러 내고, **임시 파일은 락을 잡은 뒤에만** 만들며, 작업과 결과 기록은 **가장 마지막**에 둡니다. 이 구조대로 위에서 아래로 놓으세요.', '실패해도 부작용이 없는 일부터, 정리가 필요한 일은 뒤로 미룬다고 생각해 보세요.',
        ['임시 파일을 만들고 스크립트가 끝날 때 지워지도록 trap 을 등록한다', '작업 이름 인자가 있는지 확인하고, 없으면 사용법을 출력하고 종료한다', '실제 작업을 실행하고 결과를 로그에 한 줄 남긴다', 'flock -n 으로 락을 잡고, 못 잡으면 바로 종료한다'], [1, 3, 0, 2],
        '인자 검사는 부작용이 없으니 가장 먼저 하고, 락은 임시 파일을 만들기 전에 잡아야 두 번째 실행이 남의 임시 파일을 건드리거나 정리 trap 을 헛되이 등록하지 않습니다. 임시 파일과 trap 은 락을 잡은 뒤에 두고, 작업과 결과 기록이 마지막입니다.')

if __name__ == '__main__':
    preview(b)
