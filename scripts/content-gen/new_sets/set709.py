import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 709: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 6. 앞의 642·652·668·680·690 과 겹치지 않는 각도로 압박 지표(PSI)·fd 누수·월말 판정·빠진 실행 찾기·sed 첫 한 곳·설정 청소·awk 교차표·연속 실패를 손으로 해 본다.
# 비교한 기존 세트(리눅스 터미널 전체 + 같은 단원 퀴즈 + 형제 파일 641~707):
#  642(좀비·renice·ulimit -n·setgid/sticky·cron.d 줄·xargs -0·sed ini 구간·awk IP 합계), 652(ps --sort·/proc environ·vmstat·awk 평균·sed 여러 곳·setuid·umask·tee),
#  668(awk 조인·보고서·sed 블록·tac 대신 sed·날짜 모양·cron 다음 실행·nice), 680(diskstats·loadavg·MemAvailable·/proc stat·ulimit -t·nohup·sed -i.bak·awk 비율),
#  690(oom_score_adj·taskset·ionice·cron.daily 이름·sed 멱등·줄 잇기·awk 백분위·문단 모드·칸 가리기·키별 파일), 681(limits.d·prlimit·capability), 688(이름 같은 프로세스·메모리 합),
#  516/577(삭제됐는데 열려 있는 파일), 548/272(/proc/PID/fd 보기·열린 fd 목록), 698(서버별 최근 상태·옵션·시작/종료 짝짓기·ssh 실패 순위), 700(여러 로그 마지막 줄·sed 번호·tail -F), 275/549(주석·빈 줄 빼고 보기).
#  형제 711:4(wchar 가 가장 큰 작업자 끄기)는 쓰기 바이트 기준이라 이 세트의 fd 개수 기준과 다르다.
# 새로운 점:
#  1 압박 지표(/proc/pressure/*, PSI) 읽어 판정하는 스크립트 — loadavg·vmstat·MemAvailable 은 다뤘지만 PSI 는 어디에도 없다. avg10 문자열을 숫자로 비교하는 함정, some/full 줄의 의미
#  2 같은 이름의 작업자 여섯 중 fd 를 가장 많이 연 하나만 끄기 — 548 은 한 프로세스의 fd 보기, 681 은 한도 올리기, 688 은 메모리 합. 여러 프로세스의 fd 를 비교해 새는 놈을 고르는 일은 처음이고 메모리 큰 놈이 미끼
#  3 cron 에 없는 "매월 말일"을 날짜 계산으로 판정하는 가드(윤년 포함) — 270 은 일 두 개 고르기 퀴즈, 668 은 다음 토요일 계산
#  4 cron 실행 기록에서 빠진 시각 찾기(작업 이름·실패 줄·중복 줄이 섞인 로그) — 기록 만들기·읽기는 있어도 "안 돈 시각" 탐지는 없다
#  5 sed 로 파일마다 "처음 나온 한 곳"만 바꾸기(0,/re/, -i 의 파일별 분리, weight=10 미끼) — 652 는 세 군데를 모두, 690 은 멱등 보장
#  6 줄 끝 주석·앞뒤 공백까지 걷어낸 유효 설정 출력 — 275/549 는 grep -v 로 전체 줄 주석만 뺐고, #·; 가 값 안에 든 경우를 지키는 일은 새롭다
#  7 awk 두 칸 교차표(호스트×상태 코드, 없는 조합 0, 열 머리글을 데이터에서 만들기) — 키별 개수(273)·비율(680)은 한 방향이었다
#  8 awk 호스트별 연속 FAIL 횟수(인자로 받은 N 이상) — 698 의 마지막 상태·짝짓기와 달리 이웃한 줄의 상태를 키별로 이어 세는 것
# 학습자는 root (etude-linux, Ubuntu 22.04, awk=mawk, sed=GNU 4.8). 체크의 프로세스 확인은 PID 파일과 /proc/PID/cmdline 로 한다. LANG 에 의존하지 않는다.
# 한계: PSI 파일 모양은 커널(5.13+ 의 cpu 'full' 줄 포함)에 따라 다를 수 있어 full 줄이 없는 입력도 다루게 했다.

CLEAN = ("for f in /srv/lab/*.pid; do kill $(cat $f) 2>/dev/null; done; pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -x perl 2>/dev/null; "
         "rm -rf /srv/lab /var/tmp/.lab709 /tmp/*.txt /tmp/*.sh /tmp/.p* /tmp/.o* /tmp/.g* /tmp/.e* /tmp/.c* /tmp/.l* /tmp/.s* /tmp/.t* /tmp/.i*; mkdir -p /srv/lab")

PSI = CLEAN + r"""
printf 'some avg10=12.30 avg60=8.10 avg300=3.00 total=900000\nfull avg10=6.20 avg60=4.00 avg300=1.50 total=500000\n' > /srv/lab/sample_a.txt
printf 'some avg10=0.40 avg60=21.00 avg300=30.00 total=900000\nfull avg10=0.00 avg60=9.00 avg300=12.00 total=500000\n' > /srv/lab/sample_b.txt"""

LEAK = CLEAN + r"""
cat > /srv/lab/w.pl <<'EOF'
open(my $c, '<', $ARGV[0]) or die; my ($n, $m) = split ' ', <$c>; close $c; unlink $ARGV[0]; my @h;
for my $i (1 .. $n) { open(my $f, '<', '/etc/hostname') or last; push @h, $f }
my $x = 'x' x ($m * 1000000);
sleep 900;
EOF
mk() { echo "$1 $2" > /srv/lab/.c$3; nohup perl /srv/lab/w.pl /srv/lab/.c$3 </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/$3.pid; }
mk 18 0 w1; mk 25 40 w2; mk 61 0 w3; mk 240 0 w4; mk 130 0 w5; mk 9 0 w6
i=0
while [ $i -lt 50 ]; do
  ok=1
  for p in w1:18 w2:25 w3:61 w4:240 w5:130 w6:9; do
    f=${p%%:*}; n=${p##*:}
    [ "$(ls /proc/$(cat /srv/lab/$f.pid)/fd 2>/dev/null | wc -l)" -ge "$n" ] || ok=0
  done
  [ $ok = 1 ] && break
  i=$((i+1)); sleep 0.2
done"""

NOOP = CLEAN

HOURLY = CLEAN + r"""
h=0
while [ $h -lt 24 ]; do
  H=$(printf %02d $h)
  case $h in 4|5|13|14|20) echo "2026-11-19 $H:00:01 cleanup ok" >> /srv/lab/run.log ;;
    9) echo "2026-11-19 $H:01:12 backup ok" >> /srv/lab/run.log; echo "2026-11-19 $H:30:00 backup ok" >> /srv/lab/run.log ;;
    *) if [ $((h % 6)) = 2 ]; then echo "2026-11-19 $H:00:01 backup FAIL" >> /srv/lab/run.log; else echo "2026-11-19 $H:00:01 backup ok" >> /srv/lab/run.log; fi ;;
  esac
  h=$((h+1))
done"""

POOLS = CLEAN + r"""
mkdir -p /srv/lab/pools /var/tmp/.lab709
cat > /srv/lab/pools/a.conf <<'EOF'
# pool a
weight=10 host=192.0.2.5
weight=1 host=192.0.2.6
weight=1 host=192.0.2.7
EOF
cat > /srv/lab/pools/b.conf <<'EOF'
weight=1 host=192.0.2.15
timeout=30
weight=1 host=192.0.2.16
EOF
cat > /srv/lab/pools/c.conf <<'EOF'
timeout=30
weight=2 host=192.0.2.25
host=192.0.2.26 weight=1 backup weight=1
weight=1 host=192.0.2.27
EOF
cp /srv/lab/pools/*.conf /var/tmp/.lab709/"""

CONFRAW = CLEAN + r"""
printf '# server settings\n[main]\n  host = example.com   # primary\nport=8080\t# tab before\ncolor=#ff0000\n\t\n; old option\nretry=3\n' > /srv/lab/app.ini"""

ACCESS = CLEAN + r"""
awk 'BEGIN { split("web01 web02 db1 cache1", h, " "); split("200 200 200 404 500 301", s, " ");
  for (i = 1; i <= 40; i++) printf "2026-11-20T10:%02d:00 %s GET /p%d %s\n", i, h[(i * 3) % 4 + 1], i % 5, s[(i * 7) % 6 + 1] }' > /srv/lab/access.log"""

PROBE = CLEAN + r"""
awk 'BEGIN { split("ww1 ww2 ww3", h, " ");
  for (i = 1; i <= 12; i++) for (j = 1; j <= 3; j++) printf "10:%02d %s %s\n", i, h[j], ((i + j) % 4 == 0 ? "FAIL" : "OK") }' > /srv/lab/probe.log"""

b = SetBuilder(709, '운영 도구 손연습 6: 압박 지표(PSI) 판정, fd 새는 프로세스, 월말 판정, 빠진 실행 찾기, sed 첫 한 곳·설정 청소, awk 교차표·연속 실패',
               '앞 단원에서 한 줄씩 읽어 본 성능·스케줄·sed·awk 를 터미널에서 직접 해 봅니다. /proc/pressure 의 압박 지표를 읽어 서버 상태를 판정하는 스크립트와, 같은 이름의 프로세스 여섯 개 중 열린 파일 핸들을 쌓는 하나만 끄는 일, cron 에 없는 "매월 마지막 날"을 날짜 계산으로 판정하는 스크립트, 실행 기록에서 빠진 시각을 찾는 스크립트를 만듭니다. sed 로는 파일마다 처음 나온 한 곳만 바꾸고 줄 끝 주석까지 걷어낸 설정만 뽑고, awk 로는 호스트×상태 교차표와 호스트별 연속 실패를 구합니다.',
               'linux', '리눅스', 53, 90, '🛠️',
               [{"title": "PSI - Pressure Stall Information (kernel docs)", "url": "https://docs.kernel.org/accounting/psi.html"},
                {"title": "proc(5) - /proc/PID/fd", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"},
                {"title": "GNU sed: Addresses (0,/regexp/)", "url": "https://www.gnu.org/software/sed/manual/html_node/Addresses.html"},
                {"title": "GNU awk: Arrays", "url": "https://www.gnu.org/software/gawk/manual/html_node/Arrays.html"}], 709)

# 1
b.nt('압박 지표(PSI)를 읽어 서버 상태 판정하기',
     '`/proc/pressure/cpu`, `memory`, `io` 에는 "일을 못 하고 기다린 시간의 비율"이 `some avg10=12.30 avg60=… avg300=… total=…` 같은 줄로 적혀 있습니다. `/tmp/psi.sh` 를 만드세요. `bash /tmp/psi.sh 파일` 은 그런 모양의 파일 하나를 읽어 **한 단어**를 출력합니다.\n\n- `full` 줄의 **avg10 이 5.0 이상**이면 `critical`\n- 아니면 `some` 줄의 **avg10 이 20.0 이상**이면 `busy`\n- 둘 다 아니면 `ok`\n\n(avg60·avg300 은 보지 않습니다. 파일에 `full` 줄이 없을 수도 있고, 그러면 없는 줄은 0 으로 칩니다.) 연습용 표본이 `/srv/lab/sample_a.txt`, `sample_b.txt` 에 있습니다. 채점은 다른 내용의 파일로 실행해 봅니다.',
     '잘라 낸 값을 숫자로 비교하는지 글자로 비교하는지에 따라 10.50 과 9.99 의 대소가 달라질 수 있습니다.',
     "cat > /tmp/psi.sh <<'EOF'\nawk '\n$1 == \"full\" { split($2, a, \"=\"); f = a[2] + 0 }\n$1 == \"some\" { split($2, a, \"=\"); s = a[2] + 0 }\nEND { if (f >= 5) print \"critical\"; else if (s >= 20) print \"busy\"; else print \"ok\" }\n' \"$1\"\nEOF\nbash /tmp/psi.sh /srv/lab/sample_a.txt\nbash /tmp/psi.sh /proc/pressure/memory   # (PSI 가 켜진 서버에서)\n\n# some 은 \"일부 작업이 기다린 시간 비율\", full 은 \"그 순간 모든 작업이 동시에 멈춘 비율\" 이다. avg10 은 최근 10초 평균이라 지금의 압박을 보여 준다\n# substr·sub 로 잘라 낸 값은 글자라서 + 0 으로 숫자로 바꿔야 \"9.99\" < \"10.50\" 이 맞게 비교된다(split 결과는 숫자처럼 보이면 숫자로 비교되기도 한다)\n# load average 는 \"기다리는 작업 수\"일 뿐이지만 PSI 는 무엇(CPU·메모리·I/O)을 기다리느라 손해 본 시간인지까지 알려 준다",
     PSI,
     [chk('스크립트가 있다', '[ -s /tmp/psi.sh ]'),
      chk('압박이 낮거나 일부만 막히면 ok·busy 로 가른다',
          r'''r=0; t() { printf "$1" > /tmp/.p1; bash /tmp/psi.sh /tmp/.p1 > /tmp/.o1 2>/dev/null </dev/null; [ "$(cat /tmp/.o1)" = "$2" ] || r=1; }
t 'some avg10=3.00 avg60=30.00 avg300=40.00 total=1\nfull avg10=0.50 avg60=9.00 avg300=9.00 total=1\n' ok
t 'some avg10=0.00 avg60=50.00 avg300=50.00 total=1\nfull avg10=0.00 avg60=40.00 avg300=40.00 total=1\n' ok
t 'some avg10=19.99 avg60=1.00 avg300=1.00 total=1\nfull avg10=4.99 avg60=1.00 avg300=1.00 total=1\n' ok
t 'some avg10=25.40 avg60=0.00 avg300=0.00 total=1\nfull avg10=1.00 avg60=0.00 avg300=0.00 total=1\n' busy
t 'some avg10=20.00 avg60=0.00 avg300=0.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=1\n' busy
exit $r'''),
      chk('모든 작업이 멈춘 비율이 높으면 critical 이다 (10.50 과 9.99 같은 숫자 비교 포함)',
          r'''r=0; t() { printf "$1" > /tmp/.p1; bash /tmp/psi.sh /tmp/.p1 > /tmp/.o1 2>/dev/null </dev/null; [ "$(cat /tmp/.o1)" = "$2" ] || r=1; }
t 'some avg10=9.99 avg60=0.00 avg300=0.00 total=1\nfull avg10=10.50 avg60=0.00 avg300=0.00 total=1\n' critical
t 'some avg10=30.00 avg60=0.00 avg300=0.00 total=1\nfull avg10=5.00 avg60=0.00 avg300=0.00 total=1\n' critical
t 'some avg10=1.00 avg60=0.00 avg300=0.00 total=1\nfull avg10=100.00 avg60=0.00 avg300=0.00 total=1\n' critical
exit $r'''),
      chk('full 줄이 없는 파일도 다룬다',
          r'''r=0; printf 'some avg10=22.00 avg60=1.00 avg300=1.00 total=1\n' > /tmp/.p1; bash /tmp/psi.sh /tmp/.p1 > /tmp/.o1 2>/dev/null </dev/null; [ "$(cat /tmp/.o1)" = busy ] || r=1
printf 'some avg10=2.00 avg60=1.00 avg300=1.00 total=1\n' > /tmp/.p1; bash /tmp/psi.sh /tmp/.p1 > /tmp/.o1 2>/dev/null </dev/null; [ "$(cat /tmp/.o1)" = ok ] || r=1
exit $r''')])
# 2
b.nt('같은 이름의 프로세스 중 핸들을 쌓는 하나만 끄기',
     '서버에서 같은 프로그램(`w.pl`)의 작업자 프로세스 여섯 개가 돌고 있습니다. 그중 **하나**가 열린 파일 핸들(fd)을 닫지 않고 계속 쌓고 있어서 곧 한도에 닿습니다. 그 하나**만** 끄세요. 나머지 다섯은 계속 돌아야 합니다.',
     '프로세스마다 열린 파일의 목록이 /proc 아래에 있습니다. 개수는 메모리 사용량이나 PID 순서와는 상관이 없을 수 있으니 직접 세어 비교하세요.',
     "for p in $(pgrep -f 'w[.]pl'); do echo \"$p $(ls /proc/$p/fd | wc -l)\"; done | sort -k2 -n\n# 맨 아래(가장 많은 줄)의 PID 를 끈다\nkill $(for p in $(pgrep -f 'w[.]pl'); do echo \"$(ls /proc/$p/fd | wc -l) $p\"; done | sort -n | tail -1 | cut -d' ' -f2)\n\n# ls /proc/PID/fd | wc -l 이 그 프로세스가 지금 열어 둔 파일 수다. ps 로 보이는 메모리(RSS)가 큰 프로세스는 미끼일 수 있다\n# lsof 가 있으면 lsof -p PID | wc -l 도 같은 목적이지만 /proc 은 어디서나 쓸 수 있다",
     LEAK,
     [chk('핸들을 가장 많이 연 프로세스가 끝났다', 'p=$(cat /srv/lab/w4.pid); ! grep -q "w[.]pl" /proc/$p/cmdline 2>/dev/null'),
      chk('나머지 다섯 작업자는 그대로 돌고 있다', 'for f in w1 w2 w3 w5 w6; do p=$(cat /srv/lab/$f.pid); grep -q "w[.]pl" /proc/$p/cmdline 2>/dev/null || exit 1; done')])
# 3
b.nt('cron 에 없는 "매월 마지막 날" 판정하기',
     'cron 식에는 "매월 말일"을 뜻하는 표기가 없어서, 보통 작업을 **매일** 돌게 하고 스크립트 맨 앞에서 "오늘이 말일인가"를 따집니다. `/tmp/lastday.sh` 를 만드세요. `bash /tmp/lastday.sh 2026-02-28` 처럼 `YYYY-MM-DD` 날짜 하나를 받아, 그 날이 **그 달의 마지막 날이면 종료 코드 0, 아니면 0 이 아닌 코드**로 끝납니다. (출력은 필요 없습니다. 윤년도 맞아야 합니다.)',
     '달마다 일수가 다르고 윤년도 있으니, 직접 외워 둔 표보다 날짜 도구의 계산을 믿는 편이 안전합니다.',
     "cat > /tmp/lastday.sh <<'EOF'\n[ \"$(date -d \"$1 + 1 day\" +%d)\" = 01 ]\nEOF\nbash /tmp/lastday.sh 2024-02-28; echo $?   # 1 (윤년이라 29일이 있다)\nbash /tmp/lastday.sh 2024-02-29; echo $?   # 0\n\n# 다음 날의 \"일\"이 01 이면 오늘이 말일이다. crontab 에는 '0 3 * * * /usr/local/bin/monthly.sh' 처럼 매일 걸어 두고 스크립트 맨 앞에 'bash /tmp/lastday.sh $(date +%F) || exit 0' 를 둔다\n# 28-31 일에 걸어 두는 방식은 31 일이 없는 달에 일부 날짜를 놓치거나 말일 전에도 돌 수 있다",
     NOOP,
     [chk('스크립트가 있다', '[ -s /tmp/lastday.sh ]'),
      chk('말일인 날은 성공(0)으로 끝난다',
          r'''printf '2026-01-31\n2026-02-28\n2026-04-30\n2026-11-30\n2026-12-31\n2024-02-29\n2000-02-29\n2100-02-28\n' > /tmp/.l1; r=0
while read d; do bash /tmp/lastday.sh $d >/dev/null 2>&1 </dev/null || r=1; done < /tmp/.l1; exit $r'''),
      chk('말일이 아닌 날은 0 이 아닌 코드로 끝난다 (윤년의 2월 28일 포함)',
          r'''printf '2026-01-30\n2026-02-27\n2024-02-28\n2000-02-28\n2026-04-29\n2026-11-29\n2026-12-30\n2026-03-30\n2026-06-01\n' > /tmp/.l1; r=0
while read d; do bash /tmp/lastday.sh $d >/dev/null 2>&1 </dev/null && r=1; done < /tmp/.l1; exit $r''')])
# 4
b.nt('매시 도는 작업이 안 돈 시각 찾기',
     '`backup` 작업은 매시간 한 번씩 돌게 되어 있는데 하루 기록(`/srv/lab/run.log`)을 보니 빠진 시간이 있는 것 같습니다. 줄 모양은 `2026-11-19 03:00:01 backup ok` (날짜 시각 작업이름 결과) 입니다. `/tmp/gaps.sh` 를 만드세요. `bash /tmp/gaps.sh 파일` 은 **`backup` 줄이 하나도 없는 시(00~23)** 를 `HH` 두 자리로, 오름차순으로, 한 줄에 하나씩 출력합니다.\n\n- 결과가 `FAIL` 인 줄도 "돈 것"으로 칩니다 (돌았지만 실패한 것은 빠진 게 아닙니다).\n- 같은 시에 두 번 돌았어도 한 번으로 칩니다. 정각이 아닌 시각(`09:01:12`)도 그 시의 실행입니다.\n- 다른 작업(`cleanup` 등)의 줄은 세지 않습니다.\n\n채점은 다른 기록 파일로 실행해 봅니다.',
     '로그에 나온 것만 훑어서는 아예 안 나온 시를 알 수 없습니다. 기대하는 전체 범위와 대조하는 방법을 생각해 보세요.',
     "cat > /tmp/gaps.sh <<'EOF'\nawk '$3 == \"backup\" { seen[substr($2, 1, 2)] = 1 }\nEND { for (h = 0; h < 24; h++) { k = sprintf(\"%02d\", h); if (!(k in seen)) print k } }' \"$1\"\nEOF\nbash /tmp/gaps.sh /srv/lab/run.log\n\n# 있는 것만 모으고 \"없는 것\"은 전체 범위를 돌며 찾는다. (k in seen) 은 값이 0 이어도 키 존재 여부를 정확히 묻는다\n# cron 이 안 돈 날은 이렇게 기록과 기대 일정을 대조해야 보인다",
     HOURLY,
     [chk('스크립트가 있다', '[ -s /tmp/gaps.sh ]'),
      chk('이 기록에서 빠진 시를 정확히 찾는다 (다른 작업·FAIL·중복·정각 아님 포함)',
          r'''bash /tmp/gaps.sh /srv/lab/run.log > /tmp/.o1 2>/dev/null </dev/null; printf '04\n05\n13\n14\n20\n' > /tmp/.e1; r=0; cmp -s /tmp/.o1 /tmp/.e1 || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('매번 다른 기록(빠진 시가 바뀜)도 맞고, 하루의 일부만 있어도 00~23 전체를 따진다',
          r'''t=$(date +%s%N); a=$((t % 24)); b=$(((t / 24) % 24)); c=$(((t / 576) % 24)); : > /tmp/.g1; : > /tmp/.e1; h=0
while [ $h -lt 24 ]; do H=$(printf %02d $h)
  if [ $h = $a ] || [ $h = $b ] || [ $h = $c ]; then echo "2026-11-21 $H:00:01 cleanup ok" >> /tmp/.g1; echo $H >> /tmp/.e1
  elif [ $((h % 5)) = 2 ]; then echo "2026-11-21 $H:00:01 backup FAIL" >> /tmp/.g1
  else echo "2026-11-21 $H:00:01 backup ok" >> /tmp/.g1; fi
  h=$((h + 1)); done
sort -u /tmp/.e1 > /tmp/.e2; bash /tmp/gaps.sh /tmp/.g1 > /tmp/.o1 2>/dev/null </dev/null; r=0; cmp -s /tmp/.o1 /tmp/.e2 || r=1
printf '2026-11-21 10:00:01 backup ok\n2026-11-21 11:00:01 backup ok\n2026-11-21 12:30:00 backup FAIL\n' > /tmp/.g1; h=0; : > /tmp/.e2
while [ $h -lt 24 ]; do [ $h -ge 10 ] && [ $h -le 12 ] || printf '%02d\n' $h >> /tmp/.e2; h=$((h + 1)); done
bash /tmp/gaps.sh /tmp/.g1 > /tmp/.o1 2>/dev/null </dev/null; cmp -s /tmp/.o1 /tmp/.e2 || r=1
rm -f /tmp/.e1 /tmp/.e2; exit $r''')])
# 5
b.nt('파일마다 처음 나온 한 곳만 바꾸기',
     '`/srv/lab/pools/` 의 설정 파일 세 개(`a.conf`, `b.conf`, `c.conf`)에는 `weight=1` 이 여러 번 나옵니다. **각 파일에서 값이 정확히 1 인 `weight=1` 중 맨 처음 하나만** `weight=5` 로 바꾸세요 (`weight=10` 은 1 이 아니니 그대로 둡니다). 다른 곳은 한 글자도 바뀌면 안 됩니다. 파일 이름과 위치는 그대로 두고 세 파일을 **한 번의 명령**으로 고쳐도, 하나씩 고쳐도 됩니다.',
     '"처음 나온 일치까지"를 가리키는 주소가 sed 에 있습니다(첫 줄에서 일치할 때도 맞아야 합니다). 파일을 여러 개 주고 제자리 수정을 하면 파일마다 따로 처음부터 셉니다.',
     "sed -i '0,/weight=1\\b/s//weight=5/' /srv/lab/pools/*.conf\ngrep -n weight /srv/lab/pools/*.conf\n\n# 0,/re/ 는 \"0번째 줄부터 re 가 처음 나오는 줄까지\"라서 첫 줄에서 일치해도 그 줄에서 끝난다 (1,/re/ 는 첫 줄이 일치하면 다음 일치까지 이어진다)\n# 뒤의 s//.../ 는 직전에 쓴 정규식(weight=1\\b)을 다시 쓴다. \\b 가 있어 weight=10 은 일치하지 않는다\n# -i 는 파일마다 따로 처리하므로 세 파일 모두 \"처음\"이 따로 있다. 마지막 줄 같은 곳은 줄 단위 처리라 한 줄에 weight=1 이 둘이어도 g 가 없으면 앞의 하나만 바뀐다",
     POOLS,
     [chk('a.conf 의 처음 하나만 바뀌었다 (weight=10 은 그대로)', r'''perl -0pe 's/weight=1(?!\d)/weight=5/' /var/tmp/.lab709/a.conf > /tmp/.e1; r=0; cmp -s /tmp/.e1 /srv/lab/pools/a.conf || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('b.conf 의 처음(첫 줄) 하나만 바뀌었다', r'''perl -0pe 's/weight=1(?!\d)/weight=5/' /var/tmp/.lab709/b.conf > /tmp/.e1; r=0; cmp -s /tmp/.e1 /srv/lab/pools/b.conf || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('c.conf 는 한 줄에 둘이 있어도 처음 하나만 바뀌었다', r'''perl -0pe 's/weight=1(?!\d)/weight=5/' /var/tmp/.lab709/c.conf > /tmp/.e1; r=0; cmp -s /tmp/.e1 /srv/lab/pools/c.conf || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('세 파일 모두 그 자리에 그대로 있다', '[ -f /srv/lab/pools/a.conf ] && [ -f /srv/lab/pools/b.conf ] && [ -f /srv/lab/pools/c.conf ]')])
# 6
b.nt('줄 끝 주석과 앞뒤 공백까지 걷어낸 설정만 보기',
     '`/srv/lab/app.ini` 처럼 설정 파일에는 줄 전체가 주석인 줄, 값 뒤에 붙은 주석, 들쭉날쭉한 공백이 섞여 있습니다. `/tmp/clean.sh` 를 만드세요. `bash /tmp/clean.sh 파일` 은 파일을 **고치지 않고** 표준 출력으로 다음과 같이 정리해 내보냅니다.\n\n- 빈 줄(공백·탭만 있는 줄 포함)과 `#` 또는 `;` 로 시작하는 줄(앞에 공백이 있어도)은 뺀다\n- 값 뒤에 **공백이나 탭을 사이에 두고 붙은** `# ...` 주석은 잘라 낸다\n- 줄 앞뒤의 공백·탭은 지운다 (줄 가운데의 공백은 그대로)\n- `color=#ff0000`, `url=http://example.com/a#frag` 처럼 공백 없이 값 속에 든 `#` 은 주석이 아니므로 지키고, 값 속의 `;` 도 그대로 둔다\n\n채점은 다른 파일로 실행해 봅니다.',
     '줄 전체 주석과 줄 끝 주석은 찾는 모양이 다릅니다. 줄 끝 주석은 # 앞에 공백이 있다는 점으로 값 속의 #과 구분합니다. 자르는 순서를 잘못 잡으면 공백이 남습니다.',
     "cat > /tmp/clean.sh <<'EOF'\nsed -E -e 's/^[[:space:]]+//' -e 's/[[:space:]]+#.*$//' -e 's/[[:space:]]+$//' -e '/^[#;]/d' -e '/^$/d' \"$1\"\nEOF\nbash /tmp/clean.sh /srv/lab/app.ini\n\n# 앞 공백을 먼저 걷어야 \"  # 주석\" 줄이 ^# 로 잡힌다. [[:space:]]+# 는 # 앞에 공백이 있을 때만 일치하므로 color=#ff0000 은 안전하다\n# 줄 끝 주석을 자른 뒤에 뒤쪽 공백을 지워야 'host = x   # c' 가 'host = x' 로 깔끔해진다\n# 단순히 grep -v '^#' 로는 줄 끝 주석과 들여쓴 주석, 공백만 있는 줄이 남는다",
     CONFRAW,
     [chk('스크립트가 있다', '[ -s /tmp/clean.sh ]'),
      chk('섞인 설정에서 정리한 결과가 맞다',
          r'''printf '# top comment\n[main]\n  host = example.com   # primary\nport=8080\t# tab before\ncolor=#ff0000\n\t\n; semi comment\nurl=http://example.com/a#frag\n   name=x y   \n    # indented comment\n' > /tmp/.c1; cp /tmp/.c1 /tmp/.c2
printf '[main]\nhost = example.com\nport=8080\ncolor=#ff0000\nurl=http://example.com/a#frag\nname=x y\n' > /tmp/.e1
bash /tmp/clean.sh /tmp/.c1 > /tmp/.o1 2>/dev/null </dev/null; r=0; cmp -s /tmp/.o1 /tmp/.e1 || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('다른 파일(값 속의 # 와 ;, 공백이 든 경로)도 맞다',
          r'''printf '[db]\n user=app # who\n\n pass=p#ss word  \n;x\n  \t# c\nmode=ro;rw\n  path = /srv/a b/  # dir\n' > /tmp/.c1
printf '[db]\nuser=app\npass=p#ss word\nmode=ro;rw\npath = /srv/a b/\n' > /tmp/.e1
bash /tmp/clean.sh /tmp/.c1 > /tmp/.o1 2>/dev/null </dev/null; r=0; cmp -s /tmp/.o1 /tmp/.e1 || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('원본 파일은 고치지 않는다',
          r'''printf '# top comment\n[main]\n  host = example.com   # primary\nport=8080\t# tab before\ncolor=#ff0000\n\t\n; semi comment\nurl=http://example.com/a#frag\n   name=x y   \n    # indented comment\n' > /tmp/.c1; cp /tmp/.c1 /tmp/.c2
bash /tmp/clean.sh /tmp/.c1 >/dev/null 2>&1 </dev/null; cmp -s /tmp/.c1 /tmp/.c2''')])
# 7
b.nt('호스트 × 상태 코드 교차표 만들기',
     '웹 접근 로그(`/srv/lab/access.log`)의 줄은 `시각 호스트 메서드 경로 상태코드` 모양입니다. `/tmp/pivot.sh` 를 만드세요. `bash /tmp/pivot.sh 파일` 은 **호스트별로 상태 코드가 몇 번씩 나왔는지** 교차표를 출력합니다.\n\n- 첫 줄은 `host` 뒤에 파일에 나온 상태 코드를 **숫자 오름차순**으로 공백 하나씩 띄워 적는다\n- 이어서 호스트(이름순)마다 한 줄: 호스트 이름 뒤에 위 코드 순서대로 건수를 공백 하나씩 띄워 적는다. 한 번도 안 나온 조합은 `0`\n\n예) 첫 줄이 `host 200 404 500` 이면 그 아래 줄은 `web01 5 1 0` 처럼 됩니다. 상태 코드의 종류는 파일마다 다르니 **로그에서 알아내야** 합니다. 채점은 다른 로그로 실행해 봅니다.',
     '두 칸을 이어 붙인 값(호스트와 상태)을 배열의 이름으로 쓰면 조합별로 셀 수 있습니다. 머리글에 쓸 코드 목록은 정렬된 중복 없는 목록이 필요합니다.',
     "cat > /tmp/pivot.sh <<'EOF'\nf=$1\nS=$(awk '{print $5}' \"$f\" | sort -nu | tr '\\n' ' ')\necho \"host $S\" | sed 's/ *$//'\nawk -v s=\"$S\" 'BEGIN { m = split(s, st, \" \") }\n{ n[$2 SUBSEP $5]++; h[$2] = 1 }\nEND { for (k in h) { line = k; for (i = 1; i <= m; i++) line = line \" \" n[k SUBSEP st[i]] + 0; print line } }' \"$f\" | sort\nEOF\nbash /tmp/pivot.sh /srv/lab/access.log\n\n# n[호스트, 코드]++ 로 조합별 개수를 세고, 머리글 순서대로 꺼내면서 없는 조합은 + 0 으로 0 이 된다\n# awk 의 for (k in h) 는 순서가 정해져 있지 않으므로 호스트 순서는 sort 로 맞춘다",
     ACCESS,
     [chk('스크립트가 있다', '[ -s /tmp/pivot.sh ]'),
      chk('작은 로그의 교차표가 맞다',
          r'''printf 't1 web02 GET /a 200\nt2 web01 GET /b 404\nt3 web01 GET /a 200\nt4 db1 POST /x 500\nt5 web02 GET /a 200\nt6 web01 GET /a 200\n' > /tmp/.l1
printf 'host 200 404 500\ndb1 0 0 1\nweb01 2 1 0\nweb02 2 0 0\n' > /tmp/.e1
bash /tmp/pivot.sh /tmp/.l1 > /tmp/.o1 2>/dev/null </dev/null; r=0; cmp -s /tmp/.o1 /tmp/.e1 || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('코드 종류와 호스트가 다른 로그도 맞다',
          r'''printf 't1 zz9 GET /a 301\nt2 aa1 GET /a 200\nt3 zz9 GET /a 301\nt4 mm5 GET /a 503\nt5 aa1 GET /a 301\nt6 zz9 GET /a 200\nt7 mm5 GET /a 503\n' > /tmp/.l1
printf 'host 200 301 503\naa1 1 1 0\nmm5 0 0 2\nzz9 1 2 0\n' > /tmp/.e1
bash /tmp/pivot.sh /tmp/.l1 > /tmp/.o1 2>/dev/null </dev/null; r=0; cmp -s /tmp/.o1 /tmp/.e1 || r=1; rm -f /tmp/.e1; exit $r'''),
      chk('실습 로그의 모든 줄이 표에 들어간다 (건수 합 = 줄 수)',
          r'''bash /tmp/pivot.sh /srv/lab/access.log > /tmp/.o1 2>/dev/null </dev/null; [ "$(sed 1d /tmp/.o1 | awk '{ for (i = 2; i <= NF; i++) s += $i } END { print s + 0 }')" = "$(wc -l < /srv/lab/access.log)" ]''')])
# 8
b.nt('호스트마다 N 번 이상 연속으로 실패한 곳 찾기',
     '상태 점검 기록(`/srv/lab/probe.log`)의 줄은 `시각 호스트 결과` 이고 결과는 `OK` 아니면 `FAIL` 입니다. 여러 호스트의 줄이 번갈아 섞여 있습니다. `/tmp/streak.sh` 를 만드세요. `bash /tmp/streak.sh 파일 N` 은 **자기 호스트의 기록에서 `FAIL` 이 N 번 이상 연달아** 나온 적이 있는 호스트 이름을 이름순으로 한 줄에 하나씩 출력합니다.\n\n- "연달아"는 그 호스트의 줄만 이어서 봤을 때입니다 (사이에 다른 호스트의 줄이 끼어 있어도 상관없음).\n- 사이에 `OK` 가 한 번이라도 끼면 연속이 끊깁니다. FAIL 이 모두 합쳐 N 번 이상이라는 뜻이 아닙니다.\n- 아무 호스트도 없으면 아무것도 출력하지 않습니다.\n\n채점은 다른 파일과 다른 N 으로 실행해 봅니다.',
     '줄이 섞여 있어도 호스트마다 따로 상태를 기억해야 합니다. 전체 FAIL 수와 연속 FAIL 수는 다른 값입니다.',
     "cat > /tmp/streak.sh <<'EOF'\nawk -v n=\"$2\" '$3 == \"FAIL\" { if (++c[$2] >= n) bad[$2] = 1; next }\n{ c[$2] = 0 }\nEND { for (h in bad) print h }' \"$1\" | sort\nEOF\nbash /tmp/streak.sh /srv/lab/probe.log 2\n\n# c[호스트] 가 호스트별 연속 실패 횟수 카운터다. FAIL 이면 올리고 그 밖의 줄이면 0 으로 되돌린다\n# 전체 FAIL 수를 세면 '실패 둘, 성공, 실패 둘' 인 호스트까지 걸러 낸다. 이런 시계열 판정은 경보의 \"N 회 연속\" 조건과 같다",
     PROBE,
     [chk('스크립트가 있다', '[ -s /tmp/streak.sh ]'),
      chk('섞인 기록에서 N 에 따라 연속 실패 호스트를 정확히 고른다',
          r'''printf '10:00 ww1 OK\n10:00 ww2 FAIL\n10:01 ww1 FAIL\n10:01 ww2 FAIL\n10:02 ww1 FAIL\n10:02 ww2 OK\n10:03 ww1 FAIL\n10:03 ww2 FAIL\n10:04 ww3 FAIL\n10:04 ww1 OK\n10:05 ww3 FAIL\n10:05 ww2 FAIL\n10:06 ww3 FAIL\n10:06 ww2 FAIL\n10:07 ww3 FAIL\n10:08 ww4 FAIL\n10:09 ww4 OK\n10:10 ww4 FAIL\n10:11 ww4 OK\n10:12 ww4 FAIL\n' > /tmp/.s1; r=0
t() { bash /tmp/streak.sh /tmp/.s1 $1 > /tmp/.o1 2>/dev/null </dev/null; printf "$2" > /tmp/.e1; cmp -s /tmp/.o1 /tmp/.e1 || r=1; }
t 3 'ww1\nww2\nww3\n'
t 4 'ww3\n'
t 2 'ww1\nww2\nww3\n'
t 1 'ww1\nww2\nww3\nww4\n'
t 5 ''
rm -f /tmp/.e1; exit $r'''),
      chk('기록 순서가 다른 두 번째 파일도 맞다 (끝에서만 연속, 처음에서만 연속)',
          r'''printf 'a 1 FAIL\nb 1 OK\na 2 FAIL\nb 2 FAIL\na 3 FAIL\nb 3 OK\nb 4 OK\nb 5 FAIL\nb 6 FAIL\nb 7 FAIL\nc 1 OK\nc 2 FAIL\nc 3 OK\nc 4 FAIL\n' | awk '{ print "t" NR, $1, $3 }' > /tmp/.s1; r=0
t() { bash /tmp/streak.sh /tmp/.s1 $1 > /tmp/.o1 2>/dev/null </dev/null; printf "$2" > /tmp/.e1; cmp -s /tmp/.o1 /tmp/.e1 || r=1; }
t 3 'a\nb\n'
t 2 'a\nb\n'
t 4 ''
t 1 'a\nb\nc\n'
rm -f /tmp/.e1; exit $r''')])
# 9
b.choice('압박 지표의 full 줄',
         '`/proc/pressure/memory` 에 `some avg10=12.00 …` 줄과 `full avg10=7.50 …` 줄이 있습니다. `full avg10=7.50` 은 무엇을 뜻할까요?',
         '두 줄의 이름 차이는 "얼마나 많은 작업이 동시에 영향을 받았나"입니다.',
         ['10초 중 평균 7.5% 동안 모든 작업이 메모리를 기다리며 멈춰 있었다',
          '10초 중 평균 7.5% 동안 작업 하나 이상이 메모리를 기다렸다',
          '10초 동안 남은 메모리가 전체의 평균 7.5% 였다',
          '10초 동안 메모리 요청의 평균 7.5% 가 실패했다'], 0,
         'full 은 그 순간 CPU 를 쓸 수 있던 작업이 전부 같은 자원을 기다려 서버가 헛돈 시간의 비율입니다. 일부 작업이라도 기다린 시간은 some 줄(12%)이 말해 주고, 그래서 full 은 some 보다 클 수 없습니다. 남은 두 보기는 PSI 가 재는 것이 아닙니다. PSI 는 사용량이 아니라 기다린 시간을 재며, 실패한 요청의 수를 세지도 않습니다.')
# 10
b.fill('이미 나온 값인지 묻기',
       '`ids.txt` 에서 **앞에 이미 나온 값이 또 나온 줄**의 수를 세려고 합니다. 배열 `seen` 에 키로 존재하는지를 묻는 빈칸을 채우세요.',
       '값이 0 이거나 비어 있어도 "키가 있나"를 정확히 묻는 awk 의 연산자입니다.',
       "awk '{ if ($1 {0} seen) dup++; seen[$1] = 1 } END { print dup + 0 }' ids.txt", ['in', 'of', 'has', 'exists', 'contains'], [0],
       '`(키 in 배열)` 은 그 키가 배열에 존재하는지만 묻고 항목을 새로 만들지도 않습니다. `seen[$1]` 을 그냥 읽으면 없던 키가 만들어져 이후 검사가 흐려집니다. of·has·exists·contains 는 awk 연산자가 아닙니다.')
# 11
b.order('동시에 접속한 최대 인원을 구하는 순서',
        '접속 시작과 종료가 한 줄씩 기록된 로그에서 **동시에 접속해 있던 최대 인원**을 구합니다. 각 단계는 바로 앞 단계가 만든 결과를 그대로 이어받아 합니다. 순서대로 놓으세요.',
        '"지금 몇 명인가"를 어떤 순서로 이벤트를 훑어야 바르게 알 수 있는지, 그리고 최대값은 언제 갱신해야 하는지 생각해 보세요.',
        ['시작이면 현재 접속 수를 1 올리고 종료면 1 내린다', '현재 접속 수가 지금까지의 최댓값보다 크면 최댓값을 바꾼다', '이벤트를 시각 순서대로 정렬한다', '마지막 이벤트까지 처리한 뒤 최댓값을 출력한다'], [2, 0, 1, 3],
        '시각 순서로 놓아야 "지금" 접속 수가 의미가 있고, 접속 수를 먼저 바꾼 다음에야 새 값을 최댓값과 비교할 수 있으며, 최댓값은 모든 이벤트를 훑은 뒤에야 확정됩니다. 정렬 없이 파일 순서로 세면 종료가 시작보다 먼저 오는 기록에서 접속 수가 음수가 됩니다.')

for _q in b.Q:
    if _q['kind'] == 'terminal':
        for _c in _q['checks']:
            _c['cmd'] = '( ' + _c['cmd'] + '\n); r=$?; rm -f /tmp/.[plgsceo][0-9]; exit $r'

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 작업자 여섯 개의 PID 마다 열린 파일 수를 센다
for p in $(pgrep -f 'w[.]pl'); do
  echo "$p $(ls /proc/$p/fd | wc -l)"
done

''' + EX + '''# 혼자 유난히 많은 PID 하나만 끈다
kill 22

# /proc/PID/fd 에는 그 프로세스가 지금 열어 둔 파일이 하나씩 들어 있다. 메모리를 많이 쓰는 프로세스가 범인이라는 법은 없다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/tmp/psi.sh', runs=['bash /tmp/psi.sh /srv/lab/sample_a.txt', 'bash /tmp/psi.sh /srv/lab/sample_b.txt'], end='some 은 일부 작업이 기다린 시간, full 은 모든 작업이 한꺼번에 멈춘 시간의 비율이다. load average 와 달리 무엇을 기다리느라 손해 봤는지 알려 준다', code=r'''
#!/bin/bash
awk '
{ split($2, a, "=") }              # avg10=12.30 을 나눠 a[2] 에 12.30
#[ 첫 칸이 full 이면 full 에, some 이면 some 에 a[2] + 0 을 담는다
#> + 0 을 하면 글자가 아니라 숫자가 되어 9.99 와 10.50 이 바르게 견줘진다
$1 == "full" { full = a[2] + 0 }
$1 == "some" { some = a[2] + 0 }
#]
END {
  #[ full 이 5 이상이면 critical, 아니고 some 이 20 이상이면 busy, 둘 다 아니면 ok 를 출력한다
  #> 더 나쁜 상태부터 본다. full 줄이 없으면 값이 비어 0 으로 견줘진다
  if (full >= 5) print "critical"
  else if (some >= 20) print "busy"
  else print "ok"
  #]
}' "$1"
'''),
    4: dict(file='/tmp/gaps.sh', runs=['bash /tmp/gaps.sh /srv/lab/run.log'], end='돌지 않은 작업은 오류도 남기지 않는다. 그래서 기록과 기대한 일정을 견줘야 보인다', code=r'''
#!/bin/bash
# backup 이 돈 시(두 자리)를 모은다
#[ backup 줄(셋째 칸)의 시각($2)에서 앞 두 글자를 뽑아 ran 파일에 담는다. grep, cut, awk 무엇을 써도 된다
#> 결과가 FAIL 이어도 돈 것이므로 넷째 칸은 보지 않는다
#| : > /tmp/ran.txt
awk '$3 == "backup" {print substr($2, 1, 2)}' "$1" > /tmp/ran.txt
#]
for h in $(seq -w 0 23); do        # 00, 01 … 23
  #[ ran.txt 에 h 와 똑같은 줄이 없으면(grep -qx 가 실패하면) h 를 출력한다
  #> 없는 것은 로그에 적혀 있지 않다. 있어야 할 것을 하나씩 대 보며 찾는다
  #| :
  grep -qx "$h" /tmp/ran.txt || echo "$h"
  #]
done
'''),
    7: dict(file='/tmp/pivot.sh', runs=['bash /tmp/pivot.sh /srv/lab/access.log'], end='awk 의 for (h in host) 는 순서가 정해져 있지 않아 sort 로 맞춘다', code=r'''
f=$1
codes=$(awk '{print $5}' "$f" | sort -nu | tr '\n' ' ')     # 나온 상태 코드를 작은 순으로
codes=${codes% }
echo "host $codes"
awk -v codes="$codes" '
BEGIN { m = split(codes, code, " ") }
{
  host[$2] = 1
  #[ 호스트($2)와 상태 코드($5) 조합의 개수를 하나 늘린다. 배열 번호에 쉼표로 두 값을 쓸 수 있다: n[$2, $5]
  #> 조합 하나가 표의 한 칸이다
  n[$2, $5]++
  #]
}
END {
  for (h in host) {
    line = h
    for (i = 1; i <= m; i++) {
      #[ line 뒤에 공백과 이 칸의 개수를 붙인다. 없는 조합이 0 으로 나오게 + 0 한다
      #> 머리글과 같은 순서(code[1], code[2] …)로 꺼내야 칸이 맞는다
      line = line " " (n[h, code[i]] + 0)
      #]
    }
    print line
  }
}' "$f" | sort
'''),
    8: dict(file='/tmp/streak.sh', runs=['bash /tmp/streak.sh /srv/lab/probe.log 2'], end='이런 판정은 경보 규칙의 "N 회 연속 실패" 조건과 같다', code=r'''
awk -v n="$2" '
$3 == "FAIL" {
  #[ 이 호스트($2)의 연속 실패 수 c[$2] 를 하나 늘리고, n 이상이면 bad[$2] = 1 로 적는다
  #> 호스트마다 따로 세야 하므로 이름을 배열 번호로 쓴다
  c[$2]++
  if (c[$2] >= n) bad[$2] = 1
  #]
  next
}
#[ 성공한 줄이면 그 호스트의 연속 수를 0 으로 되돌린다
#> 되돌리지 않으면 연속이 아니라 전체 실패 수를 세게 된다
{ c[$2] = 0 }
#]
END { for (h in bad) print h }' "$1" | sort
'''),
})

if __name__ == '__main__':
    preview(b)
