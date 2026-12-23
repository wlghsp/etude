import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 754: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 8. 앞의 642·652·668·680·690·709·728 과 겹치지 않는 각도로
# 코어별 CPU 표본 읽기, cron 줄 검사기, key=value 로그 합계, 구간별 분포, 블록 단위 설정 삭제, 들여쓰기를 따라 끼워 넣기를 손으로 해 본다.
# 비교한 기존 세트(리눅스 터미널·퀴즈 전체 + 같은 단원 퀴즈 162·165·169·173·177·269~273 + 형제 파일 641~752):
#  642(좀비·renice -p·ulimit -n·setgid/sticky·cron.d 줄 쓰기·xargs -0·sed ini 구간·awk IP 합계), 652(ps --sort·/proc environ·vmstat 샘플·awk 평균·sed 여러 곳·setuid·umask·tee),
#  668(awk 조인·보고서·sed 블록 꺼내기·tac·날짜 모양·cron 다음 실행·nice utime), 680(diskstats·loadavg·MemAvailable·/proc/PID/stat CPU%·ulimit -t·nohup·sed -i.bak·awk 비율),
#  690(oom_score_adj·taskset·ionice·cron.daily 이름·sed 멱등·줄 잇기·awk 백분위·문단 모드·칸 가리기·키별 파일), 709(PSI·fd 누수·월말 판정·빠진 실행·sed 첫 한 곳·주석 걷기·교차표·연속 실패),
#  728(링크 sed -i·여러 줄 sed·#include 끼우기·시간 창 실패·CSV 합치기·cron 환경 재현·스레드 수·프로세스 그룹 renice),
#  678(ps etime·SIGSTOP), 688/733(같은 이름 프로세스 구분), 711(쓰기 바이트), 700(여러 로그 마지막 줄), 662(시간대별 오류 수), 698(마지막 상태·짝짓기), 741(Git), 752(DB), 753(형제: find·읽기·서식).
# 새로운 점 (set·DB 검색: /proc/stat, TIMEFORMAT, \%, match(, RSTART, 히스토그램, server_name, 들여쓰기 삽입이 전부 0건):
#  1 /proc/stat 의 코어별 줄 두 장으로 "한 코어만 포화" 찾기 — 680 은 PID 한 개의 stat·디스크, 여기는 시스템 전체 cpuN 줄(10칸: iowait·steal·guest 는 user 에 이미 포함, cpu10 정렬, 변화 0 인 코어)
#  3 cron.d 줄 검사기: 앞 다섯 칸의 범위·간격·목록, 사용자 칸이 실제 계정인지, 명령 누락, @매크로 — 642 는 한 줄 쓰기, 709 는 실행 기록 읽기, 여기는 파일 전체에서 틀린 줄 번호 찾기
#  5 key=value 로그에서 큰따옴표 안의 가짜 키를 피해 user 별 합계 — 698/709/728 의 awk 는 공백 칸 기준, 여기는 칸 위치가 제각각이고 match()/정규식으로 값만 꺼낸다
#  6 구간별 분포(히스토그램): 빈 구간도 0 으로 출력, 경계값·실수·'-' 값 — 690 백분위·680 비율과 다른 출력
#  7 이름이 정확히 맞는 server 블록 하나만 지우기(미끼: 주석·proxy_pass·이름이 비슷한 블록, 안쪽 들여쓴 닫는 괄호) — 668 은 이름이 시작 줄에 있는 블록 꺼내기, 여기는 블록 안쪽 내용으로 판정해 통째 삭제
#  8 파일마다 들여쓰기가 다른 같은 항목 뒤에 새 항목을 같은 들여쓰기로 끼우기 — 652 의 sed 는 한 줄 치환, a 명령은 앞 공백을 지운다
# 퀴즈: awk 변수 지정을 프로그램 뒤에 쓰면 BEGIN 에서 보이는가(선택), sed 로 다음 줄 하나만 지우기 n;d(빈칸), 따옴표 안 가짜 키를 피하는 awk 순서(순서).
# 학습자는 root (etude-linux, Ubuntu 22.04, awk=mawk, sed=GNU 4.8, perl 있음, 샘플은 /srv/lab). cron 은 없어서 규칙을 흉내 낸다. 이 세트는 LANG 에 의존하지 않는다.

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /var/lib/.lab /etc/cron.d/dbdump /tmp/*.txt /tmp/.[a-z]* ; mkdir -p /srv/lab /var/lib/.lab")

# 코어 12개의 /proc/stat 두 장을 만든다. 코어마다 한 가지 모양(역할)이 있고 seed 로 역할이 돌아간다.
# 값 순서: user nice system idle iowait irq softirq steal guest guest_nice. 역할 8(변화 0), 역할 5(guest 가 user 에 포함)...
GENSTAT = r"""genstat() { awk -v seed=$1 -v f1=$2 -v f2=$3 -v fe=$4 'BEGIN {
  split("30 0 15 950 5 0 0 0 0 0|400 0 100 480 20 0 0 0 0 0|800 0 170 20 5 0 5 0 0 0|850 10 40 100 0 0 0 0 0 0|849 10 40 101 0 0 0 0 0 0|900 0 50 50 0 0 0 0 880 0|200 0 100 690 10 0 0 0 0 0|50 0 30 120 800 0 0 0 0 0|0 0 0 0 0 0 0 0 0 0|560 0 30 30 0 0 0 380 0 0|900 0 90 5 0 0 5 0 0 0|350 0 200 430 20 0 0 0 300 0|800 0 0 150 0 0 0 0 700 0", R, "|")
  n = 13; printf "" > f1; printf "" > f2; printf "" > fe
  for (i = 0; i < n; i++) {
    split(R[(i + seed) % n + 1], d, " ")
    line1 = "cpu" i; line2 = "cpu" i
    for (k = 1; k <= 10; k++) {
      b = 100000 + i * 7919 + k * 104729 + seed * 31 + (i * k * 13) % 97
      a = b + d[k]
      line1 = line1 " " b; line2 = line2 " " a
      s1[k] += b; s2[k] += a
    }
    L1[i] = line1; L2[i] = line2
    busy = d[1] + d[2] + d[3] + d[6] + d[7]; tot = busy + d[4] + d[5] + d[8]
    if (tot > 0 && busy * 100 >= 90 * tot) print i > fe
  }
  t1 = "cpu "; t2 = "cpu "
  for (k = 1; k <= 10; k++) { t1 = t1 " " s1[k]; t2 = t2 " " s2[k] }
  print t1 > f1; print t2 > f2
  for (i = 0; i < n; i++) { print L1[i] > f1; print L2[i] > f2 }
  print "intr 7788990 0 0 12\nctxt 5566778\nbtime 1700000000\nprocesses 4321" > f1
  print "intr 7799001 0 0 12\nctxt 5577889\nbtime 1700000000\nprocesses 4333" > f2
} '; }"""

HOT = CLEAN + "\n" + GENSTAT + r"""
genstat 0 /srv/lab/stat_before.txt /srv/lab/stat_after.txt /var/lib/.lab/.nothing
rm -f /var/lib/.lab/.nothing"""

HOTCHK = GENSTAT + r"""
[ -x /srv/lab/hotcore.sh ] || exit 1
"""

CRONLINT_GEN = r"""gencron() { awk -v seed=$1 -v out=$2 -v ef=$3 'BEGIN {
  nv = split("*/15 * * * * root /usr/local/bin/sync.sh|0 3 * * 1-5 www-data /srv/app/clean.sh --days 7|30 2 1,15 * * backup /usr/bin/tar czf /var/backups/x.tgz /srv/data|0 0-6/2 * * 0 daemon /bin/true|@daily root /usr/local/bin/rotate.sh|59 23 31 12 7 root /bin/true|5 4 * * * root echo \"a b c\" >> /tmp/x.log 2>&1|*/5\t*\t*  *  * sync /bin/true 99 99 99|@reboot nobody /usr/bin/id|17 */3 * 1-6 1,3,5 proxy /bin/true|@hourly root /bin/true|@weekly backup /bin/true|@monthly daemon /bin/true|@yearly nobody /bin/true", V, "|")
  ni = split("60 3 * * * root /usr/local/bin/x.sh|0 24 * * * root /bin/true|0 3 32 * * root /bin/true|0 3 0 * * root /bin/true|0 3 * 13 * root /bin/true|0 3 * * 8 root /bin/true|*/0 * * * * root /bin/true|30 2 * * * /usr/local/bin/backup.sh|30 2 * * * ghost /usr/bin/id|10-5 * * * * root /bin/true|0 3 * * 1-5 root|@dayly root /bin/true|0,70 3 * * * root /bin/true|a 3 * * * root /bin/true|0 3 * * * deploy9 /bin/true|0 3 * * root /bin/true|1-0 3 * * * root /bin/true|@daily ghost /bin/true|@reboot root", I, "|")
  nf = split("# nightly jobs||SHELL=/bin/sh|MAILTO=ops@example.com|PATH=/usr/sbin:/usr/bin:/sbin:/bin|#60 99 * * * root /bin/true|   # old: 70 3 * * * ghost /x", F, "|")
  np = split("F V V I F V I V I V F V I V F I V I V V I F V I V F I V", P, " ")
  r = (seed * 5) % np; printf "" > out; printf "" > ef; ln = 0
  for (z = 0; z < seed % 4; z++) { print "" > out; ln++ }
  for (x = 0; x < np; x++) {
    t = P[(x + r) % np + 1]; c[t]++
    if (t == "V") s = V[(c[t] - 1 + seed) % nv + 1]
    else if (t == "I") s = I[(c[t] - 1 + seed) % ni + 1]
    else s = F[(c[t] - 1 + seed) % nf + 1]
    print s > out; ln++
    if (t == "I") print ln > ef
  }
} '; }"""

CRONLINT = CLEAN + "\n" + CRONLINT_GEN + r"""
gencron 0 /srv/lab/cron_sample.txt /var/lib/.lab/.nothing; rm -f /var/lib/.lab/.nothing"""

APPLOG = CLEAN + r"""
cat > /srv/lab/app.log <<'EOF'
ts=2026-11-26T09:00:01Z level=info user=kim bytes=1200 path=/a msg="ok"
ts=2026-11-26T09:00:02Z user=lee path=/b level=info bytes=800 msg="cache hit"
ts=2026-11-26T09:00:03Z level=warn msg="user=park bytes=999 retry" user=kim path=/c bytes=300
ts=2026-11-26T09:00:04Z rx_bytes=777 user=choi level=info path=/d bytes=50 msg="done"
ts=2026-11-26T09:00:05Z level=error path=/e msg="disk almost full" user=lee bytes=2000
ts=2026-11-26T09:00:06Z level=info path=/f msg="no user here" bytes=4000
ts=2026-11-26T09:00:07Z user=park level=info path=/g msg="ok"
ts=2026-11-26T09:00:08Z bytes=100 user=park path=/h level=info
ts=2026-11-26T09:00:09Z level=info user=choi bytes=700 path=/i msg="bytes=31 user=kim"
ts=2026-11-26T09:00:10Z user=kim level=info path=/j bytes=0 msg="empty body"
ts=2026-11-26T09:00:11Z level=info path=/k user=jung bytes=900 msg="a b c d e"
ts=2026-11-26T09:00:12Z level=info path=/l user=jung bytes=100 tx_bytes=5000
ts=2026-11-26T09:00:13Z msg="user=lee" level=info user=han bytes=350 path=/m
ts=2026-11-26T09:00:14Z level=info path=/n user=han bytes=650 msg="x"
ts=2026-11-26T09:00:15Z level=warn user=lee path=/o msg="slow: bytes=12345" bytes=100
ts=2026-11-26T09:00:16Z path=/p user=choi level=info bytes=250 msg="two  spaces"
ts=2026-11-26T09:00:17Z level=info path=/q msg="ok" user=min
ts=2026-11-26T09:00:18Z level=info path=/r user=min bytes=15x msg="bad number"
ts=2026-11-26T09:00:19Z level=info user=park bytes=1000 path=/s msg="user=han"
ts=2026-11-26T09:00:20Z level=info user=han bytes=1000 path=/t
ts=2026-11-26T09:00:21Z level=info src_user=kim bytes=5000 path=/u
ts=2026-11-26T09:00:22Z level=info src_user=lee user=jung bytes=10 path=/v
EOF"""

LATENCY = CLEAN + r"""
cat > /srv/lab/latency.log <<'EOF'
2026-11-26T10:00:01Z GET /a 200 12
2026-11-26T10:00:02Z GET /b 200 130.5
2026-11-26T10:00:03Z GET /c 200 99.9
2026-11-26T10:00:04Z GET /d 200 100
2026-11-26T10:00:05Z GET /e 499 -
2026-11-26T10:00:09Z GET /i 504 n/a
2026-11-26T10:00:06Z GET /f 200 640
2026-11-26T10:00:07Z GET /g 200 45
2026-11-26T10:00:08Z GET /h 200 655.2
EOF"""

SITES_GEN = r"""gensites() { # $1=seed $2=대상 이름 $3=파일 $4=기대 파일
  T=$2
  tgt() { printf 'server {\n    listen 80;\n    server_name %s;\n    # old site, kept for redirects\n    location / {\n        proxy_pass http://127.0.0.1:9001;\n    }\n    location /api {\n        proxy_pass http://127.0.0.1:9002;\n    }\n}\n\n' "$T"; }
  o1() { printf 'server {\n    listen 80;\n    server_name shop-%s.example.com;\n    # moved from %s last week\n    location /legacy {\n        proxy_pass http://%s:8080;\n    }\n    location / {\n        proxy_pass http://127.0.0.1:9003;\n    }\n}\n\n' "$1" "$T" "$T"; }
  o2() { printf 'server {\n    listen 80;\n    server_name %s.cdn.example.net;\n    location / {\n        return 301 https://www-%s.example.com$request_uri;\n    }\n}\n\n' "$T" "$1"; }
  o3() { printf 'server {\n    listen 80;\n    server_name x-%s;\n    location / {\n        proxy_pass http://127.0.0.1:9004;\n    }\n}\n\n' "$T"; }
  s=$(( $1 % 4 ))
  printf '# sites managed by hand\n\n' > $3; printf '# sites managed by hand\n\n' > $4
  i=0
  for k in 1 2 3 4; do
    case $(( (k + s) % 4 )) in 0) f=tgt;; 1) f=o1;; 2) f=o2;; 3) f=o3;; esac
    $f $1 >> $3
    [ $f = tgt ] || $f $1 >> $4
  done
  printf '# end of sites\n' >> $3; printf '# end of sites\n' >> $4
}"""

SITES = CLEAN + "\n" + SITES_GEN + r"""
gensites 5 old.example.com /srv/lab/sites.conf /var/lib/.lab/.nothing; rm -f /var/lib/.lab/.nothing"""

CONF = CLEAN + r"""
mkdir -p /srv/lab/conf.d /var/lib/.lab/conf.orig
cd /srv/lab/conf.d
T=$(date +%s%N | tail -c 6)
cat > billing.yml <<EOF
# billing stack $T
services:
  - name: web
  - name: cache
  - name: cache-old
  - name: db
EOF
cat > search.yml <<EOF
# search stack $T
stack:
  nodes:
    - name: indexer
    - name: cache
    - name: cache-old
  front:
    - name: cache
    - name: proxy
EOF
cat > notify.yml <<EOF
# notify stack $T
workers:
      - name: mailer
      - name: cache
      - name: pusher
EOF
cat > batch.yml <<EOF
# batch stack $T
jobs:
  - name: nightly
  - name: cache-old
  - name: report
EOF
cat > portal.yml <<EOF
# portal stack $T
tiers:
    - name: cache
    - name: web
tiers_b:
  - name: cache
EOF
cp *.yml /var/lib/.lab/conf.orig/"""

b = SetBuilder(754, '운영 도구 손연습 8: 코어별 CPU 표본, cron 줄 검사기, key=value 로그 합계, 구간별 분포, 블록 단위 설정 삭제, 들여쓰기 따라 끼우기',
               '앞 단원에서 한 줄씩 읽어 본 운영 도구를 새로운 상황에서 직접 써 봅니다. /proc/stat 의 코어별 줄 두 장으로 한 코어만 꽉 찬 서버를 찾고, cron 설정 파일에서 틀린 줄을 찾는 검사기를 만들고, 따옴표 안에 가짜 키가 든 key=value 로그를 사용자별로 합산하고, 응답 시간 분포를 구간별로 세고, 이름이 정확히 맞는 설정 블록만 지우고, 파일마다 들여쓰기가 다른 목록에 항목을 끼워 넣습니다.',
               'linux', '리눅스', 53, 90, '⏱️',
               [{"title": "proc(5) — /proc/stat", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "crontab(5)", "url": "https://man7.org/linux/man-pages/man5/crontab.5.html"},
                {"title": "GNU sed Manual", "url": "https://www.gnu.org/software/sed/manual/sed.html"},
                {"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"},
                {"title": "Bash Reference Manual — Shell Variables (TIMEFORMAT)", "url": "https://www.gnu.org/software/bash/manual/bash.html#Bash-Variables"}], 754)

# 1
b.nt('한 코어만 꽉 찬 서버: 두 표본에서 포화된 코어 찾기',
     '8코어 이상 서버에서 전체 CPU 평균은 한가한데 응답이 느립니다. 한 코어만 꽉 찬 것 같아 `/proc/stat` 을 두 번 떠 둔 파일이 `/srv/lab/stat_before.txt`, `/srv/lab/stat_after.txt` 에 있습니다. 두 파일을 인자로 받아 **바쁜 비율이 90% 이상인 코어의 번호**를 한 줄에 하나씩 작은 번호부터 출력하는 스크립트 `/srv/lab/hotcore.sh` 를 만드세요. (실행 권한 필요. 예: `/srv/lab/hotcore.sh 앞표본 뒤표본`)\n\n'
     '- `cpu0`, `cpu1` … 줄의 값은 누적 jiffy 이고 순서는 user nice system idle iowait irq softirq steal guest guest_nice 입니다. guest 와 guest_nice 는 user·nice 안에 이미 들어 있는 값입니다.\n'
     '- 두 표본의 **차이**로 계산합니다. 바쁜 시간 = user+nice+system+irq+softirq, 전체 = 앞의 8개 열(user … steal)의 합이고, 바쁜 비율 = 바쁜 시간 / 전체 입니다.\n'
     '- 전체 평균 줄(`cpu` 뒤에 숫자가 없는 줄)은 코어가 아니니 제외하고, 두 표본 사이에 전혀 변하지 않은 코어는 건너뜁니다.',
     '인자로 받은 두 파일을 한 번의 awk 로 읽으면 첫 파일의 값을 배열에 담아 두었다가 둘째 파일 줄과 빼기 좋습니다. 코어 이름에서 번호만 꺼내 숫자로 정렬하세요.',
     "cat > /srv/lab/hotcore.sh <<'EOF'\n#!/bin/sh\nawk 'NR==FNR { if ($1 ~ /^cpu[0-9]+$/) for (k=2;k<=11;k++) b[$1,k]=$k; next }\n$1 ~ /^cpu[0-9]+$/ { n=substr($1,4)+0; for (k=2;k<=9;k++) d[k]=$k-b[$1,k]; busy=d[2]+d[3]+d[4]+d[7]+d[8]; tot=busy+d[5]+d[6]+d[9]; if (tot>0 && busy*100>=90*tot) print n }' \"$1\" \"$2\" | sort -n\nEOF\nchmod +x /srv/lab/hotcore.sh\n/srv/lab/hotcore.sh /srv/lab/stat_before.txt /srv/lab/stat_after.txt\n\n# 열 번호: $2 user, $3 nice, $4 system, $5 idle, $6 iowait, $7 irq, $8 softirq, $9 steal, $10 guest. guest 는 user 에 포함이라 더하면 이중 계산이다. 변화가 0 인 코어는 전체가 0 이라 나누기 전에 걸러야 한다. cpu10 은 문자열 정렬이면 cpu2 보다 앞이라 번호를 숫자로 뽑아 sort -n 한다",
     HOT, [chk('제공된 표본 한 쌍에서 포화된 코어 번호만 작은 순서로 나온다',
               r'''genstat 0 /tmp/.h1 /tmp/.h2 /tmp/.he; [ -x /srv/lab/hotcore.sh ] && timeout 5 /srv/lab/hotcore.sh /tmp/.h1 /tmp/.h2 > /tmp/.ho 2>/dev/null; r=1; cmp -s /tmp/.ho /tmp/.he && [ -s /tmp/.he ] && r=0; rm -f /tmp/.h1 /tmp/.h2 /tmp/.he /tmp/.ho; exit $r'''),
           chk('다른 표본에서도 맞다 (인자로 받은 파일을 읽는다)',
               r'''s=$(( 1$(date +%s%N | tail -c 4) % 11 + 1 )); genstat $s /tmp/.h1 /tmp/.h2 /tmp/.he; [ -x /srv/lab/hotcore.sh ] && timeout 5 /srv/lab/hotcore.sh /tmp/.h1 /tmp/.h2 > /tmp/.ho 2>/dev/null; r=1; cmp -s /tmp/.ho /tmp/.he && [ -s /tmp/.he ] && r=0; rm -f /tmp/.h1 /tmp/.h2 /tmp/.he /tmp/.ho; exit $r''')])
# genstat 함수를 각 체크 앞에 붙인다
b.Q[-1]['checks'] = [dict(c, cmd=GENSTAT + '\n' + c['cmd']) for c in b.Q[-1]['checks']]

# 3
b.nt('cron.d 파일에서 틀린 줄 번호 찾기: 줄 검사기',
     '`/etc/cron.d` 에 올리기 전에 파일을 검사하는 `/srv/lab/cronlint.sh 파일` 을 만드세요(실행 권한 필요). **틀린 줄의 줄 번호**(빈 줄·주석 포함한 실제 줄 번호)를 한 줄에 하나씩 작은 번호부터 출력하고, 틀린 줄이 없으면 아무것도 출력하지 않습니다. 샘플은 `/srv/lab/cron_sample.txt` 입니다.\n\n'
     '검사 규칙\n'
     '- 빈 줄, `#` 로 시작하는 줄(앞에 공백이 있어도), `이름=값` 꼴의 환경 줄은 정상입니다.\n'
     '- 작업 줄은 `분 시 일 월 요일 사용자 명령` 입니다. 분 0-59, 시 0-23, 일 1-31, 월 1-12, 요일 0-7 이고, 각 칸은 `*`, 숫자, 범위 `a-b`(시작 ≤ 끝), 쉼표로 이은 목록, 간격 `*/n` 또는 `a-b/n`(n 은 1 이상)만 씁니다(jan·mon 같은 이름 표기는 쓰지 않는다고 가정). 칸 구분은 공백이나 탭 몇 개든 괜찮습니다.\n'
     '- 앞 다섯 칸 대신 `@reboot @hourly @daily @weekly @monthly @yearly` 중 하나가 첫 칸에 올 수도 있습니다. 이 문제에서는 그 밖의 `@` 이름을 틀린 것으로 봅니다(실제 cron 은 `@annually`·`@midnight` 도 받습니다).\n'
     '- 사용자 칸은 `/etc/passwd` 에 있는 계정이어야 하고, 명령이 한 단어 이상 있어야 합니다. (명령 안의 내용은 검사하지 않습니다.)',
     '줄 번호는 awk 의 NR 입니다. 계정 목록은 시작할 때 /etc/passwd 에서 한 번 읽어 두면 되고, 한 칸을 검사하는 일은 함수로 빼면 다섯 번 쓸 수 있습니다.',
     "cat > /srv/lab/cronlint.sh <<'EOF'\n#!/bin/sh\nawk '\nfunction okf(f, lo, hi,   n, a, i, p, x, y, m) {\n  n = split(f, a, \",\")\n  for (i = 1; i <= n; i++) {\n    p = a[i]; m = 0\n    if (p ~ /\\//) { split(p, x, \"/\"); p = x[1]; m = 1; if (x[2] !~ /^[0-9]+$/ || x[2] + 0 < 1) return 0 }\n    if (p == \"*\") continue\n    if (p ~ /^[0-9]+$/ && m == 0) { if (p + 0 < lo || p + 0 > hi) return 0; continue }\n    if (p ~ /^[0-9]+-[0-9]+$/) { split(p, y, \"-\"); if (y[1] + 0 < lo || y[2] + 0 > hi || y[1] + 0 > y[2] + 0) return 0; continue }\n    return 0\n  }\n  return 1\n}\nBEGIN { while ((getline l < \"/etc/passwd\") > 0) { split(l, q, \":\"); u[q[1]] = 1 } }\n/^[ \\t]*$/ || /^[ \\t]*#/ { next }\n/^[A-Za-z_][A-Za-z0-9_]*[ \\t]*=/ { next }\n$1 ~ /^@/ { if (!($1 ~ /^@(reboot|hourly|daily|weekly|monthly|yearly)$/) || NF < 3 || !($2 in u)) print NR; next }\n{ if (NF < 7 || !okf($1, 0, 59) || !okf($2, 0, 23) || !okf($3, 1, 31) || !okf($4, 1, 12) || !okf($5, 0, 7) || !($6 in u)) print NR }\n' \"$1\"\nEOF\nchmod +x /srv/lab/cronlint.sh\n/srv/lab/cronlint.sh /srv/lab/cron_sample.txt\n\n# 사용자 칸이 빠진 줄은 6번째 칸이 명령 경로라 계정 목록에 없어 걸린다. 간격 */0 은 n 이 1 미만, 범위 10-5 는 시작이 끝보다 크다",
     CRONLINT,
     [chk('샘플 파일에서 틀린 줄 번호만 작은 순서로 나온다',
          r'''gencron 0 /tmp/.c1 /tmp/.ce; [ -x /srv/lab/cronlint.sh ] && timeout 5 /srv/lab/cronlint.sh /tmp/.c1 > /tmp/.co 2>/dev/null; r=1; cmp -s /tmp/.co /tmp/.ce && [ -s /tmp/.ce ] && r=0; rm -f /tmp/.c1 /tmp/.ce /tmp/.co; exit $r'''),
      chk('다른 줄 배치와 다른 계정이 든 파일에서도 맞다',
          r'''s=$(( 1$(date +%s%N | tail -c 4) % 7 + 1 )); gencron $s /tmp/.c1 /tmp/.ce; [ -x /srv/lab/cronlint.sh ] && timeout 5 /srv/lab/cronlint.sh /tmp/.c1 > /tmp/.co 2>/dev/null; r=1; cmp -s /tmp/.co /tmp/.ce && [ -s /tmp/.ce ] && r=0; rm -f /tmp/.c1 /tmp/.ce /tmp/.co; exit $r'''),
      chk('틀린 줄이 없으면 아무것도 출력하지 않는다',
          r'''printf '# ok\nSHELL=/bin/sh\n\n*/5 * * * * root /bin/true\n@daily backup /bin/true 99\n0 0-6/2 1,15 1-6 0 daemon /bin/true\n' > /tmp/.c1; [ -x /srv/lab/cronlint.sh ] && timeout 5 /srv/lab/cronlint.sh /tmp/.c1 > /tmp/.co 2>/dev/null; r=1; [ ! -s /tmp/.co ] && [ -x /srv/lab/cronlint.sh ] && r=0; rm -f /tmp/.c1 /tmp/.co; exit $r''')])
b.Q[-1]['checks'] = [dict(c, cmd=CRONLINT_GEN + '\n' + c['cmd']) for c in b.Q[-1]['checks']]

# 5
b.nt('따옴표 안에 가짜 키가 든 key=value 로그에서 사용자별 합계',
     '`/srv/lab/app.log` 는 `key=value` 를 공백으로 이은 로그인데 **키 순서가 줄마다 다르고**, `msg="..."` 처럼 따옴표 안에 공백이나 `user=`·`bytes=` 같은 글자가 들어 있기도 합니다. 로그 파일을 인자로 받아 **`user=` 와 `bytes=` 가 둘 다 있고 bytes 가 숫자(`bytes=` 뒤가 숫자만)인 줄**만 모아 사용자별 bytes 합계를 `사용자 합계` 형태로 출력하는 스크립트 `/srv/lab/usage.sh` 를 만드세요(실행 권한 필요). 합계가 큰 사용자부터, 합계가 같으면 이름 순서로 한 줄씩 씁니다. (`rx_bytes=`·`src_user=` 처럼 이름이 비슷한 키는 다른 키입니다. 로그 파일은 고치지 마세요.)',
     '값이 한 칸이 아니라 따옴표로 묶여 있으면 공백 기준 칸 번호가 줄마다 달라집니다. 정규식으로 필요한 부분만 잘라내는 awk 함수를 찾아보고, 가짜 키를 품은 따옴표 부분은 먼저 처리하세요.',
     "cat > /srv/lab/usage.sh <<'EOF'\n#!/bin/sh\nawk '{ gsub(/\"[^\"]*\"/, \"\"); u = \"\"; v = \"\"; if (match($0, /(^| )user=[^ ]+/)) u = substr($0, RSTART, RLENGTH); if (match($0, /(^| )bytes=[0-9]+( |$)/)) v = substr($0, RSTART, RLENGTH); if (u == \"\" || v == \"\") next; sub(/^ ?user=/, \"\", u); gsub(/[^0-9]/, \"\", v); s[u] += v } END { for (k in s) print k, s[k] }' \"$1\" | sort -k2,2nr -k1,1\nEOF\nchmod +x /srv/lab/usage.sh\n/srv/lab/usage.sh /srv/lab/app.log\n\n# 먼저 \"...\" 부분을 지워 msg 안의 가짜 user=·bytes= 를 없앤다. 그다음 match 로 (^| )키= 꼴을 찾아 substr 로 잘라 낸다(앞 경계가 있어 rx_bytes= 는 안 걸린다). 정렬은 합계 숫자 내림차순, 같으면 이름 오름차순",
     APPLOG,
     [chk('제공된 로그에서 사용자별 합계가 맞고 정렬 규칙을 지켰다',
          r"""[ "$(md5sum < /srv/lab/app.log | cut -d' ' -f1)" = cc246ec13103c2bf42dbdc4c0944e619 ] && [ -x /srv/lab/usage.sh ] || exit 1
perl -ne 's/"[^"]*"//g; next unless /(?:^|\s)user=(\S+)/; $u=$1; next unless /(?:^|\s)bytes=(\d+)(?:\s|$)/; $s{$u}+=$1; END { print "$_ $s{$_}\n" for sort { $s{$b} <=> $s{$a} || $a cmp $b } keys %s }' /srv/lab/app.log > /tmp/.ue
timeout 5 /srv/lab/usage.sh /srv/lab/app.log 2>/dev/null | awk '{$1=$1} 1' > /tmp/.uo; [ -s /tmp/.ue ] && cmp -s /tmp/.uo /tmp/.ue; r=$?; rm -f /tmp/.ue /tmp/.uo; exit $r"""),
      chk('다른 사용자 이름과 다른 값·순서의 로그에서도 맞다',
          r"""[ -x /srv/lab/usage.sh ] || exit 1
k=$(date +%s%N | tail -c 5)
tac /srv/lab/app.log | perl -pe 's/user=(\w+)/user=${1}'$k'/g; s/(?<![_\w])bytes=(\d+)/"bytes=".($1*3)/ge' > /tmp/.ul
perl -ne 's/"[^"]*"//g; next unless /(?:^|\s)user=(\S+)/; $u=$1; next unless /(?:^|\s)bytes=(\d+)(?:\s|$)/; $s{$u}+=$1; END { print "$_ $s{$_}\n" for sort { $s{$b} <=> $s{$a} || $a cmp $b } keys %s }' /tmp/.ul > /tmp/.ue
timeout 5 /srv/lab/usage.sh /tmp/.ul 2>/dev/null | awk '{$1=$1} 1' > /tmp/.uo; [ "$(wc -l < /tmp/.ue)" -ge 6 ] && cmp -s /tmp/.uo /tmp/.ue; r=$?; rm -f /tmp/.ul /tmp/.ue /tmp/.uo; exit $r""")])
# 6
b.nt('응답 시간 분포를 구간별로 세는 스크립트',
     '`/srv/lab/hist.sh 파일 폭` 은 응답 시간 로그에서 구간별 요청 수를 보여 주는 도구입니다. 로그는 `시각 메서드 경로 상태 시간(ms)` 순서이고 **마지막 칸이 응답 시간(ms)** 입니다. `폭` 을 구간 크기로 해서 `0-99 12` 처럼 `시작-끝 개수` 를 한 줄에 하나씩, **0 번 구간부터 가장 큰 값이 든 구간까지 요청이 없는 구간도 0 으로** 출력하는 스크립트를 만드세요(폭 100 이면 구간은 0-99, 100-199, …). 소수(99.9)는 소수점 아래를 버려 구간을 정하고, 숫자가 아닌 값(`-`, `n/a` 등)은 건너뜁니다. 숫자가 하나도 없으면 아무것도 출력하지 않습니다. 샘플은 `/srv/lab/latency.log` 입니다.',
     '값을 폭으로 나눈 몫이 구간 번호입니다. 센 개수를 구간 번호 배열에 담고, 입력이 끝난 뒤(END)에 0 부터 가장 큰 번호까지 돌며 출력하세요. 세지 않은 칸은 값이 비어 있습니다.',
     "cat > /srv/lab/hist.sh <<'EOF'\n#!/bin/sh\nawk -v w=\"$2\" '$NF ~ /^[0-9]+(\\.[0-9]+)?$/ { b = int($NF / w); c[b]++; if (b > m) m = b; seen = 1 }\nEND { if (seen) for (i = 0; i <= m; i++) printf \"%d-%d %d\\n\", i * w, i * w + w - 1, c[i] + 0 }' \"$1\"\nEOF\nchmod +x /srv/lab/hist.sh\n/srv/lab/hist.sh /srv/lab/latency.log 100\n\n# int(값/폭) 이 구간 번호. 배열에 없는 칸도 c[i]+0 으로 0 이 되고, 몫이 가장 큰 번호 m 까지 돌면 빈 구간도 나온다. 값이 100 이면 몫이 1 이라 100-199 구간이다",
     LATENCY,
     [chk('샘플 로그에서 폭 100 으로 빈 구간까지 맞게 나온다',
          r'''[ -x /srv/lab/hist.sh ] || exit 1
printf '2026-11-26T10:00:01Z GET /a 200 12\n2026-11-26T10:00:02Z GET /b 200 130.5\n2026-11-26T10:00:03Z GET /c 200 99.9\n2026-11-26T10:00:04Z GET /d 200 100\n2026-11-26T10:00:05Z GET /e 499 -\n2026-11-26T10:00:09Z GET /i 504 n/a\n2026-11-26T10:00:06Z GET /f 200 640\n2026-11-26T10:00:07Z GET /g 200 45\n2026-11-26T10:00:08Z GET /h 200 655.2\n' > /tmp/.l1
printf '0-99 3\n100-199 2\n200-299 0\n300-399 0\n400-499 0\n500-599 0\n600-699 2\n' > /tmp/.le
timeout 5 /srv/lab/hist.sh /tmp/.l1 100 > /tmp/.lo 2>/dev/null; cmp -s /tmp/.lo /tmp/.le; r=$?; rm -f /tmp/.l1 /tmp/.le /tmp/.lo; exit $r'''),
      chk('다른 폭과 다른 데이터에서도 맞다 (값이 구간 경계에 정확히 걸리는 경우 포함)',
          r'''[ -x /srv/lab/hist.sh ] || exit 1
w=$(( ( 1$(date +%s%N | tail -c 4) % 3 + 1 ) * 25 ))
awk -v w=$w -v seed=$(date +%s%N | tail -c 6) 'BEGIN { srand(seed); for (i = 0; i < 12; i++) printf "t GET /x 200 %d\n", int(rand() * 2 * w); printf "t GET /x 200 %d\n", 6 * w; printf "t GET /x 200 %.1f\n", 6 * w - 0.5; printf "t GET /x 200 -\nt GET /x 504 n/a\n"; printf "t GET /x 200 %d.5\n", 7 * w + 3 }' > /tmp/.l2
awk -v w=$w '$NF ~ /^[0-9]+(\.[0-9]+)?$/ { b = int($NF / w); c[b]++; if (b > m) m = b; seen = 1 } END { if (seen) for (i = 0; i <= m; i++) printf "%d-%d %d\n", i * w, i * w + w - 1, c[i] + 0 }' /tmp/.l2 > /tmp/.le
timeout 5 /srv/lab/hist.sh /tmp/.l2 $w > /tmp/.lo 2>/dev/null; cmp -s /tmp/.lo /tmp/.le && [ "$(wc -l < /tmp/.le)" -ge 7 ]; r=$?; rm -f /tmp/.l2 /tmp/.le /tmp/.lo; exit $r'''),
      chk('숫자가 하나도 없으면 아무것도 출력하지 않는다',
          r'''[ -x /srv/lab/hist.sh ] || exit 1
printf 't GET /x 499 -\nt GET /y 499 n/a\n' > /tmp/.l3; timeout 5 /srv/lab/hist.sh /tmp/.l3 50 > /tmp/.lo 2>/dev/null; [ ! -s /tmp/.lo ]; r=$?; rm -f /tmp/.l3 /tmp/.lo; exit $r''')])
# 7
b.nt('이름이 정확히 맞는 server 블록 하나만 통째로 지우기',
     '`/srv/lab/dropsite.sh 파일 이름` 은 웹 서버 설정 파일에서 `server_name` 이 **그 이름과 정확히 같은** `server { ... }` 블록 하나를 **파일 안에서 직접** 지우는 도구입니다. 지울 때는 블록과 **바로 뒤의 빈 줄 한 줄**을 함께 지우고, 나머지 줄과 파일의 권한도 그대로 둡니다. 이런 스크립트를 만드세요(실행 권한 필요). 샘플은 `/srv/lab/sites.conf` 이고 지울 이름은 `old.example.com` 입니다.\n\n'
     '- 블록은 첫 칸에서 시작하는 `server {` 줄부터 첫 칸에서 닫는 `}` 줄까지입니다. 안쪽의 `location` 블록은 들여쓰기가 있는 `}` 로 닫힙니다.\n'
     '- 다른 블록에 그 이름이 주석이나 `proxy_pass` 에 나오거나, 이름이 비슷한 블록이 있어도 건드리면 안 됩니다. 이름이 설정 파일에 없으면 파일은 그대로 둡니다.',
     '블록이 끝나기 전에는 이 블록이 지울 대상인지 모르니, 블록을 모으는 동안 줄을 버퍼에 쌓아 두었다가 닫는 줄에서 결정하는 방법이 있습니다. 이름 비교는 부분 일치가 아니라 칸 단위로 하세요.',
     "cat > /srv/lab/dropsite.sh <<'EOF'\n#!/bin/sh\nawk -v name=\"$2\" '\ninb == 0 && $0 == \"server {\" { inb = 1; buf = \"\"; hit = 0 }\ninb { buf = buf $0 \"\\n\"; if ($1 == \"server_name\" && $2 == name \";\") hit = 1; if ($0 == \"}\") { inb = 0; if (hit) skip = 1; else printf \"%s\", buf }; next }\nskip && $0 == \"\" { skip = 0; next }\n{ skip = 0; print }' \"$1\" > \"$1.new\" && cat \"$1.new\" > \"$1\"\nrm -f \"$1.new\"\nEOF\nchmod +x /srv/lab/dropsite.sh\n/srv/lab/dropsite.sh /srv/lab/sites.conf old.example.com\ncat /srv/lab/sites.conf\n\n# 블록 안의 줄을 buf 에 쌓고, 닫는 } 에서 hit 이면 버리고 아니면 한꺼번에 출력한다. server_name 줄은 \"이름;\" 꼴이라 칸 비교로 정확히 맞는다. 지운 블록 뒤의 빈 줄은 skip 으로 한 줄만 버린다. 결과를 cat > 로 되돌려 같은 파일(권한 그대로)에 쓴다",
     SITES,
     [chk('샘플에서 old.example.com 블록과 뒤의 빈 줄만 사라졌다',
          r'''gensites 5 old.example.com /tmp/.s1 /tmp/.se; [ -x /srv/lab/dropsite.sh ] && timeout 5 /srv/lab/dropsite.sh /tmp/.s1 old.example.com >/dev/null 2>&1; cmp -s /tmp/.s1 /tmp/.se; r=$?; rm -f /tmp/.s1 /tmp/.se; exit $r'''),
      chk('다른 이름·다른 자리의 블록도 정확히 그것만 지운다 (같은 파일의 권한은 그대로)',
          r'''for s in 1 2 3; do t="old$(date +%s%N | tail -c 7).example.com"; gensites $s $t /tmp/.s1 /tmp/.se; chmod 640 /tmp/.s1; [ -x /srv/lab/dropsite.sh ] && timeout 5 /srv/lab/dropsite.sh /tmp/.s1 $t >/dev/null 2>&1; cmp -s /tmp/.s1 /tmp/.se && [ "$(stat -c %a /tmp/.s1)" = 640 ] || { rm -f /tmp/.s1 /tmp/.se; exit 1; }; done; rm -f /tmp/.s1 /tmp/.se'''),
      chk('이름이 없으면 파일을 건드리지 않는다',
          r'''gensites 2 old.example.com /tmp/.s1 /tmp/.se; cp /tmp/.s1 /tmp/.s0; [ -x /srv/lab/dropsite.sh ] && timeout 5 /srv/lab/dropsite.sh /tmp/.s1 nothere.example.com >/dev/null 2>&1; cmp -s /tmp/.s1 /tmp/.s0; r=$?; rm -f /tmp/.s1 /tmp/.se /tmp/.s0; exit $r''')])
b.Q[-1]['checks'] = [dict(c, cmd=SITES_GEN + '\n' + c['cmd']) for c in b.Q[-1]['checks']]
# 8
b.nt('파일마다 들여쓰기가 다른 목록에 같은 모양으로 항목 끼우기',
     '`/srv/lab/conf.d/` 의 `*.yml` 파일들에는 `- name: cache` 항목이 있습니다. 파일마다 (한 파일 안에서도 구역마다) 들여쓰기 칸 수가 다릅니다. **`- name: cache` 줄 바로 뒤에, 그 줄과 같은 들여쓰기로 `- name: cache2` 줄을 한 줄 끼워 넣으세요.** 한 번만 적용해야 하고(중복 금지), `- name: cache-old` 처럼 이름이 비슷한 항목은 건드리지 않습니다. 다른 줄은 그대로 둡니다.',
     '새 줄 앞의 공백 개수를 기존 줄에서 알아내야 합니다. 정규식 앞부분을 그룹으로 잡아 두었다가 바꿀 내용에서 다시 쓰는 방법이 있고, 여러 파일은 한 번에 직접 고칠 수 있습니다.',
     "sed -i -E 's/^( *)- name: cache$/&\\n\\1- name: cache2/' /srv/lab/conf.d/*.yml\ngrep -n 'cache' /srv/lab/conf.d/*.yml\n\n# ( *) 가 들여쓰기를 잡아 두고 \\1 로 새 줄 앞에 다시 붙인다. & 는 맞은 줄 전체, \\n 은 줄바꿈(GNU sed). 끝 $ 때문에 cache-old 는 안 걸린다. a 명령(a\\  - name: ...)은 들여쓰기를 한 가지로 고정해 구역마다 다른 칸 수를 못 맞춘다",
     CONF,
     [chk('모든 파일에서 cache 줄 바로 뒤에 같은 들여쓰기의 cache2 가 한 줄씩 생겼다',
          r'''for f in /var/lib/.lab/conf.orig/*.yml; do n=$(basename $f); perl -pe 's/^( *)- name: cache$/$&\n$1- name: cache2/' $f > /tmp/.ce.$n; cmp -s /tmp/.ce.$n /srv/lab/conf.d/$n || { rm -f /tmp/.ce.*; exit 1; }; done; rm -f /tmp/.ce.*; [ "$(ls /srv/lab/conf.d | wc -l)" = "$(ls /var/lib/.lab/conf.orig | wc -l)" ]'''),
      chk('이름이 비슷한 cache-old 와 나머지 줄은 그대로다',
          r'''for f in /var/lib/.lab/conf.orig/*.yml; do n=$(basename $f); [ "$(grep -c 'cache-old' $f)" = "$(grep -c 'cache-old' /srv/lab/conf.d/$n)" ] && [ "$(grep -vc 'cache2' /srv/lab/conf.d/$n)" = "$(wc -l < $f)" ] || exit 1; done''')])
# 9
b.choice('프로그램 뒤에 적은 변수 지정은 BEGIN 에서 보일까',
         'awk 로 `awk \'BEGIN { print "시작:", n } { print "줄:", n }\' n=5 data.txt` 를 실행했습니다. `data.txt` 에는 두 줄이 있습니다. 출력에 대해 맞는 설명은?',
         '`n=5` 가 쓰인 자리가 프로그램과 입력 파일 사이라는 점, 그 지정이 언제 실행되는지 생각해 보세요.',
         ['시작: 은 비어 있고, 줄: 부터 5 가 나온다', '시작: 5 로 나오고 줄: 도 모두 5 가 나온다', '시작: 5 로 나오지만 줄: 은 비어 있게 나온다', '잘못된 인자라서 오류가 나고 출력이 없다'], 0,
         '파일 이름 자리에 쓴 `변수=값` 은 awk 가 입력 파일을 하나씩 열다가 그 자리에 이르렀을 때 실행됩니다. BEGIN 은 어떤 입력보다 먼저 실행되므로 n 이 아직 비어 있고, data.txt 를 열기 직전에 n=5 가 실행되므로 줄: 에서는 5 가 나옵니다. BEGIN 에서도 쓰려면 프로그램 앞에 `-v n=5` 로 줍니다.')
# 10
b.fill('다음 줄 하나만 지우기', '설정 파일에서 `secret=` 로 시작하는 줄은 **남기고**, 그 **바로 다음 줄**(비밀값이 적힌 줄) 하나만 지우려고 합니다. 빈칸을 채우세요.', '`n` 은 다음 줄을 읽어 오는 명령입니다. 읽어 온 줄에 어떤 명령을 쓸지 생각해 보세요.',
       "sed '/^secret=/{ {0} }' conf.txt", ['n;d', 'd;n', 'N;d', 'n;p', 'p;d'], [0],
       '`n` 은 지금 줄을 (자동 출력으로) 내보내고 다음 줄을 읽어 옵니다. 그 줄에 `d` 를 하면 다음 줄만 지워집니다. `d;n` 은 d 가 먼저 매치된 줄 자신을 지우고 끝나 버리고, `N;d` 는 다음 줄을 붙인 뒤 둘 다 지웁니다. `n;p` 는 다음 줄이 두 번 나오고, `p;d` 는 아무것도 지우지 못합니다.')
# 11
b.order('따옴표 안 가짜 키를 피해 사용자별로 합산하는 awk 의 순서', '`key=value` 로그에서 사용자별 bytes 합계를 큰 순서로 보려고 합니다. `msg="user=lee bytes=9"` 처럼 따옴표 안에 가짜 키가 든 줄이 섞여 있고, 가짜 키에 속지 않아야 합니다. 처리하는 순서대로 놓으세요.', '줄마다 하는 일과 입력을 다 읽은 뒤에 하는 일을 나누어 생각해 보세요.',
        ['user 가 있고 bytes 가 숫자인 줄이면 user 별 합계 배열에 bytes 를 더한다', '입력을 다 읽은 뒤(END)에 합계 배열을 돌며 `사용자 합계` 를 출력한다', '그 출력을 합계 큰 순서로 정렬하는 sort 로 보낸다', '줄에서 큰따옴표로 묶인 부분을 지운다', '`user=` 와 `bytes=` 를 정규식으로 찾아 값만 잘라낸다'], [3, 4, 0, 1, 2],
        '먼저 따옴표로 묶인 부분을 지워야 msg 안의 가짜 키에 속지 않습니다. 그다음 진짜 키를 찾아 값을 자르고, 조건에 맞는 줄만 합계에 더합니다. 합계는 다 읽은 뒤(END)에야 확정되므로 그때 출력하고, 마지막에 sort 로 큰 순서로 정렬합니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/hotcore.sh', runs=['/srv/lab/hotcore.sh /srv/lab/stat_before.txt /srv/lab/stat_after.txt'], end='guest 는 user 안에 이미 들어 있어 더하면 두 번 센다. 전체 평균만 보면 한 코어가 꽉 찬 것을 놓친다', code=r'''
#!/bin/sh
awk '
$1 !~ /^cpu[0-9]+$/ { next }                                  # 코어 줄만 본다
NR == FNR { for (k = 2; k <= 9; k++) old[$1, k] = $k; next }  # 첫 파일의 값을 기억한다
{
  for (k = 2; k <= 9; k++) d[k] = $k - old[$1, k]             # 두 표본의 차이
  # d[2] user, d[3] nice, d[4] system, d[5] idle, d[6] iowait, d[7] irq, d[8] softirq, d[9] steal
  #[ busy(바쁜 시간의 합)와 total(여덟 칸 전체의 합)을 구한다
  #> 바쁜 시간은 user+nice+system+irq+softirq 이고, 전체는 여기에 idle·iowait·steal 을 더한 것이다
  #| busy = 0; total = 0
  busy = d[2] + d[3] + d[4] + d[7] + d[8]
  total = busy + d[5] + d[6] + d[9]
  #]
  #[ total 이 0 보다 크고 바쁜 비율이 90% 이상이면 코어 번호(substr($1, 4))를 출력한다
  #> 나누기 대신 곱해서 비교하면 0 으로 나누는 일이 없다. cpu 세 글자 뒤가 번호다
  if (total > 0 && busy * 100 >= 90 * total) print substr($1, 4)
  #]
}' "$1" "$2" | sort -n
'''),
    2: dict(file='/srv/lab/cronlint.sh', runs=['/srv/lab/cronlint.sh /srv/lab/cron_sample.txt'], code=r'''
#!/bin/sh
awk '
# 시간 칸 f 가 lo~hi 안의 올바른 표기면 1, 아니면 0
function ok(f, lo, hi,   n, part, i, p, step, r) {
  n = split(f, part, ",")                       # 쉼표 목록을 하나씩 본다
  for (i = 1; i <= n; i++) {
    p = part[i]; step = 0
    if (p ~ /\/[0-9]+$/) {                      # 간격 /n 을 떼어 낸다
      step = p; sub(/.*\//, "", step); sub(/\/[0-9]+$/, "", p)
      if (step + 0 < 1) return 0
    }
    if (p == "*") continue
    if (p ~ /^[0-9]+$/ && !step) {
      #[ 숫자 하나 p 가 lo~hi 를 벗어나면 0 을 돌려준다
      #> 분 60 이나 월 13 처럼 범위 밖의 숫자를 잡는 줄이다
      if (p + 0 < lo || p + 0 > hi) return 0
      #]
      continue
    }
    if (p ~ /^[0-9]+-[0-9]+$/) {
      split(p, r, "-")
      #[ 범위 r[1]-r[2] 가 lo~hi 를 벗어나거나 시작이 끝보다 크면 0 을 돌려준다
      #> 5-1 처럼 거꾸로 된 범위도 틀린 줄이다. + 0 을 붙여야 글자가 아니라 숫자로 비교한다
      if (r[1] + 0 < lo || r[2] + 0 > hi || r[1] + 0 > r[2] + 0) return 0
      #]
      continue
    }
    return 0
  }
  return n > 0
}
BEGIN { while ((getline line < "/etc/passwd") > 0) { split(line, a, ":"); user[a[1]] = 1 } }
/^[ \t]*(#|$)/ { next }                         # 빈 줄과 주석
/^[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*=/ { next } # 이름=값 줄
$1 ~ /^@/ {
  if ($1 !~ /^@(reboot|hourly|daily|weekly|monthly|yearly)$/ || NF < 3 || !($2 in user)) print NR
  next
}
{
  bad = (NF < 7 || !($6 in user))
  #[ 다섯 칸을 ok 로 검사해 하나라도 틀리면 bad = 1 로 한다 (분 0-59, 시 0-23, 일 1-31, 월 1-12, 요일 0-7)
  #> 한 칸을 검사하는 일을 함수로 빼 두었으니 칸마다 범위만 다르게 부르면 된다
  if (!ok($1, 0, 59) || !ok($2, 0, 23) || !ok($3, 1, 31) || !ok($4, 1, 12) || !ok($5, 0, 7)) bad = 1
  #]
  if (bad) print NR
}' "$1"
'''),
    3: dict(file='/srv/lab/usage.sh', runs=['/srv/lab/usage.sh /srv/lab/app.log'], end='gsub 가 줄을 바꾸면 awk 가 칸($1, $2 …)을 다시 나눈다. 값에 공백이 든 로그는 따옴표부터 처리하는 것이 순서다', code=r'''
#!/bin/sh
awk '{
  #[ 따옴표로 묶인 부분("...")을 줄에서 모두 지운다. 함수는 gsub(/정규식/, "")
  #> msg 안의 가짜 user= 와 bytes= 를 먼저 없애면, 남은 칸은 공백으로 나눠 읽어도 된다
  gsub(/"[^"]*"/, "")
  #]
  u = ""; v = ""
  for (i = 1; i <= NF; i++) {
    #[ $i 가 user= 로 시작하면 그 뒤를 u 에, bytes=숫자 꼴이면 그 뒤를 v 에 담는다 (substr)
    #> ^ 로 칸의 맨 앞을 고정하면 rx_bytes= 나 src_user= 는 걸리지 않는다. $ 까지 고정해 숫자만 받는다
    if ($i ~ /^user=./)          u = substr($i, 6)
    if ($i ~ /^bytes=[0-9]+$/)   v = substr($i, 7)
    #]
  }
  if (u != "" && v != "") sum[u] += v
}
END { for (u in sum) printf "%s %.0f\n", u, sum[u] }' "$1" | LC_ALL=C sort -k2,2nr -k1,1
'''),
    4: dict(file='/srv/lab/hist.sh', runs=['/srv/lab/hist.sh /srv/lab/latency.log 100'], code=r'''
#!/bin/sh
awk -v w="$2" '
$NF ~ /^[0-9]+(\.[0-9]+)?$/ {          # 마지막 칸이 숫자인 줄만
  #[ 이 값이 몇 번 구간인지 b 에 담는다. 값($NF)을 폭(w)으로 나누고 int() 로 소수점을 버린다
  #> 폭이 100 이면 0~99 는 0번, 100~199 는 1번 구간이다
  #| b = 0
  b = int($NF / w)
  #]
  c[b]++
  if (b > max) max = b
  seen = 1
}
END {
  if (!seen) exit
  for (i = 0; i <= max; i++) {
    #[ "시작-끝 개수" 를 출력한다. 시작은 i*w, 끝은 i*w+w-1, 개수는 c[i]+0
    #> 한 번도 안 나온 구간은 c[i] 가 비어 있다. + 0 을 하면 0 으로 나온다
    print i*w "-" (i*w + w - 1), c[i] + 0
    #]
  }
}' "$1"
'''),
    5: dict(file='/srv/lab/dropsite.sh', runs=['/srv/lab/dropsite.sh /srv/lab/sites.conf old.example.com', 'cat /srv/lab/sites.conf'], code=r'''
#!/bin/sh
awk -v name="$2" '
!inb && $0 == "server {" { inb = 1; buf = ""; hit = 0 }   # 블록 시작
inb {
  buf = buf $0 "\n"                                       # 줄을 바로 내보내지 않고 모아 둔다
  #[ 이 줄이 server_name 이고 이름이 정확히 name 이면 hit = 1 로 한다 (둘째 칸은 이름 뒤에 ; 가 붙어 있다)
  #> 칸끼리 == 로 비교하면 이름이 비슷한 블록이나 주석, proxy_pass 줄에 속지 않는다
  if ($1 == "server_name" && $2 == name ";") hit = 1
  #]
  if ($0 == "}") {                                        # 블록 끝: 여기서 버릴지 정한다
    inb = 0
    #[ hit 이면 모은 블록을 버리고 skip = 1, 아니면 printf "%s", buf 로 내보낸다
    #> 닫는 줄까지 와야 지울 블록인지 알 수 있다. skip 은 바로 뒤 빈 줄 한 줄을 지우는 표시다
    #| printf "%s", buf
    if (hit) skip = 1
    else printf "%s", buf
    #]
  }
  next
}
skip && $0 == "" { skip = 0; next }                       # 지운 블록 바로 뒤의 빈 줄
{ skip = 0; print }' "$1" > "$1.new" && cat "$1.new" > "$1"   # cat 으로 덮어써야 권한이 그대로다
rm -f "$1.new"
'''),
})

if __name__ == '__main__':
    preview(b)
