import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 862: 중복 처리 막기 첫 실습 (시스템 설계 새 단원 86 "중복 처리 막기", 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 1번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(쇼핑몰 주문·쿠폰)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 780:3(모바일 결제 재시도의 멱등 키를 어디까지 묶을지·보관 기간): 판단 퀴즈. 여기서는 키를 실제로 저장하고 꺼내는 한 줄과, 그때 생기는 틈(실패한 요청의 키)을 손으로 다룬다.
#  - 781(큐 작업자가 같은 결제를 두 번 처리, 처리 중 목록): 작업자 쪽 중복. 여기서는 사용자 요청(버튼 두 번, 동시 요청) 쪽이다.
#  - 778(SET NX 로 캐시 스탬피드 막기)·830:1(예약 작업 잠금): SET NX 를 "잠금" 으로 쓴다. 1번은 SET NX 를 "이 요청 키의 첫 주문 번호 기록" 으로 쓰고 두 번째 요청에 같은 답을 돌려준다.
#  - 780:3(키를 누가 어디까지 묶어 만드나)은 묻지 않는다(2026-12-02 점검: 4번을 키 저장소가 사라질 때로 바꿨다).
#  - 838:3(좌석 조건부 UPDATE): DB 의 조건부 쓰기. 2번은 확인하고 쓰기 사이의 틈을 Redis 집합의 원자적 추가로 닫는다(DB 없이).
# 새 각도: 1 같은 요청 키로 두 번 온 주문에 같은 답 2 확인하고 쓰기 사이의 틈 3 실패한 요청의 키가 재시도를 막음
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 동시에 보낸 요청의 결과(주문 기록 줄 수, 응답)로 판단하고, 결제 스크립트는 채점 쪽에서 다시 놓는다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6399
RC = f'redis-cli -p {PORT}'

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; : > {D}/orders.txt; : > {D}/issued.txt; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(862, '중복 처리 첫 실습: 두 번 눌린 주문, 동시에 받은 쿠폰, 실패한 요청의 키',
               '주문 버튼이 두 번 눌리거나, 같은 사람이 쿠폰 받기를 동시에 여러 번 누르거나, 결제가 실패한 뒤 다시 시도하는 상황을 직접 겪습니다. '
               'Redis 의 `SET NX`·`SADD`·`DEL` 한 줄로 같은 요청이 여러 번 와도 결과가 한 번이게 고치고, 키를 쓸 때 생기는 틈도 확인합니다.',
               'linux', '시스템 설계', 86, 826, '🔁',
               [{"title": "Redis SET 명령 (NX, EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis SADD 명령", "url": "https://redis.io/docs/latest/commands/sadd/"},
                {"title": "Stripe API: Idempotent requests", "url": "https://docs.stripe.com/api/idempotent_requests"}], 862)
b.use_case = '버튼이 두 번 눌리거나 같은 요청이 다시 와서 주문·쿠폰이 두 번 생길 때, 요청 키와 원자적 연산으로 한 번만 처리되게 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 같은 요청 키에 같은 답
ORDER1 = ("#!/bin/sh\n# 주문 접수. 사용: order.sh 요청키 상품\n"
          "# 요청키는 앱이 주문 화면을 열 때 한 번 만들어, 같은 주문을 다시 보낼 때도 그대로 보낸다\n"
          "D=/srv/lab/d1\n"
          f"R=\"{RC}\"\n"
          "key=\"$1\"; item=\"$2\"\n"
          "oid=o$(date +%s%N)\n"
          "sleep 0.3                          # 재고 확인·결제 준비\n"
          "echo \"$oid $key $item\" >> $D/orders.txt\n"
          "echo \"주문 번호 $oid\"\n")
S1 = up('d1', [('order.sh', ORDER1)])
K = 'k=key$(date +%N)'
SAME = ("o=/tmp/.o_$$; for i in 1 2 3 4; do /srv/lab/d1/order.sh $k 키보드 > $o.$i & done; wait; "
        "a=$(cat $o.1); c=$(sort -u $o.2 $o.3 $o.4); rm -f $o.1 $o.2 $o.3 $o.4; ")   # 같은 키로 네 요청을 동시에
b.nt('주문 버튼이 두 번 눌려 주문이 두 개 생겼다',
     '`/srv/lab/d1/order.sh` 를 고쳐서 **같은 요청 키로 두 번 온 주문은 한 번만 접수하고, 두 번째 요청에도 첫 주문 번호를 돌려주게** 하세요. 요청 키가 다르면 각각 접수해야 합니다.\n\n'
     f'- 요청 키는 Redis 의 `idem:요청키` 에 첫 주문 번호를 값으로 두고, **하루(86400초)** 동안 보관합니다. Redis 는 `{RC}` 로 씁니다.\n'
     '- 지금 상태 확인: `/srv/lab/d1/order.sh k1 키보드 & /srv/lab/d1/order.sh k1 키보드; wait; cat /srv/lab/d1/orders.txt` 에 주문이 두 줄 생깁니다.\n'
     '- 채점은 같은 키로 네 요청을 **동시에** 보냅니다.',
     '`SET 키 값 NX EX 초` 는 키가 없을 때만 넣고 `OK` 를 돌려줍니다(이미 있으면 빈 값). `oid=...` 줄 다음에 '
     '`[ "$($R set "idem:$key" "$oid" NX EX 86400)" = OK ] || { echo "주문 번호 $($R get "idem:$key")"; exit 0; }` 를 넣어 보세요.',
     "sed -i '/^oid=/a [ \"$($R set \"idem:$key\" \"$oid\" NX EX 86400)\" = OK ] || { echo \"주문 번호 $($R get \"idem:$key\")\"; exit 0; }' /srv/lab/d1/order.sh\n"
     "/srv/lab/d1/order.sh k1 키보드 & /srv/lab/d1/order.sh k1 키보드; wait; cat /srv/lab/d1/orders.txt\n\n"
     "# 키를 먼저 잡은 요청 하나만 주문을 만들고, 나머지는 같은 답을 받는다. '있는지 보고 넣기' 를 두 번에 나눠 하면 두 요청이 동시에 '없음' 을 보고 둘 다 만든다",
     S1, [chk('같은 키로 동시에 온 요청들에 주문은 하나다', f'{K}; {SAME}[ $(grep -c " $k " /srv/lab/d1/orders.txt) -eq 1 ]'),
          chk('요청 모두 같은 주문 번호를 받는다', f'{K}; {SAME}o=$(grep " $k " /srv/lab/d1/orders.txt | cut -d" " -f1); [ -n "$o" ] && [ "$a" = "주문 번호 $o" ] && [ "$c" = "주문 번호 $o" ]'),
          chk('키가 다르면 따로 접수된다', f'{K}; /srv/lab/d1/order.sh ${{k}}a 마우스 >/dev/null & /srv/lab/d1/order.sh ${{k}}b 마우스 >/dev/null; wait; '
                                         f'[ $(grep -c " ${{k}}a " /srv/lab/d1/orders.txt) -eq 1 ] && [ $(grep -c " ${{k}}b " /srv/lab/d1/orders.txt) -eq 1 ]'),
          chk('요청 키는 하루 동안 보관된다', f'{K}; /srv/lab/d1/order.sh $k 키보드 >/dev/null; t=$({RC} ttl idem:$k); [ "$t" -gt 86000 ] 2>/dev/null && [ "$t" -le 86400 ]')])

# ---------------------------------------------------------------- 2 확인하고 쓰기 사이의 틈
COUPON2 = ("#!/bin/sh\n# 쿠폰 받기: 한 사람에게 한 장만 준다. 사용: coupon.sh 사용자\n"
           "D=/srv/lab/d2\n"
           f"R=\"{RC}\"\n"
           "if grep -qx \"$1\" $D/issued.txt; then echo \"이미 받았습니다\"; exit 0; fi\n"
           "sleep 0.2                          # 쿠폰 코드 만들기\n"
           "echo \"$1\" >> $D/issued.txt\n"
           "echo \"쿠폰 지급: $1\"\n")
S2 = up('d2', [('coupon.sh', COUPON2)])
FIVE = 'u=u$(date +%N); for i in 1 2 3 4 5; do /srv/lab/d2/coupon.sh $u >/dev/null & done; wait; '
b.nt('같은 사람이 쿠폰 받기를 연달아 눌러 세 장을 받았다',
     '`/srv/lab/d2/coupon.sh` 를 고쳐서 **같은 사람이 동시에 여러 번 눌러도 쿠폰은 한 장만** 나가게 하세요. 다른 사람은 각각 한 장씩 받아야 합니다.\n\n'
     '- 지금은 "받은 사람 목록(`issued.txt`)에 있는지 확인" 한 뒤 0.2초 뒤에 목록에 적어서, 그 사이에 온 요청들도 모두 "아직 안 받음" 을 봅니다.\n'
     '- 지금 상태 확인: `for i in 1 2 3; do /srv/lab/d2/coupon.sh mina & done; wait; cat /srv/lab/d2/issued.txt`\n'
     f'- Redis 는 `{RC}` 로 쓸 수 있습니다. 채점은 같은 사람으로 다섯 요청을 동시에 보냅니다.',
     '확인과 기록을 한 번에 하는 명령을 쓰면 틈이 없어집니다. `SADD 집합 값` 은 값이 처음 들어가면 `1`, 이미 있으면 `0` 을 돌려줍니다. '
     '`if grep ...` 줄을 `[ "$($R sadd coupon:issued "$1")" = 1 ] || { echo "이미 받았습니다"; exit 0; }` 로 바꿔 보세요.',
     "sed -i 's#^if grep .*#[ \"$($R sadd coupon:issued \"$1\")\" = 1 ] || { echo \"이미 받았습니다\"; exit 0; }#' /srv/lab/d2/coupon.sh\n"
     "for i in 1 2 3; do /srv/lab/d2/coupon.sh mina & done; wait; cat /srv/lab/d2/issued.txt\n\n"
     "# Redis 는 명령을 하나씩 처리하므로 SADD 의 '없으면 넣고 알려 주기' 사이에 다른 요청이 끼어들지 못한다. DB 라면 유일 제약이나 조건부 쓰기가 같은 일을 한다",
     S2, [chk('같은 사람의 동시 요청에 쿠폰은 한 장이다', f'{FIVE}[ $(grep -cx "$u" /srv/lab/d2/issued.txt) -eq 1 ]'),
          chk('다른 사람은 각각 한 장씩 받는다', 'a=a$(date +%N); c=c$(date +%N); /srv/lab/d2/coupon.sh $a >/dev/null & /srv/lab/d2/coupon.sh $c >/dev/null; wait; '
                                           '[ $(grep -cx "$a" /srv/lab/d2/issued.txt) -eq 1 ] && [ $(grep -cx "$c" /srv/lab/d2/issued.txt) -eq 1 ]')])

# ---------------------------------------------------------------- 3 실패한 요청의 키
ORDER3 = ("#!/bin/sh\n# 주문 접수(1번 실습처럼 요청 키를 쓴다). 사용: order.sh 요청키 상품\n"
          "D=/srv/lab/d3\n"
          f"R=\"{RC}\"\n"
          "key=\"$1\"; item=\"$2\"\n"
          "oid=o$(date +%s%N)\n"
          "[ \"$($R set \"idem:$key\" \"$oid\" NX EX 86400)\" = OK ] || { echo \"주문 번호 $($R get \"idem:$key\")\"; exit 0; }\n"
          "$D/pay.sh \"$oid\" || { echo \"결제 실패\"; exit 1; }\n"
          "echo \"$oid $key $item\" >> $D/orders.txt\n"
          "echo \"주문 번호 $oid\"\n")
PAY_ONCE = ("#!/bin/sh\n# 결제(흉내): 카드사가 잠깐 바빠, 처음 한 번은 실패하고 그다음부터 성공한다\n"
            "if [ ! -f /srv/lab/d3/.paid_once ]; then touch /srv/lab/d3/.paid_once; echo '카드사 응답 없음' >&2; exit 1; fi\nexit 0\n")
S3 = up('d3', [('order.sh', ORDER3), ('pay.sh', PAY_ONCE)])
RESET_PAY = put('/srv/lab/d3/pay.sh', PAY_ONCE) + '; chmod +x /srv/lab/d3/pay.sh; rm -f /srv/lab/d3/.paid_once; '
b.nt('결제가 한 번 실패하자, 다시 눌러도 없는 주문 번호만 돌아온다',
     '`/srv/lab/d3/order.sh` 를 고쳐서 **결제가 실패하면 그 요청 키를 지워, 같은 키로 다시 시도할 수 있게** 하세요. 결제가 성공한 주문은 지금처럼 같은 키로 다시 와도 한 번만 접수돼야 합니다.\n\n'
     '- 지금은 키를 먼저 잡고(`SET NX`) 결제하는데, 결제가 실패해도 키가 남아 있습니다. 그래서 다시 누르면 만들어지지도 않은 주문 번호가 돌아옵니다.\n'
     '- 지금 상태 확인: `/srv/lab/d3/order.sh k1 키보드; /srv/lab/d3/order.sh k1 키보드; cat /srv/lab/d3/orders.txt`\n'
     '- 결제(`pay.sh`)는 처음 한 번 실패하고 그다음부터 성공합니다. 채점은 이 결제를 다시 놓고 같은 키로 여러 번 보냅니다.',
     '결제가 실패하는 곳은 `$D/pay.sh "$oid" || { ... }` 입니다. 중괄호 안 맨 앞에 `$R del "idem:$key" >/dev/null;` 를 넣으면 실패할 때 키가 지워집니다.',
     "sed -i 's#|| { echo \"결제 실패\"; exit 1; }#|| { $R del \"idem:$key\" >/dev/null; echo \"결제 실패\"; exit 1; }#' /srv/lab/d3/order.sh\n"
     "/srv/lab/d3/order.sh k1 키보드; /srv/lab/d3/order.sh k1 키보드; /srv/lab/d3/order.sh k1 키보드; cat /srv/lab/d3/orders.txt\n\n"
     "# 키는 '이 요청을 처리했다' 는 표시라, 처리하지 못했으면 지워야 다시 시도할 수 있다. 결제가 실제로 됐는지 모르는 실패(응답이 끊김)라면 지우기 전에 결제 결과부터 확인한다",
     S3, [chk('결제가 실패한 뒤 같은 키로 다시 하면 주문이 된다', RESET_PAY + f'{K}; /srv/lab/d3/order.sh $k 키보드 >/dev/null; out=$(/srv/lab/d3/order.sh $k 키보드); '
                                                            'o=$(grep " $k " /srv/lab/d3/orders.txt | cut -d" " -f1); [ $(grep -c " $k " /srv/lab/d3/orders.txt) -eq 1 ] && [ "$out" = "주문 번호 $o" ]'),
          chk('성공한 주문은 같은 키로 다시 와도 한 번이다', RESET_PAY + f'{K}; /srv/lab/d3/order.sh $k 키보드 >/dev/null; for i in 1 2 3; do /srv/lab/d3/order.sh $k 키보드 >/dev/null; done; '
                                                        '[ $(grep -c " $k " /srv/lab/d3/orders.txt) -eq 1 ]')])

# 4
b.choice('요청 키를 둔 Redis 가 다시 시작됐다',
         '1번 실습처럼 요청 키를 Redis 에만 하루 동안 둡니다. 어느 날 Redis 가 저장 없이 다시 시작되어 키가 모두 사라졌습니다. 바로 그때 응답을 못 받은 앱들이 같은 키로 주문을 다시 보내고 있었습니다. 일어날 수 있는 일과 대책으로 맞는 것은?',
         '키가 사라지면 다시 온 요청은 처음 온 요청처럼 보입니다.',
         ['다시 온 주문이 새로 접수될 수 있으니, 주문 표에도 요청 키 유일 제약을 둔다',
          'Redis 가 다시 시작되면 앱의 요청 키도 함께 바뀌므로 중복은 생기지 않는다',
          '키가 없으면 SET NX 가 실패하므로, 다시 온 주문은 모두 거절된다',
          '하루 보관을 한 시간으로 줄이면, 재시작 때 한꺼번에 사라질 키가 줄어 중복이 없어진다'], 0,
         '키가 사라지면 같은 키로 다시 온 주문도 SET NX 가 성공해 새로 접수됩니다. 빠르지만 사라질 수 있는 저장소(Redis)는 앞에서 대부분을 막고, 주문 표의 요청 키 유일 제약이 마지막으로 막게 두면 재시작 때도 주문이 두 번 생기지 않습니다. '
         '앱의 키는 서버 재시작과 상관없이 그대로이고, 키가 없으면 SET NX 는 성공합니다(거절이 아님). 보관을 줄이면 오히려 늦게 다시 온 요청을 못 알아봅니다.')
# 5
b.fill('없을 때만 넣기', '요청 키가 아직 없을 때만 첫 주문 번호를 넣고, 하루 뒤에 지워지게 하려 합니다. 빈칸을 채우세요.', '"없으면(Not eXists)" 을 뜻하는 옵션입니다.',
       f'{RC} set "idem:$key" "$oid" {{0}} EX 86400', ['NX', 'XX', 'GET', 'KEEPTTL'], [0],
       '`NX` 는 키가 없을 때만 넣고, 넣었으면 `OK` 를 돌려줍니다. `XX` 는 반대로 이미 있을 때만 바꾸고, `GET` 은 넣으면서 예전 값을 돌려주며(없을 때만 넣지는 않음), `KEEPTTL` 은 남은 만료 시간을 그대로 둡니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 주문하기 전에 요청 키(idem:키)를 SET NX 로 잡는다. 이미 있으면 새로 주문하지 않고 그때의 주문 번호를 돌려준다
```edit /srv/lab/d1/order.sh
 oid=o$(date +%s%N)
+[ "$($R set "idem:$key" "$oid" NX EX 86400)" = OK ] || { echo "주문 번호 $($R get "idem:$key")"; exit 0; }
 sleep 0.3                          # 재고 확인·결제 준비
```

/srv/lab/d1/order.sh k1 키보드 & /srv/lab/d1/order.sh k1 키보드; wait; cat /srv/lab/d1/orders.txt

# 키를 먼저 잡은 요청 하나만 주문을 만들고, 나머지는 같은 답을 받는다. '있는지 보고 넣기' 를 두 번에 나눠 하면 두 요청이 동시에 '없음' 을 보고 둘 다 만든다''',
    2: '''# 파일을 읽어 보고 정하지 말고 SADD 의 결과로 정한다. SADD 는 새로 들어갔을 때만 1 을 돌려줘서, 동시에 눌러도 한 번만 1 이 나온다
```edit /srv/lab/d2/coupon.sh
 R="redis-cli -p 6399"
-if grep -qx "$1" $D/issued.txt; then echo "이미 받았습니다"; exit 0; fi
+[ "$($R sadd coupon:issued "$1")" = 1 ] || { echo "이미 받았습니다"; exit 0; }
 sleep 0.2                          # 쿠폰 코드 만들기
```

for i in 1 2 3; do /srv/lab/d2/coupon.sh mina & done; wait; cat /srv/lab/d2/issued.txt

# Redis 는 명령을 하나씩 처리하므로 SADD 의 '없으면 넣고 알려 주기' 사이에 다른 요청이 끼어들지 못한다. DB 라면 유일 제약이나 조건부 쓰기가 같은 일을 한다''',
    3: '''# 결제가 실패하면 잡아 둔 요청 키를 지워, 다시 눌렀을 때 새로 주문할 수 있게 한다
```edit /srv/lab/d3/order.sh
 [ "$($R set "idem:$key" "$oid" NX EX 86400)" = OK ] || { echo "주문 번호 $($R get "idem:$key")"; exit 0; }
-$D/pay.sh "$oid" || { echo "결제 실패"; exit 1; }
+$D/pay.sh "$oid" || { $R del "idem:$key" >/dev/null; echo "결제 실패"; exit 1; }
 echo "$oid $key $item" >> $D/orders.txt
```

/srv/lab/d3/order.sh k2 키보드; /srv/lab/d3/order.sh k2 키보드; /srv/lab/d3/order.sh k2 키보드; cat /srv/lab/d3/orders.txt

# 키는 '이 요청을 처리했다' 는 표시라, 처리하지 못했으면 지워야 다시 시도할 수 있다. 결제가 실제로 됐는지 모르는 실패(응답이 끊김)라면 지우기 전에 결제 결과부터 확인한다'''
})

if __name__ == '__main__':
    preview(b)
