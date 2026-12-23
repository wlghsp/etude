import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1199: 알고리즘 단원 137 끝의 종합 실전 2(용량·배치 계획). 코드 실습만 3개, 심화(b.advanced). display_order 172(1197 이 170, 1198 이 171).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 시나리오: 용량을 얼마나 살지, 몇 명(대)이 필요한지, 무엇을 받을지 정한다. 한 문제에 여러 단원 기법을 이어 쓴다.
#   ri_plan     : 해시(풀·시간별 합치기) + 정렬 + "한 대 늘릴 때의 이득" 추론(볼록 비용, 정렬된 위치로 바로 답). 같은 비용이면 작은 k.
#   min_workers : 정렬(도착순, 같으면 입력순) + 힙(가장 먼저 비는 작업자) 흉내 + 답에 대한 이진 탐색(작업자가 늘면 대기가 늘지 않음).
#   gpu_booking : 정렬(끝순) + 탐욕(맞는 노드 중 가장 늦게 빈 노드) + bisect 로 정렬된 비는 시각 목록 유지. 노드 K 대의 구간 최대 받기.
# 겹침: 1157 min_capacity·1171 min_rate 는 답 이진 탐색이지만 판정이 누적 합 한 번, 1167 worker_pool 은 작업자 K 명 흉내(최소 K 찾기 없음),
#   1165 max_jobs 는 노드 1대(K=1), 1181 room_assign 은 모두 받고 방 번호만 배정, 1176 hist_percentile·1171 tier_bill 은 분포·요금 계산만,
#   1189 ess_cost 는 축전지 요금, 1184 backup_split 은 큰 것부터 덜 실린 서버, 1186 vm_pack 은 호스트당 두 개. 여기서는 그 기법을 한 문제 안에서 엮고
#   (해시 + 정렬 + 한계 이득, 흉내 + 이진 탐색, 끝순 탐욕 + bisect), 1198(장애 분석: 근원 서비스, 경보 묶기, 복구 순서)과도 소재가 다르다.
#   1197 은 처음에 runner_jobs(러너 K 대 구간 최대)가 gpu_booking 과 같은 문제였으나 2026-12-15 리뷰로 dump_ship(덤프·전송 두 단계 순서, 존슨 규칙)으로 바꿔 이제 겹치지 않는다.
# 큰 입력 실측(2026-12-15, etude-linux python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.
# 실측(etude-linux): 바른 풀이 큰 입력 0.23초(풀 12개 × 1년 8760시간, 사용량 수천 대), k 를 0 부터 올리며 비용이 줄지 않을 때 멈추는 풀이는 28초,
#   k 를 0 부터 최대 사용량까지 모두 계산하는 풀이는 timeout 40. 비용을 몇 번만 계산하는 삼분·이진 탐색은 빨라 통과(효율적이면 인정)
b = SetBuilder(1199, '종합 실전 2 용량·배치 계획: 예약 인스턴스 대수, 대기 목표를 지키는 작업자 수, GPU 예약 최대로 받기',
               '파이썬 solution 함수를 써서 용량·배치 계획 도구를 만듭니다. 시간별 사용량으로 예약 인스턴스를 몇 대 살지(해시·정렬·한 대 늘릴 때의 이득), '
               '대기 시간 목표를 지키는 가장 적은 작업자 수(힙 흉내·답 이진 탐색), 노드 K 대로 받을 수 있는 가장 많은 학습 예약(끝순 탐욕·bisect)처럼 '
               '여러 단원의 기법을 한 문제에서 이어 씁니다.',
               'linux', '알고리즘', 137, 172, '📈',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1199)
b.use_case = '1년 치 사용량으로 예약 인스턴스를 몇 대 살지, 대기 목표를 지키려면 작업자가 몇 명 필요한지, 노드 K 대로 예약을 몇 개 받을 수 있는지 바로 계산할 수 있어요.'
b.advanced = True


fn(b, 'ri_plan', '예약 인스턴스를 몇 대 살까', 'rent, price, usage',
    r'''
클라우드 서버를 미리 예약하면 싸게 쓸 수 있습니다. `usage` 는 시간마다 쓴 서버 수입니다.

- 예약 서버 한 대는 쓰든 안 쓰든 **시간마다** `rent` 원입니다.
- 어느 시간의 사용량이 예약한 수보다 많으면, 넘는 만큼 한 대에 `price` 원을 냅니다.

전체 비용이 가장 적은 예약 대수와 그 비용을 `[대수, 비용]` 으로 반환하세요. 비용이 같으면 대수가 적은 쪽입니다.
''', r'''
1 ≤ `rent`, `price`
1 ≤ `usage` 의 길이 ≤ 8,760
0 ≤ 사용량 ≤ 30,000
''',
    [(2, 5, [4, 6, 5, 1, 0, 0]),
     (1, 4, [0, 0, 0, 0, 8, 0])],
    ['시간이 6개라 한 대를 예약하면 12 가 들고, 사용량이 그보다 많은 시간마다 5 를 아낍니다.\n\n- 4번째 서버: 4대 이상 쓴 시간이 셋 → 15 를 아끼니 예약\n- 5번째 서버: 5대 이상 쓴 시간이 둘 → 10 만 아끼니 그만\n\n4대를 예약하면 4 × 12 = 48, 넘친 2 + 1 = 3대에 15, 모두 63 입니다.',
     '한 대에 6 이 드는데 아끼는 것은 한 시간의 4 뿐입니다. 0대를 예약하고 8 × 4 = 32 를 냅니다.'],
    'k 를 한 대 늘리면 `rent × 시간 수` 가 늘고, **사용량이 k 보다 큰 시간 수 × price** 만큼 줍니다. 사용량을 큰 순으로 정렬하면 "k 보다 큰 시간 수"가 위치로 바로 보여서, 늘려도 이득이 없는 첫 k 를 찾을 수 있습니다. k 를 하나씩 올리며 매번 비용을 다시 계산하면 시간이 모자랍니다.',
    r'''
def solution(rent, price, usage):
    usage = sorted(usage, reverse=True)
    # k 를 한 대 늘리면 rent * 시간 수가 들고, 사용량이 k 보다 큰 시간마다 price 를 아낀다
    enough = rent * len(usage) // price     # 그런 시간이 이만큼 이하면 더 늘릴 까닭이 없다
    k = usage[enough] if enough < len(usage) else 0
    extra = sum(x - k for x in usage if x > k)
    return [k, k * rent * len(usage) + extra * price]
''', r'''
k 를 늘릴 때 이득(k 보다 큰 시간 수 × price)이 점점 줄어 비용은 볼록하다. 그래서 "더 늘려도 이득이 없는 첫 k"가 최소이고, 같은 비용이면 그중 가장 작은 k 다
enough = rent × 시간 수 // price 로 두면 답은 큰 순 정렬의 enough 번째 값(0 부터, 없으면 0)이다. 정렬 O(n log n)
예약이 온디맨드보다 쌀수록(rent 가 작을수록) enough 가 작아져 더 많이 산다. 사용량 분포의 "위에서 enough 번째 시간"을 보면 된다는 점에서 백분위와 같은 계산이다
''',
    gen=r'''
def gen(r, h, pools, extra, mx):
    lines = []
    for i in range(pools):
        name = f'pool-{chr(97 + i % 26)}{i}'
        rc = r.randint(30, 70); pc = r.randint(rc + 10, 3 * rc)
        lines.append(f'price {name} {rc} {pc}')
        base = r.randint(mx // 10, mx // 3); amp = r.randint(mx // 10, mx // 2)
        for t in range(h):
            if r.random() < 0.08: continue
            u = base + (amp if 9 <= t % 24 < 18 else 0) + r.randint(0, mx // 5) + (r.randint(0, mx) if r.random() < 0.01 else 0)
            parts = 1 + (r.random() < extra)
            for q in range(parts):
                lines.append(f'use {name} {t} {u // parts + (u % parts if q == 0 else 0)}')
    r.shuffle(lines)
    return f'{h}\n' + '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11991)
    cs = ['', '24\n', '10\nprice a 5 10\n', '10\nprice a 5 10\nuse a 0 7\n', '4\nprice a 1 2\nuse a 0 3\nuse a 1 3\nuse a 2 1\n',
          '4\nprice a 1 2\nuse a 0 3\nuse a 1 2\nuse a 1 1\nuse a 2 1\n', '3\nprice a 2 3\nuse a 0 5\nuse a 1 5\nuse a 2 5\n',
          '5\nuse b 0 4\nprice b 10 11\nprice a 1 100\nuse a 4 9\nuse b 1 2\n', '2\nprice x 7 7\nuse x 0 10\nuse x 1 10\n',
          '6\nprice p 3 9\nuse p 0 1\nuse p 1 2\nuse p 2 3\nuse p 3 4\nuse p 4 5\nuse p 5 6\n']
    cs += [gen(r, 48, 2, 0.3, 20), gen(r, 24 * 30, 4, 0.3, 300), gen(r, 24 * 90, 6, 0.3, 3000)]
    return cs
def big():
    return gen(random.Random(11992), 24 * 365, 12, 0.3, 16000)
''',
    read='(lambda P: (lambda q: (int(q[2]), int(q[3]), (lambda u: [u.__setitem__(int(p[2]), u[int(p[2])] + int(p[3])) for p in P if p[0] == "use" and p[1] == q[1]] and u or u)([0] * int(P[0][0]))))(min(p for p in P if p[0] == "price")) if any(p[0] == "price" for p in P) else None)([x.split() for x in L if x.strip()])', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if not ls: return ''
    h = int(ls[0][0]); price, use = {}, {}
    for p in ls[1:]:
        if p[0] == 'price': price[p[1]] = (int(p[2]), int(p[3]))
        else:
            u = use.setdefault(p[1], {}); u[int(p[2])] = u.get(int(p[2]), 0) + int(p[3])
    out = []
    for pool in sorted(price):
        rc, pc = price[pool]
        v = sorted(use.get(pool, {}).values(), reverse=True)
        m = rc * h // pc
        k = v[m] if m < len(v) else 0
        cost = k * rc * h + pc * sum(x - k for x in v if x > k)
        out.append(f'{pool} {k} {cost}')
    return '\n'.join(out)
_s = solve
def solve(x): return ' '.join(_s(x).split('\n')[0].split()[1:])
''')

fn(b, 'min_workers', '대기 시간 목표를 지키는 최소 작업자 수', 'w, jobs',
    r'''
작업이 도착한 순서대로 `jobs` 에 `[도착 시각, 처리 시간]` 으로 들어 있습니다. 작업은 이 순서대로 **가장 먼저 비는 작업자**에게 가서, 그 작업자가 비는 대로 시작합니다. 작업자는 모두 0 부터 비어 있습니다.

모든 작업의 기다린 시간(시작 − 도착)이 `w` 이하가 되는 **가장 적은 작업자 수**를 반환하세요.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 36,000
0 ≤ `w`
1 ≤ 처리 시간
''',
    [(5, [[0, 10], [0, 10], [2, 4], [3, 4], [3, 1], [20, 5]]),
     (0, [[1, 2], [3, 1]])],
    ['- 3명: 세 명이 10, 10, 6 까지 바빠 넷째 작업은 6에 시작해 10에 끝남. 다섯째는 3에 와서 10까지 7 을 기다림 → 안 됨\n- 4명: 다섯째 작업이 6에 시작해 3 을 기다리는 것이 가장 긴 대기 → 됨\n\n답은 **4** 입니다.',
     '첫 작업이 3에 끝나고 둘째가 바로 3에 시작합니다. 기다리지 않으니 **1** 명이면 됩니다.'],
    '작업자가 늘어도 어떤 작업도 더 늦게 시작하지 않으므로, "k 명이면 되는가"는 k 가 커지면 계속 참입니다. 그래서 **k 를 이진 탐색**할 수 있습니다. k 가 정해지면 작업자마다 비는 시각을 최소 힙에 두고 한 번 흉내 냅니다(맨 위가 가장 먼저 비는 작업자). k 를 1 부터 하나씩 늘리면 시간이 모자랍니다.',
    r'''
import heapq

def solution(w, jobs):
    def enough(k):                      # k 명이면 아무도 w 보다 오래 기다리지 않는가
        free = [0] * k                  # 작업자마다 비는 시각(최소 힙)
        for come, need in jobs:
            start = max(come, free[0])
            if start - come > w:
                return False
            heapq.heapreplace(free, start + need)
        return True

    lo, hi = 1, len(jobs)
    while lo < hi:
        mid = (lo + hi) // 2
        if enough(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
''', r'''
흉내 한 번 O(N log k), 이진 탐색 O(log N) 번. 대기가 w 를 넘는 순간 그 k 는 탈락이라 끝까지 볼 필요가 없다
평소 부하는 몇 명이면 되지만 끝 무렵 몰림 때문에 답이 커진다. 몰리는 작업만 따로 큐로 빼거나 자동 증설을 둘 근거가 된다
이진 탐색이 맞으려면 판정이 한 방향(k 가 크면 늘 참)이어야 한다. 도착순으로 가장 먼저 비는 작업자에게 넣는 규칙은 작업자를 늘려도 시작 시각이 늦어지지 않는다
''',
    gen=r'''
import random, heapq
def gen(r, w, n, T, D, burst):
    js = []
    for i in range(n - burst):
        js.append((r.randint(0, T), r.randint(1, D)))
    bt = r.randint(T * 3 // 4, T)
    for i in range(burst):
        js.append((bt + r.randint(0, w), r.randint(D, 3 * D)))
    r.shuffle(js)
    return f'{w}\n' + ''.join(f'job{i:06d} {a} {d}\n' for i, (a, d) in enumerate(js))
def cases():
    r = random.Random(11993)
    cs = ['', '10\n', '0\nj1 5 3\n', '0\nj1 0 5\nj2 0 5\nj3 0 5\n', '5\nj1 0 5\nj2 0 5\nj3 0 5\n', '4\nj1 0 5\nj2 0 5\nj3 0 5\n',
          '3\nb 2 10\na 0 4\nc 2 1\nd 3 1\n', '0\nx 10 5\ny 15 5\nz 20 5\n', '2\nj1 0 10\nj2 1 1\nj3 1 1\nj4 1 1\n',
          '1\nj3 7 2\nj1 7 2\nj2 7 2\nj4 8 1\n', '1\nb 0 10\na 0 1\n']
    cs += [gen(r, 3, 12, 30, 5, 4), gen(r, 10, 200, 1000, 30, 40), gen(r, 60, 5000, 10 ** 5, 300, 400)]
    return cs
def big():
    return gen(random.Random(11994), 600, 36000, 10 ** 7, 3000, 2600)
''',
    read='(int(t[0]), sorted([[int(p[1]), int(p[2])] for p in map(str.split, L[1:]) if p], key=lambda x: x[0])) if len(t) > 1 else None', show='str(r)',
    brute=r'''
import random, heapq
def sim(js, k, w):
    free = [0] * k; worst = 0
    for a, d in js:
        s = max(a, free[0]); worst = max(worst, s - a)
        if worst > w: return worst
        heapq.heapreplace(free, s + d)
    return worst
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if len(ls) < 2: return '0 0'
    w = int(ls[0][0])
    js = [(int(p[1]), int(p[2])) for p in ls[1:]]
    js = [js[i] for i in sorted(range(len(js)), key=lambda i: (js[i][0], i))]
    lo, hi = 1, len(js)
    while lo < hi:
        m = (lo + hi) // 2
        if sim(js, m, w) <= w: hi = m
        else: lo = m + 1
    return f'{lo} {sim(js, lo, w)}'
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'gpu_booking', 'GPU 노드 K 대로 받을 수 있는 최대 예약 수', 'k, bookings',
    r'''
GPU 노드 `k` 대의 예약을 받습니다. `bookings` 의 `[시작, 끝]` 예약은 노드 하나를 시작부터 끝까지 통째로 씁니다. 끝난 노드는 같은 시각에 시작하는 예약이 바로 쓸 수 있습니다.

예약 중 일부를 골라 받을 때, **받을 수 있는 예약의 최대 수**를 반환하세요.
''', r'''
1 ≤ `k` ≤ 3,000
0 ≤ `bookings` 의 길이 ≤ 100,000
0 ≤ 시작 < 끝
''',
    [(2, [[1, 9], [3, 6], [7, 14], [8, 10], [9, 12], [10, 11]]),
     (1, [[0, 5], [5, 7], [4, 6]])],
    ['[7, 14] 하나만 빼면 두 노드에 이렇게 들어갑니다.\n\n- 노드 1: 1~9, 9~12\n- 노드 2: 3~6, 8~10, 10~11\n\n모두 **5** 개입니다.',
     '0~5 가 끝나자마자 5~7 을 받습니다. 답은 **2** 입니다.'],
    '끝나는 시각이 이른 예약부터 보면서 받을 수 있으면 받습니다. 넣을 노드는 **시작 전에 비는 노드 중 가장 늦게 빈 노드**입니다. 가장 먼저 빈 노드에 넣으면 일찍부터 비어 있던 노드를 써 버려, 일찍 시작하는 뒤 예약을 못 받습니다. 노드마다 비는 시각을 정렬된 리스트로 두고 `bisect` 로 시작 시각 이하인 마지막 위치를 찾으세요. 예약마다 노드 `k` 개를 다 훑으면 노드 3천 대·예약 10만 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
from bisect import bisect_right, insort

def solution(k, bookings):
    free = [0] * k                      # 노드마다 비는 시각(정렬해 둔다)
    count = 0
    for start, end in sorted(bookings, key=lambda x: x[1]):     # 끝나는 시각순
        i = bisect_right(free, start)   # start 까지 비는 노드는 free[:i]
        if i:
            del free[i - 1]             # 그중 가장 늦게 빈 노드를 쓴다
            insort(free, end)
            count += 1
    return count
''', r'''
k = 1 이면 1165 의 "끝나는 시각순으로 작업 최대로 넣기"와 같다. 노드가 여럿이면 "맞는 노드 중 가장 늦게 빈 것"을 골라야 최적이다(교환 논증)
정렬 O(N log N), 예약마다 bisect O(log k) 와 리스트 삭제·삽입(k 칸 옮기기라 k 가 수천이면 빠르다)
시작순으로 보며 빈 노드가 있으면 받는 방법은 일찍 시작해 오래 가는 예약 하나가 짧은 예약 여럿을 막아 틀린다
''',
    gen=r'''
import random, bisect
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if len(ls) < 2: return '0'
    k = int(ls[0][0])
    js = sorted((int(p[2]), int(p[1])) for p in ls[1:])
    free = [0] * k; got = 0
    for e, s in js:
        i = bisect.bisect_right(free, s)
        if i:
            del free[i - 1]; bisect.insort(free, e); got += 1
    return str(got)
def k_earliest(k, js):
    free = [0] * k; got = 0
    for e, s in sorted((e, s) for s, e in js):
        i = free.index(min(free))
        if free[i] <= s: free[i] = e; got += 1
    return got
def k_bystart(k, js):
    free = [0] * k; got = 0
    for s, e in sorted(js):
        i = free.index(min(free))
        if free[i] <= s: free[i] = e; got += 1
    return got
def best(k, js):
    return int(solve(f'{k}\n' + ''.join(f'x {s} {e}\n' for s, e in js)))
def gen(r, k, n, T, D):
    while True:
        js = []
        for _ in range(n):
            s = r.randint(0, T); js.append((s, s + r.randint(1, D)))
        b = best(k, js)
        if b < n and k_earliest(k, js) != b and k_bystart(k, js) != b:
            return f'{k}\n' + ''.join(f'r{i:06d} {s} {e}\n' for i, (s, e) in enumerate(js))
def cases():
    r = random.Random(11995)
    cs = ['', '3\n', '1\na 0 10\n', '2\na 0 10\nb 0 10\nc 0 10\n', '1\na 0 5\nb 5 9\nc 9 12\n', '1\nlong 0 100\nx 1 2\ny 3 4\nz 5 6\n',
          '2\na 0 3\nb 0 6\nc 3 7\nd 6 9\n', '2\nr1 0 4\nr2 1 2\nr3 2 5\nr4 3 6\nr5 4 8\n', '3\na 0 1\n']
    cs += [gen(r, 2, 8, 20, 8), gen(r, 3, 20, 60, 15), gen(r, 5, 200, 1000, 80), gen(r, 40, 5000, 10 ** 5, 2000)]
    return cs
def big():
    r = random.Random(11996)
    k, n = 3000, 100000
    js = []
    for _ in range(n):
        s = r.randint(0, 10 ** 7); js.append((s, s + r.randint(1, 900000)))
    return f'{k}\n' + ''.join(f'r{i:06d} {s} {e}\n' for i, (s, e) in enumerate(js))
''',
    read='(int(t[0]), [[int(p[1]), int(p[2])] for p in map(str.split, L[1:]) if p]) if t else None', show='str(r)',
    brute=r'''
import random, bisect
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if len(ls) < 2: return '0'
    k = int(ls[0][0])
    js = sorted((int(p[2]), int(p[1])) for p in ls[1:])
    free = [0] * k; got = 0
    for e, s in js:
        i = bisect.bisect_right(free, s)
        if i:
            del free[i - 1]; bisect.insort(free, e); got += 1
    return str(got)
''')

if __name__ == '__main__':
    preview(b)
