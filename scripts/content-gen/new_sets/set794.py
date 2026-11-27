import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 794: Redis 운영 실습 - 서버 상태를 읽고 고치는 일곱 가지 상황 (영속성, 복제 끊김, 큰 키, 만료 알림, 출력 버퍼, ACL 로그)
# 비교한 기존 세트 (카테고리 전체의 Redis 터미널 과제 + 단원 31 퀴즈 + 시스템 설계 776/777/778/781/785/787/788):
#  - 60(자료구조 기본), 83(Lua 락·MULTI·AOF 켜기·maxmemory), 99(SCAN 패턴 키 개수·캐시 키 삭제·AUTH·DB 번호), 102(OOM 쓰기 막힘·포트 찾기·slowlog 읽기·TTL 없는 키·연결 정리),
#    118(RDB 백업·복원·AOF 켜기), 527(캐시 패턴·메모리 큰 키 찾기), 563(requirepass·ACL 새 사용자 만들기·bind·설정 파일), 564(replica 띄우기·승격·옛 primary 편입), 767(적중률·prefix 별 메모리·멈칫하게 만든 앱 찾기·연결 한도·MISCONF·volatile eviction·캐시 스크립트)
#  - 시스템 설계 776/777/778/781/785/787/788 은 캐시 설계·장애 격리 판단 퀴즈이고 이 세트의 명령 조작과 겹치지 않는다.
# 각 과제가 새로운 이유:
#  1) redis-check-aof 로 깨진 AOF 꼬리를 고쳐 기동: 118 은 정상 AOF/RDB 복원, 기동 실패와 AOF 검사 도구는 어디에도 없다.
#  2) BGREWRITEAOF 와 자동 재작성 임계값: 83/118 은 AOF 를 켜는 것까지, 파일이 커지는 문제는 없다. 다시 읽어서 데이터가 같은지까지 채점한다.
#  3) repl-backlog 부족으로 반복되는 전체 동기화: 564 는 복제 구성·승격이고 INFO stats 의 sync_full/partial 과 끊김 후 재동기화는 없다.
#  4) 큰 키 삭제의 멈춤(DEL vs UNLINK 등): 99 는 DEL/UNLINK 개념 퀴즈와 SCAN 패턴 삭제, 767 은 prefix 별 메모리 조회. 여기는 큰 컬렉션을 서버를 멈추지 않고 지우는 것이고 slowlog·latency 기록으로 채점한다.
#  5) 만료 알림(notify-keyspace-events)을 켜고 설정 파일에 남기기: 어떤 세트에도 키공간 알림이 없다.
#  6) 구독자가 출력 버퍼 한도로 끊기는 문제: client-output-buffer-limit 은 어떤 세트에도 없다. 서버 로그를 읽는 진단이 들어간다.
#  7) ACL LOG 로 NOPERM 을 읽고 기존 사용자의 권한을 최소로 보정: 563 은 처음부터 사용자를 만들기이고 ACL LOG 는 없다.
# 퀴즈: 만료 이벤트가 늦는 이유(키공간 알림), 복제 백로그 크기 계산, INFO stats 의 sync_partial 항목, 서버 이전 순서(복제 + CLIENT PAUSE). 데이터베이스 카테고리 전체 퀴즈를 조회해 767(BGSAVE fork)·118(appendfsync)·400(PSYNC 개념)과 겹치지 않음을 확인했다.
# 포트는 16401~16408 과 채점 임시 서버 16492 만 쓴다. 채점이 띄운 프로세스는 모든 경로에서 정리한다.

# 이미 죽었지만 거둬지지 않은(Z) 프로세스는 기다리지 않는다
LIVE = "ps -eo stat=,comm= | awk '$1 !~ /^Z/ && $2 == \"redis-server\"' | grep -q ."
STOP = ("pkill -x redis-server >/dev/null 2>&1; for i in $(seq 1 30); do " + LIVE + " || break; sleep 0.2; done; "
        "rm -rf /srv/lab/redis /tmp/r794 /srv/lab/.sum1; mkdir -p /srv/lab/redis /tmp/r794")
UP = lambda port: f"for i in $(seq 1 40); do redis-cli -p {port} ping >/dev/null 2>&1 && break; sleep 0.25; done"
# 정수 한 줄 읽기: INFO 항목 값
INF = lambda port, section, f: f"redis-cli -p {port} info {section} | grep '^{f}:' | cut -d: -f2 | tr -d '\\r'"

b = SetBuilder(794, 'Redis 운영 실습: AOF 복구·복제 끊김·큰 키·만료 알림·출력 버퍼·ACL 로그',
               '장애가 났을 때 Redis 가 스스로 남긴 상태(서버 로그, INFO, slowlog, ACL LOG)를 읽고 고치는 일곱 가지 상황을 직접 해 봅니다. 깨진 AOF 로 켜지지 않는 서버 복구, 계속 커지는 AOF 줄이기, 끊길 때마다 전체 동기화를 하는 replica 고치기, 서버를 멈추지 않고 큰 키 지우기, 만료 알림 켜기, 느린 구독자가 끊기지 않게 하기, 거절된 명령만 골라 권한 보정하기를 다룹니다.',
               'linux', '데이터베이스', 31, 90, '🛠️',
               [{"title": "Redis 영속성", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/"},
                {"title": "Redis 복제", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/replication/"},
                {"title": "Redis 키공간 알림", "url": "https://redis.io/docs/latest/develop/use/keyspace-notifications/"},
                {"title": "Redis ACL", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/"}], 794)

# ---------------------------------------------------------------- 1
SETUP1 = (STOP + "; D=/srv/lab/redis/aof1; mkdir -p $D; "
          "printf 'port 16401\\nbind 127.0.0.1\\ndir /srv/lab/redis/aof1\\nappendonly yes\\nsave \"\"\\ndaemonize yes\\nlogfile /srv/lab/redis/aof1/redis.log\\n' > $D/redis.conf; "
          "redis-server $D/redis.conf; " + UP(16401) + "; "
          "perl -e 'for $i (1..50){print \"SET u:$i \".join(\"\", map {sprintf \"%02x\", rand 256} 1..8).\"\\r\\n\"}' | redis-cli -p 16401 --pipe >/dev/null; "
          "for i in $(seq 1 50); do redis-cli -p 16401 get u:$i; done | md5sum > /srv/lab/.sum1; "
          "redis-cli -p 16401 shutdown >/dev/null 2>&1; for i in $(seq 1 20); do " + LIVE + " || break; sleep 0.2; done; "
          "printf 'GARBAGE\\r\\n*x' >> $D/appendonly.aof; "
          "redis-server $D/redis.conf >/dev/null 2>&1; sleep 1")
b.nt('정전 뒤 AOF 를 쓰는 Redis 가 켜지지 않는다',
     '서버 한 대가 정전으로 꺼졌다가 다시 켜졌는데 앱용 Redis 가 올라오지 않습니다. 이 Redis 는 포트 `16401` 을 쓰고, 설정 파일은 `/srv/lab/redis/aof1/redis.conf` 입니다. 설정에는 AOF 만 켜져 있고(`appendonly yes`) 로그 파일 위치도 적혀 있습니다.\n\n서버를 다시 띄우세요. 저장돼 있던 `u:` 로 시작하는 사용자 키들은 최대한 살려야 하고, 설정 파일과 AOF 사용 여부는 그대로 두어야 합니다.',
     '서버를 직접 한 번 띄워 보고 로그 파일의 마지막 줄을 읽어 보세요. 로그가 다음에 쓸 도구를 알려 줍니다. 그 도구는 파일을 바꾸기 전에 확인만 해 볼 수도 있습니다.',
     "redis-server /srv/lab/redis/aof1/redis.conf         # 실패한다\ntail -3 /srv/lab/redis/aof1/redis.log                # Bad file format ... redis-check-aof --fix\nredis-check-aof /srv/lab/redis/aof1/appendonly.aof   # 어디서부터 깨졌는지 확인만 한다\necho y | redis-check-aof --fix /srv/lab/redis/aof1/appendonly.aof\nredis-server /srv/lab/redis/aof1/redis.conf\nsleep 1\nredis-cli -p 16401 get u:50\n\n# 깨진 뒤쪽만 잘라 내고 앞의 명령은 그대로 읽는다. 파일을 지우고 시작하면 데이터가 전부 사라진다",
     SETUP1,
     [chk('서버가 응답한다', '[ "$(redis-cli -p 16401 ping 2>/dev/null)" = PONG ]'),
      chk('AOF 방식으로 돌고 있다', '[ "$(redis-cli -p 16401 config get appendonly | tail -1)" = yes ]'),
      chk('저장돼 있던 키가 모두 그대로 읽힌다', 'for i in $(seq 1 50); do redis-cli -p 16401 get u:$i; done | md5sum > /tmp/r794/c1.sum; cmp -s /tmp/r794/c1.sum /srv/lab/.sum1'),
      chk('AOF 파일이 끝까지 온전하다', 'd=$(redis-cli -p 16401 config get dir | tail -1); redis-check-aof "$d/appendonly.aof" > /tmp/r794/c1.txt 2>&1; grep -q "AOF is valid" /tmp/r794/c1.txt')])

# ---------------------------------------------------------------- 2
SETUP2 = (STOP + "; D=/srv/lab/redis/aof2; mkdir -p $D; "
          "redis-server --port 16402 --bind 127.0.0.1 --dir $D --appendonly yes --auto-aof-rewrite-percentage 0 --save '' --daemonize yes >/dev/null; " + UP(16402) + "; "
          "perl -e 'for $r (1..2000){for $k (1..30){print \"INCR c:$k\\r\\n\"}}' | redis-cli -p 16402 --pipe >/dev/null")
CHK2 = ("for i in $(seq 1 30); do [ \"$(" + INF(16402, 'persistence', 'aof_rewrite_in_progress') + ")\" = 0 ] && break; sleep 0.3; done; "
        "d=$(redis-cli -p 16402 config get dir | tail -1); f=$(redis-cli -p 16402 config get appendfilename | tail -1); "
        "t=$(mktemp -d); cp \"$d/$f\" $t/appendonly.aof; "
        "redis-server --port 16492 --bind 127.0.0.1 --dir $t --appendonly yes --save '' --daemonize yes --pidfile $t/p.pid >/dev/null 2>&1; " + UP(16492) + "; "
        "n=0; for k in $(seq 1 30); do [ \"$(redis-cli -p 16492 get c:$k)\" = 2000 ] && n=$((n+1)); done; "
        "redis-cli -p 16492 shutdown nosave >/dev/null 2>&1; for i in $(seq 1 20); do [ -e $t/p.pid ] || break; sleep 0.2; done; rm -rf $t; [ $n = 30 ]")
b.nt('키는 몇십 개뿐인데 AOF 파일이 계속 커진다',
     '카운터 키 30개(`c:1`~`c:30`)를 올리기만 하는 서비스인데 Redis(포트 `16402`, AOF 사용)의 AOF 파일이 벌써 1MB 를 넘었고 계속 커집니다. 이 서버는 한 번도 자동으로 파일을 정리하지 못했습니다.\n\n서버를 재시작하지 않고 두 가지를 하세요.\n1. 지금 AOF 파일을 데이터는 그대로 두고 눈에 띄게 줄인다 (줄인 파일만으로 다시 띄워도 값이 같아야 합니다)\n2. 앞으로는 파일이 마지막으로 정리했을 때 크기의 **2배**가 되고 **8MB** 를 넘으면 자동으로 정리되게 한다',
     '`INFO persistence` 의 aof 로 시작하는 항목과 데이터 디렉터리의 파일 크기를 비교해 보세요. 정리 명령 이름은 `bgrewrite` 로 시작하고, 자동 정리 설정 이름은 `CONFIG GET *rewrite*` 로 찾을 수 있습니다.',
     "ls -l $(redis-cli -p 16402 config get dir | tail -1)/appendonly.aof\nredis-cli -p 16402 config get '*rewrite*'\nredis-cli -p 16402 bgrewriteaof\nsleep 1\nls -l $(redis-cli -p 16402 config get dir | tail -1)/appendonly.aof\nredis-cli -p 16402 config set auto-aof-rewrite-percentage 100\nredis-cli -p 16402 config set auto-aof-rewrite-min-size 8mb\n\n# 재작성은 지금 메모리 상태로 새 파일을 만들어 바꿔치기한다. 같은 키에 쓴 수만 번의 INCR 이 SET 한 줄로 줄어든다",
     SETUP2,
     [chk('AOF 파일이 눈에 띄게 줄었다', 'for i in $(seq 1 30); do [ "$(redis-cli -p 16402 info persistence | grep "^aof_rewrite_in_progress:" | cut -d: -f2 | tr -d "\\r")" = 0 ] && break; sleep 0.3; done; d=$(redis-cli -p 16402 config get dir | tail -1); f=$(redis-cli -p 16402 config get appendfilename | tail -1); [ "$(wc -c < "$d/$f")" -lt 20000 ]'),
      chk('줄어든 파일만으로 다시 읽어도 값이 같다', CHK2),
      chk('자동 정리 기준이 정해져 있다', '[ "$(redis-cli -p 16402 config get auto-aof-rewrite-percentage | tail -1)" = 100 ] && [ "$(redis-cli -p 16402 config get auto-aof-rewrite-min-size | tail -1)" = 8388608 ]'),
      chk('서버는 계속 AOF 로 동작한다', '[ "$(redis-cli -p 16402 config get appendonly | tail -1)" = yes ] && [ "$(redis-cli -p 16402 get c:1)" = 2000 ]')])

# ---------------------------------------------------------------- 3
BLIP = lambda sl: ("redis-cli -p 16404 debug sleep " + sl + " >/dev/null 2>&1 & bp=$!; sleep 0.4; redis-cli -p 16403 client kill type replica >/dev/null; "
                   "perl -e 'for $i (1..400){print \"SET blip:$i \".(\"x\" x 1000).\"\\r\\n\"}' | redis-cli -p 16403 --pipe >/dev/null; wait $bp; "
                   "for i in $(seq 1 40); do [ \"$(" + INF(16404, 'replication', 'master_link_status') + ")\" = up ] && break; sleep 0.25; done")
SETUP3 = (STOP + "; mkdir -p /srv/lab/redis/rep3a /srv/lab/redis/rep3b; "
          "redis-server --port 16403 --bind 127.0.0.1 --dir /srv/lab/redis/rep3a --save '' --repl-backlog-size 16kb --daemonize yes >/dev/null; " + UP(16403) + "; "
          "perl -e 'for $i (1..2000){print \"SET base:$i value-$i\\r\\n\"}' | redis-cli -p 16403 --pipe >/dev/null; "
          "redis-server --port 16404 --bind 127.0.0.1 --dir /srv/lab/redis/rep3b --save '' --replicaof 127.0.0.1 16403 --daemonize yes >/dev/null; " + UP(16404) + "; "
          "for i in $(seq 1 40); do [ \"$(" + INF(16404, 'replication', 'master_link_status') + ")\" = up ] && break; sleep 0.25; done; "
          + BLIP('1') + "; " + BLIP('1'))
CHK3 = ("f0=$(" + INF(16403, 'stats', 'sync_full') + "); p0=$(" + INF(16403, 'stats', 'sync_partial_ok') + "); " + BLIP('2') + "; "
        "f1=$(" + INF(16403, 'stats', 'sync_full') + "); p1=$(" + INF(16403, 'stats', 'sync_partial_ok') + "); [ -n \"$f0\" ] && [ \"$f1\" = \"$f0\" ] && [ \"$p1\" = \"$((p0+1))\" ]")
b.nt('replica 가 잠깐 끊길 때마다 데이터를 처음부터 다시 받는다',
     'primary(포트 `16403`)와 replica(포트 `16404`)가 있습니다. 네트워크가 잠깐 끊겼다 이어질 때마다 replica 가 이어받지 못하고 데이터를 통째로 다시 받아서, 그때마다 primary 의 CPU 와 디스크가 튑니다. 끊김은 길어야 10초쯤이고, 그 사이 primary 에는 초당 40KB 정도의 쓰기가 들어옵니다.\n\n서버를 재시작하지 않고 **primary 의 설정**을 고쳐서 이 정도 끊김은 통째로 받지 않고 이어받게 하세요. 단 primary 메모리가 넉넉하지 않아서 이 일에 쓰는 메모리는 64MB 를 넘기면 안 됩니다.',
     'primary 에서 `INFO stats` 의 `sync_` 로 시작하는 세 항목을 읽으면 지금까지 몇 번이나 통째로 받았는지 알 수 있습니다. 이어받기에 필요한 것이 어디에 얼마나 남아 있는지는 `INFO replication` 과 `CONFIG GET *repl*` 에서 찾아보세요.',
     "redis-cli -p 16403 info stats | grep '^sync_'\nredis-cli -p 16403 info replication | grep backlog\nredis-cli -p 16403 config get repl-backlog-size\nredis-cli -p 16403 config set repl-backlog-size 1mb\n\n# 끊긴 동안의 쓰기가 primary 의 복제 백로그(16KB)보다 많으면 replica 의 위치가 이미 사라져서 통째로 받는다. 끊김 시간 x 초당 쓰기량 보다 크게 잡는다",
     SETUP3,
     [chk('replica 가 primary 를 따라가고 있다', '[ "$(' + INF(16404, 'replication', 'master_link_status') + ')" = up ] && [ "$(' + INF(16404, 'replication', 'master_port') + ')" = 16403 ]'),
      chk('이 용도의 메모리가 한도 안이다', '[ "$(redis-cli -p 16403 config get repl-backlog-size | tail -1)" -le 67108864 ]'),
      chk('끊겼다 이어진 뒤 통째로 받지 않고 이어받는다', CHK3)])

# ---------------------------------------------------------------- 4
FILL = lambda key, n: f"redis-cli -p 16405 eval 'for i=1,tonumber(ARGV[1]) do redis.call(\"sadd\",KEYS[1],\"m\"..i) end return 1' 1 {key} {n} >/dev/null"
SETUP4 = (STOP + "; mkdir -p /srv/lab/redis/big4; "
          "redis-server --port 16405 --bind 127.0.0.1 --dir /srv/lab/redis/big4 --save '' --daemonize yes --slowlog-log-slower-than 10000 --latency-monitor-threshold 10 >/dev/null; " + UP(16405) + "; "
          + FILL('tmp:export:u1', 500000) + "; " + FILL('tmp:export:u2', 500000) + "; " + FILL('keep:export:u4', 500000) + "; " + FILL('tmp:export:old', 1000000) + "; "
          "redis-cli -p 16405 sadd tmp:export:u3 a b c >/dev/null; redis-cli -p 16405 sadd keep:export:u5 a b c >/dev/null; "
          "redis-cli -p 16405 slowlog reset >/dev/null; redis-cli -p 16405 latency reset >/dev/null; redis-cli -p 16405 del tmp:export:old >/dev/null; sleep 2")
# 시작 시 심어 둔 DEL 기록의 시각(T0). slowlog 한 항목은 id, 시각, 소요시간, 명령 인자들, 클라이언트 주소, 이름 순으로 한 줄씩 나온다
T0 = ("redis-cli -p 16405 slowlog get 128 > /tmp/r794/sl.txt; "
      "t0=$(awk '{l[NR]=$0} $0==\"tmp:export:old\" && l[NR-1]==\"del\" {print l[NR-3]}' /tmp/r794/sl.txt | head -1)")
b.nt('임시 키를 지울 때마다 Redis 가 순간 멈춘다',
     '포트 `16405` 의 Redis 에 내보내기(export) 작업이 남긴 임시 키가 있습니다. 이름이 `tmp:export:` 로 시작하는 키들이고, 어제 `tmp:export:old` 를 `DEL` 로 지웠을 때 앱 응답이 순간 멈췄다는 신고가 있었습니다. 같은 이름 규칙 중 `keep:export:` 로 시작하는 키는 지우면 안 됩니다.\n\n남은 `tmp:export:` 키를 **모두 지우세요.** 단 지우는 동안 서버가 눈에 띄게 멈추는 일이 또 생기면 안 됩니다. 확인용 기록(slowlog 와 지연 모니터)과 그 임계값은 건드리지 말고, 이번에 slowlog 에 새 항목이 하나도 생기지 않아야 합니다.',
     '`SLOWLOG GET` 으로 어제 무슨 일이 있었는지 읽고, 키 크기는 `redis-cli --bigkeys` 나 `MEMORY USAGE` 로 볼 수 있습니다. 큰 컬렉션을 지우는 방법은 한 가지가 아닙니다. 키 크기를 가늠하려고 큰 키의 모든 원소를 한꺼번에 읽는 명령을 쓰면 그것도 느려집니다.',
     "redis-cli -p 16405 slowlog get 1\nredis-cli -p 16405 --bigkeys\nfor k in $(redis-cli -p 16405 --scan --pattern 'tmp:export:*'); do redis-cli -p 16405 unlink \"$k\"; done\nredis-cli -p 16405 slowlog len\n\n# DEL 은 큰 컬렉션의 원소를 하나씩 해제하는 동안 서버를 붙잡는다. UNLINK 는 키만 먼저 떼어 내고 해제는 뒤 스레드에 맡긴다.\n# lazyfree-lazy-user-del yes 로 DEL 을 같은 방식으로 바꾸거나 SSCAN + SREM 으로 조금씩 지우는 것도 같은 목적이다",
     SETUP4,
     [chk('tmp:export: 키가 모두 사라졌다', "redis-cli -p 16405 --scan --pattern 'tmp:export:*' > /tmp/r794/left.txt; [ ! -s /tmp/r794/left.txt ]"),
      chk('남겨야 할 키는 그대로다', '[ "$(redis-cli -p 16405 scard keep:export:u4)" = 500000 ] && [ "$(redis-cli -p 16405 scard keep:export:u5)" = 3 ]'),
      chk('기록과 임계값을 건드리지 않았다', T0 + '; [ -n "$t0" ] && [ "$(redis-cli -p 16405 config get slowlog-log-slower-than | tail -1)" = 10000 ] && [ "$(redis-cli -p 16405 config get latency-monitor-threshold | tail -1)" = 10 ]'),
      chk('이번에 새로 느려진 명령이 없다', T0 + '; [ -n "$t0" ] && [ "$(redis-cli -p 16405 slowlog len)" = 1 ] && redis-cli -p 16405 latency latest > /tmp/r794/lat.txt && awk -v t0="$t0" \'NR%4==1 {n=$0; if (n=="command") has=1} NR%4==2 && $0+0 > t0+1 {bad=1} END {exit !(has && !bad)}\' /tmp/r794/lat.txt')])

# ---------------------------------------------------------------- 5
SETUP5 = (STOP + "; D=/srv/lab/redis/ks; mkdir -p $D; "
          "printf 'port 16406\\nbind 127.0.0.1\\ndir /srv/lab/redis/ks\\nsave \"\"\\ndaemonize yes\\n' > $D/redis.conf; redis-server $D/redis.conf; " + UP(16406))
CHK5 = ("o=/tmp/r794/ks.out; : > $o; redis-cli -p 16406 psubscribe '__key*__:*' > $o 2>&1 & p=$!; sleep 0.6; "
        "redis-cli -p 16406 set kschk v px 300 >/dev/null; for i in $(seq 1 25); do grep -qx '__keyevent@0__:expired' $o && break; sleep 0.2; done; "
        "redis-cli -p 16406 set kschk2 v >/dev/null; redis-cli -p 16406 del kschk2 >/dev/null; sleep 0.4; kill $p 2>/dev/null; wait $p 2>/dev/null; "
        "grep -qx '__keyevent@0__:expired' $o && ! grep -Eq '^(set|del|expire|__keyevent@0__:(set|del|expire))$' $o")
CHK5B = ("v=$(grep '^notify-keyspace-events' /srv/lab/redis/ks/redis.conf | tail -1 | sed 's/^[^ ]* *//' | tr -d '\"'); "
         "[ -n \"$v\" ] && [ -z \"$(printf '%s' \"$v\" | tr -d 'KEx')\" ] && printf '%s' \"$v\" | grep -q E && printf '%s' \"$v\" | grep -q x")
b.nt('키는 만료되는데 만료 알림을 받는 서비스에는 아무것도 오지 않는다',
     '세션을 정리하는 서비스가 포트 `16406` 의 Redis 에서 채널 `__keyevent@0__:expired` 를 구독해 만료된 키 이름을 받아 처리하려 합니다. TTL 을 건 키는 제때 사라지는데 이 채널로는 아무 메시지도 오지 않습니다.\n\n서버를 재시작하지 않고 **0번 DB 에서 키가 만료될 때 이 채널로 키 이름이 오게** 하세요. 필요한 알림만 켭니다(`set`·`del` 같은 다른 이벤트까지 켜면 CPU 낭비입니다). 서버는 `/srv/lab/redis/ks/redis.conf` 로 떠 있으니, 재시작해도 같은 상태가 되도록 이 설정 파일에도 반영하세요.',
     '`CONFIG GET *notify*` 로 관련 설정을 찾아보세요. 값은 문자 조합으로 정하고, 문자의 뜻은 설정 파일(redis.conf) 안의 해당 항목 설명이나 Redis 문서에 있습니다. 실행 중인 서버의 설정을 설정 파일에 반영하는 명령이 따로 있습니다.',
     "redis-cli -p 16406 config get '*notify*'\nredis-cli -p 16406 config set notify-keyspace-events Ex\nredis-cli -p 16406 config rewrite\ngrep notify /srv/lab/redis/ks/redis.conf\n\n# E 는 keyevent 채널로 내보내라는 뜻, x 는 만료(expired) 이벤트다. 기본값은 빈 문자열이라 아무 알림도 없다.\n# A 를 주면 모든 이벤트를 내보내 서버 부담이 커진다",
     SETUP5,
     [chk('만료된 키 이름이 구독 채널로 온다', CHK5),
      chk('다른 이벤트는 켜지 않았다', 'v=$(redis-cli -p 16406 config get notify-keyspace-events | tail -1); [ -n "$v" ] && [ -z "$(printf \'%s\' "$v" | tr -d \'KEx\')" ]'),
      chk('설정 파일에도 같은 설정이 있다', CHK5B)])

# ---------------------------------------------------------------- 6
SUB = ("perl -e 'use IO::Socket::INET; use Socket; my $s = IO::Socket::INET->new(PeerAddr=>\"127.0.0.1:16407\", Proto=>\"tcp\") or die; "
       "setsockopt($s, SOL_SOCKET, SO_RCVBUF, 4096); print $s \"CLIENT SETNAME @N@\\r\\nSUBSCRIBE feed\\r\\n\"; sleep @S@;'")
PUB = ("perl -e 'print \"x\" x 1048576' > /tmp/r794/mb.txt; for i in $(seq 1 16); do redis-cli -p 16407 -x publish feed < /tmp/r794/mb.txt >/dev/null; done")
SETUP6 = (STOP + "; mkdir -p /srv/lab/redis/ob; "
          "redis-server --port 16407 --bind 127.0.0.1 --dir /srv/lab/redis/ob --save '' --daemonize yes --logfile /srv/lab/redis/ob/redis.log --client-output-buffer-limit pubsub 2mb 1mb 10 >/dev/null; " + UP(16407) + "; "
          + SUB.replace('@N@', 'dash-feed').replace('@S@', '3') + " & sp=$!; sleep 0.5; " + PUB + "; wait $sp")
CHK6 = ("perl -e 'print \"x\" x 1048576' > /tmp/r794/mb.txt; " + SUB.replace('@N@', 'chk-feed').replace('@S@', '8') + " & sp=$!; sleep 0.5; "
        "for i in $(seq 1 16); do redis-cli -p 16407 -x publish feed < /tmp/r794/mb.txt >/dev/null; done; "
        "n=$(redis-cli -p 16407 client list | grep -c 'name=chk-feed'); kill $sp 2>/dev/null; wait $sp 2>/dev/null; [ \"$n\" = 1 ]")
LIM6 = "redis-cli -p 16407 config get client-output-buffer-limit | tail -1"
b.nt('구독자가 잠깐 멈췄다 풀리면 연결이 끊겨 있다',
     '대시보드가 포트 `16407` 의 Redis 에서 `feed` 채널을 구독하는데, 프로세스가 잠깐 멈췄다 풀릴 때마다 연결이 끊겨 다시 붙기를 반복합니다. 멈춤은 몇 초 안에 풀리고, 그 사이 구독자에게 보낼 메시지가 최대 16MB 쌓입니다. 이 서버는 `/srv/lab/redis/ob/redis.log` 에 로그를 남기고 있습니다.\n\n서버를 재시작하지 않고 설정을 고쳐, 이 정도 멈춤은 끊기지 않고 지나가게 하세요. 한도를 아예 없애면(0) 안 되고 256MB 를 넘겨서도 안 되며, 구독자가 아닌 일반 클라이언트와 replica 에 적용되는 한도는 그대로 두어야 합니다.',
     '서버 로그에서 끊긴 연결을 찾아 보세요. 로그 줄이 끊은 이유를 알려 줍니다. 그 이유에 해당하는 설정은 연결 종류별로 한도가 따로 있습니다.',
     "grep -i 'output buffer' /srv/lab/redis/ob/redis.log | tail -1\nredis-cli -p 16407 config get client-output-buffer-limit\nredis-cli -p 16407 config set client-output-buffer-limit 'pubsub 64mb 16mb 60'\n\n# 구독자가 못 읽은 메시지는 서버의 연결별 출력 버퍼에 쌓이고, 한도를 넘으면 서버가 그 연결을 끊는다.\n# 하드 한도는 넘는 즉시, 소프트 한도는 지정한 초 동안 계속 넘을 때 끊는다. 0 으로 풀면 느린 구독자 하나가 서버 메모리를 다 쓸 수 있다",
     SETUP6,
     [chk('구독자용 한도가 쓸 수 있는 범위 안이다', 'L=$(' + LIM6 + '); h=$(echo $L | awk \'{print $10}\'); [ -n "$h" ] && [ "$h" -ge 16777216 ] && [ "$h" -le 268435456 ]'),
      chk('다른 종류 연결의 한도는 그대로다', 'L=$(' + LIM6 + '); [ "$(echo $L | awk \'{print $1,$2,$3,$4,$5,$6,$7,$8}\')" = "normal 0 0 0 slave 268435456 67108864 60" ]'),
      chk('16MB 가 쌓여도 멈춘 구독자가 끊기지 않는다', CHK6)])

# ---------------------------------------------------------------- 7
W7 = "redis-cli -p 16408 --user jobworker --pass workpw"
SETUP7 = (STOP + "; mkdir -p /srv/lab/redis/acl7; "
          "redis-server --port 16408 --bind 127.0.0.1 --dir /srv/lab/redis/acl7 --save '' --daemonize yes >/dev/null; " + UP(16408) + "; "
          "redis-cli -p 16408 acl setuser jobworker on '>workpw' '~job:*' +get +set >/dev/null; "
          "redis-cli -p 16408 acl setuser viewer on '>viewpw' '~report:*' +@read >/dev/null; "
          "for c in 'lpush job:queue j1' 'brpop job:queue 1' 'hset job:status:1 state running' 'hgetall job:status:1' 'expire job:status:1 60' 'incr job:count' 'get job-archive:7' 'set job-archive:7 done' 'keys job:*'; do "
          + W7 + " $c >/dev/null 2>&1; done")
APP7 = ('t=$(date +%s%N); W="' + W7 + '"; '
        '[ "$($W lpush job:q:$t v$t 2>/dev/null)" = 1 ] && [ "$($W brpop job:q:$t 1 2>/dev/null | tail -1)" = v$t ] && '
        '[ "$($W hset job:status:$t state running 2>/dev/null)" = 1 ] && [ "$($W hgetall job:status:$t 2>/dev/null | tail -1)" = running ] && '
        '[ "$($W expire job:status:$t 60 2>/dev/null)" = 1 ] && [ "$($W incr job:count:$t 2>/dev/null)" = 1 ] && '
        '[ "$($W set job-archive:$t x 2>/dev/null)" = OK ] && [ "$($W get job-archive:$t 2>/dev/null)" = x ] && [ "$($W set job:k$t y 2>/dev/null)" = OK ]; r=$?; '
        'redis-cli -p 16408 del job:q:$t job:status:$t job:count:$t job-archive:$t job:k$t >/dev/null; [ $r = 0 ]')
DENY7 = ('W="' + W7 + '"; '
         '$W get other:x 2>&1 | grep -q NOPERM && $W set other:x 1 2>&1 | grep -q NOPERM && $W get jobx:1 2>&1 | grep -q NOPERM && '
         '$W del job:zz 2>&1 | grep -q NOPERM && $W keys "job:*" 2>&1 | grep -q NOPERM && $W config get maxmemory 2>&1 | grep -q NOPERM && '
         '$W rename job:zz job:zy 2>&1 | grep -q NOPERM && $W eval "return 1" 0 2>&1 | grep -q NOPERM && '
         '$W lpop job:zz 2>&1 | grep -q NOPERM && $W rpush job:zz x 2>&1 | grep -q NOPERM && $W blpop job:zz 1 2>&1 | grep -q NOPERM && $W hdel job:zz f 2>&1 | grep -q NOPERM && '
         '$W decr job:zz 2>&1 | grep -q NOPERM && $W append job:zz x 2>&1 | grep -q NOPERM && $W sadd job:zz x 2>&1 | grep -q NOPERM && $W publish job:zz x 2>&1 | grep -q NOPERM && $W unlink job:zz 2>&1 | grep -q NOPERM && '
         '$W flushdb 2>&1 | grep -q NOPERM')
b.nt('작업 처리 앱의 일부 명령이 NOPERM 으로 거절된다',
     '작업 처리 앱이 `jobworker` 계정(비밀번호 `workpw`)으로 포트 `16408` 의 Redis 에 접속하는데 일부 동작이 `NOPERM` 으로 거절됩니다. 앱이 하는 일은 다음이 전부입니다.\n- 작업 큐 `job:queue` 에 작업을 왼쪽 끝에 넣고, 오른쪽 끝에서(먼저 들어온 것부터) 꺼냅니다. 꺼낼 때 비어 있으면 잠시 기다립니다\n- 작업별 상태 해시 `job:status:번호` 를 쓰고 통째로 읽고, 60초 만료를 겁니다\n- 처리 건수 카운터 `job:count` 를 올립니다\n- 지난 결과를 `job-archive:` 로 시작하는 키에 보관하고 읽습니다\n\n거절 기록을 보고 `jobworker` 에게 **앱이 실제로 하는 일만** 더 허용하세요. 전체 허용, 앱과 무관한 키 접근, 키 삭제·전체 삭제·키 목록 조회·설정 조회 같은 권한은 열면 안 됩니다. 비밀번호와 다른 계정은 그대로 둡니다.',
     '관리자(기본 사용자) 연결로 `ACL LOG` 를 읽어 보세요. 항목마다 거절된 이유(명령인지 키인지)와 대상이 적혀 있고, 대상 이름 그대로 허용하면 됩니다. 앱이 쓰지 않는 명령은 허용 목록에 없어야 합니다. 권한은 `ACL SETUSER` 로 기존 규칙에 더하며, 지금 규칙은 `ACL GETUSER jobworker` 로 볼 수 있습니다.',
     "redis-cli -p 16408 acl log\nredis-cli -p 16408 acl getuser jobworker\nredis-cli -p 16408 acl setuser jobworker +lpush +brpop +hset +hgetall +expire +incr '~job-archive:*'\nredis-cli --user jobworker --pass workpw lpush job:queue x 2>/dev/null\n\n# ACL LOG 는 reason=command 면 명령이, reason=key 면 키 패턴이 허용되지 않은 것이다. 앱이 하는 일만 하나씩 더한다.\n# +@all 이나 ~* 로 푸는 것이 가장 빠르지만 그러면 이 계정이 뚫렸을 때 모든 데이터를 지울 수 있다",
     SETUP7,
     [chk('앱이 하는 일이 모두 된다', APP7),
      chk('앱과 무관한 키와 명령은 계속 거절된다', DENY7),
      chk('다른 계정의 권한은 그대로다', 'redis-cli -p 16408 --user viewer --pass viewpw set report:x 1 2>&1 | grep -q NOPERM && [ "$(redis-cli -p 16408 --user viewer --pass viewpw get nokey:x 2>&1 | grep -c NOPERM)" = 1 ]')])

# ---------------------------------------------------------------- 퀴즈
b.choice('만료 알림이 TTL 시각보다 한참 늦게 온다',
         '세션 키에 `SET sess:1 v EX 3` 으로 TTL 3초를 걸고 `__keyevent@0__:expired` 를 구독하는 서비스가 있습니다. 키가 아주 많은 서버에서는 이 알림이 TTL 시각보다 한참 뒤에 오는 일이 있습니다. 그동안 그 키를 조회한 사람은 없었습니다. 이유로 알맞은 것은?',
         '알림이 언제 만들어지는지, 키가 언제 실제로 지워지는지 생각해 보세요.',
         ['TTL 이 지난 시각이 아니라 서버가 키를 실제로 지울 때 알림이 만들어지고, 조회가 없으면 주기적 정리가 고를 때까지 늦어질 수 있다',
          '구독자가 느리면 서버가 메시지를 한 번에 하나씩 순서대로 보내서, 앞의 키 알림이 밀리는 만큼 뒤의 알림이 모두 늦게 도착한다',
          'TTL 이 지난 키는 replica 에서 먼저 지워진 뒤에야 primary 로 알려져서, 복제가 한 바퀴 도는 시간만큼 알림이 늦어진다',
          'EX 로 건 TTL 은 클라이언트가 보낸 시각 기준으로 계산돼서, 서버와 클라이언트의 시계 차이만큼 알림 시각이 어긋난다'], 0,
         'Redis 는 TTL 이 지난 키를 조회할 때 지우거나(지연 삭제), 주기적으로 TTL 이 있는 키 중 일부를 표본으로 골라 지웁니다(능동 삭제). expired 알림은 TTL 이 지나는 순간이 아니라 키가 실제로 삭제될 때 만들어지므로, 아무도 조회하지 않으면 정리 주기가 그 키를 고를 때까지 늦어질 수 있습니다. 그래서 이 알림을 정확한 타이머로 쓰면 안 되고, 반드시 시각에 맞춰야 하는 작업은 별도 스케줄러에 맡깁니다. 메시지 전달 순서나 시계, replica 는 이 지연의 원인이 아닙니다.')
b.choice('replica 가 끊겨도 이어받게 하려면 복제 백로그를 얼마나 잡을까',
         'primary 에는 초당 평균 200KB 의 쓰기가 들어옵니다. replica 와의 연결이 길면 30초까지 끊기는 일이 있고, 끊김이 끝나면 통째로 받지 않고 이어받게 하려 합니다. 계산한 필요량에 2배 여유를 두기로 했다면 복제 백로그 크기로 가장 알맞은 것은?',
         '끊긴 시간 동안 primary 가 받은 쓰기가 백로그에 모두 남아 있어야 합니다.',
         ['약 12MB: 30초 동안의 쓰기량에 2배 여유', '약 6MB: 30초 동안의 쓰기량이면 충분하다', '약 1.2MB: 초당 쓰기량의 6배 정도면 된다', '약 120MB: 하루 동안의 쓰기량을 담을 만큼'], 0,
         '이어받기는 replica 가 마지막으로 받은 위치 이후의 쓰기가 primary 의 백로그에 전부 남아 있어야 가능합니다. 필요량은 (최대 끊김 시간) x (초당 쓰기량) = 30 x 200KB = 6MB 이고, 여유 2배면 12MB 입니다. 6MB 는 여유가 없어 쓰기가 조금만 늘어도 통째로 받게 되고, 1.2MB 는 필요량보다 작습니다. 120MB 처럼 무작정 크게 잡으면 메모리만 낭비합니다.')
b.fill('부분 재동기화에 성공한 횟수를 보여 주는 항목',
       'primary 에서 `INFO stats` 를 읽을 때, 끊겼다 이어진 replica 가 **통째로 받지 않고 이어받는 데 성공한 횟수**를 세는 항목은 `sync_partial_` 로 시작합니다. 빈칸을 채우세요.',
       '성공과 실패를 따로 세는 두 항목이 있습니다.',
       'sync_partial_{0}', ['ok', 'err', 'full', 'done'], [0],
       '`sync_partial_ok` 는 부분 재동기화에 성공한 횟수, `sync_partial_err` 는 요청했지만 백로그에 위치가 없어 거절한 횟수입니다. 통째로 받은 횟수는 `sync_full` 입니다. 이어받기가 거절되면 `sync_full` 이 함께 늘어납니다.')
b.order('Redis 를 새 서버로 옮기는 순서',
        '운영 중인 Redis 를 앱 중단 없이 새 서버로 옮기려 합니다. 앱의 쓰기가 막히는 시간은 최대한 짧아야 해서, 오래 걸리는 확인은 쓰기를 막기 전에 끝냅니다. 두 서버가 같은 데이터인지 비교하는 일은 쓰기를 막은 상태에서만 의미가 있고, 새 서버를 승격한 뒤에는 옛 서버의 쓰기가 더는 따라오지 않으므로 같은 데이터임을 확인하기 전에 승격하면 안 됩니다. 앱의 접속 대상은 승격이 끝난 서버로 바꿉니다.',
        '가장 오래 걸리는 일과 앱이 영향을 받는 구간이 각각 어디인지 생각해 보세요.',
        ['옛 서버에 CLIENT PAUSE 를 걸어 앱이 보내는 명령을 잠시 막는다',
         '새 서버에서 REPLICAOF NO ONE 으로 승격하고 앱의 접속 대상을 새 서버로 바꾼다',
         '새 서버를 REPLICAOF 로 옛 서버의 replica 로 붙인다',
         '두 서버의 master_repl_offset 이 같아졌는지 확인한다',
         '새 서버의 INFO replication 에서 첫 동기화가 끝나 master_link_status 가 up 인지 확인한다'], [2, 4, 0, 3, 1],
        '먼저 새 서버를 replica 로 붙이고 첫 전체 동기화가 끝난 것을 확인합니다. 그다음 짧게 옛 서버의 명령을 막고, 막힌 상태에서 두 서버의 복제 offset 이 같아졌는지 봅니다. 같아졌을 때 새 서버를 승격하고 앱의 접속 대상을 옮기면 쓰기가 유실되지 않습니다. 승격을 먼저 하면 그 뒤에 옛 서버에 들어간 쓰기가 새 서버에 반영되지 않습니다.')

if __name__ == '__main__':
    preview(b)
