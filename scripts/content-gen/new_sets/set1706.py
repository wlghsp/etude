import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_NOTE, MONGO_NOTE, put, ts_setup, mongo_setup, mq, q
# 세트 1706: NoSQL·시계열 단원 186(NoSQL 고르기와 모델 종류) 두 번째 세트. 객관식 4 + 빈칸 1 + 실습 3.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1696 은 모델 종류·CAP·JSONB·$jsonSchema·버킷 패턴이었다. 여기서는 저장소를 "함께 쓰는" 방식을 다룬다:
#   관계형 DB 앞의 Redis 캐시(cache-aside, 갱신 때 지우기), 문서가 끝없이 커지는 것을 막는 부분 포함(subset) 패턴, 스키마 버전 필드로 옛 문서 옮기기.
# 실습 1 은 PostgreSQL(tsdb-lab-start)과 Redis 를 함께 띄운다(MongoDB 와 함께 띄우지 않는다. 명세 3절 메모리). DB 를 읽은 횟수는 pg_stat_user_tables 의 idx_scan 증가로 센다.
# 실제로 확인한 것(PG17): psql -c 한 번이 끝나면 테이블 통계가 바로 반영된다(세션 종료 때 flush).

DOCS = [{"title": "AWS: Caching patterns (cache-aside)", "url": "https://docs.aws.amazon.com/whitepapers/latest/database-caching-strategies-using-redis/caching-patterns.html"},
        {"title": "MongoDB 블로그: Building with Patterns - The Subset Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-subset-pattern"},
        {"title": "MongoDB 블로그: Building with Patterns - The Schema Versioning Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-schema-versioning-pattern"}]

REDIS = r'''mkdir -p /run/redislab
if [ -f /run/redislab/redis.pid ]; then p=$(cat /run/redislab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/redislab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/redislab/redis.pid --logfile /run/redislab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def retry_setup(js):
    return mongo_setup('', after=put('/var/tmp/.s.js', js) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; '
                       'mongosh --quiet lab /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n')


b = SetBuilder(1706, 'NoSQL 고르기 2: 관계형 DB 앞의 캐시, 커지는 문서 나누기, 스키마 버전 옮기기',
               '저장소 하나만 고르는 것이 아니라 함께 쓰고 바꿔 가는 방법을 다룹니다. 관계형 DB 앞에 Redis 캐시를 두고 갱신 때 캐시를 지우는 cache-aside, '
               '리뷰처럼 끝없이 쌓이는 배열을 최근 몇 개만 남기고 나누는 부분 포함 패턴, 문서 모양이 바뀔 때 버전 필드로 옛 문서를 옮기는 방법입니다.',
               'linux-nosql', 'NoSQL·시계열', 186, 8, '🧩', DOCS, 1706)
b.use_case = '"DB 가 느리니 Redis 를 붙이자", "상품 문서가 16MB 를 넘는다", "필드 이름을 바꿔야 한다" 같은 상황에서 저장소를 함께 쓰고 바꾸는 방법을 직접 해 볼 수 있어요.'

b.choice('캐시를 갱신하는 순서',
         'PostgreSQL 앞에 Redis 캐시(cache-aside)를 두었습니다. 상품 가격을 바꿀 때 가장 안전한 순서는?',
         '캐시에 새 값을 쓰는 것과 캐시를 지우는 것 중 어느 쪽이 경쟁에 덜 취약할까요?',
         ['DB 를 고친 뒤 캐시 키를 지운다', '캐시에 새 값을 쓴 뒤 DB 를 고친다', 'DB 를 고친 뒤 캐시에 새 값을 쓴다', '캐시를 지운 뒤 DB 를 고친다'], 0,
         'DB 를 먼저 고치고 캐시를 지우면, 다음 읽기가 DB 의 새 값을 읽어 캐시를 채웁니다. 캐시에 새 값을 직접 쓰면 두 갱신이 엇갈릴 때 옛 값이 캐시에 남을 수 있고, '
         '캐시를 먼저 지우면 DB 를 고치기 전에 다른 요청이 옛 값을 다시 채웁니다. 그래도 남는 틈을 막으려고 TTL 을 함께 겁니다.')
b.choice('문서 DB 에 잘 맞는 데이터',
         '다음 중 MongoDB 같은 문서 DB 로 옮겼을 때 가장 이득이 큰 데이터는?',
         '한 번에 통째로 읽고 쓰는 덩어리인지 보세요.',
         ['모양이 제각각인 상품 상세를 한 번에 읽는 화면', '계좌 사이 이체처럼 여러 행을 함께 고치는 원장', '여러 테이블을 자유롭게 조인하는 매출 분석', '친구의 친구를 여러 단계 따라가는 추천'], 0,
         '문서 DB 는 함께 읽고 쓰는 데이터를 한 문서에 담을 때 빛납니다(집합체 단위). 여러 문서에 걸친 엄격한 트랜잭션은 관계형이, 임의 조인 분석은 관계형·분석 DB 가, '
         '여러 단계 관계 탐색은 그래프 DB 가 더 맞습니다.')
b.choice('두 저장소에 같은 데이터를 둘 때',
         '주문은 PostgreSQL 에 저장하고, 검색용 사본을 Elasticsearch 에 둡니다. 앱이 PostgreSQL 에 쓴 뒤 Elasticsearch 에도 쓰는 방식의 문제와 흔한 해결은?',
         '두 쓰기는 한 트랜잭션이 아닙니다.',
         ['한쪽만 성공할 수 있어 변경 로그(CDC)로 옮긴다', '두 쓰기를 동시에 보내면 항상 둘 다 성공한다', 'Elasticsearch 가 실패하면 PostgreSQL 이 되돌린다', '검색 사본은 틀려도 되므로 맞출 필요가 없다'], 0,
         '이중 쓰기는 중간에 실패하면 두 저장소가 어긋납니다. DB 의 변경 로그를 읽어 다른 저장소로 옮기는 CDC(Debezium 등)나 아웃박스 패턴을 쓰면 DB 에 커밋된 것만 순서대로 옮겨집니다. '
         '사본은 잠깐 늦을 수 있다(최종 일관성)는 점을 화면 설계에 반영합니다.')
b.choice('끝없이 커지는 배열',
         '상품 문서에 리뷰를 모두 배열로 넣었더니 인기 상품 문서가 몇 MB 가 되었습니다. 상품 화면은 최근 리뷰 3개와 리뷰 수만 보여 줍니다. 알맞은 모델은?',
         '자주 읽는 부분과 가끔 읽는 부분을 나눕니다.',
         ['최근 3개와 개수만 상품에, 전체는 리뷰 컬렉션에', '리뷰를 모두 상품 문서에 그대로 두고 압축한다', '상품을 리뷰마다 복사해 여러 문서로 나눈다', '리뷰 배열 대신 리뷰를 문자열 하나로 합친다'], 0,
         '부분 포함(subset) 패턴입니다. 화면에 필요한 최근 몇 개만 포함하면 상품 문서가 작게 유지되고(16MB 제한, 작업 메모리), 전체 리뷰는 따로 페이지로 읽습니다. '
         '리뷰를 쓸 때 두 곳을 함께 고쳐야 하는 비용이 생깁니다.')
b.fill('최근 3개만 남기며 넣기',
       '상품 문서의 `recent_reviews` 배열 앞에 새 리뷰를 넣고, 최근 3개만 남깁니다. 빈칸을 채우세요.',
       '$push 의 수정자 두 개입니다.',
       'db.products.updateOne({ _id: 7 }, { $push: { recent_reviews: { $each: [review], {0}: 0, {1}: 3 } }, $inc: { review_count: 1 } })',
       ['$position', '$slice', '$sort', '$limit', '$first', '$top'], [0, 1],
       '`$position: 0` 은 배열 맨 앞에 넣고, `$slice: 3` 은 앞에서 3개만 남깁니다. `$slice: -3` 이면 뒤에서 3개입니다. 이 두 수정자는 `$each` 와 함께 써야 합니다.')

# ---- 실습 1: cache-aside
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE products(id int PRIMARY KEY, name text NOT NULL, price int NOT NULL);
INSERT INTO products SELECT i, 'item' || i, 1000 + (random() * 90)::int * 100 FROM generate_series(1, 200) i;
'''
GET0 = '''#!/bin/sh
# 사용: sh /srv/lab/get.sh <상품 id>   → "이름 가격" 한 줄
psql -At -F' ' -c "SELECT name, price FROM products WHERE id = $1"
'''
UPD0 = '''#!/bin/sh
# 사용: sh /srv/lab/update.sh <상품 id> <새 가격>
psql -q -c "UPDATE products SET price = $2 WHERE id = $1"
'''
READS = q("SELECT coalesce(idx_scan, 0) + coalesce(seq_scan, 0) FROM pg_stat_user_tables WHERE relname = 'products'")
CA = ('ID=$(( 1 + $(od -An -N2 -tu2 /dev/urandom) % 200 )); redis-cli --scan --pattern "*$ID*" | xargs -r redis-cli DEL >/dev/null; '
      f'R0=$({READS}); A=$(timeout 5 sh /srv/lab/get.sh $ID 2>/dev/null); B=$(timeout 5 sh /srv/lab/get.sh $ID 2>/dev/null); C=$(timeout 5 sh /srv/lab/get.sh $ID 2>/dev/null); R1=$({READS}); '
      f'E=$({q("SELECT name || chr(32) || price FROM products WHERE id = $ID")}); '
      '[ "$A" = "$E" ] && [ "$B" = "$E" ] && [ "$C" = "$E" ] && [ $((R1 - R0)) -le 2 ] && '
      'K=$(redis-cli --scan --pattern "*$ID*" | head -1) && [ -n "$K" ] && T=$(redis-cli TTL "$K") && [ "$T" -gt 0 ] && [ "$T" -le 300 ] && '
      'timeout 5 sh /srv/lab/update.sh $ID 77700 >/dev/null 2>&1; '
      f'[ "$({q("SELECT price FROM products WHERE id = $ID")})" = 77700 ] && [ "$(timeout 5 sh /srv/lab/get.sh $ID 2>/dev/null | cut -d" " -f2)" = 77700 ]')
b.nt('느린 상품 조회 앞에 Redis 캐시 두기',
     TS_NOTE + ' 같은 터미널에 Redis(`redis-cli`)도 떠 있습니다.\n\n`/srv/lab/get.sh <id>` 는 PostgreSQL 의 `products` 에서 상품을 읽어 `이름 가격` 을 찍고, `/srv/lab/update.sh <id> <가격>` 은 가격을 고칩니다. '
     'DB 부하를 줄이려 cache-aside 캐시를 붙이세요.\n'
     '- `get.sh`: Redis 에 있으면 그 값을, 없으면 DB 에서 읽어 Redis 에 **5분 이하 TTL** 로 넣고 찍는다(키 이름에 상품 id 가 들어가게, 예: `product:17`).\n'
     '- `update.sh`: DB 를 고친 뒤 그 상품의 캐시를 지운다.\n\n'
     '채점은 같은 상품을 세 번 읽어 DB 를 거의 읽지 않는지(통계 `pg_stat_user_tables`), 가격을 바꾼 뒤 새 값이 나오는지 봅니다.',
     '`v=$(redis-cli GET product:$1)` 가 비었으면 psql 로 읽고 `redis-cli SET product:$1 "$v" EX 300`. update 는 psql UPDATE 다음 `redis-cli DEL product:$1`.',
     "cat > /srv/lab/get.sh <<'EOF'\n#!/bin/sh\nv=$(redis-cli GET product:$1)\nif [ -z \"$v\" ]; then\n"
     "  v=$(psql -At -F' ' -c \"SELECT name, price FROM products WHERE id = $1\")\n  [ -n \"$v\" ] && redis-cli SET product:$1 \"$v\" EX 300 >/dev/null\nfi\necho \"$v\"\nEOF\n"
     "cat > /srv/lab/update.sh <<'EOF'\n#!/bin/sh\npsql -q -c \"UPDATE products SET price = $2 WHERE id = $1\" && redis-cli DEL product:$1 >/dev/null\nEOF\n"
     'sh /srv/lab/get.sh 17; sh /srv/lab/get.sh 17; sh /srv/lab/update.sh 17 5000; sh /srv/lab/get.sh 17\n\n'
     '# 캐시에 없는 값을 많은 요청이 동시에 찾으면 모두 DB 로 간다(캐시 쇄도). 인기 키는 락이나 미리 채우기로 막는다. 없는 id 도 짧게 캐시해 두면 존재하지 않는 키 공격을 줄인다',
     ts_setup(SQL1, files={f'{L}/get.sh': GET0, f'{L}/update.sh': UPD0}, after=REDIS),
     [chk('세 번 읽어도 DB 는 거의 읽지 않고, 캐시에 TTL 이 있고, 가격을 바꾸면 새 값이 나온다', CA)])

# ---- 실습 2: 부분 포함 패턴
JS2 = r'''
const users = ['kim', 'lee', 'park', 'choi', 'jung'];
for (let p = 1; p <= 8; p++) {
  const n = 4 + Math.floor(Math.random() * 30);
  const reviews = [];
  for (let k = 0; k < n; k++) reviews.push({ rid: p * 1000 + k, user: users[Math.floor(Math.random() * 5)], stars: 1 + Math.floor(Math.random() * 5), at: new Date(Date.UTC(2026, 10, 1) + (k * 3 + Math.floor(Math.random() * 3)) * 3600000) });
  db.products.insertOne({ _id: p, name: 'prod' + p, price: 1000 * p, reviews: reviews.sort(() => Math.random() - 0.5) });
}
db.products_before.insertMany(db.products.find().toArray());
'''
CHK2 = r'''
let ok = true;
for (const o of db.products_before.find().toArray()) {
  const n = db.products.findOne({ _id: o._id });
  const sorted = o.reviews.slice().sort((a, b) => b.at - a.at);
  const recent = (n && n.recent_reviews || []).map(r => r.rid);
  if (!n || n.reviews !== undefined || n.name !== o.name || n.price !== o.price || n.review_count !== o.reviews.length) { ok = false; break; }
  if (JSON.stringify(recent) !== JSON.stringify(sorted.slice(0, 3).map(r => r.rid))) { ok = false; break; }
  const rs = db.reviews.find({ product_id: o._id }).toArray();
  if (rs.length !== o.reviews.length || !o.reviews.every(r => rs.some(x => x.rid === r.rid && x.stars === r.stars && x.user === r.user && +x.at === +r.at))) { ok = false; break; }
}
print(ok && db.reviews.countDocuments() === db.products_before.find().toArray().reduce((a, d) => a + d.reviews.length, 0) ? 'OK' : 'NG');
'''
b.nt('리뷰를 나눠 상품 문서를 작게',
     MONGO_NOTE + '\n\n`products` 문서마다 리뷰가 모두 `reviews` 배열에 들어 있습니다(`{rid, user, stars, at}`, 순서 뒤섞임). 상품 화면은 최근 리뷰 3개와 리뷰 수만 씁니다. 부분 포함 패턴으로 바꾸세요.\n'
     '1. 모든 리뷰를 `reviews` 컬렉션으로 옮긴다. 각 문서는 원래 필드(rid, user, stars, at)에 `product_id`(상품 _id)를 더한다.\n'
     '2. 상품 문서에는 `reviews` 배열을 없애고, `recent_reviews`(가장 최근 `at` 순 3개, 최신이 앞)와 `review_count`(전체 수)를 둔다.\n\n이름·가격 같은 다른 필드는 그대로입니다.',
     '집계 파이프라인으로 옮기면 편합니다: `$unwind: "$reviews"` → `$replaceWith` 로 리뷰 문서 모양을 만들고 → `$merge: "reviews"`. 상품 쪽은 업데이트 파이프라인에서 '
     '`$sortArray`(5.2+)와 `$slice`, `$size` 를 쓰고 `$unset: "reviews"`.',
     "mongosh --quiet lab --eval \"\ndb.products.aggregate([ { \\$unwind: '\\$reviews' },\n"
     "  { \\$replaceWith: { \\$mergeObjects: ['\\$reviews', { product_id: '\\$_id' }] } }, { \\$project: { _id: 0 } }, { \\$merge: 'reviews' } ]);\n"
     "db.products.updateMany({}, [\n  { \\$set: { review_count: { \\$size: '\\$reviews' },\n"
     "             recent_reviews: { \\$slice: [ { \\$sortArray: { input: '\\$reviews', sortBy: { at: -1 } } }, 3 ] } } },\n  { \\$unset: 'reviews' } ]);\n"
     "printjson(db.products.findOne({}, {recent_reviews: 1, review_count: 1}))\"\n\n"
     '# 앞으로 리뷰를 쓸 때는 reviews 에 넣고, 상품에는 $push + $each + $position 0 + $slice 3 과 $inc review_count 로 두 곳을 함께 고친다(빈칸 문제)',
     retry_setup(JS2),
     [chk('리뷰가 모두 옮겨지고 상품에는 최근 3개와 개수만 남았다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 스키마 버전 옮기기
JS3 = r'''
const first = ['Jiho', 'Minsu', 'Seoyeon', 'Hana', 'Juwon', 'Dain', 'Yuna', 'Taeho'];
const last = ['Kim', 'Lee', 'Park', 'Choi', 'Jung', 'Han'];
for (let i = 1; i <= 60; i++) {
  const f = first[Math.floor(Math.random() * first.length)], l = last[Math.floor(Math.random() * last.length)];
  if (Math.random() < 0.6) db.users.insertOne({ _id: i, name: f + ' ' + l, email: 'u' + i + '@example.com' });
  else db.users.insertOne({ _id: i, schema_version: 2, name: { first: f, last: l }, email: 'u' + i + '@example.com' });
}
db.users.insertOne({ _id: 61, name: 'Mary Ann Smith', email: 'u61@example.com' });
db.users_before.insertMany(db.users.find().toArray());
'''
CHK3 = r'''
let ok = db.users.countDocuments() === db.users_before.countDocuments();
for (const o of db.users_before.find().toArray()) {
  const n = db.users.findOne({ _id: o._id });
  let exp;
  if (o.schema_version === 2) exp = o.name; else { const i = o.name.indexOf(' '); exp = { first: o.name.slice(0, i), last: o.name.slice(i + 1) }; }
  if (!n || n.schema_version !== 2 || n.email !== o.email || JSON.stringify(n.name) !== JSON.stringify(exp)) { ok = false; break; }
}
print(ok ? 'OK' : 'NG');
'''
b.nt('옛 모양 사용자 문서를 새 버전으로 옮기기',
     MONGO_NOTE + '\n\n`users` 컬렉션에는 두 모양이 섞여 있습니다.\n```\n{ _id: 1, name: "Jiho Kim", email: ... }                                    // 옛 모양(버전 필드 없음)\n'
     '{ _id: 2, schema_version: 2, name: { first: "Minsu", last: "Lee" }, email: ... }   // 새 모양\n```\n'
     '옛 모양 문서를 모두 새 모양으로 바꾸세요. `name` 문자열의 **첫 공백 앞**이 first, 나머지 전부가 last 입니다(예: `"Mary Ann Smith"` → first `Mary`, last `Ann Smith`). '
     '`schema_version: 2` 를 붙이고, 이미 새 모양인 문서와 email 은 그대로 둡니다.',
     '옛 문서는 `{schema_version: {$exists: false}}` 로 찾습니다. 업데이트 파이프라인에서 `$indexOfCP` 로 첫 공백 위치를 찾고 `$substrCP` 로 자르세요(`$split` 은 공백이 여럿이면 셋 이상으로 나뉩니다).',
     "mongosh --quiet lab --eval \"db.users.updateMany({ schema_version: { \\$exists: false } }, [\n"
     "  { \\$set: { sp: { \\$indexOfCP: ['\\$name', ' '] } } },\n"
     "  { \\$set: { schema_version: 2, name: { first: { \\$substrCP: ['\\$name', 0, '\\$sp'] },\n"
     "                                       last: { \\$substrCP: ['\\$name', { \\$add: ['\\$sp', 1] }, { \\$strLenCP: '\\$name' }] } } } },\n"
     "  { \\$unset: 'sp' } ])\"\nmongosh --quiet lab --eval \"printjson(db.users.findOne({ _id: 61 }))\"\n\n"
     '# 한꺼번에 옮기기 어렵게 크면, 앱이 두 버전을 모두 읽을 수 있게 먼저 바꾸고 읽을 때·쓸 때 하나씩 새 모양으로 옮긴다(스키마 버전 패턴). 그동안 버전 필드가 어느 모양인지 알려 준다',
     retry_setup(JS3),
     [chk('모든 사용자가 버전 2 모양이고 값이 맞다', mq(CHK3) + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''# 먼저 Redis 에서 찾고, 비어 있을 때만 DB 를 읽어 5분 동안 넣어 둔다
```edit /srv/lab/get.sh
-psql -At -F' ' -c "SELECT name, price FROM products WHERE id = $1"
+v=$(redis-cli GET product:$1)
+if [ -z "$v" ]; then
+  v=$(psql -At -F' ' -c "SELECT name, price FROM products WHERE id = $1")
+  redis-cli SET product:$1 "$v" EX 300 > /dev/null
+fi
+echo "$v"
```

# DB 를 먼저 고치고 캐시를 지운다. 다음에 읽을 때 새 값이 들어간다
```edit /srv/lab/update.sh
 psql -q -c "UPDATE products SET price = $2 WHERE id = $1"
+redis-cli DEL product:$1 > /dev/null
```

sh /srv/lab/get.sh 17
redis-cli GET product:17
sh /srv/lab/update.sh 17 5000; sh /srv/lab/get.sh 17

# 캐시에 없는 값을 많은 요청이 동시에 찾으면 모두 DB 로 간다(캐시 쇄도). 인기 키는 락이나 미리 채우기로 막는다. 없는 id 도 짧게 캐시해 두면 존재하지 않는 키 공격을 줄인다''',
    7: '''# 리뷰를 하나씩 펼쳐 상품 번호를 붙이고 reviews 컬렉션에 넣는다
mongosh --quiet lab --eval 'db.products.aggregate([
  {$unwind: "$reviews"},
  {$replaceWith: {$mergeObjects: ["$reviews", {product_id: "$_id"}]}},
  {$merge: "reviews"}
])'

# 옮긴 것을 확인한 뒤 상품에는 최근 3개와 수만 남긴다
mongosh --quiet lab --eval 'db.reviews.countDocuments()'
mongosh --quiet lab --eval 'db.products.updateMany({}, [
  {$set: {review_count: {$size: "$reviews"},
          recent_reviews: {$slice: [{$sortArray: {input: "$reviews", sortBy: {at: -1}}}, 3]}}},
  {$unset: "reviews"}
])'
mongosh --quiet lab --eval 'db.products.findOne({}, {recent_reviews: 1, review_count: 1})'

# 앞으로 리뷰를 쓸 때는 reviews 에 넣고, 상품에는 $push + $each + $position 0 + $slice 3 과 $inc review_count 로 두 곳을 함께 고친다(빈칸 문제)''',
    8: '''# 첫 공백의 자리(sp)를 구해, 그 앞은 first, 그 뒤는 last 로 자른다
mongosh --quiet lab --eval 'db.users.updateMany({schema_version: {$exists: false}}, [
  {$set: {sp: {$indexOfCP: ["$name", " "]}}},
  {$set: {schema_version: 2, name: {
    first: {$substrCP: ["$name", 0, "$sp"]},
    last: {$substrCP: ["$name", {$add: ["$sp", 1]}, {$strLenCP: "$name"}]}}}},
  {$unset: "sp"}
])'
mongosh --quiet lab --eval 'db.users.find({schema_version: {$ne: 2}}).toArray()'
mongosh --quiet lab --eval 'db.users.findOne({_id: 1})'

# 한꺼번에 옮기기 어렵게 크면, 앱이 두 버전을 모두 읽을 수 있게 먼저 바꾸고 읽을 때·쓸 때 하나씩 새 모양으로 옮긴다(스키마 버전 패턴). 그동안 버전 필드가 어느 모양인지 알려 준다''',
})

if __name__ == '__main__':
    preview(b)
