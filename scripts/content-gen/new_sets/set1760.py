import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1760: 알고리즘 단원 210(동적 계획법 기초) 코드 편집기 실습 4개. 이론은 1326.
# 겹침: 1303(계속 올라간 가장 긴 기록)·1315(겹치지 않게 고른 예약 점수)·1753 disk_sums(가능한 합만)와 달리 최소 개수와 가짓수, 배낭, 쉬는 간격, 격자 경로 복원.
b = SetBuilder(1760, '동적 계획법으로 풀기: 가장 적은 묶음 수, 예산 안의 배낭, 쉬는 간격, 가장 싼 길 되짚기',
               '편집기에 파이썬 코드를 써서 표를 채워 답을 만듭니다. 정해진 크기 묶음으로 요청 수를 딱 맞추는 최소 개수와 방법의 수, 디스크 용량 안에 가치가 가장 큰 백업 고르기, 며칠씩 쉬어야 하는 점검의 최대 점수, 표를 거슬러 가장 싼 길을 되짚기까지 풉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 210, 210, '🧩',
               [{"title": "Wikipedia: Dynamic programming", "url": "https://en.wikipedia.org/wiki/Dynamic_programming"},
                {"title": "Wikipedia: Knapsack problem", "url": "https://en.wikipedia.org/wiki/Knapsack_problem"}], 1760)
b.use_case = '한정된 용량·예산·일정 안에서 무엇을 고를지, 감이 아니라 표로 따져 가장 좋은 답을 낼 수 있어요.'

lab(b, chk, 'pack_count', '묶음 크기로 정확히 맞추기',
    '요청을 정해진 크기의 묶음으로만 보낼 수 있습니다. 묶음 크기는 서로 다르고, 같은 크기를 몇 번이든 쓸 수 있습니다. 목표 T 를 **정확히** 만드는 데 필요한 가장 적은 묶음 수와, 만드는 방법의 수를 구하세요. 순서만 다른 것은 같은 방법입니다(1+2 와 2+1 은 하나).\n\n'
    '입력 첫 줄은 `n T`(T 는 0 이상), 둘째 줄은 묶음 크기 n 개(1 이상)입니다. `min 개수`, `ways 가짓수` 를 한 줄씩 출력하세요. 만들 수 없으면 `min none`, `ways 0` 입니다. 가짓수는 1,000,000,007 로 나눈 나머지로 출력합니다.'
    '\n\n입력 크기: n ≤ 24, T ≤ 100,000',
    '큰 묶음부터 쓰면 최소가 아닐 수 있습니다. `best[v]` 는 v 를 만드는 최소 개수로, 마지막 묶음 크기를 모두 비교합니다. 가짓수는 **묶음 크기를 바깥 반복**에 두고 작은 v 부터 `ways[v] += ways[v - 크기]` 하세요. v 를 바깥에 두면 순서가 다른 것을 따로 세게 됩니다. 시작은 best[0] = 0, ways[0] = 1 입니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    T, sizes = data[1], data[2:]
    MOD, INF = 1000000007, float('inf')
    best = [0] + [INF] * T
    ways = [1] + [0] * T
    for w in sizes:                          # 이 크기까지 쓸 수 있을 때
        for v in range(w, T + 1):
            if best[v - w] + 1 < best[v]:
                best[v] = best[v - w] + 1
            ways[v] = (ways[v] + ways[v - w]) % MOD
    print('min', 'none' if best[T] == INF else best[T])
    print('ways', ways[T])

main()
''',
    '크기 n 개 × 칸 T 개: O(n × T). 작은 v 부터 고치므로 같은 크기를 여러 번 쓴다\n0 을 만드는 방법은 "아무것도 안 쓰기" 하나라 ways[0] = 1. 가짓수가 나머지로 0 이 될 수 있으니 만들 수 없는지는 best 로 본다',
    '3 11\n5 1 4\n',
    r'''
def cases():
    r = random.Random(1)
    f = lambda a, t: f'{len(a)} {t}\n{" ".join(map(str, a))}\n'
    return [f([3], 0), f([3], 7), f([2, 4], 7), f([1, 5, 8], 10), f([7, 3], 7), f([50], 10)] + [f(r.sample(range(1, h), k), t) for h, k, t in ((8, 3, 12), (10, 4, 20), (15, 4, 31), (9, 5, 18), (20, 3, 40), (30, 3, 47))]
def big():
    r = random.Random(2); a = r.sample(range(2, 200), 24)
    return f'24 100000\n{" ".join(map(str, a))}\n'
''', r'''
import sys
sys.setrecursionlimit(10 ** 6)
d = list(map(int, sys.stdin.read().split()))
if d:
    T, a = d[1], d[2:]; res = []
    def go(i, left, k):
        if i == len(a):
            if left == 0: res.append(k)
            return
        for c in range(left // a[i] + 1): go(i + 1, left - c * a[i], k + c)
    go(0, T, 0)
    print('min', min(res) if res else 'none'); print('ways', len(res) % 1000000007)
''', why='5 + 5 + 1 의 3개가 가장 적습니다. 방법은 5 를 0·1·2번 쓰는 경우마다 3 + 2 + 1 = 6가지입니다')

lab(b, chk, 'backup_pick', '용량 안에서 가치가 가장 큰 백업 고르기',
    '백업 파일마다 크기(GB)와 중요도가 있습니다. 디스크 C GB 에 **통째로만**, 각각 한 번만 담을 수 있습니다. 중요도 합이 가장 큰 고르기를 찾고, 합이 같은 것 중에서는 **크기 합이 가장 작은** 것을 고릅니다.\n\n'
    '입력 첫 줄은 `n C`(C 는 0 이상), 다음 n 줄은 `크기 중요도`(둘 다 1 이상)입니다. `value 중요도합`, `size 크기합` 을 한 줄씩 출력하세요. 하나도 못 담으면 둘 다 0 입니다.'
    '\n\n입력 크기: n ≤ 200, C ≤ 30,000',
    '용량마다 가장 큰 중요도를 적은 표를 파일마다 고칩니다. 파일을 한 번만 쓰려면 "이 파일을 넣기 전" 의 값을 봐야 하니, 큰 용량부터 고치거나 새 줄을 따로 만드세요. 크기 합은 표를 다 채운 뒤 **가장 큰 값이 처음 나타나는 용량**으로 알 수 있습니다. 파이썬에서는 칸마다 반복문을 돌기보다 줄을 통째로 만드는 편이 몇 배 빠릅니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, C = data[0], data[1]
    best = [0] * (C + 1)                     # best[c]: 용량 c 안의 최대 중요도
    for k in range(2, 2 + 2 * n, 2):
        w, v = data[k], data[k + 1]
        if w > C:
            continue
        # 새 줄 = 안 담기(best[c]) 와 담기(best[c - w] + v) 중 큰 값. 오른쪽은 모두 담기 전 값이다
        best = best[:w] + [a if a >= b + v else b + v for a, b in zip(best[w:], best)]
    print('value', best[C])
    print('size', best.index(best[C]))

main()
''',
    '0/1 배낭 O(n × C). 새 줄을 옛 줄로만 만드니 같은 파일을 두 번 쓰지 않는다\n용량을 줄여도 값이 같으면 남는 자리가 있던 것이라, 값이 처음 나타나는 용량이 그 값을 내는 가장 작은 크기 합',
    '4 10\n5 60\n4 40\n6 70\n3 50\n',
    r'''
def gen(r, n, C, w, v):
    return f'{n} {C}\n' + ''.join(f'{r.randint(1, w)} {r.randint(1, v)}\n' for _ in range(n))
def cases():
    r = random.Random(3)
    return ['1 0\n1 5\n', '1 5\n5 9\n', '2 3\n4 9\n5 9\n', '3 6\n6 10\n2 5\n3 5\n'] + [gen(r, *a) for a in ((5, 12, 8, 9), (8, 20, 9, 5), (10, 30, 12, 20), (12, 25, 6, 3), (13, 60, 20, 100), (12, 500, 90, 9))]
def big(): return gen(random.Random(4), 200, 30000, 900, 10 ** 6)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, C = d[:2]; best = (0, 0)
    def go(i, s, v):
        global best
        if s > C: return
        if i == n: best = max(best, (v, -s)); return
        go(i + 1, s, v); go(i + 1, s + d[2 + 2 * i], v + d[3 + 2 * i])
    go(0, 0, 0); print('value', best[0]); print('size', -best[1])
''', why='6 + 4 는 110, 5 + 4 는 100, 6 + 3 은 120, 5 + 3 은 110 이라 크기 9 에 중요도 120 이 가장 좋습니다')

lab(b, chk, 'rest_gap', '며칠씩 쉬어야 하는 점검의 최대 점수',
    '날마다 점검하면 얻는 점수가 정해져 있습니다(음수면 손해). 한 번 점검하면 그 뒤 **K 일 동안**은 점검할 수 없습니다(K = 1 이면 이틀 연속만 안 됨, K = 0 이면 제한 없음). 점검할 날을 골라 점수 합을 가장 크게 하세요. 하루도 안 골라도 됩니다(합 0).\n\n'
    '입력 첫 줄은 `n K`(K 는 0 이상), 둘째 줄은 1일부터 n일까지의 점수입니다. 첫 줄에 `score 합`, 둘째 줄에 고른 날 번호를 커지는 순서로 공백으로 이어 출력하세요(없으면 `none`). 합이 같은 방법이 여럿이면 **뒤에서부터 보며 고르지 않아도 되는 날은 고르지 않은** 방법으로 답합니다. 즉, n일부터 거꾸로 보면서 그 날을 빼도 최댓값이 그대로면 뺍니다.'
    '\n\n입력 크기: n ≤ 200,000',
    '`d[i]` 를 "i일까지만 볼 때의 최댓값" 이라 하면, i일을 안 고르면 `d[i-1]`, 고르면 `d[i-K-1] + 점수` 입니다(번호가 0 보다 작아지면 0). 다 채운 뒤 n일부터 거꾸로 보며 `d[i] == d[i-1]` 이면 안 고른 날이니 하루 앞으로, 아니면 고른 날이니 적고 K + 1 일 앞으로 가세요. 고를 때마다 앞 K 일을 다시 훑으면 K 가 클 때 느립니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, K = data[0], data[1]
    d = [0] * (n + 1)
    for i in range(1, n + 1):
        take = data[1 + i] + d[max(0, i - K - 1)]
        d[i] = take if take > d[i - 1] else d[i - 1]
    days, i = [], n
    while i > 0:
        if d[i] == d[i - 1]:
            i -= 1                            # 안 골라도 되는 날
        else:
            days.append(i)
            i -= K + 1
    print('score', d[n])
    print(*reversed(days)) if days else print('none')

main()
''',
    '상태 n 개, 상태마다 두 경우: O(n). 되짚기도 O(n)\n표만 있으면 무엇을 골랐는지 따로 적지 않아도 이웃 칸을 비교해 알아낼 수 있다',
    '7 2\n5 1 2 10 6 2 7\n',
    r'''
def cases():
    r = random.Random(5)
    f = lambda a, k: f'{len(a)} {k}\n{" ".join(map(str, a))}\n'
    return [f([5], 0), f([-3], 2), f([0, 0], 0), f([1, 1, 1], 1), f([3, 3], 9), f([4, -1, 4], 0)] + [f([r.randint(lo, hi) for _ in range(n)], k) for n, k, lo, hi in ((6, 1, -3, 9), (9, 2, -5, 5), (12, 0, -4, 4), (14, 3, 1, 9), (15, 1, 1, 3), (14, 2, 0, 2))]
def big():
    r = random.Random(6)
    return f'200000 2000\n{" ".join(str(r.randint(-1000, 10000)) for _ in range(200000))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, K = d[:2]; a = d[2:]; best = None
    # 모든 고르기를 만들어 (합, 뒤에서부터 본 고름 표시)로 비교한다
    def go(i, nxt, s, pick):
        global best
        if i == n:
            key = (s, [-(j in pick) for j in range(n - 1, -1, -1)])
            if best is None or key > best[0]: best = (key, pick)
            return
        go(i + 1, nxt, s, pick)
        if i >= nxt: go(i + 1, i + K + 1, s + a[i], pick + (i,))
    if n > 100:  # 쉬는 K 일을 매번 다시 훑는 풀이의 시간만 잰다
        e = [0] * (n + 1)
        for i in range(n): e[i + 1] = max(0, a[i] + max([0] + [e[j] for j in range(i - K + 1)] if i < K else [e[j] for j in range(max(0, i - 2 * K), i - K + 1)]))
    go(0, 0, 0, ()); print('score', best[0][0]); print(*[i + 1 for i in best[1]] or ['none'])
''', why='1일(5), 4일(10), 7일(7)이 사흘씩 떨어져 있어 모두 고를 수 있습니다')

lab(b, chk, 'cheap_path', '격자에서 가장 싼 길 되짚기',
    'R × C 격자의 왼쪽 위에서 오른쪽 아래까지 **오른쪽(R)이나 아래(D)로만** 갑니다. 칸마다 지나는 비용(0 이상)이 있고 `-1` 인 칸은 막혀 있습니다. 시작과 끝 칸의 비용도 셉니다.\n\n'
    '입력 첫 줄은 `R C`, 다음 R 줄은 칸 비용 C 개씩입니다. 첫 줄에 `cost 합`, 둘째 줄에 길을 `R` 과 `D` 를 붙여 쓴 글자로 출력하세요. 합이 같은 길이 여럿이면 글자가 **사전순으로 앞선 것**(D 가 R 보다 앞)입니다. 갈 수 없으면 `blocked` 한 줄, 칸이 하나뿐이면 둘째 줄은 `stay` 입니다.'
    '\n\n입력 크기: R, C ≤ 800',
    '앞에서부터 채우면 되짚을 때 뒤에서부터 정해져 사전순을 맞추기 어렵습니다. **도착점에서 거꾸로** "이 칸에서 끝까지 가는 최소 비용" 을 채우면, 시작점에서 앞으로 걸으며 아래와 오른쪽 중 싼 쪽(같으면 아래)으로 가면 됩니다. 막힌 칸과 바깥은 아주 큰 값으로 두세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    R, C = data[0], data[1]
    INF = float('inf')
    cell = [data[2 + r * C:2 + (r + 1) * C] for r in range(R)]
    rest = [[INF] * (C + 1) for _ in range(R + 1)]      # 이 칸에서 끝까지의 최소 비용(자신 포함)
    for r in range(R - 1, -1, -1):
        row, below, cost = rest[r], rest[r + 1], cell[r]
        for c in range(C - 1, -1, -1):
            if cost[c] < 0:
                continue
            if r == R - 1 and c == C - 1:
                row[c] = cost[c]
            else:
                a, b = below[c], row[c + 1]
                row[c] = cost[c] + (a if a < b else b)
    if rest[0][0] == INF:
        print('blocked')
        return
    path, r, c = [], 0, 0
    while (r, c) != (R - 1, C - 1):
        if rest[r + 1][c] <= rest[r][c + 1]:
            path.append('D')
            r += 1
        else:
            path.append('R')
            c += 1
    print('cost', rest[0][0])
    print(''.join(path) or 'stay')

main()
''',
    '칸마다 두 방향 비교: O(R × C). 거꾸로 채우면 앞으로 걸으면서 답을 바로 읽을 수 있다\n오른쪽·아래로만 가니 순환이 없어 표로 된다. 네 방향으로 갈 수 있으면 다익스트라를 쓴다',
    '3 4\n1 3 1 1\n1 -1 2 9\n1 1 1 1\n',
    r'''
def gen(r, R, C, hi, p):
    return f'{R} {C}\n' + ''.join(' '.join(str(-1 if r.random() < p and 0 < i + j < R + C - 2 else r.randint(0, hi)) for j in range(C)) + '\n' for i in range(R))
def cases():
    r = random.Random(7)
    return ['1 1\n5\n', '1 1\n-1\n', '1 3\n1 2 3\n', '3 1\n1\n-1\n1\n', '2 2\n0 0\n0 0\n', '2 2\n1 -1\n-1 1\n'] + [gen(r, *a) for a in ((3, 3, 2, 0), (4, 5, 3, .1), (5, 5, 9, .2), (6, 7, 1, .1), (8, 7, 5, .15), (6, 6, 4, .35), (2, 9, 3, 0))]
def big(): return gen(random.Random(8), 700, 800, 99, .1)
''', r'''
import sys
sys.setrecursionlimit(10000)
d = list(map(int, sys.stdin.read().split()))
if d:
    R, C = d[:2]
    def go(r, c):
        if r == R or c == C or d[2 + r * C + c] < 0: return None
        if (r, c) == (R - 1, C - 1): return (d[2 + r * C + c], '')
        t = [(x[0], k + x[1]) for k, x in (('D', go(r + 1, c)), ('R', go(r, c + 1))) if x]
        return (min(t)[0] + d[2 + r * C + c], min(t)[1]) if t else None
    a = go(0, 0)
    print('cost %d\n%s' % (a[0], a[1] or 'stay') if a else 'blocked')
''', why='왼쪽 줄을 타고 내려가 맨 아래 줄로 가면 1 여섯 칸이라 6 입니다')

if __name__ == '__main__':
    preview(b)
