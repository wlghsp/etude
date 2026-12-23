import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 915: 파생 데이터 심화 실습 (시스템 설계 단원 95, 2026-12-03 사용자: "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 4번 행. 심화 규칙(docs/specs/spec_advanced_sets.md): 상황만 주고 방법은 고르게 한다, 힌트는 방향만.
# 원본 DB 대신 파일(db/상품번호 에 가격)과 변경 기록 파일, 파생 저장소는 Redis 해시. 샌드박스 etude-linux: sh=dash, redis-server·awk(mawk)·comm·paste 있음, python3·jq 없음.
# 비교한 세트:
#  - 912·913(판단 퀴즈): 1 변경 기록에 틈이 생기면 원본으로 다시 채우고 이어 가기(912:4·8), 2 이벤트 ID 로 한 번만 세기(913:3), 3 원본과 비교해 어긋난 것만 원본 쪽으로 고치기(912:6·913:5)를 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 914(파생 데이터 첫 실습): 삭제 반영·실린 값 쓰기·새 키에 다시 만들기. 여기서는 그것을 전제로, 언제 다시 채울지 판단하고(1), +1 이벤트의 중복과 뒤섞임(2), 어긋난 것만 골라 고치기(3)를 다룬다.
#  - 869:3(버전 번호로 늦은 이벤트 버리기)·871:2(Redis 실습, 늦은 번호·같은 번호의 다른 값): "지금 상태" 를 싣는 이벤트의 번호 비교다. 2번은 +1 이벤트라 번호 비교로는 풀 수 없고(큰 번호가 먼저 와도 늦은 작은 번호를 세는지 채점), 이벤트 ID 로 한 번만 센다. 4번은 기억과 더하기 사이의 틈(원자성)을 묻는다.
#  - 914:2(실린 값을 HSET): 값이 실려 오는 경우다. 2번은 값이 없고 이벤트 ID 만 있다.
#  - 907(형식 버전으로 다시 계산)·910·911: 배치 다시 만들기다. 3번은 전체를 다시 만들지 않고 어긋난 상품만 고치는지를 monitor 로 본다.
# 새 각도: 1 기록의 틈을 알아차려 원본으로 다시 채우고 위치를 옮기기 2 +1 이벤트를 이벤트 ID 로 한 번만 세기 3 어긋난 상품만 찾아 원본 쪽으로 고치기
# 학습자는 root. 경로는 모두 절대 경로. 채점은 상품 번호·값·어긋난 위치를 매번 새로 만든다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PORT = 6389
RC = f'redis-cli -p {PORT}'

def up(t, files, dirs=(), extra=''):
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D} " + ' '.join(f'{D}/{x}' for x in dirs) + '; '
            f"redis-server --port {PORT} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

b = SetBuilder(915, '파생 데이터 심화 실습: 지워진 변경 기록, 두 번 오는 좋아요, 어긋난 상품만 고치기',
               '오래 멈췄던 따라가기 작업자가 지워진 기록을 건너뛰어 캐시가 영영 어긋나고, 같은 좋아요 이벤트가 다시 오면 좋아요 수가 커지고, 어긋남 검사가 개수만 세서 틀린 가격을 놓치는 문제를 직접 겪습니다. '
               '어떻게 고칠지는 상황을 보고 고르며, 채점은 틈·순서·어긋난 위치를 바꿔 가며 여러 번 돌려 봅니다.',
               'linux', '시스템 설계', 95, 857, '🔁',
               [{"title": "Designing Data-Intensive Applications 11장: 스트림 처리 (Kleppmann)", "url": "https://dataintensive.net/"},
                {"title": "Redis: Scripting with Lua (EVAL)", "url": "https://redis.io/docs/latest/develop/interact/programmability/eval-intro/"},
                {"title": "GNU coreutils: comm 호출", "url": "https://www.gnu.org/software/coreutils/manual/html_node/comm-invocation.html"}], 915)
b.advanced = True
b.use_case = '파생 데이터가 원본과 조용히 어긋날 때, 따라가기를 다시 세우고 어긋난 것만 원본에 맞추는 스크립트를 짤 수 있어요.'

# ---------------------------------------------------------------- 1 기록의 틈 → 원본으로 다시 채우기
FOLLOW1 = ("#!/bin/sh\n# 가격 캐시 따라가기. changes.log 에서 pos 다음 번호부터 읽어 Redis 해시 price 에 반영하고, 반영한 번호를 pos 에 남긴다. 사용: follow.sh\n"
           "# changes.log 한 줄: \"번호 종류 상품 값\"  종류: i(추가) u(수정) d(삭제, 값은 -). 번호는 1씩 늘어난다.\n"
           "# changes.log 는 최근 것만 남기고 앞쪽 줄을 지운다. 원본 db/상품번호 파일은 changes.log 의 마지막 줄까지 반영된 지금 상태다.\n"
           "D=/srv/lab/g1\n"
           f"R=\"{RC}\"\n"
           "pos=$(cat $D/pos 2>/dev/null || echo 0)\n"
           "while read seq op id val; do\n"
           "  [ $seq -le $pos ] && continue\n"
           "  case $op in\n"
           "    i|u) $R hset price $id $val >/dev/null ;;\n"
           "    d) $R hdel price $id >/dev/null ;;\n"
           "  esac\n"
           "  echo $seq > $D/pos\n"
           "done < $D/changes.log\n")
S1 = up('g1', [('follow.sh', FOLLOW1)], ['db'],
        "echo 510 > /srv/lab/g1/db/p1; echo 720 > /srv/lab/g1/db/p2; echo 300 > /srv/lab/g1/db/p3; "
        "printf '41 u p1 505\\n42 i p3 300\\n43 u p1 510\\n44 d p4 -\\n' > /srv/lab/g1/changes.log; echo 12 > /srv/lab/g1/pos; "
        f"{RC} hset price p1 400 p2 650 p5 90 >/dev/null")
W1 = '/srv/lab/g1/follow.sh'
G1 = '/srv/lab/g1'
# 채점: 원본 x1..x6 과 그것에 맞는 기록 50..55 를 새로 만든다. $1: pos, price 에는 원본에 없는 표시 필드 keep$k 와 틀린 값을 심는다
def state1(pos):
    return (f'rm -f {G1}/db/*; k=$(date +%N); for i in 1 2 3 4 5 6; do echo $((i * 100 + 1$k % 9)) > {G1}/db/x$i; done; '
            f'for s in 50 51 52 53 54 55; do i=$((s - 49)); echo "$s u x$i $(cat {G1}/db/x$i)"; done > {G1}/changes.log; echo {pos} > {G1}/pos; '
            f'{RC} del price >/dev/null; {RC} hset price x1 1 x2 2 x3 3 x4 4 x5 5 x6 6 keep$k 7 >/dev/null; ')
SAME1 = (f'[ "$({RC} hlen price)" = "$(ls {G1}/db | wc -l)" ] && for f in {G1}/db/*; do [ "$({RC} hget price ${{f##*/}})" = "$(cat $f)" ] || exit 1; done')
# 채점용 가짜 redis-cli: price:new 에 가는 지정한 명령에만 Redis 오류 응답을 돌려준다(redis-cli 처럼 종료 코드 0). 나머지는 진짜로 넘긴다
def FAKE1(cmd):
    return ('mkdir -p /tmp/g1.fake; r=$(command -v redis-cli); printf \'#!/bin/sh\\ncase " $* " in *" %s "*price:new*) : > /tmp/g1.hit; echo "ERR injected"; exit 0;; esac\\nexec %s "$@"\\n\' '
            + cmd + ' "$r" > /tmp/g1.fake/redis-cli; chmod +x /tmp/g1.fake/redis-cli; rm -f /tmp/g1.hit; ')
# 오류 주입 검사: 주입이 실제로 일어났고, price 전체(필드와 값)와 pos 가 그대로인지 본다
FAIL1 = (f'{RC} hgetall price | paste - - | sort > /tmp/g1.before; PATH=/tmp/g1.fake:$PATH {W1} >/dev/null 2>&1; [ -f /tmp/g1.hit ] && '
         f'{RC} hgetall price | paste - - | sort | cmp -s - /tmp/g1.before && [ "$(cat {G1}/pos)" = 30 ]')
b.nt('사흘 멈췄던 작업자가 지워진 변경 기록을 건너뛰고 따라간다',
     f'`{W1}` 를 고쳐서, **`pos` 다음 번호가 `changes.log` 에 더는 없으면(기록에 틈이 생겼으면) 원본 `db/` 로 `price` 를 다시 채운 뒤 이어서 따라가게** 하세요. 틈이 없으면 지금처럼 이어서만 반영하고 다시 채우지 않습니다.\n\n'
     f'- 지금 상태 확인: `head -1 {G1}/changes.log; cat {G1}/pos; {W1}; {RC} hgetall price` (12 다음인 13~40 이 지워졌는데 그대로 이어 가서, 원본과 다른 `p2` 와 원본에 없는 `p5` 가 남습니다)\n'
     '- 다시 채운 뒤의 `pos` 는 이미 원본에 반영된 기록을 다시 반영하지 않을 만큼 앞으로 옮겨야 합니다. 이후 붙는 기록은 이어서 반영해야 합니다.\n'
     '- 다시 채울 때는 새 키 `price:new` 에 만든 뒤 `price` 와 바꿔 답니다(채점은 이 이름으로 Redis 오류를 일으켜 봅니다).\n'
     '- 원본 상품이 모두 지워졌다면 다시 채운 `price` 도 비어야 합니다. 다시 채우기가 끝난 뒤에만 위치를 옮깁니다. 도중에 Redis 명령이 실패하면(오류 응답을 돌려줄 때도) `price` 와 `pos` 를 그대로 두고 멈춥니다.\n'
     '- 채점은 틈이 있을 때·없을 때·딱 이어질 때·원본이 빈 때를 만들어 돌리고, 다시 채웠다면 사라질 표시 필드로 다시 채웠는지 봅니다.',
     '틈은 기록의 첫 번호와 `pos` 를 비교하면 알 수 있습니다. 원본은 기록의 마지막 줄까지 반영된 상태라는 점에서, 다시 채운 뒤의 위치가 정해집니다.',
     f"cat > /tmp/g1.fix <<'EOF'\n"
     "first=$(head -1 $D/changes.log | cut -d' ' -f1)\n"
     "if [ -n \"$first\" ] && [ $first -gt $((pos + 1)) ]; then\n"
     "  last=$(tail -1 $D/changes.log | cut -d' ' -f1)\n"
     "  ok() { case \"$1\" in 0|1) ;; *) exit 1;; esac; }   # 정수 응답(0·1)만 성공으로 본다. 오류 응답은 종료 코드가 0 일 수도 있다\n"
     "  o=$($R del price:new) || exit 1; ok \"$o\"\n"
     "  n=0\n"
     "  for f in $D/db/*; do [ -f \"$f\" ] || continue; o=$($R hset price:new ${f##*/} $(cat $f)) || exit 1; ok \"$o\"; n=$((n + 1)); done\n"
     "  if [ $n -gt 0 ]; then [ \"$($R rename price:new price)\" = OK ] || exit 1; else o=$($R del price) || exit 1; ok \"$o\"; fi\n"
     "  pos=$last; echo $pos > $D/pos\n"
     "fi\n"
     "EOF\n"
     f"sed -i '/^pos=/r /tmp/g1.fix' {W1}\n"
     f"echo 12 > {G1}/pos; {W1}; {RC} hgetall price; cat {G1}/pos\n\n"
     "# 기록에 틈이 생기면 따라가기만으로는 맞출 수 없어 원본 전체로 다시 채운다. 원본이 어느 기록까지 반영된 상태인지 알아야 다시 채운 뒤 어디부터 이어 갈지 정할 수 있다. 실제 DB 에서는 다시 채우기 전에 기록 위치를 먼저 적는다",
     S1, [chk('기록에 틈이 있으면 원본대로 다시 채우고 위치를 마지막 기록으로 옮긴다',
              state1(30) + f'{W1} >/dev/null 2>&1; {SAME1} && [ "$(cat {G1}/pos)" = 55 ]'),
          chk('다시 채운 뒤 붙는 기록을 이어서 반영한다',
              state1(30) + f'{W1} >/dev/null 2>&1; echo 999 > {G1}/db/x2; rm -f {G1}/db/x3; printf "56 u x2 999\\n57 d x3 -\\n" >> {G1}/changes.log; {W1} >/dev/null 2>&1; '
              f'{SAME1} && [ "$(cat {G1}/pos)" = 57 ]'),
          chk('틈이 없으면 다시 채우지 않고 남은 기록만 반영한다',
              state1(52) + f'{W1} >/dev/null 2>&1; [ "$({RC} hexists price keep$k)" = 1 ] && [ "$({RC} hget price x2)" = 2 ] && [ "$({RC} hget price x6)" = "$(cat {G1}/db/x6)" ] && [ "$(cat {G1}/pos)" = 55 ]'),
          chk('원본이 모두 지워졌으면 다시 채운 price 도 비고 위치를 옮긴다',
              f'rm -f {G1}/db/*; k=$(date +%N); for s in 50 51 52; do echo "$s d x$((s - 49)) -"; done > {G1}/changes.log; echo 20 > {G1}/pos; {RC} del price >/dev/null; {RC} hset price x1 1 keep$k 2 >/dev/null; '
              f'{W1} >/dev/null 2>&1; [ "$({RC} hlen price)" = 0 ] && [ "$(cat {G1}/pos)" = 52 ]'),
          chk('다시 채우는 도중 HSET 이 오류로 거절되면 price 와 위치를 그대로 둔다',
              FAKE1('hset') + state1(30) + FAIL1),
          chk('마지막에 바꿔 달기가 오류로 거절되면 price 와 위치를 그대로 둔다',
              FAKE1('rename') + state1(30) + FAIL1),
          chk('기록이 pos 바로 다음 번호부터 이어지면 틈이 아니다',
              state1(49) + f'{W1} >/dev/null 2>&1; [ "$({RC} hexists price keep$k)" = 1 ] && [ "$({RC} hget price x1)" = "$(cat {G1}/db/x1)" ] && [ "$(cat {G1}/pos)" = 55 ]')])

# ---------------------------------------------------------------- 2 이벤트 ID 로 한 번만 세기
APPLY2 = ("#!/bin/sh\n# 좋아요 수 반영. 표준 입력의 한 줄: \"이벤트ID 글\" (좋아요 한 번 눌림). 좋아요 수는 Redis 해시 likes 에 둔다. 사용: apply.sh < 이벤트들\n"
          "# 이벤트는 두 경로(실시간 알림, 밤의 재전송)로 와서 같은 글의 이벤트도 순서가 뒤섞이고, 같은 이벤트가 다시 오기도 한다. 이벤트 ID 는 이벤트마다 다르다.\n"
          f"R=\"{RC}\"\n"
          "while read eid post; do\n"
          "  $R hincrby likes $post 1 >/dev/null\n"
          "done\n")
S2 = up('g2', [('apply.sh', APPLY2)], [], "printf 'e2 p1\\ne1 p1\\ne2 p1\\n' > /srv/lab/g2/sample.txt")
W2 = '/srv/lab/g2/apply.sh'
# 채점: 글 a 의 이벤트 8개, 글 b 의 이벤트 5개. 번호가 큰 이벤트를 맨 앞에 두고 나머지를 섞고, 일부는 두 번 넣는다
EV2 = ('k=$(date +%N); a=a$k; b=b$k; '
       '{ echo "x$k-8 $a"; echo "y$k-5 $b"; for i in 1 2 3 4 5 6 7 3 1 7; do echo "x$k-$i $a"; done; for i in 1 2 3 4 2; do echo "y$k-$i $b"; done; } '
       '| { read first; echo "$first"; awk \'BEGIN { srand() } { print rand() "\\t" $0 }\' | sort | cut -f2-; } > /tmp/g2.ev; ')
b.nt('같은 좋아요 이벤트가 다시 오자 좋아요 수가 커졌다',
     f'`{W2}` 를 고쳐서, **같은 이벤트 ID 는 몇 번 와도 한 번만 세게** 하세요. 처음 보는 이벤트 ID 는 순서와 상관없이 하나씩 셉니다. 여러 번 실행해도 이미 센 이벤트는 다시 세지 않습니다.\n\n'
     f'- 지금 상태 확인: `{W2} < /srv/lab/g2/sample.txt; {RC} hget likes p1` (서로 다른 이벤트는 둘인데 3 이 됩니다)\n'
     '- 이벤트마다 실린 것은 이벤트 ID 와 글뿐이라, "지금 좋아요 수" 를 그대로 쓸 수는 없습니다. 이벤트 ID 의 숫자 크기는 도착 순서와 상관없습니다.\n'
     '- 채점은 순서를 섞고 같은 이벤트를 다시 넣은 입력을 여러 번 넣어 봅니다. 큰 번호의 이벤트가 먼저 오기도 합니다.',
     '"이미 센 이벤트" 를 어딘가 기억해야 합니다. Redis 의 집합(set)에 넣는 `SADD` 는 새로 들어갔으면 1, 이미 있었으면 0 을 돌려줍니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{RC}\"\n"
     "while read eid post; do\n"
     "  [ \"$($R sadd seen:$post $eid)\" = 1 ] || continue\n"
     "  $R hincrby likes $post 1 >/dev/null\n"
     "done\n"
     "EOF\n"
     f"{RC} del likes seen:p1; {W2} < /srv/lab/g2/sample.txt; {RC} hget likes p1\n\n"
     "# 1 을 더하는 반영은 받은 횟수만큼 커지므로, 이벤트 ID 로 이미 센 것을 기억해 한 번만 센다. 마지막 번호만 기억하는 방식은 순서가 뒤섞이면 아직 세지 않은 이벤트를 버린다. 기억하기와 더하기 사이에 죽을 수 있다면 둘을 한 번에 묶는다",
     S2, [chk('순서가 섞이고 중복된 이벤트를 받아도 서로 다른 이벤트 수만큼 센다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; [ "$({RC} hget likes $a)" = 8 ] && [ "$({RC} hget likes $b)" = 5 ]'),
          chk('같은 입력을 다시 넣어도 수가 늘지 않는다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; {W2} < /tmp/g2.ev >/dev/null 2>&1; [ "$({RC} hget likes $a)" = 8 ] && [ "$({RC} hget likes $b)" = 5 ]'),
          chk('큰 번호를 센 뒤에 늦게 온 처음 보는 이벤트도 센다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; printf "x$k-0 $a\\nx$k-8 $a\\n" | {W2} >/dev/null 2>&1; [ "$({RC} hget likes $a)" = 9 ]')])

# ---------------------------------------------------------------- 3 어긋난 상품만 원본 쪽으로
RECON3 = ("#!/bin/sh\n# 어긋남 검사. 원본 db/상품번호(가격 한 줄)와 Redis 해시 price 를 비교한다. 사용: reconcile.sh\n"
          "D=/srv/lab/g3\n"
          f"R=\"{RC}\"\n"
          "n_db=$(ls $D/db | wc -l)\n"
          "n_cache=$($R hlen price)\n"
          "if [ \"$n_db\" = \"$n_cache\" ]; then echo OK; else echo \"개수가 다름: 원본 $n_db 캐시 $n_cache\"; fi\n")
S3 = up('g3', [('reconcile.sh', RECON3)], ['db'],
        f"for i in 1 2 3 4; do echo $((i * 111)) > /srv/lab/g3/db/p$i; done; {RC} hset price p1 111 p2 999 p3 333 p9 444 >/dev/null")
W3 = '/srv/lab/g3/reconcile.sh'
G3 = '/srv/lab/g3'
DR3 = '/srv/lab/g3/drift.txt'
# 채점: 원본 200개와 같은 캐시를 만든 뒤, 값 셋을 바꾸고 둘을 지우고 원본에 없는 것 둘을 넣는다. 기대 목록은 /tmp/g3.want
SET3 = (f'rm -f {G3}/db/*; k=1$(date +%N); o=$((k % 40)); '
        f'awk -v s=$((k % 100000)) \'BEGIN {{ srand(s); for (i = 1; i <= 200; i++) printf "p%03d %d\\n", i, int(rand() * 9000) + 100 }}\' > /tmp/g3.all; '
        f'while read id v; do echo $v > {G3}/db/$id; done < /tmp/g3.all; {RC} del price >/dev/null; {RC} hset price $(cat /tmp/g3.all) >/dev/null; '
        'c1=$(printf p%03d $((o + 1))); c2=$(printf p%03d $((o + 61))); c3=$(printf p%03d $((o + 121))); m1=$(printf p%03d $((o + 31))); m2=$(printf p%03d $((o + 151))); x1=zz${k}a; x2=zz${k}b; '
        f'for c in $c1 $c2 $c3; do {RC} hset price $c 1 >/dev/null; done; {RC} hdel price $m1 $m2 >/dev/null; {RC} hset price $x1 5 $x2 6 >/dev/null; '
        'printf "%s\\n" $c1 $c2 $c3 $m1 $m2 $x1 $x2 | sort > /tmp/g3.want; '
        f'cat {G3}/db/* | md5sum > /tmp/g3.dbsum; sort /tmp/g3.all | tr " " "\\t" > /tmp/g3.allt; ')
SAME3 = (f'[ "$({RC} hlen price)" = 200 ] && {RC} hgetall price | paste - - | sort | cmp -s - /tmp/g3.allt')
b.nt('어긋남 검사가 개수만 세서 틀린 가격을 놓친다',
     f'`{W3}` 를 고쳐서, **원본과 캐시가 다른 상품의 번호를 `{DR3}` 에 남기고, 그 상품들만 원본에 맞게 고치게** 하세요.\n\n'
     '- 다른 상품이란 값이 다른 것, 원본에만 있는 것, 캐시에만 있는 것입니다. `drift.txt` 에는 상품 번호를 한 줄에 하나씩 `sort` 순서로 적고, 어긋난 것이 없으면 빈 파일로 둡니다.\n'
     f'- 지금 상태 확인: `{W3}; ls {G3}/db; {RC} hgetall price` (값이 다르고 원본에 없는 상품이 있는데 개수가 같아 `OK` 입니다)\n'
     '- 어긋나지 않은 상품은 쓰지 않고, `price` 를 지우거나 통째로 바꾸지 않습니다. 원본 `db/` 는 고치지 않습니다. 채점은 원본 200개에 어긋난 곳을 매번 다르게 심고 Redis 에 가는 명령을 지켜봅니다.',
     '두 쪽을 같은 모양의 "번호 값" 목록으로 만들면 한쪽에만 있는 줄이 어긋난 곳입니다. 고칠 때는 원본에 그 상품이 있는지에 따라 할 일이 다릅니다.',
     f"cat > {W3} <<'EOF'\n"
     "#!/bin/sh\n"
     "D=/srv/lab/g3\n"
     f"R=\"{RC}\"\n"
     "$R hgetall price | paste - - | sort > /tmp/g3.cache\n"
     "for f in $D/db/*; do [ -f \"$f\" ] || continue; printf '%s\\t%s\\n' \"${f##*/}\" \"$(cat $f)\"; done | sort > /tmp/g3.src\n"
     "sort /tmp/g3.cache /tmp/g3.src | uniq -u | cut -f1 | sort -u > $D/drift.txt\n"
     "while read id; do\n"
     "  if [ -f $D/db/$id ]; then $R hset price $id $(cat $D/db/$id) >/dev/null; else $R hdel price $id >/dev/null; fi\n"
     "done < $D/drift.txt\n"
     "echo \"어긋남 $(wc -l < $D/drift.txt)\"\n"
     "EOF\n"
     f"{W3}; cat {DR3}; {W3}\n\n"
     "# 어긋남은 개수가 아니라 값까지 비교해야 찾는다. 고칠 때는 언제나 원본 쪽 값으로 맞추고, 원본에 없는 것은 지운다. 어긋난 것만 고치면 캐시 전체를 다시 쓰지 않아도 된다",
     S3, [chk('어긋난 상품을 모두 찾아 남기고 원본대로 고친다',
              SET3 + f'{W3} >/dev/null 2>&1; cmp -s /tmp/g3.want {DR3} && {SAME3} && cat {G3}/db/* | md5sum | cmp -s - /tmp/g3.dbsum'),
          chk('어긋난 것이 없으면 빈 목록을 남기고 아무것도 고치지 않는다',
              SET3 + f'{W3} >/dev/null 2>&1; {RC} monitor > /tmp/g3.mon & m=$!; i=0; until grep -q "^OK" /tmp/g3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; grep -q "^OK" /tmp/g3.mon || {{ kill $m; exit 1; }}; {W3} >/dev/null 2>&1; {RC} echo g3done >/dev/null; '
              'i=0; until grep -q g3done /tmp/g3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; kill $m; grep -q g3done /tmp/g3.mon && '
              f'[ -f {DR3} ] && [ ! -s {DR3} ] && ! grep -iqE \'"(hset|hmset|hdel|del|unlink|rename)"\' /tmp/g3.mon'),
          chk('어긋나지 않은 상품은 쓰지 않고 price 를 통째로 바꾸지 않는다',
              SET3 + f'{RC} monitor > /tmp/g3.mon & m=$!; i=0; until grep -q "^OK" /tmp/g3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; grep -q "^OK" /tmp/g3.mon || {{ kill $m; exit 1; }}; {W3} >/dev/null 2>&1; {RC} echo g3done >/dev/null; '
              'i=0; until grep -q g3done /tmp/g3.mon || [ $i -gt 50 ]; do sleep 0.1; i=$((i+1)); done; kill $m; grep -q g3done /tmp/g3.mon && '
              '{ grep -iE \'"(hset|hmset|hdel|del|unlink|rename|restore)"\' /tmp/g3.mon > /tmp/g3.w || true; } && ! grep -iqE \'"(del|unlink|rename|restore)"\' /tmp/g3.w && '
              'for id in $(cut -d" " -f1 /tmp/g3.all); do grep -qx "$id" /tmp/g3.want && continue; grep -q "\\"$id\\"" /tmp/g3.w && exit 1 || :; done')])

# 4
b.choice('이미 센 이벤트로 기록한 직후 작업자가 죽었다',
         '2번 실습처럼 `SADD` 로 이벤트 ID 를 기억한 뒤 `HINCRBY` 로 1 을 더합니다. 작업자 여러 개가 이벤트를 나눠 받고, 같은 이벤트가 두 작업자에게 갈 때도 있습니다. 그런데 `SADD` 가 끝나고 `HINCRBY` 를 보내기 전에 작업자가 죽으면, 다시 받은 그 이벤트는 "이미 센 이벤트" 로 건너뛰어 좋아요 하나가 영영 빠집니다. 어떻게 고칠까요?',
         '두 명령 사이에 틈이 있다는 것이 문제입니다.',
         ['`SADD` 가 1 일 때만 `HINCRBY` 하는 판단까지 Lua 스크립트(EVAL)에 넣는다',
          '`HINCRBY` 를 먼저 하고 `SADD` 를 나중에 해서, 죽어도 좋아요가 빠지지 않게 한다',
          '작업자가 죽지 않도록 메모리를 넉넉히 주고, 죽으면 바로 다시 띄운다',
          '`SISMEMBER` 로 처음 보는지 확인한 뒤 `SADD`·`HINCRBY` 를 `MULTI` 로 묶어 보낸다'], 0,
         'Redis 는 Lua 스크립트 하나를 실행하는 동안 다른 명령을 끼우지 않고, 작업자가 스크립트를 보낸 뒤 죽어도 Redis 안에서 끝까지 실행됩니다. `SADD` 가 1 을 돌려줄 때만 `HINCRBY` 하는 분기까지 스크립트 안에 두면, 작업자가 죽어서 "기억했는데 세지 않은" 상태가 생기지 않습니다. 다만 스크립트 안의 뒤 명령이 오류를 내도 앞 명령을 되돌리지는 않으니(롤백 없음), 오류가 날 수 없는 명령으로 짭니다. '
         '순서를 바꾸면 이번에는 더한 뒤 죽은 이벤트가 다시 와서 두 번 셉니다. 메모리를 넉넉히 주면 메모리 부족으로 죽는 일은 줄지만, 배포나 서버 고장으로 죽는 순간의 틈은 그대로 남습니다. `SISMEMBER` 로 확인하고 `MULTI` 로 묶는 방법은 작업자가 하나일 때는 맞습니다(`EXEC` 전에 죽으면 아무것도 쓰이지 않아 다시 받은 이벤트를 셉니다). 하지만 작업자가 여럿이면 같은 이벤트를 받은 두 작업자가 모두 "처음 본다" 고 확인한 뒤 각자 1 을 더할 수 있습니다(`WATCH` 를 더하면 막을 수 있지만 충돌 때 다시 시도해야 합니다).')
# 5
b.fill('처음 보는 이벤트일 때만 세기', '2번 실습에서 `SADD` 는 새로 넣었으면 1, 이미 있었으면 0 을 돌려줍니다. 처음 보는 이벤트일 때만 다음 줄로 가게 빈칸을 채우세요.', '`SADD` 가 새로 넣었을 때 돌려주는 값입니다.',
       '[ "$($R sadd seen:$post $eid)" = {0} ] || continue', ['1', '0', 'OK', 'true'], [0],
       '`SADD` 는 집합에 새로 넣은 원소의 수를 돌려주므로, 처음 보는 ID 면 1, 이미 있던 ID 면 0 입니다. 1 일 때만 통과해 1 을 더합니다. '
       '0 으로 비교하면 이미 센 이벤트만 다시 세고, `OK`·`true` 는 `SADD` 가 돌려주는 값이 아니라 아무 이벤트도 세지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 이벤트 ID 를 글마다 두는 집합에 넣어 보고, 처음 보는 ID 일 때만(SADD 가 1) 수를 올린다
```edit /srv/lab/g2/apply.sh
 while read eid post; do
+  [ "$($R sadd seen:$post $eid)" = 1 ] || continue
   $R hincrby likes $post 1 >/dev/null
```

redis-cli -p 6389 del likes seen:p1; /srv/lab/g2/apply.sh < /srv/lab/g2/sample.txt; redis-cli -p 6389 hget likes p1

# 1 을 더하는 반영은 받은 횟수만큼 커지므로, 이벤트 ID 로 이미 센 것을 기억해 한 번만 센다. 마지막 번호만 기억하는 방식은 순서가 뒤섞이면 아직 세지 않은 이벤트를 버린다. 기억하기와 더하기 사이에 죽을 수 있다면 둘을 한 번에 묶는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/g1/follow.sh', runs=['echo 12 > /srv/lab/g1/pos; /srv/lab/g1/follow.sh; redis-cli -p 6389 hgetall price; cat /srv/lab/g1/pos'], hint='틈은 기록의 첫 번호와 `pos` 를 비교하면 알 수 있습니다. 해시에 넣기는 `$R hset 키 필드 값`, 이름 바꾸기는 `$R rename 옛키 새키` 이고 성공하면 `OK` 를 돌려줍니다. 원본은 기록의 마지막 줄까지 반영된 상태라는 점에서, 다시 채운 뒤의 위치가 정해집니다.', code=r'''
#!/bin/sh
# 가격 캐시 따라가기. changes.log 에서 pos 다음 번호부터 읽어 Redis 해시 price 에 반영하고, 반영한 번호를 pos 에 남긴다. 사용: follow.sh
# changes.log 한 줄: "번호 종류 상품 값"  종류: i(추가) u(수정) d(삭제, 값은 -). 번호는 1씩 늘어난다.
# changes.log 는 최근 것만 남기고 앞쪽 줄을 지운다. 원본 db/상품번호 파일은 changes.log 의 마지막 줄까지 반영된 지금 상태다.
D=/srv/lab/g1
R="redis-cli -p 6389"
pos=$(cat $D/pos 2>/dev/null || echo 0)
first=$(head -1 $D/changes.log | cut -d' ' -f1)       # 남아 있는 기록의 첫 번호
last=$(tail -1 $D/changes.log | cut -d' ' -f1)        # 마지막 번호
ok() { case "$1" in 0|1) ;; *) exit 1 ;; esac; }      # Redis 의 응답이 0·1 이 아니면(오류) 멈춘다

gap=no
#[ first 가 있고 pos + 1 보다 크면 사이의 기록이 지워진 것이다. gap=yes 로 바꾼다
[ -n "$first" ] && [ $first -gt $((pos + 1)) ] && gap=yes
#]
if [ $gap = yes ]; then
  # 원본 db/ 로 새 키 price:new 를 채운다
  o=$($R del price:new) || exit 1; ok "$o"
  n=0
  for f in $D/db/*; do
    [ -f "$f" ] || continue
    #[ price:new 에 상품(파일 이름 ${f##*/})과 가격(파일 내용)을 HSET 으로 넣고, 응답을 o 에 받아 ok "$o" 로 확인한다
    #> 위의 del 줄과 같은 모양이다
    o=$($R hset price:new ${f##*/} $(cat $f)) || exit 1; ok "$o"
    #]
    n=$((n + 1))
  done
  if [ $n -gt 0 ]; then
    #[ price:new 를 price 로 이름을 바꾼다(RENAME). 응답이 OK 가 아니면 1 로 끝낸다
    #> 이름 바꾸기는 한순간에 일어나, 읽는 쪽이 반쯤 채운 값을 보지 않는다
    #| :
    [ "$($R rename price:new price)" = OK ] || exit 1
    #]
  else
    o=$($R del price) || exit 1; ok "$o"               # 원본이 비었으면 price 도 비운다
  fi
  #[ 여기까지 성공했을 때만 pos 를 last 로 옮기고 $D/pos 에도 적는다
  #> 원본은 마지막 기록까지 반영된 상태라, 남은 기록을 다시 반영할 필요가 없다
  pos=$last; echo $pos > $D/pos
  #]
fi
while read seq op id val; do
  [ $seq -le $pos ] && continue
  case $op in
    i|u) $R hset price $id $val >/dev/null ;;
    d) $R hdel price $id >/dev/null ;;
  esac
  echo $seq > $D/pos
done < $D/changes.log
'''),
    3: dict(file='/srv/lab/g3/reconcile.sh', runs=['/srv/lab/g3/reconcile.sh; cat /srv/lab/g3/drift.txt; /srv/lab/g3/reconcile.sh'], desc=[('있는데 개수가 같아 `OK` 입니다)', '있는데 `어긋남 0` 이라고 나옵니다. 원래 검사는 두 쪽의 개수만 비교했습니다)')], hint='`sort 파일1 파일2` 는 두 파일을 합쳐 정렬하고, `uniq -u` 는 한 번만 나온 줄을 고릅니다. `cut -f1` 은 탭으로 나눈 첫 칸입니다. 해시의 한 칸은 `$R hset price 번호 값` 으로 넣고 `$R hdel price 번호` 로 지웁니다.', code=r'''
#!/bin/sh
# 어긋남 검사. 원본 db/상품번호(가격 한 줄)와 Redis 해시 price 를 비교한다. 사용: reconcile.sh
D=/srv/lab/g3
R="redis-cli -p 6389"
# 두 쪽을 같은 모양 "상품번호<탭>값" 으로 만든다
$R hgetall price | paste - - | sort > /tmp/g3.cache
for f in $D/db/*; do [ -f "$f" ] && printf '%s\t%s\n' "${f##*/}" "$(cat $f)"; done | sort > /tmp/g3.src

#[ 두 파일을 합쳐 한 번만 나오는 줄을 고르고(sort | uniq -u), 상품번호(첫 칸)만 겹치지 않게 drift.txt 에 적는다
#> 양쪽에 똑같이 있는 줄은 두 번 나온다. 값이 다르거나 한쪽에만 있는 줄만 한 번 나온다
#| : > $D/drift.txt
sort /tmp/g3.cache /tmp/g3.src | uniq -u | cut -f1 | sort -u > $D/drift.txt
#]
while read id; do
  if [ -f $D/db/$id ]; then
    #[ 원본에 있는 상품: price 의 이 상품을 원본 값(파일 내용)으로 넣는다(HSET)
    #| :
    $R hset price $id $(cat $D/db/$id) >/dev/null
    #]
  else
    #[ 원본에 없는 상품: price 에서 이 상품만 지운다(HDEL)
    #| :
    $R hdel price $id >/dev/null
    #]
  fi
done < $D/drift.txt
echo "어긋남 $(wc -l < $D/drift.txt)"
'''),
})

if __name__ == '__main__':
    preview(b)
