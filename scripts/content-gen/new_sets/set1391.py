import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1391: 시스템 설계 단원 97(실시간 연결) 쉬운 실습 3 — 퀴즈 921 뒤, 1364(실습 2) 바로 뒤(923 심화 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯"(시스템 설계 실습 비율 37.3%, 다른 비공개 분야 대부분 47% 이상),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 920·921 에서 퀴즈로만 고른 판단 넷을 손으로 한다:
#   920:6·8(서버 시계 대신 방 번호, 번호 → 저장 → 알림 순서), 921:2(친구 모두에게 보내지 말고 보이는 친구만), 921:5(새 연결을 먼저 맺고 옛 연결 닫기),
#   920:5(한 기기에서 읽은 위치를 켜져 있는 다른 기기에 실시간으로).
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep:
#   INCR·seq·순번·시계·presence·접속 상태·보이는 친구·SORT·ALPHA·새 연결을 먼저·옮기세요·make-before·안 읽음·unread·읽은 위치·Last-Event-ID·SSE):
#   922(재접속 지터·online 키 TTL·기기 중 가장 앞선 위치로 안 읽은 수), 1364(방 채널 구독·마지막 접속 묶어 쓰기·읽음 n명·timeout tunnel),
#   923(나눠 끊는 배포·번호로 중복과 빈 번호 채우기·재접속 횟수), 1666:6·8(서비스 간 통신: 빠진 순번 다시 받기·TTL 하트비트 접속 상태),
#   1652·1658(SSE·롱 폴링·Last-Event-ID 이어 받기 — 그래서 SSE 는 다루지 않음), 1117:2(HAProxy 에 서버 더하기), 1074:3(Stream 마지막 ID 다음).
#   겹치지 않게:
#   1 번호를 "만드는" 쪽(INCR → ZADD → PUBLISH 순서). 923:2·1666:6 은 받는 쪽이 번호로 중복·빈 곳을 처리한다. 1058:3 의 INCR 은 짧은 코드 발급이다.
#   2 접속 알림을 친구 수가 아니라 보는 사람 수에 묶기(사람마다 채널 하나 + 화면에 보이는 20명만 구독). 1364:1 은 방 채널, 922:2·1666:8 은 TTL 키다.
#   3 옮기라는 말을 받은 앱이 새 연결이 받기 시작한 뒤 옛 연결을 닫기. 923:1 은 서버 쪽 나눠 끊기, 1117:2 는 HAProxy 에 서버를 더하는 일이다.
#   4 읽은 위치를 사용자 채널로 다른 기기에 알리기. 922:3 은 안 읽은 수 계산(여기서는 이미 맞게 돼 있음)이고, 1364:3 은 방의 읽음 n명이다.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash, redis 6.0.16, util-linux setsid·flock, python3 없음). 학습자는 root. 채점은 dash.
#   redis-cli subscribe 는 터미널이 아니면 종류·채널·내용(구독 확인이면 구독 수)을 한 줄씩 찍고 바로 내보낸다(1364 에서 확인).
#   "연결" 은 redis-cli subscribe 프로세스로 흉내 낸다. setsid 로 띄워 kill -9 -PID 로 묶음째 끈다(lessons: 명령 치환 안의 손자가 남는 문제).
#   MONITOR 로 채점할 때는 첫 줄 OK 를 기다리고 끝에 echo 표식을 보낸다(lessons 914·915).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

def redis(port):
    return (f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; sleep 0.2; redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "

def mon_start(port, M):
    # MONITOR 를 띄우고 첫 줄 OK 를 기다린다
    return (f"M={M}; : > $M; ( redis-cli -p {port} monitor > $M 2>&1 & echo $! > $M.pid ); "
            "i=0; while ! grep -q '^OK' $M && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; ")

def mon_stop(port):
    return (f"redis-cli -p {port} echo mk$r >/dev/null; i=0; while ! grep -q \"mk$r\" $M && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; "
            "kill $(cat $M.pid) 2>/dev/null; ")

b = SetBuilder(1391, '실시간 연결 실습 3: 답장이 질문 위에 보이는 단체방, 친구 모두에게 가는 접속 알림, 옮길 때 끊기는 연결, PC 에 남는 안 읽음',
               '앞 퀴즈에서 고른 판단을 Redis 로 해 봅니다. 단체방 순서를 서버 시계 대신 방 번호로 정하고, 접속 알림을 화면에 보이는 친구에게만 보내고, '
               '다른 서버로 옮길 때 새 연결이 받기 시작한 뒤 옛 연결을 닫고, 한 기기에서 읽은 위치를 켜져 있는 다른 기기에 바로 알립니다.',
               'linux', '시스템 설계', 97, 0, '💬',
               [{"title": "Redis INCR", "url": "https://redis.io/docs/latest/commands/incr/"},
                {"title": "Redis Pub/Sub", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"},
                {"title": "Redis SORT", "url": "https://redis.io/docs/latest/commands/sort/"},
                {"title": "Redis MONITOR", "url": "https://redis.io/docs/latest/commands/monitor/"}], 1391)
b.use_case = '채팅 메시지 순서를 시계와 떼어 놓고, 접속 알림 양을 줄이고, 배포 때 끊김 없이 옮기고, 여러 기기의 안 읽음 표시를 맞출 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 서버 시계 대신 방 번호
D1 = '/srv/lab/o1'
P1 = 6581
SEND1 = f'''#!/bin/sh
# 채팅 서버가 받은 단체방 메시지를 기록하고 다른 서버들에 알린다. 사용: send.sh 서버 방번호 글(공백 없이)
D={D1}; R="redis-cli -p {P1}"
skew=$(awk -v s=$1 '$1 == s {{ print $2 }}' $D/clock)   # 서버마다 시계가 조금씩 다르다(ms)
ts=$(( $(date +%s%3N) + ${{skew:-0}} ))                   # 메시지를 받은 서버의 시각으로 순서를 정한다
$R publish room:$2 "$ts $3" >/dev/null                   # 다른 서버들에 알린다
$R zadd room:$2:log $ts "$ts $3" >/dev/null              # 기록에 저장한다(점수 순서 = 화면 순서)
'''
SHOW1 = f'''#!/bin/sh
# 방 화면에 보이는 순서대로 글을 찍는다. 사용: show.sh 방번호
redis-cli -p {P1} zrange room:$1:log 0 -1 | cut -d' ' -f2-
'''
CLOCK1 = 'a 0\nb -80\nc 40\n'
S1 = up('o1', [('send.sh', SEND1), ('show.sh', SHOW1), ('clock', CLOCK1)], redis(P1))
SOL1 = f'''cd {D1}; cat clock
./send.sh a 42 question; ./send.sh b 42 answer; ./show.sh 42            # 답장이 질문보다 위에 보인다
redis-cli -p {P1} del room:42:log >/dev/null
cat > {D1}/send.sh <<'EOF'
#!/bin/sh
# 채팅 서버가 받은 단체방 메시지를 기록하고 다른 서버들에 알린다. 사용: send.sh 서버 방번호 글(공백 없이)
R="redis-cli -p {P1}"
n=$($R incr room:$2:seq)                       # 방마다 번호 하나씩. 어느 서버가 받든 같은 카운터를 지난다
$R zadd room:$2:log $n "$n $3" >/dev/null      # 먼저 저장하고
$R publish room:$2 "$n $3" >/dev/null          # 그다음 알린다(받는 쪽이 빈 번호를 기록에서 찾을 수 있게)
EOF
./send.sh a 42 question; ./send.sh b 42 answer; ./send.sh c 42 thanks; ./show.sh 42
redis-cli -p {P1} zrange room:42:log 0 -1 withscores

# 서버마다 시계가 수십 ms 어긋나 있으면, 거의 동시에 오간 두 메시지의 순서가 받은 서버에 따라 뒤집힌다
# 같은 방 안의 순서만 맞으면 되니 방마다 카운터(INCR)로 번호를 매기면 시계와 상관없이 순서가 하나로 정해진다(카운터는 방마다 따로라 부하도 나뉜다)
# 저장한 다음에 알려야, 받는 쪽이 번호에 빈 곳을 보고 기록에서 찾을 때 그 메시지가 이미 있다'''
G1 = (RND + f'D={D1}; R="redis-cli -p {P1}"; cp $D/clock /tmp/.o1_clock; printf "a 0\\nb -3000\\nc 2000\\n" > $D/clock; '
      'X=$((10000 + r % 80000)); Y=$((X + 1)); ')
G1END = 'cp /tmp/.o1_clock $D/clock; $R del room:$X:log room:$X:seq room:$Y:log room:$Y:seq >/dev/null; '
b.nt('단체방에서 답장이 질문보다 위에 보인다',
     f'단체방 메시지는 그 메시지를 받은 채팅 서버의 시각으로 순서를 정해 저장합니다(`{D1}/send.sh 서버 방 글`). 서버마다 시계가 수십 ms 씩 어긋나 있어(`{D1}/clock`), '
     '거의 동시에 오간 질문과 답장의 순서가 뒤집혀 보입니다. 한 방에서는 초당 수십 개를 넘지 않고, Redis 카운터 하나는 초당 수만 번 늘릴 수 있습니다.\n\n'
     f'- 지금 상태 확인: `cd {D1}; cat clock; ./send.sh a 42 question; ./send.sh b 42 answer; ./show.sh 42` (먼저 보낸 질문이 아래에 보입니다)\n\n'
     '`send.sh` 를 고쳐 다음을 지키게 하세요. Redis 는 `redis-cli -p 6581` 입니다.\n\n'
     '- 메시지 번호는 방마다 키 `room:방번호:seq` 를 1 늘려 받습니다(방의 첫 메시지가 1). 서버 시계는 쓰지 않습니다.\n'
     '- 기록 `room:방번호:log` 에는 점수 = 번호, 값 = `번호 글` 로 저장합니다.\n'
     '- 다른 서버들에 알리는 채널 `room:방번호` 에도 `번호 글` 을 보냅니다.\n'
     '- 번호 받기 → 기록에 저장 → 알리기 순서로 합니다(지금은 알린 뒤에 저장합니다).\n\n'
     '`redis-cli -p 6581 incr 키` 는 키의 정수 값을 1 늘리고 늘린 값을 찍습니다(키가 없으면 0 에서 시작해 1). '
     '채점은 서버 시계 차이를 더 크게 바꾸고 처음 보는 방에 여러 서버로 번갈아 보낸 뒤, 기록과 Redis 가 받은 명령의 순서(`monitor`)를 봅니다.',
     '번호는 `n=$(...)` 처럼 명령 치환으로 받아 두고 저장과 알림에 함께 씁니다. 방마다 키가 따로라 다른 방의 번호와 섞이지 않습니다. '
     '두 줄의 순서만 바꾸면 되는 곳도 있습니다.',
     SOL1, S1,
     [chk('보낸 순서대로 방마다 1부터 번호가 붙어 쌓인다',
          G1 + 'for i in 1 2 3 4 5 6; do case $((i % 3)) in 1) s=a;; 2) s=b;; 0) s=c;; esac; timeout 5 $D/send.sh $s $X t$r-$i >/dev/null 2>&1; done; '
          'timeout 5 $D/send.sh b $Y only$r >/dev/null 2>&1; '
          'GOT=$($R zrange room:$X:log 0 -1 withscores | paste -d" " - - | tr "\\n" ","); '
          'EXP=$(for i in 1 2 3 4 5 6; do printf "%s t%s-%s %s," $i $r $i $i; done); '
          'GY=$($R zrange room:$Y:log 0 -1 withscores | paste -d" " - - ); '
          + G1END + '[ "$GOT" = "$EXP" ] && [ "$GY" = "1 only$r 1" ]'),
      chk('번호를 받고, 저장한 뒤에 알린다',
          G1 + mon_start(P1, '/tmp/.o1_mon') + 'timeout 5 $D/send.sh c $X p$r >/dev/null 2>&1; ' + mon_stop(P1)
          + 'O=$(awk -v k="\\"room:$X" \'index($0, k) { c = tolower($0); if (c ~ /"incr(by)?"/ && !a) a = NR; if (c ~ /"zadd"/ && !z) z = NR; if (c ~ /"publish"/ && !p) p = NR } '
          'END { print (a && z && p && a < z && z < p) ? "ok" : "bad" }\' $M); '
          'PUB=$(grep -ic "\\"publish\\" \\"room:$X\\" \\"1 p$r\\"" $M); '
          + G1END + '[ "$O" = ok ] && [ "$PUB" = 1 ]')])

# ---------------------------------------------------------------- 2 보이는 친구에게만
D2 = '/srv/lab/o2'
P2 = 6582
LOGIN2 = f'''#!/bin/sh
# 앱이 켜지면 부른다. 사용: login.sh 사용자
R="redis-cli -p {P2}"
$R set online:$1 1 ex 90 >/dev/null
for f in $($R smembers friends:$1); do               # 친구 모두에게 상태 변화를 보낸다
  $R publish inbox:$f "$1 online" >/dev/null
done
'''
LOGOUT2 = f'''#!/bin/sh
# 앱에서 로그아웃하면 부른다. 사용: logout.sh 사용자
R="redis-cli -p {P2}"
$R del online:$1 >/dev/null
for f in $($R smembers friends:$1); do
  $R publish inbox:$f "$1 offline" >/dev/null
done
'''
SCREEN2 = f'''#!/bin/sh
# 친구 목록 화면. 켜 둔 동안 계속 돌며, 받은 상태 변화를 "이름 online|offline" 으로 찍는다. 사용: screen.sh 사용자 쪽번호
R="redis-cli -p {P2}"
$R subscribe inbox:$1 | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = message ] && echo "$msg"
done
'''
SEED2 = (f"R='redis-cli -p {P2}'; $R sadd friends:mina $(seq -f 'f%03g' 1 300) >/dev/null; "
         f"for i in $(seq -f '%03g' 1 300); do $R sadd friends:f$i mina >/dev/null; done; $R set online:f021 1 ex 3600 >/dev/null; $R set online:f033 1 ex 3600 >/dev/null")
S2 = up('o2', [('login.sh', LOGIN2), ('logout.sh', LOGOUT2), ('screen.sh', SCREEN2)], redis(P2) + '; ' + SEED2)
SOL2 = f'''cd {D2}; redis-cli -p {P2} scard friends:mina
redis-cli -p {P2} monitor > /tmp/mon.txt & sleep 0.3; ./login.sh mina; sleep 0.3; kill $!; grep -ci '"publish"' /tmp/mon.txt   # 로그인 한 번에 알림 300개
cat > {D2}/login.sh <<'EOF'
#!/bin/sh
# 앱이 켜지면 부른다. 사용: login.sh 사용자
R="redis-cli -p {P2}"
$R set online:$1 1 ex 90 >/dev/null
$R publish presence:$1 online >/dev/null       # 내 채널에 한 번만. 나를 화면에 띄운 사람만 받는다
EOF
cat > {D2}/logout.sh <<'EOF'
#!/bin/sh
# 앱에서 로그아웃하면 부른다. 사용: logout.sh 사용자
R="redis-cli -p {P2}"
$R del online:$1 >/dev/null
$R publish presence:$1 offline >/dev/null
EOF
cat > {D2}/screen.sh <<'EOF'
#!/bin/sh
# 친구 목록 화면. 켜 둔 동안 계속 돌며, 받은 상태 변화를 "이름 online|offline" 으로 찍는다. 사용: screen.sh 사용자 쪽번호
R="redis-cli -p {P2}"
$R sort friends:$1 alpha limit $(( ($2 - 1) * 20 )) 20 > /tmp/screen.$$     # 이 쪽에 보이는 20명
n=$(wc -l < /tmp/screen.$$)
$R subscribe $(sed 's/^/presence:/' /tmp/screen.$$) | while read -r kind; read -r ch; read -r msg; do
  if [ "$kind" = subscribe ] && [ "$msg" = "$n" ]; then                   # 모두 구독된 뒤에 지금 상태를 한 번 읽는다
    for f in $(cat /tmp/screen.$$); do
      if [ "$($R exists online:$f)" = 1 ]; then echo "$f online"; else echo "$f offline"; fi
    done
  fi
  [ "$kind" = message ] && echo "${{ch#presence:}} $msg"
done
EOF
./screen.sh mina 2 & sleep 0.5; redis-cli -p {P2} pubsub channels | wc -l; ./login.sh f025; ./login.sh f250; sleep 0.3; kill $!; pkill -x redis-cli

# 친구 모두에게 보내면 알림 양이 (접속하는 사람 수 x 친구 수)라, 출근 시간처럼 한꺼번에 접속하면 수억 건이 된다
# 상태 변화는 지금 그 사람을 화면에 띄운 친구에게만 쓸모가 있다. 내 채널에 한 번 보내고, 화면은 보이는 20명의 채널만 구독한다
# 구독은 앞으로의 변화만 주니 화면을 열 때 지금 상태를 한 번 읽어 온다. 구독을 마친 뒤에 읽어야 읽는 사이에 생긴 변화도 놓치지 않는다
# (먼저 읽고 구독하면 그 틈에 바뀐 상태는 다음 변화가 올 때까지 틀리게 보인다)'''
G2 = (RND + f'D={D2}; R="redis-cli -p {P2}"; pkill -x redis-cli; U=u$r; ')
SC2A = ('NS=$(awk -v s=$r \'BEGIN { srand(s % 100000); for (i = 1; i <= 50; i++) { printf "n%s%02d\\n", substr("qwertyuiopasdfghjklz", 1 + int(rand() * 20), 1), i } }\'); '
       '$R sadd friends:$U $NS >/dev/null; echo "$NS" | sort > /tmp/.o2_all; sed -n "21,40p" /tmp/.o2_all > /tmp/.o2_p2; '
       'V1=$(sed -n 3p /tmp/.o2_p2); V2=$(sed -n 17p /tmp/.o2_p2); H=$(sed -n 45p /tmp/.o2_all); '
       '$R set online:$V2 1 ex 600 >/dev/null; ')
SC2B = ('O=/tmp/.o2_out; : > $O; ( setsid timeout 8 $D/screen.sh $U 2 > $O 2>/dev/null & echo $! > $O.pid ); '
       'i=0; while [ "$(wc -l < $O)" -lt 20 ] && [ $i -lt 40 ]; do sleep 0.1; i=$((i+1)); done; '
       'i=0; while [ "$($R pubsub numsub presence:$V1 | sed -n 2p)" != 1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; ')
SC2END = 'kill -9 -$(cat $O.pid) 2>/dev/null; $R del friends:$U online:$V2 >/dev/null; '
SC2 = SC2A + SC2B
b.nt('친구 300명에게 가는 접속 알림이 출근 시간마다 서버를 채운다',
     f'사용자가 접속하거나 나갈 때마다 `{D2}/login.sh`·`logout.sh` 가 그 사람의 **친구 모두**의 채널(`inbox:친구`)에 상태 변화를 보냅니다. '
     f'친구 목록 화면(`{D2}/screen.sh 사용자 쪽번호`)은 자기 채널을 구독해 받은 변화를 찍습니다. 화면에는 한 번에 20명만 보이고, 상태가 몇 초 늦게 보이는 것은 괜찮습니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; redis-cli -p 6582 scard friends:mina; redis-cli -p 6582 monitor > /tmp/mon.txt & sleep 0.3; ./login.sh mina; sleep 0.3; kill $!; '
     'grep -ci \'"publish"\' /tmp/mon.txt` (로그인 한 번에 알림이 300개 나갑니다. `monitor` 는 Redis 가 받는 명령을 모두 찍습니다)\n\n'
     '세 스크립트를 고쳐 알림 양이 친구 수가 아니라 화면을 보는 사람 수에 묶이게 하세요. Redis 는 `redis-cli -p 6582` 입니다.\n\n'
     '- `login.sh`·`logout.sh`: 접속 표시 키(`online:사용자`)는 지금처럼 두고, 채널 `presence:사용자` 에 `online` 또는 `offline` 을 **한 번만** 보냅니다.\n'
     '- `screen.sh 사용자 쪽번호`: 친구를 이름의 알파벳순으로 20명씩 나눈 그 쪽의 20명만 다룹니다. 먼저 그 20명의 `presence:이름` 채널만 구독하고, '
     '**구독이 다 된 뒤에** 20명의 지금 상태를 한 줄씩 `이름 online` 또는 `이름 offline`(`online:이름` 키가 있으면 online)으로 찍습니다. '
     '그다음부터는 받은 변화를 `이름 online` 또는 `이름 offline` 으로 찍습니다. 상태를 먼저 읽고 구독하면 그 틈에 바뀐 상태를 놓칩니다.\n\n'
     '`redis-cli -p 6582 sort friends:mina alpha limit 20 20` 은 집합을 알파벳순으로 정렬해 21번째부터 20개를 찍습니다(`limit 건너뛸수 개수`). '
     '`redis-cli -p 6582 exists 키` 는 키가 있으면 1 입니다. `subscribe` 는 채널마다 구독 확인을 `subscribe`, 채널, 지금까지 구독한 채널 수 세 줄로 보냅니다. '
     '채점은 처음 보는 사용자와 친구로 화면을 띄우고, 구독과 상태 읽기의 순서(`monitor`)를 본 뒤 보이는 친구와 안 보이는 친구의 상태를 바꿔 봅니다.',
     '구독할 채널 목록은 이름 목록 앞에 `presence:` 를 붙여 만들 수 있습니다(`sed \'s/^/presence:/\' 파일`). '
     '받은 메시지의 두 번째 줄이 채널 이름이니 `${ch#presence:}` 로 누구의 변화인지 알 수 있습니다. 20명 목록은 임시 파일에 받아 두면 두 번 쓰기 편합니다. '
     '구독이 다 됐는지는 구독 확인의 셋째 줄(구독한 채널 수)이 그 쪽 인원 수가 됐는지로 알 수 있고, 그때 지금 상태를 읽으면 됩니다.',
     SOL2, S2,
     [chk('로그인·로그아웃마다 알림은 하나다',
          G2 + '$R sadd friends:$U $(seq -f "g%03g" 1 120) >/dev/null; ' + mon_start(P2, '/tmp/.o2_mon')
          + 'timeout 5 $D/login.sh $U >/dev/null 2>&1; ttl=$($R ttl online:$U); timeout 5 $D/logout.sh $U >/dev/null 2>&1; ex=$($R exists online:$U); ' + mon_stop(P2)
          + 'NP=$(grep -ic \'"publish"\' $M); ON=$(grep -ic "\\"publish\\" \\"presence:$U\\" \\"online\\"" $M); OFF=$(grep -ic "\\"publish\\" \\"presence:$U\\" \\"offline\\"" $M); '
          '$R del friends:$U >/dev/null; [ "$NP" = 2 ] && [ "$ON" = 1 ] && [ "$OFF" = 1 ] && [ "$ttl" -ge 85 ] && [ "$ttl" -le 90 ] && [ "$ex" = 0 ]'),
      chk('화면을 열면 구독을 마친 뒤 그 쪽 20명의 지금 상태가 보인다',
          G2 + SC2A + mon_start(P2, '/tmp/.o2_mon') + SC2B + mon_stop(P2)
          + 'GOT=$(head -n 20 $O); EXP=$(while read -r f; do if [ "$f" = "$V2" ]; then echo "$f online"; else echo "$f offline"; fi; done < /tmp/.o2_p2); '
          'ORD=$(awk \'{ c = tolower($0) } c ~ /"subscribe"/ && index(c, "\\"presence:") && !s { s = NR } index(c, "\\"online:") && !o { o = NR } '
          'END { print (s && o && s < o) ? "ok" : "bad" }\' $M); '
          + SC2END + '[ "$GOT" = "$EXP" ] && [ "$ORD" = ok ]'),
      chk('화면에 보이는 친구의 변화만 받는다',
          G2 + SC2 + 'NCH=$($R pubsub channels "presence:*" | sort); ECH=$(sed "s/^/presence:/" /tmp/.o2_p2 | sort); '
          '$R publish presence:$H online >/dev/null; $R publish presence:$V1 online >/dev/null; $R publish presence:$V2 offline >/dev/null; '
          'i=0; while ! grep -qx "$V2 offline" $O && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; LIVE=$(sed -n "21,\\$p" $O); '
          + SC2END + '[ "$NCH" = "$ECH" ] && [ "$LIVE" = "$(printf "%s online\\n%s offline" $V1 $V2)" ]')])

# ---------------------------------------------------------------- 3 새 연결을 먼저
D3 = '/srv/lab/o3'
P3 = 6583
CONN3 = f'''#!/bin/sh
# 채팅 서버 하나에 붙은 연결(흉내). 붙는 데(인증) 1초 걸리고, 붙으면 ready.서버 파일을 만들고, 받은 메시지를 on_msg.sh 로 넘긴다.
# 사용: 직접 부르지 말고 open.sh 서버 로 연다
D={D3}
sleep 1
redis-cli -p {P3} subscribe room:7 | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = subscribe ] && : > $D/ready.$1
  [ "$kind" = message ] && $D/on_msg.sh "$msg"
done
'''
OPEN3 = f'''#!/bin/sh
# 서버에 새 연결을 연다. 바로 돌아오고, 연결은 뒤에서 1초쯤 뒤 붙는다(붙으면 ready.서버 가 생김). 사용: open.sh 서버
D={D3}
rm -f $D/ready.$1
setsid sh $D/conn.sh $1 </dev/null >/dev/null 2>&1 &
echo $! > $D/conn.$1.pid
'''
CLOSE3 = f'''#!/bin/sh
# 그 서버와의 연결을 닫는다. 사용: close.sh 서버
D={D3}
[ -f $D/conn.$1.pid ] && kill -9 -$(cat $D/conn.$1.pid) 2>/dev/null
rm -f $D/conn.$1.pid $D/ready.$1
'''
ONMSG3 = f'''#!/bin/sh
# 받은 메시지("번호 글")를 화면(inbox.log)에 붙인다. 이미 붙인 번호 이하는 버린다(두 연결이 겹쳐 같은 메시지가 두 번 와도 한 번만 붙음).
D={D3}
(
  flock 9
  n=${{1%% *}}; last=$(cat $D/last 2>/dev/null || echo 0)
  [ "$n" -gt "$last" ] || exit 0
  echo "$1" >> $D/inbox.log; echo $n > $D/last
) 9> $D/.lock
'''
MOVE3 = f'''#!/bin/sh
# 서버가 "다른 서버로 옮기세요" 를 보내면 앱이 부른다. 사용: move.sh 새서버
D={D3}; old=$(cat $D/current)
$D/close.sh $old                  # 옛 연결을 닫고
$D/open.sh $1                     # 새 서버에 붙는다
echo $1 > $D/current
'''
PUB3 = f'''#!/bin/sh
# 방 7 에 번호 붙은 메시지를 0.05초 간격으로 보낸다(다른 사람들의 대화 흉내). 사용: talk.sh 개수
i=1; while [ $i -le $1 ]; do redis-cli -p {P3} publish room:7 "$i hello$i" >/dev/null; sleep 0.05; i=$((i+1)); done
'''
S3 = up('o3', [('conn.sh', CONN3), ('open.sh', OPEN3), ('close.sh', CLOSE3), ('on_msg.sh', ONMSG3), ('move.sh', MOVE3), ('talk.sh', PUB3)],
        redis(P3) + f"; pkill -x redis-cli; cd {D3}; : > inbox.log; echo 0 > last; echo a > current; ./open.sh a; "
        f"i=0; while [ ! -f ready.a ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; md5sum $PWD/conn.sh $PWD/open.sh $PWD/close.sh $PWD/on_msg.sh > /var/tmp/.lab_o3_md5")
SOL3 = f'''cd {D3}; cat current; ls ready.*
./talk.sh 40 & sleep 0.5; ./move.sh b; wait $!; sleep 0.3; wc -l < inbox.log; awk '{{print $1}}' inbox.log | tr '\\n' ' '; echo    # 옮기는 사이 1초 동안의 메시지가 빠졌다
./close.sh b; : > inbox.log; echo 0 > last; echo a > current; ./open.sh a; sleep 1.5
cat > {D3}/move.sh <<'EOF'
#!/bin/sh
# 서버가 "다른 서버로 옮기세요" 를 보내면 앱이 부른다. 사용: move.sh 새서버
D={D3}; old=$(cat $D/current)
$D/open.sh $1                                                       # 새 서버에 먼저 붙고
i=0; while [ ! -f $D/ready.$1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done
if [ ! -f $D/ready.$1 ]; then $D/close.sh $1; exit 1; fi            # 3초 안에 못 붙으면 옛 연결을 그대로 쓴다
$D/close.sh $old                                                    # 새 연결이 받기 시작한 뒤에 옛 연결을 닫는다
echo $1 > $D/current
EOF
./talk.sh 40 & sleep 0.5; ./move.sh b; wait $!; sleep 0.3; wc -l < inbox.log; cat current; redis-cli -p {P3} pubsub numsub room:7

# 옛 연결을 먼저 닫으면 새 연결이 붙는 동안(인증 1~5초) 아무 연결도 없어 "연결이 끊겼습니다" 가 뜨고 그 사이 메시지를 놓친다
# 새 연결이 받기 시작한 뒤 옛 연결을 닫으면 두 연결이 잠깐 겹칠 뿐 끊기는 순간이 없다. 겹치는 동안 두 번 온 메시지는 번호로 걸러진다(on_msg.sh)
# 새 연결이 끝내 붙지 않으면 옛 연결을 그대로 두어야, 옮기다 실패해도 끊기지 않는다'''
G3 = (f'D={D3}; R="redis-cli -p {P3}"; md5sum -c --quiet /var/tmp/.lab_o3_md5 >/dev/null 2>&1 || exit 1; '
      'for s in $(ls $D/conn.*.pid 2>/dev/null | sed "s|.*/conn\\.||; s|\\.pid$||"); do $D/close.sh $s; done; pkill -x redis-cli; '
      'S1=x$(od -An -N2 -tu2 /dev/urandom | tr -d " "); S2=y$(od -An -N2 -tu2 /dev/urandom | tr -d " "); '
      ': > $D/inbox.log; echo 0 > $D/last; echo $S1 > $D/current; $D/open.sh $S1; i=0; while [ ! -f $D/ready.$S1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
      'rm -f /tmp/.o3_done; ( $D/talk.sh 30; : > /tmp/.o3_done ) >/dev/null 2>&1 & sleep 0.4; timeout 8 $D/move.sh $S2 >/dev/null 2>&1; '
      'i=0; while [ ! -f /tmp/.o3_done ] && [ $i -lt 60 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; ')
G3END = 'for s in $(ls $D/conn.*.pid 2>/dev/null | sed "s|.*/conn\\.||; s|\\.pid$||"); do $D/close.sh $s; done; pkill -x redis-cli; '
b.nt('다른 서버로 옮길 때마다 "연결이 끊겼습니다" 가 뜬다',
     f'배포 때 채팅 서버는 붙은 앱에 "다른 서버로 옮기세요" 를 보내고, 앱은 `{D3}/move.sh 새서버` 를 부릅니다. 지금은 **옛 연결을 먼저 닫고** 새로 붙는데, '
     '새로 붙는 데(인증) 1초가 걸려 그동안 아무 연결도 없어서 그 사이 메시지를 놓칩니다. 메시지에는 방 안에서 차례로 늘어나는 번호가 붙어 있고, '
     '화면에 붙이는 `on_msg.sh` 는 이미 붙인 번호를 버리므로 같은 메시지가 두 번 와도 한 번만 보입니다.\n\n'
     f'- 연결 흉내: `open.sh 서버` 는 바로 돌아오고 연결은 뒤에서 1초쯤 뒤 붙으며, 붙으면 `{D3}/ready.서버` 파일이 생깁니다. `close.sh 서버` 는 그 연결을 닫습니다. '
     f'지금 연결은 `{D3}/current` 에 적힌 서버(a)입니다.\n'
     f'- 지금 상태 확인: `cd {D3}; ./talk.sh 40 & sleep 0.5; ./move.sh b; wait $!; sleep 0.3; wc -l < inbox.log` '
     '(`talk.sh 40` 은 번호 1~40 의 메시지를 0.05초 간격으로 보냅니다. 40개 가운데 옮기는 사이의 것이 빠집니다. 다시 해 보려면 이 문제를 다시 시작하세요)\n\n'
     '`move.sh` 를 고쳐 다음을 지키게 하세요. 다른 스크립트는 고치지 않습니다.\n\n'
     '- 새 서버에 먼저 붙고, 새 연결이 붙은 것(`ready.새서버`)을 확인한 **뒤에** 옛 연결을 닫고 `current` 를 새 서버로 바꿉니다.\n'
     '- 새 연결이 3초 안에 붙지 않으면 새 연결을 닫고 옛 연결을 그대로 둔 채 실패(종료 코드 1)로 끝냅니다.\n\n'
     '채점은 처음 보는 서버 이름으로 옮기면서 메시지 30개를 보내, 화면에 1~30 이 빠짐없이 한 번씩 붙었는지와 옮긴 뒤 연결이 하나만 남았는지 봅니다.',
     '파일이 생길 때까지 0.1초씩 기다리는 반복은 `i=0; while [ ! -f 파일 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done` 처럼 씁니다. '
     '반복이 끝난 뒤 파일이 있는지 한 번 더 보면 붙었는지, 시간이 다 됐는지 구분할 수 있습니다.',
     SOL3, S3,
     [chk('옮기는 동안 메시지가 빠지거나 두 번 붙지 않는다',
          G3 + 'GOT=$(awk \'{ print $1 }\' $D/inbox.log | tr "\\n" " "); EXP="$(seq 1 30 | tr "\\n" " ")"; ' + G3END + '[ "$GOT" = "$EXP" ]'),
      chk('옮긴 뒤에는 새 서버 연결 하나만 남는다',
          G3 + 'CUR=$(cat $D/current); NS=$($R pubsub numsub room:7 | sed -n 2p); [ -f $D/conn.$S1.pid ] && P1=1 || P1=0; '
          + G3END + '[ "$CUR" = "$S2" ] && [ "$NS" = 1 ] && [ "$P1" = 0 ]'),
      chk('새 서버에 붙지 못하면 옛 연결을 그대로 둔다',
          f'D={D3}; R="redis-cli -p {P3}"; md5sum -c --quiet /var/tmp/.lab_o3_md5 >/dev/null 2>&1 || exit 1; '
          'for s in $(ls $D/conn.*.pid 2>/dev/null | sed "s|.*/conn\\.||; s|\\.pid$||"); do $D/close.sh $s; done; pkill -x redis-cli; '
          'S1=x$(od -An -N2 -tu2 /dev/urandom | tr -d " "); echo $S1 > $D/current; $D/open.sh $S1; i=0; while [ ! -f $D/ready.$S1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
          'cp $D/conn.sh /tmp/.o3_conn; sed -i "s/^sleep 1$/sleep 30/" $D/conn.sh; '
          'timeout 7 $D/move.sh down$S1 >/dev/null 2>&1; rc=$?; cp /tmp/.o3_conn $D/conn.sh; '
          'CUR=$(cat $D/current); NS=$($R pubsub numsub room:7 | sed -n 2p); [ -f $D/conn.down$S1.pid ] && PD=1 || PD=0; '
          'L=$(pgrep -fc "conn.sh down$S1"); '
          + G3END + '[ "$rc" = 1 ] && [ "$CUR" = "$S1" ] && [ "$NS" = 1 ] && [ "$PD" = 0 ] && [ "$L" = 0 ]')])

# ---------------------------------------------------------------- 4 읽은 위치를 다른 기기에
D4 = '/srv/lab/o4'
P4 = 6584
READ4 = f'''#!/bin/sh
# 앱이 화면에 보인 마지막 메시지 번호를 알린다. 사용: read.sh 사용자 기기 방 번호
redis-cli -p {P4} hset read:$1:$3 $2 $4 >/dev/null     # 기기마다 어디까지 읽었는지
'''
SEND4 = f'''#!/bin/sh
# 방에 새 메시지가 올라온다(흉내). 사용: send.sh 방
n=$(redis-cli -p {P4} incr room:$1:seq)
redis-cli -p {P4} publish room:$1 "$n" >/dev/null
'''
BADGE4 = f'''#!/bin/sh
# 켜져 있는 PC 앱 화면의 빨간 안 읽음 수. 켜 둔 동안 계속 돌며 수가 바뀔 일이 생기면 "unread 수" 를 찍는다. 사용: badge.sh 사용자 방
R="redis-cli -p {P4}"; U=$1; ROOM=$2
unread() {{
  seq=$($R get room:$ROOM:seq); max=$($R hvals read:$U:$ROOM | sort -n | tail -1)
  echo "unread $(( ${{seq:-0}} - ${{max:-0}} ))"           # 모든 기기 가운데 가장 앞선 읽은 위치로 센다
}}
unread
$R subscribe room:$ROOM | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = message ] && unread
done
'''
S4 = up('o4', [('read.sh', READ4), ('send.sh', SEND4), ('badge.sh', BADGE4)],
        redis(P4) + f"; pkill -x redis-cli; redis-cli -p {P4} set room:5:seq 120 >/dev/null; redis-cli -p {P4} hset read:mina:5 pc 70 phone 70 >/dev/null; "
        f"md5sum {D4}/send.sh > /var/tmp/.lab_o4_md5")
SOL4 = f'''cd {D4}; ./badge.sh mina 5 > /tmp/badge.txt & sleep 0.5
./send.sh 5; ./read.sh mina phone 5 121; sleep 0.5; cat /tmp/badge.txt      # 휴대폰에서 다 읽었는데 PC 화면은 51 그대로
kill $!; pkill -x redis-cli
cat > {D4}/read.sh <<'EOF'
#!/bin/sh
# 앱이 화면에 보인 마지막 메시지 번호를 알린다. 사용: read.sh 사용자 기기 방 번호
redis-cli -p {P4} hset read:$1:$3 $2 $4 >/dev/null     # 기기마다 어디까지 읽었는지
redis-cli -p {P4} publish user:$1 "read $3 $4" >/dev/null   # 그 사람의 다른 기기들에 알린다
EOF
cat > {D4}/badge.sh <<'EOF'
#!/bin/sh
# 켜져 있는 PC 앱 화면의 빨간 안 읽음 수. 켜 둔 동안 계속 돌며 수가 바뀔 일이 생기면 "unread 수" 를 찍는다. 사용: badge.sh 사용자 방
R="redis-cli -p {P4}"; U=$1; ROOM=$2
unread() {{
  seq=$($R get room:$ROOM:seq); max=$($R hvals read:$U:$ROOM | sort -n | tail -1)
  echo "unread $(( ${{seq:-0}} - ${{max:-0}} ))"           # 모든 기기 가운데 가장 앞선 읽은 위치로 센다
}}
unread
$R subscribe room:$ROOM user:$U | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = message ] || continue
  case "$ch" in
    room:*) unread ;;
    user:*) [ "${{msg#read $ROOM }}" != "$msg" ] && unread ;;    # 이 방의 읽음만
  esac
done
EOF
./badge.sh mina 5 > /tmp/badge.txt & sleep 0.5
./send.sh 5; ./read.sh mina phone 5 122; sleep 0.5; cat /tmp/badge.txt; kill $!; pkill -x redis-cli

# 안 읽은 수의 기준(가장 앞선 위치)은 서버에서 이미 맞게 바뀌었는데, 켜져 있는 PC 가 그것을 모를 뿐이다
# 읽은 위치도 메시지처럼 실시간 연결로 보낸다. 사람마다 채널(user:사용자)을 두면 그 사람의 기기들만 받는다
# 다른 방의 읽음이나 다른 사람의 읽음으로는 이 화면의 수를 다시 셀 필요가 없다'''
G4 = (RND + f'D={D4}; R="redis-cli -p {P4}"; md5sum -c --quiet /var/tmp/.lab_o4_md5 >/dev/null 2>&1 || exit 1; pkill -x redis-cli; '
      'U=u$r; V=v$r; RM=$((100 + r % 900)); RO=$((RM + 1000)); $R set room:$RM:seq 80 >/dev/null; $R set room:$RO:seq 30 >/dev/null; '
      '$R hset read:$U:$RM pc 50 phone 45 >/dev/null; $R hset read:$V:$RM pc 10 >/dev/null; $R hset read:$U:$RO pc 0 >/dev/null; '
      'O=/tmp/.o4_out; : > $O; ( setsid timeout 8 $D/badge.sh $U $RM > $O 2>/dev/null & echo $! > $O.pid ); '
      'i=0; while [ "$($R pubsub numsub room:$RM | sed -n 2p)" != 1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.2; '
      'wl() { i=0; while ! grep -qx "$1" $O && [ $i -lt 20 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.4; }; ')
G4END = 'kill -9 -$(cat $O.pid) 2>/dev/null; pkill -x redis-cli; $R del room:$RM:seq room:$RO:seq read:$U:$RM read:$V:$RM read:$U:$RO >/dev/null; '
b.nt('휴대폰에서 다 읽었는데 켜져 있는 PC 에는 안 읽음이 남아 있다',
     f'사내 메신저는 기기마다 어디까지 읽었는지(`read:사용자:방` 해시, 칸 = 기기)를 저장하고, 켜져 있는 PC 화면(`{D4}/badge.sh 사용자 방`)은 '
     '모든 기기 중 가장 앞선 위치로 안 읽은 수를 셉니다. 그런데 이 화면은 방에 새 메시지가 올 때만 다시 세어서, 휴대폰에서 읽어도 PC 의 빨간 수가 그대로 남습니다. '
     '한 기기에서 읽으면 켜져 있는 다른 기기의 수도 몇 초 안에, 사용자가 아무것도 누르지 않아도 바뀌어야 합니다.\n\n'
     f'- 지금 상태 확인: `cd {D4}; ./badge.sh mina 5 > /tmp/badge.txt & sleep 0.5; ./send.sh 5; ./read.sh mina phone 5 121; sleep 0.5; cat /tmp/badge.txt; '
     'kill $!; pkill -x redis-cli` (휴대폰에서 121 번까지 읽었는데 PC 는 51 그대로입니다)\n\n'
     '두 스크립트를 고치세요. `send.sh` 는 고치지 않습니다. Redis 는 `redis-cli -p 6584` 입니다.\n\n'
     '- `read.sh 사용자 기기 방 번호`: 지금처럼 저장하고, 채널 `user:사용자` 에 `read 방 번호` 를 보냅니다(예: `read 5 121`).\n'
     '- `badge.sh 사용자 방`: 방 채널과 함께 `user:사용자` 도 구독해, **그 방의** 읽음 알림을 받으면 다시 세어 `unread 수` 를 찍습니다. '
     '다른 방의 읽음 알림에는 찍지 않습니다. 새 메시지가 오면 지금처럼 다시 셉니다.\n\n'
     '채점은 처음 보는 사용자·방으로 화면을 띄우고, 다른 기기의 읽음·다른 방의 읽음·다른 사람의 읽음·새 메시지를 차례로 보내 찍힌 줄과, 읽음 알림이 채널로 나갔는지(`monitor`)를 봅니다.',
     '`subscribe 채널1 채널2` 로 두 채널을 함께 구독하면 메시지마다 두 번째 줄에 어느 채널인지가 옵니다. `case "$ch" in room:*) ... ;; user:*) ... ;; esac` 로 나눠 처리하세요. '
     '읽음 알림이 이 방 것인지는 내용이 `read 방 ` 으로 시작하는지로 봅니다.',
     SOL4, S4,
     [chk('다른 기기에서 읽으면 켜진 화면의 수가 바로 바뀐다',
          G4 + mon_start(P4, '/tmp/.o4_mon') + 'timeout 5 $D/read.sh $U phone $RM 77 >/dev/null 2>&1; ' + mon_stop(P4)
          + 'PUB=$(grep -ic "\\"publish\\" \\"user:$U\\" \\"read $RM 77\\"" $M); wl "unread 3"; G1=$(cat $O | tr "\\n" ","); '
          'P=$($R hget read:$U:$RM phone); ' + G4END + '[ "$G1" = "unread 30,unread 3," ] && [ "$P" = 77 ] && [ "$PUB" = 1 ]'),
      chk('다른 방이나 다른 사람의 읽음에는 수를 다시 찍지 않는다',
          G4 + 'timeout 5 $D/read.sh $U pc $RO 30 >/dev/null 2>&1; timeout 5 $D/read.sh $V pc $RM 80 >/dev/null 2>&1; '
          'timeout 5 $D/read.sh $U phone $RM 60 >/dev/null 2>&1; wl "unread 20"; G1=$(cat $O | tr "\\n" ","); '
          + G4END + '[ "$G1" = "unread 30,unread 20," ]'),
      chk('새 메시지가 오면 지금처럼 수가 늘어난다',
          G4 + '$D/send.sh $RM; wl "unread 31"; $D/send.sh $RM; wl "unread 32"; G1=$(cat $O | tr "\\n" ","); '
          + G4END + '[ "$G1" = "unread 30,unread 31,unread 32," ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('보이는 친구만 구독할 때 스크롤로 보이는 친구가 바뀌면',
         '2번 실습처럼 친구 목록 화면이 보이는 20명의 `presence:이름` 채널만 구독합니다. 사용자가 스크롤해 화면에 보이는 친구가 일부 바뀌었습니다. '
         '화면에서 할 일로 맞는 것은?',
         '새로 보이게 된 친구의 상태는 구독하기 전에 이미 바뀌었을 수 있습니다.',
         ['사라진 친구의 구독은 풀고, 새로 보인 친구를 구독한 뒤 지금 상태를 읽어 온다',
          '구독은 처음 연 20명 그대로 두고, 새로 보인 친구는 다음 변화가 올 때까지 기다린다',
          '스크롤할 때마다 친구 모두를 구독해 두고 화면에 보이는 사람의 메시지만 골라 쓴다',
          '새로 보인 친구의 구독만 더하고, 지금 상태는 그 친구의 다음 하트비트로 알게 둔다'], 0,
         '구독은 "지금 보이는 사람" 만큼만 있어야 알림 양이 보는 사람 수에 묶입니다. 그래서 안 보이게 된 사람은 UNSUBSCRIBE, 새로 보인 사람은 SUBSCRIBE 합니다. '
         '구독은 앞으로의 변화만 주니, 새로 보인 사람은 지금 상태(`online:이름` 키)를 한 번 읽어야 맞게 보입니다. '
         '처음 20명을 그대로 두면 새로 보인 사람의 변화를 영영 못 받고, 모두 구독하면 원래 문제(친구 수만큼의 알림)로 돌아가며, 다음 변화나 하트비트를 기다리면 그때까지 틀린 상태가 보입니다.')
b.fill('3쪽에 보일 친구 20명 꺼내기',
       '2번 실습처럼 친구를 이름의 알파벳순으로 20명씩 나눠 보여 줍니다. 3쪽에 보일 20명을 꺼내려 합니다. 빈칸을 채우세요.',
       '`limit` 의 첫 수는 몇 쪽인지가 아니라 앞에서 건너뛸 개수입니다.',
       'redis-cli -p 6582 sort friends:mina alpha limit {0} 20',
       ['40', '60', '41', '3'], [0],
       '3쪽은 1·2쪽의 40명을 건너뛴 41번째부터라 `limit 40 20` 입니다(쪽번호 - 1) x 20. `60` 은 4쪽, `41` 은 하나를 더 건너뛰어 41번째 사람이 빠지고, '
       '`3` 은 세 명만 건너뜁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/o1; cat clock
cd /srv/lab/o1 && ./send.sh a 42 question; ./send.sh b 42 answer; ./show.sh 42            # 답장이 질문보다 위에 보인다
redis-cli -p 6581 del room:42:log >/dev/null

# 서버의 시계 대신 방마다 하나인 카운터(INCR)로 순서를 정한다. 저장한 뒤에 알린다
```edit /srv/lab/o1/send.sh
 # 채팅 서버가 받은 단체방 메시지를 기록하고 다른 서버들에 알린다. 사용: send.sh 서버 방번호 글(공백 없이)
-D=/srv/lab/o1; R="redis-cli -p 6581"
-skew=$(awk -v s=$1 '$1 == s { print $2 }' $D/clock)   # 서버마다 시계가 조금씩 다르다(ms)
-ts=$(( $(date +%s%3N) + ${skew:-0} ))                   # 메시지를 받은 서버의 시각으로 순서를 정한다
-$R publish room:$2 "$ts $3" >/dev/null                   # 다른 서버들에 알린다
-$R zadd room:$2:log $ts "$ts $3" >/dev/null              # 기록에 저장한다(점수 순서 = 화면 순서)
+R="redis-cli -p 6581"
+n=$($R incr room:$2:seq)                       # 방마다 번호 하나씩. 어느 서버가 받든 같은 카운터를 지난다
+$R zadd room:$2:log $n "$n $3" >/dev/null      # 먼저 저장하고
+$R publish room:$2 "$n $3" >/dev/null          # 그다음 알린다(받는 쪽이 빈 번호를 기록에서 찾을 수 있게)
```

cd /srv/lab/o1 && ./send.sh a 42 question; ./send.sh b 42 answer; ./send.sh c 42 thanks; ./show.sh 42
redis-cli -p 6581 zrange room:42:log 0 -1 withscores

# 서버마다 시계가 수십 ms 어긋나 있으면, 거의 동시에 오간 두 메시지의 순서가 받은 서버에 따라 뒤집힌다
# 같은 방 안의 순서만 맞으면 되니 방마다 카운터(INCR)로 번호를 매기면 시계와 상관없이 순서가 하나로 정해진다(카운터는 방마다 따로라 부하도 나뉜다)
# 저장한 다음에 알려야, 받는 쪽이 번호에 빈 곳을 보고 기록에서 찾을 때 그 메시지가 이미 있다''',
    3: '''cd /srv/lab/o3; cat current; ls ready.*
cd /srv/lab/o3; ./talk.sh 40 & sleep 0.5; ./move.sh b; wait $!; sleep 0.3; wc -l < inbox.log; awk '{print $1}' inbox.log | tr '\\n' ' '; echo    # 옮기는 사이 1초 동안의 메시지가 빠졌다
cd /srv/lab/o3 && ./close.sh b; : > inbox.log; echo 0 > last; echo a > current; ./open.sh a; sleep 1.5

# 순서를 바꾼다: 새 서버에 먼저 붙고, 준비됐다는 표시(ready.서버)가 생긴 뒤에 옛 연결을 닫는다
```edit /srv/lab/o3/move.sh
 D=/srv/lab/o3; old=$(cat $D/current)
-$D/close.sh $old                  # 옛 연결을 닫고
-$D/open.sh $1                     # 새 서버에 붙는다
+$D/open.sh $1                                                       # 새 서버에 먼저 붙고
+i=0; while [ ! -f $D/ready.$1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done
+if [ ! -f $D/ready.$1 ]; then $D/close.sh $1; exit 1; fi            # 3초 안에 못 붙으면 옛 연결을 그대로 쓴다
+$D/close.sh $old                                                    # 새 연결이 받기 시작한 뒤에 옛 연결을 닫는다
 echo $1 > $D/current
```

cd /srv/lab/o3; ./talk.sh 40 & sleep 0.5; ./move.sh b; wait $!; sleep 0.3; wc -l < inbox.log; cat current; redis-cli -p 6583 pubsub numsub room:7

# 옛 연결을 먼저 닫으면 새 연결이 붙는 동안(인증 1~5초) 아무 연결도 없어 "연결이 끊겼습니다" 가 뜨고 그 사이 메시지를 놓친다
# 새 연결이 받기 시작한 뒤 옛 연결을 닫으면 두 연결이 잠깐 겹칠 뿐 끊기는 순간이 없다. 겹치는 동안 두 번 온 메시지는 번호로 걸러진다(on_msg.sh)
# 새 연결이 끝내 붙지 않으면 옛 연결을 그대로 두어야, 옮기다 실패해도 끊기지 않는다''',
    4: '''cd /srv/lab/o4; ./badge.sh mina 5 > /tmp/badge.txt & sleep 0.5
cd /srv/lab/o4 && ./send.sh 5; ./read.sh mina phone 5 121; sleep 0.5; cat /tmp/badge.txt      # 휴대폰에서 다 읽었는데 PC 화면은 51 그대로
kill $!; pkill -x redis-cli

# 읽은 위치를 적은 뒤, 그 사람의 채널(user:이름)에도 알린다
```edit /srv/lab/o4/read.sh
 redis-cli -p 6584 hset read:$1:$3 $2 $4 >/dev/null     # 기기마다 어디까지 읽었는지
+redis-cli -p 6584 publish user:$1 "read $3 $4" >/dev/null   # 그 사람의 다른 기기들에 알린다
```

# 방의 채널과 함께 내 채널도 구독하고, 이 방을 읽었다는 알림이면 안 읽은 수를 다시 센다
```edit /srv/lab/o4/badge.sh
 unread
-$R subscribe room:$ROOM | while read -r kind; read -r ch; read -r msg; do
-  [ "$kind" = message ] && unread
+$R subscribe room:$ROOM user:$U | while read -r kind; read -r ch; read -r msg; do
+  [ "$kind" = message ] || continue
+  case "$ch" in
+    room:*) unread ;;
+    user:*) [ "${msg#read $ROOM }" != "$msg" ] && unread ;;    # 이 방의 읽음만
+  esac
 done
```

cd /srv/lab/o4; ./badge.sh mina 5 > /tmp/badge.txt & sleep 0.5; ./send.sh 5; ./read.sh mina phone 5 122; sleep 0.5; cat /tmp/badge.txt; kill $!; pkill -x redis-cli

# 안 읽은 수의 기준(가장 앞선 위치)은 서버에서 이미 맞게 바뀌었는데, 켜져 있는 PC 가 그것을 모를 뿐이다
# 읽은 위치도 메시지처럼 실시간 연결로 보낸다. 사람마다 채널(user:사용자)을 두면 그 사람의 기기들만 받는다
# 다른 방의 읽음이나 다른 사람의 읽음으로는 이 화면의 수를 다시 셀 필요가 없다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/o2/screen.sh', runs=['cd /srv/lab/o2; ./screen.sh mina 2 & sleep 0.5; redis-cli -p 6582 pubsub channels | wc -l; ./login.sh f025; ./login.sh f250; sleep 0.3; kill $!; pkill -x redis-cli'], also=[('/srv/lab/o2/login.sh', '\n#!/bin/sh\n# 앱이 켜지면 부른다. 사용: login.sh 사용자\nR="redis-cli -p 6582"\n$R set online:$1 1 ex 90 >/dev/null\n#[ 친구마다 보내지 말고 presence:$1 채널에 online 을 한 번만 보낸다(publish)\n#> 나를 화면에 띄운 사람만 이 채널을 구독하므로, 보내는 쪽은 친구가 몇 명인지 몰라도 된다\n#| for f in $($R smembers friends:$1); do $R publish inbox:$f "$1 online" >/dev/null; done\n$R publish presence:$1 online >/dev/null\n#]\n'), ('/srv/lab/o2/logout.sh', '\n#!/bin/sh\n# 앱에서 로그아웃하면 부른다. 사용: logout.sh 사용자\nR="redis-cli -p 6582"\n$R del online:$1 >/dev/null\n#[ 여기도 presence:$1 채널에 offline 을 한 번만 보낸다\n#| for f in $($R smembers friends:$1); do $R publish inbox:$f "$1 offline" >/dev/null; done\n$R publish presence:$1 offline >/dev/null\n#]\n')], code=r'''
#!/bin/sh
# 친구 목록 화면. 켜 둔 동안 계속 돌며, 받은 상태 변화를 "이름 online|offline" 으로 찍는다. 사용: screen.sh 사용자 쪽번호
R="redis-cli -p 6582"
f20=/tmp/screen.$$                       # 이 쪽에 보이는 친구 이름, 한 줄에 하나
skip=$(( ($2 - 1) * 20 ))
#[ friends:$1 을 알파벳순으로 정렬해 skip 명을 건너뛰고 20명을 $f20 에 담는다(sort ... alpha limit)
#| $R smembers friends:$1 > $f20
$R sort friends:$1 alpha limit $skip 20 > $f20
#]
n=$(wc -l < $f20)
$R subscribe $(sed 's/^/presence:/' $f20) | while read -r kind; read -r ch; read -r msg; do
  if [ "$kind" = subscribe ] && [ "$msg" = "$n" ]; then      # n 명을 모두 구독했다. 이제 지금 상태를 한 번 찍는다
    for f in $(cat $f20); do
      #[ online:이름 키가 있으면(exists 가 1) "이름 online", 없으면 "이름 offline" 을 찍는다
      #> 구독이 끝난 뒤에 읽어야 그 사이에 바뀐 상태를 놓치지 않는다
      #| :
      if [ "$($R exists online:$f)" = 1 ]; then echo "$f online"; else echo "$f offline"; fi
      #]
    done
  fi
  #[ kind 가 message 면 "이름 상태" 를 찍는다. 이름은 채널 이름(ch)에서 앞의 presence: 를 뗀 것이다
  [ "$kind" = message ] && echo "${ch#presence:} $msg"
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
