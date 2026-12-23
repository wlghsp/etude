import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1193: 알고리즘 단원 133(이진 탐색) 실전 심화 실습 — 심화 1177(display 87) 뒤. 코드 편집기 실습만 3개(퀴즈 없음), b.advanced = True.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 4묶음 1190~1199). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 기존 실습보다 규칙이 많고 입력이 실무 기록에 가깝게: 이진 탐색 앞에 구간 합치기·누적값·접미 최솟값 같은 준비 단계를 이어 쓴다.
# 겹침: 1156 은 bisect 의 뜻·처음 깨진 빌드, 1157 은 range_count·min_capacity(나누기 최소 용량)·ip_owner·last_release,
#   1171 은 min_rate·tier_bill·ring_log·fair_cap, 1177 은 fill_level(수위)·kth_latency(개수로 K 번째)·window_overlap,
#   1185 는 snapshot_get·cache_size(LRU 시뮬레이션 판정)·log_slice·version_policy, 1186 fw_allow 는 허용 대역에서 차단 대역을 빼고 남은 주소(윈도우 단원).
#   free_uid 는 예약 범위를 합친 뒤 "범위 시작 앞의 빈 번호 수" 라는 단조 배열을 만들어 질문마다 K 번째 빈 번호를 bisect 로 찾는다(빈 번호를 펼칠 수 없는 40억 공간).
#     fw_allow 는 남은 주소를 세거나 펼치는 문제이고, 여기는 순위(K 번째)로 위치를 찾는 질문이 중심이다.
#   replica_spread 는 답(최소 간격)을 이진 탐색하되 판정이 탐욕 배치이고, 이미 정해진 랙에서 양쪽으로 따로 놓는 규칙이 있다. 1157 min_capacity·1171 min_rate 는 최소값을, 여기는 최대값을 찾는다.
#   cheapest_type 은 리전별로 정렬한 표에 접미 최솟값·접두 최댓값을 미리 만들어 두 종류 질문(사양 이상 가장 싼 것, 예산 안 가장 큰 것)을 bisect 한 번씩으로 답한다.
#     1157 ip_owner·1185 version_policy 는 구간 표에서 자기 구간 찾기이고, 여기는 "경계 너머 전체에서 가장 좋은 것" 을 미리 계산해 두는 점이 다르다.
# 큰 입력 실측(2026-12-15, etude-linux 이미지·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측(etude-linux, --cpus=1, python 3.10): 바른 풀이 큰 입력 0.36초(예약 10만 줄, 질문 10만, FULL 약 18%), 합친 범위를 질문마다 앞에서부터 훑는 풀이는 timeout 30


b = SetBuilder(1193, '이진 탐색 실전: 예약 범위를 피한 K 번째 빈 UID, 정해진 랙에서 복제본 벌리기, 조건에 맞는 가장 싼 인스턴스',
               '이진 탐색 앞에 준비 단계를 이어 씁니다. 파이썬 solution 함수를 써서 겹치는 예약 범위를 합친 뒤 질문마다 K 번째로 비어 있는 UID 를 찾고, '
               '복제본 하나가 이미 놓인 랙에서 양쪽으로 나머지를 놓을 때 가장 가까운 두 복제본 사이를 최대로 벌리고, 리전별 인스턴스 표에서 사양 이상 가장 싼 유형과 '
               '예산 안에서 가장 큰 유형을 찾습니다.',
               'linux', '알고리즘', 133, 88, '🔭',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"}], 1193)
b.advanced = True
b.use_case = '펼칠 수 없을 만큼 넓은 번호 공간에서의 할당, 장애 범위를 줄이는 배치 간격, 질문이 쏟아지는 사양·예산 조회처럼 이진 탐색 앞에 준비가 필요한 실무 질문에 바로 답할 수 있어요.'


fn(b, 'free_uid', '예약 범위를 피해 K 번째로 비어 있는 UID', 'lo, hi, used, queries',
    r'''
사내 계정 번호(UID)는 `lo` 이상 `hi` 이하에서 나눠 줍니다. `used` 에는 이미 쓰거나 예약한 범위 `[시작, 끝]` 이 순서 없이 들어 있습니다(양 끝 포함). 서로 겹치기도 하고, `lo` ~ `hi` 밖으로 걸치기도 합니다.

`queries` 의 K 마다 비어 있는 번호 중 **K 번째로 작은 것**을 차례로 담아 반환하세요. 빈 번호가 K 개보다 적으면 `-1` 입니다. 질문끼리는 서로 영향이 없습니다.
''', r'''
0 ≤ `lo` ≤ `hi` ≤ 4,000,000,000
0 ≤ `used`, `queries` 의 길이 ≤ 100,000
1 ≤ K
''',
    [(1000, 1020, [[1000, 1004], [1010, 1010], [1003, 1007], [2000, 2100], [1012, 1013]], [1, 3, 4, 12]),
     (1, 3, [], [3, 4])],
    ['쓰인 번호는 1000~1007, 1010, 1012~1013 이고, 2000~2100 은 범위 밖입니다. 빈 번호는 1008, 1009, 1011, 1014 부터 1020 까지로 10개입니다.\n\n- 1번째 → 1008, 3번째 → 1011, 4번째 → 1014\n- 12번째는 없음 → -1',
     '모두 비어 있어 3번째는 3, 4번째는 없으니 -1 입니다.'],
    '빈 번호를 하나씩 펼치면 40억 칸이라 안 됩니다. 예약 범위를 **정렬해 겹치는 것끼리 합친** 뒤, 합친 범위마다 "앞에 있는 빈 번호 수"를 계산해 두세요. 이 값은 범위를 따라 줄지 않으므로, K 는 `bisect_left` 로 자리를 찾고 그 앞 범위들이 쓰는 번호 수를 `lo + K - 1` 에 더하면 됩니다.',
    r'''
from bisect import bisect_left

def solution(lo, hi, used, queries):
    starts, ends = [], []               # 겹치거나 맞닿은 범위를 합친 것
    for a, b in sorted(used):
        a, b = max(a, lo), min(b, hi)
        if a > b:
            continue
        if ends and a <= ends[-1] + 1:
            ends[-1] = max(ends[-1], b)
        else:
            starts.append(a)
            ends.append(b)
    free = []                           # free[i]: i번째 범위 앞에 있는 빈 번호 수
    taken = [0]                         # taken[i]: 앞 i개 범위가 쓰는 번호 수
    for a, b in zip(starts, ends):
        free.append(a - lo - taken[-1])
        taken.append(taken[-1] + b - a + 1)
    answer = []
    for k in queries:
        i = bisect_left(free, k)        # K번째 빈 번호 앞에 있는 범위의 수
        uid = lo + k - 1 + taken[i]
        answer.append(uid if uid <= hi else -1)
    return answer
''', r'''
정렬·합치기 O(N log N) + 질문마다 O(log N). gaps 는 줄지 않는 배열이라 bisect 를 쓸 수 있다
i 개 범위가 K 번째 빈 번호보다 앞에 있으면, 그 번호는 lo 에서 (K - 1) 칸의 빈 번호와 taken[i] 칸의 예약 번호를 지나 있다
맞닿은 범위(1-3, 4-6)는 합쳐도 되고 안 합쳐도 답이 같다. 겹치는 범위를 합치지 않으면 예약 칸을 두 번 세어 틀린다
''',
    gen=r'''
import random, bisect
def gen(r, n, q, lo, hi, maxlen, kmax):
    rows = []
    for _ in range(n):
        a = r.randint(max(0, lo - maxlen), hi + maxlen)
        if r.random() < 0.6:
            rows.append(f'{a}-{a + r.randint(0, maxlen)}')
        else:
            rows.append(str(a))
    qs = [str(r.randint(1, kmax)) for _ in range(q)]
    return f'{lo} {hi} {n} {q}\n' + ''.join(x + '\n' for x in rows) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11931)
    cs = ['', '10 20 0 3\n1\n11\n12\n', '10 20 1 2\n10-20\n1\n5\n', '10 20 2 3\n10\n20\n1\n9\n10\n',
          '100 200 3 4\n90-105\n150-160\n155-170\n1\n44\n45\n81\n',
          '1 10 4 4\n3-4\n5-6\n5\n9-30\n1\n2\n3\n4\n', '1000 1009 3 3\n1003\n1003\n1001-1002\n1\n2\n7\n',
          '0 5 2 2\n7-9\n0-0\n1\n6\n', '50 60 2 3\n52-58\n53-54\n1\n2\n3\n']
    cs += [gen(r, 10, 20, 50, 120, 10, 60), gen(r, 300, 400, 1000, 20000, 60, 12000),
           gen(r, 3000, 3000, 5000, 10 ** 8, 50000, 10 ** 8 - 5 * 10 ** 7)]
    return cs
def big():
    return gen(random.Random(11932), 100000, 100000, 2000, 4 * 10 ** 9, 30000, 39 * 10 ** 8)
''',
    read='(lambda n: (int(t[0]), int(t[1]), [[int(x.split("-")[0]), int(x.split("-")[-1])] for x in t[4:4+n]], I(t[4+n:])))(int(t[2])) if t else None', show='"\\n".join("FULL" if x == -1 else str(x) for x in r)',
    brute=r'''
import random, bisect
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    lo, hi, n, q = map(int, ls[0].split())
    iv = []
    for x in ls[1:1 + n]:
        a, _, b = x.strip().partition('-')
        a = int(a); b = int(b) if b else a
        a, b = max(a, lo), min(b, hi)
        if a <= b: iv.append((a, b))
    iv.sort()
    merged = []
    for a, b in iv:
        if merged and a <= merged[-1][1] + 1:
            if b > merged[-1][1]: merged[-1][1] = b
        else:
            merged.append([a, b])
    free_before, used = [], [0]
    for a, b in merged:
        free_before.append(a - lo - used[-1])
        used.append(used[-1] + b - a + 1)
    out = []
    for x in ls[1 + n:1 + n + q]:
        k = int(x)
        j = bisect.bisect_left(free_before, k)
        ans = lo + k - 1 + used[j]
        out.append(str(ans) if ans <= hi else 'FULL')
    return '\n'.join(out)
''')

fn(b, 'replica_spread', '복제본을 최대한 벌려 놓기', 'r, home, spots',
    r'''
한 줄로 늘어선 랙에 복제본 `r` 개를 서로 최대한 떨어뜨려 놓으려 합니다. `spots` 는 복제본을 놓을 수 있는 랙의 위치(미터)이고, 순서 없이 들어 있으며 모두 다릅니다. 랙 하나에는 하나까지만 놓습니다.

`home` 이 `None` 이 아니면 그 위치에 복제본 하나가 **이미 놓여 있고**, `r` 개에 포함됩니다.

**가장 가까운 두 복제본 사이의 거리**를 최대로 할 때 그 거리를 반환하세요. `r` 개를 놓을 수 없으면 `-1` 입니다.
''', r'''
2 ≤ `r`
0 ≤ `spots` 의 길이 ≤ 60,000
`home` 은 `spots` 에 들어 있지 않습니다
''',
    [(4, 45, [60, 0, 30, 90]),
     (3, None, [1, 2, 8, 4, 9])],
    ['45 는 이미 놓여 있고 셋을 더 고릅니다. 0, 45, 60, 90 이면 45 와 60 이 15 떨어져 있고, 0, 30, 45, 90 이면 30 과 45 가 15 떨어져 있습니다. 어떻게 골라도 **15** 가 최선입니다.',
     '1, 4, 9 를 고르면 간격이 3 과 5 라서 **3** 입니다. 4 이상 떨어진 셋은 고를 수 없습니다.'],
    '"모두 d 이상 떨어지게 r 개를 놓을 수 있는가"는 d 가 클수록 어려워지기만 하므로, **d 를 이진 탐색**하세요. 판정은 정렬한 위치에서 "앞 복제본에서 d 이상 떨어진 첫 랙"을 차례로 고르면 됩니다. 이미 놓인 것이 있으면 거기서 오른쪽과 왼쪽으로 따로 고릅니다. 위치가 10억까지라 d 를 1씩 늘려 보면 끝나지 않습니다.',
    r'''
def place(spots, last, d):              # last 에서 시작해 d 이상 떨어진 곳에 놓은 개수
    count = 0
    for p in spots:
        if abs(p - last) >= d:
            count += 1
            last = p
    return count

def solution(r, home, spots):
    spots = sorted(spots)
    if len(spots) + (home is not None) < r:
        return -1
    if home is None:                    # 맨 왼쪽에는 언제나 놓는 것이 좋다
        home = spots[0]
    right = [p for p in spots if p > home]
    left = [p for p in reversed(spots) if p < home]
    lo, hi = 1, max(spots + [home]) - min(spots + [home])
    while lo < hi:                      # r 개를 놓을 수 있는 가장 큰 d
        mid = (lo + hi + 1) // 2
        if 1 + place(right, home, mid) + place(left, home, mid) >= r:
            lo = mid
        else:
            hi = mid - 1
    return lo
''', r'''
답 d 를 이진 탐색(위치 범위 10억이면 약 30번) × 판정 O(N). 판정은 '되는 d 면 더 작은 d 도 된다' 는 단조성이 근거다
고정랙이 있으면 오른쪽은 가장 가까운 것부터 왼쪽으로, 왼쪽은 가장 가까운 것부터 오른쪽으로 탐욕으로 고르면 된다(양쪽은 서로 영향이 없음)
판정 안에서 bisect 로 '다음 후보' 로 건너뛰면 O(R log N) 으로 더 빨라진다
''',
    gen=r'''
import random, bisect
def gen(r, n, span, need, fixed, full):
    ps = r.sample(range(span), n)
    rows = [f'rack-{i:05d} {p} {0 if r.random() < full else r.randint(1, 8)}' for i, p in enumerate(ps)]
    f = f'rack-{r.randrange(n):05d}' if fixed else '-'
    return f'{need} {f}\n' + ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(11933)
    cs = ['', '2 -\na 5 1\n', '2 -\na 5 1\nb 9 0\n', '2 b\na 5 1\nb 9 0\n', '2 -\na 5 1\nb 9 2\n',
          '3 -\na 0 1\nb 4 1\nc 5 1\nd 10 1\n', '3 c\na 0 1\nb 4 1\nc 5 1\nd 10 1\n',
          '3 a\na 0 0\nb 4 1\nc 5 1\nd 10 1\n', '4 x\nx 50 0\nl1 10 1\nl2 30 1\nr1 60 1\nr2 100 1\nr3 90 0\n',
          '2 m\nm 7 3\nn 1 1\n', '5 -\na 1 1\nb 2 1\nc 3 1\nd 4 1\ne 5 1\n',
          '3 q\np 0 1\nq 1 1\nr 100 1\n']
    cs += [gen(r, 12, 60, 4, False, 0.2), gen(r, 12, 60, 4, True, 0.2), gen(r, 300, 10000, 25, True, 0.3),
           gen(r, 300, 10000, 25, False, 0.3), gen(r, 4000, 10 ** 9, 300, True, 0.1)]
    return cs
def big():
    return gen(random.Random(11934), 60000, 10 ** 9, 37, True, 0.15)
''',
    read='(lambda R: (int(t[0]), next((int(p[1]) for p in R if p[0] == t[1]), None), [int(p[1]) for p in R if p[0] != t[1] and int(p[2]) > 0]))([x.split() for x in L[1:] if x.strip()]) if t else None', show='"IMPOSSIBLE" if r == -1 else str(r)',
    brute=r'''
import random, bisect
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    rs, fixed = ls[0].split()
    need = int(rs)
    pos, fp = [], None
    for x in ls[1:]:
        name, p, free = x.split()
        if name == fixed:
            fp = int(p)
        if name == fixed or int(free) > 0:
            pos.append(int(p))
    pos.sort()
    if len(pos) < need: return 'IMPOSSIBLE'
    def count(d):
        if fp is None:
            c, last = 1, pos[0]
            while c < need:
                i = bisect.bisect_left(pos, last + d)
                if i == len(pos): break
                c, last = c + 1, pos[i]
            return c
        c, last = 1, fp
        while c < need:
            i = bisect.bisect_left(pos, last + d)
            if i == len(pos): break
            c, last = c + 1, pos[i]
        last = fp
        while c < need:
            i = bisect.bisect_right(pos, last - d) - 1
            if i < 0: break
            c, last = c + 1, pos[i]
        return c
    lo, hi = 1, pos[-1] - pos[0]
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count(mid) >= need: lo = mid
        else: hi = mid - 1
    return str(lo)
''')

fn(b, 'cheapest_type', '사양 이상 가장 싼 인스턴스와 예산 안 가장 큰 인스턴스', 'types, queries',
    r'''
클라우드 인스턴스 표 `types` 에 `[유형, 리전, vCPU, 시간당 가격]` 이 들어 있습니다. `queries` 의 질문은 두 가지입니다.

- `["need", 리전, c]`: 그 리전에서 vCPU 가 c **이상**인 것 중 **가장 싼** 것. 가격이 같으면 vCPU 가 작은 것, 그다음 이름순입니다.
- `["budget", 리전, p]`: 그 리전에서 가격이 p **이하**인 것 중 **vCPU 가 가장 큰** 것. vCPU 가 같으면 싼 것, 그다음 이름순입니다.

질문마다 고른 유형의 이름을 차례로 반환하세요. 고를 것이 없으면 `"NONE"` 입니다.
''', r'''
0 ≤ `types` 의 길이 ≤ 100,000
0 ≤ `queries` 의 길이 ≤ 100,000
''',
    [([['c7.large', 'seoul', 2, 120], ['c7.xlarge', 'seoul', 4, 230], ['m7.xlarge', 'seoul', 4, 210], ['r7.xlarge', 'seoul', 4, 210], ['c7.4xlarge', 'seoul', 16, 520], ['t4.xlarge', 'tokyo', 4, 200]], [['need', 'seoul', 3], ['need', 'seoul', 5], ['budget', 'seoul', 215], ['budget', 'seoul', 115]]),
     ([['a', 'x', 2, 10], ['b', 'x', 8, 10]], [['need', 'x', 1], ['budget', 'x', 10], ['need', 'y', 1]])],
    ['- vCPU 3 이상: 가장 싼 210 이 둘이고 vCPU 도 같아 이름이 앞선 `m7.xlarge`\n- vCPU 5 이상: `c7.4xlarge` 뿐\n- 215 이하: vCPU 4 인 두 개 중 이름이 앞선 `m7.xlarge`\n- 115 이하: 없음 → `NONE`',
     'need 는 값이 같으면 vCPU 가 작은 `a`, budget 은 vCPU 가 큰 `b` 입니다. 리전 y 는 표에 없어 `NONE` 입니다.'],
    '질문이 10만 개라 질문마다 표를 훑으면 안 됩니다. 리전마다 **vCPU 순으로 정렬**하고 뒤에서부터 "여기부터 끝까지 가장 좋은 것(가격, vCPU, 이름 최소)" 을 저장해 두면, `need` 는 `bisect_left` 한 번으로 그 자리의 값을 읽으면 됩니다. `budget` 은 반대로 **가격순으로 정렬**하고 앞에서부터 "처음부터 여기까지 가장 좋은 것" 을 저장한 뒤 `bisect_right` 로 찾습니다.',
    r'''
from bisect import bisect_left, bisect_right

def running_min(items):                 # 앞에서부터 여기까지 가장 작은 것
    out = []
    for x in items:
        out.append(min(out[-1], x) if out else x)
    return out

def solution(types, queries):
    by = {}
    for name, region, cpu, price in types:
        by.setdefault(region, []).append((name, cpu, price))
    need, budget = {}, {}
    for region, rows in by.items():
        rows.sort(key=lambda x: x[1])   # vCPU 순, 뒤에서부터 가장 싼 것
        best = running_min((price, cpu, name) for name, cpu, price in reversed(rows))
        need[region] = ([x[1] for x in rows], best[::-1])
        rows = sorted(rows, key=lambda x: x[2])     # 가격순, 앞에서부터 가장 큰 것
        best = running_min((-cpu, price, name) for name, cpu, price in rows)
        budget[region] = ([x[2] for x in rows], best)
    answer = []
    for kind, region, v in queries:
        found = 'NONE'
        if region in by and kind == 'need':
            cpus, best = need[region]
            i = bisect_left(cpus, v)
            if i < len(best):
                found = best[i][2]
        elif region in by:
            prices, best = budget[region]
            i = bisect_right(prices, v)
            if i > 0:
                found = best[i - 1][2]
        answer.append(found)
    return answer
''', r'''
리전마다 정렬 O(N log N) + 접미 최솟값·접두 최솟값 O(N), 질문마다 bisect O(log N)
'최대' 를 고르는 budget 은 vCPU 에 - 를 붙여 '최소' 하나로 동점 규칙(싼 것, 이름순)까지 튜플 비교에 맡긴다
표가 자주 바뀌면 이 미리 계산을 다시 해야 한다. 그때는 세그먼트 트리처럼 고칠 수 있는 구조를 쓴다
''',
    gen=r'''
import random, bisect
def gen(r, n, q, regs, cpu_hi, zero):
    rg = ['seoul', 'tokyo', 'virginia', 'oregon', 'frankfurt', 'mumbai', 'sydney', 'saopaulo'][:regs]
    fam = ['c', 'm', 'r', 't', 'g', 'i']
    rows = []
    for i in range(n):
        c = r.randint(1, cpu_hi)
        p = c * r.randint(30, 60) + r.randint(0, 200)
        rows.append(f'{r.choice(fam)}{r.randint(5, 8)}-{i:05d} {r.choice(rg)} {c} {p} {0 if r.random() < zero else r.randint(1, 50)}')
    qs = []
    for _ in range(q):
        g = r.choice(rg) if r.random() < 0.97 else 'jakarta'
        if r.random() < 0.5:
            qs.append(f'need {g} {r.randint(1, cpu_hi + 2)}')
        else:
            qs.append(f'budget {g} {r.randint(10, cpu_hi * 60)}')
    return f'{n} {q}\n' + ''.join(x + '\n' for x in rows) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11935)
    cs = ['', '0 2\nneed seoul 1\nbudget seoul 100\n', '1 3\na seoul 4 100 0\nneed seoul 1\nbudget seoul 100\nneed tokyo 1\n',
          '2 4\na seoul 4 100 1\nb tokyo 8 90 1\nneed seoul 4\nneed seoul 5\nbudget seoul 99\nbudget seoul 100\n',
          '3 2\nx seoul 4 100 1\nw seoul 8 100 1\nv seoul 2 100 1\nneed seoul 1\nbudget seoul 100\n',
          '3 2\nb seoul 8 100 1\na seoul 8 100 1\nc seoul 8 120 1\nneed seoul 8\nbudget seoul 500\n',
          '4 4\ns seoul 2 50 1\nm seoul 4 300 1\nl seoul 16 200 1\nx seoul 32 900 0\nneed seoul 3\nneed seoul 17\nbudget seoul 250\nbudget seoul 49\n',
          '3 2\np seoul 8 300 1\nq seoul 8 200 1\nr seoul 2 100 1\nbudget seoul 300\nneed seoul 2\n']
    cs += [gen(r, 20, 30, 2, 16, 0.2), gen(r, 400, 500, 4, 64, 0.2), gen(r, 5000, 5000, 6, 192, 0.1)]
    return cs
def big():
    return gen(random.Random(11936), 100000, 100000, 8, 400, 0.1)
''',
    read='(lambda n: ([[p[0], p[1], int(p[2]), int(p[3])] for p in map(str.split, L[1:1+n]) if p[4] != "0"], [[p[0], p[1], int(p[2])] for p in map(str.split, L[1+n:]) if p]))(int(t[0])) if t else None', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    n, q = map(int, ls[0].split())
    by = {}
    for x in ls[1:1 + n]:
        name, reg, cpu, price, stock = x.split()
        if int(stock) > 0:
            by.setdefault(reg, []).append((int(cpu), int(price), name))
    idx = {}
    for reg, items in by.items():
        a = sorted(items)
        suf = [None] * (len(a) + 1)
        for i in range(len(a) - 1, -1, -1):
            c, p, nm = a[i]
            k = (p, c, nm)
            suf[i] = k if suf[i + 1] is None or k < suf[i + 1] else suf[i + 1]
        b = sorted(items, key=lambda t: t[1])
        pre = []
        for c, p, nm in b:
            k = (-c, p, nm)
            pre.append(k if not pre or k < pre[-1] else pre[-1])
        idx[reg] = ([t[0] for t in a], suf, [t[1] for t in b], pre)
    out = []
    for x in ls[1 + n:1 + n + q]:
        kind, reg, v = x.split()
        v = int(v)
        if reg not in idx:
            out.append('NONE'); continue
        cpus, suf, prices, pre = idx[reg]
        if kind == 'need':
            k = suf[bisect.bisect_left(cpus, v)]
            out.append('NONE' if k is None else f'{k[2]} {k[1]} {k[0]}')
        else:
            i = bisect.bisect_right(prices, v)
            out.append('NONE' if i == 0 else f'{pre[i - 1][2]} {-pre[i - 1][0]} {pre[i - 1][1]}')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(y.split()[0] for y in _s(x).split('\n') if y)
''')

if __name__ == '__main__':
    preview(b)
