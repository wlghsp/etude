import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 661: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습. 퀴즈로만 본 권한 문자열 읽기·chmod·chown·프로세스·텍스트 도구를 "운영 첫 달 자주 하는 일"로 직접 해 본다.
# 비교한 기존 세트 (리눅스 terminal 전체 + 같은 단원 퀴즈 127·129·131·133·135·259~263 + 형제 파일 set648~657):
#  - 644(서버 정보·getent·dpkg·findmnt·.bashrc·PATH·ss -ltn)·650(확장자 분류·tar 한 파일 복구·CRLF+chmod·오래된 로그 묶기·ln -sfn·passwd 사람 계정·최근 변경 설정) 와 겹치지 않게 잡았다.
#  - 1 쓰기 허용된 파일 찾기: 652(setuid 점검)·517(Permission denied 4종)·543(ACL) 은 "고치기/허용 목록 정리"이고 이 문제는 ls -l 권한 문자열을 읽어 "아무나 쓸 수 있는 파일"의 이름을 답하는 읽기 연습(폴더는 제외하는 함정).
#  - 2 chown -R 후 한 파일만 root 유지: 65·232(chown 기본 한 번)·532(컨테이너 root 파일) 와 달리 재귀 + 예외 한 건 + 숨김 파일·하위 폴더.
#  - 3 폴더 755·파일 644·.sh 755: 129(권한 숫자 퀴즈)·652(umask 스크립트)·650(chmod +x 한 파일) 와 달리 이미 엉망인 트리를 종류별로 한 번에 정리(chmod -R 로는 안 됨).
#  - 4 되살아나는 작업은 부모부터 끄기: 229(ps -o)·642(좀비 부모)·641(HUP·TERM 무시)·649(PID 파일 죽은 서비스) 와 달리 "자식만 죽이면 부모가 다시 띄움" + 같은 일을 하는 다른 서비스는 살려 두기.
#  - 5 curl -O 로 받고 sha256 검증: 569(curl -L)·235(curl 상태코드)·651(curl 리다이렉트·POST)·338(sha256sum 만) 와 달리 로컬 서버에서 파일을 받아(-O) 체크섬 파일로 확인까지.
#  - 7 두 목록 합쳐 대소문자 무시 중복 제거: 480(sort|uniq -c)·648(comm 비교) 와 달리 tr 로 소문자화 + sort -u 합집합.
#  - 8 공백 든 이름 일괄 확장자 변경: 650(확장자별 폴더 분류)·648(${ } 로 경로 쪼개기)·642(공백 이름 find|xargs 이동) 와 달리 mv 반복으로 이름만 바꾸기.
# 샌드박스(etude-linux, Ubuntu 22.04): wget·pstree·lsof·fuser 없음 → curl 사용. 학습자는 root. 체크의 프로세스 확인은 PID 파일과 /proc 상태로 한다(좀비는 죽은 것으로 본다).

CLEAN = ("for f in /srv/lab/*.pid; do [ -f \"$f\" ] && kill $(cat \"$f\") 2>/dev/null; done; pkill -x perl 2>/dev/null; pkill -x sleep 2>/dev/null; "
         "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /srv/www /tmp/*.txt /tmp/*.out; mkdir -p /srv/lab")

OPEN = CLEAN + r"""
mkdir /srv/lab/share && cd /srv/lab/share
for pair in "notes.txt 664" "shared.txt 666" "deploy.sh 775" "tmpfile.log 646" "config.ini 660" "upload.dat 622" "readme.md 644" "backup.sql 600" "run.sh 757" "report.csv 674"; do
  set -- $pair; echo x > "$1"; chmod "$2" "$1"
done
mkdir pub; chmod 777 pub"""

WWW = CLEAN + r"""
id webapp >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin webapp
mkdir -p /srv/www/site/css /srv/www/site/uploads && cd /srv/www/site
echo '<h1>hi</h1>' > index.html; echo 'body{}' > css/site.css; echo png > uploads/a.png; echo 'RewriteEngine On' > .htaccess
echo 'DB_PASSWORD=example-pass' > app.env; chmod 600 app.env
chown -R root:root /srv/www"""

TREE = CLEAN + r"""
mkdir -p /srv/lab/site/css /srv/lab/site/js "/srv/lab/site/my docs" /srv/lab/site/bin && cd /srv/lab/site
echo a > index.html; echo b > css/main.css; echo c > js/app.js; echo d > "my docs/guide.txt"; echo e > README; echo f > .htaccess
printf '#!/bin/sh\necho deploy\n' > deploy.sh; printf '#!/bin/sh\necho restart\n' > bin/restart.sh
chmod 600 index.html README deploy.sh "my docs/guide.txt"; chmod 777 css/main.css; chmod 640 js/app.js; chmod 644 bin/restart.sh; chmod 666 .htaccess
chmod 777 css; chmod 750 js; chmod 700 "my docs"; chmod 775 bin; chmod 700 /srv/lab/site"""

LOOP = CLEAN + r"""
printf '#!/bin/bash\nwhile true; do sleep 7777; done\n' > /srv/lab/sync-loop.sh
printf '#!/bin/bash\nwhile true; do sleep 8888; done\n' > /srv/lab/metrics-loop.sh
setsid bash /srv/lab/sync-loop.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/sync.pid
setsid bash /srv/lab/metrics-loop.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/metrics.pid
sleep 1"""

DL = CLEAN + r"""
mkdir -p /srv/lab/pub /srv/lab/stage /srv/lab/dl
echo 'tool 1.4' > /srv/lab/stage/VERSION; printf '#!/bin/sh\necho tool\n' > /srv/lab/stage/tool.sh
tar czf /srv/lab/pub/tool-1.4.tar.gz -C /srv/lab/stage .
cd /srv/lab/pub && sha256sum tool-1.4.tar.gz > tool-1.4.tar.gz.sha256
cat > /srv/lab/server.pl <<'EOF'
use IO::Socket::INET;
$SIG{PIPE} = 'IGNORE';
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 8099, Listen => 5, ReuseAddr => 1) or die;
while (my $c = $s->accept) {
  my $req = <$c>;
  while (my $l = <$c>) { last if $l =~ /^\r?\n$/ }
  if ($req && $req =~ m{^GET /([\w.-]+) }) {
    my $f = "/srv/lab/pub/$1";
    open my $lg, '>>', '/srv/lab/server.log'; print $lg "GET /$1\n"; close $lg;
    if (-f $f) {
      open my $fh, '<:raw', $f; local $/; my $d = <$fh>; close $fh;
      print $c "HTTP/1.1 200 OK\r\nContent-Length: " . length($d) . "\r\nConnection: close\r\n\r\n" . $d;
    } else {
      print $c "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
    }
  }
  close $c;
}
EOF
setsid perl /srv/lab/server.pl </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/server.pid
sleep 1"""

LISTS = CLEAN + r"""
mkdir /srv/lab/lists && cd /srv/lab/lists
printf 'alice@example.com\nBob@Example.com\ncarol@example.com\nbob@example.com\n' > team_a.txt
printf 'Alice@Example.com\ndave@example.com\nERIN@example.com\ncarol@example.com\ndave@example.com\n' > team_b.txt"""

PHOTOS = CLEAN + r"""
mkdir /srv/lab/photos && cd /srv/lab/photos
echo 'trip 01' > 'trip 01.jpeg'; echo 'trip 02' > 'trip 02.jpeg'; echo beach > beach.jpeg
echo notes > notes.txt; echo logo > logo.jpg
touch -d '2020-01-01 00:00:00' *.jpeg"""

ALIVE = r'''s=$(awk '/^State:/{print $2}' /proc/$p/status 2>/dev/null)'''

b = SetBuilder(661, '운영 첫 달 자주 하는 일: 권한 문자열 읽기, 소유자 일괄 바꾸기, 폴더·파일 권한 나눠 맞추기, 되살아나는 프로세스 끄기, 내려받고 검증하기, 두 목록 합치기, 이름 일괄 바꾸기',
               '서버를 맡은 첫 달에 반복해서 만나는 일을 터미널에서 직접 해 봅니다. ls -l 의 권한 문자열을 읽어 아무나 쓸 수 있는 파일을 찾고, 웹 폴더를 서비스 계정 소유로 바꾸되 비밀 파일 하나는 root 소유로 남기고, 엉망이 된 폴더 트리를 폴더 755·파일 644·스크립트 755 로 맞춥니다. 자식만 죽이면 다시 살아나는 프로세스는 부모부터 끄고, 서버에서 파일을 내려받아 체크섬으로 확인하고, 두 목록을 합쳐 중복을 없애고, 공백이 든 파일 이름의 확장자를 한꺼번에 바꿉니다.',
               'linux', '리눅스', 51, 26, '🗂️',
               [{"title": "chmod(1)", "url": "https://man7.org/linux/man-pages/man1/chmod.1.html"},
                {"title": "chown(1)", "url": "https://man7.org/linux/man-pages/man1/chown.1.html"},
                {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "curl 매뉴얼", "url": "https://curl.se/docs/manpage.html"},
                {"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"}], 2)

# 1
b.nt('권한 문자열을 읽어 아무나 쓸 수 있는 파일 찾기',
     '`/srv/lab/share` 안의 **파일**(폴더 제외) 중에서, 소유자도 그룹도 아닌 **"그 밖의 모든 사람"이 내용을 쓸 수 있는** 파일의 이름을 한 줄에 하나씩 `/tmp/open.txt` 에 저장하세요. 권한을 고치는 문제가 아니라 **읽어서 답하는** 문제이므로 권한은 바꾸지 마세요. `ls -l` 의 권한 문자열을 읽어 직접 골라 보세요.',
     '`ls -l` 맨 앞 열 글자는 종류 1칸과 소유자·그룹·그 밖 세 묶음입니다. 마지막 묶음의 가운데 글자를 보세요. 폴더가 섞여 있다는 점에 주의하세요.',
     "ls -l /srv/lab/share\nfind /srv/lab/share -maxdepth 1 -type f -perm -o+w -printf '%f\\n' > /tmp/open.txt\ncat /tmp/open.txt\n\n# 권한 문자열 마지막 세 글자가 \"그 밖\" 몫이다. 가운데 w 가 있으면 누구나 쓸 수 있다(숫자로는 마지막 자리가 2, 3, 6, 7). 폴더 pub 도 777 이지만 파일이 아니라 제외한다",
     OPEN, [chk('쓸 수 있는 파일의 이름이 정확하다', r'''[ -s /tmp/open.txt ] && [ "$(sed 's#.*/##' /tmp/open.txt | grep -v '^$' | sort -u | tr '\n' ' ')" = 'run.sh shared.txt tmpfile.log upload.dat ' ] && [ "$(grep -vc '^$' /tmp/open.txt)" -eq 4 ]'''),
            chk('파일 권한은 그대로다', r'''[ "$(cd /srv/lab/share && stat -c '%a' notes.txt shared.txt deploy.sh tmpfile.log config.ini upload.dat readme.md backup.sql run.sh report.csv pub | tr '\n' ' ')" = '664 666 775 646 660 622 644 600 757 674 777 ' ]''')])
# 2
b.nt('웹 폴더를 서비스 계정 소유로, 비밀 파일만 root 에 남기기',
     '`/srv/www/site` 아래 **모든 파일과 폴더**(숨김 파일, 하위 폴더 포함, 폴더 `site` 자신도)가 지금은 root 소유입니다. 웹 서비스가 `webapp` 계정으로 돌아야 하니 전부 **소유자를 `webapp`** 으로 바꾸세요. 단 DB 비밀번호가 든 **`app.env` 만은 root 소유와 권한 600 을 그대로** 두어야 합니다. 파일을 지우고 다시 만들지는 마세요.',
     '폴더 안쪽까지 한 번에 바꾸는 옵션이 있습니다. 다 바꾼 뒤 예외로 둘 파일을 되돌리거나, 처음부터 그 파일만 빼고 바꾸는 방법 모두 가능합니다.',
     "chown -R webapp /srv/www/site\nchown root /srv/www/site/app.env\nls -lA /srv/www/site\n\n# -R 은 하위까지 전부(숨김 파일 포함). 예외 한 건은 뒤에서 되돌리면 된다. 되돌릴 때 chmod 는 필요 없다(chown 은 권한 비트를 건드리지 않는다)",
     WWW, [chk('app.env 말고는 모두 webapp 소유다', r'''[ -z "$(find /srv/www/site ! -user webapp ! -path /srv/www/site/app.env)" ]'''),
           chk('app.env 는 root 소유, 권한 600, 내용 그대로다', r'''[ "$(stat -c '%U %a' /srv/www/site/app.env)" = 'root 600' ] && grep -qx 'DB_PASSWORD=example-pass' /srv/www/site/app.env'''),
           chk('파일과 폴더가 그대로 있다', r'''[ "$(find /srv/www/site | wc -l)" -eq 8 ] && [ -f /srv/www/site/.htaccess ] && [ -f /srv/www/site/uploads/a.png ]''')])
# 3
b.nt('폴더는 755, 파일은 644, 스크립트만 755',
     '`/srv/lab/site` 아래가 권한이 뒤죽박죽입니다(777, 600, 640, 700 등). 아래 기준으로 **하위까지 모두** 맞추세요.\n\n- 모든 **폴더**: `755`\n- 일반 **파일**: `644` (숨김 파일 포함)\n- 이름이 `.sh` 로 끝나는 스크립트: `755`\n\n폴더 이름에 공백이 든 것도 있습니다.',
     '`chmod -R` 로 한 번에 숫자를 주면 폴더와 파일에 같은 값이 들어가 버립니다. 종류별로 골라서 바꾸는 방법을 생각해 보세요.',
     "find /srv/lab/site -type d -exec chmod 755 {} +\nfind /srv/lab/site -type f -exec chmod 644 {} +\nfind /srv/lab/site -type f -name '*.sh' -exec chmod 755 {} +\nfind /srv/lab/site -printf '%m %p\\n'\n\n# chmod -R 755 는 파일에도 x 가 붙고, chmod -R 644 는 폴더의 x 가 사라져 안에 들어갈 수 없다. find -type 으로 나눠 바꾼다. 순서상 .sh 는 파일 644 를 먼저 준 뒤 755 로 덮는다. -exec ... {} + 는 공백 이름도 안전하다",
     TREE, [chk('모든 폴더가 755 다', r'''[ -z "$(find /srv/lab/site -type d ! -perm 755)" ]'''),
            chk('일반 파일은 644, 스크립트는 755 다', r'''[ -z "$(find /srv/lab/site -type f ! -name '*.sh' ! -perm 644)" ] && [ -z "$(find /srv/lab/site -type f -name '*.sh' ! -perm 755)" ]'''),
            chk('파일과 폴더가 그대로 있다', r'''[ "$(find /srv/lab/site -type f | wc -l)" -eq 8 ] && [ "$(find /srv/lab/site -type d | wc -l)" -eq 5 ] && [ -f "/srv/lab/site/my docs/guide.txt" ]''')])
# 4
b.nt('죽여도 되살아나는 작업 완전히 끄기',
     '`/srv/lab/sync-loop.sh` 는 동기화 작업(여기서는 `sleep 7777` 로 흉내)을 하나 띄워 두고, 그 작업이 끝나면 곧바로 **다시 띄우는** 스크립트입니다. PID 는 `/srv/lab/sync.pid` 에 있습니다. 작업만 죽여서는 계속 되살아나니, 이 동기화를 **완전히 멈추세요**. (스크립트와 작업이 모두 없어져야 합니다)\n\n같은 방식으로 도는 `/srv/lab/metrics-loop.sh`(`sleep 8888`)는 다른 서비스이니 **그대로 살려 두세요**.',
     '`ps` 에 나무 모양으로 보는 옵션을 주면 어느 프로세스가 누구를 띄웠는지 보입니다. 자식을 먼저 죽이면 부모가 어떻게 하는지 생각해 보세요.',
     "ps -ef --forest | grep -e sync-loop -e 'sleep 7777'\nkill -- -$(cat /srv/lab/sync.pid)\nps -ef | grep sleep\n\n# 부모(스크립트)가 사는 동안은 자식을 죽여도 새로 띄운다. 부모와 자식이 한 프로세스 그룹이라 kill -- -PID 로 한 번에 끈다. 부모를 먼저 kill 하고 남은 sleep 7777 을 따로 kill 해도 된다(순서가 반대면 자식이 되살아난다)",
     LOOP, [chk('동기화 스크립트가 끝났다', 'p=$(cat /srv/lab/sync.pid); ' + ALIVE + r'''; [ -z "$s" ] || [ "$s" = Z ]'''),
            chk('되살아난 작업도 남지 않았다', r'''for p in $(pgrep -x sleep); do tr '\0' ' ' < /proc/$p/cmdline | grep -q 7777 && exit 1; done; exit 0'''),
            chk('다른 서비스는 살아 있다', 'p=$(cat /srv/lab/metrics.pid); ' + ALIVE + r'''; [ -n "$s" ] && [ "$s" != Z ] && for q in $(pgrep -x sleep); do tr '\0' ' ' < /proc/$q/cmdline | grep -q 8888 && exit 0; done; exit 1''')])
# 5
b.nt('서버에서 파일을 내려받고 체크섬으로 확인하기',
     '로컬 배포 서버(`http://127.0.0.1:8099`)에 `tool-1.4.tar.gz` 와 체크섬 파일 `tool-1.4.tar.gz.sha256` 이 올라와 있습니다. 두 파일을 **원래 이름 그대로** `/srv/lab/dl` 에 내려받고, 체크섬 파일로 압축 파일이 온전한지 확인하세요. 확인 명령의 **출력 그대로**를 `/tmp/verify.txt` 에 저장하세요.\n\n(이 서버에는 `wget` 이 없습니다)',
     '`curl` 은 기본으로 내용을 화면에 쏟아 냅니다. 주소의 파일 이름 그대로 저장하는 옵션이 있고, 체크섬 파일은 `sha256sum` 에 확인 모드로 넘길 수 있습니다. 확인은 파일이 있는 폴더에서 해야 합니다.',
     "cd /srv/lab/dl\ncurl -sO http://127.0.0.1:8099/tool-1.4.tar.gz -O http://127.0.0.1:8099/tool-1.4.tar.gz.sha256\nsha256sum -c tool-1.4.tar.gz.sha256 | tee /tmp/verify.txt\n\n# curl -O 는 주소 끝 이름으로 저장한다(-o 는 이름을 직접 정한다). 체크섬 파일 안의 이름(tool-1.4.tar.gz)을 현재 폴더에서 찾으므로 같은 폴더에 두고 확인한다. 한 번 틀리면 \"FAILED\" 가 나온다",
     DL, [chk('두 파일을 서버에서 받아 왔다', r'''cmp -s /srv/lab/dl/tool-1.4.tar.gz /srv/lab/pub/tool-1.4.tar.gz && cmp -s /srv/lab/dl/tool-1.4.tar.gz.sha256 /srv/lab/pub/tool-1.4.tar.gz.sha256 && grep -qx 'GET /tool-1.4.tar.gz' /srv/lab/server.log && grep -qx 'GET /tool-1.4.tar.gz.sha256' /srv/lab/server.log'''),
          chk('확인 결과를 저장했다', r'''grep -qx 'tool-1.4.tar.gz: OK' /tmp/verify.txt''')])
# 7
b.nt('두 팀의 메일 목록을 합쳐 중복 없애기',
     '`/srv/lab/lists/team_a.txt` 와 `team_b.txt` 는 각 팀의 메일 주소 목록인데, 같은 주소가 **대소문자만 다르게** 적히거나 중복된 것이 있습니다. 두 목록을 합쳐 **모두 소문자**로 바꾸고 **중복 없이, 알파벳 순**으로 한 줄에 하나씩 `/srv/lab/all.txt` 에 저장하세요.',
     '대문자를 소문자로 바꾸는 도구와, 정렬하면서 같은 줄을 하나로 줄이는 옵션을 조합하세요. 정렬 옵션만으로는 소문자로 바꾸어 주지 않습니다.',
     "cat /srv/lab/lists/team_a.txt /srv/lab/lists/team_b.txt | tr 'A-Z' 'a-z' | sort -u > /srv/lab/all.txt\ncat /srv/lab/all.txt\n\n# tr 로 먼저 소문자로 통일해야 Bob@ 와 bob@ 가 같은 줄이 된다. sort -u 는 정렬과 중복 제거를 한 번에 한다. sort -fu 는 대소문자를 무시하고 합치지만 남는 줄의 대소문자가 그대로라 소문자 조건을 못 채운다",
     LISTS, [chk('합친 목록이 정확하다', r'''[ "$(cat /srv/lab/all.txt 2>/dev/null)" = "$(printf 'alice@example.com\nbob@example.com\ncarol@example.com\ndave@example.com\nerin@example.com')" ]''')])
# 8
b.nt('공백이 든 사진 이름의 확장자를 한꺼번에 바꾸기',
     '`/srv/lab/photos` 의 `.jpeg` 파일을 모두 `.jpg` 로 **이름만** 바꾸세요. (`trip 01.jpeg` → `trip 01.jpg` 처럼 이름의 나머지는 그대로) 파일 이름에 **공백**이 든 것이 있습니다. 복사하거나 새로 만들지 말고 이름을 바꾸세요. 다른 파일은 그대로 둡니다.',
     '`for` 반복으로 파일마다 `mv` 를 할 때, 변수를 따옴표로 감싸지 않으면 공백에서 이름이 쪼개집니다. 변수에서 끝부분을 떼어 내는 문법이 도움이 됩니다.',
     "cd /srv/lab/photos\nfor f in *.jpeg; do mv \"$f\" \"${f%.jpeg}.jpg\"; done\nls\n\n# \"${f%.jpeg}\" 는 변수 값에서 뒤의 .jpeg 를 뗀 것. 따옴표가 없으면 trip 01.jpeg 가 trip 과 01.jpeg 로 쪼개져 오류가 난다. sed 로 새 이름을 만들어 mv 해도 같다",
     PHOTOS, [chk('.jpeg 가 하나도 남지 않았다', r'''[ -z "$(find /srv/lab/photos -name '*.jpeg')" ] && [ -f '/srv/lab/photos/trip 01.jpg' ] && [ -f '/srv/lab/photos/trip 02.jpg' ] && [ -f /srv/lab/photos/beach.jpg ]'''),
             chk('같은 파일의 이름만 바뀌었다', r'''cd /srv/lab/photos && [ "$(stat -c %Y 'trip 01.jpg' 'trip 02.jpg' beach.jpg | tr '\n' ' ')" = '1577836800 1577836800 1577836800 ' ]'''),
             chk('다른 파일은 그대로다', r'''cd /srv/lab/photos && [ "$(cat notes.txt)" = notes ] && [ "$(cat logo.jpg)" = logo ] && [ "$(ls | wc -l)" -eq 5 ]''')])
# 9
b.choice('폴더 전체에 chmod -R 644 를 하면', '웹 폴더의 파일 권한을 644 로 맞추려고 `chmod -R 644 /srv/www/site` 를 실행했습니다. 폴더와 하위 폴더에도 그대로 적용된 뒤 일어나는 일은?', '폴더에서 x(실행) 권한이 맡는 역할을 떠올려 보세요.',
         ['폴더에도 x 가 없어져 그 안으로 들어가거나 안의 파일을 열 수 없게 된다', '파일의 소유자가 root 로 바뀌어 일반 사용자가 읽을 수 없게 된다', '하위 폴더는 건드리지 않고 바로 아래 파일에만 권한이 적용된다', '폴더에는 숫자 권한을 줄 수 없어 명령이 오류로 거부되고 끝난다'], 0,
         '폴더의 x 권한은 "그 안으로 들어가고 이름으로 접근할 수 있는 권한"입니다. 644 에는 x 가 없으니 폴더에 적용되면 안의 파일이 멀쩡해도 접근이 막힙니다(Permission denied). 그래서 폴더는 755, 파일은 644 처럼 find 로 종류를 나눠 바꾸거나 chmod -R u=rwX,go=rX 처럼 대문자 X 를 씁니다. chmod 는 소유자를 바꾸지 않고, -R 은 하위 폴더까지 적용하며, 폴더에도 숫자 권한을 줄 수 있습니다.')
# 10
b.fill('권한을 숫자로 출력하기', '`ls -l` 의 `-rw-r--r--` 같은 문자열 대신 **`644` 처럼 숫자(8진수) 권한과 파일 이름**을 출력하려고 합니다. 빈칸에 들어갈 서식을 고르세요.', '`stat -c` 뒤의 서식에서 `%` 와 한 글자 조합이 각각 다른 정보를 뜻합니다. 문자열이 아니라 숫자를 주는 것은?',
       "stat -c '{0} %n' app.conf", ['%a', '%A', '%U', '%s', '%F'], [0],
       "stat 의 서식에서 %a 는 숫자(8진수) 권한(644), %A 는 사람이 읽는 문자열(-rw-r--r--), %U 는 소유자 이름, %s 는 바이트 크기, %F 는 파일 종류(regular file)이고 %n 은 이름입니다. 권한을 비교하거나 스크립트에서 점검할 때는 숫자로 뽑는 %a 가 편합니다.")
# 11
b.order('내려받은 파일을 안전하게 풀어 쓰는 순서', '배포 서버에서 `tool.tar.gz` 와 체크섬 파일을 받아 쓰려고 합니다. 온전한지 확인은 내용을 들여다보기 전에, 푸는 것은 **맨 마지막**에 오도록 놓으세요.', '받은 뒤에는 풀기 전에 점검할 것들이 있습니다. 어느 점검이 더 앞서야 하는지 생각해 보세요.',
        ['tar tzf 로 안에 어떤 파일이 들었는지 목록만 먼저 확인한다', 'curl -O 로 압축 파일과 체크섬 파일을 내려받는다', 'tar xzf 로 원하는 폴더에 푼다', 'sha256sum -c 로 내려받은 파일이 온전한지 확인한다'], [1, 3, 0, 2],
        '먼저 파일을 받고, 변조나 전송 오류가 없는지 체크섬으로 확인합니다. 믿을 수 있는 파일이면 풀기 전에 tar tzf 로 목록을 봐서 절대 경로나 엉뚱한 폴더로 풀리는 구조가 아닌지 살피고, 마지막에 원하는 폴더에 풉니다. 확인 전에 풀면 문제가 있는 파일이 이미 흩어진 뒤라 되돌리기 어렵습니다.')

if __name__ == '__main__':
    preview(b)
