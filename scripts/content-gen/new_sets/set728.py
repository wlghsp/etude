import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 728: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 7. 앞의 642·652·668·680·690·709 와 겹치지 않는 각도로 sed·awk 의 함정, cron 환경, 스레드, 프로세스 그룹을 손으로 해 본다.
# 비교한 기존 세트(리눅스 터미널·퀴즈 전체 + 형제 파일 641~727):
#  642(좀비·renice -p·ulimit -n·setgid/sticky·cron.d 줄·xargs -0·sed ini 구간·awk IP 합계), 652(ps --sort·/proc environ·vmstat·awk 평균·sed 여러 곳·setuid·umask·tee),
#  668(awk 조인·보고서·sed 블록·tac 대신 sed·날짜 모양·cron 다음 실행·nice utime), 680(diskstats·loadavg·MemAvailable·stat CPU%·ulimit -t·nohup·sed -i.bak·awk 비율),
#  690(oom_score_adj·taskset·ionice·cron.daily 이름·sed 멱등·줄 잇기·awk 백분위·문단 모드·칸 가리기·키별 파일), 709(PSI·fd 누수·월말 판정·빠진 실행·sed 첫 한 곳·주석 걷기·교차표·연속 실패),
#  679(마지막 줄 개행 없는 while read), 649/650/723(xargs -P·병렬·timeout), 699(CSV 나누기), 643(CSV 헤더 빼고 읽기), 649/669(CRLF), 277/370/644 류(심볼릭·하드 링크 만들기·읽기), 123/165/270(cron 퀴즈).
# 새로운 점:
#  1 sed -i 를 심볼릭 링크 경로에 쓰면 링크가 일반 파일로 바뀌는 함정 — 링크는 만들고 읽어 본 적만 있고, 링크 너머 파일을 편집하는 일은 없었다
#  2 sed -z 류로 여러 줄에 걸친 패턴(바로 아래 줄이 특정 값인 줄만) 바꾸기 — 지금까지 sed 는 모두 한 줄씩이었다
#  3 틀 파일의 #include 줄을 조각 파일 내용으로 바꾸는 스크립트(r 명령·e 플래그·awk getline) — 조각에 든 & \ $ 때문에 s/// 로 붙여 넣으면 깨진다. 경로·순서·들여쓰기를 바꿔 다시 채점
#  4 awk 로 "W 초 안에 N 번 이상 실패한 IP" — 슬라이딩 윈도(709 의 연속 실패, 698 의 짝짓기, 642 의 합계와 다름). 경계(정확히 W 초)·OK 줄·처음부터가 아닌 윈도를 모두 채점
#  5 월별 CSV 여러 개를 머리글 한 번 + 파일 이름 열로 합치기 — FNR/FILENAME, 머리글만 있는 파일(699 는 나누기, 643 은 헤더 빼고 읽기, 679 의 마지막 줄 개행 함정은 일부러 뺐다)
#  6 cron 과 같은 환경(빈 환경·짧은 PATH·홈에서 시작)을 흉내 내는 실행기로 재현해 PATH 와 상대 경로를 고치기 — 퀴즈로만 본 cron 의 PATH·시작 폴더 차이를 직접 겪는다(shebang·bashism 원인은 692:2 와 겹쳐 뺐다)(696 류의 cron.d 줄 쓰기와 다름)
#  7 스레드 수가 가장 많은 프로세스 찾기(CPU·메모리 미끼) — 프로세스 수·fd(709)·메모리(688)가 아니라 스레드 축
#  8 이미 자식을 낳은 서비스를 프로세스 그룹째 renice(이웃 프로세스는 그대로) — 642 는 한 PID 의 renice -p, 690 은 OOM·코어·ionice
# 퀴즈: 하드 링크에 sed -i 를 쓰면(선택), sed -n '$=' (빈칸), 슬라이딩 윈도 계산 순서(순서). 학습자는 root (etude-linux, Ubuntu 22.04, mawk, GNU sed 4.8, perl 있음).
# 체크의 프로세스 확인은 PID 파일 또는 ps 의 [x]bc 괄호 꼴로 한다. 체크가 쓰는 임시 파일(/tmp/.xx)은 매번 지운다. 이 세트는 LANG 에 의존하지 않는다.

CLEAN = ("for f in /var/lib/.lab/*.pid /srv/lab/*.pid; do kill -9 $(cat $f) 2>/dev/null; done; "
         "pkill -9 -f '^perl /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /var/lib/.lab /tmp/*.txt /tmp/.[a-z]* ; mkdir -p /srv/lab /var/lib/.lab")

LINK = CLEAN + r"""
mkdir -p /srv/lab/releases/v6 /srv/lab/releases/v7 /srv/lab/etc
T=$(date +%s%N | tail -c 8)
for v in v6 v7; do
  printf '# web app config (%s)\nlisten=0.0.0.0:8080\n# workers=2 is the old default\nworkers=2\nlog_level=info\ntoken=%s\n' $v $T > /srv/lab/releases/$v/app.conf
done
sed -i 's/^workers=2$/workers=1/' /srv/lab/releases/v6/app.conf
chmod 640 /srv/lab/releases/v7/app.conf
cp -p /srv/lab/releases/v7/app.conf /var/lib/.lab/v7.orig
cp -p /srv/lab/releases/v6/app.conf /var/lib/.lab/v6.orig
ln -s /srv/lab/releases/v7/app.conf /srv/lab/etc/app.conf"""

POOL = CLEAN + r"""
n=$(date +%s)
w1=$((n % 7 + 1)); w2=$((n % 5 + 2)); w3=$((n % 9 + 1)); w4=$((n % 6 + 3)); w5=$((n % 4 + 1))
cat > /srv/lab/pool.conf <<EOF
# backend pool
[web1]
addr=192.0.2.11:8080
weight=$w1
check=on

[web2]
addr=192.0.2.12:8080
weight=$w2
check=off

[web3]
addr=192.0.2.13:8080
weight=$w3
check=off
note=check=off is temporary

[web4]
weight=$w4
addr=192.0.2.14:8080
check=off

[web5]
addr=192.0.2.15:8080
weight=$w5
check=off
EOF
cp -p /srv/lab/pool.conf /var/lib/.lab/pool.orig"""

INCLUDE = CLEAN + r"""
mkdir -p /srv/lab/frag
cat > /srv/lab/site.conf.in <<'EOF'
# generated config
server {
  listen 8080;
  #include /srv/lab/frag/upstream.part
  location / { proxy_pass http://app; }
  # use #include lines to add parts
  #include /srv/lab/frag/headers.part
}
EOF
cat > /srv/lab/frag/upstream.part <<'EOF'
upstream app {
  server 192.0.2.21:9000;  # primary & backup \ fallback
}
EOF
cat > /srv/lab/frag/headers.part <<'EOF'
add_header X-Zone "a&b" always;
set $re "^/v[0-9]+/(.*)$";
EOF
cp -p /srv/lab/site.conf.in /var/lib/.lab/in.orig
cp -p /srv/lab/frag/upstream.part /var/lib/.lab/up.orig
cp -p /srv/lab/frag/headers.part /var/lib/.lab/hd.orig"""

BURST = CLEAN + r"""
cat > /srv/lab/auth.log <<'EOF'
1767225600 FAIL root 192.0.2.10
1767225604 OK deploy 192.0.2.77
1767225610 FAIL admin 192.0.2.10
1767225615 OK admin 192.0.2.10
1767225620 FAIL test 192.0.2.10
1767225700 FAIL root 192.0.2.88
1767225805 FAIL root 192.0.2.88
1767225950 FAIL root 192.0.2.88
EOF"""

MERGE = CLEAN + r"""
mkdir -p /srv/lab/monthly
cd /srv/lab/monthly
printf 'id,item,qty\n101,widget,4\n102,gadget,2\n' > 2026-08.csv
printf 'id,item,qty\n201,widget,7\n202,bracket,1\n' > 2026-09.csv
printf 'id,item,qty\n' > 2026-10.csv
printf 'id,item,qty\n301,gadget,5\n' > 2026-11.csv"""

CRONENV = CLEAN + r"""
mkdir -p /srv/lab/data /srv/lab/cronhome
cat > /usr/local/bin/etltool <<'EOF'
#!/bin/sh
# 입력 파일의 줄 수와 합계를 한 줄로 낸다
awk '{ s += $1; n++ } END { printf "rows=%d sum=%d\n", n, s }' "$1"
EOF
chmod +x /usr/local/bin/etltool
cat > /srv/lab/cronsim.sh <<'EOF'
#!/bin/bash
# cron 이 명령을 실행하는 환경을 흉내 낸다: 빈 환경 + PATH=/usr/bin:/bin, 홈 폴더에서 시작, /bin/sh -c 로 실행
cd /srv/lab/cronhome || exit 1
exec env -i HOME=/srv/lab/cronhome LOGNAME=root SHELL=/bin/sh PATH=/usr/bin:/bin /bin/sh -c "$1"
EOF
chmod +x /srv/lab/cronsim.sh
cat > /srv/lab/nightly.sh <<'EOF'
#!/bin/sh
# 매일 밤 입력 파일을 집계한다 (/srv/lab 에서 실행하는 것으로 가정)
etltool data/in.txt > out.txt
EOF
chmod +x /srv/lab/nightly.sh
printf '10\n20\n5\n' > /srv/lab/data/in.txt
cp -p /srv/lab/data/in.txt /var/lib/.lab/in.orig
md5sum /usr/local/bin/etltool /srv/lab/cronsim.sh > /var/lib/.lab/sums"""

THREADS = CLEAN + r"""
mkdir -p /srv/lab/svc
cat > /srv/lab/svc/agent.pl <<'EOF'
use threads;
my $id = shift;
open(C, "<", "/var/lib/.lab/$id.cfg") or die;
my ($n, $mb, $spin) = split ' ', <C>;
close C;
threads->create(sub { sleep 600 })->detach for 1 .. $n;
my $buf = 'x' x ($mb * 1048576);
if ($spin) { use Time::HiRes qw(time usleep); while (1) { my $e = time + 0.2; 1 while time < $e; usleep(250000) } } else { sleep 600 }
EOF
n=$(date +%s)
k=$((n % 4)); ln=$((14 + n % 8)); i=0
for id in a b c d; do
  th=$((3 + (n + i) % 5)); mem=2; spin=0
  [ $i -eq $k ] && th=$ln
  [ $i -eq $(( (k + 1) % 4 )) ] && mem=90
  [ $i -eq $(( (k + 2) % 4 )) ] && spin=1
  printf '%s %s %s\n' $th $mem $spin > /var/lib/.lab/$id.cfg
  setsid perl /srv/lab/svc/agent.pl $id </dev/null >/dev/null 2>&1 &
  echo $! > /var/lib/.lab/$id.pid
  i=$((i + 1))
done
for t in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  ok=1
  for id in a b c d; do
    p=$(cat /var/lib/.lab/$id.pid)
    want=$(( $(cut -d' ' -f1 /var/lib/.lab/$id.cfg) + 1 ))
    [ "$(awk '/^Threads:/ {print $2}' /proc/$p/status 2>/dev/null)" = "$want" ] || ok=0
  done
  [ $ok = 1 ] && break
  sleep 1
done
rm -f /var/lib/.lab/*.cfg"""

GROUP = CLEAN + r"""
mkdir -p /srv/lab/svc2
cat > /srv/lab/svc2/api.pl <<'EOF'
# 일꾼 셋을 낳고, 그중 하나는 도우미를 하나 더 낳는다
for my $i (1 .. 3) {
  my $pid = fork();
  if ($pid == 0) {
    if ($i == 1) { my $h = fork(); if ($h == 0) { select(undef, undef, undef, 600); exit } }
    select(undef, undef, undef, 600); exit;
  }
}
select(undef, undef, undef, 600);
EOF
cat > /srv/lab/svc2/other.pl <<'EOF'
select(undef, undef, undef, 600);
EOF
setsid perl /srv/lab/svc2/api.pl </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/api.pid
cp /srv/lab/api.pid /var/lib/.lab/api.pid
setsid perl /srv/lab/svc2/other.pl </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/other.pid
cp /srv/lab/other.pid /var/lib/.lab/other.pid
for t in 1 2 3 4 5 6 7 8 9 10; do
  [ "$(ps -eo pgid= | awk -v g=$(cat /srv/lab/api.pid) '$1 == g' | wc -l)" -ge 5 ] && break
  sleep 1
done"""

# 버스트 채점용 공통 함수 (체크마다 앞에 붙인다)
BURSTLIB = r'''gen() {
  awk -v n=$1 -v w=$2 -v seed=$3 -v pre=$4 'BEGIN {
    srand(seed); t0 = 1767225600 + int(rand() * 1000)
    for (i = 0; i < 40; i++) { t0 += int(rand() * 7); printf "%d %s u%d %s.%d\n", t0, (rand() < 0.7) ? "FAIL" : "OK", int(rand() * 3), pre, 1 + int(rand() * 4) }
    b = 1767225600 + 200
    for (k = 0; k < n; k++) printf "%d FAIL root %s.50\n", b + int(k * w / (n - 1)), pre
    for (k = 0; k < n; k++) printf "%d FAIL root %s.51\n", b + ((k == n - 1) ? w + 1 : int(k * w / (n - 1))), pre
    for (k = 0; k < n - 1; k++) printf "%d FAIL root %s.52\n", b + int(k * w / (n - 1)), pre
    for (k = 0; k < 5; k++) printf "%d OK root %s.52\n", b + k, pre
    printf "%d FAIL root %s.53\n", b - 500, pre
    for (k = 0; k < n; k++) printf "%d FAIL root %s.53\n", b + 3 * w + 5 + k, pre
    printf "%d FAIL root %s.54\n", b + 700, pre
    for (k = 0; k < n; k++) printf "%d FAIL root %s.54\n", b + 700 + int(w / 2) + 1 + int(k * w / (n - 1)), pre
  }' | sort -n -s -k1,1
}
ref() {
  awk -v n=$2 -v w=$3 '$2 == "FAIL" { c[$4]++; t[$4, c[$4]] = $1 }
    END { for (ip in c) for (i = 1; i <= c[ip]; i++) { k = 0; for (j = i; j <= c[ip] && t[ip, j] - t[ip, i] <= w; j++) k++; if (k >= n) { print ip; break } } }' $1 | sort
}
run() { timeout 8 bash /srv/lab/burst.sh $1 $2 $3 </dev/null 2>/dev/null | sort; }
try() {
  gen $1 $2 $3 $4 > /tmp/.b1; ref /tmp/.b1 $1 $2 > /tmp/.b2; run /tmp/.b1 $1 $2 > /tmp/.b3
  [ -s /tmp/.b2 ] && cmp -s /tmp/.b2 /tmp/.b3
}
'''

b = SetBuilder(728, '운영 도구 손연습 7: 링크 걸린 설정 편집, 여러 줄 치환, 조각 끼워 넣기, 시간 창 안의 실패 세기, CSV 합치기, cron 환경 재현, 스레드 수, 프로세스 그룹 우선순위',
               '앞 단원들에서 읽고 풀어 본 sed·awk·cron·프로세스 도구를 다른 각도에서 손으로 써 봅니다. 심볼릭 링크로 가리킨 설정 파일을 링크를 깨뜨리지 않고 고치고, 한 줄씩 보는 sed 로는 안 되는 여러 줄 패턴을 바꾸고, 틀 파일에 조각 파일을 끼워 넣는 스크립트를 만들고, awk 로 "일정 시간 안에 여러 번 실패한" IP 를 가려내고, 월별 CSV 를 머리글 한 번만 남기고 합치고, cron 과 같은 환경에서 실패하는 스크립트를 재현해 고치고, 스레드가 폭주하는 프로세스를 찾고, 이미 자식을 낳은 서비스의 우선순위를 통째로 낮춥니다.',
               'linux', '리눅스', 53, 90, '🔧',
               [{"title": "GNU sed: Reporting Bugs (-i 와 심볼릭 링크 등)", "url": "https://www.gnu.org/software/sed/manual/html_node/Reporting-Bugs.html"},
                {"title": "GNU sed Manual", "url": "https://www.gnu.org/software/sed/manual/sed.html"},
                {"title": "GNU awk: Auto-set variables (FNR, FILENAME)", "url": "https://www.gnu.org/software/gawk/manual/html_node/Auto_002dset.html"},
                {"title": "renice(1)", "url": "https://man7.org/linux/man-pages/man1/renice.1.html"},
                {"title": "proc(5) - /proc/PID/status", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"}], 728)

# 1
b.nt('링크로 가리킨 설정 파일을 링크는 그대로 두고 고치기',
     '서비스는 `/srv/lab/etc/app.conf` 를 읽는데, 이것은 **배포 폴더의 실제 파일을 가리키는 심볼릭 링크**입니다. 이 경로로 설정의 `workers` 값을 **8** 로 바꾸세요. 주석과 다른 줄은 그대로 두고, `/srv/lab/etc/app.conf` 는 **여전히 같은 파일을 가리키는 링크**여야 하며, 가리키는 쪽의 권한도 그대로여야 합니다. 이전 릴리스 폴더(`/srv/lab/releases/v6`)의 파일은 건드리지 마세요.',
     '링크 경로를 그대로 쓰되, 파일을 직접 고치는 `sed` 옵션이 링크를 만나면 어떻게 동작하는지 먼저 `ls -l` 로 결과를 확인해 보세요. 링크를 따라가라고 알려 주는 옵션이 `--help` 에 있습니다.',
     "sed -i --follow-symlinks 's/^workers=.*/workers=8/' /srv/lab/etc/app.conf\nls -l /srv/lab/etc/app.conf\ngrep workers /srv/lab/releases/v7/app.conf\n\n# sed -i 는 임시 파일에 결과를 쓴 뒤 이름을 바꿔 원본 자리에 놓는다. 경로가 링크면 링크 자체가 새 일반 파일로 바뀌어 버린다 — --follow-symlinks 는 링크가 가리키는 실제 파일을 대상으로 한다\n# 실제 파일 경로(/srv/lab/releases/v7/app.conf)를 직접 써도 같은 결과다. 코드 줄 앞 ^ 로 시작하게 해서 '# workers=2 is the old default' 주석은 건드리지 않는다",
     LINK, [chk('설정 경로가 여전히 링크이고 원래 파일을 가리킨다', r'''[ -L /srv/lab/etc/app.conf ] && [ "$(readlink /srv/lab/etc/app.conf)" = /srv/lab/releases/v7/app.conf ]'''),
            chk('실제 설정 파일에서 workers 줄만 바뀌었다', r'''sed 's/^workers=2$/workers=8/' /var/lib/.lab/v7.orig | cmp -s - /srv/lab/releases/v7/app.conf'''),
            chk('이전 릴리스 파일과 권한은 그대로다', r'''cmp -s /var/lib/.lab/v6.orig /srv/lab/releases/v6/app.conf && [ "$(stat -c %a /srv/lab/releases/v7/app.conf)" = 640 ]''')])
# 2
b.nt('바로 아래 줄이 check=off 인 weight 만 0 으로',
     '`/srv/lab/pool.conf` 는 백엔드마다 구간이 있는 설정입니다. 점검(`check`)을 끈 서버로 요청이 가지 않게 하려고 합니다. **`check=off` 줄 바로 위의 줄이 `weight=숫자` 인 경우에만** 그 weight 를 `0` 으로 **파일 안에서 직접** 바꾸세요. 그 밖의 줄(다른 구간의 weight, `check=off` 가 들어 있어도 바로 위가 weight 가 아닌 경우, 주석·빈 줄)은 한 글자도 바뀌면 안 됩니다.',
     '`sed` 는 보통 한 줄씩 읽어서 바로 아래 줄을 볼 수 없습니다. 파일 전체(또는 여러 줄)를 한 덩어리로 읽게 하는 옵션이나 방법을 `--help` 에서 찾아보세요. 여러 줄에 걸친 패턴에서 줄 경계는 `\\n` 으로 씁니다.',
     "sed -i -z 's/\\nweight=[0-9]*\\(\\ncheck=off\\n\\)/\\nweight=0\\1/g' /srv/lab/pool.conf\ncat /srv/lab/pool.conf\n\n# -z 는 줄 구분을 NUL 로 바꿔 파일 전체를 한 레코드로 읽게 한다(파일에 NUL 이 없으니 통째로). 그러면 \\n 을 패턴 안에 쓸 수 있다\n# 줄 처음을 \\n 으로 대신 잡은 이유: -z 에서는 ^ 가 파일 맨 앞만 뜻하기 때문. perl -0pe 's/^weight=\\d+\\n(?=check=off\\n)/weight=0\\n/mg' 도 같은 결과다",
     POOL, [chk('check=off 바로 위의 weight 줄이 모두 0 이다', r'''awk 'p ~ /^weight=/ && $0 == "check=off" && p != "weight=0" {bad=1} {p=$0} END {exit bad}' /srv/lab/pool.conf && [ "$(grep -c '^check=off$' /srv/lab/pool.conf)" = "$(grep -c '^check=off$' /var/lib/.lab/pool.orig)" ]'''),
            chk('그 밖의 줄은 한 글자도 바뀌지 않았다', r'''perl -0pe 's/^weight=\d+\n(?=check=off\n)/weight=0\n/mg' /var/lib/.lab/pool.orig | cmp -s - /srv/lab/pool.conf''')])
# 3
b.nt('틀 파일의 #include 줄을 조각 파일로 바꾸는 스크립트',
     '`/srv/lab/site.conf.in` 은 설정의 틀이고, 중간에 `#include 파일경로` 모양의 줄이 있습니다. `bash /srv/lab/build.sh` 를 실행하면 틀을 읽어 **`/srv/lab/site.conf`** 를 만들도록 스크립트 `/srv/lab/build.sh` 를 작성하세요.\n\n- 줄 전체가 (앞에 공백이 있을 수 있는) `#include 경로` 인 줄은 **그 줄을 지우고 그 경로의 파일 내용으로 대신**합니다.\n- 그 밖의 줄(문장 중간에 `#include` 가 들어 있는 주석 포함)은 그대로 둡니다.\n- 조각 파일 안에는 `&`, `\\`, `$` 같은 글자가 들어 있을 수 있습니다.\n\n채점은 틀과 조각 파일의 내용·경로·순서를 바꿔서 스크립트를 다시 실행해 봅니다. 틀과 조각 파일 자체는 고치지 마세요.',
     '조각 파일 내용을 `s///` 의 바꿀 문자열에 넣으면 `&` 나 `\\` 가 특별한 뜻으로 읽힙니다. 파일의 내용을 가공하지 않고 "그대로" 가져와 출력하는 방법이 `sed`·`awk` 에 각각 있는지 `--help` 나 설명서에서 찾아보세요.',
     "cat > /srv/lab/build.sh <<'EOF'\nsed -E 's/^[[:space:]]*#include[[:space:]]+([^[:space:]]+)[[:space:]]*$/cat \\1/e' /srv/lab/site.conf.in > /srv/lab/site.conf\nEOF\nbash /srv/lab/build.sh\ncat /srv/lab/site.conf\n\n# s///e 는 치환 결과를 명령으로 실행해 그 출력으로 줄을 바꾼다. 경로가 줄에 적혀 있으니 cat 경로 가 된다. 조각 내용은 치환 문자열이 아니라 cat 의 출력이라 & \\ $ 가 그대로 들어간다\n# awk 로는 줄이 #include 모양일 때 while ((getline l < 경로) > 0) print l; close(경로) 로도 된다. sed 의 r 명령은 고정된 경로 하나를 줄 뒤에 붙이는 방식이라 경로가 달라지는 틀에는 맞지 않는다",
     INCLUDE, [chk('틀과 조각 파일은 그대로다', r'''cmp -s /var/lib/.lab/in.orig /srv/lab/site.conf.in && cmp -s /var/lib/.lab/up.orig /srv/lab/frag/upstream.part && cmp -s /var/lib/.lab/hd.orig /srv/lab/frag/headers.part'''),
              chk('스크립트가 만든 site.conf 가 틀과 조각에 맞다', r'''cd /; rm -f /srv/lab/site.conf
timeout 8 bash /srv/lab/build.sh </dev/null >/dev/null 2>&1
perl -ne 'if (/^\s*#include (\S+)\s*$/) { open(F, "<", $1) or die; print <F>; close F } else { print }' /srv/lab/site.conf.in > /tmp/.sexp
cmp -s /tmp/.sexp /srv/lab/site.conf; r=$?; rm -f /tmp/.sexp; exit $r'''),
              chk('틀·조각의 내용과 경로·순서가 바뀌어도 따라간다', r'''cd /
cp -p /srv/lab/site.conf.in /tmp/.sbak
T=$(date +%s%N)
mkdir -p /tmp/.sfr
printf 'upstream a%s { server 192.0.2.9:80; } # x & y \\ z\n' "$T" > /tmp/.sfr/x1.part
printf 'set $m "^/%s/(.*)$"; add_header Y "q&r";\nsecond line / & \\1\n' "$T" > /tmp/.sfr/x2.part
printf '%s\n' '# top' '  #include /tmp/.sfr/x2.part' 'server_name example.com;' '# use #include lines to add parts' '#include /tmp/.sfr/x1.part' 'listen 9000;' > /srv/lab/site.conf.in
rm -f /srv/lab/site.conf
timeout 8 bash /srv/lab/build.sh </dev/null >/dev/null 2>&1
perl -ne 'if (/^\s*#include (\S+)\s*$/) { open(F, "<", $1) or die; print <F>; close F } else { print }' /srv/lab/site.conf.in > /tmp/.sexp
cmp -s /tmp/.sexp /srv/lab/site.conf; r=$?
cp -p /tmp/.sbak /srv/lab/site.conf.in; rm -rf /tmp/.sfr /tmp/.sexp
timeout 8 bash /srv/lab/build.sh </dev/null >/dev/null 2>&1; rm -f /tmp/.sbak
exit $r''')])
# 4
b.nt('W 초 안에 N 번 이상 실패한 IP 찾기',
     '`/srv/lab/auth.log` 는 시각 순으로 쌓인 로그이고 한 줄이 `유닉스시각(초) 결과 계정 IP` 입니다. 결과는 `FAIL` 또는 `OK` 입니다. 스크립트 `/srv/lab/burst.sh` 를 만드세요. `bash /srv/lab/burst.sh 로그파일 N W` 는 **`FAIL` 이 어느 시점에서든 W 초 이내(처음과 마지막 시각의 차이가 W 이하)에 N 번 이상** 있었던 IP 를 **한 줄에 하나, 중복 없이** 출력합니다(순서는 상관없음). `OK` 줄은 세지 않고 IP 마다 따로 셉니다. 채점은 다른 로그와 다른 N·W 로 실행해 봅니다.',
     '전체 개수만 세면 시간이 퍼져 있는 실패도 걸립니다. IP 마다 "최근" 실패를 어떻게 유지할지 생각해 보세요.',
     "cat > /srv/lab/burst.sh <<'EOF'\nawk -v n=\"$2\" -v w=\"$3\" '\n$2 == \"FAIL\" {\n  ip = $4; e[ip]++; q[ip, e[ip]] = $1\n  if (!(ip in h)) h[ip] = 1\n  while (q[ip, h[ip]] < $1 - w) h[ip]++\n  if (e[ip] - h[ip] + 1 >= n) hit[ip] = 1\n}\nEND { for (ip in hit) print ip }\n' \"$1\"\nEOF\nbash /srv/lab/burst.sh /srv/lab/auth.log 3 60\n\n# e[ip] 는 그 IP 의 실패 수(꼬리), h[ip] 는 창의 머리. 새 시각을 넣고 나서 머리를 앞으로 밀어 W 초를 넘게 오래된 시각을 버리면 e-h+1 이 창 안의 개수다. 정확히 W 초 차이는 포함(<=)\n# 입력이 시각 순이라 머리는 뒤로 가지 않는다 — 그래서 한 번만 훑으면 된다",
     BURST, [chk('스크립트가 있다', '[ -s /srv/lab/burst.sh ]'),
             chk('W 초 이내 N 번 이상 실패한 IP 만 고른다 (경계 포함)', BURSTLIB + r'''s=$(date +%s); r=0
try 3 60 $s 192.0.2 || r=1
rm -f /tmp/.b1 /tmp/.b2 /tmp/.b3; exit $r'''),
             chk('다른 N·W 로도 맞다', BURSTLIB + r'''s=$(date +%s); r=0
try 4 10 $((s + 1)) 198.51.100 || r=1
try 2 5 $((s + 2)) 203.0.113 || r=1
rm -f /tmp/.b1 /tmp/.b2 /tmp/.b3; exit $r''')])
# 5
b.nt('월별 CSV 를 머리글 한 번과 월 열을 붙여 합치기',
     '`/srv/lab/monthly` 에는 월별 주문 CSV(`2026-08.csv` 등)가 있고 모두 첫 줄이 머리글(`id,item,qty`)입니다. `bash /srv/lab/merge.sh 폴더` 가 그 폴더의 `*.csv` 를 **파일 이름 순서로** 합쳐 **표준 출력**에 내도록 `/srv/lab/merge.sh` 를 작성하세요.\n\n- 맨 위에 머리글 **한 줄만**, 앞에 `month,` 를 붙여 `month,id,item,qty` 로\n- 각 데이터 줄 앞에 **파일 이름에서 `.csv` 를 뺀 값**과 쉼표를 붙임 (예: `2026-08,101,widget,4`)\n- 데이터 줄이 하나도 없는(머리글만 있는) 파일이 있을 수 있습니다\n\n채점은 다른 폴더(다른 파일 이름·내용)로도 실행해 봅니다.',
     '여러 파일을 한꺼번에 읽을 때 "전체에서 몇 번째 줄"과 "지금 읽는 파일에서 몇 번째 줄"은 다릅니다. `awk` 에는 이를 따로 알려 주는 변수와 현재 파일 이름 변수가 있습니다.',
     "cat > /srv/lab/merge.sh <<'EOF'\nawk 'FNR == 1 { if (NR == 1) print \"month,\" $0; m = FILENAME; sub(/.*\\//, \"\", m); sub(/\\.csv$/, \"\", m); next }\n     { print m \",\" $0 }' \"$1\"/*.csv\nEOF\nbash /srv/lab/merge.sh /srv/lab/monthly\n\n# NR 은 전체에서 몇 번째 줄, FNR 은 현재 파일에서 몇 번째 줄. FNR==1 이면 파일의 첫 줄(머리글)이고 그중 NR==1 인 첫 파일만 출력한다\n# 머리글만 있는 파일은 FNR==1 에서 끝나 데이터 줄이 없어도 문제없이 지나간다",
     MERGE, [chk('스크립트가 있다', '[ -s /srv/lab/merge.sh ]'),
             chk('주어진 폴더를 합쳐 머리글 한 번과 월 열을 붙인다', r'''cd /
perl -e 'my $h = 0; for my $f (sort glob("$ARGV[0]/*.csv")) { (my $m = $f) =~ s{.*/}{}; $m =~ s/\.csv$//; open(F, "<", $f) or die; my $first = 1; while (<F>) { chomp; if ($first) { print "month,$_\n" unless $h++; $first = 0; next } print "$m,$_\n" } close F }' /srv/lab/monthly > /tmp/.m2
timeout 8 bash /srv/lab/merge.sh /srv/lab/monthly </dev/null > /tmp/.m1 2>/dev/null
[ -s /tmp/.m2 ] && cmp -s /tmp/.m1 /tmp/.m2; r=$?; rm -f /tmp/.m1 /tmp/.m2; exit $r'''),
             chk('다른 폴더(머리글만 있는 파일 포함)도 맞게 합친다', r'''cd /
d=/tmp/.mgd.v2; rm -rf $d; mkdir -p $d
T=$(date +%s%N | tail -c 6)
printf 'id,item,qty\n7%s,bolt-%s,3\n2,nut,9\n' $T $T > $d/2027-01.csv
printf 'id,item,qty\n' > $d/2027-02.csv
printf 'id,item,qty\n31,gear %s,5\n32,"cog, large",1\n' $T > $d/2027-03.csv
printf 'id,item,qty\n41,belt,2\n' > $d/2027-04.csv
perl -e 'my $h = 0; for my $f (sort glob("$ARGV[0]/*.csv")) { (my $m = $f) =~ s{.*/}{}; $m =~ s/\.csv$//; open(F, "<", $f) or die; my $first = 1; while (<F>) { chomp; if ($first) { print "month,$_\n" unless $h++; $first = 0; next } print "$m,$_\n" } close F }' $d > /tmp/.m2
timeout 8 bash /srv/lab/merge.sh $d </dev/null > /tmp/.m1 2>/dev/null
[ -s /tmp/.m2 ] && cmp -s /tmp/.m1 /tmp/.m2; r=$?; rm -rf $d /tmp/.m1 /tmp/.m2; exit $r''')])
# 6
b.nt('cron 환경에서 돌려 보고 실패하는 스크립트 고치기',
     '`cd /srv/lab` 한 뒤 `./nightly.sh` 로 직접 실행하면 `/srv/lab/out.txt` 에 집계 결과가 잘 나오는데, cron 에 등록하면 실패한다고 합니다. 이 서버에는 cron 이 없어서 `/srv/lab/cronsim.sh 명령` 이 cron 이 명령을 실행하는 환경(빈 환경 변수, 짧은 PATH, `/bin/sh -c`, 홈 폴더에서 시작)을 흉내 내 줍니다. `/srv/lab/cronsim.sh /srv/lab/nightly.sh` 로 실행했을 때도 **`/srv/lab/out.txt`** 가 만들어지도록 **`/srv/lab/nightly.sh` 를 고치세요.** `/srv/lab` 에서 직접 실행해도 계속 되어야 합니다. 집계 도구(`etltool`)와 `cronsim.sh` 는 고치지 말고, `/srv/lab/cronhome` 에 링크나 폴더를 만들어 해결하지 마세요. 채점은 입력 파일(`/srv/lab/data/in.txt`)을 바꿔서 다시 실행하고, 끝나면 입력 파일을 원래대로 돌려 놓습니다.',
     '먼저 흉내 내는 환경에서 실행해 오류 메시지를 읽어 보세요. 그 환경이 터미널과 다른 점을 하나씩 비교해 보면 원인이 보입니다.',
     "/srv/lab/cronsim.sh /srv/lab/nightly.sh     # 오류 메시지를 읽는다 (처음에는 도구를 못 찾는다)\ncat > /srv/lab/nightly.sh <<'EOF'\n#!/bin/sh\n# 매일 밤 입력 파일을 집계한다\n/usr/local/bin/etltool /srv/lab/data/in.txt > /srv/lab/out.txt\nEOF\n/srv/lab/cronsim.sh /srv/lab/nightly.sh && cat /srv/lab/out.txt\n\n# 원인 1: cron 의 PATH 는 /usr/bin:/bin 정도라 /usr/local/bin 의 etltool 을 못 찾는다 — 풀 경로로 쓰거나 스크립트 안에서 PATH 를 지정한다\n# 원인 2: cron 은 홈 폴더에서 시작하므로 data/in.txt, out.txt 같은 상대 경로가 엉뚱한 곳을 가리킨다. PATH 를 고치고 나면 data/in.txt 를 열 수 없다는 오류가 보인다 — 절대 경로로 쓰거나 스크립트 안에서 cd /srv/lab 한다",
     CRONENV, [chk('도구와 실행기는 그대로고 cron 홈에 링크·폴더를 심지 않았다', r'''md5sum -c /var/lib/.lab/sums >/dev/null 2>&1 && [ -z "$(find /srv/lab/cronhome -mindepth 1 \( -type l -o -type d \) 2>/dev/null)" ]'''),
               chk('cron 같은 환경에서 새 입력으로도 집계 결과가 나온다', r'''cd /; r=0
for k in 1 2; do
  T=$(date +%s%N); a=$((T % 97 + 3)); c=$((T % 89 + 5)); d=$((T % 5 + 3))
  printf '%s\n%s\n%s\n' $a $c $d > /srv/lab/data/in.txt
  rm -f /srv/lab/out.txt /srv/lab/cronhome/out.txt
  timeout 6 /srv/lab/cronsim.sh /srv/lab/nightly.sh </dev/null >/dev/null 2>&1
  [ "$(cat /srv/lab/out.txt 2>/dev/null)" = "rows=3 sum=$((a + c + d))" ] || r=1
done
cp -p /var/lib/.lab/in.orig /srv/lab/data/in.txt; rm -f /srv/lab/out.txt /srv/lab/cronhome/out.txt
exit $r'''),
               chk('/srv/lab 에서 터미널 환경으로 직접 실행해도 여전히 된다', r'''cd /srv/lab; T=$(date +%s%N); a=$((T % 97 + 3)); c=$((T % 89 + 5))
printf '%s\n%s\n' $a $c > /srv/lab/data/in.txt
rm -f /srv/lab/out.txt
timeout 6 env -i HOME=/root PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin sh -c ./nightly.sh </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/out.txt 2>/dev/null)" = "rows=2 sum=$((a + c))" ]; r=$?
cp -p /var/lib/.lab/in.orig /srv/lab/data/in.txt; rm -f /srv/lab/out.txt
exit $r''')])
# 7
b.nt('스레드가 폭주하는 프로세스 찾기',
     '서버에 비슷한 이름의 에이전트 프로세스 네 개(`perl /srv/lab/svc/agent.pl 이름`)가 돌고 있습니다. 그중 하나가 스레드를 계속 만들어 곧 한도에 닿을 것 같습니다. **스레드가 가장 많은 프로세스의 PID** 를 `/tmp/leak_pid.txt` 에, 그 프로세스의 **스레드 수**(메인 스레드를 포함한 전체)를 `/tmp/leak_threads.txt` 에 저장하세요. (번호만, 프로세스는 끄지 마세요.) CPU 를 많이 쓰는 것이나 메모리가 큰 것이 범인이라는 보장은 없습니다.',
     '`ps` 는 기본으로 프로세스 하나를 한 줄로 보여 줍니다. 프로세스 안의 스레드 수를 보여 주는 열(또는 스레드마다 한 줄씩 보는 옵션)이 있고, `/proc` 의 프로세스 폴더에도 스레드 정보가 있습니다.',
     "ps -eo pid,nlwp,rss,pcpu,args | awk '/svc\\/[a]gent/'\nps -eo pid=,nlwp=,args= | awk '/svc\\/[a]gent\\.pl/ && $2 > m { m = $2; p = $1 } END { print p > \"/tmp/leak_pid.txt\"; print m > \"/tmp/leak_threads.txt\" }'\ncat /tmp/leak_pid.txt /tmp/leak_threads.txt\n\n# NLWP 는 프로세스의 스레드 수(메인 포함). /proc/PID/status 의 Threads: 줄, ls /proc/PID/task | wc -l, ps -L 의 줄 수도 같은 값이다\n# 스레드 폭주는 CPU 나 RSS 가 아니라 이 숫자로 드러난다 — 한도(ulimit -u, 커널 threads-max, 컨테이너 pids 제한)에 닿으면 새 스레드·프로세스를 만들지 못한다",
     THREADS, [chk('PID 를 저장했다', r'''m=0; p=; for x in $(ps -eo pid=,nlwp=,args= | awk '/perl .*svc\/[a]gent\.pl/ { print $1 ":" $2 }'); do n=${x#*:}; if [ "$n" -gt "$m" ]; then m=$n; p=${x%:*}; fi; done
[ -n "$p" ] && [ "$(tr -dc 0-9 < /tmp/leak_pid.txt 2>/dev/null)" = "$p" ]'''),
               chk('스레드 수를 저장했다', r'''m=0; for x in $(ps -eo pid=,nlwp=,args= | awk '/perl .*svc\/[a]gent\.pl/ { print $1 ":" $2 }'); do n=${x#*:}; [ "$n" -gt "$m" ] && m=$n; done
[ "$m" -gt 0 ] && [ "$(tr -dc 0-9 < /tmp/leak_threads.txt 2>/dev/null)" = "$m" ]'''),
               chk('네 프로세스는 모두 계속 돌고 있다', r'''[ "$(ps -eo args= | awk '/^perl .*svc\/[a]gent\.pl/' | wc -l)" -eq 4 ]''')])
# 8
b.nt('이미 자식을 낳은 서비스를 통째로 우선순위 낮추기',
     '`/srv/lab/api.pid` 에 적힌 PID 의 프로세스(API 서비스)는 이미 **일꾼 여러 개와 도우미를 낳아** 돌고 있습니다(모두 같은 프로세스 그룹). 이 서비스 전체가 이웃 서비스(`/srv/lab/other.pid`)를 방해하지 않도록, **서비스 프로세스 전부의 nice 값을 10 이상**으로 올리세요. 서비스는 끄지 말고, 이웃 서비스(nice 0)는 건드리지 마세요. 부모만 바꾸면 이미 떠 있는 자식들은 그대로입니다.',
     '`renice` 는 PID 하나뿐 아니라 프로세스 그룹이나 사용자 단위로도 대상을 지정할 수 있습니다. 어느 단위로 고르면 이웃 서비스를 건드리지 않고 서비스 전부를 고를 수 있을지 `--help` 로 보세요.',
     "ps -eo pid,pgid,ni,args | awk '/svc2|PID/'\nrenice -n 10 -g $(cat /srv/lab/api.pid)\nps -eo pid,pgid,ni,args | awk '/svc2|PID/'\n\n# 새로 시작할 때 nice 를 주면 자식들이 물려받지만, 이미 낳은 자식은 부모의 renice 와 상관이 없다. -g 는 프로세스 그룹 전체(서비스를 setsid 로 시작해 PGID 가 부모 PID 와 같다)\n# renice -u root 처럼 사용자 단위로 하면 이웃 서비스와 내 쉘까지 함께 바뀐다",
     GROUP, [chk('서비스의 다섯 프로세스가 모두 살아 있고 nice 가 10 이상이다', r'''p=$(cat /var/lib/.lab/api.pid); ps -eo pgid=,ni= | awk -v g=$p '$1 == g { n++; if ($2 < 10) bad = 1 } END { exit !(n >= 5 && !bad) }' '''),
             chk('서비스 부모는 같은 PID 로 계속 돌고 있다', r'''kill -0 $(cat /var/lib/.lab/api.pid) 2>/dev/null'''),
             chk('이웃 서비스는 그대로다', r'''[ "$(ps -o ni= -p $(cat /var/lib/.lab/other.pid) | tr -d ' ')" = 0 ]''')])
# 9
b.choice('root 가 sed -i 로 고친 파일의 소유자와 권한', '`app` 사용자 소유에 권한 640 인 `/srv/app/db.conf` 를 **root** 가 `sed -i` 로 고쳤습니다. `sed -i` 는 결과를 새 임시 파일에 쓴 뒤 이름을 바꿔 덮는 방식입니다. 고친 뒤의 소유자와 권한은?', '임시 파일은 새로 만들어진 파일입니다. sed 가 원본의 정보를 어떻게 처리할지 직접 시험해 볼 수도 있습니다(`ls -l`, `stat -c`).',
         ['소유자 app 과 권한 640 은 남고 내용만 바뀐다', '소유자는 root 가 되고 권한은 umask 에 따라 정해진다', '소유자는 app 으로 남지만 권한은 umask 로 새로 정해진다', '소유자와 권한이 root:root 644 로 바뀐다'], 0,
         'GNU sed 는 임시 파일을 만든 뒤 원본의 권한(mode)과 소유자를 그대로 복사해 두고 이름을 바꿉니다(root 는 소유자도 되돌릴 수 있습니다). 그래서 설정 파일의 640 이나 소유자가 sed -i 로 풀리지 않습니다. 다만 파일 자체는 새 inode 가 되므로 하드 링크로 묶인 다른 이름은 옛 내용을 가리키고, 심볼릭 링크 경로에 쓰면 링크가 일반 파일로 바뀝니다. 일반 사용자가 남의 소유자로 되돌릴 수는 없어서 그 경우에는 소유자가 바뀔 수 있습니다.')
# 10
b.fill('마지막 줄 번호로 줄 수 세기', '`wc -l` 대신 `sed` 로 `app.log` 의 **전체 줄 수**를 출력하려고 합니다. 자동 출력은 끄고, 마지막 줄에서만 "줄 번호를 출력"하게 하는 빈칸을 채우세요.', 'sed 에서 "마지막 줄"을 가리키는 주소와 "현재 줄 번호를 출력"하는 명령이 따로 있습니다. 설명서의 주소·명령 목록에서 찾아보세요.',
       "sed -n '{0}' app.log", ['$=', '=', '$p', '$!d', 'p;$='], [0],
       "$ 는 마지막 줄 주소이고 = 는 현재 줄 번호를 출력하는 명령이라 `$=` 는 마지막 줄의 번호, 즉 전체 줄 수를 냅니다. `=` 만 쓰면 모든 줄의 번호가 나오고, `$p` 는 마지막 줄 내용, `$!d` 는 마지막 줄만 남기는 것(-n 과 함께면 아무것도 안 나옴), `p;$=` 는 내용도 함께 찍습니다.")
# 11
b.order('일정 시간 안의 실패 횟수를 awk 로 세는 순서', 'IP 마다 "W 초 이내 FAIL 이 N 번 이상"인지 봅니다. 로그는 시각 순이고 awk 가 한 줄씩 읽으며 IP 별 시각 목록을 유지합니다. 각 단계는 바로 앞 단계의 결과를 받아서 하고, **시각 정리와 개수 확인은 현재 시각이 목록 맨 뒤에 이미 들어 있다**는 전제로 합니다. 한 줄을 처리하는 순서대로 놓으세요(마지막 단계는 입력이 모두 끝난 뒤).', '필터링은 목록에 넣기 전에, 정리는 개수를 세기 전에 해야 하는 이유를 생각해 보세요.',
        ['목록에 남은 시각의 개수가 N 이상이면 그 IP 를 기록한다', '입력이 모두 끝나면 기록된 IP 를 한 줄에 하나씩 출력한다', '결과가 FAIL 이 아닌 줄은 여기서 처리를 끝낸다', '그 IP 의 시각 목록 맨 뒤에 현재 줄의 시각을 넣는다', '한 줄에서 시각·IP·결과를 읽는다', '현재 시각보다 W 초를 넘게 앞선 시각을 목록 앞에서 버린다'], [4, 2, 3, 5, 0, 1],
        '줄에서 값을 읽어야 결과를 볼 수 있고, FAIL 이 아닌 줄은 목록에 넣기 전에 걸러야 OK 줄이 개수에 섞이지 않습니다. 현재 시각을 넣은 다음 그 시각을 기준으로 오래된 것을 버려야 남은 개수가 "창 안의 실패 수"가 되고, 그 개수로 판정합니다. 기록은 입력 전체를 읽은 뒤에야 확정되므로 출력은 END 에서 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: '''# NLWP 칸이 스레드 수다
ps -eo pid,nlwp,rss,pcpu,args | grep '[a]gent.pl'

''' + EX + '''# 스레드가 가장 많은 줄의 PID 와 스레드 수를 적는다
echo 24 > /tmp/leak_pid.txt
echo 22 > /tmp/leak_threads.txt

# 스레드 폭주는 CPU 나 메모리가 아니라 이 숫자로 드러난다. 한도에 닿으면 새 프로세스도 만들지 못한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/burst.sh', runs=['bash /srv/lab/burst.sh /srv/lab/auth.log 3 60'], end='하루 전체 개수로 세면 띄엄띄엄 틀린 사람도 걸린다. fail2ban 의 findtime·maxretry 가 같은 방식이다', code=r'''
awk -v n="$2" -v w="$3" '
$2 == "FAIL" {
  ip = $4
  cnt[ip]++
  t[ip, cnt[ip]] = $1              # 이 IP 의 몇 번째 실패가 몇 초였는지 적어 둔다
  #[ 지금 것까지 n 번이 모였으면(cnt[ip] >= n), n 번 묶음의 첫 실패 시각과 지금의 차이가 w 이하인지 보고 hit[ip] = 1 로 한다
  #> 시각 순이라 지금부터 거꾸로 n 번째 실패만 보면 된다. 그 번호는 cnt[ip] - n + 1 이다
  if (cnt[ip] >= n && $1 - t[ip, cnt[ip] - n + 1] <= w) hit[ip] = 1
  #]
}
END { for (ip in hit) print ip }
' "$1"
'''),
    5: dict(file='/srv/lab/merge.sh', runs=['bash /srv/lab/merge.sh /srv/lab/monthly'], end='sed 를 큰따옴표로 감싸야 $month 가 값으로 바뀐다', hint='파일마다 `tail -n +2` 로 머리글을 떼고, 줄 앞에 월을 붙이면 됩니다. 줄 앞에 글자를 붙이는 것은 `sed` 의 `s/^/글자/` 입니다.', code=r'''
#!/bin/bash
echo "month,id,item,qty"                 # 머리글은 한 번만
for f in "$1"/*.csv; do                  # 이름 순서로 나온다
  #[ 파일 이름에서 폴더와 .csv 를 뺀 값을 month 에 담는다 (basename 파일 .csv)
  #> basename 은 폴더를 떼고, 둘째 인자로 준 끝부분도 떼어 준다
  #| month=
  month=$(basename "$f" .csv)
  #]
  #[ 둘째 줄부터(tail -n +2) 모든 줄 앞에 "$month," 를 붙여 내보낸다 (sed "s/^/.../")
  #> 머리글만 있는 파일은 둘째 줄이 없어 아무것도 나오지 않는다
  tail -n +2 "$f" | sed "s/^/$month,/"
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
