import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 984: systemd 소켓 활성화 실습. 리눅스 단원 58(운영 실습과 systemd), 547(systemd 한 걸음 더) 뒤 (2026-12-03, 책 보강 후보 3 의 뒷부분,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 6.3 systemd 의 소켓 유닛 — 내용은 새로 씀).
# 샌드박스 linux-systemd(Rocky 9, systemd 가 PID 1). 이미지에 ss·nc 가 없어 연결은 setup 이 넣는 작은 도구 tcpget(bash /dev/tcp)으로 한다.
# 비교한 세트: 382(서비스 유닛 만들기: Restart·EnvironmentFile), 547(로그·실패 유닛·부팅), 515(서비스가 안 뜰 때 상황집), 430·431(서비스·타이머 유닛 퀴즈),
#   983(유닉스 소켓). .socket 유닛을 다루는 세트는 없었다.
# 새 각도: list-sockets 로 포트를 쥔 유닛 찾기, Accept=yes 로 연결마다 서비스 띄우기, 서비스는 끄고 소켓만 켜 두어 첫 연결에 뜨게 하기,
#   고친 소켓 유닛이 반영 안 되는 경우(daemon-reload·재시작), Accepted 카운터 읽기.

TCPGET = ("cat > /usr/local/bin/tcpget <<'SHEOF'\n#!/bin/bash\n# 사용: tcpget 포트  (127.0.0.1:포트 에 연결해 받은 내용을 출력한다)\n"
          "exec 3<>/dev/tcp/127.0.0.1/$1 || exit 1\ntimeout 3 cat <&3\nSHEOF\nchmod +x /usr/local/bin/tcpget")
CLEAN = ("for u in greet.socket clock.socket clock.service hello.socket metrics.socket; do systemctl stop $u 2>/dev/null; systemctl disable $u 2>/dev/null; done; "
         "rm -f /etc/systemd/system/greet* /etc/systemd/system/clock* /etc/systemd/system/hello* /etc/systemd/system/metrics* /tmp/*.txt; "
         "systemctl daemon-reload; systemctl reset-failed 2>/dev/null; " + TCPGET)
UNIT = lambda name, body: f"cat > /etc/systemd/system/{name} <<'UEOF'\n{body}\nUEOF"
ECHOSVC = lambda word: f"[Unit]\nDescription=reply {word}\n\n[Service]\nExecStart=/usr/bin/echo {word}\nStandardInput=socket\nStandardOutput=socket"
SOCKU = lambda port, accept: f"[Socket]\nListenStream=127.0.0.1:{port}\nAccept={accept}\n\n[Install]\nWantedBy=sockets.target"

b = SetBuilder(984, 'systemd 소켓 활성화: 포트를 쥔 유닛 찾기, 연결마다 띄우기, 첫 연결에 띄우기, 고친 소켓 반영하기, 받은 연결 수',
               'systemd 가 포트를 먼저 열어 두고 연결이 오면 서비스를 띄우는 소켓 활성화를 직접 해 봅니다. 어떤 소켓 유닛이 포트를 쥐었는지 찾고, Accept=yes 로 연결마다 서비스를 띄우고, 서비스는 꺼 두고 소켓만 켜 첫 연결에 뜨게 하고, 고친 소켓 유닛을 반영하고, 받은 연결 수를 읽습니다.',
               'linux-systemd', '리눅스', 58, 0, '🧲',
               [{"title": "systemd.socket(5)", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd.socket.html"}, {"title": "systemctl(1) list-sockets", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemctl.html"}], 984)
b.use_case = '"서비스는 꺼져 있는데 포트는 열려 있다", "포트를 바꿨는데 그대로다" 같은 상황에서 systemd 소켓 유닛을 찾고 고치는 데 써요. sshd·cups·docker 등이 이 방식을 쓸 수 있어요.'

# 1: 소켓 유닛 둘. 하나가 9090 을 쥐고 있다
TWO = (CLEAN + "\n" + UNIT('hello.socket', SOCKU(9080, 'yes')) + "\n" + UNIT('hello@.service', ECHOSVC('hello')) + "\n"
       + UNIT('metrics.socket', SOCKU(9090, 'yes')) + "\n" + UNIT('metrics@.service', ECHOSVC('metrics')) + "\n"
       "systemctl daemon-reload; systemctl start hello.socket metrics.socket")
b.nt('포트를 쥔 소켓 유닛 찾기',
     '이 서버에서 `127.0.0.1:9090` 이 열려 있는데, 돌고 있는 서비스 목록을 봐도 그 포트를 여는 프로그램이 없습니다. systemd 가 **소켓 유닛**으로 포트를 대신 열어 두었기 때문입니다. 9090 을 쥔 **소켓 유닛 이름**(예: `abc.socket`)을 `/tmp/unit.txt` 에 적으세요.',
     '`systemctl list-sockets` 는 systemd 가 열어 둔 주소와 그 소켓 유닛, 연결이 오면 띄울 서비스를 보여 줍니다.',
     "systemctl list-sockets\nsystemctl list-sockets --no-legend | awk '$1==\"127.0.0.1:9090\"{print $2}' > /tmp/unit.txt\n\n# LISTEN 열이 주소, UNIT 열이 소켓 유닛, ACTIVATES 열이 연결이 오면 띄울 서비스다. Accept=yes 면 ACTIVATES 가 - 로 보이고 연결마다 이름@번호.service 가 뜬다",
     TWO,
     [chk('유닛 이름을 저장했다', '[ -s /tmp/unit.txt ]'),
      chk('9090 을 쥔 유닛과 같다', 'e=$(systemctl list-sockets --no-legend | awk \'$1=="127.0.0.1:9090"{print $2}\'); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/unit.txt)" = "$e" ]')])

# 2: 학습자가 소켓 유닛과 템플릿 서비스를 만든다
GREETSH = ("cat > /usr/local/bin/greet.sh <<'SHEOF'\n#!/bin/sh\n# 연결 하나를 맡아 인사 한 줄을 보낸다(표준 출력이 곧 그 연결이다)\necho \"hello from greet\"\nSHEOF\nchmod +x /usr/local/bin/greet.sh")
b.nt('연결마다 서비스를 띄우는 소켓 유닛 만들기',
     '`/usr/local/bin/greet.sh` 는 인사 한 줄을 출력하는 스크립트입니다. 이것을 **연결이 올 때마다 하나씩** 띄워 `127.0.0.1:7070` 으로 접속한 사람에게 보내려고 합니다.\n\n1. `/etc/systemd/system/greet.socket`: `ListenStream=127.0.0.1:7070`, `Accept=yes`\n2. `/etc/systemd/system/greet@.service`: `ExecStart=/usr/local/bin/greet.sh`, 표준 입력을 소켓으로(`StandardInput=socket`)\n3. 소켓을 지금 켜고 부팅 때도 켜지게(enable) 하세요.\n\n확인은 `tcpget 7070` 입니다(이 실습용으로 넣어 둔, 포트에 연결해 받은 내용을 보여 주는 도구).',
     'Accept=yes 이면 서비스 이름 끝에 `@` 가 붙은 템플릿이어야 합니다. 유닛 파일을 만든 뒤에는 systemd 에 다시 읽게 해야 합니다(382). enable 과 지금 켜기를 한 번에 하는 옵션도 있습니다.',
     "cat > /etc/systemd/system/greet.socket <<'EOF'\n[Socket]\nListenStream=127.0.0.1:7070\nAccept=yes\n\n[Install]\nWantedBy=sockets.target\nEOF\ncat > /etc/systemd/system/greet@.service <<'EOF'\n[Service]\nExecStart=/usr/local/bin/greet.sh\nStandardInput=socket\nEOF\nsystemctl daemon-reload\nsystemctl enable --now greet.socket\ntcpget 7070\n\n# StandardInput=socket 이면 표준 출력도 기본으로 같은 소켓을 따른다(Rocky 9 의 systemd 252 에서 확인). 그래서 스크립트는 네트워크 코드 없이 echo 만 해도 된다(옛 inetd 방식)",
     CLEAN + "\n" + GREETSH,
     [chk('greet.socket 이 켜져 기다린다', 'systemctl is-active --quiet greet.socket'),
      chk('연결마다 하나씩 처리하는 소켓이다', '[ "$(systemctl show -p Accept --value greet.socket)" = yes ]'),
      chk('부팅 때도 켜진다', '[ "$(systemctl is-enabled greet.socket 2>/dev/null)" = enabled ]'),
      chk('7070 에 연결하면 인사가 온다', 'tcpget 7070 | grep -qx "hello from greet"')])

# 3: 서비스가 직접 포트를 여는 대신 소켓을 넘겨받는 앱. 지금은 서비스만 켜져 있다
CLOCKPY = ("cat > /usr/local/bin/clockd <<'PYEOF'\n#!/usr/bin/python3\n# systemd 가 넘겨준 대기 소켓(fd 3)에서 연결을 받아 시각을 한 줄 보낸다\n"
           "import os, socket, time\nif os.environ.get('LISTEN_FDS') != '1':\n    raise SystemExit('clockd: socket activation only (LISTEN_FDS missing)')\n"
           "s = socket.socket(fileno=3)\nwhile True:\n    c, _ = s.accept()\n    c.sendall(time.strftime('%H:%M:%S\\n').encode())\n    c.close()\nPYEOF\nchmod +x /usr/local/bin/clockd")
CLOCK = (CLEAN + "\n" + CLOCKPY + "\n" + UNIT('clock.socket', SOCKU(7171, 'no')) + "\n"
         + UNIT('clock.service', "[Unit]\nDescription=clock\nRequires=clock.socket\n\n[Service]\nExecStart=/usr/local/bin/clockd")
         + "\nsystemctl daemon-reload; systemctl start clock.service; mkdir -p /var/lib/etude; systemctl show -p InvocationID --value clock.service > /var/lib/etude/clock.inv")
b.nt('서비스는 끄고 소켓만 켜 두기',
     '`clock.service` 는 직접 포트를 열지 않고 systemd 가 넘겨준 소켓을 받아 쓰는 앱입니다(`Accept=no`, 대기 소켓 하나를 통째로 넘김). 지금은 서비스가 계속 떠 있습니다. **서비스는 멈추고, `clock.socket` 만 켜 두고 부팅 때도 켜지게** 해서, 연결이 처음 올 때 서비스가 뜨게 하세요. 끝으로 `tcpget 7171` 로 시각이 오는지 확인하세요.',
     '서비스와 소켓은 따로 켜고 끕니다. 소켓을 켜 두면 첫 연결이 올 때 같은 이름의 `.service` 가 뜹니다. `systemctl status clock.service` 의 `TriggeredBy` 줄을 보세요.',
     "systemctl stop clock.service\nsystemctl enable --now clock.socket\nsystemctl is-active clock.service\ntcpget 7171\nsystemctl status clock.service --no-pager\n\n# 쓰이지 않는 서비스는 첫 연결 전까지 메모리를 쓰지 않는다. 부팅 때는 소켓만 먼저 열어 두므로 서로 기다리는 서비스들이 함께 뜰 수 있다",
     CLOCK,
     [chk('clock.socket 이 켜져 있고 부팅 때도 켜진다', 'systemctl is-active --quiet clock.socket && [ "$(systemctl is-enabled clock.socket 2>/dev/null)" = enabled ]'),
      chk('서비스가 소켓을 넘겨받아 응답한다', 'tcpget 7171 | grep -Eq "^[0-9]{2}:[0-9]{2}:[0-9]{2}$" && systemctl is-active --quiet clock.service'),
      chk('서비스가 처음 떠 있던 것이 아니라 연결로 새로 떴다', '[ "$(systemctl show -p InvocationID --value clock.service)" != "$(cat /var/lib/etude/clock.inv)" ]')])

# 4: 소켓 유닛 파일은 8282 로 고쳤지만 아직 8181 에서 듣는다
MOVED = (CLEAN + "\n" + UNIT('greet.socket', SOCKU(8181, 'yes')) + "\n" + UNIT('greet@.service', ECHOSVC('greet')) + "\n"
         "systemctl daemon-reload; systemctl enable --now greet.socket 2>/dev/null; sed -i 's/8181/8282/' /etc/systemd/system/greet.socket")
b.nt('포트를 바꿨는데 그대로다',
     '동료가 `greet.socket` 의 포트를 8181 에서 **8282** 로 바꾸려고 유닛 파일만 고쳐 두었습니다. 그런데 여전히 8181 에서만 받습니다. **8282 에서 받고 8181 은 닫히게** 하세요. 유닛 파일은 이미 맞게 고쳐져 있습니다.',
     '`systemctl status greet.socket` 의 경고 문구를 읽어 보고, 이미 열려 있는 소켓이 새 설정을 언제 쓰게 될지 생각해 보세요.',
     "systemctl status greet.socket --no-pager\nsystemctl daemon-reload\nsystemctl restart greet.socket\nsystemctl show -p Listen greet.socket\ntcpget 8282\n\n# daemon-reload 만 하면 systemd 가 새 설정을 알지만, 이미 열린 소켓은 그대로라 restart 까지 해야 옛 포트를 닫고 새 포트를 연다",
     MOVED,
     [chk('8282 에서 받는다', 'tcpget 8282 | grep -qx greet'),
      chk('8181 은 닫혔다', '! tcpget 8181 >/dev/null 2>&1'),
      chk('소켓 유닛이 켜져 있다', 'systemctl is-active --quiet greet.socket')])

# 5: 무작위 횟수(3~9)만큼 연결이 왔다
COUNTED = (TWO + "; n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 7 + 3 )); i=0; while [ $i -lt $n ]; do tcpget 9080 >/dev/null; i=$((i+1)); done")
b.nt('소켓이 받은 연결 수 읽기',
     '`hello.socket` 이 켜진 뒤 지금까지 **받아들인 연결 수**를 `/tmp/accepted.txt` 에 숫자만 적으세요.',
     '`systemctl status 소켓 유닛` 에는 받아들인 수와 지금 연결된 수가 나옵니다. 숫자만 뽑을 때는 `systemctl show -p 속성이름 --value` 를 쓰면 편합니다.',
     "systemctl status hello.socket --no-pager\nsystemctl show -p NAccepted --value hello.socket > /tmp/accepted.txt\n\n# Accepted 는 받아들인 누적 수, Connected 는 지금 열려 있는 연결 수다. Accept=yes 소켓에서만 센다",
     COUNTED,
     [chk('수를 저장했다', '[ -s /tmp/accepted.txt ]'),
      chk('받아들인 연결 수와 같다', 'e=$(systemctl show -p NAccepted --value hello.socket); [ "$e" -gt 0 ] && [ "$(tr -d "[:space:]" < /tmp/accepted.txt)" = "$e" ]')])

b.choice('소켓 활성화의 장점',
         'systemd 소켓 활성화(소켓 유닛이 먼저 포트를 열고 연결이 오면 서비스를 띄움)의 장점으로 **알맞지 않은** 것은?',
         '포트를 여는 쪽이 systemd 라는 점에서 생기는 장점과, 그렇지 않은 것을 가려 보세요.',
         ['서비스 코드의 버그가 있어도 systemd 가 대신 요청을 처리해 준다', '쓰지 않는 서비스를 첫 연결 전까지 띄우지 않아도 된다', '서비스를 다시 시작하는 동안 온 연결이 대기열에서 기다린다', '부팅 때 서로 의존하는 서비스들을 기다리지 않고 함께 띄울 수 있다'], 0,
         'systemd 는 포트를 열고 연결을 서비스에 넘길 뿐 요청을 처리하지는 않습니다. 장점은 필요할 때만 띄우기, 재시작 중에도 커널 대기열에 연결이 남아 끊기지 않기, 모든 소켓을 먼저 열어 두어 의존하는 서비스를 동시에 띄우기입니다.')

b.fill('연결마다 서비스를 하나씩',
       '연결이 올 때마다 템플릿 서비스(`이름@.service`)를 하나씩 띄우게 하는 소켓 유닛 설정입니다. 빈칸을 채우세요.',
       '연결을 systemd 가 직접 받아 들일지(accept) 묻는 설정입니다.',
       '[Socket]\nListenStream=127.0.0.1:7070\nAccept={0}', ['yes', 'no', 'fork', 'multi'], [0],
       '`Accept=yes` 면 systemd 가 연결을 받아 연결마다 `이름@번호.service` 를 띄우고(옛 inetd 방식), `Accept=no`(기본) 면 대기 소켓을 서비스 하나에 넘겨 서비스가 직접 accept 합니다. 연결이 많고 짧으면 프로세스를 매번 띄우는 yes 가 무거워 no 를 씁니다.')

if __name__ == '__main__':
    preview(b)
