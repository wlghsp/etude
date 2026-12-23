import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 902: 여러 서비스에 걸친 작업 첫 실습 (시스템 설계 단원 92, 2026-12-03 사용자 요청 "하나하나 추가해 나가시죠", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 1번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(주문·재고·결제·메일)는 900·901 과 같은 쇼핑몰(추정). 서비스는 셸 스크립트로, 서비스마다 다른 DB 는 Redis 키로 흉내 낸다.
# 비교한 세트:
#  - 900(보상 짝·메일 뒤로·보상 다시 시도 판단 퀴즈): 같은 개념을 셸로 직접 고친다. 퀴즈 문항의 상황을 그대로 묻지 않고 손으로 만든다.
#  - 828(큐 첫 실습: 실패하면 다시 넣기): 메일 큐의 재시도다. 3번은 "되돌리기" 가 실패했을 때 할 일을 남기는 것이라 대상이 다르다.
#  - 901:6(단계 순서 고르기): 점검(2026-12-03) 권고로 4번을 순서가 아니라 '실패한 단계는 되돌리지 않는다' 로 바꿨다.
#  - 862(중복 처리 실습)·871(아웃박스 실습): SET NX·MULTI 는 쓰지 않는다. 3번의 두 번 돌려놓기 방지는 "실패했을 때만 남기기" 로 확인한다.
# 새 각도: 1 실패한 뒤 앞 단계 되돌리기 2 되돌릴 수 없는 단계를 마지막으로 3 되돌리기가 실패하면 할 일로 남겼다가 다시 하기
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 서비스 스크립트(stock.sh·pay.sh 등)를 다시 놓고, 주문 번호·상품 이름을 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6384
RC = f'redis-cli -p {PORT}'

STOCK = ("#!/bin/sh\n# 재고 서비스. 사용: stock.sh take|release 상품  (take: 하나 잡기, release: 하나 돌려놓기)\n"
         "D=$(dirname \"$0\")\n"
         "[ -e $D/stock.down ] && { echo \"503 재고 서비스 배포 중\" >&2; exit 1; }\n"
         f"R=\"{RC}\"\n"
         "case $1 in\n"
         "  take)    [ \"$($R get stock:$2)\" -gt 0 ] 2>/dev/null || { echo \"409 품절 $2\" >&2; exit 1; }; $R decr stock:$2 >/dev/null ;;\n"
         "  release) $R incr stock:$2 >/dev/null ;;\n"
         "esac\n")
PAY = ("#!/bin/sh\n# 결제 서비스. 사용: pay.sh 주문번호 금액  (5만 원을 넘으면 한도 초과로 거절)\n"
       "[ \"$2\" -le 50000 ] || { echo \"402 한도 초과 $1\" >&2; exit 1; }\n"
       "echo \"결제 $1 $2\" >> $(dirname \"$0\")/pay.log\n")
MAIL = ("#!/bin/sh\n# 메일 발송. 사용: mail.sh 주문번호  (보낸 메일은 되돌릴 수 없다)\n"
        "echo \"주문 완료 $1\" >> $(dirname \"$0\")/mail.log\n")

def up(t, files):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + f'; touch {D}/pay.log {D}/mail.log; {RC} set stock:pen 5 >/dev/null')

def reset(t, names):
    D = f'/srv/lab/{t}'
    src = {'stock.sh': STOCK, 'pay.sh': PAY, 'mail.sh': MAIL}
    return '; '.join(put(f'{D}/{n}', src[n]) for n in names) + '; chmod +x ' + ' '.join(f'{D}/{n}' for n in names) + f'; rm -f {D}/stock.down; '

b = SetBuilder(902, '여러 서비스 작업 첫 실습: 결제가 거절되면 재고 돌려놓기, 메일은 마지막에, 돌려놓기가 실패하면 나중에 다시',
               '재고·결제·메일을 차례로 부르는 주문 스크립트가 결제 거절 뒤 재고를 빠진 채로 두거나, 결제 전에 "주문 완료" 메일을 보내거나, 재고 서비스가 배포 중이라 돌려놓기를 놓치는 문제를 직접 겪습니다. '
               '실패한 단계 앞의 일을 되돌리는 줄을 넣고, 되돌릴 수 없는 메일을 마지막으로 옮기고, 실패한 되돌리기를 할 일 목록에 남겨 다시 합니다.',
               'linux', '시스템 설계', 92, 844, '🧩',
               [{"title": "Saga pattern (microservices.io)", "url": "https://microservices.io/patterns/data/saga.html"},
                {"title": "Azure Architecture Center: Compensating Transaction pattern", "url": "https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction"},
                {"title": "Redis RPUSH 명령", "url": "https://redis.io/docs/latest/commands/rpush/"}], 902)
b.use_case = '여러 서비스를 차례로 부르는 작업이 중간에 실패해 재고·메일이 어긋날 때, 되돌리는 줄과 단계 순서를 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 결제 거절 뒤 재고 돌려놓기
ORDER1 = ("#!/bin/sh\n# 주문. 사용: order.sh 주문번호 상품 금액\n"
          "D=/srv/lab/s1\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status PENDING >/dev/null\n"
          "$D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; echo \"409 품절 $1\"; exit 1; }\n"
          "if ! $D/pay.sh $1 $3; then\n"
          "  $R hset order:$1 status CANCELLED >/dev/null\n"
          "  echo \"402 결제 거절 $1\"; exit 1\n"
          "fi\n"
          "$R hset order:$1 status PAID >/dev/null\n"
          "echo \"200 주문 $1\"\n")
S1 = up('s1', [('order.sh', ORDER1), ('stock.sh', STOCK), ('pay.sh', PAY)])
R1 = reset('s1', ['stock.sh', 'pay.sh'])
O1 = '/srv/lab/s1/order.sh'
b.nt('결제가 거절된 주문의 재고가 빠진 채로 남는다',
     f'`{O1}` 를 고쳐서 **결제가 거절되면 앞에서 잡은 재고를 하나 돌려놓게** 하세요. 결제가 된 주문은 지금처럼 재고가 하나 줄어야 합니다.\n\n'
     '- 재고는 `/srv/lab/s1/stock.sh take|release 상품` 으로 잡고 돌려놓습니다. 결제는 5만 원을 넘으면 거절됩니다.\n'
     f'- 지금 상태 확인: `{RC} get stock:pen` → `{O1} o1 pen 90000` → 다시 `{RC} get stock:pen` (5 에서 4 로 줄어 있습니다)\n'
     '- `stock.sh`·`pay.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '결제가 거절되는 `if` 블록 안에 `$D/stock.sh release $2` 한 줄을 넣으면 됩니다. `vi` 로 열어 넣거나, '
     '`sed -i \'/402 결제 거절/i 넣을 줄\' 파일` 로 "결제 거절" 을 알리는 줄 앞에 넣을 수 있습니다.',
     f"sed -i '/402 결제 거절/i \\  $D/stock.sh release $2' {O1}\n"
     f"{RC} set stock:pen 5; {O1} o1 pen 90000; {RC} get stock:pen\n\n"
     "# 서비스마다 DB 가 따로라 한 트랜잭션으로 묶을 수 없으니, 앞 단계(재고 잡기)마다 되돌리는 동작(재고 돌려놓기)을 짝으로 두고 뒤 단계가 실패하면 실행한다. 품절로 실패한 경우는 잡은 재고가 없으니 돌려놓지 않는다",
     S1, [chk('결제가 거절되면 재고가 원래대로 돌아오고 주문은 취소된다',
              R1 + f'id=a$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O1} $id $it 90000 >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 5 ] && [ "$({RC} hget order:$id status)" = CANCELLED ]'),
          chk('결제가 된 주문은 재고가 하나 줄고 결제 완료가 된다',
              R1 + f'id=b$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O1} $id $it 1000 >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 4 ] && [ "$({RC} hget order:$id status)" = PAID ]'),
          chk('품절로 실패한 주문은 재고를 늘리지 않는다',
              R1 + f'id=c$(date +%N); it=p$id; {RC} set stock:$it 0 >/dev/null; {O1} $id $it 1000 >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 0 ] && [ "$({RC} hget order:$id status)" = CANCELLED ]')])

# ---------------------------------------------------------------- 2 메일은 마지막에
ORDER2 = ("#!/bin/sh\n# 주문. 사용: order.sh 주문번호 상품 금액\n"
          "D=/srv/lab/s2\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status PENDING >/dev/null\n"
          "$D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; echo \"409 품절 $1\"; exit 1; }\n"
          "$D/mail.sh $1\n"
          "if ! $D/pay.sh $1 $3; then\n"
          "  $D/stock.sh release $2\n"
          "  $R hset order:$1 status CANCELLED >/dev/null\n"
          "  echo \"402 결제 거절 $1\"; exit 1\n"
          "fi\n"
          "$R hset order:$1 status PAID >/dev/null\n"
          "echo \"200 주문 $1\"\n")
S2 = up('s2', [('order.sh', ORDER2), ('stock.sh', STOCK), ('pay.sh', PAY), ('mail.sh', MAIL)])
R2 = reset('s2', ['stock.sh', 'pay.sh', 'mail.sh'])
O2 = '/srv/lab/s2/order.sh'
M2 = '/srv/lab/s2/mail.log'
b.nt('결제가 거절된 손님에게 "주문 완료" 메일이 갔다',
     f'`{O2}` 를 고쳐서 **"주문 완료" 메일(`mail.sh`)을 결제가 된 뒤에만 보내게** 하세요. 결제가 된 주문에는 메일이 한 통 가야 합니다.\n\n'
     f'- 보낸 메일은 `{M2}` 에 한 줄씩 남습니다. 보낸 메일은 되돌릴 수 없습니다.\n'
     f'- 지금 상태 확인: `{O2} o2 pen 90000; cat {M2}` (결제가 거절됐는데 메일이 있습니다)\n'
     '- `stock.sh`·`pay.sh`·`mail.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '`$D/mail.sh $1` 줄을 지우고, 주문을 `PAID` 로 바꾸는 줄 다음에 다시 넣으면 됩니다. '
     '`sed -i \'/mail.sh/d\' 파일` 로 지우고, `sed -i \'/status PAID/a 넣을 줄\' 파일` 로 그 줄 뒤에 붙일 수 있습니다.',
     f"sed -i '/mail.sh/d' {O2}\nsed -i '/status PAID/a $D/mail.sh $1' {O2}\n"
     f"{O2} o2 pen 90000; {O2} o3 pen 1000; cat {M2}\n\n"
     "# 되돌릴 수 없는 단계는 실패할 수 있는 단계가 모두 끝난 뒤에 둔다. 그러면 메일을 보낼 때는 주문이 이미 확정되어 되돌릴 일이 없다",
     S2, [chk('결제가 거절된 주문에는 메일이 가지 않는다',
              R2 + f'id=a$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O2} $id $it 90000 >/dev/null 2>&1; [ "$(grep -cx "주문 완료 $id" {M2})" = 0 ] && [ "$({RC} get stock:$it)" = 5 ]'),
          chk('결제가 된 주문에는 메일이 한 통 간다',
              R2 + f'id=b$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O2} $id $it 1000 >/dev/null 2>&1; [ "$(grep -cx "주문 완료 $id" {M2})" = 1 ] && [ "$({RC} hget order:$id status)" = PAID ]')])

# ---------------------------------------------------------------- 3 되돌리기가 실패하면 할 일로 남기기
ORDER3 = ("#!/bin/sh\n# 주문. 사용: order.sh 주문번호 상품 금액\n"
          "D=/srv/lab/s3\n"
          f"R=\"{RC}\"\n"
          "$R hset order:$1 status PENDING >/dev/null\n"
          "$D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; echo \"409 품절 $1\"; exit 1; }\n"
          "if ! $D/pay.sh $1 $3; then\n"
          "  $D/stock.sh release $2 || echo \"재고 돌려놓기 실패 $2\" >&2\n"
          "  $R hset order:$1 status CANCELLED >/dev/null\n"
          "  echo \"402 결제 거절 $1\"; exit 1\n"
          "fi\n"
          "$R hset order:$1 status PAID >/dev/null\n"
          "echo \"200 주문 $1\"\n")
RETRY3 = ("#!/bin/sh\n# 할 일 목록(todo)에 남은 재고 돌려놓기를 앞에서부터 다시 한다. 또 실패하면 목록에 그대로 두고 멈춘다. 사용: retry.sh\n"
          "D=/srv/lab/s3\n"
          f"R=\"{RC}\"\n"
          "while it=$($R lindex todo 0); [ -n \"$it\" ]; do\n"
          "  $D/stock.sh release $it || break\n"
          "  $R lpop todo >/dev/null\n"
          "done\n")
S3 = up('s3', [('order.sh', ORDER3), ('stock.sh', STOCK), ('pay.sh', PAY), ('retry.sh', RETRY3)])
R3 = reset('s3', ['stock.sh', 'pay.sh']) + put('/srv/lab/s3/retry.sh', RETRY3) + '; chmod +x /srv/lab/s3/retry.sh; ' + f'{RC} del todo >/dev/null; '
O3 = '/srv/lab/s3/order.sh'
b.nt('재고 서비스가 배포 중일 때 거절된 주문의 재고가 돌아오지 않는다',
     f'`{O3}` 를 고쳐서 **재고 돌려놓기가 실패하면 그 상품 이름을 Redis 목록 `todo` 끝에 남기게** 하세요. 남긴 일은 이미 있는 `/srv/lab/s3/retry.sh` 가 재고 서비스가 돌아온 뒤 다시 합니다.\n\n'
     '- 재고 서비스는 `/srv/lab/s3/stock.down` 파일이 있는 동안 "배포 중" 으로 모든 요청을 거절합니다.\n'
     '- 직접 해 보려면 `/srv/lab/s3/pay.sh` 의 첫 줄 다음에 `touch /srv/lab/s3/stock.down` 을 넣어, 재고를 잡은 뒤 배포가 시작되는 상황을 만들어 보세요. '
     f'그다음 `{RC} set stock:pen 5; {O3} o4 pen 90000; rm /srv/lab/s3/stock.down; /srv/lab/s3/retry.sh; {RC} get stock:pen` 이 지금은 4 입니다.\n'
     '- 돌려놓기가 **성공하면 남기지 않아야** 합니다(남기면 retry.sh 가 한 번 더 돌려놓습니다). `stock.sh`·`pay.sh`·`retry.sh` 는 채점이 다시 놓습니다.',
     '실패했을 때만 무언가를 하려면 `명령 || 실패하면 할 일` 을 씁니다. 지금은 실패하면 메시지만 찍고 끝납니다. '
     '`echo "재고 돌려놓기 실패 $2" >&2` 대신 `$R rpush todo $2 >/dev/null` 을 쓰면 됩니다.',
     f"sed -i 's#|| echo \"재고 돌려놓기 실패 $2\" >&2#|| $R rpush todo $2 >/dev/null#' {O3}\n"
     f"grep release {O3}\n\n"
     "# 되돌리는 동작은 실패해도 포기할 수 없다. 할 일로 남겨 두고, 서비스가 돌아온 뒤 성공할 때까지 다시 한다. 성공했을 때까지 남기면 두 번 돌려놓아 재고가 실제보다 많아진다",
     # 재고를 잡은 뒤에 배포가 시작되는 상황: 가짜 pay.sh 가 거절하면서 stock.down 을 만든다
     S3, [chk('돌려놓기가 실패한 재고는 재고 서비스가 돌아온 뒤 원래대로 돌아온다',
              R3 + put('/srv/lab/s3/pay.sh', "#!/bin/sh\ntouch /srv/lab/s3/stock.down\nexit 1\n") + '; chmod +x /srv/lab/s3/pay.sh; '
              f'id=a$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O3} $id $it 1000 >/dev/null 2>&1; rm -f /srv/lab/s3/stock.down; mid=$({RC} get stock:$it); '
              f'/srv/lab/s3/retry.sh >/dev/null 2>&1; [ "$mid" = 4 ] && [ "$({RC} get stock:$it)" = 5 ] && [ "$({RC} hget order:$id status)" = CANCELLED ]'),
          chk('돌려놓기가 성공한 주문은 할 일로 남지 않아 재고가 늘어나지 않는다',
              R3 + f'id=b$(date +%N); it=p$id; {RC} set stock:$it 5 >/dev/null; {O3} $id $it 90000 >/dev/null 2>&1; /srv/lab/s3/retry.sh >/dev/null 2>&1; [ "$({RC} get stock:$it)" = 5 ] && [ "$({RC} llen todo)" = 0 ]')])

# 4
b.choice('품절로 재고 잡기가 실패했다. 무엇을 되돌릴까',
         '1번 실습의 주문은 "주문을 처리 중으로 만든다 → 재고를 잡는다 → 결제한다" 순서입니다. 이번에는 재고 잡기가 품절로 실패했습니다. 무엇을 되돌려야 할까요?',
         '되돌리기는 이미 성공한 단계에만 합니다. 실패한 단계는 한 일이 없습니다.',
         ['재고는 잡히지 않았으니 돌려놓지 않고, 주문만 취소로 바꾼다',
          '재고 잡기를 시도했으니 재고를 하나 돌려놓고, 주문을 취소로 바꾼다',
          '결제까지 가지 않았으니 결제를 취소하는 요청도 함께 보내 둔다',
          '아무것도 바꾸지 않고, 손님이 다시 주문하면 같은 주문을 이어 간다'], 0,
         '되돌리기는 성공한 단계의 반대 동작이라, 실패한 재고 잡기와 시작도 안 한 결제는 되돌릴 것이 없습니다. 주문만 "처리 중" 에서 "취소" 로 바꿉니다. '
         '재고를 돌려놓으면 잡지도 않은 재고가 하나 늘어 실제보다 많아집니다(1번 실습의 세 번째 완료 조건). 하지 않은 결제를 취소하는 요청은 결제사에 쓸데없는 호출만 남기고, 주문을 처리 중으로 두면 끝나지 않은 주문이 쌓입니다.')
# 5
b.fill('실패했을 때만 할 일 남기기', '3번 실습처럼, 재고 돌려놓기가 실패했을 때만 할 일 목록에 남기려 합니다. 빈칸을 채우세요.', '앞 명령이 실패(0 이 아닌 종료 코드)했을 때만 뒤 명령을 실행하는 연산자입니다.',
       '/srv/lab/s3/stock.sh release pen {0} ' + RC + ' rpush todo pen', ['||', '&&', ';', '|'], [0],
       '`A || B` 는 A 가 실패했을 때만 B 를 실행합니다. `&&` 는 성공했을 때만 실행해 성공한 돌려놓기를 또 남기고(두 번 돌려놓음), `;` 는 결과와 상관없이 늘 실행하며, `|` 는 A 의 출력을 B 의 입력으로 넘길 뿐입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 결제가 거절되면 잡아 둔 재고를 돌려놓는다
```edit /srv/lab/s1/order.sh
   $R hset order:$1 status CANCELLED >/dev/null
+  $D/stock.sh release $2
   echo "402 결제 거절 $1"; exit 1
```

redis-cli -p 6384 set stock:pen 5; /srv/lab/s1/order.sh o1 pen 90000; redis-cli -p 6384 get stock:pen

# 서비스마다 DB 가 따로라 한 트랜잭션으로 묶을 수 없으니, 앞 단계(재고 잡기)마다 되돌리는 동작(재고 돌려놓기)을 짝으로 두고 뒤 단계가 실패하면 실행한다. 품절로 실패한 경우는 잡은 재고가 없으니 돌려놓지 않는다''',
    2: '''# 메일 보내는 줄을 결제가 끝난 뒤(PAID 로 바꾼 다음)로 옮긴다
```edit /srv/lab/s2/order.sh
 $D/stock.sh take $2 || { $R hset order:$1 status CANCELLED >/dev/null; echo "409 품절 $1"; exit 1; }
-$D/mail.sh $1
 if ! $D/pay.sh $1 $3; then
```

```edit /srv/lab/s2/order.sh
 $R hset order:$1 status PAID >/dev/null
+$D/mail.sh $1
 echo "200 주문 $1"
```

: > /srv/lab/s2/mail.log; /srv/lab/s2/order.sh o2 pen 90000; /srv/lab/s2/order.sh o3 pen 1000; cat /srv/lab/s2/mail.log

# 되돌릴 수 없는 단계는 실패할 수 있는 단계가 모두 끝난 뒤에 둔다. 그러면 메일을 보낼 때는 주문이 이미 확정되어 되돌릴 일이 없다''',
    3: '''# 돌려놓기가 실패하면 화면에만 찍지 말고 할 일 목록(todo)에 남긴다
```edit /srv/lab/s3/order.sh
 if ! $D/pay.sh $1 $3; then
-  $D/stock.sh release $2 || echo "재고 돌려놓기 실패 $2" >&2
+  $D/stock.sh release $2 || $R rpush todo $2 >/dev/null
   $R hset order:$1 status CANCELLED >/dev/null
```

grep release /srv/lab/s3/order.sh

# 되돌리는 동작은 실패해도 포기할 수 없다. 할 일로 남겨 두고, 서비스가 돌아온 뒤 성공할 때까지 다시 한다. 성공했을 때까지 남기면 두 번 돌려놓아 재고가 실제보다 많아진다'''
})

if __name__ == '__main__':
    preview(b)
