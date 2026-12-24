import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1366: 시스템 설계 단원 99(시계와 순서) 쉬운 실습 — 퀴즈 929·실습 1289 뒤에 둔다. 실습 4개 + 퀴즈 2개.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   2026-12-02 규칙 "퀴즈로 배웠으면 실습을 해주는 구조". 929 의 2번(미래의 현지 약속)·3번(서머타임 날의 예약)·6·7번(시각에 UTC 와의 차이 붙이기)을 손으로 한다.
#   929:1(커밋 대기)은 1289:4 가, 929:4·5(윤초·시계 차이)는 1289:3·931:2 가 이미 실습으로 다룬다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations·DB 를 TZ=·EST5EDT·M3.2.0·서머타임·-Iseconds·%:z·CONVERT_TZ·현지 시각·시간대 로 grep):
#   DB 560:6·7·793:7(TIMESTAMP 와 시간대, CONVERT_TZ, 시간대 표) — SQL 이고, 여기서는 셸 date 와 POSIX TZ 규칙만 쓴다.
#   리눅스 662:5·6(epoch 를 서울·UTC 로 읽기, 서울 시각 보고로 로그 자르기, TZ=KST-9) — 고정 오프셋 하나다. 여기서는 서머타임 규칙이 있는 시간대에서
#     날짜마다 오프셋이 바뀌는 것(1·3·4번)과 없는 시각·두 번 오는 시각(2번)이 중심이고, 662 의 문장·소재(epoch 읽기, 시각 범위로 자르기)를 다시 쓰지 않는다.
#   1128:2(받는 사람 현지 시각 8~21시, CONVERT_TZ 고정 오프셋) — 고정 오프셋, SQL. 668:7(다음 토요일 03:00) — 서머타임 없음.
#   931:2(시계가 다른 세 서비스 로그 — 램포트 시계)·931:3(토큰 시각 허용 오차) — 시계 "차이" 문제다. 4번은 시계는 맞고 시간대 표기만 없는 로그다.
#   929:7(퀴즈, %z 빈칸) — 3번은 빈칸이 아니라 로거를 고치고, 채점이 서머타임 전후·30분·음수 시간대에서 찍힌 값을 다시 읽어 순간을 대조한다.
# 샌드박스 etude-linux(ubuntu 22.04): sh=dash, python3 없음, **시간대 데이터(/usr/share/zoneinfo)가 없다**. 그래서 이름(Europe/London) 대신
#   POSIX TZ 규칙 문자열(예: EST5EDT,M3.2.0,M11.1.0)을 쓴다. 이 규칙으로 GNU date 가 서머타임을 계산하는 것은 컨테이너에서 확인했다
#   (2027-03-14 02:30 뉴욕은 invalid date, 2027-11-07 01:30 은 EDT·EST 두 순간, CET 02:30 은 2027-03-28 없음·2027-10-31 두 번).
#   2번 채점표(규칙·시각·연도별 없는 날·두 번 오는 날)는 이 컨테이너에서 하루씩 돌려 얻은 값이다.
# 학습자는 root. 채점은 값·이름·날짜를 매번 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

RND = 'r=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); '
NY, LON, CET, SYD, NZ, KST = 'EST5EDT,M3.2.0,M11.1.0', 'GMT0BST,M3.5.0/1,M10.5.0', 'CET-1CEST,M3.5.0,M10.5.0/3', 'AEST-10AEDT,M10.1.0,M4.1.0/3', 'NZST-12NZDT,M9.5.0,M4.1.0/3', 'KST-9'

b = SetBuilder(1366, '시간대와 서머타임 실습: 규칙이 바뀐 나라의 내년 회의, 서머타임 날 건너뛰거나 두 번 도는 새벽 작업, UTC 와의 차이를 붙인 로그, 시간대 없는 세 서버 로그 합치기',
               '시간대 규칙이 있는 시각을 셸 date 로 직접 다룹니다. 앞으로의 약속을 현지 시각과 지역으로 저장해 규칙이 바뀌어도 맞추고, 서머타임 때문에 없거나 두 번 오는 새벽 시각을 찾고, '
               '로그에 UTC 와의 차이를 붙이고, 시간대 없이 찍힌 여러 서버의 로그를 UTC 한 줄로 합칩니다.',
               'linux', '시스템 설계', 99, 0, '🌐',
               [{"title": "GNU C Library: TZ 변수 (POSIX 규칙 문자열)", "url": "https://www.gnu.org/software/libc/manual/html_node/TZ-Variable.html"},
                {"title": "GNU coreutils: date 의 -I(--iso-8601) 와 %:z", "url": "https://www.gnu.org/software/coreutils/manual/html_node/date-invocation.html"},
                {"title": "Jon Skeet: Storing UTC is not a silver bullet", "url": "https://codeblog.jonskeet.uk/2019/03/27/storing-utc-is-not-a-silver-bullet/"},
                {"title": "RFC 3339: Date and Time on the Internet (UTC 와의 차이 표기)", "url": "https://www.rfc-editor.org/rfc/rfc3339"}], 1366)
b.use_case = '앞으로의 약속은 현지 시각과 지역으로 저장하고, 서머타임 날의 예약 작업을 미리 찾고, 로그 시각에 UTC 와의 차이를 붙여 여러 서버 로그를 맞출 수 있어요.'

TZNOTE = ('이 연습 환경에는 시간대 데이터가 없어 `Europe/London` 같은 이름 대신 POSIX 규칙 문자열을 씁니다. '
          '예: `EST5EDT,M3.2.0,M11.1.0` = 표준시 EST 는 UTC−5, 서머타임 EDT 는 3월 둘째 일요일 2시에 시작해 11월 첫째 일요일 2시에 끝남. '
          '`TZ=\'규칙\' date ...` 처럼 앞에 붙이면 그 규칙으로 계산합니다.')

# ---------------------------------------------------------------- 1 미래의 현지 약속
D1 = '/srv/lab/t1'
ZONES1 = f'london {LON}\nnewyork {NY}\nseoul {KST}\nsydney {SYD}\n'
BOOK1 = f'''#!/bin/sh
# 사용: book.sh 예약번호 "YYYY-MM-DD HH:MM" 지역 -> 그 지역 현지 시각으로 회의를 잡는다
# 지역별 시간대 규칙은 zones (한 줄 = "지역 POSIX규칙"). 나라가 서머타임을 바꾸면 운영팀이 이 파일을 고친다
D={D1}
rule=$(awk -v z="$3" '$1 == z {{print $2}}' $D/zones)
[ -n "$rule" ] || {{ echo "모르는 지역: $3" >&2; exit 1; }}
s=$(TZ="$rule" date -d "$2" +%s) || exit 1
# 저장은 UTC 로 바꿔서 한다
echo "$1 $(date -u -d @$s +%FT%TZ)" >> $D/db.txt
'''
WHEN1 = f'''#!/bin/sh
# 사용: when.sh 예약번호 -> 회의가 열리는 순간(UTC, 2027-04-01T09:00:00Z 모양) 한 줄. 알림은 이 값으로 보낸다
awk -v id="$1" '$1 == id {{print $2}}' {D1}/db.txt | tail -1
'''
S1 = up('t1', [('zones', ZONES1), ('book.sh', BOOK1), ('when.sh', WHEN1)], f': > {D1}/db.txt')
EX = 'ex() { s=$(TZ="$1" date -d "$2" +%s) && date -u -d @$s +%FT%TZ; }; '
P1 = (f'D={D1}; ' + RND + EX + f'printf "{ZONES1.replace(chr(10), chr(92) + "n")}" > $D/zones; : > $D/db.txt; '
      'L="2027-$(printf %02d $((r % 6 / 3 + 3)))-$(printf %02d $(( r % 6 / 3 == 0 ? 29 + r % 3 : 1 + r % 3 ))) $(printf %02d $((9 + r % 8))):00"; '
      'N="2027-07-$(printf %02d $((5 + r / 9 % 20))) $(printf %02d $((8 + r / 5 % 10))):30"; '
      'Y="2027-05-$(printf %02d $((3 + r / 13 % 20))) 1$((r / 7 % 8)):15"; K="2027-01-$(printf %02d $((10 + r / 11 % 15))) 09:45"; '
      'a=a$r; b=b$r; c=c$r; d=d$r; ')
BOOKALL1 = '$D/book.sh $a "$L" london && $D/book.sh $b "$N" newyork && $D/book.sh $c "$Y" sydney && $D/book.sh $d "$K" seoul && '
SOL1 = f'''cd {D1}; cat zones; ./book.sh m1 "2027-04-01 10:00" london; ./when.sh m1; cat db.txt
cat > {D1}/book.sh <<'EOF'
#!/bin/sh
# 사용: book.sh 예약번호 "YYYY-MM-DD HH:MM" 지역 -> 그 지역 현지 시각으로 회의를 잡는다
D={D1}
rule=$(awk -v z="$3" '$1 == z {{print $2}}' $D/zones)
[ -n "$rule" ] || {{ echo "모르는 지역: $3" >&2; exit 1; }}
TZ="$rule" date -d "$2" +%s >/dev/null || exit 1
# 앞으로의 약속은 사람이 정한 현지 시각과 지역을 그대로 저장한다
echo "$1|$2|$3" >> $D/db.txt
EOF
cat > {D1}/when.sh <<'EOF'
#!/bin/sh
# 사용: when.sh 예약번호 -> 회의가 열리는 순간(UTC) 한 줄. 지금의 zones 규칙으로 그때그때 계산한다
D={D1}
line=$(awk -F'|' -v id="$1" '$1 == id' $D/db.txt | tail -1)
[ -n "$line" ] || exit 1
lt=$(echo "$line" | cut -d'|' -f2); zone=$(echo "$line" | cut -d'|' -f3)
rule=$(awk -v z="$zone" '$1 == z {{print $2}}' $D/zones)
s=$(TZ="$rule" date -d "$lt" +%s) || exit 1
date -u -d @$s +%FT%TZ
EOF
: > db.txt; ./book.sh m1 "2027-04-01 10:00" london; ./when.sh m1
sed -i 's|^london .*|london GMT0BST,M4.1.0/1,M10.5.0|' zones; ./when.sh m1    # 규칙이 바뀌어도 런던 10시 그대로

# 이미 지난 일은 일어난 순간(UTC)이 사실이지만, 앞으로의 약속은 "런던 시각 10시" 라는 사람의 약속이 사실이다
# UTC 로 미리 바꿔 두면 그 순간의 규칙이 굳어 버려서, 나라가 서머타임을 바꾸면 약속이 한 시간 어긋난다. 현지 시각 + 지역으로 두고 쓸 때 계산한다
# 서머타임이 시작하는 날의 없는 시각(02:30 등)은 date 가 invalid date 로 거절하니, 잡을 때 사람에게 다시 묻는다'''
b.nt('나라가 서머타임을 바꾸자 내년 회의가 한 시간 어긋난다',
     f'회의 예약 `{D1}/book.sh` 는 지역의 현지 시각으로 받은 회의를 **UTC 로 바꿔** `db.txt` 에 저장하고, 알림은 `when.sh` 가 돌려주는 UTC 순간에 갑니다. '
     f'그런데 영국이 서머타임 시작일을 바꿔(가정) 운영팀이 `{D1}/zones` 의 런던 규칙을 고치자, 이미 잡아 둔 다음 달 "런던 10시" 회의의 알림이 한 시간 어긋났습니다.\n\n'
     f'{TZNOTE}\n\n'
     '`book.sh` 와 `when.sh` 를 고쳐 다음처럼 동작하게 하세요. 사용법과 `when.sh` 의 출력 모양(`2027-04-01T09:00:00Z`)은 그대로입니다.\n\n'
     '- `book.sh` 는 `db.txt` 에 `예약번호|현지시각|지역` 한 줄을 붙입니다(예: `m1|2027-04-01 10:00|london`). 모르는 지역이나 그 날 없는 현지 시각이면 지금처럼 저장하지 않고 실패합니다.\n'
     '- `when.sh` 는 부를 때마다 **지금의** `zones` 규칙으로 현지 시각을 UTC 순간으로 바꿉니다.\n\n'
     f'- 지금 상태 확인: `cd {D1}; ./book.sh m1 "2027-04-01 10:00" london; ./when.sh m1; sed -i "s|^london .*|london GMT0BST,M4.1.0/1,M10.5.0|" zones; ./when.sh m1` '
     '(규칙을 바꿔도 09:00Z 그대로라, 서머타임이 아직 시작하지 않은 런던에서는 9시에 알림이 갑니다)\n'
     '- 채점은 여러 지역에 회의를 잡은 뒤 `zones` 의 규칙을 바꿔 가며 `when.sh` 를 부릅니다.',
     '`TZ="$rule" date -d "2027-04-01 10:00" +%s` 가 그 규칙에서 현지 시각의 순간(1970년부터 센 초)이고, `date -u -d @초 +%FT%TZ` 가 그 순간의 UTC 표기입니다. '
     '`book.sh` 에서는 이 계산을 확인용으로만 하고(없는 시각이면 실패), 저장은 받은 값 그대로 합니다. `when.sh` 는 `awk -F\'|\'` 나 `cut -d\'|\'` 로 칸을 나누고, 지역으로 `zones` 에서 규칙을 다시 찾으세요.',
     SOL1, S1,
     [chk('네 지역에 잡은 회의의 UTC 순간이 맞고, 저장은 현지 시각과 지역이다',
          P1 + BOOKALL1 + '[ "$($D/when.sh $a)" = "$(ex "' + LON + '" "$L")" ] && [ "$($D/when.sh $b)" = "$(ex "' + NY + '" "$N")" ] && '
          '[ "$($D/when.sh $c)" = "$(ex "' + SYD + '" "$Y")" ] && [ "$($D/when.sh $d)" = "$(ex "' + KST + '" "$K")" ] && '
          'grep -Fxq "$a|$L|london" $D/db.txt && grep -Fxq "$b|$N|newyork" $D/db.txt && [ "$(wc -l < $D/db.txt)" = 4 ]'),
      chk('잡은 뒤 지역 규칙이 바뀌면 현지 시각은 그대로이고 UTC 순간이 바뀐다',
          P1 + BOOKALL1 + 'o1=$($D/when.sh $a); o2=$($D/when.sh $b); '
          'sed -i "s|^london .*|london GMT0BST,M4.1.0/1,M10.5.0|; s|^newyork .*|newyork EST5|" $D/zones; '
          'n1=$($D/when.sh $a); n2=$($D/when.sh $b); '
          '[ "$n1" = "$(ex GMT0BST,M4.1.0/1,M10.5.0 "$L")" ] && [ "$n2" = "$(ex EST5 "$N")" ] && [ "$n1" != "$o1" ] && [ "$n2" != "$o2" ] && '
          '[ "$($D/when.sh $c)" = "$(ex "' + SYD + '" "$Y")" ]'),
      chk('그 날 없는 현지 시각과 모르는 지역은 저장하지 않는다',
          P1 + '$D/book.sh $a "2027-03-14 02:$((10 + r % 40))" newyork 2>/dev/null; e1=$?; $D/book.sh $b "$K" mars$r 2>/dev/null; e2=$?; '
          '$D/book.sh $c "$K" seoul && [ $e1 -ne 0 ] && [ $e2 -ne 0 ] && [ "$(cat $D/db.txt)" = "$c|$K|seoul" ]')])

# ---------------------------------------------------------------- 2 서머타임 날 건너뛰거나 두 번 도는 새벽 작업
D2 = '/srv/lab/t2'
# 이 컨테이너에서 dstdays 기준 풀이로 하루씩 돌려 얻은 값 (규칙|시각|연도|없는 날|두 번 오는 날)
HIT = [f'{NY}|02:30|2027|2027-03-14|-', f'{NY}|01:30|2027|-|2027-11-07', f'{NY}|02:30|2028|2028-03-12|-', f'{NY}|01:30|2029|-|2029-11-04',
       f'{CET}|02:30|2027|2027-03-28|2027-10-31', f'{CET}|02:30|2028|2028-03-26|2028-10-29', f'{CET}|02:30|2029|2029-03-25|2029-10-28',
       f'{LON}|01:30|2027|2027-03-28|2027-10-31', f'{LON}|01:30|2028|2028-03-26|2028-10-29',
       f'{SYD}|02:30|2027|2027-10-03|2027-04-04', f'{SYD}|02:30|2028|2028-10-01|2028-04-02', f'{SYD}|02:30|2029|2029-10-07|2029-04-01',
       f'{NZ}|02:30|2027|2027-09-26|2027-04-04', f'{NZ}|02:30|2028|2028-09-24|2028-04-02']
MISS = [f'{NY}|03:30|2027|-|-', f'{NY}|00:30|2028|-|-', f'{CET}|01:30|2027|-|-', f'{CET}|03:30|2029|-|-', f'{LON}|02:30|2028|-|-',
        f'{SYD}|01:30|2027|-|-', f'{NZ}|03:30|2029|-|-']
NODST = [f'{KST}|02:30|2027|-|-', f'{KST}|01:30|2028|-|-', 'UTC0|02:30|2029|-|-']
def pick(lst, var):
    return f'{var}=$(echo "{" ".join(lst)}" | tr " " "\\n" | sed -n "$(( $(od -An -N2 -tu2 /dev/urandom | tr -d " ") % {len(lst)} + 1 ))p"); '
RUN2 = ('run2() { ru=$(echo "$1" | cut -d"|" -f1); tm=$(echo "$1" | cut -d"|" -f2); yr=$(echo "$1" | cut -d"|" -f3); sk=$(echo "$1" | cut -d"|" -f4); tw=$(echo "$1" | cut -d"|" -f5); '
        f'[ "$({D2}/dstdays.sh "$ru" $tm $yr 2>/dev/null)" = "$(printf "skip %s\\ntwice %s" $sk $tw)" ]; }}; ')
CUST2 = f'acme {NY} 02:30\nbeta {CET} 02:30\ncoral {LON} 01:30\ndelta {SYD} 02:30\nember {KST} 02:30\n'
DST2 = ('#!/bin/sh\n# 사용: dstdays.sh "POSIX규칙" HH:MM 연도\n'
        '# -> "skip 날짜" 줄(그 해 현지 HH:MM 이 없는 날), "twice 날짜" 줄(현지 HH:MM 이 두 번 오는 날). 없으면 날짜 자리에 -\n# TODO\n')
S2 = up('t2', [('customers', CUST2), ('dstdays.sh', DST2)])
SOL2 = f'''cat {D2}/customers
TZ='{NY}' date -d '2027-03-14 02:30'                                   # invalid date: 이 시각이 없다
TZ='{NY}' date -d '2027-11-07 01:30' '+%F %T %Z'; TZ='{NY}' date -d @$(( $(TZ='{NY}' date -d '2027-11-07 01:30' +%s) + 3600 )) '+%F %T %Z'   # 01:30 이 두 번
cat > {D2}/dstdays.sh <<'EOF'
#!/bin/sh
# 사용: dstdays.sh "POSIX규칙" HH:MM 연도
export TZ="$1"; t=$2; y=$3
skip=-; twice=-
d="$y-01-01"
while [ "${{d%%-*}}" = "$y" ]; do
  if s=$(date -d "$d $t" +%s 2>/dev/null); then
    # 한 시간 앞이나 뒤의 순간도 같은 현지 날짜·시각으로 보이면 그 시각이 두 번 온다
    for k in 3600 -3600; do
      [ "$(date -d @$((s + k)) '+%F %H:%M')" = "$d $t" ] && twice=$d
    done
  else
    skip=$d
  fi
  d=$(date -d "$d + 1 day" +%F)
done
echo "skip $skip"
echo "twice $twice"
EOF
chmod +x {D2}/dstdays.sh
while read name rule t; do echo "$name $t: $({D2}/dstdays.sh "$rule" $t 2027 | paste -sd' ')"; done < {D2}/customers

# 서머타임이 시작하는 날에는 시계가 한 시간 건너뛰어 그 사이의 현지 시각이 없고, 끝나는 날에는 한 시간이 되풀이되어 그 사이 시각이 두 번 온다
# 건너뛰는·되풀이되는 시간은 나라마다 다르다(뉴욕은 2시대가 없고 1시대가 두 번, 중부 유럽은 2시대가 없고 2시대가 두 번)
# 벽시계로 도는 작업은 이 날 0번이나 2번 돈다. 하루 한 번이어야 하는 작업은 UTC 로 걸거나, "그 날짜에 이미 돌았는지" 를 기록해 막는다'''
b.nt('서머타임이 바뀌는 날 새벽 작업이 건너뛰거나 두 번 도는 날 찾기',
     f'우리 스케줄러는 고객사마다 **현지 벽시계가 고른 시각(HH:MM)을 가리킬 때마다** 정산을 돌립니다. 서머타임이 시작하는 날에는 그 시각이 없어 한 번도 안 돌고, 끝나는 날에는 두 번 돌 수 있습니다. '
     f'내년 운영 계획에 넣으려고 그런 날을 미리 찾는 스크립트 `{D2}/dstdays.sh "규칙" HH:MM 연도` 를 완성하세요.\n\n'
     f'{TZNOTE}\n\n'
     '- 출력은 두 줄입니다: `skip 날짜`(그 해에 현지 HH:MM 이 없는 날), `twice 날짜`(현지 HH:MM 이 두 번 오는 날). 그런 날이 없으면 날짜 자리에 `-` 를 씁니다. 날짜는 `2027-03-14` 모양이고, 한 해에 각각 많아야 하루라고 봅니다.\n'
     '- 규칙·시각·연도는 어떤 것이든 올 수 있습니다(남반구는 서머타임이 10월쯤 시작해 4월쯤 끝납니다). 시각은 정각이 아닌 `:30` 같은 값입니다.\n\n'
     f'- 고객사 목록: `cat {D2}/customers` (한 줄 = `이름 규칙 시각`)\n'
     f'- 손으로 확인: `TZ=\'{NY}\' date -d \'2027-03-14 02:30\'`\n'
     '- 채점은 여러 규칙·시각·연도로 스크립트를 돌려 봅니다.',
     '1월 1일부터 `date -d "$d + 1 day" +%F` 로 하루씩 넘기며 봅니다. `date -d "날짜 HH:MM" +%s` 가 실패(`invalid date`)하면 그 날은 그 시각이 없습니다. '
     '성공했으면 얻은 순간에 3600초를 더하거나 뺀 순간을 `date -d @초 \'+%F %H:%M\'` 로 찍어 보세요. 같은 날짜·시각이 또 나오면 그 시각이 두 번 옵니다. '
     '스크립트 안에서 `export TZ="$1"` 을 해 두면 date 마다 붙이지 않아도 됩니다.',
     SOL2, S2,
     [chk('서머타임이 바뀌는 규칙과 시각에서 건너뛰는 날과 두 번 오는 날이 맞다',
          RUN2 + pick(HIT, 'c1') + pick(HIT, 'c2') + 'run2 "$c1" && run2 "$c2"'),
      chk('그런 날이 없는 시각과 서머타임이 없는 지역에서는 - 를 쓴다',
          RUN2 + pick(MISS, 'c1') + pick(NODST, 'c2') + 'run2 "$c1" && run2 "$c2"')])

# ---------------------------------------------------------------- 3 로그에 UTC 와의 차이 붙이기
D3 = '/srv/lab/t3'
LOG3 = f'''#!/bin/sh
# 사용: log.sh 메시지 -> app.log 에 "시각 메시지" 한 줄을 붙인다
# 이 서버의 시간대 설정(흉내): tz 파일의 POSIX 규칙. LOG_EPOCH(1970년부터 센 초)를 주면 지금 대신 그 순간으로 찍는다(연습·채점용)
export TZ="$(cat {D3}/tz)"
t=${{LOG_EPOCH:-$(date +%s)}}
echo "$(date -d @$t '+%F %T') $*" >> {D3}/app.log
'''
S3 = up('t3', [('log.sh', LOG3)], f'echo "{CET}" > {D3}/tz; : > {D3}/app.log')
ZS3 = [CET, NY, LON, NZ, SYD, KST, 'IST-5:30', '<-03>3']
# 서머타임 안과 밖의 순간 하나씩(2027-01 과 2027-07 의 아무 때)
T3 = 'w=$(( 1798761600 + r % 2500000 )); s=$(( 1814400000 + r / 3 % 2500000 )); '
LAST3 = f'tail -1 {D3}/app.log'
OK3 = ('ok3() { line=$(' + LAST3 + '); st=${line%% *}; [ "$line" = "$st $2" ] && echo "$st" | grep -Eqx "[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2}" && '
       '[ "$(date -d "$st" +%s)" = "$1" ] && [ "${st#*T??:??:??}" = "$(TZ="$z" date -d @$1 +%:z)" ]; }; ')
SOL3 = f'''cat {D3}/tz; LOG_EPOCH=1799000000 {D3}/log.sh 겨울; LOG_EPOCH=1815000000 {D3}/log.sh 여름; cat {D3}/app.log   # 어느 쪽이 +01:00 이고 +02:00 인지 알 수 없다
sed -i "s/'+%F %T'/-Iseconds/" {D3}/log.sh
LOG_EPOCH=1799000000 {D3}/log.sh 겨울; LOG_EPOCH=1815000000 {D3}/log.sh 여름; {D3}/log.sh 지금; tail -3 {D3}/app.log

# date -Iseconds 는 2027-01-01T10:00:00+01:00 처럼 그 순간의 UTC 와의 차이를 붙인다(%:z 와 같은 표기). 서머타임 동안은 같은 서버라도 차이가 바뀐다
# 그래서 "+01:00" 을 글자로 붙이면 여름 로그가 한 시간 틀린다. 차이가 붙은 시각은 다른 시간대 서버의 로그와도 같은 순간으로 맞춰 볼 수 있다'''
b.nt('로그 시각에 그 순간의 UTC 와의 차이를 붙이기',
     f'`{D3}/log.sh 메시지` 는 `2027-01-15 10:00:03 메시지` 처럼 시간대 없이 로그를 찍어, 다른 나라 서버의 로그와 맞춰 볼 수 없습니다. '
     f'`log.sh` 를 고쳐 시각을 `2027-01-15T10:00:03+01:00 메시지` 처럼 **ISO 8601 모양에 그 순간의 UTC 와의 차이(`+HH:MM`)를 붙여** 찍게 하세요.\n\n'
     f'{TZNOTE}\n\n'
     f'- 이 서버의 시간대는 `{D3}/tz` 의 규칙이고, `LOG_EPOCH` 를 주면 그 순간으로 찍는 부분은 그대로 둡니다. 메시지 부분과 "한 줄 붙이기" 도 그대로입니다.\n'
     '- 같은 서버라도 서머타임 동안은 차이가 바뀝니다(중부 유럽은 겨울 `+01:00`, 여름 `+02:00`). 30분 단위(`+05:30`)나 음수(`-03:00`) 시간대도 맞아야 합니다.\n\n'
     f'- 지금 상태 확인: `LOG_EPOCH=1799000000 {D3}/log.sh 겨울; LOG_EPOCH=1815000000 {D3}/log.sh 여름; cat {D3}/app.log`\n'
     '- 채점은 `tz` 를 여러 규칙으로 바꾸고 서머타임 안팎의 순간을 찍게 한 뒤, 찍힌 시각을 다시 읽어 원래 순간과 같은지 봅니다.',
     'GNU date 는 `-Iseconds`(`--iso-8601=seconds`)로 `2027-01-15T10:00:03+01:00` 모양을 바로 찍습니다. `+%FT%T%:z` 도 같은 모양입니다(`%z` 는 콜론 없는 `+0100`). '
     '`date -d @$t` 뒤의 형식 부분만 바꾸면 됩니다. 확인은 `date -d "2027-01-15T10:00:03+01:00" +%s` 처럼 찍힌 값을 다시 읽어 보세요.',
     SOL3, S3,
     [chk('서머타임 안팎의 순간이 그 순간의 차이를 붙인 ISO 시각으로 찍힌다',
          RND + OK3 + T3 + f'z="{CET}"; echo "$z" > {D3}/tz; LOG_EPOCH=$w {D3}/log.sh w$r && ok3 $w w$r && LOG_EPOCH=$s {D3}/log.sh "s$r x" && ok3 $s "s$r x" && '
          f'z="{NY}"; echo "$z" > {D3}/tz; LOG_EPOCH=$s {D3}/log.sh n$r && ok3 $s n$r && LOG_EPOCH=$w {D3}/log.sh m$r && ok3 $w m$r'),
      chk('30분 단위·음수·남반구 시간대도 맞다',
          RND + OK3 + T3 + 'for z in "IST-5:30" "<-03>3" "' + SYD + '"; do echo "$z" > ' + D3 + '/tz; LOG_EPOCH=$w ' + D3 + '/log.sh q$r && ok3 $w q$r && LOG_EPOCH=$s ' + D3 + '/log.sh p$r && ok3 $s p$r || exit 1; done'),
      chk('LOG_EPOCH 가 없으면 지금 시각으로 찍고, 앞의 줄은 남아 있다',
          RND + OK3 + f'z="{KST}"; echo "$z" > {D3}/tz; n0=$(wc -l < {D3}/app.log); a=$(date +%s); {D3}/log.sh now$r; e=$(date +%s); line=$({LAST3}); st=${{line%% *}}; '
          f'v=$(date -d "$st" +%s) && [ $v -ge $a ] && [ $v -le $e ] && ok3 $v now$r && [ "$(wc -l < {D3}/app.log)" = $((n0 + 1)) ]')])

# ---------------------------------------------------------------- 4 시간대 없는 세 서버 로그를 UTC 한 줄로 합치기
D4 = '/srv/lab/t4'
SRV4 = f'seoul {KST}\nnewyork {NY}\npay UTC0\n'
MERGE4 = ('#!/bin/sh\n# 사용: merge.sh -> servers 의 모든 서버 로그(logs/서버.log)를 "UTC시각 서버 메시지" 줄로, 시각 순서대로\n'
          '# 로그 한 줄 = "YYYY-MM-DD HH:MM:SS 메시지" (그 서버의 현지 시각, 시간대 표기 없음)\n# TODO\n')
# 무작위 순간들을 만들어 서버에 차례로 돌려 가며(k % ns) 현지 시각으로 찍는다. 간격 7000~36999초 24개. 기대값은 순간에서 바로 만든 UTC 줄(시각이 늘 늘어나므로 이미 순서대로)
GEN4 = ('gen4() { rm -rf ' + D4 + '/logs; mkdir -p ' + D4 + '/logs; : > /tmp/.t4want; e=$1; k=0; ns=$(wc -l < ' + D4 + '/servers); '
        'while [ $k -lt 24 ]; do q=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); e=$((e + 7000 + q % 30000)); '
        'set -- $(sed -n "$(( k % ns + 1 ))p" ' + D4 + '/servers); l=$(TZ="$2" date -d @$e "+%F %T"); '
        'if [ "$(TZ="$2" date -d "$l" +%s)" = "$e" ]; then echo "$l req=$q-$k status=ok" >> ' + D4 + '/logs/$1.log; '
        'echo "$(date -u -d @$e +%FT%TZ) $1 req=$q-$k status=ok" >> /tmp/.t4want; fi; k=$((k + 1)); done; }; ')
# 뉴욕 서머타임 시작(2027-03-14 07:00Z = 1805007600) 전후 / 유럽·런던 서머타임 시작(2027-03-28) 전후
# W4A: 시작이 전환 150000~100001초 전이라, 뉴욕(둘째 줄, k=1,4,..,22)의 k=1 은 늘 전환 전(최대 +74000), k=22 는 늘 전환 뒤(최소 23*7000=161000)
W4A = '$(( 1805007600 - 150000 + r % 50000 ))'
W4B = '$(( 1805932800 + r % 200000 ))'
S4 = up('t4', [('servers', SRV4), ('merge.sh', MERGE4)], RND + GEN4 + f'gen4 {W4A}; rm -f /tmp/.t4want')
SOL4 = f'''cat {D4}/servers; head -3 {D4}/logs/*.log
cat > {D4}/merge.sh <<'EOF'
#!/bin/sh
# 사용: merge.sh -> servers 의 모든 서버 로그를 "UTC시각 서버 메시지" 줄로, 시각 순서대로
D={D4}
while read name rule; do
  [ -f $D/logs/$name.log ] || continue
  while read d t msg; do
    s=$(TZ="$rule" date -d "$d $t" +%s)
    echo "$(date -u -d @$s +%FT%TZ) $name $msg"
  done < $D/logs/$name.log
done < $D/servers | LC_ALL=C sort -k1,1 -k2,2
EOF
chmod +x {D4}/merge.sh; {D4}/merge.sh | head

# 시간대 없는 시각은 그 서버의 규칙을 알아야 순간이 된다. 서머타임이 있는 서버는 날짜마다 차이가 달라 고정된 시간을 빼면 틀린다
# UTC 로 바꾼 ISO 시각(끝의 Z)은 글자 순서가 시간 순서와 같아 sort 만으로 합칠 수 있다
# 서머타임이 끝나는 날 되풀이되는 한 시간의 로그는 표기만으로는 두 순간 중 어느 것인지 알 수 없다. 그래서 처음부터 차이를 붙여 찍는다(3번)'''
b.nt('시간대 없이 찍힌 세 서버의 로그를 UTC 한 줄로 합치기',
     f'장애 하나를 쫓으려고 서울·뉴욕·결제 서버의 로그를 시간 순서로 합쳐 보려 합니다. 그런데 세 서버 모두 시간대 표기 없이 **각자 현지 시각**으로 찍었습니다. '
     f'`{D4}/merge.sh` 를 완성해, `{D4}/servers` 의 모든 서버 로그를 UTC 로 바꿔 한 줄씩 시각 순서대로 찍게 하세요.\n\n'
     f'{TZNOTE}\n\n'
     f'- `{D4}/servers` 한 줄 = `서버이름 POSIX규칙`, 로그는 `{D4}/logs/서버이름.log`, 로그 한 줄 = `YYYY-MM-DD HH:MM:SS 메시지`(메시지에는 빈칸이 있을 수 있습니다)\n'
     '- 출력 한 줄 = `YYYY-MM-DDTHH:MM:SSZ 서버이름 메시지`, UTC 시각 순서. 같은 시각이면 서버 이름 순서입니다.\n'
     '- 뉴욕 서버는 서머타임이 있어 날짜에 따라 UTC 와의 차이가 −5시간이거나 −4시간입니다.\n\n'
     f'- 지금 상태 확인: `cat {D4}/servers; head -3 {D4}/logs/*.log`\n'
     '- 채점은 서머타임이 바뀌는 날을 걸친 새 로그를 만들고, 서버를 하나 더 넣어 본 뒤 결과를 비교합니다.',
     '`read d t msg` 는 앞 두 칸을 `d`·`t` 에, 나머지를 모두 `msg` 에 넣습니다. `TZ="규칙" date -d "날짜 시각" +%s` 는 그 규칙에서 현지 시각의 순간(1970년부터 센 초)을, '
     '`date -u -d @초 +%FT%TZ` 는 그 순간의 UTC 표기를 줍니다. 이 UTC 표기는 글자 순서가 시간 순서와 같다는 점을 합칠 때 쓰세요.',
     SOL4, S4,
     [chk('뉴욕 서머타임이 시작하는 날을 걸친 로그가 UTC 순서로 맞게 합쳐진다',
          RND + GEN4 + f'printf "{SRV4.replace(chr(10), chr(92) + "n")}" > {D4}/servers; gen4 {W4A}; out=$({D4}/merge.sh 2>/dev/null); want=$(cat /tmp/.t4want); rm -f /tmp/.t4want; '
          '[ -n "$want" ] && [ "$out" = "$want" ]'),
      chk('servers 에 새로 넣은 서버도 그 규칙으로 바꿔 합친다',
          RND + GEN4 + f'printf "{SRV4.replace(chr(10), chr(92) + "n")}berlin {CET}\\nlondon {LON}\\n" > {D4}/servers; gen4 {W4B}; out=$({D4}/merge.sh 2>/dev/null); want=$(cat /tmp/.t4want); rm -f /tmp/.t4want; '
          '[ -n "$want" ] && [ "$out" = "$want" ] && echo "$out" | grep -q " berlin " && echo "$out" | grep -q " london "')])

# ---------------------------------------------------------------- 5·6 퀴즈
b.choice('뉴욕 서버 로그의 2027-11-07 01:30:00 은 UTC 로 몇 시일까',
         f'4번 실습처럼 시간대 표기 없이 찍힌 뉴욕 서버(`{NY}`) 로그를 UTC 로 바꾸다가 `2027-11-07 01:30:00 결제 실패` 줄을 만났습니다. 이 날은 뉴욕의 서머타임이 끝나는 날입니다. 이 줄의 UTC 시각은 무엇일까요?',
         '이 날 새벽 2시(EDT)에 시계가 1시(EST)로 돌아갑니다. 01:30 이 몇 번 오는지 생각해 보세요.',
         ['05:30Z 와 06:30Z 중 하나인데, 이 줄만으로는 가릴 수 없다',
          '06:30Z 이다. 서머타임이 끝난 날이니 표준시 EST(−5)를 쓴다',
          '05:30Z 이다. 2시 전에는 아직 서머타임 EDT(−4)가 이어진다',
          '없는 시각이다. date 가 invalid date 로 거절해 변환할 수 없다'], 0,
         '서머타임이 끝나는 날에는 01:00~01:59 가 두 번 옵니다. 처음 01:30 은 EDT(UTC−4)라 05:30Z, 한 시간 뒤 다시 오는 01:30 은 EST(UTC−5)라 06:30Z 입니다. '
         f'`TZ=\'{NY}\' date -d \'2027-11-07 01:30\'` 는 거절하지 않고 둘 중 하나를 골라 주므로, 잘못 고른 줄이 한 시간 어긋나도 오류가 나지 않습니다. '
         '같은 줄 앞뒤의 다른 로그로 짐작할 수는 있어도 확실하지 않으니, 처음부터 3번 실습처럼 UTC 와의 차이를 붙여 찍어야 합니다. 거절되는 것은 서머타임이 시작하는 날의 없는 시각(3월 14일 02:30)입니다.')
b.fill('3월 둘째 일요일에 시작하는 서머타임 규칙',
       '시간대 데이터가 없는 서버에서 뉴욕 시간대를 POSIX 규칙으로 적으려 합니다. 서머타임은 **3월 둘째 일요일**에 시작해 11월 첫째 일요일에 끝납니다. 빈칸을 고르세요.',
       '`Mm.w.d` 는 m월의 w번째 주의 d요일입니다. 일요일은 0 입니다.',
       "TZ='EST5EDT,M3.{0}.0,M11.1.0' date", ['2', '5', '1', '8'], [0],
       '`M3.2.0` 은 3월(3)의 둘째 주(2) 일요일(0)입니다. 주 자리의 5 는 "그 달의 마지막" 이라 유럽 규칙(`CET-1CEST,M3.5.0,M10.5.0/3`)이 3월 마지막 일요일을 이렇게 적습니다. '
       '1 은 첫째 일요일(끝나는 쪽 `M11.1.0`), 8 은 주 자리에 올 수 없는 값입니다(1~5). 규칙 뒤에 `/3` 처럼 시각을 붙이지 않으면 바뀌는 시각은 현지 2시입니다. '
       '`TZ=\'EST5EDT,M3.2.0,M11.1.0\' date -d \'2027-03-14 03:00\' \'+%F %T %Z\'` 로 EDT 가 시작된 것을 볼 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/t1; cat zones; ./book.sh m1 "2027-04-01 10:00" london; ./when.sh m1; cat db.txt

# UTC 로 바꾸지 말고, 정한 현지 시각과 지역을 그대로 적는다. date 는 시각이 올바른지 보는 데만 쓴다
```edit /srv/lab/t1/book.sh
 # 사용: book.sh 예약번호 "YYYY-MM-DD HH:MM" 지역 -> 그 지역 현지 시각으로 회의를 잡는다
-# 지역별 시간대 규칙은 zones (한 줄 = "지역 POSIX규칙"). 나라가 서머타임을 바꾸면 운영팀이 이 파일을 고친다
 D=/srv/lab/t1
```

```edit /srv/lab/t1/book.sh
 [ -n "$rule" ] || { echo "모르는 지역: $3" >&2; exit 1; }
-s=$(TZ="$rule" date -d "$2" +%s) || exit 1
-# 저장은 UTC 로 바꿔서 한다
-echo "$1 $(date -u -d @$s +%FT%TZ)" >> $D/db.txt
+TZ="$rule" date -d "$2" +%s >/dev/null || exit 1
+# 앞으로의 약속은 사람이 정한 현지 시각과 지역을 그대로 저장한다
+echo "$1|$2|$3" >> $D/db.txt
```

# 저장한 현지 시각을 읽어, 물을 때마다 지금의 규칙(zones)으로 UTC 를 계산한다
```edit /srv/lab/t1/when.sh
 #!/bin/sh
-# 사용: when.sh 예약번호 -> 회의가 열리는 순간(UTC, 2027-04-01T09:00:00Z 모양) 한 줄. 알림은 이 값으로 보낸다
-awk -v id="$1" '$1 == id {print $2}' /srv/lab/t1/db.txt | tail -1
+# 사용: when.sh 예약번호 -> 회의가 열리는 순간(UTC) 한 줄. 지금의 zones 규칙으로 그때그때 계산한다
+D=/srv/lab/t1
+line=$(awk -F'|' -v id="$1" '$1 == id' $D/db.txt | tail -1)
+[ -n "$line" ] || exit 1
+lt=$(echo "$line" | cut -d'|' -f2); zone=$(echo "$line" | cut -d'|' -f3)
+rule=$(awk -v z="$zone" '$1 == z {print $2}' $D/zones)
+s=$(TZ="$rule" date -d "$lt" +%s) || exit 1
+date -u -d @$s +%FT%TZ
```

cd /srv/lab/t1 && : > db.txt; ./book.sh m1 "2027-04-01 10:00" london; ./when.sh m1
cd /srv/lab/t1 && sed -i 's|^london .*|london GMT0BST,M4.1.0/1,M10.5.0|' zones; ./when.sh m1    # 규칙이 바뀌어도 런던 10시 그대로

# 이미 지난 일은 일어난 순간(UTC)이 사실이지만, 앞으로의 약속은 "런던 시각 10시" 라는 사람의 약속이 사실이다
# UTC 로 미리 바꿔 두면 그 순간의 규칙이 굳어 버려서, 나라가 서머타임을 바꾸면 약속이 한 시간 어긋난다. 현지 시각 + 지역으로 두고 쓸 때 계산한다
# 서머타임이 시작하는 날의 없는 시각(02:30 등)은 date 가 invalid date 로 거절하니, 잡을 때 사람에게 다시 묻는다''',
    3: '''cat /srv/lab/t3/tz; LOG_EPOCH=1799000000 /srv/lab/t3/log.sh 겨울; LOG_EPOCH=1815000000 /srv/lab/t3/log.sh 여름; cat /srv/lab/t3/app.log   # 어느 쪽이 +01:00 이고 +02:00 인지 알 수 없다

# 시각을 -Iseconds 로 찍는다. 2027-01-03T19:13:20+01:00 처럼 UTC 와의 차이가 함께 붙는다
```edit /srv/lab/t3/log.sh
 t=${LOG_EPOCH:-$(date +%s)}
-echo "$(date -d @$t '+%F %T') $*" >> /srv/lab/t3/app.log
+echo "$(date -d @$t -Iseconds) $*" >> /srv/lab/t3/app.log
```

LOG_EPOCH=1799000000 /srv/lab/t3/log.sh 겨울; LOG_EPOCH=1815000000 /srv/lab/t3/log.sh 여름; /srv/lab/t3/log.sh 지금; tail -3 /srv/lab/t3/app.log

# date -Iseconds 는 2027-01-01T10:00:00+01:00 처럼 그 순간의 UTC 와의 차이를 붙인다(%:z 와 같은 표기). 서머타임 동안은 같은 서버라도 차이가 바뀐다
# 그래서 "+01:00" 을 글자로 붙이면 여름 로그가 한 시간 틀린다. 차이가 붙은 시각은 다른 시간대 서버의 로그와도 같은 순간으로 맞춰 볼 수 있다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/t2/dstdays.sh', runs=['while read name rule t; do echo "$name $t: $(/srv/lab/t2/dstdays.sh "$rule" $t 2027 | paste -sd\' \')"; done < /srv/lab/t2/customers'], code=r'''
#!/bin/sh
# 사용: dstdays.sh "POSIX규칙" HH:MM 연도
# -> "skip 날짜" 줄(그 해 현지 HH:MM 이 없는 날), "twice 날짜" 줄(현지 HH:MM 이 두 번 오는 날). 없으면 날짜 자리에 -
export TZ="$1"; t=$2; y=$3               # 이 뒤의 date 는 모두 이 규칙으로 계산한다
skip=-; twice=-
d="$y-01-01"
while [ "${d%%-*}" = "$y" ]; do          # 1월 1일부터 하루씩, 그 해가 끝날 때까지
  if s=$(date -d "$d $t" +%s 2>/dev/null); then     # s = 그날 그 시각의 순간(초)
    for k in 3600 -3600; do              # 한 시간 뒤와 한 시간 앞의 순간
      #[ s + k 초의 순간을 '+%F %H:%M' 로 찍은 것이 "$d $t" 와 같으면 twice 에 이 날짜를 담는다
      #> 한 시간 떨어진 순간인데 벽시계가 같은 시각을 가리키면, 그 시각이 두 번 온 것이다
      #| :
      [ "$(date -d @$((s + k)) '+%F %H:%M')" = "$d $t" ] && twice=$d
      #]
    done
  else
    #[ date 가 실패했다. 그 시각이 없는 날이니 skip 에 이 날짜를 담는다
    #| :
    skip=$d
    #]
  fi
  #[ d 를 다음 날로 넘긴다(date -d "$d + 1 day" +%F)
  #| break
  d=$(date -d "$d + 1 day" +%F)
  #]
done
echo "skip $skip"
echo "twice $twice"
'''),
    4: dict(file='/srv/lab/t4/merge.sh', runs=['/srv/lab/t4/merge.sh | head'], code=r'''
#!/bin/sh
# 사용: merge.sh -> servers 의 모든 서버 로그(logs/서버.log)를 "UTC시각 서버 메시지" 줄로, 시각 순서대로
# 로그 한 줄 = "YYYY-MM-DD HH:MM:SS 메시지" (그 서버의 현지 시각, 시간대 표기 없음)
D=/srv/lab/t4
while read name rule; do                  # servers 한 줄 = "서버이름 규칙"
  [ -f $D/logs/$name.log ] || continue
  while read d t msg; do                  # d = 날짜, t = 시각, msg = 나머지 전부
    #[ 이 서버의 규칙(rule)으로 읽은 "$d $t" 의 순간을 초로 s 에 담는다(TZ="규칙" date -d ... +%s)
    #> TZ 를 date 앞에만 붙이면 그 한 번만 그 규칙으로 계산한다. 서머타임도 날짜에 맞게 들어간다
    #| s=0
    s=$(TZ="$rule" date -d "$d $t" +%s)
    #]
    #[ s 를 UTC 표기로 바꿔(date -u -d @초 +%FT%TZ) "UTC시각 서버이름 메시지" 를 찍는다
    #| echo "$d $t $name $msg"
    echo "$(date -u -d @$s +%FT%TZ) $name $msg"
    #]
  done < $D/logs/$name.log
done < $D/servers | LC_ALL=C sort -k1,1 -k2,2        # UTC 표기는 글자 순서가 곧 시간 순서다
'''),
})

if __name__ == '__main__':
    preview(b)
