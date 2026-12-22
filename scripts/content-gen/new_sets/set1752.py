import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1752: 알고리즘 단원 202(누적 합·차분 배열·스위프 라인) 코드 편집기 실습 4개. 이론은 1318.
# 겹침: 1190 mem_ranges(차분 + 자르기·최장 구간)의 앞 단계인 기본 차분, 2차원 차분, 차분을 두 번 쌓기(1씩 커지는 더하기), 질문까지 사건으로 섞는 스위프. 1165 min_rooms·1173 quorum_lost 는 최댓값·모자란 시간, 여기는 임의 시각에 가장 먼저 시작한 접속(1177 의 겹침 수 세기와 다름).
b = SetBuilder(1752, '차분 배열과 스위프 라인으로 풀기: 구간 더하기, 사각형 더하기, 1씩 커지는 더하기, 시각 질문',
               '편집기에 파이썬 코드를 써서 구간을 한 칸씩 돌지 않고 처리합니다. 가장 기본인 구간 더하기부터 서버 × 시간 표의 사각형 더하기, 시간이 갈수록 1씩 커지는 더하기, 아무 시각이나 물어보면 그때 가장 오래 열려 있던 접속을 답하는 스위프 라인까지 단계로 올라갑니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 202, 202, '📏',
               [{"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"}], 1752)
b.use_case = '기간이 겹치는 예약·할당·접속 수십만 건을 시각마다 돌지 않고 한 번에 합쳐, 시간대별 값을 바로 낼 수 있어요.'

lab(b, chk, 'range_add', '구간에 더하기를 모두 받은 뒤의 값',
    '서버 1번부터 n번까지의 예약량이 모두 0 입니다. 예약 `l r v` 는 l번부터 r번까지(양 끝 포함) 모든 서버에 v 를 더합니다(v 는 음수일 수 있음, 1 ≤ l ≤ r ≤ n).\n\n'
    '입력 첫 줄은 `n m`, 다음 m 줄은 `l r v` 입니다. 모든 예약을 더한 뒤 1번부터 n번까지의 값을 공백으로 이어 한 줄에 출력하세요.'
    '\n\n입력 크기: n ≤ 200,000, m ≤ 100,000',
    '예약마다 l~r 을 도는 대신, 차이 배열의 `l` 칸에 +v, `r + 1` 칸에 −v 만 적으세요. 다 적은 뒤 앞에서부터 누적하면 최종 값입니다. 배열은 n + 2 칸이면 끝에서 넘치지 않습니다.',
    r'''
import sys
from itertools import accumulate

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    diff = [0] * (n + 2)
    for k in range(2, 2 + 3 * m, 3):
        l, r, v = data[k], data[k + 1], data[k + 2]
        diff[l] += v
        diff[r + 1] -= v
    print(*list(accumulate(diff))[1:n + 1])

main()
''',
    '예약 하나가 두 칸, 마지막 누적 한 번: O(n + m)\n차분 배열은 "바뀌는 곳" 만 적은 배열이고, 누적하면 원래 값으로 돌아온다',
    '6 3\n1 4 5\n3 6 2\n2 3 -1\n',
    r'''
def gen(r, n, m):
    rows = []
    for _ in range(m):
        a, b = sorted((r.randint(1, n), r.randint(1, n))); rows.append(f'{a} {b} {r.randint(-1000, 1000)}\n')
    return f'{n} {m}\n' + ''.join(rows)
def cases():
    r = random.Random(1)
    return ['1 1\n1 1 7\n', '3 0\n', '4 2\n4 4 1\n1 4 1\n', gen(r, 10, 5), gen(r, 100, 300), gen(r, 2000, 1000)]
def big(): return gen(random.Random(2), 200000, 100000)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; a = [0] * (n + 1)
    for k in range(m):
        l, r, v = d[2 + 3 * k:5 + 3 * k]
        for i in range(l, r + 1): a[i] += v
    print(*a[1:])
''', why='1~4번에 5, 3~6번에 2, 2~3번에 −1 을 더합니다')

lab(b, chk, 'rect_add', '서버 × 시간 표에 사각형으로 더하기',
    '행은 서버, 열은 분인 R × C 표가 모두 0 입니다. 부하 `r1 c1 r2 c2 v` 는 r1~r2 행, c1~c2 열(양 끝 포함, 1부터) 모든 칸에 v(1 이상)를 더합니다.\n\n'
    '입력 첫 줄은 `R C m T`, 다음 m 줄은 부하입니다. 모두 더한 뒤 두 줄을 출력하세요.\n\n- `max 값 행 열`: 가장 큰 값과 그 칸. 여러 칸이면 행이 작은 것, 행도 같으면 열이 작은 것\n- `over 개수`: 값이 T 를 **넘는** 칸의 수'
    '\n\n입력 크기: R, C ≤ 700, m ≤ 60,000',
    '사각형 하나를 네 칸으로 바꿔 적습니다. 왼쪽 위에 +v, 아래 바깥과 오른쪽 바깥에 −v, 두 번 빠진 오른쪽 아래 바깥에 +v. 다 적은 뒤 행마다 가로로 누적하고, 그 결과를 위 행에 이어 세로로 누적하세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    R, C, m, T = data[:4]
    diff = [[0] * (C + 2) for _ in range(R + 2)]
    for k in range(4, 4 + 5 * m, 5):
        r1, c1, r2, c2, v = data[k:k + 5]
        diff[r1][c1] += v
        diff[r2 + 1][c1] -= v
        diff[r1][c2 + 1] -= v
        diff[r2 + 1][c2 + 1] += v
    above = [0] * (C + 2)
    best, br, bc, over = -1, 0, 0, 0
    for r in range(1, R + 1):
        row, cur = diff[r], 0
        for c in range(1, C + 1):
            cur += row[c]                # 가로 누적
            above[c] += cur              # 세로 누적 = 이 칸의 값
            x = above[c]
            if x > best:
                best, br, bc = x, r, c
            if x > T:
                over += 1
    print('max', best, br, bc)
    print('over', over)

main()
''',
    '부하마다 네 칸, 표 한 번 훑기: O(R×C + m)\n행마다 1차원 차분을 쓰는 풀이는 O(m×R) 이라 부하가 많고 사각형이 크면 느리다',
    '4 5 3 4\n1 1 2 3 3\n2 2 4 4 2\n2 3 2 5 1\n',
    r'''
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
''', r'''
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
''', why='(2,3) 칸은 세 부하가 모두 겹쳐 3 + 2 + 1 = 6 이고, 4 를 넘는 칸은 (2,2) 와 (2,3) 두 칸입니다')

lab(b, chk, 'ramp_add', '1씩 커지는 부하를 더하기',
    '배포 한 번을 시작하면 부하가 서서히 오릅니다. `l r` 은 l분에 1, l+1분에 2, … r분에 r−l+1 만큼 더하고, r분이 지나면 사라집니다(1 ≤ l ≤ r ≤ n).\n\n'
    '입력 첫 줄은 `n m q`, 다음 m 줄은 배포 `l r`, 다음 q 줄은 질문 `a b`(1 ≤ a ≤ b ≤ n)입니다. 모든 배포를 더한 뒤, 질문마다 a분부터 b분까지(양 끝 포함) 부하의 **합**을 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 150,000, m, q ≤ 80,000',
    '1, 2, 3, … 은 "1씩 더하기" 를 한 번 더 누적한 것입니다. 그래서 차분을 두 번 쓰면 됩니다. 첫 배열에는 l 에 +1, r+1 에 −1 을 적어 누적하면 분마다 "늘어나는 양" 이 되고, 다시 누적하면 부하가 됩니다. 다만 r+1 에서 부하가 0 으로 뚝 떨어져야 하니 두 번째 누적에서 r−l+1 을 한꺼번에 빼세요. 질문은 부하의 누적 합으로 답합니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m, q = data[:3]
    slope = [0] * (n + 2)       # 분마다 늘어나는 양의 차분
    drop = [0] * (n + 2)        # 끝난 배포가 한꺼번에 사라지는 양
    p = 3
    for _ in range(m):
        l, r = data[p], data[p + 1]
        p += 2
        slope[l] += 1
        slope[r + 1] -= 1
        drop[r + 1] += r - l + 1
    total = [0] * (n + 1)       # 부하의 누적 합
    grow = load = 0
    for i in range(1, n + 1):
        grow += slope[i]
        load += grow - drop[i]
        total[i] = total[i - 1] + load
    out = []
    for _ in range(q):
        a, b = data[p], data[p + 1]
        p += 2
        out.append(total[b] - total[a - 1])
    if out:
        print('\n'.join(map(str, out)))

main()
''',
    '배포마다 세 칸, 훑기 한 번, 질문은 뺄셈 한 번: O(n + m + q)\n더하는 모양이 직선이면 차분을 두 번, 2차식이면 세 번 쌓는다. 끝에서 뚝 떨어지는 양은 따로 빼 준다',
    '7 2 3\n2 5\n4 7\n1 3\n4 5\n6 7\n',
    r'''
def gen(r, n, m, q):
    pick = lambda: '%d %d\n' % tuple(sorted((r.randint(1, n), r.randint(1, n))))
    return f'{n} {m} {q}\n' + ''.join(pick() for _ in range(m + q))
def cases():
    r = random.Random(5)
    return ['1 1 1\n1 1\n1 1\n', '5 0 1\n1 5\n', '5 1 2\n1 5\n5 5\n1 5\n', '4 2 4\n4 4\n1 3\n1 1\n2 2\n3 3\n4 4\n', gen(r, 10, 6, 10), gen(r, 200, 100, 50), gen(r, 1000, 800, 200)]
def big(): return gen(random.Random(6), 150000, 80000, 80000)
''', r'''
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
''', why='분마다 부하가 0, 1, 2, 3+1, 4+2, 3, 4 입니다')

lab(b, chk, 'oldest_open', '그 시각에 가장 오래 열려 있던 접속',
    '접속 기록 `시작 끝` 이 있습니다. 접속은 시작 시각부터 끝 시각 **직전까지** 열려 있습니다(시작 < 끝). 묻는 시각마다 그때 열려 있던 접속 가운데 **가장 먼저 시작한 것**의 번호를 답하세요. 시작 시각이 같으면 번호가 작은 접속입니다. 시각은 0 이상 10¹⁸ 이하의 정수입니다.\n\n'
    '입력 첫 줄은 `n q`, 다음 n 줄은 접속(1번부터), 다음 q 줄은 묻는 시각 하나씩입니다. 묻는 순서대로 번호를 한 줄씩 출력하고, 열려 있는 접속이 없으면 `-` 를 출력하세요.'
    '\n\n입력 크기: n, q ≤ 80,000',
    '묻는 시각을 작은 것부터 처리하며 시각을 한 방향으로 쓸고 가세요. 그 시각까지 시작한 접속을 `(시작, 번호)` 로 힙에 넣고, 맨 위 접속이 이미 끝났으면 버립니다. 시각은 앞으로만 가니 한 번 끝난 접속은 다시 볼 일이 없습니다. 답은 질문 순서로 내야 하니 질문 번호를 함께 들고 다니세요.',
    r'''
import heapq
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    ends = [0] + data[3:3 + 2 * n:2]
    starts = sorted((data[2 * i], i) for i in range(1, n + 1))
    asks = data[2 + 2 * n:]
    ans, heap, k = ['-'] * q, [], 0
    for i in sorted(range(q), key=asks.__getitem__):
        t = asks[i]
        while k < n and starts[k][0] <= t:       # t 까지 시작한 접속을 들인다
            heapq.heappush(heap, starts[k])
            k += 1
        while heap and ends[heap[0][1]] <= t:    # 맨 위가 이미 끝났으면 영영 버린다
            heapq.heappop(heap)
        if heap:
            ans[i] = str(heap[0][1])
    print('\n'.join(ans))

main()
''',
    '접속마다 한 번 들어가고 한 번 나와 O((n+q) log(n+q)). 시각이 10^18 이어도 배열 칸을 만들지 않는다\n힙 속 깊은 곳에 끝난 접속이 남아 있어도 된다. 맨 위에 올라왔을 때 버리면 충분하다(느긋한 삭제)\n시작 순서로 이미 정렬되어 있어 힙 대신 덱으로도 된다',
    '3 6\n10 20\n15 30\n20 25\n9\n10\n30\n20\n19\n15\n',
    r'''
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
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; s = [(d[2 + 2 * i], d[3 + 2 * i], i + 1) for i in range(n)]
    for t in d[2 + 2 * n:]: print(min(((a, i) for a, b, i in s if a <= t < b), default=(0, '-'))[1])
''', why='시각 20 에는 1번이 막 끝나고 2번과 3번이 열려 있어 먼저 시작한 2번입니다. 19 와 15 에는 1번이 아직 열려 있습니다')

if __name__ == '__main__':
    preview(b)
