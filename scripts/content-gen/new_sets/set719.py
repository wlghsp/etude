import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 719: 단원 54(텍스트·파일 도구 심화)의 일곱 번째 짝 실습. 퀴즈로만 본 sort·join·paste·sha256sum·tar 옵션과 로케일 함정을 "스크립트로 만들어 다른 입력에도 돌려 보는" 과제로 바꾼다.
# 비교한 기존 세트 (리눅스 terminal 전체 + 형제 세트 641~718 의 터미널·퀴즈 제목):
#  - 480(grep -E·-o·-vc·-nw, sort -k·-h, uniq -c 빈도, join 기본, sha256sum -c), 648(comm·grep -P·증분 tar·번호 백업·mktemp·${p%/*}·pipefail),
#    659(sort -V·헤더 다중 키·uniq -d/-u·패치 왕복·zip -x·gzip -t·grep -Fwf·touch -r·여러 글자 구분자), 676(tar --exclude-from/--transform·ln -r·paste -sd,·cut -c 고정폭·mv -n),
#    691(재현 가능한 tar.gz·cp -al·grep -L·join -v·폴더 패치·set -e·링크로 불린 스크립트·uniq -f), 699(링크 풀어 묶기·--exclude-tag·diff -I·csplit/split 머리글·EUC-KR→UTF-8·zip -FS),
#    643(split 합치기·printf 표), 669(wc -m vs -c·BOM·CRLF), 660·668(awk 합치기·tac 없이 뒤집기), 693(csplit·고정 길이 레코드), 700(tab→공백·nl·dd), 708(정렬 결과 제자리 쓰기·같은 내용 사본), 709(주석·공백 걷기·교차표)
#  1) sort -M: 달 이름(Jan~Dec)을 달력 순서로. 659 는 -V(버전), 189·480·344 는 -n·-h·-t -k 뿐이다. 날짜가 한 자리/두 자리 섞여 -M 만으로는 틀리게 나오는 함정.
#  2) 같은 시각은 입력 파일 순서 유지(sort -s / -m): 691 의 "타임스탬프만 다른 연속 로그 합쳐 세기"는 uniq, 여기는 정렬 안정성(마지막 수단 비교가 끼어들면 순서가 깨짐)과 인자 순서.
#  3) sha256sum -c --ignore-missing: 480 은 "바뀐 파일 찾기", 691·648 은 -c 기본. 여기는 목록에는 있지만 받지 않은 파일이 섞인 부분 내려받기를 폴더 인자로 점검(cd 필요).
#  4) join -a1 -e0 -o: 480 은 공통 열 합치기, 691 은 -v(짝 없는 쪽만). 여기는 왼쪽 표를 모두 남기고 빈 칸을 0 으로 채우는 왼쪽 조인 + 정렬 안 된 입력(join 이 정렬을 요구).
#  5) UTF-8 한글 이름 가리기: 669 는 wc -m, 676 은 ASCII 고정폭 cut -c. 여기는 cut -c·mawk 가 바이트 단위라 한글이 깨지는 함정을 글자 단위 도구(perl -CSD 등)로 넘는다. (sed 4.8 은 ^ 로 고정한 . 이 U+D400~D7A3 한글 932자와 맞지 않는 버그가 있음)
#  6) paste - - - : 676 은 paste -sd, (한 줄로), 344 는 두 파일 옆으로. 여기는 표준입력을 3줄씩 한 레코드로 묶는 것(이름에 공백이 있어 xargs -n3 은 틀림).
#  7) tar --keep-newer-files: 676·648 은 일부만 풀기·증분 묶기, mv -n 은 덮어쓰기 금지. 여기는 복원할 때 "묶음 이후에 고친(더 새로운) 파일은 지키고 지워진 것·더 오래된 것만 되살리기".
#  8) IP 를 옥텟 숫자 순서로 정렬하고 세기: 341·480 의 sort | uniq -c 는 문자 순서 또는 횟수 순서뿐. 여기는 10.0.0.9 < 10.0.0.10 이 되게 -t. -k 를 여러 번.
#  (퀴즈) sort -m 에 정렬 안 된 입력(189 는 sort -c 확인뿐), sort -k1,1M 서식, 복원 순서(266·660 은 설정 비교·반영이라 tar 복원과 다르다).
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU coreutils 8.32, tar 1.34, mawk). 학습자 터미널은 LANG=C.UTF-8 이 들어가지만 verify 는 아니므로 과제 5 는 LC_ALL 을 명시한다.
# 체크는 학습자가 만든 스크립트를 다른 입력으로 돌려 보고(하드코딩 방지), 결과는 /tmp/.g* 폴더에 받아 trap 으로 지운다.

CLEAN = "rm -rf /srv/lab /tmp/.g[0-9]* /tmp/*.sh /tmp/*.txt /tmp/*.csv; mkdir -p /srv/lab"

SETUP1 = CLEAN + """
cat > /srv/lab/auth.log <<'EOF'
Nov 3 10:02:11 web1 login ok
Apr 12 23:10:00 web2 disk warn
Nov 10 08:15:30 web1 login fail
Jan 9 01:00:45 db1 backup start
Nov 3 09:59:01 web2 login ok
Dec 1 00:00:05 web1 reboot
Feb 28 12:00:00 db1 backup done
Aug 7 17:45:10 web1 deploy
Nov 3 10:02:09 db1 slow query
Mar 15 06:30:00 web2 cron
EOF"""

SETUP2 = CLEAN + """
mkdir -p /srv/lab/logs
cat > /srv/lab/logs/web-a.log <<'EOF'
10:00:01 login-ok from-a
10:00:05 zulu-job from-a
10:00:09 done from-a
EOF
cat > /srv/lab/logs/web-b.log <<'EOF'
10:00:02 ping from-b
10:00:05 mike-job from-b
10:00:08 timeout from-b
EOF
cat > /srv/lab/logs/web-c.log <<'EOF'
10:00:05 alpha-job from-c
10:00:05 beta-job from-c
10:00:07 retry from-c
EOF"""

SETUP3 = CLEAN + """
mkdir -p /srv/lab/dl
cd /srv/lab/dl
for n in agent-2.0.tgz agent-2.1.tgz agent-2.2.tgz docs-2.1.tgz tools-2.1.tgz; do echo "payload $n" > $n; done
sha256sum agent-2.0.tgz agent-2.1.tgz agent-2.2.tgz docs-2.1.tgz tools-2.1.tgz > SHA256SUMS
rm agent-2.0.tgz agent-2.2.tgz
echo "tampered" >> docs-2.1.tgz"""

SETUP4 = CLEAN + """
cat > /srv/lab/emp.txt <<'EOF'
e04 kim
e01 lee
e07 park
e02 choi
e10 han
e03 seo
EOF
cat > /srv/lab/leave.txt <<'EOF'
e07 12
e02 5
e99 3
e01 9
e04 0
EOF"""

SETUP5 = CLEAN + """
cat > /srv/lab/members.csv <<'EOF'
홍길동,010-1111-2222
김철,010-3333-4444
남궁민수,010-5555-6666
이영희,010-7777-8888
EOF"""

SETUP6 = CLEAN + """
cat > /srv/lab/people.txt <<'EOF'
Kim Minsu
minsu.kim@example.com
Platform Team
Lee Jiwoo
jiwoo.lee@example.com
Data Engineering
Park Hana
hana.park@example.com
Ops
EOF"""

SETUP7 = CLEAN + """
mkdir -p /srv/lab/app
cd /srv/lab/app
echo site-v1 > site.conf; echo db-v1 > db.conf; echo cache-v1 > cache.conf; echo notes-v1 > notes.txt
touch -d '2026-11-10 12:00:00' site.conf db.conf cache.conf notes.txt
tar -cf /srv/lab/backup.tar -C /srv/lab/app .
echo edited-after-backup > site.conf; touch -d '2026-11-20 09:00:00' site.conf
rm db.conf
echo stale > cache.conf; touch -d '2026-11-01 09:00:00' cache.conf
sha256sum /srv/lab/backup.tar > /srv/lab/.bk.sha"""

SETUP8 = CLEAN + """
cat > /srv/lab/access.log <<'EOF'
10.0.0.10 - - [01/Nov/2026:10:00:01] "GET /a" 200
10.0.0.9 - - [01/Nov/2026:10:00:02] "GET /b" 200
10.0.0.100 - - [01/Nov/2026:10:00:03] "GET /a" 404
10.0.0.9 - - [01/Nov/2026:10:00:04] "GET /c" 200
192.0.2.5 - - [01/Nov/2026:10:00:05] "GET /a" 200
10.0.0.10 - - [01/Nov/2026:10:00:06] "GET /a" 200
10.0.1.2 - - [01/Nov/2026:10:00:07] "GET /d" 500
192.0.2.50 - - [01/Nov/2026:10:00:08] "GET /a" 200
10.0.0.9 - - [01/Nov/2026:10:00:09] "GET /a" 200
10.0.10.1 - - [01/Nov/2026:10:00:10] "GET /e" 200
9.9.9.9 - - [01/Nov/2026:10:00:11] "GET /a" 200
192.0.2.5 - - [01/Nov/2026:10:00:12] "GET /a" 200
EOF"""

b = SetBuilder(719, '텍스트·파일 도구 심화 손연습 5: 달 이름 정렬, 같은 시각은 파일 순서 유지, 받은 파일만 체크섬 점검, 빈칸을 0 으로 합치기, 한글 이름 가리기, 세 줄 레코드 펴기, 최근 수정 지키며 복원, IP 숫자 순서',
               '앞 단원에서 옵션으로만 본 정렬·합치기·검증·복원 도구를 스크립트로 만들어 다른 입력에도 돌려 봅니다. 달 이름(Jan~Dec)을 달력 순서로 정렬하고, 시각이 같은 줄은 파일 순서를 유지하며 로그를 합치고, 받지 않은 파일이 섞인 체크섬 목록을 점검하고, 짝이 없는 줄도 0 으로 채워 두 표를 합치고, UTF-8 한글 이름을 글자 단위로 가리고, 세 줄짜리 레코드를 CSV 로 펴고, tar 복원 때 나중에 고친 파일을 지키고, IP 를 번호 순서로 세어 봅니다.',
               'linux', '리눅스', 54, 90, '🧮',
               [{"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "join(1)", "url": "https://man7.org/linux/man-pages/man1/join.1.html"},
                {"title": "sha256sum(1)", "url": "https://man7.org/linux/man-pages/man1/sha256sum.1.html"},
                {"title": "GNU tar: Overwrite Old Files", "url": "https://www.gnu.org/software/tar/manual/html_node/Overwrite-Old-Files.html"}], 719)

# 1
b.nt('달 이름이 찍힌 로그를 달력 순서로 정렬하기',
     '`/srv/lab/auth.log` 는 `Nov 3 10:02:11 web1 ...` 처럼 **영어 달 약어, 날(한 자리면 한 자리 그대로), 시각**으로 시작하는 로그입니다. 달력 순서(달 → 날 → 시각)로 정렬해 표준출력에 내는 스크립트 `/tmp/by_date.sh` 를 만드세요. 로그 파일은 인자로 받습니다 (`bash /tmp/by_date.sh 파일`).\n\n채점은 이 로그와 다른 로그로도 스크립트를 돌려 봅니다.',
     '문자 순서(`sort` 기본)로는 Apr 가 Jan 보다 앞에 옵니다. `sort` 에는 달 이름을 알아보는 정렬 방식과 숫자 정렬이 있고, 칸마다 다른 방식을 줄 수 있습니다(`man sort` 의 `-k` 와 키 옵션).',
     "cat > /tmp/by_date.sh <<'EOF'\nLC_ALL=C sort -k1,1M -k2,2n -k3,3 \"$1\"\nEOF\nbash /tmp/by_date.sh /srv/lab/auth.log\n\n# -k1,1M 은 첫 칸을 달 이름(Jan<...<Dec)으로, -k2,2n 은 둘째 칸을 숫자로(3 < 10), -k3,3 은 시각을 문자로 비교한다. sort -M 만 쓰면 달만 보고 나머지는 줄 전체를 문자로 비교해 Nov 10 이 Nov 3 보다 앞에 온다",
     SETUP1,
     [chk('스크립트가 있다', '[ -s /tmp/by_date.sh ]'),
      chk('이 로그가 달력 순서로 나온다',
          'trap "rm -rf /tmp/.g1" EXIT; d=/tmp/.g1; rm -rf $d; mkdir -p $d; bash /tmp/by_date.sh /srv/lab/auth.log > $d/o 2>/dev/null </dev/null; LC_ALL=C sort -k1,1M -k2,2n -k3,3 /srv/lab/auth.log > $d/r; cmp -s $d/o $d/r'),
      chk('다른 로그로 해도 달력 순서로 나온다',
          'trap "rm -rf /tmp/.g1" EXIT; d=/tmp/.g1; rm -rf $d; mkdir -p $d; t=$(date +%s%N); '
          'printf "%s\\n" "Sep 9 22:00:00 a" "Sep 10 01:00:00 b" "May 31 12:00:00 c" "Jun 1 00:00:01 d" "Oct 2 03:03:03 e" "Mar 31 23:59:59 f" "Jul 4 04:04:04 g" "May 4 08:00:00 h" "Sep 9 08:30:00 i" "Dec 25 00:00:00 j" | sed "s/\\$/ $t/" > $d/in; '
          'bash /tmp/by_date.sh $d/in > $d/o 2>/dev/null </dev/null; LC_ALL=C sort -k1,1M -k2,2n -k3,3 $d/in > $d/r; cmp -s $d/o $d/r && [ "$(head -n 1 $d/o | cut -c1-3)" = Mar ]')])
# 2
b.nt('같은 시각이면 입력 순서를 지켜 로그 합치기',
     '`/srv/lab/logs` 의 `web-a.log`, `web-b.log`, `web-c.log` 는 서버 세 대의 로그이고, 각 파일은 이미 줄 첫 칸(시각)순입니다. 이를 시각순으로 합쳐 표준출력에 내는 스크립트 `/tmp/merge_logs.sh` 를 만드세요. 파일은 인자로 받고(개수·이름·순서는 호출마다 다릅니다), **같은 시각에 찍힌 줄은 인자로 준 파일 순서대로, 한 파일 안에서는 원래 순서대로** 놓아야 합니다.\n\n채점은 다른 파일 세 개를 다른 순서로 넘겨 돌려 봅니다.',
     '정렬 기준을 첫 칸으로 한정해도, 기준이 같을 때는 기본으로 줄 전체를 문자로 비교해 순서를 다시 정합니다. 그 마지막 수단 비교를 끄는 옵션이 있습니다. 이미 정렬된 파일을 합치는 전용 모드도 있습니다(`man sort`).',
     "cat > /tmp/merge_logs.sh <<'EOF'\nsort -m -s -k1,1 \"$@\"\nEOF\nbash /tmp/merge_logs.sh /srv/lab/logs/web-a.log /srv/lab/logs/web-b.log /srv/lab/logs/web-c.log\n\n# -k1,1 로 시각만 비교하고 -s 로 \"기준이 같을 때 줄 전체로 다시 비교\"를 끄면 입력 순서가 유지된다. -m 은 이미 정렬된 파일을 합치기만 해서 빠르다(-m 없이 sort -s 만 써도 결과는 같다)",
     SETUP2,
     [chk('스크립트가 있다', '[ -s /tmp/merge_logs.sh ]'),
      chk('이 세 파일을 시각순으로, 같은 시각은 파일 순서대로 합친다',
          'trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; L=/srv/lab/logs; bash /tmp/merge_logs.sh $L/web-a.log $L/web-b.log $L/web-c.log > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "10:00:01 login-ok from-a" "10:00:02 ping from-b" "10:00:05 zulu-job from-a" "10:00:05 mike-job from-b" "10:00:05 alpha-job from-c" "10:00:05 beta-job from-c" "10:00:07 retry from-c" "10:00:08 timeout from-b" "10:00:09 done from-a" > $d/r; cmp -s $d/o $d/r'),
      chk('다른 파일을 다른 순서로 줘도 인자 순서를 지킨다',
          'trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; t=$(date +%s%N); '
          'printf "%s\\n" "10:00:05 aaa-$t" "10:00:09 end1" > $d/f1; printf "%s\\n" "10:00:05 mmm-$t" "10:00:05 bbb-$t" "10:00:08 end2" > $d/f2; printf "%s\\n" "10:00:05 zzz-$t" "10:00:06 end3" > $d/f3; '
          'bash /tmp/merge_logs.sh $d/f3 $d/f1 $d/f2 > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "10:00:05 zzz-$t" "10:00:05 aaa-$t" "10:00:05 mmm-$t" "10:00:05 bbb-$t" "10:00:06 end3" "10:00:08 end2" "10:00:09 end1" > $d/r; cmp -s $d/o $d/r'),
      chk('파일이 두 개나 네 개여도 맞다',
          'trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; t=$(date +%s%N); '
          'printf "%s\\n" "10:00:05 yyy-$t" "10:00:06 e1" > $d/f1; printf "%s\\n" "10:00:05 ccc-$t" "10:00:07 e2" > $d/f2; printf "%s\\n" "10:00:05 bbb-$t" > $d/f3; printf "%s\\n" "10:00:04 e4" "10:00:05 aaa-$t" > $d/f4; '
          'bash /tmp/merge_logs.sh $d/f2 $d/f1 > $d/o2 2>/dev/null </dev/null; bash /tmp/merge_logs.sh $d/f4 $d/f3 $d/f2 $d/f1 > $d/o4 2>/dev/null </dev/null; '
          'printf "%s\\n" "10:00:05 ccc-$t" "10:00:05 yyy-$t" "10:00:06 e1" "10:00:07 e2" | cmp -s - $d/o2 && '
          'printf "%s\\n" "10:00:04 e4" "10:00:05 aaa-$t" "10:00:05 bbb-$t" "10:00:05 ccc-$t" "10:00:05 yyy-$t" "10:00:06 e1" "10:00:07 e2" | cmp -s - $d/o4')])
# 3
b.nt('받은 파일만 체크섬 점검해 어긋난 이름 뽑기',
     '배포 서버 `/srv/lab/dl` 에는 체크섬 목록 `SHA256SUMS`(파일 5개분)가 있지만, 실제로 내려받은 파일은 일부뿐입니다. 폴더를 인자로 받아, **그 폴더 안에 있는 파일 중 체크섬이 목록과 다른 파일의 이름만** 한 줄에 하나씩 표준출력에 내는 스크립트 `/tmp/verify_dl.sh` 를 만드세요 (`bash /tmp/verify_dl.sh /srv/lab/dl`). 아직 받지 않은 파일은 문제로 치지 않습니다. 파일 안의 내용이나 목록은 고치지 마세요.\n\n채점은 다른 폴더들로도 돌려 보고, 스크립트는 어느 폴더에서 불려도 동작해야 합니다.',
     '`sha256sum -c` 는 목록의 상대 경로를 지금 있는 폴더 기준으로 찾습니다. 목록에만 있고 파일이 없는 줄을 건너뛰게 하는 옵션이 있습니다(`man sha256sum`). 결과 줄에서 이름만 남기는 일은 문자열 도구로 합니다.',
     "cat > /tmp/verify_dl.sh <<'EOF'\ncd \"$1\" || exit 1\nsha256sum -c --ignore-missing SHA256SUMS 2>/dev/null | grep ': FAILED$' | sed 's/: FAILED$//'\nEOF\nbash /tmp/verify_dl.sh /srv/lab/dl\n\n# 목록에 있는데 파일이 없으면 -c 는 FAILED open or read 를 내고 종료 코드도 실패다. --ignore-missing 이 그런 줄을 건너뛴다. cd 를 빼면 상대 경로 파일을 못 찾아 모두 건너뛰어 어긋난 파일도 못 잡는다",
     SETUP3,
     [chk('스크립트가 있다', '[ -s /tmp/verify_dl.sh ]'),
      chk('받은 파일 중 어긋난 것만 나온다',
          'trap "rm -rf /tmp/.g3" EXIT; d=/tmp/.g3; rm -rf $d; mkdir -p $d; cd /; bash /tmp/verify_dl.sh /srv/lab/dl 2>/dev/null </dev/null | LC_ALL=C sort > $d/o; printf "docs-2.1.tgz\\n" | cmp -s - $d/o'),
      chk('다른 폴더도 맞게 가린다',
          'trap "rm -rf /tmp/.g3" EXIT; d=/tmp/.g3; rm -rf $d; mkdir -p $d/b $d/c; t=$(date +%s%N); '
          '(cd $d/b; for n in x1 x2 x3 x4 x5; do echo "$n $t" > $n; done; sha256sum x1 x2 x3 x4 x5 > SHA256SUMS; rm x1 x3; echo more >> x4; echo more >> x5); '
          '(cd $d/c; for n in y1 y2 y3; do echo "$n $t" > $n; done; sha256sum y1 y2 y3 > SHA256SUMS; rm y2); '
          'cd /; bash /tmp/verify_dl.sh $d/b 2>/dev/null </dev/null | LC_ALL=C sort > $d/ob; bash /tmp/verify_dl.sh $d/c 2>/dev/null </dev/null > $d/oc; '
          'printf "x4\\nx5\\n" | cmp -s - $d/ob && [ ! -s $d/oc ]')])
# 4
b.nt('짝이 없어도 0 으로 채워 두 표 합치기',
     '`/srv/lab/emp.txt`(직원 `사번 이름`)와 `/srv/lab/leave.txt`(`사번 쓴 휴가 일수`)가 있습니다. 두 파일 모두 **정렬되어 있지 않습니다.** 휴가 표에는 기록이 없는 직원도 있고, 직원이 아닌 사번도 섞여 있습니다. 직원 **전원**을 `사번 이름 일수` 로 사번 순서대로 표준출력에 내되, 휴가 기록이 없는 직원의 일수는 `0` 으로 하는 스크립트 `/tmp/leave_report.sh` 를 만드세요 (`bash /tmp/leave_report.sh 직원파일 휴가파일`). 직원이 아닌 사번은 나오면 안 됩니다.\n\n채점은 다른 두 파일로도 돌려 봅니다.',
     '`join` 은 두 입력이 모두 키 기준으로 정렬되어 있어야 하고, 기본은 양쪽에 다 있는 줄만 냅니다. 한쪽 파일의 줄을 전부 남기는 옵션, 빈 칸에 넣을 값을 정하는 옵션, 출력 칸을 고르는 옵션이 각각 있습니다(`man join`). 정렬은 입력을 넘기기 전에 합니다.',
     "cat > /tmp/leave_report.sh <<'EOF'\nLC_ALL=C sort -k1,1 \"$1\" > /tmp/.emp.$$\nLC_ALL=C sort -k1,1 \"$2\" > /tmp/.lv.$$\nLC_ALL=C join -a1 -e0 -o 1.1,1.2,2.2 /tmp/.emp.$$ /tmp/.lv.$$\nrm -f /tmp/.emp.$$ /tmp/.lv.$$\nEOF\nbash /tmp/leave_report.sh /srv/lab/emp.txt /srv/lab/leave.txt\n\n# -a1 은 첫 파일의 짝 없는 줄도 낸다(왼쪽 조인), -e0 은 빈 칸을 0 으로, -o 는 출력 칸(1.1 은 첫 파일 1열)을 정한다. 정렬하지 않고 join 하면 \"not in sorted order\" 경고와 함께 일부 줄이 빠진다",
     SETUP4,
     [chk('스크립트가 있다', '[ -s /tmp/leave_report.sh ]'),
      chk('이 두 파일로 직원 전원이 나오고 기록 없는 직원은 0 이다',
          'trap "rm -rf /tmp/.g4" EXIT; d=/tmp/.g4; rm -rf $d; mkdir -p $d; bash /tmp/leave_report.sh /srv/lab/emp.txt /srv/lab/leave.txt 2>/dev/null </dev/null | awk \'{print $1, $2, $3}\' > $d/o; '
          'printf "%s\\n" "e01 lee 9" "e02 choi 5" "e03 seo 0" "e04 kim 0" "e07 park 12" "e10 han 0" | cmp -s - $d/o'),
      chk('다른 파일로 해도 맞다',
          'trap "rm -rf /tmp/.g4" EXIT; d=/tmp/.g4; rm -rf $d; mkdir -p $d; t=$(date +%s | tail -c 4); '
          'printf "%s\\n" "p05 n$t" "p01 aa" "p09 zz" "p03 bb" "p12 cc" "p02 dd" > $d/e; printf "%s\\n" "p09 4" "p03 20" "p77 1" "p12 7" > $d/l; '
          'bash /tmp/leave_report.sh $d/e $d/l 2>/dev/null </dev/null | awk \'{print $1, $2, $3}\' > $d/o; '
          'awk \'NR==FNR{v[$1]=$2; next} {print $1, $2, ($1 in v) ? v[$1] : 0}\' $d/l $d/e | LC_ALL=C sort -k1,1 > $d/r; cmp -s $d/o $d/r')])
# 5
b.nt('한글 이름은 첫 글자만 남기고 가리기',
     '`/srv/lab/members.csv` 는 `이름,전화번호` 한 줄씩이고 이름은 UTF-8 한글(2~4글자)입니다. 개인정보를 가려서 보여 주려고, **이름의 첫 글자만 남기고 나머지 글자를 한 글자당 `*` 하나로** 바꿔(예: 3글자 이름이면 `*` 두 개) 표준출력에 내는 스크립트 `/tmp/mask_names.sh` 를 만드세요 (`bash /tmp/mask_names.sh 파일`). 전화번호는 그대로 둡니다.\n\n채점은 `LC_ALL=C.UTF-8` 상태에서 다른 이름들로도 돌려 봅니다.',
     '`cut -c` 나 awk 가 한글 한 글자를 몇 바이트로 세는지 `od -c` 로 확인해 보세요. 글자 단위로 다룰 수 있는 방법이 필요합니다. 도구에 따라 한글 일부에서 결과가 달라질 수 있으니, 이름이 다양한 입력으로 결과를 꼭 눈으로 확인하세요(`perl` 은 `-C` 옵션으로 UTF-8 을 다룹니다).',
     "cat > /tmp/mask_names.sh <<'EOF'\nperl -CSD -pe 's/^([^,])([^,]*)/$1 . (\"*\" x length($2))/e' \"$1\"\nEOF\nbash /tmp/mask_names.sh /srv/lab/members.csv\n\n# cut -c 와 mawk 는 UTF-8 한글(3바이트)을 바이트로 세어 글자가 깨진다. perl -CSD 는 입출력을 UTF-8 로 읽어 length 가 글자 수다. bash 의 ${n:0:1} 이나 sed 의 [^,] 도 된다. 주의: 이 sandbox 의 GNU sed 4.8(C.UTF-8)에서는 ^ 로 시작점을 고정한 . 이 U+D400~U+D7A3 의 한글 932자(홍·한 등)와 맞지 않는다(고정하지 않은 . 과 [^,] 는 전부 맞는다). 로케일을 바꿔도 해결되지 않는다",
     SETUP5,
     [chk('스크립트가 있다', '[ -s /tmp/mask_names.sh ]'),
      chk('이 파일의 이름이 가려져 나온다',
          'trap "rm -rf /tmp/.g5" EXIT; d=/tmp/.g5; rm -rf $d; mkdir -p $d; LC_ALL=C.UTF-8 bash /tmp/mask_names.sh /srv/lab/members.csv > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "홍**,010-1111-2222" "김*,010-3333-4444" "남***,010-5555-6666" "이**,010-7777-8888" | cmp -s - $d/o'),
      chk('다른 이름과 번호로 해도 맞다',
          'trap "rm -rf /tmp/.g5" EXIT; d=/tmp/.g5; rm -rf $d; mkdir -p $d; t=$(date +%s | tail -c 5); '
          'printf "%s\\n" "최수,010-0000-$t" "독고탁구,010-1234-$t" "한가인,010-9999-$t" > $d/in; LC_ALL=C.UTF-8 bash /tmp/mask_names.sh $d/in > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "최*,010-0000-$t" "독***,010-1234-$t" "한**,010-9999-$t" | cmp -s - $d/o')])
# 6
b.nt('세 줄이 한 사람인 목록을 한 줄 CSV 로 펴기',
     '`/srv/lab/people.txt` 는 사람마다 **이름, 이메일, 소속** 세 줄이 이어진 목록(빈 줄 없음)입니다. 이름과 소속에는 공백이 들어 있을 수 있습니다. 이를 사람당 `이름,이메일,소속` 한 줄로 펴서 표준출력에 내는 스크립트 `/tmp/to_csv.sh` 를 만드세요 (`bash /tmp/to_csv.sh 파일`).\n\n채점은 사람 수가 다른 다른 파일로도 돌려 봅니다.',
     '표준입력의 줄을 같은 출력 줄에 이어 붙이는 도구가 있고, 입력 자리에 `-` 를 여러 번 쓰면 줄을 번갈아 가져옵니다. 단어 단위로 끊어 읽는 방법(공백이 든 이름)은 맞지 않습니다.',
     "cat > /tmp/to_csv.sh <<'EOF'\npaste -d, - - - < \"$1\"\nEOF\nbash /tmp/to_csv.sh /srv/lab/people.txt\n\n# paste 의 각 - 는 같은 표준입력에서 줄을 하나씩 가져온다. - - - 이면 세 줄이 한 줄이 된다. xargs -n3 은 공백 단위로 끊어 \"Kim Minsu\" 가 둘로 갈라진다(awk 'ORS=NR%3?\",\":\"\\n\"' 도 같은 결과)",
     SETUP6,
     [chk('스크립트가 있다', '[ -s /tmp/to_csv.sh ]'),
      chk('이 파일이 사람당 한 줄로 나온다',
          'trap "rm -rf /tmp/.g6" EXIT; d=/tmp/.g6; rm -rf $d; mkdir -p $d; bash /tmp/to_csv.sh /srv/lab/people.txt > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "Kim Minsu,minsu.kim@example.com,Platform Team" "Lee Jiwoo,jiwoo.lee@example.com,Data Engineering" "Park Hana,hana.park@example.com,Ops" | cmp -s - $d/o'),
      chk('다른 파일로 해도 맞다',
          'trap "rm -rf /tmp/.g6" EXIT; d=/tmp/.g6; rm -rf $d; mkdir -p $d; t=$(date +%s | tail -c 5); '
          'printf "%s\\n" "Han Solo $t" "solo@example.com" "Ops North" "Ann Lee" "ann@example.com" "QA" > $d/in; bash /tmp/to_csv.sh $d/in > $d/o 2>/dev/null </dev/null; '
          'printf "%s\\n" "Han Solo $t,solo@example.com,Ops North" "Ann Lee,ann@example.com,QA" | cmp -s - $d/o')])
# 7
b.nt('나중에 고친 파일은 지키며 백업에서 복원하기',
     '`/srv/lab/backup.tar` 는 `/srv/lab/app` 폴더 안을 묶은 백업(앞에 폴더 이름 없이 `./` 로 시작)입니다. 백업 뒤에 `app` 에서 파일 하나를 **새로 고쳤고**, 하나는 **지웠고**, 또 하나는 **옛날 내용으로 바뀌어** 버렸습니다. 백업을 `/srv/lab/app` 에 풀어서, **지워진 것과 옛날로 돌아간 것은 백업 내용으로 되살리고, 백업보다 나중에 고친 파일은 그대로 두세요.** 풀기 전에 `app` 를 따로 복사해 둘 필요는 없습니다. `backup.tar` 는 그대로 둡니다. 여기서 "더 오래됐다"는 파일의 수정 시각이 백업에 든 같은 파일보다 앞선다는 뜻입니다. 되살린 파일의 수정 시각도 백업에 있던 그대로여야 합니다.',
     '`tar` 는 풀 때 이미 있는 파일을 어떻게 할지 정하는 옵션이 여러 개 있습니다. 모두 지키는 것, 모두 덮어쓰는 것, 수정 시각을 비교해 정하는 것이 다릅니다(GNU tar 매뉴얼의 "Overwrite Old Files"). 어떤 파일이 어느 쪽인지는 `ls -l` 의 시각으로 알 수 있습니다.',
     "tar -tvf /srv/lab/backup.tar\nls -l --time-style=long-iso /srv/lab/app\ntar -xf /srv/lab/backup.tar -C /srv/lab/app --keep-newer-files\nhead /srv/lab/app/*\n\n# --keep-newer-files 는 디스크의 파일이 묶음 속 파일보다 새로우면 건너뛰고(\"Current ... is newer or same age\"), 없거나 더 오래된 파일은 풀어 덮어쓴다. -k(--keep-old-files)는 있는 파일을 모두 지켜 옛날로 돌아간 파일이 안 고쳐진다",
     SETUP7,
     [chk('지워진 파일이 백업 내용으로 되살아났다', '[ "$(cat /srv/lab/app/db.conf 2>/dev/null)" = db-v1 ]'),
      chk('옛날로 돌아간 파일이 백업 내용으로 돌아왔다', '[ "$(cat /srv/lab/app/cache.conf 2>/dev/null)" = cache-v1 ]'),
      chk('나중에 고친 파일은 그대로다', '[ "$(cat /srv/lab/app/site.conf 2>/dev/null)" = edited-after-backup ]'),
      chk('되살린 파일의 수정 시각이 백업 그대로이고 백업 묶음도 그대로다', '[ "$(stat -c %Y /srv/lab/app/db.conf)" = "$(date -d "2026-11-10 12:00:00" +%s)" ] && [ "$(stat -c %Y /srv/lab/app/cache.conf)" = "$(date -d "2026-11-10 12:00:00" +%s)" ] && [ "$(stat -c %Y /srv/lab/app/site.conf)" = "$(date -d "2026-11-20 09:00:00" +%s)" ] && sha256sum -c --status /srv/lab/.bk.sha'),
      chk('나머지는 그대로이고 군더더기가 없다', '[ "$(cat /srv/lab/app/notes.txt 2>/dev/null)" = notes-v1 ] && [ "$(ls -A /srv/lab/app | wc -l)" -eq 4 ] && [ -s /srv/lab/backup.tar ]')])
# 8
b.nt('IP 별 요청 수를 IP 번호 순서로 세기',
     '`/srv/lab/access.log` 의 줄은 IP 주소로 시작합니다. IP 별 요청 횟수를 `횟수 IP`(공백 하나로 구분) 한 줄씩, **IP 를 숫자 순서**(`10.0.0.9` 가 `10.0.0.10` 보다 앞, 칸마다 숫자로 비교)로 표준출력에 내는 스크립트 `/tmp/ip_count.sh` 를 만드세요 (`bash /tmp/ip_count.sh 파일`). 횟수 순서가 아니라 IP 순서입니다. 횟수 앞의 공백은 몇 칸이든 상관없습니다.\n\n채점은 다른 로그로도 돌려 봅니다.',
     'IP 의 구분자 `.` 를 칸 구분자로 정해 4개 칸을 차례로 숫자 비교하는 방법이 있습니다. 같은 값끼리 세는 일은 정렬한 뒤에 합니다. 출력의 모양(앞 공백)은 달라도 됩니다.',
     "cat > /tmp/ip_count.sh <<'EOF'\nawk '{print $1}' \"$1\" | sort -t. -k1,1n -k2,2n -k3,3n -k4,4n | uniq -c\nEOF\nbash /tmp/ip_count.sh /srv/lab/access.log\n\n# -t. 로 . 를 구분자로 삼고 -k1,1n -k2,2n ... 으로 칸마다 숫자 비교한다(문자 정렬은 10.0.0.10 을 10.0.0.9 앞에 둔다). sort -V 도 같은 결과를 낸다. uniq -c 는 이웃한 같은 줄만 세므로 정렬이 먼저다",
     SETUP8,
     [chk('스크립트가 있다', '[ -s /tmp/ip_count.sh ]'),
      chk('이 로그의 횟수가 IP 숫자 순서로 나온다',
          'trap "rm -rf /tmp/.g8" EXIT; d=/tmp/.g8; rm -rf $d; mkdir -p $d; bash /tmp/ip_count.sh /srv/lab/access.log 2>/dev/null </dev/null | awk \'{print $1, $2}\' > $d/o; '
          'printf "%s\\n" "1 9.9.9.9" "3 10.0.0.9" "2 10.0.0.10" "1 10.0.0.100" "1 10.0.1.2" "1 10.0.10.1" "2 192.0.2.5" "1 192.0.2.50" | cmp -s - $d/o'),
      chk('다른 로그로 해도 맞다',
          'trap "rm -rf /tmp/.g8" EXIT; d=/tmp/.g8; rm -rf $d; mkdir -p $d; '
          'printf "%s\\n" "198.51.100.20 x" "198.51.100.3 x" "203.0.113.200 x" "198.51.100.20 y" "8.8.4.4 x" "198.51.100.3 z" "198.51.100.3 w" "100.64.0.1 x" > $d/in; '
          'bash /tmp/ip_count.sh $d/in 2>/dev/null </dev/null | awk \'{print $1, $2}\' > $d/o; '
          'printf "%s\\n" "1 8.8.4.4" "1 100.64.0.1" "3 198.51.100.3" "2 198.51.100.20" "1 203.0.113.200" | cmp -s - $d/o')])
# 9
b.choice('정렬 안 된 입력에 sort -m 을 쓰면', '`a.txt` 에는 `3 1 2`, `b.txt` 에는 `9 5` 가 한 줄에 하나씩 들어 있습니다(둘 다 정렬되어 있지 않음). `sort -m -n a.txt b.txt` 의 결과로 맞는 것은?', '`-m` 이 이미 정렬된 입력을 어떻게 가정하는지 떠올려 보세요.',
         ['오류 없이 끝나지만 결과는 전체 정렬이 되지 않는다', '`sort: input is not in sorted order` 오류를 내고 멈춘다', '입력을 알아서 먼저 정렬한 뒤 합쳐 `1 2 3 5 9` 로 나온다', '아무것도 출력하지 않고 종료 코드 1 로 끝난다'], 0,
         '-m 은 각 파일이 이미 정렬되어 있다고 믿고 앞에서부터 합치기만 합니다. 정렬 여부를 검사하지 않아 오류 없이 `3 1 2 9 5` 처럼 뒤섞인 결과가 나옵니다. 정렬 상태를 확인하려면 `sort -c` 를 따로 씁니다. 확실하지 않으면 -m 을 빼고 sort 에 맡기면 됩니다.')
# 10
b.fill('달 이름으로 정렬하는 키 서식', 'syslog 형식 로그(`Nov 3 10:00:00 ...`)를 첫 칸은 달 이름(Jan~Dec) 순서로, 둘째 칸은 숫자 순서로 정렬하려고 합니다. 빈칸에 알맞은 글자를 채우세요.', '키 번호 뒤에 붙이는 한 글자 서식입니다.',
       'sort -k1,1{0} -k2,2n log.txt', ['M', 'n', 'V', 'h', 'r'], [0],
       '키 뒤의 M 은 그 칸을 달 이름 약어(JAN<…<DEC)로 비교합니다. n 은 숫자, V 는 버전 숫자, h 는 사람이 읽는 크기(2K, 3G), r 은 거꾸로입니다. 키 없이 `sort -M` 만 쓰면 달만 보고 나머지는 줄 전체를 문자로 비교해 `Nov 10` 이 `Nov 3` 보다 앞에 옵니다.')
# 11
b.order('백업에서 복원하되 최근 수정을 지키는 순서', '`backup.tar` 로 `app` 폴더를 되돌리려 합니다. **묶음에 무엇이 들었는지 모르는 채로는 어떤 파일도 만들거나 바꾸지 않습니다.** 폴더에 쓰는 복원은, 되돌릴 수단(현재 상태의 사본)이 생기기 전에는 하지 않습니다. 결과 비교는 복원이 끝난 뒤에 합니다.', '읽기만 하는 일과 쓰는 일, 쓰는 일 중에서도 되돌릴 수단을 만드는 일이 언제 와야 할까요?',
        ['diff -r 로 사본과 복원된 폴더를 비교해 무엇이 바뀌었는지 본다', 'tar -xf --keep-newer-files 로 복원한다', 'cp -a 로 지금의 app 폴더를 다른 곳에 사본으로 떠 둔다', 'tar -tvf 로 묶음 안의 파일과 수정 시각을 본다'], [3, 2, 1, 0],
        '먼저 묶음 목록과 수정 시각을 읽기만 해서 복원이 무엇을 건드릴지 알아봅니다. 그다음 cp -a 로 지금 상태를 떠 두면 잘못돼도 되돌릴 수 있습니다. 그 뒤에 --keep-newer-files 로 복원하고, 마지막에 사본과 diff -r 로 비교해 의도한 파일만 바뀌었는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
