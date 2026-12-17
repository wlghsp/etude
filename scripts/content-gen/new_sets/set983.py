import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 983: 유닉스 도메인 소켓 실습. 네트워크 단원 69(소켓·ARP·브리지·터널), 880 뒤 (2026-12-03, 책 보강 후보 3,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 10.9~10.10 — 내용은 새로 씀).
# 샌드박스 linux(비특권, perl·nc(openbsd, -U)·ss). 소켓 활성화(.socket 유닛)는 systemd 가 필요해 다음 세트로 나눈다.
# 비교한 세트: 760(남은 소켓 파일을 ss -xl·nc -U 로 찾아 지우고 다시 띄우기, 재시작 때 Address already in use), 466(ip(7) 퀴즈), 880(UDP 소켓·이웃 표), 980(TCP 대기열).
#   760 과 겹치지 않게 남은 소켓 파일 문제는 빼고(점검 권고), 권한 쪽(파일 그룹·모드, 지나가는 폴더의 x)을 두 문제로 다룬다.
# 새 각도: ss -x 로 소켓 파일과 프로세스 찾기, nc -U 로 말 걸기, 파일 권한·그룹으로 접근 막기(도커 소켓 권한과 같은 원리),
#   파일 권한은 맞는데 폴더 권한 때문에 거부되는 경우, 붙어 있는 클라이언트 세기.
# 허점(받아들임): 2번은 학습자가 root 라 서버가 쓰는 비밀 값 파일을 직접 읽을 수 있다(문제는 말 걸기 자체를 가르치는 데 있다).

SOCK = '/run/app/app.sock'
STOP = "pkill -x appd 2>/dev/null; pkill -x nc 2>/dev/null; pkill -x sleep 2>/dev/null; sleep 0.5; rm -f /tmp/*.txt; mkdir -p /run/app; true"
# 줄마다 "pong-<토큰>" 으로 답하는 서버. 연결마다 자식이 맡는다(자식은 대기 소켓을 닫는다)
APPD = ("setsid perl -MIO::Socket::UNIX -e '$0=\"appd\"; $SIG{CHLD}=\"IGNORE\"; my $t=shift; unlink \"" + SOCK + "\"; "
        "$s=IO::Socket::UNIX->new(Type=>SOCK_STREAM(),Local=>\"" + SOCK + "\",Listen=>16) or die \"appd: $!\\n\"; "
        "while($c=$s->accept){ if(fork==0){ close $s; while(<$c>){print $c \"pong-$t\\n\"} exit } close $c }' \"$tok\" </dev/null >/dev/null 2>&1 &")
TOK = "tok=$(od -An -tx4 -N4 /dev/urandom | tr -d ' '); echo $tok > /var/tmp/.appd_tok; "
WAITSOCK = "for i in 1 2 3 4 5 6 7 8 9 10; do ss -Hxl | grep -q '" + SOCK + "' && break; sleep 0.2; done"
UP = STOP + "; " + TOK + APPD + " " + WAITSOCK

b = SetBuilder(983, '유닉스 도메인 소켓 다루기: 소켓 파일 찾기, nc -U 로 말 걸기, 파일·폴더 권한으로 막고 열기, 붙은 클라이언트 세기',
               '같은 서버 안의 프로그램끼리 주고받는 유닉스 도메인 소켓을 직접 다룹니다. ss -x 로 어떤 프로세스가 어느 소켓 파일에서 기다리는지 찾고, nc -U 로 말을 걸고, 파일 권한과 그룹으로 접근을 막고, 파일 권한은 맞는데 폴더 권한 때문에 거부되는 경우를 고치고, 붙어 있는 클라이언트를 셉니다.',
               'linux', '네트워크', 69, 0, '🔌',
               [{"title": "unix(7)", "url": "https://man7.org/linux/man-pages/man7/unix.7.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}, {"title": "nc(1) (OpenBSD)", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/nc_openbsd.1.html"}], 983)
b.use_case = 'DB·도커·php-fpm·컨테이너 런타임처럼 같은 서버 안에서 소켓 파일로 연결하는 서비스가 "permission denied" 로 안 될 때 원인을 찾는 데 써요.'

# 1
b.nt('어느 소켓 파일에서 기다리나',
     '`appd` 라는 프로그램이 포트가 아니라 **소켓 파일**로 연결을 기다립니다. `appd` 가 기다리는 소켓 파일의 **전체 경로**를 `/tmp/sock.txt` 에 적으세요.',
     '`ss -x` 는 유닉스 도메인 소켓을 보여 줍니다(`-l` 기다리는 것만, `-p` 프로세스까지). TCP 의 Local Address 자리에 파일 경로가 나옵니다.',
     "ss -xlp | grep appd\nss -Hxlp | grep appd | awk '{print $5}' > /tmp/sock.txt\n\n# 유닉스 소켓은 파일 시스템의 경로가 주소다. ls -l 로 보면 권한 맨 앞이 s(소켓)로 나온다",
     UP,
     [chk('경로를 저장했다', '[ -s /tmp/sock.txt ]'),
      chk('appd 가 기다리는 소켓과 같다', 'e=$(ss -Hxlp | grep appd | awk \'{print $5}\' | head -1); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/sock.txt)" = "$e" ]')])

# 2
b.nt('nc -U 로 말 걸기',
     '`' + SOCK + '` 의 `appd` 는 한 줄을 받으면 `pong-` 으로 시작하는 한 줄로 답합니다. `ping` 한 줄을 보내고 받은 **답 한 줄**을 `/tmp/reply.txt` 에 저장하세요.',
     'OpenBSD nc 는 `-U` 를 주면 주소 대신 소켓 파일 경로로 연결합니다. 보낸 뒤 끝나게 하려면 `-N`(입력이 끝나면 쓰기 쪽을 닫기)을 붙이세요.',
     "echo ping | nc -U -N " + SOCK + " > /tmp/reply.txt\ncat /tmp/reply.txt\n\n# TCP 의 nc 주소 포트 자리에 경로가 들어간다고 보면 된다. curl 도 --unix-socket 경로 로 HTTP 를 소켓 파일에 보낼 수 있다(도커 API 가 이렇게 열린다)",
     UP,
     [chk('답을 저장했다', '[ -s /tmp/reply.txt ]'),
      chk('appd 의 답과 같다', '[ "$(tr -d "[:space:]" < /tmp/reply.txt)" = "pong-$(cat /var/tmp/.appd_tok)" ]')])

# 3: 누구나 쓸 수 있는 소켓을 app 그룹만 쓰게 한다
USERS = ("getent group app >/dev/null || groupadd app; id web >/dev/null 2>&1 || useradd -m -s /bin/sh -G app web; "
         "id guest >/dev/null 2>&1 || useradd -m -s /bin/sh guest; ")
TRY = lambda u: f"echo ping | su -s /bin/sh {u} -c 'nc -U -N {SOCK}' 2>/dev/null | grep -q '^pong-'"
b.nt('권한으로 소켓 막기',
     '지금 `' + SOCK + '` 는 **누구나** 연결할 수 있습니다(`srwxrwxrwx`). 소켓 파일의 그룹을 `app` 으로 바꾸고 권한을 **소유자와 그룹만 읽고 쓰게**(`660`) 하세요. 그러면 `app` 그룹인 `web` 은 연결되고, `guest` 는 거부되어야 합니다. 서버는 끄지 마세요.',
     '유닉스 소켓에 연결하려면 그 파일에 **쓰기 권한**이 있어야 합니다. 보통 파일처럼 `chgrp`·`chmod` 로 바꿉니다. 확인은 `su -s /bin/sh guest -c "nc -U -N 경로"` 처럼 다른 사용자로 해 보세요.',
     "ls -l " + SOCK + "\nchgrp app " + SOCK + "\nchmod 660 " + SOCK + "\necho ping | su -s /bin/sh web -c 'nc -U -N " + SOCK + "'\necho ping | su -s /bin/sh guest -c 'nc -U -N " + SOCK + "'\n\n# 도커 소켓(/var/run/docker.sock)이 root:docker 660 인 것과 같은 원리다. 그래서 docker 그룹에 넣는 것은 그 데몬에 대한 root 권한을 주는 것과 같다",
     UP + "; " + USERS + "chmod 777 " + SOCK + "; chgrp root " + SOCK,
     [chk('소켓 파일이 app 그룹, 660 이다', '[ "$(stat -c %G:%a ' + SOCK + ')" = app:660 ]'),
      chk('app 그룹 사용자는 연결된다', TRY('web')),
      chk('그룹 밖 사용자는 거부된다', '! ' + TRY('guest')),
      chk('appd 가 소켓에서 기다린다', 'ss -Hxlp | grep -q appd')])

# 4: 소켓 파일은 app:660 으로 맞는데, 소켓이 든 폴더를 그룹이 지나갈 수 없다
DIRSET = (UP + "; " + USERS + "chgrp app " + SOCK + "; chmod 660 " + SOCK + "; chown root:root /run/app; chmod 700 /run/app")
b.nt('파일 권한은 맞는데 거부될 때: 폴더 권한',
     '이번에는 `' + SOCK + '` 가 이미 `app` 그룹, `660` 입니다. 그런데 `app` 그룹인 `web` 이 연결하면 여전히 `Permission denied` 가 납니다. `web` 이 연결되게 고치세요. 소켓 파일의 권한은 바꾸지 말고, `guest` 는 계속 거부되어야 합니다. 서버는 끄지 마세요.',
     '경로를 따라가려면 지나가는 **모든 폴더에 실행(x) 권한**이 있어야 합니다. `namei -l 경로` 나 `ls -ld` 로 경로의 각 폴더 권한을 보세요.',
     "su -s /bin/sh web -c 'nc -U -N " + SOCK + "' </dev/null\nnamei -l " + SOCK + "\nchgrp app /run/app\nchmod 750 /run/app\necho ping | su -s /bin/sh web -c 'nc -U -N " + SOCK + "'\necho ping | su -s /bin/sh guest -c 'nc -U -N " + SOCK + "'\n\n# 폴더의 x 는 '안으로 지나가기' 권한이다. 소켓 파일이 666 이어도 폴더가 700 이면 소유자 말고는 닿지 못한다. 그룹에 x 만 주는 710 도 된다(목록은 못 보고 지나가기만)",
     DIRSET,
     [chk('app 그룹 사용자는 연결된다', TRY('web')),
      chk('그룹 밖 사용자는 거부된다', '! ' + TRY('guest')),
      chk('소켓 파일 권한은 그대로다', '[ "$(stat -c %G:%a ' + SOCK + ')" = app:660 ]'),
      chk('appd 가 소켓에서 기다린다', 'ss -Hxlp | grep -q appd')])

# 5: 클라이언트 몇 개(무작위 2~5)가 붙어 있다
CONN = (UP + "; n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 4 + 2 )); i=0; "
        "while [ $i -lt $n ]; do (sleep 600 | nc -U " + SOCK + " >/dev/null 2>&1 &); i=$((i+1)); done; sleep 1")
COUNT = "ss -Hxp state connected src " + SOCK + " | grep -c appd"
b.nt('붙어 있는 클라이언트 세기',
     '`appd` 에 지금 **연결되어 있는 클라이언트 수**를 `/tmp/clients.txt` 에 숫자만 적으세요. 기다리는(LISTEN) 줄은 세지 않습니다.',
     '`ss -x` 에 `state connected` 와 `src 경로` 필터를 주면 그 소켓 파일 쪽의 연결만 남습니다. 연결마다 서버 쪽 줄이 하나씩 나옵니다.',
     "ss -xp state connected src " + SOCK + "\nss -Hxp state connected src " + SOCK + " | grep -c appd > /tmp/clients.txt\n\n# 유닉스 소켓의 클라이언트 쪽은 보통 경로 없이(*) 나온다. 그래서 서버 쪽 경로로 걸러 세는 편이 쉽다",
     CONN,
     [chk('수를 저장했다', '[ -s /tmp/clients.txt ]'),
      chk('연결된 클라이언트 수와 같다', 'e=$(' + COUNT + '); [ "$e" -gt 0 ] && [ "$(tr -d "[:space:]" < /tmp/clients.txt)" = "$e" ]')])

b.choice('TCP 127.0.0.1 대신 유닉스 소켓을 쓰는 이유',
         '같은 서버 안의 DB 나 데몬에 연결할 때 `127.0.0.1:포트` 대신 유닉스 소켓을 자주 씁니다. 그 이유로 알맞은 것은?',
         '주소가 포트 번호가 아니라 파일 경로라는 점에서 생기는 차이를 떠올려 보세요.',
         ["파일 권한으로 접근을 막을 수 있고 네트워크 스택을 거치지 않아 가볍다", "다른 서버에서도 같은 소켓 파일 경로로 바로 연결할 수 있어 편하다", "암호화가 기본으로 들어 있어 같은 서버라도 TLS 를 따로 둘 필요가 없다", "연결 수 제한이 없고 listen 대기열이 넘치는 일이 없어 안정적이다"], 0,
         '유닉스 소켓은 같은 커널 안에서만 쓰이고 주소가 파일이라, 파일 소유자·그룹·권한으로 누가 연결할지 정할 수 있고 상대의 UID 도 알 수 있습니다(SO_PEERCRED). IP·TCP 처리를 거치지 않아 가볍습니다. 다른 서버에서는 연결할 수 없고, 암호화는 없으며(같은 서버라 필요가 적음), listen 대기열도 TCP 처럼 넘칠 수 있습니다.')

b.choice('docker 그룹에 넣어 달라는 요청',
         '개발자가 sudo 없이 docker 를 쓰고 싶다며 자기 계정을 `docker` 그룹에 넣어 달라고 합니다. 3번 문제와 같은 원리로 볼 때 알아 둘 점은?',
         '그룹이 주는 것은 소켓 파일에 쓰는 권한이고, 그 소켓 뒤에 있는 데몬이 무엇을 할 수 있는지가 핵심입니다.',
         ["root 로 도는 데몬에 명령할 수 있게 되어 사실상 root 권한을 주는 것이다", "소켓에 읽기 권한만 생겨 컨테이너 목록 조회만 할 수 있으니 권한 면에서 안전하다", "그 계정의 홈 폴더 안에서만 컨테이너를 만들고 마운트할 수 있도록 범위가 제한된다", "소켓 파일 권한과는 상관없고 무엇을 할 수 있는지는 sudoers 설정으로만 정해진다"], 0,
         '`/var/run/docker.sock` 은 보통 root:docker 660 이라 docker 그룹이면 root 로 도는 dockerd 에 무엇이든 시킬 수 있습니다. 호스트의 / 를 마운트한 컨테이너를 띄우면 곧 root 입니다. 그래서 docker 그룹 추가는 root 권한을 주는 것과 같게 다룹니다(대안: rootless 도커, 필요한 명령만 sudo 허용).')

b.fill('소켓 파일로 연결하는 nc 옵션',
       '포트 대신 소켓 파일 경로로 연결해 한 줄을 보내는 명령입니다. 빈칸에 들어갈 옵션을 고르세요.',
       'TCP 와 UDP 를 고르는 옵션이 있듯이, 유닉스 도메인 소켓을 고르는 옵션이 따로 있습니다.',
       'echo ping | nc {0} -N /run/app/app.sock', ['-U', '-u', '-l', '-z'], [0],
       '`-U` 는 유닉스 도메인 소켓, `-u` 는 UDP, `-l` 은 연결을 기다리기(서버), `-z` 는 데이터 없이 연결만 시험하기입니다. `nc -lU 경로` 처럼 쓰면 소켓 파일을 만들고 기다리는 서버가 됩니다.')

if __name__ == '__main__':
    preview(b)
