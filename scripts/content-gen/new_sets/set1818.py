import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1818: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 6번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1818, '모의 코딩 인터뷰 6 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 문제 모두 처음 떠오르는 방법은 느리거나 도중에 멈춥니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1016, '🔥',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1818)
b.time_limit = 45 * 60
b.use_case = '처음 떠올린 방법이 큰 입력에서 버티는지 먼저 따져 보고, 고칠 까닭을 말로 설명할 수 있어요.'

jfn(b, 'cheapest_tag', '숫자 몇 개를 떼어 낸 가격표', 'tag, k',
    r'''
가격표에 숫자가 `tag` 처럼 적혀 있습니다. 숫자 스티커를 **딱** `k` 개 떼어 남은 숫자를 순서 그대로 붙였을 때, 만들 수 있는 **가장 작은 가격**을 글자열로 반환하세요.

앞에 붙은 0 은 적지 않습니다. 남는 것이 없거나 0 만 남으면 `"0"` 입니다.
''', r'''
1 ≤ `tag` 의 길이 ≤ 100,000 (숫자로만 됨, 첫 글자는 0 이 아님)
0 ≤ `k` ≤ `tag` 의 길이
''',
    [('52814', 2),
     ('1002', 1)],
    ['5 와 8 을 떼면 `214` 입니다. 앞자리를 2 보다 작게 하려면 1 앞의 셋을 떼야 하는데 두 개만 뗄 수 있습니다.',
     '1 을 떼면 002, 앞의 0 을 빼고 `2` 입니다.'],
    '앞자리가 작을수록 가격이 작습니다. 뒤에 더 작은 숫자가 왔을 때 앞의 큰 숫자를 떼면 손해일까요?',
    r'''
def solution(tag, k):
    kept = []
    for digit in tag:
        while k and kept and kept[-1] > digit:    # 앞의 큰 숫자를 떼면 앞자리가 작아진다
            kept.pop()
            k -= 1
        kept.append(digit)
    if k:                                         # 남은 몫은 뒤에서 뗀다. 이제 뒤로 갈수록 크거나 같다
        kept = kept[:-k]
    return ''.join(kept).lstrip('0') or '0'
''', r'''
시간 O(n). 숫자마다 한 번 넣고 많아야 한 번 뺀다
인터뷰에서라면
- 느린 답: 떼는 경우를 모두 해 보기. 또는 "뒤보다 큰 첫 숫자를 떼기" 를 k 번. 맞지만 O(nk)
- 왜 그때그때 떼도 되나: 길이가 같은 수는 앞자리부터 견준다. 앞자리를 줄일 기회를 미뤄서 얻는 것이 없다
- 빠뜨리기 쉬운 것: 끝까지 봤는데 k 가 남은 경우(12345), 앞에 0 이 남는 경우, 모두 떼는 경우
''',
    r'''
def args(r):
    out = [('5', 0), ('5', 1), ('12345', 2), ('54321', 2), ('10', 1), ('10200', 1), ('111', 2), ('10', 2)]
    for n, k in ((5, 2), (8, 3), (10, 5), (12, 4), (12, 9), (200, 60), (400, 399)): out.append((str(r.randint(1, 9)) + ''.join(r.choice('0123456789') for _ in range(n - 1)), k))
    return out
''', r'''
from itertools import combinations
def slow(t, k):
    if len(t) <= 12: return str(min(int(''.join(c) or '0') for c in combinations(t, len(t) - k)))
    for _ in range(k):
        i = 0
        while i + 1 < len(t) and t[i] <= t[i + 1]: i += 1
        t = t[:i] + t[i + 1:]
    return t.lstrip('0') or '0'
''', r'''
def big_args(r): return ('1' * 70000 + '0' + '2' * 29999, 60000)
''')

jfn(b, 'burn_time', '모두 탈 때까지', 'nodes, start',
    r'''
가지마다 많아야 두 갈래로 갈라지는 나무가 있습니다. `nodes[i]` 는 `[왼쪽 가지 번호, 오른쪽 가지 번호]` 이고, 없으면 `-1` 입니다. 0 번이 뿌리입니다.

`start` 번에 불이 붙었습니다. 불은 1분마다 **바로 이어진 곳**(위로도, 아래로도)으로 번집니다. 나무가 모두 탈 때까지 몇 분이 걸리나요?
''', r'''
1 ≤ `nodes` 의 길이 ≤ 100,000
나무는 한쪽으로만 길게 이어져 있을 수도 있음
''',
    [([[1, 2], [3, 4], [-1, -1], [-1, -1], [-1, -1]], 3),
     ([[-1, -1]], 0)],
    ['1분에 1, 2분에 0 과 4, 3분에 2 로 번져 `3` 입니다.',
     '하나뿐이라 이미 다 타서 `0` 입니다.'],
    '아래로 가는 길은 적혀 있는데 위로 가는 길이 없습니다. 무엇을 먼저 만들면 좋을까요?',
    r'''
def solution(nodes, start):
    linked = [[] for _ in nodes]                 # 위아래를 가리지 않는 이웃
    for i, children in enumerate(nodes):
        for child in children:
            if child != -1:
                linked[i].append(child)
                linked[child].append(i)

    minute = {start: 0}
    queue = deque([start])
    last = 0
    while queue:
        at = queue.popleft()
        last = minute[at]                        # 가까운 곳부터 나오니 마지막이 가장 늦다
        for other in linked[at]:
            if other not in minute:
                minute[other] = last + 1
                queue.append(other)
    return last
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 트리 문제처럼 보이지만 위로도 번지는 순간 그래프 문제다. "부모로 가는 길을 만들겠다" 가 첫마디다
- 재귀로 쓰면 한쪽으로 긴 나무에서 깊이가 10만이 되어 파이썬이 멈춘다. 제약의 마지막 줄이 그 신호다
- 이어질 질문: "불이 여러 곳에서 붙으면?" 큐에 처음부터 모두 넣고 시작하면 된다
''',
    r'''
def tree(r, n, w):
    out = [[-1, -1] for _ in range(n)]; free = [(0, 0), (0, 1)]
    for i in range(1, n):
        p, s = free.pop(r.randrange(max(0, len(free) - w), len(free))); out[p][s] = i; free += [(i, 0), (i, 1)]
    return out
def args(r): return [([[1, -1], [-1, -1]], 1), ([[-1, 1], [2, -1], [-1, -1]], 1)] + [(tree(r, n, w), r.randrange(n)) for n, w in ((5, 9), (8, 2), (12, 5), (30, 3), (30, 30), (300, 2), (300, 300))]
''', r'''
def slow(nodes, start):
    e = [(i, c) for i, x in enumerate(nodes) for c in x if c >= 0]; hot = {start}; t = 0
    while len(hot) < len(nodes):
        hot |= {b for a, b in e if a in hot} | {a for a, b in e if b in hot}; t += 1
    return t
''', r'''
def big_args(r):
    n = 100000; return ([([i + 1, -1] if r.random() < .5 else [-1, i + 1]) for i in range(n - 1)] + [[-1, -1]], 3)
''')

if __name__ == '__main__':
    preview(b)
