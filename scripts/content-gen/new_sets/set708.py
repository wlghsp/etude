import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 708: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습 6. 퀴즈로만 본 cp·mv·rm·cat·파이프·프로세스를
#   "덮어쓰기·옮기기가 실제로 부르는 사고" 쪽에서 직접 해 본다(열린 파일, 제자리 덮어쓰기, 실행 중인 파일, 반쯤 쓴 파일, 파이프 버퍼, 내용 비교).
# 비교한 기존 세트: 리눅스 terminal 전체(DB) + 형제 파일 641~717 의 제목(퀴즈 포함), 같은 단원 짝 실습 644·650·661·678·688.
#  - 1 mv 로 치운 로그에 계속 쓰는 프로세스: 516·643·650(쓰는 중인 로그를 truncate 로 비움)·546(logrotate copytruncate)·700(회전돼도 읽는 쪽 tail -F)·641:3(HUP 로 설정 다시 읽기)와 달리
#       "이름만 바꿔 보관(inode 유지) → 그 뒤에 신호로 다시 열게 하기"의 순서와 열린 파일이 inode 를 따라간다는 점을 다룬다. 신호를 먼저 보내면 실패한다.
#  - 2 정렬 결과를 같은 파일에 되돌려 쓰기: 15·49·150·480(sort 로 새 출력)·691(cp -al 스냅샷 뒤 mv 로 바꿔치기)와 달리 "> 가 먼저 비운다"는 사고와
#       하드 링크·모드·그룹을 지켜야 하는 제약(바꿔치기하면 링크가 끊긴다)을 둔다. sed -i 처럼 새 파일로 바꾸는 방법은 막힌다.
#  - 3 폴더 뼈대만 복제: 1·2(mkdir -p 한두 개)·338(cp -a)·347(-exec cp)·676(tar)·688:4(cp -r 중첩)와 달리 빈 폴더·숨김 폴더·공백 이름을 포함한 "폴더만" 복제 스크립트(다른 트리로 재채점).
#  - 4 파이프 버퍼: 259(tail -f 따라가기)·15(grep)·34(파이프)·677(PIPESTATUS)와 달리 grep 이 파일로 쓸 때 모아 둔다는 점과 줄 단위 출력 방법(--line-buffered 등)을 고른다. 검색 결과: line-buffered·stdbuf·fflush 는 어느 세트에도 없음.
#  - 5 돌고 있는 프로그램 파일 교체: 516·577(지운 파일을 쥔 프로세스)·338(cp -a)·691(mv 바꿔치기 보기 문항)과 달리 "Text file busy"를 실제로 만나고 이름 바꿔치기·cp --remove-destination·install 등으로 피한다. 프로세스는 살려 둔다.
#  - 6 내용이 같은 파일 사본 목록: 15·49·661(줄 단위 중복)·338·643·661(sha256sum 으로 파일 하나 검증)과 달리 이름과 무관하게 내용(체크섬)으로 묶어 사본만 고르는 스크립트(크기만 같은 디코이, 공백 이름, 다른 트리로 재채점).
#  - 7 읽는 쪽이 반쯤 쓴 파일을 보지 않게: 648(덮어쓰기 전 번호 백업)·677(번호 회전)·690(멱등 설정 줄)과 달리 "새 내용을 옆에 완성한 뒤 한 번에 바꿔치기"를 읽는 프로세스를 돌리며 채점한다(1.5초 동안 반쯤 쓰인 상태가 보이면 실패).
#   (같은 라운드의 709·710·711 과도 비교: 709:2 같은 이름 프로세스 끄기·710:3 남의 PID 기다리기·711:2 묵은 그룹·711:5 쓸 수 있는 사용자 감사는 다루지 않는다.)
# 학습자는 root (etude-linux, Ubuntu 22.04). 프로세스는 setsid 로 띄우고 PID 는 setup 이 파일에 적어 둔다.

CLEAN = ("pkill -9 -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -9 -f '^/srv/lab/bin/' 2>/dev/null; pkill -9 -f '^tail ' 2>/dev/null; pkill -9 -f '^grep ' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.*.out; mkdir -p /srv/lab")

# 1: 로그를 열어 두고 1초마다 쓰는 앱. HUP 를 받으면 같은 이름을 다시 연다.
APPLOG = CLEAN + r"""; mkdir -p /srv/lab/log; cat > /srv/lab/app.sh <<'EOF'
#!/bin/bash
echo $$ > /srv/lab/app.pid
reopen() { exec >> /srv/lab/log/app.log; }
trap reopen HUP
reopen
i=0
while true; do
  i=$((i+1)); echo "tick $i"
  sleep 1 & wait $!
done
EOF
i=1; while [ $i -le 200 ]; do echo "old $i"; i=$((i+1)); done > /srv/lab/log/app.log
stat -c %i /srv/lab/log/app.log > /srv/lab/.ino0
setsid bash /srv/lab/app.sh </dev/null >/dev/null 2>&1 &
for t in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do grep -q '^tick 1$' /srv/lab/log/app.log && break; sleep 0.2; done
cp /srv/lab/app.pid /srv/lab/.pid0"""

# 2: 순서 없고 중복 있는 서버 목록. 하드 링크 hosts.live 가 있고 모드 640, 그룹 daemon.
LIST = CLEAN + r"""; mkdir -p /srv/lab/list && cd /srv/lab/list
for i in $(seq 1 40); do printf 'web-%02d.example.com\n' $(( (i*7) % 13 )); done > hosts.txt
for i in $(seq 1 15); do printf 'db-%d.example.com\n' $(( (i*5) % 6 )); done >> hosts.txt
chown root:daemon hosts.txt; chmod 640 hosts.txt; ln hosts.txt hosts.live
cp hosts.txt /var/tmp/.lab-hosts.orig"""

# 3: 템플릿 트리(빈 폴더·숨김 폴더·공백 이름·파일·심볼릭 링크)
TEMPLATE = CLEAN + r"""; cd /srv/lab && mkdir -p template/src/main/java template/src/test 'template/docs/api v2' template/.config/tool template/empty template/build/out
echo 'class App {}' > template/src/main/java/App.java; echo t > template/src/test/AppTest.java; echo d > 'template/docs/api v2/index.md'
echo c > template/.config/tool/settings; echo r > template/README; ln -s docs template/docs-link"""

# 4: 서비스 로그
LIVE = CLEAN + r"""; printf 'INFO boot\nERROR old-disk\nINFO ready\n' > /srv/lab/live.log"""

# 5: 돌고 있는 v1 (sleep 복사본)과 배포할 v2 (echo 복사본)
APPBIN = CLEAN + r"""; mkdir -p /srv/lab/bin /srv/lab/release; cp /bin/sleep /srv/lab/bin/app; cp /bin/echo /srv/lab/release/app-v2; chmod 755 /srv/lab/bin/app /srv/lab/release/app-v2
setsid /srv/lab/bin/app 3600 </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/app.pid; sleep 1"""

# 6: 사진 폴더 (사본·크기만 같은 파일·이름만 같은 파일·공백 이름)
PHOTOS = CLEAN + r"""; cd /srv/lab && mkdir -p photos/2025/trip 'photos/backup old' photos/misc && cd photos
printf 'sunrise-bytes-0001\n' > 2025/img1.jpg; cp 2025/img1.jpg 2025/trip/IMG_0001.jpg; cp 2025/img1.jpg 'backup old/img1 copy.jpg'
printf 'beach-bytes-0002\n' > 2025/beach.jpg; cp 2025/beach.jpg misc/old-beach.jpg
printf 'aaaaaaaaaaaaaaaaaa\n' > misc/same-size-1.jpg; printf 'aaaaaaaaaaaaaaaaab\n' > misc/same-size-2.jpg
printf 'different-1\n' > 2025/trip/notes.txt; printf 'different-2\n' > misc/notes.txt"""

# 7: 읽는 쪽이 계속 읽는 설정
CONFSET = CLEAN + r"""; mkdir -p /srv/lab/conf; for i in 1 2 3 4 5; do echo "old$i 0"; done > /srv/lab/conf/app.conf
cat > /srv/lab/gen.sh <<'EOF'
#!/bin/bash
t=$(date +%s%N)
echo "$t" > /srv/lab/.gen.last
for i in 1 2 3 4 5; do echo "new$i $t"; sleep 0.3; done
EOF
cat > /srv/lab/reader.sh <<'EOF'
#!/bin/bash
# 설정 파일을 쉬지 않고 읽는 프로그램. 줄 수가 5 가 아니면 bad 를 알린다.
while true; do
  n=$(wc -l < /srv/lab/conf/app.conf 2>/dev/null)
  [ "$n" = 5 ] || echo "bad ${n:-missing}"
  sleep 0.05
done
EOF"""

b = SetBuilder(708, '한 줄씩 손연습 4: 옮긴 로그에 쓰는 프로세스, 같은 파일로 되돌려 쓰는 정렬, 폴더 뼈대 복제, 파이프 버퍼, 실행 중인 파일 교체, 내용 같은 사본 찾기, 반쯤 쓴 파일 막기',
               '앞 단원에서 한 줄씩 읽어 본 cp·mv·rm·cat·파이프·프로세스가 실제로 사고를 내는 자리를 직접 만나 봅니다. mv 로 치워 둔 로그에 계속 쓰는 프로세스를 끄지 않고 새 파일로 갈아태우고, 정렬한 결과를 같은 파일에 안전하게 되돌려 쓰고, 폴더 구조만 복제하는 스크립트를 만들고, 파일로 보내면 쌓이지 않는 파이프를 고치고, 돌고 있는 프로그램 파일을 새 버전으로 바꾸고, 이름이 달라도 내용이 같은 파일을 찾고, 읽는 쪽이 반쯤 쓴 파일을 보지 않게 바꿔치기합니다.',
               'linux', '리눅스', 51, 90, '🛠️',
               [{"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "rename(2)", "url": "https://man7.org/linux/man-pages/man2/rename.2.html"},
                {"title": "execve(2) (ETXTBSY)", "url": "https://man7.org/linux/man-pages/man2/execve.2.html"},
                {"title": "GNU grep manual", "url": "https://www.gnu.org/software/grep/manual/grep.html"}], 708)

# 1
b.nt('mv 로 치운 로그에 계속 쓰는 프로세스를 끄지 않고 갈아태우기',
     '`/srv/lab/app.sh` 가 백그라운드에서 돌며 `/srv/lab/log/app.log` 에 1초마다 한 줄씩 씁니다(PID 는 `/srv/lab/app.pid`). 로그가 많이 쌓여 옛 내용을 보관하려고 합니다. 이 프로그램은 **로그 파일을 다시 열라는 신호**를 받으면 그 이름의 파일을 새로 열어 거기에 이어서 씁니다.\n\n프로세스를 **끄지 말고**, 지금의 `app.log` 를 **복사하지 않고 이름만 바꿔** `/srv/lab/log/app.log.1` 로 보관한 뒤 새 `app.log` 에 기록이 이어지게 하세요. 보관한 `app.log.1` 은 더 늘어나면 안 됩니다.',
     '열려 있는 파일은 이름이 아니라 파일 자체에 붙어 있습니다. 이름을 바꾼 일을 프로그램이 알 수 있는지, 알려 준다면 언제여야 하는지 생각해 보세요.',
     "kill -0 $(cat /srv/lab/app.pid) && echo alive\nmv /srv/lab/log/app.log /srv/lab/log/app.log.1\nkill -HUP $(cat /srv/lab/app.pid)\nsleep 2\nls -li /srv/lab/log\ntail -n 2 /srv/lab/log/app.log\n\n# 열린 파일은 inode 에 붙어 있어서 mv 로 이름이 바뀌어도 프로세스는 계속 app.log.1 에 쓴다. 이름을 바꾼 뒤 HUP 로 다시 열게 해야 새 app.log 에 쓴다. HUP 를 먼저 보내면 같은 파일을 다시 열 뿐이다",
     APPLOG, [chk('프로세스를 끄지 않고 그대로 돌고 있다', 'p=$(cat /srv/lab/app.pid 2>/dev/null); [ -n "$p" ] && [ "$p" = "$(cat /srv/lab/.pid0)" ] && kill -0 "$p" 2>/dev/null'),
              chk('옛 로그가 복사 없이 이름만 바뀌어 보관됐다', '[ "$(stat -c %i /srv/lab/log/app.log.1 2>/dev/null)" = "$(cat /srv/lab/.ino0)" ] && [ "$(head -n 1 /srv/lab/log/app.log.1)" = "old 1" ]'),
              chk('새 app.log 에 기록이 이어지고 보관본은 더 늘지 않는다',
                  'f=/srv/lab/log/app.log; [ -f $f ] && [ "$(stat -c %i $f)" != "$(cat /srv/lab/.ino0)" ] && a=$(wc -c < $f) && b=$(wc -c < $f.1) && sleep 2.2 && [ "$(wc -c < $f)" -gt "$a" ] && [ "$(wc -c < $f.1)" = "$b" ]')])
# 2
b.nt('정렬한 결과를 같은 파일에 되돌려 쓰기',
     '`/srv/lab/list/hosts.txt` 에는 서버 이름이 순서 없이, 중복도 섞여 들어 있습니다. 이 파일을 **이름순으로 정렬하고 중복을 없앤 내용**으로 바꾸세요(정렬은 `LC_ALL=C` 기준).\n\n이 파일은 `hosts.live` 라는 **하드 링크**로 다른 프로그램도 읽고 있습니다. 파일을 새로 만들어 이름을 바꿔치기하면 링크가 끊기니 안 되고, 권한과 그룹도 그대로여야 합니다.',
     '명령어 뒤 `> 파일` 에서 `>` 는 명령이 시작되기도 전에 그 파일을 비웁니다. 입력과 출력이 같은 파일이 되지 않게 하거나, 그런 경우를 위해 만들어 둔 출력 옵션을 찾아 보세요.',
     "LC_ALL=C sort -u /srv/lab/list/hosts.txt -o /srv/lab/list/hosts.txt\nls -li /srv/lab/list\ncat /srv/lab/list/hosts.live\n\n# sort -u hosts.txt > hosts.txt 는 sort 가 읽기 전에 파일이 비워져 빈 파일이 된다. -o 는 입력을 다 읽은 뒤에 같은 파일(inode)에 쓴다. 임시 파일에 만든 뒤 cat 임시 > hosts.txt 로 되돌려 써도 inode 가 유지된다(mv 는 새 inode 라 링크가 끊긴다)",
     LIST, [chk('정렬하고 중복을 없앤 내용이다', 'LC_ALL=C sort -u /var/tmp/.lab-hosts.orig > /tmp/.sorted.out; cmp -s /tmp/.sorted.out /srv/lab/list/hosts.txt; r=$?; rm -f /tmp/.sorted.out; [ $r -eq 0 ]'),
            chk('hosts.live 와 같은 파일(하드 링크)로 남아 있다', '[ "$(stat -c %i /srv/lab/list/hosts.txt)" = "$(stat -c %i /srv/lab/list/hosts.live)" ] && [ "$(stat -c %h /srv/lab/list/hosts.txt)" = 2 ]'),
            chk('권한과 그룹이 그대로다', '[ "$(stat -c "%a %G" /srv/lab/list/hosts.txt)" = "640 daemon" ]')])
# 3
b.nt('폴더 뼈대만 복제하는 스크립트',
     '새 프로젝트를 시작할 때마다 템플릿 폴더의 **폴더 구조만** 똑같이 만들고 싶습니다(파일은 복사하지 않습니다). `/tmp/skel.sh` 를 만드세요. `bash /tmp/skel.sh 원본폴더 새폴더` 로 실행하면, 원본 아래의 **모든 폴더**(빈 폴더, 이름이 점으로 시작하는 폴더, 이름에 공백이 있는 폴더 포함)가 새 폴더 아래에 같은 경로로 생기고, 파일과 심볼릭 링크는 하나도 없어야 합니다. 새 폴더는 아직 없을 수 있고, 그 상위 경로도 없을 수 있습니다. 원본 예는 `/srv/lab/template` 입니다.\n\n채점은 다른 폴더 트리로도 실행해 봅니다.',
     '폴더 목록만 뽑는 도구와, 목록의 각 줄마다 폴더를 만드는 방법을 이어 보세요. 이름에 공백이 있어도 한 덩어리로 넘어가야 합니다.',
     "cat > /tmp/skel.sh <<'EOF'\n#!/bin/bash\nsrc=$1; dst=$2\nmkdir -p \"$dst\"\n(cd \"$src\" && find . -type d -print0) | (cd \"$dst\" && xargs -0 mkdir -p)\nEOF\nbash /tmp/skel.sh /srv/lab/template /tmp/newproj\nfind /tmp/newproj | sort\n\n# find -type d 가 폴더만 뽑고, -print0 / xargs -0 는 공백이 든 이름을 안전하게 넘긴다. cd 로 기준을 옮기면 ./ 로 시작하는 상대 경로가 그대로 새 폴더 아래에 만들어진다",
     TEMPLATE, [chk('스크립트가 있다', '[ -s /tmp/skel.sh ]'),
                chk('원본의 폴더가 모두 같은 경로로 생기고 파일은 없다',
                    'rm -rf /srv/lab/out1; bash /tmp/skel.sh /srv/lab/template /srv/lab/out1 >/dev/null 2>&1 </dev/null; '
                    '(cd /srv/lab/template && find . -type d | LC_ALL=C sort) > /tmp/.a.out; (cd /srv/lab/out1 && find . -type d | LC_ALL=C sort) > /tmp/.b.out; '
                    '[ -s /tmp/.a.out ] && cmp -s /tmp/.a.out /tmp/.b.out && [ -z "$(find /srv/lab/out1 ! -type d)" ]; r=$?; rm -f /tmp/.a.out /tmp/.b.out; [ $r -eq 0 ]'),
                chk('다른 트리와 아직 없는 상위 경로에도 통한다',
                    't=$(date +%s%N); rm -rf /srv/lab/tpl2 /srv/lab/out2; mkdir -p "/srv/lab/tpl2/proj-$t/.cache/a b" "/srv/lab/tpl2/two words/x/y z" /srv/lab/tpl2/empty-$t; '
                    'echo f > "/srv/lab/tpl2/two words/file.txt"; ln -s empty-$t /srv/lab/tpl2/link-$t; '
                    'bash /tmp/skel.sh /srv/lab/tpl2 /srv/lab/out2/deep/er >/dev/null 2>&1 </dev/null; '
                    '(cd /srv/lab/tpl2 && find . -type d | LC_ALL=C sort) > /tmp/.a.out; (cd /srv/lab/out2/deep/er && find . -type d | LC_ALL=C sort) > /tmp/.b.out; '
                    '[ -s /tmp/.a.out ] && cmp -s /tmp/.a.out /tmp/.b.out && [ -z "$(find /srv/lab/out2/deep/er ! -type d)" ]; r=$?; rm -f /tmp/.a.out /tmp/.b.out; [ $r -eq 0 ]')])
# 4
b.nt('파일로 보내면 쌓이지 않는 파이프',
     '`/srv/lab/live.log` 에 서비스가 로그를 계속 덧붙입니다. 이 로그를 따라가며 `ERROR` 가 든 줄만 `/srv/lab/errors.log` 에 **바로바로** 이어 쓰는 스크립트 `/tmp/watch.sh` 를 만드세요(실행하면 계속 도는 스크립트입니다). 화면에서는 `tail -f` 뒤에 `grep` 을 붙이면 잘 나오는데, 같은 파이프의 끝을 파일로 돌리면 한참 동안 아무것도 쌓이지 않을 수 있습니다.\n\n채점은 스크립트를 띄운 뒤 새 `ERROR` 줄을 하나 덧붙이고, 2초 안에 `errors.log` 에 들어오는지 봅니다. `INFO` 줄은 들어오면 안 됩니다.',
     '출력이 화면이 아니라 파일이나 파이프로 향하면 많은 프로그램이 내용을 모아 두었다가 한꺼번에 씁니다. 줄 단위로 바로 내보내게 하는 방법이 있습니다.',
     "cat > /tmp/watch.sh <<'EOF'\n#!/bin/bash\ntail -F /srv/lab/live.log | grep --line-buffered ERROR >> /srv/lab/errors.log\nEOF\nbash /tmp/watch.sh &\nsleep 1; echo 'ERROR test' >> /srv/lab/live.log; sleep 1; cat /srv/lab/errors.log\nkill %1\n\n# grep 의 출력이 파일이면 버퍼(약 4KB)가 찰 때까지 안 쓴다. --line-buffered 는 줄마다 내보낸다(stdbuf -oL grep, sed -u, awk -W interactive 도 같은 효과. 이 시스템의 awk 는 fflush() 만으로는 입력 쪽 버퍼링 때문에 부족하다)",
     LIVE, [chk('스크립트가 있다', '[ -s /tmp/watch.sh ]'),
            chk('새 ERROR 줄이 2초 안에 errors.log 에 들어오고 INFO 는 들어오지 않는다',
                ': > /srv/lab/errors.log; setsid bash /tmp/watch.sh </dev/null >/dev/null 2>&1 & w=$!; sleep 1; '
                't=$(date +%s%N); echo "INFO fine-$t" >> /srv/lab/live.log; echo "ERROR disk-$t" >> /srv/lab/live.log; sleep 2; '
                'grep -q "ERROR disk-$t" /srv/lab/errors.log; r=$?; ! grep -q "fine-$t" /srv/lab/errors.log || r=1; kill -TERM -- -$w 2>/dev/null; kill -KILL -- -$w 2>/dev/null; [ $r -eq 0 ]')])
# 5
b.nt('돌고 있는 프로그램 파일을 새 버전으로 바꾸기',
     '`/srv/lab/bin/app` 은 지금 서비스로 돌고 있습니다(PID 는 `/srv/lab/app.pid`). 새 버전 `/srv/lab/release/app-v2` 를 같은 이름 `/srv/lab/bin/app` 으로 배포하려는데, 서비스는 **지금 끄지 않고** 나중의 점검 시간에 재시작하려 합니다.\n\n`/srv/lab/bin/app` 이 새 버전 내용이 되어 실행되고, 돌고 있는 프로세스는 그대로 살아 있어야 합니다. 배포 원본 `release/app-v2` 는 남겨 둡니다.',
     '돌고 있는 프로그램 파일의 내용을 그 자리에서 고쳐 쓰는 것은 운영체제가 막습니다. 내용을 고치는 대신, 그 이름이 새 파일을 가리키게 하는 방법을 찾아 보세요.',
     "cp /srv/lab/release/app-v2 /srv/lab/bin/app   # Text file busy\ncp /srv/lab/release/app-v2 /srv/lab/bin/app.new && mv /srv/lab/bin/app.new /srv/lab/bin/app\n/srv/lab/bin/app hello\nkill -0 $(cat /srv/lab/app.pid) && echo still-running\n\n# 실행 중인 파일에 쓰려 하면 Text file busy. 새 파일을 옆에 만들어 mv 로 이름을 바꿔치기하면 옛 프로세스는 옛 inode 로 계속 돌고, 새로 실행하는 것은 새 파일이다(cp --remove-destination, install 도 같은 효과). 프로세스를 먼저 죽이고 덮어쓰는 방법은 이 문제의 조건을 어긴다",
     APPBIN, [chk('/srv/lab/bin/app 이 새 버전 내용으로 실행된다', 'cmp -s /srv/lab/release/app-v2 /srv/lab/bin/app && [ -x /srv/lab/bin/app ] && [ "$(/srv/lab/bin/app new-ok 2>/dev/null)" = "new-ok" ]'),
              chk('돌고 있던 프로세스는 그대로 살아 있다', 'p=$(cat /srv/lab/app.pid); [ "$(awk "/^State:/ {print \\$2}" /proc/$p/status 2>/dev/null)" != "" ] && [ "$(awk "/^State:/ {print \\$2}" /proc/$p/status)" != Z ] && [ "$(tr "\\0" " " < /proc/$p/cmdline)" = "/srv/lab/bin/app 3600 " ]'),
              chk('배포 원본이 남아 있다', '[ -s /srv/lab/release/app-v2 ]')])
# 6
b.nt('이름이 달라도 내용이 같은 사본 목록',
     '`/srv/lab/photos` 폴더에 같은 사진이 여러 이름으로 흩어져 있습니다. 정리하기 전에 **내용이 같은 파일 묶음마다 한 부만 남기고 나머지**의 경로를 보여 주는 스크립트 `/tmp/dups.sh` 를 만드세요. `bash /tmp/dups.sh 폴더` 로 실행하면, 폴더 아래 모든 일반 파일 중 "지워도 되는 사본"의 경로를 한 줄에 하나씩 출력합니다(순서는 상관없고, 파일은 지우지 않습니다).\n\n- 이름이 달라도 내용이 같으면 같은 묶음이고, 이름이 같아도 내용이 다르면 다른 파일입니다.\n- 묶음마다 남기는 한 부는 경로를 `LC_ALL=C` 로 정렬했을 때 **가장 앞**의 것입니다.\n- 이름에 공백이 든 파일도 있습니다.\n\n채점은 다른 폴더로도 실행해 봅니다.',
     '크기가 같다고 같은 파일은 아닙니다. 내용을 요약한 값(체크섬)을 파일마다 구해 같은 값끼리 묶어 보세요. 공백이 든 이름이 깨지지 않게 조심합니다.',
     "cat > /tmp/dups.sh <<'EOF'\n#!/bin/bash\nfind \"$1\" -type f | LC_ALL=C sort | while IFS= read -r f; do\n  printf '%s %s\\n' \"$(sha256sum < \"$f\" | cut -d' ' -f1)\" \"$f\"\ndone | awk 'seen[$1]++ { sub(/^[^ ]+ /, \"\"); print }'\nEOF\nbash /tmp/dups.sh /srv/lab/photos\n\n# 경로 순으로 읽으며 체크섬을 처음 보면 남기고, 이미 본 체크섬이면 사본이므로 출력한다. 크기만 같고 내용이 다른 파일은 체크섬이 달라 사본이 아니다",
     PHOTOS, [chk('스크립트가 있다', '[ -s /tmp/dups.sh ]'),
              chk('photos 에서 지워도 되는 사본만 나온다',
                  'find /srv/lab/photos -type f | LC_ALL=C sort | while IFS= read -r f; do printf "%s %s\\n" "$(sha256sum < "$f" | cut -d" " -f1)" "$f"; done | awk \'seen[$1]++ { sub(/^[^ ]+ /, ""); print }\' | LC_ALL=C sort > /tmp/.exp.out; '
                  'bash /tmp/dups.sh /srv/lab/photos </dev/null 2>/dev/null | LC_ALL=C sort > /tmp/.got.out; [ -s /tmp/.exp.out ] && cmp -s /tmp/.exp.out /tmp/.got.out; r=$?; rm -f /tmp/.exp.out /tmp/.got.out; [ $r -eq 0 ]'),
              chk('다른 폴더에서도 맞고 파일은 지우지 않는다',
                  't=$(date +%s%N); rm -rf /srv/lab/pics2; mkdir -p "/srv/lab/pics2/a dir/sub" /srv/lab/pics2/z; echo "one-$t" > "/srv/lab/pics2/a dir/x.dat"; cp "/srv/lab/pics2/a dir/x.dat" /srv/lab/pics2/z/Y.dat; cp "/srv/lab/pics2/a dir/x.dat" "/srv/lab/pics2/a dir/sub/x2 copy.dat"; '
                  'echo "two-$t" > /srv/lab/pics2/solo.dat; echo "two-$t" > /srv/lab/pics2/z/solo.dat; echo "three-$t" > "/srv/lab/pics2/a dir/Solo.dat"; n0=$(find /srv/lab/pics2 -type f | wc -l); '
                  'find /srv/lab/pics2 -type f | LC_ALL=C sort | while IFS= read -r f; do printf "%s %s\\n" "$(sha256sum < "$f" | cut -d" " -f1)" "$f"; done | awk \'seen[$1]++ { sub(/^[^ ]+ /, ""); print }\' | LC_ALL=C sort > /tmp/.exp.out; '
                  'bash /tmp/dups.sh /srv/lab/pics2 </dev/null 2>/dev/null | LC_ALL=C sort > /tmp/.got.out; [ "$(wc -l < /tmp/.exp.out)" = 3 ] && cmp -s /tmp/.exp.out /tmp/.got.out && [ "$(find /srv/lab/pics2 -type f | wc -l)" = "$n0" ]; r=$?; rm -f /tmp/.exp.out /tmp/.got.out; [ $r -eq 0 ]')])
# 7
b.nt('읽는 쪽이 반쯤 쓴 파일을 보지 않게 바꿔치기',
     '`/srv/lab/conf/app.conf` 는 항상 5줄이고, 다른 프로그램이 이 파일을 쉬지 않고 읽습니다(`/srv/lab/reader.sh` 가 그 모습이며, 줄 수가 5가 아닌 상태를 보면 `bad` 라고 알립니다). 설정을 새로 만들어 주는 `/srv/lab/gen.sh` 는 결과를 한 줄씩 천천히(약 1.5초) 내보냅니다.\n\n`gen.sh` 의 출력으로 `app.conf` 를 갱신하는 스크립트 `/srv/lab/update.sh` 를 만드세요. 갱신하는 동안 읽는 쪽이 **반쯤 쓰인 파일을 한 번도 보지 않아야** 하고, 끝나면 `app.conf` 는 `gen.sh` 가 낸 5줄이어야 합니다(원래 파일을 제자리에서 고쳐 쓰는 방식은 아무리 빨라도 인정하지 않습니다). 채점은 `reader.sh` 를 돌리면서 `bash /srv/lab/update.sh` 를 실행해 봅니다.',
     '긴 작업이 끝나기 전에는 원래 파일을 건드리지 않는 방법을 생각해 보세요.',
     "cat > /srv/lab/update.sh <<'EOF'\n#!/bin/bash\nbash /srv/lab/gen.sh > /srv/lab/conf/app.conf.new && mv /srv/lab/conf/app.conf.new /srv/lab/conf/app.conf\nEOF\nbash /srv/lab/update.sh\ncat /srv/lab/conf/app.conf\n\n# gen.sh > app.conf 는 시작하자마자 파일을 비워서 1.5초 동안 0~4줄 상태가 읽는 쪽에 보인다. 같은 폴더(같은 파일시스템)에 완성본을 만들고 mv 하면 rename 이 한순간에 끝나서 읽는 쪽은 옛 파일 아니면 새 파일만 본다",
     CONFSET, [chk('update.sh 가 있다', '[ -s /srv/lab/update.sh ]'),
               chk('읽는 쪽이 반쯤 쓴 파일을 한 번도 보지 않는다',
                   ': > /srv/lab/reader.out; for i in 1 2 3 4 5; do echo "old$i 0"; done > /srv/lab/conf/app.conf; i0=$(stat -c %i /srv/lab/conf/app.conf); '
                   'setsid bash /srv/lab/reader.sh </dev/null >/srv/lab/reader.out 2>&1 & rp=$!; sleep 0.4; bash /srv/lab/update.sh >/dev/null 2>&1 </dev/null; sleep 0.4; '
                   'kill -TERM -- -$rp 2>/dev/null; kill -KILL -- -$rp 2>/dev/null; [ ! -s /srv/lab/reader.out ] && [ "$(stat -c %i /srv/lab/conf/app.conf)" != "$i0" ]'),
               chk('끝나면 app.conf 는 gen.sh 가 낸 5줄이다', 't=$(cat /srv/lab/.gen.last 2>/dev/null); [ -n "$t" ] && [ "$(wc -l < /srv/lab/conf/app.conf)" = 5 ] && [ "$(grep -c "^new[1-5] $t$" /srv/lab/conf/app.conf)" = 5 ]')])
# 8
b.choice('옮겨 둔 로그에 프로세스는 어디에 쓸까', '프로세스가 `app.log` 를 열어 둔 채로 다른 터미널에서 `mv app.log app.log.1` 을 했습니다. 프로세스에는 아무 신호도 보내지 않았습니다. 이 뒤의 새 로그 줄은 어디에 쓰일까요?', '1번 실습에서 이름을 바꾼 뒤에도 프로세스가 무엇을 따라갔는지 떠올려 보세요.',
         ['app.log.1 에 계속 쓰인다', '새로 만들어진 app.log 에 쓰인다', '쓰기 오류가 나서 프로세스가 종료된다', '어디에도 쓰이지 않고 버려진다'], 0,
         '열린 파일은 이름이 아니라 파일 자체(inode)에 붙어 있습니다. mv 는 이름만 바꾸므로 프로세스는 이름이 바뀐 app.log.1 에 계속 씁니다. 새 app.log 는 아무도 만들어 주지 않습니다. 프로그램이 신호를 받아 이름으로 다시 열게 하거나, 복사 후 비우는 방식을 써야 새 파일로 넘어갑니다.')
# 9
b.fill('파일로 보내도 줄마다 바로 쓰기', '`tail -F` 로 따라가는 로그를 grep 으로 거르면서, 출력이 파일이어도 줄마다 바로 쓰게 하려고 합니다. 빈칸을 채우세요.', '4번 실습에서 파이프 끝이 모아 쓰는 문제를 풀 때 쓴 옵션입니다.',
       'tail -F live.log | grep --{0} ERROR >> errors.log', ['line-buffered', 'invert-match', 'only-matching', 'count', 'quiet'], [0],
       'grep 의 출력이 터미널이 아니면 버퍼(약 4KB)가 찰 때까지 모아 두었다가 씁니다. --line-buffered 는 줄마다 내보냅니다. 나머지는 각각 안 맞는 줄 고르기, 맞는 부분만 출력, 개수만 출력, 출력 없이 종료 코드만 내는 옵션입니다. grep 대신 awk 를 쓸 때는 이 시스템의 awk(mawk)가 fflush() 만으로는 입력 쪽 버퍼링 때문에 부족해서 -W interactive 가 필요하고, sed 는 -u, 다른 프로그램은 stdbuf -oL 로 줄 단위 출력을 흉내 낼 수 있습니다.')
# 10
b.order('내용이 같은 사본을 골라내는 순서', '이름이 달라도 내용이 같은 파일의 사본 목록을 만들려 합니다. 남길 한 부는 경로 순서로 정해지므로 그 순서가 먼저 정해져야 하고, 지울지 결정하는 일은 목록을 확인한 뒤에 합니다. 알맞은 순서로 놓으세요.', '남길 한 부가 어떻게 정해지는지 생각해 보세요.',
        ['이미 나온 체크섬이 다시 나오는 줄만 골라 경로를 출력한다', '파일마다 체크섬을 구해 "체크섬 경로" 줄로 만든다', '출력된 사본 목록을 확인한 뒤에 지울지 결정한다', '경로 순으로 정렬한 일반 파일 목록을 만든다'], [3, 1, 0, 2],
        '경로 순으로 읽어야 "처음 나온 것"이 남길 한 부가 됩니다. 파일마다 체크섬을 구해 같은 값끼리 묶고, 이미 본 체크섬이 다시 나오는 줄만 사본으로 출력합니다. 지우기는 목록을 눈으로 확인한 뒤에 합니다. 크기나 이름만 비교하면 내용이 다른 파일을 사본으로 잘못 고를 수 있습니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/tmp/dups.sh', runs=['bash /tmp/dups.sh /srv/lab/photos'], end='크기만 같고 내용이 다른 파일은 지문이 달라 걸리지 않는다. 파일이 아주 많으면 크기가 같은 것끼리만 지문을 구해 시간을 줄인다', code=r'''
#!/bin/bash
# 경로 순으로 하나씩 읽으며 내용의 지문(sha256)을 견준다
declare -A seen
find "$1" -type f | LC_ALL=C sort | while IFS= read -r f; do
  #[ 파일 내용의 sha256 을 sum 에 담는다. sha256sum < 파일 의 첫 칸만 쓴다 (cut -d" " -f1)
  #> 내용이 같으면 지문이 같다. 이름이나 크기로는 알 수 없다
  #| sum=$f
  sum=$(sha256sum < "$f" | cut -d' ' -f1)
  #]
  #[ 이미 본 지문이면(${seen[$sum]} 이 비어 있지 않으면) 경로를 출력하고, 처음 보면 seen[$sum]=1 로 적는다
  #> 경로 순으로 읽으므로 처음 본 것이 남길 한 부다
  if [ -n "${seen[$sum]}" ]; then echo "$f"; else seen[$sum]=1; fi
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
