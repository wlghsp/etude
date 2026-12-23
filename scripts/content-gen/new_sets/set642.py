import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 642: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습. 퀴즈로만 본 좀비·nice·ulimit·sticky/setgid·cron 식·find -print0·sed 범위·awk 배열을 직접 해 본다.
# 기초 실습(ps/kill/df/free/nohup, grep/sort/uniq/cut/tr, find -name/-exec/-delete, chmod/chown/umask)과 겹치지 않게 좀비 찾기·renice·ulimit 서브쉘·특수 권한 폴더·cron.d 줄·공백 이름 처리·ini 구간 수정·awk 합계로 잡았다.
# 샌드박스(etude-linux, Ubuntu 22.04)에는 crontab 이 없어서 /etc/cron.d 형식(사용자 칸이 있는 줄)을 파일로 써 보게 한다. 학습자는 root.
# 체크의 프로세스 확인은 PID 파일(/srv/lab/*.pid)로 한다(pgrep -f 자기 자신 매칭 방지).

CLEAN = ("for f in /srv/lab/*.pid; do kill $(cat $f) 2>/dev/null; done; pkill -x perl 2>/dev/null; "
         "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /etc/cron.d/backup /tmp/*.txt /tmp/*.cron; mkdir -p /srv/lab")

ZOMBIE = CLEAN + r"""
cat > /srv/lab/parent.pl <<'EOF'
my $pid = fork();
if ($pid == 0) { exit 0; }
sleep 600;
EOF
nohup perl /srv/lab/parent.pl >/dev/null 2>&1 & echo $! > /srv/lab/zparent.pid; sleep 1"""

BURN = CLEAN + r"""
printf '#!/bin/bash\nwhile true; do sleep 1; done\n' > /srv/lab/burn.sh
nohup bash /srv/lab/burn.sh >/dev/null 2>&1 & echo $! > /srv/lab/burn.pid; sleep 1"""

LIMIT = CLEAN + r"""
printf '#!/bin/bash\necho "nofile=$(ulimit -n)" > /srv/lab/limit.out\n' > /srv/lab/limit.sh && chmod +x /srv/lab/limit.sh
"""

SHARE = CLEAN + "; groupadd -f ops; mkdir /srv/lab/share; chmod 755 /srv/lab/share"

CRON = CLEAN + r"""
printf '#!/bin/sh\necho backup\n' > /srv/lab/backup.sh && chmod +x /srv/lab/backup.sh
mkdir -p /etc/cron.d"""

UPLOADS = CLEAN + r"""
mkdir -p /srv/lab/uploads/old /srv/lab/trash
cd /srv/lab/uploads
echo 1 > 'report 2026 final.tmp'; echo 2 > 'a.tmp'; echo 3 > 'my notes.tmp'; echo 4 > 'old/draft v2.tmp'
echo keep > keep.txt; echo keep > 'old/keep me.txt'"""

INI = CLEAN + r"""
cat > /srv/lab/app.ini <<'EOF'
[db]
host=192.0.2.10
port=3306

[cache]
host=192.0.2.20
port=6379
maxmemory=64mb

[web]
host=0.0.0.0
port=8080
EOF"""

ACCESS = CLEAN + r"""
cat > /srv/lab/access.log <<'EOF'
ip method path status bytes
192.0.2.10 GET /index.html 200 1000
192.0.2.20 GET /api/items 200 2500
192.0.2.10 POST /api/items 201 300
192.0.2.30 GET /missing 404 150
192.0.2.20 GET /img/logo.png 200 4000
192.0.2.10 GET /api/items 200 1500
192.0.2.30 GET /index.html 200 1000
192.0.2.20 GET /old 301 200
EOF"""

b = SetBuilder(642, '운영 도구 손연습: 좀비 찾기, 우선순위 낮추기, 열 수 있는 파일 수, 공유 폴더 권한, cron 줄, 공백 이름 처리, sed 구간 수정, awk 합계',
               '앞 단원에서 한 줄씩 읽어 본 운영 도구를 터미널에서 직접 써 봅니다. 좀비 프로세스와 그 부모를 찾고, 돌고 있는 프로세스의 우선순위(nice)를 낮추고, 한 번만 열 수 있는 파일 수 제한을 바꿔 실행하고, 공유 폴더에 setgid·sticky 권한을 주고, cron 실행 줄을 직접 쓰고, 공백이 든 파일 이름을 안전하게 옮기고, sed 로 설정 파일의 한 구간만 고치고, awk 배열로 IP 별 전송량을 합산합니다.',
               'linux', '리눅스', 53, 44, '🛠️',
               [{"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "cron(8) / crontab(5)", "url": "https://man7.org/linux/man-pages/man5/crontab.5.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "GNU sed Manual", "url": "https://www.gnu.org/software/sed/manual/sed.html"},
                {"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}], 1)

# 1
b.nt('좀비 프로세스와 부모 찾기',
     '시스템에 끝났는데도 정리되지 않은 **좀비(defunct) 프로세스**가 하나 있습니다. 좀비의 **PID** 를 `/tmp/zombie.txt` 에, 그 좀비를 낳은 **부모의 PID** 를 `/tmp/zombie_parent.txt` 에 저장하세요. (번호만)',
     '`ps` 의 출력 항목을 직접 고르는 옵션에 PID, 부모 PID, 상태를 넣어 보세요. 좀비는 상태 글자로 알아볼 수 있습니다.',
     "ps -eo pid,ppid,stat,comm | awk '$3 ~ /^Z/'\nps -eo pid=,ppid=,stat= | awk '$3 ~ /^Z/ {print $1 > \"/tmp/zombie.txt\"; print $2 > \"/tmp/zombie_parent.txt\"}'\ncat /tmp/zombie.txt /tmp/zombie_parent.txt\n\n# 상태가 Z 로 시작하면 좀비. 좀비는 이미 끝난 프로세스라 kill 로는 못 없앤다 — 부모가 wait 로 거둬 가야 하므로 부모를 재시작하거나 고쳐야 한다",
     ZOMBIE, [chk('좀비의 PID 를 저장했다', r'''z=$(ps -eo pid=,ppid=,stat= | awk -v p=$(cat /srv/lab/zparent.pid) '$2==p && $3 ~ /^Z/ {print $1}' | head -n 1); [ -n "$z" ] && [ "$(tr -dc 0-9 < /tmp/zombie.txt 2>/dev/null)" = "$z" ]'''),
              chk('부모의 PID 를 저장했다', r'''[ "$(tr -dc 0-9 < /tmp/zombie_parent.txt 2>/dev/null)" = "$(cat /srv/lab/zparent.pid)" ]''')])
# 2
b.nt('돌고 있는 프로세스 우선순위 낮추기',
     '`/srv/lab/burn.sh` 가 백그라운드에서 돌고 있습니다(PID 는 `/srv/lab/burn.pid`). 운영 서비스에 방해가 되니 **끄지 말고** 우선순위를 낮추세요. nice 값이 **10 이상**이 되면 됩니다.',
     '새로 시작할 때 쓰는 명령 말고, 이미 돌고 있는 프로세스의 nice 값을 바꾸는 명령이 따로 있습니다. 값이 클수록 양보하는 쪽입니다.',
     "P=$(cat /srv/lab/burn.pid)\nps -o pid,ni,comm -p $P\nrenice -n 15 -p $P\nps -o pid,ni,comm -p $P\n\n# nice 는 -20(가장 우선) ~ 19(가장 양보). 일반 사용자는 값을 올리기만 할 수 있고 내리는 것은 root 만 가능. 새 작업은 nice -n 15 명령 으로 시작한다",
     BURN, [chk('nice 값이 10 이상이다', r'''[ "$(ps -o ni= -p $(cat /srv/lab/burn.pid) | tr -d ' ')" -ge 10 ] 2>/dev/null'''),
            chk('프로세스는 계속 돌고 있다', r'''kill -0 $(cat /srv/lab/burn.pid) 2>/dev/null''')])
# 3
b.nt('열 수 있는 파일 수를 바꿔 한 번만 실행하기',
     '`/srv/lab/limit.sh` 는 실행될 때의 "프로세스 하나가 열 수 있는 파일 수 제한"을 `/srv/lab/limit.out` 에 적습니다. 이 서비스는 제한이 정확히 **4096** 인 환경에서 검증해야 합니다. 제한을 **4096** 으로 바꾼 상태로 스크립트를 실행하세요. 단, 스크립트 파일은 고치지 말고, 지금 터미널의 제한도 바꾸지 마세요(그 한 번의 실행에만 적용).',
     '제한을 바꾸는 쉘 내장 명령을 괄호로 묶은 서브쉘 안에서 쓰면 바깥 쉘에는 영향이 없습니다.',
     "( ulimit -n 4096; /srv/lab/limit.sh )\ncat /srv/lab/limit.out\nulimit -n    # 바깥 쉘은 그대로\n\n# ulimit 은 쉘과 그 자식에만 적용된다. 서브쉘 ( ... ) 안에서 바꾸면 끝나고 원래대로. 영구 설정은 /etc/security/limits.conf 나 systemd 의 LimitNOFILE",
     LIMIT, [chk('4096 으로 실행한 기록이 있다', r'''grep -qx 'nofile=4096' /srv/lab/limit.out'''),
             chk('스크립트 파일은 고치지 않았다', r'''[ "$(cat /srv/lab/limit.sh)" = "$(printf '#!/bin/bash\necho "nofile=$(ulimit -n)" > /srv/lab/limit.out\n')" ]''')])
# 4
b.nt('공유 폴더 권한 만들기',
     '`ops` 그룹이 같이 쓰는 폴더 `/srv/lab/share` 를 만들어야 합니다. 지금은 root 소유·root 그룹입니다. 아래 조건에 맞게 고치세요.\n\n- 폴더의 그룹을 `ops` 로\n- `ops` 그룹은 읽기·쓰기·들어가기 가능, 그 밖의 사용자는 접근 불가\n- 이 폴더 안에 **새로 만든 파일은 폴더의 그룹(ops)을 물려받게**\n- 남이 만든 파일은 소유자나 폴더 주인만 **지울 수 있게**',
     '필요한 특수 권한이 두 가지입니다(그룹 상속, 삭제 제한). 일반 권한 세 자리 앞에 무엇이 더 붙을 수 있는지 `chmod` 설명서에서 찾아보세요.',
     "chgrp ops /srv/lab/share\nchmod 3770 /srv/lab/share\nls -ld /srv/lab/share\ntouch /srv/lab/share/test && ls -l /srv/lab/share/test\n\n# 3770 = 앞의 3 은 setgid(2) + sticky(1), 770 은 소유자·그룹 rwx. ls 에서는 drwxrws--T 로 보인다(그룹 칸 s, 기타 칸 T). /tmp 가 1777 인 것과 같은 sticky 원리",
     SHARE, [chk('그룹이 ops 이고 새 파일이 그 그룹을 물려받는다', r'''[ "$(stat -c %G /srv/lab/share)" = ops ] && [ -g /srv/lab/share ] && rm -f /srv/lab/share/.t && touch /srv/lab/share/.t && [ "$(stat -c %G /srv/lab/share/.t)" = ops ]; r=$?; rm -f /srv/lab/share/.t; exit $r'''),
             chk('남의 파일은 지울 수 없는 설정이 있다', r'''[ -k /srv/lab/share ]'''),
             chk('ops 그룹만 쓸 수 있고 그 밖은 접근할 수 없다', r'''[ "$(stat -c %a /srv/lab/share)" = 3770 ]''')])
# 5
b.nt('cron 실행 줄 직접 쓰기',
     '이 서버에는 `crontab` 명령이 없어서 **`/etc/cron.d/backup`** 파일에 직접 한 줄을 씁니다. `/etc/cron.d` 의 줄은 일반 crontab 과 달리 **사용자 칸**이 하나 더 있습니다.\n\n**월~금 새벽 2시 30분**에 **root** 권한으로 `/srv/lab/backup.sh` 를 실행하고, 출력과 오류를 모두 `/var/log/backup.log` 에 **이어 쓰는** 한 줄을 만드세요.',
     '앞의 다섯 칸은 분·시·일·월·요일 순이고, 요일은 일요일이 0 입니다. 여섯째 칸이 사용자, 일곱째부터가 명령입니다. 출력 이어 쓰기는 리다이렉션 두 가지를 조합합니다.',
     "echo '30 2 * * 1-5 root /srv/lab/backup.sh >> /var/log/backup.log 2>&1' > /etc/cron.d/backup\ncat /etc/cron.d/backup\n\n# 분 시 일 월 요일 사용자 명령. 1-5 는 월~금. >> 는 이어 쓰기, 2>&1 은 오류도 같은 곳으로. cron 은 환경이 최소라 명령은 풀 경로로 쓰는 게 안전하다",
     CRON, [chk('주석이 아닌 한 줄이 시간·사용자·명령·로그 조건을 모두 만족한다', r'''awk 'BEGIN{split("1-5 1,2,3,4,5 mon-fri mon,tue,wed,thu,fri",a," "); for(i in a) ok[a[i]]=1} $1 !~ /^#/ && $1 ~ /^0?30$/ && $2 ~ /^0?2$/ && $3=="*" && $4=="*" && (tolower($5) in ok) && $6=="root" && $7=="/srv/lab/backup.sh" && $0 ~ />>[ \t]*\/var\/log\/backup\.log[ \t]+2>&1/ {f=1} END{exit !f}' /etc/cron.d/backup''')])
# 6
b.nt('공백이 든 이름도 안전하게 옮기기',
     '`/srv/lab/uploads` 아래(하위 폴더 포함)의 임시 파일 `*.tmp` 를 모두 `/srv/lab/trash` 로 **옮기세요**. 파일 이름에 **공백**이 든 것이 있어서 단순히 `find ... | xargs mv` 로 하면 깨집니다. `.tmp` 가 아닌 파일은 그대로 두세요.',
     '공백 때문에 이름이 쪼개지지 않게 구분 문자를 바꾸는 `find` 쪽 옵션과 `xargs` 쪽 짝 옵션이 있습니다. `mv` 로 여러 파일을 한 번에 옮길 때 대상 폴더를 어떻게 지정할지도 찾아보세요.',
     "find /srv/lab/uploads -name '*.tmp' -print0 | xargs -0 mv -t /srv/lab/trash\nls /srv/lab/trash\nfind /srv/lab/uploads -type f\n\n# -print0 과 xargs -0 은 널 문자로 구분해 공백·줄바꿈이 든 이름도 한 덩어리로 다룬다. mv -t 는 대상을 앞에 두는 옵션. find -exec mv -t /srv/lab/trash {} + 도 같은 결과",
     UPLOADS, [chk('.tmp 파일 4개가 모두 trash 에 있다', r'''[ "$(find /srv/lab/trash -type f -name '*.tmp' | wc -l)" -eq 4 ] && [ "$(cat '/srv/lab/trash/report 2026 final.tmp' /srv/lab/trash/a.tmp '/srv/lab/trash/my notes.tmp' '/srv/lab/trash/draft v2.tmp' 2>/dev/null | tr -d '\n')" = 1234 ]'''),
           chk('uploads 에 .tmp 가 남지 않았다', r'''[ "$(find /srv/lab/uploads -name '*.tmp' | wc -l)" -eq 0 ]'''),
           chk('다른 파일은 그대로다', r'''[ -f /srv/lab/uploads/keep.txt ] && [ -f '/srv/lab/uploads/old/keep me.txt' ]''')])
# 7
b.nt('설정 파일의 한 구간만 고치기',
     '`/srv/lab/app.ini` 에는 `[db]`, `[cache]`, `[web]` 세 구간이 있고 모두 `port=` 줄이 있습니다. **`[cache]` 구간의 port 만 `6380`** 으로 **파일 안에서 직접** 바꾸세요. 다른 구간의 port 는 그대로여야 합니다.',
     '`sed` 는 줄 번호 대신 "이 패턴이 나오는 줄부터 저 패턴이 나오는 줄까지"로 범위를 줄 수 있고, 그 범위 안에서만 치환 명령이 적용됩니다. 파일을 직접 고치는 옵션도 필요합니다.',
     "sed -i '/^\\[cache\\]/,/^\\[/ s/^port=.*/port=6380/' /srv/lab/app.ini\ngrep -n 'port\\|^\\[' /srv/lab/app.ini\n\n# 범위 /^\\[cache\\]/,/^\\[/ 는 [cache] 줄부터 다음 구간 시작 줄까지. 범위 안의 s 만 적용되어 다른 구간의 port 는 그대로다. 실수에 대비해 -i.bak 으로 백업을 남길 수도 있다",
     INI, [chk('cache 구간의 port 가 바뀌었다', r'''awk '/^\[/ {s=$0} s=="[cache]" && /^port=/ {print}' /srv/lab/app.ini | grep -qx 'port=6380' '''),
           chk('db·web 구간의 port 는 그대로다', r'''awk '/^\[/ {s=$0} s=="[db]" && /^port=/ {print}' /srv/lab/app.ini | grep -qx 'port=3306' && awk '/^\[/ {s=$0} s=="[web]" && /^port=/ {print}' /srv/lab/app.ini | grep -qx 'port=8080' '''),
           chk('다른 줄은 지워지지 않았다', r'''[ "$(cat /srv/lab/app.ini)" = "$(printf '[db]\nhost=192.0.2.10\nport=3306\n\n[cache]\nhost=192.0.2.20\nport=6380\nmaxmemory=64mb\n\n[web]\nhost=0.0.0.0\nport=8080\n')" ]''')])
# 8
b.nt('IP 별 전송량 합계 내기',
     '`/srv/lab/access.log` 는 `IP 메서드 경로 상태코드 바이트수` 순서의 공백 구분 로그이고, **첫 줄은 제목**입니다. **상태 코드가 200 인 요청만** 골라 IP 별 바이트 수 합계를 `/tmp/traffic.txt` 에 한 줄에 `IP 합계` 모양으로 저장하세요. (줄 순서는 상관없음, 제목 줄은 빼기)',
     '`awk` 의 배열은 IP 를 이름표로 써서 값을 계속 더할 수 있고, 다 읽은 뒤(`END`)에 한 번 돌며 출력합니다. 첫 줄 제외는 줄 번호 변수로 합니다.',
     "awk 'NR > 1 && $4 == 200 { sum[$1] += $5 } END { for (ip in sum) printf \"%s %d\\n\", ip, sum[ip] }' /srv/lab/access.log > /tmp/traffic.txt\ncat /tmp/traffic.txt\n\n# NR 은 현재 줄 번호, $4·$5 는 4·5번째 필드. sum[$1] 은 IP 별 합계 칸이고 END 는 입력이 끝난 뒤 한 번 실행된다. 배열을 돌 때 순서는 정해져 있지 않다",
     ACCESS, [chk('합계 파일을 저장했다', r'''[ -s /tmp/traffic.txt ]'''),
              chk('IP 별 합계가 맞다', r'''[ "$(awk '{$1=$1} 1' /tmp/traffic.txt | sort)" = "$(awk 'NR>1 && $4==200 {s[$1]+=$5} END{for(k in s) print k, s[k]}' /srv/lab/access.log | sort)" ]''')])
# 9
b.choice('터미널에서는 되는데 cron 에서는 실패', '백업 스크립트가 터미널에서 직접 실행하면 잘 되는데, cron 에 등록하면 "command not found" 로 실패합니다. 가장 가능성이 높은 원인과 해결은?', 'cron 이 명령을 실행할 때의 환경(PATH 등)이 로그인한 터미널과 어떻게 다를지 생각해 보세요.',
         ["cron 은 로그인 쉘 설정을 읽지 않아 PATH 가 짧다. 명령을 풀 경로로 쓴다", "cron 은 root 가 아닌 사용자가 소유한 스크립트를 실행하지 못한다. 스크립트 소유자를 root 로 바꾼다", "요일 칸이 1 부터 시작하는데 0 을 넣어 실행이 잘못 잡혔다. 요일 값을 1~7 로 고친다", "cron 은 이름이 .sh 로 끝나는 파일만 스크립트로 실행한다. 파일 이름을 backup.sh 로 바꾼다"], 0,
         "cron 은 로그인 쉘을 거치지 않아 .bashrc·.profile 의 PATH 설정이 없고, PATH 가 /usr/bin:/bin 정도로 짧습니다. 그래서 /usr/local/bin 의 명령이나 직접 PATH 에 추가한 도구가 안 보입니다. 스크립트 맨 위에 PATH= 를 쓰거나 명령을 /usr/local/bin/foo 처럼 풀 경로로 적습니다. \"command not found\" 는 스크립트가 실행은 됐다는 뜻이므로 일정·소유자·파일 이름 문제가 아닙니다(요일 칸은 0 과 7 모두 일요일입니다).")
# 10
b.fill('각 줄의 마지막 필드', '필드 수가 줄마다 다른 로그에서 **각 줄의 마지막 필드**만 출력하려고 합니다. 빈칸을 채우세요.', '`NF` 는 현재 줄의 필드 개수입니다. 필드를 가리키는 `$` 와 함께 쓰면?',
       "awk '{print {0}}' app.log", ['$NF', 'NF', '$NR', '$0', '$#'], [0],
       'NF 는 현재 줄의 필드 수이고, $NF 는 그 번호의 필드 즉 마지막 필드입니다. NF 만 쓰면 필드 개수를 출력하고, $NR 은 줄 번호번째 필드, $0 은 줄 전체입니다. $# 는 awk 에 없는 문법입니다.')
# 11
b.order('설정 파일을 sed -i 로 안전하게 고치기', '운영 서버의 설정 파일을 sed 로 고치려고 합니다. 되돌릴 수 있는 안전장치를 가장 먼저 마련하고, 실제 적용 전에 결과를 미리 보는 순서로 놓으세요.', '파일을 직접 고치기 전에 해야 할 일과, 고친 뒤에 해야 할 일을 나눠 보세요.',
        ['sed -i 로 파일에 실제 적용한다', 'diff 로 원본 백업과 바뀐 파일을 비교해 바뀐 곳만 확인한다', 'cp 로 설정 파일을 백업해 둔다', 'sed 를 -i 없이 실행해 바뀔 결과를 화면으로 먼저 본다'], [2, 3, 0, 1],
        '먼저 백업을 만들어 되돌릴 길을 확보하고, -i 없이 실행하면 파일은 그대로이고 결과만 화면에 나오므로 패턴이 맞는지 미리 확인합니다. 그다음 -i 로 적용하고, 마지막에 diff 로 의도한 줄만 바뀌었는지 봅니다. (-i.bak 은 백업과 적용을 한 번에 하는 방법입니다.)')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# STAT 이 Z 인 줄이 좀비다. PID 와 부모(PPID)를 읽는다
ps -eo pid,ppid,stat,comm

''' + EX + '''# 좀비의 PID 와 부모의 PID 를 적는다
echo 22 > /tmp/zombie.txt
echo 20 > /tmp/zombie_parent.txt

# 좀비는 이미 끝난 프로세스라 kill 로 없앨 수 없다. 부모가 거둬 가야 하므로 부모를 고치거나 재시작한다''',
})

if __name__ == '__main__':
    preview(b)
