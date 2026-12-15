import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1315: 알고리즘 단원 137(구간과 탐욕) 코드 실습 4 — 1197(display 170, 심화)·1307 과 같은 display 170, id 순으로 그 뒤. 코드 편집기 실습만 4개(퀴즈 없음), 쉬움→보통. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 겹침 대조(단원 137 기존 기법과 다른 기법만 골랐다):
#   1164·1165(구간 합치기·회의실 수·끝순 작업 최대·첫 빈 시간), 1173(probe_times 점 찌르기·oncall_cover 구간 덮기·deploy_deadline 마감 이익·quorum_lost 훑기 세기),
#   1181(room_assign·cover_ops·min_lateness 마감순), 1189(sla_breach·maint_slots·cidr_merge·ess_cost), 1197(restore_order 비율 정렬·dump_ship 존슨 규칙·on_time 힙에서 빼기),
#   1198·1199(alert_groups·restart_plan·gpu_booking K 대), 1307(scale_timeline 우선순위 타임라인·restart_cooldown 쉬는 간격·covered_silence 덮인 구간),
#   1184 backup_split(가장 덜 실린 곳에), 1186 vm_pack(둘씩 짝), 1303 mem_place(가장 빠듯한 서버).
#   - patrol_start: 한 바퀴 도는 순회에서 출발점 찾기 — 모자라는 순간 출발점을 그다음으로 옮기는 한 번 훑기(누적 합의 최솟값). 출발점마다 돌아 보는 O(N²) 을 피한다.
#   - row_workers: 이웃과의 크기 조건을 왼쪽→오른쪽, 오른쪽→왼쪽 두 번 훑어 맞추는 양방향 탐욕. 바뀌지 않을 때까지 되풀이하는 풀이를 피한다.
#   - preempt_cpu: 도착 시각이 있는 작업을 멈췄다 이어 돌릴 수 있을 때 남은 시간이 가장 짧은 것부터(SRPT) — 도착 사건 사이를 힙으로 건너뛰는 시뮬레이션.
#     1197 restore_order 는 모두 처음부터 있고 멈출 수 없는 순서 정하기, 1307 restart_cooldown 은 세기 공식이다.
#   - window_value: 점수가 다른 예약을 겹치지 않게 골라 점수 합 최대(끝순 정렬 + bisect 로 직전 예약 찾는 표 채우기).
#     1165 퀴즈 "작업마다 가치가 다르면" 이 탐욕이 틀린다는 것까지만 묻고 실습은 없었다. 1173 deploy_deadline 은 길이 1 작업의 마감 이익(탐욕)이다.
#   같은 묶음(1300~1307, 같은 시각에 쓰는 1308·1310·1312, 쓸 때 본 것)과도 겹치지 않게 했다: 순회 출발점·선점 스케줄·가치 있는 구간 고르기는 그 세트들에 없다.
#   1308 split_nodes 도 앞뒤 두 번 훑지만 서로 상관없는 앞쪽·뒤쪽 표를 만들어 경계에서 비교하는 것이고, row_workers 는 둘째 훑기가 첫 훑기 결과 위에 max 로 덧씌우는 탐욕이다.
#   1308 mem_rise(앞의 최솟값 하나 들고 가기)와 patrol_start(모자라면 출발점을 옮기고 0 부터)도 들고 가는 값과 되돌림 규칙이 다르다. Lab 이름 중복은 grep 으로 확인.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.16초, 출발점마다 돌아 보는(모자라면 바로 멈추는) 풀이는 timeout 30 (거점 10만 곳, 모자라는 거점이 가운데 하나)
PATROL = Lab('patrol_start', r'''
import random
def solve(inp):
    st = [x.split() for x in inp.split('\n') if x.strip()]
    net = [int(c) - int(d) for _, c, d in st]
    if not st or sum(net) < 0: return 'none'
    start, tank = 0, 0
    for i, v in enumerate(net):
        tank += v
        if tank < 0:
            start, tank = i + 1, 0
    return st[start][0]
def brute(inp):
    st = [x.split() for x in inp.split('\n') if x.strip()]
    n = len(st)
    for s in range(n):
        t = 0
        for j in range(n):
            _, c, d = st[(s + j) % n]; t += int(c) - int(d)
            if t < 0: break
        else:
            return st[s][0]
    return 'none'
def gen(r, n, lo, hi):
    return ''.join(f'p{i:05d} {r.randint(lo, hi)} {r.randint(lo, hi)}\n' for i in range(n))
def cases():
    r = random.Random(13151)
    cs = ['', 'a 5 5\n', 'a 4 5\n', 'a 0 0\nb 0 0\nc 0 0\n',
          'a 1 3\nb 3 1\n',                                  # 합이 딱 0, 두 번째에서만 출발 가능
          'a 1 2\nb 2 1\nc 5 1\n',                           # b 와 c 모두 되지만 먼저 나온 b
          'a 3 3\nb 0 5\nc 9 4\n',
          'a 2 3\nb 2 3\nc 2 1\n']                           # 합이 -1 이라 없음
    cs += [gen(r, 6, 0, 9), gen(r, 12, 0, 20), gen(r, 40, 0, 30), gen(r, 300, 10, 60), gen(r, 3000, 0, 1000)]
    for c in cs:
        assert all(len(x.split()) == 3 and int(x.split()[1]) >= 0 and int(x.split()[2]) >= 0 for x in c.split('\n') if x)
        assert solve(c) == brute(c)
    return cs
def big():
    r = random.Random(13152)
    n, p = 100000, 55000
    rows = []
    for i in range(n):
        c = r.randint(5, 50); rows.append([f'dc{i:06d}', c, c - r.randint(0, 3)])
    rest = sum(c - d for _, c, d in rows) - (rows[p][1] - rows[p][2])
    rows[p][2] = rows[p][1] + rest - 2                       # 가운데 하나가 거의 전부를 써 버린다(합은 2)
    return ''.join(f'{a} {c} {d}\n' for a, c, d in rows)
''', 'dc-a 4 6\ndc-b 3 5\ndc-c 7 2\ndc-d 1 3\ndc-e 6 4\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.15초, 조건이 다 맞을 때까지 왼쪽부터 되풀이해 고치는 풀이는 timeout 30 (서버 20만 대, 점수가 계속 내려가는 구간 3만 대)
ROW = Lab('row_workers', r'''
import random
def solve(inp):
    v = [int(x.split()[1]) for x in inp.split('\n') if x.strip()]
    n = len(v)
    w = [1] * n
    for i in range(1, n):
        if v[i] > v[i - 1]: w[i] = w[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if v[i] > v[i + 1] and w[i] <= w[i + 1]: w[i] = w[i + 1] + 1
    return str(sum(w))
def rows(vals):
    return ''.join(f'srv{i:06d} {x}\n' for i, x in enumerate(vals))
def cases():
    r = random.Random(13153)
    cs = ['', 'a 5\n', 'a 5\nb 5\nc 5\n', 'a 1\nb 2\nc 3\n', 'a 3\nb 2\nc 1\n',
          'a 1\nb 3\nc 2\nd 2\ne 1\n',                       # 같은 점수 이웃은 조건 없음
          'a 2\nb 4\nc 3\nd 5\ne 4\nf 3\ng 2\n',             # 오른쪽 훑기가 왼쪽 값을 덮는 경우
          'a 1\nb 2\nc 3\nd 4\ne 3\n']                       # 꼭대기가 양쪽 중 큰 쪽을 따른다
    cs += [rows([r.randint(0, 5) for _ in range(10)]), rows([r.randint(0, 100) for _ in range(60)]),
           rows([r.randint(0, 3) for _ in range(500)]), rows(list(range(2000, 0, -1)) + [r.randint(0, 50) for _ in range(500)])]
    for c in cs:
        assert all(len(x.split()) == 2 and 0 <= int(x.split()[1]) <= 10 ** 6 for x in c.split('\n') if x)
    return cs
def big():
    r = random.Random(13154)
    vals = [r.randint(0, 1000) for _ in range(80000)] + list(range(900000, 870000, -1)) + [r.randint(0, 1000) for _ in range(90000)]
    return rows(vals)
''', 'r1 50\nr2 70\nr3 70\nr4 40\nr5 30\nr6 60\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.41초, 사건마다 대기 중 작업을 모두 훑어 가장 짧은 것을 고르는 풀이는 timeout 30 (작업 10만 개, 대기 작업이 수만 개까지 쌓임)
PRE = Lab('preempt_cpu', r'''
import random, heapq
def solve(inp):
    js = sorted((int(f[1]), int(f[2])) for f in (x.split() for x in inp.split('\n')) if len(f) == 3)
    n, i, t, total, h = len(js), 0, 0, 0, []
    while i < n or h:
        if not h:
            t = max(t, js[i][0])
        while i < n and js[i][0] <= t:
            heapq.heappush(h, js[i][1]); i += 1
        r = heapq.heappop(h)
        nxt = js[i][0] if i < n else None
        if nxt is None or t + r <= nxt:
            t += r; total += t
        else:
            heapq.heappush(h, r - (nxt - t)); t = nxt
    return str(total)
def brute(inp):
    js = [[int(f[1]), int(f[2])] for f in (x.split() for x in inp.split('\n')) if len(f) == 3]
    t, total, left = 0, 0, len(js)
    while left:
        ready = [j for j in js if j[0] <= t and j[1] > 0]
        if not ready:
            t += 1; continue
        j = min(ready, key=lambda j: j[1]); j[1] -= 1; t += 1
        if j[1] == 0: total += t; left -= 1
    return str(total)
def gen(r, n, span, pmax):
    return ''.join(f'job{i:06d} {r.randint(0, span)} {r.randint(1, pmax)}\n' for i in range(n))
def cases():
    r = random.Random(13155)
    cs = ['', 'a 0 5\n', 'a 7 3\n', 'a 0 3\nb 0 3\n',
          'a 0 10\nb 1 2\n',                                 # 멈추지 않으면 10 + 12 = 22, 멈추면 3 + 12 = 15
          'a 0 3\nb 3 1\n',                                  # 딱 끝나는 순간 도착: 그대로 3 + 4
          'a 0 4\nb 2 2\n',                                  # 남은 2 와 새 2 동점
          'a 0 10\nb 8 3\n',                                 # 남은 2 < 새 3 이라 계속 돌림(원래 길이 10 과 비교하면 24, 답 23)
          'a 5 2\nb 0 1\nc 20 4\nd 21 1\n']                  # 쉬는 시간이 있다
    cs += [gen(r, 5, 10, 6), gen(r, 12, 30, 8), gen(r, 40, 200, 20), gen(r, 200, 500, 30)]
    for c in cs:
        assert all(len(x.split()) == 3 and int(x.split()[1]) >= 0 and int(x.split()[2]) >= 1 for x in c.split('\n') if x)
        assert solve(c) == brute(c)
    cs.append(gen(r, 5000, 10 ** 9, 10 ** 6))
    return cs
def big():
    return gen(random.Random(13156), 100000, 2 * 10 ** 8, 2 * 10 ** 4)
''', 'backup 0 8\nreport 1 4\nthumb 2 1\nindex 3 5\nmail 10 2\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.26초, 예약마다 앞의 예약을 모두 훑어 표를 채우는 풀이는 timeout 30 (예약 10만 개)
VAL = Lab('window_value', r'''
import random, bisect
def solve(inp):
    rs = sorted((int(f[2]), int(f[1]), int(f[3])) for f in (x.split() for x in inp.split('\n')) if len(f) == 4)
    ends = [e for e, _, _ in rs]
    best = [0] * (len(rs) + 1)
    for i, (e, s, v) in enumerate(rs):
        j = bisect.bisect_right(ends, s, 0, i)
        best[i + 1] = max(best[i], best[j] + v)
    return str(best[-1])
def brute(inp):
    rs = [(int(f[1]), int(f[2]), int(f[3])) for f in (x.split() for x in inp.split('\n')) if len(f) == 4]
    m = 0
    for k in range(1 << len(rs)):
        pick = [rs[i] for i in range(len(rs)) if k >> i & 1]
        pick.sort()
        if all(pick[i][1] <= pick[i + 1][0] for i in range(len(pick) - 1)):
            m = max(m, sum(p[2] for p in pick))
    return str(m)
def gen(r, n, span, lmax, vmax):
    out = []
    for i in range(n):
        s = r.randint(0, span); out.append(f'w{i:06d} {s} {s + r.randint(1, lmax)} {r.randint(1, vmax)}\n')
    return ''.join(out)
def cases():
    r = random.Random(13157)
    cs = ['', 'a 0 5 7\n', 'a 0 5 3\nb 5 9 4\n',              # 맞닿으면 둘 다
          'a 0 10 100\nb 0 3 1\nc 3 6 1\nd 6 9 1\n',         # 끝순 탐욕은 3, 답 100
          'a 0 4 5\nb 1 5 5\nc 2 6 5\n',
          'a 0 3 4\nb 2 5 5\nc 4 7 4\n',                     # 점수 큰 b 하나보다 a + c
          'a 1 2 3\na2 1 2 3\nb 2 3 3\n']
    cs += [gen(r, 8, 20, 8, 10), gen(r, 12, 30, 10, 20), gen(r, 14, 40, 15, 50)]
    for c in cs:
        assert all(len(x.split()) == 4 and 0 <= int(x.split()[1]) < int(x.split()[2]) and int(x.split()[3]) >= 1 for x in c.split('\n') if x)
        assert solve(c) == brute(c)
    cs += [gen(r, 500, 5000, 200, 100), gen(r, 3000, 10 ** 6, 5000, 10 ** 6)]
    return cs
def big():
    return gen(random.Random(13158), 100000, 10 ** 8, 20000, 10 ** 6)
''', 'r1 0 6 5\nr2 1 3 4\nr3 3 5 4\nr4 5 9 6\nr5 6 8 3\nr6 8 10 2\n', big_limit=3)

b = SetBuilder(1315, '구간과 탐욕으로 풀기 4: 순회 점검의 출발점, 이웃보다 많게 나누기, 멈췄다 이어 도는 작업, 점수가 다른 예약 고르기',
               '편집기에 파이썬 코드를 써서 구간과 탐욕 프로그램을 더 씁니다. 한 바퀴 도는 순회 점검 차량이 어디서 출발해야 하는지, 이웃 서버보다 점수가 높으면 워커를 더 주는 최소 총 워커 수, '
               '멈췄다 이어 돌릴 수 있는 CPU 작업들의 끝난 시각 합의 최솟값, 겹치지 않게 고른 예약의 점수 합 최댓값을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 170, '⏱️',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1315)
b.use_case = '순회 경로의 출발점, 이웃 조건을 지키는 최소 배분, 선점 스케줄러의 평균 완료 시각, 점수가 다른 예약의 최선 조합을 큰 목록에서도 바로 낼 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(PATROL, '한 바퀴 도는 순회 점검 차량의 출발 거점',
    '`patrol_start.py` 의 입력은 줄마다 거점 `이름 충전량 소모량` 입니다(0 이상 정수). 전기 점검 차량은 거점을 적힌 순서대로 돌고, 마지막 거점 다음은 첫 거점입니다. '
    '거점에 닿으면 그 거점의 충전량만큼 충전하고, 다음 거점까지 가는 데 그 거점의 소모량만큼 씁니다. 배터리는 얼마든지 담을 수 있습니다.\n\n'
    '빈 배터리로 어느 거점에서 출발해야 **한 바퀴를 돌아 그 거점에 다시 닿을 수 있는지** 출력하세요. 가는 도중 배터리가 0 아래로 내려가면 실패이고, 딱 0 은 괜찮습니다. '
    '되는 거점이 여럿이면 입력에서 가장 먼저 나온 거점, 없거나 입력이 비어 있으면 `none` 입니다.\n\n'
    '예시 입력의 답은 `dc-c` 입니다(dc-c 에서 출발하면 5 → 3 → 5 → 3 → 1 로 끝까지 0 아래로 내려가지 않고, dc-a·dc-b·dc-d 는 출발하자마자, dc-e 는 dc-a 를 지나 dc-b 에서 dc-c 로 가는 도중에 모자람).',
    '출발점에서부터 배터리를 더해 가다가 처음 0 아래로 내려간 거점까지의 어느 곳에서 출발해도 그 거점을 넘지 못합니다(앞 구간이 늘 0 이상이라 더 늦게 출발하면 손해만 봄). '
    '그러니 모자라는 순간 출발점을 그다음 거점으로 옮기고 배터리를 0 으로 다시 셉니다. 전체 합이 0 이상이면 마지막에 남은 출발점이 답입니다. 출발점마다 돌아 보면 10만 × 수만 걸음입니다.',
    "cat > /root/algo/patrol_start.py <<'EOF'\nimport sys\n\n"
    "rows = [l.split() for l in sys.stdin.read().split('\\n') if l.strip()]\nnet = [int(c) - int(d) for _, c, d in rows]\n\n"
    "if not rows or sum(net) < 0:\n    print('none')\nelse:\n    start, battery = 0, 0\n    for i, v in enumerate(net):\n        battery += v\n        if battery < 0:\n            start, battery = i + 1, 0\n    print(rows[start][0])\nEOF\n"
    "python3 /root/algo/patrol_start.py < /root/algo/patrol_start_example.txt\n\n"
    "# 전체 합이 0 이상이면 마지막 출발점에서 끝까지 간 뒤, 앞쪽(버린 구간들)의 모자람을 남은 배터리가 메운다\n"
    "# 버린 출발점보다 앞에서 되는 곳은 없으므로 이 출발점이 입력에서 가장 먼저 나온 답이다. 한 번 훑기라 O(N)")

lab(ROW, '이웃 서버보다 점수가 높으면 워커를 더 주기',
    '`row_workers.py` 의 입력은 줄마다 한 줄로 늘어선 랙 서버의 `이름 부하점수` 입니다(순서가 랙의 위치, 점수는 0 이상 정수). 서버마다 워커 프로세스 수를 정하는데, '
    '모두 **1 이상**이어야 하고, **바로 옆 서버보다 점수가 높으면 그 옆 서버보다 워커가 많아야** 합니다. 점수가 같은 이웃끼리는 조건이 없습니다.\n\n'
    '조건을 지키는 워커 수의 **합 최솟값**을 출력하세요. 입력이 비어 있으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `11` 입니다(1, 2, 3, 2, 1, 2. r3 은 왼쪽 r2 와 점수가 같아 조건이 없지만 오른쪽 r4 보다 높아 r4 의 2 보다 많은 3).',
    '조건을 왼쪽 이웃과 오른쪽 이웃으로 나눠 따로 맞추세요. 왼쪽에서 오른쪽으로 한 번 훑으며 "왼쪽보다 높으면 왼쪽 + 1", 오른쪽에서 왼쪽으로 한 번 더 훑으며 "오른쪽보다 높으면 오른쪽 + 1 과 지금 값 중 큰 것". '
    '조건이 다 맞을 때까지 되풀이해 고치면 점수가 계속 내려가는 3만 대 구간에서 3만 바퀴를 돕니다.',
    "cat > /root/algo/row_workers.py <<'EOF'\nimport sys\n\n"
    "score = [int(l.split()[1]) for l in sys.stdin.read().split('\\n') if l.strip()]\nn = len(score)\nworkers = [1] * n\n\n"
    "for i in range(1, n):\n    if score[i] > score[i - 1]:\n        workers[i] = workers[i - 1] + 1\n"
    "for i in range(n - 2, -1, -1):\n    if score[i] > score[i + 1]:\n        workers[i] = max(workers[i], workers[i + 1] + 1)\n\nprint(sum(workers))\nEOF\n"
    "python3 /root/algo/row_workers.py < /root/algo/row_workers_example.txt\n\n"
    "# 첫 훑기 뒤에는 왼쪽 조건이, 둘째 훑기 뒤에는 오른쪽 조건도 맞는다. 둘째 훑기는 값을 키우기만 하므로 왼쪽 조건이 깨지지 않는다\n"
    "# 각 값은 두 조건이 요구하는 최소(왼쪽으로 오르막 길이, 오른쪽으로 오르막 길이 중 큰 것)라 합도 최소다. O(N)")

lab(PRE, '멈췄다 이어 돌릴 수 있는 작업의 끝난 시각 합',
    '`preempt_cpu.py` 의 입력은 줄마다 배치 작업 `이름 도착시각 처리시간` 입니다(정수, 도착 0 이상, 처리 1 이상). CPU 는 하나이고 한 번에 한 작업만 돌립니다. '
    '도착하기 전의 작업은 돌릴 수 없고, 돌던 작업을 **아무 때나 멈추고 다른 작업을 돌렸다가 나중에 이어서** 돌릴 수 있습니다(바꾸는 비용 없음).\n\n'
    '모든 작업의 끝난 시각의 **합이 가장 작게** 되도록 돌릴 때 그 합을 출력하세요. 입력이 비어 있으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `53` 입니다(thumb 3, report 6, index 11, mail 13, backup 20. 시각 1에 report 가 오면 남은 7 인 backup 을 멈추고, 시각 2에 thumb 가 오면 남은 3 인 report 를 멈춤).',
    '매 순간 **남은 시간이 가장 짧은** 작업을 돌리면 됩니다. 바뀔 수 있는 때는 새 작업이 도착할 때뿐이니, 1씩 흉내 내지 말고 "지금 작업이 다음 도착 전에 끝나는가" 만 보고 끝나는 시각이나 다음 도착 시각으로 건너뛰세요. '
    '남은 시간은 힙에 넣어 두면 가장 짧은 것을 바로 꺼냅니다. 사건마다 대기 작업을 모두 훑으면 큰 입력에서 대기 작업이 수만 개라 끝나지 않습니다.',
    "cat > /root/algo/preempt_cpu.py <<'EOF'\nimport sys, heapq\n\n"
    "jobs = []\nfor line in sys.stdin.read().split('\\n'):\n    parts = line.split()\n    if len(parts) == 3:\n        jobs.append((int(parts[1]), int(parts[2])))\njobs.sort()\n\n"
    "now, total, i, waiting = 0, 0, 0, []\nwhile i < len(jobs) or waiting:\n    if not waiting:\n        now = max(now, jobs[i][0])\n    while i < len(jobs) and jobs[i][0] <= now:\n        heapq.heappush(waiting, jobs[i][1])\n        i += 1\n"
    "    left = heapq.heappop(waiting)\n    if i == len(jobs) or now + left <= jobs[i][0]:\n        now += left\n        total += now\n    else:\n        heapq.heappush(waiting, left - (jobs[i][0] - now))\n        now = jobs[i][0]\n\nprint(total)\nEOF\n"
    "python3 /root/algo/preempt_cpu.py < /root/algo/preempt_cpu_example.txt\n\n"
    "# 남은 시간이 짧은 작업을 먼저 끝내야 뒤의 작업들이 덜 기다린다(바꿔 놓으면 합이 늘거나 같음). 그래서 도착 때마다 가장 짧은 것으로 갈아탄다\n"
    "# 멈춘 작업은 남은 시간으로 다시 힙에 들어간다. 도착마다 많아야 한 번 멈추므로 힙 연산은 O(N) 번, 전체 O(N log N)")

lab(VAL, '겹치지 않게 고른 예약의 점수 합 최대',
    '`window_value.py` 의 입력은 줄마다 점검 창 예약 요청 `이름 시작 끝 점수` 입니다(정수, 반열린 구간 `[시작, 끝)`, 시작 < 끝, 점수 1 이상). 점검 장비가 하나뿐이라 고른 예약끼리는 겹치면 안 됩니다(끝과 시작이 맞닿는 것은 괜찮음).\n\n'
    '겹치지 않게 고른 예약의 점수 합 중 **가장 큰 값**을 출력하세요. 입력이 비어 있으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `14` 입니다(r2 + r3 + r4 = 4 + 4 + 6. 끝나는 시각순으로 겹치지 않게 고르면 r2 + r3 + r5 + r6 = 13).',
    '끝나는 시각순으로 정렬하고, 앞에서부터 "여기까지 예약 중에서 고른 최선" 을 표에 채웁니다. i 번째 예약은 고르지 않으면 바로 앞 칸의 값, 고르면 **시작 시각 이하에 끝나는 마지막 예약까지의 최선 + 점수** 입니다. '
    '그 마지막 예약은 끝 시각 목록에서 이진 탐색으로 찾으세요. 예약마다 앞을 모두 훑으면 10만 × 10만 번입니다.',
    "cat > /root/algo/window_value.py <<'EOF'\nimport sys, bisect\n\n"
    "reqs = []\nfor line in sys.stdin.read().split('\\n'):\n    parts = line.split()\n    if len(parts) == 4:\n        reqs.append((int(parts[2]), int(parts[1]), int(parts[3])))\nreqs.sort()\nends = [e for e, _, _ in reqs]\n\n"
    "best = [0] * (len(reqs) + 1)\nfor i, (end, start, score) in enumerate(reqs):\n    j = bisect.bisect_right(ends, start, 0, i)\n    best[i + 1] = max(best[i], best[j] + score)\n\nprint(best[-1])\nEOF\n"
    "python3 /root/algo/window_value.py < /root/algo/window_value_example.txt\n\n"
    "# best[k] = 끝순으로 앞 k 개 예약만 쓸 때의 최선. j 는 '끝 <= 이 예약의 시작' 인 예약 수라 best[j] 와는 겹치지 않는다\n"
    "# 점수가 다르면 끝순 탐욕(개수 최대)이 틀리므로 고른다/안 고른다 둘을 비교하는 표가 필요하다. 정렬과 이진 탐색으로 O(N log N)")

if __name__ == '__main__':
    preview(b)
