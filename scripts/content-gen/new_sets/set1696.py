import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_NOTE, MONGO_NOTE, put, ts_setup, mongo_setup, mq, q
# 세트 1696: NoSQL·시계열 단원 186(NoSQL 고르기) 첫 세트. 객관식 4 + 빈칸 1 + 실습 3.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행"). 명세는 퀴즈 중심이라 했지만 분야 실습 비율 45% 를 지키려 "고르기 전에 해 보기" 실습 3개를 둔다.
# 실습: (1) 관계형 DB(PostgreSQL)의 JSONB + GIN 인덱스로 문서 조회 — NoSQL 없이도 되는 경우, (2) MongoDB 에 $jsonSchema 검증 걸기 — 스키마 없음이 스키마 관리 없음은 아님,
#   (3) 센서 값을 시간 묶음 문서로 바꾸는 버킷 패턴 — 문서 DB 로 시계열을 담을 때의 모델링.
# 실제로 확인한 것: PG17 에서 jsonb_path_ops GIN 인덱스가 있으면 payload @> '{...}' 조건이 Bitmap Index Scan 으로 풀린다(enable_seqscan 을 끄지 않아도, 행 2만에서).
#   MongoDB 8.0 collMod validator + validationLevel strict 는 새 쓰기만 검사하고 기존 문서는 그대로 둔다.

DOCS = [{"title": "PostgreSQL 문서: JSON Types (jsonb 인덱싱)", "url": "https://www.postgresql.org/docs/17/datatype-json.html"},
        {"title": "MongoDB 매뉴얼: Schema Validation", "url": "https://www.mongodb.com/docs/manual/core/schema-validation/"},
        {"title": "MongoDB 블로그: Building with Patterns — The Bucket Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-bucket-pattern"}]

b = SetBuilder(1696, 'NoSQL 고르기 1: 모델 종류와 CAP, JSONB 로 충분할 때, 스키마 검증, 버킷 패턴',
               '키·값, 문서, 와이드 컬럼, 그래프, 시계열 저장소가 각각 어떤 조회에 강한지 정리하고, 분산 저장소가 장애 때 무엇을 포기하는지(CAP·PACELC) 봅니다. '
               '그리고 고르기 전에 직접 해 봅니다: 관계형 DB 의 JSONB 로 문서를 찾고, MongoDB 에 스키마 검증을 걸고, 센서 값을 시간 묶음 문서로 담습니다.',
               'linux-nosql', 'NoSQL·시계열', 186, 5, '🗂️', DOCS, 1696)
b.use_case = '새 기능에 MongoDB·Redis·Cassandra·시계열 DB 가 정말 필요한지, 지금 쓰는 PostgreSQL·MariaDB 로 충분한지 조회 방식과 장애 특성을 근거로 판단할 수 있어요.'

b.choice('조회 방식에 맞는 저장소',
         '다음 중 저장소와 잘 맞는 일의 짝으로 가장 알맞은 것은?',
         '각 저장소가 "무엇으로 찾는가" 에 맞춰 데이터를 놓는다는 점을 생각해 보세요.',
         ['와이드 컬럼: 기기별 측정값을 초당 수십만 건 쓰기', '키·값: 여러 조건을 섞은 임의 검색과 집계', '그래프: 하루 매출 합계처럼 큰 표를 훑는 집계', '시계열: 친구의 친구를 몇 단계 따라가는 관계 탐색'], 0,
         'Cassandra 같은 와이드 컬럼 저장소는 파티션 키로 나눠 여러 노드에 쓰기를 퍼뜨리고, 파티션 안은 정렬해 두어 "기기별 최근 값" 같은 조회와 대량 쓰기에 강합니다. '
         '키·값은 키로 찾기, 그래프는 관계 따라가기, 시계열은 시간 구간 집계에 강합니다. 임의 조건 검색·집계는 관계형이나 검색 엔진이 낫습니다.')
b.choice('네트워크가 갈라졌을 때(CAP)',
         '데이터 센터 사이 네트워크가 끊겨 클러스터가 둘로 나뉘었습니다(P). 이때 분산 저장소가 고를 수 있는 것은?',
         'CAP 는 "분단이 생기면 일관성(C)과 가용성(A) 중 하나를 포기한다" 는 정리입니다.',
         ['거절해 일관성을 지키거나 받아서 가용성을 지킨다', '일관성과 가용성을 모두 지키고 분단만 숨긴다', '분단이 없도록 노드를 홀수로 두면 둘 다 된다', '분단 중에는 읽기만 막고 쓰기는 모두 받는다'], 0,
         '분단 중에 양쪽이 모두 쓰기를 받으면 값이 갈라지고(가용성 선택), 과반이 없는 쪽이 거절하면 일관성은 지키지만 그쪽은 쓰지 못합니다(일관성 선택). '
         'MongoDB 복제셋은 과반 없는 쪽이 primary 를 내려놓고(C 쪽), Cassandra 는 일관성 수준(ONE·QUORUM)으로 요청마다 고릅니다. PACELC 는 분단이 없을 때도 지연(L)과 일관성(C)을 맞바꾼다고 덧붙입니다.')
b.choice('스키마가 없다는 말',
         '"MongoDB 는 스키마가 없어서 편하다" 는 말을 믿고 필드를 마음대로 넣었더니, 1년 뒤 같은 필드가 `userId`·`user_id`·`uid` 세 가지 이름과 문자열·숫자 두 타입으로 섞였습니다. 알맞은 교훈은?',
         '스키마가 DB 에 없으면 어디에 있게 되는지 생각해 보세요.',
         ['스키마는 사라지지 않고 앱 코드로 옮겨 간다', '문서 DB 에서는 필드 이름이 달라도 같은 값이다', '타입이 섞이면 MongoDB 가 알아서 맞춰 준다', '스키마는 처음 넣은 문서 모양으로 고정된다'], 0,
         '읽는 쪽 코드는 결국 어떤 모양을 기대하므로 스키마는 앱 코드에 흩어져 있게 됩니다(schema-on-read). '
         '그래서 문서 DB 에서도 `$jsonSchema` 검증, 타입이 있는 ODM, 버전 필드로 모양을 관리합니다. 장점은 필드 추가·변경을 마이그레이션 없이 단계적으로 할 수 있다는 점입니다.')
b.choice('관계형 DB 로 충분한 경우',
         '주문 시스템이 PostgreSQL 로 잘 돌고 있는데, 주문마다 모양이 다른 "추가 옵션" 을 저장해야 합니다(하루 수천 건, 옵션으로 검색도 가끔). 가장 무난한 선택은?',
         '트랜잭션과 조인이 필요한 주문 데이터와 같은 곳에 둘 수 있는지 보세요.',
         ['주문 테이블에 JSONB 열을 두고 GIN 인덱스를 건다', '옵션만 MongoDB 로 옮기고 두 DB 를 함께 쓴다', '옵션마다 열을 하나씩 계속 추가해 나간다', '옵션을 Redis 에 넣고 주문 id 로 찾는다'], 0,
         '양이 많지 않고 주문과 함께 트랜잭션으로 저장해야 한다면 JSONB 가 무난합니다. 모양이 자유롭고 `@>` 조건은 GIN 인덱스로 빠릅니다. '
         'DB 를 하나 더 두면 두 저장소 사이 일관성·운영 부담이 생깁니다. NoSQL 은 규모·쓰기량·조회 방식이 관계형으로 어려울 때 고릅니다.')
b.fill('JSONB 포함 조건과 인덱스',
       'PostgreSQL 에서 JSONB 문서를 포함 조건으로 찾고, 그 조건을 빠르게 하는 인덱스를 만듭니다. 빈칸을 채우세요.',
       'JSON 포함 연산자(왼쪽이 오른쪽을 품는다)와 그 연산자를 지원하는 인덱스 방식입니다.',
       "SELECT count(*) FROM events WHERE payload {0} '{\"type\": \"login\", \"ok\": false}';\n\nCREATE INDEX ON events USING {1} (payload jsonb_path_ops);",
       ['@>', 'gin', '->>', 'btree', '?', 'hash'], [0, 1],
       "`@>` 는 왼쪽 JSONB 가 오른쪽 JSON 을 포함하면 참입니다. GIN 인덱스(특히 `jsonb_path_ops`)가 이 조건을 받아 줍니다. "
       "`payload->>'type' = 'login'` 처럼 필드 하나를 꺼내 비교하는 조건은 그 식에 B-tree 식 인덱스를 따로 만듭니다.")

# ---- 실습 1: JSONB + GIN
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE events (id bigserial PRIMARY KEY, ts timestamptz NOT NULL, payload jsonb NOT NULL);
INSERT INTO events (ts, payload)
SELECT timestamptz '2026-12-01' + g * interval '7 seconds',
       jsonb_build_object('type', (ARRAY['login','view','order','logout'])[1 + floor(random() * 4)::int],
                          'ok', random() < 0.85, 'user', 'u' || (1 + floor(random() * 500)::int),
                          'meta', jsonb_build_object('ua', (ARRAY['ios','android','web'])[1 + floor(random() * 3)::int]))
FROM generate_series(1, 20000) g;
ANALYZE events;
'''
CHK1_PLAN = ('psql -At -c "EXPLAIN SELECT count(*) FROM events WHERE payload @> \'{\\"type\\": \\"login\\", \\"ok\\": false}\'" | grep -q "Bitmap Index Scan"')
b.nt('관계형 DB 의 JSONB 로 문서 찾기',
     TS_NOTE + '\n\n`events(id, ts, payload jsonb)` 테이블에 이벤트 2만 건이 있습니다. payload 는 `{"type": "login", "ok": false, "user": "u12", "meta": {"ua": "ios"}}` 꼴입니다.\n'
     '1. 다음 조건이 테이블을 다 훑지 않고 **인덱스로** 풀리게 인덱스를 만드세요: `payload @> \'{"type": "login", "ok": false}\'`\n'
     '2. `/srv/lab/ua.txt` 의 기기(`meta.ua`)에서 로그인에 **실패한** 이벤트 수를 `/srv/lab/count.txt` 에 숫자만 적으세요.',
     '`EXPLAIN` 으로 Seq Scan 인지 Bitmap Index Scan 인지 보세요. 포함 조건에는 중첩 객체도 쓸 수 있습니다(`{"meta": {"ua": "ios"}}`).',
     "psql -c 'CREATE INDEX events_payload_gin ON events USING gin (payload jsonb_path_ops)'\n"
     "psql -c \"EXPLAIN SELECT count(*) FROM events WHERE payload @> '{\\\"type\\\": \\\"login\\\", \\\"ok\\\": false}'\"\n"
     'U=$(cat /srv/lab/ua.txt)\n'
     "psql -At -c \"SELECT count(*) FROM events WHERE payload @> '{\\\"type\\\": \\\"login\\\", \\\"ok\\\": false, \\\"meta\\\": {\\\"ua\\\": \\\"$U\\\"}}'\" > /srv/lab/count.txt\ncat /srv/lab/count.txt\n\n"
     '# 문서 모양이 자유로워도 관계형 DB 안에서 트랜잭션·조인과 함께 쓸 수 있다. 이 정도 규모면 NoSQL 을 따로 두지 않아도 된다',
     ts_setup(SQL1, after="echo $(shuf -n1 -e ios android web) > /srv/lab/ua.txt\n"),
     [chk('포함 조건이 인덱스로 풀린다', CHK1_PLAN),
      chk('기기별 로그인 실패 수가 맞다', 'U=$(cat /srv/lab/ua.txt); [ "$(tr -d "[:space:]" < /srv/lab/count.txt)" = "$(psql -At -c "SELECT count(*) FROM events WHERE payload->>\'type\' = \'login\' AND payload->>\'ok\' = \'false\' AND payload->\'meta\'->>\'ua\' = \'$U\'")" ]')])

# ---- 실습 2: $jsonSchema 검증
JS2 = r'''
const docs = [];
for (let i = 1; i <= 50; i++) docs.push({ _id: i, email: 'u' + i + '@ex.com', age: Math.floor(Math.random() * 60) + 15 });
docs.push({ _id: 51, mail: 'old@ex.com', age: '31' });   // 옛 앱이 넣은 잘못된 문서(그대로 둔다)
db.members.insertMany(docs);
'''
CHK2 = r'''
const ins = d => { try { db.members.insertOne(d); return true; } catch (e) { return false; } };
const t = 'z' + Date.now();
const r = [
  ins({ _id: t + 'a', email: t + '@ex.com', age: 30 }),         // 정상: 들어가야 함
  !ins({ _id: t + 'b', age: 30 }),                              // email 없음: 막혀야 함
  !ins({ _id: t + 'c', email: t + 'c@ex.com', age: '30' }),     // age 가 문자열: 막혀야 함
  !ins({ _id: t + 'd', email: t + 'd@ex.com', age: -1 }),       // 음수: 막혀야 함
  !ins({ _id: t + 'e', email: 'no-at-sign', age: 20 }),         // @ 없음: 막혀야 함
];
db.members.deleteMany({ _id: { $regex: '^' + t } });
const old = db.members.countDocuments() === 51 && !!db.members.findOne({ _id: 51 });
print(r.every(x => x) && old ? 'OK' : 'NG ' + r.join(',') + ' old=' + old);
'''
b.nt('스키마 없는 컬렉션에 검증 걸기',
     MONGO_NOTE + '\n\n`members` 컬렉션에 아무 모양이나 들어가 문제가 생겼습니다. 앞으로 들어오는 문서는 다음을 지키게 하세요.\n'
     '- `email` 은 꼭 있어야 하고, 문자열이며 `@` 를 포함한다.\n- `age` 는 꼭 있어야 하고, 소수점 아래가 없는 수이며 0 이상이다.\n\n'
     '기존 문서(옛 앱이 넣은 잘못된 문서 1개 포함)는 **지우거나 고치지 마세요**. 채점은 정상 문서 하나와 규칙을 어기는 문서 4개를 넣어 봅니다.',
     '`db.runCommand({collMod: "members", validator: {$jsonSchema: {...}}})` 로 기존 컬렉션에 검증을 붙입니다. `required`, `properties` 의 `bsonType`·`pattern`·`minimum` 을 보세요. 드라이버·언어에 따라 정수가 double 로 저장되기도 하니, 숫자 타입은 넉넉히 받고 정수인지는 `multipleOf: 1` 로 보는 편이 안전합니다.',
     "mongosh --quiet lab --eval 'db.runCommand({collMod: \"members\", validator: {$jsonSchema: {\n"
     "  bsonType: \"object\", required: [\"email\", \"age\"],\n"
     "  properties: {\n    email: {bsonType: \"string\", pattern: \"@\"},\n"
     "    age: {bsonType: [\"int\", \"long\", \"double\"], minimum: 0, multipleOf: 1}\n  }\n}}, validationLevel: \"strict\"})'\n"
     "mongosh --quiet lab --eval 'db.members.insertOne({email: \"x\", age: 3})'   # Document failed validation\n\n"
     '# validationLevel strict 는 새로 넣거나 고치는 문서만 검사한다. 옛 문서는 그대로 남아 있으니 따로 찾아 고친다(validationLevel moderate 는 이미 어긋난 문서의 수정은 봐준다)',
     mongo_setup(JS2),
     [chk('규칙을 어기는 문서는 막히고 정상 문서는 들어가며 기존 문서는 그대로다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 버킷 패턴
JS3 = r'''
const sensors = ['s1', 's2', 's3', 's4'];
const docs = []; const base = Date.UTC(2026, 11, 1, 0, 0, 0);
const hours = 3 + Math.floor(Math.random() * 3);
for (const s of sensors) for (let k = 0; k < hours * 60; k++) {
  if (Math.random() < 0.05) continue;   // 가끔 빠진 측정
  docs.push({ sensor: s, ts: new Date(base + k * 60000), temp: Math.round((18 + Math.random() * 10) * 10) / 10 });
}
db.readings.insertMany(docs);
'''
CHK3 = r'''
const exp = db.readings.aggregate([
  { $group: { _id: { sensor: '$sensor', hour: { $dateTrunc: { date: '$ts', unit: 'hour' } } }, n: { $sum: 1 }, sum: { $sum: '$temp' }, first: { $min: '$ts' } } }
]).toArray();
let ok = db.readings_hourly.countDocuments() === exp.length && exp.length > 0;
for (const e of exp) {
  const d = db.readings_hourly.findOne({ sensor: e._id.sensor, hour: e._id.hour });
  if (!d || !Array.isArray(d.readings) || d.readings.length !== e.n || d.count !== e.n || Math.abs(d.sum - e.sum) > 0.01) { ok = false; break; }
  const ts = d.readings.map(r => r.ts.getTime());
  if (ts.some((t, i) => i > 0 && t < ts[i - 1]) || d.readings.some(r => typeof r.temp !== 'number' || 'sensor' in r)) { ok = false; break; }
}
print(ok && db.readings.countDocuments() > 0 ? 'OK' : 'NG');
'''
b.nt('센서 값을 시간 묶음 문서로 담기(버킷 패턴)',
     MONGO_NOTE + '\n\n`readings` 에 센서 값이 측정마다 문서 하나로 있습니다(`{sensor: "s1", ts: ISODate(...), temp: 21.3}`, 1분마다). 문서 수가 너무 많아, 센서·시간(UTC 정시)별로 묶은 컬렉션 `readings_hourly` 를 만드세요. 문서 하나의 모양:\n'
     '```\n{ sensor: "s1", hour: ISODate("2026-12-01T03:00:00Z"), count: 58, sum: 1234.5,\n  readings: [ { ts: ISODate(...), temp: 21.3 }, ... ] }   // 시각 순서\n```\n'
     '`readings` 원소에는 `ts`, `temp` 만 둡니다. 원본 `readings` 는 지우지 마세요.',
     '`$group` 의 `_id` 에 센서와 `$dateTrunc`(unit hour)를 두고 `$push` 로 모읍니다. 묶기 전에 `$sort` 로 시각순 정렬을 해 두면 `$push` 순서가 그대로 따라갑니다. 마지막에 `$project` 로 모양을 맞추고 `$out`.',
     "mongosh --quiet lab --eval 'db.readings.aggregate([\n  {$sort: {sensor: 1, ts: 1}},\n"
     "  {$group: {_id: {sensor: \"$sensor\", hour: {$dateTrunc: {date: \"$ts\", unit: \"hour\"}}},\n"
     "            count: {$sum: 1}, sum: {$sum: \"$temp\"}, readings: {$push: {ts: \"$ts\", temp: \"$temp\"}}}},\n"
     "  {$project: {_id: 0, sensor: \"$_id.sensor\", hour: \"$_id.hour\", count: 1, sum: 1, readings: 1}},\n"
     "  {$out: \"readings_hourly\"}\n])'\n"
     "mongosh --quiet lab --eval 'print(db.readings.countDocuments(), db.readings_hourly.countDocuments())'\n\n"
     '# 문서 수가 60분의 1 로 줄고 인덱스도 작아진다. count·sum 을 미리 두면 시간 평균은 문서를 펼치지 않고 구한다. MongoDB 5.0 부터는 이 묶음을 자동으로 하는 time series 컬렉션이 있다',
     mongo_setup(JS3),
     [chk('센서·시간별 묶음 문서가 맞다', mq(CHK3) + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# @> 조건은 GIN 인덱스가 받는다. 계획에 Bitmap Index Scan 이 나오는지 본다
psql <<'EOF'
CREATE INDEX ON events USING gin (payload jsonb_path_ops);
EXPLAIN SELECT count(*) FROM events WHERE payload @> '{"type": "login", "ok": false}';
EOF

cat /srv/lab/ua.txt
psql -At > /srv/lab/count.txt <<'EOF'
SELECT count(*) FROM events WHERE payload @> '{"type": "login", "ok": false, "meta": {"ua": "web"}}';
EOF
cat /srv/lab/count.txt

# 문서 모양이 자유로워도 관계형 DB 안에서 트랜잭션·조인과 함께 쓸 수 있다. 이 정도 규모면 NoSQL 을 따로 두지 않아도 된다''',
})

if __name__ == '__main__':
    preview(b)
