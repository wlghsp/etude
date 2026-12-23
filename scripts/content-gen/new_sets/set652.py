import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 652: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 두 번째 짝 실습. 퀴즈로만 본 ps 정렬·/proc/PID·vmstat·umask·setuid·tee·sed 패턴 편집·awk 평균을 직접 해 본다.
# 비교한 기존 리눅스 터미널 실습: 단원 53 의 642(좀비 부모, renice, 서브쉘 ulimit, setgid+sticky 폴더, cron.d 줄, xargs -0, sed 구간 치환, awk IP 합계),
#   641(kill 신호), 643(find -newer·빈 파일 정리·로그 비우기·dd·split), 548(/proc/PID/fd 로 연 파일, lsof, ulimit -n 재현, iostat·sar 샘플), 544(계정 잠금), 536(free 의 스왑 읽기).
# 새로운 점:
#  1 ps 정렬로 CPU 먹는 놈 끝내고 메모리 먹는 놈 PID 기록 (642 는 이미 아는 PID 를 renice, 여기선 직접 찾아야 함)
#  2 /proc/PID/environ·cwd 로 돌고 있는 프로세스의 환경 변수와 작업 폴더 읽기 (548 은 fd 만 다룸)
#  3 vmstat 샘플에서 평균(id)·최댓값(wa)·조건 행 수 계산 (548 의 iostat/sar 읽기와 다른 열·다른 계산)
#  4 awk 로 응답 시간 평균을 경로별로 내고 상위 3개 (642 의 합계와 달리 평균·결측값 제외·정렬)
#  5 sed 한 번에 주석 처리·특정 줄 뒤 삽입·마커 블록 삭제 (642 의 구간 치환과 다른 명령 a/d/앵커)
#  6 setuid 파일 감사 후 허용 목록 밖만 비트 제거 (642 는 디렉터리 setgid+sticky 설정)
#  7 스크립트 안에서 umask 로 파일 640·폴더 750 만들기 (chmod 금지)
#  8 tee -a 로 두 파일에 동시에 이어 쓰기, 표준 오류까지 (643 의 로그 비우기와 반대 방향)
# 샌드박스(etude-linux, Ubuntu 22.04): 학습자는 root. 프로세스 PID 는 학습자가 못 보는 /var/lib/.lab 에 둔다. 체크의 생존 확인은 ps 상태(좀비 제외)로 한다.

CLEAN = ("for f in /var/lib/.lab/*.pid /srv/lab/*.pid; do kill -9 $(cat $f) 2>/dev/null; done; pkill -x perl 2>/dev/null; "
         "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /var/lib/.lab /tmp/*.txt; mkdir -p /srv/lab /var/lib/.lab")

HOGS = CLEAN + r"""
mkdir -p /srv/lab/svc
printf 'sleep 600;\n' > /srv/lab/svc/indexer.pl
printf 'my $x = "a" x 120000000; sleep 600;\n' > /srv/lab/svc/cache.pl
printf '1 while 1;\n' > /srv/lab/svc/batch.pl
for n in indexer cache batch; do
  setsid perl /srv/lab/svc/$n.pl </dev/null >/dev/null 2>&1 &
  echo $! > /var/lib/.lab/$n.pid
done
sleep 3"""

GATEWAY = CLEAN + r"""
mkdir -p /srv/lab/releases/2026-11-20-r3
printf 'sleep 600;\n' > /srv/lab/gateway.pl
(cd /srv/lab/releases/2026-11-20-r3 && APP_ENV=canary-7 PORT=8443 setsid perl /srv/lab/gateway.pl </dev/null >/dev/null 2>&1 & echo $! > /var/lib/.lab/gw.pid)
sleep 1"""

VMSTAT = CLEAN + r"""
cat > /srv/lab/vmstat.txt <<'EOF'
procs -----------memory---------- ---swap-- -----io---- -system-- ------cpu-----
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st
 1  0      0 812340  20480 301200    0    0    12    30  120  240 25 15 60  0  0
 1  0      0 811900  20480 301300    0    0     8    25  130  250 28 13 58  1  0
 2  0      0 809000  20480 301500    0    0    10    40  150  300 30 13 55  2  0
 3  1      0 790000  20480 302000    0    0   800    20  200  400 30 10 50 10  0
 2  2   2048 600000  20400 300000  120    0  3000   100  300  600 20 13 45 22  0
 1  3   8192 300000  19000 280000  900  450  5000  4000  500  900 15 15 40 30  0
 2  1   8200 280000  19000 270000    0  600   100  3000  220  450 25 20 52  3  0
 1  0   8200 290000  19000 270000    0    0     0    10  130  260 25 15 60  0  0
 1  0   8200 295000  19000 270500    0    0     5    20  125  255 25  9 65  1  0
 1  0   8200 300000  19000 271000    0    0     4    10  110  240 30 15 55  0  0
EOF"""

ACCESS = CLEAN + r"""
cat > /srv/lab/access.log <<'EOF'
192.0.2.10 GET /api/orders 200 120
192.0.2.11 GET /search 200 900
192.0.2.10 POST /api/login 200 80
198.51.100.7 GET /img/logo.png 200 20
192.0.2.12 GET /api/orders 200 180
192.0.2.11 GET /search 504 -
192.0.2.13 GET /health 200 5
192.0.2.10 GET /search 200 1100
198.51.100.7 GET /img/logo.png 200 30
192.0.2.12 POST /api/login 200 120
192.0.2.14 GET /api/orders 200 300
192.0.2.13 GET /health 200 5
192.0.2.11 GET /search 200 1000
192.0.2.10 GET /img/logo.png 200 25
192.0.2.12 GET /api/orders 200 200
192.0.2.14 POST /api/login 200 100
192.0.2.15 GET /search 504 -
198.51.100.7 GET /img/logo.png 200 25
EOF"""

CONF = CLEAN + r"""
cat > /srv/lab/app.conf <<'EOF'
# app settings
# Debug=on prints verbose logs
Debug=on
Timeout=30

[logging]
file=/var/log/app.log

# BEGIN legacy
LegacyMode=1
OldPort=8000
# END legacy
[web]
port=8080
EOF"""

SUID = CLEAN + r"""
mkdir -p /srv/lab/audit/bin /srv/lab/audit/opt/legacy
cd /srv/lab/audit
for f in bin/ping2 bin/mount2 bin/helper bin/backup bin/report 'bin/custom tool' opt/legacy/oldsu opt/legacy/upload.cgi; do printf '#!/bin/sh\n' > "$f"; done
chmod 4755 bin/ping2 bin/mount2 opt/legacy/oldsu
chmod 4750 bin/helper
chmod 4711 'bin/custom tool'
chmod 6755 opt/legacy/upload.cgi
chmod 2755 bin/backup
chmod 755 bin/report
printf '/srv/lab/audit/bin/ping2\n/srv/lab/audit/bin/mount2\n' > /srv/lab/suid_allow.txt"""

UMASK = CLEAN
TEE = CLEAN + r"""
mkdir -p /srv/lab/log
printf -- '--- previous ---\n' > /srv/lab/log/a.log
printf -- '--- previous ---\n' > /srv/lab/log/b.log
cat > /srv/lab/gen.sh <<'EOF'
#!/bin/bash
echo "step1 ok"
echo "warn: slow disk" >&2
echo "step2 ok"
echo run >> /srv/lab/gen.count
EOF
chmod +x /srv/lab/gen.sh"""

# 프로세스가 살아 있는지(좀비는 죽은 것으로 본다)
ALIVE = r'''alive() { s=$(ps -o stat= -p "$1" 2>/dev/null | tr -d ' '); [ -n "$s" ] && [ "${s#Z}" = "$s" ]; }; '''

b = SetBuilder(652, '운영 도구 손연습 2: 자원 먹는 프로세스 찾기, /proc 읽기, vmstat 계산, 응답 시간 평균, sed 편집, setuid 점검, umask 스크립트, tee 이어 쓰기',
               '앞 단원에서 한 줄씩 읽어 본 운영 도구를 터미널에서 직접 써 봅니다. ps 정렬로 CPU 와 메모리를 먹는 프로세스를 찾아 처리하고, /proc 에서 돌고 있는 프로세스의 환경 변수와 작업 폴더를 읽고, vmstat 샘플을 awk 로 계산하고, 접속 로그에서 경로별 평균 응답 시간을 뽑고, sed 한 번으로 주석 처리·줄 삽입·블록 삭제를 하고, setuid 파일을 점검해 허용 목록 밖은 정리하고, umask 만으로 알맞은 권한을 만드는 스크립트를 쓰고, tee 로 여러 로그 파일에 동시에 이어 씁니다.',
               'linux', '리눅스', 53, 46, '🔧',
               [{"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "proc(5)", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "vmstat(8)", "url": "https://man7.org/linux/man-pages/man8/vmstat.8.html"},
                {"title": "GNU sed Manual", "url": "https://www.gnu.org/software/sed/manual/sed.html"},
                {"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"},
                {"title": "tee(1)", "url": "https://man7.org/linux/man-pages/man1/tee.1.html"}], 1)

# 1
b.nt('서버가 느리다: CPU 먹는 놈 끄고 메모리 먹는 놈 기록',
     '서버가 느립니다. `/srv/lab/svc/` 의 스크립트 세 개(`indexer`, `cache`, `batch`)가 perl 로 돌고 있습니다. PID 는 알려 드리지 않습니다.\n\n1. **CPU 를 가장 많이 쓰는** 프로세스를 **종료**하세요.\n2. **메모리(실제 사용량)를 가장 많이 쓰는** 프로세스의 **PID** 를 `/tmp/mem_pid.txt` 에 저장하세요. (번호만, 이 프로세스는 끄면 안 됩니다)\n\n나머지 프로세스는 계속 돌고 있어야 합니다.',
     '`ps` 는 출력할 열을 직접 고르고 특정 열로 정렬할 수 있습니다. CPU 사용률과 실제 메모리(RSS) 열을 각각 기준으로 정렬해 보세요.',
     "ps -eo pid,pcpu,rss,args --sort=-pcpu | head -n 5\nps -eo pid,pcpu,rss,args --sort=-rss | head -n 5\n# CPU 1위(batch) 를 끝낸다\nkill $(ps -eo pid=,args= --sort=-pcpu | awk '/svc\\// {print $1; exit}')\n# 메모리 1위(cache) 의 PID 를 저장한다\nps -eo pid=,args= --sort=-rss | awk '/svc\\// {print $1; exit}' > /tmp/mem_pid.txt\ncat /tmp/mem_pid.txt\n\n# --sort=-열이름 은 큰 값부터. pcpu 는 CPU 사용률, rss 는 실제 메모리(KB). vsz(가상 크기)는 부풀려 보이는 경우가 많아 메모리 판단에는 rss 가 낫다. 끝낸 프로세스가 잠깐 ps 에 [perl] <defunct> 로 남아 보일 수 있는데 이미 끝난 것이다",
     HOGS, [chk('CPU 를 가장 많이 쓰던 프로세스가 끝났다', ALIVE + r'''! alive $(cat /var/lib/.lab/batch.pid)'''),
            chk('메모리 1위 프로세스의 PID 를 기록했다', r'''[ "$(tr -dc 0-9 < /tmp/mem_pid.txt 2>/dev/null)" = "$(cat /var/lib/.lab/cache.pid)" ]'''),
            chk('나머지 프로세스는 계속 돌고 있다', ALIVE + r'''alive $(cat /var/lib/.lab/cache.pid) && alive $(cat /var/lib/.lab/indexer.pid)''')])
# 2
b.nt('돌고 있는 프로세스의 환경 변수와 작업 폴더 읽기',
     '`gateway.pl` 이라는 프로세스가 백그라운드에서 돌고 있습니다. 누가 어떤 환경으로 띄웠는지 아무도 모릅니다. 실행 중인 이 프로세스를 직접 들여다보고 알아내세요.\n\n- 환경 변수 `APP_ENV` 의 **값**을 `/tmp/gw_env.txt` 에\n- 프로세스의 **현재 작업 폴더** 경로를 `/tmp/gw_cwd.txt` 에\n\n(각각 값만 한 줄로)',
     '실행 중인 프로세스의 정보는 `/proc/PID/` 아래에 파일로 보입니다. 환경 변수는 글자들이 줄바꿈이 아닌 다른 구분 문자로 이어져 있어 그대로 보면 한 덩어리처럼 보입니다. 작업 폴더는 링크로 되어 있습니다.',
     "P=$(pgrep -f 'perl /srv/lab/[g]ateway.pl')\ntr '\\0' '\\n' < /proc/$P/environ | sed -n 's/^APP_ENV=//p' > /tmp/gw_env.txt\nreadlink /proc/$P/cwd > /tmp/gw_cwd.txt\ncat /tmp/gw_env.txt /tmp/gw_cwd.txt\n\n# /proc/PID/environ 은 NUL 문자로 구분되어 있어 tr 로 줄바꿈으로 바꿔 읽는다. cwd 는 심볼릭 링크라 readlink 로 읽는다. 프로세스를 띄운 쪽의 쉘에서 바꾼 값은 보이지 않고 시작 시점의 환경이 보인다",
     GATEWAY, [chk('APP_ENV 값을 저장했다', r'''p=$(cat /var/lib/.lab/gw.pid); v=$(tr '\0' '\n' < /proc/$p/environ | sed -n 's/^APP_ENV=//p'); [ -n "$v" ] && [ "$(tr -d '[:space:]' < /tmp/gw_env.txt 2>/dev/null)" = "$v" ] && [ "$(wc -l < /tmp/gw_env.txt)" -le 1 ]'''),
               chk('작업 폴더 경로를 저장했다', r'''p=$(cat /var/lib/.lab/gw.pid); d=$(readlink /proc/$p/cwd); [ -n "$d" ] && [ "$(tr -d '[:space:]' < /tmp/gw_cwd.txt 2>/dev/null)" = "$d" ] && [ "$(wc -l < /tmp/gw_cwd.txt)" -le 1 ]''')])
# 3
b.nt('vmstat 샘플 계산하기',
     '장애 때 받아 둔 `vmstat 1 10` 출력이 `/srv/lab/vmstat.txt` 에 있습니다. 첫 두 줄은 제목입니다. 데이터 10줄로 다음을 계산해 저장하세요. (숫자만)\n\n- CPU 유휴율(`id`)의 **평균** → `/tmp/idle_avg.txt`\n- I/O 대기(`wa`)의 **최댓값** → `/tmp/wa_max.txt`\n- 디스크로 **스왑 입출력이 있었던**(`si` 또는 `so` 가 0 보다 큰) **줄 수** → `/tmp/swap_rows.txt`',
     '열 이름은 둘째 줄에 있고 열 번호는 거기서 셀 수 있습니다. 제목 두 줄을 건너뛰는 조건과 합계·최댓값·개수를 한 번에 모으는 방법을 `awk` 로 생각해 보세요.',
     "awk 'NR>2 {s+=$15; if ($16>m) m=$16; if ($7>0 || $8>0) c++} END {print s/(NR-2) > \"/tmp/idle_avg.txt\"; print m > \"/tmp/wa_max.txt\"; print c+0 > \"/tmp/swap_rows.txt\"}' /srv/lab/vmstat.txt\ncat /tmp/idle_avg.txt /tmp/wa_max.txt /tmp/swap_rows.txt\n\n# NR>2 로 제목 두 줄을 건너뛴다. id 는 15번째, wa 는 16번째, si·so 는 7·8번째 열. 평균은 합계를 줄 수(NR-2)로 나눈다. 제목을 포함하면 평균이 틀어진다",
     VMSTAT, [chk('유휴율 평균이 맞다', r'''e=$(awk 'NR>2 {s+=$15; n++} END{print s/n}' /srv/lab/vmstat.txt); [ -s /tmp/idle_avg.txt ] && [ "$(awk '{print $1+0}' /tmp/idle_avg.txt)" = "$e" ]'''),
              chk('I/O 대기 최댓값이 맞다', r'''e=$(awk 'NR>2 && $16>m {m=$16} END{print m}' /srv/lab/vmstat.txt); [ -s /tmp/wa_max.txt ] && [ "$(awk '{print $1+0}' /tmp/wa_max.txt)" = "$e" ]'''),
              chk('스왑 입출력 줄 수가 맞다', r'''e=$(awk 'NR>2 && ($7>0 || $8>0) {c++} END{print c+0}' /srv/lab/vmstat.txt); [ -s /tmp/swap_rows.txt ] && [ "$(awk '{print $1+0}' /tmp/swap_rows.txt)" = "$e" ]''')])
# 4
b.nt('경로별 평균 응답 시간 상위 3개',
     '`/srv/lab/access.log` 는 `IP 메서드 경로 상태코드 응답시간(ms)` 순서의 공백 구분 로그입니다(제목 줄 없음). 시간 초과로 응답 시간이 **`-`** 로 찍힌 줄이 있는데, 이런 줄은 **평균 계산에서 빼야** 합니다.\n\n**경로별 평균 응답 시간**을 구해 평균이 **큰 순서대로 상위 3개**를 `/tmp/slow_top3.txt` 에 한 줄에 `경로 평균` 모양으로 저장하세요. (평균은 정수로 떨어지게 설계된 데이터입니다)',
     '합계와 개수를 경로별로 따로 모은 뒤 나눕니다. 정렬은 `awk` 밖에서 `sort` 에 맡기면 편합니다. 숫자가 아닌 값이 든 줄을 거르는 조건도 필요합니다.',
     "awk '$5 != \"-\" {s[$3]+=$5; n[$3]++} END {for (p in s) printf \"%s %d\\n\", p, s[p]/n[p]}' /srv/lab/access.log | sort -k2 -nr | head -n 3 > /tmp/slow_top3.txt\ncat /tmp/slow_top3.txt\n\n# 배열 두 개(합계 s, 개수 n)를 경로로 모으고 END 에서 나눈다. sort -k2 -nr 은 둘째 칸을 숫자로 큰 순서. 결측값(-)을 0 으로 세면 평균이 낮아져 틀린다",
     ACCESS, [chk('상위 3개가 평균 큰 순서로 맞다', r'''e=$(awk '$5 != "-" {s[$3]+=$5; n[$3]++} END{for(p in s) print p, int(s[p]/n[p])}' /srv/lab/access.log | sort -k2 -nr | head -n 3); a=$(awk '{print $1, $2+0}' /tmp/slow_top3.txt 2>/dev/null); [ -n "$a" ] && [ "$a" = "$e" ]''')])
# 5
b.nt('설정 파일 세 군데를 sed 로 한 번에 고치기',
     '`/srv/lab/app.conf` 를 **sed 로 파일 안에서 직접** 아래처럼 고치세요. 다른 줄은 건드리지 않습니다.\n\n1. 줄 전체가 `Debug=on` 인 줄을 **주석 처리**하세요(맨 앞에 `#` 만 붙입니다). 설명 주석 안에 적힌 `Debug=on` 글자는 그대로 둡니다.\n2. `[logging]` 줄 **바로 다음**에 `level=warn` 줄을 넣으세요.\n3. `# BEGIN legacy` 줄부터 `# END legacy` 줄까지(두 줄 포함) **블록 전체를 삭제**하세요.',
     '줄의 처음과 끝을 고정해서 찾는 방법, 찾은 줄 뒤에 줄을 덧붙이는 명령, 시작 패턴과 끝 패턴 사이를 지우는 명령이 각각 있습니다. `-e` 로 여러 개를 이어 줄 수 있습니다.',
     "cp /srv/lab/app.conf /tmp/app.conf.orig\nsed -i -e 's/^Debug=on$/#&/' -e '/^\\[logging\\]$/a level=warn' -e '/^# BEGIN legacy$/,/^# END legacy$/d' /srv/lab/app.conf\ndiff /tmp/app.conf.orig /srv/lab/app.conf\n\n# s/^Debug=on$/#&/ : 앵커로 줄 전체가 같은 줄만, & 는 매치된 글자 전체. a 는 매치된 줄 뒤에 추가, 범위 d 는 시작~끝 패턴 사이 삭제. 앵커 없이 s/Debug=on/#&/ 로 하면 설명 주석까지 바뀐다",
     CONF, [chk('Debug=on 줄만 주석 처리했다', r'''grep -qx '#Debug=on' /srv/lab/app.conf && ! grep -qx 'Debug=on' /srv/lab/app.conf && grep -qx '# Debug=on prints verbose logs' /srv/lab/app.conf'''),
            chk('[logging] 바로 다음에 level=warn 이 있다', r'''[ "$(grep -A1 -x '\[logging\]' /srv/lab/app.conf | tail -n 1)" = 'level=warn' ] && [ "$(grep -c '^level=warn$' /srv/lab/app.conf)" -eq 1 ]'''),
            chk('legacy 블록이 통째로 없어졌다', r'''! grep -q -e LegacyMode -e OldPort -e 'BEGIN legacy' -e 'END legacy' /srv/lab/app.conf'''),
            chk('나머지 줄은 그대로다', r'''[ "$(cat /srv/lab/app.conf)" = "$(printf '# app settings\n# Debug=on prints verbose logs\n#Debug=on\nTimeout=30\n\n[logging]\nlevel=warn\nfile=/var/log/app.log\n\n[web]\nport=8080\n')" ]''')])
# 6
b.nt('setuid 파일 점검하고 허용 목록 밖은 정리하기',
     '`/srv/lab/audit` 아래에 실행 파일들이 있고, 그중 일부에 **setuid 비트**가 켜져 있습니다. 보안 점검입니다.\n\n1. setuid 가 켜진 파일을 **모두 찾아** 전체 경로를 한 줄에 하나씩 `/tmp/suid_found.txt` 에 저장하세요.\n2. `/srv/lab/suid_allow.txt` 에 적힌 허용 파일이 **아닌** 파일은 setuid 비트**만** 제거하세요. 다른 권한 비트(setgid 포함)와 파일 자체는 그대로 두고, 허용된 파일은 건드리지 마세요.\n\n(setgid 만 켜진 파일은 setuid 파일이 아닙니다)',
     '`find` 의 권한 조건으로 특정 비트가 켜진 파일을 고를 수 있습니다. 비트를 제거할 때는 숫자로 통째로 덮어쓰지 말고 특정 비트만 끄는 방식을 쓰세요.',
     "find /srv/lab/audit -type f -perm -4000 | sort > /tmp/suid_found.txt\ncat /tmp/suid_found.txt\nwhile IFS= read -r f; do grep -qxF \"$f\" /srv/lab/suid_allow.txt || chmod u-s \"$f\"; done < /tmp/suid_found.txt\nfind /srv/lab/audit -type f -exec stat -c '%a %n' {} +\n\n# -perm -4000 은 \"4000 비트가 켜져 있으면\"(다른 비트는 무관). chmod u-s 는 setuid 만 끄므로 6755 는 2755 가 된다. chmod 755 로 덮으면 setgid 까지 사라진다",
     SUID, [chk('setuid 파일 목록을 빠짐없이 저장했다', r'''e=$(printf '%s\n' '/srv/lab/audit/bin/custom tool' /srv/lab/audit/bin/helper /srv/lab/audit/bin/mount2 /srv/lab/audit/bin/ping2 /srv/lab/audit/opt/legacy/oldsu /srv/lab/audit/opt/legacy/upload.cgi | sort); [ -s /tmp/suid_found.txt ] && [ "$(sort -u /tmp/suid_found.txt)" = "$e" ]'''),
            chk('허용된 파일만 setuid 로 남았다', r'''[ "$(find /srv/lab/audit -type f -perm -4000 | sort)" = "$(sort /srv/lab/suid_allow.txt)" ] && [ "$(stat -c %a /srv/lab/audit/bin/ping2)" = 4755 ] && [ "$(stat -c %a /srv/lab/audit/bin/mount2)" = 4755 ]'''),
            chk('다른 권한 비트는 그대로다', r'''[ "$(stat -c %a /srv/lab/audit/bin/helper)" = 750 ] && [ "$(stat -c %a '/srv/lab/audit/bin/custom tool')" = 711 ] && [ "$(stat -c %a /srv/lab/audit/opt/legacy/oldsu)" = 755 ] && [ "$(stat -c %a /srv/lab/audit/opt/legacy/upload.cgi)" = 2755 ] && [ "$(stat -c %a /srv/lab/audit/bin/backup)" = 2755 ] && [ "$(stat -c %a /srv/lab/audit/bin/report)" = 755 ]''')])
# 7
b.nt('umask 만으로 알맞은 권한을 만드는 스크립트',
     '배포 스크립트 `/srv/lab/mkrelease.sh` 를 **직접 작성**하세요. 이 스크립트는 다음을 만듭니다.\n\n- 폴더 `/srv/lab/out` (권한 **750**)\n- 그 안의 파일 `/srv/lab/out/report.txt` (내용은 `ok`, 권한 **640**)\n\n단, 스크립트 안에서 **`chmod` 를 쓰지 말고** `umask` 로 해결하세요. 스크립트는 누가 어떤 umask 로 실행하든 같은 결과가 나와야 합니다.',
     '새로 만들 때의 기본 권한(폴더는 777, 파일은 666)에서 umask 로 지정한 비트가 빠집니다. 원하는 결과에서 거꾸로 계산해 보세요. 스크립트 맨 위에서 설정하면 이후 만들어지는 것에 모두 적용됩니다.',
     "cat > /srv/lab/mkrelease.sh <<'EOF'\n#!/bin/bash\numask 027\nmkdir /srv/lab/out\necho ok > /srv/lab/out/report.txt\nEOF\nbash /srv/lab/mkrelease.sh\nstat -c '%a %n' /srv/lab/out /srv/lab/out/report.txt\n\n# 폴더 777 & ~027 = 750, 파일 666 & ~027 = 640. umask 027 은 그룹의 쓰기와 기타 사용자의 모든 권한을 막는다. 스크립트 안에서 바꾼 umask 는 그 스크립트(자식 프로세스)에만 적용되고 호출한 쉘에는 영향이 없다",
     UMASK, [chk('폴더 권한이 750 이다', r'''rm -rf /srv/lab/out; (umask 022; bash /srv/lab/mkrelease.sh >/dev/null 2>&1); [ -d /srv/lab/out ] && [ "$(stat -c %a /srv/lab/out)" = 750 ]'''),
             chk('파일 내용과 권한이 맞다(640)', r'''rm -rf /srv/lab/out; (umask 022; bash /srv/lab/mkrelease.sh >/dev/null 2>&1); [ "$(cat /srv/lab/out/report.txt 2>/dev/null)" = ok ] && [ "$(stat -c %a /srv/lab/out/report.txt)" = 640 ]'''),
             chk('호출한 쪽의 umask 가 달라도 같은 결과다', r'''rm -rf /srv/lab/out; (umask 077; bash /srv/lab/mkrelease.sh >/dev/null 2>&1); [ "$(stat -c %a /srv/lab/out 2>/dev/null)" = 750 ] && [ "$(stat -c %a /srv/lab/out/report.txt 2>/dev/null)" = 640 ]'''),
             chk('스크립트에서 chmod 를 쓰지 않았다', r'''[ -s /srv/lab/mkrelease.sh ] && ! sed 's/#.*//' /srv/lab/mkrelease.sh | grep -Eq 'chmod|install[[:space:]].*-[a-zA-Z]*m|mkdir[[:space:]].*-[a-zA-Z]*m'; r=$?; rm -rf /srv/lab/out; exit $r''')])
# 8
b.nt('한 번의 실행 결과를 두 로그에 동시에 이어 쓰기',
     '`/srv/lab/gen.sh` 를 **딱 한 번만** 실행하면서, 그 출력(**표준 출력과 표준 오류 모두**)을 `/srv/lab/log/a.log` 와 `/srv/lab/log/b.log` **두 파일에 모두 이어 쓰세요**. 기존 내용은 지우면 안 되고, 화면에도 그대로 나와야 합니다. 스크립트가 실행될 때마다 `/srv/lab/gen.count` 에 한 줄씩 쌓이니, 두 번 실행하면 안 됩니다.',
     '출력을 파이프로 받아 화면과 파일에 동시에 보내는 명령이 있고, 파일 인자를 여러 개 줄 수 있습니다. 덮어쓰지 않으려면 옵션이 필요하고, 표준 오류는 파이프에 따로 합쳐 줘야 합니다.',
     "/srv/lab/gen.sh 2>&1 | tee -a /srv/lab/log/a.log /srv/lab/log/b.log\ncat /srv/lab/log/a.log\n\n# tee 는 표준 입력을 화면과 인자로 준 모든 파일에 보낸다. -a 는 이어 쓰기(없으면 덮어쓴다). 2>&1 로 오류를 표준 출력에 합쳐야 파이프로 들어간다",
     TEE, [chk('두 로그 모두 기존 내용 뒤에 출력이 이어 쓰였다', r'''e=$(printf -- '--- previous ---\nstep1 ok\nwarn: slow disk\nstep2 ok\n'); [ "$(cat /srv/lab/log/a.log)" = "$e" ] && [ "$(cat /srv/lab/log/b.log)" = "$e" ]'''),
           chk('스크립트는 한 번만 실행했다', r'''[ "$(wc -l < /srv/lab/gen.count 2>/dev/null)" = 1 ]''')])
# 9
b.choice('load average 해석', '코어가 4개인 서버에서 `uptime` 이 `load average: 9.1, 4.2, 1.3` 을 보여 줍니다. 가장 알맞은 해석은?', '세 숫자는 각각 최근 몇 분의 평균인지, 그리고 코어 수와 견주면 어떤 뜻인지 생각해 보세요.',
         ['최근 1분 부하가 코어 수의 두 배를 넘어, 부하가 급증하는 중이다', '최근 15분 부하가 가장 높았고, 지금은 빠르게 내려가는 중이다', '세 값이 모두 코어 수 이하라서, CPU 에는 여유가 있는 상태이다', '이 값은 CPU 사용률의 백분율이므로, 910% 로 읽어야 하는 값이다'], 0,
         '세 숫자는 최근 1분·5분·15분 평균 실행 대기(실행 중 + 기다리는) 프로세스 수입니다. 코어가 4개인데 1분 값이 9.1 이면 코어당 2개 넘게 대기 중이고, 15분 값 1.3 보다 훨씬 커서 방금 부하가 급증한 것입니다. 값이 줄어드는 모양(예: 1.3, 4.2, 9.1)이면 반대로 부하가 식는 중입니다. 백분율이 아니라 대기열 길이입니다. 디스크 대기(D 상태)도 포함되므로 CPU 가 한가해도 높을 수 있습니다.')
# 10
b.fill('줄 범위만 출력하기', '로그 파일에서 **5번째 줄부터 10번째 줄까지**만 출력하려고 합니다(자동 출력은 끕니다). 빈칸을 채우세요.', '`-n` 은 자동 출력을 끕니다. 범위는 두 줄 번호를 구분 문자로 잇고 끝에 출력 명령 글자를 붙입니다.',
       "sed -n '{0}' app.log", ['5,10p', '5-10p', '5:10p', '5..10p', '5,10d'], [0],
       'sed 의 주소 범위는 `시작,끝` 이고 뒤에 명령 글자를 붙입니다. p 는 출력이라 -n 과 함께 쓰면 그 범위만 보입니다. `5-10p`, `5:10p`, `5..10p` 는 sed 문법이 아니고, `5,10d` 는 그 범위를 지우는 명령이라 반대로 나머지만 출력됩니다(-n 이 있으면 아무것도 안 나옵니다).')
# 11
b.order('새 cron 작업을 안전하게 도입하기', '새 정기 작업을 `/etc/cron.d` 에 올리려고 합니다. 한 단계도 건너뛰지 말고 다음 순서대로 놓으세요. 먼저 손으로 성공을 확인한 뒤에 자동화하고, 자동화한 뒤에는 실제로 돌았는지 로그로 확인합니다.', '자동화하기 전에 해야 할 일, 자동화하는 일, 자동화한 뒤에 해야 할 일로 나눠 보세요.',
        ['다음 실행 시각이 지난 뒤 로그 파일을 열어 실제로 돌았고 오류가 없는지 확인한다', '/etc/cron.d 에 root 소유·권한 644 로 파일을 둔다', '명령을 풀 경로로 터미널에서 직접 실행해 성공하는지 확인한다', '시간 5칸·사용자·풀 경로 명령에 출력과 오류를 로그 파일로 이어 쓰는 리다이렉션을 붙인 줄을 쓴다'], [2, 3, 1, 0],
        '먼저 터미널에서 풀 경로로 직접 돌려 명령 자체가 되는지 확인합니다(cron 은 PATH 가 짧아 풀 경로가 안전). 그다음 시간·사용자·명령과 로그 리다이렉션이 든 줄을 쓰고, /etc/cron.d 에는 root 소유에 쓰기 권한이 소유자뿐인 644 로 둬야 cron 이 읽습니다(권한이 느슨하거나 소유자가 다르면 무시됩니다). 마지막에 실행 시각이 지나고 로그에서 실제 실행과 오류 여부를 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# PID 를 찾는다
pgrep -af gateway.pl

''' + EX + '''# 환경 변수는 NUL 문자로 끊겨 있어 줄바꿈으로 바꿔 본다
tr '\\0' '\\n' < /proc/20/environ | grep APP_ENV
echo canary-7 > /tmp/gw_env.txt

# 작업 폴더는 cwd 라는 링크가 가리킨다
readlink /proc/20/cwd > /tmp/gw_cwd.txt
cat /tmp/gw_cwd.txt

# environ 은 프로세스를 띄운 순간의 값이다. 다른 계정의 프로세스는 root 만 읽을 수 있다''',
})

if __name__ == '__main__':
    preview(b)
