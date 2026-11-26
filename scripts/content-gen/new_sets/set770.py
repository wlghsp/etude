import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 770: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습. "같은 명령이 쉘을 어떻게 시작했느냐에 따라 달라지는" 사고를 실제 계정(ops·dev)으로 재현해 고친다.
# 근거: 쉘 시작 방식(로그인/비로그인, 대화형/비대화형, su 와 su -)·.bash_profile 이 DB 에 실습 0개.
# 비교한 기존 세트(리눅스 terminal·quiz 전체 + 형제 세트 641~768):
#   350(export 로 자식에게 넘기기·env/printenv·PATH 뒤에 붙이기·PATH 순서와 command -v·VAR=값 한 번만·unset·rc 파일 source·alias/unalias): 같은 PATH·export 주제지만 전부 "현재 쉘/한 파일 source" 안에서만 한다.
#   10(/etc/profile.d 에 변수·PATH 등록), 644(~/.bashrc 에 영구 변수, 새 대화형 bash 로 확인·순서 퀴즈): 이 세트는 "어떤 시작 방식에서 어느 파일이 읽히는가" 쪽이고, 계정을 바꿔 가며 비대화형 로그인에서 확인한다.
#   232(kim 으로 su - -c id -un)·761(su 거부 계정·pam_wheel·UMASK 의 su - 값): su 로 명령 한 줄 실행/접근 차단. 여기는 su 와 su - 가 환경을 다루는 방식 차이를 러너 스크립트로 고친다.
#   728(cron 흉내 환경에서 스크립트 고치기)·165/642/123(cron PATH 퀴즈): "스크립트를 고쳐" 최소 환경을 견디게 한다. 여기는 스크립트가 아니라 "시작 파일"과 "러너의 호출 방식"을 고친다.
#   739(스크립트 안의 alias)·204(alias 퀴즈): alias 는 쓰지 않는다. 710(source 뒷정리, 환경 변수 빠짐 점검)·692(sh 와 bash 문법)·660/479(스크립트 문법)과도 다른 상황.
# 새 각도(6개):
#   1) ~/.profile 에 PATH 를 넣었는데 ~/.bash_profile 이 있어 읽히지 않는 계정: su - ops -c 로 도구를 찾게 하되 .bash_profile 의 기존 변수는 유지,
#   2) 시작 파일 맨 위의 안내 문구가 비대화형 로그인 출력(CSV)에 섞인다: 대화형 로그인에서는 문구를 유지하고 비대화형에서는 조용하게,
#   3) 러너가 su(대시 없음)로 작업을 돌려 로그인 환경(APP_HOME·TEAM)은 없고 root 의 DEPLOY_TOKEN 만 새는 문제: 러너의 호출 방식을 고친다,
#   4) 지금 쉘이 로그인/대화형인지 판정하는 source 용 조각: bash -c/-lc/-ic/-lic 와 su - 로 채점 ($0 로는 -lc 를 못 맞힌다),
#   5) 공용 /etc/profile.d 가 넣는 프록시 변수를 ops 로그인에서만 없애기: 읽는 순서(공용 → 개인)를 추적해 개인 파일에서 unset, 공용 파일·dev 계정은 그대로,
#   6) .bashrc 에 PATH 를 이어 붙여 쉘을 겹쳐 열수록 같은 폴더가 쌓인다: 몇 번 읽혀도 한 번만 들어가게.
# 퀴즈: 새 프로필 파일을 만든 뒤 이미 열려 있던 쉘과 새 로그인의 차이(choice), BASH_ENV(fill), 로그인 쉘이 시작 파일을 읽는 순서(order).
# 샌드박스 한계: systemd·ssh·sudo·PAM 환경 로딩(/etc/environment, pam_env)이 없어 "서비스 관리자/ssh 로 들어온 세션"은 su - 와 러너 스크립트로 흉내 낸다.
#   대화형 로그인은 script 로 pty 를 붙여 su - ops 를 열어 확인한다. 학습자는 root (etude-linux, Ubuntu 22.04, bash 5.1).

USERS = r'''pkill -u ops 2>/dev/null; pkill -u dev 2>/dev/null; userdel -r ops 2>/dev/null; userdel -r dev 2>/dev/null
rm -rf /srv/lab /opt/ops-tools /tmp/.g /etc/profile.d/10-app.sh /etc/profile.d/20-net.sh /tmp/.t*
mkdir -p /srv/lab
useradd -m -s /bin/bash ops'''

TOOLS = r'''mkdir -p /opt/ops-tools/bin
printf '#!/bin/sh\necho dbcheck ok\n' > /opt/ops-tools/bin/dbcheck
chmod 755 /opt/ops-tools/bin/dbcheck'''

# 1
T1 = USERS + "\n" + TOOLS + r'''
printf '\n# dbcheck 도구 경로\nexport PATH="$PATH:/opt/ops-tools/bin"\n' >> /home/ops/.profile
printf '# 이전 서버에서 옮겨 온 설정\nexport SITE=seoul-dc\n' > /home/ops/.bash_profile
chown ops:ops /home/ops/.profile /home/ops/.bash_profile'''
ENV1 = 'su - ops -c env > /tmp/.t1e 2>&1 </dev/null; '

# 2
EXPORT_SH = '#!/bin/bash\necho "id,name,dept"\necho "1,kim,infra"\necho "2,lee,db"\n'
T2 = USERS + "\n" + r'''cat > /srv/lab/export.sh <<'EOF'
#!/bin/bash
echo "id,name,dept"
echo "1,kim,infra"
echo "2,lee,db"
EOF
chmod 755 /srv/lab/export.sh
{ echo 'echo "== 운영 서버 접속: 변경 전 승인 필수 =="'; cat /home/ops/.bashrc; } > /tmp/.rc.new
cat /tmp/.rc.new > /home/ops/.bashrc; rm -f /tmp/.rc.new'''
MD5_EXPORT = hashlib.md5(EXPORT_SH.encode()).hexdigest()

# 3
JOB = '#!/bin/bash\necho "user=$(id -un)"\necho "APP_HOME=${APP_HOME:-none}"\necho "TEAM=${TEAM:-none}"\necho "DEPLOY_TOKEN=${DEPLOY_TOKEN:-none}"\n'
MD5_JOB = hashlib.md5(JOB.encode()).hexdigest()
T3 = USERS + "\n" + r'''echo 'export APP_HOME=/opt/app' > /etc/profile.d/10-app.sh
echo 'export TEAM=platform' >> /home/ops/.profile
mkdir -p /srv/lab/jobs
cat > /srv/lab/runjob.sh <<'EOF'
#!/bin/bash
# 스케줄러(root)가 호출하는 작업 러너: 작업은 ops 계정으로 돌린다.
su ops -c "$1"
EOF
chmod 755 /srv/lab/runjob.sh
cat > /srv/lab/jobs/envreport.sh <<'EOF'
#!/bin/bash
echo "user=$(id -un)"
echo "APP_HOME=${APP_HOME:-none}"
echo "TEAM=${TEAM:-none}"
echo "DEPLOY_TOKEN=${DEPLOY_TOKEN:-none}"
EOF
chmod 755 /srv/lab/jobs/envreport.sh'''

# 5
T5 = USERS + r'''
useradd -m -s /bin/bash dev
cat > /etc/profile.d/20-net.sh <<'EOF'
# 사내 프록시 (모든 로그인 쉘 공통)
export HTTP_PROXY=http://proxy.example.com:3128
export HTTPS_PROXY=http://proxy.example.com:3128
export http_proxy=$HTTP_PROXY
EOF
printf 'export TEAM=platform\nexport HTTP_PROXY=http://198.51.100.7:3128\n' >> /home/ops/.profile
printf 'export HTTPS_PROXY=http://198.51.100.7:3128\n' >> /home/ops/.bashrc'''
NET_SH = '# 사내 프록시 (모든 로그인 쉘 공통)\nexport HTTP_PROXY=http://proxy.example.com:3128\nexport HTTPS_PROXY=http://proxy.example.com:3128\nexport http_proxy=$HTTP_PROXY\n'
MD5_NET = hashlib.md5(NET_SH.encode()).hexdigest()

# 6
T6 = USERS + "\n" + TOOLS + r'''
echo 'export PATH="$PATH:/opt/ops-tools/bin"' >> /home/ops/.bashrc'''
NEST = r'''rm -rf /tmp/.g; mkdir -p /tmp/.g; chmod 777 /tmp/.g
echo 'PATH=$PATH:/marker/bin bash -i /tmp/.g/l1.sh' > /tmp/.g/start.sh
echo 'bash -i /tmp/.g/l2.sh' > /tmp/.g/l1.sh
echo 'bash -i /tmp/.g/l3.sh' > /tmp/.g/l2.sh
echo 'echo "$PATH" > /tmp/.g/p.txt' > /tmp/.g/l3.sh
timeout 10 su - ops -c 'sh /tmp/.g/start.sh' >/dev/null 2>&1 </dev/null; '''

b = SetBuilder(770, '쉘 시작 방식에 따라 달라지는 환경 손연습: .bash_profile 이 가린 PATH, 비대화형에 섞인 안내 문구, su 와 su - 의 환경, 로그인·대화형 판정, 공용 설정 덮어쓰기, 겹쳐 열수록 길어지는 PATH',
               '"내 터미널에서는 되는데 다른 계정이나 스크립트·러너로 돌리면 안 된다"는 사고를 ops·dev 계정으로 직접 재현해서 고칩니다. ~/.profile 에 적은 PATH 가 ~/.bash_profile 때문에 읽히지 않는 계정, 안내 문구 때문에 CSV 첫 줄이 깨지는 비대화형 로그인, su 와 su - 가 환경을 다르게 넘기는 러너, 지금 쉘이 로그인·대화형인지 알려 주는 조각, 공용 /etc/profile.d 설정을 한 계정에서만 덮어쓰기, 쉘을 겹쳐 열수록 쌓이는 PATH 를 다룹니다.',
               'linux', '리눅스', 55, 90, '🐚',
               [{"title": "Bash: Bash Startup Files", "url": "https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html"},
                {"title": "su(1)", "url": "https://man7.org/linux/man-pages/man1/su.1.html"},
                {"title": "Bash: Is this Shell Interactive?", "url": "https://www.gnu.org/software/bash/manual/html_node/Is-this-Shell-Interactive_003f.html"}], 770)

# 1
b.nt('ops 로 로그인해서 돌리는 작업만 dbcheck 를 못 찾는다',
     '`/opt/ops-tools/bin/dbcheck` 는 야간 점검 도구입니다. 사람이 `ops` 로 들어가 쓸 때는 되는데, 작업 스케줄러가 쓰는 방식인 `su - ops -c dbcheck` 로 돌리면 `command not found` 가 납니다. `ops` 의 `~/.profile` 에는 이 폴더를 PATH 에 붙이는 줄이 이미 들어 있는데도 그렇습니다.\n\n`su - ops -c dbcheck` 가 동작하게 고치세요. 조건: ① PATH 에 이 폴더를 넣어서 해결하고(복사나 링크로 때우지 않기), ② `ops` 로그인 때 원래 설정되던 변수 `SITE` 는 계속 설정되어야 하고, ③ 기본 PATH 는 그대로 있어야 합니다.',
     '로그인 쉘 bash 는 시작할 때 읽는 개인 파일을 정해진 차례로 찾습니다. 지금 `ops` 의 홈에 어떤 파일들이 있는지, 그중 실제로 읽히는 것이 무엇인지부터 확인해 보세요(`bash -lx` 로 읽는 과정을 볼 수도 있습니다).',
     "su - ops -c dbcheck   # command not found\nls -la /home/ops   # .bash_profile 과 .profile 이 둘 다 있다\ncat /home/ops/.bash_profile\n# bash 는 로그인 때 ~/.bash_profile, ~/.bash_login, ~/.profile 중 처음 있는 한 파일만 읽는다.\n# .bash_profile 이 있어서 .profile 은 통째로 건너뛰어졌다. .bash_profile 에서 .profile 을 불러 준다.\necho '[ -f \"$HOME/.profile\" ] && . \"$HOME/.profile\"' >> /home/ops/.bash_profile\nsu - ops -c dbcheck\nsu - ops -c 'echo $SITE'\n\n# 대안: .profile 의 PATH 줄을 .bash_profile 로 옮기기, .bash_profile 의 SITE 줄을 .profile 로 옮기고 .bash_profile 지우기",
     T1, [chk('ops 로그인으로 도구가 실행된다', ENV1.replace('env ', 'dbcheck ', 1) + '[ "$(cat /tmp/.t1e)" = "dbcheck ok" ]'),
          chk('PATH 에 도구 폴더가 들어 있다 (복사·링크로 때우지 않았다)', ENV1 + 'grep "^PATH=" /tmp/.t1e | cut -d= -f2- | tr : "\\n" | grep -qx /opt/ops-tools/bin'),
          chk('기존 로그인 설정(SITE)이 그대로다', ENV1 + 'grep -qx SITE=seoul-dc /tmp/.t1e'),
          chk('기본 PATH 는 유지된다', ENV1 + 'grep "^PATH=" /tmp/.t1e | cut -d= -f2- | tr : "\\n" | grep -qx /usr/bin && grep "^PATH=" /tmp/.t1e | cut -d= -f2- | tr : "\\n" | grep -qx /usr/local/bin && grep "^PATH=" /tmp/.t1e | cut -d= -f2- | tr : "\\n" | grep -qx /sbin')])

# 2
b.nt('내보낸 CSV 첫 줄에 안내 문구가 섞인다',
     '`/srv/lab/export.sh` 는 CSV 를 출력하는 내보내기 스크립트입니다. 야간 작업은 `ops` 계정으로 `su - ops -c /srv/lab/export.sh > /srv/lab/out.csv` 처럼 실행해 파일로 받는데, 결과 파일의 맨 윗줄에 CSV 가 아닌 안내 문구가 섞여 들어가 다음 단계가 깨집니다. 사람이 `ops` 로 로그인할 때는 그 안내 문구가 **계속 보여야** 합니다.\n\n`ops` 계정의 설정을 고치세요. `export.sh` 와 다른 설정은 건드리지 않습니다. 채점은 표준 출력과 오류를 합쳐서 받은 결과가 `export.sh` 를 직접 돌린 것과 똑같은지, 그리고 사람이 로그인하는 터미널에서는 안내 문구가 나오는지 봅니다.',
     '안내 문구가 어디에서 출력되는지 찾아야 합니다. 비대화형 로그인 쉘이 어떤 파일을 따라가는지 살펴보세요.',
     "su - ops -c /srv/lab/export.sh | head -2   # 첫 줄이 안내 문구\ngrep -n '운영 서버' /home/ops/.bashrc   # .profile 이 .bashrc 를 불러온다\n# 안내 문구 줄을 대화형일 때만 출력하도록 감싼다\nsed -i '1d' /home/ops/.bashrc\nprintf '%s\\n' 'case $- in *i*) echo \"== 운영 서버 접속: 변경 전 승인 필수 ==\" ;; esac' > /tmp/new && cat /home/ops/.bashrc >> /tmp/new && cat /tmp/new > /home/ops/.bashrc && rm /tmp/new\nsu - ops -c /srv/lab/export.sh\n\n# $- 에 i 가 있으면 대화형 쉘이다. [ -t 1 ] (출력이 터미널일 때) 도 같은 목적으로 쓴다. echo 를 >&2 로 돌려도 stdout 은 깨끗해지지만 오류 출력에는 계속 섞인다",
     T2, [chk('내보내기 스크립트가 바뀌지 않았다', '[ "$(md5sum < /srv/lab/export.sh | cut -d" " -f1)" = "' + MD5_EXPORT + '" ]'),
          chk('ops 로그인으로 받은 결과가 직접 실행한 결과와 똑같다 (오류 출력 포함)', 'su - ops -c /srv/lab/export.sh > /tmp/.t2a 2>&1 </dev/null; /srv/lab/export.sh > /tmp/.t2b 2>&1; cmp -s /tmp/.t2a /tmp/.t2b'),
          chk('사람이 로그인하는 터미널에서는 안내 문구가 보인다', "printf 'exit\\n' | timeout 10 script -qec 'su - ops' /dev/null > /tmp/.t2i 2>&1; grep -qF '운영 서버 접속' /tmp/.t2i"),
          chk('.bashrc 의 나머지 설정은 남아 있다', 'grep -q HISTCONTROL /home/ops/.bashrc && grep -q "alias ll=" /home/ops/.bashrc')])

# 3
b.nt('러너로 돌린 작업에 APP_HOME 이 비고 root 의 토큰이 보인다',
     '`/srv/lab/runjob.sh 작업경로` 는 root 의 스케줄러가 호출하는 작업 러너이고, 작업은 `ops` 계정으로 돌립니다. 시험은 `DEPLOY_TOKEN=abc /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh` 처럼 합니다(스케줄러 환경에는 root 의 `DEPLOY_TOKEN` 이 들어 있습니다). 지금은 작업이 보는 `APP_HOME` 과 `TEAM` 이 비어 있고, 오히려 root 의 `DEPLOY_TOKEN` 이 `ops` 의 작업에 그대로 보입니다.\n\n**`/srv/lab/runjob.sh` 만 고쳐서** 작업이 `ops` 로 실행되고, `ops` 가 직접 로그인했을 때와 같은 환경(`APP_HOME`, `TEAM` 이 설정된 상태)에서 돌며, `DEPLOY_TOKEN` 은 보이지 않게 하세요. `/etc/profile.d` 나 `ops` 의 설정 파일, `envreport.sh` 는 건드리지 않습니다. 채점은 다른 작업 파일과 바뀐 `APP_HOME` 값으로도 돌려 봅니다.',
     '`su` 는 옵션에 따라 호출한 쪽의 환경을 얼마나 가져가는지, 그리고 대상 계정의 시작 파일을 읽는지가 달라집니다. `su --help` 에서 환경과 관련된 옵션을 찾아보세요.',
     "DEPLOY_TOKEN=abc /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh   # APP_HOME=none, TEAM=none, DEPLOY_TOKEN=abc\nsed -i 's/^su ops -c/su - ops -c/' /srv/lab/runjob.sh\nDEPLOY_TOKEN=abc /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh\n\n# su ops 는 호출한 쪽 환경을 거의 그대로 가져가고 대상의 로그인 파일(/etc/profile.d, ~/.profile)은 읽지 않는다.\n# su - ops (= su -l)는 환경을 비우고 ops 의 로그인 쉘로 시작해 시작 파일을 읽는다. runuser -l ops -c 도 같다",
     T3, [chk('러너가 작업을 ops 로 돌린다', 'DEPLOY_TOKEN=t$(date +%s%N) timeout 10 /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh > /tmp/.t3a 2>&1 </dev/null; grep -qx user=ops /tmp/.t3a'),
          chk('작업에서 APP_HOME 과 TEAM 이 보인다', 'DEPLOY_TOKEN=t$(date +%s%N) timeout 10 /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh > /tmp/.t3a 2>&1 </dev/null; grep -qx APP_HOME=/opt/app /tmp/.t3a && grep -qx TEAM=platform /tmp/.t3a'),
          chk('root 의 DEPLOY_TOKEN 은 작업에 보이지 않는다', 'DEPLOY_TOKEN=t$(date +%s%N) timeout 10 /srv/lab/runjob.sh /srv/lab/jobs/envreport.sh > /tmp/.t3a 2>&1 </dev/null; grep -qx DEPLOY_TOKEN=none /tmp/.t3a'),
          chk('다른 작업 파일과 바뀐 설정값에도 그대로 반영된다',
              'trap \'echo "export APP_HOME=/opt/app" > /etc/profile.d/10-app.sh; rm -f /tmp/.t3job.sh\' EXIT TERM INT; v=/opt/x$(date +%s%N); echo "export APP_HOME=$v" > /etc/profile.d/10-app.sh; '
              'printf \'#!/bin/bash\\necho "h=$APP_HOME u=$(id -un) t=${DEPLOY_TOKEN:-none}"\\n\' > /tmp/.t3job.sh; chmod 755 /tmp/.t3job.sh; '
              'DEPLOY_TOKEN=x$(date +%s%N) setsid timeout -k 1 10 /srv/lab/runjob.sh /tmp/.t3job.sh > /tmp/.t3b 2>&1 </dev/null & g=$!; wait $g; kill -KILL -- -$g 2>/dev/null; echo "export APP_HOME=/opt/app" > /etc/profile.d/10-app.sh; '
              '[ "$(cat /tmp/.t3b)" = "h=$v u=ops t=none" ]'),
          chk('공용 설정과 작업 파일, ops 설정은 그대로다', '[ "$(cat /etc/profile.d/10-app.sh)" = "export APP_HOME=/opt/app" ] && grep -qx "export TEAM=platform" /home/ops/.profile && [ "$(md5sum < /srv/lab/jobs/envreport.sh | cut -d" " -f1)" = "' + MD5_JOB + '" ]')])

# 4
M4 = USERS
H4 = "E='env -i PATH=/usr/bin:/bin HOME=/tmp/.nohome'; mkdir -p /tmp/.nohome; "
b.nt('지금 쉘이 어떻게 시작됐는지 알려 주는 조각',
     '여러 서버의 시작 파일에 넣어 둘 확인용 조각 `/srv/lab/mode.sh` 를 만드세요. 쉘에서 이 파일을 `source`(`. /srv/lab/mode.sh`) 하면, 그 쉘이 **로그인 쉘인지**, **대화형인지**를 한 줄로 출력해야 합니다. 형식은 `login=yes interactive=no` 처럼 `login=` 값과 `interactive=` 값을 공백으로 이어 한 줄이고, 값은 각각 `yes` 또는 `no` 입니다.\n\n채점은 bash 를 로그인/비로그인, 대화형/비대화형의 네 가지 방식으로 시작해 이 파일을 `source` 해 보고, `ops` 의 로그인 쉘에서도 해 봅니다. (`bash -c` 로 시작한 쉘의 `$0` 은 `bash` 로 보입니다. 이 값만 믿으면 안 됩니다.)',
     '쉘은 자기가 어떤 모드로 시작됐는지 알려 주는 옵션과 특수 변수를 갖고 있습니다. 쉘 매뉴얼에서 찾아보세요.',
     "cat > /srv/lab/mode.sh <<'EOF'\nl=no; shopt -q login_shell && l=yes\ni=no; case $- in *i*) i=yes ;; esac\necho \"login=$l interactive=$i\"\nEOF\nbash -c '. /srv/lab/mode.sh'\nbash -lc '. /srv/lab/mode.sh'\nbash -ic '. /srv/lab/mode.sh' 2>/dev/null\nsu - ops -c '. /srv/lab/mode.sh'\n\n# login_shell 은 bash -l 이나 이름 앞의 - 로 시작했을 때 켜지고, $- 의 i 는 대화형일 때 들어간다. [ -t 0 ] 는 터미널 연결 여부일 뿐 대화형이 아니다",
     M4, [chk('로그인도 대화형도 아닌 bash 에서 맞게 출력한다', H4 + '$E bash -c ". /srv/lab/mode.sh" > /tmp/.t4 2>/dev/null </dev/null; [ "$(cat /tmp/.t4)" = "login=no interactive=no" ]'),
          chk('로그인 쉘이지만 대화형이 아닐 때 맞게 출력한다', H4 + '$E bash -lc ". /srv/lab/mode.sh" > /tmp/.t4 2>/dev/null </dev/null; [ "$(cat /tmp/.t4)" = "login=yes interactive=no" ]'),
          chk('대화형이지만 로그인 쉘이 아닐 때 맞게 출력한다', H4 + '$E bash -ic ". /srv/lab/mode.sh" > /tmp/.t4 2>/dev/null </dev/null; [ "$(cat /tmp/.t4)" = "login=no interactive=yes" ]'),
          chk('로그인이면서 대화형일 때 맞게 출력한다', H4 + '$E bash -lic ". /srv/lab/mode.sh" > /tmp/.t4 2>/dev/null </dev/null; [ "$(cat /tmp/.t4)" = "login=yes interactive=yes" ]'),
          chk('ops 계정의 로그인으로 넘겨도 맞게 출력한다', 'su - ops -c ". /srv/lab/mode.sh" > /tmp/.t4 2>/dev/null </dev/null; [ "$(cat /tmp/.t4)" = "login=yes interactive=no" ]')])

# 5
b.nt('ops 야간 배치의 접속이 사내 프록시에 막힌다',
     '`ops` 의 야간 배치(`su - ops -c ...`)는 인터넷에 **직접** 나가야 하는데, 환경에 프록시 변수가 들어와 사내 프록시로 가다가 막힙니다. 한편 `dev` 계정은 계속 사내 프록시를 써야 합니다.\n\n`su - ops -c env` 의 결과에 프록시 관련 변수(`HTTP_PROXY`, `HTTPS_PROXY`, `http_proxy` 등 대소문자 무관)가 **하나도 없게** 하세요. 조건: ① `dev` 의 로그인 환경은 지금 그대로, ② 모든 계정이 같이 쓰는 공용 설정 파일은 바꾸지 않기, ③ `ops` 의 다른 로그인 설정(`TEAM` 변수)은 유지.',
     '변수가 환경에 들어오기까지 어떤 파일들이 어떤 순서로 읽히는지 따라가 보세요. `bash -lx` 로 읽는 과정을 보거나, 프록시 변수가 적힌 파일을 `grep -r` 로 찾을 수 있습니다. 파일 한 곳의 줄을 지우는 것만으로 끝나는지 확인해야 합니다.',
     "su - ops -c env | grep -i proxy\ngrep -rin proxy /etc/profile /etc/profile.d /home/ops\n# 공용 /etc/profile.d 가 먼저 설정하고, 개인 ~/.profile 이 나중에 한 번 더 덮어쓴다. 개인 줄만 지워도 공용 값이 남는다.\n# ~/.bashrc 의 줄은 비대화형 로그인에서는 읽히지 않는다. 개인 파일의 마지막에서 변수를 없앤다.\nsed -i '/HTTP_PROXY/d' /home/ops/.profile\necho 'unset HTTP_PROXY HTTPS_PROXY http_proxy' >> /home/ops/.profile\nsu - ops -c env | grep -ci proxy\nsu - dev -c env | grep -i proxy\n\n# 읽는 순서는 /etc/profile → /etc/profile.d/*.sh → 개인 파일이라 나중에 읽히는 개인 파일이 이긴다",
     T5, [chk('ops 로그인 환경에 프록시 변수가 없다', 'su - ops -c env > /tmp/.t5o 2>&1 </dev/null; ! grep -qi proxy /tmp/.t5o'),
          chk('ops 의 다른 로그인 설정은 남아 있다', 'su - ops -c env > /tmp/.t5o 2>&1 </dev/null; grep -qx TEAM=platform /tmp/.t5o && grep -q "^PATH=.*/usr/bin" /tmp/.t5o'),
          chk('dev 의 로그인 환경은 그대로 프록시를 쓴다', 'su - dev -c env > /tmp/.t5d 2>&1 </dev/null; grep -qx HTTP_PROXY=http://proxy.example.com:3128 /tmp/.t5d && grep -qx HTTPS_PROXY=http://proxy.example.com:3128 /tmp/.t5d && grep -qx http_proxy=http://proxy.example.com:3128 /tmp/.t5d'),
          chk('공용 설정 파일은 바뀌지 않았다', '[ "$(md5sum < /etc/profile.d/20-net.sh | cut -d" " -f1)" = "' + MD5_NET + '" ]')])

# 6
b.nt('쉘을 겹쳐 열수록 PATH 가 길어진다',
     '`ops` 로 로그인해 작업하다가 `bash` 를 겹쳐 열 때마다(`vim` 의 `:sh`, 작업 중 새 쉘 등) `echo $PATH` 끝에 `/opt/ops-tools/bin` 이 한 번씩 더 붙습니다. 겹쳐 열어도 이 폴더가 PATH 에 **정확히 한 번만** 들어 있게 `ops` 의 설정을 고치세요. 이미 PATH 에 있던 다른 항목은 하나도 잃지 않아야 하고(PATH 를 통째로 새로 쓰지 않기), 어떤 항목도 중복되면 안 됩니다.\n\n채점은 `ops` 의 로그인에서 PATH 에 임시 폴더를 하나 더하고 `bash -i` 를 세 번 겹쳐 연 뒤, 맨 안쪽 쉘의 PATH 를 봅니다.',
     'PATH 줄이 어느 파일에 있고, 그 파일이 언제 읽히는지 살펴보세요.',
     "tail -3 /home/ops/.bashrc\n# 방법 1: 이미 들어 있으면 더하지 않는다 (몇 번 읽혀도 같은 결과)\nsed -i '$d' /home/ops/.bashrc\ncat >> /home/ops/.bashrc <<'EOF'\ncase \":$PATH:\" in *:/opt/ops-tools/bin:*) ;; *) export PATH=\"$PATH:/opt/ops-tools/bin\" ;; esac\nEOF\n# 방법 2: 로그인 때 한 번만 읽히는 ~/.profile 로 옮긴다 (환경 변수는 자식 쉘이 물려받는다)\n\n# 비로그인 대화형 bash 는 PATH 를 물려받은 채 .bashrc 를 또 읽는다. 그래서 \"덧붙이기\" 만 있으면 읽힐 때마다 쌓인다",
     T6, [chk('겹쳐 연 쉘에서 도구 폴더가 PATH 에 한 번만 있다', NEST + '[ "$(tr : "\\n" < /tmp/.g/p.txt | grep -cx /opt/ops-tools/bin)" = 1 ]'),
          chk('이전 PATH 항목(임시 폴더 포함)이 한 번씩 그대로 남아 있다', NEST + '[ "$(tr : "\\n" < /tmp/.g/p.txt | grep -cx /marker/bin)" = 1 ] && tr : "\\n" < /tmp/.g/p.txt | grep -qx /usr/bin && tr : "\\n" < /tmp/.g/p.txt | grep -qx /usr/local/bin'),
          chk('PATH 에 중복 항목이 없다', NEST + '[ -s /tmp/.g/p.txt ] && [ -z "$(tr : "\\n" < /tmp/.g/p.txt | sort | uniq -d)" ]')])

# 7
b.choice('방금 만든 프로필 파일은 어느 쉘에 보일까',
         'root 로 로그인해 터미널을 열어 둔 상태에서 `/etc/profile.d/flag.sh` 에 `export FLAG=on` 한 줄을 새로 만들었습니다(이 터미널에는 `FLAG` 가 없습니다). 같은 터미널에서 ① 바로 `echo "[$FLAG]"` ② 새로 `bash -lc \'echo "[$FLAG]"\'` 를 실행하면 어떻게 나올까요?',
         '이미 떠 있는 쉘과 방금 새로 시작하는 쉘이 시작 파일을 읽는 시점이 어떻게 다른지 생각해 보세요.',
         ['① [] 로 비어 있다  ② [on] 이 나온다', '① [on] 이 나온다  ② [on] 이 나온다', '① [] 로 비어 있다  ② [] 로 비어 있다', '① [on] 이 나온다  ② [] 로 비어 있다'], 0,
         '① 은 파일이 생기기 전에 이미 시작한 쉘이라 시작 파일을 다시 읽지 않으므로 FLAG 가 없습니다(바로 쓰려면 `source` 로 읽어야 합니다). ② 는 새로 시작한 로그인 쉘이라 /etc/profile 이 /etc/profile.d 의 파일을 읽어 값이 보입니다.')
# 8
b.fill('비대화형 쉘이 읽는 파일 지정하기', '`bash -c` 나 스크립트처럼 비대화형으로 시작한 bash 도 시작할 때 읽게 만들 파일을 환경 변수로 지정할 수 있습니다. 빈칸을 채우세요.', '일반 시작 파일(.bashrc 등)은 비대화형 쉘이 읽지 않습니다. 쉘 매뉴얼의 "Bash Startup Files" 에서 비대화형 쉘 항목을 보세요.',
       '{0}=/etc/team/funcs.sh bash -c \'log_info hi\'', ['BASH_ENV', 'ENV', 'BASHRC', 'PROMPT_COMMAND', 'BASH_PROFILE'], [0],
       '비대화형 bash 는 `BASH_ENV` 가 가리키는 파일이 있으면 시작할 때 읽습니다(측정: BASH_ENV 는 읽고 ENV 는 읽지 않았습니다). `ENV` 는 sh 의 대화형 쉘 쪽이고, BASHRC·BASH_PROFILE 은 그런 변수가 없으며, PROMPT_COMMAND 는 프롬프트 직전에 실행할 명령입니다.')
# 9
b.order('로그인 쉘이 시작 파일을 읽는 차례', 'Ubuntu 기본 설정의 `ops` 계정(개인 파일은 `~/.profile` 과 `~/.bashrc` 만 있음)이 로그인 쉘 bash 로 시작할 때 실행되는 단계입니다. 규칙은 둘입니다. 한 파일이 다른 파일을 불러오면 불러온 파일은 그 줄에서 실행되고, 끝나면 불러온 파일로 돌아옵니다. 시스템 전체 설정은 개인 설정보다 먼저 적용되어 개인 설정이 덮어쓸 수 있습니다. 앞에서 뒤로 놓으세요.', '불러오는 쪽과 불러와지는 쪽, 시스템과 개인이라는 두 규칙만 적용하면 됩니다.',
        ['~/.bashrc 가 실행된다 (~/.profile 이 불러옴)', '/etc/profile.d/*.sh 가 실행된다 (/etc/profile 이 불러옴)', '/etc/profile 이 시작된다', '~/.profile 이 시작된다'], [2, 1, 3, 0],
        '/etc/profile 이 먼저 시작되어 그 안에서 /etc/profile.d 의 파일들을 실행합니다. 시스템 설정이 끝나면 개인 파일 ~/.profile 이 시작되고, 그 안의 줄이 ~/.bashrc 를 불러와 실행합니다(~/.bash_profile 이 있었다면 ~/.profile 은 읽히지 않습니다).')

if __name__ == '__main__':
    preview(b)
