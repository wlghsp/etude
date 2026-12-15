import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1199: 알고리즘 단원 137 끝의 종합 실전 2(용량·배치 계획). 코드 실습만 3개, 심화(b.advanced). display_order 172(1197 이 170, 1198 이 171).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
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
RI = Lab('ri_plan', r'''
import random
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
''', '6\nprice web 2 5\nprice batch 1 4\nuse web 0 4\nuse web 1 6\nuse web 2 3\nuse web 2 2\nuse web 3 1\nuse batch 4 8\n', big_limit=3)
# 실측(etude-linux): 바른 풀이 큰 입력 0.38초(작업 3만 6천, 답 2607명), 작업자 수를 1 부터 하나씩 늘리는 풀이는 timeout 40,
#   이진 탐색이지만 작업마다 작업자 목록 전체에서 가장 먼저 비는 사람을 찾는 풀이는 24초. 평소 부하는 몇 명이면 되고 끝 무렵 몰림이 답을 정한다
MINW = Lab('min_workers', r'''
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
''', '5\nbuild-1 0 10\nbuild-2 0 10\ntest-1 2 4\ntest-2 3 4\nlint 3 1\ndeploy 20 5\n', big_limit=3)
# 실측(etude-linux): 바른 풀이 큰 입력 0.22초(예약 10만, 노드 3천, 답 81340), 예약마다 노드 K 개를 모두 훑는 풀이는 31초.
#   숨은 입력의 무작위 경우는 "끝순 + 가장 먼저 빈 노드", "시작순 + 빈 노드 있으면 받기" 답이 바른 답과 다르게 만들었다(큰 입력에서도 58765·67389 로 다름)
GPU = Lab('gpu_booking', r'''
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
''', '2\ntrain-a 1 9\ntrain-b 3 6\ntrain-c 7 14\ntrain-d 8 10\ntrain-e 9 12\ntrain-f 10 11\n', big_limit=3)
b = SetBuilder(1199, '종합 실전 2 용량·배치 계획: 예약 인스턴스 대수, 대기 목표를 지키는 작업자 수, GPU 예약 최대로 받기',
               '편집기에 파이썬 코드를 써서 용량·배치 계획 도구를 만듭니다. 시간별 사용량으로 예약 인스턴스를 몇 대 살지(해시·정렬·한 대 늘릴 때의 이득), '
               '대기 시간 목표를 지키는 가장 적은 작업자 수(힙 흉내·답 이진 탐색), 노드 K 대로 받을 수 있는 가장 많은 학습 예약(끝순 탐욕·bisect)처럼 '
               '여러 단원의 기법을 한 문제에서 이어 쓰고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 172, '📈',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1199)
b.use_case = '1년 치 사용량으로 예약 인스턴스를 몇 대 살지, 대기 목표를 지키려면 작업자가 몇 명 필요한지, 노드 K 대로 예약을 몇 개 받을 수 있는지 바로 계산할 수 있어요.'
b.advanced = True


def lab(L, title, desc, hint, code, notes):
    sol = (f"cat > /root/algo/{L.name}.py <<'EOF'\n{code.strip()}\nEOF\n"
           f"python3 /root/algo/{L.name}.py < /root/algo/{L.name}_example.txt\n\n" + '\n'.join('# ' + x for x in notes))
    quest(b, chk, L, title, desc, hint, sol)

lab(RI, '풀마다 예약 인스턴스 몇 대를 살까',
    '`ri_plan.py` 의 입력은 첫 줄이 계획 기간의 시간 수 `H`(시간 0 ~ H-1)이고, 그 뒤 줄은 다음 둘 중 하나입니다(순서는 섞여 있음).\n\n'
    '- `price 풀 R P`: 그 인스턴스 풀의 예약 인스턴스 한 대의 시간당 비용 R 과 온디맨드 한 대의 시간당 비용 P(양의 정수).\n- `use 풀 시간 대수`: 그 시간에 쓴 인스턴스 수. 같은 풀·같은 시간이 여러 줄이면 더합니다(팀마다 따로 보고). 줄이 없는 시간은 0 대입니다.\n\n'
    '예약을 k 대 사면 기간 내내 `k × R × H` 가 들고, 시간마다 사용량이 k 를 넘는 만큼은 온디맨드로 `(사용량 - k) × P` 가 듭니다. '
    '풀마다 총비용이 가장 작은 k(비용이 같으면 작은 k)와 그 비용을 구해 `풀 k 비용` 을 풀 이름순으로 출력하세요. '
    '`price` 줄에 나온 풀만 출력하고, `use` 줄이 없는 풀은 `풀 0 0` 입니다.\n\n'
    '예시 입력의 답은 `batch 0 32` 와 `web 4 63` 입니다(web 은 2시간에 3 + 2 = 5 대. 4 대째는 12 를 더 내고 사용량이 3 을 넘는 세 시간에서 15 를 아끼지만, 5 대째는 4 를 넘는 두 시간에서 10 만 아낌).',
    'k 를 한 대 늘리면 `R × H` 가 늘고, **사용량이 k 보다 큰 시간 수 × P** 만큼 줍니다. '
    '사용량을 큰 순으로 정렬하면 "k 보다 큰 시간 수"가 위치로 바로 보여서, 늘려도 이득이 없는 첫 k 를 정렬된 목록에서 찾을 수 있습니다. '
    '비용은 k 보다 큰 사용량만 더하면 됩니다. '
    'k 를 0 부터 하나씩 올리며 매번 비용을 처음부터 다시 계산하면 사용량이 수천 대인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys

lines = [x.split() for x in sys.stdin.read().split('\n') if x.strip()]
if lines:
    hours = int(lines[0][0])
    price, use = {}, {}
    for p in lines[1:]:
        if p[0] == 'price':
            price[p[1]] = (int(p[2]), int(p[3]))
        else:  # 같은 풀·같은 시간은 더한다
            u = use.setdefault(p[1], {})
            u[int(p[2])] = u.get(int(p[2]), 0) + int(p[3])
    for pool in sorted(price):
        r, p = price[pool]
        v = sorted(use.get(pool, {}).values(), reverse=True)
        # k 를 하나 늘리면 r*hours 가 들고, 사용량이 k 보다 큰 시간 수 * p 가 준다
        m = r * hours // p          # 사용량이 k 보다 큰 시간이 m 개 이하가 되면 멈춘다
        k = v[m] if m < len(v) else 0
        cost = k * r * hours + p * sum(x - k for x in v if x > k)
        print(pool, k, cost)
''',
    ['k 를 늘릴 때 이득(k 보다 큰 시간 수 × P)이 점점 줄어 비용은 볼록하다. 그래서 "더 늘려도 이득이 없는 첫 k"가 최소이고, 같은 비용이면 그중 가장 작은 k 다',
     'm = R × H // P 로 두면 답은 큰 순 정렬의 m 번째 값(0 부터, 없으면 0)이다. 정렬 O(L log L)',
     '예약이 온디맨드보다 쌀수록(R 이 작을수록) m 이 작아져 더 많이 산다. 사용량 분포의 "위에서 m 번째 시간"을 보면 된다는 점에서 백분위와 같은 계산이다'])

lab(MINW, '대기 시간 목표를 지키는 최소 작업자 수',
    '`min_workers.py` 의 입력은 첫 줄이 허용 대기 시간 `W`(초)이고, 그 뒤 줄마다 작업 `이름 도착 처리시간`(정수, 처리시간 1 이상)입니다.\n\n'
    '작업은 한 줄로 서서 **도착순**(같으면 입력에 먼저 나온 것)으로 작업자에게 갑니다. '
    '차례가 된 작업은 **가장 먼저 비는 작업자**에게 가서 `max(도착, 그 작업자가 비는 시각)` 에 시작하고, 대기는 `시작 - 도착` 입니다. '
    '작업자는 모두 같고 시각 0 부터 비어 있습니다.\n\n'
    '모든 작업의 대기가 W 이하가 되는 **가장 적은 작업자 수**와 그때의 가장 긴 대기를 `작업자수 최대대기` 로 출력하세요. '
    '작업이 없으면 `0 0` 입니다.\n\n'
    '예시 입력의 답은 `4 3` 입니다(3 명이면 lint 가 10초까지 7초를 기다리고, 4 명이면 가장 긴 대기는 lint 의 3초).',
    '작업자가 늘어도 어떤 작업도 더 늦게 시작하지 않으므로, "k 명이면 되는가"는 k 가 커지면 계속 참입니다. '
    '그래서 답을 절반씩 줄여 찾을 수 있습니다. '
    'k 가 정해지면 작업자마다 비는 시각을 최소 힙에 두고 도착순으로 한 번 흉내 냅니다(맨 위가 가장 먼저 비는 작업자). 대기가 W 를 넘으면 바로 멈춰도 됩니다. '
    'k 를 1 부터 하나씩 늘리거나, 작업마다 작업자 목록 전체에서 가장 먼저 비는 사람을 찾으면 답이 수천 명인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys, heapq

lines = [x.split() for x in sys.stdin.read().split('\n') if x.strip()]
if len(lines) < 2:
    print(0, 0)
    sys.exit()
w = int(lines[0][0])
jobs = [(int(p[1]), int(p[2])) for p in lines[1:]]
order = sorted(range(len(jobs)), key=lambda i: (jobs[i][0], i))  # 도착순, 같으면 입력순
jobs = [jobs[i] for i in order]

def worst_wait(k):
    free = [0] * k  # 작업자마다 비는 시각 (힙)
    worst = 0
    for a, d in jobs:
        start = max(a, free[0])
        worst = max(worst, start - a)
        if worst > w:
            return worst  # 이미 넘었으면 끝까지 볼 필요 없다
        heapq.heapreplace(free, start + d)
    return worst

lo, hi = 1, len(jobs)  # 작업 수만큼 있으면 아무도 기다리지 않는다
while lo < hi:
    mid = (lo + hi) // 2
    if worst_wait(mid) <= w:
        hi = mid
    else:
        lo = mid + 1
print(lo, worst_wait(lo))
''',
    ['흉내 한 번 O(N log k), 이진 탐색 O(log N) 번. 대기가 W 를 넘는 순간 그 k 는 탈락이라 끝까지 볼 필요가 없다',
     '평소 부하는 몇 명이면 되지만 끝 무렵 몰림 때문에 답이 커진다. 몰리는 작업만 따로 큐로 빼거나 자동 증설을 둘 근거가 된다',
     '이진 탐색이 맞으려면 판정이 한 방향(k 가 크면 늘 참)이어야 한다. 도착순으로 가장 먼저 비는 작업자에게 넣는 규칙은 작업자를 늘려도 시작 시각이 늦어지지 않는다'])

lab(GPU, 'GPU 노드 K 대로 받을 수 있는 최대 예약 수',
    '`gpu_booking.py` 의 입력은 첫 줄이 GPU 노드 수 `K`(1 이상)이고, 그 뒤 줄마다 학습 예약 `이름 시작 끝`(정수, 시작 < 끝)입니다. '
    '예약은 `[시작, 끝)` 동안 노드 하나를 통째로 쓰므로, 끝난 노드는 같은 시각에 시작하는 예약이 바로 쓸 수 있습니다.\n\n'
    '예약 중 일부를 골라 받을 때, 받은 예약끼리 노드 K 대에 나눠 들어가야(어느 순간에도 받은 예약이 K 개 이하) 합니다. '
    '**받을 수 있는 예약의 최대 수**를 출력하세요. '
    '예약이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `5` 입니다(train-c 하나만 빼면 어느 순간에도 둘 이하. 끝나는 순으로 보며 가장 먼저 빈 노드에 넣으면 4 개뿐).',
    '끝나는 시각이 이른 예약부터 보면서 받을 수 있으면 받습니다. '
    '넣을 노드는 **시작 전에 비는 노드 중 가장 늦게 빈 노드**입니다. '
    '가장 먼저 빈 노드에 넣으면 일찍부터 비어 있던 노드를 써 버려, 일찍 시작하는 뒤 예약을 못 받습니다. '
    '노드마다 비는 시각을 정렬된 리스트로 두고 `bisect` 로 시작 시각 이하인 마지막 위치를 찾으세요. '
    '예약마다 노드 K 개를 다 훑으면 노드 3천 대·예약 10만 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys, bisect

lines = [x.split() for x in sys.stdin.read().split('\n') if x.strip()]
if len(lines) < 2:
    print(0)
    sys.exit()
k = int(lines[0][0])
reqs = sorted((int(p[2]), int(p[1])) for p in lines[1:])  # 끝나는 시각순
free = [0] * k  # 노드마다 비는 시각 (정렬 유지)
got = 0
for e, s in reqs:
    i = bisect.bisect_right(free, s)  # s 까지 비는 노드는 free[:i]
    if i:
        del free[i - 1]               # 그중 가장 늦게 빈 노드를 쓴다
        bisect.insort(free, e)
        got += 1
print(got)
''',
    ['K = 1 이면 1165 의 "끝나는 시각순으로 작업 최대로 넣기"와 같다. 노드가 여럿이면 "맞는 노드 중 가장 늦게 빈 것"을 골라야 최적이다(교환 논증)',
     '정렬 O(N log N), 예약마다 bisect O(log K) 와 리스트 삭제·삽입(K 칸 옮기기라 K 가 수천이면 빠르다)',
     '시작순으로 보며 빈 노드가 있으면 받는 방법은 일찍 시작해 오래 가는 예약 하나가 짧은 예약 여럿을 막아 틀린다'])

if __name__ == '__main__':
    preview(b)
