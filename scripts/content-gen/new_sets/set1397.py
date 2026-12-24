import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1397: 시스템 설계 단원 78(수평 확장과 상태) 쉬운 실습 — 1117(수평 확장 실습 4) 뒤에 둔다. 근거 퀴즈는 785·830(세션 저장소 이전·세션 크기·로컬 캐시·숨은 상태).
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 시스템 설계는 실습 비율 37.3% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 단원 78 퀴즈(785·830)에서 손으로 해 보지 않은 것을 고름.
#   1 세션 저장소를 옮기는 동안 두 곳에 쓰고 새 곳부터 읽기(785:9) 2 옛 저장소에만 남은 세션을 남은 수명 그대로 옮기되 새 값은 덮지 않기(785:9)
#   3 서버마다 따로 두던 캐시를 공유 캐시로(830:4) 4 세션에 든 큰 목록을 빼서 요청마다 오가는 값 줄이기(785:5 해설)
#   5 서버를 늘리기 전에 서버 안에 남는 상태 찾기(830:5)
# 겹침 점검(2026-12-22): 분야 전체 실습 제목 300개(DB) + new_sets·migrations·02_content_snapshot 을 grep
#   (세션, session:, MIGRATE, PTTL, 이전, 공유 캐시, 로컬 캐시, 숨은 상태, 잠금, NX EX, MGET, pipeline, 타임아웃).
#   - 829:1 은 세션을 공유 저장소에 두기, 834 는 주 저장소 장애 때 복제본에서 읽기, 여기 1·2 는 저장소를 무중단으로 바꾸는 이전 과정이다.
#   - 1117:4 는 로컬 캐시의 무효화 구독, 827·1276·1359 는 캐시 자체 기법, 여기 3 은 서버 수만큼 늘어나는 DB 읽기를 공유 캐시로 줄이기.
#   - 1116:2(단원 75)는 세션 메모리 어림, 여기 4 는 세션 값에서 큰 필드를 빼는 실제 수정이다.
#   - 뺀 후보: 저장소 호출 시간 제한(788·836 과 겹침), 여섯 번 왕복을 한 번에(1276:1 MGET), 서버 여러 대의 공동 한도(1361:1),
#     예약 작업 잠금 만료(1051:1·2·6 토큰·만료 락), 채팅 발행·구독(1364:1).
#   - 같은 회차 형제 세트 1395·1396·1398(단원 93·77·79)과 주제가 겹치지 않는다.
# 샌드박스 linux(etude-linux: redis 6.0, dash). 학습자는 root. 기대값 사본은 /var/tmp/.lab_* (위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

A, B = 6441, 6442
RA, RB = f"redis-cli -p {A}", f"redis-cli -p {B}"
RND = "$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"

def setup(files=(), body='', ports=(A,)):
    s = ''.join(f"redis-cli -p {p} shutdown nosave >/dev/null 2>&1; " for p in (A, B, 6443)) + "sleep 0.2; rm -rf /srv/lab /srv/app /var/tmp/.lab_* /tmp/local_state.txt; mkdir -p /srv/lab"
    for p in ports:
        s += f"; redis-server --port {p} --save '' --appendonly no --daemonize yes >/dev/null; i=0; while ! redis-cli -p {p} ping >/dev/null 2>&1 && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/var/tmp/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]"
    return s

b = SetBuilder(1397, '세션 저장소 옮기고 줄이기 실습: 세션 저장소 무중단 이전, 옛 저장소에만 남은 세션 옮기기, 서버마다 따로 두던 캐시, 세션에서 큰 목록 빼기, 서버 안에 남는 상태',
               '서버를 여러 대로 늘린 서비스의 상태를 직접 다룹니다. 세션 저장소를 멈추지 않고 새 Redis 로 옮기며 두 곳에 쓰고 새 곳부터 읽고, '
               '옛 저장소에만 남은 세션을 남은 수명 그대로 옮기고, 서버마다 따로 두어 DB 읽기를 늘리던 캐시를 공유 캐시로 바꾸고, '
               '요청마다 오가는 세션 값에서 큰 목록을 빼고, 서버를 늘리기 전에 서버 안에 남는 상태를 찾아냅니다.',
               'linux', '시스템 설계', 78, 0, '🧩',
               [{"title": "Redis: SET (EX, NX)", "url": "https://redis.io/docs/latest/commands/set/"},
                {"title": "Redis: MIGRATE (COPY)", "url": "https://redis.io/docs/latest/commands/migrate/"},
                {"title": "Redis: TTL / PTTL", "url": "https://redis.io/docs/latest/commands/ttl/"},
                {"title": "The Twelve-Factor App: VI. Processes (stateless)", "url": "https://12factor.net/processes"}], 1397)
b.use_case = '세션 저장소를 바꾸거나 서버를 늘릴 때 로그인이 풀리거나, DB 읽기가 서버 수만큼 늘거나, 서버마다 결과가 달라지는 일을 미리 막을 수 있어요.'

# ---------- 1 이전 중: 두 곳에 쓰고 새 곳부터 읽기
SRV1 = f"""#!/bin/sh
# 앱 서버(흉내). 사용: sh /srv/lab/server.sh login 이름 | cart 세션번호 | add 세션번호 상품
# 세션은 session:세션번호 키에 "이름|상품,상품" 으로 두고 30분(1800초) 뒤 만료된다
A="{RA}"   # 옛 세션 저장소
B="{RB}"   # 새 세션 저장소
get() {{ $A get "session:$1"; }}
put() {{ $A set "session:$1" "$2" ex 1800 > /dev/null; }}
case $1 in
  login) sid=s$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); put $sid "$2|"; echo $sid ;;
  cart)  v=$(get "$2"); [ -n "$v" ] || {{ echo "로그인이 필요합니다"; exit 1; }}; echo "${{v%%|*}}: ${{v#*|}}" ;;
  add)   v=$(get "$2"); [ -n "$v" ] || {{ echo "로그인이 필요합니다"; exit 1; }}; c=${{v#*|}}; put "$2" "${{v%%|*}}|${{c:+$c,}}$3"; echo ok ;;
esac
"""
S1 = setup([('server.sh', SRV1)], 'for u in minsu jia; do sh server.sh login $u >/dev/null; done\n', ports=(A, B))
K1 = 'sid=t' + RND + RND + '; '
b.nt('세션 저장소를 새 Redis 로 옮기는 동안: 두 곳에 쓰고, 새 곳부터 읽기',
     f'세션을 옛 Redis A(포트 {A})에서 새 Redis B(포트 {B})로 옮기려 합니다. 서비스를 멈출 수 없어서, 한동안 **읽을 때는 B 를 먼저 보고 없으면 A 에서, 쓸 때는 A 와 B 모두에** 쓰는 방식으로 돌립니다. '
     '그동안 A 에만 있던 세션은 만료되거나, 손님이 무언가를 담는 순간 B 에도 쓰입니다.\n\n'
     '`/srv/lab/server.sh` 의 `get`·`put` 두 함수를 고쳐서 이 방식이 되게 하세요.\n\n'
     '- `get 세션번호`: B 에 값이 있으면 그 값, 없으면 A 의 값을 출력합니다(둘 다 없으면 빈 값).\n'
     '- `put 세션번호 값`: A 와 B 모두에 `ex 1800`(30분)으로 씁니다.\n'
     '- 확인: `sid=$(sh /srv/lab/server.sh login minsu); sh /srv/lab/server.sh add $sid apple; redis-cli -p 6442 get session:$sid; sh /srv/lab/server.sh cart $sid`\n'
     '- 채점은 A 에만 있는 세션, B 에 더 새 값이 있는 세션, 새 로그인으로 나눠 봅니다.',
     '`get` 은 B 에 먼저 묻고, 받은 값이 비어 있을 때만 A 에 묻게 하면 됩니다(셸 함수 안에서도 변수에 받아 `[ -n "$v" ]` 로 볼 수 있습니다). '
     '`put` 은 지금 A 에 쓰는 것과 같은 일을 B 에도 한 번 더 합니다. B 를 먼저 읽는 이유는, 두 곳에 쓰기 시작한 뒤에 바뀐 값은 B 에 있기 때문입니다.',
     "cd /srv/lab\nsed -i 's/^get() { $A get \"session:$1\"; }/get() { v=$($B get \"session:$1\"); [ -n \"$v\" ] || v=$($A get \"session:$1\"); echo \"$v\"; }/' server.sh\n"
     "sed -i 's/^put() { $A set \"session:$1\" \"$2\" ex 1800 > \\/dev\\/null; }/put() { $A set \"session:$1\" \"$2\" ex 1800 > \\/dev\\/null; $B set \"session:$1\" \"$2\" ex 1800 > \\/dev\\/null; }/' server.sh\n"
     "grep -n '^get\\|^put' server.sh\nsid=$(sh server.sh login minsu); sh server.sh add $sid apple; " + RB + " get session:$sid; sh server.sh cart $sid\n\n"
     "# 저장소 이전은 '새 곳에도 쓰기 → 새 곳부터 읽기 → 옛 곳에만 있는 것이 사라질 때까지(세션 최대 수명) 기다리거나 옮기기 → 옛 곳 걷어 내기' 순서다. "
     "한 대에서 확인한 뒤 나머지 서버에 넓히고, 모든 서버가 두 곳에 쓰게 된 뒤부터 기다리는 시간을 센다",
     S1,
     [chk('A 에만 있는 세션도 읽힌다', K1 + f'{RA} set session:$sid "kim|pen" ex 600 >/dev/null; o=$(sh /srv/lab/server.sh cart $sid); {RA} del session:$sid >/dev/null; [ "$o" = "kim: pen" ]'),
      chk('두 곳에 다 있으면 B 의 값을 읽는다',
          K1 + f'{RA} set session:$sid "kim|pen" ex 600 >/dev/null; {RB} set session:$sid "kim|pen,cup" ex 600 >/dev/null; o=$(sh /srv/lab/server.sh cart $sid); '
          f'{RA} del session:$sid >/dev/null; {RB} del session:$sid >/dev/null; [ "$o" = "kim: pen,cup" ]'),
      chk('로그인과 담기는 A·B 모두에 30분 만료로 쓴다',
          f's=$(sh /srv/lab/server.sh login lee{RND}) && sh /srv/lab/server.sh add $s cup >/dev/null && a=$({RA} get session:$s) && b2=$({RB} get session:$s) && '
          f'ta=$({RA} ttl session:$s) && tb=$({RB} ttl session:$s) && {RA} del session:$s >/dev/null && {RB} del session:$s >/dev/null && '
          '[ "$a" = "${a%%|*}|cup" ] && [ "$a" = "$b2" ] && [ $ta -gt 1700 ] && [ $ta -le 1800 ] && [ $tb -gt 1700 ] && [ $tb -le 1800 ]'),
      chk('A 에만 있던 세션에 담으면 B 에도 쓰인다',
          K1 + f'{RA} set session:$sid "kim|pen" ex 600 >/dev/null; sh /srv/lab/server.sh add $sid cup >/dev/null; b2=$({RB} get session:$sid); a=$({RA} get session:$sid); '
          f'{RA} del session:$sid >/dev/null; {RB} del session:$sid >/dev/null; [ "$b2" = "kim|pen,cup" ] && [ "$a" = "kim|pen,cup" ]')])

# ---------- 2 A 에만 남은 세션을 남은 수명 그대로 B 로
# A: 세션 220~300 개(남은 수명 제각각) + 세션이 아닌 키. B: 그중 절반쯤은 이미 있고 일부는 더 새 값, B 에만 있는 세션도 있다
MK2 = r"""n=$(( RND % 80 + 220 ))
i=0; : > /var/tmp/.lab_aonly; : > /var/tmp/.lab_bkeep
while [ $i -lt $n ]; do i=$((i + 1))
  k=session:s$i-$(( RND % 1000 )); t=$(( RND % 7200 + 21600 )); v="u$i|item$(( RND % 50 ))"
  echo "set $k $v ex $t"
  case $(( RND % 4 )) in
    0) echo "$k" >> /var/tmp/.lab_aonly ;;
    1) echo "$k" >> /var/tmp/.lab_aonly ;;
    2) echo "$k $v" >> /var/tmp/.lab_bkeep; echo "B set $k $v ex 28800" ;;
    3) echo "$k $v,new" >> /var/tmp/.lab_bkeep; echo "B set $k $v,new ex 28800" ;;
  esac
done > /var/tmp/.lab_cmds
for j in 1 2 3 4 5; do echo "set recent:s$j a,b,c"; echo "set rate:u$j 7 ex 60"; done >> /var/tmp/.lab_cmds
for j in 1 2 3; do k=session:b$j$(( RND % 1000 )); echo "B set $k only-b ex 28800"; echo "$k only-b" >> /var/tmp/.lab_bkeep; done >> /var/tmp/.lab_cmds
grep -v '^B ' /var/tmp/.lab_cmds | RA >/dev/null
grep '^B ' /var/tmp/.lab_cmds | cut -c3- | RB >/dev/null
RA dbsize > /var/tmp/.lab_adb
""".replace('RND', RND.replace('$', '$')).replace('RA', RA).replace('RB', RB)
S2 = setup((), MK2, ports=(A, B))
b.nt('옛 저장소 A 를 끄기 전에: A 에만 남은 세션을 남은 수명 그대로 B 로 옮기기',
     f'1번처럼 두 곳에 쓰기 시작했지만, 손님이 아무것도 하지 않아 **A(포트 {A})에만 남아 있는 세션**이 아직 많습니다. A 에는 1번 전에 "로그인 유지"로 만든 세션(최대 수명 8시간)도 남아 있어, 그만큼 기다리지 않고 오늘 A 를 끄려고, '
     f'A 에만 있는 세션을 **B(포트 {B})로 옮기려** 합니다.\n\n'
     '- A 의 `session:` 으로 시작하는 키 가운데 **B 에 없는 것**을 같은 값으로 B 에 넣으세요. B 에서의 남은 수명은 **A 에서 남은 수명과 같아야** 합니다(최대 수명으로 늘리거나 만료 없이 두면 안 됩니다).\n'
     '- B 에 **이미 있는 세션은 덮어쓰지 마세요.** 두 곳에 쓰기 시작한 뒤 바뀐 값은 B 쪽이 더 새 값입니다.\n'
     '- `session:` 이 아닌 키(`recent:`, `rate:`)는 옮기지 않고, A 는 그대로 둡니다(아직 옛 서버가 읽고 있습니다).\n\n'
     f'- 확인: `redis-cli -p {A} --scan --pattern "session:*" | wc -l; redis-cli -p {B} dbsize`',
     '키 목록은 `redis-cli -p 6441 --scan --pattern "session:*"` 로 얻습니다. 남은 수명은 `TTL 키`(초) 또는 `PTTL 키`(밀리초), 없는 키만 넣기는 `SET 키 값 EX 초 NX` 입니다. '
     f'`MIGRATE 127.0.0.1 {B} 키 0 5000 COPY` 는 수명까지 그대로 복사하고, 대상에 같은 키가 있으면 덮지 않고 오류를 냅니다(`COPY` 를 빼면 A 에서 지워집니다).',
     f"{RA} --scan --pattern 'session:*' | while read k; do\n  t=$({RA} pttl \"$k\"); v=$({RA} get \"$k\")\n"
     f"  [ \"$t\" -gt 0 ] && {RB} set \"$k\" \"$v\" px \"$t\" nx > /dev/null\ndone\n"
     f"{RA} --scan --pattern 'session:*' | wc -l; {RB} dbsize\n\n"
     "# MIGRATE ... COPY 로도 된다: 수명과 값이 그대로 가고, B 에 이미 있는 키는 BUSYKEY 오류로 남는다.\n"
     "# 옮긴 뒤 A 를 끄면, 두 곳에 쓰기 시작한 뒤 바뀐 세션(B)과 손대지 않은 세션(옮긴 것)이 모두 B 에 남는다. "
     "남은 수명을 늘리면 로그아웃해야 할 세션이 더 오래 살고, 덮어쓰면 방금 담은 상품이 사라진다",
     S2,
     [chk('A 에만 있던 세션이 같은 값과 같은 남은 수명으로 B 에 있다',
          f'r=0; n=0; while read k; do v=$({RA} get "$k"); ta=$({RA} ttl "$k"); vb=$({RB} get "$k"); tb=$({RB} ttl "$k"); '
          '[ "$ta" -le 0 ] && continue; n=$((n + 1)); { [ "$v" = "$vb" ] && [ $tb -ge $((ta - 3)) ] && [ $tb -le $((ta + 3)) ]; } || { r=1; break; }; done < /var/tmp/.lab_aonly; '
          '[ $n -ge 1 ] && exit $r; exit 1'),
      chk('B 에 이미 있던 세션은 값이 그대로다',
          f'while read k v; do [ "$({RB} get "$k")" = "$v" ] || exit 1; done < /var/tmp/.lab_bkeep'),
      chk('세션이 아닌 키는 옮기지 않았고 A 는 그대로다',
          f'[ -z "$({RB} --scan --pattern "recent:*")" ] && [ -z "$({RB} --scan --pattern "rate:*")" ] && [ "$({RA} --scan --pattern "recent:*" | wc -l)" = 5 ] && '
          f'while read k; do [ "$({RB} exists "$k")" = 1 ] && [ "$({RA} exists "$k")" = 0 ] && exit 1; done < /var/tmp/.lab_aonly; true')])

# ---------- 3 서버마다 따로 두던 캐시를 공유 캐시로
DB3 = """#!/bin/sh
# 상품 DB 에서 가격 하나 읽기(흉내). 사용: sh db.sh 상품번호   (고치지 않습니다)
echo "$1" >> /srv/lab/db/reads.log
sleep 0.05
p=$(awk -v k="$1" '$1==k {print $2}' /srv/lab/db/prices.txt)
[ -n "$p" ] || exit 1
echo "$p"
"""
SRV3 = """#!/bin/sh
# 앱 서버(흉내). 사용: sh server.sh 서버이름 상품번호  -> 가격
# 서버마다 자기 메모리(여기서는 자기 폴더 /srv/lab/cache/서버이름)에 60초 동안 캐시한다
d=/srv/lab/cache/$1; mkdir -p "$d"; f=$d/$2; now=$(date +%s)
if [ -f "$f" ] && [ $(( now - $(stat -c %Y "$f") )) -lt 60 ]; then cat "$f"; exit 0; fi
p=$(sh /srv/lab/db.sh "$2") || exit 1
echo "$p" > "$f"; echo "$p"
"""
LB3 = """#!/bin/sh
# 로드 밸런서(흉내). 사용: sh lb.sh 상품번호  -> 서버 web1~web12 에 차례로 보낸다   (고치지 않습니다)
n=$(( $(cat /srv/lab/.rr 2>/dev/null || echo 0) % 12 + 1 )); echo $n > /srv/lab/.rr
sh /srv/lab/server.sh web$n "$1"
"""
S3 = setup([('db.sh', DB3), ('server.sh', SRV3), ('lb.sh', LB3)],
           'mkdir -p db; : > db/reads.log; for i in $(seq 1 30); do echo "p$i $(( (' + RND + ' % 900 + 100) * 100 ))"; done > db/prices.txt\n'
           'md5sum db.sh lb.sh > /var/tmp/.lab_md5\n', ports=(6443,))
NEWP = 'cd /srv/lab && k=q' + RND + RND + ' && v=$(( (' + RND + ' % 900 + 100) * 100 )) && echo "$k $v" >> db/prices.txt && '
b.nt('서버를 12대로 늘렸더니 DB 의 가격 읽기가 서버 수만큼 늘었다: 공유 캐시로 바꾸기',
     '앱 서버 `/srv/lab/server.sh` 는 상품 가격을 **서버마다 자기 캐시**(`/srv/lab/cache/서버이름/`)에 60초 동안 둡니다. 로드 밸런서 `lb.sh` 가 요청을 web1~web12 에 차례로 나누니, '
     '같은 상품이라도 서버 12대가 각자 한 번씩 DB(`db.sh`)를 읽습니다. 가격이 바뀌면 **1분 안에** 화면에 반영되어야 합니다.\n\n'
     '`server.sh` 를 고쳐서 모든 서버가 함께 쓰는 **공유 캐시 Redis(포트 6443)** 의 `price:상품번호` 키에 가격을 **60초 이하**로 두고, 캐시에 없을 때만 DB 를 읽게 하세요. '
     '그러면 같은 상품은 서버가 몇 대든 1분에 한 번만 DB 를 읽습니다. `db.sh`·`lb.sh` 는 고치지 않습니다.\n\n'
     '- 확인: `for i in $(seq 12); do sh /srv/lab/lb.sh p1; done; grep -c "^p1$" /srv/lab/db/reads.log`\n'
     '- 서버마다 따로 두던 캐시(`/srv/lab/cache/`)는 더 쓰지 않습니다. 공유 캐시에서 값이 빠지면 어느 서버든 곧바로 DB 의 새 값을 읽어야 합니다.\n'
     '- 채점은 새 상품을 만들어 여러 서버로 부르고 DB 읽기 수를 세고, 공유 캐시의 값을 지운 뒤 가격이 바로 바뀌는지도 봅니다.',
     '캐시에서 읽기는 `p=$(redis-cli -p 6443 get price:$2)`, 비어 있으면 `db.sh` 로 읽은 뒤 `redis-cli -p 6443 set price:$2 "$p" ex 60` 으로 넣습니다. '
     '유지 시간을 60초보다 길게 하면 DB 읽기는 더 줄지만 "1분 안에 반영" 을 어깁니다.',
     "cat > /srv/lab/server.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6443\"\np=$($R get \"price:$2\")\n"
     "if [ -n \"$p\" ]; then echo \"$p\"; exit 0; fi\np=$(sh /srv/lab/db.sh \"$2\") || exit 1\n$R set \"price:$2\" \"$p\" ex 60 > /dev/null\necho \"$p\"\nEOF\n"
     "for i in $(seq 12); do sh /srv/lab/lb.sh p1; done; grep -c '^p1$' /srv/lab/db/reads.log\n\n"
     "# 서버마다 캐시를 따로 두면 DB 읽기가 '상품 수 × 서버 수 ÷ 유지 시간' 으로 서버 수에 비례해 는다. 공유 캐시 한 겹을 두면 서버 수와 상관없이 "
     "상품마다 유지 시간에 한 번만 읽는다. 대가는 공유 캐시 왕복 한 번과, 공유 캐시가 멈췄을 때의 대비다",
     S3,
     [chk('새 상품을 서버 12대가 받아도 DB 는 한 번만 읽고, 가격이 맞다',
          NEWP + 'o=$(for i in $(seq 1 14); do sh lb.sh $k; done | sort -u) && [ "$o" = "$v" ] && [ "$(grep -c "^$k$" db/reads.log)" = 1 ]'),
      chk('공유 캐시에서 가격이 빠지면, 전에 읽었던 서버도 새 가격을 준다',
          NEWP + 'a=$(sh server.sh web5 $k) && [ "$a" = "$v" ] && v2=$((v + 100)) && sed -i "s/^$k .*/$k $v2/" db/prices.txt && redis-cli -p 6443 del price:$k >/dev/null && '
          'o=$(sh server.sh web5 $k) && [ "$o" = "$v2" ]'),
      chk('공유 캐시의 가격은 60초 안에 만료된다',
          NEWP + 'sh lb.sh $k >/dev/null && t=$(redis-cli -p 6443 ttl price:$k) && [ "$(redis-cli -p 6443 get price:$k)" = "$v" ] && [ "$t" -gt 0 ] && [ "$t" -le 60 ]'),
      chk('db.sh 와 lb.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# ---------- 4 세션에서 큰 목록 빼기
SRV4 = f"""#!/bin/sh
# 앱 서버(흉내). 사용: sh /srv/lab/server.sh login 이름 | cart 세션 | add 세션 상품 | view 세션 상품 | recent 세션
# 세션 session:세션번호 = "이름|장바구니|최근본상품(최신이 앞)" , 30분 만료. 요청마다 세션 값을 통째로 읽는다
R="{RA}"
get() {{ $R get "session:$1"; }}
put() {{ $R set "session:$1" "$2" ex 1800 > /dev/null; }}
load() {{ v=$(get "$1"); [ -n "$v" ] || {{ echo "로그인이 필요합니다"; exit 1; }}; u=${{v%%|*}}; rest=${{v#*|}}; c=${{rest%%|*}}; r=${{rest#*|}}; }}
case $1 in
  login)  sid=s$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); put $sid "$2||"; echo $sid ;;
  cart)   load "$2"; echo "$u: $c" ;;
  add)    load "$2"; put "$2" "$u|${{c:+$c,}}$3|$r"; echo ok ;;
  view)   load "$2"; put "$2" "$u|$c|$3${{r:+,$r}}"; echo ok ;;
  recent) load "$2"; echo "$r" | cut -d, -f1-10 ;;
esac
"""
S4 = setup([('server.sh', SRV4)], 's=$(sh server.sh login minsu); for i in $(seq 1 400); do sh server.sh view $s item-$i >/dev/null; done; echo $s > /srv/lab/minsu.sid\n')
G4 = ('cd /srv/lab && s=$(sh server.sh login lee' + RND + ') && sh server.sh add $s pen >/dev/null && sh server.sh add $s cup >/dev/null && '
      'i=0; while [ $i -lt 60 ]; do i=$((i + 1)); sh server.sh view $s g$i-' + RND + ' >/dev/null || exit 1; done; ')
b.nt('세션 값이 커져 요청마다 수 KB 가 오간다: 최근 본 상품을 세션 밖으로 빼기',
     f'`/srv/lab/server.sh` 는 세션 한 값(`session:세션번호` = `이름|장바구니|최근본상품`)에 **최근 본 상품 목록을 끝없이** 이어 붙입니다. 요청마다 세션을 통째로 읽으니, '
     '많이 둘러본 손님은 장바구니를 열 때도 수 KB 를 주고받고, 서버를 늘릴수록 세션 저장소(포트 6441)의 네트워크가 먼저 한계에 닿습니다.\n\n'
     '`server.sh` 를 고쳐서 최근 본 상품을 **따로 된 키 `recent:세션번호`** 에 두고, 세션 값에는 `이름|장바구니` 만 남기세요.\n\n'
     '- `view` 는 상품을 `recent:세션번호` 에 더하고, `recent` 는 최근 본 상품 **10개를 최신부터** 쉼표로 이어 한 줄로 출력합니다(지금과 같은 모양).\n'
     '- `recent:세션번호` 도 세션처럼 **30분 안에** 만료되어야 합니다(남겨 두면 끝없이 쌓입니다).\n'
     '- `login`·`cart`·`add` 의 출력은 그대로입니다. 이미 있는 옛 세션은 신경 쓰지 않습니다(채점은 새로 로그인해서 봅니다).\n'
     f'- 지금 상태: `redis-cli -p 6441 strlen session:$(cat /srv/lab/minsu.sid)`',
     '리스트 키에 앞으로 넣기는 `LPUSH 키 값`, 앞에서부터 10개는 `LRANGE 키 0 9`(한 줄에 하나라 `paste -sd, -` 로 잇습니다), 만료는 `EXPIRE 키 1800` 입니다. '
     '목록이 끝없이 길어지지 않게 `LTRIM 키 0 99` 처럼 잘라 두면 더 좋습니다. 세션 값의 모양이 `이름|장바구니` 로 바뀌니 `load` 가 값을 나누는 부분도 함께 고칩니다.',
     f"cat > /srv/lab/server.sh <<'EOF'\n#!/bin/sh\nR=\"{RA}\"\n"
     "get() { $R get \"session:$1\"; }\nput() { $R set \"session:$1\" \"$2\" ex 1800 > /dev/null; }\n"
     "load() { v=$(get \"$1\"); [ -n \"$v\" ] || { echo \"로그인이 필요합니다\"; exit 1; }; u=${v%%|*}; c=${v#*|}; }\n"
     "case $1 in\n  login)  sid=s$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); put $sid \"$2|\"; echo $sid ;;\n"
     "  cart)   load \"$2\"; echo \"$u: $c\" ;;\n  add)    load \"$2\"; put \"$2\" \"$u|${c:+$c,}$3\"; echo ok ;;\n"
     "  view)   load \"$2\"; $R lpush \"recent:$2\" \"$3\" > /dev/null; $R ltrim \"recent:$2\" 0 99 > /dev/null; $R expire \"recent:$2\" 1800 > /dev/null; echo ok ;;\n"
     "  recent) load \"$2\"; $R lrange \"recent:$2\" 0 9 | paste -sd, - ;;\nesac\nEOF\n"
     "s=$(sh /srv/lab/server.sh login jia); for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sh /srv/lab/server.sh view $s item-$i > /dev/null; done\n"
     f"sh /srv/lab/server.sh recent $s; {RA} strlen session:$s\n\n"
     "# 요청마다 읽는 값은 작게 둔다. 세션 5KB × 서버당 초당 500건이면 서버 한 대가 2.5MB/s 를 쓰고, 1Gbps 저장소는 서버 50대쯤에서 막힌다. "
     "가끔만 쓰는 큰 데이터는 따로 된 키로 빼서 그 화면에서만 읽는다",
     S4,
     [chk('최근 본 상품 60개를 본 뒤에도 세션 값이 작고, 장바구니가 맞다',
          G4 + '[ "$(redis-cli -p 6441 strlen session:$s)" -le 200 ] && sh server.sh cart $s | grep -qx "lee[0-9]*: pen,cup"'),
      chk('recent 는 최근 10개를 최신부터 보여 주고, 따로 된 키는 30분 안에 만료된다',
          G4 + 'o=$(sh server.sh recent $s); [ "$(echo "$o" | tr , "\\n" | wc -l)" = 10 ] && [ "$(echo "$o" | cut -d, -f1 | cut -d- -f1)" = g60 ] && '
          '[ "$(echo "$o" | cut -d, -f10 | cut -d- -f1)" = g51 ] && t=$(redis-cli -p 6441 ttl recent:$s) && [ "$t" -gt 0 ] && [ "$t" -le 1800 ]')])

# ---------- 5 서버 안에 남는 상태 찾기
# 처리기 다섯 개는 실행마다 '서버 안에 상태를 두는 구현' 과 '공유 저장소를 쓰거나 상태가 없는 구현' 가운데 하나로 만든다. config.sh 는 늘 읽기만 한다
H5 = {
    'cart': ('d=/var/lib/app/carts; mkdir -p $d; echo "$2" >> $d/$1   # 장바구니에 담기',
             'redis-cli -h store.internal rpush "cart:$1" "$2" > /dev/null   # 장바구니에 담기'),
    'ratelimit': ('f=/tmp/rate_$1_$(date +%M); n=$(( $(cat $f 2>/dev/null || echo 0) + 1 )); echo $n > $f; [ $n -le 100 ]   # 분당 100건',
                  'n=$(redis-cli -h store.internal incr "rate:$1:$(date +%M)"); redis-cli -h store.internal expire "rate:$1:$(date +%M)" 60 > /dev/null; [ $n -le 100 ]   # 분당 100건'),
    'upload': ('cp "$2" /srv/app/uploads/$1.jpg   # 프로필 사진 올리기',
               'curl -sf -T "$2" "https://storage.example.com/avatars/$1.jpg"   # 프로필 사진 올리기'),
    'login': ('echo "$1 $(date +%s)" >> /var/run/app/sessions.txt   # 로그인 상태 기록',
              'redis-cli -h store.internal set "session:$1" "$(date +%s)" ex 1800 > /dev/null   # 로그인 상태 기록'),
    'coupon': ('grep -qx "$1" /var/lib/app/used_coupons || { echo "$1" >> /var/lib/app/used_coupons; echo ok; }   # 쿠폰 한 번만 쓰기',
               'redis-cli -h store.internal sadd used_coupons "$1" | grep -qx 1 && echo ok   # 쿠폰 한 번만 쓰기'),
}
GEN5 = 'mkdir -p /srv/app/handlers; : > /var/tmp/.lab_local\n'
for name, (loc, sh_) in H5.items():
    GEN5 += (f'if [ $(( {RND} % 2 )) = 0 ]; then {put("/srv/app/handlers/" + name + ".sh", "#!/bin/sh\n" + loc + "\n")}; echo {name}.sh >> /var/tmp/.lab_local; '
             f'else {put("/srv/app/handlers/" + name + ".sh", "#!/bin/sh\n" + sh_ + "\n")}; fi\n')
GEN5 += put('/srv/app/handlers/config.sh', '#!/bin/sh\n# 설정 읽기(배포 때 이미지에 함께 들어가고 실행 중에는 바뀌지 않는다)\nawk -F= -v k="$1" \'$1==k {print $2}\' /etc/app/config.ini\n') + '\n'
GEN5 += 'sort -o /var/tmp/.lab_local /var/tmp/.lab_local\n[ -s /var/tmp/.lab_local ] || { ' + put('/srv/app/handlers/cart.sh', '#!/bin/sh\n' + H5['cart'][0] + '\n') + '; echo cart.sh > /var/tmp/.lab_local; }\n'
S5 = setup((), GEN5, ports=())
b.nt('서버를 2대에서 8대로 늘리기 전에: 서버 안에 상태를 두는 처리기 찾기',
     '앱 서버를 2대에서 8대로 늘리려 합니다. 요청은 매번 아무 서버로나 갑니다. 그 전에 **서버 안(로컬 디스크·메모리)에 상태를 남기는** 처리기를 찾아, 공유 저장소로 옮길 목록을 만들려 합니다.\n\n'
     '`/srv/app/handlers/` 의 처리기 스크립트를 읽고, **실행 중에 서버 로컬에 상태를 쓰는** 처리기의 파일 이름을 이름순으로 한 줄에 하나씩 `/tmp/local_state.txt` 에 쓰세요(예: `cart.sh`).\n\n'
     '- `store.internal` 은 모든 서버가 함께 쓰는 Redis, `storage.example.com` 은 공유 객체 저장소입니다. 둘에 쓰는 것은 서버 밖 상태입니다.\n'
     '- 배포 때 함께 들어가 실행 중에 바뀌지 않는 파일을 **읽기만** 하는 것은 서버를 늘려도 문제가 없습니다.\n'
     '- 이 실습의 처리기는 실행하지 않고 읽기만 합니다.',
     '`grep -n "" /srv/app/handlers/*.sh` 로 모두 펼쳐 보고, 각 줄이 어디에 **쓰는지**(`>`, `>>`, `cp`, `echo ... >`)와 어디서 **읽기만** 하는지 나눠 보세요. '
     '`/tmp`, `/var/lib`, `/var/run`, `/srv/app/...` 은 모두 그 서버의 로컬 디스크입니다.',
     "cd /srv/app/handlers\ngrep -n '' *.sh\n"
     "# 로컬에 쓰는 처리기만 고른다(공유 Redis·객체 저장소에 쓰는 것과 읽기만 하는 config.sh 는 뺀다)\n"
     "grep -lE '/tmp/|/var/lib/|/var/run/|/srv/app/' *.sh | sort > /tmp/local_state.txt\ncat /tmp/local_state.txt\n\n"
     "# 로컬 장바구니·로그인 기록은 다른 서버로 간 요청에서 보이지 않고, 로컬 카운터는 서버 수만큼 한도가 느슨해지고, 로컬 쿠폰 기록은 서버마다 한 번씩 쓰게 한다. "
     "읽기만 하는 배포 파일은 모든 서버에 같으니 괜찮다",
     S5,
     [chk('서버 로컬에 상태를 쓰는 처리기 목록이 맞다', '[ -s /tmp/local_state.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/local_state.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_local)" ]')])

# ---------- 퀴즈
b.choice('두 곳에 쓰기를 시작하고 A 를 언제 걷어 낼까',
         '1번처럼 서버 6대 가운데 5대에 "두 곳에 쓰고 B 부터 읽기" 를 배포했고, 1대는 장애 대응으로 아직 옛 방식(A 에만 쓰기)입니다. 세션 최대 수명은 30분입니다. '
         '2번처럼 A 에만 있는 세션을 B 로 옮기지는 않고, 기다려서 정리하려 합니다. A 를 걷어 내도 되는 때는 언제일까요?',
         '아직 A 에만 쓰는 서버가 있으면, 그 서버가 만든 세션은 어디에 있을지 생각해 보세요.',
         ['남은 1대까지 새 방식으로 바꾼 뒤부터 30분이 지났을 때',
          '5대에 배포한 시각부터 30분이 지났으면 바로 걷어 낸다',
          'B 의 키 개수가 A 의 키 개수와 같아지는 순간 걷어 낸다',
          'B 에 새 세션이 들어오기 시작했으면 기다리지 않고 걷어 낸다'], 0,
         '옛 방식 서버가 한 대라도 있으면 그 서버에서 로그인한 세션은 A 에만 생기므로, 기다리는 시간은 **모든 서버가 두 곳에 쓰게 된 뒤부터** 셉니다. '
         '5대 배포 시각부터 세면 마지막 서버가 만든 세션이 A 에만 남아 로그아웃됩니다. 키 개수는 만료·세션이 아닌 키 때문에 같아지지 않을 수 있고 같아져도 같은 키라는 보장이 없으며, '
         'B 에 새 세션이 들어온다는 것은 A 에만 있는 세션이 없어졌다는 뜻이 아닙니다.')

b.fill('B 에 이미 있으면 덮지 않고 넣기',
       '2번 실습처럼 A 의 세션을 남은 수명(밀리초) 그대로 B 에 넣되, B 에 같은 키가 이미 있으면 넣지 않으려 합니다. 빈칸을 고르세요.',
       '"없을 때만" 을 뜻하는 SET 의 선택지입니다.',
       'redis-cli -p 6442 set "$k" "$v" px "$t" {0}',
       ['NX', 'XX', 'KEEPTTL', 'GET'], [0],
       '`NX` 는 키가 없을 때만 넣어 B 의 더 새 값을 지킵니다. `XX` 는 반대로 있을 때만 넣어 A 에만 있는 세션은 하나도 옮기지 못합니다. '
       '`KEEPTTL` 은 덮어쓸 때 원래 키의 수명을 유지하는 선택지라 여기서는 덮어쓰기를 막지 못하고, `GET` 은 옛 값을 돌려받는 선택지로 Redis 6.2 부터 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 읽을 때는 새 저장소($B)를 먼저 보고 없으면 옛 저장소에서 읽는다. 쓸 때는 두 곳에 모두 쓴다
```edit /srv/lab/server.sh
 B="redis-cli -p 6442"   # 새 세션 저장소
-get() { $A get "session:$1"; }
-put() { $A set "session:$1" "$2" ex 1800 > /dev/null; }
+get() { v=$($B get "session:$1"); [ -n "$v" ] || v=$($A get "session:$1"); echo "$v"; }
+put() { $A set "session:$1" "$2" ex 1800 > /dev/null; $B set "session:$1" "$2" ex 1800 > /dev/null; }
 case $1 in
```

cd /srv/lab && grep -n '^get\\|^put' server.sh
cd /srv/lab && sid=$(sh server.sh login minsu); sh server.sh add $sid apple; redis-cli -p 6442 get session:$sid; sh server.sh cart $sid

# 저장소 이전은 '새 곳에도 쓰기 → 새 곳부터 읽기 → 옛 곳에만 있는 것이 사라질 때까지(세션 최대 수명) 기다리거나 옮기기 → 옛 곳 걷어 내기' 순서다. 한 대에서 확인한 뒤 나머지 서버에 넓히고, 모든 서버가 두 곳에 쓰게 된 뒤부터 기다리는 시간을 센다''',
    3: '''# 서버마다 자기 폴더에 두던 캐시를 함께 쓰는 Redis 로 바꾼다. 60초 만료는 그대로다
```edit /srv/lab/server.sh
 # 앱 서버(흉내). 사용: sh server.sh 서버이름 상품번호  -> 가격
-# 서버마다 자기 메모리(여기서는 자기 폴더 /srv/lab/cache/서버이름)에 60초 동안 캐시한다
+# 서버들이 함께 쓰는 Redis(price:상품번호)에 60초 동안 캐시한다
-d=/srv/lab/cache/$1; mkdir -p "$d"; f=$d/$2; now=$(date +%s)
-if [ -f "$f" ] && [ $(( now - $(stat -c %Y "$f") )) -lt 60 ]; then cat "$f"; exit 0; fi
+R="redis-cli -p 6443"
+p=$($R get "price:$2")
+if [ -n "$p" ]; then echo "$p"; exit 0; fi
 p=$(sh /srv/lab/db.sh "$2") || exit 1
-echo "$p" > "$f"; echo "$p"
+$R set "price:$2" "$p" ex 60 > /dev/null
+echo "$p"
```

for i in $(seq 12); do sh /srv/lab/lb.sh p1; done; grep -c '^p1$' /srv/lab/db/reads.log

# 서버마다 캐시를 따로 두면 DB 읽기가 '상품 수 × 서버 수 ÷ 유지 시간' 으로 서버 수에 비례해 는다. 공유 캐시 한 겹을 두면 서버 수와 상관없이 상품마다 유지 시간에 한 번만 읽는다. 대가는 공유 캐시 왕복 한 번과, 공유 캐시가 멈췄을 때의 대비다''',
    4: '''# 세션에서 최근 본 상품 칸을 빼고, recent:세션 이라는 별도의 목록에 둔다. 앞에 넣고(LPUSH), 100개만 남기고(LTRIM), 세션과 같은 만료를 건다
```edit /srv/lab/server.sh
-# 세션 session:세션번호 = "이름|장바구니|최근본상품(최신이 앞)" , 30분 만료. 요청마다 세션 값을 통째로 읽는다
+# 세션 session:세션번호 = "이름|장바구니", 최근 본 상품은 recent:세션번호 목록(최신이 앞). 둘 다 30분 만료
 R="redis-cli -p 6441"
 get() { $R get "session:$1"; }
 put() { $R set "session:$1" "$2" ex 1800 > /dev/null; }
-load() { v=$(get "$1"); [ -n "$v" ] || { echo "로그인이 필요합니다"; exit 1; }; u=${v%%|*}; rest=${v#*|}; c=${rest%%|*}; r=${rest#*|}; }
+load() { v=$(get "$1"); [ -n "$v" ] || { echo "로그인이 필요합니다"; exit 1; }; u=${v%%|*}; c=${v#*|}; }
 case $1 in
-  login)  sid=s$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); put $sid "$2||"; echo $sid ;;
+  login)  sid=s$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); put $sid "$2|"; echo $sid ;;
   cart)   load "$2"; echo "$u: $c" ;;
-  add)    load "$2"; put "$2" "$u|${c:+$c,}$3|$r"; echo ok ;;
-  view)   load "$2"; put "$2" "$u|$c|$3${r:+,$r}"; echo ok ;;
-  recent) load "$2"; echo "$r" | cut -d, -f1-10 ;;
+  add)    load "$2"; put "$2" "$u|${c:+$c,}$3"; echo ok ;;
+  view)   load "$2"; $R lpush "recent:$2" "$3" > /dev/null; $R ltrim "recent:$2" 0 99 > /dev/null; $R expire "recent:$2" 1800 > /dev/null; echo ok ;;
+  recent) load "$2"; $R lrange "recent:$2" 0 9 | paste -sd, - ;;
 esac
```

s=$(sh /srv/lab/server.sh login jia); for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sh /srv/lab/server.sh view $s item-$i > /dev/null; done; sh /srv/lab/server.sh recent $s; redis-cli -p 6441 strlen session:$s

# 요청마다 읽는 값은 작게 둔다. 세션 5KB × 서버당 초당 500건이면 서버 한 대가 2.5MB/s 를 쓰고, 1Gbps 저장소는 서버 50대쯤에서 막힌다. 가끔만 쓰는 큰 데이터는 따로 된 키로 빼서 그 화면에서만 읽는다'''
})

if __name__ == '__main__':
    preview(b)
