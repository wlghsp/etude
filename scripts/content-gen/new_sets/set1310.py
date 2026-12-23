import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1310: 알고리즘 단원 132(정렬과 Top-K) 실습 4 — display_order 68(1192 심화·1302 와 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(퀴즈 없음), 쉬움→보통. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1154(튜플 키·nlargest·안정 정렬·힙 Top-K 퀴즈), 1155(slowest·merge_logs·rank·top_per_team·sort_versions), 1166(running_median·natural_sort·topk_frequent·rank_change),
#   1176(quickselect·cmp_to_key·외부 정렬·incident_sort·hist_percentile·latest_top), 1184(ticket_queue 지연 삭제·alert_digest 서비스당 상한·mixed_time_sort·backup_split 가장 덜 실린 곳),
#   1192(late_events·rollout_batches·pareto_configs), 1302(disk_match 두 목록 짝짓기·slot_swaps 순환 맞바꾸기·cache_spot 가중 중앙값, 퀴즈 역전 쌍·개수 세기 정렬),
#   다른 단원: 1151 percentile(정렬 후 위치), 1182 cron_gaps(정렬 후 이웃 차이), 1300 clock_skew(정렬 후 기여도), 1197 restore_order·1181 min_lateness(교환 논증 순서),
#   1307 퀴즈(허프만 병합 비용)·restart_cooldown, 1303 no_rollback(LIS)과 다른 기법:
#   - lib_impact: 내림차순 정렬 뒤 "i 번째 값 ≥ i" 가 깨지는 첫 자리(h 지수). 값이 아니라 순위와 값을 맞대는 문턱 찾기다. percentile 은 정해진 위치를 읽기만 한다.
#   - job_starts: 원하는 분 이상 가장 이른 빈 분을 차례로 잡는 배정. 잡힌 분의 집합이 처리 순서와 상관없다는 성질로, 원하는 분 순으로 정렬해 직전 배정 분 + 1 과의 최댓값으로 밀어 올린다.
#     1302 disk_match 는 두 목록을 같은 순위끼리 짝짓기, 1193 free_uid 는 비어 있는 K 번째 찾기이고, 여기는 한 목록을 겹치지 않게 밀어 올리는 정렬 후 훑기다.
#   - queue_reorder: "맨 뒤로 보내기" 만 되는 대기열을 정렬하는 최소 이동. 정렬된 순서에서 앞쪽 몇 개가 원래 위치도 오름차순인지(정렬 순서로 위치 배열 훑기)만 보면 된다.
#     1302 slot_swaps 는 맞바꾸기(순환 분해), 1303 no_rollback 은 아무 부분열(LIS)이고, 여기는 정렬 순서의 앞부분만 남길 수 있다.
#   - ups_pool: 최대 K 대를 골라 (RPS 합 × 가장 짧은 버팀 시간) 최대. 버팀 시간 내림차순으로 훑으며 크기 K 최소 힙으로 RPS 상위 K 의 합을 유지한다(정렬 + Top-K 힙 결합).
#     1155 slowest·1166 topk_frequent 는 한 번 뽑는 Top-K, 1176 latest_top 은 갱신되는 점수, 1184 backup_split 은 가장 덜 실린 곳 고르기다.
#   같은 6묶음과도 다르다: 1312 skew_cut 은 연속 덩어리 하나를 지워 정렬(투 포인터)이고 queue_reorder 는 맨 뒤로 보내기(정렬 순서의 앞부분 남기기), 1315 preempt_cpu 의 힙은 남은 시간 시뮬레이션이다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.31초, h 를 1씩 올리며(또는 개수에서 내리며) 매번 모두 세는 풀이 둘 다 timeout 30(라이브러리 20만, core 지수 130474)


b = SetBuilder(1310, '정렬과 Top-K 실습 4: 영향 지수, 겹치지 않는 시작 시각, 맨 뒤로 보내기, 정전 동안의 서버 풀',
               '파이썬 solution 함수를 써서 정렬 한 번 뒤에 무엇을 보면 되는지 찾는 문제를 풉니다. 팀 라이브러리의 영향 지수, 분마다 하나만 시작할 수 있는 배치 작업의 총지연, '
               '맨 뒤로 보내기만 되는 대기열을 번호순으로 맞추는 최소 이동, 정전 동안 가장 많은 요청을 처리할 서버 풀을 구합니다.',
               'linux', '알고리즘', 132, 68, '🧮',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1310)
b.use_case = '정렬해 두면 문턱·배정·남길 부분이 한 번 훑기로 보이고, 기준 하나로 줄 세운 뒤 다른 기준의 상위 K 만 힙에 두면 "고를 조합" 을 다 따지지 않아도 돼요.'
b.advanced = False


fn(b, 'lib_impact', '팀 라이브러리의 영향 지수', 'used',
    r'''
팀이 만든 라이브러리마다 몇 개의 서비스에서 쓰이는지 `used` 에 들어 있습니다. 팀의 **영향 지수** h 는 이렇게 정합니다.

> 라이브러리 **h 개 이상이 각각 h 개 이상의 서비스**에서 쓰이는 가장 큰 h

영향 지수를 반환하세요. 없으면 0 입니다.
''', r'''
0 ≤ `used` 의 길이 ≤ 200,000
0 ≤ `used` 의 값
''',
    [([12, 3, 7, 2, 4],),
     ([0, 0],)],
    ['3개 이상의 서비스에서 쓰이는 라이브러리가 12, 3, 7, 4 로 넷이라 h = 3 이 됩니다. 4개 이상에서 쓰이는 것은 12, 7, 4 로 셋뿐이라 h = 4 는 안 됩니다. 답은 **3** 입니다.',
     '하나도 쓰이지 않아 **0** 입니다.'],
    '쓰는 서비스 수를 **큰 것부터 정렬**하면, i 번째(1부터) 값이 i 이상인 동안은 "i 개가 각각 i 이상"이 성립합니다. 처음 깨지는 자리 바로 앞이 답입니다. h 를 1씩 올리며 매번 모든 라이브러리를 세면 시간이 모자랍니다.',
    r'''
def solution(used):
    h = 0
    for x in sorted(used, reverse=True):
        if x < h + 1:                   # h+1 번째로 많이 쓰인 것이 h+1 보다 작다
            break
        h += 1
    return h
''', r'''
정렬 O(N log N) + 훑기 O(N). 내림차순으로 놓으면 '값 ≥ 자리 번호' 가 앞에서는 참, 한 번 거짓이 되면 끝까지 거짓이다
연구자 인용 지표(h-index)와 같은 계산이다. 값이 N 보다 크면 N 으로 잘라 개수를 세면 정렬 없이 O(N) 에도 된다
''',
    gen=r'''
def gen(r, sizes, hi):
    rows, k = [], 0
    for t, n in sizes:
        for _ in range(n):
            rows.append(f'{t} lib{k:06d} {r.randint(0, hi)}'); k += 1
    r.shuffle(rows)
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13101)
    cs = ['', 'core a 0\n', 'core a 1\n', 'core a 5\n', 'core a 1\ncore b 1\n', 'core a 2\ncore b 2\n',
          'core a 3\ncore b 3\ncore c 3\n', 'core a 100\ncore b 100\ncore c 0\ncore d 0\n',
          'web a 5\nweb b 5\nweb c 5\nweb d 5\nweb e 5\n',                       # 모든 라이브러리가 지수에 들어감
          'web a 10\nweb b 9\nweb c 8\napi d 3\napi e 3\napi f 3\napi g 3\n']
    cs += [gen(r, [('core', 8), ('web', 5), ('data', 1)], 10), gen(r, [('t1', 200), ('t2', 50)], 300),
           gen(r, [('a', 3000), ('b', 2000), ('c', 10)], 4000)]
    for c in cs:
        names = [x.split()[1] for x in c.split('\n') if x]
        assert len(names) == len(set(names))
        assert all(len(x.split()) == 3 and int(x.split()[2]) >= 0 for x in c.split('\n') if x)
    return cs
def big():
    return gen(random.Random(13102), [('core', 150000), ('web', 40000), ('data', 10000)], 1000000)
''',
    read='(lambda P: ([int(p[2]) for p in P if p[0] == P[0][0]],) if P else None)([p for p in map(str.split, L) if len(p) == 3])', show='str(r)',
    brute=r'''
def solve(inp):
    teams = {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 3: teams.setdefault(f[0], []).append(int(f[2]))
    out = []
    for t in sorted(teams):
        v = sorted(teams[t], reverse=True)
        h = 0
        while h < len(v) and v[h] >= h + 1: h += 1
        out.append(f'{t} {h} {h + 1 - sum(1 for x in v if x >= h + 1)}')
    return '\n'.join(out)
def _first(x):
    P = [p for p in map(str.split, x.split('\n')) if len(p) == 3]
    return '\n'.join(' '.join(p) for p in P if p[0] == P[0][0]) + '\n'
_s = solve
def solve(x): return _s(_first(x)).split()[1]
''')

fn(b, 'job_starts', '분마다 하나만 시작하는 배치 작업', 'wants',
    r'''
배치 작업마다 시작하고 싶은 분이 `wants` 에 들어 있습니다. **같은 분에는 작업 하나만 시작**할 수 있습니다.

작업은 차례대로, 원하는 분 이상이면서 아직 비어 있는 **가장 이른 분**에 시작합니다. 작업들이 원하는 분보다 늦어진 시간을 모두 더해 반환하세요.
''', r'''
0 ≤ `wants` 의 길이 ≤ 200,000
0 ≤ `wants` 의 값
''',
    [([5, 5, 4, 5, 20],),
     ([1, 2, 1],)],
    ['5, 6, 4, 7, 20분에 시작합니다. 둘째 작업이 1분, 넷째 작업이 2분 늦어 **3** 입니다.',
     '셋째 작업은 1, 2분이 모두 차서 3분에 시작합니다. **2** 분 늦습니다.'],
    '작업마다 원하는 분부터 1씩 올리며 빈 분을 찾으면, 같은 분을 원하는 작업이 15만 개일 때 수십억 번 확인합니다. 어느 순서로 넣어도 **차지되는 분은 같으니** 늦어진 합도 같습니다. 원하는 분 순으로 정렬해 `max(원하는 분, 직전 시작 분 + 1)` 로 밀어 올리세요.',
    r'''
def solution(wants):
    last, late = -1, 0
    for w in sorted(wants):             # 넣는 순서가 달라도 늦어진 합은 같다
        last = max(w, last + 1)         # 바로 앞 작업의 다음 분이거나 원하는 분
        late += last - w
    return late
''', r'''
정렬 O(N log N) + 훑기 O(N). 작업별 시작분은 순서에 따라 바뀌지만 차지된 분의 집합(그래서 지연 합·마지막 분)은 순서와 상관없다
작업마다 시작분까지 입력 순서대로 내야 하면 '다음 빈 분' 을 가리키는 표를 경로 압축으로 줄여 쓰는 방법(유니온 파인드)을 쓴다
''',
    gen=r'''
def gen(r, sizes):
    rows = []
    for c, n, lo, hi in sizes:
        rows += [f'{c} job{r.randint(0, 99999):05d} {r.randint(lo, hi)}' for _ in range(n)]
    r.shuffle(rows)
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13103)
    cs = ['', 'batch a 0\n', 'batch a 7\nbatch b 7\nbatch c 7\n', 'batch a 9\nbatch b 8\nbatch c 7\n',
          'batch a 5\nbatch b 6\nbatch c 5\n',                                   # 6 은 b 가 먼저 받아도 합과 끝은 같음
          'batch a 3\nweb b 3\nbatch c 3\nweb d 100\n', 'x a 1000000000\nx b 1000000000\nx c 0\n']
    cs += [gen(r, [('batch', 10, 0, 6), ('web', 4, 0, 20)]), gen(r, [('a', 300, 0, 100), ('b', 300, 0, 10 ** 6), ('c', 5, 50, 50)]),
           gen(r, [('etl', 5000, 0, 3000), ('ml', 2000, 0, 10 ** 9)])]
    for c in cs:
        assert all(len(x.split()) == 3 and int(x.split()[2]) >= 0 for x in c.split('\n') if x)
    return cs
def big():
    return gen(random.Random(13104), [('etl', 150000, 0, 5000), ('ml', 40000, 0, 10 ** 9), ('web', 10000, 1000, 1200)])
''',
    read='(lambda P: ([int(p[2]) for p in P if p[0] == P[0][0]],) if P else None)([p for p in map(str.split, L) if len(p) == 3])', show='str(r)',
    brute=r'''
def solve(inp):
    cl = {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 3: cl.setdefault(f[0], []).append(int(f[2]))
    out = []
    for c in sorted(cl):
        last, delay = -1, 0
        for w in sorted(cl[c]):
            t = max(w, last + 1); delay += t - w; last = t
        out.append(f'{c} {len(cl[c])} {delay} {last}')
    return '\n'.join(out)
def _first(x):
    P = [p for p in map(str.split, x.split('\n')) if len(p) == 3]
    return '\n'.join(' '.join(p) for p in P if p[0] == P[0][0]) + '\n'
_s = solve
def solve(x): return _s(_first(x)).split()[2]
''')

fn(b, 'queue_reorder', '맨 뒤로 보내기만 되는 대기열', 'queue',
    r'''
대기열 `queue` 에 작업 번호가 앞에서부터 들어 있습니다. 번호는 겹치지 않습니다. 할 수 있는 일은 **작업 하나를 꺼내 맨 뒤로 보내기**뿐입니다.

대기열을 앞에서부터 번호가 작은 순으로 만들 때, **가장 적은 횟수**로 끝내려면 어떤 작업을 보내야 하는지 보내는 순서대로 반환하세요. 그런 방법은 하나뿐입니다.
''', r'''
0 ≤ `queue` 의 길이 ≤ 200,000
''',
    [([1, 4, 2, 7, 3, 5, 6],),
     ([1, 2, 3],)],
    ['1, 2, 3 은 이미 그 순서로 놓여 있어 그대로 둡니다. 4 는 3 보다 앞에 있어 보내야 하고, 그러면 더 큰 5, 6, 7 도 그 뒤로 보내야 합니다.',
     '이미 순서대로라 보낼 것이 없습니다. 빈 리스트입니다.'],
    '보내지 않은 작업은 원래 순서대로 앞에 남고, 보낸 작업은 그 뒤에 붙습니다. 그러니 남는 작업은 **가장 작은 번호부터 몇 개**여야 하고 대기열 안에서도 그 순서로 놓여 있어야 합니다. 번호를 정렬하고 각 번호의 위치를 사전에 적어 둔 뒤, 정렬 순서로 위치가 계속 커지는 동안 앞부분을 늘리세요. 나머지를 작은 번호부터 보내면 됩니다. 번호는 숫자로 비교하세요.',
    r'''
def solution(queue):
    where = {x: i for i, x in enumerate(queue)}
    order = sorted(queue)
    keep = 0                            # 그대로 두는 작은 번호의 개수
    while keep < len(order) and (keep == 0 or where[order[keep]] > where[order[keep - 1]]):
        keep += 1
    return order[keep:]                 # 나머지는 작은 번호부터 보낸다
''', r'''
정렬 O(N log N) + 훑기 O(N). 남길 수 있는 것은 '정렬 순서의 앞부분' 뿐이라 가장 긴 증가 부분열(LIS)까지 갈 필요가 없다
보낼 작업은 작은 번호부터 보내야 뒤에 붙은 것끼리도 정렬된다. 맨 앞으로 보내기만 된다면 정렬 순서의 뒷부분을 남기게 된다
''',
    gen=r'''
def gen(r, n, keep, lo, hi):
    vals = sorted(r.sample(range(lo, hi), n))
    stay, rest = vals[:keep], vals[keep:]
    r.shuffle(rest)
    if rest and keep:                       # 남는 앞부분 바로 다음 값이 마지막 남는 값보다 앞에 오게 해 keep 이 정확히 답이 되게
        rest.remove(vals[keep]); rest.insert(0, vals[keep])
    q, i, j = [], 0, 0
    slots = sorted(r.sample(range(n), keep))
    for p in range(n):
        if i < keep and p == slots[i]: q.append(stay[i]); i += 1
        else: q.append(rest[j]); j += 1
    if keep and rest:
        k = q.index(vals[keep]); last = q.index(stay[-1])
        if k > last: q[k], q[last] = q[last], q[k]
    return ''.join(f'{v}\n' for v in q)
def cases():
    r = random.Random(13105)
    cs = ['', '1001\n', '1001\n1002\n1003\n', '1003\n1002\n1001\n', '2\n1\n', '9\n10\n', '10\n9\n',
          '1002\n1001\n1003\n', '1001\n1003\n1002\n', '5\n1\n2\n3\n4\n', '2\n3\n4\n5\n1\n']
    cs += [gen(r, 12, 5, 1, 40), gen(r, 300, 120, 1000, 9000), gen(r, 3000, 2000, 1, 10 ** 6), gen(r, 2000, 0, 1, 10 ** 5)]
    for c in cs:
        v = [x for x in c.split('\n') if x]
        assert len(v) == len(set(v)) and all(x.isdigit() and int(x) >= 1 for x in v)
    return cs
def big():
    return gen(random.Random(13106), 200000, 110000, 1, 10 ** 7)
''',
    read='(I(t),)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    q = [int(x) for x in inp.split('\n') if x.strip()]
    pos = {v: i for i, v in enumerate(q)}
    s = sorted(q)
    m = 0
    while m < len(s) and (m == 0 or pos[s[m]] > pos[s[m - 1]]): m += 1
    return '\n'.join([str(len(s) - m)] + [str(v) for v in s[m:]])
_s = solve
def solve(x): return '\n'.join(_s(x).split('\n')[1:])
''')

fn(b, 'ups_pool', '정전 동안 요청을 가장 많이 처리할 서버 풀', 'k, servers',
    r'''
정전이 나면 서버를 **1대 이상 `k` 대 이하** 골라 하나의 풀로 묶습니다. `servers` 는 `[초당 처리하는 요청 수, 배터리로 버티는 초]` 목록입니다. 한 대라도 꺼지면 풀 전체를 내리므로, 풀이 처리하는 요청 수는 이렇습니다.

> 고른 서버의 초당 요청 수의 합 × 고른 서버 중 가장 짧게 버티는 초

처리할 수 있는 **가장 많은 요청 수**를 반환하세요.
''', r'''
1 ≤ `k`
0 ≤ `servers` 의 길이 ≤ 200,000
서버가 없으면 답은 0
''',
    [(2, [[300, 40], [500, 10], [200, 60], [100, 50], [400, 30]]),
     (3, [[5, 1], [1, 100]])],
    ['[300, 40] 과 [400, 30] 을 고르면 (300 + 400) × 30 = **21000** 입니다. 요청을 가장 많이 처리하는 [500, 10] 을 넣으면 10초밖에 못 버텨 900 × 10 = 9000 입니다.',
     '[1, 100] 하나만 고르면 **100** 입니다. 둘 다 고르면 6 × 1 = 6 입니다.'],
    '풀에서 가장 짧은 버팀 시간을 가진 서버를 하나 정하면, 나머지는 **그보다 오래 버티는 서버 중 초당요청수가 가장 큰 것**으로 채우는 게 최선입니다. 서버를 **버팀 시간이 긴 순으로 정렬**해 하나씩 넣고, 지금까지 본 서버의 초당요청수 상위 k 개를 크기 k 최소 힙과 합계 변수로 유지하면, 서버마다 `합계 × 그 서버의 버팀초` 가 후보입니다. 서버마다 조건에 맞는 서버를 다시 모아 상위 k 개를 뽑으면 20만 × 20만입니다.',
    r'''
import heapq

def solution(k, servers):
    top = []                            # 지금까지 본 서버 중 요청 수 상위 k 개(최소 힙)
    total = best = 0
    for rps, sec in sorted(servers, key=lambda x: -x[1]):       # 오래 버티는 것부터
        heapq.heappush(top, rps)
        total += rps
        if len(top) > k:
            total -= heapq.heappop(top)
        best = max(best, total * sec)   # 지금까지 본 서버는 모두 sec 초 이상 버틴다
    return best
''', r'''
정렬 O(N log N) + 힙 O(N log K). 이번 서버가 힙에서 바로 빠져도 남은 k 대는 sec 이상 버티니 그 후보는 실제로 만들 수 있는 풀이다
최선의 풀에서 가장 짧게 버티는 서버를 넣은 순간에 힙에는 그보다 오래 버티는 서버의 상위 k 대가 있으므로 최댓값은 반드시 한 번 계산된다
''',
    gen=r'''
import random, heapq
def gen(r, n, k, rmax, smax):
    return f'{k}\n' + ''.join(f'srv{i:06d} {r.randint(1, rmax)} {r.randint(1, smax)}\n' for i in range(n))
def cases():
    r = random.Random(13107)
    cs = ['', '3\n', '1\nweb1 100 60\n', '2\nweb1 100 60\n', '1\nweb1 100 10\nweb2 10 100\n', '3\nweb1 100 10\nweb2 10 100\nweb3 10 100\n',
          '2\na 5 5\nb 5 5\nc 5 5\n', '5\na 1 100\nb 1000 1\n', '2\na 10 7\nb 20 3\nc 1 9\n']
    cs += [gen(r, 10, 3, 50, 50), gen(r, 300, 7, 1000, 600), gen(r, 3000, 100, 10 ** 5, 3600), gen(r, 2000, 3000, 100, 100)]
    for c in cs:
        ls = [x for x in c.split('\n') if x]
        if ls:
            assert int(ls[0]) >= 1
            for x in ls[1:]:
                f = x.split(); assert len(f) == 3 and int(f[1]) >= 1 and int(f[2]) >= 1
    return cs
def big():
    return gen(random.Random(13108), 200000, 20000, 10 ** 6, 10 ** 6)
''',
    read='(int(t[0]), [I(p[1:]) for p in map(str.split, L[1:]) if p]) if t else None', show='str(r)',
    brute=r'''
import random, heapq
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    if not ls: return '0'
    k = int(ls[0])
    sv = sorted(((int(f[2]), int(f[1])) for f in (x.split() for x in ls[1:])), reverse=True)
    h, s, best = [], 0, 0
    for sec, rps in sv:
        heapq.heappush(h, rps); s += rps
        if len(h) > k: s -= heapq.heappop(h)
        best = max(best, s * sec)
    return str(best)
''')

if __name__ == '__main__':
    preview(b)
