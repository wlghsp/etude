import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1340: 알고리즘 단원 205(완전 탐색·백트래킹) 첫 실습 3개. 이론 1321 과 실습 1755 사이.
# 겹침: 1338 all_subsets 는 비트로 모든 부분집합, 여기는 고르고 들어가고 되돌리는 재귀. 1755 는 규칙·합·예산이 붙은 응용.
b = SetBuilder(1340, '백트래킹 첫 실습: 고르고, 들어가고, 되돌리기',
               '모든 경우를 빠짐없이, 겹치지 않게 만드는 코드를 처음부터 써 봅니다. n 개에서 k 개를 고르는 조합, 짝이 맞는 괄호 문자열, 비용이 가장 적은 순서를 같은 뼈대 하나로 만듭니다. 나머지는 써 두었으니 재귀의 가운데 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 205, 205, '🧭',
               [{"title": "Wikipedia: Backtracking", "url": "https://en.wikipedia.org/wiki/Backtracking"}], 1340)
b.use_case = '점검 조합이나 배포 순서처럼 경우가 많지 않은 문제를, 빠뜨린 경우 없이 모두 만들어 비교할 수 있어요.'

fn(b, 'pick_k', 'n 명에서 k 명 고르기', 'names, k',
    r'''
당번 후보 `names` 에서 `k` 명을 고르는 **모든 조합**을 반환하세요. 고르는 순서는 상관없으니 kim·lee 와 lee·kim 은 같은 조합입니다.

조합 안의 이름은 `names` 에 나온 순서대로 놓고, 앞 사람을 먼저 고르는 조합부터 담습니다.
''', r'''
1 ≤ `k` ≤ `names` 의 길이 ≤ 12
''',
    [(['kim', 'lee', 'park'], 2),
     (['kim', 'lee'], 1)],
    ['`kim` 과 `lee`, `kim` 과 `park`, `lee` 와 `park` 순서로 세 가지입니다.',
     '한 명씩 `kim`, `lee` 두 가지입니다.'],
    '`start` 부터 뒤의 사람만 고르면 같은 조합이 두 번 나오지 않습니다. i번을 고르면 다음은 `i + 1` 부터 봅니다. 고르기(`append`), 들어가기(`go`), 되돌리기(`pop`) 세 줄이 한 묶음입니다.',
    r'''
def solution(names, k):
    answer = []
    picked = []

    def go(start):
        if len(picked) == k:            # 다 골랐으면 담기
            answer.append(picked[:])
            return
        for i in range(start, len(names)):
            #< i번을 고르고, 그 뒤에서 더 고르러 들어가고, 되돌리기 | pass
            picked.append(names[i])
            go(i + 1)
            picked.pop()
            #>

    go(0)
    return answer
''', r'''
되돌리기를 빠뜨리면 picked 가 계속 길어져 첫 조합 뒤부터 틀린다
파이썬의 itertools.combinations(names, k) 가 같은 순서로 만들어 준다
''',
    gen=r'''
def cases():
    return ['1\na\n', '1\nb a c\n', '3\nx y z\n', '3\ne d c b a\n', '6\n' + ' '.join('p%d' % i for i in range(12)) + '\n']
''',
    read='(t[1:], int(t[0]))', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys
from itertools import combinations
d = sys.stdin.read().split()
if d:
    for c in combinations(d[1:], int(d[0])): print(*c)
''')

fn(b, 'brackets', '짝이 맞는 괄호 모두 만들기', 'n',
    r'''
여는 괄호 `n` 개와 닫는 괄호 `n` 개로 만들 수 있는 **짝이 맞는 문자열**을 모두 반환하세요. 앞에서부터 어디까지 잘라 봐도 닫는 괄호가 여는 괄호보다 많으면 안 됩니다.

같은 자리에 `(` 를 놓는 것이 `)` 를 놓는 것보다 앞에 옵니다. 다 만든 뒤에 걸러 내지 말고, **놓을 수 없는 글자는 처음부터 놓지 마세요**.
''', r'''
1 ≤ `n` ≤ 9
''',
    [(3,),
     (1,)],
    ['여는 괄호를 많이 앞세운 `((()))` 부터 `(()())`, `(())()`, `()(())`, `()()()` 까지 다섯 가지입니다.',
     '`()` 하나뿐입니다. `)(` 는 닫는 괄호가 먼저 나와 안 됩니다.'],
    '지금까지 놓은 여는 괄호 수 `opened` 와 닫는 괄호 수 `closed` 를 들고 다닙니다. 여는 괄호는 `opened < n` 일 때, 닫는 괄호는 `closed < opened` 일 때만 놓을 수 있습니다.',
    r'''
def solution(n):
    answer = []

    def go(text, opened, closed):
        if len(text) == 2 * n:
            answer.append(text)
            return
        #< 놓을 수 있는 글자마다 하나 붙여서 들어가기
        if opened < n:
            go(text + '(', opened + 1, closed)
        if closed < opened:
            go(text + ')', opened, closed + 1)
        #>

    go('', 0, 0)
    return answer
''', r'''
글자를 붙인 새 문자열을 넘기므로 되돌릴 것이 없다. 목록을 고쳐 가며 쓰면 pop 이 필요하다
n = 9 이면 문자열은 2¹⁸ = 262,144 개지만 짝이 맞는 것은 4,862 개다. 막힌 가지를 일찍 자르면 그만큼 덜 본다
''',
    gen=r'''
def cases():
    return ['1\n', '2\n', '4\n', '6\n', '9\n']
''',
    read='(int(t[0]),)', show='"\\n".join(map(str, r))', big=False,
    brute=r'''
import sys
from itertools import product
d = sys.stdin.read().split()
if d:
    for t in product('()', repeat=2 * int(d[0])):
        s = ''.join(t); x = s
        while '()' in x: x = x.replace('()', '')
        if not x: print(s)
''')

fn(b, 'best_order', '가장 싼 작업 순서', 'cost',
    r'''
작업 n 개를 모두 한 번씩 합니다. 작업 i 바로 다음에 작업 j 를 하면 장비를 바꾸는 비용 `cost[i][j]` 가 듭니다. 첫 작업은 비용 없이 시작합니다.

순서를 잘 정했을 때 **비용 합의 최솟값**을 반환하세요.
''', r'''
1 ≤ n ≤ 7
0 ≤ 비용 ≤ 100
''',
    [([[0, 5, 2], [4, 0, 9], [7, 1, 0]],),
     ([[0, 3], [8, 0]],)],
    ['0 → 2 → 1 순서로 하면 2 + 1 = **3** 입니다. 다른 순서는 모두 이보다 비쌉니다. 예를 들어 0 → 1 → 2 는 5 + 9 = 14 입니다.',
     '0 → 1 은 3, 1 → 0 은 8 이라 **3** 입니다.'],
    '아직 하지 않은 작업을 하나 골라 `order` 에 넣고 `used` 에 표시한 뒤 `go(spent + step)` 으로 들어갑니다. 돌아오면 넣은 것과 표시한 것을 **둘 다** 되돌려야 다음 작업을 골라 볼 수 있습니다.',
    r'''
def solution(cost):
    n = len(cost)
    best = 10 ** 9                     # 지금까지 가장 싼 비용
    order, used = [], [False] * n

    def go(spent):
        nonlocal best
        if spent >= best:              # 이미 진 가지는 그만
            return
        if len(order) == n:
            best = spent
            return
        for j in range(n):
            if used[j]:
                continue
            step = cost[order[-1]][j] if order else 0
            #< j 를 순서에 넣고 표시하고, 들어갔다가, 둘 다 되돌리기 | pass
            order.append(j)
            used[j] = True
            go(spent + step)
            used[j] = False
            order.pop()
            #>

    go(0)
    return best
''', r'''
순서는 n! 가지라 7개면 5,040, 10개면 약 360만, 15개면 1조를 넘는다. 15개쯤부터는 비트마스크 동적 계획법을 쓴다
order[:] 로 복사해 두지 않으면 뒤에서 되돌릴 때 적어 둔 답도 함께 바뀐다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n, m): return '%d\n' % n + ''.join(' '.join(str(0 if i == j else r.randint(0, m)) for j in range(n)) + '\n' for i in range(n))
    return ['1\n0\n', '2\n0 3\n3 0\n', '3\n0 0 0\n0 0 0\n0 0 0\n', g(4, 3), g(5, 9), g(6, 2), g(7, 100), g(7, 100)]
''',
    read='(lambda n, v: ([v[i:i + n] for i in range(0, n * n, n)],))(int(t[0]), I(t[1:]))', show='str(r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        from itertools import permutations
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n = d[0]
            c, p = min((sum(d[1 + a * n + b] for a, b in zip(p, p[1:])), p) for p in permutations(range(n)))
            print(c); print(*p)
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split()[0]
''')

if __name__ == '__main__':
    preview(b)
