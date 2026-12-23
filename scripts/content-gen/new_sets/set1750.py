import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1750: 알고리즘 단원 200(배열·연결 리스트·해시 테이블의 속) 코드 편집기 실습 3개. 이론은 1316. 실측은 check_algo_fn.py.
# 겹침: 1169 LRU 는 OrderedDict 로도 풀리는 캐시, 여기 run_list 는 이름으로 자리를 알고 앞뒤를 잇는 이중 연결 리스트. 1188 의 DNS 별칭은 이미 본 이름 집합, 여기 cycle_find 는 만들어 가며 따라가는 수열의 순환.
b = SetBuilder(1750, '자료구조 직접 만들기: 이름으로 끼우는 목록, 순환 찾기, 체이닝 해시 테이블',
               '파이썬 solution 함수를 써서 자료구조를 직접 만듭니다. 실행 순서 목록에서 이름 바로 뒤에 끼우고 빼기를 이중 연결 리스트로, 번호 생성기가 언제부터 되풀이되는지를 순환 찾기로, 칸이 두 배로 늘어나는 체이닝 해시 테이블을 재해시까지 짭니다.',
               'linux', '알고리즘', 200, 200, '🧱',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/3/tutorial/datastructures.html"},
                {"title": "Wikipedia: Cycle detection", "url": "https://en.wikipedia.org/wiki/Cycle_detection"}], 1750)
b.use_case = '순서가 자주 바뀌는 작업 목록이나 캐시를, 목록이 커져도 느려지지 않는 구조로 직접 짤 수 있어요.'

# 느린 풀이: list.index 와 insert
fn(b, 'run_list', '이름 바로 뒤에 끼우는 실행 목록', 'commands',
    r'''
작업 실행 순서 목록을 고칩니다. 처음에는 비어 있고, `commands` 의 명령을 차례로 처리합니다. 명령에 나오는 A 는 늘 지금 목록에 있는 이름, B 는 없는 이름입니다.

- `["add", B]`: B 를 맨 뒤에 붙입니다.
- `["after", A, B]`: B 를 A 바로 뒤에 끼웁니다.
- `["del", A]`: A 를 뺍니다.
- `["front", A]`: A 를 맨 앞으로 옮깁니다.

모두 처리한 뒤의 목록을 앞에서부터 담아 반환하세요.
''', r'''
0 ≤ `commands` 의 길이 ≤ 150,000
''',
    [([['add', 'build'], ['add', 'test'], ['add', 'deploy'], ['after', 'build', 'lint'], ['front', 'deploy'], ['del', 'test']],),
     ([['add', 'a'], ['del', 'a']],)],
    ['- 셋을 붙이면 build, test, deploy\n- lint 를 build 뒤에 끼우면 build, lint, test, deploy\n- deploy 를 맨 앞으로 옮기고 test 를 빼면 `deploy`, `build`, `lint`',
     '넣은 것을 다시 뺐으니 빈 리스트입니다.'],
    '리스트에서 이름을 찾거나 가운데에 끼우는 일은 매번 O(n) 입니다. 이름마다 "앞 이름" 과 "뒤 이름" 을 사전 두 개에 적어 두면 찾지 않고 바로 연결만 고칠 수 있습니다. 맨 앞과 맨 뒤에 진짜 이름이 아닌 가짜 항목을 하나씩 두면 끝에서의 예외 처리가 사라집니다.',
    r'''
def solution(commands):
    HEAD, TAIL = 0, 1            # 진짜 이름이 아닌 가짜 항목 둘
    prev, nxt = {TAIL: HEAD}, {HEAD: TAIL}

    def insert_after(a, x):
        c = nxt[a]
        nxt[a], prev[x], nxt[x], prev[c] = x, a, c, x

    def unlink(x):
        a, c = prev.pop(x), nxt.pop(x)
        nxt[a], prev[c] = c, a

    for f in commands:
        if f[0] == 'add':
            insert_after(prev[TAIL], f[1])
        elif f[0] == 'after':
            insert_after(f[1], f[2])
        elif f[0] == 'del':
            unlink(f[1])
        else:
            unlink(f[1])
            insert_after(HEAD, f[1])
    answer, x = [], nxt[HEAD]
    while x != TAIL:
        answer.append(x)
        x = nxt[x]
    return answer
''', r'''
명령마다 연결 몇 개만 고치니 O(1), 전체 O(명령 수)
가짜 HEAD·TAIL 덕에 "맨 앞을 뺄 때", "목록이 빌 때" 를 따로 다루지 않는다
''',
    gen=r'''
def gen(r, n, keep=0.1):
    live, out, k = [], [], 0
    for _ in range(n):
        p = r.random()
        if not live or p < 0.3:
            x = f'job{k}'; k += 1; out.append('add ' + x); live.append(x)
        elif p < 0.75:
            x = f'job{k}'; k += 1; out.append(f'after {r.choice(live)} {x}'); live.append(x)
        elif p < 0.75 + keep:
            i = r.randrange(len(live)); live[i], live[-1] = live[-1], live[i]; out.append('del ' + live.pop())
        else:
            out.append('front ' + r.choice(live))
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(1)
    return ['add a\n', 'add a\ndel a\n', 'add a\nfront a\nafter a b\n', 'add a\nadd b\nfront b\nfront b\ndel a\ndel b\nadd c\n'] + [gen(r, n, k) for n, k in ((8, .2), (30, .2), (30, .25), (300, .1), (2000, .1))]
def big(): return gen(random.Random(2), 150000)
''',
    read='([x.split() for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        L = []
        t = sys.stdin.read()
        for line in t.split('\n'):
            f = line.split()
            if not f: continue
            if f[0] == 'add': L.append(f[1])
            elif f[0] == 'after': L.insert(L.index(f[1]) + 1, f[2])
            elif f[0] == 'del': L.remove(f[1])
            else: L.remove(f[1]); L.insert(0, f[1])
        if t.strip(): print('\n'.join(L) if L else 'empty')
    return out.getvalue()
_s = solve
def solve(x): return '' if _s(x).strip() == 'empty' else _s(x)
''')

# 느린 풀이: 지나온 값을 리스트에 적고 in 으로 찾기
fn(b, 'cycle_find', '번호 생성기가 되풀이되기 시작하는 곳', 'x, c, m',
    r'''
번호 생성기는 지금 번호 `x` 에서 다음 번호를 `(x × x + c) % m` 으로 만듭니다. 번호의 종류가 유한하니 언젠가 나왔던 번호가 다시 나오고, 그 뒤로는 같은 길을 계속 돕니다.

`x` 에서 시작할 때 다음 두 값을 `[앞길이, 주기]` 로 반환하세요.

- 앞길이: 되풀이되는 구간에 처음 들어갈 때까지의 걸음 수. 시작 번호가 이미 그 안이면 0
- 주기: 되풀이되는 구간에 있는 서로 다른 번호의 수
''', r'''
0 ≤ `x`, `c` < `m` ≤ 10¹¹
앞길이 + 주기는 50만 정도까지
''',
    [(3, 1, 10),
     (2, 2, 12)],
    ['3 → 0 → 1 → 2 → 5 → 6 → 7 → 0 입니다. `1` 걸음 만에 0 으로 들어가고, 0, 1, 2, 5, 6, 7 의 `6` 개가 되풀이됩니다.',
     '2 → 6 → 2 로 바로 돌아옵니다. 시작 번호가 이미 되풀이 구간 안이라 앞길이는 `0`, 주기는 `2` 입니다.'],
    '나온 번호와 걸음 수를 사전에 적으면 쉽게 풀립니다(리스트에 적고 `in` 으로 찾으면 느립니다). 메모리를 거의 쓰지 않으려면 토끼와 거북이를 쓰세요. 둘이 만난 뒤 하나를 처음 번호로 돌려 같은 속도로 걸으면 되풀이 구간의 입구에서 만납니다. 입구에서 한 바퀴 돌면 주기입니다.',
    r'''
def solution(x, c, m):
    slow = (x * x + c) % m
    fast = (slow * slow + c) % m
    while slow != fast:                 # 1) 되풀이 구간 안에서 만난다
        slow = (slow * slow + c) % m
        fast = (fast * fast + c) % m
        fast = (fast * fast + c) % m
    head, slow = 0, x
    while slow != fast:                 # 2) 한쪽을 처음으로 돌리면 입구에서 만난다
        slow = (slow * slow + c) % m
        fast = (fast * fast + c) % m
        head += 1
    loop, y = 1, (slow * slow + c) % m
    while y != slow:                    # 3) 한 바퀴 돌며 주기를 센다
        y = (y * y + c) % m
        loop += 1
    return [head, loop]
''', r'''
플로이드의 순환 찾기: 시간 O(앞길이 + 주기), 메모리 O(1)
만난 곳에서 입구까지의 거리가 (주기의 배수를 빼면) 앞길이와 같아서 2) 가 성립한다
{번호: 걸음} 사전으로 풀어도 시간은 같고 메모리만 더 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    cs = ['0 0 1\n', '1 0 5\n4 0 5\n', '\n7 1 8\n\n']
    for hi in (6, 30, 2000, 10 ** 6):
        rows = []
        for _ in range(12):
            m = r.randint(1, hi); rows.append(f'{r.randrange(m)} {r.randrange(m)} {m}\n')
        cs.append(''.join(rows))
    return cs
def big():
    return '12345 7 99999999977\n999 11 88888888937\n31337 1 77777777977\n5 3 66666666953\n'
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
_b = big
def big(): return _b().split("\n")[0] + "\n"
''',
    read='tuple(I(t))', show='" ".join(map(str, r))',
    brute=r'''
import sys
for line in sys.stdin:
    f = line.split()
    if not f: continue
    x, c, m = map(int, f)
    seen = []
    while x not in seen:
        seen.append(x); x = (x * x + c) % m
    i = seen.index(x)
    print(i, len(seen) - i)
''')

# 느린 풀이: 재해시할 때와 끝에만 칸을 계산하고 찾기는 목록 하나를 훑는다
fn(b, 'chain_table', '칸이 두 배로 늘어나는 해시 테이블', 'commands',
    r'''
체이닝 해시 테이블을 규칙 그대로 만듭니다. 처음 칸 수는 4 이고, 열쇠 k 는 `(k × 31 + 7) % 칸 수` 번 칸에 들어갑니다. `commands` 를 차례로 처리하세요.

- `["put", k]`: k 가 없으면 넣습니다. 넣은 직후 열쇠의 수가 `칸 수 × 3 / 4` 를 **넘으면** 칸 수를 두 배로 늘리고 모든 열쇠를 새 칸에 다시 놓습니다.
- `["del", k]`: k 가 있으면 지웁니다. 칸 수는 줄이지 않습니다.

끝났을 때의 `[칸 수, 열쇠 수, 가장 긴 칸의 열쇠 수]` 를 반환하세요.
''', r'''
0 ≤ `commands` 의 길이 ≤ 160,000
0 ≤ k (정수)
''',
    [([['put', 1], ['put', 5], ['put', 9], ['put', 13], ['del', 1]],),
     ([['put', 3], ['put', 3], ['put', 4]],)],
    ['- 1, 5, 9 까지는 3개라 `4 × 3 / 4 = 3` 을 넘지 않음\n- 13 을 넣으면 4개가 되어 칸이 `8` 개로 늘어남\n- 1 을 지우면 열쇠는 `3` 개. 5 와 13 이 같은 2번 칸이라 가장 긴 칸은 `2`',
     '3 은 이미 있어 다시 넣지 않습니다. 칸은 `4` 개, 열쇠는 `2` 개이고, 서로 다른 칸(0번과 3번)이라 가장 긴 칸은 `1` 입니다.'],
    '칸마다 작은 목록(또는 작은 사전)을 두고, 찾을 때는 그 칸만 봅니다. 칸 수가 바뀌면 칸 번호 식의 나머지가 달라지니 모든 열쇠의 칸을 다시 구해야 합니다. "넘으면" 이므로 4칸에서 세 개째는 그대로이고 네 개째에 늘어납니다.',
    r'''
def solution(commands):
    size, count = 4, 0
    table = [[] for _ in range(size)]
    for op, k in commands:
        chain = table[(k * 31 + 7) % size]
        if op == 'del':
            if k in chain:
                chain.remove(k)
                count -= 1
        elif k not in chain:
            chain.append(k)
            count += 1
            if count * 4 > size * 3:            # 꽉 차 간다: 두 배로 늘리고 다시 놓기
                size *= 2
                bigger = [[] for _ in range(size)]
                for old in table:
                    for x in old:
                        bigger[(x * 31 + 7) % size].append(x)
                table = bigger
    return [size, count, max(len(chain) for chain in table)]
''', r'''
열쇠 수를 칸 수의 0.75 배 아래로 지키므로 칸 하나는 평균 한 개가 안 되고, 찾기·넣기·지우기가 평균 O(1)
두 배씩 늘리므로 열쇠 하나가 다시 놓이는 횟수는 평균 두 번 안팎이다
나눗셈 대신 count*4 > size*3 으로 비교해 소수 오차를 피한다
''',
    gen=r'''
def gen(r, n, keys):
    out = []
    for _ in range(n):
        p, k = r.random(), r.randrange(keys)
        out.append(f'put {k} v{r.randrange(1000)}' if p < 0.55 else f'get {k}' if p < 0.9 else f'del {k}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(5)
    return ['get 3\n', 'put 1 a\nput 2 b\nput 3 c\n', 'put 1 a\nput 2 b\nput 3 c\nput 3 d\nput 4 e\n', 'put 1 a\ndel 1\ndel 1\n',
            ''.join(f'put {k * 16} x\n' for k in range(12)), gen(r, 40, 12), gen(r, 200, 60), gen(r, 3000, 900), gen(r, 3000, 10 ** 9)]
def big(): return gen(random.Random(6), 160000, 10 ** 9)
''',
    read='([[p[0], int(p[1])] for p in map(str.split, L) if p and p[0] != "get"],)', show='" ".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        from collections import Counter
        size, keys, vals, moved = 4, [], [], 0
        t = sys.stdin.read()
        for line in t.split('\n'):
            f = line.split()
            if not f: continue
            k = int(f[1])
            i = keys.index(k) if k in keys else -1
            if f[0] == 'get': print(vals[i] if i >= 0 else '-')
            elif f[0] == 'del':
                if i >= 0: keys.pop(i); vals.pop(i)
            elif i >= 0: vals[i] = f[2]
            else:
                keys.append(k); vals.append(f[2])
                if len(keys) > size * 0.75: size *= 2; moved += len(keys)
        if t.strip():
            c = Counter((k * 31 + 7) % size for k in keys)
            print('buckets', size, 'keys', len(keys), 'moved', moved, 'longest', max(c.values(), default=0))
    return out.getvalue()
_s = solve
def solve(x):
    y = _s(x).strip().split('\n')[-1].split()
    return f'{y[1]} {y[3]} {y[7]}' 
''')

if __name__ == '__main__':
    preview(b)
