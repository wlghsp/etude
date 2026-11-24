-- 세트 641. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set641.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 641, '링크·신호·날짜·백그라운드 손연습: 하드 링크와 inode, 깨진 링크 찾기, 설정 다시 읽기 신호, 날짜 붙은 백업, 동시에 돌리고 기다리기', '앞 단원에서 한 줄씩 읽어 본 명령을 터미널에서 직접 해 봅니다. 하드 링크가 같은 inode 를 가리키는지 확인하고, 원본이 사라져 깨진 심볼릭 링크를 찾고, 프로세스를 끄지 않고 설정만 다시 읽게 하는 신호와 TERM 을 무시하는 프로세스 끝내기, 오늘 날짜를 붙인 백업 파일과 날짜 계산, 중괄호로 폴더 여러 개 만들기, 작업을 동시에 돌리고 모두 끝날 때까지 기다리는 스크립트를 만듭니다.', 'linux', '리눅스'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 641);
UPDATE quest_set SET display_order = 34, unit_id = (SELECT id FROM unit WHERE id = 52), icon = '🔗' WHERE id = 641;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 1, '하드 링크와 inode', '설정 파일 `/srv/lab/app.conf` 를 실수로 지워도 내용이 남도록, 같은 내용을 가리키는 **하드 링크** `/srv/lab/app.conf.bak` 을 만드세요. (복사본이 아니라 링크입니다)

그다음 두 이름이 가리키는 **inode 번호**를 `/tmp/inode.txt` 에 저장하세요. (번호만)', '`ln` 은 옵션 없이 쓰면 하드 링크를 만듭니다. inode 번호는 `ls` 의 옵션이나 `stat` 으로 볼 수 있습니다.', 'ln /srv/lab/app.conf /srv/lab/app.conf.bak
ls -li /srv/lab/
stat -c %i /srv/lab/app.conf > /tmp/inode.txt

# 두 이름의 inode 가 같고 링크 수(ls -l 의 둘째 칸)가 2 다. cp 로 만든 복사본은 inode 가 다르다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; printf ''port=8080\\\\nmode=prod\\\\n'' > /srv/lab/app.conf"]', '["sh", "-c", "( [ -f /srv/lab/app.conf.bak ] && [ ! -L /srv/lab/app.conf.bak ] && [ \\"$(stat -c %i /srv/lab/app.conf)\\" = \\"$(stat -c %i /srv/lab/app.conf.bak)\\" ] ) && ( [ \\"$(tr -dc 0-9 < /tmp/inode.txt 2>/dev/null)\\" = \\"$(stat -c %i /srv/lab/app.conf)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "두 이름이 같은 inode 를 가리킨다", "cmd": ["sh", "-c", "[ -f /srv/lab/app.conf.bak ] && [ ! -L /srv/lab/app.conf.bak ] && [ \\"$(stat -c %i /srv/lab/app.conf)\\" = \\"$(stat -c %i /srv/lab/app.conf.bak)\\" ]"]}, {"label": "저장한 번호가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -dc 0-9 < /tmp/inode.txt 2>/dev/null)\\" = \\"$(stat -c %i /srv/lab/app.conf)\\" ]"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 2, '깨진 심볼릭 링크 찾기', '`/srv/lab/links` 에는 설정 파일을 가리키는 심볼릭 링크가 여럿 있는데, 그중 몇 개는 가리키는 파일이 사라져 **깨져** 있습니다. 깨진 링크의 **이름만** 한 줄에 하나씩 `/tmp/broken.txt` 에 저장하세요. (경로 없이 이름만, 순서는 상관없음)', '`ls -l` 로 링크가 가리키는 곳을 보고 그 파일이 있는지 하나씩 확인해도 됩니다. `find` 의 종류 조건 중에도 이런 링크만 고르는 방법이 있습니다(`man find`).', 'cd /srv/lab/links
ls -l
find . -xtype l -printf ''%f\\n'' > /tmp/broken.txt
cat /tmp/broken.txt

# -type l 은 링크 자체(전부), -xtype l 은 따라가도 여전히 링크 = 대상이 없는 링크. 원본을 지우면 심볼릭 링크는 깨지고 하드 링크는 남는다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; mkdir -p /srv/lab/links && cd /srv/lab/links && echo a > app.conf && echo b > db.conf && echo c > cache.conf && ln -s app.conf current.conf && ln -s db.conf database.conf && ln -s cache.conf cache-link.conf && ln -s old-app.conf previous.conf && ln -s /etc/no-such.conf system.conf && rm db.conf"]', '["sh", "-c", "( [ -s /tmp/broken.txt ] ) && ( [ \\"$(sed ''s#.*/##'' /tmp/broken.txt | grep -v ''^$'' | sort -u | tr ''\\\\n'' '' '')\\" = \\"$(cd /srv/lab/links && find . -xtype l -printf ''%f\\\\n'' | sort | tr ''\\\\n'' '' '')\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "깨진 링크 목록을 저장했다", "cmd": ["sh", "-c", "[ -s /tmp/broken.txt ]"]}, {"label": "목록이 맞다", "cmd": ["sh", "-c", "[ \\"$(sed ''s#.*/##'' /tmp/broken.txt | grep -v ''^$'' | sort -u | tr ''\\\\n'' '' '')\\" = \\"$(cd /srv/lab/links && find . -xtype l -printf ''%f\\\\n'' | sort | tr ''\\\\n'' '' '')\\" ]"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 3, '끄지 않고 설정 다시 읽게 하기', '`/srv/lab/worker.sh` 가 백그라운드에서 돌고 있습니다. 이 프로그램은 **설정을 다시 읽으라는 신호**를 받으면 `/srv/lab/worker.log` 에 `reloaded` 를 남깁니다(nginx·sshd 같은 데몬이 흔히 쓰는 방식). PID 는 데몬들처럼 `/srv/lab/worker.pid` 에 적혀 있습니다. 프로세스를 **끄지 말고** 그 신호를 보내세요.', 'PID 는 PID 파일에서 읽으면 됩니다(`ps aux` 로 확인해 봐도 됩니다). 신호 이름 목록은 `kill -l` 로 볼 수 있고, 터미널이 끊겼다는 뜻에서 이름이 온 신호가 "다시 읽기"로 쓰입니다.', 'cat /srv/lab/worker.pid
kill -HUP $(cat /srv/lab/worker.pid)
sleep 1; cat /srv/lab/worker.log

# SIGHUP(1). 프로그램이 trap 으로 받아 설정을 다시 읽는다. kill 에 신호를 주지 않으면 TERM(끝내기)이라 프로세스가 사라진다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; printf ''#!/bin/bash\\\\ntrap \\"echo reloaded $$ >> /srv/lab/worker.log\\" HUP\\\\necho started > /srv/lab/worker.log\\\\nwhile true; do sleep 1; done\\\\n'' > /srv/lab/worker.sh; setsid bash /srv/lab/worker.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/worker.pid; sleep 1"]', '["sh", "-c", "( grep -qx \\"reloaded $(cat /srv/lab/worker.pid)\\" /srv/lab/worker.log ) && ( pgrep -f \\"[w]orker.sh\\" >/dev/null )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "설정을 다시 읽었다", "cmd": ["sh", "-c", "grep -qx \\"reloaded $(cat /srv/lab/worker.pid)\\" /srv/lab/worker.log"]}, {"label": "프로세스는 계속 돌고 있다", "cmd": ["sh", "-c", "pgrep -f \\"[w]orker.sh\\" >/dev/null"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 4, '끝나지 않는 프로세스 끝내기', '`/srv/lab/stubborn.sh` 가 백그라운드에서 돌고 있는데, `kill PID` 로 보내는 기본 신호를 **무시**하도록 만들어져 있습니다(PID 는 `/srv/lab/stubborn.pid`). 직접 `kill` 을 보내 안 끝나는 것을 확인한 뒤, 이 프로세스를 **끝내세요**.', '기본 신호는 프로그램이 무시할 수 있지만, 프로그램이 막을 수 없는 신호가 있습니다. 마지막 수단으로만 씁니다.', 'P=$(cat /srv/lab/stubborn.pid)
kill $P; sleep 1; ps -p $P   # 아직 있다
kill -9 $P
sleep 1; ps -p $P || echo gone

# TERM(15)은 trap 으로 무시할 수 있고 KILL(9)은 막을 수 없다. KILL 은 정리(파일 닫기, 임시 파일 삭제)할 기회를 주지 않으므로 TERM 을 먼저 보낸다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; printf ''#!/bin/bash\\\\ntrap \\"\\" TERM\\\\nwhile true; do sleep 1; done\\\\n'' > /srv/lab/stubborn.sh; nohup bash /srv/lab/stubborn.sh >/dev/null 2>&1 & echo $! > /srv/lab/stubborn.pid; sleep 1"]', '["sh", "-c", "( ! pgrep -f \\"[s]tubborn.sh\\" >/dev/null )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "프로세스가 끝났다", "cmd": ["sh", "-c", "! pgrep -f \\"[s]tubborn.sh\\" >/dev/null"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 5, '오늘 날짜를 붙인 백업', '`/srv/lab/data` 폴더를 tar.gz 로 묶어 `/tmp/backup-오늘날짜.tar.gz` 로 저장하세요. 날짜는 **20260131** 처럼 연월일 8자리이고, 손으로 적지 말고 `date` 명령으로 넣으세요(매일 도는 백업 스크립트에 그대로 쓸 수 있게).', '`date` 는 `+` 뒤에 서식을 받습니다(연 `%Y`, 월 `%m`, 일 `%d`). 명령의 결과를 파일 이름 안에 넣는 방법은 `$( )` 입니다.', 'tar czf /tmp/backup-$(date +%Y%m%d).tar.gz -C /srv/lab data
ls /tmp/backup-*
tar tzf /tmp/backup-$(date +%Y%m%d).tar.gz

# $(date +%Y%m%d) 가 먼저 오늘 날짜로 바뀐 뒤 tar 가 실행된다. -C 로 폴더를 옮겨 묶으면 압축 안의 경로가 data/... 로 짧아진다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; mkdir -p /srv/lab/data && seq 1 100 > /srv/lab/data/orders.csv && echo ok > /srv/lab/data/status.txt"]', '["sh", "-c", "( [ -s /tmp/backup-$(date +%Y%m%d).tar.gz ] ) && ( tar tzf /tmp/backup-$(date +%Y%m%d).tar.gz 2>/dev/null | grep -q \\"data/orders.csv\\" )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "오늘 날짜 이름의 백업이 있다", "cmd": ["sh", "-c", "[ -s /tmp/backup-$(date +%Y%m%d).tar.gz ]"]}, {"label": "data 폴더의 파일이 들어 있다", "cmd": ["sh", "-c", "tar tzf /tmp/backup-$(date +%Y%m%d).tar.gz 2>/dev/null | grep -q \\"data/orders.csv\\""]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 6, '날짜 계산하기', '30일이 지난 로그를 지우기 전에 기준 날짜를 확인하려고 합니다. **오늘로부터 30일 전** 날짜를 `2026-01-31` 같은 모양(YYYY-MM-DD)으로 `/tmp/cutoff.txt` 에 저장하세요. 달력을 세지 말고 `date` 로 계산하세요.', 'GNU `date` 는 `-d` 옵션으로 "언제"를 글로 받을 수 있습니다(예: 어제, 며칠 뒤). 서식은 5번처럼 `+` 로 줍니다.', 'date -d ''30 days ago'' +%F > /tmp/cutoff.txt
cat /tmp/cutoff.txt

# %F 는 %Y-%m-%d 와 같다. -d ''yesterday'', -d ''2026-11-24 +3 days'' 처럼 기준 날짜를 주고 더하고 뺄 수도 있다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab"]', '["sh", "-c", "( [ -s /tmp/cutoff.txt ] ) && ( grep -qx \\"$(date -d \\"30 days ago\\" +%F)\\" /tmp/cutoff.txt )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "날짜를 저장했다", "cmd": ["sh", "-c", "[ -s /tmp/cutoff.txt ]"]}, {"label": "30일 전 날짜다", "cmd": ["sh", "-c", "grep -qx \\"$(date -d \\"30 days ago\\" +%F)\\" /tmp/cutoff.txt"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 7, '중괄호로 폴더 여러 개 만들기', '새 서버마다 배포 환경 `dev`, `stg`, `prod` 별로 `logs`, `conf` 폴더를 만들어야 합니다. `/srv/proj/dev/logs`, `/srv/proj/dev/conf`, … `/srv/proj/prod/conf` 까지 **6개 폴더를 명령 한 줄로** 만드는 스크립트 `/tmp/mkenv.sh` 를 만들고 실행하세요.

채점은 `/srv/proj` 를 지운 뒤 `bash /tmp/mkenv.sh` 로 다시 만들어 봅니다.', '쉘은 `{a,b}` 를 a 와 b 두 단어로 펼칩니다. 한 경로 안에 두 번 써도 되고, 부모 폴더까지 만드는 `mkdir` 옵션이 필요합니다.', 'cat > /tmp/mkenv.sh <<''EOF''
mkdir -p /srv/proj/{dev,stg,prod}/{logs,conf}
EOF
bash /tmp/mkenv.sh
find /srv/proj -type d | sort

# 중괄호 확장은 쉘이 명령을 실행하기 전에 3×2 = 6 개 경로로 펼친다. echo /srv/proj/{dev,stg,prod}/{logs,conf} 로 먼저 확인해 볼 수 있다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab"]', '["sh", "-c", "( [ -s /tmp/mkenv.sh ] ) && ( sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/mkenv.sh > /tmp/mkenv.sh.j 2>/dev/null; [ \\"$(grep -v ''^[[:space:]]*#'' /tmp/mkenv.sh.j | grep -cv ''^[[:space:]]*$'')\\" -eq 1 ] ) && ( sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/mkenv.sh > /tmp/mkenv.sh.j 2>/dev/null; grep -v ''^[[:space:]]*#'' /tmp/mkenv.sh.j | grep -q \\"{.*,.*}\\" ) && ( rm -rf /srv/proj; bash /tmp/mkenv.sh >/dev/null 2>&1; for e in dev stg prod; do for d in logs conf; do [ -d /srv/proj/$e/$d ] || exit 1; done; done )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "스크립트가 있다", "cmd": ["sh", "-c", "[ -s /tmp/mkenv.sh ]"]}, {"label": "주석이 아닌 명령이 한 줄이다", "cmd": ["sh", "-c", "sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/mkenv.sh > /tmp/mkenv.sh.j 2>/dev/null; [ \\"$(grep -v ''^[[:space:]]*#'' /tmp/mkenv.sh.j | grep -cv ''^[[:space:]]*$'')\\" -eq 1 ]"]}, {"label": "중괄호 확장을 쓴다", "cmd": ["sh", "-c", "sed -e '':a'' -e ''/\\\\\\\\$/N; s/\\\\\\\\\\\\n[[:space:]]*//; ta'' /tmp/mkenv.sh > /tmp/mkenv.sh.j 2>/dev/null; grep -v ''^[[:space:]]*#'' /tmp/mkenv.sh.j | grep -q \\"{.*,.*}\\""]}, {"label": "실행하면 6개 폴더가 모두 생긴다", "cmd": ["sh", "-c", "rm -rf /srv/proj; bash /tmp/mkenv.sh >/dev/null 2>&1; for e in dev stg prod; do for d in logs conf; do [ -d /srv/proj/$e/$d ] || exit 1; done; done"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 8, '동시에 돌리고 모두 기다리기', '`/srv/lab/fetch.sh 이름` 은 3초 걸리는 작업입니다(끝나면 `/srv/lab/fetch.log` 에 한 줄). 이름 `a`, `b`, `c` 세 개를 차례로 돌리면 9초가 걸립니다.

`/tmp/fetch_all.sh` 를 만드세요. 세 작업을 **동시에** 돌리고, **셋 다 끝난 뒤에** 마지막 줄로 `all done` 을 출력해야 합니다.

채점은 스크립트를 실행해 5초 안에 끝나는지, 끝났을 때 로그가 세 줄인지 봅니다.', '명령 뒤의 `&` 는 백그라운드로 돌립니다. 그런데 그대로 끝내면 작업이 끝나기 전에 `all done` 이 먼저 나옵니다. 백그라운드 작업을 기다리는 쉘 내장 명령을 찾아보세요.', 'cat > /tmp/fetch_all.sh <<''EOF''
for n in a b c; do
  /srv/lab/fetch.sh "$n" &
done
wait
echo "all done"
EOF
time bash /tmp/fetch_all.sh
cat /srv/lab/fetch.log

# & 로 세 개를 동시에 띄우고 wait 로 모두 끝날 때까지 기다린다(약 3초). wait 를 빼면 all done 이 바로 나오고 작업은 뒤에서 계속 돈다', '["sh", "-c", "pkill -f ''^(/bin/|/usr/bin/)?bash /srv/lab/'' 2>/dev/null; rm -rf /srv/lab /srv/proj /tmp/*.txt /tmp/*.sh /tmp/*.tar.gz; mkdir -p /srv/lab; printf ''#!/bin/bash\\\\nsleep 3\\\\necho \\"$1 done\\" >> /srv/lab/fetch.log\\\\n'' > /srv/lab/fetch.sh && chmod +x /srv/lab/fetch.sh"]', '["sh", "-c", "( [ -s /tmp/fetch_all.sh ] ) && ( : > /srv/lab/fetch.log; s=$(date +%s); bash /tmp/fetch_all.sh > /tmp/.fetch_out 2>/dev/null < /dev/null; e=$(date +%s); [ $((e - s)) -le 5 ] && [ \\"$(tail -n 1 /tmp/.fetch_out)\\" = \\"all done\\" ] && [ \\"$(wc -l < /srv/lab/fetch.log)\\" -eq 3 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "스크립트가 있다", "cmd": ["sh", "-c", "[ -s /tmp/fetch_all.sh ]"]}, {"label": "동시에 돌고 셋 다 끝난 뒤 all done 을 출력한다", "cmd": ["sh", "-c", ": > /srv/lab/fetch.log; s=$(date +%s); bash /tmp/fetch_all.sh > /tmp/.fetch_out 2>/dev/null < /dev/null; e=$(date +%s); [ $((e - s)) -le 5 ] && [ \\"$(tail -n 1 /tmp/.fetch_out)\\" = \\"all done\\" ] && [ \\"$(wc -l < /srv/lab/fetch.log)\\" -eq 3 ]"]}]', '[{"title": "ln(1)", "url": "https://man7.org/linux/man-pages/man1/ln.1.html"}, {"title": "signal(7)", "url": "https://man7.org/linux/man-pages/man7/signal.7.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 9, '원본을 지우면', '`app.conf` 에 하드 링크 `hard.conf` 와 심볼릭 링크 `soft.conf` 를 만든 뒤 `rm app.conf` 를 했습니다. 맞는 설명은?', '1·2번 실습에서 inode 와 "깨진 링크"가 무엇이었는지 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["hard.conf 는 내용이 그대로 읽히고, soft.conf 는 깨져서 읽을 수 없다", "둘 다 내용이 그대로 읽힌다", "둘 다 깨져서 읽을 수 없다", "soft.conf 는 읽히고, hard.conf 는 깨진다"]', 0, '하드 링크는 같은 inode 에 붙은 또 하나의 이름이라, 이름 하나(app.conf)를 지워도 링크 수만 줄고 내용은 남습니다. 심볼릭 링크는 "app.conf 라는 이름"을 가리키는 작은 파일이라, 그 이름이 사라지면 깨집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 10, '설정 다시 읽기 신호', 'nginx 마스터 프로세스를 끄지 않고 설정을 다시 읽게 하려고 합니다. 빈칸을 채우세요.', '3번 실습에서 보낸 신호입니다.', NULL, NULL, '[]', 'fill', '["HUP", "KILL", "STOP", "INT", "TERM"]', NULL, 'HUP(1)을 받은 nginx 마스터는 설정을 다시 읽고 새 워커로 바꿉니다(`nginx -s reload` 와 같다). TERM·INT 는 끝내기, KILL 은 강제 종료, STOP 은 일시 정지입니다.', '[0]', 'kill -{0} $(cat /run/nginx.pid)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 641, 11, '멈추지 않는 프로세스 정리 순서', '응답이 없는 프로세스를 정리하려고 합니다. 정리할 기회를 먼저 주는 순서로 놓으세요.', '막을 수 없는 신호는 언제 써야 할까요?', NULL, NULL, '[]', 'order', '["kill -9 PID 로 강제로 끝낸다", "pgrep 이나 ps 로 PID 를 찾는다", "kill PID 로 TERM 을 보내고 몇 초 기다린다", "ps -p PID 로 아직 남아 있는지 확인한다"]', NULL, 'PID 를 찾고, 먼저 TERM 을 보내 프로그램이 스스로 정리하고 끝날 기회를 줍니다. 기다린 뒤에도 남아 있을 때만 KILL(9)로 끝냅니다. KILL 은 정리 없이 바로 끝나서 임시 파일·잠금 파일이 남을 수 있습니다.', '[1, 2, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 641 AND order_index = 11);
