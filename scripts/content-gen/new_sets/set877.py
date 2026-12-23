import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 877: 여러 고객사 나눠 쓰기 첫 실습 (시스템 설계 새 단원 91, 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 6번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(주문 목록, 고객사 설정, 보고서 작업 큐)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 875·876(고객사 나눠 쓰기 판단 퀴즈): 같은 개념(공통 층에서 고객사 거르기, 고객사별 몫)을 셸과 Redis 로 직접 고친다.
#  - 865(요청 한도 실습, INCR): 3번은 한도가 아니라 고객사별 큐를 돌아가며 꺼내는 공정한 처리다.
#  - 827:3(캐시 키에 사용자가 빠져 남의 장바구니가 보임): 같은 모양이라 캐시 키 과제는 넣지 않았다. 2번은 876:3 의 주소 고객사 ID 확인을 직접 고친다.
# 새 각도: 1 모든 조회가 지나는 공통 층에서 고객사 거르기 2 주소의 고객사를 토큰의 소속과 맞춰 보기 3 고객사별 큐를 돌아가며 꺼내기
# 학습자는 root (etude-linux, Redis 6.0). 경로는 모두 절대 경로.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6386
RC = f'redis-cli -p {PORT}'

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + extra)

b = SetBuilder(877, '고객사 나눠 쓰기 첫 실습: 다른 회사 주문이 보인다, 주소를 바꾸니 다른 회사 청구서가 보인다, 큰 고객사 작업에 밀린다',
               '여러 고객사가 함께 쓰는 작은 서비스에서, 고객사 조건이 빠진 조회 층 때문에 다른 회사 주문이 보이거나, 주소의 고객사 이름만 바꿔도 다른 회사 청구서가 보이거나, '
               '큰 고객사의 작업이 큐를 채워 작은 고객사가 한참 기다리는 문제를 스크립트 몇 줄로 고칩니다.',
               'linux', '시스템 설계', 91, 841, '🏢',
               [{"title": "AWS: SaaS tenant isolation strategies", "url": "https://docs.aws.amazon.com/whitepapers/latest/saas-tenant-isolation-strategies/saas-tenant-isolation-strategies.html"},
                {"title": "GNU awk: 변수 넘기기(-v)", "url": "https://www.gnu.org/software/gawk/manual/html_node/Options.html"},
                {"title": "Redis LPOP 명령", "url": "https://redis.io/docs/latest/commands/lpop/"}], 877)
b.use_case = '여러 고객사가 함께 쓰는 서비스에서 다른 회사 데이터가 보이거나 한 고객사가 처리를 독차지할 때 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 공통 층에서 거르기
ORDERS = 'tenant,id,amount\nacme,o1,100\nbeta,o2,250\nacme,o3,40\ngamma,o4,70\nbeta,o5,30\n'
ROWS1 = ("#!/bin/sh\n# 공통 조회 층: 모든 화면은 주문을 이 스크립트로만 읽는다. 사용: rows.sh 고객사\n"
         "D=/srv/lab/m1\n"
         "tail -n +2 $D/orders.csv\n")
LIST1 = ("#!/bin/sh\n# 주문 번호 목록 화면. 사용: list.sh 고객사\nD=/srv/lab/m1\n$D/rows.sh \"$1\" | cut -d, -f2\n")
TOTAL1 = ("#!/bin/sh\n# 매출 합계 화면. 사용: total.sh 고객사\nD=/srv/lab/m1\n$D/rows.sh \"$1\" | awk -F, '{s += $3} END {print s + 0}'\n")
S1 = up('m1', [('rows.sh', ROWS1), ('list.sh', LIST1), ('total.sh', TOTAL1)], '; ' + put('/srv/lab/m1/orders.csv', ORDERS))
RESET1 = (put('/srv/lab/m1/list.sh', LIST1) + '; ' + put('/srv/lab/m1/total.sh', TOTAL1) + '; ' + put('/srv/lab/m1/orders.csv', ORDERS)
          + '; chmod +x /srv/lab/m1/list.sh /srv/lab/m1/total.sh; ')
b.nt('acme 의 주문 화면에 beta 의 주문이 보인다',
     '`/srv/lab/m1/rows.sh` 를 고쳐서 **넘겨받은 고객사의 주문 줄만** 내게 하세요. 모든 화면(`list.sh`, `total.sh`)이 이 스크립트로 주문을 읽으므로, 여기 한 곳만 고치면 모든 화면이 고객사별로 걸러집니다.\n\n'
     '- 주문은 `/srv/lab/m1/orders.csv` 에 `고객사,주문번호,금액` 으로 있습니다(첫 줄은 머리글).\n'
     '- 지금 상태 확인: `/srv/lab/m1/list.sh acme; /srv/lab/m1/total.sh acme` 가 모든 고객사의 주문과 합계를 냅니다.\n'
     '- 고객사를 넘기지 않으면(빈 값) 아무 줄도 내지 않아야 합니다. `list.sh`·`total.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '`awk -F, -v t="$1" \'NR > 1 && $1 == t\' 파일` 은 쉼표로 나눈 첫 칸이 고객사와 같은 줄만 냅니다(`NR > 1` 은 머리글 건너뛰기). `tail` 줄을 이것으로 바꿔 보세요.',
     "sed -i 's#^tail .*#awk -F, -v t=\"$1\" '\"'\"'NR > 1 \\&\\& $1 == t'\"'\"' $D/orders.csv#' /srv/lab/m1/rows.sh\n"
     "/srv/lab/m1/list.sh acme; /srv/lab/m1/total.sh acme; /srv/lab/m1/total.sh beta\n\n"
     "# 고객사 조건을 화면마다 넣으면 언젠가 하나가 빠진다. 모든 조회가 지나는 한 곳(공통 층, DB 의 행 수준 보안)에서 거르면 새 화면도 자동으로 걸러진다",
     S1, [chk('주문 목록에 그 고객사 주문만 나온다', RESET1 + 'out=$(/srv/lab/m1/list.sh acme | tr "\\n" " "); [ "$out" = "o1 o3 " ]'),
          chk('매출 합계도 그 고객사 것만 더한다', RESET1 + '[ "$(/srv/lab/m1/total.sh beta)" = 280 ] && [ "$(/srv/lab/m1/total.sh gamma)" = 70 ]'),
          chk('고객사가 비어 있으면 아무 주문도 내지 않는다', RESET1 + 'out=$(/srv/lab/m1/rows.sh "" 2>/dev/null); [ -z "$out" ] && [ -n "$(/srv/lab/m1/rows.sh acme)" ]')])

# ---------------------------------------------------------------- 2 주소의 고객사를 토큰으로 확인
INV = 'acme,i1,100\nbeta,i2,250\nacme,i3,40\n'
TOK = 'tok-acme acme\ntok-beta beta\n'
API2 = ("#!/bin/sh\n# 청구서 API: GET /tenants/고객사/invoices 흉내. 사용: api.sh 토큰 주소의고객사\n"
        "D=/srv/lab/m2\n"
        "grep -q \"^$1 \" $D/tokens.txt || { echo \"401 로그인이 필요합니다\"; exit 1; }   # 토큰 확인(로그인)\n"
        "awk -F, -v t=\"$2\" '$1 == t' $D/invoices.csv\n")
S2 = up('m2', [('api.sh', API2)], '; ' + put('/srv/lab/m2/invoices.csv', INV) + '; ' + put('/srv/lab/m2/tokens.txt', TOK))
RESET2 = put('/srv/lab/m2/invoices.csv', INV) + '; ' + put('/srv/lab/m2/tokens.txt', TOK) + '; '
A2 = '/srv/lab/m2/api.sh'
b.nt('주소의 고객사 이름을 바꾸니 다른 회사 청구서가 보인다',
     f'`{A2}` 를 고쳐서 **토큰의 소속 고객사와 주소의 고객사가 다르면 `403` 으로 시작하는 줄을 출력하고 실패로** 끝나게 하세요. 같으면 지금처럼 그 고객사의 청구서를 내야 하고, 없는 토큰은 지금처럼 `401` 입니다.\n\n'
     '- 토큰과 소속 고객사는 `/srv/lab/m2/tokens.txt` 에 `토큰 고객사` 로 있습니다.\n'
     f'- 지금 상태 확인: `{A2} tok-acme acme; {A2} tok-acme beta` 가 두 번째에도 beta 의 청구서를 냅니다.\n'
     '- `tokens.txt`·`invoices.csv` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).',
     '토큰의 소속은 `awk -v k="$1" \'$1 == k {print $2}\' $D/tokens.txt` 로 읽습니다. `awk -F,` 줄 앞에 '
     '`own=$(awk -v k="$1" \'$1 == k {print $2}\' $D/tokens.txt); [ "$own" = "$2" ] || { echo "403 다른 고객사입니다"; exit 1; }` 를 넣어 보세요.',
     "sed -i '/^awk -F,/i own=$(awk -v k=\"$1\" '\"'\"'$1 == k {print $2}'\"'\"' $D/tokens.txt); [ \"$own\" = \"$2\" ] || { echo \"403 다른 고객사입니다\"; exit 1; }' " + A2 + "\n"
     f"{A2} tok-acme acme; {A2} tok-acme beta\n\n"
     "# 사용자가 바꿀 수 있는 값(주소, 쿼리, 본문)으로 고객사를 정하지 않는다. 서버가 확인한 토큰의 소속과 맞는지 보고, 아니면 거절한다",
     S2, [chk('자기 고객사의 청구서는 그대로 받는다', RESET2 + f'out=$({A2} tok-acme acme | cut -d, -f2 | tr "\\n" " "); [ "$out" = "i1 i3 " ]'),
          chk('다른 고객사 주소는 403 으로 거절되고 아무것도 보이지 않는다', RESET2 + 't=$(date +%N); echo "tok-$t a$t" >> /srv/lab/m2/tokens.txt; echo "a$t,y$t,9" >> /srv/lab/m2/invoices.csv; echo "b$t,x$t,5" >> /srv/lab/m2/invoices.csv; '
                                                         f'out=$({A2} tok-$t b$t); r=$?; out2=$({A2} tok-acme beta); r2=$?; ok=$({A2} tok-$t a$t | cut -d, -f2); '
                                                         '[ $r -ne 0 ] && echo "$out" | grep -q "^403" && ! echo "$out" | grep -q "x$t" && [ $r2 -ne 0 ] && ! echo "$out2" | grep -q "i2" && [ "$ok" = "y$t" ]'),
          chk('없는 토큰은 여전히 401 이다', RESET2 + f'out=$({A2} tok-zzz acme); r=$?; [ $r -ne 0 ] && echo "$out" | grep -q "^401"')])

# ---------------------------------------------------------------- 3 고객사별 큐를 돌아가며
ENQ3 = ("#!/bin/sh\n# 보고서 작업 넣기: 고객사별 큐 q:고객사 에 넣고, 고객사 목록에 더한다. 사용: enqueue.sh 고객사 작업\n"
        f"R=\"{RC}\"\n"
        "$R rpush \"q:$1\" \"$2\" >/dev/null\n"
        "$R sadd tenants \"$1\" >/dev/null\n")
WORK3 = ("#!/bin/sh\n# 보고서 작업자: 고객사별 큐에서 작업을 꺼내 처리한다(처리 기록은 done.log). 사용: worker.sh\n"
         "D=/srv/lab/m3\n"
         f"R=\"{RC}\"\n"
         "for t in $($R smembers tenants | sort); do\n"
         "  while j=$($R lpop \"q:$t\"); [ -n \"$j\" ]; do\n"
         "    echo \"$t $j\" >> $D/done.log\n"
         "  done\n"
         "done\n")
S3 = up('m3', [('enqueue.sh', ENQ3), ('worker.sh', WORK3)], '; touch /srv/lab/m3/done.log')
RESET3 = put('/srv/lab/m3/enqueue.sh', ENQ3) + '; chmod +x /srv/lab/m3/enqueue.sh; '
# 큰 고객사와 작은 고객사의 이름 순서를 두 번 바꿔 본다(정렬 방향으로 통과하지 못하게)
FAIR = (RESET3 + 'ok=1; all=1; for big in a b; do t=$(date +%N); if [ $big = a ]; then B=a$t; S=b$t; else B=b$t; S=a$t; fi; '
        'for i in 1 2 3 4 5 6; do /srv/lab/m3/enqueue.sh $B j$i; done; /srv/lab/m3/enqueue.sh $S s1; /srv/lab/m3/enqueue.sh $S s2; /srv/lab/m3/worker.sh; '
        'grep -E "^($B|$S) " /srv/lab/m3/done.log > /tmp/.m3_$$; '
        'head -n 4 /tmp/.m3_$$ | grep -c "^$S " | grep -qx 2 || ok=0; [ $(wc -l < /tmp/.m3_$$) -eq 8 ] || all=0; rm -f /tmp/.m3_$$; done; ')
b.nt('큰 고객사의 보고서 600개 뒤에 작은 고객사의 보고서 2개가 기다린다',
     '`/srv/lab/m3/worker.sh` 를 고쳐서 **고객사들을 돌아가며 한 번에 하나씩** 꺼내 처리하게 하세요. 지금은 한 고객사의 큐를 다 비운 뒤에야 다음 고객사로 넘어갑니다. 모든 작업은 빠짐없이 처리돼야 합니다.\n\n'
     f'- 작업은 고객사별 큐 `q:고객사` 에 있고, 고객사 목록은 집합 `tenants` 입니다. Redis 는 `{RC}` 로 씁니다.\n'
     '- 지금 상태 확인: `for i in 1 2 3 4 5 6; do /srv/lab/m3/enqueue.sh big j$i; done; /srv/lab/m3/enqueue.sh small s1; /srv/lab/m3/worker.sh; cat /srv/lab/m3/done.log`\n'
     '- 채점은 큰 고객사 작업 6개와 작은 고객사 작업 2개를 넣고, 작은 고객사 작업이 처리 순서 앞쪽 4개 안에 드는지 봅니다. `enqueue.sh` 는 고칠 필요가 없습니다.',
     '안쪽 `while` 이 한 고객사를 끝까지 비웁니다. 한 바퀴에 고객사마다 하나씩만 꺼내고, 아무 고객사에서도 꺼내지 못한 바퀴에서 멈추면 됩니다. '
     '`for` 부터 끝까지를 `while :; do n=0; for t in $($R smembers tenants | sort); do j=$($R lpop "q:$t"); [ -n "$j" ] && { echo "$t $j" >> $D/done.log; n=1; }; done; [ $n = 0 ] && break; done` 로 바꿔 보세요.',
     "sed -i '/^for t in/,$d' /srv/lab/m3/worker.sh\n"
     "echo 'while :; do n=0; for t in $($R smembers tenants | sort); do j=$($R lpop \"q:$t\"); [ -n \"$j\" ] && { echo \"$t $j\" >> $D/done.log; n=1; }; done; [ $n = 0 ] && break; done' >> /srv/lab/m3/worker.sh\n"
     "for i in 1 2 3 4 5 6; do /srv/lab/m3/enqueue.sh big j$i; done; /srv/lab/m3/enqueue.sh small s1; /srv/lab/m3/worker.sh; cat /srv/lab/m3/done.log\n\n"
     "# 고객사별 큐를 돌아가며 꺼내면 큰 고객사가 작업을 아무리 많이 넣어도 작은 고객사는 한 바퀴만 기다린다. 실제로는 요금제에 따라 한 바퀴에 꺼내는 수(가중치)를 다르게 주기도 한다",
     S3, [chk('작은 고객사 작업이 큰 고객사 작업 뒤에 줄줄이 밀리지 않는다', FAIR + '[ $ok = 1 ]'),
          chk('모든 작업이 빠짐없이 처리된다', FAIR + '[ $all = 1 ]')])

# 4
b.choice('고객사가 1만 곳이 되자 작업자가 빈 큐만 돈다', '3번 실습처럼 고객사별 큐를 돌아가며 꺼냅니다. 고객사가 1만 곳으로 늘었는데, 작업이 있는 고객사는 보통 열 곳 남짓입니다. 작업자는 한 바퀴마다 빈 큐 1만 개에 `LPOP` 을 보내느라 대부분의 시간을 씁니다. 어떻게 할까요?', '작업자가 시간을 어디에 쓰고 있는지 보세요.',
         ['작업이 오면 "일 있는 고객사" 집합에 넣고, 비면 빼며 그 집합만 돈다',
          '고객사별 큐를 없애고 큐 하나로 되돌려서, 빈 큐를 돌 일이 아예 없게 한다',
          '작업자를 1만 개 띄워 고객사마다 작업자 하나씩 맡게 한다',
          '바퀴 사이에 1초씩 쉬어 Redis 에 보내는 요청 수를 줄인다'], 0,
         '작업이 들어올 때 고객사를 "일 있는 목록" 에 넣고 큐가 비면 빼면, 작업자는 일이 있는 열 곳 남짓만 돌아 공정함은 그대로이고 낭비가 사라집니다. '
         '큐 하나로 되돌리면 큰 고객사에 밀리는 문제가 돌아옵니다. 작업자 1만 개는 거의 모두 놀며 자원을 씁니다. 1초씩 쉬면 낭비는 줄어도 모든 작업이 늦어집니다.')
# 5
b.fill('첫 칸이 고객사와 같은 줄만 고르기', '1번 실습처럼 `orders.csv` 에서 고객사 `$1` 의 줄만 고릅니다. 빈칸을 채우세요.', 'awk 에서 `$1` 은 첫 칸입니다(셸의 `$1` 은 `-v t=` 로 넘겼습니다).',
       "awk -F, -v t=\"$1\" 'NR > 1 && {0}' /srv/lab/m1/orders.csv", ['$1 == t', '$1 != t', '$2 == t', '/t/'], [0],
       '`$1 == t` 는 쉼표로 나눈 첫 칸(고객사)이 넘겨받은 값과 똑같은 줄입니다. `$1 != t` 는 다른 고객사의 줄, `$2 == t` 는 주문번호 칸을 보고, `/t/` 는 줄 어디에든 글자 t 가 든 줄이라 고객사와 상관이 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 고객사 이름이 첫 칸과 같은 줄만 내보낸다
```edit /srv/lab/m1/rows.sh
 D=/srv/lab/m1
-tail -n +2 $D/orders.csv
+awk -F, -v t="$1" 'NR > 1 && $1 == t' $D/orders.csv
```

/srv/lab/m1/list.sh acme; /srv/lab/m1/total.sh acme; /srv/lab/m1/total.sh beta

# 고객사 조건을 화면마다 넣으면 언젠가 하나가 빠진다. 모든 조회가 지나는 한 곳(공통 층, DB 의 행 수준 보안)에서 거르면 새 화면도 자동으로 걸러진다''',
    2: '''# 토큰이 어느 고객사 것인지(own) 찾아, 요청한 고객사와 다르면 403 으로 거절한다
```edit /srv/lab/m2/api.sh
 grep -q "^$1 " $D/tokens.txt || { echo "401 로그인이 필요합니다"; exit 1; }   # 토큰 확인(로그인)
+own=$(awk -v k="$1" '$1 == k {print $2}' $D/tokens.txt); [ "$own" = "$2" ] || { echo "403 다른 고객사입니다"; exit 1; }
 awk -F, -v t="$2" '$1 == t' $D/invoices.csv
```

/srv/lab/m2/api.sh tok-acme acme; /srv/lab/m2/api.sh tok-acme beta

# 사용자가 바꿀 수 있는 값(주소, 쿼리, 본문)으로 고객사를 정하지 않는다. 서버가 확인한 토큰의 소속과 맞는지 보고, 아니면 거절한다''',
    3: '''# 한 고객사의 큐를 끝까지 비우지 말고, 고객사마다 하나씩 꺼내며 돈다. 한 바퀴 동안 하나도 못 꺼냈으면 끝낸다
```edit /srv/lab/m3/worker.sh
 R="redis-cli -p 6386"
-for t in $($R smembers tenants | sort); do
-  while j=$($R lpop "q:$t"); [ -n "$j" ]; do
-    echo "$t $j" >> $D/done.log
-  done
-done
+while :; do n=0; for t in $($R smembers tenants | sort); do j=$($R lpop "q:$t"); [ -n "$j" ] && { echo "$t $j" >> $D/done.log; n=1; }; done; [ $n = 0 ] && break; done
```

for i in 1 2 3 4 5 6; do /srv/lab/m3/enqueue.sh big j$i; done; /srv/lab/m3/enqueue.sh small s1; /srv/lab/m3/worker.sh; cat /srv/lab/m3/done.log

# 고객사별 큐를 돌아가며 꺼내면 큰 고객사가 작업을 아무리 많이 넣어도 작은 고객사는 한 바퀴만 기다린다. 실제로는 요금제에 따라 한 바퀴에 꺼내는 수(가중치)를 다르게 주기도 한다'''
})

if __name__ == '__main__':
    preview(b)
