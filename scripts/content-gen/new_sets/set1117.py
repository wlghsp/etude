import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1117: 시스템 설계 단원 78(수평 확장과 상태) 실습 4 — 1077 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터) + 결정 카드 "계속 (겹침 피해 천천히)". 단원 78 은 실습 26.5%(829·834·1077 의 9문제).
# 비교한 세트: 785·830(퀴즈: 실시간 연결·로컬 캐시), 829·834·1077(세션·예약 작업·연결 풀·해시 링·업로드), 591·63(leastconn 은 퀴즈만),
#   1111(소켓으로 서버 하나 maint), 1053(Pub/Sub 구독 수 세기), 1025(HAProxy cookie·redispatch). 겹치지 않게:
#   오래 붙어 있는 연결에서 roundrobin → leastconn, 오래 붙은 연결을 끊지 않고 서버 추가(-sf), 서버마다 어긋난 설정 찾기(일부러 다른 파일은 두고),
#   구독이 끊긴 서버 하나 때문에 캐시 무효화가 안 닿는 상황을 다룬다.
# 샌드박스 linux-db(etude-linux + MariaDB, redis 6.0, haproxy 2.4, socat, perl). 학습자는 root. 정답은 /srv/.lab* (위협 모델 안). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

# 연결을 받으면 서버 이름 한 줄을 보내고, 손님이 끊을 때까지 연결을 붙들고 있는 백엔드(실시간 연결 흉내)
SRV_PL = r"""use strict; use IO::Socket::INET; $SIG{CHLD} = 'IGNORE';
my ($port, $name) = @ARGV;
my $s = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $port, Listen => 256, ReuseAddr => 1) or die "bind $port: $!";
while (1) { my $c = $s->accept or next;
  if (!fork) { close $s; syswrite($c, "$name\n"); while (sysread($c, my $b, 512)) {} exit 0 }
  close $c }
"""

# hold.pl 포트 개수 초 [끊김기록파일]: 연결을 하나씩 열어 받은 서버 이름을 한 줄씩 찍고, 정한 시간 동안 붙들고 있는다
HOLD_PL = r"""use strict; use IO::Socket::INET; use IO::Select; $| = 1;
my ($port, $n, $secs, $log) = @ARGV; my $sel = IO::Select->new;
for (1 .. $n) {
  my $c = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => $port, Timeout => 2) or do { print "fail\n"; next };
  my $l = ''; my $ch; while (sysread($c, $ch, 1) && $ch ne "\n") { $l .= $ch }
  print(($l eq '' ? 'none' : $l), "\n"); $sel->add($c);
}
my $end = time + $secs;
while (time < $end) {
  for my $c ($sel->can_read(0.5)) {
    if (!sysread($c, my $b, 64)) { $sel->remove($c); if ($log) { open my $f, '>>', $log; print $f "closed\n"; close $f } }
  }
}
"""

COMMON = r'''pkill -9 -x haproxy 2>/dev/null; pkill -f '^perl /srv/(lab|app)/' 2>/dev/null
redis-cli -p 7820 shutdown nosave >/dev/null 2>&1; sleep 0.3
rm -rf /srv/haproxy /srv/lab /srv/app /srv/cache /srv/.lab* /tmp/drift.txt; mkdir -p /srv/haproxy /srv/lab
'''

def setup(body, cfg=None, post=''):
    s = put('/srv/.lab_c.sh', COMMON + body)
    s += '; sh /srv/.lab_c.sh; rc=$?; rm -f /srv/.lab_c.sh'
    if cfg:
        s += '; ' + put(C, cfg) + f'; haproxy -D -f {C} -p /run/haproxy.pid; sleep 1'
    return s + ('; ' + post if post else '') + '; exit $rc'

def backends(names):
    s = put('/srv/lab/srv.pl', SRV_PL) + '\n' + put('/srv/lab/hold.pl', HOLD_PL) + '\n'
    for i, n in enumerate(names):
        s += f"(setsid perl /srv/lab/srv.pl {7811 + i} {n} </dev/null >/dev/null 2>&1 &)\n"
    s += "sleep 0.5\n"
    return s

def cfg(balance, names):
    return (f"global\n    stats socket {SOCK} mode 600 level admin\n"
            "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 1h\n    timeout server 1h\n"
            "frontend ws\n    bind 127.0.0.1:7810\n    default_backend ws\n"
            f"backend ws\n    balance {balance}\n"
            + ''.join(f"    server {n} 127.0.0.1:{7811 + i}\n" for i, n in enumerate(names)))

def sock(cmd):
    return f'echo "{cmd}" | socat stdio {SOCK} >/dev/null'

b = SetBuilder(1117, '연결을 끊지 않고 서버 늘리기 실습: 오래 붙는 연결 나누기, 연결을 끊지 않고 서버 더하기, 서버마다 어긋난 설정, 무효화가 안 닿는 서버',
               '실시간 알림처럼 한번 붙으면 오래 가는 연결이 있는 서비스를 진짜 HAProxy 로 늘려 봅니다. 새로 붙인 서버가 놀지 않게 나누는 방식을 바꾸고, '
               '이미 붙은 연결을 끊지 않고 서버를 더하고, 같아야 할 서버 설정 중 어긋난 하나를 찾아 맞추고, 캐시 무효화 구독이 끊긴 서버를 찾아 되살립니다.',
               'linux-db', '시스템 설계', 78, 0, '📡',
               [{"title": "HAProxy 2.4: balance", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-balance"},
                {"title": "HAProxy management: reloading (-sf)", "url": "https://docs.haproxy.org/2.4/management.html#4"},
                {"title": "HAProxy Runtime API", "url": "https://docs.haproxy.org/2.4/management.html#9.3"},
                {"title": "Redis Pub/Sub", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"}], 1117)
b.use_case = '실시간 연결 서버를 늘렸는데 새 서버만 한가하거나, 배포 때마다 연결이 한꺼번에 끊기거나, 서버 하나만 옛 값을 보여 줄 때 바로 고칠 수 있어요.'

# ---------- 1 오래 붙는 연결은 leastconn
b.nt('새로 붙인 서버 c 만 한가하다: 오래 붙는 연결 나누기',
     '실시간 알림 서버 a·b 에는 손님 연결이 한번 붙으면 몇 시간씩 유지됩니다. 서버 c 를 새로 붙였는데 HAProxy(`' + C + '`, 프런트 127.0.0.1:7810)가 '
     '**새 연결도 a·b·c 에 똑같이 번갈아** 나눠서, 이미 연결이 가득한 a·b 는 계속 무겁고 c 만 한가합니다.\n\n'
     '백엔드 `ws` 의 나누기 방식을 바꿔 **새 연결이 지금 연결이 가장 적은 서버로** 가게 하고, HAProxy 가 바뀐 설정을 쓰게 하세요. '
     '관리 소켓(`stats socket`) 줄은 그대로 두세요.\n\n'
     '`perl /srv/lab/hold.pl 7810 개수 초` 는 연결을 그 개수만큼 열어 붙은 서버 이름을 찍고 그 시간 동안 붙들고 있습니다.',
     '`balance` 에는 `roundrobin`(순서대로), `leastconn`(지금 연결이 가장 적은 서버), `source`(출발지 해시) 등이 있습니다. 서버별 지금 연결 수는 '
     f'`echo "show stat" | socat stdio {SOCK} | cut -d, -f1,2,5` 의 scur 칸으로 봅니다. 설정을 고친 뒤 `haproxy -c -f` 로 검사하고 `-sf` 로 다시 읽습니다.',
     f"sed -i 's/^    balance roundrobin/    balance leastconn/' {C}\n"
     f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\n\n"
     "# 확인: c 를 잠깐 빼고 8개를 a·b 에 붙여 둔 뒤 c 를 넣고 4개를 더 연다 → 4개 모두 c\n"
     f"echo 'disable server ws/c' | socat stdio {SOCK}\n"
     "perl /srv/lab/hold.pl 7810 8 6 > /tmp/old.txt & sleep 1.5\n"
     f"echo 'enable server ws/c' | socat stdio {SOCK}\n"
     "perl /srv/lab/hold.pl 7810 4 0; wait\n\n"
     "# roundrobin 은 연결이 얼마나 오래 남는지 모른다. 요청이 짧으면 고르게 나뉘지만, 몇 시간 가는 연결은 먼저 붙은 서버에 쌓인다\n"
     "# leastconn 은 지금 연결 수를 보고 고르므로 새 서버가 다른 서버만큼 찰 때까지 새 연결을 먼저 받는다",
     setup(backends('abc'), cfg('roundrobin', 'abc')),
     [chk('설정에서 ws 가 연결이 가장 적은 서버를 고르고, 설정이 올바르다',
          f'haproxy -c -q -f {C} && awk \'/^backend ws/{{w=1;next}} /^[a-z]/{{w=0}} w && $1=="balance"{{b=$2}} END{{exit b!="leastconn"}}\' {C} && grep -q "^ *stats socket {SOCK}" {C}'),
      chk('a·b 에 연결이 붙어 있을 때 새 연결 4개가 모두 c 로 간다',
          'i=0; while [ "$(ps -eo stat=,comm= | awk \'$2=="haproxy" && $1!~/^Z/\' | wc -l)" -gt 1 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
          f'{sock("enable server ws/c")}; {sock("disable server ws/c")} || exit 1; : > /tmp/.g1; perl /srv/lab/hold.pl 7810 8 5 >> /tmp/.g1 2>/dev/null & '
          'i=0; while [ "$(wc -l < /tmp/.g1)" -lt 8 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
          f'{sock("enable server ws/c")}; o=$(perl /srv/lab/hold.pl 7810 4 0); wait; '
          '[ "$(grep -c "^[ab]$" /tmp/.g1)" = 8 ] && [ "$(echo "$o" | grep -c "^c$")" = 4 ]')])

# ---------- 2 붙은 연결을 끊지 않고 서버 더하기
b.nt('붙어 있는 연결을 끊지 않고 서버 d 를 더하기',
     '지난번에 서버를 더하면서 HAProxy 를 껐다 켜자, 붙어 있던 실시간 연결이 한꺼번에 끊기고 수천 명이 동시에 다시 붙는 폭주가 났습니다.\n\n'
     '지금 손님 연결 9개가 a·b·c 에 붙어 있습니다(끊기면 `/srv/lab/closed.log` 에 한 줄씩 남습니다). 이미 떠 있는 서버 d(127.0.0.1:7814)를 '
     f'백엔드 `ws` 에 `server d 127.0.0.1:7814` 로 더하고, **붙어 있는 연결은 하나도 끊지 않으면서** 새 연결이 d 로도 가게 하세요. '
     '손님 연결을 들고 있는 프로세스는 건드리지 마세요.',
     '`haproxy -sf 옛PID` 는 새 프로세스를 띄우고 옛 프로세스에게 "새 연결은 그만 받고, 붙은 연결이 끝나면 나가라" 고 알립니다. '
     '`-st` 나 `kill`, `pkill` 은 옛 프로세스를 바로 끝내 붙은 연결도 끊습니다. 새 프로세스의 연결 수는 0 부터 시작합니다.',
     f"sed -i '/^    server c /a\\    server d 127.0.0.1:7814' {C}\n"
     f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\n"
     "pgrep -a haproxy                # 옛 프로세스는 붙은 연결 9개를 들고 남아 있다\n"
     "perl /srv/lab/hold.pl 7810 4 0  # 새 연결은 새 프로세스가 받아 d 에도 간다\n"
     "cat /srv/lab/closed.log         # 비어 있어야 한다\n\n"
     "# 옛 프로세스는 마지막 연결이 끝날 때까지 남는다. 몇 시간짜리 연결이면 global 의 hard-stop-after 로 끝나는 시각을 정하고,\n"
     "# 그때는 끊긴 손님이 한꺼번에 몰리지 않게 클라이언트가 무작위로 늦춰 다시 붙게 한다",
     setup(backends('abcd'), cfg('leastconn', 'abc'),
           post="(setsid perl /srv/lab/hold.pl 7810 9 3600 /srv/lab/closed.log > /srv/lab/users.txt 2>/dev/null </dev/null &); "
                "i=0; while [ \"$(grep -c '^[abc]$' /srv/lab/users.txt 2>/dev/null)\" != 9 ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; "
                "[ \"$(grep -c '^[abc]$' /srv/lab/users.txt)\" = 9 ] || rc=1; "
                ": > /srv/lab/closed.log; pgrep -f '^perl /srv/lab/hold.pl 7810 9 3600' > /srv/.lab_holder"),
     [chk('설정에 d 가 있고 새 연결이 d 로도 간다',
          f'haproxy -c -q -f {C} && grep -q "^ *server d 127.0.0.1:7814" {C} && sleep 0.5 && perl /srv/lab/hold.pl 7810 4 0 | grep -q "^d$"'),
      chk('붙어 있던 손님 연결 9개가 하나도 끊기지 않았다',
          'p=$(cat /srv/.lab_holder) && [ -n "$p" ] && [ -r /proc/$p/status ] && ! grep -q "^State:.*Z" /proc/$p/status && [ ! -s /srv/lab/closed.log ] && [ "$(grep -c "^[abc]$" /srv/lab/users.txt)" = 9 ]')])

# ---------- 3 서버마다 어긋난 설정
DRIFT = r'''mkdir -p /srv/app
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
S=$(echo a b c | cut -d' ' -f$((r % 3 + 1))); F=$((r / 3 % 3))
for s in a b c; do
  d=/srv/app/$s/conf; mkdir -p $d
  printf 'server:\n  port: 8080\n  read_timeout: 30s\n  write_timeout: 30s\nupstream:\n  orders: http://orders.internal:9000\n  retries: 2\n' > $d/app.yml
  printf 'FEATURE_NEW_CHECKOUT=on\nFEATURE_COUPON_V2=off\nFEATURE_LIVE_STOCK=on\n' > $d/features.env
  printf 'max_conn 200\nrate_per_ip 50\nupload_max_mb 20\n' > $d/limits.conf
  printf 'NODE_ID=%s\nNODE_ZONE=zone-%s\n' $s $s > $d/node.env
done
md5sum /srv/app/a/conf/app.yml /srv/app/a/conf/features.env /srv/app/a/conf/limits.conf | cut -d' ' -f1 > /srv/.lab_good
d=/srv/app/$S/conf
case $F in
  0) sed -i 's/read_timeout: 30s/read_timeout: 3s/' $d/app.yml; f=app.yml ;;
  1) sed -i 's/FEATURE_COUPON_V2=off/FEATURE_COUPON_V2=on/' $d/features.env; f=features.env ;;
  2) sed -i 's/rate_per_ip 50/rate_per_ip 500/' $d/limits.conf; f=limits.conf ;;
esac
touch -r /srv/app/a/conf/node.env $d/$f
echo "$S $f" > /srv/.lab_drift
'''

b.nt('세 서버 중 설정이 어긋난 하나 찾아 맞추기',
     '세 서버 a·b·c 는 같은 설정으로 떠야 합니다(`/srv/app/서버/conf/`). 그런데 어떤 손님은 쿠폰이 되고 어떤 손님은 안 되는 식으로, '
     '**어느 서버에 붙느냐에 따라 동작이 다르다**는 신고가 들어왔습니다. 누군가 서버 하나에서 설정 파일 하나를 손으로 고친 것 같습니다.\n\n'
     '1. 어긋난 서버와 파일을 찾아 `/tmp/drift.txt` 에 `서버 파일이름` 형식으로 한 줄 쓰세요(예: `b limits.conf`).\n'
     '2. 그 파일을 **나머지 두 서버와 같게** 맞추세요.\n\n'
     '`node.env` 는 서버마다 자기 이름이 들어 있어 **원래 달라야 하는 파일**입니다. 고치지 마세요.',
     '`md5sum /srv/app/*/conf/*` 를 파일 이름별로 모아 보면 세 개 중 하나만 다른 해시가 보입니다. `diff -r /srv/app/a/conf /srv/app/b/conf` 로 줄 단위 차이를 봅니다. '
     '두 서버가 같고 하나만 다르면 다른 하나가 어긋난 것입니다.',
     "md5sum /srv/app/*/conf/* | sort | awk '{n=split($2,p,\"/\"); print p[n], p[4], $1}' | sort\n"
     "# 파일마다 해시 세 개를 비교해 하나만 다른 서버를 찾는다 (node.env 는 원래 다 다르다)\n"
     "for f in app.yml features.env limits.conf; do\n"
     "  for s in a b c; do echo \"$(md5sum < /srv/app/$s/conf/$f | cut -c1-32) $s\"; done | sort | awk -v f=$f '{c[$1]++; s[$1]=$2} END{for (h in c) if (c[h]==1) print s[h], f}'\n"
     "done | tee /tmp/drift.txt\n"
     "read S F < /tmp/drift.txt; G=$(echo a b c | tr ' ' '\\n' | grep -v $S | head -1)\n"
     "diff /srv/app/$G/conf/$F /srv/app/$S/conf/$F\n"
     "cp /srv/app/$G/conf/$F /srv/app/$S/conf/$F\n\n"
     "# 서버를 늘리면 '같아야 하는 것' 과 '서버마다 달라야 하는 것' 을 나눠 둔다. 같은 것은 한 곳(이미지·설정 저장소)에서 배포하고 서버에서 손으로 고치지 않는다",
     setup(DRIFT),
     [chk('어긋난 서버와 파일을 맞게 적었다',
          '[ "$(tr -s " \\t" "  " < /tmp/drift.txt 2>/dev/null | sed "s/^ //; s/ $//" | head -1)" = "$(cat /srv/.lab_drift)" ]'),
      chk('세 서버의 공통 설정 파일이 모두 원래 값과 같다',
          'for s in a b c; do [ "$(md5sum /srv/app/$s/conf/app.yml /srv/app/$s/conf/features.env /srv/app/$s/conf/limits.conf | cut -d" " -f1)" = "$(cat /srv/.lab_good)" ] || exit 1; done'),
      chk('서버마다 다른 node.env 는 그대로다',
          'for s in a b c; do [ "$(cat /srv/app/$s/conf/node.env)" = "$(printf "NODE_ID=%s\\nNODE_ZONE=zone-%s" $s $s)" ] || exit 1; done')])

# ---------- 4 무효화가 안 닿는 서버
SUB_PL = r"""use strict; use IO::Socket::INET;
my $name = $ARGV[0]; my $dir = "/srv/cache/$name";
my $s = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => 7820) or die "connect: $!";
print $s "CLIENT SETNAME cachesub-$name\r\nSUBSCRIBE cache:inval\r\n";
my @w;
while (my $l = <$s>) {
  $l =~ s/\r?\n$//; next if $l =~ /^[*\$:+]/; push @w, $l;
  if (@w >= 3 && $w[-3] eq 'message') { my $k = $w[-1]; $k =~ s{[/\s]}{_}g; unlink "$dir/$k" if $k ne '' && $k !~ /^\./; @w = () }
}
"""

CACHE = ('mkdir -p /srv/app\n' + put('/srv/app/sub.pl', SUB_PL) + "\n" + r'''
cat > /srv/app/start-sub.sh <<'EOF'
#!/bin/sh
# 사용법: start-sub.sh 서버이름  (그 서버의 캐시 무효화 구독을 띄운다)
[ -n "$1" ] || { echo "usage: $0 a|b|c" >&2; exit 1; }
setsid perl /srv/app/sub.pl "$1" </dev/null >/dev/null 2>&1 &
EOF
cat > /srv/app/show.sh <<'EOF'
#!/bin/sh
# 서버마다 손님에게 보여 주는 상품 42 가격 (캐시에 있으면 캐시, 없으면 DB=Redis 에서 읽어 캐시에 넣는다)
for s in a b c; do
  f=/srv/cache/$s/product:42
  [ -f $f ] || redis-cli -p 7820 get product:42 > $f
  echo "$s $(cat $f)"
done
EOF
chmod +x /srv/app/start-sub.sh /srv/app/show.sh
redis-server --port 7820 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null
i=0; while ! redis-cli -p 7820 ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
r=$(od -An -N1 -tu1 /dev/urandom | tr -d ' '); D=$(echo a b c | cut -d' ' -f$((r % 3 + 1))); echo $D > /srv/.lab_dead
redis-cli -p 7820 set product:42 12900 >/dev/null
for s in a b c; do mkdir -p /srv/cache/$s; echo 15900 > /srv/cache/$s/product:42; echo 3000 > /srv/cache/$s/product:7; done
for s in a b c; do [ $s = $D ] || sh /srv/app/start-sub.sh $s; done
i=0; while [ "$(redis-cli -p 7820 pubsub numsub cache:inval | sed -n 2p)" != 2 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
redis-cli -p 7820 publish cache:inval product:42 >/dev/null; sleep 0.3
for s in a b c; do [ $s = $D ] || echo 12900 > /srv/cache/$s/product:42; done
''')

b.nt('서버 하나만 옛 가격을 보여 준다: 끊긴 무효화 구독 살리기',
     '상품 42 의 가격을 15,900 원에서 12,900 원으로 내리고 캐시 무효화를 보냈습니다. 서버 a·b·c 는 각자 로컬 캐시(`/srv/cache/서버/`)를 들고 있고, '
     'Redis(127.0.0.1:7820) 채널 `cache:inval` 을 구독하다가 키 이름이 오면 자기 캐시에서 그 키를 지웁니다. 그런데 **서버 하나만 아직 15,900 원**을 보여 줍니다.\n\n'
     '`/srv/app/show.sh` 로 서버별 가격을 볼 수 있습니다. 구독이 끊긴 서버를 찾아 `/srv/app/start-sub.sh 서버` 로 **구독을 다시 띄우고**, '
     '세 서버 모두 12,900 원을 보여 주게 하세요. 앞으로 오는 무효화도 세 서버 모두에 닿아야 합니다.',
     '구독 프로세스는 `CLIENT SETNAME cachesub-서버` 로 이름을 붙여 둡니다. `redis-cli -p 7820 client list` 의 `name=` 과 `pubsub numsub cache:inval` 로 '
     '누가 듣고 있는지 봅니다. Pub/Sub 은 듣고 있지 않던 구독자에게 지난 메시지를 다시 주지 않으므로, 구독을 살린 뒤 무효화를 **한 번 더** 보내야 합니다.',
     "/srv/app/show.sh\n"
     "redis-cli -p 7820 pubsub numsub cache:inval            # 2: 셋 중 하나가 듣고 있지 않다\n"
     "redis-cli -p 7820 client list | grep -o 'name=cachesub-[a-z]*'\n"
     "D=$(for s in a b c; do redis-cli -p 7820 client list | grep -q \"name=cachesub-$s \" || echo $s; done)\n"
     "/srv/app/start-sub.sh $D\n"
     "sleep 0.5; redis-cli -p 7820 pubsub numsub cache:inval  # 3\n"
     "redis-cli -p 7820 publish cache:inval product:42        # 3 (받은 구독자 수)\n"
     "/srv/app/show.sh\n\n"
     "# Pub/Sub 무효화는 그 순간 듣고 있던 서버에만 닿는다. 구독이 끊겼다 붙는 서버는 다시 붙을 때 로컬 캐시를 통째로 비우거나,\n"
     "# 캐시에 짧은 TTL 을 둬서 무효화를 놓쳐도 오래 틀리지 않게 한다",
     setup(CACHE),
     [chk('세 서버의 구독이 모두 살아 있다',
          '[ "$(redis-cli -p 7820 pubsub numsub cache:inval | sed -n 2p)" = 3 ] && for s in a b c; do redis-cli -p 7820 client list | grep -q "name=cachesub-$s .*cmd=subscribe" || exit 1; done'),
      chk('세 서버 모두 12,900 원을 보여 준다',
          'for s in a b c; do f=/srv/cache/$s/product:42; [ ! -f $f ] || [ "$(cat $f)" = 12900 ] || exit 1; done && [ "$(redis-cli -p 7820 get product:42)" = 12900 ]'),
      chk('새 무효화가 세 서버 모두에 닿는다',
          'k=probe$(od -An -N2 -tu2 /dev/urandom | tr -d " "); for s in a b c; do echo x > /srv/cache/$s/$k; done; '
          '[ "$(redis-cli -p 7820 publish cache:inval $k)" = 3 ] || exit 1; i=0; while ls /srv/cache/*/$k >/dev/null 2>&1 && [ $i -lt 20 ]; do sleep 0.1; i=$((i+1)); done; '
          '! ls /srv/cache/*/$k >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 차례로 나누는 대신, 붙은 연결이 가장 적은 서버로 보낸다
```edit /srv/haproxy/haproxy.cfg
 backend ws
-    balance roundrobin
+    balance leastconn
     server a 127.0.0.1:7811
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)

# 확인: c 를 잠깐 빼고 8개를 a·b 에 붙여 둔 뒤 c 를 넣고 4개를 더 연다 → 4개 모두 c
echo 'disable server ws/c' | socat stdio /run/haproxy.sock; perl /srv/lab/hold.pl 7810 8 6 > /tmp/old.txt & sleep 1.5; echo 'enable server ws/c' | socat stdio /run/haproxy.sock; perl /srv/lab/hold.pl 7810 4 0; wait

# roundrobin 은 연결이 얼마나 오래 남는지 모른다. 요청이 짧으면 고르게 나뉘지만, 몇 시간 가는 연결은 먼저 붙은 서버에 쌓인다
# leastconn 은 지금 연결 수를 보고 고르므로 새 서버가 다른 서버만큼 찰 때까지 새 연결을 먼저 받는다''',
    2: '''# backend 에 서버 d 를 더한다
```edit /srv/haproxy/haproxy.cfg
     server c 127.0.0.1:7813
+    server d 127.0.0.1:7814
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
pgrep -a haproxy                # 옛 프로세스는 붙은 연결 9개를 들고 남아 있다
perl /srv/lab/hold.pl 7810 4 0  # 새 연결은 새 프로세스가 받아 d 에도 간다
cat /srv/lab/closed.log         # 비어 있어야 한다

# 옛 프로세스는 마지막 연결이 끝날 때까지 남는다. 몇 시간짜리 연결이면 global 의 hard-stop-after 로 끝나는 시각을 정하고,
# 그때는 끊긴 손님이 한꺼번에 몰리지 않게 클라이언트가 무작위로 늦춰 다시 붙게 한다''',
    3: EX + '''# 파일마다 세 서버의 해시를 비교한다. 두 개는 같고 하나만 다른 파일을 찾는다 (node.env 는 원래 다 다르다)
for f in app.yml features.env limits.conf node.env; do md5sum /srv/app/*/conf/$f; echo; done

# 다른 서버와 줄 단위로 비교해 보고, 서버와 파일 이름을 적는다
diff /srv/app/a/conf/limits.conf /srv/app/b/conf/limits.conf
echo 'b limits.conf' > /tmp/drift.txt
cp /srv/app/a/conf/limits.conf /srv/app/b/conf/limits.conf

# 서버를 늘리면 '같아야 하는 것' 과 '서버마다 달라야 하는 것' 을 나눠 둔다. 같은 것은 한 곳(이미지·설정 저장소)에서 배포하고 서버에서 손으로 고치지 않는다''',
    4: EX + '''/srv/app/show.sh
redis-cli -p 7820 pubsub numsub cache:inval            # 2: 셋 중 하나가 듣고 있지 않다
redis-cli -p 7820 client list | grep -o 'name=cachesub-[a-z]*'

# 목록에 이름이 없는 서버의 구독을 다시 띄운다
/srv/app/start-sub.sh c
sleep 0.5; redis-cli -p 7820 pubsub numsub cache:inval  # 3

# 놓친 무효화를 한 번 더 보낸다
redis-cli -p 7820 publish cache:inval product:42        # 3 (받은 구독자 수)
/srv/app/show.sh

# Pub/Sub 무효화는 그 순간 듣고 있던 서버에만 닿는다. 구독이 끊겼다 붙는 서버는 다시 붙을 때 로컬 캐시를 통째로 비우거나,
# 캐시에 짧은 TTL 을 둬서 무효화를 놓쳐도 오래 틀리지 않게 한다''',
})

if __name__ == '__main__':
    preview(b)
