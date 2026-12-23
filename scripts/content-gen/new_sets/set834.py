import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 834: 수평 확장과 상태 심화 실습 (시스템 설계 단원 78, 2026-12-02 사용자 요청 "시스템 설계 보강" 2회차: 세션 저장소가 멈출 때의 대체 동작). 심화(⛰️).
# 829(쉬운 실습)의 분산기·앱 서버 흉내를 이어 쓴다. 공유 저장소를 주 저장소 + 복제본(redis replicaof)으로 두고,
#   1 주 저장소가 멈추면 세션을 복제본에서 읽어 로그인한 손님을 지킨다(새 로그인은 막혀도 됨)
#   2 주 저장소가 멈춘 동안 장바구니 담기를 서버에 모아 두었다가, 돌아오면 반영해 잃지 않는다(쓰기 버퍼)
# 비교한 세트:
#  - 785(공유 저장소가 멈출 때·느릴 때의 판단, 785:3 공개 데이터만 열어 두기, 785:9 새 Redis 로 이전): 판단 퀴즈. 여기서는 읽기 대체와 쓰기 모아 두기를 코드로 하고 잃은 데이터 수로 잰다.
#  - 829(세션을 공유 저장소로, 서버 추가, 부가 기록 실패 무시): 쉬운 실습. 여기서는 복제본과 쓰기 버퍼, 그 대가(복제 지연, 서버가 죽으면 버퍼 유실)를 다룬다.
#  - 788(의존 서비스가 느릴 때 타임아웃·브레이커): 느림이 아니라 멈춤이고, 빨리 실패하기가 아니라 대체 경로를 만든다.
#  - DB 분야의 복제 설정(564 등)은 MariaDB 조작이고, 여기서는 redis 복제본을 대체 읽기 경로로만 쓴다(복제 설정 과제는 없음).
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 매번 주·복제 저장소를 새로 띄운 뒤, 장애를 직접 일으키고 응답과 저장소의 실제 값으로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PR = 'redis-cli -p 6396'
RR = 'redis-cli -p 6397'

def pair(t):
    """주 저장소(6396, 멈출 때 파일로 저장해 다시 띄우면 이어짐)와 복제본(6397)을 새로 띄우고 복제가 붙을 때까지 기다린다"""
    D = f'/srv/lab/{t}'
    return (f"{RR} shutdown nosave >/dev/null 2>&1; {PR} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}/p; mkdir -p {D}/p; "
            f"redis-server --port 6396 --bind 127.0.0.1 --dir {D}/p --appendonly no --daemonize yes >/dev/null; "
            f"i=0; while ! {PR} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done; "
            f"redis-server --port 6397 --bind 127.0.0.1 --save '' --appendonly no --replicaof 127.0.0.1 6396 --daemonize yes >/dev/null; "
            f"i=0; while ! {RR} info replication 2>/dev/null | grep -q 'master_link_status:up' && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")

def down(t):
    return f"{PR} shutdown save >/dev/null 2>&1; sleep 0.3"

def upp(t):
    D = f'/srv/lab/{t}'
    return (f"{{ {PR} ping >/dev/null 2>&1 || redis-server --port 6396 --bind 127.0.0.1 --dir {D}/p --appendonly no --daemonize yes >/dev/null; }}; "
            f"i=0; while ! {RR} info replication 2>/dev/null | grep -q 'master_link_status:up' && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")

def lb(t):
    return ("#!/bin/sh\n# 앞단 분산기: servers.txt 에 적힌 서버에 요청을 차례로 나눠 준다. 사용: lb.sh login 사용자 | cart 세션 | add 세션 상품\n"
            f"D=/srv/lab/{t}\n"
            "n=$(cat $D/.rr 2>/dev/null || echo 0); echo $((n+1)) > $D/.rr\n"
            "cnt=$(grep -c . $D/servers.txt)\ni=$((n % cnt + 1))\nsrv=$(grep . $D/servers.txt | sed -n \"${i}p\")\n"
            "exec $D/server.sh \"$srv\" \"$@\"\n")

def server(t, read_fallback):
    s = ("#!/bin/sh\n# 앱 서버. 사용: server.sh 서버이름 login 사용자 | cart 세션 | add 세션 상품\n"
         f"D=/srv/lab/{t}\n"
         "P=\"redis-cli -p 6396\"     # 주 세션 저장소(읽기·쓰기)\n"
         "S=\"redis-cli -p 6397\"     # 복제본(주 저장소를 따라 복제, 읽기만 됨)\n"
         "name=\"$1\"; req=\"$2\"; sid=\"$3\"\nmkdir -p $D/$name\n")
    if read_fallback:
        s += ("load() { $P get \"session:$1\" 2>/dev/null || $S get \"session:$1\" 2>/dev/null; }\n"
              "items() { $P lrange \"cart:$1\" 0 -1 2>/dev/null || $S lrange \"cart:$1\" 0 -1 2>/dev/null; }\n")
    else:
        s += ("load() { $P get \"session:$1\" 2>/dev/null; }\n"
              "items() { $P lrange \"cart:$1\" 0 -1 2>/dev/null; }\n")
    s += ("flush_pending() {   # 이 서버에 모아 둔 담기(pending)를 주 저장소에 반영하고 비운다\n"
          "  f=$D/$name/pending; [ -s \"$f\" ] || return 0\n"
          "  $P ping >/dev/null 2>&1 || return 0\n"
          "  while read u item; do $P rpush \"cart:$u\" \"$item\" >/dev/null; done < \"$f\"\n"
          "  : > \"$f\"\n"
          "}\n")
    s += ("case \"$req\" in\n"
          "  login) sid=$(date +%s%N); $P set \"session:$sid\" \"$3\" EX 1800 >/dev/null 2>&1 || { echo \"[$name] 지금은 새로 로그인할 수 없습니다\"; exit 1; }; echo \"$sid\";;\n"
          "  cart) u=$(load \"$sid\") || { echo \"[$name] 세션 저장소에 닿지 않습니다\"; exit 1; }\n"
          "        [ -n \"$u\" ] || { echo \"[$name] 로그인이 필요합니다\"; exit 1; }\n"
          "        echo \"[$name] $u 님의 장바구니: $(items \"$u\" | tr '\\n' ' ')\";;\n"
          "  add) u=$(load \"$sid\") || { echo \"[$name] 세션 저장소에 닿지 않습니다\"; exit 1; }\n"
          "       [ -n \"$u\" ] || { echo \"[$name] 로그인이 필요합니다\"; exit 1; }\n")
    s += "       $P rpush \"cart:$u\" \"$4\" >/dev/null 2>&1 || { echo \"[$name] 담지 못했습니다\"; exit 1; }\n"
    s += ("       echo \"[$name] 담았습니다\";;\n"
          "  *) echo \"[$name] 없는 요청\"; exit 1;;\n"
          "esac\n")
    return s

STORE = ("#!/bin/sh\n# 연습용: 주 세션 저장소를 멈추거나(down) 다시 띄운다(up). 멈출 때 파일로 저장하므로 다시 띄우면 데이터가 이어진다\n"
         "case \"$1\" in\n  down) redis-cli -p 6396 shutdown save;;\n  up) redis-server --port 6396 --bind 127.0.0.1 --dir \"$(dirname \"$0\")/p\" --appendonly no --daemonize yes;;\n"
         "  *) echo \"사용: store.sh down | up\"; exit 1;;\nesac\n")

def up(t, srv):
    D = f'/srv/lab/{t}'
    files = [('lb.sh', lb(t)), ('server.sh', srv), ('store.sh', STORE)]
    return (f"rm -rf {D}; mkdir -p {D}; {pair(t)}; " + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + f"; for s in a b; do echo $s; done > {D}/servers.txt")

b = SetBuilder(834, '세션 저장소 장애 실습: 복제본으로 로그인 지키기, 멈춘 동안의 담기를 모았다가 반영하기',
               '세션과 장바구니를 담은 주 저장소(redis)가 멈추는 상황을 직접 일으킵니다. 복제본에서 세션을 읽어 이미 로그인한 손님을 지키고, 멈춘 동안 들어온 장바구니 담기를 서버에 모아 두었다가 저장소가 돌아오면 빠짐없이 반영합니다. '
               '고친 결과는 장애를 일으킨 뒤 로그인이 유지됐는지, 담은 상품을 몇 개 잃었는지로 잽니다.',
               'linux', '시스템 설계', 78, 813, '🛡️',
               [{"title": "Redis 복제 (replicaof)", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/replication/"},
                {"title": "Redis SHUTDOWN 명령 (SAVE 옵션)", "url": "https://redis.io/docs/latest/commands/shutdown/"}], 834)
b.advanced = True
b.use_case = '세션 저장소가 멈췄을 때, 복제본으로 로그인한 손님을 지키고 그동안 들어온 담기를 잃지 않게 대체 동작을 만들 수 있어요.'

T1, T2 = 'r1', 'r2'
# ---------------------------------------------------------------- 1 복제본에서 세션 읽기
def lb_out(t, req, n):
    return (f'out=""; i=0; while [ $i -lt {n} ]; do r=$(timeout 5 /srv/lab/{t}/lb.sh {req}) || {{ ok=0; break; }}; out="$out $r"; i=$((i+1)); done; ')

C1_KEEP = (f'{pair(T1)}; ok=1; sid=$(/srv/lab/{T1}/lb.sh login minsu) || exit 1; {PR} wait 1 1000 >/dev/null; {down(T1)}; '
           + lb_out(T1, 'cart "$sid"', 4)
           + f'{PR} ping >/dev/null 2>&1 && ok=0; echo "$out" | grep -q "\\[a\\] minsu 님의 장바구니" && echo "$out" | grep -q "\\[b\\] minsu 님의 장바구니" || ok=0; {upp(T1)}; [ $ok = 1 ]')
C1_LOGIN = (f'{pair(T1)}; {down(T1)}; r=$(timeout 5 /srv/lab/{T1}/lb.sh login jia); c=$?; {upp(T1)}; [ $c -ne 0 ] && echo "$r" | grep -q "새로 로그인할 수 없습니다"')
C1_BACK = (f'{pair(T1)}; {down(T1)}; {upp(T1)}; sid=$(/srv/lab/{T1}/lb.sh login hana) && /srv/lab/{T1}/lb.sh cart "$sid" | grep -q "hana 님의 장바구니" && [ "$({PR} get "session:$sid")" = "hana" ]')
b.nt('주 저장소가 멈추자 이미 로그인한 손님까지 로그인이 풀린다',
     '주 저장소(6396)에 닿지 못하면 **세션을 복제본(6397)에서 읽게** `/srv/lab/r1/server.sh` 를 고치세요. 지금은 주 저장소가 멈추면 이미 로그인한 손님도 장바구니를 열 때 "세션 저장소에 닿지 않습니다" 를 봅니다.\n\n'
     '- 복제본은 주 저장소의 내용을 따라 복제하고, 읽기만 됩니다. 그래서 장애 중 **새 로그인은 실패해도 됩니다**(지금처럼 "지금은 새로 로그인할 수 없습니다" 로 알림).\n'
     '- 주 저장소가 돌아오면 다시 주 저장소를 써야 합니다.\n'
     '- 직접 해 보기: `sid=$(/srv/lab/r1/lb.sh login minsu)` 로 로그인한 뒤 `/srv/lab/r1/store.sh down` 으로 주 저장소를 멈추고 `/srv/lab/r1/lb.sh cart $sid` 를 몇 번 부르세요. `/srv/lab/r1/store.sh up` 으로 다시 띄웁니다.\n'
     '- 채점은 저장소를 새로 띄우고 로그인 → 주 저장소 멈춤 → 두 서버에서 장바구니 열기를 직접 해 봅니다.',
     'server.sh 의 `load()` 가 세션을 읽는 곳입니다. `$P get ... 2>/dev/null` 이 실패하면(`||`) 같은 명령을 `$S` 로 한 번 더 하게 이어 붙이세요. 장바구니 상품을 읽는 `items()` 도 같은 방식으로 바꾸면 화면이 비지 않습니다.',
     "sed -i '/^load()/s/; }$/ || $S get \"session:$1\" 2>\\/dev\\/null; }/' /srv/lab/r1/server.sh\n"
     "sed -i '/^items()/s/; }$/ || $S lrange \"cart:$1\" 0 -1 2>\\/dev\\/null; }/' /srv/lab/r1/server.sh\n"
     "grep -n '^load()\\|^items()' /srv/lab/r1/server.sh\n\n"
     "# 읽기는 복제본으로 버티고, 쓰기(새 로그인)는 분명하게 막는다. 대가: 주 저장소가 멈추기 직전에 쓴 값은 복제본에 아직 없을 수 있다",
     up(T1, server(T1, read_fallback=False)),
     [chk('주 저장소가 멈춰도 로그인한 손님이 두 서버에서 장바구니를 연다', C1_KEEP),
      chk('장애 중 새 로그인은 분명하게 실패한다', C1_LOGIN),
      chk('주 저장소가 돌아오면 다시 주 저장소에 쓰고 읽는다', C1_BACK)])

# ---------------------------------------------------------------- 2 멈춘 동안의 담기를 모았다가 반영하기
C2_PREP = f'{pair(T2)}; rm -f /srv/lab/{T2}/a/pending /srv/lab/{T2}/b/pending; sid=$(/srv/lab/{T2}/lb.sh login minsu) || exit 1; {PR} wait 1 1000 >/dev/null; {down(T2)}; ok=1; '
C2_ADD = f'for it in pen ink tape clip; do timeout 5 /srv/lab/{T2}/lb.sh add "$sid" $it >/dev/null || ok=0; done; {PR} ping >/dev/null 2>&1 && ok=0; '
C2_LIST = f'{upp(T2)}; /srv/lab/{T2}/lb.sh cart "$sid" >/dev/null; /srv/lab/{T2}/lb.sh cart "$sid" >/dev/null; l=$({PR} lrange cart:minsu 0 -1 | sort | tr "\\n" " "); '
b.nt('주 저장소가 멈춘 동안 담은 상품이 사라진다',
     '주 저장소가 멈춘 동안 들어온 장바구니 담기(`add`)를 **각 서버의 `/srv/lab/r2/서버이름/pending` 파일에 모아 두고, 저장소가 돌아오면 반영**되게 `/srv/lab/r2/server.sh` 를 고치세요. 지금은 멈춘 동안의 담기가 "담지 못했습니다" 로 버려집니다.\n\n'
     '- 세션은 이미 복제본에서도 읽습니다(1번을 고친 상태).\n'
     '- 멈춘 동안의 담기는 실패가 아니라 "잠시 뒤 반영됩니다" 같은 성공 응답(종료 코드 0)으로 답하세요.\n'
     '- 모아 둔 담기를 주 저장소에 반영하고 파일을 비우는 `flush_pending` 함수는 이미 들어 있지만 **아무 데서도 부르지 않습니다.** 서버가 요청을 받을 때마다 먼저 부르게 하세요. 같은 상품이 두 번 들어가면 안 됩니다.\n'
     '- 채점은 로그인 → 주 저장소 멈춤 → 두 서버에 걸쳐 상품 4개 담기 → 저장소 다시 띄움 → 두 서버가 요청을 한 번씩 받은 뒤 주 저장소의 장바구니를 봅니다.',
     '담기 실패를 처리하는 곳은 `add)` 의 `$P rpush ... || { ...; exit 1; }` 입니다. 실패할 때 `echo "$u $4" >> $D/$name/pending` 으로 적고 `exit 0` 으로 끝내세요. 그리고 `case "$req" in` 줄 바로 앞에 `flush_pending` 한 줄을 넣으면 모든 요청이 먼저 모아 둔 것을 반영합니다.',
     "sed -i 's|{ echo \"\\[$name\\] 담지 못했습니다\"; exit 1; }|{ echo \"$u $4\" >> $D/$name/pending; echo \"[$name] 잠시 뒤 반영됩니다\"; exit 0; }|' /srv/lab/r2/server.sh\n"
     "sed -i 's/^case \"$req\" in/flush_pending\\ncase \"$req\" in/' /srv/lab/r2/server.sh\n\n"
     "# 대가: 모아 둔 담기는 그 서버 디스크에만 있어서, 반영 전에 그 서버가 사라지면 잃고, 반영 전에는 다른 서버의 장바구니 화면에 보이지 않는다",
     up(T2, server(T2, read_fallback=True)),
     [chk('멈춘 동안의 담기도 성공으로 답한다', C2_PREP + C2_ADD + f'{upp(T2)}; [ $ok = 1 ]'),
      chk('저장소가 돌아오면 담은 상품 4개가 모두 들어 있다', C2_PREP + C2_ADD + C2_LIST + '[ "$l" = "clip ink pen tape " ]'),
      chk('모아 둔 담기는 반영 뒤 비워져 두 번 들어가지 않는다', C2_PREP + C2_ADD + C2_LIST + f'/srv/lab/{T2}/lb.sh cart "$sid" >/dev/null; /srv/lab/{T2}/lb.sh cart "$sid" >/dev/null; '
                                                       f'[ "$({PR} llen cart:minsu)" = "4" ] && [ ! -s /srv/lab/{T2}/a/pending ] && [ ! -s /srv/lab/{T2}/b/pending ]')])

# 3
b.choice('복제본에서 세션을 읽는 대체 동작의 대가',
         '1번처럼 주 저장소가 멈추면 세션을 복제본에서 읽게 했습니다. 복제는 비동기라 복제본은 주 저장소보다 아주 조금 늦습니다. 이 대체 동작으로도 지키지 못하는 손님은 누구일까요?',
         '복제본에 아직 넘어가지 않은 값이 무엇일지 생각해 보세요.',
         ['멈추기 직전 아주 짧은 순간에 로그인한 손님', '주 저장소가 멈추기 한 시간 전에 로그인한 손님', '로그인하지 않고 둘러보는 손님', '주 저장소가 돌아온 뒤 새로 로그인한 손님'], 0,
         '비동기 복제는 주 저장소에 쓴 값을 조금 뒤에 복제본으로 보냅니다. 멈추기 직전에 쓴 세션은 복제본에 아직 없을 수 있어, 그 손님은 로그인이 풀립니다. '
         '한 시간 전 로그인은 이미 복제됐고, 둘러보는 손님은 세션이 필요 없으며, 돌아온 뒤 로그인은 주 저장소에 정상으로 씁니다. 이 틈을 없애려면 쓰기마다 복제본까지 확인(`WAIT`)해야 해서 로그인이 느려지는 대가가 있습니다.')
# 4
b.fill('복제본으로 띄우기', '6397 포트의 redis 를 6396 포트 주 저장소의 복제본으로 띄우는 명령을 완성하세요.', '"누구의 복제본(replica of)" 인지 알려 주는 옵션입니다.',
       "redis-server --port 6397 --{0} 127.0.0.1 6396 --daemonize yes", ['replicaof', 'bind', 'port', 'save'], [0],
       '`--replicaof 주소 포트` 로 띄우면 그 서버의 데이터를 받아 따라가는 읽기 전용 복제본이 됩니다. `--bind` 는 들을 주소, `--port` 는 자기 포트, `--save` 는 저장 주기라 복제와 관계가 없습니다.')
# 5
b.order('주 저장소가 멈췄다 돌아올 때 담기가 흘러가는 순서', '2번처럼 고친 서비스에서 주 저장소가 멈췄다가 다시 떠, 멈춘 동안의 담기가 장바구니에 들어가기까지의 흐름입니다. 일어나는 순서대로 놓으세요.', '반영은 저장소가 받아 줄 수 있을 때만 됩니다.',
        ['서버가 다음 요청을 받으면서 모아 둔 담기를 주 저장소에 반영하고 파일을 비운다', '주 저장소의 장바구니에 상품이 모두 있고 pending 파일이 비었는지 본다', '주 저장소를 다시 띄우고 복제본이 따라붙었는지 확인한다', '멈춘 동안 들어온 담기를 각 서버가 pending 파일에 적는다'], [3, 2, 0, 1],
        '반영할 담기는 멈춘 동안 먼저 쌓여 있어야 하고, 반영은 주 저장소가 다시 떠야 받아 줄 수 있습니다. 잃은 것이 없는지는 반영이 끝난 뒤에야 확인할 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 주 저장소에서 읽지 못하면 복제본($S)에서 읽는다
```edit /srv/lab/r1/server.sh
 mkdir -p $D/$name
-load() { $P get "session:$1" 2>/dev/null; }
-items() { $P lrange "cart:$1" 0 -1 2>/dev/null; }
+load() { $P get "session:$1" 2>/dev/null || $S get "session:$1" 2>/dev/null; }
+items() { $P lrange "cart:$1" 0 -1 2>/dev/null || $S lrange "cart:$1" 0 -1 2>/dev/null; }
 flush_pending() {   # 이 서버에 모아 둔 담기(pending)를 주 저장소에 반영하고 비운다
```

grep -n '^load()\\|^items()' /srv/lab/r1/server.sh

# 읽기는 복제본으로 버티고, 쓰기(새 로그인)는 분명하게 막는다. 대가: 주 저장소가 멈추기 직전에 쓴 값은 복제본에 아직 없을 수 있다''',
    2: '''# 주 저장소에 못 담으면 이 서버의 pending 파일에 적어 두고, 요청이 올 때마다 먼저 pending 을 주 저장소에 옮겨 본다
```edit /srv/lab/r2/server.sh
 }
+flush_pending
 case "$req" in
```

```edit /srv/lab/r2/server.sh
        [ -n "$u" ] || { echo "[$name] 로그인이 필요합니다"; exit 1; }
-       $P rpush "cart:$u" "$4" >/dev/null 2>&1 || { echo "[$name] 담지 못했습니다"; exit 1; }
+       $P rpush "cart:$u" "$4" >/dev/null 2>&1 || { echo "$u $4" >> $D/$name/pending; echo "[$name] 잠시 뒤 반영됩니다"; exit 0; }
        echo "[$name] 담았습니다";;
```

# 대가: 모아 둔 담기는 그 서버 디스크에만 있어서, 반영 전에 그 서버가 사라지면 잃고, 반영 전에는 다른 서버의 장바구니 화면에 보이지 않는다'''
})

if __name__ == '__main__':
    preview(b)
