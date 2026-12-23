import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, TS_NOTE, MONGO_NOTE, put, ts_setup, mongo_setup, mq, q
# 세트 1711: NoSQL·시계열 단원 186(NoSQL 고르기) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1696·1706·1710 은 모델 종류·CAP·JSONB·스키마 검증·버킷·캐시·영속성·퇴출이었다. 여기서는 "전용 저장소가 필요해 보이는 일" 을 먼저 가진 도구로 해 본다:
#   그래프 탐색을 PostgreSQL 재귀 CTE 로, 검색을 PostgreSQL 전문 검색으로, 시계열을 MongoDB time series 컬렉션으로, 모양이 제각각인 상품을 속성 패턴으로.
# 그래프·검색 실습은 tsdb-lab-start(PostgreSQL), 나머지는 mongo-lab-start. 한 문제에 둘을 함께 띄우지 않는다.
# 뷰를 만들게 하고 채점이 데이터를 바꿔 다시 비교한다(답을 손으로 적어 두는 우회를 막는다). 채점이 넣은 행은 채점 끝에 지운다.
# 실제로 확인한 것은 세트 아래 주석에 적는다.

DOCS = [{"title": "PostgreSQL 문서: WITH Queries (재귀 쿼리)", "url": "https://www.postgresql.org/docs/17/queries-with.html"},
        {"title": "PostgreSQL 문서: Full Text Search — Tables and Indexes", "url": "https://www.postgresql.org/docs/17/textsearch-tables.html"},
        {"title": "MongoDB 매뉴얼: Time Series", "url": "https://www.mongodb.com/docs/manual/core/timeseries-collections/"},
        {"title": "MongoDB 블로그: Building with Patterns — The Attribute Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-attribute-pattern"}]

b = SetBuilder(1711, 'NoSQL 고르기 4: 그래프 탐색을 SQL 로, 검색 엔진 전에 전문 검색, 시계열 컬렉션, 속성 패턴',
               '그래프 DB·검색 엔진·시계열 DB 가 필요해 보이는 일을 먼저 가진 도구로 해 보고, 어디서부터 전용 저장소가 필요한지 가늠합니다. '
               'PostgreSQL 재귀 쿼리로 친구의 친구를 찾고, 전문 검색 인덱스를 걸고, MongoDB 에 시계열 컬렉션과 속성 패턴을 만듭니다.',
               'linux-nosql', 'NoSQL·시계열', 186, 10, '🗂️', DOCS, 1711)
b.use_case = '"그래프 DB·검색 엔진을 새로 들여야 하나요?" 라는 질문에, 지금 DB 로 어디까지 되고 어디부터 전용 저장소가 필요한지 직접 해 본 근거로 답할 수 있어요.'

b.choice('검색 엔진이 따로 필요한 요구',
         '상품 검색을 PostgreSQL 의 `LIKE` 로 하고 있습니다. 다음 요구 가운데 Elasticsearch·OpenSearch 같은 검색 엔진을 따로 둘 이유가 가장 큰 것은?',
         '검색 엔진의 강점은 분석기(형태소·오타)와 관련도 점수, 많은 필드의 묶음 집계입니다.',
         ['형태소 분석·오타 허용·관련도 정렬과 필터별 개수', '상품 번호로 정확히 하나를 찾고 재고를 트랜잭션으로 줄이기', '하루 수천 건 들어오는 리뷰의 제목에서 단어 하나 찾기', '상품명 앞부분이 같은 것을 이름순으로 20개씩 보여 주기'], 0,
         '형태소 분석(조사 떼기)·오타 허용(fuzzy)·관련도 점수(BM25)·필터마다 결과 수(패싯)를 한꺼번에 빠르게 하는 것이 검색 엔진의 몫입니다. '
         '번호로 찾기와 재고 트랜잭션은 업무 DB 의 일이고, 적은 양의 단어 찾기는 PostgreSQL 전문 검색(tsvector + GIN)으로 충분하며, 앞부분 일치는 B-tree 인덱스(`text_pattern_ops`)로 됩니다. '
         '검색 엔진을 두면 원본 DB 와 색인을 맞추는 동기화(지연·누락)를 함께 떠안습니다.')
b.choice('일관성 요구로 저장소 고르기',
         '한 서비스에 두 기능이 있습니다. (가) 회원 사이 포인트 이체, (나) 게시글 좋아요 수 표시. 각각에 맞는 선택으로 가장 알맞은 것은?',
         '잠깐 틀린 값이 보이면 무슨 일이 생기는지 기능마다 따져 보세요.',
         ['(가) 트랜잭션 DB 에 강한 일관성, (나) 잠깐 어긋나도 되는 카운터', '(가)(나) 모두 최종 일관성 저장소에 두고 나중에 맞춘다', '(가)(나) 모두 분산 트랜잭션으로 묶어 늘 같은 값을 보장한다', '(가) 캐시에 먼저 쓰고 DB 는 나중에, (나) 트랜잭션 DB 에'], 0,
         '이체는 빠지거나 두 번 들어가면 돈이 틀리므로 한 트랜잭션 안에서 양쪽을 바꾸는 강한 일관성이 필요합니다. '
         '좋아요 수는 몇 초 늦거나 조금 틀려도 피해가 없어, Redis INCR·와이드 컬럼 카운터처럼 빠르고 늘 쓰기를 받는 저장소가 맞습니다. 모든 것을 강하게 묶으면 느려지고 장애 때 멈추는 범위가 커집니다.')
b.choice('그래프 DB 가 빛나는 질의',
         '사용자 관계를 저장한 서비스에서, 다음 가운데 관계형 DB 보다 그래프 DB 가 훨씬 유리한 질의는?',
         '조인 수가 미리 정해지는지, 단계가 깊어질수록 어떻게 되는지 보세요.',
         ['두 사람 사이 최단 연결 경로를 깊이 제한 없이 찾기', '한 사람의 직접 친구 목록을 이름순으로 보여 주기', '가입일별 신규 사용자 수를 한 달 동안 날마다 세기', '이메일로 사용자 한 명을 찾아 프로필 보여 주기'], 0,
         '그래프 DB 는 노드에서 이웃으로 바로 따라가는 저장 구조라, 깊이를 모르는 경로 탐색·최단 경로가 단계마다 조인을 늘리는 SQL 보다 훨씬 쌉니다. '
         '직접 친구 목록(조인 한 번), 날짜별 집계, 키로 한 명 찾기는 관계형 DB 가 잘하는 일입니다. 2~3단계로 정해진 탐색은 재귀 CTE 로도 충분합니다(실습 1).')
b.fill('세 단계까지 따라가는 재귀 쿼리',
       '사용자 1 에서 친구 관계(`friends(a, b)`)를 따라 3단계 안에 닿는 사람을 구합니다. 빈칸을 채우세요.',
       '자기 자신을 참조하는 CTE 를 선언하는 키워드와, 시작 행과 반복 행을 잇는 집합 연산입니다.',
       'WITH {0} r(id, depth) AS (\n  SELECT b, 1 FROM friends WHERE a = 1\n  {1}\n  SELECT f.b, r.depth + 1 FROM r JOIN friends f ON f.a = r.id WHERE r.depth < 3\n)\nSELECT id, min(depth) FROM r WHERE id <> 1 GROUP BY id;',
       ['RECURSIVE', 'UNION ALL', 'LATERAL', 'INTERSECT', 'MATERIALIZED', 'EXCEPT'], [0, 1],
       '`WITH RECURSIVE` 는 시작 행(앵커)에 반복 행을 `UNION ALL`(또는 중복을 지우는 `UNION`)로 이어, 새 행이 안 나올 때까지 되풀이합니다. '
       '`depth < 3` 같은 멈춤 조건이 없으면 순환(A→B→A) 때문에 끝나지 않습니다. 같은 사람이 여러 경로로 닿으므로 마지막에 `min(depth)` 로 가장 짧은 단계를 고릅니다.')

# ---- 실습 1: 재귀 CTE 로 3단계 안의 사람
SQL1 = r'''SELECT setseed(:seed);
CREATE TABLE friends (a int NOT NULL, b int NOT NULL, PRIMARY KEY (a, b));
INSERT INTO friends
SELECT DISTINCT x, y FROM (
  SELECT g AS x, 1 + floor(random() * 3000)::int AS y FROM generate_series(1, 3000) g, generate_series(1, 3)
) e WHERE x <> y
ON CONFLICT DO NOTHING;
INSERT INTO friends SELECT b, a FROM friends ON CONFLICT DO NOTHING;   -- 친구 관계는 양쪽으로 적는다
ANALYZE friends;
'''
# 채점: 재귀 없이 단계별 조인으로 기대값을 구해 뷰와 양쪽 차집합이 비었는지 본다
EXP1 = ("WITH d1 AS (SELECT DISTINCT b AS id FROM friends WHERE a = $U), "
        "d2 AS (SELECT DISTINCT f.b AS id FROM friends f JOIN d1 ON f.a = d1.id), "
        "d3 AS (SELECT DISTINCT f.b AS id FROM friends f JOIN d2 ON f.a = d2.id), "
        "e AS (SELECT id, 1 AS depth FROM d1 UNION ALL SELECT id, 2 FROM d2 UNION ALL SELECT id, 3 FROM d3), "
        "x AS (SELECT id, min(depth) AS depth FROM e WHERE id <> $U GROUP BY id) ")
DIFF1 = EXP1 + "SELECT (SELECT count(*) FROM (SELECT * FROM x EXCEPT SELECT id, depth FROM reach) p) + (SELECT count(*) FROM (SELECT id, depth FROM reach EXCEPT SELECT * FROM x) q) + (SELECT count(*) - count(DISTINCT id) FROM reach)"
CHK1_NOW = 'U=$(cat /srv/lab/user.txt); [ "$(psql -At -c "' + DIFF1 + '")" = 0 ] && [ "$(psql -At -c "SELECT count(*) FROM reach")" -gt 20 ]'
# 채점이 U 의 직접 친구에게 새 사용자 90001 을 잇고(2단계), 90001 에 90002 를 잇는다(3단계). 확인한 뒤 지운다
CHK1_LIVE = ('U=$(cat /srv/lab/user.txt); F=$(psql -At -c "SELECT min(b) FROM friends WHERE a = $U"); '
             'psql -q -c "INSERT INTO friends VALUES ($F, 90001), (90001, $F), (90001, 90002), (90002, 90001) ON CONFLICT DO NOTHING"; '
             'r=$(psql -At -c "SELECT string_agg(id || \':\' || depth, \',\' ORDER BY id) FROM reach WHERE id > 90000"); '
             'psql -q -c "DELETE FROM friends WHERE a > 90000 OR b > 90000"; [ "$r" = "90001:2,90002:3" ]')
b.nt('친구의 친구를 SQL 로 따라가기(재귀 CTE)',
     TS_NOTE + '\n\n`friends(a, b)` 에 사용자 3000명의 친구 관계가 양쪽으로(a→b, b→a) 들어 있습니다. "그래프 DB 를 들여야 하나?" 를 정하기 전에 PostgreSQL 로 해 봅니다.\n\n'
     '`/srv/lab/user.txt` 의 사용자에서 친구 관계를 따라 **3단계 안에** 닿는 사람마다 **가장 짧은 단계 수**를 돌려주는 뷰 `reach(id, depth)` 를 만드세요. '
     '자기 자신은 빼고, 한 사람은 한 행만 나옵니다(직접 친구는 1, 친구의 친구는 2, 그다음은 3). 채점은 관계를 새로 더해 뷰가 바로 따라오는지도 봅니다.',
     '시작 사용자 번호는 뷰 정의에 숫자로 넣어도 됩니다. 재귀 CTE 에 멈춤 조건(단계 < 3)을 두고, 여러 경로로 닿는 사람은 가장 작은 단계를 고릅니다(빈칸 문제 참고).',
     'U=$(cat /srv/lab/user.txt)\n'
     'psql -c "CREATE VIEW reach AS\nWITH RECURSIVE r(id, depth) AS (\n  SELECT b, 1 FROM friends WHERE a = $U\n  UNION ALL\n'
     '  SELECT f.b, r.depth + 1 FROM r JOIN friends f ON f.a = r.id WHERE r.depth < 3\n)\nSELECT id, min(depth) AS depth FROM r WHERE id <> $U GROUP BY id"\n'
     'psql -c "SELECT depth, count(*) FROM reach GROUP BY depth ORDER BY depth"\n\n'
     '# 단계가 정해진 탐색은 재귀 CTE 로 충분하다. 단계가 늘면 경로 수가 친구 수의 거듭제곱으로 불어나니, 깊이를 모르는 경로 탐색·최단 경로가 주된 일이면 그래프 DB 를 검토한다',
     ts_setup(SQL1, after="psql -At -c 'SELECT a FROM friends GROUP BY a HAVING count(*) BETWEEN 3 AND 8 ORDER BY random() LIMIT 1' > /srv/lab/user.txt\n"),
     [chk('3단계 안의 사람과 가장 짧은 단계가 맞다', CHK1_NOW),
      chk('관계를 새로 더하면 뷰가 바로 따라온다', CHK1_LIVE)])

# ---- 실습 2: 전문 검색 인덱스
SQL2 = r'''SELECT setseed(:seed);
CREATE TABLE articles (id serial PRIMARY KEY, title text NOT NULL, body text NOT NULL);
CREATE FUNCTION words(n int, salt int) RETURNS text LANGUAGE sql VOLATILE AS $$
  SELECT string_agg(CASE WHEN random() < 0.03 THEN (ARRAY['redis','kafka','mongodb','cassandra','etcd','grafana'])[1 + floor(random() * 6)::int]
                         ELSE 'w' || floor(random() * 400)::int END, ' ')
  FROM generate_series(1, n + salt * 0)
$$;
INSERT INTO articles (title, body) SELECT words(5, g), words(40, g) FROM generate_series(1, 6000) g;
DROP FUNCTION words(int, int);
ANALYZE articles;
'''
FTS = "to_tsvector('simple', title || ' ' || body)"
CHK2_PLAN = ('psql -At -c "ANALYZE articles; EXPLAIN SELECT id FROM articles WHERE ' + FTS + " @@ to_tsquery('simple', 'etcd & grafana')\" | grep -q 'Bitmap Index Scan'")
CHK2_ANS = ('Q=$(cat /srv/lab/query.txt); [ "$(tr -s "[:space:]" " " < /srv/lab/top3.txt | sed "s/^ //; s/ $//")" = '
            '"$(psql -At -c "SELECT string_agg(id::text, \' \' ORDER BY r DESC, id) FROM (SELECT id, ts_rank(' + FTS + ', to_tsquery(\'simple\', \'$Q\')) AS r FROM articles '
            'WHERE ' + FTS + ' @@ to_tsquery(\'simple\', \'$Q\') ORDER BY r DESC, id LIMIT 3) s")" ]')
b.nt('검색 엔진 전에 전문 검색 인덱스',
     TS_NOTE + '\n\n`articles(id, title, body)` 에 글 6000개가 있습니다. 지금 검색은 `LIKE \'%단어%\'` 라 늘 테이블 전체를 읽습니다. 앱은 앞으로 이렇게 검색합니다:\n'
     "```\nSELECT id FROM articles\n WHERE to_tsvector('simple', title || ' ' || body) @@ to_tsquery('simple', '단어1 & 단어2');\n```\n"
     '1. 이 조건이 **인덱스로** 풀리게 하세요(조건식은 바꾸지 않습니다).\n'
     '2. `/srv/lab/query.txt` 의 검색식으로 찾은 글 가운데 `ts_rank` 가 높은 순(같으면 id 작은 순)으로 **상위 3개의 id** 를 `/srv/lab/top3.txt` 에 한 줄씩 적으세요.',
     '식에 거는 인덱스는 쿼리의 식과 글자 그대로 같아야 쓰입니다. tsvector 에 맞는 인덱스 방식을 고르세요. 관련도는 `ts_rank(tsvector, tsquery)` 입니다.',
     "psql -c \"CREATE INDEX articles_fts ON articles USING gin (to_tsvector('simple', title || ' ' || body))\"\n"
     "psql -c \"EXPLAIN SELECT id FROM articles WHERE to_tsvector('simple', title || ' ' || body) @@ to_tsquery('simple', 'etcd & grafana')\"\n"
     'Q=$(cat /srv/lab/query.txt)\n'
     "psql -At -c \"SELECT id FROM articles WHERE to_tsvector('simple', title || ' ' || body) @@ to_tsquery('simple', '$Q')\n"
     "  ORDER BY ts_rank(to_tsvector('simple', title || ' ' || body), to_tsquery('simple', '$Q')) DESC, id LIMIT 3\" > /srv/lab/top3.txt\ncat /srv/lab/top3.txt\n\n"
     '# 단어 찾기와 간단한 관련도는 PostgreSQL 로 충분하다. 한국어 형태소 분석·오타 허용·패싯·대량 색인이 필요해지면 검색 엔진을 두고 원본 DB 와의 동기화를 설계한다',
     ts_setup(SQL2, after="echo \"$(shuf -n1 -e redis kafka mongodb cassandra) & $(shuf -n1 -e etcd grafana)\" > /srv/lab/query.txt\n"),
     [chk('검색 조건이 인덱스로 풀린다', CHK2_PLAN),
      chk('관련도 상위 3개 id 가 맞다', CHK2_ANS)])

# ---- 실습 3: time series 컬렉션
JS3 = r'''
const sensors = ['s1', 's2', 's3', 's4', 's5'];
const base = Date.UTC(2036, 0, 1, 0, 0, 0);   // 보존 기간이 지나 지워지지 않게 먼 미래(정책은 지금 시각 기준으로 돈다)
const docs = [];
for (const s of sensors) for (let k = 0; k < 1000 + Math.floor(Math.random() * 200); k++)
  docs.push({ sensor: s, ts: new Date(base + k * 60000), temp: Math.round((15 + Math.random() * 15) * 10) / 10 });
db.readings.insertMany(docs);
'''
CHK3 = mq(r'''
const i = db.getCollectionInfos({ name: 'readings_ts' })[0];
const o = i ? i.options : {};
const t = o.timeseries || {};
const sum = c => { const r = db[c].aggregate([{ $group: { _id: null, n: { $sum: 1 }, s: { $sum: '$temp' } } }]).toArray()[0] || { n: 0, s: 0 }; return r; };
const a = sum('readings'), b = sum('readings_ts');
const perSensor = db.readings_ts.aggregate([{ $group: { _id: '$sensor', n: { $sum: 1 } } }]).toArray().length;
print(i && i.type === 'timeseries' && t.timeField === 'ts' && t.metaField === 'sensor' && t.granularity === 'minutes' && Number(o.expireAfterSeconds) === 30 * 86400
  && a.n === b.n && Math.abs(a.s - b.s) < 0.01 && perSensor === 5 ? 'OK' : 'NG ' + JSON.stringify(i) + ' ' + a.n + '/' + b.n);
''')
b.nt('센서 값을 시계열 컬렉션에 담기',
     MONGO_NOTE + '\n\n`readings` 에 센서 5개의 1분 간격 온도(`{sensor, ts, temp}`)가 일반 컬렉션으로 들어 있습니다. 시계열 DB 를 따로 들이기 전에 MongoDB 의 **time series 컬렉션**을 써 보기로 했습니다.\n\n'
     '`readings_ts` 를 time series 컬렉션으로 만들고 `readings` 의 모든 값을 옮기세요.\n'
     '- 시각 필드는 `ts`, 센서 이름은 메타 필드(`sensor`)로, 측정 간격에 맞는 granularity 는 `minutes`.\n- **30일** 지난 값은 저절로 지워지게 한다.\n\n원본 `readings` 는 그대로 둡니다.',
     '`db.createCollection(이름, {timeseries: {...}, expireAfterSeconds: 초})` 입니다. 옮길 때 `_id` 는 빼도 됩니다.',
     "mongosh --quiet lab --eval '\n"
     'db.createCollection("readings_ts", {timeseries: {timeField: "ts", metaField: "sensor", granularity: "minutes"}, expireAfterSeconds: 30 * 86400});\n'
     'db.readings_ts.insertMany(db.readings.find({}, {_id: 0}).toArray());\n'
     'print(db.readings.countDocuments(), db.readings_ts.countDocuments());\n'
     "printjson(db.getCollectionInfos({name: \"readings_ts\"})[0].options)'\n\n"
     '# time series 컬렉션은 센서·시간 묶음 문서(버킷)로 알아서 저장하고 압축해 저장 공간과 인덱스가 작다. 메타 필드는 묶는 기준이니 자주 바뀌지 않는 값(장치 id·위치)을 둔다',
     mongo_setup(JS3),
     [chk('ts·sensor·minutes·30일 보존인 시계열 컬렉션에 값이 모두 옮겨졌다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 속성 패턴
JS4 = r'''
const keys = ['color', 'size', 'voltage', 'weight', 'material', 'capacity', 'wattage', 'length', 'origin', 'warranty', 'socket', 'cable'];
const vals = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
const docs = [];
for (let i = 1; i <= 3000; i++) {
  const specs = {};
  for (const k of keys) if (Math.random() < 0.3) specs[k] = Math.random() < 0.5 ? k.slice(0, 2) + '-' + vals[Math.floor(Math.random() * 8)] : Math.floor(Math.random() * 50);
  docs.push({ _id: i, name: 'item' + i, specs });
}
db.products.insertMany(docs);
db.products.createIndex({ name: 1 });
'''
CHK4_DATA = mq(r'''
let bad = 0;
db.products.find().forEach(d => {
  const want = Object.entries(d.specs || {}).map(([k, v]) => k + '=' + JSON.stringify(v)).sort();
  const got = (d.attrs || []).map(a => a.k + '=' + JSON.stringify(a.v)).sort();
  if (!Array.isArray(d.attrs) || want.join('|') !== got.join('|') || d.attrs.some(a => Object.keys(a).length !== 2)) bad++;
});
print(bad === 0 && db.products.countDocuments() === 3000 ? 'OK' : 'NG ' + bad);
''')
CHK4_IDX = mq(r'''
const ix = db.products.getIndexes().find(i => JSON.stringify(i.key) === JSON.stringify({ 'attrs.k': 1, 'attrs.v': 1 }));
const d = db.products.aggregate([{ $sample: { size: 1 } }, { $match: { 'attrs.0': { $exists: true } } }]).toArray()[0] || db.products.findOne({ 'attrs.0': { $exists: true } });
const a = d.attrs[Math.floor(Math.random() * d.attrs.length)];
const q = { attrs: { $elemMatch: { k: a.k, v: a.v } } };
const e = db.products.find(q).explain('executionStats');
const s = e.executionStats;
const n = db.products.find().toArray().filter(x => (x.attrs || []).some(y => y.k === a.k && JSON.stringify(y.v) === JSON.stringify(a.v))).length;
print(ix && JSON.stringify(e.queryPlanner.winningPlan).includes('IXSCAN') && s.nReturned === n && s.totalDocsExamined === n ? 'OK' : 'NG ' + !!ix + ' ' + s.totalDocsExamined + '/' + n);
''')
b.nt('모양이 제각각인 상품 사양을 속성 패턴으로',
     MONGO_NOTE + '\n\n`products` 의 `specs` 는 상품마다 다른 사양 필드를 가집니다(`{color: "co-a", voltage: 31}`, `{socket: "so-c", length: 12}` …). '
     '사양 이름이 계속 늘어 필드마다 인덱스를 걸 수 없습니다. **속성 패턴**으로 바꾸세요.\n'
     '- 모든 상품에 `attrs` 배열을 더한다. 원소는 `specs` 의 필드 하나마다 `{k: 이름, v: 값}` 이고, 다른 필드는 넣지 않는다(`specs` 는 그대로 둔다).\n'
     '- 어떤 사양이든 `{attrs: {$elemMatch: {k: 이름, v: 값}}}` 조건이 **인덱스 하나로** 풀리게, `{"attrs.k": 1, "attrs.v": 1}` 인덱스를 만든다.\n\n'
     '채점은 아무 사양이나 골라 그 조건의 실행 계획과 읽은 문서 수를 봅니다.',
     '필드 이름과 값을 `{k, v}` 배열로 바꾸는 집계 식이 있습니다. 업데이트에 집계 파이프라인(대괄호)을 주면 문서의 다른 필드로 새 필드를 계산할 수 있습니다.',
     "mongosh --quiet lab --eval '\n"
     'db.products.updateMany({}, [{$set: {attrs: {$objectToArray: {$ifNull: ["$specs", {}]}}}}]);\n'
     'db.products.createIndex({"attrs.k": 1, "attrs.v": 1});\n'
     "printjson(db.products.find({attrs: {$elemMatch: {k: \"voltage\", v: 31}}}).explain(\"executionStats\").executionStats.totalDocsExamined)'\n\n"
     '# 속성 패턴은 이름이 제각각인 필드를 같은 모양(k, v)으로 세워 인덱스 하나로 받는다. $elemMatch 로 같은 원소의 k 와 v 를 함께 걸어야 인덱스 범위가 좁아진다(따로 걸면 다른 원소끼리 맞는다)',
     mongo_setup(JS4),
     [chk('모든 상품의 attrs 가 specs 와 같은 {k, v} 목록이다', CHK4_DATA + ' | grep -qx OK'),
      chk('아무 사양 조건이나 attrs 인덱스로 풀리고 맞는 문서만 읽는다', CHK4_IDX + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/user.txt

# 첫 SELECT 가 직접 친구(1단계)이고, UNION ALL 아래가 한 단계씩 더 따라간다. 3단계에서 멈춘다
# 여러 길로 닿은 사람은 min(depth) 로 가장 짧은 것만 남긴다
psql <<'EOF'
CREATE VIEW reach AS
WITH RECURSIVE r(id, depth) AS (
  SELECT b, 1 FROM friends WHERE a = 523
  UNION ALL
  SELECT f.b, r.depth + 1 FROM r JOIN friends f ON f.a = r.id WHERE r.depth < 3
)
SELECT id, min(depth) AS depth FROM r WHERE id <> 523 GROUP BY id;
EOF
psql -c 'SELECT depth, count(*) FROM reach GROUP BY depth ORDER BY depth'

# 단계가 정해진 탐색은 재귀 CTE 로 충분하다. 단계가 늘면 경로 수가 친구 수의 거듭제곱으로 불어나니, 깊이를 모르는 경로 탐색·최단 경로가 주된 일이면 그래프 DB 를 검토한다''',
    6: EX + '''# 앱의 조건식과 글자까지 같은 식으로 인덱스를 만든다
psql -c "CREATE INDEX ON articles USING gin (to_tsvector('simple', title || ' ' || body))"

cat /srv/lab/query.txt
psql -c "EXPLAIN SELECT id FROM articles WHERE to_tsvector('simple', title || ' ' || body) @@ to_tsquery('simple', 'redis & grafana')"

psql -At -c "
SELECT id FROM articles
WHERE to_tsvector('simple', title || ' ' || body) @@ to_tsquery('simple', 'redis & grafana')
ORDER BY ts_rank(to_tsvector('simple', title || ' ' || body), to_tsquery('simple', 'redis & grafana')) DESC, id
LIMIT 3" > /srv/lab/top3.txt
cat /srv/lab/top3.txt

# 단어 찾기와 간단한 관련도는 PostgreSQL 로 충분하다. 한국어 형태소 분석·오타 허용·패싯·대량 색인이 필요해지면 검색 엔진을 두고 원본 DB 와의 동기화를 설계한다''',
})

if __name__ == '__main__':
    preview(b)
