import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1819: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 7번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1819, '모의 코딩 인터뷰 7 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 문제 모두 작은 예시를 여럿 만들어 보는 것이 도움이 됩니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1017, '🧶',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1819)
b.time_limit = 45 * 60
b.use_case = '그럴듯한 방법이 틀리는 작은 예를 스스로 찾아내고, 다른 방법으로 옮겨 갈 수 있어요.'

jfn(b, 'sort_pieces', '조각내어 따로 정렬하기', 'items',
    r'''
상자 번호가 `items` 에 섞여 있습니다. 이 줄을 이어진 조각으로 자른 뒤 **조각마다 따로 오름차순으로 정렬**해 다시 이어 붙이면, 전체가 오름차순이 되게 하려고 합니다.

조각을 **가장 많이** 몇 개까지 낼 수 있나요?
''', r'''
1 ≤ `items` 의 길이 ≤ 100,000
-10^9 ≤ `items[i]` ≤ 10^9
같은 번호가 있을 수 있음
''',
    [([2, 1, 3, 4, 4],),
     ([5, 4, 1],)],
    ['`[2, 1]`, `[3]`, `[4]`, `[4]` 로 `4` 조각입니다.',
     '1 이 맨 앞으로 와야 해서 자를 수 없고 `1` 조각입니다.'],
    '어떤 자리에서 잘라도 되는 때는 언제인가요? 왼쪽에서 가장 큰 것과 오른쪽에서 가장 작은 것을 견주어 보세요.',
    r'''
def solution(items):
    n = len(items)
    smallest_after = [inf] * (n + 1)             # i 번부터 끝까지의 가장 작은 값
    for i in range(n - 1, -1, -1):
        smallest_after[i] = min(items[i], smallest_after[i + 1])

    pieces = 0
    largest = -inf
    for i in range(n):
        largest = max(largest, items[i])
        if largest <= smallest_after[i + 1]:     # 왼쪽이 모두 오른쪽보다 작거나 같다
            pieces += 1
    return pieces
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 자를 수 있는 조건을 한 문장으로 먼저 말한다. "왼쪽에서 가장 큰 것이 오른쪽에서 가장 작은 것보다 크지 않다"
- 자를 수 있는 자리는 서로 방해하지 않는다. 그래서 되는 곳마다 모두 자르면 가장 많다
- 느린 답: 자리마다 양쪽을 훑으면 O(n²). 뒤에서부터의 최솟값을 미리 적어 한 번으로 줄인다
- 다른 답: 정렬한 것과 나란히 놓고 앞에서부터의 합이 같아지는 곳을 센다. O(n log n)
- 같은 값에서 등호를 빠뜨리면 첫 예시의 4 와 4 를 못 자른다
''',
    r'''
def args(r):
    out = [([7],), ([1, 1, 1],), ([2, 1, 2, 1],), ([0, -5, 3],)]
    for n, d in ((6, 2), (10, 3), (40, 5), (200, 4), (500, 30), (500, 600)): a = sorted(r.randint(0, n) for _ in range(n)); out.append(([x for _, x in sorted((i + r.uniform(0, d), x) for i, x in enumerate(a))],))
    return out
''', r'''
def slow(a): return 1 + sum(max(a[:i]) <= min(a[i:]) for i in range(1, len(a)))
''', r'''
def big_args(r): return ([i + r.randint(0, 5) for i in range(100000)],)
''')

jfn(b, 'woven_logs', '두 기록을 섞은 것인가', 'left, right, mixed',
    r'''
서버 두 대가 남긴 기록 `left` 와 `right` 가 한 파일 `mixed` 에 섞여 들어갔다고 합니다. 글자 하나가 기록 하나입니다. 섞일 때 **각 서버의 기록끼리는 앞뒤가 바뀌지 않습니다.**

`mixed` 가 두 기록을 남김없이 한 번씩 써서 섞은 것일 수 있으면 `True`, 아니면 `False` 를 반환하세요.
''', r'''
0 ≤ `left`, `right` 의 길이 ≤ 400 (영어 소문자)
0 ≤ `mixed` 의 길이 ≤ 800
''',
    [('aab', 'ac', 'aacab'),
     ('ab', 'cd', 'acdbx')],
    ['left 의 a, right 의 a 와 c, left 의 a 와 b 를 차례로 쓰면 되어 `True` 입니다.',
     '길이가 맞지 않아 `False` 입니다.'],
    'left 에서 i 개, right 에서 j 개를 썼다면 mixed 는 몇 번째까지 맞춘 것인가요? 어떻게 거기까지 왔는지가 중요한가요?',
    r'''
def solution(left, right, mixed):
    if len(left) + len(right) != len(mixed):
        return False
    # can[j]: left 의 앞 i 개와 right 의 앞 j 개로 mixed 의 앞 i + j 개를 만들 수 있나
    can = [True] + [False] * len(right)
    for j, letter in enumerate(right):
        can[j + 1] = can[j] and letter == mixed[j]
    for i, a in enumerate(left):
        can[0] = can[0] and a == mixed[i]
        for j, letter in enumerate(right):
            target = mixed[i + j + 1]
            can[j + 1] = (can[j + 1] and a == target) or (can[j] and letter == target)
    return can[-1]
''', r'''
시간 O(left × right), 메모리 O(right)
인터뷰에서라면
- 먼저 떠오르는 "맞는 쪽을 앞에서부터 쓰기" 는 둘 다 맞을 때 고를 수가 없다. 첫 예시의 맨 앞 a 를 left 에서만 두 번 쓰면 막힌다
- 두 쪽을 다 해 보면 2^n 이지만, 남은 일은 (i, j) 만으로 정해진다. 서로 다른 상태는 400 × 400 뿐이다
- 재귀에 기억하기를 붙여도 좋은 답이다. 깊이가 800 이라 파이썬의 한도 1,000 안이다. 더 길면 표로 옮긴다고 말한다
- 표 전체를 두고 시작해도 된다. 바로 윗줄만 보니 한 줄로 줄일 수 있다는 것은 다음 질문에 꺼낸다
''',
    r'''
def args(r):
    out = [('', '', ''), ('a', '', 'a'), ('', 'b', 'c'), ('ab', 'ab', 'abba'), ('aabcc', 'dbbca', 'aadbbcbcac'), ('aabcc', 'dbbca', 'aadbbbaccc')]
    for n, m, k, bad in ((4, 4, 2, 0), (6, 5, 2, 1), (8, 8, 3, 0), (8, 8, 2, 1), (9, 9, 2, 0), (9, 7, 3, 1), (60, 60, 26, 0), (60, 40, 26, 1)):
        a, b = ([r.choice('abcdefghijklmnopqrstuvwxyz'[:k]) for _ in range(x)] for x in (n, m)); s = [0] * n + [1] * m; r.shuffle(s); p = [iter(a), iter(b)]; c = [next(p[x]) for x in s]
        if bad: i = r.randrange(n + m - 1); j = next((j for j in range(i + 1, n + m) if c[j] != c[i]), i); c[i], c[j] = c[j], c[i]
        out.append((''.join(a), ''.join(b), ''.join(c)))
    return out
''', r'''
def slow(a, b, c):
    if not c: return not a and not b
    return bool(a and a[0] == c[0] and slow(a[1:], b, c[1:]) or b and b[0] == c[0] and slow(a, b[1:], c[1:]))
''', r'''
def big_args(r): return ('a' * 399 + 'b', 'a' * 399 + 'c', 'a' * 398 + 'c' + 'a' * 400 + 'b')
''')

if __name__ == '__main__':
    preview(b)
