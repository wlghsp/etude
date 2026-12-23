import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 761: 단원 59(권한·진단·커널 설정 읽기)의 네 번째 짝 실습. 681·711·729 가 다루지 않은 "계정 접근을 막는 설정"을 직접 만져 본다.
# 근거: 커버리지 집계에서 얇은 주제(chattr/lsattr 실습 0개, 로그인 제한·계정 정책 실습 거의 없음, 파일 capability 는 "되돌리기"만 있음).
# 비교한 기존 세트(리눅스 terminal·quiz 전체 + 형제 세트 641~766):
#   681(namei·limits.d·chage 기본값·프로세스 capability 읽기·prlimit·pwck·sudoers.d 읽기), 711(noexec·묵은 그룹·sysctl.d 승자·/proc/PID/io·쓰기 감사·UID≠EUID·
#   파일 capability 를 getcap -r 로 찾아 위험한 것만 되돌리기·listen 백로그), 729(protected_*·strace 로그·sysctl 오타·hosts busy·프로세스 umask·cgroup 메모리·tainted),
#   544(chage -l 읽기·-M/-W/-E·usermod -L/-U·nologin 셸), 542(sudoers 고치기), 543(ACL·setgid), 652(쉘 안 umask 로 파일 만들기), 21·65(쉘 umask 값), 232·21(su -c 쓰기), 549(sshd 설정).
#   chattr/lsattr, pam_faillock, pam_wheel, pam_umask·login.defs UMASK, setcap(주는 쪽)은 위 어디에도 없다 (DB 에서 title/description/solution LIKE 로 확인).
# 새 각도:
#   1) lsattr -R 결과(샘플)에서 root 도 못 바꾸는 속성(변경 불가·추가만 가능)이 붙은 파일 경로만 뽑는 스크립트: 헤더 줄·대문자 속성·이름 속 글자·공백 든 경로가 함정(chattr/lsattr 0개),
#   2) chattr +A 를 폴더에 -R 로 걸어 기존 파일과 앞으로 생길 파일 모두 읽어도 접근 시각이 안 바뀌게 하기(실제 속성이 바뀌고 atime 으로 확인),
#   3) 실제 PAM(su + pam_faillock)에서 비밀번호를 맞춰도 잠긴 한 계정만 faillock 으로 풀고 다른 잠긴 계정은 둔다(전체 삭제 금지),
#   4) faillock.conf 로 "3번 틀리면 20분 잠금" 정책을 맞추고 실제 su 시도로 검증(설정 파일의 값 읽기가 아니라 동작을 본다),
#   5) pam_wheel 로 root 로의 su 를 ops 그룹에 한정하되 일반 계정끼리 su 는 그대로(root_only 함정: 이 옵션이 없으면 모든 su 가 막힌다. 측정함),
#   6) UMASK 를 077 로 바꿔도 su - 에서 0007 이 되는 이유(USERGROUPS_ENAB, 측정함)를 찾아 비공개 그룹 계정과 공용 그룹 계정 모두 0077 로,
#   7) setcap 을 "주는" 쪽: 일반 계정이 소유자만 바꾸게 helper 한 파일에 capability 하나만 붙이기(setuid 금지, 711 은 위험한 capability 를 "되돌리는" 쪽).
# 퀴즈: 성공하면 faillock 실패 기록이 지워지는지(측정), lsattr -d, setcap 작업 순서.
# 샌드박스 한계: visudo·sudo·pamtester 없음(그래서 sudoers 실습은 쓰지 않았다, 681 이 읽기까지), chattr +i/+a 는 Operation not permitted(CAP_LINUX_IMMUTABLE 없음) → 1번은 샘플 출력을 읽는다.
#   chattr +A 는 이 이미지(overlayfs)에서 되지만 파일시스템에 따라 다를 수 있다. PAM 은 su 를 pty 로 구동(script)해 일반 계정에서 비밀번호를 흘려 검증한다. 루트 su 는 pam_rootok 로 통과하므로 반드시 runuser 로 일반 계정에서 시도한다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 체크는 결과를 파일로 받고 상태를 되돌린다. 채점이 쓰는 비밀번호는 채점 명령 안에만 있다.

HELP = r'''try() { ( sleep 0.45; printf '%s\n' "$3" ) | timeout 8 script -qec "runuser -u $1 -- su $2 -c id" /dev/null > /tmp/.try.$2.out 2>&1; tr -d '\r' < /tmp/.try.$2.out > /tmp/.try.$2.txt; grep -q '^uid=' /tmp/.try.$2.txt; }; mkuser() { useradd -m -s /bin/bash "$1" && echo "$1:$1pw" | chpasswd; }; '''
HELP += r'''ftry() { i=0; while [ $i -lt $3 ]; do ( ( sleep 0.45; printf 'x\n' ) | timeout 8 script -qec "runuser -u $1 -- su $2 -c id" /dev/null > /dev/null 2>&1 ) & i=$((i+1)); done; wait; }; '''
HELP += r'''ensure() { n=$(faillock --user "$1" | grep -c TTY); k=0; while [ "$n" -lt "$2" ] && [ $k -lt 1 ]; do k=$((k+1)); try bob "$1" x; n=$(faillock --user "$1" | grep -c TTY); done; }; '''

RESET = (r'''for u in alice bob carol kim lee deploy umk1 umk2 pola polb; do userdel -rf $u >/dev/null 2>&1; done; groupdel ops >/dev/null 2>&1; '''
         r'''rm -rf /srv/lab /run/faillock /usr/local/bin/own-helper /tmp/.try.*; '''
         r'''sed -i 's/^UMASK.*/UMASK 022/;s/^USERGROUPS_ENAB.*/USERGROUPS_ENAB yes/' /etc/login.defs; '''
         r'''sed -i '/^[[:space:]]*\(deny\|unlock_time\|fail_interval\)[[:space:]]*=/d' /etc/security/faillock.conf; mkdir -p /srv/lab; ''')

SU_TAIL = r'''session       required   pam_env.so readenv=1
session       required   pam_env.so readenv=1 envfile=/etc/default/locale
session    optional   pam_mail.so nopen
session    required   pam_limits.so
@include common-account
@include common-session
'''

SU_PLAIN = ("cat > /etc/pam.d/su <<'EOF'\n"
            "# su 서비스의 PAM 설정\n"
            "# root 는 비밀번호 없이 su 할 수 있다\n"
            "auth       sufficient pam_rootok.so\n"
            "\n"
            "# 아래 줄의 주석을 풀면 wheel 그룹 구성원만 su 를 쓸 수 있다.\n"
            "# group=foo 를 붙이면 wheel 대신 foo 그룹을 쓴다.\n"
            "# auth       required   pam_wheel.so\n"
            "\n"
            "@include common-auth\n"
            + SU_TAIL + "EOF\n")

SU_FL = ("cat > /etc/pam.d/su <<'EOF'\n"
         "# su 서비스의 PAM 설정\n"
         "auth       sufficient pam_rootok.so\n"
         "auth       required   pam_faillock.so preauth\n"
         "auth       [success=1 default=ignore] pam_unix.so nullok nodelay\n"
         "auth       [default=die] pam_faillock.so authfail\n"
         "auth       sufficient pam_faillock.so authsucc\n"
         "auth       requisite  pam_deny.so\n"
         "account    required   pam_faillock.so\n"
         + SU_TAIL + "EOF\n")

# ---------- 1 lsattr 샘플
LS_SAMPLE = (RESET + r'''cat > /srv/lab/lsattr.txt <<'EOF'
/srv/app:
--------------e------- /srv/app/config
----i---------e------- /srv/app/license.key
--------------e------- /srv/app/ai-model.bin
-------A------e------- /srv/app/cache
-----a--------e------- /srv/app/audit.log
--------------e------- /srv/app/media
----ia--------e------- /srv/app/billing
------d-------e------- /srv/app/scratch.tmp
----i---------e------- /srv/app/old report.pdf
--------------e------- /srv/app/ia-backup

/srv/app/media:
--------------e------- /srv/app/media/banner.png
----i---------e------- /srv/app/media/logo.png
-------A------e------- /srv/app/media/cache-index
-----a--------e------- /srv/app/media/upload.log

/srv/app/ia-backup:
--------------e------- /srv/app/ia-backup/db.sql
----I---------e------- /srv/app/ia-backup/index
EOF
''')

LS_RUN = (r'''run() { timeout 5 bash /srv/lab/locked.sh "$1" > /tmp/.ls.out 2>/dev/null < /dev/null; grep -v '^[[:space:]]*$' /tmp/.ls.out | sort > /tmp/.ls.got; '''
          r'''perl -ne 'if (/^([-a-zA-Z]{22}) (.+)$/) { ($f, $p) = ($1, $2); print "$p\n" if $f =~ /[ia]/ }' "$1" | sort > /tmp/.ls.exp; [ -s /tmp/.ls.exp ] && cmp -s /tmp/.ls.got /tmp/.ls.exp; r=$?; rm -f /tmp/.ls.out /tmp/.ls.got /tmp/.ls.exp; return $r; }; ''')

LS_GEN = (r'''t=$(date +%s%N); F='--------------e-------'; I='----i---------e-------'; P='-----a--------e-------'; B='----ia--------e-------'; U='-------A------e-------'; D='------d-------e-------'; X='----I---------e-------'; '''
          r'''printf '%s\n' "/data/s$t:" "$F /data/s$t/archive-$t" "$P /data/s$t/tail-$t.log" "$U /data/s$t/cache" "$I /data/s$t/sealed copy $t.txt" "$X /data/s$t/idx" "$B /data/s$t/vault" "$D /data/s$t/tmp" "" "/data/s$t/archive-$t:" "$I /data/s$t/archive-$t/a.key" "$F /data/s$t/archive-$t/data.bin" "$P /data/s$t/archive-$t/audit.log" > /tmp/.ls2.txt; ''')

# ---------- 2 chattr +A
ATIME_SETUP = (RESET + r'''mkdir -p /srv/lab/archive/old; cd /srv/lab/archive; for f in jan.log feb.log mar.log old/2024.log; do echo "$f" > $f; touch -a -d '2020-01-01 00:00:00' $f; done; ''')

ATIME_RESET = r'''D=/srv/lab/archive; for f in $D/jan.log $D/feb.log $D/mar.log $D/old/2024.log; do touch -a -d '2020-01-01 00:00:00' "$f"; done; old() { [ "$(stat -c %X "$1")" -lt 1600000000 ]; }; '''

# ---------- 3 faillock 한 계정
FL_RESET = (RESET + HELP + SU_FL + r'''printf 'deny = 3\nunlock_time = 86400\n' >> /etc/security/faillock.conf; for u in bob kim lee; do mkuser $u; done; '''
            r'''ftry bob kim 3 & ftry bob lee 3 & wait; ensure kim 3; ensure lee 3; rm -f /tmp/.try.*; true''')

# ---------- 4 faillock 정책
FP_SETUP = (RESET + HELP + SU_FL + r'''printf 'deny = 6\nunlock_time = 60\n' >> /etc/security/faillock.conf; for u in bob pola polb; do mkuser $u; done; rm -f /tmp/.try.*; true''')

FP_PRE = r'''rm -f /run/faillock/pola /run/faillock/polb; '''
FP_POST = r'''rm -f /run/faillock/pola /run/faillock/polb /tmp/.try.*; '''

# ---------- 5 pam_wheel
WH_SETUP = (RESET + HELP + SU_PLAIN + r'''groupadd ops; for u in alice bob; do mkuser $u; done; usermod -aG ops alice; echo root:rootpw | chpasswd; true''')

# ---------- 6 umask
UM_SETUP = (RESET + r'''useradd -m -s /bin/bash kim; useradd -m -s /bin/bash -g users lee; ''')
UM_PRE = r'''for u in umk1 umk2; do userdel -rf $u >/dev/null 2>&1; done; useradd -m -s /bin/bash umk1; useradd -m -s /bin/bash -g users umk2; '''
UM_POST = r'''for u in umk1 umk2; do userdel -rf $u >/dev/null 2>&1; done; '''

# ---------- 7 setcap
CAP_SETUP = (RESET + r'''useradd -m -s /bin/bash deploy; cp /usr/bin/chown /usr/local/bin/own-helper; chmod 755 /usr/local/bin/own-helper; setcap -r /usr/local/bin/own-helper 2>/dev/null; mkdir -p /srv/lab/drop; chmod 755 /srv/lab /srv/lab/drop; true''')
CAP_PRE = r'''f=/srv/lab/drop/f$(date +%s%N); : > $f; chown root:root $f; '''

b = SetBuilder(761, '계정 접근 막기 손연습: 못 바꾸는 파일 속성, 접근 시각 속성, 로그인 잠금 풀기와 정책, su 제한, 기본 umask, 파일 capability 한 개',
               '앞 단원에서 읽어 본 권한·계정 설정을 직접 바꿔 봅니다. lsattr 결과에서 root 도 못 바꾸는 파일을 가려내고, chattr 로 접근 시각이 바뀌지 않게 만들고, 비밀번호를 여러 번 틀려 잠긴 계정을 faillock 으로 하나만 풀고, 잠금 정책을 설정 파일로 맞추고, pam_wheel 로 root 로의 su 를 특정 그룹에만 허용하고, 새 로그인 세션의 기본 umask 를 login.defs 로 정하고, 일반 계정에게 setuid 없이 capability 한 개만 주어 봅니다.',
               'linux', '리눅스', 59, 90, '🔒',
               [{"title": "chattr(1)", "url": "https://man7.org/linux/man-pages/man1/chattr.1.html"},
                {"title": "pam_faillock(8)", "url": "https://man7.org/linux/man-pages/man8/pam_faillock.8.html"},
                {"title": "pam_wheel(8)", "url": "https://man7.org/linux/man-pages/man8/pam_wheel.8.html"},
                {"title": "pam_umask(8)", "url": "https://man7.org/linux/man-pages/man8/pam_umask.8.html"},
                {"title": "capabilities(7)", "url": "https://man7.org/linux/man-pages/man7/capabilities.7.html"}], 761)

# 1
b.nt('배포가 Operation not permitted 로 실패하는 파일 목록',
     '배포 도구가 서버의 `/srv/app` 아래 파일을 덮어쓰다 `Operation not permitted` 로 계속 실패합니다. root 인데도 막히는 걸 보면 파일 속성 때문인 듯해, 서버에서 뽑아 둔 `lsattr -R /srv/app` 결과가 `/srv/lab/lsattr.txt` 에 있습니다.\n\n'
     '`/srv/lab/locked.sh` 를 만드세요. **목록 파일 경로를 첫 번째 인자**로 받아, **내용을 바꿀 수 없거나 끝에 덧붙이기만 되는 속성**이 붙은 항목의 **전체 경로**를 한 줄에 하나씩 출력합니다. (파일 하나에 속성이 둘 붙어도 한 번만, 순서는 상관없음)\n\n'
     '채점은 `bash /srv/lab/locked.sh 목록파일` 로 실행하며, 이 목록뿐 아니라 이름과 순서가 다른 다른 목록으로도 시험합니다.',
     '각 줄은 속성을 나타내는 글자 칸과 경로로 이뤄집니다. 글자 칸의 폭은 줄마다 같으니 세어 보세요. 대문자와 소문자는 서로 다른 속성이고, 경로 안의 글자나 폴더 이름 줄(끝이 `:`)에 속지 않게 글자 칸만 보세요. 속성 글자의 뜻은 아래 참고 링크의 chattr(1) 문서에 있습니다.',
     "cat > /srv/lab/locked.sh <<'EOF'\n#!/bin/bash\n# 앞 22자가 속성 칸, 그 뒤 공백 한 칸, 나머지가 경로(공백이 있어도 통째로)\nawk 'length($0) > 23 && substr($0, 1, 22) ~ /^[-a-zA-Z]+$/ && substr($0, 23, 1) == \" \" && substr($0, 1, 22) ~ /[ia]/ { print substr($0, 24) }' \"$1\"\nEOF\nbash /srv/lab/locked.sh /srv/lab/lsattr.txt\n\n"
     "# i = 변경 불가(수정·삭제·이름 바꾸기 모두 막힘), a = 추가만 가능(지우거나 덮어쓸 수 없음). A(접근 시각 안 바꿈)·d(백업 제외)·I(인덱스)는 다른 속성이다. 폴더 이름 줄(끝이 :)은 속성 칸이 아니라서 빠진다",
     LS_SAMPLE,
     [chk('스크립트가 있다', '[ -s /srv/lab/locked.sh ]'),
      chk('주어진 목록에서 경로가 정확하다', LS_RUN + 'run /srv/lab/lsattr.txt'),
      chk('이름과 순서가 다른 목록에서도 정확하다', LS_RUN + LS_GEN + 'run /tmp/.ls2.txt; r=$?; rm -f /tmp/.ls2.txt; exit $r')])

# 2
b.nt('읽어도 마지막 접근 시각이 바뀌지 않게',
     '`/srv/lab/archive` 는 사고 조사용 로그를 모아 둔 폴더입니다. 백업 도구가 읽을 때마다 파일의 **마지막 접근 시각**이 바뀌어 "사람이 마지막으로 열어 본 때"를 알 수 없게 됩니다.\n\n'
     '이 폴더의 **기존 파일**(하위 `old` 폴더 안 파일 포함)을 읽어도 접근 시각이 바뀌지 않게 하고, **앞으로 이 폴더와 `old` 안에 새로 만드는 파일**도 그렇게 되게 하세요. 파일 내용·권한은 건드리지 않습니다.',
     '접근 시각을 갱신하지 말라는 파일 속성이 있습니다(`chattr` 의 사용법 줄에 나오는 글자들 중 하나). 폴더에 걸면 새로 생기는 파일이 이어받지만, 이미 있는 파일에는 따로 걸어야 합니다. 속성은 `lsattr` 로 확인합니다.',
     "chattr -R +A /srv/lab/archive\nlsattr -R /srv/lab/archive\n\n# A 속성은 읽어도 atime 을 갱신하지 않는다. 폴더(와 하위 폴더)에 걸린 A 는 앞으로 생기는 파일이 이어받지만 이미 있는 파일은 -R 로 따로 걸어야 한다. 마운트 옵션 noatime 은 파일시스템 전체에 걸리고 root 마운트 권한이 필요하다",
     ATIME_SETUP,
     [chk('기존 파일을 읽어도 접근 시각이 그대로다', ATIME_RESET + 'lsattr -d $D $D/jan.log $D/feb.log $D/mar.log | cut -c8 | grep -qv A && exit 1; cat $D/jan.log $D/feb.log $D/mar.log > /dev/null; old $D/jan.log && old $D/feb.log && old $D/mar.log'),
      chk('하위 폴더의 기존 파일도 그대로다', ATIME_RESET + 'lsattr -d $D/old $D/old/2024.log | cut -c8 | grep -qv A && exit 1; cat $D/old/2024.log > /dev/null; old $D/old/2024.log'),
      chk('새로 만든 파일도 그대로다', ATIME_RESET + 'n=$(date +%s%N); echo n > $D/n$n.log; echo n > $D/old/n$n.log; touch -a -d "2020-01-01 00:00:00" $D/n$n.log $D/old/n$n.log; cat $D/n$n.log $D/old/n$n.log > /dev/null; '
          'old $D/n$n.log; r1=$?; old $D/old/n$n.log; r2=$?; rm -f $D/n$n.log $D/old/n$n.log; [ $r1 -eq 0 ] && [ $r2 -eq 0 ]'),
      chk('파일 내용이 그대로다', '[ "$(cat /srv/lab/archive/jan.log)" = jan.log ] && [ "$(cat /srv/lab/archive/old/2024.log)" = old/2024.log ]')])

# 3
b.nt('비밀번호가 맞는데 su 가 거부하는 계정 하나만 풀기',
     '일반 계정 `bob`(비밀번호 `bobpw`)에서 `su kim` 을 하면, kim 의 비밀번호(`kimpw`)가 맞는데도 거부된다는 신고가 들어왔습니다. 같은 서버의 `lee`(비밀번호 `leepw`)도 같은 증상이지만, lee 쪽은 누군가 비밀번호를 계속 추측한 흔적이라 **잠긴 채로 두어야** 합니다.\n\n'
     '**kim 만** 다시 `su` 가 되게 하세요. 잠금 설정 자체(`/etc/pam.d/su`, 정책 값)는 바꾸지 마세요.\n\n(root 에서 `su bob` 으로 들어간 뒤 `su kim` 으로 직접 시험해 볼 수 있습니다.)',
     '`/etc/pam.d/su` 를 읽어 어떤 PAM 모듈이 막는지 찾고, 그 모듈과 짝인 도구에 `--help` 를 걸어 기록을 읽고 지우는 방법을 보세요. 모든 계정의 기록을 한꺼번에 지우면 lee 도 풀립니다.',
     "cat /etc/pam.d/su | grep faillock\nfaillock --user kim\nfaillock --user lee\nfaillock --user kim --reset\nfaillock --user lee   # lee 는 그대로\n\n# pam_faillock 은 계정마다 실패 기록 파일(/run/faillock/계정)을 두고 deny 번 이상 쌓이면 unlock_time 동안 막는다. --reset 은 지정한 계정의 기록만 지운다. 디렉터리를 통째로 지우면 lee 의 잠금도 사라진다",
     FL_RESET,
     [chk('kim 이 맞는 비밀번호로 su 가 된다', HELP + 'try bob kim kimpw'),
      chk('lee 는 여전히 잠겨 있다', HELP + 'id lee >/dev/null 2>&1 && [ "$(passwd -S lee | cut -d" " -f2)" = P ] && ! try bob lee leepw && [ "$(faillock --user lee | grep -c TTY)" -ge 1 ]'),
      chk('잠금 설정은 그대로다', 'grep -q "pam_faillock.so preauth" /etc/pam.d/su && grep -q "pam_faillock.so authfail" /etc/pam.d/su && grep -q "^deny = 3" /etc/security/faillock.conf && grep -q "^unlock_time = 86400" /etc/security/faillock.conf')])

# 4
b.nt('3번 틀리면 20분 잠그기',
     '`su` 의 로그인 실패 잠금(pam_faillock)을 쓰고 있는데, 지금은 **6번**을 틀려야 잠기고 풀리는 시간도 짧습니다. 정책을 **연속 3번 틀리면 20분(1200초) 동안 잠금**으로 바꾸세요.\n\n'
     '채점은 일반 계정 `bob` 에서 새 계정으로 `su` 를 시도하는 방식으로, 2번 틀린 뒤 맞는 비밀번호는 통과하고, 3번 틀린 뒤에는 맞는 비밀번호도 거부되며 남은 시간 안내가 20분인지 봅니다.',
     '`/etc/pam.d/su` 에서 잠금 모듈의 줄을 읽어 보세요. 줄에 옵션이 없다면 그 모듈이 읽는 설정 파일이 `/etc/security` 어딘가에 있습니다. 새로 쓴 값이 이전 값 뒤에 오는지, 파일 안의 같은 이름 줄이 여러 개일 때 어느 쪽이 쓰이는지도 직접 시험해 보세요.',
     "grep faillock /etc/pam.d/su\ngrep -v '^#' /etc/security/faillock.conf | grep .\nsed -i 's/^deny = .*/deny = 3/;s/^unlock_time = .*/unlock_time = 1200/' /etc/security/faillock.conf\ngrep -v '^#' /etc/security/faillock.conf | grep .\n\n# PAM 줄에 옵션이 없으면 /etc/security/faillock.conf 의 deny(틀린 횟수), unlock_time(초)를 읽는다. 일반 계정에서 su 를 직접 3번 틀려 보면 '20 minutes left to unlock' 안내가 나온다",
     FP_SETUP,
     [chk('기준 횟수 미만이면 통과하고, 기준 횟수에서 잠기며 남은 시간이 맞다 (실제 su 시도)',
          HELP + FP_PRE + '( ftry bob pola 2; try bob pola polapw; echo $? > /tmp/.try.rcA ) & ( ftry bob polb 3; ensure polb 3; try bob polb polbpw; echo $? > /tmp/.try.rcB ) & wait; '
          'a=$(cat /tmp/.try.rcA); b=$(cat /tmp/.try.rcB); m=$(sed -n "s/.*(\\([0-9][0-9]*\\) minutes left to unlock).*/\\1/p" /tmp/.try.polb.txt | head -n 1); ' + FP_POST +
          '[ "$a" = 0 ] && [ "$b" != 0 ] && [ -n "$m" ] && [ "$m" -ge 19 ] && [ "$m" -le 20 ]'),
      chk('잠금 모듈 줄은 그대로 남아 있다', 'grep -q "pam_faillock.so preauth" /etc/pam.d/su && grep -q "pam_faillock.so authfail" /etc/pam.d/su')])

# 5
b.nt('root 로 su 는 ops 그룹만',
     '지금은 `su` 로 root 가 되려는 사람이 누구든 root 비밀번호(`rootpw`)만 알면 됩니다. root 로의 `su` 를 **`ops` 그룹 구성원만** 하게 만드세요. `alice`(비밀번호 `alicepw`)는 ops 소속이고 `bob`(비밀번호 `bobpw`)은 아닙니다.\n\n'
     '단, 일반 계정끼리의 `su`(예: bob 이 `su alice`)는 **지금처럼** 되어야 합니다. 계정의 그룹·비밀번호나 `su` 파일의 실행 권한은 바꾸지 마세요.',
     '`/etc/pam.d/su` 에 주석으로 남은 줄 중 그룹으로 제한하는 모듈이 있습니다. 그대로 켜면 지금 su 를 쓰는 모든 경우에 적용됩니다. 모듈 옵션은 아래 참고 링크의 pam_wheel(8) 문서에 있습니다. 시험은 root 에서 `su alice` 로 들어간 뒤 `su -` 로 하면 됩니다.',
     "sed -i 's/^# auth       required   pam_wheel.so$/auth       required   pam_wheel.so use_uid root_only group=ops/' /etc/pam.d/su\ngrep -n pam_wheel /etc/pam.d/su\n\n# pam_wheel 은 group= 으로 그룹을 바꾸고 use_uid 로 실제 호출한 사람의 계정을 본다. root_only 가 없으면 목표 계정이 누구든 검사해서 bob 이 su alice 도 못 한다(Permission denied). root_only 는 목표가 root 일 때만 검사한다",
     WH_SETUP,
     [chk('ops 소속 alice 는 root 로 su 가 된다', HELP + 'try alice root rootpw'),
      chk('ops 가 아닌 bob 은 root 로 su 가 안 된다', HELP + '! try bob root rootpw'),
      chk('일반 계정끼리의 su 는 그대로 된다', HELP + 'try bob alice alicepw'),
      chk('허용 기준은 지정한 그룹이다', HELP + 'usermod -aG ops bob; try bob root rootpw; r=$?; gpasswd -d bob ops >/dev/null 2>&1; [ $r -eq 0 ]')])

# 6
b.nt('UMASK 를 바꿨는데 새 세션은 다른 값',
     '팀 서버의 새 로그인 세션(`su -` 로 들어갔을 때)의 기본 umask 를 **077**로 정하려 합니다. 이 서버는 계정 `kim` 이 자기 이름의 전용 그룹을 쓰고, `lee` 는 공용 그룹 `users` 를 씁니다.\n\n'
     '`kim`·`lee` 뿐 아니라 **앞으로 만드는 어떤 계정**이 `su - 계정 -c umask` 로 들어가도 `0077` 이 나오게 하세요. 계정별 `.profile`·`.bashrc` 를 고치는 방식은 새 계정에 적용되지 않습니다.',
     '`/etc/login.defs` 의 UMASK 만 바꿔서 두 계정에 `su - 계정 -c umask` 를 해 보세요. 결과가 같지 않다면, 같은 파일의 다른 줄이 값에 영향을 주는 것입니다(주석을 읽어 보세요).',
     "sed -i 's/^UMASK.*/UMASK 077/' /etc/login.defs\nsu - kim -c umask    # 0007 (전용 그룹 계정은 그룹 칸이 소유자와 같아진다)\nsu - lee -c umask    # 0077\nsed -i 's/^USERGROUPS_ENAB.*/USERGROUPS_ENAB no/' /etc/login.defs\nsu - kim -c umask    # 0077\n\n# USERGROUPS_ENAB yes 이면 계정 이름과 같은 전용 그룹을 쓰는 사용자에게는 umask 의 그룹 칸을 소유자 칸과 같게 맞춘다(077 → 007). 전용 그룹이 있어 공유가 쉬운 용도이며, 077 을 원하면 꺼야 한다. 부작용: USERGROUPS_ENAB no 뒤에는 useradd 가 전용 그룹을 만들지 않아 새 계정의 기본 그룹이 users(gid 100)가 된다. 전용 그룹을 유지하려면 login.defs 대신 PAM 줄에 `pam_umask.so umask=077 nousergroups` 처럼 옵션을 주는 방법도 있다",
     UM_SETUP,
     [chk('새 계정(전용 그룹 기본값)이 0077 이다', UM_PRE + '[ "$(su - umk1 -c umask 2>/dev/null)" = 0077 ]; r=$?; ' + UM_POST + 'exit $r'),
      chk('공용 그룹을 쓰는 새 계정도 0077 이다', UM_PRE + '[ "$(su - umk2 -c umask 2>/dev/null)" = 0077 ]; r=$?; ' + UM_POST + 'exit $r'),
      chk('kim 과 lee 도 0077 이다', '[ "$(su - kim -c umask 2>/dev/null)" = 0077 ] && [ "$(su - lee -c umask 2>/dev/null)" = 0077 ]')])

# 7
b.nt('일반 계정이 소유자를 바꾸게, 권한은 하나만',
     '배포 계정 `deploy` 가 root 소유 파일의 **소유자를 바꿔야** 하는데 sudo 는 쓸 수 없습니다. `/usr/local/bin/own-helper` 는 `chown` 을 복사해 둔 프로그램입니다.\n\n'
     '이 파일 **하나에만** 필요한 capability **딱 한 개**를 붙여 `deploy` 가 `own-helper deploy 파일` 로 `/srv/lab/drop` 안의 root 소유 파일을 자기 소유로 바꿀 수 있게 하세요. setuid 비트(`chmod u+s`)는 쓰지 말고, 원래 `chown` 에는 아무것도 붙이지 마세요.',
     'capability 이름은 `cap_` 으로 시작하며, 지금 이 서버에서 쓸 수 있는 목록은 `capsh` 로 볼 수 있습니다. 붙이는 도구의 사용법은 `--help` 를 보고, 붙은 값은 읽는 도구로 확인하세요. 값 뒤에 붙는 글자(e, p, i)의 뜻도 확인하세요.',
     "capsh --print | head -3\nsetcap cap_chown+ep /usr/local/bin/own-helper\ngetcap /usr/local/bin/own-helper\n# deploy 로 시험\nrunuser -u deploy -- /usr/local/bin/own-helper deploy /srv/lab/drop/test 2>&1 | head -n 1\n\n# 소유자를 바꾸는 권한은 CAP_CHOWN 이다. 실행 파일에는 permitted(p)와 effective(e)가 모두 있어야 프로세스가 그 권한을 실제로 쓴다. setuid root 는 그 프로그램에 root 의 모든 권한을 주는 것이라 capability 한 개와 위험도가 다르다",
     CAP_SETUP,
     [chk('own-helper 에는 capability 가 정확히 한 개 붙어 있다', 'c=$(getcap /usr/local/bin/own-helper 2>/dev/null | sed "s/^[^ ]* //"); echo "$c" | grep -Eq "^cap_[a-z_]+[=+][eip]+$"'),
      chk('deploy 가 소유자를 바꿀 수 있다', CAP_PRE + 'timeout 8 runuser -u deploy -- /usr/local/bin/own-helper deploy $f > /dev/null 2>&1; [ "$(stat -c %U $f)" = deploy ]; r=$?; rm -f $f; exit $r'),
      chk('setuid 도, 원본 chown 의 변경도 없다', '[ "$(( $(stat -c %a /usr/local/bin/own-helper) / 1000 ))" -eq 0 ] && [ -z "$(getcap /usr/bin/chown /bin/chown 2>/dev/null)" ] && cmp -s /usr/local/bin/own-helper /usr/bin/chown'),
      chk('붙은 권한이 이 작업에 필요한 그것이다', 'getcap /usr/local/bin/own-helper 2>/dev/null | sed "s/^[^ ]* //" | grep -Eq "^cap_chown[=+][eip]+$"')])

# 8
b.choice('성공한 뒤의 실패 기록', '`su` 에 pam_faillock 이 걸려 있고 `deny = 3` 입니다. 일반 계정에서 kim 의 비밀번호를 **2번 틀린 뒤 3번째에 맞게** 입력해 `su` 에 성공했습니다. 그 직후 `faillock --user kim` 의 실패 기록은?', '`faillock` 의 도움말과 `/etc/pam.d/su` 의 faillock 줄을 떠올려 보세요. 성공한 인증이 모듈의 어느 줄을 지나는지 보면 됩니다.',
         ['기록이 모두 지워져, 이후 다시 처음부터 센다', '2건이 그대로 남아, 다음 한 번만 틀려도 잠긴다', '기록이 남지만 Valid 가 아니게 표시된다', '잠금 시간(unlock_time)이 지나기 전까지 남는다'], 0,
         '인증이 성공하면 `pam_faillock.so authsucc` 줄이 그 계정의 기록을 비웁니다(직접 시험해 보면 `faillock --user kim` 에 항목이 남지 않습니다). 그래서 "연속으로 틀린 횟수"만 잠금에 쓰이고, 틀리고 맞히기를 반복하는 사용자는 잠기지 않습니다. 반대로 맞는 비밀번호를 입력해도 이미 잠겨 있으면 거부되므로 3번 실습처럼 관리자가 `--reset` 으로 풀어야 합니다.')

# 9
b.fill('폴더 자신의 속성만 보기', '`/srv/app` 은 폴더입니다. 그 안의 파일들이 아니라 **폴더 자신**의 속성 한 줄만 보려고 합니다. 빈칸을 채우세요.', '폴더를 "펼치지 말고" 폴더 자신만 보라는 옵션입니다. 2번 실습에서 속성을 확인하는 데 쓴 도구입니다.',
       'lsattr {0} /srv/app', ['-d', '-a', '-R', '-l'], [0],
       '`lsattr` 는 폴더를 주면 안의 항목을 나열합니다. `-d` 를 주면 폴더 자신의 속성 한 줄만 보여 줍니다(`ls -ld` 와 같은 용도). `-a` 는 `.` 로 시작하는 숨김 항목까지, `-R` 은 하위 폴더까지, `-l` 은 속성을 긴 이름으로 보여 줍니다.')

# 10
b.order('일반 계정에 capability 한 개 주는 순서', '`/usr/local/bin/own-helper` 에 capability 를 주어 일반 계정이 쓰게 합니다. 원본 `chown` 에는 아무것도 붙이지 않습니다. 무엇이 필요한지 정하는 일이 맨 처음입니다.', '원본을 건드리지 않으려면 어떤 준비가 필요할지, 확인은 언제 하는 게 좋을지 생각해 보세요.',
        ['setcap 으로 사본에 정한 capability 를 붙인다', '값이 의도대로인 것을 확인한 사본을 일반 계정으로 실행해 본다', 'getcap 으로 사본에 붙은 값을 읽어 확인한다', '프로그램이 어떤 권한을 필요로 하는지 정한다', '원본 프로그램을 사본으로 복사해 둔다'], [3, 4, 0, 2, 1],
        '먼저 필요한 권한을 하나로 좁히고(이 실습에서는 소유자 변경), 사본에만 붙이도록 사본을 만들어 둡니다(붙일 대상이 있어야 setcap 을 쓸 수 있고, 원본 chown 에 붙이면 모든 사용자의 chown 이 권한을 얻습니다). setcap 뒤에 getcap 으로 값이 의도대로(한 개, e·p 포함) 붙었는지 읽고, 확인된 사본을 마지막에 일반 계정으로 실행해 실제로 동작하는지 봅니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/locked.sh', runs=['bash /srv/lab/locked.sh /srv/lab/lsattr.txt'], end='이 속성은 root 도 막는다. chattr -i 파일 (a 속성이면 chattr -a 파일) 로 풀고 배포한 뒤 다시 거는 것이 순서다', code=r'''
#!/bin/bash
# lsattr 의 한 줄은 "속성칸 경로" 모양이다. 폴더 머리글(/srv/app/x:)과 빈 줄도 섞여 있다
while IFS= read -r line; do
  attr=${line%% *}            # 첫 공백 앞: 속성 칸
  path=${line#* }             # 첫 공백 뒤: 경로 (공백이 있어도 그대로)
  # 속성 칸이 아닌 줄(머리글, 빈 줄)은 건너뛴다. 속성 칸은 - 와 영문자로만 되어 있다
  [[ $attr =~ ^[-a-zA-Z]{20,}$ ]] || continue
  #[ attr 에 i 나 a 가 들어 있으면 path 를 출력한다. [[ $attr == *[ia]* ]] 로 본다
  #> i 는 아무것도 바꿀 수 없음, a 는 덧붙이기만 됨이다. 대문자 A 는 접근 시각을 적지 않는다는 다른 속성이다
  if [[ $attr == *[ia]* ]]; then printf '%s\n' "$path"; fi
  #]
done < "$1"
'''),
})

if __name__ == '__main__':
    preview(b)
