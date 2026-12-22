import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1342: 알고리즘 단원 210(동적 계획법 기초) 첫 실습 4개. 이론 1326 과 실습 1760 사이.
# 겹침: 1760 은 배낭과 되짚기, 1303:5 는 가장 긴 증가 기록. 여기는 한 줄 표와 두 줄 표를 채우는 첫걸음.
b = SetBuilder(1342, '동적 계획법 첫 실습: 표를 앞에서부터 채우기',
               '작은 답을 표에 적어 두고 큰 답을 만드는 연습입니다. 막힌 칸이 있는 계단을 오르는 방법의 수, 가장 싼 계단, 이어진 구간의 가장 큰 합, 막힌 칸이 있는 격자의 길 수를 풉니다. 표를 만들고 읽는 코드는 써 두었으니 점화식 한두 줄만 채우면 됩니다.',
               'linux', '알고리즘', 210, 210, '🪜',
               [{"title": "Wikipedia: Dynamic programming", "url": "https://en.wikipedia.org/wiki/Dynamic_programming"},
                {"title": "Wikipedia: Maximum subarray problem", "url": "https://en.wikipedia.org/wiki/Maximum_subarray_problem"}], 1342)
b.use_case = '"경우가 너무 많아 다 해 볼 수 없는" 문제에서 무엇을 적어 두면 되는지 찾는 감을 잡을 수 있어요.'

first(b, chk, 'blocked_stairs', '막힌 칸이 있는 계단',
      '0번 칸에서 시작해 한 번에 **1칸이나 2칸** 오릅니다. 막힌 칸은 밟을 수 없습니다. n번 칸에 정확히 닿는 방법은 몇 가지인가요? 갈 수 없으면 0 입니다.\n\n표 `ways[i]` 의 뜻은 "i번 칸에 닿는 방법의 수" 입니다.\n\n입력 첫 줄은 n, 둘째 줄은 막힌 칸 번호들입니다. 막힌 칸이 없으면 둘째 줄이 없거나 비어 있습니다.\n\n입력 크기: 1 ≤ n ≤ 80, 막힌 칸은 1 이상 n 이하',
      'i번 칸에 오기 바로 전에는 i - 1번이나 i - 2번 칸에 있었습니다. 두 경우의 방법 수를 더하면 됩니다. 막힌 칸은 0 으로 두면 뒤 칸에 저절로 더해지지 않습니다. i 가 1 이면 i - 2 칸이 없습니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, blocked = data[0], set(data[1:])
    ways = [0] * (n + 1)
    ways[0] = 1                        # 처음 자리에 있는 방법은 한 가지
    for i in range(1, n + 1):
        if i in blocked:
            continue
        #< ways[i] 를 앞의 두 칸으로 구하기 | pass
        ways[i] = ways[i - 1]
        if i >= 2:
            ways[i] += ways[i - 2]
        #>
    print(ways[n])

main()
''',
      '칸마다 한 번씩 O(n). 모든 길을 하나씩 세면 n = 80 에서 약 4 x 10¹⁶ 가지다\nways[-1] 은 파이썬에서 오류가 아니라 맨 끝 칸이다. i >= 2 를 확인하는 까닭이다',
      '5\n3\n',
      '''
def cases():
    return ['1\\n', '1\\n1\\n', '2\\n', '4\\n2 3\\n', '6\\n1\\n', '10\\n\\n', '80\\n', '80\\n7 20 41\\n', '30\\n29\\n']
''',
      '''
import sys
from functools import lru_cache
d = list(map(int, sys.stdin.read().split()))
@lru_cache(None)
def f(i):
    if i == d[0]: return 1
    return sum(f(j) for j in (i + 1, i + 2) if j <= d[0] and j not in d[1:])
if d: print(f(0))
''', why='3번을 밟을 수 없으니 2번에서 4번으로 건너뛰어야 합니다. 2번까지 2가지, 4번에서 5번은 1가지라 2 입니다')

first(b, chk, 'cheap_stairs', '가장 싼 계단',
      '계단 n 칸에 밟는 비용이 적혀 있습니다. 첫 칸이나 둘째 칸에서 시작해 한 번에 1칸이나 2칸 오르고, **마지막 칸은 반드시** 밟습니다. 밟은 칸의 비용 합이 가장 작을 때 그 합을 출력하세요.\n\n표 `best[i]` 의 뜻을 "i번 칸을 밟았을 때까지의 가장 작은 합" 으로 정했습니다. 칸은 0번부터 셉니다.\n\n입력 첫 줄은 n, 둘째 줄은 비용 n 개입니다.\n\n입력 크기: 1 ≤ n ≤ 1,000, 비용은 0 이상 10,000 이하',
      '0번과 1번 칸은 바로 시작할 수 있으니 자기 비용뿐입니다. 2번부터는 바로 앞 칸에서 왔는지 두 칸 앞에서 왔는지 둘 중 **싼 쪽**에 자기 비용을 더합니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, cost = data[0], data[1:]
    best = cost[:]                     # 0번과 1번 칸은 이대로 맞다
    for i in range(2, n):
        #< best[i] 를 best[i-1], best[i-2] 로 구하기 | pass
        best[i] = min(best[i - 1], best[i - 2]) + cost[i]
        #>
    print(best[n - 1])

main()
''',
      'O(n). 앞 문제의 "더하기" 가 "더 작은 쪽 고르기" 로 바뀌었을 뿐 표를 채우는 모양은 같다\n그때그때 싼 칸을 밟는 방법은 틀릴 수 있다. 1 100 100 1 처럼 당장 싼 칸이 비싼 길로 이어지기도 한다',
      '5\n10 1 20 1 30\n',
      '''
def cases():
    r = random.Random(2)
    return ['1\\n7\\n', '2\\n5 3\\n', '3\\n9 1 4\\n', '4\\n1 100 100 1\\n', '6\\n0 0 0 0 0 0\\n'] + ['%d\\n%s\\n' % (n, ' '.join(str(r.randint(0, 10000)) for _ in range(n))) for n in (8, 100, 1000)]
''',
      '''
import sys, heapq
d = list(map(int, sys.stdin.read().split()))
if d:
    n, c = d[0], d[1:]
    h = [(c[i], i) for i in range(min(2, n))]; seen = set(); heapq.heapify(h)
    while h:
        s, i = heapq.heappop(h)
        if i == n - 1: print(s); break
        if i in seen: continue
        seen.add(i)
        for j in (i + 1, i + 2):
            if j < n: heapq.heappush(h, (s + c[j], j))
''', why='1번, 3번, 4번 칸을 밟아 1 + 1 + 30 = 32 입니다')

first(b, chk, 'best_run', '이어진 구간의 가장 큰 합',
      '날마다 디스크 사용량의 변화(GB)가 주어집니다. 줄어든 날은 음수입니다. **이어진 며칠**의 합이 가장 큰 값을 출력하세요. 하루 이상은 골라야 합니다.\n\n표의 뜻을 "**i일에서 끝나는** 구간의 가장 큰 합" 으로 정합니다. 바로 앞의 값만 쓰므로 표 대신 변수 `end` 하나로 충분합니다.\n\n입력 첫 줄은 n, 둘째 줄은 변화량 n 개입니다.\n\n입력 크기: 1 ≤ n ≤ 1,000, 값은 -10,000 이상 10,000 이하',
      '오늘에서 끝나는 구간은 두 가지입니다. 어제에서 끝나는 구간에 오늘을 잇거나, 오늘부터 새로 시작하거나. 어제까지의 합이 음수라면 잇는 것이 손해입니다. 답은 모든 날의 `end` 중 가장 큰 값입니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    nums = data[1:]
    end = nums[0]                      # 지금 날에서 끝나는 가장 큰 합
    answer = nums[0]
    for x in nums[1:]:
        #< end 를 고치고, answer 보다 크면 answer 도 고치기 | pass
        end = max(end + x, x)
        answer = max(answer, end)
        #>
    print(answer)

main()
''',
      'O(n). 시작과 끝을 모두 짝지으면 O(n²)\n값이 모두 음수면 가장 덜 나쁜 하루가 답이다. answer 를 0 으로 시작하면 여기서 틀린다',
      '7\n3 -5 4 2 -1 6 -9\n',
      '''
def cases():
    r = random.Random(3)
    return ['1\\n-3\\n', '1\\n0\\n', '4\\n-5 -2 -8 -3\\n', '3\\n1 2 3\\n', '3\\n5 -9 6\\n'] + ['%d\\n%s\\n' % (n, ' '.join(str(r.randint(-10000, 10000)) for _ in range(n))) for n in (10, 100, 1000)]
''',
      '''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    p, low, best = 0, 0, -10**9
    for x in d[1:]:
        p += x; best = max(best, p - low); low = min(low, p)
    print(best)
''', why='4 + 2 - 1 + 6 = 11 입니다. 앞의 3 - 5 는 음수라 이어 붙이지 않습니다')

first(b, chk, 'grid_paths', '격자를 지나는 길의 수',
      'r 줄 c 칸 창고에서 왼쪽 위에서 오른쪽 아래까지 갑니다. **오른쪽이나 아래로만** 움직이고 `#` 칸은 지날 수 없습니다. 가는 길은 몇 가지인가요?\n\n표 `ways[i][j]` 의 뜻은 "i줄 j칸에 닿는 길의 수" 입니다.\n\n입력은 창고 모양이고, 지날 수 있는 칸은 `.` 입니다. 출발 칸이나 도착 칸이 막혀 있을 수도 있습니다.\n\n입력 크기: 1 ≤ r, c ≤ 30',
      '칸 (i, j) 에는 위 `ways[i-1][j]` 나 왼쪽 `ways[i][j-1]` 에서만 올 수 있습니다. 둘을 더합니다. 맨 윗줄에는 위가 없고 맨 왼쪽 칸에는 왼쪽이 없으니 있을 때만 더하세요.',
      '''
import sys

def main():
    grid = sys.stdin.read().split()
    if not grid:
        return
    r, c = len(grid), len(grid[0])
    ways = [[0] * c for _ in range(r)]
    for i in range(r):
        for j in range(c):
            if grid[i][j] == '#':
                continue               # 막힌 칸은 0 그대로
            if i == 0 and j == 0:
                ways[i][j] = 1
                continue
            #< 위와 왼쪽에서 오는 길의 수를 더하기 | pass
            if i > 0:
                ways[i][j] += ways[i - 1][j]
            if j > 0:
                ways[i][j] += ways[i][j - 1]
            #>
    print(ways[r - 1][c - 1])

main()
''',
      '칸마다 한 번씩 O(r x c)\n위에서 아래로, 왼쪽에서 오른쪽으로 채우니 쓸 두 값이 늘 먼저 구해져 있다. 표를 채우는 순서는 이렇게 점화식이 정한다',
      '...\n.#.\n...\n',
      '''
def cases():
    r = random.Random(4)
    def g(a, b, p): return ''.join(''.join('#' if r.random() < p and (i, j) not in ((0, 0), (a - 1, b - 1)) else '.' for j in range(b)) + '\\n' for i in range(a))
    return ['.\\n', '#\\n', '#.\\n..\\n', '..\\n.#\\n', '....\\n', '.\\n.\\n', '..#\\n.#.\\n#..\\n', g(5, 6, .15), g(12, 9, .1), g(30, 30, 0), g(30, 30, .1)]
''',
      '''
import sys
from collections import Counter
g = sys.stdin.read().split()
if g:
    r, c = len(g), len(g[0])
    cur = Counter({0: 1} if g[0][0] == '.' else {})
    for s in range(1, r + c - 1):  # 대각선마다 한 걸음씩
        nx = Counter()
        for i, v in cur.items():
            for a in (i, i + 1):
                j = s - a
                if a < r and 0 <= j < c and g[a][j] == '.': nx[a] += v
        cur = nx
    print(cur[r - 1])
''', why='가운데가 막혀 위쪽으로 도는 길과 아래쪽으로 도는 길 두 가지뿐입니다')

if __name__ == '__main__':
    preview(b)
