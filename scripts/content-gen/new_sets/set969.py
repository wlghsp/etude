import sys, os, base64, binascii; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 969: Redis Cluster 실습 (단원 31 "Redis", 968 Sentinel 실습 뒤).
# DB 2차 빈틈 C(docs/research/db_book_backlog_2026-12-03.md "2차"). 401 은 해시 슬롯·해시 태그를 퀴즈로만 묻고 Cluster 실습이 없다(cluster-enabled 0건).
# 샌드박스(etude-linux, Redis 6.0.16)에서 확인: 한 컨테이너에 cluster-enabled 노드 여섯(7000~7005)을 띄우고 redis-cli --cluster create ... --cluster-replicas 1
#   이 1초 안에 끝난다. -c 없이 다른 노드의 키를 쓰면 MOVED, 슬롯이 다른 키를 한 번에 쓰면 CROSSSLOT. cluster-config-file 은 --dir 기준 상대 경로.
# 새 각도:
#  1 노드 여섯으로 주인 셋·복제본 셋 클러스터 만들기
#  2 키가 어느 슬롯·어느 노드에 있는지 찾기(CLUSTER KEYSLOT, 슬롯 범위), -c 로 따라가기
#  3 장바구니 키 두 개를 한 번에 쓰다 CROSSSLOT: 해시 태그로 같은 슬롯에 모으기
#  4 노드를 하나 더 붙이고 슬롯을 옮겨(reshard) 새 주인에게 일 나눠 주기, 데이터는 그대로
# 기대값은 CRC16(XMODEM) % 16384 로 생성 때 계산한다(Redis 키 슬롯 규칙, 해시 태그 포함).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def crc16(data: bytes) -> int:
    return binascii.crc_hqx(data, 0)
def keyslot(k: str) -> int:
    s = k.find('{')
    if s != -1:
        e = k.find('}', s + 1)
        if e != -1 and e != s + 1:
            k = k[s + 1:e]
    return crc16(k.encode()) % 16384

D = '/srv/lab/cluster'
PORTS = (7000, 7001, 7002, 7003, 7004, 7005)
LIVE = "ps -eo stat=,comm= | awk '$1 !~ /^Z/ && $2 == \"redis-server\"' | grep -q ."
KILL = "pkill -x redis-server >/dev/null 2>&1; for i in $(seq 1 30); do " + LIVE + " || break; sleep 0.2; done"
def node(p):
    return (f"mkdir -p {D}/{p}; redis-server --port {p} --cluster-enabled yes --cluster-config-file nodes.conf --cluster-node-timeout 3000 "
            f"--dir {D}/{p} --daemonize yes --save '' --appendonly no >/dev/null 2>&1")
NODES = KILL + f"; rm -rf {D}; " + "; ".join(node(p) for p in PORTS) + "; for i in $(seq 1 40); do redis-cli -p 7005 ping >/dev/null 2>&1 && break; sleep 0.25; done"
ADDRS = ' '.join(f'127.0.0.1:{p}' for p in PORTS)
CREATE = (f"redis-cli --cluster create {ADDRS} --cluster-replicas 1 --cluster-yes >/dev/null 2>&1; "
          "for i in $(seq 1 40); do [ \"$(redis-cli -p 7000 cluster info 2>/dev/null | tr -d '\\r' | grep -c '^cluster_state:ok')\" = 1 ] && "
          "[ \"$(redis-cli -p 7000 cluster nodes 2>/dev/null | grep -c slave)\" = 3 ] && break; sleep 0.25; done")
READY = NODES + "; " + CREATE

INFO_OK = "[ \"$(redis-cli -p 7000 cluster info 2>/dev/null | tr -d '\\r' | grep -c '^cluster_state:ok')\" = 1 ]"
def masters_with_slots(n):   # 슬롯을 가진 주인 수
    return f"[ \"$(redis-cli -p 7000 cluster nodes 2>/dev/null | awk '$3 ~ /master/ && $3 !~ /fail/ && NF >= 9' | wc -l)\" = {n} ]"

b = SetBuilder(969, 'Redis Cluster 실습: 노드 여섯으로 클러스터 만들기, 키가 사는 노드 찾기, 해시 태그, 노드 늘리고 슬롯 옮기기',
               '데이터가 한 서버 메모리를 넘거나 쓰기가 한 서버로 모자라면 Redis Cluster 로 키를 여러 주인에게 나눕니다. 노드 여섯으로 주인 셋·복제본 셋 클러스터를 만들고, '
               '키가 16384 개 해시 슬롯 중 어디에 들어가 어느 노드에 사는지 찾고, 여러 키를 한 번에 다루려다 만나는 CROSSSLOT 을 해시 태그로 풀고, 노드를 하나 더 붙여 슬롯을 옮겨 봅니다.',
               'linux', '데이터베이스', 31, 126, '🧩',
               [{"title": "Redis Cluster 확장", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/scaling/"},
                {"title": "Redis Cluster 명세(키 분배·해시 태그)", "url": "https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/"}], 969)
b.use_case = 'Redis 한 대로 메모리나 쓰기가 모자라 키를 여러 서버로 나눌 때, 클러스터에서 여러 키 명령이 CROSSSLOT 으로 실패하거나 노드를 늘릴 때'

ENV = (f'이 컨테이너에 클러스터 모드(`cluster-enabled yes`)로 띄운 Redis 노드 여섯 개가 있습니다. 포트는 **7000 ~ 7005** 이고 데이터 폴더는 `{D}/포트` 입니다. '
       'Redis Cluster 는 키마다 `CRC16(키) % 16384` 로 **해시 슬롯**을 정하고, 슬롯 범위를 주인 노드들이 나눠 맡습니다.\n\n')

# ---------------------------------------------------------------- 1 클러스터 만들기
b.nt('노드 여섯으로 주인 셋·복제본 셋 클러스터 만들기',
     ENV + '노드들은 떠 있지만 아직 서로 모르는 상태라 키를 쓸 수 없습니다(`CLUSTERDOWN`). 여섯 노드로 **주인 3개, 주인마다 복제본 1개**인 클러스터를 만드세요. '
     '16384 개 슬롯이 모두 주인에게 나뉘어 `cluster_state:ok` 가 되어야 합니다.',
     'redis-cli 에는 클러스터를 관리하는 `--cluster` 하위 명령 묶음이 있고, `redis-cli --cluster help` 에 클러스터를 만드는 하위 명령이 있습니다. 노드 주소를 모두 적고, 주인마다 복제본을 몇 개 둘지 옵션으로 정합니다. 확인을 묻는 질문에는 `--cluster-yes` 로 미리 답할 수 있습니다.',
     f"redis-cli --cluster create {ADDRS} \\\n  --cluster-replicas 1 --cluster-yes\nredis-cli -p 7000 cluster info | head -3\nredis-cli -p 7000 cluster nodes\n\n"
     "# --cluster-replicas 1 이면 여섯 중 셋을 주인으로 골라 슬롯을 0-5460, 5461-10922, 10923-16383 처럼 나누고, 나머지 셋을 각 주인의 복제본으로 붙인다.\n"
     "# 주인이 죽으면 그 복제본이 다른 주인들의 투표로 승격된다(Sentinel 없이 클러스터가 스스로 한다)",
     NODES + "; " + CLEAN,
     [chk('클러스터 상태가 ok 이고 16384 슬롯이 모두 맡겨졌다',
          "for i in $(seq 1 30); do " + INFO_OK + " && [ \"$(redis-cli -p 7000 cluster info | tr -d '\\r' | grep '^cluster_slots_assigned:' | cut -d: -f2)\" = 16384 ] && exit 0; sleep 0.25; done; exit 1"),
      chk('슬롯을 맡은 주인이 셋이다', "for i in $(seq 1 20); do " + masters_with_slots(3) + " && exit 0; sleep 0.25; done; exit 1"),
      chk('주인마다 복제본이 하나씩 붙어 있다',
          "for i in $(seq 1 20); do n=$(redis-cli -p 7000 cluster nodes | awk '$3 ~ /slave/ {print $4}' | sort | uniq -c | awk '$1 == 1' | wc -l); [ \"$n\" = 3 ] && exit 0; sleep 0.25; done; exit 1")])

# ---------------------------------------------------------------- 2 키가 사는 노드 찾기
KEY2 = 'order:2026:777'
SLOT2 = keyslot(KEY2)
OWNER = (f"redis-cli -p 7000 cluster nodes | awk -v s={SLOT2} '$3 ~ /master/ {{ for (i = 9; i <= NF; i++) {{ split($i, r, \"-\"); if (r[2] == \"\") r[2] = r[1]; "
         "if (s >= r[1] && s <= r[2]) { split($2, a, \"@\"); print a[1] } } }'")
b.nt('주문 키가 어느 노드에 사는지 찾고 값 쓰기',
     ENV + '클러스터(주인 셋·복제본 셋)가 만들어져 있습니다. 운영자가 `redis-cli -p 7000 set ' + KEY2 + ' paid` 를 쳤더니 `MOVED` 오류가 났습니다.\n\n'
     f'1. `/tmp/q2.txt` 첫째 줄에 키 `{KEY2}` 의 **슬롯 번호**, 둘째 줄에 그 슬롯을 맡은 **주인 노드 주소**(`127.0.0.1:포트`)를 적으세요.\n'
     f'2. 그 키에 값 `paid` 를 저장하세요.',
     '키의 슬롯을 알려 주는 `cluster` 하위 명령이 있고, `cluster nodes` 의 주인 줄 끝에 맡은 슬롯 범위가 나옵니다. MOVED 는 "그 슬롯은 저 노드에 있다" 는 안내이고, `redis-cli -c` 는 이 안내를 따라 자동으로 옮겨 갑니다.',
     f"slot=$(redis-cli -p 7000 cluster keyslot {KEY2}); echo $slot > /tmp/q2.txt\n"
     "redis-cli -p 7000 cluster nodes | grep master   # 줄 끝의 슬롯 범위(예: 5461-10922)를 보고 맡은 노드를 찾는다\n"
     "redis-cli -p 7000 cluster nodes | awk -v s=$slot '$3 ~ /master/ { for (i = 9; i <= NF; i++) { split($i, r, \"-\"); if (s >= r[1] && s <= r[2]) { split($2, a, \"@\"); print a[1] } } }' >> /tmp/q2.txt\n"
     f"redis-cli -c -p 7000 set {KEY2} paid\ncat /tmp/q2.txt\n\n"
     "# 클러스터 노드는 자기 슬롯이 아닌 키를 대신 처리하지 않고 MOVED 슬롯 주소 로 돌려보낸다. 클러스터를 지원하는 클라이언트(redis-cli -c 포함)는\n"
     "# 이 답을 따라가고, 슬롯 지도를 기억해 다음부터는 처음부터 맞는 노드로 보낸다",
     READY + "; " + CLEAN,
     [chk('첫째 줄의 슬롯 번호가 맞다', f"[ \"$(sed -n 1p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = {SLOT2} ]"),
      chk('둘째 줄이 그 슬롯을 맡은 주인 노드 주소다', f"o=$({OWNER}); [ -n \"$o\" ] && [ \"$(sed -n 2p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = \"$o\" ]"),
      chk('키에 paid 가 저장되어 있다', f"[ \"$(redis-cli -c -p 7000 get {KEY2} 2>/dev/null)\" = paid ]")])

# ---------------------------------------------------------------- 3 해시 태그
CART_SH = ('#!/bin/sh\n# 장바구니에 상품을 담고 합계를 한 번에 저장한다 (두 값이 어긋나지 않게 MSET 한 번으로)\n'
           '. /srv/lab/keys.conf\n'
           'redis-cli -c -p 7000 mset "$ITEMS_KEY" "sku-1,sku-7" "$TOTAL_KEY" 73000\n')
KEYS_CONF = '# 장바구니 키 이름 규칙 (사용자 42)\nITEMS_KEY=cart:42:items\nTOTAL_KEY=cart:42:total\n'
assert keyslot('cart:42:items') != keyslot('cart:42:total')
b.nt('장바구니 두 키를 한 번에 쓰다 CROSSSLOT: 같은 슬롯에 모으기',
     ENV + f'클러스터가 만들어져 있습니다. 장바구니 저장 스크립트 `/srv/lab/cart.sh` 가 상품 목록과 합계 두 키를 `MSET` 한 번으로 쓰는데, '
     '`CROSSSLOT Keys in request don\'t hash to the same slot` 오류로 실패합니다. 키 이름은 `/srv/lab/keys.conf` 에서 정합니다.\n\n'
     '`keys.conf` 의 키 이름 규칙을 고쳐 `sh /srv/lab/cart.sh` 가 성공하게 하세요. 두 키 이름에는 여전히 `cart`, `42`, 그리고 각각 `items`·`total` 이 들어가야 하고, `cart.sh` 는 고치지 않습니다.',
     '여러 키 명령은 모든 키가 같은 슬롯일 때만 됩니다. 키 이름의 일부를 중괄호로 감싸면 그 부분만으로 슬롯을 계산합니다.',
     "cat > /srv/lab/keys.conf <<'EOF'\nITEMS_KEY={cart:42}:items\nTOTAL_KEY={cart:42}:total\nEOF\nsh /srv/lab/cart.sh\n"
     "redis-cli -p 7000 cluster keyslot '{cart:42}:items'\nredis-cli -p 7000 cluster keyslot '{cart:42}:total'\n\n"
     "# 해시 태그 {cart:42} 가 있으면 중괄호 안만으로 슬롯을 정하므로, 같은 사용자의 장바구니 키는 한 노드에 모이고 MSET·MULTI·Lua 를 함께 쓸 수 있다.\n"
     "# 태그를 너무 넓게(예: 모든 키에 {cart}) 잡으면 한 슬롯·한 노드에 몰리니 사용자 단위처럼 고르게 퍼지는 값을 태그로 쓴다",
     READY + "; mkdir -p /srv/lab; " + put('/srv/lab/cart.sh', CART_SH) + "; " + put('/srv/lab/keys.conf', KEYS_CONF) + "; chmod 666 /srv/lab/keys.conf; " + CLEAN,
     [chk('cart.sh 는 처음 그대로다', f"[ \"$(md5sum < /srv/lab/cart.sh | cut -c1-32)\" = '{__import__('hashlib').md5(CART_SH.encode()).hexdigest()}' ]"),
      chk('두 키 이름에 cart·42 와 각각 items·total 이 들어 있고 서로 다르다',
          ". /srv/lab/keys.conf && case \"$ITEMS_KEY\" in *cart*) ;; *) exit 1;; esac && case \"$ITEMS_KEY\" in *42*) ;; *) exit 1;; esac && case \"$ITEMS_KEY\" in *items*) ;; *) exit 1;; esac "
          "&& case \"$TOTAL_KEY\" in *cart*) ;; *) exit 1;; esac && case \"$TOTAL_KEY\" in *42*) ;; *) exit 1;; esac && case \"$TOTAL_KEY\" in *total*) ;; *) exit 1;; esac && [ \"$ITEMS_KEY\" != \"$TOTAL_KEY\" ]"),
      chk('cart.sh 가 성공해 두 값이 저장된다',
          ". /srv/lab/keys.conf && sh /srv/lab/cart.sh 2>&1 | grep -q '^OK' && [ \"$(redis-cli -c -p 7000 get \"$TOTAL_KEY\" 2>/dev/null)\" = 73000 ] "
          "&& [ \"$(redis-cli -c -p 7000 get \"$ITEMS_KEY\" 2>/dev/null)\" = 'sku-1,sku-7' ]")])

# ---------------------------------------------------------------- 4 노드 늘리고 슬롯 옮기기
N4 = 3000
LOAD = f"for i in $(seq 1 {N4}); do echo \"SET user:$i v$i\"; done | redis-cli -c -p 7000 >/dev/null 2>&1"
def keycount():
    return "$(for p in 7000 7001 7002 7003 7004 7005 7006; do redis-cli -p $p role 2>/dev/null | head -1 | grep -q master && redis-cli -p $p dbsize 2>/dev/null; done | awk '{s += $1} END {print s + 0}')"
b.nt('노드 하나를 더 붙여 슬롯 1000 개를 옮기기',
     ENV + f'클러스터(주인 셋·복제본 셋)에 `user:1` ~ `user:{N4}` 키 {N4} 개가 들어 있습니다. 주인들의 메모리가 차 가고 있어 노드를 하나 늘립니다.\n\n'
     f'포트 **7006** 으로 클러스터 모드 노드를 새로 띄우고(데이터 폴더 `{D}/7006`, 다른 노드와 같은 방식) 클러스터에 **주인으로** 붙인 뒤, 기존 주인들에게서 **슬롯 1000 개 이상**을 옮겨 오세요. '
     '옮기는 동안과 뒤에도 키는 하나도 사라지면 안 됩니다.',
     '노드를 띄우는 옵션은 다른 노드와 같습니다(`ps -ef | grep redis` 로 확인). 1번 과제처럼 `redis-cli --cluster` 하위 명령 묶음(`redis-cli --cluster help`)에 노드를 붙이는 명령과 슬롯을 옮기는 명령이 있습니다. 옮길 때는 받을 노드의 ID(`cluster nodes` 첫 칸)가 필요합니다.',
     f"mkdir -p {D}/7006\nredis-server --port 7006 --cluster-enabled yes --cluster-config-file nodes.conf --cluster-node-timeout 3000 --dir {D}/7006 --daemonize yes --save '' --appendonly no\n"
     "redis-cli --cluster add-node 127.0.0.1:7006 127.0.0.1:7000\nsleep 2\n"
     "id=$(redis-cli -p 7006 cluster myid)\n"
     "redis-cli --cluster reshard 127.0.0.1:7000 --cluster-from all --cluster-to $id --cluster-slots 1000 --cluster-yes >/dev/null\n"
     "redis-cli --cluster check 127.0.0.1:7000 | tail -3\n\n"
     "# add-node 는 빈 주인을 붙일 뿐 슬롯을 주지 않는다. reshard 가 슬롯을 하나씩 MIGRATING/IMPORTING 상태로 표시하고 그 슬롯의 키를 MIGRATE 로 옮긴다.\n"
     "# 옮기는 중에 옛 노드에 없는 키를 물으면 ASK 로 새 노드를 한 번만 가리킨다(MOVED 와 달리 슬롯 지도는 아직 바꾸지 않음)",
     READY + "; " + LOAD + "; " + CLEAN,
     [chk('7006 이 클러스터의 주인이다',
          "redis-cli -p 7006 role 2>/dev/null | head -1 | grep -q master && redis-cli -p 7000 cluster nodes 2>/dev/null | grep -q '127.0.0.1:7006@'"),
      chk('7006 이 슬롯 1000 개 이상을 맡고 클러스터 상태가 ok 다',
          "for t in $(seq 1 20); do " + INFO_OK + " && n=$(redis-cli -p 7000 cluster nodes | awk '$2 ~ /^127.0.0.1:7006@/ { for (i = 9; i <= NF; i++) { split($i, r, \"-\"); if (r[2] == \"\") r[2] = r[1]; s += r[2] - r[1] + 1 } } END { print s + 0 }') && [ \"$n\" -ge 1000 ] && exit 0; sleep 0.25; done; exit 1"),
      chk(f'키 {N4} 개가 모두 남아 있다', f"[ \"{keycount()}\" = {N4} ] && [ \"$(redis-cli -c -p 7000 get user:{N4} 2>/dev/null)\" = v{N4} ]"),
      chk('7006 에 옮겨 온 키가 실제로 들어 있다', "[ \"$(redis-cli -p 7006 dbsize 2>/dev/null)\" -gt 0 ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('MOVED 와 ASK 의 차이',
         '클러스터 클라이언트가 받는 MOVED 와 ASK 응답에 대해 맞는 설명은?',
         '슬롯이 이미 다른 노드로 넘어갔는지, 넘어가는 중인지 생각해 보세요.',
         ['MOVED 는 슬롯 주인이 바뀌었으니 지도를 고치라는 뜻이고, ASK 는 옮기는 중인 키라 이번 한 번만 저쪽에 물으라는 뜻이다',
          'MOVED 는 이번 한 번만 저쪽에 물으라는 뜻이고, ASK 는 슬롯 주인이 바뀌었으니 클라이언트 지도를 고치라는 뜻이다',
          '둘 다 같은 뜻이지만 MOVED 는 주인 노드가, ASK 는 복제본 노드가 돌려준다는 점만 다르다',
          'MOVED 는 키가 없다는 뜻이고 ASK 는 키가 있지만 다른 노드가 잠그고 있으니 잠시 뒤 다시 하라는 뜻이다'], 0,
         'MOVED 는 그 슬롯을 이제 다른 노드가 맡는다는 뜻이라, 클라이언트는 슬롯 지도를 갱신하고 앞으로 그 슬롯은 새 노드로 보냅니다. ASK 는 reshard 중에 옛 노드에 이미 없는 키를 물었을 때 돌아오며, '
         '이번 요청만 새 노드에 ASKING 과 함께 보내고 지도는 바꾸지 않습니다(슬롯 이동이 끝나면 그때 MOVED 가 됩니다). 둘 다 주인 노드가 돌려주고, 키 존재나 잠금과는 관계없습니다.')
b.choice('해시 태그를 잘못 잡았을 때',
         '여러 키 명령을 쓰려고 모든 장바구니 키를 `{cart}:42:items`, `{cart}:43:items` … 처럼 `{cart}` 태그로 바꿨습니다. 어떤 문제가 생길까요?',
         '중괄호 안만으로 슬롯을 계산한다면, 이 키들의 슬롯은 몇 가지가 될까요?',
         ['모든 장바구니 키가 슬롯 하나, 노드 하나에 몰려 그 노드만 메모리와 부하가 넘친다',
          '중괄호가 같은 키는 클러스터가 하나로 합쳐 저장하므로 사용자끼리 장바구니가 섞인다',
          '해시 태그는 키 이름 맨 끝에 와야 하므로 앞에 쓴 {cart} 는 무시되고 아무 효과도 없다',
          '같은 슬롯의 키가 많아지면 클러스터가 자동으로 슬롯을 쪼개 다른 노드로 나눠 준다'], 0,
         '해시 태그가 있으면 중괄호 안(`cart`)만으로 슬롯을 계산하므로 모든 장바구니 키가 슬롯 하나에 들어가고, 그 슬롯을 맡은 노드 하나에 메모리와 요청이 몰립니다. 슬롯은 자동으로 쪼개지지 않습니다. '
         '태그는 키의 어느 위치에 있어도 되고, 키가 합쳐지지도 않습니다. 함께 다뤄야 하는 묶음 단위(사용자 42 의 장바구니 → `{cart:42}`)로 좁게 잡아야 고르게 퍼집니다.')
b.fill('키의 슬롯 번호 구하기',
       '키 `user:1000` 이 들어갈 해시 슬롯 번호를 클러스터에 묻는 명령을 완성하세요. 슬롯은 모두 몇 개인지도 채우세요.',
       '키(key)의 슬롯(slot)을 묻는 하위 명령입니다. 슬롯 수는 2 의 14제곱입니다.',
       'redis-cli -p 7000 cluster {0} user:1000     # 0 ~ ({1} - 1) 사이의 번호',
       ['keyslot', '16384', 'getkeysinslot', '65536', 'countkeysinslot'], [0, 1],
       '`CLUSTER KEYSLOT 키` 는 그 키의 슬롯 번호를 돌려줍니다. 슬롯은 모두 16384 개(0 ~ 16383)이고 `CRC16(키) % 16384` 로 정합니다. `GETKEYSINSLOT` 은 슬롯 안의 키 목록, `COUNTKEYSINSLOT` 은 슬롯 안의 키 개수를 돌려줍니다.')
b.order('클러스터에 주인 노드 하나를 늘리는 순서',
        '운영 중인 클러스터에 주인 노드를 하나 더해 일을 나누는 순서로 놓으세요.',
        '노드는 떠 있어야 붙일 수 있고, 붙어 있어야 슬롯을 받을 수 있습니다.',
        ['redis-cli --cluster reshard 로 기존 주인들의 슬롯 일부를 새 노드로 옮긴다',
         'cluster-enabled yes 로 새 노드를 띄운다',
         '슬롯을 다 옮긴 뒤 redis-cli --cluster check 로 모든 슬롯이 맡겨졌고 열린 슬롯이 없는지 확인한다',
         'redis-cli --cluster add-node 로 새 노드를 클러스터에 붙인다(슬롯 없는 주인이 된다)'], [1, 3, 0, 2],
        '클러스터 모드로 새 노드를 띄우고, add-node 로 붙이면 슬롯이 없는 주인이 됩니다. 그다음 reshard 로 슬롯과 그 안의 키를 옮겨 와야 일을 나눠 받고, 끝나면 check 로 16384 슬롯이 모두 맡겨졌고 옮기다 멈춘(열린) 슬롯이 없는지 봅니다. '
        '복제본까지 두려면 노드를 하나 더 띄워 add-node --cluster-slave 로 새 주인에 붙입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 키의 슬롯 번호를 구한다
redis-cli -p 7000 cluster keyslot order:2026:777

# 주인 노드마다 줄 끝에 맡은 슬롯 범위가 나온다. 위 번호가 들어가는 줄의 주소를 찾는다
redis-cli -p 7000 cluster nodes | grep master

# 슬롯 번호와 주인 주소(@ 앞까지)를 적는다
echo 11842 > /tmp/q2.txt
echo 127.0.0.1:7002 >> /tmp/q2.txt

# -c 를 붙이면 MOVED 안내를 따라 맞는 노드로 가서 저장한다
redis-cli -c -p 7000 set order:2026:777 paid

# 클러스터 노드는 자기 슬롯이 아닌 키를 대신 처리하지 않고 'MOVED 슬롯 주소' 로 돌려보낸다. 클러스터를 지원하는 클라이언트는 슬롯 지도를 기억해 다음부터는 처음부터 맞는 노드로 보낸다''',
})

if __name__ == '__main__':
    preview(b)
