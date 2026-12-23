import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 906: 형식 바꾸기와 호환 첫 실습 (시스템 설계 단원 93, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 2번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 메시지 형식: 샌드박스(etude-linux)에 jq 가 없어 "이름=값 이름=값" 한 줄을 Redis 목록에 넣는다. 작업자는 셸 case 로 읽는다.
# 비교한 세트:
#  - 904(형식 공존 판단 퀴즈): 1 모르는 필드 무시(904:1), 2 두 이름 함께 읽기(904:7·8), 3 캐시 키에 형식 버전(904:3)을 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 828(큐 첫 실습)·781(결제 큐 실습): 큐 도입·재시도·중복은 묻지 않는다.
#  - 827(캐시 첫 실습: 만료, 바뀌면 지우기, 사람마다 다른 키): 3번은 형식이 다른 두 버전이 같은 키를 덮어쓰는 문제라 다르다.
# 새 각도: 1 모르는 필드에 멈추지 않기 2 옛 이름과 새 이름 함께 읽기 3 형식이 다른 캐시를 다른 키로
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 메시지·주문 번호를 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6382
RC = f'redis-cli -p {PORT}'

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(906, '형식 바꾸기 첫 실습: 새 필드에 멈춘 작업자, 이름이 바뀐 필드, 형식이 다른 캐시',
               '주문 메시지에 새 필드가 생기자 옛 작업자가 멈추고, 필드 이름이 바뀌자 큐에 남은 옛 메시지를 새 작업자가 못 읽고, 두 버전이 같은 캐시 키에 서로 다른 형식을 덮어쓰는 문제를 직접 겪습니다. '
               '작업자가 모르는 필드를 건너뛰게 하고, 옛 이름과 새 이름을 함께 읽게 하고, 새 형식을 버전이 붙은 다른 키에 두게 고칩니다.',
               'linux', '시스템 설계', 93, 848, '🔀',
               [{"title": "Designing Data-Intensive Applications 4장: 인코딩과 진화 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Bash 매뉴얼: 매개변수 확장 (${parameter:-word})", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html"},
                {"title": "Redis 키 이름 짓기", "url": "https://redis.io/docs/latest/develop/use/keyspace/"}], 906)
b.use_case = '배포 중에 메시지 필드가 늘거나 이름이 바뀌어 작업자가 멈출 때, 읽는 쪽을 고쳐 옛 형식과 새 형식을 함께 처리할 수 있어요.'

# ---------------------------------------------------------------- 1 모르는 필드 무시
WORK1 = ("#!/bin/sh\n# 주문 작업자: orders 목록의 메시지를 앞에서부터 처리해 ledger.txt 에 \"주문번호 금액\" 을 적는다. 사용: worker.sh\n"
         "# 메시지 한 줄은 \"id=7 amount=12000\" 처럼 이름=값 을 공백으로 이은 것\n"
         "D=/srv/lab/f1\n"
         f"R=\"{RC}\"\n"
         "while m=$($R lindex orders 0); [ -n \"$m\" ]; do\n"
         "  id=; amount=\n"
         "  for kv in $m; do\n"
         "    case ${kv%%=*} in\n"
         "      id) id=${kv#*=} ;;\n"
         "      amount) amount=${kv#*=} ;;\n"
         "      *) echo \"알 수 없는 필드: $kv\" >&2; exit 1 ;;\n"
         "    esac\n"
         "  done\n"
         "  echo \"$id $amount\" >> $D/ledger.txt\n"
         "  $R lpop orders >/dev/null\n"
         "done\n")
S1 = up('f1', [('worker.sh', WORK1)], ': > /srv/lab/f1/ledger.txt')
W1 = '/srv/lab/f1/worker.sh'
L1 = '/srv/lab/f1/ledger.txt'
b.nt('새 필드 currency 가 든 메시지에서 작업자가 멈췄다',
     f'`{W1}` 를 고쳐서 **모르는 필드는 건너뛰고 나머지를 처리하게** 하세요. `id`·`amount` 는 지금처럼 읽어 `{L1}` 에 적어야 합니다.\n\n'
     '- 메시지 한 줄은 `id=7 amount=12000` 처럼 `이름=값` 을 공백으로 이은 것이고, `orders` 목록에 들어 있습니다.\n'
     f'- 지금 상태 확인: `{RC} rpush orders "id=1 amount=500 currency=KRW" "id=2 amount=700"; {W1}; cat {L1}` (첫 메시지에서 멈춰 아무것도 적히지 않습니다)\n'
     '- 채점은 처음 보는 이름의 필드도 넣어 봅니다.',
     '`case` 의 마지막 `*)` 줄이 모르는 필드를 만나면 `exit 1` 로 작업자를 끝냅니다. 그 줄이 아무것도 하지 않게 `*) ;;` 로 바꾸면 됩니다.',
     f"sed -i 's/^      \\*) .*/      *) ;;/' {W1}\n"
     f"{RC} rpush orders \"id=1 amount=500 currency=KRW\" \"id=2 amount=700\"; {W1}; cat {L1}\n\n"
     "# 읽는 쪽이 모르는 필드를 무시하면, 쓰는 쪽이 필드를 더해도 배포 중인 옛 작업자가 멈추지 않는다. 그래서 필드를 더할 때는 이런 읽는 쪽을 먼저 배포한다",
     S1, [chk('모르는 필드가 든 메시지도 금액이 적힌다',
              f'a=k$(date +%N); b=k$(date +%N)x; t=z$(date +%N | cut -c1-4); {RC} del orders >/dev/null; {RC} rpush orders "id=$a amount=500 currency=KRW" "$t=1 id=$b amount=700" >/dev/null; {W1} >/dev/null 2>&1; '
              f'grep -qx "$a 500" {L1} && grep -qx "$b 700" {L1} && [ "$({RC} llen orders)" = 0 ]'),
          chk('모르는 필드가 없는 메시지도 그대로 처리한다',
              f'a=k$(date +%N); {RC} del orders >/dev/null; {RC} rpush orders "id=$a amount=900" >/dev/null; {W1} >/dev/null 2>&1; grep -qx "$a 900" {L1}')])

# ---------------------------------------------------------------- 2 옛 이름과 새 이름 함께 읽기
WORK2 = ("#!/bin/sh\n# 주문 작업자(새 버전): 금액 필드 이름이 price 에서 amount 로 바뀌었다. 사용: worker.sh\n"
         "D=/srv/lab/f2\n"
         f"R=\"{RC}\"\n"
         "while m=$($R lindex orders 0); [ -n \"$m\" ]; do\n"
         "  id=; amount=\n"
         "  for kv in $m; do\n"
         "    case ${kv%%=*} in\n"
         "      id) id=${kv#*=} ;;\n"
         "      amount) amount=${kv#*=} ;;\n"
         "    esac\n"
         "  done\n"
         "  [ -n \"$amount\" ] || { echo \"금액 없음: $m\" >&2; exit 1; }\n"
         "  echo \"$id $amount\" >> $D/ledger.txt\n"
         "  $R lpop orders >/dev/null\n"
         "done\n")
S2 = up('f2', [('worker.sh', WORK2)], ': > /srv/lab/f2/ledger.txt')
W2 = '/srv/lab/f2/worker.sh'
L2 = '/srv/lab/f2/ledger.txt'
b.nt('필드 이름이 바뀌자 큐에 남은 옛 메시지를 못 읽는다',
     f'`{W2}` 를 고쳐서 **금액을 새 이름 `amount` 로 읽고, 없으면 옛 이름 `price` 로 읽게** 하세요. 두 이름이 다 있으면 `amount` 를 씁니다.\n\n'
     '- 주문 서비스는 `price` 를 `amount` 로 바꾸는 중이라, 큐에는 옛 메시지(`id=1 price=500`)와 새 메시지(`id=2 amount=700`), 둘 다 쓴 메시지가 섞여 있습니다.\n'
     f'- 지금 상태 확인: `{RC} rpush orders "id=1 price=500" "id=2 amount=700"; {W2}; cat {L2}` (첫 메시지에서 "금액 없음" 으로 멈춥니다)',
     '`case` 에 `price) price=${kv#*=} ;;` 줄을 더해 옛 이름도 받아 두고, 반복문이 끝난 뒤 `amount=${amount:-$price}` 로 비었을 때만 옛 값을 쓰면 됩니다. 메시지마다 `price=` 도 비워 두세요.',
     f"sed -i 's/^  id=; amount=$/  id=; amount=; price=/; /^      amount)/a \\      price) price=${{kv#*=}} ;;' {W2}\n"
     f"sed -i '/^  done$/a \\  amount=${{amount:-$price}}' {W2}\n"
     f"{RC} rpush orders \"id=1 price=500\" \"id=2 amount=700\"; {W2}; cat {L2}\n\n"
     "# 이름을 바꾸는 동안에는 읽는 쪽이 두 이름을 모두 읽어야 큐에 남은 옛 메시지와 배포 중인 옛 생산자의 메시지를 처리한다. 옛 이름 읽기는 옛 메시지가 더 나오지 않고 큐에서 사라진 뒤에 지운다",
     S2, [chk('옛 이름만 든 메시지의 금액이 적힌다',
              f'a=k$(date +%N); {RC} del orders >/dev/null; {RC} rpush orders "id=$a price=510" >/dev/null; {W2} >/dev/null 2>&1; grep -qx "$a 510" {L2}'),
          chk('새 이름만 든 메시지의 금액이 적힌다',
              f'a=k$(date +%N); {RC} del orders >/dev/null; {RC} rpush orders "id=$a amount=720" >/dev/null; {W2} >/dev/null 2>&1; grep -qx "$a 720" {L2}'),
          chk('두 이름이 다 있으면 새 이름의 값을 쓴다',
              f'a=k$(date +%N); b=k$(date +%N)x; {RC} del orders >/dev/null; {RC} rpush orders "id=$a price=300 amount=330" "id=$b amount=440" >/dev/null; {W2} >/dev/null 2>&1; '
              f'grep -qx "$a 330" {L2} && grep -qx "$b 440" {L2} && [ "$({RC} llen orders)" = 0 ]'),
          chk('앞 메시지의 옛 금액이 다음 메시지로 넘어가지 않는다',
              f'a=k$(date +%N); c=k$(date +%N)y; {RC} del orders >/dev/null; {RC} rpush orders "id=$a price=610" "id=$c" >/dev/null; {W2} >/dev/null 2>&1; '
              f'grep -qx "$a 610" {L2} && ! grep -q "^$c " {L2}')])

# ---------------------------------------------------------------- 3 형식이 다른 캐시는 다른 키로
OLD3 = ("#!/bin/sh\n# 회원 화면(옛 버전). 캐시 값 형식: 이름. 사용: old.sh 회원번호\n"
        f"R=\"{RC}\"\n"
        "v=$($R get member:$1)\n"
        "if [ -z \"$v\" ]; then v=$(cut -d, -f2 /srv/lab/f3/db/$1); $R set member:$1 \"$v\" ex 600 >/dev/null; fi\n"
        "case $v in *\\|*) echo \"500 형식 오류: $v\"; exit 1 ;; esac\n"
        "echo \"이름: $v\"\n")
NEW3 = ("#!/bin/sh\n# 회원 화면(새 버전). 캐시 값 형식: 이름|등급. 사용: new.sh 회원번호\n"
        f"R=\"{RC}\"\n"
        "v=$($R get member:$1)\n"
        "if [ -z \"$v\" ]; then v=$(cut -d, -f2,3 --output-delimiter='|' /srv/lab/f3/db/$1); $R set member:$1 \"$v\" ex 600 >/dev/null; fi\n"
        "echo \"이름: ${v%%|*}, 등급: ${v#*|}\"\n")
S3 = up('f3', [('old.sh', OLD3), ('new.sh', NEW3)], 'mkdir -p /srv/lab/f3/db; echo 42,mina,gold > /srv/lab/f3/db/42')
RESET3 = put('/srv/lab/f3/old.sh', OLD3) + '; chmod +x /srv/lab/f3/old.sh; '
def mem(n):  # 채점용 회원 파일
    return f'n=$(date +%N); echo $n,u$n,silver > /srv/lab/f3/db/$n; '
b.nt('새 서버가 채운 캐시를 옛 서버가 읽고 "형식 오류" 를 낸다',
     '`/srv/lab/f3/new.sh` 를 고쳐서 **새 형식(`이름|등급`)의 캐시를 `member:v2:회원번호` 키에 두게** 하세요. 옛 버전 `old.sh` 는 지금처럼 `member:회원번호` 를 씁니다(고치지 않습니다).\n\n'
     '- 배포 중에는 옛 서버와 새 서버가 같은 Redis 를 씁니다. 회원 원본은 `/srv/lab/f3/db/회원번호` 파일(`번호,이름,등급`)입니다.\n'
     f'- 지금 상태 확인: `{RC} del member:42; /srv/lab/f3/new.sh 42; /srv/lab/f3/old.sh 42` (옛 서버가 `500 형식 오류` 를 냅니다)\n'
     '- 채점은 새 서버와 옛 서버를 번갈아 먼저 부릅니다. `old.sh` 는 채점이 다시 놓습니다.',
     '`new.sh` 안의 `member:$1` 두 곳(읽는 줄과 채우는 줄)을 `member:v2:$1` 로 바꾸면 됩니다. `sed -i \'s/찾을것/바꿀것/\' 파일` 은 모든 줄에서 바꿉니다.',
     "sed -i 's/member:\\$1/member:v2:$1/g' /srv/lab/f3/new.sh\n"
     f"{RC} del member:42 member:v2:42; /srv/lab/f3/new.sh 42; /srv/lab/f3/old.sh 42\n\n"
     "# 형식이 다른 값을 같은 키에 두면 두 버전이 서로의 값을 읽다 깨진다. 키에 형식 버전을 넣으면 각자 자기 키만 읽고, 옛 키는 옛 서버가 사라진 뒤 만료로 없어진다",
     S3, [chk('새 서버가 먼저 채워도 옛 서버가 이름을 바르게 보여 준다',
              RESET3 + mem(1) + f'/srv/lab/f3/new.sh $n >/dev/null 2>&1; [ "$(/srv/lab/f3/old.sh $n)" = "이름: u$n" ]'),
          chk('옛 서버가 먼저 채워도 새 서버가 등급까지 보여 준다',
              RESET3 + mem(2) + f'/srv/lab/f3/old.sh $n >/dev/null 2>&1; [ "$(/srv/lab/f3/new.sh $n)" = "이름: u$n, 등급: silver" ]'),
          chk('새 서버는 버전이 붙은 키에 캐시한다',
              RESET3 + mem(3) + f'/srv/lab/f3/new.sh $n >/dev/null 2>&1; [ "$({RC} get member:v2:$n)" = "u$n|silver" ] && [ "$({RC} exists member:$n)" = 0 ]')])

# 4
b.choice('형식이 다른 캐시를 다른 키로 나눈 뒤 DB 읽기가 늘었다',
         '3번 실습처럼 새 버전이 `member:v2:` 키를 쓰게 배포하자, 배포 직후 한 시간 동안 회원 DB 읽기가 평소의 세 배가 됐습니다. 어떻게 판단할까요?',
         '새 키는 처음에 비어 있습니다.',
         ['새 키를 처음 채우는 동안의 일이니, DB 가 버티는지 보며 배포를 천천히 한다',
          '형식 버전을 키에 넣은 것이 잘못이었으니, 두 버전이 다시 같은 키를 쓰도록 되돌린다',
          '옛 키의 값을 새 키로 그대로 복사해 두면 형식이 달라도 새 서버가 읽을 수 있다',
          'DB 읽기가 늘었으니 캐시 만료 시간을 1분으로 줄여 캐시를 더 자주 채운다'], 0,
         '새 키는 비어 있어 처음 읽을 때마다 DB 를 부르니, 새 서버가 늘어나는 만큼 잠시 DB 읽기가 늡니다. 배포를 나눠 천천히 진행하거나 사람이 몰리지 않는 때에 하면 DB 가 버팁니다. '
         '같은 키로 되돌리면 형식 오류가 다시 납니다. 옛 형식 값을 새 키에 복사하면 새 서버가 등급 없는 값을 읽고, 만료를 줄이면 DB 읽기가 오히려 늘어납니다.')
# 5
b.fill('모르는 필드를 건너뛰는 case 줄', '1번 실습처럼 `case` 에서 모르는 필드를 만나도 아무것도 하지 않고 넘어가게 하려 합니다. 빈칸에 들어갈 패턴을 고르세요.', '앞의 어떤 패턴에도 맞지 않는 나머지 모두에 맞는 패턴입니다.',
       '    {0}) ;;', ['*', '?', 'else', 'default'], [0],
       '`case` 에서 `*` 는 무엇에나 맞으므로 마지막에 두면 앞에서 걸리지 않은 나머지를 받습니다. `)` 뒤를 비우고 `;;` 로 끝내면 아무것도 하지 않습니다. '
       '`?` 는 한 글자짜리 값에만 맞고, `else`·`default` 는 셸의 `case` 문법이 아니라 그 글자 그대로의 값에만 맞습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 모르는 필드는 멈추지 말고 지나친다
```edit /srv/lab/f1/worker.sh
       amount) amount=${kv#*=} ;;
-      *) echo "알 수 없는 필드: $kv" >&2; exit 1 ;;
+      *) ;;
     esac
```

redis-cli -p 6382 rpush orders "id=1 amount=500 currency=KRW" "id=2 amount=700"; /srv/lab/f1/worker.sh; cat /srv/lab/f1/ledger.txt

# 읽는 쪽이 모르는 필드를 무시하면, 쓰는 쪽이 필드를 더해도 배포 중인 옛 작업자가 멈추지 않는다. 그래서 필드를 더할 때는 이런 읽는 쪽을 먼저 배포한다''',
    2: '''# 옛 이름(price)도 읽어 두고, 새 이름(amount)이 비었으면 옛 값을 쓴다
```edit /srv/lab/f2/worker.sh
 while m=$($R lindex orders 0); [ -n "$m" ]; do
-  id=; amount=
+  id=; amount=; price=
   for kv in $m; do
```

```edit /srv/lab/f2/worker.sh
       amount) amount=${kv#*=} ;;
+      price) price=${kv#*=} ;;
     esac
   done
+  amount=${amount:-$price}
   [ -n "$amount" ] || { echo "금액 없음: $m" >&2; exit 1; }
```

redis-cli -p 6382 rpush orders "id=1 price=500" "id=2 amount=700"; /srv/lab/f2/worker.sh; cat /srv/lab/f2/ledger.txt

# 이름을 바꾸는 동안에는 읽는 쪽이 두 이름을 모두 읽어야 큐에 남은 옛 메시지와 배포 중인 옛 생산자의 메시지를 처리한다. 옛 이름 읽기는 옛 메시지가 더 나오지 않고 큐에서 사라진 뒤에 지운다''',
    3: '''# 새 형식은 캐시 키 이름에 v2 를 넣어 옛 서버가 읽는 키와 나눈다
```edit /srv/lab/f3/new.sh
 R="redis-cli -p 6382"
-v=$($R get member:$1)
-if [ -z "$v" ]; then v=$(cut -d, -f2,3 --output-delimiter='|' /srv/lab/f3/db/$1); $R set member:$1 "$v" ex 600 >/dev/null; fi
+v=$($R get member:v2:$1)
+if [ -z "$v" ]; then v=$(cut -d, -f2,3 --output-delimiter='|' /srv/lab/f3/db/$1); $R set member:v2:$1 "$v" ex 600 >/dev/null; fi
 echo "이름: ${v%%|*}, 등급: ${v#*|}"
```

redis-cli -p 6382 del member:42 member:v2:42; /srv/lab/f3/new.sh 42; /srv/lab/f3/old.sh 42

# 형식이 다른 값을 같은 키에 두면 두 버전이 서로의 값을 읽다 깨진다. 키에 형식 버전을 넣으면 각자 자기 키만 읽고, 옛 키는 옛 서버가 사라진 뒤 만료로 없어진다'''
})

if __name__ == '__main__':
    preview(b)
