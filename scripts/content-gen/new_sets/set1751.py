import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1751: 알고리즘 단원 201(정렬 알고리즘과 힙의 원리) 코드 편집기 실습 3개. 이론은 1317.
# 겹침: 1302(제자리 맞바꾸기 횟수)·1166(순위 변화)·1184(우선순위 대기열)와 달리 정렬 알고리즘이 도는 모습 자체(버블의 바퀴 수, 계수 정렬의 자리, 힙 만들기)를 계산한다.
b = SetBuilder(1751, '정렬의 속을 코드로: 버블 정렬 바퀴 수, 계수 정렬의 자리, 배열을 힙으로 만들기',
               '파이썬 solution 함수를 써서 정렬 알고리즘이 실제로 하는 일을 계산합니다. 버블 정렬을 돌리지 않고 몇 바퀴에 끝나는지 구하고, 값을 비교하지 않는 계수 정렬로 줄마다 놓일 자리를 정하고, 배열을 아래에서부터 힙으로 만들며 바꾼 횟수를 셉니다.',
               'linux', '알고리즘', 201, 201, '🗃️',
               [{"title": "Python 문서: 정렬 기법", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq 이론", "url": "https://docs.python.org/3/library/heapq.html#theory"}], 1751)
b.use_case = '정렬이 왜 느린지, 같은 값의 순서가 왜 바뀌는지 같은 질문에 정렬 안에서 일어나는 일을 근거로 답할 수 있어요.'

fn(b, 'bubble_rounds', '버블 정렬은 몇 바퀴에 끝날까', 'nums',
    r'''
`nums` 를 버블 정렬로 정렬합니다. 한 바퀴는 앞에서부터 이웃한 두 값을 차례로 비교해 **앞이 더 크면** 맞바꾸는 일입니다. 한 번도 바꾸지 않은 바퀴가 나오면 끝냅니다.

모두 몇 바퀴를 도는지 반환하세요. 바꾸지 않고 확인만 한 마지막 바퀴도 셉니다.
''', r'''
1 ≤ `nums` 의 길이 ≤ 200,000
''',
    [([4, 7, 1, 9, 2, 7],),
     ([1, 2, 3],)],
    ['- 1바퀴: 4, 1, 7, 2, 7, 9\n- 2바퀴: 1, 4, 2, 7, 7, 9\n- 3바퀴: 1, 2, 4, 7, 7, 9\n- 4바퀴: 바꾼 것이 없어 끝\n\n답은 **4** 입니다. 2 가 세 칸 앞으로 와야 해서 바꾸는 바퀴가 세 번입니다.',
     '이미 정렬되어 있어 확인만 한 바퀴, **1** 입니다.'],
    '실제로 돌리면 O(n²) 입니다. 한 바퀴에 큰 값은 뒤로 멀리 갈 수 있지만, 작은 값은 **앞으로 한 칸씩만** 옵니다. 그러니 (처음 자리 − 정렬된 뒤 자리)가 가장 큰 값이 바퀴 수를 정합니다. 앞이 더 클 때만 바꾸므로 같은 값끼리는 순서가 유지됩니다. 자리까지 함께 정렬하세요.',
    r'''
def solution(nums):
    order = sorted(range(len(nums)), key=nums.__getitem__)   # order[새 자리] = 처음 자리
    far = 0                                 # 앞으로 가장 멀리 와야 하는 칸 수
    for new, old in enumerate(order):
        far = max(far, old - new)
    return far + 1
''', r'''
한 바퀴에 앞으로 한 칸씩만 오므로 가장 멀리 와야 하는 값의 칸 수 + 확인 한 바퀴
정렬 한 번이라 O(n log n). 같은 값의 순서를 지키는 안정 정렬이어야 버블 정렬과 자리가 맞는다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([5]), f([1, 2, 2, 3]), f([2, 2, 2]), f([3, 2, 1]), f([2, 3, 4, 5, 1]), f([5, 1, 2, 3, 4]), f([3, 3, 1, 1]), f([-1, 5, -7, 0])] + [
        f([r.randint(-k, k) for _ in range(n)]) for n, k in ((10, 5), (50, 8), (200, 1000), (400, 30))]
def big():
    r = random.Random(2)
    return f'200000\n{" ".join(str(r.randint(0, 10 ** 9)) for _ in range(200000))}\n'
''',
    read='(I(t[1:]),)', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            a = [(int(x), i) for i, x in enumerate(d[1:])]
            n, rounds = len(a), 0
            while True:
                rounds += 1; sw = False
                for i in range(n - 1):
                    if a[i][0] > a[i + 1][0]: a[i], a[i + 1] = a[i + 1], a[i]; sw = True
                if not sw: break
            m = max(old - new for new, (v, old) in enumerate(a))
            print('rounds', rounds)
            print('farthest', 'none' if m <= 0 else next(v for new, (v, old) in enumerate(a) if old - new == m))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'count_place', '비교하지 않고 놓일 자리 정하기', 'codes',
    r'''
로그를 상태 코드가 작은 것부터 다시 늘어놓으려고 합니다. 코드가 같으면 먼저 나온 로그가 앞입니다.

`codes[i]` 가 i 번째 로그의 상태 코드일 때, 로그마다 **몇 번째 자리에 놓이는지**(1부터)를 원래 순서대로 담아 반환하세요. 값끼리 비교하는 정렬 대신, 코드마다 개수를 세어 구해 보세요.
''', r'''
1 ≤ `codes` 의 길이 ≤ 150,000
0 ≤ 코드 ≤ 999
''',
    [([500, 200, 404, 200],),
     ([3, 2, 1],)],
    ['200 이 두 개라 1, 2번 자리, 404 는 3번 자리, 500 은 4번 자리입니다. 원래 순서대로 적으면 `4`, `1`, `3`, `2` 입니다. 두 번째 200 은 나중에 나왔으니 2번 자리입니다.',
     '거꾸로 놓여 `3`, `2`, `1` 입니다.'],
    '코드마다 개수를 세고, 그보다 작은 코드들의 개수를 모두 더하면 그 코드의 **시작 자리**가 나옵니다. 로그를 처음부터 훑으며 "자기 코드의 다음 자리" 를 주고 하나 올리면 됩니다.',
    r'''
def solution(codes):
    count = [0] * 1000
    for c in codes:
        count[c] += 1
    place, total = [0] * 1000, 1        # place[c]: 코드 c 가 다음에 놓일 자리
    for c in range(1000):
        place[c] = total
        total += count[c]
    answer = []
    for c in codes:
        answer.append(place[c])
        place[c] += 1
    return answer
''', r'''
계수 정렬: 세기 O(n) + 시작 자리 O(값의 종류) + 놓기 O(n)
앞에서부터 차례로 자리를 주므로 같은 코드끼리 순서가 유지된다(안정 정렬). 뒤에서부터 주면 순서가 뒤집힌다
''',
    gen=r'''
def gen(r, n, q, k):
    a = [r.randint(0, k) for _ in range(n)]
    return f'{n} {q}\n{" ".join(map(str, a))}\n' + ''.join(f'{r.choice(["where", "who"])} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 2\n0\nwhere 1\nwho 1\n', '3 6\n999 0 999\nwhere 1\nwhere 2\nwhere 3\nwho 1\nwho 2\nwho 3\n', gen(r, 5, 10, 0), gen(r, 20, 40, 3), gen(r, 300, 300, 999), gen(r, 2000, 500, 20)]
def big(): return gen(random.Random(4), 150000, 150000, 999)
def _all(c):
    n, codes = c.split()[0], c.split('\n')[1]
    return f'{n} {n}\n{codes}\n' + ''.join(f'where {i + 1}\n' for i in range(int(n)))
_c, _b = cases, big
def cases(): return [_all(c) for c in _c()]
def big(): return _all(_b())
''',
    read='(I(t[2:2 + int(t[0])]),)', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = sys.stdin.read().split()
if d:
    n, q = int(d[0]), int(d[1]); a = list(map(int, d[2:2 + n])); k = d[2 + n:]
    def where(i): return sum(1 for j, c in enumerate(a, 1) if c < a[i - 1] or c == a[i - 1] and j < i) + 1
    for t in range(q):
        x = int(k[2 * t + 1])
        print(where(x) if k[2 * t] == 'where' else sorted(range(1, n + 1), key=lambda i: a[i - 1])[x - 1])
''')

fn(b, 'heapify', '배열을 아래에서부터 힙으로 만들기', 'nums',
    r'''
리스트 `nums` 를 **최소 힙**으로 바꿔 반환하세요. 아래 규칙을 그대로 따르면 결과가 하나로 정해집니다. 자리는 0번부터 셉니다.

- 자식이 있는 마지막 자리부터 0번까지 **거꾸로** 가며, 자리마다 "내려보내기" 를 합니다.
- 내려보내기: 두 자식 중 **작은 쪽**(같으면 왼쪽)이 자신보다 작으면 맞바꾸고, 내려간 자리에서 되풀이합니다. 자식이 없거나 더 작지 않으면 멈춥니다.
''', r'''
1 ≤ `nums` 의 길이 ≤ 200,000
''',
    [([9, 4, 7, 1, 4, 2, 6],),
     ([3, 1, 2],)],
    ['- 2번 자리의 7 이 자식 2 와 바뀜: 9, 4, 2, 1, 4, 7, 6\n- 1번 자리의 4 가 자식 1 과 바뀜: 9, 1, 2, 4, 4, 7, 6\n- 0번 자리의 9 가 1, 4 와 차례로 바뀜: `1`, `4`, `2`, `9`, `4`, `7`, `6`',
     '0번 자리의 3 이 두 자식 1, 2 가운데 작은 1 과 바뀌어 `1`, `3`, `2` 입니다.'],
    'i 번의 자식은 2i+1, 2i+2 이고, 자식이 있는 마지막 자리는 n // 2 − 1 입니다. 배열 전체를 다시 확인할 필요는 없습니다. 아래쪽은 이미 힙이니 한 갈래만 따라 내려가면 됩니다.',
    r'''
def solution(nums):
    n = len(nums)
    for start in range(n // 2 - 1, -1, -1):
        i = start
        while True:                         # 내려보내기
            child = 2 * i + 1
            if child >= n:
                break
            if child + 1 < n and nums[child + 1] < nums[child]:
                child += 1
            if nums[child] >= nums[i]:
                break
            nums[i], nums[child] = nums[child], nums[i]
            i = child
    return nums
''', r'''
자리의 절반은 자식이 없고 4분의 1은 한 층만 내려가므로, 바꾸는 횟수의 합은 n 을 넘지 않는다. 그래서 힙 만들기는 O(n log n) 이 아니라 O(n)
하나씩 넣어(sift up) 만들면 최악 O(n log n) 이고 배열 모양도 달라질 수 있다. heapq.heapify 도 결과 배열이 이 규칙과 다를 수 있다
''',
    gen=r'''
def cases():
    r = random.Random(5)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([3]), f([2, 1]), f([1, 2]), f([2, 1, 1]), f([5, 5, 5, 5]), f(list(range(15, 0, -1))), f(list(range(16)))] + [
        f([r.randint(-k, k) for _ in range(n)]) for n, k in ((6, 9), (13, 3), (64, 50), (257, 1000), (300, 5))]
def big():
    r = random.Random(6)
    return f'200000\n{" ".join(str(r.randint(0, 10 ** 9)) for _ in range(200000))}\n'
''',
    read='(I(t[1:]),)', show='" ".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            a = list(map(int, d[1:])); n = len(a); s = 0
            while True:
                # 규칙을 어긴 가장 뒤 자리를 처음부터 다시 찾아 한 번만 바꾼다
                bad = [i for i in range(n) if min(a[2 * i + 1:2 * i + 3], default=a[i]) < a[i]]
                if not bad: break
                i = bad[-1]; c = 2 * i + 1
                if c + 1 < n and a[c + 1] < a[c]: c += 1
                a[i], a[c] = a[c], a[i]; s += 1
            print('swaps', s); print(*a)
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[1]
''')

if __name__ == '__main__':
    preview(b)
