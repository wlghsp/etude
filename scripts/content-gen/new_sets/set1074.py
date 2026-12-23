import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1074: 시스템 설계 단원 89(알림과 이벤트 전달) 실습 2 — 진짜 Redis 로 알림 발송 운영. 871 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 89 는 16%(퀴즈 869·870, 실습 871).
#   번호 1070~1099 (1050~1059 소진, 1063~1069 는 OpenStack 몫).
# 비교한 세트: 869(아웃박스·두 번 보냄·늦게 온 이벤트·좋아요 200개·수신 거부 퀴즈), 870(없는 토큰 30%·꺼진 휴대폰·광고 뒤에 밀린 인증 번호·묶어 보내기 퀴즈),
#   871(아웃박스·이벤트 번호로 순서·수신 거부, 셸 앱), 1040(미들웨어: Redis Stream 소비자 그룹), 1053(Redis 리스트 작업 큐).
#   겹치지 않게: 인증 번호가 광고 뒤에 밀리지 않게 BRPOP 키 순서로 우선순위 주기, 발송 결과의 "없는 토큰" 을 기기 목록에서 지우기,
#   꺼져 있던 휴대폰이 다시 붙을 때 마지막으로 받은 뒤의 알림만 받기(Stream XRANGE 배타 시작), 좋아요 알림을 10분 묶음으로 세기를 다룬다.
# 샌드박스 linux(etude-linux, redis 6.0). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6441
R = f'redis-cli -p {PORT}'

def up(files=(), body=''):
    s = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + '; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1074, '알림 발송 실습 2: 인증 번호 먼저 보내기, 없는 토큰 지우기, 꺼졌던 휴대폰의 밀린 알림, 좋아요 묶어 세기',
               '진짜 Redis 로 알림 발송을 운영합니다. 광고 수만 건 뒤에 로그인 인증 번호가 밀리지 않게 큐에 우선순위를 주고, 발송 결과에서 "없는 토큰" 을 골라 기기 목록에서 지우고, '
               '꺼져 있던 휴대폰이 다시 붙을 때 마지막으로 받은 뒤의 알림만 이어 받게 하고, 좋아요 알림을 10분 묶음으로 세어 한 번에 보냅니다.',
               'linux', '시스템 설계', 89, 0, '🔔',
               [{"title": "Redis BRPOP (여러 키의 순서)", "url": "https://redis.io/docs/latest/commands/brpop/"},
                {"title": "Redis XRANGE (배타 범위)", "url": "https://redis.io/docs/latest/commands/xrange/"},
                {"title": "Firebase: 오래된 등록 토큰 관리", "url": "https://firebase.google.com/docs/cloud-messaging/manage-tokens"}], 1074)
b.use_case = '푸시 알림이 밀리거나, 죽은 토큰으로 계속 보내거나, 다시 켠 휴대폰이 알림을 놓치거나, 알림이 너무 잦을 때 Redis 명령 몇 줄로 고칠 수 있어요.'

# 1 인증 번호 먼저
WORKER1 = (f"#!/bin/sh\n# 발송 작업자. 큐에서 하나씩 꺼내 보낸다(여기서는 sent.log 에 적는다). 사용: worker.sh 처리할개수\nR=\"{R}\"\n"
           "n=0\nwhile [ $n -lt $1 ]; do\n"
           "  m=$($R brpop push:all 1 | tail -1)\n"
           "  [ -z \"$m\" ] && break\n"
           "  echo \"$m\" >> /srv/lab/sent.log\n  n=$((n+1))\ndone\n")
ENQ1 = (f"#!/bin/sh\n# 알림 넣기. 사용: enqueue.sh 종류(auth|ad) 내용\nR=\"{R}\"\n"
        "$R lpush push:all \"$1:$2\" >/dev/null\n")
S1 = up([('worker.sh', WORKER1), ('enqueue.sh', ENQ1)])
CHK1 = (f"{R} del push:all push:auth push:ad >/dev/null; : > /srv/lab/sent.log; "
        "for i in $(seq 1 300); do /srv/lab/enqueue.sh ad sale$i; done; c=code$(date +%N); /srv/lab/enqueue.sh auth $c; /srv/lab/worker.sh 3 >/dev/null 2>&1; ")
b.nt('광고 수백 건 뒤에 인증 번호가 밀린다: 큐에 우선순위 주기',
     f'알림은 `/srv/lab/enqueue.sh 종류 내용` 으로 큐에 넣고, `/srv/lab/worker.sh 개수` 가 꺼내 보냅니다(보낸 것은 `/srv/lab/sent.log`). 지금은 광고(`ad`)와 로그인 인증 번호(`auth`)가 한 큐 `push:all` 을 써서, 광고 300건 뒤에 온 인증 번호는 광고 300건이 다 나간 뒤에야 나갑니다.\n\n'
     f'두 스크립트를 고쳐서 종류마다 다른 큐(`push:auth`, `push:ad`)에 넣고, 작업자는 **인증 번호가 있으면 언제나 먼저** 꺼내게 하세요. 광고도 인증 번호가 없을 때는 나가야 합니다. 보낸 기록의 모양(`종류:내용`)은 그대로 둡니다. Redis 는 `{R}` 입니다.',
     '`BRPOP 키1 키2 ... 대기초` 는 **앞에 적은 키부터** 확인해 원소가 있는 첫 키에서 꺼냅니다. 결과는 두 줄(키 이름, 값)이라 `tail -1` 로 값만 씁니다. 넣는 쪽은 `push:$1` 에 넣으면 됩니다.',
     "sed -i 's/lpush push:all/lpush push:$1/' /srv/lab/enqueue.sh\nsed -i 's/brpop push:all 1/brpop push:auth push:ad 1/' /srv/lab/worker.sh\n"
     "for i in $(seq 1 50); do /srv/lab/enqueue.sh ad sale$i; done; /srv/lab/enqueue.sh auth 123456\n/srv/lab/worker.sh 2; cat /srv/lab/sent.log\n\n"
     "# 한 큐를 쓰면 급한 알림도 앞 줄을 다 기다린다. 종류별 큐를 두고 작업자가 급한 큐부터 보게 하거나, 급한 알림만 맡는 작업자를 따로 둔다. 광고만 계속 밀리는 일이 없도록 비율을 정하기도 한다",
     S1,
     [chk('광고 300건 뒤에 넣은 인증 번호가 첫 번째로 나간다', CHK1 + '[ "$(head -1 /srv/lab/sent.log)" = "auth:$c" ]'),
      chk('인증 번호가 없으면 광고가 넣은 순서대로 나간다', CHK1 + '[ "$(sed -n 2,3p /srv/lab/sent.log | paste -sd,)" = "ad:sale1,ad:sale2" ]'),
      chk('종류마다 다른 큐에 들어간다', f'{R} del push:all push:auth push:ad >/dev/null; /srv/lab/enqueue.sh ad x; /srv/lab/enqueue.sh auth y; [ "$({R} llen push:ad)" = 1 ] && [ "$({R} llen push:auth)" = 1 ] && [ "$({R} exists push:all)" = 0 ]')])

# 2 없는 토큰 지우기
S2 = up(body=f'R="{R}"\n' + r'''n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 20 + 30 ))
for u in $(seq 1 $n); do
  for d in 1 2 3; do
    t=tok$(od -An -tx4 -N4 /dev/urandom | tr -d ' ')
    $R sadd devices:u$u $t >/dev/null
    r=$(od -An -tu1 -N1 /dev/urandom | tr -d ' ')
    if [ $r -lt 70 ]; then st="error=Unregistered"; echo "u$u $t" >> /srv/.lab_dead
    elif [ $r -lt 90 ]; then st="error=Unavailable"
    else st="ok"; fi
    echo "$(date +%s) user=u$u token=$t $st" >> send.log
  done
done
touch /srv/.lab_dead
$R keys 'devices:*' | sort > /srv/.lab_keys
for k in $($R keys 'devices:*'); do echo "$k $($R scard $k)"; done | sort > /srv/.lab_before
''')
b.nt('발송 결과의 "없는 토큰" 을 기기 목록에서 지우기',
     f'사용자마다 기기 토큰이 Redis 집합 `devices:사용자` 에 있습니다. 지난번 보낸 푸시의 결과 `/srv/lab/send.log`(`시각 user=사용자 token=토큰 결과`)를 보니 상당수가 `error=Unregistered`(앱을 지웠거나 토큰이 바뀜)입니다. 이런 토큰으로 계속 보내면 발송 시간과 비용만 듭니다.\n\n'
     f'`error=Unregistered` 인 토큰을 그 사용자의 집합에서 모두 지우세요. `error=Unavailable`(잠깐 연결 안 됨)이나 `ok` 인 토큰은 남겨야 합니다. Redis 는 `{R}` 입니다.',
     '`grep \'error=Unregistered$\' 파일` 로 고른 줄에서 `user=` 와 `token=` 값을 `sed` 로 뽑아 `SREM devices:사용자 토큰` 을 돌립니다. 줄이 많으면 명령을 만들어 `redis-cli` 에 파이프로 한 번에 넣을 수 있습니다.',
     f"grep 'error=Unregistered$' /srv/lab/send.log | sed 's/.* user=\\([^ ]*\\) token=\\([^ ]*\\) .*/SREM devices:\\1 \\2/' | {R} >/dev/null\n"
     f"{R} scard devices:u1\n\n"
     "# 'Unregistered' 는 다시 보내도 영영 안 되는 오류라 바로 지우고, 'Unavailable' 처럼 잠깐의 오류는 나중에 다시 보낸다. 오래 안 쓴 토큰도 주기적으로 정리한다",
     S2,
     [chk('Unregistered 토큰이 모두 지워졌다', f'while read u t; do [ "$({R} sismember devices:$u $t)" = 0 ] || exit 1; done < /srv/.lab_dead'),
      chk('나머지 토큰은 그대로다',
          f'for k in $(cut -d" " -f1 /srv/.lab_before); do u=${{k#devices:}}; d=$(grep -c "^$u " /srv/.lab_dead); echo "$k $(( $(grep "^$k " /srv/.lab_before | cut -d" " -f2) - d ))"; done > /tmp/.exp2; '
          f'for k in $(cut -d" " -f1 /srv/.lab_before); do echo "$k $({R} scard $k)"; done > /tmp/.got2; r=0; cmp -s /tmp/.exp2 /tmp/.got2 || r=1; rm -f /tmp/.exp2 /tmp/.got2; [ $r = 0 ]')])

# 3 꺼졌던 휴대폰의 밀린 알림
FETCH3 = (f"#!/bin/sh\n# 휴대폰이 다시 연결되면 부른다. 사용: fetch.sh 사용자\n# 알림은 Stream inbox:사용자 에 쌓이고, 휴대폰이 마지막으로 받은 알림 ID 는 seen:사용자 에 있다\nR=\"{R}\"\n"
          "$R xrevrange inbox:$1 + - COUNT 5 | grep -A1 '^msg$' | grep -v '^msg$' | grep -v '^--$' | sed '1!G;h;$!d'\n"
          "# 마지막으로 본 ID 기록\nlast=$($R xrevrange inbox:$1 + - COUNT 1 | head -1)\n[ -n \"$last\" ] && $R set seen:$1 \"$last\" >/dev/null\n")
S3 = up([('fetch.sh', FETCH3)], f'R="{R}"\n' + r'''for i in $(seq 1 4); do $R xadd inbox:mina '*' msg "old$i" >/dev/null; done
$R set seen:mina "$($R xrevrange inbox:mina + - COUNT 1 | head -1)" >/dev/null
''')
CHK3 = (f"u=p$(date +%N); for i in 1 2 3; do {R} xadd inbox:$u '*' msg old$i >/dev/null; done; "
        f"{R} set seen:$u \"$({R} xrevrange inbox:$u + - COUNT 1 | head -1)\" >/dev/null; "
        f"n=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 6 + 7 )); for i in $(seq 1 $n); do {R} xadd inbox:$u '*' msg new$i >/dev/null; done; ")
b.nt('꺼졌던 휴대폰이 다시 붙으면 마지막으로 받은 뒤의 알림만',
     f'알림은 사용자마다 Redis Stream `inbox:사용자`(필드 `msg`)에 쌓이고, 휴대폰이 마지막으로 받은 알림 ID 는 `seen:사용자` 에 있습니다. 휴대폰이 다시 연결되면 `/srv/lab/fetch.sh 사용자` 를 부르는데, 지금은 **최근 5개만** 돌려줘서 꺼져 있는 동안 5개보다 많이 쌓이면 앞의 것을 잃고, 이미 받은 알림도 다시 줍니다.\n\n'
     f'`fetch.sh` 를 고쳐서 **`seen` 다음의 알림을 빠짐없이, 오래된 것부터** `msg` 값만 한 줄에 하나씩 내보내고, 끝나면 `seen` 을 마지막 알림 ID 로 바꾸게 하세요. `seen` 이 없는 사용자는 처음부터 다 받습니다.',
     '`XRANGE 키 시작 끝` 에서 시작 ID 앞에 `(` 를 붙이면 그 ID 는 빼고 그 다음부터 줍니다(Redis 6.2 이상). 이 서버는 6.0 이라 `(` 가 안 되니, 받은 결과에서 seen 과 같은 ID 를 건너뛰거나 `XREAD STREAMS 키 마지막ID` 를 쓰세요(XREAD 는 주어진 ID 보다 큰 것만 줍니다). seen 이 없으면 `0` 을 씁니다.',
     "cat > /srv/lab/fetch.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6441\"\nlast=$($R get seen:$1); [ -z \"$last\" ] && last=0\n"
     "out=$($R xread count 100000 streams inbox:$1 $last)\n"
     "echo \"$out\" | grep -A1 '^msg$' | grep -v '^msg$' | grep -v '^--$'\n"
     "new=$(echo \"$out\" | grep -E '^[0-9]+-[0-9]+$' | tail -1)\n[ -n \"$new\" ] && $R set seen:$1 \"$new\" >/dev/null\nexit 0\nEOF\n"
     "/srv/lab/fetch.sh mina; redis-cli -p 6441 xadd inbox:mina '*' msg hi; /srv/lab/fetch.sh mina; /srv/lab/fetch.sh mina\n\n"
     "# seen 은 다시 조회하지 말고 읽은 결과의 마지막 ID 로 바꾼다(그 사이 들어온 알림을 잃지 않게). '최근 N 개' 는 오래 꺼져 있던 기기의 알림을 잃는다. 마지막으로 받은 위치(커서)를 기억해 그 다음부터 받게 하면 빠지지도 겹치지도 않는다. 보관 기간이 지난 것은 Stream 을 잘라(XTRIM) 정리한다",
     S3,
     [chk('밀린 알림을 빠짐없이 오래된 것부터 받는다', CHK3 + '[ "$(/srv/lab/fetch.sh $u | grep . | paste -sd,)" = "$(seq 1 $n | sed "s/^/new/" | paste -sd,)" ]'),
      chk('받은 뒤에는 다시 받지 않는다', CHK3 + f'/srv/lab/fetch.sh $u >/dev/null; [ -z "$(/srv/lab/fetch.sh $u | grep .)" ] && {R} xadd inbox:$u "*" msg late >/dev/null && [ "$(/srv/lab/fetch.sh $u | grep . | paste -sd,)" = late ]'),
      chk('seen 이 없는 사용자는 처음부터 다 받는다', f'u=q$(date +%N); for i in $(seq 1 8); do {R} xadd inbox:$u "*" msg m$i >/dev/null; done; [ "$(/srv/lab/fetch.sh $u | grep . | paste -sd,)" = "$(seq 1 8 | sed "s/^/m/" | paste -sd,)" ]')])

# 4 좋아요 묶어 세기
S4 = up(body=r'''t0=$(( 1764900000 / 600 * 600 ))
awk -v s=$(od -An -tu4 -N4 /dev/urandom | tr -d ' ') -v t0=$t0 'BEGIN{srand(s); t=t0; for(i=0;i<800;i++){ t+=int(rand()*12); u=(rand()<0.6)?"star":"u" int(rand()*8); printf "%d like to=%s from=f%d\n", t, u, int(rand()*500) } }' > likes.log
awk '{split($3,a,"="); w=int($1/600)*600; c[a[2] " " w]++} END{for(k in c) print k, c[k]}' likes.log | sort > /srv/.lab_ans
''')
b.nt('좋아요 알림을 받는 사람마다 10분 묶음으로 세기',
     '`/srv/lab/likes.log` 는 좋아요가 눌릴 때마다 한 줄씩 쌓인 기록입니다(`유닉스시각 like to=받는사람 from=누른사람`). 인기 글을 쓴 사람에게 좋아요 알림이 한 시간에 수백 개 가서, **받는 사람마다 10분 묶음으로 한 번**만 "좋아요 N개" 를 보내기로 했습니다.\n\n'
     '받는 사람과 10분 묶음(그 10분이 시작하는 유닉스 시각, 600 의 배수)마다 좋아요 수를 세어 `받는사람 묶음시작시각 개수` 모양으로 정렬(`sort`)해 `/tmp/digest.txt` 에 쓰세요.',
     '묶음 시작 시각은 `int(시각 / 600) * 600` 입니다. `awk` 에서 `split($3, a, "=")` 로 받는 사람을 꺼내고, `c[받는사람 " " 묶음]++` 로 센 뒤 `END` 에서 출력하고 `sort` 합니다.',
     "awk '{split($3, a, \"=\"); w = int($1 / 600) * 600; c[a[2] \" \" w]++} END {for (k in c) print k, c[k]}' /srv/lab/likes.log | sort > /tmp/digest.txt\nhead /tmp/digest.txt; wc -l < /srv/lab/likes.log; wc -l < /tmp/digest.txt\n\n"
     "# 알림 수가 수백에서 수십으로 준다. 실제로는 첫 좋아요는 바로 보내고 이후는 묶어 보내거나, 사용자가 묶음 간격을 고르게 한다",
     S4, [chk('받는 사람·10분 묶음별 좋아요 수가 맞다', '[ "$(grep . /tmp/digest.txt 2>/dev/null | tr -s " " | sort)" = "$(cat /srv/.lab_ans)" ]')])

b.choice('급한 알림 큐를 늘 먼저 보면 생기는 일',
         '작업자가 `BRPOP push:auth push:ad 1` 로 인증 번호 큐를 늘 먼저 봅니다. 인증 번호가 쉬지 않고 들어오는 시간대에 생길 수 있는 일은?',
         '앞의 큐가 한 번도 비지 않으면 뒤의 큐는 언제 꺼내질까요?',
         ['광고 큐가 오래 비지 않고 계속 밀린다(굶주림)', '인증 번호가 광고보다 늦게 나간다', 'BRPOP 이 두 큐에서 번갈아 꺼낸다', '광고가 인증 번호 큐로 옮겨 간다'], 0,
         '엄격한 우선순위는 높은 큐가 비지 않는 동안 낮은 큐를 전혀 꺼내지 않습니다. 광고가 늦어도 되는 일이면 괜찮지만, 아니라면 작업자를 나누거나 몇 번에 한 번은 낮은 큐를 먼저 보게 비율을 둡니다.')

b.fill('마지막으로 받은 ID 다음부터 읽기',
       'Redis 6.0 에서 Stream `inbox:mina` 의 알림 가운데 ID `$last` **보다 뒤의 것만** 읽으려 합니다. 빈칸을 고르세요.',
       '주어진 ID 보다 큰 항목만 돌려주는 읽기 명령입니다. 소비자 그룹 없이도 씁니다.',
       'redis-cli {0} COUNT 100 STREAMS inbox:mina $last',
       ['XREAD', 'XRANGE', 'XREADGROUP', 'XLEN'], [0],
       '`XREAD STREAMS 키 ID` 는 그 ID 보다 큰 항목만 줍니다. `XRANGE 키 시작 끝` 은 시작 ID 를 포함하므로(6.2 부터 `(` 로 제외 가능) 이미 본 알림이 다시 나옵니다. `XREADGROUP` 은 소비자 그룹용, `XLEN` 은 개수만 셉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 종류마다 다른 큐에 넣는다(push:auth, push:ad)
```edit /srv/lab/enqueue.sh
 R="redis-cli -p 6441"
-$R lpush push:all "$1:$2" >/dev/null
+$R lpush push:$1 "$1:$2" >/dev/null
```

# BRPOP 은 앞에 적은 큐부터 본다. 인증 번호 큐를 앞에 적는다
```edit /srv/lab/worker.sh
 while [ $n -lt $1 ]; do
-  m=$($R brpop push:all 1 | tail -1)
+  m=$($R brpop push:auth push:ad 1 | tail -1)
   [ -z "$m" ] && break
```

for i in $(seq 1 50); do /srv/lab/enqueue.sh ad sale$i; done; /srv/lab/enqueue.sh auth 123456
/srv/lab/worker.sh 2; cat /srv/lab/sent.log

# 한 큐를 쓰면 급한 알림도 앞 줄을 다 기다린다. 종류별 큐를 두고 작업자가 급한 큐부터 보게 하거나, 급한 알림만 맡는 작업자를 따로 둔다. 광고만 계속 밀리는 일이 없도록 비율을 정하기도 한다''',
    3: '''# 최신 5개를 읽는 대신, 마지막으로 받은 ID(last) 뒤의 것을 모두 읽는다(XREAD). 받은 것 중 마지막 ID 를 다시 적어 둔다
```edit /srv/lab/fetch.sh
 R="redis-cli -p 6441"
-$R xrevrange inbox:$1 + - COUNT 5 | grep -A1 '^msg$' | grep -v '^msg$' | grep -v '^--$' | sed '1!G;h;$!d'
-# 마지막으로 본 ID 기록
-last=$($R xrevrange inbox:$1 + - COUNT 1 | head -1)
-[ -n "$last" ] && $R set seen:$1 "$last" >/dev/null
+last=$($R get seen:$1); [ -z "$last" ] && last=0
+out=$($R xread count 100000 streams inbox:$1 $last)
+echo "$out" | grep -A1 '^msg$' | grep -v '^msg$' | grep -v '^--$'
+new=$(echo "$out" | grep -E '^[0-9]+-[0-9]+$' | tail -1)
+[ -n "$new" ] && $R set seen:$1 "$new" >/dev/null
+exit 0
```

/srv/lab/fetch.sh mina; redis-cli -p 6441 xadd inbox:mina '*' msg hi; /srv/lab/fetch.sh mina; /srv/lab/fetch.sh mina

# seen 은 다시 조회하지 말고 읽은 결과의 마지막 ID 로 바꾼다(그 사이 들어온 알림을 잃지 않게). '최근 N 개' 는 오래 꺼져 있던 기기의 알림을 잃는다. 마지막으로 받은 위치(커서)를 기억해 그 다음부터 받게 하면 빠지지도 겹치지도 않는다. 보관 기간이 지난 것은 Stream 을 잘라(XTRIM) 정리한다'''
})

if __name__ == '__main__':
    preview(b)
