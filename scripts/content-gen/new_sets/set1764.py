import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1764: 알고리즘 단원 214(펜윅 트리) 코드 편집기 실습 4개. 이론은 1330.
# 겹침: 1754 swapped_logs(뒤집힌 쌍은 병합으로)·1752 range_add(더하기가 다 끝난 뒤 한 번에)와 달리 고치기와 묻기가 섞여 들어온다.
b = SetBuilder(1764, '펜윅 트리로 풀기: 고치며 더하기, 구간에 더하기, 실시간 백분위, 구간의 서로 다른 값',
               '편집기에 파이썬 코드를 써서 열 줄짜리 펜윅 트리를 네 가지로 씁니다. 값이 바뀌는 중에 구간 합을 답하고, 구간에 더하며 한 칸을 묻고, 들어왔다 나가는 응답 시간의 백분위를 바로 찾고, 질문 순서를 바꿔 구간 안의 서로 다른 값을 셉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 214, 214, '🎋',
               [{"title": "Wikipedia: Fenwick tree", "url": "https://en.wikipedia.org/wiki/Fenwick_tree"}], 1764)
b.use_case = '값이 계속 바뀌는 지표에서 구간 합계와 백분위를, 매번 다시 더하거나 정렬하지 않고 바로 답할 수 있어요.'

lab(b, chk, 'live_sum', '바뀌는 요청 수의 구간 합',
    '서버 n 대의 요청 수가 있습니다. 명령이 차례로 들어옵니다.\n\n- `set i v`: i번 서버의 요청 수를 v 로 **바꾸기**\n- `sum l r`: l번부터 r번까지의 합 출력\n\n입력 첫 줄은 `n q`, 둘째 줄은 처음 요청 수 n 개, 다음 q 줄은 명령입니다. `sum` 마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 200,000, q ≤ 100,000',
    '펜윅 트리는 "더하기" 만 받습니다. 바꾸기는 지금 값과의 차이를 더하면 됩니다. 그러려면 지금 값을 따로 들고 있어야 합니다. 구간 합은 `앞에서 r 까지 - 앞에서 l-1 까지` 입니다. 처음 값은 하나씩 더해 넣어도 되고, 칸마다 바로 위 칸에 넘겨 주면 O(n) 에 만들 수 있습니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, q = int(data[0]), int(data[1])
    now = [0] + list(map(int, data[2:2 + n]))
    tree = now[:]
    for i in range(1, n + 1):                  # O(n) 에 만들기
        up = i + (i & -i)
        if up <= n:
            tree[up] += tree[i]

    def prefix(i):
        s = 0
        while i:
            s += tree[i]
            i &= i - 1                         # 가장 낮은 1 을 지운다
        return s

    out = []
    for k in range(2 + n, 2 + n + 3 * q, 3):
        x, y = int(data[k + 1]), int(data[k + 2])
        if data[k] == 'sum':
            out.append(prefix(y) - prefix(x - 1))
        else:
            diff, now[x] = y - now[x], y
            while x <= n:
                tree[x] += diff
                x += x & -x
    print('\n'.join(map(str, out)))

main()
''',
    '바꾸기도 묻기도 O(log n). 누적 합 배열은 바꾸기가 O(n), 그대로 두면 묻기가 O(n)\n합처럼 뺄 수 있는 것만 된다. 최솟값은 "r 까지 - l 까지" 가 없어 세그먼트 트리를 쓴다',
    '5 5\n3 1 4 1 5\nsum 2 4\nset 3 10\nsum 2 4\nset 1 0\nsum 1 5\n',
    r'''
def gen(r, n, q):
    o = [f'{n} {q}', ' '.join(str(r.randint(0, 1000)) for _ in range(n))]
    for t in range(q):
        if t == q - 1 or r.random() < .5: l = r.randint(1, n); o.append(f'sum {l} {r.randint(l, n)}' if t % 2 else f'sum {r.randint(1, l)} {l}')
        else: o.append(f'set {r.randint(1, n)} {r.randint(0, 1000)}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(1)
    return ['1 2\n5\nset 1 7\nsum 1 1\n', gen(r, 2, 6), gen(r, 7, 20), gen(r, 8, 20), gen(r, 100, 200), gen(r, 1000, 400)]
def big(): return gen(random.Random(2), 200000, 100000)
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    n, q = int(d[0]), int(d[1]); a = [0] + list(map(int, d[2:n + 2]))
    for k in range(n + 2, n + 2 + 3 * q, 3):
        x, y = int(d[k + 1]), int(d[k + 2])
        if d[k] == 'sum': print(sum(a[x:y + 1]))
        else: a[x] = y
''', why='1 + 4 + 1 = 6 이고, 3번을 10 으로 바꾸면 12 입니다. 마지막은 0 + 1 + 10 + 1 + 5 = 17 입니다')

lab(b, chk, 'range_bump', '구간에 더하면서 한 칸 묻기',
    '설정값 n 개가 모두 0 에서 시작합니다. 명령이 차례로 들어옵니다.\n\n- `bump l r v`: l번부터 r번까지 모두 v 더하기(음수일 수 있음)\n- `undo k`: 지금까지 나온 `bump` 가운데 k번째 것을 취소하기(아직 취소되지 않은 것만 나옴)\n- `show i`: 지금 i번 값 출력\n\n'
    '입력 첫 줄은 `n q`, 다음 q 줄은 명령입니다. `show` 마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 100,000, q ≤ 80,000',
    '차분 배열을 떠올리세요. 구간에 더하기는 l 에 +v, r+1 에 -v 두 곳만 고치는 일이고, i번 값은 차분을 1번부터 i번까지 더한 것입니다. 그 "고치기" 와 "앞에서부터 더하기" 를 펜윅 트리에 맡기면 됩니다. 취소는 같은 구간에 -v 를 더하는 것입니다.',
    r'''
import sys

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    n, q = map(int, lines[0].split())
    tree = [0] * (n + 2)                       # 차분을 담은 펜윅 트리

    def add(i, v):
        while i <= n:
            tree[i] += v
            i += i & -i

    bumps, out = [], []
    for line in lines[1:1 + q]:
        op, *args = line.split()
        if op == 'show':
            i, s = int(args[0]), 0
            while i:
                s += tree[i]
                i &= i - 1
            out.append(s)
            continue
        if op == 'bump':
            l, r, v = map(int, args)
            bumps.append((l, r, v))
        else:
            l, r, v = bumps[int(args[0]) - 1]
            v = -v
        add(l, v)
        add(r + 1, -v)                         # r+1 이 n 을 넘으면 아무 일도 없다
    print('\n'.join(map(str, out)))

main()
''',
    '더하기·취소·묻기 모두 O(log n)\n구간 더하기와 구간 합을 함께 물으면 펜윅 트리 두 개나 느린 갱신 세그먼트 트리를 쓴다',
    '6 7\nbump 1 4 5\nbump 3 6 2\nshow 3\nundo 1\nshow 3\nbump 3 3 -4\nshow 3\n',
    r'''
def gen(r, n, q):
    o, live, c = [f'{n} {q}'], [], 0
    for t in range(q):
        z = r.random()
        if t == q - 1 or z < .45: o.append(f'show {r.randint(1, n)}')
        elif live and z < .6: i = r.randrange(len(live)); live[i], live[-1] = live[-1], live[i]; o.append(f'undo {live.pop()}')
        else: l = r.randint(1, n); rr = r.randint(1, n); c += 1; live.append(c); o.append(f'bump {min(l, rr)} {max(l, rr)} {r.randint(-50, 100)}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1 3\nbump 1 1 4\nundo 1\nshow 1\n', gen(r, 3, 12), gen(r, 8, 30), gen(r, 60, 200), gen(r, 1000, 400)]
def big(): return gen(random.Random(4), 100000, 80000)
''', r'''
import sys
L = sys.stdin.read().split('\n')
if L[0]:
    n, q = map(int, L[0].split()); a = [0] * (n + 1); B = []
    for x in L[1:q + 1]:
        o, *z = x.split(); z = list(map(int, z))
        if o == 'show': print(a[z[0]]); continue
        if o == 'bump': B.append(z); l, r, v = z
        else: l, r, v = B[z[0] - 1]; v = -v
        for i in range(l, r + 1): a[i] += v
''', why='3번은 5 + 2 = 7 이고, 첫 더하기를 취소하면 2, 거기서 4 를 빼면 -2 입니다')

lab(b, chk, 'live_percentile', '들어왔다 나가는 응답 시간의 백분위',
    '최근 응답 시간(ms)의 모음이 비어 있는 채로 시작합니다. 명령이 차례로 들어옵니다.\n\n- `in x`: 응답 시간 x 하나 넣기\n- `out x`: x 하나 빼기(반드시 들어 있음)\n- `pct p`: p 백분위수 출력. 작은 것부터 늘어놓았을 때 **⌈개수 × p ÷ 100⌉ 번째** 값입니다. 비어 있으면 `none`\n\n'
    '입력 첫 줄은 명령 수, 다음 줄부터 명령입니다. 응답 시간은 1 이상 60000 이하의 정수, p 는 1 이상 100 이하의 정수입니다. `pct` 마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: 명령은 100,000개까지',
    '값마다 "몇 개 들어 있는지" 를 펜윅 트리에 담습니다. k번째 값은 **큰 걸음부터** 찾습니다. 위치 0 에서 시작해 2의 거듭제곱 걸음을 큰 것부터 시도하고, 그 칸의 개수가 남은 k 보다 작으면 그만큼 빼고 옮겨 갑니다. 마지막 위치의 다음 칸이 답입니다.',
    r'''
import sys

TOP = 1 << 16                                  # 60000 보다 큰 2의 거듭제곱

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    tree = [0] * (TOP + 1)
    total = 0
    out = []
    for i in range(1, len(data), 2):
        op, x = data[i], int(data[i + 1])
        if op == 'pct':
            if total == 0:
                out.append('none')
                continue
            k = (total * x + 99) // 100        # 올림
            pos, step = 0, TOP // 2
            while step:
                if tree[pos + step] < k:       # 이 묶음을 통째로 건너뛴다
                    pos += step
                    k -= tree[pos]
                step //= 2
            out.append(str(pos + 1))
            continue
        v = 1 if op == 'in' else -1
        total += v
        while x <= TOP:
            tree[x] += v
            x += x & -x
    print('\n'.join(out))

main()
''',
    '명령마다 16걸음. 앞에서 k 개를 이진 탐색으로 찾으면 16 × 16 걸음이라 한 단계 느리다\n값의 범위가 넓으면 먼저 등장하는 값만 모아 순번으로 바꾼다. 몇만 개까지는 bisect.insort 로 정렬된 리스트를 지켜도 빠르다',
    '9\npct 50\nin 120\nin 80\nin 300\npct 50\npct 95\nout 300\npct 95\npct 50\n',
    r'''
def gen(r, m, hi, dele, ask):
    have, o = [], []
    for t in range(m):
        z = r.random()
        if t == m - 1 or z < ask: o.append(f'pct {r.choice([1, 50, 90, 95, 99, 100, r.randint(1, 100)])}')
        elif have and z < ask + dele: i = r.randrange(len(have)); have[i], have[-1] = have[-1], have[i]; o.append(f'out {have.pop()}')
        else: have.append(r.randint(1, hi)); o.append(f'in {have[-1]}')
    return f'{m}\n' + '\n'.join(o) + '\n'
def cases():
    r = random.Random(5)
    return ['4\nin 60000\npct 1\nout 60000\npct 100\n', gen(r, 30, 5, .3, .4), gen(r, 200, 100, .2, .4), gen(r, 800, 60000, .2, .5), gen(r, 800, 60000, .3, .3)]
def big(): return gen(random.Random(6), 100000, 60000, .1, .4)
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    h = []
    for i in range(1, len(d), 2):
        x = int(d[i + 1])
        if d[i] == 'in': h.append(x)
        elif d[i] == 'out': h.remove(x)
        else: print(sorted(h)[-(-len(h) * x // 100) - 1] if h else 'none')
''', why='80, 120, 300 의 50 백분위는 1.5 를 올린 2번째라 120, 95 백분위는 3번째라 300 입니다. 300 이 나가면 95 백분위는 120, 50 백분위는 80 입니다')

lab(b, chk, 'distinct_range', '구간에 나온 서로 다른 사용자 수',
    '접속 기록 n 줄에 사용자 번호가 시간순으로 적혀 있습니다. 구간 `l r` 마다 l번째 줄부터 r번째 줄까지 **서로 다른 사용자가 몇 명**인지 답하세요. 기록은 바뀌지 않고, 질문은 모두 미리 주어집니다.\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 사용자 번호 n 개, 다음 q 줄은 `l r` 입니다. 질문 순서대로 한 줄씩 출력하세요.'
    '\n\n입력 크기: n, q ≤ 60,000',
    '구간마다 집합을 만들면 느립니다. 질문을 **오른쪽 끝 r 순서**로 처리하세요. 기록을 왼쪽부터 읽으며 사용자마다 **가장 최근 자리에만** 1 을 두고 옛 자리는 0 으로 지웁니다. r 까지 읽은 때에 l 이후에 있는 1 의 수가 답입니다. 답은 원래 질문 순서로 돌려놓으세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    users = data[2:2 + n]
    asks = [[] for _ in range(n + 1)]          # asks[r] = [(l, 질문 번호)]
    for k in range(q):
        l, r = data[2 + n + 2 * k], data[3 + n + 2 * k]
        asks[r].append((l, k))

    tree = [0] * (n + 1)

    def add(i, v):
        while i <= n:
            tree[i] += v
            i += i & -i

    last, answer = {}, [0] * q
    for r, user in enumerate(users, 1):
        if user in last:
            add(last[user], -1)
        last[user] = r
        add(r, 1)
        for l, k in asks[r]:
            i, before = l - 1, 0
            while i:
                before += tree[i]
                i &= i - 1
            answer[k] = len(last) - before     # 지금까지의 1 전체에서 l 앞의 것을 뺀다
    print('\n'.join(map(str, answer)))

main()
''',
    '기록과 질문마다 O(log n). 미리 다 받은 질문을 편한 순서로 바꿔 푸는 것을 오프라인 처리라고 한다\n같은 사용자는 구간 안 마지막 자리 한 번만 세면 되고, r 까지 읽었을 때의 "가장 최근 자리" 가 바로 그것이다',
    '7 4\n3 1 3 2 1 1 4\n1 3\n2 6\n5 6\n1 7\n',
    r'''
def gen(r, n, q, u, w=0):
    o = [f'{n} {q}', ' '.join(str(r.randint(1, u)) for _ in range(n))]
    for _ in range(q):
        a, b = sorted((r.randint(1, n), r.randint(1, n))); o.append(f'{a} {b}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(7)
    return ['1 1\n5\n1 1\n', '4 2\n2 2 2 2\n1 4\n2 3\n', gen(r, 8, 10, 3), gen(r, 60, 60, 20), gen(r, 400, 300, 50), gen(r, 1000, 300, 100000)]
def big(): return gen(random.Random(8), 60000, 60000, 30000)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; a = d[2:n + 2]
    for k in range(q):
        l, r = d[n + 2 + 2 * k:n + 4 + 2 * k]; s = set()
        for x in a[l - 1:r]: s.add(x)
        print(len(s))
''', why='1~3줄은 3, 1 로 2명, 2~6줄은 1, 3, 2 로 3명, 5~6줄은 1 뿐입니다')

if __name__ == '__main__':
    preview(b)
