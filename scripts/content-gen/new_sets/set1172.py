import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1172: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 2 — 1159 뒤. 코드 실습만 4개(퀴즈 없음, 1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1158 은 가장 몰린 5분·오류 3번 이하 최장 구간(터미널), 1159 는 연속 K 분 합의 최대·사용자별 처리율 제한·모든 노드가 보고한 최단 구간·차이가 D 이하인 쌍(한 배열),
#   1169(단원 131)는 합이 K 인 구간·중복 없는 가장 긴 구간(해시). 여기서는 이동 평균이 임계를 넘고 내려온 시점(상태 변화 출력), 두 목록에서 합이 예산 이하인 조합 수(두 배열 양 끝 포인터),
#   합이 예산 B 이하인 연속 구간의 개수(조건을 어기는 동안 왼쪽을 당기고 끝마다 길이를 더해 세기), 합이 S 이상인 가장 짧은 연속 구간(조건을 만족하는 동안 왼쪽을 당김)을 다룬다.
#   fit_batches 는 리뷰 지적으로 range_requests(정적 누적 합 질의, 1170 range_traffic 과 같은 문제이고 단원 134 와 안 맞음)를 바꾼 것이다.
#   고른 이유: 가변 윈도우로 '개수'를 세는 것은 1158·1159·1161·1169·1178 의 최장·최단·최댓값·합이 K(해시)와 다른 셈법이고, shortest_burst 와 짝(어길 때 당김 vs 만족할 때 당김)을 이룬다.
#   시각 구간 요청 수 초과 후보는 1159 rate_limit·busiest_window 와 가까워 버렸다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.15초, 분마다 최근 K 분을 다시 더하는 풀이는 timeout 30(40초에도 안 끝남)


b = SetBuilder(1172, '윈도우로 풀기 2: 이동 평균 경보, 예산 안의 조합 수, 점검 시간 안의 연속 묶음 수, 합이 S 이상인 가장 짧은 구간',
               '파이썬 solution 함수를 써서 구간을 밀거나 양 끝에서 좁히는 문제를 더 풉니다. 최근 K 분 평균이 임계를 넘고 내려온 시점, 두 비용 목록에서 합이 예산 이하인 조합 수, '
               '점검 시간 안에 끝나는 연속 작업 묶음의 수, 전송량 합이 S 이상인 가장 짧은 연속 구간을 구합니다.',
               'linux', '알고리즘', 134, 105, '🧮',
               [{"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1172)
b.use_case = '모니터링 경보, 비용 조합, 점검 시간 배치처럼 구간과 쌍을 묻는 계산을 데이터가 수십만 개여도 한 번 훑는 시간에 낼 수 있어요.'


fn(b, 'ma_alert', '평균 CPU 경보가 켜지고 꺼진 때', 'k, limit, usage',
    r'''
1분부터 차례로 잰 CPU 사용률이 `usage` 에 들어 있습니다. k분부터 매 분, **그 분까지 최근 `k` 분의 평균**이 `limit` 보다 크면 경보가 켜지고, 아니면 꺼집니다. 처음에는 꺼져 있습니다.

경보 **상태가 바뀐 때**만 `[분, "ON"]` 또는 `[분, "OFF"]` 로 차례로 반환하세요.
''', r'''
1 ≤ `k` ≤ `usage` 의 길이 ≤ 300,000
0 ≤ 사용률 ≤ 100
''',
    [(3, 70, [50, 60, 90, 80, 70, 40, 95]),
     (2, 50, [50, 50, 50])],
    ['3분 평균이 70 보다 큰지 봅니다.\n\n- 3분: (50 + 60 + 90) ÷ 3 = 66.7 → 꺼짐 그대로\n- 4분: (60 + 90 + 80) ÷ 3 = 76.7 → 켜짐, `[4, "ON"]`\n- 5분: (90 + 80 + 70) ÷ 3 = 80 → 켜짐 그대로\n- 6분: (80 + 70 + 40) ÷ 3 = 63.3 → 꺼짐, `[6, "OFF"]`\n- 7분: (70 + 40 + 95) ÷ 3 = 68.3 → 꺼짐 그대로',
     '평균이 늘 50 입니다. 50 보다 **커야** 켜지므로 한 번도 바뀌지 않아 빈 리스트입니다.'],
    '최근 k 분의 합을 들고 다니며 한 분마다 새 값을 더하고 k 분 앞의 값을 빼세요. 평균을 나누지 않고 `합 > limit × k` 로 비교하면 소수 걱정이 없습니다. 지난 상태를 변수에 두고 다를 때만 답에 넣습니다. 분마다 최근 k 분을 다시 더하면 k 가 3만일 때 시간이 모자랍니다.',
    r'''
def solution(k, limit, usage):
    answer = []
    total, on = 0, False
    for i, x in enumerate(usage):
        total += x
        if i >= k:
            total -= usage[i - k]
        if i >= k - 1:
            now = total > limit * k     # 평균 대신 합으로 비교하면 소수가 없다
            if now != on:
                answer.append([i + 1, 'ON' if now else 'OFF'])
                on = now
    return answer
''', r'''
한 분에 더하기 하나·빼기 하나라 전체 O(N). 평균 대신 합을 limit × k 와 비교해 나눗셈을 없앴다
순간값이 아니라 평균으로 경보를 내면 잠깐 튀는 값에 경보가 켜졌다 꺼지는 일(깜빡임)이 줄어든다. 켜는 기준과 끄는 기준을 다르게 두기도 한다
''',
    gen=r'''
def gen(r, n, k, t, hi):
    return f'{n} {k} {t}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11721)
    cs = ['1 1 50\n50\n', '1 1 50\n51\n', '3 3 10\n10\n10\n10\n', '3 3 10\n10\n10\n11\n', '5 1 5\n9\n1\n9\n9\n1\n',
          '4 2 60\n90\n90\n0\n0\n', '6 2 50\n10\n90\n10\n90\n100\n100\n']
    cs += [gen(r, 30, 3, 50, 100), gen(r, 2000, 20, 50, 100), gen(r, 500, 500, 40, 100)]
    return cs
def big():
    r = random.Random(11722)
    n, k, xs, hi = 300000, 30000, [], False
    while len(xs) < n:
        lv = r.randint(80, 92) if hi else r.randint(40, 60)
        xs += [min(100, max(0, lv + r.randint(-20, 20))) for _ in range(r.randint(40000, 70000))]
        hi = not hi
    return f'{n} {k} 70\n' + ''.join(f'{x}\n' for x in xs[:n])
''',
    read='(int(t[1]), int(t[2]), I(t[3:]))', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    n, k, t = map(int, ls[0].split())
    xs = [int(x) for x in ls[1:1 + n]]
    out, on, s = [], False, 0
    for i in range(n):
        s += xs[i]
        if i >= k: s -= xs[i - k]
        if i >= k - 1:
            now = s > t * k
            if now != on:
                out.append(f'{i + 1} {"ON" if now else "OFF"}')
                on = now
    return '\n'.join(out)
''')

fn(b, 'budget_pairs', '예산 안에 드는 서버·스토리지 조합 수', 'budget, servers, disks',
    r'''
서버 요금 목록 `servers` 와 디스크 요금 목록 `disks` 에서 하나씩 고릅니다. **두 요금의 합이 `budget` 이하**인 조합이 몇 가지인지 반환하세요. 요금이 같아도 서로 다른 상품입니다.
''', r'''
0 ≤ `servers`, `disks` 의 길이 ≤ 100,000
1 ≤ 요금 ≤ 1,000,000
''',
    [(100, [70, 20, 50], [30, 60, 10, 80]),
     (10, [5, 5], [5])],
    ['서버마다 짝이 될 수 있는 디스크를 셉니다.\n\n- 70 → 30, 10 → 2가지\n- 20 → 30, 60, 10, 80 → 4가지\n- 50 → 30, 10 → 2가지\n\n모두 **8** 가지입니다.',
     '요금이 5 인 서버가 두 대이고 어느 쪽이든 5 + 5 = 10 이라 됩니다. **2** 가지입니다.'],
    '두 목록을 정렬하고, 서버는 싼 것부터, 디스크 쪽 포인터는 비싼 끝에서 시작하세요. 서버가 비싸질수록 짝이 될 수 있는 디스크의 끝은 앞으로만 움직이니, 합이 예산을 넘는 동안 포인터를 당기고 포인터 앞의 개수를 더하면 됩니다. 모든 조합을 더해 보면 10만 × 10만입니다.',
    r'''
def solution(budget, servers, disks):
    servers, disks = sorted(servers), sorted(disks)
    count, j = 0, len(disks)
    for x in servers:                   # 서버가 비싸질수록 고를 수 있는 디스크는 줄어든다
        while j and x + disks[j - 1] > budget:
            j -= 1
        count += j
    return count
''', r'''
정렬 O(N log N + M log M) + 두 포인터 O(N + M). 한 목록 안에서 쌍을 찾을 때와 달리 포인터가 두 목록에 하나씩 있다
서버마다 bisect_right(storage, budget - x) 로 세어도 O(N log M) 으로 통과한다
''',
    gen=r'''
def gen(r, n, m, hi, budget):
    return (f'{budget}\n' + ' '.join(str(r.randint(1, hi)) for _ in range(n)) + '\n' +
            ' '.join(str(r.randint(1, hi)) for _ in range(m)) + '\n')
def cases():
    r = random.Random(11723)
    cs = ['10\n\n\n', '10\n5\n\n', '10\n5\n5\n', '10\n5\n6\n', '100\n50 50 50\n50 50\n', '7\n1 2 3\n100 200\n', '20\n3 9 1 9\n11 2 11\n']
    cs += [gen(r, 20, 15, 50, 50), gen(r, 1500, 2000, 10000, 9000), gen(r, 1000, 1, 100, 60)]
    return cs
def big():
    return gen(random.Random(11724), 100000, 100000, 10 ** 6, 10 ** 6)
''',
    read='(int(L[0]), I((L+["",""])[1].split()), I((L+["",""])[2].split()))', show='str(r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n') + ['', '']
    budget = int(ls[0])
    a = sorted(int(x) for x in ls[1].split())
    b = sorted(int(x) for x in ls[2].split())
    total, j = 0, len(b)
    for x in a:
        while j and x + b[j - 1] > budget:
            j -= 1
        total += j
    return str(total)
''')

fn(b, 'fit_batches', '점검 시간 안에 끝나는 연속 작업 묶음 수', 'limit, jobs',
    r'''
대기열에 있는 작업마다 걸리는 시간(분)이 `jobs` 에 차례로 들어 있습니다. **연속한 작업 하나 이상**을 묶어 한 번에 돌리려고 합니다. 걸리는 시간의 합이 `limit` 이하인 묶음이 몇 가지인지 반환하세요. 시작이나 끝이 다르면 다른 묶음입니다.
''', r'''
0 ≤ `jobs` 의 길이 ≤ 200,000
1 ≤ 걸리는 시간
''',
    [(60, [20, 10, 30, 40, 5]),
     (3, [4, 3])],
    ['- 하나씩: 20, 10, 30, 40, 5 → 5가지\n- 둘씩: 20+10, 10+30, 40+5 → 3가지 (30+40 은 70 이라 넘침)\n- 셋씩: 20+10+30 = 60 → 1가지 (30+40+5 는 75)\n\n모두 **9** 가지입니다.',
     '3분짜리 하나만 됩니다. **1** 가지입니다.'],
    '오른쪽 끝을 하나씩 늘리며 합을 더하고, 합이 `limit` 을 넘는 **동안** 왼쪽 작업을 빼며 당기세요. 그러면 이 오른쪽 끝에서 끝나는 묶음은 왼쪽~오른쪽 사이에서 시작하는 것뿐이라 `오른쪽 - 왼쪽 + 1` 가지를 더하면 됩니다.',
    r'''
def solution(limit, jobs):
    count = total = left = 0
    for right, x in enumerate(jobs):
        total += x
        while total > limit:
            total -= jobs[left]
            left += 1
        count += right - left + 1       # right 에서 끝나는 묶음의 수
    return count
''', r'''
작업 하나가 오른쪽으로 한 번 들어오고 왼쪽으로 한 번 나가 전체 O(N). 끝마다 '여기서 끝나는 묶음 수'를 더해 세는 것이 요점
합이 need 이상인 가장 짧은 구간(다음 실습)과 달리 조건을 '어길' 때 당긴다. 음수가 섞이면 왼쪽을 당겨도 합이 줄지 않을 수 있어 틀린다(0 은 괜찮다)
''',
    gen=r'''
def gen(r, n, budget, lo, hi):
    return f'{budget}\n' + ''.join(f'{r.randint(lo, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11729)
    cs = ['10\n', '10\n10\n', '10\n11\n', '5\n1\n1\n1\n1\n1\n', '6\n3\n3\n3\n', '4\n5\n1\n5\n1\n1\n9\n',
          '100\n100\n1\n100\n', '1\n2\n2\n2\n']
    cs += [gen(r, 40, 120, 1, 60), gen(r, 3000, 20000, 1, 1000), gen(r, 500, 10 ** 9, 1, 10), gen(r, 2000, 50, 40, 200)]
    return cs
def big():
    return gen(random.Random(11730), 200000, 1500000, 1, 1000)
''',
    read='(int(t[0]), I(t[1:]))', show='str(r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    budget = int(ls[0])
    xs = [int(x) for x in ls[1:] if x.strip()]
    total = s = left = 0
    for right, x in enumerate(xs):
        s += x
        while s > budget:
            s -= xs[left]
            left += 1
        total += right - left + 1
    return str(total)
''')

fn(b, 'shortest_burst', '전송량이 S 바이트를 채운 가장 짧은 구간', 'need, traffic',
    r'''
1초부터 차례로 초마다의 전송량이 `traffic` 에 들어 있습니다. **합이 `need` 이상인 가장 짧은 연속 구간**을 찾아 `[길이, 시작 초]` 를 반환하세요. 가장 짧은 구간이 여럿이면 가장 이른 것이고, 그런 구간이 없으면 빈 리스트입니다.
''', r'''
1 ≤ `need`
0 ≤ `traffic` 의 길이 ≤ 200,000
0 ≤ 전송량
''',
    [(1000, [200, 300, 600, 50, 400, 600, 100, 900]),
     (10, [1, 2, 3])],
    ['- 1~3초: 200 + 300 + 600 = 1100 → 길이 3\n- 5~6초: 400 + 600 = 1000 → 길이 2\n- 7~8초: 100 + 900 = 1000 → 길이 2\n\n한 초에 1000 을 넘긴 때는 없습니다. 길이 2 가운데 더 이른 5초를 골라 `[2, 5]` 입니다.',
     '모두 더해도 6 이라 빈 리스트입니다.'],
    '오른쪽 끝을 늘리며 합을 더하고, 합이 `need` 이상인 **동안** 길이를 기록하고 왼쪽 값을 빼며 당기세요. 값이 0 이상이라 왼쪽은 앞으로만 움직입니다. 더 짧을 때만 바꾸면(`<`) 이른 시작이 남습니다.',
    r'''
def solution(need, traffic):
    total = left = 0
    best = []
    for right, x in enumerate(traffic):
        total += x
        while total >= need:            # 채운 동안 왼쪽을 당기며 길이를 잰다
            length = right - left + 1
            if not best or length < best[0]:
                best = [length, left + 1]
            total -= traffic[left]
            left += 1
    return best
''', r'''
값 하나가 오른쪽으로 한 번 들어오고 왼쪽으로 한 번 나가 전체 O(N)
음수가 섞이면 왼쪽을 당겨도 합이 늘 수 있어 이 방법이 틀린다. 그때는 누적 합과 단조 덱을 쓴다
''',
    gen=r'''
def gen(r, n, need, hi):
    return f'{need}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11727)
    cs = ['5\n', '5\n5\n', '5\n4\n', '10\n3\n3\n3\n', '10\n3\n3\n3\n1\n', '6\n0\n6\n0\n6\n', '8\n5\n3\n1\n7\n4\n4\n',
          '1\n0\n0\n0\n']
    cs += [gen(r, 40, 300, 100), gen(r, 3000, 50000, 1000), gen(r, 500, 10 ** 9, 10)]
    return cs
def big():
    return gen(random.Random(11728), 200000, 2000000, 1000)
''',
    read='(int(t[0]), I(t[1:]))', show='" ".join(map(str, r)) or "0"',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    need = int(ls[0])
    xs = [int(x) for x in ls[1:] if x.strip()]
    s = left = 0
    best = None
    for right, x in enumerate(xs):
        s += x
        while s >= need:
            if best is None or right - left + 1 < best[0]:
                best = (right - left + 1, left + 1)
            s -= xs[left]
            left += 1
    return '0' if best is None else f'{best[0]} {best[1]}'
''')

if __name__ == '__main__':
    preview(b)
