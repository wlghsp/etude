import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1184: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 3 — 1166(display 65) 뒤, 심화 1176(67) 앞. 코드 편집기 실습만 4개(퀴즈 없음), set1166 과 같은 모양.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 3묶음 1182~1189). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1154 는 튜플 키·nlargest·힙 Top-K, 1155 는 slowest·merge_logs(k 개 병합)·rank·top_per_team(팀마다 위 3명)·sort_versions,
#   1166 은 running_median·natural_sort·topk_frequent·rank_change, 1176 은 incident_sort(방향 섞임·cmp_to_key)·hist_percentile·latest_top,
#   1179 prio_sched 는 우선순위가 바뀌지 않는 작업 대기열, 1181 room_assign 은 시각으로 비는 방 고르기.
#   여기서는 우선순위가 바뀌고 취소되는 대기열(힙에 옛 항목을 남겨 두고 꺼낼 때 버리는 지연 삭제), 같은 경보를 하나로 줄이고 서비스당 상한을 둔 전체 Top-K,
#   형식·시간대가 섞인 시각을 한 번만 계산해 정렬하기(장식-정렬-해제), 큰 작업부터 가장 덜 실린 서버에 나누기(정렬 순서가 결과를 바꾸는 탐욕)를 다룬다.
#   제안 소재 중 '정렬된 로그 스트림 병합 + 중복 제거' 는 1155 merge_logs 와 기법이 같아 뺐다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.41초(티켓 5만 장으로 시작, 명령 18만 개, next 약 5만 번), next 마다 대기 티켓 전체에서 min 을 찾는 풀이와 set·close 때 heap.remove 후 heapify 하는 풀이는 둘 다 timeout 30


b = SetBuilder(1184, '정렬과 힙으로 풀기 3: 바뀌는 우선순위, 서비스당 상한 있는 경보 요약, 형식이 섞인 시각, 백업 나누기',
               '파이썬 solution 함수를 써서 정렬·힙 문제를 한 단계 실무에 가깝게 풉니다. 우선순위가 바뀌고 취소되는 장애 티켓 대기열에서 가장 급한 것 꺼내기, '
               '같은 경보를 하나로 줄이고 서비스당 상한을 둔 경보 요약, 형식과 시간대가 섞인 로그 시각 정렬, 큰 백업부터 가장 덜 실린 서버에 나누기를 구합니다.',
               'linux', '알고리즘', 132, 66, '📊',
               [{"title": "Python 문서: heapq (Priority Queue Implementation Notes)", "url": "https://docs.python.org/3/library/heapq.html#priority-queue-implementation-notes"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1184)
b.use_case = '우선순위가 수시로 바뀌는 대기열, 규칙이 여러 개 붙은 Top-K 요약, 형식이 제각각인 로그 시각, 작업 분배처럼 정렬과 힙이 실제로 쓰이는 일을 큰 데이터에서도 바로 처리할 수 있어요.'


fn(b, 'ticket_queue', '우선순위가 바뀌는 장애 티켓 대기열', 'commands',
    r'''
장애 티켓 대기열을 만듭니다. 우선순위는 정수이고 **작을수록 급합니다**. `commands` 의 명령을 차례로 처리하세요.

- `["open", id, p]`: 새 티켓을 우선순위 p 로 넣습니다. id 는 다시 쓰이지 않습니다.
- `["set", id, p]`: 대기 중인 티켓의 우선순위를 p 로 바꿉니다.
- `["close", id]`: 대기 중인 티켓을 뺍니다.
- `["next"]`: 가장 급한 티켓을 꺼냅니다. 우선순위가 같으면 **먼저 open 된 것**입니다.

대기 중이 아닌 티켓의 set 과 close 는 무시합니다. `next` 마다 꺼낸 티켓의 id 를 차례로 담아 반환하세요. 대기 중인 티켓이 없으면 `"idle"` 을 담습니다.
''', r'''
1 ≤ `commands` 의 길이 ≤ 230,000
''',
    [([['open', 'T1', 3], ['open', 'T2', 2], ['open', 'T3', 2], ['set', 'T1', 1], ['next'], ['close', 'T2'], ['next'], ['next']],),
     ([['open', 'A', 1], ['open', 'B', 1], ['set', 'A', 5], ['set', 'A', 1], ['next']],)],
    ['- T1 의 우선순위가 1 로 바뀌어 첫 next 는 `T1`\n- T2 가 닫혔으니 다음 next 는 `T3`\n- 남은 티켓이 없어 `idle`',
     'A 는 5 로 갔다가 1 로 돌아왔습니다. B 와 같지만 A 가 먼저 열렸으니 `A` 입니다.'],
    '힙에서 항목을 찾아 고치거나 지우는 일은 느리니, 우선순위가 바뀌면 **새 항목을 하나 더 넣고** 옛 항목은 그대로 두세요. 티켓마다 지금 우선순위를 사전에 적어 두고, `next` 에서 힙 맨 위가 지금 상태와 맞지 않으면(사전에 없거나 우선순위가 다르면) 버리고 다음을 봅니다. 동점 규칙은 `(우선순위, 접수 번호, ID)` 튜플로 맞습니다. `next` 마다 대기 중인 티켓 전체에서 가장 급한 것을 찾으면, 수만 장이 쌓인 큰 입력에서 시간이 모자랍니다.',
    r'''
import heapq

def solution(commands):
    now = {}                            # 대기 중인 티켓 -> 지금 우선순위
    order = {}                          # 티켓 -> 접수 번호
    heap = []
    answer = []
    for op, *arg in commands:
        if op == 'open':
            order[arg[0]] = len(order)
        if op == 'open' or op == 'set' and arg[0] in now:
            id_, p = arg
            now[id_] = p
            heapq.heappush(heap, (p, order[id_], id_))      # 옛 항목은 그대로 둔다
        elif op == 'close':
            now.pop(arg[0], None)
        elif op == 'next':
            while heap and now.get(heap[0][2]) != heap[0][0]:
                heapq.heappop(heap)     # 우선순위가 바뀌었거나 이미 빠진 티켓
            if heap:
                id_ = heapq.heappop(heap)[2]
                del now[id_]
                answer.append(id_)
            else:
                answer.append('idle')
    return answer
''', r'''
지연 삭제: 바꾸기·지우기는 O(1)(사전만 고침), 옛 항목은 맨 위에 올라왔을 때 버린다. 항목은 명령 수만큼만 생기니 전체 O(명령 수 · log)
A→B→A 로 되돌린 티켓은 같은 항목이 둘 생기지만, 하나를 배정하면 사전에서 빠지므로 남은 하나는 버려진다
''',
    gen=r'''
import random, heapq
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
''',
    read='([x.split()[:2] + I(x.split()[2:]) for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y.split()[0] for y in _s(x).split('\n') if y)
''')

fn(b, 'alert_digest', '서비스당 상한이 있는 경보 요약', 'k, m, alerts',
    r'''
경보 기록 `alerts` 에 `[시각, 서비스, 경보 이름, 심각도]` 가 순서 없이 들어 있습니다. 요약에 넣을 경보를 고릅니다.

1. 서비스와 경보 이름이 모두 같은 것은 하나만 남깁니다. 심각도가 가장 높은 것, 같으면 시각이 가장 이른 것입니다.
2. 심각도가 높은 순, 같으면 시각이 이른 순, 그래도 같으면 서비스, 경보 이름의 문자열순으로 놓습니다.
3. 앞에서부터 `k` 개를 고르되 **한 서비스에서는 `m` 개까지만** 고릅니다.

고른 순서대로 `[서비스, 경보 이름, 심각도, 시각]` 을 반환하세요. 모자라면 고른 만큼만 담습니다.
''', r'''
0 ≤ `alerts` 의 길이 ≤ 200,000
1 ≤ `k`, `m`
''',
    [(4, 1, [[100, 'api', 'latency', 3], [105, 'db', 'disk', 5], [110, 'api', 'errors', 5], [120, 'api', 'latency', 5], [140, 'web', '5xx', 4], [150, 'db', 'disk', 5]]),
     (1, 1, [[2, 'a', 'x', 1], [1, 'a', 'x', 1]])],
    ['같은 경보를 하나로 줄이면 db disk 5(105), api errors 5(110), api latency 5(120), web 5xx 4(140) 입니다. 이 순서로 고릅니다.\n\n- db disk → 고름\n- api errors → 고름\n- api latency → api 는 이미 1개라 건너뜀\n- web 5xx → 고름\n\n4개까지 고를 수 있지만 남은 것이 없어 3개입니다.',
     '심각도가 같으니 시각이 이른 1 이 남습니다. a, x, 1, 1 입니다.'],
    '먼저 `(서비스, 경보이름)` 을 키로 하는 사전에 가장 나은 `(심각도, 시각)` 만 남기세요. 그다음 `(-심각도, 시각, 서비스, 경보이름)` 으로 **한 번만** 정렬하고, 서비스별 개수를 세며 앞에서부터 훑으면 됩니다. 하나 고를 때마다 남은 경보 전체에서 가장 나은 것을 다시 찾거나, 기록마다 지금까지 모은 목록을 처음부터 뒤져 같은 경보를 찾으면 큰 입력에서 시간이 모자랍니다.',
    r'''
def solution(k, m, alerts):
    best = {}                           # (서비스, 이름) -> 정렬에 쓸 값
    for t, service, name, level in alerts:
        row = (-level, t, service, name)
        key = (service, name)
        if key not in best or row < best[key]:
            best[key] = row
    answer, used = [], {}
    for level, t, service, name in sorted(best.values()):
        if len(answer) == k:
            break
        if used.get(service, 0) < m:
            used[service] = used.get(service, 0) + 1
            answer.append([service, name, -level, t])
    return answer
''', r'''
줄이기 O(N) + 정렬 O(U log U) + 훑기 O(U) (U = 서로 다른 경보 수). 상한 때문에 건너뛴 경보는 다시 보지 않는다
서비스마다 위 M 개만 먼저 뽑고 그 안에서 전체 위 K 개를 골라도 같은 답이 나온다(상한을 넘는 경보는 어차피 뽑히지 않으므로)
''',
    gen=r'''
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
''',
    read='(int(t[0]), int(t[1]), [[int(x.split()[0]), *x.split()[1:3], int(x.split()[3])] for x in L[1:] if x.strip()])', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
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
''')

fn(b, 'mixed_time_sort', '형식과 시간대가 섞인 로그 시각 정렬', 'logs',
    r'''
여러 시스템에서 모은 로그 `logs` 를 **실제 시각순**으로 정렬해 반환하세요. 로그는 시각으로 시작하는데, 모양이 세 가지로 섞여 있습니다.

- `2026-12-15T10:00:05+09:00`: 끝은 시차입니다. `Z` 는 시차가 없다는(UTC) 뜻입니다.
- `[15/Dec/2026:10:00:05 +0900]`: 월은 영어 세 글자, 시차는 `+HHMM` 입니다.
- `@1797296404`: 1970년부터 센 초(유닉스 시각)입니다.

시차가 `+09:00` 이면 그 시각에서 9시간을 빼야 UTC 입니다. 실제 시각이 같으면 원래 순서를 지킵니다.
''', r'''
1 ≤ `logs` 의 길이 ≤ 100,000
''',
    [(['2026-12-15T10:00:05+09:00 web1 login', '[15/Dec/2026:01:00:03 +0000] api GET', '@1797296404 batch start', '2026-12-15T01:00:00Z lb reload'],),
     (['2026-12-15T09:00:00+09:00 a', '2026-12-15T00:00:00Z b'],)],
    ['모두 UTC 로 바꿉니다.\n\n- `2026-12-15T10:00:05+09:00 web1 login` → 01:00:05\n- `[15/Dec/2026:01:00:03 +0000] api GET` → 01:00:03\n- `@1797296404 batch start` → 01:00:04\n- `2026-12-15T01:00:00Z lb reload` → 01:00:00\n\n이른 것부터 lb, api, batch, web1 입니다.',
     '`2026-12-15T09:00:00+09:00 a` 는 UTC 로 00:00:00 이라 `2026-12-15T00:00:00Z b` 와 같은 시각입니다. 원래 순서를 지킵니다.'],
    '로그마다 시각을 **한 번만** 유닉스 초로 바꿔 `sorted(logs, key=...)` 에 넘기세요. 정렬은 같은 값끼리 원래 순서를 지킵니다. `calendar.timegm((연, 월, 일, 시, 분, 초))` 가 UTC 기준 초를 줍니다. 비교할 때마다 두 로그를 다시 해석하면 시간이 모자랍니다.',
    r'''
from calendar import timegm

MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()

def shift(z):                           # 시차를 초로 바꾼다
    if z == 'Z':
        return 0
    z = z.replace(':', '')
    secs = int(z[1:3]) * 3600 + int(z[3:5]) * 60
    return secs if z[0] == '+' else -secs

def to_utc(log):
    if log[0] == '@':
        return int(log[1:].split()[0])
    if log[0] == '[':                   # [15/Dec/2026:10:00:05 +0900]
        date = (int(log[8:12]), MONTHS.index(log[4:7]) + 1, int(log[1:3]))
        clock, zone = log[13:21], log[22:27]
    else:                               # 2026-12-15T10:00:05+09:00
        date = (int(log[0:4]), int(log[5:7]), int(log[8:10]))
        clock, zone = log[11:19], log[19:].split()[0]
    h, m, s = map(int, clock.split(':'))
    return timegm((*date, h, m, s)) - shift(zone)

def solution(logs):
    return sorted(logs, key=to_utc)
''', r'''
key= 는 줄마다 키를 한 번 계산해 (키, 줄) 로 꾸민 뒤 정렬하고 줄만 돌려준다(장식-정렬-해제). 해석 N 번 + 비교 N log N 번
문자열 그대로 정렬하면 형식이 달라서, 시차를 빼먹으면 +09:00 과 Z 가 9시간 어긋나서 틀린다
''',
    gen=r'''
import random, calendar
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
''',
    read='([x for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    brute=r'''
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
''')

fn(b, 'backup_split', '큰 백업부터 가장 덜 실린 서버에 나누기', 'loads, jobs',
    r'''
백업 서버들의 지금 부하가 `loads` 에, 오늘 밤 백업 작업 `[이름, 크기]` 가 `jobs` 에 들어 있습니다.

작업을 **크기가 큰 것부터**(같으면 이름순) 하나씩, 그 시점에 **부하가 가장 작은 서버**(같으면 앞에 있는 서버)에 맡깁니다. 맡기면 그 서버의 부하가 작업 크기만큼 늘어납니다. 모든 작업을 맡긴 뒤 서버들의 부하를 차례로 반환하세요.
''', r'''
1 ≤ `loads` 의 길이 ≤ 3,000
0 ≤ `jobs` 의 길이 ≤ 150,000
''',
    [([0, 5, 0], [['a', 7], ['b', 3], ['c', 3], ['d', 4], ['e', 2], ['f', 6]]),
     ([1, 1], [])],
    ['크기가 큰 것부터 맡깁니다.\n\n- a(7) → 부하가 0 인 1번과 3번 중 앞의 1번 → 7, 5, 0\n- f(6) → 3번 → 7, 5, 6\n- d(4) → 2번 → 7, 9, 6\n- b(3) → 3번 → 7, 9, 9\n- c(3) → 1번 → 10, 9, 9\n- e(2) → 2번과 3번이 같아 앞의 2번 → 10, 11, 9',
     '작업이 없어 그대로 1, 1 입니다.'],
    '작업은 `(-크기, 이름)` 으로 한 번 정렬하고, 서버는 `(부하, 번호)` 튜플을 최소 힙에 넣어 두세요. 작업마다 힙에서 하나 꺼내 부하를 더한 뒤 다시 넣으면 동점 규칙까지 맞습니다. 작업마다 서버 전체를 훑어 가장 덜 실린 곳을 찾으면 서버 수천 대 × 작업 수십만 개라 시간이 모자랍니다.',
    r'''
import heapq

def solution(loads, jobs):
    heap = [(load, i) for i, load in enumerate(loads)]
    heapq.heapify(heap)
    for name, size in sorted(jobs, key=lambda x: (-x[1], x[0])):
        load, i = heapq.heappop(heap)   # 부하가 가장 작은 서버
        heapq.heappush(heap, (load + size, i))
    return [load for load, i in sorted(heap, key=lambda x: x[1])]
''', r'''
정렬 O(N log N) + 배정마다 힙 O(log S). 큰 것부터 넣는 이유: 작은 것을 먼저 깔면 마지막에 온 큰 작업이 한 서버를 크게 넘친다
(가장 늦게 끝나는 서버를 최소로 만드는 정확한 배분은 어려운 문제라, 실무에서는 이 '큰 것부터' 탐욕(LPT)을 흔히 쓴다)
''',
    gen=r'''
import random, heapq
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
''',
    read='(I(L[0].split()), [[x.split()[0], int(x.split()[1])] for x in L[1:] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y.split()[1] for y in _s(x).split('\n') if y)
''')

if __name__ == '__main__':
    preview(b)
