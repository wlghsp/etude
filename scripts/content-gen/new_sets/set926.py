import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 926: 목록 나눠 보기와 ID 첫 실습 (시스템 설계 단원 98, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 7번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄(1·2번은 짧은 스크립트).
# Redis 6496(1번 글 목록), 6497(3번 순번). 샌드박스 etude-linux: sh=dash, redis-server 6.0(ZRANGE BYSCORE 는 6.2 부터라 ZREVRANGEBYSCORE 를 씀), python3·jq 없음, awk 는 mawk(큰 수 %d 금지).
# 비교한 세트:
#  - 506:8(OFFSET 을 키셋 SQL 로)·657:3(동점일 때 ORDER BY 에 id): SQL 쿼리다. 1번은 Redis 정렬 집합에서 "쪽 번호" 커서를 "마지막 점수" 커서로 바꾸고, 채점이 쪽 사이에 새 글을 넣고 글을 지운다. 2번은 파일 목록 API 의 커서 모양(시각:번호)과 다음 쪽 조건을 다룬다.
#  - 1084:5(분 단위 정렬 집합 합치기)·1085:6(ZADD NX): 정렬 집합을 세기·중복 막기에 쓴다. 1번은 점수 범위 조회(ZREVRANGEBYSCORE ... LIMIT)로 쪽을 나눈다.
#  - 1058:3(Redis INCR 로 겹치지 않는 짧은 코드)·1118:3(두 샤드 AUTO_INCREMENT 겹침)·91:9(auto_increment_offset): 중앙 카운터·DB 대역이다. 3번은 서버마다 따로 세는 순번은 그대로 두고, ID 의 비트 자리에 서버 번호를 넣는 것이 중심이다.
#  - 924·925(같은 단원 퀴즈): 924:1·2, 925:2 의 판단을 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
# 새 각도: 1 쪽 번호 대신 마지막 점수 커서 2 같은 시각의 글이 쪽 경계에 걸릴 때 시각:번호 커서 3 시간순 ID 에 서버 번호 자리
# 학습자는 root. 경로는 모두 절대 경로. 채점은 시각·번호를 매번 바꿔 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def stop(port):
    return f"redis-cli -p {port} shutdown nosave >/dev/null 2>&1; i=0; while redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; "

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

P1, P3 = 6496, 6497
R1, R3 = f'redis-cli -p {P1}', f'redis-cli -p {P3}'

b = SetBuilder(926, '목록 나눠 보기와 ID 첫 실습: 다음 쪽에 또 나오는 글, 같은 초에 올라온 글, 두 서버가 같은 ID',
               'Redis 정렬 집합에서 쪽 번호로 자르는 새 글 목록, 작성 시각만 커서에 넣어 같은 시각의 글을 건너뛰는 목록, 서버 번호 없이 만드는 시간순 ID 를 직접 겪습니다. '
               '마지막으로 본 글의 점수를 커서로 주고, 커서를 "시각:번호" 로 바꾸고, ID 에 서버 번호 자리를 넣어 고칩니다.',
               'linux', '시스템 설계', 98, 926, '📜',
               [{"title": "Redis 명령: ZREVRANGEBYSCORE", "url": "https://redis.io/docs/latest/commands/zrevrangebyscore/"},
                {"title": "Slack Engineering: Evolving API Pagination at Slack", "url": "https://slack.engineering/evolving-api-pagination-at-slack/"},
                {"title": "X(Twitter) 블로그: Announcing Snowflake", "url": "https://blog.x.com/engineering/en_us/a/2010/announcing-snowflake"}], 926)
b.use_case = '목록 API 의 다음 쪽을 커서로 주고 동점을 깨며, 여러 서버가 겹치지 않는 시간순 ID 를 만들게 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 쪽 번호 대신 마지막 점수
PAGE1 = ("#!/bin/sh\n# 새 글 목록 API 의 한 쪽. 최신 글부터 5개의 글 번호를 한 줄씩 찍고, 5개를 채웠으면 끝에 \"next 커서\" 를 찍는다.\n"
         "# 앱은 받은 커서를 그대로 다음 요청에 넘긴다. 첫 쪽은 커서 없이 부른다. 사용: page.sh [커서]\n"
         f"R=\"{R1}\"\n"
         "c=${1:-0}\n"
         "$R zrevrange feed $c $((c + 4)) withscores | paste -d' ' - - | awk -v c=$c '{print $1; n++} END{if (n == 5) print \"next\", c + 5}'\n")
W1 = '/srv/lab/p1/page.sh'
# 글 23개: 점수 = 올린 시각(밀리초, 글마다 다름), 글 번호는 매번 다른 앞자리
SEED1 = (f"{R1} del feed >/dev/null; b=$(( 1700000000000 + 1$(date +%N) % 100000 * 1000 )); k=$(( 1$(date +%N) % 900 + 100 )); "
         f"awk -v b=$b -v k=$k 'BEGIN{{for (i = 1; i <= 23; i++) printf \"ZADD feed %.0f n%d%03d\\n\", b + i * 1000 + i % 7, k, i}}' | {R1} >/dev/null; ")
IDS1 = "grep -v '^next '"
CUR1 = "awk '$1 == \"next\" {print $2}'"
S1 = up('p1', [('page.sh', PAGE1)], start(P1) + SEED1)
b.nt('아래로 넘기는 사이 새 글이 올라오면 방금 본 글이 다음 쪽에 또 나온다',
     f'`{W1}` 를 고쳐서 **커서가 "지금까지 본 개수" 대신 "마지막으로 보여 준 글의 점수" 가 되게** 하세요. 다음 쪽은 그 점수보다 작은(더 오래된) 글 5개입니다. 출력 모양(글 번호 줄들, 5개를 채웠으면 끝에 `next 커서`)은 그대로입니다.\n\n'
     f'- 글 목록은 Redis 정렬 집합 `feed` 이고, 점수는 올린 시각(밀리초, 글마다 다름), 값은 글 번호입니다. 점수가 큰 글이 최신입니다.\n'
     f'- 지금 상태 확인: `{W1}; {R1} zadd feed 9999999999999 new1 9999999999998 new2; {W1} 5` (두 번째 쪽 첫머리에 첫 쪽에서 본 글이 또 나옵니다. 확인한 뒤 `{R1} zrem feed new1 new2` 로 지우세요)\n'
     '- 채점은 글을 새로 만들고, 쪽 사이에 새 글을 넣거나 본 글(마지막으로 본 글 포함)을 지운 뒤 다음 쪽을 받아 봅니다.',
     f'`ZREVRANGEBYSCORE 키 최대 최소 WITHSCORES LIMIT 0 5` 는 점수가 최대~최소 사이인 것을 큰 점수부터 5개 줍니다. 최대 앞에 `(` 를 붙이면(`"(1700000000123"`) 그 값은 빼고, 첫 쪽은 최대를 `+inf` 로 둡니다. 커서는 awk 에서 마지막 줄의 둘째 칸(점수)을 기억해 두었다가 찍으면 됩니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{R1}\"\n"
     "c=${1:-+inf}\n"
     "$R zrevrangebyscore feed \"($c\" -inf withscores limit 0 5 | paste -d' ' - - | awk '{print $1; n++; s = $2} END{if (n == 5) print \"next\", s}'\n"
     "EOF\n"
     f"c=$({W1} | tail -1 | cut -d' ' -f2); {R1} zadd feed 9999999999999 new1 >/dev/null; {W1} $c; {R1} zrem feed new1\n\n"
     "# 쪽 번호는 \"앞에서 몇 개 건너뛸지\" 라서 그 사이 앞에 글이 늘거나 줄면 밀리거나 당겨진다. 마지막으로 본 값보다 뒤를 달라고 하면 앞쪽이 바뀌어도 이어진다",
     S1, [chk('쪽 사이에 새 글이 올라와도 다음 쪽에 이미 본 글이 나오지 않는다',
              SEED1 + f'want=$({R1} zrevrange feed 5 9 | tr "\\n" " "); o=$({W1}); c=$(echo "$o" | {CUR1}); '
              f'{R1} zadd feed 9999999999991 x1 9999999999992 x2 9999999999993 x3 >/dev/null; got=$({W1} "$c" | {IDS1} | tr "\\n" " "); [ -n "$c" ] && [ "$got" = "$want" ]'),
          chk('쪽 사이에 첫 쪽의 글이 마지막으로 본 글까지 지워져도 다음 쪽에서 건너뛰는 글이 없다',
              SEED1 + f'want=$({R1} zrevrange feed 5 9 | tr "\\n" " "); o=$({W1}); c=$(echo "$o" | {CUR1}); '
              f'{R1} zrem feed $(echo "$o" | {IDS1} | head -2) $(echo "$o" | {IDS1} | tail -1) >/dev/null; got=$({W1} "$c" | {IDS1} | tr "\\n" " "); [ -n "$c" ] && [ "$got" = "$want" ]'),
          chk('끝까지 넘기면 모든 글이 한 번씩 나오고 마지막 쪽에는 커서가 없다',
              SEED1 + f'want=$({R1} zrevrange feed 0 -1 | tr "\\n" " "); all=""; c=""; n=0; last=""; '
              f'while [ $n -lt 8 ]; do if [ -z "$c" ] && [ $n -gt 0 ]; then break; fi; o=$({W1} $c); last="$o"; all="$all$(echo "$o" | {IDS1} | tr "\\n" " ")"; c=$(echo "$o" | {CUR1}); n=$((n+1)); done; '
              f'[ "$all" = "$want" ] && [ $n = 5 ] && [ "$(echo "$last" | {IDS1} | wc -l)" = 3 ]')])

# ---------------------------------------------------------------- 2 같은 시각의 글: 시각:번호 커서
PAGE2 = ("#!/bin/sh\n# 글 목록 API 의 한 쪽. posts.txt 에서 5개의 글 번호를 찍고, 5개를 채웠으면 끝에 \"next 커서\" 를 찍는다. 첫 쪽은 커서 없이 부른다. 사용: page.sh [커서]\n"
         "# posts.txt 는 한 줄에 \"시각 글번호\" 이고, 시각이 큰 것부터, 시각이 같으면 글번호가 큰 것부터 정렬돼 있다.\n"
         "F=/srv/lab/p2/posts.txt\n"
         "c=${1:-9999999999}\n"
         "awk -v t=$c '$1 < t' $F | head -5 | awk '{print $2; n++; t = $1} END{if (n == 5) print \"next\", t}'\n")
W2 = '/srv/lab/p2/page.sh'
F2 = '/srv/lab/p2/posts.txt'
# 글 19개. 같은 시각 묶음이 2~7개라 쪽 경계(5개)에 걸리고, 한 쪽보다 큰 묶음도 있다. 글번호는 묶음마다 크기가 뒤섞여 글번호만으로는 순서를 알 수 없다
SEED2 = (f"t=$(( 1700000000 + 1$(date +%N) % 100000 )); k=$(( 1$(date +%N) % 900 + 100 )); "
         f"awk -v t=$t -v k=$k 'BEGIN{{split(\"3 4 7 2 3\", g, \" \"); split(\"5 9 2 7 4\", h, \" \"); for (j = 1; j <= 5; j++) {{ for (i = 0; i < g[j]; i++) print t, k * 1000 + h[j] * 10 - i * 2; t -= 1 + j % 2 }}}}' > {F2}; ")
IDS2 = "grep -v '^next '"
CUR2 = "awk '$1 == \"next\" {print $2}'"
WALK2 = (f'all=""; c=""; n=0; while [ $n -lt 8 ]; do if [ -z "$c" ] && [ $n -gt 0 ]; then break; fi; o=$({W2} $c); all="$all$(echo "$o" | {IDS2} | tr "\\n" " ")"; c=$(echo "$o" | {CUR2}); n=$((n+1)); done; ')
S2 = up('p2', [('page.sh', PAGE2)], SEED2)
b.nt('같은 시각에 올라온 글이 쪽 경계에 걸리면 목록에서 빠진다',
     f'`{W2}` 를 고쳐서 **커서를 `시각:글번호` 로 주고, 다음 쪽은 "시각이 더 작거나, 시각이 같으면 글번호가 더 작은" 글 5개가 되게** 하세요. 그래야 같은 시각의 글이 쪽 경계에 걸려도 빠지지 않습니다.\n\n'
     f'- `{F2}` 는 한 줄에 `시각 글번호` 이고 이미 목록 순서(시각이 큰 것부터, 같으면 글번호가 큰 것부터)로 정렬돼 있습니다. 글번호는 글마다 다릅니다.\n'
     f'- 지금 상태 확인: `cat {F2}; {W2}; {W2} 시각` (커서로 받은 시각과 같은 시각의 남은 글이 둘째 쪽에 나오지 않습니다)\n'
     '- 출력 모양(글번호 줄들, 5개를 채웠으면 끝에 `next 커서`)은 그대로이고, 커서만 `시각:글번호` 입니다. 채점은 같은 시각의 글 묶음 크기를 바꿔 가며 끝까지 넘겨 봅니다.',
     '커서 `1700000000:12345` 는 `${1%%:*}` 로 앞(시각), `${1#*:}` 로 뒤(글번호)를 꺼냅니다. awk 조건은 `$1 < t || ($1 == t && $2 < i)` 처럼 쓰고, 마지막 줄의 `$1 ":" $2` 를 다음 커서로 찍습니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     "F=/srv/lab/p2/posts.txt\n"
     "t=9999999999; i=0\n"
     "[ -n \"$1\" ] && { t=${1%%:*}; i=${1#*:}; }\n"
     "awk -v t=$t -v i=$i '$1 < t || ($1 == t && $2 < i)' $F | head -5 | awk '{print $2; n++; c = $1 \":\" $2} END{if (n == 5) print \"next\", c}'\n"
     "EOF\n"
     f"{W2}; {W2} $({W2} | tail -1 | cut -d' ' -f2)\n\n"
     "# 정렬 값이 같은 글끼리의 순서를 유일한 값(글번호)으로 정하고, 커서에 둘을 함께 넣어야 쪽 경계의 동점 글이 빠지거나 겹치지 않는다",
     S2, [chk('끝까지 넘기면 모든 글이 목록 순서대로 한 번씩 나온다',
              SEED2 + f'want=$(cut -d" " -f2 {F2} | tr "\\n" " "); ' + WALK2 + '[ "$all" = "$want" ]'),
          chk('다음 쪽 커서가 그 쪽 마지막 글의 시각:글번호 이다',
              SEED2 + f'c=$({W2} | {CUR2}); [ "$c" = "$(sed -n 5p {F2} | tr " " :)" ] && c2=$({W2} "$c" | {CUR2}) && [ "$c2" = "$(sed -n 10p {F2} | tr " " :)" ]'),
          chk('한 쪽보다 큰 같은 시각 묶음도 빠짐없이 넘어간다',
              f"t=$(( 1700000000 + 1$(date +%N) % 100000 )); awk -v t=$t 'BEGIN{{print t + 1, 500; for (i = 0; i < 12; i++) print t, 800 - i * 3; print t - 1, 950}}' > {F2}; "
              f'want=$(cut -d" " -f2 {F2} | tr "\\n" " "); ' + WALK2 + '[ "$all" = "$want" ]')])

# ---------------------------------------------------------------- 3 서버 번호 자리
NEWID3 = ("#!/bin/sh\n# 시간순 ID 하나를 찍는다. 서버마다 SERVER(0~1023)를 다르게 주고 돌린다. 사용: SERVER=번호 newid.sh\n"
          "# 순번은 서버마다 Redis 의 seq:서버번호 로 따로 센다(0~4095 를 돌아가며 씀). 한 서버가 같은 밀리초에 4096 개를 넘게 만들지 않는다고 본다.\n"
          f"R=\"{R3}\"\n"
          "S=${SERVER:?SERVER 가 필요합니다}\n"
          "ms=$(date +%s%3N)\n"
          "seq=$(( $($R incr seq:$S) % 4096 ))\n"
          "echo $(( ms * 4096 + seq ))\n")
W3 = '/srv/lab/p3/newid.sh'
S3 = up('p3', [('newid.sh', NEWID3)], start(P3))
b.nt('두 서버가 같은 밀리초에 같은 ID 를 만든다',
     f'`{W3}` 를 고쳐서 **ID = 밀리초 × 4194304 + 서버 번호 × 4096 + 순번** 이 되게 하세요. 밀리초 뒤에 서버 번호 10비트(0~1023), 그 뒤에 순번 12비트(0~4095)를 두는 모양입니다.\n\n'
     '- 지금은 밀리초 뒤에 순번만 붙여서, 서버마다 따로 세는 순번이 같은 값일 때 같은 밀리초에 두 서버가 같은 ID 를 냅니다.\n'
     f'- 지금 상태 확인: `{R3} set seq:1 0; {R3} set seq:2 0; SERVER=1 {W3} & SERVER=2 {W3}; wait` (같은 밀리초에 걸리면 같은 ID 가 두 번 나옵니다)\n'
     '- 채점은 여러 서버 번호로 동시에 만들고, ID 를 풀어 밀리초·서버 번호·순번이 맞는지 봅니다.',
     '4194304 는 2의 22제곱(서버 10비트 + 순번 12비트), 4096 은 2의 12제곱입니다. 마지막 `echo` 줄의 셈에 `S * 4096` 을 더하고 밀리초에 곱하는 수를 바꾸면 됩니다. dash 의 `$(( ))` 는 64비트 정수로 셈합니다.',
     f"sed -i 's/ms \\* 4096 + seq/ms * 4194304 + S * 4096 + seq/' {W3}\n"
     f"tail -1 {W3}; SERVER=1 {W3}; SERVER=2 {W3}\n\n"
     "# 여러 서버가 묻지 않고 ID 를 만들려면, 서버마다 겹치지 않는 자리(서버 번호)를 ID 안에 둔다. 앞자리가 시각이라 ID 순서는 만든 순서와 대략 같다. 유닉스 밀리초를 그대로 2^22 배 하면 2039년쯤 64비트를 넘으니, 실제로는 서비스 시작 시각 같은 기준을 빼서 쓴다",
     S3, [chk('ID 를 풀면 만든 밀리초, 서버 번호, 순번이 나온다',
              f'{R3} set seq:700 41 >/dev/null; s=$(date +%s%3N); id=$(SERVER=700 {W3}); e=$(date +%s%3N); m=$((id / 4194304)); '
              '[ $m -ge $s ] && [ $m -le $e ] && [ $((id / 4096 % 1024)) = 700 ] && [ $((id % 4096)) = 42 ]'),
          chk('서버 번호 0 과 1023, 순번 4095 도 제자리에 들어간다',
              f'{R3} set seq:1023 4094 >/dev/null; {R3} set seq:0 9 >/dev/null; a=$(SERVER=1023 {W3}); z=$(SERVER=0 {W3}); '
              '[ $((a / 4096 % 1024)) = 1023 ] && [ $((a % 4096)) = 4095 ] && [ $((z / 4096 % 1024)) = 0 ] && [ $((z % 4096)) = 10 ] && [ $((a / 4194304)) -le $((z / 4194304)) ]'),
          chk('두 서버가 동시에 만든 ID 가 겹치지 않는다',
              f'{R3} set seq:3 0 >/dev/null; {R3} set seq:5 0 >/dev/null; rm -f /tmp/p3.a /tmp/p3.b; '
              f'(for i in $(seq 1 60); do SERVER=3 {W3}; done > /tmp/p3.a) & (for i in $(seq 1 60); do SERVER=5 {W3}; done > /tmp/p3.b) & wait; '
              '[ "$(cat /tmp/p3.a /tmp/p3.b | sort -u | wc -l)" = 120 ] && [ "$(while read i; do echo $((i / 4096 % 1024)); done < /tmp/p3.a | sort -u)" = 3 ] && sort -c -n /tmp/p3.a')])

# 4
b.choice('커서로 넘기는 동안 올라온 새 글은 어디에 보일까',
         '1번 실습처럼 새 글 목록을 커서로 바꿨습니다. 사용자가 1쪽을 보는 사이 새 글 3개가 올라왔고, 커서로 받은 다음 쪽에는 그 글들이 나오지 않습니다(더 오래된 글만 나옵니다). 사용자는 읽던 자리를 잃지 않아야 하고, 새 글이 올라왔다는 것도 알아야 합니다. 어떻게 할까요?',
         '커서는 "그보다 뒤" 만 줍니다. 앞쪽에 생긴 글은 어느 방향으로 받아야 할까요?',
         ['위에 "새 글 3개" 를 띄우고, 누르면 첫 글보다 새 글만 받아 위에 붙인다',
          '다음 쪽을 줄 때 그 사이 올라온 새 글도 섞어, 시각 순서에 맞춰 끼워 넣어 준다',
          '새 글이 올라오면 앱이 보던 자리를 버리고 첫 쪽부터 다시 받아 맨 위로 옮긴다',
          '커서를 다시 쪽 번호로 되돌려, 새 글이 들어오면 자연히 뒤쪽 쪽에 섞여 나오게 한다'], 0,
         '아래로 넘기는 커서는 마지막으로 본 글보다 오래된 글만 주므로, 새 글은 반대 방향(지금 맨 위 글보다 새것)으로 따로 받아 위에 붙입니다. 읽던 자리는 그대로이고 새 글은 알림으로 알 수 있습니다. '
         '다음 쪽에 섞는 방법은 순서 약속이 없는 추천 피드에서나 쓰고, 최신순 목록에서는 이미 지나간 위쪽에 있어야 할 글이 아래에 나와 순서가 깨집니다. 첫 쪽으로 옮기는 방법은 시세판이나 실시간 순위처럼 맨 위만 의미 있는 화면에 맞지만, 여기서는 읽던 자리를 잃습니다. 쪽 번호로 되돌리면 새 글만큼 밀려 이미 본 글이 다음 쪽에 다시 나오고(1번 실습의 문제), 거의 바뀌지 않는 목록에서나 씁니다.')
# 5
b.fill('그 점수는 빼고 더 작은 점수만', f'1번 실습처럼 커서 점수 `1700000000123` 보다 작은 글만 가져오려 합니다. 커서와 같은 점수의 글(이미 보여 준 마지막 글)은 빼야 합니다. 빈칸에 들어갈 기호를 고르세요.',
       '점수 범위의 한쪽 끝을 "포함하지 않음" 으로 만드는 기호입니다.',
       f'{R1} zrevrangebyscore feed {{0}}1700000000123 -inf limit 0 5', ['(', '[', '<', '!'], [0],
       'Redis 의 점수 범위에서 값 앞에 `(` 를 붙이면 그 값은 빼고(열린 구간) 셉니다. `(1700000000123 -inf` 는 "1700000000123 보다 작은 모든 점수" 입니다. 기호 없이 쓰면 그 값도 포함해 이미 본 마지막 글이 다음 쪽에 또 나옵니다. '
       '`[` 는 ZRANGEBYLEX 같은 사전순 범위에서 "포함" 을 뜻하고 점수 범위에서는 오류(`min or max is not a float`)이며, `<`·`!` 는 따옴표로 감싸 넘기면 점수로 읽지 못해 같은 오류가 납니다(감싸지 않으면 셸이 `<` 를 리다이렉트로 읽습니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 몇 번째인지 대신 마지막으로 본 글의 점수(시각)를 커서로 쓴다. 괄호 ( 는 그 점수를 빼고 그보다 작은 것부터라는 뜻이다
```edit /srv/lab/p1/page.sh
 R="redis-cli -p 6496"
-c=${1:-0}
-$R zrevrange feed $c $((c + 4)) withscores | paste -d' ' - - | awk -v c=$c '{print $1; n++} END{if (n == 5) print "next", c + 5}'
+c=${1:-+inf}
+$R zrevrangebyscore feed "($c" -inf withscores limit 0 5 | paste -d' ' - - | awk '{print $1; n++; s = $2} END{if (n == 5) print "next", s}'
```

c=$(/srv/lab/p1/page.sh | tail -1 | cut -d' ' -f2); redis-cli -p 6496 zadd feed 9999999999999 new1 >/dev/null; /srv/lab/p1/page.sh $c; redis-cli -p 6496 zrem feed new1

# 쪽 번호는 "앞에서 몇 개 건너뛸지" 라서 그 사이 앞에 글이 늘거나 줄면 밀리거나 당겨진다. 마지막으로 본 값보다 뒤를 달라고 하면 앞쪽이 바뀌어도 이어진다''',
    2: '''# 커서에 시각과 글 번호를 함께 넣고, 시각이 같으면 글 번호가 더 작은 것부터 읽는다
```edit /srv/lab/p2/page.sh
 F=/srv/lab/p2/posts.txt
-c=${1:-9999999999}
-awk -v t=$c '$1 < t' $F | head -5 | awk '{print $2; n++; t = $1} END{if (n == 5) print "next", t}'
+t=9999999999; i=0
+[ -n "$1" ] && { t=${1%%:*}; i=${1#*:}; }
+awk -v t=$t -v i=$i '$1 < t || ($1 == t && $2 < i)' $F | head -5 | awk '{print $2; n++; c = $1 ":" $2} END{if (n == 5) print "next", c}'
```

/srv/lab/p2/page.sh; /srv/lab/p2/page.sh $(/srv/lab/p2/page.sh | tail -1 | cut -d' ' -f2)

# 정렬 값이 같은 글끼리의 순서를 유일한 값(글번호)으로 정하고, 커서에 둘을 함께 넣어야 쪽 경계의 동점 글이 빠지거나 겹치지 않는다''',
    3: '''# ID 에 서버 번호 자리를 넣는다. 순번이 12비트(4096), 서버 번호가 10비트라 시각에는 4096 x 1024 = 4194304 를 곱한다
```edit /srv/lab/p3/newid.sh
 seq=$(( $($R incr seq:$S) % 4096 ))
-echo $(( ms * 4096 + seq ))
+echo $(( ms * 4194304 + S * 4096 + seq ))
```

tail -1 /srv/lab/p3/newid.sh; SERVER=1 /srv/lab/p3/newid.sh; SERVER=2 /srv/lab/p3/newid.sh

# 여러 서버가 묻지 않고 ID 를 만들려면, 서버마다 겹치지 않는 자리(서버 번호)를 ID 안에 둔다. 앞자리가 시각이라 ID 순서는 만든 순서와 대략 같다. 유닉스 밀리초를 그대로 2^22 배 하면 2039년쯤 64비트를 넘으니, 실제로는 서비스 시작 시각 같은 기준을 빼서 쓴다'''
})

if __name__ == '__main__':
    preview(b)
