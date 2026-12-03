import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 915: 파생 데이터 심화 실습 (시스템 설계 단원 95, 2026-12-03 사용자: "깊지만 실습이 없다면 ... 실습을 추가").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 4번 행. 심화 규칙(docs/specs/spec_advanced_sets.md): 상황만 주고 방법은 고르게 한다, 힌트는 방향만.
# 원본 DB 대신 파일(db/상품번호 에 가격)과 변경 기록 파일, 파생 저장소는 Redis 해시. 샌드박스 etude-linux: sh=dash, redis-server·awk(mawk)·comm·paste 있음, python3·jq 없음.
# 비교한 세트:
#  - 912·913(판단 퀴즈): 1 변경 기록에 틈이 생기면 원본으로 다시 채우고 이어 가기(912:4·8), 2 버전으로 늦은·중복 변경 버리기(913:3), 3 원본과 비교해 어긋난 것만 원본 쪽으로 고치기(912:6·913:5)를 손으로 한다. 퀴즈 보기 문장은 다시 쓰지 않는다.
#  - 914(파생 데이터 첫 실습): 삭제 반영·실린 값 쓰기·새 키에 다시 만들기. 여기서는 그것을 전제로, 언제 다시 채울지 판단하고(1), 순서가 뒤섞인 입력(2), 어긋난 것만 골라 고치기(3)를 다룬다.
#  - 869:3(버전 번호로 늦은 이벤트 버리기, 퀴즈): 2번은 같은 생각을 Redis 해시 두 개로 직접 짜고, 같은 버전의 재전송까지 채점한다.
#  - 907(형식 버전으로 다시 계산)·910·911: 배치 다시 만들기다. 3번은 전체를 다시 만들지 않고 어긋난 상품만 고치는지를 monitor 로 본다.
# 새 각도: 1 기록의 틈을 알아차려 원본으로 다시 채우고 위치를 옮기기 2 버전이 작거나 같은 변경 버리기 3 어긋난 상품만 찾아 원본 쪽으로 고치기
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

b = SetBuilder(915, '파생 데이터 심화 실습: 지워진 변경 기록, 뒤섞여 오는 버전, 어긋난 상품만 고치기',
               '오래 멈췄던 따라가기 작업자가 지워진 기록을 건너뛰어 캐시가 영영 어긋나고, 순서가 뒤섞여 오는 변경이 새 가격을 옛 가격으로 덮고, 어긋남 검사가 개수만 세서 틀린 가격을 놓치는 문제를 직접 겪습니다. '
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
b.nt('사흘 멈췄던 작업자가 지워진 변경 기록을 건너뛰고 따라간다',
     f'`{W1}` 를 고쳐서, **`pos` 다음 번호가 `changes.log` 에 더는 없으면(기록에 틈이 생겼으면) 원본 `db/` 로 `price` 를 다시 채운 뒤 이어서 따라가게** 하세요. 틈이 없으면 지금처럼 이어서만 반영하고 다시 채우지 않습니다.\n\n'
     f'- 지금 상태 확인: `head -1 {G1}/changes.log; cat {G1}/pos; {W1}; {RC} hgetall price` (12 다음인 13~40 이 지워졌는데 그대로 이어 가서, 원본과 다른 `p2` 와 원본에 없는 `p5` 가 남습니다)\n'
     '- 다시 채운 뒤의 `pos` 는 이미 원본에 반영된 기록을 다시 반영하지 않을 만큼 앞으로 옮겨야 합니다. 이후 붙는 기록은 이어서 반영해야 합니다.\n'
     '- 채점은 틈이 있을 때·없을 때·딱 이어질 때를 만들어 돌리고, 다시 채웠다면 사라질 표시 필드로 다시 채웠는지 봅니다.',
     '틈은 기록의 첫 번호와 `pos` 를 비교하면 알 수 있습니다. 원본은 기록의 마지막 줄까지 반영된 상태라는 점에서, 다시 채운 뒤의 위치가 정해집니다.',
     f"cat > /tmp/g1.fix <<'EOF'\n"
     "first=$(head -1 $D/changes.log | cut -d' ' -f1)\n"
     "if [ -n \"$first\" ] && [ $first -gt $((pos + 1)) ]; then\n"
     "  last=$(tail -1 $D/changes.log | cut -d' ' -f1)\n"
     "  $R del price:new >/dev/null\n"
     "  for f in $D/db/*; do $R hset price:new ${f##*/} $(cat $f) >/dev/null; done\n"
     "  $R rename price:new price >/dev/null\n"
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
          chk('기록이 pos 바로 다음 번호부터 이어지면 틈이 아니다',
              state1(49) + f'{W1} >/dev/null 2>&1; [ "$({RC} hexists price keep$k)" = 1 ] && [ "$({RC} hget price x1)" = "$(cat {G1}/db/x1)" ] && [ "$(cat {G1}/pos)" = 55 ]')])

# ---------------------------------------------------------------- 2 버전이 작거나 같은 변경 버리기
APPLY2 = ("#!/bin/sh\n# 가격 변경 반영. 표준 입력의 한 줄: \"상품 버전 가격\". 가격은 Redis 해시 price, 버전은 해시 ver 에 둔다. 사용: apply.sh < 변경들\n"
          "# 변경은 두 경로(실시간 알림, 밤의 재전송)로 와서 순서가 뒤섞이고 같은 변경이 다시 오기도 한다. 버전은 상품마다 1부터 1씩 는다.\n"
          f"R=\"{RC}\"\n"
          "while read id v p; do\n"
          "  $R hset price $id $p >/dev/null\n"
          "  $R hset ver $id $v >/dev/null\n"
          "done\n")
S2 = up('g2', [('apply.sh', APPLY2)], [], "printf 'p1 3 300\\np1 1 100\\np1 2 200\\n' > /srv/lab/g2/sample.txt")
W2 = '/srv/lab/g2/apply.sh'
# 채점: 상품 a·b 의 버전 1~6. 가장 큰 버전을 맨 앞에 두고 나머지를 섞고, 일부는 두 번 넣는다
EV2 = ('k=$(date +%N); a=a$k; b=b$k; '
       '{ echo "$a 6 60$k"; echo "$b 6 77$k"; for v in 1 2 3 4 5 3 1; do echo "$a $v ${v}0"; echo "$b $v ${v}7"; done | awk \'BEGIN { srand() } { print rand() "\\t" $0 }\' | sort | cut -f2-; } > /tmp/g2.ev; ')
b.nt('순서가 뒤섞여 온 변경이 새 가격을 옛 가격으로 덮는다',
     f'`{W2}` 를 고쳐서, **상품마다 지금 저장된 버전보다 큰 버전의 변경만 반영하게** 하세요. 버전이 작거나 같은 변경은 가격도 버전도 쓰지 않습니다. 처음 보는 상품은 반영합니다.\n\n'
     f'- 지금 상태 확인: `{W2} < /srv/lab/g2/sample.txt; {RC} hget price p1` (버전 3 의 300 이 아니라 마지막에 온 200 이 남습니다)\n'
     '- 채점은 순서를 섞고 같은 변경을 다시 넣은 입력을 여러 번 넣어 봅니다. 같은 버전인데 가격이 다른 변경도 넣어 봅니다.',
     '상품의 지금 버전을 먼저 읽어 비교하세요. 셸의 `[ 수 -gt 수 ]` 는 수를 비교하고, 값이 없으면 `${변수:-0}` 처럼 기본값을 둘 수 있습니다.',
     f"cat > {W2} <<'EOF'\n"
     "#!/bin/sh\n"
     f"R=\"{RC}\"\n"
     "while read id v p; do\n"
     "  old=$($R hget ver $id)\n"
     "  [ \"$v\" -gt \"${old:-0}\" ] || continue\n"
     "  $R hset price $id $p >/dev/null\n"
     "  $R hset ver $id $v >/dev/null\n"
     "done\n"
     "EOF\n"
     f"{RC} del price ver; {W2} < /srv/lab/g2/sample.txt; {RC} hget price p1\n\n"
     "# 순서와 중복을 막을 수 없는 입력은 변경마다 버전을 실어 보내고, 받는 쪽이 저장된 버전보다 큰 것만 반영한다. 여러 작업자가 동시에 반영한다면 읽고 비교하고 쓰는 일을 한 번에(원자적으로) 해야 한다",
     S2, [chk('순서가 섞이고 중복된 변경을 받아도 가장 큰 버전의 가격이 남는다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; [ "$({RC} hget price $a)" = "60$k" ] && [ "$({RC} hget price $b)" = "77$k" ] && [ "$({RC} hget ver $a)" = 6 ]'),
          chk('같은 입력을 다시 넣어도 결과가 같다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; {W2} < /tmp/g2.ev >/dev/null 2>&1; [ "$({RC} hget price $a)" = "60$k" ] && [ "$({RC} hget ver $b)" = 6 ]'),
          chk('같은 버전의 다른 가격은 쓰지 않는다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; echo "$a 6 1" | {W2} >/dev/null 2>&1; [ "$({RC} hget price $a)" = "60$k" ]'),
          chk('더 큰 버전이 오면 반영한다',
              EV2 + f'{W2} < /tmp/g2.ev >/dev/null 2>&1; echo "$a 7 70" | {W2} >/dev/null 2>&1; [ "$({RC} hget price $a)" = 70 ] && [ "$({RC} hget ver $a)" = 7 ]')])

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
        f'cat {G3}/db/* | md5sum > /tmp/g3.dbsum; ')
SAME3 = (f'sort /tmp/g3.all | tr " " "\\t" > /tmp/g3.allt; [ "$({RC} hlen price)" = 200 ] && {RC} hgetall price | paste - - | sort | cmp -s - /tmp/g3.allt')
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
     "for f in $D/db/*; do printf '%s\\t%s\\n' \"${f##*/}\" \"$(cat $f)\"; done | sort > /tmp/g3.src\n"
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
              SET3 + f'{W3} >/dev/null 2>&1; {RC} monitor > /tmp/g3.mon & m=$!; sleep 0.3; {W3} >/dev/null 2>&1; sleep 0.3; kill $m; '
              f'[ -f {DR3} ] && [ ! -s {DR3} ] && ! grep -iqE \'"(hset|hmset|hdel|del|unlink|rename)"\' /tmp/g3.mon'),
          chk('어긋나지 않은 상품은 쓰지 않고 price 를 통째로 바꾸지 않는다',
              SET3 + f'{RC} monitor > /tmp/g3.mon & m=$!; sleep 0.3; {W3} >/dev/null 2>&1; sleep 0.3; kill $m; '
              'grep -iE \'"(hset|hmset|hdel|del|unlink|rename|restore)"\' /tmp/g3.mon > /tmp/g3.w; ! grep -iqE \'"(del|unlink|rename|restore)"\' /tmp/g3.w && '
              'for id in $(cut -d" " -f1 /tmp/g3.all); do grep -qx "$id" /tmp/g3.want && continue; grep -q "\\"$id\\"" /tmp/g3.w && exit 1; done; true')])

# 4
b.choice('작업자 둘이 같은 상품의 변경을 동시에 반영한다',
         '2번 실습의 반영 스크립트를 작업자 둘이 동시에 돌립니다. 한 작업자가 버전 5를, 다른 작업자가 버전 6을 같은 상품에 거의 동시에 반영하자, 가끔 가격은 버전 5의 값인데 버전은 6으로 남습니다. 어떻게 고칠까요?',
         '"읽기 → 비교 → 쓰기" 사이에 다른 작업자가 끼어들 수 있습니다.',
         ['비교와 두 쓰기를 Lua 스크립트(EVAL)로 묶어 Redis 안에서 한 번에 한다',
          '작업자마다 반영하기 전에 0.1초씩 기다려, 두 작업자의 쓰기가 겹치지 않게 한다',
          '가격과 버전을 쓰는 순서를 바꿔, 버전을 먼저 쓰고 가격을 나중에 쓰게 한다',
          '작업자를 둘로 늘린 것이 원인이니, 반영은 언제나 작업자 하나만 맡아서 하게 줄인다'], 0,
         '두 작업자가 같은 버전을 읽고 둘 다 "더 크다" 고 판단한 뒤, 쓰기가 섞이면 가격과 버전이 어긋납니다. Redis 의 Lua 스크립트는 실행되는 동안 다른 명령이 끼어들지 않으므로, 비교와 두 쓰기를 한 스크립트로 묶으면 한 번에 일어납니다. 상품 번호로 작업자를 나눠 한 상품을 한 작업자만 맡게 하는 방법도 있습니다. '
         '기다리기는 겹칠 확률만 바꾸고, 쓰는 순서를 바꿔도 끼어들 틈은 그대로입니다. 하나로 줄이면 맞지만 늘린 이유인 처리량을 잃습니다.')
# 5
b.fill('저장된 버전보다 큰 변경만 반영하기', '2번 실습에서 같은 버전이 다시 오면 아무것도 쓰지 않아야 합니다. 빈칸에 들어갈 비교 연산자를 고르세요.', '같은 버전은 통과하면 안 됩니다.',
       '[ "$v" {0} "${old:-0}" ] || continue', ['-gt', '-ge', '-lt', '-ne'], [0],
       '`-gt` 는 "더 크다" 라서 저장된 버전보다 큰 변경만 통과합니다. 같은 버전이 다시 오면 걸러져 아무것도 쓰지 않습니다. '
       '`-ge` 는 같은 버전도 통과시켜 같은 버전의 다른 가격이 덮어쓰고, `-lt` 는 옛 버전만 통과시키며, `-ne` 는 옛 버전이 와도 통과시킵니다.')

if __name__ == '__main__':
    preview(b)
