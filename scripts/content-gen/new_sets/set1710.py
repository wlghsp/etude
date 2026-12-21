import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, COMMON, put, mongo_setup, mq
# 세트 1710: NoSQL·시계열 단원 186(NoSQL 고르기) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1696 은 모델 종류·CAP·JSONB·$jsonSchema·버킷 패턴, 1706 은 캐시·부분 포함·스키마 버전이었다.
# 여기서는 "잃어도 되는가·꽉 차면 무엇을 버리는가" 로 저장소 설정을 고른다: Redis 영속성(AOF 와 RDB 스냅샷), maxmemory 퇴출 정책, 로그용 capped 컬렉션.
# Redis 실습은 MongoDB 를 끄고(COMMON) 설정 파일로 redis-server 를 띄운다. 앞 문제의 redis-server 는 pidof(실행 파일 이름)로 끈다(pgrep -f 는 셸까지 맞는다).
# AOF 채점은 학습자의 Redis 를 죽이지 않는다(verify 는 무행동 채점 뒤 setup 을 다시 돌리지 않는다). 데이터 폴더를 복사해 설정 파일 그대로 6390 에 띄워 본다 = 그 순간 죽었다 살아난 것과 같다.
# 실제로 확인한 것(redis 6.0.16): 실행 중 CONFIG SET appendonly yes 는 백그라운드로 AOF 를 새로 써서 그때까지의 데이터를 담는다. CONFIG REWRITE 가 설정 파일의 appendonly 줄을 고친다.
#   설정 파일에 appendonly yes 만 적고 AOF 파일이 없으면 재시작 뒤 빈 DB 로 뜬다(dump.rdb 가 있어도 읽지 않는다).
#   키에 TTL 이 하나도 없으면 volatile-lru 는 noeviction 처럼 OOM 을 낸다. allkeys-lru 는 3000 건 쓰기에서 2960 키를 내보냈다(maxmemory 4mb).

DOCS = [{"title": "Redis 문서: Redis persistence", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/"},
        {"title": "Redis 문서: Key eviction", "url": "https://redis.io/docs/latest/develop/reference/eviction/"},
        {"title": "MongoDB 매뉴얼: Capped Collections", "url": "https://www.mongodb.com/docs/manual/core/capped-collections/"}]

REDIS_NOTE = ('이 터미널에는 Redis 6.0 실습 서버가 `/srv/lab/redis.conf` 설정 파일로 떠 있습니다(`127.0.0.1:6379`, `redis-cli` 로 붙습니다). '
              '서버 PID 는 `/srv/lab/redis.pid` 에 있습니다.')


def redis_setup(conf, after=''):
    """MongoDB 와 앞 문제의 Redis 를 끄고, conf 로 Redis 를 새로 띄운 뒤 after 셸을 돈다"""
    s = COMMON + r'''for p in $(pidof redis-server); do kill -9 "$p" 2>/dev/null || true; done
i=0; while pidof redis-server >/dev/null && [ $i -lt 25 ]; do sleep 0.2; i=$((i+1)); done
mkdir -p /srv/lab/data
''' + put(f'{L}/redis.conf', conf) + r'''
redis-server /srv/lab/redis.conf >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
''' + after
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


BASE_CONF = '''port 6379
bind 127.0.0.1
daemonize yes
pidfile /srv/lab/redis.pid
logfile /srv/lab/redis.log
dir /srv/lab/data
'''

b = SetBuilder(1710, 'NoSQL 고르기 3: 잃어도 되는 데이터인가(AOF·RDB), 꽉 차면 무엇을 버리나(퇴출 정책), 로그는 정해진 양만',
               '같은 Redis·MongoDB 라도 데이터를 얼마나 잃어도 되는지, 메모리가 차면 무엇을 버려도 되는지에 따라 설정이 달라집니다. '
               'AOF 와 RDB 스냅샷의 차이, 캐시와 저장소에 맞는 퇴출 정책, 최근 로그만 남기는 capped 컬렉션을 직접 설정해 봅니다.',
               'linux-nosql', 'NoSQL·시계열', 186, 9, '🗂️', DOCS, 1710)
b.use_case = 'Redis 를 캐시로 쓸지 데이터 저장소로 쓸지 정하고, 재시작·메모리 부족 때 무엇을 잃는지 알고 영속성·퇴출 정책을 맞출 수 있어요.'

b.choice('RDB 스냅샷만 켠 Redis 가 죽으면',
         'Redis 에 `save 300 10`(5분 안에 10번 넘게 바뀌면 스냅샷)만 켜 두고 AOF 는 껐습니다. 서버가 갑자기 꺼졌다가 다시 떴을 때 일어나는 일로 맞는 것은?',
         'RDB 는 "그 순간의 사진" 을 주기적으로 찍는 방식입니다.',
         ['마지막 스냅샷 뒤에 바뀐 쓰기는 모두 사라진다', '쓰기마다 디스크에 남기므로 잃는 데이터가 없다', '스냅샷이 없으면 복제본에서 자동으로 받아 온다', '꺼지기 직전 1초 동안의 쓰기만 사라진다'], 0,
         'RDB 는 조건이 맞을 때만 전체를 파일로 떠 두므로, 마지막 스냅샷 이후의 쓰기는 다시 뜰 때 없습니다(몇 분치일 수 있습니다). '
         '"1초치만 잃는다" 는 AOF 의 `appendfsync everysec` 설명입니다. 쓰기마다 남기는 것은 AOF `always` 이고, Redis 는 복제본에서 알아서 데이터를 받아 오지 않습니다.')
b.choice('캐시 전용 Redis 의 퇴출 정책',
         'DB 앞의 캐시로만 쓰는 Redis 가 maxmemory 에 닿았습니다. 앱은 키에 TTL 을 붙이지 않습니다. 메모리가 차도 새 값을 계속 넣으려면 어느 정책이 맞습니까?',
         '"volatile" 은 TTL 이 있는 키만 후보로 삼는다는 뜻입니다.',
         ['allkeys-lru: 모든 키 중 가장 오래 안 쓴 키부터 버린다', 'volatile-lru: TTL 이 붙은 키 중 오래 안 쓴 키를 버린다', 'noeviction: 버리지 않고 새 쓰기를 오류로 거절한다', 'volatile-ttl: 만료가 가장 가까운 키부터 먼저 버린다'], 0,
         '캐시는 지워져도 원본에서 다시 읽으면 되므로 아무 키나 버려도 됩니다. TTL 이 없는 키만 있으면 volatile-* 정책은 버릴 후보가 없어 noeviction 처럼 쓰기를 OOM 오류로 거절합니다. '
         'noeviction 은 큐나 세션처럼 잃으면 안 되는 데이터를 담은 Redis 에 맞습니다(대신 쓰기가 실패하는 것을 감시합니다).')
b.choice('하루 수억 건 쌓이는 접속 로그',
         '서비스 접속 로그가 하루 수억 건 들어옵니다. 쓰기가 대부분이고, 조회는 "최근 몇 분 동안 특정 사용자" 나 "시간 구간별 건수" 뿐이며, 30일 지난 로그는 버립니다. 가장 무난한 저장 방식은?',
         '쓰기량, 조회 모양(시간 구간), 오래된 데이터 버리기를 함께 보세요.',
         ['시간으로 나눈 저장소에 넣고 오래된 구간을 통째로 버린다', '주문 DB 의 테이블에 넣고 매일 밤 DELETE 로 지운다', 'Redis 문자열 키 하나에 APPEND 로 이어 붙여 둔다', '그래프 DB 에 사용자와 요청을 노드로 이어 둔다'], 0,
         '시계열 DB(하이퍼테이블 청크)·와이드 컬럼(시간 버킷 파티션)·로그 검색 엔진(일자별 인덱스)처럼 시간으로 나눠 쓰면 쓰기가 끝 쪽에만 몰리고, 오래된 구간은 청크·인덱스를 통째로 지워 싸게 버립니다. '
         '업무 DB 에서 수억 행 DELETE 는 잠금·로그·빈 공간을 만들고, 키 하나에 이어 붙이면 메모리를 넘고 조회가 안 되며, 관계 탐색이 필요한 일이 아닙니다.')
b.fill('AOF 켜고 설정 파일에 남기기',
       '실행 중인 Redis 에 재시작 없이 AOF 를 켜고, 다음 재시작 때도 유지되게 설정 파일에 적습니다. 빈칸을 채우세요.',
       '두 번째 줄은 지금 메모리의 설정을 설정 파일에 다시 쓰는 명령입니다.',
       'redis-cli CONFIG SET {0} yes\nredis-cli CONFIG {1}\nredis-cli CONFIG GET appendfsync    # 기본 everysec: 1초마다 디스크에 맞춘다',
       ['appendonly', 'REWRITE', 'save', 'RESETSTAT', 'aof-enabled', 'BGSAVE'], [0, 1],
       '`CONFIG SET appendonly yes` 는 곧바로 백그라운드에서 지금 데이터를 담은 AOF 를 새로 쓰고 그 뒤 쓰기를 이어 붙입니다. '
       '`CONFIG SET` 은 메모리의 설정만 바꾸므로 `CONFIG REWRITE` 로 설정 파일에 남겨야 재시작 뒤에도 켜져 있습니다. `BGSAVE` 는 RDB 스냅샷을 한 번 뜨는 명령입니다.')

# ---- 실습 1: AOF 켜기
SEED1 = r'''N=$(( 300 + RANDOM % 300 ))
awk -v n=$N -v s=$RANDOM 'BEGIN{srand(s); for(i=1;i<=n;i++) printf "SET order:%d %d\n", i, int(rand()*900000)+100000}' | redis-cli >/dev/null
echo $N > /var/tmp/.lab_n; redis-cli get order:7 > /var/tmp/.lab_v7
'''
CONF1 = BASE_CONF + 'save ""\nappendonly no\n'
# 학습자의 Redis 는 그대로 두고, 데이터 폴더를 복사해 같은 설정 파일로 6390 에 띄운다(= 지금 죽었다가 다시 뜬 것)
CHK1 = (r'''T=probe:$(date +%s%N); redis-cli set $T 1 >/dev/null; sleep 1.2
rm -rf /tmp/.g; mkdir -p /tmp/.g; cp -a /srv/lab/data/. /tmp/.g/ 2>/dev/null
redis-server /srv/lab/redis.conf --port 6390 --dir /tmp/.g --pidfile /tmp/.g.pid --logfile /tmp/.g.log --daemonize yes >/dev/null
i=0; until redis-cli -p 6390 ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || break; sleep 0.1; done
ok=0; [ "$(redis-cli -p 6390 exists $T)" = 1 ] && [ "$(redis-cli -p 6390 dbsize)" -gt "$(cat /var/tmp/.lab_n)" ] && [ "$(redis-cli -p 6390 get order:7)" = "$(cat /var/tmp/.lab_v7)" ] && ok=1
redis-cli -p 6390 shutdown nosave >/dev/null 2>&1; redis-cli del $T >/dev/null; [ $ok = 1 ]''').replace('\n', '; ')
b.nt('주문을 담은 Redis 가 꺼져도 잃지 않게(AOF)',
     REDIS_NOTE + '\n\n이 Redis 는 처음에 캐시로 띄웠는데, 지금은 주문 키(`order:*`)를 담고 있습니다. 그런데 영속성이 모두 꺼져 있어(`save ""`, `appendonly no`) 서버가 죽으면 전부 사라집니다.\n\n'
     '**재시작하지 말고** AOF 를 켜서, 지금 있는 키와 앞으로 들어오는 쓰기가 갑자기 꺼져도 남게 하세요(잃어도 1초 안쪽). 다음에 설정 파일로 다시 띄워도 AOF 가 켜져 있어야 합니다.\n\n'
     '채점은 키 하나를 쓰고 1초 남짓 기다린 뒤 데이터 폴더(`/srv/lab/data`)를 복사해, 같은 설정 파일로 다른 포트에 띄워 봅니다(지금 죽었다 살아난 것과 같습니다).',
     'AOF 를 켜면 Redis 가 백그라운드에서 지금 데이터로 AOF 를 새로 씁니다. 끝났는지는 `INFO persistence` 의 `aof_rewrite_in_progress` 로 봅니다. 설정 파일에 남기는 것은 빈칸 문제를 보세요.',
     'redis-cli config set appendonly yes\n'
     'until redis-cli info persistence | grep -q "aof_rewrite_in_progress:0"; do sleep 0.2; done   # 지금 데이터를 담은 AOF 가 다 써질 때까지\n'
     'redis-cli config rewrite\ngrep appendonly /srv/lab/redis.conf\nls -l /srv/lab/data\n\n'
     '# 설정 파일만 appendonly yes 로 고치고 재시작하면 AOF 파일이 없어 빈 DB 로 뜬다. 실행 중에 켜고(지금 데이터를 AOF 로 옮김) CONFIG REWRITE 로 남기는 순서가 안전하다',
     redis_setup(CONF1, SEED1),
     [chk('갑자기 꺼졌다 같은 설정으로 다시 떠도 기존 주문과 방금 쓴 키가 남는다', CHK1)])

# ---- 실습 2: 퇴출 정책
CONF2 = BASE_CONF + 'save ""\nappendonly no\nmaxmemory 4mb\nmaxmemory-policy noeviction\n'
SEED2 = r'''awk 'BEGIN{v=sprintf("%0500d",0); for(i=1;i<=9000;i++) print "SET page:" i " " v}' | redis-cli >/dev/null
'''
CHK2_CONF = ('[ "$(redis-cli config get maxmemory | sed -n 2p)" = 4194304 ] && grep -qiE "^maxmemory +4mb" /srv/lab/redis.conf && '
             'P=$(redis-cli config get maxmemory-policy | sed -n 2p); case "$P" in allkeys-lru|allkeys-lfu) ;; *) exit 1;; esac; '
             'grep -qE "^maxmemory-policy +$P" /srv/lab/redis.conf')
CHK2_RUN = ('E0=$(redis-cli info stats | sed -n "s/^evicted_keys:\\([0-9]*\\).*/\\1/p"); '
            "awk 'BEGIN{v=sprintf(\"%0500d\",0); for(i=1;i<=3000;i++) print \"SET g:\" i \" \" v}' | redis-cli > /tmp/.g2; "
            'E1=$(redis-cli info stats | sed -n "s/^evicted_keys:\\([0-9]*\\).*/\\1/p"); '
            '[ "$(grep -c "^OK" /tmp/.g2)" = 3000 ] && [ "$E1" -gt "$E0" ]')
b.nt('꽉 찬 캐시가 새 값을 거절할 때(퇴출 정책)',
     REDIS_NOTE + '\n\n이 Redis 는 상품 화면 캐시(`page:*`, TTL 없음)로만 씁니다. 메모리 상한(`maxmemory 4mb`)에 닿자 새 캐시를 넣을 때마다 `OOM command not allowed` 오류가 납니다. 확인해 보세요:\n'
     '```\nredis-cli set page:new hello\n```\n'
     '**메모리 상한은 그대로 두고**, 꽉 차면 **가장 오래 안 쓴(또는 가장 덜 쓴) 캐시 키를 내보내고** 새 값을 받게 바꾸세요. 다음에 설정 파일로 다시 띄워도 유지되어야 합니다. '
     '채점은 500바이트 값 3000개를 새로 넣어 모두 성공하는지, 실제로 키가 내보내졌는지 봅니다.',
     '`maxmemory-policy` 의 값 가운데 TTL 이 있는 키만 고르는 것과 모든 키에서 고르는 것을 구별하세요. 이 앱은 TTL 을 붙이지 않습니다. `INFO stats` 의 `evicted_keys` 가 내보낸 키 수입니다.',
     'redis-cli config set maxmemory-policy allkeys-lru\nredis-cli config rewrite\nredis-cli set page:new hello\nredis-cli info stats | grep evicted_keys\n\n'
     '# TTL 없는 키만 있으면 volatile-lru 는 버릴 후보가 없어 그대로 OOM 이다. 캐시 전용이면 allkeys-lru(또는 lfu), 잃으면 안 되는 데이터가 섞였다면 Redis 를 나누거나 noeviction 으로 두고 감시한다',
     redis_setup(CONF2, SEED2),
     [chk('메모리 상한은 4mb 그대로이고 모든 키 대상 LRU·LFU 정책이 설정 파일에도 있다', CHK2_CONF),
      chk('꽉 찬 상태에서 새 값 3000개가 모두 들어가고 키가 내보내진다', CHK2_RUN)])

# ---- 실습 3: capped 컬렉션
JS3 = r'''
const lv = ['INFO', 'INFO', 'INFO', 'WARN', 'ERROR'];
const n = 4000 + Math.floor(Math.random() * 2000);
const base = Date.UTC(2026, 11, 20, 0, 0, 0);
const docs = [];
let t = base;
for (let i = 0; i < n; i++) { t += 1 + Math.floor(Math.random() * 2000); docs.push({ ts: new Date(t), level: lv[Math.floor(Math.random() * 5)], msg: 'req ' + Math.floor(Math.random() * 1e6) }); }
for (let i = docs.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [docs[i], docs[j]] = [docs[j], docs[i]]; }  // 들어온 순서는 시각과 다르다
db.applog.insertMany(docs);
const sorted = docs.map(d => d.ts.getTime()).sort((a, b) => a - b);
require('fs').writeFileSync('/var/tmp/.lab_cut', String(sorted[sorted.length - 2000]));
'''
CHK3_SHAPE = mq(r'''
const o = (db.getCollectionInfos({ name: 'applog' })[0] || {}).options || {};
const cut = Number(require('fs').readFileSync('/var/tmp/.lab_cut', 'utf8'));
const all = db.applog.find({}, { ts: 1 }).sort({ $natural: 1 }).toArray().map(d => d.ts.getTime());
const sortedNat = all.every((t, i) => i === 0 || t >= all[i - 1]);
print(o.capped === true && Number(o.max) === 2000 && Number(o.size) >= 1048576 && all.length === 2000 && all.every(t => t >= cut) && sortedNat ? 'OK' : 'NG ' + JSON.stringify(o) + ' ' + all.length + ' ' + sortedNat);
''')
CHK3_ROLL = mq(r'''
const first = db.applog.find().sort({ $natural: 1 }).limit(1).toArray()[0];
const now = new Date(Date.UTC(2027, 0, 1));
db.applog.insertMany(Array.from({ length: 5 }, (_, i) => ({ ts: new Date(now.getTime() + i), level: 'INFO', msg: 'probe' })));
const ok = db.applog.countDocuments() === 2000 && !db.applog.findOne({ _id: first._id }) && db.applog.find().sort({ $natural: -1 }).limit(1).toArray()[0].msg === 'probe';
print(ok ? 'OK' : 'NG');
''')
b.nt('최근 로그 2000건만 남는 컬렉션(capped)',
     MONGO_NOTE + '\n\n`applog` 컬렉션에 앱 로그가 쌓이는데 지우는 사람이 없어 계속 커집니다. 화면에서는 최근 로그만 봅니다. `applog` 를 다음처럼 바꾸세요.\n'
     '- **고정 크기(capped)** 컬렉션이고, 문서는 **최대 2000개**(크기 상한은 10MB)다. 꽉 차면 가장 먼저 들어온 문서가 저절로 밀려난다.\n'
     '- 지금 있는 로그 가운데 **시각(`ts`)이 가장 늦은 2000건**만 남기고, 들어간 순서가 시각 순서와 같게 한다(지금 컬렉션은 들어온 순서가 시각과 뒤섞여 있습니다).\n\n'
     '이름은 `applog` 그대로여야 합니다. 채점은 새 로그 몇 개를 넣어 가장 오래된 문서가 밀려나는지도 봅니다.',
     '이미 있는 컬렉션에 문서 수 상한을 붙이는 명령은 없습니다. 새 capped 컬렉션을 `db.createCollection(이름, {capped: true, size: ..., max: ...})` 로 만들고, 시각순으로 옮긴 뒤 이름을 바꿉니다(`renameCollection` 의 dropTarget).',
     "mongosh --quiet lab --eval '\n"
     'db.createCollection("applog_new", {capped: true, size: 10 * 1024 * 1024, max: 2000});\n'
     'const last = db.applog.find({}, {_id: 0}).sort({ts: -1}).limit(2000).toArray().reverse();   // 늦은 2000건을 시각순으로\n'
     'db.applog_new.insertMany(last);\n'
     'db.applog_new.renameCollection("applog", true);\n'
     "print(db.applog.isCapped(), db.applog.countDocuments())'\n\n"
     '# capped 컬렉션은 들어온 순서(natural order)대로 원형으로 쓰고 오래된 문서를 저절로 밀어낸다. 지우는 작업이 따로 없어 로그·최근 이벤트에 맞다. 대신 문서를 지우거나 크기를 키우는 수정은 못 한다',
     mongo_setup(JS3),
     [chk('capped(최대 2000개)이고 가장 늦은 2000건이 시각순으로 들어 있다', CHK3_SHAPE + ' | grep -qx OK'),
      chk('새 로그를 넣으면 가장 먼저 들어온 문서가 밀려난다', CHK3_ROLL + ' | grep -qx OK')])

# ---- 실습 4: RDB 스냅샷으로 점검용 복사본
SEED4 = r'''N=$(( 200 + RANDOM % 300 ))
awk -v n=$N -v s=$RANDOM 'BEGIN{srand(s); for(i=1;i<=n;i++) printf "HSET user:%d point %d grade %s\n", i, int(rand()*100000), (rand()<0.2?"vip":"basic")}' | redis-cli >/dev/null
echo $N > /var/tmp/.lab_n
K=$(( 1 + RANDOM % N )); echo $K > /var/tmp/.lab_k; redis-cli hget user:$K point > /var/tmp/.lab_p
'''
CONF4 = BASE_CONF + 'save ""\nappendonly no\n'
CHK4 = (r'''K=$(cat /var/tmp/.lab_k); [ -s /srv/lab/copy/dump.rdb ] && redis-cli -p 6380 ping 2>/dev/null | grep -q PONG && '''
        r'''redis-cli -p 6380 info replication | grep -q "^role:master" && [ "$(redis-cli -p 6380 dbsize)" = "$(cat /var/tmp/.lab_n)" ] && '''
        r'''[ "$(redis-cli -p 6380 hget user:$K point)" = "$(cat /var/tmp/.lab_p)" ] && [ "$(redis-cli dbsize)" = "$(cat /var/tmp/.lab_n)" ] && '''
        r'''[ "$(redis-cli -p 6380 config get dir | sed -n 2p)" = /srv/lab/copy ]''')
b.nt('RDB 스냅샷으로 점검용 복사본 띄우기',
     REDIS_NOTE + '\n\n6379 의 사용자 포인트 데이터를 분석팀이 들여다보고 싶어 합니다. 운영 Redis 에 직접 붙게 하지 말고, **지금 데이터의 스냅샷(RDB)** 을 떠서 따로 띄운 복사본을 주기로 했습니다.\n'
     '1. 6379 를 멈추지 말고 RDB 스냅샷을 떠서 `/srv/lab/copy/dump.rdb` 에 두세요(폴더는 직접 만듭니다).\n'
     '2. 그 파일을 읽는 두 번째 Redis 를 `127.0.0.1:6380` 에 띄우세요. 데이터 폴더는 `/srv/lab/copy`, 백그라운드로 띄웁니다. 6379 의 **복제본이 아니라** 혼자 서는 서버여야 합니다(분석팀이 무엇을 바꿔도 6379 에 영향이 없게).',
     '서버를 멈추지 않고 백그라운드에서 RDB 를 뜨는 명령이 있고, 끝났는지는 `INFO` 의 persistence 부분에서 봅니다. 원래 서버의 RDB 파일 위치는 설정에서 찾을 수 있고, redis-server 는 시작할 때 자기 데이터 폴더의 RDB 파일을 읽습니다.',
     'redis-cli bgsave\nuntil redis-cli info persistence | grep -q "rdb_bgsave_in_progress:0"; do sleep 0.2; done\n'
     'mkdir -p /srv/lab/copy && cp /srv/lab/data/dump.rdb /srv/lab/copy/\n'
     "redis-server --port 6380 --bind 127.0.0.1 --dir /srv/lab/copy --save '' --daemonize yes --pidfile /srv/lab/copy/redis.pid\n"
     'sleep 0.5; redis-cli -p 6380 dbsize; redis-cli dbsize\n\n'
     '# RDB 는 한 시점의 압축된 사진이라 백업·복사본 만들기에 알맞다(AOF 는 그 뒤의 쓰기를 이어 담는다). BGSAVE 는 fork 로 떠서 서버를 멈추지 않지만, 쓰기가 많으면 바뀐 페이지만큼 메모리가 더 든다',
     redis_setup(CONF4, SEED4),
     [chk('6380 이 /srv/lab/copy 의 스냅샷을 읽은 독립 서버이고 데이터가 같다', CHK4)])

if __name__ == '__main__':
    preview(b)
