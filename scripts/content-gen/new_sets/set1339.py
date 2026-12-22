import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1339: 알고리즘 단원 204(재귀·분할 정복) 첫 실습 3개. 이론 1320 과 실습 1754 사이.
# 겹침: 1320:4 는 거듭제곱 빈칸 퀴즈, 여기는 직접 쓰고 곱한 횟수까지 센다. 하노이·중첩 목록은 다른 세트에 없다.
b = SetBuilder(1339, '재귀 첫 실습: 중첩 목록, 하노이의 탑, 반씩 줄이는 거듭제곱',
               '자기 자신을 부르는 함수를 직접 써 봅니다. 목록 안에 목록이 든 자료를 끝까지 더하고, 하노이의 탑을 옮기는 순서를 찍고, 거듭제곱을 반씩 줄여 곱셈 횟수를 줄입니다. 입력을 읽는 코드는 써 두었으니 재귀 함수의 몸통만 채우면 됩니다.',
               'linux', '알고리즘', 204, 204, '🪆',
               [{"title": "Wikipedia: Recursion (computer science)", "url": "https://en.wikipedia.org/wiki/Recursion_(computer_science)"}], 1339)
b.use_case = '폴더 안의 폴더, JSON 안의 JSON 처럼 깊이를 미리 알 수 없는 자료를 짧은 함수 하나로 처리할 수 있어요.'

first(b, chk, 'nested_sum', '목록 안의 목록 더하기',
      '정수와 목록이 섞인 목록이 한 줄에 주어집니다. 목록 안에 또 목록이 들어갈 수 있습니다. **모든 수의 합**과 **가장 깊은 곳의 깊이**를 빈칸으로 띄워 출력하세요. 깊이는 대괄호가 겹친 수입니다. `[1, 2]` 는 1, `[1, [2]]` 는 2, 빈 목록 `[]` 도 1 입니다.\n\n입력 크기: 정수 1,000개 이하(음수도 있음), 깊이 50 이하',
      '`isinstance(x, list)` 는 x 가 목록이면 `True` 입니다. 목록을 하나씩 보며 수면 더하고, 목록이면 **같은 함수**에 맡겨 그 안의 합과 깊이를 돌려받으세요. 안쪽 깊이보다 지금 목록의 깊이가 1 큽니다. 안에 목록이 없으면 깊이는 1 입니다.',
      '''
import sys, json

def walk(items):
    """목록 items 의 (모든 수의 합, 깊이) 를 돌려준다"""
    total = 0
    deepest = 0                        # 안에 든 목록들의 깊이 중 가장 큰 값
    for x in items:
        #< x 가 목록이면 walk(x) 에 맡기고, 수면 total 에 더하기 | pass
        if isinstance(x, list):
            s, d = walk(x)
            total += s
            deepest = max(deepest, d)
        else:
            total += x
        #>
    return total, deepest + 1

def main():
    text = sys.stdin.read().strip()
    if not text:
        return
    print(*walk(json.loads(text)))

main()
''',
      '수마다, 목록마다 한 번씩만 보므로 O(전체 개수)\n끝나는 조건은 "안에 목록이 없는 목록" 이다. 따로 if 로 쓰지 않아도 더 부를 것이 없어 멈춘다',
      '[3, [4, 5, [6]], [], 7]\n',
      '''
def cases():
    r = random.Random(1)
    def g(d, n): return [g(d - 1, n) if d and r.random() < .4 else r.randint(-50, 50) for _ in range(r.randint(0, n))]
    deep = []
    for i in range(49): deep = [deep, i]
    return [json.dumps(x) + '\\n' for x in ([], [5], [[[]]], [[1], [2]], deep, [g(3, 4), g(5, 4)], [g(6, 5), 1])]
''',
      '''
import sys, re
t = sys.stdin.read().strip()
if t:
    d = m = 0
    for c in t:
        d += (c == '[') - (c == ']'); m = max(m, d)
    print(sum(map(int, re.findall(r'-?\\d+', t))), m)
''', why='3 + 4 + 5 + 6 + 7 = 25 이고, 6 은 대괄호 세 겹 안에 있습니다')

first(b, chk, 'hanoi', '하노이의 탑',
      '기둥 A 에 원판 n 장이 큰 것부터 쌓여 있습니다(맨 위가 가장 작은 1번). 모두 **C 로** 옮깁니다. 한 번에 한 장씩, 작은 원판 위에 큰 원판을 놓지 않고 옮깁니다.\n\n가장 적은 횟수로 옮기는 순서를 한 줄에 하나씩 `원판 출발 도착` 으로 출력하세요.\n\n입력은 n 하나입니다.\n\n입력 크기: 1 ≤ n ≤ 10',
      'n번 원판을 C 로 옮기려면 그 위의 n - 1 장이 먼저 B 에 가 있어야 합니다. 그래서 세 단계입니다. n - 1 장을 `a → b`, n번을 `a → c`, 다시 n - 1 장을 `b → c`. n - 1 장을 옮기는 일은 같은 함수에 맡깁니다. n 이 0 이면 할 일이 없습니다.',
      '''
import sys

def move(n, a, b, c):
    """a 에 있는 1~n번 원판을 b 를 거쳐 c 로 옮긴다"""
    if n == 0:
        return
    #< 위의 n-1 장을 비켜 놓고, n번을 옮기고, n-1 장을 다시 얹기
    move(n - 1, a, c, b)
    print(n, a, c)
    move(n - 1, b, a, c)
    #>

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    move(int(data[0]), 'A', 'B', 'C')

main()
''',
      '횟수는 f(n) = 2 x f(n-1) + 1 이라 2ⁿ - 1 번이다. 한 장 늘 때마다 두 배가 된다\n함수가 어떻게 끝까지 도는지 따라가지 말고 "n-1 장은 제대로 옮겨 준다" 고 믿고 쓰는 것이 재귀를 쓰는 요령이다',
      '2\n',
      '''
def cases():
    return ['1\\n', '3\\n', '4\\n', '7\\n', '10\\n']
''',
      '''
import sys
d = sys.stdin.read().split()
if d:
    n = int(d[0]); pos = [0] * (n + 1)
    for i in range(1, 2 ** n):
        k = (i & -i).bit_length()
        step = 2 if (n - k) % 2 == 0 else 1
        print(k, 'ABC'[pos[k]], 'ABC'[(pos[k] + step) % 3]); pos[k] = (pos[k] + step) % 3
''', why='1번을 B 로 비켜 놓고, 2번을 C 로, 1번을 다시 C 로 옮깁니다')

first(b, chk, 'half_power', '반씩 줄이는 거듭제곱',
      '줄마다 `a b` 가 주어집니다. a 를 b 번 곱한 값을 **1000 으로 나눈 나머지**와 **곱셈 횟수**를 빈칸으로 띄워 출력하세요. 다음 방법 그대로 재귀 함수로 씁니다.\n\n- b 가 0 이면 답은 1 이고 곱셈은 0번\n- b 가 짝수면 a 의 b/2 제곱을 구해 **자기 자신과 한 번** 곱하기\n- b 가 홀수면 a 의 b - 1 제곱을 구해 **a 를 한 번** 곱하기\n\n곱할 때마다 1000 으로 나눈 나머지만 남기세요.\n\n입력 크기: 100줄 이하, 0 ≤ a ≤ 10⁹, 0 ≤ b ≤ 10¹⁸',
      '짝수일 때 `power(a, b // 2)` 를 **한 번만** 불러 변수에 담고 그 값끼리 곱하세요. 두 번 부르면 줄어드는 것이 없습니다. 돌려받은 횟수에 1 을 더해 돌려줍니다.',
      '''
import sys

def power(a, b):
    """(a 의 b 제곱을 1000 으로 나눈 나머지, 곱셈 횟수)"""
    if b == 0:
        return 1, 0
    #< 짝수와 홀수로 나눠 자기 자신을 부르기 | return 0, 0
    if b % 2 == 0:
        half, cnt = power(a, b // 2)
        return half * half % 1000, cnt + 1
    rest, cnt = power(a, b - 1)
    return rest * a % 1000, cnt + 1
    #>

def main():
    for line in sys.stdin.read().splitlines():
        a, b = map(int, line.split())
        print(*power(a, b))

main()
''',
      '두 번 안에 b 가 반으로 줄어 O(log b). b 가 10¹⁸ 이어도 곱셈은 120번이 안 된다\n파이썬의 pow(a, b, 1000) 이 같은 일을 한다',
      '2 10\n3 5\n7 0\n',
      '''
def cases():
    r = random.Random(3)
    return ['0 0\\n', '0 1\\n', '1000 2\\n', '5 1\\n', '2 1000000000000000000\\n', ''.join('%d %d\\n' % (r.randint(0, 10**9), r.randint(0, 10**r.randint(1, 18))) for _ in range(100))]
''',
      '''
import sys
t = list(map(int, sys.stdin.read().split()))
for a, b in zip(t[::2], t[1::2]):
    print(pow(a, b, 1000), (b.bit_length() - 1 + bin(b).count('1')) if b else 0)
''', why='2¹⁰ = 1024 라 24 이고, 10 → 5 → 4 → 2 → 1 → 0 으로 줄어 다섯 번 곱합니다. 3⁵ = 243 은 네 번입니다')

if __name__ == '__main__':
    preview(b)
