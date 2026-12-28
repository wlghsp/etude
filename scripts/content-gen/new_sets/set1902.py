import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1902: 알고리즘 단원 242(복잡도 판단 2) 1 — 크기를 나타내는 수가 둘 이상일 때. 작은 쪽을 도는 것만으로 풀리는 문제와, 곱처럼 보이지만 합인 반복.
b = SetBuilder(1902, '크기가 둘 이상일 때: 곱인가 합인가, 어느 쪽을 돌까',
               '실제 문제에는 n 하나가 아니라 사용자 수, 주문 수, 글자 수처럼 크기가 여럿 나옵니다. 곱해야 할 때와 더해야 할 때를 가리고, 둘 중 작은 쪽을 도는 것만으로 느린 코드를 살리고, 답의 크기가 일의 양을 정하는 경우를 봅니다.',
               'linux', '알고리즘', 242, 242, '⚖️',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1902)
b.use_case = '사용자 수와 주문 수처럼 크기가 여럿인 데이터에서 일의 양을 바르게 계산하고, 어느 쪽을 기준으로 돌아야 빠른지 고를 수 있어요.'

b.choice('곱일까 합일까',
         '사용자 10만 명의 주문이 **모두 합쳐 50만 건**이고, 사용자마다 자기 주문 목록이 `orders[u]` 에 따로 있습니다. `check` 는 몇 번 불리나요?\n\n```python\nfor u in users:\n    for o in orders[u]:\n        check(o)\n```',
         '주문 하나는 몇 명의 목록에 들어 있나요? 사용자가 아니라 주문 하나의 자리에서 세어 보세요.',
         ['50만 번', '10만 번', '500억 번', '100억 번'], 0,
         '주문 하나는 주인 한 명의 목록에만 있으니 **한 번씩**, 모두 50만 번입니다. 겹친 반복이라고 10만 × 50만 = 500억으로 곱하면 안 됩니다. 사용자를 넘기는 일 10만 번까지 합쳐 O(사용자 + 주문) 입니다. '
         '그래프를 훑는 일이 O(V + E) 인 까닭도 같습니다. 안쪽이 `for o in all_orders` 였다면 사용자마다 전체를 다시 보니 그때는 정말 곱입니다.')

jfn(b, 'common_members', '두 모임에 함께 든 사람 수', 'groups, queries',
    r'''
사내 모임마다 회원 번호가 `groups` 에 있습니다. 모임 번호는 0부터이고, 한 모임 안에서 회원 번호는 겹치지 않습니다. `queries` 의 `[a, b]` 마다 a 번 모임과 b 번 모임에 **함께 든 사람 수**를 구해 차례로 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 회원이 10만 명인 모임이 하나 있고 질문이 2만 개면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `groups` 의 길이 ≤ 20,001, 회원 수를 모두 더하면 200,000 이하, 0 ≤ 회원 번호 ≤ 1,000,000,000
0 ≤ `queries` 의 길이 ≤ 20,000, 서로 다른 두 모임만 묻고 같은 쌍은 다시 묻지 않습니다
''',
    [([[1, 2, 3, 4], [2, 9], [4, 2, 7]], [[0, 1], [0, 2], [1, 2]]),
     ([[5], []], [[0, 1]])],
    ['- 0번과 1번: 2 하나 → 1\n- 0번과 2번: 2 와 4 → 2\n- 1번과 2번: 2 하나 → 1\n\n`[1, 2, 1]` 입니다.', '회원이 없는 모임과는 겹치지 않아 `[0]` 입니다.'],
    '질문이 `[큰 모임, 작은 모임]` 일 때 편집기의 코드는 몇 명을 확인하나요? a 의 회원이 b 에 있는지 보는 것과, b 의 회원이 a 에 있는지 보는 것은 답이 같습니다. 그러면 어느 쪽을 도는 것이 좋을까요?',
    r'''
def solution(groups, queries):
    members = [set(g) for g in groups]
    answer = []
    for a, b in queries:
        small, large = members[a], members[b]
        if len(small) > len(large):
            small, large = large, small
        answer.append(sum(x in large for x in small))   # 작은 쪽만 돈다
    return answer
''', r'''
질문마다 min(두 모임의 크기) 번이다. 10만 명 모임과 5명 모임이면 10만 번이 아니라 5번이다
파이썬의 members[a] & members[b] 도 안에서 작은 쪽을 돈다. 답이 같은 두 방법이 있으면 어느 쪽이 작은지부터 본다
같은 쌍을 다시 묻지 않으면 회원 수의 합이 S, 질문이 q 개일 때 전체가 S x √q 를 크게 넘지 않는다는 것도 알려져 있다
''',
    r'''
def args(r):
    out = [([[1], [1]], [[0, 1]]), ([[], []], [[0, 1]]), ([[1, 2, 3]], []), ([[1, 2, 3], [3, 2, 1]], [[1, 0]])]
    for _ in range(16):
        k = r.randint(2, 6)
        gs = [r.sample(range(12), r.randint(0, 10)) for _ in range(k)]
        ps = [[i, j] for i in range(k) for j in range(i)]
        r.shuffle(ps); out.append((gs, ps[:8]))
    return out
''', r'''
def slow(groups, queries):
    return [sum(x in set(groups[b]) for x in groups[a]) for a, b in queries]
''', r'''
def big_args(r):
    gs = [r.sample(range(200000), 100000)] + [r.sample(range(200000), 5) for _ in range(20000)]
    return (gs, [[0, i] for i in range(1, 20001)])
''', start=r'''
def solution(groups, queries):
    members = [set(g) for g in groups]
    answer = []
    for a, b in queries:
        count = 0
        for x in members[a]:
            if x in members[b]:
                count += 1
        answer.append(count)
    return answer
''')

b.choice('글자 수도 크기다',
         '글자 1,000개짜리 문자열 10만 개를 정렬합니다. 모두 **앞 990글자가 똑같아서** 비교 한 번에 거의 1,000글자를 읽습니다. 정렬에 비교가 약 170만 번 든다면 읽는 글자는 모두 몇 개쯤일까요?',
         '비교 한 번이 글자 하나를 보는 일이 아닙니다. 비교 횟수에 한 번의 크기를 곱하세요.',
         ['약 17억 글자', '약 170만 글자', '약 1억 글자', '약 1조 글자'], 0,
         '170만 × 1,000 = **17억**입니다. "정렬은 O(n log n)" 은 **비교 횟수**이고, 비교 한 번이 상수 시간이라고 볼 때만 시간과 같습니다. 문자열은 글자 수 L 을 곱해 O(L × n log n) 까지 갑니다. '
         '문자열을 사전의 열쇠로 쓸 때도 처음 한 번은 글자를 모두 읽어 해시를 구합니다. 입력이 문자열이면 **개수 n 과 길이 L 을 따로** 적어 두고 계산하세요.')

jfn(b, 'count_target_blocks', '합이 딱 맞는 네모 세기', 'grid, target',
    r'''
표 `grid` 에 칸마다 전력 변화량이 있습니다(음수도 있음). 이어진 줄과 이어진 칸을 골라 만든 **네모 안의 합이 정확히 `target`** 인 네모는 모두 몇 개인지 반환하세요. 칸 하나도 네모입니다.

표는 아주 길쭉할 수 있습니다. 줄이 2만 개이고 칸이 하나일 수도, 줄이 하나이고 칸이 2만 개일 수도 있습니다.
''', r'''
1 ≤ 줄 수 × 칸 수 ≤ 20,000
-1,000 ≤ 변화량 ≤ 1,000, -1,000,000 ≤ `target` ≤ 1,000,000
''',
    [([[1, -1], [-1, 1]], 0), ([[2], [1], [2]], 3)],
    ['가로로 붙은 두 칸이 2개, 세로로 붙은 두 칸이 2개, 전체가 1개로 `5` 입니다.', '위의 두 칸(2 + 1)과 아래 두 칸(1 + 2)으로 `2` 입니다.'],
    '윗줄과 아랫줄을 정하면, 그 사이를 세로로 더한 값 한 줄이 남습니다. 거기서 "합이 target 인 이어진 구간 세기" 를 하면 됩니다. 일의 양은 **(윗줄과 아랫줄의 짝 수) × (칸 수)** 입니다. 줄이 2만 개면 짝이 2억 개입니다. 표를 눕혀도 답이 같다는 것을 쓰면 줄 수를 많아야 141 로 만들 수 있습니다.',
    r'''
def solution(grid, target):
    if len(grid) > len(grid[0]):
        grid = [list(col) for col in zip(*grid)]        # 줄이 더 많으면 눕힌다
    rows, cols = len(grid), len(grid[0])
    answer = 0
    for top in range(rows):
        sums = [0] * cols                               # top 줄부터 bottom 줄까지 세로로 더한 값
        for bottom in range(top, rows):
            row = grid[bottom]
            seen = {0: 1}                               # 앞부분의 합이 몇 번 나왔나
            total = 0
            for j in range(cols):
                sums[j] += row[j]
                total += sums[j]
                answer += seen.get(total - target, 0)
                seen[total] = seen.get(total, 0) + 1
    return answer
''', r'''
짧은 쪽을 s, 긴 쪽을 t 라 하면 O(s² x t) = O(s x 칸 수). 칸이 2만 개면 s 는 많아야 141 이고, 윗줄·아랫줄의 짝이 약 1만 개라 140만 번쯤이다
눕히지 않고 줄이 2만, 칸이 1 이면 2억 번이다. 한 줄을 더했을 뿐인데 100배 넘게 차이가 난다
제약이 "줄 수 x 칸 수 ≤ 20,000" 처럼 곱으로 적혀 있으면 한쪽은 반드시 √20,000 이하라는 뜻이다
''',
    r'''
def args(r):
    out = [([[0]], 0), ([[5]], 0), ([[0, 0, 0]], 0), ([[1], [1], [1], [1]], 2), ([[1, 2, 3, 4, 5]], 9)]
    for _ in range(15):
        h, w = r.randint(1, 6), r.randint(1, 6)
        out.append(([[r.randint(-3, 3) for _ in range(w)] for _ in range(h)], r.randint(-3, 4)))
    return out
''', r'''
def slow(grid, target):
    h, w = len(grid), len(grid[0]); c = 0
    for a in range(h):
        for bb in range(a, h):
            for x in range(w):
                s = 0
                for y in range(x, w):
                    s += sum(grid[i][y] for i in range(a, bb + 1))
                    c += s == target
    return c
''', r'''
def big_args(r): return ([[r.randint(-1000, 1000)] for _ in range(20000)], 37)
''')

b.choice('답이 길면 빨라질 수 없다',
         '회의 10만 개에서 **서로 겹치는 짝을 모두 목록에 담아** 반환하라는 문제입니다. 가장 나쁜 입력에서는 모든 회의가 서로 겹칩니다. 바르게 말한 것은 무엇인가요?',
         '10만 개에서 둘씩 고르는 짝은 몇 개인가요? 목록에 하나를 적는 데도 한 걸음이 듭니다.',
         ['답을 적는 데만 약 50억 걸음이 든다', '정렬을 먼저 하면 언제나 약 170만 걸음에 끝난다', '사전에 담아 두면 짝마다 드는 걸음이 없어진다', '끝나는 시각순으로 보면 약 10만 걸음에 끝난다'], 0,
         '짝이 100,000 × 99,999 / 2 ≈ **50억 개**입니다. 답을 적는 것만으로 50억 걸음이니 방법을 바꿔도 소용없습니다. 같은 상황에서 **짝의 수만** 묻는다면 답이 수 하나라, 정렬과 이진 탐색으로 O(n log n) 에 셀 수 있습니다. '
         '문제를 읽을 때 "무엇을 반환하나" 도 봅니다. 개수나 최댓값만 묻는 문제에서 모두 만들어 보고 있다면, 만들지 않고 세는 방법이 있다는 신호입니다.')

jfn(b, 'count_overlaps', '겹치는 짝은 몇 쌍인가', 'meetings',
    r'''
회의가 `meetings` 에 `[시작, 끝]` 으로 순서 없이 있습니다. 두 회의가 **조금이라도 시간이 겹치면** 겹치는 짝입니다. 한 회의가 끝나는 시각에 다른 회의가 시작하는 것은 겹치지 않는 것입니다.

겹치는 짝이 모두 몇 쌍인지 반환하세요.
''', r'''
1 ≤ `meetings` 의 길이 ≤ 100,000
0 ≤ 시작 < 끝 ≤ 1,000,000,000
''',
    [([[1, 5], [4, 6], [5, 8], [0, 10]],), ([[0, 1], [1, 2]],)],
    ['[1, 5]와 [4, 6], [4, 6]과 [5, 8], 그리고 [0, 10]은 나머지 셋과 모두 겹쳐 `5` 쌍입니다. [1, 5]와 [5, 8]은 맞닿기만 합니다.', '맞닿기만 해서 `0` 입니다.'],
    '짝을 하나씩 확인하면 50억 번입니다. 겹치지 **않는** 짝을 세는 편이 쉽습니다. 겹치지 않는 짝은 "한쪽이 끝난 뒤에(또는 끝나는 순간에) 다른 쪽이 시작한다" 한 가지 모양뿐입니다. 회의마다 자기가 시작하기 전에 이미 끝난 회의가 몇 개인지 이진 탐색으로 세어 보세요.',
    r'''
def solution(meetings):
    n = len(meetings)
    ends = sorted(e for s, e in meetings)
    apart = 0
    for s, e in meetings:
        apart += bisect_right(ends, s)      # 내가 시작할 때 이미 끝난 회의의 수
    return n * (n - 1) // 2 - apart
''', r'''
정렬과 이진 탐색으로 O(n log n). 짝을 만들지 않고 수만 센다
떨어진 짝은 늘 "늦게 시작한 쪽" 에서 한 번만 세어진다. 그래서 둘로 나누지 않아도 된다
모두에서 아닌 것을 빼는 방법은 "아닌 것" 의 모양이 더 단순할 때 쓴다
''',
    r'''
def args(r):
    out = [([[0, 1]],), ([[0, 5], [0, 5], [0, 5]],), ([[1, 2], [3, 4], [2, 3]],)]
    for _ in range(17):
        m = []
        for _ in range(r.randint(2, 25)):
            s = r.randint(0, 30); m.append([s, s + r.randint(1, 9)])
        out.append((m,))
    return out
''', r'''
def slow(meetings):
    return sum(a[0] < c[1] and c[0] < a[1] for i, a in enumerate(meetings) for c in meetings[:i])
''', r'''
def big_args(r):
    m = []
    for _ in range(100000):
        s = r.randint(0, 9 * 10 ** 8); m.append([s, s + r.randint(1, 10 ** 8)])
    return (m,)
''')

if __name__ == '__main__':
    preview(b)
