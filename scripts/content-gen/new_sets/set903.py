import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 903: 여러 서비스에 걸친 작업 심화 실습 (시스템 설계 단원 92, 2026-12-03 사용자: "깊지만 실습이 없다면 실습을 추가할 수 있다면 실습을 추가해주면 좋을거 같습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 1번 행. 902(쉬운 실습)의 다음 단계로, 흐름을 맡은 쪽이 겪는 일(멈춘 흐름, 결과 모름, 늦게 온 성공)을 손으로 고친다.
# 비교한 세트:
#  - 901:1·2·3(결과를 모르는 결제, 늦게 온 승인, 재시작 뒤 이어서 판단 퀴즈): 같은 판단을 실제 스크립트로 만든다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 902(보상 줄 넣기·메일 뒤로·실패한 보상 남기기): 거기서 다룬 줄은 이미 들어 있는 상태로 시작한다.
#  - 861:3(시간 초과 때 요청 키를 지우지 않기): 키 처리는 묻지 않는다. 2번은 시간 초과 뒤 결과 조회로 진행·되돌리기를 고른다.
#  - 860:4(같은 웹훅 세 번): 3번은 중복이 아니라 취소한 뒤에 온 승인이다.
# 심화 세트다(b.advanced): 풀이가 여러 줄이고 셸 조건문을 쓴다.
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 서비스 스크립트를 다시 놓고 주문 번호·상품 이름을 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6383
RC = f'redis-cli -p {PORT}'

STOCK = ("#!/bin/sh\n# 재고 서비스. 사용: stock.sh take|release 상품\n"
         f"R=\"{RC}\"\n"
         "case $1 in\n"
         "  take)    [ \"$($R get stock:$2)\" -gt 0 ] 2>/dev/null || { echo \"409 품절 $2\" >&2; exit 1; }; $R decr stock:$2 >/dev/null ;;\n"
         "  release) $R incr stock:$2 >/dev/null ;;\n"
         "esac\n")
# 결제 서비스: 승인하면 pay.log 에 남긴다. status 로 결과를 조회한다(PAID 또는 NONE)
PAY = ("#!/bin/sh\n# 결제 서비스. 사용: pay.sh 주문번호 금액 (5만 원 넘으면 거절, 종료 코드 1) | pay.sh status 주문번호 (PAID 또는 NONE)\n"
       "L=$(dirname \"$0\")/pay.log\n"
       "if [ \"$1\" = status ]; then grep -qx \"결제 $2\" $L && echo PAID || echo NONE; exit 0; fi\n"
       "[ \"$2\" -le 50000 ] || { echo \"402 한도 초과 $1\" >&2; exit 1; }\n"
       "echo \"결제 $1\" >> $L\n")

def up(t, files):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + f'; touch {D}/pay.log {D}/refund.log; {RC} set stock:pen 5 >/dev/null')

def reset(t, files):
    D = f'/srv/lab/{t}'
    return '; '.join(put(f'{D}/{n}', x) for n, x in files) + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + '; '

b = SetBuilder(903, '여러 서비스 작업 심화 실습: 재시작으로 멈춘 주문 정리, 시간 초과 뒤 결과 조회, 취소한 뒤 온 승인',
               '주문 흐름을 맡은 스크립트가 중간에 죽어 재고만 잡힌 주문이 남거나, 결제 시간 초과를 거절로 보고 결제된 주문을 취소하거나, 취소한 주문에 늦게 온 승인 알림이 주문을 되살리는 문제를 직접 고칩니다. '
               'Redis 에 남긴 진행 기록으로 멈춘 주문을 되돌리고, 시간 초과(종료 코드 124)일 때는 결제 결과를 조회해 진행과 되돌리기를 고르고, 늦게 온 승인은 환불로 처리합니다.',
               'linux', '시스템 설계', 92, 845, '🧩',
               [{"title": "Saga pattern (microservices.io)", "url": "https://microservices.io/patterns/data/saga.html"},
                {"title": "timeout(1) 종료 코드 124", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"},
                {"title": "Redis SMEMBERS 명령", "url": "https://redis.io/docs/latest/commands/smembers/"}], 903)
b.advanced = True
b.use_case = '주문 처리 서버가 재시작되거나 결제 결과를 모르는 채로 멈춘 주문을, 진행 기록과 결과 조회로 직접 정리할 수 있어요.'

# ---------------------------------------------------------------- 1 재시작으로 멈춘 주문 정리
# 결제 호출 직전에 step 을 PAYING 으로 적는다. STOCK 에서 멈춘 주문은 결제를 부르지 않았고, PAYING 은 결제가 됐는지 모른다(4번 퀴즈).
ORDER1 = ("#!/bin/sh\n# 주문. 사용: order.sh 주문번호 상품 금액. 진행 기록: saga:주문번호 해시(item, step), 진행 중 목록: running 집합\n"
          "D=/srv/lab/r1\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status PENDING >/dev/null\n"
          "$R hset saga:$1 item $2 step START >/dev/null; $R sadd running $1 >/dev/null\n"
          "$D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; $R srem running $1 >/dev/null; exit 1; }\n"
          "$R hset saga:$1 step STOCK >/dev/null\n"
          "# (여기서 쿠폰·포인트 같은 다른 단계를 부른다)\n"
          "$R hset saga:$1 step PAYING >/dev/null\n"
          "if ! $D/pay.sh $1 $3; then\n"
          "  $D/stock.sh release $2\n"
          "  $R hset order:$1 status CANCELLED >/dev/null; $R srem running $1 >/dev/null; exit 1\n"
          "fi\n"
          "$R hset order:$1 status PAID >/dev/null; $R srem running $1 >/dev/null\n")
RESUME1 = ("#!/bin/sh\n# 서버가 다시 뜨면 한 번 돈다: 진행 중 목록(running)에 남은 주문을 정리한다. 사용: resume.sh\n"
           "D=/srv/lab/r1\n"
           f"R=\"{RC}\"\n"
           "for id in $($R smembers running); do\n"
           "  step=$($R hget saga:$id step); item=$($R hget saga:$id item)\n"
           "  echo \"멈춘 주문 $id: 단계 $step, 상품 $item\"\n"
           "done\n")
S1 = up('r1', [('order.sh', ORDER1), ('stock.sh', STOCK), ('pay.sh', PAY), ('resume.sh', RESUME1)])
R1 = reset('r1', [('stock.sh', STOCK), ('order.sh', ORDER1)])
# 서버가 죽은 뒤 남는 상태를 채점이 직접 만든다: 단계(step)에 맞게 재고를 잡아 둔 주문
def left(step, taken):
    return (f'id=a$(date +%N); it=p$id; {RC} set stock:$it {4 if taken else 5} >/dev/null; {RC} hset order:$id status PENDING >/dev/null; '
            f'{RC} hset saga:$id item $it step {step} >/dev/null; {RC} sadd running $id >/dev/null; ')
b.nt('서버가 재시작된 뒤 재고만 잡힌 주문이 "처리 중" 으로 남았다',
     '`/srv/lab/r1/resume.sh` 를 고쳐서 **진행 중 목록(`running`)에 남은 주문 가운데 `step` 이 `STOCK` 인 주문은 재고를 돌려놓고, `START` 인 주문은 재고를 건드리지 않고, 둘 다 주문을 `CANCELLED` 로 바꾸고 목록에서 빼게** 하세요.\n\n'
     '- `order.sh` 는 `saga:주문번호` 해시에 상품(`item`)과 단계(`step`)를 적습니다. `START`(재고 잡기 전) → `STOCK`(재고 잡음) → `PAYING`(결제 호출 직전) 순서이고, 끝나면 `running` 집합에서 뺍니다.\n'
     '- `PAYING` 에서 멈춘 주문은 결제가 됐는지 모르니 이 과제에서는 **건드리지 말고 목록에 남겨 둡니다**(결제 결과를 조회한 뒤에 정할 일입니다).\n'
     '- 채점은 여러 단계에서 멈춘 주문을 만들어 두고 `resume.sh` 를 **두 번** 돌립니다. `order.sh`·`stock.sh` 는 채점이 다시 놓습니다.',
     '반복문 안에서 단계(`$step`)에 따라 할 일이 셋으로 갈립니다. `case` 나 `[ ... ] && ...` 로 나누고, 정리한 주문은 목록에서 빼야 두 번째로 돌 때 또 돌려놓지 않습니다.',
     "sed -i '/^  echo \"멈춘 주문/a \\  case $step in PAYING) continue ;; STOCK) $D/stock.sh release $item ;; esac\\n  $R hset order:$id status CANCELLED >/dev/null\\n  $R srem running $id >/dev/null' /srv/lab/r1/resume.sh\n"
     "cat /srv/lab/r1/resume.sh\n\n"
     "# 흐름의 진행 위치를 저장해 두면, 다시 뜬 쪽이 어디까지 했는지 보고 남은 일을 고른다. 결제를 부르지 않은 주문은 되돌리고, 결제를 불렀을 수 있는 주문은 조회 전까지 두며, 정리한 주문은 목록에서 빼서 두 번 되돌리지 않는다",
     S1, [chk('재고를 잡은 뒤 멈춘 주문의 재고가 돌아오고 주문은 취소된다',
              R1 + left('STOCK', True) + f'/srv/lab/r1/resume.sh >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 5 ] && [ "$({RC} hget order:$id status)" = CANCELLED ] && [ "$({RC} sismember running $id)" = 0 ]'),
          chk('정리를 두 번 돌려도 재고를 두 번 돌려놓지 않는다',
              R1 + left('STOCK', True) + f'/srv/lab/r1/resume.sh >/dev/null 2>&1; /srv/lab/r1/resume.sh >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 5 ]'),
          chk('재고를 잡기 전에 멈춘 주문은 재고를 늘리지 않고 취소만 한다',
              R1 + left('START', False) + f'/srv/lab/r1/resume.sh >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 5 ] && [ "$({RC} hget order:$id status)" = CANCELLED ] && [ "$({RC} sismember running $id)" = 0 ]'),
          chk('결제를 불렀을 수 있는 주문은 그대로 남겨 둔다',
              R1 + left('PAYING', True) + f'/srv/lab/r1/resume.sh >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 4 ] && [ "$({RC} hget order:$id status)" = PENDING ] && [ "$({RC} sismember running $id)" = 1 ]')])

# ---------------------------------------------------------------- 2 시간 초과 뒤 결과 조회
ORDER2 = ("#!/bin/sh\n# 주문. 사용: order.sh 주문번호 상품 금액\n"
          "D=/srv/lab/r2\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status PENDING >/dev/null\n"
          "$D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; exit 1; }\n"
          "timeout 3 $D/pay.sh $1 $3\n"
          "rc=$?\n"
          "if [ $rc -ne 0 ]; then\n"
          "  $D/stock.sh release $2\n"
          "  $R hset order:$1 status CANCELLED >/dev/null; exit 1\n"
          "fi\n"
          "$R hset order:$1 status PAID >/dev/null\n")
S2 = up('r2', [('order.sh', ORDER2), ('stock.sh', STOCK), ('pay.sh', PAY)])
R2 = reset('r2', [('stock.sh', STOCK)])
O2 = '/srv/lab/r2/order.sh'
# 결제는 됐는데 응답이 늦는 결제 서비스 / 결제 전에 멈춘 결제 서비스 (status 조회는 그대로 된다)
SLOWPAID = ("#!/bin/sh\nL=$(dirname \"$0\")/pay.log\n"
            "if [ \"$1\" = status ]; then grep -qx \"결제 $2\" $L && echo PAID || echo NONE; exit 0; fi\n"
            "echo \"결제 $1\" >> $L; sleep 10\n")
SLOWNONE = ("#!/bin/sh\nL=$(dirname \"$0\")/pay.log\n"
            "if [ \"$1\" = status ]; then grep -qx \"결제 $2\" $L && echo PAID || echo NONE; exit 0; fi\n"
            "sleep 10; echo \"결제 $1\" >> $L\n")
def run2(pay, amount):
    return (R2 + put('/srv/lab/r2/pay.sh', pay) + '; chmod +x /srv/lab/r2/pay.sh; '
            f'id=a$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O2} $id $it {amount} >/dev/null 2>&1; ')
b.nt('결제 응답이 늦은 주문을 취소했는데 손님 카드에는 결제가 찍혔다',
     f'`{O2}` 를 고쳐서 **결제 호출이 시간 초과(종료 코드 124)로 끝나면, `pay.sh status 주문번호` 로 결과를 조회해 `PAID` 면 주문을 `PAID` 로 진행하고 `NONE` 이면 재고를 돌려놓고 취소하게** 하세요. 시간 초과가 아닌 거절(종료 코드 1)은 지금처럼 바로 되돌립니다.\n\n'
     '- `timeout 3 명령` 은 3초가 지나면 명령을 멈추고 종료 코드 124 로 끝납니다.\n'
     f'- 지금 상태 확인: `{O2} o5 pen 1000; {RC} hget order:o5 status` (응답이 빠르면 `PAID` 입니다. 채점은 결제 서비스가 10초 늦게 답하게 만듭니다)\n'
     '- `stock.sh`·`pay.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다). 결제 서비스가 늦으면 채점에 몇 초 걸립니다.',
     '종료 코드가 124 일 때만 결과를 조회하고, 조회 결과가 `PAID` 면 성공한 것처럼 아래 흐름을 이어 가게 하면 됩니다. `rc` 값을 바꾸면 아래 `if` 를 그대로 쓸 수 있습니다.',
     f"sed -i '/^rc=\\$?$/a [ $rc -eq 124 ] \\&\\& [ \"$($D/pay.sh status $1)\" = PAID ] \\&\\& rc=0' {O2}\n"
     f"cat {O2}\n\n"
     "# 시간 초과는 \"실패\" 가 아니라 \"모름\" 이다. 결과를 조회해 확정한 뒤에 진행이나 되돌리기를 고른다. 거절처럼 결과가 확실한 실패는 바로 되돌린다",
     S2, [chk('결제가 됐는데 응답이 늦으면 조회해서 주문을 진행한다',
              run2(SLOWPAID, 1000) + f'[ "$({RC} hget order:$id status)" = PAID ] && [ "$({RC} get stock:$it)" = 4 ]'),
          chk('결제가 되지 않은 채 시간 초과면 재고를 돌려놓고 취소한다',
              run2(SLOWNONE, 1000) + f'[ "$({RC} hget order:$id status)" = CANCELLED ] && [ "$({RC} get stock:$it)" = 5 ]'),
          chk('한도 초과로 거절된 결제는 바로 되돌린다',
              run2(PAY, 90000) + f'[ "$({RC} hget order:$id status)" = CANCELLED ] && [ "$({RC} get stock:$it)" = 5 ]')])

# ---------------------------------------------------------------- 3 취소한 뒤 온 승인
HOOK3 = ("#!/bin/sh\n# 결제사가 보내는 승인 알림을 받는다. 사용: webhook.sh 주문번호\n"
         "D=/srv/lab/r3\n"
         f"R=\"{RC}\"\n"
         "$R hset order:$1 status PAID >/dev/null\n"
         "echo \"200 승인 $1\"\n")
REFUND3 = ("#!/bin/sh\n# 결제 취소(환불) 요청. 사용: refund.sh 주문번호\n"
           "echo \"환불 $1\" >> $(dirname \"$0\")/refund.log\n")
S3 = up('r3', [('webhook.sh', HOOK3), ('refund.sh', REFUND3)])
R3 = reset('r3', [('refund.sh', REFUND3)])
H3 = '/srv/lab/r3/webhook.sh'
RL3 = '/srv/lab/r3/refund.log'
b.nt('취소한 주문에 늦게 온 승인 알림이 주문을 "결제 완료" 로 되살렸다',
     f'`{H3}` 를 고쳐서 **주문이 이미 `CANCELLED` 면 상태를 바꾸지 말고 `/srv/lab/r3/refund.sh 주문번호` 로 환불을 요청하게** 하세요. 처리 중(`PENDING`)인 주문에 온 승인은 지금처럼 `PAID` 로 바꿉니다.\n\n'
     f'- 환불 요청은 `{RL3}` 에 한 줄씩 남습니다.\n'
     f'- 지금 상태 확인: `{RC} hset order:o6 status CANCELLED; {H3} o6; {RC} hget order:o6 status` (`PAID` 로 바뀝니다)\n'
     '- `refund.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '상태를 바꾸기 전에 지금 주문 상태를 읽어 보세요. 이미 취소된 주문이면 환불을 요청하고 거기서 끝내야 합니다.',
     f"sed -i '/^$R hset order:$1 status PAID/i [ \"$($R hget order:$1 status)\" = CANCELLED ] \\&\\& {{ $D/refund.sh $1; exit 0; }}' {H3}\n"
     f"{RC} hset order:o6 status CANCELLED; {H3} o6; {RC} hget order:o6 status; cat {RL3}\n\n"
     "# 흐름이 한 번 취소로 끝났으면 늦게 온 성공도 그 결정을 따른다. 되살리면 이미 돌려놓은 재고와 부딪히니, 늦게 온 결제는 되돌릴 일(환불)로 받는다",
     S3, [chk('취소된 주문에 온 승인은 상태를 바꾸지 않고 환불을 한 번 요청한다',
              R3 + f'id=a$(date +%N); {RC} hset order:$id status CANCELLED >/dev/null; {H3} $id >/dev/null 2>&1; [ "$({RC} hget order:$id status)" = CANCELLED ] && [ "$(grep -cx "환불 $id" {RL3})" = 1 ]'),
          chk('처리 중인 주문에 온 승인은 결제 완료가 되고 환불하지 않는다',
              R3 + f'id=b$(date +%N); {RC} hset order:$id status PENDING >/dev/null; {H3} $id >/dev/null 2>&1; [ "$({RC} hget order:$id status)" = PAID ] && [ "$(grep -cx "환불 $id" {RL3})" = 0 ]')])

# 4
b.choice('정리 스크립트는 결제 단계에서 멈춘 주문도 되돌려도 될까',
         '1번 실습의 정리 스크립트는 `PAYING`(결제 호출 직전에 적음)에서 멈춘 주문을 목록에 남겨 두었습니다. 이 주문은 결국 어떻게 정리해야 할까요?',
         '결제를 부른 뒤 죽었는지, 부르기 전에 죽었는지 이 기록만으로 알 수 있을까요?',
         ['결제가 됐는지 모르니, 결제 결과를 조회해 된 것은 진행하고 안 된 것만 되돌린다',
          '결제가 끝나기 전에 멈췄으니 결제는 안 된 것으로 보고 재고를 돌려놓고 취소한다',
          '결제 단계까지 왔으니 결제는 된 것으로 보고 주문을 결제 완료로 바꾼다',
          '결제 단계에서 멈춘 주문은 지우고, 손님이 다시 주문하도록 안내한다'], 0,
         '`PAYING` 은 "결제를 부르려 했다" 는 뜻이라, 결제사가 요청을 받고 승인한 뒤에 죽었을 수도 있습니다. 2번 실습의 시간 초과와 같은 "모름" 이니 조회해서 확정합니다. '
         '안 된 것으로 보면 결제된 주문을 취소하고, 된 것으로 보면 결제 안 된 상품이 나갑니다. 주문을 지우면 결제가 됐을 때 돈만 빠져나간 기록이 남습니다.')
# 5
b.fill('시간 초과를 알리는 종료 코드', '2번 실습처럼 `timeout 3 명령` 이 시간 초과로 명령을 멈췄는지 가리려 합니다. 빈칸을 채우세요.', '`timeout` 이 시간이 다 돼서 멈췄을 때 돌려주는 종료 코드입니다.',
       'timeout 3 /srv/lab/r2/pay.sh o7 1000; [ $? -eq {0} ] && echo "결과 모름: 조회 필요"', ['124', '1', '0', '137'], [0],
       '`timeout` 은 정한 시간이 지나 명령을 멈추면 124 를 돌려줍니다. 1 은 이 실습의 결제 서비스가 거절할 때 쓰는 코드, 0 은 성공, 137 은 프로세스가 KILL 신호로 끝났을 때(128+9)의 코드입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 결제 중(PAYING)이던 주문은 결과를 모르니 건드리지 않는다. 재고만 잡힌(STOCK) 주문은 재고를 돌려놓고, 남은 주문은 취소로 정리해 목록에서 뺀다
```edit /srv/lab/r1/resume.sh
   echo "멈춘 주문 $id: 단계 $step, 상품 $item"
+  case $step in PAYING) continue ;; STOCK) $D/stock.sh release $item ;; esac
+  $R hset order:$id status CANCELLED >/dev/null
+  $R srem running $id >/dev/null
 done
```

cat /srv/lab/r1/resume.sh

# 흐름의 진행 위치를 저장해 두면, 다시 뜬 쪽이 어디까지 했는지 보고 남은 일을 고른다. 결제를 부르지 않은 주문은 되돌리고, 결제를 불렀을 수 있는 주문은 조회 전까지 두며, 정리한 주문은 목록에서 빼서 두 번 되돌리지 않는다''',
    2: '''# 124 는 timeout 이 시간을 넘겨 끊었다는 종료 코드다. 이때는 실패로 보지 말고 결제사에 상태를 물어, 결제됐으면 성공으로 친다
```edit /srv/lab/r2/order.sh
 rc=$?
+[ $rc -eq 124 ] && [ "$($D/pay.sh status $1)" = PAID ] && rc=0
 if [ $rc -ne 0 ]; then
```

cat /srv/lab/r2/order.sh

# 시간 초과는 "실패" 가 아니라 "모름" 이다. 결과를 조회해 확정한 뒤에 진행이나 되돌리기를 고른다. 거절처럼 결과가 확실한 실패는 바로 되돌린다''',
    3: '''# 이미 취소한 주문이면 결제 완료로 바꾸지 말고 환불한다
```edit /srv/lab/r3/webhook.sh
 R="redis-cli -p 6383"
+[ "$($R hget order:$1 status)" = CANCELLED ] && { $D/refund.sh $1; exit 0; }
 $R hset order:$1 status PAID >/dev/null
```

redis-cli -p 6383 hset order:o6 status CANCELLED; /srv/lab/r3/webhook.sh o6; redis-cli -p 6383 hget order:o6 status; cat /srv/lab/r3/refund.log

# 흐름이 한 번 취소로 끝났으면 늦게 온 성공도 그 결정을 따른다. 되살리면 이미 돌려놓은 재고와 부딪히니, 늦게 온 결제는 되돌릴 일(환불)로 받는다'''
})

if __name__ == '__main__':
    preview(b)
