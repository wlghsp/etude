import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1171: 알고리즘 단원 133(이진 탐색) 코드 실습 2 — 1157 뒤. 코드 실습만 4개.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1156 은 bisect 의 뜻(퀴즈+터미널), 1157 은 시간 구간 세기·최소 용량(연속 창에 나눠 담기)·IP 대역·직전 배포.
#   여기서는 답을 이진 탐색하는 두 문제를 다른 판정으로(파일마다 올림한 분 수의 합 ≤ 한도 → 최소 속도, 요청량을 상한으로 자른 합 ≤ 용량 → 최대 상한),
#   bisect 로 찾은 위치에 누적합을 더하는 누진 요금, 회전된 정렬 배열(링 버퍼)에서 찾기를 다룬다.
#   min_rate 는 1157 min_capacity 와 같은 '답을 이진 탐색' 틀이고 판정(올림한 분 수의 합 vs 연속 창에 나눠 담기)만 다르게 둔 것이 의도다(틀을 다른 판정에 다시 써 보기).
#   fair_cap 은 1177 fill_level 과 같은 단조 판정의 거울상이다(위를 상한으로 자르기 vs 바닥을 수위까지 채우기). 둘 다 두되 방향이 반대라 따로 연습한다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.2초, 속도를 1씩 올려 보는 풀이는 timeout 40 에서도 끝나지 않음


b = SetBuilder(1171, '이진 탐색으로 풀기 2: 최소 처리 속도, 누진 요금, 돌아간 로그 번호, 공정 배분 상한',
               '파이썬 solution 함수를 써서 이진 탐색 문제를 더 풉니다. 로그 압축을 시간 안에 끝낼 최소 속도와 사용자별 대역폭 상한을 답 자체를 이진 탐색해 구하고, '
               '사용량마다 누진 요금을 구간표에서 찾아 계산하고, 재시작으로 번호가 한 바퀴 돈 링 버퍼에서 기록 위치를 찾습니다.',
               'linux', '알고리즘', 133, 85, '🎯',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python Wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1171)
b.use_case = '"최소 얼마, 최대 얼마면 되나"를 판정 함수 하나와 이진 탐색으로 찾고, 구간표·돌아간 버퍼처럼 정렬이 살짝 비틀린 데이터에서도 질문마다 바로 답할 수 있어요.'


fn(b, 'min_rate', '로그 압축을 제시간에 끝낼 최소 속도', 'h, sizes',
    r'''
로그 파일을 압축하는 일을 `h` 분 안에 끝내야 합니다. `sizes` 는 파일 크기(MB) 목록입니다. 압축기는 1분에 v MB 를 처리하고, 파일을 **한 번에 하나씩** 다룹니다. 파일이 일찍 끝나도 남은 시간에 다음 파일을 시작하지는 않으므로, 크기가 s 인 파일에는 `s ÷ v` 를 **올림한 분**이 걸립니다.

모든 파일을 `h` 분 안에 끝내는 **가장 작은 정수 속도 v** 를 반환하세요.
''', r'''
1 ≤ `sizes` 의 길이 ≤ 100,000
1 ≤ 파일 크기 ≤ 1,000,000,000
`h` 는 파일 수 이상입니다
''',
    [(8, [300, 120, 450, 90]),
     (3, [5, 5, 5])],
    ['v 를 정하면 걸리는 시간을 셀 수 있습니다.\n\n- v = 150: 300 은 2분, 120 은 1분, 450 은 3분, 90 은 1분 → 7분, 됨\n- v = 149: 3 + 1 + 4 + 1 = 9분, 안 됨\n\n답은 **150** 입니다.',
     '파일 세 개를 3분에 끝내려면 파일마다 1분이어야 합니다. 그러려면 속도가 **5** 는 되어야 합니다.'],
    'v 가 정해지면 걸리는 시간은 파일마다 `-(-s // v)` 를 더해 한 번 훑어 구합니다. v 가 클수록 시간은 줄어드니(단조), 1 과 가장 큰 파일 크기 사이에서 **v 자체를 이진 탐색**하세요. "`h` 이하면 더 작은 쪽, 아니면 더 큰 쪽" 으로 좁힙니다. v 를 1씩 올려 보면 답이 수억일 때 끝나지 않습니다.',
    r'''
def solution(h, sizes):
    lo, hi = 1, max(sizes)
    while lo < hi:
        v = (lo + hi) // 2
        if sum((s + v - 1) // v for s in sizes) <= h:
            hi = v                      # 되는 속도면 더 작은 쪽을 본다
        else:
            lo = v + 1
    return lo
''', r'''
판정 O(N) × 탐색 O(log 최대크기) ≈ 30번. 답이 될 수 있는 범위 [1, 최대 크기] 에서 '되는 가장 작은 값' 을 찾는다
속도가 최대 크기면 파일마다 1분이라 h ≥ 파일 수이면 항상 답이 있다. 1157 min_capacity 와 같은 틀, 판정만 다르다
''',
    gen=r'''
def cases():
    r = random.Random(11711)
    cs = ['5\n', '1\n7\n', '7\n7\n', '3\n7\n', '4\n5\n5\n5\n5\n', '5\n10\n10\n10\n10\n', '6\n1\n1\n1\n100\n', '100\n3\n8\n2\n']
    for n, f in ((15, 2), (300, 3), (2000, 1)):
        sz = [r.randint(1, 10 ** 6) for _ in range(n)]
        cs.append(f'{n * f + r.randint(0, n)}\n' + ''.join(f'{s}\n' for s in sz))
    return cs
def big():
    r = random.Random(11712)
    n = 100000
    return f'{3 * n + 12345}\n' + ''.join(f'{r.randint(1, 10 ** 9)}\n' for _ in range(n))
''',
    read='(int(t[0]), I(t[1:])) if len(t) > 1 else None', show='str(r)',
    brute=r'''
def need(sizes, v):
    return sum(-(-s // v) for s in sizes)
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    h = int(ls[0]); sizes = [int(x) for x in ls[1:]]
    if not sizes: return '1'
    lo, hi = 1, max(sizes)
    while lo < hi:
        mid = (lo + hi) // 2
        if need(sizes, mid) <= h: hi = mid
        else: lo = mid + 1
    return str(lo)
''')

fn(b, 'tier_bill', '사용량마다 누진 요금 계산', 'tiers, usages',
    r'''
사용량에 따라 단가가 달라지는 요금표입니다. `tiers` 에 `[시작량, 단가]` 가 시작량이 작은 순서로 들어 있고, 첫 시작량은 0 입니다. 한 구간의 단가는 그 구간의 시작량을 넘어 **다음 구간의 시작량까지** 쓴 만큼에만 붙습니다. 마지막 구간은 끝이 없습니다.

`usages` 의 사용량마다 총요금을 구해 차례로 반환하세요.
''', r'''
1 ≤ `tiers` 의 길이 ≤ 100,000
0 ≤ `usages` 의 길이 ≤ 200,000
''',
    [([[0, 10], [100, 8], [500, 5]], [50, 300, 1000, 0]),
     ([[0, 3]], [7])],
    ['- 50: 처음 구간만 → 50 × 10 = 500\n- 300: 100 × 10 + 200 × 8 = 2600\n- 1000: 100 × 10 + 400 × 8 + 500 × 5 = 6700\n- 0: 쓴 것이 없어 0',
     '구간이 하나라 7 × 3 = 21 입니다.'],
    '구간마다 "그 구간 시작까지 쌓인 요금" 을 미리 누적해 두면, u 가 든 구간 i 의 요금은 `누적[i] + (u - 시작량[i]) × 단가[i]` 입니다. i 는 "시작량이 u 이하인 마지막 구간" 이라 `bisect_right(시작량, u) - 1` 로 찾습니다. 사용량마다 구간표를 앞에서부터 더해 가면 10만 구간 × 20만 명입니다.',
    r'''
from bisect import bisect_right

def solution(tiers, usages):
    starts = [s for s, _ in tiers]
    acc = [0]                           # acc[i] = i번째 구간이 시작될 때까지 쌓인 요금
    for i in range(1, len(tiers)):
        acc.append(acc[-1] + (starts[i] - starts[i - 1]) * tiers[i - 1][1])
    answer = []
    for u in usages:
        i = bisect_right(starts, u) - 1     # u 가 든 구간
        answer.append(acc[i] + (u - starts[i]) * tiers[i][1])
    return answer
''', r'''
누적 요금 O(N) 한 번 + 사용량마다 O(log N). 첫 시작량이 0 이라 i 는 늘 0 이상이다
사용량이 경계와 같으면(u = 100) bisect_right 가 그 구간을 골라 (u - 시작량) = 0 이 되어 누적값만 남는다
''',
    gen=r'''
import random, bisect
def gen(r, n, q, step):
    starts = [0] + sorted(r.sample(range(1, n * step), n - 1))
    prices = sorted((r.randint(1, 1000) for _ in range(n)), reverse=True)
    us = []
    for _ in range(q):
        if r.random() < 0.15: us.append(r.choice(starts))
        else: us.append(r.randint(0, n * step + step))
    return f'{n} {q}\n' + ''.join(f'{a} {p}\n' for a, p in zip(starts, prices)) + ''.join(f'{u}\n' for u in us)
def cases():
    r = random.Random(11713)
    cs = ['1 0\n0 5\n', '1 3\n0 7\n0\n1\n1000\n', '2 4\n0 10\n100 8\n99\n100\n101\n0\n', '3 3\n0 3\n10 3\n20 1\n10\n20\n25\n']
    cs += [gen(r, 5, 12, 20), gen(r, 300, 400, 1000)]
    return cs
def big():
    return gen(random.Random(11714), 100000, 200000, 10000)
''',
    read='([I(x.split()) for x in L[1:1+int(t[0])]], [int(x) for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    starts, prices = [], []
    for x in ls[1:1 + n]:
        a, p = map(int, x.split()); starts.append(a); prices.append(p)
    pre = [0]
    for i in range(1, n):
        pre.append(pre[-1] + (starts[i] - starts[i - 1]) * prices[i - 1])
    out = []
    for x in ls[1 + n:1 + n + q]:
        u = int(x)
        i = bisect.bisect_right(starts, u) - 1
        out.append(str(pre[i] + (u - starts[i]) * prices[i]))
    return '\n'.join(out)
''')

fn(b, 'ring_log', '번호가 한 바퀴 돈 로그 버퍼에서 기록 찾기', 'buffer, targets',
    r'''
오래된 기록을 덮어쓰며 도는 로그 버퍼입니다. `buffer` 의 0번 칸부터 기록 번호가 들어 있습니다. **가장 오래된 기록이 있는 칸부터 한 바퀴** 읽으면 번호가 점점 커지지만, 그 칸이 어디인지는 모릅니다. 중간에 빠진 번호도 있습니다.

`targets` 의 번호 x 마다 **x 이상인 가장 작은 번호가 든 칸**의 위치를 구해 차례로 반환하세요. 그런 기록이 없으면 `-1` 입니다.
''', r'''
0 ≤ `buffer` 의 길이 ≤ 200,000
1 ≤ `targets` 의 길이 ≤ 200,000
''',
    [([1050, 1052, 1060, 1003, 1010, 1011, 1030], [1010, 1031, 1061, 1000]),
     ([5, 3], [4])],
    ['가장 오래된 번호 1003 은 3번 칸에 있습니다.\n\n- 1010 → 그대로 있는 4번 칸\n- 1031 → 1030 다음으로 큰 1050, 0번 칸\n- 1061 → 더 큰 번호가 없어 -1\n- 1000 → 가장 작은 1003, 3번 칸',
     '4 이상인 가장 작은 번호는 5 이고 0번 칸에 있습니다.'],
    '가장 작은 번호가 든 칸 k 에서 잘라 이어 붙이면 정렬된 리스트가 됩니다. 그 안에서 `bisect_left` 로 위치 j 를 찾고 칸 번호 `(k + j) % n` 으로 돌려놓으세요. 질문마다 버퍼를 훑으면 20만 × 20만입니다.',
    r'''
from bisect import bisect_left

def solution(buffer, targets):
    n = len(buffer)
    if n == 0:
        return [-1] * len(targets)
    k = buffer.index(min(buffer))       # 가장 오래된 기록이 든 칸
    ordered = buffer[k:] + buffer[:k]
    answer = []
    for x in targets:
        j = bisect_left(ordered, x)
        answer.append((k + j) % n if j < n else -1)
    return answer
''', r'''
꺾인 칸 찾기 O(N) 한 번 + 질문마다 O(log N)
버퍼를 통째로 읽을 수 없을 때는 꺾인 칸도 이진 탐색으로 찾는다. 가운데 값이 맨 끝 값보다 크면 꺾인 곳은 오른쪽이다
''',
    gen=r'''
import random, bisect
def gen(r, n, q, gap):
    seq, v = [], r.randint(1, 10 ** 6)
    for _ in range(n):
        v += r.randint(1, gap); seq.append(v)
    k = r.randrange(n) if n else 0
    slots = seq[n - k:] + seq[:n - k]
    qs = []
    for _ in range(q):
        if r.random() < 0.5 and n: qs.append(r.choice(seq))
        else: qs.append(r.randint(seq[0] - gap * 3, seq[-1] + gap * 3) if n else r.randint(0, 99))
    return f'{n} {q}\n' + ''.join(f'{x}\n' for x in slots) + ''.join(f'{x}\n' for x in qs)
def cases():
    r = random.Random(11715)
    cs = ['0 1\n5\n', '1 3\n42\n41\n42\n43\n', '3 4\n10\n20\n30\n5\n20\n25\n31\n', '3 4\n30\n10\n20\n5\n20\n25\n31\n',
          '4 5\n200\n300\n100\n150\n99\n100\n151\n300\n301\n', '2 3\n9\n3\n3\n4\n10\n']
    cs += [gen(r, 10, 15, 5), gen(r, 500, 500, 30), gen(r, 3000, 2000, 3)]
    return cs
def big():
    return gen(random.Random(11716), 200000, 200000, 20)
''',
    read='(I(t[2:2+int(t[0])]), I(t[2+int(t[0]):]))', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    a = [int(x) for x in ls[1:1 + n]]
    k = 0
    if n:
        lo, hi = 0, n - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if a[mid] > a[hi]: lo = mid + 1
            else: hi = mid
        k = lo
    s = a[k:] + a[:k]
    out = []
    for x in ls[1 + n:1 + n + q]:
        j = bisect.bisect_left(s, int(x))
        out.append(str((k + j) % n) if j < n else '-1')
    return '\n'.join(out)
''')

fn(b, 'fair_cap', '사용자별 대역폭 공정 배분 상한', 'capacity, demands',
    r'''
회선 용량은 `capacity` Mbps 이고, `demands` 는 사용자마다 요청한 대역폭입니다. 모든 사용자에게 같은 상한 L 을 걸면 사용자는 `요청과 L 중 작은 값` 만큼 씁니다.

쓰는 양의 합이 `capacity` 이하가 되는 **가장 큰 정수 L** 을 반환하세요. 상한이 없어도 합이 `capacity` 이하면 `-1` 을 반환합니다.
''', r'''
0 ≤ `demands` 의 길이 ≤ 100,000
0 ≤ 요청 ≤ 1,000,000,000
''',
    [(100, [10, 50, 30, 60, 20]),
     (50, [20, 30])],
    ['요청을 다 더하면 170 이라 상한이 필요합니다.\n\n- L = 23: 10 + 23 + 23 + 23 + 20 = 99 → 됨\n- L = 24: 10 + 24 + 24 + 24 + 20 = 102 → 넘침\n\n답은 **23** 입니다.',
     '그대로 주어도 합이 50 이라 상한이 필요 없습니다. 답은 **-1** 입니다.'],
    'L 이 커질수록 쓰는 합도 커지니 0 과 가장 큰 요청 사이에서 **L 자체를 이진 탐색**하세요. 이번에는 "되는 가장 큰 값" 이라 가운데를 `(lo + hi + 1) // 2` 로 잡아야 lo 가 제자리에 멈추지 않습니다. L 을 1씩 올려 보면 끝나지 않습니다.',
    r'''
def solution(capacity, demands):
    if sum(demands) <= capacity:
        return -1
    lo, hi = 0, max(demands)
    while lo < hi:
        cap = (lo + hi + 1) // 2        # 되는 '가장 큰' 값을 찾으니 올림
        if sum(min(d, cap) for d in demands) <= capacity:
            lo = cap
        else:
            hi = cap - 1
    return lo
''', r'''
판정 O(N) × 탐색 O(log 최대요청). '되는 가장 큰 값' 은 mid 를 올림으로 잡는다(내림이면 lo+1 == hi 에서 무한 반복)
요청을 정렬해 누적합을 두면 판정을 O(log N) 으로 줄이거나, 작은 요청부터 채워 가며 남은 용량을 나눠 바로 구할 수도 있다(max-min 공정 배분)
''',
    gen=r'''
def cases():
    r = random.Random(11717)
    cs = ['10\n', '5\n5\n', '4\n5\n', '0\n3\n4\n', '9\n5\n5\n', '10\n5\n5\n', '11\n5\n5\n1\n', '7\n1\n1\n100\n', '3\n2\n2\n2\n2\n']
    for n in (12, 300, 3000):
        ds = [r.randint(1, 10 ** 6) for _ in range(n)]
        cs.append(f'{sum(ds) * r.randint(20, 80) // 100}\n' + ''.join(f'{d}\n' for d in ds))
    return cs
def big():
    r = random.Random(11718)
    ds = [r.randint(1, 10 ** 9) for _ in range(100000)]
    return f'{sum(ds) // 3}\n' + ''.join(f'{d}\n' for d in ds)
''',
    read='(int(t[0]), I(t[1:]))', show='"unlimited" if r == -1 else str(r)',
    brute=r'''
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    c = int(ls[0]); ds = [int(x) for x in ls[1:]]
    if sum(ds) <= c: return 'unlimited'
    lo, hi = 0, max(ds)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if sum(d if d < mid else mid for d in ds) <= c: lo = mid
        else: hi = mid - 1
    return str(lo)
''')

if __name__ == '__main__':
    preview(b)
