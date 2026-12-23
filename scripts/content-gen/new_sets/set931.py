import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 931: 시계와 순서 심화 실습 (시스템 설계 단원 99, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 8번 행. 심화 실습: 스크립트의 판단을 고치고, 채점이 경우를 바꿔 가며 돌린다.
# 샌드박스 사실: etude-linux(ubuntu 22.04) 는 sh=dash, redis-server 6.0(EVAL 됨), python3·jq 없음. 시계를 바꿀 수 없어 서버 시계는 스크립트로 흉내 낸다
#   (2번은 노드마다 offset 파일, 3번은 now 파일에 적힌 값이 이 API 서버의 "지금" 이다). redis-cli 는 표준 입력을 다 읽은 뒤 보내 한 연결에서 WATCH 뒤 계산을 끼울 수 없어,
#   1번의 조건부 쓰기는 EVAL(Lua) 로 한다.
# 비교한 세트:
#  - 637:5·11(DB version 열 낙관적 락: 충돌이면 conflict 출력): 1번은 Redis 에서 버전 조건부 쓰기를 하고, 거절되면 다시 읽어 다시 계산해 모든 변경을 살리는 것이 중심이다. 다른 서버(채점)도 잠금 없이 버전을 올리며 쓴다.
#  - 1080:2(Lua 로 캐시에 낮은 버전 넣지 않기)·871:2(이벤트번호로 옛 이벤트 버리기): "더 큰 번호만 받기" 다. 1번은 "읽은 버전과 같을 때만 쓰기(CAS)" 이고 거절 뒤 재시도다.
#  - 1051:5(DECR 로 초과 판매 막기)·915·83:10(MULTI): 한 명령으로 끝나는 원자적 연산이다. 1번은 계산이 앱 밖(tagger)에 있어 한 명령으로 못 하는 경우다(4번 퀴즈에서 둘을 고르는 조건을 다룬다).
#  - 928:6(램포트 번호로 원인을 말할 수 있나): 판단이다. 2번은 램포트 규칙을 스크립트로 만든다. 램포트 시계를 만드는 실습은 앞에 없다.
#  - 930:3(만료를 저장소의 남은 시간으로): 3번은 다른 서버가 찍은 시각(토큰의 발급·만료)을 받을 수밖에 없을 때 허용 오차를 두는 것과, 수명은 발급 서버의 값끼리 비교하는 것이다. 861(TTL 잠금)·566:1(인증서 만료 읽기)과 다르다.
# 새 각도: 1 시각 비교 대신 버전 조건부 쓰기와 재시도 2 램포트 시계 3 다른 서버 시각에 허용 오차, 수명은 같은 시계 값끼리
# 학습자는 root. 경로는 모두 절대 경로. 채점은 값·번호·시각을 매번 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6433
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

b = SetBuilder(931, '시계와 순서 심화 실습: 나중 시각이 이겨도 사라지는 태그, 시계가 다른 세 서비스의 로그 순서, 시계가 조금 빠른 인증 서버의 토큰',
               '여러 서버가 같은 문서를 읽고 고쳐 쓸 때 "나중 시각이 이긴다" 로는 막지 못하는 변경 손실, 시계가 서로 다른 서비스의 로그를 시각순으로 맞대면 받기가 보내기보다 앞서는 문제, '
               '다른 서버 시계로 찍힌 토큰 시각을 그대로 믿을 때 거절되는 새 토큰을 직접 겪습니다. 버전 조건부 쓰기와 재시도, 램포트 시계, 허용 오차를 둔 토큰 검사로 고칩니다.',
               'linux', '시스템 설계', 99, 931, '🔢',
               [{"title": "Designing Data-Intensive Applications 8장: 믿을 수 없는 시계, 9장: 순서 보장 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Lamport, Time, Clocks, and the Ordering of Events in a Distributed System", "url": "https://lamport.azurewebsites.net/pubs/time-clocks.pdf"},
                {"title": "Redis 명령: EVAL", "url": "https://redis.io/docs/latest/commands/eval/"},
                {"title": "RFC 7519 JSON Web Token: exp·nbf 의 시계 오차 허용", "url": "https://www.rfc-editor.org/rfc/rfc7519#section-4.1.4"}], 931)
b.advanced = True
b.use_case = '시각에 기대던 저장·로그 순서·토큰 검사를 버전 조건부 쓰기, 램포트 번호, 허용 오차로 고쳐 서버마다 다른 시계에도 맞게 만들 수 있어요.'

# ---------------------------------------------------------------- 1 버전 조건부 쓰기와 재시도
D1 = '/srv/lab/d1'
TAGGER1 = ("#!/bin/sh\n# 태그 규칙(바꾸지 마세요). 지금 목록에 새 태그를 더하고 중복을 없애 이름순으로 쉼표로 이어 낸다.\n"
           "# 실제 서비스에서는 이 계산이 앱 안의 긴 코드라 Redis 안에서 할 수 없다고 봅니다. 사용: tagger 지금목록 새태그\n"
           "sleep \"${TAG_DELAY:-0.1}\"\n"
           "printf '%s\\n' \"$1\" \"$2\" | tr ',' '\\n' | grep -v '^$' | sort -u | paste -sd, -\n")
LWW1 = ("-- 지금의 저장 규칙. ARGV[1] 쓴 시각(밀리초), ARGV[2] 새 태그 목록. 시각이 더 늦은 쓰기가 이기고, 쓸 때마다 ver 를 1 올린다.\n"
        "local cur = tonumber(redis.call('HGET', KEYS[1], 'ts') or '0')\n"
        "if tonumber(ARGV[1]) > cur then\n"
        "  redis.call('HSET', KEYS[1], 'tags', ARGV[2], 'ts', ARGV[1])\n"
        "  redis.call('HINCRBY', KEYS[1], 'ver', 1)\n"
        "  return 1\n"
        "end\n"
        "return 0\n")
ADD1 = ("#!/bin/sh\n# 문서 7 에 태그 하나를 붙인다. 여러 서버가 동시에 돌린다. 사용: addtag.sh 태그\n"
        f"R=\"{R}\"\n"
        "cur=$($R hget doc:7 tags)\n"
        f"new=$({D1}/tagger \"$cur\" \"$1\")\n"
        f"$R --eval {D1}/lww.lua doc:7 , \"$(date +%s%3N)\" \"$new\" >/dev/null\n")
S1 = up('d1', [('tagger', TAGGER1), ('lww.lua', LWW1), ('addtag.sh', ADD1)], f'{R} hset doc:7 tags base,core ver 1 ts 0 >/dev/null')
W1 = f'{D1}/addtag.sh'
RESET1 = (f'v0=$(( 1$(date +%N) % 90 + 10 )); k=$(( 1$(date +%N) % 9000 + 1000 )); {R} del doc:7 >/dev/null; '
          f'{R} hset doc:7 tags base,core ver $v0 ts 0 >/dev/null; ')
TAGS1 = f'"$({R} hget doc:7 tags)"'
VER1 = f'"$({R} hget doc:7 ver)"'
b.nt('동시에 붙인 태그 중 일부가 사라진다',
     f'`{W1}` 를 고쳐서 **읽은 `ver` 가 그대로일 때만 쓰고(`ver` 1 올림), 그 사이 누가 먼저 썼으면 다시 읽어 다시 붙이게** 하세요. 여러 서버가 동시에 돌려도 붙인 태그가 모두 남아야 합니다.\n\n'
     f'- 문서는 `doc:7` 해시입니다. `tags`(쉼표로 이은 목록), `ver`(쓸 때마다 1 오르는 번호), `ts`(지금 규칙이 쓰는 시각) 칸이 있습니다. Redis 는 `{R}` 입니다.\n'
     f'- 새 목록은 꼭 태그 규칙 `{D1}/tagger 지금목록 새태그` 로 만듭니다(바꾸지 마세요. `TAG_DELAY` 로 계산 시간을 바꿀 수 있습니다). 쓰는 데 잠금은 쓰지 않습니다. 다른 서버도 잠금 없이, 읽은 `ver` 가 그대로일 때만 `ver` 를 올리며 씁니다.\n'
     f'- 지금 상태 확인: `for t in x1 x2 x3 x4; do {W1} $t & done; wait; {R} hget doc:7 tags` (태그 넷 중 대부분이 없습니다. 시각이 늦은 쓰기가 이겨도, 모두 같은 옛 목록을 읽고 고쳤기 때문입니다)\n'
     '- 채점은 여러 개를 동시에 돌리거나, 읽은 뒤 쓰기 전에 다른 서버가 먼저 쓰게 한 뒤 `tags` 와 `ver` 를 봅니다.',
     '`redis-cli --eval 파일.lua 키 , 인자...` 나 `EVAL "스크립트" 1 키 인자...` 로 Lua 를 돌리면, 스크립트 안의 "지금 ver 가 읽은 값과 같은지 보고 같으면 쓰기" 가 한 번에 일어납니다. 쓰면 1, 아니면 0 을 돌려주게 하고, 0 이면 처음부터(읽기→tagger→쓰기) 다시 합니다. `HMGET doc:7 ver tags` 로 두 칸을 한 번에 읽으세요.',
     f"cat > {D1}/cas.lua <<'EOF'\n"
     "if redis.call('HGET', KEYS[1], 'ver') ~= ARGV[1] then return 0 end\n"
     "redis.call('HSET', KEYS[1], 'tags', ARGV[2], 'ver', tonumber(ARGV[1]) + 1)\n"
     "return 1\n"
     "EOF\n"
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{R}\"\n"
     "while :; do\n"
     "  out=$($R hmget doc:7 ver tags)\n"
     "  ver=$(echo \"$out\" | sed -n 1p); cur=$(echo \"$out\" | sed -n 2p)\n"
     f"  new=$({D1}/tagger \"$cur\" \"$1\")\n"
     f"  [ \"$($R --eval {D1}/cas.lua doc:7 , \"$ver\" \"$new\")\" = 1 ] && exit 0\n"
     "done\n"
     "EOF\n"
     f"for t in x1 x2 x3 x4; do {W1} $t & done; wait; {R} hget doc:7 tags\n\n"
     "# 시각을 비교해도 모두 같은 옛 값을 읽고 고쳤다면 하나만 남는다. 읽은 버전이 그대로일 때만 쓰고(조건부 쓰기), 거절되면 다시 읽어 다시 계산하면 모든 변경이 남는다",
     S1, [chk('동시에 붙인 태그 여섯 개가 모두 남는다',
              RESET1 + f'for i in 1 2 3 4 5 6; do {W1} t$k$i & done; wait; e=$(printf "%s\\n" base core t${{k}}1 t${{k}}2 t${{k}}3 t${{k}}4 t${{k}}5 t${{k}}6 | sort | paste -sd, -); '
              f'[ {TAGS1} = "$e" ] && [ {VER1} = "$((v0 + 6))" ]'),
          chk('읽은 뒤 다른 서버가 먼저 쓰면 다시 읽어 붙인다',
              RESET1 + f'TAG_DELAY=1.2 {W1} m$k & sleep 0.5; {R} hset doc:7 tags base,core,e$k ver $((v0 + 1)) >/dev/null; wait; '
              f'[ {TAGS1} = "base,core,e$k,m$k" ] && [ {VER1} = "$((v0 + 2))" ]'),
          chk('이미 있는 태그를 붙이면 목록이 그대로이고 새 태그는 이름순으로 들어간다',
              RESET1 + f'{W1} core; a={TAGS1}; {W1} a$k; [ "$a" = base,core ] && [ {TAGS1} = "a$k,base,core" ]')])

# ---------------------------------------------------------------- 2 램포트 시계
D2 = '/srv/lab/d2'
CLOCK2 = ("#!/bin/sh\n# 서비스가 도는 서버의 벽시계(밀리초). 사용: clock 이름. 서버마다 offset.이름 파일(밀리초)을 실제 시각에 더해 흉내 낸다.\n"
          f"echo $(( $(date +%s%3N) + $(cat {D2}/offset.$1) ))\n")
NODE2 = ("#!/bin/sh\n# 서비스 a·b·c 가 일을 하거나 메시지를 주고받을 때 로그를 남긴다. 로그 줄: 번호 이름 내용 (파일 /srv/lab/d2/log.이름)\n"
         "#   node.sh 이름 do 내용          자기 일\n"
         "#   node.sh 이름 send 내용        메시지를 보낸다. 메시지에 실을 번호를 출력한다\n"
         "#   node.sh 이름 recv 번호 내용   번호가 실린 메시지를 받는다\n"
         f"D={D2}\n"
         "me=$1; cmd=$2; shift 2\n"
         "n=$($D/clock $me)   # 지금은 이 서버의 시계를 번호로 쓴다\n"
         "case $cmd in\n"
         "  do)   echo \"$n $me $1\" >> $D/log.$me ;;\n"
         "  send) echo \"$n $me $1\" >> $D/log.$me; echo $n ;;\n"
         "  recv) echo \"$n $me $2\" >> $D/log.$me ;;\n"
         "esac\n")
S2 = up('d2', [('clock', CLOCK2), ('node.sh', NODE2)],
        f'echo 0 > {D2}/offset.a; echo -3000 > {D2}/offset.b; echo 2000 > {D2}/offset.c; for x in a b c; do echo 0 > {D2}/$x.n; : > {D2}/log.$x; done', redis=False)
W2 = f'{D2}/node.sh'
RESET2 = f'for x in a b c; do echo 0 > {D2}/$x.n; : > {D2}/log.$x; done; k=$(( 1$(date +%N) % 9000 + 1000 )); '
def log2(x, lines):
    return f'[ "$(cat {D2}/log.{x})" = "$(printf "%s\\n" {" ".join(chr(34) + l + chr(34) for l in lines)})" ]'
SCEN2 = (f'{W2} a do a1$k; {W2} a do a2$k; m1=$({W2} a send s1$k); {W2} b do b1$k; {W2} b recv "$m1" r1$k; m2=$({W2} b send s2$k); '
         f'{W2} c recv "$m2" r2$k; {W2} c do c1$k; m3=$({W2} c send s3$k); {W2} a recv "$m3" r3$k; ')
b.nt('받은 메시지가 보낸 메시지보다 앞선 시각으로 찍힌다',
     f'`{W2}` 를 고쳐서 **로그 번호를 서버 시계 대신 램포트 시계로** 매기게 하세요. 규칙은 이렇습니다.\n\n'
     f'- 서비스마다 지금 번호를 `{D2}/이름.n` 파일에 둡니다(처음 0).\n'
     '- `do`·`send`: 지금 번호에 1 을 더해 저장하고, 그 번호로 로그를 남깁니다. `send` 는 그 번호를 출력합니다(메시지에 실림).\n'
     '- `recv 번호 내용`: 지금 번호와 받은 번호 중 큰 값에 1 을 더해 저장하고, 그 번호로 로그를 남깁니다.\n'
     '- 로그 줄 형식(`번호 이름 내용`)과 사용법은 그대로입니다. 세 서비스는 한 번에 하나씩 차례로 불린다고 봅니다.\n\n'
     f'지금 상태 확인: `m=$({W2} a send 주문); {W2} b recv $m 재고차감; sort -n {D2}/log.a {D2}/log.b` (서버 `b` 의 시계가 3초 늦어 "재고차감" 이 "주문" 보다 앞에 섭니다). 채점은 `.n` 과 로그를 비우고 여러 서비스가 주고받은 뒤 번호를 봅니다.',
     '번호 파일은 `n=$(( $(cat $D/$me.n) + 1 ))` 처럼 읽어 더하고 `echo $n > $D/$me.n` 으로 저장합니다. 받을 때는 `[ "$1" -gt "$cur" ]` 로 둘 중 큰 값을 먼저 고른 뒤 1 을 더합니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     f"D={D2}\n"
     "me=$1; cmd=$2; shift 2\n"
     "cur=$(cat $D/$me.n)\n"
     "if [ \"$cmd\" = recv ] && [ \"$1\" -gt \"$cur\" ]; then cur=$1; fi\n"
     "n=$((cur + 1)); echo $n > $D/$me.n\n"
     "case $cmd in\n"
     "  do)   echo \"$n $me $1\" >> $D/log.$me ;;\n"
     "  send) echo \"$n $me $1\" >> $D/log.$me; echo $n ;;\n"
     "  recv) echo \"$n $me $2\" >> $D/log.$me ;;\n"
     "esac\n"
     "EOF\n"
     f"for x in a b c; do echo 0 > {D2}/$x.n; : > {D2}/log.$x; done\n"
     f"m=$({W2} a send 주문); {W2} b recv $m 재고차감; sort -n {D2}/log.a {D2}/log.b\n\n"
     "# 서버마다 시계가 달라 시각으로는 '받기' 가 '보내기' 보다 앞설 수 있다. 램포트 번호는 받을 때 보낸 번호보다 크게 맞춰, 원인이 결과보다 늘 작은 번호를 갖는다",
     S2, [chk('보내고 받은 뒤 서비스마다 로그 번호가 규칙대로다',
              RESET2 + SCEN2 + log2('a', ['1 a a1$k', '2 a a2$k', '3 a s1$k', '9 a r3$k']) + ' && '
              + log2('b', ['1 b b1$k', '4 b r1$k', '5 b s2$k']) + ' && ' + log2('c', ['6 c r2$k', '7 c c1$k', '8 c s3$k'])),
          chk('보낼 때 출력한 번호가 로그의 번호와 같다',
              RESET2 + f'{W2} a do x$k; m=$({W2} a send y$k); [ "$m" = 2 ] && [ "$(tail -1 {D2}/log.a)" = "2 a y$k" ]'),
          chk('자기 번호보다 작은 번호를 받으면 자기 번호에 1 을 더한다',
              RESET2 + f'for i in 1 2 3 4 5 6 7 8 9 10; do {W2} b do w$i; done; m=$({W2} a send p$k); {W2} b recv "$m" q$k; '
              f'[ "$m" = 1 ] && [ "$(tail -1 {D2}/log.b)" = "11 b q$k" ] && [ "$(cat {D2}/b.n)" = 11 ]'),
          chk('합친 로그를 번호순으로 놓으면 받기가 보내기 뒤에 온다',
              RESET2 + 'echo 9000 > ' + D2 + '/offset.a; echo -9000 > ' + D2 + '/offset.b; ' + SCEN2
              + f'o=$(sort -k1,1n {D2}/log.a {D2}/log.b {D2}/log.c | awk \'{{print $3}}\' | tr "\\n" " "); '
              f'echo "$o" | grep -q "s1$k .*r1$k .*s2$k .*r2$k .*s3$k .*r3$k"')])

# ---------------------------------------------------------------- 3 허용 오차와 수명
D3 = '/srv/lab/d3'
CLOCK3 = ("#!/bin/sh\n# 이 API 서버의 지금 시각(초). 연습에서는 now 파일 값으로 흉내 낸다.\n"
          f"cat {D3}/now\n")
VERIFY3 = ("#!/bin/sh\n# 인증 서버가 발급한 토큰을 이 API 서버에서 확인한다. 토큰: 사용자.발급시각.만료시각 (초, 인증 서버의 시계로 찍음)\n"
           "# 사용: verify.sh 토큰  -> \"ok 사용자\"(종료 0) 또는 \"reject 이유\"(종료 1)\n"
           f"now=$({D3}/clock)\n"
           "u=$(echo \"$1\" | cut -d. -f1); iat=$(echo \"$1\" | cut -d. -f2); exp=$(echo \"$1\" | cut -d. -f3)\n"
           "if [ \"$iat\" -gt \"$now\" ]; then echo \"reject future\"; exit 1; fi\n"
           "if [ \"$now\" -gt \"$exp\" ]; then echo \"reject expired\"; exit 1; fi\n"
           "echo \"ok $u\"\n")
S3 = up('d3', [('clock', CLOCK3), ('verify.sh', VERIFY3)], f'date +%s > {D3}/now', redis=False)
W3 = f'{D3}/verify.sh'
RESET3 = f'N=$(( $(date +%s) - 1$(date +%N) % 100000 )); echo $N > {D3}/now; u=u$(date +%N); '
def tok(iat, exp, want, code):
    return f'o=$({W3} "$u.$((N {iat})).$((N {exp}))"); c=$?; [ "$o" = "{want}" ] && [ $c = {code} ]'
b.nt('인증 서버 시계가 조금 빠르자 방금 받은 토큰이 거절된다',
     f'`{W3}` 를 고쳐서 **다른 서버 시계로 찍힌 시각에 60초의 허용 오차를 두고, 토큰 수명은 발급 서버의 두 시각끼리 비교하게** 하세요.\n\n'
     '- 인증 서버와 이 API 서버의 시계는 최대 60초까지 어긋날 수 있습니다(운영 기준). 토큰은 `사용자.발급시각.만료시각` 이고 두 시각은 인증 서버 시계로 찍힌 초입니다.\n'
     '- 규칙(위에서부터 차례로 보고 처음 걸린 것으로 끝냅니다):\n'
     '  1. 수명(만료시각 − 발급시각)이 600초를 넘으면 `reject lifetime`\n'
     '  2. 발급시각이 지금 + 60초보다 늦으면 `reject future`\n'
     '  3. 지금이 만료시각 + 60초보다 늦으면 `reject expired`\n'
     '  4. 그 밖에는 `ok 사용자`\n'
     '- 거절은 종료 코드 1, `ok` 는 0 입니다. 이 서버의 지금 시각은 `' + D3 + '/clock` 으로 읽습니다(연습에서는 `' + D3 + '/now` 파일 값).\n'
     f'- 지금 상태 확인: `n=$({D3}/clock); {W3} "kim.$((n + 30)).$((n + 630))"` (인증 서버 시계가 30초 빠를 뿐인 새 토큰이 `reject future` 입니다)\n'
     '- 채점은 지금 시각과 토큰을 바꿔 가며 경계(60초, 600초)를 봅니다.',
     '`[ "$iat" -gt $((now + 60)) ]` 처럼 허용 오차를 더한 값과 비교합니다. 수명은 `$((exp - iat))` 로 구하면 두 값 모두 인증 서버 시계라 이 서버 시계와 상관없습니다.',
     f"cat > {W3} <<'EOF'\n"
     "#!/bin/sh\n"
     f"now=$({D3}/clock)\n"
     "u=$(echo \"$1\" | cut -d. -f1); iat=$(echo \"$1\" | cut -d. -f2); exp=$(echo \"$1\" | cut -d. -f3)\n"
     "if [ $((exp - iat)) -gt 600 ]; then echo \"reject lifetime\"; exit 1; fi\n"
     "if [ \"$iat\" -gt $((now + 60)) ]; then echo \"reject future\"; exit 1; fi\n"
     "if [ \"$now\" -gt $((exp + 60)) ]; then echo \"reject expired\"; exit 1; fi\n"
     "echo \"ok $u\"\n"
     "EOF\n"
     f"n=$({D3}/clock); {W3} \"kim.$((n + 30)).$((n + 630))\"\n\n"
     "# 다른 서버가 찍은 시각을 내 시계와 견줄 때는 두 시계의 어긋남만큼 허용 오차를 둔다. 수명처럼 같은 서버가 찍은 두 시각끼리의 비교는 시계 차이와 상관없다",
     S3, [chk('시계가 60초까지 빠른 인증 서버의 새 토큰을 받는다',
              RESET3 + tok('+ 30', '+ 630', 'ok $u', 0) + ' && ' + tok('+ 60', '+ 660', 'ok $u', 0)),
          chk('발급 시각이 60초를 넘게 미래인 토큰은 거절한다',
              RESET3 + tok('+ 61', '+ 600', 'reject future', 1)),
          chk('만료 뒤 60초까지만 받아 준다',
              RESET3 + tok('- 660', '- 60', 'ok $u', 0) + ' && ' + tok('- 661', '- 61', 'reject expired', 1)),
          chk('수명이 600초를 넘는 토큰은 시계와 상관없이 거절한다',
              RESET3 + tok('+ 0', '+ 601', 'reject lifetime', 1) + ' && ' + tok('- 5000', '- 4399', 'reject lifetime', 1)
              + ' && ' + tok('- 100', '+ 500', 'ok $u', 0))])

# ---------------------------------------------------------------- 4 재시도가 몰릴 때
b.choice('조건부 쓰기 재시도가 몰려 태그 붙이기가 느려졌다',
         '1번처럼 태그를 버전 조건부 쓰기로 붙이게 했더니 태그는 사라지지 않습니다. 그런데 인기 문서 하나에 서버 50대가 동시에 태그를 붙이자 거절과 재시도가 쌓여, 태그 하나 붙이는 데 몇 초씩 걸립니다. '
         '태그 규칙을 다시 보니 "목록에 더하고 중복을 없앤다" 뿐이라 Redis 명령만으로도 할 수 있고, 목록의 이름순은 읽을 때 정렬해도 됩니다. 붙인 태그는 하나도 빠지면 안 됩니다. 어떻게 할까요?',
         '읽은 뒤 쓰기까지 사이에 남이 끼어들 틈이 있는 한 재시도는 생깁니다. 그 틈을 없앨 수 있을까요?',
         ['태그를 Redis 집합으로 바꿔 `SADD` 한 명령으로 더하게 한다',
          '거절되면 기다리지 않고 바로 다시 시도해, 재시도 사이의 빈 시간을 없앤다',
          '재시도를 한 번까지만 하고, 그래도 거절되면 그 태그는 붙이지 않고 끝낸다',
          '버전 조건을 빼고 쓴 시각이 늦은 쪽이 이기게 되돌려, 거절 자체를 없앤다'], 0,
         '조건부 쓰기는 "읽고 → 앱에서 계산하고 → 쓰기" 사이에 남이 끼어들면 거절하고 다시 하게 해, 같은 키에 쓰기가 몰릴수록 재시도가 늘어납니다. 계산이 저장소 명령 하나로 표현되면(집합에 더하기, 수 더하기) 읽고 고쳐 쓰기 자체가 없어져 거절도 재시도도 없습니다. '
         '바로 다시 시도하면 몰림이 더 심해져, 거절이 드물 때나 괜찮습니다(몰릴 때는 무작위로 조금씩 기다립니다). 한 번만 시도하고 버리는 것은 빠져도 되는 쓰기(추천 점수 갱신 같은)에서나 고를 길이고, 시각이 이기게 되돌리면 1번에서 본 것처럼 태그가 다시 사라집니다. 계산이 앱 안에서만 되는 경우에는 조건부 쓰기와 재시도(또는 한곳으로 줄 세우기)가 남는 답입니다.')

# ---------------------------------------------------------------- 5 빈칸
b.fill('Lua 스크립트를 Redis 안에서 한 번에 돌리는 명령',
       '1번처럼 "지금 ver 가 읽은 값과 같으면 쓰기" 를 Redis 안에서 끊기지 않고 한 번에 돌리려 합니다. 빈칸에 들어갈 명령을 고르세요.',
       '스크립트 본문과 키 수, 키, 인자를 차례로 받는 명령입니다.',
       f'{R} {{0}} "if redis.call(\'HGET\', KEYS[1], \'ver\') ~= ARGV[1] then return 0 end redis.call(\'HSET\', KEYS[1], \'tags\', ARGV[2], \'ver\', ARGV[1] + 1) return 1" 1 doc:7 12 base,core,new',
       ['EVAL', 'MULTI', 'WATCH', 'EXEC'], [0],
       '`EVAL 스크립트 키수 키... 인자...` 는 Lua 스크립트를 Redis 안에서 돌리고, 도는 동안 다른 명령이 끼어들지 않아 "확인하고 쓰기" 가 한 번에 일어납니다. 지금 `ver` 가 12 면 1, 아니면 0 을 돌려줍니다. '
       '`MULTI`·`EXEC` 은 명령 묶음의 시작과 끝이고 스크립트를 받지 않습니다. `WATCH 키` 는 키가 바뀌면 다음 `EXEC` 을 취소하게 해 같은 조건부 쓰기를 만들 수 있지만, 읽은 값을 보고 계산하는 동안 연결을 붙잡고 있어야 해 `redis-cli` 한 줄로는 쓰기 어렵습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 서버의 시계 대신 이 서비스가 세는 번호(이름.n 파일)를 쓴다. 받은 메시지의 번호가 더 크면 거기에 맞추고, 일마다 1 을 올린다
```edit /srv/lab/d2/node.sh
 me=$1; cmd=$2; shift 2
-n=$($D/clock $me)   # 지금은 이 서버의 시계를 번호로 쓴다
+cur=$(cat $D/$me.n)
+if [ "$cmd" = recv ] && [ "$1" -gt "$cur" ]; then cur=$1; fi
+n=$((cur + 1)); echo $n > $D/$me.n
 case $cmd in
```

for x in a b c; do echo 0 > /srv/lab/d2/$x.n; : > /srv/lab/d2/log.$x; done
m=$(/srv/lab/d2/node.sh a send 주문); /srv/lab/d2/node.sh b recv $m 재고차감; sort -n /srv/lab/d2/log.a /srv/lab/d2/log.b

# 서버마다 시계가 달라 시각으로는 '받기' 가 '보내기' 보다 앞설 수 있다. 램포트 번호는 받을 때 보낸 번호보다 크게 맞춰, 원인이 결과보다 늘 작은 번호를 갖는다''',
    3: '''# 발급 시각과 만료 시각을 볼 때 60초의 여유를 준다. 여유를 주는 대신 수명이 600초보다 긴 토큰은 거절한다
```edit /srv/lab/d3/verify.sh
 u=$(echo "$1" | cut -d. -f1); iat=$(echo "$1" | cut -d. -f2); exp=$(echo "$1" | cut -d. -f3)
-if [ "$iat" -gt "$now" ]; then echo "reject future"; exit 1; fi
-if [ "$now" -gt "$exp" ]; then echo "reject expired"; exit 1; fi
+if [ $((exp - iat)) -gt 600 ]; then echo "reject lifetime"; exit 1; fi
+if [ "$iat" -gt $((now + 60)) ]; then echo "reject future"; exit 1; fi
+if [ "$now" -gt $((exp + 60)) ]; then echo "reject expired"; exit 1; fi
 echo "ok $u"
```

n=$(/srv/lab/d3/clock); /srv/lab/d3/verify.sh "kim.$((n + 30)).$((n + 630))"

# 다른 서버가 찍은 시각을 내 시계와 견줄 때는 두 시계의 어긋남만큼 허용 오차를 둔다. 수명처럼 같은 서버가 찍은 두 시각끼리의 비교는 시계 차이와 상관없다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/d1/addtag.sh', runs=['for t in x1 x2 x3 x4; do /srv/lab/d1/addtag.sh $t & done; wait; redis-cli -p 6433 hget doc:7 tags'], hint="Lua 에서 해시의 한 칸은 `redis.call('HGET', KEYS[1], '칸이름')` 으로 읽고, 같은지는 `==` 로 봅니다. 셸에서 `[ 조건 ] && exit 0` 은 조건이 맞을 때만 끝냅니다. 끝나지 않으면 `while` 의 처음으로 돌아갑니다.", desc=[('시각이 늦은 쓰기가 이겨도, 모두 같은 옛 목록을 읽고 고쳤기 때문입니다', '모두 같은 옛 목록을 읽고 고친 뒤 서로 덮어썼기 때문입니다'), ('`ts`(지금 규칙이 쓰는 시각) 칸이', '`ts`(예전 규칙이 쓰던 시각, 이제 쓰지 않습니다) 칸이')], code=r'''
#!/bin/sh
# 문서 7 에 태그 하나를 붙인다. 여러 서버가 동시에 돌린다. 사용: addtag.sh 태그
R="redis-cli -p 6433"
# Redis 안에서 한 번에 도는 Lua. KEYS[1] = 문서, ARGV[1] = 내가 읽은 ver, ARGV[2] = 새 태그 목록
#[ 쓸 조건을 COND 에 Lua 로 적는다: KEYS[1] 의 ver 칸(HGET)이 ARGV[1] 과 같을 때
#> 읽은 뒤 아무도 쓰지 않았을 때만 쓴다. 비교와 쓰기가 Redis 안에서 한 번에 일어나 그 사이에 끼어들 수 없다
#| COND="true"
COND="redis.call('HGET', KEYS[1], 'ver') == ARGV[1]"
#]
LUA="if $COND then
  redis.call('HSET', KEYS[1], 'tags', ARGV[2], 'ver', tonumber(ARGV[1]) + 1)
  return 1
end
return 0"

while :; do
  out=$($R hmget doc:7 ver tags)                       # 첫 줄 ver, 둘째 줄 tags
  ver=$(echo "$out" | sed -n 1p); cur=$(echo "$out" | sed -n 2p)
  new=$(/srv/lab/d1/tagger "$cur" "$1")
  ok=$($R eval "$LUA" 1 doc:7 "$ver" "$new")           # 썼으면 1, 아니면 0
  #[ ok 가 1 일 때만 끝낸다. 0 이면 그대로 두어 처음(읽기)부터 다시 하게 한다
  #> 0 은 읽은 뒤에 다른 서버가 먼저 썼다는 뜻이다. 새 목록을 다시 읽어 거기에 붙인다
  #| exit 0
  [ "$ok" = 1 ] && exit 0
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
