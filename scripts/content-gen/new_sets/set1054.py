import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1054: 미들웨어 단원 24(사내 장애 사례) 실습 — 장애 기록 실습 1007 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 미들웨어 분야 실습 문항 비율 25.9%(공개 기준 29%), 단원 24 는 19%이고 실습은 1007(장애 기록 읽기) 하나다.
# 샌드박스 linux: 이미지의 진짜 redis-server(6.0)를 포트 6394~6396 에 여러 개 띄워 진짜 복제를 만들고, 현장에서 자주 겪는 복제 장애
#   (인증 불일치로 안 붙는 복제본, 손으로 하는 failover, 돌아온 옛 primary, 직접 쓰기로 갈라진 복제본, 복제본 없을 때 쓰기 거부)를 직접 고친다.
#   Sentinel 은 이미지에 없어 failover 는 손으로 한다(REPLICAOF). 6.2 이상 명령은 쓰지 않는다.
# 비교한 세트: 1007(Galera·Kafka 장애 기록 읽기), 767(Redis 운영: 적중률·slowlog·연결·쓰기 거부·eviction), DB 분야 514·562·768(MariaDB 복제).
#   767 의 "저장 실패로 막힌 쓰기" 와 겹치지 않게 min-replicas 는 설정만 다룬다. DB 분야 564(Redis 복제 직접 해 보기: 복제본 1대 승격, 옛 primary 편입,
#   비동기 유실 퀴즈, failover 순서)·794·968(Sentinel)·시스템 설계 918 과 가깝다. 여기는 미들웨어 장애 관점이라 복제본 2대 중 하나를 올리고 나머지를 옮기기,
#   옛 primary 를 거꾸로 붙이는 함정, masterauth 불일치, 갈라진 복제본, min-replicas 를 다루고, 564 와 같은 퀴즈(비동기 유실·failover 순서)는 넣지 않는다.
# 값(키 수, 비밀번호, 갈라진 키)은 실행마다 무작위다. 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

L = '/srv/lab'
P = lambda p: f"redis-cli -p {p}"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

COMMON = r'''set -e
cd /
pkill -f 'redis-server \*:639[4-7]' 2>/dev/null || true; sleep 0.3
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
rnd() { tr -dc 'a-z0-9' </dev/urandom | head -c "$1"; }
# up 포트 [추가 인자...]: 저장 없이 띄우고 응답할 때까지 기다린다
up() { p=$1; shift; redis-server --port $p --save "" --appendonly no --daemonize yes --dir /srv/lab --dbfilename d$p.rdb --repl-diskless-sync yes --repl-diskless-sync-delay 0 "$@" >/dev/null
  for i in $(seq 1 40); do redis-cli -p $p ping 2>/dev/null | grep -qE 'PONG|NOAUTH' && break; sleep 0.25; done; }
# link 포트: 복제본이 붙을 때까지 기다린다
link() { for i in $(seq 1 80); do redis-cli -p $1 INFO replication | grep -q 'master_link_status:up' && return 0; sleep 0.25; done; echo "link $1 fail" >&2; return 1; }
fill() { n=$2; seq 1 $n | sed "s/.*/SET user:& v&/" | redis-cli -p $1 >/dev/null; }
'''

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

# 1: primary 에 비밀번호가 있는데 복제본의 masterauth 가 틀렸다. 두 서버 모두 설정 파일로 뜬다
S1 = setup(r'''PW=$(rnd 12)
printf 'port 6394\ndaemonize yes\nsave ""\nappendonly no\ndir /srv/lab\nrepl-diskless-sync yes\nrepl-diskless-sync-delay 0\nrequirepass %s\n' "$PW" > /srv/lab/primary.conf
printf 'port 6395\ndaemonize yes\nsave ""\nappendonly no\ndir /srv/lab\nreplicaof 127.0.0.1 6394\nmasterauth %s\n' "$(rnd 12)" > /srv/lab/replica.conf
redis-server /srv/lab/primary.conf >/dev/null; redis-server /srv/lab/replica.conf >/dev/null; sleep 0.5
seq 1 $(( 20 + RANDOM % 30 )) | sed "s/.*/SET user:& v&/" | redis-cli -p 6394 -a "$PW" --no-auth-warning >/dev/null
echo "$PW" > /var/tmp/.lab_pw
''')
# 2: primary 6394 가 죽었다. 6395·6396 은 그 복제본이다
S2 = setup(r'''up 6394; N=$(( 30 + RANDOM % 40 )); fill 6394 $N
up 6395 --replicaof 127.0.0.1 6394; up 6396 --replicaof 127.0.0.1 6394; link 6395; link 6396
redis-cli -p 6394 SHUTDOWN NOSAVE >/dev/null 2>&1 || true
echo $N > /var/tmp/.lab_n
''')
# 3: failover 뒤 6395 가 primary 다. 옛 primary 6394 가 빈 채로 다시 떠서 혼자 쓰기를 받았다
S3 = setup(r'''up 6394; N=$(( 30 + RANDOM % 40 )); fill 6394 $N
up 6395 --replicaof 127.0.0.1 6394; link 6395
redis-cli -p 6394 SHUTDOWN NOSAVE >/dev/null 2>&1 || true; sleep 0.3
redis-cli -p 6395 REPLICAOF NO ONE >/dev/null
M=$(( 5 + RANDOM % 10 )); seq 1 $M | sed "s/.*/SET order:& new&/" | redis-cli -p 6395 >/dev/null
up 6394; redis-cli -p 6394 SET user:1 stale >/dev/null; redis-cli -p 6394 SET order:999 stale >/dev/null
echo "$N $M" > /var/tmp/.lab_n
''')
# 4: 복제본이 쓰기를 받게 열려 있었고, 누군가 복제본에 직접 써서 갈라졌다
S4 = setup(r'''up 6394; fill 6394 $(( 20 + RANDOM % 20 ))
up 6395 --replicaof 127.0.0.1 6394 --replica-read-only no; link 6395
: > /var/tmp/.lab_answer
for i in $(seq 1 $(( 2 + RANDOM % 4 ))); do k="tmp:$(rnd 6)"; redis-cli -p 6395 SET "$k" x >/dev/null; echo "$k" >> /var/tmp/.lab_answer; done
sort -o /var/tmp/.lab_answer /var/tmp/.lab_answer
redis-cli -p 6394 SET user:1 fresh >/dev/null
''')
# 5: primary 는 설정 파일로 떠 있고 복제본 하나가 붙어 있다
S5 = setup(r'''printf 'port 6394\ndaemonize yes\nsave ""\nappendonly no\ndir /srv/lab\nrepl-diskless-sync yes\nrepl-diskless-sync-delay 0\n' > /srv/lab/primary.conf
redis-server /srv/lab/primary.conf >/dev/null; for i in $(seq 1 40); do redis-cli -p 6394 ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
fill 6394 20; up 6395 --replicaof 127.0.0.1 6394; link 6395
''')

ROLE = lambda p: f"$({P(p)} INFO replication | tr -d '\\r' | awk -F: '$1==\"role\" {{print $2}}')"
FIELD = lambda p, f: f"$({P(p)} INFO replication | tr -d '\\r' | awk -F: '$1==\"{f}\" {{print $2}}')"
# 복제본이 붙을 때까지 기다린다(최대 8초). 막 REPLICAOF 한 직후에는 동기화 중이다
LINKUP = lambda p: f'ok=0; for i in $(seq 1 80); do [ "{FIELD(p, "master_link_status")}" = up ] && ok=1 && break; sleep 0.1; done; [ $ok = 1 ]'
# 쓰고 복제본에서 보일 때까지 기다린다(최대 5초)
SEEN = lambda w, r, k: f'{P(w)} SET {k} 1 >/dev/null; ok=0; for i in $(seq 1 50); do [ "$({P(r)} EXISTS {k})" = 1 ] && ok=1 && break; sleep 0.1; done; [ $ok = 1 ]'

b = SetBuilder(1054, 'Redis 복제 장애 직접 고치기: 붙지 않는 복제본, 손으로 하는 failover, 돌아온 옛 primary, 갈라진 복제본, 복제본 없을 때 쓰기 막기',
               '진짜 Redis 서버 여러 개로 복제를 만들어 두고, 현장에서 자주 나는 복제 장애를 직접 고쳐 봅니다. 비밀번호가 달라 붙지 않는 복제본, '
               'primary 가 죽었을 때 복제본을 올리고 나머지를 옮겨 붙이기, 다시 살아난 옛 primary 를 데이터를 잃지 않는 방향으로 붙이기, '
               '쓰기가 열려 있던 복제본에서 갈라진 키 찾기, 복제본이 없으면 쓰기를 거부하는 안전장치까지 다룹니다.',
               'linux', '데이터베이스', 31, 0, '🪞',
               [{"title": "Redis replication", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/replication/"},
                {"title": "REPLICAOF", "url": "https://redis.io/docs/latest/commands/replicaof/"},
                {"title": "INFO replication", "url": "https://redis.io/docs/latest/commands/info/"},
                {"title": "redis.conf (min-replicas-to-write)", "url": "https://raw.githubusercontent.com/redis/redis/6.0/redis.conf"}], 1054)
b.use_case = 'Redis 복제본이 안 붙거나 primary 가 죽었을 때, 데이터를 잃지 않는 방향으로 복제를 다시 잇고 같은 사고를 막는 설정을 직접 할 수 있어요.'

# 1
b.nt('비밀번호가 달라 붙지 않는 복제본 고치기',
     f'primary(`127.0.0.1:6394`, 설정 `{L}/primary.conf`)와 복제본(`6395`, 설정 `{L}/replica.conf`)이 떠 있습니다. 그런데 복제본에 데이터가 하나도 없습니다.\n\n'
     '원인을 찾아 복제본이 primary 에 **지금 붙게** 하고, 복제본을 다시 띄워도 붙도록 **설정 파일도** 고치세요. primary 는 건드리지 마세요.',
     '복제본에서 `INFO replication` 의 `master_link_status` 를 보세요. primary 에 비밀번호(`requirepass`)가 있으면 복제본은 `masterauth` 로 같은 비밀번호를 내야 합니다. 실행 중인 서버의 설정은 `CONFIG SET` 으로 바꿀 수 있습니다.',
     f"{P(6395)} INFO replication | grep -E 'master_link_status|master_host'\ngrep -E 'requirepass|masterauth' {L}/*.conf\n"
     f"pw=$(awk '$1==\"requirepass\" {{print $2}}' {L}/primary.conf)\n{P(6395)} CONFIG SET masterauth \"$pw\"\n"
     f"sed -i \"s/^masterauth .*/masterauth $pw/\" {L}/replica.conf\nsleep 2; {P(6395)} INFO replication | grep master_link_status\n{P(6395)} DBSIZE\n\n"
     "# 복제본 로그에는 'Unable to AUTH to MASTER: -WRONGPASS invalid username-password pair' 줄이 되풀이된다.\n"
     "# CONFIG SET 은 메모리에만 바뀐다. CONFIG REWRITE 로 파일에 쓰거나 파일을 직접 고쳐야 재시작 뒤에도 남는다",
     S1,
     [chk('복제본이 primary 에 붙었다', LINKUP(6395)),
      chk('primary 에 새로 쓴 값이 복제본에 보인다',
          f'pw=$(cat /var/tmp/.lab_pw); {P(6394)} -a "$pw" --no-auth-warning SET probe:1 x >/dev/null; ok=0; for i in $(seq 1 50); do [ "$({P(6395)} EXISTS probe:1)" = 1 ] && ok=1 && break; sleep 0.1; done; [ $ok = 1 ]'),
      chk('설정 파일에도 맞는 비밀번호가 들어 있다', f'[ "$(awk \'$1=="masterauth" {{print $2}}\' {L}/replica.conf | tr -d "\\"")" = "$(cat /var/tmp/.lab_pw)" ]'),
      chk('primary 설정은 그대로다', f'grep -qx "requirepass $(cat /var/tmp/.lab_pw)" {L}/primary.conf')])

# 2
b.nt('primary 가 죽었을 때 손으로 failover 하기',
     'primary `6394` 가 죽었습니다. 복제본은 `6395`, `6396` 두 대이고 둘 다 죽은 6394 를 바라보고 있습니다(Sentinel 은 없습니다).\n\n'
     '`6395` 를 새 primary 로 올리고, `6396` 은 새 primary 의 복제본으로 옮겨 붙이세요. 데이터는 하나도 잃으면 안 됩니다.',
     '복제본을 primary 로 올리는 명령은 `REPLICAOF NO ONE` 이고, 다른 primary 를 따라가게 하는 명령은 `REPLICAOF 주소 포트` 입니다. 올리기 전에 두 복제본의 복제 위치(`slave_repl_offset`)를 비교해 더 앞선 쪽을 올리는 것이 원칙입니다.',
     f"{P(6395)} INFO replication | grep -E 'role|master_link_status|slave_repl_offset'\n{P(6396)} INFO replication | grep -E 'role|slave_repl_offset'\n"
     f"{P(6395)} REPLICAOF NO ONE\n{P(6396)} REPLICAOF 127.0.0.1 6395\nsleep 1; {P(6396)} INFO replication | grep -E 'master_port|master_link_status'\n{P(6395)} DBSIZE; {P(6396)} DBSIZE\n\n"
     "# 앱의 접속 주소도 새 primary 로 바꿔야 끝난다. Sentinel·클러스터 모드는 이 과정을 자동으로 하고 앱에 새 주소를 알려 준다",
     S2,
     [chk('6395 가 primary 다', f'[ "{ROLE(6395)}" = master ]'),
      chk('6396 이 6395 를 따라가며 붙었다', f'[ "{FIELD(6396, "master_port")}" = 6395 ] && ' + LINKUP(6396)),
      chk('새 primary 에 쓴 값이 6396 에 보인다', SEEN(6395, 6396, 'probe:2')),
      chk('데이터를 잃지 않았다', f'[ "$({P(6395)} EXISTS user:1 user:$(cat /var/tmp/.lab_n))" = 2 ]')])

# 3
b.nt('다시 살아난 옛 primary 를 잃지 않는 방향으로 붙이기',
     'failover 뒤로 `6395` 가 primary 이고 그사이 새 주문(`order:*`)이 들어왔습니다. 그런데 옛 primary `6394` 가 다시 떠서 **스스로 primary 로** 쓰기를 받고 있습니다(데이터가 서로 다릅니다).\n\n'
     '지금 primary 인 `6395` 의 데이터를 기준으로 맞추세요. `6394` 는 `6395` 의 복제본이 되어야 하고, `6395` 의 데이터는 하나도 바뀌면 안 됩니다.',
     '`REPLICAOF` 는 **명령을 받은 쪽**이 복제본이 되어 상대의 데이터로 자기 데이터를 모두 갈아엎습니다. 어느 서버에 명령을 내릴지가 핵심입니다. 실행하기 전에 두 서버의 `DBSIZE` 와 `order:*` 키를 비교해 보세요.',
     f"{P(6394)} INFO replication | grep role; {P(6395)} INFO replication | grep role\n{P(6394)} DBSIZE; {P(6395)} DBSIZE\n"
     f"{P(6394)} REPLICAOF 127.0.0.1 6395\nsleep 1; {P(6394)} INFO replication | grep -E 'master_port|master_link_status'\n{P(6394)} GET user:1   # stale 가 아니라 원래 값\n\n"
     "# 거꾸로 6395 에 REPLICAOF 6394 를 하면 failover 뒤의 주문이 모두 사라진다. 옛 primary 가 혼자 받은 쓰기는 버려지므로,\n"
     "# 돌아온 서버는 먼저 앱에서 떼어 놓고(방화벽·설정) 복제본으로 붙인다. 이것이 split brain 을 막는 기본이다",
     S3,
     [chk('6395 는 primary 이고 failover 뒤 주문이 그대로다',
          f'[ "{ROLE(6395)}" = master ] && [ "$({P(6395)} GET order:1)" = new1 ] && [ "$({P(6395)} EXISTS order:999)" = 0 ] && [ "$({P(6395)} GET user:1)" = v1 ]'),
      chk('6394 가 6395 를 따라가며 붙었다', f'[ "{FIELD(6394, "master_port")}" = 6395 ] && ' + LINKUP(6394)),
      chk('6394 의 데이터가 6395 와 같아졌다', LINKUP(6394) + f' && [ "$({P(6394)} GET user:1)" = v1 ] && [ "$({P(6394)} EXISTS order:999)" = 0 ] && [ "$({P(6394)} DBSIZE)" = "$({P(6395)} DBSIZE)" ]')])

# 4
b.nt('직접 쓰기로 갈라진 복제본 찾고 막기',
     '복제본 `6395` 가 쓰기를 받게 열려 있었고, 누군가 복제본에 직접 키를 만들었습니다. 이 키들은 primary `6394` 에는 없습니다.\n\n'
     '1. **복제본에만 있는 키** 이름을 한 줄에 하나씩 `/tmp/diverged.txt` 에 쓰세요.\n2. 복제본이 더는 직접 쓰기를 받지 않게 지금 바로 막으세요(복제는 그대로 이어져야 합니다).',
     '두 서버의 키 목록을 `--scan` 으로 뽑아 정렬한 뒤 `comm` 으로 비교하면 한쪽에만 있는 줄이 나옵니다. 복제본의 쓰기를 막는 설정은 `replica-read-only` 입니다.',
     f"{P(6394)} --scan | sort > /tmp/p.keys\n{P(6395)} --scan | sort > /tmp/r.keys\ncomm -13 /tmp/p.keys /tmp/r.keys > /tmp/diverged.txt\ncat /tmp/diverged.txt\n"
     f"{P(6395)} CONFIG SET replica-read-only yes\n{P(6395)} SET x 1   # (error) READONLY\n\n"
     "# 복제본에만 쓴 키는 primary 가 모른다. failover 로 이 복제본이 primary 가 되면 그 키들이 운영 데이터에 섞이고, 전체 재동기화가 일어나면 말없이 사라진다",
     S4,
     [chk('복제본에만 있는 키를 모두, 그것만 적었다', '[ "$(grep -v "^$" /tmp/diverged.txt | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_answer)" ]'),
      chk('복제본이 직접 쓰기를 거부한다', f'{P(6395)} SET probe:4 x 2>&1 | grep -q READONLY'),
      chk('복제는 그대로 이어진다', LINKUP(6395) + ' && ' + SEEN(6394, 6395, 'probe:4b'))])

# 5
b.nt('복제본이 없으면 쓰기를 거부하게 하기',
     f'primary `6394`(설정 `{L}/primary.conf`)에 복제본 `6395` 가 붙어 있습니다. 복제는 비동기라, 복제본이 모두 끊긴 채로 쓰기를 받다가 primary 가 죽으면 그 쓰기는 사라집니다.\n\n'
     '**정상인 복제본이 1대 미만이면 쓰기를 거부**하게 하세요. 복제본의 마지막 응답이 **10초**보다 오래되면 정상으로 치지 않습니다. 지금 실행 중인 primary 에 바로 적용하고, 재시작해도 남게 설정 파일에도 넣으세요.',
     '`min-replicas-to-write` 와 `min-replicas-max-lag` 두 설정입니다. 실행 중에는 `CONFIG SET`, 파일에는 `이름 값` 한 줄씩 씁니다.',
     f"{P(6394)} CONFIG SET min-replicas-to-write 1\n{P(6394)} CONFIG SET min-replicas-max-lag 10\n"
     f"printf 'min-replicas-to-write 1\\nmin-replicas-max-lag 10\\n' >> {L}/primary.conf\n{P(6394)} INFO replication | grep min_slaves_good_slaves\n{P(6394)} SET k v\n\n"
     "# 복제본이 모두 끊기면 SET 이 'NOREPLICAS Not enough good replicas to write.' 로 거부된다. 잃는 것보다 멈추는 편이 나은 데이터에 쓴다.\n"
     "# 그래도 비동기라 '마지막 몇 초' 의 쓰기는 잃을 수 있다. 특정 쓰기가 복제본에 닿았는지 확인하려면 WAIT 명령을 쓴다",
     S5,
     [chk('실행 중인 primary 에 적용됐다',
          f'[ "$({P(6394)} CONFIG GET min-replicas-to-write | sed -n 2p)" = 1 ] && [ "$({P(6394)} CONFIG GET min-replicas-max-lag | sed -n 2p)" = 10 ]'),
      chk('설정 파일에도 들어 있다', f'awk \'$1=="min-replicas-to-write" {{a=$2}} $1=="min-replicas-max-lag" {{b=$2}} END {{exit !(a==1 && b==10)}}\' {L}/primary.conf'),
      chk('복제본이 붙어 있는 지금은 쓰기가 된다', f'[ "$({P(6394)} SET probe:5 x)" = OK ]')])

b.choice('쓰기가 열린 복제본에 직접 쓴 키의 운명',
         '`replica-read-only no` 인 복제본에 직접 `SET tmp:a 1` 을 했습니다. primary 에는 이 키가 없습니다. 복제본이 나중에 primary 와 **전체 재동기화**를 하면 이 키는 어떻게 되나요?',
         '전체 재동기화 때 복제본은 primary 가 보낸 스냅샷을 어떻게 받아들이는지 생각해 보세요.',
         ["복제본의 데이터를 모두 지우고 primary 스냅샷으로 바꾸므로 말없이 사라진다", "다음 동기화 때 primary 로 거꾸로 복제되어, 재동기화가 끝나면 양쪽 모두에 키가 남는다", "primary 스냅샷에 같은 이름의 키가 없어 덮어쓸 대상이 없으므로 복제본에 그대로 남는다", "복제본에만 있는 키가 발견되어 재동기화가 충돌로 멈추고, 키를 지울 때까지 오류를 낸다"], 0,
         '전체 재동기화(full resync)에서 복제본은 자기 데이터를 비우고 primary 가 보낸 RDB 로 채웁니다. 복제본에만 있던 키는 경고 없이 사라집니다. 복제는 primary 에서 복제본 쪽으로만 흐르니 거꾸로 올라가지도 않습니다. 그래서 복제본은 replica-read-only yes 로 둡니다.')

b.fill('복제본에 닿을 때까지 기다리기',
       '중요한 결제 기록을 쓴 직후, 이 쓰기가 복제본 **1대 이상**에 닿았는지 최대 **500밀리초**까지 기다려 확인하려 합니다. 빈칸을 고르세요.',
       '앞은 복제본 수, 뒤는 밀리초 단위 기다릴 시간입니다.',
       'WAIT {0} {1}',
       ['1', '500', '0', '0.5', '5'], [0, 1],
       '`WAIT 1 500` 은 지금까지의 쓰기를 복제본 1대 이상이 받을 때까지 최대 500ms 기다리고, 받은 복제본 수를 돌려줍니다. 시간을 0 으로 주면 끝없이 기다립니다. 돌려받은 수가 1 보다 작으면 앱이 재시도하거나 실패로 처리합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 연결이 down 이다
redis-cli -p 6395 INFO replication | grep master_link_status

# primary 의 비밀번호(requirepass)와 복제본이 내는 비밀번호(masterauth)가 다르다
grep -E 'requirepass|masterauth' /srv/lab/*.conf

''' + EX + '''# 지금 도는 복제본에 primary 의 비밀번호를 알려 주고, 바뀐 설정을 파일에도 쓴다
redis-cli -p 6395 CONFIG SET masterauth zopua40wiod2
redis-cli -p 6395 CONFIG REWRITE
sleep 2

# 연결이 up 이고 파일도 바뀌었는지 본다
redis-cli -p 6395 INFO replication | grep master_link_status
grep masterauth /srv/lab/replica.conf

# 복제본 로그에는 'Unable to AUTH to MASTER: -WRONGPASS invalid username-password pair' 줄이 되풀이된다.
# CONFIG SET 은 메모리에만 바뀐다. CONFIG REWRITE 로 파일에 쓰거나 파일을 직접 고쳐야 재시작 뒤에도 남는다''',
})

if __name__ == '__main__':
    preview(b)
