import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1406: 리눅스 단원 55(쉘 스크립트와 작업 제어) 실습 — 함수의 출력·종료 코드·인자와 백그라운드 자식 다루기. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 빈틈 채우기(코디네이터 배정 1406·1407).
# 비교한 세트: 단원 55 전체(퀴즈 201·279·204·280·207·281·210·282·213·283, 실습 479·649·660·677·692·710·723·739·770·807 의 문제 제목·설명),
#   리눅스 분야 실습 제목 전체(/tmp/fill/linux_titles_1400.txt, 1,037줄)를 "함수·wait·trap·백그라운드·local·$( )·표준 오류" 로 grep,
#   특히 641:8(동시에 돌리고 모두 기다리기), 698:6(local x=$(cmd) 가 실패를 가림), 710:6($( ) 로 부르면 멈추는 시작 스크립트), 739:7($( ) 안의 exit),
#   660:8(함수가 호출자 변수를 덮어씀), 723:2(감싼 함수 재귀)·723:4(중단 때 임시 파일 정리), 807:2(파이프 뒤 & 와 wait), 678:3·7(STOP/CONT).
#   그래서 local 이 $? 를 가리는 문제와 $( ) 가 자식 때문에 멈추는 문제는 넣지 않았다.
# 겹치지 않게 고른 것:
#   1 함수의 진행 문구가 $( ) 결과에 섞인다 → 로그 함수를 표준 오류로. (함수 출력 = 결과 값이라는 규약. 기존 세트에 없음)
#   2 echo yes/no 로 답하는 점검 함수를 if 에 넣으면 늘 참 → return 0/1 로 알리기. (689:3 은 [ $n > 5 ] 비교 오류라 다른 원인)
#   3 함수 안의 $1·$2 는 함수 인자라 스크립트 인자가 아니다 → 인자를 넘겨 부르기, 여러 낱말 메시지를 "$*" 로. (479 는 스크립트 "$@"·shift)
#   4 오래 도는 도우미를 띄운 스크립트의 맨몸 wait 가 도우미까지 기다려 끝나지 않는다 → 작업 PID 만 기다리고 도우미는 끝낸다. (641:8 은 도우미 없는 기본형)
#   5 set -e 로 중간에 끝나거나 TERM 으로 끊기면 끝에 있는 kill 이 돌지 않아 도우미가 남는다 → trap EXIT. (723:4 는 중단 때 처리 개수·임시 파일, 710:2 는 TERM 전달)
# 샌드박스 linux(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, GNU date(%N)·pgrep·timeout 있음. 학습자는 root.
#   채점은 dash. 학습자가 고칠 스크립트만 bash 로 돌리고, 입력 파일·도우미 스크립트(fetch·progress·heartbeat·dump)는 채점이 매번 새로 써서 무작위 값으로 시험한다.
#   프로세스 찾기·정리는 '^[^ ]*bash [^ ]*[h]eartbeat\.sh' 처럼 bash 로 도는 그 스크립트만 고르고 괄호로 채점 셸 자신을 피한다(편집기에 연 파일은 건드리지 않음).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def up(d, files, extra=''):
    D = f'/srv/lab/{d}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))


RND = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '

b = SetBuilder(1406, '함수와 백그라운드 자식 손연습: 결과에 섞인 진행 문구, 늘 참인 점검 함수, 스크립트 인자가 아닌 $1, 끝나지 않는 wait, 남겨진 도우미',
               '운영 스크립트에서 자주 깨지는 함수와 백그라운드 작업을 직접 고칩니다. 함수의 출력과 진행 문구를 나누고, 점검 함수는 종료 코드로 답하게 하고, '
               '함수에 인자를 제대로 넘기고, 도우미가 떠 있는 스크립트에서 작업만 기다리고, 어떻게 끝나든 도우미를 정리합니다.',
               'linux', '리눅스', 55, 127, '🧰',
               [{"title": "Bash Reference Manual: Shell Functions", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Functions.html"},
                {"title": "Bash Reference Manual: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"},
                {"title": "Bash Reference Manual: Bourne Shell Builtins (trap, return)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html"}], 1406)
b.use_case = '함수 결과와 로그를 나누고, 점검 함수를 if 에 바로 쓰고, 도우미를 띄운 배치 스크립트가 제때 끝나고 뒷정리까지 하게 만들 수 있어요.'

# ---------------------------------------------------------------- 1 함수 결과에 섞인 진행 문구
D1 = '/srv/lab/fn1'
REL1 = '''#!/bin/bash
# 사용: release.sh
#   versions.txt 의 맨 아래 줄(가장 새 버전)로 releases/버전 폴더를 만들고, deployed.txt 에 버전을 적는다.
D=/srv/lab/fn1

log() {
  echo "[$(date +%T)] $*"
}

latest_version() {
  log "버전 목록 읽는 중: $D/versions.txt"
  tail -n 1 "$D/versions.txt"
}

ver=$(latest_version)
log "배포할 버전: $ver"
mkdir -p "$D/releases/$ver"
echo "$ver" > "$D/deployed.txt"
echo "deployed $ver"
'''
S1 = up('fn1', [('release.sh', REL1)], f"printf '1.8.2\\n1.9.0\\n2.0.1\\n' > {D1}/versions.txt")
P1 = (f'D={D1}; ' + RND + 'v=2.$((r % 40 + 1)).$((r / 40 % 90)); printf "1.9.0\\n2.0.1\\n%s\\n" $v > $D/versions.txt; '
      'rm -rf $D/releases $D/deployed.txt; timeout 10 bash $D/release.sh > /tmp/.f1o 2> /tmp/.f1e; rc=$?; ')
SOL1 = f'''bash {D1}/release.sh; cat {D1}/deployed.txt
sed -i '/^log()/,/^}}/ s/\\$\\*"$/$*" >\\&2/' {D1}/release.sh
rm -rf {D1}/releases {D1}/deployed.txt
bash {D1}/release.sh; cat {D1}/deployed.txt

# $( ) 는 함수가 표준 출력에 낸 것을 모두 받는다. 진행 문구도 표준 출력으로 나가면 결과 값에 섞인다
# 진행 문구는 사람에게 보이는 것이라 표준 오류(>&2)로 보내고, 표준 출력에는 결과 값만 남긴다'''
b.nt('함수가 돌려준 버전에 진행 문구가 섞여 들어간다',
     f'`{D1}/release.sh` 는 `versions.txt` 의 맨 아래 줄(가장 새 버전)을 골라 `releases/버전` 폴더를 만들고 `deployed.txt` 에 버전을 적는 배포 스크립트입니다. '
     '그런데 실행해 보면 `deployed.txt` 에 버전 말고 `[시각] 버전 목록 읽는 중: ...` 같은 줄이 함께 들어가고, `releases` 아래에는 이상한 이름의 폴더가 생깁니다.\n\n'
     f'- 시험: `bash {D1}/release.sh` 를 돌린 뒤 `cat {D1}/deployed.txt`\n\n'
     '`release.sh` 를 고쳐 다음을 지키세요.\n'
     '- `deployed.txt` 에는 **버전 한 줄만** 들어가고, `releases` 아래에는 그 버전 이름의 폴더 하나만 생깁니다.\n'
     '- `log` 가 찍는 진행 문구(`버전 목록 읽는 중: ...`, `배포할 버전: ...`)는 **지우지 말고 표준 오류**로 나오게 합니다.\n'
     '- 표준 출력에는 지금처럼 마지막 결과 한 줄 `deployed 버전` 만 나옵니다.\n\n'
     '채점은 `versions.txt` 를 다른 버전으로 바꿔 두고 스크립트를 실행합니다.',
     '`ver=$(latest_version)` 은 함수가 **표준 출력**에 쓴 모든 줄을 받습니다. 함수 안에서 부르는 `log` 의 출력도 여기에 들어갑니다. '
     '사람에게 보여 줄 문구를 어디로 보내야 결과 값과 갈라지는지 생각해 보세요(리다이렉트 하나면 됩니다).',
     SOL1, S1,
     [chk('기록된 배포 버전과 만든 폴더가 버전 하나뿐이다',
          P1 + '[ $rc = 0 ] && [ "$(cat $D/deployed.txt)" = "$v" ] && [ -d "$D/releases/$v" ] && [ "$(ls -A $D/releases | wc -l)" = 1 ]'),
      chk('진행 문구는 그대로 남아 표준 오류로 나온다',
          P1 + 'grep -q "버전 목록 읽는 중" /tmp/.f1e && grep -q "배포할 버전: $v\\$" /tmp/.f1e && ! grep -q "버전 목록" /tmp/.f1o'),
      chk('표준 출력은 결과 한 줄이다',
          P1 + '[ "$(cat /tmp/.f1o)" = "deployed $v" ]')])

# ---------------------------------------------------------------- 2 늘 참인 점검 함수
D2 = '/srv/lab/fn2'
LIB2 = '''# 서버 점검 함수 모음. check_all.sh 와 다른 스크립트들이 source 로 읽어 쓴다.
STATUS_DIR=/srv/lab/fn2/status

# is_up 이름: 상태 파일 STATUS_DIR/이름 에 ok 한 단어만 적혀 있으면 살아 있는 서버
is_up() {
  if grep -qx ok "$STATUS_DIR/$1" 2>/dev/null; then
    echo yes
  else
    echo no
  fi
}
'''
CHK2 = '''#!/bin/bash
# 사용: check_all.sh
#   hosts.txt 의 서버를 차례로 점검해 "UP 이름" 또는 "DOWN 이름" 을 찍고, 죽은 서버는 down.txt 에 모은다.
D=/srv/lab/fn2
. "$D/lib.sh"

: > "$D/down.txt"
while read -r h; do
  if is_up "$h"; then
    echo "UP $h"
  else
    echo "DOWN $h"
    echo "$h" >> "$D/down.txt"
  fi
done < "$D/hosts.txt"
'''
S2 = up('fn2', [('lib.sh', LIB2), ('check_all.sh', CHK2)],
        f"mkdir -p {D2}/status; printf 'web1\\nweb2\\ndb1\\n' > {D2}/hosts.txt; echo ok > {D2}/status/web1; echo fail > {D2}/status/web2")
# 서버 6대: k=1 은 살아 있음, k=2 는 상태 파일 없음, k=3 은 "okay", 나머지는 무작위로 ok/fail
P2 = (f'D={D2}; ' + RND + 'rm -rf $D/status; mkdir -p $D/status; : > $D/hosts.txt; : > /tmp/.f2x; : > /tmp/.f2d; '
      'for k in 1 2 3 4 5 6; do h=srv$k-$(( (r >> k) % 900 + 100 )); echo $h >> $D/hosts.txt; '
      'if [ $k = 1 ] || { [ $k -gt 3 ] && [ $(( (r >> (k + 8)) & 1 )) = 1 ]; }; then echo ok > $D/status/$h; echo "UP $h" >> /tmp/.f2x; '
      'else [ $k = 2 ] || { [ $k = 3 ] && echo okay > $D/status/$h; } || echo fail > $D/status/$h; echo "DOWN $h" >> /tmp/.f2x; echo $h >> /tmp/.f2d; fi; done; ')
SOL2 = f'''bash {D2}/check_all.sh
sed -i 's/echo yes/return 0/; s/echo no/return 1/' {D2}/lib.sh
bash {D2}/check_all.sh; cat {D2}/down.txt

# if 는 뒤 명령의 출력이 아니라 종료 코드를 본다. echo no 도 성공(0)으로 끝나니 is_up 은 늘 참이었다
# 점검 함수는 return 0(참)·return 1(거짓)으로 답하게 하면 if is_up "$h" 처럼 바로 쓸 수 있다
# 함수의 마지막 명령의 종료 코드가 함수의 종료 코드이므로 is_up() {{ grep -qx ok "$STATUS_DIR/$1" 2>/dev/null; }} 한 줄로 줄여도 된다'''
b.nt('죽은 서버도 UP 으로 나오는 점검 함수',
     f'`{D2}/check_all.sh` 는 `{D2}/lib.sh` 의 `is_up` 함수로 `hosts.txt` 의 서버를 점검합니다. 상태 파일 `status/이름` 에 `ok` 한 단어만 있으면 살아 있는 서버입니다. '
     '그런데 상태가 `fail` 인 서버도, 상태 파일이 아예 없는 서버도 모두 `UP` 으로 나오고 `down.txt` 는 늘 비어 있습니다.\n\n'
     f'- 시험: `bash {D2}/check_all.sh` 와 `ls {D2}/status; cat {D2}/status/*`\n\n'
     '`is_up` 은 다른 스크립트들도 `if is_up 이름; then ...` 꼴로 쓰고 있어서, 부르는 쪽이 아니라 **`lib.sh` 의 `is_up` 을 고쳐야** 합니다.\n'
     '- `is_up 이름` 은 살아 있으면 종료 코드 0, 아니면 0 이 아닌 코드로 끝나고, **아무것도 출력하지 않습니다**.\n'
     '- 그 결과 `check_all.sh` 가 서버마다 `UP 이름`/`DOWN 이름` 을 바르게 찍고, `down.txt` 에 죽은 서버만 순서대로 남습니다.\n\n'
     '채점은 서버 목록과 상태 파일을 새로 만들고, `lib.sh` 를 읽어 `is_up` 을 직접 불러 보기도 합니다.',
     '`if 명령; then` 의 `if` 는 명령이 **무엇을 찍었는지** 보지 않고 **어떻게 끝났는지**(종료 코드)만 봅니다. `echo no` 는 어떻게 끝날까요? '
     '함수가 종료 코드를 정해 끝내는 내장 명령을 찾아보세요.',
     SOL2, S2,
     [chk('is_up 이 아무것도 찍지 않고 종료 코드로 답한다',
          P2 + 'while read -r st h; do o=$(bash -c ". $D/lib.sh; is_up \\"\\$1\\"" x "$h" 2>&1); rc=$?; [ -z "$o" ] || exit 1; '
               'if [ $st = UP ]; then [ $rc = 0 ] || exit 1; else [ $rc != 0 ] || exit 1; fi; done < /tmp/.f2x'),
      chk('check_all.sh 의 UP/DOWN 목록과 down.txt 가 맞다',
          P2 + 'timeout 10 bash $D/check_all.sh > /tmp/.f2o 2>/dev/null && cmp -s /tmp/.f2o /tmp/.f2x && cmp -s $D/down.txt /tmp/.f2d')])

# ---------------------------------------------------------------- 3 함수 안의 $1
D3 = '/srv/lab/fn3'
NOTI3 = '''#!/bin/bash
# 사용: notify.sh 채널 메시지...
#   채널(ops·dev·alerts 중 하나)과 메시지를 받아 sent.log 에 "[채널] 메시지" 한 줄로 남긴다(실제로는 메신저로 보내는 자리).
D=/srv/lab/fn3

usage() {
  echo "usage: notify.sh CHANNEL MESSAGE..." >&2
  exit 2
}

valid_channel() {
  case "$1" in
    ops|dev|alerts) return 0 ;;
    *) return 1 ;;
  esac
}

send() {
  echo "[$1] $2" >> "$D/sent.log"
}

[ $# -ge 2 ] || usage
valid_channel || { echo "unknown channel: $1" >&2; exit 1; }
send
echo "sent to $1"
'''
S3 = up('fn3', [('notify.sh', NOTI3)], f": > {D3}/sent.log")
P3 = f'D={D3}; ' + RND + 'm="d$r"; echo "$m" > $D/sent.log; n(){ timeout 5 bash $D/notify.sh "$@" > /dev/null 2>&1; }; '
SOL3 = f'''bash {D3}/notify.sh ops disk 91% full; echo $?; cat {D3}/sent.log
sed -i 's/^valid_channel || /valid_channel "$1" || /; s/^send$/ch=$1; shift; send "$ch" "$*"/; s/^echo "sent to \\$1"$/echo "sent to $ch"/' {D3}/notify.sh
bash {D3}/notify.sh ops disk 91% full; bash {D3}/notify.sh dev "two  spaces"; cat {D3}/sent.log
bash {D3}/notify.sh sales hi; echo $?

# 함수 안의 $1·$2·$* 는 그 함수를 부를 때 준 인자다. 아무것도 넘기지 않고 부르면 비어 있다
# 그래서 valid_channel 은 빈 값을 검사해 늘 실패했고, send 는 빈 [] 를 남길 뻔했다. 쓸 값은 부를 때 넘긴다
# 메시지는 여러 낱말로 들어오므로 채널을 shift 로 떼고 "$*"(남은 인자를 공백 하나로 이은 문자열)로 넘긴다'''
b.nt('함수 안의 $1 이 스크립트 인자가 아니라서 알림이 나가지 않는다',
     f'`{D3}/notify.sh 채널 메시지...` 는 채널(`ops`, `dev`, `alerts` 중 하나)과 메시지를 받아 `{D3}/sent.log` 에 `[채널] 메시지` 한 줄을 남기는 알림 스크립트입니다. '
     '그런데 맞는 채널을 줘도 늘 `unknown channel` 로 실패합니다.\n\n'
     f'- 시험: `bash {D3}/notify.sh ops disk 91% full` 과 `cat {D3}/sent.log`\n\n'
     '`notify.sh` 를 고쳐 다음을 지키세요. 함수 `valid_channel`·`send` 는 남겨 두고 씁니다.\n'
     '- `bash notify.sh ops disk 91% full` → `sent.log` 끝에 `[ops] disk 91% full` 한 줄이 붙고 종료 코드 0.\n'
     '- 메시지는 둘째 인자부터 **전부**이고, 인자를 공백 하나로 이어 붙입니다. 따옴표로 묶은 인자 안의 공백은 그대로 둡니다(`"a  b"` → `a  b`).\n'
     '- 모르는 채널이면 지금처럼 종료 코드 1, 인자가 둘보다 적으면 종료 코드 2 이고, 두 경우 모두 `sent.log` 에 아무것도 남기지 않습니다.',
     '함수 안에서 `$1`, `$2` 는 **그 함수를 부를 때 넘긴 인자**입니다. `valid_channel` 과 `send` 를 부르는 줄에 무엇이 넘어가고 있는지 보세요. '
     '첫 인자를 떼어 낸 뒤 남은 인자를 한 문자열로 잇는 방법은 `shift` 와 `"$*"` 입니다.',
     SOL3, S3,
     [chk('맞는 채널이면 여러 낱말 메시지가 한 줄로 남는다',
          P3 + 'c=$(echo ops dev alerts | cut -d" " -f$((r % 3 + 1))); n "$c" disk "$((r % 50 + 50))%" full "*" && n dev "x$r  y" && '
               '[ "$(cat $D/sent.log)" = "$(printf "%s\\n[%s] disk %s%% full *\\n[dev] x%s  y" "$m" "$c" "$((r % 50 + 50))" "$r")" ]'),
      chk('모르는 채널은 종료 코드 1, 인자가 모자라면 2 이고 아무것도 남기지 않는다',
          P3 + 'n sales$r hi; [ $? = 1 ] || exit 1; n ops; [ $? = 2 ] || exit 1; n; [ $? = 2 ] || exit 1; [ "$(cat $D/sent.log)" = "$m" ]')])

# ---------------------------------------------------------------- 4 도우미까지 기다리는 wait
D4 = '/srv/lab/fn4'
FETCH4 = '''#!/bin/bash
# 지역 하나의 자료를 받아 오는 척한다. 걸리는 시간은 지역마다 다르다(delay/지역, 없으면 1초). 고치지 않는다.
sleep "$(cat /srv/lab/fn4/delay/$1 2>/dev/null || echo 1)"
echo "data for $1"
'''
PROG4 = '''#!/bin/bash
# 진행 상황을 매초 progress.log 에 적는 도우미. 고치지 않는다.
while :; do
  echo "$(date +%T) $(ls /srv/lab/fn4/out 2>/dev/null | wc -l) files" >> /srv/lab/fn4/progress.log
  sleep 1
done
'''
FALL4 = '''#!/bin/bash
# 사용: fetch_all.sh
#   regions.txt 의 지역마다 fetch.sh 를 동시에 돌려 out/지역.txt 를 만들고, 모두 끝나면 "all fetched" 를 찍는다.
D=/srv/lab/fn4
mkdir -p "$D/out"

# 진행 상황을 보여 주는 도우미
"$D/progress.sh" &

for r in $(cat "$D/regions.txt"); do
  "$D/fetch.sh" "$r" > "$D/out/$r.txt" &
done

wait
echo "all fetched"
'''
K4 = "pkill -f '^[^ ]*bash [^ ]*[p]rogress\\.sh' 2>/dev/null; "
S4 = K4 + up('fn4', [('fetch.sh', FETCH4), ('progress.sh', PROG4), ('fetch_all.sh', FALL4)], f"printf 'seoul\\nbusan\\njeju\\nulsan\\n' > {D4}/regions.txt; mkdir -p {D4}/delay; echo 2 > {D4}/delay/seoul")
P4 = lambda lo: (K4 + f'D={D4}; ' + put(f'{D4}/fetch.sh', FETCH4) + '; ' + put(f'{D4}/progress.sh', PROG4) + f'; chmod +x {D4}/fetch.sh {D4}/progress.sh; ' + RND
      + 'rm -rf $D/out $D/progress.log $D/delay; mkdir -p $D/delay; : > $D/regions.txt; for k in 1 2 3 4; do echo z$k-$(( (r >> k) % 900 + 100 )) >> $D/regions.txt; done; '
      # 첫 지역이 가장 늦다(lo~lo+0.8초, 매번 다름). 마지막 작업만 기다리거나 고정 시간만큼 자면 첫 지역을 놓치거나 늦게 끝난다
      'sl=$(( r % 800 + ' + lo + ' )); echo "$((sl / 1000)).$(printf %03d $((sl % 1000)))" > $D/delay/$(head -1 $D/regions.txt); '
      't0=$(date +%s%N); timeout 8 bash $D/fetch_all.sh > /tmp/.f4o 2>/dev/null; rc=$?; t1=$(date +%s%N); ms=$(( (t1 - t0) / 1000000 )); sleep 0.3; ')
SOL4 = f'''timeout 5 bash {D4}/fetch_all.sh; echo "exit=$?"
pkill -f '^[^ ]*bash [^ ]*[p]rogress\\.sh'
cat > {D4}/fetch_all.sh <<'EOF'
#!/bin/bash
D=/srv/lab/fn4
mkdir -p "$D/out"

"$D/progress.sh" &
prog=$!

pids=""
for r in $(cat "$D/regions.txt"); do
  "$D/fetch.sh" "$r" > "$D/out/$r.txt" &
  pids="$pids $!"
done

wait $pids
kill "$prog"
echo "all fetched"
EOF
time bash {D4}/fetch_all.sh

# 인자 없는 wait 는 이 셸이 띄운 백그라운드 작업 전부를 기다린다. 끝나지 않는 도우미(progress.sh)도 거기 들어 있어 영원히 기다렸다
# 작업마다 $! 를 모아 그 PID 만 기다리고, 일이 끝나면 도우미는 직접 끝낸다'''
b.nt('병렬 작업은 다 끝났는데 스크립트가 끝나지 않는다',
     f'`{D4}/fetch_all.sh` 는 `regions.txt` 의 지역마다 `fetch.sh`(지역마다 1~4초쯤 걸림)를 **동시에** 돌려 `out/지역.txt` 를 만들고, 모두 끝나면 `all fetched` 를 찍습니다. '
     '도는 동안에는 도우미 `progress.sh` 가 진행 상황을 `progress.log` 에 적습니다. '
     '그런데 `out` 의 파일은 몇 초 만에 다 생기는데 스크립트는 끝나지 않고, `all fetched` 도 찍히지 않습니다.\n\n'
     f'- 시험: `timeout 5 bash {D4}/fetch_all.sh; echo $?` (5초 뒤 끊기면 124). 시험 뒤 남은 도우미는 `pkill -f progress.sh` 로 끄세요.\n\n'
     '`fetch_all.sh` 를 고쳐 다음을 지키세요. `fetch.sh`·`progress.sh` 는 고치지 않습니다(채점이 원래 내용으로 다시 씁니다).\n'
     '- 지역 작업은 지금처럼 **동시에** 돌아, 가장 오래 걸리는 지역이 끝나면 곧바로(1초 안에) 끝납니다. 채점은 지역마다 걸리는 시간을 바꿔 가며 잽니다.\n'
     '- 지역 작업이 **모두 끝난 뒤** 마지막 줄로 `all fetched` 를 찍고 종료 코드 0 으로 끝납니다.\n'
     '- 도우미 `progress.sh` 는 지금처럼 띄워 `progress.log` 를 남기되, 스크립트가 끝난 뒤에는 **남아 있지 않아야** 합니다.',
     '인자 없이 부른 `wait` 는 이 스크립트가 뒤로 띄운 **모든** 작업을 기다립니다. 그 안에 끝나지 않는 것이 하나 있습니다. '
     '띄운 직후의 `$!` 를 모아 두면 기다릴 것과 끝낼 것을 나눌 수 있습니다.',
     SOL4, S4,
     [chk('지역 작업이 모두 끝난 뒤 all fetched 로 끝난다',
          P4('1200') + '[ $rc = 0 ] && [ "$(tail -n 1 /tmp/.f4o)" = "all fetched" ] && '
               'for x in $(cat $D/regions.txt); do [ "$(cat $D/out/$x.txt)" = "data for $x" ] || exit 1; done'),
      chk('지역 작업은 동시에 돌고, 가장 느린 지역이 끝나면 곧 끝난다',
          # 느린 지역 1.2~2.0초 한 번, 3.0~3.8초 한 번. 어떤 고정 sleep 도 두 번 다 맞출 수 없다
          P4('1200') + '[ $rc = 0 ] && [ $ms -ge $sl ] && [ $ms -lt $((sl + 1000)) ] || exit 1; '
          + P4('3000') + '[ $rc = 0 ] && [ $ms -ge $sl ] && [ $ms -lt $((sl + 1000)) ]'),
      chk('도우미는 진행 기록을 남기고 스크립트와 함께 끝난다',
          P4('1200') + '[ $rc = 0 ] && grep -q files $D/progress.log && ! pgrep -f "^[^ ]*bash [^ ]*[p]rogress\\.sh" > /dev/null')])

# ---------------------------------------------------------------- 5 남겨진 heartbeat 도우미
D5 = '/srv/lab/fn5'
HB5 = '''#!/bin/bash
# 감시 서버에 "백업 중" 을 알리는 도우미. 매초 heartbeat 파일에 시각을 적는다. 고치지 않는다.
while :; do
  date +%s > /srv/lab/fn5/heartbeat
  sleep 1
done
'''
DUMP5 = '''#!/bin/bash
# 이름 하나의 백업을 표준 출력으로 낸다. 고치지 않는다.
case "$1" in
  bad*) echo "dump failed: $1" >&2; exit 3 ;;
  slow*) exec sleep 31 ;;
  *) echo "dump of $1" ;;
esac
'''
BK5 = '''#!/bin/bash
# 사용: backup.sh 이름...
#   이름마다 dump.sh 로 백업을 떠서 out/이름.bak 에 저장한다. 하나라도 실패하면 거기서 멈춘다(set -e).
#   도는 동안 heartbeat.sh 가 매초 heartbeat 파일을 갱신해 감시 서버에 "백업 중" 을 알린다.
set -e
D=/srv/lab/fn5
mkdir -p "$D/out"

"$D/heartbeat.sh" &

for n in "$@"; do
  "$D/dump.sh" "$n" > "$D/out/$n.bak"
  echo "backed up $n"
done

kill $!
echo "backup done"
'''
K5 = "pkill -f '^[^ ]*bash [^ ]*[h]eartbeat\\.sh' 2>/dev/null; pkill -f '^sleep 31$' 2>/dev/null; "
S5 = K5 + up('fn5', [('heartbeat.sh', HB5), ('dump.sh', DUMP5), ('backup.sh', BK5)])
P5 = (K5 + f'D={D5}; ' + put(f'{D5}/heartbeat.sh', HB5) + '; ' + put(f'{D5}/dump.sh', DUMP5) + f'; chmod +x {D5}/heartbeat.sh {D5}/dump.sh; ' + RND
      + 'rm -rf $D/out; mkdir -p $D/out; a=a$((r % 1000)); c=c$((r / 1000 % 1000)); '
      'alive(){ pgrep -f "^[^ ]*bash [^ ]*[h]eartbeat\\.sh" > /dev/null; }; ')
SOL5 = f'''bash {D5}/backup.sh db1 bad1 db2; echo "exit=$?"; sleep 2; pgrep -af heartbeat
pkill -f '^[^ ]*bash [^ ]*[h]eartbeat\\.sh'
cat > {D5}/backup.sh <<'EOF'
#!/bin/bash
set -e
D=/srv/lab/fn5
mkdir -p "$D/out"

"$D/heartbeat.sh" &
hb=$!
trap 'kill "$hb" 2>/dev/null' EXIT

for n in "$@"; do
  "$D/dump.sh" "$n" > "$D/out/$n.bak"
  echo "backed up $n"
done

echo "backup done"
EOF
bash {D5}/backup.sh db1 bad1 db2; echo "exit=$?"; sleep 1; pgrep -af heartbeat || echo "no heartbeat left"

# 맨 끝의 kill 은 끝까지 갔을 때만 돈다. set -e 로 중간에 끝나거나 TERM 으로 끊기면 도우미가 남아 감시 서버는 계속 "백업 중" 으로 본다
# trap ... EXIT 는 정상 종료·set -e 로 인한 종료·TERM 같은 신호로 인한 종료 모두에서 돈다. 도우미 PID 는 띄운 직후의 $! 로 따로 잡아 둔다
# trap '...' TERM 을 따로 걸었다면, 그 trap 은 지금 돌고 있는 포그라운드 명령(여기서는 dump.sh)이 끝난 뒤에 돈다'''
b.nt('백업이 실패하거나 끊겨도 heartbeat 도우미가 계속 돈다',
     f'`{D5}/backup.sh 이름...` 은 이름마다 `dump.sh` 로 백업을 떠서 `out/이름.bak` 에 저장하고, 도는 동안 도우미 `heartbeat.sh` 로 감시 서버에 "백업 중" 을 알립니다. '
     '하나라도 실패하면 `set -e` 로 거기서 멈춥니다. 그런데 백업이 실패한 밤이나 운영자가 TERM 으로 끊은 밤에는 heartbeat 가 아침까지 돌아, '
     '감시 서버가 계속 "백업 중" 으로 보고 경보를 내지 않았습니다.\n\n'
     f'- 시험: `bash {D5}/backup.sh db1 bad1 db2; echo $?` 뒤 `pgrep -af heartbeat` (이름이 `bad` 로 시작하면 실패, `slow` 로 시작하면 31초 걸립니다)\n\n'
     '`backup.sh` 를 고쳐 다음을 지키세요. `heartbeat.sh`·`dump.sh` 는 고치지 않습니다(채점이 원래 내용으로 다시 씁니다).\n'
     '- 백업이 도는 동안에는 지금처럼 heartbeat 도우미가 돌고 있습니다.\n'
     '- 모두 성공하면 지금처럼 종료 코드 0, 중간에 실패하면 거기서 멈추고 0 이 아닌 코드로 끝납니다(실패 뒤의 이름은 백업하지 않음).\n'
     '- 성공·중간 실패·TERM 신호로 끝난 경우 **모두**, 스크립트가 끝나면 heartbeat 도우미가 남아 있지 않습니다.',
     '맨 끝의 `kill` 은 스크립트가 **끝까지 갔을 때만** 돕니다. 어떻게 끝나든 셸이 끝날 때 한 번 실행되는 자리를 `trap` 으로 만들 수 있습니다. '
     '그 자리에서 죽일 PID 는 도우미를 띄운 직후 따로 담아 두세요.',
     SOL5, S5,
     [chk('모두 성공하면 백업을 만들고 0 으로 끝나며 도우미가 남지 않는다',
          P5 + 'timeout 10 bash $D/backup.sh $a $c > /dev/null 2>&1; rc=$?; sleep 0.5; '
               '[ $rc = 0 ] && [ "$(cat $D/out/$a.bak)" = "dump of $a" ] && [ "$(cat $D/out/$c.bak)" = "dump of $c" ] && ! alive'),
      chk('중간에 실패하면 거기서 멈추고 0 이 아닌 코드로 끝나며 도우미가 남지 않는다',
          P5 + 'timeout 10 bash $D/backup.sh $a bad$r $c > /dev/null 2>&1; rc=$?; sleep 0.5; '
               '[ $rc != 0 ] && [ $rc != 124 ] && [ -s $D/out/$a.bak ] && [ ! -e $D/out/$c.bak ] && ! alive'),
      chk('도는 동안 도우미가 돌고, TERM 으로 끊기면 도우미도 함께 끝난다',
          P5 + 'bash $D/backup.sh $a slow$r > /dev/null 2>&1 & p=$!; i=0; until alive && [ -s $D/out/$a.bak ]; do i=$((i + 1)); [ $i -gt 20 ] && { kill $p; exit 1; }; sleep 0.1; done; '
               'sleep 0.5; alive || { kill $p; exit 1; }; kill -TERM $p; sleep 0.2; pkill -f "^sleep 31$"; i=0; '
               'while [ -d /proc/$p ] && [ "$(cut -d" " -f3 /proc/$p/stat 2>/dev/null)" != Z ]; do i=$((i + 1)); [ $i -gt 30 ] && { kill -9 $p; break; }; sleep 0.1; done; '
               'sleep 0.5; pkill -f "^sleep 31$"; [ $i -le 30 ] && ! alive')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 인자 없는 wait 는 진행 표시 도우미까지 기다린다. 도우미의 PID 를 따로 적어 두고, 내려받기 작업만 기다린 뒤 도우미를 끈다
```edit /srv/lab/fn4/fetch_all.sh
 "$D/progress.sh" &
+prog=$!
 
+pids=""
 for r in $(cat "$D/regions.txt"); do
   "$D/fetch.sh" "$r" > "$D/out/$r.txt" &
+  pids="$pids $!"
 done
 
-wait
+wait $pids
+kill "$prog"
 echo "all fetched"
```

time bash /srv/lab/fn4/fetch_all.sh

# $! 는 방금 뒤에서 띄운 작업의 PID 다. 끝나지 않는 도우미가 있으면 기다릴 작업의 PID 를 골라 줘야 한다''',
    5: '''# 어떻게 끝나든 도우미를 끄도록, 띄우자마자 EXIT 에 걸어 둔다
```edit /srv/lab/fn5/backup.sh
 "$D/heartbeat.sh" &
+hb=$!
+trap 'kill "$hb" 2>/dev/null' EXIT
 
```

# 맨 끝에서만 끄던 줄은 이제 필요 없다
```edit /srv/lab/fn5/backup.sh
-kill $!
 echo "backup done"
```

# 일부러 실패하는 이름(bad1)을 넣고, 도우미가 남지 않는지 본다
bash /srv/lab/fn5/backup.sh db1 bad1 db2; echo "exit=$?"
sleep 1
pgrep -af heartbeat || echo "no heartbeat left"

# set -e 로 중간에 끝나면 맨 끝의 kill 까지 가지 못한다. trap ... EXIT 는 정상, 실패, Ctrl+C 모두에서 돈다''',
})

if __name__ == '__main__':
    preview(b)
