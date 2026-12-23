import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1349: 알고리즘 단원 201(정렬의 속) 첫 실습 3개. 이론 1317 과 실습 1751 사이.
# 겹침: 1751 은 버블 바퀴 수·계수 정렬 자리·힙 만들기, 1302:3 은 병합하며 뒤바뀐 쌍 세기(빈칸). 여기는 삽입·병합·나누기 한 단계씩.
b = SetBuilder(1349, '정렬의 속 첫 실습: 끼워 넣기, 두 줄 합치기, 기준으로 나누기',
               '정렬 알고리즘 셋의 핵심 단계를 손으로 만듭니다. 앞쪽을 정렬된 채로 유지하며 하나씩 끼워 넣는 삽입 정렬, 정렬된 두 줄을 한 번에 훑어 합치는 병합, 기준값으로 작은 쪽과 큰 쪽을 가르는 퀵 정렬의 나누기입니다. `sort` 를 부르지 않고 몇 줄만 채워 봅니다.',
               'linux', '알고리즘', 201, 201, '🃏',
               [{"title": "Wikipedia: Insertion sort", "url": "https://en.wikipedia.org/wiki/Insertion_sort"},
                {"title": "Wikipedia: Merge sort", "url": "https://en.wikipedia.org/wiki/Merge_sort"},
                {"title": "Wikipedia: Quicksort", "url": "https://en.wikipedia.org/wiki/Quicksort"}], 1349)
b.use_case = '정렬이 끝난 파일 두 개를 한 번에 합치거나, 정렬이 갑자기 느려진 까닭을 설명할 수 있어요.'

fn(b, 'insertion', '하나씩 끼워 넣기', 'nums',
    r'''
손에 든 카드를 정리하듯, 앞쪽은 늘 정렬된 채로 두고 다음 값을 알맞은 자리에 끼웁니다. `nums` 를 이렇게 작은 것부터 정렬할 때, 값을 **오른쪽으로 한 칸 민 횟수**의 합을 반환하세요.

끼울 값보다 **큰 값만** 밀고, 같은 값은 밀지 않습니다.
''', r'''
1 ≤ `nums` 의 길이 ≤ 100
''',
    [([5, 2, 4, 1],),
     ([1, 2, 2],)],
    ['- 2 를 끼우며 5 를 밀어 1번: 2, 5, 4, 1\n- 4 를 끼우며 5 를 밀어 1번: 2, 4, 5, 1\n- 1 을 끼우며 셋을 모두 밀어 3번: 1, 2, 4, 5\n\n1 + 1 + 3 = **5** 입니다.',
     '이미 정렬되어 있어 **0** 번입니다.'],
    '끼울 값을 `x` 에 빼 두고, 왼쪽 칸 `a[j-1]` 이 x 보다 **클 동안** 한 칸 오른쪽으로 옮기며 j 를 줄입니다. 멈춘 자리 j 에 x 를 놓습니다. 같은 값은 밀지 않아야 원래 순서가 지켜집니다.',
    r'''
def solution(nums):
    a = nums[:]
    moved = 0
    for i in range(1, len(a)):
        x, j = a[i], i
        #< x 보다 큰 값을 한 칸씩 오른쪽으로 밀며 세고, 멈춘 자리에 x 놓기
        while j > 0 and a[j - 1] > x:
            a[j] = a[j - 1]
            j -= 1
            moved += 1
        a[j] = x
        #>
    return moved
''', r'''
최악 O(n²). 하지만 거의 정렬된 목록이면 미는 일이 적어 O(n) 에 가깝다. 파이썬의 정렬도 짧은 조각에는 끼워 넣기를 쓴다
민 횟수는 "순서가 뒤집힌 쌍의 수" 와 같다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(n, m): return '%d\n%s\n' % (n, ' '.join(str(r.randint(-m, m)) for _ in range(n)))
    return ['1\n9\n', '2\n2 1\n', '3\n1 2 3\n', '5\n5 4 3 2 1\n', '4\n2 2 1 2\n', g(10, 5), g(30, 1000), g(100, 50)]
''',
    read='(I(t[1:]),)', show='str(r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            a = d[1:]; n = d[0]
            for i in range(1, n): print(*sorted(a[:i + 1]) + a[i + 1:])
            print(sum(a[i] > a[j] for j in range(n) for i in range(j)))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[-1]
''')

fn(b, 'merge_two', '정렬된 두 줄 합치기', 'a, b',
    r'''
서버 두 대의 로그 시각 `a` 와 `b` 가 각각 정렬되어 있습니다. 하나로 합쳐 정렬된 리스트를 반환하세요.

다시 정렬하지 말고 두 리스트의 **맨 앞끼리만** 견주며 한 번에 훑으세요. 병합 정렬의 핵심 단계입니다.
''', r'''
0 ≤ `a`, `b` 의 길이 ≤ 1,000
''',
    [([3, 5, 9], [1, 5, 6, 12]),
     ([], [2, 4])],
    ['- 3 과 1 가운데 `1`, 3 과 5 가운데 `3`\n- 5 와 5 는 a 의 `5` 먼저, 이어서 b 의 5\n- 9 와 6 가운데 `6`, 9 와 12 가운데 `9`, 남은 `12`',
     'a 가 비어 있으니 b 의 `2`, `4` 그대로입니다.'],
    'a 에서 가져올 때는 두 가지입니다. b 를 다 썼거나, a 의 맨 앞이 b 의 맨 앞보다 **작거나 같을 때**입니다. b 를 다 썼는지를 먼저 봐야 `b[j]` 에서 범위를 벗어나지 않습니다. a 를 다 쓴 경우도 빠뜨리지 마세요.',
    r'''
def solution(a, b):
    i = j = 0
    out = []
    while i < len(a) or j < len(b):
        #< a 와 b 가운데 앞선 쪽에서 하나 가져와 out 에 담기 | break
        if j == len(b) or (i < len(a) and a[i] <= b[j]):
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
        #>
    return out
''', r'''
O(두 길이의 합). 이어 붙여 정렬하면 O(n log n)
<= 를 < 로 바꾸면 같은 시각에서 B 가 먼저 와 순서가 뒤바뀐다. 병합 정렬이 안정 정렬인 까닭이 이 등호 하나다
메모리에 다 못 올리는 파일도 앞부분만 읽으며 이렇게 합칠 수 있다(sort -m)
''',
    gen=r'''
def cases():
    r = random.Random(2)
    def g(n, m, k): return ' '.join(map(str, sorted(r.randint(0, k) for _ in range(n)))) + '\n' + ' '.join(map(str, sorted(r.randint(0, k) for _ in range(m)))) + '\n'
    return ['1\n1\n', '\n5 6\n', '5 6\n\n', '1 2 3\n4 5 6\n', '4 5 6\n1 2 3\n', '2 2 2\n2 2\n', '10\n9\n', g(8, 5, 10), g(1000, 1000, 500), g(1000, 3, 10**9)]
''',
    read='(lambda x: (I(x[0].split()), I(x[1].split())))(s.split("\\n") + [""])', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        L = sys.stdin.read().split('\n')
        if len(L) > 1:
            t = sorted([(int(x), 'A') for x in L[0].split()] + [(int(x), 'B') for x in L[1].split()])
            print(*[x for x, _ in t]); print(''.join(s for _, s in t))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split('\n')[0]
''')

fn(b, 'partition', '기준값으로 나누기', 'nums',
    r'''
퀵 정렬의 한 걸음입니다. **마지막 값**을 기준(pivot)으로 삼아 기준보다 작은 값은 왼쪽, 크거나 같은 값은 오른쪽에 모으고 그 사이에 기준을 놓습니다. 새 리스트를 만들지 않고 아래 방법대로 **자리만 맞바꾼** 뒤의 `nums` 를 반환하세요.

- `edge` 는 "작은 값들이 끝나는 자리" 이고 0 에서 시작합니다.
- 왼쪽부터 한 칸씩 보며, 기준보다 작은 값을 만나면 `edge` 칸과 맞바꾸고 `edge` 를 하나 늘립니다.
- 다 보면 기준(마지막 칸)을 `edge` 칸과 맞바꿉니다.
''', r'''
1 ≤ `nums` 의 길이 ≤ 1,000
''',
    [([7, 2, 9, 4, 1, 5],),
     ([1, 3, 2],)],
    ['기준은 5 입니다.\n\n- 2 를 0번 칸의 7 과 바꿔 2, 7, 9, 4, 1, 5\n- 4 를 1번 칸의 7 과 바꿔 2, 4, 9, 7, 1, 5\n- 1 을 2번 칸의 9 와 바꿔 2, 4, 1, 7, 9, 5\n- 기준 5 를 3번 칸의 7 과 바꿔 `2`, `4`, `1`, `5`, `9`, `7`',
     '기준은 2 입니다. 1 은 0번 칸에 그대로 있고, 3 과 기준을 맞바꿔 `1`, `2`, `3` 입니다.'],
    '파이썬에서 두 칸을 맞바꾸는 식은 `nums[i], nums[j] = nums[j], nums[i]` 입니다. 마지막 칸은 기준이니 그 앞까지만 봅니다. 자기 자신과 맞바꾸는 일이 생겨도 괜찮습니다.',
    r'''
def solution(nums):
    n = len(nums)
    pivot = nums[n - 1]
    edge = 0                           # 여기 앞은 모두 기준보다 작다
    #< 마지막 칸 앞까지 보며 작은 값을 앞으로 모으고, 기준을 edge 칸에 놓기
    for i in range(n - 1):
        if nums[i] < pivot:
            nums[i], nums[edge] = nums[edge], nums[i]
            edge += 1
    nums[n - 1], nums[edge] = nums[edge], nums[n - 1]
    #>
    return nums
''', r'''
O(n) 이고 메모리를 더 쓰지 않는다. 기준은 이제 제자리라 왼쪽과 오른쪽만 따로 정렬하면 된다
이미 정렬된 목록에서 마지막 값을 기준으로 삼으면 한쪽이 늘 비어 전체가 O(n²) 이 된다. 그래서 실제로는 기준을 무작위로 고르거나 셋의 가운데 값을 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n, m): return '%d\n%s\n' % (n, ' '.join(str(r.randint(-m, m)) for _ in range(n)))
    return ['1\n3\n', '2\n1 2\n', '2\n2 1\n', '5\n1 2 3 4 5\n', '4\n5 5 5 5\n', '5\n9 8 7 6 1\n', g(9, 5), g(100, 20), g(1000, 10**9)]
''',
    read='(I(t[1:]),)', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            a, p = d[1:], d[-1]
            small, big = [], []  # big 은 회전하며 밀린다
            for x in a[:-1]:
                if x < p:
                    small.append(x)
                    if big: big = big[1:] + big[:1]
                else: big.append(x)
            big = big[1:] + big[:1] if big else big
            print(*small + [p] + big); print(len(small))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0]
''')

if __name__ == '__main__':
    preview(b)
