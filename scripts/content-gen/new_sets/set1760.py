import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1760: 알고리즘 단원 210(동적 계획법 기초) 코드 편집기 실습 4개. 이론은 1326.
# 겹침: 1303(계속 올라간 가장 긴 기록)·1315(겹치지 않게 고른 예약 점수)·1753 disk_sums(가능한 합만)와 달리 최소 개수와 가짓수, 배낭, 쉬는 간격, 격자 경로 복원.
b = SetBuilder(1760, '동적 계획법으로 풀기: 가장 적은 묶음 수, 예산 안의 배낭, 쉬는 간격, 가장 싼 길 되짚기',
               '파이썬 solution 함수를 써서 표를 채워 답을 만듭니다. 정해진 크기 묶음으로 요청 수를 딱 맞추는 최소 개수와 방법의 수, 디스크 용량 안에 가치가 가장 큰 백업 고르기, 며칠씩 쉬어야 하는 점검의 최대 점수, 표를 거슬러 가장 싼 길을 되짚기까지 풉니다.',
               'linux', '알고리즘', 210, 210, '🧩',
               [{"title": "Wikipedia: Dynamic programming", "url": "https://en.wikipedia.org/wiki/Dynamic_programming"},
                {"title": "Wikipedia: Knapsack problem", "url": "https://en.wikipedia.org/wiki/Knapsack_problem"}], 1760)
b.use_case = '한정된 용량·예산·일정 안에서 무엇을 고를지, 감이 아니라 표로 따져 가장 좋은 답을 낼 수 있어요.'

fn(b, 'pack_count', '묶음 크기로 정확히 맞추기', 'sizes, target',
    r'''
요청을 정해진 크기의 묶음으로만 보낼 수 있습니다. 묶음 크기가 `sizes` 에 있고, 같은 크기를 몇 번이든 쓸 수 있습니다.

`target` 개를 **정확히** 만드는 데 필요한 가장 적은 묶음 수를 반환하세요. 만들 수 없으면 `-1` 입니다.
''', r'''
1 ≤ `sizes` 의 길이 ≤ 24 (서로 다름)
0 ≤ `target` ≤ 100,000
''',
    [([5, 1, 4], 8),
     ([5, 3], 4)],
    ['4 + 4 로 **2** 묶음입니다. 큰 것부터 쓰면 5 + 1 + 1 + 1 로 네 묶음이나 됩니다.',
     '3 하나로는 모자라고 그다음은 5 라 **-1** 입니다.'],
    '큰 묶음부터 쓰면 최소가 아닐 수 있습니다. `best[v]` 를 v 를 만드는 가장 적은 묶음 수로 두세요. 마지막에 쓴 묶음의 크기가 w 라면 그 앞은 `best[v - w]` 이니, 모든 크기에 대해 `best[v - w] + 1` 을 비교합니다. 시작은 `best[0] = 0` 입니다.',
    r'''
def solution(sizes, target):
    INF = float('inf')
    best = [0] + [INF] * target              # best[v]: v 를 만드는 가장 적은 묶음 수
    for w in sizes:
        for v in range(w, target + 1):
            if best[v - w] + 1 < best[v]:
                best[v] = best[v - w] + 1
    return -1 if best[target] == INF else best[target]
''', r'''
크기 n 개 × 칸 T 개: O(n × T). 작은 v 부터 고치므로 같은 크기를 여러 번 쓴다
만들 수 없는 칸은 무한대로 두면 비교에서 저절로 빠진다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    f = lambda a, t: f'{len(a)} {t}\n{" ".join(map(str, a))}\n'
    return [f([3], 0), f([3], 7), f([2, 4], 7), f([1, 5, 8], 10), f([7, 3], 7), f([50], 10)] + [f(r.sample(range(1, h), k), t) for h, k, t in ((8, 3, 12), (10, 4, 20), (15, 4, 31), (9, 5, 18), (20, 3, 40), (30, 3, 47))]
def big():
    r = random.Random(2); a = r.sample(range(2, 200), 24)
    return f'24 100000\n{" ".join(map(str, a))}\n'
''',
    read='(I(t[2:]), int(t[1]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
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
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split()[1].replace('none', '-1')
''')

fn(b, 'backup_pick', '용량 안에서 가치가 가장 큰 백업 고르기', 'files, capacity',
    r'''
백업 파일이 `files` 에 `[크기(GB), 중요도]` 로 있습니다. 디스크 `capacity` GB 에 **통째로만**, 각각 한 번만 담을 수 있습니다.

담을 수 있는 **중요도 합의 최댓값**을 반환하세요.
''', r'''
1 ≤ `files` 의 길이 ≤ 200
0 ≤ `capacity` ≤ 30,000
''',
    [([[5, 60], [4, 40], [6, 70], [3, 50]], 10),
     ([[8, 100]], 5)],
    ['크기 6 과 3 을 담으면 9 GB 에 중요도 70 + 50 = **120** 입니다. 6 + 4 는 110, 5 + 4 는 100 에 그칩니다.',
     '들어가는 파일이 없어 **0** 입니다.'],
    '용량마다 가장 큰 중요도를 적은 표를 파일마다 고칩니다. 파일을 한 번만 쓰려면 "이 파일을 넣기 전" 의 값을 봐야 하니, 큰 용량부터 고치거나 새 줄을 따로 만드세요. 파이썬에서는 칸마다 반복문을 돌기보다 줄을 통째로 만드는 편이 몇 배 빠릅니다.',
    r'''
def solution(files, capacity):
    best = [0] * (capacity + 1)              # best[c]: 용량 c 안의 최대 중요도
    for w, v in files:
        if w > capacity:
            continue
        # 새 줄 = 안 담기(best[c]) 와 담기(best[c - w] + v) 중 큰 값. 오른쪽은 모두 담기 전 값이다
        best = best[:w] + [a if a >= b + v else b + v for a, b in zip(best[w:], best)]
    return best[capacity]
''', r'''
0/1 배낭 O(n × C). 새 줄을 옛 줄로만 만드니 같은 파일을 두 번 쓰지 않는다
파일을 고르는 방법은 2^n 가지지만, 용량마다 가장 좋은 값 하나만 남기면 된다
''',
    gen=r'''
def gen(r, n, C, w, v):
    return f'{n} {C}\n' + ''.join(f'{r.randint(1, w)} {r.randint(1, v)}\n' for _ in range(n))
def cases():
    r = random.Random(3)
    return ['1 0\n1 5\n', '1 5\n5 9\n', '2 3\n4 9\n5 9\n', '3 6\n6 10\n2 5\n3 5\n'] + [gen(r, *a) for a in ((5, 12, 8, 9), (8, 20, 9, 5), (10, 30, 12, 20), (12, 25, 6, 3), (13, 60, 20, 100), (12, 500, 90, 9))]
def big(): return gen(random.Random(4), 200, 30000, 900, 10 ** 6)
''',
    read='([I(t[i:i + 2]) for i in range(2, len(t), 2)], int(t[1]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n, C = d[:2]; best = (0, 0)
            def go(i, s, v):
                nonlocal best
                if s > C: return
                if i == n: best = max(best, (v, -s)); return
                go(i + 1, s, v); go(i + 1, s + d[2 + 2 * i], v + d[3 + 2 * i])
            go(0, 0, 0); print('value', best[0]); print('size', -best[1])
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'rest_gap', '며칠씩 쉬어야 하는 점검의 최대 점수', 'scores, k',
    r'''
날마다 점검하면 얻는 점수가 `scores` 에 있습니다(음수면 손해). 한 번 점검하면 그 뒤 **`k` 일 동안**은 점검할 수 없습니다. `k` 가 0 이면 제한이 없습니다.

점검할 날을 골라 얻을 수 있는 **점수 합의 최댓값**을 반환하세요. 하루도 고르지 않아도 됩니다(합 0).
''', r'''
1 ≤ `scores` 의 길이 ≤ 200,000
0 ≤ `k`
''',
    [([5, 1, 2, 10, 6, 2, 7], 2),
     ([3, 8, 4], 1)],
    ['1일(5), 4일(10), 7일(7)은 사이에 이틀씩 쉬니 모두 고를 수 있습니다. 합은 **22** 입니다.',
     '가운데 8 하나를 고르면 **8** 이고, 양쪽 3 + 4 는 7 입니다.'],
    '`best[i]` 를 "i일까지만 볼 때의 최댓값" 이라 하면, i일을 안 고르면 `best[i-1]`, 고르면 `best[i-k-1] + 점수` 입니다(번호가 0 보다 작아지면 0). 고를 때마다 앞의 모든 날을 다시 훑으면 느립니다.',
    r'''
def solution(scores, k):
    n = len(scores)
    best = [0] * (n + 1)                      # best[i]: i일까지만 볼 때의 최댓값
    for i in range(1, n + 1):
        take = scores[i - 1] + best[max(0, i - k - 1)]
        best[i] = max(best[i - 1], take)
    return best[n]
''', r'''
상태 n 개, 상태마다 두 경우: O(n)
best[i-1] 에 이미 앞의 모든 선택이 들어 있어 다시 훑을 필요가 없다
''',
    gen=r'''
def cases():
    r = random.Random(5)
    f = lambda a, k: f'{len(a)} {k}\n{" ".join(map(str, a))}\n'
    return [f([5], 0), f([-3], 2), f([0, 0], 0), f([1, 1, 1], 1), f([3, 3], 9), f([4, -1, 4], 0)] + [f([r.randint(lo, hi) for _ in range(n)], k) for n, k, lo, hi in ((6, 1, -3, 9), (9, 2, -5, 5), (12, 0, -4, 4), (14, 3, 1, 9), (15, 1, 1, 3), (14, 2, 0, 2))]
def big():
    r = random.Random(6)
    return f'200000 10000\n{" ".join(str(r.randint(-1000, 10000)) for _ in range(200000))}\n'
''',
    read='(I(t[2:]), int(t[1]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n, K = d[:2]; a = d[2:]; best = None
            # 모든 고르기를 만들어 (합, 뒤에서부터 본 고름 표시)로 비교한다
            def go(i, nxt, s, pick):
                nonlocal best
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
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'cheap_path', '격자에서 가장 싼 길 되짚기', 'grid',
    r'''
`grid` 의 왼쪽 위 칸에서 오른쪽 아래 칸까지 **오른쪽(R)이나 아래(D)로만** 갑니다. 칸마다 지나는 비용이 있고 `-1` 인 칸은 막혀 있습니다. 시작 칸과 끝 칸의 비용도 셉니다.

비용 합이 가장 작은 길을 `"DDR"` 처럼 이동 방향을 이은 문자열로 반환하세요. 합이 같은 길이 여럿이면 **사전순으로 앞선 것**(D 가 R 보다 앞)이고, 갈 수 없으면 `"blocked"` 입니다. 칸이 하나뿐이고 막히지 않았으면 빈 문자열입니다.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 800
0 ≤ 비용
''',
    [([[1, 3, 1], [1, -1, 2], [1, 1, 1]],),
     ([[1, -1], [-1, 1]],)],
    ['- 아래로 돌아가면 1 + 1 + 1 + 1 + 1 = 5\n- 위로 돌아가면 1 + 3 + 1 + 2 + 1 = 8\n\n싼 쪽은 아래 두 번, 오른쪽 두 번인 **DDRR** 입니다.',
     '오른쪽도 아래도 막혀 있어 **blocked** 입니다.'],
    '앞에서부터 채우면 되짚을 때 뒤에서부터 정해져 사전순을 맞추기 어렵습니다. **도착점에서 거꾸로** "이 칸에서 끝까지 가는 최소 비용" 을 채우면, 시작점에서 앞으로 걸으며 아래와 오른쪽 중 싼 쪽(같으면 아래)으로 가면 됩니다. 막힌 칸과 바깥은 아주 큰 값으로 두세요.',
    r'''
def solution(grid):
    R, C = len(grid), len(grid[0])
    INF = float('inf')
    rest = [[INF] * (C + 1) for _ in range(R + 1)]      # 이 칸에서 끝까지의 최소 비용(자신 포함)
    for r in range(R - 1, -1, -1):
        row, below, cost = rest[r], rest[r + 1], grid[r]
        for c in range(C - 1, -1, -1):
            if cost[c] < 0:
                continue
            if r == R - 1 and c == C - 1:
                row[c] = cost[c]
            else:
                a, b = below[c], row[c + 1]
                row[c] = cost[c] + (a if a < b else b)
    if rest[0][0] == INF:
        return 'blocked'
    path, r, c = [], 0, 0
    while (r, c) != (R - 1, C - 1):                     # 앞으로 걸으며 싼 쪽으로
        if rest[r + 1][c] <= rest[r][c + 1]:
            path.append('D')
            r += 1
        else:
            path.append('R')
            c += 1
    return ''.join(path)
''', r'''
칸마다 두 방향 비교: O(R × C). 거꾸로 채우면 앞으로 걸으면서 답을 바로 읽을 수 있다
오른쪽·아래로만 가니 순환이 없어 표로 된다. 네 방향으로 갈 수 있으면 다익스트라를 쓴다
''',
    gen=r'''
def gen(r, R, C, hi, p):
    return f'{R} {C}\n' + ''.join(' '.join(str(-1 if r.random() < p and 0 < i + j < R + C - 2 else r.randint(0, hi)) for j in range(C)) + '\n' for i in range(R))
def cases():
    r = random.Random(7)
    return ['1 1\n5\n', '1 1\n-1\n', '1 3\n1 2 3\n', '3 1\n1\n-1\n1\n', '2 2\n0 0\n0 0\n', '2 2\n1 -1\n-1 1\n'] + [gen(r, *a) for a in ((3, 3, 2, 0), (4, 5, 3, .1), (5, 5, 9, .2), (6, 7, 1, .1), (8, 7, 5, .15), (6, 6, 4, .35), (2, 9, 3, 0))]
def big(): return gen(random.Random(8), 700, 800, 99, .1)
''',
    read='(lambda c, v: ([v[i:i + c] for i in range(0, len(v), c)],))(int(t[1]), I(t[2:]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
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
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split()[-1].replace('stay', '')
''')

if __name__ == '__main__':
    preview(b)
