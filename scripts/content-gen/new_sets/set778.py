import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 778: 캐시 실습 (단원 76 "캐시" 의 실습 짝, 시스템 설계). 방향: Redis 명령을 외우는 연습이 아니라, 동시에 몰리는 요청 아래에서 캐시가 만료되는 순간을
# 실제로 재현하고 "원본이 몇 번 불렸나"를 재서 완화책을 채점한다. 모든 과제는 느린 원본(sleep 이 든 backend.sh)이 calls.log 에 남기는 호출 기록으로 판단한다.
# 비교한 세트(전체 분야의 Redis·캐시 터미널과 퀴즈를 DB 에서 질의해 확인):
#  - 88(Redis 설정 읽기), 102(OOM 쓰기 거부·연결 거부·slowlog·TTL 없는 키·붙잡힌 연결): 운영 장애 진단이라 동시성이나 원본 호출 수를 재는 과제는 없다.
#  - 527(캐시 미스 한 번 손으로 따라하기, SET NX 로 락 한 번 잡기, 만료 유지하며 값 바꾸기): 한 명이 명령을 한 번씩 치는 연습이다. 여기서는 12건이 실제로 동시에 몰리는 상황에서 호출 수를 센다.
#  - 767(적중률 구하기·큰 키 찾기·메모리 정책·느린 리포트 스크립트 앞에 캐시 두기): 단순 cache-aside 도입과 운영 지표. 만료 순간의 동작·부하 완화는 없다.
#  - 시스템 설계 단원 76 퀴즈(776·777)는 판단 문제이고, 이 세트는 그 판단을 재현하고 측정한다.
# 이 세트의 새 각도(전부 "원본 호출 횟수·응답 지연·TTL 분포"를 재서 채점):
#  1 같은 인기 키가 만료되는 순간 12건이 동시에 와도 원본은 한 번만(대기하는 요청도 값을 받고, 원본이 실패해도 잠금이 남지 않는다)
#  2 같은 배치로 채운 키 300개의 TTL 이 한 시각에 몰리지 않게 흩뜨리기(TTL 분포를 잰다)
#  3 없는 상품 번호를 반복 요청하는 호출이 매번 원본까지 간다: "없음"도 짧게 캐시하되 나중에 생기면 곧 보인다
#  4 만료 직전 값을 읽는 요청이 원본을 기다리지 않고(지연 측정) 한 요청만 뒤에서 새로 채운다
#  5 배포로 캐시가 비었을 때: 접속 기록에서 상위 상품만 골라 원본에서 한 번씩 미리 채운다(로그의 노이즈 경로, 두 번째 로그로 재확인)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RC = 'redis-cli -p 6391'
b = SetBuilder(778, '캐시 실습: 만료되는 순간 원본이 겹쳐 불리는 문제, 한꺼번에 비는 키, 없는 번호의 반복 조회, 만료 직전 값의 지연, 배포 직후 빈 캐시',
               '느린 원본 앞에 Redis 캐시를 둔 작은 서비스를 실제로 몰아 쳐 보면서, 캐시가 만료되는 순간에 원본이 몇 번 불리는지, 키들의 만료 시각이 얼마나 몰리는지, 없는 번호를 반복해서 조회하면 어떻게 되는지, 만료 직전 값을 읽는 요청이 얼마나 기다리는지, 배포 직후 빈 캐시에 첫 요청이 몰리면 어떻게 되는지를 숫자로 재고 줄입니다. '
               '정답은 설계 그림이 아니라 호출 횟수와 지연 같은 측정값입니다.',
               'linux', '시스템 설계', 76, 812, '🧊',
               [{"title": "Redis SET 명령 (NX, EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"}, {"title": "Redis EXPIRE 명령 (키 만료)", "url": "https://redis.io/docs/latest/commands/expire/"},
                {"title": "AWS Builders' Library: 캐싱 과제와 전략", "url": "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/"}], 778)

def up(t, backend, app, extra='', app_name='app.sh'):
    """작업 폴더를 새로 만들고 Redis(6391)를 빈 상태로 띄운 뒤 원본과 앱 스크립트를 놓는다"""
    files = [(app_name, app)] + ([('backend.sh', backend)] if backend else [])
    return (f"{RC} shutdown nosave >/dev/null 2>&1; pkill -x redis-server 2>/dev/null; sleep 0.3; rm -rf /srv/lab/{t}; mkdir -p /srv/lab/{t}; "
            "redis-server --port 6391 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            f"date +%s%N > /srv/lab/{t}/seed; : > /srv/lab/{t}/calls.log; " + '; '.join(put(f'/srv/lab/{t}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'/srv/lab/{t}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def backend_text(t, delay, mode=''):
    s = ("#!/bin/sh\n# 원본 조회(느리다). 호출될 때마다 calls.log 에 상품 번호를 한 줄 남긴다\n"
         f"D=/srv/lab/{t}\necho \"$1\" >> $D/calls.log\nsleep {delay}\n")
    if mode == 'miss':
        s += 'if [ "$1" -gt 200 ] && [ ! -f "$D/new_$1" ]; then echo "no such item" >&2; exit 2; fi\n'
    s += '[ -f $D/down ] && { echo "origin unavailable" >&2; exit 1; }\n'
    s += 'n=$(printf \'%s%s\' "$(cat $D/seed)" "$1" | cksum | cut -d\' \' -f1)\n'
    if mode == 'rev':
        s += 'r=$(wc -l < $D/calls.log | tr -d \' \')\necho "item-$1-$n-r$r"\n'
    else:
        s += 'echo "item-$1-$n"\n'
    return s

def md5_of(s): return hashlib.md5(s.encode()).hexdigest()

def exp_of(t, id): return f'$(printf \'%s%s\' "$(cat /srv/lab/{t}/seed)" {id} | cksum | cut -d\' \' -f1)'

def burst(t, id, n):
    D = f'/srv/lab/{t}'
    return (f"i=0; while [ $i -lt {n} ]; do ( timeout 9 {D}/app.sh {id} > {D}/.o$i 2>/dev/null; echo $? > {D}/.e$i ) & i=$((i+1)); done; wait; ")

# ---------------------------------------------------------------- 1 만료 순간 겹치는 원본 조회
APP1 = ("#!/bin/sh\n# 상품 상세 조회: 캐시에 있으면 그대로, 없으면 원본에서 가져와 60초 캐시한다\nD=/srv/lab/t1\nR=\"redis-cli -p 6391\"\nid=\"$1\"\n"
        "v=$($R get item:$id)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\nv=$($D/backend.sh \"$id\") || exit 1\n$R set item:$id \"$v\" EX 60 >/dev/null\necho \"$v\"\n")
BK1 = backend_text('t1', 1)
T1 = '/srv/lab/t1'
T1_VALS = (f"n={exp_of('t1', 7)}; e=\"item-7-$n\"; i=0; while [ $i -lt 12 ]; do [ \"$(cat {T1}/.o$i 2>/dev/null)\" = \"$e\" ] && [ \"$(cat {T1}/.e$i 2>/dev/null)\" = 0 ] || r=1; i=$((i+1)); done; ")
b.nt('인기 상품 7번의 캐시가 비는 순간 원본 조회가 열두 번 겹친다',
     f"상품 상세 서버(`{T1}/app.sh 상품번호`)는 상품을 Redis(포트 6391)에 `item:상품번호` 키로 60초 캐시합니다. 원본 조회(`{T1}/backend.sh`)는 1초가 걸리고, 호출될 때마다 `{T1}/calls.log` 에 한 줄을 남깁니다. "
     "인기 상품 7번은 캐시가 비는 순간 요청이 한꺼번에 몰립니다.\n\n"
     f"직접 재현해 보세요: `redis-cli -p 6391 flushall` 로 캐시를 비우고 `: > {T1}/calls.log` 로 기록을 지운 뒤, 7번을 동시에 12건 요청(`for i in $(seq 12); do {T1}/app.sh 7 & done; wait`)하고 `wc -l < {T1}/calls.log` 를 보면 원본이 몇 번 불렸는지 나옵니다.\n\n"
     f"`{T1}/app.sh` 를 고쳐서 다음을 모두 만족시키세요.\n"
     "1. 캐시가 빈 상태에서 같은 상품이 동시에 몇 건 오든 원본은 **한 번만** 불리고, 요청 12건이 **모두 올바른 값**을 받아 성공(종료 코드 0)합니다.\n"
     "2. 값은 지금처럼 `item:상품번호` 문자열 키에 60초 안팎(1~120초)으로 캐시합니다. 만료 시간을 크게 늘려서 피하는 방법은 안 됩니다.\n"
     "3. 원본이 에러(종료 코드 1)로 끝나는 일이 있어도, 그 직후 다시 요청하면 6초 안에 정상적으로 다시 시도되어 값을 받아야 하고, 만료 시간 없이 영원히 남는 키가 생기면 안 됩니다.\n"
     "`backend.sh` 는 고치지 마세요.",
     '"지금 원본에서 가져오는 중이다"라는 표시를 여러 요청이 동시에 달려들어도 하나만 성공하게 남길 수 있는 방법을 찾아 보세요. 표시를 잡지 못한 요청은 무엇을 해야 할지, 그리고 표시를 잡은 요청이 중간에 실패하면 표시가 어떻게 되어야 할지도 생각해 보세요.',
     f"cat > {T1}/app.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/t1\nR=\"redis-cli -p 6391\"\nid=\"$1\"\nv=$($R get item:$id)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\n"
     "i=0\nwhile [ $i -lt 100 ]; do\n"
     "  # 한 요청만 잠금을 잡는다 (NX: 없을 때만, EX 10: 잡은 쪽이 죽어도 10초 뒤 자동 해제)\n"
     "  if [ \"$($R set lock:item:$id 1 NX EX 10)\" = OK ]; then\n"
     "    v=$($R get item:$id)   # 기다리는 사이에 다른 요청이 채웠는지 다시 본다\n"
     "    if [ -z \"$v\" ]; then\n"
     "      if v=$($D/backend.sh \"$id\"); then $R set item:$id \"$v\" EX 60 >/dev/null; else $R del lock:item:$id >/dev/null; exit 1; fi\n"
     "    fi\n"
     "    $R del lock:item:$id >/dev/null\n    echo \"$v\"; exit 0\n  fi\n"
     "  sleep 0.2   # 못 잡은 요청은 잠깐 기다렸다가 캐시를 다시 읽는다\n"
     "  v=$($R get item:$id)\n  if [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\n  i=$((i+1))\ndone\nexit 1\nEOF\n"
     f"{RC} flushall; : > {T1}/calls.log; for i in $(seq 12); do {T1}/app.sh 7 & done; wait; wc -l < {T1}/calls.log   # 1\n\n"
     "# 잠금에 만료(EX)를 걸어 두면 잠금을 잡은 요청이 중간에 죽어도 막히지 않습니다. 원본이 실패하면 잠금을 풀고 끝내서 다음 요청이 바로 다시 시도합니다.\n"
     "# 못 잡은 요청은 값을 직접 가져오지 않고 캐시가 채워지기를 기다립니다. 그래야 원본 호출이 한 번으로 유지됩니다.",
     up('t1', BK1, APP1),
     [chk('캐시가 비어 있을 때 동시에 12건이 와도 모두 올바른 값을 받아 성공한다',
          f"chmod +x {T1}/app.sh; {RC} flushall >/dev/null; : > {T1}/calls.log; rm -f {T1}/down; " + burst('t1', 7, 12) + "r=0; " + T1_VALS + f"rm -f {T1}/.o* {T1}/.e*; exit $r"),
      chk('그때 느린 원본은 한 번만 불리고, 값이 캐시에 있을 때는 아예 불리지 않는다',
          f"chmod +x {T1}/app.sh; {RC} flushall >/dev/null; : > {T1}/calls.log; rm -f {T1}/down; " + burst('t1', 7, 12) + f"c=$(wc -l < {T1}/calls.log); timeout 5 {T1}/app.sh 7 >/dev/null 2>&1; c2=$(wc -l < {T1}/calls.log); rm -f {T1}/.o* {T1}/.e*; [ \"$c\" -eq 1 ] && [ \"$c2\" -eq 1 ]"),
      chk('캐시 값의 만료 시간은 60초 안팎으로 유지된다',
          f"chmod +x {T1}/app.sh; {RC} flushall >/dev/null; rm -f {T1}/down; timeout 9 {T1}/app.sh 7 >/dev/null 2>&1; t=$({RC} ttl item:7); [ \"$t\" -ge 1 ] && [ \"$t\" -le 120 ]"),
      chk('원본이 실패해도 영원히 남는 키가 없고 곧바로 다시 요청하면 성공한다',
          f"chmod +x {T1}/app.sh; {RC} flushall >/dev/null; : > {T1}/calls.log; touch {T1}/down; timeout 9 {T1}/app.sh 7 >/dev/null 2>&1; rm -f {T1}/down; "
          f"for k in $({RC} --scan); do [ \"$({RC} ttl $k)\" = -1 ] && exit 1; done; n={exp_of('t1', 7)}; [ \"$(timeout 6 {T1}/app.sh 7 2>/dev/null)\" = \"item-7-$n\" ]"),
      chk('원본 스크립트는 그대로다', f"[ \"$(md5sum < {T1}/backend.sh | cut -d' ' -f1)\" = {md5_of(BK1)} ]")])

# ---------------------------------------------------------------- 2 같은 시각에 비는 키 300개
WARM2 = ("#!/bin/sh\n# 새벽 배치: 상품 300개를 캐시에 미리 채운다 (값은 설명을 위해 단순하게 value-번호)\n"
         "i=1\nwhile [ $i -le 300 ]; do echo \"SET item:$i value-$i EX 600\"; i=$((i+1)); done | redis-cli -p 6391 >/dev/null\n")
T2 = '/srv/lab/t2'
T2_RUN = f"chmod +x {T2}/warm.sh; {RC} flushall >/dev/null; timeout 10 {T2}/warm.sh >/dev/null 2>&1; "
T2_TTL = f"awk 'BEGIN{{for(i=1;i<=300;i++)print \"TTL item:\" i}}' | {RC} > {T2}/.ttl; "
b.nt('매일 같은 시각에 상품 캐시 300개가 한꺼번에 비면서 원본이 튄다',
     f"새벽 3시 배치(`{T2}/warm.sh`)가 상품 300개를 Redis(포트 6391)에 `item:1` ~ `item:300` 으로 채웁니다. 모든 키가 같은 순간에 만들어지고 같은 만료 시간(600초)을 받아서, **10분 뒤 300개가 같은 초에 한꺼번에 비고** 요청이 몰리면 원본이 그 순간 튑니다. "
     "채워 둔 값은 그대로 두고 **만료 시각이 한 시각에 몰리지 않도록** 배치를 고치세요.\n\n"
     "- 키 300개와 값(`value-번호`)은 그대로여야 합니다.\n"
     "- 키마다 남은 시간은 600초에서 ±30%(420~780초) 안이어야 합니다. 너무 짧게 하면 캐시 효과가 줄고, 너무 길게 하면 오래된 값이 남습니다.\n"
     "- 같은 남은 시간을 가진 키가 30개(10%)를 넘으면 안 되고, 가장 길게 남은 키와 가장 짧게 남은 키의 차이가 100초 이상이어야 합니다.\n"
     "배치를 실행한 직후 `redis-cli -p 6391 ttl item:1` 같은 명령으로 확인할 수 있습니다.",
     '`TTL` 을 여러 키에 찍어 보면 값이 어떻게 분포하는지 보입니다. 모든 키가 같은 값을 받는 줄을 찾아서, 키마다 조금씩 다른 값을 받게 만드세요. 무작위여도 되고 번호로 계산해도 됩니다.',
     f"cat > {T2}/warm.sh <<'EOF'\n#!/bin/sh\n# 만료를 600초 기준으로 0~179초씩 흩뜨린다 (키 번호로 계산해도 되고 난수여도 된다)\n"
     "i=1\nwhile [ $i -le 300 ]; do echo \"SET item:$i value-$i EX $((540 + (i * 7) % 180))\"; i=$((i+1)); done | redis-cli -p 6391 >/dev/null\nEOF\n"
     f"{T2}/warm.sh; for i in 1 2 3 4 5; do {RC} ttl item:$i; done\n\n"
     "# 키 300개가 같은 초에 만료되면 그 순간 300건의 원본 조회가 겹칩니다. 만료 시간에 작은 편차(지터)를 더하면 같은 일이 수백 초에 걸쳐 나뉩니다.",
     up('t2', None, WARM2, app_name='warm.sh'),
     [chk('키 300개와 값이 그대로 채워진다',
          T2_RUN + f"[ \"$({RC} dbsize)\" = 300 ] || exit 1; awk 'BEGIN{{for(i=1;i<=300;i++)print \"GET item:\" i}}' | {RC} > {T2}/.got; awk 'BEGIN{{for(i=1;i<=300;i++)print \"value-\" i}}' > {T2}/.exp; cmp -s {T2}/.got {T2}/.exp; r=$?; rm -f {T2}/.got {T2}/.exp; exit $r"),
      chk('만료 시각이 한 시각에 몰리지 않는다 (같은 남은 시간을 가진 키가 10% 이하)',
          T2_RUN + T2_TTL + f"m=$(sort {T2}/.ttl | uniq -c | sort -rn | head -1 | awk '{{print $1}}'); rm -f {T2}/.ttl; [ \"${{m:-999}}\" -le 30 ]"),
      chk('남은 시간이 600초에서 ±30% 안이고 넓게 흩어져 있다',
          T2_RUN + T2_TTL + f"awk 'NR==1{{mn=$1;mx=$1}} {{if($1<mn)mn=$1; if($1>mx)mx=$1}} END{{exit !(NR==300 && mn>=420 && mx<=780 && mx-mn>=100)}}' {T2}/.ttl; r=$?; rm -f {T2}/.ttl; exit $r")])

# ---------------------------------------------------------------- 3 없는 번호의 반복 조회
BK3 = backend_text('t3', 0.5, 'miss')
APP3 = ("#!/bin/sh\n# 상품 상세 조회: 캐시에 있으면 그대로, 없으면 원본에서 가져와 300초 캐시한다. 없는 상품이면 종료 코드 2 로 끝난다\nD=/srv/lab/t3\nR=\"redis-cli -p 6391\"\nid=\"$1\"\n"
        "v=$($R get item:$id)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\nv=$($D/backend.sh \"$id\") || exit $?\n$R set item:$id \"$v\" EX 300 >/dev/null\necho \"$v\"\n")
T3 = '/srv/lab/t3'
MISS = '$((9000 + $(date +%N | sed "s/^0*//") % 900))'
b.nt('존재하지 않는 상품 번호를 계속 부르는 클라이언트가 매번 느린 원본까지 간다',
     f"`{T3}/app.sh 상품번호` 는 상품 상세를 Redis(포트 6391)에 캐시해 둡니다. 상품은 1~200번만 있고, 없는 번호를 부르면 원본(`{T3}/backend.sh`, 0.5초 걸림, 호출 때마다 `{T3}/calls.log` 에 한 줄)이 종료 코드 2 로 끝나며 `app.sh` 도 종료 코드 2 로 끝납니다. "
     "그런데 버그가 있는 클라이언트가 **없는 번호를 같은 번호로 계속 반복해서** 부르고 있고, 그때마다 원본까지 갑니다.\n\n"
     f"`{T3}/app.sh` 를 고쳐서, **같은 없는 번호를 다시 부르면 원본을 부르지 않고** 똑같이 종료 코드 2 로 끝나게 하세요. 다만 나중에 그 번호의 상품이 실제로 생기면 곧 보여야 하므로, 없다는 기록은 Redis 에 기억해 두되 오래 남기면 안 됩니다(만료 시간 1~120초). "
     "없는 번호 처리 외에 있는 상품의 동작은 지금과 같아야 합니다(캐시가 되고, 값과 종료 코드 0). `backend.sh` 는 고치지 마세요.",
     '"없다"는 답도 원본이 알려 준 결과입니다. 값처럼 Redis 에 기억해 두되, 값과 구별되게 하고 얼마나 오래 기억할지를 신중히 정하세요. 상품이 나중에 생길 수 있다는 점이 힌트입니다.',
     f"cat > {T3}/app.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/t3\nR=\"redis-cli -p 6391\"\nid=\"$1\"\nv=$($R get item:$id)\nif [ -n \"$v\" ]; then echo \"$v\"; exit 0; fi\n"
     "# 없다는 기록이 있으면 원본을 부르지 않고 바로 2 로 끝난다\n[ \"$($R exists miss:$id)\" = 1 ] && { echo \"no such item\" >&2; exit 2; }\n"
     "v=$($D/backend.sh \"$id\"); rc=$?\n"
     "if [ $rc -eq 2 ]; then $R set miss:$id 1 EX 30 >/dev/null; exit 2; fi   # 없다는 기록은 짧게(30초) 남긴다\n"
     "[ $rc -ne 0 ] && exit $rc\n$R set item:$id \"$v\" EX 300 >/dev/null\necho \"$v\"\nEOF\n"
     f"for i in 1 2 3 4 5; do {T3}/app.sh 9999; done; grep -c 9999 {T3}/calls.log   # 1\n\n"
     "# 없다는 기록(음수 캐시)은 값 캐시보다 훨씬 짧게 둡니다. 길게 두면 나중에 생긴 상품이 그 시간 동안 안 보입니다. 값처럼 보이는 문자열을 item 키에 넣지 않고 별도 키로 두면 헷갈리지 않습니다.",
     up('t3', BK3, APP3),
     [chk('같은 없는 번호를 다섯 번 불러도 모두 종료 코드 2 이고 원본은 한 번만 불린다',
          f"chmod +x {T3}/app.sh; M={MISS}; {RC} flushall >/dev/null; : > {T3}/calls.log; rm -f {T3}/new_*; i=0; while [ $i -lt 5 ]; do timeout 5 {T3}/app.sh $M >/dev/null 2>&1; [ $? -eq 2 ] || exit 1; i=$((i+1)); done; [ \"$(grep -c \"^$M$\" {T3}/calls.log)\" -le 1 ]"),
      chk('없다는 기록은 Redis 에 1~120초 만료로만 남는다',
          f"chmod +x {T3}/app.sh; M={MISS}; {RC} flushall >/dev/null; rm -f {T3}/new_*; timeout 5 {T3}/app.sh $M >/dev/null 2>&1; n=0; for k in $({RC} --scan); do t=$({RC} ttl $k); [ \"$t\" -ge 1 ] && [ \"$t\" -le 120 ] || exit 1; n=$((n+1)); done; [ $n -ge 1 ]"),
      chk('나중에 생긴 상품은 기록이 만료되면 바로 보인다',
          f"chmod +x {T3}/app.sh; M={MISS}; {RC} flushall >/dev/null; rm -f {T3}/new_*; timeout 5 {T3}/app.sh $M >/dev/null 2>&1; for k in $({RC} --scan); do {RC} expire $k 1 >/dev/null; done; touch {T3}/new_$M; sleep 1.3; "
          f"n={exp_of('t3', '$M')}; o=$(timeout 5 {T3}/app.sh $M 2>/dev/null); rc=$?; rm -f {T3}/new_$M; [ \"$rc\" = 0 ] && [ \"$o\" = \"item-$M-$n\" ]"),
      chk('있는 상품은 이전처럼 캐시되어 원본이 한 번만 불린다',
          f"chmod +x {T3}/app.sh; {RC} flushall >/dev/null; : > {T3}/calls.log; rm -f {T3}/new_*; n={exp_of('t3', 7)}; a=$(timeout 5 {T3}/app.sh 7 2>/dev/null); r1=$?; b=$(timeout 5 {T3}/app.sh 7 2>/dev/null); r2=$?; "
          f"[ \"$r1$r2\" = 00 ] && [ \"$a\" = \"item-7-$n\" ] && [ \"$b\" = \"$a\" ] && [ \"$(grep -c '^7$' {T3}/calls.log)\" = 1 ]"),
      chk('원본 스크립트는 그대로다', f"[ \"$(md5sum < {T3}/backend.sh | cut -d' ' -f1)\" = {md5_of(BK3)} ]")])

# ---------------------------------------------------------------- 4 만료 직전 값
BK4 = backend_text('t4', 1, 'rev')
APP4 = APP1.replace('/srv/lab/t1', '/srv/lab/t4')
T4 = '/srv/lab/t4'
T4_FILL = f"chmod +x {T4}/app.sh; rm -f {T4}/down; {RC} flushall >/dev/null; : > {T4}/calls.log; old=$(timeout 6 {T4}/app.sh 7 2>/dev/null); "
b.nt('인기 상품이 만료될 때마다 그 순간 읽은 한 사람만 원본 응답을 기다린다',
     f"`{T4}/app.sh 상품번호` 는 상품을 Redis(포트 6391)의 `item:상품번호` 키에 60초 캐시합니다. 원본(`{T4}/backend.sh`)은 1초가 걸리고 호출될 때마다 `{T4}/calls.log` 에 한 줄을 남기며, 값 끝의 `-r숫자` 는 그때까지의 호출 수라 새로 가져온 값인지 알아볼 수 있습니다. "
     "지금은 캐시가 만료된 **다음** 요청이 원본의 1초를 고스란히 기다립니다. 응답 시간 예산이 0.5초라서, 만료되는 순간에도 사용자가 원본을 기다리면 안 됩니다. 값이 조금 오래된 것은 괜찮습니다.\n\n"
     f"`{T4}/app.sh` 를 고쳐서 다음처럼 동작하게 하세요.\n"
     "1. `item:상품번호` 의 **남은 만료 시간이 10초 미만**이어도 요청은 캐시된 값을 **바로**(0.6초 안에) 돌려줍니다.\n"
     "2. 그런 요청이 동시에 여러 건 와도, 값을 **원본에서 새로 가져오는 일은 딱 한 번**만 일어나고(뒤에서 진행), 끝나면 `item:상품번호` 의 만료 시간이 다시 30초 넘게 늘어나 새 값으로 바뀝니다.\n"
     "3. 만료까지 여유가 있는 값(남은 시간 25초 이상)은 새로 가져오지 않습니다. 캐시가 아예 없을 때는 지금처럼 원본에서 가져와 채웁니다.\n"
     "`backend.sh` 는 고치지 마세요.",
     '값을 돌려주는 일과 값을 새로 채우는 일을 한 흐름으로 묶지 말고 갈라 보세요. 새로 채우는 일은 응답을 막지 않게 뒤로 돌릴 수 있고, 그 일을 맡는 요청은 하나만 되게 해야 합니다. 남은 시간을 읽는 명령이 있습니다.',
     f"cat > {T4}/app.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/t4\nR=\"redis-cli -p 6391\"\nid=\"$1\"\n"
     "refresh() {\n  # 새로 채우는 일은 한 요청만 (NX 잠금). 응답과 별개로 뒤에서 돈다\n"
     "  if [ \"$($R set lock:item:$id 1 NX EX 10)\" = OK ]; then\n"
     "    if v=$($D/backend.sh \"$id\"); then $R set item:$id \"$v\" EX 60 >/dev/null; fi\n    $R del lock:item:$id >/dev/null\n  fi\n}\n"
     "v=$($R get item:$id)\nif [ -n \"$v\" ]; then\n  t=$($R ttl item:$id)\n"
     "  if [ \"$t\" -ge 0 ] && [ \"$t\" -lt 10 ]; then refresh </dev/null >/dev/null 2>&1 & fi   # 만료가 가까우면 뒤에서 새로 채우고\n"
     "  echo \"$v\"; exit 0                                                                    # 지금 값은 바로 돌려준다\nfi\n"
     "v=$($D/backend.sh \"$id\") || exit 1\n$R set item:$id \"$v\" EX 60 >/dev/null\necho \"$v\"\nEOF\n"
     f"{T4}/app.sh 7; {RC} expire item:7 4; time {T4}/app.sh 7; sleep 2; {RC} get item:7; {RC} ttl item:7   # 바로 옛 값, 2초 뒤 새 값과 긴 TTL\n\n"
     "# 만료되기 전에 미리(early) 새로 채우면 요청이 원본을 기다리는 일이 없습니다. 값을 돌려주는 경로에서 원본을 직접 부르지 않고 뒤로 돌리는 게 핵심이고, 잠금으로 새로 채우는 요청을 하나로 제한합니다.",
     up('t4', BK4, APP4),
     [chk('만료가 가까운 값도 동시 요청 10건이 모두 0.6초 안에 옛 값으로 바로 응답받는다',
          T4_FILL + f"[ -n \"$old\" ] || exit 1; {RC} expire item:7 4 >/dev/null; i=0; while [ $i -lt 10 ]; do ( a=$(date +%s%N); timeout 6 {T4}/app.sh 7 > {T4}/.o$i 2>/dev/null; z=$(date +%s%N); echo $(( (z - a) / 1000000 )) > {T4}/.t$i ) & i=$((i+1)); done; wait; "
          f"r=0; i=0; while [ $i -lt 10 ]; do [ \"$(cat {T4}/.o$i)\" = \"$old\" ] && [ \"$(cat {T4}/.t$i)\" -le 600 ] || r=1; i=$((i+1)); done; rm -f {T4}/.o* {T4}/.t*; exit $r"),
      chk('새로 가져오는 일은 한 번만 일어나고 새 값과 긴 만료 시간으로 바뀐다',
          T4_FILL + f"[ -n \"$old\" ] || exit 1; {RC} expire item:7 4 >/dev/null; i=0; while [ $i -lt 10 ]; do timeout 6 {T4}/app.sh 7 >/dev/null 2>&1 & i=$((i+1)); done; wait; "
          f"j=0; while [ $j -lt 14 ]; do v=$({RC} get item:7); t=$({RC} ttl item:7); [ \"$v\" != \"$old\" ] && [ -n \"$v\" ] && [ \"$t\" -gt 30 ] && break; sleep 0.25; j=$((j+1)); done; "
          f"[ \"$v\" != \"$old\" ] && [ -n \"$v\" ] && [ \"$t\" -gt 30 ] && [ \"$(wc -l < {T4}/calls.log)\" -eq 2 ]"),
      chk('만료까지 여유가 있는 값은 새로 가져오지 않는다',
          T4_FILL + f"[ -n \"$old\" ] || exit 1; {RC} expire item:7 25 >/dev/null; i=0; while [ $i -lt 5 ]; do timeout 6 {T4}/app.sh 7 >/dev/null 2>&1 & i=$((i+1)); done; wait; sleep 0.5; [ \"$(wc -l < {T4}/calls.log)\" -eq 1 ] && [ \"$({RC} get item:7)\" = \"$old\" ]"),
      chk('원본 스크립트는 그대로다', f"[ \"$(md5sum < {T4}/backend.sh | cut -d' ' -f1)\" = {md5_of(BK4)} ]")])

# ---------------------------------------------------------------- 5 배포 직후 빈 캐시
MKLOG = r'''#!/bin/sh
# 접속 기록을 새로 만든다 (사용법: sh .mk OUT)
awk -v s="$(date +%N)" 'BEGIN{srand(s); n=0; while(n<8){c=int(rand()*400)+1; if(!(c in H)){H[c]=1; hot[n++]=c}}
 for(i=0;i<3600;i++){ r=rand();
  if(r<0.58){ p="/item/" hot[int(rand()*8)] }
  else if(r<0.74){ p="/health" }
  else if(r<0.82){ p="/static/app.js" }
  else { do{ id=int(rand()*400)+1 }while(id in H); p="/item/" id }
  printf "192.0.2.%d - - [27/Nov/2026:09:%02d:%02d +0900] \"GET %s HTTP/1.1\" 200 %d\n", int(rand()*200)+1, int(i/60)%60, i%60, p, 300+int(rand()*900) }}' > "$1"
'''
BK5 = backend_text('t5', 0.3)
APP5 = APP1.replace('/srv/lab/t1', '/srv/lab/t5').replace('EX 60', 'EX 600').replace('60초', '10분')
T5 = '/srv/lab/t5'
TOP8 = f"grep -o 'GET /item/[0-9]*' {T5}/access.log | sed 's|.*/||' | sort | uniq -c | sort -rn | head -8 | awk '{{print $2}}' | sort -n"
T5_RUN = f"chmod +x {T5}/warmup.sh; {RC} flushall >/dev/null; : > {T5}/calls.log; timeout 8 {T5}/warmup.sh >/dev/null 2>&1; "
b.nt('배포로 캐시가 비자 첫 요청들이 몰려 원본이 버티지 못한다',
     f"방금 배포하면서 Redis(포트 6391)의 캐시가 비었습니다. 이대로 트래픽을 열면 첫 요청들이 모두 느린 원본(`{T5}/backend.sh`, 0.3초, 호출 때마다 `{T5}/calls.log` 에 한 줄)으로 몰립니다. "
     f"트래픽을 열기 전에 **자주 요청되는 상품만 미리 채우는** 스크립트 `{T5}/warmup.sh` 를 만드세요. 상품 상세는 `{T5}/app.sh 상품번호` 가 캐시하며 실행해서 쓸 수 있어야 합니다.\n\n"
     f"- 접속 기록은 `{T5}/access.log` 이고, 상품 상세 요청은 `GET /item/번호` 줄입니다(다른 경로의 줄도 섞여 있습니다). 요청 수가 **가장 많은 상품 8개**를 고르세요.\n"
     "- 그 8개만, 상품마다 원본을 **한 번씩** 불러 캐시에 채웁니다. 나머지 상품은 건드리지 않습니다.\n"
     "- 스크립트는 8초 안에 끝나야 합니다. 채점은 접속 기록을 다른 내용으로 바꿔서도 확인하므로 번호를 스크립트에 적어 넣으면 안 됩니다.\n"
     "- 워밍업이 끝난 뒤 그 8개 상품을 요청하면 원본을 부르지 않고 캐시에서 나가야 합니다.\n"
     "`backend.sh` 는 고치지 마세요.",
     '접속 기록에서 상품 상세 줄만 걸러 번호별로 세는 도구 조합이 있습니다. 가장 많은 경로가 상품이 아닐 수도 있으니 무엇을 세고 있는지 확인하세요. 채우는 일은 이미 있는 스크립트를 재사용할 수 있습니다.',
     f"cat > {T5}/warmup.sh <<'EOF'\n#!/bin/sh\nfor id in $(grep -o 'GET /item/[0-9]*' /srv/lab/t5/access.log | sed 's|.*/||' | sort | uniq -c | sort -rn | head -8 | awk '{{print $2}}'); do\n  /srv/lab/t5/app.sh \"$id\" >/dev/null &\ndone\nwait\nEOF\n"
     f"chmod +x {T5}/warmup.sh; {T5}/warmup.sh; cat {T5}/calls.log | sort -n   # 상위 8개가 한 번씩\n\n"
     "# 로그에서 가장 많이 나오는 줄은 /health 같은 상품이 아닌 경로입니다. /item/ 줄만 걸러 세어야 합니다. 상품 번호를 스크립트에 적어 두면 다음 배포에는 인기 상품이 달라져 있습니다.",
     up('t5', BK5, APP5, put(f'{T5}/.mk', MKLOG) + f"; sh {T5}/.mk {T5}/access.log"),
     [chk('워밍업이 접속 기록의 상위 8개 상품만 원본에서 한 번씩 읽는다',
          f"cp {T5}/access.log {T5}/.orig; r=0; " + T5_RUN + f"{TOP8} > {T5}/.top; sort -n {T5}/calls.log > {T5}/.got; cmp -s {T5}/.top {T5}/.got || r=1; "
          f"sh {T5}/.mk {T5}/access.log; " + T5_RUN + f"{TOP8} > {T5}/.top; sort -n {T5}/calls.log > {T5}/.got; cmp -s {T5}/.top {T5}/.got || r=1; cp {T5}/.orig {T5}/access.log; rm -f {T5}/.orig {T5}/.top {T5}/.got; exit $r"),
      chk('워밍업 뒤 그 상품들을 요청하면 원본을 부르지 않고 올바른 값이 나간다',
          T5_RUN + f": > {T5}/calls.log; r=0; for id in $({TOP8}); do n={exp_of('t5', '$id')}; "
          f"for k in 1 2 3; do [ \"$(timeout 5 {T5}/app.sh $id 2>/dev/null)\" = \"item-$id-$n\" ] || r=1; done; done; [ $r = 0 ] && [ ! -s {T5}/calls.log ]"),
      chk('원본 스크립트는 그대로다', f"[ \"$(md5sum < {T5}/backend.sh | cut -d' ' -f1)\" = {md5_of(BK5)} ]")])

# ---------------------------------------------------------------- 6 객관식·빈칸·순서
b.choice('원본을 가져오는 동안 잡아 두는 잠금의 만료 시간',
         '인기 상품이 만료되면 한 요청만 원본에서 값을 다시 가져오고, 나머지는 잠금(`SET lock:item:7 1 NX EX 초`)이 풀리거나 캐시가 채워지기를 기다립니다. 원본 조회는 보통 **1초**, 느린 날에도 **3초**를 넘지 않습니다. '
         '잠금을 잡은 요청이 중간에 죽을 수도 있습니다. 잠금의 만료 시간(EX)은 어느 정도가 가장 알맞을까요?',
         '잠금이 너무 일찍 풀리면 어떤 일이 생기는지, 너무 늦게 풀리면 요청자가 죽었을 때 어떤 일이 생기는지 각각 생각해 보세요.',
         ['약 10초: 느린 날(3초)보다 길고, 죽어도 10초 뒤면 이어받는다',
          '약 0.1초: 요청이 죽어도 금방 풀리고 기다리던 요청이 빨리 이어받는다',
          '약 600초: 한 번 잡으면 충분히 오래 가고 도중에 풀릴 일이 없다',
          '만료 없이 잡고 끝나면 지운다: 만료가 없어야 중간에 풀리지 않는다'], 0,
         '잠금의 만료 시간은 **정상 원본 조회 시간(최대 3초)보다 충분히 길고, 잡은 요청이 죽었을 때 기다릴 수 있는 시간보다는 짧게** 잡습니다. 약 10초는 느린 날의 3배 남짓이라 정상 조회 중에 풀릴 일이 거의 없고, 죽어도 10초 뒤에는 다른 요청이 이어받습니다. '
         '0.1초는 원본 조회가 끝나기도 전에 잠금이 풀려서 다른 요청이 또 원본을 부르므로 한 번만 부른다는 목적이 깨집니다(원본이 0.1초 안에 끝나는 곳에서는 맞는 값입니다). '
         '600초와 만료 없음은 잡은 요청이 죽으면 그 키는 10분 동안(또는 영원히) 아무도 다시 채우지 못해 모든 요청이 기다리거나 실패합니다. 만료 없는 잠금은 잡은 쪽이 확실히 풀어 주는 환경에서만 쓸 수 있습니다. 이 실습에서 원본이 실패하면 잠금을 바로 지우는 것도 같은 이유입니다.')
b.fill('메모리가 모자라 쫓겨난 키 수를 보는 항목', '캐시가 가득 차서 새 키를 넣으려고 기존 키를 밀어낸 횟수를 서버가 세어 둡니다. `INFO stats` 출력에서 그 항목을 찾는 명령입니다. 빈칸에 알맞은 이름을 고르세요.',
       '만료 시간이 다 돼서 사라진 키와 메모리가 모자라 밀려난 키는 서로 다른 항목입니다.',
       'redis-cli info stats | grep {0}', ['evicted_keys', 'expired_keys', 'keyspace_misses', 'rejected_connections', 'total_commands_processed'], [0],
       '`evicted_keys` 는 `maxmemory` 에 닿아서 정책(예: `allkeys-lru`)에 따라 밀려난 키의 누적 수입니다. 이 값이 계속 늘면 캐시가 작거나 키가 너무 많다는 신호입니다. `expired_keys` 는 TTL 이 다 돼서 사라진 키, `keyspace_misses` 는 없는 키를 읽은 횟수, `rejected_connections` 는 연결 한도 때문에 거절된 수입니다. 이 서버(Redis 6.0)에서 모두 `INFO stats` 에 나옵니다.')
b.order('주기적으로 원본이 튀는 시각이 캐시 만료 때문인지 가려내는 순서', '원본 DB 의 부하가 몇 분마다 튑니다. 각 단계는 바로 앞 단계의 결과가 있어야 시작할 수 있고, 고치는 일은 원인을 확인한 뒤에만 하며 효과 확인은 고친 뒤에만 합니다. 올바른 순서로 놓으세요.',
        '앞 단계의 결과가 없으면 다음 단계를 시작할 수 없는 단계가 어느 것인지 차례로 살펴보세요.',
        ['원본 호출 기록에서 그 키가 같은 초에 몇 번 불렸는지 센다', '고친 뒤 같은 시각에 원본 호출 수가 줄었는지 다시 잰다', '부하 그래프에서 튄 시각들을 적는다',
         '튄 시각을 캐시 키들의 만료 시각과 맞춰 보고 의심 키를 고른다', '같은 키에 한 요청만 다시 채우도록 고친다'], [2, 3, 0, 4, 1],
        '튄 시각이 먼저 있어야 키의 만료 시각과 대조할 수 있습니다. 대조로 의심 키가 가려져야 그 키의 원본 호출 기록(같은 초에 N번)으로 스탬피드를 확인할 수 있고, 확인 전에 고치면 원인이 아닌 것을 고칠 수 있습니다. 마지막에는 같은 시각에 호출 수가 줄었는지 다시 재야 고쳐졌다고 말할 수 있습니다.')

b.use_case = '인기 상품 만료나 배포 직후에 원본이 몰려 느려질 때, 원본 호출 수를 재 보고 몰림을 줄이는 방법을 직접 적용할 수 있어요.'

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 만료를 600초로 똑같이 주지 말고 540~719초로 흩뜨린다. 번호로 계산하면 다시 돌려도 같은 값이 나온다
```edit /srv/lab/t2/warm.sh
 #!/bin/sh
-# 새벽 배치: 상품 300개를 캐시에 미리 채운다 (값은 설명을 위해 단순하게 value-번호)
+# 만료를 540초에 0~179초를 더해 흩뜨린다 (키 번호로 계산해도 되고 난수여도 된다)
 i=1
-while [ $i -le 300 ]; do echo "SET item:$i value-$i EX 600"; i=$((i+1)); done | redis-cli -p 6391 >/dev/null
+while [ $i -le 300 ]; do echo "SET item:$i value-$i EX $((540 + (i * 7) % 180))"; i=$((i+1)); done | redis-cli -p 6391 >/dev/null
```

/srv/lab/t2/warm.sh; for i in 1 2 3 4 5; do redis-cli -p 6391 ttl item:$i; done

# 키 300개가 같은 초에 만료되면 그 순간 300건의 원본 조회가 겹칩니다. 만료 시간에 작은 편차(지터)를 더하면 같은 일이 수백 초에 걸쳐 나뉩니다.''',
    3: '''# 원본을 부르기 전에 "없다" 는 기록(miss:번호)이 있는지 보고, 원본이 2(없음)로 끝나면 그 기록을 30초만 남긴다
```edit /srv/lab/t3/app.sh
 if [ -n "$v" ]; then echo "$v"; exit 0; fi
-v=$($D/backend.sh "$id") || exit $?
+# 없다는 기록이 있으면 원본을 부르지 않고 바로 2 로 끝난다
+[ "$($R exists miss:$id)" = 1 ] && { echo "no such item" >&2; exit 2; }
+v=$($D/backend.sh "$id"); rc=$?
+if [ $rc -eq 2 ]; then $R set miss:$id 1 EX 30 >/dev/null; exit 2; fi   # 없다는 기록은 짧게(30초) 남긴다
+[ $rc -ne 0 ] && exit $rc
 $R set item:$id "$v" EX 300 >/dev/null
```

for i in 1 2 3 4 5; do /srv/lab/t3/app.sh 9999; done; grep -c 9999 /srv/lab/t3/calls.log   # 1

# 없다는 기록(음수 캐시)은 값 캐시보다 훨씬 짧게 둡니다. 길게 두면 나중에 생긴 상품이 그 시간 동안 안 보입니다. 값처럼 보이는 문자열을 item 키에 넣지 않고 별도 키로 두면 헷갈리지 않습니다.''',
    5: '''# 기록에서 /item/ 줄의 상품 번호만 뽑아 많이 나온 순으로 8개를 고르고, app.sh 를 한 번씩 불러 캐시를 채운다
```edit /srv/lab/t5/warmup.sh
+#!/bin/sh
+for id in $(grep -o 'GET /item/[0-9]*' /srv/lab/t5/access.log | sed 's|.*/||' | sort | uniq -c | sort -rn | head -8 | awk '{print $2}'); do
+  /srv/lab/t5/app.sh "$id" >/dev/null &
+done
+wait
```

chmod +x /srv/lab/t5/warmup.sh; /srv/lab/t5/warmup.sh; cat /srv/lab/t5/calls.log | sort -n   # 상위 8개가 한 번씩

# 로그에서 가장 많이 나오는 줄은 /health 같은 상품이 아닌 경로입니다. /item/ 줄만 걸러 세어야 합니다. 상품 번호를 스크립트에 적어 두면 다음 배포에는 인기 상품이 달라져 있습니다.'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/t1/app.sh', runs=['redis-cli -p 6391 flushall; : > /srv/lab/t1/calls.log; for i in $(seq 12); do /srv/lab/t1/app.sh 7 & done; wait; wc -l < /srv/lab/t1/calls.log   # 1'], hint='여러 요청이 동시에 와도 하나만 성공하는 표시는 `redis-cli SET 키 값 NX EX 초` 로 남깁니다. 잡으면 `OK` 가, 이미 있으면 빈 줄이 나옵니다. 표시를 지우는 명령은 `DEL 키` 입니다.', code=r'''
#!/bin/sh
# 상품 상세 조회: 캐시에 있으면 그대로, 없으면 원본에서 가져와 60초 캐시한다
D=/srv/lab/t1
R="redis-cli -p 6391"
id="$1"
i=0
while [ $i -lt 100 ]; do
  v=$($R get item:$id)
  if [ -n "$v" ]; then echo "$v"; exit 0; fi
  #[ "가져오는 중" 표시 lock:item:$id 를 잡아 본다. SET 에 NX(없을 때만)와 EX 10(10초 뒤 저절로 사라짐)을 붙인다
  #> NX 는 여러 요청이 동시에 와도 한 요청만 OK 를 받는다. EX 가 있으면 잡은 요청이 중간에 죽어도 10초 뒤 풀린다
  #| got=OK
  got=$($R set lock:item:$id 1 NX EX 10)
  #]
  if [ "$got" = OK ]; then                 # 표시를 잡은 요청만 여기로 온다
    v=$($R get item:$id)                   # 그 사이 다른 요청이 채웠는지 다시 본다
    if [ -z "$v" ]; then
      if v=$($D/backend.sh "$id"); then
        $R set item:$id "$v" EX 60 >/dev/null
      else
        #[ 원본이 실패했다. 다음 요청이 바로 다시 해 보게 표시를 지운다
        $R del lock:item:$id >/dev/null
        #]
        exit 1
      fi
    fi
    #[ 다 채웠으니 표시를 지운다
    $R del lock:item:$id >/dev/null
    #]
    echo "$v"; exit 0
  fi
  #[ 표시를 못 잡은 요청은 0.2초 쉬고 처음(캐시 읽기)으로 돌아간다
  #> 원본을 직접 부르지 않고 캐시가 채워지기를 기다린다
  #| exit 1
  sleep 0.2
  #]
  i=$((i + 1))
done
exit 1
'''),
    4: dict(file='/srv/lab/t4/app.sh', runs=['/srv/lab/t4/app.sh 7; redis-cli -p 6391 expire item:7 4; time /srv/lab/t4/app.sh 7; sleep 2; redis-cli -p 6391 get item:7; redis-cli -p 6391 ttl item:7   # 바로 옛 값, 2초 뒤 새 값과 긴 만료'], hint='남은 시간은 `redis-cli TTL 키` 로 읽습니다. 셸에서 함수나 명령 뒤에 `&` 를 붙이면 뒤에서 돌고, 앞의 흐름은 기다리지 않습니다. 하나만 일하게 하는 표시는 `SET 키 값 NX EX 초` 로 잡습니다(잡으면 `OK`).', code=r'''
#!/bin/sh
# 상품 상세 조회: 캐시에 있으면 그대로, 없으면 원본에서 가져와 60초 캐시한다
D=/srv/lab/t4
R="redis-cli -p 6391"
id="$1"

refresh() {     # 원본에서 가져와 캐시를 새로 채운다
  #[ lock:item:$id 표시를 SET ... NX EX 10 으로 잡는다. OK 가 아니면 return 으로 그만둔다
  #> 동시에 여러 요청이 불러도 표시를 잡은 하나만 원본을 부른다
  [ "$($R set lock:item:$id 1 NX EX 10)" = OK ] || return
  #]
  if v=$($D/backend.sh "$id"); then $R set item:$id "$v" EX 60 >/dev/null; fi
  $R del lock:item:$id >/dev/null
}

v=$($R get item:$id)
if [ -n "$v" ]; then
  #[ item:$id 의 남은 만료 시간(초)을 t 에 담는다(TTL)
  #| t=60
  t=$($R ttl item:$id)
  #]
  #[ t 가 0 이상 10 미만이면 refresh 를 뒤에서(&) 돌린다. 입출력은 </dev/null >/dev/null 2>&1 로 끊는다
  #> 뒤에서 돌리면 응답이 원본의 1초를 기다리지 않는다. 출력을 끊지 않으면 부른 쪽이 refresh 가 끝날 때까지 기다릴 수 있다
  if [ "$t" -ge 0 ] && [ "$t" -lt 10 ]; then refresh </dev/null >/dev/null 2>&1 & fi
  #]
  echo "$v"; exit 0
fi
v=$($D/backend.sh "$id") || exit 1
$R set item:$id "$v" EX 60 >/dev/null
echo "$v"
'''),
})

if __name__ == '__main__':
    preview(b)
