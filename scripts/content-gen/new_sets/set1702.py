import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1702: NoSQL·시계열 단원 188(MongoDB 인덱스와 실행 계획) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1692 는 explain·ESR·커버드·부분 고유 인덱스였다. 여기서는 TTL 인덱스(날짜가 아닌 값은 지우지 않음), 배열 필드 복합 인덱스, 텍스트 인덱스, 대소문자 무시 collation 인덱스.
# 학습자 스크립트가 인덱스를 썼는지는 채점 때 프로파일러(level 2)를 켜고 system.profile 의 planSummary 로 본다.
# 실제로 확인한 것(8.0): TTL 감시자는 60초마다 돈다. 문자열 lastSeen 은 TTL 인덱스가 있어도 지워지지 않는다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: TTL Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-ttl/"},
                     {"title": "MongoDB 매뉴얼: Multikey Indexes", "url": "https://www.mongodb.com/docs/manual/core/indexes/index-types/index-multikey/"},
                     {"title": "MongoDB 매뉴얼: Case-Insensitive Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-case-insensitive/"}]


def retry_setup(js, files=None):
    return mongo_setup('', files=files, after=put('/var/tmp/.s.js', js) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; '
                       'mongosh --quiet lab /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n')


b = SetBuilder(1702, 'MongoDB 인덱스 2: TTL 인덱스, 배열 필드 복합 인덱스, 텍스트 검색, 대소문자 무시 인덱스',
               '특별한 쓰임새의 인덱스 네 가지를 다룹니다. 오래된 문서를 자동으로 지우는 TTL 인덱스와 그 함정, 배열 필드가 든 복합 인덱스로 정렬까지 하는 법, '
               '낱말로 찾는 텍스트 인덱스, 이메일처럼 대소문자를 가리지 않고 찾아야 하는 값을 인덱스로 찾는 collation 입니다.',
               'linux-nosql', 'NoSQL·시계열', 188, 35, '🗂️', DOCS, 1702)
b.use_case = '세션 자동 만료, 태그로 고르고 가격순 정렬, 게시글 검색, 대소문자 섞인 이메일 로그인 조회를 인덱스로 빠르게 만들 수 있어요.'

b.choice('TTL 인덱스가 바로 지우지 않는 이유',
         '`expireAfterSeconds: 60` TTL 인덱스를 걸었는데, 시각이 2분 지난 문서가 아직 남아 있습니다. 가장 그럴듯한 이유는?',
         'TTL 은 문서마다 타이머를 거는 것이 아닙니다.',
         ['배경 작업이 60초마다 돌아 늦을 수 있다', 'TTL 인덱스는 서버를 재시작해야 적용된다', 'TTL 인덱스는 하루에 한 번씩만 지운다', 'TTL 은 _id 필드에만 걸어야 동작한다'], 0,
         'TTL 감시자는 기본 60초마다 돌고, 지울 문서가 많거나 부하가 크면 더 늦어집니다. 그래서 "정확히 만료 시각에" 사라지는 것을 믿으면 안 되고, 조회할 때도 시각 조건을 함께 거는 편이 안전합니다. '
         '또 필드 값이 Date(또는 Date 배열)가 아니면 영원히 지우지 않습니다.')
b.choice('배열 필드 둘을 한 인덱스에',
         '`{ tags: ["a","b"], sizes: ["S","M"] }` 처럼 배열 필드가 둘인 문서에 `createIndex({tags: 1, sizes: 1})` 를 하면?',
         '배열 원소마다 인덱스 항목이 생깁니다. 둘 다 배열이면 곱만큼 생깁니다.',
         ['두 필드가 모두 배열이면 오류가 난다', '두 배열의 곱만큼 항목이 생겨 잘 된다', 'tags 만 들어가고 sizes 는 빠진다', '첫 원소끼리만 짝지어 항목을 만든다'], 0,
         '복합 멀티키 인덱스에서 배열인 필드는 문서마다 하나까지만 허용됩니다(곱으로 항목이 폭발하는 것을 막으려고). 이미 인덱스가 있으면 두 필드가 모두 배열인 문서를 넣을 때 오류가 납니다. '
         '배열 하나와 일반 필드(예: tags + price)는 괜찮습니다.')
b.choice('대소문자 무시 정규식과 인덱스',
         '`find({email: /^kim@example\\.com$/i})` 가 email 인덱스가 있는데도 느립니다. 이유는?',
         '대소문자를 무시하면 인덱스에서 범위 하나로 찾을 수가 없습니다.',
         ['i 옵션 정규식은 인덱스 키를 모두 훑어야 한다', 'email 인덱스가 고유 인덱스가 아니어서다', '정규식은 어떤 경우에도 인덱스를 못 쓴다', '^ 로 시작하는 정규식은 컬렉션을 다 읽는다'], 0,
         '대소문자 구분 정규식이 `^` 로 시작하면 인덱스 범위로 찾지만, `i` 를 붙이면 인덱스 키 전체를 훑습니다. '
         'collation `{locale: "en", strength: 2}` 로 만든 인덱스에 같은 collation 으로 같음 조건을 주거나, 소문자로 바꾼 값을 따로 저장해 인덱스를 거는 방법이 있습니다.')
b.fill('30분 뒤 지워지는 세션',
       '`lastSeen` 이 30분 지난 세션 문서를 자동으로 지우는 인덱스를 만듭니다. 빈칸을 채우세요.',
       '옵션 이름과 초 값입니다.',
       'db.sessions.createIndex({ lastSeen: 1 }, { {0}: {1} })',
       ['expireAfterSeconds', '1800', 'ttl', '30', 'expires', '1800000'], [0, 1],
       'TTL 은 `expireAfterSeconds` 옵션이고 단위는 초입니다. 필드 시각 + 1800초가 지나면 다음 TTL 감시 때 지웁니다. 문서마다 다른 만료 시각을 주려면 `expireAt` 필드에 만료 시각을 넣고 `expireAfterSeconds: 0` 으로 겁니다.')

# ---- 실습 1: TTL 인덱스와 문자열 날짜
JS1 = r'''
const now = Date.now();
for (let i = 1; i <= 40; i++) {
  const t = new Date(now - Math.floor(Math.random() * 3 * 3600 * 1000));
  db.sessions.insertOne({ _id: 's' + i, user: 'u' + (i % 13), lastSeen: Math.random() < 0.35 ? t.toISOString() : t });
}
const strs = db.sessions.countDocuments({ lastSeen: { $type: 'string' } });
if (strs < 5) throw new Error('retry');
db.sessions_before.insertMany(db.sessions.find().toArray());
'''
CHK1A = r'''
const ix = db.sessions.getIndexes().find(i => JSON.stringify(i.key) === '{"lastSeen":1}' && i.expireAfterSeconds === 1800);
print(ix ? 'OK' : 'NG');
'''
CHK1B = r'''
let ok = db.sessions.countDocuments({ lastSeen: { $not: { $type: 'date' } } }) === 0;
for (const o of db.sessions.find().toArray()) {
  const b = db.sessions_before.findOne({ _id: o._id });
  if (!b || new Date(b.lastSeen).getTime() !== o.lastSeen.getTime()) ok = false;
}
// TTL 이 이미 지운 문서는 원래 30분 넘게 지난 것이어야 한다
for (const b of db.sessions_before.find().toArray()) if (!db.sessions.findOne({ _id: b._id }) && Date.now() - new Date(b.lastSeen).getTime() < 1800 * 1000) ok = false;
print(ok ? 'OK' : 'NG');
'''
b.nt('30분 지난 세션이 자동으로 지워지게',
     MONGO_NOTE + '\n\n`sessions` 컬렉션의 세션을 `lastSeen` 이 30분 지나면 자동으로 지워지게 하세요.\n\n'
     '그런데 옛 코드가 넣은 일부 문서는 `lastSeen` 이 날짜가 아니라 **ISO 문자열**입니다(예: `"2026-12-17T03:10:00.000Z"`). 이런 문서는 TTL 인덱스가 있어도 지워지지 않습니다. '
     '같은 시각의 Date 로 바꿔 두세요(다른 필드와 시각 값은 그대로).',
     '`$type: "string"` 으로 문자열인 문서를 찾고, 업데이트 파이프라인 `[{$set: {lastSeen: {$toDate: "$lastSeen"}}}]` 으로 바꿀 수 있습니다. 인덱스는 `expireAfterSeconds` 는 초 단위.',
     "mongosh --quiet lab --eval \"\ndb.sessions.updateMany({ lastSeen: { \\$type: 'string' } }, [ { \\$set: { lastSeen: { \\$toDate: '\\$lastSeen' } } } ]);\n"
     "db.sessions.createIndex({ lastSeen: 1 }, { expireAfterSeconds: 1800 });\nprint(db.sessions.countDocuments({ lastSeen: { \\$type: 'string' } }))\"\n\n"
     '# TTL 감시자는 Date 가 아닌 값을 조용히 건너뛴다. 오류도 경고도 없어서 "왜 안 지워지지" 하게 되는 흔한 함정이다',
     retry_setup(JS1),
     [chk('lastSeen 에 30분 TTL 인덱스가 있다', mq(CHK1A) + ' | grep -qx OK'),
      chk('문자열이던 lastSeen 이 같은 시각의 날짜로 바뀌었다', mq(CHK1B) + ' | grep -qx OK')])

# ---- 실습 2: 배열 필드 + 정렬 복합 인덱스
JS2 = r'''
const tags = ['eco', 'sale', 'new', 'best', 'gift', 'kids', 'pro', 'mini'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const docs = [];
for (let i = 1; i <= 6000; i++) { const t = [...new Set([pick(tags), pick(tags), pick(tags)])]; docs.push({ _id: i, name: 'p' + i, tags: t, price: 100 * (1 + Math.floor(Math.random() * 500)), stock: Math.floor(Math.random() * 50) }); }
db.products.insertMany(docs);
'''
SEARCH = '''#!/bin/sh
# 사용: sh /srv/lab/search.sh <태그>
# 그 태그를 가진 상품 중 가장 싼 10개의 이름을 찍는다. 이 파일은 고치지 않아도 됩니다.
mongosh --quiet lab --eval "db.products.find({ tags: '$1' }).sort({ price: 1, _id: 1 }).limit(10).forEach(d => print(d.name))"
'''
CHK2 = r'''
const e = db.products.find({ tags: 'gift' }).sort({ price: 1, _id: 1 }).limit(10).explain('executionStats');
const s = JSON.stringify(e.queryPlanner.winningPlan);
const ex = e.executionStats;
print(s.includes('IXSCAN') && !s.includes('"SORT"') && ex.totalDocsExamined <= 10 && ex.nReturned === 10 ? 'OK' : 'NG');
'''
b.nt('태그로 고르고 가격순으로 10개, 정렬 없이',
     MONGO_NOTE + '\n\n`/srv/lab/search.sh <태그>` 는 `products`(6천 개, `tags` 는 배열)에서 그 태그를 가진 상품 중 가장 싼 10개를 찾습니다. '
     '지금은 컬렉션 전체를 읽고 메모리에서 정렬합니다(`explain("executionStats")` 로 확인해 보세요).\n\n'
     '인덱스를 만들어, 이 쿼리가 **메모리 정렬(SORT 단계) 없이** 인덱스를 따라 읽고 문서는 10개만 보게 하세요. 채점은 `gift` 태그로 실행 계획을 봅니다.',
     '같음 조건 필드(tags) 다음에 정렬 필드(price, _id)를 두는 복합 인덱스입니다. tags 가 배열이라 멀티키 인덱스가 되지만, 배열 필드가 하나라 괜찮습니다.',
     'mongosh --quiet lab --eval "db.products.createIndex({ tags: 1, price: 1, _id: 1 })"\n'
     "mongosh --quiet lab --eval \"const e = db.products.find({ tags: 'gift' }).sort({ price: 1, _id: 1 }).limit(10).explain('executionStats'); "
     'print(e.executionStats.totalDocsExamined, e.executionStats.totalKeysExamined)"\n\n'
     '# 태그 하나로 같음 조건을 걸면 그 태그의 인덱스 항목은 price 순으로 이어져 있어 앞에서 10개만 읽고 멈춘다(같음 → 정렬 순서, ESR 의 E 와 S)',
     retry_setup(JS2, files={f'{L}/search.sh': SEARCH}),
     [chk('메모리 정렬 없이 인덱스로 10개만 읽는다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 텍스트 검색
JS3 = r'''
const words = ['redis', 'mongodb', 'kafka', 'index', 'cluster', 'backup', 'latency', 'replica', 'shard', 'cache', 'queue', 'stream'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const K = pick(['replica', 'shard', 'latency', 'backup']);
for (let i = 1; i <= 300; i++) {
  const body = []; const n = 20 + Math.floor(Math.random() * 30);
  for (let k = 0; k < n; k++) body.push(Math.random() < 0.05 ? K : pick(words));
  db.articles.insertOne({ _id: i, title: 'post ' + i + (Math.random() < 0.05 ? ' ' + K : ''), body: body.join(' ') });
}
db.articles.createIndex({ title: 'text', body: 'text' }, { weights: { title: 5 }, name: 'tmp_text' });
const top = db.articles.find({ $text: { $search: K } }, { score: { $meta: 'textScore' } }).sort({ score: { $meta: 'textScore' }, _id: 1 }).limit(3).toArray();
const sc = db.articles.find({ $text: { $search: K } }, { score: { $meta: 'textScore' } }).sort({ score: { $meta: 'textScore' } }).limit(4).toArray().map(d => d.score);
if (top.length < 3 || new Set(sc).size !== 4) throw new Error('retry');
db.articles.dropIndex('tmp_text');
require('fs').writeFileSync('/srv/lab/keyword.txt', K + '\n');
require('fs').writeFileSync('/var/tmp/.lab_ans', top.map(d => d._id).join('\n'));
'''
CHK3 = r'''
const ix = db.articles.getIndexes().find(i => i.key && i.key._fts === 'text' && i.weights && i.weights.title === 5 && i.weights.body === 1);
print(ix ? 'OK' : 'NG');
'''
b.nt('제목에 가중치를 준 텍스트 검색 상위 3개',
     MONGO_NOTE + '\n\n`articles` 컬렉션(`{_id, title, body}`)에서 `/srv/lab/keyword.txt` 의 낱말로 검색하려 합니다.\n'
     '1. `title` 과 `body` 에 텍스트 인덱스를 만들되, 제목에 든 낱말이 **5배** 무겁게(가중치 title 5, body 1) 하세요.\n'
     '2. 그 낱말로 검색해 점수(textScore)가 높은 **상위 3개 문서의 `_id`** 를 `/srv/lab/top.txt` 에 한 줄에 하나씩, 점수 순으로 적으세요.',
     '`createIndex({title: "text", body: "text"}, {weights: {title: 5}})`. 검색은 `find({$text: {$search: 낱말}}, {score: {$meta: "textScore"}}).sort({score: {$meta: "textScore"}})`.',
     'K=$(cat /srv/lab/keyword.txt)\nmongosh --quiet lab --eval "db.articles.createIndex({ title: \'text\', body: \'text\' }, { weights: { title: 5 } })"\n'
     "mongosh --quiet lab --eval \"db.articles.find({ \\$text: { \\$search: '$K' } }, { score: { \\$meta: 'textScore' } }).sort({ score: { \\$meta: 'textScore' } }).limit(3).forEach(d => print(d._id))\" > /srv/lab/top.txt\n"
     'cat /srv/lab/top.txt\n\n'
     '# 텍스트 인덱스는 컬렉션에 하나만 둘 수 있다. 낱말을 어간으로 줄이고(영어 기본) 불용어를 뺀다. 한국어 형태소 분석은 없어 운영에서는 Atlas Search·Elasticsearch 를 쓰기도 한다',
     retry_setup(JS3),
     [chk('제목 5배 가중치 텍스트 인덱스가 있다', mq(CHK3) + ' | grep -qx OK'),
      chk('점수 상위 3개가 맞다', '[ -s /var/tmp/.lab_ans ] && [ "$(tr -d " \\r" < /srv/lab/top.txt | grep .)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 4: 대소문자 무시 인덱스
JS4 = r'''
const first = ['kim', 'lee', 'park', 'choi', 'jung', 'kang', 'cho', 'yoon'];
const docs = [];
for (let i = 1; i <= 5000; i++) {
  let e = first[i % 8] + i + '@Example.com';
  if (Math.random() < 0.5) e = e.toUpperCase(); else if (Math.random() < 0.5) e = e[0].toUpperCase() + e.slice(1);
  docs.push({ _id: i, email: e, name: 'user' + i });
}
db.users.insertMany(docs);
db.users.createIndex({ email: 1 });
'''
FIND = '''#!/bin/sh
# 사용: sh /srv/lab/find.sh <이메일>
# 대소문자를 가리지 않고 이메일로 사용자를 찾아 이름(name)을 찍는다. 지금은 i 옵션 정규식이라 인덱스 키를 모두 훑는다.
mongosh --quiet lab --eval "const d = db.users.findOne({ email: new RegExp('^' + '$1'.replace(/[.]/g, '[.]') + '\\$', 'i') }); if (d) print(d.name)"
'''
CHK4 = ('N=$(( 1 + $(od -An -N2 -tu2 /dev/urandom) % 5000 )); '
        'E=$(N=$N ' + mq("const d = db.users.findOne({ _id: +process.env.N }); print(d.email.split('').map((c, i) => i % 2 ? c.toLowerCase() : c.toUpperCase()).join(''))") + '); '
        + mq("db.setProfilingLevel(0); db.system.profile.drop(); db.setProfilingLevel(2)") + ' >/dev/null; '
        'R=$(timeout 10 sh /srv/lab/find.sh "$E" 2>/dev/null | tr -d "\\r"); '
        + mq("db.setProfilingLevel(0)") + ' >/dev/null; '
        '[ "$R" = "user$N" ] && '
        + mq("const p = db.system.profile.find({ ns: 'lab.users', op: 'query' }).toArray(); print(p.length >= 1 && p.every(x => (x.planSummary || '').includes('IXSCAN') && x.docsExamined <= 2 && x.keysExamined <= 3) ? 'OK' : 'NG')")
        + ' | grep -qx OK')
b.nt('대소문자 섞인 이메일을 인덱스로 찾기',
     MONGO_NOTE + '\n\n`users`(5천 명)의 `email` 은 가입할 때 친 대소문자 그대로 저장돼 있습니다(`KIM1@EXAMPLE.COM`, `Lee2@Example.com` 등). '
     '`/srv/lab/find.sh <이메일>` 은 대소문자를 무시하고 찾지만, `i` 정규식이라 인덱스 키를 전부 훑습니다.\n\n'
     '대소문자를 무시하는 **인덱스**를 만들고 `find.sh` 를 고쳐, 어떤 대소문자로 줘도 그 인덱스로 키 몇 개만 보고 찾게 하세요(저장된 email 값은 바꾸지 않습니다). '
     '채점은 프로파일러를 켜고 무작위 대소문자로 `find.sh` 를 실행해 결과와 실행 계획을 봅니다.',
     'collation `{locale: "en", strength: 2}` 는 대소문자를 같은 글자로 봅니다. 이 collation 으로 인덱스를 만들고, 조회도 **같은 collation** 으로 같음 조건(`findOne({email: 값})` 에 `.collation(...)` 또는 `find(...).collation(...)`)을 주어야 그 인덱스를 씁니다.',
     "mongosh --quiet lab --eval \"db.users.createIndex({ email: 1 }, { name: 'email_ci', collation: { locale: 'en', strength: 2 } })\"\n"
     "cat > /srv/lab/find.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"const d = db.users.find({ email: '$1' }).collation({ locale: 'en', strength: 2 }).limit(1).toArray()[0]; if (d) print(d.name)\"\nEOF\n"
     'sh /srv/lab/find.sh lEE9@eXAMPLE.cOM\n\n'
     '# collation 이 다른 쿼리는 그 인덱스를 못 쓴다. 컬렉션 기본 collation 을 정하거나, 소문자로 바꾼 email_lower 필드를 따로 두는 방법도 있다',
     retry_setup(JS4, files={f'{L}/find.sh': FIND}),
     [chk('무작위 대소문자로 줘도 인덱스로 찾는다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 문자열로 들어간 문서가 몇 건인지 본다
mongosh --quiet lab --eval 'db.sessions.countDocuments({lastSeen: {$type: "string"}})'

# 그 문서들만 Date 로 바꾼 뒤 TTL 인덱스를 만든다
mongosh --quiet lab --eval 'db.sessions.updateMany({lastSeen: {$type: "string"}}, [{$set: {lastSeen: {$toDate: "$lastSeen"}}}])'
mongosh --quiet lab --eval 'db.sessions.createIndex({lastSeen: 1}, {expireAfterSeconds: 1800})'

# TTL 감시자는 Date 가 아닌 값을 조용히 건너뛴다. 오류도 경고도 없어서 "왜 안 지워지지" 하게 되는 흔한 함정이다''',
    7: EX + '''cat /srv/lab/keyword.txt

# weights 에 적지 않은 필드의 가중치는 1 이다
mongosh --quiet lab --eval 'db.articles.createIndex({title: "text", body: "text"}, {weights: {title: 5}})'

# 점수($meta: "textScore")가 높은 순으로 3개만 본다
mongosh --quiet lab --eval 'db.articles.find({$text: {$search: "replica"}}).sort({score: {$meta: "textScore"}}).limit(3).forEach(d => print(d._id))' > /srv/lab/top.txt
cat /srv/lab/top.txt

# 텍스트 인덱스는 컬렉션에 하나만 둘 수 있다. 낱말을 어간으로 줄이고(영어 기본) 불용어를 뺀다. 한국어 형태소 분석은 없어 운영에서는 Atlas Search·Elasticsearch 를 쓰기도 한다''',
    8: '''# strength 2 는 대소문자를 같게 본다는 뜻이다. 이미 있는 email_1 인덱스와 이름이 겹치지 않게 이름을 준다
mongosh --quiet lab --eval 'db.users.createIndex({email: 1}, {name: "email_ci", collation: {locale: "en", strength: 2}})'

# 쿼리도 인덱스와 같은 collation 을 줘야 그 인덱스를 쓴다
```edit /srv/lab/find.sh
-mongosh --quiet lab --eval "const d = db.users.findOne({ email: new RegExp('^' + '$1'.replace(/[.]/g, '[.]') + '\\$', 'i') }); if (d) print(d.name)"
+mongosh --quiet lab --eval "const d = db.users.find({ email: '$1' }).collation({ locale: 'en', strength: 2 }).toArray()[0]; if (d) print(d.name)"
```

sh /srv/lab/find.sh lEE9@eXAMPLE.cOM

# collation 이 다른 쿼리는 그 인덱스를 못 쓴다. 컬렉션 기본 collation 을 정하거나, 소문자로 바꾼 email_lower 필드를 따로 두는 방법도 있다''',
})

if __name__ == '__main__':
    preview(b)
