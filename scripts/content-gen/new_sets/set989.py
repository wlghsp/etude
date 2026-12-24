import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 989: systemd 타이머 운영 실습. 리눅스 단원 58(운영 실습과 systemd), 984(소켓 활성화) 뒤 (2026-12-03, 책 보강 후보 8,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 7.6~7.7 작업 예약 — 내용은 새로 씀).
# 샌드박스 linux-systemd(Rocky 9, systemd 가 PID 1).
# 비교한 세트: 382(타이머 유닛 만들기 OnCalendar=daily·list-timers 저장), 431(타이머 키 퀴즈: OnCalendar·Persistent·AccuracySec 등),
#   547(systemd-run 한 번 실행·--on-active 로 예약), 728(cron 환경 재현).
# 새 각도: 타이머가 부른 작업이 실패했는지 LAST·Result 로 읽기, 달력 표현식을 systemd-analyze calendar 로 검증하며 평일 시각 타이머 만들기,
#   이름이 틀린 Unit= 때문에 시작조차 못 한 타이머 고치기, systemd-run 으로 잘못 예약한 한 번 실행을 찾아 취소하기.

NAMES = "backup cleanup report"
CLEAN = ("for n in " + NAMES + " rotate sync syncjob; do systemctl stop $n.timer $n.service 2>/dev/null; systemctl disable $n.timer 2>/dev/null; done; "
         "for t in $(systemctl list-units --type=timer --all --plain --no-legend | awk '{print $1}' | grep '^run-'); do systemctl stop $t; done; "
         "for n in " + NAMES + " rotate sync syncjob; do rm -f /etc/systemd/system/$n.timer /etc/systemd/system/$n.service; done; "
         "rm -f /tmp/*.txt /srv/ticket.txt; rm -rf /srv/data /var/lib/syncjob; systemctl daemon-reload; systemctl reset-failed 2>/dev/null; true")
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"
ONESHOT = lambda name, cmd: f"printf '[Unit]\\nDescription={name} job\\n\\n[Service]\\nType=oneshot\\nExecStart=/bin/sh -c \"{cmd}\"\\n' > /etc/systemd/system/{name}.service"

b = SetBuilder(989, 'systemd 타이머 운영: 실패한 예약 작업 찾기, 달력 표현식 검증하며 만들기, 시작 못 한 타이머 고치기, 잘못 건 한 번 예약 취소',
               'cron 대신 쓰는 systemd 타이머를 운영 관점에서 다룹니다. 지난 실행이 실패한 타이머를 찾아 종료 코드를 읽고, 달력 표현식을 systemd-analyze 로 확인하며 평일 타이머를 만들고, 대상 서비스 이름이 틀려 시작조차 못 한 타이머를 고치고, systemd-run 으로 잘못 걸어 둔 한 번 실행을 찾아 취소합니다.',
               'linux-systemd', '리눅스', 58, 0, '⏰',
               [{"title": "systemd.timer(5)", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html"}, {"title": "systemd.time(7) 달력 표현식", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html"}, {"title": "systemd-run(1)", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd-run.html"}], 989)
b.use_case = '"밤마다 도는 백업이 돌았는지", "예약 작업이 왜 안 돌았는지" 를 확인하거나, 실수로 걸어 둔 위험한 예약을 실행 전에 지우는 데 써요.'

# 1: 세 타이머가 1초 뒤 한 번씩 돌았다. 하나의 작업이 무작위 종료 코드로 실패
FAILED = (CLEAN + "; f=$(printf 'backup\\ncleanup\\nreport\\n' | shuf -n1); c=" + RAND(2, 8) + "; for n in " + NAMES + "; do "
          "if [ $n = $f ]; then x=\"echo start; exit $c\"; else x=\"echo ok\"; fi; "
          "printf '[Unit]\\nDescription=%s job\\n\\n[Service]\\nType=oneshot\\nExecStart=/bin/sh -c \"%s\"\\n' $n \"$x\" > /etc/systemd/system/$n.service; "
          "printf '[Timer]\\nOnActiveSec=1s\\nOnUnitActiveSec=1h\\nAccuracySec=1s\\n' > /etc/systemd/system/$n.timer; done; "
          "systemctl daemon-reload; for n in " + NAMES + "; do systemctl start $n.timer; done; sleep 4")
FAILNAME = "for n in " + NAMES + "; do [ \"$(systemctl show -p Result --value $n.service)\" = exit-code ] && echo $n.timer; done"
b.nt('지난 실행이 실패한 타이머 찾기',
     '`backup`, `cleanup`, `report` 세 타이머가 방금 한 번씩 작업을 돌렸습니다. 이 중 **작업이 실패한 타이머 이름**(`이름.timer`)을 `/tmp/failed.txt` 에, 그 작업의 **종료 코드**를 `/tmp/code.txt` 에 숫자만 적으세요.',
     '`systemctl list-timers --all` 의 LAST·ACTIVATES 열로 타이머와 서비스를 잇고, 서비스 쪽의 결과(`Result`)와 종료 상태(`ExecMainStatus`)는 `systemctl status` 나 `systemctl show -p` 로 봅니다.',
     "systemctl list-timers --all --no-pager\nfor n in backup cleanup report; do echo \"$n $(systemctl show -p Result -p ExecMainStatus --value $n.service | tr '\\n' ' ')\"; done\n"
     "for n in backup cleanup report; do [ \"$(systemctl show -p Result --value $n.service)\" = exit-code ] && { echo $n.timer > /tmp/failed.txt; systemctl show -p ExecMainStatus --value $n.service > /tmp/code.txt; }; done\n"
     "journalctl -u $(sed 's/timer$/service/' /tmp/failed.txt) --no-pager | tail -3\n\n"
     "# 타이머는 시간만 맞춰 서비스를 시작할 뿐이라 타이머 자체는 계속 active(waiting) 다. 작업의 성공 여부는 서비스 쪽(Result·종료 코드·journalctl -u)에서 본다. 실패를 알림으로 받으려면 서비스에 OnFailure= 를 건다",
     FAILED,
     [chk('두 값을 저장했다', '[ -s /tmp/failed.txt ] && [ -s /tmp/code.txt ]'),
      chk('실패한 타이머가 맞다', 'e=$(' + FAILNAME + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/failed.txt)" = "$e" ]'),
      chk('종료 코드가 맞다', 'e=$(' + FAILNAME + '); s=${e%.timer}.service; [ "$(tr -d "[:space:]" < /tmp/code.txt)" = "$(systemctl show -p ExecMainStatus --value $s)" ]')])

# 2: 요청서에 무작위 시각
ROT = (CLEAN + "; h=" + RAND(1, 5) + "; m=$(printf '00\\n15\\n30\\n45\\n' | shuf -n1); "
       "printf '요청: rotate 작업을 월요일부터 금요일까지 매일 %02d:%s 에 돌려 주세요. 서버가 꺼져 있어 놓친 실행은 켜진 뒤 바로 한 번 돌려 주세요.\\n' $h $m > /srv/ticket.txt; "
       + ONESHOT('rotate', 'date >> /var/log/rotate-job.log') + "; systemctl daemon-reload")
WANT = "h=$(sed -n 's/.*매일 \\([0-9][0-9]\\):\\([0-9][0-9]\\).*/\\1:\\2/p' /srv/ticket.txt)"
b.nt('달력 표현식 검증하며 평일 타이머 만들기',
     '`/srv/ticket.txt` 의 요청대로 이미 있는 `rotate.service` 를 돌리는 `rotate.timer` 를 `/etc/systemd/system/` 에 만들고, 부팅 뒤에도 돌게 켜 두세요(지금도 동작 중이어야 합니다). 요청의 **두 조건**을 모두 지켜야 합니다.',
     '표현식은 `systemd-analyze calendar \'표현식\'` 으로 먼저 확인하면 정규화된 모양과 다음 실행 시각을 보여 줍니다. 요일 범위는 `..` 로 씁니다. 놓친 실행을 보정하는 키는 431 퀴즈에서 본 것입니다.',
     "cat /srv/ticket.txt\nt=$(sed -n 's/.*매일 \\([0-9][0-9]:[0-9][0-9]\\).*/\\1/p' /srv/ticket.txt)\nsystemd-analyze calendar \"Mon..Fri $t\"\n"
     "printf '[Unit]\\nDescription=rotate on weekdays\\n\\n[Timer]\\nOnCalendar=Mon..Fri *-*-* %s:00\\nPersistent=true\\n\\n[Install]\\nWantedBy=timers.target\\n' $t > /etc/systemd/system/rotate.timer\n"
     "systemctl daemon-reload\nsystemctl enable --now rotate.timer\nsystemctl list-timers rotate.timer --no-pager\n\n"
     "# Persistent=true 는 마지막 실행 시각을 디스크에 남겨, 꺼져 있던 동안 지나간 실행을 켜진 뒤 한 번 돌린다. 'Mon-Fri 2:30' 처럼 써도 systemd 가 Mon..Fri *-*-* 02:30:00 으로 정규화한다",
     ROT,
     [chk('rotate.timer 가 켜져 있고 부팅 때도 켜진다', 'systemctl is-active --quiet rotate.timer && [ "$(systemctl is-enabled rotate.timer)" = enabled ]'),
      chk('실행 시각이 요청과 같다', WANT + '; [ -n "$h" ] && systemctl show -p TimersCalendar --value rotate.timer | grep -q "OnCalendar=Mon..Fri \\*-\\*-\\* $h:00 "'),
      chk('놓친 실행을 보정한다', '[ "$(systemctl show -p Persistent --value rotate.timer)" = yes ]')])

# 3: Unit= 에 오타. 5초마다 도는 동기화 타이머가 시작조차 못 했다
SYNC = (CLEAN + "; mkdir -p /var/lib/syncjob; " + ONESHOT('syncjob', 'date > /var/lib/syncjob/stamp')
        + "; printf '[Unit]\\nDescription=sync every 5s\\n\\n[Timer]\\nOnCalendar=*:*:0/5\\nAccuracySec=1s\\nUnit=sync-job.service\\n\\n[Install]\\nWantedBy=timers.target\\n' > /etc/systemd/system/sync.timer; "
        "systemctl daemon-reload; systemctl enable sync.timer 2>/dev/null; systemctl start sync.timer 2>/dev/null; true")
b.nt('시작조차 못 한 타이머 고치기',
     '5초마다 `syncjob.service` 를 돌려 `/var/lib/syncjob/stamp` 를 갱신해야 하는 `sync.timer` 가 있는데, stamp 파일이 한 번도 생기지 않았습니다. 원인을 찾아 `sync.timer` 를 고치고 **다시 동작하게** 하세요. 작업 서비스(`syncjob.service`)는 고치지 마세요.',
     '타이머의 상태와 로그를 보세요(`systemctl status`, `journalctl -u`). `list-timers --all` 의 ACTIVATES 열이 무엇을 가리키는지도 확인하세요. 유닛 파일을 고친 뒤 systemd 가 다시 읽게 해야 합니다.',
     "systemctl status sync.timer --no-pager\njournalctl -u sync.timer --no-pager | tail -3\nsystemctl list-timers --all --no-pager | grep sync\n"
     "sed -i 's/^Unit=sync-job.service/Unit=syncjob.service/' /etc/systemd/system/sync.timer\nsystemctl daemon-reload\nsystemctl restart sync.timer\nsleep 6\nls -l /var/lib/syncjob/stamp\n\n"
     "# 타이머는 기본으로 같은 이름의 .service 를 부르고, Unit= 으로 다른 이름을 줄 수 있다. 가리킨 유닛이 없으면 \"unit ... to trigger not loaded\" 로 타이머 자체가 시작을 거부한다. 타이머와 서비스 이름이 같으면 Unit= 줄이 필요 없다(이 문제는 이름이 달라 필요하다)",
     SYNC,
     [chk('sync.timer 가 동작 중이다', 'systemctl is-active --quiet sync.timer'),
      chk('타이머가 작업 서비스를 가리킨다', '[ "$(systemctl show -p Triggers --value sync.timer)" = syncjob.service ]'),
      chk('stamp 가 새로 생긴다', 'rm -f /var/lib/syncjob/stamp; for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do [ -s /var/lib/syncjob/stamp ] && exit 0; sleep 0.5; done; exit 1')])

# 4: systemd-run 으로 걸린 한 번 실행 셋. 하나는 장부를 비워 버린다
RUNS = (CLEAN + "; mkdir -p /srv/data; seq 1 50 | sed 's/^/row,/' > /srv/data/ledger.csv; "
        "for x in 'touch /srv/data/heartbeat' 'truncate -s 0 /srv/data/ledger.csv' 'du -s /srv/data'; do echo \"$x\"; done | shuf | while read -r cmd; do "
        "systemd-run --quiet --on-active=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 60 + 60 ))min /usr/bin/$cmd; done; true")
BAD = ("for t in $(systemctl list-units --type=timer --plain --no-legend | awk '{print $1}' | grep '^run-'); do "
       "s=$(systemctl show -p Triggers --value $t); systemctl show -p ExecStart --value $s | grep -q truncate && echo $t; done")
GOOD = ("n=0; for t in $(systemctl list-units --type=timer --plain --no-legend | awk '{print $1}' | grep '^run-'); do "
        "s=$(systemctl show -p Triggers --value $t); systemctl show -p ExecStart --value $s | grep -Eq 'touch|du ' && systemctl is-active --quiet $t && n=$((n + 1)); done; [ $n = 2 ]")
b.nt('잘못 걸어 둔 한 번 예약 취소하기',
     '누군가 `systemd-run` 으로 한 시간쯤 뒤에 한 번 돌 작업 셋을 예약해 두었습니다. 그중 하나는 `/srv/data/ledger.csv` 를 **비워 버리는** 작업이라 실행 전에 막아야 합니다. 그 예약 **하나만** 취소하세요. 나머지 두 예약은 그대로 두어야 합니다.',
     '`systemd-run` 으로 만든 타이머는 `run-` 으로 시작하는 임시 유닛이고, 설명(DESCRIPTION)에 실행할 명령이 적힙니다. `systemctl list-timers` 와 `systemctl list-units --type=timer` 로 찾아 보세요.',
     "systemctl list-units --type=timer --no-pager | grep run-\nt=$(systemctl list-units --type=timer --plain --no-legend | grep truncate | awk '{print $1}')\n"
     "systemctl stop $t\nsystemctl list-timers --no-pager | grep run-\nwc -l /srv/data/ledger.csv\n\n"
     "# 임시(transient) 유닛은 파일이 /run/systemd/transient 에만 있어 멈추면 사라지고 재부팅해도 남지 않는다. 그래서 '한 번만' 예약에 알맞다. at 명령과 달리 실행 결과가 저널에 남는다",
     RUNS,
     [chk('장부를 비우는 예약이 없다', '[ -z "$(' + BAD + ')" ] && [ "$(wc -l < /srv/data/ledger.csv)" = 50 ]'),
      chk('나머지 두 예약은 그대로다', GOOD)])

b.choice('작업이 간격보다 오래 걸릴 때',
         '10분마다 도는 타이머의 작업(서비스)이 어떤 날은 15분 걸립니다. 다음 예정 시각에 앞 실행이 아직 돌고 있으면 systemd 는 어떻게 할까요?',
         '타이머가 하는 일은 "그 서비스를 시작해 달라" 는 요청 하나입니다. 이미 돌고 있는 서비스에 시작을 요청하면 어떻게 되는지 떠올려 보세요.',
         ['이미 돌고 있으니 새로 띄우지 않는다', '두 번째 작업을 하나 더 띄워 함께 돌린다', '앞 작업을 죽이고 새로 시작한다', '타이머가 실패 상태가 되어 멈춘다'], 0,
         '서비스 유닛은 한 번에 하나만 돌 수 있어, 이미 active(activating) 인 서비스에 시작 요청이 오면 겹쳐 띄우지 않습니다. cron 은 시각이 되면 무조건 새로 띄우므로 겹치지 않게 flock 같은 잠금을 따로 걸어야 합니다. 이 차이가 타이머로 옮기는 흔한 이유입니다.')

b.choice('사용자 타이머가 로그아웃하면 멈춘다',
         '일반 사용자가 `systemctl --user` 로 만든 타이머가, 그 사용자가 SSH 에서 나가면 돌지 않습니다. 알맞은 조치는?',
         '사용자 단위 systemd 는 그 사용자의 로그인 세션과 함께 뜨고 집니다.',
         ['loginctl enable-linger 를 켠다', '타이머에 Persistent=true 를 넣는다', 'AccuracySec 를 1s 로 줄인다', '타이머 이름을 서비스 이름과 맞춘다'], 0,
         '사용자 systemd(user@UID.service)는 마지막 세션이 끝나면 멈춥니다. `loginctl enable-linger 사용자` 를 하면 로그인하지 않아도 부팅 때 떠서 계속 돕니다. Persistent 는 놓친 실행 보정, AccuracySec 는 정확도라 이 문제와 상관없습니다.')

b.fill('달력 표현식 미리 확인하기',
       '타이머에 넣기 전에 달력 표현식이 언제 실행되는지 확인하려고 합니다. 빈칸을 채우세요.',
       '부팅 시간을 분석할 때 쓰던 도구에 시간 표현식을 해석하는 하위 명령도 있습니다.',
       "systemd-analyze {0} 'Mon..Fri 02:30'", ['calendar', 'timestamp', 'verify', 'blame'], [0],
       '`systemd-analyze calendar` 는 정규화된 모양과 다음 실행 시각(`--iterations=N` 이면 N 번)을 보여 줍니다. `timestamp` 는 한 시점, `verify` 는 유닛 파일 문법 점검, `blame` 은 부팅 때 오래 걸린 유닛입니다.')

from plain_sol import plain, EX
plain(b, {
    2: EX + '''cat /srv/ticket.txt

# 요청의 시각으로 표현식을 적어, 다음 실행 시각이 맞는지 먼저 본다
systemd-analyze calendar 'Mon..Fri 02:30'

cat > /etc/systemd/system/rotate.timer <<'EOF'
[Unit]
Description=rotate on weekdays

[Timer]
OnCalendar=Mon..Fri 02:30
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now rotate.timer
systemctl list-timers rotate.timer --no-pager

# Persistent=true 는 마지막 실행 시각을 디스크에 남겨, 꺼져 있던 동안 지나간 실행을 켜진 뒤 한 번 돌린다. Mon..Fri 02:30 은 systemd 가 Mon..Fri *-*-* 02:30:00 으로 정규화한다''',
    4: '''# DESCRIPTION 에 truncate 가 적힌 줄을 찾는다. -l 은 긴 이름을 자르지 않고 보여 준다
systemctl list-units --type=timer --no-pager -l

''' + EX + '''# 맨 앞 칸의 run- 으로 시작하는 이름을 그대로 복사해 멈춘다
systemctl stop run-rf15009de355f4442933bbb534ee5d5c1.timer

# truncate 줄만 없어지고 두 예약은 남아 있다. 장부도 50줄 그대로다
systemctl list-units --type=timer --no-pager -l
wc -l /srv/data/ledger.csv

# 임시(transient) 유닛은 파일이 /run/systemd/transient 에만 있어 멈추면 사라지고 재부팅해도 남지 않는다. 그래서 '한 번만' 예약에 알맞다. at 명령과 달리 실행 결과가 저널에 남는다''',
})

if __name__ == '__main__':
    preview(b)
