import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 753: 단원 56(find·읽기·출력 서식 모음)의 일곱 번째 짝 실습. 앞선 짝 643·658·669·693·700·724 가 다루지 않은 각도만 골랐다.
# 비교한 세트(리눅스 터미널·퀴즈 전체 + 형제 파일 641~752, 같은 때 쓰는 754 는 운영 도구 단원이라 겹치지 않게 find·읽기·서식에만 머문다):
#   643(-newer/-empty/-prune, tail -n +2, truncate, dd, split -l, printf 표, seq, shuf), 658(-size 올림, -mtime/-mmin 경계, -perm, -exec +, head -n -N, tail -c, du 겉보기, wc -L 정렬, shuf 시드),
#   669(-iregex, -printf 날짜·크기·경로 보고서 상위 3, -nouser, -lname, -quit, wc -m, numfmt --to=iec, BOM/CRLF), 693(-L, -atime, csplit, 고정 길이 레코드, printf %(..)T, du --exclude, -execdir, 로그 합계),
#   700(tail -qn1, -samefile, -newermt 11월 범위, expand, nl, cmp -l, dd conv=notrunc, tail -F), 724(-o 우선순위, 끝없는 입력 구간, 이어 읽기, split -C, gzip 매직, seq -f 날짜 목록, shuf 분할, cp --parents),
#   689(가장 많은 파일을 품은 폴더 찾기 — 같은 도구·상황이라 폴더별 집계 과제는 뺐다), 700 의 -newermt 와 겹치는 -daystart 과제도 뺐다, 650(ls -t 로 가장 최근 파일 하나; 순서 퀴즈 650·271·347 의 "지우기 전 확인" 흐름도 피했다), 678(ls -lS/-lt 로 최대·최신 파일 하나), 338(날짜 들어간 백업 이름 = 오늘 날짜), 659(touch -r), 661(공백 이름 확장자 일괄 변경), 662(date -d @epoch), 692(08/09 월 계산),
#   739(초를 시:분:초로), 738(dmesg 초→시각), 734(fmt 문단 다시 채우기·tsort·strings), 648(comm 증분 백업), 44(찾은 파일 -delete), 퀴즈 146·165·265·270(date 서식·+1 day·Feb 30·에포크)·193·277(stat -c)·216·284(find 조건).
# 새 점:
#   ① 폴더마다 "가장 최근 파일 하나씩"(%T@ 로 정렬, 하위 폴더가 더 새로워 ls -t 가 폴더를 집는 함정) — 650·678 은 폴더 하나의 최신 파일 하나뿐
#   ② date -r 로 "파일 자신의 수정 날짜"를 보관 이름에 붙이는 스크립트(다른 폴더로 재검사) — 338 은 오늘 날짜($(date +%F))
#   ③ ISO 주 번호: %G-W%V 와 %Y 의 연말·연초 어긋남(2027-01-01 은 2026-W53), 무작위 날짜로도 재검사 — 146·165·265·270 은 연-월-일과 일수 계산뿐, %V·%G 를 가르치는 곳 없음
#   ④ column 이 없는 서버에서 pr -4 -t 로 목록을 열(세로 채움)로 보기 — 열 맞춤 출력 도구(pr)를 다루는 세트 없음
#   ⑤ find 의 -delete 는 -depth 를 켜서 -prune 과 함께 못 쓴다는 오류를 만나 스크립트 고치기(.snapshots 만 건드리지 않기, 폴더 이름이 .tmp 인 함정) — 724 의 -o 우선순위, 643 의 -prune -o -print 와 다른 실패
#   ⑥ printf 로 JSON 배열 만들기: 마지막 쉼표 없음·따옴표·역슬래시 이스케이프·빈 배열(perl JSON::PP 로 파싱해 채점) — JSON 을 만드는 쉘 서식 실습 없음
# 학습자는 root (etude-linux, Ubuntu 22.04, TZ 는 UTC). 검증기는 풀이·셋업·체크를 sh(dash)로 돌리므로 bash 문법이 필요하면 스크립트 파일로 쓴다.
# 체크는 여러 번 돌 수 있어 상태를 바꾸지 않고, 임시 파일은 /tmp/.g* 에 쓰고 지운다. 정답은 학습자가 읽을 수 있는 곳에 남기지 않는다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.g*; mkdir -p /srv/lab"

# 2. 폴더마다 가장 최근 파일
BACKUPS = CLEAN + r"""
mk() { mkdir -p "$(dirname "$1")"; head -c "$3" /dev/zero > "$1"; touch -d "$2" "$1"; }
B=/srv/lab/backups
mk "$B/auth/a-9c1.gz" '2026-11-20 03:00:11' 900
mk "$B/auth/a-02f.gz" '2026-11-24 03:00:05' 120
mk "$B/auth/a-5d7.gz" '2026-11-22 03:00:09' 700
mk "$B/auth/old/x.gz" '2026-11-25 10:00:00' 50
touch -d '2026-11-25 10:00:00' "$B/auth/old"
mk "$B/billing/b-71e.gz" '2026-11-24 03:10:02' 800
mk "$B/billing/b-1aa.gz" '2026-11-25 03:10:07' 100
mk "$B/billing/b-c20.gz" '2026-11-21 03:10:01' 650
mk "$B/order service/o-3 e1.gz" '2026-11-25 04:00:30' 90
mk "$B/order service/o-b00.gz" '2026-11-19 04:00:10' 500
mk "$B/order service/o-9f2.gz" '2026-11-23 04:00:12' 400
mk "$B/search/s-e44.gz" '2026-11-22 05:00:00' 300
mk "$B/mail/m-ab1.gz" '2026-11-18 06:00:03' 60
mk "$B/mail/m-ff0.gz" '2026-11-17 06:00:03' 480
mkdir -p $B/spare"""

# 3. 원본 수정 날짜로 보관 이름
REPORTS = CLEAN + r"""
mkdir -p /srv/lab/reports/old
cd /srv/lab/reports
echo 'id,total' > sales.csv; echo 'id,qty' > 'stock list.csv'; echo memo > notes.txt; echo x > old/prev.csv
touch -d '2026-03-05 23:59:58' sales.csv
touch -d '2025-11-30 00:00:00' 'stock list.csv'
touch -d '2026-01-15 10:00:00' notes.txt old/prev.csv"""

T3_PRE = r'''W=/tmp/.g3w; rm -rf $W; mkdir -p $W/s1 $W/s2/sub $W/d2
n=$(date +%s)
d1=$(date -d "2024-02-20 +$((n % 150)) days" +%Y-%m-%d); d2=$(date -d "2025-03-01 +$((n % 200)) days" +%Y-%m-%d); d3=$(date -d "2023-12-30 +$((n % 90)) days" +%Y-%m-%d)
printf 'x%s\n' $n > "$W/s1/q$n.csv"; touch -d "$d1 23:59:58" "$W/s1/q$n.csv"
printf 'y%s\n' $n > "$W/s1/my report $n.csv"; touch -d "$d2 00:00:00" "$W/s1/my report $n.csv"
echo z > "$W/s1/skip$n.txt"; touch -d "$d3 10:00:00" "$W/s1/skip$n.txt"
mkdir "$W/s1/inner"; echo i > "$W/s1/inner/in$n.csv"
printf 'j%s\n' $n > "$W/s2/jan$n.csv"; touch -d "$d3 00:00:01" "$W/s2/jan$n.csv"
printf 'f%s\n' $n > "$W/s2/feb$n.csv"; touch -d "$d1 12:30:00" "$W/s2/feb$n.csv"
printf 'a%s\n' $n > "$W/s2/a b.csv"; touch -d "$d2 23:59:59" "$W/s2/a b.csv"
echo k > "$W/s2/old$n.csv.bak"; echo d > "$W/s2/sub/deep$n.csv"
chkdir() {
  exp=$(for f in "$1"/*.csv; do [ -f "$f" ] || continue; b=$(basename "$f" .csv); echo "${b}_$(date -d @$(stat -c %Y "$f") +%Y%m%d).csv"; done | sort)
  snap=$(find "$1" -printf '%p %s %T@\n' | sort | md5sum)
  timeout 10 bash /tmp/archive.sh "$1" "$2" >/dev/null 2>&1 </dev/null
  [ "$(find "$1" -printf '%p %s %T@\n' | sort | md5sum)" = "$snap" ] || return 1
  [ "$(ls -A "$2" 2>/dev/null | sort)" = "$exp" ] || return 1
  for f in "$1"/*.csv; do b=$(basename "$f" .csv); cmp -s "$f" "$2/${b}_$(date -d @$(stat -c %Y "$f") +%Y%m%d).csv" || return 1; done
}
'''

# 5. 열 맞춤
HOSTS = CLEAN + "; seq 1 20 | sed 's/^/web-/' > /srv/lab/hosts.txt"

# 6. -delete 와 -prune
SITE = CLEAN + r"""
mkdir -p /srv/lab/site
D=/srv/lab/site
mkdir -p "$D/a/.snapshots" "$D/b/c/.snapshots/deep" "$D/snapshots-old" "$D/x y" "$D/build.tmp" "$D/empty.tmp"
for f in a/.snapshots/s1.tmp b/c/.snapshots/deep/d2.tmp b/c/.snapshots/e.dat a/data3.dat snapshots-old/p.txt build.tmp/in4.dat top5.tmp a/mid6.tmp snapshots-old/o7.tmp "x y/sp8.tmp" b/c/z9.tmp; do : > "$D/$f"; done
cat > /srv/lab/clean.sh <<'EOF'
#!/bin/bash
# 사용법: bash clean.sh 폴더   (.snapshots 안은 두고 나머지 .tmp 파일을 지운다)
find "$1" -name .snapshots -prune -o -name '*.tmp' -type f -delete
EOF"""

T6_BUILD = r'''build() { D=/tmp/.g6d; t=$(date +%s); rm -rf "$D"; mkdir -p "$D/a/.snapshots" "$D/b/c/.snapshots/deep" "$D/snapshots-old" "$D/x y" "$D/build.tmp" "$D/empty.tmp"
 for f in "a/.snapshots/s$t.tmp" "b/c/.snapshots/deep/d$t.tmp" "b/c/.snapshots/e.dat" "a/data$t.dat" "snapshots-old/p.txt" "build.tmp/in$t.dat"; do : > "$D/$f"; done
 for f in "top$t.tmp" "a/mid$t.tmp" "snapshots-old/o$t.tmp" "x y/sp$t.tmp" "b/c/z$t.tmp"; do : > "$D/$f"; done
 timeout 10 bash /srv/lab/clean.sh "$D" >/dev/null 2>&1 </dev/null; RC=$?; }
'''

# 7. JSON 배열
FILES = CLEAN + r"""
mkdir -p /srv/lab/files/sub
cd /srv/lab/files
touch plain.txt 'has space.log' 'quote".conf' 'back\slash.dat' Zeta.md alpha.md .env.example sub/inner.txt"""

T7_PRE = r'''W=/tmp/.g7w; rm -rf $W; mkdir -p $W/d1/sub $W/d2 $W/d3/sub; t=$(date +%s)
touch "$W/d1/Zed$t.txt" "$W/d1/alpha $t.log" "$W/d1/q\"$t.conf" "$W/d1/b\\s$t.dat" "$W/d1/.h$t" "$W/d1/sub/in$t.txt"
touch "$W/d2/one$t.txt" "$W/d2/two$t.txt" "$W/d2/three$t.txt"; touch "$W/d3/sub/x$t.txt"
chkj() {
  timeout 5 bash /tmp/tojson.sh "$1" > $W/out 2>/dev/null </dev/null
  perl -MJSON::PP -0777 -e '$j=<STDIN>; $a=decode_json($j); die "no" unless ref($a) eq "ARRAY"; print join("\n",@$a), (@$a ? "\n" : "")' < $W/out > $W/got 2>/dev/null || return 1
  find "$1" -maxdepth 1 -type f -printf '%f\0' | LC_ALL=C sort -z | tr '\0' '\n' > $W/exp
  cmp -s $W/exp $W/got
}
'''

b = SetBuilder(753, '찾기·읽기·서식 손연습 7: 폴더마다 최신 파일, 파일 자신의 날짜, ISO 주 번호, 열 맞춤, -delete 와 -prune, JSON 배열 만들기',
               '앞 단원에서 한 줄씩 읽어 본 find 와 출력 서식 명령을 현장 모양 그대로 다시 해 봅니다. 폴더마다 가장 최근 파일 하나 고르기, 원본의 수정 날짜를 보관 이름에 붙이기, 연말·연초에도 맞는 ISO 주 번호 만들기, column 이 없는 서버에서 목록을 열로 맞추기, 오류가 나는 find -delete 정리 스크립트 고치기, 파일 이름 목록을 올바른 JSON 으로 출력하기를 합니다.',
               'linux', '리눅스', 56, 90, '🧭',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"},
                {"title": "pr(1)", "url": "https://man7.org/linux/man-pages/man1/pr.1.html"},
                {"title": "printf(1)", "url": "https://man7.org/linux/man-pages/man1/printf.1.html"},
                {"title": "tar(1)", "url": "https://man7.org/linux/man-pages/man1/tar.1.html"}], 753)

# 2
b.nt('서비스마다 가장 최근 백업 하나씩',
     '`/srv/lab/backups` 아래에는 서비스마다 폴더가 하나씩 있고, 그 안에 백업 파일이 쌓여 있습니다. 파일 이름은 날짜 순서와 아무 관계가 없습니다. 서비스 폴더마다 **그 폴더 바로 안의 파일 중 수정 시각이 가장 최근인 파일 하나**를 골라, `서비스폴더/파일이름` (상대 경로) 모양으로 한 줄씩 `/tmp/latest.txt` 에 저장하세요.\n\n- 하위 폴더는 후보가 아닙니다 (파일만)\n- 파일이 하나도 없는 서비스 폴더는 적지 않습니다',
     '`ls -t` 는 폴더도 같이 줄 세웁니다. `find` 의 출력 서식에는 수정 시각을 초 단위 숫자로 내는 글자가 있어, 숫자로 정렬해 폴더마다 하나씩 고를 수 있습니다.',
     "cd /srv/lab/backups\nfor d in *; do\n  f=$(find \"$d\" -maxdepth 1 -type f -printf '%T@ %f\\n' | sort -rn | head -n 1 | cut -d' ' -f2-)\n  [ -n \"$f\" ] && echo \"$d/$f\"\ndone > /tmp/latest.txt\ncat /tmp/latest.txt\n\n# %T@ 는 수정 시각의 에포크 초(소수 포함)라 숫자로 정렬하면 시각순이다. -maxdepth 1 -type f 로 하위 폴더를 후보에서 뺀다. 파일이 없는 폴더는 f 가 비어 한 줄도 안 나온다. auth 폴더는 하위 폴더 old 가 더 새로워서 ls -t | head -1 이 폴더를 집는다",
     BACKUPS, [chk('서비스마다 한 줄씩 있다', '[ "$(grep -c . /tmp/latest.txt 2>/dev/null)" = 5 ]'),
               chk('폴더마다 가장 최근 파일이 맞다', r"""( cd /srv/lab/backups || exit 1; exp=$(for d in *; do [ -d "$d" ] || continue; f=$(find "$d" -maxdepth 1 -type f -printf '%T@ %f\n' | sort -rn | head -n 1 | cut -d' ' -f2-); [ -n "$f" ] && echo "$d/$f"; done | sort); got=$(sed 's#^\./##; s#^/srv/lab/backups/##; /^$/d' /tmp/latest.txt 2>/dev/null | sort); [ -n "$got" ] && [ "$got" = "$exp" ] )""")])
# 3
b.nt('보관 이름에 파일 자신의 수정 날짜 붙이기',
     '`/srv/lab/reports` 에 쌓인 보고서(`.csv`)를 보관 폴더로 복사하는 스크립트 `/tmp/archive.sh` 를 만드세요. 복사할 때 **파일 이름 뒤에 그 파일이 마지막으로 수정된 날짜**를 `_YYYYMMDD` 모양으로 붙입니다. (오늘 날짜가 아닙니다)\n\n- 사용법: `bash /tmp/archive.sh 원본폴더 보관폴더`\n- 원본 폴더 **바로 안의** `.csv` 파일만 복사 (다른 확장자, 하위 폴더 안은 제외)\n- 예: `sales.csv` 가 2026년 3월 5일에 마지막으로 수정됐다면 `sales_20260305.csv`\n- 보관 폴더가 없으면 만들고, 내용은 그대로 복사, 원본은 건드리지 않습니다\n- 이름에 공백이 있어도 되어야 합니다\n\n채점은 다른 폴더들로 스크립트를 다시 돌려 봅니다.',
     '`date` 는 날짜를 직접 주는 방법 말고 파일에서 시각을 읽어 오는 방법도 있습니다(`date --help`). 이름에 공백이 있으니 변수는 따옴표로 감싸세요.',
     "cat > /tmp/archive.sh <<'EOF'\n#!/bin/bash\nsrc=$1; dst=$2\nmkdir -p \"$dst\"\nfor f in \"$src\"/*.csv; do\n  [ -f \"$f\" ] || continue\n  b=$(basename \"$f\" .csv)\n  cp \"$f\" \"$dst/${b}_$(date -r \"$f\" +%Y%m%d).csv\"\ndone\nEOF\nbash /tmp/archive.sh /srv/lab/reports /srv/lab/archive\nls /srv/lab/archive\n\n# date -r 파일 은 그 파일의 수정 시각을 서식대로 출력한다(date +%Y%m%d 는 오늘). *.csv 는 숨김 파일과 하위 폴더 안을 건너뛰고, [ -f ] 는 맞는 게 없을 때 *.csv 글자가 그대로 남는 경우를 거른다",
     REPORTS, [chk('스크립트가 있다', '[ -s /tmp/archive.sh ]'),
               chk('없는 보관 폴더를 만들며 날짜가 맞게 복사한다', T3_PRE + r'''( chkdir "$W/s1" "$W/d1" ); rc=$?; rm -rf $W; [ $rc = 0 ]'''),
               chk('이미 있는 보관 폴더에서도 맞다', T3_PRE + r'''( chkdir "$W/s2" "$W/d2" ); rc=$?; rm -rf $W; [ $rc = 0 ]''')])
# 4
b.nt('연말·연초에도 맞는 주 번호 이름',
     '주간 보고서 파일 이름에 ISO 8601 주 번호를 붙이려 합니다. 날짜 하나(`YYYY-MM-DD`)를 인자로 받아 그 날이 속한 주를 `연도-W주번호` 모양(예: `2026-11-26` → `2026-W48`)으로 출력하는 스크립트 `/tmp/week.sh` 를 만드세요. 사용법: `bash /tmp/week.sh 2026-11-26`\n\nISO 주는 월요일에 시작하고, 그 해의 첫 목요일이 든 주가 1주입니다. 채점은 해가 바뀌는 무렵(예: 2027-01-01, 2024-12-30)과 무작위 날짜로 합니다.',
     '`date` 의 서식 문자에는 ISO 주 번호와, 그 주가 속한 해(주 기준 연도)를 따로 내는 것이 있습니다(`date --help`). 달력의 연도 서식을 그대로 쓰면 1월 1일 무렵에 어긋납니다.',
     "cat > /tmp/week.sh <<'EOF'\n#!/bin/bash\ndate -d \"$1\" +%G-W%V\nEOF\nbash /tmp/week.sh 2026-11-26\nbash /tmp/week.sh 2027-01-01\nbash /tmp/week.sh 2024-12-30\n\n# %V 는 ISO 주 번호, %G 는 그 주가 속한 해. 2027-01-01(금)은 2026년의 53주에 들어가 2026-W53 이고, %Y 를 쓰면 2027-W53 이라는 없는 이름이 나온다. 2024-12-30(월)은 2025-W01 이다",
     CLEAN, [chk('평범한 날짜와 무작위 날짜가 맞다', r'''[ -s /tmp/week.sh ] || exit 1; n=$(date +%s); ok=1; for d in 2026-11-26 2026-03-15 2025-07-04 $(date -d "2019-02-01 +$((n % 2900)) days" +%F) $(date -d "2018-06-01 +$(( (n * 3) % 2900 )) days" +%F) $(date -d "2020-01-10 +$(( (n * 7) % 2000 )) days" +%F); do exp=$(date -d "$d" +%G-W%V); got=$(timeout 5 bash /tmp/week.sh "$d" 2>/dev/null </dev/null); [ "$got" = "$exp" ] || ok=0; done; [ $ok = 1 ]'''),
             chk('해가 바뀌는 주도 맞다', r'''[ -s /tmp/week.sh ] || exit 1; ok=1; for d in 2027-01-01 2024-12-30 2021-01-03 2020-12-31 2025-12-29 2026-01-04 2018-12-31 2023-01-01; do exp=$(date -d "$d" +%G-W%V); got=$(timeout 5 bash /tmp/week.sh "$d" 2>/dev/null </dev/null); [ "$got" = "$exp" ] || ok=0; done; [ $ok = 1 ]''')])
# 5
b.nt('column 이 없는 서버에서 목록을 열로 보기',
     '`/srv/lab/hosts.txt` 는 호스트 이름이 한 줄에 하나씩 20개 들어 있는 파일입니다. 이 서버에는 `column` 이 없습니다. 목록을 **4열 표**로 출력하는 스크립트 `/tmp/cols.sh` 를 만드세요.\n\n- 사용법: `bash /tmp/cols.sh 파일`\n- 위에서 아래로 먼저 채웁니다 (첫 열에 1~5번째, 둘째 열에 6~10번째 ...)\n- 쪽 머리글·꼬리말·빈 줄 없이 표만 출력\n- 열 사이는 공백이나 탭이면 됩니다. 항목 수는 늘 4의 배수이고, 이름은 공백 없는 12글자 이하라고 가정합니다\n\n채점은 다른 목록으로 다시 돌려 봅니다.',
     '`ls` 가 파일 이름을 여러 열로 늘어놓듯, 입력을 단 수만큼 나눠 찍는 명령이 있습니다. 쪽 머리글을 없애는 옵션도 같이 찾아보세요(`--help`).',
     "cat > /tmp/cols.sh <<'EOF'\n#!/bin/bash\npr -4 -t -w 80 \"$1\"\nEOF\nbash /tmp/cols.sh /srv/lab/hosts.txt\n\n# pr -N 은 N 단으로 나눠 위에서 아래로 채우고, -t 는 쪽 머리글·꼬리말(과 66줄 맞춤 빈 줄)을 없앤다. -a 를 주면 가로로 채워 순서가 달라진다. 한 단의 폭은 -w 를 단 수로 나눈 값이다",
     HOSTS, [chk('스크립트가 있다', '[ -s /tmp/cols.sh ]'),
             chk('위에서 아래로 채운 4열 표다', r'''W=/tmp/.g5w; rm -rf $W; mkdir -p $W; p=$(( $(date +%s) % 80 + 10 )); ok=1; for n in 20 12 28; do seq 1 $n | sed "s/^/h$p-/" > $W/l; exp=$(pr -4 -t -w 80 $W/l | tr '\t' ' ' | tr -s ' ' | sed 's/ *$//'); got=$(timeout 5 bash /tmp/cols.sh $W/l 2>/dev/null </dev/null | tr '\t' ' ' | tr -s ' ' | sed 's/ *$//'); [ -n "$got" ] && [ "$got" = "$exp" ] || ok=0; done; rm -rf $W; [ $ok = 1 ]''')])
# 6
b.nt('오류가 나는 .tmp 정리 스크립트 고치기',
     '`/srv/lab/clean.sh 폴더` 는 **`.snapshots` 폴더 안은 그대로 두고** 나머지 `.tmp` 파일을 지우려고 만든 스크립트인데, 실행하면 오류가 나면서 아무것도 지워지지 않습니다. 시험용 폴더 `/srv/lab/site` 로 돌려 보고, 오류의 이유를 읽어 스크립트를 고치세요.\n\n- `.snapshots` 폴더 안(더 깊은 곳 포함)의 `.tmp` 는 남기기\n- 그 밖의 `.tmp` **파일**은 모두 지우기 (이름이 `.tmp` 로 끝나는 **폴더**는 지우지 않습니다)\n- 오류 없이(종료 코드 0) 끝나야 합니다\n\n채점은 다른 폴더로 스크립트를 다시 돌려 봅니다.',
     '실행하면 `find` 가 이유를 영어로 알려 줍니다. 삭제 동작이 탐색 순서를 바꾸는 바람에 다른 조건이 먹히지 않는다는 내용입니다. 지우는 방법을 바꾸거나 제외 방식을 바꾸는 두 갈래가 있습니다.',
     "bash /srv/lab/clean.sh /srv/lab/site\ncat > /srv/lab/clean.sh <<'EOF'\n#!/bin/bash\n# 사용법: bash clean.sh 폴더   (.snapshots 안은 두고 나머지 .tmp 파일을 지운다)\nfind \"$1\" -name .snapshots -prune -o -type f -name '*.tmp' -exec rm -- {} +\nEOF\nbash /srv/lab/clean.sh /srv/lab/site\nfind /srv/lab/site\n\n# -delete 는 -depth 를 자동으로 켜는데 -depth 에서는 -prune 이 아무 일도 안 해서 find 가 오류로 멈춘다. -exec rm 으로 바꾸거나 -not -path '*/.snapshots/*' -delete 로 제외하면 된다. -type f 가 없으면 빈 폴더 empty.tmp 가 지워지고 내용이 든 build.tmp 에서는 Directory not empty 오류가 난다",
     SITE, [chk('오류 없이 끝난다', T6_BUILD + r'''[ -f /srv/lab/clean.sh ] || exit 1; build; rm -rf /tmp/.g6d; [ $RC = 0 ]'''),
            chk('.snapshots 안의 .tmp 는 그대로다', T6_BUILD + r'''build; t=$t; ok=1; for f in "a/.snapshots/s$t.tmp" "b/c/.snapshots/deep/d$t.tmp" "b/c/.snapshots/e.dat" "a/data$t.dat" "snapshots-old/p.txt" "build.tmp/in$t.dat"; do [ -f "$D/$f" ] || ok=0; done; rm -rf /tmp/.g6d; [ $ok = 1 ]'''),
            chk('나머지 .tmp 파일은 지워지고 폴더는 그대로다', T6_BUILD + r'''build; ok=1; for f in "top$t.tmp" "a/mid$t.tmp" "snapshots-old/o$t.tmp" "x y/sp$t.tmp" "b/c/z$t.tmp"; do [ -e "$D/$f" ] && ok=0; done; for d in build.tmp empty.tmp "x y" a/.snapshots b/c/.snapshots/deep; do [ -d "$D/$d" ] || ok=0; done; rm -rf /tmp/.g6d; [ $ok = 1 ]''')])
# 7
b.nt('파일 이름 목록을 올바른 JSON 배열로',
     '다른 도구에 넘기려고 폴더 안 파일 이름 목록을 **JSON 배열**(예: `["a.txt","b.txt"]`)로 출력하는 스크립트 `/tmp/tojson.sh` 를 만드세요.\n\n- 사용법: `bash /tmp/tojson.sh 폴더`\n- 폴더 **바로 안의 일반 파일** 이름만 (숨김 파일 포함, 하위 폴더 제외), 이름의 바이트 순서(`LC_ALL=C sort` 와 같은 순서)\n- 파일이 하나도 없으면 `[]`\n- 이름에 공백이나 JSON 에서 특별한 뜻을 갖는 글자가 들어 있어도 올바른 JSON 이어야 합니다\n\n시험용으로 `/srv/lab/files` 가 있고, 채점은 다른 폴더들로 다시 돌린 출력을 JSON 파서로 읽어 비교합니다.',
     '쉼표는 항목 사이에만 들어가야 합니다(마지막 뒤에는 없음). 이름 속 특수 문자는 JSON 문자열 규칙대로 처리해야 합니다. 결과가 맞는지는 `perl -MJSON::PP -e` 로 읽어 보면 확인됩니다.',
     r"""cat > /tmp/tojson.sh <<'EOF'
#!/bin/bash
first=1
printf '['
while IFS= read -r -d '' n; do
  n=${n//\\/\\\\}
  n=${n//\"/\\\"}
  [ $first = 1 ] || printf ','
  first=0
  printf '"%s"' "$n"
done < <(find "$1" -maxdepth 1 -type f -printf '%f\0' | LC_ALL=C sort -z)
printf ']\n'
EOF
bash /tmp/tojson.sh /srv/lab/files

# 쉼표는 첫 항목 뒤부터 앞에 붙이고, 역슬래시를 먼저 두 개로 바꾼 뒤 큰따옴표에 역슬래시를 붙인다(순서를 바꾸면 방금 붙인 역슬래시가 다시 두 배가 된다). 파일이 없으면 [ 와 ] 만 남아 [] 가 된다""",
     FILES, [chk('스크립트가 있다', '[ -s /tmp/tojson.sh ]'),
             chk('이름이 까다로운 폴더도 올바른 JSON 이다', T7_PRE + r'''( chkj "$W/d1" ); rc=$?; rm -rf $W; [ $rc = 0 ]'''),
             chk('다른 폴더에서도 맞다', T7_PRE + r'''( chkj "$W/d2" ); rc=$?; rm -rf $W; [ $rc = 0 ]'''),
             chk('파일이 없으면 빈 배열이다', T7_PRE + r'''( chkj "$W/d3" ); rc=$?; rm -rf $W; [ $rc = 0 ]''')])
# 9
b.choice('한 달 뒤가 없는 날짜에서', "`date -d '2026-01-31 +1 month' +%F` 를 실행하면 어떻게 될까요?", '2026년 2월은 며칠까지 있는지, 없는 날짜를 만나면 date 가 어떻게 하는지 생각해 보세요.',
         ['2026-02-28 (그 달의 마지막 날짜로 맞춘다)', '2026-03-03 (없는 날은 다음 달로 넘어감)', '2026-03-01 (다음 달 첫날로 맞춰 준다)', '오류 메시지만 나오고 날짜는 안 나온다'], 1,
         '`date` 는 월만 더하고 일은 그대로 둔 뒤 달력에 없는 날짜는 다음 달로 넘겨 계산합니다. 1월 31일 + 1개월은 2월 31일인데, 2026년 2월은 28일까지라 3일이 넘쳐 3월 3일이 됩니다. 그래서 "매달 말일" 같은 날짜는 `date -d "2026-02-01 +1 month -1 day"` 처럼 달의 1일에서 출발해 계산하는 것이 안전합니다.')
# 10
b.fill('시작 폴더를 뺀 상대 경로', '`/srv/app` 에서 찾은 `/srv/app/conf/web.yaml` 을 시작 폴더 부분을 뺀 `conf/web.yaml` 모양으로 출력하려고 합니다. 빈칸을 채우세요.', '`find` 의 출력 서식 글자 중에는 전체 경로, 파일 이름만, 폴더 부분만, 시작점을 뺀 경로를 각각 내는 것이 있습니다.',
       "find /srv/app -type f -printf '{0}\\n'", ['%P', '%p', '%f', '%h', '%H'], [0],
       '`%P` 는 시작점(`/srv/app/`)을 뺀 경로 `conf/web.yaml`, `%p` 는 전체 경로 `/srv/app/conf/web.yaml`, `%f` 는 파일 이름 `web.yaml`, `%h` 는 파일이 든 폴더 `/srv/app/conf`, `%H` 는 시작점 `/srv/app` 입니다. 두 폴더를 비교하려고 목록을 만들 때 `%P` 를 쓰면 경로 앞부분이 달라도 같은 모양으로 맞출 수 있습니다.')
# 11
b.order('오류 나는 정리 스크립트를 고치는 순서', '`find` 가 오류를 내며 멈추는 정리 스크립트를 고치려 합니다. 이유를 짐작으로 정하지 않고, 고친 스크립트는 시험 폴더에서만 돌려 보며, 결과는 지워진 것과 남은 것 양쪽에서 확인합니다. 올바른 순서로 놓으세요.', '고치기 전에 무엇을 알아야 하고, 확인은 언제 할 수 있는지 따져 보세요.',
        ['남겨야 할 파일이 남았는지, 지워야 할 파일이 지워졌는지 비교한다', '오류가 말하는 옵션들의 관계를 확인해 원인을 정한다', '원인을 없애는 방향으로 find 명령을 고친다', '스크립트를 시험 폴더에 돌려 find 가 내는 오류 문장을 읽는다', '고친 스크립트를 시험 폴더에서 돌린다'], [3, 1, 2, 4, 0],
        '먼저 돌려서 오류 문장을 읽고, 그 문장이 가리키는 옵션 관계(-delete 가 -depth 를 켜면 -prune 이 무력해진다)로 원인을 정한 뒤에 고칩니다. 고친 뒤에야 시험 폴더에서 돌려 볼 수 있고, 결과는 지워진 것과 남은 것을 모두 대조해야 합니다. 오류만 사라졌다고 끝내면 보존 폴더까지 지워진 줄 모를 수 있습니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/tmp/tojson.sh', runs=['bash /tmp/tojson.sh /srv/lab/files'], end='jq 가 있으면 jq -R . | jq -s . 로 더 안전하게 만든다. 손으로 만든 JSON 은 늘 파서로 한 번 읽어 본다', code=r'''
#!/bin/bash
first=1
printf '['
# 이름을 NUL 문자로 끊어 받으면 공백이나 줄바꿈이 든 이름도 중간에 끊기지 않는다
while IFS= read -r -d '' n; do
  #[ 이름 안의 역슬래시를 두 개로, 그다음 큰따옴표를 \" 로 바꾼다. ${n//찾을것/바꿀것} 에서 역슬래시는 \\ 로 적는다
  #> JSON 문자열 안에서 이 두 글자는 앞에 역슬래시가 있어야 한다. 순서를 바꾸면 방금 붙인 역슬래시가 다시 두 개가 된다
  n=${n//\\/\\\\}
  n=${n//\"/\\\"}
  #]
  #[ 첫 이름이 아니면 쉼표를 먼저 찍고, first=0 으로 바꾼다
  #> 쉼표를 뒤가 아니라 앞에 붙이면 마지막에 남는 쉼표가 없다
  [ $first = 1 ] || printf ','
  first=0
  #]
  printf '"%s"' "$n"
done < <(find "$1" -maxdepth 1 -type f -printf '%f\0' | LC_ALL=C sort -z)
printf ']\n'
'''),
})

if __name__ == '__main__':
    preview(b)
