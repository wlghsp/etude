import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 681: 단원 59(권한·진단·커널 설정 읽기)의 짝 실습. 퀴즈로만 본 권한 거부 진단·sudoers 읽기·계정 정책·커널 값 읽기를 컨테이너(루트, 비특권 도구만)에서 직접 해 본다.
# 비교한 기존 세트(리눅스 terminal 전체 + 형제 세트 643~677): 10·16·65·75·124·515·517(chmod/chown/Permission denied 3종: 소유자·모드·그룹),
#   21·232(usermod -aG·su -c), 542(visudo 오타 고치기·%ops 위임·명령 하나로 좁히기), 543(setfacl·setgid·sticky), 544(chage -l 읽기·shadow 에서 최대 사용일 뽑기),
#   548(ulimit -n 재현·/proc/PID/fd), 550(sysctl 키 하나 읽기·키↔/proc/sys 대응·sysctl.d 영구 파일), 652(setuid 점검), 658·661(아무나 쓰는 파일), 676(tar -tv 권한 읽기).
# 새 각도: 1) 심볼릭 링크(current -> app/releases/v3) 너머의 실제 경로를 namei -l 로 풀어 막힌 구간 두 곳(한 곳은 통과 권한 x, 한 곳은 그룹 소유)을 찾아 서로 다른 방법으로 고치기(517:4 는 링크 없는 단일 윗길 막힘이라 겹치지 않음), 2) limits.d 파일 직접 쓰기+파서 검증(548 은 쉘 ulimit 만),
#   3) login.defs 기본값은 새 계정에만 적용 → 기존 계정은 chage(544 는 읽기만), 4) 기준 파일과 /proc/sys 현재값 비교 보고서(550 은 값 하나·파일 하나),
#   5) capsh --decode 로 프로세스 capability 읽고 net_raw 가진 것만 끄기(capability 터미널 없음), 6) prlimit 로 돌고 있는 프로세스의 한도 올리기(재시작 없이),
#   7) pwck -r 로 passwd 형식 파일의 문제 계정 찾기, 8) sudoers.d 를 읽어 "실제로 암호 없이 전권"인 계정 가려내기(그룹 풀기·마지막 일치·점 있는 파일 무시).
# 샌드박스 한계: setfacl/getfacl/visudo/sudo 없음, chattr +i 는 Operation not permitted(CAP_LINUX_IMMUTABLE 없음)라 쓰지 않았다. 루트는 DAC_OVERRIDE 가 있어 권한 실험은 runuser -u kim 으로 한다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 체크는 결과를 파일로 받고 상태를 되돌린다.

PL = r'''use strict; my %h; my $e = 0; my $f = shift; open(my $fh, "<", $f) or die "cannot open $f\n"; my $n = 0;
while (<$fh>) { $n++; chomp; s/^\s+//; next if /^#/ || /^$/; my @a = split /\s+/;
  if (@a != 4 || $a[1] !~ /^(soft|hard|-)$/ || $a[2] !~ /^(nofile|nproc|core|memlock|stack|cpu|as|fsize|data|rss|locks|sigpending|msgqueue|nice|priority|rtprio|maxlogins)$/ || $a[3] !~ /^(\d+|unlimited|infinity)$/) { print "ERROR line $n: $_\n"; $e = 1; next }
  my $k = "$a[0] $a[2]"; $h{$k}{soft} = $a[3] if $a[1] ne "hard"; $h{$k}{hard} = $a[3] if $a[1] ne "soft"; }
for my $k (sort keys %h) { my ($s, $d) = ($h{$k}{soft}, $h{$k}{hard});
  if (defined $s && defined $d && $s =~ /^\d+$/ && $d =~ /^\d+$/ && $s > $d) { print "ERROR $k: soft > hard\n"; $e = 1 }
  printf "%s soft=%s hard=%s\n", $k, $s // "unset", $d // "unset"; }
exit $e;
'''

USERS = "for u in kim alice bob carol dave old1 newbie; do userdel -r $u >/dev/null 2>&1; done; groupdel ops >/dev/null 2>&1; groupdel dev >/dev/null 2>&1; groupdel deploy >/dev/null 2>&1"
CLEAN = ("for f in /srv/lab/*.pid; do kill -9 $(cat $f) 2>/dev/null; done; " + USERS +
         "; rm -rf /srv/lab /var/lib/.lab /etc/security/limits.d/90-worker.conf /tmp/*.txt /tmp/.*.exp /tmp/.lim.out; "
         "sed -i 's/^PASS_MAX_DAYS.*/PASS_MAX_DAYS\\t99999/' /etc/login.defs; mkdir -p /srv/lab /var/lib/.lab")

PATHSET = CLEAN + ("; useradd -m kim; groupadd deploy; mkdir -p /srv/lab/app/releases/v3/conf; echo port=8080 > /srv/lab/app/releases/v3/conf/app.conf; echo topsecret > /srv/lab/app/releases/secret.key"
                   "; ln -s app/releases/v3 /srv/lab/current; chmod -R go+rX /srv/lab/app; chmod 750 /srv/lab/app/releases; chmod 600 /srv/lab/app/releases/secret.key"
                   "; chown root:deploy /srv/lab/app/releases/v3/conf; chmod 750 /srv/lab/app/releases/v3/conf")

LIMITS = CLEAN + "; cat > /var/lib/.lab/limits-parse.pl <<'EOF'\n" + PL + "EOF\ncp /var/lib/.lab/limits-parse.pl /srv/lab/limits-lint.pl"

AGING = CLEAN + "; useradd -m old1"

BASE = CLEAN + ("; SW=$(cat /proc/sys/vm/swappiness); OC=$(cat /proc/sys/vm/overcommit_memory); PM=$(cat /proc/sys/kernel/pid_max); NO=$(cat /proc/sys/fs/nr_open)"
                "; PR=$(tr '\\t' ' ' < /proc/sys/net/ipv4/ip_local_port_range); PA=${PR% *}; PB=${PR#* }"
                "; T=$(date +%s); d1=$((T%5)); d2=$(( (d1 + 1 + (T/5)%4) % 5 ))"
                "; mk() { if [ $1 -eq $d1 ] || [ $1 -eq $d2 ]; then v=$4; else v=$3; fi; printf '%s%s%s\\n' \"$2\" \"$5\" \"$v\"; }"
                "; { echo '# 운영 표준 커널 값'; mk 0 vm.swappiness $SW $((SW+1)) ' = '; mk 1 vm.overcommit_memory $OC $(((OC+1)%3)) '='; mk 2 kernel.pid_max $PM $((PM-1)) ' = '"
                "; mk 3 net.ipv4.ip_local_port_range \"$PR\" \"$((PA+1)) $PB\" ' = '; mk 4 fs.nr_open $NO $((NO-1)) '  =  '; } > /srv/lab/baseline.conf")

CAPS = CLEAN + ("; D=cap_chown,cap_dac_override,cap_fowner,cap_fsetid,cap_kill,cap_mknod,cap_sys_chroot,cap_setfcap,cap_audit_write"
                "; R=$(( $(date +%s) % 3 )); i=0"
                "; for n in a b c; do X=$D,cap_net_raw; [ $i -eq $R ] && X=$D; [ $i -eq 2 ] && X=$X,cap_net_bind_service"
                "; setsid capsh --drop=$X -- -c \"exec sleep 310$i\" </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/svc-$n.pid"
                "; [ $i -eq $R ] && echo $! > /var/lib/.lab/rawpid; i=$((i+1)); done; sleep 1")

LOADER = CLEAN + ("; printf '#!/bin/bash\\nulimit -Sn 64\\nwhile true; do sleep 1; done\\n' > /srv/lab/loader.sh"
                  "; setsid bash /srv/lab/loader.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/loader.pid; sleep 1"
                  "; P=$(cat /srv/lab/loader.pid); echo $P $(awk '{print $22}' /proc/$P/stat) > /var/lib/.lab/loader.id")

PWSAMPLE = CLEAN + ("; mkdir -p /srv/lab/home/app1 /srv/lab/home/app2 /srv/lab/home/app3 /srv/lab/home/app5 /srv/lab/home/app6; cat > /srv/lab/passwd.sample <<'EOF'\n"
                    "app1:x:2001:100::/srv/lab/home/app1:/bin/bash\napp2:x:2002:100::/srv/lab/home/app2:/bin/zsh\napp3:x:2003:100::/srv/lab/home/app3:/usr/sbin/nologin\n"
                    "app4:x:2004:100::/srv/lab/home/app4:/bin/bash\napp5:x:2005:5555::/srv/lab/home/app5:/bin/bash\napp6:x:2006:100::/srv/lab/home/app6:/bin/sh\nEOF")

SUDO = CLEAN + ("; groupadd ops; groupadd dev; useradd -m -G ops alice; useradd -m -G ops bob; useradd -m -G dev carol; useradd -m dave; mkdir -p /srv/lab/sudoers.d; cd /srv/lab/sudoers.d"
                "; printf '# 운영팀\\n%%ops ALL=(ALL) NOPASSWD: ALL\\n' > 10-ops"
                "; printf '%%dev ALL=(ALL) NOPASSWD: /usr/bin/systemctl restart app\\n' > 20-dev"
                "; printf 'dave ALL=(ALL) NOPASSWD:ALL\\n' > 30-dave"
                "; printf '#erin ALL=(ALL) NOPASSWD: ALL\\nerin ALL=(ALL) ALL\\n' > 40-erin"
                "; printf 'bob ALL=(ALL) PASSWD: ALL\\n' > 50-bob"
                "; printf 'frank ALL=(ALL) NOPASSWD: ALL\\n' > 95-frank.old")

ALIVE = 'alive() { [ -d /proc/$1 ] && ! grep -q "^State:.*Z" /proc/$1/status; }; '

b = SetBuilder(681, '권한 거부·계정 정책·커널 값 직접 진단: 막힌 경로 구간, limits.d, 비밀번호 기본값, 커널 값 비교, 프로세스 권한, 한도 올리기',
               '앞 단원에서 읽기로 본 권한·sudoers·계정 정책·커널 설정을 터미널에서 직접 진단합니다. 경로 중간 폴더에서 막힌 접근을 찾아 통과 권한만 열고, 자원 한도 파일을 쓰고 파서로 확인하고, 비밀번호 기본값이 새 계정에만 적용된다는 것을 확인하고, 기준 파일과 현재 커널 값을 비교해 어긋난 항목을 찾고, 프로세스가 가진 capability 를 읽어 과한 것을 끄고, 돌고 있는 프로세스의 파일 한도를 올리고, passwd 형식 파일의 문제 계정과 실제로 암호 없이 전권을 가진 sudo 계정을 가려냅니다.',
               'linux', '리눅스', 59, 153, '🩺',
               [{"title": "namei(1)", "url": "https://man7.org/linux/man-pages/man1/namei.1.html"},
                {"title": "limits.conf(5)", "url": "https://man7.org/linux/man-pages/man5/limits.conf.5.html"},
                {"title": "capabilities(7)", "url": "https://man7.org/linux/man-pages/man7/capabilities.7.html"},
                {"title": "prlimit(1)", "url": "https://man7.org/linux/man-pages/man1/prlimit.1.html"}], 3)

# 1
b.nt('링크 너머 막힌 구간 두 곳 찾기',
     '배포 폴더는 `/srv/lab/current` 라는 **심볼릭 링크**로 열립니다. 일반 사용자 `kim` 이 `/srv/lab/current/conf/app.conf` 를 읽으려 하면 `Permission denied` 가 납니다. 파일 자체의 모드는 괜찮습니다. (루트는 권한을 무시하니 `runuser -u kim -- cat 파일` 로 kim 입장에서 확인하세요)\n\n1. 링크를 풀었을 때 kim 을 막는 폴더가 **두 곳**입니다. 두 폴더의 **실제 경로**(링크 이름이 아니라 풀린 경로)를 한 줄씩, 정렬해서 `/tmp/blockers.txt` 에 저장하세요.\n2. 고치세요. 한 곳은 kim 이 폴더 안을 `ls` 로 **훑어보지는 못하고 통과만** 하게, 다른 한 곳은 폴더 모드는 그대로 두고 **그룹 소속**으로 풀어야 합니다(kim 이 속하게 할 그룹은 폴더의 그룹입니다). `secret.key` 는 계속 못 읽어야 하고, 아무나 쓸 수 있는 폴더·파일이 생기면 안 됩니다.',
     '경로를 구간마다 풀어 모드와 소유자를 보여 주는 도구가 있습니다(`namei --help`). 링크는 가리키는 곳까지 따라가며 보여 줍니다. 폴더의 "들어가기"와 "목록 보기"는 다른 비트입니다.',
     "runuser -u kim -- cat /srv/lab/current/conf/app.conf   # Permission denied\nnamei -l /srv/lab/current/conf/app.conf\nprintf '/srv/lab/app/releases\\n/srv/lab/app/releases/v3/conf\\n' > /tmp/blockers.txt\nchmod o+x /srv/lab/app/releases\nusermod -aG deploy kim\nrunuser -u kim -- cat /srv/lab/current/conf/app.conf\n\n# namei 는 current -> app/releases/v3 링크를 따라가 실제 구간을 보여 준다. releases(750 root:root)는 others 에 x 가 없어 o+x 로 통과만 열고(ls 는 계속 막힘), conf(750 root:deploy)는 others 가 아니라 그룹으로 열리므로 kim 을 deploy 그룹에 넣는다",
     PATHSET, [chk('막고 있는 두 폴더를 저장했다', '[ "$(sed "s#/\\$##" /tmp/blockers.txt 2>/dev/null | grep . | sort -u | tr "\\n" " ")" = "/srv/lab/app/releases /srv/lab/app/releases/v3/conf " ]'),
               chk('kim 이 링크로 파일을 읽을 수 있다', 'runuser -u kim -- cat /srv/lab/current/conf/app.conf >/dev/null 2>&1'),
               chk('releases 는 목록을 볼 수 없고 secret.key 도 못 읽는다', '! runuser -u kim -- ls /srv/lab/app/releases >/dev/null 2>&1 && ! runuser -u kim -- cat /srv/lab/app/releases/secret.key >/dev/null 2>&1'),
               chk('conf 는 그룹으로만 열려 있다', 'm=$(stat -c %a /srv/lab/app/releases/v3/conf); [ "${m#??}" = 0 ] && id -nG kim | grep -qw deploy'),
               chk('아무나 쓸 수 있는 항목이 없다', '[ -z "$(find /srv/lab/app -perm -0002 ! -type l)" ]')])
# 2
b.nt('limits.d 파일 쓰고 파서로 검증하기',
     '배치 작업이 `Too many open files` 로 죽습니다. 로그인 때 적용되는 자원 한도를 파일로 남기세요. `/etc/security/limits.d/90-worker.conf` 를 만들어\n\n- 사용자 `worker`: 열 수 있는 파일 수(`nofile`) **soft 4096, hard 8192**\n- 그룹 `batch`: 프로세스 수(`nproc`) **hard 200** 만 (soft 는 두지 않음)\n\n을 적으세요. `/srv/lab/limits-lint.pl 파일경로` 를 돌리면 이 파일이 어떻게 해석되는지(유효 soft/hard)와 오류가 나옵니다. 채점도 같은 해석으로 합니다.',
     '한 줄은 "대상 종류 항목 값" 네 칸입니다. 대상이 그룹이면 이름 앞에 붙이는 기호가 있습니다(`/etc/security/limits.conf` 의 주석 예시). 먼저 파서를 돌려 오류가 없는지 확인하세요.',
     "cat > /etc/security/limits.d/90-worker.conf <<'EOF'\nworker soft nofile 4096\nworker hard nofile 8192\n@batch hard nproc 200\nEOF\nperl /srv/lab/limits-lint.pl /etc/security/limits.d/90-worker.conf\n\n# 형식은 domain type item value. 그룹은 @이름. soft 는 지금 적용되는 값, hard 는 사용자가 스스로 올릴 수 있는 상한. soft 가 hard 보다 크면 오류",
     LIMITS, [chk('파일이 있고 파서 오류가 없다', '[ -f /etc/security/limits.d/90-worker.conf ] && perl /var/lib/.lab/limits-parse.pl /etc/security/limits.d/90-worker.conf > /tmp/.lim.out 2>&1'),
              chk('worker 의 파일 수 한도가 맞다', 'perl /var/lib/.lab/limits-parse.pl /etc/security/limits.d/90-worker.conf 2>/dev/null | grep -qx "worker nofile soft=4096 hard=8192"'),
              chk('batch 그룹의 프로세스 수 한도가 맞다', 'perl /var/lib/.lab/limits-parse.pl /etc/security/limits.d/90-worker.conf 2>/dev/null | grep -qx "@batch nproc soft=unset hard=200"')])
# 3
b.nt('비밀번호 기본값은 새 계정에만',
     '보안 정책이 바뀌어 비밀번호 최대 사용일을 **90일**로 줄이기로 했습니다. 기본값은 `/etc/login.defs` 의 `PASS_MAX_DAYS` 에 있고 지금은 99999 입니다. 이미 만들어 둔 계정 `old1` 이 있습니다.\n\n1. 앞으로 만드는 계정에 90일이 적용되게 기본값을 바꾸세요.\n2. 새 계정 `newbie` 를 홈 폴더와 함께 만드세요.\n3. 이미 있는 `old1` 도 90일로 맞추세요.',
     '`login.defs` 는 계정을 만드는 순간에 읽혀 shadow 파일에 복사됩니다. 이미 만든 계정의 값을 바꾸는 명령은 따로 있습니다(`chage --help`).',
     "sed -i 's/^PASS_MAX_DAYS.*/PASS_MAX_DAYS\\t90/' /etc/login.defs\nuseradd -m newbie\nchage -M 90 old1\nchage -l old1 | grep Maximum\nchage -l newbie | grep Maximum\n\n# useradd 는 만들 때의 login.defs 값을 /etc/shadow 에 복사한다. 그래서 기본값을 바꿔도 old1 은 그대로라 chage -M 으로 따로 바꾼다",
     AGING, [chk('기본값 파일이 90일이다', '[ "$(grep -cE "^PASS_MAX_DAYS" /etc/login.defs)" = 1 ] && grep -qE "^PASS_MAX_DAYS[[:space:]]+90[[:space:]]*$" /etc/login.defs'),
             chk('새 계정 newbie 가 90일이다', '[ "$(getent shadow newbie | cut -d: -f5)" = 90 ]'),
             chk('기존 계정 old1 도 90일이다', '[ "$(getent shadow old1 | cut -d: -f5)" = 90 ]'),
             chk('기본값을 바꾼 뒤에 newbie 를 만들었다', 'a=$(stat -c %y /etc/login.defs); b=$(stat -c %y /home/newbie); [ "$(printf "%s\\n%s\\n" "$a" "$b" | sort | head -1)" = "$a" ]')])
# 4
b.nt('기준 파일과 현재 커널 값 비교하기',
     '`/srv/lab/baseline.conf` 는 운영 표준 커널 값 목록입니다(`키 = 값`, `#` 은 주석). 이 서버의 **현재 값과 다른 항목의 키**만 한 줄에 하나씩 `/tmp/drift.txt` 에 저장하세요. (정렬해서, 값은 쓰지 않고 키만)\n\n기준 파일은 줄마다 `=` 앞뒤 공백이 제각각이고, 값이 여러 칸인 항목은 칸 사이 구분 글자도 다를 수 있습니다. 커널 값을 **바꾸지는 마세요**(보고서만 만듭니다).',
     '키의 점(`.`)을 `/` 로 바꾸면 `/proc/sys` 아래 파일 경로가 되고, `sysctl -n 키` 도 값만 보여 줍니다. 비교 전에 공백을 같은 모양으로 맞춰야 합니다.',
     "grep -v '^#' /srv/lab/baseline.conf | grep . | while IFS='=' read k v; do\n  k=$(echo $k); v=$(echo $v)\n  c=$(sysctl -n $k | tr -s ' \\t' ' ')\n  [ \"$v\" = \"$c\" ] || echo $k\ndone | sort > /tmp/drift.txt\ncat /tmp/drift.txt\n\n# echo $k 를 따옴표 없이 쓰면 앞뒤·중복 공백이 정리된다. 포트 범위처럼 탭으로 나오는 값도 tr 로 공백 하나로 맞춘 뒤 비교한다",
     BASE, [chk('드리프트 목록을 저장했다', '[ -s /tmp/drift.txt ]'),
            chk('다른 항목만 정확히 골랐다',
                'grep -v "^[[:space:]]*#" /srv/lab/baseline.conf | grep . | while IFS="=" read k v; do k=$(echo $k); v=$(echo $v); c=$(tr -s " \\t" " " < /proc/sys/$(echo $k | tr . /) | sed "s/ $//"); [ "$v" = "$c" ] || echo $k; done | sort > /tmp/.drift.exp; '
                '[ -s /tmp/.drift.exp ] && [ "$(sed "s/[[:space:]]//g" /tmp/drift.txt | grep . | sort -u)" = "$(cat /tmp/.drift.exp)" ]')])
# 5
b.nt('capability 읽어 net_raw 가진 서비스 끄기',
     '컨테이너에서 서비스 `svc-a`, `svc-b`, `svc-c` 가 돌고 있습니다(PID 는 `/srv/lab/svc-이름.pid`). 모두 루트로 뜨지만 각자 일부 capability 만 가집니다. 보안 점검에서 **원시 소켓을 열 수 있는 `cap_net_raw` 를 가진 서비스는 하나뿐이어야 한다**고 지적됐습니다. 이름만 봐서는 알 수 없으니 각 프로세스의 capability 를 읽어, `cap_net_raw` 를 가진 서비스 **하나만 종료**하세요. 나머지는 계속 돌아야 합니다.',
     '`/proc/PID/status` 의 Cap 으로 시작하는 줄 중 실제로 효력이 있는 것은 어느 줄일까요? 16진수 값은 `capsh` 로 이름으로 풀 수 있습니다.',
     "for n in a b c; do p=$(cat /srv/lab/svc-$n.pid); e=$(grep CapEff /proc/$p/status | cut -f2); echo svc-$n $p $(capsh --decode=$e); done\nfor n in a b c; do p=$(cat /srv/lab/svc-$n.pid); capsh --decode=$(grep CapEff /proc/$p/status | cut -f2) | grep -q cap_net_raw && kill $p; done\n\n# CapEff = 지금 실제로 쓸 수 있는 capability 비트. CapPrm(허용 집합)·CapBnd(상한)는 보통 더 넓거나 같다. 이 실습에서는 셋이 같아 어느 줄을 읽어도 되지만, 실제 판단은 CapEff 로 한다. capsh --decode 는 비트를 이름으로 풀어 준다",
     CAPS, [chk('net_raw 를 가진 서비스를 끝냈다', ALIVE + 'R=$(cat /var/lib/.lab/rawpid); ! alive $R'),
            chk('나머지 서비스 둘은 계속 돈다', ALIVE + 'R=$(cat /var/lib/.lab/rawpid); for n in a b c; do p=$(cat /srv/lab/svc-$n.pid); [ "$p" = "$R" ] || alive $p || exit 1; done')])
# 6
b.nt('돌고 있는 프로세스의 파일 한도 올리기',
     '`/srv/lab/loader.sh` 가 백그라운드에서 돌고 있습니다(PID 는 `/srv/lab/loader.pid`). 열 수 있는 파일 수(soft)가 **64** 로 낮아 곧 `Too many open files` 가 날 상황입니다. 재시작할 수 없으니 **같은 프로세스(같은 PID)** 의 열 수 있는 파일 한도를 **1024 이상**으로 올리세요. 내 쉘의 `ulimit` 를 바꾸는 것으로는 이 프로세스에 영향이 없습니다.',
     '현재 한도는 `/proc/PID/limits` 에서 읽을 수 있습니다. 이미 실행 중인 프로세스의 한도를 직접 바꾸는 명령이 util-linux 에 있습니다(`ls /usr/bin | grep limit`).',
     "P=$(cat /srv/lab/loader.pid)\ngrep 'open files' /proc/$P/limits\nprlimit --pid $P --nofile=4096\ngrep 'open files' /proc/$P/limits\n\n# prlimit 는 실행 중인 프로세스의 한도를 바꾼다. --nofile=4096 은 soft·hard 를 모두 4096 으로 맞추고, 4096:8192 처럼 나눠 줄 수도 있다. 자식은 부모의 한도를 물려받지만 이미 뜬 프로세스는 이렇게 직접 바꿔야 한다",
     LOADER, [chk('같은 프로세스가 계속 돌고 있다', 'read p t < /var/lib/.lab/loader.id; [ -d /proc/$p ] && [ "$(awk "{print \\$22}" /proc/$p/stat)" = "$t" ] && grep -q "loader.sh" /proc/$p/cmdline'),
              chk('열 수 있는 파일 한도가 1024 이상이다', 'read p t < /var/lib/.lab/loader.id; [ "$(awk "{print \\$22}" /proc/$p/stat)" = "$t" ] && [ "$(awk \'$1=="Max" && $2=="open" {print $4}\' /proc/$p/limits)" -ge 1024 ]')])
# 7
b.nt('pwck 로 문제 있는 계정 찾기',
     '`/srv/lab/passwd.sample` 은 이전 서버에서 가져온 passwd 형식 파일입니다. 이대로 `/etc/passwd` 에 합치기 전에, 홈 폴더가 없거나 그룹 번호가 존재하지 않거나 로그인 쉘 프로그램이 없는 **문제 계정의 이름**을 한 줄에 하나씩 `/tmp/bad-users.txt` 에 저장하세요. (파일은 고치지 말고, 시스템 파일도 건드리지 마세요)',
     '계정 파일의 형식과 참조를 점검하는 도구가 있습니다(`ls /usr/sbin | grep ck`). 읽기 전용으로 돌리는 옵션이 있고 파일 경로를 직접 줄 수도 있습니다(`--help` 가 없으면 잘못된 옵션으로 사용법을 볼 수 있습니다). 그룹은 이 서버의 `/etc/group` 기준으로 판단됩니다.',
     "pwck -r /srv/lab/passwd.sample\n# 출력의 user '이름' 부분만 모은다\npwck -r /srv/lab/passwd.sample 2>&1 | sed -n \"s/^user '\\([^']*\\)'.*/\\1/p\" | sort -u > /tmp/bad-users.txt\ncat /tmp/bad-users.txt\n\n# -r 은 읽기 전용(질문에 모두 no). 한 계정이 여러 문제를 가지면 줄이 여러 개라 sort -u 로 합친다",
     PWSAMPLE, [chk('문제 계정 목록을 저장했다', '[ -s /tmp/bad-users.txt ]'),
                chk('목록이 정확하다', '[ "$(sed "s/[[:space:]]//g" /tmp/bad-users.txt | grep . | sort -u | tr "\\n" " ")" = "app2 app4 app5 " ]'),
                chk('샘플 파일은 그대로다', '[ "$(wc -l < /srv/lab/passwd.sample)" = 6 ] && grep -q "^app4:" /srv/lab/passwd.sample')])
# 8
b.nt('sudoers.d 를 읽어 암호 없는 전권 계정 가리기',
     '`/srv/lab/sudoers.d/` 에 sudo 규칙 파일이 여러 개 있습니다. 점검 대상은 **비밀번호 없이(`NOPASSWD`) 모든 명령(`ALL`)을 실행할 수 있는 사용자**입니다. 이름을 한 줄에 하나씩 정렬해 `/tmp/nopass.txt` 에 저장하세요.\n\n- 파일은 이름 순서로 읽고, 한 사용자에게 여러 줄이 맞으면 **마지막 줄**이 이깁니다.\n- `%이름` 은 그룹이라 그 그룹의 구성원을 풀어서 봅니다(이 서버의 그룹 정보 기준).\n- 파일 이름에 점(`.`)이 있거나 `~` 로 끝나는 파일은 sudo 가 읽지 않습니다. 줄 맨 앞 `#` 은 주석입니다.',
     '그룹 구성원은 `getent group` 으로 볼 수 있습니다. 파일마다 한 줄씩 직접 읽으며 사용자별로 최종 상태를 정리해 보세요.',
     "ls /srv/lab/sudoers.d\ncat /srv/lab/sudoers.d/*\ngetent group ops dev\n# 95-frank.old 는 이름에 점이 있어 무시, erin 은 주석 줄뿐이고 실제 규칙은 암호 필요,\n# dev 그룹은 명령 하나만, bob 은 10-ops 로 암호 없음이지만 50-bob 의 PASSWD 가 마지막 줄이라 암호 필요\nprintf 'alice\\ndave\\n' > /tmp/nopass.txt\n\n# 결과는 alice(%ops 로 NOPASSWD ALL)와 dave(직접 규칙). sudo 는 마지막 일치 규칙을 쓰므로 위에서 허용해도 아래 줄이 덮을 수 있다",
     SUDO, [chk('목록을 저장했다', '[ -s /tmp/nopass.txt ]'),
            chk('목록이 정확하다', '[ "$(sed "s/[[:space:]]//g" /tmp/nopass.txt | grep . | sort -u | tr "\\n" " ")" = "alice dave " ]')])
# 9
b.choice('기본값을 바꾼 뒤의 계정', '`/etc/login.defs` 의 `PASS_MAX_DAYS` 를 99999 에서 90 으로 바꾼 뒤 새 계정을 만들었습니다. 이미 있던 계정과 새 계정의 비밀번호 최대 사용일은?', '3번 실습에서 `old1` 과 `newbie` 에 무엇을 해야 했는지 떠올려 보세요.',
         ['기존 계정은 99999 그대로, 새 계정만 90', '기존·새 계정 모두 다음 로그인 때 자동으로 90', '기존 계정도 파일을 저장한 즉시 모두 90', '새 계정은 90 이고 기존 계정은 서버를 재부팅하면 90'], 0,
         'login.defs 의 값은 계정을 만들 때 /etc/shadow 에 복사됩니다. 이미 만든 계정은 shadow 에 자기 값이 있어 그대로이고, chage -M 으로 따로 바꿔야 합니다. 재부팅이나 로그인은 shadow 의 값을 바꾸지 않습니다.')
# 10
b.fill('경로 권한을 길게 보기', '경로의 각 구간(`/`, `srv`, `a`, ...)마다 권한과 소유자를 한 줄씩 길게 보여 주려고 합니다. 빈칸을 채우세요.', '1번 실습에서 막힌 폴더를 찾을 때 쓴 옵션입니다.',
       'namei -{0} /srv/a/b/c/f', ['l', 'x', 'n', 'v', 'o'], [0],
       '-l 은 모드와 소유자·그룹을 구간마다 보여 줍니다(-m, -o 를 합친 긴 형식). -x 는 마운트 지점 표시, -n 은 심볼릭 링크를 따라가지 않는 옵션이고, -o 만 쓰면 소유자만, -v 는 세로 정렬입니다.')
# 11
b.order('비밀번호 정책 바꾸기 순서', '비밀번호 최대 사용일을 90일로 줄이는 작업입니다. 새 계정을 만든 뒤에 기존 계정을 맞추고, 확인은 모든 작업을 끝낸 다음에 한 번만 합니다. 순서대로 놓으세요.', '기본값은 계정을 만드는 순간에 복사됩니다.',
        ['chage -l 로 두 계정의 값을 확인한다', '새 계정을 만든다', 'login.defs 의 PASS_MAX_DAYS 를 90 으로 바꾼다', '기존 계정을 chage -M 90 으로 맞춘다'], [2, 1, 3, 0],
        '기본값 파일을 먼저 바꿔야 그다음에 만드는 계정에 90일이 복사됩니다. 이미 있던 계정은 따로 chage -M 으로 맞추고, 마지막에 chage -l 로 둘 다 확인합니다.')

if __name__ == '__main__':
    preview(b)
