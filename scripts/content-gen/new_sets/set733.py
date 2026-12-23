import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 733: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습 7. 퀴즈로 본 chmod·chown·kill·ps·find 를 "일반 계정의 권한으로 직접 시험하기", "부모와 자식 프로세스 구분하기"로 해 본다.
# 비교한 기존 세트: 리눅스 terminal 전체(DB) + 형제 파일 641~732 의 task·quiz 제목과 풀이, 같은 단원 짝 실습 644·650·661·678·688·708.
#  - 1 배포하면 사라지는 setuid 비트: 652:6(setuid 파일을 찾아 정리하는 점검)·173·272(퀴즈로 s 읽기)·65·661(chmod 숫자)·543(sticky·setgid·ACL) 과 달리 chmod 4755 뒤에 chown 을 하면 setuid 가 풀리는 순서 버그를 배포 스크립트에서 고치고,
#    채점은 파일을 지우고 스크립트를 다시 돌린 뒤 일반 계정(alice)이 실제로 실행해 유효 사용자가 svc 로 나오는지 본다(setpriv). 새 원본(토큰이 붙은 사본)과 같은 파일이어야 해서 손으로 chmod 하거나 가짜 래퍼를 두는 길은 막힌다.
#  - 2 옛 UID 를 새 계정으로: 669:3(주인 없는 파일을 root 로)·661:2(웹 폴더를 서비스 계정 소유로)와 달리 옛 서버의 숫자 UID·GID 를 새 계정 번호로 사용자·그룹 따로 옮기고, root 소유·다른 번호·링크가 가리키는 폴더 밖 파일은 건드리지 않는다.
#  - 3 부모를 잃은 워커: 642:1(좀비의 부모 찾기)·688:2·3(이름·인자로 하나만 끄기)·661:4(되살아나는 작업) 과 달리 이름·인자가 같고 PPID(부모)만 다른 워커 중 부모가 죽은 것만 정리한다.
#  - 4 워커만 갈아끼우기: 661:4(되살아나는 작업을 끄기) 와 반대로 master 는 살려 둔 채 자식만 끝내 새 워커로 바꾼다. 같은 이름 master 2개(포트만 다름)를 구분한다.
#  - 5 이름을 흉내낸 프로세스: 652:2(/proc 에서 환경·작업 폴더 읽기)·688(이름·인자 구분)·711:6(UID) 과 달리 ps 의 이름·명령줄이 똑같을 때 실제 실행 파일 경로(/proc/PID/exe)로 가린다.
#  - 6 소유자별 용량 합계: 669:2(find 날짜·크기 보고서)·693:8(로그 바이트 합계)·226·516(du/df) 과 달리 폴더가 아니라 파일 소유자 기준으로 흩어진 파일의 바이트를 합친다(폴더·링크 제외, 계정 없는 번호 소유자 포함).
#  - 7 대소문자만 다른 이름: 44·169(find 이름 조건)·661:6(메일 목록 중복) 과 달리 전체 경로가 대소문자만 달라 충돌하는 파일을 가려내는 스크립트(같은 이름이 다른 폴더에 있는 것은 충돌 아님, 두 번째 폴더로 다시 채점).
# 학습자는 root (etude-linux, Ubuntu 22.04). 실습용 계정은 setup 이 만들고, 프로세스는 perl 복사본을 이름만 바꿔 쓴다. 프로세스 확인은 좀비를 죽은 것으로 보는 helper(/srv/lab/alive.sh)를 쓴다.
# setpriv 가 바로 실행하는 파일은 권한 검사가 root 의 남은 능력으로 통과되므로, 시험 명령은 sh -c 'exec ...' 를 거쳐 alice 의 권한으로 실행한다.
# /dev/shm 은 noexec 마운트라 위장 프로세스는 /tmp·/var/tmp 에 둔다. 운영 컨테이너의 PID 1 은 /bin/bash 라 고아 프로세스는 PID 1 로 옮겨 가 정리된다.

CLEAN = r"""
pkill -9 -f '^/srv/lab/bin/' 2>/dev/null; pkill -9 -x agentd 2>/dev/null
for u in alice bob carol ta webapp; do userdel $u 2>/dev/null; done; for g in alice bob carol ta webapp; do groupdel $g 2>/dev/null; done
rm -rf /srv/lab /opt/lab-agent /tmp/.cache-x /var/tmp/.sess /tmp/*.txt /tmp/*.out /tmp/*.sh /tmp/t2; mkdir -p /srv/lab/bin
cat > /srv/lab/alive.sh <<'EOF'
#!/bin/sh
# 끝난 프로세스가 좀비로 남아 있어도 죽은 것으로 본다
[ -r /proc/$1/stat ] || exit 1
s=$(sed 's/.*) //' /proc/$1/stat | cut -c1)
[ -n "$s" ] && [ "$s" != Z ]
EOF
chmod +x /srv/lab/alive.sh
"""

# 채점용: 다른 계정의 권한으로 명령을 실행하는 함수. 새 원본(토큰을 붙인 사본)을 만들고 대상을 지운 뒤 deploy.sh 를 다시 돌린다
AS = 'as() { u=$1; shift; setpriv --reuid=$(id -u $u) --regid=$(id -g $u) --clear-groups sh -c \'exec "$0" "$@"\' "$@"; }; '
PRE = AS + 't=$(date +%s%N); cp /usr/bin/id /srv/lab/src/whoami-svc; printf "$t" >> /srv/lab/src/whoami-svc; rm -f /srv/lab/bin/whoami-svc; sh /srv/lab/deploy.sh >/dev/null 2>&1 </dev/null; '
POST = '; r=$?; cp /usr/bin/id /srv/lab/src/whoami-svc; exit $r'

# 1: 배포 스크립트의 순서 버그(chmod 4755 -> chown). svc 계정, alice 계정, 시험용 as.sh
SUID = CLEAN + r"""
useradd -M -s /bin/sh svc; useradd -M -s /bin/sh alice
mkdir -p /srv/lab/src /srv/lab/bin
cp /usr/bin/id /srv/lab/src/whoami-svc
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/sh
# 새 버전을 배포한다
cp /srv/lab/src/whoami-svc /srv/lab/bin/whoami-svc
chmod 4755 /srv/lab/bin/whoami-svc
chown svc:svc /srv/lab/bin/whoami-svc
EOF
chmod +x /srv/lab/deploy.sh
cat > /srv/lab/as.sh <<'EOF'
#!/bin/sh
# 사용법: /srv/lab/as.sh 계정이름 명령...   (그 계정의 권한으로 명령 하나를 실행한다)
u=$1; shift
exec setpriv --reuid=$(id -u $u) --regid=$(id -g $u) --clear-groups sh -c 'exec "$0" "$@"' "$@"
EOF
chmod +x /srv/lab/as.sh
"""

# 2: 옛 서버(UID·GID 1500=webapp, 1600=batch)에서 풀어 놓은 파일. 새 서버의 webapp 은 2300
RESTORE = CLEAN + r"""
groupadd -g 2300 webapp; useradd -u 2300 -g 2300 -M -s /usr/sbin/nologin webapp
mkdir -p /srv/lab/restore/app/bin /srv/lab/restore/app/conf /srv/lab/restore/app/data/.state /srv/lab/restore/app/cache /srv/lab/outside /srv/lab/other
cd /srv/lab/restore/app
echo '#!/bin/sh' > bin/run.sh; chmod 755 bin/run.sh
echo 'port=8080' > conf/app.conf
echo 'secret=example' > 'conf/db secret.conf'
echo 'x=1' > conf/mixed.conf
echo 'k' > data/.state/lock
echo 'a,b' > data/report.csv
echo 'out' > data/batch-out.txt
echo 'log' > data/root-owned.log
echo 'c' > cache/tmp.bin
echo 'real' > /srv/lab/outside/real.conf
echo 'old' > /srv/lab/other/legacy.txt
ln -s /srv/lab/outside/real.conf conf/shared.conf
chown 1500:1500 . bin bin/run.sh conf conf/app.conf 'conf/db secret.conf' data data/.state data/.state/lock
chown 1500:0 conf/mixed.conf
chown 0:1500 data/report.csv
chown 1600:1600 data/batch-out.txt
chown 0:0 data/root-owned.log
chown 1600:1500 cache; chown 1600:1600 cache/tmp.bin
chown -h 1500:1500 conf/shared.conf
chown 1500:1500 /srv/lab/other/legacy.txt
find /srv/lab/restore ! -type l -printf '%U\t%G\t%p\n' | sort > /srv/lab/.orig
"""

# 3: 살아 있는 reportd master(워커 3개·2개)와, master 가 kill -9 로 죽어 부모를 잃은 워커 2개·3개. 만든 순서를 섞는다
ORPH = CLEAN + r"""
cp /usr/bin/perl /srv/lab/bin/reportd; cp /usr/bin/perl /srv/lab/bin/reportd-worker
cat > /srv/lab/master.pl <<'EOF'
my $n = shift;
for (1..$n) { if (!fork) { exec('/srv/lab/bin/reportd-worker', '-e', 'sleep 3600') } }
sleep 3600;
EOF
: > /srv/lab/.p1; : > /srv/lab/.p2
start() {
  setsid /srv/lab/bin/reportd /srv/lab/master.pl $1 </dev/null >/dev/null 2>&1 &
  m=$!
  for i in $(seq 1 25); do [ "$(pgrep -P $m | wc -l)" = "$1" ] && break; sleep 0.2; done
  if [ $2 = orph ]; then pgrep -P $m >> /srv/lab/.p2; kill -9 $m; else echo $m >> /srv/lab/.p1; pgrep -P $m >> /srv/lab/.p1; fi
}
start 3 live; start 2 orph; start 2 live; start 3 orph
sleep 0.5
"""

# 4: gateway master 2개(포트만 다름). 워커가 죽으면 master 가 새로 띄운다. .p1=대상 master, .p2=대상 워커, .p3=다른 gateway 와 그 워커
GW = CLEAN + r"""
cp /usr/bin/perl /srv/lab/bin/gateway; cp /usr/bin/perl /srv/lab/bin/gateway-worker
cat > /srv/lab/gw.pl <<'EOF'
my %w;
sub spawn { my $p = fork; if (!$p) { exec('/srv/lab/bin/gateway-worker', '-e', 'sleep 3600') } $w{$p} = 1 }
while (1) { spawn() while keys %w < 3; my $d = wait; delete $w{$d} }
EOF
: > /srv/lab/.p1; : > /srv/lab/.p2; : > /srv/lab/.p3
for port in 8080 8081; do
  setsid /srv/lab/bin/gateway /srv/lab/gw.pl --port=$port </dev/null >/dev/null 2>&1 &
  m=$!
  for i in $(seq 1 25); do [ "$(pgrep -P $m | wc -l)" = 3 ] && break; sleep 0.2; done
  if [ $port = 8080 ]; then echo $m >> /srv/lab/.p1; pgrep -P $m >> /srv/lab/.p2; else echo $m >> /srv/lab/.p3; pgrep -P $m >> /srv/lab/.p3; fi
done
sleep 0.3
"""

# 5: 정상 agentd 3개(/opt)와 /tmp·/var/tmp 에서 도는 위장 프로세스 3개. 시작 순서(PID 순서)는 실행마다 무작위로 섞는다. 위장은 bash exec -a 로 argv[0] 만 정상 경로로 속인 것이라 넷 다 이름(agentd)도 명령줄도 같다. 순서를 섞는다
MASQ = CLEAN + r"""
mkdir -p /opt/lab-agent /tmp/.cache-x /var/tmp/.sess
for d in /opt/lab-agent /tmp/.cache-x /var/tmp/.sess; do cp /usr/bin/perl $d/agentd; done
: > /srv/lab/.p1; : > /srv/lab/.p2
run() {
  setsid bash -c 'exec -a /opt/lab-agent/agentd '$1'/agentd -e "sleep 3600" -- --port='$2 </dev/null >/dev/null 2>&1 &
  echo $! >> /srv/lab/$3
}
port=9100
for k in $(perl -e 'srand(time ^ ($$ << 4)); print join(" ", sort { rand() <=> rand() } qw(L L L I I I))'); do
  port=$((port + 1))
  if [ $k = L ]; then run /opt/lab-agent $port .p1; elif [ $port -gt 9103 ]; then run /var/tmp/.sess $port .p2; else run /tmp/.cache-x $port .p2; fi
done
sleep 1
"""

# 6: 소유자가 제각각인 자료. 크기는 실행할 때마다 달라진다(어림해서 적을 수 없다). 폴더·링크도 소유자가 있다
OWN = CLEAN + r"""
for u in alice bob carol; do useradd -M -s /bin/sh $u; done
mkdir -p /srv/lab/data/alice/.cache /srv/lab/data/shared/q1 '/srv/lab/data/shared/team notes' /srv/lab/data/old
cat > /srv/lab/gen.pl <<'EOF'
srand(time ^ ($$ << 8));
sub uid { my $n = shift; return $n =~ /^\d+$/ ? $n : $n eq 'root' ? 0 : (getpwnam($n))[2] }
my @f = (['alice/report 2026.csv','alice'], ['alice/.cache/blob','alice'], ['alice/draft.txt','alice'], ['alice/export.tar','bob'],
         ['shared/q1/sales.csv','bob'], ['shared/q1/summary.txt','alice'], ['shared/q1/chart.png','carol'],
         ['shared/team notes/plan.md','carol'], ['shared/team notes/.todo','bob'],
         ['old/dump.sql','carol'], ['old/legacy.bin','1700'], ['old/readme','root'], ['old/audit.log','1700']);
for my $e (@f) {
  my ($p, $o) = @$e; my $path = "/srv/lab/data/$p";
  open(my $fh, '>', $path) or die; print $fh 'x' x (500 + int(rand(60000))); close $fh;
  chown uid($o), 0, $path;
}
chown uid('bob'), 0, '/srv/lab/data/alice', '/srv/lab/data/shared/q1'; chown uid('carol'), 0, '/srv/lab/data/old', '/srv/lab/data/alice/.cache';
chown 1700, 0, '/srv/lab/data/shared';
symlink('../alice/draft.txt', '/srv/lab/data/shared/latest'); lchown(uid('bob'), 0, '/srv/lab/data/shared/latest') if defined &lchown;
EOF
perl /srv/lab/gen.pl; rm -f /srv/lab/gen.pl
find /srv/lab/data -printf '%p %s %U %m\n' | sort | md5sum > /srv/lab/.fp
"""

# 7: 대소문자 충돌이 든 폴더. 같은 기본 이름이 다른 폴더에 있는 것(index.html)은 충돌이 아니다
CASE = CLEAN + r"""
mkdir -p /srv/lab/assets/img /srv/lab/assets/docs /srv/lab/assets/Docs /srv/lab/assets/notes /srv/lab/assets/Pages
cd /srv/lab/assets
for f in img/Logo.PNG img/logo.png img/banner.jpg img/index.html docs/README.md docs/readme.md docs/ReadMe.MD docs/Guide.txt docs/index.html Docs/guide.txt Docs/faq.txt 'notes/My File.txt' 'notes/my file.TXT' notes/todo.txt Pages/Index.html; do echo x > "$f"; done
"""

b = SetBuilder(733, '한 줄씩 손연습 5: chown 뒤에 풀리는 setuid 비트, 옛 UID 소유권 옮기기, 부모를 잃은 워커, 워커만 갈아끼우기, 이름을 흉내낸 프로세스, 소유자별 용량, 대소문자만 다른 이름',
               '앞 단원에서 한 줄씩 읽어 본 폴더 권한·chown·ps·kill·find 를 이번에는 일반 계정의 권한으로 직접 시험해 보고, 부모와 자식 프로세스를 구분하며 해 봅니다. chown 뒤에 풀려 버리는 setuid 비트를 배포 스크립트에서 고치고, 옛 서버의 숫자 UID 를 새 계정으로 옮기되 링크가 가리키는 폴더 밖 파일은 건드리지 않습니다. 부모를 잃은 워커만 정리하고, master 는 두고 워커만 새로 갈아끼우고, 이름과 명령줄이 같은 프로세스 중 실제 실행 파일이 수상한 것을 끕니다. 소유자별 용량 합계와 대소문자만 다른 이름 찾기도 해 봅니다.',
               'linux', '리눅스', 51, 90, '🧰',
               [{"title": "chmod(1)", "url": "https://man7.org/linux/man-pages/man1/chmod.1.html"},
                {"title": "chown(1)", "url": "https://man7.org/linux/man-pages/man1/chown.1.html"},
                {"title": "pkill(1)", "url": "https://man7.org/linux/man-pages/man1/pkill.1.html"},
                {"title": "proc(5)", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}], 733)

# 1
b.nt('배포하고 나면 풀려 있는 특수 모드',
     '`/srv/lab/deploy.sh` 는 `/srv/lab/src/whoami-svc` 를 `/srv/lab/bin/whoami-svc` 로 배포합니다. 이 프로그램은 **실행한 사람이 누구든 파일 소유자인 `svc` 의 권한으로 돌아야** 해서, 스크립트가 `chmod 4755` 로 특수 모드(맨 앞의 4)를 주고 소유자도 `svc` 로 바꿉니다.\n\n그런데 배포하고 나서 `alice` 가 실행하면 `svc` 가 아니라 `alice` 로 나옵니다. (`/srv/lab/as.sh alice /srv/lab/bin/whoami-svc -un` 은 alice 의 권한으로 실행해 **실행 중인 사용자 이름**을 보여 줍니다.)\n\n`deploy.sh` 를 고치세요. 채점은 배포된 파일을 지우고 스크립트를 처음부터 다시 돌려, 새 원본과 같은 파일이 `svc:svc` 소유로 놓이고 `alice` 가 실행해도 `svc` 로 나오는지 봅니다. (스크립트를 한 번 돌린 결과를 손으로 고치는 것은 소용없습니다)',
     '배포한 파일을 `ls -l` 로 보면 맨 앞 4 의 흔적이 남아 있는지 확인할 수 있습니다. 스크립트의 명령을 한 줄씩 직접 실행하면서 매번 모드를 확인해, 어느 줄 뒤에 달라지는지 찾아보세요.',
     "sh /srv/lab/deploy.sh; ls -l /srv/lab/bin/whoami-svc   # -rwxr-xr-x (s 가 없다)\n/srv/lab/as.sh alice /srv/lab/bin/whoami-svc -un   # alice\ncat > /srv/lab/deploy.sh <<'EOF'\n#!/bin/sh\n# 새 버전을 배포한다\ncp /srv/lab/src/whoami-svc /srv/lab/bin/whoami-svc\nchown svc:svc /srv/lab/bin/whoami-svc\nchmod 4755 /srv/lab/bin/whoami-svc\nEOF\nrm -f /srv/lab/bin/whoami-svc; sh /srv/lab/deploy.sh\nls -l /srv/lab/bin/whoami-svc   # -rwsr-xr-x svc svc\n/srv/lab/as.sh alice /srv/lab/bin/whoami-svc -un   # svc\n\n# chown 은 소유자를 바꾸면서 setuid·setgid 비트를 지운다(root 가 해도 같다). 그래서 chmod 4755 를 먼저 하면 소용이 없고, chown 을 먼저 한 뒤 chmod 로 비트를 줘야 한다. install -o svc -g svc -m 4755 원본 대상 한 줄로 해도 된다",
     SUID, [chk('배포한 파일이 새 원본과 같다', PRE + 'cmp -s /srv/lab/src/whoami-svc /srv/lab/bin/whoami-svc' + POST),
            chk('배포한 파일의 소유자가 svc 다', PRE + '[ "$(stat -c %U:%G /srv/lab/bin/whoami-svc)" = svc:svc ]' + POST),
            chk('일반 사용자가 실행해도 svc 로 돈다', PRE + '[ "$(as alice /srv/lab/bin/whoami-svc -un 2>/dev/null)" = svc ]' + POST),
            chk('이미 배포된 곳에 다시 배포해도 같다', PRE + 'sh /srv/lab/deploy.sh >/dev/null 2>&1 </dev/null; [ "$(as alice /srv/lab/bin/whoami-svc -un 2>/dev/null)" = svc ] && cmp -s /srv/lab/src/whoami-svc /srv/lab/bin/whoami-svc' + POST)])
# 2
b.nt('옛 서버의 번호를 새 계정으로 옮기기',
     '옛 서버의 백업을 `/srv/lab/restore` 에 풀었더니, 이 서버에는 없는 번호가 소유자로 보입니다(`ls -ln` 으로 확인). 옛 서버에서 `webapp` 계정은 **UID 1500, GID 1500** 이었고, 이 서버의 `webapp` 은 번호가 다릅니다(`id webapp`).\n\n`/srv/lab/restore` 아래에서 **소유자가 1500 인 항목은 새 `webapp` 사용자로, 그룹이 1500 인 항목은 새 `webapp` 그룹으로** 옮기세요. 사용자와 그룹은 따로 봅니다(소유자만 1500 이거나 그룹만 1500 인 파일도 있습니다).\n\n그 밖의 소유자·그룹(root, 옛 `batch` 계정 등)은 **그대로** 둡니다. 심볼릭 링크가 가리키는 파일처럼 `/srv/lab/restore` 밖에 있는 파일도 건드리면 안 됩니다. (심볼릭 링크 자체의 소유자는 옮겨도 그대로 두어도 상관없습니다)',
     '`chown` 에는 현재 소유자가 이럴 때만 바꾸라는 조건 옵션이 있습니다(사용자와 그룹을 따로 줄 수 있습니다). 다른 방법은 `find` 의 번호 조건에 `chown`·`chgrp` 를 잇는 것인데, 그때는 심볼릭 링크를 만나면 가리키는 대상이 바뀌지 않게 하는 옵션이 필요합니다. 먼저 `id webapp` 와 `ls -ln` 으로 번호를 확인하세요.',
     "id webapp\nfind /srv/lab/restore -uid 1500 -o -gid 1500 | head\nchown -R --from=1500 webapp /srv/lab/restore\nchown -R --from=:1500 :webapp /srv/lab/restore\nfind /srv/lab/restore \\( -uid 1500 -o -gid 1500 \\) ! -type l\n\n# --from 은 지금 소유자가 맞을 때만 바꾼다. 사용자(--from=1500)와 그룹(--from=:1500)을 따로 옮겨야 root:1500 같은 파일이 제자리를 찾는다. chown -R webapp:webapp 처럼 한꺼번에 바꾸면 root·batch 소유까지 덮어쓴다. 같은 일을 find 로 하려면 find ... -uid 1500 -exec chown -h webapp {} + 처럼 -h 로 링크 자체만 바꾸게 해야 링크가 가리키는 폴더 밖 파일이 바뀌지 않는다",
     RESTORE, [chk('옛 번호가 남은 파일과 폴더가 없다', '[ -z "$(find /srv/lab/restore \\( -uid 1500 -o -gid 1500 \\) ! -type l -print -quit)" ]'),
               chk('옛 번호만 새 번호로 바뀌고 나머지 소유자는 그대로다', 'find /srv/lab/restore ! -type l -printf "%U\\t%G\\t%p\\n" | sort > /tmp/.now.out; awk -F"\\t" -v OFS="\\t" \'{ if ($1 == 1500) $1 = 2300; if ($2 == 1500) $2 = 2300; print }\' /srv/lab/.orig | sort > /tmp/.exp.out; r=0; cmp -s /tmp/.now.out /tmp/.exp.out || r=1; rm -f /tmp/.now.out /tmp/.exp.out; exit $r'),
               chk('링크가 가리키는 파일과 폴더 밖 파일은 그대로다', '[ "$(stat -c %u:%g /srv/lab/outside/real.conf)" = 0:0 ] && [ "$(stat -c %u:%g /srv/lab/other/legacy.txt)" = 1500:1500 ]')])
# 3
b.nt('부모를 잃은 워커만 정리하기',
     '`reportd` 서비스가 master 프로세스 하나와 그 아래 `reportd-worker` 여러 개로 돌아갑니다. 서버에는 master 가 정상으로 살아 있는 `reportd` 가 둘 있고(이름이 같은 워커들이 두 묶음), 예전에 master 가 강제로 죽어서 **일을 줄 부모 없이 남은 워커**도 몇 개 있습니다.\n\n부모를 잃고 남은 `reportd-worker` 만 모두 끝내세요. 살아 있는 `reportd` 의 master 와 워커는 그대로 두어야 합니다. (워커는 이름도 명령줄도 모두 같습니다)',
     '`ps` 의 출력 칸 중에는 프로세스 자신의 번호 말고 그 프로세스를 낳은 쪽의 번호를 보여 주는 칸이 있습니다. 부모가 죽으면 자식은 다른 프로세스에 입양됩니다. 끄기 전에 어떤 PID 를 대상으로 삼는지 먼저 목록으로 확인하세요.',
     "ps -eo pid,ppid,comm | grep -E 'PID|reportd'\nps -eo pid=,ppid=,comm= | awk '$3 == \"reportd-worker\" && $2 == 1 { print $1 }' > /tmp/orphans.txt\ncat /tmp/orphans.txt\nxargs kill < /tmp/orphans.txt\nsleep 1; ps -eo pid,ppid,comm | grep reportd\n\n# 부모(master)가 kill -9 로 죽으면 워커는 PID 1 에 입양되어 PPID 가 1 이 된다. 살아 있는 master 의 워커는 PPID 가 그 master 의 PID 다. pkill reportd-worker 는 정상 워커까지 끈다",
     ORPH, [chk('부모를 잃은 워커가 모두 끝났다', 'for p in $(cat /srv/lab/.p2); do /srv/lab/alive.sh $p && exit 1; done; exit 0'),
            chk('살아 있는 master 와 그 워커는 그대로다', 'for p in $(cat /srv/lab/.p1); do /srv/lab/alive.sh $p || exit 1; done; exit 0')])
# 4
b.nt('master 는 두고 워커만 새로 갈아끼우기',
     '`gateway` master 가 둘 돌고 있습니다(`--port=8080`, `--port=8081`). 각 master 는 워커 3개를 두고, 워커가 죽으면 **master 가 새 워커를 바로 띄웁니다**.\n\n`--port=8080` 쪽 워커 3개가 메모리를 먹고 있어서, 연결을 받는 **master 는 끄지 않은 채 워커만 새것으로 바꾸려고 합니다.** 8080 의 워커 3개를 모두 끝내고 새 워커 3개가 떠 있게 하세요. 8081 쪽은 아무것도 건드리면 안 됩니다.',
     'master 를 찾으려면 명령줄에서 찾는 옵션이 필요합니다(워커의 명령줄에는 포트가 없습니다). 그 master 의 자식만 고르는 방법이 `pkill` 과 `pgrep` 에 있습니다. 프로세스 그룹 전체에 신호를 보내면 master 도 함께 끝납니다.',
     "pgrep -af '[g]ateway .*--port=8080'\nm=$(pgrep -f '[g]ateway .*--port=8080')\npgrep -P $m\npkill -P $m\nsleep 1\npgrep -P $m\n\n# [g] 는 pgrep 이 자기 명령줄에 든 패턴 글자에 걸리지 않게 하는 요령이다. pkill -P 는 부모가 $m 인 프로세스(그 master 의 워커)에만 신호를 보낸다. master 는 살아서 새 워커를 띄운다(PID 가 모두 새로 바뀐다). kill -- -PGID 나 pkill gateway 는 master 까지 끝낸다",
     GW, [chk('8080 master 는 그대로 떠 있다', '/srv/lab/alive.sh $(cat /srv/lab/.p1)'),
          chk('이전 워커는 모두 끝나고 새 워커 3개가 떠 있다', 'for p in $(cat /srv/lab/.p2); do /srv/lab/alive.sh $p && exit 1; done; m=$(cat /srv/lab/.p1); for i in $(seq 1 25); do n=0; for c in $(pgrep -P $m); do /srv/lab/alive.sh $c && n=$((n+1)); done; [ $n = 3 ] && exit 0; sleep 0.2; done; exit 1'),
          chk('8081 의 master 와 워커는 그대로다', 'for p in $(cat /srv/lab/.p3); do /srv/lab/alive.sh $p || exit 1; done; exit 0')])
# 5
b.nt('이름도 명령줄도 같은 프로세스 중 수상한 것만 끄기',
     '`agentd` 프로세스가 6개 돌고 있습니다. `ps` 로 보면 이름도 명령줄(`/opt/lab-agent/agentd …`)도 모두 정상 서비스처럼 똑같은데, 점검 중에 **셋은 정상 서비스가 아니라 `/tmp` 나 `/var/tmp` 아래에 숨겨 둔 파일이 실행 중**이라는 제보가 들어왔습니다.\n\n실제로 어디 있는 파일을 실행 중인지 확인해서 **정상 서비스(`/opt/lab-agent`) 셋은 두고, 숨겨 둔 파일을 실행 중인 셋만** 끝내세요.',
     '명령줄은 실행하는 쪽이 첫 단어를 마음대로 정할 수 있고 실행 뒤에 프로세스가 스스로 바꿀 수도 있어서, `ps` 와 `pgrep -f` 로는 구분이 안 됩니다. 커널이 기록하고 프로세스가 바꿀 수 없는 정보는 `/proc/프로세스번호/` 아래에 있습니다. 그 안에 "실제 실행 파일"을 가리키는 링크가 있는지 `ls -l` 로 살펴보세요.',
     "ps -eo pid,comm,args | grep '[a]gentd'\nfor p in $(pgrep -x agentd); do echo \"$p $(readlink /proc/$p/exe)\"; done\nfor p in $(pgrep -x agentd); do\n  case $(readlink /proc/$p/exe) in /opt/lab-agent/*) ;; *) kill $p ;; esac\ndone\nsleep 1; for p in $(pgrep -x agentd); do echo \"$p $(readlink /proc/$p/exe)\"; done\n\n# ps 가 보여 주는 명령줄(/proc/PID/cmdline)은 실행하는 쪽이 첫 단어를 속일 수 있고 프로세스가 자기 메모리에서 바꿀 수도 있지만, /proc/PID/exe 는 커널이 기록한 실행 파일 경로라 이런 방법으로는 속일 수 없다. pkill agentd 는 정상 서비스까지 끈다",
     MASQ, [chk('정상 서비스 셋은 그대로 떠 있다', 'for p in $(cat /srv/lab/.p1); do /srv/lab/alive.sh $p || exit 1; done; exit 0'),
            chk('숨겨 둔 파일을 실행하던 프로세스가 모두 끝났다', 'for p in $(cat /srv/lab/.p2); do /srv/lab/alive.sh $p && exit 1; done; exit 0')])
# 6
b.nt('소유자별로 흩어진 파일의 용량 합계',
     '`/srv/lab/data` 아래 여러 폴더(숨김 폴더, 이름에 공백이 든 폴더 포함)에 여러 사람의 파일이 흩어져 있습니다. **일반 파일만** 대상으로(폴더와 심볼릭 링크는 제외), 소유자별로 파일 내용의 크기(바이트, `ls -l` 의 크기 칸)를 합쳐서 `/tmp/owner-usage.txt` 에 저장하세요.\n\n- 한 줄에 `소유자이름 바이트합계` 를 공백 하나로 적습니다.\n- 합계가 **큰 소유자부터** 적습니다.\n- 계정이 없는 번호가 소유자인 파일은 번호를 그대로 소유자 이름으로 씁니다.\n\n(자료는 건드리지 마세요. 크기는 실행할 때마다 다릅니다)',
     '`find` 의 출력 서식(`-printf`)에는 파일 소유자와 크기를 한 줄에 찍는 글자가 있습니다. 합계는 `awk` 의 배열로 낼 수 있고, 폴더도 크기를 갖는다는 점에 주의하세요.',
     "find /srv/lab/data -type f -printf '%u %s\\n' | awk '{ s[$1] += $2 } END { for (u in s) print u, s[u] }' | sort -k2,2nr > /tmp/owner-usage.txt\ncat /tmp/owner-usage.txt\n\n# %u 는 소유자 이름(계정이 없으면 번호), %s 는 바이트 크기다. -type f 를 빼면 폴더(보통 4096)와 링크 크기까지 섞여 합계가 어긋난다. stat -c %U 는 계정이 없는 번호를 UNKNOWN 으로 찍으니 번호 소유자에는 쓸 수 없다",
     OWN, [chk('소유자와 바이트합계 두 칸씩 저장했다', '[ -s /tmp/owner-usage.txt ] && awk \'NF != 2 || $2 !~ /^[0-9]+$/ { bad = 1 } END { exit bad }\' /tmp/owner-usage.txt'),
           chk('소유자별 합계가 맞다', 'find /srv/lab/data -type f -printf "%u %s\\n" | awk \'{ s[$1] += $2 } END { for (u in s) print u, s[u] }\' | sort > /tmp/.exp.out; awk \'{ print $1, $2 }\' /tmp/owner-usage.txt | sort > /tmp/.got.out; r=0; cmp -s /tmp/.exp.out /tmp/.got.out || r=1; rm -f /tmp/.exp.out /tmp/.got.out; exit $r'),
           chk('큰 소유자부터 적었다', 'awk \'{ print $2 }\' /tmp/owner-usage.txt > /tmp/.a.out; sort -nr /tmp/.a.out > /tmp/.b.out; r=0; cmp -s /tmp/.a.out /tmp/.b.out || r=1; rm -f /tmp/.a.out /tmp/.b.out; [ -s /tmp/owner-usage.txt ] && exit $r; exit 1'),
           chk('자료는 그대로다', '[ "$(find /srv/lab/data -printf "%p %s %U %m\\n" | sort | md5sum)" = "$(cat /srv/lab/.fp)" ]')])
# 7
b.nt('대소문자만 다른 이름이 충돌하는 파일 찾기',
     '`/srv/lab/assets` 의 파일들을 대소문자를 구분하지 않는 디스크(옛 공유 드라이브)로 옮기려고 합니다. 리눅스에서는 따로 있는 두 파일이 그 디스크에서는 **같은 파일로 합쳐져 하나가 사라집니다**.\n\n`/srv/lab/collisions.sh` 를 만드세요. 폴더 하나를 인자로 받아(`bash /srv/lab/collisions.sh 폴더`), 그 아래의 **일반 파일 중 전체 경로가 대소문자만 달라서 충돌하는 파일을 모두** 한 줄에 하나씩 출력합니다. 각 경로는 `find 폴더` 가 출력하는 그대로, 인자로 받은 폴더 경로가 앞에 붙은 형태로 적습니다. (폴더 이름의 대소문자 차이로 충돌하는 경우도 포함입니다. 기본 이름만 같고 다른 폴더에 있는 파일은 충돌이 아닙니다. 순서는 상관없습니다. 채점은 이 폴더와 다른 폴더에서 스크립트를 실행해 봅니다)',
     '대소문자를 무시하고 비교하는 옵션이 `sort` 와 `uniq` 에 모두 있습니다. 이웃한 줄끼리만 비교하는 도구의 성질을 생각하세요. 기본 이름만 보면 다른 폴더의 같은 이름까지 잡힙니다.',
     "cat > /srv/lab/collisions.sh <<'EOF'\nfind \"$1\" -type f | sort -f | uniq -iD\nEOF\nbash /srv/lab/collisions.sh /srv/lab/assets\n\n# 전체 경로를 sort -f 로 정렬하면 대소문자만 다른 경로가 이웃하고, uniq -i 가 대소문자를 무시하고 비교하며 -D 가 겹친 줄을 모두 보여 준다. index.html 처럼 폴더만 다른 파일은 경로가 달라 잡히지 않는다. Docs/guide.txt 와 docs/Guide.txt 는 폴더 이름까지 합쳐 보므로 충돌로 잡힌다",
     CASE, [chk('스크립트가 있다', '[ -s /srv/lab/collisions.sh ]'),
            chk('주어진 폴더의 충돌 파일을 정확히 출력한다', 'find /srv/lab/assets -type f > /tmp/.all.out; perl -ne \'chomp; push @{$g{lc $_}}, $_; END { for my $k (keys %g) { if (@{$g{$k}} > 1) { print "$_\\n" for @{$g{$k}} } } }\' /tmp/.all.out | LC_ALL=C sort > /tmp/.exp.out; bash /srv/lab/collisions.sh /srv/lab/assets </dev/null 2>/dev/null | LC_ALL=C sort > /tmp/.got.out; r=0; [ -s /tmp/.exp.out ] && cmp -s /tmp/.exp.out /tmp/.got.out || r=1; rm -f /tmp/.all.out /tmp/.exp.out /tmp/.got.out; exit $r'),
            chk('다른 폴더에서도 정확히 출력한다', 't=$(date +%s%N); rm -rf /tmp/t2; mkdir -p /tmp/t2/a-$t/Img /tmp/t2/a-$t/img /tmp/t2/b-$t /tmp/t2/B-$t; cd /tmp/t2; for f in a-$t/Img/x$t.PNG a-$t/img/X$t.png a-$t/img/y$t.png a-$t/img/index.html b-$t/index.html b-$t/Z$t.txt B-$t/z$t.TXT B-$t/w$t.txt b-$t/W$t.txt; do echo x > "$f"; done; find /tmp/t2 -type f > /tmp/.all.out; perl -ne \'chomp; push @{$g{lc $_}}, $_; END { for my $k (keys %g) { if (@{$g{$k}} > 1) { print "$_\\n" for @{$g{$k}} } } }\' /tmp/.all.out | LC_ALL=C sort > /tmp/.exp.out; bash /srv/lab/collisions.sh /tmp/t2 </dev/null 2>/dev/null | LC_ALL=C sort > /tmp/.got.out; r=0; [ -s /tmp/.exp.out ] && cmp -s /tmp/.exp.out /tmp/.got.out || r=1; rm -rf /tmp/t2 /tmp/.all.out /tmp/.exp.out /tmp/.got.out; exit $r')])
# 8
b.choice('ps 의 명령줄을 믿을 수 없을 때', '`ps` 로 보면 정상 서비스와 이름도 명령줄도 똑같은 프로세스가 둘 있는데, 하나는 `/tmp` 아래 파일을 실행 중인 것으로 의심됩니다. 어떤 파일을 실제로 실행 중인지 확인하는 가장 믿을 만한 방법은 무엇일까요?', '프로세스가 스스로 바꿀 수 있는 정보와 바꿀 수 없는 정보를 구분해 보세요.',
         ['`readlink /proc/PID/exe` 로 실제 실행 파일 경로를 본다', '`cat /proc/PID/cmdline` 으로 시작 때 받은 명령줄을 읽는다', '`ps -ef` 의 CMD 칸에 적힌 첫 단어의 경로를 그대로 믿는다', '`pgrep -fl 이름` 으로 같은 이름이 든 프로세스를 모두 나열한다'], 0,
         '`ps` 의 명령줄 칸과 `/proc/PID/cmdline` 은 같은 정보입니다. 실행하는 쪽이 첫 단어를 마음대로 정할 수 있고(5번 실습의 프로세스가 그렇게 했습니다) 실행 뒤에 프로세스가 스스로 바꿀 수도 있어서 가짜 경로가 적힐 수 있습니다. 반면 `/proc/PID/exe` 는 커널이 실행할 때 기록한 실제 파일을 가리키는 링크라 이런 방법으로는 속일 수 없습니다. 실행 중에 파일이 지워지면 경로 뒤에 `(deleted)` 가 붙습니다.')
# 9
b.fill('master 는 두고 자식만 끄기', 'PID 가 4321 인 master 는 계속 살려 두고, 그 master 가 낳은 자식 프로세스에만 TERM 신호를 보내려고 합니다. 빈칸을 채우세요.', '4번 실습에서 쓴 옵션입니다. 옵션 뒤의 번호가 무엇을 가리키는지 생각해 보세요.',
       'pkill {0} 4321', ['-P', '-g', '-u', '-x', '-n'], [0],
       '`-P` 는 부모 PID 가 그 번호인 프로세스, 즉 자식만 고릅니다. `-g` 는 프로세스 그룹이 그 번호인 프로세스를 고르는데, master 가 그룹 리더이면 master 도 함께 끝납니다. `-u` 는 사용자, `-x` 는 이름 전체 일치, `-n` 은 가장 최근에 시작한 것 하나를 고르는 옵션이라 "master 의 자식 전부"가 아닙니다.')
# 10
b.order('master 는 두고 워커만 갈아끼우는 순서', '서비스를 끊지 않고 master 는 두고 워커만 새것으로 바꾸는 작업을 하려고 합니다. 끝난 뒤 master 가 그대로이고 워커가 정말 바뀌었음을 확인할 수 있는 순서로 놓으세요.', '끝난 뒤 무엇과 무엇을 비교해야 하는지 생각해 보세요.',
        ['master 가 새 워커를 띄워 워커 수가 원래대로 돌아올 때까지 기다린다', 'master 의 PID 와 그 자식 워커들의 PID 를 적어 둔다', '처음 적어 둔 master PID 가 그대로이고 워커 PID 는 모두 새 번호인지 대조한다', 'master 는 건드리지 않고 그 자식 워커에만 TERM 신호를 보낸다'], [1, 3, 0, 2],
        '먼저 master 와 워커의 PID 를 적어 둬야 나중에 "master 는 그대로, 워커는 새 번호"를 증명할 수 있습니다. 그다음 `pkill -P master번호` 처럼 자식에게만 TERM 을 보내고, master 가 새 워커를 띄우는 것을 기다린 뒤 처음 적어 둔 값과 대조합니다. 대조 없이 끝내면 master 가 함께 재시작되어도 알아채지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 부모 PID(PPID)까지 본다
ps -eo pid,ppid,comm | grep reportd

''' + EX + '''# 이름이 reportd-worker 이면서 PPID 가 1 인 것만 끝낸다
kill 48 49 71 72 73
ps -eo pid,ppid,comm | grep reportd

# 부모가 죽은 프로세스는 1번 프로세스가 떠맡아 PPID 가 1 이 된다. pkill reportd-worker 는 정상 워커까지 끝낸다''',
})

if __name__ == '__main__':
    preview(b)
