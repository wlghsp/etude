import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 923: 실시간 연결 심화 실습 (시스템 설계 단원 97, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 6번 행. 심화 실습: 스크립트의 판단을 고치고, 채점이 경우를 바꿔 가며 돌린다.
# Redis 6430 (Redis 6.0). 샌드박스 etude-linux: sh=dash, redis-server·shuf·GNU date 있음, jq 없음. 학습자는 root, 경로는 모두 절대 경로.
# 배포 때 연결 빼기는 HAProxy 대신 "부하 분산기가 새 연결을 보낼 서버 목록(Redis 집합)" 과 "연결에 다시 붙으라고 보내는 흉내 스크립트(kick.sh)" 로 만들었다.
#   HAProxy 로 하면 1111:4(관리 소켓으로 서버 하나 빼기)·1117:2(-sf 로 끊지 않고 서버 더하기)와 같은 도구·같은 상황이 되고, 실제 WebSocket 클라이언트가 이미지에 없다.
# 비교한 세트:
#  - 1111:4·1117:2: 1번은 빼는 명령이 아니라 "먼저 새 연결에서 빼고, 붙은 연결은 기한에 걸쳐 묶음으로 나눠 끊기" 의 순서와 속도다. 채점은 끊을 때마다 서버가 목록에 남아 있었는지와 끊은 시각을 본다.
#  - 1074:3·6(Stream 에서 마지막으로 받은 ID 뒤부터 읽기)·830:2·7(PUBLISH 로 다른 서버에 전달): 2번은 발행·구독으로 받은 메시지의 방 번호로 중복·빈 곳을 알아보고, 빈 번호만 기록(정렬 집합)에서 채우는 것이다.
#    Stream·PUBLISH 명령은 묻지 않는다. 기록에도 없는 번호(저장 전에 죽은 경우)는 건너뛴다.
#  - 1076:1·5(지수 백오프·상한·지터)·1112:1(429 에 바로 재시도): 3번의 지터·상한 계산은 주어진 대로 두고, "무엇을 실패로 세어 시도 횟수를 늘리고 언제 0 으로 되돌릴지"(끊긴 이유와 붙어 있던 시간)만 고친다.
#  - 922(첫 실습): 첫 재접속 창, 만료 키, 기기별 최댓값. 이 세트와 겹치지 않는다.
#  - 920:2(빼기 기한)·920:3(서버 쪽 새 연결 속도 제한)·921:5(새 연결 먼저 맺기): 판단 퀴즈다. 1번은 기한 안에서 끊는 속도와 빼는 순서를 스크립트로 한다.
# 새 각도: 1 새 연결에서 먼저 빼고 기한에 걸쳐 나눠 끊기 2 방 번호로 중복 버리고 빈 곳만 기록에서 채우기 3 끊긴 이유와 붙어 있던 시간으로 무엇을 실패로 셀지 정하기(배포로 옮기라는 끊김은 실패가 아님, 1차 리뷰 권고 3 으로 판단 거리 추가)
# 5번 빈칸(ZRANGEBYSCORE)은 같은 세트 2번 실습을 되짚는 복습 문항이다(새 개념을 더하지 않음).
# 채점은 연결 수·기한·방 이름·글 내용을 매번 바꾼다. 학습자가 고칠 수 있는 흉내 스크립트(kick.sh)는 채점이 원래 내용으로 다시 써 놓고 잰다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6430
R = f'redis-cli -p {P}'
START = (f"{R} ping >/dev/null 2>&1 || redis-server --port {P} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (START + f"rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(923, '실시간 연결 심화 실습: 한꺼번에 끊는 배포, 빠지고 겹치는 단체방 메시지, 붙자마자 끊겨도 처음부터인 재접속',
               '배포할 서버의 연결을 한꺼번에 끊고 나서야 새 연결에서 빼는 스크립트, 발행·구독으로 받은 메시지가 빠지거나 두 번 와도 그대로 붙이는 화면, 붙자마자 끊겨도 재시도 횟수를 처음으로 되돌리는 재접속을 직접 고칩니다. '
               '새 연결에서 먼저 빼고 기한에 걸쳐 나눠 끊고, 메시지 번호로 중복을 버리고 빈 곳만 기록에서 채우고, 서버가 감당하지 못한 끊김만 재시도 실패로 셉니다.',
               'linux', '시스템 설계', 97, 923, '📡',
               [{"title": "System Design Interview 12장: 채팅 시스템 설계 (Alex Xu)", "url": "https://bytebytego.com/"},
                {"title": "Redis Pub/Sub (전달 보장 없음)", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"},
                {"title": "Redis 명령: ZRANGEBYSCORE", "url": "https://redis.io/docs/latest/commands/zrangebyscore/"}], 923)
b.advanced = True
b.use_case = '배포 때 연결 빼기, 빠지거나 겹친 메시지 채우기, 재접속 재시도 횟수 다루기를 스크립트로 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 먼저 빼고 기한에 걸쳐 나눠 끊기
D1 = '/srv/lab/d1'
KICK1 = ("#!/bin/sh\n# 연결 하나에 \"다른 서버로 다시 붙으세요\" 를 보내고 끊는다(흉내). 사용: kick.sh 서버 연결ID\n"
         "# 끊은 시각(밀리초), 서버, 연결, 그 순간 서버가 새 연결 목록(lb:servers)에 남아 있었는지(1/0)를 kicked.log 에 남긴다. 이 파일은 고치지 마세요.\n"
         f"R=\"redis-cli -p {P}\"\n"
         f"echo \"$(date +%s%3N) $1 $2 $($R sismember lb:servers $1)\" >> {D1}/kicked.log\n"
         "$R srem conns:$1 $2 >/dev/null\n")
DRAIN1 = ("#!/bin/sh\n# 배포할 서버의 연결을 뺀다. 사용: drain.sh 서버 기한초\n"
          "# lb:servers = 부하 분산기가 새 연결을 보내는 서버 목록, conns:서버 = 그 서버에 붙은 연결 ID 들\n"
          f"D={D1}\n"
          f"R=\"redis-cli -p {P}\"\n"
          "for c in $($R smembers conns:$1); do\n"
          "  $D/kick.sh $1 $c\n"
          "done\n"
          "$R srem lb:servers $1 >/dev/null\n")
W1 = f'{D1}/drain.sh'

def fill1(n):
    # 서버 a·b·c 가 목록에 있고, a 에 연결 n 개, b 에 연결 5 개. kick.sh 를 원래 내용으로 되돌린다
    return (START + put(f'{D1}/kick.sh', KICK1) + f"; chmod +x {D1}/kick.sh; rm -f {D1}/kicked.log; k=$(date +%N); "
            f"{R} del lb:servers conns:a conns:b >/dev/null; {R} sadd lb:servers a b c >/dev/null; "
            f"for i in $(seq 1 {n}); do echo \"SADD conns:a c$i-$k\"; done | {R} >/dev/null; "
            f"for i in 1 2 3 4 5; do echo \"SADD conns:b b$i-$k\"; done | {R} >/dev/null; ")

def kicked1(n, size):
    # n 개를 한 번씩 끊었고, 모두 목록에서 뺀 뒤였고, b 와 목록의 b·c 는 그대로.
    # 앞 끊기와 150ms 넘게 떨어지면 새 묶음으로 본다. 묶음 수가 올림(n/size), 마지막 말고는 모두 size 개, 묶음 사이는 180~290ms(sleep 0.2 + 끊기 한 번).
    #   (2026-12-15 컨테이너에서 묶음 안 간격 9~18ms, 묶음 사이 211~217ms. sleep 0.3 이면 310ms 넘어 실패, 1차 리뷰 권고 4)
    L = f'{D1}/kicked.log'
    nb = -(-n // size)
    return (f'[ "$(wc -l < {L})" = {n} ] && [ "$(cut -d" " -f3 {L} | sort -u | wc -l)" = {n} ] && ! grep -vq " a c[0-9]*-$k 0$" {L} && '
            f'[ "$({R} scard conns:a)" = 0 ] && [ "$({R} scard conns:b)" = 5 ] && [ "$({R} smembers lb:servers | sort | tr "\\n" " ")" = "b c " ] && '
            f'awk -v nb={nb} -v sz={size} \'NR > 1 && $1 - p > 150 {{ if ($1 - p < 180 || $1 - p > 290) bad = 1; b++ }} NR == 1 {{ b = 1 }} {{ c[b]++; p = $1 }} '
            f'END {{ if (b != nb) exit 1; for (i = 1; i < b; i++) if (c[i] != sz) exit 1; exit bad }}\' {L}')

S1 = up('d1', [('drain.sh', DRAIN1), ('kick.sh', KICK1)], fill1(40).replace(START, ''))
b.nt('배포 때 연결을 한꺼번에 끊고 나서야 서버를 뺀다',
     f'`{W1}` 를 고쳐서 **먼저 그 서버를 새 연결 목록(`lb:servers`)에서 빼고, 붙은 연결은 기한 동안 0.2초 간격의 같은 크기 묶음으로 나눠 끊게** 하세요.\n\n'
     '- 묶음 크기 = 연결 수 ÷ (기한초 × 5), 나누어떨어지지 않으면 올립니다. 예: 연결 60개·기한 2초면 6개씩 10번, 연결 7개·기한 1초면 2개씩 4번입니다.\n'
     f'- 연결 하나는 `{D1}/kick.sh 서버 연결ID` 로 끊습니다(끊은 시각과 그때 목록에 남아 있었는지를 `kicked.log` 에 남깁니다). `kick.sh` 는 고치지 마세요.\n'
     f'- 지금 상태 확인: `{W1} a 2; cat {D1}/kicked.log | head -3` (40개를 같은 순간에, 아직 목록에 있는 채로(끝의 1) 끊습니다. 다시 해 보려면 이 문제를 다시 시작하세요)\n'
     '- 채점은 연결 수와 기한을 바꿔 돌리고, 묶음 수·묶음 크기·묶음 사이 간격(0.2초, 더 길거나 짧으면 실패)과 다른 서버의 연결·목록이 그대로인지 봅니다.',
     '`n=$($R scard conns:$1)` 로 연결 수를 세고 `size=$(( (n + $2 * 5 - 1) / ($2 * 5) ))` 로 묶음 크기를 정합니다. `srem` 을 반복문 앞으로 옮기고, 반복문 안에서 끊은 수를 세다가 `size` 의 배수가 될 때마다 `sleep 0.2` 합니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     f"D={D1}\n"
     f"R=\"redis-cli -p {P}\"\n"
     "$R srem lb:servers $1 >/dev/null\n"
     "n=$($R scard conns:$1); size=$(( (n + $2 * 5 - 1) / ($2 * 5) ))\n"
     "i=0\n"
     "for c in $($R smembers conns:$1); do\n"
     "  $D/kick.sh $1 $c; i=$((i + 1))\n"
     "  [ $((i % size)) = 0 ] && sleep 0.2\n"
     "done\n"
     "EOF\n"
     f"{W1} a 2; head -3 {D1}/kicked.log; tail -1 {D1}/kicked.log\n\n"
     "# 끊긴 연결은 곧 다시 붙는다. 그 서버가 아직 목록에 있으면 같은 서버로 돌아오니 먼저 빼고, 한꺼번에 끊으면 다른 서버로 몰리니 기한 안에서 나눠 끊는다",
     S1, [chk('60개를 0.2초 간격으로 6개씩 10번 끊고, 끊기 전에 목록에서 뺐다',
              fill1(60) + f'{W1} a 2 >/dev/null 2>&1; ' + kicked1(60, 6)),
          chk('7개·1초면 2개씩 4번(마지막 1개), 0.2초 간격으로 끊는다',
              fill1(7) + f'{W1} a 1 >/dev/null 2>&1; ' + kicked1(7, 2))])

# ---------------------------------------------------------------- 2 방 번호로 중복 버리고 빈 곳 채우기
D2 = '/srv/lab/d2'
ONMSG2 = ("#!/bin/sh\n# 이 서버가 SUBSCRIBE room:방 으로 받은 메시지마다 부른다. 사용: on_msg.sh 방 번호 글\n"
          "# 화면(screen.방)에 \"번호 글\" 을 한 줄씩 붙이고, 마지막으로 붙인 번호를 last.방 에 둔다.\n"
          "# 방의 모든 메시지는 정렬 집합 room:방:log 에 \"번호 글\" 로 저장돼 있다(점수 = 번호).\n"
          f"D={D2}\n"
          f"R=\"redis-cli -p {P}\"\n"
          "echo \"$2 $3\" >> $D/screen.$1\n"
          "echo $2 > $D/last.$1\n")
W2 = f'{D2}/on_msg.sh'

def room2(nums):
    # 방 하나의 기록에 nums 번호의 글을 저장한다(글은 매번 다르다)
    return (START + f"k=$(date +%N); m=r$k; rm -f {D2}/screen.$m {D2}/last.$m; "
            + f"for i in {' '.join(map(str, nums))}; do {R} zadd room:$m:log $i \"$i t$i-$k\" >/dev/null; done; ")

def deliver2(nums):
    return ''.join(f'{W2} $m {n} t{n}-$k >/dev/null 2>&1; ' for n in nums)

def screen2(nums):
    want = '\\n'.join(f'{n} t{n}-$k' for n in nums)
    return f'[ "$(cat {D2}/screen.$m 2>/dev/null)" = "$(printf "{want}")" ] && [ "$(cat {D2}/last.$m)" = {nums[-1]} ]'

S2 = up('d2', [('on_msg.sh', ONMSG2)])
b.nt('단체방 화면에 메시지가 빠지거나 두 번 붙는다',
     f'`{W2}` 를 고쳐서 **메시지 번호로 중복을 버리고, 빈 번호는 기록에서 채워** 화면에 번호 순서대로 한 번씩만 붙게 하세요. 발행·구독은 그 순간 구독 중인 서버에만 가서, 구독이 잠깐 끊긴 사이의 메시지는 오지 않고, 늦게 오거나 두 번 오기도 합니다.\n\n'
     '- 번호가 마지막으로 붙인 번호(`last.방`, 없으면 0) 이하면 아무것도 하지 않습니다.\n'
     '- 바로 다음 번호면 지금처럼 붙입니다. 그보다 크면 사이의 빈 번호들을 기록(`room:방:log`)에서 가져와 번호 순서대로 먼저 붙이고, 받은 메시지를 붙입니다. 기록에도 없는 번호는 건너뜁니다.\n'
     f'- 지금 상태 확인: `{R} zadd room:7:log 1 "1 hi" 2 "2 yo" 3 "3 ok" >/dev/null; for n in 1 3 1; do {W2} 7 $n x; done; cat {D2}/screen.7`\n'
     '- 채점은 처음 보는 방 이름과 글로, 번호를 빠뜨리고 섞고 겹쳐서 보내 봅니다.',
     '`ZRANGEBYSCORE 키 처음 끝` 은 점수가 처음~끝인 멤버를 점수 순서대로 한 줄에 하나씩 줍니다. 기록의 멤버가 이미 `번호 글` 모양이니 그대로 화면에 붙이면 됩니다. 빈 곳은 `last+1` 부터 `번호-1` 까지입니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     f"D={D2}\n"
     f"R=\"redis-cli -p {P}\"\n"
     "last=$(cat $D/last.$1 2>/dev/null || echo 0)\n"
     "[ \"$2\" -le \"$last\" ] && exit 0\n"
     "[ \"$2\" -gt $((last + 1)) ] && $R zrangebyscore room:$1:log $((last + 1)) $(($2 - 1)) >> $D/screen.$1\n"
     "echo \"$2 $3\" >> $D/screen.$1\n"
     "echo $2 > $D/last.$1\n"
     "EOF\n"
     f"rm -f {D2}/screen.7 {D2}/last.7; for n in 1 3 1; do {W2} 7 $n x; done; cat {D2}/screen.7\n\n"
     "# 발행·구독은 받는 쪽이 없던 순간의 메시지를 잃고, 받은 메시지도 겹치거나 늦게 온다. 방마다 늘어나는 번호가 있으면 받는 쪽이 중복과 빈 곳을 알아보고, 빈 곳만 저장된 기록에서 채운다",
     S2, [chk('빠진 번호는 기록에서 채우고, 늦게 오거나 두 번 온 것은 버린다',
              room2(range(1, 7)) + deliver2([1, 2, 5, 3, 4, 6, 6, 2]) + screen2(range(1, 7))),
          chk('기록에도 없는 번호는 건너뛰고 다음 번호를 이어 붙인다',
              room2([1, 2, 4, 5]) + deliver2([1, 4, 2, 5]) + screen2([1, 2, 4, 5])),
          chk('처음 받은 메시지가 중간 번호여도 앞의 것을 기록에서 채운다',
              room2(range(1, 12)) + deliver2([3, 11, 10]) + screen2(range(1, 12)))])

# ---------------------------------------------------------------- 3 재시도 횟수: 무엇을 실패로 셀까
D3 = '/srv/lab/d3'
NEXT3 = ("#!/bin/sh\n# 연결이 끊길 때마다 부른다. 다시 붙기 전에 기다릴 시간(밀리초)을 출력한다.\n"
         "# 사용: next_wait.sh 붙어있던초 이유\n"
         "#   이유: refused = 붙지도 못함(붙어있던초 0), moved = 서버가 배포로 \"다른 서버로 옮기세요\" 를 보내고 끊음, lost = 그 밖의 끊김(망·서버 쪽 사정, 이유를 모름)\n"
         f"D={D3}\n"
         "n=$(cat $D/attempt 2>/dev/null || echo 0)\n"
         "if [ \"$1\" -gt 0 ]; then n=0; else n=$((n + 1)); fi\n"
         "echo $n > $D/attempt\n"
         "# 기다릴 시간: 0 이상 min(30000, 500 x 2^n) 이하의 무작위 정수. 이 아래는 고치지 않아도 된다\n"
         "if [ $n -ge 6 ]; then cap=30000; else cap=$(( 500 * (1 << n) )); fi\n"
         "shuf -i 0-$cap -n 1\n")
W3 = f'{D3}/next_wait.sh'
S3 = up('d3', [('next_wait.sh', NEXT3)])

def runs3(n, pre, held, why, f):
    # attempt 를 pre 로 두고 held 초·이유 why 로 n 번 부른다(부를 때마다 pre 로 되돌린다)
    return f': > {f}; for i in $(seq 1 {n}); do echo {pre} > {D3}/attempt; {W3} {held} {why} >> {f} 2>/dev/null; done; '

def spread3(f, n, cap, lo):
    return (f'[ "$(wc -l < {f})" = {n} ] && ! grep -qvE "^[0-9]+$" {f} && [ "$(sort -n {f} | tail -1)" -le {cap} ] && [ "$(sort -n {f} | tail -1)" -ge {lo} ]')

def after3(pre, held, why):
    # attempt 를 pre 로 두고 한 번 부른 뒤의 attempt
    return f'$(echo {pre} > {D3}/attempt; {W3} {held} {why} >/dev/null 2>&1; cat {D3}/attempt)'

b.nt('붙자마자 끊기는데도 재접속이 늘 0.5초 안에 다시 온다',
     f'`{W3}` 를 고쳐서 **서버가 연결을 감당하지 못해 끊긴 경우만 실패로 보고 재시도 횟수(`{D3}/attempt`)를 1 늘리고, 그 밖에는 0 으로 되돌리게** 하세요. 기다릴 시간을 계산하는 아래쪽은 그대로 둡니다.\n\n'
     '- 지금 인증 서버가 넘쳐서, 접속 서버가 연결을 받자마자 1초 안에 끊고 있습니다. 지금 스크립트는 붙기만 하면 0 으로 되돌려, 모든 앱이 0~500ms 만에 다시 와서 몰림이 풀리지 않습니다.\n'
     '- 끊긴 이유는 두 번째 인자로 옵니다: `refused`(붙지도 못함, 붙어있던초 0), `moved`(서버가 배포로 "다른 서버로 옮기세요" 를 보내고 끊음, 1번 실습의 끊기), `lost`(그 밖의 끊김, 이유를 모름).\n'
     '- 이유를 모르는 `lost` 는 30초 이상 붙어 있었으면 서버가 잘 받아 준 것으로, 그보다 짧으면 감당하지 못한 것으로 봅니다. `refused`·`moved` 가 어느 쪽인지는 직접 판단하세요.\n'
     f'- 지금 상태 확인: `rm -f {D3}/attempt; for i in 1 2 3 4 5; do {W3} 1 lost; done; cat {D3}/attempt` (다섯 번 붙자마자 끊겼는데 횟수는 0)\n'
     '- 채점은 이유·붙어 있던 시간·지금 횟수를 바꿔 가며 여러 번 돌리고, 출력이 그 횟수의 상한 안에 퍼지는지 봅니다.',
     '이유마다 따로 다루는 편이 읽기 쉽습니다(`case "$2" in ... esac`). 붙어 있던 시간은 이유를 모를 때만 보면 됩니다. 서버가 멀쩡한데 스스로 끊은 경우가 어느 것인지 따져 보세요.',
     f"cat > {W3} <<'EOF'\n"
     "#!/bin/sh\n"
     f"D={D3}\n"
     "n=$(cat $D/attempt 2>/dev/null || echo 0)\n"
     "case \"$2\" in\n"
     "  moved) n=0 ;;\n"
     "  lost) if [ \"$1\" -ge 30 ]; then n=0; else n=$((n + 1)); fi ;;\n"
     "  *) n=$((n + 1)) ;;\n"
     "esac\n"
     "echo $n > $D/attempt\n"
     "if [ $n -ge 6 ]; then cap=30000; else cap=$(( 500 * (1 << n) )); fi\n"
     "shuf -i 0-$cap -n 1\n"
     "EOF\n"
     f"rm -f {D3}/attempt; for i in 1 2 3 4 5; do {W3} 1 lost; done; cat {D3}/attempt; {W3} 3 moved; cat {D3}/attempt\n\n"
     "# 연결을 받은 직후 끊기는 것은 붙지 못한 것과 같은 실패다. 붙기만 하면 처음으로 되돌리면 모든 앱이 짧은 대기로 계속 몰려든다. "
     "반대로 배포로 옮기라는 끊김(moved)은 서버가 멀쩡하다는 뜻이라, 몇 초만 붙어 있었어도 실패로 세면 배포 때마다 멀쩡한 앱이 긴 대기를 하게 된다. 옮겨 갈 서버의 몰림은 1번처럼 끊는 쪽이 나눠 끊어 막는다",
     S3, [chk('붙자마자 끊기기를 되풀이하면 횟수가 늘고 대기 상한도 커진다',
              f'rm -f {D3}/attempt; for i in 1 2 3 4 5; do {W3} 1 lost >/dev/null 2>&1; done; [ "$(cat {D3}/attempt)" = 5 ] && '
              f'{{ ' + runs3(120, 3, 2, 'lost', '/tmp/d3a') + f'true; }} && [ "$(cat {D3}/attempt)" = 4 ] && ' + spread3('/tmp/d3a', 120, 8000, 4000) + ' && [ "$(sort -u /tmp/d3a | wc -l)" -ge 80 ]'),
          chk('이유를 모르면 30초 이상은 처음으로, 29초는 실패로 센다',
              f'echo 5 > {D3}/attempt; o=$({W3} 30 lost 2>/dev/null); a1=$(cat {D3}/attempt); '
              f'[ "$a1" = 0 ] && [ "$o" -le 500 ] 2>/dev/null && [ "{after3(5, 29, "lost")}" = 6 ]'),
          chk('배포로 옮기라는 끊김은 짧게 붙어 있었어도 실패가 아니고, 붙지 못한 것은 실패다',
              f'echo 5 > {D3}/attempt; o=$({W3} 3 moved 2>/dev/null); a1=$(cat {D3}/attempt); '
              f'[ "$a1" = 0 ] && [ "$o" -le 500 ] 2>/dev/null && [ "{after3(4, 7200, "moved")}" = 0 ] && [ "{after3(5, 0, "refused")}" = 6 ] && [ "{after3(0, 0, "refused")}" = 1 ]'),
          chk('여러 번 실패해도 대기는 30초를 넘지 않고 넓게 퍼진다',
              runs3(120, 40, 0, 'refused', '/tmp/d3c') + f'[ "$(cat {D3}/attempt)" = 41 ] && ' + spread3('/tmp/d3c', 120, 30000, 20000)
              + ' && [ "$(sort -u /tmp/d3c | wc -l)" -ge 100 ]')])

# 4
b.choice('빈 번호가 기록에도 없어 화면이 기다리기만 한다',
         '2번 실습처럼 메시지 번호에 빈 곳이 보이면 기록에서 채웁니다. 같은 방의 번호는 여러 채팅 서버가 번갈아 받습니다. 그런데 채팅 서버 하나가 Redis 에서 번호를 받은(INCR) 직후 죽어 DB 에 저장하지 못한 일이 생겼고, 그 번호는 영영 기록에 없습니다. '
         '앱은 빈 번호가 채워질 때까지 뒤의 메시지를 보여 주지 않게 만들어져 있어, 그 방 사람들은 몇 분째 새 메시지를 못 봅니다. 새 메시지는 몇 초 넘게 멈추면 안 됩니다. 번호는 Redis 에서, 저장은 MariaDB 에서 해 둘을 한 트랜잭션으로 묶을 수 없습니다. 어떻게 바꿀까요?',
         '번호를 받은 뒤 저장에 실패하는 일을 막을 수 없다면 빈 번호를 어떻게 다뤄야 할까요?',
         ['기록에서 몇 초 안에 찾지 못한 빈 번호는 없는 것으로 보고 다음 번호를 보여 준다',
          '저장에 실패하면 Redis 에서 DECR 로 번호를 되돌려, 빈 번호가 생기지 않게 한다',
          '빈 번호가 채워질 때까지 기다리는 것은 그대로 두고, 기다리는 시간을 10분으로 묶는다',
          '번호를 서비스 전체에 하나인 카운터에서 받게 바꿔, 서버가 죽어도 번호가 이어지게 한다'], 0,
         '번호를 받은 뒤 저장 전에 죽는 일은 막을 수 없으니, 번호는 "빈 곳이 있을 수 있는 순서" 로 다룹니다. 잠깐 기다려도 기록에 없는 번호는 없는 것으로 보고 넘어가면 순서는 지키면서 화면이 멈추지 않습니다. '
         'DECR 로 되돌리는 것은 번호를 받은 쪽이 혼자일 때나 맞고, 그 사이 다른 서버가 다음 번호를 받았으면 같은 번호가 두 번 나옵니다. 기다림에 한도를 두는 것은 맞는 방향이지만 10분 한도는 몇 초 조건을 못 지키고 멈춤이 10분으로 줄 뿐입니다. 카운터를 하나로 모으는 것은 번호가 여러 곳에서 나와 겹칠 때 쓰는 길인데, 여기서는 하나로 모아도 번호를 받은 뒤 저장 전에 죽는 일은 그대로이고, 번호와 저장을 같은 DB 의 한 트랜잭션에서 할 수 있을 때에야 빈 곳이 사라집니다.')
# 5
b.fill('기록에서 빈 번호만 가져오기', '2번 실습처럼 마지막으로 붙인 번호가 2 이고 받은 메시지가 5 번이라, 기록 `room:42:log`(점수 = 번호)에서 3·4 번만 가져오려 합니다. 빈칸에 들어갈 명령을 고르세요.', '순위가 아니라 점수의 범위로 고르는 명령입니다.',
       f'{R} {{0}} room:42:log 3 4', ['ZRANGEBYSCORE', 'ZRANGE', 'ZCOUNT', 'ZREVRANGE'], [0],
       '`ZRANGEBYSCORE 키 3 4` 는 점수가 3 이상 4 이하인 멤버를 점수 순서대로 줍니다. 번호를 점수로 저장했으니 빈 번호만 정확히 가져옵니다. 기록에 3 번이 없으면 4 번만 나옵니다. '
       '`ZRANGE 키 3 4` 는 Redis 6.0 에서 점수가 아니라 순위(0 부터)로 고르므로 네 번째·다섯 번째 멤버가 나오고, `ZCOUNT` 는 그 범위의 개수만, `ZREVRANGE` 는 순위를 거꾸로 고릅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 먼저 새 연결을 받는 목록에서 뺀다. 그다음 0.2초마다 조금씩 끊는데, 한 번에 끊을 수(size)는 전체 연결 수를 (기한초 x 5)번으로 나눈 값이다
```edit /srv/lab/d1/drain.sh
 R="redis-cli -p 6430"
+$R srem lb:servers $1 >/dev/null
+n=$($R scard conns:$1); size=$(( (n + $2 * 5 - 1) / ($2 * 5) ))
+i=0
 for c in $($R smembers conns:$1); do
-  $D/kick.sh $1 $c
+  $D/kick.sh $1 $c; i=$((i + 1))
+  [ $((i % size)) = 0 ] && sleep 0.2
 done
-$R srem lb:servers $1 >/dev/null
```

/srv/lab/d1/drain.sh a 2; head -3 /srv/lab/d1/kicked.log; tail -1 /srv/lab/d1/kicked.log

# 끊긴 연결은 곧 다시 붙는다. 그 서버가 아직 목록에 있으면 같은 서버로 돌아오니 먼저 빼고, 한꺼번에 끊으면 다른 서버로 몰리니 기한 안에서 나눠 끊는다''',
    2: '''# 이미 붙인 번호면 버리고, 번호가 건너뛰었으면 빠진 것을 기록(room:방:log)에서 가져와 먼저 붙인다
```edit /srv/lab/d2/on_msg.sh
 R="redis-cli -p 6430"
+last=$(cat $D/last.$1 2>/dev/null || echo 0)
+[ "$2" -le "$last" ] && exit 0
+[ "$2" -gt $((last + 1)) ] && $R zrangebyscore room:$1:log $((last + 1)) $(($2 - 1)) >> $D/screen.$1
 echo "$2 $3" >> $D/screen.$1
```

redis-cli -p 6430 zadd room:7:log 1 "1 hi" 2 "2 yo" 3 "3 ok"; rm -f /srv/lab/d2/screen.7 /srv/lab/d2/last.7; for n in 1 3 1; do /srv/lab/d2/on_msg.sh 7 $n x; done; cat /srv/lab/d2/screen.7

# 발행·구독은 받는 쪽이 없던 순간의 메시지를 잃고, 받은 메시지도 겹치거나 늦게 온다. 방마다 늘어나는 번호가 있으면 받는 쪽이 중복과 빈 곳을 알아보고, 빈 곳만 저장된 기록에서 채운다''',
    3: '''# 끊긴 이유로 나눈다: 서버가 옮기라고 한 것(moved)은 0 으로, 이유를 모르는 끊김(lost)은 30초 이상 붙어 있었을 때만 0 으로 돌린다
```edit /srv/lab/d3/next_wait.sh
 n=$(cat $D/attempt 2>/dev/null || echo 0)
-if [ "$1" -gt 0 ]; then n=0; else n=$((n + 1)); fi
+case "$2" in
+  moved) n=0 ;;
+  lost) if [ "$1" -ge 30 ]; then n=0; else n=$((n + 1)); fi ;;
+  *) n=$((n + 1)) ;;
+esac
 echo $n > $D/attempt
-# 기다릴 시간: 0 이상 min(30000, 500 x 2^n) 이하의 무작위 정수. 이 아래는 고치지 않아도 된다
 if [ $n -ge 6 ]; then cap=30000; else cap=$(( 500 * (1 << n) )); fi
```

rm -f /srv/lab/d3/attempt; for i in 1 2 3 4 5; do /srv/lab/d3/next_wait.sh 1 lost; done; cat /srv/lab/d3/attempt; /srv/lab/d3/next_wait.sh 3 moved; cat /srv/lab/d3/attempt

# 연결을 받은 직후 끊기는 것은 붙지 못한 것과 같은 실패다. 붙기만 하면 처음으로 되돌리면 모든 앱이 짧은 대기로 계속 몰려든다. 반대로 배포로 옮기라는 끊김(moved)은 서버가 멀쩡하다는 뜻이라, 몇 초만 붙어 있었어도 실패로 세면 배포 때마다 멀쩡한 앱이 긴 대기를 하게 된다. 옮겨 갈 서버의 몰림은 1번처럼 끊는 쪽이 나눠 끊어 막는다'''
}, no_run=[1])

if __name__ == '__main__':
    preview(b)
