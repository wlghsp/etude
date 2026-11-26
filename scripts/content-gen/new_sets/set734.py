import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 734: 단원 54(텍스트·파일 도구 심화)의 여덟 번째 짝 실습. 앞선 짝(480·648·659·676·691·699·719)이 다루지 않은 도구와 함정을 스크립트·상태로 채점한다.
# 비교한 기존 세트 (리눅스 terminal·퀴즈 전체 제목 + 형제 세트 641~732 의 터미널·퀴즈 제목과 본문):
#  - 480(grep -E·-o·-vc·-nw, sort -k·-h, uniq -c 빈도, join, sha256sum -c), 648(comm·grep -P·증분 tar·번호 백업·mktemp·${p%/*}·pipefail),
#    659(sort -V·헤더 다중 키·uniq -d/-u·패치·zip -x·gzip -t·grep -Fwf·touch -r), 676(tar --exclude-from·ln -r·paste -sd,·cut -c·mv -n), 691(재현 가능한 tar·cp -al·grep -L·join -v·폴더 패치·uniq -f),
#    699(링크 풀어 묶기·--exclude-tag·diff -I·csplit/split 머리글·EUC-KR·zip -FS), 719(sort -M·sort -s·sha256sum --ignore-missing·join -a1·한글 가리기·paste - - -·tar --keep-newer-files·IP 옥텟 정렬),
#    343·347·216·271(find -print0 | xargs -0 은 공백 이름만), 643(split 합치기·printf 표), 658(바이너리 꼬리표 16바이트·head -c·dd), 664(grep -aq 로 번들 머리글 확인), 668(# BEGIN/END 블록·awk 합치기),
#    690(역슬래시로 이어진 줄·RS 문단), 698(키별 마지막 기록·소요 시간 awk), 708·709·700·724(sort -o·주석 걷기·tab→공백·numfmt), 642(INI 구간 한 곳만 sed), 662(ex -s), 728(sed -i 와 링크·awk 구간 세기)
#  1) tsort: 한 줄에 "먼저 나중"으로 적은 의존 관계 파일에서 서비스 시작 순서 만들기. tsort 를 쓴 세트·퀴즈가 하나도 없다. 이름 정렬·파일 순서로는 의존이 깨지게 데이터를 짰고, 짝이 없는 서비스(같은 이름 두 번 적은 줄)도 빠지면 안 된다.
#  2) 정렬하지 않은 목록에서 "새 목록에만 있는 줄"을 새 목록의 원래 순서로: 648 은 comm(정렬 필요), 659 는 -Fwf 로 걸러내기(순서 유지 요구 없음), 691 은 join -v. 여기는 우선순위 순서가 의미 있는 목록, 옛 줄의 일부로 시작하는 새 줄(부분 일치 함정), 빈 옛 목록, 같은 목록 두 경우까지 스크립트로 채점.
#  3) 바이너리 파일 속 문자열(grep -a): 664 는 번들 머리글 존재 확인뿐, 658 은 꼬리표 바이트 자르기·검증. 여기는 NUL 이 섞인 파일에서 "Binary file matches" 를 넘어 이름이 비슷한 항목(BUILDID_PREV=)을 피해 값만 꺼내기. 학습 이미지에는 strings 가 없다.
#  4) tr -cs 로 문장부호·대소문자를 걷어 낱말 빈도 스크립트: 480·341 의 uniq -c 는 IP·필드 단위. 여기는 낱말 단위 정규화, 동률은 알파벳순(sort -rn 만 쓰면 동률이 거꾸로 나오게 데이터를 짬).
#  5) 따옴표 안에 쉼표가 든 CSV 의 합계: 643·699·728 은 머리글·분할·합치기이고 cut·awk -F, 로 되는 데이터뿐. 여기는 awk -F, 가 틀리는 데이터에서 따옴표를 아는 방법(perl 의 Text::ParseWords, 따옴표 걷어내기)을 고르게 한다.
#  6) fmt -w 로 들쭉날쭉한 문단을 폭에 맞춰 다시 채우기: 660·669 에서 fmt 는 곁다리로만 나오고 724:4 는 split -C(크기 조각)다. 여기는 짧은 줄을 이어 붙여야 하므로 fold -s·자르기로는 안 되게 채점(문단 안 낱말 순서·빈 줄 문단 유지·50칸 이내·마지막 줄 외 38칸 이상).
#  7) install 로 폴더 만들기·권한·그룹을 한 번에, 같은 파일은 건드리지 않기(-C): 648 은 번호 백업(cp --backup), 661·678 은 chmod. install 을 쓴 세트가 없고, 수정 시각이 바뀌면 안 되는 이미 배포된 파일이 섞여 있다.
#  8) 이름에 줄바꿈이 든 파일까지 정확히 세기: 347·216·271 의 -print0 은 공백 이름이라 find | wc -l 이 맞게 나온다. 줄바꿈 이름은 wc -l 이 틀린다. (-printf 로 이름 없이 크기만 뽑는 방법도 열어 둠)
#  (퀴즈) tsort 가 짝 없는 이름을 받는 법(홀수 토큰 오류), sort -z, tsort 순환을 풀고 저장하는 순서. DB 퀴즈 중 find -print0 xargs -0(216·347)과는 sort -z 로 겹치지 않는다.
# 학습자는 root (etude-linux, Ubuntu 22.04, GNU coreutils 8.32, grep 3.7, sed 4.8, mawk, perl). 학습자 터미널은 LANG=C.UTF-8 이지만 verify 는 C 로케일이라 과제 3·4 는 두 로케일에서 모두 시험했다.
# 체크는 학습자의 스크립트를 다른 입력으로 돌려 보고(하드코딩 방지) 임시 파일은 /tmp/.g* 에 만들어 trap 으로 지운다. 기준 답은 체크 안에서 perl 로 계산하고 파일로 남기지 않는다.

CLEAN = "rm -rf /srv/lab /tmp/.g[0-9]* /tmp/*.sh /tmp/*.txt; mkdir -p /srv/lab"

SETUP1 = CLEAN + r'''
cat > /srv/lab/deps.txt <<'EOF'
db app
cache app
app web
web lb
queue worker
db worker
worker mailer
logger app
logger worker
metrics lb
auth web
db auth
cron cron
EOF
cksum < /srv/lab/deps.txt > /var/tmp/.deps1.sum'''

SETUP2 = CLEAN + r'''
cat > /srv/lab/hosts.old <<'EOF'
203.0.113.9 batch
192.0.2.30 cache
198.51.100.7 db
192.0.2.200 old-job
192.0.2.15 web-a
EOF
cat > /srv/lab/hosts.new <<'EOF'
203.0.113.9 batch
198.51.100.7 db-replica
192.0.2.30 cache
192.0.2.88 monitor
198.51.100.7 db
192.0.2.15 web-a
192.0.2.250 api
EOF'''

SETUP3 = CLEAN + r'''
t=$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \n')
p=$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \n')
{ head -c 700 /dev/urandom; printf 'BUILDID_PREV=agt-2.6.9-%s\0' "$p"; head -c 300 /dev/urandom; printf 'BUILDID=agt-2.7.4-%s\0' "$t"; head -c 500 /dev/urandom; } > /srv/lab/agent.bin
cksum < /srv/lab/agent.bin > /var/tmp/.agent3.sum'''

SETUP4 = CLEAN + r'''
cat > /srv/lab/notes.txt <<'EOF'
Retry failed. The retry timed out; the Disk is full, so the job failed again.
Check the disk: is the DISK healthy? Retry... retry-after-30s, then the Retry-All job.
A disk-full error is not a timeout error; a TIMEOUT error is a retry case.
EOF'''

SETUP5 = CLEAN + r'''
cat > /srv/lab/orders.csv <<'EOF'
id,customer,amount,memo
1,"Kim, Jiho",1200,"first order"
2,Lee,800,"paid, partial"
3,"Park, Min, Jr.",1500,
4,Choi,300,"call: 02-555"
5,"O'Neil, K",2500,"gift, wrap"
EOF'''

SETUP6 = CLEAN + r'''
cat > /srv/lab/readme.txt <<'EOF'
The agent writes a status
line every ten seconds and
keeps the last hundred lines in memory for the
dashboard; when the buffer is full it drops the oldest lines first and prints a warning once per minute to the console.

Restart it
with the
service
command
after you change the config file,
and never edit
the file
while it runs.

Logs are rotated
daily.
EOF
cksum < /srv/lab/readme.txt > /var/tmp/.big6.sum'''

SETUP7 = CLEAN + r'''
rm -rf /opt/svc; mkdir -p /srv/lab/src/bin /srv/lab/src/conf /opt/svc/conf
printf '#!/bin/sh\necho appctl-v2\n' > /srv/lab/src/bin/appctl
printf 'port=8080\nmode=prod\n' > /srv/lab/src/conf/app.conf
printf 'TOKEN=example-secret\n' > /srv/lab/src/conf/secret.env
chmod 644 /srv/lab/src/bin/appctl /srv/lab/src/conf/app.conf /srv/lab/src/conf/secret.env
cp /srv/lab/src/conf/app.conf /opt/svc/conf/app.conf
chmod 644 /opt/svc/conf/app.conf; chown root:root /opt/svc/conf/app.conf
touch -d '2026-01-01 00:00:00 UTC' /opt/svc/conf/app.conf
cd /srv/lab/src && cksum bin/appctl conf/app.conf conf/secret.env > /var/tmp/.src7.sum; stat -c '%n %a' bin/appctl conf/app.conf conf/secret.env >> /var/tmp/.src7.sum'''

SETUP8 = CLEAN + r'''
U=/srv/lab/uploads
mkdir -p $U/a $U/b/c
n=$(( $(date +%s%N) % 7 + 18 )); m=$(( $(date +%s%N) % 5 + 4 ))
i=1; while [ $i -le $n ]; do head -c $((i * 11 + 5)) /dev/zero > $U/a/scan-$i.dat; i=$((i + 1)); done
j=1; while [ $j -le $m ]; do f=$(printf '%s/b/c/memo-%s\nfinal-%s.txt' $U $j $j); head -c $((j * 37 + 3)) /dev/zero > "$f"; j=$((j + 1)); done
od=$(printf '%s/odd\ndir' $U); mkdir "$od"
head -c 90 /dev/zero > "$od/inside.dat"; head -c 21 /dev/zero > "$od/$(printf 'x\ny.dat')"
: > $U/b/empty.dat
ln -s /srv/lab/uploads/a/scan-1.dat $U/b/link-1.dat'''

b = SetBuilder(734, '텍스트·파일 도구 심화 손연습 8: 의존 관계로 시작 순서 만들기, 정렬 없이 새 줄만 뽑기, 바이너리 속 번호, 낱말 빈도, 따옴표 쉼표 CSV, 문단 다시 채우기, 한 번에 배포, 줄바꿈 이름 세기',
               '앞 단원에서 옵션으로만 본 도구와 함정을 실제 상태로 확인합니다. 의존 관계 목록에서 서비스 시작 순서를 계산하고, 정렬하지 않은 목록에서 새로 늘어난 줄만 순서대로 뽑고, NUL 이 섞인 바이너리에서 빌드 번호를 꺼내고, 문장부호와 대소문자를 걷어 낱말 빈도를 세고, 따옴표 안에 쉼표가 든 CSV 를 합산하고, 들쭉날쭉한 문단을 폭에 맞춰 다시 채우고, 폴더·권한·그룹을 한 번에 정해 배포하고, 이름에 줄바꿈이 든 파일까지 정확히 셉니다.',
               'linux', '리눅스', 54, 90, '🧰',
               [{"title": "tsort(1)", "url": "https://man7.org/linux/man-pages/man1/tsort.1.html"},
                {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"},
                {"title": "install(1)", "url": "https://man7.org/linux/man-pages/man1/install.1.html"},
                {"title": "GNU grep: Usage (binary files)", "url": "https://www.gnu.org/software/grep/manual/html_node/File-and-Directory-Selection.html"}], 734)

# 1
b.nt('의존 관계 목록에서 서비스 시작 순서 만들기',
     '`/srv/lab/deps.txt` 의 각 줄에는 서비스 이름 두 개가 `먼저 나중` 순서로 적혀 있습니다. 앞의 서비스가 떠 있어야 뒤의 서비스를 시작할 수 있다는 뜻입니다. 다른 서비스와 의존 관계가 없는 서비스도 목록에 올라 있습니다.\n\n모든 서비스를 **한 번씩만**, 모든 의존 관계를 지키는 순서로 한 줄에 하나씩 `/srv/lab/start-order.txt` 에 적으세요. `deps.txt` 는 고치지 않습니다.',
     '이름순이나 파일에 나온 순서로는 의존이 깨집니다. 이런 "앞뒤 관계만 주어진 목록을 한 줄로 펴는" 일을 해 주는 작은 명령이 coreutils 에 있습니다. `ls /usr/bin` 을 훑어보거나 도움말을 찾아보세요.',
     'tsort /srv/lab/deps.txt > /srv/lab/start-order.txt\ncat /srv/lab/start-order.txt\n\n# tsort 는 "먼저 나중" 짝을 읽어 위상 정렬(앞뒤 관계를 모두 지키는 한 줄 순서)을 낸다. `cron cron` 처럼 같은 이름 짝은 의존 없이 목록에 이름만 올린다',
     SETUP1,
     [chk('순서 파일이 있다', '[ -s /srv/lab/start-order.txt ]'),
      chk('모든 서비스가 한 번씩만 들어 있다',
          r'''trap "rm -rf /tmp/.g1" EXIT; d=/tmp/.g1; rm -rf $d; mkdir -p $d; tr -s " \n" "\n\n" < /srv/lab/deps.txt | sort -u > $d/all; sort /srv/lab/start-order.txt > $d/mine; cmp -s $d/all $d/mine'''),
      chk('먼저 떠야 하는 서비스가 항상 앞에 있다',
          r'''awk 'NR==FNR{p[$1]=FNR; next} $1!=$2 && !(($1 in p) && ($2 in p) && p[$1]<p[$2]) {bad=1} END{exit bad+0}' /srv/lab/start-order.txt /srv/lab/deps.txt'''),
      chk('의존 관계 파일은 그대로다', r'''[ "$(cksum < /srv/lab/deps.txt)" = "$(cat /var/tmp/.deps1.sum)" ]''')])
# 2
b.nt('정렬하지 않은 우선순위 목록에서 새로 늘어난 줄만 뽑기',
     '`/srv/lab/hosts.old` 와 `/srv/lab/hosts.new` 는 점검할 호스트 목록의 지난주·이번주 판입니다. 위에 있을수록 먼저 점검하므로 **순서가 의미 있고 정렬되어 있지 않습니다.** 이번 주 목록에는 줄이 끼어들거나 빠졌을 뿐, 남은 줄의 상대 순서는 같습니다.\n\n**새 목록에만 있는 줄**을 새 목록에 나온 순서 그대로 표준출력에 내는 스크립트 `/srv/lab/added.sh` 를 만드세요. 두 파일은 인자로 받습니다(`bash /srv/lab/added.sh 옛목록 새목록`). 한 줄이 통째로 같을 때만 같은 줄입니다. 옛 목록이 비어 있을 수도 있습니다.\n\n채점은 다른 목록 몇 쌍으로도 돌려 봅니다.',
     '정렬해서 비교하는 도구는 순서를 바꿉니다. 한 파일의 줄들을 "패턴 목록"으로 쓰는 방법, 두 파일의 차이를 줄 단위 서식으로 출력하는 방법, awk 의 연관 배열 등 여러 길이 있습니다. 부분만 겹치는 줄(`db` 와 `db-replica`)을 같은 줄로 보지 않도록 조심하세요.',
     'cat > /srv/lab/added.sh <<\'EOF\'\ngrep -vxFf "$1" "$2"\nEOF\nbash /srv/lab/added.sh /srv/lab/hosts.old /srv/lab/hosts.new\n\n# -F 는 정규식이 아닌 글자 그대로, -x 는 줄 전체가 같을 때만, -f 는 옛 목록의 줄들을 패턴 목록으로, -v 는 맞지 않는 줄만. -x 가 없으면 `db` 가 `db-replica` 까지 걸러 버린다.\n# 다른 방법: diff --old-line-format= --unchanged-line-format= --new-line-format=%L "$1" "$2"',
     SETUP2,
     [chk('스크립트가 있다', '[ -s /srv/lab/added.sh ]'),
      chk('예시 두 목록에서 새 줄만 새 목록의 순서로 나온다',
          r'''trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; bash /srv/lab/added.sh /srv/lab/hosts.old /srv/lab/hosts.new > $d/o 2>/dev/null </dev/null; printf "%s\n" "198.51.100.7 db-replica" "192.0.2.88 monitor" "192.0.2.250 api" | cmp -s - $d/o'''),
      chk('다른 목록으로 해도 새 줄만 순서대로 나온다',
          r'''trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; t=$(date +%s%N); printf "%s\n" "h1 $t" h2 h3 h22 > $d/old; printf "%s\n" "z9 added-$t" "h1 $t" h2 h2-extra h3 "a0 added2" > $d/new; bash /srv/lab/added.sh $d/old $d/new > $d/o 2>/dev/null </dev/null; printf "%s\n" "z9 added-$t" h2-extra "a0 added2" | cmp -s - $d/o'''),
      chk('같은 목록은 아무것도 내지 않고, 옛 목록이 비면 새 목록 전체를 낸다',
          r'''trap "rm -rf /tmp/.g2" EXIT; d=/tmp/.g2; rm -rf $d; mkdir -p $d; t=$(date +%s%N); printf "%s\n" "m $t" b a > $d/n; : > $d/e; bash /srv/lab/added.sh $d/n $d/n > $d/o1 2>/dev/null </dev/null; bash /srv/lab/added.sh $d/e $d/n > $d/o2 2>/dev/null </dev/null; [ ! -s $d/o1 ] && cmp -s $d/o2 $d/n''')])
# 3
b.nt('바이너리 안에 박힌 빌드 번호 꺼내기',
     '`/srv/lab/agent.bin` 은 컴파일된 에이전트 바이너리입니다. 그 안에 `BUILDID=` 로 시작하는 문자열이 있고, `=` 뒤에 빌드 번호가 이어집니다. 번호는 영문자·숫자·점·하이픈으로만 이뤄져 있고 그 바로 뒤에서 끝납니다. 이름이 비슷한 다른 항목이 함께 들어 있을 수 있습니다.\n\n**번호 부분만** 한 줄로 `/srv/lab/build-id.txt` 에 저장하세요. 바이너리는 고치지 않습니다.',
     '`grep` 으로 그냥 찾으면 줄을 보여 주지 않고 바이너리라고만 알려 줍니다. 이 경우를 다루는 옵션이 있고, 줄 전체가 아니라 맞은 부분만 출력하는 옵션도 있습니다(`grep --help`). 이 이미지에는 `strings` 가 없습니다.',
     "grep -a -o 'BUILDID=[A-Za-z0-9.-]*' /srv/lab/agent.bin | cut -d= -f2 > /srv/lab/build-id.txt\ncat /srv/lab/build-id.txt\n\n# -a(--text)는 바이너리 파일도 텍스트처럼 줄을 보여 주게 하고, -o 는 맞은 부분만 낸다. 값 글자만 허용하는 패턴으로 NUL 앞에서 멈추고, BUILDID_PREV= 는 `BUILDID=` 와 맞지 않아 걸리지 않는다",
     SETUP3,
     [chk('결과 파일이 있다', '[ -s /srv/lab/build-id.txt ]'),
      chk('진짜 빌드 번호가 한 줄로 정확히 들어 있다',
          r'''exp=$(perl -0777 -ne 'print $1 if /BUILDID=([A-Za-z0-9.-]+)\0/' /srv/lab/agent.bin); [ -n "$exp" ] && [ "$(cat /srv/lab/build-id.txt)" = "$exp" ] && [ "$(wc -c < /srv/lab/build-id.txt)" -le $(( ${#exp} + 1 )) ]'''),
      chk('바이너리 파일은 그대로다', r'''[ "$(cksum < /srv/lab/agent.bin)" = "$(cat /var/tmp/.agent3.sum)" ]''')])
# 4
REF4 = r'''ref() { perl -ne 'for (lc($_) =~ /[a-z]+/g) {$c{$_}++} END {@k = sort {$c{$b} <=> $c{$a} or $a cmp $b} keys %c; print "$c{$_} $_\n" for grep {defined} @k[0..2]}' "$1"; }; '''
b.nt('문장부호와 대소문자를 걷어 낱말 빈도 상위 3개 세기',
     '운영 노트에서 자주 나오는 낱말을 보려고 합니다. 파일을 인자로 받아(`bash /srv/lab/topwords.sh 파일`) **가장 많이 나온 낱말 3개**를 한 줄에 `횟수 낱말` 로(공백 하나) 내는 스크립트 `/srv/lab/topwords.sh` 를 만드세요.\n\n- 영문자(a-z, A-Z)가 이어진 덩어리가 낱말입니다. 숫자·하이픈·마침표·쉼표 같은 기호는 낱말을 끊습니다(`retry-after` 는 두 낱말).\n- 대문자와 소문자는 같은 낱말이고, 소문자로 적습니다.\n- 횟수가 많은 순이며, 횟수가 같으면 낱말의 알파벳순입니다.\n\n`/srv/lab/notes.txt` 로 시험해 보세요. 채점은 다른 글로도 돌려 봅니다.',
     '낱말을 한 줄에 하나씩 풀어 놓은 다음에 세면 됩니다. 영문자가 아닌 것을 모두 줄바꿈으로 바꾸고 이어진 것을 하나로 줄여 주는 옵션 조합이 있습니다(`tr --help` 의 보수와 squeeze). 횟수가 같을 때의 순서는 정렬 옵션에 따라 달라지니 결과를 직접 보고 확인하세요.',
     "cat > /srv/lab/topwords.sh <<'EOF'\ntr -cs 'A-Za-z' '\\n' < \"$1\" | tr 'A-Z' 'a-z' | sort | uniq -c | sort -k1,1nr -k2,2 | head -n 3 | awk '{print $1, $2}'\nEOF\nbash /srv/lab/topwords.sh /srv/lab/notes.txt\n\n# tr -cs 'A-Za-z' '\\n' : 영문자가 아닌 것(-c)을 줄바꿈으로 바꾸고 연속은 하나로(-s). 소문자로 통일한 뒤 sort | uniq -c 로 세고, 횟수 내림차순(-k1,1nr)에 같으면 낱말 오름차순(-k2,2)으로 정렬한다. sort -rn 만 쓰면 같은 횟수에서 낱말이 거꾸로 나온다",
     SETUP4,
     [chk('스크립트가 있다', '[ -s /srv/lab/topwords.sh ]'),
      chk('예시 글의 상위 3개가 맞다',
          r'''trap "rm -rf /tmp/.g4" EXIT; d=/tmp/.g4; rm -rf $d; mkdir -p $d; ''' + REF4 + r'''ref /srv/lab/notes.txt > $d/r; [ "$(wc -l < $d/r)" = 3 ]; bash /srv/lab/topwords.sh /srv/lab/notes.txt 2>/dev/null </dev/null | awk '{print $1, $2}' > $d/o; cmp -s $d/o $d/r'''),
      chk('다른 글로 해도 맞다 (대소문자·기호·같은 횟수)',
          r'''trap "rm -rf /tmp/.g4" EXIT; d=/tmp/.g4; rm -rf $d; mkdir -p $d; t=$(date +%s%N | tr 0-9 a-j); ''' + REF4 + r'''printf "%s\n" "Zed zed. ZED! (alpha) alpha-beta; beta, beta? $t $t" "gamma gamma-$t delta delta delta. x9 x9 x9 x9" > $d/in; ref $d/in > $d/r; bash /srv/lab/topwords.sh $d/in 2>/dev/null </dev/null | awk '{print $1, $2}' > $d/o; [ "$(wc -l < $d/r)" = 3 ] && cmp -s $d/o $d/r''')])
# 5
REF5 = r'''ref() { perl -MText::ParseWords -ne 'next if $. == 1; @f = parse_line(",", 0, $_); $s += $f[2]; END {print $s + 0, "\n"}' "$1"; }; '''
b.nt('따옴표 안에 쉼표가 든 CSV 의 금액 합계 구하기',
     '`/srv/lab/orders.csv` 는 첫 줄이 머리글(`id,customer,amount,memo`)이고, 고객명과 메모는 **쉼표가 들어 있으면 큰따옴표로 감싼** CSV 입니다. 셋째 칸 `amount` 는 정수입니다.\n\n파일을 인자로 받아(`bash /srv/lab/total.sh 파일`) 금액의 합계를 숫자 하나로 출력하는 스크립트 `/srv/lab/total.sh` 를 만드세요. 따옴표 안에 이스케이프된 따옴표(`""`)는 나오지 않습니다. 채점은 다른 CSV 로도 돌려 봅니다.',
     '`cut -d,` 나 `awk -F,` 는 따옴표를 모르고 쉼표마다 칸을 나눕니다. 먼저 그렇게 해 보고 합계가 맞는지 확인해 보세요. 따옴표를 알아보는 도구를 쓰거나, 따옴표로 감싼 부분을 미리 걷어낸 뒤 나눌 수도 있습니다.',
     "cat > /srv/lab/total.sh <<'EOF'\nsed 's/\"[^\"]*\"//g' \"$1\" | awk -F, 'NR > 1 {s += $3} END {print s + 0}'\nEOF\nbash /srv/lab/total.sh /srv/lab/orders.csv\n\n# 따옴표로 감싼 칸(안에 쉼표가 있어도)을 먼저 지우면 칸 수가 일정해져 awk -F, 로 셋째 칸을 읽을 수 있다. perl 의 Text::ParseWords::parse_line 처럼 따옴표를 아는 파서를 써도 된다. `awk -F,` 만 쓰면 쉼표 든 고객명 줄에서 셋째 칸이 어긋난다",
     SETUP5,
     [chk('스크립트가 있다', '[ -s /srv/lab/total.sh ]'),
      chk('예시 파일의 합계가 맞다',
          r'''trap "rm -rf /tmp/.g5" EXIT; d=/tmp/.g5; rm -rf $d; mkdir -p $d; ''' + REF5 + r'''ref /srv/lab/orders.csv > $d/r; bash /srv/lab/total.sh /srv/lab/orders.csv 2>/dev/null </dev/null > $d/o; cmp -s $d/o $d/r'''),
      chk('다른 파일로 해도 합계가 맞다',
          r'''trap "rm -rf /tmp/.g5" EXIT; d=/tmp/.g5; rm -rf $d; mkdir -p $d; t=$(date +%s%N); a=$(( t % 900 + 100 )); c=$(( t / 7 % 900 + 100 )); ''' + REF5 + r'''printf '%s\n' 'id,customer,amount,memo' "9,\"Han, A, $t\",$a,\"x, y\"" "8,Solo,$c," "7,\"Q, R\",250,\"memo\"" "6,Plain,41,\"a, b, c\"" > $d/in; ref $d/in > $d/r; bash /srv/lab/total.sh $d/in 2>/dev/null </dev/null > $d/o; [ "$(cat $d/r)" = "$((a + c + 250 + 41))" ] && cmp -s $d/o $d/r''')])
# 6
REF6 = r"""chk6() { f=$1; o=$2; awk 'BEGIN{RS=""}{$1=$1; print}' $f > $d/n1; awk 'BEGIN{RS=""}{$1=$1; print}' $o > $d/n2; [ -s $d/n1 ] && cmp -s $d/n1 $d/n2 || return 1; awk 'length($0) > 50 {bad=1} END{exit bad+0}' $o || return 1; awk 'NF==0 {prev=0; next} {if (prev && prev < 38) bad=1; prev=length($0)} END{exit bad+0}' $o; }; """
b.nt('들쭉날쭉한 문단을 50칸 폭으로 다시 채우기',
     '`/srv/lab/readme.txt` 는 여러 사람이 줄바꿈을 제멋대로 넣어 둔 설명 문서입니다(빈 줄로 문단을 나눔). 이 문서를 **한 줄이 50칸을 넘지 않게** 다시 채워 표준출력에 내는 스크립트 `/srv/lab/rewrap.sh` 를 만드세요. 파일은 인자로 받습니다(`bash /srv/lab/rewrap.sh 파일`).\n\n- 낱말 중간에서 끊지 않고, 낱말 순서와 문단(빈 줄로 나뉜 덩어리)은 그대로여야 합니다.\n- 짧게 끊겨 있던 줄은 앞뒤 줄과 이어 붙여 줄을 알뜰하게 채워야 합니다(문단의 마지막 줄을 뺀 모든 줄이 38칸 이상).\n\n채점은 다른 문서로도 돌려 봅니다.',
     '폭만 맞춰 자르는 도구는 짧은 줄을 이어 붙이지 못합니다. 문단을 다시 채워 주는 전용 명령이 coreutils 에 있습니다. 폭을 정하는 옵션은 `--help` 에서 찾아보세요.',
     "cat > /srv/lab/rewrap.sh <<'EOF'\nfmt -w 50 \"$1\"\nEOF\nbash /srv/lab/rewrap.sh /srv/lab/readme.txt\n\n# fmt 는 문단(빈 줄 기준)별로 낱말을 이어 붙여 지정한 폭 안에서 줄을 다시 채운다(-w 50). fold -s 는 폭만 맞추고 짧은 줄을 이어 붙이지 않아 문단 중간에 짧은 줄이 남는다",
     SETUP6,
     [chk('스크립트가 있다', '[ -s /srv/lab/rewrap.sh ]'),
      chk('예시 문서가 50칸 이내로 다시 채워지고 낱말·문단은 그대로다',
          r"""trap "rm -rf /tmp/.g6" EXIT; d=/tmp/.g6; rm -rf $d; mkdir -p $d; """ + REF6 + r"""bash /srv/lab/rewrap.sh /srv/lab/readme.txt > $d/o 2>/dev/null </dev/null; chk6 /srv/lab/readme.txt $d/o"""),
      chk('다른 문서로 해도 맞다',
          r"""trap "rm -rf /tmp/.g6" EXIT; d=/tmp/.g6; rm -rf $d; mkdir -p $d; t=$(date +%s%N); """ + REF6 + r"""printf '%s\n' "alpha-$t beta gamma" "delta epsilon zeta eta theta" "iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega alpha beta gamma delta epsilon" "z" "" "one two" "three-$t four five six seven eight nine ten eleven twelve thirteen" "fourteen" "" "" "last words-$t here" > $d/in; bash /srv/lab/rewrap.sh $d/in > $d/o 2>/dev/null </dev/null; chk6 $d/in $d/o"""),
      chk('원본 문서는 그대로다', r'''[ "$(cksum < /srv/lab/readme.txt)" = "$(cat /var/tmp/.big6.sum)" ]''')])
# 7
b.nt('폴더·권한·그룹을 한 번에 정해 배포하고 같은 파일은 건드리지 않기',
     '`/srv/lab/src` 의 파일을 `/opt/svc` 로 배포하려고 합니다. 아래 결과가 되도록 하세요(폴더가 없으면 만듭니다).\n\n| 원본 | 배포 위치 | 권한 | 소유 그룹 |\n|---|---|---|---|\n| `bin/appctl` | `/opt/svc/bin/appctl` | 755 | root |\n| `conf/app.conf` | `/opt/svc/conf/app.conf` | 644 | root |\n| `conf/secret.env` | `/opt/svc/conf/secret.env` | 640 | www-data |\n\n`/opt/svc/conf/app.conf` 는 이미 같은 내용으로 배포되어 있습니다. 설정 감시기가 **수정 시각이 바뀌면 서비스를 재시작**하므로 이 파일의 수정 시각은 그대로여야 합니다. 원본(`/srv/lab/src`)은 고치지 않습니다.',
     '복사·폴더 만들기·권한·그룹을 한 명령으로 하는 도구가 있습니다(`install --help`). 이미 같은 파일은 복사를 건너뛰는 옵션도 같은 도구에 있습니다. 직접 `cp` 로 하면 수정 시각이 바뀌는지 확인해 보세요.',
     'install -D -m 755 /srv/lab/src/bin/appctl /opt/svc/bin/appctl\ninstall -C -m 644 /srv/lab/src/conf/app.conf /opt/svc/conf/app.conf\ninstall -m 640 -g www-data /srv/lab/src/conf/secret.env /opt/svc/conf/secret.env\nls -l --time-style=full-iso /opt/svc/bin /opt/svc/conf\n\n# -D 는 대상의 상위 폴더까지 만들고, -m 은 권한, -g 는 그룹을 정한다. -C(--compare)는 내용·권한·소유가 같으면 복사하지 않아 수정 시각이 그대로 남는다. cp 는 같은 내용이어도 새로 써서 수정 시각이 바뀐다',
     SETUP7,
     [chk('appctl 이 배포되었고 권한이 755 다',
          r'''cmp -s /srv/lab/src/bin/appctl /opt/svc/bin/appctl && [ "$(stat -c '%a' /opt/svc/bin/appctl)" = 755 ] && [ "$(stat -c '%U' /opt/svc/bin/appctl)" = root ]'''),
      chk('app.conf 는 같은 내용에 권한 644 이고 수정 시각이 그대로다',
          r'''cmp -s /srv/lab/src/conf/app.conf /opt/svc/conf/app.conf && [ "$(stat -c '%a' /opt/svc/conf/app.conf)" = 644 ] && [ "$(stat -c '%Y' /opt/svc/conf/app.conf)" = 1767225600 ]'''),
      chk('secret.env 가 배포되었고 권한 640, 그룹 www-data 다',
          r'''cmp -s /srv/lab/src/conf/secret.env /opt/svc/conf/secret.env && [ "$(stat -c '%a %G' /opt/svc/conf/secret.env)" = '640 www-data' ]'''),
      chk('원본 파일과 권한은 그대로다',
          r'''cd /srv/lab/src && { cksum bin/appctl conf/app.conf conf/secret.env; stat -c '%n %a' bin/appctl conf/app.conf conf/secret.env; } | cmp -s - /var/tmp/.src7.sum''')])
# 8
b.nt('이름에 줄바꿈이 든 파일까지 정확히 세기',
     '`/srv/lab/uploads` 아래(하위 폴더 전체)에는 사용자가 올린 파일이 있는데, 일부는 **이름 한가운데에 줄바꿈 문자**가 들어 있습니다. 파일이 든 폴더 중에도 그런 이름이 있고, 바로가기(심볼릭 링크)와 크기가 0 인 파일도 섞여 있습니다.\n\n**일반 파일**(폴더와 링크 제외)의 **개수와 크기 합계(바이트)** 를 공백 하나로 구분해 한 줄로 `/srv/lab/count.txt` 에 적으세요. 예: `31 4096`',
     '`find ... | wc -l` 이 맞는 개수를 줄까요? 목록을 "줄 수"로 세는 방법은 이름 안에 줄바꿈이 있으면 틀립니다. 이름을 아예 출력하지 않거나, 줄바꿈이 아닌 구분자로 내보내 세는 방법을 찾아보세요.',
     "n=$(find /srv/lab/uploads -type f -printf x | wc -c)\ns=$(find /srv/lab/uploads -type f -printf '%s\\n' | awk '{t += $1} END {print t + 0}')\necho \"$n $s\" > /srv/lab/count.txt\ncat /srv/lab/count.txt\n\n# find -printf 로 파일마다 글자 한 개(x)나 크기만 내면 이름 속 줄바꿈이 끼어들 자리가 없다. -print0 로 NUL 구분 목록을 만들어 tr -cd '\\0' | wc -c 로 세도 된다. -type f 는 링크와 폴더를 뺀다",
     SETUP8,
     [chk('결과 파일이 있다', '[ -s /srv/lab/count.txt ]'),
      chk('개수와 크기 합계가 정확하다',
          r'''exp=$(perl -MFile::Find -e 'my ($n, $s) = (0, 0); find(sub { my @st = lstat($_); if (-f _) { $n++; $s += $st[7] } }, "/srv/lab/uploads"); print "$n $s"'); [ -n "$exp" ] && [ "$(cat /srv/lab/count.txt)" = "$exp" ] && [ "$(wc -l < /srv/lab/count.txt)" -le 1 ]''')])
# 9
b.choice('다른 서비스와 관계없는 서비스를 tsort 목록에 넣으려면', '`tsort` 에 `db app` 와 `app web` 두 줄을 넣어 시작 순서를 구하고 있습니다. 다른 서비스와 아무 의존 관계가 없는 `cron` 도 결과 목록에 **이름이 나오게** 하고 싶습니다. 입력에 `cron` 을 어떻게 적어야 할까요?',
         '`tsort` 는 입력의 이름을 어떤 단위로 읽는지 떠올려 보세요.',
         ['`cron cron` 처럼 같은 이름을 두 번 쓴다', '`cron` 만 적은 줄을 따로 하나 더 넣는다', '`cron -` 처럼 뒤에 빈칸 기호를 붙여 적는다', '`cron 0` 처럼 순서 번호 0 을 뒤에 붙인다'], 0,
         '`tsort` 는 입력의 이름을 둘씩 짝지어 읽습니다. `cron cron` 은 자기 자신과의 짝이라 순서 제약은 만들지 않고 이름만 목록에 올립니다. `cron` 한 줄만 넣으면 토큰 수가 홀수가 되어 `input contains an odd number of tokens` 오류로 끝납니다. `cron -` 이나 `cron 0` 은 `-` 와 `0` 이라는 이름의 서비스가 하나 더 있는 것으로 읽혀 결과에 `-`, `0` 이 섞입니다.')
# 10
b.fill('NUL 로 끝나는 목록을 정렬하기', '이름에 줄바꿈이 든 파일까지 이름순으로 정렬해서 해시를 구하려고 합니다. `find` 는 NUL 로 끝나는 목록을 내보내므로 `sort` 도 NUL 을 구분자로 읽도록 해야 합니다. 빈칸에 알맞은 옵션을 채우세요.',
       '`sort --help` 에서 NUL 과 관련된 옵션을 찾아보세요.',
       'find /srv/up -type f -print0 | sort {0} | xargs -0 sha256sum', ['-z', '-0', '-Z', '-s', '-u'], [0],
       '`sort -z`(`--zero-terminated`)는 줄바꿈 대신 NUL 을 레코드 구분자로 읽고 씁니다. 이 옵션이 없으면 `sort` 는 NUL 로 끝나는 목록 전체를 한 줄로 보고 그대로 내보내 정렬이 되지 않습니다. `xargs -0` 의 `-0` 과 달리 `sort` 에서는 `-0` 이 없는 옵션이고, `-s` 는 안정 정렬, `-u` 는 중복 제거입니다.')
# 11
b.order('순환 의존이 걸린 시작 순서를 풀고 저장하는 순서', '`tsort deps.txt` 가 `input contains a loop` 오류를 냈습니다. 고리에 낀 이름을 확인하고, 의존 한 줄을 끊고, 순서를 `order.txt` 로 저장하려 합니다. **오류가 알려 주는 고리 이름을 보기 전에는 아무것도 바꾸지 않고**, 입력 파일을 고치는 것은 **되돌릴 사본을 만든 직후에** 합니다. 순서 파일은 고친 입력으로 다시 돌려 오류가 없음을 확인한 **뒤에** 만듭니다.', '되돌릴 수 있으려면, 그리고 잘못된 결과를 남기지 않으려면 무엇을 먼저 해 두어야 할까요?',
        ['tsort deps.txt > order.txt 로 순서를 저장한다', 'cp deps.txt deps.txt.bak 로 입력 사본을 만든다', 'tsort deps.txt 를 다시 돌려 오류 없이 끝나는지 본다', 'tsort deps.txt 를 돌려 고리에 낀 이름을 확인한다', 'sed -i 로 고리 안의 의존 한 줄을 deps.txt 에서 지운다'], [3, 1, 4, 2, 0],
        '먼저 `tsort` 를 돌려 오류 메시지가 알려 주는 고리 이름을 읽기만 합니다. 그다음 `cp` 로 입력의 사본을 만들어 두고, 바로 이어서 `sed -i` 로 고리 안의 의존 한 줄을 지웁니다. 고친 입력으로 `tsort` 를 다시 돌려 오류가 사라졌는지 확인한 뒤에야 같은 명령에 `> order.txt` 를 붙여 결과를 저장합니다. 고리가 남은 채 저장하면 오류로 끝난 명령의 결과가 마치 올바른 순서인 것처럼 파일에 남아, 의존이 깨진 순서를 그대로 믿게 됩니다.')

if __name__ == '__main__':
    preview(b)
