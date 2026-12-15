import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1184: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 3 — 1166(display 65) 뒤, 심화 1176(67) 앞. 코드 편집기 실습만 4개(퀴즈 없음), set1166 과 같은 모양.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 3묶음 1182~1189). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1154 는 튜플 키·nlargest·힙 Top-K, 1155 는 slowest·merge_logs(k 개 병합)·rank·top_per_team(팀마다 위 3명)·sort_versions,
#   1166 은 running_median·natural_sort·topk_frequent·rank_change, 1176 은 incident_sort(방향 섞임·cmp_to_key)·hist_percentile·latest_top,
#   1179 prio_sched 는 우선순위가 바뀌지 않는 작업 대기열, 1181 room_assign 은 시각으로 비는 방 고르기.
#   여기서는 우선순위가 바뀌고 취소되는 대기열(힙에 옛 항목을 남겨 두고 꺼낼 때 버리는 지연 삭제), 같은 경보를 하나로 줄이고 서비스당 상한을 둔 전체 Top-K,
#   형식·시간대가 섞인 시각을 한 번만 계산해 정렬하기(장식-정렬-해제), 큰 작업부터 가장 덜 실린 서버에 나누기(정렬 순서가 결과를 바꾸는 탐욕)를 다룬다.
#   제안 소재 중 '정렬된 로그 스트림 병합 + 중복 제거' 는 1155 merge_logs 와 기법이 같아 뺐다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.41초(티켓 5만 장으로 시작, 명령 18만 개, next 약 5만 번), next 마다 대기 티켓 전체에서 min 을 찾는 풀이와 set·close 때 heap.remove 후 heapify 하는 풀이는 둘 다 timeout 30
TQ = Lab('ticket_queue', r'''
import random, heapq
def solve(inp):
    cur, seq, pq, out, n = {}, {}, [], [], 0
    for line in inp.split('\n'):
        p = line.split()
        if not p: continue
        if p[0] == 'open':
            n += 1; cur[p[1]] = int(p[2]); seq[p[1]] = n
            heapq.heappush(pq, (int(p[2]), n, p[1]))
        elif p[0] == 'set':
            if p[1] in cur:
                cur[p[1]] = int(p[2]); heapq.heappush(pq, (int(p[2]), seq[p[1]], p[1]))
        elif p[0] == 'close':
            cur.pop(p[1], None)
        elif p[0] == 'next':
            while pq and cur.get(pq[0][2]) != pq[0][0]:
                heapq.heappop(pq)
            if pq:
                pr, _, t = heapq.heappop(pq); del cur[t]
                out.append(f'{t} {pr}')
            else:
                out.append('idle')
    return '\n'.join(out)
def gen(r, start, ops, pri):
    lines, ids = [], []
    def op():
        x = r.random()
        if x < 0.25 or not ids:
            t = f'T{len(ids):06d}'; ids.append(t); return f'open {t} {r.randint(1, pri)}'
        if x < 0.6: return f'set {r.choice(ids)} {r.randint(1, pri)}'
        if x < 0.7: return f'close {r.choice(ids)}'
        return 'next'
    for _ in range(start):
        t = f'T{len(ids):06d}'; ids.append(t); lines.append(f'open {t} {r.randint(1, pri)}')
    lines += [op() for _ in range(ops)]
    return '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11841)
    cs = ['', 'next\n', 'open A 5\nnext\nnext\n', 'open A 2\nopen B 2\nopen C 1\nnext\nnext\nnext\n',
          'open A 3\nset A 1\nset A 3\nnext\nnext\n',
          'open A 1\nclose A\nset A 0\nnext\n',
          'open A 1\nnext\nset A 0\nopen B 9\nnext\n',
          'open B 4\nopen A 4\nset B 4\nnext\n',
          'open X 5\nopen Y 5\nset X 1\nset X 5\nnext\nclose Q\nnext\nnext\n']
    cs += [gen(r, 5, 40, 4), gen(r, 300, 3000, 20)]
    return cs
def big():
    return gen(random.Random(11842), 50000, 180000, 1000)
''', 'open T1 3\nopen T2 2\nopen T3 2\nset T1 1\nnext\nclose T2\nopen T4 1\nset T4 4\nnext\nset T1 0\nopen T5 4\nnext\nnext\nnext\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.36초(기록 20만, 서로 다른 경보 약 4.9만, K=3000, M=2), 고를 때마다 남은 경보에서 min 을 찾아 지우는 풀이는 timeout 30
AD = Lab('alert_digest', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    k, m = map(int, ls[0].split())
    best = {}
    for line in ls[1:]:
        p = line.split()
        if not p: continue
        t, s, a, v = int(p[0]), p[1], p[2], int(p[3])
        o = best.get((s, a))
        if o is None or v > o[0] or (v == o[0] and t < o[1]):
            best[(s, a)] = (v, t)
    rows = sorted(((-v, t, s, a) for (s, a), (v, t) in best.items()))
    used, out = {}, []
    for nv, t, s, a in rows:
        if len(out) == k: break
        if used.get(s, 0) == m: continue
        used[s] = used.get(s, 0) + 1
        out.append(f'{s} {a} {-nv} {t}')
    return '\n'.join(out)
def gen(r, n, svc, names, k, m, sev):
    S = [f'svc{i:04d}' for i in range(svc)]
    A = ['cpu', 'mem', 'disk', 'latency', 'errors', 'conn', 'oom', '5xx', 'queue', 'cert'][:names] + [f'chk{i}' for i in range(max(0, names - 10))]
    w = [1 / (i + 1) for i in range(svc)]
    rows = [f'{r.randint(0, 86400)} {s} {r.choice(A)} {r.randint(1, sev)}' for s in r.choices(S, weights=w, k=n)]
    return f'{k} {m}\n' + '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11843)
    cs = ['', '3 1\n', '1 1\n5 api cpu 2\n', '3 2\n10 api cpu 2\n5 api cpu 2\n7 api cpu 1\n',
          '3 1\n1 a x 5\n2 a y 5\n3 b x 1\n', '5 5\n1 b x 3\n1 a x 3\n1 a w 3\n',
          '2 2\n9 db disk 4\n3 db disk 2\n8 db conn 4\n', '10 1\n1 a x 1\n2 a y 9\n3 b z 2\n']
    cs += [gen(r, 40, 5, 4, 6, 2, 3), gen(r, 3000, 60, 10, 50, 3, 9)]
    return cs
def big():
    return gen(random.Random(11844), 200000, 4000, 30, 3000, 2, 9)
''', '5 2\n100 api latency 3\n105 db disk 5\n110 api errors 5\n120 api latency 5\n130 api cpu 4\n90 db conn 4\n140 web 5xx 4\n150 db disk 5\n160 api errors 2\n170 cache evict 1\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.24초(10만 줄), key= 에 strptime·fromisoformat 을 쓴 풀이도 0.53초, cmp_to_key 안에서 손으로 해석하는 풀이 19.7초, strptime 으로 해석하는 풀이 timeout 30
MT = Lab('mixed_time_sort', r'''
import random, calendar
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def epoch(tok):
    if tok[0] == '@': return int(tok[1:])
    if tok[0] == '[':
        d, mo, y, hh, mm, ss = int(tok[1:3]), MON[tok[4:7]], int(tok[8:12]), int(tok[13:15]), int(tok[16:18]), int(tok[19:21])
        off = tok[22:27]
    else:
        y, mo, d, hh, mm, ss = int(tok[0:4]), int(tok[5:7]), int(tok[8:10]), int(tok[11:13]), int(tok[14:16]), int(tok[17:19])
        off = tok[19:].replace(':', '')
        if off == 'Z': off = '+0000'
    sec = (int(off[1:3]) * 60 + int(off[3:5])) * 60
    return calendar.timegm((y, mo, d, hh, mm, ss)) - (sec if off[0] == '+' else -sec)
def head(line):
    return line[:line.index(']') + 1] if line[0] == '[' else line.split()[0]
def solve(inp):
    rows = [l.rstrip() for l in inp.split('\n') if l.strip()]
    return '\n'.join(sorted(rows, key=lambda l: epoch(head(l))))
OFFS = [('Z', '+0000'), ('+09:00', '+0900'), ('-05:00', '-0500'), ('+05:30', '+0530'), ('+00:00', '+0000'), ('-08:00', '-0800'), ('-03:30', '-0330')]
def fmt(r, e):
    k = r.randint(0, 2)
    if k == 0: return f'@{e}'
    iso, ap = r.choice(OFFS)
    sec = (int(ap[1:3]) * 60 + int(ap[3:5])) * 60 * (1 if ap[0] == '+' else -1)
    import time
    t = time.gmtime(e + sec)
    if k == 1:
        return f'{t.tm_year:04d}-{t.tm_mon:02d}-{t.tm_mday:02d}T{t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d}{iso}'
    m = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[t.tm_mon - 1]
    return f'[{t.tm_mday:02d}/{m}/{t.tm_year:04d}:{t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d} {ap}]'
def gen(r, n, lo, hi):
    W = ['web1 GET /', 'api POST /login', 'batch start', 'db slow query', 'lb reload', 'cron job done', 'gw sync']
    return ''.join(f'{fmt(r, r.randint(lo, hi))} {r.choice(W)} #{i}\n' for i in range(n))
def cases():
    r = random.Random(11845)
    cs = ['', '@100 a\n', '@5 b\n@5 a\n@4 c\n',
          '2026-12-15T09:00:00+09:00 kst\n2026-12-15T00:00:00Z utc\n@1797292800 epoch\n[15/Dec/2026:00:00:00 +0000] ap\n',
          '2026-12-31T23:30:00-05:00 ny\n2027-01-01T04:00:00Z utc\n[01/Jan/2027:09:59:59 +0530] in\n',
          '2026-03-01T00:10:00+09:00 a\n2026-02-28T15:05:00Z b\n[28/Feb/2026:23:59:00 -0330] c\n',
          '[09/Dec/2026:10:00:00 +0900] x\n[10/Dec/2026:00:00:00 +0900] y\n[01/Nov/2026:00:00:00 +0000] z\n']
    cs += [gen(r, 50, 1797200000, 1797210000), gen(r, 3000, 1767225600, 1798761599)]
    return cs
def big():
    return gen(random.Random(11846), 100000, 1767225600, 1798761599)
''', '2026-12-15T10:00:05+09:00 web1 login ok\n[15/Dec/2026:01:00:03 +0000] api GET /health\n@1797296404 batch start\n2026-12-14T20:00:05-05:00 us-gw sync\n2026-12-15T01:00:00Z lb reload\n[15/Dec/2026:06:30:01 +0530] in-gw sync\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.49초(서버 3000대, 작업 15만), 작업마다 서버 전체에서 min 을 찾는 풀이는 timeout 30
BS = Lab('backup_split', r'''
import random, heapq
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    load = list(map(int, ls[0].split()))
    cnt = [0] * len(load)
    jobs = []
    for line in ls[1:]:
        p = line.split()
        if p: jobs.append((-int(p[1]), p[0]))
    jobs.sort()
    pq = [(v, i) for i, v in enumerate(load)]
    heapq.heapify(pq)
    for ns, name in jobs:
        v, i = heapq.heappop(pq)
        load[i] = v - ns; cnt[i] += 1
        heapq.heappush(pq, (load[i], i))
    return '\n'.join(f'{i + 1} {load[i]} {cnt[i]}' for i in range(len(load)))
def gen(r, s, n, base, size):
    return (' '.join(str(r.randint(0, base)) for _ in range(s)) + '\n' +
            ''.join(f'job{r.randint(0, 10 ** 6):07d}-{k} {r.randint(1, size)}\n' for k in range(n)))
def cases():
    r = random.Random(11847)
    cs = ['', '5\n', '0\nonly 9\n', '0 0\na 3\nb 3\nc 3\n', '10 0\nx 1\ny 1\n', '4 4 4\nb 2\na 2\nc 5\n',
          '0 0\nb 5\na 5\nc 4\nd 1\n', '3 0 0\nbig 10\nm1 3\nm2 3\nm3 3\nm4 3\n']
    cs += [gen(r, 4, 30, 10, 20), gen(r, 50, 3000, 500, 100)]
    return cs
def big():
    return gen(random.Random(11848), 3000, 150000, 5000, 1000)
''', '0 5 0\na 7\nb 3\nc 3\nd 4\ne 2\nf 6\n', big_limit=3)

b = SetBuilder(1184, '정렬과 힙으로 풀기 3: 바뀌는 우선순위, 서비스당 상한 있는 경보 요약, 형식이 섞인 시각, 백업 나누기',
               '편집기에 파이썬 코드를 써서 정렬·힙 프로그램을 한 단계 실무에 가깝게 씁니다. 우선순위가 바뀌고 취소되는 장애 티켓 대기열에서 가장 급한 것 꺼내기, '
               '같은 경보를 하나로 줄이고 서비스당 상한을 둔 경보 요약, 형식과 시간대가 섞인 로그 시각 정렬, 큰 백업부터 가장 덜 실린 서버에 나누기를 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 132, 66, '📊',
               [{"title": "Python 문서: heapq (Priority Queue Implementation Notes)", "url": "https://docs.python.org/3/library/heapq.html#priority-queue-implementation-notes"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1184)
b.use_case = '우선순위가 수시로 바뀌는 대기열, 규칙이 여러 개 붙은 Top-K 요약, 형식이 제각각인 로그 시각, 작업 분배처럼 정렬과 힙이 실제로 쓰이는 일을 큰 데이터에서도 바로 처리할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(TQ, '우선순위가 바뀌는 장애 티켓 대기열',
    '`ticket_queue.py` 의 입력은 줄마다 명령 하나입니다. 우선순위는 정수이고 **작을수록 급합니다**.\n\n'
    '- `open ID P` — 새 티켓을 우선순위 P 로 대기열에 넣습니다. ID 는 다시 쓰이지 않습니다.\n'
    '- `set ID P` — 대기 중인 티켓의 우선순위를 P 로 바꿉니다. 대기 중이 아니면(없거나, 닫혔거나, 이미 배정됨) 무시합니다.\n'
    '- `close ID` — 대기 중인 티켓을 대기열에서 뺍니다. 대기 중이 아니면 무시합니다.\n'
    '- `next` — 대기 중인 티켓 중 가장 급한 것을 담당자에게 배정하고(대기열에서 빠짐) `ID 우선순위` 를 출력합니다. 우선순위가 같으면 **먼저 open 된 티켓**이 먼저입니다(우선순위를 바꿔도 접수 순서는 그대로). 대기 중인 티켓이 없으면 `idle` 을 출력합니다.\n\n'
    '예시 입력의 답은 `T1 1`, `T3 2`, `T4 4`, `T5 4`, `idle` 입니다(T2 는 닫혔고, T4 는 4 로 바뀌어 T3 뒤로 밀리며, 배정된 T1 을 다시 set 한 줄은 무시).',
    '힙에서 항목을 찾아 고치거나 지우는 일은 느리니, 우선순위가 바뀌면 **새 항목을 하나 더 넣고** 옛 항목은 그대로 두세요. 티켓마다 지금 우선순위를 사전에 적어 두고, '
    '`next` 에서 힙 맨 위가 지금 상태와 맞지 않으면(사전에 없거나 우선순위가 다르면) 버리고 다음을 봅니다. 동점 규칙은 `(우선순위, 접수 번호, ID)` 튜플로 맞습니다. '
    '`next` 마다 대기 중인 티켓 전체에서 가장 급한 것을 찾으면, 수만 장이 쌓인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/ticket_queue.py <<'EOF'\nimport sys, heapq\n\nprio = {}    # 대기 중인 티켓 -> 지금 우선순위\norder = {}   # 티켓 -> 접수 번호\nheap = []\nout = []\n"
    "for line in sys.stdin:\n    p = line.split()\n    if not p:\n        continue\n    cmd = p[0]\n"
    "    if cmd == 'open':\n        order[p[1]] = len(order)\n        prio[p[1]] = int(p[2])\n        heapq.heappush(heap, (int(p[2]), order[p[1]], p[1]))\n"
    "    elif cmd == 'set' and p[1] in prio:\n        prio[p[1]] = int(p[2])\n        heapq.heappush(heap, (int(p[2]), order[p[1]], p[1]))\n"
    "    elif cmd == 'close':\n        prio.pop(p[1], None)\n"
    "    elif cmd == 'next':\n        while heap and prio.get(heap[0][2]) != heap[0][0]:\n            heapq.heappop(heap)   # 옛 우선순위이거나 이미 빠진 티켓\n"
    "        if heap:\n            pr, _, tid = heapq.heappop(heap)\n            del prio[tid]\n            out.append(f'{tid} {pr}')\n        else:\n            out.append('idle')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/ticket_queue.py < /root/algo/ticket_queue_example.txt\n\n"
    "# 지연 삭제: 바꾸기·지우기는 O(1)(사전만 고침), 옛 항목은 맨 위에 올라왔을 때 버린다. 항목은 명령 수만큼만 생기니 전체 O(명령 수 · log)\n"
    "# A→B→A 로 되돌린 티켓은 같은 항목이 둘 생기지만, 하나를 배정하면 사전에서 빠지므로 남은 하나는 버려진다")

lab(AD, '서비스당 상한이 있는 경보 요약',
    '`alert_digest.py` 의 입력 첫 줄은 `K M`, 다음 줄부터 경보 기록 `시각 서비스 경보이름 심각도`(시각·심각도는 정수, 줄은 시각순이 아님)입니다. 요약에 넣을 경보를 다음 규칙으로 고르세요.\n\n'
    '1. 같은 `(서비스, 경보이름)` 은 하나로 줄입니다. 심각도가 가장 높은 기록, 같으면 **시각이 가장 이른** 기록을 남깁니다.\n'
    '2. 남은 경보를 심각도가 높은 순, 같으면 시각이 이른 순, 그래도 같으면 서비스·경보이름 문자열순으로 늘어놓습니다.\n'
    '3. 앞에서부터 고르되 **한 서비스에서 M 개까지만** 고르고(넘치면 건너뜀), K 개를 고르면 멈춥니다. 모자라면 고른 만큼만 출력합니다.\n\n'
    '고른 순서대로 `서비스 경보이름 심각도 시각` 을 한 줄씩 출력하세요. 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력(K=5, M=2)의 답은 `db disk 5 105`, `api errors 5 110`, `api latency 5 120`, `db conn 4 90`, `web 5xx 4 140` 입니다(api cpu 는 api 가 이미 2개라 건너뜀).',
    '먼저 `(서비스, 경보이름)` 을 키로 하는 사전에 가장 나은 `(심각도, 시각)` 만 남기세요. 그다음 `(-심각도, 시각, 서비스, 경보이름)` 으로 **한 번만** 정렬하고, 서비스별 개수를 세며 앞에서부터 훑으면 됩니다. '
    '하나 고를 때마다 남은 경보 전체에서 가장 나은 것을 다시 찾거나, 기록마다 지금까지 모은 목록을 처음부터 뒤져 같은 경보를 찾으면 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/alert_digest.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nif lines[0].strip():\n    k, m = map(int, lines[0].split())\n    best = {}\n"
    "    for line in lines[1:]:\n        p = line.split()\n        if not p:\n            continue\n        t, svc, name, sev = int(p[0]), p[1], p[2], int(p[3])\n"
    "        key = (svc, name)\n        if key not in best or (-sev, t) < (-best[key][0], best[key][1]):\n            best[key] = (sev, t)\n"
    "    order = sorted(best.items(), key=lambda kv: (-kv[1][0], kv[1][1], kv[0][0], kv[0][1]))\n"
    "    per_svc = {}\n    picked = 0\n    for (svc, name), (sev, t) in order:\n        if picked == k:\n            break\n        if per_svc.get(svc, 0) == m:\n            continue\n"
    "        per_svc[svc] = per_svc.get(svc, 0) + 1\n        picked += 1\n        print(svc, name, sev, t)\nEOF\n"
    "python3 /root/algo/alert_digest.py < /root/algo/alert_digest_example.txt\n\n"
    "# 줄이기 O(N) + 정렬 O(U log U) + 훑기 O(U) (U = 서로 다른 경보 수). 상한 때문에 건너뛴 경보는 다시 보지 않는다\n"
    "# 서비스마다 위 M 개만 먼저 뽑고 그 안에서 전체 위 K 개를 골라도 같은 답이 나온다(상한을 넘는 경보는 어차피 뽑히지 않으므로)")

lab(MT, '형식과 시간대가 섞인 로그 시각 정렬',
    '`mixed_time_sort.py` 의 입력은 여러 시스템에서 모은 로그 줄입니다. 줄마다 맨 앞이 시각이고, 시각은 세 형식 중 하나입니다.\n\n'
    '- ISO: `2026-12-15T10:00:05+09:00` — 끝이 `Z`(UTC) 이거나 `+HH:MM`/`-HH:MM` 시차\n'
    '- 웹 서버: `[15/Dec/2026:10:00:05 +0900]` — 월은 영어 세 글자(Jan … Dec), 시차는 `+HHMM`/`-HHMM`\n'
    '- 유닉스 초: `@1797296404`\n\n'
    '줄을 **실제 시각순**(UTC 로 바꿨을 때 이른 순)으로 정렬해 원래 모양 그대로 출력하세요. 실제 시각이 같으면 **입력 순서**를 지킵니다. 시차는 `+05:30` 처럼 분 단위일 수 있습니다.\n\n'
    '예시 입력의 답은 `2026-12-15T01:00:00Z …`, `[15/Dec/2026:06:30:01 +0530] …`, `[15/Dec/2026:01:00:03 +0000] …`, `@1797296404 …`, `2026-12-15T10:00:05+09:00 …`, `2026-12-14T20:00:05-05:00 …` 순입니다(UTC 로 01:00:00, 01:00:01, 01:00:03, 01:00:04, 그리고 01:00:05 가 둘이라 입력 순서대로).',
    '줄마다 시각을 **한 번만** 유닉스 초로 바꿔 `sorted(줄들, key=...)` 에 넘기세요. 파이썬 정렬은 안정 정렬이라 같은 시각은 입력 순서가 지켜집니다. '
    '시차가 `+09:00` 이면 그 시각에서 9시간을 빼야 UTC 입니다. `calendar.timegm(연, 월, 일, 시, 분, 초 튜플)` 이 UTC 기준 초를 줍니다. '
    '비교 함수(`cmp_to_key`) 안에서 매번 두 줄을 다시 해석하면 해석 횟수가 줄 수 × log 배로 늘어 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/mixed_time_sort.py <<'EOF'\nimport sys, calendar\n\nMONTHS = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}\n\n"
    "def offset_sec(z):\n    z = z.replace(':', '')\n    if z == 'Z':\n        return 0\n    s = int(z[1:3]) * 3600 + int(z[3:5]) * 60\n    return s if z[0] == '+' else -s\n\n"
    "def to_epoch(line):\n    if line[0] == '@':\n        return int(line[1:].split()[0])\n"
    "    if line[0] == '[':\n        # [15/Dec/2026:10:00:05 +0900]\n        day, mon, rest = line[1:3], line[4:7], line[8:]\n        y, hh, mm, ss = rest[0:4], rest[5:7], rest[8:10], rest[11:13]\n"
    "        local = calendar.timegm((int(y), MONTHS[mon], int(day), int(hh), int(mm), int(ss)))\n        return local - offset_sec(rest[14:19])\n"
    "    tok = line.split()[0]   # 2026-12-15T10:00:05+09:00\n    local = calendar.timegm((int(tok[0:4]), int(tok[5:7]), int(tok[8:10]), int(tok[11:13]), int(tok[14:16]), int(tok[17:19])))\n"
    "    return local - offset_sec(tok[19:])\n\n"
    "rows = [l.rstrip('\\n') for l in sys.stdin if l.strip()]\nprint('\\n'.join(sorted(rows, key=to_epoch)))\nEOF\n"
    "python3 /root/algo/mixed_time_sort.py < /root/algo/mixed_time_sort_example.txt\n\n"
    "# key= 는 줄마다 키를 한 번 계산해 (키, 줄) 로 꾸민 뒤 정렬하고 줄만 돌려준다(장식-정렬-해제). 해석 N 번 + 비교 N log N 번\n"
    "# 문자열 그대로 정렬하면 형식이 달라서, 시차를 빼먹으면 +09:00 과 Z 가 9시간 어긋나서 틀린다")

lab(BS, '큰 백업부터 가장 덜 실린 서버에 나누기',
    '`backup_split.py` 의 입력 첫 줄은 백업 서버들의 현재 부하(공백으로 나눈 정수, 서버 번호는 1 부터 차례로), 다음 줄부터 오늘 밤 백업 작업 `이름 크기` 입니다.\n\n'
    '작업을 **크기가 큰 것부터**(같으면 이름 문자열순) 하나씩, 그 시점에 **부하가 가장 작은 서버**(같으면 번호가 작은 서버)에 배정합니다. 배정하면 그 서버 부하가 작업 크기만큼 늘어납니다.\n\n'
    '모든 작업을 배정한 뒤 서버 번호순으로 `번호 최종부하 받은작업수` 를 한 줄씩 출력하세요. 작업이 없으면 현재 부하와 0 을 출력하고, 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `1 10 2`, `2 11 2`, `3 9 2` 입니다(a7→1번, f6→3번, d4→2번(5), b3→3번(6), c3→1번(7), e2→2번(9, 3번과 같아 번호 작은 쪽)).',
    '작업은 `(-크기, 이름)` 으로 한 번 정렬하고, 서버는 `(부하, 번호)` 튜플을 최소 힙에 넣어 두세요. 작업마다 힙에서 하나 꺼내 부하를 더한 뒤 다시 넣으면 동점 규칙까지 맞습니다. '
    '작업마다 서버 전체를 훑어 가장 덜 실린 곳을 찾으면 서버 수천 대 × 작업 수십만 개라 시간이 모자랍니다.',
    "cat > /root/algo/backup_split.py <<'EOF'\nimport sys, heapq\n\nlines = sys.stdin.read().split('\\n')\nif lines[0].strip():\n    load = [int(x) for x in lines[0].split()]\n    count = [0] * len(load)\n"
    "    jobs = []\n    for line in lines[1:]:\n        p = line.split()\n        if p:\n            jobs.append((-int(p[1]), p[0]))\n    jobs.sort()   # 큰 것부터, 같으면 이름순\n\n"
    "    heap = [(v, i) for i, v in enumerate(load)]\n    heapq.heapify(heap)\n    for neg_size, name in jobs:\n        v, i = heapq.heappop(heap)   # 가장 덜 실린 서버(같으면 번호 작은)\n"
    "        load[i] = v - neg_size\n        count[i] += 1\n        heapq.heappush(heap, (load[i], i))\n    for i in range(len(load)):\n        print(i + 1, load[i], count[i])\nEOF\n"
    "python3 /root/algo/backup_split.py < /root/algo/backup_split_example.txt\n\n"
    "# 정렬 O(N log N) + 배정마다 힙 O(log S). 큰 것부터 넣는 이유: 작은 것을 먼저 깔면 마지막에 온 큰 작업이 한 서버를 크게 넘친다\n"
    "# (가장 늦게 끝나는 서버를 최소로 만드는 정확한 배분은 어려운 문제라, 실무에서는 이 '큰 것부터' 탐욕(LPT)을 흔히 쓴다)")

if __name__ == '__main__':
    preview(b)
