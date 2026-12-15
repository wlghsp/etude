import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1173: 알고리즘 단원 137(구간과 탐욕) 코드 실습 2 — 1165 뒤. 코드 실습만 4개(1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1164 는 점검 시간대 합치기·동시 접속 최대(터미널), 1165 는 시간대 합치기·회의실 수·작업 최대로 넣기·첫 빈 시간.
#   여기서는 모든 창을 찌르는 최소 점검 시각 수(끝순 탐욕이지만 '고르기' 가 아니라 '점 찍기'), 당번 근무로 하루 전체 덮기(가장 멀리 닿는 것 고르기),
#   마감이 있는 배포 작업의 이익 최대(힙 탐욕), 가동 서버 수가 정족수 아래였던 시간 총합(사건 스위프로 길이 재기)을 다룬다.
# 큰 입력 실측(2026-12-15, 개발 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.25초, 점검 시각을 하나 정할 때마다 남은 창을 모두 훑어 지우는 풀이는 timeout 30
PROBE = Lab('probe_times', r'''
import random
def solve(inp):
    iv = sorted((tuple(map(int, x.split())) for x in inp.split('\n') if x.strip()), key=lambda t: t[1])
    cnt, last = 0, None
    for s, e in iv:
        if last is None or s > last:
            cnt += 1; last = e
    return str(cnt)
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
''', '1 4\n2 6\n5 8\n7 9\n10 12\n3 3\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.3초, 한 번 고를 때마다 모든 근무를 훑는 풀이는 timeout 30
COVER = Lab('oncall_cover', r'''
import random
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
''', '24\n0 6\n4 10\n5 13\n10 16\n12 20\n18 24\n20 23\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.35초, 이익 큰 순으로 마감일부터 하루씩 거슬러 빈 날을 찾는 풀이는 timeout 30
DEAD = Lab('deploy_deadline', r'''
import random, heapq
def solve(inp):
    jobs = sorted(tuple(map(int, x.split())) for x in inp.split('\n') if x.strip())
    h = []
    for d, p in jobs:
        heapq.heappush(h, p)
        if len(h) > d: heapq.heappop(h)
    return str(sum(h))
def gen(r, n, maxd, maxp):
    return ''.join(f'{r.randint(1, maxd)} {r.randint(1, maxp)}\n' for _ in range(n))
def cases():
    r = random.Random(11735)
    cs = ['', '1 50\n', '1 10\n1 30\n1 20\n', '2 10\n1 30\n1 20\n', '3 5\n3 5\n3 5\n3 5\n', '5 1\n1 100\n', '2 40\n2 30\n1 35\n']
    cs += [gen(r, 30, 10, 100), gen(r, 3000, 800, 10 ** 6)]
    return cs
def big():
    return gen(random.Random(11736), 200000, 100000, 10 ** 6)
''', '2 100\n1 19\n2 27\n1 25\n3 15\n3 40\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.5초, 경계 시각마다 모든 가동 구간을 세는 풀이는 timeout 30
QUORUM = Lab('quorum_lost', r'''
import random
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
''', '100 2\napi-a 0 40\napi-b 10 70\napi-c 30 50\napi-a 60 100\napi-c 80 90\n', big_limit=3)

b = SetBuilder(1173, '구간과 탐욕으로 풀기 2: 점검 시각 최소, 당번으로 하루 덮기, 마감 있는 배포 이익, 정족수 미달 시간',
               '편집기에 파이썬 코드를 써서 구간·탐욕 프로그램을 더 씁니다. 모든 작업 창에 한 번씩 들어가는 가장 적은 점검 시각 수, 가장 적은 당번 근무로 하루 전체 덮기, '
               '마감일이 있는 배포 작업으로 낼 수 있는 이익의 최댓값, 가동 중인 서버가 정족수보다 적었던 시간의 총합을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 165, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1173)
b.use_case = '점검·당번·배포 마감·가용성처럼 시간 구간이 얽힌 운영 문제를 정렬과 탐욕 선택, 힙, 사건 훑기로 수십만 건에서도 바로 풀 수 있어요.'



def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(PROBE, '모든 작업 창을 지나는 점검 시각',
    '`probe_times.py` 의 입력은 줄마다 배치 작업이 도는 창 `시작 끝`(정수, 시작 ≤ 끝, 정렬 안 됨)입니다. 시각 t 에 점검을 한 번 하면 **시작 ≤ t ≤ 끝** 인 작업이 모두 점검됩니다(양 끝 포함). '
    '모든 작업을 한 번 이상 점검하려면 점검 시각이 **최소 몇 개** 필요한지 출력하세요. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `3` 입니다(예: 3, 8, 12 에 점검).',
    '**끝나는 시각순**으로 정렬하고, 아직 점검되지 않은 창을 만나면 그 창의 **끝**에 점검을 하나 찍으세요. 다음 창은 시작이 마지막 점검 시각보다 클 때만 새 점검이 필요합니다(같으면 이미 점검됨). '
    '점검을 하나 정할 때마다 남은 창 전체를 훑어 지우면 20만 개에서 시간이 모자랍니다.',
    "cat > /root/algo/probe_times.py <<'EOF'\nimport sys\n\niv = [tuple(map(int, x.split())) for x in sys.stdin.read().split('\\n') if x.strip()]\niv.sort(key=lambda t: t[1])\ncnt = 0\nlast = None\n"
    "for s, e in iv:\n    if last is None or s > last:\n        cnt += 1\n        last = e\nprint(cnt)\nEOF\n"
    "python3 /root/algo/probe_times.py < /root/algo/probe_times_example.txt\n\n"
    "# 가장 먼저 끝나는 창은 어차피 그 끝 이전에 한 번 찔려야 한다. 가능한 가장 늦은 때(끝)에 찍어야 뒤의 창을 가장 많이 함께 찌른다\n"
    "# 겹치지 않게 작업 최대로 넣기와 같은 정렬·같은 훑기다. 실제로 두 답은 늘 같다(서로 안 겹치는 창 수 = 필요한 점의 수)")

lab(COVER, '당번 근무로 하루 전체 덮기',
    '`oncall_cover.py` 의 입력 첫 줄은 덮어야 할 길이 T(구간 [0, T], T ≥ 1), 다음 줄부터 당번 근무 후보 `시작 끝`(정수, 시작 < 끝, 정렬 안 됨, [0, T] 밖으로 나갈 수 있음)입니다. '
    '근무를 골라 [0, T] 의 모든 시각에 누군가 당번이게 하려고 합니다. 한 근무의 끝과 다음 근무의 시작이 같으면 이어진 것으로 봅니다. '
    '필요한 **근무 수의 최솟값**을 출력하고, 어떻게 골라도 빈 곳이 생기면 `impossible` 을 출력하세요.\n\n'
    '예시 입력의 답은 `4` 입니다(0-6, 5-13, 12-20, 18-24).',
    '시작순으로 정렬하고 "여기까지 덮었다" `cur` 를 0 에서 출발시키세요. 시작이 `cur` 이하인 근무들 가운데 **끝이 가장 먼** 것 하나를 고르고 `cur` 를 그 끝으로 옮깁니다. '
    '정렬해 두면 포인터 하나로 이어서 훑을 수 있어 전체가 한 번 훑기입니다. 고른 끝이 `cur` 보다 멀지 않으면 그 자리에 빈 곳이 있습니다. '
    '한 번 고를 때마다 근무 전체를 처음부터 훑으면 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/oncall_cover.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nT = int(lines[0])\niv = sorted(tuple(map(int, x.split())) for x in lines[1:] if x.strip())\ncur = i = cnt = 0\nans = None\n"
    "while cur < T:\n    far = cur\n    while i < len(iv) and iv[i][0] <= cur:\n        far = max(far, iv[i][1])\n        i += 1\n    if far <= cur:\n        ans = 'impossible'\n        break\n    cur = far\n    cnt += 1\n"
    "print(ans if ans else cnt)\nEOF\n"
    "python3 /root/algo/oncall_cover.py < /root/algo/oncall_cover_example.txt\n\n"
    "# 지금 덮인 끝에서 이어 붙일 수 있는 것 중 가장 멀리 가는 것을 고른다. 다른 선택은 다음 단계에서 고를 수 있는 근무를 늘리지 못한다\n"
    "# i 는 되돌아가지 않으므로 정렬 O(N log N) + 훑기 O(N). 0 이 덮이지 않는 경우(모든 시작 > 0)도 첫 단계에서 impossible 이 된다")

lab(DEAD, '마감이 있는 배포 작업으로 이익 최대',
    '`deploy_deadline.py` 의 입력은 줄마다 배포 작업 `마감일 이익`(정수, 마감일 ≥ 1)입니다. 배포는 하루에 하나씩, 1일부터 할 수 있고 각 작업은 하루가 걸립니다. '
    '작업을 **마감일 당일까지** 하면 이익을 얻고, 늦거나 하지 않으면 얻지 못합니다. 얻을 수 있는 **이익 합의 최댓값**을 출력하세요. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `167` 입니다(1일에 27, 2일에 100, 3일에 40).',
    '마감일순으로 보며 고른 작업의 이익을 **최소 힙**에 넣으세요. 힙 크기가 지금 마감일보다 커지면 그 날짜 안에 다 할 수 없으니 가장 작은 이익 하나를 뺍니다. 끝나면 힙에 남은 이익의 합이 답입니다. '
    '이익이 큰 것부터 마감일에서 하루씩 거슬러 빈 날을 찾는 방법은 맞지만, 날이 꽉 찬 큰 입력에서 너무 오래 걸립니다.',
    "cat > /root/algo/deploy_deadline.py <<'EOF'\nimport sys, heapq\n\njobs = sorted(tuple(map(int, x.split())) for x in sys.stdin.read().split('\\n') if x.strip())\nh = []\n"
    "for d, p in jobs:\n    heapq.heappush(h, p)\n    if len(h) > d:\n        heapq.heappop(h)\nprint(sum(h))\nEOF\n"
    "python3 /root/algo/deploy_deadline.py < /root/algo/deploy_deadline_example.txt\n\n"
    "# 마감 d 까지 볼 때 할 수 있는 작업은 많아야 d 개다. 넘치면 가장 덜 아까운(이익이 작은) 것을 버린다. O(N log N)\n"
    "# 실제 날짜 배정은 힙에 남은 작업을 마감일순으로 1일부터 놓으면 된다. 마감일순 정렬만 하고 힙 없이 고르면 뒤에 오는 큰 이익을 놓친다")

lab(QUORUM, '가동 서버가 정족수보다 적던 시간',
    '`quorum_lost.py` 의 입력 첫 줄은 `T Q`(관측 구간 [0, T), 정족수 Q ≥ 1), 다음 줄부터 `서버 시작 끝` 꼴의 가동 기록입니다. 서버는 [시작, 끝) 동안 가동 중이고 0 ≤ 시작 < 끝 ≤ T 입니다. '
    '한 서버의 기록끼리는 겹치지 않지만 줄 순서는 섞여 있습니다. [0, T) 에서 **가동 중인 서버가 Q 대보다 적었던 시간의 총합**을 출력하세요. 같은 시각에 한 서버가 내려가고 다른 서버가 올라오면 그 순간 수는 줄지 않은 것으로 봅니다.\n\n'
    '예시 입력의 답은 `40` 입니다(0~10, 50~60, 70~80, 90~100 에 한 대뿐).',
    '기록마다 `(시작, +1)`, `(끝, -1)` 사건 두 개로 펼쳐 시각순으로 정렬하세요. 사건을 처리하기 **전에** 지금 가동 수가 Q 보다 적으면 `지금 시각 - 이전 사건 시각` 을 더하고, 그다음 가동 수를 바꿉니다. '
    '마지막 사건 뒤 T 까지도 잊지 마세요. 시각마다(또는 경계마다) 모든 기록을 세면 T 가 1억인 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/quorum_lost.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nT, Q = map(int, lines[0].split())\nev = []\nfor x in lines[1:]:\n    if x.strip():\n        _, s, e = x.split()\n        ev.append((int(s), 1))\n        ev.append((int(e), -1))\nev.sort()\n"
    "cur = prev = lost = 0\nfor t, d in ev:\n    if cur < Q:\n        lost += t - prev\n    cur += d\n    prev = t\nif cur < Q:\n    lost += T - prev\nprint(lost)\nEOF\n"
    "python3 /root/algo/quorum_lost.py < /root/algo/quorum_lost_example.txt\n\n"
    "# 사건 사이에는 가동 수가 바뀌지 않으니 구간 길이만 더하면 된다. 같은 시각 사건은 길이 0 이라 처리 순서가 답을 바꾸지 않는다\n"
    "# 시각 범위가 작으면 차분 배열(시작에 +1, 끝에 -1 을 적고 누적 합)도 된다. T 가 1억이면 배열이 커서 사건 정렬이 낫다")

if __name__ == '__main__':
    preview(b)
