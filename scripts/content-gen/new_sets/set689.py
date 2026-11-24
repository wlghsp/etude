import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 689: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습 5탄. 641(링크·신호·날짜·중괄호·wait)·651(시간 구간·curl·따옴표 버그·trap·ssh -G)·662(문맥·시간대별 집계·gz 로그·ex·epoch·glob·&&||)·679(SSH 키·포트·hosts·case·CSV 루프)와 다른 각도.
# 비교한 기존 세트: 리눅스 터미널 목록 + 641~688 파일의 b.nt 제목 전부. 겹침을 피한 지점:
#  - 1 폴더별 파일 수 집계: 516(df -i 로 inode 부족 판별)·641(inode 번호)·658(sparse)은 "읽기·판별". 여기는 inode 를 먹은 원인 폴더를 find|uniq -c 로 짚는 일(하위 합계가 아니라 바로 아래 파일 수 기준).
#  - 2 cd 실패: 651(빈 인자 [ ])·649(set -x)·677(ERR trap)은 다른 버그. 여기는 cd 가 실패했는데 다음 rm 이 현재 폴더에서 돌아가는 사고를 || exit 로 막는다.
#  - 3 [ $n > 5 ]: 651 은 [ $1 = ... ] 빈 인자 버그. 여기는 > 가 리다이렉션이라 "5" 파일이 생기고 늘 참이 되는 버그(숫자 -gt, 자릿수 10 vs 5).
#  - 4 멱등 설정 줄: 652(sed 로 세 군데)·642(구간 수정)는 이미 있는 줄을 바꾸기. 여기는 있으면 바꾸고 없으면 덧붙이되 여러 번 돌려도 한 줄·주석·접두 키·슬래시 값에 안 속는 스크립트.
#  - 5 대화형 스크립트 자동화: 649(base64)·660(read 로 배열)·679(터미널 기록)에 read 프롬프트에 입력을 넣는 일은 없다.
#  - 6 큐 루프: 679 는 CSV 두 번째 줄에서 멈추는 버그, 660 은 mapfile. 여기는 주석·빈 줄·공백 줄은 continue, STOP 은 break.
#  - 7 "$@": 658 은 xargs, 676 은 긴 옵션 해석, 651 은 [ ] 따옴표. 여기는 래퍼가 공백·빈 문자열·* 인자를 그대로 넘기는 일.
#  - 8 여러 줄 기록: 662 는 grep -A 앞뒤 문맥·시간대 집계, 651 은 시각 구간. 여기는 스택 트레이스가 붙은 ERROR 기록을 통째로 뽑는 awk 상태 변수(고정 줄 수 -A 로는 안 됨).
# 샌드박스 한계: journalctl·dmesg·시스템 로그가 없어 로그는 /srv/lab 의 샘플 파일로 연습한다. 학습자는 root (etude-linux, Ubuntu 22.04).

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/work /tmp/*.txt /tmp/*.sh /tmp/.o*; mkdir -p /srv/lab"

SPOOL = CLEAN + """
for p in var/log/app:30 var/cache/img:40 var/lib/db/shard:50 var/spool/mail/queue:900 var/spool/mail/done:300 var/spool/tmp:20; do
  d=/srv/lab/${p%%:*}; n=${p##*:}; mkdir -p $d; seq 1 $n | sed "s#^#$d/f#" | xargs touch
done"""

PURGE = CLEAN + """
cat > /srv/lab/purge.sh <<'EOF'
#!/bin/bash
cd /srv/lab/cache
rm -f ./*.tmp
echo purged
EOF"""

GATE = CLEAN + """
cat > /srv/lab/gate.sh <<'EOF'
#!/bin/bash
# 사용: gate.sh 대기_작업_수   (5개를 넘으면 BUSY, 아니면 OK)
if [ $1 > 5 ]; then
  echo BUSY
else
  echo OK
fi
EOF"""

CONFBASE = """# app settings
# workers=99 (예전 값)
# mode=fast
workers=2
log_level=info
data_dir=/var/old
"""
CONF = CLEAN + "\nprintf '%s' '" + CONFBASE + "' > /srv/lab/app.conf"

INSTALL = CLEAN + """
head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \\n' > /srv/lab/.token
cat > /srv/lab/install.sh <<'EOF'
#!/bin/bash
read -r -p "서비스 이름: " name
read -r -p "포트 [8080]: " port
port=${port:-8080}
read -r -p "부팅 때 자동 시작할까요? (y/n): " auto
read -r -p "설치를 계속하려면 yes 를 입력: " ok
[ "$ok" = yes ] || { echo "취소됨"; exit 1; }
printf 'name=%s\\nport=%s\\nautostart=%s\\nstamp=%s\\n' "$name" "$port" "$auto" "$(cat /srv/lab/.token)" > /srv/lab/installed.conf
echo "설치 완료"
EOF
md5sum /srv/lab/install.sh > /srv/lab/.sum"""

QUEUE = CLEAN + """
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/bash
echo "$1" >> /srv/lab/deployed.log
EOF
chmod +x /srv/lab/deploy.sh
cat > /srv/lab/queue.txt <<'EOF'
# 오늘 배포 대기열
web-01

db-01
  
# api-01 (점검 중이라 제외)
api-02
STOP
web-09
EOF"""

WRAP = CLEAN + """
cat > /srv/lab/count_args <<'EOF'
#!/bin/bash
printf 'args=%s\\n' "$#"
for a in "$@"; do printf '[%s]\\n' "$a"; done
EOF
chmod +x /srv/lab/count_args
mkdir -p /srv/lab/glob && : > /srv/lab/glob/a.txt && : > /srv/lab/glob/b.txt"""

APPLOG = CLEAN + """
cat > /srv/lab/app.log <<'EOF'
2026-11-24 10:00:01 INFO  service start
2026-11-24 10:00:05 ERROR payment failed: timeout
    at com.example.Pay.charge(Pay.java:42)
    at com.example.Api.handle(Api.java:10)
    at com.example.Main.run(Main.java:5)
2026-11-24 10:00:07 INFO  retry ok
    note: previous ERROR cleared
2026-11-24 10:01:10 ERROR db: connection reset
    at com.example.Db.query(Db.java:88)
2026-11-24 10:02:00 WARN  too many ERROR lines in the last hour
2026-11-24 10:02:30 INFO  heartbeat
2026-11-24 10:03:00 ERROR cache miss storm
2026-11-24 10:03:09 INFO  recovered
EOF"""

b = SetBuilder(689, '로그·쉘·텍스트 손연습 5: 파일 폭주 폴더 찾기, cd 실패 사고 막기, 숫자 비교 버그, 멱등 설정 줄, 대화형 설치 자동화, 큐 루프, "$@" 래퍼, 여러 줄 오류 기록',
               '앞 단원에서 한 줄씩 읽어 본 명령을 이번에는 사고가 나기 쉬운 지점 중심으로 해 봅니다. inode 를 먹은 폴더를 집계로 짚고, cd 가 실패해도 rm 이 엉뚱한 곳에서 도는 스크립트를 고치고, [ ] 안의 > 가 파일을 만드는 버그를 잡습니다. 여러 번 돌려도 한 줄만 남는 설정 변경 스크립트, 질문하는 설치 스크립트에 입력을 미리 넣어 자동 실행, 주석을 건너뛰고 STOP 에서 멈추는 큐 루프, 공백 인자를 그대로 넘기는 래퍼, 스택 트레이스가 붙은 ERROR 기록을 통째로 뽑는 awk 까지 다룹니다.',
               'linux', '리눅스', 52, 28, '🧰',
               [{"title": "Bash: Conditional Constructs", "url": "https://www.gnu.org/software/bash/manual/html_node/Conditional-Constructs.html"},
                {"title": "Bash: Special Parameters", "url": "https://www.gnu.org/software/bash/manual/html_node/Special-Parameters.html"},
                {"title": "GNU Awk: Patterns and Actions", "url": "https://www.gnu.org/software/gawk/manual/html_node/Patterns-and-Actions.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}], 689)

# 1
b.nt('파일을 가장 많이 품은 폴더 찾기',
     '`/srv/lab/var` 아래 어딘가에 작은 파일이 쌓여 inode 를 먹고 있다는 알림이 왔습니다. **그 폴더 바로 아래에** 파일이 가장 많은 폴더의 경로를 `/tmp/hotdir.txt` 에 한 줄로 저장하세요. (하위 폴더 안의 파일은 세지 않습니다. 하위를 모두 합친 수로 보면 윗 폴더가 이기니 주의)',
     '`find` 로 파일 목록을 뽑은 뒤 각 파일이 든 폴더 이름만 남기면, 같은 줄이 몇 번 나오는지 세어 순위를 매길 수 있습니다.',
     "find /srv/lab/var -type f | sed 's#/[^/]*$##' | sort | uniq -c | sort -rn | head -3\nfind /srv/lab/var -type f | sed 's#/[^/]*$##' | sort | uniq -c | sort -rn | head -1 | awk '{print $2}' > /tmp/hotdir.txt\ncat /tmp/hotdir.txt\n\n# 파일 경로에서 마지막 /이름 을 잘라 폴더만 남기고 uniq -c 로 센다. 하위 합계로 세면 var/spool 같은 윗 폴더가 이긴다",
     SPOOL, [chk('경로를 저장했다', '[ -s /tmp/hotdir.txt ]'),
             chk('바로 아래 파일이 가장 많은 폴더다', 'find /srv/lab/var -type f > /tmp/.o1; sed "s#/[^/]*\\$##" /tmp/.o1 | sort | uniq -c | sort -rn | head -1 | awk \'{print $2}\' > /tmp/.o2; [ "$(sed "s#/*\\$##" /tmp/hotdir.txt | head -1)" = "$(cat /tmp/.o2)" ] && [ "$(grep -c . /tmp/hotdir.txt)" -eq 1 ]')])
# 2
b.nt('cd 가 실패해도 이어서 도는 정리 스크립트',
     '`/srv/lab/purge.sh` 는 `/srv/lab/cache` 로 들어가 `*.tmp` 파일을 지우는 스크립트입니다. 그런데 폴더 이름이 바뀌어 `cd` 가 실패해도 다음 줄이 **현재 폴더에서** `rm` 을 실행해 버립니다. 직접 `/srv/lab/other` 같은 폴더에서 돌려 보면 알 수 있습니다.\n\n스크립트를 고치세요. `cd` 가 실패하면 **아무것도 지우지 않고** `purged` 도 출력하지 않은 채 0 이 아닌 종료 코드로 끝나야 하고, 폴더가 있을 때는 지금처럼 `*.tmp` 만 지워야 합니다.',
     '`cd` 의 성공·실패 결과를 다음 줄이 이어받게 할 수 있는지 `man bash` 에서 찾아보세요.',
     "cat > /srv/lab/purge.sh <<'EOF'\n#!/bin/bash\ncd /srv/lab/cache || exit 1\nrm -f ./*.tmp\necho purged\nEOF\nmkdir -p /srv/lab/other && touch /srv/lab/other/keep.tmp\n(cd /srv/lab/other && bash /srv/lab/purge.sh; echo $?; ls)\n\n# cd 실패 뒤에도 쉘은 다음 줄을 실행한다. || exit 1 (또는 set -e) 로 멈춘다. rm -f *.tmp 가 엉뚱한 폴더에서 돌면 거기 파일이 지워진다",
     PURGE, [chk('스크립트가 남아 있다', '[ -s /srv/lab/purge.sh ]'),
             chk('폴더가 없으면 아무것도 지우지 않고 실패로 끝난다', 'rm -rf /srv/lab/cache /srv/lab/other; mkdir -p /srv/lab/other; : > /srv/lab/other/canary.tmp; cd /srv/lab/other; bash /srv/lab/purge.sh > /tmp/.o3 2>&1 < /dev/null; r=$?; cd /; [ -e /srv/lab/other/canary.tmp ] && [ $r -ne 0 ] && ! grep -q purged /tmp/.o3'),
             chk('폴더가 있으면 *.tmp 만 지운다', 'rm -rf /srv/lab/cache; mkdir -p /srv/lab/cache; : > /srv/lab/cache/x.tmp; : > /srv/lab/cache/keep.txt; cd /srv/lab/other; bash /srv/lab/purge.sh > /tmp/.o4 2>&1 < /dev/null; r=$?; cd /; [ $r -eq 0 ] && [ ! -e /srv/lab/cache/x.tmp ] && [ -e /srv/lab/cache/keep.txt ]; s=$?; rm -rf /srv/lab/cache; exit $s')])
# 3
b.nt('숫자 비교가 늘 참이 되는 스크립트',
     '`/srv/lab/gate.sh 숫자` 는 대기 작업이 5개를 **넘으면** `BUSY`, 아니면 `OK` 를 출력해야 합니다. 그런데 `3` 을 줘도 `BUSY` 가 나오고, 실행한 폴더에 이상한 파일도 생깁니다. (실행해 보고 `ls` 로 확인해 보세요)\n\n스크립트를 고치세요. `5` 는 `OK`, `6` 과 `10`·`100` 은 `BUSY` 여야 합니다.',
     '`[ ]` 안에서 `>` 는 쉘이 다르게 해석합니다. 어떻게 해석되기에 파일이 생기는지 생각해 보고, 숫자를 비교하는 전용 연산자를 쓰세요.',
     "cd /srv/lab && bash gate.sh 3; ls\nsed -i 's/\\[ \\$1 > 5 \\]/[ \"$1\" -gt 5 ]/' /srv/lab/gate.sh\nrm -f /srv/lab/5\nfor n in 3 5 6 10; do bash /srv/lab/gate.sh $n; done\n\n# [ $1 > 5 ] 의 > 5 는 비교가 아니라 \"5 라는 파일로 출력 리다이렉션\" 이다. [ $1 ] 만 남아 값이 있으면 늘 참이고 5 라는 빈 파일이 생긴다. 숫자는 -gt, [[ ]] 안의 문자열 > 는 사전순이라 10 > 5 가 거짓",
     GATE, [chk('스크립트가 남아 있다', '[ -s /srv/lab/gate.sh ]'),
            chk('경계값 3·5·6·10·100 이 맞다', 'rm -rf /srv/lab/run; mkdir /srv/lab/run; cd /srv/lab/run; r=""; for n in 3 5 6 10 100; do r="$r $(bash /srv/lab/gate.sh $n 2>/dev/null < /dev/null)"; done; cd /; [ "$r" = " OK OK BUSY BUSY BUSY" ]'),
            chk('실행해도 이상한 파일이 생기지 않는다', 'rm -rf /srv/lab/run; mkdir /srv/lab/run; cd /srv/lab/run; bash /srv/lab/gate.sh 7 > /dev/null 2>&1 < /dev/null; n=$(ls -A /srv/lab/run | wc -l); cd /; [ "$n" -eq 0 ]')])
# 4
b.nt('여러 번 돌려도 한 줄만 남는 설정 변경',
     '`/srv/lab/app.conf` 에서 `이름=값` 줄을 바꾸는 스크립트 `/tmp/setconf.sh` 를 만드세요. 사용법은 `bash /tmp/setconf.sh 이름 값` 입니다.\n\n- 그 이름의 줄이 **있으면 그 자리에서 값만 바꾸고**, 없으면 **파일 끝에 덧붙입니다.**\n- 같은 명령을 몇 번 돌려도 그 이름의 줄은 **하나뿐**입니다.\n- `#` 으로 시작하는 주석 줄과 다른 이름의 줄(이름이 `log` 일 때 `log_level` 같은)은 건드리지 않습니다.\n- 값에 `/` 가 들어 있어도(예: `/var/lib/app`) 동작해야 합니다.\n\n채점은 파일을 처음 상태로 되돌린 뒤 여러 번 호출해 결과 전체를 비교합니다.',
     '있는지 먼저 검사해서 갈라지는 방법과, 한 번의 편집으로 처리하는 방법이 있습니다. 이름이 줄 앞에서 정확히 `이름=` 으로 시작하는지 보세요. `sed` 의 치환 구분자는 `/` 가 아니어도 됩니다.',
     "cat > /tmp/setconf.sh <<'EOF'\n#!/bin/bash\nf=/srv/lab/app.conf\nif grep -q \"^$1=\" \"$f\"; then\n  sed -i \"s|^$1=.*|$1=$2|\" \"$f\"\nelse\n  echo \"$1=$2\" >> \"$f\"\nfi\nEOF\nbash /tmp/setconf.sh workers 8; bash /tmp/setconf.sh timeout 30; bash /tmp/setconf.sh timeout 30\ncat /srv/lab/app.conf\n\n# ^이름= 으로 줄 앞에서 정확히 맞추면 주석(# workers=99)과 log_level 을 건드리지 않는다. 값에 / 가 있으니 sed 구분자는 |. 있으면 바꾸고 없으면 덧붙이니 몇 번을 돌려도 한 줄이다",
     CONF, [chk('스크립트가 있다', '[ -s /tmp/setconf.sh ]'),
            chk('여러 번 호출한 결과가 기대와 같다',
                'printf "%s" "' + CONFBASE.replace('"', '\\"') + '" > /srv/lab/app.conf; for kv in "workers 8" "timeout 30" "timeout 30" "log debug" "log_level warn" "data_dir /var/lib/app" "mode slow"; do bash /tmp/setconf.sh $kv > /dev/null 2>&1 < /dev/null; done; '
                'printf "# app settings\\n# workers=99 (예전 값)\\n# mode=fast\\nworkers=8\\nlog_level=warn\\ndata_dir=/var/lib/app\\ntimeout=30\\nlog=debug\\nmode=slow\\n" > /tmp/.o5; cmp -s /tmp/.o5 /srv/lab/app.conf; s=$?; printf "%s" "' + CONFBASE.replace('"', '\\"') + '" > /srv/lab/app.conf; exit $s')])
# 5
b.nt('질문하는 설치 스크립트를 손 안 대고 실행하기',
     '`/srv/lab/install.sh` 는 서비스 이름·포트·자동 시작 여부를 차례로 물어보고, 마지막에 `yes` 를 입력해야 `/srv/lab/installed.conf` 를 만듭니다. 설치 스크립트 자체는 **고치지 마세요.**\n\n입력을 사람이 치지 않아도 되도록 `/tmp/autoinstall.sh` 를 만들어, 이름 `billing`, 포트는 **기본값**(그냥 엔터), 자동 시작 `y`, 확인 `yes` 로 설치가 끝나게 하세요. 채점은 `/tmp/autoinstall.sh` 를 키보드 없이(입력이 비어 있는 상태로) 실행합니다.',
     '이 스크립트는 표준 입력에서 한 줄씩 읽습니다. 터미널 대신 다른 곳에서 입력이 흘러가도록 만들면 됩니다. 기본값을 고르는 답은 빈 줄입니다.',
     "cat > /tmp/autoinstall.sh <<'EOF'\nprintf 'billing\\n\\ny\\nyes\\n' | bash /srv/lab/install.sh\nEOF\nbash /tmp/autoinstall.sh < /dev/null\ncat /srv/lab/installed.conf\n\n# read 는 표준 입력을 읽으므로 파이프나 here-document 로 답을 한 줄씩 넣을 수 있다. 빈 줄(\\n 만)은 기본값 8080 을 고르는 답이다",
     INSTALL, [chk('스크립트가 있다', '[ -s /tmp/autoinstall.sh ]'),
               chk('설치 스크립트는 그대로다', 'cd /srv/lab && md5sum -c .sum > /dev/null 2>&1'),
               chk('설치 스크립트가 만든 결과만 인정한다 (실행 때마다 값이 바뀌어도 맞다)', 'cp /srv/lab/install.sh /tmp/.i.bak; cp /srv/lab/.token /tmp/.t.bak; echo newtoken42 > /srv/lab/.token; sed -i "s#\\$(cat /srv/lab/.token)#\\$(cat /srv/lab/.token)-r#" /srv/lab/install.sh; rm -f /srv/lab/installed.conf; bash /tmp/autoinstall.sh > /dev/null 2>&1 < /dev/null; s=$(grep "^stamp=" /srv/lab/installed.conf); cp /tmp/.i.bak /srv/lab/install.sh; cp /tmp/.t.bak /srv/lab/.token; rm -f /srv/lab/installed.conf; [ "$s" = "stamp=newtoken42 -r" ] || [ "$s" = "stamp=newtoken42-r" ]'),
               chk('입력 없이 실행해도 알맞은 설정이 만들어진다', 'rm -f /srv/lab/installed.conf; bash /tmp/autoinstall.sh > /tmp/.o6 2>&1 < /dev/null; printf "name=billing\\nport=8080\\nautostart=y\\nstamp=%s\\n" "$(cat /srv/lab/.token)" > /tmp/.o7; cmp -s /tmp/.o7 /srv/lab/installed.conf; s=$?; rm -f /srv/lab/installed.conf; exit $s')])
# 6
b.nt('주석은 건너뛰고 STOP 에서 멈추는 대기열',
     '`/srv/lab/queue.txt` 는 배포할 서버 이름이 한 줄에 하나씩 적힌 대기열입니다. `#` 으로 시작하는 줄은 주석, 비었거나 **공백만 있는 줄**은 건너뛰고, 이름만 있는 줄은 `/srv/lab/deploy.sh 이름` 으로 배포합니다. 그리고 `STOP` 이라고만 적힌 줄을 만나면 **그 뒤는 처리하지 않고 끝냅니다.**\n\n이런 `/tmp/runq.sh` 를 만드세요. 인자 없이 `bash /tmp/runq.sh` 로 실행하면 `/srv/lab/queue.txt` 를 읽습니다. 채점은 그 파일의 내용을 바꿔 가며 실행해 `deploy.sh` 가 이름을 기록한 순서를 봅니다.',
     '파일을 한 줄씩 읽는 반복문과, 반복문의 흐름을 바꾸는 쉘 내장 명령을 찾아보세요. 읽을 때 앞뒤 공백이 어떻게 되는지도 확인해 보세요.',
     "cat > /tmp/runq.sh <<'EOF'\n#!/bin/bash\nwhile read -r line; do\n  case \"$line\" in\n    '' | '#'*) continue ;;\n    STOP) break ;;\n  esac\n  /srv/lab/deploy.sh \"$line\"\ndone < /srv/lab/queue.txt\nEOF\nbash /tmp/runq.sh\ncat /srv/lab/deployed.log\n\n# read 는 앞뒤 공백을 지우므로 공백만 있는 줄은 빈 줄이 된다. continue 로 건너뛰고 break 로 반복을 끝낸다. 뒤의 web-09 는 처리되지 않는다",
     QUEUE, [chk('스크립트가 있다', '[ -s /tmp/runq.sh ]'),
             chk('deploy.sh 를 쓴다', 'grep -v "^[[:space:]]*#" /tmp/runq.sh | grep -q "deploy.sh"'),
             chk('원래 대기열에서 배포 기록의 이름과 순서가 맞다', 'rm -f /srv/lab/deployed.log; bash /tmp/runq.sh > /dev/null 2>&1 < /dev/null; [ "$(tr "\\n" " " < /srv/lab/deployed.log)" = "web-01 db-01 api-02 " ]'),
             chk('다른 대기열에서도 맞다 (STOP 없음·앞쪽 STOP)', 'cp /srv/lab/queue.txt /tmp/.q.bak; rm -f /srv/lab/deployed.log; printf "x1\\n   \\n# c\\nx2\\n" > /srv/lab/queue.txt; bash /tmp/runq.sh > /dev/null 2>&1 < /dev/null; a="$(tr "\\n" " " < /srv/lab/deployed.log)"; rm -f /srv/lab/deployed.log; printf "STOP\\ny1\\n" > /srv/lab/queue.txt; bash /tmp/runq.sh > /dev/null 2>&1 < /dev/null; c=0; [ -e /srv/lab/deployed.log ] && c=$(wc -l < /srv/lab/deployed.log); cp /tmp/.q.bak /srv/lab/queue.txt; rm -f /srv/lab/deployed.log; [ "$a" = "x1 x2 " ] && [ "$c" -eq 0 ]')])
# 7
b.nt('공백이 든 인자를 그대로 넘기는 래퍼',
     '`/srv/lab/count_args` 는 받은 인자의 개수와 각 인자를 `[ ]` 로 감싸 출력하는 프로그램입니다. 이 프로그램 앞에 **맨 첫 인자로 `--audit` 를 하나 더 붙여** 호출하는 래퍼 `/tmp/wrap.sh` 를 만드세요. 래퍼가 받은 인자는 **하나도 바뀌지 않고** 그대로 이어서 넘겨야 합니다. (공백이 든 인자, 빈 문자열 인자, `*` 도 포함)\n\n예: `bash /tmp/wrap.sh "my file.txt" ""` 이면 `count_args` 는 인자 3개(`--audit`, `my file.txt`, 빈 것)를 받아야 합니다.',
     '받은 인자 전부를 가리키는 특수 변수가 둘 있는데, 따옴표로 감쌌을 때 인자 경계를 지켜 주는 쪽을 고르세요.',
     "cat > /tmp/wrap.sh <<'EOF'\n#!/bin/bash\nexec /srv/lab/count_args --audit \"$@\"\nEOF\nbash /tmp/wrap.sh \"my file.txt\" \"\" '*'\n\n# \"$@\" 는 받은 인자를 하나하나 따옴표로 감싼 것처럼 펼친다(빈 인자도 유지). $@ $* 따옴표 없이는 단어 쪼개기와 * 확장이 일어나고, \"$*\" 는 전부를 한 덩어리로 합친다",
     WRAP, [chk('래퍼가 있다', '[ -s /tmp/wrap.sh ]'),
            chk('공백·빈 문자열·* 인자가 그대로 넘어간다', 'cd /srv/lab/glob; bash /tmp/wrap.sh "my file.txt" "" "*" "a  b" > /tmp/.o8 2>&1 < /dev/null; cd /; printf "args=5\\n[--audit]\\n[my file.txt]\\n[]\\n[*]\\n[a  b]\\n" > /tmp/.o9; cmp -s /tmp/.o8 /tmp/.o9'),
            chk('count_args 를 실제로 호출한다', 'cp /srv/lab/count_args /tmp/.ca.bak; printf \'#!/bin/bash\\nfor a in "$@"; do echo "X:$a"; done\\n\' > /srv/lab/count_args; bash /tmp/wrap.sh "p q" > /tmp/.o8 2>&1 < /dev/null; cp /tmp/.ca.bak /srv/lab/count_args; printf "X:--audit\\nX:p q\\n" > /tmp/.o9; cmp -s /tmp/.o8 /tmp/.o9'),
            chk('인자가 없어도 --audit 만 넘어간다', 'bash /tmp/wrap.sh > /tmp/.o8 2>&1 < /dev/null; printf "args=1\\n[--audit]\\n" > /tmp/.o9; cmp -s /tmp/.o8 /tmp/.o9')])
# 8
b.nt('스택 트레이스까지 붙여 ERROR 기록 뽑기',
     '`/srv/lab/app.log` 는 한 기록이 여러 줄입니다. 날짜로 시작하는 줄이 기록의 첫 줄이고, 공백으로 들여 쓴 줄들은 바로 앞 기록에 딸린 자세한 내용입니다. **레벨(셋째 칸)이 `ERROR` 인 기록**만 딸린 줄까지 통째로 `/tmp/errors.txt` 에 저장하세요. (내용 줄이나 다른 레벨 메시지 속에 `ERROR` 라는 낱말이 들어 있어도 그 기록은 해당하지 않습니다)',
     '기록마다 딸린 줄 수가 달라 줄 수로 자를 수는 없습니다. 줄을 읽는 사이에 이전 상태를 기억할 수 있는 도구를 생각해 보세요.',
     "awk '$1 ~ /^[0-9]/ {p = ($3 == \"ERROR\")} p' /srv/lab/app.log > /tmp/errors.txt\ncat /tmp/errors.txt\n\n# 날짜로 시작하는 줄에서 p 를 새로 정하고, 들여 쓴 줄은 p 를 바꾸지 않아 앞 기록을 따라간다. 패턴만 있는 awk 규칙은 참이면 줄을 출력한다",
     APPLOG, [chk('저장했다', '[ -s /tmp/errors.txt ]'),
              chk('ERROR 기록이 딸린 줄까지 정확히 들어 있다', 'awk \'$1 ~ /^[0-9]/ {p = ($3 == "ERROR")} p\' /srv/lab/app.log > /tmp/.o10; cmp -s /tmp/.o10 /tmp/errors.txt')])
# 9
b.choice('[ $n > 5 ] 의 > 5', '쉘 스크립트에 `if [ $n > 5 ]; then ...` 라고 썼습니다. `> 5` 는 쉘이 어떻게 해석할까요?', '3번 실습에서 실행한 폴더에 생긴 파일을 떠올려 보세요.',
         ['`n` 이 5 보다 큰지 비교하는 연산이다', '출력을 `5` 라는 파일로 보내는 리다이렉션이다', '`n` 이 문자 5 와 사전순으로 비교되어 큰지 보는 연산이다', '`5` 는 검사할 파일 이름이고 `>` 는 구분 기호다'], 1,
         '`[ ]` 안이어도 `>` 는 쉘이 먼저 리다이렉션으로 해석합니다. 그래서 `test` 에는 `$n` 하나만 전달되어 값이 비지 않으면 늘 참이 되고, 실행 폴더에 `5` 라는 빈 파일이 생깁니다. 숫자 비교는 `-gt`, `-lt` 를 씁니다.')
# 10
b.fill('cd 가 실패하면 멈추기', '폴더로 이동하지 못하면 아래 줄을 실행하지 않고 스크립트를 끝내려고 합니다. 빈칸을 채우세요.', '2번 실습에서 쓴 방법입니다.',
       'cd /srv/lab/cache {0} exit 1', ['||', '&&', ';', '|', '&'], [0],
       '`A || B` 는 A 가 실패했을 때만 B 를 실행합니다. `cd` 가 실패하면 `exit 1` 로 끝나므로 이후의 `rm` 이 현재 폴더에서 돌지 않습니다. `&&` 는 반대로 성공했을 때만 잇고, `;` 는 결과와 상관없이 이어 실행합니다.')
# 11
b.order('inode 부족 알림을 처리하는 순서', '"No space left on device" 가 났는데 `df -h` 에는 여유가 있습니다. 확인 → 원인 → 조치 → 재확인 순서로 놓으세요.', '무엇이 원인인지 알기 전에 지우지 않고, 지운 뒤에는 효과를 확인합니다.',
        ['원인 폴더에서 오래된 파일만 골라 지운다', 'df -i 로 inode 사용률이 100% 인지 확인한다', 'df -i 를 다시 보고 사용률이 내려갔는지 확인한다', 'find 로 폴더별 파일 수를 세어 원인 폴더를 찾는다'], [1, 3, 0, 2],
        '먼저 `df -i` 로 블록이 아니라 inode 가 부족한지 확인하고, 폴더별 파일 수로 원인 폴더를 찾은 다음, 그 폴더에서 필요 없는 오래된 파일만 지웁니다. 마지막으로 `df -i` 로 실제로 회복되었는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
