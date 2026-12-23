import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import gsetup, task, pychk
from set1564 import KG_DOCS
# 세트 1584: AI 단원 167(지식 그래프 만들기) 세 번째 세트. 퀴즈 3 + 실습 3: 이름이 다른 같은 개체 묶기, 근거 수로 사실 거르기, 바뀐 문서만 다시 반영하기.
# 겹침: 1564 실습 2 는 별칭 표가 주어진 경우. 여기 실습 1 은 "둘이 같다" 는 짝만 있을 때 묶음을 찾는다. 1565 는 만들어진 그래프의 질의·검사.

b = SetBuilder(1584, '지식 그래프 만들기 3: 같은 개체 묶기, 근거로 거르기, 바뀐 문서만 반영하기',
               '문서에서 뽑은 사실을 믿을 만한 그래프로 가꿉니다. "둘이 같다" 는 짝을 이어 개체를 하나로 묶고, 여러 문서가 말하거나 공식 문서가 말한 사실만 남기고, 문서 하나가 바뀌면 그 문서에서 나온 사실만 바꿉니다. '
               '퀴즈로 관계의 방향, 노드로 둘 것과 속성으로 둘 것, 온톨로지를 짚습니다.',
               'linux-ai', 'AI', 167, 82, '🕸️', KG_DOCS, 1584)
b.use_case = '사내 문서에서 자동으로 만든 지식 그래프에 같은 팀이 두 번 나오거나 낡은 사실이 남아 답이 틀릴 때, 어디서 온 사실인지 따라가 고칠 수 있어요.'

b.choice('반대 방향 관계도 저장할까',
         '`(web, depends_on, order)` 를 저장했습니다. "order 를 쓰는 서비스는?" 도 자주 묻습니다. `(order, used_by, web)` 도 따로 저장할 때 생기는 가장 큰 문제는?',
         '나중에 web 이 order 를 더는 쓰지 않게 되면 무엇을 지워야 할까요?',
         ['한쪽만 고쳐져 서로 어긋날 수 있다', '반대 방향으로는 질의할 수 없다', '노드 이름이 두 배로 길어진다', '같은 노드가 두 개로 나뉜다'], 0,
         '같은 사실이 두 줄이 되면 한쪽만 지우거나 고쳐 어긋나기 쉽습니다. 그래프 DB 는 간선을 양쪽에서 따라갈 수 있어, 한 방향만 저장하고 물을 때 거꾸로 따라가면 됩니다. 추론 규칙이 반대쪽을 만들어 내게 하는 방법도 있습니다.')
b.choice('노드로 둘 것과 속성으로 둘 것',
         '서비스 노드에 담당 팀, 포트 번호, 메모리 크기를 담으려 합니다. "이 팀이 맡은 다른 서비스는?" 을 자주 묻습니다. 따로 노드로 두고 간선으로 잇기에 알맞은 것은?',
         '다른 것과 이어져 다시 출발점이 되는 값을 고르세요.',
         ['담당 팀', '포트 번호', '메모리 크기', '세 가지 모두'], 0,
         '팀은 여러 서비스와 이어지고 팀장, 연락처 같은 자기 사실도 가지므로 노드로 두면 거기서 다시 따라갈 수 있습니다. 포트나 메모리 크기는 그 서비스를 설명하는 값일 뿐이라 속성이면 충분합니다. 모두 노드로 만들면 그래프가 커지고 질의만 복잡해집니다.')
b.choice('온톨로지가 정하는 것',
         '지식 그래프를 만들기 전에 온톨로지(스키마)를 정하자고 합니다. 온톨로지가 정하는 것은?',
         '개별 사실이 아니라 "어떤 사실을 담을 수 있는가" 입니다.',
         ['개체 종류와 허용하는 관계', '각 서비스의 실제 담당 팀', '문서를 자르는 청크 크기', '그래프 DB 의 서버 대수'], 0,
         '온톨로지는 "서비스, 팀, DB 가 있고 owned_by 는 서비스에서 팀으로만 간다" 처럼 개체 종류와 관계의 규칙입니다. LLM 에게 뽑으라고 할 때도, 뽑은 뒤 검사할 때도 기준이 됩니다. "web 의 담당은 A 팀" 같은 것은 그 틀에 담기는 사실입니다.')

SK1, SOL1 = task('merge.py', r'''
same = [line.split("\t") for line in open("/srv/lab/same.tsv").read().splitlines()]         # [이름1, 이름2]: 둘은 같은 것
triples = [line.split("\t") for line in open("/srv/lab/raw.tsv").read().splitlines()]       # [주어, 관계, 목적어]

group = {}       # 이름 -> 그 이름이 속한 묶음(set). 같은 묶음의 이름들은 같은 set 을 가리킨다
for a, b in same:
    #[
    #? TODO 1: a 의 묶음과 b 의 묶음을 합친 set 을 만들고(아직 없으면 자기 하나만 든 묶음), 그 안의 모든 이름이 합친 set 을 가리키게 한다
    #= pass
    merged = group.get(a, {a}) | group.get(b, {b})
    for name in merged:
        group[name] = merged
    #]


def canonical(name):
    """묶음을 대표하는 이름: 묶음에서 가나다·ABC 순으로 가장 앞선 이름. 묶음이 없으면 그대로."""
    #[
    #? TODO 2
    #= return name
    return min(group.get(name, {name}))
    #]


rows = sorted({(canonical(s), p, canonical(o)) for s, p, o in triples})
open("/srv/lab/graph.tsv", "w").write("".join("\t".join(x) + "\n" for x in rows))
print(len(triples), "->", len(rows))
''', 'python3 /srv/lab/merge.py\ncat /srv/lab/graph.tsv', 'A=B, B=C 면 A=C 다. 짝을 하나씩 바꿔 적으면 이어진 짝을 놓친다. 잘못된 짝 하나가 큰 묶음 둘을 합칠 수 있으니, 묶음이 갑자기 커지면 사람이 본다')
S1 = gsetup(r'''
G = [['order-svc', 'order', '주문 서비스', '주문'], ['pay-svc', 'payment', '결제 서비스'], ['commerce', '커머스팀', 'commerce-team'], ['stock-svc', '재고 서비스'], ['mail-svc']]
pairs = []
for g in G:
    g = g[:]; r.shuffle(g); pairs += [r.sample([g[i], g[i + 1]], 2) for i in range(len(g) - 1)]
# 네 이름짜리 묶음은 양 끝 짝이 먼저 나오고 가운데가 나중에 이어 준다
a = pairs[:3]; rest = pairs[3:]; r.shuffle(rest); pairs = [a[0]] + rest[:2] + [a[2]] + rest[2:] + [a[1]]
P = lambda g: r.choice(g)
T = []
for s, p, o in ((0, 'depends_on', 1), (0, 'depends_on', 3), (0, 'owned_by', 2), (1, 'owned_by', 2), (1, 'depends_on', 4), (3, 'owned_by', 2)):
    T += [[x, p, P(G[o])] for x in r.sample(G[s], min(len(G[s]), r.randint(2, 3)))]
r.shuffle(T)
w('same.tsv', ''.join('\t'.join(x) + '\n' for x in pairs)); w('raw.tsv', ''.join('\t'.join(x) + '\n' for x in T))
C = {x: min(g) for g in G for x in g}
ans('g', ''.join('\t'.join(x) + '\n' for x in sorted({(C[s], p, C[o]) for s, p, o in T})))
''', files={'merge.py': SK1})
b.nt('"둘이 같다" 는 짝을 이어 개체 묶기',
     '`/srv/lab/raw.tsv` 는 문서에서 뽑은 사실입니다(`주어<TAB>관계<TAB>목적어`). 같은 서비스가 `주문`, `order`, `order-svc` 처럼 여러 이름으로 나옵니다. `/srv/lab/same.tsv` 에는 같은 것이라고 확인된 이름 **두 개씩**이 있습니다. '
     '`주문 = order`, `order = order-svc` 이면 셋이 모두 같은 것입니다.\n\n`/srv/lab/merge.py` 의 두 `TODO` 를 채우세요.\n'
     '1. 짝을 읽을 때마다 두 이름이 속한 묶음(set)을 합칩니다. 합친 묶음 안의 **모든** 이름이 새 묶음을 가리켜야 합니다.\n2. `canonical(이름)` 은 그 묶음에서 순서가 가장 앞선 이름(`min`)을 돌려줍니다. 어느 짝에도 없던 이름은 그대로입니다.\n\n'
     '돌리면 이름이 하나로 모이고 겹친 사실이 사라진 `/srv/lab/graph.tsv` 가 생깁니다.\n\n파이썬 도움말: `{a}` 는 a 하나 든 set, `set1 | set2` 는 합치기, `group.get(a, {a})` 는 없으면 자기 하나만 든 set, `min(set)` 은 가장 앞선 값.',
     'group[a] 와 group[b] 두 개만 바꾸면, 전에 a 와 묶였던 다른 이름은 옛 묶음을 계속 가리킵니다.',
     SOL1, S1,
     [chk('같은 개체가 이름 하나로 모인 그래프를 만든다', pychk('c1', 'f = L + "/graph.tsv"; os.path.exists(f) and os.remove(f); out("merge.py"); assert open(f).read() == A("g")')),
      chk('짝이 어떤 순서로 나와도 끝까지 이어진다', pychk('c2', r'''
import random
o1, o2, g = open(L + "/same.tsv").read(), open(L + "/raw.tsv").read(), L + "/graph.tsv"
try:
    for k in range(4):
        n = [f"n{i}" for i in range(8)]; e = [(n[i], n[i + 1]) for i in range(7) if i != 4]; random.shuffle(n); random.shuffle(e)
        open(L + "/same.tsv", "w").write("".join(f"{a}\t{b}\n" for a, b in e)); open(L + "/raw.tsv", "w").write("".join(f"{x}\tis\tz\n" for x in n))
        out("merge.py"); assert open(g).read() == "n0\tis\tz\nn5\tis\tz\n"
finally:
    open(L + "/same.tsv", "w").write(o1); open(L + "/raw.tsv", "w").write(o2); out("merge.py")'''))])

SK2, SOL2 = task('filter.py', r'''
import json

official = set(json.load(open("/srv/lab/official.json")))        # 공식 문서 이름 목록
sources = {}                                                    # (주어, 관계, 목적어) -> 그 사실이 나온 문서들(set)
for line in open("/srv/lab/facts.tsv").read().splitlines():
    s, p, o, doc = line.split("\t")
    #[
    #? TODO 1: 이 사실의 문서 묶음에 doc 을 넣는다
    sources.setdefault((s, p, o), set()).add(doc)
    #]

keep, doubt = [], []
for fact, docs in sorted(sources.items()):
    row = "\t".join(fact) + f"\t{len(docs)}\n"
    #[
    #? TODO 2: 서로 다른 문서 2개 이상에 나왔거나, 공식 문서에 한 번이라도 나왔으면 keep 에, 아니면 doubt 에 row 를 더한다
    #= keep.append(row)
    if len(docs) >= 2 or docs & official:
        keep.append(row)
    else:
        doubt.append(row)
    #]
open("/srv/lab/graph.tsv", "w").write("".join(keep))
open("/srv/lab/doubt.tsv", "w").write("".join(doubt))
print("남김", len(keep), "확인 필요", len(doubt))
''', 'cd /srv/lab; python3 filter.py; echo "== 남긴 사실"; cat graph.tsv; echo "== 사람이 볼 것"; cat doubt.tsv',
                 'LLM 이 잘못 읽은 사실은 대개 한 문서에서 한 번만 나온다. 같은 문서에 두 번 나온 것은 근거 하나다. 거른 것은 버리지 말고 사람이 볼 목록으로 남긴다')
S2 = gsetup(r'''
S, O = ['web', 'order', 'pay', 'stock', 'user', 'mail'], ['order-db', 'user-db', 'cache']
off = ['arch.md', 'runbook.md']; un = ['memo-1', 'memo-2', 'chat-7', 'wiki-old']
F = r.sample([(a, p, o) for a in S for p, o in [('uses', x) for x in O] + [('calls', x) for x in S if x != a]], 14); R = []; K, Q = [], []
for i, f in enumerate(F):
    k = i % 5 if i < 10 else r.randrange(5)
    d = {0: [r.choice(off)], 1: r.sample(un, 2), 2: [r.choice(un)], 3: [r.choice(un)] * 2, 4: [r.choice(off), r.choice(un)]}[k]
    R += [f + (x,) for x in d]; (Q if k in (2, 3) else K).append('\t'.join(f) + '\t%d\n' % len(set(d)))
r.shuffle(R); w('facts.tsv', ''.join('\t'.join(x) + '\n' for x in R)); w('official.json', json.dumps(off))
ans('k', ''.join(sorted(K))); ans('q', ''.join(sorted(Q)))
''', files={'filter.py': SK2})
b.nt('근거가 충분한 사실만 그래프에 넣기',
     '`/srv/lab/facts.tsv` 는 LLM 이 여러 문서에서 뽑은 사실입니다(`주어<TAB>관계<TAB>목적어<TAB>문서`). 메모나 대화에서 한 번 나온 사실은 잘못 읽었거나 낡은 것일 수 있습니다. 공식 문서의 목록은 `/srv/lab/official.json` 입니다.\n\n'
     '`/srv/lab/filter.py` 의 두 `TODO` 를 채우세요.\n1. 사실마다 그 사실이 나온 문서를 set 으로 모읍니다. 같은 문서에 두 번 나온 것은 근거 하나로 칩니다.\n'
     '2. **서로 다른 문서 2개 이상**에 나왔거나 **공식 문서**에 나온 사실은 `keep`(→ `graph.tsv`)에, 나머지는 `doubt`(→ `doubt.tsv`, 사람이 확인할 것)에 넣습니다.\n\n'
     '파이썬 도움말: `사전.setdefault(키, set()).add(값)` 은 없으면 빈 set 을 만들고 넣기, `len(docs)` 는 개수, `docs & official` 은 두 set 에 함께 있는 것(없으면 거짓으로 침).',
     '조건은 "2개 이상 또는 공식" 입니다. 공식 문서 하나에만 나온 사실도 남아야 합니다.',
     SOL2, S2,
     [chk('근거가 충분한 사실만 graph.tsv 에 있다', pychk('c1', 'out("filter.py"); assert open(L + "/graph.tsv").read() == A("k")')),
      chk('나머지는 doubt.tsv 에 남는다', pychk('c2', 'out("filter.py"); assert open(L + "/doubt.tsv").read() == A("q")'))])

SK3, SOL3 = task('update.py', r'''
import sys

GRAPH = "/srv/lab/graph.tsv"                       # 한 줄에 주어, 관계, 목적어, 문서 (탭으로 나눔)
doc, new_file = sys.argv[1], sys.argv[2]           # 바뀐 문서 이름, 그 문서에서 새로 뽑은 사실 파일(주어, 관계, 목적어)
rows = [tuple(line.split("\t")) for line in open(GRAPH).read().splitlines()]
new = [tuple(line.split("\t")) for line in open(new_file).read().splitlines()]

#[
#? TODO 1: after 를 만든다. 다른 문서에서 나온 줄은 그대로 두고, 이 문서에서 나온 옛 줄은 모두 빼고, 새 사실에 문서 이름을 붙여 넣는다
#= after = rows
after = [x for x in rows if x[3] != doc] + [x + (doc,) for x in new]
#]
#[
#? TODO 2: 문서 이름을 뗀 사실끼리 견줘, 그래프에서 완전히 사라진 사실(gone)과 처음 생긴 사실(added)을 set 으로 구한다
#= gone, added = set(), set()
before_facts, after_facts = {x[:3] for x in rows}, {x[:3] for x in after}
gone, added = before_facts - after_facts, after_facts - before_facts
#]
open(GRAPH, "w").write("".join("\t".join(x) + "\n" for x in sorted(set(after))))
for f in sorted(gone):
    print("-", *f)
for f in sorted(added):
    print("+", *f)
''', 'cd /srv/lab; cp graph.tsv before.tsv; python3 update.py wiki-2 new.tsv; diff before.tsv graph.tsv', '사실마다 나온 문서를 적어 두면(출처), 문서 하나가 바뀔 때 전체를 다시 뽑지 않아도 된다. 다른 문서도 말하는 사실은 살아남는다')
S3 = gsetup(r'''
S = ['web', 'order', 'pay', 'stock', 'user', 'mail', 'search']; T = ['commerce', 'platform', 'growth']
A_ = r.sample([(a, 'calls', b_) for a in S for b_ in S if a != b_], 12) + [(s, 'owned_by', r.choice(T)) for s in S[:3]]; r.shuffle(A_)
own, shared, other = A_[:4], A_[4:6], A_[6:11]; fresh, take = A_[11:13], other[:1]
old = [x + ('wiki-2',) for x in own + shared] + [x + ('wiki-%d' % r.choice([1, 3]),) for x in shared + other]
new = own[:2] + fresh + take                      # own[2:] 는 사라지고, shared 는 다른 문서 덕에 남는다. take 는 다른 문서에 이미 있던 사실
r.shuffle(new); F = lambda R: ''.join('\t'.join(x) + '\n' for x in R)
w('graph.tsv', F(sorted(old))); w('new.tsv', F(new)); ans('old', F(sorted(old)))
ans('aft', F(sorted([x for x in old if x[3] != 'wiki-2'] + [x + ('wiki-2',) for x in new])))
ans('msg', '\n'.join(['- ' + ' '.join(x) for x in sorted(own[2:])] + ['+ ' + ' '.join(x) for x in sorted(fresh)]))
ans('del', '\n'.join('- ' + ' '.join(x) for x in sorted(own)))
''', files={'update.py': SK3})
b.nt('바뀐 문서에서 나온 사실만 바꾸기',
     '`/srv/lab/graph.tsv` 의 각 줄은 `주어<TAB>관계<TAB>목적어<TAB>문서` 입니다. 같은 사실이 여러 문서에서 나왔으면 문서마다 한 줄씩 있습니다. 문서 `wiki-2` 가 고쳐져, 그 문서에서 다시 뽑은 사실이 `/srv/lab/new.tsv`(문서 이름 없이 세 칸)에 있습니다.\n\n'
     '`python3 /srv/lab/update.py wiki-2 /srv/lab/new.tsv` 가 바르게 반영하도록 두 `TODO` 를 채우세요.\n1. `after`: 다른 문서의 줄은 그대로, `wiki-2` 의 옛 줄은 모두 빼고, 새 사실에 문서 이름을 붙여 더합니다.\n'
     '2. `gone` 과 `added`: 문서를 떼고 **사실만** 견줘 완전히 사라진 것과 처음 생긴 것을 구합니다. 다른 문서가 여전히 말하는 사실은 사라진 것이 아닙니다.\n\n'
     '한 번 돌리면 `graph.tsv` 가 바뀝니다. 처음부터 다시 해 보려면 먼저 `cp /srv/lab/graph.tsv /srv/lab/backup.tsv` 로 떠 두세요.\n\n'
     '파이썬 도움말: `x[3]` 은 넷째 칸, `x[:3]` 은 앞 세 칸, `x + (doc,)` 는 끝에 칸 붙이기, `{x[:3] for x in rows}` 는 set 만들기, `set1 - set2` 는 set1 에만 있는 것.',
     '문서까지 넣고 견주면 다른 문서에 남아 있는 사실도 사라졌다고 나옵니다.',
     SOL3, S3,
     [chk('바뀐 문서의 사실만 바뀌고, 사라진 것과 생긴 것을 알린다', pychk('c1', 'g = L + "/graph.tsv"; open(g, "w").write(A("old")); m = out("update.py", "wiki-2", "new.tsv"); assert open(g).read() == A("aft") and m == A("msg")')),
      chk('같은 내용을 두 번 반영해도 그대로다', pychk('c2', 'g = L + "/graph.tsv"; open(g, "w").write(A("old")); out("update.py", "wiki-2", "new.tsv"); assert out("update.py", "wiki-2", "new.tsv") == "" and open(g).read() == A("aft")')),
      chk('문서가 지워지면(새 사실 없음) 그 문서만의 사실이 사라진다', pychk('c3', r'''
g = L + "/graph.tsv"; open(g, "w").write(A("old")); m = out("update.py", "wiki-2", "/dev/null")
assert m == A("del") and open(g).read() == "".join(x + "\n" for x in A("old").splitlines() if not x.endswith("\twiki-2")); open(g, "w").write(A("aft"))'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 두 묶음을 합치고, 그 안의 모든 이름이 합친 묶음을 가리키게 한다. 그래야 다음 짝도 이어진다
```edit /srv/lab/merge.py
 for a, b in same:
-    # TODO 1: a 의 묶음과 b 의 묶음을 합친 set 을 만들고(아직 없으면 자기 하나만 든 묶음), 그 안의 모든 이름이 합친 set 을 가리키게 한다
-    pass
+    merged = group.get(a, {a}) | group.get(b, {b})
+    for name in merged:
+        group[name] = merged
 
```

# 묶음에서 가장 앞선 이름이 대표다
```edit /srv/lab/merge.py
     ""\"묶음을 대표하는 이름: 묶음에서 가나다·ABC 순으로 가장 앞선 이름. 묶음이 없으면 그대로.""\"
-    # TODO 2
-    return name
+    return min(group.get(name, {name}))
 
```

python3 /srv/lab/merge.py
cat /srv/lab/graph.tsv

# A=B, B=C 면 A=C 다. 짝을 하나씩 바꿔 적으면 이어진 짝을 놓친다. 잘못된 짝 하나가 큰 묶음 둘을 합칠 수 있으니, 묶음이 갑자기 커지면 사람이 본다''',
    5: '''# set 에 넣으면 같은 문서가 두 번 나와도 하나로 센다
```edit /srv/lab/filter.py
     s, p, o, doc = line.split("\\t")
-    # TODO 1: 이 사실의 문서 묶음에 doc 을 넣는다
+    sources.setdefault((s, p, o), set()).add(doc)
 
```

# docs & official 은 두 묶음에 모두 있는 문서다. 하나라도 있으면 참이다
```edit /srv/lab/filter.py
     row = "\\t".join(fact) + f"\\t{len(docs)}\\n"
-    # TODO 2: 서로 다른 문서 2개 이상에 나왔거나, 공식 문서에 한 번이라도 나왔으면 keep 에, 아니면 doubt 에 row 를 더한다
-    keep.append(row)
+    if len(docs) >= 2 or docs & official:
+        keep.append(row)
+    else:
+        doubt.append(row)
 open("/srv/lab/graph.tsv", "w").write("".join(keep))
```

cd /srv/lab; python3 filter.py; echo "== 남긴 사실"; cat graph.tsv; echo "== 사람이 볼 것"; cat doubt.tsv

# LLM 이 잘못 읽은 사실은 대개 한 문서에서 한 번만 나온다. 같은 문서에 두 번 나온 것은 근거 하나다. 거른 것은 버리지 말고 사람이 볼 목록으로 남긴다''',
    6: '''# 이 문서에서 나온 옛 줄만 빼고 새 줄을 넣는다. 같은 사실이 다른 문서에 남아 있을 수 있어, 문서 이름을 떼고 앞뒤를 견준다
```edit /srv/lab/update.py
 
-# TODO 1: after 를 만든다. 다른 문서에서 나온 줄은 그대로 두고, 이 문서에서 나온 옛 줄은 모두 빼고, 새 사실에 문서 이름을 붙여 넣는다
-after = rows
-# TODO 2: 문서 이름을 뗀 사실끼리 견줘, 그래프에서 완전히 사라진 사실(gone)과 처음 생긴 사실(added)을 set 으로 구한다
-gone, added = set(), set()
+after = [x for x in rows if x[3] != doc] + [x + (doc,) for x in new]
+before_facts, after_facts = {x[:3] for x in rows}, {x[:3] for x in after}
+gone, added = before_facts - after_facts, after_facts - before_facts
 open(GRAPH, "w").write("".join("\\t".join(x) + "\\n" for x in sorted(set(after))))
```

cd /srv/lab; cp graph.tsv before.tsv; python3 update.py wiki-2 new.tsv; diff before.tsv graph.tsv

# 사실마다 나온 문서를 적어 두면(출처), 문서 하나가 바뀔 때 전체를 다시 뽑지 않아도 된다. 다른 문서도 말하는 사실은 살아남는다''',
})

if __name__ == '__main__':
    preview(b)
