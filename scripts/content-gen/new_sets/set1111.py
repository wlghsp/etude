import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1111: 시스템 설계 단원 96(장애 감지와 주 서버 전환) 실습 3 — 919 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 96 은 실습 23%(918·919 의 6문제).
# 샌드박스 linux-db(etude-linux + MariaDB, redis 6.0, haproxy 2.4, socat). 진짜 Redis 셋(6481~6483)과 HAProxy(쓰기 6400, 읽기 6401)로 한다.
# 비교한 세트: 918(1초 판정·옛 주인이 돌아옴·WAIT), 919(전환 스크립트가 늘 같은 복제본·옛 주인 붙이기·되풀이 전환), 916·917(퀴즈), 1054(Redis 복제),
#   968(DB, Sentinel 개념), 1071(HAProxy 요청 한도). 겹치지 않게: HAProxy 가 role:master 만 쓰기로 고르게, 읽기는 복제본에만,
#   점검 주기·판정 횟수로 감지 시간 맞추기, 소켓으로 서버 하나만 빼기, 계획된 전환에서 쓰기 잃지 않기, 지금 주인 찾는 스크립트만 다룬다.
# 이 이미지에는 redis-sentinel 이 없다. 학습자는 root. 정답은 /srv/.lab* (위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"
PORTS = (6481, 6482, 6483)

COMMON = r'''pkill -x haproxy 2>/dev/null; pkill -f '^sh /srv/lab/writer.sh' 2>/dev/null
for p in 6481 6482 6483; do redis-cli -p $p shutdown nosave >/dev/null 2>&1; done; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/haproxy /srv/lab
for p in 6481 6482 6483; do redis-server --port $p --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; done
for p in 6481 6482 6483; do i=0; while ! redis-cli -p $p ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; done
# topo 주인포트: 그 포트를 주인으로, 나머지를 복제본으로
topo() { redis-cli -p $1 replicaof no one >/dev/null; for p in 6481 6482 6483; do [ $p = $1 ] || redis-cli -p $p replicaof 127.0.0.1 $1 >/dev/null; done
  for p in 6481 6482 6483; do [ $p = $1 ] && continue; i=0; while ! redis-cli -p $p info replication | grep -q 'master_link_status:up' && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; done; }
'''

def setup(body, cfg=None, post=''):
    s = put('/srv/.lab_c.sh', COMMON + body)
    s += '; sh /srv/.lab_c.sh; rc=$?; rm -f /srv/.lab_c.sh'
    if cfg:
        s += '; ' + put(C, cfg) + f'; haproxy -D -f {C} -p /run/haproxy.pid; sleep 2.5'
    return s + ('; ' + post if post else '') + '; exit $rc'

GLOBAL = f"""global
    stats socket {SOCK} mode 600 level admin
defaults
    mode tcp
    timeout connect 1s
    timeout client 30s
    timeout server 30s
    timeout check 1s
"""
ROLECHECK = """    option tcp-check
    tcp-check connect
    tcp-check send PING\\r\\n
    tcp-check expect string +PONG
    tcp-check send info\\ replication\\r\\n
    tcp-check expect string role:{role}
    tcp-check send QUIT\\r\\n
    tcp-check expect string +OK
"""
def servers(extra='check inter 1s fall 2 rise 1'):
    return ''.join(f"    server r{i+1} 127.0.0.1:{p} {extra}\n" for i, p in enumerate(PORTS))

CFG_WRITE_BAD = GLOBAL + "frontend redis_write\n    bind 127.0.0.1:6400\n    default_backend redis_write\nbackend redis_write\n    balance first\n" + servers()
CFG_FULL = (GLOBAL + "frontend redis_write\n    bind 127.0.0.1:6400\n    default_backend redis_write\nbackend redis_write\n    balance first\n" + ROLECHECK.format(role='master') + servers()
            + "frontend redis_read\n    bind 127.0.0.1:6401\n    default_backend redis_read\nbackend redis_read\n    balance roundrobin\n" + ROLECHECK.format(role='slave') + servers())
CFG_READ_BAD = (GLOBAL + "frontend redis_write\n    bind 127.0.0.1:6400\n    default_backend redis_write\nbackend redis_write\n    balance first\n" + ROLECHECK.format(role='master') + servers()
                + "frontend redis_read\n    bind 127.0.0.1:6401\n    default_backend redis_read\nbackend redis_read\n    balance roundrobin\n" + servers())
CFG_FLAP = (GLOBAL + "frontend redis_write\n    bind 127.0.0.1:6400\n    default_backend redis_write\nbackend redis_write\n    balance first\n" + ROLECHECK.format(role='master')
            + servers('check inter 5s fall 4 rise 1'))

RELOAD = f"haproxy -c -q -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
def SHOW(be):
    return f'echo "show servers state {be}" | socat stdio {SOCK}'

def wr(port):
    return f'redis-cli -p {port}'

b = SetBuilder(1111, '주 서버 전환 실습 3: HAProxy 가 주인만 골라 쓰기, 읽기는 복제본에만, 감지 시간 맞추기, 서버 하나만 빼기, 쓰기 잃지 않는 계획 전환, 지금 주인 찾기',
               '진짜 Redis 셋과 HAProxy 로 주 서버가 바뀌어도 앱이 알아서 따라가게 만듭니다. HAProxy 점검으로 지금 주인에게만 쓰기를 보내고, 읽기는 복제본에만 나누고, '
               '점검 주기·판정 횟수로 장애 감지 시간을 정하고, 점검 작업할 서버 하나를 소켓으로 빼고, 계획된 전환에서 쓰기를 잃지 않고, 지금 주인을 찾는 스크립트를 씁니다.',
               'linux-db', '시스템 설계', 96, 0, '🔀',
               [{"title": "HAProxy 2.4: tcp-check", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-tcp-check%20expect"},
                {"title": "HAProxy Runtime API", "url": "https://docs.haproxy.org/2.4/management.html#9.3"},
                {"title": "Redis replication", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/replication/"},
                {"title": "Redis CLIENT PAUSE", "url": "https://redis.io/docs/latest/commands/client-pause/"}], 1111)
b.use_case = 'Redis·DB 주 서버가 바뀔 때 앱 설정을 고치지 않고 프록시가 알아서 따라가게 하고, 계획된 전환을 쓰기 손실 없이 하는 절차를 익혀요.'

b.nt('HAProxy 가 지금 주인에게만 쓰기를 보내게',
     f'앱은 HAProxy `127.0.0.1:6400` 으로 Redis 에 씁니다. `{C}` 의 redis_write 백엔드는 포트가 열렸는지만 보고 목록의 첫 서버(r1, 6481)로 보냅니다. 그런데 지난 장애 때 6482 가 새 주인이 됐고, r1 은 복제본으로 돌아와 지금 쓰기가 모두 `READONLY` 오류입니다.\n\n'
     '점검을 고쳐 **복제 역할이 master 인 서버에만** 쓰기가 가게 하고 HAProxy 를 다시 읽히세요. 채점은 주인을 다른 서버로 한 번 더 바꾼 뒤에도 6400 으로 쓰기가 되는지 봅니다.',
     '`option tcp-check` 로 점검을 직접 짭니다. `tcp-check send info\\ replication\\r\\n` 을 보내고 `tcp-check expect string role:master` 를 기대하면 복제본은 점검에 실패해 빠집니다(PING·QUIT 도 보내 두면 깔끔합니다). 다시 읽기는 `haproxy -c -f 설정` 으로 검사한 뒤 `haproxy -D -f 설정 -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)` 로 새 프로세스를 띄웁니다.',
     f"redis-cli -p 6400 set probe 1    # READONLY\ncd /srv/haproxy\ncat > /tmp/rc.txt <<'EOF'\n" + ROLECHECK.format(role='master') + "EOF\n"
     f"sed -i '/^    balance first/r /tmp/rc.txt' {C}\ncat {C}\n{RELOAD}\nsleep 3\nredis-cli -p 6400 set probe 1\n"
     f"echo 'show servers state redis_write' | socat stdio {SOCK}\n\n"
     "# 포트만 보는 점검은 '살아 있음' 만 알고 '주인인지' 는 모른다. 전환이 있는 DB·Redis 앞 프록시는 역할까지 점검한다\n"
     "# Sentinel·Patroni 를 쓰면 HAProxy 가 그들의 API(또는 역할 점검)로 주인을 따라가게 하는 구성이 흔하다",
     setup("topo 6482\n", CFG_WRITE_BAD),
     [chk('지금 6400 으로 쓰기가 된다', f't=$(date +%N); [ "$({wr(6400)} set w1 $t 2>&1)" = OK ]'),
      chk('주인이 바뀌어도 몇 초 안에 새 주인으로 따라간다',
          f'{wr(6483)} replicaof no one >/dev/null; {wr(6481)} replicaof 127.0.0.1 6483 >/dev/null; {wr(6482)} replicaof 127.0.0.1 6483 >/dev/null; '
          f't=$(date +%N); i=0; while [ "$({wr(6400)} set w2 $t 2>&1)" != OK ] && [ $i -lt 8 ]; do sleep 1; i=$((i+1)); done; [ "$({wr(6483)} get w2)" = "$t" ]')])

b.nt('읽기는 복제본에만 나눠 보내기',
     f'읽기 전용 포트 `127.0.0.1:6401`(redis_read 백엔드)은 점검이 없어 주인(6481)에게도 읽기를 보냅니다. 주인의 부하를 줄이려고 읽기는 **복제본에만** 번갈아 보내려 합니다. `{C}` 의 redis_read 를 고쳐 다시 읽히세요. 쓰기 백엔드는 그대로 둡니다.',
     '쓰기 백엔드의 점검과 같은 꼴로 `tcp-check expect string role:slave` 를 쓰면 복제본만 남습니다. Redis 의 INFO 에는 복제본 역할이 `role:slave` 로 나옵니다.',
     f"cd /srv/haproxy\ncat > /tmp/rc.txt <<'EOF'\n" + ROLECHECK.format(role='slave') + "EOF\n"
     f"sed -i '/^    balance roundrobin/r /tmp/rc.txt' {C}\n{RELOAD}\nsleep 5\n"
     "for i in 1 2 3 4; do redis-cli -p 6401 config get port | tail -1; done\n\n"
     "# 복제본은 주인보다 조금 늦다. 방금 쓴 값을 바로 읽어야 하는 화면은 주인에서 읽는다(쓰고 나서 읽기 일관성)\n"
     "# 복제본이 모두 빠지면 읽기 포트도 막힌다. backup 서버로 주인을 두는 방법도 있다",
     setup("topo 6481\n", CFG_READ_BAD),
     [chk('6401 로 들어온 읽기가 복제본 둘에만 번갈아 간다',
          f'k=0; while :; do r=$(for i in 1 2 3 4 5 6; do {wr(6401)} config get port 2>/dev/null | tail -1; done | sort -u | tr "\\n" " "); [ "$r" = "6482 6483 " ] && break; k=$((k+1)); [ $k -ge 8 ] && break; sleep 1; done; [ "$r" = "6482 6483 " ]'),
      chk('주인이 바뀌면 읽기도 새 복제본들로 따라간다',
          f'{wr(6482)} replicaof no one >/dev/null; {wr(6481)} replicaof 127.0.0.1 6482 >/dev/null; {wr(6483)} replicaof 127.0.0.1 6482 >/dev/null; '
          f'k=0; while :; do sleep 1; r=$(for i in 1 2 3 4 5 6; do {wr(6401)} config get port 2>/dev/null | tail -1; done | sort -u | tr "\\n" " "); [ "$r" = "6481 6483 " ] && break; k=$((k+1)); [ $k -ge 8 ] && break; done; '
          f'{wr(6481)} replicaof no one >/dev/null; {wr(6482)} replicaof 127.0.0.1 6481 >/dev/null; {wr(6483)} replicaof 127.0.0.1 6481 >/dev/null; sleep 6; [ "$r" = "6481 6483 " ]')])

b.nt('장애 감지 시간을 점검 주기와 판정 횟수로 맞추기',
     f'`{C}` 의 쓰기 서버들은 `check inter 5s fall 4 rise 1` 입니다. 주인이 죽어도 HAProxy 가 알아채기까지 20초 가까이 걸리고, 반대로 한 번만 성공해도 바로 다시 넣어 깜빡이는 서버가 들락날락합니다. 아래를 모두 만족하게 세 서버 줄(`server ... check ...`)의 값을 바꿔 다시 읽히세요(default-server 로 옮기지 말고 각 줄에 적습니다).\n\n'
     '- 죽은 뒤 빠지기까지(점검 주기 × 실패 횟수) **3초 이하**\n- 한 번 실패로는 빼지 않는다(실패 횟수 2 이상)\n- 돌아와도 **연속 2번** 이상 성공해야 다시 넣는다',
     '다시 읽기는 `haproxy -D -f 설정 -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)`(pid 파일을 새 프로세스로 갱신). `inter` 는 점검 주기, `fall` 은 연속 실패 몇 번에 빼는지, `rise` 는 연속 성공 몇 번에 넣는지입니다. 예: `inter 1s fall 3 rise 2` 는 약 3초 만에 빠집니다.',
     f"sed -i 's/check inter 5s fall 4 rise 1/check inter 1s fall 3 rise 2/' {C}\ngrep server {C}\n{RELOAD}\n"
     f"redis-cli -p 6481 debug sleep 5 & sleep 4; echo 'show servers state redis_write' | socat stdio {SOCK} | awk '{{print $4, $6}}'    # r1 이 빠졌다(2=UP, 0=DOWN)\nwait\n\n"
     "# 너무 짧게 잡으면 잠깐의 느려짐(GC, 디스크)에도 전환된다(916 의 1초 판정). 실제 감지 시간은 점검 시간 초과(timeout check)까지 더해 본다\n"
     "# rise 를 2 이상 두면 죽었다 살았다 하는 서버가 곧바로 다시 트래픽을 받지 않는다",
     setup("topo 6481\n", CFG_FLAP, post="cat /run/haproxy.pid > /srv/.lab_pid"),
     [chk('세 서버 모두 조건을 만족한다',
          f'n=$(grep -c "^ *server r[123] " {C}); [ "$n" = 3 ] && grep "^ *server r[123] " {C} | awk \'{{inter=""; fall=""; rise=""; c=0; for (i=1;i<=NF;i++) {{ if ($i=="check") c=1; if ($i=="inter") inter=$(i+1); if ($i=="fall") fall=$(i+1); if ($i=="rise") rise=$(i+1) }} '
          f'ms=inter; if (ms ~ /ms$/) {{ sub(/ms$/, "", ms); ms+=0 }} else if (ms ~ /s$/) {{ sub(/s$/, "", ms); ms*=1000 }} else ms+=0; if (!(c && fall>=2 && rise>=2 && ms*fall<=3000 && ms>0)) bad=1 }} END {{ exit bad }}\''),
      chk('설정이 올바르고 다시 읽혔다', f'haproxy -c -q -f {C} && [ -s /run/haproxy.pid ] && [ "$(cat /run/haproxy.pid)" != "$(cat /srv/.lab_pid)" ] && kill -0 $(cat /run/haproxy.pid) 2>/dev/null')])

b.nt('점검할 복제본 하나만 HAProxy 에서 빼기',
     f'복제본 r2(6482)의 디스크를 점검하려고 합니다. 다시 시작하거나 설정 파일을 고치지 말고, HAProxy 관리 소켓(`{SOCK}`)으로 **읽기 백엔드에서 r2 만 점검(maint) 상태로** 빼세요. r3 는 계속 읽기를 받아야 하고, HAProxy 프로세스는 그대로여야 합니다.',
     f'`echo "disable server 백엔드/서버" | socat stdio {SOCK}` 이 서버를 maint 로 돌립니다(다시 넣기는 `enable server`). 상태는 `echo "show servers state redis_read" | socat stdio {SOCK}` 로 봅니다.',
     f"echo 'show servers state redis_read' | socat stdio {SOCK}\necho 'disable server redis_read/r2' | socat stdio {SOCK}\necho 'show servers state redis_read' | socat stdio {SOCK}\n"
     "for i in 1 2 3; do redis-cli -p 6401 config get port | tail -1; done    # 6483 만\n\n"
     "# 설정을 고쳐 다시 읽는 것보다 빠르고, 다시 읽으면 상태가 원래대로 돌아오므로 점검이 끝나면 enable server 로 되돌린다\n"
     "# 'set server 백엔드/서버 state drain' 은 새 연결만 막고 기존 연결은 끝날 때까지 둔다",
     setup("topo 6481\n", CFG_FULL, post="cat /run/haproxy.pid > /srv/.lab_pid"),
     [chk('읽기 백엔드에서 r2 만 maint 다',
          f'{SHOW("redis_read")} 2>/dev/null | awk \'$4=="r2" {{a=$7}} $4=="r3" {{b=$7}} END {{ exit !(a%2==1 && b%2==0) }}\''),
      chk('읽기는 r3 로만 가고 HAProxy 는 그대로다',
          f'[ "$(cat /run/haproxy.pid)" = "$(cat /srv/.lab_pid)" ] && [ "$(for i in 1 2 3 4; do {wr(6401)} config get port 2>/dev/null | tail -1; done | sort -u)" = 6483 ]')])

WRITER = r'''#!/bin/sh
# 6400 으로 계속 INCR 하고, 성공한 결과만 /srv/lab/acked.log 에 남긴다
: > /srv/lab/acked.log
while :; do r=$(redis-cli -p 6400 incr orders:seq 2>/dev/null); case $r in ''|*[!0-9]*) ;; *) echo $r >> /srv/lab/acked.log;; esac; sleep 0.02; done
'''
b.nt('계획된 전환에서 쓰기를 하나도 잃지 않기',
     '주인 r1(6481)이 있는 서버를 점검하려고, 주인을 **6482** 로 넘기려 합니다(Redis 6.0). 앱(`/srv/lab/writer.sh`)은 HAProxy 6400 으로 계속 `INCR orders:seq` 하고, 성공한 값을 `/srv/lab/acked.log` 에 남깁니다(HAProxy 는 role:master 를 점검합니다).\n\n'
     '6482 를 새 주인으로, 6481·6483 을 그 복제본으로 바꾸세요. **앱이 성공했다고 받은 INCR 은 하나도 사라지면 안 됩니다**(새 주인의 값이 acked.log 의 가장 큰 값보다 작으면 안 됨). 앱은 멈추지 마세요.',
     '복제는 비동기라 그냥 넘기면 마지막 몇 개가 6482 에 아직 없을 수 있습니다. 순서: 옛 주인이 쓰기를 거절하게 만든다(`CONFIG SET min-replicas-to-write 3` 이면 복제본이 둘뿐이라 쓰기가 `NOREPLICAS` 오류가 됨) → 6482 의 `slave_repl_offset` 이 옛 주인의 `master_repl_offset` 과 같아질 때까지 기다림 → 6482 `REPLICAOF NO ONE` → 나머지 `REPLICAOF 127.0.0.1 6482` → 옛 주인의 설정을 0 으로 되돌림. (Redis 6.0 의 `CLIENT PAUSE` 는 INFO 같은 명령까지 멈추고, 멈춘 사이 들어온 쓰기가 풀리자마자 옛 주인에서 처리될 수 있어 여기서는 맞지 않습니다.)',
     "redis-cli -p 6481 config set min-replicas-to-write 3    # 이제 6481 은 쓰기를 거절한다(앱은 오류를 받고 다시 시도)\n"
     "off() { redis-cli -p $1 info replication | tr -d '\\r' | sed -n \"s/^$2://p\"; }\n"
     "until [ \"$(off 6481 master_repl_offset)\" = \"$(off 6482 slave_repl_offset)\" ]; do sleep 0.05; done\n"
     "redis-cli -p 6482 replicaof no one\nredis-cli -p 6481 replicaof 127.0.0.1 6482\nredis-cli -p 6483 replicaof 127.0.0.1 6482\nredis-cli -p 6481 config set min-replicas-to-write 0\nsleep 3\n"
     "redis-cli -p 6482 get orders:seq; sort -n /srv/lab/acked.log | tail -1\n\n"
     "# 거절된 몇 초 동안 앱은 오류를 받고 다시 시도한다. 성공이라고 받은 쓰기는 모두 6482 에 있으므로 손실이 0 이다\n"
     "# Redis 6.2 이상은 FAILOVER 명령이 '쓰기 멈춤 → 따라잡기 대기 → 승격' 을 자동으로 한다",
     setup("topo 6481\n" + put('/srv/lab/writer.sh', WRITER) + "\nchmod +x /srv/lab/writer.sh\n", CFG_FULL, post="(setsid sh /srv/lab/writer.sh >/dev/null 2>&1 &); sleep 1"),
     [chk('6482 가 주인이고 6481·6483 이 그 복제본이다',
          f'{wr(6482)} info replication | grep -q "^role:master" && for p in 6481 6483; do {wr("$p")} info replication | grep -q "^master_port:6482" && {wr("$p")} info replication | grep -q "master_link_status:up" || exit 1; done'),
      chk('앱이 성공으로 받은 쓰기를 하나도 잃지 않았고 앱은 계속 쓰고 있다',
          f'm=$(sort -n /srv/lab/acked.log | tail -1); [ -n "$m" ] && sleep 0.5 && v=$({wr(6482)} get orders:seq) && [ "$v" -ge "$m" ] && [ "$(sort -n /srv/lab/acked.log | uniq -d | wc -l)" = 0 ] && '
          'a=$(wc -l < /srv/lab/acked.log); i=0; while [ "$(wc -l < /srv/lab/acked.log)" -le "$a" ] && [ $i -lt 6 ]; do sleep 1; i=$((i+1)); done; [ "$(wc -l < /srv/lab/acked.log)" -gt "$a" ]')])

b.nt('지금 주인을 찾아 주는 스크립트',
     '프록시가 없는 배치 작업은 6481~6483 중 지금 주인을 스스로 찾아야 합니다. 세 노드에 물어 **지금 role 이 master 인 노드의 포트 하나**를 출력하는 `/srv/lab/find_master.sh` 를 쓰세요. 응답하지 않는 노드가 있어도(꺼져 있어도) 동작해야 합니다. 채점은 주인을 몇 번 바꾸고 노드 하나를 멈춰 가며 스크립트를 돌립니다.',
     '`redis-cli -p 포트 role` 의 첫 줄이 `master` 또는 `slave` 입니다. 꺼진 노드는 오류가 나므로 `2>/dev/null` 로 버리고 건너뜁니다. 오래 기다리지 않게 `timeout 1` 을 붙여도 좋습니다.',
     "cat > /srv/lab/find_master.sh <<'EOF'\n#!/bin/sh\nfor p in 6481 6482 6483; do\n  [ \"$(timeout 1 redis-cli -p $p role 2>/dev/null | head -1)\" = master ] && { echo $p; exit 0; }\ndone\nexit 1\nEOF\n"
     "chmod +x /srv/lab/find_master.sh\n/srv/lab/find_master.sh\n\n"
     "# 둘 이상이 master 라고 답하면(옛 주인이 돌아온 경우) 어느 쪽에도 쓰면 안 된다. 실제로는 Sentinel·DB 관리 도구에 주인을 묻는다\n"
     "# 찾은 주소를 오래 들고 있지 말고, 쓰기에서 READONLY 오류가 나면 다시 찾는다",
     setup("topo 6481\n"),
     [chk('주인을 바꿀 때마다 맞는 포트를 출력한다',
          'for m in 6482 6483 6481; do redis-cli -p $m replicaof no one >/dev/null; for p in 6481 6482 6483; do [ $p = $m ] || redis-cli -p $p replicaof 127.0.0.1 $m >/dev/null; done; '
          '[ "$(sh /srv/lab/find_master.sh 2>/dev/null)" = "$m" ] || exit 1; done'),
      chk('꺼진 노드가 있어도 주인을 찾는다',
          'redis-cli -p 6482 replicaof no one >/dev/null; redis-cli -p 6483 replicaof 127.0.0.1 6482 >/dev/null; redis-cli -p 6481 shutdown nosave >/dev/null 2>&1; sleep 0.3; '
          'o=$(sh /srv/lab/find_master.sh 2>/dev/null); redis-server --port 6481 --bind 127.0.0.1 --save "" --appendonly no --dir /tmp --daemonize yes >/dev/null; sleep 0.3; redis-cli -p 6481 replicaof 127.0.0.1 6482 >/dev/null; [ "$o" = 6482 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''redis-cli -p 6400 set probe 1    # READONLY

# 포트가 열렸는지만 보지 말고, Redis 에 말을 걸어 role:master 라고 답하는 서버만 정상으로 본다
```edit /srv/haproxy/haproxy.cfg
     balance first
+    option tcp-check
+    tcp-check connect
+    tcp-check send PING\\r\\n
+    tcp-check expect string +PONG
+    tcp-check send info\\ replication\\r\\n
+    tcp-check expect string role:master
+    tcp-check send QUIT\\r\\n
+    tcp-check expect string +OK
     server r1 127.0.0.1:6481 check inter 1s fall 2 rise 1
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 3
redis-cli -p 6400 set probe 1
echo 'show servers state redis_write' | socat stdio /run/haproxy.sock

# 포트만 보는 점검은 '살아 있음' 만 알고 '주인인지' 는 모른다. 전환이 있는 DB·Redis 앞 프록시는 역할까지 점검한다
# Sentinel·Patroni 를 쓰면 HAProxy 가 그들의 API(또는 역할 점검)로 주인을 따라가게 하는 구성이 흔하다''',
    2: '''# Redis 에 말을 걸어 role:slave 라고 답하는 서버만 읽기에 쓴다
```edit /srv/haproxy/haproxy.cfg
     balance roundrobin
+    option tcp-check
+    tcp-check connect
+    tcp-check send PING\\r\\n
+    tcp-check expect string +PONG
+    tcp-check send info\\ replication\\r\\n
+    tcp-check expect string role:slave
+    tcp-check send QUIT\\r\\n
+    tcp-check expect string +OK
     server r1 127.0.0.1:6481 check inter 1s fall 2 rise 1
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 5
for i in 1 2 3 4; do redis-cli -p 6401 config get port | tail -1; done

# 복제본은 주인보다 조금 늦다. 방금 쓴 값을 바로 읽어야 하는 화면은 주인에서 읽는다(쓰고 나서 읽기 일관성)
# 복제본이 모두 빠지면 읽기 포트도 막힌다. backup 서버로 주인을 두는 방법도 있다''',
    3: '''# 점검을 1초마다 하고 3번 연속 실패하면 뺀다. 다시 넣을 때는 2번 연속 성공해야 한다
```edit /srv/haproxy/haproxy.cfg
     tcp-check expect string +OK
-    server r1 127.0.0.1:6481 check inter 5s fall 4 rise 1
-    server r2 127.0.0.1:6482 check inter 5s fall 4 rise 1
-    server r3 127.0.0.1:6483 check inter 5s fall 4 rise 1
+    server r1 127.0.0.1:6481 check inter 1s fall 3 rise 2
+    server r2 127.0.0.1:6482 check inter 1s fall 3 rise 2
+    server r3 127.0.0.1:6483 check inter 1s fall 3 rise 2
```

grep server /srv/haproxy/haproxy.cfg
haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
redis-cli -p 6481 debug sleep 5 & sleep 4; echo 'show servers state redis_write' | socat stdio /run/haproxy.sock | awk '{print $4, $6}'    # r1 이 빠졌다(2=UP, 0=DOWN)
wait

# 너무 짧게 잡으면 잠깐의 느려짐(GC, 디스크)에도 전환된다(916 의 1초 판정). 실제 감지 시간은 점검 시간 초과(timeout check)까지 더해 본다
# rise 를 2 이상 두면 죽었다 살았다 하는 서버가 곧바로 다시 트래픽을 받지 않는다''',
    6: '''# 세 포트에 차례로 role 을 물어, master 라고 답하는 포트를 찍고 끝낸다
```edit /srv/lab/find_master.sh
+#!/bin/sh
+for p in 6481 6482 6483; do
+  [ "$(timeout 1 redis-cli -p $p role 2>/dev/null | head -1)" = master ] && { echo $p; exit 0; }
+done
+exit 1
```

chmod +x /srv/lab/find_master.sh
/srv/lab/find_master.sh

# 둘 이상이 master 라고 답하면(옛 주인이 돌아온 경우) 어느 쪽에도 쓰면 안 된다. 실제로는 Sentinel·DB 관리 도구에 주인을 묻는다
# 찾은 주소를 오래 들고 있지 말고, 쓰기에서 READONLY 오류가 나면 다시 찾는다''',
})

if __name__ == '__main__':
    preview(b)
