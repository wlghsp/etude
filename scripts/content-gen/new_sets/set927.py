import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 927: 목록 나눠 보기와 ID 심화 실습 (시스템 설계 단원 98, 2026-12-03 사용자: "하나하나 추가", "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 7번 행. 심화 실습: 스크립트의 판단을 고치고, 채점이 경우를 바꿔 가며 돌린다.
# Redis 6498(1번 글 목록). 샌드박스 etude-linux: sh=dash, redis-server 6.0, flock(util-linux)·base64·paste 있음, python3·jq 없음.
# 비교한 세트:
#  - 926(첫 실습): 1 점수가 모두 다른 목록의 점수 커서 2 파일 목록의 시각:번호 커서 3 ID 에 서버 번호 자리. 이번 1번은 Redis 에서 같은 점수 글을 이어 받는 조회(같은 점수 범위 + 더 작은 점수 범위)와 인코딩 커서·잘못된 커서 거절, 2·3번은 한 서버 안의 순번과 시계다.
#  - 1058:3(Redis INCR 로 겹치지 않는 짧은 코드): 중앙 카운터의 원자적 증가다. 2번은 Redis 없이 파일에 둔 (마지막 밀리초, 순번)을 여러 프로세스가 함께 고칠 때의 잠금이 중심이다.
#  - 649·660(셸 작업 제어)·708:7: flock 을 다루는 리눅스 세트가 있는지 DB 제목으로 찾았고 같은 상황(ID 순번)은 없다. 2번 힌트에서 exec·flock 을 한 줄로 소개한다.
#  - 924·925(같은 단원 퀴즈): 924:5·6(인코딩 커서·정렬이 바뀐 커서), 925:2·8(시간순 ID, 시작 때 시계 확인)의 판단을 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
# 새 각도: 1 같은 점수 글을 Redis 에서 이어 받기 + base64 커서 + 잘못된 커서 거절 2 같은 밀리초 순번을 여러 프로세스가 동시에 3 시계가 뒤로 가면 거절
# 학습자는 root. 경로는 모두 절대 경로. 시계는 clock.sh 가 알려 주고, 채점은 이 파일을 다시 써서 시계를 멈추거나 되돌린다(학습자가 고친 clock.sh 는 채점이 덮어쓴다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def start(port):
    return (f"redis-server --port {port} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! redis-cli -p {port} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; ")

def up(t, files, extra=''):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

P1 = 6498
R1 = f'redis-cli -p {P1}'

b = SetBuilder(927, '목록 나눠 보기와 ID 심화 실습: 같은 점수에서 끊기는 Redis 목록, 동시에 부르면 겹치는 ID, 시계가 뒤로 간 서버',
               '같은 점수의 글이 쪽 경계에서 빠지는 Redis 정렬 집합 목록, 여러 프로세스가 동시에 부르면 같은 순번을 내는 ID 생성기, 시계가 뒤로 가면 이미 낸 ID 를 다시 내는 생성기를 직접 고칩니다. '
               '커서를 "점수:글번호" 를 base64 로 감싼 값으로 바꾸고, 순번을 잠금 안에서 고치고, 시계가 마지막 밀리초보다 뒤면 발급을 거절하게 합니다.',
               'linux', '시스템 설계', 98, 927, '🆔',
               [{"title": "Redis 명령: ZREVRANGEBYSCORE", "url": "https://redis.io/docs/latest/commands/zrevrangebyscore/"},
                {"title": "X(Twitter) 블로그: Announcing Snowflake", "url": "https://blog.x.com/engineering/en_us/a/2010/announcing-snowflake"},
                {"title": "flock(1) 매뉴얼", "url": "https://man7.org/linux/man-pages/man1/flock.1.html"}], 927)
b.advanced = True
b.use_case = '같은 점수가 많은 Redis 목록의 커서를 바르게 만들고, 동시에 불려도 시계가 흔들려도 겹치지 않는 ID 생성기를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 같은 점수 + 인코딩 커서
PAGE1 = ("#!/bin/sh\n# 글 목록 API 의 한 쪽. 점수(올린 시각, 초)가 큰 글부터 5개의 글 번호를 찍고, 5개를 채웠으면 끝에 \"next 커서\" 를 찍는다.\n"
         "# 점수가 같은 글끼리는 Redis 가 주는 순서(글 번호가 사전순으로 큰 것부터)를 따른다. 첫 쪽은 커서 없이 부른다. 사용: page.sh [커서]\n"
         f"R=\"{R1}\"\n"
         "if [ -n \"$1\" ]; then\n"
         "  $R zrevrangebyscore feed \"($1\" -inf withscores limit 0 5\n"
         "else\n"
         "  $R zrevrange feed 0 4 withscores\n"
         "fi | paste -d' ' - - | awk '{print $1; n++; s = $2} END{if (n == 5) print \"next\", s}'\n")
W1 = '/srv/lab/q1/page.sh'
# 글 26개. 같은 점수 묶음이 2~7개, 글 번호(p + 6자리)는 묶음마다 크기가 뒤섞여 번호만으로는 순서를 알 수 없다
SEED1 = (f"{R1} del feed >/dev/null; t=$(( 1700000000 + 1$(date +%N) % 100000 )); k=$(( 1$(date +%N) % 90 + 10 )); "
         "awk -v t=$t -v k=$k 'BEGIN{split(\"4 6 3 7 2 4\", g, \" \"); split(\"5 9 2 7 4 1\", h, \" \"); "
         "for (j = 1; j <= 6; j++) { for (i = 0; i < g[j]; i++) printf \"ZADD feed %d p%02d%d%03d\\n\", t, k, h[j], 990 - i * 37 % 900; t -= 1 + j % 3 }}' | "
         f"{R1} >/dev/null; ")
IDS1 = "grep -v '^next '"
CUR1 = "awk '$1 == \"next\" {print $2}'"
WALK1 = (f'all=""; c=""; n=0; while [ $n -lt 9 ]; do if [ -z "$c" ] && [ $n -gt 0 ]; then break; fi; o=$({W1} $c); all="$all$(echo "$o" | {IDS1} | tr "\\n" " ")"; c=$(echo "$o" | {CUR1}); n=$((n+1)); done; ')
S1 = up('q1', [('page.sh', PAGE1)], start(P1) + SEED1)
b.nt('같은 점수의 글이 쪽 경계에 걸리면 Redis 목록에서 빠진다',
     f'`{W1}` 를 고쳐서 **다음 쪽 커서를 `점수:글번호` 를 base64 로 감싼 값으로 주고, 같은 점수의 글이 쪽 경계에 걸려도 빠지거나 겹치지 않게** 하세요. 잘못된 커서가 오면 `커서 오류` 한 줄만 찍고 종료 코드 2 로 끝냅니다.\n\n'
     f'- 목록은 Redis 정렬 집합 `feed`(점수 = 올린 시각 초, 값 = 글 번호 `p` + 6자리)입니다. 순서는 `{R1} zrevrange feed 0 -1` 과 같아야 합니다(점수가 큰 것부터, 같으면 글 번호가 사전순으로 큰 것부터).\n'
     '- 커서는 마지막으로 보여 준 글의 `점수:글번호`(예: `1700000123:p125990`)를 `base64` 로 감싼 값입니다. 풀었을 때 이 모양이 아니면 잘못된 커서입니다.\n'
     f'- 지금 상태 확인: `{R1} zrevrange feed 0 -1 withscores | paste - - | head -12; {W1}; {W1} 점수` (같은 점수의 남은 글이 다음 쪽에 나오지 않습니다)\n'
     '- 채점은 같은 점수 묶음을 매번 바꾸고, 쪽 사이에 글을 넣거나 마지막으로 본 글을 지운 뒤 다음 쪽을 받아 봅니다.',
     f'`{R1} zrevrangebyscore feed 점수 점수` 는 그 점수의 글만 사전순 역순으로 줍니다. 그중 글 번호가 커서의 글 번호보다 작은 것(awk 의 `$1 < i` 는 문자열끼리 사전순 비교)을 먼저, 그다음 `"(점수" -inf ... limit 0 5` 의 글을 이어 붙여 앞 5개를 씁니다. '
     '커서는 `printf \'%s\' "$1" | base64 -d` 로 풀고 `grep -qxE \'[0-9]+:p[0-9]+\'` 로 모양을 확인하며, 만들 때는 `printf \'%s:%s\' 점수 글번호 | base64` 입니다.',
     f"cat > {W1} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{R1}\"\n"
     "if [ -n \"$1\" ]; then\n"
     "  c=$(printf '%s' \"$1\" | base64 -d 2>/dev/null)\n"
     "  echo \"$c\" | grep -qxE '[0-9]+:p[0-9]+' || { echo 커서 오류; exit 2; }\n"
     "  s=${c%%:*}; i=${c#*:}\n"
     "  out=$( { $R zrevrangebyscore feed $s $s withscores | paste -d' ' - - | awk -v i=$i '$1 < i'\n"
     "          $R zrevrangebyscore feed \"($s\" -inf withscores limit 0 5 | paste -d' ' - -; } | head -5)\n"
     "else\n"
     "  out=$($R zrevrange feed 0 4 withscores | paste -d' ' - -)\n"
     "fi\n"
     "[ -n \"$out\" ] || exit 0\n"
     "echo \"$out\" | cut -d' ' -f1\n"
     "[ $(echo \"$out\" | wc -l) = 5 ] && echo \"next $(echo \"$out\" | tail -1 | awk '{printf \"%s:%s\", $2, $1}' | base64)\"\n"
     "exit 0\n"
     "EOF\n"
     f"c=$({W1} | tail -1 | cut -d' ' -f2); echo \"$c\" | base64 -d; echo; {W1} \"$c\"; {W1} abc; echo $?\n\n"
     "# 같은 점수의 글은 (점수, 글번호) 쌍으로 이어 받아야 쪽 경계에서 빠지지 않는다. 커서는 감싸서 그대로 돌려받는 값으로 주고, 돌려받으면 모양부터 확인한다",
     S1, [chk('끝까지 넘기면 모든 글이 목록 순서대로 한 번씩 나온다',
              SEED1 + f'want=$({R1} zrevrange feed 0 -1 | tr "\\n" " "); ' + WALK1 + '[ "$all" = "$want" ] && [ $n = 6 ]'),
          chk('다음 쪽 커서를 풀면 그 쪽 마지막 글의 점수:글번호 이다',
              SEED1 + f'c=$({W1} | {CUR1}); d=$(printf "%s" "$c" | base64 -d 2>/dev/null); '
              f'[ -n "$c" ] && [ "$d" = "$({R1} zrevrange feed 4 4 withscores | paste -d" " - - | awk \'{{print $2 ":" $1}}\')" ] && [ "$c" != "$d" ]'),
          chk('쪽 사이에 앞쪽 글이 들어오고 마지막으로 본 글이 지워져도 다음 쪽이 이어진다',
              SEED1 + f'want=$({R1} zrevrange feed 5 9 | tr "\\n" " "); o=$({W1}); c=$(echo "$o" | {CUR1}); last=$(echo "$o" | {IDS1} | tail -1); s=$({R1} zscore feed $last); '
              f'{R1} zadd feed $s p999999 $((s + 50)) p000001 >/dev/null; {R1} zrem feed $last >/dev/null; got=$({W1} "$c" | {IDS1} | tr "\\n" " "); [ -n "$c" ] && [ "$got" = "$want" ]'),
          chk('잘못된 커서는 커서 오류로 2 를 돌려준다',
              SEED1 + f'r=0; for c in "abc!!" "$(printf hello | base64)" "1700000000:p000001" "$(printf "1700000000:p1 x" | base64)"; do o=$({W1} "$c" 2>/dev/null); e=$?; '
              '[ $e = 2 ] && [ "$o" = "커서 오류" ] || r=1; done; [ $r = 0 ]')])

# ---------------------------------------------------------------- 2 같은 밀리초 순번을 동시에
CLOCK = "#!/bin/sh\n# 지금 시각(밀리초)을 찍는다.\ndate +%s%3N\n"
NEWID2 = ("#!/bin/sh\n# 시간순 ID 하나를 찍는다. ID = 밀리초 × 4194304 + 서버 번호 × 4096 + 순번. 사용: SERVER=번호 newid.sh\n"
          "# 같은 밀리초 안에서는 순번을 0, 1, 2, ... 로 올리고, 밀리초가 바뀌면 0 부터 다시 센다. 마지막 밀리초와 순번은 state.서버번호 에 둔다.\n"
          "D=/srv/lab/q2\n"
          "S=${SERVER:?SERVER 가 필요합니다}\n"
          "ms=$($D/clock.sh)\n"
          "last=0; seq=0\n"
          "[ -f $D/state.$S ] && read last seq < $D/state.$S\n"
          "if [ \"$ms\" = \"$last\" ]; then seq=$((seq + 1)); else seq=0; fi\n"
          "echo \"$ms $seq\" > $D/state.$S\n"
          "echo $(( ms * 4194304 + S * 4096 + seq ))\n")
W2 = '/srv/lab/q2/newid.sh'
G2 = '/srv/lab/q2'
S2 = up('q2', [('newid.sh', NEWID2), ('clock.sh', CLOCK)])

def clock(d, v):
    return f"printf '#!/bin/sh\\necho %s\\n' {v} > {d}/clock.sh; chmod +x {d}/clock.sh; "

C2 = '$(( 1797000000000 + 1$(date +%N) % 100000 * 1000 ))'
b.nt('여러 프로세스가 동시에 부르면 같은 ID 가 나온다',
     f'`{W2}` 를 고쳐서 **같은 서버 번호로 여러 프로세스가 동시에 불러도 ID 가 겹치지 않게** 하세요. ID 모양(밀리초 × 4194304 + 서버 번호 × 4096 + 순번)과 순번 규칙(같은 밀리초면 하나씩 올리고, 바뀌면 0)은 그대로입니다.\n\n'
     f'- 시계는 `{G2}/clock.sh` 가 알려 줍니다. 채점은 이 파일을 다시 써서 시계를 한 밀리초에 멈춰 둡니다.\n'
     f'- 지금 상태 확인: `{clock(G2, 1797000000000)}rm -f {G2}/state.*; for p in 1 2 3 4; do (for i in 1 2 3 4 5; do SERVER=9 {W2}; done) & done > /tmp/ids; wait; sort /tmp/ids | uniq -d | head` (같은 ID 가 찍힙니다. 끝나면 `{put(G2 + "/clock.sh", CLOCK)}` 로 시계를 되돌리세요)\n'
     '- 채점은 시계를 멈춘 채 여러 프로세스가 동시에 수백 번 부르고, 순번이 0 부터 빠짐없이 하나씩 쓰였는지 봅니다.',
     '여러 프로세스가 `state` 를 동시에 읽으면 같은 순번을 읽고 같은 값을 씁니다. 읽기부터 쓰기까지를 한 번에 한 프로세스만 하게 잠금을 겁니다. `exec 9>잠금파일` 은 잠금 파일을 9번 파일 기술자로 열어 두고, `flock 9` 는 그 파일의 잠금을 얻을 때까지 기다립니다. 잠금은 스크립트가 끝나 9번이 닫히면 풀립니다. 시계를 읽는 줄보다 앞에 두어야 합니다.',
     f"sed -i '/^ms=/i exec 9>$D/lock.$S; flock 9' {W2}\n"
     f"sed -n 4,7p {W2}\n\n"
     "# 같은 밀리초 안 순번은 \"읽고, 하나 올리고, 쓰는\" 세 단계라 여러 프로세스가 끼어들면 같은 값을 낸다. 읽기부터 쓰기까지를 잠금 안에 넣는다. 시계를 읽는 것도 잠금 안에 있어야 밀리초가 뒤섞이지 않는다",
     S2, [chk('같은 밀리초에 차례로 부르면 순번이 0 부터 하나씩 오르고, 밀리초가 바뀌면 0 이다',
              f'c={C2}; ' + clock(G2, '$c') + f'rm -f {G2}/state.5; o=$(for i in 1 2 3 4; do SERVER=5 {W2}; done | tr "\\n" " "); ' + clock(G2, '$((c + 1))') + f'z=$(SERVER=5 {W2}); '
              'b=$((c * 4194304 + 5 * 4096)); [ "$o" = "$b $((b + 1)) $((b + 2)) $((b + 3)) " ] && [ "$z" = $(((c + 1) * 4194304 + 5 * 4096)) ]'),
          chk('같은 서버 번호로 동시에 200번 불러도 순번 0~199 가 한 번씩 쓰인다',
              f'c={C2}; ' + clock(G2, '$c') + f'rm -f {G2}/state.9 /tmp/q2.ids; for p in 1 2 3 4 5 6 7 8; do (for i in $(seq 1 25); do SERVER=9 {W2}; done >> /tmp/q2.ids) & done; wait; '
              'b=$((c * 4194304 + 9 * 4096)); [ "$(sort -u /tmp/q2.ids | wc -l)" = 200 ] && [ "$(wc -l < /tmp/q2.ids)" = 200 ] && [ "$(sort -n /tmp/q2.ids | head -1)" = $b ] && [ "$(sort -n /tmp/q2.ids | tail -1)" = $((b + 199)) ]'),
          chk('서로 다른 서버 번호는 따로 센다',
              f'c={C2}; ' + clock(G2, '$c') + f'rm -f {G2}/state.1 {G2}/state.2; a=$(SERVER=1 {W2}); a2=$(SERVER=1 {W2}); z=$(SERVER=2 {W2}); '
              '[ $((a % 4096)) = 0 ] && [ $((a2 % 4096)) = 1 ] && [ $((z % 4096)) = 0 ] && [ $((z / 4096 % 1024)) = 2 ]')])

# ---------------------------------------------------------------- 3 시계 되돌림
NEWID3 = ("#!/bin/sh\n# 시간순 ID 하나를 찍는다. ID = 밀리초 × 4194304 + 서버 번호 × 4096 + 순번. 사용: SERVER=번호 newid.sh\n"
          "# 같은 밀리초 안에서는 순번을 0, 1, 2, ... 로 올리고, 밀리초가 바뀌면 0 부터 다시 센다. 마지막 밀리초와 순번은 state.서버번호 에 둔다.\n"
          "D=/srv/lab/q3\n"
          "S=${SERVER:?SERVER 가 필요합니다}\n"
          "exec 9>$D/lock.$S; flock 9\n"
          "ms=$($D/clock.sh)\n"
          "last=0; seq=0\n"
          "[ -f $D/state.$S ] && read last seq < $D/state.$S\n"
          "if [ \"$ms\" = \"$last\" ]; then seq=$((seq + 1)); else seq=0; fi\n"
          "echo \"$ms $seq\" > $D/state.$S\n"
          "echo $(( ms * 4194304 + S * 4096 + seq ))\n")
W3 = '/srv/lab/q3/newid.sh'
G3 = '/srv/lab/q3'
S3 = up('q3', [('newid.sh', NEWID3), ('clock.sh', CLOCK)])
C3 = C2
b.nt('시계가 뒤로 간 서버가 이미 낸 ID 를 다시 낸다',
     f'`{W3}` 를 고쳐서 **시계가 `state` 의 마지막 밀리초보다 뒤로 가 있으면(더 작으면) ID 를 찍지 말고, 표준 오류에 한 줄을 남긴 뒤 종료 코드 1 로 끝내게** 하세요. 이때 `state` 는 바꾸지 않습니다. 시계가 마지막 밀리초와 같거나 크면 지금처럼 만듭니다.\n\n'
     f'- 시계는 `{G3}/clock.sh` 가 알려 줍니다. 채점은 이 파일을 다시 써서 시계를 앞뒤로 옮깁니다.\n'
     f'- 지금 상태 확인: `rm -f {G3}/state.4; {clock(G3, 1797000000500)}SERVER=4 {W3}; {clock(G3, 1797000000499)}SERVER=4 {W3}; {clock(G3, 1797000000500)}SERVER=4 {W3}` (첫째와 셋째 ID 가 같습니다. 끝나면 `{put(G3 + "/clock.sh", CLOCK)}` 로 시계를 되돌리세요)\n'
     '- 거절한 뒤 시계가 다시 마지막 밀리초에 오면, 순번은 처음부터가 아니라 이어서 올라가야 합니다.',
     '`state` 를 읽은 다음 줄에 `[ "$ms" -lt "$last" ]` 로 비교해, 참이면 `echo 메시지 >&2; exit 1` 합니다. `state` 를 쓰는 줄보다 앞에 있어야 기록이 바뀌지 않습니다.',
     f"sed -i '/^if \\[ \"$ms\" = \"$last\" \\]/i [ \"$ms\" -lt \"$last\" ] \\&\\& {{ echo \"시계 되돌림: 마지막 $last, 지금 $ms\" >&2; exit 1; }}' {W3}\n"
     f"sed -n 8,10p {W3}\n\n"
     "# 시계가 뒤로 가면 이미 지나간 밀리초가 다시 오고, 순번은 0 부터 다시 세어 이미 낸 ID 를 또 낸다. 마지막으로 쓴 밀리초를 기억해 그보다 앞이면 발급하지 않는다(짧으면 기다리고, 길면 거절하고 알린다)",
     S3, [chk('시계가 뒤로 가면 ID 를 찍지 않고 표준 오류에 알린 뒤 1 로 끝나며 기록은 그대로다',
              f'c={C3}; rm -f {G3}/state.4; ' + clock(G3, '$c') + f'SERVER=4 {W3} >/dev/null; before=$(cat {G3}/state.4); ' + clock(G3, '$((c - 1))')
              + f'rm -f /tmp/q3.err; o=$(SERVER=4 {W3} 2>/tmp/q3.err); e=$?; [ $e = 1 ] && [ -z "$o" ] && [ -s /tmp/q3.err ] && [ "$(cat {G3}/state.4)" = "$before" ]'),
          chk('시계가 크게 뒤로 가도 거절하고, 다시 따라오면 겹치지 않게 이어 간다',
              f'c={C3}; rm -f {G3}/state.4; ' + clock(G3, '$c') + f'a=$(SERVER=4 {W3}); ' + clock(G3, '$((c - 5000))') + f'SERVER=4 {W3} >/dev/null 2>&1; e1=$?; '
              + clock(G3, '$((c - 1))') + f'SERVER=4 {W3} >/dev/null 2>&1; e2=$?; ' + clock(G3, '$c') + f'a2=$(SERVER=4 {W3}); ' + clock(G3, '$((c + 1))') + f'a3=$(SERVER=4 {W3}); '
              'b=$((c * 4194304 + 4 * 4096)); [ $e1 = 1 ] && [ $e2 = 1 ] && [ "$a" = $b ] && [ "$a2" = $((b + 1)) ] && [ "$a3" = $(((c + 1) * 4194304 + 4 * 4096)) ]'),
          chk('처음 부르거나 시계가 앞으로 가면 그대로 만든다',
              f'c={C3}; rm -f {G3}/state.7; ' + clock(G3, '$c') + f'a=$(SERVER=7 {W3}); e=$?; ' + clock(G3, '$((c + 7))') + f'z=$(SERVER=7 {W3}); '
              '[ $e = 0 ] && [ "$a" = $((c * 4194304 + 7 * 4096)) ] && [ "$z" = $(((c + 7) * 4194304 + 7 * 4096)) ]')])

# 4
b.choice('가상 머신을 옮긴 뒤 시계가 40초 뒤로 간 서버',
         '3번 실습처럼 시계가 뒤로 가면 발급을 거절하게 했습니다. 주문 ID 를 만드는 서버는 10대이고 한 대가 초당 1000개쯤 만듭니다. 가상 머신을 다른 호스트로 옮기는 작업 뒤 한 서버의 시계가 40초 뒤로 가서, 그 서버로 온 주문 요청이 40초 동안 모두 실패했습니다. 나머지 9대가 그 몫을 더 받아도 괜찮습니다. 정산이 주문 ID 순서로 끊어 읽어서, ID 순서가 만든 순서와 1초 넘게 어긋나면 안 됩니다. 어떻게 할까요?',
         '각 방법이 순번의 개수, ID 순서, 되돌림의 원인 가운데 무엇에 걸리는지 보세요.',
         ['짧은 되돌림은 따라잡을 때까지 기다리고, 길면 그 서버를 요청 받는 곳에서 빼고 알린다',
          '되돌림이 길면 마지막 밀리초를 그대로 쓰며 순번만 올려, 시계가 따라올 때까지 이어 간다',
          '되돌림이 길면 새 서버 번호를 받아, 겹치지 않는 번호로 지금 시계대로 바로 발급한다',
          '시계 동기화가 시간을 한 번에 되돌리지 않고 조금씩 맞추게(slew) 설정을 바꿔 둔다'], 0,
         '몇 밀리초의 되돌림은 기다리는 편이 싸고, 길면 그 서버가 상태 확인에 실패해 요청을 받지 않게 빼고 사람에게 알립니다. 나머지 서버가 몫을 받으니 주문은 멈추지 않고, 잘못된 ID 도 나오지 않습니다. '
         '마지막 밀리초를 그대로 쓰는 방법은 한 밀리초의 순번이 4096 개뿐이라 초당 1000개면 4초쯤 뒤 순번이 바닥납니다. 되돌림이 몇 초 안이고 발급이 적을 때 쓰는 방법입니다. 새 서버 번호를 받으면 겹치지는 않지만 그 서버의 ID 가 40초 전 시각을 담아 다른 서버 ID 와 순서가 40초 어긋나니, 순서가 중요하지 않은 ID 에서 씁니다. 조금씩 맞추는 설정은 동기화가 시간을 크게 되돌리는 경우를 막지만, 이번 되돌림은 가상 머신을 옮긴 데서 생겨 동기화 설정과 무관합니다.')
# 5
b.fill('잠금을 얻을 때까지 기다리기', '2번 실습처럼 순번을 읽고 고치는 부분을 한 번에 한 프로세스만 하게 하려 합니다. 9번으로 열어 둔 잠금 파일의 잠금을 얻을 때까지 기다리는 명령을 고르세요.', '파일 잠금(lock)을 거는 util-linux 명령입니다.',
       'exec 9>/srv/lab/q2/lock.$S\n{0} 9', ['flock', 'wait', 'sync', 'trap'], [0],
       '`flock 9` 는 9번 파일 기술자가 가리키는 파일에 잠금을 걸고, 다른 프로세스가 잡고 있으면 풀릴 때까지 기다립니다. 잠금은 그 파일 기술자가 닫힐 때(스크립트가 끝날 때) 풀리므로, 읽고 고치고 쓰는 동안 다른 프로세스가 끼어들지 못합니다. '
       '`wait` 는 셸이 띄운 백그라운드 작업이 끝나기를 기다리고, `sync` 는 쓰기 버퍼를 디스크로 내보내며, `trap` 은 신호를 받았을 때 할 일을 정합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 이 서버의 잠금 파일을 열어(9번) flock 으로 잠근다. 상태를 읽고 쓰는 동안 한 프로세스만 지나간다
```edit /srv/lab/q2/newid.sh
 S=${SERVER:?SERVER 가 필요합니다}
+exec 9>$D/lock.$S; flock 9
 ms=$($D/clock.sh)
```

sed -n 4,7p /srv/lab/q2/newid.sh

# 같은 밀리초 안 순번은 "읽고, 하나 올리고, 쓰는" 세 단계라 여러 프로세스가 끼어들면 같은 값을 낸다. 읽기부터 쓰기까지를 잠금 안에 넣는다. 시계를 읽는 것도 잠금 안에 있어야 밀리초가 뒤섞이지 않는다''',
    3: '''# 지금 시각이 마지막으로 쓴 시각보다 앞이면 번호를 내지 않고 오류로 끝낸다
```edit /srv/lab/q3/newid.sh
 [ -f $D/state.$S ] && read last seq < $D/state.$S
+[ "$ms" -lt "$last" ] && { echo "시계 되돌림: 마지막 $last, 지금 $ms" >&2; exit 1; }
 if [ "$ms" = "$last" ]; then seq=$((seq + 1)); else seq=0; fi
```

sed -n 8,10p /srv/lab/q3/newid.sh

# 시계가 뒤로 가면 이미 지나간 밀리초가 다시 오고, 순번은 0 부터 다시 세어 이미 낸 ID 를 또 낸다. 마지막으로 쓴 밀리초를 기억해 그보다 앞이면 발급하지 않는다(짧으면 기다리고, 길면 거절하고 알린다)'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/q1/page.sh', runs=['c=$(/srv/lab/q1/page.sh | tail -1 | cut -d\' \' -f2); echo "$c" | base64 -d; echo; /srv/lab/q1/page.sh "$c"; /srv/lab/q1/page.sh abc; echo $?'], code=r'''
#!/bin/sh
# 글 목록 API 의 한 쪽. 점수(올린 시각, 초)가 큰 글부터 5개의 글 번호를 찍고, 5개를 채웠으면 끝에 "next 커서" 를 찍는다.
# 점수가 같은 글끼리는 Redis 가 주는 순서(글 번호가 사전순으로 큰 것부터)를 따른다. 첫 쪽은 커서 없이 부른다. 사용: page.sh [커서]
R="redis-cli -p 6498"
if [ -n "$1" ]; then
  #[ 커서를 base64 -d 로 풀어 c 에 담는다. 모양이 "점수:글번호" 가 아니면(grep -qxE '[0-9]+:p[0-9]+') "커서 오류" 를 찍고 2 로 끝낸다
  #| c=$1:
  c=$(printf '%s' "$1" | base64 -d 2>/dev/null)
  echo "$c" | grep -qxE '[0-9]+:p[0-9]+' || { echo 커서 오류; exit 2; }
  #]
  s=${c%%:*}; i=${c#*:}                    # s = 마지막으로 본 글의 점수, i = 글 번호
  {
    #[ 점수가 s 와 같은 글(zrevrangebyscore feed $s $s withscores) 중 글 번호가 i 보다 작은 것을 먼저 찍는다. 모양은 아래 줄처럼 "글번호 점수"
    #> 같은 점수 안에서는 글 번호가 큰 것부터 나오므로, i 보다 작은 것이 아직 안 본 글이다
    $R zrevrangebyscore feed $s $s withscores | paste -d' ' - - | awk -v i=$i '$1 < i'
    #]
    $R zrevrangebyscore feed "($s" -inf withscores limit 0 5 | paste -d' ' - -      # 그다음 점수가 더 작은 글
  } | awk 'NF == 2' | head -5 > /tmp/page.$$
else
  $R zrevrange feed 0 4 withscores | paste -d' ' - - | awk 'NF == 2' > /tmp/page.$$
fi
cut -d' ' -f1 /tmp/page.$$
if [ $(wc -l < /tmp/page.$$) = 5 ]; then
  read id score <<EOF
$(tail -1 /tmp/page.$$)
EOF
  #[ "점수:글번호"($score:$id)를 base64 로 감싸 "next 커서" 를 찍는다
  #| echo "next $score"
  echo "next $(printf '%s:%s' $score $id | base64)"
  #]
fi
rm -f /tmp/page.$$
'''),
})

if __name__ == '__main__':
    preview(b)
