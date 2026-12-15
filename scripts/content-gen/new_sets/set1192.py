import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1192: 알고리즘 단원 132(정렬과 Top-K) 실전 심화 실습 — 심화 1176(display 67) 뒤. 코드 편집기 실습만 3개(퀴즈 없음), b.advanced = True.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 4묶음 1190~1199). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기로 /root/algo/<이름>.py 를 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 기존 실습보다 규칙이 많고 입력이 실무 기록에 가깝게: 규칙 3~5개를 함께 지켜야 하고, 정렬·힙이 중심이되 사전 묶기 같은 기법을 이어 쓴다.
# 겹침: 1154 는 튜플 키·nlargest·힙 Top-K, 1155 는 slowest·merge_logs(k 개 병합)·rank·top_per_team·sort_versions,
#   1166 은 running_median·natural_sort·topk_frequent·rank_change, 1176 은 incident_sort(방향 섞임·cmp_to_key)·hist_percentile(누적으로 백분위)·latest_top,
#   1184 는 ticket_queue(지연 삭제)·alert_digest(서비스당 상한 Top-K)·mixed_time_sort(장식-정렬-해제)·backup_split(가장 덜 실린 서버 탐욕),
#   다른 단원의 1151 round_robin(작업 대기열 돌리기)·1178 log_join(두 로그 시각 짝짓기)·1181 room_assign 과도 다르게 잡았다.
#   late_events 는 순서가 어긋나 도착하는 로그를 워터마크(지금까지 가장 늦은 시각 - D)까지만 힙에서 꺼내 내보내고 그보다 늦게 온 기록을 가려내는 스트림 재정렬이다.
#     전체를 한 번 정렬하면 늦은 기록 판정이 달라져 틀리고, 버퍼를 매번 정렬하거나 최솟값을 찾는 풀이는 큰 입력에서 느리다.
#   rollout_batches 는 "AZ 안 순번" 을 먼저 계산해 정렬 키(리전 우선순위, 리전, 순번, AZ)에 넣는 두 단계 정렬로 AZ 를 번갈아 섞고, 리전 경계·카나리·제외 규칙으로 배치를 자른다.
#     1151 round_robin 은 대기열을 돌리는 시뮬레이션이고, 여기는 순번을 키로 쓰는 정렬이 중심이다(규칙 문제라 큰 입력 없음).
#   pareto_configs 는 (지연, 비용) 두 기준에서 밀리지 않는 설정(스카이라인)을 정렬 한 번과 지금까지의 최소 비용으로 고른다. 같은 값 묶음·필터 규칙이 있다.
# 큰 입력 실측(2026-12-15, etude-linux 이미지·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측(etude-linux, --cpus=1, python 3.10): 바른 풀이 큰 입력 0.37초(20만 줄, 받아 둔 줄 약 2.5만, LATE 41860줄), 줄마다 버퍼를 sort 하는 풀이 24.4초, 최솟값을 min 으로 찾아 remove 하는 풀이 timeout 30.
#   bisect.insort 로 정렬된 버퍼를 두고 pop(0) 하는 풀이는 1.0초로 통과한다(정렬 상태를 유지하는 올바른 방법으로 인정, 한도 3초와 거리가 있음). 전체를 한 번 정렬하는 풀이는 LATE 판정이 없어 숨은 입력에서 실패.
LATE = Lab('late_events', r'''
import random, heapq
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    d = int(ls[0])
    heap, out, w, mx, seq = [], [], None, None, 0
    for x in ls[1:]:
        x = x.strip()
        if not x: continue
        t = int(x.split()[0])
        if w is not None and t < w:
            out.append('LATE ' + x); continue
        heapq.heappush(heap, (t, seq, x)); seq += 1
        if mx is None or t > mx: mx = t
        w = mx - d
        while heap and heap[0][0] <= w:
            out.append(heapq.heappop(heap)[2])
    while heap: out.append(heapq.heappop(heap)[2])
    return '\n'.join(out)
def gen(r, n, d, jit, step, far):
    svcs = ['api', 'pay', 'web', 'auth', 'db', 'cdn']
    msgs = ['GET /v1/items 200', 'POST /pay 502', 'login ok', 'slow query 812ms', 'cache miss', 'retry 2']
    rows = []
    for i in range(n):
        e = 1765700000 + i // step
        a = e + r.randint(0, jit) + (r.randint(0, far) if r.random() < 0.05 else 0)
        rows.append((a, i, f'{e} {r.choice(svcs)} {r.choice(msgs)} #{i}'))
    rows.sort()
    return f'{d}\n' + ''.join(x[2] + '\n' for x in rows)
def cases():
    r = random.Random(11921)
    cs = ['', '5\n', '0\n100 a\n', '0\n100 a\n99 b\n100 c\n101 d\n',
          '10\n100 a\n90 b\n89 c\n',
          '3\n50 x first\n50 y second\n53 z\n50 w third\n49 v\n',
          '1000\n300 c\n100 a\n200 b\n',
          '2\n10 a\n14 b\n12 c\n11 d\n13 e\n']
    cs += [gen(r, 30, 4, 6, 1, 10), gen(r, 400, 20, 30, 2, 60), gen(r, 5000, 300, 400, 1, 2000)]
    return cs
def big():
    return gen(random.Random(11922), 200000, 25000, 32000, 1, 40000)
''', '5\n100 api start\n103 web GET /\n101 pay charge\n110 api timeout\n104 db slow query\n105 web GET /health\n112 pay refund\n'
     '110 api retry\n108 db vacuum\n107 web GET /\n', big_limit=3)

# 큰 입력 없음(규칙을 맞히는 문제). 예시만 맞추는 풀이·AZ 를 섞지 않는 풀이·리전을 넘는 배치·카나리를 리전에 넣는 풀이는 숨은 입력에서 실패.
ROLL = Lab('rollout_batches', r'''
import random
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    head = ls[0].split()
    size, pri = int(head[0]), head[1:]
    rank = {g: i for i, g in enumerate(pri)}
    canary, groups = [], {}
    for x in ls[1:]:
        h, reg, az, load, st = x.split()
        if st == 'drain': continue
        if st == 'canary':
            canary.append(h); continue
        groups.setdefault((reg, az), []).append((int(load), h))
    keyed = []
    for (reg, az), hs in groups.items():
        hs.sort()
        for i, (ld, h) in enumerate(hs):
            keyed.append(((rank.get(reg, len(pri)), reg, i, az), reg, h))
    keyed.sort()
    out = []
    if canary:
        out.append('1 canary ' + ' '.join(sorted(canary)))
    cur, cur_reg = [], None
    for _, reg, h in keyed:
        if cur and (reg != cur_reg or len(cur) == size):
            out.append(f'{len(out) + 1} {cur_reg} ' + ' '.join(cur)); cur = []
        cur_reg = reg
        cur.append(h)
    if cur:
        out.append(f'{len(out) + 1} {cur_reg} ' + ' '.join(cur))
    return '\n'.join(out)
def gen(r, n, regs, listed, size):
    allr = ['ap-northeast-2', 'ap-northeast-1', 'us-east-1', 'us-west-2', 'eu-west-1', 'eu-central-1', 'sa-east-1'][:regs]
    pri = r.sample(allr, listed)
    rows = []
    for i in range(n):
        g = r.choice(allr)
        az = g + r.choice('abcd'[:r.randint(1, 4)])
        st = r.choices(['ok', 'drain', 'canary'], [90, 7, 3])[0]
        rows.append(f'{r.choice(["web", "api", "pay", "batch"])}-{i:04d} {g} {az} {r.randint(0, 30)} {st}')
    return f'{size} ' + ' '.join(pri) + '\n' + ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(11923)
    cs = ['', '3 kr\n', '2 kr\nh1 kr kr-a 5 drain\n', '2 kr\nh1 kr kr-a 5 canary\nh2 kr kr-b 1 canary\n',
          '5 kr\nb kr kr-a 1 ok\na kr kr-a 1 ok\nc kr kr-b 0 ok\nd kr kr-b 9 ok\ne kr kr-c 3 ok\n',
          '2 kr\nx us us-a 1 ok\ny jp jp-a 1 ok\nz kr kr-a 1 ok\nw jp jp-a 0 ok\n',
          '3 us kr\nk1 kr kr-a 1 ok\nk2 kr kr-a 2 ok\nk3 kr kr-a 3 ok\nk4 kr kr-a 4 ok\nu1 us us-a 1 ok\nu2 us us-b 1 ok\n',
          '1 kr\nh1 kr kr-a 2 ok\nh2 kr kr-a 1 ok\nc1 kr kr-b 0 canary\nd1 kr kr-b 0 drain\n',
          '4 kr\nh10 kr kr-a 3 ok\nh9 kr kr-a 3 ok\nh2 kr kr-b 3 ok\nh1 kr kr-a 3 ok\n',
          '2 kr\nz kr kr-b 10 ok\ny kr kr-b 1 ok\nx kr kr-a 5 ok\nw kr kr-c 50 ok\nv kr kr-a 2 ok\n']
    cs += [gen(r, 20, 3, 2, 3), gen(r, 200, 5, 3, 7), gen(r, 3000, 7, 4, 25)]
    return cs
''', '3 ap-northeast-2 us-east-1\nweb-01 ap-northeast-2 ap-northeast-2a 40 ok\nweb-02 ap-northeast-2 ap-northeast-2a 15 ok\n'
     'web-03 ap-northeast-2 ap-northeast-2c 30 ok\nweb-04 ap-northeast-2 ap-northeast-2c 30 drain\nweb-05 ap-northeast-2 ap-northeast-2b 70 ok\n'
     'web-06 ap-northeast-2 ap-northeast-2a 15 canary\nweb-07 eu-west-1 eu-west-1a 10 ok\nweb-08 us-east-1 us-east-1a 20 ok\n'
     'web-09 us-east-1 us-east-1b 5 ok\nweb-10 us-east-1 us-east-1a 25 ok\nweb-11 ap-northeast-2 ap-northeast-2c 10 ok\n')

# 실측(etude-linux, --cpus=1, python 3.10): 바른 풀이 큰 입력 0.30초(20만 줄, 답 4175줄), 모든 쌍을 비교하는 풀이와 정렬 뒤 앞쪽을 모두 다시 훑는 풀이는 둘 다 timeout 30
PARETO = Lab('pareto_configs', r'''
import random
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    e = int(ls[0])
    pts = []
    for x in ls[1:]:
        name, lat, cost, err = x.split()
        if int(err) <= e:
            pts.append((int(lat), int(cost), name))
    pts.sort()
    out, best, i = [], None, 0
    while i < len(pts):
        j = i
        while j < len(pts) and pts[j][:2] == pts[i][:2]: j += 1
        if best is None or pts[i][1] < best:
            out += [f'{n} {l} {c}' for l, c, n in pts[i:j]]
            best = pts[i][1]
        i = j
    return '\n'.join(out)
def gen(r, n, lat_hi, k, noise, err_hi, e):
    rows = []
    for i in range(n):
        lat = r.randint(1, lat_hi)
        cost = k // lat + r.randint(0, noise)
        rows.append(f'cfg-{i:06d} {lat} {cost} {r.randint(0, err_hi)}')
    return f'{e}\n' + ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(11925)
    cs = ['', '3\n', '0\na 10 10 1\n', '5\na 10 10 0\n',
          '5\na 10 10 0\nb 10 10 2\nc 10 11 0\nd 11 10 0\n',
          '0\na 5 100 0\nb 6 90 0\nc 6 95 0\nd 7 90 0\ne 4 200 1\nf 9 50 0\n',
          '1\nz 3 3 0\ny 3 3 0\nx 2 4 1\nw 4 2 0\nv 1 9 2\nu 4 2 1\n',
          '2\np 100 5 0\nq 50 50 3\nr 50 60 0\ns 1 1000 0\nt 1 1000 0\n']
    cs += [gen(r, 30, 20, 400, 8, 3, 2), gen(r, 500, 200, 20000, 30, 5, 3), gen(r, 5000, 3000, 10 ** 6, 400, 9, 6)]
    return cs
def big():
    return gen(random.Random(11926), 200000, 50000, 5 * 10 ** 8, 3000, 20, 15)
''', '3\nm5.large 120 96 0\nc6.large 85 110 1\nr6.small 85 110 0\nt3.micro 300 12 0\nc6.xlarge 40 220 5\nm6.large 120 96 2\n'
     'c7.large 60 150 0\nt3.small 300 20 0\nm5.xlarge 70 190 0\n', big_limit=3)

b = SetBuilder(1192, '정렬과 Top-K 실전: 늦게 도착한 로그 재정렬, AZ 를 섞는 배포 배치, 지연과 비용 모두 밀리지 않는 설정',
               '정렬과 힙을 실무에 가까운 규칙 여러 개와 함께 씁니다. 편집기에 파이썬 코드를 써서 순서가 어긋나 도착하는 로그를 허용 지연까지만 기다려 시각순으로 내보내고 '
               '너무 늦게 온 기록을 가려내고, 리전 우선순위와 AZ 를 번갈아 섞어 배포 배치를 나누고, 부하 시험 결과에서 지연과 비용 어느 쪽으로도 밀리지 않는 설정만 골라, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 132, 68, '🗂️',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1192)
b.advanced = True
b.use_case = '늦게 도착하는 로그 스트림, AZ 를 고르게 섞어야 하는 순차 배포, 여러 기준을 함께 따지는 설정 고르기처럼 규칙이 겹치는 실무 데이터를 정렬과 힙으로 정확하고 빠르게 처리할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(LATE, '늦게 도착한 로그를 허용 지연까지만 기다려 내보내기',
    '`late_events.py` 의 입력 첫 줄은 허용 지연 D(초), 다음 줄부터 **도착한 순서대로** 로그 `시각 내용` 입니다(시각은 정수 초, 내용에는 공백이 있을 수 있음). '
    '수집기는 로그를 시각순으로 다시 맞춰 내보내되, 끝없이 기다릴 수는 없어 **워터마크**를 둡니다. 줄마다 다음을 차례로 하세요.\n\n'
    '- 워터마크 W 는 "지금까지 받아 둔 로그 중 가장 늦은 시각 - D" 입니다. 첫 로그를 받기 전에는 W 가 없습니다.\n'
    '- 새 로그의 시각이 **W 보다 작으면** 너무 늦은 기록입니다. 받아 두지 않고 바로 `LATE 원래 줄` 을 출력합니다(W 는 그대로).\n'
    '- 아니면 받아 두고 W 를 다시 계산한 뒤, 받아 둔 로그 중 시각이 **W 이하**인 것을 모두 시각순으로 출력합니다. 시각이 같으면 **먼저 도착한 것**이 먼저입니다.\n'
    '- 입력이 끝나면 남은 로그를 같은 순서로 모두 출력합니다.\n\n'
    '내보내는 로그는 원래 줄 그대로 출력합니다.\n\n'
    '예시 입력(D=5)의 답은 `100 api start`, `101 pay charge`, `103 web GET /`, `LATE 104 db slow query`, `105 web GET /health`, `107 web GET /`, `108 db vacuum`, `110 api timeout`, `110 api retry`, `112 pay refund` 입니다'
    '(110 이 오면 W=105 라 105 이하 세 줄이 나가고, 다음 104 는 105 보다 작아 LATE. 105 는 W 와 같아 받자마자 나감. 110 두 줄은 도착 순서).',
    '받아 둔 로그 중 **가장 이른 것**을 계속 꺼내야 하므로 `(시각, 도착 번호, 줄)` 을 힙에 넣으세요. 도착 번호가 같은 시각의 순서를 정합니다. '
    'W 가 올라갈 때마다 힙 맨 위가 W 이하인 동안 꺼내 출력합니다. 받아 둔 목록을 줄마다 정렬하거나 최솟값을 처음부터 찾으면, D 가 커서 수만 줄이 쌓이는 큰 입력에서 시간이 모자랍니다. '
    '전체를 한 번에 정렬해서는 LATE 판정을 할 수 없습니다.',
    "cat > /root/algo/late_events.py <<'EOF'\nimport sys, heapq\n\nlines = sys.stdin.read().split('\\n')\n"
    "if lines[0].strip():\n    d = int(lines[0])\n    buf = []\n    wm = None\n    latest = None\n    out = []\n"
    "    for n, line in enumerate(lines[1:]):\n        line = line.strip()\n        if not line:\n            continue\n        t = int(line.split()[0])\n"
    "        if wm is not None and t < wm:\n            out.append('LATE ' + line)\n            continue\n"
    "        heapq.heappush(buf, (t, n, line))\n        latest = t if latest is None else max(latest, t)\n        wm = latest - d\n"
    "        while buf and buf[0][0] <= wm:\n            out.append(heapq.heappop(buf)[2])\n"
    "    while buf:\n        out.append(heapq.heappop(buf)[2])\n    print('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/late_events.py < /root/algo/late_events_example.txt\n\n"
    "# 줄마다 push 한 번, 내보내는 줄마다 pop 한 번이라 O(N log B) (B 는 받아 둔 줄 수). 도착 번호 n 이 같은 시각의 순서를 정하고, 줄 문자열끼리 비교되는 일도 막는다\n"
    "# 스트림 처리 엔진(Flink, Beam 등)의 이벤트 시각 워터마크와 같은 생각이다. D 를 키우면 LATE 가 줄지만 받아 두는 줄과 내보내기 지연이 늘어난다")

lab(ROLL, '리전 우선순위와 AZ 를 섞어 배포 배치 나누기',
    '`rollout_batches.py` 의 입력 첫 줄은 `배치크기 리전1 리전2 …`(배포할 리전 우선순위, 중복 없음), 다음 줄부터 호스트 `이름 리전 AZ 부하 상태` 입니다. '
    '부하는 정수, 상태는 `ok`, `drain`, `canary` 중 하나이고 이름은 서로 다릅니다. 배포 배치를 다음 규칙으로 나눠 출력하세요.\n\n'
    '- `drain` 호스트는 배포하지 않습니다.\n'
    '- `canary` 호스트는 리전과 관계없이 모두 **첫 배치** 하나에 이름순으로 넣습니다(배치 크기 제한 없음, 리전 자리에 `canary`). 카나리가 없으면 이 배치는 없습니다.\n'
    '- 나머지는 리전 순서대로 배포합니다. 첫 줄에 있는 리전이 그 순서대로 먼저, 없는 리전은 그 뒤에 리전 이름순입니다.\n'
    '- 한 리전 안에서는 AZ 마다 호스트를 **부하가 작은 것부터**(같으면 이름순) 줄 세운 뒤, AZ 이름순으로 **한 대씩 번갈아** 뽑습니다(각 AZ 의 첫째, 각 AZ 의 둘째, …, 다 쓴 AZ 는 건너뜀).\n'
    '- 이 순서대로 배치 크기만큼 묶되, **한 배치에 두 리전이 섞이지 않게** 리전이 바뀌면 새 배치를 시작합니다.\n\n'
    '배치마다 `번호 리전 호스트…` 로 한 줄씩 출력하세요(번호는 1부터).\n\n'
    '예시 입력의 답은 `1 canary web-06`, `2 ap-northeast-2 web-02 web-05 web-11`, `3 ap-northeast-2 web-01 web-03`, `4 us-east-1 web-08 web-09 web-10`, `5 eu-west-1 web-07` 입니다'
    '(ap-northeast-2 는 a·b·c 의 첫째 web-02·web-05·web-11, 둘째 web-01·web-03. web-04 는 drain, 첫 줄에 없는 eu-west-1 은 맨 뒤).',
    '"번갈아 뽑기" 를 직접 돌리지 않아도 됩니다. AZ 마다 정렬한 뒤 각 호스트에 **AZ 안 순번**(0, 1, 2…)을 붙이면, 전체 순서는 키 `(리전 우선순위, 리전 이름, 순번, AZ)` 로 정렬한 것과 같습니다. '
    '첫 줄에 없는 리전의 우선순위는 목록 길이로 두면 뒤로 갑니다. 배치는 그 순서를 훑으며 "리전이 바뀌었거나 배치가 찼으면" 새로 시작합니다.',
    "cat > /root/algo/rollout_batches.py <<'EOF'\nimport sys\nfrom collections import defaultdict\n\n"
    "lines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nif lines:\n    first = lines[0].split()\n    size = int(first[0])\n"
    "    order = {g: i for i, g in enumerate(first[1:])}\n    canary = []\n    by_az = defaultdict(list)\n"
    "    for line in lines[1:]:\n        host, region, az, load, state = line.split()\n        if state == 'canary':\n            canary.append(host)\n"
    "        elif state == 'ok':\n            by_az[region, az].append((int(load), host))\n"
    "    seq = []\n    for (region, az), hosts in by_az.items():\n        hosts.sort()\n        for turn, (_, host) in enumerate(hosts):\n"
    "            seq.append((order.get(region, len(order)), region, turn, az, host))\n    seq.sort()\n"
    "    batches = []\n    if canary:\n        batches.append(('canary', sorted(canary)))\n"
    "    for _, region, _, _, host in seq:\n        if batches and batches[-1][0] == region and len(batches[-1][1]) < size:\n            batches[-1][1].append(host)\n"
    "        else:\n            batches.append((region, [host]))\n"
    "    for no, (region, hosts) in enumerate(batches, 1):\n        print(no, region, ' '.join(hosts))\nEOF\n"
    "python3 /root/algo/rollout_batches.py < /root/algo/rollout_batches_example.txt\n\n"
    "# AZ 안 순번을 키에 넣는 것이 핵심: 같은 순번끼리 AZ 이름순으로 모이므로 정렬 한 번이 '한 대씩 번갈아 뽑기' 가 된다\n"
    "# 카나리 배치의 이름이 'canary' 라 리전 이름과 겹치지 않는다는 가정이다. 한 AZ 가 통째로 장애가 나도 한 배치에 그 AZ 가 몰려 있지 않게 하려는 규칙이다")

lab(PARETO, '지연과 비용 어느 쪽으로도 밀리지 않는 설정 고르기',
    '`pareto_configs.py` 의 입력 첫 줄은 허용 오류 수 E, 다음 줄부터 부하 시험 결과 `설정이름 지연ms 비용 오류수` 입니다(모두 정수, 이름은 서로 다름). '
    '결정권자에게 보여 줄 후보를 다음 규칙으로 골라 출력하세요.\n\n'
    '- 오류 수가 E 보다 많은 설정은 뺍니다.\n'
    '- 남은 설정 중 A 가 B 를 **누른다**는 것은 A 의 지연이 B 이하이고 비용도 B 이하이며, 둘 중 하나는 **더 작다**는 뜻입니다. 다른 설정에 눌리는 설정은 뺍니다.\n'
    '- 지연과 비용이 둘 다 같은 설정끼리는 서로 누르지 않습니다(함께 남거나 함께 빠짐).\n\n'
    '남은 설정을 `이름 지연 비용` 으로 **지연이 작은 것부터**, 같으면 비용, 그다음 이름순으로 출력하세요.\n\n'
    '예시 입력(E=3)의 답은 `c7.large 60 150`, `c6.large 85 110`, `r6.small 85 110`, `m5.large 120 96`, `m6.large 120 96`, `t3.micro 300 12` 입니다'
    '(c6.xlarge 는 오류 5 로 빠지고, m5.xlarge 는 c7.large 에, t3.small 은 t3.micro 에 눌림. 값이 같은 두 쌍은 함께 남음).',
    '모든 쌍을 비교하면 20만 개에서 200억 번입니다. `(지연, 비용)` 으로 정렬하면, 어떤 설정을 누를 수 있는 것은 **정렬에서 앞에 있고 값이 다른** 설정뿐입니다. '
    '그래서 앞쪽 설정들의 최소 비용만 들고 훑으면 됩니다: 지금 비용이 그 최소보다 **작을 때만** 남깁니다. 값이 같은 설정은 한 묶음으로 같이 판정한 뒤 최소 비용을 고치세요.',
    "cat > /root/algo/pareto_configs.py <<'EOF'\nimport sys\nfrom itertools import groupby\n\n"
    "lines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nif lines:\n    max_err = int(lines[0])\n    rows = []\n"
    "    for line in lines[1:]:\n        name, lat, cost, err = line.split()\n        if int(err) <= max_err:\n            rows.append((int(lat), int(cost), name))\n"
    "    rows.sort()\n    cheapest = float('inf')\n    keep = []\n"
    "    for (lat, cost), same in groupby(rows, key=lambda r: r[:2]):\n        if cost < cheapest:\n            keep += [f'{name} {lat} {cost}' for _, _, name in same]\n            cheapest = cost\n"
    "    print('\\n'.join(keep))\nEOF\n"
    "python3 /root/algo/pareto_configs.py < /root/algo/pareto_configs_example.txt\n\n"
    "# 정렬 O(N log N) + 한 번 훑기. 앞에 있는 다른 값의 설정은 지연이 더 작거나(같으면 비용이 더 작음), 그중 비용이 지금 이하인 것이 있으면 눌린다\n"
    "# < 대신 <= 를 쓰면 앞 묶음과 비용만 같고 지연이 더 큰 설정이 잘못 남는다. 값이 완전히 같은 설정은 groupby 한 묶음이라 함께 판정된다\n"
    "# 기준이 세 개 이상이면 이렇게 한 줄로 훑을 수 없어 더 복잡한 방법이 필요하다")

if __name__ == '__main__':
    preview(b)
