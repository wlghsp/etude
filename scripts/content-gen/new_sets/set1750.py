import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1750: 알고리즘 단원 200(배열·연결 리스트·해시 테이블의 속) 코드 편집기 실습 3개. 이론은 1316. 실측은 check_algo_kit.py.
# 겹침: 1169 LRU 는 OrderedDict 로도 풀리는 캐시, 여기 run_list 는 이름으로 자리를 알고 앞뒤를 잇는 이중 연결 리스트. 1188 의 DNS 별칭은 이미 본 이름 집합, 여기 cycle_find 는 만들어 가며 따라가는 수열의 순환.
b = SetBuilder(1750, '자료구조 직접 만들기: 이름으로 끼우는 목록, 순환 찾기, 체이닝 해시 테이블',
               '편집기에 파이썬 코드를 써서 자료구조를 직접 만듭니다. 실행 순서 목록에서 이름 바로 뒤에 끼우고 빼기를 이중 연결 리스트로, 번호 생성기가 언제부터 되풀이되는지를 순환 찾기로, 칸이 두 배로 늘어나는 체이닝 해시 테이블을 재해시까지 짭니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 200, 200, '🧱',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/3/tutorial/datastructures.html"},
                {"title": "Wikipedia: Cycle detection", "url": "https://en.wikipedia.org/wiki/Cycle_detection"}], 1750)
b.use_case = '순서가 자주 바뀌는 작업 목록이나 캐시를, 목록이 커져도 느려지지 않는 구조로 직접 짤 수 있어요.'

# 느린 풀이: list.index 와 insert
lab(b, chk, 'run_list', '이름 바로 뒤에 끼우는 실행 목록',
    '작업 실행 순서 목록을 고칩니다. 줄마다 명령 하나입니다. 이름은 서로 다르고, 명령에 나오는 A 는 늘 지금 목록에 있는 이름, B 는 없는 이름입니다.\n\n'
    '- `add B`: B 를 맨 뒤에 붙입니다.\n- `after A B`: B 를 A 바로 뒤에 끼웁니다.\n- `del A`: A 를 뺍니다.\n- `front A`: A 를 맨 앞으로 옮깁니다.\n\n'
    '모든 명령을 처리한 뒤 목록을 앞에서부터 한 줄에 하나씩 출력하세요. 목록이 비면 `empty` 를 출력합니다.'
    '\n\n입력 크기: 명령은 150,000줄까지',
    '리스트에서 이름을 찾거나 가운데에 끼우는 일은 매번 O(n) 입니다. 이름마다 "앞 이름" 과 "뒤 이름" 을 사전 두 개에 적어 두면 찾지 않고 바로 연결만 고칠 수 있습니다. 맨 앞과 맨 뒤에 진짜 이름이 아닌 가짜 항목을 하나씩 두면 끝에서의 예외 처리가 사라집니다.',
    r'''
import sys

def main():
    lines = sys.stdin.read().split('\n')
    if not any(lines):
        return
    HEAD, TAIL = 0, 1            # 이름은 문자열이라 숫자와 겹치지 않는다
    prev, nxt = {TAIL: HEAD}, {HEAD: TAIL}

    def insert_after(a, x):
        c = nxt[a]
        nxt[a], prev[x], nxt[x], prev[c] = x, a, c, x

    def unlink(x):
        a, c = prev.pop(x), nxt.pop(x)
        nxt[a], prev[c] = c, a

    for line in lines:
        f = line.split()
        if not f:
            continue
        if f[0] == 'add':
            insert_after(prev[TAIL], f[1])
        elif f[0] == 'after':
            insert_after(f[1], f[2])
        elif f[0] == 'del':
            unlink(f[1])
        else:
            unlink(f[1])
            insert_after(HEAD, f[1])
    out, x = [], nxt[HEAD]
    while x != TAIL:
        out.append(x)
        x = nxt[x]
    print('\n'.join(out) if out else 'empty')

main()
''',
    '명령마다 연결 몇 개만 고치니 O(1), 전체 O(명령 수)\n가짜 HEAD·TAIL 덕에 "맨 앞을 뺄 때", "목록이 빌 때" 를 따로 다루지 않는다',
    'add build\nadd test\nadd deploy\nafter build lint\nfront deploy\ndel test\nafter lint scan\n',
    r'''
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
''', r'''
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
''', why='build, test, deploy 에서 lint 를 build 뒤에 끼우고, deploy 를 맨 앞으로 옮기고, test 를 뺀 뒤 lint 뒤에 scan 을 끼운 결과',
    starter="import sys\n\nlines = sys.stdin.read().split('\\n')\n# 여기에 풀이를 쓰세요\n")

# 느린 풀이: 지나온 값을 리스트에 적고 in 으로 찾기
lab(b, chk, 'cycle_find', '번호 생성기가 되풀이되기 시작하는 곳',
    '간이 번호 생성기는 지금 번호 `x` 에서 다음 번호를 `(x × x + c) % m` 으로 만듭니다. 번호가 유한하니 언젠가 나왔던 번호가 다시 나오고, 그 뒤로는 같은 길을 돕니다.\n\n'
    '입력은 줄마다 `x0 c m`(0 ≤ x0, c < m, 1 ≤ m ≤ 10¹¹) 하나입니다. 줄마다 `앞길이 주기` 를 출력하세요.\n\n'
    '- `앞길이`: x0 에서 시작해 되풀이 구간에 **처음 들어가기까지** 만든 걸음 수(x0 이 이미 되풀이 구간 안이면 0)\n- `주기`: 되풀이 구간에 있는 서로 다른 번호의 수'
    '\n\n입력 크기: 줄은 12개까지, `앞길 + 주기` 는 50만 정도까지',
    '나온 번호와 걸음 수를 사전에 적으면 쉽게 풀립니다(리스트에 적고 `in` 으로 찾으면 느립니다). 메모리를 거의 쓰지 않으려면 토끼와 거북이를 쓰세요. 둘이 만난 뒤 하나를 x0 으로 돌려 같은 속도로 걸으면 되풀이 구간의 입구에서 만납니다. 입구에서 한 바퀴 돌면 주기입니다.',
    r'''
import sys

def find(x0, c, m):
    slow = (x0 * x0 + c) % m
    fast = (slow * slow + c) % m
    while slow != fast:                 # 1) 되풀이 구간 안에서 만난다
        slow = (slow * slow + c) % m
        fast = (fast * fast + c) % m
        fast = (fast * fast + c) % m
    head, slow = 0, x0
    while slow != fast:                 # 2) 입구에서 다시 만난다
        slow = (slow * slow + c) % m
        fast = (fast * fast + c) % m
        head += 1
    loop, y = 1, (slow * slow + c) % m
    while y != slow:                    # 3) 한 바퀴
        y = (y * y + c) % m
        loop += 1
    return head, loop

out = []
for line in sys.stdin:
    f = line.split()
    if f:
        out.append('%d %d' % find(*map(int, f)))
if out:
    print('\n'.join(out))
''',
    '플로이드의 순환 찾기: 시간 O(앞길이 + 주기), 메모리 O(1)\n만난 곳에서 입구까지의 거리가 (주기의 배수를 빼면) 앞길이와 같아서 2) 가 성립한다\n{번호: 걸음} 사전으로 풀어도 시간은 같고 메모리만 더 쓴다',
    '3 1 10\n0 0 7\n2 2 12\n5 3 101\n',
    r'''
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
''', r'''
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
''', why='첫 줄은 3 → 0 → 1 → 2 → 5 → 6 → 7 → 0 이라 한 걸음 뒤 들어간 0 부터 여섯 번호가 되풀이됩니다. 둘째 줄은 0 이 계속 0 입니다',
    starter='import sys\n\nfor line in sys.stdin:\n    f = line.split()\n    # 여기에 풀이를 쓰세요\n')

# 느린 풀이: 재해시할 때와 끝에만 칸을 계산하고 찾기는 목록 하나를 훑는다
lab(b, chk, 'chain_table', '칸이 두 배로 늘어나는 해시 테이블',
    '세션 저장소의 체이닝 해시 테이블을 규칙 그대로 만듭니다. 열쇠는 0 이상의 정수이고 열쇠 k 의 칸 번호는 `(k × 31 + 7) % 칸수` 입니다. 처음 칸 수는 **4** 입니다.\n\n'
    '- `put k v`: k 가 있으면 값만 v 로 바꿉니다. 없으면 새로 넣습니다. **새로 넣은 직후** 값의 수가 `칸수 × 3 / 4` 를 **넘으면** 칸 수를 두 배로 하고 모든 열쇠를 새 칸에 다시 놓습니다.\n'
    '- `get k`: 값을 한 줄에 출력합니다. 없으면 `-` 를 출력합니다.\n- `del k`: 있으면 지웁니다. 칸 수는 줄이지 않습니다.\n\n'
    '명령이 끝나면 마지막 줄에 `buckets B keys N moved M longest L` 을 출력하세요. M 은 재해시하면서 다시 놓은 열쇠 수의 합(방금 넣은 열쇠도 셈), L 은 끝났을 때 한 칸에 든 열쇠 수의 최댓값(열쇠가 없으면 0)입니다.'
    '\n\n입력 크기: 명령은 160,000줄까지',
    '칸마다 작은 목록(또는 작은 사전)을 두고, 찾을 때는 그 칸만 봅니다. 칸 수가 바뀌면 칸 번호 식의 나머지가 달라지니 모든 열쇠의 칸을 다시 구해야 합니다. "넘으면" 이므로 4칸에서 세 개째는 그대로이고 네 개째에 늘어납니다.',
    r'''
import sys

def main():
    lines = sys.stdin.read().split('\n')
    if not any(lines):
        return
    size, count, moved = 4, 0, 0
    table = [[] for _ in range(size)]
    out = []
    for line in lines:
        f = line.split()
        if not f:
            continue
        k = int(f[1])
        chain = table[(k * 31 + 7) % size]
        at = next((i for i, item in enumerate(chain) if item[0] == k), -1)
        if f[0] == 'get':
            out.append(chain[at][1] if at >= 0 else '-')
        elif f[0] == 'del':
            if at >= 0:
                chain.pop(at)
                count -= 1
        elif at >= 0:
            chain[at] = (k, f[2])
        else:
            chain.append((k, f[2]))
            count += 1
            if count * 4 > size * 3:
                size *= 2
                bigger = [[] for _ in range(size)]
                for old in table:
                    for item in old:
                        bigger[(item[0] * 31 + 7) % size].append(item)
                table = bigger
                moved += count
    longest = max(len(chain) for chain in table)
    out.append(f'buckets {size} keys {count} moved {moved} longest {longest}')
    print('\n'.join(out))

main()
''',
    '적재율이 0.75 를 넘지 않게 지키므로 칸 하나는 평균 한 개가 안 되고, 찾기·넣기·지우기가 평균 O(1)\nmoved 를 넣은 수로 나눠 보면 열쇠 하나가 평균 두 번 안팎만 옮겨진다(두 배씩 늘리기의 상각 비용)\n나눗셈 대신 count*4 > size*3 으로 비교해 소수 오차를 피한다',
    'put 1 web\nput 5 db\nput 9 api\nget 5\nput 13 mq\nput 5 db2\nget 5\ndel 1\nget 1\n',
    r'''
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
def big(): return gen(random.Random(6), 160000, 60000)
''', r'''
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
''', why='네 개째인 13 을 넣은 직후 4 > 3 이라 칸이 8 로 늘고 열쇠 4개를 다시 놓습니다. 1 을 지워 3개가 남습니다',
    starter="import sys\n\nlines = sys.stdin.read().split('\\n')\n# 여기에 풀이를 쓰세요\n")

if __name__ == '__main__':
    preview(b)
