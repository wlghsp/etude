import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 767: Redis 운영 손연습 (미들웨어 단원 25 '설정 읽기·고치기'의 짝). 설정 파일로 띄운 Redis(포트 6390)를 점검하고 고친다.
# 비교한 기존 세트 (Redis 가 나오는 곳 전부): 데이터베이스 단원 31 의 83(maxmemory 10mb+allkeys-lru, AOF 켜기, TTL/PERSIST, Lua 락), 99(SCAN 개수 세기·패턴 키 지우기·NOAUTH·DB 번호),
#   102(OOM 을 allkeys-lru 로 풀기, 포트 찾기, slowlog 최근 명령 이름, TTL 없는 키에 EXPIRE, 연결 전부 끊기), 118(BGSAVE 백업·RDB 복원·AOF 켜고 확인),
#   527(Cache-Aside 손으로 따라 하기, SET XX/KEEPTTL, SET NX 락, 세션 Hash, 가장 큰 키 하나 찾기·UNLINK), 563(비밀번호·ACL·설정 파일로 새 서버 띄우기), 564(복제·승격),
#   미들웨어 100·115 (락 예시, 객관식). 퀴즈는 99·102·118·527 의 객관식(KEYS 위험, OOM 해석, RDB vs AOF, 스탬피드 등)과 겹치지 않게 골랐다.
# 새 각도 (모두 운영자가 "서버 상태를 읽고 설정을 고치는" 일):
#   1) INFO stats 의 hit/miss 로 적중률 계산 — 기존은 INFO keyspace(99)·memory 만 읽는다.
#   2) 키 접두어별 MEMORY USAGE 합계로 가장 무거운 묶음 찾기(KEYS 금지는 commandstats 로 채점) — 527 은 "가장 큰 키 하나", 99 는 "개수".
#   3) slowlog 임계값(slowlog-log-slower-than)을 낮추고 재현해 느린 명령을 보낸 클라이언트 이름 찾기 — 102 는 이미 쌓인 slowlog 의 명령 이름.
#   4) maxclients 가 거의 찬 서버에서 유휴 연결을 timeout 설정으로 정리하되 일하는 연결은 살리기 — 102 는 CLIENT KILL 로 전부 끊기(객관식 maxclients 해석 제외).
#   5) 쓰기가 MISCONF 로 거부될 때 저장 디렉터리 고치기(안전장치는 끄지 않기) — 118 은 정상 상태의 백업·복원.
#   6) volatile-* 정책: TTL 없는 키는 지키고 TTL 있는 키만 밀려나게 + CONFIG REWRITE/설정 파일 반영 — 83·102 는 allkeys-lru 로 라이브 값만 바꾼다.
#   7) 느린 스크립트 앞에 Redis 캐시를 두는 셸 스크립트(실패 결과는 캐싱하지 않기, TTL) — 527 은 redis-cli 명령을 손으로 이어 치는 문제.
# 샌드박스: etude-linux (Ubuntu 22.04, Redis 6.0.16, root). 모든 문제는 /srv/lab/redis.conf 로 띄운 서버(127.0.0.1:6390, 데이터 디렉터리 /srv/lab/data)를 쓴다. 메모리는 아주 작게 쓴다.
# 채점 규칙: 점검용 임시 파일은 /srv/lab/.g* 에만 만들고 끝나면 지운다. 답을 setup 산출물에 남기지 않는다(채점이 서버 상태에서 다시 구한다).

R = 'redis-cli -p 6390'

CLEAN = ("redis-cli -p 6390 shutdown nosave 2>/dev/null; pkill -9 -x redis-server 2>/dev/null; pkill -x redis-cli 2>/dev/null; pkill -x tail 2>/dev/null; pkill -x perl 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab/data; sleep 0.3\n")


def start(extra=''):
    return ("cat > /srv/lab/redis.conf <<'EOF'\nport 6390\nbind 127.0.0.1\ndaemonize yes\ndir /srv/lab/data\npidfile /srv/lab/redis.pid\nlogfile /srv/lab/redis.log\n" + extra + "\nEOF\n"
            "redis-server /srv/lab/redis.conf >/dev/null 2>&1\n"
            "i=0; while ! redis-cli -p 6390 ping >/dev/null 2>&1 && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done\n")


# 1 적중률: 적중 500~899, 실패 150~449 번을 무작위로 만든다. 마지막에 통계를 0 으로 되돌린 뒤 트래픽을 흘린다.
HIT = CLEAN + start('save ""') + r"""perl -e 'srand(time^$$); $h=500+int(rand(400)); $m=150+int(rand(300)); for(0..99){print "set k$_ v$_\n"} print "config resetstat\n"; for(1..$h){print "get k".int(rand(100))."\n"} for(1..$m){print "get none".int(rand(100))."\n"}' | redis-cli -p 6390 >/dev/null
"""

# 2 접두어별 메모리: 접두어 이름과 (개수, 크기) 짝을 무작위로 섞는다. 가장 무거운 묶음은 "중간 개수 x 큰 값" 이라 가장 많은 묶음, 가장 큰 키 하나인 묶음과 다르다.
PREFIX = CLEAN + start('save ""') + r"""perl -e 'srand(time^$$);
@n=qw(sess img rank feed geo tok cart ev); for($i=7;$i>0;$i--){$j=int(rand($i+1)); @n[$i,$j]=@n[$j,$i]}
@p=([900,40],[150,1200],[5,20000],[400,300],[60,900]); for($i=4;$i>0;$i--){$j=int(rand($i+1)); @p[$i,$j]=@p[$j,$i]}
for $k (0..4){ ($c,$s)=@{$p[$k]}; $c=int($c*(0.95+rand(0.1))); $s=int($s*(0.95+rand(0.1))); for(1..$c){ print "set $n[$k]:$_ ".("x" x $s)."\n" } }
print "config resetstat\n"' | redis-cli -p 6390 >/dev/null
"""

# 3 slowlog: 임계값 1초, 기록 길이 8. replay.sh 가 앱 다섯 개의 요청을 흉내 내고, 그중 하나(무작위)가 무거운 스크립트를 돌린다.
SLOW = CLEAN + start('slowlog-log-slower-than 1000000\nslowlog-max-len 8') + r"""cat > /srv/lab/replay.sh <<'EOF'
#!/bin/sh
# 앱 다섯 개가 Redis 에 한 번씩 접속해 일하는 모의 트래픽. 각 줄: 앱 이름
n=0; heavy=$(( $(cat /srv/lab/.state) % 5 + 1 ))
while read app; do
  n=$((n+1))
  if [ $n -eq $heavy ]; then cmd='eval "local x=0 for i=1,35000000 do x=x+i end return x" 0'; else cmd="incr hits:$app"; fi
  printf 'client setname %s\nset k:%s 1\n%s\nget k:%s\n' "$app" "$app" "$cmd" "$app" | redis-cli -p 6390 >/dev/null
done < /srv/lab/apps.txt
EOF
chmod +x /srv/lab/replay.sh
od -An -N1 -tu1 /dev/urandom | tr -d ' ' > /srv/lab/.state
printf '%s\n' billing-api search-api cart-svc mailer batch-report | sort -R > /srv/lab/apps.txt
redis-cli -p 6390 slowlog reset >/dev/null
"""

# 4 연결: maxclients 20, 유휴 연결 17개(아무것도 안 보내고 붙어 있음), 일하는 앱 연결 1개(0.3초마다 PING).
CONN = CLEAN + start('maxclients 20\nsave ""') + r"""cat > /srv/lab/worker.pl <<'EOF'
use IO::Socket::INET;
my $s = IO::Socket::INET->new("127.0.0.1:6390") or die "connect";
$s->autoflush(1);
print $s "*3\r\n\$6\r\nCLIENT\r\n\$7\r\nSETNAME\r\n\$10\r\napp-worker\r\n";
while (1) {
  print $s "*1\r\n\$4\r\nPING\r\n";
  sysread($s, my $b, 100) or exit 1;
  select(undef, undef, undef, 0.3);
}
EOF
i=0; while [ $i -lt 17 ]; do setsid sh -c 'tail -f /dev/null | redis-cli -p 6390 >/dev/null 2>&1' </dev/null >/dev/null 2>&1 & i=$((i+1)); done
setsid perl /srv/lab/worker.pl </dev/null >/dev/null 2>&1 &
i=0; while [ $i -lt 50 ]; do n=$(redis-cli -p 6390 info clients | tr -d '\r' | awk -F: '$1=="connected_clients"{print $2+0}'); [ "$n" -ge 18 ] && break; sleep 0.1; i=$((i+1)); done
"""

# 5 MISCONF: 저장 디렉터리가 사라진 채로 BGSAVE 가 실패해 쓰기가 막힌 서버. 키 5개는 무작위 토큰을 가진다.
MISC = CLEAN + start('save 7200 1') + r"""t=$(date +%s%N)
for i in 1 2 3 4 5; do redis-cli -p 6390 set ord:$i "ord-$t-$i" >/dev/null; done
rm -rf /srv/lab/data
redis-cli -p 6390 bgsave >/dev/null
i=0; while [ $i -lt 50 ]; do redis-cli -p 6390 info persistence | grep -q 'rdb_last_bgsave_status:err' && break; sleep 0.1; i=$((i+1)); done
"""

# 6 volatile: maxmemory 4mb, noeviction. 영구 키 cfg:* 20개를 먼저 넣고 TTL 세션 키(sess:*)를 한도 근처까지 채운 뒤 큰 TTL 키 하나로 한도를 확실히 넘겨, 어떤 쓰기도 OOM 이 나게 한다.
EVICT = CLEAN + start('maxmemory 4mb\nmaxmemory-policy noeviction\nsave ""') + r"""perl -e 'srand(time^$$); $t=time; for(1..20){printf "set cfg:%02d tok%d-%d\n",$_,$t,int(rand(1e9))}' | redis-cli -p 6390 >/dev/null 2>&1
i=0; while [ $i -lt 100 ]; do u=$(redis-cli -p 6390 info memory | tr -d '\r' | awk -F: '$1=="used_memory"{print $2+0}'); [ "$u" -ge 3900000 ] && break; perl -e 'for(1..100){print "set sess:'$i'_$_ ".("x" x 1000)." ex 7200\n"}' | redis-cli -p 6390 >/dev/null 2>&1; i=$((i+1)); done
redis-cli -p 6390 set sess:big a ex 7200 >/dev/null; redis-cli -p 6390 setrange sess:big 400000 a >/dev/null
"""

# 7 캐시 앞세우기: 느린 리포트 생성기. 호출 기록은 calls.log, 'unknown' 은 항상 실패한다.
CACHE = CLEAN + start('save ""') + r"""date +%s%N > /srv/lab/seed
cat > /srv/lab/slow-report.sh <<'EOF'
#!/bin/sh
# 고객 번호를 받아 리포트를 만든다. 계산이 오래 걸린다(0.5초).
id="$1"
echo "$id" >> /srv/lab/calls.log
sleep 0.5
if [ "$id" = unknown ]; then echo "no such customer" >&2; exit 1; fi
n=$(printf '%s%s' "$(cat /srv/lab/seed)" "$id" | cksum | cut -d' ' -f1)
echo "report for $id"
echo "total=$n"
EOF
chmod +x /srv/lab/slow-report.sh; : > /srv/lab/calls.log
"""

b = SetBuilder(767, 'Redis 운영 손연습: 적중률 계산, 키 묶음별 메모리, slowlog 로 범인 찾기, 유휴 연결 정리, 저장 실패로 막힌 쓰기, 지워도 되는 키만 밀어내기, 느린 스크립트 앞 캐시',
               '설정 파일로 띄운 Redis 서버를 운영자의 눈으로 점검하고 고칩니다. INFO 통계로 캐시 적중률을 구하고, KEYS 없이 키 이름 묶음별 메모리 사용량을 합산하고, slowlog 기준을 낮춰 느린 명령을 보낸 앱을 찾습니다. 연결 한도가 거의 찬 서버에서 놀고 있는 연결만 정리하고, 디스크 저장 실패로 쓰기가 거부된 서버를 되살리고, 메모리가 차도 영구 키는 지키고 만료 키만 밀려나게 설정합니다. 마지막으로 느린 스크립트 앞에 Redis 캐시를 두는 셸 스크립트를 만듭니다.',
               'linux', '데이터베이스', 31, 90, '🧰',
               [{"title": "Redis 설정 (redis.conf)", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/config/"},
                {"title": "Redis 를 캐시로 쓰기 (eviction 정책)", "url": "https://redis.io/docs/latest/develop/reference/eviction/"},
                {"title": "Redis 영속성 (RDB·AOF)", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/"},
                {"title": "SLOWLOG", "url": "https://redis.io/docs/latest/commands/slowlog/"},
                {"title": "INFO", "url": "https://redis.io/docs/latest/commands/info/"}], 767)

b.use_case = 'Redis 가 느리거나 연결이 차거나 쓰기가 거부될 때, INFO·slowlog·설정으로 원인을 찾아 정리하고 다시 쓸 수 있게 할 수 있어요.'

# 1
b.nt('캐시 적중률 구하기',
     '이 서버는 `/srv/lab/redis.conf` 로 떠 있는 캐시용 Redis(포트 **6390**, `redis-cli -p 6390`)입니다. 한동안 트래픽을 받았고, 운영 보고서에 **캐시 적중률**을 적어야 합니다. 적중률은 `찾은 횟수 ÷ (찾은 횟수 + 못 찾은 횟수) × 100` 입니다.\n\n지금까지의 적중률을 **소수 첫째 자리까지 반올림**해서 `/tmp/hitrate.txt` 에 저장하세요. (숫자만, 예: `87.3`)',
     '서버가 몇 번 찾았고 몇 번 못 찾았는지 세어 두는 통계는 `INFO` 의 구역 중 하나에 있습니다. 구역 이름을 붙여 부르면 그 부분만 나옵니다.',
     "redis-cli -p 6390 info stats | grep keyspace_\nh=$(redis-cli -p 6390 info stats | tr -d '\\r' | awk -F: '$1==\"keyspace_hits\"{print $2}')\nm=$(redis-cli -p 6390 info stats | tr -d '\\r' | awk -F: '$1==\"keyspace_misses\"{print $2}')\nawk -v h=$h -v m=$m 'BEGIN{printf \"%.1f\\n\", 100*h/(h+m)}' > /tmp/hitrate.txt\ncat /tmp/hitrate.txt\n\n# keyspace_hits 는 키를 찾은 횟수, keyspace_misses 는 못 찾은 횟수. 적중률이 낮으면 캐시가 제 역할을 못 하거나 TTL 이 너무 짧다는 신호다",
     HIT, [chk('적중률이 서버 통계와 맞다', r'''h=$(redis-cli -p 6390 info stats | tr -d '\r' | awk -F: '$1=="keyspace_hits"{print $2}'); m=$(redis-cli -p 6390 info stats | tr -d '\r' | awk -F: '$1=="keyspace_misses"{print $2}'); a=$(tr -d '% \r\n' < /tmp/hitrate.txt 2>/dev/null); awk -v h="$h" -v m="$m" -v a="$a" 'BEGIN{ if (a !~ /^[0-9]+(\.[0-9]+)?$/ || h+m==0) exit 1; e=100*h/(h+m); d=a-e; if (d<0) d=-d; exit !(d<=0.3) }' ''')])

# 2
b.nt('메모리를 가장 많이 쓰는 키 묶음 찾기',
     '캐시 서버(포트 6390)의 메모리가 계속 늘고 있습니다. 키 이름은 모두 `묶음이름:번호` 모양(예: `abc:17`)이고 묶음이 다섯 개 있습니다. 키 하나가 가장 큰 묶음이 아니라, **묶음 전체**가 쓰는 메모리가 가장 큰 묶음을 찾으세요.\n\n- `/tmp/heavy.txt` : 가장 많이 쓰는 묶음 이름(콜론 앞 부분만)\n- `/tmp/heavy_bytes.txt` : 그 묶음에 속한 모든 키의 `MEMORY USAGE` 를 더한 바이트 수 (숫자만)\n\n운영 서버이므로 `KEYS` 는 쓰지 말고, 키는 하나도 지우지 마세요. (실수로 `KEYS` 를 썼다면 영구 실패로 기록되니, 이 문제의 setup 을 다시 실행해 환경을 처음 상태로 되돌리세요.)',
     '키 목록을 안전하게 훑는 방법과, 키마다 메모리를 알려 주는 명령을 이어 붙입니다. 키가 천 개가 넘으니 `redis-cli` 를 키마다 새로 실행하지 말고, 명령을 한꺼번에 흘려 넣는 방법을 생각해 보세요.',
     "redis-cli -p 6390 --scan > /tmp/keys.txt\nawk '{print \"memory usage \" $0}' /tmp/keys.txt | redis-cli -p 6390 > /tmp/sizes.txt\npaste -d' ' /tmp/keys.txt /tmp/sizes.txt | awk '{split($1,a,\":\"); t[a[1]]+=$2} END{for(p in t) print t[p], p}' | sort -rn > /tmp/by_prefix.txt\ncat /tmp/by_prefix.txt\nhead -n 1 /tmp/by_prefix.txt | awk '{print $2}' > /tmp/heavy.txt\nhead -n 1 /tmp/by_prefix.txt | awk '{print $1}' > /tmp/heavy_bytes.txt\n\n# --scan 은 SCAN 을 반복해 서버를 오래 막지 않는다. redis-cli 에 명령을 줄마다 흘려 넣으면 한 연결로 처리돼 빠르다",
     PREFIX, [chk('가장 무거운 묶음 이름이 맞다', r'''G=/srv/lab/.g2; mkdir -p $G; redis-cli -p 6390 --scan > $G/k; awk '{print "memory usage " $0}' $G/k | redis-cli -p 6390 > $G/m; paste -d' ' $G/k $G/m | awk '{split($1,a,":"); t[a[1]]+=$2} END{for(p in t) print t[p], p}' | sort -rn | head -n 1 > $G/top; p=$(awk '{print $2}' $G/top); a=$(tr -d ' \r\n:' < /tmp/heavy.txt 2>/dev/null); rm -rf $G; [ -n "$p" ] && [ "$a" = "$p" ]'''),
             chk('그 묶음의 바이트 합계가 맞다', r'''G=/srv/lab/.g2; mkdir -p $G; redis-cli -p 6390 --scan > $G/k; awk '{print "memory usage " $0}' $G/k | redis-cli -p 6390 > $G/m; paste -d' ' $G/k $G/m | awk '{split($1,a,":"); t[a[1]]+=$2} END{for(p in t) print t[p], p}' | sort -rn | head -n 1 > $G/top; s=$(awk '{print $1}' $G/top); a=$(tr -d ' \r\n' < /tmp/heavy_bytes.txt 2>/dev/null); rm -rf $G; [ -n "$s" ] && [ "$a" = "$s" ]'''),
             chk('KEYS 는 쓰지 않았고 키는 그대로다', r'''[ "$(redis-cli -p 6390 info commandstats | grep -c '^cmdstat_keys:')" = 0 ] && [ "$(redis-cli -p 6390 dbsize | tr -dc 0-9)" -ge 1200 ]''')])

# 3
b.nt('Redis 를 멈칫하게 만든 앱 찾기',
     'Redis(포트 6390)가 가끔 멈칫한다는 제보가 있지만, 지금 `slowlog` 는 비어 있습니다. 기록 기준이 너무 느슨하게 잡혀 있기 때문입니다. `/srv/lab/replay.sh` 는 다섯 개 앱이 각자 Redis 에 접속해 일하는 모습을 한 번 재현합니다(앱은 접속하자마자 자기 이름을 서버에 알립니다).\n\n기준을 낮추고 재현해서, **느린 명령을 보낸 앱의 이름**을 `/tmp/slow_app.txt` 에 저장하세요. (이름만)',
     '느린 명령이 기록되는 기준은 서버 설정 하나로 바뀌고, 단위에 주의하세요. 기록 한 건에는 명령 말고도 누가 보냈는지 알 수 있는 항목이 들어 있습니다. 기준을 너무 낮추면 기록이 금방 밀려납니다.',
     "redis-cli -p 6390 config get slowlog-log-slower-than slowlog-max-len\nredis-cli -p 6390 config set slowlog-log-slower-than 10000   # 마이크로초, 10 밀리초\nsh /srv/lab/replay.sh\nredis-cli -p 6390 slowlog get 8\nredis-cli -p 6390 slowlog get 8 | awk '/^local x=0/{getline; getline; getline; print}' > /tmp/slow_app.txt\ncat /tmp/slow_app.txt\n\n# 항목: 번호, 시각, 걸린 시간(마이크로초), 명령과 인자, 보낸 주소, 클라이언트 이름 순. 기준을 0 으로 두면 모든 명령이 기록돼 slowlog-max-len(8) 만큼만 남고 범인이 밀려날 수 있다",
     SLOW, [chk('slowlog 기준을 낮추고 재현해 기록이 남았다', r'''t=$(redis-cli -p 6390 config get slowlog-log-slower-than | tail -n 1 | tr -dc 0-9); [ -n "$t" ] && [ "$t" -lt 1000000 ] && redis-cli -p 6390 slowlog get 128 | grep -q '^local x=0 for i=1,' '''),
            chk('느린 명령을 보낸 앱 이름이 맞다', r'''G=/srv/lab/.g3; mkdir -p $G; redis-cli -p 6390 slowlog get 128 > $G/sl; awk '/^local x=0 for i=1,/{getline; getline; getline; print}' $G/sl | sort -u > $G/n; c=$(wc -l < $G/n | tr -d ' '); n=$(cat $G/n); a=$(tr -d ' \r\n' < /tmp/slow_app.txt 2>/dev/null); rm -rf $G; [ "$c" = 1 ] && [ -n "$a" ] && [ "$a" = "$n" ]''')])

# 4
b.nt('연결 한도가 거의 찬 Redis: 놀고 있는 연결만 정리하기',
     'Redis(포트 6390)는 동시 연결을 20개까지만 받는데(`maxclients 20`), 앱에서 가끔 새 연결이 거부된다는 제보가 있습니다. 지금 연결 대부분은 **아무 일도 하지 않고 붙어만 있는** 것으로 보입니다. 일하는 앱 연결 하나(이름 `app-worker`)는 계속 요청을 보내고 있습니다.\n\n- 한도(`maxclients`)는 **올리지 마세요**.\n- **5초 이상** 놀고 있는 연결은 서버가 알아서 끊게 하세요.\n- 지금 쌓여 있는 놀고 있는 연결도 모두 사라져야 하고, `app-worker` 연결은 **끊기면 안 됩니다**.',
     '연결 목록에서 각 연결의 유휴 시간을 볼 수 있습니다. 서버 설정 중에 "아무 요청이 없는 연결을 몇 초 뒤에 닫을지"를 정하는 항목이 있고, 값이 0 이면 끊지 않습니다. 설정을 바꾸면 이미 놀고 있는 연결도 대상이 됩니다.',
     "redis-cli -p 6390 info clients | grep connected_clients\nredis-cli -p 6390 client list | awk '{print $2, $4, $5, $8}' | head -n 5   # addr, name, age, idle\nredis-cli -p 6390 config set timeout 5\nsleep 3\nredis-cli -p 6390 info clients | grep connected_clients\nredis-cli -p 6390 client list | grep -c app-worker\n\n# timeout 은 초 단위, 0 이면 끊지 않는다. 일하는 연결은 요청마다 유휴 시간이 0 으로 돌아가 끊기지 않는다. CLIENT KILL TYPE normal 로 전부 끊으면 app-worker 도 끊긴다",
     CONN, [chk('놀고 있는 연결을 서버가 끊도록 설정했고 한도는 그대로다', r'''t=$(redis-cli -p 6390 config get timeout | tail -n 1 | tr -dc 0-9); m=$(redis-cli -p 6390 config get maxclients | tail -n 1 | tr -dc 0-9); [ -n "$t" ] && [ "$t" -ge 1 ] && [ "$t" -le 5 ] && [ "$m" = 20 ]'''),
            chk('쌓여 있던 놀고 있는 연결이 사라졌다', r'''i=0; while [ $i -lt 35 ]; do n=$(redis-cli -p 6390 info clients | tr -d '\r' | awk -F: '$1=="connected_clients"{print $2+0}'); [ -n "$n" ] && [ "$n" -le 3 ] && exit 0; sleep 0.2; i=$((i+1)); done; exit 1'''),
            chk('일하는 앱 연결은 살아 있다', r'''redis-cli -p 6390 client list | grep -q 'name=app-worker ' ''')])

# 5
b.nt('읽기는 되는데 쓰기만 거부되는 Redis',
     'Redis(포트 6390, 설정은 `/srv/lab/redis.conf`)에서 `GET` 은 되는데 `SET` 같은 **쓰기 명령은 오류로 거부**됩니다. 서버 로그는 `/srv/lab/redis.log` 에 있습니다. 원인을 찾아 고치세요.\n\n- 서버를 **재시작하지 마세요** (데이터 `ord:1` ~ `ord:5` 는 메모리에만 있습니다).\n- 거부를 일으키는 **안전장치를 꺼서 넘기지 마세요**. 저장이 실제로 다시 되어야 합니다.\n- 끝나면 새 키를 쓸 수 있고, 지금 데이터를 스냅샷 파일로 저장할 수 있어야 합니다.',
     '오류 메시지와 서버 로그를 먼저 읽으세요. 서버가 스냅샷을 쓰는 위치는 설정 값으로 알 수 있고, 서버는 시작할 때 그 위치로 들어가 있는 상태라는 점을 떠올려 보세요.',
     "redis-cli -p 6390 set probe 1        # 오류 메시지 읽기\ntail -n 5 /srv/lab/redis.log\nredis-cli -p 6390 config get dir\nls -ld /srv/lab/data\nmkdir -p /srv/lab/data\nredis-cli -p 6390 config set dir /srv/lab/data\nredis-cli -p 6390 bgsave\nsleep 1\nredis-cli -p 6390 info persistence | grep rdb_last_bgsave_status\nredis-cli -p 6390 set probe 1\n\n# 폴더만 다시 만들면 부족하다: 서버는 시작할 때 그 폴더 안으로 들어가 있어서, 지워졌다 다시 만든 폴더는 다른 폴더다. CONFIG SET dir 로 다시 지정해야 한다. stop-writes-on-bgsave-error 를 no 로 바꾸면 쓰기는 되지만 저장 실패를 모르고 지나가게 된다",
     MISC, [chk('새 키를 쓸 수 있다', r'''k=probe_$(date +%s%N); r=$(redis-cli -p 6390 set $k ok); redis-cli -p 6390 del $k >/dev/null; [ "$r" = OK ]'''),
            chk('저장 실패를 무시하게 바꾸지 않았고 스냅샷이 실제로 만들어진다', r'''[ "$(redis-cli -p 6390 config get stop-writes-on-bgsave-error | tail -n 1)" = yes ] || exit 1; t0=$(date +%s); redis-cli -p 6390 bgsave >/dev/null 2>&1; i=0; while [ $i -lt 40 ]; do p=$(redis-cli -p 6390 info persistence | tr -d '\r'); echo "$p" | grep -q 'rdb_bgsave_in_progress:0' && echo "$p" | grep -q 'rdb_last_bgsave_status:ok' && break; sleep 0.2; i=$((i+1)); done; [ $i -lt 40 ] || exit 1; d=$(redis-cli -p 6390 config get dir | tail -n 1); f=$(redis-cli -p 6390 config get dbfilename | tail -n 1); [ -s "$d/$f" ] && [ "$(stat -c %Y "$d/$f")" -ge "$t0" ]'''),
            chk('원래 있던 키 5개가 그대로다', r'''t=$(redis-cli -p 6390 get ord:1 | sed -n 's/^ord-\([0-9]*\)-1$/\1/p'); [ -n "$t" ] || exit 1; for i in 1 2 3 4 5; do [ "$(redis-cli -p 6390 get ord:$i)" = "ord-$t-$i" ] || exit 1; done''')])

# 6
b.nt('메모리가 차면 쓰기가 막히는 캐시: 지워도 되는 키만 밀려나게',
     '캐시 Redis(포트 6390, 설정 `/srv/lab/redis.conf`, `maxmemory 4mb`)가 가득 차서 새 키를 쓰면 오류가 납니다. 이 서버에는 두 종류의 키가 있습니다.\n\n- `cfg:01` ~ `cfg:20` : 만료 없이 **영구 보관**하는 설정 값. 어떤 경우에도 지워지면 안 됩니다.\n- `sess:*` : 만료 시간(TTL)이 걸린 세션 캐시. 공간이 모자라면 밀려나도 됩니다.\n\n메모리가 차도 새 키 쓰기가 계속 **성공**하고, 밀려나는 것은 **만료 시간이 있는 키뿐**이게 설정하세요. `maxmemory` 는 그대로 두고, **서버를 다시 시작해도 같은 동작**이 되도록 설정 파일에도 반영하세요. (서버는 재시작하지 마세요. 데이터는 메모리에만 있습니다.)',
     '메모리가 찼을 때 어떤 키를 밀어낼지는 정책 하나로 정하고, 정책 이름에 "모든 키"를 대상으로 하는 계열과 "만료가 설정된 키"만 대상으로 하는 계열이 있습니다. 실행 중인 서버의 변경을 시작 때 읽은 파일에 되돌려 쓰는 방법도 있습니다.',
     "redis-cli -p 6390 set probe 1              # 오류 확인\nredis-cli -p 6390 config get maxmemory-policy\nredis-cli -p 6390 config set maxmemory-policy volatile-lru\nredis-cli -p 6390 config rewrite\ngrep maxmemory /srv/lab/redis.conf\nredis-cli -p 6390 set probe 1\nredis-cli -p 6390 info stats | grep evicted_keys\n\n# volatile-* 는 TTL 이 있는 키만 밀어내고, allkeys-* 는 모든 키를 대상으로 해서 cfg:* 도 지워질 수 있다. 밀어낼 TTL 키가 하나도 없으면 volatile-* 정책은 noeviction 처럼 OOM 오류를 낸다. 설정 파일을 직접 고쳐도 되지만 지금 서버에도 CONFIG SET 으로 같이 반영해야 한다",
     EVICT, [chk('정책이 TTL 있는 키만 대상으로 하고 설정 파일에도 있다', r'''p=$(redis-cli -p 6390 config get maxmemory-policy | tail -n 1); f=$(grep -v '^[[:space:]]*#' /srv/lab/redis.conf | awk 'tolower($1)=="maxmemory-policy"{v=tolower($2)} END{print v}'); case "$p" in volatile-*) ;; *) exit 1;; esac; case "$f" in volatile-*) exit 0;; *) exit 1;; esac'''),
            chk('maxmemory 는 그대로다', r'''[ "$(redis-cli -p 6390 config get maxmemory | tail -n 1)" = 4194304 ]'''),
            chk('메모리가 계속 차도 쓰기가 성공하고 cfg 키는 그대로다', r'''G=/srv/lab/.g6; mkdir -p $G; n=$(redis-cli -p 6390 --scan --pattern 'cfg:*' | wc -l | tr -d ' '); [ "$n" = 20 ] || { rm -rf $G; exit 1; }; for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20; do echo "$(redis-cli -p 6390 ttl cfg:$i) $(redis-cli -p 6390 get cfg:$i)"; done > $G/before; perl -e 'for(1..8000){print "set tmp:$_ ".("y" x 1000)." ex 600\n"}' | redis-cli -p 6390 > $G/out 2>&1; e=$(grep -c -E 'OOM|ERR' $G/out); for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20; do echo "$(redis-cli -p 6390 ttl cfg:$i) $(redis-cli -p 6390 get cfg:$i)"; done > $G/after; cmp -s $G/before $G/after; r=$?; ok=$(grep -c -v '^-1 tok' $G/after); rm -rf $G; [ "$e" = 0 ] && [ "$r" = 0 ] && [ "$ok" = 0 ]''')])

# 7
b.nt('느린 리포트 스크립트 앞에 Redis 캐시 두기',
     '`/srv/lab/slow-report.sh 고객번호` 는 리포트(두 줄)를 만드는데 매번 오래 걸리고, 같은 고객을 반복해서 요청하는 일이 많습니다. 그 앞에 Redis(포트 6390)를 캐시로 두는 스크립트 **`/srv/lab/cached-report.sh`** 를 만드세요. 실행해서 쓸 수 있어야 하고 `/srv/lab/cached-report.sh 고객번호` 로 부릅니다.\n\n- 출력은 `slow-report.sh` 와 똑같아야 합니다.\n- 같은 고객을 다시 부르면 `slow-report.sh` 를 **다시 실행하지 않고** Redis 에서 가져옵니다. 고객이 다르면 각각 만듭니다.\n- Redis 에 넣는 값(문자열 키, `GET` 으로 읽히는 값)은 **최대 5분(300초) 안에 만료**되어야 합니다.\n- `slow-report.sh` 가 **실패**하면(예: 고객번호 `unknown`) 실패한 채로 끝내고(종료 코드 0 이 아님), 그 결과를 **캐시하지 마세요**. 다시 부르면 다시 시도해야 합니다.',
     '캐시에 먼저 물어보고, 없을 때만 원본을 실행하는 흐름입니다. 값과 만료 시간을 한 번에 저장하는 방법이 있습니다. 원본 스크립트가 성공했는지 확인한 뒤에만 저장하세요.',
     "cat > /srv/lab/cached-report.sh <<'EOF'\n#!/bin/sh\nid=\"$1\"\nr=\"redis-cli -p 6390\"\nval=$($r get \"report:$id\")\nif [ -n \"$val\" ]; then printf '%s\\n' \"$val\"; exit 0; fi\nout=$(/srv/lab/slow-report.sh \"$id\") || exit 1\n$r setex \"report:$id\" 120 \"$out\" >/dev/null\nprintf '%s\\n' \"$out\"\nEOF\nchmod +x /srv/lab/cached-report.sh\n/srv/lab/cached-report.sh 1001; /srv/lab/cached-report.sh 1001\ncat /srv/lab/calls.log\n\n# 원본이 실패했을 때 exit 1 로 빠져 저장하지 않는다. 실패까지 캐시하면 고친 뒤에도 만료될 때까지 계속 실패가 돌아온다",
     CACHE, [chk('같은 고객은 원본을 한 번만 실행하고 출력이 같으며, 캐시 값이 5분 안에 만료된다', r'''G=/srv/lab/.g7; mkdir -p $G; a=c$(date +%s%N); b=d$(date +%s%N); ea=$(/srv/lab/slow-report.sh $a); eb=$(/srv/lab/slow-report.sh $b); : > /srv/lab/calls.log; o1=$(timeout 8 /srv/lab/cached-report.sh $a 2>/dev/null); o2=$(timeout 8 /srv/lab/cached-report.sh $a 2>/dev/null); o3=$(timeout 8 /srv/lab/cached-report.sh $b 2>/dev/null); ca=$(grep -cx $a /srv/lab/calls.log); cb=$(grep -cx $b /srv/lab/calls.log); redis-cli -p 6390 --scan > $G/k; f=; while read k; do v=$(redis-cli -p 6390 get "$k" 2>/dev/null); if [ "$v" = "$ea" ]; then t=$(redis-cli -p 6390 ttl "$k"); [ "$t" -gt 0 ] && [ "$t" -le 300 ] && f=1; fi; done < $G/k; rm -rf $G; [ -n "$ea" ] && [ "$o1" = "$ea" ] && [ "$o2" = "$ea" ] && [ "$o3" = "$eb" ] && [ "$ca" = 1 ] && [ "$cb" = 1 ] && [ -n "$f" ]'''),
            chk('실패한 결과는 캐시하지 않고 실패로 끝낸다', r''': > /srv/lab/calls.log; timeout 8 /srv/lab/cached-report.sh unknown >/srv/lab/.g7o 2>/dev/null; r1=$?; timeout 8 /srv/lab/cached-report.sh unknown >/dev/null 2>&1; r2=$?; c=$(grep -cx unknown /srv/lab/calls.log); o=$(cat /srv/lab/.g7o); rm -f /srv/lab/.g7o; [ "$r1" != 0 ] && [ "$r2" != 0 ] && [ "$c" = 2 ] && [ -z "$o" ]''')])

# 8
b.choice('RDB 저장 중에 프로세스가 죽었어요',
         '물리 메모리가 8GB 인 서버에서 Redis `maxmemory` 를 7.5GB 로 잡고 `save` 설정으로 RDB 스냅샷을 만들고 있습니다. 쓰기가 많은 시간대에 스냅샷을 만들던 중 운영체제가 Redis 를 강제로 종료(OOM kill)했습니다. 가장 알맞은 설명과 대응은?',
         '스냅샷은 서버가 자식 프로세스를 만들어 그 자식이 파일에 쓰는 방식입니다. 그동안 부모는 쓰기를 계속 받습니다.',
         ['저장 중 쓰기로 메모리가 복사돼 늘어나니 maxmemory 에 여유를 둔다', 'maxmemory 는 RDB 파일 크기만 제한하니 한도를 더 올려 준다', '스냅샷은 데이터를 통째로 두 배 복제하니 AOF 를 끄면 해결된다', '저장 중에는 eviction 이 멈추니 noeviction 으로 바꿔 준다'], 0,
         'BGSAVE 는 fork 로 자식을 만들고, 부모와 자식이 메모리를 나눠 쓰다가 부모가 쓰기를 하면 바뀐 페이지가 복사됩니다(copy-on-write). 이 복사분은 `maxmemory` 에 포함되지 않아서 쓰기가 몰리면 실제 사용량이 한도보다 크게 늘 수 있고, 물리 메모리가 모자라면 OOM kill 이 일어납니다. 그래서 `maxmemory` 를 물리 메모리보다 넉넉히 낮게 잡고(쓰기 비율이 높을수록 더 많이), 필요하면 `vm.overcommit_memory=1` 도 함께 봅니다. 한도를 올리면 오히려 악화되고, AOF 재작성도 같은 fork 방식이라 끄는 것이 해법이 아닙니다.')

# 9
b.fill('수정한 설정을 파일에 남기기',
       '실행 중인 서버에 `CONFIG SET` 으로 바꾼 값을 **서버가 시작할 때 읽은 설정 파일에 되돌려 쓰는** 명령을 완성하세요.',
       '`CONFIG` 의 하위 명령 중 파일을 다시 쓰는 것입니다.',
       'redis-cli config {0}', ['REWRITE', 'SAVE', 'RESETSTAT', 'FLUSH', 'RELOAD'], [0],
       '`CONFIG REWRITE` 는 서버가 시작할 때 쓴 설정 파일에, 지금 적용된 값을 반영해 다시 씁니다(파일에 없던 항목은 추가). `CONFIG SET` 만 하면 재시작 때 사라집니다. `SAVE` 는 설정 명령이 아니라 RDB 저장 명령이고, `CONFIG RESETSTAT` 은 INFO 의 통계 숫자를 0 으로 되돌립니다. `FLUSH`·`RELOAD` 라는 `CONFIG` 하위 명령은 없습니다.')

# 10
b.order('운영 중인 Redis 설정을 안전하게 바꾸는 순서',
        '운영 중인 캐시 Redis 의 설정 하나를 바꿉니다. 바꾸기 전에 지금 값을 기록해 두고, 바꾼 값은 실제 동작으로 확인한 뒤에만 설정 파일에 저장하며, 재시작해도 유지되는지의 확인은 파일에 저장한 뒤에 합니다. 올바른 순서로 놓으세요.',
        '각 단계가 무엇을 전제로 하는지 생각해 보세요.',
        ['INFO 나 실제 요청으로 원하는 대로 동작이 바뀌었는지 확인한다', 'CONFIG GET 으로 지금 값을 읽어 기록해 둔다', '점검 시간에 재시작해서 같은 값이 유지되는지 확인한다', 'CONFIG SET 으로 새 값을 적용한다', 'CONFIG REWRITE 로 설정 파일에 반영한다'], [1, 3, 0, 4, 2],
        '먼저 지금 값을 기록해 둬야 문제가 생길 때 되돌릴 수 있습니다. `CONFIG SET` 은 재시작 없이 바로 적용되니 동작을 확인하고, 마음에 들 때만 `CONFIG REWRITE` 로 파일에 남깁니다. 확인 없이 파일부터 고치면 잘못된 값이 다음 재시작 때 장애로 터집니다. 마지막으로 점검 시간에 재시작해 파일 내용이 의도대로 반영됐는지 봅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 찾은 횟수(keyspace_hits)와 못 찾은 횟수(keyspace_misses)를 본다
redis-cli -p 6390 info stats | grep keyspace_

''' + EX + '''# 찾은 횟수 ÷ 전체 × 100 을 소수 첫째 자리까지 구한다 (계산기로 구해 echo 로 적어도 된다)
awk 'BEGIN { printf "%.1f\\n", 876 / (876 + 278) * 100 }' > /tmp/hitrate.txt
cat /tmp/hitrate.txt

# 적중률이 낮으면 캐시가 제 역할을 못 하거나 TTL 이 너무 짧다는 신호다''',
    2: '''# 묶음 이름 다섯 개를 알아낸다. --scan 은 조금씩 훑어서 서버를 오래 막지 않는다
redis-cli -p 6390 --scan | cut -d: -f1 | sort | uniq -c

''' + EX + '''# 묶음마다: 키 이름 앞에 'memory usage ' 를 붙여 redis-cli 에 한꺼번에 흘려 넣고, 나온 숫자를 더한다
for g in ev sess tok geo rank; do
  echo $g
  redis-cli -p 6390 --scan --pattern "$g:*" | sed 's/^/memory usage /' | redis-cli -p 6390 | awk '{ s += $1 } END { print s }'
done

# 합이 가장 큰 묶음의 이름과 바이트 수를 적는다
echo ev > /tmp/heavy.txt
echo 189904 > /tmp/heavy_bytes.txt

# 키 개수가 많은 묶음이 꼭 가장 큰 것은 아니다. redis-cli 에 명령을 줄마다 흘려 넣으면 한 연결로 처리돼 빠르다''',
    3: '''# 지금 기준(마이크로초)과 남길 개수를 본다
redis-cli -p 6390 config get 'slowlog*'

# 기준을 10 밀리초(10000 마이크로초)로 낮추고 재현한다
redis-cli -p 6390 config set slowlog-log-slower-than 10000
sh /srv/lab/replay.sh

# 한 건은 번호, 시각, 걸린 시간, 명령과 인자, 보낸 주소, 앱 이름 순으로 나온다
redis-cli -p 6390 slowlog get

''' + EX + '''# 걸린 시간이 유난히 큰 건의 마지막 줄이 앱 이름이다
echo search-api > /tmp/slow_app.txt

# 기준을 0 으로 두면 모든 명령이 기록돼 slowlog-max-len 만큼만 남고 범인이 밀려날 수 있다''',
})

if __name__ == '__main__':
    preview(b)
