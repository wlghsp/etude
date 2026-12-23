import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn, steps
# 세트 1337: 알고리즘 단원 130 의 맨 앞. O() 표기의 뜻과 메서드 채우기를 처음 가르친다.
# 까닭: 1150 은 첫 문제부터 O(n log n) 을 쓰고 1170 부터는 빈 편집기에서 시작하는데, 두 가지를 가르치는 곳이 없었다.
# 겹침: 1150 은 속도 어림과 재 보기, 여기는 표기의 뜻과 세 가지 자료 모양(목록·기록·표).
b = SetBuilder(1337, '알고리즘 첫걸음: n 과 O() 의 뜻, 목록과 표 훑기',
               '알고리즘을 처음 배우는 분을 위한 세트입니다. n 이 무엇인지, O(n) 이라는 표기가 무엇을 말하고 무엇을 버리는지, 겹친 반복과 이어진 반복이 어떻게 다른지 봅니다. 이어서 이 분야의 코드 문제에 늘 나오는 세 가지 자료(목록, 기록, 표)를 훑어 봅니다. 코드를 대부분 써 두었으니 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 130, 130, '🐣',
               [{"title": "Wikipedia: Big O notation", "url": "https://en.wikipedia.org/wiki/Big_O_notation"}], 1337)
b.use_case = '"이 스크립트는 O(n²) 이라 느리다" 는 말을 알아듣고, 로그나 숫자 목록을 훑어 답을 내는 함수를 직접 쓸 수 있어요.'

b.choice('n 은 무엇일까',
         '알고리즘 이야기에는 늘 **n** 이 나옵니다. n 은 "처리할 데이터의 개수" 입니다. 아래 코드는 줄마다 한 번씩 비교합니다.\n\n```python\nerrors = 0\nfor line in lines:\n    if "ERROR" in line:\n        errors += 1\n```\n\n로그가 1만 줄에서 3만 줄로 늘면 비교 횟수는 어떻게 되나요?',
         '반복문은 줄마다 한 번씩 돕니다.',
         ['1만 번에서 3만 번으로', '1만 번에서 9만 번으로', '1만 번에서 1만 3번으로', '줄 수와 상관없이 1번'], 0,
         '줄 수를 n 이라 하면 비교도 n 번입니다. n 이 3배면 일도 3배입니다. 이렇게 **일의 양이 n 에 비례하는 것**을 `O(n)` 이라 쓰고 "오 엔" 이라 읽습니다. n 은 문제마다 다릅니다. 줄 수일 수도, 서버 수일 수도, 글자 수일 수도 있습니다.')
b.choice('O() 가 버리는 것',
         '어떤 스크립트가 n 줄을 처리할 때 정확히 `3n + 20` 번 계산합니다. 이것을 O() 로 적으면 무엇인가요?',
         'n 이 100만이면 20 은 티가 나지 않습니다. O() 는 n 이 커질 때 **늘어나는 모양**만 적습니다.',
         ['O(n)', 'O(3n + 20)', 'O(n³)', 'O(20)'], 0,
         '작은 항(20)과 앞에 곱한 수(3)는 버립니다. 3배 빠른 컴퓨터를 쓰면 3 은 사라지지만, n 이 10배일 때 일이 10배가 되는 모양은 그대로이기 때문입니다. n 이 얼마든 일이 똑같으면 `O(1)` 이라 씁니다. 사전에서 이름으로 값 하나를 꺼내는 일이 그렇습니다.')
b.choice('이어진 반복과 겹친 반복',
         '목록에 이름이 n 개 있습니다. 두 코드의 일의 양은 각각 얼마인가요?\n\n```python\n# 가\nfor a in names:\n    print(a)\nfor b in names:\n    print(b)\n\n# 나\nfor a in names:\n    for b in names:\n        print(a, b)\n```',
         'n = 10 이라 치고 print 가 몇 번 불리는지 세어 보세요.',
         ['가는 O(n), 나는 O(n²)', '가는 O(n²), 나는 O(n²)', '가는 O(n²), 나는 O(n)', '둘 다 O(n)'], 0,
         'n = 10 이면 가는 10 + 10 = 20번, 나는 10 × 10 = 100번입니다. 이어진 반복은 **더하고**, 겹친 반복은 **곱합니다**. 2n 은 O(n) 이고, n × n 은 O(n²) 입니다. n 이 1만이면 2만 번과 1억 번으로 벌어집니다. 느린 코드를 찾을 때 겹친 반복부터 보는 까닭입니다.')
b.choice('반씩 줄이면',
         '이름이 가나다순으로 놓인 명단 1,000명에서 한 사람을 찾습니다. 가운데를 펴 보고, 찾는 이름이 있을 절반만 남기기를 되풀이하면 최대 몇 번쯤 펴 보나요?',
         '1000, 500, 250, 125 … 이렇게 1명이 남을 때까지 줄여 보세요.',
         ['10번쯤', '1,000번쯤', '500번쯤', '100번쯤'], 0,
         '1000을 2로 10번 나누면 1에 가까워집니다(2¹⁰ = 1024). 이렇게 **반씩 줄이는 횟수**를 `log n` 이라 쓰고, 이 방법은 `O(log n)` 입니다. 명단이 100만 명이어도 20번이면 됩니다. O(n) 과 O(n²) 사이에 있는 `O(n log n)` 은 "n 개에 대해 log n 번씩" 이라는 뜻으로, 정렬이 대표입니다.')
b.choice('메모리도 센다',
         '100GB 로그에서 오류 줄 수를 셉니다. 두 방법에 대한 설명으로 맞는 것은 무엇인가요?\n\n```python\n# 가\nlines = f.readlines()\nprint(sum("ERROR" in x for x in lines))\n\n# 나\nprint(sum("ERROR" in x for x in f))\n```',
         '가는 모든 줄을 목록에 담은 뒤에 셉니다.',
         ['시간은 둘 다 O(n), 메모리는 나만 O(1)', '가는 O(n) 시간, 나는 O(1) 시간', '메모리는 둘 다 O(n) 이다', '나는 줄마다 파일을 처음부터 다시 읽는다'], 0,
         '둘 다 n 줄을 한 번씩 봅니다. 다른 것은 **메모리**입니다. 가는 줄을 모두 들고 있어 n 에 비례하고, 나는 한 줄씩 보고 버려 줄 수와 거의 상관없습니다. 시간의 O() 와 구분해 "공간 복잡도" 라 부릅니다. 이 분야의 문제들은 입력이 메모리에 들어가는 크기라 리스트로 통째로 받습니다.')
b.fill('메서드 채우기',
       '코드 문제에는 `class Solution` 과 그 안의 함수(메서드)가 미리 적혀 있습니다. 첫 두 줄은 그대로 두고 안쪽만 씁니다. 자료는 `self` 다음의 **인자**로 들어오고, 답은 화면에 찍지 않고 **돌려줍니다(반환)**. `nums: list[int]` 는 `nums` 가 정수 리스트라는 표시이고, `-> int` 는 정수를 돌려준다는 표시입니다.\n\n수가 든 리스트 `nums` 에서 10보다 큰 수가 몇 개인지 반환하도록 빈칸을 채우세요.',
       '`nums` 에는 이미 수가 들어 있어 따로 읽거나 바꿀 것이 없습니다. 마지막 줄은 센 값을 함수를 부른 쪽에 돌려줍니다.',
       'class Solution:\n    def countBig(self, nums: list[int]) -> int:\n        count = 0\n        for x in {0}:\n            if x > 10:\n                count += 1\n        {1} count',
       ['nums', 'return', 'print', 'input()', 'count'], [0, 1],
       '채점은 함수가 돌려준 값을 답과 견줍니다. `print` 로 찍기만 하면 함수는 `None` 을 돌려주니 틀립니다. 대신 `print` 는 중간값을 확인할 때 마음껏 써도 됩니다. `return` 은 만나는 즉시 함수를 끝내므로 `for` 안에 들여 쓰면 첫 바퀴에서 끝나 버립니다.')
steps(b, '문제를 받았을 때',
      '코드 문제를 풀 때의 순서대로 놓으세요. 문제를 제대로 읽었는지부터 확인한 다음에 방법을 정한다고 합시다.',
      '코드를 쓰기 전에 할 일과 쓴 뒤에 할 일을 먼저 나눠 보세요.',
      ['예시를 손으로 풀어 답이 같은지 본다', '입력 크기에 맞는 방법을 정한다', '정한 방법으로 코드를 쓴다', '예시로 실행해 답을 견준다', '예시가 맞으면 빈 목록이나 하나뿐인 목록도 확인한다'],
      '예시를 손으로 풀면 문제를 잘못 읽은 것을 먼저 알아챕니다. 크기 어림은 헛수고를 줄입니다. n 이 1,000이면 O(n²) 도 100만 번이라 괜찮지만 10만이면 100억 번이라 다른 방법이 필요합니다. 숨은 테스트에서 틀리는 까닭은 대개 마지막 단계의 **경계**입니다.')

fn(b, 'read_numbers', '목록 훑기: 합과 가장 큰 값', 'usage',
    r'''
서버들의 메모리 사용량(MB)이 리스트 `usage` 에 들어 있습니다. **합**과 **가장 큰 값**을 `[합, 가장 큰 값]` 으로 반환하세요.

대부분 써 두었습니다. 반복문 안에서 두 변수를 고치는 부분만 채우면 됩니다.
''', r'''
1 ≤ `usage` 의 길이 ≤ 1,000
0 ≤ 사용량 ≤ 100,000
''',
    [([512, 2048, 1024, 256],),
     ([70],)],
    ['512 + 2048 + 1024 + 256 = `3840` 이고, 가장 큰 값은 `2048` 입니다.',
     '하나뿐이면 합도 가장 큰 값도 `70` 입니다.'],
    '`total` 에는 값을 더하고, 지금 값이 `biggest` 보다 크면 `biggest` 를 그 값으로 바꾸세요. 편집기의 "코드 실행" 으로 예시를 먼저 돌려 볼 수 있습니다.',
    r'''
def solution(usage):
    total = 0
    biggest = usage[0]
    for x in usage:
        #< x 를 total 에 더하고, 더 크면 biggest 를 바꾸기 | pass
        total += x
        if x > biggest:
            biggest = x
        #>
    return [total, biggest]
''', r'''
한 번 훑으므로 O(n)
파이썬에는 sum(nums) 와 max(nums) 가 있다. 안에서는 똑같이 한 번 훑는다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    return ['1\n0\n', '2\n5 5\n', '3\n9 1 2\n'] + ['%d\n%s\n' % (n, ' '.join(str(r.randint(0, 100000)) for _ in range(n))) for n in (7, 50, 1000)]
''',
    read='(I(t[1:]),)', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d: print(sum(d[1:]), max(d[1:]))
''')

fn(b, 'read_lines', '기록 훑기: 한도를 넘은 서버', 'servers',
    r'''
`servers` 의 각 원소는 `[이름, 사용률]` 입니다. 사용률이 **80 이상**인 서버의 이름을 나온 순서대로 리스트에 담아 반환하세요.

기록 하나에 값이 두 개 들어 있는 목록을 다루는 연습입니다.
''', r'''
0 ≤ `servers` 의 길이 ≤ 1,000
0 ≤ 사용률 ≤ 100 (정수)
''',
    [([['web1', 91], ['web2', 45], ['db1', 80], ['cache1', 9]],),
     ([['web1', 79]],)],
    ['91 인 `web1` 과 80 인 `db1` 이 80 이상입니다.',
     '79 는 80 보다 작으니 담을 이름이 없어 빈 리스트입니다.'],
    '`for name, used in servers` 는 원소 하나를 이름과 사용률로 나눠 받습니다. `used` 를 80 과 견줘, 맞으면 `answer.append(name)` 으로 담으세요. 80 도 들어가니 `>=` 입니다.',
    r'''
def solution(servers):
    answer = []
    for name, used in servers:
        #< 사용률이 80 이상이면 이름을 answer 에 담기 | pass
        if used >= 80:
            answer.append(name)
        #>
    return answer
''', r'''
한 번 훑으므로 O(n)
원소가 [이름, 사용률] 이면 for 문에서 바로 두 변수로 나눠 받을 수 있다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    return ['a 80\n', 'a 79\n', 'a 9\nb 100\nc 8\n'] + [''.join('s%d %d\n' % (i, r.randint(0, 100)) for i in range(n)) for n in (10, 100, 1000)]
''',
    read='([[p[0], int(p[1])] for p in map(str.split, L)],)', show='"\\n".join(map(str, r))', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        t = sys.stdin.read().split()
        if t:
            hot = [a for a, b in zip(t[::2], t[1::2]) if float(b) > 79.5]
            print(*hot, len(hot), sep='\n')
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

fn(b, 'read_table', '표 훑기: 서버마다, 시간마다 합', 'grid',
    r'''
서버마다 시간대별 요청 수가 표 `grid` 에 들어 있습니다. `grid[i][j]` 는 서버 i 의 시간대 j 요청 수입니다.

**서버마다 합**과 **시간대마다 합**을 `[서버마다 합, 시간대마다 합]` 으로 반환하세요.
''', r'''
1 ≤ 서버 수, 시간대 수 ≤ 100
0 ≤ 요청 수 ≤ 1,000
''',
    [([[10, 20, 30], [1, 2, 3]],),
     ([[5], [7]],)],
    ['- 서버마다: 10 + 20 + 30 = `60`, 1 + 2 + 3 = `6`\n- 시간대마다: 10 + 1 = `11`, 20 + 2 = `22`, 30 + 3 = `33`',
     '시간대가 하나뿐이라 서버마다 합은 `5`, `7` 그대로이고, 시간대 합은 `12` 입니다.'],
    '바깥 반복은 줄 i, 안쪽 반복은 칸 j 입니다. 값 하나 `grid[i][j]` 는 서버 i 의 합에도, 시간대 j 의 합에도 들어갑니다.',
    r'''
def solution(grid):
    r, c = len(grid), len(grid[0])
    row_sum = [0] * r
    col_sum = [0] * c
    #< 모든 칸을 돌며 grid[i][j] 를 row_sum[i] 와 col_sum[j] 에 더하기
    for i in range(r):
        for j in range(c):
            row_sum[i] += grid[i][j]
            col_sum[j] += grid[i][j]
    #>
    return [row_sum, col_sum]
''', r'''
칸이 r x c 개이고 칸마다 한 번 보므로 O(r x c). 겹친 반복이지만 데이터 개수만큼만 일한다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(a, b): return '%d %d\n' % (a, b) + ''.join(' '.join(str(r.randint(0, 1000)) for _ in range(b)) + '\n' for _ in range(a))
    return ['1 1\n0\n', g(1, 5), g(5, 1), g(3, 4), g(100, 100)]
''',
    read='(lambda c, v: ([v[i:i + c] for i in range(0, len(v), c)],))(int(t[1]), I(t[2:]))', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys
l = [list(map(int, x.split())) for x in sys.stdin.read().splitlines()]
if l:
    print(*[sum(x) for x in l[1:]])
    print(*[sum(x) for x in zip(*l[1:])])
''')

if __name__ == '__main__':
    preview(b)
