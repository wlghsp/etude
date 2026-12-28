import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1912: 알고리즘 단원 241(섞어 풀기) 3.
# 겹침 확인: 1173(당번으로 하루 덮기)은 근무가 구간으로 주어져 '가장 멀리 가는 것' 하나만 고르면 된다. 여기의 충전은 지나온 것을 나중에 되돌려 고른다. 1791(앞뒤가 같은 부분열)은 건너뛸 수 있는 문제라 다르다.
b = SetBuilder(1912, '섞어 풀기 3: 계속 오르는 길, 앞뒤가 같은 조각, 충전은 몇 번',
               '방법을 알려 주지 않는 문제 세 개입니다. 무엇을 먼저 계산해 두면 다음 계산이 쉬워지는지, 지나간 선택을 나중에 되돌려도 되는지 생각하며 풀어 보세요.',
               'linux', '알고리즘', 241, 402, '🎲',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1912)
b.use_case = '계산하는 순서를 바꾸거나 선택을 뒤로 미루는 것만으로 어려워 보이던 문제가 풀리는 경우를 알아볼 수 있어요.'

jfn(b, 'longest_climb', '계속 오르는 가장 긴 길', 'heights',
    r'''
지도의 칸마다 높이가 `heights` 에 있습니다. 아무 칸에서나 시작해 위, 아래, 왼쪽, 오른쪽으로 한 칸씩 가되, **지금보다 높은 칸으로만** 갈 수 있습니다.

지날 수 있는 **가장 많은 칸 수**(시작 칸 포함)를 반환하세요.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 300
0 ≤ 높이 ≤ 1,000,000
''',
    [([[1, 2, 3], [6, 5, 4], [7, 1, 1]],), ([[4, 4], [4, 4]],)],
    ['1 → 2 → 3 → 4 → 5 → 6 → 7 로 `7` 칸입니다.', '높이가 같으면 갈 수 없어 `1` 칸입니다.'],
    '칸마다 길을 하나하나 따라가 보면 같은 칸의 답을 수없이 다시 구합니다. "이 칸에서 **끝나는** 가장 긴 길" 은 더 낮은 이웃들의 답만 알면 정해집니다. 그러면 어떤 순서로 칸을 보면 필요한 답이 늘 먼저 나와 있을까요? 재귀로 써도 되지만 길이가 수만 칸일 수 있습니다.',
    r'''
def solution(heights):
    rows, cols = len(heights), len(heights[0])
    cells = sorted((heights[i][j], i, j) for i in range(rows) for j in range(cols))
    length = [[1] * cols for _ in range(rows)]      # 그 칸에서 끝나는 가장 긴 길
    best = 1
    for h, i, j in cells:                           # 낮은 칸부터 보면 낮은 이웃의 답은 이미 나와 있다
        for y, x in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= y < rows and 0 <= x < cols and heights[y][x] < h:
                length[i][j] = max(length[i][j], length[y][x] + 1)
        best = max(best, length[i][j])
    return best
''', r'''
칸이 c 개면 정렬 O(c log c), 훑기 O(c)
높은 쪽으로만 가니 제자리로 돌아올 수 없다. 고리가 없는 그래프에서는 순서대로 한 번 훑는 것으로 가장 긴 길을 구한다. 고리가 있으면 이 문제는 아주 어려워진다
기억을 더한 재귀로도 풀리지만, 뱀처럼 이어진 지도에서는 깊이가 9만 겹이 되어 멈춘다
''',
    r'''
def args(r):
    out = [([[5]],), ([[1, 2, 3, 4]],), ([[4], [3], [2]],), ([[0, 1], [3, 2]],)]
    n = 45
    out.append(([[i * n + (j if i % 2 == 0 else n - 1 - j) for j in range(n)] for i in range(n)],))
    for _ in range(15):
        w = r.randint(1, 4)
        out.append(([[r.randint(0, r.choice([4, 20])) for _ in range(w)] for _ in range(r.randint(1, 4))],))
    return out
''', r'''
def slow(g):
    h, w = len(g), len(g[0])
    def go(i, j):
        m = 0
        for y, x in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= y < h and 0 <= x < w and g[y][x] > g[i][j]: m = max(m, go(y, x))
        return m + 1
    if h == 45: return h * w if all(abs(g[i][j] - g[i][j + 1]) == 1 for i in range(h) for j in range(w - 1)) else 0
    return max(go(i, j) for i in range(h) for j in range(w))
''', r'''
def big_args(r): return ([[i + j for j in range(300)] for i in range(300)],)
''')

jfn(b, 'fewest_pieces', '앞뒤가 같은 조각으로 자르기', 'text',
    r'''
글자열 `text` 를 여러 조각으로 잘라, **모든 조각이 앞에서 읽어도 뒤에서 읽어도 같게** 만들려 합니다. 글자 하나짜리 조각은 언제나 됩니다.

조각의 수를 가장 적게 할 때 **몇 조각**인지 반환하세요.
''', r'''
1 ≤ `text` 의 길이 ≤ 1,500 (영어 소문자)
''',
    [('noonabbad',), ('abc',), ('level',)],
    ['`noon`, `abba`, `d` 로 `3` 조각입니다.', '한 글자씩 잘라 `3` 조각입니다.', '전체가 앞뒤가 같아 `1` 조각입니다.'],
    '"앞의 i 글자를 자르는 가장 적은 조각 수" 는 마지막 조각을 정하면 더 짧은 문제가 됩니다. 마지막 조각이 앞뒤가 같은지 매번 확인하면 한 겹이 더 붙어 O(n³) 입니다. 가운데를 정하고 양쪽으로 넓히면 앞뒤가 같은 조각을 **모두 한 번씩** 만날 수 있습니다.',
    r'''
def solution(text):
    n = len(text)
    fewest = list(range(n + 1))             # fewest[i]: 앞 i 글자의 가장 적은 조각 수. 처음에는 한 글자씩
    for center in range(n):
        for lo, hi in ((center, center), (center - 1, center)):     # 홀수 길이와 짝수 길이
            while lo >= 0 and hi < n and text[lo] == text[hi]:
                fewest[hi + 1] = min(fewest[hi + 1], fewest[lo] + 1)    # text[lo..hi] 가 마지막 조각
                lo -= 1
                hi += 1
    return fewest[n]
''', r'''
가운데가 2n 개, 넓히기가 많아야 n/2 번이라 O(n²). 메모리는 O(n)
fewest[lo] 는 center 보다 앞에서 이미 끝난 값이다. 끝이 lo - 1 인 조각의 가운데는 모두 center 보다 앞이라 먼저 다 보았기 때문이다
앞에서부터 가장 긴 조각을 욕심내어 자르면 틀린다. abaab 는 aba, a, b 로 3조각이 되지만 a, baab 로 2조각이면 된다
''',
    r'''
def args(r):
    out = [('a',), ('aa',), ('ab',), ('aabaa',), ('abaab',), ('aabab',)]
    for _ in range(14):
        out.append((''.join(r.choice('ab' if r.random() < .6 else 'abc') for _ in range(r.randint(2, 13))),))
    return out
''', r'''
def slow(text):
    n = len(text)
    def go(i):
        if i == n: return 0
        return min(1 + go(j) for j in range(i + 1, n + 1) if text[i:j] == text[i:j][::-1])
    return go(0)
''', r'''
def big_args(r): return ('a' * 700 + 'b' + 'a' * 799,)
''')

jfn(b, 'fewest_charges', '충전은 몇 번이면 될까', 'distance, battery, stations',
    r'''
순찰 로봇이 0 에서 출발해 `distance` 까지 곧게 갑니다. 처음 배터리로는 `battery` 만큼 갈 수 있습니다. 길가의 충전소가 `stations` 에 `[위치, 충전량]` 으로 **위치순**으로 있습니다. 충전소에 들르면 그 충전량만큼 더 갈 수 있고, 배터리에는 용량 제한이 없습니다. 배터리가 딱 0 이 되어 닿아도 충전할 수 있습니다.

끝까지 가는 데 필요한 **가장 적은 충전 횟수**를 반환하세요. 갈 수 없으면 `-1` 입니다.
''', r'''
1 ≤ `distance` ≤ 1,000,000,000, 1 ≤ `battery` ≤ 1,000,000,000
0 ≤ `stations` 의 길이 ≤ 100,000
0 < 위치 < `distance` (서로 다름), 1 ≤ 충전량 ≤ 1,000,000
''',
    [(100, 30, [[10, 20], [25, 60], [40, 5], [80, 30]]), (10, 3, [[5, 9]]), (5, 5, [])],
    ['30 까지 갈 수 있을 때 10 과 25 를 지납니다. 더 큰 60 을 받으면 90 까지 갑니다. 그 사이에 지난 80 에서 30 을 받으면 100 을 넘습니다. `2` 번입니다.',
     '첫 충전소 5 에도 닿지 못해 `-1` 입니다.', '충전하지 않아도 닿아 `0` 입니다.'],
    '충전소를 지날 때 "들를까 말까" 를 바로 정하려니 어렵습니다. **지나온 충전소는 언제든 나중에 "그때 들렀던 셈" 칠 수 있다**고 생각해 보세요. 배터리가 모자라게 된 순간, 지나온 곳 중 어느 것을 들렀던 셈 치는 것이 가장 이득인가요? 그것을 빨리 꺼내려면 무엇에 담아 두어야 할까요?',
    r'''
def solution(distance, battery, stations):
    passed = []                         # 지나왔지만 아직 쓰지 않은 충전량. 큰 것이 먼저 나오게 음수로 담는다
    far = battery                       # 지금까지의 충전으로 닿는 가장 먼 곳
    count = i = 0
    while far < distance:
        while i < len(stations) and stations[i][0] <= far:
            heappush(passed, -stations[i][1])
            i += 1
        if not passed:
            return -1                   # 닿는 곳의 충전소를 다 써도 모자란다
        far -= heappop(passed)          # 지나온 것 중 가장 큰 곳에 들렀던 셈 친다
        count += 1
    return count
''', r'''
충전소마다 힙에 한 번 들어가고 많아야 한 번 나와 O(n log n)
충전 한 번에 가장 멀리 가게 되는 것을 고르면, 같은 횟수로 다른 어떤 선택보다 멀리 닿는다. 그래서 횟수도 가장 적다
결정을 미루고, 필요해졌을 때 지난 것 중 가장 좋은 것을 고르는 방법이다. 마감 안에 가장 많은 요청 끝내기도 같은 모양이었다
''',
    r'''
def args(r):
    out = [(1, 1, []), (2, 1, []), (10, 5, [[5, 5]]), (10, 5, [[5, 4]]), (30, 10, [[2, 1], [5, 1], [9, 30]])]
    for _ in range(15):
        d = r.randint(10, 60)
        ps = sorted(r.sample(range(1, d), r.randint(1, 9)))
        out.append((d, r.randint(3, 20), [[p, r.randint(1, 18)] for p in ps]))
    return out
''', r'''
def slow(distance, battery, stations):
    best = [-1]
    def go(i, far, c):
        if far >= distance:
            if best[0] < 0 or c < best[0]: best[0] = c
            return
        if i == len(stations) or stations[i][0] > far: return
        go(i + 1, far, c); go(i + 1, far + stations[i][1], c + 1)
    go(0, battery, 0)
    return best[0]
''', r'''
def big_args(r):
    ps = sorted(r.sample(range(1, 10 ** 9), 100000))
    return (10 ** 9, 10 ** 6, [[p, r.randint(5000, 25000)] for p in ps])
''')

b.choice('순서를 정해 주는 것',
         '"계속 오르는 길" 에서 낮은 칸부터 본 것은 필요한 답이 늘 먼저 나와 있게 하려는 것이었습니다. 규칙이 **"지금보다 높거나 같은 칸으로 갈 수 있다"** 로 바뀌고 같은 칸을 두 번 밟을 수 없다면, 이 방법이 왜 무너질까요?',
         '높이가 같은 칸 둘이 붙어 있으면 어느 쪽이 먼저인가요?',
         ['같은 높이끼리 오갈 수 있어 먼저 볼 칸이 없다', '정렬할 때 같은 값이 있으면 오류가 나서 멈추게 된다', '칸의 수가 두 배로 늘어 시간 안에 끝나지 않게 된다', '높이가 0 인 칸에서는 이웃으로 출발할 수 없게 된다'], 0,
         '"더 높다" 에는 순서가 있지만 "높거나 같다" 에는 **고리**가 생깁니다. A 의 답을 알려면 B 가, B 의 답을 알려면 A 가 필요합니다. 게다가 "같은 칸은 한 번만" 이라 지나온 칸을 모두 기억해야 해서 상태가 지수로 늘어납니다. '
         '동적 계획법이 되려면 **작은 문제에서 큰 문제로 가는 한 방향의 순서**가 있어야 합니다. 문제에서 등호 하나가 바뀌었을 때 다시 확인할 것이 바로 이 순서입니다.')

b.choice('멀리 있는 큰 충전소까지 참기',
         '충전 문제를 "지금 배터리로 닿는 충전소 중 **가장 먼 곳**에서 충전한다" 로 풀면 어떨까요? 거리 20, 처음 배터리 10, 충전소가 `[4, 10]` 과 `[9, 1]` 입니다.',
         '가장 먼 곳인 9 에서 1 을 받으면 어디까지 갈 수 있나요?',
         ['못 간다고 나온다. 바른 답은 1번', '못 간다고 나온다. 바른 답도 그렇다', '1번이 나온다. 바른 답과 같다', '2번이 나온다. 바른 답은 1번이다'], 0,
         '4 를 지나쳐 9 에서 1 을 받으면 11 까지밖에 못 가고, 앞에는 충전소가 없어 멈춥니다. 4 에서 10 을 받으면 20 에 딱 닿아 **1번**이면 됩니다. 멀리 있는 것이 좋은 까닭은 "충전량이 모두 같아서 그 자리에서 가득 채울 때" 뿐입니다. '
         '비슷한 문제에서 외운 규칙을 가져올 때는 **그 규칙이 기대던 조건**이 여기에도 있는지 먼저 봅니다. 충전하면 가득 차는 문제인가, 정해진 양만큼 느는 문제인가가 그 조건입니다.')

if __name__ == '__main__':
    preview(b)
