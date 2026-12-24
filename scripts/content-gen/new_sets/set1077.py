import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1077: 시스템 설계 단원 78(수평 확장과 상태) 실습 3 — 서버를 늘릴 때 드러나는 숨은 상태를 직접 고친다. 834 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 78 은 18%(퀴즈 785·830, 실습 829·834).
# 비교한 세트: 785(공유 저장소가 멈출 때·느려질 때 퀴즈), 830(예약 작업·실시간 연결·연결 풀·로컬 캐시 퀴즈),
#   829(세션을 공유 저장소로·서버 하나 더·부가 기록 실패), 834(세션 저장소 복제본·멈춘 동안의 담기), 1051(Redis 락·펜싱 토큰).
#   겹치지 않게: 830 이 퀴즈로 다룬 "예약 작업이 서버마다 돈다", "연결 풀 합이 DB 한도를 넘는다" 를 실습으로 고치고,
#   일관된 해시 링으로 서버 추가 때 옮겨지는 키 비율 재기, 서버마다 로컬 디스크에 흩어진 업로드를 공유 저장소로 모으기를 다룬다.
#   예약 작업 중복은 Redis 가 아니라 공유 디렉터리의 mkdir(원자적 생성)로 막아 1051 과 겹치지 않는다.
# 샌드박스 linux(etude-linux). 여러 서버는 디렉터리와 환경 변수로 흉내 낸다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body='', files=()):
    s = "rm -rf /srv/lab /srv/shared /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab /srv/shared"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"
    return s

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1077, '서버를 늘리면 겹치는 일 정리하기 실습: 서버마다 도는 예약 작업, DB 한도를 넘는 연결 풀, 일관된 해시 링, 흩어진 업로드 모으기',
               '서버를 한 대에서 여러 대로 늘릴 때 드러나는 숨은 상태를 직접 고칩니다. 서버마다 도는 예약 작업이 한 번만 돌게 하고, 늘어난 서버의 연결 풀 합을 DB 한도 안으로 맞추고, '
               '일관된 해시 링으로 키를 서버에 배정해 서버를 더할 때 옮겨지는 키 비율을 재고, 서버마다 로컬 디스크에 흩어진 업로드 파일을 공유 저장소로 모읍니다.',
               'linux', '시스템 설계', 78, 0, '🧩',
               [{"title": "Consistent hashing (Karger et al.)", "url": "https://en.wikipedia.org/wiki/Consistent_hashing"},
                {"title": "The Twelve-Factor App: Processes", "url": "https://12factor.net/processes"},
                {"title": "MariaDB: max_connections", "url": "https://mariadb.com/kb/en/server-system-variables/#max_connections"}], 1077)
b.use_case = '서버를 늘렸더니 메일이 세 번 가거나, DB 연결이 바닥나거나, 캐시가 통째로 비거나, 업로드한 파일이 가끔 안 보일 때 바로 고칠 수 있어요.'

# 1 예약 작업 한 번만
JOB1 = ("#!/bin/sh\n# 매분 모든 서버에서 cron 이 부른다. 서버 이름은 HOST, 이번 분은 SLOT(없으면 지금 분)\n"
        "slot=${SLOT:-$(date +%Y%m%d%H%M)}\n"
        "echo \"$slot $HOST 일일 보고서 메일 보냄\" >> /srv/shared/report.log\n")
S1 = setup(files=[('job.sh', JOB1)])
RUN1 = ('rm -f /srv/shared/report.log; base=$(date +%N); for k in 1 2 3 4 5; do s=t$base$k; '
        'SLOT=$s HOST=web1 /srv/lab/job.sh & SLOT=$s HOST=web2 /srv/lab/job.sh & SLOT=$s HOST=web3 /srv/lab/job.sh & wait; done; ')
b.nt('서버 세 대에서 도는 예약 작업이 한 번만 돌게 하기',
     '서버를 세 대로 늘렸더니 매일 보고서 메일이 세 통씩 갑니다. 같은 cron 설정이 서버마다 `/srv/lab/job.sh` 를 부르기 때문입니다(서버 이름은 `HOST`, 이번 분은 `SLOT` 환경 변수). 세 서버가 함께 보는 공유 디렉터리는 `/srv/shared` 입니다.\n\n'
     '`job.sh` 를 고쳐서, 세 서버가 **같은 SLOT 에 동시에** 불러도 메일(로그 한 줄)은 **한 번만** 나가게 하세요. 다음 SLOT 에는 또 한 번 나가야 합니다. 어느 서버가 보내든 상관없습니다.',
     '`mkdir` 은 이미 있으면 실패하고, 만들기와 확인이 한 번에 일어나서(원자적) 동시에 불러도 한 명만 성공합니다. `mkdir -p /srv/shared/locks` 를 해 두고 `mkdir /srv/shared/locks/report-$slot 2>/dev/null || exit 0` 처럼 먼저 잡은 서버만 보내게 하세요. `[ -e 파일 ] || touch 파일` 은 확인과 생성 사이에 다른 서버가 끼어들 수 있습니다.',
     "cat > /srv/lab/job.sh <<'EOF'\n#!/bin/sh\nslot=${SLOT:-$(date +%Y%m%d%H%M)}\nmkdir -p /srv/shared/locks\n"
     "mkdir /srv/shared/locks/report-$slot 2>/dev/null || exit 0\n"
     "echo \"$slot $HOST 일일 보고서 메일 보냄\" >> /srv/shared/report.log\nEOF\n"
     "SLOT=a HOST=web1 /srv/lab/job.sh & SLOT=a HOST=web2 /srv/lab/job.sh & wait; cat /srv/shared/report.log\n\n"
     "# 서버를 늘리면 '한 번만 해야 하는 일' 이 서버 수만큼 돈다. 공유 저장소의 원자적 잠금, DB 의 유일 키, 또는 예약 작업만 맡는 서버 한 대로 한 번만 돌게 한다(그 서버가 빠지면 아무도 안 돌리는 약점이 있다). 오래된 잠금 디렉터리는 주기적으로 지운다",
     S1,
     [chk('같은 SLOT 에 세 서버가 동시에 불러도 한 번만 보낸다', RUN1 + '[ $(wc -l < /srv/shared/report.log) = 5 ] && [ $(cut -d" " -f1 /srv/shared/report.log | sort -u | wc -l) = 5 ]'),
      chk('다음 SLOT 에는 다시 보낸다', 'rm -f /srv/shared/report.log; s=n$(date +%N); for x in a b; do for h in web1 web2 web3; do SLOT=$s$x HOST=$h /srv/lab/job.sh; done; done; [ $(wc -l < /srv/shared/report.log) = 2 ]')])

# 2 연결 풀 합
S2 = setup(r'''mkdir -p conf
for i in $(seq 1 12); do printf 'db.host=10.0.0.5\ndb.pool.max=40\ndb.pool.min=5\nhttp.port=8080\n' > conf/web$i.conf; done
echo 'max_connections=300' > db.conf
''')
b.nt('서버를 12대로 늘렸더니 DB 연결이 바닥났다: 풀 크기 다시 나누기',
     '앱 서버를 4대에서 12대로 늘렸더니 DB 가 `Too many connections` 를 냅니다. 서버마다 설정 `/srv/lab/conf/webN.conf` 의 `db.pool.max=40` 그대로인데, DB 한도는 `/srv/lab/db.conf` 의 `max_connections=300` 입니다.\n\n'
     '12개 설정 파일의 `db.pool.max` 를 모두 **같은 값**으로, 12대 합이 **DB 한도에서 관리용 30개를 뺀 수 이하**가 되는 **가장 큰 정수**로 바꾸세요. `db.pool.min` 이 그보다 크면 안 되고, 다른 줄은 건드리지 않습니다.',
     '(300 - 30) / 12 를 내림한 값이 서버마다의 최대입니다. `sed -i \'s/^db.pool.max=.*/db.pool.max=값/\' /srv/lab/conf/web*.conf` 로 한 번에 바꿉니다.',
     "per=$(( (300 - 30) / 12 )); echo $per\nsed -i \"s/^db.pool.max=.*/db.pool.max=$per/\" /srv/lab/conf/web*.conf\ngrep -h pool.max /srv/lab/conf/web*.conf | sort | uniq -c\n\n"
     "# 서버를 늘릴 때 서버당 풀을 그대로 두면 합이 DB 한도를 넘는다. 서버 수 × 풀 크기를 늘 DB 한도와 함께 보고, 서버가 많으면 앞에 연결 프록시(ProxySQL, PgBouncer 등)를 두어 DB 쪽 연결 수를 묶는다",
     S2,
     [chk('12대의 db.pool.max 가 모두 22 다', '[ "$(grep -h "^db.pool.max=" /srv/lab/conf/web*.conf | sort | uniq -c | tr -s " " | sed "s/^ //")" = "12 db.pool.max=22" ]'),
      chk('다른 줄은 그대로다', 'for f in /srv/lab/conf/web*.conf; do [ "$(grep -v "^db.pool.max=" $f | md5sum)" = "$(printf "db.host=10.0.0.5\\ndb.pool.min=5\\nhttp.port=8080\\n" | md5sum)" ] || exit 1; done; [ $(ls /srv/lab/conf | wc -l) = 12 ]')])

# 3 일관된 해시 링
S3 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s)
  for(h=1;h<=3;h++) for(v=0;v<50;v++) printf "%.0f web%d\n", int(rand()*4294967296), h > "ring.txt"
  for(v=0;v<50;v++) printf "%.0f web4\n", int(rand()*4294967296) > "web4.points"
  for(i=1;i<=2000;i++) printf "user:%d %.0f\n", i, int(rand()*4294967296) > "keys.txt" }'
sort -n ring.txt -o ring.txt
route(){ sort -n "$1" > /srv/.lab_r; awk 'NR==FNR{p[++n]=$1; s[n]=$2; next} {lo=1; hi=n; if($2>p[n]){print $1, s[1]; next} while(lo<hi){m=int((lo+hi)/2); if(p[m]>=$2) hi=m; else lo=m+1} print $1, s[lo]}' /srv/.lab_r keys.txt; }
route ring.txt > /srv/.lab_a3
cat ring.txt web4.points > /srv/.lab_r4; route /srv/.lab_r4 > /srv/.lab_b3; rm -f /srv/.lab_r /srv/.lab_r4
paste -d" " /srv/.lab_a3 /srv/.lab_b3 | awk '$2!=$4{m++} END{printf "%.4f\n", m/NR}' > /srv/.lab_m3
''')
b.nt('일관된 해시 링으로 키를 서버에 배정하고, 서버를 더할 때 옮겨지는 비율 재기',
     '캐시 서버 3대(web1~3)에 키를 나누려 합니다. `/srv/lab/ring.txt` 는 링 위의 점(`위치 서버`, 서버마다 50개, 위치는 0 ~ 2³²-1)이고, `/srv/lab/keys.txt` 는 키와 그 키의 해시(`키 해시`)입니다.\n\n'
     '1. 각 키를 **해시 이상인 첫 점의 서버**에 배정하세요. 해시가 모든 점보다 크면 **가장 작은 위치의 점**(링을 한 바퀴 돌아 처음)으로 갑니다. 결과를 `키 서버` 모양으로 keys.txt 와 같은 순서로 `/tmp/route3.txt` 에 쓰세요.\n'
     '2. web4 의 점(`/srv/lab/web4.points`)을 링에 더한 뒤 같은 규칙으로 다시 배정했을 때, 서버가 바뀌는 키의 비율(0~1)을 `/tmp/moved.txt` 에 소수 셋째 자리까지 쓰세요.',
     '링을 위치 순으로 정렬해 `awk` 배열에 넣고(첫 파일은 `NR==FNR`), 키마다 이진 탐색이나 순서대로 훑어 첫 점을 찾습니다. 두 번 배정한 결과를 `paste` 로 붙여 서버 열이 다른 줄을 셉니다. 서버 3대 → 4대면 이론상 약 1/4 이 옮겨집니다. 나머지 연산(해시 % 서버 수)이었다면 약 3/4 이 옮겨집니다.',
     "cd /srv/lab\nroute() { sort -n \"$1\" | awk 'NR==FNR {p[++n]=$1; s[n]=$2; next}\n  {for (i=1; i<=n; i++) if (p[i] >= $2) {print $1, s[i]; next}; print $1, s[1]}' - keys.txt; }\n"
     "route ring.txt > /tmp/route3.txt\ncat ring.txt web4.points > /tmp/ring4; route /tmp/ring4 > /tmp/route4.txt\n"
     "paste -d' ' /tmp/route3.txt /tmp/route4.txt | awk '$2 != $4 {m++} END {printf \"%.3f\\n\", m/NR}' > /tmp/moved.txt; cat /tmp/moved.txt\n\n"
     "# 링에서는 새 서버가 자기 점 바로 앞 구간만 가져가므로 약 1/N 만 옮겨진다. 서버마다 점을 여러 개(가상 노드) 두는 것은 구간을 고르게 나누기 위해서다",
     S3,
     [chk('키마다 배정된 서버가 맞다', '[ "$(grep . /tmp/route3.txt 2>/dev/null | tr -s " " | md5sum)" = "$(md5sum < /srv/.lab_a3)" ]'),
      chk('옮겨지는 비율이 맞다', 'g=$(tr -d "[:space:]" < /tmp/moved.txt 2>/dev/null); [ -n "$g" ] && awk -v g="$g" -v e="$(cat /srv/.lab_m3)" \'BEGIN {d=g-e; if (d<0) d=-d; exit !(g ~ /^0?\\.[0-9]+$/ && d <= 0.002)}\'')])

# 4 흩어진 업로드 모으기
S4 = setup(r'''for h in web1 web2 web3; do mkdir -p local/$h/uploads; done
awk -v s=''' + RND + r''' 'BEGIN{srand(s); for(i=1;i<=90;i++){ h="web" (1+int(rand()*3)); f=sprintf("local/%s/uploads/img%03d.jpg", h, i); print "photo " i > f; close(f) }
  for(k=0;k<8;k++){ i=1+int(rand()*90); for(h=1;h<=3;h++){ f=sprintf("local/web%d/uploads/img%03d.jpg", h, i); if(system("[ -e " f " ]")!=0){ print "photo " i > f; close(f); break } } }
  for(k=0;k<6;k++){ n=sprintf("avatar%02d.png", k); print "avatar " k " v1" > ("local/web1/uploads/" n); close("local/web1/uploads/" n); h=2+int(rand()*2); print "avatar " k " v" h > ("local/web" h "/uploads/" n); close("local/web" h "/uploads/" n) } }'
''')
b.nt('서버마다 로컬 디스크에 흩어진 업로드를 공유 저장소로 모으기',
     '서버가 한 대일 때 만든 업로드 기능이 파일을 각 서버의 로컬 디스크(`/srv/lab/local/web1~3/uploads`)에 저장해서, 다른 서버로 요청이 가면 사진이 안 보입니다. 앞으로는 공유 저장소 `/srv/shared/uploads` 하나만 쓰기로 했습니다.\n\n'
     '세 서버의 파일을 모두 `/srv/shared/uploads` 로 **복사**하세요(로컬 쪽은 그대로 둡니다).\n\n'
     '- 이름과 내용이 같은 파일이 여러 서버에 있으면 **하나만** 둡니다.\n- 이름은 같은데 **내용이 다른** 파일은 덮어쓰지 말고, 그 이름의 파일들을 모두 `서버-원래이름`(예: `web2-avatar03.png`)으로 둡니다. 원래 이름 그대로의 파일은 두지 않습니다.',
     '`md5sum /srv/lab/local/*/uploads/*` 로 이름별 내용을 비교할 수 있습니다. 이름마다 서로 다른 해시가 몇 개인지 세어(`sort -u`), 1개면 그대로 한 번 복사, 2개 이상이면 서버 이름을 붙여 복사합니다.',
     "mkdir -p /srv/shared/uploads; cd /srv/lab/local\nfor n in $(ls */uploads | grep -v ':' | grep . | sort -u); do\n"
     "  k=$(md5sum */uploads/$n 2>/dev/null | cut -d' ' -f1 | sort -u | wc -l)\n"
     "  for f in */uploads/$n; do [ -e \"$f\" ] || continue\n"
     "    if [ $k = 1 ]; then cp \"$f\" /srv/shared/uploads/$n; else cp \"$f\" /srv/shared/uploads/${f%%/*}-$n; fi\n  done\ndone\nls /srv/shared/uploads | wc -l\n\n"
     "# 서버를 여러 대로 늘리려면 서버 로컬에 남는 상태(업로드, 세션, 캐시 파일)를 공유 저장소나 오브젝트 스토리지로 옮겨야 한다. 옮길 때 이름 충돌을 덮어쓰면 누군가의 파일이 조용히 사라진다",
     S4,
     [chk('모든 내용이 빠짐없이 한 번씩 있다', '[ -d /srv/shared/uploads ] && [ "$(cat /srv/lab/local/*/uploads/* | sort -u | md5sum)" = "$(cat /srv/shared/uploads/* 2>/dev/null | sort | md5sum)" ]'),
      chk('내용이 같은 파일은 원래 이름 하나로 있다', 'cd /srv/lab/local; for n in $(ls */uploads | grep -v ":" | grep . | sort -u); do k=$(cat */uploads/$n 2>/dev/null | sort -u | wc -l); if [ $k = 1 ]; then [ -f /srv/shared/uploads/$n ] && [ "$(cat /srv/shared/uploads/$n)" = "$(cat */uploads/$n 2>/dev/null | head -1)" ] || exit 1; fi; done'),
      chk('내용이 다른 같은 이름은 서버 이름을 붙여 모두 있다', 'cd /srv/lab/local; c=0; for n in $(ls */uploads | grep -v ":" | grep . | sort -u); do k=$(cat */uploads/$n 2>/dev/null | sort -u | wc -l); if [ $k -gt 1 ]; then c=1; [ ! -e /srv/shared/uploads/$n ] || exit 1; for f in */uploads/$n; do [ -e "$f" ] || continue; cmp -s "$f" /srv/shared/uploads/${f%%/*}-$n || exit 1; done; fi; done; [ $c = 1 ]')])

b.choice('해시 링에 서버마다 점을 여러 개 두는 까닭',
         '일관된 해시 링에 서버마다 점을 하나씩만 두었더니, 서버 3대 중 한 대가 키의 60% 를 맡았습니다. 서버마다 점을 50개씩(가상 노드) 두면 무엇이 나아질까요?',
         '점이 하나면 서버마다 맡는 구간의 길이가 들쭉날쭉합니다.',
         ['서버마다 맡는 키 양이 고르게 된다', '키를 찾는 데 해시를 계산하지 않아도 된다', '서버를 더해도 키가 하나도 옮겨지지 않는다', '같은 키가 여러 서버에 복제된다'], 0,
         '점이 하나면 구간 길이가 무작위라 한 서버가 큰 구간을 맡기 쉽습니다. 점을 여러 개 흩어 두면 구간이 잘게 나뉘어 서버마다 몫이 고르게 되고, 서버를 더하거나 뺄 때 옮겨지는 키도 여러 서버에 고르게 나뉩니다. 서버를 더하면 약 1/N 은 여전히 옮겨집니다.')

b.fill('서버를 더해도 키가 조금만 옮겨지게',
       '캐시 서버를 3대에서 4대로 늘렸더니 키의 약 3/4 이 다른 서버로 가서 캐시가 거의 비었습니다. 키를 `해시 % 서버 수` 로 나눴기 때문입니다. 서버를 더해도 약 1/4 만 옮겨지게 하는 방법은?',
       '서버와 키를 같은 원 위에 올려 놓는 방식입니다.',
       '{0} 으로 키를 서버에 배정한다',
       ['일관된 해시(해시 링)', '라운드 로빈', '무작위 배정', '서버 수를 늘 짝수로'], [0],
       '해시 링에서는 새 서버가 자기 점 앞 구간만 가져가므로 약 1/N 만 옮겨집니다. 나머지 연산은 서버 수가 바뀌면 거의 모든 키의 자리가 바뀝니다. 라운드 로빈·무작위는 같은 키가 늘 같은 서버로 가지 않아 캐시에 맞지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 서버들이 함께 보는 폴더에 이번 분의 이름으로 mkdir 을 해 본다. 같은 이름은 한 서버만 만들 수 있어, 못 만든 서버는 그만둔다
```edit /srv/lab/job.sh
 slot=${SLOT:-$(date +%Y%m%d%H%M)}
+mkdir -p /srv/shared/locks
+mkdir /srv/shared/locks/report-$slot 2>/dev/null || exit 0
 echo "$slot $HOST 일일 보고서 메일 보냄" >> /srv/shared/report.log
```

SLOT=a HOST=web1 /srv/lab/job.sh & SLOT=a HOST=web2 /srv/lab/job.sh & wait; cat /srv/shared/report.log

# 서버를 늘리면 '한 번만 해야 하는 일' 이 서버 수만큼 돈다. 공유 저장소의 원자적 잠금, DB 의 유일 키, 또는 예약 작업만 맡는 서버 한 대로 한 번만 돌게 한다(그 서버가 빠지면 아무도 안 돌리는 약점이 있다). 오래된 잠금 디렉터리는 주기적으로 지운다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/route.sh', runs=['cd /srv/lab; sh route.sh ring.txt > /tmp/route3.txt', 'cd /srv/lab; cat ring.txt web4.points > /tmp/ring4; sh route.sh /tmp/ring4 > /tmp/route4.txt', 'paste -d\' \' /tmp/route3.txt /tmp/route4.txt | awk \'$2 != $4 {m++} END {printf "%.3f\\n", m / NR}\' > /tmp/moved.txt; cat /tmp/moved.txt'], show='sh /srv/lab/route.sh /srv/lab/ring.txt > /tmp/route3.txt; head -3 /tmp/route3.txt\n# web4 의 점을 더한 링으로 다시 배정한다\ncat /srv/lab/ring.txt /srv/lab/web4.points > /tmp/ring4\nsh /srv/lab/route.sh /tmp/ring4 > /tmp/route4.txt\n# 두 결과를 나란히 붙이면 한 줄이 "키 서버 키 서버" 다. 서버(둘째 칸과 넷째 칸)가 다른 줄의 비율을 센다\npaste -d\' \' /tmp/route3.txt /tmp/route4.txt | awk \'$2 != $4 {m++} END {printf "%.3f\\n", m / NR}\' > /tmp/moved.txt; cat /tmp/moved.txt', buttons=['sh /srv/lab/route.sh /srv/lab/ring.txt | head -5'], hint='뼈대는 `sh /srv/lab/route.sh 링파일` 로 돌립니다. 링의 점은 위치 순으로 정렬돼 있으니 앞에서부터 보며 처음 만난 "위치가 해시 이상" 인 점이 답입니다. 2번은 두 결과를 `paste -d\' \'` 로 나란히 붙이고, `awk \'$2 != $4 {m++} END {printf "%.3f\\n", m / NR}\'` 로 서버가 다른 줄의 비율을 셉니다. 서버 3대 → 4대면 약 1/4 이 옮겨집니다.', code=r'''
#!/bin/sh
# keys.txt 의 키마다 링에서 서버를 골라 "키 서버" 를 찍는다. 사용: sh route.sh 링파일
sort -n "$1" | awk '
  NR == FNR { p[++n] = $1; s[n] = $2; next }       # 링의 점을 위치 순으로: p[i] = 위치, s[i] = 서버. 점은 모두 n 개
  {                                                 # keys.txt 의 한 줄: $1 = 키, $2 = 해시
    #[ 해시가 모든 점보다 클 때 갈 곳을 srv 에 먼저 담아 둔다: 위치가 가장 작은 점(1번)의 서버
    #> 링을 한 바퀴 돌아 처음으로 온다
    #| srv = "?"
    srv = s[1]
    #]
    for (i = 1; i <= n; i++) {
      #[ 위치 p[i] 가 해시 이상인 첫 점을 만나면 srv 에 그 서버를 담고 break 로 멈춘다
      if (p[i] >= $2) { srv = s[i]; break }
      #]
    }
    print $1, srv
  }' - /srv/lab/keys.txt
'''),
    4: dict(file='/srv/lab/collect.sh', runs=['bash /srv/lab/collect.sh'], run=True, hint='`md5sum /srv/lab/local/*/uploads/*` 로 이름별 내용을 눈으로 비교할 수 있습니다. 복사는 `cp 원본 새이름` 이고, 변수와 글자를 붙일 때는 `$OUT/$server-$n` 처럼 `$이름` 을 이어 적습니다. 잘못 돌렸으면 `/srv/shared/uploads` 를 비우고 다시 돌리면 됩니다.', code=r'''
#!/bin/bash
# 서버마다 흩어진 업로드를 /srv/shared/uploads 로 모은다
OUT=/srv/shared/uploads
mkdir -p $OUT
cd /srv/lab/local
for n in $(ls web1/uploads web2/uploads web3/uploads | grep '\.' | sort -u); do
  # kinds: 이 이름을 가진 파일들의 내용이 몇 가지인지
  kinds=$(md5sum */uploads/$n | cut -d' ' -f1 | sort -u | wc -l)
  for f in */uploads/$n; do
    server=${f%%/*}      # web1, web2, web3 가운데 하나
    if [ $kinds = 1 ]; then
      #[ 내용이 모두 같을 때: 파일($f)을 원래 이름($n) 그대로 $OUT 에 복사한다
      #> 내용이 같으니 여러 번 덮어써도 결과가 같다
      #| :
      cp $f $OUT/$n
      #]
    else
      #[ 이름은 같은데 내용이 다를 때: 서버 이름을 앞에 붙여 "서버-원래이름" 으로 복사한다
      #> 서버 이름을 붙이면 서로 덮어쓰지 않는다
      #| :
      cp $f $OUT/$server-$n
      #]
    fi
  done
done
ls $OUT | wc -l
'''),
})

if __name__ == '__main__':
    preview(b)
