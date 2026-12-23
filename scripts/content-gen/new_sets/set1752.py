import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1752: 알고리즘 단원 202(누적 합·차분 배열·스위프 라인) 코드 편집기 실습 4개. 이론은 1318.
# 겹침: 1190 mem_ranges(차분 + 자르기·최장 구간)의 앞 단계인 기본 차분, 2차원 차분, 차분을 두 번 쌓기(1씩 커지는 더하기), 질문까지 사건으로 섞는 스위프. 1165 min_rooms·1173 quorum_lost 는 최댓값·모자란 시간, 여기는 임의 시각에 가장 먼저 시작한 접속(1177 의 겹침 수 세기와 다름).
b = SetBuilder(1752, '차분 배열과 스위프 라인으로 풀기: 구간 더하기, 사각형 더하기, 1씩 커지는 더하기, 시각 질문',
               '파이썬 solution 함수를 써서 구간을 한 칸씩 돌지 않고 처리합니다. 가장 기본인 구간 더하기부터 서버 × 시간 표의 사각형 더하기, 시간이 갈수록 1씩 커지는 더하기, 아무 시각이나 물어보면 그때 가장 오래 열려 있던 접속을 답하는 스위프 라인까지 단계로 올라갑니다.',
               'linux', '알고리즘', 202, 202, '📏',
               [{"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"}], 1752)
b.use_case = '기간이 겹치는 예약·할당·접속 수십만 건을 시각마다 돌지 않고 한 번에 합쳐, 시간대별 값을 바로 낼 수 있어요.'

fn(b, 'range_add', '구간에 더하기를 모두 받은 뒤의 값', 'n, bookings',
    r'''
서버 1번부터 `n` 번까지의 예약량이 모두 0 입니다. `bookings` 의 `[l, r, v]` 는 l번부터 r번까지(양 끝 포함) 모든 서버에 v 를 더합니다. v 는 음수일 수 있습니다.

모두 더한 뒤 1번부터 `n` 번까지의 값을 리스트로 반환하세요.
''', r'''
1 ≤ `n` ≤ 200,000
0 ≤ `bookings` 의 길이 ≤ 100,000
''',
    [(6, [[1, 4, 5], [3, 6, 2], [2, 3, -1]]),
     (3, [[2, 2, 7]])],
    ['- [1, 4, 5]: 5, 5, 5, 5, 0, 0\n- [3, 6, 2]: 5, 5, 7, 7, 2, 2\n- [2, 3, -1]: `5`, `4`, `6`, `7`, `2`, 2',
     '2번만 `7` 이고 나머지는 `0` 입니다.'],
    '예약마다 l~r 을 도는 대신, 차이 배열의 `l` 칸에 +v, `r + 1` 칸에 −v 만 적으세요. 다 적은 뒤 앞에서부터 누적하면 최종 값입니다. 배열은 n + 2 칸이면 끝에서 넘치지 않습니다.',
    r'''
def solution(n, bookings):
    diff = [0] * (n + 2)
    for l, r, v in bookings:            # 바뀌는 두 곳만 적는다
        diff[l] += v
        diff[r + 1] -= v
    answer, now = [], 0
    for i in range(1, n + 1):
        now += diff[i]
        answer.append(now)
    return answer
''', r'''
예약 하나가 두 칸, 마지막 누적 한 번: O(n + m)
차분 배열은 "바뀌는 곳" 만 적은 배열이고, 누적하면 원래 값으로 돌아온다
''',
    gen=r'''
def gen(r, n, m):
    rows = []
    for _ in range(m):
        a, b = sorted((r.randint(1, n), r.randint(1, n))); rows.append(f'{a} {b} {r.randint(-1000, 1000)}\n')
    return f'{n} {m}\n' + ''.join(rows)
def cases():
    r = random.Random(1)
    return ['1 1\n1 1 7\n', '3 0\n', '4 2\n4 4 1\n1 4 1\n', gen(r, 10, 5), gen(r, 100, 300), gen(r, 2000, 1000)]
def big(): return gen(random.Random(2), 200000, 100000)
''',
    read='(int(t[0]), [I(t[i:i + 3]) for i in range(2, len(t), 3)])', show='" ".join(map(str, r))',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; a = [0] * (n + 1)
    for k in range(m):
        l, r, v = d[2 + 3 * k:5 + 3 * k]
        for i in range(l, r + 1): a[i] += v
    print(*a[1:])
''')

fn(b, 'rect_add', '서버 × 시간 표에 사각형으로 더하기', 'rows, cols, loads',
    r'''
행이 서버, 열이 분인 `rows` × `cols` 표가 모두 0 입니다. `loads` 의 `[r1, c1, r2, c2, v]` 는 r1~r2 행, c1~c2 열(양 끝 포함, 1부터)의 모든 칸에 v 를 더합니다.

모두 더한 뒤 표에서 **가장 큰 값**을 반환하세요.
''', r'''
1 ≤ `rows`, `cols` ≤ 700
0 ≤ `loads` 의 길이 ≤ 60,000, 1 ≤ v
''',
    [(4, 5, [[1, 1, 2, 3, 3], [2, 2, 4, 4, 2], [2, 3, 2, 5, 1]]),
     (2, 2, [[1, 1, 1, 1, 5], [2, 2, 2, 2, 4]])],
    ['2행 3열은 세 부하가 모두 겹치는 칸이라 3 + 2 + 1 = **6** 으로 가장 큽니다.',
     '겹치는 칸이 없으니 큰 쪽인 **5** 입니다.'],
    '사각형 하나를 네 칸으로 바꿔 적습니다. 왼쪽 위에 +v, 아래 바깥과 오른쪽 바깥에 −v, 두 번 빠진 오른쪽 아래 바깥에 +v. 다 적은 뒤 행마다 가로로 누적하고, 그 결과를 위 행에 이어 세로로 누적하세요.',
    r'''
def solution(rows, cols, loads):
    diff = [[0] * (cols + 2) for _ in range(rows + 2)]
    for r1, c1, r2, c2, v in loads:         # 네 귀퉁이만 적는다
        diff[r1][c1] += v
        diff[r2 + 1][c1] -= v
        diff[r1][c2 + 1] -= v
        diff[r2 + 1][c2 + 1] += v
    above = [0] * (cols + 2)
    best = 0
    for r in range(1, rows + 1):
        row, cur = diff[r], 0
        for c in range(1, cols + 1):
            cur += row[c]                   # 가로 누적
            above[c] += cur                 # 세로 누적 = 이 칸의 값
            if above[c] > best:
                best = above[c]
    return best
''', r'''
부하마다 네 칸, 표 한 번 훑기: O(R×C + m)
행마다 1차원 차분을 쓰는 풀이는 O(m×R) 이라 부하가 많고 사각형이 크면 느리다
''',
    gen=r'''
def gen(r, R, C, m, T, full=False):
    rows = []
    for _ in range(m):
        a, b = sorted((r.randint(1, R), r.randint(1, R))); c, d = sorted((r.randint(1, C), r.randint(1, C)))
        if full: a, b = 1 + a % 9, R - b % 9
        rows.append(f'{a} {c} {b} {d} {r.randint(1, 9)}\n')
    return f'{R} {C} {m} {T}\n' + ''.join(rows)
def cases():
    r = random.Random(3)
    return ['1 1 0 0\n', '1 1 1 0\n1 1 1 1 5\n', '2 2 2 3\n1 1 2 2 3\n2 2 2 2 1\n', '3 4 1 0\n3 4 3 4 2\n', gen(r, 5, 6, 8, 10), gen(r, 20, 7, 40, 60), gen(r, 40, 50, 200, 250)]
def big(): return gen(random.Random(4), 700, 700, 60000, 110000, True)
''',
    read='(int(t[0]), int(t[1]), [I(t[i:i + 5]) for i in range(4, len(t), 5)])', show='str(r)',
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
            R, C, m, T = d[:4]; g = [[0] * (C + 1) for _ in range(R + 1)]
            for k in range(m):
                a, b, c, e, v = d[4 + 5 * k:9 + 5 * k]
                for i in range(a, c + 1):
                    for j in range(b, e + 1): g[i][j] += v
            x, i, j = max((g[i][j], -i, -j) for i in range(1, R + 1) for j in range(1, C + 1))
            print('max', x, -i, -j); print('over', sum(g[i][j] > T for i in range(1, R + 1) for j in range(1, C + 1)))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split()[1]
''')

fn(b, 'ramp_add', '1씩 커지는 부하를 더하기', 'n, ramps',
    r'''
배포를 시작하면 부하가 서서히 오릅니다. `ramps` 의 `[l, r]` 은 l분에 1, l+1분에 2, … r분에 r-l+1 만큼 부하를 더하고, r분이 지나면 한꺼번에 사라집니다.

모든 배포를 더했을 때 1분부터 `n` 분까지의 부하를 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 150,000
0 ≤ `ramps` 의 길이 ≤ 80,000, 1 ≤ l ≤ r ≤ `n`
''',
    [(7, [[2, 5], [4, 7]]),
     (3, [[1, 1], [1, 3]])],
    ['- [2, 5]: 0, 1, 2, 3, 4, 0, 0\n- [4, 7]: 0, 0, 0, 1, 2, 3, 4\n\n더하면 `0`, `1`, `2`, `4`, `6`, `3`, 4 입니다.',
     '1분에는 둘이 겹쳐 1 + 1 = `2`, 이어서 2, `3` 입니다.'],
    '1, 2, 3, … 은 "1씩 더하기" 를 한 번 더 누적한 것입니다. 그래서 차분을 두 번 쓰면 됩니다. 첫 배열에는 l 에 +1, r+1 에 -1 을 적어 누적하면 분마다 "늘어나는 양" 이 되고, 다시 누적하면 부하가 됩니다. 다만 r+1 에서 부하가 한꺼번에 사라져야 하니 두 번째 누적에서 r-l+1 을 따로 빼세요.',
    r'''
def solution(n, ramps):
    slope = [0] * (n + 2)       # 분마다 늘어나는 양의 차분
    drop = [0] * (n + 2)        # 끝난 배포가 한꺼번에 사라지는 양
    for l, r in ramps:
        slope[l] += 1
        slope[r + 1] -= 1
        drop[r + 1] += r - l + 1
    answer = []
    grow = load = 0
    for i in range(1, n + 1):
        grow += slope[i]                # 이번 분에 늘어나는 양
        load += grow - drop[i]
        answer.append(load)
    return answer
''', r'''
배포마다 세 칸, 훑기 한 번: O(n + m)
더하는 모양이 직선이면 차분을 두 번, 2차식이면 세 번 쌓는다. 끝에서 뚝 떨어지는 양은 따로 빼 준다
''',
    gen=r'''
def gen(r, n, m, q):
    pick = lambda: '%d %d\n' % tuple(sorted((r.randint(1, n), r.randint(1, n))))
    return f'{n} {m} {q}\n' + ''.join(pick() for _ in range(m + q))
def cases():
    r = random.Random(5)
    return ['1 1 1\n1 1\n1 1\n', '5 0 1\n1 5\n', '5 1 2\n1 5\n5 5\n1 5\n', '4 2 4\n4 4\n1 3\n1 1\n2 2\n3 3\n4 4\n', gen(r, 10, 6, 10), gen(r, 200, 100, 50), gen(r, 1000, 800, 200)]
def big(): return gen(random.Random(6), 150000, 80000, 80000)
def _all(c):
    d = c.split(); n, m = int(d[0]), int(d[1])
    return f'{n} {m} {n}\n' + ''.join(f'{d[3 + 2 * i]} {d[4 + 2 * i]}\n' for i in range(m)) + ''.join(f'{i} {i}\n' for i in range(1, n + 1))
_c, _b = cases, big
def cases(): return [_all(c) for c in _c() if c.strip()]
def big(): return _all(_b())
''',
    read='(int(t[0]), [I(t[3 + 2 * i:5 + 2 * i]) for i in range(int(t[1]))])', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m, q = d[:3]; a = [0] * (n + 1); p = 3
    for _ in range(m):
        l, r = d[p:p + 2]; p += 2
        for i in range(l, r + 1): a[i] += i - l + 1
    for _ in range(q):
        l, r = d[p:p + 2]; p += 2
        print(sum(a[l:r + 1]))
''')

fn(b, 'oldest_open', '그 시각에 가장 오래 열려 있던 접속', 'sessions, times',
    r'''
접속 기록 `sessions` 의 `[시작, 끝]` 은 시작 시각부터 끝 시각 **직전까지** 열려 있던 접속입니다. 접속의 번호는 1번부터입니다.

`times` 의 시각마다, 그때 열려 있던 접속 중 **가장 먼저 시작한 것의 번호**를 구해 차례로 담아 반환하세요. 시작 시각이 같으면 번호가 작은 쪽이고, 열려 있는 접속이 없으면 `-1` 입니다.
''', r'''
0 ≤ `sessions` 의 길이 ≤ 80,000
1 ≤ `times` 의 길이 ≤ 80,000
0 ≤ 시각 ≤ 10¹⁸
''',
    [([[10, 20], [15, 30], [20, 25]], [9, 20, 19]),
     ([[5, 6]], [5, 6])],
    ['- 시각 9: 아직 아무도 없어 `-1`\n- 시각 20: 1번은 막 끝났고, 2번과 3번 중 먼저 시작한 `2`\n- 시각 19: 1번이 아직 열려 있어 `1`',
     '시각 5 에는 `1` 번이 열려 있고, 6 에는 막 끝나 `-1` 입니다.'],
    '묻는 시각을 작은 것부터 처리하며 시각을 한 방향으로 쓸고 가세요. 그 시각까지 시작한 접속을 `(시작, 번호)` 로 힙에 넣고, 맨 위 접속이 이미 끝났으면 버립니다. 시각은 앞으로만 가니 한 번 끝난 접속은 다시 볼 일이 없습니다. 답은 질문 순서로 내야 하니 질문 번호를 함께 들고 다니세요.',
    r'''
import heapq

def solution(sessions, times):
    starts = sorted((s, i) for i, (s, e) in enumerate(sessions))
    answer = [-1] * len(times)
    heap, k = [], 0                                 # 열려 있는 접속 (시작, 번호)
    for i in sorted(range(len(times)), key=times.__getitem__):
        t = times[i]
        while k < len(starts) and starts[k][0] <= t:       # t 까지 시작한 접속을 들인다
            heapq.heappush(heap, starts[k])
            k += 1
        while heap and sessions[heap[0][1]][1] <= t:       # 맨 위가 이미 끝났으면 버린다
            heapq.heappop(heap)
        if heap:
            answer[i] = heap[0][1] + 1
    return answer
''', r'''
접속마다 한 번 들어가고 한 번 나와 O((n+q) log(n+q)). 시각이 10^18 이어도 배열 칸을 만들지 않는다
힙 속 깊은 곳에 끝난 접속이 남아 있어도 된다. 맨 위에 올라왔을 때 버리면 충분하다(느긋한 삭제)
시작 순서로 이미 정렬되어 있어 힙 대신 덱으로도 된다
''',
    gen=r'''
def gen(r, n, q, hi):
    rows, pts = [], [0]
    for _ in range(n):
        a, b = sorted(r.sample(range(hi), 2)); rows.append(f'{a} {b}\n'); pts += [a, b, max(0, a - 1)]
    return f'{n} {q}\n' + ''.join(rows) + ''.join(f'{r.choice(pts) if r.random() < .7 else r.randrange(hi)}\n' for _ in range(q))
def cases():
    r = random.Random(7)
    return ['0 1\n5\n', '1 3\n0 1\n0\n1\n2\n', '2 1\n3 1000000000000000000\n3 4\n1000000000000000000\n', '3 2\n5 6\n1 9\n1 9\n5\n8\n', gen(r, 5, 12, 12), gen(r, 100, 200, 300), gen(r, 1500, 1500, 10 ** 18)]
def big():
    r = random.Random(8); n = q = 80000; H = 10 ** 18; o = [f'{n} {q}\n']
    for _ in range(n): a = r.randrange(H - 10 ** 15); o.append(f'{a} {a + r.randint(1, 10 ** 15)}\n')
    return ''.join(o) + ''.join(f'{r.randrange(H)}\n' for _ in range(q))
''',
    read='(lambda n: ([I(t[2 + 2 * i:4 + 2 * i]) for i in range(n)], I(t[2 + 2 * n:])))(int(t[0]))', show='"\\n".join(map(str, r))',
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
            n, q = d[:2]; s = [(d[2 + 2 * i], d[3 + 2 * i], i + 1) for i in range(n)]
            for t in d[2 + 2 * n:]: print(min(((a, i) for a, b, i in s if a <= t < b), default=(0, '-'))[1])
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join('-1' if y == '-' else y for y in _s(x).split())
''')

if __name__ == '__main__':
    preview(b)
