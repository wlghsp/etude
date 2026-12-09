import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1153: 알고리즘 단원 131(해시와 집합) 코드 실습 — 1152(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "알고리즘 분야 작업 시작하자" → 계획안 "진행", "일단 파이썬으로만". 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(입력을 읽는 뼈대만 준다), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초): 바른 풀이의 큰 입력 조건 전체(기준 풀이 계산 포함) config_diff 1.8·first_repeat 0.4·pair_sum 0.4·same_packages 1.2·top_ip 1.2초,
#   리스트·전체 훑기로 쓴 O(n²) 풀이는 모두 timeout 30 에 걸림(same_packages 는 패키지 종류를 30개로 늘려 묶음 수를 키운 뒤).
# 겹침: 1151 은 주어진 느린 코드를 고쳤고, 여기서는 빈 파일에서 해시 키를 직접 고른다(설정 비교, 첫 중복, 합이 맞는 쌍, 같은 묶음, 경로별 최다 IP).

DIFF = Lab('config_diff', r'''
import random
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
''', '--- old\ndb.host=10.0.0.5\ndb.pool=20\nlog.level=info\ncache.ttl=60\n--- new\ndb.host=10.0.0.6\ndb.pool=20\ncache.ttl=60\nfeature.x=on\n',
    big_limit=3)

FIRST = Lab('first_repeat', r'''
import random
def solve(inp):
    seen = set()
    for x in inp.split('\n'):
        if not x: continue
        if x in seen: return x
        seen.add(x)
    return 'none'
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
''', 'tx-104\ntx-388\ntx-271\ntx-388\ntx-104\n', big_limit=3)

PAIR = Lab('pair_sum', r'''
import random
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    t = int(ls[0]); first = {}
    for j, x in enumerate(ls[1:], 1):
        a = int(x)
        if t - a in first: return f'{first[t - a]} {j}'
        first.setdefault(a, j)
    return 'none'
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
''', '1000\n250\n400\n600\n750\n400\n', big_limit=3)

GROUP = Lab('same_packages', r'''
import random
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        if not x.strip(): continue
        host, _, pk = x.partition(' ')
        key = frozenset(p for p in pk.split(',') if p)
        g.setdefault(key, []).append(host)
    groups = sorted(sorted(hs) for hs in g.values() if len(hs) >= 2)
    return '\n'.join(' '.join(hs) for hs in groups)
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
''', 'web-01 nginx,curl,vim\ndb-01 mariadb,vim\nweb-02 vim,nginx,curl\ncache-01 redis\ndb-02 vim,mariadb\nweb-03 nginx,curl\n',
    big_limit=3)

TOP = Lab('top_ip', r'''
import random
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
def gen(r, n, paths, ips):
    return ''.join(f'10.0.{r.randint(0, 3)}.{r.randint(1, ips)} /api/{r.randint(1, paths)}\n' for _ in range(n))
def cases():
    r = random.Random(11539)
    cs = ['', '10.0.0.1 /a\n', '10.0.0.2 /a\n10.0.0.1 /a\n', '10.0.0.9 /a\n10.0.0.10 /a\n10.0.0.9 /b\n10.0.0.10 /a\n']
    cs += [gen(r, 30, 3, 5), gen(r, 600, 20, 30)]
    return cs
def big():
    return gen(random.Random(11530), 200000, 20000, 250)
''', '10.0.0.5 /login\n10.0.0.7 /login\n10.0.0.5 /login\n10.0.0.9 /orders\n10.0.0.7 /orders\n10.0.0.7 /login\n10.0.0.9 /orders\n',
    big_limit=3)

b = SetBuilder(1153, '해시로 풀기: 설정 비교, 첫 중복, 합이 맞는 쌍, 같은 묶음, 경로별 최다 IP',
               '빈 python3 파일에서 시작해 해시(딕셔너리·집합)로 운영 데이터를 다룹니다. 설정 두 벌의 차이, 처음 다시 나온 거래 ID, 합이 목표 금액인 두 결제, '
               '설치 패키지가 같은 서버 묶음, 경로마다 가장 많이 부른 IP 를 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 131, 40, '🗂️',
               [{"title": "Python 문서: dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Python 문서: set, frozenset", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}], 1153)
b.use_case = '두 목록을 맞춰 보거나 같은 것끼리 묶는 일을, 무엇을 키로 삼을지 정해 한 번 훑기로 끝낼 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(DIFF, '설정 두 벌 비교하기',
    '`config_diff.py` 는 `--- old` 줄 뒤에 옛 설정, `--- new` 줄 뒤에 새 설정을 `키=값` 으로 한 줄씩 받습니다(키는 한 벌 안에서 겹치지 않고, 값에 `=` 가 들어갈 수 있습니다). '
    '**키 이름순으로** 바뀐 것만 출력하세요.\n\n'
    '- 새로 생긴 키: `+ 키=새값`\n- 없어진 키: `- 키`\n- 값이 바뀐 키: `~ 키: 옛값 -> 새값`\n\n'
    '예시 입력의 답은 아래와 같습니다.\n\n```\n~ db.host: 10.0.0.5 -> 10.0.0.6\n+ feature.x=on\n- log.level\n```',
    '옛 설정과 새 설정을 각각 딕셔너리로 만들고, 두 딕셔너리의 키를 합친 집합(`set(old) | set(new)`)을 정렬해 하나씩 보세요. '
    '`=` 가 값에 들어갈 수 있으니 `split("=", 1)` 로 처음 한 번만 나눕니다.',
    "cat > /root/algo/config_diff.py <<'EOF'\nimport sys\n\nold, new, cur = {}, {}, None\nfor line in sys.stdin.read().split('\\n'):\n    if line == '--- old':\n        cur = old\n    elif line == '--- new':\n        cur = new\n    elif line and cur is not None:\n        k, v = line.split('=', 1)\n        cur[k] = v\nfor k in sorted(set(old) | set(new)):\n    if k not in old:\n        print(f'+ {k}={new[k]}')\n    elif k not in new:\n        print(f'- {k}')\n    elif old[k] != new[k]:\n        print(f'~ {k}: {old[k]} -> {new[k]}')\nEOF\n"
    "python3 /root/algo/config_diff.py < /root/algo/config_diff_example.txt\n\n"
    "# 키로 찾는 딕셔너리라 키마다 O(1), 전체는 정렬 O(K log K) 이다\n"
    "# 두 목록을 줄 단위로 맞대는 diff 와 달리, 줄 순서가 바뀌어도 같은 설정이면 차이가 없다")

lab(FIRST, '처음 다시 나온 거래 ID',
    '`first_repeat.py` 는 거래 ID 를 도착 순서대로 한 줄에 하나씩 받습니다. 같은 거래가 두 번 처리되는 사고를 찾으려고 합니다. '
    '**두 번째로 나타난 시점이 가장 이른** 거래 ID 를 출력하세요. 다시 나온 ID 가 없으면 `none` 을 출력합니다.\n\n'
    '예: `a b c b a` 면 `b` (b 의 두 번째가 a 의 두 번째보다 먼저 옵니다).',
    '처음부터 읽으면서 본 ID 를 집합에 넣고, 넣기 전에 이미 있는지 확인하세요. 처음으로 "이미 있다"가 나온 ID 가 답입니다. 끝까지 없으면 `none`.',
    "cat > /root/algo/first_repeat.py <<'EOF'\nimport sys\n\nseen = set()\nanswer = 'none'\nfor x in sys.stdin.read().split('\\n'):\n    if not x:\n        continue\n    if x in seen:\n        answer = x\n        break\n    seen.add(x)\nprint(answer)\nEOF\n"
    "python3 /root/algo/first_repeat.py < /root/algo/first_repeat_example.txt\n\n"
    "# 한 번 훑으며 O(n). 리스트에 모아 두고 in 으로 찾으면 O(n²) 이라 15만 건에서 시간 한도를 넘는다\n"
    "# 운영에서는 멱등 키(거래 ID)를 저장소의 집합·유니크 키로 확인해 같은 거래를 두 번 처리하지 않게 막는다")

lab(PAIR, '합이 목표 금액인 두 결제 찾기',
    '`pair_sum.py` 의 입력 첫 줄은 목표 금액 T, 다음 줄부터 결제 금액이 한 줄에 하나씩 옵니다(위에서부터 1번, 2번, ...). '
    '정산 차액 T 와 맞는 두 건을 찾으려고 합니다. 서로 다른 두 건 i < j 로 **금액 합이 T** 인 쌍 중에서 **j 가 가장 작은** 쌍을, 그런 쌍이 여럿이면 그중 **i 가 가장 작은** 쌍을 `i j` 로 출력하세요. 없으면 `none`.\n\n'
    '예시 입력의 답은 `2 3` 입니다(400 + 600). 4번 750 은 1번 250 과도 맞지만 j 가 더 큽니다.',
    '모든 쌍을 보면 O(n²) 입니다. 위에서부터 읽으면서 "지금 금액과 짝이 될 금액(T - 지금 금액)을 앞에서 본 적이 있나"를 딕셔너리로 확인하세요. '
    '딕셔너리에는 금액마다 **처음 나온 번호**만 남겨야 i 가 가장 작아집니다.',
    "cat > /root/algo/pair_sum.py <<'EOF'\nimport sys\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nt = int(lines[0])\nfirst = {}\nanswer = 'none'\nfor j, x in enumerate(lines[1:], 1):\n    a = int(x)\n    if t - a in first:\n        answer = f'{first[t - a]} {j}'\n        break\n    if a not in first:\n        first[a] = j\nprint(answer)\nEOF\n"
    "python3 /root/algo/pair_sum.py < /root/algo/pair_sum_example.txt\n\n"
    "# 금액 -> 처음 나온 번호 딕셔너리 하나로 한 번 훑기 O(n)\n"
    "# 같은 금액 두 건(T 가 그 두 배)도 짝이 된다. 지금 금액을 딕셔너리에 넣기 전에 확인해야 자기 자신과 짝짓지 않는다")

lab(GROUP, '설치 패키지가 같은 서버끼리 묶기',
    '`same_packages.py` 는 `서버이름 패키지1,패키지2,...` 를 한 줄에 하나씩 받습니다. 패키지 순서는 서버마다 다르고 같은 패키지가 두 번 적힌 줄도 있습니다. 패키지가 하나도 없는 서버는 `서버이름 ` 처럼 공백 뒤가 비어 있습니다(이런 서버끼리도 같은 묶음입니다). '
    '패키지 **종류가 똑같은** 서버가 두 대 이상인 묶음만, 묶음마다 서버 이름을 이름순으로 공백으로 이어 한 줄에 출력하세요. 줄 순서는 각 줄의 첫 서버 이름순입니다.\n\n'
    '예시 입력의 답:\n\n```\ndb-01 db-02\nweb-01 web-02\n```',
    '순서와 중복을 무시한 "패키지 종류"를 딕셔너리 키로 쓰면 됩니다. 집합은 키가 될 수 없으니 `frozenset` 이나 정렬한 `tuple` 로 바꾸세요. '
    '`키 -> 서버 목록` 으로 모은 뒤 두 대 이상인 것만 정렬해 출력합니다.',
    "cat > /root/algo/same_packages.py <<'EOF'\nimport sys\n\ngroups = {}\nfor line in sys.stdin.read().split('\\n'):\n    if not line.strip():\n        continue\n    host, _, pkgs = line.partition(' ')\n    key = frozenset(p for p in pkgs.split(',') if p)\n    groups.setdefault(key, []).append(host)\nfor hosts in sorted(sorted(h) for h in groups.values() if len(h) >= 2):\n    print(' '.join(hosts))\nEOF\n"
    "python3 /root/algo/same_packages.py < /root/algo/same_packages_example.txt\n\n"
    "# 모든 서버 쌍을 비교하면 O(n²). 정규화한 값을 키로 묶으면 한 번 훑기로 끝난다\n"
    "# list·set 은 바뀔 수 있어 해시 키가 될 수 없다(TypeError: unhashable). frozenset·tuple 은 된다")

lab(TOP, '경로마다 가장 많이 부른 IP',
    '`top_ip.py` 는 접속 로그에서 뽑은 `IP 경로` 를 한 줄에 하나씩 받습니다. **경로 이름순으로**, 경로마다 그 경로를 가장 많이 부른 IP 와 횟수를 `경로 IP 횟수` 로 출력하세요. '
    '횟수가 같으면 IP **문자열**이 앞서는 것을 고릅니다.\n\n'
    '예시 입력의 답:\n\n```\n/login 10.0.0.5 2\n/orders 10.0.0.9 2\n```\n\n'
    '`/login` 은 10.0.0.5 와 10.0.0.7 이 2번씩이라 문자열이 앞서는 10.0.0.5 입니다.',
    '`경로 -> (IP -> 횟수)` 처럼 딕셔너리 안에 딕셔너리(또는 `Counter`)를 두고 한 번 훑으며 세세요. 경로마다 `min(..., key=lambda t: (-횟수, IP))` 로 고르면 동점 규칙까지 한 번에 맞습니다.',
    "cat > /root/algo/top_ip.py <<'EOF'\nimport sys\nfrom collections import Counter, defaultdict\n\ncount = defaultdict(Counter)\nfor line in sys.stdin.read().split('\\n'):\n    if not line.strip():\n        continue\n    ip, path = line.split()\n    count[path][ip] += 1\nfor path in sorted(count):\n    ip, k = min(count[path].items(), key=lambda t: (-t[1], t[0]))\n    print(path, ip, k)\nEOF\n"
    "python3 /root/algo/top_ip.py < /root/algo/top_ip_example.txt\n\n"
    "# 한 번 훑어 세기 O(n). 경로마다 로그 전체를 다시 훑으면 O(경로 수 × n) 이다\n"
    "# most_common(1) 은 동점일 때 먼저 센 것을 돌려줘 규칙(IP 문자열 순)과 다를 수 있다. 동점 규칙은 정렬 키로 직접 정한다")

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
