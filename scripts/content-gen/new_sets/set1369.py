import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1369: 시스템 설계 단원 81(운영을 위한 설계) 쉬운 실습 — 퀴즈 789 바로 뒤에 둔다. 실습 4개 + 객관식 1 + 빈칸 1(emit 은 형식 3종 이상).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 789 의 주제 가운데 단원 안 실습(837·1075·1119)이 다루지 않은 것:
#   자동 생성 설정을 올리기 전 검사(789:6·7 "형식과 크기 상한"), 서버 한 대에만 먼저 올리기(789:7), 한 대에서 문제가 보이면 그 한 대만 이전 정상 설정으로
#   되돌리기(789:6·7 "이전 정상 설정 유지"), 서로 모두 연결하는 서버를 그룹으로 나눌 때의 서버당 스레드(789:10).
# 겹침 점검(2026-12-16): 분야(시스템 설계) 전체 실습 문제 제목 288개와 new_sets·migrations 를 haproxy -c, -sf, 카나리/canary, 설정, 되돌리, 스레드/threads 로 grep.
#   - 837(오류율·p95·남은 예산)·1075(소진 속도·일부에게 켜기·킬 스위치·원인 버전)·1119(span·디스크·끊긴 로그·깜빡이는 알림): 789:1~5 는 이미 실습이 있어 다루지 않는다.
#   - 1082:1·5(열 이름 바꾸기·지우려는 열을 쓰는 뷰 찾기): 789:8·9 는 이미 실습이 있어 다루지 않는다.
#   - 1117:3(세 서버 중 손으로 고친 설정 파일 찾아 맞추기): 어긋난 파일 찾기다. 여기는 생성된 설정을 검사·단계 반영·되돌리기다.
#   - 1223(미들웨어: 카나리 트래픽 몫·블루그린·롤링)·1225(드레인·무게·server-state): 새 버전 서버로 손님을 나누는 일이다. 여기는 같은 버전 서버들에 새 설정 파일을
#     한 대씩 올리는 일이고, HAProxy 는 "설정을 읽는 서버" 역할로만 쓴다.
#   - 1116(용량 어림)·1070(동시 처리·연결 수)·1077:2(DB 연결 풀 나누기): 모두 연결 구조의 서버당 스레드와 그룹 나누기는 없다.
# 샌드박스 linux(etude-linux: haproxy 2.4, curl, mawk, dash). python3 는 쓰지 않는다. 학습자는 root. 버전·매개변수·되돌릴 서버는 실행마다 무작위.
#   4번 setup 의 연결당 스레드는 20~30 이라 180대 한 그룹은 늘 OVER(1000 + 179×20 > 4096). 채점은 15~30 으로 넓혀 본다.
#   다시 읽지 않았는지는 PID 파일·살아 있음·좀비 아님(/proc/PID/stat 의 Z)으로 본다(PID 1 이 자식을 거두지 않는 컨테이너 대비).
#   기대값은 /srv/.lab* 에 남긴다(위협 모델 안, 1075 와 같음). HAProxy 는 pkill -x haproxy 로 끈다(-f 는 setup 셸 자신이 걸림).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body, files=()):
    s = "umask 022; pkill -x haproxy; sleep 0.3; rm -rf /srv/lab /srv/fleet /srv/gen /srv/.lab* /tmp/*.txt /tmp/.c1; mkdir -p /srv/lab"
    for path, x in files:
        s += '; ' + put(path, x)
    return s + '; ' + put('/srv/.lab_s.sh', 'set -e\numask 022\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"

def rnd(lo, span):
    return f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"

FRONT = ("global\n    maxconn 200\ndefaults\n    mode http\n    timeout connect 1s\n    timeout client 5s\n    timeout server 5s\n"
         "frontend web\n    bind 127.0.0.1:{port}\n    default_backend app\n")
UPCFG = ("global\n    maxconn 200\ndefaults\n    mode http\n    timeout connect 1s\n    timeout client 5s\n    timeout server 5s\n"
         "frontend pay\n    bind 127.0.0.1:9100\n    http-request return status 200 content-type text/plain string \"pay ok\"\n")

# 생성기 출력 흉내. $1 버전, $2 결제 서버 포트, $3 쿠폰 줄을 넣을지(1/0)
GEN = r'''gen() {
  printf '# 규칙 생성기 출력 %s - 손으로 고치지 마세요\nbackend app\n' "$1"
  printf '    http-request return status 200 content-type text/plain string "cfg=%s" if { path /cfgver }\n' "$1"
  [ "$3" = 1 ] && printf '    http-request return status 200 content-type text/plain string "coupon=on" if { path /coupon }\n'
  printf '    server pay1 127.0.0.1:%s\n    server pay2 127.0.0.1:%s\n' "$2" "$2"
}
'''

# 서버 세 대(s1~s3: 8101~8103)와 결제 서버(9100). 모두 OLD 설정으로 띄운다
FLEET = (GEN + f"old=v{rnd(100, 800)}\nnew=v$(( ${{old#v}} + 1 ))\n" + r'''mkdir -p /srv/fleet /srv/gen
''' + "cat > /srv/fleet/pay.cfg <<'EOF'\n" + UPCFG + "EOF\n" + r'''haproxy -D -f /srv/fleet/pay.cfg -p /srv/fleet/pay.pid
for n in 1 2 3; do
  mkdir -p /srv/fleet/s$n
  sed "s/{port}/810$n/" > /srv/fleet/s$n/front.cfg <<'EOF'
''' + FRONT + r'''EOF
  gen $old 9100 0 > /srv/fleet/s$n/app.cfg
  haproxy -D -f /srv/fleet/s$n/front.cfg -f /srv/fleet/s$n/app.cfg -p /srv/fleet/s$n/pid
done
for n in 1 2 3; do i=0; until curl -s -m1 127.0.0.1:810$n/cfgver | grep -q "cfg=$old"; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done; done
echo $old > /srv/.lab_old; echo $new > /srv/.lab_new
for n in 1 2 3; do cat /srv/fleet/s$n/pid > /srv/.lab_pid$n; done
''')

START = 'haproxy -D -f /srv/fleet/s1/front.cfg -f /srv/fleet/s1/app.cfg -p /srv/fleet/s1/pid -sf $(cat /srv/fleet/s1/pid)'

def serves(n, path, want, tries=50):
    # 다시 읽은 직후에는 옛 프로세스가 잠깐 연결을 더 받으니 기대한 응답이 올 때까지 최대 5초 본다
    return (f'{{ i=0; until [ "$(curl -s -m1 127.0.0.1:810{n}{path})" = "{want}" ]; do i=$((i+1)); [ $i -lt {tries} ] || break; sleep 0.1; done; '
            f'[ "$(curl -s -m1 127.0.0.1:810{n}{path})" = "{want}" ]; }}')

def untouched(n):
    return (f'[ "$(cat /srv/fleet/s{n}/pid 2>/dev/null)" = "$(cat /srv/.lab_pid{n})" ] && kill -0 $(cat /srv/.lab_pid{n}) 2>/dev/null && '
            f'[ "$(cut -d" " -f3 /proc/$(cat /srv/.lab_pid{n})/stat)" != Z ] && '
            f'grep -q "cfg=$(cat /srv/.lab_old)" /srv/fleet/s{n}/app.cfg && ' + serves(n, '/cfgver', 'cfg=$(cat /srv/.lab_old)', 10))

b = SetBuilder(1369, '조심해서 배포하기 실습: 올리기 전 설정 검사, 한 대에만 먼저 올리기, 그 한 대만 되돌리기, 그룹으로 나눈 서버의 스레드',
               '규칙 생성기가 만든 설정 파일을 서버에 올리는 과정을 HAProxy 세 대로 직접 해 봅니다. 문법만 보는 검사를 형식·크기·내용까지 보게 고치고, '
               '새 설정을 서버 한 대에만 먼저 올려 확인하고, 그 한 대에서 문제가 보이면 그 서버만 이전 정상 설정으로 되돌립니다. '
               '마지막으로 서로 모두 연결하는 서버를 그룹으로 나눌 때 서버당 스레드가 한도 안에 드는지 계산합니다.',
               'linux', '시스템 설계', 81, 0, '🛠️',
               [{"title": "HAProxy 2.4 Management Guide: Starting/Stopping (-c, -sf)", "url": "https://docs.haproxy.org/2.4/management.html"},
                {"title": "Google SRE Workbook: Canarying Releases", "url": "https://sre.google/workbook/canarying-releases/"},
                {"title": "Google SRE Workbook: Configuration Design and Best Practices", "url": "https://sre.google/workbook/configuration-design/"}], 1369)
b.use_case = '자동으로 만들어지는 설정을 검사하고 한 대씩 올렸다가 문제가 보이면 그 서버만 되돌려, 설정 하나가 서버 전체를 멈추지 않게 할 수 있어요.'

# ---------------------------------------------------------------- 1 올리기 전 검사
CHECK1 = ("#!/bin/sh\n# 생성기가 만든 설정 파일을 서버에 올려도 되는지 검사한다. 사용: sh check.sh 파일  → 올려도 되면 종료 코드 0\n"
          "haproxy -c -q -f /srv/lab/front.cfg -f \"$1\"\n")
S1 = setup(GEN + r'''gen v311 9100 0 > /srv/lab/ok.cfg
{ gen v312 9100 0 | grep -v "server pay"; } > /srv/lab/empty.cfg
''', [('/srv/lab/front.cfg', FRONT.replace('{port}', '8109')), ('/srv/lab/check.sh', CHECK1)])
# 채점용 파일: 바른 것 둘(server 2·5줄), 문법 오류, server 없음, server 한 줄, server 줄이 주석뿐, 크기 초과(바른 문법), 파일 없음
C1 = ('rm -rf /tmp/.c1; mkdir -p /tmp/.c1; v=v$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 800 + 100 )); '
      'H="backend app\\n    http-request return status 200 content-type text/plain string \\"cfg=$v\\" if { path /cfgver }\\n"; S="    server pay%d 127.0.0.1:9100\\n"; '
      'printf "$H$S$S" 1 2 > /tmp/.c1/good2; printf "$H$S$S$S$S$S" 1 2 3 4 5 > /tmp/.c1/good5; '
      'printf "$H    servr pay1 127.0.0.1:9100\\n$S" 2 > /tmp/.c1/syntax; printf "$H" > /tmp/.c1/noserver; printf "$H$S" 1 > /tmp/.c1/oneserver; '
      'printf "$H#$S#$S" 1 2 > /tmp/.c1/commented; '
      '{ printf "$H$S$S" 1 2; i=0; while [ $i -lt 400 ]; do echo "# rule $i ----------------------------------------------"; i=$((i+1)); done; } > /tmp/.c1/big; ')
def ok1(f): return f'sh /srv/lab/check.sh /tmp/.c1/{f} >/dev/null 2>&1'
def no1(f): return f'! sh /srv/lab/check.sh /tmp/.c1/{f} >/dev/null 2>&1'
b.nt('생성기가 만든 설정 파일을 서버에 올려도 되는지 검사하기',
     '규칙 생성기가 HAProxy 의 `backend` 설정 파일을 만들고, 배포 도구는 `sh /srv/lab/check.sh 파일` 이 **종료 코드 0** 일 때만 그 파일을 서버에 올립니다. '
     '지금 `check.sh` 는 문법만 봅니다(`haproxy -c` 는 설정을 검사만 하고 띄우지 않습니다. 이 파일에는 앞부분이 없어서 `-f /srv/lab/front.cfg` 와 함께 검사합니다). '
     '그런데 생성기가 서버 목록을 비운 파일 `/srv/lab/empty.cfg` 도 통과합니다. 이런 파일이 서버에 올라가면 모든 요청이 503 이 됩니다.\n\n'
     '`check.sh` 를 고쳐서 다음을 **모두** 만족할 때만 0 으로 끝나게 하세요.\n\n'
     '- 파일이 있고 `haproxy -c` 문법 검사를 통과한다(지금 검사는 그대로 둡니다)\n'
     '- 파일 크기가 **16384바이트 이하**다\n'
     '- 주석이 아닌 `server` 줄(줄 앞 공백 뒤에 `server` 로 시작)이 **2개 이상**이다\n\n'
     '지금 상태 확인: `sh /srv/lab/check.sh /srv/lab/ok.cfg; echo $?; sh /srv/lab/check.sh /srv/lab/empty.cfg; echo $?` (둘 다 0)\n\n'
     '채점은 여러 모양의 파일(바른 파일, 문법 오류, 서버 없음, 서버 한 줄, 주석 처리된 서버 줄, 너무 큰 파일, 없는 파일)을 만들어 넣어 봅니다.',
     '크기는 `wc -c < "$1"` 로, 서버 줄 수는 `grep -c` 로 셉니다. 다만 `grep -c server` 처럼 단어만 찾으면 `# server ...` 주석 줄도 세니, 줄 앞(공백 뒤)에서 시작하는 것만 세도록 패턴을 정하세요. '
     '검사 하나라도 실패하면 바로 `exit 1` 하고, 끝까지 오면 `exit 0` 합니다.',
     "cat > /srv/lab/check.sh <<'EOF'\n#!/bin/sh\nf=$1\n[ -f \"$f\" ] || exit 1\n"
     "haproxy -c -q -f /srv/lab/front.cfg -f \"$f\" || exit 1\n"
     "[ $(wc -c < \"$f\") -le 16384 ] || exit 1\n"
     "[ $(grep -cE '^[[:space:]]*server[[:space:]]' \"$f\") -ge 2 ] || exit 1\nexit 0\nEOF\n"
     "sh /srv/lab/check.sh /srv/lab/ok.cfg; echo $?      # 0\nsh /srv/lab/check.sh /srv/lab/empty.cfg; echo $?   # 1\n\n"
     "# 문법 검사는 '읽을 수 있는가' 만 본다. 서버가 하나도 없는 backend 도 문법상 맞다. 자동 생성 설정은 사람이 보지 않으니 '이 서비스에 말이 되는 값인가'(개수 하한, 크기 상한)를 함께 본다",
     S1,
     [chk('바른 파일은 통과한다', C1 + ok1('good2') + ' && ' + ok1('good5')),
      chk('문법 오류와 없는 파일은 막는다', C1 + no1('syntax') + ' && ' + no1('missing')),
      chk('서버 목록이 비거나 모자라면 막는다', C1 + no1('noserver') + ' && ' + no1('oneserver') + ' && ' + no1('commented')),
      chk('크기 상한을 넘으면 막는다', C1 + '[ $(wc -c < /tmp/.c1/big) -gt 16384 ] && ' + no1('big'))])

# ---------------------------------------------------------------- 2 한 대에만 먼저
S2 = setup(FLEET + 'gen $new 9100 1 > /srv/gen/app.cfg\nsha256sum < /srv/fleet/s1/app.cfg > /srv/.lab_oldsum\n')
b.nt('새 설정을 서버 한 대에만 먼저 올리기',
     '서버 세 대 `s1`·`s2`·`s3`(각각 `127.0.0.1:8101`~`8103`)가 같은 HAProxy 설정으로 돕니다. 서버마다 앞부분 `/srv/fleet/서버/front.cfg` 와 생성기 설정 `/srv/fleet/서버/app.cfg` 를 읽고, '
     '`/srv/fleet/서버/pid` 에 프로세스 번호가 있습니다. 생성기가 새 설정 `/srv/gen/app.cfg` 를 만들었고 검사는 통과했습니다.\n\n'
     '**`s1` 한 대에만** 새 설정을 올리세요.\n\n'
     '1. 지금 `s1` 의 설정을 `/srv/fleet/s1/good.cfg` 로 남깁니다(이전 정상 설정. 문제가 생기면 이것으로 되돌립니다).\n'
     '2. 새 설정을 `/srv/fleet/s1/app.cfg` 로 복사하고, `s1` 이 다시 읽게 합니다. 열린 연결을 끊지 않고 다시 읽는 명령은 이렇습니다.\n'
     f'   `{START}`\n'
     '   (`-sf 옛PID` 는 새 프로세스가 뜬 뒤 옛 프로세스에게 받던 요청을 마치고 끝나라고 알립니다.)\n'
     '3. `s1` 이 새 설정으로 정상인지 확인합니다: `curl -s 127.0.0.1:8101/cfgver`(설정 버전), `curl -s 127.0.0.1:8101/pay`(결제).\n\n'
     '`s2`·`s3` 는 다시 읽지도, 설정을 바꾸지도 마세요. 그 둘은 `s1` 을 지켜본 뒤에 올립니다.',
     '`cp` 로 지금 설정을 먼저 남기고 새 설정을 덮어씁니다. 다시 읽은 뒤 `cat /srv/fleet/s1/pid` 의 번호가 바뀌고, `/cfgver` 가 새 버전을 보여 주면 됩니다. '
     '세 서버를 비교하려면 `for p in 8101 8102 8103; do curl -s 127.0.0.1:$p/cfgver; echo; done`.',
     "cp /srv/fleet/s1/app.cfg /srv/fleet/s1/good.cfg\ncp /srv/gen/app.cfg /srv/fleet/s1/app.cfg\n"
     "haproxy -c -f /srv/fleet/s1/front.cfg -f /srv/fleet/s1/app.cfg\n"
     f"{START}\nsleep 1\n"
     "for p in 8101 8102 8103; do curl -s 127.0.0.1:$p/cfgver; echo; done\ncurl -s 127.0.0.1:8101/pay; echo\n\n"
     "# 문제가 있다면 한 대에서 먼저 드러나게 한다. 한 대의 오류율과 응답 시간이 정상일 때만 범위를 넓히고, 되돌릴 설정(good.cfg)은 전체가 안정될 때까지 지우지 않는다",
     S2,
     [chk('s1 이 새 설정으로 돌고 결제도 된다',
          'cmp -s /srv/gen/app.cfg /srv/fleet/s1/app.cfg && ' + serves(1, '/cfgver', 'cfg=$(cat /srv/.lab_new)') + ' && ' + serves(1, '/pay', 'pay ok', 10)),
      chk('s1 의 이전 정상 설정을 good.cfg 로 남겼다', '[ "$(sha256sum < /srv/fleet/s1/good.cfg 2>/dev/null)" = "$(cat /srv/.lab_oldsum)" ]'),
      chk('s2·s3 는 다시 읽지 않고 이전 설정 그대로다', untouched(2) + ' && ' + untouched(3))])

# ---------------------------------------------------------------- 3 그 한 대만 되돌리기
S3 = setup(FLEET + f"c={rnd(1, 3)}\n" + r'''for n in 1 2 3; do cp /srv/fleet/s$n/app.cfg /srv/fleet/s$n/good.cfg; done
gen $new 9101 1 > /srv/gen/app.cfg
cp /srv/gen/app.cfg /srv/fleet/s$c/app.cfg
haproxy -D -f /srv/fleet/s$c/front.cfg -f /srv/fleet/s$c/app.cfg -p /srv/fleet/s$c/pid -sf $(cat /srv/fleet/s$c/pid)
i=0; until curl -s -m1 127.0.0.1:810$c/cfgver | grep -q "cfg=$new"; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
sleep 0.3
echo $c > /srv/.lab_c; cat /srv/fleet/s$c/pid > /srv/.lab_pid$c
sha256sum < /srv/gen/app.cfg > /srv/.lab_badsum
''')
CAN = 'c=$(cat /srv/.lab_c); '
b.nt('한 대에 올린 새 설정에서 결제가 실패한다: 그 한 대만 되돌리기',
     '앞 문제처럼 서버 세 대 `s1`·`s2`·`s3`(`127.0.0.1:8101`~`8103`)가 돕니다. 10분 전 생성기의 새 설정 `/srv/gen/app.cfg` 를 **세 대 중 한 대에만** 올렸는데, 결제 오류 알림이 울립니다. '
     '서버마다 올리기 전 설정이 `/srv/fleet/서버/good.cfg` 로 남아 있습니다.\n\n'
     '1. 세 서버에 `/cfgver` 와 `/pay` 를 보내 보고 새 설정이 올라간 서버를 찾으세요(정상 결제 응답은 `pay ok`).\n'
     '2. 그 서버의 지금 설정을 원인 분석용으로 `/srv/fleet/그서버/bad.cfg` 로 남기세요.\n'
     '3. 그 서버를 `good.cfg` 로 되돌리고 다시 읽게 하세요(다시 읽는 명령은 앞 문제와 같고 경로의 서버 이름만 바뀝니다).\n\n'
     '새 설정을 고쳐서 살리지 말고 **이전 정상 설정으로** 되돌립니다. 나머지 두 서버는 다시 읽지 마세요.',
     '`for p in 8101 8102 8103; do echo "$p $(curl -s 127.0.0.1:$p/cfgver) $(curl -s 127.0.0.1:$p/pay | head -c 20)"; done` 로 한눈에 비교합니다. '
     '버전이 다른 한 대가 결제도 실패합니다. 되돌리기는 `cp` 두 번(지금 것 → bad.cfg, good.cfg → app.cfg)과 다시 읽기입니다.',
     "for p in 8101 8102 8103; do echo \"$p $(curl -s 127.0.0.1:$p/cfgver) $(curl -s 127.0.0.1:$p/pay | head -c 20)\"; done\n"
     "s=$(for n in 1 2 3; do curl -s 127.0.0.1:810$n/pay | grep -q 'pay ok' || echo s$n; done)   # 결제가 실패한 서버\necho $s\n"
     "cp /srv/fleet/$s/app.cfg /srv/fleet/$s/bad.cfg\ncp /srv/fleet/$s/good.cfg /srv/fleet/$s/app.cfg\n"
     "haproxy -D -f /srv/fleet/$s/front.cfg -f /srv/fleet/$s/app.cfg -p /srv/fleet/$s/pid -sf $(cat /srv/fleet/$s/pid)\nsleep 1\n"
     "diff /srv/fleet/$s/good.cfg /srv/fleet/$s/bad.cfg   # 결제 서버 포트가 9100 → 9101 로 바뀌어 있다\n"
     "for p in 8101 8102 8103; do echo \"$p $(curl -s 127.0.0.1:$p/cfgver) $(curl -s 127.0.0.1:$p/pay)\"; done\n\n"
     "# 한 대에서 문제가 보이면 넓히기를 멈추고 그 한 대를 이전 정상 설정으로 되돌린다. 원인 분석은 그다음이다. 고쳐서 살리기(fix forward)는 원인이 확실하고 빠를 때만 한다",
     S3,
     [chk('세 서버 모두 결제가 된다', serves(1, '/pay', 'pay ok') + ' && ' + serves(2, '/pay', 'pay ok') + ' && ' + serves(3, '/pay', 'pay ok')),
      chk('새 설정이 올라갔던 서버는 이전 정상 설정으로 돈다',
          CAN + 'cmp -s /srv/fleet/s$c/good.cfg /srv/fleet/s$c/app.cfg && grep -q "cfg=$(cat /srv/.lab_old)" /srv/fleet/s$c/app.cfg && '
          '{ i=0; until [ "$(curl -s -m1 127.0.0.1:810$c/cfgver)" = "cfg=$(cat /srv/.lab_old)" ]; do i=$((i+1)); [ $i -lt 50 ] || break; sleep 0.1; done; '
          '[ "$(curl -s -m1 127.0.0.1:810$c/cfgver)" = "cfg=$(cat /srv/.lab_old)" ]; }'),
      chk('그 서버의 새 설정을 bad.cfg 로 남겼다', CAN + '[ "$(sha256sum < /srv/fleet/s$c/bad.cfg 2>/dev/null)" = "$(cat /srv/.lab_badsum)" ]'),
      chk('나머지 두 서버는 다시 읽지 않았다',
          CAN + 'for n in 1 2 3; do [ $n = $c ] && continue; [ "$(cat /srv/fleet/s$n/pid)" = "$(cat /srv/.lab_pid$n)" ] && kill -0 $(cat /srv/.lab_pid$n) 2>/dev/null && [ "$(cut -d" " -f3 /proc/$(cat /srv/.lab_pid$n)/stat)" != Z ] || exit 1; done')])

# ---------------------------------------------------------------- 4 그룹으로 나눈 서버의 스레드
S4 = setup(f"base={rnd(1000, 401)}\nper={rnd(20, 11)}\n" + r'''printf 'base=%s\nper_conn=%s\nlimit=4096\n' $base $per > /srv/lab/params
cp /srv/lab/params /srv/.lab_params
i=1; while [ $i -le 180 ]; do printf 'srv%03d all\n' $i; i=$((i+1)); done > /srv/lab/plan-now.txt
''')
# 채점: 숨은 계획 파일과 매개변수로 threads.sh 를 돌려 기준 awk 와 비교한다(그동안 params 를 바꾸고 끝나면 되돌린다)
REF4 = ("awk -v base=$1 -v per=$2 -v lim=$3 '{c[$2]++} END{for(g in c){t=base+(c[g]-1)*per; printf \"%s %d %d %s\\n\", g, c[g], t, (t<=lim)?\"OK\":\"OVER\"}}' \"$4\" | sort")
T4 = ('T=/tmp/.t4; rm -rf $T; mkdir -p $T; cp /srv/lab/params $T/params.bak; r=0; '
      'for k in 1 2 3; do '
      '  b=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 400 + 1000 )); p=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 16 + 15 )); '
      '  printf "base=%s\\nper_conn=%s\\nlimit=4096\\n" $b $p > /srv/lab/params; '
      '  awk -v s=$(od -An -tu4 -N4 /dev/urandom | tr -d " ") \'BEGIN{srand(s); ng=2+int(rand()*4); n=0; for(g=1;g<=ng;g++){m=40+int(rand()*200); for(i=0;i<m;i++){n++; printf "web%04d grp-%c\\n", n, 96+ng-g+1}}}\' > $T/plan$k; '
      f'  set -- $b $p 4096 $T/plan$k; {REF4} > $T/want$k; '
      '  sh /srv/lab/threads.sh $T/plan$k 2>/dev/null | tr -s " \\t" "  " | sed "s/^ //; s/ $//" | grep . > $T/got$k; '
      '  cmp -s $T/want$k $T/got$k || r=1; '
      'done; cp $T/params.bak /srv/lab/params; [ $r = 0 ]')
P4 = ('set -- $(sed -n "s/^base=//p; s/^per_conn=//p; s/^limit=//p" /srv/.lab_params); '
      'mx=$(( ($3 - $1) / $2 + 1 )); need=$(( (300 + mx - 1) / mx )); F=/srv/lab/plan-300.txt; [ -f $F ] && ')
b.nt('서로 모두 연결하는 서버를 그룹으로 나누면 서버당 스레드는 몇 개일까',
     '서버들은 **같은 그룹 안의 다른 서버 모두**와 연결을 하나씩 맺고, 서버 한 대의 스레드는 `기본 + (같은 그룹 서버 수 - 1) × 연결당 스레드` 개입니다. '
     '값은 `/srv/lab/params` 에 있습니다(`base`, `per_conn`, `limit` = 호스트의 스레드 한도). 배치 계획은 한 줄에 `서버이름 그룹이름` 입니다. '
     '지금 계획 `/srv/lab/plan-now.txt` 는 180대가 모두 한 그룹입니다.\n\n'
     '1. 스크립트 `/srv/lab/threads.sh 계획파일` 을 만드세요. 그룹마다 한 줄씩 `그룹이름 서버수 서버당스레드 OK또는OVER` 를 **그룹 이름 순으로** 출력합니다'
     '(서버당 스레드가 `limit` 이하이면 `OK`). 값은 부를 때마다 `/srv/lab/params` 에서 읽습니다. 채점은 `sh /srv/lab/threads.sh` 로 다른 계획 파일과 다른 값을 넣어 돌려 봅니다.\n'
     '2. 서버 `srv001`~`srv300` 300대의 계획 `/srv/lab/plan-300.txt` 를 만드세요. 모든 그룹이 `OK` 이면서 **그룹 수는 가장 적게** 합니다(그룹 크기는 달라도 됩니다).',
     '1번은 `awk` 로 그룹별 서버 수를 센 뒤(`c[$2]++`) `END` 에서 공식을 계산하고 `sort` 로 정렬합니다. params 는 `. /srv/lab/params` 로 읽어 `awk -v` 로 넘깁니다. '
     '2번은 공식을 거꾸로 풀어 한 그룹에 들어갈 수 있는 최대 서버 수부터 구합니다: `기본 + (n - 1) × 연결당 ≤ 한도`.',
     "cat > /srv/lab/threads.sh <<'EOF'\n#!/bin/sh\n. /srv/lab/params\n"
     "awk -v base=$base -v per=$per_conn -v lim=$limit '{c[$2]++}\n"
     "  END {for (g in c) {t = base + (c[g] - 1) * per; printf \"%s %d %d %s\\n\", g, c[g], t, (t <= lim) ? \"OK\" : \"OVER\"}}' \"$1\" | sort\nEOF\n"
     "sh /srv/lab/threads.sh /srv/lab/plan-now.txt\n"
     ". /srv/lab/params; mx=$(( (limit - base) / per_conn + 1 )); echo \"한 그룹 최대 $mx 대\"\n"
     "i=1; while [ $i -le 300 ]; do printf 'srv%03d g%d\\n' $i $(( (i - 1) / mx + 1 )); i=$((i+1)); done > /srv/lab/plan-300.txt\n"
     "sh /srv/lab/threads.sh /srv/lab/plan-300.txt\n\n"
     "# 모두가 모두와 연결하면 서버당 비용이 서버 수에 비례해 늘어, 사양을 올려도 언젠가 한도에 닿는다. 그룹(셀)으로 끊으면 서버당 비용이 그룹 크기에서 멈춘다",
     S4,
     [chk('threads.sh 가 그룹마다 서버 수·스레드·판정을 맞게 낸다', T4),
      chk('300대 계획에 모든 서버가 한 번씩 들어 있다',
          'F=/srv/lab/plan-300.txt; [ -f $F ] && [ "$(awk \'NF\' $F | wc -l)" = 300 ] && [ "$(awk \'NF{print $1}\' $F | sort -u | wc -l)" = 300 ] && '
          '[ "$(awk \'NF{print $1}\' $F | sort | paste -sd" ")" = "$(i=1; while [ $i -le 300 ]; do printf "srv%03d\\n" $i; i=$((i+1)); done | paste -sd" ")" ]'),
      chk('모든 그룹이 한도 안이다', P4 + '[ -z "$(awk \'NF{c[$2]++} END{for(g in c) print c[g]}\' $F | awk -v mx=$mx \'$1>mx\')" ]'),
      chk('그룹 수가 가장 적다', P4 + '[ "$(awk \'NF{print $2}\' $F | sort -u | wc -l)" = "$need" ]')])

b.choice('한 대에 올린 새 설정, 오류율은 그대로인데 응답 시간이 두 배',
         '새 설정을 서버 한 대에 올리고 30분 지켜봤습니다. 그 서버의 오류율은 다른 서버와 같고, 느린 쪽 1% 응답 시간(p99)만 다른 서버의 두 배입니다. '
         '다음 단계는 한 지역 전체로 넓히는 것입니다. 어떻게 할까요?',
         '넓히는 조건이 무엇이었는지 떠올려 보세요.',
         ['넓히기를 멈추고 그 한 대를 이전 정상 설정으로 되돌려 원인을 찾는다',
          '오류가 늘지 않았으니 예정대로 한 지역 전체로 넓히고 계속해서 지켜본다',
          '한 대만으로는 판단하기 어려우니 나머지 서버 전체에도 올려서 비교한다',
          '느려진 서버가 헷갈리지 않게 이전 정상 설정 파일부터 먼저 정리해 둔다'], 0,
         '단계를 넓히는 조건은 오류율과 응답 시간이 **둘 다** 정상인 것입니다. 응답 시간이 두 배면 넓히는 순간 그 느림이 한 지역 전체로 번집니다. '
         '한 대에서 멈추고 되돌리면 피해는 그 한 대의 30분으로 끝납니다. 전체에 올려 비교하면 한 대씩 올리는 의미가 없어지고, 이전 정상 설정을 지우면 되돌릴 곳이 사라집니다.')

b.fill('받던 요청을 마치게 하며 HAProxy 다시 읽기',
       '새 설정으로 새 프로세스를 띄우되, 옛 프로세스는 **이미 받은 요청을 끝까지 처리한 뒤** 끝나게 하려 합니다. 빈칸을 고르세요.',
       '옛 프로세스에게 "마치고 끝나라" 와 "바로 끝나라" 중 무엇을 알리는지가 다릅니다.',
       'haproxy -D -f front.cfg -f app.cfg -p pid {0} $(cat pid)',
       ['-sf', '-st', '-c', '-q'], [0],
       '`-sf 옛PID` 는 새 프로세스가 듣기 시작한 뒤 옛 프로세스에게 "새 연결은 그만 받고 하던 것을 마치고 끝나라" 고 알립니다. '
       '`-st` 는 옛 프로세스를 바로 끝내 진행 중인 요청이 끊깁니다. `-c` 는 설정 검사만 하고 띄우지 않고, `-q` 는 출력을 줄이는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 문법 검사만으로는 빈 파일도 통과한다. 파일이 있는지, 크기가 16384바이트 이하인지, server 줄이 2개 이상인지도 본다
```edit /srv/lab/check.sh
 # 생성기가 만든 설정 파일을 서버에 올려도 되는지 검사한다. 사용: sh check.sh 파일  → 올려도 되면 종료 코드 0
-haproxy -c -q -f /srv/lab/front.cfg -f "$1"
+f=$1
+[ -f "$f" ] || exit 1
+haproxy -c -q -f /srv/lab/front.cfg -f "$f" || exit 1
+[ $(wc -c < "$f") -le 16384 ] || exit 1
+[ $(grep -cE '^[[:space:]]*server[[:space:]]' "$f") -ge 2 ] || exit 1
+exit 0
```

sh /srv/lab/check.sh /srv/lab/ok.cfg; echo $?      # 0
sh /srv/lab/check.sh /srv/lab/empty.cfg; echo $?   # 1

# 문법 검사는 '읽을 수 있는가' 만 본다. 서버가 하나도 없는 backend 도 문법상 맞다. 자동 생성 설정은 사람이 보지 않으니 '이 서비스에 말이 되는 값인가'(개수 하한, 크기 상한)를 함께 본다''',
    3: EX + '''for p in 8101 8102 8103; do echo "$p $(curl -s 127.0.0.1:$p/cfgver) $(curl -s 127.0.0.1:$p/pay | head -c 20)"; done

# 버전이 다르고 결제도 실패하는 서버는 s1 이다. 지금 설정을 남기고 이전 설정으로 되돌린다
cp /srv/fleet/s1/app.cfg /srv/fleet/s1/bad.cfg
cp /srv/fleet/s1/good.cfg /srv/fleet/s1/app.cfg
haproxy -D -f /srv/fleet/s1/front.cfg -f /srv/fleet/s1/app.cfg -p /srv/fleet/s1/pid -sf $(cat /srv/fleet/s1/pid)
sleep 1
diff /srv/fleet/s1/good.cfg /srv/fleet/s1/bad.cfg   # 결제 서버 포트가 9100 → 9101 로 바뀌어 있다
for p in 8101 8102 8103; do echo "$p $(curl -s 127.0.0.1:$p/cfgver) $(curl -s 127.0.0.1:$p/pay)"; done

# 한 대에서 문제가 보이면 넓히기를 멈추고 그 한 대를 이전 정상 설정으로 되돌린다. 원인 분석은 그다음이다. 고쳐서 살리기(fix forward)는 원인이 확실하고 빠를 때만 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/threads.sh', runs=['sh /srv/lab/threads.sh /srv/lab/plan-now.txt', ". /srv/lab/params; mx=$(( (limit - base) / per_conn + 1 )); for i in $(seq 1 300); do printf 'srv%03d g%d\\n' $i $(( (i - 1) / mx + 1 )); done > /srv/lab/plan-300.txt"], desc=[('스크립트 `/srv/lab/threads.sh 계획파일` 을 만드세요.', '스크립트 `/srv/lab/threads.sh 계획파일` 을 완성하세요.')], show="sh /srv/lab/threads.sh /srv/lab/plan-now.txt      # 180대를 한 그룹에 두면 OVER\n. /srv/lab/params; echo $base $per_conn $limit\n# 기본 + (n - 1) x 연결당 <= 한도 를 n 으로 풀면 한 그룹에 둘 수 있는 서버 수가 나온다\nmx=$(( (limit - base) / per_conn + 1 )); echo $mx\n# 앞에서부터 mx 대씩 g1, g2, ... 에 넣는다\nfor i in $(seq 1 300); do printf 'srv%03d g%d\\n' $i $(( (i - 1) / mx + 1 )); done > /srv/lab/plan-300.txt\nsh /srv/lab/threads.sh /srv/lab/plan-300.txt      # 모두 OK", buttons=['sh /srv/lab/threads.sh /srv/lab/plan-now.txt'], hint="awk 의 배열로 세는 모양은 `c[이름]++` 입니다. 2번은 공식을 거꾸로 풀어 한 그룹에 들어갈 수 있는 최대 서버 수부터 구합니다: `기본 + (n - 1) × 연결당 ≤ 한도`. 계획 파일은 `for i in $(seq 1 300)` 과 `printf 'srv%03d g%d\\n' 번호 그룹번호` 로 만들 수 있습니다.", code=r'''
#!/bin/sh
# 사용: sh threads.sh 계획파일   (계획 한 줄: 서버이름 그룹이름)
. /srv/lab/params            # base, per_conn, limit 을 읽는다
awk -v base=$base -v per=$per_conn -v lim=$limit '
  {
    #[ 그룹 이름은 둘째 칸이다. 배열 c 에 그룹마다 서버 수를 센다
    c[$2]++
    #]
  }
  END {
    for (g in c) {
      #[ 서버당 스레드 t = 기본(base) + (이 그룹의 서버 수 - 1) x 연결당(per)
      #| t = 0
      t = base + (c[g] - 1) * per
      #]
      print g, c[g], t, (t <= lim ? "OK" : "OVER")
    }
  }' "$1" | sort
'''),
})

if __name__ == '__main__':
    preview(b)
