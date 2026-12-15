import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1171: 알고리즘 단원 133(이진 탐색) 코드 실습 2 — 1157 뒤. 코드 실습만 4개.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1156 은 bisect 의 뜻(퀴즈+터미널), 1157 은 시간 구간 세기·최소 용량(연속 창에 나눠 담기)·IP 대역·직전 배포.
#   여기서는 답을 이진 탐색하는 두 문제를 다른 판정으로(파일마다 올림한 분 수의 합 ≤ 한도 → 최소 속도, 요청량을 상한으로 자른 합 ≤ 용량 → 최대 상한),
#   bisect 로 찾은 위치에 누적합을 더하는 누진 요금, 회전된 정렬 배열(링 버퍼)에서 찾기를 다룬다.
#   min_rate 는 1157 min_capacity 와 같은 '답을 이진 탐색' 틀이고 판정(올림한 분 수의 합 vs 연속 창에 나눠 담기)만 다르게 둔 것이 의도다(틀을 다른 판정에 다시 써 보기).
#   fair_cap 은 1177 fill_level 과 같은 단조 판정의 거울상이다(위를 상한으로 자르기 vs 바닥을 수위까지 채우기). 둘 다 두되 방향이 반대라 따로 연습한다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.2초, 속도를 1씩 올려 보는 풀이는 timeout 40 에서도 끝나지 않음
RATE = Lab('min_rate', r'''
import random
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
''', '8\n300\n120\n450\n90\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.4초, 사용량마다 구간표를 앞에서부터 훑는 풀이는 timeout 40 에서도 끝나지 않음
BILL = Lab('tier_bill', r'''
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
''', '3 5\n0 10\n100 8\n500 5\n50\n300\n1000\n0\n100\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.3초, 질문마다 가장 오래된 칸부터 훑는 풀이는 timeout 40 에서도 끝나지 않음
RING = Lab('ring_log', r'''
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
''', '7 5\n1050\n1052\n1060\n1003\n1010\n1011\n1030\n1010\n1031\n1061\n1000\n1052\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.2초, 상한을 1씩 올려 보는 풀이는 timeout 40 에서도 끝나지 않음
CAPL = Lab('fair_cap', r'''
import random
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
''', '100\n10\n50\n30\n60\n20\n', big_limit=3)

b = SetBuilder(1171, '이진 탐색으로 풀기 2: 최소 처리 속도, 누진 요금, 돌아간 로그 번호, 공정 배분 상한',
               '편집기에 파이썬 코드를 써서 이진 탐색 프로그램을 더 씁니다. 로그 압축을 시간 안에 끝낼 최소 속도와 사용자별 대역폭 상한을 답 자체를 이진 탐색해 구하고, '
               '사용량마다 누진 요금을 구간표에서 찾아 계산하고, 재시작으로 번호가 한 바퀴 돈 링 버퍼에서 기록 위치를 찾은 뒤, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 133, 85, '🎯',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python Wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1171)
b.use_case = '"최소 얼마, 최대 얼마면 되나"를 판정 함수 하나와 이진 탐색으로 찾고, 구간표·돌아간 버퍼처럼 정렬이 살짝 비틀린 데이터에서도 질문마다 바로 답할 수 있어요.'



def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(RATE, '로그 압축을 제시간에 끝낼 최소 속도',
    '`min_rate.py` 의 입력 첫 줄은 허용 시간 H(분), 다음 줄부터 압축할 로그 파일 크기(MB)입니다. 압축기는 속도 v(MB/분, 정수)로 파일을 **한 번에 하나씩** 처리하고, '
    '크기 s 인 파일 하나에 **s 를 v 로 나눠 올림한 분**이 걸립니다(파일이 일찍 끝나도 남은 시간에 다음 파일을 시작하지 않습니다). '
    '모든 파일을 H 분 안에 끝내는 **가장 작은 v** 를 출력하세요. H 는 파일 수 이상이고, 파일이 없으면 `1` 입니다.\n\n'
    '예시 입력의 답은 `150` 입니다(300·120·450·90 → 2+1+3+1 = 7분 ≤ 8, 149 이면 3+1+4+1 = 9분).',
    'v 가 정해지면 걸리는 시간은 파일마다 `-(-s // v)` 를 더해 한 번 훑어 구합니다. v 가 클수록 시간은 줄어드니(단조), 1 과 가장 큰 파일 크기 사이에서 **v 자체를 이진 탐색**하세요. '
    '"H 이하면 더 작은 쪽, 아니면 더 큰 쪽" 으로 좁힙니다. v 를 1씩 올려 보면 답이 수억일 때 끝나지 않습니다.',
    "cat > /root/algo/min_rate.py <<'EOF'\nimport sys\n\nnums = [int(x) for x in sys.stdin.read().split()]\nh, sizes = nums[0], nums[1:]\n\n"
    "def minutes(v):\n    return sum((s + v - 1) // v for s in sizes)\n\n"
    "lo, hi = 1, max(sizes, default=1)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if minutes(mid) <= h:\n        hi = mid\n    else:\n        lo = mid + 1\nprint(lo)\nEOF\n"
    "python3 /root/algo/min_rate.py < /root/algo/min_rate_example.txt\n\n"
    "# 판정 O(N) × 탐색 O(log 최대크기) ≈ 30번. 답이 될 수 있는 범위 [1, 최대 크기] 에서 '되는 가장 작은 값' 을 찾는다\n"
    "# 속도가 최대 크기면 파일마다 1분이라 H ≥ 파일 수이면 항상 답이 있다. 1157 min_capacity 와 같은 틀, 판정만 다르다")

lab(BILL, '사용량마다 누진 요금 계산',
    '`tier_bill.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 요금 구간표 `시작량 단가` 로 **시작량 오름차순**이며 첫 시작량은 0 입니다. '
    '구간 i 의 단가는 사용량 중 **시작량_i 이상, 다음 구간 시작량 미만**인 부분(마지막 구간은 끝까지)에 1 단위마다 붙습니다. '
    '그다음 Q 줄은 고객별 사용량 u 입니다. 사용량마다 총 요금(0 부터 u 까지 각 부분에 그 구간 단가를 곱해 더한 값)을 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `500`, `2600`, `6700`, `0`, `1000` 입니다(300 은 100×10 + 200×8, 1000 은 1000 + 400×8 + 500×5).',
    '구간마다 "그 구간 시작까지 쌓인 요금" 을 미리 누적해 두면, u 가 든 구간 i 의 요금은 `누적[i] + (u - 시작량[i]) × 단가[i]` 입니다. '
    'i 는 "시작량이 u 이하인 마지막 구간" 이라 `bisect_right(시작량, u) - 1` 로 찾습니다. 사용량마다 구간표를 앞에서부터 더해 가면 10만 구간 × 20만 명입니다.',
    "cat > /root/algo/tier_bill.py <<'EOF'\nimport sys\nfrom bisect import bisect_right\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\n"
    "starts, prices = [], []\nfor line in lines[1:1 + n]:\n    a, p = map(int, line.split())\n    starts.append(a)\n    prices.append(p)\n\n"
    "acc = [0] * n\nfor i in range(1, n):\n    acc[i] = acc[i - 1] + (starts[i] - starts[i - 1]) * prices[i - 1]\n\n"
    "out = []\nfor line in lines[1 + n:1 + n + q]:\n    u = int(line)\n    i = bisect_right(starts, u) - 1\n    out.append(str(acc[i] + (u - starts[i]) * prices[i]))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/tier_bill.py < /root/algo/tier_bill_example.txt\n\n"
    "# 누적 요금 O(N) 한 번 + 사용량마다 O(log N). 첫 시작량이 0 이라 i 는 늘 0 이상이다\n"
    "# 사용량이 경계와 같으면(u = 100) bisect_right 가 그 구간을 골라 (u - 시작량) = 0 이 되어 누적값만 남는다")

lab(RING, '번호가 한 바퀴 돈 로그 버퍼에서 기록 찾기',
    '`ring_log.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 링 버퍼 칸 0 ~ N-1 에 든 기록 번호, 그다음 Q 줄은 찾을 번호 x 입니다. '
    '버퍼는 꽉 차서 덮어쓰기를 계속했기 때문에 **가장 오래된 기록이 있는 칸부터 한 바퀴 읽으면 번호가 엄격히 오름차순**이지만, 그 칸이 어디인지는 모릅니다(중간에 빠진 번호도 있습니다). '
    '질문마다 **x 이상인 가장 작은 번호가 든 칸 번호**를, 그런 기록이 없으면 `-1` 을 한 줄씩 출력하세요. N 이 0 일 수도 있고, 그때는 모든 질문의 답이 `-1` 입니다.\n\n'
    '예시 입력의 답은 `4`, `0`, `-1`, `3`, `1` 입니다(가장 오래된 1003 이 칸 3 에 있고, 1031 이상인 첫 기록은 칸 0 의 1050).',
    '먼저 가장 작은 번호가 든 칸 k 를 찾으세요. 가운데 값이 맨 끝 칸 값보다 크면 꺾인 곳은 오른쪽, 아니면 가운데를 포함한 왼쪽이라 이것도 절반씩 좁힐 수 있습니다. '
    '그다음 칸 k 부터 한 바퀴 읽은 순서는 정렬돼 있으니 그 안에서 `bisect_left` 로 위치 j 를 찾고 칸 번호 `(k + j) % N` 로 돌려놓습니다. 질문마다 버퍼를 훑으면 20만 × 20만입니다.',
    "cat > /root/algo/ring_log.py <<'EOF'\nimport sys\nfrom bisect import bisect_left\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\na = [int(x) for x in lines[1:1 + n]]\n\n"
    "# 가장 오래된(가장 작은) 번호가 든 칸 찾기\nlo, hi = 0, max(n - 1, 0)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if a[mid] > a[hi]:\n        lo = mid + 1\n    else:\n        hi = mid\nk = lo\n"
    "ordered = a[k:] + a[:k]\n\nout = []\nfor line in lines[1 + n:1 + n + q]:\n    j = bisect_left(ordered, int(line))\n    out.append(str((k + j) % n) if j < n else '-1')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/ring_log.py < /root/algo/ring_log_example.txt\n\n"
    "# 꺾인 곳 찾기 O(log N) + 질문마다 O(log N). 번호가 엄격히 오름차순이라 a[mid] 와 a[hi] 비교만으로 방향이 정해진다\n"
    "# 같은 번호가 섞일 수 있으면 a[mid] == a[hi] 일 때 방향을 모르니 hi 를 하나 줄이는 식으로 최악 O(N) 이 된다")

lab(CAPL, '사용자별 대역폭 공정 배분 상한',
    '`fair_cap.py` 의 입력 첫 줄은 회선 총용량 C(Mbps), 다음 줄부터 사용자별 요청 대역폭입니다. 사용자마다 상한 L 을 똑같이 걸면 사용자는 `요청과 L 중 작은 값` 만큼 씁니다. '
    '그 합이 C 이하가 되는 **가장 큰 정수 L** 을 출력하세요. 상한이 없어도(요청을 모두 그대로 줘도) 합이 C 이하면 `unlimited` 를 출력합니다.\n\n'
    '예시 입력의 답은 `23` 입니다(10 + 23 + 23 + 23 + 20 = 99 ≤ 100, 24 이면 102).',
    'L 이 커질수록 쓰는 합도 커지니(단조) 0 과 가장 큰 요청 사이에서 **L 자체를 이진 탐색**하세요. 이번에는 "되는 가장 큰 값" 이라 가운데를 `(lo + hi + 1) // 2` 로 잡아야 lo = mid 에서 멈추지 않습니다. '
    '`unlimited` 는 탐색 전에 요청 합으로 먼저 거릅니다. L 을 1씩 올려 보면 상한이 수억일 때 끝나지 않습니다.',
    "cat > /root/algo/fair_cap.py <<'EOF'\nimport sys\n\nnums = [int(x) for x in sys.stdin.read().split()]\nc, demands = nums[0], nums[1:]\n\n"
    "def used(cap):\n    return sum(min(d, cap) for d in demands)\n\n"
    "if sum(demands) <= c:\n    print('unlimited')\nelse:\n    lo, hi = 0, max(demands)\n    while lo < hi:\n        mid = (lo + hi + 1) // 2\n        if used(mid) <= c:\n            lo = mid\n        else:\n            hi = mid - 1\n    print(lo)\nEOF\n"
    "python3 /root/algo/fair_cap.py < /root/algo/fair_cap_example.txt\n\n"
    "# 판정 O(N) × 탐색 O(log 최대요청). '되는 가장 큰 값' 은 mid 를 올림으로 잡는다(내림이면 lo+1 == hi 에서 무한 반복)\n"
    "# 요청을 정렬해 누적합을 두면 판정을 O(log N) 으로 줄이거나, 작은 요청부터 채워 가며 남은 용량을 나눠 바로 구할 수도 있다(max-min 공정 배분)")

if __name__ == '__main__':
    preview(b)
