import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 829: 수평 확장과 상태 첫 실습 (시스템 설계 단원 78 의 첫 실습, 2026-12-02 사용자 요청 "시스템 설계 보강". 명세 결정 4 의 단원 4 실습).
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(쇼핑몰의 로그인·장바구니·상품 목록)는 사용자가 정하지 않아 추정으로 골랐다.
# 실제 HTTP 대신 분산기(lb.sh)와 앱 서버(server.sh)를 셸 스크립트로 흉내 낸다. 쉬운 실습이라 haproxy 설정 대신 개념(상태의 위치, 장애 범위)에 집중한다.
# 비교한 세트:
#  - 591(네트워크, 퀴즈): 세션 고정이 서버 장애 때 세션을 잃는다는 판단. 여기서는 세션을 공유 저장소로 옮기는 것을 터미널에서 직접 한다.
#  - 785(단원 78 퀴즈): 공유 저장소가 멈출 때·느릴 때·늘려도 빨라지지 않는 지점의 판단. 여기서는 그 앞 단계와, 저장소가 멈춰도 상품 목록은 보이게 하는 대체 동작 한 가지를 손으로 한다.
#  - 527:10(Redis Hash 에 세션 저장): redis 명령 연습. 여기서는 여러 서버가 세션을 함께 보는 구조를 다룬다.
#  - 788(장애 격리 심화): 의존 서비스가 느릴 때의 타임아웃·브레이커. 여기서는 저장소가 아예 멈췄을 때 필요 없는 의존을 끊는 한 줄만 다룬다.
# 새 각도: 1 서버마다 따로 둔 세션을 공유 저장소로 옮기기 2 상태가 밖에 있으니 서버를 그냥 하나 더 붙이기 3 공유 저장소에 남기는 부가 기록이 실패해도 본 응답은 내기
#  (785:3 은 저장소 장애 때 공개 데이터는 계속 주고 세션이 필요한 기능만 막는 '대체 동작 고르기'다. 2026-12-02 독립 점검 지적으로 3번을 부가 기능의 쓰기 실패가 본 기능을 깨뜨리는 상황으로 바꿨다)
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 분산기를 직접 불러 응답한 서버 이름과 결과로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

RC = 'redis-cli -p 6394'
REDIS_UP = ("redis-server --port 6394 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
            f"i=0; while ! {RC} ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done")

def up(t, files, servers, extra=''):
    """작업 폴더를 새로 만들고 redis(6394)를 빈 상태로 띄운 뒤 분산기·서버 스크립트와 서버 목록을 놓는다"""
    D = f'/srv/lab/{t}'
    return (f"{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; rm -rf {D}; mkdir -p {D}; {REDIS_UP}; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files)
            + f"; for s in {' '.join(servers)}; do echo $s; done > {D}/servers.txt" + (('; ' + extra) if extra else ''))

def lb(t):
    return ("#!/bin/sh\n# 앞단 분산기: servers.txt 에 적힌 서버에 요청을 차례로 나눠 준다. 사용: lb.sh login 사용자 | cart 세션 | products [세션]\n"
            f"D=/srv/lab/{t}\n"
            "n=$(cat $D/.rr 2>/dev/null || echo 0); echo $((n+1)) > $D/.rr\n"
            "cnt=$(grep -c . $D/servers.txt)\ni=$((n % cnt + 1))\nsrv=$(grep . $D/servers.txt | sed -n \"${i}p\")\n"
            "exec $D/server.sh \"$srv\" \"$@\"\n")

def server(t, store):
    return ("#!/bin/sh\n# 앱 서버. 사용: server.sh 서버이름 login 사용자 | cart 세션 | products [세션]\n"
            f"D=/srv/lab/{t}\n"
            f"STORE={store}          # 세션을 둘 곳: local(이 서버의 폴더) 또는 redis(모든 서버가 함께 보는 공유 저장소)\n"
            "R=\"redis-cli -p 6394\"\n"
            "name=\"$1\"; req=\"$2\"; sid=\"$3\"\n"
            "save() { if [ \"$STORE\" = redis ]; then $R set \"session:$1\" \"$2\" EX 1800 >/dev/null; else mkdir -p $D/$name/sessions && echo \"$2\" > $D/$name/sessions/$1; fi; }\n"
            "load() { if [ \"$STORE\" = redis ]; then $R get \"session:$1\" 2>/dev/null; else cat $D/$name/sessions/$1 2>/dev/null || true; fi; }\n"
            "products() {\n"
            "  $R lpush \"recent:$sid\" products >/dev/null 2>&1 || return 1     # 최근 본 화면 기록(부가 기능)을 공유 저장소에 남긴다\n"
            "  echo \"[$name] 오늘의 상품: 키보드, 마우스, 모니터\"\n"
            "}\n"
            "case \"$req\" in\n"
            "  login) sid=$(date +%s%N); save \"$sid\" \"$3\" || { echo \"[$name] 로그인 실패\"; exit 1; }; echo \"$sid\";;\n"
            "  cart) u=$(load \"$sid\") || { echo \"[$name] 세션 저장소에 닿지 않습니다\"; exit 1; }\n"
            "        [ -n \"$u\" ] || { echo \"[$name] 로그인이 필요합니다\"; exit 1; }\n"
            "        echo \"[$name] $u 님의 장바구니\";;\n"
            "  products) products || { echo \"[$name] 500 오류\"; exit 1; };;\n"
            "  *) echo \"[$name] 없는 요청\"; exit 1;;\n"
            "esac\n")

def carts(t, n):
    """로그인한 뒤 장바구니를 n 번 연다. 모두 성공하면 응답들을 $out 에 남긴다"""
    D = f'/srv/lab/{t}'
    return (f'sid=$({D}/lb.sh login minsu) || exit 1; out=""; i=0; while [ $i -lt {n} ]; do r=$({D}/lb.sh cart "$sid") || exit 1; '
            f'echo "$r" | grep -q "minsu 님의 장바구니" || exit 1; out="$out $r"; i=$((i+1)); done; ')

b = SetBuilder(829, '상태 첫 실습: 세션을 공유 저장소로, 서버 하나 더 붙이기, 부가 기록이 실패해도 상품은 보이게',
               '앞단 분산기가 요청을 앱 서버들에 차례로 나눠 주는 작은 쇼핑몰입니다. 서버마다 따로 둔 로그인 정보 때문에 로그인이 풀리고, 정보를 한곳에 모으고 나니 이번엔 그 한곳이 멈출 때 상관없는 화면까지 멈춥니다. '
               '설정 한 줄, 서버 목록 한 줄, 코드 한 줄을 고치며 "상태를 어디에 두느냐"가 확장과 장애 범위를 어떻게 바꾸는지 직접 봅니다.',
               'linux', '시스템 설계', 78, 811, '🧱',
               [{"title": "Redis SET 명령 (EX 옵션)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "The Twelve-Factor App: 프로세스", "url": "https://12factor.net/ko/processes"}], 829)
b.use_case = '서버를 늘렸더니 로그인이 풀리거나 공유 저장소 하나 때문에 상관없는 화면까지 멈출 때, 상태를 옮기고 장애 범위를 줄일 수 있어요.'

# ---------------------------------------------------------------- 1 세션을 공유 저장소로
S1 = up('s1', [('lb.sh', lb('s1')), ('server.sh', server('s1', 'local'))], ['a', 'b'])
b.nt('로그인하고 장바구니를 열면 번갈아 로그인이 풀린다',
     '`/srv/lab/s1/server.sh` 가 세션을 **모든 서버가 함께 보는 공유 저장소(redis)** 에 두게 고치세요. 지금은 세션을 로그인을 받은 서버의 폴더에만 적어서, 분산기가 요청을 다른 서버로 보내면 "로그인이 필요합니다" 가 뜹니다.\n\n'
     '- 직접 확인: `sid=$(/srv/lab/s1/lb.sh login minsu)` 로 로그인한 뒤 `/srv/lab/s1/lb.sh cart $sid` 를 몇 번 불러 보세요. 맨 앞 `[a]`·`[b]` 가 응답한 서버입니다.\n'
     '- server.sh 에는 두 저장 방식이 이미 들어 있습니다. 어느 쪽을 쓸지 정하는 줄만 바꾸면 됩니다.',
     'server.sh 위쪽의 `STORE=local` 이 세션을 둘 곳을 정합니다. `STORE=redis` 로 바꿔 보세요. `sed -i \'s/^STORE=local/STORE=redis/\' 파일` 로 바꿀 수 있습니다.',
     "sed -i 's/^STORE=local/STORE=redis/' /srv/lab/s1/server.sh\n"
     "sid=$(/srv/lab/s1/lb.sh login minsu); for i in 1 2 3 4; do /srv/lab/s1/lb.sh cart $sid; done\n\n"
     "# 세션이 서버 밖(공유 저장소)에 있으니 어느 서버가 받아도 같은 세션을 읽는다",
     S1, [chk('로그인 뒤 장바구니를 네 번 열어 모두 성공하고 두 서버가 모두 응답했다', carts('s1', 4) + 'echo "$out" | grep -q "\\[a\\]" && echo "$out" | grep -q "\\[b\\]"'),
          chk('세션이 공유 저장소에 있다', f'sid=$(/srv/lab/s1/lb.sh login jia) && [ "$({RC} get "session:$sid")" = "jia" ]')])

# ---------------------------------------------------------------- 2 서버 하나 더 붙이기
S2 = up('s2', [('lb.sh', lb('s2')), ('server.sh', server('s2', 'redis'))], ['a', 'b'])
b.nt('손님이 늘어 서버 c 를 하나 더 붙인다',
     '분산기의 서버 목록 `/srv/lab/s2/servers.txt` 에 **서버 `c` 를 더해** 요청이 a·b·c 세 서버로 나뉘게 하세요. 로그인한 손님은 c 가 받아도 로그인이 유지되어야 합니다.\n\n'
     '- 이 서비스는 이미 세션을 공유 저장소(redis)에 둡니다. 서버 c 에 따로 할 일이 있는지 생각해 보세요.\n'
     '- 직접 확인: 로그인한 뒤 장바구니를 여섯 번 열어 `[c]` 가 응답하는지 봅니다.',
     '분산기는 servers.txt 에 한 줄에 하나씩 적힌 서버에 차례로 보냅니다. `echo c >> /srv/lab/s2/servers.txt` 처럼 파일 끝에 한 줄을 붙이면 됩니다.',
     "echo c >> /srv/lab/s2/servers.txt\n"
     "sid=$(/srv/lab/s2/lb.sh login minsu); for i in 1 2 3 4 5 6; do /srv/lab/s2/lb.sh cart $sid; done\n\n"
     "# 서버에 남는 상태가 없으니 새 서버는 목록에 이름만 올리면 바로 같은 손님을 받을 수 있다",
     S2, [chk('서버 c 도 요청을 받는다', carts('s2', 6) + 'echo "$out" | grep -q "\\[c\\]"'),
          chk('a·b 도 계속 요청을 받는다', carts('s2', 6) + 'echo "$out" | grep -q "\\[a\\]" && echo "$out" | grep -q "\\[b\\]"')])

# ---------------------------------------------------------------- 3 저장소가 멈춰도 상품 목록은 보이게
S3 = up('s3', [('lb.sh', lb('s3')), ('server.sh', server('s3', 'redis'))], ['a', 'b'])
DOWN = f'{RC} shutdown nosave >/dev/null 2>&1; sleep 0.3; '
RESTORE = f'{{ {RC} ping >/dev/null 2>&1 || {{ {REDIS_UP}; }}; }}'
b.nt('세션 저장소가 멈추자 상품 목록까지 500 오류가 난다',
     '공유 저장소(redis)가 멈춰도 **상품 목록(`products`)은 그대로 보이게** `/srv/lab/s3/server.sh` 를 고치세요. 상품 목록은 "최근 본 화면" 기록을 공유 저장소에 남기는데, 이 부가 기록이 실패하면 목록까지 통째로 500 오류를 냅니다.\n\n'
     '- 직접 확인: `redis-cli -p 6394 shutdown nosave` 로 저장소를 멈춘 뒤 `/srv/lab/s3/lb.sh products` 를 불러 보세요. 다시 띄우려면 `redis-server --port 6394 --save \'\' --daemonize yes` 입니다.\n'
     '- 저장소가 살아 있을 때는 최근 본 기록이 계속 남아야 합니다. 장바구니(`cart`)는 세션이 꼭 필요하니 저장소가 멈추면 실패해도 됩니다.',
     'server.sh 의 `products()` 첫 줄 끝 `|| return 1` 이 기록 실패를 화면 실패로 바꿉니다. 그 줄의 `|| return 1` 을 `|| true` 로 바꾸면 기록만 건너뛰고 목록은 보여 줍니다. `sed -i \'/recent:/s/찾을말/바꿀말/\' 파일` 은 recent: 가 든 줄에서만 바꿉니다.',
     "sed -i '/recent:/s/|| return 1/|| true/' /srv/lab/s3/server.sh\n"
     "redis-cli -p 6394 shutdown nosave; /srv/lab/s3/lb.sh products; /srv/lab/s3/lb.sh products\n"
     "redis-server --port 6394 --save '' --daemonize yes\n\n"
     "# 있으면 좋은 부가 기능(최근 본 기록)의 실패가 본 기능(상품 목록)을 깨뜨리지 않게 하면, 저장소가 멈출 때 멈추는 범위가 그만큼 줄어든다",
     S3, [chk('저장소가 멈춰도 두 서버 모두 상품 목록을 보여 준다',
              f'{RESTORE}; {DOWN}ok=1; out=""; for i in 1 2; do r=$(timeout 5 /srv/lab/s3/lb.sh products x) || ok=0; echo "$r" | grep -q "오늘의 상품: 키보드" || ok=0; out="$out $r"; done; '
              f'echo "$out" | grep -q "\\[a\\]" && echo "$out" | grep -q "\\[b\\]" || ok=0; {RESTORE}; [ $ok = 1 ]'),
          chk('저장소가 살아 있으면 최근 본 기록이 남는다', f'{RESTORE}; k=t$(date +%N); /srv/lab/s3/lb.sh products $k >/dev/null && [ "$({RC} llen recent:$k)" -ge 1 ]'),
          chk('저장소가 멈추면 장바구니는 실패로 알린다', f'{RESTORE}; sid=$(/srv/lab/s3/lb.sh login minsu); {DOWN}! timeout 5 /srv/lab/s3/lb.sh cart "$sid" >/dev/null; r=$?; {RESTORE}; [ $r = 0 ]')])

# 4
b.choice('새로 붙인 서버 c 가 처음 받은 장바구니 요청이 성공한 이유',
         '2번 실습에서 서버 c 는 목록에 막 올라왔고, 민수가 로그인한 곳은 a 였습니다. 그런데 c 가 받은 민수의 장바구니 요청도 성공했습니다. 이유로 맞는 것은?',
         '세션이 어디에 적혀 있는지 떠올려 보세요.',
         ['세션이 서버가 아니라 공유 저장소에 있어서', 'c 가 처음 뜰 때 a 의 세션 폴더를 통째로 복사해 와서', '분산기가 로그인한 손님을 늘 같은 서버로 보내서', '로그인할 때 앞으로 붙을 서버에도 미리 적어 둬서'], 0,
         '세션이 공유 저장소(redis)에 있으니 어느 서버든 같은 세션을 읽습니다. 서버끼리 세션 폴더를 복사하는 기능은 없고, 이 분산기는 요청을 차례로 나눌 뿐 손님을 한 서버에 묶지 않습니다(세션 고정은 서버가 빠지면 그 서버의 세션을 잃습니다). 미래의 서버를 알 방법도 없습니다.')
# 5
b.fill('지금 로그인해 있는 세션 수 세기', '공유 저장소에 세션이 `session:번호` 이름으로 쌓이고, 최근 본 기록(`recent:번호`) 같은 다른 키도 함께 있습니다. 세션만 몇 개인지 세려고 합니다. 빈칸을 채우세요.', '이름이 session: 으로 시작하는 키를 모두 고르는 패턴입니다.',
       "redis-cli -p 6394 --scan --pattern '{0}' | wc -l", ['session:*', '*', 'session', 'recent:*'], [0],
       "`--scan --pattern 'session:*'` 은 이름이 session: 으로 시작하는 키를 조금씩 나눠 훑어 줍니다(운영 중에 `KEYS` 로 한 번에 훑으면 그동안 다른 요청이 멈춥니다). `*` 는 모든 키라 최근 본 기록까지 섞이고, `session` 은 그 이름 하나만 찾으며, `recent:*` 는 최근 본 기록만 셉니다.")
# 6
b.order('운영 중인 서비스에 서버를 하나 더 붙이는 순서', '세션을 공유 저장소에 두는 서비스에 서버 d 를 더 붙이려고 합니다. 손님이 오류를 겪지 않게 하는 순서대로 놓으세요.', '손님 요청이 d 로 가기 전에 d 가 준비되어 있어야 합니다.',
        ['분산기 서버 목록에 d 를 올린다', '요청이 d 까지 고르게 나뉘는지 확인한다', 'd 가 같은 세션 저장소를 보게 설정한다', 'd 에 직접 요청을 보내 로그인·장바구니가 되는지 확인한다'], [2, 3, 0, 1],
        '새 서버가 같은 세션 저장소를 보게 설정하고, 분산기 없이 직접 불러 동작을 확인한 다음에 목록에 올립니다. 목록에 올린 뒤에는 실제로 요청이 나뉘는지 봅니다. 확인 전에 목록에 올리면 손님 요청이 준비 안 된 서버로 갑니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 세션을 둘 곳을 이 서버의 폴더에서 공유 저장소(redis)로 바꾼다
```edit /srv/lab/s1/server.sh
 D=/srv/lab/s1
-STORE=local          # 세션을 둘 곳: local(이 서버의 폴더) 또는 redis(모든 서버가 함께 보는 공유 저장소)
+STORE=redis          # 세션을 둘 곳: local(이 서버의 폴더) 또는 redis(모든 서버가 함께 보는 공유 저장소)
 R="redis-cli -p 6394"
```

sid=$(/srv/lab/s1/lb.sh login minsu); for i in 1 2 3 4; do /srv/lab/s1/lb.sh cart $sid; done

# 세션이 서버 밖(공유 저장소)에 있으니 어느 서버가 받아도 같은 세션을 읽는다''',
    3: '''# 부가 기능(최근 본 화면 기록)이 실패해도 상품 목록은 보여 주게, 실패를 무시한다(|| true)
```edit /srv/lab/s3/server.sh
 products() {
-  $R lpush "recent:$sid" products >/dev/null 2>&1 || return 1     # 최근 본 화면 기록(부가 기능)을 공유 저장소에 남긴다
+  $R lpush "recent:$sid" products >/dev/null 2>&1 || true     # 최근 본 화면 기록(부가 기능)을 공유 저장소에 남긴다
   echo "[$name] 오늘의 상품: 키보드, 마우스, 모니터"
```

redis-cli -p 6394 shutdown nosave; /srv/lab/s3/lb.sh products; /srv/lab/s3/lb.sh products
redis-server --port 6394 --save '' --daemonize yes

# 있으면 좋은 부가 기능(최근 본 기록)의 실패가 본 기능(상품 목록)을 깨뜨리지 않게 하면, 저장소가 멈출 때 멈추는 범위가 그만큼 줄어든다'''
})

if __name__ == '__main__':
    preview(b)
