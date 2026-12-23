import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 718: 단원 52(명령어 한 줄씩 2: 로그·쉘·텍스트)의 짝 실습 — 이 단원에 이미 붙은 641·651·662·679·689·698 과 겹치지 않는 8개 과제.
# 비교한 것: DB 의 리눅스 터미널 과제 전체 + 형제 파일 set641~717 의 과제·퀴즈 제목(set718 이후 파일은 읽을 수 있는 것만).
#  - 이미 있는 것(피함): 하드·심볼릭 링크·신호·날짜·중괄호·wait(641), 구간 로그 자르기·curl 리다이렉트/POST·빈 인자 조건문·trap lock·ssh config(651),
#    컨텍스트 grep·시간대별 집계·gz 로그·ex·epoch·glob 스크립트·&&||(662), 공개키·known_hosts·포트 스캔·hosts·ip 출력·case·CSV 루프·script(679),
#    cd 실패·숫자 비교·멱등 설정·yes 입력·대기열·"$@"·스택 트레이스(689), 서버별 최신 줄·getopts·시작/종료 짝짓기·ssh 실패 순위·파일명 파싱·백업 종료 코드·탭 빈 칸(698),
#    find -prune·-newer·-mtime(643·650·658·700), 삭제된 파일 공간(516), wait -n·USR1·FIFO(660·692), 종료 코드 143(649), pipefail 로 중간 실패 놓침(648).
#  - 1 따옴표 없는 find -name 패턴: 어느 폴더에서 실행하느냐에 따라 결과가 달라지는 스크립트. 위 어디에도 "쉘이 먼저 펼치는 *.log" 주제가 없다(662 는 for 루프의 glob).
#  - 2 [ a -nt b ] 로 낡은 결과만 다시 만들기: find -newer(여러 세트)와 달리 쉘 조건식으로 make 처럼 갱신 판정. 파일 비교 연산자(-nt) 는 어디에도 없다.
#  - 3 중첩 반복문에서 첫 응답 서버를 찾으면 두 반복 모두 끝내기: break N/함수 return. 비용(점검 횟수)으로 채점. 641·689 의 break 는 퀴즈에서 한 겹뿐.
#  - 4 로그에 준비 완료 문장이 찍힐 때까지 기다리기: tail -f | grep -m1 이 안 끝나는 함정, 글자 그대로 일치(-F), 시간 제한. 649·651 의 timeout/재시도와 대상이 다르다(로그 표지).
#  - 5 sort -c 로 칸·숫자 순서 검사: 단순 sort -c(189 해설)가 아니라 -t -k2,2n 의 숫자 비교, -s 없이 동점 줄이 전체 줄로 비교되는 함정, 줄 전체로 검사하면 이름 칸 때문에 틀리는 함정을 본다. 로케일은 C·C.UTF-8 모두에서 확인.
#  - 6 pipefail 을 켠 스크립트에서 큰 파일 + grep -q 가 141(SIGPIPE) 로 거짓 음성: 648 은 "파이프 중간 실패를 놓침" 이라 정반대 방향(여기는 일부러 일찍 닫는 쪽).
#  - 7 두 줄이 한 레코드인 로그(FILE/RESULT)를 짝지어 실패만 뽑기: 698 은 한 줄 레코드의 시작/종료 짝짓기. 파일 이름에 FAIL 이 든 미끼로 grep -B1 을 막는다.
#  - 8 sed 치환의 메타문자: 점이 아무 글자와 맞는 문제, 대체 문자열의 & 와 /. 642·652·690·709 는 구간·여러 파일·처음 한 곳이라 겹치지 않음.
# 퀴즈: 선택(숫자 옵션 없는 칸 검사), 빈칸(n), 순서(comm 전 정렬 점검) — 같은 주제의 기존 퀴즈 없음.
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, perl·nc·curl 있음, python3·crontab·iptables 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다.
# 참고: 이 Mac(aarch64)과 운영(x86_64)의 struct utmp 크기가 달라 wtmp 를 직접 만들어 last 로 읽히는 과제는 뺐다.

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -f '^perl /srv/lab/vhost.pl' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/.chk_* /tmp/*.txt /tmp/*.sh; mkdir -p /srv/lab")

# 1
FINDLOGS = CLEAN + r"""
mkdir -p /srv/lab/logs/old
for n in app db web; do echo "$n up" > /srv/lab/logs/$n.log; done
echo hi > /srv/lab/logs/notes.txt; echo x > /srv/lab/logs/old/2025.log; echo y > /srv/lab/logs/old/readme.txt
cat > /srv/lab/find_logs.sh <<'EOF'
#!/bin/bash
# 사용: find_logs.sh 폴더   (그 폴더 아래의 .log 파일을 한 줄에 하나씩 출력)
find "$1" -type f -name *.log
EOF
chmod +x /srv/lab/find_logs.sh"""

# 2
RENDER = CLEAN + r"""
mkdir -p /srv/lab/docs
cat > /srv/lab/render.sh <<'EOF'
#!/bin/bash
# 사용: render.sh 입력.md 출력.html   (부를 때마다 render.log 에 입력 경로를 한 줄 남긴다)
echo "$1" >> /srv/lab/render.log
{ echo '<!-- rendered -->'; cat "$1"; } > "$2"
EOF
chmod +x /srv/lab/render.sh
cd /srv/lab/docs
for n in a b c d; do echo "doc $n" > $n.md; done
touch -d '2026-01-01 10:00:00' a.md b.md c.md d.md
echo old > a.html; echo old > b.html; echo old > c.html
touch -d '2026-01-02 10:00:00' a.html b.html
touch -d '2025-12-30 10:00:00' c.html
: > /srv/lab/render.log"""

# FX2: 체크용 폴더. $D 에 p q r s 를 만든다 (p·q 는 최신, r 은 낡음, s 는 결과 없음)
FX2 = (": > /srv/lab/render.log; D=/tmp/.chk_docs; rm -rf $D; mkdir -p $D; cd $D; "
       "for n in p q r s; do echo \"doc $n\" > $n.md; done; touch -d '2026-01-01 10:00:00' p.md q.md r.md s.md; "
       "echo old > p.html; echo old > q.html; echo old > r.html; touch -d '2026-01-02 10:00:00' p.html q.html; touch -d '2025-12-30 10:00:00' r.html; ")

# 3
POOLS = CLEAN + r"""
mkdir -p /srv/lab/pools
printf 's1.example.com\ns2.example.com\ns3.example.com\n' > /srv/lab/pools/seoul.txt
printf 'b1.example.com\nb2.example.com\n' > /srv/lab/pools/busan.txt
printf 'j1.example.com\nj2.example.com\nj3.example.com\n' > /srv/lab/pools/jeju.txt
printf 'b2.example.com\nj1.example.com\n' > /srv/lab/alive.txt
cat > /srv/lab/probe.sh <<'EOF'
#!/bin/bash
# 사용: probe.sh 호스트   (점검할 때마다 probe.log 에 한 줄 남김. 살아 있으면 0, 아니면 1)
echo "$1" >> /srv/lab/probe.log
grep -qx -- "$1" /srv/lab/alive.txt
EOF
chmod +x /srv/lab/probe.sh; : > /srv/lab/probe.log"""

# FXP: 체크용 풀 3개(각 3·3·2 대)와 토큰. alive 는 호출한 쪽이 정한다.
FXP = ("t=$(date +%s%N); d=/tmp/.chk_p; rm -rf $d; mkdir -p $d; : > /srv/lab/probe.log; "
       "for i in 1 2 3; do echo \"h$i-$t\" >> $d/a.txt; done; for i in 4 5 6; do echo \"h$i-$t\" >> $d/b.txt; done; for i in 7 8; do echo \"h$i-$t\" >> $d/c.txt; done; ")
RUNP = "bash /srv/lab/pick_first.sh $d/a.txt $d/b.txt $d/c.txt > /tmp/.chk_o 2>/dev/null </dev/null; rc=$?; "

# 4
WAITREADY = CLEAN + r"""
cat > /srv/lab/start_app.sh <<'EOF'
#!/bin/bash
# 연습용: 앱이 천천히 뜨는 것을 흉내 낸다. 3초 뒤 준비 문장을 한 번 남기고 더는 쓰지 않는다.
echo "boot: loading config" >> /srv/lab/app.log
sleep 3
echo "server listening on 0.0.0.0:8080" >> /srv/lab/app.log
EOF
chmod +x /srv/lab/start_app.sh; : > /srv/lab/app.log"""

# 5
UNSORTED = CLEAN + r"""
mkdir -p /srv/lab/scores
printf 'kim,3
lee,8
' > /srv/lab/scores/a.csv
printf 'park,12
choi,4
' > /srv/lab/scores/b.csv"""

# 6
PIPEFAIL = CLEAN + r"""
cat > /srv/lab/has_error.sh <<'EOF'
#!/bin/bash
set -o pipefail
# 사용: has_error.sh 로그파일   ERROR 줄이 있으면 FOUND 출력 후 0, 없으면 NONE 출력 후 1
if cat "$1" | grep -q ERROR; then
  echo FOUND
else
  echo NONE
  exit 1
fi
EOF
chmod +x /srv/lab/has_error.sh
{ echo "ERROR disk"; seq 1 300000 | sed 's/^/INFO ok /'; } > /srv/lab/big.log
seq 1 300000 | sed 's/^/INFO ok /' > /srv/lab/clean.log
printf 'INFO a\nERROR b\nINFO c\n' > /srv/lab/small.log"""

# 7
BACKUPLOG = CLEAN + r"""
cat > /srv/lab/backup.log <<'EOF'
FILE /data/orders.bak
RESULT size=1048576 status=OK
FILE /data/FAIL_users.bak
RESULT size=2048 status=OK
FILE /data/events.bak
RESULT size=0 status=FAIL
FILE /data/audit.bak
RESULT size=512 status=WARN
FILE /data/media.bak
RESULT size=99 status=FAIL
EOF"""

# 8
CONF_ORIG = """# service settings
primary=192.0.2.1
replica=192.0.2.10
backup=192.0.2.100
legacy=192x0y2z1
allow=192.0.2.1,192.0.2.10,192.0.2.11
callback=http://hooks.example.com/old
logdir=/var/log/app
"""
CONFSET = CLEAN + "\ncat > /srv/lab/app.conf.dist <<'EOF'\n" + CONF_ORIG + "EOF\ncp /srv/lab/app.conf.dist /srv/lab/app.conf"
# 체크용: 원본을 따로 적어 두고 perl 로 기대값을 만든다 (학습자가 dist 를 고쳐도 영향 없음)
CONFEXP = ("cat > /tmp/.chk_orig <<'EOF'\n" + CONF_ORIG + "EOF\n"
           r"""perl -pe 's/(?<![\w.])192\.0\.2\.1(?![\w.])/198.51.100.5/g; s{^callback=.*}{callback=https://hooks.example.com/in?src=etude&env=prod}' /tmp/.chk_orig > /tmp/.chk_exp; """)

b = SetBuilder(718, '쉘이 먼저 펼치는 것과 끝내는 때: 따옴표 없는 find, 낡은 것만 다시 만들기, 중첩 반복 끝내기, 준비 문장 기다리기, 점수 칸 순서 깨진 목록 가려내기, 짝 줄 로그, sed 메타문자',
               '앞에서 한 줄씩 읽어 본 따옴표·조건·반복·로그 읽기를 이번에는 고장 난 상황에서 직접 고쳐 봅니다. 따옴표 없는 find 패턴이 실행 폴더에 따라 달라지는 문제, 원본이 새로울 때만 다시 만드는 조건, 첫 응답 서버를 찾으면 두 겹 반복을 모두 끝내기, 로그에 준비 문장이 찍힐 때까지 기다렸다 시간이 지나면 실패하기, 점수 칸 순서가 깨진 목록 가려내기, pipefail 을 켠 스크립트의 가짜 실패, 두 줄짜리 기록에서 실패만 뽑기, sed 치환에서 점과 & 가 일으키는 사고를 다룹니다.',
               'linux', '리눅스', 52, 90, '🧩',
               [{"title": "Bash: Filename Expansion", "url": "https://www.gnu.org/software/bash/manual/html_node/Filename-Expansion.html"},
                {"title": "Bash: Bash Conditional Expressions", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Conditional-Expressions.html"},
                {"title": "sort(1)", "url": "https://man7.org/linux/man-pages/man1/sort.1.html"},
                {"title": "sed(1)", "url": "https://www.gnu.org/software/sed/manual/sed.html"}], 718)

# 1
b.nt('로그 폴더 안에서만 이상하게 도는 find 스크립트',
     '`/srv/lab/find_logs.sh 폴더` 는 그 폴더 아래의 `.log` 파일을 한 줄에 하나씩 출력하는 스크립트입니다. `/srv/lab` 이나 `/` 에서 실행하면 잘 되는데, `/srv/lab/logs` 나 `/srv/lab/logs/old` 안에서 `find_logs.sh /srv/lab/logs` 를 실행하면 오류가 나거나 파일이 빠집니다.\n\n스크립트 파일을 직접 고쳐서, **어느 폴더에서 실행해도** 인자로 준 폴더 아래의 `.log` 파일을 전부 찾게 하세요.',
     '두 곳에서 실행해 보고 결과가 왜 다른지 비교하세요. `find` 가 받는 인자는 `find` 가 실행되기 전에 쉘이 먼저 손대는 부분이 있는지 보세요(`bash -x` 로 실제 인자를 볼 수 있습니다).',
     "cd /srv/lab/logs && bash /srv/lab/find_logs.sh /srv/lab/logs   # 오류\nsed -i \"s/-name \\*.log/-name '*.log'/\" /srv/lab/find_logs.sh\ncd /srv/lab/logs && bash /srv/lab/find_logs.sh /srv/lab/logs\ncd /srv/lab/logs/old && bash /srv/lab/find_logs.sh /srv/lab/logs\n\n# 따옴표가 없으면 쉘이 *.log 를 현재 폴더의 파일 이름들로 먼저 펼친다. 현재 폴더에 .log 가 여러 개면 find 인자가 어긋나 오류, 하나면 그 이름만 찾아서 결과가 엉뚱하고, 하나도 없을 때만 우연히 맞다",
     FINDLOGS,
     [chk('로그 파일이 여럿 있는 폴더에서 실행해도 모두 찾는다',
          r"""exp=$(find /srv/lab/logs -type f -name '*.log' | sort | tr '\n' ' '); cd /srv/lab/logs && bash /srv/lab/find_logs.sh /srv/lab/logs > /tmp/.chk_o1 2>/dev/null </dev/null; [ "$(sort /tmp/.chk_o1 | tr '\n' ' ')" = "$exp" ] && [ -n "$exp" ]"""),
      chk('로그 파일이 하나뿐인 폴더에서 실행해도 모두 찾는다',
          r"""exp=$(find /srv/lab/logs -type f -name '*.log' | sort | tr '\n' ' '); cd /srv/lab/logs/old && bash /srv/lab/find_logs.sh /srv/lab/logs > /tmp/.chk_o2 2>/dev/null </dev/null; [ "$(sort /tmp/.chk_o2 | tr '\n' ' ')" = "$exp" ]"""),
      chk('다른 폴더를 주어도 그 폴더 것만 찾는다',
          r"""rm -rf /tmp/.chk_f; mkdir -p /tmp/.chk_f/sub; echo a > /tmp/.chk_f/k1.log; echo b > /tmp/.chk_f/sub/k2.log; echo c > /tmp/.chk_f/sub/k3.txt; cd /tmp/.chk_f && bash /srv/lab/find_logs.sh /tmp/.chk_f/sub > /tmp/.chk_o3 2>/dev/null </dev/null; [ "$(cat /tmp/.chk_o3)" = "/tmp/.chk_f/sub/k2.log" ]; r=$?; rm -rf /tmp/.chk_f; exit $r""")])
# 2
b.nt('손댄 문서만 다시 만드는 빌드 스크립트',
     '`/srv/lab/docs` 의 `.md` 문서를 같은 이름의 `.html` 로 바꾸는 작업을 `/srv/lab/render.sh 입력.md 출력.html` 이 합니다(부를 때마다 `/srv/lab/render.log` 에 입력 경로가 한 줄 남습니다). 문서가 많아서 매번 전부 다시 만들면 오래 걸립니다.\n\n`/srv/lab/build.sh 폴더` 를 만드세요. 폴더 안의 각 `.md` 에 대해 **결과 `.html` 이 아직 없거나, 원본 `.md` 가 `.html` 보다 나중에 바뀌었을 때만** `render.sh` 로 다시 만들어야 합니다. 나머지는 건드리지 않습니다.\n\n채점은 새 폴더를 만들어 스크립트를 여러 번 돌려 봅니다.',
     '`find` 로 목록을 만들어도 되지만, 쉘의 `[ ]` 안에도 두 파일의 수정 시각을 비교하는 연산자가 있습니다(`help test`). 결과 파일이 없는 경우를 따로 생각해야 합니다.',
     "cat > /srv/lab/build.sh <<'EOF'\n#!/bin/bash\nfor md in \"$1\"/*.md; do\n  html=\"${md%.md}.html\"\n  if [ ! -e \"$html\" ] || [ \"$md\" -nt \"$html\" ]; then\n    /srv/lab/render.sh \"$md\" \"$html\"\n  fi\ndone\nEOF\nbash /srv/lab/build.sh /srv/lab/docs\ncat /srv/lab/render.log   # c.md 와 d.md 만\nbash /srv/lab/build.sh /srv/lab/docs   # 이번에는 더 늘지 않는다\n\n# [ A -nt B ] 는 A 가 B 보다 새로울 때 참이고, B 가 없으면 참이 되지만 명시적으로 -e 검사를 함께 두는 편이 읽기 쉽다. make 의 기본 동작과 같은 규칙",
     RENDER,
     [chk('없거나 낡은 결과만 다시 만든다',
          FX2 + r"""bash /srv/lab/build.sh $D >/dev/null 2>&1 </dev/null; [ "$(sed 's#.*/##' /srv/lab/render.log | sort | tr '\n' ' ')" = "r.md s.md " ] && grep -q rendered $D/s.html && grep -q rendered $D/r.html && [ "$(cat $D/p.html)" = old ] && [ "$(cat $D/q.html)" = old ]"""),
      chk('다시 실행하면 아무것도 다시 만들지 않는다',
          FX2 + r"""bash /srv/lab/build.sh $D >/dev/null 2>&1 </dev/null; : > /srv/lab/render.log; bash /srv/lab/build.sh $D >/dev/null 2>&1 </dev/null; [ -f $D/s.html ] && [ ! -s /srv/lab/render.log ]"""),
      chk('원본을 고친 문서 하나만 다시 만든다',
          FX2 + r"""bash /srv/lab/build.sh $D >/dev/null 2>&1 </dev/null; : > /srv/lab/render.log; echo changed > $D/q.md; touch -d '2099-01-01 00:00:00' $D/q.md; bash /srv/lab/build.sh $D >/dev/null 2>&1 </dev/null; [ "$(sed 's#.*/##' /srv/lab/render.log | tr '\n' ' ')" = "q.md " ] && grep -q changed $D/q.html; r=$?; rm -rf $D; exit $r""")])
# 3
b.nt('첫 응답 서버를 찾으면 거기서 끝내기',
     '예비 서버 후보가 지역별 파일에 나뉘어 있습니다(`/srv/lab/pools/seoul.txt`, `busan.txt`, `jeju.txt`, 한 줄에 서버 하나). `/srv/lab/probe.sh 서버` 는 서버가 살아 있으면 종료 코드 0, 아니면 1 이고, **부를 때마다** `/srv/lab/probe.log` 에 한 줄이 남습니다(점검 한 번이 비용이 큽니다).\n\n`/srv/lab/pick_first.sh` 를 만드세요. 인자로 풀 파일들을 받아 **주어진 순서대로, 파일 안에서는 위에서부터** 점검하고, 처음으로 살아 있는 서버의 이름을 출력합니다. 찾은 뒤에는 **더 점검하지 말고** 끝내야 합니다. 살아 있는 서버가 없으면 아무것도 출력하지 않고 종료 코드 1 로 끝냅니다.',
     '반복문이 두 겹입니다(파일 → 서버). 안쪽 반복만 멈추면 바깥 반복이 다음 파일을 계속 점검합니다. 한 번에 여러 겹을 빠져나가는 방법이나 함수 안에서 일찍 돌아오는 방법이 있습니다.',
     "cat > /srv/lab/pick_first.sh <<'EOF'\n#!/bin/bash\nfor pool in \"$@\"; do\n  while read -r h; do\n    if /srv/lab/probe.sh \"$h\"; then\n      echo \"$h\"\n      exit 0\n    fi\n  done < \"$pool\"\ndone\nexit 1\nEOF\n: > /srv/lab/probe.log\nbash /srv/lab/pick_first.sh /srv/lab/pools/seoul.txt /srv/lab/pools/busan.txt /srv/lab/pools/jeju.txt\ncat /srv/lab/probe.log\n\n# 이 서버 구성이면 s1 s2 s3 b1 b2 까지 5번만 점검한다. break 2 나 exit/return 으로 바깥 반복까지 끝낸다. break 하나만 쓰면 jeju 의 j1 까지 점검해서 마지막 살아 있는 서버가 나온다",
     POOLS,
     [chk('첫 번째로 살아 있는 서버를 출력하고 거기서 점검을 멈춘다',
          FXP + r"""printf 'h5-%s\nh8-%s\n' $t $t > /srv/lab/alive.txt; """ + RUNP + r"""[ $rc = 0 ] && [ "$(cat /tmp/.chk_o)" = "h5-$t" ] && [ "$(wc -l < /srv/lab/probe.log)" = 5 ] && [ "$(tail -n 1 /srv/lab/probe.log)" = "h5-$t" ]"""),
      chk('마지막 풀에서만 찾을 때도 순서대로 끝까지 점검한다',
          FXP + r"""printf 'h8-%s\n' $t > /srv/lab/alive.txt; """ + RUNP + r"""[ $rc = 0 ] && [ "$(cat /tmp/.chk_o)" = "h8-$t" ] && [ "$(wc -l < /srv/lab/probe.log)" = 8 ]"""),
      chk('첫 서버가 살아 있으면 하나만 점검한다',
          FXP + r"""printf 'h1-%s\nh2-%s\n' $t $t > /srv/lab/alive.txt; """ + RUNP + r"""[ $rc = 0 ] && [ "$(cat /tmp/.chk_o)" = "h1-$t" ] && [ "$(wc -l < /srv/lab/probe.log)" = 1 ]"""),
      chk('아무도 없으면 출력 없이 실패로 끝난다',
          FXP + r"""printf 'other-%s\n' $t > /srv/lab/alive.txt; """ + RUNP + r"""[ $rc != 0 ] && [ ! -s /tmp/.chk_o ] && [ "$(wc -l < /srv/lab/probe.log)" = 8 ]; r=$?; rm -rf $d; exit $r""")])
# 4
b.nt('로그에 준비 문장이 찍힐 때까지 기다리기',
     '배포 스크립트가 앱을 띄운 뒤 로그에 준비 문장(예: `server listening on 0.0.0.0:8080`)이 찍히면 다음 단계로 넘어가려 합니다. 앱은 천천히 뜨고, 준비 문장을 쓴 뒤에는 **더 이상 로그를 쓰지 않을 수 있습니다**.\n\n`/srv/lab/wait_ready.sh 로그파일 문장 초` 를 만드세요.\n- 로그에 **문장이 들어 있는 줄**이 나타나면(이미 있어도) 바로 종료 코드 0 으로 끝냅니다. 문장은 정규식이 아니라 **글자 그대로의 문자열**입니다(점 하나가 아무 글자와 맞으면 안 됩니다).\n- 정한 초 안에 나타나지 않으면 0 이 아닌 종료 코드로 끝냅니다.\n- 기다리는 동안 만든 프로세스가 끝난 뒤에 남아 있으면 안 됩니다.\n\n연습용으로 `/srv/lab/start_app.sh` 가 있습니다(3초 뒤 `/srv/lab/app.log` 에 준비 문장을 남김).',
     '일정 간격으로 로그를 다시 확인하는 방식이 가장 단순합니다. 어떤 방식이든 만든 뒤 `time` 으로 직접 재어 보고, 끝난 뒤 남는 프로세스가 없는지도 `ps` 로 확인하세요.',
     "cat > /srv/lab/wait_ready.sh <<'EOF'\n#!/bin/bash\nlog=$1; msg=$2; limit=$3\nend=$((SECONDS + limit))\nwhile [ $SECONDS -lt $end ]; do\n  if grep -qF -- \"$msg\" \"$log\" 2>/dev/null; then\n    exit 0\n  fi\n  sleep 0.2\ndone\nexit 1\nEOF\n/srv/lab/start_app.sh >/dev/null 2>&1 &\ntime bash /srv/lab/wait_ready.sh /srv/lab/app.log 'server listening on 0.0.0.0:8080' 10; echo rc=$?\n\n# 일정 간격으로 grep -F 로 확인하면 가장 단순하다. grep -F 는 문장을 글자 그대로 찾는다(-F 가 없으면 점이 아무 글자와 맞아서 비슷하게 생긴 줄에도 속는다). timeout N tail -f 로그 | grep -q 문장 도 되지만 tail 이 파이프가 닫힌 것을 1~2초 늦게 알아채고, timeout 으로 감싸지 않으면 시간 제한이 사라진다",
     WAITREADY,
     [chk('문장이 나중에 나타나면 곧바로 성공으로 끝난다',
          r"""L=/tmp/.chk_ready.log; p=$(date +%s); M="listen 0.0.0.0:$p"; echo "boot start" > $L; ( sleep 1; echo "app $M ok" >> $L ) </dev/null >/dev/null 2>&1 & s=$(date +%s%N); bash /srv/lab/wait_ready.sh $L "$M" 8 >/dev/null 2>&1 </dev/null; rc=$?; e=$(date +%s%N); left=$(pgrep -x tail | wc -l); pkill -x tail 2>/dev/null; [ $rc = 0 ] && [ $(( (e - s) / 1000000 )) -le 4500 ] && [ "$left" = 0 ]; r=$?; rm -f $L; exit $r"""),
      chk('이미 찍혀 있으면 기다리지 않는다',
          r"""L=/tmp/.chk_ready2.log; p=$(date +%s); M="listen 0.0.0.0:$p"; printf 'boot\napp %s ok\n' "$M" > $L; s=$(date +%s%N); bash /srv/lab/wait_ready.sh $L "$M" 8 >/dev/null 2>&1 </dev/null; rc=$?; e=$(date +%s%N); pkill -x tail 2>/dev/null; [ $rc = 0 ] && [ $(( (e - s) / 1000000 )) -le 2500 ]; r=$?; rm -f $L; exit $r"""),
      chk('정한 초보다 늦게 나타나면 포기한다',
          r'''L=/tmp/.chk_ready4.log; p=$(date +%s); M="listen 0.0.0.0:$p"; echo boot > $L; ( sleep 3; echo "app $M ok" >> $L ) </dev/null >/dev/null 2>&1 & bash /srv/lab/wait_ready.sh $L "$M" 1 >/dev/null 2>&1 </dev/null; rc=$?; pkill -x tail 2>/dev/null; [ $rc != 0 ]; r=$?; rm -f $L; exit $r'''),
      chk('정한 초 안에 나타나면 그때까지 기다린다',
          r'''L=/tmp/.chk_ready5.log; p=$(date +%s); M="listen 0.0.0.0:$p"; echo boot > $L; ( sleep 3; echo "app $M ok" >> $L ) </dev/null >/dev/null 2>&1 & bash /srv/lab/wait_ready.sh $L "$M" 6 >/dev/null 2>&1 </dev/null; rc=$?; pkill -x tail 2>/dev/null; rm -f $L; [ $rc = 0 ]'''),
      chk('시간이 지나도 없으면 실패로 끝나고, 비슷하게 생긴 줄에는 속지 않는다',
          r"""L=/tmp/.chk_ready3.log; p=$(date +%s); M="listen 0.0.0.0:$p"; printf 'boot\napp listen 0x0y0z0:%s ok\n' "$p" > $L; s=$(date +%s%N); bash /srv/lab/wait_ready.sh $L "$M" 3 >/dev/null 2>&1 </dev/null; rc=$?; e=$(date +%s%N); pkill -x tail 2>/dev/null; [ $rc != 0 ] && [ $(( (e - s) / 1000000 )) -le 6000 ] && [ $(( (e - s) / 1000000 )) -ge 1500 ]; r=$?; rm -f $L; exit $r""")])
# 5
b.nt('점수 칸 순서가 깨진 목록 가려내기',
     '`/srv/lab/scores` 의 `*.csv` 는 `이름,점수` 모양이고, 다음 단계(순위 계산)는 **점수(둘째 칸)가 숫자로 작은 것부터 커지는 순서**로 놓인 파일만 받습니다. 이름 칸의 순서는 상관없고, 점수가 같은 줄은 어느 쪽이 앞이어도 됩니다.\n\n`/srv/lab/unsorted.sh 폴더` 를 만드세요. 폴더 바로 아래의 `.csv` 파일 중 **점수 순서가 깨진 파일의 이름만** (경로 없이) 이름순으로 한 줄에 하나씩 출력합니다. 빈 파일은 깨진 것이 아닙니다. `.csv` 가 아닌 파일은 보지 않습니다. 점수는 음수일 수 있습니다.',
     '정렬한 결과와 비교해도 되지만, `sort` 에는 정렬하지 않고 "이미 정렬되어 있는가"만 검사하는 옵션이 있습니다(`man sort`). 칸을 정하는 방법, 숫자 비교, 같은 점수의 줄을 어떻게 다루는지를 각각 살펴보세요. 파일 전체 줄로 비교하면 어떻게 되는지도 직접 확인해 보세요.',
     "cat > /srv/lab/unsorted.sh <<'EOF'\n#!/bin/bash\nfor f in \"$1\"/*.csv; do\n  [ -e \"$f\" ] || continue\n  sort -c -s -t, -k2,2n \"$f\" 2>/dev/null || basename \"$f\"\ndone\nEOF\nbash /srv/lab/unsorted.sh /srv/lab/scores\n\n# -t, 로 구분자, -k2,2 로 둘째 칸만, n 으로 숫자 비교(없으면 \"10\" 이 \"9\" 앞이라 글자 순서가 된다). -c 는 검사만 하고 깨진 첫 줄에서 1 로 끝난다. -s 를 안 주면 같은 점수의 줄을 마지막에 줄 전체로 비교해서 이름 순서까지 요구한다",
     UNSORTED,
     [chk('점수 순서가 깨진 파일만 이름순으로 출력한다 (LC_ALL=C 와 C.UTF-8 모두)',
          r"""t=$(date +%s%N); d=/tmp/.chk_l; rm -rf $d; mkdir -p $d; printf 'zed,9\namy,10\nbob,200\n' > $d/s1-$t.csv; printf 'zed,5\namy,5\nbob,7\n' > $d/s2-$t.csv; : > $d/s3-$t.csv; printf 'q,-5\nb,3\nz,3\n' > $d/s4-$t.csv; printf 'a,10\nb,9\n' > $d/u1-$t.csv; printf 'c,5\nd,3\n' > $d/u2-$t.csv; printf 'x,1\ny,4\nz,2\nw,8\n' > $d/u3-$t.csv; printf 'a,3\nb,-5\n' > $d/u4-$t.csv; printf 'b,2\na,1\n' > $d/other-$t.txt; printf 'u1-%s.csv\nu2-%s.csv\nu3-%s.csv\nu4-%s.csv\n' $t $t $t $t > /tmp/.chk_x; r=0; for L in C C.UTF-8; do LC_ALL=$L bash /srv/lab/unsorted.sh $d > /tmp/.chk_o 2>/dev/null </dev/null; cmp -s /tmp/.chk_o /tmp/.chk_x || r=1; done; rm -rf $d; exit $r"""),
      chk('모두 맞게 놓여 있으면 아무것도 출력하지 않는다',
          r"""t=$(date +%s%N); d=/tmp/.chk_l2; rm -rf $d; mkdir -p $d; printf 'b,9\na,10\n' > $d/p-$t.csv; printf 'a,1\na,1\n' > $d/q-$t.csv; : > $d/r-$t.csv; r=0; for L in C C.UTF-8; do LC_ALL=$L bash /srv/lab/unsorted.sh $d > /tmp/.chk_o2 2>/dev/null </dev/null; [ -f /srv/lab/unsorted.sh ] && [ ! -s /tmp/.chk_o2 ] || r=1; done; rm -rf $d; exit $r""")])
# 6
b.nt('pipefail 을 켰더니 있는 오류를 없다고 하는 스크립트',
     '`/srv/lab/has_error.sh 로그파일` 은 로그에 `ERROR` 줄이 있으면 `FOUND` 를 출력하고 0 으로, 없으면 `NONE` 을 출력하고 1 로 끝납니다. 작은 파일(`/srv/lab/small.log`)에서는 맞는데, 큰 파일 `/srv/lab/big.log` 는 맨 첫 줄에 `ERROR` 가 있는데도 `NONE` 이 나옵니다.\n\n스크립트 맨 위의 `set -o pipefail` 은 **그대로 켠 채로** 모든 크기의 파일에서 맞게 나오도록 고치세요.',
     '`NONE` 이 나온 직후 `echo ${PIPESTATUS[@]}` 같은 방법으로 파이프 각 단계의 종료 코드를 보세요. 한쪽 명령이 일부러 일찍 끝나면 반대쪽은 어떤 일을 겪는지 생각해 보세요.',
     "bash /srv/lab/has_error.sh /srv/lab/big.log; echo rc=$?   # NONE\nbash -c 'set -o pipefail; cat /srv/lab/big.log | grep -q ERROR; echo ${PIPESTATUS[@]}'   # 141 0\nsed -i 's/^if cat \"$1\" | grep -q ERROR; then/if grep -q ERROR \"$1\"; then/' /srv/lab/has_error.sh\nbash /srv/lab/has_error.sh /srv/lab/big.log\n\n# grep -q 는 첫 줄에서 찾으면 바로 끝난다. 아직 쓰고 있던 cat 은 닫힌 파이프에 쓰다 SIGPIPE(141)를 받고, pipefail 은 그 141 을 파이프 전체의 실패로 만든다. 파이프를 없애면 해결된다",
     PIPEFAIL,
     [chk('큰 파일 맨 위에 있는 오류도 찾는다',
          r"""t=$(date +%s%N); { echo "ERROR $t"; seq 1 300000 | sed 's/^/INFO ok /'; } > /tmp/.chk_big.log; bash /srv/lab/has_error.sh /tmp/.chk_big.log > /tmp/.chk_o 2>/dev/null </dev/null; rc=$?; rm -f /tmp/.chk_big.log; [ $rc = 0 ] && [ "$(cat /tmp/.chk_o)" = FOUND ]"""),
      chk('오류가 없으면 없다고 하고 실패로 끝난다',
          r"""seq 1 300000 | sed 's/^/INFO ok /' > /tmp/.chk_clean.log; bash /srv/lab/has_error.sh /tmp/.chk_clean.log > /tmp/.chk_o 2>/dev/null </dev/null; rc=$?; rm -f /tmp/.chk_clean.log; [ $rc = 1 ] && [ "$(cat /tmp/.chk_o)" = NONE ]"""),
      chk('큰 파일 맨 끝에 있는 오류도 찾는다',
          r"""t=$(date +%s%N); { seq 1 300000 | sed 's/^/INFO ok /'; echo "ERROR $t"; } > /tmp/.chk_tail.log; bash /srv/lab/has_error.sh /tmp/.chk_tail.log > /tmp/.chk_o 2>/dev/null </dev/null; rc=$?; rm -f /tmp/.chk_tail.log; [ $rc = 0 ] && [ "$(cat /tmp/.chk_o)" = FOUND ]"""),
      chk('pipefail 은 그대로 켜져 있다', r"""! grep -Eq '^[[:space:]]*set[[:space:]]+\+' /srv/lab/has_error.sh && grep -Eq '^[[:space:]]*set[[:space:]]+(-[a-z]*o|-o)[[:space:]]+pipefail|^[[:space:]]*set[[:space:]]+-[a-z]*[[:space:]]*-o[[:space:]]+pipefail' /srv/lab/has_error.sh""")])
# 7
b.nt('두 줄이 한 기록인 로그에서 실패한 파일만 뽑기',
     '`/srv/lab/backup.log` 는 백업 한 건이 **두 줄**로 남습니다. 첫 줄은 `FILE 경로`, 바로 다음 줄은 `RESULT size=크기 status=상태` 입니다(상태는 `OK`, `WARN`, `FAIL`). 경로에 어떤 글자가 들었는지는 상태와 무관합니다.\n\n`/srv/lab/failed.sh 로그파일` 을 만드세요. 상태가 **FAIL 인 기록만** 골라 `경로 크기` (공백 하나로 구분, 크기는 숫자만) 를 로그에 나온 순서대로 한 줄에 하나씩 출력합니다. FAIL 이 없으면 아무것도 출력하지 않습니다.',
     '한 기록이 두 줄이라 한 줄만 보고는 경로와 상태를 함께 알 수 없습니다. 첫 줄의 값을 기억해 두었다가 다음 줄에서 쓰는 방법이나, 두 줄을 먼저 한 줄로 합치는 방법이 있습니다.',
     "cat > /srv/lab/failed.sh <<'EOF'\n#!/bin/bash\nawk '/^FILE /{path=$2} /^RESULT /{ if ($3 == \"status=FAIL\") { sub(/^size=/, \"\", $2); print path, $2 } }' \"$1\"\nEOF\nbash /srv/lab/failed.sh /srv/lab/backup.log\n\n# 같은 일은 paste -d' ' - - 로 두 줄을 합친 뒤 필터해도 된다. grep -B1 FAIL 은 경로에 FAIL 이 든 정상 기록(users)까지 끌고 와서 틀린다. 상태는 줄 전체가 아니라 status= 칸에서 읽는다",
     BACKUPLOG,
     [chk('FAIL 기록만 경로와 크기로 순서대로 뽑는다',
          r"""t=$(date +%s%N); f=/tmp/.chk_bk.log; x=/tmp/.chk_bk.exp; : > $f; : > $x; i=1; while [ $i -le 9 ]; do case $i in 2|8) st=FAIL; sz=$((i*7));; 5) st=FAIL; sz=0;; 4) st=WARN; sz=$((i*5));; *) st=OK; sz=$((i*1000));; esac; p=/data/$t/db$i.bak; [ $i = 3 ] && p=/data/$t/FAIL_db3.bak; [ $i = 6 ] && p=/data/$t/status=FAIL.bak; printf 'FILE %s\nRESULT size=%s status=%s\n' $p $sz $st >> $f; [ $st = FAIL ] && printf '%s %s\n' $p $sz >> $x; i=$((i+1)); done; bash /srv/lab/failed.sh $f > /tmp/.chk_bk.out 2>/dev/null </dev/null; cmp -s /tmp/.chk_bk.out $x; r=$?; rm -f $f $x /tmp/.chk_bk.out; exit $r"""),
      chk('FAIL 이 하나도 없으면 아무것도 출력하지 않는다',
          r"""t=$(date +%s%N); f=/tmp/.chk_bk2.log; printf 'FILE /data/%s/FAIL_a.bak\nRESULT size=5 status=OK\nFILE /data/%s/b.bak\nRESULT size=6 status=WARN\n' $t $t > $f; bash /srv/lab/failed.sh $f > /tmp/.chk_bk2.out 2>/dev/null </dev/null; r=1; [ -f /srv/lab/failed.sh ] && [ ! -s /tmp/.chk_bk2.out ] && r=0; rm -f $f /tmp/.chk_bk2.out; exit $r""")])
# 8
b.nt('점과 & 때문에 엉뚱한 곳까지 바뀌는 sed',
     '`/srv/lab/app.conf` 를 고치려 합니다(원본 사본은 `/srv/lab/app.conf.dist`). 먼저 파일을 열어 어떤 줄이 있는지 보세요. 두 가지를 바꿉니다.\n\n1. 옛 서버 주소 `192.0.2.1` 을 `198.51.100.5` 로. **정확히 이 주소인 곳만** 바꿉니다. 이름이 비슷한 다른 값(예: `192.0.2.10`)이나 숫자만 닮은 문자열은 그대로 두어야 합니다.\n2. `callback=` 줄의 값을 `https://hooks.example.com/in?src=etude&env=prod` 로 통째로 바꿉니다.\n\n정규식에서 점(`.`)이 갖는 뜻, 치환 문자열에서 `&` 와 `/` 가 갖는 뜻 때문에 사고가 나기 쉬운 작업입니다. 다른 줄은 한 글자도 바뀌면 안 됩니다. `sed` 를 쓰든 편집기를 쓰든 상관없습니다.',
     '정규식에서 점(`.`)은 어떤 글자와 맞는지, 그리고 치환 문자열에서 `&` 와 `/` 가 각각 어떤 뜻인지 생각해 보세요. 주소 경계를 정하는 방법도 필요합니다. 바꾼 뒤 `diff /srv/lab/app.conf.dist /srv/lab/app.conf` 로 바뀐 줄만 있는지 확인하세요.',
     "sed -i -e 's/\\b192\\.0\\.2\\.1\\b/198.51.100.5/g' -e 's|^callback=.*|callback=https://hooks.example.com/in?src=etude\\&env=prod|' /srv/lab/app.conf\ndiff /srv/lab/app.conf.dist /srv/lab/app.conf\n\n# 점은 \\. 로 쓰지 않으면 아무 글자와 맞아서 192x0y2z1 도 바뀐다. \\b 로 끝을 막지 않으면 192.0.2.10, 192.0.2.100 의 앞부분이 바뀐다. 치환문 안의 & 는 \"찾은 글자 전체\" 라서 \\& 로 써야 하고, / 가 든 값은 구분자를 | 로 바꾸면 편하다",
     CONFSET,
     [chk('옛 주소만 정확히 바뀌었다',
          CONFEXP + r"""grep -v '^callback=' /srv/lab/app.conf > /tmp/.chk_a; grep -v '^callback=' /tmp/.chk_exp > /tmp/.chk_b; cmp -s /tmp/.chk_a /tmp/.chk_b"""),
      chk('callback 줄이 정확한 값이다', CONFEXP + r"""[ "$(grep -c '^callback=' /srv/lab/app.conf)" = 1 ] && [ "$(grep '^callback=' /srv/lab/app.conf)" = "$(grep '^callback=' /tmp/.chk_exp)" ]"""),
      chk('다른 줄은 그대로다', CONFEXP + r"""cmp -s /srv/lab/app.conf /tmp/.chk_exp""")])

b.choice('점수 칸을 글자로 검사하면', '파일 `scores.csv` 에 `a,9` 와 `b,10` 이 이 순서로 한 줄씩 들어 있습니다. `sort -c -t, -k2,2 scores.csv` (숫자 옵션 `n` 없음)를 실행하면 어떻게 될까요?', '`9` 와 `10` 을 글자로 비교하면 어느 쪽이 앞인지 생각해 보세요.',
         ['`b,10` 줄에서 순서가 깨졌다는 메시지를 내고 종료 코드 1 이다', '모두 정렬되어 있어서 아무 출력 없이 종료 코드 0 이다', '`a,9` 줄에서 순서가 깨졌다는 메시지를 내고 종료 코드 1 이다', '정렬된 결과를 화면에 출력하고 종료 코드 0 이다'], 0,
         '`n` 이 없으면 둘째 칸을 글자로 비교해서 `10` 이 `9` 보다 앞(`1` < `9`)입니다. 그래서 `9` 다음에 `10` 이 오면 순서가 깨진 것으로 보고 `b,10` 줄을 알리며 1 로 끝납니다. 숫자 크기로 검사하려면 `-k2,2n` 처럼 `n` 을 붙여야 합니다.')
b.fill('숫자 크기로 비교하기', '`scores.csv` 의 둘째 칸이 **숫자 크기** 순서로 정렬되어 있는지 검사하려고 합니다. 빈칸을 채우세요.', '5번 실습에서 칸 지정 뒤에 붙인 글자입니다.',
       'sort -c -s -t, -k2,2{0} scores.csv', ['n', 'r', 'f', 'M', 'd'], [0],
       '`n` 은 숫자 크기로 비교합니다. `r` 은 역순, `f` 는 대소문자 무시, `M` 은 월 이름(JAN~DEC), `d` 는 사전 순서(문자·숫자·공백만 비교)입니다.')
b.order('두 목록을 comm 으로 비교하는 순서', '두 서버의 목록 파일 `old.txt` 와 `new.txt` 에서 한쪽에만 있는 줄을 뽑으려고 합니다. 알맞은 순서로 놓으세요.', '`comm` 이 입력에 요구하는 조건을 먼저 확인해야 합니다.',
        ['뽑힌 줄 수를 세어 예상과 맞는지 본다', '`LC_ALL=C comm -3` 으로 한쪽에만 있는 줄을 뽑는다', '`LC_ALL=C sort -c` 로 두 파일이 정렬되어 있는지 검사한다', '정렬이 깨진 파일만 `LC_ALL=C sort` 로 정렬해 새 파일에 저장한다'], [2, 3, 1, 0],
        '`comm` 은 정렬된 입력을 전제하므로 먼저 `sort -c` 로 검사하고, 깨진 파일만 같은 기준으로 정렬해 새 파일로 둡니다(원본은 그대로). 그다음 같은 `LC_ALL` 기준으로 `comm` 을 돌려야 순서가 어긋나지 않고, 마지막에 줄 수를 확인합니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/wait_ready.sh', runs=['rm -f /srv/lab/app.log; /srv/lab/start_app.sh >/dev/null 2>&1 &', "bash /srv/lab/wait_ready.sh /srv/lab/app.log 'server listening on 0.0.0.0:8080' 10; echo rc=$?"], end='tail -f | grep -m1 은 문장이 나온 뒤에도 로그에 다음 줄이 써질 때까지 끝나지 않는다. 짧게 쉬며 되풀이해 보는 것이 단순하고 안전하다', code=r'''
#!/bin/bash
log=$1; msg=$2; limit=$3
end=$((SECONDS + limit))              # SECONDS 는 셸이 켜진 뒤 지난 초
while [ $SECONDS -lt $end ]; do
  #[ 로그에 문장이 있으면 exit 0 한다. 글자 그대로 찾는 grep -qF -- "$msg" "$log" 를 쓴다
  #> -F 가 없으면 문장 속 점이 아무 글자와 맞는다. 파일이 아직 없을 수 있어 오류는 버린다
  if grep -qF -- "$msg" "$log" 2>/dev/null; then exit 0; fi
  #]
  sleep 0.2
done
#[ 시간 안에 나타나지 않았다. 0 이 아닌 코드로 끝낸다
#> 부른 쪽이 종료 코드로 성공과 실패를 가린다
exit 1
#]
'''),
})

if __name__ == '__main__':
    preview(b)
