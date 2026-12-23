import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 827: 캐시 첫 실습 (시스템 설계 단원 76 "캐시" 의 쉬운 짝 실습, 2026-12-02 사용자 요청 "시스템 설계 보강").
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄. 심화 실습 778 보다 앞에 둔다.
# 소재(작은 쇼핑몰의 가격·장바구니)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 527(캐시 미스 손으로 따라하기, SET NX 락, 만료 유지하며 값 바꾸기, 값과 만료 한 번에 쓰기 fill): redis 명령을 직접 치는 연습. 여기서는 "앱이 캐시를 쓰는 방식"을 고친다.
#  - 767:7(느린 리포트 앞에 cache-aside 를 새로 두기): 캐시 도입. 여기서는 이미 있는 캐시의 만료 누락·무효화 누락·키 설계 실수를 고친다.
#  - 778(만료 순간 몰림·TTL 흩뜨리기·없는 키·만료 직전 갱신·워밍업, 심화): 부하 아래의 동작. 여기서는 한 사람이 순서대로 부르는 기본 동작만 다룬다.
#  - 776:3(TTL 에 맡길까 바뀔 때 지울까, 판단)·776:9(사용자별 응답 CDN 헤더): 판단 퀴즈. 여기서는 같은 개념을 앱 코드 한 줄로 직접 고친다.
# 새 각도: 1 TTL 없이 캐시에 넣는 앱에 만료 붙이기 2 원본을 바꾸는 쪽에서 그 키만 지우기 3 사람마다 다른 응답을 한 키에 캐시해 남의 장바구니가 보이는 실수 고치기
# 학습자는 root (etude-linux). 터미널은 / 에서 시작하므로 경로는 모두 절대 경로로 적는다. 모든 채점은 원본 호출 기록(calls.log)과 redis 의 실제 키로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RC = 'redis-cli -p 6392'

def up(t, files, extra=''):
    """작업 폴더를 새로 만들고 redis(6392)를 빈 상태로 띄운 뒤 스크립트를 놓는다"""
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}/db; "
            "redis-server --port 6392 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            f": > {D}/calls.log; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def origin(t):
    return ("#!/bin/sh\n# 원본(DB 를 흉내 낸다). 느리고, 불릴 때마다 calls.log 에 번호를 한 줄 남긴다\n"
            f"D=/srv/lab/{t}\necho \"$1\" >> $D/calls.log\nsleep 0.3\ncat \"$D/db/$1\" 2>/dev/null || {{ echo \"no such item\" >&2; exit 2; }}\n")

def calls(t, id):
    return f'$(grep -cx "{id}" /srv/lab/{t}/calls.log)'

b = SetBuilder(827, '캐시 첫 실습: 만료 붙이기, 값이 바뀌면 지우기, 사람마다 다른 키',
               '작은 쇼핑몰의 가격과 장바구니 조회 앞에 Redis 캐시가 이미 붙어 있습니다. 그런데 캐시가 영원히 남거나, 가격을 바꿔도 옛 가격이 보이거나, 남의 장바구니가 보입니다. '
               '앱 스크립트를 한 줄씩 고쳐 캐시가 제대로 일하게 만들고, 원본이 몇 번 불렸는지로 확인합니다.',
               'linux', '시스템 설계', 76, 804, '🧺',
               [{"title": "Redis SET 명령 (EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis TTL 명령", "url": "https://redis.io/docs/latest/commands/ttl/"},
                {"title": "Redis DEL 명령", "url": "https://redis.io/docs/latest/commands/del/"}], 827)
b.use_case = '캐시를 붙였는데 옛 값이 계속 보이거나 남의 정보가 보일 때, 만료·삭제·키 이름 중 무엇이 빠졌는지 찾아 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 만료 붙이기
APP1 = ("#!/bin/sh\n# 상품 가격 조회: 캐시에 있으면 그대로, 없으면 원본(db.sh)에서 읽어 캐시에 넣는다\n"
        "R=\"redis-cli -p 6392\"\nid=\"$1\"\n"
        "v=$($R get price:$id)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\n"
        "v=$(/srv/lab/c1/db.sh \"$id\") || exit 1\n"
        "$R set price:$id \"$v\" >/dev/null\n"
        "echo \"$v\"\n")
S1 = up('c1', [('app.sh', APP1), ('db.sh', origin('c1'))], "for i in 1 2 3 4 5; do echo $((i*1000+500)) > /srv/lab/c1/db/$i; done")
G1 = f"{RC} del price:3 >/dev/null; /srv/lab/c1/app.sh 3 >/dev/null"
b.nt('캐시에 넣은 가격이 영원히 남는다',
     '`/srv/lab/c1/app.sh` 가 캐시에 넣은 가격이 **60초 뒤 저절로 사라지게** 고치세요. 지금은 만료 없이 넣어서, 원본 가격이 바뀌어도 캐시의 옛 가격이 끝없이 남습니다.\n\n'
     '- 확인: `/srv/lab/c1/app.sh 2` 로 상품 2번의 가격을 보고, `redis-cli -p 6392 ttl price:2` 로 남은 시간을 봅니다. `-1` 은 "만료 없음" 이라는 뜻입니다.\n'
     '- 캐시는 계속 써야 합니다. 같은 상품을 두 번 부르면 원본(`db.sh`)은 한 번만 불려야 합니다.',
     'Redis 의 `SET` 은 뒤에 `EX 초` 를 붙이면 값과 만료를 한 번에 겁니다. app.sh 에서 `set price:` 로 시작하는 줄 끝(`>/dev/null` 앞)에 `EX 60` 을 넣어 보세요. 편집기(`vi`) 대신 `sed -i` 로 바꿔도 됩니다.',
     "sed -i 's/set price:$id \"$v\"/set price:$id \"$v\" EX 60/' /srv/lab/c1/app.sh\n"
     "/srv/lab/c1/app.sh 2\nredis-cli -p 6392 ttl price:2\n\n"
     "# 60 에 가까운 숫자가 나오면 만료가 걸린 것이다. -1 은 만료 없음, -2 는 키가 없음",
     S1, [chk('새로 캐시에 넣은 가격에 만료가 60초 안쪽으로 걸린다', f'{G1}; t=$({RC} ttl price:3); [ "$t" -ge 50 ] && [ "$t" -le 60 ]'),
          chk('가격이 원본과 같다', f'{RC} del price:4 >/dev/null; [ "$(/srv/lab/c1/app.sh 4)" = "4500" ]'),
          chk('같은 상품을 두 번 불러도 원본은 한 번만 불린다', f'{RC} del price:5 >/dev/null; a={calls("c1", 5)}; /srv/lab/c1/app.sh 5 >/dev/null; /srv/lab/c1/app.sh 5 >/dev/null; [ {calls("c1", 5)} -eq $((a+1)) ]')])

# ---------------------------------------------------------------- 2 값이 바뀌면 그 키만 지우기
APP2 = APP1.replace('/srv/lab/c1/', '/srv/lab/c2/').replace('>/dev/null\necho', 'EX 3600 >/dev/null\necho')
UPD2 = ("#!/bin/sh\n# 관리자 가격 변경: 원본에 새 가격을 쓴다. 사용: update.sh 상품번호 새가격\n"
        "R=\"redis-cli -p 6392\"\nid=\"$1\"; price=\"$2\"\n"
        "echo \"$price\" > /srv/lab/c2/db/$id\n")
S2 = up('c2', [('app.sh', APP2), ('db.sh', origin('c2')), ('update.sh', UPD2)],
        "for i in 1 2 3 4 5 6 7 8; do echo $((i*1000)) > /srv/lab/c2/db/$i; done; for i in 5 8; do /srv/lab/c2/app.sh $i >/dev/null; done")
NEWP = 'p=$((1$(date +%N | cut -c1-4) + 0))'
b.nt('가격을 바꿨는데 옛 가격이 한 시간 동안 보인다',
     '`/srv/lab/c2/update.sh` 가 원본에 새 가격을 쓴 **뒤에 그 상품의 캐시만 지우게** 고치세요. 지금은 `update.sh 5 9900` 으로 가격을 바꿔도 `app.sh 5` 가 캐시에 남은 옛 가격(5000)을 한 시간 동안 보여 줍니다.\n\n'
     '- 다른 상품의 캐시는 그대로 두어야 합니다. 전부 비우면(`flushall`) 모든 조회가 한꺼번에 원본으로 몰립니다.\n'
     '- 바꾼 뒤 다시 조회하면 새 가격이 나오고, 그다음 조회부터는 다시 캐시에서 나와야 합니다.',
     'Redis 에서 키 하나를 지우는 명령은 `DEL 키` 입니다. update.sh 의 마지막 줄 아래에 `$R del price:$id` 같은 줄을 더하세요. `echo \'줄\' >> 파일` 로 파일 끝에 줄을 붙일 수 있습니다.',
     "echo '$R del price:$id >/dev/null' >> /srv/lab/c2/update.sh\n"
     "/srv/lab/c2/update.sh 5 9900; /srv/lab/c2/app.sh 5\n\n"
     "# 원본을 먼저 쓰고 캐시를 지운다. 순서를 거꾸로 하면 지운 직후 다른 조회가 옛 원본을 다시 캐시에 넣을 수 있다",
     S2, [chk('가격을 바꾼 직후 조회하면 새 가격이 나온다', f'/srv/lab/c2/app.sh 5 >/dev/null; {NEWP}; /srv/lab/c2/update.sh 5 $p; [ "$(/srv/lab/c2/app.sh 5)" = "$p" ] && [ "$(cat /srv/lab/c2/db/5)" = "$p" ]'),
          chk('다른 상품의 캐시는 그대로 남는다', f'/srv/lab/c2/app.sh 8 >/dev/null; /srv/lab/c2/update.sh 5 7777; [ "$({RC} exists price:8)" = "1" ]'),
          chk('바꾼 뒤에도 캐시를 다시 쓴다', f'{NEWP}; /srv/lab/c2/update.sh 5 $p; /srv/lab/c2/app.sh 5 >/dev/null; a={calls("c2", 5)}; /srv/lab/c2/app.sh 5 >/dev/null; [ {calls("c2", 5)} -eq $a ]')])

# ---------------------------------------------------------------- 3 사람마다 다른 값은 키에 사람을 넣기
APP3 = ("#!/bin/sh\n# 장바구니 보기: 원본이 느려서 30초 캐시한다. 사용: cart.sh 사용자이름\n"
        "R=\"redis-cli -p 6392\"\nuser=\"$1\"\n"
        "v=$($R get cart)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\n"
        "v=$(/srv/lab/c3/db.sh \"$user\") || exit 1\n"
        "$R set cart \"$v\" EX 30 >/dev/null\n"
        "echo \"$v\"\n")
S3 = up('c3', [('cart.sh', APP3), ('db.sh', origin('c3'))],
        "echo 'minsu: 키보드 1, 마우스 2' > /srv/lab/c3/db/minsu; echo 'jia: 모니터 1' > /srv/lab/c3/db/jia; echo 'hana: 비어 있음' > /srv/lab/c3/db/hana")
b.nt('지아가 장바구니를 열었는데 민수의 장바구니가 보인다',
     '`/srv/lab/c3/cart.sh` 가 **사람마다 자기 장바구니를 보여 주게** 캐시 키를 고치세요. 지금은 `cart.sh minsu` 다음에 `cart.sh jia` 를 부르면 지아에게 민수의 장바구니가 보입니다.\n\n'
     '- 캐시는 계속 써야 합니다. 같은 사람이 두 번 열면 원본(`db.sh`)은 한 번만 불려야 합니다.',
     '지금 캐시 키는 모두가 같은 `cart` 하나입니다. 응답이 사람마다 다르면 키에도 사람을 넣어야 합니다. `get cart` 와 `set cart` 두 곳을 `cart:$user` 로 바꿔 보세요.',
     "sed -i 's/get cart)/get cart:$user)/; s/set cart /set cart:$user /' /srv/lab/c3/cart.sh\n"
     "/srv/lab/c3/cart.sh minsu; /srv/lab/c3/cart.sh jia\n\n"
     "# 응답을 바꾸는 값(사용자, 언어, 권한 등)은 모두 캐시 키에 들어가야 한다. 빠지면 남의 응답이 섞여 나간다",
     S3, [chk('두 사람이 차례로 열어도 각자 자기 장바구니가 보인다', f'{RC} flushall >/dev/null; [ "$(/srv/lab/c3/cart.sh minsu)" = "minsu: 키보드 1, 마우스 2" ] && [ "$(/srv/lab/c3/cart.sh jia)" = "jia: 모니터 1" ] && [ "$(/srv/lab/c3/cart.sh hana)" = "hana: 비어 있음" ]'),
          chk('같은 사람이 다시 열면 캐시에서 나온다', f'{RC} flushall >/dev/null; /srv/lab/c3/cart.sh jia >/dev/null; a={calls("c3", "jia")}; /srv/lab/c3/cart.sh minsu >/dev/null; [ "$(/srv/lab/c3/cart.sh jia)" = "jia: 모니터 1" ] && [ {calls("c3", "jia")} -eq $a ]')])

# 4
b.choice('만료 없이 넣은 캐시 값은 언제 바뀔까',
         '앱이 `SET price:2 3000` 처럼 만료 없이 가격을 캐시에 넣었습니다. 그 뒤 원본 DB 의 가격이 3500 으로 바뀌었습니다. 따로 지우는 코드는 없습니다. 캐시의 값은 어떻게 될까요?',
         'Redis 는 원본 DB 를 모릅니다. 키가 언제 없어지는지 떠올려 보세요.',
         ['누가 지울 때까지 3000 이 그대로 남는다', '원본이 바뀌는 순간 Redis 가 그것을 알아채고 3500 으로 바꾼다', '하루가 지나면 Redis 가 기본 만료로 지운다', '다음 조회 때 Redis 가 원본과 비교해 고친다'], 0,
         'Redis 는 원본과 연결되어 있지 않아서, 만료(TTL)를 걸지 않은 키는 지우는 코드가 돌기 전까지 그대로 남습니다(메모리 상한과 밀어내기 정책을 따로 설정했다면 밀려날 수는 있습니다). 그래서 캐시에는 만료를 걸거나(1번 실습), 원본을 바꾸는 쪽에서 지웁니다(2번 실습). 기본 만료 시간은 없고, 조회 때 원본과 비교하는 기능도 없습니다.')
# 5
b.fill('키의 남은 시간 보기', '캐시에 넣은 `price:2` 가 몇 초 뒤에 사라지는지 보려고 합니다. 빈칸을 채우세요.', '남은 수명(time to live)의 머리글자입니다.',
       'redis-cli -p 6392 {0} price:2', ['ttl', 'get', 'exists', 'expire'], [0],
       '`TTL 키` 는 남은 초를 보여 줍니다(-1 은 만료 없음, -2 는 키 없음). `GET` 은 값, `EXISTS` 는 있는지 여부, `EXPIRE` 는 만료를 새로 거는 명령입니다.')
# 6
b.order('가격을 바꿀 때 캐시가 따라오는 흐름', '관리자가 상품 5번의 가격을 바꾼 뒤, 손님이 다시 조회해 새 가격을 볼 때까지의 흐름입니다. 일어나는 순서대로 놓으세요.', '지울 것이 있어야 지울 수 있고, 비어 있어야 새로 채워집니다.',
        ['다음 조회가 캐시에서 비어 있음을 보고 원본에서 새 가격을 읽는다', '원본 DB 에 새 가격을 쓴다', '읽은 새 가격을 만료와 함께 캐시에 넣는다', '캐시에서 price:5 키를 지운다'], [1, 3, 0, 2],
        '원본을 먼저 쓰고 캐시 키를 지우면, 다음 조회가 비어 있는 캐시를 보고 원본에서 새 값을 읽어 다시 채웁니다. 그 뒤 조회부터는 다시 캐시에서 나옵니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 캐시에 넣는 SET 줄 끝에 만료 EX 60 을 붙인다
```edit /srv/lab/c1/app.sh
 v=$(/srv/lab/c1/db.sh "$id") || exit 1
-$R set price:$id "$v" >/dev/null
+$R set price:$id "$v" EX 60 >/dev/null
 echo "$v"
```

redis-cli -p 6392 del price:2; /srv/lab/c1/app.sh 2; redis-cli -p 6392 ttl price:2   # 앞에서 만료 없이 넣어 둔 값이 있으면 지우고 본다

# 60 에 가까운 숫자가 나오면 만료가 걸린 것이다. -1 은 만료 없음, -2 는 키가 없음''',
    2: '''# 원본 파일을 쓴 다음 줄에, 캐시의 옛 값을 지우는 줄을 넣는다
```edit /srv/lab/c2/update.sh
 echo "$price" > /srv/lab/c2/db/$id
+$R del price:$id >/dev/null
```

/srv/lab/c2/update.sh 5 9900; /srv/lab/c2/app.sh 5

# 원본을 먼저 쓰고 캐시를 지운다. 순서를 거꾸로 하면 지운 직후 다른 조회가 옛 원본을 다시 캐시에 넣을 수 있다''',
    3: '''# 캐시 키 두 곳(읽기와 쓰기)에 사용자 이름을 붙인다
```edit /srv/lab/c3/cart.sh
 user="$1"
-v=$($R get cart)
+v=$($R get cart:$user)
 if [ -n "$v" ]; then echo "$v"; exit 0; fi
 v=$(/srv/lab/c3/db.sh "$user") || exit 1
-$R set cart "$v" EX 30 >/dev/null
+$R set cart:$user "$v" EX 30 >/dev/null
 echo "$v"
```

/srv/lab/c3/cart.sh minsu; /srv/lab/c3/cart.sh jia

# 응답을 바꾸는 값(사용자, 언어, 권한 등)은 모두 캐시 키에 들어가야 한다. 빠지면 남의 응답이 섞여 나간다'''
})

if __name__ == '__main__':
    preview(b)
