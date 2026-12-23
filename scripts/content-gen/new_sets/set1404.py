import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1404: 리눅스 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk) 쉬운 실습 5개(퀴즈 없음) — 퀴즈 269(성능 읽기 2/2) 뒤에 둔다.
# 근거: 2026-12-22 공개 분야 실습 빈틈 채우기(코디네이터 배정, /tmp/fill/brief.md).
# 비교한 세트(로컬 DB 에서 단원 53 전체와 리눅스 분야 실습의 풀이를 도구 이름으로 조회):
#   162·269(top·ps·free·vmstat 읽기, 정렬, 좀비), 652(CPU·메모리 먹는 놈, /proc environ·cwd, vmstat 계산), 986(스레드·fd 한도·fd 누수),
#   688:6(같은 이름 프로세스의 RSS 합계 — 그래서 여기서는 RSS 가 공유 메모리를 겹쳐 센다는 반대쪽만 다룸), 678:2(가장 오래 돈 프로세스),
#   782:5(실행 파일이 바뀌었는데 옛 파일로 도는 서비스 — /proc/PID/exe), 680(/proc 표본·부하·MemAvailable 판정·CPU 시간 한도),
#   806(cgroup·PSI·겹친 스케줄·조용한 cron 실패), 165·270·668·709(cron 식·date 계산·다음 실행·월말·빠진 실행), 649:1(timeout 종료 코드),
#   123·677·796·807(flock), 690(nice·ionice·taskset·run-parts).
#   VmHWM·smaps_rollup(Pss)·프로세스 시작 시각과 설정 수정 시각 비교·요일과 시각으로 거르는 가드·자정을 넘는 소요 시간은 어디에도 없다.
# 겹치지 않게 고른 것:
#   1 지금이 아니라 "한때 가장 많이" 쓴 메모리(VmHWM) — 지금 RSS 가 가장 큰 작업자는 함정.
#   2 fork 로 메모리를 나눠 쓰는 작업자들의 실제 합(Pss) — 688:6 의 RSS 합이 공유 페이지를 여러 번 센다는 것.
#   3 설정을 고친 뒤 재시작하지 않은 서비스(시작 시각 < 설정 수정 시각) — 782:5 는 실행 파일 교체, 여기서는 설정 파일.
#   4 업무 시간(월~금 9~18시)에는 건너뛰는 가드 — date +%u·%H, 08·09 를 $(( )) 에 넣으면 8진수 오류.
#   5 자정을 넘긴 실행의 소요 시간 — 시:분:초만 있는 로그에서 음수를 하루 더해 고치기.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash, mawk, procps ps·pgrep, python3 — python3 은 setup 의 흉내 작업자에만 씀).
#   메모리 한도 512MiB 라 작업자 할당은 동시에 300MiB 를 넘지 않게 하나씩 띄운다. 기대값은 /var/tmp/.lab1404_* (학습자는 root, 위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"

b = SetBuilder(1404, '성능·시간 한 줄씩 손연습: 한때 가장 많이 쓴 메모리, 겹쳐 세지 않은 메모리 합, 설정을 고치고 재시작 안 한 서비스, 업무 시간 가드, 자정을 넘긴 소요 시간',
               '앞 퀴즈에서 읽은 ps·/proc·date 를 손으로 써 봅니다. 지금이 아니라 한때 가장 많이 쓴 메모리, fork 한 작업자들이 나눠 쓰는 메모리를 겹치지 않게 센 합, '
               '설정 파일을 고친 뒤 재시작하지 않은 서비스, 업무 시간에는 건너뛰는 배치 가드, 자정을 넘긴 작업의 소요 시간을 차례로 구합니다.',
               'linux', '리눅스', 53, 75, '📈',
               [{"title": "proc(5): /proc/PID/status, smaps_rollup", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "ps(1)", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}], 1404)
b.use_case = '배치가 밤사이 메모리를 얼마나 썼는지, 작업자 메모리를 겹쳐 세지 않았는지, 설정을 바꾸고 재시작을 빠뜨린 서비스가 없는지, 업무 시간에 무거운 작업이 돌지 않는지 확인할 때 써요.'

# ---------------------------------------------------------------- 1 한때 가장 많이 쓴 메모리 (VmHWM)
D1 = '/srv/lab/q1'
JOB1 = f'''import os, sys, time
# 보고서 작업자: 사용 report-worker job.py --part N --peak MB --hold MB
a = sys.argv
part, peak, hold = int(a[2]), int(a[4]), int(a[6])
work = b"r" * (peak * 1048576)   # 집계하는 동안 크게 쓴다
del work                         # 다 쓰고 돌려준다
keep = b"k" * (hold * 1048576)   # 결과만 들고 기다린다
with open("{D1}/ready.%d" % part, "w") as f:
    f.write(str(os.getpid()))
time.sleep(86400)
'''
S1 = (f"umask 022; pkill -x report-worker; sleep 0.3; rm -rf {D1} /tmp/peak.txt /var/tmp/.lab1404_q1; mkdir -p {D1}/bin; "
      f"ln -s /usr/bin/python3 {D1}/bin/report-worker; " + put(f'{D1}/job.py', JOB1) + "; "
      f"t={RAND(1, 4)}; h=$(( (t + {RAND(0, 3)}) % 4 + 1 )); "
      "for i in 1 2 3 4; do "
      f"if [ $i = $t ]; then pk={RAND(110, 50)}; hold=2; elif [ $i = $h ]; then pk={RAND(60, 25)}; hold=$pk; else pk={RAND(15, 25)}; hold={RAND(1, 5)}; fi; "
      f"setsid {D1}/bin/report-worker {D1}/job.py --part $i --peak $pk --hold $hold </dev/null >/dev/null 2>&1 & "
      f"for k in $(seq 50); do [ -s {D1}/ready.$i ] && break; sleep 0.1; done; "
      f"[ $i = $t ] && cat {D1}/ready.$i > /var/tmp/.lab1404_q1; done; rm -f {D1}/ready.*; true")
b.nt('밤새 돈 보고서 작업자 중 한때 메모리를 가장 많이 쓴 것',
     '보고서 작업자 `report-worker` 네 개가 밤새 돌았습니다. 새벽에 메모리 경보가 한 번 울렸는데, 지금 `ps` 로 보면 다들 얌전합니다. '
     '작업자는 집계하는 동안 메모리를 크게 썼다가 돌려주고, 결과만 들고 기다리기 때문입니다.\n\n'
     '네 작업자 가운데 **한때(시작한 뒤로) 실제 메모리를 가장 많이 쓴** 작업자를 찾아, `PID 최고치` 를 한 줄로 `/tmp/peak.txt` 에 쓰세요. '
     '최고치는 커널이 기록해 둔 값(kB, 숫자만)입니다. 예: `1234 158204`\n\n'
     '작업자는 끄지 마세요.',
     '`ps` 의 RSS 는 지금 값입니다. 커널은 프로세스마다 실제 메모리(RSS)의 최고치도 `/proc/PID/status` 에 남겨 둡니다. 이 파일에서 `Vm` 으로 시작하는 줄들을 살펴보세요.',
     f"ps -C report-worker -o pid,rss,args --sort=-rss      # 지금 가장 큰 작업자는 답이 아닐 수 있다\n"
     f"grep -E '^(VmRSS|VmHWM)' /proc/$(pgrep -x report-worker | head -1)/status\n"
     f"for p in $(pgrep -x report-worker); do echo \"$p $(awk '/^VmHWM/ {{print $2}}' /proc/$p/status)\"; done | sort -k2 -n | tail -1 > /tmp/peak.txt\n"
     f"cat /tmp/peak.txt\n\n"
     f"# VmRSS 는 지금 물리 메모리에 올라온 크기, VmHWM(high water mark) 은 시작한 뒤로 RSS 가 가장 컸던 값이다. 돌려준 메모리는 RSS 에서 빠지지만 최고치는 남는다\n"
     f"# 끝난 작업의 최고치는 /proc 에서 사라지니, 배치의 최고 메모리를 기록하려면 끝나기 직전에 읽거나 /usr/bin/time -v 같은 도구로 돌린다",
     S1,
     [chk('한 줄에 PID 와 최고치 두 값을 썼다', '[ "$(grep -c . /tmp/peak.txt)" = 1 ] && [ "$(awk \'{print NF}\' /tmp/peak.txt)" = 2 ]'),
      chk('한때 가장 많이 쓴 작업자를 골랐다', 'e=$(cat /var/tmp/.lab1404_q1); [ -n "$e" ] && [ "$(awk \'{print $1}\' /tmp/peak.txt)" = "$e" ]'),
      chk('최고치가 커널이 기록한 값과 같다',
          'e=$(cat /var/tmp/.lab1404_q1); v=$(awk \'/^VmHWM/ {print $2}\' /proc/$e/status); [ -n "$v" ] && [ "$(awk \'{print $2}\' /tmp/peak.txt)" = "$v" ]')])

# ---------------------------------------------------------------- 2 겹쳐 세지 않은 메모리 합 (Pss)
D2 = '/srv/lab/q2'
WORK2 = f'''import os, sys, time
# 캐시 작업자: 사용 cache-worker work.py 캐시MB 자식1MB,자식2MB,...
# 부모가 캐시를 메모리에 읽어 둔 뒤 자식을 fork 한다. 자식은 캐시를 함께 읽으면서 자기 작업용 메모리를 따로 잡는다
mb = int(sys.argv[1])
own = [int(x) for x in sys.argv[2].split(",") if x]
cache = b"c" * (mb * 1048576)
for i, m in enumerate(own):
    if os.fork() == 0:
        mine = b"w" * (m * 1048576)
        open("{D2}/kid.%d" % i, "w").write("ok")
        time.sleep(86400)
for i in range(len(own)):
    while not os.path.exists("{D2}/kid.%d" % i):
        time.sleep(0.05)
time.sleep(0.3)
open("{D2}/ready", "w").write("ok")
time.sleep(86400)
'''
S2 = (f"umask 022; pkill -x cache-worker; pkill -x cache-warm; sleep 0.3; rm -rf {D2} /tmp/pss_total.txt /var/tmp/.lab1404_q2; mkdir -p {D2}/bin; "
      f"ln -s /usr/bin/python3 {D2}/bin/cache-worker; ln -s /usr/bin/python3 {D2}/bin/cache-warm; " + put(f'{D2}/work.py', WORK2) + "; "
      f"n={RAND(2, 3)}; echo $((n + 1)) > /var/tmp/.lab1404_q2; own=; for i in $(seq $n); do own=$own{RAND(15, 16)},; done; "
      f"setsid {D2}/bin/cache-worker {D2}/work.py {RAND(40, 40)} $own </dev/null >/dev/null 2>&1 & "
      f"for k in $(seq 100); do [ -s {D2}/ready ] && break; sleep 0.1; done; rm -f {D2}/ready {D2}/kid.*; "
      f"setsid {D2}/bin/cache-warm {D2}/work.py {RAND(10, 10)} , </dev/null >/dev/null 2>&1 & "
      f"for k in $(seq 60); do [ -s {D2}/ready ] && break; sleep 0.1; done; rm -f {D2}/ready; true")
PSS2 = "for p in $(pgrep -x cache-worker); do awk '/^Pss:/ {print $2}' /proc/$p/smaps_rollup 2>/dev/null; done | awk '{s += $1} END {print s + 0}'"
b.nt('작업자 메모리를 더했더니 서버 메모리보다 크다',
     '`cache-worker` 는 부모가 캐시를 메모리에 읽어 둔 뒤 자식 프로세스를 여럿 fork 합니다. 자식들은 같은 캐시를 함께 읽고, 저마다 작업용 메모리를 따로 조금씩 잡습니다. '
     '`ps -C cache-worker -o rss=` 를 모두 더하면 `free` 에 보이는 사용량보다 훨씬 큽니다.\n\n'
     '같은 이름 `cache-worker` 인 프로세스 모두(부모와 자식)가 **함께 쓰는 메모리를 한 번만 센** 실제 메모리 합계를 kB 단위 숫자 하나로 `/tmp/pss_total.txt` 에 쓰세요. '
     '이름이 다른 `cache-warm` 은 빼고, 작업자는 끄지 마세요. 채점은 쓴 값이 채점할 때 다시 잰 값과 6% 안에서 같은지 봅니다.',
     'RSS 는 여러 프로세스가 함께 쓰는 페이지를 프로세스마다 통째로 셉니다. `/proc/PID/smaps_rollup` 에는 함께 쓰는 페이지를 쓰는 프로세스 수로 나눠 센 값이 따로 있습니다. 두 값을 비교해 보세요.',
     "ps -C cache-worker -o pid,ppid,rss,args\n"
     "ps -C cache-worker -o rss= | awk '{s += $1} END {print s}'     # RSS 합: 함께 쓰는 캐시를 프로세스 수만큼 센다\n"
     "cat /proc/$(pgrep -x cache-worker | head -1)/smaps_rollup\n"
     "for p in $(pgrep -x cache-worker); do awk '/^Pss:/ {print $2}' /proc/$p/smaps_rollup; done | awk '{s += $1} END {print s}' > /tmp/pss_total.txt\n"
     "cat /tmp/pss_total.txt\n\n"
     "# fork 한 자식은 부모 메모리를 복사하지 않고 같은 페이지를 함께 본다(쓸 때만 복사). RSS 는 그 페이지를 프로세스마다 다 세고,\n"
     "# Pss(비례 몫) 는 페이지를 쓰는 프로세스 수로 나눠 센다. 여러 프로세스의 Pss 를 더하면 실제로 차지한 메모리에 가깝다",
     S2,
     [chk('작업자를 끄지 않았다', '[ "$(ps -C cache-worker -o stat= | grep -vc Z)" = "$(cat /var/tmp/.lab1404_q2)" ]'),
      chk('숫자 하나를 썼다', '[ "$(grep -c . /tmp/pss_total.txt)" = 1 ] && grep -qE "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/pss_total.txt'),
      chk('함께 쓰는 메모리를 한 번만 센 합계다',
          's=$(' + PSS2 + '); a=$(tr -d "[:space:]" < /tmp/pss_total.txt); [ "$s" -gt 0 ] && d=$((a - s)) && { [ $d -ge 0 ] || d=$((-d)); } && [ $((d * 100)) -le $((s * 6)) ]')])

# ---------------------------------------------------------------- 3 설정을 고치고 재시작하지 않은 서비스
D3 = '/srv/lab/q3'
SVC3 = f'''#!/bin/sh
# 사용: svc 이름 — 시작할 때 {D3}/conf/이름.conf 를 한 번 읽고 그 설정으로 계속 돈다
. {D3}/conf/$1.conf
while :; do sleep 30; done
'''
S3 = (f"umask 022; for f in {D3}/run/*.pid; do [ -f \"$f\" ] && kill $(cat $f) 2>/dev/null; done; rm -rf {D3} /tmp/stale.txt /var/tmp/.lab1404_q3; "
      f"mkdir -p {D3}/conf {D3}/run; " + put(f'{D3}/svc', SVC3) + f"; chmod +x {D3}/svc; "
      "names=$(printf '%s\\n' api auth billing mailer search report | shuf); "
      f"for n in $names; do printf 'workers=4\\ntimeout=30\\n' > {D3}/conf/$n.conf; touch -d \"{RAND(2, 5)} days ago\" {D3}/conf/$n.conf; "
      f"setsid {D3}/svc $n </dev/null >/dev/null 2>&1 & echo $! > {D3}/run/$n.pid; done; "
      "tA=$(date +%s); sleep 4; i=0; : > /var/tmp/.lab1404_q3; "
      "for n in $names; do i=$((i + 1)); "
      f"if [ $i = 1 ]; then c=1; elif [ $i = 2 ]; then c=2; else c={RAND(0, 4)}; fi; "
      f"if [ $c = 1 ] || [ $c = 2 ]; then echo 'workers=8' >> {D3}/conf/$n.conf; touch -d @$((tA + 2)) {D3}/conf/$n.conf; fi; "
      f"if [ $c = 2 ] || [ $c = 3 ]; then kill $(cat {D3}/run/$n.pid); setsid {D3}/svc $n </dev/null >/dev/null 2>&1 & echo $! > {D3}/run/$n.pid; fi; "
      "[ $c = 1 ] && echo $n >> /var/tmp/.lab1404_q3; done; "
      "sort -o /var/tmp/.lab1404_q3 /var/tmp/.lab1404_q3; true")
b.nt('설정을 고친 뒤 재시작을 빠뜨린 서비스',
     f'서비스 여섯 개(`{D3}/svc 이름`)는 시작할 때 `{D3}/conf/이름.conf` 를 한 번만 읽습니다. 오늘 몇 개 서비스의 설정을 고쳤는데, '
     '누가 어느 서비스를 재시작했는지 기록이 없습니다. 설정 파일만 고치고 재시작하지 않은 서비스는 아직 옛 설정으로 돌고 있습니다.\n\n'
     '**설정 파일이 마지막으로 바뀐 시각이 서비스 프로세스가 시작된 시각보다 뒤인** 서비스의 이름을 한 줄에 하나씩 `/tmp/stale.txt` 에 쓰세요(순서는 상관없습니다). '
     '서비스는 재시작하지 않아도 됩니다.',
     '프로세스가 시작된 시각은 `ps -o` 의 열 가운데 `lstart`(시작 일시)나 `etimes`(시작한 뒤 흐른 초)로 볼 수 있습니다. 파일이 바뀐 시각은 `stat` 의 서식 `%Y`(에포크 초)로 볼 수 있습니다. 둘을 같은 단위(에포크 초)로 맞춰 비교하세요.',
     f"ps -eo pid,lstart,args | grep '[s]rv/lab/q3/svc'\n"
     f"ls -l --time-style=+%T {D3}/conf\n"
     f"ps -eo pid=,args= | awk '$3 == \"{D3}/svc\" {{print $1, $4}}' | while read pid name; do\n"
     f"  st=$(date -d \"$(ps -o lstart= -p $pid)\" +%s); mt=$(stat -c %Y {D3}/conf/$name.conf)\n"
     f"  [ \"$mt\" -gt \"$st\" ] && echo $name\n"
     f"done | sort > /tmp/stale.txt\n"
     f"cat /tmp/stale.txt\n\n"
     f"# 설정을 시작할 때 한 번 읽는 프로그램은 파일을 고쳐도 재시작(또는 reload)하기 전까지 옛 값으로 돈다\n"
     f"# 설정이 최근에 바뀐 서비스가 모두 답은 아니다. 고친 뒤 이미 재시작했다면 시작 시각이 더 뒤다",
     S3,
     [chk('서비스 이름만 한 줄에 하나씩 썼다', f'[ -s /tmp/stale.txt ] && ! grep -vqxE "[[:space:]]*(api|auth|billing|mailer|search|report)[[:space:]]*" /tmp/stale.txt'),
      chk('재시작을 빠뜨린 서비스 목록이 맞다', '[ "$(tr -d " \\t" < /tmp/stale.txt | grep . | sort -u)" = "$(cat /var/tmp/.lab1404_q3)" ]')])

# ---------------------------------------------------------------- 4 업무 시간 가드
D4 = '/srv/lab/q4'
NIGHT4 = f'''#!/bin/sh
# 무거운 집계 작업. cron 이 30분마다 부른다.
# 판정할 시각: 환경 변수 NOW("YYYY-MM-DD HH:MM") 가 있으면 그 시각, 없으면 지금
now=${{NOW:-$(date '+%Y-%m-%d %H:%M')}}

# (여기에 업무 시간 가드를 넣는다)

echo "run: $now" >> {D4}/run.log
echo "run"
'''
S4 = f"umask 022; rm -rf {D4}; mkdir -p {D4}; " + put(f'{D4}/nightly.sh', NIGHT4) + f"; chmod +x {D4}/nightly.sh"
WEEK4 = ("r=$(od -An -tu2 -N2 /dev/urandom | tr -d ' '); mon=$(date -d \"2026-01-05 +$((r % 150 * 7)) days\" +%F); "
         "for t in $T; do dd=${t%%_*}; hm=${t#*_}; now=\"$(date -d \"$mon +$dd days\" +%F) $hm\"; : > " + D4 + "/run.log; "
         "out=$(NOW=\"$now\" " + D4 + "/nightly.sh 2>/dev/null); rc=$?; ")
b.nt('업무 시간에는 무거운 배치를 건너뛰기',
     f'`{D4}/nightly.sh` 는 cron 이 30분마다 부르는 무거운 집계 작업입니다. 낮에 돌면 서비스가 느려져서, '
     '**업무 시간(월요일~금요일, 09:00~17:59)** 에는 일을 하지 않고 넘어가게 하려고 합니다.\n\n'
     '스크립트를 고쳐 다음처럼 동작하게 하세요.\n\n'
     '- 업무 시간이면 `skip` 이 든 한 줄을 출력하고, `run.log` 에 아무것도 쓰지 않고 종료 코드 0 으로 끝냅니다.\n'
     '- 업무 시간이 아니면(평일 18:00~다음 날 08:59, 토·일요일 종일) 지금처럼 `run.log` 에 한 줄을 쓰고 `run` 을 출력합니다.\n'
     '- 판정할 시각은 스크립트에 이미 있는 변수 `now` 를 씁니다. 환경 변수 `NOW` 로 시각을 줄 수 있어서, '
     f'`NOW="2026-12-21 10:30" {D4}/nightly.sh` 처럼 시험해 볼 수 있습니다.\n\n'
     '채점은 여러 날짜와 시각을 `NOW` 로 주고 돌려 봅니다.',
     '`date -d "$now" +형식` 으로 그 시각의 요일 숫자와 시를 꺼낼 수 있습니다. `date` 의 형식 문자 목록에서 "요일(1=월요일)" 과 "시(00~23)" 를 찾아보세요. '
     '`08`·`09` 처럼 0 으로 시작하는 값을 `$(( ))` 에 넣으면 셸이 8진수로 읽어 오류가 납니다. `[ ]` 의 숫자 비교는 괜찮습니다.',
     f"NOW='2026-12-21 10:30' {D4}/nightly.sh     # 월요일 낮인데 돈다\n"
     f"cat > {D4}/nightly.sh <<'EOF'\n"
     f"#!/bin/sh\n"
     f"# 무거운 집계 작업. cron 이 30분마다 부른다.\n"
     f"# 판정할 시각: 환경 변수 NOW(\"YYYY-MM-DD HH:MM\") 가 있으면 그 시각, 없으면 지금\n"
     f"now=${{NOW:-$(date '+%Y-%m-%d %H:%M')}}\n\n"
     f"dow=$(date -d \"$now\" +%u)   # 1=월 ... 7=일\n"
     f"hour=$(date -d \"$now\" +%H)  # 00~23\n"
     f"if [ \"$dow\" -le 5 ] && [ \"$hour\" -ge 9 ] && [ \"$hour\" -lt 18 ]; then\n"
     f"  echo \"skip: business hours ($now)\"\n"
     f"  exit 0\n"
     f"fi\n\n"
     f"echo \"run: $now\" >> {D4}/run.log\n"
     f"echo \"run\"\n"
     f"EOF\n"
     f"NOW='2026-12-21 10:30' {D4}/nightly.sh; NOW='2026-12-21 18:00' {D4}/nightly.sh; NOW='2026-12-26 10:30' {D4}/nightly.sh\n\n"
     f"# cron 식만으로는 '평일 낮 빼고 30분마다' 를 한 줄로 쓰기 어렵다. 스크립트 안의 가드는 수동 실행에도 걸리고 시험하기도 쉽다\n"
     f"# 시를 셈에 쓰려면 $((10#$hour)) 는 bash 전용이니, sh 에서는 [ -ge ] 비교를 쓰거나 date +%-H 로 0 을 뗀다",
     S4,
     [chk('업무 시간에는 일을 하지 않고 건너뛴다',
          'T="0_09:00 4_17:59 2_09:30 1_13:05"; ' + WEEK4 +
          '[ $rc = 0 ] && echo "$out" | grep -q skip && [ ! -s ' + D4 + '/run.log ] || exit 1; done'),
      chk('업무 시간 밖에서는 지금처럼 돈다',
          'T="2_18:00 1_08:59 5_11:00 6_09:30 3_00:30 4_23:59"; ' + WEEK4 +
          '[ $rc = 0 ] && echo "$out" | grep -qx run && [ "$(grep -c . ' + D4 + '/run.log)" = 1 ] || exit 1; done')])

# ---------------------------------------------------------------- 5 자정을 넘긴 소요 시간
D5 = '/srv/lab/q5'
GEN5 = r'''BEGIN {
  srand(seed); n = 6 + int(rand() * 3); t = 1 + int(rand() * n); do { c = 1 + int(rand() * n) } while (c == t)
  base = 40 + int(rand() * 50)
  for (i = 1; i <= n; i++) {
    if (i == t)      { s = 84600 + int(rand() * 1500); d = 2600 + int(rand() * 800) }   # 23:30~23:55 시작, 자정을 넘는 가장 긴 실행
    else if (i == c) { s = 85800 + int(rand() * 500);  d = 900 + int(rand() * 600) }    # 23:50~ 시작, 자정을 넘는 짧은 실행
    else if (rand() < 0.5) { s = 300 + int(rand() * 5000); d = 300 + int(rand() * 2100) }   # 00:05~ 시작
    else             { s = 79200 + int(rand() * 1800); d = 300 + int(rand() * 2100) }   # 22:00~22:30 시작
    e = (s + d) % 86400; id = base + i
    printf "%02d:%02d:%02d backup run=%d start\n", int(s / 3600), int(s % 3600 / 60), s % 60, id
    printf "%02d:%02d:%02d backup run=%d end\n", int(e / 3600), int(e % 3600 / 60), e % 60, id
    if (i == t) print id, d > outf
  }
}'''
S5 = (f"umask 022; rm -rf {D5} /tmp/longest.txt /var/tmp/.lab1404_q5; mkdir -p {D5}; " + put('/var/tmp/.lab1404_gen5.awk', GEN5) + "; "
      f"awk -v seed={RAND(1, 30000)} -v outf=/var/tmp/.lab1404_q5 -f /var/tmp/.lab1404_gen5.awk > {D5}/backup.log; rm -f /var/tmp/.lab1404_gen5.awk")
b.nt('자정을 넘긴 백업이 가장 오래 걸렸다',
     f'밤마다 도는 백업의 시작·끝이 `{D5}/backup.log` 에 `시:분:초 backup run=번호 start|end` 꼴로 남아 있습니다. 날짜는 적혀 있지 않고, 한 번의 실행은 24시간보다 짧습니다. '
     '백업이 점점 길어진다는 말이 있어 실행마다 걸린 시간을 보려고 합니다.\n\n'
     '**가장 오래 걸린 실행** 의 번호(숫자만)와 걸린 시간(초)을 공백으로 띄워 한 줄로 `/tmp/longest.txt` 에 쓰세요. 예: `57 3120`',
     '시:분:초를 초로 바꾸려면 awk 에서 `split($1, t, ":")` 로 나눠 `t[1]*3600 + t[2]*60 + t[3]` 을 계산합니다. 끝 시각에서 시작 시각을 뺀 값이 음수면 무슨 뜻일까요?',
     f"cat {D5}/backup.log\n"
     f"awk '{{ split($1, t, \":\"); s = t[1] * 3600 + t[2] * 60 + t[3]; id = $3; sub(/^run=/, \"\", id)\n"
     f"       if ($4 == \"start\") st[id] = s\n"
     f"       else {{ d = s - st[id]; if (d < 0) d += 86400; print id, d }} }}' {D5}/backup.log | sort -k2 -n | tail -1 > /tmp/longest.txt\n"
     f"cat /tmp/longest.txt\n\n"
     f"# 23:50 에 시작해 00:20 에 끝난 실행은 그냥 빼면 음수가 된다. 하루(86400초)보다 짧다는 걸 알면 음수에 86400 을 더하면 된다\n"
     f"# 로그에 날짜까지 남기면(date '+%F %T' 나 에포크 초) 이런 보정 없이 date -d 로 바로 뺄 수 있다",
     S5,
     [chk('한 줄에 번호와 초 두 값을 썼다', '[ "$(grep -c . /tmp/longest.txt)" = 1 ] && [ "$(awk \'{print NF}\' /tmp/longest.txt)" = 2 ]'),
      chk('가장 오래 걸린 실행과 그 시간이 맞다', '[ "$(sed "s/run=//" /tmp/longest.txt | awk \'{print $1, $2}\')" = "$(cat /var/tmp/.lab1404_q5)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 서비스마다 시작한 시각을 본다
ps -eo lstart,args | grep '[s]rv/lab/q3/svc'

# 설정 파일이 바뀐 시각을 초까지 본다
ls -l --time-style='+%m-%d %T' /srv/lab/q3/conf

''' + EX + '''# 설정 시각이 시작 시각보다 뒤인 서비스의 이름을 한 줄에 하나씩 적는다
printf '%s\\n' report > /tmp/stale.txt

# 설정이 최근에 바뀐 서비스가 모두 답은 아니다. 고친 뒤 이미 재시작했다면 시작 시각이 더 뒤다''',
    5: '''# 시작과 끝이 짝지어 나온다. 눈으로 보면 자정을 넘긴 실행이 둘 있다
cat /srv/lab/q5/backup.log

''' + EX + '''# 가장 길어 보이는 실행의 시간을 센다. 자정까지(24:00:00 - 23:37:40)와 자정 뒤(00:28:25)를 더한다
echo $(( (24*3600) - (23*3600 + 37*60 + 40) + (28*60 + 25) ))
echo '90 3045' > /tmp/longest.txt

# 끝난 시각에서 시작 시각을 그냥 빼면 음수가 나온다. 거기에 하루(86400초)를 더해도 같은 값이다
# 로그에 날짜까지 남기면 이런 보정이 필요 없다''',
})

if __name__ == '__main__':
    preview(b)
