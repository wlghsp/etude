import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1312: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 4 — display_order 108(1194 심화·1304 와 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1312, '윈도우로 풀기 4: 길이로 적힌 두 목록 맞물리기, 오르다 내린 가장 긴 구간, 한 덩어리만 지워 정렬하기, 순서대로 일어난 공격 단계',
               '파이썬 solution 함수를 써서 구간 길이로 적힌 사용량과 단가를 맞물려 계산한 요금, 요청 수가 오르다 내린 가장 긴 연속 구간, '
               '시계가 틀어진 한 덩어리를 지워 시각순으로 되돌릴 때 지울 가장 적은 줄, 공격 단계가 순서대로 모두 나온 가장 짧은 시간 구간을 구합니다. '
               '두 위치를 앞으로만 옮기며 한 번에 훑는 연습입니다.',
               'linux', '알고리즘', 134, 108, '🪟',
               [{"title": "Python 문서: 내장 함수 min()", "url": "https://docs.python.org/3/library/functions.html#min"},
                {"title": "Python 문서: 튜플 비교와 시퀀스 비교", "url": "https://docs.python.org/3/tutorial/datastructures.html#comparing-sequences-and-other-types"}], 1312)
b.use_case = '길이로 압축된 사용량 기록, 트래픽 파도, 시계가 틀어진 로그, 순서대로 일어난 공격 흔적을 수십만 줄에서도 되돌아가지 않는 한 번의 훑기로 다룰 수 있어요.'
b.advanced = False


fn(b, 'usage_bill', '구간 길이로 적힌 사용량과 단가로 요금 내기', 'usage, price',
    r'''
GPU 사용량과 단가가 시간에 따라 바뀝니다. `usage` 와 `price` 는 둘 다 `[값, 이어지는 분]` 목록이고 0분부터 차례로 이어집니다. `[3, 10]` 은 10분 동안 값이 3 이라는 뜻입니다. 두 목록의 전체 길이(분)는 같습니다.

분마다 비용은 `그 분의 사용량 × 그 분의 단가` 입니다. **전체 비용**을 반환하세요.
''', r'''
0 ≤ `usage`, `price` 의 길이 ≤ 100,000
0 ≤ 값 ≤ 10⁶, 1 ≤ 이어지는 분 ≤ 10⁹
''',
    [([[3, 10], [0, 5], [7, 20]], [[2, 15], [5, 10], [1, 10]]),
     ([[4, 3]], [[1, 1], [2, 2]])],
    ['- 0~9분: 3 × 2 = 6 이 10분 → 60\n- 10~14분: 사용량 0\n- 15~24분: 7 × 5 = 35 가 10분 → 350\n- 25~34분: 7 × 1 = 7 이 10분 → 70\n\n모두 **480** 입니다.',
     '4 × 1 이 1분, 4 × 2 가 2분이라 4 + 16 = **20** 입니다.'],
    '분이 수백억 개일 수 있어 분마다 펼칠 수 없습니다. 두 목록에 위치를 하나씩 두고 "지금 구간에서 남은 분"도 들고 가세요. 두 구간이 함께 이어지는 분은 둘 중 짧은 쪽만큼이고, 그만큼 비용을 더한 뒤 다 쓴 쪽만 다음 구간으로 넘어가면 됩니다.',
    r'''
def solution(usage, price):
    total = 0
    j = 0
    left = price[0][1] if price else 0  # 지금 단가가 앞으로 이어지는 분
    for amount, minutes in usage:
        while minutes:
            step = min(minutes, left)   # 사용량과 단가가 함께 이어지는 동안
            total += amount * price[j][0] * step
            minutes -= step
            left -= step
            if left == 0 and j + 1 < len(price):
                j += 1
                left = price[j][1]
    return total
''', r'''
두 목록의 경계를 모두 모으면 값이 같은 조각이 나온다. 조각 하나마다 짧은 쪽만큼 쓰고 다 쓴 쪽만 다음으로 넘어가 O(N + M)
분이 수백억 개라도 조각은 N + M 개 이하. 가장 비싼 분은 조각의 첫 분이고, '더 클 때만' 고쳐 처음 나온 분이 남는다
''',
    gen=r'''
def parse(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls:
        return [], []
    k = ls.index(['---'])
    return [(int(a), int(b)) for a, b in ls[:k]], [(int(a), int(b)) for a, b in ls[k + 1:]]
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
''',
    read='(lambda A, _, B: ([I(p) for p in map(str.split, A.split("\\n")) if p], [I(p) for p in map(str.split, B.split("\\n")) if p]))(*s.partition("---"))', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'traffic_wave', '요청 수가 오르다 내린 가장 긴 파도', 'requests',
    r'''
분마다 받은 요청 수가 `requests` 에 차례로 들어 있습니다. 연속한 구간에서 요청 수가 한 번 이상 **매번 늘다가**, 이어서 한 번 이상 **매번 줄면** 파도라고 합니다. 이웃한 두 값이 같으면 파도가 끊깁니다.

가장 긴 파도의 길이(값의 개수)를 반환하세요. 파도가 없으면 0 입니다.
''', r'''
0 ≤ `requests` 의 길이 ≤ 210,000
0 ≤ 요청 수
''',
    [([5, 8, 12, 9, 9, 3, 6, 10, 7, 4, 2, 6],),
     ([1, 2, 3],)],
    ['- 5, 8, 12, 9 → 길이 4. 다음도 9 라 끊김\n- 3, 6, 10, 7, 4, 2 → 길이 6\n\n답은 **6** 입니다.',
     '늘기만 하고 줄지 않아 **0** 입니다.'],
    '이웃한 두 값을 차례로 보며 "지금 이어지는 오르막 칸 수"와 "내리막 칸 수"를 들고 가세요. 내려오다가 다시 오르면 새 파도가 시작됩니다. 시작 위치마다 오르내림을 새로 걸으면 긴 파도에서 시간이 모자랍니다.',
    r'''
def solution(requests):
    best = up = down = 0                # 지금 이어지는 오르막과 내리막의 칸 수
    for a, b in zip(requests, requests[1:]):
        if b > a:
            up = up + 1 if down == 0 else 1     # 내려오다 다시 오르면 새 파도
            down = 0
        elif b < a and up:
            down += 1
            best = max(best, up + down + 1)
        else:                           # 같거나, 오른 적 없이 내려간다
            up = down = 0
    return best
''', r'''
시작은 늘 앞으로만 가고, 한 번 지나간 칸은 많아야 두 번(골짜기) 본다. O(N)
시작마다 오르내림을 새로 걸으면 긴 파도 안의 칸마다 파도 끝까지 걸어 O(N²)
''',
    gen=r'''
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
''',
    read='(I(t[1::2]),)', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x):
    y = _s(''.join(f'{i} {v}\n' for i, v in enumerate(x.split()[1::2]))).split()
    return '0' if y == ['NONE'] else str(int(y[1]) - int(y[0]) + 1)
''')

fn(b, 'skew_cut', '시계가 튄 로그 한 덩어리를 지워 시각순으로', 'times',
    r'''
서버의 시계가 잠깐 튀어, 원래 시각순(같거나 커짐)이어야 할 로그 시각 `times` 에 엉뚱한 값이 섞였습니다.

**연속된 한 덩어리**를 지워 남은 시각이 시각순이 되게 하려고 합니다. 지워야 하는 **가장 적은 개수**를 반환하세요. 이미 시각순이면 0 입니다.
''', r'''
0 ≤ `times` 의 길이 ≤ 200,000
''',
    [([100, 102, 105, 108, 950, 960, 30, 106, 107, 110],),
     ([3, 2, 1],)],
    ['108, 950, 960, 30 을 지우면 100, 102, 105, 106, 107, 110 이 남습니다. 답은 **4** 입니다. 950 부터 셋만 지우면 108 뒤에 106 이 와서 안 됩니다.',
     '어느 하나만 남겨야 합니다. 앞이나 뒤의 **2** 개를 지웁니다.'],
    '남는 것은 "처음부터 시각순인 앞부분"과 "끝까지 시각순인 뒷부분"을 이은 것입니다. 앞에서 남길 마지막 위치 i 를 하나씩 늘리며, 뒤에서 이어 붙일 첫 위치 j 를 찾으세요. i 의 시각이 커지기만 하니 j 도 **되돌아가지 않고** 앞으로만 갑니다. 앞이나 뒤를 통째로 지우는 경우도 빼먹지 마세요.',
    r'''
def solution(times):
    n = len(times)
    tail = n - 1                        # tail 부터 끝까지는 시각순이다
    while tail > 0 and times[tail - 1] <= times[tail]:
        tail -= 1
    if tail <= 0:
        return 0
    best = tail                         # 앞을 모두 지우는 경우
    j = tail
    for i in range(n):                  # 앞의 0..i 를 남긴다
        if i and times[i - 1] > times[i]:
            break
        while j < n and times[j] < times[i]:
            j += 1                      # i 뒤에 이을 수 있는 첫 위치
        best = min(best, j - i - 1)
    return best
''', r'''
남는 줄은 '정렬된 앞부분의 머리' + '정렬된 뒷부분의 꼬리'다. 앞에서 남길 끝 i 가 커지면 ts[i] 도 커져서
이어 붙일 뒤쪽 시작 j 는 되돌아가지 않는다. i 와 j 가 각각 한 번씩만 지나가 O(N)
지울 줄 수가 같으면 i 가 작은 쪽(앞을 모두 지우기 → i = 0 → …)부터 보며 '더 작을 때만' 고쳐 가장 앞 덩어리가 남는다
''',
    gen=r'''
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
''',
    read='([int(p[0]) for p in map(str.split, L) if p],)', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'attack_chain', '공격 단계가 순서대로 나온 가장 짧은 시간', 'steps, logs',
    r'''
침입이 진행되는 단계 이름이 `steps` 에 순서대로 들어 있습니다(같은 이름이 여러 번 나올 수 있음). `logs` 는 한 서버의 보안 로그 `[시각(초), 이벤트]` 이고 시각순입니다.

로그에서 단계들이 **순서대로** 나오면(사이에 다른 이벤트가 끼어도 됩니다) 침입으로 봅니다. 로그 하나는 한 단계에만 씁니다. 첫 단계부터 마지막 단계까지 걸린 **가장 짧은 시간(초)** 을 반환하세요. 침입이 없으면 `-1` 입니다.
''', r'''
1 ≤ `steps` 의 길이 ≤ 20
0 ≤ `logs` 의 길이 ≤ 200,000
''',
    [(['scan', 'fail', 'ok'], [[100, 'scan'], [103, 'fail'], [110, 'scan'], [112, 'fail'], [113, 'ping'], [115, 'ok'], [130, 'ok']]),
     (['a', 'a'], [[1, 'a'], [2, 'b']])],
    ['- 100 의 scan 에서 시작하면 103, 115 로 15초\n- 110 의 scan 에서 시작하면 112, 115 로 5초\n\n답은 **5** 입니다.',
     'a 가 두 번 필요한데 하나뿐이라 **-1** 입니다.'],
    '마지막 단계가 나온 줄에서 끝나는 구간 중 가장 짧은 것은 **시작이 가장 늦은** 것입니다. 단계 k 마다 "단계 0..k 를 순서대로 맞춘 가장 늦은 시작 시각" 하나만 들고 다니세요. 단계 k 이벤트가 나오면 그 값은 단계 k−1 의 값을 이어받고, 첫 단계 이벤트가 나오면 지금 시각으로 새로 시작합니다. 같은 이름의 단계가 여럿이면 뒤 단계부터 고쳐야 한 줄이 두 번 쓰이지 않습니다. 시작 후보마다 앞으로 걸으며 맞추면 마지막 단계가 드물 때 시간이 모자랍니다.',
    r'''
def solution(steps, logs):
    where = {}                          # 이벤트 -> 그 이름인 단계 번호들(뒤 단계부터)
    for k in reversed(range(len(steps))):
        where.setdefault(steps[k], []).append(k)
    start = [None] * len(steps)         # start[k]: 단계 0..k 를 맞춘 가장 늦은 시작 시각
    best = -1
    for t, event in logs:
        for k in where.get(event, []):  # 뒤 단계부터 고쳐야 로그 하나를 두 번 쓰지 않는다
            start[k] = t if k == 0 else start[k - 1]
        if event == steps[-1] and start[-1] is not None:
            took = t - start[-1]
            best = took if best == -1 else min(best, took)
    return best
''', r'''
마지막 단계가 나온 줄에서 끝나는 구간 중 가장 짧은 것은 시작이 가장 늦은 것이다. 단계마다 그 값 하나만 들고 다니면
줄 하나에 그 이벤트인 단계만 고쳐 O(N × 같은 이름 단계 수)
시작 후보마다 앞으로 걸으며 단계를 맞추면 마지막 단계가 드물 때 시작마다 멀리 걸어 O(N²) 에 가깝다
''',
    gen=r'''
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
''',
    read='(lambda P: (P[0], [[int(p[0]), p[1]] for p in P[1:]]) if P else None)([x.split() for x in L if x.strip()])', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x):
    y = _s(x).split()
    return '-1' if y == ['NONE'] else str(int(y[1]) - int(y[0]))
''')

if __name__ == '__main__':
    preview(b)
