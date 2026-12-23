import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 839: 시스템 설계 단원 82 "작은 설계 종합" 실습 (2026-12-02 사용자 요청 "시스템 설계 보강" 3회차: 단원마다 3세트 이상). 심화.
# 방향: 앞 단원의 쉬운 실습이 한 과제에 한 도구였다면, 여기서는 한 화면에 섞여 있는 세 가지 느림(원본 조회, 요청 경로의 부가 쓰기, 느린 의존 서비스)을
# 먼저 재고, 어느 도구를 어디에 쓸지 학습자가 골라 한 번에 고친다(힌트는 단계와 도구의 짝을 알려 준다. 심화의 첫 실습이라 남긴다). 채점은 도구가 아니라 동작(응답 시간, 조회수 반영, 의존 장애 때의 응답, 캐시 만료)을 본다.
# 소재(쇼핑몰 상품 상세 화면)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 827(캐시 첫 실습: 만료·지우기·사람마다 다른 키)·828(큐 첫 실습)·836(장애 격리 첫 실습: 타임아웃·기본값·재시도): 같은 도구를 과제마다 하나씩 짚어 준다. 여기서는 짚어 주지 않고 고르게 한다.
#  - 833·837(로그로 숫자 재기): 로그 집계. 1번은 단계별 시간을 직접 재서 가장 느린 곳을 찾는다.
#  - 다음에 만들 새 단원(중복 처리 막기, 요청 한도 등)의 도구(SET NX, INCR 한도)는 쓰지 않는다.
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 의존 스크립트(db.sh, views.sh, reviews.sh)를 채점 쪽에서 다시 놓는다(학습자가 고친 의존은 믿지 않는다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6398
RC = f'redis-cli -p {PORT}'

def deps(t, review_delay='0.1'):
    D = f'/srv/lab/{t}'
    return [('db.sh', f"#!/bin/sh\n# 상품 원본 조회(흉내): 여러 표를 조인한다. 사용: db.sh 상품번호\nD={D}\nsleep 0.6\necho \"상품 $1: $(cat $D/db/$1 2>/dev/null)\"\n"),
            ('views.sh', f"#!/bin/sh\n# 조회수 올리기(흉내): 통계 DB 에 쓴다. 사용: views.sh 상품번호\nD={D}\nsleep 0.4\nn=$(cat $D/views/$1 2>/dev/null || echo 0)\necho $((n+1)) > $D/views/$1\n"),
            ('reviews.sh', f"#!/bin/sh\n# 리뷰 서비스(흉내, 다른 팀 것). 사용: reviews.sh 상품번호\nsleep {review_delay}\necho '4.5점 (리뷰 12개)'\n")]

def reset_deps(t, review_delay='0.1'):
    D = f'/srv/lab/{t}'
    return '; '.join(put(f'{D}/{n}', x) for n, x in deps(t, review_delay)) + f'; chmod +x {D}/db.sh {D}/views.sh {D}/reviews.sh; '

def page(t):
    return ("#!/bin/sh\n# 상품 상세 화면. 사용: page.sh 상품번호\n"
            f"D=/srv/lab/{t}\n"
            f"R=\"{RC}\"\n"
            "p=$($D/db.sh \"$1\")\n"
            "$D/views.sh \"$1\"\n"
            "r=$($D/reviews.sh \"$1\")\n"
            "echo \"$p\"\n"
            "echo \"리뷰: $r\"\n")

def worker(t):
    return ("#!/bin/sh\n# 조회수 작업자: 큐(views:queue)에서 상품 번호를 하나씩 꺼내 조회수를 올린다\n"
            f"R=\"{RC}\"\nwhile :; do\n  id=$($R brpop views:queue 0 | tail -n 1)\n  [ -z \"$id\" ] && continue\n  /srv/lab/{t}/views.sh \"$id\"\ndone\n")

def up(t):
    D = f'/srv/lab/{t}'
    files = deps(t) + [('page.sh', page(t)), ('views_worker.sh', worker(t))]
    return (f"pkill -f '^/bin/sh /srv/lab/{t}/[v]iews_worker.sh' 2>/dev/null; {RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}/db {D}/views; "
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            f"echo '무선 키보드 39,000원' > {D}/db/101; echo '게이밍 마우스 25,000원' > {D}/db/102; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files))

def ms():
    return '$(($(date +%s%N)/1000000))'

b = SetBuilder(839, '작은 설계 종합 실습: 느린 상품 화면을 재고, 캐시·큐·타임아웃 가운데 골라 한 번에 고치기',
               '상품 상세 화면 하나에 느린 원본 조회, 요청마다 하는 조회수 쓰기, 가끔 멈추는 리뷰 서비스가 섞여 있습니다. 먼저 단계마다 시간을 재서 어디가 느린지 찾고, '
               '앞 단원에서 써 본 캐시·큐·타임아웃 가운데 어느 것을 어디에 쓸지 직접 골라 화면을 고칩니다. 채점은 쓴 도구가 아니라 응답 시간, 조회수 반영, 리뷰 장애 때의 화면, 캐시 만료로 봅니다.',
               'linux', '시스템 설계', 82, 826, '🛠️',
               [{"title": "Redis SET 명령 (EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis BRPOP 명령", "url": "https://redis.io/docs/latest/commands/brpop/"},
                {"title": "timeout(1)", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"}], 839)
b.use_case = '느린 화면을 받았을 때 어디가 느린지 재고, 캐시·큐·타임아웃 중 맞는 도구를 골라 한 번에 고칠 수 있어요.'
b.advanced = True

DEPDESC = ('- `page.sh` 는 차례로 `db.sh`(상품 원본 조회), `views.sh`(조회수 올리기), `reviews.sh`(리뷰 서비스)를 부릅니다. 세 스크립트는 다른 팀 것이라 고칠 수 없습니다.\n'
           f'- Redis 는 `{RC}` 로 쓸 수 있습니다.')

# ---------------------------------------------------------------- 1 어디가 느린지 재기
S1 = up('k1')
b.nt('상품 화면이 1초 넘게 걸린다. 어디가 가장 느릴까',
     '`/srv/lab/k1/page.sh 101` 이 부르는 세 단계 가운데 **가장 오래 걸리는 스크립트의 파일 이름**(예: `reviews.sh`)을 `/tmp/slowest.txt` 에 적으세요.\n\n'
     + DEPDESC + '\n- 짐작하지 말고 각 단계를 따로 불러 시간을 재 보세요.',
     '`time 명령` 은 명령이 걸린 시간(real)을 보여 줍니다. `for s in db views reviews; do echo $s; time /srv/lab/k1/$s.sh 101; done` 처럼 하나씩 재 보세요.',
     "for s in db views reviews; do echo \"== $s\"; time /srv/lab/k1/$s.sh 101 >/dev/null; done\n"
     "echo db.sh > /tmp/slowest.txt\n\n"
     "# 원본 조회 0.6초, 조회수 쓰기 0.4초, 리뷰 0.1초. 가장 큰 몫부터 줄여야 효과가 크다. 짐작으로 리뷰부터 손댔다면 0.1초만 줄었을 것이다",
     S1, [chk('가장 느린 단계를 찾았다', '[ "$(tr -d "[:space:]" < /tmp/slowest.txt 2>/dev/null)" = "db.sh" ]')])

# ---------------------------------------------------------------- 2 한 번에 고치기
S2 = up('k2')
NEWP = (f"id=p$(date +%N); n=$(date +%N); echo \"상품이름$n\" > /srv/lab/k2/db/$id; {RC} del product:$id >/dev/null; rm -f /srv/lab/k2/views/$id; ")
OUT = 'out=$(timeout 5 /srv/lab/k2/page.sh $id 2>/dev/null)'
DEF = '리뷰: 잠시 후 다시 확인해 주세요'
b.nt('상품 화면을 0.3초 안에 띄우되, 조회수와 리뷰 장애도 챙기기',
     '`/srv/lab/k2/page.sh` 를 고치고 필요한 것을 띄워서 아래를 **모두** 만족하게 하세요.\n\n'
     '1. 같은 상품을 **두 번째로 열 때부터 0.3초 안에** 뜬다(첫 번째는 느려도 됩니다).\n'
     '2. 상품 정보가 원본에서 바뀌면 **60초 안에** 화면에 반영된다. 상품 정보를 캐시한다면 Redis 의 `product:상품번호` 키에 둡니다(채점이 이 키의 만료를 봅니다).\n'
     '3. 화면을 열 때마다 조회수(`/srv/lab/k2/views/상품번호`)가 **3초 안에 정확히 1씩** 오른다.\n'
     f'4. 리뷰 서비스가 멈춰도 화면은 **1초 안에** 뜨고, 리뷰 줄은 `{DEF}` 로 나온다. 리뷰 서비스가 정상이면 리뷰가 그대로 보인다.\n\n'
     + DEPDESC + '\n- 큐에서 상품 번호를 꺼내 조회수를 올리는 작업자 `/srv/lab/k2/views_worker.sh` 가 준비되어 있지만 아직 떠 있지 않습니다(큐 이름 `views:queue`).\n'
     '- 채점은 새 상품 번호로 화면을 열어 보고, 리뷰 서비스를 멈춘 것으로 바꿔 가며 봅니다.',
     '1번 실습에서 잰 몫을 떠올려 보세요. 원본 조회는 캐시로(`SET 키 값 EX 60`, 없을 때만 원본), 조회수 쓰기는 응답과 상관없으니 큐로(`LPUSH views:queue 번호` 와 작업자), 리뷰는 `timeout` 과 `||` 기본값으로 다룹니다. '
     '`redis-cli get` 은 키가 없으면 빈 줄을 돌려줍니다.',
     "cat > /srv/lab/k2/page.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/k2\nR=\"redis-cli -p 6398\"\n"
     "p=$($R get \"product:$1\")\n"
     "if [ -z \"$p\" ]; then p=$($D/db.sh \"$1\"); $R set \"product:$1\" \"$p\" EX 60 >/dev/null; fi\n"
     "$R lpush views:queue \"$1\" >/dev/null\n"
     "r=$(timeout 0.5 $D/reviews.sh \"$1\") || r='잠시 후 다시 확인해 주세요'\n"
     "echo \"$p\"\necho \"리뷰: $r\"\nEOF\n"
     "nohup /srv/lab/k2/views_worker.sh >/dev/null 2>&1 &\n"
     "time /srv/lab/k2/page.sh 101; time /srv/lab/k2/page.sh 101; sleep 1; cat /srv/lab/k2/views/101\n\n"
     "# 원본 조회는 캐시가 맡고(만료 60초가 '60초 안에 반영' 의 상한), 응답과 상관없는 조회수 쓰기는 큐로 빼고, 다른 팀의 리뷰는 타임아웃과 기본값으로 격리했다. "
     "어느 도구를 쓸지는 단계의 성격(다시 읽어도 되는 값인가, 응답이 기다려야 하는 일인가, 내가 통제하지 못하는 의존인가)이 정한다",
     S2, [chk('같은 상품을 두 번째 열면 0.3초 안에 뜬다', reset_deps('k2') + NEWP + f'{OUT}; s={ms()}; {OUT}; e=$(({ms()} - s)); '
                                                        '[ $e -lt 300 ] && echo "$out" | grep -qx "상품 $id: 상품이름$n"'),
          chk('캐시해도 60초 안에 만료된다', reset_deps('k2') + NEWP + f'{OUT}; t=$({RC} ttl product:$id); [ "$t" -ge 1 ] 2>/dev/null && [ "$t" -le 60 ] '
                                           f'&& echo "$out" | grep -qx "상품 $id: 상품이름$n"'),
          chk('화면을 열 때마다 조회수가 3초 안에 1씩 오른다', reset_deps('k2') + NEWP + f'for k in 1 2 3; do {OUT}; done; i=0; '
                                                         f'while [ "$(cat /srv/lab/k2/views/$id 2>/dev/null)" != 3 ] && [ $i -lt 45 ]; do sleep 0.1; i=$((i+1)); done; '
                                                         'sleep 0.6; [ "$(cat /srv/lab/k2/views/$id 2>/dev/null)" = 3 ]'),
          chk('리뷰 서비스가 멈춰도 1초 안에 기본 문구로 뜬다', reset_deps('k2', '30') + NEWP + f'{OUT}; s={ms()}; {OUT}; e=$(({ms()} - s)); '
                                                          f'[ $e -lt 1000 ] && echo "$out" | grep -qx "상품 $id: 상품이름$n" && echo "$out" | tail -n 1 | grep -qx "{DEF}"'),
          chk('리뷰 서비스가 정상이면 리뷰가 보인다', reset_deps('k2') + NEWP + f'{OUT}; echo "$out" | tail -n 1 | grep -qx "리뷰: 4.5점 (리뷰 12개)"')])

# 3
b.choice('세 단계에 같은 도구를 쓰면 안 되는 이유',
         '2번 실습에서 누군가 "셋 다 큐로 빼면 화면은 바로 뜬다" 고 제안했습니다. 상품 정보 조회까지 큐로 빼서 작업자가 나중에 처리하게 하면 생기는 문제는?',
         '화면이 무엇을 보여 줘야 하는지 보세요.',
         ['상품 정보는 바로 보여 줄 값인데, 큐에 넣고 응답하면 아직 정보가 없다',
          '큐는 상품 번호를 받지 못해서 상품 정보 조회를 넣을 수 없다',
          '작업자가 상품 정보를 처리하면 같은 상품의 조회수가 두 번씩 오른다',
          '큐에 넣는 일 자체가 원본 조회보다 오래 걸려서 오히려 화면 전체가 느려진다'], 0,
         '큐로 빼도 되는 일은 응답이 그 결과를 기다리지 않는 일(조회수 쓰기)입니다. 상품 정보는 화면에 바로 보여 줄 값이라 기다려야 하므로, 반복해서 읽는 값을 미리 들고 있는 캐시가 맞습니다. '
         '큐는 상품 번호든 무엇이든 넣을 수 있고, 조회수가 두 번 오르는 것과는 상관이 없으며, 큐에 넣는 것은 밀리초 단위라 원본 조회보다 빠릅니다.')
# 4
b.order('느린 화면을 고치는 순서', '2번 실습처럼 느린 화면 하나를 맡았습니다. 고치는 순서대로 놓으세요.', '무엇을 고칠지는 잰 뒤에야 압니다.',
        ['고친 뒤 같은 방법으로 다시 재서 줄었는지 확인한다', '단계마다 걸리는 시간을 잰다', '단계의 성격에 맞는 도구(캐시, 큐, 타임아웃)를 고른다', '가장 큰 몫을 차지하는 단계를 고른다'], [1, 3, 2, 0],
        '먼저 재야 가장 큰 몫이 어디인지 알고, 고칠 단계가 정해져야 그 단계의 성격에 맞는 도구를 고를 수 있습니다. 다시 재는 것은 고친 뒤에만 할 수 있고, 처음과 같은 방법으로 재야 비교가 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 원본 앞에 60초 캐시를 두고, 조회수는 큐에 넣어 나중에 쓰고, 리뷰는 0.5초만 기다린다
```edit /srv/lab/k2/page.sh
 R="redis-cli -p 6398"
-p=$($D/db.sh "$1")
-$D/views.sh "$1"
-r=$($D/reviews.sh "$1")
+p=$($R get "product:$1")
+if [ -z "$p" ]; then p=$($D/db.sh "$1"); $R set "product:$1" "$p" EX 60 >/dev/null; fi
+$R lpush views:queue "$1" >/dev/null
+r=$(timeout 0.5 $D/reviews.sh "$1") || r='잠시 후 다시 확인해 주세요'
 echo "$p"
```

nohup /srv/lab/k2/views_worker.sh >/dev/null 2>&1 &
time /srv/lab/k2/page.sh 101; time /srv/lab/k2/page.sh 101; sleep 1; cat /srv/lab/k2/views/101

# 원본 조회는 캐시가 맡고(만료 60초가 '60초 안에 반영' 의 상한), 응답과 상관없는 조회수 쓰기는 큐로 빼고, 다른 팀의 리뷰는 타임아웃과 기본값으로 격리했다. 어느 도구를 쓸지는 단계의 성격(다시 읽어도 되는 값인가, 응답이 기다려야 하는 일인가, 내가 통제하지 못하는 의존인가)이 정한다'''
})

if __name__ == '__main__':
    preview(b)
