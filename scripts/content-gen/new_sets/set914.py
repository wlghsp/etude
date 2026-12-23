import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 914: 파생 데이터 첫 실습 (시스템 설계 단원 95, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 4번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 원본 DB 대신 파일(db/상품번호 에 가격)과 변경 기록 파일(changes.log: "번호 종류 상품 값")을 두고, 파생 저장소는 Redis 해시다. 샌드박스 etude-linux: sh=dash, redis-server 있음, python3·jq 없음.
# 비교한 세트:
#  - 912·913(파생 데이터 판단 퀴즈): 1 삭제도 따라가기(913:1), 2 다시 반영해도 같은 값(913:3·7), 3 새 키에 다시 만들어 바꿔 달기를 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 827(캐시 첫 실습: 만료·바뀌면 지우기·사람마다 다른 키): 앱이 캐시를 다루는 법이다. 여기서는 변경 기록을 따라가는 작업자와 다시 만들기를 다룬다.
#  - 910:1(임시 파일에 쓰고 mv): 3번은 Redis 키를 RENAME 으로 바꿔 다는 것이고, 원본에서 사라진 상품이 남는 문제(파생 데이터의 삭제)가 중심이다.
#  - 781(결제 큐 실습)·828: 큐의 중복·재시도는 묻지 않는다.
# 새 각도: 1 삭제 변경을 반영 2 더하기 대신 실려 온 값을 쓰기 3 원본으로 새 키에 다시 만들어 바꿔 달기
# 학습자는 root. 경로는 모두 절대 경로. 채점은 상품 번호·값을 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6385
RC = f'redis-cli -p {PORT}'

def up(t, files, dirs=(), extra=''):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D} " + ' '.join(f'{D}/{x}' for x in dirs) + '; '
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(914, '파생 데이터 첫 실습: 지운 상품이 남는 캐시, 다시 반영하면 커지는 좋아요, 다시 만들어도 남는 옛 상품',
               '변경 기록을 따라 Redis 를 고치는 작업자가 삭제를 무시해 지운 상품이 남고, 작업자를 다시 돌리면 좋아요 수가 커지고, 원본으로 다시 만들어도 원본에서 사라진 상품이 남는 문제를 직접 겪습니다. '
               '삭제를 반영하게 하고, 더하기 대신 이벤트에 실린 값을 쓰게 하고, 새 키에 다시 만들어 한 번에 바꿔 달게 고칩니다.',
               'linux', '시스템 설계', 95, 856, '🔁',
               [{"title": "Designing Data-Intensive Applications 11장: 스트림 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Redis 명령: HDEL", "url": "https://redis.io/docs/latest/commands/hdel/"},
                {"title": "Redis 명령: RENAME", "url": "https://redis.io/docs/latest/commands/rename/"}], 914)
b.use_case = '캐시나 검색 같은 파생 데이터가 원본과 어긋날 때, 따라가는 작업자와 다시 만들기 스크립트를 고쳐 원본에 맞출 수 있어요.'

# ---------------------------------------------------------------- 1 삭제도 따라가기
FOLLOW1 = ("#!/bin/sh\n# 가격 캐시 따라가기. changes.log 에서 pos 다음 줄부터 읽어 Redis 해시 price 에 반영하고, 반영한 번호를 pos 에 남긴다. 사용: follow.sh\n"
           "# changes.log 한 줄: \"번호 종류 상품 값\"  종류: i(추가) u(수정) d(삭제, 값은 -)\n"
           "D=/srv/lab/e1\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
           "while read seq op id val; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  case $op in\n"
           "    i|u) $R hset price $id $val >/dev/null ;;\n"
           "  esac\n"
           "  echo $seq > $D/pos\n"
           "done < $D/changes.log\n")
S1 = up('e1', [('follow.sh', FOLLOW1)], [],
        "printf '1 i p1 500\\n2 i p2 700\\n3 u p1 550\\n4 d p2 -\\n' > /srv/lab/e1/changes.log; echo 0 > /srv/lab/e1/pos")
W1 = '/srv/lab/e1/follow.sh'
C1 = '/srv/lab/e1/changes.log'
# 채점: 마지막 번호 다음부터 새 상품의 변경을 붙인다
NEXT1 = f'n=$(tail -1 {C1} | cut -d" " -f1); a=q$(date +%N); b=r$(date +%N); '
b.nt('원본에서 지운 상품이 가격 캐시에 그대로 남는다',
     f'`{W1}` 를 고쳐서 **삭제 변경(`d`)을 만나면 `price` 해시에서 그 상품을 지우게** 하세요. 추가·수정은 지금처럼 반영합니다.\n\n'
     f'- 지금 상태 확인: `cat {C1}; {W1}; {RC} hgetall price` (4번 줄에서 지운 `p2` 가 남아 있습니다)\n'
     '- 작업자는 `pos` 파일에 적힌 번호 다음 줄부터 읽습니다. 채점은 변경 기록 끝에 새 줄을 붙이고 작업자를 다시 돌려 봅니다.',
     '`case` 에 `d)` 줄을 더하면 됩니다. Redis 해시에서 필드 하나를 지우는 명령은 `HDEL 키 필드` 입니다.',
     f"sed -i '/^    i|u)/a \\    d) $R hdel price $id >/dev/null ;;' {W1}\n"
     f"echo 0 > /srv/lab/e1/pos; {W1}; {RC} hgetall price\n\n"
     "# 파생 저장소는 원본의 추가·수정만이 아니라 삭제도 따라가야 한다. 삭제를 놓치면 원본에 없는 것이 계속 보인다",
     S1, [chk('삭제 변경을 받으면 그 상품이 price 에서 사라진다',
              NEXT1 + f'printf "$((n+1)) i $a 100\\n$((n+2)) i $b 200\\n$((n+3)) d $a -\\n" >> {C1}; {W1} >/dev/null 2>&1; '
              f'[ "$({RC} hexists price $a)" = 0 ] && [ "$({RC} hget price $b)" = 200 ]'),
          chk('추가와 수정은 지금처럼 반영하고 번호를 남긴다',
              NEXT1 + f'printf "$((n+1)) i $a 10\\n$((n+2)) u $a 30\\n" >> {C1}; {W1} >/dev/null 2>&1; '
              f'[ "$({RC} hget price $a)" = 30 ] && [ "$(cat /srv/lab/e1/pos)" = "$((n+2))" ]')])

# ---------------------------------------------------------------- 2 더하기 대신 실린 값 쓰기
FOLLOW2 = ("#!/bin/sh\n# 좋아요 수 따라가기. events.log 에서 pos 다음 줄부터 읽어 Redis 해시 likes 에 반영한다. 사용: follow.sh\n"
           "# events.log 한 줄: \"번호 글 좋아요후수\"  (좋아요가 눌린 뒤 그 글의 좋아요 수가 실려 온다)\n"
           "# 반영한 번호는 다 읽은 뒤 pos 에 남긴다. 도중에 죽으면 다음 실행이 같은 줄을 다시 받는다.\n"
           "D=/srv/lab/e2\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0); last=$pos\n"
           "while read seq post count; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  $R hincrby likes $post 1 >/dev/null\n"
           "  last=$seq\n"
           "done < $D/events.log\n"
           "echo $last > $D/pos\n")
S2 = up('e2', [('follow.sh', FOLLOW2)], [],
        "printf '1 g1 1\\n2 g1 2\\n3 g2 1\\n' > /srv/lab/e2/events.log; echo 0 > /srv/lab/e2/pos")
W2 = '/srv/lab/e2/follow.sh'
E2 = '/srv/lab/e2/events.log'
b.nt('작업자가 같은 이벤트를 다시 받자 좋아요 수가 커졌다',
     f'`{W2}` 를 고쳐서 **같은 이벤트를 다시 받아도 좋아요 수가 같게** 하세요. 각 이벤트에는 그 글의 "좋아요 후 수" 가 실려 옵니다.\n\n'
     f'- 지금 상태 확인: `{W2}; echo 0 > /srv/lab/e2/pos; {W2}; {RC} hgetall likes` (도중에 죽어 처음부터 다시 받은 것처럼 해 보면 `g1` 이 4 가 됩니다)\n'
     '- 채점은 `pos` 를 앞으로 되돌려 같은 이벤트를 다시 받게 해 봅니다.',
     '지금은 이벤트마다 `HINCRBY` 로 1 을 더합니다. 이벤트에 실린 `$count` 를 `HSET 키 필드 값` 으로 그대로 쓰면 몇 번 받아도 같은 값이 됩니다.',
     f"sed -i 's/hincrby likes $post 1/hset likes $post $count/' {W2}\n"
     f"{RC} del likes; echo 0 > /srv/lab/e2/pos; {W2}; echo 0 > /srv/lab/e2/pos; {W2}; {RC} hgetall likes\n\n"
     "# 받은 것을 다시 받는 일은 막을 수 없으니, 다시 반영해도 결과가 같게 만든다. 더하기는 받은 횟수만큼 커지고, 실려 온 값을 그대로 쓰면 몇 번 받아도 같다",
     S2, [chk('같은 이벤트를 다시 받아도 좋아요 수가 이벤트의 값과 같다',
              f'a=g$(date +%N); b=h$(date +%N); n=$(tail -1 {E2} | cut -d" " -f1); p=$n; '
              f'printf "$((n+1)) $a 1\\n$((n+2)) $b 1\\n$((n+3)) $a 2\\n$((n+4)) $a 3\\n" >> {E2}; echo $p > /srv/lab/e2/pos; {W2} >/dev/null 2>&1; echo $p > /srv/lab/e2/pos; {W2} >/dev/null 2>&1; '
              f'[ "$({RC} hget likes $a)" = 3 ] && [ "$({RC} hget likes $b)" = 1 ]'),
          chk('새 이벤트는 그대로 따라간다',
              f'a=g$(date +%N); n=$(tail -1 {E2} | cut -d" " -f1); echo $n > /srv/lab/e2/pos; printf "$((n+1)) $a 7\\n" >> {E2}; {W2} >/dev/null 2>&1; '
              f'[ "$({RC} hget likes $a)" = 7 ] && [ "$(cat /srv/lab/e2/pos)" = "$((n+1))" ]')])

# ---------------------------------------------------------------- 3 새 키에 다시 만들어 바꿔 달기
REBUILD3 = ("#!/bin/sh\n# 가격 캐시를 원본으로 다시 만든다. 원본: db/상품번호 파일에 가격 한 줄. 결과: Redis 해시 price. 사용: rebuild.sh\n"
            "D=/srv/lab/e3\n"
            f"R=\"{RC}\"\n"
            "for f in $D/db/*; do\n"
            "  $R hset price ${f##*/} $(cat $f) >/dev/null\n"
            "done\n")
S3 = up('e3', [('rebuild.sh', REBUILD3)], ['db'],
        f"echo 500 > /srv/lab/e3/db/p1; echo 700 > /srv/lab/e3/db/p2; {RC} hset price p1 450 p2 700 p9 900 >/dev/null")
W3 = '/srv/lab/e3/rebuild.sh'
DB3 = '/srv/lab/e3/db'
# 채점: 원본을 새로 만들고, 원본에 없는 상품을 price 에 심고, monitor 로 price 를 직접 고치는 명령을 본다
SET3 = (f'rm -f {DB3}/*; k=$(date +%N); for i in 1 2 3 4 5; do echo $((i * 100 + 1$k % 7)) > {DB3}/s$i; done; '
        f'{RC} del price price:new >/dev/null; {RC} hset price s1 1 gone$k 5 >/dev/null; ')
SAME3 = f'[ "$({RC} hlen price)" = 5 ] && for f in {DB3}/*; do [ "$({RC} hget price ${{f##*/}})" = "$(cat $f)" ] || exit 1; done'
b.nt('원본으로 다시 만들었는데 원본에서 사라진 상품이 남는다',
     f'`{W3}` 를 고쳐서 **가격을 새 키 `price:new` 에 다 만든 뒤 `price` 와 한 번에 바꿔 달게** 하세요. 다 만든 `price` 에는 원본(`{DB3}/`)에 있는 상품만 있어야 합니다.\n\n'
     f'- 지금 상태 확인: `{W3}; {RC} hgetall price` (원본에 없는 `p9` 가 남습니다)\n'
     '- 화면은 다시 만드는 동안에도 `price` 를 읽습니다. 그래서 `price` 를 먼저 지우거나 다른 이름으로 옮기거나 `price` 에 바로 쓰면 안 됩니다. 채점은 그동안 `price` 에 가는 명령을 지켜봅니다.\n'
     '- 앞선 실행이 도중에 죽어 `price:new` 가 남아 있을 수도 있습니다.\n'
     '- 원본에는 상품이 늘 하나 이상 있습니다(원본이 빈 경우는 이 실습에서 다루지 않습니다).',
     '반복문 앞에서 `DEL price:new` 로 남은 것을 비우고, 반복문의 `hset price` 를 `hset price:new` 로 바꾸고, 끝에 `RENAME price:new price` 를 하면 됩니다. `RENAME` 은 기존 `price` 를 한 번에 새 것으로 바꿉니다.',
     f"sed -i 's/hset price /hset price:new /; s/^for f/$R del price:new >\\/dev\\/null\\nfor f/' {W3}\n"
     f"echo '$R rename price:new price >/dev/null' >> {W3}\n"
     f"{W3}; {RC} hgetall price\n\n"
     "# 다시 만들 때는 원본만으로 새 곳에 만들고 한 번에 바꿔 단다. 원본에서 사라진 것은 새 곳에 없으니 같이 사라지고, 화면은 다 만들어진 옛 값이나 새 값만 본다",
     S3, [chk('원본에 있는 상품만 원본 값으로 남는다',
              SET3 + f'{W3} >/dev/null 2>&1; {SAME3}'),
          chk('앞선 실행이 남긴 price:new 의 상품이 섞이지 않는다',
              SET3 + f'{RC} hset price:new left$k 3 >/dev/null; {W3} >/dev/null 2>&1; [ "$({RC} hexists price left$k)" = 0 ] && {SAME3}'),
          chk('다시 만드는 동안 price 를 지우거나 price 에 바로 쓰지 않는다',
              SET3 + f'{RC} monitor > /tmp/e3.mon & m=$!; i=0; until grep -q "^OK" /tmp/e3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; grep -q "^OK" /tmp/e3.mon || {{ kill $m; exit 1; }}; {RC} ping >/dev/null; {W3} >/dev/null 2>&1; {RC} echo e3done >/dev/null; '
              f'i=0; until grep -q e3done /tmp/e3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; kill $m; grep -q e3done /tmp/e3.mon && '
              f'! grep -iqE \'"(del|unlink)".* "price"( |$)\' /tmp/e3.mon && ! grep -iqE \'"(hset|hmset|hdel)" "price"\' /tmp/e3.mon && ! grep -iqE \'"(rename|renamenx|move)" "price"( |$)\' /tmp/e3.mon && grep -iq \'"rename" "price:new" "price"\' /tmp/e3.mon')])

# 4
b.choice('다시 만드는 동안에도 따라가기 작업자가 price 를 고친다',
         '3번처럼 `price:new` 에 다시 만들어 `price` 와 바꿔 답니다. 다시 만드는 10분 **동안에도** 1번 같은 따라가기 작업자는 변경 기록을 읽어 `price` 를 계속 고칩니다. 다시 만들기는 원본 상품을 차례로 읽습니다. 가격 변경은 멈출 수 없고, 바꿔 단 뒤에도 그 10분 사이의 변경이 빠지지 않아야 하고, 바꿔 단 직후에도 화면에 이미 바뀐 가격의 옛 값이 다시 보이면 안 됩니다. 어떻게 할까요?',
         '어떤 상품을 읽은 뒤에 그 상품이 바뀌면 그 변경은 어디에만 남을까요?',
         ['시작 전 위치부터 새 키도 따라잡게 하고, 작업자를 잠깐 멈춰 같은 위치까지 맞춘 뒤 바꾸고 다시 켠다',
          '바꿔 단 뒤에 시작 전 기록 위치부터 `price` 에 다시 따라가게 해, 빠진 변경을 메운다',
          '다 만든 뒤 원본을 한 번 더 읽어 새 키와 다른 상품만 고친 다음 바꿔 단다',
          '다시 만드는 10분 동안 원본의 가격 변경을 막아 두고, 다 만든 뒤 바꿔 달고 나서 변경을 다시 연다'], 0,
         '다시 만들기가 어떤 상품을 읽은 뒤에 그 상품이 바뀌면, 그 변경은 옛 `price` 에만 쓰이고 바꿔 달 때 사라집니다. 그래서 시작 전 기록 위치를 적고 그 위치부터의 변경을 새 키에도 반영합니다. 바꿔 다는 순간에는 따라가기 작업자를 잠깐 멈춰 마지막 위치를 확정하고, 새 키도 그 위치까지 맞춘 뒤 바꿔 달고 작업자를 다시 켭니다. 멈추지 않으면 새 키가 따라잡은 직후 작업자가 옛 `price` 에 쓴 변경이 바꿔 달 때 사라집니다. '
         '바꿔 단 뒤에 메우면 그동안 화면에 옛 값이 다시 보이고, 다시 따라가는 쪽이 작업자의 더 새 쓰기를 옛 값으로 덮을 수 있습니다. 원본을 한 번 더 읽어 고치는 방법은 변경이 드물고 가끔 빠진 값을 다음 정기 대조가 고쳐도 될 때 쓰지만, 두 번째로 읽은 뒤 바꿔 달기 전의 변경은 여전히 빠집니다. 변경을 막는 방법은 점검 시간에 쓰기를 멈출 수 있을 때 가장 단순하지만, 여기서는 가격 변경을 멈출 수 없습니다.')
# 5
b.fill('다 만든 새 키로 바꿔 달기', '3번 실습처럼 `price:new` 를 다 만들었습니다. 기존 `price` 를 한 번에 새 내용으로 바꾸는 명령을 고르세요.', '키의 이름을 바꾸는 명령입니다. 바꿀 이름의 키가 있으면 덮어씁니다.',
       f'{RC} {{0}} price:new price', ['RENAME', 'COPY', 'MOVE', 'SWAPDB'], [0],
       '`RENAME price:new price` 는 `price:new` 의 이름을 `price` 로 바꾸며, 기존 `price` 는 그 자리에서 대체됩니다. 읽는 쪽은 옛 값 아니면 새 값만 봅니다. '
       '`COPY` 는 새 키를 하나 더 만들고 기존 키가 있으면 기본으로 거절하며, `MOVE` 는 키를 다른 DB 번호로 옮기고, `SWAPDB` 는 DB 번호 둘을 통째로 맞바꿉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 삭제(d) 이벤트도 처리한다
```edit /srv/lab/e1/follow.sh
     i|u) $R hset price $id $val >/dev/null ;;
+    d) $R hdel price $id >/dev/null ;;
   esac
```

echo 0 > /srv/lab/e1/pos; /srv/lab/e1/follow.sh; redis-cli -p 6385 hgetall price

# 파생 저장소는 원본의 추가·수정만이 아니라 삭제도 따라가야 한다. 삭제를 놓치면 원본에 없는 것이 계속 보인다''',
    2: '''# 1 을 더하지 말고, 이벤트에 든 지금 수($count)를 그대로 넣는다. 같은 이벤트가 두 번 와도 결과가 같다
```edit /srv/lab/e2/follow.sh
   [ $seq -le $pos ] && continue
-  $R hincrby likes $post 1 >/dev/null
+  $R hset likes $post $count >/dev/null
   last=$seq
```

redis-cli -p 6385 del likes; echo 0 > /srv/lab/e2/pos; /srv/lab/e2/follow.sh; echo 0 > /srv/lab/e2/pos; /srv/lab/e2/follow.sh; redis-cli -p 6385 hgetall likes

# 받은 것을 다시 받는 일은 막을 수 없으니, 다시 반영해도 결과가 같게 만든다. 더하기는 받은 횟수만큼 커지고, 실려 온 값을 그대로 쓰면 몇 번 받아도 같다''',
    3: '''# 새 키(price:new)에 처음부터 만든 뒤 이름을 바꿔 한순간에 갈아 끼운다
```edit /srv/lab/e3/rebuild.sh
 R="redis-cli -p 6385"
+$R del price:new >/dev/null
 for f in $D/db/*; do
-  $R hset price ${f##*/} $(cat $f) >/dev/null
+  $R hset price:new ${f##*/} $(cat $f) >/dev/null
 done
+$R rename price:new price >/dev/null
```

/srv/lab/e3/rebuild.sh; redis-cli -p 6385 hgetall price

# 다시 만들 때는 원본만으로 새 곳에 만들고 한 번에 바꿔 단다. 원본에서 사라진 것은 새 곳에 없으니 같이 사라지고, 화면은 다 만들어진 옛 값이나 새 값만 본다'''
})

if __name__ == '__main__':
    preview(b)
