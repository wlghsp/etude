import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1153: 알고리즘 단원 131(해시와 집합) 코드 실습 — 1152(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "알고리즘 분야 작업 시작하자" → 계획안 "진행", "일단 파이썬으로만". 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초): 바른 풀이의 큰 입력 조건 전체(기준 풀이 계산 포함) config_diff 1.8·first_repeat 0.4·pair_sum 0.4·same_packages 1.2·top_ip 1.2초,
#   리스트·전체 훑기로 쓴 O(n²) 풀이는 모두 timeout 30 에 걸림(same_packages 는 패키지 종류를 30개로 늘려 묶음 수를 키운 뒤).
# 겹침: 1151 은 주어진 느린 코드를 고쳤고, 여기서는 빈 파일에서 해시 키를 직접 고른다(설정 비교, 첫 중복, 합이 맞는 쌍, 같은 묶음, 경로별 최다 IP).


b = SetBuilder(1153, '해시로 풀기: 설정 비교, 첫 중복, 합이 맞는 쌍, 같은 묶음, 경로별 최다 IP',
               '파이썬 solution 함수를 써서 해시(딕셔너리·집합)로 운영 데이터를 다룹니다. 설정 두 벌의 차이, 처음 다시 나온 거래 ID, 합이 목표 금액인 두 결제, '
               '설치 패키지가 같은 서버 묶음, 경로마다 가장 많이 부른 IP 를 구합니다.',
               'linux', '알고리즘', 131, 40, '🗂️',
               [{"title": "Python 문서: dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Python 문서: set, frozenset", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}], 1153)
b.use_case = '두 목록을 맞춰 보거나 같은 것끼리 묶는 일을, 무엇을 키로 삼을지 정해 한 번 훑기로 끝낼 수 있어요.'


fn(b, 'config_diff', '설정 두 벌 비교하기', 'old, new',
    r'''
옛 설정 `old` 와 새 설정 `new` 가 딕셔너리로 주어집니다. 바뀐 것만 골라 문자열 리스트로 반환하세요. 순서는 **키 이름순**입니다.

- 새로 생긴 키: `"+ 키=새값"`
- 없어진 키: `"- 키"`
- 값이 바뀐 키: `"~ 키: 옛값 -> 새값"`
''', r'''
0 ≤ 설정 한 벌의 키 수 ≤ 200,000
키와 값은 모두 문자열입니다
''',
    [({'db.host': '10.0.0.5', 'db.pool': '20', 'log.level': 'info'}, {'db.host': '10.0.0.6', 'db.pool': '20', 'feature.x': 'on'}),
     ({'a': '1'}, {'a': '1'})],
    ['키를 이름순으로 하나씩 봅니다.\n\n- `db.host`: 값이 다름 → `~ db.host: 10.0.0.5 -> 10.0.0.6`\n- `db.pool`: 값이 같음 → 적지 않음\n- `feature.x`: 새 설정에만 있음 → `+ feature.x=on`\n- `log.level`: 옛 설정에만 있음 → `- log.level`',
     '바뀐 것이 없으니 빈 리스트입니다.'],
    '두 딕셔너리의 키를 합친 집합(`set(old) | set(new)`)을 정렬해 하나씩 보세요. 키마다 옛 설정에 있는지, 새 설정에 있는지, 둘 다 있으면 값이 같은지를 차례로 확인하면 됩니다.',
    r'''
def solution(old, new):
    answer = []
    for k in sorted(set(old) | set(new)):
        if k not in old:
            answer.append(f'+ {k}={new[k]}')
        elif k not in new:
            answer.append(f'- {k}')
        elif old[k] != new[k]:
            answer.append(f'~ {k}: {old[k]} -> {new[k]}')
    return answer
''', r'''
키로 찾는 딕셔너리라 키마다 O(1), 전체는 정렬 O(K log K) 이다
두 목록을 줄 단위로 맞대는 diff 와 달리, 줄 순서가 바뀌어도 같은 설정이면 차이가 없다
''',
    gen=r'''
def gen(r, n):
    keys = [f'k{r.randint(0, n * 3)}.{r.choice(["timeout", "size", "url", "level"])}' for _ in range(n)]
    old = {k: str(r.randint(1, 9)) for k in keys}
    new = {}
    for k, v in old.items():
        t = r.random()
        if t < 0.1: continue
        new[k] = v if t < 0.8 else str(int(v) + 1)
    for i in range(n // 10 + 1): new[f'add{i}.x'] = 'a=b'
    o = list(old.items()); w = list(new.items()); r.shuffle(o); r.shuffle(w)
    return '--- old\n' + ''.join(f'{k}={v}\n' for k, v in o) + '--- new\n' + ''.join(f'{k}={v}\n' for k, v in w)
def cases():
    r = random.Random(11531)
    cs = ['--- old\n--- new\n', '--- old\na=1\n--- new\na=1\n', '--- old\n--- new\nurl=http://x/?a=1\n', '--- old\nb=2\na=1\n--- new\na=3\n']
    cs += [gen(r, n) for n in (5, 40, 300)]
    return cs
def big():
    return gen(random.Random(11532), 200000)
''',
    read='(dict(x.split("=",1) for x in s.split("--- new")[0].split("\\n")[1:] if x), dict(x.split("=",1) for x in s.split("--- new")[1].split("\\n")[1:] if x))', show='"\\n".join(map(str, r))',
    brute=r'''
def parse(inp):
    old, new, cur = {}, {}, None
    for x in inp.split('\n'):
        if x == '--- old': cur = old
        elif x == '--- new': cur = new
        elif x and cur is not None:
            k, v = x.split('=', 1); cur[k] = v
    return old, new
def solve(inp):
    old, new = parse(inp)
    out = []
    for k in sorted(set(old) | set(new)):
        if k not in old: out.append(f'+ {k}={new[k]}')
        elif k not in new: out.append(f'- {k}')
        elif old[k] != new[k]: out.append(f'~ {k}: {old[k]} -> {new[k]}')
    return '\n'.join(out)
''')

fn(b, 'first_repeat', '처음 다시 나온 거래 ID', 'ids',
    r'''
거래 ID 가 도착한 순서대로 `ids` 에 들어 있습니다. 같은 거래가 두 번 처리되는 사고를 찾으려고 합니다.

**두 번째로 나타난 시점이 가장 이른** 거래 ID 를 반환하세요. 두 번 나온 ID 가 없으면 빈 문자열 `""` 을 반환합니다.
''', r'''
1 ≤ `ids` 의 길이 ≤ 150,001
''',
    [(['tx-104', 'tx-388', 'tx-271', 'tx-388', 'tx-104'],),
     (['tx-1', 'tx-2', 'tx-3'],)],
    ['앞에서부터 읽으면 네 번째에서 `tx-388` 이 다시 나옵니다. `tx-104` 도 두 번 나오지만 다시 나온 때가 더 늦습니다. 답은 **tx-388** 입니다.',
     '두 번 나온 ID 가 없어 빈 문자열 **""** 입니다.'],
    '처음부터 읽으면서 본 ID 를 집합에 넣고, 넣기 전에 이미 있는지 확인하세요. 처음으로 "이미 있다"가 나온 ID 가 답입니다.',
    r'''
def solution(ids):
    seen = set()
    for x in ids:
        if x in seen:
            return x
        seen.add(x)
    return ''
''', r'''
한 번 훑으며 O(n). 리스트에 모아 두고 in 으로 찾으면 O(n²) 이라 15만 건에서 시간 한도를 넘는다
운영에서는 멱등 키(거래 ID)를 저장소의 집합·유니크 키로 확인해 같은 거래를 두 번 처리하지 않게 막는다
''',
    gen=r'''
def cases():
    r = random.Random(11533)
    cs = ['', 'a\n', 'a\nb\nc\n', 'a\nb\na\nb\n', 'a\nb\nb\na\n', 'x\nx\n']
    for n in (20, 500):
        ids = [f'tx-{i}' for i in r.sample(range(10 ** 6), n)]
        k = r.randint(n // 2, n - 1); ids.insert(k + 1, ids[r.randint(0, k)])
        cs.append('\n'.join(ids) + '\n')
    return cs
def big():
    r = random.Random(11534)
    ids = [f'tx-{i}' for i in r.sample(range(10 ** 7), 150000)]
    ids.append(ids[r.randint(0, 1000)])
    return '\n'.join(ids) + '\n'
''',
    read='([x for x in L if x],)', show='r or "none"',
    brute=r'''
def solve(inp):
    seen = set()
    for x in inp.split('\n'):
        if not x: continue
        if x in seen: return x
        seen.add(x)
    return 'none'
''')

fn(b, 'pair_sum', '합이 목표 금액인 두 결제 찾기', 'target, amounts',
    r'''
정산에서 `target` 원이 어긋났습니다. 결제 금액 목록 `amounts` 에서 **합이 `target` 인 두 결제**를 찾으려고 합니다. 결제 번호는 앞에서부터 1번, 2번, … 입니다.

두 번호를 `[i, j]` (i < j)로 반환하세요. 그런 쌍이 여럿이면 **j 가 가장 작은 것**, 그래도 여럿이면 i 가 가장 작은 것입니다. 없으면 빈 리스트를 반환합니다.
''', r'''
0 ≤ `amounts` 의 길이 ≤ 120,000
금액은 정수이고 0 이나 음수(환불)도 있습니다
''',
    [(1000, [250, 400, 600, 750, 400]),
     (10, [5, 3, 5, 5]),
     (10, [5, 3])],
    ['앞에서부터 "나와 더해 1000 이 되는 금액이 앞에 있었나"를 봅니다.\n\n- 1번 250 → 750 이 필요, 앞에 없음\n- 2번 400 → 600 이 필요, 앞에 없음\n- 3번 600 → 400 이 필요, **2번**에 있음\n\n그래서 `[2, 3]` 입니다. 1번과 4번(250 + 750)도 합이 1000 이지만 j 가 더 큽니다.',
     '3번 5 를 볼 때 앞에 5 가 1번에 있으니 `[1, 3]` 입니다. 1번과 4번, 3번과 4번도 되지만 j 가 더 큽니다.',
     '5 와 더해 10 이 되려면 5 가 하나 더 있어야 합니다. 같은 결제를 두 번 쓸 수는 없으니 빈 리스트입니다.'],
    '모든 쌍을 보면 O(n²) 입니다. 앞에서부터 보면서 "지금 금액과 짝이 될 금액(target - 지금 금액)을 앞에서 본 적이 있나"를 딕셔너리로 확인하세요. 딕셔너리에는 금액마다 **처음 나온 번호**만 남겨야 i 가 가장 작아집니다.',
    r'''
def solution(target, amounts):
    first = {}                          # 금액 -> 처음 나온 번호
    for j, a in enumerate(amounts, 1):
        if target - a in first:
            return [first[target - a], j]
        if a not in first:
            first[a] = j
    return []
''', r'''
금액 -> 처음 나온 번호 딕셔너리 하나로 한 번 훑기 O(n)
같은 금액 두 건(T 가 그 두 배)도 짝이 된다. 지금 금액을 딕셔너리에 넣기 전에 확인해야 자기 자신과 짝짓지 않는다
''',
    gen=r'''
def cases():
    r = random.Random(11535)
    cs = ['10\n', '10\n5\n', '10\n5\n5\n', '10\n1\n2\n3\n', '0\n-3\n7\n3\n', '6\n3\n1\n3\n5\n', '9\n4\n5\n4\n5\n']
    for n in (10, 300):
        xs = [r.randint(1, 1000) for _ in range(n)]
        cs.append(f'{r.randint(500, 1500)}\n' + '\n'.join(map(str, xs)) + '\n')
    return cs
def big():
    r = random.Random(11536)
    n = 120000
    xs = [r.randrange(0, 10 ** 9, 2) for _ in range(n)]
    xs[n - 5] = 7
    xs[-1] = 10 ** 9 + 1 - 7
    return f'{10 ** 9 + 1}\n' + '\n'.join(map(str, xs)) + '\n'
''',
    read='(int(t[0]), I(t[1:]))', show='" ".join(map(str, r)) or "none"',
    brute=r'''
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    t = int(ls[0]); first = {}
    for j, x in enumerate(ls[1:], 1):
        a = int(x)
        if t - a in first: return f'{first[t - a]} {j}'
        first.setdefault(a, j)
    return 'none'
''')

fn(b, 'same_packages', '설치 패키지가 같은 서버끼리 묶기', 'servers',
    r'''
서버 목록 `servers` 에는 `[서버 이름, 패키지 리스트]` 가 들어 있습니다. 패키지를 적은 순서는 서버마다 다르고, 같은 패키지를 두 번 적기도 합니다.

설치된 패키지 **종류가 똑같은** 서버끼리 묶어, 두 대 이상인 묶음만 반환하세요. 묶음 안의 서버는 이름순, 묶음끼리는 첫 서버의 이름순입니다. 패키지가 하나도 없는 서버끼리도 한 묶음입니다.
''', r'''
1 ≤ `servers` 의 길이 ≤ 150,000
서버 이름은 겹치지 않습니다
''',
    [([['web-01', ['nginx', 'curl', 'vim']], ['db-01', ['mariadb', 'vim']], ['web-02', ['vim', 'nginx', 'curl']], ['db-02', ['vim', 'mariadb']], ['web-03', ['nginx', 'curl']]],),
     ([['b', ['git', 'git']], ['a', ['git']], ['c', []]],)],
    ['순서를 빼고 종류만 봅니다.\n\n- nginx, curl, vim → `web-01`, `web-02`\n- mariadb, vim → `db-01`, `db-02`\n- nginx, curl → `web-03` 혼자라 답에 넣지 않음\n\n첫 서버 이름이 `db-01` 인 묶음이 `web-01` 보다 앞에 옵니다.',
     '`b` 는 git 을 두 번 적었을 뿐 종류는 `a` 와 같습니다. 이름순으로 `a`, `b` 입니다. `c` 는 혼자입니다.'],
    '순서와 중복을 무시한 "패키지 종류"를 딕셔너리 키로 쓰면 됩니다. 집합은 키가 될 수 없으니 `frozenset` 이나 정렬한 `tuple` 로 바꾸세요. `키 -> 서버 목록` 으로 모은 뒤 두 대 이상인 것만 정렬합니다.',
    r'''
def solution(servers):
    groups = {}
    for host, packages in servers:
        groups.setdefault(frozenset(packages), []).append(host)
    return sorted(sorted(g) for g in groups.values() if len(g) >= 2)
''', r'''
모든 서버 쌍을 비교하면 O(n²). 정규화한 값을 키로 묶으면 한 번 훑기로 끝난다
list·set 은 바뀔 수 있어 해시 키가 될 수 없다(TypeError: unhashable). frozenset·tuple 은 된다
''',
    gen=r'''
PK = ['nginx', 'redis', 'curl', 'vim', 'git', 'haproxy', 'java17', 'python3', 'node20', 'mariadb'] + [f'lib{c}' for c in 'abcdefghijklmnopqrst']
def gen(r, n, kinds):
    bases = [r.sample(PK, r.randint(1, 5)) for _ in range(kinds)]
    out = []
    for i in range(n):
        s = list(r.choice(bases)); r.shuffle(s)
        if r.random() < 0.3: s.append(s[0])
        out.append(f'h{i:05d} ' + ','.join(s))
    r.shuffle(out)
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11537)
    cs = ['', 'web1 nginx\n', 'web1 nginx,curl\nweb2 curl,nginx\n', 'a vim\nb vim,vim\nc git\n', 'a \nb \nc x\n']
    cs += [gen(r, 12, 4), gen(r, 200, 30)]
    return cs
def big():
    return gen(random.Random(11538), 150000, 30000)
''',
    read='([[x.partition(" ")[0], [p for p in x.partition(" ")[2].split(",") if p]] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        if not x.strip(): continue
        host, _, pk = x.partition(' ')
        key = frozenset(p for p in pk.split(',') if p)
        g.setdefault(key, []).append(host)
    groups = sorted(sorted(hs) for hs in g.values() if len(hs) >= 2)
    return '\n'.join(' '.join(hs) for hs in groups)
''')

fn(b, 'top_ip', '경로마다 가장 많이 부른 IP', 'logs',
    r'''
접속 로그 `logs` 에 `[IP, 경로]` 가 들어 있습니다. 경로마다 **그 경로를 가장 많이 부른 IP** 와 횟수를 찾아 `[경로, IP, 횟수]` 로 묶고, 경로 이름순으로 반환하세요. 횟수가 같으면 문자열로 앞서는 IP 를 고릅니다.
''', r'''
1 ≤ `logs` 의 길이 ≤ 200,000
''',
    [([['10.0.0.5', '/login'], ['10.0.0.7', '/login'], ['10.0.0.5', '/login'], ['10.0.0.9', '/orders'], ['10.0.0.7', '/login']],),
     ([['10.0.0.9', '/a'], ['10.0.0.10', '/a']],)],
    ['경로마다 IP 별로 셉니다.\n\n- `/login`: 10.0.0.5 가 2번, 10.0.0.7 이 2번 → 횟수가 같으니 문자열이 앞서는 **10.0.0.5**\n- `/orders`: 10.0.0.9 가 1번',
     '둘 다 1번입니다. 글자로 비교하면 `10.0.0.10` 이 `10.0.0.9` 보다 앞이라 `/a` 의 답은 **10.0.0.10** 입니다.'],
    '`경로 -> (IP -> 횟수)` 처럼 딕셔너리 안에 딕셔너리(또는 `Counter`)를 두고 한 번 훑으며 세세요. 경로마다 `min(..., key=lambda t: (-횟수, IP))` 로 고르면 동점 규칙까지 한 번에 맞습니다.',
    r'''
from collections import Counter, defaultdict

def solution(logs):
    count = defaultdict(Counter)        # 경로 -> (IP -> 횟수)
    for ip, path in logs:
        count[path][ip] += 1
    answer = []
    for path in sorted(count):
        ip, k = min(count[path].items(), key=lambda x: (-x[1], x[0]))
        answer.append([path, ip, k])
    return answer
''', r'''
한 번 훑어 세기 O(n). 경로마다 로그 전체를 다시 훑으면 O(경로 수 × n) 이다
most_common(1) 은 동점일 때 먼저 센 것을 돌려줘 규칙(IP 문자열 순)과 다를 수 있다. 동점 규칙은 정렬 키로 직접 정한다
''',
    gen=r'''
def gen(r, n, paths, ips):
    return ''.join(f'10.0.{r.randint(0, 3)}.{r.randint(1, ips)} /api/{r.randint(1, paths)}\n' for _ in range(n))
def cases():
    r = random.Random(11539)
    cs = ['', '10.0.0.1 /a\n', '10.0.0.2 /a\n10.0.0.1 /a\n', '10.0.0.9 /a\n10.0.0.10 /a\n10.0.0.9 /b\n10.0.0.10 /a\n']
    cs += [gen(r, 30, 3, 5), gen(r, 600, 20, 30)]
    return cs
def big():
    return gen(random.Random(11530), 200000, 20000, 250)
''',
    read='([x.split() for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
from collections import Counter
def solve(inp):
    c = {}
    for x in inp.split('\n'):
        if not x.strip(): continue
        ip, path = x.split()
        c.setdefault(path, Counter())[ip] += 1
    out = []
    for path in sorted(c):
        ip, k = min(c[path].items(), key=lambda t: (-t[1], t[0]))
        out.append(f'{path} {ip} {k}')
    return '\n'.join(out)
''')

b.choice('무엇을 키로 쓸까',
         '서버 3만 대의 `/etc/hosts` 내용(줄 순서는 서버마다 다를 수 있음)을 모아, 내용이 같은 서버끼리 묶으려고 합니다. 딕셔너리 키로 가장 알맞은 것은 무엇일까요?',
         '줄 순서가 달라도 같은 묶음이어야 하고, 키는 해시할 수 있어야 합니다.',
         ['정렬한 줄들의 tuple', '줄들의 list', '첫 줄 문자열', '파일 크기(바이트)'], 0,
         '정렬한 tuple 은 줄 순서와 상관없이 같은 내용이면 같은 키가 되고 해시할 수 있습니다. list 는 해시할 수 없어 키가 못 되고(TypeError), '
         '첫 줄이나 파일 크기는 내용이 달라도 같을 수 있어 다른 서버가 한 묶음에 섞입니다. 내용이 크면 정렬한 내용의 sha256 을 키로 써도 됩니다.')

b.fill('없는 키를 0 으로 시작하기',
       '딕셔너리로 개수를 셉니다. 처음 보는 키에서 `KeyError` 가 나지 않게 빈칸을 고르세요.',
       '키가 없을 때 돌려줄 기본값을 함께 줄 수 있는 메서드입니다.',
       'count[ip] = count.{0}(ip, 0) + 1',
       ['get', 'pop', 'keys', 'update'], [0],
       '`get(키, 기본값)` 은 키가 없으면 기본값을 돌려줍니다. `pop` 은 키를 지우고, `keys` 는 키 목록, `update` 는 다른 딕셔너리를 합칩니다. '
       '`collections.Counter` 나 `defaultdict(int)` 를 쓰면 `count[ip] += 1` 만으로 됩니다.')

if __name__ == '__main__':
    preview(b)
