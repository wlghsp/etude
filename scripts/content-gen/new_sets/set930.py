import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 930: 시계와 순서 첫 실습 (시스템 설계 단원 99, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 8번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 샌드박스 사실: etude-linux(ubuntu 22.04) 는 sh=dash, redis-server 6.0, python3·jq 없음, 시간대 데이터 없음. 컨테이너 안에서 시계를 바꿀 수 없어(faketime 도 없음)
#   서버의 벽시계를 `clock` 스크립트(실제 시각 + offset 파일)로 흉내 낸다. offset 을 바꾸면 NTP 가 시계를 한 번에 옮긴 것과 같다. /proc/uptime 은 이 흉내와 상관없이 흐르는 단조 시계다.
# Redis 6431 하나를 2·3번이 함께 쓴다.
# 비교한 세트:
#  - 928·929(같은 단원 퀴즈): 퀴즈는 이 실습의 답(단조 시계로 재기, 한곳의 번호, 저장소 시계로 만료)을 묻지 않는다. 928:1 은 로그 시각을 무엇으로 찍을지의 판단이다.
#  - 871:2(받는 쪽이 이벤트번호로 옛 이벤트 버리기)·1080:2(Lua 로 낮은 버전 거절): 번호 "비교" 를 만든다. 2번은 비교 스크립트(lww.lua)가 주어져 있고, 순서 값을 서버 시계 대신 한곳(INCR)에서 받게 바꾸는 것이 중심이다.
#  - 861·1051:1·8(TTL 잠금, 만료 있는 잠금): 잠금 만료 시간의 길이다. 3번은 만료 "시각" 을 앱 서버 시계로 계산해 넘기던 것을 저장소의 남은 시간으로 바꾸는 것이다.
#  - 920:6(단체방 순서를 서버 시각 대신 방별 번호로, 판단 퀴즈)·922:2·5(하트비트 키에 EX 로 만료 걸기): 2번은 같은 생각(시계 대신 한곳의 번호)을 LWW 저장에서 사라지는 값으로 손으로 겪는 실습이고, 느린 요청(번호를 먼저 받고 늦게 쓰기)까지 본다. 3번은 EX 를 쓰는 법이 아니라 만료 '시각' 을 누구의 시계로 정하느냐다.
#  - 1031:7(지난 시각을 시간으로)·994(chrony 읽기): 벽시계 계산이다. 1번은 경과 시간을 단조 시계로 재는 것이고 /proc/uptime 은 앞 세트에 없다(설명·힌트에서 소개).
# 새 각도: 1 경과 시간은 단조 시계로 2 쓰기 순서는 서버 시계가 아니라 한곳의 번호로 3 만료는 저장소 시계에 남은 시간으로 맡기기
# 학습자는 root. 경로는 모두 절대 경로.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6431
R = f'redis-cli -p {P}'

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def stop(port):
    return f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; i=0; while redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; "

def up(t, files, extra='', redis=True):
    D = f'/srv/lab/{t}'
    return ((stop(P) + start(P) if redis else '') + f"rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if not n.endswith('.lua')) + (('; ' + extra) if extra else ''))

b = SetBuilder(930, '시계와 순서 첫 실습: 시계가 되돌아가자 음수가 된 처리 시간, 시계가 늦은 서버의 사라진 저장, 곧바로 끝나는 세션',
               '서버 시계를 옮기는 흉내를 내며, 벽시계로 잰 처리 시간이 음수가 되는 것, 시계가 늦은 서버가 나중에 저장한 값이 버려지는 것, 앱 서버 시계로 계산한 만료 시각 때문에 세션이 곧바로 끝나는 것을 직접 겪습니다. '
               '경과 시간은 단조 시계로 재고, 저장 순서는 Redis 한곳의 번호로 매기고, 만료는 Redis 에 남은 시간으로 맡기게 고칩니다.',
               'linux', '시스템 설계', 99, 930, '⏱',
               [{"title": "Designing Data-Intensive Applications 8장: 믿을 수 없는 시계 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "proc(5): /proc/uptime", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "Redis 명령: INCR", "url": "https://redis.io/docs/latest/commands/incr/"},
                {"title": "Redis 명령: EXPIRE (만료 시각은 절대 시각으로 저장됨)", "url": "https://redis.io/docs/latest/commands/expire/"}], 930)
b.use_case = '서버 시계가 틀리거나 옮겨져도 처리 시간·저장 순서·세션 만료가 어긋나지 않게 스크립트를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 경과 시간은 단조 시계로
D1 = '/srv/lab/c1'
CLOCK1 = ("#!/bin/sh\n# 이 서버의 벽시계(밀리초). 연습 환경에서는 시계를 직접 옮길 수 없어, 실제 시각에 offset 파일(밀리초)을 더해 흉내 낸다.\n"
          "# offset 을 바꾸면 NTP 가 시계를 한 번에 옮긴 것과 같다.\n"
          f"echo $(( $(date +%s%3N) + $(cat {D1}/offset) ))\n")
TIMED1 = ("#!/bin/sh\n# 명령 하나를 돌리고 걸린 시간을 밀리초로 남긴다. 사용: timed.sh 명령 [인자...]\n"
          f"now() {{ {D1}/clock; }}\n"
          "s=$(now)\n"
          "\"$@\"\n"
          "e=$(now)\n"
          "echo \"elapsed_ms=$((e - s))\"\n")
S1 = up('c1', [('clock', CLOCK1), ('timed.sh', TIMED1)], f'echo 0 > {D1}/offset', redis=False)
W1 = f'{D1}/timed.sh'
RESET1 = f'echo 0 > {D1}/offset; '
def ms_between(cmd, lo, hi):
    return (RESET1 + f'o=$({cmd} | tail -1); n=${{o#elapsed_ms=}}; '
            f'[ "$o" = "elapsed_ms=$n" ] && [ "$n" -ge {lo} ] 2>/dev/null && [ "$n" -le {hi} ]')
b.nt('NTP 가 시계를 되돌리자 처리 시간이 음수로 찍혔다',
     f'`{W1}` 를 고쳐서 **경과 시간을 벽시계가 아니라 단조 시계(`/proc/uptime`)로 재게** 하세요. 출력 형식(`elapsed_ms=밀리초` 한 줄)과, 돌린 명령의 출력이 그대로 나오는 것은 지금과 같아야 합니다.\n\n'
     f'- 이 서버의 벽시계는 `{D1}/clock` 이 흉내 냅니다. `{D1}/offset`(밀리초)을 바꾸면 시계가 그만큼 옮겨진 것과 같습니다. 고친 스크립트는 `clock` 도 `date` 도 쓰지 않습니다.\n'
     f'- `/proc/uptime` 의 첫 칸은 부팅 뒤 흐른 초(소수 둘째 자리까지)이고, 벽시계를 옮겨도 뒤로 가거나 건너뛰지 않습니다. `cat /proc/uptime` 으로 보세요.\n'
     f'- 지금 상태 확인: `{W1} sh -c \'sleep 0.3; echo -3600000 > {D1}/offset; sleep 0.3\'; echo 0 > {D1}/offset` (0.6초 걸린 일이 `elapsed_ms=-3599...` 로 찍힙니다)\n'
     '- 채점은 평소, 재는 도중 시계가 1시간 뒤로 갈 때, 10분 앞으로 갈 때를 돌려 봅니다.',
     '`now()` 함수만 바꾸면 됩니다. `cut -d\' \' -f1 /proc/uptime` 은 첫 칸(예: `920.33`)을 내고, `tr -d .` 로 점을 지우면 100분의 1초 단위 정수가 됩니다. 밀리초로는 10 을 곱합니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     "now() { echo $(( $(cut -d' ' -f1 /proc/uptime | tr -d .) * 10 )); }\n"
     "s=$(now)\n"
     "\"$@\"\n"
     "e=$(now)\n"
     "echo \"elapsed_ms=$((e - s))\"\n"
     "EOF\n"
     f"{W1} sh -c 'sleep 0.3; echo -3600000 > {D1}/offset; sleep 0.3'; echo 0 > {D1}/offset\n\n"
     "# 벽시계는 NTP·사람이 옮길 수 있어 두 번 읽은 값의 차이가 경과 시간이 아니다. 걸린 시간·타임아웃은 뒤로 가지 않는 단조 시계로 잰다",
     S1, [chk('평소에 잰 시간이 맞다',
              ms_between(f'{W1} sleep 1.2', 1150, 1700)),
          chk('재는 도중 벽시계가 1시간 뒤로 가도 시간이 맞다',
              ms_between(f"{W1} sh -c 'sleep 0.4; echo -3600000 > {D1}/offset; sleep 0.5'", 850, 1400)),
          chk('재는 도중 벽시계가 10분 앞으로 가도 시간이 맞다',
              ms_between(f"{W1} sh -c 'sleep 0.3; echo 600000 > {D1}/offset; sleep 0.4'", 650, 1200)),
          chk('돌린 명령의 출력이 그대로 나온다',
              RESET1 + f'k=hi$(date +%N); o=$({W1} echo $k); [ "$(echo "$o" | sed -n 1p)" = "$k" ] && [ "$(echo "$o" | wc -l)" = 2 ]'),
          chk('고친 스크립트는 clock 과 date 를 쓰지 않고 /proc/uptime 을 읽는다',
              f'! grep -v "^[[:space:]]*#" {W1} | grep -qE "(^|[^[:alnum:]_])(date|clock)([^[:alnum:]_]|$)" && grep -v "^[[:space:]]*#" {W1} | grep -q "/proc/uptime"')])

# ---------------------------------------------------------------- 2 쓰기 순서는 한곳의 번호로
D2 = '/srv/lab/c2'
CLOCK2 = ("#!/bin/sh\n# 앱 서버의 벽시계(밀리초). 사용: clock 서버이름(a 또는 b). 서버마다 offset.이름 파일(밀리초)을 실제 시각에 더해 흉내 낸다.\n"
          f"echo $(( $(date +%s%3N) + $(cat {D2}/offset.$1) ))\n")
LWW2 = ("-- 프로필 저장 규칙(바꾸지 마세요). ARGV[1] 순서 값, ARGV[2] 새 값.\n"
        "-- 지금 저장된 순서 값(ord)보다 클 때만 쓴다. 순서 값이 더 큰 쓰기가 이긴다.\n"
        "local cur = tonumber(redis.call('HGET', KEYS[1], 'ord') or '-1')\n"
        "if tonumber(ARGV[1]) > cur then\n"
        "  redis.call('HSET', KEYS[1], 'ord', ARGV[1], 'val', ARGV[2])\n"
        "  return 1\n"
        "end\n"
        "return 0\n")
SAVE2 = ("#!/bin/sh\n# 앱 서버 a·b 가 프로필 값을 저장한다. 사용: save.sh 서버이름 값\n"
         f"R=\"{R}\"\n"
         f"ord=$({D2}/clock $1)\n"
         "[ -n \"$DELAY\" ] && sleep \"$DELAY\"   # 느린 요청 흉내(지우지 마세요)\n"
         f"$R --eval {D2}/lww.lua profile:1 , \"$ord\" \"$2\" >/dev/null\n")
S2 = up('c2', [('clock', CLOCK2), ('lww.lua', LWW2), ('save.sh', SAVE2)], f'echo 0 > {D2}/offset.a; echo -5000 > {D2}/offset.b; {R} set seq:profile 0 >/dev/null')
W2 = f'{D2}/save.sh'
def reset2(a, bb):
    return (f'echo {a} > {D2}/offset.a; echo {bb} > {D2}/offset.b; {R} del profile:1 >/dev/null; '
            f'base=$(( 1$(date +%N) % 9000 + 1000 )); {R} set seq:profile $base >/dev/null; ')
VAL2 = f'"$({R} hget profile:1 val)"'
b.nt('시계가 5초 늦은 서버가 나중에 저장한 값이 버려진다',
     f'`{W2}` 를 고쳐서 **순서 값(`ord`)을 앱 서버 시계 대신 Redis 의 `seq:profile` 을 `INCR` 해서 받게** 하세요. 저장 규칙(`{D2}/lww.lua`, 순서 값이 더 큰 쓰기만 남김)과 `DELAY` 줄은 그대로 둡니다.\n\n'
     f'- 앱 서버 `b` 의 시계는 `a` 보다 5초 늦습니다(`{D2}/offset.a`, `offset.b`, 밀리초). Redis 는 `{R}` 입니다.\n'
     f'- 지금 상태 확인: `{W2} a 첫값; sleep 1; {W2} b 나중값; {R} hget profile:1 val` (1초 뒤에 저장한 `나중값` 이 아니라 `첫값` 이 남습니다)\n'
     f'- `DELAY=1 {W2} ...` 은 순서 값을 받은 뒤 1초 늦게 쓰는 느린 요청입니다. 먼저 시작한 요청이 늦게 도착해도, 그 뒤에 시작한 저장을 덮으면 안 됩니다.\n'
     '- 채점은 시계가 늦은 서버, 빠른 서버, 느린 요청을 섞어 저장한 뒤 남은 값과 `seq:profile` 을 봅니다.',
     '`INCR 키` 는 키의 숫자를 1 올리고 올린 값을 돌려줍니다. 여러 서버가 동시에 불러도 같은 번호를 두 번 주지 않습니다. `ord=$(...)` 줄에서 `clock` 대신 `$R incr seq:profile` 을 부르세요.',
     f"sed -i 's#^ord=.*#ord=$($R incr seq:profile)#' {W2}\n"
     f"{W2} a 첫값; sleep 1; {W2} b 나중값; {R} hget profile:1 val\n\n"
     "# 서버마다 시계가 달라 '나중 시각이 이긴다' 는 시계가 늦은 서버의 나중 쓰기를 버린다. 순서는 각자의 시계가 아니라 한곳에서 하나씩 늘리는 번호로 매긴다",
     S2, [chk('시계가 늦은 서버가 나중에 저장한 값이 남는다',
              reset2(0, -5000) + f'v1=x$(date +%N); {W2} a $v1; v2=y$(date +%N); {W2} b $v2; [ {VAL2} = "$v2" ]'),
          chk('시계가 빠른 서버가 먼저 저장한 값이 나중 저장을 막지 않는다',
              reset2(0, 5000) + f'v1=x$(date +%N); {W2} b $v1; v2=y$(date +%N); {W2} a $v2; [ {VAL2} = "$v2" ]'),
          chk('먼저 시작해 늦게 도착한 저장이 나중에 시작한 저장을 덮지 않는다',
              reset2(0, 0) + f'v1=x$(date +%N); v2=y$(date +%N); DELAY=1 {W2} a $v1 & sleep 0.3; {W2} b $v2; wait; [ {VAL2} = "$v2" ]'),
          chk('순서 값은 seq:profile 에서 하나씩 받은 번호다',
              reset2(0, -5000) + f'{W2} a p$(date +%N); {W2} b q$(date +%N); [ "$({R} get seq:profile)" = "$((base + 2))" ] && [ "$({R} hget profile:1 ord)" = "$((base + 2))" ]')])

# ---------------------------------------------------------------- 3 만료는 저장소의 남은 시간으로
D3 = '/srv/lab/c3'
CLOCK3 = ("#!/bin/sh\n# 이 앱 서버의 벽시계(초). 실제 시각에 offset 파일(초)을 더해 흉내 낸다.\n"
          f"echo $(( $(date +%s) + $(cat {D3}/offset) ))\n")
LOGIN3 = ("#!/bin/sh\n# 로그인하면 세션을 만들고 토큰을 출력한다. 세션은 600초 뒤 사라져야 한다. 사용: login.sh 사용자\n"
          f"R=\"{R}\"\n"
          "tok=t$(date +%s%N)\n"
          f"exp=$(( $({D3}/clock) + 600 ))\n"
          "$R set sess:$tok \"$1\" >/dev/null\n"
          "$R expireat sess:$tok $exp >/dev/null\n"
          "echo $tok\n")
S3 = up('c3', [('clock', CLOCK3), ('login.sh', LOGIN3)], f'echo -900 > {D3}/offset')
W3 = f'{D3}/login.sh'
def ttl_ok(off):
    return (f'echo {off} > {D3}/offset; u=u$(date +%N); tok=$({W3} $u); t=$({R} ttl sess:$tok); '
            f'[ "$(echo "$tok" | wc -l)" = 1 ] && [ "$({R} get sess:$tok)" = "$u" ] && [ "$t" -ge 595 ] 2>/dev/null && [ "$t" -le 600 ]')
b.nt('시계가 15분 늦은 앱 서버에서 로그인하면 곧바로 로그아웃된다',
     f'`{W3}` 를 고쳐서 **세션이 Redis 의 시계로 600초 뒤에 사라지게** 하세요. 앱 서버 시계로 만료 "시각" 을 계산해 넘기지 말고, Redis 에 남은 시간을 넘깁니다. 출력(토큰 한 줄)은 그대로입니다.\n\n'
     f'- 이 앱 서버의 시계는 `{D3}/clock` 이 흉내 내고, 지금 15분(`{D3}/offset` 이 -900초) 늦습니다. Redis 는 `{R}` 입니다.\n'
     f'- 지금 상태 확인: `t=$({W3} kim); {R} exists sess:$t` (방금 만든 세션이 없어 `0` 입니다. `EXPIREAT` 에 이미 지난 시각을 주면 키가 바로 지워집니다)\n'
     '- 채점은 앱 서버 시계가 늦을 때와 빠를 때 로그인한 뒤 세션의 남은 시간(`TTL`)을 보고, Redis 가 받은 명령도 봅니다.',
     '`SET 키 값 EX 초` 는 값을 넣으면서 "지금부터 몇 초 뒤" 만료를 함께 겁니다. 그 "지금" 은 Redis 서버의 시계입니다. `set` 줄에 붙이고 `expireat` 줄은 지우세요.',
     f"sed -i -e '/expireat/d' -e '/^exp=/d' -e 's#^$R set sess:$tok \"$1\" >/dev/null#$R set sess:$tok \"$1\" ex 600 >/dev/null#' {W3}\n"
     f"t=$({W3} kim); {R} ttl sess:$t\n\n"
     "# 다른 서버의 시계로 계산한 만료 시각은 두 시계의 차이만큼 어긋난다. 만료를 판단하는 쪽(저장소)에 남은 시간을 넘기면 그 쪽 시계 하나로만 판단한다",
     S3, [chk('시계가 늦은 앱 서버에서 만든 세션이 600초 남는다',
              ttl_ok(-900)),
          chk('시계가 빠른 앱 서버에서 만든 세션도 600초 뒤 사라진다',
              ttl_ok(1200)),
          chk('Redis 에 만료 시각을 넘기는 명령을 쓰지 않는다',
              f'echo 300 > {D3}/offset; {R} config resetstat >/dev/null; {W3} lee >/dev/null; s=$({R} info commandstats); ! echo "$s" | grep -qE "^cmdstat_p?expireat:"')])

# ---------------------------------------------------------------- 4 저장소 시계도 옮겨지면
b.choice('세션 Redis 의 시계를 한 번에 1시간 앞으로 맞추면',
         '3번처럼 세션 만료를 Redis 에 남은 시간(`EX 600`)으로 맡겼습니다. 그런데 세션 Redis 서버의 시계가 실제보다 1시간 늦어 있던 것을 발견해, NTP 로 한 번에 1시간 앞으로 맞추려 합니다. 남은 시간이 600초인 세션은 어떻게 될까요?',
         'Redis 는 `EX 600` 을 받으면 무엇을 기억해 둘까요?',
         ['곧바로 만료된다. Redis 는 남은 시간을 자기 시계의 만료 시각으로 바꿔 둔다',
          '600초 동안 그대로 남는다. Redis 는 남은 시간을 따로 세므로 시계를 옮겨도 상관없다',
          '1시간 10분 동안 남는다. 시계를 옮긴 만큼 남은 시간이 늘어난다',
          'Redis 를 다시 시작할 때까지는 변화가 없고, 다시 시작한 뒤에 만료된다'], 0,
         'Redis 는 `EX`·`EXPIRE` 로 받은 남은 시간을 "자기 시계로 지금 + 600초" 라는 만료 시각으로 바꿔 기억하고, 자기 시계가 그 시각을 지나면 지웁니다. 시계를 1시간 앞으로 옮기면 남은 시간이 1시간보다 짧은 키는 모두 곧바로 만료됩니다. 만료를 한 시계에 맡겨도 그 시계가 크게 옮겨지면 영향을 받으니, 운영 중인 저장소의 시계는 조금씩 맞추거나(slew) 재로그인을 감수할 수 있는 때에 맞춥니다. '
         '남은 시간을 따로 세지 않으므로 그대로 남지 않고, 시계를 뒤로 옮길 때 오히려 남은 시간이 늘어납니다. 실행 중인 Redis 도 만료를 판단할 때마다 지금 시계를 보므로 다시 시작할 필요가 없습니다.')

# ---------------------------------------------------------------- 5 빈칸 (922:5 가 SET ... EX 빈칸을 묻으므로 겹치지 않게 /proc/uptime 을 묻는다)
b.fill('벽시계와 상관없이 흐르는 시간 읽기', '1번 실습처럼 시계를 옮겨도 뒤로 가거나 건너뛰지 않는, 부팅 뒤 흐른 초를 읽으려 합니다. 빈칸에 들어갈 파일 이름을 고르세요.', '첫 칸이 부팅 뒤 흐른 초, 둘째 칸이 CPU 들이 쉰 초를 합한 값인 파일입니다.',
       "cut -d' ' -f1 /proc/{0}", ['uptime', 'loadavg', 'stat', 'cmdline'], [0],
       '`/proc/uptime` 의 첫 칸은 부팅 뒤 흐른 초(예: `920.33`)라 NTP 나 사람이 벽시계를 옮겨도 영향을 받지 않아, 두 번 읽은 차이가 곧 경과 시간입니다. 대신 다시 켜면 0 부터 다시 세고 서버마다 시작점이 달라, 다른 서버의 값이나 다시 켜기 전의 값과는 견줄 수 없습니다. '
       '`/proc/loadavg` 는 평균 부하, `/proc/stat` 은 CPU 시간 같은 누적 통계, `/proc/cmdline` 은 부팅 때 커널에 준 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 벽시계 대신 뒤로 가지 않는 시계를 쓴다. /proc/uptime 의 첫 칸은 켜진 뒤 흐른 초(소수 둘째 자리)라, 점을 떼고 10 을 곱하면 밀리초다
```edit /srv/lab/c1/timed.sh
 # 명령 하나를 돌리고 걸린 시간을 밀리초로 남긴다. 사용: timed.sh 명령 [인자...]
-now() { /srv/lab/c1/clock; }
+now() { echo $(( $(cut -d' ' -f1 /proc/uptime | tr -d .) * 10 )); }
 s=$(now)
```

/srv/lab/c1/timed.sh sh -c 'sleep 0.3; echo -3600000 > /srv/lab/c1/offset; sleep 0.3'; echo 0 > /srv/lab/c1/offset

# 벽시계는 NTP·사람이 옮길 수 있어 두 번 읽은 값의 차이가 경과 시간이 아니다. 걸린 시간·타임아웃은 뒤로 가지 않는 단조 시계로 잰다''',
    2: '''# 서버의 시계 대신 Redis 가 하나씩 올려 주는 번호로 순서를 정한다
```edit /srv/lab/c2/save.sh
 R="redis-cli -p 6431"
-ord=$(/srv/lab/c2/clock $1)
+ord=$($R incr seq:profile)
 [ -n "$DELAY" ] && sleep "$DELAY"   # 느린 요청 흉내(지우지 마세요)
```

/srv/lab/c2/save.sh a 첫값; sleep 1; /srv/lab/c2/save.sh b 나중값; redis-cli -p 6431 hget profile:1 val

# 서버마다 시계가 달라 '나중 시각이 이긴다' 는 시계가 늦은 서버의 나중 쓰기를 버린다. 순서는 각자의 시계가 아니라 한곳에서 하나씩 늘리는 번호로 매긴다''',
    3: '''# 앱 서버의 시계로 끝나는 시각을 계산하지 말고, 남은 시간(ex 600)을 주어 Redis 가 재게 한다
```edit /srv/lab/c3/login.sh
 tok=t$(date +%s%N)
-exp=$(( $(/srv/lab/c3/clock) + 600 ))
-$R set sess:$tok "$1" >/dev/null
-$R expireat sess:$tok $exp >/dev/null
+$R set sess:$tok "$1" ex 600 >/dev/null
 echo $tok
```

t=$(/srv/lab/c3/login.sh kim); redis-cli -p 6431 ttl sess:$t

# 다른 서버의 시계로 계산한 만료 시각은 두 시계의 차이만큼 어긋난다. 만료를 판단하는 쪽(저장소)에 남은 시간을 넘기면 그 쪽 시계 하나로만 판단한다'''
})

if __name__ == '__main__':
    preview(b)
