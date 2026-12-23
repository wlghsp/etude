import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1173: 알고리즘 단원 137(구간과 탐욕) 코드 실습 2 — 1165 뒤. 코드 실습만 4개(1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1164 는 점검 시간대 합치기·동시 접속 최대(터미널), 1165 는 시간대 합치기·회의실 수·작업 최대로 넣기·첫 빈 시간.
#   여기서는 모든 창을 찌르는 최소 점검 시각 수(끝순 탐욕이지만 '고르기' 가 아니라 '점 찍기'), 당번 근무로 하루 전체 덮기(가장 멀리 닿는 것 고르기),
#   마감이 있는 배포 작업의 이익 최대(힙 탐욕), 가동 서버 수가 정족수 아래였던 시간 총합(사건 스위프로 길이 재기)을 다룬다.
# 큰 입력 실측(2026-12-15, 개발 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.25초, 점검 시각을 하나 정할 때마다 남은 창을 모두 훑어 지우는 풀이는 timeout 30


b = SetBuilder(1173, '구간과 탐욕으로 풀기 2: 점검 시각 최소, 당번으로 하루 덮기, 마감 있는 배포 이익, 정족수 미달 시간',
               '파이썬 solution 함수를 써서 구간·탐욕 문제를 더 풉니다. 모든 작업 창에 한 번씩 들어가는 가장 적은 점검 시각 수, 가장 적은 당번 근무로 하루 전체 덮기, '
               '마감일이 있는 배포 작업으로 낼 수 있는 이익의 최댓값, 가동 중인 서버가 정족수보다 적었던 시간의 총합을 구합니다.',
               'linux', '알고리즘', 137, 165, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1173)
b.use_case = '점검·당번·배포 마감·가용성처럼 시간 구간이 얽힌 운영 문제를 정렬과 탐욕 선택, 힙, 사건 훑기로 수십만 건에서도 바로 풀 수 있어요.'


fn(b, 'probe_times', '모든 작업 창을 지나는 점검 시각', 'windows',
    r'''
배치 작업이 도는 시간대 `windows` 에 `[시작, 끝]` 이 들어 있습니다. 어느 시각에 점검을 한 번 하면 그때 돌고 있는 작업이 모두 점검됩니다(시작과 끝 시각도 포함).

모든 작업을 한 번 이상 점검하려면 점검을 **적어도 몇 번** 해야 하는지 반환하세요.
''', r'''
1 ≤ `windows` 의 길이 ≤ 200,000
시작 ≤ 끝
''',
    [([[1, 4], [2, 6], [5, 8], [7, 9], [10, 12], [3, 3]],),
     ([[1, 2], [2, 3]],)],
    ['- 시각 3 에 점검 → [1,4], [2,6], [3,3]\n- 시각 8 에 점검 → [5,8], [7,9]\n- 시각 12 에 점검 → [10,12]\n\n[3,3], [5,8], [10,12] 는 서로 겹치지 않아 세 번보다 줄일 수 없습니다. 답은 **3** 입니다.',
     '시각 2 에 한 번 하면 둘 다 점검됩니다. 답은 **1** 입니다.'],
    '**끝나는 시각순**으로 정렬하고, 아직 점검되지 않은 작업을 만나면 그 작업의 **끝**에 점검을 하나 잡으세요. 다음 작업은 시작이 마지막 점검 시각보다 클 때만 새 점검이 필요합니다.',
    r'''
def solution(windows):
    count, last = 0, float('-inf')      # last: 마지막 점검 시각
    for start, end in sorted(windows, key=lambda x: x[1]):
        if start > last:                # 아직 점검되지 않았다
            count += 1
            last = end
    return count
''', r'''
가장 먼저 끝나는 창은 어차피 그 끝 이전에 한 번 찔려야 한다. 가능한 가장 늦은 때(끝)에 찍어야 뒤의 창을 가장 많이 함께 찌른다
겹치지 않게 작업 최대로 넣기와 같은 정렬·같은 훑기다. 실제로 두 답은 늘 같다(서로 안 겹치는 창 수 = 필요한 점의 수)
''',
    gen=r'''
def gen(r, n, span, maxlen):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(0, maxlen)}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11731)
    cs = ['', '5 9\n', '1 3\n3 5\n', '1 3\n4 6\n', '1 10\n2 3\n8 9\n', '4 4\n4 4\n', '1 100\n50 60\n10 20\n', '0 5\n1 2\n3 4\n5 9\n']
    cs += [gen(r, 30, 100, 10), gen(r, 3000, 10 ** 6, 500)]
    return cs
def big():
    return gen(random.Random(11732), 200000, 10 ** 8, 2000)
''',
    read='([I(x.split()) for x in L if x.strip()],)', show='str(r)',
    brute=r'''
def solve(inp):
    iv = sorted((tuple(map(int, x.split())) for x in inp.split('\n') if x.strip()), key=lambda t: t[1])
    cnt, last = 0, None
    for s, e in iv:
        if last is None or s > last:
            cnt += 1; last = e
    return str(cnt)
''')

fn(b, 'oncall_cover', '당번 근무로 하루 전체 덮기', 'day, shifts',
    r'''
0시부터 `day` 시까지 빈틈없이 당번을 세우려고 합니다. `shifts` 는 당번 근무 후보 `[시작, 끝]` 목록입니다. 한 근무가 끝나는 시각에 다음 근무가 시작하면 이어진 것으로 봅니다.

필요한 **근무 수의 최솟값**을 반환하세요. 어떻게 골라도 빈틈이 생기면 `-1` 입니다.
''', r'''
1 ≤ `day` ≤ 100,000,000
0 ≤ `shifts` 의 길이 ≤ 200,000
시작 < 끝이고, 0시 전에 시작하거나 `day` 를 넘어 끝나는 근무도 있습니다
''',
    [(24, [[0, 6], [4, 10], [5, 13], [10, 16], [12, 20], [18, 24], [20, 23]]),
     (10, [[0, 4], [5, 10]])],
    ['지금까지 덮은 곳에서 이어지는 근무 가운데 가장 멀리 가는 것을 고릅니다.\n\n- 0시부터: [0,6] → 6시까지\n- 6시까지 시작하는 것 중 가장 먼 [5,13] → 13시까지\n- [12,20] → 20시까지\n- [18,24] → 24시까지\n\n모두 **4** 개입니다.',
     '4시와 5시 사이를 덮을 근무가 없어 **-1** 입니다.'],
    '시작순으로 정렬하고 "여기까지 덮었다"를 0 에서 출발시키세요. 시작이 그 이하인 근무 가운데 **끝이 가장 먼** 것 하나를 고르고, 덮은 곳을 그 끝으로 옮깁니다. 정렬해 두면 포인터 하나로 이어서 훑을 수 있습니다. 더 멀리 가지 못하면 그 자리에 빈틈이 있습니다.',
    r'''
def solution(day, shifts):
    shifts = sorted(shifts)
    covered = i = count = 0
    while covered < day:
        far = covered
        while i < len(shifts) and shifts[i][0] <= covered:
            far = max(far, shifts[i][1])
            i += 1
        if far == covered:              # 이어지는 근무가 없다
            return -1
        covered = far
        count += 1
    return count
''', r'''
지금 덮인 끝에서 이어 붙일 수 있는 것 중 가장 멀리 가는 것을 고른다. 다른 선택은 다음 단계에서 고를 수 있는 근무를 늘리지 못한다
i 는 되돌아가지 않으므로 정렬 O(N log N) + 훑기 O(N). 0 이 덮이지 않는 경우(모든 시작 > 0)도 첫 단계에서 -1 이 된다
''',
    gen=r'''
def gen(r, T, n, lo, hi):
    rows, t = [], 0
    while t < T:
        s = max(0, t - r.randint(0, lo)); e = t + r.randint(lo, hi); rows.append((s, e)); t = e
    while len(rows) < n:
        s = r.randint(-hi, T); rows.append((s, s + r.randint(1, hi)))
    r.shuffle(rows)
    return f'{T}\n' + ''.join(f'{s} {e}\n' for s, e in rows)
def cases():
    r = random.Random(11733)
    cs = ['10\n', '10\n0 10\n', '10\n0 4\n4 10\n', '10\n0 4\n5 10\n', '10\n1 10\n', '10\n0 9\n', '10\n-5 3\n2 20\n', '10\n0 6\n0 3\n3 10\n2 5\n',
          '10\n0 2\n0 5\n0 7\n7 8\n6 10\n']
    cs += [gen(r, 100, 20, 3, 15), gen(r, 10 ** 5, 3000, 50, 300)]
    return cs
def big():
    return gen(random.Random(11734), 10 ** 8, 200000, 500, 3000)
''',
    read='(int(L[0]), [I(x.split()) for x in L[1:] if x.strip()])', show='"impossible" if r == -1 else str(r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    T = int(ls[0])
    iv = sorted(tuple(map(int, x.split())) for x in ls[1:] if x.strip())
    cur, i, cnt = 0, 0, 0
    while cur < T:
        far = cur
        while i < len(iv) and iv[i][0] <= cur:
            far = max(far, iv[i][1]); i += 1
        if far <= cur: return 'impossible'
        cur = far; cnt += 1
    return str(cnt)
''')

fn(b, 'deploy_deadline', '마감이 있는 배포 작업으로 이익 최대', 'jobs',
    r'''
배포 작업 `jobs` 에 `[마감일, 이익]` 이 들어 있습니다. 배포는 1일부터 **하루에 하나씩** 할 수 있습니다. 마감일 당일까지 하면 이익을 얻고, 늦으면 얻지 못합니다. 얻을 수 있는 **이익 합의 최댓값**을 반환하세요.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 200,000
1 ≤ 마감일
0 ≤ 이익
''',
    [([[2, 100], [1, 19], [2, 27], [1, 25], [3, 15], [3, 40]],),
     ([[1, 5], [1, 8]],)],
    ['사흘 동안 셋을 할 수 있습니다.\n\n- 1일: 마감이 2일인 27\n- 2일: 100\n- 3일: 40\n\n27 + 100 + 40 = **167** 입니다. 1일에 25 를 해도 되지만 27 이 더 큽니다.',
     '1일에는 하나만 할 수 있으니 더 큰 **8** 을 고릅니다.'],
    '마감일순으로 보며 고른 작업의 이익을 **최소 힙**에 넣으세요. 힙 크기가 지금 마감일보다 커지면 그 날짜 안에 다 할 수 없으니 가장 작은 이익 하나를 뺍니다. 끝나면 힙에 남은 이익의 합이 답입니다. 이익이 큰 것부터 마감일에서 하루씩 거슬러 빈 날을 찾는 방법은 맞지만, 날이 꽉 찬 큰 입력에서 너무 오래 걸립니다.',
    r'''
import heapq

def solution(jobs):
    chosen = []                         # 고른 작업들의 이익(최소 힙)
    for deadline, profit in sorted(jobs):
        heapq.heappush(chosen, profit)
        if len(chosen) > deadline:      # 마감일까지 다 할 수 없으면 가장 작은 이익을 버린다
            heapq.heappop(chosen)
    return sum(chosen)
''', r'''
마감 d 까지 볼 때 할 수 있는 작업은 많아야 d 개다. 넘치면 가장 덜 아까운(이익이 작은) 것을 버린다. O(N log N)
실제 날짜 배정은 힙에 남은 작업을 마감일순으로 1일부터 놓으면 된다. 마감일순 정렬만 하고 힙 없이 고르면 뒤에 오는 큰 이익을 놓친다
''',
    gen=r'''
import random, heapq
def gen(r, n, maxd, maxp):
    return ''.join(f'{r.randint(1, maxd)} {r.randint(1, maxp)}\n' for _ in range(n))
def cases():
    r = random.Random(11735)
    cs = ['', '1 50\n', '1 10\n1 30\n1 20\n', '2 10\n1 30\n1 20\n', '3 5\n3 5\n3 5\n3 5\n', '5 1\n1 100\n', '2 40\n2 30\n1 35\n']
    cs += [gen(r, 30, 10, 100), gen(r, 3000, 800, 10 ** 6)]
    return cs
def big():
    return gen(random.Random(11736), 200000, 100000, 10 ** 6)
''',
    read='([I(x.split()) for x in L if x.strip()],)', show='str(r)',
    brute=r'''
import random, heapq
def solve(inp):
    jobs = sorted(tuple(map(int, x.split())) for x in inp.split('\n') if x.strip())
    h = []
    for d, p in jobs:
        heapq.heappush(h, p)
        if len(h) > d: heapq.heappop(h)
    return str(sum(h))
''')

fn(b, 'quorum_lost', '가동 서버가 정족수보다 적던 시간', 'end, quorum, records',
    r'''
0초부터 `end` 초까지 서버들을 지켜봤습니다. `records` 에는 서버가 켜져 있던 시간 `[서버, 시작, 끝]` 이 순서 없이 들어 있습니다. 시작 시각에 켜져 끝 시각에 꺼집니다. 한 서버가 여러 번 꺼졌다 켜지기도 합니다.

켜져 있는 서버가 **`quorum` 대보다 적었던 시간의 총합**을 반환하세요.
''', r'''
1 ≤ `end` ≤ 100,000,000
1 ≤ `quorum`
0 ≤ `records` 의 길이 ≤ 200,000
0 ≤ 시작 < 끝 ≤ `end`
''',
    [(100, 2, [['api-a', 0, 40], ['api-b', 10, 70], ['api-c', 30, 50], ['api-a', 60, 100], ['api-c', 80, 90]]),
     (10, 1, [['db', 2, 5]])],
    ['켜져 있던 서버 수를 시간대로 적으면 이렇습니다.\n\n- 0~10: 1대, 10~30: 2대, 30~40: 3대, 40~50: 2대\n- 50~60: 1대, 60~70: 2대, 70~80: 1대, 80~90: 2대, 90~100: 1대\n\n2대보다 적었던 시간은 10초씩 네 번, 모두 **40** 초입니다.',
     '0~2 와 5~10 에 한 대도 없었습니다. 2 + 5 = **7** 초입니다.'],
    '기록마다 `(시작, +1)`, `(끝, -1)` 두 개로 펼쳐 시각순으로 정렬하세요. 수를 바꾸기 **전에** 지금 켜진 수가 모자라면 `지금 시각 - 이전 시각` 을 더합니다. 마지막 기록 뒤 `end` 까지도 잊지 마세요. 1초마다 세면 1억 초에서 끝나지 않습니다.',
    r'''
def solution(end, quorum, records):
    events = []
    for _, s, e in records:
        events.append((s, 1))
        events.append((e, -1))
    up = prev = lost = 0
    for t, change in sorted(events):
        if up < quorum:                 # prev 부터 t 까지는 수가 바뀌지 않았다
            lost += t - prev
        up += change
        prev = t
    if up < quorum:
        lost += end - prev
    return lost
''', r'''
사건 사이에는 가동 수가 바뀌지 않으니 구간 길이만 더하면 된다. 같은 시각 사건은 길이 0 이라 처리 순서가 답을 바꾸지 않는다
시각 범위가 작으면 차분 배열(시작에 +1, 끝에 -1 을 적고 누적 합)도 된다. `end` 가 1억이면 배열이 커서 사건 정렬이 낫다
''',
    gen=r'''
def gen(r, T, servers, up, down):
    rows = []
    for k in range(servers):
        t = r.randint(0, down)
        while t < T:
            e = min(T, t + r.randint(1, up)); rows.append(f'db{k:03d} {t} {e}'); t = e + r.randint(1, down)
    r.shuffle(rows)
    return rows
def cases():
    r = random.Random(11737)
    cs = ['100 1\n', '100 2\na 0 100\n', '100 1\na 0 100\n', '100 1\na 0 40\nb 40 100\n', '100 1\na 0 40\nb 50 100\n', '100 2\na 0 50\nb 50 100\n',
          '10 3\na 0 10\nb 0 10\nc 2 5\nc 5 8\n', '10 1\na 3 4\nb 3 4\n']
    for T, sv, up, dn, q in [(200, 3, 30, 15, 2), (10 ** 6, 7, 5000, 3000, 4)]:
        cs.append(f'{T} {q}\n' + '\n'.join(gen(r, T, sv, up, dn)) + '\n')
    return cs
def big():
    r = random.Random(11738)
    return '100000000 3\n' + '\n'.join(gen(r, 10 ** 8, 5, 4000, 1500)) + '\n'
''',
    read='(int(t[0]), int(t[1]), [[x.split()[0], *I(x.split()[1:])] for x in L[1:] if x.strip()])', show='str(r)',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    T, Q = map(int, ls[0].split())
    ev = []
    for x in ls[1:]:
        if x.strip():
            _, s, e = x.split()
            ev.append((int(s), 1)); ev.append((int(e), -1))
    ev.sort()
    cur, prev, lost = 0, 0, 0
    for t, d in ev:
        if cur < Q: lost += t - prev
        cur += d; prev = t
    if cur < Q: lost += T - prev
    return str(lost)
''')

if __name__ == '__main__':
    preview(b)
