import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1058: 시스템 설계 단원 82(작은 설계 종합) 쉬운 실습 — 퀴즈 790·838 에서 고른 설계를 진짜 Redis 로 손에 익힌다. 839 앞에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 82 는 9%(퀴즈 790·838, 심화 실습 839).
#   번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 비교한 세트: 790(알림·짧은 링크·방문자 수 퀴즈), 838(순위표·좌석·피드 퀴즈), 839(느린 상품 화면, 심화), 862(SET NX 로 같은 요청 한 번만·SADD 쿠폰),
#   964(DB: HLL 주간 방문자·ZUNIONSTORE 주간 순위표), 60(DB: INCR·순위표 1등), 1051·1053(락·작업 큐).
#   겹치지 않게: 내 순위와 앞뒤 두 명(ZREVRANK·ZREVRANGE 범위), 같은 점수면 먼저 달성한 사람이 위(점수에 순서 섞기),
#   여러 서버가 겹치지 않는 짧은 코드 발급(INCR + 62진수), 팔로워가 많은 사람은 쓸 때 펼치지 않기(fan-out on write 와 on read 섞기)를 다룬다.
# 샌드박스 linux(etude-linux, redis 6.0). 학습자는 root. 채점은 학습자가 고친 스크립트를 실제로 돌려 결과로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6421
R = f'redis-cli -p {PORT}'

def up(t, files=(), body=''):
    D = f'/srv/lab/{t}'
    s = (f"{R} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf /srv/lab /tmp/*.txt; mkdir -p {D}; "
         f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
         f"i=0; while ! {R} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")
    for n, x in files:
        s += '; ' + put(f'{D}/{n}', x) + f'; chmod +x {D}/{n}'
    if body:
        s += '; ' + put('/srv/.s.sh', 'set -e\n' + body) + '; sh /srv/.s.sh; rc=$?; rm -f /srv/.s.sh; [ $rc = 0 ]'
    return s

b = SetBuilder(1058, '순위표와 짧은 주소 만들기 실습: 내 순위와 앞뒤, 같은 점수면 먼저 한 사람, 겹치지 않는 짧은 코드, 팔로워 많은 사람의 글',
               '퀴즈에서 고른 설계를 진짜 Redis 로 직접 만들어 봅니다. 순위표에서 내 순위와 앞뒤 두 명을 꺼내고, 같은 점수면 먼저 달성한 사람이 위에 오게 점수를 저장하고, '
               '여러 서버가 동시에 발급해도 겹치지 않는 짧은 코드를 만들고, 팔로워가 아주 많은 사람의 글은 쓸 때 펼치지 않고 읽을 때 합치게 바꿉니다.',
               'linux', '시스템 설계', 82, 0, '🧱',
               [{"title": "Redis Sorted Sets", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"},
                {"title": "Redis INCR", "url": "https://redis.io/docs/latest/commands/incr/"},
                {"title": "Redis ZREVRANK", "url": "https://redis.io/docs/latest/commands/zrevrank/"},
                {"title": "Redis Lists (LPUSH·LTRIM)", "url": "https://redis.io/docs/latest/develop/data-types/lists/"}], 1058)
b.use_case = '순위표, 짧은 링크 코드, 팔로우 피드처럼 면접과 실무에 자주 나오는 작은 설계를 Redis 명령 몇 줄로 직접 만들어 볼 수 있어요.'

# 1 내 순위와 앞뒤
S1 = up('g1', body=r'''n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 200 + 300 ))
seq 1 $n | shuf | awk '{printf "ZADD board %d p%d\n", $1*7+3, NR}' | ''' + R + r''' >/dev/null
k=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % (n - 20) + 10 ))
me=$(redis-cli -p 6421 zrevrange board $k $k)
echo $me > /srv/lab/g1/me.txt
''')
b.nt('순위표에서 내 순위와 앞뒤 두 명 꺼내기',
     f'게임 순위표가 Redis(`{R}`)의 정렬된 집합 `board` 에 있습니다(멤버는 사용자, 점수가 높을수록 위, 같은 점수 없음). 내 사용자 이름은 `/srv/lab/g1/me.txt` 에 있습니다.\n\n'
     '1. 내 순위(1등이 1)를 `/tmp/rank.txt` 에 숫자만 쓰세요.\n'
     '2. 화면에 내 위로 두 명, 나, 내 아래로 두 명을 보여 주려 합니다. 이 **다섯 명의 이름**을 순위 순서대로 한 줄에 하나씩 `/tmp/around.txt` 에 쓰세요.',
     '`ZREVRANK board 이름` 은 0부터 센 순위를 돌려줍니다. `ZREVRANGE board 시작 끝` 은 순위 범위(0부터, 양 끝 포함)로 멤버를 꺼냅니다. 전체를 꺼내 grep 하지 말고 범위로 꺼내세요.',
     f"me=$(cat /srv/lab/g1/me.txt)\nr=$({R} zrevrank board $me)\necho $((r + 1)) > /tmp/rank.txt\n{R} zrevrange board $((r - 2)) $((r + 2)) > /tmp/around.txt\ncat /tmp/rank.txt /tmp/around.txt\n\n"
     "# 정렬된 집합은 순위 조회와 범위 조회가 로그 시간이라 사용자가 수백만이어도 빠르다. DB 의 ORDER BY ... LIMIT 은 매번 정렬하거나 인덱스를 훑는다",
     S1,
     [chk('내 순위가 맞다', f'[ "$(tr -d "[:space:]" < /tmp/rank.txt)" = "$(( $({R} zrevrank board $(cat /srv/lab/g1/me.txt)) + 1 ))" ]'),
      chk('앞뒤 두 명과 나, 다섯 명이 순서대로다',
          f'r=$({R} zrevrank board $(cat /srv/lab/g1/me.txt)); [ "$(grep . /tmp/around.txt | tr -d " \\r" | paste -sd,)" = "$({R} zrevrange board $((r-2)) $((r+2)) | paste -sd,)" ]')])

# 2 같은 점수면 먼저 달성한 사람이 위
UPD2 = (f"#!/bin/sh\n# 점수 기록. 사용: update.sh 사용자 점수(0~100000 정수)\nR=\"{R}\"\n"
        "$R hset score \"$1\" \"$2\" >/dev/null       # 화면에 보여 줄 점수\n"
        "$R zadd board2 \"$2\" \"$1\" >/dev/null      # 순위용\n")
SHOW2 = (f"#!/bin/sh\n# 순위 보기: 위에서부터 '이름 점수'\nR=\"{R}\"\n"
         "for u in $($R zrevrange board2 0 9); do echo \"$u $($R hget score $u)\"; done\n")
S2 = up('g2', [('update.sh', UPD2), ('show.sh', SHOW2)])
CHK2 = (f"{R} del board2 score >/dev/null; "
        "set -- zed 100 amy 100 kim 120 bob 100; while [ $# -gt 0 ]; do /srv/lab/g2/update.sh $1 $2; shift 2; done; ")
b.nt('같은 점수면 먼저 달성한 사람이 위에 오게',
     '`/srv/lab/g2/update.sh 사용자 점수` 가 점수를 기록하고 `/srv/lab/g2/show.sh` 가 순위를 보여 줍니다. 규칙은 **점수가 높은 순, 같은 점수면 그 점수를 먼저 기록한 사람이 위**입니다. '
     '그런데 지금은 같은 점수일 때 이름의 알파벳 역순으로 놓입니다(`update.sh amy 100`, `update.sh zed 100` 순서로 기록하면 amy 가 위여야 하는데 zed 가 위에 놓임).\n\n'
     '`update.sh` 만 고쳐서 규칙대로 놓이게 하세요. `show.sh` 와 `score` 해시(보여 줄 점수)는 그대로 둡니다. 점수는 0~100000 정수입니다.',
     f'정렬된 집합의 점수 하나에 "점수" 와 "먼저 온 순서" 를 같이 담으면 됩니다. 예: `점수 × 10^9 + (10^9 − 순번)`. 순번은 `{R} incr seq` 로 기록할 때마다 하나씩 늘려 받습니다(값이 커도 2^53 안이라 정확합니다).',
     "cat > /srv/lab/g2/update.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6421\"\n$R hset score \"$1\" \"$2\" >/dev/null\nn=$($R incr seq)\n$R zadd board2 $(( $2 * 1000000000 + 1000000000 - n )) \"$1\" >/dev/null\nEOF\n"
     "/srv/lab/g2/update.sh zed 100; /srv/lab/g2/update.sh amy 100; /srv/lab/g2/show.sh\n\n"
     "# 같은 점수의 멤버는 Redis 가 이름(사전 순)으로 정한다. 점수 하나에 두 기준을 섞어 담는 것이 흔한 방법이고, 보여 줄 점수는 따로 두거나 나눠서 되돌린다",
     S2,
     [chk('점수 높은 순, 같은 점수면 먼저 기록한 순서다', CHK2 + '[ "$(/srv/lab/g2/show.sh | cut -d" " -f1 | paste -sd,)" = "kim,zed,amy,bob" ]'),
      chk('나중에 점수를 올리면 그 점수의 맨 뒤로 간다', CHK2 + '/srv/lab/g2/update.sh zed 120; /srv/lab/g2/update.sh amy 120; [ "$(/srv/lab/g2/show.sh | cut -d" " -f1 | paste -sd,)" = "kim,zed,amy,bob" ]'),
      chk('보여 주는 점수는 그대로다', CHK2 + '[ "$(/srv/lab/g2/show.sh | paste -sd,)" = "kim 120,zed 100,amy 100,bob 100" ]'),
      chk('show.sh 는 그대로다', f'[ "$(md5sum < /srv/lab/g2/show.sh)" = "$(echo {base64.b64encode(SHOW2.encode()).decode()} | base64 -d | md5sum)" ]')])

# 3 겹치지 않는 짧은 코드
ISSUE3 = (f"#!/bin/sh\n# 짧은 링크 코드 발급. 서버 여러 대가 동시에 부른다. 사용: issue.sh 긴URL\nR=\"{R}\"\n"
          "n=$($R get counter)\n"
          "n=$(( ${n:-0} + 1 ))\n"
          "sleep 0.0$(od -An -tu1 -N1 /dev/urandom | tr -d ' ' | cut -c1)   # 다른 일\n"
          "$R set counter $n >/dev/null\n"
          "# 번호를 62진수(0-9a-zA-Z)로 바꿔 짧게 만든다\n"
          "A=0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ\n"
          "c=\"\"; while [ $n -gt 0 ]; do c=$(echo $A | cut -c$(( n % 62 + 1 )))$c; n=$(( n / 62 )); done\n"
          "$R set \"code:$c\" \"$1\" >/dev/null\n"
          "echo $c\n")
S3 = up('g3', [('issue.sh', ISSUE3)], f"{R} set counter $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') + 3844 )) >/dev/null")
CHK3 = ("o=/tmp/.c$$; for s in 1 2 3 4 5; do ( for i in 1 2 3 4 5 6 7 8; do /srv/lab/g3/issue.sh https://example.com/$s/$i; done > $o.$s ) & done; wait; "
        "cat $o.1 $o.2 $o.3 $o.4 $o.5 > $o; rm -f $o.1 $o.2 $o.3 $o.4 $o.5; ")
b.nt('여러 서버가 동시에 발급해도 겹치지 않는 짧은 코드',
     '`/srv/lab/g3/issue.sh 긴URL` 은 Redis 의 `counter` 를 하나 늘린 번호를 62진수로 바꿔 짧은 코드로 쓰고, `code:코드` 에 원래 URL 을 저장합니다. '
     '서버 여러 대가 동시에 부르자 **같은 코드가 두 번 나와** 앞 링크가 다른 URL 로 덮였습니다.\n\n'
     '`issue.sh` 를 고쳐서 동시에 몇 번을 불러도 코드가 겹치지 않게 하세요. 코드는 계속 62진수 모양이고, `code:코드` 에 그 URL 이 들어 있어야 합니다.',
     '지금은 읽기(`GET`)와 쓰기(`SET`)가 따로라 그 사이에 다른 서버가 같은 값을 읽습니다. 하나 늘리고 그 값을 돌려주는 일을 한 번에 하는 Redis 명령이 있습니다. 바꾼 뒤 `GET`·`SET counter` 줄은 필요 없습니다.',
     "sed -i 's/^n=\\$(\\$R get counter)$/n=$($R incr counter)/; /^n=\\$(( \\${n:-0} + 1 ))$/d; /set counter/d' /srv/lab/g3/issue.sh\ncat /srv/lab/g3/issue.sh\n"
     "for s in 1 2 3; do /srv/lab/g3/issue.sh https://example.com/$s & done; wait\n\n"
     "# INCR 는 서버 안에서 한 번에 늘리고 돌려줘 두 요청이 같은 번호를 받을 수 없다. 번호가 차례대로라 다음 코드를 짐작할 수 있다는 점은 남는다(필요하면 섞는다)",
     S3,
     [chk('동시에 40번 발급해도 코드가 겹치지 않는다', CHK3 + '[ "$(grep -c . $o)" = 40 ] && [ "$(sort -u $o | grep -c .)" = 40 ]; r=$?; rm -f $o; [ $r = 0 ]'),
      chk('코드가 62진수 모양이고 저장한 URL 이 맞다', CHK3 + 'n=0; while read c; do echo "$c" | grep -qxE "[0-9a-zA-Z]+" || break; ' + R + ' get "code:$c" | grep -q "^https://example.com/" || break; n=$((n+1)); done < $o; rm -f $o; [ $n = 40 ]')])

# 4 팔로워 많은 사람은 쓸 때 펼치지 않기
POST4 = (f"#!/bin/sh\n# 글 올리기: 팔로워마다 피드(feed:팔로워) 앞에 글 번호를 넣는다(쓸 때 펼치기). 사용: post.sh 작성자 글번호\nR=\"{R}\"\n"
         "$R smembers followers:$1 | awk -v p=\"$2\" '{print \"LPUSH feed:\" $1 \" \" p}' | $R >/dev/null\n")
READ4 = (f"#!/bin/sh\n# 피드 읽기: 내 피드 + 내가 팔로우하는 유명인의 글(celeb:작성자)을 합쳐 최신 10개. 글 번호가 클수록 최신. 사용: read.sh 사용자\nR=\"{R}\"\n"
         "{ $R lrange feed:$1 0 99; for c in $($R smembers following:$1); do $R lrange celeb:$c 0 99; done; } | grep . | sort -rn | head -10\n")
S4 = up('g4', [('post.sh', POST4), ('read.sh', READ4)], r'''R="''' + R + r'''"
{ for i in $(seq 1 3000); do echo "SADD followers:star u$i"; echo "SADD following:u$i star"; done
  for i in 1 2 3 4 5; do echo "SADD followers:mina u$i"; echo "SADD following:u$i mina"; done; } | $R >/dev/null
''')
b.nt('팔로워가 아주 많은 사람의 글은 읽을 때 합치기',
     '`/srv/lab/g4/post.sh 작성자 글번호` 는 글을 쓸 때 팔로워마다 피드(`feed:팔로워`)에 글 번호를 넣습니다. 팔로워가 3000명인 `star` 가 글 하나를 쓰면 쓰기가 3000번 일어납니다. '
     '`read.sh 사용자` 는 이미 "내 피드 + 내가 팔로우하는 사람의 `celeb:작성자` 목록" 을 합쳐 보여 주게 되어 있습니다.\n\n'
     '`post.sh` 를 고쳐서 **팔로워가 1000명 이상인 작성자**는 팔로워 피드에 넣지 말고 자기 목록 `celeb:작성자` 앞에 한 번만 넣게 하세요. 팔로워가 적은 작성자는 지금처럼 피드에 넣습니다. 어느 쪽이든 `read.sh` 로 읽으면 글이 보여야 합니다.',
     '팔로워 수는 `SCARD followers:작성자` 로 셉니다. 1000 이상이면 `LPUSH celeb:작성자 글번호` 하고 끝내고, 아니면 원래 줄을 실행하세요.',
     "cat > /srv/lab/g4/post.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6421\"\nif [ \"$($R scard followers:$1)\" -ge 1000 ]; then\n  $R lpush celeb:$1 \"$2\" >/dev/null\nelse\n  $R smembers followers:$1 | awk -v p=\"$2\" '{print \"LPUSH feed:\" $1 \" \" p}' | $R >/dev/null\nfi\nEOF\n"
     "/srv/lab/g4/post.sh star 101; /srv/lab/g4/post.sh mina 102; /srv/lab/g4/read.sh u3\n\n"
     "# 쓸 때 펼치기는 읽기가 빠르지만 팔로워가 많으면 쓰기가 폭발한다. 유명인만 읽을 때 합치기로 바꾸는 섞은 방식이 흔하다. 대신 읽을 때 일이 조금 늘어난다",
     S4,
     [chk('star 의 글은 피드에 펼치지 않고 celeb:star 에 한 번 들어간다',
          f'p=$(( $({R} incr postseq) + 100000000 )); /srv/lab/g4/post.sh star $p; [ "$({R} lindex celeb:star 0)" = "$p" ] && [ "$({R} lrange celeb:star 0 -1 | grep -cx $p)" = 1 ] && ! {R} lrange feed:u2999 0 -1 | grep -qx $p && ! {R} lrange feed:u1 0 -1 | grep -qx $p'),
      chk('팔로워가 딱 1000명이면 celeb 목록, 999명이면 피드로 간다',
          f'{R} del followers:e1000 followers:e999 celeb:e1000 celeb:e999 feed:x1 >/dev/null; {{ for i in $(seq 1 1000); do echo "SADD followers:e1000 x$i"; [ $i -lt 1000 ] && echo "SADD followers:e999 x$i"; done; }} | {R} >/dev/null; '
          f'p=$(( $({R} incr postseq) + 100000000 )); /srv/lab/g4/post.sh e1000 $p; [ "$({R} lindex celeb:e1000 0)" = "$p" ] && ! {R} lrange feed:x1 0 -1 | grep -qx $p && '
          f'/srv/lab/g4/post.sh e999 $((p+1)); [ "$({R} lindex feed:x1 0)" = "$((p+1))" ] && [ "$({R} exists celeb:e999)" = 0 ]'),
     chk('팔로워가 적은 mina 의 글은 팔로워 피드마다 들어간다',
          f'p=$(( $({R} incr postseq) + 100000000 )); /srv/lab/g4/post.sh mina $p; for i in 1 2 3 4 5; do [ "$({R} lindex feed:u$i 0)" = "$p" ] || exit 1; done; ! {R} exists celeb:mina | grep -qx 1'),
      chk('read.sh 로 두 사람의 글이 모두 보인다',
          f'a=$(( $({R} incr postseq) + 100000000 )); {R} incr postseq >/dev/null; /srv/lab/g4/post.sh star $a; c=$((a+1)); /srv/lab/g4/post.sh mina $c; [ "$(/srv/lab/g4/read.sh u4 | head -2 | paste -sd,)" = "$c,$a" ] && /srv/lab/g4/read.sh u2000 | grep -qx $a')])

b.choice('짧은 링크 코드를 INCR 로 매길 때 남는 걱정',
         '짧은 링크 코드를 Redis `INCR` 번호를 62진수로 바꿔 만들기로 했습니다. 겹침은 사라졌습니다. 이 방식에 남는 걱정으로 가장 알맞은 것은?',
         '코드를 받은 사람이 자기 코드에서 무엇을 알아낼 수 있을지 생각해 보세요.',
         ['코드가 차례대로라 앞뒤 코드를 짐작해 남의 링크를 훑어볼 수 있다', '동시에 부르면 여전히 같은 번호가 나올 수 있다', '62진수로 바꾸면 길이가 오히려 길어진다', 'INCR 은 1초에 한 번만 부를 수 있다'], 0,
         'INCR 은 원자적이라 겹치지 않지만 번호가 1씩 늘어 코드가 예측 가능합니다. 비공개 링크라면 번호를 섞어(예: 곱셈 역원·암호화) 바꾸거나 무작위 코드를 쓰고 충돌을 확인합니다. 62진수는 10진수보다 짧고, INCR 은 초당 수만 번도 가능합니다.')

b.fill('내 앞뒤 순위 꺼내기',
       '내 순위(0부터 센 값)가 `r` 일 때, 내 위로 두 명부터 아래로 두 명까지 다섯 명을 꺼내는 명령의 빈칸을 고르세요.',
       '점수가 높은 쪽부터 순위 범위로 꺼내는 명령입니다. 범위는 양 끝을 포함합니다.',
       'redis-cli {0} board $((r - 2)) $((r + 2))',
       ['ZREVRANGE', 'ZRANGEBYSCORE', 'ZREVRANK', 'LRANGE'], [0],
       '`ZREVRANGE 키 시작 끝` 은 높은 점수부터 센 순위 범위로 멤버를 꺼냅니다. `ZRANGEBYSCORE` 는 순위가 아니라 점수 범위, `ZREVRANK` 는 멤버 하나의 순위를 돌려주고, `LRANGE` 는 리스트용입니다. 1등 근처라 `r - 2` 가 음수가 되면 끝에서부터 세는 뜻이 되니 0으로 맞춰야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 점수를 크게 부풀리고(10억을 곱함) 먼저 온 사람일수록 큰 값을 더한다. 점수가 같으면 먼저 온 사람이 위로 간다
```edit /srv/lab/g2/update.sh
 R="redis-cli -p 6421"
-$R hset score "$1" "$2" >/dev/null       # 화면에 보여 줄 점수
-$R zadd board2 "$2" "$1" >/dev/null      # 순위용
+$R hset score "$1" "$2" >/dev/null
+n=$($R incr seq)
+$R zadd board2 $(( $2 * 1000000000 + 1000000000 - n )) "$1" >/dev/null
```

/srv/lab/g2/update.sh zed 100; /srv/lab/g2/update.sh amy 100; /srv/lab/g2/show.sh

# 같은 점수의 멤버는 Redis 가 이름(사전 순)으로 정한다. 점수 하나에 두 기준을 섞어 담는 것이 흔한 방법이고, 보여 줄 점수는 따로 두거나 나눠서 되돌린다''',
    3: '''# 읽고 더해 쓰는 세 단계를 INCR 한 번으로 바꾼다. 동시에 불러도 서로 다른 번호를 받는다
```edit /srv/lab/g3/issue.sh
 R="redis-cli -p 6421"
-n=$($R get counter)
-n=$(( ${n:-0} + 1 ))
+n=$($R incr counter)
 sleep 0.0$(od -An -tu1 -N1 /dev/urandom | tr -d ' ' | cut -c1)   # 다른 일
-$R set counter $n >/dev/null
 # 번호를 62진수(0-9a-zA-Z)로 바꿔 짧게 만든다
```

cat /srv/lab/g3/issue.sh
for s in 1 2 3; do /srv/lab/g3/issue.sh https://example.com/$s & done; wait

# INCR 는 서버 안에서 한 번에 늘리고 돌려줘 두 요청이 같은 번호를 받을 수 없다. 번호가 차례대로라 다음 코드를 짐작할 수 있다는 점은 남는다(필요하면 섞는다)''',
    4: '''# 팔로워가 1000명 이상이면 피드마다 넣지 말고 작성자의 목록(celeb:작성자)에 한 번만 넣는다
```edit /srv/lab/g4/post.sh
 R="redis-cli -p 6421"
-$R smembers followers:$1 | awk -v p="$2" '{print "LPUSH feed:" $1 " " p}' | $R >/dev/null
+if [ "$($R scard followers:$1)" -ge 1000 ]; then
+  $R lpush celeb:$1 "$2" >/dev/null
+else
+  $R smembers followers:$1 | awk -v p="$2" '{print "LPUSH feed:" $1 " " p}' | $R >/dev/null
+fi
```

/srv/lab/g4/post.sh star 101; /srv/lab/g4/post.sh mina 102; /srv/lab/g4/read.sh u3

# 쓸 때 펼치기는 읽기가 빠르지만 팔로워가 많으면 쓰기가 폭발한다. 유명인만 읽을 때 합치기로 바꾸는 섞은 방식이 흔하다. 대신 읽을 때 일이 조금 늘어난다'''
})

if __name__ == '__main__':
    preview(b)
