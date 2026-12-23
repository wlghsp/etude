import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1339: 알고리즘 단원 204(재귀·분할 정복) 첫 실습 3개. 이론 1320 과 실습 1754 사이.
# 겹침: 1320:4 는 거듭제곱 빈칸 퀴즈, 여기는 직접 쓰고 곱한 횟수까지 센다. 하노이·중첩 목록은 다른 세트에 없다.
b = SetBuilder(1339, '재귀 첫 실습: 중첩 목록, 하노이의 탑, 반씩 줄이는 거듭제곱',
               '자기 자신을 부르는 함수를 직접 써 봅니다. 목록 안에 목록이 든 자료를 끝까지 더하고, 하노이의 탑을 옮기는 순서를 구하고, 거듭제곱을 반씩 줄여 곱셈 횟수를 줄입니다. 나머지는 써 두었으니 재귀 함수의 몸통만 채우면 됩니다.',
               'linux', '알고리즘', 204, 204, '🪆',
               [{"title": "Wikipedia: Recursion (computer science)", "url": "https://en.wikipedia.org/wiki/Recursion_(computer_science)"}], 1339)
b.use_case = '폴더 안의 폴더, JSON 안의 JSON 처럼 깊이를 미리 알 수 없는 자료를 짧은 함수 하나로 처리할 수 있어요.'

fn(b, 'nested_sum', '목록 안의 목록 더하기', 'items',
    r'''
정수와 리스트가 섞인 리스트 `items` 가 있습니다. 리스트 안에 또 리스트가 들어갈 수 있습니다. **모든 수의 합**과 **깊이**를 `[합, 깊이]` 로 반환하세요.

깊이는 대괄호가 가장 많이 겹친 수입니다. `[1, 2]` 와 빈 리스트 `[]` 는 1, `[1, [2]]` 는 2 입니다.
''', r'''
정수는 1,000개 이하(음수도 있음), 깊이는 50 이하
''',
    [([3, [4, 5, [6]], [], 7],),
     ([1, [2]],)],
    ['3 + 4 + 5 + 6 + 7 = `25` 이고, 6 이 대괄호 세 겹 안에 있어 깊이는 `3` 입니다.',
     '1 + 2 = `3` 이고 깊이는 `2` 입니다.'],
    '`isinstance(x, list)` 는 x 가 리스트면 `True` 입니다. 리스트를 만나면 **같은 함수** `solution(x)` 에 맡겨 그 안의 합과 깊이를 돌려받으세요. 지금 리스트의 깊이는 안쪽 깊이보다 1 큽니다. 이 부분은 마지막 줄에 써 두었습니다.',
    r'''
def solution(items):
    total = 0
    deepest = 0                        # 안에 든 리스트들의 깊이 중 가장 큰 값
    for x in items:
        #< x 가 리스트면 solution(x) 에 맡기고, 수면 total 에 더하기 | pass
        if isinstance(x, list):
            s, d = solution(x)
            total += s
            deepest = max(deepest, d)
        else:
            total += x
        #>
    return [total, deepest + 1]
''', r'''
수마다, 목록마다 한 번씩만 보므로 O(전체 개수)
끝나는 조건은 "안에 목록이 없는 목록" 이다. 따로 if 로 쓰지 않아도 더 부를 것이 없어 멈춘다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(d, n): return [g(d - 1, n) if d and r.random() < .4 else r.randint(-50, 50) for _ in range(r.randint(0, n))]
    deep = []
    for i in range(49): deep = [deep, i]
    return [json.dumps(x) + '\n' for x in ([], [5], [[[]]], [[1], [2]], deep, [g(3, 4), g(5, 4)], [g(6, 5), 1])]
''',
    read='(json.loads(s),)', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys, re
t = sys.stdin.read().strip()
if t:
    d = m = 0
    for c in t:
        d += (c == '[') - (c == ']'); m = max(m, d)
    print(sum(map(int, re.findall(r'-?\d+', t))), m)
''')

fn(b, 'hanoi', '하노이의 탑', 'n',
    r'''
기둥 A 에 원판 `n` 장이 쌓여 있습니다. 맨 위가 가장 작은 1번, 맨 아래가 가장 큰 n번입니다. 모두 **C 로** 옮기려고 합니다. 한 번에 한 장씩 옮기고, 작은 원판 위에 큰 원판을 놓을 수 없습니다.

가장 적은 횟수로 옮기는 순서를 `[원판, 출발 기둥, 도착 기둥]` 의 리스트로 반환하세요.
''', r'''
1 ≤ `n` ≤ 10
''',
    [(2,),
     (1,)],
    ['- 작은 `1` 번을 `A` 에서 `B` 로 비켜 놓기\n- 큰 `2` 번을 `A` 에서 `C` 로\n- `1` 번을 `B` 에서 `C` 로 얹기',
     '한 장뿐이라 `1` 번을 `A` 에서 `C` 로 바로 옮깁니다.'],
    'n번 원판을 c 로 옮기려면 그 위의 n - 1 장이 먼저 b 에 가 있어야 합니다. 그래서 세 단계입니다. n - 1 장을 a 에서 b 로, n번을 a 에서 c 로(`answer.append([n, a, c])`), 다시 n - 1 장을 b 에서 c 로. n - 1 장을 옮기는 일은 같은 함수 `move` 에 맡깁니다.',
    r'''
def solution(n):
    answer = []

    def move(n, a, b, c):
        """a 에 있는 1~n번 원판을 b 를 거쳐 c 로 옮긴다"""
        if n == 0:
            return
        #< 위의 n-1 장을 비켜 놓고, n번을 옮겨 answer 에 담고, n-1 장을 다시 얹기
        move(n - 1, a, c, b)
        answer.append([n, a, c])
        move(n - 1, b, a, c)
        #>

    move(n, 'A', 'B', 'C')
    return answer
''', r'''
횟수는 f(n) = 2 x f(n-1) + 1 이라 2ⁿ - 1 번이다. 한 장 늘 때마다 두 배가 된다
함수가 어떻게 끝까지 도는지 따라가지 말고 "n-1 장은 제대로 옮겨 준다" 고 믿고 쓰는 것이 재귀를 쓰는 요령이다
''',
    gen=r'''
def cases():
    return ['1\n', '3\n', '4\n', '7\n', '10\n']
''',
    read='(int(t[0]),)', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys
d = sys.stdin.read().split()
if d:
    n = int(d[0]); pos = [0] * (n + 1)
    for i in range(1, 2 ** n):
        k = (i & -i).bit_length()
        step = 2 if (n - k) % 2 == 0 else 1
        print(k, 'ABC'[pos[k]], 'ABC'[(pos[k] + step) % 3]); pos[k] = (pos[k] + step) % 3
''')

fn(b, 'half_power', '반씩 줄이는 거듭제곱', 'a, b',
    r'''
a 를 b 번 곱한 값을 **1000 으로 나눈 나머지**와 **곱셈 횟수**를 `[나머지, 횟수]` 로 반환하세요. 아래 방법 그대로 재귀 함수로 씁니다.

- b 가 0: 답은 1, 곱셈 0번
- b 가 짝수: a 의 b/2 제곱을 구해 **자기 자신과 한 번** 곱하기
- b 가 홀수: a 의 b - 1 제곱을 구해 **a 를 한 번** 곱하기

곱할 때마다 1000 으로 나눈 나머지만 남기세요.
''', r'''
0 ≤ `a` ≤ 10⁹
0 ≤ `b` ≤ 10¹⁸
''',
    [(2, 10),
     (3, 5)],
    ['b 가 10 → 5 → 4 → 2 → 1 → 0 으로 줄어 곱셈은 `5` 번입니다. 2¹⁰ = 1024 를 1000 으로 나눈 나머지는 `24` 입니다.',
     'b 가 5 → 4 → 2 → 1 → 0 으로 줄어 `4` 번이고, 3⁵ = `243` 입니다.'],
    '짝수일 때 `solution(a, b // 2)` 를 **한 번만** 불러 변수에 담고 그 값끼리 곱하세요. 두 번 부르면 줄어드는 것이 없습니다. 돌려받은 횟수에 1 을 더해 돌려줍니다.',
    r'''
def solution(a, b):
    if b == 0:
        return [1, 0]
    #< 짝수와 홀수로 나눠 자기 자신을 부르기 | return [0, 0]
    if b % 2 == 0:
        half, cnt = solution(a, b // 2)
        return [half * half % 1000, cnt + 1]
    rest, cnt = solution(a, b - 1)
    return [rest * a % 1000, cnt + 1]
    #>
''', r'''
두 번 안에 b 가 반으로 줄어 O(log b). b 가 10¹⁸ 이어도 곱셈은 120번이 안 된다
파이썬의 pow(a, b, 1000) 이 같은 일을 한다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    return ['0 0\n', '0 1\n', '1000 2\n', '5 1\n', '2 1000000000000000000\n', ''.join('%d %d\n' % (r.randint(0, 10**9), r.randint(0, 10**r.randint(1, 18))) for _ in range(100))]
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
''',
    read='(int(t[0]), int(t[1]))', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys
t = list(map(int, sys.stdin.read().split()))
for a, b in zip(t[::2], t[1::2]):
    print(pow(a, b, 1000), (b.bit_length() - 1 + bin(b).count('1')) if b else 0)
''')

if __name__ == '__main__':
    preview(b)
