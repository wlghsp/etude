import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 782: 리눅스 단원 4(운영과 장애 대응)의 짝 실습. "디스크가 차는" 장애를 df 한 줄이 아니라 실제 상태(하드 링크 공유, 꽉 찬 tmpfs,
#   자라는 파일, 크기 한도, 옛 파일로 도는 프로세스)에서 읽어 낸다.
# 비교한 기존 세트(DB 질의 + 형제 641~781 제목·본문): 리눅스 terminal 전체,
#   516(df -h/df -i 로 찬 곳 찾기, 수십만 파일 폴더 비우기, 쓰는 로그 truncate, 지운 파일을 쥔 프로세스와 공간 되찾기, read-only), 226·27·16(du/df 읽기·큰 파일·큰 폴더),
#   643·650(쓰는 로그 비우기), 708(mv 로 치운 로그 + HUP, 실행 중 파일 Text file busy 교체), 658(구멍 난 이미지 겉보기 크기), 689(파일 많은 폴더·inode 알림),
#   691(cp -al 스냅샷 뜨고 설정 바꾸기), 700(같은 inode 의 이름 모두 찾기), 669·641(하드 링크 수·inode), 681(돌고 있는 프로세스의 nofile 한도 올리기·limits.d),
#   680(CPU 시간 한도), 548(/proc/PID/fd 읽기·ulimit -n 재현), 733(소유자별 용량 합계), 693(du 에서 폴더 빼기), 546·677(logrotate·로그 회전 스크립트), 762(재시작 전에 증거 남기기), 711(/dev/shm noexec).
#  - 1 스냅샷 하나를 지우면 돌려받는 용량: 700(같은 inode 이름 찾기)·691(스냅샷 만들기)·226(du 읽기)와 달리, 하드 링크로 공유된 파일은 du 에서 한 번만 세어져
#       "폴더 크기"가 "지워서 얻는 공간"이 아니라는 점을 네 스냅샷 각각의 실제 확보량으로 계산한다(단순 du·가장 큰 폴더·앞에서 센 것에 몰아 주기에 모두 속는다).
#  - 2 꽉 찬 /dev/shm 에서 쓰는 쪽이 없는 조각만 비우기: 516(지운 파일을 쥔 프로세스 찾기)의 거울상. 여기서는 파일이 멀쩡히 있고, 지워도 되는지는 그 파일을 열고 있는 프로세스가
#       있는지로 가른다(가장 크고 가장 오래된 조각은 쓰는 중). 실제 tmpfs 의 ENOSPC 라 df 가 100% 로 보인다.
#  - 3 가장 빨리 자라는 파일과 그 기록자: 516·226(가장 큰 파일)과 달리 "지금 큰 것"이 아니라 "자라는 것"을 두 번 재서 찾고, 열린 파일(/proc/PID/fd)로 기록자만 멈춘다(큰 파일·최신 수정 시각 디코이).
#  - 4 디스크는 넉넉한데 정확히 일정 크기에서 죽는 작업: 548(nofile)·681(nofile 올리기)·680(CPU 시간)과 달리 파일 크기 한도(SIGXFSZ, 종료 코드 153)를 종료 코드에서 거슬러 올라가 설정 위치를 고친다.
#  - 5 배포 뒤에도 옛 파일로 도는 서비스: 708:5(Text file busy 를 피해 교체)·516·577(지운 파일을 쥔 프로세스)과 달리 교체가 끝난 뒤 /proc/PID/exe 로 옛 파일로 도는 서비스를 가려내
#       (이름이 바꿔치기돼 deleted 로 보이는 것 + 심볼릭 링크만 새 릴리스로 옮겨서 deleted 가 안 보이는 것 + 이미 재시작한 것 + 안 바뀐 것) 필요한 것만 재시작한다.
#  퀴즈: tmpfs 용량은 메모리(DB 에 tmpfs 질의 결과 없음), du -x(du -x·find -xdev 질의 결과 없음), rsync --link-dest 스냅샷 회전 순서(link-dest 질의 결과 없음; 691 의 order 는 cp -al 뒤 설정 변경 순서라 다르다).
# 샌드박스: etude-linux (Ubuntu 22.04, root, dash). 마운트·losetup·mkfs 는 권한이 없어 못 쓴다. 진짜 작은 파일시스템으로는 /dev/shm(tmpfs 64MiB)을 쓴다.
#   lsof·fuser·logrotate 가 없어 /proc/PID/fd 로 읽는다. 컨테이너 메모리 한도 512MiB 라 모든 할당은 작게 둔다.

CLEAN = (r"""for f in /srv/lab/pids/* /srv/lab/run/*.pid; do [ -f "$f" ] && kill -9 $(cat "$f") 2>/dev/null; done; """
         r"""pkill -9 -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -9 -f '^/srv/lab/(bin|releases)/' 2>/dev/null; """
         r"""rm -rf /srv/lab /tmp/*.txt /tmp/.*.out /dev/shm/* /dev/shm/.[!.]*; mkdir -p /srv/lab/pids /srv/lab/run""")

# 1: 하드 링크로 이어 붙은 일일 스냅샷 4개.
#   base.img 8 (4개 모두), media.pack 14 (20·21·22), data-1 5 (20 만), data-2 4 (21 만), data-3 6 (22 만), data-4 10 (23 만, 같은 스냅샷 안의 다른 이름 하나 더)
#   지우면 돌려받는 용량: 20=5, 21=4, 22=6, 23=10.  폴더 크기만 보면 20=27 21=26 22=28 23=18.
SNAP = CLEAN + r"""; mkdir -p /srv/lab/snaps && cd /srv/lab/snaps
mk() { head -c $(( $2 * 1048576 )) /dev/urandom > "$1"; }
mkdir 2026-11-20 2026-11-21 2026-11-22 2026-11-23
mk 2026-11-20/base.img 8; mk 2026-11-20/media.pack 14; mk 2026-11-20/data-1.db 5
ln 2026-11-20/base.img 2026-11-21/base.img; ln 2026-11-20/media.pack 2026-11-21/media.pack; mk 2026-11-21/data-2.db 4
ln 2026-11-20/base.img 2026-11-22/base.img; ln 2026-11-20/media.pack 2026-11-22/media.pack; mk 2026-11-22/data-3.db 6
ln 2026-11-20/base.img 2026-11-23/base.img; mk 2026-11-23/data-4.db 10; ln 2026-11-23/data-4.db 2026-11-23/data-4.db.keep"""

# 2: 꽉 찬 /dev/shm. 쓰는 중: seg-0b(18, 가장 크고 가장 오래됨, 읽기·쓰기로 열림), seg-0d(9, 읽기·쓰기), seg-0f(3, 읽기만).
#   버려진 것: seg-0a(14) seg-0c(11) seg-0e(7) .seg-tmp(나머지 2)
SHM = CLEAN + r"""; cd /dev/shm
mk() { head -c $(( $2 * 1048576 )) /dev/zero > "$1"; }
mk seg-0a 14; mk seg-0b 18; mk seg-0c 11; mk seg-0d 9; mk seg-0e 7; mk seg-0f 3
head -c 100M /dev/zero > .seg-tmp 2>/dev/null
touch -d '40 days ago' seg-0b; touch -d '12 days ago' seg-0d
setsid perl -e '$0="svc-worker"; open(F,"+<",$ARGV[0]) or die; sleep 7200' /dev/shm/seg-0b </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/pids/w1
setsid perl -e '$0="svc-worker"; open(F,"+<",$ARGV[0]) or die; sleep 7200' /dev/shm/seg-0d </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/pids/w2
setsid perl -e '$0="svc-worker"; open(F,"<",$ARGV[0]) or die; sleep 7200' /dev/shm/seg-0f </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/pids/w3
sleep 0.5"""

# 3: 세 서비스가 서로 다른 속도로 파일에 덧붙인다. 지금 가장 큰 파일은 정지 상태의 백업, 가장 빨리 자라는 것은 작은 임시 파일.
GROW = CLEAN + r"""; mkdir -p /srv/lab/var/db /srv/lab/var/ingest/spool /srv/lab/var/app/events /srv/lab/var/audit /srv/lab/svc
head -c 25M /dev/zero > /srv/lab/var/db/backup-full.bak
head -c 7M /dev/zero > /srv/lab/var/ingest/spool/compact.tmp
head -c 1024 /dev/zero > /srv/lab/var/ingest/spool/part-0007.tmp
head -c 12M /dev/zero > /srv/lab/var/app/events/events.log
head -c 3M /dev/zero > /srv/lab/var/audit/audit.log
cat > /srv/lab/svc/feeds.conf <<'EOF'
indexer /srv/lab/var/ingest/spool/part-0007.tmp 6000
shipper /srv/lab/var/app/events/events.log 400
auditor /srv/lab/var/audit/audit.log 40
EOF
cat > /srv/lab/svc/feed.sh <<'EOF'
#!/bin/bash
read -r name path n < <(grep "^$1 " /srv/lab/svc/feeds.conf)
exec 3>>"$path"
while true; do head -c "$n" /dev/zero >&3; sleep 1; done
EOF
for n in indexer shipper auditor; do setsid bash /srv/lab/svc/feed.sh $n </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/pids/$n; done
sleep 1.5"""

# 4: 파일 크기 한도(ulimit -f 4096 = 4MiB)에 걸려 항상 4MiB 에서 죽는 내보내기 작업.
LIMITS_ENV = "# 내보내기 작업의 자원 한도 (run-export.sh 가 불러온다)\nulimit -c 0\nulimit -n 1024\nulimit -f 4096\n"
EXPORT_CORE = "#!/bin/bash\n# 20MiB 짜리 내보내기 파일을 만든다\nhead -c 20971520 /dev/zero | tr '\\0' 'x' > /srv/lab/out/export.dat\n"
RUN_EXPORT = "#!/bin/bash\n. /srv/lab/svc/limits.env\nbash /srv/lab/svc/export-core.sh\nrc=$?\necho \"export rc=$rc\" >> /srv/lab/out/run.log\nexit $rc\n"
md5 = lambda s: hashlib.md5(s.encode()).hexdigest()
EXPORT = (CLEAN + "; mkdir -p /srv/lab/svc /srv/lab/out\n"
          "cat > /srv/lab/svc/limits.env <<'EOF'\n" + LIMITS_ENV + "EOF\n"
          "cat > /srv/lab/svc/export-core.sh <<'EOF'\n" + EXPORT_CORE + "EOF\n"
          "cat > /srv/lab/svc/run-export.sh <<'EOF'\n" + RUN_EXPORT + "EOF\n"
          "bash /srv/lab/svc/run-export.sh >/dev/null 2>&1; true")
RUN_EXP = ("rm -f /srv/lab/out/export.dat; timeout 10 bash /srv/lab/svc/run-export.sh >/dev/null 2>&1 </dev/null; echo $? > /tmp/.rc.out; ")

# 5: 서비스 넷. billing: 같은 이름으로 바꿔치기돼 옛 파일이 deleted. search: 심볼릭 링크만 새 릴리스로 옮김(옛 릴리스 파일은 남아 있음).
#    mailer: 배포 뒤 이미 재시작함. ledger: 배포 대상 아님.
SVCS = CLEAN + r"""; mkdir -p /srv/lab/bin /srv/lab/releases
cat > /srv/lab/ctl.sh <<'EOF'
#!/bin/bash
# 사용: bash /srv/lab/ctl.sh start|stop|restart 서비스이름
cmd=$1; n=$2; pf=/srv/lab/run/$n.pid
stop() { [ -f $pf ] && kill $(cat $pf) 2>/dev/null; rm -f $pf; sleep 0.3; }
start() { setsid /srv/lab/bin/$n 7200 </dev/null >/dev/null 2>&1 & echo $! > $pf; }
case $cmd in stop) stop;; start) start;; restart) stop; start;; esac
EOF
newbin() { cp /bin/sleep "$1"; printf "$2" >> "$1"; chmod 755 "$1"; }
newbin /srv/lab/bin/billing v1; newbin /srv/lab/releases/search-1 v1; ln -s ../releases/search-1 /srv/lab/bin/search
newbin /srv/lab/bin/mailer v1; newbin /srv/lab/bin/ledger v1
for n in billing search mailer ledger; do bash /srv/lab/ctl.sh start $n; done
sleep 0.5
newbin /srv/lab/bin/billing.new v2; mv /srv/lab/bin/billing.new /srv/lab/bin/billing
newbin /srv/lab/releases/search-2 v2; ln -sfn ../releases/search-2 /srv/lab/bin/search
newbin /srv/lab/bin/mailer.new v2; mv /srv/lab/bin/mailer.new /srv/lab/bin/mailer; bash /srv/lab/ctl.sh restart mailer
sleep 0.5
sleep 0.5; setsid sleep 7203 </dev/null >/dev/null 2>&1 &
sleep 0.5"""
SVC_PIDS = r'''st() { awk '{print $22}' /proc/$1/stat; }; sent=$(for p in /proc/[0-9]*; do [ "$(tr '\0' ' ' < $p/cmdline 2>/dev/null)" = 'sleep 7203 ' ] && echo ${p#/proc/}; done | head -n 1); [ -n "$sent" ] || exit 1; ss=$(st $sent); svc_pids() { for p in /proc/[0-9]*; do c=$(tr '\0' ' ' < $p/cmdline 2>/dev/null | cut -d' ' -f1); [ "$c" = "/srv/lab/bin/$1" ] && echo ${p#/proc/}; done; }; '''

b = SetBuilder(782, '디스크가 차는 다섯 가지 모습: 공유된 스냅샷, 꽉 찬 tmpfs, 자라는 파일, 크기 한도, 옛 파일로 도는 서비스',
               'df 한 줄로는 안 보이는 디스크 장애를 실제 상태에서 읽어 냅니다. 하드 링크로 이어 붙은 스냅샷 중 지워서 가장 많이 돌려받는 것을 계산하고, 꽉 찬 /dev/shm 에서 쓰는 프로세스가 없는 조각만 비우고, 큰 파일이 아니라 지금 자라는 파일과 그 기록자를 찾아 멈추고, 디스크는 넉넉한데 일정 크기에서 죽는 작업의 한도를 찾아 고치고, 배포 뒤에도 옛 파일로 도는 서비스만 골라 재시작합니다.',
               'linux', '리눅스', 4, 90, '💽',
               [{"title": "du(1)", "url": "https://man7.org/linux/man-pages/man1/du.1.html"},
                {"title": "proc(5) — /proc/PID/fd, /proc/PID/exe", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "setrlimit(2) — RLIMIT_FSIZE", "url": "https://man7.org/linux/man-pages/man2/setrlimit.2.html"},
                {"title": "tmpfs (kernel docs)", "url": "https://docs.kernel.org/filesystems/tmpfs.html"}], 782)

# 1
b.nt('스냅샷 폴더 크기는 컸는데 지워 보니 공간이 안 돌아온다',
     '`/srv/lab/snaps` 에는 매일 찍은 스냅샷 네 개(`2026-11-20` ~ `2026-11-23`)가 있습니다. 바뀌지 않은 파일은 앞 날짜의 파일에 **하드 링크**로 걸어 공간을 아꼈습니다. 디스크가 부족해 스냅샷 하나를 지우려는데, 어느 것을 지워야 가장 많이 돌려받는지 알아야 합니다.\n\n'
     '**스냅샷 하나만 지웠을 때 실제로 돌려받는 용량**을 MiB 단위 정수로(반올림해도 됩니다, 한 칸 오차는 허용) `/tmp/freed.txt` 에 네 줄로 적으세요. 한 줄에 `스냅샷이름 MiB` 모양입니다 (예: `2026-11-20 7`). 이 문제에서는 **아무것도 지우지 마세요.**',
     '폴더 하나의 크기와, 그 폴더를 지웠을 때 사라지는 파일의 크기는 다릅니다. du 가 같은 파일을 여러 번 세는지, 그리고 여러 폴더를 한꺼번에 줄 때 어느 쪽에 몰아 세는지 확인해 보세요.',
     "cd /srv/lab/snaps\nall=$(du -smc * | tail -n 1 | cut -f1)\nfor n in *; do rest=$(du -smc $(ls | grep -v \"^$n$\") | tail -n 1 | cut -f1); echo \"$n $((all - rest))\"; done > /tmp/freed.txt\ncat /tmp/freed.txt\n\n"
     "# du 는 같은 파일(inode)을 한 번만 센다. 네 폴더를 한꺼번에 센 합계에서, 해당 폴더를 뺀 나머지의 합계를 빼면 그 폴더에만 있던 파일 크기, 즉 지워서 돌려받는 용량이 나온다. "
     "여러 폴더를 한 번에 주면 먼저 나온 폴더가 공유 파일을 가져가 뒤 폴더는 작게 보이므로 du 한 번의 출력만으로는 틀린다",
     SNAP, [chk('네 스냅샷 각각의 확보 용량이 맞다',
                'f=/tmp/freed.txt; ok=1; for p in "2026-11-20 5" "2026-11-21 4" "2026-11-22 6" "2026-11-23 10"; do set -- $p; '
                'v=$(awk -v n="$1" \'{k=$1; sub(/.*\\//,"",k); sub(/[:,]$/,"",k); if (k==n) print $NF}\' $f 2>/dev/null | head -n 1 | sed "s/[^0-9.].*//"); '
                '[ -n "$v" ] && awk -v v="$v" -v e="$2" \'BEGIN{d=v-e; if (d<0) d=-d; exit !(d<=1)}\' || ok=0; done; [ $ok = 1 ] && [ "$(grep -c "2026-11-2" $f)" = 4 ]'),
            chk('스냅샷을 하나도 지우거나 고치지 않았다',
                'cd /srv/lab/snaps 2>/dev/null || exit 1; [ "$(ls | wc -l)" = 4 ] && [ "$(stat -c %h 2026-11-20/base.img)" = 4 ] && '
                'for p in "2026-11-20 28311552" "2026-11-21 27262976" "2026-11-22 29360128" "2026-11-23 18874368"; do set -- $p; '
                '[ "$(find $1 -type f -printf "%i %s\\n" | sort -u | awk "{s+=\\$2} END{print s}")" = "$2" ] || exit 1; done')])
# 2
b.nt('/dev/shm 이 꽉 차서 새 조각을 못 쓴다: 쓰는 쪽이 없는 것만 비우기',
     '`/dev/shm`(메모리에 만드는 작은 파일시스템, 64MiB)이 꽉 차서 새 공유 메모리 조각을 만들지 못한다는 알림이 왔습니다. 안에는 `seg-0a` ~ `seg-0f` 와 숨김 파일이 있고, 일부는 지금 돌고 있는 `svc-worker` 프로세스들이 쓰고 있습니다. '
     '새 조각 20MiB 를 쓸 수 있도록 **버려진 조각을 모두 정리**하세요(숨김 파일 포함).\n\n'
     '**프로세스가 열고 있는 조각은 이름도 내용도 크기도 그대로** 두어야 하고, 프로세스도 그대로 살아 있어야 합니다.',
     '파일 이름만 봐서는 쓰는 중인지 알 수 없습니다. 어떤 프로세스가 어떤 파일을 열고 있는지는 /proc 아래에서 읽을 수 있습니다. 크기나 날짜가 기준이 아닙니다.',
     "for f in /dev/shm/* /dev/shm/.[!.]*; do [ -e \"$f\" ] || continue; used=0\n  for fd in /proc/[0-9]*/fd/*; do if [ \"$fd\" -ef \"$f\" ]; then used=1; break; fi; done\n  if [ $used = 0 ]; then echo \"버려진 조각: $f\"; rm -f \"$f\"; fi\ndone\ndf -h /dev/shm\n\n"
     "# 열린 파일은 /proc/PID/fd 의 링크로 보인다. 같은 파일(-ef)을 가리키는 링크가 하나도 없는 조각만 지운다. 가장 크고 오래된 seg-0b 와 읽기만 하는 seg-0f 는 열려 있어 남는다. 열려 있는 파일을 rm 하면 이름만 사라지고 공간은 돌아오지 않는다",
     SHM, [chk('새 조각 20MiB 를 쓸 공간이 생겼고 버려진 조각이 남아 있지 않다', '[ "$(df -B1 --output=avail /dev/shm | tail -n 1 | tr -d " ")" -ge 20971520 ] && for f in seg-0a seg-0c seg-0e .seg-tmp; do [ ! -e /dev/shm/$f ] || exit 1; done'),
           chk('열려 있던 조각 셋은 이름·크기·파일 그대로다',
               'for p in "seg-0b 18874368 w1" "seg-0d 9437184 w2" "seg-0f 3145728 w3"; do set -- $p; pid=$(cat /srv/lab/pids/$3 2>/dev/null); [ -n "$pid" ] || exit 1; [ "$(stat -c %s /dev/shm/$1 2>/dev/null)" = "$2" ] || exit 1; '
               'ok=0; for fd in /proc/$pid/fd/*; do [ "$fd" -ef /dev/shm/$1 ] && ok=1; done; [ $ok = 1 ] || exit 1; done'),
           chk('프로세스 셋이 그대로 살아 있다', 'for w in w1 w2 w3; do pid=$(cat /srv/lab/pids/$w 2>/dev/null); [ -n "$pid" ] && [ "$(tr "\\0" " " < /proc/$pid/cmdline 2>/dev/null | cut -d" " -f1)" = svc-worker ] || exit 1; done')])
# 3
b.nt('디스크가 계속 차는데 가장 큰 파일은 줄지도 늘지도 않는다',
     '`/srv/lab/var` 아래에서 디스크 사용량이 계속 늘어납니다. 가장 큰 파일을 찾아 봐도 몇 분째 크기가 그대로입니다. 지금 파일에 **덧붙이고 있는 서비스는 셋**이고, 그중 하나가 훨씬 빠르게 자라고 있습니다.\n\n'
     '1. **가장 빠르게 자라고 있는 파일**의 전체 경로를 `/tmp/grow.txt` 에 한 줄로 적으세요.\n2. 그 파일에 쓰는 서비스만 멈추세요. 파일은 증거로 **지우지 말고** 남기고, 나머지 두 서비스는 계속 돌며 기록해야 합니다.',
     '지금의 크기가 아니라 시간에 따른 변화를 보세요. 같은 목록을 시간을 두고 두 번 만들어 비교할 수 있습니다. 어느 프로세스가 그 파일을 열고 있는지는 /proc 아래에서 찾습니다.',
     "find /srv/lab/var -type f -exec stat -c '%s %n' {} + | sort -k2 > /tmp/s1.out\nsleep 3\nfind /srv/lab/var -type f -exec stat -c '%s %n' {} + | sort -k2 > /tmp/s2.out\njoin -j 2 /tmp/s1.out /tmp/s2.out | awk '{print $3-$2, $1}' | sort -rn | head -n 3\n"
     "f=$(join -j 2 /tmp/s1.out /tmp/s2.out | awk '{print $3-$2, $1}' | sort -rn | head -n 1 | cut -d' ' -f2); echo \"$f\" > /tmp/grow.txt\n"
     "for fd in /proc/[0-9]*/fd/*; do [ \"$fd\" -ef \"$f\" ] && echo $fd; done | cut -d/ -f3 | sort -u > /tmp/holders.out\nkill $(cat /tmp/holders.out)\nsleep 2; ls -l $f\n\n"
     "# 두 번 잰 크기의 차이가 가장 큰 것이 가장 빨리 자라는 파일이다(25MiB 짜리 백업은 변하지 않는다). /proc/PID/fd 에서 그 파일을 가리키는 프로세스가 기록자다. 그 프로세스만 종료한다",
     GROW, [chk('가장 빨리 자라는 파일의 경로를 적었다', 'l=$(sed -n 1p /tmp/grow.txt 2>/dev/null | tr -d " \\r"); [ -n "$l" ] && [ "$(readlink -f "$l")" = /srv/lab/var/ingest/spool/part-0007.tmp ]'),
            chk('그 파일은 남아 있고 더는 자라지 않는다',
                'F1=/srv/lab/var/ingest/spool/part-0007.tmp; [ -f $F1 ] && a=$(stat -c %s $F1) && sleep 1.7 && [ "$(stat -c %s $F1)" = "$a" ]'),
            chk('나머지 두 서비스는 그대로 돌며 계속 기록한다',
                'F2=/srv/lab/var/app/events/events.log; F3=/srv/lab/var/audit/audit.log; for n in shipper auditor; do pid=$(cat /srv/lab/pids/$n 2>/dev/null); [ -n "$pid" ] && tr "\\0" " " < /proc/$pid/cmdline 2>/dev/null | grep -q "feed.sh $n" || exit 1; done; '
                'b=$(stat -c %s $F2); c=$(stat -c %s $F3); sleep 1.7; [ "$(stat -c %s $F2)" -gt "$b" ] && [ "$(stat -c %s $F3)" -gt "$c" ]')])
# 4
b.nt('디스크는 넉넉한데 내보내기 작업이 항상 같은 크기에서 죽는다',
     '`bash /srv/lab/svc/run-export.sh` 는 20MiB 짜리 내보내기 파일 `/srv/lab/out/export.dat` 를 만들어야 하는데, 몇 주째 중간에 죽습니다(`/srv/lab/out/run.log` 에 기록이 남습니다). 디스크 공간도, inode 도 넉넉합니다.\n\n'
     '작업이 끝까지 성공해 `export.dat` 가 20MiB 전체가 되도록 고치세요. **`run-export.sh` 와 `export-core.sh` 의 코드는 그대로 두세요.**',
     '로그에 남은 종료 코드를 신호 번호로 바꿔 읽어 보세요(128 을 빼면 됩니다). 그 신호가 어떤 한도 때문에 오는지 알면, 그 한도를 정하는 곳을 찾아 갈 수 있습니다.',
     "cat /srv/lab/out/run.log\nkill -l 25          # 153 - 128 = 25 → XFSZ (파일 크기 한도 초과)\ngrep -n ulimit /srv/lab/svc/limits.env\nsed -i 's/^ulimit -f .*/ulimit -f unlimited/' /srv/lab/svc/limits.env\nbash /srv/lab/svc/run-export.sh; echo rc=$?\nls -l /srv/lab/out/export.dat\n\n"
     "# 종료 코드 153 = 128 + 25(SIGXFSZ). 쓰는 파일이 한도(ulimit -f)보다 커지려 하면 커널이 이 신호로 프로세스를 죽인다. 한도는 run-export.sh 가 불러오는 limits.env 의 ulimit -f 4096(1024바이트 단위, 4MiB)이었다. "
     "한 번 낮춘 한도는 일반 프로세스가 스스로 올릴 수 없으므로 한도를 거는 줄 자체를 고쳐야 한다",
     EXPORT, [chk('작업이 끝까지 성공한다', RUN_EXP + '[ "$(cat /tmp/.rc.out)" = 0 ]; r=$?; rm -f /tmp/.rc.out; [ $r -eq 0 ]'),
              chk('내보내기 파일이 20MiB 전체로 온전하다', RUN_EXP + 'head -c 20971520 /dev/zero | tr "\\0" "x" | cmp -s - /srv/lab/out/export.dat; r=$?; rm -f /tmp/.rc.out; [ $r -eq 0 ]'),
              chk('작업 스크립트 본체 두 개는 그대로다', '[ "$(md5sum < /srv/lab/svc/run-export.sh | cut -d" " -f1)" = ' + md5(RUN_EXPORT) + ' ] && [ "$(md5sum < /srv/lab/svc/export-core.sh | cut -d" " -f1)" = ' + md5(EXPORT_CORE) + ' ]')])
# 5
b.nt('배포를 마쳤는데 일부 서비스는 아직 옛 파일로 돈다',
     '`/srv/lab/bin` 의 서비스 넷(`billing`, `search`, `mailer`, `ledger`)에 어제 새 버전이 배포되었습니다. 배포는 파일만 바꿨고, 서비스를 재시작했는지는 서비스마다 다릅니다. 지금 **옛 실행 파일로 돌고 있는 서비스만** 재시작하세요(재시작은 `bash /srv/lab/ctl.sh restart 이름` 으로 할 수 있습니다).\n\n'
     '이미 새 파일로 돌고 있거나 배포 대상이 아니었던 서비스는 **재시작하지 마세요**(PID 가 그대로여야 합니다). 서비스마다 프로세스는 하나만 남아야 합니다.',
     '프로세스가 실제로 실행 중인 파일은 /proc/PID/exe 로 알 수 있습니다. 지금 그 이름이 가리키는 파일과 같은지 비교해 보세요. 이름이 바꿔치기된 경우와 이름이 다른 파일로 옮겨 가리켜진 경우 보이는 모양이 다릅니다.',
     "for p in /proc/[0-9]*; do c=$(tr '\\0' ' ' < $p/cmdline 2>/dev/null | cut -d' ' -f1)\n  case \"$c\" in /srv/lab/bin/*) ;; *) continue;; esac\n  e=$(readlink $p/exe); n=$(readlink -f \"$c\")\n  if [ \"$e\" != \"$n\" ]; then echo \"옛 파일로 도는 중: ${c##*/} ($e)\"; bash /srv/lab/ctl.sh restart ${c##*/}; fi\ndone\n\n"
     "# readlink /proc/PID/exe 는 프로세스가 시작될 때 열린 파일을 가리킨다. 같은 이름으로 바꿔치기된 billing 은 '(deleted)' 가 붙고, 심볼릭 링크만 새 릴리스로 옮긴 search 는 옛 릴리스 파일(search-1)을 가리켜 deleted 로 보이지 않는다. "
     "readlink -f 로 지금 이름이 가리키는 실제 파일과 비교하면 둘 다 잡힌다. mailer 는 이미 재시작했고 ledger 는 바뀌지 않아 그대로 둔다",
     SVCS, [chk('옛 파일로 도는 서비스가 하나도 없고 서비스마다 프로세스가 하나다',
               SVC_PIDS + 'for n in billing search mailer ledger; do set -- $(svc_pids $n); [ $# = 1 ] || exit 1; [ "$(readlink /proc/$1/exe)" = "$(readlink -f /srv/lab/bin/$n)" ] || exit 1; done'),
            chk('옛 파일로 돌던 서비스는 새 프로세스로 바뀌었다',
                SVC_PIDS + 'for n in billing search; do set -- $(svc_pids $n); [ $# = 1 ] && [ "$(st $1)" -gt "$ss" ] || exit 1; done'),
            chk('손댈 필요가 없던 서비스는 재시작하지 않았다',
                SVC_PIDS + 'for n in mailer ledger; do set -- $(svc_pids $n); [ $# = 1 ] && [ "$(st $1)" -lt "$ss" ] || exit 1; done')])
# 6
b.choice('/dev/shm 에 쓴 파일은 디스크를 쓸까',
         '메모리 한도가 512MiB 인 컨테이너에서 `/dev/shm`(tmpfs)에 40MiB 파일을 썼습니다. `df -h /dev/shm` 의 사용량이 40MiB 만큼 늘었고, 같은 순간 컨테이너의 `memory.current` 도 대략 40MiB 늘었습니다. 이 현상을 가장 알맞게 설명한 것은 무엇일까요?',
         '2번 실습에서 꽉 찬 곳이 디스크였는지 생각해 보세요.',
         ['tmpfs 파일은 메모리에 있어서 컨테이너 한도를 나눠 쓴다', '디스크에 쓴 파일의 캐시가 잠시 메모리에 있다가 곧 내려간다', '메모리 증가는 파일과 무관한 우연이라 서로 상관이 없다', '컨테이너 한도와는 별개의 공간이라 메모리가 모자랄 일이 없다'], 0,
         'tmpfs 는 디스크가 아니라 메모리(페이지 캐시의 shmem)에 파일을 두는 파일시스템입니다. 그래서 쓴 만큼 cgroup 의 메모리 사용량이 늘고, 컨테이너 메모리 한도 안에서 다른 프로세스와 나눠 씁니다. 꽉 차도 디스크는 멀쩡하며, 디스크로 내려가는 캐시가 아니므로 파일을 지워야만 돌려받습니다. df 의 크기(여기서는 64MiB)는 tmpfs 자체의 상한이고, 메모리 한도와는 별도로 걸립니다.')
# 7
b.fill('du 가 다른 파일시스템으로 들어가지 않게', '루트(`/`) 파일시스템이 가득 찼다는 알림이 왔습니다. `du` 로 최상위 폴더별 용량을 보려는데, `/dev/shm` 같은 **별도 마운트**(tmpfs)의 용량이 섞여 들어옵니다. 시작한 곳과 같은 파일시스템 안만 세도록 옵션을 채우세요.',
       '1번 실습에서 du 가 무엇을 세고 무엇을 세지 않는지 생각했던 것처럼, 이번에는 세는 범위를 제한합니다. --help 에서 파일시스템과 관련된 옵션을 찾아 보세요.',
       'du -h --max-depth=1 -{0} /', ['x', 'a', 'L', 'c', 'l'], [0],
       'du -x(--one-file-system)는 시작한 곳과 다른 파일시스템에 있는 디렉터리를 건너뜁니다. 이 샌드박스에서 du -x --max-depth=1 / 를 돌리면 별도 마운트인 /dev 와 /proc 줄이 나오지 않았고, 옵션 없이 du -s /dev 를 돌리면 /dev/shm 에 쓴 파일이 모두 합쳐졌습니다. 나머지는 파일까지 모두 보이기(-a), 심볼릭 링크 따라가기(-L), 총합 한 줄 더하기(-c), 하드 링크를 중복해서 세기(-l)입니다.')
# 8
b.order('하드 링크 스냅샷을 3개만 남기며 새로 찍는 순서',
        '`snap.0` 이 가장 새 것, `snap.2` 가 가장 오래된 것인 스냅샷 3개를 돌려 가며 보관합니다. 새 스냅샷을 찍는 순서로 놓으세요. 이름을 바꿀 때 목적지 이름에 이미 폴더가 있으면 그 안으로 들어가 버리고, 새 스냅샷은 직전 스냅샷(`snap.1`)과 같은 파일을 하드 링크로 걸어 공간을 아낍니다. 완료 표시는 모든 복사가 끝난 뒤에 합니다.',
        '자리가 비어야 이름을 바꿀 수 있다는 점과, 하드 링크의 기준이 되는 폴더가 언제 있어야 하는지를 생각해 보세요.',
        ['snap.0 을 snap.1 로 이름을 바꾼다', '원본을 snap.0 에 동기화하되 안 바뀐 파일은 snap.1 과 하드 링크로 건다', 'snap.1 을 snap.2 로 이름을 바꾼다', 'snap.0 의 수정 시각을 지금으로 갱신해 완료를 표시한다', '가장 오래된 snap.2 를 지운다'], [4, 2, 0, 1, 3],
        '먼저 snap.2 를 지워 자리를 비우고, snap.1 을 snap.2 로, snap.0 을 snap.1 로 차례로 한 칸씩 밉니다(순서를 거꾸로 하면 이름을 바꿀 자리가 차 있어 폴더 안으로 들어갑니다). 그다음 snap.0 이 비었으니 새로 만들면서 안 바뀐 파일을 snap.1 과 하드 링크(rsync 의 --link-dest 가 그 일을 합니다)로 걸어 공간을 거의 쓰지 않습니다. 마지막에 완료 표시를 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 3초 간격으로 크기를 두 번 보고, 가장 많이 늘어난 파일을 찾는다
find /srv/lab/var -type f -size +0 -printf '%s %p\\n' | sort -k2
sleep 3
find /srv/lab/var -type f -size +0 -printf '%s %p\\n' | sort -k2

''' + EX + '''# 그 경로를 적고, 그 파일을 열어 둔 프로세스를 찾는다. /proc/ 바로 뒤의 숫자가 PID 다
echo /srv/lab/var/ingest/spool/part-0007.tmp > /tmp/grow.txt
ls -l /proc/[0-9]*/fd 2>/dev/null | grep -E '^/proc|part-0007.tmp' | grep -B1 part-0007.tmp

# PID 가 둘 나올 수 있다. 하나는 그 스크립트가 띄운 sleep 이다. 이름을 보고 feed.sh 쪽을 고른다
ps -ef | grep '[f]eed.sh'

# 그 서비스만 끄고, 크기를 두 번 재어 더 늘지 않는지 본다
kill 57
ls -l /srv/lab/var/ingest/spool/part-0007.tmp
sleep 2
ls -l /srv/lab/var/ingest/spool/part-0007.tmp

# 가장 큰 파일이 범인이라는 법은 없다. 디스크를 채우는 것은 지금 자라는 파일이다. lsof 가 있으면 lsof 파일 로 바로 찾는다''',
})

if __name__ == '__main__':
    preview(b)
