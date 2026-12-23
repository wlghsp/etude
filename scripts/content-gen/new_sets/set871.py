import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 871: 알림과 이벤트 전달 첫 실습 (시스템 설계 새 단원 89, 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 4번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(주문 알림, 배송 상태, 광고 발송)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 869(아웃박스·버전·수신 거부 판단 퀴즈): 같은 개념을 셸과 Redis 로 직접 고친다. 퀴즈 문항은 다시 묻지 않는다.
#  - 862(중복 처리 실습, 같은 Redis)·865(요청 한도 실습): SET NX·INCR 가 아니라 MULTI 로 두 쓰기를 묶고, 해시에 버전을 함께 적는다.
#  - 828(메일을 큐로 빼는 실습): 큐 도입과 재시도는 다시 묻지 않는다.
# 새 각도: 1 주문과 이벤트를 한 번에 쓰기(아웃박스) 2 늦게 온 옛 이벤트 버리기(버전) 3 보내는 순간에 수신 거부 확인
# 1번의 "서버가 죽는" 상황: 채점이 PATH 앞에 가짜 redis-cli 를 두어, order.sh 가 redis-cli 를 두 번째로 부르는 순간 order.sh 를 죽인다.
#   한 번의 redis-cli 호출로 MULTI … EXEC 를 보내면 죽기 전에 둘 다 쓰인다. 절대 경로로 진짜 redis-cli 를 부르면 가짜를 피하므로, 가짜가 한 번 이상 불렸는지도 본다.
# 학습자는 root (etude-linux, Redis 6.0: LMOVE 없음). 경로는 모두 절대 경로.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6387
RC = f'redis-cli -p {PORT}'

def up(t, files):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files))

b = SetBuilder(871, '알림 전달 첫 실습: 주문은 됐는데 알림이 없다, 거꾸로 온 배송 상태, 수신을 끈 사람에게 간 광고',
               '주문을 저장한 직후 서버가 죽어 알림 이벤트가 사라지거나, 늦게 온 옛 배송 이벤트가 화면을 되돌리거나, 큐에 넣은 뒤 수신을 끈 사람에게 광고가 가는 문제를 직접 겪습니다. '
               'Redis 의 `MULTI`·`EXEC` 로 주문과 "보낼 이벤트" 를 한 번에 쓰고, 이벤트 번호로 옛 이벤트를 버리고, 보내는 순간에 수신 거부를 확인합니다.',
               'linux', '시스템 설계', 89, 835, '🔔',
               [{"title": "Redis transactions (MULTI/EXEC)", "url": "https://redis.io/docs/latest/develop/interact/transactions/"},
                {"title": "Transactional outbox pattern (microservices.io)", "url": "https://microservices.io/patterns/data/transactional-outbox.html"},
                {"title": "Redis SISMEMBER 명령", "url": "https://redis.io/docs/latest/commands/sismember/"}], 871)
b.use_case = '저장은 됐는데 알림이 빠지거나, 이벤트가 거꾸로 오거나, 수신을 끈 사람에게 알림이 갈 때 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 아웃박스
ORDER1 = ("#!/bin/sh\n# 주문 저장. 사용: order.sh 주문번호\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status paid >/dev/null      # 주문 저장 (DB 커밋이라고 본다)\n"
          "$R rpush events \"paid $1\" >/dev/null         # 알림 이벤트 보내기 (브로커라고 본다)\n"
          "echo \"200 주문 $1\"\n")
RELAY1 = ("#!/bin/sh\n# 릴레이: outbox 의 이벤트를 앞에서부터 하나씩 events 로 보내고, 보낸 것은 outbox 에서 지운다. 사용: relay.sh\n"
          f"R=\"{RC}\"\n"
          "while e=$($R lindex outbox 0); [ -n \"$e\" ]; do\n"
          "  $R rpush events \"$e\" >/dev/null\n"
          "  $R lpop outbox >/dev/null\n"
          "done\n")
S1 = up('o1', [('order.sh', ORDER1), ('relay.sh', RELAY1)])
RESET1 = put('/srv/lab/o1/relay.sh', RELAY1) + '; chmod +x /srv/lab/o1/relay.sh; '
# 가짜 redis-cli: 두 번째 호출에서 부른 셸(order.sh)을 죽이고 아무것도 하지 않는다
SHIM = ("#!/bin/sh\nf=$(dirname \"$0\")/n; n=$(( $(cat \"$f\" 2>/dev/null || echo 0) + 1 )); echo $n > \"$f\"\n"
        "[ $n -ge 2 ] && { kill -9 $PPID 2>/dev/null; exit 1; }\n"
        "exec /usr/bin/redis-cli \"$@\"\n")
CRASH = (RESET1 + 's=/tmp/.shim$$; mkdir -p $s; ' + put('$s/redis-cli', SHIM) + '; chmod +x $s/redis-cli; id=o$(date +%N); '
         'PATH=$s:$PATH /srv/lab/o1/order.sh $id >/dev/null 2>&1; used=$(cat $s/n 2>/dev/null || echo 0); rm -rf $s; /srv/lab/o1/relay.sh; '
         f'has_o=$({RC} exists order:$id); has_e=$({RC} lrange events 0 -1 | grep -cx "paid $id"); ')
b.nt('주문은 저장됐는데 알림 이벤트가 가끔 없다',
     '`/srv/lab/o1/order.sh` 를 고쳐서 **주문(`order:번호`)과 보낼 이벤트(`outbox` 목록의 `paid 번호`)를 한 번에 함께 쓰게** 하세요. 이벤트는 order.sh 가 `events` 에 바로 넣지 말고, 이미 있는 `relay.sh` 가 `outbox` 에서 `events` 로 옮기게 합니다.\n\n'
     f'- Redis 는 `{RC}` 로 씁니다. `relay.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).\n'
     '- 지금 상태 확인: `/srv/lab/o1/order.sh 1; ' + RC + ' lrange events 0 -1`\n'
     '- 채점은 order.sh 가 `redis-cli` 를 **두 번째로 부르는 순간 서버가 죽은 것처럼** 멈추게 해 봅니다. 그때도 주문과 이벤트가 함께 남거나 함께 없어야 합니다.',
     '`MULTI` 로 시작해 `EXEC` 로 끝나는 명령들은 Redis 가 한꺼번에 실행합니다. 명령 여러 줄을 `redis-cli` 한 번에 넘기면 호출도 한 번입니다. '
     '두 `$R` 줄을 지우고 `printf \'MULTI\\nHSET order:%s status paid\\nRPUSH outbox "paid %s"\\nEXEC\\n\' $1 $1 | $R >/dev/null` 로 바꿔 보세요.',
     "cat > /srv/lab/o1/order.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6387\"\nprintf 'MULTI\\nHSET order:%s status paid\\nRPUSH outbox \"paid %s\"\\nEXEC\\n' $1 $1 | $R >/dev/null\necho \"200 주문 $1\"\nEOF\n"
     "/srv/lab/o1/order.sh 1; /srv/lab/o1/relay.sh; " + RC + " lrange events 0 -1\n\n"
     "# 주문과 '보낼 이벤트' 를 한 트랜잭션에 쓰면 어디서 죽어도 둘이 함께 남거나 함께 사라진다(아웃박스). 릴레이는 보낸 뒤 지우므로 그 사이에 죽으면 같은 이벤트가 두 번 갈 수 있고, 받는 쪽이 걸러 낸다",
     S1, [chk('주문 이벤트는 릴레이를 거쳐 한 번 나간다', RESET1 + f'id=o$(date +%N); /srv/lab/o1/order.sh $id >/dev/null; before=$({RC} lrange events 0 -1 | grep -cx "paid $id"); /srv/lab/o1/relay.sh; '
                                                     f'after=$({RC} lrange events 0 -1 | grep -cx "paid $id"); [ "$before" = 0 ] && [ "$after" = 1 ] && [ "$({RC} hget order:$id status)" = paid ]'),
          chk('저장 도중 서버가 죽어도 주문과 이벤트가 함께 남거나 함께 없다', CRASH + '[ "$used" -ge 1 ] && { { [ "$has_o" = 1 ] && [ "$has_e" = 1 ]; } || { [ "$has_o" = 0 ] && [ "$has_e" = 0 ]; }; }')])

# ---------------------------------------------------------------- 2 버전
APPLY2 = ("#!/bin/sh\n# 배송 상태 이벤트 반영. 사용: apply.sh 주문번호 상태 이벤트번호 (이벤트번호는 주문마다 1, 2, 3… 늘어난다)\n"
          f"R=\"{RC}\"\n"
          "$R hset ship:$1 status \"$2\" >/dev/null\n")
S2 = up('o2', [('apply.sh', APPLY2)])
A2 = '/srv/lab/o2/apply.sh'
b.nt('"배송 완료" 뒤에 늦게 온 "배송 중" 이 상태를 되돌린다',
     f'`{A2}` 를 고쳐서 **이미 반영한 이벤트번호보다 작거나 같은 번호의 이벤트는 무시하게** 하세요. 번호가 더 큰 이벤트는 지금처럼 반영돼야 합니다.\n\n'
     f'- 상태는 `ship:주문번호` 해시의 `status` 에 있습니다. Redis 는 `{RC}` 로 씁니다.\n'
     f'- 지금 상태 확인: `{A2} 7 접수 1; {A2} 7 배송완료 3; {A2} 7 배송중 2; {RC} hget ship:7 status` 가 `배송중` 입니다.\n'
     '- 채점은 번호가 뒤섞여 온 경우와 순서대로 온 경우를 모두 봅니다.',
     '반영할 때 번호도 함께 적어 두고(`hset ship:$1 status "$2" ver "$3"`), 반영하기 전에 적어 둔 번호(`hget ship:$1 ver`)와 비교하면 됩니다. '
     '`$R hset` 줄 앞에 `cur=$($R hget ship:$1 ver); [ -n "$cur" ] && [ "$3" -le "$cur" ] && exit 0` 을 넣고, `hset` 줄 끝의 `status "$2"` 뒤에 `ver "$3"` 를 붙여 보세요.',
     "sed -i '/^$R hset/i cur=$($R hget ship:$1 ver); [ -n \"$cur\" ] \\&\\& [ \"$3\" -le \"$cur\" ] \\&\\& exit 0' " + A2 + "\n"
     "sed -i 's#status \"$2\" >#status \"$2\" ver \"$3\" >#' " + A2 + "\n"
     f"{A2} 7 접수 1; {A2} 7 배송완료 3; {A2} 7 배송중 2; {RC} hget ship:7 status\n\n"
     "# 받는 쪽은 도착 순서가 아니라 보낸 쪽이 매긴 번호로 새것을 가린다. 같은 이벤트가 두 번 와도 두 번째는 번호가 같아 버려진다",
     S2, [chk('늦게 온 옛 이벤트는 상태를 되돌리지 못한다', f'id=s$(date +%N); {A2} $id 접수 1; {A2} $id 배송완료 3; {A2} $id 배송중 2; [ "$({RC} hget ship:$id status)" = 배송완료 ]'),
          chk('같은 번호의 이벤트가 다시 와도 처음 반영한 상태를 지킨다', f'id=s$(date +%N); {A2} $id 접수 1; {A2} $id 반송 1; [ "$({RC} hget ship:$id status)" = 접수 ]'),
          chk('순서대로 오면 마지막 상태가 된다', f'id=s$(date +%N); {A2} $id 접수 1; {A2} $id 배송중 2; {A2} $id 배송완료 3; {A2} $id 반송 4; [ "$({RC} hget ship:$id status)" = 반송 ]')])

# ---------------------------------------------------------------- 3 보내는 순간 확인
SEND3 = ("#!/bin/sh\n# 광고 발송 작업자: 큐(camp)에 든 사용자에게 하나씩 보낸다. 보낸 기록은 sent.log. 사용: send.sh\n"
         "D=/srv/lab/o3\n"
         f"R=\"{RC}\"\n"
         "while u=$($R lpop camp); [ -n \"$u\" ]; do\n"
         "  echo \"$u\" >> $D/sent.log\n"
         "done\n")
OPT3 = ("#!/bin/sh\n# 광고 수신 끄기. 사용: optout.sh 사용자\n"
        f"{RC} sadd optout \"$1\" >/dev/null\n")
S3 = up('o3', [('send.sh', SEND3), ('optout.sh', OPT3)]) + '; touch /srv/lab/o3/sent.log'
RESET3 = put('/srv/lab/o3/optout.sh', OPT3) + '; chmod +x /srv/lab/o3/optout.sh; '
# 수신을 끄는 사람의 자리를 두 번 다르게 해 본다(이름이나 자리로 거르는 풀이를 막는다)
CAMP = (RESET3 + 'k0=$(( $(date +%s) % 3 )); no=1; yes=1; for r in 0 1; do t=$(date +%N); k=$(( (k0 + r) % 3 + 1 )); '
        f'{RC} rpush camp u1$t u2$t u3$t >/dev/null; /srv/lab/o3/optout.sh u$k$t; /srv/lab/o3/send.sh; '
        'grep -qx "u$k$t" /srv/lab/o3/sent.log && no=0; [ $(grep -cx "u[123]$t" /srv/lab/o3/sent.log) -eq 2 ] || yes=0; done; ')
b.nt('광고 수신을 끈 사람에게 광고가 갔다',
     '`/srv/lab/o3/send.sh` 를 고쳐서 **보내기 직전에 그 사람이 광고 수신을 껐는지(`optout` 집합에 있는지) 확인하고, 껐으면 보내지 않게** 하세요. 수신을 끄지 않은 사람에게는 그대로 보내야 합니다.\n\n'
     f'- 광고 대상은 캠페인을 만들 때 `camp` 큐에 미리 들어가 있고, 그 뒤에 `optout.sh` 로 수신을 끌 수 있습니다. Redis 는 `{RC}` 로 씁니다.\n'
     f'- 지금 상태 확인: `{RC} rpush camp mina jun; /srv/lab/o3/optout.sh jun; /srv/lab/o3/send.sh; cat /srv/lab/o3/sent.log` 에 jun 이 있습니다.\n'
     '- `optout.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '`SISMEMBER 집합 값` 은 값이 집합에 있으면 1, 없으면 0 을 돌려줍니다. '
     '`echo "$u" >> ...` 줄 앞에 `[ "$($R sismember optout "$u")" = 1 ] && continue` 를 넣어 보세요.',
     "sed -i '/^  echo \"$u\"/i \\  [ \"$($R sismember optout \"$u\")\" = 1 ] \\&\\& continue' /srv/lab/o3/send.sh\n"
     f"{RC} rpush camp mina jun; /srv/lab/o3/optout.sh jun; /srv/lab/o3/send.sh; cat /srv/lab/o3/sent.log\n\n"
     "# 수신 동의는 사용자가 언제든 바꾸는 값이라, 대상을 뽑을 때가 아니라 보내는 순간에 읽는다. 대량 발송은 몇 시간 걸리기도 한다",
     S3, [chk('큐에 넣은 뒤 수신을 끈 사람에게는 보내지 않는다', CAMP + '[ $no = 1 ]'),
          chk('수신을 끄지 않은 사람에게는 그대로 보낸다', CAMP + '[ $yes = 1 ]')])

# 4
b.choice('이벤트번호 대신 이벤트를 만든 시각을 쓰면', '2번 실습에서 이벤트번호 대신 "이벤트를 만든 서버의 시각(밀리초)" 을 비교하자는 의견이 나왔습니다. 배송 이벤트는 여러 서버가 만듭니다. 어떻게 판단할까요?', '서버마다 시계가 조금씩 다릅니다.',
         ['서버마다 시계가 어긋나고 같은 밀리초도 생겨, 주문별 번호가 더 안전하다',
          '시각은 모든 서버가 아는 값이라 번호보다 정확하므로, 시각으로 바꾸는 편이 낫다',
          '시각과 번호는 언제나 같은 순서를 주므로, 어느 쪽을 써도 결과가 같다',
          '받는 쪽 서버의 받은 시각을 쓰면 시계가 하나라 어긋날 일이 없다'], 0,
         '서버 시계는 몇 밀리초에서 몇 초까지 어긋날 수 있어, 늦은 서버가 만든 새 이벤트가 옛것으로 보이고 버려질 수 있습니다. 같은 밀리초에 생긴 두 이벤트는 어느 쪽이 새것인지도 가릴 수 없습니다. '
         '주문마다 한 곳에서 하나씩 늘리는 번호는 이런 어긋남이 없습니다. 받은 시각은 순서가 뒤바뀐 바로 그 기준이라 문제를 그대로 둡니다.')
# 5
b.fill('여러 명령을 한꺼번에 실행하기 시작', '1번 실습처럼 주문과 보낼 이벤트를 Redis 에서 한 번에 쓰려고 합니다. 빈칸을 채우세요.', '`EXEC` 로 끝나는 묶음의 시작입니다.',
       "printf '{0}\\nHSET order:7 status paid\\nRPUSH outbox \"paid 7\"\\nEXEC\\n' | " + RC, ['MULTI', 'BEGIN', 'WATCH', 'EXEC'], [0],
       '`MULTI` 부터 `EXEC` 까지의 명령은 모아 두었다가 한꺼번에 실행되어, 다른 클라이언트의 명령이 중간에 끼어들지 않습니다. `BEGIN` 은 SQL 의 트랜잭션 시작이라 Redis 에는 없고, '
       '`WATCH` 는 키가 바뀌면 다음 `EXEC` 를 취소하게 하는 감시용, `EXEC` 는 묶음의 끝입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 주문과 이벤트를 Redis 에 따로 보내지 말고 MULTI 와 EXEC 사이에 넣어 한 번에 남긴다. 이벤트는 outbox 에 두고 relay.sh 가 옮긴다
```edit /srv/lab/o1/order.sh
 R="redis-cli -p 6387"
-$R hset order:$1 status paid >/dev/null      # 주문 저장 (DB 커밋이라고 본다)
-$R rpush events "paid $1" >/dev/null         # 알림 이벤트 보내기 (브로커라고 본다)
+printf 'MULTI\\nHSET order:%s status paid\\nRPUSH outbox "paid %s"\\nEXEC\\n' $1 $1 | $R >/dev/null
 echo "200 주문 $1"
```

/srv/lab/o1/order.sh 1; /srv/lab/o1/relay.sh; redis-cli -p 6387 lrange events 0 -1

# 주문과 '보낼 이벤트' 를 한 트랜잭션에 쓰면 어디서 죽어도 둘이 함께 남거나 함께 사라진다(아웃박스). 릴레이는 보낸 뒤 지우므로 그 사이에 죽으면 같은 이벤트가 두 번 갈 수 있고, 받는 쪽이 걸러 낸다''',
    2: '''# 저장된 버전(ver)이 받은 버전 이상이면 늦게 온 것이니 버린다. 반영할 때는 버전도 함께 적는다
```edit /srv/lab/o2/apply.sh
 R="redis-cli -p 6387"
-$R hset ship:$1 status "$2" >/dev/null
+cur=$($R hget ship:$1 ver); [ -n "$cur" ] && [ "$3" -le "$cur" ] && exit 0
+$R hset ship:$1 status "$2" ver "$3" >/dev/null
```

/srv/lab/o2/apply.sh 7 접수 1; /srv/lab/o2/apply.sh 7 배송완료 3; /srv/lab/o2/apply.sh 7 배송중 2; redis-cli -p 6387 hget ship:7 status

# 받는 쪽은 도착 순서가 아니라 보낸 쪽이 매긴 번호로 새것을 가린다. 같은 이벤트가 두 번 와도 두 번째는 번호가 같아 버려진다''',
    3: '''# 보내기 직전에 수신 거부 집합(optout)에 있는지 보고, 있으면 건너뛴다
```edit /srv/lab/o3/send.sh
 while u=$($R lpop camp); [ -n "$u" ]; do
+  [ "$($R sismember optout "$u")" = 1 ] && continue
   echo "$u" >> $D/sent.log
```

: > /srv/lab/o3/sent.log; redis-cli -p 6387 rpush camp mina jun; /srv/lab/o3/optout.sh jun; /srv/lab/o3/send.sh; cat /srv/lab/o3/sent.log

# 수신 동의는 사용자가 언제든 바꾸는 값이라, 대상을 뽑을 때가 아니라 보내는 순간에 읽는다. 대량 발송은 몇 시간 걸리기도 한다'''
})

if __name__ == '__main__':
    preview(b)
