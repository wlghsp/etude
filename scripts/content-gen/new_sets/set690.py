import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 690: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 5. 앞의 642·652·668·680 과 다른 각도로 프로세스 격리 설정·cron.daily 이름 규칙·sed 멱등 편집/줄 잇기·awk 문단 모드/백분위/칸 가리기/키별 파일 분리를 손으로 해 본다.
# 비교한 기존 세트(리눅스 터미널 전체 + 같은 단원 퀴즈 + 형제 파일 641~689):
#  642(좀비·renice·ulimit -n·setgid/sticky·cron.d 줄·xargs -0·sed ini 구간·awk IP 합계), 652(ps --sort·/proc environ·vmstat·awk 평균·sed 여러 곳·setuid·umask·tee),
#  668(awk NR==FNR 조인·-v 보고서·sed 블록 추출·tac 대신 sed·날짜 모양 바꾸기·cron 다음 실행·nice 의 utime), 680(diskstats·loadavg·MemAvailable·/proc stat·ulimit -t·nohup·sed -i.bak·awk -F 정규식),
#  678(가장 오래 돈 프로세스·STOP/CONT·사용자별 kill·stat), 681(limits.d·prlimit·capability·sudoers), 658~662·669·676(find·sort·고정폭 cut·getopts 류·IFS 로그 자르기 등), 649/650/651/677(timeout·재시도·flock 류 가드·pipefail).
# 새로운 점:
#  1 이미 도는 배치 프로세스에 oom_score_adj·taskset·ionice 를 걸어 이웃(DB 흉내)을 보호 — 642 는 renice, 681 은 prlimit/capability 라서 다른 자원 축이다
#  2 /etc/cron.daily 에 넣었는데 안 도는 스크립트: run-parts 의 이름 규칙(점 든 이름 제외)과 실행 비트 — 642·652 는 cron.d 의 줄 형식이었다
#  3 sed 로 멱등한 설정 보장(있으면 값 교체, 없으면 listen 줄 뒤에 삽입, 두 번 돌려도 한 줄) — 652 는 한 번 치환, 680 은 -i.bak 되돌리기라서 a 명령·분기가 새롭다
#  4 sed 레이블 루프로 \ 로 이어진 줄을 한 줄로 — 668 의 줄 뒤집기(보류 공간)와 다르고 joined() 채점 도우미가 하는 일을 직접 만든다
#  5 awk 백분위(p95): 정렬 후 순위 계산 — 652 는 평균이다. 숫자 정렬과 올림 순위가 함정
#  6 awk RS="" 문단 모드로 칸 순서가 제각각인 key: value 블록 읽기 — 지금까지 awk 는 모두 한 줄 한 레코드였다
#  7 awk 칸을 고쳐 다시 쓸 때의 OFS 와 구분자 — 읽기만 하던 앞 세트와 달리 레코드를 바꿔 출력
#  8 awk 의 print > 파일 로 키별 파일 분리(재실행해도 이어 붙지 않기) — 앞 세트는 모두 표준 출력 한 곳
# 학습자는 root (etude-linux, Ubuntu 22.04, awk=mawk, sed=GNU 4.8). 체크의 프로세스 확인은 PID 파일로 한다. 이 세트는 LANG 에 의존하지 않는다.
# 한계: taskset 검사는 컨테이너에 CPU 가 둘 이상 있다고 가정한다(1개뿐이면 0번 고정이 처음부터 만족돼 무행동 실패가 깨진다).

CLEAN = ("for f in /srv/lab/*.pid; do kill $(cat $f) 2>/dev/null; done; pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.p* /tmp/.o* /tmp/.t* /tmp/.m* /tmp/.c* /tmp/.d* /tmp/.s* /tmp/.u*; "
         "rm -f /etc/cron.daily/backup /etc/cron.daily/backup.dpkg-old /etc/cron.daily/cleanup /etc/cron.daily/cleanup.sh /etc/cron.daily/report /etc/cron.daily/db-dump; mkdir -p /srv/lab")

NEIGHBOR = CLEAN + r"""
printf '#!/bin/bash\nwhile true; do sleep 1; done\n' > /srv/lab/batch.sh
cp /srv/lab/batch.sh /srv/lab/dbsim.sh
bash /srv/lab/batch.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/batch.pid
bash /srv/lab/dbsim.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/dbsim.pid
sleep 1
awk '{print $22}' /proc/$(cat /srv/lab/batch.pid)/stat > /srv/lab/batch.start"""

DAILY = CLEAN + r"""
printf '#!/bin/sh\n# lab-backup\necho backup\n' > /etc/cron.daily/backup; chmod 755 /etc/cron.daily/backup
printf '#!/bin/sh\n# lab-cleanup\necho cleanup\n' > /etc/cron.daily/cleanup.sh; chmod 755 /etc/cron.daily/cleanup.sh
printf '#!/bin/sh\n# lab-report\necho report\n' > /etc/cron.daily/report; chmod 644 /etc/cron.daily/report
printf '#!/bin/sh\n# lab-dump\necho dump\n' > /etc/cron.daily/db-dump; chmod 755 /etc/cron.daily/db-dump
printf '#!/bin/sh\n# lab-old\necho old\n' > /etc/cron.daily/backup.dpkg-old; chmod 755 /etc/cron.daily/backup.dpkg-old
for n in backup cleanup.sh report db-dump; do md5sum < /etc/cron.daily/$n; done > /srv/lab/orig.sum"""

CONF = CLEAN + r"""
cat > /srv/lab/a.conf <<'EOF'
[server]
listen=0.0.0.0:8080
timeout=30
EOF
cat > /srv/lab/b.conf <<'EOF'
[server]
listen=0.0.0.0:9090
timeout=10
max_conn=50
EOF"""

UNIT = CLEAN + r"""
cat > /srv/lab/svc.ini <<'EOF'
Description=sample worker
ExecStart=/usr/bin/worker \
    --port 8080 \
    --workers 4
Restart=always
Environment=PATH=C:\temp
Note=first \
  second
EOF"""

LAT = CLEAN + r"""
awk 'BEGIN { for (i = 1; i <= 50; i++) print (i * 37) % 101 + (i % 7 == 0 ? 400 : 0) + (i == 9 ? 3 : 0) }' > /srv/lab/lat.txt"""

INV = CLEAN + r"""
cat > /srv/lab/inv.txt <<'EOF'
host: web01
ip: 192.0.2.11
state: up
disk: 71%

host: db01
state: down
disk: 40%
ip: 192.0.2.12

disk: 93%
state: up
host: cache01
note: shutdown scheduled

ip: 192.0.2.14
host: batch01
disk: 9%
state: up

host: web02
state: up
disk: 90%
EOF"""

MEMBERS = CLEAN + r"""
printf 'id\tname\tphone\tteam\n1\tKim Minsu\t010-1234-5678\tinfra\n2\tLee Yuna\t010-234-9876\tdev\n3\tPark Joon Ho\t\tops\n4\tChoi Seo\t011-9999-0001\tdev\n' > /srv/lab/members.tsv"""

EVENTS = CLEAN + r"""
awk 'BEGIN { split("alpha beta gamma delta eps zeta eta theta iota kappa lambda mu", h, " ");
  for (i = 1; i <= 40; i++) { n = (i * 5) % 12 + 1; printf "%s %s event %d from batch\n", h[n], (i % 3 ? "INFO" : "WARN"), i } }' > /srv/lab/events.log"""

b = SetBuilder(690, '운영 도구 손연습 5: 이웃 보호 설정, cron.daily 이름 규칙, sed 멱등 편집·줄 잇기, awk 백분위·문단 모드·칸 가리기·키별 파일 분리',
               '앞 단원에서 한 줄씩 읽어 본 성능·스케줄·sed·awk 를 터미널에서 직접 해 봅니다. 이미 돌고 있는 배치 작업에 OOM 우선순위·CPU 코어·디스크 우선순위를 걸어 DB 를 보호하고, /etc/cron.daily 에 넣었는데 안 도는 스크립트를 run-parts 로 찾아 고칩니다. sed 로는 두 번 돌려도 같은 결과가 나오는 설정 보장 스크립트와 역슬래시로 이어진 줄을 합치는 스크립트를, awk 로는 95번째 백분위, 문단 단위 레코드 읽기, 전화번호 가운데 가리기, 호스트별 파일 분리를 만듭니다.',
               'linux', '리눅스', 53, 28, '🛠️',
               [{"title": "proc(5) - oom_score_adj", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "taskset(1)", "url": "https://man7.org/linux/man-pages/man1/taskset.1.html"},
                {"title": "ionice(1)", "url": "https://man7.org/linux/man-pages/man1/ionice.1.html"},
                {"title": "run-parts(8)", "url": "https://manpages.debian.org/run-parts"},
                {"title": "GNU sed: Branching and flow control", "url": "https://www.gnu.org/software/sed/manual/html_node/Branching-and-flow-control.html"},
                {"title": "GNU awk: Multiple-Line Records", "url": "https://www.gnu.org/software/gawk/manual/html_node/Multiple-Line.html"}], 690)

# 1
b.nt('배치 작업을 순한 이웃으로 만들기: OOM 점수·코어·디스크 우선순위',
     '한 서버에서 배치 작업(`/srv/lab/batch.sh`, PID 는 `/srv/lab/batch.pid`)과 DB 흉내 프로세스(`/srv/lab/dbsim.sh`, PID 는 `/srv/lab/dbsim.pid`)가 같이 돕니다. **배치 프로세스를 끄거나 다시 띄우지 말고** 지금 도는 그대로 아래 셋을 걸어 주세요.\n\n- 메모리가 모자랄 때 커널이 **먼저 희생시키도록**: OOM 조정값을 **500 이상**으로\n- **0번 CPU 코어 하나**에만 올라가도록\n- 디스크 I/O 는 다른 일이 없을 때만 쓰는 **idle 등급**으로\n\nDB 흉내 프로세스는 아무것도 바꾸면 안 됩니다.',
     'PID 를 알고 있으니 /proc/PID 아래 파일과 util-linux 의 도구들로 풀립니다. 이름이 비슷한 nice 는 CPU 경쟁의 가중치일 뿐입니다.',
     "P=$(cat /srv/lab/batch.pid)\necho 500 > /proc/$P/oom_score_adj     # 또는 choom -p $P -n 500\ntaskset -cp 0 $P\nionice -c 3 -p $P\n\n# 확인: cat /proc/$P/oom_score_adj; taskset -cp $P; ionice -p $P\n# oom_score_adj 는 -1000~1000 이고 클수록 OOM killer 가 먼저 고른다. 양수로 올리는 것은 누구나 가능하지만 음수(보호)는 CAP_SYS_RESOURCE 가 필요하다\n# taskset 은 \"어느 코어에서 돌 수 있나\", nice 는 \"경쟁할 때 얼마나 양보하나\", ionice 는 디스크 큐의 우선순위다",
     NEIGHBOR, [chk('배치 프로세스가 처음 그 프로세스 그대로 살아 있다', 'p=$(cat /srv/lab/batch.pid); [ -r /proc/$p/cmdline ] && tr "\\0" " " < /proc/$p/cmdline | grep -q "batch[.]sh" && [ "$(awk "{print \\$22}" /proc/$p/stat)" = "$(cat /srv/lab/batch.start)" ]'),
                chk('배치 프로세스의 OOM 조정값이 500 이상이다', 'p=$(cat /srv/lab/batch.pid); v=$(cat /proc/$p/oom_score_adj 2>/dev/null); [ -n "$v" ] && [ "$v" -ge 500 ]'),
                chk('배치 프로세스가 코어 하나(0번)에만 올라 있다', 'p=$(cat /srv/lab/batch.pid); [ "$(taskset -cp $p 2>/dev/null | sed "s/.*: //")" = 0 ]'),
                chk('배치 프로세스의 디스크 우선순위가 idle 이다', 'p=$(cat /srv/lab/batch.pid); ionice -p $p > /tmp/.o1 2>&1; grep -q "^idle" /tmp/.o1'),
                chk('DB 흉내 프로세스는 그대로다 (OOM 0, 모든 코어, idle 아님)',
                    'd=$(cat /srv/lab/dbsim.pid); [ "$(cat /proc/$d/oom_score_adj 2>/dev/null)" = 0 ] && [ "$(taskset -cp $d | sed "s/.*: //")" != 0 ] && ionice -p $d > /tmp/.o2 2>&1 && ! grep -q "^idle" /tmp/.o2')])
# 2
b.nt('cron.daily 에 넣었는데 안 도는 스크립트 고치기',
     '`/etc/cron.daily` 에 작업 네 개를 올렸는데 `backup`, `db-dump` 만 돌고 `cleanup`, `report` 는 도는 흔적이 없습니다. `run-parts --test /etc/cron.daily` (실행 없이 "돌 목록"만 보여 줍니다)에 네 작업이 **`backup`, `cleanup`, `report`, `db-dump` 이름 그대로** 모두 나오도록 고치세요.\n\n- 스크립트 내용은 그대로 둡니다 (지우고 새로 쓰지 않기)\n- 옛 백업 파일 `backup.dpkg-old` 는 **계속 목록에 나오지 않아야** 합니다',
     '목록에 안 나오는 파일은 이름 규칙이나 파일 권한 중 하나에서 걸립니다. 어느 쪽인지는 파일마다 다릅니다. ls -l 로 먼저 보세요.',
     "ls -l /etc/cron.daily\nmv /etc/cron.daily/cleanup.sh /etc/cron.daily/cleanup   # 이름에 점이 있으면 run-parts 가 건너뛴다\nchmod +x /etc/cron.daily/report                       # 실행 권한이 없으면 건너뛴다\nrun-parts --test /etc/cron.daily\n\n# run-parts 는 이름이 영문자·숫자·밑줄·하이픈뿐이고 실행 가능한 파일만 돈다. 그래서 .sh 확장자나 .dpkg-old 같은 꼬리표가 붙은 파일은 일부러 걸러진다\n# backup.dpkg-old 를 backup 으로 덮어쓰거나 실행 권한을 빼면 내용이 달라지거나 작업이 사라진다",
     DAILY, [chk('네 작업이 모두 run-parts 목록에 나온다', 'run-parts --test /etc/cron.daily > /tmp/.o1 2>&1; for n in backup cleanup report db-dump; do grep -qx "/etc/cron.daily/$n" /tmp/.o1 || exit 1; done'),
             chk('스크립트 내용이 그대로다', 'for n in backup cleanup report db-dump; do md5sum < /etc/cron.daily/$n; done > /tmp/.o3 2>/dev/null; cmp -s /tmp/.o3 /srv/lab/orig.sum'),
             chk('옛 백업 파일은 목록에 나오지 않는다', 'run-parts --test /etc/cron.daily > /tmp/.o1 2>&1; ! grep -q "dpkg-old" /tmp/.o1 && grep -q lab-old /etc/cron.daily/backup.dpkg-old')])
# 3
b.nt('두 번 돌려도 한 줄: max_conn 설정 보장 스크립트',
     '`/tmp/ensure.sh` 를 만드세요. 사용법은 `bash /tmp/ensure.sh 설정파일` 입니다.\n\n- 파일에 `max_conn=` 으로 시작하는 줄이 있으면 **그 줄의 값**을 `200` 으로 바꿉니다 (줄 위치는 그대로).\n- 없으면 `listen=` 으로 시작하는 줄 **바로 아래**에 `max_conn=200` 한 줄을 넣습니다.\n- **두 번, 세 번 돌려도 결과가 같아야** 합니다 (줄이 늘어나면 안 됩니다).\n- `#` 으로 주석 처리된 `# max_conn=10` 줄은 "있는 줄"로 세지 않고 건드리지도 않습니다.\n\n`/srv/lab/a.conf`(줄이 없음)와 `/srv/lab/b.conf`(이미 `max_conn=50`)로 연습해 보세요. 채점은 다른 파일로 실행해 봅니다.',
     '"있나?"를 먼저 묻고 갈래를 나누면 됩니다. 줄 아래에 새 줄을 붙이는 편집 명령이 sed 에 있습니다. 줄 앞쪽 글자를 정확히 맞추는 패턴으로 주석을 피하세요.',
     "cat > /tmp/ensure.sh <<'EOF'\nf=$1\nif grep -q '^max_conn=' \"$f\"; then\n  sed -i 's/^max_conn=.*/max_conn=200/' \"$f\"\nelse\n  sed -i '/^listen=/a max_conn=200' \"$f\"\nfi\nEOF\nbash /tmp/ensure.sh /srv/lab/a.conf; bash /tmp/ensure.sh /srv/lab/a.conf\nbash /tmp/ensure.sh /srv/lab/b.conf\ncat /srv/lab/a.conf /srv/lab/b.conf\n\n# a 명령은 \"일치한 줄 다음에 줄 추가\", i 는 \"앞에\", c 는 \"통째로 교체\". ^max_conn= 으로 시작 위치를 고정했기 때문에 '# max_conn=10' 주석은 걸리지 않는다\n# 먼저 있는지 확인하고 갈라 쓰면 몇 번을 돌려도 결과가 같다(멱등). 설정 관리 도구가 하는 일의 축소판이다",
     CONF, [chk('스크립트가 있다', '[ -s /tmp/ensure.sh ]'),
            chk('줄이 없는 파일은 listen 줄 아래에 한 줄이 생기고, 다시 돌려도 그대로다',
                'printf "[server]\\nlisten=0.0.0.0:7000\\ntimeout=30\\n" > /tmp/.c1; printf "[server]\\nlisten=0.0.0.0:7000\\nmax_conn=200\\ntimeout=30\\n" > /tmp/.c1e; '
                'bash /tmp/ensure.sh /tmp/.c1 >/dev/null 2>&1 </dev/null; bash /tmp/ensure.sh /tmp/.c1 >/dev/null 2>&1 </dev/null; bash /tmp/ensure.sh /tmp/.c1 >/dev/null 2>&1 </dev/null; cmp -s /tmp/.c1 /tmp/.c1e'),
            chk('있는 줄은 제자리에서 값만 바뀐다',
                'printf "listen=0.0.0.0:7000\\nmax_conn=50\\ntimeout=30\\nmax_conn_x=1\\n" > /tmp/.c2; printf "listen=0.0.0.0:7000\\nmax_conn=200\\ntimeout=30\\nmax_conn_x=1\\n" > /tmp/.c2e; '
                'bash /tmp/ensure.sh /tmp/.c2 >/dev/null 2>&1 </dev/null; bash /tmp/ensure.sh /tmp/.c2 >/dev/null 2>&1 </dev/null; cmp -s /tmp/.c2 /tmp/.c2e'),
            chk('주석 처리된 줄은 있는 것으로 세지 않고 그대로 둔다',
                'printf "# max_conn=10\\n[server]\\nlisten=0.0.0.0:7000\\n" > /tmp/.c3; printf "# max_conn=10\\n[server]\\nlisten=0.0.0.0:7000\\nmax_conn=200\\n" > /tmp/.c3e; '
                'bash /tmp/ensure.sh /tmp/.c3 >/dev/null 2>&1 </dev/null; bash /tmp/ensure.sh /tmp/.c3 >/dev/null 2>&1 </dev/null; cmp -s /tmp/.c3 /tmp/.c3e')])
# 4
b.nt('역슬래시로 이어진 줄을 한 줄로 합치기',
     '서비스 파일(`/srv/lab/svc.ini`)에는 줄 끝에 `\\` 를 붙여 여러 줄에 걸쳐 쓴 값이 있습니다. `/tmp/unwrap.sh` 를 만드세요. `bash /tmp/unwrap.sh 파일` 은 파일을 표준 출력으로 내보내되, **줄 끝의 `\\` 와 줄바꿈, 이어지는 줄 앞의 공백(들여쓰기)을 지워 한 줄로 이어 붙입니다.** (`\\` 앞에 있던 공백은 남습니다. 두 줄이 아니라 셋 이상 이어져도 하나로 합쳐야 하고, 줄 중간의 `\\`(예: `C:\\temp`)는 그대로 둡니다.)\n\n원본 파일은 고치지 않습니다. 채점은 다른 파일로 실행해 봅니다.',
     '"끝이 역슬래시면 다음 줄을 끌어와 붙이고, 또 역슬래시로 끝나는지 다시 본다"를 되풀이하는 구조입니다. sed 에는 다음 줄을 붙이는 명령과 이름표로 되돌아가는 분기가 있습니다.',
     "cat > /tmp/unwrap.sh <<'EOF'\nsed -e ':a' -e '/\\\\$/{N;s/\\\\\\n[ \\t]*//;ba' -e '}' \"$1\"\nEOF\nbash /tmp/unwrap.sh /srv/lab/svc.ini\n\n# :a 는 이름표, /\\\\$/ 는 \"역슬래시로 끝나는 줄\", N 은 다음 줄을 붙이기, s 로 역슬래시·줄바꿈·들여쓰기를 지우고 ba 로 되돌아가 또 이어졌는지 본다\n# perl -0pe 's/\\\\\\n[ \\t]*//g' 처럼 파일 전체를 한 덩어리로 읽는 방법도 같은 결과를 낸다",
     UNIT, [chk('스크립트가 있다', '[ -s /tmp/unwrap.sh ]'),
            chk('연습 파일이 합쳐지고 원본은 그대로다',
                'cp /srv/lab/svc.ini /tmp/.u0; bash /tmp/unwrap.sh /srv/lab/svc.ini > /tmp/.o1 2>/dev/null </dev/null; '
                'printf "%s\\n" "Description=sample worker" "ExecStart=/usr/bin/worker --port 8080 --workers 4" "Restart=always" "Environment=PATH=C:\\\\temp" "Note=first second" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2 && cmp -s /tmp/.u0 /srv/lab/svc.ini'),
            chk('다른 파일(세 줄 이상, 탭 들여쓰기)도 같은 규칙으로 합친다',
                r'''printf 'A=1\nB=x \\\n\ty \\\n    z \\\nw\nC=D:\\dir\nE=\n' > /tmp/.u1; printf 'A=1\nB=x y z w\nC=D:\\dir\nE=\n' > /tmp/.o2; '''
                r'''bash /tmp/unwrap.sh /tmp/.u1 > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.o2''')])
# 5
b.nt('응답 시간의 95번째 백분위수 구하기',
     '`/tmp/p95.sh` 를 만드세요. `bash /tmp/p95.sh 파일` 은 파일(한 줄에 응답 시간 숫자 하나, **정렬되어 있지 않고** 소수점이 있을 수 있음)에서 **95번째 백분위수**를 한 줄로 출력합니다.\n\n- 기준은 "가장 가까운 순위" 방식: 값을 **작은 것부터 숫자 크기로** 줄 세우고, 전체 개수 N 에 대해 **N × 0.95 를 올림한 순위**의 값을 고릅니다. (N=7 이면 7번째, N=50 이면 48번째)\n- 값은 파일에 적힌 모양 그대로 출력합니다.\n\n`/srv/lab/lat.txt`(50줄)로 연습하고, 채점은 다른 파일로 실행해 봅니다.',
     '숫자 크기대로 줄 세우는 정렬과 N 줄 중 몇 번째인지 세는 일을 나눠 생각하세요. 올림은 소수 계산 대신 정수 연산으로 흉내 낼 수도 있습니다. 정렬 옵션을 빼먹으면 100 이 9 보다 앞에 옵니다.',
     "cat > /tmp/p95.sh <<'EOF'\nsort -n \"$1\" | awk '{ v[NR]=$1 } END { r=int(NR*95/100); if (r*100 < NR*95) r++; print v[r] }'\nEOF\nbash /tmp/p95.sh /srv/lab/lat.txt\n\n# NR*95/100 을 올림하려고 정수 연산으로 \"r 이 NR*0.95 보다 작으면 하나 올린다\"로 썼다. 0.95 를 곱하는 소수 계산은 19.000000001 같은 오차로 순위가 한 칸 밀릴 수 있다\n# sort -n 이 없으면 글자 순서로 정렬돼 100 이 9 보다 앞에 온다. 평균은 튀는 값에 끌려가지만 p95 는 \"느린 5% 를 빼면 최악이 얼마인가\"를 보여 준다",
     LAT, [chk('스크립트가 있다', '[ -s /tmp/p95.sh ]'),
           chk('연습 파일의 p95 가 맞다',
               'r=$(( (95*$(grep -c . /srv/lab/lat.txt)+99)/100 )); sort -n /srv/lab/lat.txt | sed -n "${r}p" > /tmp/.o2; bash /tmp/p95.sh /srv/lab/lat.txt > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.o2'),
           chk('개수가 다른 파일(7·13·30줄, 소수 포함)도 맞다',
               'printf "%s\\n" 12 9 100 45 7 33 1000 > /tmp/.p1; printf "%s\\n" 5.5 3.25 9 120.5 8 77 41 2.5 300 15 60.75 20 1 > /tmp/.p2; '
               'awk \'BEGIN { for (i = 1; i <= 30; i++) printf "%.1f\\n", (i * 7919) % 301 / 10 + 0.5 }\' > /tmp/.p3; '
               'for f in /tmp/.p1 /tmp/.p2 /tmp/.p3; do n=$(grep -c . $f); r=$(( (95*n+99)/100 )); sort -n $f | sed -n "${r}p" > /tmp/.o2; bash /tmp/p95.sh $f > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.o2 || exit 1; done')])
# 6
b.nt('빈 줄로 나뉜 서버 정보에서 문제 호스트 뽑기',
     '`/srv/lab/inv.txt` 는 서버마다 `key: value` 줄이 모인 **블록**이고, 블록 사이는 빈 줄입니다. 칸 순서는 블록마다 다르고 `note:` 같은 줄이 있는 블록도 있습니다.\n\n`/tmp/risky.sh` 를 만드세요. `bash /tmp/risky.sh 파일` 은 **`state:` 가 정확히 `down` 이거나 `disk:` 가 90% 이상**인 서버의 `host:` 값(이름)을 파일에 나온 순서대로 한 줄씩 출력합니다. (`note:` 에 `down` 글자가 들어 있는 것만으로는 해당되지 않고, `9%` 는 90 미만입니다.) 채점은 다른 파일로 실행해 봅니다.',
     '지금까지의 awk 는 한 줄이 한 레코드였습니다. 빈 줄을 레코드 구분자로 삼는 방법이 있고, 그러면 한 레코드 안의 줄들을 칸으로 나눠 이름표로 찾을 수 있습니다.',
     "cat > /tmp/risky.sh <<'EOF'\nawk 'BEGIN { RS=\"\"; FS=\"\\n\" }\n{ h=\"\"; s=\"\"; d=0\n  for (i = 1; i <= NF; i++) {\n    if ($i ~ /^host: /)  h = substr($i, 7)\n    if ($i ~ /^state: /) s = substr($i, 8)\n    if ($i ~ /^disk: /)  d = substr($i, 7) + 0\n  }\n  if (s == \"down\" || d >= 90) print h }' \"$1\"\nEOF\nbash /tmp/risky.sh /srv/lab/inv.txt\n\n# RS=\"\" 는 \"한 줄 이상의 빈 줄이 레코드 경계\"라는 특별 규칙이고, FS=\"\\n\" 로 레코드 안의 줄이 칸이 된다. 칸 번호 대신 이름표(key:)로 찾아야 순서가 달라도 맞는다\n# 결과: db01 / cache01 / web02. grep down 으로는 note 줄 때문에 cache01 이 이유 없이 섞이고, grep 'disk: 9' 로는 9% 가 섞인다",
     INV, [chk('스크립트가 있다', '[ -s /tmp/risky.sh ]'),
           chk('연습 파일의 결과가 맞다 (순서 포함)', 'bash /tmp/risky.sh /srv/lab/inv.txt > /tmp/.o1 2>/dev/null </dev/null; printf "db01\\ncache01\\nweb02\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
           chk('다른 파일(칸 순서·빈 줄 개수가 다름)도 맞다',
               'printf "state: up\\nhost: a1\\ndisk: 100%%\\n\\n\\n\\ndisk: 12%%\\nhost: a2\\nstate: down\\nnote: ok\\n\\nhost: a3\\nnote: state: down soon\\nstate: up\\ndisk: 89%%\\n\\nhost: a4\\nstate: downgraded\\ndisk: 5%%\\n" > /tmp/.d1; printf "a1\\na2\\n" > /tmp/.o2; '
               'bash /tmp/risky.sh /tmp/.d1 > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.o2')])
# 7
b.nt('전화번호 가운데를 가리고 탭 구분은 지키기',
     '`/srv/lab/members.tsv` 는 **탭**으로 칸을 나눈 회원 표이고 이름에는 공백이 들어 있을 수 있습니다. `/tmp/mask.sh` 를 만드세요. `bash /tmp/mask.sh 파일` 은 표를 표준 출력으로 내보내되, **헤더(첫 줄)는 그대로 두고** 3번째 칸(전화번호)의 **가운데 묶음**을 같은 길이의 `*` 로 바꿉니다. (`010-1234-5678` → `010-****-5678`) 전화번호가 비어 있는 줄은 그대로 두고, 나머지 칸과 **탭 구분은 그대로 지켜야** 합니다. 채점은 다른 파일로 실행해 봅니다.',
     '칸을 고치고 나서 출력하면 awk 가 줄을 다시 조립하는데, 이때 쓰는 구분자는 입력 구분자와 별개의 설정입니다. 이름의 공백 때문에 기본 구분자로는 칸 번호가 밀립니다.',
     "cat > /tmp/mask.sh <<'EOF'\nawk -F'\\t' -v OFS='\\t' 'NR > 1 && $3 != \"\" { n = split($3, p, \"-\"); gsub(/./, \"*\", p[2]); $3 = p[1] \"-\" p[2] \"-\" p[3] } { print }' \"$1\"\nEOF\nbash /tmp/mask.sh /srv/lab/members.tsv | cat -A | head\n\n# -F'\\t' 는 입력을 탭으로 나누고, -v OFS='\\t' 는 칸을 바꿔 다시 조립할 때 탭을 쓰라는 뜻이다. OFS 를 안 쓰면 칸이 공백 하나로 이어져 표가 깨진다\n# $3 를 바꾸는 순간 $0 가 다시 만들어진다. 헤더를 건드리지 않도록 NR>1 조건을 걸었다",
     MEMBERS, [chk('스크립트가 있다', '[ -s /tmp/mask.sh ]'),
               chk('연습 파일의 결과가 맞고 원본은 그대로다',
                   'cp /srv/lab/members.tsv /tmp/.m0; bash /tmp/mask.sh /srv/lab/members.tsv > /tmp/.o1 2>/dev/null </dev/null; '
                   'printf "id\\tname\\tphone\\tteam\\n1\\tKim Minsu\\t010-****-5678\\tinfra\\n2\\tLee Yuna\\t010-***-9876\\tdev\\n3\\tPark Joon Ho\\t\\tops\\n4\\tChoi Seo\\t011-****-0001\\tdev\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2 && cmp -s /tmp/.m0 /srv/lab/members.tsv'),
               chk('다른 파일(칸이 더 많음)도 맞다',
                   'printf "a\\tb\\tc\\td\\te\\n7\\tAn Na Lee\\t02-12345-6789\\tx\\ty z\\n8\\tBo\\t010-12-3456\\t\\tq\\n" > /tmp/.m1; printf "a\\tb\\tc\\td\\te\\n7\\tAn Na Lee\\t02-*****-6789\\tx\\ty z\\n8\\tBo\\t010-**-3456\\t\\tq\\n" > /tmp/.o2; '
                   'bash /tmp/mask.sh /tmp/.m1 > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.o2')])
# 8
b.nt('호스트별 로그 파일로 쪼개기',
     '`/srv/lab/events.log` 는 `호스트 레벨 메시지…` 모양으로 여러 호스트의 줄이 섞여 있습니다. `/tmp/split.sh` 를 만드세요. `bash /tmp/split.sh 로그파일 출력폴더` 는 출력 폴더(없으면 만듭니다)에 **호스트 이름마다 `호스트.log` 파일**을 만들고, 그 호스트의 줄을 **원래 순서대로, 줄 전체 그대로** 담습니다. 같은 폴더에 **다시 실행해도 내용이 두 배로 쌓이면 안 됩니다.** 원본은 고치지 않습니다. 채점은 다른 파일로 실행해 봅니다.',
     '호스트가 열두 개나 되니 호스트마다 명령을 치는 방법은 지치고, 다른 호스트가 나오는 파일에는 못 씁니다. awk 는 출력 대상 파일 이름을 줄마다 계산할 수 있습니다. 덧붙이기와 새로 쓰기의 차이를 떠올려 보세요.',
     "cat > /tmp/split.sh <<'EOF'\nmkdir -p \"$2\"\nawk -v d=\"$2\" '{ print > (d \"/\" $1 \".log\") }' \"$1\"\nEOF\nbash /tmp/split.sh /srv/lab/events.log /srv/lab/by_host\nbash /tmp/split.sh /srv/lab/events.log /srv/lab/by_host   # 두 번 돌려도 같아야 한다\nwc -l /srv/lab/by_host/*.log\n\n# awk 의 print > 파일 은 그 프로그램 실행 중 처음 열 때만 비우고 이후에는 이어 쓴다. 그래서 줄마다 같은 파일에 쌓이지만, 스크립트를 다시 돌리면 새로 시작한다(>> 를 쓰면 다시 돌릴 때 쌓인다)\n# 파일 이름 식은 괄호로 묶어야 한다: print > (d \"/\" $1 \".log\"). 열 수 있는 파일 수에는 한도가 있어서 호스트가 아주 많으면 close() 가 필요하다",
     EVENTS, [chk('스크립트가 있다', '[ -s /tmp/split.sh ]'),
              chk('연습 파일: 호스트마다 원래 줄이 순서대로 담기고 두 번 돌려도 같다',
                  'rm -rf /srv/lab/out1; cp /srv/lab/events.log /tmp/.s0; bash /tmp/split.sh /srv/lab/events.log /srv/lab/out1 >/dev/null 2>&1 </dev/null; bash /tmp/split.sh /srv/lab/events.log /srv/lab/out1 >/dev/null 2>&1 </dev/null; '
                  '[ "$(ls /srv/lab/out1 | wc -l)" = 12 ] && for h in $(awk "{print \\$1}" /srv/lab/events.log | sort -u); do grep "^$h " /srv/lab/events.log > /tmp/.o2; cmp -s /tmp/.o2 /srv/lab/out1/$h.log || exit 1; done; cmp -s /tmp/.s0 /srv/lab/events.log'),
              chk('다른 파일(호스트가 셋, 없는 폴더)도 맞다 (파일은 호스트 수만큼만)',
                  'rm -rf /tmp/.s9; printf "x1 INFO a b\\ny1 WARN c\\nx1 INFO d  e\\nz9 INFO f\\ny1 INFO g\\nx1 WARN h\\n" > /tmp/.s1; bash /tmp/split.sh /tmp/.s1 /tmp/.s9/sub >/dev/null 2>&1 </dev/null; bash /tmp/split.sh /tmp/.s1 /tmp/.s9/sub >/dev/null 2>&1 </dev/null; '
                  '[ "$(ls /tmp/.s9/sub | wc -l)" = 3 ] && printf "x1 INFO a b\\nx1 INFO d  e\\nx1 WARN h\\n" > /tmp/.o2 && cmp -s /tmp/.o2 /tmp/.s9/sub/x1.log && printf "y1 WARN c\\ny1 INFO g\\n" > /tmp/.o2 && cmp -s /tmp/.o2 /tmp/.s9/sub/y1.log && printf "z9 INFO f\\n" > /tmp/.o2 && cmp -s /tmp/.o2 /tmp/.s9/sub/z9.log')])
# 9
b.choice('CPU 코어를 정해 주고 싶다', '배치 프로세스가 4코어 서버의 CPU 를 다 쓰지 않도록 **2번 코어 하나에서만** 돌게 하려고 합니다. 이미 돌고 있는 프로세스에도 쓸 수 있는 알맞은 방법은?', '1번 실습에서 코어 번호를 정한 도구를 떠올려 보세요.',
         ['taskset -cp 2 PID', 'nice -n 19 -p PID', 'ulimit -t 2', 'ionice -c 2 -n 2 -p PID'], 0,
         'taskset 은 프로세스가 올라갈 수 있는 CPU 코어 집합(affinity)을 정하며, -p 로 이미 도는 프로세스에도 적용합니다. nice 는 CPU 를 두고 경쟁할 때의 양보 정도일 뿐 코어를 고르지 못하고, ulimit -t 는 CPU 사용 시간의 한도이며, ionice 는 디스크 I/O 우선순위입니다.')
# 10
b.fill('조건에 맞는 줄을 다른 파일에 쓰기', 'sed 로 로그에서 `ERROR` 가 든 줄만 화면에 찍지 않고 `/tmp/err.log` 파일에 저장하려고 합니다. 자동 출력은 끄고 빈칸을 채우세요.', 'sed 의 명령 글자 중 파일 이름을 받아 줄을 써 넣는 것입니다.',
       "sed -n '/ERROR/{0} /tmp/err.log' app.log", ['w', 'p', 'r', 'a', 'd'], [0],
       'w 명령은 일치한 줄을 지정한 파일에 씁니다(-n 으로 자동 출력을 끄면 화면에는 아무것도 나오지 않음). p 는 화면에 출력, r 은 파일 내용을 읽어 끼워 넣기, a 는 줄 아래에 텍스트 추가, d 는 삭제입니다.')
# 11
b.order('백분위수를 구하는 순서', '95번째 백분위수를 구합니다. 각 단계는 바로 앞 단계가 만든 결과를 그대로 받아서 하는 일입니다. 순서대로 놓으세요.', '순위를 계산하려면 무엇을 알아야 하는지 생각해 보세요.',
        ['순위의 줄을 정렬된 목록에서 꺼내 출력한다', '줄 선 목록의 전체 개수 N 을 센다', '값을 숫자 크기가 작은 것부터 정렬한다', 'N × 0.95 를 올림해 순위를 구한다'], [2, 1, 3, 0],
        '정렬해 두어야 몇 번째가 어떤 값인지 정해지고, 순위는 그 목록의 전체 개수 N 을 알아야 계산할 수 있으며, 값은 순위가 나온 뒤에야 꺼낼 수 있습니다. 정렬은 숫자 기준(sort -n)이어야 하고, 순위는 올림이어서 N 이 7 이면 7번째가 됩니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/tmp/risky.sh', runs=['bash /tmp/risky.sh /srv/lab/inv.txt'], end='grep down 으로 찾으면 note 줄 때문에 엉뚱한 호스트가 섞이고, grep "disk: 9" 로 찾으면 9% 까지 걸린다', code=r'''
awk '
#[ BEGIN 에서 RS 를 "" 로, FS 를 "\n" 으로 정한다
#> RS="" 이면 빈 줄로 나뉜 한 덩어리가 레코드 하나가 되고, FS="\n" 이면 그 안의 줄이 칸이 된다
BEGIN { RS = ""; FS = "\n" }
#]
{
  h = ""; s = ""; d = 0
  for (i = 1; i <= NF; i++) {
    if ($i ~ /^host: /)  h = substr($i, 7)
    if ($i ~ /^state: /) s = substr($i, 8)
    if ($i ~ /^disk: /)  d = substr($i, 7) + 0
  }
  #[ 상태 s 가 down 이거나 디스크 d 가 90 이상이면 호스트 h 를 출력한다
  #> 이름표로 찾은 값을 비교하므로 줄 순서가 달라도, note 줄에 down 이 적혀 있어도 틀리지 않는다
  if (s == "down" || d >= 90) print h
  #]
}' "$1"
'''),
})

if __name__ == '__main__':
    preview(b)
