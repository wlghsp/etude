import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 651: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 두 번째 짝 실습. 로그 시간 구간, curl 로 리다이렉트·POST, [ ] 따옴표 버그, trap 정리, 재시도 함수, find -newer, ssh_config 우선순위.
# 비교한 기존 리눅스 터미널 실습(DB 조회, 2026-11-24):
#  - 641: 하드 링크/inode, 깨진 링크, HUP, kill -9, date 백업 이름, date -d, 중괄호 확장, & + wait  → 이 세트는 링크·신호 종류·날짜·확장을 반복하지 않는다.
#  - 341/15/47/48: awk '$9==404', 합계, grep -c, ERROR 줄 → 여기는 "두 시각 사이" 구간 추출(awk 문자열 비교)이라 새롭다.
#  - 235/18: curl -w 로 상태 코드 읽기, 헤더 한 값 꺼내기, 연결 거부 종료 코드 → 여기는 리다이렉트를 따라가 최종 URL·본문 얻기(-L, -w url_effective), JSON 을 헤더와 함께 POST(보내는 쪽)라 새롭다.
#  - 50/21/642/347: 작은따옴표/큰따옴표, 공백 이름 이동/삭제 → 여기는 스크립트의 [ $1 = ... ] 가 빈 인자·공백·* 에서 깨지는 버그를 고치는 것이라 새롭다.
#  - 641 #3·#4: 신호를 받는 쪽이 HUP 처리/TERM 무시 → 여기는 TERM 을 받으면 lock 파일을 치우고 끝나는 trap 을 직접 쓰는 것이라 새롭다.
#  - 643/648/649/650/569 (리뷰 반영): find -newer(643:1·648:4·650:7), retry 반복(649:2)·"$@"(479), curl -L 빈칸(569:10)은 겹쳐서 이 세트에서 뺐다. 빈칸·순서·객관식도 그 소재를 쓰지 않는다.
#  - 124: ssh 설정 파일 쓰기, 235: getent/ip route → 여기는 Host * 가 위에 있어서 개별 호스트 설정이 무시되는 "첫 일치 우선" 문제를 ssh -G 로 읽고 고치기.
# 샌드박스(etude-linux)에는 sshd 가 없어 실제 접속·scp 는 못 한다. ssh -G 는 접속 없이 적용될 값만 출력하므로 설정 읽기로 대체. 학습자는 root.
# curl 대상은 setup 이 띄우는 perl HTTP 응답기(127.0.0.1:8081, 영구 루프). 최종 URL·본문·작업 번호는 setup 때 무작위로 정해 /var/tmp 에 숨긴다.
# 체크의 프로세스 확인은 [j]ob.sh 식 또는 PID 파일로 한다(자기 명령줄 매칭 방지).

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/*.log /tmp/.chk*; mkdir -p /srv/lab")

# 1: 시각이 들어 있는 로그 (10:00~10:40, 3초·7초의 배수 초마다 한 줄)
LOG = CLEAN + r"""
perl -e 'for $s (0..2399) { next unless $s%3==0 || $s%7==0; $l = $s%41==0 ? "ERROR" : $s%13==0 ? "WARN" : "INFO"; printf "2026-11-24 %02d:%02d:%02d %s worker-%d handled request %d\n", 10+int($s/3600), int($s/60)%60, $s%60, $l, $s%4, 1000+$s }' > /srv/lab/app.log
awk '$2>="10:15:00" && $2<"10:20:00"' /srv/lab/app.log > /var/tmp/.exp_win"""

# 2,3: HTTP 응답기
WEB = CLEAN + r"""
pkill -f '^perl /var/tmp/\.labhttp' 2>/dev/null; sleep 0.5
tok=$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n'); code=$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')
echo "$tok" > /var/tmp/.tok
echo "http://127.0.0.1:8081/v2/$tok/home" > /var/tmp/.final
printf 'welcome home. visit code: %s\n' "$code" > /var/tmp/.body
: > /var/tmp/.req.log; : > /var/tmp/.ids
cat > /var/tmp/.labhttp.pl <<'EOF'
use IO::Socket::INET;
open F, '<', '/var/tmp/.tok'; chomp(my $tok = <F>); close F;
open F, '<', '/var/tmp/.body'; my $home = join '', <F>; close F;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 8081, Listen => 20, ReuseAddr => 1) or die;
my $HEAD = 0;
sub resp { my ($c, $code, $reason, $hdr, $body) = @_; print $c "HTTP/1.1 $code $reason\r\n${hdr}Content-Length: " . length($body) . "\r\nConnection: close\r\n\r\n" . ($HEAD ? '' : $body); }
while (my $c = $s->accept) {
  eval {
  local $SIG{ALRM} = sub { die "timeout\n" }; alarm 3;
  my $line = <$c>; die "eof\n" unless defined $line;
  my ($m, $p) = split ' ', $line;
  $HEAD = ($m eq 'HEAD'); $m = 'GET' if $HEAD;
  my %h;
  while (my $l = <$c>) { $l =~ s/\r?\n$//; last if $l eq ''; $h{lc $1} = $2 if $l =~ /^([^:]+):\s*(.*)$/; }
  my $body = ''; read($c, $body, $h{'content-length'}) if $h{'content-length'};
  if ($m eq 'GET' && $p eq '/old') { resp($c, 301, 'Moved Permanently', "Location: /v2/$tok\r\n", ''); }
  elsif ($m eq 'GET' && $p eq "/v2/$tok") { resp($c, 302, 'Found', "Location: /v2/$tok/home\r\n", ''); }
  elsif ($m eq 'GET' && $p eq "/v2/$tok/home") { resp($c, 200, 'OK', "Content-Type: text/plain\r\n", $home); }
  elsif ($m eq 'POST' && $p eq '/api/jobs') {
    my $id = 'j-' . int(10000 + rand(89999));
    open L, '>>', '/var/tmp/.req.log'; print L "$m $p ct=" . ($h{'content-type'} // '') . " key=" . ($h{'x-api-key'} // '') . " body=$body id=$id\n"; close L;
    open L, '>>', '/var/tmp/.ids'; print L "$id\n"; close L;
    resp($c, 201, 'Created', "Content-Type: application/json\r\n", "{\"job_id\":\"$id\"}\n");
  }
  else { resp($c, 404, 'Not Found', '', "not found\n"); }
  alarm 0;
  };
  alarm 0; close $c;
}
EOF
setsid perl /var/tmp/.labhttp.pl </dev/null >/dev/null 2>&1 &
for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null http://127.0.0.1:8081/none && break; sleep 0.3; done"""

# 4: 따옴표 없는 [ $1 = ... ]
SVC = CLEAN + r"""
cat > /srv/lab/svc.sh <<'EOF'
#!/bin/bash
# 사용법: svc.sh start|stop
cmd=$1
if [ $cmd = start ]; then
  echo "starting"
elif [ $cmd = stop ]; then
  echo "stopping"
else
  echo "usage: svc.sh start|stop"
  exit 2
fi
EOF
touch /srv/lab/a.txt /srv/lab/b.txt"""

# 5: lock 파일을 남기는 작업 스크립트
JOB = CLEAN + r"""
cat > /srv/lab/job.sh <<'EOF'
#!/bin/bash
if [ -e /srv/lab/job.lock ]; then echo "이미 실행 중 (job.lock 있음)" >&2; exit 1; fi
echo $$ > /srv/lab/job.lock
while [ ! -e /srv/lab/job.stop ]; do sleep 1; done
rm -f /srv/lab/job.lock
EOF"""

# 6: ssh_config 의 Host * 가 맨 위에 있다
SSHCONF = CLEAN + r"""
mkdir -p /root/.ssh && chmod 700 /root/.ssh
cat > /root/.ssh/config <<'EOF'
Host *
    User deploy
    Port 22
    ServerAliveInterval 30

Host db-prod
    HostName 198.51.100.10
    User dba
    Port 2200
EOF
chmod 600 /root/.ssh/config"""

b = SetBuilder(651, '로그 구간·curl·쉘 스크립트 손연습: 두 시각 사이 로그, 리다이렉트와 POST, 따옴표 버그, trap 정리, ssh 설정 우선순위',
               '앞 단원에서 한 줄씩 읽어 본 명령을 이번에는 장애·운영 상황 속에서 직접 써 봅니다. 장애 시각 사이의 로그만 잘라 내고, curl 로 리다이렉트를 따라가거나 JSON 을 POST 로 보내 보고, 빈 인자에서 깨지는 쉘 조건문을 고치고, 종료 신호를 받으면 lock 파일을 치우는 스크립트를 쓰고, ssh 설정에서 개별 호스트 값이 무시되는 이유를 ssh -G 로 읽어 고칩니다.',
               'linux', '리눅스', 52, 36, '🧰',
               [{"title": "curl 매뉴얼: -L, -w, -d, -H", "url": "https://curl.se/docs/manpage.html"},
                {"title": "Bash: Conditional Constructs ([ ] 와 따옴표)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Conditional-Expressions.html"},
                {"title": "Bash: trap (Bourne Shell Builtins)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "ssh_config(5)", "url": "https://man7.org/linux/man-pages/man5/ssh_config.5.html"}], 3)

# 1
b.nt('장애 시각 사이의 로그만 잘라 내기',
     '`/srv/lab/app.log` 는 한 줄이 `날짜 시:분:초 레벨 내용` 모양인 로그입니다. 장애가 **10시 15분 00초부터 10시 20분 직전(10:19:59)까지** 였다고 합니다. 이 구간의 로그 줄을 **원래 순서 그대로** `/tmp/window.log` 에 저장하세요. (레벨은 가리지 않고 모든 줄)',
     '시각은 `10:15:00` 처럼 자리 수가 고정이라 글자 순서대로 비교해도 시간 순서와 같습니다. 두 번째 칸이 시각입니다.',
     "awk '$2>=\"10:15:00\" && $2<\"10:20:00\"' /srv/lab/app.log > /tmp/window.log\nhead -n 2 /tmp/window.log; tail -n 2 /tmp/window.log; wc -l /tmp/window.log\n\n# 끝은 \"<\" 로 10:20:00 을 빼야 한다(\"<=\" 로 쓰면 20분 정각 줄이 섞인다). 시각 칸의 자리 수가 고정이어서 문자열 비교가 시간 비교가 된다. sed -n '/10:15:00/,/10:19:59/p' 는 그 시각의 줄이 정확히 있을 때만 된다",
     LOG, [chk('구간 로그를 저장했다', '[ -s /tmp/window.log ]'),
           chk('구간 안의 줄만, 빠짐없이 순서대로 들어 있다', 'cmp -s /tmp/window.log /var/tmp/.exp_win')])
# 2
b.nt('리다이렉트를 따라가 최종 주소 알아내기',
     '옛 주소 `http://127.0.0.1:8081/old` 는 다른 주소로 옮겨졌고, 옮겨간 곳도 한 번 더 옮겨졌습니다. 그냥 `curl` 을 하면 빈 화면(리다이렉트 응답)만 보입니다.\n\n리다이렉트를 끝까지 따라가서 (1) **최종 주소**를 `/tmp/final.txt` 에, (2) 최종 페이지의 **본문만** `/tmp/page.txt` 에 저장하세요.',
     '`curl` 에는 응답이 "다른 곳으로 가라"일 때 그곳으로 다시 요청하는 옵션이 있습니다. 최종 주소는 `-w` 의 변수 중에서 찾을 수 있습니다(`man curl` 의 write-out).',
     "curl -s -L -o /tmp/page.txt -w '%{url_effective}\\n' http://127.0.0.1:8081/old > /tmp/final.txt\ncat /tmp/final.txt /tmp/page.txt\n\n# -L 로 301/302 의 Location 을 따라간다. -w '%{url_effective}' 는 마지막으로 요청한 주소. 본문은 -o 로 파일에, -w 출력은 화면(여기서는 final.txt)으로 나뉜다. -I 는 헤더만 받아 오고 따라가지도 않아(-L 없이) Location 만 보일 뿐 최종 페이지 본문은 얻지 못한다",
     WEB, [chk('최종 주소를 저장했다', '[ "$(tr -d "\\r\\n " < /tmp/final.txt 2>/dev/null)" = "$(cat /var/tmp/.final)" ]'),
           chk('최종 페이지의 본문만 저장했다', '[ "$(cat /tmp/page.txt 2>/dev/null)" = "$(cat /var/tmp/.body)" ]')])
# 3
b.nt('API 에 JSON 으로 작업 등록하기 (POST)',
     '`http://127.0.0.1:8081/api/jobs` 에 작업을 등록하려고 합니다. 요청 조건은 아래와 같습니다.\n- 방식 `POST`\n- 헤더 `X-Api-Key: k-7f3a`\n- 내용 형식이 JSON 임을 알리는 `Content-Type` 헤더\n- 본문 `{"name":"nightly"}`\n\n서버가 돌려준 응답(작업 번호가 들어 있습니다)을 `/tmp/job.txt` 에 저장하세요.',
     '`curl` 은 본문을 주는 옵션(`-d`)을 쓰면 POST 로 바꿉니다. 헤더는 `-H` 로 하나씩 줍니다. 본문에 큰따옴표가 있으니 작은따옴표로 감싸세요.',
     "curl -s -X POST -H 'X-Api-Key: k-7f3a' -H 'Content-Type: application/json' -d '{\"name\":\"nightly\"}' http://127.0.0.1:8081/api/jobs > /tmp/job.txt\ncat /tmp/job.txt\n\n# -d 만 쓰면 Content-Type 이 application/x-www-form-urlencoded 로 가서 JSON 을 기대하는 API 가 거부한다. -X POST 는 -d 와 함께면 생략해도 된다",
     WEB, [chk('서버가 조건에 맞는 요청을 받았다', 'grep -q "^POST /api/jobs ct=application/json.* key=k-7f3a body=.*\\"name\\" *: *\\"nightly\\".* id=j-[0-9]*$" /var/tmp/.req.log'),
           chk('받은 작업 번호를 응답으로 저장했다', 'id=$(grep -o "j-[0-9]*" /tmp/job.txt 2>/dev/null | head -n 1); [ -n "$id" ] && grep -q "^POST /api/jobs ct=application/json.* key=k-7f3a body=.*\\"nightly\\".* id=$id$" /var/tmp/.req.log')])
# 4
b.nt('빈 인자에서 깨지는 조건문 고치기',
     '`/srv/lab/svc.sh` 는 `start` 나 `stop` 을 받으면 동작하고 그 외에는 사용법을 출력하는 스크립트입니다. 그런데 인자 없이 실행하거나 `"a b"` 처럼 공백이 든 인자, `*` 를 주면 `[: ... ` 같은 **오류 메시지**가 함께 나옵니다.\n\n어떤 입력에서도 오류 메시지 없이 동작하게 고치세요. 기대 결과는 `start` → `starting`, `stop` → `stopping`, 그 외(인자 없음 포함) → `usage: svc.sh start|stop` 를 출력하고 종료 코드 2 입니다. (오류 메시지를 `2>/dev/null` 로 숨기는 것은 고친 것이 아닙니다)',
     '`bash /srv/lab/svc.sh` 로 실행해 보며 오류가 나는 줄을 확인하세요. 변수가 비어 있거나 공백·`*` 를 담으면 쉘이 `[ ]` 안에서 단어를 어떻게 쪼개는지가 문제입니다.',
     "sed -i 's/\\[ \\$cmd = /[ \"$cmd\" = /' /srv/lab/svc.sh\nbash /srv/lab/svc.sh; bash /srv/lab/svc.sh 'a b'; bash /srv/lab/svc.sh start\n\n# 따옴표가 없으면 빈 값은 [ = start ] 로, 공백 값은 [ a b = start ] 로 단어가 사라지거나 늘어나 [ 가 문법 오류를 낸다. 변수는 \"$cmd\" 처럼 항상 따옴표로 감싼다. [[ ]] 를 쓰거나 case \"$1\" 로 바꿔도 된다",
     SVC, [chk('인자 없이 실행해도 오류 없이 사용법만 나온다', 'cd /srv/lab; bash svc.sh > /tmp/.chk_o 2> /tmp/.chk_e; r=$?; [ "$r" = 2 ] && [ "$(cat /tmp/.chk_o)" = "usage: svc.sh start|stop" ] && [ ! -s /tmp/.chk_e ]'),
           chk('공백이 든 인자·* 도 오류 없이 사용법만 나온다', 'cd /srv/lab; for a in "a b" "*" ""; do bash svc.sh "$a" > /tmp/.chk_o 2> /tmp/.chk_e; r=$?; [ "$r" = 2 ] && [ "$(cat /tmp/.chk_o)" = "usage: svc.sh start|stop" ] && [ ! -s /tmp/.chk_e ] || exit 1; done'),
           chk('start·stop 은 그대로 동작한다', 'cd /srv/lab; [ "$(bash svc.sh start 2>&1)" = starting ] && [ "$(bash svc.sh stop 2>&1)" = stopping ]'),
           chk('오류를 숨겨서 해결하지 않았다', '! grep -v "^[[:space:]]*#" /srv/lab/svc.sh | grep -qE "2>|&>"')])
# 5
b.nt('종료 신호를 받으면 lock 파일 치우기',
     '`/srv/lab/job.sh` 는 시작할 때 `/srv/lab/job.lock` 을 만들고, `/srv/lab/job.stop` 파일이 생기면 lock 을 지우고 끝납니다. 그런데 `kill PID`(TERM)로 끄면 lock 이 남아서 다음 실행이 "이미 실행 중"이라며 거부됩니다.\n\n`job.sh` 를 고쳐서, **TERM 신호를 받으면 lock 을 지우고 스스로 끝나게** 하세요. (`job.stop` 으로 끝나는 기존 동작도 유지)',
     '쉘은 `trap` 으로 신호가 왔을 때 실행할 명령을 정해 둘 수 있습니다. 신호를 받은 뒤 프로세스가 어떻게 되는지까지 확인하세요.',
     "cat > /srv/lab/job.sh <<'EOF'\n#!/bin/bash\nif [ -e /srv/lab/job.lock ]; then echo \"이미 실행 중 (job.lock 있음)\" >&2; exit 1; fi\necho $$ > /srv/lab/job.lock\ntrap 'rm -f /srv/lab/job.lock; exit 0' TERM\nwhile [ ! -e /srv/lab/job.stop ]; do sleep 1; done\nrm -f /srv/lab/job.lock\nEOF\n\n# trap '명령' TERM : TERM 이 오면 그 명령을 실행한다. rm 만 하고 exit 를 빼면 lock 은 지워져도 프로세스가 계속 돈다. trap '...' EXIT 로 정상 종료와 신호 종료를 한 번에 처리하는 방법도 있다. KILL(-9)은 trap 으로 못 잡는다",
     JOB, [chk('실행 중에는 lock 이 있다', 'rm -f /srv/lab/job.lock /srv/lab/job.stop; setsid bash /srv/lab/job.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/job.pid; sleep 1.5; r=0; [ -e /srv/lab/job.lock ] || r=1; kill -9 $(cat /srv/lab/job.pid) 2>/dev/null; rm -f /srv/lab/job.lock; exit $r'),
           chk('TERM 을 받으면 lock 을 지우고 프로세스도 끝난다', 'rm -f /srv/lab/job.lock /srv/lab/job.stop; setsid bash /srv/lab/job.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/job.pid; sleep 1.5; kill -TERM $(cat /srv/lab/job.pid); for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 $(cat /srv/lab/job.pid) 2>/dev/null || break; sleep 0.5; done; r=0; [ -e /srv/lab/job.lock ] && r=1; kill -0 $(cat /srv/lab/job.pid) 2>/dev/null && r=1; kill -9 $(cat /srv/lab/job.pid) 2>/dev/null; rm -f /srv/lab/job.lock; exit $r'),
           chk('job.stop 으로 정상 종료해도 lock 이 없다', 'rm -f /srv/lab/job.lock /srv/lab/job.stop; setsid bash /srv/lab/job.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/job.pid; sleep 1.5; touch /srv/lab/job.stop; for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 $(cat /srv/lab/job.pid) 2>/dev/null || break; sleep 0.5; done; r=0; [ -e /srv/lab/job.lock ] && r=1; kill -0 $(cat /srv/lab/job.pid) 2>/dev/null && r=1; kill -9 $(cat /srv/lab/job.pid) 2>/dev/null; rm -f /srv/lab/job.lock /srv/lab/job.stop; exit $r')])
# 6
b.nt('ssh 설정에서 개별 호스트 값이 무시될 때',
     '`~/.ssh/config` 에 `db-prod` 는 사용자 `dba`, 포트 `2200` 으로 접속하도록 적어 두었는데, `ssh -G db-prod` 로 실제 적용될 값을 보면 `user deploy`, `port 22` 입니다. (`-G` 는 접속하지 않고 적용될 설정만 출력합니다)\n\n`db-prod` 는 `dba`/`2200`/`198.51.100.10` 으로, 나머지 모든 호스트는 그대로 `deploy`/`22` 와 `ServerAliveInterval 30` 으로 접속되게 설정 파일을 고치세요. (모든 호스트 공통 항목을 지우지 마세요)',
     '같은 항목이 여러 블록에 있을 때 `ssh` 가 어느 값을 쓰는지, 그리고 블록의 순서를 떠올려 보세요.',
     "cat > /root/.ssh/config <<'EOF'\nHost db-prod\n    HostName 198.51.100.10\n    User dba\n    Port 2200\n\nHost *\n    User deploy\n    Port 22\n    ServerAliveInterval 30\nEOF\nssh -G db-prod | grep -E '^(user|port|hostname|serveraliveinterval) '\nssh -G web1 | grep -E '^(user|port) '\n\n# 같은 항목은 먼저 읽은 값이 이긴다. 그래서 구체적인 Host 를 위에, Host * 같은 공통 기본값을 맨 아래에 둔다. db-prod 도 ServerAliveInterval 은 Host * 에서 받는다",
     SSHCONF, [chk('db-prod 는 dba·2200·지정한 주소로 접속된다', 'ssh -G db-prod > /tmp/.chk_g 2>&1; grep -qx "user dba" /tmp/.chk_g && grep -qx "port 2200" /tmp/.chk_g && grep -qx "hostname 198.51.100.10" /tmp/.chk_g'),
           chk('다른 호스트는 deploy·22 그대로다', 'ssh -G web1 > /tmp/.chk_g 2>&1; grep -qx "user deploy" /tmp/.chk_g && grep -qx "port 22" /tmp/.chk_g'),
           chk('공통 항목(ServerAliveInterval)이 모든 호스트에 적용된다', 'for h in web1 db-prod zzz1 zzz2; do ssh -G $h > /tmp/.chk_g 2>&1; grep -qx "serveraliveinterval 30" /tmp/.chk_g || exit 1; done'),
           chk('임의의 다른 호스트 이름도 deploy·22 로 접속된다', 'for h in zzz1 zzz2 app-9; do ssh -G $h > /tmp/.chk_g 2>&1; grep -qx "user deploy" /tmp/.chk_g && grep -qx "port 22" /tmp/.chk_g || exit 1; done')])
# 7
b.choice('&& 와 || 를 함께 쓰면', '다음 한 줄에서 `a.conf` 는 있지만 `/ro` 가 읽기 전용이라 `cp` 가 실패했습니다.\n\n`test -f a.conf && cp a.conf /ro/ || echo "a.conf 없음"`\n\n무엇이 출력될까요?',
         '`&&` 와 `||` 는 왼쪽부터 직전 종료 코드를 보고 이어갑니다.',
         ["\"a.conf 없음\" 이 출력된다", "파일이 있으므로 test 가 성공해 아무것도 출력되지 않는다", "cp 오류 메시지만 나오고 echo 는 실행되지 않는다", "cp 가 실패하는 순간 쉘이 바로 종료된다"], 0,
         '`&&` 와 `||` 는 왼쪽에서 오른쪽으로 직전 종료 코드를 보고 이어갑니다. test 는 성공, cp 는 실패이므로 `||` 뒤가 실행되어 파일이 있는데도 "없음" 이 출력됩니다. 이런 if-else 용도는 `if test -f a.conf; then cp ...; else echo ...; fi` 로 쓰는 것이 안전합니다.')
# 8
b.fill('빈 값 검사', '4번 실습의 스크립트에서 첫 인자가 **비어 있으면** 사용법을 출력하도록 한 줄을 쓰려고 합니다. 빈칸을 채우세요.', '글자 수가 0 인지 보는 `[ ]` 의 문자열 검사 옵션입니다.',
       '[ -{0} "$1" ] && echo "usage: svc.sh start|stop"', ['z', 'n', 'f', 'd', 'e'], [0],
       '-z 는 문자열 길이가 0(빈 값)이면 참, -n 은 반대로 비어 있지 않으면 참입니다. -f·-d·-e 는 파일·폴더·존재 여부를 검사합니다. 변수에는 항상 따옴표를 씌워야 빈 값에서도 `[ ]` 가 깨지지 않습니다.')
# 9
b.order('장애 구간 로그에서 오류 개수 세기', '장애 시각 사이의 로그에서 **오류 줄 수**를 세려고 합니다. 먼저 로그 모양을 확인하고, 그다음 시각 구간으로 줄인 뒤, 줄인 파일에서 오류 줄을 고르고, 마지막에 개수를 셉니다. 이 순서대로 놓으세요.', '넓은 데서 좁은 데로, 센 값은 마지막에 나옵니다.',
        ['awk 로 시작·끝 시각 사이의 줄만 골라 파일에 저장', 'wc -l 로 고른 줄 수 세기', 'head 로 로그 한 줄을 보고 시각이 몇 번째 칸인지 확인', 'grep ERROR 로 구간 파일에서 오류 줄만 고르기'], [2, 0, 3, 1],
        '시각 칸의 위치를 알아야 awk 조건을 쓸 수 있고, 구간을 먼저 줄여야 오류 개수가 "그 구간의" 값이 됩니다. 전체 로그에서 먼저 grep 하거나 먼저 세면 구간 밖의 줄까지 섞입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# TERM 신호가 오면 lock 파일을 지우고 끝내라고 trap 으로 걸어 둔다
```edit /srv/lab/job.sh
 echo $$ > /srv/lab/job.lock
+trap 'rm -f /srv/lab/job.lock; exit 0' TERM
 while [ ! -e /srv/lab/job.stop ]; do sleep 1; done
```

# trap 안에서 exit 를 빼면 lock 은 지워져도 프로세스가 계속 돈다. 정상으로 끝날 때와 한 번에 처리하려면 trap ... EXIT 를 쓴다''',
})

if __name__ == '__main__':
    preview(b)
