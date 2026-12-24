import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1780: 알고리즘 단원 200(배열·연결 리스트·해시 테이블의 속) 대표 유형. 1348(첫 실습) 뒤, 1750 앞.
# 겹침: 1750 은 이름으로 끼우기·순환 찾기·체이닝. 여기는 뒤집기, 만나는 곳, 끝과 바꿔 지우기, 열린 주소법.
b = SetBuilder(1780, '배열과 연결 리스트 대표 유형: 뒤집기, 만나는 곳, 바로 지우기, 빈칸 찾아가는 해시',
               '면접과 실무 코드에 늘 나오는 네 가지입니다. 연결 리스트를 몇 개씩 뒤집기, 두 목록이 하나로 합쳐지는 곳 찾기, 배열 가운데를 한 번에 지우기, 사슬 없이 옆 칸으로 찾아가는 해시 테이블을 만듭니다.',
               'linux', '알고리즘', 200, 200, '🔗',
               [{"title": "Wikipedia: Linked list", "url": "https://en.wikipedia.org/wiki/Linked_list"},
                {"title": "Wikipedia: Open addressing", "url": "https://en.wikipedia.org/wiki/Open_addressing"}], 1780)
b.use_case = '자료구조가 느려지는 까닭을 짚고, 순서가 중요하지 않은 목록에서 지우기를 한 번에 끝내는 식으로 고쳐 쓸 수 있어요.'

b.choice('가운데를 지우는 값싼 방법',
         '접속 중인 세션 10만 개가 파이썬 리스트에 있습니다. **순서는 중요하지 않습니다.** 자리 i 의 세션을 지우는 가장 싼 방법은 무엇인가요?',
         '`pop(i)` 는 뒤의 값을 모두 한 칸씩 당깁니다. 맨 뒤를 지우면 당길 것이 없습니다.',
         ['맨 뒤 값을 자리 i 에 옮기고 맨 뒤를 뺀다', 'pop(i) 로 그 자리를 바로 뺀다', '자리 i 를 뺀 새 리스트를 만든다', '맨 앞 값과 자리 i 를 바꾸고 맨 앞을 뺀다'], 0,
         '맨 뒤를 옮겨 채우면 두 번의 동작으로 끝나 O(1) 입니다. `pop(i)` 와 새 리스트 만들기는 뒤의 값을 모두 옮겨 O(n) 이고, 맨 앞을 빼는 것도 전체를 당깁니다. 세션이 어느 자리에 있는지 딕셔너리로 적어 두면 이름으로 지우기도 O(1) 이 됩니다.')
b.choice('연결 리스트를 뒤집을 때',
         '연결 리스트를 앞에서부터 보며 화살표 방향을 하나씩 바꿉니다. 지금 마디의 화살표를 앞 마디로 돌리기 **전에** 꼭 해야 하는 일은 무엇인가요?',
         '화살표를 바꾸고 나면 원래 다음 마디로 가는 길이 사라집니다.',
         ['다음 마디를 따로 적어 둔다', '앞 마디의 값을 복사해 둔다', '전체 길이를 미리 세어 둔다', '맨 끝 마디를 찾아 둔다'], 0,
         '화살표를 바꾸는 순간 뒤쪽 목록으로 가는 길을 잃습니다. 그래서 `after = next[at]` 을 먼저 적어 두고 화살표를 바꾼 뒤 `after` 로 갑니다. 변수 세 개(앞, 지금, 다음)면 충분해 메모리를 더 쓰지 않습니다.')
b.fill('두 목록의 길이를 맞추기',
       '두 연결 리스트가 어느 마디부터 하나로 합쳐집니다. 길이가 다르면 나란히 걸어도 어긋나므로, 한쪽이 끝나면 **다른 쪽 목록의 처음**으로 옮겨 걷습니다. 빈칸을 채우세요.',
       '둘 다 "가 목록 + 나 목록" 의 길이만큼 걷게 만드는 것이 목적입니다.',
       'a, b = head_a, head_b\nwhile a != b:\n    a = next[a] if a != -1 else {0}\n    b = next[b] if b != -1 else {1}\nprint(a)',
       ['head_b', 'head_a', '-1', 'next[a]', 'next[b]'], [0, 1],
       '가 목록의 혼자 길이가 x, 나 목록이 y, 함께 쓰는 길이가 z 라면 한쪽은 x + z + y, 다른 쪽은 y + z + x 만큼 걸은 뒤 같은 마디에서 만납니다. 만나는 곳이 없으면 둘 다 끝(`-1`)에서 같아져 멈춥니다.')

jfn(b, 'reverse_chunks', '연결 리스트를 k 개씩 뒤집기', 'next_of, head, k',
    r'''
배치 작업이 연결 리스트로 이어져 있습니다. `next_of[i]` 는 작업 i 다음 작업의 번호이고, 마지막은 `-1` 입니다. 처음 작업은 `head` 입니다.

앞에서부터 **`k` 개씩 묶어 묶음 안의 순서를 뒤집고**, `k` 개가 안 되는 끝부분은 그대로 둡니다. 바뀐 순서대로 작업 번호를 담아 반환하세요.
''', r'''
1 ≤ `k` ≤ 이어진 작업 수 ≤ 5,000
`next_of` 에는 이 목록에 없는 작업도 있을 수 있음 (그 값은 `-1`)
''',
    [([1, 2, 3, 4, -1], 0, 2),
     ([-1, 0, 1, -1], 2, 3)],
    ['순서는 0, 1, 2, 3, 4 입니다. 둘씩 뒤집어 `1`, `0`, `3`, `2` 가 되고, 하나 남은 `4` 는 그대로입니다.',
     '순서 2, 1, 0 이 한 묶음이라 통째로 뒤집어 `0`, `1`, `2` 입니다. 작업 3 은 이 목록에 없습니다.'],
    '먼저 `head` 에서 `next_of` 를 따라가며 번호를 리스트에 모으면 쉬워집니다. 그 뒤 k 개씩 끊어 길이가 딱 k 인 조각만 뒤집어 붙이세요. 익숙해지면 화살표만 바꿔 메모리를 더 쓰지 않는 방법에도 도전해 보세요.',
    r'''
def solution(next_of, head, k):
    order = []
    at = head
    while at != -1:                      # 화살표를 따라가며 모은다
        order.append(at)
        at = next_of[at]
    answer = []
    for i in range(0, len(order), k):
        part = order[i:i + k]
        answer += part[::-1] if len(part) == k else part
    return answer
''', r'''
O(n). 리스트에 모으는 대신 화살표만 바꾸면 메모리는 O(1) 이다
화살표만 바꿀 때는 묶음마다 k 개가 남았는지 먼저 세고, 앞 묶음의 끝을 새 묶음의 처음에 이어야 한다
''',
    r'''
def args(r):
    def f(n, extra, k):
        ids = r.sample(range(n + extra), n); nx = [-1] * (n + extra)
        for a, b in zip(ids, ids[1:]): nx[a] = b
        return (nx, ids[0], k)
    return [([-1], 0, 1), f(3, 0, 1), f(6, 2, 3), f(7, 0, 3), f(9, 1, 9), f(100, 5, 7), f(5000, 10, 64)]
''', r'''
def slow(nx, h, k):
    nx = nx[:]; out = []
    while h != -1:
        at, c = h, 0
        while at != -1 and c < k: at = nx[at]; c += 1
        if c < k:
            while h != -1: out.append(h); h = nx[h]
            break
        prev, x = -1, h
        for _ in range(k): t = nx[x]; nx[x] = prev; prev, x = x, t
        while prev != -1: out.append(prev); prev = nx[prev]
        h = x
    return out
''')

jfn(b, 'join_point', '두 배포 경로가 합쳐지는 곳', 'next_of, a, b',
    r'''
배포 단계가 화살표로 이어져 있습니다. `next_of[i]` 는 단계 i 다음 단계이고 끝은 `-1` 입니다. 두 팀의 배포가 각각 단계 `a` 와 `b` 에서 시작합니다. 한 번 합쳐지면 그 뒤로는 같은 단계를 밟습니다.

두 경로가 **처음 함께 밟는 단계**를 반환하세요. 끝까지 만나지 않으면 `-1` 입니다. 화살표가 도는 일은 없습니다.
''', r'''
1 ≤ `next_of` 의 길이 ≤ 100,000
''',
    [([2, 2, 3, -1, 1], 0, 4),
     ([-1, -1], 0, 1)],
    ['0 → 2 → 3 과 4 → 1 → 2 → 3 입니다. 처음 함께 밟는 단계는 `2` 입니다.',
     '각자 한 단계로 끝나 만나지 않으니 `-1` 입니다.'],
    '한쪽이 밟은 단계를 집합에 모두 넣고, 다른 쪽을 따라가며 집합에 있는 첫 단계를 찾으면 됩니다. 리스트에 넣고 `in` 으로 찾으면 느립니다. 위 빈칸 문제의 방법을 쓰면 집합도 필요 없습니다.',
    r'''
def solution(next_of, a, b):
    seen = set()
    while a != -1:
        seen.add(a)
        a = next_of[a]
    while b != -1:
        if b in seen:                    # 앞 경로도 밟은 첫 단계
            return b
        b = next_of[b]
    return -1
''', r'''
시간 O(n), 메모리 O(n)
한쪽이 끝나면 다른 쪽의 처음으로 옮겨 걷게 하면 메모리 O(1) 로도 된다
''',
    r'''
def args(r):
    def f(x, y, z):
        ids = r.sample(range(x + y + z), x + y + z); A, B, C = ids[:x], ids[x:x + y], ids[x + y:]
        nx = [-1] * len(ids)
        for p in (A + C, B + C):
            for u, v in zip(p, p[1:]): nx[u] = v
        return (nx, (A + C)[0], (B + C)[0])
    return [([-1], 0, 0), f(1, 1, 0), f(2, 5, 1), f(5, 2, 3), f(0, 3, 2), f(4, 0, 4), f(30, 80, 0), f(500, 100, 7)]
''', r'''
def slow(nx, a, b):
    p = []
    while a != -1: p.append(a); a = nx[a]
    while b != -1:
        if b in p: return b
        b = nx[b]
    return -1
''', r'''
def big_args(r):
    ids = r.sample(range(100000), 100000); A, B, C = ids[:49000], ids[49000:98000], ids[98000:]
    nx = [-1] * 100000
    for p in (A + C, B + C):
        for u, v in zip(p, p[1:]): nx[u] = v
    return (nx, A[0], B[0])
''')

jfn(b, 'session_pool', '넣기, 지우기, 자리로 꺼내기가 모두 빠른 목록', 'commands',
    r'''
무작위로 세션 하나를 골라 점검하려면 **자리 번호로 바로 꺼내는** 목록이 필요합니다. 처음에는 비어 있고, 자리는 0 부터 셉니다.

- `["add", 이름]`: 이미 있으면 무시하고, 없으면 맨 뒤에 넣는다
- `["remove", 이름]`: 없으면 무시하고, 있으면 **맨 뒤 이름을 그 자리로 옮긴 뒤** 맨 뒤를 없앤다
- `["at", i]`: i 번 자리의 이름을 답한다 (자리는 늘 있음)

`at` 명령의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `commands` 의 길이 ≤ 200,000
''',
    [([['add', 'a'], ['add', 'b'], ['add', 'c'], ['remove', 'a'], ['at', 0], ['at', 1]],),
     ([['add', 'x'], ['add', 'x'], ['remove', 'z'], ['add', 'y'], ['remove', 'y'], ['at', 0]],)],
    ['a, b, c 에서 a 를 지우면 맨 뒤 c 가 자리 0 으로 와서 c, b 입니다. 자리 0 은 `c`, 자리 1 은 `b` 입니다.',
     '두 번째 `add x` 와 없는 z 지우기는 무시됩니다. y 는 맨 뒤라 그냥 없어지고 자리 0 은 `x` 입니다.'],
    '이름 리스트와, 이름이 있는 자리를 적은 딕셔너리를 함께 씁니다. 지울 때는 자리 i 를 딕셔너리에서 알아내고, 맨 뒤 이름을 i 에 놓고, **옮긴 이름의 자리도 고쳐** 적으세요. 지울 이름이 맨 뒤인 경우에도 맞는지 확인하세요.',
    r'''
def solution(commands):
    names = []
    where = {}                           # 이름 -> 자리
    answer = []
    for op, x in commands:
        if op == 'add':
            if x not in where:
                where[x] = len(names)
                names.append(x)
        elif op == 'remove':
            if x in where:
                i = where[x]
                last = names[-1]
                names[i] = last          # 맨 뒤 이름을 빈자리로
                where[last] = i
                names.pop()
                del where[x]             # x 가 맨 뒤였어도 마지막에 지워진다
        else:
            answer.append(names[x])
    return answer
''', r'''
세 명령 모두 평균 O(1). names.remove(x) 는 찾고 당기느라 O(n) 이다
del 을 where[last] = i 보다 먼저 하면, x 가 맨 뒤일 때 지운 이름이 되살아난다
''',
    r'''
def mk(r, m, names, p):
    have, out = [], []
    for _ in range(m):
        c = r.random()
        if c < p or not have:
            x = 'u%d' % r.randrange(names); out.append(['add', x])
            if x not in have: have.append(x)
        elif c < .8:
            x = 'u%d' % r.randrange(names) if r.random() < .3 else r.choice(have); out.append(['remove', x])
            if x in have: i = have.index(x); have[i] = have[-1]; have.pop()
        else: out.append(['at', r.randrange(len(have))])
    return (out,)
def args(r): return [([['add', 'a'], ['remove', 'a'], ['add', 'a'], ['at', 0]],), mk(r, 15, 4, .4), mk(r, 60, 8, .4), mk(r, 400, 30, .45), mk(r, 3000, 200, .4)]
''', r'''
def slow(cs):
    v, out = [], []
    for op, x in cs:
        if op == 'add':
            if x not in v: v.append(x)
        elif op == 'remove':
            if x in v:
                i = v.index(x); v[i] = v[-1]; v = v[:-1]
        else: out.append(v[x])
    return out
''', r'''
def big_args(r):
    n = 60000; ids = ['u%d' % i for i in range(n)]; out = [['add', x] for x in ids]; r.shuffle(ids)
    for k, x in enumerate(ids[:50000]): out += [['remove', x], ['at', r.randrange(n - k - 1)]]
    return (out,)
''')

b.choice('꽉 찬 테이블이 느려지는 정도',
         '빈칸을 찾아 옮겨 다니는 해시 테이블이 있습니다. 볼 때마다 칸을 **아무 데나 고르게** 고른다고 치면, 테이블이 50% 찼을 때와 90% 찼을 때 빈칸을 만나기까지 평균 몇 칸을 볼까요?',
         '90% 찼다면 한 번 볼 때 빈칸일 확률은 10분의 1 입니다. 10분의 1 확률의 일은 평균 몇 번 만에 일어날까요?',
         ['2칸에서 10칸으로', '5칸에서 9칸으로', '2칸에서 4칸으로', '50칸에서 90칸으로'], 0,
         '빈칸일 확률이 1/2 이면 평균 2번, 1/10 이면 평균 10번입니다. 99% 차면 100번입니다. 40% 더 찼을 뿐인데 다섯 배 느려집니다. 바로 옆 칸으로 가는 방식은 찬 칸이 뭉치기까지 해서 더 나쁩니다. 그래서 파이썬의 `dict` 는 **3분의 2가 차기 전에** 칸을 늘립니다. 테이블의 크기가 아니라 **얼마나 찼는지**가 속도를 정합니다.')

jfn(b, 'probe_table', '빈칸을 찾아가는 해시 테이블', 'size, commands',
    r'''
사슬 대신 **옆 칸**을 쓰는 해시 테이블입니다. 칸은 `0` ~ `size - 1` 이고, 열쇠 x(정수)는 칸 `x % size` 에서 시작해 한 칸씩 오른쪽으로 가며(끝 다음은 0) 자리를 찾습니다.

- `["put", x]`: x 가 이미 있으면 그대로 두고, 없으면 시작 칸부터 가다가 만난 **첫 빈칸이나 지운 칸**에 넣는다
- `["del", x]`: 있으면 그 칸을 **지운 칸**으로 표시한다
- `["find", x]`: x 가 있는 칸 번호, 없으면 `-1`

찾을 때는 **지운 칸은 지나가고** 한 번도 쓰지 않은 빈칸에서 멈춥니다. `find` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `size` ≤ 200
1 ≤ `commands` 의 길이 ≤ 2,000
0 ≤ x ≤ 10,000, 들어 있는 열쇠는 늘 `size` 개보다 적음
''',
    [(5, [['put', 7], ['put', 12], ['del', 7], ['find', 12], ['put', 2], ['find', 2]]),
     (3, [['put', 2], ['put', 5], ['find', 5], ['find', 8]])],
    ['- 7 은 칸 2, 12 도 칸 2 라서 옆 칸 3 으로 갑니다.\n- 7 을 지워도 칸 2 는 지운 칸이라 지나가서 12 를 칸 `3` 에서 찾습니다.\n- 2 는 없으니 첫 지운 칸 `2` 에 들어갑니다.',
     '5 는 칸 2 가 차 있어 처음으로 돌아 칸 `0` 에 들어갑니다. 8 은 칸 2, 0 을 지나 빈칸 1 에서 멈춰 `-1` 입니다.'],
    '세 명령 모두 "x 가 있는 칸 찾기" 가 먼저입니다. 그 일을 하는 함수를 하나 만들어, 가다가 처음 만난 쓸 수 있는 칸도 함께 돌려주게 하면 편합니다. 지운 칸이 가득하면 빈칸이 없을 수도 있으니 `size` 칸만 보고 멈추세요.',
    r'''
def solution(size, commands):
    EMPTY, GONE = -1, -2                 # 한 번도 안 쓴 칸, 지운 칸
    table = [EMPTY] * size

    def look(x):
        """(x 가 있는 칸 또는 -1, 처음 만난 넣을 수 있는 칸)"""
        room = -1
        for step in range(size):
            at = (x + step) % size
            if table[at] == x:
                return at, room
            if table[at] < 0 and room == -1:
                room = at
            if table[at] == EMPTY:       # 여기까지 없으면 뒤에도 없다
                break
        return -1, room

    answer = []
    for op, x in commands:
        at, room = look(x)
        if op == 'find':
            answer.append(at)
        elif op == 'put' and at == -1:
            table[room] = x
        elif op == 'del' and at != -1:
            table[at] = GONE
    return answer
''', r'''
칸이 넉넉하면 평균 O(1). 칸이 70% 넘게 차면 찾아가는 길이 급히 길어져, 실제 구현은 그 전에 칸을 늘린다
파이썬의 dict 도 사슬이 아니라 빈칸을 찾아가는 방식이고, 지운 칸 표시도 똑같이 쓴다
''',
    r'''
def mk(r, size, m, top):
    have, out = set(), []
    for _ in range(m):
        c, x = r.random(), r.randrange(top)
        if c < .4 and len(have | {x}) < size: have.add(x); out.append(['put', x])
        elif c < .65: x = r.choice(sorted(have)) if have and r.random() < .7 else x; have.discard(x); out.append(['del', x])
        else: out.append(['find', r.choice(sorted(have)) if have and r.random() < .6 else x])
    return (size, out)
def args(r): return [(1, [['find', 3]]), (2, [['put', 1], ['del', 1], ['find', 1], ['put', 3], ['find', 3]]), mk(r, 5, 40, 20), mk(r, 7, 200, 30), mk(r, 20, 600, 60), mk(r, 200, 2000, 10001)]
''', r'''
def slow(size, cs):
    cell, used, out = {}, set(), []      # 칸 -> 열쇠, 한 번이라도 쓴 칸
    for op, x in cs:
        path = [(x % size + i) % size for i in range(size)]
        stop = next((i for i, c in enumerate(path) if c not in used), size)
        at = next((c for c in path[:stop] if cell.get(c) == x), -1)
        if op == 'find': out.append(at)
        elif op == 'del' and at >= 0: del cell[at]
        elif op == 'put' and at < 0:
            c = next(c for c in path if c not in cell); cell[c] = x; used.add(c)
    return out
''')

b.choice('순서까지 지켜야 한다면',
         '세션 목록에서 이름으로 바로 지우되 **들어온 순서도 지켜야** 합니다. 이름마다 마디를 찾는 딕셔너리와, 앞뒤로 이어진 연결 리스트를 쓰면 넣기와 지우기가 모두 한 번에 됩니다. 대신 잃는 것은 무엇인가요?',
         '연결 리스트에서 5,000번째 마디로 바로 갈 수 있나요?',
         ['몇 번째인지로 바로 꺼내기', '맨 앞의 가장 오래된 세션 보기', '이름이 있는지 확인하기', '맨 뒤에 새 세션 붙이기'], 0,
         '배열은 자리 번호로 바로 가지만 가운데를 빼면 뒤를 당겨야 하고, 연결 리스트는 바로 빼지만 몇 번째인지로는 한 칸씩 세어 가야 합니다. 앞 문제의 "맨 뒤를 옮겨 채우기" 는 순서를 버리고 둘 다 얻었습니다. **무엇을 포기해도 되는지** 묻는 것이 자료구조를 고르는 첫 질문입니다. 가장 오래된 것부터 버리는 LRU 캐시가 딕셔너리와 연결 리스트를 함께 씁니다.')

if __name__ == '__main__':
    preview(b)
