import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 678: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습. ls -l 칸 읽기·ps 경과 시간·정지/재개 신호·사용자별 프로세스 정리·stat 서식을 직접 해 본다.
# 주의: 이 주제들(특히 STOP/CONT·pkill -u)은 단원 51 퀴즈(127/129/259/260)에서 가르치지 않는다. 그래서 설명·힌트·해설에서 개념을 처음 소개한다. 단원 주제의 직접 짝이라기보다 파일·프로세스 다루기의 손연습 보강이다.
# 비교한 기존 세트(리눅스 터미널 전체 + 형제 파일 640~687): 2·3·16·27·516(du/df/top), 21·65·652(umask), 44·347(mtime), 517·681(namei·폴더 x 권한), 338(cp -a), 543(스티키·ACL),
#   641(kill HUP/9), 642(좀비·nice), 644(server info), 650·661(권한 문자열·chown), 652(proc environ), 680(/proc/PID/stat), 658(world-writable), 669(find 링크).
# 새 각도: 1) ls -l 칸(크기·날짜·소유자)만 읽고 답하기  2) ps 경과 시간으로 가장 오래 돈 프로세스  3) STOP/CONT 일시 정지·재개  4) pkill -u 로 한 사용자의 프로세스만 정리  5) stat -c 서식으로 한 줄 점검 기록.
# 학습자는 root (etude-linux, Ubuntu 22.04). 다른 사용자 시험은 nobody + runuser. pgrep/pkill -f 패턴은 ^ 로 고정해 자기 명령줄과 맞지 않게 한다.

CLEAN = ("pkill -9 -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -9 -f '^sleep 7[12]' 2>/dev/null; "
         "id batchuser >/dev/null 2>&1 && pkill -9 -u batchuser 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/.*.out; mkdir -p /srv/lab; chmod 755 /srv/lab")

SITE = CLEAN + ("; mkdir /srv/lab/site && cd /srv/lab/site && "
                "head -c 700 /dev/zero > m-config.ini && head -c 48000 /dev/zero > zz-dump.bin && head -c 120 /dev/zero > a-notes.txt && head -c 9000 /dev/zero > k-cache.dat && head -c 3100 /dev/zero > b-backup.tar && "
                "touch -d '2026-03-02 09:00' a-notes.txt && touch -d '2026-01-10 18:30' zz-dump.bin && touch -d '2026-11-20 07:45' m-config.ini && touch -d '2026-05-05 12:00' k-cache.dat && touch -d '2026-08-15 23:10' b-backup.tar && "
                "chown nobody k-cache.dat")

OLD = CLEAN + ("; setsid sleep 7102 </dev/null >/dev/null 2>&1 & sleep 1; setsid sleep 7101 </dev/null >/dev/null 2>&1 & sleep 1; "
               "setsid sleep 7103 </dev/null >/dev/null 2>&1 & sleep 1")

TICK = CLEAN + ("; printf '#!/bin/bash\\nwhile true; do echo t >> \"$1\"; sleep 0.2; done\\n' > /srv/lab/ticker.sh"
                "; setsid bash /srv/lab/ticker.sh /srv/lab/a.count </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/a.pid"
                "; setsid bash /srv/lab/ticker.sh /srv/lab/b.count </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/b.pid"
                "; sleep 1; kill -STOP $(cat /srv/lab/b.pid); cp /srv/lab/a.pid /srv/lab/a.orig; cp /srv/lab/b.pid /srv/lab/b.orig")


USERS = CLEAN + ("; id batchuser >/dev/null 2>&1 || useradd -m -s /bin/sh batchuser"
                 "; setsid runuser -u batchuser -- sleep 7201 </dev/null >/dev/null 2>&1 &"
                 " setsid runuser -u batchuser -- sleep 7202 </dev/null >/dev/null 2>&1 &"
                 " setsid runuser -u batchuser -- sleep 7203 </dev/null >/dev/null 2>&1 &"
                 " setsid sleep 7204 </dev/null >/dev/null 2>&1 &"
                 " setsid runuser -u nobody -- sleep 7205 </dev/null >/dev/null 2>&1 &"
                 " sleep 1")



STATF = SITE + "; chmod 640 /srv/lab/site/k-cache.dat"

b = SetBuilder(678, '한 줄씩 손연습 1: ls -l 읽기, 가장 오래 돈 프로세스, 멈췄다 재개, 사용자별 정리, stat 한 줄',
               '앞 단원에서 한 줄씩 읽어 본 파일·권한·프로세스 명령을 터미널에서 직접 해 봅니다. ls -l 의 크기·날짜·소유자 칸만 읽고 답하고, ps 의 경과 시간으로 가장 오래 돈 프로세스를 찾고, 프로세스를 끄지 않고 멈췄다 다시 돌리고, 한 사용자의 프로세스만 정리하고, stat 으로 필요한 칸만 한 줄로 뽑습니다.',
               'linux', '리눅스', 51, 27, '🧰',
               [{"title": "ls(1)", "url": "https://man7.org/linux/man-pages/man1/ls.1.html"},
                {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "stat(1)", "url": "https://man7.org/linux/man-pages/man1/stat.1.html"}], 2)

# 1
b.nt('ls -l 의 칸을 읽고 답하기',
     '`/srv/lab/site` 폴더의 파일을 `ls -l` 로 살펴보고 세 가지를 각각 파일에 이름만 적으세요. (경로 없이 파일 이름 하나씩)\n\n- 크기가 **가장 큰** 파일 → `/tmp/biggest.txt`\n- 수정 시각이 **가장 최근인** 파일 → `/tmp/newest.txt`\n- 소유자가 `root` 가 **아닌** 파일 → `/tmp/foreign.txt`',
     '`ls -l` 한 줄이 어떤 칸들로 이뤄졌는지 `man ls` 에서 확인해 보세요. 눈으로 비교해도 되고, `ls` 에 정렬을 바꾸는 옵션이 있습니다.',
     "cd /srv/lab/site\nls -l\nls -lS | sed -n 2p     # 크기순\nls -lt | sed -n 2p     # 최근 수정순\necho zz-dump.bin > /tmp/biggest.txt\necho m-config.ini > /tmp/newest.txt\necho k-cache.dat > /tmp/foreign.txt\n\n# 다섯째 칸이 크기(바이트), 셋째 칸이 소유자, 날짜는 수정 시각. ls 는 기본이 이름순이라 첫 줄이 가장 큰 파일은 아니다",
     SITE, [chk('가장 큰 파일을 적었다', 'n=$(find /srv/lab/site -type f -printf "%s %f\\n" | sort -rn | head -1 | cut -d" " -f2); [ "$(tr -d " \\r\\n" < /tmp/biggest.txt 2>/dev/null | sed "s#.*/##")" = "$n" ]'),
            chk('가장 최근에 바뀐 파일을 적었다', 'n=$(find /srv/lab/site -type f -printf "%T@ %f\\n" | sort -rn | head -1 | cut -d" " -f2); [ "$(tr -d " \\r\\n" < /tmp/newest.txt 2>/dev/null | sed "s#.*/##")" = "$n" ]'),
            chk('주인이 다른 파일을 적었다', 'n=$(find /srv/lab/site -type f ! -user root -printf "%f\\n"); [ -n "$n" ] && [ "$(tr -d " \\r\\n" < /tmp/foreign.txt 2>/dev/null | sed "s#.*/##")" = "$n" ]')])
# 2
b.nt('가장 오래 돌고 있는 프로세스',
     '서버에 `sleep` 프로세스가 세 개(`sleep 7101`, `sleep 7102`, `sleep 7103`) 돌고 있습니다. 시작한 시각이 다릅니다. 그중 **가장 먼저 시작해서 가장 오래 돌고 있는** 프로세스의 PID 를 `/tmp/oldest.txt` 에 저장하세요. (PID 숫자만, 프로세스는 끄지 마세요)',
     '`ps` 에 출력 칸을 직접 고르는 옵션이 있고, 그중에 시작 이후 지난 시간을 보여 주는 칸이 있습니다(`man ps` 의 STANDARD FORMAT SPECIFIERS). 이름에 든 숫자는 시작 순서와 관계가 없습니다.',
     "ps -eo pid,etime,cmd | grep '[s]leep 71'\npgrep -o -f '^sleep 71' > /tmp/oldest.txt\ncat /tmp/oldest.txt\n\n# etime(경과 시간)이 가장 긴 줄이 가장 먼저 시작한 프로세스. pgrep -o 는 가장 오래된 것만 골라 준다",
     OLD, [chk('프로세스 세 개가 그대로 돌고 있다', '[ "$(pgrep -c -f "^sleep 71")" = 3 ]'),
           chk('가장 오래된 프로세스의 PID 를 저장했다', 'o=$(pgrep -o -f "^sleep 71"); [ -n "$o" ] && [ "$(tr -d " \\r\\n" < /tmp/oldest.txt 2>/dev/null)" = "$o" ]')])
# 3
b.nt('끄지 않고 멈췄다 다시 돌리기',
     '백그라운드에 카운터 작업 두 개가 있습니다. PID 는 `/srv/lab/a.pid`, `/srv/lab/b.pid` 에 적혀 있습니다.\n\n프로세스에 신호를 보내면 끝내지 않고 **일시 정지**시켰다가 **이어서 실행**시킬 수도 있습니다. 멈춘 프로세스는 `ps` 의 STAT 칸에 `T` 로 보입니다. (처음에 적힌 그 프로세스여야 합니다. 죽이고 새로 띄우면 안 됩니다)\n\n- **a**: 지금 돌고 있습니다. 디스크 점검 동안 **잠시 멈추세요** (끝내면 안 됩니다. 나중에 이어서 해야 합니다)\n- **b**: 누군가 멈춰 둔 상태입니다. 다시 **돌게 하세요**',
     '`kill` 은 이름과 달리 "신호 보내기" 명령이라 끝내기 말고도 쓸 수 있습니다. `kill -l` 로 신호 목록을 보고, `ps` 의 STAT 칸으로 상태를 확인해 보세요.',
     "ps -o pid,stat,cmd -p $(cat /srv/lab/a.pid),$(cat /srv/lab/b.pid)   # b 는 T(멈춤)\nkill -STOP $(cat /srv/lab/a.pid)\nkill -CONT $(cat /srv/lab/b.pid)\nps -o pid,stat,cmd -p $(cat /srv/lab/a.pid),$(cat /srv/lab/b.pid)\n\n# STOP 은 막을 수 없는 일시 정지, CONT 는 이어서 실행. STAT 의 T 가 멈춘 상태다. kill -9 와 달리 프로세스는 그대로 남는다",
     TICK, [chk('a 가 멈춰 있다(살아 있다)', 'p=$(cat /srv/lab/a.orig); kill -0 $p 2>/dev/null && ps -o stat= -p $p | grep -q "^T"'),
            chk('b 가 다시 돌고 있다', 'p=$(cat /srv/lab/b.orig); kill -0 $p 2>/dev/null && ! ps -o stat= -p $p | grep -q "^T" && n1=$(wc -l < /srv/lab/b.count) && sleep 1 && n2=$(wc -l < /srv/lab/b.count) && [ "$n2" -gt "$n1" ]')])
# 4
b.nt('한 사용자의 프로세스만 정리하기',
     '`batchuser` 계정이 시작한 배치 작업(`sleep` 7201~7203)이 멈추지 않고 남아 있습니다. 같은 서버에는 다른 계정(root, nobody)이 돌리는 `sleep` 도 있습니다. **`batchuser` 의 프로세스만** 모두 끝내세요. 다른 사람의 프로세스와 `batchuser` 계정 자체는 그대로 둡니다.',
     '프로세스 이름으로 찾으면 남의 것까지 끝납니다. `pgrep` 과 `pkill` 에는 소유한 사용자로 고르는 옵션이 있습니다. 먼저 `pgrep` 으로 대상을 확인해 보세요.',
     "pgrep -u batchuser -a\npkill -u batchuser\nsleep 1; pgrep -u batchuser -a\nps -eo user,pid,cmd | grep '[s]leep 72'\n\n# -u 는 프로세스 소유자로 고른다. pkill sleep 은 이름이 같은 root·nobody 것까지 끝낸다. 지우기 전에 pgrep 으로 같은 조건을 먼저 확인하는 습관을 들이자",
     USERS, [chk('batchuser 의 프로세스가 없다', 'for i in 1 2 3 4 5; do pgrep -u batchuser . >/dev/null || break; sleep 0.2; done; ! pgrep -u batchuser . >/dev/null && id batchuser >/dev/null 2>&1'),
             chk('다른 사용자의 프로세스는 그대로다', 'pgrep -u root -f "^sleep 7204" >/dev/null && pgrep -u nobody -f "^sleep 7205" >/dev/null')])
# 6
b.nt('stat 으로 파일 정보 한 줄 만들기',
     '`/srv/lab/site/k-cache.dat` 에 대한 점검 기록을 `/tmp/fileinfo.txt` 에 **한 줄**로 남기세요. 공백으로 구분한 네 칸이고 순서는 **이름, 크기(바이트), 권한(숫자 모양), 소유자 이름** 입니다. (예: `a.txt 10 644 root` 모양. 이름은 경로 없이 파일 이름만)\n\n`ls -l` 을 읽고 손으로 옮겨 적기보다, 필요한 칸만 골라 찍어 주는 명령을 쓰면 틀릴 일이 없습니다.',
     '`stat` 은 파일 하나의 정보를 자세히 보여 주고, 원하는 칸만 서식으로 골라 찍는 옵션이 있습니다(`man stat` 의 FORMAT 부분). 권한을 숫자로 찍는 서식이 따로 있습니다.',
     "cd /srv/lab/site\nstat -c '%n %s %a %U' k-cache.dat > /tmp/fileinfo.txt\ncat /tmp/fileinfo.txt\n\n# %n 이름, %s 크기, %a 8진 권한, %U 소유자. 서식을 바꾸면 날짜(%y)·그룹(%G)·inode(%i)도 한 줄로 뽑을 수 있어 점검 스크립트에 쓰기 좋다",
     STATF, [chk('한 줄이다', '[ "$(grep -c . /tmp/fileinfo.txt 2>/dev/null)" = 1 ]'),
             chk('이름·크기·권한·소유자가 맞다', 'f=/srv/lab/site/k-cache.dat; [ "$(sed "s#^.*/##" /tmp/fileinfo.txt | tr -s " \\t" "  " | sed "s/ *$//")" = "$(stat -c "%n %s %a %U" $f | sed "s#^.*/##")" ]')])
# 7
b.choice('경과 시간 칸 읽기', '`ps -eo pid,etime,cmd` 로 보니 어떤 프로세스의 경과 시간(ELAPSED)이 `02-03:04:05` 로 나옵니다. 올바른 해석은?', '2번 실습에서 가장 오래 돈 프로세스를 고를 때 본 칸입니다. 하이픈 앞뒤가 무엇인지 생각해 보세요.',
         ['시작한 지 2일 3시간 4분 5초가 지났다', '시작한 지 2시간 3분 4초 5가 지났다', '2분 3초 뒤에 끝날 예정이다', '지금까지 CPU 를 2일 3시간 쓴 것이다'], 0,
         '경과 시간은 `[[일-]시:]분:초` 모양입니다. 하이픈 앞이 일 수이고, 이 칸은 프로세스가 시작한 뒤 흐른 실제 시간입니다. CPU 를 쓴 시간은 `time` 칸이고, 끝날 시각을 알려 주는 칸은 없습니다.')
# 8
b.fill('멈춘 프로세스 이어서 돌리기', '`ps` 의 STAT 칸이 `T` 인, 멈춰 있는 작업을 끝내지 않고 이어서 돌리려고 합니다. 빈칸을 채우세요.', '3번 실습에서 b 를 다시 돌게 한 신호입니다.',
       'kill -{0} 4321', ['CONT', 'STOP', 'TERM', 'HUP', 'KILL'], [0],
       'CONT 는 멈춘 프로세스를 이어서 실행시킵니다. STOP 은 멈추기, TERM·KILL 은 끝내기, HUP 은 보통 설정을 다시 읽는 신호입니다. 쉘에서 Ctrl+Z 로 멈춘 작업을 `fg` 나 `bg` 로 이어 가는 것과 같은 일입니다.')
# 9
b.order('배치 작업을 잠시 멈추고 점검한 뒤 이어 가기', '디스크 점검 동안 돌고 있는 배치 작업 하나를 **끝내지 않고** 잠시 멈췄다가 이어 가려고 합니다. 대상을 찾는 것부터 시작해, 멈추고, 점검하고, 이어 가고, 마지막으로 상태를 확인하는 순서로 놓으세요.', '끝내지 않고 이어 갈 작업이라면, 어떤 순서로 해야 점검이 안전하고 결과를 확인할 수 있을까요?',
        ['ps 로 STAT 칸을 보고 다시 돌고 있는지 확인한다', '디스크 점검 작업을 한다', '멈출 작업의 PID 를 찾는다', 'kill -CONT 로 이어서 돌린다', 'kill -STOP 으로 멈춘다'], [2, 4, 1, 3, 0],
        '먼저 PID 를 찾고, STOP 으로 멈춥니다(끝내지 않아 메모리 상태가 그대로 남습니다). 점검을 마친 뒤 CONT 로 이어 돌리고, 마지막에 `ps` 의 STAT 칸이 `T` 에서 바뀌었는지 확인합니다. 멈춰 둔 채 잊으면 그 작업은 계속 멈춰 있으니 재개와 확인까지 한 묶음입니다.')

if __name__ == '__main__':
    preview(b)
