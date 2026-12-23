import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1191: 알고리즘 단원 131(해시와 집합) 실전 심화 — 1175(display 47, 심화) 뒤(display 48). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 4묶음 1190~1199). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md,
#   심화 표시 docs/specs/spec_advanced_sets.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실전 심화: 만들기·바꾸기·지우기가 섞인 기록, 두 단계 대조, 다시 생기는 항목처럼 규칙이 3~4개 얽힌 입력에서 해시가 중심이다.
# 겹침: 1152(대조·세기·묶기 퀴즈), 1153(설정 비교·첫 중복·합 쌍·같은 패키지 묶음·경로별 최다 IP), 1169(LRU·요청 응답 짝·합이 K 인 구간·중복 없는 최장 구간),
#   1175(일관된 해싱·두 단계 조인·최근 N 개 고유 수), 1183(세션 나누기·키 충돌·도메인 규칙·멱등 키), 1182 alert_rules(와일드카드 규칙을 열쇠 6개로 세기),
#   1184 ticket_queue 와 같은 지연 삭제 기법이지만 소재·규칙이 다름:
#   - label_select: 라벨 → 파드 집합의 역색인을 만들기·바꾸기·지우기에 맞춰 고치고, 질의는 **가장 작은** 후보 집합에서 시작해 나머지 조건만 확인한다
#     (첫 조건부터 시작하면 흔한 라벨이 앞에 와서 느리다). 부정 조건(k!=v, !k)은 후보를 걸러서만 쓴다.
#   - bill_match: (주문, 품목, 금액) 열쇠로 먼저 금액까지 같은 짝을 모두 맺고, 남은 것만 (주문, 품목) 열쇠로 이어 붙이는 두 단계 대조(중복 건수까지 맞추는 다중 집합).
#     1153 config_diff 는 키 하나에 값 하나, 1169 req_join 은 ID 하나로 짝, 1170 account_diff 는 정렬된 두 명단이고, 여기는 같은 열쇠가 여러 번 나오고 맺는 순서가 답을 바꾼다.
#   - lone_alerts: 지금 한 번만 울린 경보 중 가장 먼저 울린 것을, 횟수 사전 + 처음 울린 순서의 줄 + 낡은 항목을 앞에서 버리기로 바로 답한다(해제 후 다시 울리면 새 자리).
#     1175 recent_unique 는 고정 창의 고유 수, 1169 lru_sim 은 최근 사용 순서다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.36~0.44초, 첫 긍정 조건의 집합에서 시작하는 풀이와 질의마다 모든 파드를 훑는 풀이는 timeout 30(기록 3만 줄·get 약 8천, 답 중 0 - 은 약 20%)


b = SetBuilder(1191, '해시 실전 심화: 라벨 선택자로 파드 고르기, 주문과 청구 대조, 한 번만 울린 경보',
               '파이썬 solution 함수를 써서, 만들기·바꾸기·지우기가 섞인 실무 기록을 사전과 집합으로 처리합니다. 라벨 → 파드 색인을 고쳐 가며 선택자 조건에 맞는 파드를 가장 작은 후보에서 찾고, '
               '같은 품목이 여러 번 나오는 주문과 청구를 금액까지 같은 짝부터 맺어 누락·중복·금액 차이를 가리고, 지금 한 번만 울린 경보 중 가장 먼저 울린 것을 바로 답합니다.',
               'linux', '알고리즘', 131, 48, '🏷️',
               [{"title": "Kubernetes 문서: Labels and Selectors", "url": "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"},
                {"title": "Python 문서: dict 와 set (Mapping Types)", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"}], 1191)
b.use_case = '라벨 검색·정산 대조·경보 정리처럼 바뀌는 데이터를 계속 묻는 도구를, 다시 다 훑지 않고 색인과 사전으로 바로 답하게 짤 수 있어요.'
b.advanced = True


fn(b, 'label_select', '라벨 선택자로 파드 고르기', 'commands',
    r'''
쿠버네티스처럼 라벨로 파드를 고릅니다. `commands` 의 명령을 차례로 처리하세요.

- `["pod", 이름, 라벨]`: 파드를 만듭니다. 라벨은 딕셔너리입니다. 같은 이름이 이미 있으면 라벨을 통째로 바꿉니다.
- `["del", 이름]`: 파드를 지웁니다. 없는 이름이면 무시합니다.
- `["get", 조건 목록]`: 조건을 **모두** 만족하는 파드를 찾아 `[개수, 이름이 가장 앞선 파드]` 를 답합니다. 없으면 `[0, "-"]` 입니다.

조건은 네 가지입니다. 조건 목록에는 `k=v` 나 `k` 가 적어도 하나 있습니다.

- `"k=v"`: 라벨 k 의 값이 v
- `"k!=v"`: 라벨 k 가 없거나 값이 v 가 아님
- `"k"`: 라벨 k 가 있음
- `"!k"`: 라벨 k 가 없음

`get` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `commands` 의 길이 ≤ 40,000
조건을 `=` 로 나눌 때는 **첫** `=` 만 씁니다. 값에도 `=` 가 있을 수 있습니다
''',
    [([['pod', 'web-1', {'app': 'shop', 'env': 'prod'}], ['pod', 'web-2', {'app': 'shop', 'env': 'prod', 'canary': 'true'}], ['pod', 'web-3', {'app': 'blog', 'env': 'stage'}], ['get', ['app=shop']], ['get', ['app=shop', '!canary']], ['get', ['env!=prod', 'app']], ['del', 'web-1'], ['get', ['env=prod']]],),
     ([['pod', 'a', {'x': '1'}], ['pod', 'a', {}], ['get', ['x']]],)],
    ['- app=shop: web-1, web-2 → 2, web-1\n- 그중 canary 라벨이 없는 것 → 1, web-1\n- app 이 있고 env 가 prod 가 아닌 것 → 1, web-3\n- web-1 을 지운 뒤 env=prod → 1, web-2',
     '같은 이름으로 다시 만들어 라벨이 모두 없어졌습니다. 0, - 입니다.'],
    '질의마다 모든 파드를 훑으면 파드 1만여 개 × 질의 수천 번입니다. `k=v` 와 `k` 마다 그 라벨을 가진 파드 이름의 집합을 두고, 파드를 바꾸거나 지울 때 옛 라벨의 집합에서도 빼세요. 질의는 `k=v`, `k` 조건의 집합 중 **가장 작은 것**을 후보로 삼아 나머지 조건만 확인합니다.',
    r'''
def match(labels, cond):
    if '!=' in cond:
        k, v = cond.split('!=', 1)
        return labels.get(k) != v
    if '=' in cond:
        k, v = cond.split('=', 1)
        return labels.get(k) == v
    if cond[0] == '!':
        return cond[1:] not in labels
    return cond in labels

def solution(commands):
    pods = {}                           # 이름 -> 라벨
    index = {}                          # "k=v" 와 "k" -> 그 라벨을 가진 파드 이름들
    answer = []

    def remove(name):
        for k, v in pods.pop(name, {}).items():
            index[k + '=' + v].discard(name)
            index[k].discard(name)

    for op, *arg in commands:
        if op == 'pod':
            name, labels = arg
            remove(name)
            pods[name] = labels
            for k, v in labels.items():
                index.setdefault(k + '=' + v, set()).add(name)
                index.setdefault(k, set()).add(name)
        elif op == 'del':
            remove(arg[0])
        else:
            conds = arg[0]
            groups = [index.get(c, set()) for c in conds if '!' not in c]
            smallest = min(groups, key=len)     # 가장 작은 묶음에서 나머지만 확인
            hit = [p for p in smallest if all(match(pods[p], c) for c in conds)]
            answer.append([len(hit), min(hit)] if hit else [0, '-'])
    return answer
''', r'''
역색인: 라벨 → 파드 집합. 질의 비용은 가장 작은 후보 집합 크기 × 조건 수라, 드문 라벨(app=...)이 하나만 있어도 빠르다
집합 교집합(&)을 써도 되지만 작은 쪽부터 해야 한다. 부정 조건은 색인으로 후보를 만들 수 없어 거르기에만 쓴다(Kubernetes API 서버의 라벨 선택자와 같은 뜻)
''',
    gen=r'''
def gen(r, n0, ops, napps):
    envs, tiers = ['prod'] * 5 + ['stage'] * 2 + ['dev'], ['web', 'api', 'worker', 'db', 'cache']
    apps = [f'app-{r.getrandbits(20):05x}' for _ in range(napps)]
    names, alive, out = [], [], []
    def labels():
        lab = {'env': r.choice(envs), 'tier': r.choice(tiers), 'app': r.choice(apps), 'team': f't{r.randint(1, 30):02d}'}
        if r.random() < 0.7: lab['version'] = f'v{r.randint(1, 4)}'
        if r.random() < 0.08: lab['canary'] = 'true'
        if r.random() < 0.3: lab['zone'] = r.choice(['a', 'b', 'c'])
        ks = list(lab); r.shuffle(ks)
        return ','.join(f'{k}={lab[k]}' for k in ks)
    def newpod():
        nm = f'{r.choice(tiers)}-{r.getrandbits(32):08x}'
        names.append(nm); out.append(f'pod {nm} {labels()}')
    def sel():
        common = r.sample(['env=prod', 'tier=web', 'tier=api', 'env', 'team', 'version', 'env!=dev', '!canary'], r.randint(1, 3))
        if not any('!' not in c for c in common): common.insert(0, 'env=prod')
        rare = [f'app={r.choice(apps)}']
        if r.random() < 0.3: rare.append(r.choice(['!zone', 'zone', f'version!=v{r.randint(1, 4)}', 'canary', f'team=t{r.randint(1, 30):02d}']))
        return ','.join(common + rare)
    for _ in range(n0): newpod()
    for _ in range(ops):
        p = r.random()
        if p < 0.35: newpod()
        elif p < 0.45 and names: out.append(f'pod {r.choice(names)} {labels() if r.random() < 0.95 else "-"}')
        elif p < 0.55 and names: out.append(f'del {r.choice(names)}')
        else: out.append(f'get {sel()}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11911)
    cs = ['', 'get app=x\n', 'pod a -\nget app=x\n', 'pod a app=x\nget app\nget app=x\nget app=y\nget app,!app\n',
          'pod b app=x\npod a app=x\nget app=x\ndel a\nget app=x\ndel a\ndel zz\nget app=x\n',
          'pod a app=x,env=prod\npod a app=y\nget app=x\nget env\nget app=y,!env\n',
          'pod a app=x,env=prod\npod b app=x,env=dev\npod c app=x\nget app=x,env!=prod\nget app=x,!env\nget app=x,env\nget app=x,env=prod,env=dev\n',
          'pod a k=1,k=2\nget k=1\nget k=2\nget k\n', 'pod a url=http://h:80/?q=1\nget url=http://h:80/?q=1\nget url\n',
          '\npod a app=x\n\nget app=x\n\n']
    cs += [gen(r, 10, 40, 3), gen(r, 60, 200, 8), gen(r, 1500, 3000, 200)]
    return cs
def big():
    return gen(random.Random(11912), 12000, 18000, 1200)
''',
    read='([["pod", p[1], {} if p[2] == "-" else dict((z.partition("=")[0], z.partition("=")[2]) for z in p[2].split(","))] if p[0] == "pod" else ["get", p[1].split(",")] if p[0] == "get" else p for p in map(str.split, L) if len(p) == (3 if p and p[0] == "pod" else 2)],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    pods, idx, out = {}, {}, []
    def drop(n):
        for k, v in pods.pop(n).items():
            idx[k + '=' + v].discard(n); idx[k].discard(n)
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 3 and f[0] == 'pod':
            n = f[1]
            if n in pods: drop(n)
            lab = {}
            if f[2] != '-':
                for t in f[2].split(','):
                    k, _, v = t.partition('=')
                    lab[k] = v
            pods[n] = lab
            for k, v in lab.items():
                idx.setdefault(k + '=' + v, set()).add(n)
                idx.setdefault(k, set()).add(n)
        elif len(f) == 2 and f[0] == 'del':
            if f[1] in pods: drop(f[1])
        elif len(f) == 2 and f[0] == 'get':
            pos, conds = [], []
            for t in f[1].split(','):
                if '!=' in t:
                    k, _, v = t.partition('!='); conds.append((k, v, False))
                elif '=' in t:
                    k, _, v = t.partition('='); conds.append((k, v, True)); pos.append(t)
                elif t.startswith('!'):
                    conds.append((t[1:], None, False))
                else:
                    conds.append((t, None, True)); pos.append(t)
            cand = min((idx.get(p, ()) for p in pos), key=len)
            hit = [n for n in cand if all(((k in pods[n]) if v is None else (pods[n].get(k) == v)) == want for k, v, want in conds)]
            out.append(f'{len(hit)} {min(hit)}' if hit else '0 -')
    return '\n'.join(out)
''')

fn(b, 'bill_match', '주문과 청구 대조하기', 'orders, charges',
    r'''
주문 `[주문번호, 품목, 금액]` 과 청구 `[청구번호, 주문번호, 품목, 금액]` 을 맞춰 봅니다. 같은 주문이 여러 번 있을 수 있고(수량만큼), 주문 하나는 청구 하나와만 짝이 됩니다.

1. 청구를 차례로 보며, 주문번호, 품목, **금액까지 같은** 남은 주문이 있으면 짝을 짓습니다 → `"ok"`
2. 1번을 **모든 청구에 대해 끝낸 뒤**, 남은 청구를 차례로 보며 주문번호와 품목만 같은 남은 주문이 있으면 짝을 짓습니다 → `"mismatch"`
3. 그래도 남은 청구 → `"extra"`

청구마다 `[청구번호, 판정]` 을 `charges` 의 순서대로 반환하세요.
''', r'''
0 ≤ `orders`, `charges` 의 길이 ≤ 90,000
''',
    [([['A100', 'sku-1', 1200], ['A100', 'sku-2', 500], ['A101', 'sku-9', 3000], ['A102', 'sku-3', 800]], [['C1', 'A100', 'sku-1', 1200], ['C2', 'A100', 'sku-2', 550], ['C3', 'A101', 'sku-9', 3000], ['C4', 'A101', 'sku-9', 3000], ['C6', 'A102', 'sku-3', 700], ['C7', 'A102', 'sku-3', 800]]),
     ([['A', 'x', 10], ['A', 'x', 10]], [['C1', 'A', 'x', 9], ['C2', 'A', 'x', 10]])],
    ['- C1, C3, C7: 금액까지 같은 주문이 있음 → ok\n- C2: A100 sku-2 는 500 인데 550 을 청구 → mismatch\n- C4: 하나뿐인 주문을 C3 이 이미 씀 → extra\n- C6: 먼저 나왔지만 800 주문은 금액이 같은 C7 의 짝 → extra',
     'C2 가 먼저 10 짜리 하나와 짝이 되어 ok 이고, C1 은 남은 10 짜리와 금액만 다르니 mismatch 입니다.'],
    '청구마다 주문 목록을 처음부터 훑으면 7만 × 7만입니다. `(주문번호, 품목, 금액)` 을 키로 남은 주문 수를 세어 두고 1번을 끝낸 뒤, 남은 것만 `(주문번호, 품목)` 키로 다시 세어 2번을 하세요. 1번과 2번을 청구 하나씩 섞어 하면 예시의 C6 처럼 답이 달라집니다.',
    r'''
from collections import Counter

def solution(orders, charges):
    exact = Counter(map(tuple, orders))         # 남은 주문 수
    result = {}
    for cid, order, item, price in charges:     # 1. 금액까지 같은 짝
        if exact[order, item, price] > 0:
            exact[order, item, price] -= 1
            result[cid] = 'ok'

    left = Counter()                    # 남은 주문을 금액 없이 다시 센다
    for (order, item, price), c in exact.items():
        left[order, item] += c
    for cid, order, item, price in charges:     # 2. 금액만 다른 짝
        if cid not in result:
            if left[order, item] > 0:
                left[order, item] -= 1
                result[cid] = 'mismatch'
            else:
                result[cid] = 'extra'
    return [[c[0], result[c[0]]] for c in charges]
''', r'''
열쇠마다 줄(deque)을 두는 다중 집합 대조라 전체 O(주문 + 청구). get 으로 찾아 없는 열쇠를 새로 만들지 않는다
금액 차이를 먼저 맺으면 정확히 맞는 청구가 짝을 빼앗겨 엉뚱한 초과·차이가 생긴다. 정산 대조는 '강한 열쇠부터, 남은 것만 약한 열쇠로' 가 기본이다
''',
    gen=r'''
def gen(r, n, nord, nsku, bad=0.06):
    skus = [f'SKU-{r.randint(100, 999)}{r.choice("ABCDEFG")}' for _ in range(nsku)]
    price = {s: r.randint(5, 900) * 100 for s in skus}
    oids = [f'A{r.getrandbits(28):07x}' for _ in range(nord)]
    orders = []
    for _ in range(n):
        s = r.choice(skus)
        orders.append((r.choice(oids), s, price[s] if r.random() < 0.9 else price[s] - r.randint(1, 5) * 100))
    charges = []
    for o in orders:
        p = r.random()
        if p < bad / 3: continue
        amt = o[2]
        if p < bad: amt += r.choice([-1, 1]) * r.randint(1, 20) * 10
        item = o[1] if r.random() < 0.7 else (o[1].lower() if r.random() < 0.5 else o[1].title())
        charges.append([o[0], item, amt])
        if r.random() < bad / 3: charges.append([o[0], item, amt])
    for _ in range(int(n * bad / 4)):
        charges.append([r.choice(oids), r.choice(skus), r.randint(5, 900) * 100])
    r.shuffle(charges)
    return ('--- orders\n' + ''.join(f'{a} {b} {c}\n' for a, b, c in orders) +
            '--- charges\n' + ''.join(f'C{i + 1:06d} {a} {b} {c}\n' for i, (a, b, c) in enumerate(charges)))
def cases():
    r = random.Random(11913)
    cs = ['', '--- orders\n--- charges\n', '--- orders\nA1 X 100\n--- charges\n', '--- orders\n--- charges\nC1 A1 X 100\n',
          '--- orders\nA1 X 100\n--- charges\nC1 A1 x 100\n', '--- orders\nA1 X 100\n--- charges\nC1 a1 X 100\n',
          '--- orders\nA1 X 100\nA1 X 200\n--- charges\nC1 A1 X 150\nC2 A1 X 100\n',
          '--- orders\nA1 X 100\nA1 X 100\nA1 X 300\n--- charges\nC1 A1 X 300\nC2 A1 X 100\nC3 A1 X 100\nC4 A1 X 100\n',
          '--- orders\nA1 X 100\nA1 Y 100\n--- charges\nC1 A1 Y 120\nC2 A1 X 90\nC3 A1 X 80\n',
          '--- orders\nA2 Z 10\nA1 Z 10\nA2 Z 20\n--- charges\nC1 A2 Z 30\nC2 A2 Z 40\nC3 A1 Z 10\n',
          '\n--- orders\n\nA1 X 5\nbad line\n--- charges\nC1 A1 X 5 extra\nC2 A1 X 5\n']
    cs += [gen(r, 20, 5, 3, 0.4), gen(r, 200, 40, 6, 0.3), gen(r, 4000, 900, 50)]
    return cs
def big():
    return gen(random.Random(11914), 70000, 20000, 300)
''',
    read='(lambda O, H: ([[p[0], p[1].lower(), int(p[2])] for p in map(str.split, O.split("\\n")) if len(p) == 3], [[p[0], p[1], p[2].lower(), int(p[3])] for p in map(str.split, H.split("\\n")) if len(p) == 4]))(s.split("--- charges")[0].replace("--- orders", ""), s.split("--- charges")[1]) if "--- charges" in s else None', show='"\\n".join([f"ok {sum(x[1] == \'ok\' for x in r)}"] + ["extra " + x[0] for x in r if x[1] == "extra"] + ["mismatch " + x[0] for x in r if x[1] == "mismatch"])',
    brute=r'''
from collections import deque
def solve(inp):
    orders, charges, cur = [], [], None
    for x in inp.split('\n'):
        x = x.strip()
        if x == '--- orders': cur = orders; continue
        if x == '--- charges': cur = charges; continue
        f = x.split()
        if cur is orders and len(f) == 3: orders.append((f[0], f[1].lower(), int(f[2])))
        elif cur is charges and len(f) == 4: charges.append((f[0], f[1], f[2].lower(), int(f[3])))
    exact = {}
    for i, o in enumerate(orders):
        exact.setdefault(o, deque()).append(i)
    used, rest, ok = [False] * len(orders), [], 0
    for c in charges:
        q = exact.get(c[1:])
        if q:
            used[q.popleft()] = True; ok += 1
        else:
            rest.append(c)
    left = {}
    for i, o in enumerate(orders):
        if not used[i]: left.setdefault(o[:2], deque()).append(i)
    extra, mism = [], []
    for c in rest:
        q = left.get(c[1:3])
        if q:
            i = q.popleft(); used[i] = True
            mism.append(f'mismatch {c[0]} {c[1]} {c[2]} {orders[i][2]} {c[3]}')
        else:
            extra.append(f'extra {c[0]} {c[1]} {c[2]} {c[3]}')
    miss = [f'missing {o[0]} {o[1]} {o[2]}' for i, o in enumerate(orders) if not used[i]]
    return '\n'.join([f'ok {ok}'] + miss + extra + mism)
_s = solve
def solve(x): return '\n'.join(' '.join(y.split()[:2]) for y in _s(x).split('\n') if y and not y.startswith('missing'))
''')

fn(b, 'lone_alerts', '한 번만 울린 경보 중 가장 오래된 것', 'commands',
    r'''
경보 기록을 관리합니다. `commands` 의 명령을 차례로 처리하세요.

- `["fire", 이름]`: 경보가 울렸습니다.
- `["clear", 이름]`: 그 경보의 기록을 모두 지웁니다. 다음에 울리면 처음 울린 것으로 칩니다. 기록이 없으면 무시합니다.
- `["ask"]`: 지금 기록에서 **정확히 한 번** 울린 경보 중 가장 먼저 울린 것의 이름을 답합니다. 없으면 `"none"` 입니다.

`ask` 의 답을 차례로 담아 반환하세요.
''', r'''
0 ≤ `commands` 의 길이 ≤ 150,000
''',
    [([['fire', 'disk'], ['fire', 'cpu'], ['fire', 'disk'], ['ask'], ['fire', 'net'], ['clear', 'cpu'], ['fire', 'cpu'], ['ask'], ['fire', 'net'], ['ask']],),
     ([['ask'], ['fire', 'a'], ['fire', 'a'], ['ask'], ['clear', 'a'], ['fire', 'a'], ['ask']],)],
    ['- disk 는 두 번 울려 한 번뿐인 것은 `cpu`\n- cpu 를 지우고 다시 울려 net 뒤로 감 → `net`\n- net 도 두 번 울림 → `cpu`',
     '처음엔 기록이 없어 `none`, a 가 두 번 울려 `none`, 지운 뒤 다시 한 번 울려 `a` 입니다.'],
    '`ask` 마다 처음부터 훑으면 두 번 넘게 울린 경보 수만 개를 매번 지나갑니다. 횟수 딕셔너리와 함께 처음 울린 순서의 줄에 `(이름, 순번)` 을 넣고, `ask` 때 맨 앞이 더는 한 번짜리가 아니거나 지워졌다 다시 울려 순번이 바뀐 항목이면 버리세요. 한 번 낡은 항목은 다시 맞는 항목이 되지 않습니다.',
    r'''
from collections import deque

def solution(commands):
    count, born = {}, {}                # 울린 횟수, 처음 울린 순번
    order = deque()                     # 처음 울린 순서대로 (이름, 순번)
    answer = []
    for tick, (op, *arg) in enumerate(commands):
        if op == 'fire':
            name = arg[0]
            count[name] = count.get(name, 0) + 1
            if count[name] == 1:
                born[name] = tick
                order.append((name, tick))
        elif op == 'clear':
            count.pop(arg[0], None)
        else:
            while order:                # 더는 한 번짜리가 아닌 낡은 항목을 버린다
                name, t = order[0]
                if count.get(name) == 1 and born[name] == t:
                    break
                order.popleft()
            answer.append(order[0][0] if order else 'none')
    return answer
''', r'''
항목은 줄에 한 번 들어가고 한 번 빠지므로 ask 의 버리기는 전체 합쳐 O(fire 수). 지우지 않고 꺼낼 때 버리는 '지연 삭제'
순번을 함께 넣어야 해제 뒤 다시 울린 경보의 옛 자리를 새 자리와 구분한다. OrderedDict 에서 한 번짜리만 남기고 지워도 된다
''',
    gen=r'''
def gen(r, old, rounds, pool):
    names = [f'{r.choice(["disk", "cpu", "mem", "net", "pod", "cert", "dns"])}-{r.getrandbits(24):06x}' for _ in range(old + rounds)]
    olds = names[:old]
    cnt, firsts, out = {}, [], []
    def fire(a):
        cnt[a] = cnt.get(a, 0) + 1
        if cnt[a] == 1: firsts.append(a)
        out.append(f'fire {a}')
    def clear(a):
        cnt.pop(a, None); out.append(f'clear {a}')
    seq = olds + olds
    r.shuffle(seq)
    for a in seq: fire(a)
    recent, ptr = [], len(firsts)
    for i in range(rounds):
        a = names[old + i]
        fire(a); recent.append(a)
        p = r.random()
        while ptr < len(firsts) and cnt.get(firsts[ptr]) != 1: ptr += 1
        if p < 0.08 and ptr < len(firsts): fire(firsts[ptr])
        elif p < 0.45: fire(r.choice(recent[-pool:]))
        elif p < 0.55: clear(r.choice(olds))
        elif p < 0.62: clear(r.choice(recent[-pool:]))
        elif p < 0.7: fire(r.choice(olds))
        out.append('ask')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11915)
    cs = ['', 'ask\n', 'fire a\nask\n', 'fire a\nfire a\nask\n', 'fire a\nfire b\nask\nfire a\nask\nfire b\nask\n',
          'fire a\nclear a\nask\nfire a\nask\nclear zz\nask\n', 'fire a\nfire b\nfire a\nclear a\nfire a\nask\nfire b\nask\n',
          'fire a\nfire a\nfire a\nclear a\nask\nfire a\nask\n', 'fire x\n\nfire y\nask extra\nask\nfire\n']
    cs += [gen(r, 5, 20, 3), gen(r, 40, 100, 5), gen(r, 1000, 3000, 20)]
    return cs
def big():
    return gen(random.Random(11916), 50000, 30000, 30)
''',
    read='([p for p in map(str.split, L) if len(p) == 2 and p[0] in ("fire", "clear") or p == ["ask"]],)', show='"\\n".join(map(str, r))',
    brute=r'''
from collections import deque
def solve(inp):
    cnt, first, q, out = {}, {}, deque(), []
    lone = seq = 0
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 2 and f[0] == 'fire':
            a = f[1]; seq += 1
            c = cnt.get(a, 0) + 1; cnt[a] = c
            if c == 1:
                first[a] = seq; q.append((a, seq)); lone += 1
            elif c == 2:
                lone -= 1
        elif len(f) == 2 and f[0] == 'clear':
            a = f[1]
            if a in cnt:
                if cnt[a] == 1: lone -= 1
                del cnt[a], first[a]
        elif len(f) == 1 and f[0] == 'ask':
            while q and (cnt.get(q[0][0]) != 1 or first[q[0][0]] != q[0][1]): q.popleft()
            out.append(f'{lone} {q[0][0]}' if q else '0 none')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(y.split()[1] for y in _s(x).split('\n') if y)
''')

if __name__ == '__main__':
    preview(b)
