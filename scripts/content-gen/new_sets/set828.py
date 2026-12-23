import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 828: 큐 첫 실습 (시스템 설계 단원 77 "비동기와 큐" 의 쉬운 짝 실습, 2026-12-02 사용자 요청 "시스템 설계 보강").
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄. 심화 실습 781 보다 앞에 둔다.
# 소재(주문 확인 메일)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 781(결제 큐: 중복 처리 멱등, 작업자가 죽을 때의 RPOPLPUSH 처리 중 목록, 독 메시지가 뒤를 막음, 심화): 장애 상황. 여기서는 큐의 기본 동작 세 가지만 직접 겪는다.
#  - 779(큐로 뺄 단계·접수 응답의 약속·파티션 키)·780(재시도 간격·멱등 키·DLQ 재처리 속도·동시성 3배): 판단 퀴즈. 여기서는 그 앞 단계(넣기·작업자 늘리기·실패를 버리지 않기)를 손으로 한다.
#  - 리눅스·DB 분야에 redis 리스트를 큐로 쓰는 터미널 과제는 없다(2026-12-02 DB 의 quest 표에서 lpush·brpop·rpoplpush 로 조회, 781 만 있음).
# 새 각도: 1 느린 메일 발송을 요청 경로에서 빼 큐에 넣고 바로 응답하기 2 밀린 큐를 작업자를 늘려 나눠 처리하기 3 실패한 메일을 버리지 않고 큐에 다시 넣기
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 응답 시간, 발송 기록(sent.log), 큐 길이로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RC = 'redis-cli -p 6393'

def up(t, files, extra=''):
    """작업 폴더를 새로 만들고(이전 작업자는 끈다) redis(6393)를 빈 상태로 띄운 뒤 스크립트를 놓는다"""
    D = f'/srv/lab/{t}'
    return (f"pkill -f '^/bin/sh /srv/lab/{t}/[w]orker.sh' 2>/dev/null; {RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            "redis-server --port 6393 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            f": > {D}/sent.log; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def mail(t, delay, flaky=False):
    s = f"#!/bin/sh\n# 메일 발송(외부 메일 서버를 흉내 낸다). 한 통에 {delay}초 걸리고, 보낸 메일은 sent.log 에 남는다\nD=/srv/lab/{t}\n"
    if flaky:
        s += "# 메일 서버가 불안정하다: 같은 메일의 첫 시도는 실패한다\nif [ ! -f \"$D/.tried_$1\" ]; then touch \"$D/.tried_$1\"; echo \"mail server busy: $1\" >&2; exit 1; fi\n"
    return s + f"sleep {delay}\necho \"$1\" >> $D/sent.log\n"

def worker(t, on_fail=''):
    return ("#!/bin/sh\n# 메일 작업자: 큐(mail:queue)에서 하나씩 꺼내 보낸다\n"
            "R=\"redis-cli -p 6393\"\nwhile :; do\n"
            "  id=$($R brpop mail:queue 0 | tail -n 1)\n  [ -z \"$id\" ] && continue\n"
            f"  /srv/lab/{t}/send_mail.sh \"$id\"{on_fail}\ndone\n")

def reset_mail(t, delay, flaky=False):
    return put(f'/srv/lab/{t}/send_mail.sh', mail(t, delay, flaky)) + f'; chmod +x /srv/lab/{t}/send_mail.sh; '

def bg(t):
    return f"nohup /srv/lab/{t}/worker.sh >/dev/null 2>&1 &"

def sent(t, id):
    return f'$(grep -cx "{id}" /srv/lab/{t}/sent.log)'

# 작업자 수: 셸로 도는 worker.sh 프로세스 가운데 부모가 작업자가 아닌 것($(...) 이 만드는 자식 셸 제외). 실행 방식(nohup, ./, sh, bash)과 상관없이 센다
WORKERS = ("[ $(ps -eo pid=,ppid=,args= | awk '$3 ~ /^(\\/usr)?(\\/bin\\/)?(ba|da)?sh$/ && $0 ~ /[w]orker[.]sh/ {w[$1]=$2} "
           "END {n=0; for (p in w) if (!(w[p] in w)) n++; print n}')")

def ms():
    return '$(($(date +%s%N)/1000000))'

b = SetBuilder(828, '큐 첫 실습: 바로 응답하고 나중에 보내기, 작업자 늘리기, 실패하면 다시 넣기',
               '주문을 받으면 확인 메일을 보내는 작은 서비스에 Redis 리스트로 만든 큐가 있습니다. 느린 메일 때문에 주문 응답이 늦거나, 큐가 밀리거나, 실패한 메일이 사라집니다. '
               '스크립트를 한 줄씩 고치거나 작업자를 띄워서, 응답 시간과 발송 기록으로 큐가 무엇을 바꾸는지 확인합니다.',
               'linux', '시스템 설계', 77, 808, '📮',
               [{"title": "Redis LPUSH 명령", "url": "https://redis.io/docs/latest/commands/lpush/"},
                {"title": "Redis BRPOP 명령", "url": "https://redis.io/docs/latest/commands/brpop/"},
                {"title": "Redis LLEN 명령", "url": "https://redis.io/docs/latest/commands/llen/"}], 828)
b.use_case = '느린 메일·알림 발송 때문에 응답이 늦거나 발송이 밀릴 때, 큐에 넣고 바로 응답하고 작업자를 늘리고 실패를 다시 넣을 수 있어요.'

# ---------------------------------------------------------------- 1 큐에 넣고 바로 응답하기
ORDER1 = ("#!/bin/sh\n# 주문 접수: 주문을 저장하고 확인 메일을 보낸 뒤 응답한다. 사용: order.sh 주문번호\n"
          "D=/srv/lab/q1\nid=\"$1\"\n"
          "echo \"$id\" >> $D/orders.txt\n"
          "$D/send_mail.sh \"$id\"\n"
          "echo \"주문 $id 접수\"\n")
S1 = up('q1', [('order.sh', ORDER1), ('send_mail.sh', mail('q1', 2)), ('worker.sh', worker('q1'))], bg('q1'))
OID = 'id=g$(date +%N)'
b.nt('메일을 보내느라 주문 응답이 2초씩 걸린다',
     '`/srv/lab/q1/order.sh` 가 메일을 직접 보내지 말고 **큐 `mail:queue` 에 주문 번호를 넣은 뒤 바로 응답하게** 고치세요. 큐에서 꺼내 메일을 보내는 작업자(`worker.sh`)는 이미 떠 있습니다.\n\n'
     '- 지금 상태 확인: `time /srv/lab/q1/order.sh 101` 이 2초 넘게 걸립니다.\n'
     '- 고친 뒤에는 주문 응답이 1초 안에 오고, 메일은 몇 초 안에 작업자가 보내야 합니다(`/srv/lab/q1/sent.log`).',
     'Redis 리스트에 값을 넣는 명령은 `LPUSH 큐이름 값` 입니다. order.sh 에서 `$D/send_mail.sh "$id"` 줄을 `redis-cli -p 6393 lpush mail:queue "$id" >/dev/null` 로 바꿔 보세요.',
     "sed -i 's#^$D/send_mail.sh \"$id\"#redis-cli -p 6393 lpush mail:queue \"$id\" >/dev/null#' /srv/lab/q1/order.sh\n"
     "time /srv/lab/q1/order.sh 101; sleep 3; cat /srv/lab/q1/sent.log\n\n"
     "# 응답은 큐에 넣는 순간 끝나고, 메일은 작업자가 뒤에서 보낸다. 손님은 기다리지 않지만 메일은 조금 늦게 도착할 수 있다",
     S1, [chk('주문 응답이 1초 안에 온다', f'{reset_mail("q1", 2)}{OID}; s={ms()}; /srv/lab/q1/order.sh $id >/dev/null; [ $(({ms()} - s)) -lt 1000 ] && grep -qx "$id" /srv/lab/q1/orders.txt'),
          chk('주문 번호가 큐 mail:queue 에 들어간다', f'{reset_mail("q1", 2)}{OID}; m=/tmp/.mon_$$; timeout 3 {RC} monitor > $m 2>/dev/null & sleep 0.5; /srv/lab/q1/order.sh $id >/dev/null; sleep 0.5; '
                                              f'grep -i "push" $m | grep -q "\\"mail:queue\\" \\"$id\\""; r=$?; rm -f $m; [ $r = 0 ]'),
          chk('메일은 작업자가 뒤에서 한 번 보낸다', f'{OID}; /srv/lab/q1/order.sh $id >/dev/null; i=0; while [ {sent("q1", "$id")} -lt 1 ] && [ $i -lt 120 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; [ {sent("q1", "$id")} -eq 1 ]')])

# ---------------------------------------------------------------- 2 작업자를 늘려 밀린 큐 나눠 처리하기
S2 = up('q2', [('send_mail.sh', mail('q2', 1)), ('worker.sh', worker('q2'))],
        bg('q2') + f" for i in $(seq 1 30); do {RC} lpush mail:queue sale$i >/dev/null; done")
b.nt('세일 날 메일이 한 통에 1초씩 줄 서 있다',
     '메일 작업자를 더 띄워서 **`/srv/lab/q2/worker.sh` 작업자가 모두 3개 이상 돌게** 하세요. 지금은 작업자 1개가 메일을 한 통에 1초씩 차례로 보내고 있어, 세일 날처럼 메일이 쌓이면 마지막 손님은 한참 뒤에 메일을 받습니다.\n\n'
     '- 지금 상태 확인: `redis-cli -p 6393 llen mail:queue` 로 남은 메일 수를 몇 번 보면 1초에 하나씩 줄어듭니다.\n'
     '- 작업자는 터미널을 닫아도 돌도록 뒤에서(백그라운드) 띄우세요. 같은 메일이 두 번 가면 안 됩니다.',
     '같은 `worker.sh` 를 여러 개 띄우면 각자 큐에서 하나씩 꺼내 갑니다(`BRPOP` 은 한 메시지를 한 작업자에게만 줍니다). `nohup 명령 >/dev/null 2>&1 &` 으로 뒤에서 띄우고, `for i in 1 2; do ...; done` 으로 여러 번 띄울 수 있습니다.',
     "for i in 1 2; do nohup /srv/lab/q2/worker.sh >/dev/null 2>&1 & done\n"
     "pgrep -fa 'worker[.]sh'; redis-cli -p 6393 llen mail:queue\n\n"
     "# 작업자를 늘리면 메일 서버가 받아 주는 한 처리량이 늘어난다. 메일 서버가 한계면 늘려도 빨라지지 않는다",
     S2, [chk('작업자가 3개 이상 돈다', WORKERS + ' -ge 3 ]'),
          chk('새로 넣은 메일 12통이 9.5초 안에 모두 나간다', f'{reset_mail("q2", 1)}n=g$(date +%N); for i in $(seq 1 12); do {RC} rpush mail:queue $n-$i >/dev/null; done; s={ms()}; '
                                                         f'while [ $(grep -c "^$n-" /srv/lab/q2/sent.log) -lt 12 ] && [ $(({ms()} - s)) -lt 9500 ]; do sleep 0.2; done; '
                                                         f'[ $(grep -c "^$n-" /srv/lab/q2/sent.log) -eq 12 ] && [ $(grep "^$n-" /srv/lab/q2/sent.log | sort -u | wc -l) -eq 12 ]')])

# ---------------------------------------------------------------- 3 실패한 메일을 다시 넣기
W3 = worker('q3', ' || echo "실패: $id" >> /srv/lab/q3/worker.log')
S3 = up('q3', [('send_mail.sh', mail('q3', 0.1, flaky=True)), ('worker.sh', W3)], ': > /srv/lab/q3/worker.log')
G3 = (reset_mail('q3', 0.1, flaky=True) + f'n=g$(date +%N); for i in 1 2 3; do {RC} lpush mail:queue $n-$i >/dev/null; done; timeout 4 /srv/lab/q3/worker.sh >/dev/null 2>&1; ')
b.nt('메일 서버가 잠깐 바빴을 뿐인데 그 메일은 영영 안 간다',
     '`/srv/lab/q3/worker.sh` 가 메일 발송에 실패하면 **그 주문 번호를 큐 `mail:queue` 에 다시 넣게** 고치세요. 지금은 실패를 `worker.log` 에 적기만 하고 버려서, 메일 서버가 잠깐 바빴던 메일은 다시 보내지 않습니다.\n\n'
     '- 이 메일 서버는 같은 메일의 첫 시도에서 꼭 한 번 실패하고, 다시 보내면 성공합니다.\n'
     '- 직접 확인: `redis-cli -p 6393 lpush mail:queue t1` 로 하나 넣고 `timeout 3 /srv/lab/q3/worker.sh` 로 작업자를 3초만 돌린 뒤 `cat /srv/lab/q3/sent.log` 를 보세요.\n'
     '- 채점은 작업자를 잠깐 직접 돌려서, 넣은 메일이 모두 한 번씩 나갔는지 봅니다.',
     '실패는 `send_mail.sh ... || 실패할 때 할 일` 에서 처리합니다. `||` 뒤를 `$R lpush mail:queue "$id"` 로 바꾸면 실패한 메일이 큐 뒤쪽에 다시 줄을 섭니다.',
     "sed -i 's#|| echo \"실패: $id\" >> /srv/lab/q3/worker.log#|| $R lpush mail:queue \"$id\"#' /srv/lab/q3/worker.sh\n"
     "redis-cli -p 6393 lpush mail:queue t1 >/dev/null; timeout 3 /srv/lab/q3/worker.sh; cat /srv/lab/q3/sent.log\n\n"
     "# 실패를 버리면 메일이 사라진다. 다만 계속 실패하는 메일은 끝없이 돌 수 있어서, 실제로는 횟수를 세어 넘으면 따로 모아 둔다(DLQ)",
     S3, [chk('넣은 메일이 모두 나갔다', G3 + '[ $(grep -c "^$n-" /srv/lab/q3/sent.log) -eq 3 ]'),
          chk('같은 메일이 두 번 가지 않았다', G3 + f'for i in 1 2 3; do [ {sent("q3", "$n-$i")} -eq 1 ] || exit 1; done')])

# 4
b.choice('주문 응답에서 메일을 빼고 큐에 넣으면 달라지는 것',
         '1번 실습처럼 주문 응답은 큐에 넣는 순간 끝나고, 메일은 작업자가 뒤에서 보내게 바꿨습니다. 손님이 겪는 변화로 맞는 것은?',
         '응답을 기다리는 쪽과 메일을 보내는 쪽이 이제 따로 움직입니다.',
         ['응답은 빨라지지만 메일은 조금 늦게 도착할 수 있다', '메일이 언제나 주문 응답보다 먼저 손님에게 도착한다', '메일 서버가 멈추면 주문 접수도 함께 실패한다', '작업자가 꺼져 있어도 메일은 큐를 거치지 않고 곧바로 나간다'], 0,
         '큐에 넣고 바로 응답하면 손님은 메일 발송을 기다리지 않습니다. 대신 메일은 작업자가 큐에서 꺼낼 때 나가므로 조금 늦을 수 있습니다. 메일 서버가 멈춰도 주문 접수는 되고(메일만 큐에 쌓임), 작업자가 꺼져 있으면 메일은 큐에 남아 기다립니다. 그래서 큐 길이를 지켜봐야 합니다.')
# 5
b.fill('큐에 남은 메일 수 보기', '작업자가 따라잡고 있는지 보려고, 큐 `mail:queue` 에 남은 메일 수를 셉니다. 빈칸을 채우세요.', '리스트(List)의 길이(LENgth)입니다.',
       'redis-cli -p 6393 {0} mail:queue', ['llen', 'lpush', 'brpop', 'get'], [0],
       '`LLEN` 은 리스트에 든 항목 수를 돌려줍니다. 이 숫자가 계속 늘면 작업자가 들어오는 속도를 못 따라가는 것입니다. `LPUSH` 는 넣기, `BRPOP` 은 기다렸다 꺼내기, `GET` 은 문자열 값 읽기입니다.')
# 6
b.order('실패를 다시 넣는 작업자의 한 바퀴', '3번 실습에서 고친 작업자가 메일 한 통을 처리하는 한 바퀴입니다. 일어나는 순서대로 놓으세요.', '작업자는 일을 가져오는 데서 시작합니다.',
        ['발송이 실패하면 그 번호를 큐에 다시 넣는다', '다음 메일을 꺼내러 돌아간다', '큐에서 메일 하나를 꺼낸다', '메일을 보낸다'], [2, 3, 0, 1],
        '작업자는 큐에서 하나를 꺼내 보내고, 실패하면 같은 번호를 큐에 다시 넣은 뒤 다음 메일로 넘어갑니다. 다시 넣은 메일은 큐 뒤쪽에 줄을 서서 나중에 다시 시도됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 메일을 그 자리에서 보내지 말고 주문번호를 큐에 넣는다
```edit /srv/lab/q1/order.sh
 echo "$id" >> $D/orders.txt
-$D/send_mail.sh "$id"
+redis-cli -p 6393 lpush mail:queue "$id" >/dev/null
 echo "주문 $id 접수"
```

time /srv/lab/q1/order.sh 101; sleep 3; cat /srv/lab/q1/sent.log

# 응답은 큐에 넣는 순간 끝나고, 메일은 작업자가 뒤에서 보낸다. 손님은 기다리지 않지만 메일은 조금 늦게 도착할 수 있다''',
    3: '''# 실패하면 기록만 남기지 말고 큐에 다시 넣는다
```edit /srv/lab/q3/worker.sh
   [ -z "$id" ] && continue
-  /srv/lab/q3/send_mail.sh "$id" || echo "실패: $id" >> /srv/lab/q3/worker.log
+  /srv/lab/q3/send_mail.sh "$id" || $R lpush mail:queue "$id"
 done
```

redis-cli -p 6393 lpush mail:queue t1 >/dev/null; timeout 3 /srv/lab/q3/worker.sh; cat /srv/lab/q3/sent.log

# 실패를 버리면 메일이 사라진다. 다만 계속 실패하는 메일은 끝없이 돌 수 있어서, 실제로는 횟수를 세어 넘으면 따로 모아 둔다(DLQ)'''
})

if __name__ == '__main__':
    preview(b)
