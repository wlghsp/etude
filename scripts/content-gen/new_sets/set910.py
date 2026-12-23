import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 910: 배치 작업 첫 실습 (시스템 설계 단원 94, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 3번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 셸 배치 스크립트와 파일만 쓴다(Redis 없음). 샌드박스 etude-linux: sh=dash, awk·date(GNU) 있음, python3·jq·crontab 없음.
# 비교한 세트:
#  - 908(배치 판단 퀴즈): 1 결과를 새 곳에 쓰고 바꿔 달기(908:1), 2 처리할 날짜를 입력으로(908:2), 3 성공 기록이 없을 때 알리기(908:6)를 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 677·692(셸 작업 제어 실습: 로그 회전·flock·trap): 셸 기법 자체가 아니라 "다시 돌려도 같은 결과" 와 "성공 신호" 라는 배치 설계를 다룬다. flock 겹침 막기는 묻지 않는다.
#  - 782(디스크 장애 실습): 4번 객관식의 mv 와 파일 시스템 경계는 782 가 묻지 않는다(782 는 du -x·하드 링크).
# 새 각도: 1 중간에 죽어도 옛 결과가 남고 다시 돌려도 같은 결과 2 지난 날짜를 다시 돌릴 수 있게 날짜를 입력으로 3 실패 기록이 아니라 성공 기록으로 살아 있음을 판단
# 학습자는 root. 경로는 모두 절대 경로. 채점은 날짜·가게 이름을 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, dirs=(), extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D} " + ' '.join(f'{D}/{x}' for x in dirs) + '; '
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(910, '배치 작업 첫 실습: 다시 돌리면 두 배가 되는 집계, 어제만 아는 작업, 실패해도 조용한 감시',
               '일별 매출 집계가 중간에 죽은 뒤 다시 돌리자 앞부분이 두 번 적히고, 지난 날짜를 다시 돌릴 방법이 없고, 작업이 매일 실패하는데 감시는 괜찮다고 하는 문제를 직접 겪습니다. '
               '결과를 임시 파일에 다 쓴 뒤 바꿔 달게 하고, 처리할 날짜를 입력으로 받게 하고, 성공 기록만 보고 알리게 고칩니다.',
               'linux', '시스템 설계', 94, 852, '🌙',
               [{"title": "Designing Data-Intensive Applications 10장: 일괄 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "GNU coreutils: mv 호출", "url": "https://www.gnu.org/software/coreutils/manual/html_node/mv-invocation.html"},
                {"title": "GNU coreutils: date 입력 형식 (상대 날짜)", "url": "https://www.gnu.org/software/coreutils/manual/html_node/Relative-items-in-date-strings.html"}], 910)
b.use_case = '밤 배치가 실패한 다음 날, 그 날짜만 골라 다시 돌려도 결과가 두 번 쌓이지 않게 스크립트를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 임시 파일에 쓰고 바꿔 달기
DAILY1 = ("#!/bin/sh\n# 일별 가게 매출 집계. 사용: daily.sh 날짜   결과: report/날짜.txt 에 \"가게 합계\" 를 가게 이름 순으로 한 줄씩\n"
          "# 입력: orders/날짜.txt 의 한 줄은 \"가게 금액\"\n"
          "D=/srv/lab/b1\n"
          "d=$1\n"
          "for shop in $(cut -d' ' -f1 $D/orders/$d.txt | sort -u); do\n"
          "  sum=0\n"
          "  for a in $(awk -v s=$shop '$1 == s {print $2}' $D/orders/$d.txt); do\n"
          "    case $a in ''|*[!0-9]*) echo \"금액 형식 오류: $shop $a\" >&2; exit 1 ;; esac\n"
          "    sum=$((sum + a))\n"
          "  done\n"
          "  echo \"$shop $sum\" >> $D/report/$d.txt\n"
          "done\n")
S1 = up('b1', [('daily.sh', DAILY1)], ['orders', 'report'],
        "printf 'east 300\\nwest 50\\neast 200\\nnorth 7\\n' > /srv/lab/b1/orders/2026-11-30.txt")
W1 = '/srv/lab/b1/daily.sh'
def day1(tag):  # 채점용: 새 날짜 이름과 입력 파일
    return (f'd={tag}$(date +%N); printf "a$d 300\\nb$d 50\\na$d 200\\nc$d 7\\n" > /srv/lab/b1/orders/$d.txt; '
            f'printf "a$d 500\\nb$d 50\\nc$d 7\\n" > /tmp/b1.want; ')
b.nt('다시 돌렸더니 가게 매출이 두 번 적혔다',
     f'`{W1}` 를 고쳐서 **결과를 임시 파일에 다 쓴 뒤 `report/날짜.txt` 로 옮기게** 하세요. 같은 날짜를 몇 번 돌려도 결과가 같아야 하고, 중간에 죽으면 이전 결과가 그대로 남아야 합니다.\n\n'
     f'- 지금 상태 확인: `{W1} 2026-11-30; {W1} 2026-11-30; cat /srv/lab/b1/report/2026-11-30.txt` (가게마다 두 줄씩 적힙니다)\n'
     '- 금액이 숫자가 아닌 줄을 만나면 작업은 `exit 1` 로 죽습니다. 채점은 이미 맞는 결과가 있는 날짜의 입력에 그런 줄을 넣어 돌려 봅니다.\n'
     '- 임시 파일은 `report/` 안에 두세요.',
     '지금은 `>>` 로 결과 파일에 바로 덧붙입니다. 덧붙이는 곳을 `$D/report/$d.tmp` 로 바꾸고, 반복문 앞에서 `rm -f` 로 그 임시 파일을 비우고, 맨 끝에 `mv` 로 임시 파일을 결과 파일 자리로 옮기면 됩니다.',
     f"sed -i 's|>> $D/report/$d.txt|>> $D/report/$d.tmp|; s|^for shop|rm -f $D/report/$d.tmp\\nfor shop|' {W1}\n"
     f"echo 'mv $D/report/$d.tmp $D/report/$d.txt' >> {W1}\n"
     f"rm -f /srv/lab/b1/report/2026-11-30.txt; {W1} 2026-11-30; {W1} 2026-11-30; cat /srv/lab/b1/report/2026-11-30.txt\n\n"
     "# 결과를 다 만든 뒤에 한 번에 옮기면, 중간에 죽어도 이전 결과가 남고 다시 돌리면 처음부터 같은 결과가 만들어진다. 같은 파일 시스템 안의 mv 는 이름만 바꾸므로 읽는 쪽이 반쯤 쓴 파일을 보지 않는다",
     S1, [chk('같은 날짜를 두 번 돌려도 가게마다 한 줄씩 맞는 합계가 남는다',
              day1('t') + f'{W1} $d >/dev/null 2>&1; {W1} $d >/dev/null 2>&1; cmp -s /tmp/b1.want /srv/lab/b1/report/$d.txt'),
          chk('입력에 틀린 금액이 섞여 작업이 죽으면 이전 결과가 그대로 남는다',
              day1('u') + f'{W1} $d >/dev/null 2>&1; echo "b$d 1x" >> /srv/lab/b1/orders/$d.txt; ! {W1} $d >/dev/null 2>&1 && cmp -s /tmp/b1.want /srv/lab/b1/report/$d.txt'),
          chk('죽은 뒤 입력을 고쳐 다시 돌리면 새 입력의 결과만 남는다',
              day1('v') + f'echo "b$d 1x" >> /srv/lab/b1/orders/$d.txt; {W1} $d >/dev/null 2>&1; sed -i "s/^b$d 1x$/b$d 10/" /srv/lab/b1/orders/$d.txt; {W1} $d >/dev/null 2>&1; '
              f'printf "a$d 500\\nb$d 60\\nc$d 7\\n" | cmp -s - /srv/lab/b1/report/$d.txt')])

# ---------------------------------------------------------------- 2 처리할 날짜를 입력으로
DAILY2 = ("#!/bin/sh\n# 일별 주문 집계. 매일 새벽 예약 실행(입력 없이). 결과: report/날짜.txt 에 \"건수 합계\"\n"
          "# 입력: orders/날짜.txt 의 한 줄은 \"가게 금액\"\n"
          "D=/srv/lab/b2\n"
          "d=$(date -d yesterday +%F)\n"
          "awk '{n++; s += $2} END {print n + 0, s + 0}' $D/orders/$d.txt > $D/report/$d.tmp && mv $D/report/$d.tmp $D/report/$d.txt\n")
S2 = up('b2', [('daily.sh', DAILY2)], ['orders', 'report'],
        "printf 'east 300\\nwest 50\\n' > /srv/lab/b2/orders/2026-11-28.txt; printf 'east 10\\n' > /srv/lab/b2/orders/$(date -d yesterday +%F).txt")
W2 = '/srv/lab/b2/daily.sh'
b.nt('실패한 날을 다음 날 다시 돌릴 방법이 없다',
     f'`{W2}` 를 고쳐서 **처리할 날짜를 첫 번째 입력으로 받게** 하세요. 입력이 없으면 지금처럼 어제 날짜를 처리합니다.\n\n'
     f'- 11월 28일 작업이 실패해서 그날만 다시 돌려야 합니다: `{W2} 2026-11-28; cat /srv/lab/b2/report/2026-11-28.txt` 가 `2 350` 을 보여야 합니다.\n'
     '- 매일 새벽 예약 실행은 입력 없이 `daily.sh` 만 부릅니다.',
     '날짜를 정하는 줄 `d=$(date -d yesterday +%F)` 하나만 바꾸면 됩니다. 셸의 `${1:-기본값}` 은 첫 번째 입력이 비었을 때만 기본값을 씁니다.',
     f"sed -i 's/^d=.*/d=${{1:-$(date -d yesterday +%F)}}/' {W2}\n"
     f"{W2} 2026-11-28; cat /srv/lab/b2/report/2026-11-28.txt\n\n"
     "# 날짜를 입력으로 받으면 언제 돌려도 같은 날을 처리한다. 실패한 날을 다시 돌리거나 지난 날짜를 채울 수 있고, 예약 실행은 입력 없이 어제를 처리한다",
     S2, [chk('지난 날짜를 입력으로 주면 그날을 집계한다',
              f'd=$(date -d "2026-01-01 +$(( 1$(date +%N) % 300 )) day" +%F); printf "x 120\\ny 30\\nx 1\\n" > /srv/lab/b2/orders/$d.txt; rm -f /srv/lab/b2/report/$d.txt; '
              f'{W2} $d >/dev/null 2>&1; [ "$(cat /srv/lab/b2/report/$d.txt)" = "3 151" ]'),
          chk('입력이 없으면 어제를 집계한다',
              f'y=$(date -d yesterday +%F); n=$(( 1$(date +%N) % 900 + 1 )); echo "z $n" > /srv/lab/b2/orders/$y.txt; rm -f /srv/lab/b2/report/$y.txt; '
              f'{W2} >/dev/null 2>&1; [ "$(cat /srv/lab/b2/report/$y.txt)" = "1 $n" ]')])

# ---------------------------------------------------------------- 3 성공 기록만 보고 판단
CHECK3 = ("#!/bin/sh\n# 정산 감시. 매시간 실행. 정산이 26시간 넘게 끝나지 않았으면 ALERT 를 찍고 1 로 끝낸다.\n"
          "# status.log 한 줄: \"YYYY-MM-DD HH:MM:SS ok\" 또는 \"YYYY-MM-DD HH:MM:SS fail\" (정산 작업이 끝날 때 남긴다)\n"
          "D=/srv/lab/b3\n"
          "last=$(tail -1 $D/status.log 2>/dev/null | cut -c1-19)\n"
          "[ -n \"$last\" ] || { echo ALERT; exit 1; }\n"
          "age=$(( $(date +%s) - $(date -d \"$last\" +%s) ))\n"
          "if [ $age -lt 93600 ]; then echo OK; else echo ALERT; exit 1; fi\n")
def ago(h, st):  # h 시간 전 기록 한 줄
    return f'"$(date -d "-{h} hour" "+%F %T") {st}"'
S3 = up('b3', [('check.sh', CHECK3)], [],
        f"printf '%s\\n' {ago(74, 'ok')} {ago(50, 'fail')} {ago(26, 'fail')} {ago(2, 'fail')} > /srv/lab/b3/status.log")
W3 = '/srv/lab/b3/check.sh'
L3 = '/srv/lab/b3/status.log'
b.nt('정산이 사흘째 실패하는데 감시는 OK 라고 한다',
     f'`{W3}` 를 고쳐서 **`ok` 로 끝난 줄 중 마지막 기록의 시각으로** 판단하게 하세요. 26시간 안에 `ok` 기록이 있으면 `OK`, 없으면 `ALERT` 를 찍고 1 로 끝납니다.\n\n'
     f'- 지금 상태 확인: `cat {L3}; {W3}` (마지막 성공은 사흘 전인데 `OK` 가 나옵니다)\n'
     '- 채점은 `status.log` 를 여러 모양으로 바꿔 넣고 돌려 봅니다. `ok` 기록이 한 줄도 없으면 `ALERT` 입니다.',
     '`last=` 줄의 `tail -1` 은 결과와 상관없이 마지막 줄을 읽습니다. 그 앞에 `grep \' ok$\'` 를 두어 `ok` 로 끝나는 줄만 남긴 뒤 마지막 줄을 읽으면 됩니다.',
     f"sed -i \"s|^last=.*|last=\\$(grep ' ok\\$' \\$D/status.log 2>/dev/null \\| tail -1 \\| cut -c1-19)|\" {W3}\n"
     f"{W3}\n\n"
     "# 실패 기록도 \"작업이 돌았다\" 는 신호일 뿐 일이 끝났다는 뜻이 아니다. 감시는 성공 기록의 시각만 보고, 작업이 죽었든 실패했든 아예 돌지 않았든 같은 방법으로 알아차린다",
     S3, [chk('최근 기록이 실패뿐이면 ALERT 를 찍고 1 로 끝난다',
              f"printf '%s\\n' {ago(40, 'ok')} {ago(3, 'fail')} > {L3}; o=$({W3} 2>/dev/null); r=$?; [ \"$o\" = ALERT ] && [ $r = 1 ]"),
          chk('최근 성공 뒤에 실패가 있어도 26시간 안의 성공이면 OK 다',
              f"printf '%s\\n' {ago(30, 'fail')} {ago(5, 'ok')} {ago(1, 'fail')} > {L3}; o=$({W3} 2>/dev/null); r=$?; [ \"$o\" = OK ] && [ $r = 0 ]"),
          chk('성공 기록이 한 줄도 없으면 ALERT 다',
              f"printf '%s\\n' {ago(2, 'fail')} > {L3}; o=$({W3} 2>/dev/null); r=$?; [ \"$o\" = ALERT ] && [ $r = 1 ]"),
          chk('오래된 성공만 있으면 ALERT 다',
              f"printf '%s\\n' {ago(30, 'ok')} > {L3}; o=$({W3} 2>/dev/null); r=$?; [ \"$o\" = ALERT ] && [ $r = 1 ]")])

# 4
b.choice('임시 파일을 /tmp 에 쓰고 옮겼더니 가끔 반쪽 결과를 읽는다',
         '1번 실습과 같은 집계 작업에서 임시 파일을 `/tmp/report.tmp` 에 다 쓴 뒤 `mv` 로 `/data/report/` 에 옮기게 했습니다. 그런데 결과를 5초마다 읽는 대시보드가 가끔 줄이 모자란 결과를 보여 줍니다. `/tmp` 와 `/data` 는 서로 다른 디스크입니다. 왜 그럴까요?',
         '`mv` 가 "이름만 바꾸기" 로 끝나려면 어떤 조건이 필요할까요?',
         ['파일 시스템이 다르면 `mv` 는 복사한 뒤 지우는 것이라, 복사 중인 파일이 보인다',
          '`mv` 는 언제나 내용을 복사하므로, 임시 파일을 어디에 두어도 반쪽 결과가 보일 수 있다',
          '대시보드가 5초마다 읽어서 생기는 일이니, 읽는 간격을 1분으로 늘리면 사라진다',
          '`/tmp` 는 재부팅 때 비워지는 곳이라 옮기는 도중에 파일 일부가 지워진 것이다'], 0,
         '같은 파일 시스템 안의 `mv` 는 이름만 바꾸므로 읽는 쪽은 옛 파일 아니면 새 파일만 봅니다. 파일 시스템이 다르면 `mv` 는 새 자리에 내용을 써 나간 뒤 원본을 지우므로, 그사이 읽으면 쓰는 중인 파일이 보입니다. 그래서 임시 파일은 결과와 같은 폴더(같은 파일 시스템)에 둡니다. '
         '`mv` 가 늘 복사하는 것은 아니고, 읽는 간격을 늘려도 겹칠 확률만 줄어듭니다. `/tmp` 는 재부팅 때 비워질 수 있지만 옮기는 도중에 지워지지는 않습니다.')
# 5
b.fill('26시간을 초로 적기', '3번 실습의 감시는 마지막 성공이 26시간보다 오래됐는지 초 단위로 비교합니다. 빈칸에 들어갈 수를 고르세요.', '1시간은 3600초입니다.',
       'if [ $age -lt {0} ]; then echo OK; else echo ALERT; exit 1; fi', ['93600', '86400', '9360', '1560'], [0],
       '26시간은 26 × 3600 = 93600초입니다. 매일 한 번 도는 작업에 24시간(86400초)이 아니라 26시간을 두는 것은, 작업이 평소보다 조금 늦게 끝나는 날에 잘못 알리지 않게 여유를 두려는 것입니다. '
       '9360초는 2시간 36분, 1560초는 26분입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 결과를 임시 파일(.tmp)에 모두 쓴 뒤 mv 로 바꾼다. 다시 돌려도 덧붙지 않고 새로 바뀐다
```edit /srv/lab/b1/daily.sh
 d=$1
+rm -f $D/report/$d.tmp
 for shop in $(cut -d' ' -f1 $D/orders/$d.txt | sort -u); do
```

```edit /srv/lab/b1/daily.sh
   done
-  echo "$shop $sum" >> $D/report/$d.txt
+  echo "$shop $sum" >> $D/report/$d.tmp
 done
+mv $D/report/$d.tmp $D/report/$d.txt
```

rm -f /srv/lab/b1/report/2026-11-30.txt; /srv/lab/b1/daily.sh 2026-11-30; /srv/lab/b1/daily.sh 2026-11-30; cat /srv/lab/b1/report/2026-11-30.txt

# 결과를 다 만든 뒤에 한 번에 옮기면, 중간에 죽어도 이전 결과가 남고 다시 돌리면 처음부터 같은 결과가 만들어진다. 같은 파일 시스템 안의 mv 는 이름만 바꾸므로 읽는 쪽이 반쯤 쓴 파일을 보지 않는다''',
    2: '''# 날짜를 인자로 받으면 그 날짜를, 없으면 어제를 쓴다
```edit /srv/lab/b2/daily.sh
 D=/srv/lab/b2
-d=$(date -d yesterday +%F)
+d=${1:-$(date -d yesterday +%F)}
 awk '{n++; s += $2} END {print n + 0, s + 0}' $D/orders/$d.txt > $D/report/$d.tmp && mv $D/report/$d.tmp $D/report/$d.txt
```

/srv/lab/b2/daily.sh 2026-11-28; cat /srv/lab/b2/report/2026-11-28.txt

# 날짜를 입력으로 받으면 언제 돌려도 같은 날을 처리한다. 실패한 날을 다시 돌리거나 지난 날짜를 채울 수 있고, 예약 실행은 입력 없이 어제를 처리한다''',
    3: '''# 마지막 줄이 아니라, 성공(ok)으로 끝난 줄 가운데 마지막 것을 본다
```edit /srv/lab/b3/check.sh
 D=/srv/lab/b3
-last=$(tail -1 $D/status.log 2>/dev/null | cut -c1-19)
+last=$(grep ' ok$' $D/status.log 2>/dev/null | tail -1 | cut -c1-19)
 [ -n "$last" ] || { echo ALERT; exit 1; }
```

/srv/lab/b3/check.sh

# 실패 기록도 "작업이 돌았다" 는 신호일 뿐 일이 끝났다는 뜻이 아니다. 감시는 성공 기록의 시각만 보고, 작업이 죽었든 실패했든 아예 돌지 않았든 같은 방법으로 알아차린다'''
})

if __name__ == '__main__':
    preview(b)
