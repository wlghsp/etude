import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1079: 시스템 설계 단원 94(배치 작업 설계) 실습 3 — 배치를 감싸는 리눅스 도구(flock, mv, xargs -P, timeout)로 운영 문제를 고친다. 911 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 94 는 23%(퀴즈 908·909, 실습 910·911).
# 비교한 세트: 908(두 번 반영·실행 시각에 묶인 날짜·이어서 하기·다음 실행과 겹침 퀴즈), 909(늦은 주문·반쯤 쓴 파일·나쁜 행·나눠 읽기·1년 치 퀴즈),
#   910(멱등 집계·날짜 인자·실패 감시), 911(늦은 결제·깨진 줄·멈춘 1년 치 이어서 하기). 리눅스 단원의 flock 세트(677·690 등)는 잠금 자체를,
#   여기는 배치 설계 맥락(겹침, 다음 작업과의 약속)을 다룬다.
#   겹치지 않게: 908 의 "다음 실행과 겹침" 을 flock 으로, 909 의 "반쯤 쓴 파일" 을 같은 디렉터리 임시 파일 + mv 와 _SUCCESS 표시로 실습한다.
#   새로: xargs -P 로 나눠 돌려 시간 안에 끝내기, timeout 으로 멈춘 배치를 끊고 실패를 남기기.
# 샌드박스 linux(etude-linux, util-linux flock, coreutils timeout). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body='', files=()):
    s = "rm -rf /srv/lab /srv/out /srv/.lab* /tmp/*.txt /tmp/.lab*; mkdir -p /srv/lab /srv/out"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"
    return s

def ms(): return '$(($(date +%s%N) / 1000000))'

b = SetBuilder(1079, '겹치거나 멈춘 배치 다루기 실습: 겹쳐 도는 실행 막기, 반쯤 쓴 파일 안 보이게, 나눠서 시간 안에, 멈춘 배치 끊기, 다 끝났다는 표시',
               '배치 작업을 감싸는 리눅스 도구로 운영 문제를 고칩니다. 앞 실행이 안 끝났는데 다음 실행이 겹치는 것을 `flock` 으로 막고, 읽는 쪽이 반쯤 쓴 파일을 가져가지 않게 임시 파일과 `mv` 를 쓰고, '
               '`xargs -P` 로 나눠 돌려 정해진 시간 안에 끝내고, 멈춘 배치를 `timeout` 으로 끊어 실패를 남기고, 출력 디렉터리에 다 끝났다는 표시를 마지막에 둡니다.',
               'linux', '시스템 설계', 94, 0, '🗂️',
               [{"title": "flock(1)", "url": "https://man7.org/linux/man-pages/man1/flock.1.html"},
                {"title": "rename(2): 원자적 교체", "url": "https://man7.org/linux/man-pages/man2/rename.2.html"},
                {"title": "timeout(1)", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"}], 1079)
b.use_case = '밤 배치가 겹쳐 돌거나, 다음 작업이 반쯤 쓴 파일을 가져가거나, 아침까지 안 끝나거나, 멈춘 채 조용할 때 바로 손볼 수 있어요.'

# 1 flock
RUN1 = ("#!/bin/sh\n# cron 이 5분마다 부르는 정산 배치. 가끔 5분보다 오래 걸린다\n"
        "echo \"start $$\" >> /srv/out/settle.log\nsleep ${WORK:-2}\necho \"end $$\" >> /srv/out/settle.log\n")
S1 = setup(files=[('run.sh', RUN1)])
b.nt('앞 실행이 안 끝났으면 다음 실행은 건너뛰기(flock)',
     '`/srv/lab/run.sh` 는 cron 이 5분마다 부르는 정산 배치입니다. 데이터가 많은 날은 5분보다 오래 걸려 **다음 실행이 겹쳐서** 같은 정산을 두 번 합니다(`/srv/out/settle.log` 에 `start` 가 연달아 찍힘).\n\n'
     '`run.sh` 를 고쳐서 앞 실행이 아직 돌고 있으면 새 실행은 **기다리지 않고 바로** 아무 일도 하지 않고 끝나게(종료 코드 0) 하세요. 앞 실행이 끝난 뒤의 실행은 정상으로 돌아야 합니다. 잠금 파일은 `/var/lock/settle.lock` 을 쓰세요.',
     '`flock -n 잠금파일 명령` 은 잠금을 못 잡으면 바로 실패합니다. 스크립트 안에서 쓰려면 `exec 9>/var/lock/settle.lock` 로 파일을 열고 `flock -n 9 || exit 0` 을 맨 앞에 둡니다. 그 파일을 열어 둔 프로세스가 모두 끝나면(죽어도) 잠금은 저절로 풀립니다.',
     "sed -i '2a exec 9>/var/lock/settle.lock\\nflock -n 9 || exit 0' /srv/lab/run.sh\ncat /srv/lab/run.sh\n"
     "/srv/lab/run.sh & sleep 0.3; /srv/lab/run.sh; echo $?; wait; cat /srv/out/settle.log\n\n"
     "# 잠금 파일을 '있으면 건너뜀' 으로 직접 만들면 배치가 죽었을 때 파일이 남아 영영 안 돈다. flock 은 프로세스가 끝나면 커널이 풀어 준다",
     S1,
     [chk('겹쳐 부른 실행은 바로 끝나고 일은 한 번만 한다',
          f'rm -f /srv/out/settle.log; WORK=2 /srv/lab/run.sh & sleep 0.4; s={ms()}; WORK=2 /srv/lab/run.sh; r=$?; e={ms()}; wait; '
          '[ $r = 0 ] && [ $((e - s)) -lt 1000 ] && [ $(grep -c "^start" /srv/out/settle.log) = 1 ] && [ $(grep -c "^end" /srv/out/settle.log) = 1 ]'),
      chk('앞 실행이 끝난 뒤에는 정상으로 돈다', 'rm -f /srv/out/settle.log; WORK=0 /srv/lab/run.sh; WORK=0 /srv/lab/run.sh; [ $(grep -c "^start" /srv/out/settle.log) = 2 ]')])

# 2 atomic mv
REP2 = ("#!/bin/sh\n# 매출 보고서를 만든다. 다른 팀이 수시로 /srv/out/report.csv 를 읽어 간다\n"
        "out=/srv/out/report.csv\necho 'store,amount' > $out\n"
        "for i in $(seq 1 20); do echo \"s$i,$((i * ${BASE:-100}))\" >> $out; [ -n \"$SLOW\" ] && sleep 0.05; done\nexit 0\n")
S2 = setup(files=[('report.sh', REP2)]) + '; BASE=1 /srv/lab/report.sh'
b.nt('읽는 쪽이 반쯤 쓴 보고서를 가져가지 않게 하기',
     '`/srv/lab/report.sh` 는 `/srv/out/report.csv` 를 그 자리에서 한 줄씩 씁니다. 다른 팀이 아무 때나 이 파일을 읽어 가는데, 만드는 도중에 읽으면 **반쯤 쓴 파일**(앞 몇 줄만 있는)을 가져가 매출이 적게 집계됩니다.\n\n'
     '`report.sh` 를 고쳐서 읽는 쪽에는 언제나 **이전의 완성된 보고서 아니면 새 완성된 보고서**만 보이게 하세요. 결과 내용(머리줄 + 20줄)과 경로는 그대로입니다.',
     '같은 디렉터리에 임시 파일(`/srv/out/.report.csv.tmp` 등)로 다 쓴 뒤 `mv 임시 /srv/out/report.csv` 하세요. 같은 파일 시스템 안의 `mv` 는 rename 이라 한순간에 바뀝니다. `/tmp` 처럼 다른 파일 시스템에서 옮기면 복사가 되어 다시 반쯤 쓴 순간이 생길 수 있습니다.',
     "sed -i 's#^out=/srv/out/report.csv#final=/srv/out/report.csv; out=/srv/out/.report.csv.tmp#; s#^exit 0#mv \"$out\" \"$final\"#' /srv/lab/report.sh\ncat /srv/lab/report.sh; /srv/lab/report.sh; cat /srv/out/report.csv | head -3\n\n"
     "# 읽는 쪽이 있는 파일은 제자리에서 고쳐 쓰지 않는다. 임시 파일에 다 쓰고 rename 으로 바꾸면 읽는 쪽은 옛 파일 아니면 새 파일만 본다",
     S2,
     [chk('만드는 도중에 읽어도 늘 완성된 보고서만 보인다',
          'BASE=1 /srv/lab/report.sh; SLOW=1 BASE=100 /srv/lab/report.sh & ok=1; for i in $(seq 1 15); do n=$(wc -l < /srv/out/report.csv 2>/dev/null); [ "$n" = 21 ] || ok=0; sleep 0.05; done; wait; [ $ok = 1 ]'),
      chk('다 만든 뒤에는 새 보고서다', 'BASE=7 /srv/lab/report.sh; [ "$(sed -n 21p /srv/out/report.csv)" = "s20,140" ] && [ "$(head -1 /srv/out/report.csv)" = "store,amount" ] && [ $(wc -l < /srv/out/report.csv) = 21 ]')])

# 3 xargs -P
PROC3 = ("#!/bin/sh\n# 상점 파일 하나를 처리한다(외부 API 를 불러서 한 파일에 0.4초쯤 걸린다). 사용: process.sh 파일\n"
         "sleep 0.4\nn=$(wc -l < \"$1\")\necho \"$(basename \"$1\" .csv) $n\" > /srv/out/done/$(basename \"$1\" .csv).txt\n")
ALL3 = "#!/bin/sh\n# 밤 배치: 상점 파일을 모두 처리한다\nmkdir -p /srv/out/done\nfor f in /srv/lab/in/*.csv; do /srv/lab/process.sh \"$f\"; done\n"
S3 = setup(r'''mkdir -p in
for i in $(seq 1 24); do n=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 30 + 1 )); seq 1 $n > in/shop$i.csv; done
''', [('process.sh', PROC3), ('all.sh', ALL3)])
b.nt('파일 24개를 나눠 처리해 시간 안에 끝내기(xargs -P)',
     '`/srv/lab/all.sh` 는 상점 파일 24개(`/srv/lab/in/*.csv`)를 하나씩 `/srv/lab/process.sh` 로 처리합니다. 한 파일에 0.4초쯤 걸려 전체가 10초 가까이 걸리는데, 상점이 늘면서 아침 업무 시작 전에 끝나지 않게 되었습니다. `process.sh` 는 외부 API 를 부르느라 기다리는 시간이 대부분이라 동시에 여러 개를 돌려도 됩니다. 단, API 쪽 한도 때문에 **동시에 4개까지만** 허용됩니다.\n\n'
     '`all.sh` 를 고쳐서 **동시에 최대 4개씩** 처리해 전체가 **4초 안에** 끝나게 하세요. 모든 파일이 처리되어야 합니다(`/srv/out/done/` 에 상점마다 결과 파일).',
     '`ls /srv/lab/in/*.csv | xargs -P 4 -n 1 /srv/lab/process.sh` 는 한 번에 파일 하나씩을 넘기며 최대 4개를 동시에 돌립니다. `xargs` 는 모두 끝날 때까지 기다리므로 그 뒤에 다른 일을 이어도 됩니다.',
     "cat > /srv/lab/all.sh <<'EOF'\n#!/bin/sh\nmkdir -p /srv/out/done\nls /srv/lab/in/*.csv | xargs -P 4 -n 1 /srv/lab/process.sh\nEOF\ntime /srv/lab/all.sh; ls /srv/out/done | wc -l\n\n"
     "# 기다림이 대부분인 작업은 나눠 돌리면 시간이 거의 나눈 수만큼 준다. 동시 수는 상대(API, DB)가 견딜 만큼으로 묶어야 한다. 끝없이 늘리면 상대를 쓰러뜨린다",
     S3,
     [chk('4초 안에 모든 파일을 처리한다',
          f'rm -rf /srv/out/done; s={ms()}; /srv/lab/all.sh >/dev/null 2>&1; e={ms()}; [ $((e - s)) -lt 4000 ] && [ $(ls /srv/out/done | wc -l) = 24 ] && '
          'for f in /srv/lab/in/*.csv; do b=$(basename $f .csv); [ "$(cat /srv/out/done/$b.txt)" = "$b $(wc -l < $f)" ] || exit 1; done'),
      chk('동시에 4개를 넘지 않는다',
          'cp /srv/lab/process.sh /tmp/.lab_p3; printf "#!/bin/sh\\nmkdir /tmp/.lab_c3/\\$\\$; ls /tmp/.lab_c3 | wc -l >> /tmp/.lab_m3\\n/tmp/.lab_p3 \\"\\$1\\"\\nrmdir /tmp/.lab_c3/\\$\\$\\n" > /srv/lab/process.sh; '
          'rm -rf /tmp/.lab_c3 /tmp/.lab_m3 /srv/out/done; mkdir -p /tmp/.lab_c3; /srv/lab/all.sh >/dev/null 2>&1; cp /tmp/.lab_p3 /srv/lab/process.sh; '
          'm=$(sort -n /tmp/.lab_m3 | tail -1); rm -rf /tmp/.lab_c3 /tmp/.lab_m3 /tmp/.lab_p3; [ -n "$m" ] && [ $m -le 4 ] && [ $m -ge 2 ]')])

# 4 timeout
NIGHT4 = ("#!/bin/sh\n# 밤 배치 실행기. 결과를 /srv/out/status 에 남기면 감시가 아침에 본다\n"
          "/srv/lab/sync.sh\necho \"ok $(date +%s)\" > /srv/out/status\n")
SYNC4 = "#!/bin/sh\n# 거래처 서버에서 파일을 받아 온다. 거래처가 응답을 안 하면 끝없이 기다린다\nsleep ${HANG:-0}\necho synced >> /srv/out/sync.log\n"
S4 = setup(files=[('nightly.sh', NIGHT4), ('sync.sh', SYNC4)])
b.nt('멈춘 배치를 시간 제한으로 끊고 실패를 남기기(timeout)',
     '`/srv/lab/nightly.sh` 는 `/srv/lab/sync.sh` 를 부르고 끝나면 `/srv/out/status` 에 `ok 시각` 을 씁니다. 지난밤 거래처 서버가 응답하지 않아 `sync.sh` 가 **끝나지 않고 멈춰** 있었고, status 가 갱신되지 않아 아침까지 아무도 몰랐습니다(`HANG=초` 로 멈춤을 흉내 낼 수 있습니다).\n\n'
     '`nightly.sh` 를 고쳐서 `sync.sh` 가 **2초 안에** 끝나지 않으면 끊고, status 에 `fail 시각` 을 쓰고 **종료 코드 1** 로 끝나게 하세요. 제때 끝나면 지금처럼 `ok 시각` 을 쓰고 종료 코드 0 입니다.',
     '`timeout 2 명령` 은 2초가 지나면 명령을 끊고 종료 코드 124 를 돌려줍니다. `if timeout 2 /srv/lab/sync.sh; then ok...; else fail...; exit 1; fi` 처럼 씁니다.',
     "cat > /srv/lab/nightly.sh <<'EOF'\n#!/bin/sh\nif timeout 2 /srv/lab/sync.sh; then\n  echo \"ok $(date +%s)\" > /srv/out/status\nelse\n  echo \"fail $(date +%s)\" > /srv/out/status\n  exit 1\nfi\nEOF\n"
     "HANG=5 /srv/lab/nightly.sh; echo $?; cat /srv/out/status\n\n"
     "# 끝나지 않는 배치는 실패한 배치보다 위험하다. 실패는 알림이 가지만 멈춤은 조용하다. 모든 외부 호출과 배치 전체에 시간 제한을 두고, 감시는 '마지막 성공 시각' 이 오래되면 울리게 한다",
     S4,
     [chk('멈추면 2초쯤에 끊고 fail 과 종료 코드 1',
          f'rm -f /srv/out/status; s={ms()}; HANG=6 /srv/lab/nightly.sh >/dev/null 2>&1; r=$?; e={ms()}; [ $r = 1 ] && [ $((e - s)) -lt 3500 ] && [ $((e - s)) -ge 1500 ] && grep -q "^fail [0-9]" /srv/out/status'),
      chk('제때 끝나면 ok 와 종료 코드 0', 'rm -f /srv/out/status; HANG=0 /srv/lab/nightly.sh >/dev/null 2>&1; r=$?; [ $r = 0 ] && grep -q "^ok [0-9]" /srv/out/status')])

# 5 _SUCCESS
EXP5 = ("#!/bin/sh\n# 오늘 주문을 상점별 파일로 나눠 /srv/out/orders/ 에 쓴다. 다음 작업(load.sh)이 이 디렉터리를 가져간다\n"
        "d=/srv/out/orders\nrm -rf $d; mkdir -p $d\n"
        "for s in a b c d e f; do\n  seq 1 50 | sed \"s/^/$s,/\" > $d/part-$s.csv\n  [ -n \"$SLOW\" ] && sleep 0.15\ndone\nexit 0\n")
LOAD5 = ("#!/bin/sh\n# 다음 작업: 주문 디렉터리가 있으면 바로 가져가 줄 수를 센다\n"
         "d=/srv/out/orders\n[ -d $d ] || { echo 'not ready'; exit 2; }\ncat $d/part-*.csv | wc -l\n")
S5 = setup(files=[('export.sh', EXP5), ('load.sh', LOAD5)])
b.nt('다 쓴 뒤에만 가져가게: _SUCCESS 표시',
     '`/srv/lab/export.sh` 는 주문을 상점별 파일 6개로 나눠 `/srv/out/orders/` 에 씁니다. 다음 작업 `/srv/lab/load.sh` 는 디렉터리가 **있기만 하면** 가져가서, 6개 중 몇 개만 쓰인 상태를 가져가는 일이 생깁니다(정상은 300줄).\n\n'
     '두 스크립트를 고치세요.\n\n'
     '- `export.sh`: 파일을 모두 쓴 **마지막에** 빈 파일 `/srv/out/orders/_SUCCESS` 를 만듭니다.\n'
     '- `load.sh`: `_SUCCESS` 가 없으면 `not ready` 를 출력하고 종료 코드 2 로 끝납니다. 있으면 지금처럼 줄 수를 출력합니다.',
     'export 는 맨 끝(`exit 0` 앞)에 `touch $d/_SUCCESS`, load 는 `[ -d $d ]` 대신 `[ -f $d/_SUCCESS ]` 를 확인합니다. 디렉터리를 처음에 지우고 다시 만들기 때문에 이전 실행의 표시는 남지 않습니다.',
     "sed -i 's#^exit 0#touch $d/_SUCCESS\\nexit 0#' /srv/lab/export.sh\nsed -i 's#\\[ -d $d \\]#[ -f $d/_SUCCESS ]#' /srv/lab/load.sh\n"
     "SLOW=1 /srv/lab/export.sh & sleep 0.3; /srv/lab/load.sh; wait; /srv/lab/load.sh\n\n"
     "# 여러 파일로 된 출력은 rename 한 번으로 바꿀 수 없으니 '다 끝났다' 는 표시를 마지막에 둔다(Hadoop·Spark 의 _SUCCESS). 읽는 쪽은 표시만 보고 판단한다",
     S5,
     [chk('쓰는 도중에는 not ready 와 종료 코드 2',
          'SLOW=1 /srv/lab/export.sh & sleep 0.35; o=$(/srv/lab/load.sh 2>/dev/null); r=$?; wait; [ "$o" = "not ready" ] && [ $r = 2 ]'),
      chk('다 쓴 뒤에는 300줄을 가져간다', '/srv/lab/export.sh; [ -f /srv/out/orders/_SUCCESS ] && [ "$(/srv/lab/load.sh 2>/dev/null | tr -d " ")" = 300 ]')])

b.choice('rename 을 다른 파일 시스템에서 하면',
         '보고서를 `/tmp/report.tmp` 에 다 쓴 뒤 `mv /tmp/report.tmp /srv/out/report.csv` 로 옮깁니다. `/tmp` 는 tmpfs, `/srv/out` 은 디스크(서로 다른 파일 시스템)입니다. 읽는 쪽에게는?',
         '파일 시스템이 다르면 mv 는 rename 을 할 수 없습니다.',
         ['mv 가 복사 후 삭제로 바뀌어, 복사 도중 반쯤 쓴 파일이 보일 수 있다', '같은 파일 시스템일 때처럼 한순간에 바뀐다', 'mv 가 실패해 보고서가 바뀌지 않는다', '읽는 쪽이 잠금을 기다리게 된다'], 0,
         '`mv` 는 같은 파일 시스템이면 rename(원자적)이지만, 다르면 대상 경로에 복사하고 원본을 지웁니다. 복사 중인 대상 파일이 읽는 쪽에 보이므로 임시 파일은 대상과 같은 디렉터리(같은 파일 시스템)에 둡니다.')

b.fill('앞 실행이 돌고 있으면 바로 끝내기',
       'cron 이 5분마다 부르는 배치가 앞 실행과 겹치지 않게, 잠금을 못 잡으면 기다리지 않고 바로 끝내려 합니다. 빈칸을 고르세요.',
       '잠금을 기다리지 않는(non-blocking) 옵션입니다.',
       '*/5 * * * * flock {0} /var/lock/settle.lock /srv/lab/run.sh',
       ['-n', '-w 300', '-x', '-u'], [0],
       '`flock -n` 은 잠금을 못 잡으면 바로 실패로 끝납니다. `-w 300` 은 300초까지 기다리므로 실행이 줄줄이 밀릴 수 있고, `-x` 는 배타 잠금(기본값)이라 기다리는 동작은 그대로이며, `-u` 는 잠금을 푸는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 잠금 파일을 열어(9번) 잠가 본다. 앞 실행이 쥐고 있으면 기다리지 않고(-n) 0 으로 끝낸다. 스크립트가 끝나면 잠금은 저절로 풀린다
```edit /srv/lab/run.sh
 # cron 이 5분마다 부르는 정산 배치. 가끔 5분보다 오래 걸린다
+exec 9>/var/lock/settle.lock
+flock -n 9 || exit 0
 echo "start $$" >> /srv/out/settle.log
```

cat /srv/lab/run.sh
/srv/lab/run.sh & sleep 0.3; /srv/lab/run.sh; echo $?; wait; cat /srv/out/settle.log

# 잠금 파일을 '있으면 건너뜀' 으로 직접 만들면 배치가 죽었을 때 파일이 남아 영영 안 돈다. flock 은 프로세스가 끝나면 커널이 풀어 준다''',
    2: '''# 쓰는 동안은 임시 파일에 쓰고, 다 쓴 뒤 mv 로 이름을 바꾼다
```edit /srv/lab/report.sh
 # 매출 보고서를 만든다. 다른 팀이 수시로 /srv/out/report.csv 를 읽어 간다
-out=/srv/out/report.csv
+final=/srv/out/report.csv; out=/srv/out/.report.csv.tmp
 echo 'store,amount' > $out
 for i in $(seq 1 20); do echo "s$i,$((i * ${BASE:-100}))" >> $out; [ -n "$SLOW" ] && sleep 0.05; done
-exit 0
+mv "$out" "$final"
```

cat /srv/lab/report.sh; /srv/lab/report.sh; cat /srv/out/report.csv | head -3

# 읽는 쪽이 있는 파일은 제자리에서 고쳐 쓰지 않는다. 임시 파일에 다 쓰고 rename 으로 바꾸면 읽는 쪽은 옛 파일 아니면 새 파일만 본다''',
    3: '''# for 로 하나씩 돌리지 말고 xargs 로 한 번에 4개씩(-P 4) 나눠 돌린다. -n 1 은 한 번에 파일 하나를 넘긴다
```edit /srv/lab/all.sh
 mkdir -p /srv/out/done
-for f in /srv/lab/in/*.csv; do /srv/lab/process.sh "$f"; done
+ls /srv/lab/in/*.csv | xargs -P 4 -n 1 /srv/lab/process.sh
```

time /srv/lab/all.sh; ls /srv/out/done | wc -l

# 기다림이 대부분인 작업은 나눠 돌리면 시간이 거의 나눈 수만큼 준다. 동시 수는 상대(API, DB)가 견딜 만큼으로 묶어야 한다. 끝없이 늘리면 상대를 쓰러뜨린다''',
    4: '''# 2초가 넘으면 끊고(timeout 2), 성공했을 때만 ok 를 적는다. 실패하거나 끊기면 fail 과 종료 코드 1 을 남긴다
```edit /srv/lab/nightly.sh
 # 밤 배치 실행기. 결과를 /srv/out/status 에 남기면 감시가 아침에 본다
-/srv/lab/sync.sh
-echo "ok $(date +%s)" > /srv/out/status
+if timeout 2 /srv/lab/sync.sh; then
+  echo "ok $(date +%s)" > /srv/out/status
+else
+  echo "fail $(date +%s)" > /srv/out/status
+  exit 1
+fi
```

HANG=5 /srv/lab/nightly.sh; echo $?; cat /srv/out/status

# 끝나지 않는 배치는 실패한 배치보다 위험하다. 실패는 알림이 가지만 멈춤은 조용하다. 모든 외부 호출과 배치 전체에 시간 제한을 두고, 감시는 '마지막 성공 시각' 이 오래되면 울리게 한다''',
    5: '''# 모두 쓴 뒤에 _SUCCESS 라는 빈 파일을 만든다
```edit /srv/lab/export.sh
 done
+touch $d/_SUCCESS
 exit 0
```

# 폴더가 있는지가 아니라 _SUCCESS 가 있는지를 본다
```edit /srv/lab/load.sh
 d=/srv/out/orders
-[ -d $d ] || { echo 'not ready'; exit 2; }
+[ -f $d/_SUCCESS ] || { echo 'not ready'; exit 2; }
 cat $d/part-*.csv | wc -l
```

SLOW=1 /srv/lab/export.sh & sleep 0.3; /srv/lab/load.sh; wait; /srv/lab/load.sh

# 여러 파일로 된 출력은 rename 한 번으로 바꿀 수 없으니 '다 끝났다' 는 표시를 마지막에 둔다(Hadoop·Spark 의 _SUCCESS). 읽는 쪽은 표시만 보고 판단한다'''
})

if __name__ == '__main__':
    preview(b)
