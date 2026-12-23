import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 986: 스레드와 열린 파일 실습. 리눅스 단원 53(운영 도구 한 줄씩: 성능·스케줄), 652(자원 먹는 프로세스 찾기) 뒤 (2026-12-03, 책 보강 후보 5,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 8.1~8.4 프로세스·스레드·열린 파일 — 내용은 새로 씀).
# 샌드박스 linux(perl 스레드, ps, prlimit). lsof 는 이미지에 없어 /proc/PID/fd 로 본다.
# 비교한 세트(겹치지 않게 뺌): 728(스레드가 가장 많은 프로세스·스레드 수), 681(prlimit 로 돌고 있는 프로세스 한도 올리기),
#   548(/proc/PID/fd 로 연 파일 보기, ulimit -n 으로 오류 재현), 652·642(자원 먹는 프로세스), 516·708(지웠는데/옮겼는데 잡고 있는 파일), 173·272(ulimit 퀴즈).
# 새 각도: 프로세스 안에서 CPU 를 먹는 스레드 하나(TID) 찾기, 그 TID 를 16진수로 바꿔 스레드 덤프의 이름과 맞추기,
#   프로세스마다 다른 한도(/proc/PID/limits)에 비해 fd 를 가장 많이 쓴 프로세스, 시간이 지나며 fd 가 느는 누수 프로세스와 새는 파일.

STOP = "for n in busyd gwd mqd idxd apid syncd; do pkill -x $n 2>/dev/null; done; sleep 0.5; rm -rf /tmp/*.txt /srv/dump /srv/app; true"
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"
WAIT = lambda name: f"for i in 1 2 3 4 5 6 7 8 9 10; do pgrep -x {name} >/dev/null && break; sleep 0.2; done; sleep 0.5"

b = SetBuilder(986, '스레드와 열린 파일: CPU 먹는 스레드, 스레드 덤프와 맞추기, 한도에 가장 가까운 프로세스, fd 누수 찾기',
               '프로세스 하나 안에서 여럿이 함께 도는 스레드와, 프로세스가 붙잡고 있는 열린 파일(fd)을 /proc 과 ps 로 직접 봅니다. CPU 를 먹는 스레드 하나를 찾아 스레드 덤프의 이름과 맞추고, 프로세스마다 다른 한도에 비춰 위험한 프로세스를 고르고, 시간이 지나며 fd 가 새는 프로세스와 그 파일을 찾습니다.',
               'linux', '리눅스', 53, 0, '🧵',
               [{"title": "proc(5)", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"}, {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"}, {"title": "prlimit(1)", "url": "https://man7.org/linux/man-pages/man1/prlimit.1.html"}], 986)
b.use_case = '자바·파이썬 서버가 CPU 를 먹을 때 어느 스레드(어느 코드)인지 좁히거나, "Too many open files" 가 나기 전에 한도에 가까운 프로세스와 fd 를 닫지 않는 누수를 찾는 데 써요.'

# 1·2: 스레드 셋 중 하나만 CPU 를 쓴다
BUSY = (STOP + "; setsid perl -Mthreads -e '$0=\"busyd\"; my @t=(threads->create(sub{sleep 3600}), threads->create(sub{1 while 1}), threads->create(sub{sleep 3600})); sleep 3600' </dev/null >/dev/null 2>&1 & "
        + WAIT('busyd') + "; sleep 1")
HOT = "p=$(pgrep -x busyd); for t in /proc/$p/task/*; do echo \"$(awk '{print $14+$15}' $t/stat) ${t##*/}\"; done | sort -n | tail -1 | awk '{print $2}'"
b.nt('CPU 를 먹는 스레드 하나 찾기',
     '`busyd` 가 CPU 를 거의 한 코어 다 씁니다. 프로세스 안의 스레드 중 **CPU 를 쓰는 스레드의 번호(TID)** 를 `/tmp/tid.txt` 에 적으세요. 프로세스는 끄지 마세요.',
     '`ps` 에는 스레드마다 한 줄씩 펼치는 옵션이 있습니다. 스레드 번호와 CPU 사용률 열을 골라 보세요(`top` 에도 스레드 단위로 보는 키가 있습니다).',
     "ps -L -o tid,pcpu,comm -p $(pgrep -x busyd)\nps -L -o tid=,pcpu= -p $(pgrep -x busyd) | sort -k2 -n | tail -1 | awk '{print $1}' > /tmp/tid.txt\n\n# 리눅스는 스레드마다 번호(TID)를 주고 /proc/PID/task/TID 로 보여 준다. 메인 스레드의 TID 는 PID 와 같다. 프로세스 전체 CPU 만 보면 어느 스레드인지 알 수 없다",
     BUSY,
     [chk('TID 를 저장했다', '[ -s /tmp/tid.txt ]'),
      chk('CPU 를 가장 많이 쓴 스레드와 같다', 'e=$(' + HOT + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/tid.txt)" = "$e" ]'),
      chk('busyd 가 계속 돈다', 'pgrep -x busyd >/dev/null')])

# 스레드 덤프(jstack 비슷한 모양)를 실제 TID 로 만든다. 메인 스레드는 main, 나머지 셋에 이름을 무작위로 준다. 가짜 GC 스레드 둘을 섞는다
DUMP = (BUSY + "; mkdir -p /srv/dump; p=$(pgrep -x busyd); set -- $(printf 'http-exec-1\\nreport-scheduler\\nkafka-consumer-0\\n' | shuf); "
        "{ echo 'Full thread dump (sample):'; echo; for t in $(ls /proc/$p/task | sort -n); do "
        "if [ \"$t\" = \"$p\" ]; then n=main; else n=$1; shift; fi; "
        "printf '\"%s\" prio=5 os_prio=0 nid=0x%x %s\\n   at app.Worker.run(Worker.java:%d)\\n\\n' \"$n\" \"$t\" waiting \"" + RAND(20, 200) + "\"; done; "
        "printf '\"GC Thread#0\" os_prio=0 nid=0x%x runnable\\n\\n\"GC Thread#1\" os_prio=0 nid=0x%x runnable\\n' \"$((p + 40000))\" \"$((p + 40001))\"; } > /srv/dump/threads.txt")
NAME = "t=$(" + HOT + "); h=$(printf '%x' \"$t\"); sed -n \"s/^\\\"\\([^\\\"]*\\)\\\".* nid=0x$h .*/\\1/p\" /srv/dump/threads.txt"
b.nt('스레드 번호를 덤프의 스레드 이름과 맞추기',
     '`busyd` 의 스레드 덤프가 `/srv/dump/threads.txt` 에 있습니다. 덤프는 스레드를 이름과 `nid`(16진수 스레드 번호)로 보여 줍니다. **CPU 를 쓰는 스레드의 이름**을 `/tmp/thread.txt` 에 따옴표 없이 적으세요. 덤프 안의 `waiting`·`runnable` 표시는 찍힌 순간의 상태라 믿지 마세요.',
     '앞 문제에서 찾은 TID 는 10진수입니다. 덤프의 nid 와 비교하려면 진법을 바꿔야 합니다(`printf` 의 서식 문자).',
     "t=$(ps -L -o tid=,pcpu= -p $(pgrep -x busyd) | sort -k2 -n | tail -1 | awk '{print $1}')\nprintf '%x\\n' $t\ngrep \"nid=0x$(printf '%x' $t) \" /srv/dump/threads.txt\ngrep \"nid=0x$(printf '%x' $t) \" /srv/dump/threads.txt | cut -d'\"' -f2 > /tmp/thread.txt\n\n# 자바의 jstack 이 이런 덤프를 찍는다. top -H 나 ps -L 로 찾은 TID 를 16진수로 바꿔 nid 와 맞추면 어느 코드(스택)가 CPU 를 먹는지 알 수 있다. 덤프는 몇 초 간격으로 두세 번 떠서 같은 곳에 머무는지 본다",
     DUMP,
     [chk('이름을 저장했다', '[ -s /tmp/thread.txt ]'),
      chk('CPU 를 쓰는 스레드의 이름과 같다', 'e=$(' + NAME + '); [ -n "$e" ] && [ "$(tr -d "[:space:]\\"" < /tmp/thread.txt)" = "$e" ]')])

# 3: 세 프로세스의 한도가 다르다. 가장 많이 연 프로세스가 한도에 가장 가까운 것은 아니다
OPENF = lambda name, var, lim: ("setsid prlimit --nofile=" + lim + ":4096 perl -e '$0=shift; for(1..shift){open my $f, \"<\", \"/etc/hostname\" or last; push @k, $f} sleep 3600' " + name + " " + var + " </dev/null >/dev/null 2>&1 & ")
LIM = (STOP + "; set -- $(printf 'gwd\\nmqd\\nidxd\\n' | shuf); "
       "a=$((220 + " + RAND(0, 25) + ")); b=$((400 + " + RAND(0, 100) + ")); c=$((140 + " + RAND(0, 50) + ")); "
       + OPENF('$1', '$a', '256') + OPENF('$2', '$b', '1024') + OPENF('$3', '$c', '512')
       + WAIT('gwd') + "; " + WAIT('mqd') + "; " + WAIT('idxd'))
b.nt('한도에 가장 가까운 프로세스',
     '`gwd`, `mqd`, `idxd` 세 서버는 각자 다른 열린 파일 한도로 떠 있습니다. **자기 soft 한도에 비해 fd 를 가장 많이 쓴(사용률이 가장 높은) 프로세스의 PID** 를 `/tmp/near.txt` 에 적으세요.',
     '열린 fd 수는 `/proc/PID/fd/` 의 항목 수, 한도는 그 프로세스의 `/proc/PID/limits` 에 있습니다. 내 쉘의 `ulimit -n` 은 이 서버들의 한도가 아닙니다.',
     "for n in gwd mqd idxd; do p=$(pgrep -x $n); echo \"$n $p $(ls /proc/$p/fd | wc -l) $(awk '/open files/{print $4}' /proc/$p/limits)\"; done\nfor n in gwd mqd idxd; do p=$(pgrep -x $n); echo \"$p $(ls /proc/$p/fd | wc -l) $(awk '/open files/{print $4}' /proc/$p/limits)\"; done | awk '{print $2/$3, $1}' | sort -n | tail -1 | awk '{print $2}' > /tmp/near.txt\n\n# fd 가 가장 많은 프로세스가 가장 위험한 것은 아니다. 한도는 프로세스마다 다르다(systemd 유닛의 LimitNOFILE=, 띄운 쉘의 ulimit 등). 사용률로 봐야 Too many open files 가 먼저 날 곳을 안다",
     LIM,
     [chk('PID 를 저장했다', '[ -s /tmp/near.txt ]'),
      chk('사용률이 가장 높은 프로세스와 같다', 'e=$(for n in gwd mqd idxd; do p=$(pgrep -x $n); echo "$p $(ls /proc/$p/fd | wc -l) $(awk \'/open files/{print $4}\' /proc/$p/limits)"; done | awk \'{print $2/$3, $1}\' | sort -n | tail -1 | awk \'{print $2}\'); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/near.txt)" = "$e" ]')])

# 4: 둘 다 fd 30여 개로 시작하지만 하나는 0.5초마다 같은 파일을 새로 열고 닫지 않는다. 끝없이 늘어 채점이 늦어도 증가를 본다(기본 한도 20000 은 2시간 넘게 걸림)
LEAK = (STOP + "; mkdir -p /srv/app; for f in users orders sessions audit; do : > /srv/app/$f.db; done; "
        "set -- $(printf 'apid\\nsyncd\\n' | shuf); lf=$(printf 'users\\norders\\nsessions\\n' | shuf -n1); "
        "setsid perl -e '$0=shift; my $lf=shift; for(1..30){open my $f, \"<\", \"/srv/app/\".(qw(users orders sessions audit))[$_%4].\".db\"; push @k,$f} while(1){if(open my $f, \"<\", \"/srv/app/$lf.db\"){push @k,$f} select undef,undef,undef,0.5}' $1 $lf </dev/null >/dev/null 2>&1 & "
        "setsid perl -e '$0=shift; for(1..33){open my $f, \"<\", \"/srv/app/\".(qw(users orders sessions audit))[$_%4].\".db\"; push @k,$f} sleep 3600' $2 </dev/null >/dev/null 2>&1 & "
        + WAIT('apid') + "; " + WAIT('syncd'))
GROW = "for n in apid syncd; do p=$(pgrep -x $n); a=$(ls /proc/$p/fd | wc -l); sleep 1.2; [ $(ls /proc/$p/fd | wc -l) -gt $a ] && echo $p; done"
b.nt('fd 가 새는 프로세스와 그 파일',
     '`apid` 와 `syncd` 중 하나가 파일을 열고 닫지 않아, 열린 fd 가 시간이 지날수록 늘어납니다. **새는 프로세스의 PID** 를 `/tmp/leakpid.txt` 에, 그 프로세스가 **계속 새로 여는 파일의 전체 경로**를 `/tmp/leakfile.txt` 에 적으세요. 두 프로세스는 끄지 마세요.',
     '한 번만 세면 둘이 비슷해 보입니다. 몇 초 간격으로 두 번 세어 보세요. 각 fd 가 가리키는 경로는 `/proc/PID/fd/` 의 링크에 있으니, 경로별로 몇 번 열렸는지 세어 보세요.',
     "for n in apid syncd; do p=$(pgrep -x $n); echo \"$n $p $(ls /proc/$p/fd | wc -l)\"; done; sleep 3\nfor n in apid syncd; do p=$(pgrep -x $n); echo \"$n $p $(ls /proc/$p/fd | wc -l)\"; done\np=$(for n in apid syncd; do p=$(pgrep -x $n); a=$(ls /proc/$p/fd | wc -l); sleep 2; [ $(ls /proc/$p/fd | wc -l) -gt $a ] && echo $p; done)\necho $p > /tmp/leakpid.txt\nfor f in /proc/$p/fd/*; do readlink $f; done | sort | uniq -c | sort -n | tail -3\nfor f in /proc/$p/fd/*; do readlink $f; done | sort | uniq -c | sort -n | tail -1 | awk '{print $2}' > /tmp/leakfile.txt\n\n# 누수는 한 번 찍은 수가 아니라 늘어나는 추세로 판단한다. 같은 파일·같은 원격지로 향하는 fd 가 계속 쌓이면 그 파일을 여는 코드에서 닫기가 빠졌다. 한도를 올리는 것은 시간을 버는 것일 뿐이다",
     LEAK,
     [chk('두 값을 저장했다', '[ -s /tmp/leakpid.txt ] && [ -s /tmp/leakfile.txt ]'),
      chk('새는 프로세스가 맞다', 'e=$(' + GROW + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/leakpid.txt)" = "$e" ]'),
      chk('새는 파일이 맞다', 'p=$(tr -d "[:space:]" < /tmp/leakpid.txt); [ -d /proc/$p/fd ] && e=$(for f in /proc/$p/fd/*; do readlink $f; done | sort | uniq -c | sort -n | tail -1 | awk \'{print $2}\'); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/leakfile.txt)" = "$e" ]'),
      chk('두 프로세스가 계속 돈다', 'pgrep -x apid >/dev/null && pgrep -x syncd >/dev/null')])

b.choice('스레드와 프로세스',
         '한 프로세스 안의 스레드끼리 **나눠 쓰지 않는** 것은?',
         '스레드마다 따로 가져야 함께 다른 일을 할 수 있는 것이 무엇일지 생각해 보세요.',
         ['각자 실행 중인 위치와 스택', '같은 메모리 공간(힙·전역 변수)', '열려 있는 파일과 소켓(fd 표)', '프로세스 번호(PID)와 사용자 ID'], 0,
         '스레드는 메모리, 열린 fd, PID, 사용자 ID 를 함께 쓰고, 실행 위치(레지스터)와 스택, 스레드 번호(TID) 같은 실행에 필요한 것은 따로 가집니다. 그래서 한 스레드가 연 소켓을 다른 스레드가 쓸 수 있고, 한 스레드가 메모리를 망가뜨리면 프로세스 전체가 죽습니다. 열린 fd 한도도 스레드가 아니라 프로세스 단위입니다.')

b.choice('Too many open files 가 났을 때',
         '웹 서버 로그에 `accept: Too many open files` 가 보입니다. 가장 먼저 확인할 것으로 알맞은 것은?',
         '오류 문구가 가리키는 자원이 무엇이고, 그 자원의 한도가 프로세스마다 어디에 기록되는지 떠올려 보세요.',
         ['그 프로세스의 fd 수와 한도, 느는 추세', '디스크 남은 용량과 inode 사용률이 충분한지', '서버 전체의 메모리 사용률과 스왑이 쓰였는지', '내 로그인 쉘의 ulimit -n 값이 충분히 큰지'], 0,
         '이 오류는 프로세스가 fd 한도에 닿았다는 뜻입니다. /proc/PID/fd 의 수와 /proc/PID/limits 를 비교하고, 수가 시간이 지나도 계속 늘면 닫지 않는 누수를 의심합니다. 디스크·메모리와는 다른 문제이고, 내 쉘의 ulimit 은 이미 돌고 있는 서버의 한도와 상관없습니다.')

b.fill('스레드별로 보기',
       '프로세스의 스레드마다 한 줄씩, 스레드 번호와 CPU 사용률을 보는 명령입니다. 빈칸에 들어갈 옵션을 고르세요.',
       '1번 실습에서 스레드를 한 줄씩 펼칠 때 쓴 옵션입니다.',
       'ps {0} -o tid,pcpu,comm -p 1234', ['-L', '-e', '-f', '-u'], [0],
       '`-L` 은 스레드(LWP)마다 한 줄씩 보여 줍니다. `-e` 는 모든 프로세스, `-f` 는 자세한 형식, `-u` 는 사용자로 거르기입니다. `top -H` 도 스레드 단위로 보여 줍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# busyd 의 스레드(-L)별 CPU 를 본다. TID 가 스레드 번호다
ps -L -o tid,pcpu,comm -p $(pgrep -x busyd)

''' + EX + '''# CPU 를 쓰는 스레드의 번호를 16진수로 바꾼다
printf '%x\\n' 25

# 덤프에서 nid 가 그 값인 스레드를 찾는다 (-w 는 값 전체가 맞는 것만)
grep -w nid=0x19 /srv/dump/threads.txt
echo http-exec-1 > /tmp/thread.txt

# 자바의 jstack 이 이런 덤프를 찍는다. 덤프의 waiting 표시는 찍힌 순간의 상태일 뿐이라 CPU 사용량으로 찾은 번호를 믿는다''',
    3: '''# 세 서버의 PID 를 본다
pgrep -a 'gwd|mqd|idxd'

# 서버마다 열린 fd 수와 soft 한도(첫 숫자)를 본다
for n in gwd mqd idxd; do
  echo "== $n"
  ls /proc/$(pgrep -x $n)/fd | wc -l
  grep 'open files' /proc/$(pgrep -x $n)/limits
done

''' + EX + '''# 열린 수가 한도에 가장 가까운(비율이 가장 큰) 서버의 PID 를 적는다
echo 34 > /tmp/near.txt

# fd 가 가장 많은 프로세스가 가장 위험한 것은 아니다. 한도는 프로세스마다 다르다''',
    4: '''# 몇 초 간격으로 두 번 세어, 수가 늘어나는 쪽을 찾는다
ls /proc/$(pgrep -x apid)/fd | wc -l; ls /proc/$(pgrep -x syncd)/fd | wc -l
sleep 3
ls /proc/$(pgrep -x apid)/fd | wc -l; ls /proc/$(pgrep -x syncd)/fd | wc -l

''' + EX + '''# 늘어난 프로세스의 PID 를 적고, 어떤 파일이 여러 번 열려 있는지 본다
pgrep -x syncd > /tmp/leakpid.txt
ls -l /proc/$(pgrep -x syncd)/fd

# 몇 초 뒤 한 번 더 보면, 새로 생긴 큰 번호들이 모두 같은 파일을 가리킨다. 그 경로를 적는다
sleep 3
ls -l /proc/$(pgrep -x syncd)/fd
echo /srv/app/users.db > /tmp/leakfile.txt

# 누수는 한 번 센 수가 아니라 늘어나는 추세로 판단한다. 처음부터 많이 열어 둔 파일은 누수가 아니다''',
})

if __name__ == '__main__':
    preview(b)
