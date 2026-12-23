import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
import hashlib
# 세트 739: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 7 — 이 단원에 이미 붙은 479·649·660·677·692·710·723 과 겹치지 않는 8개 과제.
# 비교한 기존 세트: 리눅스 터미널 전체(DB, 2200여 문항) + 단원 55 퀴즈 + 형제 파일 640~737 의 과제·퀴즈 제목(특히 669 BOM·CRLF, 691 링크로 불려도 자기 위치 찾기,
#   700 로그 회전 따라 읽기, 676 mv -n, 679 확장자 case, 338 ls -t 보관 개수, 335 파일 있는지 확인, 370 cmp -s 한 줄).
#  - 이미 있는 것(피함): "$@"·shift·getopts·set -eu·배열·trap EXIT/ERR(479·660·677), timeout·until 재시도·case 서비스·set -x·xargs -P 시간·kill -0·CRLF·base64(649),
#    wait -n·함수 라이브러리·local 버그(660), flock·heredoc 생성·PIPESTATUS·프로세스 치환·read -p 퀴즈(677), 파이프 뒤 while·mkfifo·export -f·USR1·sh 문법·08 진수·exec(692),
#    source 부작용·TERM 래퍼·남의 PID 기다리기·echo 함정·환경 변수 점검·setsid·정중한 중단·extglob(710), $! 파이프·함수 재귀·동시 3개·trap 따옴표·${V-x}·if 안의 set -e·쉘 확장 문자열(723).
#  - 1 read -t 로 제한 시간 확인 질문: 677 은 "파이프로 넘기면 read -p 프롬프트가 안 보인다" 퀴즈뿐이고 시간 초과·기본값 처리를 직접 쓰는 과제는 없다. 지연된 y 는 받고 침묵은 5초에 끊는다.
#  - 2 종료 코드 → 신호 이름 보고: 649:1 은 timeout 의 124/137 한 쌍, 210 은 143 퀴즈, 723 은 256 퀴즈. 여기는 임의의 128+n 을 kill -l 로 풀되 200 처럼 신호가 아닌 큰 코드는 코드로 남긴다.
#  - 3 빈 입력의 xargs(종료 코드 123)와 set -e: 169 는 "입력이 없으면" 글 퀴즈, 271 은 공백 이름 순서 퀴즈. 지울 게 없는 날 정리 스크립트가 통째로 죽는 사고를 고친다.
#  - 4 초를 시:분:초로 바꾸기: 시간 변환 과제 없음(grep 확인). 24시간을 넘는 값에서 date -d @N 이 되감기는 함정과 printf %02d.
#  - 5 스크립트 안에서 안 먹는 alias: 204 는 글 퀴즈, 350/21 은 alias 등록·해제. 대화형에서만 불리는 .bashrc 별칭을 스크립트가 쓰다 깨지는 사고를 고친다.
#  - 6 내용 비교로 바뀐 설정만 반영하고 reload 는 한 번: 370 은 cmp -s 로 같은지 보는 한 줄, 660 은 diff -r 로 바뀐 파일 목록. 여기는 시간(cp -u)이 아닌 내용으로 판단하는 배포 스크립트(복사 안 한 파일의 mtime 유지, 없는 파일은 cmp 종료 코드 2).
#  - 7 $( ) 안의 exit: 698 은 local x=$(cmd) 가 $? 를 가리는 문제, 710 은 source 한 파일의 exit. 함수 안의 exit 1 이 명령 치환 속에서는 스크립트를 멈추지 못해 빈 변수로 계속 진행하는 사고.
#  - 8 경로 종류 분류: 335·17 은 -f 한 번, 641/16 은 깨진 링크를 find 로 찾기. 여기는 -L 을 먼저 보지 않으면 깨진 링크가 missing 으로 보이는 검사 순서, 빈 파일과 폴더 구분.
#  - 퀴즈: 선택(음수 나눗셈·나머지)·빈칸(kill -l 이름으로 128+번호 계산)·순서(바뀐 설정만 반영하고 한 번 reload) — 리눅스 전체에서 음수 산술과 kill -l N 계산이 나오지 않는다(DB 제목 grep 확인).
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, timeout·mkfifo·xargs 있음, python3·crontab 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다.

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/.c739*; mkdir -p /srv/lab")

# ---------------------------------------------------------------- 3 xargs
PRUNE = CLEAN + r"""
mkdir -p /srv/lab/spool
echo k > /srv/lab/spool/keep.pending
echo k > /srv/lab/spool/x.done.bak
cat > /srv/lab/prune.sh <<'EOF'
#!/bin/bash
# 처리가 끝난 .done 파일을 지우는 정리 스크립트
set -e
find /srv/lab/spool -type f -name '*.done' | xargs rm
echo "pruned"
EOF"""

PRUNE_RESET = r"""reset() { rm -rf /srv/lab/spool; mkdir -p /srv/lab/spool; echo k > /srv/lab/spool/keep.pending; echo k > /srv/lab/spool/x.done.bak; }
"""

# ---------------------------------------------------------------- 5 alias
RC_TEXT = """# ~/.bashrc: executed by bash for interactive shells.
case $- in
    *i*) ;;
      *) return;;
esac
alias lastlines='tail -n 3'
alias errs='grep -c ERROR'
"""
RC_MD5 = hashlib.md5(RC_TEXT.encode()).hexdigest()

ALIAS = CLEAN + r"""
mkdir -p /srv/lab/home
cat > /srv/lab/home/.bashrc <<'EOF'
""" + RC_TEXT + r"""EOF
printf '10:00 INFO start\n10:01 ERROR disk\n10:02 INFO ok\n10:03 ERROR net\n10:04 INFO done\n' > /srv/lab/app.log
cat > /srv/lab/report.sh <<'EOF'
#!/bin/bash
# 팀 공용 별칭을 불러와 쓴다
source /srv/lab/home/.bashrc
echo "== last lines =="
lastlines /srv/lab/app.log
echo "== errors: $(errs /srv/lab/app.log) =="
EOF"""

# ---------------------------------------------------------------- 6 cmp
DEPLOY = CLEAN + r"""
mkdir -p /srv/lab/new /srv/lab/live
printf 'port=8080\n' > /srv/lab/new/app.conf
printf 'pool=aaaa\n' > /srv/lab/new/db.conf
printf 'size=64\n' > /srv/lab/new/cache.conf
cp /srv/lab/new/app.conf /srv/lab/live/app.conf
printf 'pool=bbbb\n' > /srv/lab/live/db.conf
cat > /srv/lab/reload.sh <<'EOF'
#!/bin/bash
# 서비스에 설정을 다시 읽게 한다 (여기서는 기록만 남긴다)
echo "reload $(date +%T)" >> /srv/lab/reload.log
EOF
chmod +x /srv/lab/reload.sh"""

# ---------------------------------------------------------------- 7 exit in $( )
VER = CLEAN + r"""
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/bash
# 릴리스 폴더를 만들고 current 링크를 새 버전으로 바꾼다
read_version() {
  if [ ! -s /srv/lab/VERSION ]; then
    echo "VERSION 파일이 없거나 비어 있다" >&2
    exit 1
  fi
  cat /srv/lab/VERSION
}
ver=$(read_version)
mkdir -p "/srv/lab/releases/$ver"
echo "$ver" > "/srv/lab/releases/$ver/deployed"
ln -sfn "/srv/lab/releases/$ver" /srv/lab/current
echo "deployed $ver"
EOF"""

b = SetBuilder(739, '쉘 스크립트 손연습 6: 제한 시간 확인 질문, 종료 코드를 신호 이름으로, 빈 입력의 xargs, 초를 시:분:초로, 스크립트 안의 alias, 내용으로 바뀐 설정만 반영, $( ) 안의 exit, 경로 종류 분류',
               '앞 단원에서 읽어 본 read, kill -l, xargs, 산술, alias, cmp, 함수와 종료 코드, 파일 검사 연산자를 스크립트로 직접 만들어 봅니다. 제한 시간이 있는 y/N 질문, 종료 코드를 신호 이름으로 풀어 주는 보고기, 지울 파일이 없는 날에도 멈추지 않는 정리 스크립트, 24시간을 넘는 초 단위 시간 표시, 대화형 쉘에서만 되는 별칭 고치기, 내용이 바뀐 설정만 배포하고 reload 는 한 번만 하는 스크립트, 명령 치환 속에서 멈추지 못하는 exit, 경로의 종류를 정확히 가르는 검사 순서를 다룹니다.',
               'linux', '리눅스', 55, 90, '📜',
               [{"title": "Bash: Bourne Shell Builtins (read)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html"},
                {"title": "Bash: Shell Arithmetic", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Arithmetic.html"},
                {"title": "Bash: Bash Conditional Expressions", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Conditional-Expressions.html"},
                {"title": "xargs(1)", "url": "https://man7.org/linux/man-pages/man1/xargs.1.html"}], 739)

# 1
b.nt('5초 안에 답이 없으면 취소하는 확인 질문',
     '`/srv/lab/confirm.sh` 를 만드세요. 배포 스크립트가 "계속할까요?" 를 물을 때 쓰는 확인 도구입니다. **표준 입력에서 한 줄**을 읽어서:\n\n- `y` 또는 `yes` (대소문자 무관) 가 **5초 안에** 오면 표준 출력에 `proceed` 한 줄을 쓰고 종료 코드 `0`\n- 그 밖의 모든 경우(다른 답, 빈 줄, 입력이 끊김, **5초가 지나도록 아무 입력이 없음**)는 `cancel` 한 줄을 쓰고 종료 코드 `1`\n\n질문 문구를 보이고 싶다면 표준 오류로 내보내세요(표준 출력에는 결과 한 줄만 있어야 합니다). 채점은 입력을 여러 방식으로 넣어 돌려 보며, 입력선이 열린 채 조용한 경우와 1초 뒤에 `y` 가 오는 경우도 봅니다.',
     '`read` 에는 기다리는 시간을 정하는 옵션이 있고, 시간이 지나면 성공이 아닌 종료 코드를 돌려줍니다. 입력선이 끊긴 경우도 같은 갈래로 처리할 수 있는지 생각해 보세요.',
     "cat > /srv/lab/confirm.sh <<'EOF'\n#!/bin/bash\nprintf 'continue? [y/N] ' >&2\nif read -t 5 -r ans; then\n  case \"${ans,,}\" in\n    y|yes) echo proceed; exit 0 ;;\n  esac\nfi\necho cancel\nexit 1\nEOF\nprintf 'y\\n' | bash /srv/lab/confirm.sh; echo \"rc=$?\"\nbash /srv/lab/confirm.sh </dev/null; echo \"rc=$?\"\n\n# read -t 5 는 5초 안에 한 줄이 끝나지 않으면 128 을 넘는 코드(142)로 실패하고, 입력이 끊겨도(EOF) 실패한다. 둘 다 if 조건이 거짓이 되어 fi 다음의 echo cancel 로 내려가므로 cancel 한 가지로 처리된다. ${ans,,} 는 소문자로 바꾸는 bash 확장이다",
     CLEAN,
     [chk('y·yes 는 대소문자와 상관없이 바로 받아들인다', r"""f=/tmp/.c739o
for a in y Y yes YES Yes; do
  s=$(date +%s%N); printf '%s\n' "$a" | bash /srv/lab/confirm.sh > $f 2>/dev/null; rc=$?; e=$(( ($(date +%s%N) - s) / 1000000 ))
  [ "$(cat $f)" = proceed ] && [ $rc -eq 0 ] && [ $e -lt 2500 ] || { rm -f $f; exit 1; }
done
rm -f $f"""),
      chk('다른 답·빈 줄·끊긴 입력은 취소하고 종료 코드 1 이다', r"""f=/tmp/.c739o
for a in n N no '' yep maybe; do
  printf '%s\n' "$a" | bash /srv/lab/confirm.sh > $f 2>/dev/null; rc=$?
  [ "$(cat $f)" = cancel ] && [ $rc -eq 1 ] || { rm -f $f; exit 1; }
done
bash /srv/lab/confirm.sh < /dev/null > $f 2>/dev/null; rc=$?
[ "$(cat $f)" = cancel ] && [ $rc -eq 1 ]; r=$?; rm -f $f; exit $r"""),
      chk('입력선이 열려 있어도 아무 말이 없으면 제한 시간 뒤 취소한다', r"""f=/tmp/.c739o; q=/tmp/.c739q; rm -f $q; mkfifo $q
sleep 11 > $q & w=$!
s=$(date +%s%N); timeout 10 bash /srv/lab/confirm.sh < $q > $f 2>/dev/null; rc=$?; e=$(( ($(date +%s%N) - s) / 1000000 ))
kill $w 2>/dev/null; rm -f $q
[ "$(cat $f)" = cancel ] && [ $rc -eq 1 ] && [ $e -ge 4500 ] && [ $e -lt 8000 ]; r=$?; rm -f $f; exit $r"""),
      chk('1초 뒤에 온 y 는 받아들인다', r"""f=/tmp/.c739o; q=/tmp/.c739q; rm -f $q; mkfifo $q
( sleep 1; echo y; sleep 9 ) > $q & w=$!
timeout 8 bash /srv/lab/confirm.sh < $q > $f 2>/dev/null; rc=$?
kill $w 2>/dev/null; rm -f $q
[ "$(cat $f)" = proceed ] && [ $rc -eq 0 ]; r=$?; rm -f $f; exit $r""")])

# 2
b.nt('종료 코드를 신호 이름으로 풀어 주는 보고기',
     '`/srv/lab/describe.sh` 를 만드세요. 인자로 받은 **명령을 그대로 실행**하고(예: `bash /srv/lab/describe.sh sh -c \'exit 7\'`), 끝난 뒤 표준 출력의 **마지막 줄**에 결과를 한 줄로 보고합니다.\n\n- 보통 종료면 `exit 코드` (예: `exit 0`, `exit 7`)\n- 신호로 죽어서 종료 코드가 128 보다 크고 그 값에서 128 을 뺀 번호가 **실제 신호 번호**라면(종료 코드만으로는 정말 신호로 죽었는지 알 수 없고, 그렇게 **해석할 수 있다**는 뜻입니다. 손으로 `exit 130` 해도 같아 보입니다) `signal 이름` (예: `signal INT`, 이름에 `SIG` 는 붙이지 않는다)\n- 128 보다 크지만 신호 번호가 아닌 값(예: 직접 `exit 200`)은 그대로 `exit 코드`\n\n보고 뒤 스크립트 자신의 종료 코드는 `0` 입니다. 신호 번호를 손으로 만든 표(15→TERM …)에 넣지 말고, 쉘이 알려 주는 것을 쓰세요. 채점은 여러 신호로 끝나는 명령을 돌려 봅니다.',
     '쉘에는 신호 번호를 이름으로(또는 반대로) 바꿔 주는 내장 명령이 있고, 잘못된 번호를 주면 실패로 알려 줍니다. 명령에 넘기는 인자를 쪼개지 않는 방법도 챙기세요.',
     "cat > /srv/lab/describe.sh <<'EOF'\n#!/bin/bash\n\"$@\"\nrc=$?\nif [ \"$rc\" -gt 128 ] && sig=$(kill -l $((rc - 128)) 2>/dev/null); then\n  echo \"signal $sig\"\nelse\n  echo \"exit $rc\"\nfi\nEOF\nbash /srv/lab/describe.sh sh -c 'kill -USR2 $$'\nbash /srv/lab/describe.sh sh -c 'exit 200'\n\n# \"$@\" 로 인자를 그대로 실행하고 $? 를 바로 저장한다. kill -l 숫자 는 번호를 이름으로 바꾸며 범위 밖(72 등)이면 실패하므로 if 로 신호가 아닌 큰 코드를 걸러 낸다. 128 보다 큰 종료 코드는 신호로 죽었다는 해석일 뿐이다. sh -c 'exit 130' 처럼 직접 낸 코드도 똑같이 signal INT 로 보이고 셸은 둘을 구별해 주지 않는다",
     CLEAN,
     [chk('정상 종료와 일반 실패는 종료 코드로 보고하고 인자를 쪼개지 않는다', r"""t=/tmp/.c739o
run() { bash /srv/lab/describe.sh "$@" > $t 2>/dev/null < /dev/null; }
run sh -c 'exit 0'; [ "$(cat $t)" = 'exit 0' ] || exit 1
run sh -c 'exit 7'; [ "$(cat $t)" = 'exit 7' ] || exit 1
run sh -c 'exit 200'; [ "$(cat $t)" = 'exit 200' ] || exit 1
run sh -c 'test "$1" = "x  y"; exit $?' _ 'x  y'; [ "$(cat $t)" = 'exit 0' ] || exit 1
bash /srv/lab/describe.sh sh -c 'exit 3' > $t 2>/dev/null < /dev/null; [ $? -eq 0 ] || exit 1
rm -f $t"""),
      chk('신호로 끝난 명령은 신호 이름으로 보고한다', r"""t=/tmp/.c739o
run() { bash /srv/lab/describe.sh "$@" > $t 2>/dev/null < /dev/null; }
for sg in USR1 USR2 HUP ALRM KILL XFSZ VTALRM SYS PROF; do
  run sh -c "kill -$sg \$\$"
  [ "$(tail -n 1 $t)" = "signal $sg" ] || { rm -f $t; exit 1; }
done
rm -f $t""")])

# 3
b.nt('지울 파일이 없는 날 통째로 죽는 정리 스크립트',
     '`/srv/lab/prune.sh` 는 `/srv/lab/spool` 의 `.done` 파일을 지우고 `pruned` 를 출력하는 정리 스크립트입니다. 그런데 지울 `.done` 파일이 하나도 없는 날에는 오류를 내며 `pruned` 에 닿기 전에 죽습니다(`bash /srv/lab/prune.sh` 로 돌려 보세요).\n\n스크립트를 고치세요.\n\n- 지울 파일이 없는 날도 **오류 메시지 없이** 끝까지 돌고 종료 코드 0 입니다.\n- `.done` 이 이름 끝인 파일은 **이름에 공백이나 따옴표가 있어도** 모두 지워지고, 그 밖의 파일(`keep.pending`, `x.done.bak` 등)은 남습니다.\n- 맨 위의 오류 즉시 중단 설정은 **그대로 둡니다**(실패를 감추려고 지우거나 `|| true`, `2>/dev/null` 로 오류를 삼키는 것은 답이 아닙니다).',
     '파이프 맨 끝 명령이 받는 입력이 비어 있을 때 어떻게 동작하는지, 그리고 파이프로 넘기는 이름을 구분하는 방법을 살펴보세요. `xargs --help` 에 옵션이 있습니다.',
     "cat > /srv/lab/prune.sh <<'EOF'\n#!/bin/bash\n# 처리가 끝난 .done 파일을 지우는 정리 스크립트\nset -e\nfind /srv/lab/spool -type f -name '*.done' -print0 | xargs -0 -r rm --\necho \"pruned\"\nEOF\nbash /srv/lab/prune.sh; echo \"rc=$?\"\n\n# xargs 는 입력이 비어도 명령을 한 번 실행한다. rm 이 인자 없이 실패하면(missing operand) xargs 는 123 으로 끝나고 set -e 가 스크립트를 멈춘다. -r(--no-run-if-empty)으로 빈 입력이면 실행하지 않고, -print0 / -0 로 이름을 NUL 로 구분해 공백·따옴표를 안전하게 넘긴다. find -delete 로 xargs 를 없애도 같은 결과다",
     PRUNE,
     [chk('지울 파일이 없는 날도 오류 없이 끝까지 돈다', PRUNE_RESET + r"""reset
bash /srv/lab/prune.sh > /tmp/.c739o 2> /tmp/.c739e < /dev/null; rc=$?
ok=1
[ $rc -eq 0 ] && grep -qx pruned /tmp/.c739o && [ ! -s /tmp/.c739e ] && [ -f /srv/lab/spool/keep.pending ] && [ -f /srv/lab/spool/x.done.bak ] || ok=0
reset; rm -f /tmp/.c739o /tmp/.c739e
[ $ok = 1 ]"""),
      chk('이름이 까다로운 .done 파일도 모두 지우고 나머지는 남긴다', PRUNE_RESET + r"""reset
cd /srv/lab/spool
for n in a.done 'big report.done' "it's.done" 'two  spaces.done' 'q"uote.done'; do echo x > "./$n"; done
bash /srv/lab/prune.sh > /tmp/.c739o 2> /tmp/.c739e < /dev/null; rc=$?
left=$(find /srv/lab/spool -type f -name '*.done' | wc -l)
ok=1
[ $rc -eq 0 ] && grep -qx pruned /tmp/.c739o && [ "$left" -eq 0 ] && [ -f /srv/lab/spool/keep.pending ] && [ -f /srv/lab/spool/x.done.bak ] || ok=0
cd /; reset; rm -f /tmp/.c739o /tmp/.c739e
[ $ok = 1 ]"""),
      chk('오류에서 멈추는 설정은 그대로 남아 있다', r"""grep -Eq '^[[:space:]]*set[[:space:]]+(-[a-zA-Z]*e|-o[[:space:]]+errexit)' /srv/lab/prune.sh && ! grep -Eq '\|\|[[:space:]]*(true|:|echo|exit 0)|set[[:space:]]+\+e|2>[[:space:]]*/dev/null' /srv/lab/prune.sh""")])

# 4
b.nt('초 단위 작업 시간을 시:분:초로 표시하기',
     '`/srv/lab/fmt.sh` 를 만드세요. 인자로 받은 파일의 각 줄은 `이름 초` (예: `backup 3725`) 모양이고, 이름에는 공백이 없고 초는 0 이상의 정수입니다. 스크립트는 줄마다 `이름 시:분:초` 를 출력하고, **마지막 줄**에 모든 초의 합계를 `total 시:분:초` 로 출력합니다.\n\n- 시는 **자릿수를 맞추지 않고 24 를 넘어도 그대로**(예: 90061초 → `25:01:01`, 360000초 → `100:00:00`), 분과 초는 항상 두 자리입니다(예: 59초 → `0:00:59`).\n\n채점은 새로 만든 입력 파일 두 개로 돌려 봅니다.',
     '쉘의 정수 계산(몫과 나머지)과 `printf` 의 자릿수 맞춤으로 풀 수 있습니다. 날짜 명령에 초를 주고 시각으로 바꾸는 방법은 하루를 넘기면 어떻게 될지 시험해 보세요.',
     "cat > /srv/lab/fmt.sh <<'EOF'\n#!/bin/bash\nfmt() { printf '%d:%02d:%02d' $(( $1 / 3600 )) $(( $1 % 3600 / 60 )) $(( $1 % 60 )); }\ntotal=0\nwhile read -r name secs; do\n  echo \"$name $(fmt \"$secs\")\"\n  total=$(( total + secs ))\ndone < \"$1\"\necho \"total $(fmt \"$total\")\"\nEOF\nprintf 'a 3725\\nb 59\\n' > /tmp/in.txt\nbash /srv/lab/fmt.sh /tmp/in.txt\n\n# 시 = 초 / 3600, 분 = 초 % 3600 / 60, 초 = 초 % 60 (% 와 / 는 같은 우선순위라 왼쪽부터). date -u -d @N +%T 는 24시간을 넘으면 하루가 되감겨 25:01:01 이 01:01:01 로 나온다",
     CLEAN,
     [chk('줄마다 이름과 시:분:초를 정확히 출력한다', r"""conv() { printf '%d:%02d:%02d' $(( $1 / 3600 )) $(( $1 % 3600 / 60 )) $(( $1 % 60 )); }
t=$(date +%s%N); r=$(( t % 400000 + 100000 ))
printf 'alpha 0\nbravo 59\ncharlie 60\ndelta 3599\necho 3600\nfox 86399\ngolf 360000\nhotel %d\n' $r > /tmp/.c739i
while read -r n s; do echo "$n $(conv $s)"; done < /tmp/.c739i > /tmp/.c739x
bash /srv/lab/fmt.sh /tmp/.c739i > /tmp/.c739o 2>/dev/null < /dev/null
sed '$d' /tmp/.c739o > /tmp/.c739p
cmp -s /tmp/.c739p /tmp/.c739x; r=$?; rm -f /tmp/.c739i /tmp/.c739x /tmp/.c739o /tmp/.c739p; exit $r"""),
      chk('마지막 줄에 합계를 같은 모양으로 출력한다', r"""conv() { printf '%d:%02d:%02d' $(( $1 / 3600 )) $(( $1 % 3600 / 60 )) $(( $1 % 60 )); }
t=$(date +%s%N); r=$(( t % 400000 + 100000 )); r2=$(( t / 7 % 90000 + 3 ))
printf 'p 7\nq %d\nr 86400\ns %d\n' $r $r2 > /tmp/.c739i
tot=$(( 7 + r + 86400 + r2 ))
bash /srv/lab/fmt.sh /tmp/.c739i > /tmp/.c739o 2>/dev/null < /dev/null
[ "$(tail -n 1 /tmp/.c739o)" = "total $(conv $tot)" ]; r=$?; rm -f /tmp/.c739i /tmp/.c739o; exit $r"""),
      chk('다른 입력 파일에도 그대로 동작한다', r"""conv() { printf '%d:%02d:%02d' $(( $1 / 3600 )) $(( $1 % 3600 / 60 )) $(( $1 % 60 )); }
t=$(date +%s%N); r2=$(( t / 11 % 9000 + 1 ))
printf 'one %d\ntwo 3661\n' $r2 > /tmp/.c739i
printf 'one %s\ntwo 1:01:01\ntotal %s\n' "$(conv $r2)" "$(conv $(( r2 + 3661 )))" > /tmp/.c739x
bash /srv/lab/fmt.sh /tmp/.c739i > /tmp/.c739o 2>/dev/null < /dev/null
cmp -s /tmp/.c739o /tmp/.c739x; r=$?; rm -f /tmp/.c739i /tmp/.c739x /tmp/.c739o; exit $r""")])

# 5
b.nt('내 터미널에서는 되는데 스크립트에서는 안 되는 별칭',
     '`/srv/lab/report.sh` 는 `/srv/lab/app.log` 의 마지막 줄들과 ERROR 개수를 보여 주는 보고 스크립트입니다. 팀 공용 별칭 파일 `/srv/lab/home/.bashrc` 의 `lastlines`, `errs` 를 쓰는데, 터미널에서 별칭을 쓰면 되는 것과 달리 스크립트로 돌리면(`bash /srv/lab/report.sh`) 오류가 납니다.\n\n`report.sh` 를 고쳐서 스크립트로 돌려도 같은 **출력 형식**(제목 줄 두 개와 그 사이의 내용)이 나오게 하세요. 공용 `.bashrc` 는 건드리지 않습니다. 채점은 내용이 다른 로그 파일로 바꿔 가며 돌려 봅니다.',
     '별칭은 대화형 쉘을 위한 기능입니다. 파일을 불러 오는 첫 부분의 조건과 스크립트에서의 별칭 확장 규칙을 읽어 보고, 스크립트에는 더 단단한 방법이 있는지 생각해 보세요.',
     "cat > /srv/lab/report.sh <<'EOF'\n#!/bin/bash\necho \"== last lines ==\"\ntail -n 3 /srv/lab/app.log\necho \"== errors: $(grep -c ERROR /srv/lab/app.log) ==\"\nEOF\nbash /srv/lab/report.sh\n\n# 공용 .bashrc 는 맨 위 case 에서 대화형이 아니면 return 하므로 스크립트가 source 해도 별칭이 정의되지 않는다(정의돼도 비대화형은 shopt -s expand_aliases 가 있어야 확장된다). 스크립트에서는 별칭 대신 실제 명령이나 함수를 쓴다",
     ALIAS,
     [chk('내용이 다른 로그 두 개에서 같은 모양으로 출력한다', r"""cp /srv/lab/app.log /tmp/.c739keep
ok=1
t=$(date +%s%N)
printf '09:00 INFO a-%s\n09:01 ERROR b-%s\n09:02 WARN c\n09:03 ERROR d\n09:04 ERROR e\n09:05 INFO f-%s\n09:06 INFO g\n' $t $t $t > /srv/lab/app.log
bash /srv/lab/report.sh > /tmp/.c739o 2>/dev/null < /dev/null
{ echo "== last lines =="; tail -n 3 /srv/lab/app.log; echo "== errors: $(grep -c ERROR /srv/lab/app.log) =="; } > /tmp/.c739x
cmp -s /tmp/.c739o /tmp/.c739x || ok=0
printf '11:00 INFO x-%s\n11:01 INFO y\n' $t > /srv/lab/app.log
bash /srv/lab/report.sh > /tmp/.c739o 2>/dev/null < /dev/null
{ echo "== last lines =="; tail -n 3 /srv/lab/app.log; echo "== errors: $(grep -c ERROR /srv/lab/app.log) =="; } > /tmp/.c739x
cmp -s /tmp/.c739o /tmp/.c739x || ok=0
cp /tmp/.c739keep /srv/lab/app.log; rm -f /tmp/.c739keep /tmp/.c739o /tmp/.c739x
[ $ok = 1 ]"""),
      chk('공용 별칭 파일은 그대로다', '[ "$(md5sum < /srv/lab/home/.bashrc)" = "' + RC_MD5 + '  -" ]')])

# 6
b.nt('내용이 바뀐 설정만 반영하고 reload 는 한 번만',
     '`/srv/lab/deploy_conf.sh 원본폴더 대상폴더` 를 만드세요. 원본 폴더의 `*.conf` 파일을 대상 폴더에 배포합니다(연습용 폴더는 `/srv/lab/new` 와 `/srv/lab/live` 에 있습니다).\n\n- **내용이 같은** 파일은 건드리지 않습니다(복사하지 않으므로 수정 시각도 그대로).\n- 내용이 다르거나 대상에 없는 파일만 복사합니다. `.conf` 가 아닌 파일은 복사하지 않고, 대상에만 있는 파일은 그대로 둡니다.\n- 하나라도 복사했다면 마지막에 `/srv/lab/reload.sh` 를 **딱 한 번**(파일마다가 아니라) 실행하고, 아무것도 안 바뀌었으면 실행하지 않습니다.\n- 스크립트 종료 코드는 항상 `0` 입니다.\n\n채점은 새 폴더 두 개로, 파일의 수정 시각이 내용과 반대로 되어 있는 경우까지 돌려 봅니다.',
     '"바뀌었나?" 는 수정 시각이 아니라 내용으로 판단해야 합니다. 두 파일이 같은지 조용히 알려 주는 명령이 있고, 한쪽 파일이 없을 때 그 명령이 어떤 값을 돌려주는지도 확인해 보세요.',
     "cat > /srv/lab/deploy_conf.sh <<'EOF'\n#!/bin/bash\nsrc=$1; dest=$2\nchanged=0\nfor f in \"$src\"/*.conf; do\n  [ -f \"$f\" ] || continue\n  name=$(basename \"$f\")\n  if ! cmp -s \"$f\" \"$dest/$name\"; then\n    cp \"$f\" \"$dest/$name\" && changed=$((changed + 1))\n  fi\ndone\nif [ \"$changed\" -gt 0 ]; then /srv/lab/reload.sh; fi\nexit 0\nEOF\nbash /srv/lab/deploy_conf.sh /srv/lab/new /srv/lab/live\ncat /srv/lab/reload.log\nbash /srv/lab/deploy_conf.sh /srv/lab/new /srv/lab/live\ncat /srv/lab/reload.log\n\n# cmp -s 는 같으면 0, 다르면 1, 파일을 못 열면(대상에 없음) 2 를 돌려준다. if ! cmp -s 는 1 과 2 를 모두 \"복사 필요\"로 본다. [ -f ] || continue 는 .conf 가 하나도 없을 때 글롭이 글자 그대로 남는 경우를 건너뛰고, cp 가 성공했을 때만 세므로 실패한 복사로는 reload 하지 않는다. cp -u 처럼 시간으로 판단하면 내용이 같은데 시간만 새로우면 불필요하게 복사하고, 내용이 달라도 원본이 더 오래되면 놓친다",
     DEPLOY,
     [chk('바뀐 것과 새 파일만 복사하고 reload 는 한 번, 두 번째 실행에서는 하지 않는다', r"""S=/tmp/.c739s; D=/tmp/.c739d; L=/srv/lab/reload.log
cnt() { if [ -f $L ]; then wc -l < $L; else echo 0; fi; }
rm -rf $S $D $L; mkdir -p $S $D
t=$(date +%s%N)
printf 'port=1\nid=%s\n' $t > $S/app.conf
printf 'pool=aaaa\n' > $S/db.conf
printf 'size=9\n' > $S/cache.conf
echo notes > $S/README.txt
cp $S/app.conf $D/app.conf; printf 'pool=bbbb\n' > $D/db.conf; echo keep > $D/extra.conf
touch -d '2020-01-01 00:00:00' $D/app.conf $D/db.conf
m=$(stat -c %Y $D/app.conf)
bash /srv/lab/deploy_conf.sh $S $D > /dev/null 2>&1 < /dev/null; rc1=$?
ok=1
[ $rc1 -eq 0 ] && [ "$(cnt)" -eq 1 ] || ok=0
for n in app db cache; do cmp -s $S/$n.conf $D/$n.conf || ok=0; done
[ ! -e $D/README.txt ] && [ "$(cat $D/extra.conf)" = keep ] && [ "$(stat -c %Y $D/app.conf)" = "$m" ] || ok=0
bash /srv/lab/deploy_conf.sh $S $D > /dev/null 2>&1 < /dev/null; rc2=$?
[ $rc2 -eq 0 ] && [ "$(cnt)" -eq 1 ] || ok=0
rm -rf $S $D $L
[ $ok = 1 ]"""),
      chk('시간이 아니라 내용으로 판단한다', r"""S=/tmp/.c739s; D=/tmp/.c739d; L=/srv/lab/reload.log
cnt() { if [ -f $L ]; then wc -l < $L; else echo 0; fi; }
rm -rf $S $D $L; mkdir -p $S $D
t=$(date +%s%N)
printf 'a=%s\n' $t > $S/app.conf; cp $S/app.conf $D/app.conf
printf 'new-%s\n' $t > $S/db.conf; printf 'old-%s\n' $t > $D/db.conf
touch -d '2031-01-01 00:00:00' $S/app.conf
touch -d '2019-01-01 00:00:00' $S/db.conf
touch -d '2020-01-01 00:00:00' $D/app.conf
m=$(stat -c %Y $D/app.conf)
bash /srv/lab/deploy_conf.sh $S $D > /dev/null 2>&1 < /dev/null; rc=$?
ok=1
[ $rc -eq 0 ] && cmp -s $S/db.conf $D/db.conf && [ "$(stat -c %Y $D/app.conf)" = "$m" ] && [ "$(cnt)" -eq 1 ] || ok=0
rm -rf $S $D $L
[ $ok = 1 ]"""),
      chk('아무것도 안 바뀐 폴더에서는 reload 하지 않는다', r"""S=/tmp/.c739s; D=/tmp/.c739d; L=/srv/lab/reload.log
rm -rf $S $D $L; mkdir -p $S $D
t=$(date +%s%N)
printf 'x=%s\n' $t > $S/one.conf; printf 'y=%s\n' $t > $S/two.conf
cp $S/one.conf $S/two.conf $D/
touch -d '2030-01-01 00:00:00' $S/one.conf
bash /srv/lab/deploy_conf.sh $S $D > /dev/null 2>&1 < /dev/null; rc=$?
[ $rc -eq 0 ] && [ ! -s $L ]; r=$?; rm -rf $S $D $L; exit $r""")])

# 7
b.nt('함수 안의 exit 1 이 있는데도 빈 버전으로 배포하는 스크립트',
     '`/srv/lab/deploy.sh` 는 `/srv/lab/VERSION` 의 버전으로 릴리스 폴더를 만들고 `current` 링크를 바꿉니다. `read_version` 함수에는 파일이 없거나 비어 있을 때 `exit 1` 이 들어 있어서 안전할 거라 믿었는데, VERSION 이 없는 채로 돌려 보면(`bash /srv/lab/deploy.sh`) 메시지는 나오는데도 배포가 계속됩니다.\n\n스크립트를 고치세요.\n\n- VERSION 이 **없거나 비어 있으면** 종료 코드가 0 이 아니고, 릴리스 폴더도 `current` 링크도 **건드리지 않습니다**.\n- VERSION 에 버전이 있으면 지금처럼 `/srv/lab/releases/<버전>/deployed` 를 만들고 `current` 가 그 폴더를 가리키고 `deployed <버전>` 을 출력합니다.\n\n채점은 VERSION 이 없을 때, 비어 있을 때, 새 버전이 있을 때를 차례로 돌려 봅니다.',
     '`$( )` 안의 명령과 함수는 스크립트 본체와 같은 쉘 프로세스에서 돌까요? 안에서 `exit` 를 하면 무엇이 끝나는지, 바깥에서 그 결과를 어떻게 받을 수 있는지 생각해 보세요.',
     "sed -i 's/^ver=.*/ver=$(read_version) || exit 1/' /srv/lab/deploy.sh\ngrep -n '^ver=' /srv/lab/deploy.sh\nbash /srv/lab/deploy.sh; echo \"rc=$?\"\nls /srv/lab\n\n# $( ) 는 서브쉘에서 돌아서 함수 안의 exit 1 은 그 서브쉘만 끝낸다. 바깥에서는 ver 가 빈 값으로 남고 대입문의 종료 코드는 서브쉘의 1 이라, || exit 1 (또는 스크립트 맨 위 set -e)로 받아야 스크립트가 멈춘다. 빈 ver 로 mkdir -p /srv/lab/releases/ 가 돌면 엉뚱한 폴더가 만들어진다",
     VER,
     [chk('VERSION 이 없으면 실패하고 아무것도 바꾸지 않는다', r"""reset() { rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION; mkdir -p /srv/lab/releases/old; ln -s /srv/lab/releases/old /srv/lab/current; }
reset
bash /srv/lab/deploy.sh > /tmp/.c739o 2>/dev/null < /dev/null; rc=$?
ok=1
[ $rc -ne 0 ] && [ "$(readlink /srv/lab/current)" = /srv/lab/releases/old ] && [ ! -e /srv/lab/releases/deployed ] && [ "$(ls /srv/lab/releases)" = old ] || ok=0
rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION /tmp/.c739o
[ $ok = 1 ]"""),
      chk('VERSION 이 비어 있어도 실패하고 아무것도 바꾸지 않는다', r"""reset() { rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION; mkdir -p /srv/lab/releases/old; ln -s /srv/lab/releases/old /srv/lab/current; }
reset; : > /srv/lab/VERSION
bash /srv/lab/deploy.sh > /tmp/.c739o 2>/dev/null < /dev/null; rc=$?
ok=1
[ $rc -ne 0 ] && [ "$(readlink /srv/lab/current)" = /srv/lab/releases/old ] && [ ! -e /srv/lab/releases/deployed ] && [ "$(ls /srv/lab/releases)" = old ] || ok=0
rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION /tmp/.c739o
[ $ok = 1 ]"""),
      chk('버전이 있으면 배포한다', r"""rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION; mkdir -p /srv/lab/releases/old; ln -s /srv/lab/releases/old /srv/lab/current
t=$(date +%s%N); echo "v$t" > /srv/lab/VERSION
bash /srv/lab/deploy.sh > /tmp/.c739o 2>/dev/null < /dev/null; rc=$?
ok=1
[ $rc -eq 0 ] && grep -qx "deployed v$t" /tmp/.c739o && [ "$(readlink /srv/lab/current)" = "/srv/lab/releases/v$t" ] && [ "$(cat /srv/lab/releases/v$t/deployed)" = "v$t" ] || ok=0
rm -rf /srv/lab/releases /srv/lab/current /srv/lab/VERSION /tmp/.c739o
[ $ok = 1 ]""")])

# 8
b.nt('경로의 종류를 정확히 가르는 검사 스크립트',
     '`/srv/lab/classify.sh` 를 만드세요. 인자로 받은 경로를 **차례대로** 한 줄씩 `경로: 종류` 로 출력합니다. 종류는 다음 여섯 가지 중 하나입니다.\n\n- `missing`: 그 경로가 없다 (가리키는 링크도 아니다)\n- `broken`: 심볼릭 링크인데 가리키는 곳이 없다\n- `link`: 심볼릭 링크이고 가리키는 곳이 있다 (파일을 가리키든 폴더를 가리키든 `link`)\n- `dir`: 폴더 (링크가 아닌 것)\n- `empty`: 크기가 0 인 일반 파일 (링크가 아닌 것)\n- `file`: 내용이 있는 일반 파일 (링크가 아닌 것)\n\n공백이 든 경로도 하나의 경로로 다뤄야 합니다. 채점은 새로 만든 경로들로 돌려 봅니다.',
     '`[ -e ]` 는 링크를 따라가서 가리키는 곳을 봅니다. 링크 자체를 보는 검사와 어떤 검사를 먼저 해야 하는지, 폴더도 크기가 있다는 점을 함께 생각해 보세요.',
     "cat > /srv/lab/classify.sh <<'EOF'\n#!/bin/bash\nfor p in \"$@\"; do\n  if [ -L \"$p\" ]; then\n    if [ -e \"$p\" ]; then k=link; else k=broken; fi\n  elif [ ! -e \"$p\" ]; then k=missing\n  elif [ -d \"$p\" ]; then k=dir\n  elif [ -s \"$p\" ]; then k=file\n  else k=empty\n  fi\n  echo \"$p: $k\"\ndone\nEOF\nbash /srv/lab/classify.sh /etc/hostname /etc /nope /proc/self/exe\n\n# 링크를 먼저 가려야 한다. 깨진 링크는 -e 가 거짓이라 -L 을 안 보면 missing 으로 보이고, 폴더를 가리키는 링크는 -d 가 참이라 dir 로 보인다. -s 는 크기가 0 보다 큰 파일이라 비어 있으면 거짓이 된다",
     CLEAN,
     [chk('파일·빈 파일·폴더·없는 경로·공백이 든 이름을 가른다', r"""B=/tmp/.c739t; rm -rf $B; mkdir -p $B
t=$(date +%s%N)
echo hi > $B/f-$t; : > $B/e-$t; mkdir $B/d-$t; echo hi > "$B/sp ace-$t"
bash /srv/lab/classify.sh "$B/e-$t" "$B/nope-$t" "$B/f-$t" "$B/d-$t" "$B/sp ace-$t" > /tmp/.c739o 2>/dev/null < /dev/null
printf '%s\n' "$B/e-$t: empty" "$B/nope-$t: missing" "$B/f-$t: file" "$B/d-$t: dir" "$B/sp ace-$t: file" > /tmp/.c739x
cmp -s /tmp/.c739o /tmp/.c739x; r=$?; rm -rf $B /tmp/.c739o /tmp/.c739x; exit $r"""),
      chk('링크는 대상이 있으면 link, 없으면 broken 이다', r"""B=/tmp/.c739t; rm -rf $B; mkdir -p $B
t=$(date +%s%N)
echo hi > $B/f-$t; : > $B/e-$t; mkdir $B/d-$t
ln -s $B/f-$t $B/lf-$t; ln -s $B/d-$t $B/ld-$t; ln -s $B/e-$t $B/le-$t
ln -s $B/gone-$t $B/lb-$t; ln -s $B/lb-$t $B/lc-$t
bash /srv/lab/classify.sh "$B/lb-$t" "$B/ld-$t" "$B/lf-$t" "$B/lc-$t" "$B/le-$t" > /tmp/.c739o 2>/dev/null < /dev/null
printf '%s\n' "$B/lb-$t: broken" "$B/ld-$t: link" "$B/lf-$t: link" "$B/lc-$t: broken" "$B/le-$t: link" > /tmp/.c739x
cmp -s /tmp/.c739o /tmp/.c739x; r=$?; rm -rf $B /tmp/.c739o /tmp/.c739x; exit $r""")])

# 9 choice
b.choice('음수를 나눈 몫과 나머지', '시차를 계산하는 스크립트에서 시간 차이가 `-7` 이 나왔고, 이것을 `echo $(( -7 / 2 )) $(( -7 % 3 ))` 로 나눠 보았습니다. bash 5.1 이 출력하는 두 값은 무엇일까요?',
         '`$(( ))` 의 나눗셈은 정수 나눗셈이고, 소수 부분을 버립니다. 음수일 때 버리는 방향과 나머지의 부호를 따져 보세요.',
         ['`-4 2` — 내림한 몫, 나머지는 항상 0 이상이다', '`-3 -1` — 0 쪽으로 버린 몫, 나머지는 부호 따름', '`-3 2` — 0 쪽으로 버린 몫, 나머지는 0 이상임', '`-4 -1` — 내림한 몫, 나머지는 -7 의 부호를 따른다'], 1,
         '쉘의 정수 나눗셈은 소수 부분을 **0 쪽으로 버리므로** `-7 / 2` 는 -3 이고, `%` 의 결과는 나누어지는 수의 부호를 따라서 `-7 % 3` 은 -1 입니다(`-7 / 3` 의 몫 -2 와 나머지 -1 로 -2 × 3 + -1 = -7). 파이썬처럼 내림 나눗셈과 0 이상인 나머지를 기대하고 `%` 로 "0~N-1 사이 값"을 만들려 하면 음수에서 틀립니다. 필요하면 `$(( (x % n + n) % n ))` 로 보정합니다.')

# 10 fill
b.fill('신호 이름으로 종료 코드 계산하기', '쉘에서는 신호로 죽은 프로세스의 종료 코드가 **128 + 신호 번호**입니다. 번호를 손으로 외우지 않고, 신호 `USR1` 로 죽었을 때의 종료 코드를 쉘이 계산하게 하려고 합니다. 빈칸을 채우세요.\n\n`echo $(( 128 + $(kill -l {0}) ))`',
       '`kill -l` 은 신호의 번호와 이름을 서로 바꿔 줍니다. 직접 실행해서 무엇을 넣으면 무엇이 나오는지 확인해 보세요.',
       'echo $(( 128 + $(kill -l {0}) ))', ['USR1', '10', '$?', 'SIG'], [0],
       '`kill -l USR1` 은 번호 `10` 을 출력하므로 `128 + 10` 으로 138 이 됩니다. 반대로 `kill -l 10` 은 이름(`USR1`)을 출력해서 `128 + USR1` 이 되고, 산술 안의 글자는 값이 없는 변수로 읽혀 0 이 되므로 결과가 128 로 틀립니다. `$?` 도 `10` 과 같은 계열의 오답입니다. 직전 종료 코드(예: 0)를 `kill -l` 이 이름(`EXIT`)으로 바꿔 `128 + EXIT` 가 되고 역시 128 로 틀립니다. `SIG` 는 없는 신호 이름이라 `kill -l` 이 오류를 냅니다. bash 의 `kill -l` 은 번호 → 이름, 이름 → 번호를 모두 풀어 줍니다.')

# 11 order
b.order('바뀐 설정만 반영하고 reload 는 한 번만 하는 순서', '설정 배포 스크립트가 "내용이 달라진 파일만 복사하고, 하나라도 바뀌었으면 reload 를 한 번만" 하도록 하려고 합니다. 아래 다섯 단계를 **스크립트가 실행하는 순서대로** 놓으세요. 카운터는 첫 비교 전에 준비해 두고, reload 는 파일마다가 아니라 한 번만 합니다.',
        '바뀐 개수를 세어 두었다가 마지막에 한꺼번에 판단하는 구조입니다. 카운터가 필요한 시점부터 생각해 보세요.',
        ['다 돌았으면 바뀐 개수가 0 보다 큰지 판단한다', '바뀐 개수를 담을 카운터를 0 으로 만든다', '원본 파일을 하나씩 대상 파일과 내용 비교한다', '바뀐 개수가 0 보다 크면 reload 를 한 번 실행한다', '내용이 다르거나 대상에 없으면 복사하고 카운터를 1 늘린다'], [1, 2, 4, 0, 3],
        '순서는 카운터 0 으로 초기화 → 파일마다 비교 → 다르면 복사하고 카운터 증가 → 반복이 끝난 뒤 카운터 판단 → 0 보다 크면 reload 한 번입니다. 카운터를 반복 안에서 0 으로 만들면 매번 지워지고, reload 를 반복 안에 두면 파일 수만큼 다시 읽게 됩니다. 판단을 반복이 끝나기 전에 하면 아직 안 본 파일의 변경을 놓칩니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/srv/lab/deploy_conf.sh', runs=['bash /srv/lab/deploy_conf.sh /srv/lab/new /srv/lab/live', 'cat /srv/lab/reload.log', 'bash /srv/lab/deploy_conf.sh /srv/lab/new /srv/lab/live', 'cat /srv/lab/reload.log'], end='두 번째 실행에서는 바뀐 것이 없어 reload 가 늘지 않는다. 설정 관리 도구의 handler 가 같은 방식이다', code=r'''
#!/bin/bash
src=$1; dest=$2
changed=0
for f in "$src"/*.conf; do
  [ -f "$f" ] || continue
  name=$(basename "$f")
  #[ 대상의 같은 이름 파일과 내용이 다르거나 대상에 없으면(cmp -s 가 실패하면) 복사하고 changed=1 로 한다
  #> cmp -s 는 내용만 견준다. 수정 시각은 내용과 상관없이 바뀔 수 있어 믿을 수 없다
  if ! cmp -s "$f" "$dest/$name"; then
    cp "$f" "$dest/$name"
    changed=1
  fi
  #]
done
#[ 하나라도 바뀌었으면 /srv/lab/reload.sh 를 한 번 실행한다
#> 반복문 안에서 부르면 파일마다 reload 가 돈다. 표시만 해 두고 끝난 뒤에 한 번 부른다
if [ "$changed" = 1 ]; then /srv/lab/reload.sh; fi
#]
exit 0
'''),
})

if __name__ == '__main__':
    preview(b)
