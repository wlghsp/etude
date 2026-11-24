-- 세트 644. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set644.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 644, '서버에 처음 들어갔을 때: 서버 정보 확인, 사용자 정보, 패키지 주인 찾기, 마운트, 환경 변수 영구 저장, PATH, 열린 포트', '앞 단원에서 명령 하나씩 읽어 본 것들을 새 서버에 접속한 첫 주 상황으로 직접 해 봅니다. 호스트 이름·OS·커널·CPU 개수를 보고서로 정리하고, 사용자의 홈 디렉터리와 쉘을 조회하고, 파일이 어느 패키지 것인지와 패키지 버전을 찾고, 루트 파일시스템 종류를 확인합니다. 새 쉘에서도 남는 환경 변수 설정, 이름만 쳐서 실행되는 스크립트 만들기, 열려 있는 포트 찾기까지 해 봅니다.', 'linux', '리눅스'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 644);
UPDATE quest_set SET display_order = 24, unit_id = (SELECT id FROM unit WHERE id = 51), icon = '🖥️' WHERE id = 644;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 1, '서버 정보 보고서 만들기', '새로 받은 서버가 어떤 서버인지 정리합니다. `/tmp/server.txt` 에 아래 네 값을 **한 줄에 하나씩, 이 순서대로** 적으세요. (값만, 설명 글은 없이)

1. 호스트 이름
2. OS 버전 번호 (예: `22.04` 처럼 숫자만)
3. 커널 버전
4. CPU 코어 개수', '호스트 이름과 커널은 이름이 짧은 명령으로 볼 수 있고, CPU 개수도 전용 명령이 있습니다. OS 정보는 `/etc` 아래 `os-release` 파일에 `이름=값` 모양으로 있습니다.', 'hostname > /tmp/server.txt
. /etc/os-release
echo "$VERSION_ID" >> /tmp/server.txt
uname -r >> /tmp/server.txt
nproc >> /tmp/server.txt
cat /tmp/server.txt

# /etc/os-release 는 쉘이 읽을 수 있는 형식이라 . 로 불러오면 VERSION_ID 같은 변수가 생긴다. grep VERSION_ID 로 뽑아도 된다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid"]', '["sh", "-c", "( [ \\"$(wc -l < /tmp/server.txt 2>/dev/null)\\" -eq 4 ] ) && ( [ \\"$(sed -n 1p /tmp/server.txt)\\" = \\"$(hostname)\\" ] && [ \\"$(sed -n 4p /tmp/server.txt)\\" = \\"$(nproc)\\" ] ) && ( [ \\"$(sed -n 2p /tmp/server.txt)\\" = \\"$(. /etc/os-release; echo $VERSION_ID)\\" ] && [ \\"$(sed -n 3p /tmp/server.txt)\\" = \\"$(uname -r)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "보고서 파일이 네 줄이다", "cmd": ["sh", "-c", "[ \\"$(wc -l < /tmp/server.txt 2>/dev/null)\\" -eq 4 ]"]}, {"label": "1번 줄과 4번 줄이 맞다", "cmd": ["sh", "-c", "[ \\"$(sed -n 1p /tmp/server.txt)\\" = \\"$(hostname)\\" ] && [ \\"$(sed -n 4p /tmp/server.txt)\\" = \\"$(nproc)\\" ]"]}, {"label": "2번 줄과 3번 줄이 맞다", "cmd": ["sh", "-c", "[ \\"$(sed -n 2p /tmp/server.txt)\\" = \\"$(. /etc/os-release; echo $VERSION_ID)\\" ] && [ \\"$(sed -n 3p /tmp/server.txt)\\" = \\"$(uname -r)\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 2, '사용자의 홈과 쉘 조회하기', '서버에 `deploy` 라는 사용자가 있습니다. 이 사용자의 **홈 디렉터리**를 `/tmp/home.txt` 에, **로그인 쉘**을 `/tmp/shell.txt` 에 저장하세요. (경로만 한 줄씩)', '사용자 정보는 `/etc/passwd` 에 `:` 로 나뉜 칸으로 들어 있습니다. `getent passwd 이름` 으로 한 줄을 볼 수 있고, `cut` 으로 원하는 칸만 뽑을 수 있습니다.', 'getent passwd deploy
getent passwd deploy | cut -d: -f6 > /tmp/home.txt
getent passwd deploy | cut -d: -f7 > /tmp/shell.txt

# 칸 순서: 이름:x:UID:GID:설명:홈:쉘 (6번째가 홈, 7번째가 쉘). nologin 쉘은 로그인이 막힌 서비스용 계정이라는 뜻이다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid; userdel -r deploy 2>/dev/null; useradd -d /opt/deploy-home -s /usr/sbin/nologin deploy"]', '["sh", "-c", "( [ \\"$(cat /tmp/home.txt 2>/dev/null)\\" = \\"$(getent passwd deploy | cut -d: -f6)\\" ] ) && ( [ \\"$(cat /tmp/shell.txt 2>/dev/null)\\" = \\"$(getent passwd deploy | cut -d: -f7)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "홈 디렉터리가 맞다", "cmd": ["sh", "-c", "[ \\"$(cat /tmp/home.txt 2>/dev/null)\\" = \\"$(getent passwd deploy | cut -d: -f6)\\" ]"]}, {"label": "로그인 쉘이 맞다", "cmd": ["sh", "-c", "[ \\"$(cat /tmp/shell.txt 2>/dev/null)\\" = \\"$(getent passwd deploy | cut -d: -f7)\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 3, '이 파일은 어느 패키지 것일까', '`/etc/bash.bashrc` 파일이 **어느 패키지**를 설치하면서 생긴 파일인지 알아내서, 패키지 이름만 `/tmp/owner.txt` 에 저장하세요.', 'Ubuntu 의 패키지 도구 `dpkg` 에는 "이 경로를 가진 패키지 찾기" 옵션이 있습니다. 출력은 `패키지: 경로` 모양이니 앞부분만 필요합니다.', 'dpkg -S /etc/bash.bashrc
dpkg -S /etc/bash.bashrc | cut -d: -f1 > /tmp/owner.txt
cat /tmp/owner.txt

# dpkg -S 경로 : 그 파일을 가진 패키지 (apt 로 설치한 것 포함). 반대로 패키지가 가진 파일 목록은 dpkg -L 패키지', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/owner.txt 2>/dev/null)\\" = \\"$(dpkg -S /etc/bash.bashrc | head -n 1 | cut -d: -f1)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "패키지 이름이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/owner.txt 2>/dev/null)\\" = \\"$(dpkg -S /etc/bash.bashrc | head -n 1 | cut -d: -f1)\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 4, '설치된 패키지 버전 확인', '장애 보고서에 `tar` 패키지의 **설치된 버전**을 적어야 합니다. 버전 문자열만 `/tmp/tarver.txt` 에 저장하세요.', '`dpkg -l` 은 설치된 패키지를 표로 보여 주고, `dpkg -s 패키지` 는 한 패키지의 상세 정보를 보여 줍니다. 그중 `Version:` 줄에서 값만 뽑으면 됩니다.', 'dpkg -l tar
dpkg -s tar | grep ''^Version:'' | cut -d'' '' -f2 > /tmp/tarver.txt
cat /tmp/tarver.txt

# dpkg-query -W -f=''${Version}'' tar 로도 바로 뽑을 수 있다. 설치 안 된 패키지는 dpkg -s 가 오류를 낸다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/tarver.txt 2>/dev/null)\\" = \\"$(dpkg-query -W -f=''${Version}'' tar)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "버전이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/tarver.txt 2>/dev/null)\\" = \\"$(dpkg-query -W -f=''${Version}'' tar)\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 5, '루트 파일시스템 종류', '`/`(루트)가 어떤 **파일시스템 종류**(ext4, xfs, overlay 같은 이름)로 마운트되어 있는지 확인해서 이름만 `/tmp/rootfs.txt` 에 저장하세요.', '`df` 에는 파일시스템 종류를 함께 보여 주는 옵션이 있고, 마운트 정보만 따로 보는 명령도 있습니다. 값만 골라 저장하세요.', 'df -hT /
findmnt -no FSTYPE / > /tmp/rootfs.txt
cat /tmp/rootfs.txt

# df -T 는 Type 칸을 추가한다. findmnt -n(제목 없이) -o(열 선택) FSTYPE 으로 값만 얻는다. 컨테이너에서는 overlay, 일반 서버에서는 ext4/xfs 가 흔하다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/rootfs.txt 2>/dev/null)\\" = \\"$(findmnt -no FSTYPE /)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "파일시스템 종류가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/rootfs.txt 2>/dev/null)\\" = \\"$(findmnt -no FSTYPE /)\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 6, '새 쉘에도 남는 환경 변수', '`export APP_ENV=staging` 은 지금 쉘에서만 유효하고 새 터미널을 열면 사라집니다. **새로 연 bash 에서도** `APP_ENV` 가 `staging` 이 되도록 설정하세요.

채점은 변수가 없는 상태에서 새 대화형 bash 를 열어 `echo $APP_ENV` 를 해 봅니다.', '로그인한 사용자가 새 쉘을 열 때마다 읽는 설정 파일이 홈 디렉터리에 있습니다. 그 파일 끝에 `export` 줄을 한 줄 추가하면 됩니다. 덮어쓰지 않고 **이어 붙이는** 것에 주의하세요.', 'echo ''export APP_ENV=staging'' >> ~/.bashrc
bash -ic ''echo $APP_ENV''

# ~/.bashrc 는 대화형 bash 가 시작할 때 읽는다. source ~/.bashrc 로 지금 쉘에도 바로 반영할 수 있다. > 로 쓰면 기존 설정이 지워지니 >> 를 쓴다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid; [ -f /root/.bashrc ] || cp /etc/skel/.bashrc /root/.bashrc; sed -i ''/APP_ENV/d'' /root/.bashrc"]', '["sh", "-c", "( [ \\"$(env -u APP_ENV bash -ic ''printenv APP_ENV'' 2>/dev/null | tail -n 1)\\" = \\"staging\\" ] ) && ( [ \\"$(wc -l < /root/.bashrc)\\" -gt 5 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "새 bash 에서 값이 보인다", "cmd": ["sh", "-c", "[ \\"$(env -u APP_ENV bash -ic ''printenv APP_ENV'' 2>/dev/null | tail -n 1)\\" = \\"staging\\" ]"]}, {"label": "기존 설정 파일이 남아 있다", "cmd": ["sh", "-c", "[ \\"$(wc -l < /root/.bashrc)\\" -gt 5 ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 7, '이름만 쳐서 실행되는 스크립트', '자주 쓰는 점검 스크립트를 경로 없이 이름만 쳐서 실행하고 싶습니다. `/usr/local/bin` 에 `hello-etude` 라는 스크립트를 만들어, 실행하면 `server-ok` 한 줄을 출력하게 하세요.

채점은 어느 디렉터리에서든 `hello-etude` 만 입력해 봅니다.', '쉘은 `PATH` 에 나열된 디렉터리에서 명령 이름을 찾습니다(`echo $PATH` 로 확인). `/usr/local/bin` 이 거기 들어 있는지 보세요. 파일에는 **실행 권한**도 필요합니다.', 'echo $PATH
printf ''#!/bin/sh\\necho server-ok\\n'' > /usr/local/bin/hello-etude
chmod +x /usr/local/bin/hello-etude
cd / && hello-etude

# 실행 권한이 없으면 ''Permission denied''. PATH 에 없는 곳에 두면 ''command not found'' 라서 ./ 나 전체 경로로 써야 한다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid; rm -f /usr/local/bin/hello-etude"]', '["sh", "-c", "( [ -x /usr/local/bin/hello-etude ] ) && ( [ \\"$(cd / && env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin sh -c hello-etude 2>/dev/null)\\" = \\"server-ok\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "스크립트가 있고 실행 권한이 있다", "cmd": ["sh", "-c", "[ -x /usr/local/bin/hello-etude ]"]}, {"label": "이름만으로 실행된다", "cmd": ["sh", "-c", "[ \\"$(cd / && env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin sh -c hello-etude 2>/dev/null)\\" = \\"server-ok\\" ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 8, '열려 있는 포트 찾기', '이 서버에서 어떤 프로그램이 접속을 기다리는 포트를 하나 열어 두었습니다. **기다리는(LISTEN) TCP 포트 번호**를 찾아 번호만 `/tmp/port.txt` 에 저장하세요. (열린 포트는 하나뿐입니다)', '소켓 상태를 보여 주는 `ss` 에서 기다리는 TCP 소켓만, 숫자로 보도록 옵션을 골라 보세요(`ss --help`). 주소 칸의 콜론 뒤가 포트 번호입니다.', 'ss -ltn
ss -ltn | awk ''NR>1 {n=split($4, a, ":"); print a[n]}'' > /tmp/port.txt
cat /tmp/port.txt

# 0.0.0.0:7431 은 모든 주소에서, 127.0.0.1:7431 은 서버 자신에게서만 접속된다는 뜻이다. 프로세스까지 보려면 -p 를 더한다', '["sh", "-c", "rm -f /tmp/*.txt; mkdir -p /srv/lab; [ -f /srv/lab/nc.pid ] && kill $(cat /srv/lab/nc.pid) 2>/dev/null; rm -f /srv/lab/nc.pid; nohup nc -l 7431 >/dev/null 2>&1 & echo $! > /srv/lab/nc.pid; sleep 1"]', '["sh", "-c", "( [ \\"$(tr -d \\"[:space:]\\" < /tmp/port.txt 2>/dev/null)\\" = 7431 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 번호가 열린 포트와 같다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\"[:space:]\\" < /tmp/port.txt 2>/dev/null)\\" = 7431 ]"]}]', '[{"title": "os-release(5)", "url": "https://man7.org/linux/man-pages/man5/os-release.5.html"}, {"title": "dpkg(1)", "url": "https://man7.org/linux/man-pages/man1/dpkg.1.html"}, {"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "ss(8)", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 9, '127.0.0.1 로만 열린 포트', '`ss -ltn` 결과에 `127.0.0.1:3306` 이 LISTEN 으로 보입니다. 다른 서버에서 이 포트로 접속하면 어떻게 될까요?', '8번 실습에서 본 Local Address 칸의 앞부분이 무슨 뜻인지 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["접속이 안 된다. 서버 자기 자신 안에서만 접속할 수 있다", "접속이 된다. 포트가 열려 있기 때문이다", "접속은 되지만 읽기만 가능하다", "방화벽 설정에 따라 항상 달라진다"]', 0, '127.0.0.1 은 자기 자신(루프백) 주소입니다. 이 주소에만 바인드한 프로그램은 같은 서버 안에서만 접속을 받습니다. 모든 곳에서 받으려면 0.0.0.0 또는 서버의 실제 IP 에 바인드해야 합니다. DB 를 외부에 노출하지 않으려고 일부러 127.0.0.1 로 두는 경우가 많습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 10, '파일의 주인 패키지', '`/etc/ssh/ssh_config` 파일이 어느 패키지 것인지 알아보려고 합니다. 빈칸을 채우세요.', '3번 실습에서 쓴 옵션입니다.', NULL, NULL, '[]', 'fill', '["-S", "-L", "-l", "-P", "-i"]', NULL, '`dpkg -S 경로` 는 그 파일을 가진 패키지를 찾습니다. -L 은 반대로 패키지가 가진 파일 목록, -l 은 설치된 패키지 목록, -P 는 설정까지 지우기, -i 는 .deb 파일 설치입니다.', '[0]', 'dpkg {0} /etc/ssh/ssh_config', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 644, 11, '환경 변수를 영구 설정하는 순서', 'APP_ENV 를 새 터미널에서도 쓰도록 설정하려고 합니다. **지금 쉘에 먼저 반영해 확인한 뒤**, 영구 설정이 됐는지는 **마지막에** 새 터미널에서 확인합니다. 올바른 순서로 놓으세요.', '설정이 어디에 저장되고, 이미 열린 쉘은 언제 그 설정을 읽는지 생각해 보세요.', NULL, NULL, '[]', 'order', '["새 터미널을 열어 echo $APP_ENV 로 값이 남아 있는지 확인한다", "~/.bashrc 끝에 export APP_ENV=staging 줄을 추가한다", "source ~/.bashrc 로 현재 쉘에 바로 반영한다", "echo $APP_ENV 로 값이 보이는지 확인한다"]', NULL, '설정 파일에 줄을 추가해도 이미 열려 있는 쉘에는 자동 반영되지 않아서 source 로 읽어 줍니다. 값을 확인한 뒤, 정말 영구 설정이 됐는지는 새 터미널에서 마지막으로 확인합니다.', '[1, 2, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 644 AND order_index = 11);
