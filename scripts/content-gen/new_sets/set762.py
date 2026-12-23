import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 762: 단원 4(운영과 장애 대응)의 짝 실습. 이 단원에 최근 라운드의 짝 실습이 없어서, 얇은 주제를 직접 해 본다:
#   rsync(기존 터미널은 set 4 의 ssh 로 동기화 1개뿐, 퀴즈 없음), strace(퀴즈 428 뿐, 터미널은 729 의 ENOENT/EACCES 가려내기 1개), 장애 대응 흐름(여러 로그 맞춰 읽기, 재시작 전 증거 남기기).
# 비교한 기존 세트 (리눅스 terminal 875개 전체 + quiz, 형제 세트 641~766 제목):
#   4(rsync ssh 동기화 한 줄), 428(strace 옵션 퀴즈), 729(strace 로그에서 ENOENT·EACCES 중 진짜 막힌 파일), 516·577(삭제됐는데 열려 있는 파일 — 이 세트는 lsof 주제를 일부러 다시 하지 않음),
#   548(/proc/PID/fd·lsof 8080·ulimit·iostat·sar), 581·648·691·698·699·719(tar·체크섬·하드링크 스냅샷·백업 스크립트 — rsync 가 이미지에 없어 파일 명령으로 한 것들), 651·662(시각 구간 로그 자르기·시간대별 오류 수), 760(/proc/net/tcp·소켓), 290(재시작 전 로그 보기 퀴즈).
# 새 각도:
#   1) 끝 슬래시 없이 rsync -a 를 돌려 목적지 안에 같은 이름 폴더가 중첩된 사고를, 원본에 없는 파일은 살리고 숨김 파일까지 챙겨 파일 명령으로 바로잡기(581·691 은 백업 만들기, 여기는 동기화 사고 복구),
#   2) rsync -n --delete 미리보기에서 "지워지려는" 목록을 읽고 --exclude-from 목록을 써서 서버 전용 데이터만 지키기(루트 고정 패턴과 접미 일치 차이. 채점기는 rsync 규칙을 실제 rsync 3.2.7 과 맞춰 본 것),
#   3) rsync -i 의 11칸 변경 코드를 읽어 "내용이 진짜 바뀐 파일"과 권한·시간만 바뀐 파일을 가르기,
#   4) strace -p 기록의 마지막 줄(끝나지 않은 호출)과 fd 번호 재사용을 따라 "어디에서 멈췄나" 찾아 설정을 고치기(729 는 실패 줄을 읽는 쪽, 여기는 끝나지 않은 줄을 읽는 쪽),
#   5) strace -c 표 두 장(평소·지금)을 비교해 "느려진 호출" 가리기(가장 큰 값이 아니라 가장 많이 늘어난 값),
#   6) 표기가 다른 세 서비스 로그(오프셋 ISO, UTC, 연도 없는 syslog)를 맞춰 읽어 가장 먼저 ERROR 를 낸 서비스 찾기(651·662 는 한 로그 안의 구간·집계),
#   7) 응답 없는 서비스를 재시작하기 전에 /proc·ss 로 증거를 남긴 뒤 재시작(제거된 작업 파일 이름은 죽기 전에만 /proc 에 있어 나중에 손으로 쓸 수 없다).
# 샌드박스 한계: rsync·strace·lsof·fuser 가 이미지에 없다(실제 출력 형식은 rsync 3.2.7·strace 5.16 을 별도 컨테이너에서 실행해 옮김). 그래서 1·7 은 실제 파일·프로세스로, 2~5 는 실제 형식의 샘플 파일로 한다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 프로세스는 PID 파일로만 다룬다(pkill -f 는 ^perl 로 고정).

CLEAN = ("[ -f /srv/lab/svc/api.pid ] && kill -9 $(cat /srv/lab/svc/api.pid) 2>/dev/null; "
         "[ -f /srv/lab/svc/old.pid ] && kill -9 $(cat /srv/lab/svc/old.pid) 2>/dev/null; "
         "pkill -f '^perl /srv/lab/svc/' 2>/dev/null; sleep 0.3; "
         "rm -rf /srv/lab /var/lib/.lab /tmp/*.txt /tmp/.lab-*; mkdir -p /srv/lab /var/lib/.lab; ")

# ---------- 1 중첩된 동기화 사고
SET1 = CLEAN + r'''T=$(date +%s%N)
S=/srv/lab/site-src; W=/srv/lab/www
mkdir -p $S/css $S/js $S/img $W/css $W/uploads
echo "home-$T" > $S/index.html
echo "style-$T" > $S/css/site.css
echo "app-$T" > $S/js/app.js
echo "rules-$T" > $S/.htaccess
echo "logo-$T" > $S/img/logo.png
cp -a $S $W/site-src
echo "old-home" > $W/index.html
echo "old-rules" > $W/.htaccess
echo "old-style" > $W/css/site.css
echo "oldcss-$T" > $W/css/legacy.css
echo "photo-$T" > $W/uploads/u1.jpg
(cd $S && find . -type f | sort | xargs md5sum) > /var/lib/.lab/src.md5
'''

# ---------- 2 제외 목록
DRY = r'''sending incremental file list
deleting uploads/2026/11/img-0412.jpg
deleting uploads/2026/11/img-0413.jpg
deleting uploads/2026/11/
deleting uploads/2026/10/scan-77.pdf
deleting uploads/2026/10/
deleting uploads/2026/
deleting uploads/
deleting .env.local
deleting blog/uploads/old-banner.png
deleting blog/uploads/
deleting blog/.env.local
deleting blog/
deleting static/uploads-v1/legacy.css
deleting static/uploads-v1/
deleting static/.env.local.sample
deleting static/app.4f2a9c.js
deleting static/app.9be120.css
deleting old-build/js/main.js
deleting old-build/js/
deleting old-build/index.html
deleting old-build/
deleting cache/page-index.json
deleting cache/
index.html
static/
static/app.d41c8e.js
static/app.77aa10.css

sent 4,812 bytes  received 1,106 bytes  11,836.00 bytes/sec
total size is 1,953,408  speedup is 330.08 (DRY RUN)
'''
SET2 = CLEAN + "cat > /srv/lab/dryrun.txt <<'EOF'\n" + DRY + "EOF\nmd5sum /srv/lab/dryrun.txt > /var/lib/.lab/dry.md5\n"

# ---------- 3 itemize 코드
ITEM = r'''*deleting   conf/old-sync.conf
.d..t...... conf/
cL+++++++++ bin/latest -> run-2.sh
.f...p..... bin/run-2.sh
.f...p..... scripts/cleanup scratch.sh
>fcs....... conf/cache-settings.conf
.f..t...... conf/secrets.env
>fc........ conf/sources.list
>f+++++++++ conf/new cluster.conf
cd+++++++++ data/
.d..t...... data/reports/
>fcs....... data/reports/Q3 sales.csv
.f....og... data/reports/Q2 sales.csv
.f..t...... data/reports/cs-index.txt
>fc........ data/reports/stats.json
>f+++++++++ data/reports/Q4 sales.csv
.L..t...... docs/latest -> v3
>fcs....... docs/Release Notes.txt
'''
SET3 = CLEAN + "cat > /srv/lab/itemize.txt <<'EOF'\nsending incremental file list\n" + ITEM + "\nsent 1,904 bytes  received 411 bytes  4,630.00 bytes/sec\ntotal size is 88,214  speedup is 38.11 (DRY RUN)\nEOF\nmd5sum /srv/lab/itemize.txt > /var/lib/.lab/item.md5\n"

# ---------- 4 strace: 멈춘 연결
HANG = r'''strace: Process 4120 attached
10:41:05.190010 epoll_create1(EPOLL_CLOEXEC) = 3
10:41:05.190090 socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_IP) = 4
10:41:05.190150 bind(4, {sa_family=AF_INET, sin_port=htons(8080), sin_addr=inet_addr("0.0.0.0")}, 16) = 0
10:41:05.190210 listen(4, 511)          = 0
10:41:05.190500 openat(AT_FDCWD, "/var/log/api.log", O_WRONLY|O_CREAT|O_APPEND|O_CLOEXEC, 0644) = 5
10:41:05.190640 eventfd2(0, EFD_CLOEXEC|EFD_NONBLOCK) = 6
10:41:05.190800 openat(AT_FDCWD, "/srv/lab/app/state.db", O_RDWR|O_CLOEXEC) = 7
10:41:05.190950 openat(AT_FDCWD, "/srv/lab/app/tls.pem", O_RDONLY|O_CLOEXEC) = 8
10:41:05.201133 openat(AT_FDCWD, "/srv/lab/app/app.conf", O_RDONLY) = 9
10:41:05.201260 read(9, "# service endpoints\nlisten=0.0."..., 4096) = 134
10:41:05.201290 read(9, "", 4096)       = 0
10:41:05.201318 close(9)                = 0
10:41:05.201702 socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_IP) = 9
10:41:05.201755 connect(9, {sa_family=AF_INET, sin_port=htons(6379), sin_addr=inet_addr("192.0.2.20")}, 16) = -1 EINPROGRESS (Operation now in progress)
10:41:05.202011 poll([{fd=9, events=POLLOUT}], 1, 30000) = 1 ([{fd=9, revents=POLLOUT}])
10:41:05.202090 getsockopt(9, SOL_SOCKET, SO_ERROR, [0], [4]) = 0
10:41:05.202300 write(9, "PING\r\n", 6)  = 6
10:41:05.203100 read(9, "+PONG\r\n", 4096) = 7
10:41:05.203410 close(9)                = 0
10:41:05.203900 socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_IP) = 9
10:41:05.203960 connect(9, {sa_family=AF_INET, sin_port=htons(5672), sin_addr=inet_addr("192.0.2.31")}, 16) = -1 EINPROGRESS (Operation now in progress)
10:41:05.204420 poll([{fd=9, events=POLLOUT}], 1, 30000) = 1 ([{fd=9, revents=POLLOUT}])
10:41:05.204500 getsockopt(9, SOL_SOCKET, SO_ERROR, [0], [4]) = 0
10:41:05.204690 write(9, "AMQP\0\0\t\1", 8) = 8
10:41:05.206000 read(9, "\1\0\0\0\0\1\0\0\n\0\n\0\t\0\0\1\0", 4096) = 21
10:41:05.206350 close(9)                = 0
10:41:06.050011 socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_IP) = 9
10:41:06.050080 connect(9, {sa_family=AF_INET, sin_port=htons(5433), sin_addr=inet_addr("192.0.2.47")}, 16) = -1 EINPROGRESS (Operation now in progress)
10:41:06.051900 poll([{fd=9, events=POLLOUT}], 1, 30000) = 1 ([{fd=9, revents=POLLOUT}])
10:41:06.051980 getsockopt(9, SOL_SOCKET, SO_ERROR, [0], [4]) = 0
10:41:06.052200 write(9, "\0\0\0\10\4\322\26/", 8) = 8
10:41:06.053400 read(9, "N", 1)         = 1
10:41:06.053520 close(9)                = 0
10:41:06.054100 write(1, "pools ready: cache queue report\n", 32) = 32
10:41:07.118120 socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_IP) = 9
10:41:07.118302 connect(9, {sa_family=AF_INET, sin_port=htons(5432), sin_addr=inet_addr("192.0.2.47")}, 16) = -1 EINPROGRESS (Operation now in progress)
10:41:07.118455 poll([{fd=9, events=POLLOUT}], 1, 60000 <detached ...>
'''
HANG_CONF = r'''# service endpoints
listen=0.0.0.0:8080
cache=192.0.2.20:6379
queue=192.0.2.31:5672
db_main=192.0.2.47:5432
db_report=192.0.2.47:5433
'''
SET4 = CLEAN + ("mkdir -p /srv/lab/trace /srv/lab/app\ncat > /srv/lab/trace/hang.strace <<'EOF'\n" + HANG + "EOF\n"
                "cat > /srv/lab/app/app.conf <<'EOF'\n" + HANG_CONF + "EOF\nmd5sum /srv/lab/trace/hang.strace > /var/lib/.lab/hang.md5\n")

# ---------- 5 strace -c 두 장
SET5 = CLEAN + r'''mkdir -p /srv/lab/trace
mk() { sort -k2,2nr | awk '{n[NR]=$1; s[NR]=$2; c[NR]=$3; e[NR]=$4; tot+=$2; tc+=$3; te+=$4}
  END { print "% time     seconds  usecs/call     calls    errors syscall";
        print "------ ----------- ----------- --------- --------- ----------------";
        for (i = 1; i <= NR; i++) printf "%6.2f %11.6f %11d %9d %9s %s\n", s[i]*100/tot, s[i], s[i]*1000000/c[i], c[i], (e[i] > 0 ? e[i] : ""), n[i];
        print "------ ----------- ----------- --------- --------- ----------------";
        printf "100.00 %11.6f %11s %9d %9d total\n", tot, "", tc, te }'; }
mk > /srv/lab/trace/normal.txt <<'EOF'
epoll_wait 8.214 61200 0
futex 2.103 18400 310
write 0.842 52000 0
read 0.611 48000 120
fdatasync 0.305 900 0
openat 0.190 9300 2210
fsync 0.118 400 0
sendto 0.097 11000 0
recvfrom 0.081 10800 40
close 0.040 9100 0
mmap 0.015 600 0
newfstatat 0.012 9400 2100
connect 0.011 120 0
clock_gettime 0.004 31000 0
EOF
mk > /srv/lab/trace/slow.txt <<'EOF'
epoll_wait 8.307 59800 0
fsync 4.866 405 0
futex 2.704 21900 450
write 1.071 52500 0
read 0.598 47000 118
fdatasync 0.322 910 0
openat 0.201 9400 2230
sendto 0.101 11200 0
recvfrom 0.083 10900 41
close 0.041 9200 0
mmap 0.015 610 0
newfstatat 0.012 9500 2120
connect 0.011 125 0
clock_gettime 0.004 31500 0
EOF
(cd /srv/lab/trace && md5sum normal.txt slow.txt) > /var/lib/.lab/trace.md5
'''

# ---------- 6 표기가 다른 세 로그
SET6 = CLEAN + r'''mkdir -p /srv/lab/logs
cat > /srv/lab/logs/lb.log <<'EOF'
Nov 26 10:11:40 lb1 haproxy[311]: INFO  backend web: 3 servers up, errors=0
Nov 26 10:12:11 lb1 haproxy[311]: WARN  slow response 1204ms from 192.0.2.61
Nov 26 10:14:09 lb1 haproxy[311]: WARN  retrying request to 192.0.2.61
Nov 26 10:14:52 lb1 haproxy[311]: ERROR backend web: no server available (503 x 14)
Nov 26 10:15:20 lb1 haproxy[311]: ERROR backend web: no server available (503 x 211)
EOF
cat > /srv/lab/logs/app.log <<'EOF'
2026-11-26T10:12:03+09:00 api[4120] INFO  request ok path=/orders errors=0
2026-11-26T10:13:12+09:00 api[4120] WARN  db latency 840ms
2026-11-26T10:13:40+09:00 api[4120] ERROR schema check failed: column order_total missing
2026-11-26T10:14:58+09:00 api[4120] ERROR could not get connection from pool
EOF
cat > /srv/lab/logs/db.log <<'EOF'
2026-11-26 01:09:02 UTC [Note] checkpoint complete, error_count=0
2026-11-26 01:13:55 UTC [Warning] slow query 6.1s
2026-11-26 01:14:20 UTC [ERROR] too many connections (max 200)
2026-11-26 01:14:21 UTC [ERROR] too many connections (max 200)
EOF
touch -d '2026-11-26 01:30:00' /srv/lab/logs/db.log; touch -d '2026-11-26 01:40:00' /srv/lab/logs/lb.log; touch -d '2026-11-26 01:20:00' /srv/lab/logs/app.log
(cd /srv/lab/logs && md5sum lb.log app.log db.log) > /var/lib/.lab/logs.md5
'''

# ---------- 7 재시작 전 증거
API_PL = r'''use strict; use IO::Socket::INET;
my $b = $ENV{BUILD_ID} || 0;
my $s = IO::Socket::INET->new(Listen => 5, LocalAddr => '127.0.0.1', LocalPort => 18080, ReuseAddr => 1) or die "listen: $!";
my $f = "/srv/lab/svc/work-$b.tmp";
open(my $w, '>', $f) or die; print $w "x"; $w->flush; unlink $f;
sleep 1 while 1;
'''
START_SH = '''#!/bin/sh
cd /srv/lab/svc
BUILD_ID=$(date +%s%N) setsid perl /srv/lab/svc/api.pl </dev/null >>/srv/lab/svc/api.log 2>&1 &
echo $! > /srv/lab/svc/api.pid
'''
SET7 = CLEAN + ("mkdir -p /srv/lab/svc\ncat > /srv/lab/svc/api.pl <<'EOF'\n" + API_PL + "EOF\ncat > /srv/lab/svc/start.sh <<'EOF'\n" + START_SH + "EOF\n"
                r'''T=$(date +%s%N)
printf 'work-%s.tmp' $T | md5sum | cut -d' ' -f1 > /var/lib/.lab/work.md5
BUILD_ID=$T setsid perl /srv/lab/svc/api.pl </dev/null >>/srv/lab/svc/api.log 2>&1 &
echo $! > /srv/lab/svc/old.pid; cp /srv/lab/svc/old.pid /srv/lab/svc/api.pid
i=0; while [ $i -lt 50 ]; do ls -l /proc/$(cat /srv/lab/svc/old.pid)/fd 2>/dev/null | grep -q deleted && ss -ltn 2>/dev/null | grep -q ':18080' && break; sleep 0.1; i=$((i+1)); done
''')

# ---------- 채점용 perl (제외 목록 매처): 체크 안에서 만들고 지운다
MATCH_PL = r'''
my ($plist, $dry) = @ARGV;
open(my $pf, '<', $plist) or exit 3;
my @pat;
while (my $l = <$pf>) { chomp $l; $l =~ s/\r$//; next if $l eq '' || $l =~ /^[#;]/; $l =~ s/^- //; next if $l =~ /^[+!]/; push @pat, $l; }
exit 4 unless @pat;
sub g2r { my $p = shift; my $r = ''; my $i = 0;
  while ($i < length $p) { my $c = substr($p, $i, 1);
    if ($c eq '*') { if (substr($p, $i, 2) eq '**') { $r .= '.*'; $i += 2; next } $r .= '[^/]*' }
    elsif ($c eq '?') { $r .= '[^/]' } else { $r .= quotemeta($c) } $i++ }
  return $r }
my @rules;
for my $p (@pat) { my $dironly = ($p =~ s{/$}{}) ? 1 : 0; my $anch = ($p =~ s{^/}{}) ? 1 : 0;
  my $full = ($p =~ m{/} || $p =~ /\*\*/) ? 1 : 0; my $re = g2r($p);
  push @rules, { d => $dironly, a => $anch, f => $full, re => $re } }
sub excl { my ($path) = @_; my @c = split m{/}, $path;
  for my $k (1 .. @c) { my $pre = join('/', @c[0 .. $k - 1]); my $isdir = $k < @c ? 1 : 0;
    for my $r (@rules) { next if $r->{d} && !$isdir;
      my $re = $r->{re};
      my $m = $r->{a} ? ($pre =~ /^$re$/) : $r->{f} ? ($pre =~ /(^|\/)$re$/) : ($c[$k - 1] =~ /^$re$/);
      return 1 if $m } }
  return 0 }
open(my $df, '<', $dry) or exit 5; my $bad = 0; my $n = 0;
while (my $l = <$df>) { chomp $l; next unless $l =~ /^deleting (.+)$/; my $p = $1; next if $p =~ m{/$}; $n++;
  my $want = ($p =~ m{^uploads/} || $p eq '.env.local') ? 1 : 0;
  $bad++ if excl($p) != $want }
exit($bad == 0 && $n > 0 ? 0 : 1);
'''

b = SetBuilder(762, '운영 현장 손연습: rsync 동기화 사고와 미리보기, strace 로그로 멈춤·지연 읽기, 시각이 다른 로그 맞추기, 재시작 전 증거 남기기',
               '장애 대응 현장에서 자주 만나는 상황을 직접 해 봅니다. 끝 슬래시 한 글자 때문에 생긴 동기화 사고를 바로잡고, rsync 미리보기에서 지워질 파일을 읽어 지킬 것만 골라내고, 변경 코드를 읽어 진짜 바뀐 파일을 찾습니다. strace 기록에서 어디서 멈췄는지와 무엇이 느려졌는지를 읽고, 표기가 서로 다른 세 로그를 맞춰 먼저 오류를 낸 서비스를 찾고, 재시작하기 전에 현재 상태를 증거로 남깁니다.',
               'linux', '리눅스', 4, 90, '🚑',
               [{"title": "rsync(1)", "url": "https://download.samba.org/pub/rsync/rsync.1"},
                {"title": "strace(1)", "url": "https://man7.org/linux/man-pages/man1/strace.1.html"},
                {"title": "proc(5)", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}], 762)

# 1
b.nt('동기화했는데 사이트가 그대로이고 폴더 안에 같은 이름 폴더가 생겼다',
     '릴리스 폴더 `/srv/lab/site-src` 를 운영 폴더 `/srv/lab/www` 로 `rsync -a /srv/lab/site-src /srv/lab/www` 라고 동기화했더니, 사이트는 옛 모습 그대로이고 `/srv/lab/www/site-src/` 라는 폴더만 새로 생겼습니다. (이 환경에는 rsync 가 없으니 파일 명령으로 바로잡으세요.)\n\n`/srv/lab/www` 바로 아래에서 원본의 **모든 파일(숨김 파일 포함)** 이 원본과 같은 내용이 되게 하고, 안쪽 `site-src` 폴더는 남기지 마세요. 원본에 없는 운영 파일(`uploads` 등)은 **지우지 마세요**. 원본 폴더도 그대로 두세요.',
     '원본 폴더의 이름이 아니라 **내용**을 목적지에 얹는 복사 방법이 있습니다. 숨김 파일이 빠지기 쉬운 글롭(`*`)을 쓰는 방법과, 이미 있는 폴더를 덮어쓰지 못하는 이동 방법은 조심하세요.',
     "cp -a /srv/lab/site-src/. /srv/lab/www/\nrm -rf /srv/lab/www/site-src\nls -la /srv/lab/www\n\n# cp -a 원본/. 대상/ 는 폴더 안의 내용(숨김 파일 포함)을 덮어 얹는다. rsync 의 원본 뒤 슬래시(원본/)와 같은 뜻이다. 원본에 없는 uploads 는 건드리지 않는다",
     SET1, [chk('원본의 모든 파일이 운영 폴더 바로 아래에 같은 내용으로 있다',
                'cd /srv/lab/site-src && find . -type f > /tmp/.lab-l; bad=; while read f; do [ -f "/srv/lab/www/$f" ] && [ ! -L "/srv/lab/www/$f" ] && cmp -s "$f" "/srv/lab/www/$f" || bad=1; done < /tmp/.lab-l; rm -f /tmp/.lab-l; [ -z "$bad" ] && [ -s /srv/lab/www/.htaccess ]'),
            chk('안쪽에 중첩된 폴더가 남지 않았다', '[ ! -e /srv/lab/www/site-src ]'),
            chk('원본에 없는 운영 파일은 그대로다', 'T=$(sed "s/^home-//" /srv/lab/site-src/index.html); [ "$(cat /srv/lab/www/uploads/u1.jpg 2>/dev/null)" = "photo-$T" ] && [ "$(cat /srv/lab/www/css/legacy.css 2>/dev/null)" = "oldcss-$T" ]'),
            chk('원본 폴더는 바뀌지 않았다', 'cd /srv/lab/site-src && find . -type f | sort > /tmp/.lab-s; n=$(wc -l < /tmp/.lab-s); rm -f /tmp/.lab-s; [ "$n" -eq 5 ] && md5sum -c --quiet /var/lib/.lab/src.md5 >/dev/null 2>&1')])
# 2
b.nt('--delete 미리보기에서 서버 전용 데이터만 지키는 제외 목록',
     '릴리스를 운영 서버에 `rsync -a --delete 릴리스/ 서버:/var/www/site/` 로 올리기 전에 `rsync -avn --delete 릴리스/ 서버:/var/www/site/`(미리보기)로 돌린 결과가 `/srv/lab/dryrun.txt` 에 있습니다. 이 환경에는 rsync 가 없고 결과가 파일에 있습니다. `deleting` 줄은 "원본에 없어서 서버에서 지워질 것"입니다.\n\n그중 **사이트 루트 바로 아래의 `uploads` 폴더**와 **루트 바로 아래의 `.env.local` 파일**은 운영 서버에서만 만들어지는 데이터라 지켜야 하고, 나머지 삭제(옛 빌드 결과 등)는 정상이라 **그대로 지워져야** 합니다.\n\n`--exclude-from=` 에 넘길 목록 파일 `/srv/lab/protect.list` 를 만드세요. 한 줄에 패턴 하나입니다. 범위가 넓으면 지워져야 할 것까지 남고, 좁으면 지키려는 것이 지워집니다.',
     '미리보기 목록에는 이름이 비슷한 폴더와 다른 깊이의 같은 이름이 섞여 있습니다. rsync 패턴은 앞에 슬래시를 붙이느냐에 따라 "어디서부터 일치시키는지"가 달라집니다.',
     "printf '/uploads/\\n/.env.local\\n' > /srv/lab/protect.list\ncat /srv/lab/protect.list\n\n# 패턴 규칙: 앞의 / 는 전송 루트에 고정, 끝의 / 는 폴더만, 슬래시가 없으면 어느 깊이의 같은 이름에든 일치한다. 그래서 앞 / 가 없으면 blog/uploads, blog/.env.local 까지 남는다. 실제 실행은 rsync -a --delete --exclude-from=/srv/lab/protect.list 릴리스/ 서버:/var/www/site/",
     SET2, [chk('미리보기 파일은 그대로다', 'md5sum -c --quiet /var/lib/.lab/dry.md5 >/dev/null 2>&1'),
            chk('목록 파일에 패턴이 있다', 'grep -Eqv "^[[:space:]]*($|#|;)" /srv/lab/protect.list 2>/dev/null'),
            chk('지켜야 할 파일은 모두 지켜지고 지워져야 할 파일은 하나도 막지 않는다',
                "cat > /tmp/.lab-m.pl <<'EOF'" + MATCH_PL + "EOF\nperl /tmp/.lab-m.pl /srv/lab/protect.list /srv/lab/dryrun.txt; r=$?; rm -f /tmp/.lab-m.pl; [ $r = 0 ]")])
# 3
b.nt('변경 코드에서 내용이 진짜 바뀐 파일만 모으기',
     '동기화 전에 `rsync -avnic --delete 원본/ 대상/` 로 점검한 결과가 `/srv/lab/itemize.txt` 에 있습니다. 이 환경에는 rsync 가 없고 결과가 파일에 있습니다. 각 줄 앞의 11칸이 "무엇이 다른지"를 알려 주는 코드이고, 한 칸 띄고 파일 이름이 나옵니다(이름에 공백이 든 파일도 있습니다).\n\n11칸의 뜻(앞에서부터): 1 전송 방향·삭제 표시(`>` 받음, `.` 전송 없음, `c` 새로 만듦, `*` 메시지), 2 종류(`f` 파일, `d` 폴더, `L` 링크), 3 체크섬, 4 크기, 5 수정 시각, 6 권한, 7 소유자, 8 그룹, 9 (예비), 10 ACL, 11 확장 속성. 3~11칸은 다르면 그 글자가, 같으면 `.` 이, 새로 만들 때는 `+` 가 찍힙니다.\n\n이미 있던 **일반 파일 중 내용이 달라진 것**만 골라 경로를 `/tmp/changed.txt` 에 한 줄에 하나씩 저장하세요. 새로 생긴 파일·지워질 파일·폴더·심볼릭 링크, 그리고 권한이나 시각만 다른 파일은 빼야 합니다.',
     '"내용이 다르다"는 말이 11칸 중 어느 칸들로 드러나는지 생각해 보세요. 파일 이름에 같은 글자가 들어 있어도 속지 말고 칸 위치로 보고, 공백이 든 이름은 칸 위치로 잘라야 안전합니다.',
     "grep -E '^[>.]f(c|.s)' /srv/lab/itemize.txt | grep -v '+++' | cut -c13- > /tmp/changed.txt\ncat /tmp/changed.txt\n\n# 3번째 칸 c = 체크섬이 다름, 4번째 칸 s = 크기가 다름(둘 중 하나면 내용이 다르다). t 는 시각만, p 는 권한만, o·g 는 소유자·그룹만 다르다. +++++++++ 는 새 파일, cL 은 새 링크, *deleting 은 삭제 예정",
     SET3, [chk('내용이 달라진 파일 경로가 모두, 그것만 들어 있다',
                r'''awk '/^[>.]f[c.][s.]/ { if (substr($0,3,1) == "c" || substr($0,4,1) == "s") print substr($0, 13) }' /srv/lab/itemize.txt | sort > /tmp/.lab-exp; sort /tmp/changed.txt 2>/dev/null > /tmp/.lab-got; cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; [ $r = 0 ]'''),
            chk('결과 파일에 빈 줄이나 중복이 없다', '[ -s /tmp/changed.txt ] && ! grep -q "^[[:space:]]*$" /tmp/changed.txt && [ "$(sort /tmp/changed.txt | uniq -d | wc -l)" -eq 0 ]'),
            chk('점검 기록 파일은 그대로다', 'md5sum -c --quiet /var/lib/.lab/item.md5 >/dev/null 2>&1')])
# 4
b.nt('응답 없는 api: strace 기록의 마지막 줄이 가리키는 서버',
     'api 프로세스가 응답 없이 멈춰 있어서 다른 서버에서 `strace -tt -p` 로 떠 둔 기록이 `/srv/lab/trace/hang.strace` 에 있습니다(이 환경에는 strace 가 없습니다). 이 프로세스가 **지금 어디에서 기다리고 있는지** 읽으세요.\n\n`/srv/lab/app/app.conf` 에서 **막혀 있는 연결의 대상** 한 줄만 예비 서버 `192.0.2.48` 로 바꾸세요(포트는 그대로). 다른 줄은 그대로 두어야 합니다.',
     '끝까지 결과가 찍히지 않은 마지막 줄이 "지금 하고 있는 일"입니다. 그 줄의 번호(fd)가 어떤 소켓인지는 같은 번호를 마지막으로 만든 줄로 거슬러 올라가 보세요. 파일 번호는 닫히면 다시 쓰입니다.',
     "tail -3 /srv/lab/trace/hang.strace\ngrep -n 'connect(9' /srv/lab/trace/hang.strace | tail -1\nsed -i 's/^db_main=192.0.2.47:5432$/db_main=192.0.2.48:5432/' /srv/lab/app/app.conf\ncat /srv/lab/app/app.conf\n\n# 마지막 줄 poll(fd=9 ...) 는 끝나지 않았다. fd 9 는 close 후 다시 쓰여서, 마지막 connect(9 ...) 인 192.0.2.47:5432 가 막힌 곳이다. 같은 IP 의 5433(report)은 앞에서 이미 정상 처리됐으므로 바꾸면 안 된다",
     SET4, [chk('막힌 연결의 대상이 예비 서버로 바뀌었다', 'grep -qx "db_main=192.0.2.48:5432" /srv/lab/app/app.conf'),
            chk('다른 줄은 그대로다', 'printf "# service endpoints\\nlisten=0.0.0.0:8080\\ncache=192.0.2.20:6379\\nqueue=192.0.2.31:5672\\ndb_main=192.0.2.48:5432\\ndb_report=192.0.2.47:5433\\n" | cmp -s - /srv/lab/app/app.conf'),
            chk('strace 기록은 그대로다', 'md5sum -c --quiet /var/lib/.lab/hang.md5 >/dev/null 2>&1')])
# 5
b.nt('요청이 느려졌다: 평소와 지금의 strace -c 표 비교',
     '같은 api 서버에서 평소(`/srv/lab/trace/normal.txt`)와 요청이 느려진 지금(`/srv/lab/trace/slow.txt`) 각각 같은 시간 동안 `strace -c -w -f` 로 받은 요약표가 있습니다. `-c` 는 시스템 콜별 요약표를 만들고, `-w` 를 붙이면 `seconds` 가 CPU 시간이 아니라 그 호출 안에서 **실제로 기다린 시간(벽시계)** 의 합계가 됩니다. 이 환경에는 strace 가 없고 결과가 파일에 있습니다.\n\n두 표를 비교해 **느려진 원인으로 볼 시스템 콜 이름 하나**를 `/tmp/slow_syscall.txt` 에 저장하세요.',
     '지금 표에서 가장 큰 값은 평소에도 컸던 값일 수 있습니다. 두 표에서 같은 줄끼리 짝지어 무엇이 얼마나 달라졌는지 보세요.',
     "awk 'FNR>2 && $NF!=\"total\" && NF>=5 {print FILENAME, $2, $NF}' /srv/lab/trace/normal.txt /srv/lab/trace/slow.txt | sort -k3 | head -40\n# 짝지어 차이를 구한다\nawk 'FNR>2 && $NF!=\"total\" && $1 !~ /^-/ { if (FILENAME ~ /normal/) a[$NF]=$2; else d[$NF]=$2-a[$NF] } END { for (k in d) print d[k], k }' /srv/lab/trace/normal.txt /srv/lab/trace/slow.txt | sort -nr | head -3\necho fsync > /tmp/slow_syscall.txt\n\n# epoll_wait 는 평소에도 가장 크다(요청이 없을 때 기다리는 시간). 늘어난 양이 가장 큰 호출이 느려진 호출이다",
     SET5, [chk('느려진 시스템 콜 이름이 맞다',
                'awk \'FNR>2 && $NF != "total" && $1 !~ /^-/ { if (FILENAME ~ /normal/) a[$NF] = $2; else d[$NF] = $2 - a[$NF] } END { m = -1e9; for (k in d) if (d[k] > m) { m = d[k]; w = k } print w }\' /srv/lab/trace/normal.txt /srv/lab/trace/slow.txt > /tmp/.lab-exp; [ "$(tr -d "[:space:]" < /tmp/slow_syscall.txt 2>/dev/null)" = "$(cat /tmp/.lab-exp)" ]; r=$?; rm -f /tmp/.lab-exp; [ $r = 0 ]'),
            chk('표 파일은 그대로다', 'cd /srv/lab/trace && md5sum -c --quiet /var/lib/.lab/trace.md5 >/dev/null 2>&1')])
# 6
b.nt('시각 표기가 제각각인 세 로그에서 가장 먼저 ERROR 를 낸 서비스',
     '장애 시각 전후의 로그 세 개가 `/srv/lab/logs/` 에 있습니다(`lb.log`, `app.log`, `db.log`). 시각 표기가 서로 다릅니다. 파일을 열어 읽으세요. `lb.log` 의 시각은 **서울(UTC+9) 현지 시각**입니다. 로그 안의 `ERROR` 는 대문자 수준 표시이고, `errors=0` 같은 문구는 오류가 아닙니다.\n\n가장 먼저 `ERROR` 를 남긴 서비스의 이름(`lb`, `app`, `db` 중 하나)과, 그 줄의 시각을 **UTC** 로 바꾼 `HH:MM:SS` 를 공백으로 이어 한 줄로 `/tmp/first_error.txt` 에 저장하세요. (예: `lb 02:31:07`)',
     '글자로 정렬하면 표기 방식 때문에 틀립니다. 시각을 같은 기준(UTC 초)으로 바꿔 비교해야 하고, `date` 에 시각 문자열을 먹여 볼 수 있습니다. 파일 수정 시각은 단서가 되지 않습니다.',
     "grep -w ERROR /srv/lab/logs/*.log | head\ndate -u -d '2026-11-26T10:13:40+09:00' +%T       # app: 01:13:40\ndate -u -d '2026-11-26 01:14:20 UTC' +%T         # db: 01:14:20\ndate -u -d 'Nov 26 10:14:52 +0900' +%T      # lb: 01:14:52\necho 'app 01:13:40' > /tmp/first_error.txt\n\n# 모두 UTC 로 맞추면 app 01:13:40 < db 01:14:20 < lb 01:14:52. 글자 순으로 정렬하면 db 가 앞서 보인다",
     SET6, [chk('서비스 이름과 UTC 시각이 한 줄로 맞게 적혀 있다',
                '[ "$(grep -c "" /tmp/first_error.txt 2>/dev/null)" = 1 ] || exit 1; cd /srv/lab/logs; a=$(grep -m1 -w ERROR app.log | cut -d" " -f1); d=$(grep -m1 -w ERROR db.log | cut -d" " -f1-3); l=$(grep -m1 -w ERROR lb.log | cut -d" " -f1-3); printf "%s app\\n%s db\\n%s lb\\n" "$(date -u -d "$a" +%s)" "$(date -u -d "$d" +%s)" "$(date -u -d "$(echo $l | cut -d" " -f1-2) 2026 $(echo $l | cut -d" " -f3) +0900" +%s)" | sort -n | head -n 1 > /tmp/.lab-w; e=$(cut -d" " -f1 /tmp/.lab-w); n=$(cut -d" " -f2 /tmp/.lab-w); rm -f /tmp/.lab-w; want="$n $(date -u -d @$e +%T)"; [ "$(tr -s "[:space:]" " " < /tmp/first_error.txt 2>/dev/null | sed "s/^ //; s/ $//")" = "$want" ]'),
            chk('로그 파일은 그대로다', 'cd /srv/lab/logs && md5sum -c --quiet /var/lib/.lab/logs.md5 >/dev/null 2>&1')])
# 7
b.nt('응답 없는 서비스를 재시작하기 전에 증거 남기기',
     '`/srv/lab/svc/api.pl` 이 응답 없이 멈춰 있습니다(PID 는 `/srv/lab/svc/api.pid`, 포트 18080). 재시작하면 지금 상태가 사라지므로, **재시작하기 전에** `/srv/lab/evidence/` 폴더(없으면 만드세요)에 아래 세 가지를 파일로 남기세요(파일 이름은 자유).\n\n- 그 프로세스의 상태 정보(`/proc/PID/status` 처럼 State 줄이 보이는 것)\n- 그 프로세스가 열고 있는 파일의 이름(경로) 목록\n- 18080 포트를 듣고 있는 소켓 정보(어느 프로세스가 듣는지 보이게)\n\n그다음 서비스를 재시작하세요: 옛 프로세스를 끝내고 `sh /srv/lab/svc/start.sh` 로 새로 띄웁니다.',
     '프로세스의 상태와 열린 파일은 `/proc/PID/` 아래에 있고, 소켓 목록 명령에는 프로세스 이름·PID 를 함께 보여 주는 옵션이 있습니다. 새로 띄우기 전에 옛 프로세스가 포트를 놓아야 합니다.',
     "P=$(cat /srv/lab/svc/api.pid)\nmkdir -p /srv/lab/evidence\ncat /proc/$P/status > /srv/lab/evidence/status.txt\nls -l /proc/$P/fd > /srv/lab/evidence/fd.txt\nss -ltnp > /srv/lab/evidence/ss.txt\nkill $P\nsleep 1\nsh /srv/lab/svc/start.sh\nsleep 1\nss -ltnp | grep 18080\n\n# fd.txt 에는 이미 지워진 작업 파일이 (deleted) 로 보인다. 재시작하면 이 단서가 사라진다. 포트가 아직 잡혀 있으면 새 프로세스는 Address already in use 로 죽는다",
     SET7, [chk('프로세스 상태 기록이 있다', 'OLD=$(cat /srv/lab/svc/old.pid); find /srv/lab/evidence -type f -exec cat {} + > /tmp/.lab-ev 2>/dev/null; grep -Eq "^Pid:[[:space:]]+$OLD\\$|^$OLD \\(perl\\)|(^|[[:space:]])$OLD[[:space:]].*perl" /tmp/.lab-ev; r=$?; rm -f /tmp/.lab-ev; [ $r = 0 ]'),
            chk('옛 프로세스가 열고 있던 파일 목록이 있다', 'find /srv/lab/evidence -type f -exec cat {} + > /tmp/.lab-ev 2>/dev/null; ok=1; for n in $(grep -o "work-[0-9]*[.]tmp" /tmp/.lab-ev | sort -u); do [ "$(printf %s "$n" | md5sum | cut -d" " -f1)" = "$(cat /var/lib/.lab/work.md5)" ] && ok=0; done; rm -f /tmp/.lab-ev; [ $ok = 0 ]'),
            chk('18080 을 듣던 옛 프로세스를 가리키는 소켓 기록이 있다', 'OLD=$(cat /srv/lab/svc/old.pid); find /srv/lab/evidence -type f -exec cat {} + > /tmp/.lab-ev 2>/dev/null; grep -Eq "LISTEN.*:18080.*pid=$OLD," /tmp/.lab-ev; r=$?; rm -f /tmp/.lab-ev; [ $r = 0 ]'),
            chk('옛 프로세스는 끝났고 새 프로세스가 같은 포트를 듣는다', 'OLD=$(cat /srv/lab/svc/old.pid); if [ -d /proc/$OLD ] && ! grep -q "^State:.*Z" /proc/$OLD/status; then exit 1; fi; ss -ltnp > /tmp/.lab-ss 2>/dev/null; N=$(grep ":18080" /tmp/.lab-ss | grep -o "pid=[0-9]*" | head -n 1 | cut -d= -f2); rm -f /tmp/.lab-ss; [ -n "$N" ] && [ "$N" != "$OLD" ] && grep -q "^perl" /proc/$N/comm 2>/dev/null')])
# 8
b.choice('--delete 가 지우는 것',
         '`rsync -a --delete 원본/ 대상/` 를 실제로 실행하면 어떤 파일이 지워질까요?',
         '지우는 기준이 되는 쪽은 "원본에 없다"는 사실입니다. 어느 쪽 폴더에서 지워지는지 생각해 보세요.',
         ['보내는 쪽에는 없고 받는 쪽에만 있는 파일을 받는 쪽에서 지운다', '보내는 쪽에서 전송이 끝난 파일을 그 자리에서 지워 옮기기만 한다', '받는 쪽에 있는 파일 중 보내는 쪽보다 오래된 것을 골라 지운다', '양쪽을 비교해 서로 내용이 다른 파일을 두 쪽 모두에서 지운다'], 0,
         '--delete 는 받는 쪽(대상)에만 있고 보내는 쪽(원본)에는 없는 파일을 받는 쪽에서 지워 두 폴더를 같은 모양으로 맞춥니다. 그래서 대상에만 있는 서버 전용 데이터(위 2번 실습의 uploads)가 지워질 수 있고, 미리보기(-n)와 제외 목록이 필요합니다. 전송이 끝난 원본을 지우는 것은 --remove-source-files 이고, 오래된 파일만 고르거나 양쪽에서 지우는 동작은 없습니다.')
# 9
b.fill('받는 쪽이 더 새로우면 건너뛰기',
       '밤마다 `/srv/app/` 을 `/backup/` 으로 동기화하는데, 백업 쪽에서 누군가 고쳐 둔 파일이 있으면 **받는 쪽의 수정 시각이 더 새로운 파일은 덮어쓰지 않고 건너뛰게** 하려 합니다. 빈칸에 알맞은 옵션을 고르세요.',
       '이 옵션의 긴 이름은 update 입니다. 한 글자 짧은 이름이 따로 있습니다.',
       'rsync -a {0} /srv/app/ /backup/', ['-u', '-c', '-z', '-P', '-n'], [0],
       '-u(--update)는 받는 쪽에 같은 이름의 파일이 있고 그 수정 시각이 더 새로우면 건너뜁니다. -c 는 시각·크기 대신 체크섬으로 비교, -z 는 전송 중 압축, -P 는 진행률과 중단 이어받기, -n 은 실제로 하지 않고 미리 보기만 합니다. 모두 "새로운 쪽을 건너뛰기"가 아닙니다.')
# 10
b.order('--delete 동기화를 안전하게 올리는 순서',
        '운영 폴더로 `rsync -a --delete` 동기화를 하려 합니다. 카드를 안전한 순서로 놓으세요. 팀 규칙은 "되돌릴 사본은 어떤 점검보다도 먼저"이고, 보호할 제외 규칙은 첫 미리보기 결과를 보고 정하며, 규칙은 넣은 뒤에 다시 확인합니다.',
        '지우는 동작은 돌이킬 수 없어서, 실제 실행 앞뒤에 각각 무엇이 필요한지 생각해 보세요.',
        ['제외 규칙을 넣은 뒤 미리보기를 다시 돌려 지킬 것이 삭제 목록에서 빠졌는지 확인한다', '-n 을 붙여 미리보기를 돌려 지워질 파일 목록을 읽는다', '실제 동기화 뒤 같은 명령을 미리보기로 돌려 더 보낼 것이 없는지 확인한다', '목록에서 지우면 안 되는 서버 전용 폴더를 찾아 제외 목록 파일에 적는다', '어떤 점검보다도 먼저 운영 폴더의 되돌릴 사본을 만들어 둔다', '미리보기 옵션을 빼고 실제로 동기화한다'], [4, 1, 3, 0, 5, 2],
        '사본이 있어야 실수해도 되돌릴 수 있으니 가장 먼저 만듭니다. 같은 옵션으로 미리보기를 돌려 지워질 목록을 읽고, 거기서 보호할 폴더를 찾아 제외 목록에 적고, 규칙이 먹혔는지 다시 미리보기로 확인한 뒤에 실제로 실행합니다. 마지막에 같은 명령을 미리보기로 돌려 보낼 것이 없다는 것을 확인하면 두 쪽이 같아졌다는 증거가 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 두 표를 나란히 본다. seconds 칸을 견준다
cat /srv/lab/trace/normal.txt
cat /srv/lab/trace/slow.txt

# fsync 가 0.118초에서 4.866초로 늘었다. 나머지는 거의 그대로다
echo fsync > /tmp/slow_syscall.txt

# epoll_wait 는 평소에도 가장 크다. 요청이 없을 때 기다리는 시간이라 원인이 아니다. 큰 것이 아니라 늘어난 것을 찾는다''',
})

if __name__ == '__main__':
    preview(b)
