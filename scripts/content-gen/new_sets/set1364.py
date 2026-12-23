import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1364: 시스템 설계 단원 97(실시간 연결) 쉬운 실습 — 퀴즈 921 바로 뒤(923 앞)에 둔다. 실습 4개 + 퀴즈 2개(객관식·빈칸).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니"(코디네이터 전달),
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 921(큰 방의 읽음 수·채널을 방 단위로·하트비트마다 DB 쓰기·끊기지 않는 배포)을
#   막 끝낸 사람이 같은 판단을 Redis·HAProxy 로 손으로 해 본다.
# 비교한 세트(new_sets·migrations·02_content_snapshot 을 영어 명령과 한국어 표현으로 grep, 2026-12-16: SUBSCRIBE·PSUBSCRIBE·PUBSUB·lastseen·마지막 접속·
#   읽음·lastread·timeout tunnel·websocket·Upgrade·하트비트):
#   920·921(퀴즈. 920:7 은 timeout tunnel 빈칸 — 그래서 여기 빈칸은 다른 것), 922(재접속 지터·online 키 TTL·기기 중 가장 앞선 읽은 위치로 안 읽은 수),
#   923(심화: 나눠 끊는 배포·번호로 중복·빈 번호 채우기·재접속 횟수), 1074(인증 번호 큐·없는 토큰·Stream 의 마지막 ID 다음(Q3 Last-Event-ID 류)·좋아요 묶음),
#   1053:3(Pub/Sub 메시지를 몇 명이 받는지 NUMSUB), 794(구독자 출력 버퍼 끊김·만료 알림), 1117(오래 붙는 연결을 leastconn·-sf 로 끊지 않고 서버 더하기·
#   구독이 끊긴 무효화 채널 살리기), 1080:3(모아 둔 조회수를 RENAME 으로 잃지 않고 DB 로 넘기기).
#   겹치지 않게:
#   1 채널 하나(chat:all)를 모든 서버가 받고 골라 버림 → 보내는 쪽은 room:N 에, 받는 쪽은 이 서버 방들만 SUBSCRIBE. 1053:3 은 구독자 수 세기, 1117 은 무효화 채널.
#   2 하트비트마다 DB 쓰기 → 마지막 접속 시각은 Redis 해시에, 1분마다 한 번의 DB 쓰기로 모아 넘김. 1080:3 은 "수"를 잃지 않는 RENAME 이 핵심이고,
#     여기는 "마지막 값" 이라 덮어써도 되는 쓰기를 묶는 쪽이다(그래서 RENAME 은 요구하지 않음). 922:2 의 online 키 TTL 은 그대로 둔다.
#   3 메시지마다 읽은 사람 집합에 넣던 것을 사람마다 읽은 번호 하나로 바꾸고 "읽음 n명" 을 그 번호로 셈(5000명 방). 922:3 은 한 사람의 안 읽은 수(기기 중 최댓값)다.
#   4 HAProxy 뒤 WebSocket 이 조용하면 timeout client/server 에 끊김 → timeout tunnel 만 길게, 일반 요청 한도는 그대로. 920:7 은 같은 내용의 빈칸이고,
#     1117 은 timeout 을 처음부터 1h 로 둔 tcp 모드다.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash, redis 6.0.16, haproxy 2.4.30, perl(IO::Socket::INET·IO::Select·Time::HiRes), python3 없음).
#   DB 는 파일과 쓰기 기록(db.sh)으로 흉내 낸다. redis-cli subscribe 는 터미널이 아니면 종류·채널·내용을 한 줄씩 찍고 메시지마다 바로 내보낸다(확인함).
#   HAProxy 2.4 는 Sec-WebSocket-Key 없는 업그레이드 요청을 400 으로 거절한다(확인함). 그래서 흉내 서버·클라이언트가 핸드셰이크 머리를 갖춘다(프레임은 흉내 내지 않음 —
#   101 뒤에는 HAProxy 가 내용을 보지 않는 통로다). 실습 시간은 줄였다(일반 요청 한도 2초, 앱이 조용한 시간 4초). 학습자는 root. 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"umask 022; rm -rf {D}; mkdir -p {D}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, x in files if n.endswith('.sh')) + (('; ' + extra) if extra else ''))

def redis(port):
    return (f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; sleep 0.2; redis-server --port {port} --save '' --appendonly no --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")

RND = "r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); "

b = SetBuilder(1364, '실시간 연결 실습 2: 모든 방 메시지를 받는 서버, 하트비트마다 DB 쓰기, 5천 명 방의 읽음 수, 조용하면 끊기는 WebSocket',
               '앞 퀴즈에서 고른 판단을 Redis 와 HAProxy 로 해 봅니다. 서버마다 자기 방 채널만 구독하게 하고, 마지막 접속 시각은 Redis 에 모았다가 1분에 한 번 DB 에 쓰고, '
               '"읽음 n명" 을 사람마다 읽은 번호 하나로 세고, 조용한 WebSocket 이 끊기지 않게 HAProxy 의 timeout tunnel 을 둡니다.',
               'linux', '시스템 설계', 97, 0, '💬',
               [{"title": "Redis Pub/Sub", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"},
                {"title": "Redis HSET·HGETALL·HDEL", "url": "https://redis.io/docs/latest/commands/hset/"},
                {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"},
                {"title": "RFC 6455 4장: WebSocket 여는 핸드셰이크", "url": "https://www.rfc-editor.org/rfc/rfc6455#section-4"}], 1364)
b.use_case = '채팅 서버 사이 메시지를 방 채널로 나누고, 접속 시각 쓰기를 묶고, 큰 방의 읽음 수를 가볍게 세고, 로드 밸런서 뒤 WebSocket 끊김을 고칠 때 그대로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 방마다 채널
D1 = '/srv/lab/c1'
LISTEN1 = f'''#!/bin/sh
# 이 채팅 서버에 붙은 사람들의 방 메시지를 받아 inbox.log 에 "방 글" 로 쓴다. 서버가 뜰 때 한 번 띄워 두면 계속 돈다(./listen.sh &).
# rooms: 이 서버에 붙은 사람이 들어가 있는 방 번호, 한 줄에 하나
D={D1}
redis-cli -p 6471 subscribe chat:all | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = message ] || continue
  echo x >> $D/received.log                   # 받은 메시지 수 기록
  room=${{msg%% *}}
  grep -qx "$room" $D/rooms || continue       # 이 서버와 상관없는 방은 버린다
  echo "$msg" >> $D/inbox.log
done
'''
SEND1 = '''#!/bin/sh
# 채팅 서버가 받은 메시지를 다른 서버들에 알린다. 사용: send.sh 방번호 글(공백 없이)
redis-cli -p 6471 publish chat:all "$1 $2" >/dev/null
'''
S1 = up('c1', [('listen.sh', LISTEN1), ('send.sh', SEND1)], redis(6471) + f"; pkill -x redis-cli; printf '3\\n17\\n42\\n' > {D1}/rooms; : > {D1}/inbox.log")
SOL1 = f'''cd {D1}; cat rooms
./listen.sh & sleep 0.3; for n in $(seq 1 50); do ./send.sh $n hi$n; done; sleep 0.5
wc -l < received.log; cat inbox.log; redis-cli -p 6471 pubsub channels    # 50개를 받아 3개만 쓴다
pkill -x redis-cli; rm -f received.log; : > inbox.log
cat > {D1}/send.sh <<'EOF'
#!/bin/sh
# 채팅 서버가 받은 메시지를 다른 서버들에 알린다. 사용: send.sh 방번호 글(공백 없이)
redis-cli -p 6471 publish "room:$1" "$2" >/dev/null
EOF
cat > {D1}/listen.sh <<'EOF'
#!/bin/sh
# 이 채팅 서버에 붙은 사람들의 방 메시지를 받아 inbox.log 에 "방 글" 로 쓴다. 서버가 뜰 때 한 번 띄워 두면 계속 돈다(./listen.sh &).
# rooms: 이 서버에 붙은 사람이 들어가 있는 방 번호, 한 줄에 하나
D={D1}
redis-cli -p 6471 subscribe $(sed 's/^/room:/' $D/rooms) | while read -r kind; read -r ch; read -r msg; do
  [ "$kind" = message ] || continue
  echo x >> $D/received.log                   # 받은 메시지 수 기록
  echo "${{ch#room:}} $msg" >> $D/inbox.log
done
EOF
./listen.sh & sleep 0.3; for n in $(seq 1 50); do ./send.sh $n hi$n; done; sleep 0.5
wc -l < received.log; cat inbox.log; redis-cli -p 6471 pubsub channels
pkill -x redis-cli

# 채널 하나에 모두 보내면 Redis 는 모든 서버에 모든 메시지를 보내고, 서버마다 대부분을 받아서 버린다(서버 수 x 메시지 수)
# 방마다 채널을 두고 자기 방만 구독하면, 메시지는 그 방 사람이 붙은 서버에만 간다
# 실제 서버는 방에 그 서버의 첫 사람이 들어올 때 SUBSCRIBE, 마지막 사람이 나갈 때 UNSUBSCRIBE 해서 구독 목록을 맞춘다'''
G1 = (RND + f'D={D1}; R="redis-cli -p 6471"; pkill -x redis-cli; sleep 0.2; cp $D/rooms /tmp/.c1_bak; set -- $(seq 1 80 | shuf -n 8); '
      'printf "%s\\n" $1 $2 $3 $4 > $D/rooms; IN="$1 $2 $3 $4"; OUT="$5 $6 $7 $8"; F=$1; : > $D/inbox.log; '
      f'( $D/listen.sh >/dev/null 2>&1 & ); i=0; while [ -z "$($R pubsub channels)" ] && [ $i -lt 40 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.2; '
      'for n in $IN $OUT; do $D/send.sh $n m$r-$n; done; $D/send.sh $F end$r; i=0; '
      'while ! grep -q "end$r" $D/inbox.log && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
      'CH=$($R pubsub channels | sort); NP=$($R pubsub numpat); GOT=$(sort $D/inbox.log); '
      'pkill -x redis-cli; cp /tmp/.c1_bak $D/rooms; ')
b.nt('채팅 서버마다 모든 방의 메시지를 받아서 대부분 버린다',
     f'채팅 서버들은 Redis(`redis-cli -p 6471`) 발행·구독으로 서로 메시지를 나눕니다. 지금은 모든 방의 메시지를 채널 `chat:all` 하나에 보내고(`{D1}/send.sh 방 글`), '
     f'서버마다 `{D1}/listen.sh` 가 그 채널의 메시지를 **모두 받은 뒤** 자기 서버에 붙은 사람이 있는 방(`{D1}/rooms`)의 것만 골라 `inbox.log` 에 씁니다. '
     '서버가 늘수록 서버마다 버릴 메시지를 받느라 바쁩니다.\n\n'
     f'- 지금 상태 확인: `cd {D1}; ./listen.sh & sleep 0.3; for n in $(seq 1 50); do ./send.sh $n hi$n; done; sleep 0.5; wc -l < received.log; cat inbox.log; '
     'redis-cli -p 6471 pubsub channels; pkill -x redis-cli` (50개를 받아 3개만 씁니다. `pubsub channels` 는 지금 누가 구독 중인 채널 목록입니다)\n\n'
     '두 스크립트를 고치세요.\n\n'
     '- `send.sh`: 방마다 채널 `room:방번호` 에 글만 보냅니다(예: `send.sh 17 hi` → 채널 `room:17` 에 `hi`).\n'
     '- `listen.sh`: `rooms` 에 적힌 방들의 채널만 구독하고(패턴 구독은 쓰지 않음), 받은 메시지를 지금과 같은 모양(`방번호 글`)으로 `inbox.log` 에 씁니다.\n\n'
     '`redis-cli -p 6471 subscribe 채널1 채널2 ...` 는 여러 채널을 한 번에 구독하고, 메시지마다 `message`, 채널 이름, 내용을 한 줄씩 찍습니다. '
     '채점은 `rooms` 를 처음 보는 방 번호로 바꾸고 `listen.sh` 를 띄워 구독 목록과 `inbox.log` 를 봅니다.',
     '방 번호 목록 앞에 `room:` 을 붙이는 것은 `sed \'s/^/room:/\' 파일` 로 할 수 있고, `$( )` 로 감싸 구독 명령의 인자로 넘기면 됩니다. '
     '받는 쪽에서는 내용에 방 번호가 더는 없으니, 두 번째 줄(채널 이름)에서 `room:` 을 떼어 방 번호를 얻으세요(`${ch#room:}`).',
     SOL1, S1,
     [chk('이 서버 방들의 채널만 구독한다',
          G1 + 'EXP=$(for n in $IN; do echo room:$n; done | sort); [ "$CH" = "$EXP" ] && [ "$NP" = 0 ]'),
      chk('이 서버 방의 메시지만 빠짐없이 inbox.log 에 쓴다',
          G1 + 'EXP=$( { for n in $IN; do echo "$n m$r-$n"; done; echo "$F end$r"; } | sort); [ "$GOT" = "$EXP" ]')])

# ---------------------------------------------------------------- 2 마지막 접속 시각 묶어 쓰기
D2 = '/srv/lab/c2'
DB2 = f'''#!/bin/sh
# DB 쓰기 흉내. 사용: db.sh 사용자 시각 [사용자 시각 ...]  — 한 번 부르면 DB 쓰기(트랜잭션) 한 번이다
# users.db 에 "사용자 마지막접속시각" 을 고쳐 쓰고, 부를 때마다 writes.log 에 "시각ms 인자수" 를 남긴다
D={D2}
echo "$(date +%s%3N) $#" >> $D/writes.log
while [ $# -ge 2 ]; do
  grep -v "^$1 " $D/users.db > $D/users.db.tmp; echo "$1 $2" >> $D/users.db.tmp; mv $D/users.db.tmp $D/users.db
  shift 2
done
'''
HB2 = f'''#!/bin/sh
# 앱이 30초마다 보내는 하트비트. 사용: heartbeat.sh 사용자
D={D2}
redis-cli -p 6472 set online:$1 1 ex 90 >/dev/null     # 접속 중 표시(90초 동안 하트비트가 없으면 사라짐)
$D/db.sh $1 $(date +%s)                                 # 프로필의 "마지막 접속 n분 전" 용
'''
FLUSH2 = '''#!/bin/sh
# cron 이 1분마다 부른다. 지금은 할 일이 없다.
exit 0
'''
S2 = up('c2', [('db.sh', DB2), ('heartbeat.sh', HB2), ('flush.sh', FLUSH2)],
        redis(6472) + f"; printf 'mina 1765843200\\njun 1765846800\\n' > {D2}/users.db; : > {D2}/writes.log; md5sum {D2}/db.sh > /var/tmp/.lab_c2_md5")
SOL2 = f'''cd {D2}; for i in 1 2 3; do for u in mina jun ari; do ./heartbeat.sh $u; done; done; wc -l < writes.log    # 하트비트 9번에 DB 쓰기 9번
cat > {D2}/heartbeat.sh <<'EOF'
#!/bin/sh
# 앱이 30초마다 보내는 하트비트. 사용: heartbeat.sh 사용자
D={D2}
redis-cli -p 6472 set online:$1 1 ex 90 >/dev/null     # 접속 중 표시(90초 동안 하트비트가 없으면 사라짐)
redis-cli -p 6472 hset lastseen $1 $(date +%s) >/dev/null
EOF
cat > {D2}/flush.sh <<'EOF'
#!/bin/sh
# cron 이 1분마다 부른다. 모아 둔 마지막 접속 시각을 DB 에 한 번에 쓴다.
D={D2}
[ "$(redis-cli -p 6472 hlen lastseen)" -gt 0 ] || exit 0  # 모인 것이 없으면 DB 를 부르지 않는다
redis-cli -p 6472 hgetall lastseen > /tmp/lastseen.txt     # 사용자, 시각이 한 줄씩 번갈아 나온다
$D/db.sh $(cat /tmp/lastseen.txt) || exit 1
redis-cli -p 6472 hdel lastseen $(awk 'NR % 2 == 1' /tmp/lastseen.txt) >/dev/null
EOF
: > writes.log; for i in 1 2 3; do for u in mina jun ari; do ./heartbeat.sh $u; done; done; wc -l < writes.log
./flush.sh; ./flush.sh; cat writes.log users.db

# 하트비트는 접속자 수 x 2번/분 이라, 받을 때마다 DB 에 쓰면 DB 쓰기가 접속자 수에 비례해 늘어난다
# "n분 전" 은 분 단위로만 맞으면 되니, 마지막 값만 Redis 에 덮어쓰고 1분에 한 번 모아서 쓰면 쓰기 횟수가 1분에 한 번으로 준다
# 덮어써도 되는 "마지막 값" 이라, 넘기는 사이에 온 하트비트 하나가 지워져도 30초 뒤 다음 하트비트가 다시 채운다(수를 세는 값이었다면 잃으면 안 된다)'''
G2 = (RND + f'D={D2}; R="redis-cli -p 6472"; A=a$r; B=b$r; md5sum -c --quiet /var/tmp/.lab_c2_md5 >/dev/null 2>&1 || exit 1; '
      '$R hdel lastseen $A $B >/dev/null; w0=$(wc -l < $D/writes.log); '
      f'$D/heartbeat.sh $A; $D/heartbeat.sh $B; sleep 1.1; t=$(date +%s); $D/heartbeat.sh $A; t2=$(date +%s); '
      'w1=$(wc -l < $D/writes.log); ')
b.nt('"마지막 접속 n분 전" 때문에 하트비트마다 DB 에 쓴다',
     f'앱은 30초마다 하트비트를 보내고 `{D2}/heartbeat.sh 사용자` 가 받습니다. 접속 중 표시(`online:사용자`, 90초 만료)는 Redis(`redis-cli -p 6472`)에 쓰는데, '
     f'프로필의 "마지막 접속 n분 전" 을 위해 **하트비트마다 DB 에도 씁니다**(`db.sh` 가 DB 쓰기를 흉내 내며, 부를 때마다 `{D2}/writes.log` 에 한 줄을 남깁니다). '
     '접속자가 늘자 이 쓰기가 DB 를 누릅니다. "n분 전" 은 분 단위로만 맞으면 됩니다.\n\n'
     f'- 지금 상태 확인: `cd {D2}; for i in 1 2 3; do for u in mina jun ari; do ./heartbeat.sh $u; done; done; wc -l < writes.log; cat users.db`\n\n'
     '두 스크립트를 고치세요. `db.sh` 는 고치지 않습니다.\n\n'
     '- `heartbeat.sh`: 접속 중 표시는 지금처럼 두고, DB 대신 Redis 해시 `lastseen` 의 `사용자` 칸에 지금 시각(`date +%s`)을 씁니다. DB 는 부르지 않습니다.\n'
     '- `flush.sh`(cron 이 1분마다 부름): `lastseen` 에 모인 모든 사용자의 시각을 **`db.sh` 한 번**으로 씁니다(`db.sh 사용자1 시각1 사용자2 시각2 ...`). '
     '쓴 사용자는 `lastseen` 에서 지워, 다음 분에는 그 뒤에 하트비트가 온 사람만 씁니다. 모인 것이 없으면 `db.sh` 를 부르지 않습니다.\n\n'
     '채점은 처음 보는 사용자들로 하트비트를 보내고 `flush.sh` 를 두 번 불러 `writes.log`·`users.db`·`lastseen` 을 봅니다.',
     '해시 한 칸 쓰기는 `redis-cli -p 6472 hset 키 칸 값`, 모두 읽기는 `hgetall 키`(터미널이 아니면 칸과 값이 한 줄씩 번갈아 나옴), 칸 지우기는 `hdel 키 칸1 칸2 ...` 입니다. '
     '모인 칸 수는 `hlen 키` 로 봅니다(빈 해시의 `hgetall` 은 빈 줄을 낼 수 있습니다).',
     SOL2, S2,
     [chk('하트비트는 DB 를 부르지 않고, 접속 중 표시는 그대로 90초다',
          G2 + 'ttl=$($R ttl online:$A); $R del online:$A online:$B lastseen >/dev/null; [ "$w1" = "$w0" ] && [ "$ttl" -ge 85 ] && [ "$ttl" -le 90 ]'),
      chk('1분 작업이 모인 시각을 DB 쓰기 한 번으로 넘기고, 넘긴 것은 지운다',
          G2 + f'$D/flush.sh >/dev/null 2>&1; w2=$(wc -l < $D/writes.log); $D/flush.sh >/dev/null 2>&1; w3=$(wc -l < $D/writes.log); '
          'ta=$(awk -v u=$A \'$1 == u { print $2 }\' $D/users.db); tb=$(awk -v u=$B \'$1 == u { print $2 }\' $D/users.db); left=$($R hlen lastseen); '
          'old=$(grep -c "^mina " $D/users.db); $R del online:$A online:$B >/dev/null; '
          '[ "$w2" = $((w1 + 1)) ] && [ "$w3" = "$w2" ] && [ -n "$ta" ] && [ "$ta" -ge "$t" ] && [ "$ta" -le "$t2" ] && [ -n "$tb" ] && [ "$tb" -lt "$t" ] && '
          '[ "$left" = 0 ] && [ "$old" = 1 ]')])

# ---------------------------------------------------------------- 3 5천 명 방의 읽음 수
D3 = '/srv/lab/c3'
READ3 = '''#!/bin/sh
# 앱이 화면에 보인 마지막 메시지 번호를 알린다. 사용: read.sh 방 사용자 메시지번호
R="redis-cli -p 6473"
prev=$($R hget lastread:$1 $2); prev=${prev:-0}
i=$((prev + 1))
while [ $i -le $3 ]; do
  $R sadd readers:$1:$i $2 >/dev/null          # 메시지마다 읽은 사람 집합에 넣는다
  i=$((i + 1))
done
$R hset lastread:$1 $2 $3 >/dev/null           # 사람마다 어디까지 읽었는지
'''
COUNT3 = '''#!/bin/sh
# 메시지 옆에 보일 "읽음 n명". 사용: count.sh 방 메시지번호
redis-cli -p 6473 scard readers:$1:$2
'''
S3 = up('c3', [('read.sh', READ3), ('count.sh', COUNT3)],
        redis(6473) + "; redis-cli -p 6473 hset lastread:42 $(awk 'BEGIN { srand(42); for (i = 1; i <= 5000; i++) printf \"u%d %d \", i, 11000 + int(rand() * 1000) }') >/dev/null")
SOL3 = f'''cd {D3}; redis-cli -p 6473 hlen lastread:42; redis-cli -p 6473 dbsize
./read.sh 42 u7 $(( $(redis-cli -p 6473 hget lastread:42 u7) + 200 )); redis-cli -p 6473 dbsize    # 한 사람이 한 번 알렸는데 키가 200개 늘었다
redis-cli -p 6473 --scan --pattern 'readers:*' | xargs redis-cli -p 6473 del
cat > {D3}/read.sh <<'EOF'
#!/bin/sh
# 앱이 화면에 보인 마지막 메시지 번호를 알린다. 사용: read.sh 방 사용자 메시지번호
R="redis-cli -p 6473"
prev=$($R hget lastread:$1 $2); prev=${{prev:-0}}
[ "$3" -gt "$prev" ] || exit 0                 # 위로 스크롤해 옛 메시지를 본 것은 읽은 위치를 되돌리지 않는다
$R hset lastread:$1 $2 $3 >/dev/null
EOF
cat > {D3}/count.sh <<'EOF'
#!/bin/sh
# 메시지 옆에 보일 "읽음 n명". 사용: count.sh 방 메시지번호
redis-cli -p 6473 hvals lastread:$1 | awk -v m=$2 '$1 + 0 >= m + 0 {{ n++ }} END {{ print n + 0 }}'
EOF
./count.sh 42 11500; ./read.sh 42 u7 9; redis-cli -p 6473 hget lastread:42 u7; redis-cli -p 6473 dbsize

# 메시지마다 읽은 사람을 쓰면 쓰기가 (사람 수 x 읽은 메시지 수)로 늘어난다. 메시지 번호가 방 안에서 차례로 늘면 "어디까지 읽었나" 번호 하나로 충분하다
# n번 메시지를 읽은 사람 = 읽은 번호가 n 이상인 사람. 화면에 보일 때만 세면 된다
# 번호는 숫자로 비교한다(awk 의 + 0). 문자열로 비교하면 "9" 가 "10" 보다 커 보인다'''
G3 = (RND + f'D={D3}; R="redis-cli -p 6473"; K=lastread:t$r; '
      "awk -v s=$r 'BEGIN { srand(s % 100000); for (i = 1; i <= 5000; i++) { v = (i % 50 == 0) ? 1 + int(rand() * 12) : 80 + int(rand() * 1950); printf \"u%d %d\\n\", i, v } }' > /tmp/.c3_v; "
      '$R hset $K $(cat /tmp/.c3_v) >/dev/null; '
      "tru() { awk -v m=$1 '$2 + 0 >= m + 0 { n++ } END { print n + 0 }' /tmp/.c3_v; }; ")
b.nt('5천 명 공지방에서 읽을 때마다 메시지마다 한 줄씩 쓴다',
     f'방 메시지마다 "읽음 n명" 을 보여 줍니다. 지금 `{D3}/read.sh 방 사용자 번호` 는 사용자가 읽은 위치를 알릴 때마다 그 사이 **메시지마다** 읽은 사람 집합(`readers:방:번호`)에 '
     f'사용자를 넣고, `{D3}/count.sh 방 번호` 는 그 집합의 크기를 셉니다. 5천 명 공지방에서는 한 사람이 스크롤만 해도 수백 번을 씁니다. '
     '사람마다 어디까지 읽었는지(`lastread:방` 해시, 칸 = 사용자, 값 = 읽은 메시지 번호)는 이미 쓰고 있고, 메시지 번호는 방 안에서 차례로 늘어납니다.\n\n'
     f'- 지금 상태 확인: `cd {D3}; redis-cli -p 6473 hlen lastread:42; redis-cli -p 6473 dbsize; '
     './read.sh 42 u7 $(( $(redis-cli -p 6473 hget lastread:42 u7) + 200 )); redis-cli -p 6473 dbsize` (방 42 에 5천 명. 한 번 알렸는데 키가 200개 늘어납니다)\n\n'
     '두 스크립트를 고치세요. Redis 는 `redis-cli -p 6473` 입니다.\n\n'
     '- `read.sh`: `lastread:방` 의 그 사용자 값만 고칩니다. 알린 번호가 지금 값보다 **클 때만** 바꿉니다(위로 스크롤해 옛 메시지를 본 것은 되돌리지 않음). '
     '`readers:*` 키는 만들지 않습니다.\n'
     '- `count.sh`: `lastread:방` 에서 읽은 번호가 그 메시지 번호 **이상**인 사람 수를 숫자 하나로 출력합니다.\n\n'
     '채점은 처음 보는 방에 5천 명의 읽은 번호(자릿수가 섞임)를 넣고 여러 번호로 세어 보고, 앞으로·뒤로 읽음을 알려 봅니다.',
     '해시의 값만 모두 꺼내는 것은 `hvals 키` 입니다. 꺼낸 값들 중 기준 이상인 줄 수는 `awk` 로 셀 수 있는데, 값은 문자열로 읽히니 `$1 + 0 >= m + 0` 처럼 숫자로 바꿔 비교하세요. '
     '`read.sh` 에서 값을 비교할 때는 아직 값이 없는 사용자(빈 값)를 0 으로 보세요.',
     SOL3, S3,
     [chk('읽은 번호로 "읽음 n명" 을 센다',
          G3 + 'ok=1; for m in 9 10 99 100 $((150 + r % 1700)) 1000 1500 1999; do [ "$(timeout 5 $D/count.sh t$r $m)" = "$(tru $m)" ] || ok=0; done; '
          '$R del $K >/dev/null; [ $ok = 1 ]'),
      chk('읽은 번호는 앞으로만 가고, 메시지마다 쓰지 않는다',
          G3 + 'v=$(awk \'$1 == "u77" { print $2 }\' /tmp/.c3_v); '
          'timeout 5 $D/read.sh t$r u77 $((v + 30)) >/dev/null 2>&1; a=$($R hget $K u77); timeout 5 $D/read.sh t$r u77 $((v - 5)) >/dev/null 2>&1; b2=$($R hget $K u77); '
          'timeout 5 $D/read.sh t$r new$r 7 >/dev/null 2>&1; c=$($R hget $K new$r); timeout 5 $D/read.sh t$r new$r 12 >/dev/null 2>&1; d=$($R hget $K new$r); '
          'k=$($R --scan --pattern "readers:t$r:*" | wc -l); $R del $K >/dev/null; '
          '[ "$a" = $((v + 30)) ] && [ "$b2" = $((v + 30)) ] && [ "$c" = 7 ] && [ "$d" = 12 ] && [ "$k" = 0 ]')])

# ---------------------------------------------------------------- 4 HAProxy 뒤 WebSocket
D4 = '/srv/lab/c4'
C4 = f'{D4}/haproxy.cfg'
CFG4 = '''defaults
    mode http
    timeout connect 1s
    timeout client 2s
    timeout server 2s

frontend chat
    bind 127.0.0.1:8474
    default_backend ws

backend ws
    server s1 127.0.0.1:7474
'''
WS4 = r'''# 채팅 서버 흉내: WebSocket 업그레이드 요청이면 101 로 답한 뒤 받은 줄마다 "echo 줄" 을 돌려주고, 일반 요청이면 200 ok
use strict; use IO::Socket::INET;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $ARGV[0], Listen => 64, ReuseAddr => 1) or die "listen: $!";
$SIG{CHLD} = 'IGNORE';
while (my $c = $s->accept) {
  if (fork) { close $c; next }
  $c->autoflush(1); my $req = '';
  while (my $l = <$c>) { $req .= $l; last if $l =~ /^\r?\n$/ }
  if ($req =~ /^Upgrade:\s*websocket/mi) {
    print $c "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=\r\n\r\n";
    while (my $l = <$c>) { print $c "echo $l" }
  } else {
    print $c "HTTP/1.1 200 OK\r\nContent-Length: 3\r\nConnection: close\r\n\r\nok\n";
  }
  close $c; exit 0;
}
'''
CLI4 = r'''# 앱 흉내. 사용: wsping.pl 쉬는초   — HAProxy(8474)로 WebSocket 을 열고, 쉬는초 동안 조용히 있다가 ping 을 보내 답이 오는지 본다
#           wsping.pl idle            — 연결만 하고 아무것도 보내지 않을 때 몇 초 만에 끊기는지 본다
use strict; use IO::Socket::INET; use IO::Select; use Time::HiRes qw(time sleep);
my $arg = $ARGV[0] // 3;
my $c = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => 8474, Timeout => 2) or do { print "connect failed\n"; exit 1 };
$c->autoflush(1); my $sel = IO::Select->new($c);
if ($arg eq 'idle') { my $t = time; my $buf; while ($sel->can_read(6)) { last unless sysread($c, $buf, 4096) } printf "closed after %.1fs\n", time - $t; exit }
print $c "GET /chat HTTP/1.1\r\nHost: example.com\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n";
my $head = ''; while ($sel->can_read(2)) { my $buf; last unless sysread($c, $buf, 4096); $head .= $buf; last if $head =~ /\r\n\r\n/ }
unless ($head =~ m{^HTTP/1\.1 101}) { print "upgrade failed\n"; exit 1 }
sleep $arg;
print $c "ping\n";
my $r = ''; while ($sel->can_read(2)) { my $buf; last unless sysread($c, $buf, 4096); $r .= $buf; last if $r =~ /\n/ }
print $r =~ /^echo ping/ ? "alive after ${arg}s quiet\n" : "closed (no answer after ${arg}s quiet)\n";
'''
START4 = f"haproxy -D -f {C4} -p /run/haproxy-c4.pid"
S4 = up('c4', [('haproxy.cfg', CFG4), ('ws.pl', WS4), ('wsping.pl', CLI4)],
        f"[ -f /run/haproxy-c4.pid ] && kill $(cat /run/haproxy-c4.pid) 2>/dev/null; pkill -f '^perl {D4}/ws.pl' 2>/dev/null; sleep 0.3; "
        f"nohup perl {D4}/ws.pl 7474 >/dev/null 2>&1 & {START4}; i=0; while ! nc -z 127.0.0.1 8474 2>/dev/null && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done")
SOL4 = f'''cd {D4}; cat haproxy.cfg; perl wsping.pl 1; perl wsping.pl 4; perl wsping.pl idle    # 4초 조용하면 끊긴다
sed -i 's/^    timeout server 2s$/    timeout server 2s\\n    timeout tunnel 1h/' {C4}
cat {C4}
haproxy -c -f {C4} && haproxy -D -f {C4} -p /run/haproxy-c4.pid -sf $(cat /run/haproxy-c4.pid)
sleep 0.5; perl wsping.pl 4; perl wsping.pl idle; curl -s http://127.0.0.1:8474/

# 연결이 101 로 WebSocket 이 되면 HAProxy 는 그 연결을 통로(tunnel)로 보고, 그 뒤로는 timeout client·server 대신 timeout tunnel 을 쓴다
# timeout client 를 1시간으로 올려도 WebSocket 은 살지만, 요청을 보내지 않고 붙어만 있는 연결도 1시간씩 살아 연결 자리를 차지한다
# 그래서 일반 요청 한도는 짧게 두고 tunnel 만 길게 둔다. 앱은 tunnel 보다 짧은 간격으로 하트비트를 보내 중간 장비가 끊지 않게 한다'''
CLIB = base64.b64encode(CLI4.encode()).decode()
G4 = (f'echo {CLIB} | base64 -d > /tmp/.c4_cli.pl; haproxy -c -q -f {C4} || exit 1; ')
SEC4 = ("awk '$1 == \"timeout\" && $2 == \"tunnel\" { v = $3; n = v + 0; u = v; sub(/^[0-9]+/, \"\", u); "
        "s = (u == \"ms\") ? n / 1000 : (u == \"m\") ? n * 60 : (u == \"h\") ? n * 3600 : (u == \"d\") ? n * 86400 : (u == \"s\") ? n : n / 1000; if (s > m) m = s } END { exit !(m >= 60) }' " + C4)
b.nt('HAProxy 뒤의 채팅 WebSocket 이 조금만 조용해도 끊긴다',
     f'채팅 앱은 HAProxy(`127.0.0.1:8474`, 설정 `{C4}`)를 거쳐 채팅 서버에 WebSocket 으로 붙습니다. 그런데 대화가 잠깐 멈추면 연결이 끊겨 앱이 다시 붙느라 바쁩니다. '
     '설정의 `timeout client`·`timeout server` 는 일반 HTTP 요청을 기다리는 한도인데, WebSocket 처럼 오래 열어 두는 연결에도 그대로 걸리고 있습니다. '
     '(실습에서는 시간을 줄였습니다: 일반 요청 한도 2초, 앱이 조용히 있는 시간 4초)\n\n'
     f'- 지금 상태 확인: `cd {D4}; perl wsping.pl 1; perl wsping.pl 4; perl wsping.pl idle` '
     '(`wsping.pl 초` 는 WebSocket 을 열고 그 초만큼 조용히 있다가 ping 을 보냅니다. `idle` 은 요청 없이 붙어만 있으면 몇 초 만에 끊기는지 봅니다)\n\n'
     '설정을 고쳐 다음을 지키게 하세요.\n\n'
     '- WebSocket 으로 바뀐 연결은 **1분 넘게**(예: 1시간) 조용해도 끊기지 않습니다.\n'
     '- 일반 요청 한도(`timeout client`·`timeout server` 2초)는 그대로 둡니다. 요청을 보내지 않고 붙어만 있는 연결은 지금처럼 2초쯤에 끊겨야 합니다.\n\n'
     f'고친 뒤 `haproxy -c -f {C4}` 로 검사하고, `haproxy -D -f {C4} -p /run/haproxy-c4.pid -sf $(cat /run/haproxy-c4.pid)` 로 다시 띄웁니다'
     '(새 프로세스가 설정을 읽고, 옛 프로세스는 붙은 연결이 끝나면 나갑니다).',
     'HAProxy 는 응답이 `101 Switching Protocols` 로 오면 그 연결을 양쪽으로 흘려보내는 통로로 다룹니다. 통로가 된 연결에만 쓰이는 timeout 이 따로 있습니다. '
     '`defaults` 나 `backend` 에 한 줄 더하면 되고, 값에는 `1h` 처럼 단위를 붙일 수 있습니다.',
     SOL4, S4,
     [chk('WebSocket 으로 바뀐 연결은 조용해도 끊기지 않는다(설정 1분 이상)',
          G4 + SEC4 + ' && perl /tmp/.c4_cli.pl 4 | grep -q "^alive"'),
      chk('요청 없이 붙어만 있는 연결은 지금처럼 곧 끊긴다',
          G4 + 's=$(perl /tmp/.c4_cli.pl idle | sed -n "s/^closed after \\([0-9.]*\\)s$/\\1/p"); [ -n "$s" ] && awk -v s=$s \'BEGIN { exit !(s >= 1 && s <= 3.5) }\''),
      chk('일반 요청은 지금처럼 응답한다', 'G=$(curl -s -m 3 http://127.0.0.1:8474/); [ "$G" = ok ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('방마다 채널을 두면 구독은 언제 맞추나',
         '1번 실습처럼 채팅 서버가 자기에게 붙은 사람이 있는 방의 채널(`room:방번호`)만 구독합니다. 사람들은 하루 종일 붙었다 떨어지고 방을 드나듭니다. '
         '서버의 구독 목록을 언제 바꾸는 것이 맞을까요?',
         '그 서버에 그 방 사람이 "하나도 없다가 생길 때" 와 "있다가 하나도 없어질 때" 를 생각해 보세요.',
         ['첫 사람이 이 서버에 붙을 때 구독하고, 마지막 사람이 떨어질 때 푼다',
          '서버가 뜰 때 모든 방을 한 번에 구독해 두고, 그 뒤로는 바꾸지 않는다',
          '사람이 붙거나 떨어질 때마다 그 방의 구독을 풀었다가 다시 구독한다',
          '1분마다 붙은 사람 목록을 보고 구독 목록 전체를 지웠다가 다시 만든다'], 0,
         '구독은 "이 서버에 이 방 사람이 한 명 이상 있다" 는 동안만 필요합니다. 그래서 방마다 이 서버에 붙은 사람 수를 세어 0→1 일 때 SUBSCRIBE, 1→0 일 때 UNSUBSCRIBE 합니다. '
         '모든 방을 구독하면 채널 하나와 다를 게 없고, 드나들 때마다 풀었다 다시 하면 그 사이의 메시지를 놓치며, 1분마다 다시 만들면 새로 들어온 사람이 최대 1분 동안 메시지를 못 받습니다.')
b.fill('n번 메시지를 읽은 사람 세기',
       '3번 실습처럼 `lastread:42` 해시에 사람마다 읽은 메시지 번호가 있습니다. 메시지 1200 번을 읽은 사람 수를 세려 합니다. 빈칸을 채우세요.',
       '메시지 번호는 방 안에서 차례로 늘어납니다. 1200 번까지 읽은 사람과 그보다 더 읽은 사람을 떠올려 보세요.',
       "redis-cli -p 6473 hvals lastread:42 | awk '$1 + 0 {0} 1200' | wc -l",
       ['>=', '>', '==', '<='], [0],
       '1200 번을 읽은 사람은 읽은 번호가 1200 인 사람과, 그보다 뒤까지 읽은 사람(1201 이상) 모두입니다. 그래서 `>=` 입니다. '
       '`>` 는 딱 1200 까지 읽은 사람을 빼고, `==` 는 더 읽은 사람을 빼며, `<=` 는 아직 못 읽은 사람까지 셉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cd /srv/lab/c1; cat rooms
cd /srv/lab/c1; ./listen.sh & sleep 0.3; for n in $(seq 1 50); do ./send.sh $n hi$n; done; sleep 0.5
cd /srv/lab/c1 && wc -l < received.log; cat inbox.log; redis-cli -p 6471 pubsub channels    # 50개를 받아 3개만 쓴다
cd /srv/lab/c1 && pkill -x redis-cli; rm -f received.log; : > inbox.log

# 모두가 듣는 채널 하나 대신 방마다 다른 채널로 보낸다
```edit /srv/lab/c1/send.sh
 # 채팅 서버가 받은 메시지를 다른 서버들에 알린다. 사용: send.sh 방번호 글(공백 없이)
-redis-cli -p 6471 publish chat:all "$1 $2" >/dev/null
+redis-cli -p 6471 publish "room:$1" "$2" >/dev/null
```

# 이 서버에 있는 방의 채널만 구독한다. 방 번호는 받은 채널 이름에서 떼어 낸다
```edit /srv/lab/c1/listen.sh
 D=/srv/lab/c1
-redis-cli -p 6471 subscribe chat:all | while read -r kind; read -r ch; read -r msg; do
+redis-cli -p 6471 subscribe $(sed 's/^/room:/' $D/rooms) | while read -r kind; read -r ch; read -r msg; do
   [ "$kind" = message ] || continue
   echo x >> $D/received.log                   # 받은 메시지 수 기록
-  room=${msg%% *}
-  grep -qx "$room" $D/rooms || continue       # 이 서버와 상관없는 방은 버린다
-  echo "$msg" >> $D/inbox.log
+  echo "${ch#room:} $msg" >> $D/inbox.log
 done
```

cd /srv/lab/c1; ./listen.sh & sleep 0.3; for n in $(seq 1 50); do ./send.sh $n hi$n; done; sleep 0.5
cd /srv/lab/c1 && wc -l < received.log; cat inbox.log; redis-cli -p 6471 pubsub channels
pkill -x redis-cli

# 채널 하나에 모두 보내면 Redis 는 모든 서버에 모든 메시지를 보내고, 서버마다 대부분을 받아서 버린다(서버 수 x 메시지 수)
# 방마다 채널을 두고 자기 방만 구독하면, 메시지는 그 방 사람이 붙은 서버에만 간다
# 실제 서버는 방에 그 서버의 첫 사람이 들어올 때 SUBSCRIBE, 마지막 사람이 나갈 때 UNSUBSCRIBE 해서 구독 목록을 맞춘다''',
    2: '''cd /srv/lab/c2; for i in 1 2 3; do for u in mina jun ari; do ./heartbeat.sh $u; done; done; wc -l < writes.log    # 하트비트 9번에 DB 쓰기 9번

# 하트비트마다 DB 에 쓰지 말고 Redis 해시에 마지막 시각만 적어 둔다
```edit /srv/lab/c2/heartbeat.sh
 redis-cli -p 6472 set online:$1 1 ex 90 >/dev/null     # 접속 중 표시(90초 동안 하트비트가 없으면 사라짐)
-$D/db.sh $1 $(date +%s)                                 # 프로필의 "마지막 접속 n분 전" 용
+redis-cli -p 6472 hset lastseen $1 $(date +%s) >/dev/null
```

# 모인 것을 한 번에 DB 에 쓰고, 쓴 사용자만 해시에서 지운다
```edit /srv/lab/c2/flush.sh
 #!/bin/sh
-# cron 이 1분마다 부른다. 지금은 할 일이 없다.
-exit 0
+# cron 이 1분마다 부른다. 모아 둔 마지막 접속 시각을 DB 에 한 번에 쓴다.
+D=/srv/lab/c2
+[ "$(redis-cli -p 6472 hlen lastseen)" -gt 0 ] || exit 0  # 모인 것이 없으면 DB 를 부르지 않는다
+redis-cli -p 6472 hgetall lastseen > /tmp/lastseen.txt     # 사용자, 시각이 한 줄씩 번갈아 나온다
+$D/db.sh $(cat /tmp/lastseen.txt) || exit 1
+redis-cli -p 6472 hdel lastseen $(awk 'NR % 2 == 1' /tmp/lastseen.txt) >/dev/null
```

cd /srv/lab/c2 && : > writes.log; for i in 1 2 3; do for u in mina jun ari; do ./heartbeat.sh $u; done; done; wc -l < writes.log
cd /srv/lab/c2 && ./flush.sh; ./flush.sh; cat writes.log users.db

# 하트비트는 접속자 수 x 2번/분 이라, 받을 때마다 DB 에 쓰면 DB 쓰기가 접속자 수에 비례해 늘어난다
# "n분 전" 은 분 단위로만 맞으면 되니, 마지막 값만 Redis 에 덮어쓰고 1분에 한 번 모아서 쓰면 쓰기 횟수가 1분에 한 번으로 준다
# 덮어써도 되는 "마지막 값" 이라, 넘기는 사이에 온 하트비트 하나가 지워져도 30초 뒤 다음 하트비트가 다시 채운다(수를 세는 값이었다면 잃으면 안 된다)''',
    3: '''cd /srv/lab/c3; redis-cli -p 6473 hlen lastread:42; redis-cli -p 6473 dbsize
cd /srv/lab/c3 && ./read.sh 42 u7 $(( $(redis-cli -p 6473 hget lastread:42 u7) + 200 )); redis-cli -p 6473 dbsize    # 한 사람이 한 번 알렸는데 키가 200개 늘었다
redis-cli -p 6473 --scan --pattern 'readers:*' | xargs redis-cli -p 6473 del

# 메시지마다 적지 말고 사람마다 "어디까지 읽었는지" 하나만 적는다
```edit /srv/lab/c3/read.sh
 prev=$($R hget lastread:$1 $2); prev=${prev:-0}
-i=$((prev + 1))
-while [ $i -le $3 ]; do
-  $R sadd readers:$1:$i $2 >/dev/null          # 메시지마다 읽은 사람 집합에 넣는다
-  i=$((i + 1))
-done
-$R hset lastread:$1 $2 $3 >/dev/null           # 사람마다 어디까지 읽었는지
+[ "$3" -gt "$prev" ] || exit 0                 # 위로 스크롤해 옛 메시지를 본 것은 읽은 위치를 되돌리지 않는다
+$R hset lastread:$1 $2 $3 >/dev/null
```

# 읽은 위치가 이 메시지 번호 이상인 사람을 센다
```edit /srv/lab/c3/count.sh
 # 메시지 옆에 보일 "읽음 n명". 사용: count.sh 방 메시지번호
-redis-cli -p 6473 scard readers:$1:$2
+redis-cli -p 6473 hvals lastread:$1 | awk -v m=$2 '$1 + 0 >= m + 0 { n++ } END { print n + 0 }'
```

cd /srv/lab/c3 && ./count.sh 42 11500; ./read.sh 42 u7 9; redis-cli -p 6473 hget lastread:42 u7; redis-cli -p 6473 dbsize

# 메시지마다 읽은 사람을 쓰면 쓰기가 (사람 수 x 읽은 메시지 수)로 늘어난다. 메시지 번호가 방 안에서 차례로 늘면 "어디까지 읽었나" 번호 하나로 충분하다
# n번 메시지를 읽은 사람 = 읽은 번호가 n 이상인 사람. 화면에 보일 때만 세면 된다
# 번호는 숫자로 비교한다(awk 의 + 0). 문자열로 비교하면 "9" 가 "10" 보다 커 보인다''',
    4: '''cd /srv/lab/c4; cat haproxy.cfg; perl wsping.pl 1; perl wsping.pl 4; perl wsping.pl idle    # 4초 조용하면 끊긴다

# WebSocket 처럼 계속 열어 두는 연결에는 timeout tunnel 이 쓰인다. 1시간으로 준다
```edit /srv/lab/c4/haproxy.cfg
     timeout server 2s
+    timeout tunnel 1h
 
```

cat /srv/lab/c4/haproxy.cfg
haproxy -c -f /srv/lab/c4/haproxy.cfg && haproxy -D -f /srv/lab/c4/haproxy.cfg -p /run/haproxy-c4.pid -sf $(cat /run/haproxy-c4.pid)
cd /srv/lab/c4 && sleep 0.5; perl wsping.pl 4; perl wsping.pl idle; curl -s http://127.0.0.1:8474/

# 연결이 101 로 WebSocket 이 되면 HAProxy 는 그 연결을 통로(tunnel)로 보고, 그 뒤로는 timeout client·server 대신 timeout tunnel 을 쓴다
# timeout client 를 1시간으로 올려도 WebSocket 은 살지만, 요청을 보내지 않고 붙어만 있는 연결도 1시간씩 살아 연결 자리를 차지한다
# 그래서 일반 요청 한도는 짧게 두고 tunnel 만 길게 둔다. 앱은 tunnel 보다 짧은 간격으로 하트비트를 보내 중간 장비가 끊지 않게 한다'''
})

if __name__ == '__main__':
    preview(b)
