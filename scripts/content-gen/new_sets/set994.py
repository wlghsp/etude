import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 994: 시간 동기화 읽기. 리눅스 단원 59, 993(부팅 깊게) 뒤 (2026-12-03, 책 보강 후보 13,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 7.5, Network Warrior 2e 38장 — 내용은 새로 씀).
# 샌드박스 linux. 컨테이너는 시계를 바꿀 수 없어(CAP_SYS_TIME 없음) chronyc 출력 표본을 무작위로 만들어 읽는다(표본 모양은 새로 씀).
# 비교한 세트: 75(시간 동기화가 중요한 이유, sources 의 ^* 뜻), 117(chronyc tracking·makestep 빈칸), 804(로그로 시계 틀어진 서버 찾기),
#   662·738(시각 변환·시간대). tracking 의 앞섬·늦음 읽기, Reach 8진수와 falseticker, ppm 으로 하루 오차 계산, slew 와 step 은 없었다.

CLEAN = "rm -rf /srv/lab; mkdir -p /srv/lab; rm -f /tmp/*.txt; true"
RAND = lambda lo, span: f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"
VAL = lambda f: f'"$(tr -d "[:space:]" < {f})"'

# 1: tracking. 앞섬/늦음과 크기가 무작위
TRK = (CLEAN + "; d=$(printf 'fast\\nslow\\n' | shuf -n1); ms=" + RAND(12, 900) + "; "
       "{ echo 'Reference ID    : 0A000105 (ntp1.corp.example)'; echo 'Stratum         : 3'; echo 'Ref time (UTC)  : Wed Dec 03 01:12:44 2026'; "
       "printf 'System time     : 0.%03d118412 seconds %s of NTP time\\n' $ms $d; echo 'Last offset     : +0.000021433 seconds'; echo 'RMS offset      : 0.000184207 seconds'; "
       "echo 'Frequency       : 12.418 ppm slow'; echo 'Residual freq   : +0.001 ppm'; echo 'Skew            : 0.032 ppm'; echo 'Root delay      : 0.004581210 seconds'; "
       "echo 'Root dispersion : 0.001203554 seconds'; echo 'Update interval : 64.2 seconds'; echo 'Leap status     : Normal'; } > /srv/lab/tracking.txt")
DIR = "sed -n 's/^System time *: [0-9.]* seconds \\([a-z]*\\) of NTP time/\\1/p' /srv/lab/tracking.txt"
MS = "sed -n 's/^System time *: 0\\.\\([0-9][0-9][0-9]\\).*/\\1/p' /srv/lab/tracking.txt | sed 's/^0*//'"
b = SetBuilder(994, '시간 동기화 읽기: 시계가 앞섰나 늦었나, 응답 없는 서버와 거짓 시계, ppm 으로 하루 오차, 맞추는 두 방식',
               '서버 시계가 틀어지면 인증서·Kerberos·로그 순서가 한꺼번에 흔들립니다. chrony 의 tracking 으로 지금 시계가 기준보다 앞섰는지 늦었는지 읽고, sources 의 Reach 로 응답 없는 서버와 다른 서버들과 어긋난 거짓 시계를 가려내고, ppm 단위의 시계 빠르기로 하루 오차를 계산합니다. 조금씩 맞추기(slew)와 한 번에 맞추기(step)의 차이는 문제로 다룹니다.',
               'linux', '리눅스', 59, 0, '⏱️',
               [{"title": "chronyc(1)", "url": "https://chrony-project.org/doc/4.5/chronyc.html"}, {"title": "chrony.conf(5)", "url": "https://chrony-project.org/doc/4.5/chrony.conf.html"}, {"title": "timedatectl(1)", "url": "https://man7.org/linux/man-pages/man1/timedatectl.1.html"}], 994)
b.use_case = '"인증서가 아직 유효하지 않다", "Kerberos 로그인이 안 된다", "로그 시각이 앞뒤가 안 맞는다" 같은 신고에서 시계가 원인인지 chrony 상태로 확인하는 데 써요.'

b.nt('시계가 앞섰나 늦었나',
     '`/srv/lab/tracking.txt` 는 서버에서 `chronyc tracking` 을 실행한 결과입니다. 이 서버의 시계가 기준(NTP) 시각보다 **앞서 있으면 `fast`, 늦으면 `slow`** 를 `/tmp/dir.txt` 에, 그 차이를 **밀리초 정수**로 `/tmp/ms.txt` 에 적으세요(소수점 아래는 버림).',
     '지금 시계와 기준의 차이는 `System time` 줄에 초 단위로 나옵니다. `Frequency` 줄은 차이가 아니라 시계가 가는 빠르기입니다.',
     "cat /srv/lab/tracking.txt\ngrep '^System time' /srv/lab/tracking.txt\n" + DIR + " > /tmp/dir.txt\n" + MS + " > /tmp/ms.txt\ncat /tmp/dir.txt /tmp/ms.txt\n\n"
     "# chrony 는 이 차이를 조금씩 줄여 나간다(slew). Last offset 은 마지막으로 잰 차이, RMS offset 은 그 평균 크기, Leap status 가 Not synchronised 면 아직 기준을 못 잡은 것이다",
     TRK,
     [chk('두 값을 저장했다', '[ -s /tmp/dir.txt ] && [ -s /tmp/ms.txt ]'),
      chk('앞섬·늦음이 맞다', '[ ' + VAL('/tmp/dir.txt') + ' = "$(' + DIR + ')" ]'),
      chk('밀리초가 맞다', '[ ' + VAL('/tmp/ms.txt') + ' = "$(' + MS + ')" ]')])

# 2: sources. 다섯 서버 중 하나는 응답 없음(Reach 0), 하나는 거짓 시계(x)
SRC = (CLEAN + "; set -- $(printf 'ntp1\\nntp2\\nntp3\\nntp4\\nntp5\\n' | shuf); best=$1; dead=$2; liar=$3; "
       "{ echo 'MS Name/IP address         Stratum Poll Reach LastRx Last sample'; echo '==============================================================================='; "
       "for n in ntp1 ntp2 ntp3 ntp4 ntp5; do o=" + RAND(10, 400) + "; "
       "if [ $n = $best ]; then printf '^* %-27s 2   6   377    21   +%dus[+%dus] +/- 1830us\\n' $n.corp.example $o $o; "
       "elif [ $n = $dead ]; then printf '^? %-27s 0   8     0     -     +0ns[   +0ns] +/-    0ns\\n' $n.corp.example; "
       "elif [ $n = $liar ]; then printf '^x %-27s 2   6   377    40  +%dms[+%dms] +/- 2104us\\n' $n.corp.example $((o + 200)) $((o + 200)); "
       "else printf '^- %-27s 2   6   377    33   -%dus[-%dus] +/- 2240us\\n' $n.corp.example $o $o; fi; done; } > /srv/lab/sources.txt")
DEAD = "awk '$1 == \"^?\" && $5 == 0 {print $2}' /srv/lab/sources.txt"
LIAR = "awk '$1 == \"^x\" {print $2}' /srv/lab/sources.txt"
b.nt('응답 없는 서버와 거짓 시계',
     '`/srv/lab/sources.txt` 는 `chronyc sources` 의 결과입니다. 다섯 서버 중 **최근 응답이 한 번도 없는 서버**를 `/tmp/dead.txt` 에, **다른 서버들과 크게 어긋나 chrony 가 믿지 않기로 한 서버**를 `/tmp/liar.txt` 에 이름 그대로 적으세요.',
     '맨 앞 두 글자의 둘째 글자가 그 서버의 상태(* 사용 중, - 합산에서 제외, ? 연결 안 됨, x 거짓 시계 등)입니다. Reach 는 최근 8번 물어본 결과를 8진수로 적은 값입니다.',
     "cat /srv/lab/sources.txt\n" + DEAD + " > /tmp/dead.txt\n" + LIAR + " > /tmp/liar.txt\ncat /tmp/dead.txt /tmp/liar.txt\n\n"
     "# Reach 377(8진수) 은 2진수 11111111 로 최근 8번 모두 응답, 0 은 모두 무응답이다. 방화벽(UDP 123)·이름 풀이·서버 장애를 본다. x(falseticker)는 다수결에서 진 서버로, 서버가 셋 이상이어야 가려낼 수 있다. 그래서 하나가 응답하지 않아도 가려낼 수 있게 NTP 서버는 넷 이상 두는 것을 권한다",
     SRC,
     [chk('두 값을 저장했다', '[ -s /tmp/dead.txt ] && [ -s /tmp/liar.txt ]'),
      chk('응답 없는 서버가 맞다', '[ ' + VAL('/tmp/dead.txt') + ' = "$(' + DEAD + ')" ]'),
      chk('거짓 시계가 맞다', '[ ' + VAL('/tmp/liar.txt') + ' = "$(' + LIAR + ')" ]')])

# 3: ppm 으로 하루 오차
PPM = (CLEAN + "; p=" + RAND(8, 140) + "; f=" + RAND(0, 10) + "; printf 'Frequency       : %d.%d00 ppm fast\\n' $p $f > /srv/lab/freq.txt; "
       "printf '# 동기화를 끈 채 하루(86400초) 동안 두면 시계가 얼마나 틀어질까?\\n' >> /srv/lab/freq.txt")
DAY = "awk '/^Frequency/{printf \"%d\\n\", $3 * 86400 / 1000000}' /srv/lab/freq.txt"
b.nt('ppm 으로 하루 오차 계산',
     '`/srv/lab/freq.txt` 는 어떤 서버의 하드웨어 시계 빠르기입니다(chrony 가 잰 값). 이 서버를 **시간 동기화 없이 하루(86400초)** 두면 시계가 **몇 초** 틀어질지 계산해 정수(소수점 아래 버림)로 `/tmp/day.txt` 에 적으세요.',
     'ppm 은 백만분의 1 입니다. 1 ppm 이면 1초마다 백만분의 1초씩 어긋납니다.',
     "cat /srv/lab/freq.txt\n" + DAY + " > /tmp/day.txt\ncat /tmp/day.txt\n\n"
     "# 예: 35 ppm × 86400초 ÷ 1,000,000 ≈ 3초/일, 한 달이면 1.5분이다. 가상 머신은 호스트 부하에 따라 더 크게 흔들린다. Kerberos 의 기본 허용 차이가 5분이니 동기화가 끊기면 몇 주 만에 로그인이 막힐 수 있다",
     PPM,
     [chk('값을 저장했다', '[ -s /tmp/day.txt ]'),
      chk('하루 오차가 맞다', '[ ' + VAL('/tmp/day.txt') + ' = "$(' + DAY + ')" ]')])

b.choice('조금씩 맞추기와 한 번에 맞추기',
         '운영 중인 DB 서버의 시계가 기준보다 0.4초 앞서 있습니다. chrony 가 기본으로 이 차이를 다루는 방식과 그 이유로 알맞은 것은?',
         '시각이 갑자기 뒤로 가면, 시간 순서를 믿는 프로그램(로그·트랜잭션·타이머)에 무슨 일이 생길지 생각해 보세요.',
         ['시계를 조금 느리게 돌려 차이를 서서히 없앤다', '시계를 바로 0.4초 뒤로 돌려 한 번에 맞춘다', '차이가 1초를 넘을 때까지 그대로 둔다', '서비스를 멈춘 뒤 시계를 다시 맞춘다'], 0,
         '작은 차이는 시계를 아주 조금 빠르게·느리게 돌려 메우므로(slew) 시각이 거꾸로 가거나 건너뛰지 않습니다. 시각이 뒤로 점프하면(step) 같은 시각이 두 번 생겨 로그 순서·타이머·만료 계산이 꼬일 수 있습니다. 그래서 makestep 은 보통 부팅 직후 처음 몇 번처럼 큰 차이에만 쓰게 설정합니다.')

b.choice('시계가 5분 넘게 틀어진 서버',
         '서버 시계가 기준보다 7분 늦습니다. 가장 먼저 문제가 드러날 가능성이 큰 것은?',
         '시각을 근거로 "아직 유효하다·이미 지났다" 를 판단하는 인증 방식을 떠올려 보세요.',
         ['디스크 쓰기 속도와 파일 크기', '서버의 CPU 사용률 계산', 'Kerberos 로그인·인증서 검증', 'ping 왕복 시간 측정'], 2,
         'Kerberos 는 기본으로 5분 넘게 시각이 다르면 티켓을 거부합니다. TLS 는 인증서의 유효 기간(notBefore·notAfter)을 자기 시계로 판단하므로, 시계가 늦으면 방금 발급한 인증서가 "아직 유효하지 않음" 이 됩니다. TOTP 2단계 인증·로그 상관 분석도 영향을 받습니다.')

b.fill('시간대 바꾸기',
       '서버의 시간대를 서울로 바꾸는 명령입니다(시계 자체는 UTC 로 그대로 둡니다). 빈칸을 채우세요.',
       '`timedatectl` 의 하위 명령은 "무엇을 바꾸는지" 를 이름에 담습니다.',
       'timedatectl {0} Asia/Seoul', ['set-time', 'set-ntp', 'set-timezone', 'set-local-rtc'], [2],
       '`set-timezone` 은 /etc/localtime 링크를 바꿔 보이는 시각만 바꿉니다. `set-time` 은 시계 자체를 바꾸고(동기화 중이면 거부), `set-ntp` 는 동기화 켜기·끄기, `set-local-rtc` 는 하드웨어 시계를 지역 시각으로 둘지 정합니다(서버는 UTC 권장). 서버 시계는 UTC 로 두고 표시만 시간대로 바꾸는 것이 일반적입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# ppm 앞의 숫자를 읽는다. 1ppm 은 백만 초에 1초 틀어진다는 뜻이다
cat /srv/lab/freq.txt

''' + EX + '''# 그 숫자에 하루 86400초를 곱하고 백만으로 나눈다. 셸의 $(( )) 는 소수를 받지 못하므로 awk 로 계산하고, int 로 소수점 아래를 버린다
awk 'BEGIN {print int(62.700 * 86400 / 1000000)}' > /tmp/day.txt
cat /tmp/day.txt

# 작아 보여도 한 달이면 1분을 훌쩍 넘는다. Kerberos 는 시계가 5분 넘게 다르면 로그인을 거부한다''',
})

if __name__ == '__main__':
    preview(b)
