import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1407: 리눅스 단원 55(쉘 스크립트와 작업 제어) 실습 — 다른 프로그램·사람이 부르는 운영 스크립트의 입출력 규약. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 공개 분야 빈틈 채우기(코디네이터 배정 1406·1407).
# 비교한 세트: 단원 55 전체(퀴즈 201·279·204·280·207·281·210·282·213·283, 실습 479·649·660·677·692·710·723·739·770·807 의 문제 제목·설명),
#   리눅스 분야 실습 제목 전체(/tmp/fill/linux_titles_1400.txt)를 "종료 코드·미리보기·dry·숫자·색·표준 입력·인자" 로 grep, 형제 세트 1406.
#   특히 17·335·648:3(종료 코드로 성공·실패 알리기, grep 종료 코드 점검), 677:5(필수 인자와 ${:?}), 689:3([ $n > 5 ] 비교),
#   676:8·698:2(옵션 해석), 738:4(이미 박힌 색 제어열을 sed 로 지우기), 762:2(rsync --delete 미리보기), 34(< 로 파일 넣기), 710:5(환경 변수 사전 점검).
# 겹치지 않게 고른 것:
#   1 감시 시스템(Nagios 계열) 플러그인 규약: 한 줄 상태 + 종료 코드 0/1/2/3, 경계값(이상), 못 읽으면 UNKNOWN. 기존은 성공·실패 두 갈래뿐.
#   2 --dry-run: 바꾸는 명령을 run 함수로 감싸 실행 대신 보여 주기. 762 는 rsync 자체의 -n 이고, 스크립트에 미리보기 모드를 만드는 과제는 없다.
#   3 개수 인자 검증: bash 산술에서 글자는 0 이 되고 음수 head -n 은 "뒤에서 빼고 전부" 라 정리 스크립트가 다 지운다 → 숫자 검사 후 종료 코드 2.
#      677:5 는 인자가 "있는지" 만, 689:3 은 비교 연산자 오류다.
#   4 터미널일 때만 색: [ -t 1 ]. 738:4 는 이미 섞인 제어열을 지우는 쪽이고, 여기는 만드는 쪽이 파일·파이프로 갈 때 색을 빼게 한다.
#   5 파일 인자가 없거나 - 이면 표준 입력을 읽는 필터(유닉스 필터 관례). 여러 파일 합계. 기존 실습에 없음.
# 샌드박스 linux(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, util-linux script(가상 터미널로 실행) 있음, bc 없음. 학습자는 root.
#   채점은 dash. 학습자 스크립트만 bash 로 돌리고, 입력(사용률·서비스 목록·백업 폴더·로그)은 채점이 매번 무작위로 새로 만든다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def up(d, files, extra=''):
    D = f'/srv/lab/{d}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))


RND = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '

b = SetBuilder(1407, '운영 스크립트 규약 손연습: 감시 시스템 종료 코드, --dry-run 미리보기, 개수 인자 검증, 터미널일 때만 색, 파일 또는 표준 입력',
               '다른 프로그램과 사람이 부르는 운영 스크립트의 약속을 직접 만듭니다. 감시 시스템이 읽는 상태 줄과 종료 코드, 바꾸기 전에 보여 주는 미리보기 모드, '
               '잘못된 숫자 인자를 막는 검사, 화면에서만 켜지는 색, 파일과 파이프를 모두 받는 필터를 bash 로 써 봅니다.',
               'linux', '리눅스', 55, 121, '📟',
               [{"title": "Nagios Plugins Development Guidelines: Plugin Return Codes", "url": "https://nagios-plugins.org/doc/guidelines.html#AEN78"},
                {"title": "Bash Reference Manual: Bash Conditional Expressions (-t)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Conditional-Expressions.html"},
                {"title": "Bash Reference Manual: Special Parameters ($@, $*, $#)", "url": "https://www.gnu.org/software/bash/manual/html_node/Special-Parameters.html"}], 1407)
b.use_case = '감시 시스템에 붙는 점검 스크립트, 미리보기가 되는 배포 스크립트, 잘못된 인자에 안전한 정리 스크립트, 파이프에 끼워 쓰는 필터를 만들 수 있어요.'

# ---------------------------------------------------------------- 1 감시 시스템 규약 종료 코드
D1 = '/srv/lab/op1'
CU1 = '''#!/bin/bash
# 사용: check_usage.sh 경고 위험
#   수집기가 /srv/lab/op1/usage 에 적어 둔 현재 사용률(정수 %)을 읽어 감시 시스템에 알린다.
#   (아직 초안: 사용률만 찍고 늘 0 으로 끝난다)
f=/srv/lab/op1/usage
u=$(cat "$f")
echo "usage $u%"
'''
S1 = up('op1', [('check_usage.sh', CU1)], f"echo 87 > {D1}/usage")
P1 = (f'D={D1}; F=$D/usage; ' + RND + 'w=$((r % 20 + 60)); c=$((w + r / 20 % 10 + 5)); '
      't(){ out=$(timeout 5 bash $D/check_usage.sh $w $c 2>/dev/null < /dev/null); rc=$?; [ "$out" = "$1 - usage $2%" ] && [ $rc = $3 ]; }; ')
SOL1 = f'''cat > {D1}/check_usage.sh <<'EOF'
#!/bin/bash
# 사용: check_usage.sh 경고 위험
warn=$1; crit=$2
f=/srv/lab/op1/usage
u=$(cat "$f" 2>/dev/null)
case "$u" in
  ''|*[!0-9]*) echo "UNKNOWN - cannot read usage from $f"; exit 3 ;;
esac
if [ "$u" -ge "$crit" ]; then
  echo "CRITICAL - usage $u%"; exit 2
elif [ "$u" -ge "$warn" ]; then
  echo "WARNING - usage $u%"; exit 1
fi
echo "OK - usage $u%"
exit 0
EOF
echo 87 > {D1}/usage; bash {D1}/check_usage.sh 80 90; echo $?
echo 93 > {D1}/usage; bash {D1}/check_usage.sh 80 90; echo $?
echo n/a > {D1}/usage; bash {D1}/check_usage.sh 80 90; echo $?

# 감시 시스템(Nagios·Icinga 계열과 그 규약을 따르는 도구)은 출력 첫 줄을 화면에 보이고, 상태는 종료 코드로 판단한다: 0 OK, 1 WARNING, 2 CRITICAL, 3 UNKNOWN
# 숫자가 아닌 값을 [ -ge ] 에 넣으면 오류가 나고 if 는 거짓으로 흘러 OK 가 되기 쉽다. 그래서 먼저 case 로 숫자인지 보고 못 읽으면 UNKNOWN 으로 끝낸다
# 위험 경계를 먼저 검사해야 위험 이상이 WARNING 으로 잘못 떨어지지 않는다'''
b.nt('감시 시스템이 읽을 수 있게 상태 줄과 종료 코드를 맞춘 사용률 점검',
     f'감시 시스템에 붙일 점검 스크립트 `{D1}/check_usage.sh 경고 위험` 을 완성하세요. 수집기가 `{D1}/usage` 에 현재 사용률(정수, % 없이)을 적어 둡니다. '
     '감시 시스템은 Nagios 계열 규약대로 **출력 한 줄**을 화면에 보이고 **종료 코드**로 상태를 판단합니다. 지금 초안은 사용률만 찍고 늘 0 으로 끝나서, 사용률이 99% 여도 정상으로 보입니다.\n\n'
     '| 조건 | 출력 한 줄 | 종료 코드 |\n|---|---|---|\n'
     '| 사용률 < 경고 | `OK - usage 사용률%` | 0 |\n'
     '| 경고 ≤ 사용률 < 위험 | `WARNING - usage 사용률%` | 1 |\n'
     '| 위험 ≤ 사용률 | `CRITICAL - usage 사용률%` | 2 |\n'
     '| `usage` 파일이 없거나, 비었거나, 0 이상의 정수가 아님 | `UNKNOWN` 으로 시작하는 한 줄 | 3 |\n\n'
     '- 경고·위험 값은 늘 정수로 주어지고 경고 < 위험입니다. 경계값은 위 표처럼 "이상" 이 걸립니다.\n'
     f'- 시험: `echo 87 > {D1}/usage; bash {D1}/check_usage.sh 80 90; echo $?`\n\n'
     '채점은 경고·위험 값과 사용률을 여러 가지로 바꿔 가며(경계값 포함) 실행합니다.',
     '종료 코드는 `exit 숫자` 로 정합니다. 위험 경계를 먼저 검사하고 그다음 경고를 보세요. '
     '`[ "$u" -ge 80 ]` 에 숫자가 아닌 값이 들어가면 오류가 나므로, 그 전에 `case` 로 "숫자만으로 된 값인지" 걸러 내야 합니다.',
     SOL1, S1,
     [chk('경고 아래는 OK 와 0 이다',
          P1 + 'echo $((w - 1)) > $F && t OK $((w - 1)) 0 && echo 0 > $F && t OK 0 0'),
      chk('경고 이상 위험 미만은 WARNING 과 1 이다',
          P1 + 'echo $w > $F && t WARNING $w 1 && echo $((c - 1)) > $F && t WARNING $((c - 1)) 1'),
      chk('위험 이상은 CRITICAL 과 2 이다',
          P1 + 'echo $c > $F && t CRITICAL $c 2 && echo 100 > $F && t CRITICAL 100 2'),
      chk('사용률을 못 읽으면 UNKNOWN 과 3 이다',
          P1 + 'u(){ out=$(timeout 5 bash $D/check_usage.sh $w $c 2>/dev/null < /dev/null); rc=$?; [ $rc = 3 ] && [ "$(echo "$out" | wc -l)" = 1 ] && case "$out" in UNKNOWN*) true;; *) false;; esac; }; '
               'rm -f $F; u && : > $F && u && echo n/a > $F && u && echo 12.5 > $F && u && echo "-$w" > $F && u; rc2=$?; echo 87 > $F; [ $rc2 = 0 ]')])

# ---------------------------------------------------------------- 2 --dry-run
D2 = '/srv/lab/op2'
DEP2 = '''#!/bin/bash
# 사용: deploy.sh 버전
#   build/app.txt 를 releases/버전/ 에 넣고, current 링크가 그 폴더를 가리키게 바꾼다.
D=/srv/lab/op2
ver=$1

mkdir -p "$D/releases/$ver"
cp "$D/build/app.txt" "$D/releases/$ver/app.txt"
ln -sfn "$D/releases/$ver" "$D/current"
echo "deployed $ver"
'''
S2 = up('op2', [('deploy.sh', DEP2)], f"mkdir -p {D2}/build {D2}/releases/1.0.0; echo 'app 1.0.0' > {D2}/releases/1.0.0/app.txt; echo 'app 1.1.0' > {D2}/build/app.txt; ln -sfn {D2}/releases/1.0.0 {D2}/current")
P2 = (f'D={D2}; ' + RND + 'v=3.$((r % 30)).$((r / 30 % 90)); rm -rf $D/build $D/releases $D/current; mkdir -p $D/build $D/releases/1.0.0; '
      'echo "app 1.0.0" > $D/releases/1.0.0/app.txt; echo "app $v $r" > $D/build/app.txt; ln -sfn $D/releases/1.0.0 $D/current; '
      'snap(){ find $D -path $D/deploy.sh -prune -o -printf "%p %y %s %T@ %l\\n" | sort | md5sum; }; ')
SOL2 = f'''cat > {D2}/deploy.sh <<'EOF'
#!/bin/bash
# 사용: deploy.sh [--dry-run] 버전
D=/srv/lab/op2
DRY=0
if [ "$1" = "--dry-run" ]; then
  DRY=1
  shift
fi
ver=$1

# 바꾸는 명령은 run 으로 감싼다. 미리보기면 실행하지 않고 보여 주기만 한다
run() {{
  if [ "$DRY" = 1 ]; then
    echo "DRY-RUN: $*"
  else
    "$@"
  fi
}}

run mkdir -p "$D/releases/$ver"
run cp "$D/build/app.txt" "$D/releases/$ver/app.txt"
run ln -sfn "$D/releases/$ver" "$D/current"
if [ "$DRY" = 1 ]; then echo "dry-run: nothing changed"; else echo "deployed $ver"; fi
EOF
bash {D2}/deploy.sh --dry-run 1.1.0; ls {D2}/releases; readlink {D2}/current
bash {D2}/deploy.sh 1.1.0; readlink {D2}/current

# 바꾸는 명령마다 if 를 붙이는 대신 run 함수 하나로 감싸면, 명령을 더해도 미리보기가 저절로 따라온다
# "$@" 로 실행해야 공백이 든 인자가 그대로 넘어간다. 보여 줄 때만 "$*" 로 한 줄로 잇는다'''
b.nt('--dry-run 이면 아무것도 바꾸지 않고 할 일만 보여 주는 배포 스크립트',
     f'`{D2}/deploy.sh 버전` 은 `build/app.txt` 를 `releases/버전/` 에 넣고 `current` 링크를 그 폴더로 바꿉니다. '
     '운영 전에 "무엇을 할지" 먼저 보고 싶다는 요청이 와서 미리보기 모드를 붙이려 합니다.\n\n'
     '`deploy.sh` 를 고쳐 다음을 지키세요.\n'
     '- `bash deploy.sh --dry-run 버전` (옵션은 늘 첫 인자로 옵니다)\n'
     f'  - `{D2}` 아래의 파일·폴더·링크를 **하나도 바꾸지 않습니다**(새로 만들지도 않습니다).\n'
     '  - 실행했을 바꾸는 명령 셋(`mkdir`, `cp`, `ln`)을 **실행 순서대로** 한 줄에 하나씩 `DRY-RUN: 명령 인자...` 꼴로 출력합니다. '
     '예: `DRY-RUN: mkdir -p /srv/lab/op2/releases/1.1.0`. 그 밖의 줄은 `DRY-RUN:` 으로 시작하지 않으면 더 찍어도 됩니다.\n'
     '- `bash deploy.sh 버전` (옵션 없음): 지금과 똑같이 실제로 배포하고 `deployed 버전` 을 찍습니다.',
     '바꾸는 명령 앞마다 `if` 를 붙이기보다, 명령과 인자를 통째로 받아 "미리보기면 찍고, 아니면 실행" 하는 작은 함수(`run`)를 만들어 감싸는 방법이 흔합니다. '
     '받은 명령을 그대로 실행할 때는 `"$@"` 를 씁니다.',
     SOL2, S2,
     [chk('미리보기는 아무것도 바꾸지 않는다',
          P2 + 's1=$(snap); timeout 5 bash $D/deploy.sh --dry-run $v > /tmp/.o2d 2>&1 < /dev/null; s2=$(snap); [ "$s1" = "$s2" ] && [ "$(readlink $D/current)" = $D/releases/1.0.0 ]'),
      chk('미리보기가 바꿀 명령 셋을 순서대로 보여 준다',
          P2 + 'timeout 5 bash $D/deploy.sh --dry-run $v > /tmp/.o2d 2>&1 < /dev/null; grep "^DRY-RUN: " /tmp/.o2d > /tmp/.o2l; [ "$(wc -l < /tmp/.o2l)" = 3 ] && '
               'sed -n 1p /tmp/.o2l | grep -q "^DRY-RUN: mkdir .*$D/releases/$v" && sed -n 2p /tmp/.o2l | grep -q "^DRY-RUN: cp .*$D/build/app.txt .*$D/releases/$v" && '
               'sed -n 3p /tmp/.o2l | grep -q "^DRY-RUN: ln .*$D/releases/$v.* .*$D/current"'),
      chk('옵션이 없으면 지금처럼 실제로 배포한다',
          P2 + 'timeout 5 bash $D/deploy.sh $v > /tmp/.o2r 2>&1 < /dev/null && [ "$(readlink $D/current)" = $D/releases/$v ] && '
               '[ "$(cat $D/releases/$v/app.txt)" = "app $v $r" ] && grep -qx "deployed $v" /tmp/.o2r && ! grep -q "^DRY-RUN" /tmp/.o2r')])

# ---------------------------------------------------------------- 3 개수 인자 검증
D3 = '/srv/lab/op3'
PR3 = '''#!/bin/bash
# 사용: prune.sh 남길개수
#   backups/ 의 백업(이름에 날짜가 들어 있어 이름순 = 시간순)에서 가장 최근 것 N 개만 남기고 나머지를 지운다.
D=/srv/lab/op3/backups
keep=$1

total=$(ls "$D" | wc -l)
del=$(( total - keep ))
ls "$D" | sort | head -n "$del" | while read -r f; do
  rm -f "$D/$f"
  echo "removed $f"
done
'''
S3 = up('op3', [('prune.sh', PR3)], f"mkdir -p {D3}/backups; for d in 01 02 03 04 05 06; do echo x > {D3}/backups/db-2026-12-$d.tar.gz; done")
P3 = (f'D={D3}; B=$D/backups; ' + RND + 'n=$((r % 3 + 6)); mk(){ rm -rf $B; mkdir -p $B; k=1; while [ $k -le $n ]; do echo $r > $B/db-2026-11-$((k * 3 + 10)).tar.gz; k=$((k + 1)); done; ls $B | sort > /tmp/.o3a; }; '
      'p(){ timeout 5 bash $D/prune.sh "$@" > /tmp/.o3o 2> /tmp/.o3e < /dev/null; }; ')
SOL3 = f'''cat > {D3}/prune.sh <<'EOF'
#!/bin/bash
# 사용: prune.sh 남길개수
D=/srv/lab/op3/backups
keep=$1

usage() {{
  echo "usage: prune.sh KEEP   (KEEP: 남길 개수, 1 이상의 정수)" >&2
  exit 2
}}
case "$keep" in
  ''|*[!0-9]*) usage ;;
esac
keep=$((10#$keep))   # 08·010 같은 값을 $(( )) 가 8진수로 읽지 않게 10진수로 고정
[ "$keep" -ge 1 ] || usage

total=$(ls "$D" | wc -l)
del=$(( total - keep ))
[ "$del" -gt 0 ] || exit 0
ls "$D" | sort | head -n "$del" | while read -r f; do
  rm -f "$D/$f"
  echo "removed $f"
done
EOF
bash {D3}/prune.sh abc; echo $?; bash {D3}/prune.sh 10; echo $?; ls {D3}/backups; bash {D3}/prune.sh 3; ls {D3}/backups

# bash 산술에서 숫자가 아닌 낱말은 변수 이름으로 읽혀 0 이 된다. keep=abc 면 del=total 이라 전부 지운다
# head -n 에 음수를 주면 "뒤에서 그만큼 빼고 전부" 라서, 가진 것보다 많이 남기라고 해도 지운다
# 그래서 지우기 전에 인자가 1 이상의 정수인지 case 로 보고(아니면 사용법을 표준 오류로, 종료 코드 2), 지울 개수가 0 이하면 그냥 끝낸다
# 숫자만으로 된 값이라도 08 은 $(( )) 에서 8진수 오류, 010 은 8 로 읽힌다. 10#$keep 으로 10진수임을 밝혀 둔다'''
b.nt('보관 개수에 숫자가 아닌 값을 주면 백업을 다 지우는 정리 스크립트',
     f'`{D3}/prune.sh 남길개수` 는 `{D3}/backups` 에서 가장 최근 백업 N 개만 남기고 나머지를 지웁니다(이름에 날짜가 있어 이름순이 시간순입니다). '
     '어제 누가 `bash prune.sh abc` 로 잘못 불렀다가 백업이 **전부** 지워졌고, `bash prune.sh 10` 처럼 가진 것보다 큰 수를 줘도 백업이 지워졌습니다.\n\n'
     '`prune.sh` 를 고쳐 다음을 지키세요.\n'
     '- 인자가 **1 이상의 정수**(숫자로만 된 값)가 아니면(빈 값, 인자 없음, `abc`, `-1`, `0`, `2x`, `1.5` 등) **아무것도 지우지 않고**, '
     '사용법 한 줄을 **표준 오류**로 찍고 **종료 코드 2** 로 끝납니다.\n'
     '- 백업 개수보다 크거나 같은 수를 주면 아무것도 지우지 않고 종료 코드 0 으로 끝납니다.\n'
     '- 그 밖에는 지금처럼 이름순으로 가장 최근 N 개만 남기고 지웁니다.\n\n'
     f'- 시험 전에 백업을 다시 만들려면: `for d in 01 02 03 04 05 06; do echo x > {D3}/backups/db-2026-12-$d.tar.gz; done`',
     'bash 의 `$(( ))` 는 숫자가 아닌 낱말을 변수 이름으로 읽어 0 으로 계산하고, `head -n -3` 처럼 음수를 주면 "뒤의 3줄만 빼고 전부" 를 냅니다. '
     '계산하기 전에 인자가 숫자로만 된 값인지 먼저 보세요. `case` 의 글자 묶음 패턴(`[...]`, 부정은 `[!...]`)이나 `[[ 값 =~ 정규식 ]]` 으로 볼 수 있습니다(0 도 따로 거릅니다).',
     SOL3, S3,
     [chk('정한 개수만큼 가장 최근 백업이 남는다',
          P3 + 'mk; m=$((r / 3 % 3 + 2)); p $m && [ "$(ls $B | sort)" = "$(tail -n $m /tmp/.o3a)" ]'),
      chk('가진 것보다 크거나 같은 개수면 아무것도 지우지 않고 0 으로 끝난다',
          P3 + 'mk; p $((n + 1 + r % 5)) && [ "$(ls $B | sort)" = "$(cat /tmp/.o3a)" ] && p $n && [ "$(ls $B | sort)" = "$(cat /tmp/.o3a)" ]'),
      chk('잘못된 개수면 아무것도 지우지 않고 사용법을 오류로 알리며 2 로 끝난다',
          P3 + 'mk; for a in "" abc -1 0 00 2x 1.5 "-$n" "$n.0"; do p "$a"; [ $? = 2 ] && [ -s /tmp/.o3e ] && [ "$(ls $B | sort)" = "$(cat /tmp/.o3a)" ] || exit 1; done; '
               'p; [ $? = 2 ] && [ -s /tmp/.o3e ] && [ "$(ls $B | sort)" = "$(cat /tmp/.o3a)" ]')])

# ---------------------------------------------------------------- 4 터미널일 때만 색
D4 = '/srv/lab/op4'
ST4 = '''#!/bin/bash
# 사용: status.sh
#   services.txt 의 "이름 상태" 줄마다, 상태가 up 이면 초록 OK, 아니면 빨강 FAIL 로 한 줄씩 찍는다.
D=/srv/lab/op4
GREEN=$'\\033[32m'
RED=$'\\033[31m'
RESET=$'\\033[0m'

while read -r name state; do
  if [ "$state" = up ]; then
    echo "${GREEN}OK${RESET} $name"
  else
    echo "${RED}FAIL${RESET} $name"
  fi
done < "$D/services.txt"
'''
S4 = up('op4', [('status.sh', ST4)], f"printf 'web up\\napi down\\nworker up\\n' > {D4}/services.txt")
P4 = (f'D={D4}; E=$(printf "\\033"); ' + RND + ': > $D/services.txt; : > /tmp/.o4x; for k in 1 2 3 4 5; do h=svc$k-$(( (r >> k) % 900 + 100 )); '
      'if [ $k = 1 ] || { [ $k -gt 2 ] && [ $(( (r >> (k + 9)) & 1 )) = 1 ]; }; then echo "$h up" >> $D/services.txt; echo "OK $h" >> /tmp/.o4x; '
      'else echo "$h down" >> $D/services.txt; echo "FAIL $h" >> /tmp/.o4x; fi; done; h1=$(sed -n 1p $D/services.txt | cut -d" " -f1); h2=$(sed -n 2p $D/services.txt | cut -d" " -f1); ')
SOL4 = f'''bash {D4}/status.sh > /tmp/status.txt; cat -A /tmp/status.txt
sed -i 's/^GREEN=/if [ -t 1 ]; then\\nGREEN=/; s/^RESET=.*$/&\\nelse\\nGREEN= RED= RESET=\\nfi/' {D4}/status.sh
bash {D4}/status.sh; bash {D4}/status.sh | cat -A

# [ -t 1 ] 은 표준 출력(1번)이 터미널이면 참이다. 파일로 보내거나 파이프로 넘기면 거짓이라 색 제어열을 빈 문자열로 둔다
# 이렇게 하면 사람이 볼 때는 색이 보이고, cron 메일·로그 파일·grep 에는 깨끗한 글자만 간다'''
b.nt('파일로 보내면 색 제어 문자가 섞이는 상태 보고',
     f'`{D4}/status.sh` 는 `services.txt` 의 서비스마다 초록 `OK 이름` 또는 빨강 `FAIL 이름` 을 찍습니다. 터미널에서는 보기 좋지만, '
     'cron 으로 돌려 파일에 남기거나 `grep` 으로 넘기면 `^[[32mOK^[[0m` 같은 제어 문자가 섞여 `grep "^OK"` 가 아무것도 못 찾습니다.\n\n'
     f'- 시험: `bash {D4}/status.sh` 와 `bash {D4}/status.sh | cat -A`\n\n'
     '`status.sh` 를 고쳐 다음을 지키세요.\n'
     '- **표준 출력이 터미널이면** 지금처럼 색을 넣습니다(`OK`·`FAIL` 글자 앞뒤에 지금과 같은 제어열).\n'
     '- **파일이나 파이프로 보내면** 제어 문자 없이 `OK 이름` / `FAIL 이름` 만 찍습니다.\n\n'
     '채점은 서비스 목록을 새로 만들고, 파일·파이프로 보낸 출력과 가상 터미널(`script` 명령)에서 실행한 출력을 함께 봅니다.',
     '`test` 의 `-t 파일기술자` 는 그 기술자가 터미널에 이어져 있으면 참입니다. 표준 출력은 1번입니다. '
     '터미널이 아닐 때는 색 변수들을 빈 문자열로 두면 나머지 코드는 그대로 둘 수 있습니다.',
     SOL4, S4,
     [chk('파일로 보내면 제어 문자 없이 OK·FAIL 줄만 나온다',
          # 표준 입력·표준 오류는 터미널로 두고 표준 출력만 파일로 보낸다([ -t 0 ]·[ -t 2 ] 로 판정하면 틀린다)
          P4 + 'rm -f /tmp/.o4f; timeout 5 script -qec "bash $D/status.sh > /tmp/.o4f" /dev/null < /dev/null > /dev/null && cmp -s /tmp/.o4f /tmp/.o4x'),
      chk('파이프로 넘겨도 제어 문자가 없다',
          P4 + 'rm -f /tmp/.o4p; timeout 5 script -qec "bash $D/status.sh | cat > /tmp/.o4p" /dev/null < /dev/null > /dev/null && cmp -s /tmp/.o4p /tmp/.o4x'),
      chk('터미널에서는 지금처럼 색이 들어간다',
          P4 + 'timeout 5 script -qec "bash $D/status.sh" /dev/null < /dev/null | tr -d "\\r" > /tmp/.o4t; '
               'grep -qxF "${E}[32mOK${E}[0m $h1" /tmp/.o4t && grep -qxF "${E}[31mFAIL${E}[0m $h2" /tmp/.o4t && [ "$(wc -l < /tmp/.o4t)" = 5 ]')])

# ---------------------------------------------------------------- 5 파일 또는 표준 입력
D5 = '/srv/lab/op5'
EC5 = '''#!/bin/bash
# 사용: errcount.sh 로그파일
#   로그에서 " ERROR " 가 든 줄 수를 숫자 하나로 찍는다.
grep -c ' ERROR ' "$1"
'''
S5 = up('op5', [('errcount.sh', EC5)],
        f"printf '2026-12-22 10:00:01 INFO start\\n2026-12-22 10:00:02 ERROR db timeout\\n2026-12-22 10:00:03 WARN ERRORCODE=5\\n2026-12-22 10:00:04 ERROR disk full\\n' > {D5}/app.log; "
        f"printf '2026-12-22 11:00:01 INFO start\\n2026-12-22 11:00:02 ERROR queue stuck\\n' > {D5}/worker.log")
# 로그 셋: f1 은 ERROR a 줄, f2 는 b 줄, f0 은 0 줄. 사이에 INFO 줄과 ' ERROR' 이 아닌 ERRORCODE 줄을 섞는다
P5 = (f'D={D5}; ' + RND + 'a=$((r % 7 + 2)); b=$((r / 7 % 5 + 1)); '
      'g(){ i=0; while [ $i -lt $2 ]; do echo "2026-12-22 10:0$((i % 10)):00 INFO tick $i"; echo "2026-12-22 10:0$((i % 10)):01 ERROR job $i failed"; '
      'echo "2026-12-22 10:0$((i % 10)):02 WARN ERRORCODE=$i"; i=$((i + 1)); done > $1; }; '
      'g /tmp/.o5f1 $a; g /tmp/.o5f2 $b; g /tmp/.o5f0 0; echo "2026-12-22 12:00:00 INFO only" >> /tmp/.o5f0; '
      'e(){ timeout 5 bash $D/errcount.sh "$@" 2>/dev/null; }; ')
SOL5 = f'''sed -i "s/^grep -c ' ERROR ' \\"\\$1\\"$/cat -- \\"\\$@\\" | grep -c ' ERROR '/" {D5}/errcount.sh
cat {D5}/errcount.sh
bash {D5}/errcount.sh {D5}/app.log; bash {D5}/errcount.sh {D5}/app.log {D5}/worker.log
cat {D5}/app.log | bash {D5}/errcount.sh; bash {D5}/errcount.sh - < {D5}/worker.log

# 유닉스 필터의 관례: 파일 인자가 있으면 그 파일들을, 없거나 - 면 표준 입력을 읽는다. cat 이 바로 그렇게 동작한다
# "$@" 를 cat 에 넘기면 인자가 없을 때 cat 은 표준 입력을 읽고, - 도 표준 입력으로 읽는다. 여러 파일은 이어 붙여 합계를 센다
# grep -c 에 파일을 여러 개 주면 "파일:수" 를 파일마다 찍어 합계가 안 나온다'''
b.nt('파일을 주면 파일을, 없으면 파이프로 들어온 입력을 세는 필터',
     f'`{D5}/errcount.sh` 는 로그에서 ` ERROR `(앞뒤 공백 포함)가 든 줄 수를 찍는 스크립트입니다. 지금은 파일 하나만 받아서, '
     '`journalctl ... | errcount.sh` 처럼 파이프에 끼우면 오류가 나고 파일을 여러 개 주면 둘째 파일부터 무시합니다.\n\n'
     '`errcount.sh` 를 고쳐 다른 유닉스 필터(`cat`, `grep`, `wc` 등)처럼 쓰이게 하세요. 어느 경우든 출력은 **숫자 하나**(일치하는 줄이 없으면 `0`)입니다.\n'
     '- `bash errcount.sh 파일1 [파일2 ...]` → 모든 파일을 **합친** 줄 수\n'
     '- 파일 인자가 **없으면** 표준 입력을 읽습니다: `cat app.log | bash errcount.sh`, `bash errcount.sh < app.log`\n'
     '- 인자 `-` 는 표준 입력을 뜻합니다: `cat worker.log | bash errcount.sh app.log -` 는 두 로그의 합계\n\n'
     f'- 연습용 로그: `{D5}/app.log`(2줄), `{D5}/worker.log`(1줄). `ERRORCODE=` 줄은 세지 않습니다.\n\n'
     '채점은 다른 로그를 새로 만들어 위 방법들로 불러 봅니다.',
     '`grep -c` 는 파일을 여러 개 주면 파일마다 따로 셉니다. 입력을 먼저 하나로 이어 붙인 뒤 세면 합계가 됩니다. '
     '파일 인자가 없을 때 표준 입력을 읽고 `-` 도 표준 입력으로 읽는 명령이 이미 있습니다. 그 명령에 `"$@"` 를 그대로 넘겨 보세요.',
     SOL5, S5,
     [chk('파일 하나와 여러 파일의 합계를 센다',
          P5 + '[ "$(e /tmp/.o5f1 < /dev/null)" = $a ] && [ "$(e /tmp/.o5f1 /tmp/.o5f2 < /dev/null)" = $((a + b)) ] && [ "$(e /tmp/.o5f2 /tmp/.o5f0 /tmp/.o5f1 < /dev/null)" = $((a + b)) ]'),
      chk('파일 인자가 없으면 표준 입력을 센다',
          P5 + '[ "$(e < /tmp/.o5f2)" = $b ] && [ "$(cat /tmp/.o5f1 | e)" = $a ]'),
      chk('- 는 표준 입력으로 읽어 파일과 함께 센다',
          P5 + '[ "$(e - < /tmp/.o5f1)" = $a ] && [ "$(cat /tmp/.o5f2 | e /tmp/.o5f1 -)" = $((a + b)) ]'),
      chk('일치하는 줄이 없으면 0 을 찍는다',
          P5 + '[ "$(e /tmp/.o5f0 < /dev/null)" = 0 ] && [ "$(e < /dev/null)" = 0 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 값을 읽지 못하거나 숫자가 아니면 UNKNOWN(3) 으로 먼저 걸러 내고, 위험(2) → 경고(1) → 정상(0) 순으로 견준다
```edit /srv/lab/op1/check_usage.sh
+warn=$1; crit=$2
 f=/srv/lab/op1/usage
-u=$(cat "$f")
-echo "usage $u%"
+u=$(cat "$f" 2>/dev/null)
+case "$u" in
+  ''|*[!0-9]*) echo "UNKNOWN - cannot read usage from $f"; exit 3 ;;
+esac
+if [ "$u" -ge "$crit" ]; then
+  echo "CRITICAL - usage $u%"; exit 2
+elif [ "$u" -ge "$warn" ]; then
+  echo "WARNING - usage $u%"; exit 1
+fi
+echo "OK - usage $u%"
+exit 0
```

# 값을 바꿔 가며 종료 코드를 본다
echo 87 > /srv/lab/op1/usage; bash /srv/lab/op1/check_usage.sh 80 90; echo $?
echo 93 > /srv/lab/op1/usage; bash /srv/lab/op1/check_usage.sh 80 90; echo $?
echo n/a > /srv/lab/op1/usage; bash /srv/lab/op1/check_usage.sh 80 90; echo $?

# 위험을 먼저 봐야 한다. 경고부터 보면 93 도 경고에서 끝난다. Nagios 계열 감시 도구가 이 종료 코드 약속을 쓴다''',
    2: '''# 첫 인자가 --dry-run 이면 표시해 두고 shift 로 떼어 낸다
```edit /srv/lab/op2/deploy.sh
 D=/srv/lab/op2
+DRY=0
+if [ "$1" = "--dry-run" ]; then
+  DRY=1
+  shift
+fi
 ver=$1
```

# 바꾸는 명령은 모두 run 이라는 함수를 거치게 한다. 미리보기면 보여 주기만 하고, 아니면 실행한다
```edit /srv/lab/op2/deploy.sh
-mkdir -p "$D/releases/$ver"
-cp "$D/build/app.txt" "$D/releases/$ver/app.txt"
-ln -sfn "$D/releases/$ver" "$D/current"
-echo "deployed $ver"
+run() {
+  if [ "$DRY" = 1 ]; then echo "DRY-RUN: $*"; else "$@"; fi
+}
+
+run mkdir -p "$D/releases/$ver"
+run cp "$D/build/app.txt" "$D/releases/$ver/app.txt"
+run ln -sfn "$D/releases/$ver" "$D/current"
+if [ "$DRY" = 1 ]; then echo "dry-run: nothing changed"; else echo "deployed $ver"; fi
```

bash /srv/lab/op2/deploy.sh --dry-run 1.1.0
ls /srv/lab/op2/releases
bash /srv/lab/op2/deploy.sh 1.1.0
readlink /srv/lab/op2/current

# 보여 준 명령과 실제로 도는 명령이 같은 줄에서 나오므로 미리보기가 거짓말을 할 수 없다''',
    3: '''# 지우기 전에 인자가 1 이상의 정수인지 본다. 아니면 사용법을 표준 오류로 찍고 2 로 끝낸다. 지울 개수가 0 이하면 할 일이 없으니 그냥 끝낸다
```edit /srv/lab/op3/prune.sh
+usage() {
+  echo "usage: prune.sh KEEP   (KEEP: 남길 개수, 1 이상의 정수)" >&2
+  exit 2
+}
+case "$keep" in
+  ''|*[!0-9]*) usage ;;
+esac
+keep=$((10#$keep))
+[ "$keep" -ge 1 ] || usage
+
 total=$(ls "$D" | wc -l)
 del=$(( total - keep ))
+[ "$del" -gt 0 ] || exit 0
 ls "$D" | sort | head -n "$del" | while read -r f; do
```

# 잘못된 값, 가진 것보다 큰 값, 제대로 된 값을 차례로 넣어 본다
bash /srv/lab/op3/prune.sh abc; echo $?
bash /srv/lab/op3/prune.sh 10; echo $?
bash /srv/lab/op3/prune.sh 3
ls /srv/lab/op3/backups

# 셸 계산에서 abc 같은 글자는 값이 0 인 변수로 읽혀 전부 지우게 된다. head -n 에 음수를 줘도 뜻이 달라져 지운다
# 10#$keep 은 08 을 8진수로 읽지 않게 10진수라고 못 박는 표기다''',
})

if __name__ == '__main__':
    preview(b)
