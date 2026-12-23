import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1175: 알고리즘 단원 131(해시와 집합) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md,
#   심화 표시 docs/specs/spec_advanced_sets.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1152 는 집합 대조·세기·묶기 퀴즈, 1153 은 설정 비교·첫 중복·합이 맞는 쌍·같은 묶음·경로별 최다 IP, 1169 는 LRU·요청 응답 짝·합이 K 인 구간·중복 없는 최장 구간.
#   여기서는 한 단계 깊게: 해시로 서버에 나누기(hash % N 과 일관된 해싱의 옮겨지는 키 수, 파이썬 hash() 의 실행마다 다른 값),
#   두 단계 조인(사용자 → 팀 → 부서 합계), 고정 길이 윈도의 고유 수(개수 사전에서 0 이 되면 지우기)를 다룬다.
#   1169 longest_unique 는 "중복이 없는 가장 긴 구간"(가변 윈도), 여기 recent_unique 는 "최근 N 개 안의 고유 수"(고정 윈도, 매 줄 출력)다.
#   "정규화한 키로 묶기"는 1153 same_packages 와 겹쳐 넣지 않았다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.28초, 키마다 정렬된 점을 앞에서부터 훑는 풀이는 21.9초(12만 키 × 서버 20→21 × V 400, 답 114354 / 6028)


b = SetBuilder(1175, '해시 심화: 서버에 키 나누기와 일관된 해싱, 두 단계 조인, 최근 N 개의 고유 수',
               '해시를 "빨리 찾기" 너머로 써 봅니다. 해시 값으로 키를 서버에 나눌 때 서버를 한 대 늘리면 얼마나 옮겨지는지, 파이썬 hash() 를 저장용 분배에 쓰면 안 되는 이유, 일관된 해싱의 원리를 묻고, '
               '파이썬 solution 함수를 써서 나머지 방식과 링 방식에서 옮겨지는 키 수, 사용자 → 팀 → 부서로 두 번 찾아 합계 내기, 최근 N 개 요청의 고유 클라이언트 수를 구합니다.',
               'linux', '알고리즘', 131, 47, '💍',
               [{"title": "Python 문서: hashlib", "url": "https://docs.python.org/3/library/hashlib.html"},
                {"title": "Python 문서: object.__hash__ (PYTHONHASHSEED)", "url": "https://docs.python.org/3/reference/datamodel.html#object.__hash__"}], 1175)
b.use_case = '캐시 서버를 늘리거나 줄일 때 얼마나 많은 키가 옮겨질지 미리 셈하고, 여러 표를 이어 붙인 집계와 최근 구간의 고유 수를 큰 데이터에서도 바로 낼 수 있어요.'
b.advanced = True

b.choice('캐시 서버를 한 대 늘리면',
         '캐시 키를 `h(key) % N` 으로 서버 N 대에 나눕니다(`h` 는 고르게 퍼지는 해시). 서버를 10대에서 **11대**로 늘리면 키의 대략 몇 %가 다른 서버로 옮겨질까요?',
         '어떤 키가 그대로 남으려면 `h % 10` 과 `h % 11` 이 같아야 합니다.',
         ['약 91%', '약 9%', '0%, 기존 키는 그대로 남는다', '약 50%'], 0,
         '`h % 10 == h % 11` 인 것은 `h % 110` 이 0~9 일 때뿐이라 110 개 중 10 개, 약 9% 만 남고 **약 91%** 가 옮겨집니다. 캐시라면 거의 전부 다시 채워야 해서 DB 로 요청이 몰립니다. '
         '"약 9%" 는 일관된 해싱(링)에서 옮겨지는 비율(새 서버가 맡게 되는 몫 1/11)입니다. 나머지 방식은 N 이 바뀌면 거의 모든 키의 자리가 바뀝니다.')

b.choice('재시작하니 다른 샤드에서 찾는다',
         '파이썬 서비스가 `hash(user_id) % 8` 로 샤드를 골라 사용자 파일을 저장했습니다. 서비스를 재시작하자 같은 사용자를 **다른 샤드**에서 찾아 "없음" 이 납니다. user_id 는 문자열입니다. 원인은 무엇일까요?',
         '같은 문자열의 `hash()` 를 터미널 두 개에서 각각 찍어 보세요.',
         ['문자열 hash() 가 프로세스마다 달라진다', '음수 해시에 % 8 을 하면 결과가 음수가 된다', '사전에 넣은 순서가 재시작 때 바뀌었다', 'hash() 는 긴 문자열의 앞 8글자만 본다'], 0,
         '파이썬은 해시 충돌 공격을 막으려고 str·bytes 의 `hash()` 에 프로세스마다 무작위 값(PYTHONHASHSEED)을 섞습니다. 한 프로세스 안에서는 같지만 재시작하면 달라집니다. '
         '저장·분배처럼 실행을 넘어 같아야 하는 곳에는 `hashlib.md5(...)`, `zlib.crc32(...)` 처럼 고정된 해시를 씁니다. 파이썬의 `%` 는 나누는 수가 양수면 늘 0 이상을 돌려주고, '
         '사전 순서는 넣은 순서로 정해지며, `hash()` 는 문자열 전체를 봅니다.')

b.fill('창 밖으로 나간 값 지우기',
       '최근 N 개 안의 고유 값 수를 셉니다. 창에서 빠진 값의 개수를 1 줄였더니 0 이 되었습니다. `len(cnt)` 가 고유 수가 되도록 빈칸을 고르세요.',
       '개수가 0 인 키가 사전에 남아 있으면 `len` 에 잡힙니다.',
       'cnt[out] -= 1\nif cnt[out] == 0:\n    {0} cnt[out]\nunique = len(cnt)',
       ['del', 'not', 'return', 'pass'], [0],
       '`del cnt[out]` 으로 키를 지워야 `len(cnt)` 가 "개수가 1 이상인 키 수" = 고유 수가 됩니다. 0 인 키를 남겨 두면 한 번이라도 나왔던 값까지 모두 세어 고유 수가 계속 커집니다. '
       '`not cnt[out]` 은 값을 계산만 하고 버리고, `return` 은 함수를 끝내며, `pass` 는 아무것도 하지 않습니다. `Counter` 도 0 이 되어도 키를 지우지 않으니 같은 처리가 필요합니다.')

b.order('일관된 해싱으로 키의 서버 찾기',
        '서버 이름과 키를 같은 해시 함수로 0~2³²-1 의 원(링) 위에 놓고, 키에서 시계 방향으로 처음 만나는 서버가 키를 맡습니다. 키 하나의 서버를 찾는 순서대로 놓으세요.',
        '링을 만들고(놓기, 정렬), 키를 찾고, 끝을 넘는 경우를 처리합니다.',
        ['키의 해시값을 구해, 그 값 이상인 첫 서버 위치를 `bisect` 로 찾는다', '링 위 서버 해시값들을 정렬한다', '찾은 위치가 목록 끝을 넘으면 맨 앞 서버를 쓴다', '서버(가상 노드 포함)마다 해시값을 구해 링에 놓는다'],
        [3, 1, 0, 2],
        '서버마다 해시값을 구해 놓고 → 정렬해 두면 → 키마다 `bisect` 로 O(log 점 수) 에 다음 서버를 찾고 → 링 끝을 넘으면 맨 앞으로 돌아갑니다(원이라서). '
        '서버를 한 대 넣으면 그 서버의 점 바로 앞 구간의 키만 옮겨져 약 1/N 만 움직입니다. 서버마다 점을 여러 개(가상 노드) 두면 맡는 몫이 고르게 됩니다.')


fn(b, 'ring_moves', '서버를 늘릴 때 옮겨지는 키 수', 'v, before, after, keys',
    r'''
캐시 서버를 늘리면 키를 맡는 서버가 바뀝니다. 서버를 정하는 두 방식을 비교하려고 합니다. 해시 함수 `h` 는 편집기에 있습니다.

- **나머지 방식**: 이름순으로 놓은 서버 가운데 `h(키) % 서버 수` 번째(0부터) 서버가 맡습니다.
- **링 방식**: 서버마다 점을 `v` 개씩 찍습니다. 점의 위치는 `h("서버이름#0")` 부터 `h("서버이름#(v-1)")` 까지입니다. 키는 `h(키)` 이상인 점 가운데 가장 가까운 점의 서버가 맡고, 그런 점이 없으면 가장 작은 점으로 돌아갑니다.

서버가 `before` 에서 `after` 로 바뀔 때 맡는 서버가 **달라지는 키의 수**를 `[나머지 방식, 링 방식]` 으로 반환하세요.
''', r'''
1 ≤ `v` ≤ 400
1 ≤ `before`, `after` 의 길이 ≤ 21
0 ≤ `keys` 의 길이 ≤ 120,000
''',
    [(3, ['cache-a', 'cache-b', 'cache-c'], ['cache-a', 'cache-b', 'cache-c', 'cache-d'], ['user:1', 'user:2', 'user:3', 'user:4', 'user:5', 'sess:10', 'sess:11', 'sess:12', 'cart:7', 'cart:8']),
     (2, ['a', 'b'], ['b', 'a'], ['x', 'y'])],
    ['나머지 방식은 나누는 수가 3 에서 4 로 바뀌어 키 10개 중 9개의 서버가 달라집니다. 링 방식은 새 서버 cache-d 의 점 바로 앞에 있던 3개만 옮겨 갑니다. 그래서 `[9, 3]` 입니다.',
     '적은 순서만 다르고 서버는 같습니다. 이름순으로 놓으면 똑같아 0, 0 입니다.'],
    '링은 `(점의 위치, 서버)` 를 한 번 정렬해 두고, 키마다 `bisect_left(위치 목록, h(키))` 를 `% 점 수` 로 감싸면 끝을 넘는 경우까지 처리됩니다. 키마다 점을 모두 훑으면 12만 키 × 수천 점입니다.',
    r'''
import hashlib
from bisect import bisect_left

def h(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)

#< 두 방식에서 서버가 달라지는 키를 세세요 | def solution(v, before, after, keys):
def ring(servers, v):                   # 점의 위치 목록과 그 점의 서버 목록
    points = sorted((h(f'{s}#{i}'), s) for s in servers for i in range(v))
    return [p for p, _ in points], [s for _, s in points]

def owner(x, r):
    return r[1][bisect_left(r[0], x) % len(r[1])]

def solution(v, before, after, keys):
    before, after = sorted(before), sorted(after)
    old, new = ring(before, v), ring(after, v)
    mod = moved = 0
    for k in keys:
        x = h(k)
        mod += before[x % len(before)] != after[x % len(after)]
        moved += owner(x, old) != owner(x, new)
#>
    return [mod, moved]
''', r'''
링 만들기 O(서버·V log) 한 번 + 키마다 O(log 점 수). 나머지 방식은 서버 수가 바뀌면 거의 모든 키가, 링 방식은 약 1/N 만 옮겨진다
파이썬 hash() 는 실행마다 값이 달라 분배에 쓰지 않는다. 실제 구현(memcached 클라이언트의 ketama 등)도 MD5 같은 고정 해시를 쓴다
''',
    gen=r'''
import random, hashlib, bisect
def gen(r, v, n, add, nk):
    names = [f'cache-{i:02d}' for i in r.sample(range(100), n + 1)]
    before = names[:n]; after = names[:n + 1] if add else names[:n - 1]
    r.shuffle(before); r.shuffle(after)
    keys = [f'{r.choice(["user", "sess", "cart", "item"])}:{r.randint(0, 10 ** 7)}' for _ in range(nk)]
    return f'{v}\nbefore: ' + ' '.join(before) + '\nafter: ' + ' '.join(after) + '\n' + ''.join(k + '\n' for k in keys)
def cases():
    r = random.Random(11751)
    cs = ['1\nbefore: a\nafter: a b\n', '1\nbefore: a\nafter: a b\nk1\n', '3\nbefore: a b\nafter: b a\nx\ny\nz\n', '1\nbefore: a b c\nafter: a c\n' + ''.join(f'k{i}\n' for i in range(50)),
          '2\nbefore: s1\nafter: s2\nk\nk\nk\n']
    cs += [gen(r, 5, 4, True, 200), gen(r, 20, 8, False, 3000), gen(r, 50, 12, True, 5000)]
    return cs
def big():
    return gen(random.Random(11752), 400, 20, True, 120000)
''',
    read='(int(L[0]), L[1].split(":", 1)[1].split(), L[2].split(":", 1)[1].split(), [x.strip() for x in L[3:] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, hashlib, bisect
def h(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
def ring(servers, v):
    pts = sorted((h(f'{s}#{i}'), s) for s in servers for i in range(v))
    return [p[0] for p in pts], [p[1] for p in pts]
def owner(kh, r):
    hs, ss = r
    return ss[bisect.bisect_left(hs, kh) % len(ss)]
def solve(inp):
    ls = inp.split('\n')
    v = int(ls[0])
    before = sorted(ls[1].split(':', 1)[1].split()); after = sorted(ls[2].split(':', 1)[1].split())
    rb, ra = ring(before, v), ring(after, v)
    mod = rng = 0
    for k in ls[3:]:
        k = k.strip()
        if not k: continue
        kh = h(k)
        if before[kh % len(before)] != after[kh % len(after)]: mod += 1
        if owner(kh, rb) != owner(kh, ra): rng += 1
    return f'{mod}\n{rng}'
''')

fn(b, 'dept_cost', '사용량을 팀을 거쳐 부서별로 합치기', 'teams, depts, usage',
    r'''
클라우드 사용료를 부서별로 나누려고 합니다.

- `teams`: 사용자 → 팀 딕셔너리
- `depts`: 팀 → 부서 딕셔너리
- `usage`: 사용 기록 `[사용자, 금액]` 목록

기록마다 사용자의 팀을 찾고, 그 팀의 부서를 찾아 **부서별 금액 합**을 구하세요. 사용자의 팀이나 팀의 부서를 찾을 수 없으면 `"unassigned"` 로 모읍니다. 결과는 `[부서, 합계]` 로 묶어 합계가 큰 순서(같으면 부서 이름순)로 반환합니다.
''', r'''
사용자 수 ≤ 100,000
0 ≤ `usage` 의 길이 ≤ 300,000
''',
    [({'kim': 't-db', 'lee': 't-web', 'park': 't-db', 'choi': 't-ml'}, {'t-db': 'platform', 't-web': 'product'}, [['kim', 120], ['lee', 300], ['park', 80], ['choi', 50], ['jung', 40]]),
     ({'a': 't'}, {'t': 'd'}, [['a', 1], ['a', 2]])],
    ['- kim 120, park 80 → 팀 t-db → platform 200\n- lee 300 → 팀 t-web → product 300\n- choi 50 은 팀 t-ml 의 부서가 없고, jung 40 은 팀이 없음 → unassigned 90\n\n큰 것부터 product, platform, unassigned 입니다.',
     'a 의 기록 1 과 2 를 더해 d 가 3 입니다.'],
    '두 구역을 각각 사전(`사용자 → 팀`, `팀 → 부서`)으로 만들어 두면 사용 줄마다 두 번 찾기가 O(1) 입니다. 없을 때는 `get` 으로 기본값을 주세요. 사용 줄마다 사용자 목록과 팀 목록을 처음부터 훑으면 30만 줄 × 10만 명입니다.',
    r'''
from collections import defaultdict

def solution(teams, depts, usage):
    total = defaultdict(int)
    for user, cost in usage:
        total[depts.get(teams.get(user), 'unassigned')] += cost
    return sorted(([d, c] for d, c in total.items()), key=lambda x: (-x[1], x[0]))
''', r'''
표 두 개를 사전으로 바꿔 두면 조인이 줄마다 O(1). 전체 O(사용자 + 팀 + 사용 줄)
team.get 이 None 을 돌려주면 dept.get(None, 'unassigned') 로 이어져 한 줄로 두 단계의 '없음'을 함께 처리한다. SQL 의 LEFT JOIN 두 번과 같다
''',
    gen=r'''
def gen(r, nu, nt, nd, n, miss=0.03):
    users = [f'u{i:06d}' for i in r.sample(range(10 ** 6), nu)]
    teams = [f'team-{i:04d}' for i in r.sample(range(10000), nt)]
    depts = [f'dept-{c}{i}' for c, i in zip(r.choices('abcdefgh', k=nd), r.sample(range(100), nd))]
    um = {u: r.choice(teams) for u in users}
    tm = {t: r.choice(depts) for t in teams if r.random() > miss}
    us = [f'{u} {t}' for u, t in um.items() if r.random() > miss]
    use = [f'{r.choice(users) if r.random() > miss else "ghost" + str(r.randint(0, 99))} {r.randint(1, 5000)}' for _ in range(n)]
    r.shuffle(us)
    return '--- users\n' + ''.join(x + '\n' for x in us) + '--- teams\n' + ''.join(f'{t} {d}\n' for t, d in tm.items()) + '--- usage\n' + ''.join(x + '\n' for x in use)
def cases():
    r = random.Random(11753)
    cs = ['--- users\n--- teams\n--- usage\n', '--- users\nkim infra\n--- teams\ninfra platform\n--- usage\n',
          '--- users\nkim infra\n--- teams\ninfra platform\n--- usage\nkim 10\nlee 5\n',
          '--- users\na t1\nb t2\nc t3\n--- teams\nt1 x\nt2 y\n--- usage\na 5\nb 5\nc 7\na 2\n',
          '--- users\na t1\nb t2\n--- teams\nt1 zeta\nt2 alpha\n--- usage\na 3\nb 3\n']
    cs += [gen(r, 30, 6, 3, 80, 0.15), gen(r, 3000, 200, 15, 5000)]
    return cs
def big():
    return gen(random.Random(11754), 100000, 3000, 40, 300000)
''',
    read='(lambda P: (dict(x.split() for x in P[0]), dict(x.split() for x in P[1]), [[x.split()[0], int(x.split()[1])] for x in P[2]]))([[y for y in p.split("\\n")[1:] if len(y.split()) == 2] for p in s.split("--- ")[1:]]) if s.count("--- ") == 3 else None', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    team, dept, cur = {}, {}, None
    tot = {}
    for x in inp.split('\n'):
        if x.startswith('--- '): cur = x[4:].strip(); continue
        p = x.split()
        if len(p) != 2: continue
        if cur == 'users': team[p[0]] = p[1]
        elif cur == 'teams': dept[p[0]] = p[1]
        elif cur == 'usage':
            d = dept.get(team.get(p[0]), 'unassigned')
            tot[d] = tot.get(d, 0) + int(p[1])
    return '\n'.join(f'{d} {c}' for d, c in sorted(tot.items(), key=lambda t: (-t[1], t[0])))
''')

fn(b, 'recent_unique', '최근 N 개 요청의 고유 클라이언트 수', 'n, clients',
    r'''
요청을 보낸 클라이언트가 `clients` 에 차례로 들어 있습니다. 요청이 하나 들어올 때마다 **최근 `n` 개 요청** 안에 서로 다른 클라이언트가 몇인지 구해 차례로 반환하세요. 아직 `n` 개가 안 되면 지금까지 들어온 전부를 봅니다.
''', r'''
1 ≤ `n` ≤ 50,000
0 ≤ `clients` 의 길이 ≤ 200,000
''',
    [(3, ['kim', 'lee', 'kim', 'park', 'park', 'choi']),
     (1, ['a', 'a'])],
    ['최근 3개를 봅니다.\n\n- kim → 1\n- kim, lee → 2\n- kim, lee, kim → 2\n- lee, kim, park → 3\n- kim, park, park → 2\n- park, park, choi → 2',
     '늘 방금 온 하나만 보니 1, 1 입니다.'],
    '줄마다 최근 N 개로 집합을 새로 만들면 20만 줄 × 5만입니다. 창을 한 칸씩 밀며 들어온 값의 개수를 1 늘리고, 나간 값의 개수를 1 줄이세요. 개수가 0 이 된 키를 사전에서 지우면 사전 크기가 곧 고유 수입니다. 나갈 값은 큐(`deque`)나 인덱스로 압니다.',
    r'''
def solution(n, clients):
    count, answer = {}, []              # count: 최근 n 개 안의 클라이언트별 요청 수
    for i, x in enumerate(clients):
        count[x] = count.get(x, 0) + 1
        if i >= n:
            old = clients[i - n]
            count[old] -= 1
            if count[old] == 0:
                del count[old]
        answer.append(len(count))
    return answer
''', r'''
한 칸 밀 때 들어온 값 +1, 나간 값 -1 이라 줄마다 O(1). 전체 O(요청 수)
0 이 된 키를 지우지 않으면 len 이 '한 번이라도 나온 수'가 된다. 정확한 값이 필요 없고 메모리가 모자라면 HyperLogLog 같은 근사를 쓴다
''',
    gen=r'''
import random, collections
def gen(r, n, m, pool):
    ids = [f'10.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(0, 255)}' for _ in range(pool)]
    w = [1 / (i + 1) ** 0.8 for i in range(pool)]
    seq = r.choices(ids, weights=w, k=m)
    return f'{n}\n' + ''.join(x + '\n' for x in seq)
def cases():
    r = random.Random(11755)
    cs = ['', '3\n', '1\na\nb\nb\nc\n', '3\na\na\na\na\n', '2\na\nb\na\nb\nc\nc\n', '5\na\nb\nc\n', '4\nx\ny\nx\nz\ny\ny\ny\nw\n']
    cs += [gen(r, 4, 60, 8), gen(r, 300, 5000, 600)]
    return cs
def big():
    return gen(random.Random(11756), 50000, 200000, 60000)
''',
    read='(int(t[0]), t[1:])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n = int(ls[0]); q = collections.deque(); c = {}; out = []
    for x in ls[1:]:
        x = x.strip()
        if not x: continue
        q.append(x); c[x] = c.get(x, 0) + 1
        if len(q) > n:
            o = q.popleft(); c[o] -= 1
            if c[o] == 0: del c[o]
        out.append(str(len(c)))
    return '\n'.join(out)
''')

if __name__ == '__main__':
    preview(b)
