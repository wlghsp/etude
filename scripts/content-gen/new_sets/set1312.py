import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1312: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 4 — display_order 108(1194 심화·1304 와 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(1166 과 같음).
# 겹침 대조: 같은 단원 1158(가장 몰린 5분·오류 K 번 이하 최장, 퀴즈), 1159(고정 창 합 최대·처리율 제한·모든 노드 덮는 최단 구간·차이 D 이하 쌍),
#   1172(이동 평균 경보·두 목록 예산 쌍 수·합 B 이하 구간 수·합 S 이상 최단), 1178(K 명 이하 최장·두 로그 시각 짝짓기·자정 넘는 창),
#   1186(오류율 경보·대역 차집합·흔들림 D 이하 최장·두 개씩 싣기), 1194(계정별 무차별 로그인·가장 많은 값 뺀 나머지 K 이하·겹치지 않는 두 창),
#   1304(정렬 뒤 올려 맞추는 비용 창·종류별 개수가 맞는 고정 창·정확히 K 종류 = 이하 K − 이하 K−1, 퀴즈: 음수 전제·while/if·읽기/쓰기 포인터·세 값 합).
#   다른 단원: 1169 longest_unique·sum_k_periods(해시), 1170 account_diff(정렬된 두 명단 병합 대조), 1155 merge_logs(시각순 병합), 1171 tier_bill(누진 요금, 이진 탐색),
#   1303 no_rollback(가장 긴 증가 부분열, 연속 아님), 1302 cache_spot(가중 중앙값 위치), 1300~1307 의 나머지 실습, 같은 묶음 1308(mem_rise·split_nodes·cron_pileup·slot_shuffle)·1314(그래프).
#   여기서는
#   - usage_bill(쉬움): 길이로 적힌 두 구간 목록을 '남은 길이' 두 개로 맞물려 훑기(짧은 쪽만큼 소비, 다 쓴 쪽 포인터만 전진). 1분씩 펼치면 메모리·시간이 모자란다.
#     1170 account_diff·1155 merge_logs 는 값이 같은지 비교하며 병합, 1171 tier_bill 은 사용량마다 요금 구간을 이진 탐색. 길이를 나눠 쓰는 병합은 처음이다.
#   - traffic_wave: 오르다 내린 가장 긴 연속 구간. 시작 포인터를 끝(골짜기)으로 바로 옮겨 되돌아가지 않기, 골짜기는 다음 파도의 시작이 될 수 있다. 시작마다 다시 걷는 풀이는 막는다.
#     1186 stable_span(최대−최소 D 이하, 단조 덱)·1158(조건 넘으면 당기기)과 달리 조건이 '모양'이라 창을 당기지 않고 건너뛴다.
#   - skew_cut: 연속된 한 덩어리를 지워 나머지가 정렬되게 하기. 앞쪽 정렬된 부분의 끝 i 와 뒤쪽 정렬된 부분의 시작 j 를 함께 오른쪽으로 옮긴다(j 는 되돌아가지 않음).
#     1303 no_rollback 은 아무 줄이나 빼는 부분열, 여기는 한 덩어리만 지운다.
#   - attack_chain: 단계들이 순서대로(부분열로) 나온 가장 짧은 시간 구간. 단계마다 '그 단계까지 맞춘 가장 늦은 시작'을 들고 다닌다.
#     1159 shortest_cover 는 순서 없는 종류 모두 덮기(개수 창), 1304 deploy_bundle 은 고정 길이 창의 개수 맞추기. 순서가 있는 부분열 창은 처음이다.
# 손으로 쓴 숨은 입력은 cases() 의 assert 로 형식·조건을 검사한다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.


def sol(name, code, notes):
    return (f"cat > /root/algo/{name}.py <<'EOF'\n{code.strip()}\nEOF\n"
            f"python3 /root/algo/{name}.py < /root/algo/{name}_example.txt\n\n" + notes)


# 실측: (사용량·단가 구간 10만 개씩, 분 5×10¹⁰): 바른 풀이 0.41초, 사용량 구간마다 단가 목록을 처음부터 훑는 풀이 timeout 30.
#   분마다 펼치는 풀이는 메모리부터 모자란다. 단가 구간 시작을 누적 합으로 두고 이진 탐색하는 풀이는 O(N log M) 이라 통과(효율적이면 인정)
BILL = Lab('usage_bill', r'''
import random
def parse(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls:
        return [], []
    k = ls.index(['---'])
    return [(int(a), int(b)) for a, b in ls[:k]], [(int(a), int(b)) for a, b in ls[k + 1:]]
def solve(inp):
    us, ps = parse(inp)
    if not us:
        return '0 0 0'
    i = j = 0
    ru, rp = us[0][1], ps[0][1]
    t = tot = 0
    best, at = -1, 0
    while i < len(us):
        step = min(ru, rp)
        c = us[i][0] * ps[j][0]
        tot += c * step
        if c > best:
            best, at = c, t
        t += step
        ru -= step
        rp -= step
        if ru == 0:
            i += 1
            ru = us[i][1] if i < len(us) else 0
        if rp == 0:
            j += 1
            rp = ps[j][1] if j < len(ps) else 0
    return f'{tot} {best} {at}'
def ok(c):
    ls = [l.split() for l in c.split('\n') if l.strip()]
    if ls:
        assert ls.count(['---']) == 1
        us, ps = parse(c)
        assert all(len(l) == 2 for l in ls if l != ['---'])
        assert all(0 <= v <= 10 ** 6 and 1 <= n <= 10 ** 9 for v, n in us + ps)
        assert sum(n for _, n in us) == sum(n for _, n in ps)
    return c
def runs(r, total, k, hi):
    cuts = sorted(r.sample(range(1, total), k - 1)) if k > 1 else []
    b = [0] + cuts + [total]
    return [(r.randint(0, hi), b[x + 1] - b[x]) for x in range(k)]
def gen(r, total, ku, kp, hu, hp):
    us, ps = runs(r, total, ku, hu), runs(r, total, kp, hp)
    return ''.join(f'{v} {n}\n' for v, n in us) + '---\n' + ''.join(f'{v} {n}\n' for v, n in ps)
def cases():
    r = random.Random(13121)
    cs = ['', '---\n', '4 7\n---\n3 7\n', '0 5\n---\n9 5\n', '2 3\n5 3\n---\n5 3\n2 3\n',
          '1 1\n1 1\n1 1\n---\n2 3\n', '6 1000000000\n---\n1000000 400000000\n1000000 600000000\n',
          '3 4\n2 2\n---\n2 1\n3 5\n', '0 2\n0 3\n---\n0 5\n', '5 2\n1 6\n2 2\n---\n1 3\n5 2\n1 3\n2 2\n']
    cs += [gen(r, 30, 5, 7, 4, 4), gen(r, 200, 20, 3, 9, 9), gen(r, 10 ** 6, 3000, 2000, 50, 50), gen(r, 5000, 4999, 2, 1000, 1000)]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13122)
    return gen(r, 5 * 10 ** 10, 100000, 100000, 10 ** 6, 10 ** 6)
''', '3 10\n0 5\n7 20\n---\n2 15\n5 10\n1 10\n', big_limit=3)

BILL_SOL = sol('usage_bill', r'''
import sys

lines = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
if not lines:
    print(0, 0, 0)
    sys.exit()
mid = lines.index(['---'])
usage = [(int(v), int(n)) for v, n in lines[:mid]]
price = [(int(v), int(n)) for v, n in lines[mid + 1:]]
if not usage:
    print(0, 0, 0)
    sys.exit()

i = j = 0
left_u, left_p = usage[0][1], price[0][1]   # 지금 구간에서 아직 안 쓴 분
minute = total = 0
top, top_at = -1, 0
while i < len(usage):
    step = min(left_u, left_p)               # 두 구간이 함께 이어지는 분
    cost = usage[i][0] * price[j][0]
    total += cost * step
    if cost > top:
        top, top_at = cost, minute
    minute += step
    left_u -= step
    left_p -= step
    if left_u == 0:
        i += 1
        if i < len(usage):
            left_u = usage[i][1]
    if left_p == 0:
        j += 1
        if j < len(price):
            left_p = price[j][1]
print(total, top, top_at)
''', "# 두 목록의 경계를 모두 모으면 값이 같은 조각이 나온다. 조각 하나마다 짧은 쪽만큼 쓰고 다 쓴 쪽만 다음으로 넘어가 O(N + M)\n"
     "# 분이 수백억 개라도 조각은 N + M 개 이하. 가장 비싼 분은 조각의 첫 분이고, '더 클 때만' 고쳐 처음 나온 분이 남는다")

# 실측: (20만 줄, 가장 긴 파도 175001줄이 앞뒤 잡음 사이에 있음): 바른 풀이 0.30초, 시작마다 오르내림을 새로 걷는 풀이 timeout 30.
#   꼭대기마다 양옆으로 넓히는 풀이는 O(N) 이라 통과(효율적이면 인정)
WAVE = Lab('traffic_wave', r'''
import random
def solve(inp):
    rows = [l.split() for l in inp.split('\n') if l.strip()]
    t = [int(a) for a, _ in rows]
    x = [int(b) for _, b in rows]
    n = len(x)
    best = None
    s = 0
    while s < n:
        e = s
        while e + 1 < n and x[e] < x[e + 1]:
            e += 1
        if e == s:
            s += 1
            continue
        peak = e
        while e + 1 < n and x[e] > x[e + 1]:
            e += 1
        if e > peak and (best is None or e - s > best[1] - best[0]):
            best = (s, e)
        s = e if e > peak else peak
    return f'{t[best[0]]} {t[best[1]]}' if best else 'NONE'
def ok(c):
    rows = [l.split() for l in c.split('\n') if l.strip()]
    assert all(len(r) == 2 for r in rows)
    t = [int(a) for a, _ in rows]
    assert all(a < b for a, b in zip(t, t[1:])) and all(0 <= int(b) <= 10 ** 9 for _, b in rows)
    return c
def fmt(xs, t0=0):
    return ''.join(f'{t0 + i} {v}\n' for i, v in enumerate(xs))
def noise(r, n, hi):
    return [r.randint(0, hi) for _ in range(n)]
def cases():
    r = random.Random(13123)
    cs = ['', fmt([5]), fmt([1, 2]), fmt([1, 3, 2]), fmt([3, 2, 1, 2, 3]), fmt([1, 2, 3, 4]), fmt([4, 3, 2, 1]),
          fmt([1, 2, 2, 1]), fmt([1, 3, 1, 3, 1]), fmt([1, 5, 2, 9, 1, 0]), fmt([2, 4, 2, 4, 2, 9, 0], 100),
          fmt([1, 2, 3, 2, 1, 2, 1, 2, 3, 2, 1]), fmt([7, 7, 7]), fmt([0, 9, 8, 7, 7, 6, 5])]
    cs += [fmt(noise(r, 40, 5)), fmt(noise(r, 300, 3), 1000), fmt(noise(r, 3000, 10 ** 9)), fmt(noise(r, 3000, 2))]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13124)
    up = sorted(r.sample(range(1, 10 ** 9), 90000))
    down = sorted(r.sample(range(1, 10 ** 9), 85000), reverse=True)
    xs = noise(r, 9000, 10 ** 6) + up + [10 ** 9] + down + noise(r, 16000, 10 ** 6)
    return fmt(xs, 1700000000)
''', '0 5\n1 8\n2 12\n3 9\n4 9\n5 3\n6 6\n7 10\n8 7\n9 4\n10 2\n11 6\n', big_limit=3)

WAVE_SOL = sol('traffic_wave', r'''
import sys

rows = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
times = [int(a) for a, _ in rows]
reqs = [int(b) for _, b in rows]
n = len(reqs)
best = None
start = 0
while start < n:
    end = start
    while end + 1 < n and reqs[end] < reqs[end + 1]:      # 오르기
        end += 1
    if end == start:                                      # 오르지 못하면 다음 칸에서
        start += 1
        continue
    peak = end
    while end + 1 < n and reqs[end] > reqs[end + 1]:      # 내리기
        end += 1
    if end > peak:
        if best is None or end - start > best[1] - best[0]:
            best = (start, end)
        start = end            # 골짜기는 다음 파도의 시작이 될 수 있다
    else:
        start = peak           # 내리지 못했다(평평하거나 끝). 꼭대기 뒤부터 다시
print(f'{times[best[0]]} {times[best[1]]}' if best else 'NONE')
''', "# 시작은 늘 앞으로만 가고, 한 번 지나간 칸은 많아야 두 번(골짜기) 본다. O(N)\n"
     "# 시작마다 오르내림을 새로 걸으면 긴 파도 안의 칸마다 파도 끝까지 걸어 O(N²)")

# 실측: (20만 줄, 답 43142줄): 바른 풀이 0.14초, 앞쪽 끝 i 마다 뒤쪽 시작부터 j 를 다시 찾는 풀이 timeout 30.
#   뒤쪽에서 이진 탐색하는 풀이는 0.15초로 통과(효율적이면 인정)
CUT = Lab('skew_cut', r'''
import random
def solve(inp):
    a = [int(l.split()[0]) for l in inp.split('\n') if l.strip()]
    n = len(a)
    L = 0
    while L + 1 < n and a[L] <= a[L + 1]:
        L += 1
    if L >= n - 1:
        return '0'
    R = n - 1
    while a[R - 1] <= a[R]:
        R -= 1
    best = (R, 0, R - 1)
    j = R
    for i in range(L + 1):
        while j < n and a[j] < a[i]:
            j += 1
        if j - i - 1 < best[0]:
            best = (j - i - 1, i + 1, j - 1)
    return f'{best[0]} {best[1] + 1} {best[2] + 1}'
def ok(c):
    rows = [l.split() for l in c.split('\n') if l.strip()]
    assert all(len(r) == 2 and 0 <= int(r[0]) <= 2 * 10 ** 9 for r in rows)
    return c
def fmt(ts):
    return ''.join(f'{t} m{i}\n' for i, t in enumerate(ts))
def gen(r, pre, mid, suf, lo, hi):
    a = sorted(r.randint(lo, hi) for _ in range(pre))
    b = [r.randint(0, 2 * hi) for _ in range(mid)]
    c = sorted(r.randint(lo, hi) for _ in range(suf))
    return fmt(a + b + c)
def cases():
    r = random.Random(13125)
    cs = ['', fmt([5]), fmt([3, 3]), fmt([4, 2]), fmt([1, 2, 3]), fmt([3, 2, 1]), fmt([1, 9, 2, 3]),
          fmt([1, 2, 10, 3, 4]), fmt([5, 6, 1, 2, 7]), fmt([2, 2, 1, 2, 2]), fmt([1, 2, 3, 0, 4, 5, 6]),
          fmt([10, 20, 30, 5, 6, 7, 8, 40]), fmt([7, 8, 9, 1, 2, 3])]
    cs += [gen(r, 6, 2, 6, 0, 20), gen(r, 30, 5, 30, 0, 100), gen(r, 1000, 50, 1500, 0, 10 ** 6),
           fmt([r.randint(0, 5) for _ in range(40)]), fmt([r.randint(0, 10 ** 9) for _ in range(2000)])]
    return [ok(c) for c in cs]
def big():
    r = random.Random(13126)
    base = 1700000000
    a = sorted(r.randint(base, base + 10 ** 6) for _ in range(100000))
    b = [r.randint(base - 10 ** 6, base + 3 * 10 ** 6) for _ in range(3000)]
    c = sorted(r.randint(base + 3 * 10 ** 5, base + 2 * 10 ** 6) for _ in range(97000))
    return fmt(a + b + c)
''', '100 api\n102 api\n105 db\n108 api\n950 cache\n960 cache\n30 cache\n106 db\n107 api\n110 api\n115 db\n', big_limit=3)

CUT_SOL = sol('skew_cut', r'''
import sys

ts = [int(l.split()[0]) for l in sys.stdin.read().split('\n') if l.strip()]
n = len(ts)
head = 0                                   # ts[0..head] 는 정렬돼 있다
while head + 1 < n and ts[head] <= ts[head + 1]:
    head += 1
if head >= n - 1:
    print(0)
    sys.exit()
tail = n - 1                               # ts[tail..] 는 정렬돼 있다
while ts[tail - 1] <= ts[tail]:
    tail -= 1

best = (tail, 0, tail - 1)                 # 앞을 모두 지우기
j = tail
for i in range(head + 1):                  # 앞쪽 ts[0..i] 를 남긴다
    while j < n and ts[j] < ts[i]:         # 뒤쪽에서 ts[i] 이상인 첫 줄
        j += 1
    if j - i - 1 < best[0]:                # j == n 이면 뒤를 모두 지우기
        best = (j - i - 1, i + 1, j - 1)
print(best[0], best[1] + 1, best[2] + 1)
''', "# 남는 줄은 '정렬된 앞부분의 머리' + '정렬된 뒷부분의 꼬리'다. 앞에서 남길 끝 i 가 커지면 ts[i] 도 커져서\n"
     "# 이어 붙일 뒤쪽 시작 j 는 되돌아가지 않는다. i 와 j 가 각각 한 번씩만 지나가 O(N)\n"
     "# 지울 줄 수가 같으면 i 가 작은 쪽(앞을 모두 지우기 → i = 0 → …)부터 보며 '더 작을 때만' 고쳐 가장 앞 덩어리가 남는다")

# 실측: (20만 줄, 마지막 단계 이벤트는 약 30번): 바른 풀이 0.29초, 첫 단계마다 앞으로 걸어 단계를 맞추는 풀이 timeout 30.
#   앞으로 걸어 끝을 찾고 뒤로 걸어 시작을 좁힌 뒤 그 다음 줄부터 다시 찾는 투 포인터 풀이는 0.38초로 통과(인정)
CHAIN = Lab('attack_chain', r'''
import random
def solve(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls:
        return 'NONE'
    steps = ls[0]
    m = len(steps)
    where = {}
    for k in range(m - 1, -1, -1):
        where.setdefault(steps[k], []).append(k)
    start = [None] * m
    best = None
    for t, e in ((int(a), b) for a, b in ls[1:]):
        for k in where.get(e, ()):
            if k == 0:
                start[0] = t
            elif start[k - 1] is not None:
                start[k] = start[k - 1]
            if k == m - 1 and start[k] is not None:
                cand = (t - start[k], start[k])
                if best is None or cand < best:
                    best = cand
    return f'{best[1]} {best[1] + best[0]}' if best else 'NONE'
def ok(c):
    ls = [l.split() for l in c.split('\n') if l.strip()]
    if ls:
        assert 1 <= len(ls[0]) <= 20
        assert all(len(r) == 2 for r in ls[1:])
        ts = [int(r[0]) for r in ls[1:]]
        assert ts == sorted(ts)
    return c
def gen(r, n, steps, pool, wts, gaps=(0, 1, 1, 2, 3)):
    t, out = 1700000000, [' '.join(steps)]
    for _ in range(n):
        t += r.choice(gaps)
        out.append(f'{t} {r.choices(pool, wts)[0]}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(13127)
    cs = ['', 'scan\n', 'scan\n5 scan\n', 'scan ok\n5 ok\n6 scan\n', 'a b\n1 a\n2 a\n9 b\n', 'a a\n1 a\n4 a\n5 a\n',
          'a b a\n1 a\n2 b\n3 a\n5 b\n6 a\n', 'x y z\n1 x\n2 y\n2 z\n2 x\n2 y\n2 z\n', 'a b\n1 a\n3 b\n10 a\n12 b\n',
          'a b c\n1 a\n2 c\n3 b\n4 a\n9 c\n', 'p q\n1 q\n2 q\n3 p\n']
    pool = ['scan', 'login_fail', 'login_ok', 'sudo', 'curl', 'cron', 'ssh']
    cs.append(gen(r, 60, ['login_fail', 'login_ok', 'sudo'], pool, [3, 5, 2, 1, 1, 3, 3]))
    cs.append(gen(r, 200, ['a', 'b', 'a', 'c'], ['a', 'b', 'c', 'd'], [5, 3, 1, 4]))
    cs.append(gen(r, 3000, ['s0', 's1', 's2', 's3', 's4'], [f's{i}' for i in range(12)], [8, 5, 4, 3, 1] + [6] * 7))
    cs.append(gen(r, 3000, ['s0', 's0', 's1', 's0'], ['s0', 's1', 's2'], [2, 1, 6]))
    return [ok(c) for c in cs]
def big():
    r = random.Random(13128)
    steps = ['login_fail', 'login_ok', 'sudo', 'curl', 'chmod', 'exfil']
    pool = steps + [f'ev{i}' for i in range(30)]
    wts = [3000, 300, 200, 200, 200, 1] + [100] * 30
    return gen(r, 200000, steps, pool, wts)
''', 'scan login_fail login_ok sudo\n100 scan\n103 login_fail\n104 scan\n110 login_fail\n111 login_ok\n115 scan\n120 login_fail\n121 login_ok\n'
     '125 sudo\n130 scan\n131 login_fail\n132 login_ok\n133 login_ok\n140 sudo\n', big_limit=3)

CHAIN_SOL = sol('attack_chain', r'''
import sys

lines = [l.split() for l in sys.stdin.read().split('\n') if l.strip()]
if not lines:
    print('NONE')
    sys.exit()
steps = lines[0]
m = len(steps)
pos = {}                      # 이벤트 이름 → 그 이름인 단계 번호들(큰 것부터)
for k in range(m - 1, -1, -1):
    pos.setdefault(steps[k], []).append(k)

latest = [None] * m           # latest[k]: 단계 0..k 를 순서대로 맞춘 구간 중 가장 늦은 시작 시각
best = None
for t, event in ((int(a), b) for a, b in lines[1:]):
    for k in pos.get(event, []):   # 큰 단계부터 고쳐야 한 줄이 두 단계에 쓰이지 않는다
        if k == 0:
            latest[0] = t
        elif latest[k - 1] is not None:
            latest[k] = latest[k - 1]
        if k == m - 1 and latest[k] is not None:
            cand = (t - latest[k], latest[k])
            if best is None or cand < best:
                best = cand
print(f'{best[1]} {best[1] + best[0]}' if best else 'NONE')
''', "# 마지막 단계가 나온 줄에서 끝나는 구간 중 가장 짧은 것은 시작이 가장 늦은 것이다. 단계마다 그 값 하나만 들고 다니면\n"
     "# 줄 하나에 그 이벤트인 단계만 고쳐 O(N × 같은 이름 단계 수)\n"
     "# 시작 후보마다 앞으로 걸으며 단계를 맞추면 마지막 단계가 드물 때 시작마다 멀리 걸어 O(N²) 에 가깝다")

b = SetBuilder(1312, '윈도우로 풀기 4: 길이로 적힌 두 목록 맞물리기, 오르다 내린 가장 긴 구간, 한 덩어리만 지워 정렬하기, 순서대로 일어난 공격 단계',
               '편집기에 파이썬 코드를 써서 구간 길이로 적힌 사용량과 단가를 맞물려 계산한 요금, 요청 수가 오르다 내린 가장 긴 연속 구간, '
               '시계가 틀어진 한 덩어리를 지워 시각순으로 되돌릴 때 지울 가장 적은 줄, 공격 단계가 순서대로 모두 나온 가장 짧은 시간 구간을 구합니다. '
               '두 위치를 앞으로만 옮기며 한 번에 훑는 연습입니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 134, 108, '🪟',
               [{"title": "Python 문서: 내장 함수 min()", "url": "https://docs.python.org/3/library/functions.html#min"},
                {"title": "Python 문서: 튜플 비교와 시퀀스 비교", "url": "https://docs.python.org/3/tutorial/datastructures.html#comparing-sequences-and-other-types"}], 1312)
b.use_case = '길이로 압축된 사용량 기록, 트래픽 파도, 시계가 틀어진 로그, 순서대로 일어난 공격 흔적을 수십만 줄에서도 되돌아가지 않는 한 번의 훑기로 다룰 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(BILL, '구간 길이로 적힌 사용량과 단가로 요금 내기',
    '`usage_bill.py` 의 입력은 `---` 한 줄을 사이에 둔 두 목록입니다. 위는 분당 GPU 사용량, 아래는 분당 단가이고, 둘 다 0분부터 시간순으로 이어지는 구간을 `값 분수` 로 적었습니다'
    '(값은 0 이상 10⁶ 이하, 분수는 1 이상 10⁹ 이하의 정수). 예를 들어 `3 10` 은 "10분 동안 분마다 3" 입니다. 두 목록의 분수 합은 같습니다.\n\n'
    '- 분마다 비용은 `그 분의 사용량 × 그 분의 단가` 입니다. `총비용 가장비싼분의비용 그분` 을 한 줄로 출력하세요.\n'
    '- `그분` 은 비용이 가장 비싼 분 중 **가장 이른 분**(0부터 센 분)입니다. 입력이 비어 있거나 두 목록이 모두 비어 있으면 `0 0 0` 입니다.\n\n'
    '예시 입력의 답은 `480 35 15` 입니다(0~9분은 3×2=6 이 10분, 10~14분은 0, 15~24분은 7×5=35 가 10분, 25~34분은 7×1=7 이 10분이라 60+0+350+70=480, 가장 비싼 35 는 15분부터).',
    '분이 수백억 개일 수 있어 분마다 펼칠 수 없습니다. 두 목록에 위치를 하나씩 두고 "지금 구간에서 남은 분" 도 하나씩 들고 가세요. '
    '두 구간이 함께 이어지는 분은 둘 중 짧은 쪽만큼이고, 그만큼 비용을 더한 뒤 다 쓴 쪽만 다음 구간으로 넘어가면 됩니다. 사용량 구간마다 단가 목록을 처음부터 다시 찾으면 시간이 모자랍니다.',
    BILL_SOL)

lab(WAVE, '요청 수가 오르다 내린 가장 긴 파도',
    '`traffic_wave.py` 의 입력은 줄마다 `시각 요청수` 입니다(시각은 줄마다 커지는 정수, 요청수는 0 이상 10⁹ 이하 정수).\n\n'
    '- 연속된 줄 구간이 **파도**이려면 요청 수가 한 단계 이상 **매번 늘다가**, 그다음 한 단계 이상 **매번 줄어야** 합니다. 이웃한 두 줄의 값이 같으면 늘거나 준 것이 아니라서 파도가 끊깁니다.\n'
    '- 가장 긴(줄이 가장 많은) 파도의 `시작시각 끝시각` 을 출력하세요. 길이가 같으면 **가장 앞의 파도**이고, 파도가 없으면 `NONE` 입니다.\n'
    '- 한 파도가 끝난 골짜기 줄은 다음 파도의 시작이 될 수 있습니다.\n\n'
    '예시 입력의 답은 `5 10` 입니다(0~3 의 5·8·12·9 는 네 줄, 3~4 의 9·9 는 같은 값이라 끊기고, 5~10 의 3·6·10·7·4·2 가 여섯 줄로 가장 깁니다. 끝의 2·6 은 내려가지 않아 파도가 아닙니다).',
    '시작 위치마다 오르내림을 새로 걸으면 긴 파도 안의 줄마다 파도 끝까지 다시 걸어 시간이 모자랍니다. 시작에서 끝까지 오르고 내려 본 뒤에는, 그 사이 줄에서 시작하는 더 긴 파도가 없으니 '
    '**시작을 끝(골짜기)으로 바로 옮기세요**. 오르기만 하고 내리지 못했다면 꼭대기부터 다시 봅니다.',
    WAVE_SOL)

lab(CUT, '시계가 튄 로그 한 덩어리를 지워 시각순으로',
    '`skew_cut.py` 의 입력은 줄마다 `시각 서버` 인 로그입니다(시각은 0 이상 2×10⁹ 이하 정수). 한 서버의 시계가 잠깐 튀어서, 원래는 시각순(같거나 커짐)이어야 할 로그에 시각이 엉뚱한 줄들이 섞였습니다.\n\n'
    '- **연속된 한 덩어리**의 줄을 지워 남은 줄이 시각순이 되게 합니다. 지우는 줄 수가 가장 적은 덩어리를 `지울줄수 첫줄번호 끝줄번호`(줄 번호는 1부터)로 출력하세요.\n'
    '- 지울 줄 수가 같은 덩어리가 여럿이면 **첫 줄 번호가 가장 작은** 것입니다. 이미 시각순이면(줄이 없거나 하나여도) `0` 하나만 출력합니다.\n\n'
    '예시 입력의 답은 `4 4 7` 입니다(4~7번 줄의 108·950·960·30 을 지우면 100·102·105·106·107·110·115 가 남습니다. 5~7번 세 줄만 지우면 108 뒤에 106 이 와서 안 됩니다).',
    '남는 줄은 "처음부터 정렬된 앞부분의 머리" 와 "끝까지 정렬된 뒷부분의 꼬리" 를 이은 것입니다. 먼저 두 부분의 경계를 찾고, 앞에서 남길 마지막 줄 i 를 하나씩 늘리며 '
    '뒤에서 이어 붙일 첫 줄 j(시각이 i 이상인 첫 줄)를 찾으세요. i 의 시각이 커지기만 하니 j 도 **되돌아가지 않고** 앞으로만 갑니다. i 마다 j 를 뒷부분 처음부터 다시 찾으면 시간이 모자랍니다. '
    '앞을 통째로 지우는 경우와 뒤를 통째로 지우는 경우도 빼먹지 마세요.',
    CUT_SOL)

lab(CHAIN, '공격 단계가 순서대로 나온 가장 짧은 시간',
    '`attack_chain.py` 의 입력 첫 줄은 침입 흐름의 **단계** 이벤트 이름들(공백으로 구분, 1개 이상 20개 이하, 같은 이름이 여러 번 나올 수 있음)이고, 다음 줄부터 한 호스트의 보안 로그 `시각 이벤트` 입니다(시각은 정수 초, 줄 순서대로 같거나 커짐).\n\n'
    '- 연속된 로그 구간 안에서 단계들이 **순서대로** 나오면(사이에 다른 이벤트가 끼어도 됨, 한 줄은 한 단계에만 씀) 그 구간에 침입 흐름이 있다고 봅니다.\n'
    '- 그런 구간 중 **끝 시각 − 시작 시각**이 가장 짧은 것의 `시작시각 끝시각` 을 출력하세요. 길이가 같으면 **시작 시각이 가장 이른** 것이고, 없으면 `NONE` 입니다.\n\n'
    '예시 입력의 답은 `115 125` 입니다(100 의 scan 에서 시작하면 125 까지 25초, 115 의 scan 에서 시작하면 120·121·125 로 10초, 130 에서 시작한 130~140 도 10초라 이른 115 입니다).',
    '마지막 단계가 나온 줄에서 끝나는 구간 중 가장 짧은 것은 **시작이 가장 늦은** 것입니다. 단계 k 마다 "단계 0..k 를 순서대로 맞춘 가장 늦은 시작 시각" 하나만 들고 다니세요. '
    '단계 k 이벤트가 나오면 그 값은 단계 k−1 의 값을 이어받고, 첫 단계 이벤트가 나오면 지금 시각으로 새로 시작합니다. 같은 이름의 단계가 여럿이면 뒤 단계부터 고쳐야 한 줄이 두 번 쓰이지 않습니다. '
    '시작 후보마다 앞으로 걸으며 맞추면 마지막 단계가 드물 때 시간이 모자랍니다.',
    CHAIN_SOL)

if __name__ == '__main__':
    preview(b)
