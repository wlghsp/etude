import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 659: 단원 54(텍스트·파일 도구 심화)의 짝 실습. sort -V 는 다른 곳에서 가르치지 않아 해설로 설명한다. 퀴즈에서 글로만 본 sort -k, uniq -d/-u, patch -R, zip -x, gzip -t, grep -F -f, touch -r 를 직접 해 본다.
# 비교한 기존 세트: 리눅스 terminal 전체(1~652, 특히 480·648·338·370·344·276·641~652)와 set653~657 파일.
#  - 480(grep -E/-o, sort -k 점수순, sort -h, join, sha256sum -c): 여기서는 쓰지 않는다. 체크섬 검증·join 은 480 과 겹쳐 뺐고, 다중 키 정렬은 "헤더를 맨 위에 두고 -t, 로 부서 오름차순·연봉 내림차순"으로 다르게 낸다.
#  - 648(comm, grep -P, 증분 tar, 번호 백업, mktemp, ${p%/*}, pipefail): 겹치지 않게 uniq -d/-u, patch 왕복, zip -x 만 새로 다룬다.
#  - 370(diff -u 로 패치 만들기, patch 적용): 여기는 줄이 밀린 파일에 오프셋으로 적용하고 -R 로 되돌리는 왕복.
#  - 338(tar --exclude, gzip -k, sha256sum): zip -r -x 와 unzip -Z1 은 새 도구. gzip 은 -t 로 깨진 회전 로그를 가려 합산(기존은 -k 압축만).
#  - 344(sort -t -k 단일 키, paste): 다중 키·헤더 보존. 641~652(find -newer, timeout, setgid, truncate, PATH, curl -L)와 겹치지 않는다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 채점에 쓰는 임시 파일은 /tmp/.z 처럼 점으로 시작한다.

CLEAN = "rm -rf /srv/lab; mkdir -p /srv/lab"

TAGS = CLEAN + """
printf 'v1.2.10\\nv1.9.3\\nv1.10.0\\nv1.2.9\\nv2.0.0\\nv1.10.12\\nv1.10.2\\nv0.9.9\\n' > /srv/lab/tags.txt"""

STAFF = CLEAN + """
cat > /srv/lab/staff.csv <<'EOF'
dept,name,salary
ops,kim,320
dev,lee,450
cs,park,280
dev,choi,1200
ops,seo,1500
dev,han,95
cs,yoon,2100
ops,bae,80
EOF"""

ORDERS = CLEAN + """
printf 'ORD-1001\\nORD-1002\\nORD-1001\\nORD-1003\\nORD-1004\\nORD-1002\\nORD-1005\\nORD-1001\\nORD-1006\\nORD-1007\\nORD-1003\\nORD-1008\\nORD-1008\\n' > /srv/lab/orders.log"""

PATCH = CLEAN + """
mkdir -p /srv/lab/app /srv/lab/base
printf 'port=8080\\nworkers=2\\ntimeout=30\\nlog_level=info\\n' > /srv/lab/base/server.conf
printf 'port=8080\\nworkers=4\\ntimeout=60\\nlog_level=info\\n' > /srv/lab/new.conf
cd /srv/lab; diff -u --label a/server.conf --label b/server.conf base/server.conf new.conf > /srv/lab/fix.patch
printf '# managed by ops\\n# do not edit by hand\\n# 2026-11\\n' > /srv/lab/app/server.conf
cat /srv/lab/base/server.conf >> /srv/lab/app/server.conf
rm -rf /srv/lab/base /srv/lab/new.conf"""

SITE = CLEAN + """
mkdir -p /srv/lab/site/css /srv/lab/site/js /srv/lab/site/node_modules/lib /srv/lab/site/.git /srv/lab/site/logs
echo '<h1>hi</h1>' > /srv/lab/site/index.html
echo 'body{}' > /srv/lab/site/css/app.css
echo 'var a=1;' > /srv/lab/site/js/app.js
echo 'x' > /srv/lab/site/node_modules/lib/x.js
echo '[core]' > /srv/lab/site/.git/config
echo 'started' > /srv/lab/site/logs/app.log
echo 'scratch' > /srv/lab/site/notes.tmp"""

LOGS = CLEAN + """
mkdir -p /srv/lab/logs && cd /srv/lab/logs
printf '10:00 INFO start\\n10:01 ERROR disk full\\n10:02 error retry ok\\n10:03 ERROR disk full\\n10:04 ERROR timeout\\n' > app.log
printf '09:00 INFO start\\n09:01 ERROR db down\\n09:02 ERROR db down\\n09:03 ERROR db down\\n09:04 warn slow\\n' | gzip > app.log.1.gz
printf '08:00 ERROR oom\\n08:01 INFO restart\\n08:02 ERROR oom\\n08:03 error lowercase only\\n' | gzip > app.log.2.gz
printf '07:00 ERROR a\\n07:01 ERROR b\\n07:02 ERROR c\\n07:03 ERROR d\\n07:04 ERROR e\\n' | gzip > full.gz
s=$(stat -c %s full.gz); head -c $((s - 8)) full.gz > app.log.3.gz; rm full.gz"""

BLOCK = CLEAN + """
printf '198.51.100.7\\n203.0.113.20\\n' > /srv/lab/blocklist.txt
cat > /srv/lab/access.log <<'EOF'
198.51.100.7 GET /index 200
198.51.100.70 GET /index 200
203.0.113.20 POST /login 401
192.0.2.5 GET /about 200
198a51b100c7 GET /weird 400
203.0.113.200 GET /index 200
198.51.100.7 GET /cart 200
EOF"""

CONF = CLEAN + """
mkdir -p /srv/lab/etc
echo 'debug=true' > /srv/lab/etc/app.conf
echo 'db=local' > /srv/lab/etc/db.conf
touch -d '2025-03-01 12:00:00 UTC' /srv/lab/etc/app.conf"""

b = SetBuilder(659, '텍스트·파일 도구 심화 손연습: 버전 정렬, 헤더 있는 다중 키 정렬, 중복·단독 줄, 패치 왕복, zip 제외, 깨진 gz 가리기, 차단 목록 grep, 수정 시각 보존',
               '앞 단원에서 한 줄씩 읽어 본 도구를 실제 상황에 씁니다. 1.10 이 1.9 보다 뒤에 오게 버전을 정렬하는 스크립트, 헤더를 지키며 부서별·연봉순으로 정렬하기, 정렬 뒤 uniq 로 중복과 단독 줄 나누기, 줄이 밀린 설정 파일에 패치를 적용했다가 되돌리기, 불필요한 폴더를 뺀 zip 배포 파일, 회전된 로그 중 깨진 gz 를 가려 에러 합산, 차단 IP 목록으로 요청 걸러내기, 내용만 고치고 수정 시각은 그대로 두기를 해 봅니다.',
               'linux', '리눅스', 54, 62, '🧰',
               [{"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "patch(1)", "url": "https://man7.org/linux/man-pages/man1/patch.1.html"},
                {"title": "grep(1)", "url": "https://man7.org/linux/man-pages/man1/grep.1.html"},
                {"title": "touch(1)", "url": "https://man7.org/linux/man-pages/man1/touch.1.html"}], 2)

# 1
b.nt('버전 이름을 숫자 크기대로 정렬해 최신 3개 뽑기',
     '`/srv/lab/tags.txt` 에는 릴리스 태그(`v1.2.10` 같은)가 뒤섞여 있습니다. 배포 도구에서 쓸 수 있게, **파일 이름을 첫 번째 인자로 받아** 가장 **새로운 버전 3개를 새것부터** 한 줄씩 출력하는 스크립트 `/srv/lab/latest.sh` 를 만드세요.\n\n채점은 이 태그 파일과, 다른 목록 파일을 인자로 줘서 모두 실행해 봅니다. (`bash /srv/lab/latest.sh 파일`)',
     '글자순 정렬에서는 `v1.10.0` 이 `v1.9.3` 보다 앞에 옵니다. `sort` 에는 점으로 나뉜 숫자를 크기대로 비교하는 옵션이 있습니다(`man sort`). 거꾸로 정렬하는 옵션과 앞부분만 자르는 명령을 함께 쓰세요.',
     "cat > /srv/lab/latest.sh <<'EOF'\nsort -V -r \"$1\" | head -n 3\nEOF\nbash /srv/lab/latest.sh /srv/lab/tags.txt\n\n# sort -V 는 v1.9.3 < v1.10.0 처럼 숫자 덩어리를 크기로 비교한다. sort -r 만 쓰면 v1.9.3 이 v1.10.12 보다 앞서 나온다",
     TAGS, [chk('스크립트가 있다', '[ -s /srv/lab/latest.sh ]'),
            chk('태그 파일에서 최신 3개가 새것부터 나온다', 'bash /srv/lab/latest.sh /srv/lab/tags.txt > /tmp/.o1 2>/dev/null < /dev/null; printf "v2.0.0\\nv1.10.12\\nv1.10.2\\n" | cmp -s - /tmp/.o1'),
            chk('다른 목록 파일에서도 맞게 나온다', 'printf "v2.9.0\\nv10.0.1\\nv2.10.0\\nv9.9.9\\nv3.0.0\\nv10.0.0\\nv1.0.0\\n" > /tmp/.t2; bash /srv/lab/latest.sh /tmp/.t2 > /tmp/.o2 2>/dev/null < /dev/null; printf "v10.0.1\\nv10.0.0\\nv9.9.9\\n" | cmp -s - /tmp/.o2')])
# 2
b.nt('헤더는 맨 위에 두고 부서별·연봉순으로 정렬하기',
     '`/srv/lab/staff.csv` 는 첫 줄이 헤더(`dept,name,salary`)인 CSV 입니다. 정렬한 결과를 `/srv/lab/staff_sorted.csv` 에 저장하세요.\n\n- 헤더는 **맨 윗줄 그대로**\n- 나머지는 **부서(dept) 알파벳 순**, 같은 부서 안에서는 **연봉이 높은 사람부터**\n\n원본 파일은 건드리지 마세요.',
     '그냥 `sort` 에 통째로 넣으면 헤더도 다른 줄처럼 섞입니다. 헤더 한 줄과 나머지를 따로 처리해 이어 붙이세요. 정렬 키는 열마다 따로 주고, 숫자 열에는 숫자 비교와 거꾸로 옵션을 붙입니다.',
     "( head -n 1 /srv/lab/staff.csv; tail -n +2 /srv/lab/staff.csv | sort -t, -k1,1 -k3,3nr ) > /srv/lab/staff_sorted.csv\ncat /srv/lab/staff_sorted.csv\n\n# -t, 는 구분자, -k1,1 은 1열만, -k3,3nr 은 3열을 숫자 내림차순. -k3 처럼 끝을 안 적으면 3열 이후 전부가 키가 된다",
     STAFF, [chk('원본 staff.csv 는 그대로다', '[ "$(wc -l < /srv/lab/staff.csv)" -eq 9 ] && [ "$(head -n 1 /srv/lab/staff.csv)" = "dept,name,salary" ] && [ "$(sed -n 2p /srv/lab/staff.csv)" = "ops,kim,320" ]'),
             chk('헤더가 맨 위에 있고 부서순·연봉 내림차순이다', 'printf "dept,name,salary\\ncs,yoon,2100\\ncs,park,280\\ndev,choi,1200\\ndev,lee,450\\ndev,han,95\\nops,seo,1500\\nops,kim,320\\nops,bae,80\\n" | cmp -s - /srv/lab/staff_sorted.csv')])
# 3
b.nt('두 번 이상 나온 주문과 한 번만 나온 주문 나누기',
     '`/srv/lab/orders.log` 에는 주문 번호가 **정렬되지 않은 채** 한 줄에 하나씩 쌓여 있습니다. 같은 번호가 여러 번 들어온 것이 의심됩니다.\n\n- `/srv/lab/dup.txt`: **두 번 이상** 나온 번호 (번호마다 한 줄씩)\n- `/srv/lab/once.txt`: **딱 한 번만** 나온 번호',
     '`uniq` 는 바로 옆 줄과만 비교합니다. 먼저 같은 번호끼리 붙게 하세요. `uniq` 에는 중복된 줄만, 또는 중복 없는 줄만 보여 주는 옵션이 하나씩 있습니다.',
     "sort /srv/lab/orders.log | uniq -d > /srv/lab/dup.txt\nsort /srv/lab/orders.log | uniq -u > /srv/lab/once.txt\ncat /srv/lab/dup.txt; echo ---; cat /srv/lab/once.txt\n\n# uniq -d 는 중복된 줄을 한 번씩, -u 는 겹치지 않는 줄만. sort 없이 쓰면 떨어져 있는 같은 번호를 중복으로 보지 못한다",
     ORDERS, [chk('중복된 번호 목록이 맞다', 'sort /srv/lab/dup.txt 2>/dev/null > /tmp/.d3; printf "ORD-1001\\nORD-1002\\nORD-1003\\nORD-1008\\n" | cmp -s - /tmp/.d3'),
              chk('한 번만 나온 번호 목록이 맞다', 'sort /srv/lab/once.txt 2>/dev/null > /tmp/.u3; printf "ORD-1004\\nORD-1005\\nORD-1006\\nORD-1007\\n" | cmp -s - /tmp/.u3')])
# 4
b.nt('줄이 밀린 파일에 패치를 적용했다가 되돌리기',
     '`/srv/lab/fix.patch` 는 서버 설정(`server.conf`)의 값 두 개를 바꾸는 패치(`a/`, `b/` 경로 접두어가 붙은 unified diff)입니다. 그런데 실제 설정 `/srv/lab/app/server.conf` 에는 맨 위에 주석이 몇 줄 더 붙어서 줄 번호가 패치를 만들 때와 다릅니다.\n\n1. 패치를 `/srv/lab/app/server.conf` 에 **적용**하고, `patch` 가 출력한 내용을 `/srv/lab/patch.log` 에 남기세요.\n2. 패치가 적용된 파일을 `/srv/lab/server.conf.patched` 로 복사해 두세요.\n3. 값이 틀렸다는 연락이 와서, 같은 패치로 **되돌려** 설정을 처음 상태로 돌려놓으세요. 되돌릴 때의 출력도 같은 `patch.log` 에 **이어서** 남기세요.\n\n`.orig`, `.rej` 같은 찌꺼기 파일은 남기지 마세요.',
     '`patch` 의 경로 접두어를 몇 개 뗄지 정하는 옵션과, 대상 폴더를 정하는 옵션이 있습니다. 되돌릴 때는 방향을 뒤집는 옵션을 씁니다. 줄 번호가 달라도 같은 모양의 줄을 찾아 맞춰 주는 것이 `patch` 의 기본 동작인데, 이렇게 맞춰 적용하면 원본 백업을 만드는 부작용이 따라옵니다. 끝난 뒤 폴더를 `ls -A` 로 확인하세요.',
     "cd /srv/lab\npatch --no-backup-if-mismatch -p1 -d /srv/lab/app < /srv/lab/fix.patch > /srv/lab/patch.log\ncat /srv/lab/patch.log\ncp /srv/lab/app/server.conf /srv/lab/server.conf.patched\npatch --no-backup-if-mismatch -R -p1 -d /srv/lab/app < /srv/lab/fix.patch >> /srv/lab/patch.log\ncat /srv/lab/app/server.conf\n\n# 줄이 밀려 적용되면 patch 가 .orig 백업을 자동으로 만든다(--no-backup-if-mismatch 로 끄거나 rm 으로 치운다). 출력의 'succeeded at 4 (offset 3 lines)' 가 줄이 3칸 밀렸지만 맞춰 적용했다는 뜻. -R 은 패치를 거꾸로 적용한다. 먼저 --dry-run 으로 시험해 볼 수도 있다",
     PATCH, [chk('적용 출력이 로그에 남아 있다', 'grep -q "succeeded at 4 (offset 3 lines)" /srv/lab/patch.log'),
             chk('되돌릴 때의 출력도 이어서 남아 있다', '[ "$(grep -c "^patching file server.conf" /srv/lab/patch.log)" -eq 2 ]'),
             chk('패치가 적용된 복사본이 맞다', 'printf "# managed by ops\\n# do not edit by hand\\n# 2026-11\\nport=8080\\nworkers=4\\ntimeout=60\\nlog_level=info\\n" | cmp -s - /srv/lab/server.conf.patched'),
             chk('실제 설정은 처음 상태로 돌아와 있다', 'printf "# managed by ops\\n# do not edit by hand\\n# 2026-11\\nport=8080\\nworkers=2\\ntimeout=30\\nlog_level=info\\n" | cmp -s - /srv/lab/app/server.conf'),
             chk('.orig, .rej 가 남아 있지 않다', '[ -z "$(ls -A /srv/lab/app | grep -E "[.](orig|rej)$")" ] && [ -z "$(ls -A /srv/lab | grep -E "[.](orig|rej)$")" ]')])
# 5
b.nt('불필요한 폴더를 빼고 zip 으로 묶어 내용 확인하기',
     '웹 사이트 폴더 `/srv/lab/site` 를 배포용 `/srv/lab/site.zip` 으로 묶으려 합니다. 압축 안의 경로는 `site/` 로 시작해야 합니다.\n\n- `node_modules`, `.git`, `logs` 폴더 안의 것과 `*.tmp` 파일은 **넣지 마세요**\n- 다 묶은 뒤, zip 안에 들어간 **파일 이름만** 한 줄에 하나씩 `/srv/lab/zip_list.txt` 에 저장하세요 (폴더 항목 제외)',
     '`zip` 은 폴더를 통째로 넣는 옵션과 패턴으로 제외하는 옵션이 따로 있습니다. 제외 패턴은 zip 안의 경로 기준이라 따옴표로 묶어 쉘이 펼치지 않게 하세요. 목록은 `unzip` 에서 이름만 한 줄씩 보여 주는 옵션이 있습니다.',
     "cd /srv/lab\nzip -r site.zip site -x 'site/node_modules/*' 'site/.git/*' 'site/logs/*' '*.tmp'\nunzip -Z1 site.zip | grep -v '/$' > zip_list.txt\ncat zip_list.txt\n\n# -x 패턴은 따옴표로 막아야 zip 이 직접 해석한다. unzip -Z1 은 이름만 한 줄씩, unzip -l 은 크기와 날짜가 섞여 나온다",
     SITE, [chk('zip 이 온전하다', 'unzip -tq /srv/lab/site.zip >/dev/null 2>&1'),
            chk('필요한 파일만 들어 있다', 'unzip -Z1 /srv/lab/site.zip 2>/dev/null | grep -v "/$" | sort > /tmp/.z; printf "site/css/app.css\\nsite/index.html\\nsite/js/app.js\\n" | cmp -s - /tmp/.z'),
            chk('저장한 목록이 zip 안의 파일 이름과 같다', 'grep -v "/$" /srv/lab/zip_list.txt 2>/dev/null | sort > /tmp/.zl; printf "site/css/app.css\\nsite/index.html\\nsite/js/app.js\\n" | cmp -s - /tmp/.zl')])
# 6
b.nt('회전된 로그에서 깨진 gz 를 가리고 에러 합산하기',
     '`/srv/lab/logs` 에는 오늘 로그 `app.log` 와 회전된 `app.log.1.gz`, `app.log.2.gz`, `app.log.3.gz` 가 있습니다. 전송 중 끊겨서 하나는 **깨졌습니다**.\n\n- 깨진 gz 파일 **이름만** `/srv/lab/bad.txt` 에 저장하세요\n- **온전한** 회전 파일들(`.gz`)에서 대문자 `ERROR` 가 든 줄의 **합계**를 숫자로 `/srv/lab/errors.txt` 에 저장하세요 (깨진 파일과 오늘 로그 제외)',
     'gzip 에는 풀지 않고 파일이 온전한지만 검사하는 옵션이 있고, 결과는 종료 코드로 알려 줍니다. `zcat` 과 `zgrep` 은 압축을 풀지 않고 내용을 읽습니다. 파일마다 따로 세지 말고 합쳐서 세세요.',
     "cd /srv/lab/logs\nfor f in *.gz; do gzip -t \"$f\" 2>/dev/null || echo \"$f\"; done > /srv/lab/bad.txt\nfor f in *.gz; do gzip -t \"$f\" 2>/dev/null && zcat \"$f\"; done | grep -c ERROR > /srv/lab/errors.txt\ncat /srv/lab/bad.txt /srv/lab/errors.txt\n\n# gzip -t 는 온전하면 0, 깨졌으면 0이 아닌 값. 끝부분(검사값)만 잘린 gz 는 zcat 하면 내용을 전부 내보낸 뒤에야 오류를 내서, 그냥 합치면 깨진 파일의 ERROR 까지 세어 틀어진다. 소문자 error 줄은 세지 않는다",
     LOGS, [chk('깨진 gz 의 이름을 저장했다', '[ "$(sed "s#.*/##" /srv/lab/bad.txt 2>/dev/null | grep -v "^$")" = "app.log.3.gz" ]'),
            chk('온전한 gz 의 ERROR 합계가 맞다', '[ "$(tr -d " \\n" < /srv/lab/errors.txt 2>/dev/null)" = "5" ]'),
            chk('로그 파일은 그대로다', 'ls /srv/lab/logs | tr "\\n" " " | grep -qx "app.log app.log.1.gz app.log.2.gz app.log.3.gz "')])
# 7
b.nt('차단 IP 목록 파일로 접속 기록 걸러내기',
     '`/srv/lab/blocklist.txt` 에 차단할 IP 가 한 줄에 하나씩 있고, `/srv/lab/access.log` 는 접속 기록입니다. **차단 목록의 IP 로 들어온 요청 줄만** 걸러 내는 스크립트 `/srv/lab/blocked.sh` 를 만드세요.\n\n`bash /srv/lab/blocked.sh 목록파일 로그파일` 처럼 두 파일을 인자로 받고, 걸린 줄을 로그에 있던 순서대로 출력합니다. `198.51.100.7` 을 막을 때 `198.51.100.70` 의 요청이 같이 걸리면 안 됩니다. 채점은 다른 파일 두 개로도 실행해 봅니다.',
     '패턴을 파일에서 읽어 오는 옵션이 있습니다. 목록의 IP 는 정규식이 아니라 글자 그대로의 문자열이고(점은 아무 글자가 아닙니다), 뒤에 숫자가 더 붙은 다른 IP 에 걸리면 안 되니 "낱말 단위"로 맞추는 옵션도 필요합니다.',
     "cat > /srv/lab/blocked.sh <<'EOF'\ngrep -Fwf \"$1\" \"$2\"\nEOF\nbash /srv/lab/blocked.sh /srv/lab/blocklist.txt /srv/lab/access.log\n\n# -F 는 정규식이 아닌 글자 그대로, -w 는 앞뒤가 낱말 글자가 아닐 때만, -f 는 패턴을 파일에서 읽는다. -F 없이 쓰면 점이 아무 글자와 맞아 198a51b100c7 같은 줄도 걸린다",
     BLOCK, [chk('스크립트가 있다', '[ -s /srv/lab/blocked.sh ]'),
             chk('주어진 파일에서 차단 IP 요청만 걸린다', 'bash /srv/lab/blocked.sh /srv/lab/blocklist.txt /srv/lab/access.log > /tmp/.o7 2>/dev/null < /dev/null; printf "198.51.100.7 GET /index 200\\n203.0.113.20 POST /login 401\\n198.51.100.7 GET /cart 200\\n" | cmp -s - /tmp/.o7'),
             chk('다른 파일로도 맞게 걸린다', 'printf "203.0.113.9\\n192.0.2.4\\n" > /tmp/.l8; printf "10.0.0.1 GET /a 200\\n203.0.113.9 GET /b 200\\n203.0.113.90 GET /c 200\\n192.0.2.40 GET /d 200\\n203a0b113c9 GET /e 400\\n192.0.2.4 PUT /f 204\\n" > /tmp/.a8; bash /srv/lab/blocked.sh /tmp/.l8 /tmp/.a8 > /tmp/.o8 2>/dev/null < /dev/null; printf "203.0.113.9 GET /b 200\\n192.0.2.4 PUT /f 204\\n" | cmp -s - /tmp/.o8')])
# 8
b.nt('내용만 고치고 수정 시각은 그대로 두기',
     '`/srv/lab/etc/app.conf` 의 `debug=true` 를 `debug=false` 로 바꾸려 합니다. 그런데 이 서버는 "파일의 **수정 시각**이 바뀌면 설정이 바뀐 것으로 보고" 알림을 보내는 감시 도구를 쓰고 있어서, 값은 고치되 **수정 시각은 지금 그대로** 남겨야 합니다. 같은 폴더의 `db.conf` 는 건드리지 마세요.',
     '고치기 전에 지금의 수정 시각을 어딘가에 남겨 두면 나중에 되돌릴 수 있습니다. `touch` 에는 다른 파일의 시각을 그대로 가져오는 옵션이 있습니다.',
     "cd /srv/lab/etc\nstat -c %y app.conf\ntouch -r app.conf /tmp/ref.conf\nsed -i 's/^debug=true$/debug=false/' app.conf\ntouch -r /tmp/ref.conf app.conf\nstat -c %y app.conf\ncat app.conf\n\n# sed -i 로 고치면 수정 시각이 지금으로 바뀐다. touch -r 기준파일 대상 은 기준 파일의 시각을 대상에 복사한다 (시각을 직접 적어도 되지만 틀리기 쉽다)",
     CONF, [chk('값이 바뀌었다', 'printf "debug=false\\n" | cmp -s - /srv/lab/etc/app.conf'),
            chk('수정 시각이 그대로다', '[ "$(stat -c %Y /srv/lab/etc/app.conf)" = "$(date -u -d "2025-03-01 12:00:00" +%s)" ]'),
            chk('db.conf 는 그대로다', '[ "$(cat /srv/lab/etc/db.conf)" = "db=local" ]')])
# 9
b.choice('여러 글자 구분자로 칸 나누기', '`a::b::c` 처럼 콜론 두 개(`::`)로 칸이 나뉜 줄에서 둘째 칸 `b` 만 꺼내려고 합니다. 잘 되는 방법은?', '`cut` 의 구분자 옵션이 받는 글자 수와, 칸을 나누는 다른 도구를 떠올려 보세요.',
         ["awk -F'::' '{print $2}' 로 두 글자 구분자를 쓴다", "cut -d'::' -f2 로 구분자에 콜론 두 개를 적는다", 'cut -d: -f2 로 콜론 하나를 구분자로 쓴다', 'cut -c2 로 둘째 글자만 자른다'], 0,
         'cut 의 -d 는 글자 한 개만 받아서 두 글자를 적으면 오류가 납니다. 콜론 하나로 자르면 `::` 사이의 빈 칸이 둘째 칸이 되어 `b` 가 아니라 빈 줄이 나옵니다(`b` 는 셋째 칸). awk 의 -F 는 여러 글자 구분자도 받습니다.')
# 10
b.fill('두 번 이상 나온 줄만', '정렬한 주문 번호에서 **두 번 이상 나온 번호만** 한 번씩 보려고 합니다. 빈칸을 채우세요.', '3번 실습에서 쓴 옵션입니다.',
       'sort orders.log | uniq -{0}', ['d', 'u', 'c', 'i', 'f'], [0],
       '-d 는 중복된 줄을 한 번씩만 보여 줍니다. -u 는 겹치지 않는 줄만, -c 는 줄 앞에 횟수를 붙입니다. uniq 는 이웃한 줄끼리만 비교해서 앞에 sort 가 필요합니다.')
# 11
b.order('패치 만들고 적용하고 되돌리기', '파일을 고쳐 패치를 배포하려고 합니다. 패치를 **만들고**, 실제로 적용하기 전에 **시험하고**, **적용하고**, 문제가 생겨 **되돌리는** 순서로 놓으세요.', '실제로 바꾸기 전에 확인하는 단계가 어디에 들어갈까요?',
        ['patch -p1 < fix.patch 로 패치를 적용한다', 'patch -R -p1 < fix.patch 로 적용을 되돌린다', 'diff -u a/app.conf b/app.conf > fix.patch 로 패치 파일을 만든다', 'patch --dry-run -p1 < fix.patch 로 적용되는지 시험한다'], [2, 3, 0, 1],
        '먼저 diff -u 로 패치를 만들고, --dry-run 으로 파일을 바꾸지 않고 적용될지 시험합니다. 문제가 없으면 적용하고, 잘못되면 같은 패치에 -R 을 붙여 거꾸로 적용해 되돌립니다.')

if __name__ == '__main__':
    preview(b)
