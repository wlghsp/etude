import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1185: 알고리즘 단원 133(이진 탐색) 실습 세트 3 — 1171 뒤. 코드 실습만 4개(퀴즈 없음), set1166 과 같은 모양.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 3묶음 1182~1189). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 1157·1171 보다 입력이 실제 기록·로그·정책표에 가깝고 규칙 2~3개를 함께 지켜야 하는 문제로 둔다.
# 겹침: 1156 은 bisect 의 뜻, 1157 은 정렬된 한 목록의 구간 세기·최소 용량·IP 대역(정렬된 표)·직전 배포(목록 하나의 직전 값),
#   1171 은 최소 속도·누진 요금·링 버퍼·공정 상한, 1177 은 실수 답·K 번째 값·수위·창 겹침.
#   snapshot_get 은 직전 값 찾기를 키마다 따로 둔 기록(키별 목록)에서 하고, 삭제 표시·같은 시각 여러 번 쓰기 규칙을 더했다(1157 last_release 는 목록 하나).
#   cache_size 는 '답을 이진 탐색' 틀이지만 판정이 LRU 시뮬레이션 전체이고 그 단조성(캐시가 크면 적중이 줄지 않는다)을 근거로 쓴다.
#     1169 lru_sim 은 정해진 크기 하나로 적중을 세고, 여기서는 그 시뮬레이션을 판정으로 써서 크기를 찾는다.
#   log_slice 는 이어지는 줄(스택 추적)이 붙은 로그에서 기록 단위로 시각 범위를 찾아 바이트 위치(누적 길이)로 답한다. 1157 range_count 는 개수만 센다.
#   version_policy 는 1157 ip_owner 와 같은 '시작이 x 이하인 마지막 구간 + 끝 확인' 기법이다. 대신 버전 비교(자리마다 수, 1.2 == 1.2.0),
#     정렬되지 않은 표, 끝이 열린 구간을 함께 지켜야 한다. 같은 기법을 버전이라는 다른 키로 다시 써 보는 것이 의도다.
#   같은 묶음의 누적 합 질의·힙 Top-K 같은 기법은 쓰지 않는다(log_slice 의 누적 길이는 위치 계산용이고 질의의 중심은 경계 찾기다).
# 큰 입력 실측(2026-12-15, etude-linux 이미지·--cpus=1·python 3.10, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.31초, 질문마다 그 키의 기록을 처음부터 훑는 풀이는 timeout 30


b = SetBuilder(1185, '이진 탐색 실습 3: 설정의 그때 값, 지연 목표를 맞추는 캐시 크기, 시각 범위의 로그 위치, 버전별 지원 정책',
               '파이썬 solution 함수를 써서 이진 탐색 문제를 더 풉니다. 키마다 쌓인 설정 변경 기록에서 특정 시각의 값을 찾고, 평균 지연 목표를 맞추는 가장 작은 캐시 크기를 '
               'LRU 시뮬레이션을 판정으로 써서 구하고, 스택 추적이 섞인 로그에서 시각 범위의 바이트 위치를 찾고, 버전마다 지원 정책을 정책표에서 찾습니다.',
               'linux', '알고리즘', 133, 86, '🎯',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: collections.OrderedDict", "url": "https://docs.python.org/3/library/collections.html#collections.OrderedDict"}], 1185)
b.use_case = '"그 시각에 무슨 값이었나", "캐시를 얼마나 잡아야 하나", "그 시간대 로그는 파일 어디부터 어디까지인가" 를 기록이 커져도 질문마다 바로 답할 수 있어요.'


fn(b, 'snapshot_get', '설정 키마다 그 시각의 값', 'changes, queries',
    r'''
설정이 바뀐 기록 `changes` 에 `[시각, 키, 값]` 이 시각순으로 들어 있습니다. 값이 `"-"` 이면 그 키를 지운 것입니다. 같은 시각에 같은 키를 여러 번 바꿨으면 뒤에 있는 기록이 남습니다.

`queries` 의 `[키, 시각]` 마다 **그 시각에 그 키의 값**을 구해 차례로 반환하세요. 바로 그 시각의 변경까지 반영합니다. 지워져 있거나 아직 한 번도 쓰지 않은 키면 `"none"` 입니다.
''', r'''
0 ≤ `changes`, `queries` 의 길이 ≤ 150,000
''',
    [([[100, 'pool', '20'], [130, 'timeout', '5'], [160, 'pool', '40'], [160, 'pool', '50'], [200, 'timeout', '-']], [['pool', 99], ['pool', 159], ['pool', 160], ['timeout', 210]]),
     ([[1, 'a', 'x']], [['a', 1], ['b', 1]])],
    ['- pool, 99 → 100 에 처음 썼으니 아직 `none`\n- pool, 159 → 100 에 쓴 `20`\n- pool, 160 → 160 에 두 번 바꿨고 뒤의 `50`\n- timeout, 210 → 200 에 지워져 `none`',
     '바로 그 시각의 변경도 반영하니 `x`, b 는 쓴 적이 없어 `none` 입니다.'],
    '키마다 시각 목록과 값 목록을 따로 모아 두면(이미 시각순) 질문은 "그 키의 시각 중 질문 시각 이하인 마지막 위치" 찾기입니다. `bisect_right` 를 쓰면 같은 시각 가운데 맨 뒤가 잡힙니다. 질문마다 그 키의 기록을 처음부터 훑으면 시간이 모자랍니다.',
    r'''
from bisect import bisect_right

def solution(changes, queries):
    times, values = {}, {}              # 키마다 시각 목록과 값 목록
    for t, key, value in changes:
        times.setdefault(key, []).append(t)
        values.setdefault(key, []).append(value)
    answer = []
    for key, t in queries:
        i = bisect_right(times.get(key, []), t) - 1     # t 이하인 마지막 변경
        value = values[key][i] if i >= 0 else '-'
        answer.append('none' if value == '-' else value)
    return answer
''', r'''
키마다 기록이 시각순이라 정렬이 필요 없다. 질문마다 O(log 그 키의 기록 수)
삭제를 기록에서 지우지 않고 '-' 표시로 남겨야 '삭제 뒤의 그 시각'을 바르게 답한다(etcd·MVCC 저장소의 툼스톤과 같은 생각)
bisect_left 를 쓰면 같은 시각 변경이 빠지고, 같은 시각 여러 줄 중 앞줄이 잡힌다
''',
    gen=r'''
import random, bisect
def gen(r, n, q, keys, span):
    ks = [f'cfg/{r.choice(["db", "cache", "web", "auth"])}.{i}' for i in range(keys)]
    ts = sorted(r.randint(1, span) for _ in range(n))
    rows = []
    for t in ts:
        k = r.choice(ks)
        v = '-' if r.random() < 0.1 else f'v{r.randint(1, 999)}'
        rows.append(f'{t} {k} {v}')
    qs = []
    for _ in range(q):
        k = r.choice(ks) if r.random() < 0.95 else 'cfg/none.x'
        t = r.choice(ts) if r.random() < 0.3 and ts else r.randint(0, span + 5)
        qs.append(f'{k} {t}')
    return f'{n} {q}\n' + ''.join(x + '\n' for x in rows) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11851)
    cs = ['0 1\na 5\n', '1 3\n10 a x\na 9\na 10\nb 10\n', '2 2\n10 a x\n10 a y\na 10\na 11\n',
          '3 4\n5 a x\n8 a -\n12 a z\na 7\na 8\na 11\na 12\n', '2 2\n3 a -\n4 b q\na 3\nb 3\n',
          '4 3\n1 k p\n1 k -\n2 j r\n2 j s\nk 1\nj 2\nj 1\n']
    cs += [gen(r, 20, 20, 3, 30), gen(r, 500, 500, 20, 400), gen(r, 3000, 3000, 5, 100000)]
    return cs
def big():
    return gen(random.Random(11852), 150000, 150000, 15, 10 ** 9)
''',
    read='([[int(x.split()[0]), *x.split()[1:]] for x in L[1:1+int(t[0])]], [[x.split()[0], int(x.split()[1])] for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join("NONE" if x == "none" else x for x in r)',
    brute=r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    hist = {}
    for x in ls[1:1 + n]:
        t, k, v = x.split()
        h = hist.setdefault(k, ([], []))
        h[0].append(int(t)); h[1].append(v)
    out = []
    for x in ls[1 + n:1 + n + q]:
        k, t = x.split()
        h = hist.get(k)
        i = bisect.bisect_right(h[0], int(t)) - 1 if h else -1
        out.append(h[1][i] if i >= 0 and h[1][i] != '-' else 'NONE')
    return '\n'.join(out)
''')

fn(b, 'cache_size', '평균 지연 목표를 맞추는 가장 작은 캐시', 'hit_ms, miss_ms, goal, keys',
    r'''
캐시에 있는 키는 `hit_ms`, 없는 키는 `miss_ms` 만에 응답합니다. `keys` 는 요청된 키를 차례로 적은 목록입니다. 캐시는 비어서 시작하고, 없던 키는 캐시에 넣으며, 자리가 넘치면 **가장 오래전에 쓴 키**를 내보냅니다(LRU).

요청들의 **평균 응답 시간이 `goal` 이하**가 되는 가장 작은 캐시 크기(키 개수)를 반환하세요. 모든 키를 담을 만큼 커도 안 되면 `-1` 입니다.
''', r'''
1 ≤ `keys` 의 길이 ≤ 40,000
서로 다른 키 ≤ 20,000
0 ≤ `hit_ms` < `miss_ms`
''',
    [(1, 20, 9, ['/a', '/b', '/a', '/c', '/b', '/a', '/d', '/c', '/a', '/b']),
     (1, 10, 5, ['x', 'y'])],
    ['요청은 10개입니다.\n\n- 크기 3: 실패 6번, 적중 4번 → (6 × 20 + 4 × 1) ÷ 10 = 12.4 → 안 됨\n- 크기 4: 네 키를 모두 담아 처음 네 번만 실패 → (4 × 20 + 6 × 1) ÷ 10 = 8.6 → 됨\n\n답은 **4** 입니다.',
     '두 키 모두 처음이라 캐시가 아무리 커도 평균이 10 입니다. 답은 **-1** 입니다.'],
    'LRU 캐시는 크기가 커져도 적중이 줄지 않습니다. 그래서 1 과 서로 다른 키 수 사이에서 **크기 자체를 이진 탐색**할 수 있습니다. 판정은 요청을 처음부터 한 번 흉내 내 실패 수를 세는 것이고, `OrderedDict` 의 `move_to_end` 와 `popitem(last=False)` 가 LRU 를 O(1) 로 해 줍니다. 크기를 1부터 하나씩 늘려 보면 수천 번 돌려야 합니다.',
    r'''
from collections import OrderedDict

def solution(hit_ms, miss_ms, goal, keys):
    def fits(size):                     # 캐시 크기가 size 일 때 목표를 맞추는가
        cache, miss = OrderedDict(), 0
        for k in keys:
            if k in cache:
                cache.move_to_end(k)
            else:
                miss += 1
                cache[k] = True
                if len(cache) > size:
                    cache.popitem(last=False)
        return (len(keys) - miss) * hit_ms + miss * miss_ms <= goal * len(keys)

    lo, hi = 1, len(set(keys))
    if not fits(hi):
        return -1
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
''', r'''
판정 O(요청 수) × 탐색 O(log 키 수). 키를 모두 담는 크기에서도 처음 한 번씩은 실패(콜드 미스)라 -1 이 나올 수 있다
단조성은 LRU 의 성질이다. FIFO 캐시는 크기를 늘려도 실패가 늘 수 있어(Belady 의 역설) 이 탐색을 그대로 쓸 수 없다
크기마다 따로 돌리지 않고 요청마다 '마지막 사용 뒤 서로 다른 키 수'(스택 거리)를 한 번에 구해 모든 크기의 적중을 얻는 방법도 있다
''',
    gen=r'''
import random, collections
def gen(r, n, keys, hot, h, mi, lim):
    ks = [f'/api/item/{i}' for i in range(keys)]
    reqs = [r.choice(ks[:hot]) if r.random() < 0.85 else r.choice(ks) for _ in range(n)]
    return f'{h} {mi} {lim}\n' + ''.join(x + '\n' for x in reqs)
def cases():
    r = random.Random(11853)
    cs = ['1 10 10\n/a\n', '1 10 1\n/a\n', '1 10 4\n/a\n/a\n/a\n', '1 10 6\n/a\n/b\n/a\n/b\n', '1 10 5\n/a\n/b\n/a\n/b\n',
          '1 10 7\n/a\n/b\n/c\n/a\n/b\n/c\n', '2 3 3\n/a\n/b\n/c\n', '1 21 11\n/a\n/b\n/c\n/a\n/d\n/b\n/a\n/c\n']
    cs += [gen(r, 40, 12, 5, 1, 30, 12), gen(r, 600, 150, 40, 2, 50, 12), gen(r, 3000, 800, 300, 1, 40, 9), gen(r, 300, 100, 30, 1, 40, 3)]
    return cs
def big():
    return gen(random.Random(11854), 40000, 20000, 3000, 1, 40, 12)
''',
    read='(*I(t[:3]), t[3:])', show='"impossible" if r == -1 else str(r)',
    brute=r'''
import random, collections
def misses(reqs, c):
    od, m = collections.OrderedDict(), 0
    for k in reqs:
        if k in od: od.move_to_end(k)
        else:
            m += 1; od[k] = 1
            if len(od) > c: od.popitem(last=False)
    return m
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    h, mi, lim = map(int, ls[0].split())
    reqs = [x.strip() for x in ls[1:]]
    n = len(reqs)
    ok = lambda c: (n - misses(reqs, c)) * h + misses(reqs, c) * mi <= lim * n
    lo, hi = 1, len(set(reqs))
    if not ok(hi): return 'impossible'
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid): hi = mid
        else: lo = mid + 1
    return str(lo)
''')

fn(b, 'log_slice', '시각 범위에 든 로그는 몇 줄인가', 'logs, queries',
    r'''
로그 파일의 줄이 `logs` 에 차례로 들어 있습니다. 보통 `2026-12-15T10:00:01` 모양의 시각으로 시작하지만, **공백으로 시작하는 줄**은 바로 앞 기록에 딸린 줄(오류 추적 등)입니다. 시각은 앞에서 뒤로 갈수록 같거나 커집니다.

`queries` 의 `[시작, 끝]` 마다, 시각이 **시작 이상 끝 미만**인 기록이 딸린 줄까지 **모두 몇 줄**인지 구해 차례로 반환하세요.
''', r'''
1 ≤ `logs` 의 길이 ≤ 190,000
0 ≤ `queries` 의 길이 ≤ 100,000
첫 줄은 늘 시각으로 시작합니다
''',
    [(['2026-12-15T10:00:01 start', '2026-12-15T10:00:03 db fail', '  Traceback', '  at db.connect', '2026-12-15T10:00:03 retry', '2026-12-15T10:00:07 slow'], [['2026-12-15T10:00:02', '2026-12-15T10:00:07'], ['2026-12-15T10:00:07', '2026-12-15T10:00:07']]),
     (['2026-12-15T10:00:01 a'], [['2026-12-15T10:00:01', '2026-12-15T10:00:02']])],
    ['- 10:00:02 이상 10:00:07 미만: db fail 과 딸린 두 줄, retry → 4줄. 10:00:07 의 slow 는 빠집니다\n- 시작과 끝이 같으면 들 수 있는 시각이 없어 0줄',
     '시작 시각은 포함하므로 1줄입니다.'],
    '기록이 시작하는 줄마다 시각과 줄 번호를 모으고, 맨 끝에 전체 줄 수를 하나 더 붙여 두세요. 그러면 기록 i 부터 j 앞까지의 줄 수는 `줄 번호[j] - 줄 번호[i]` 입니다. i 와 j 는 `bisect_left` 로 찾습니다. 같은 모양의 시각 문자열은 그대로 비교해도 시간 순서입니다.',
    r'''
from bisect import bisect_left

def solution(logs, queries):
    times, first = [], []               # 기록마다 시각과, 그 기록이 시작하는 줄 번호
    for i, line in enumerate(logs):
        if not line.startswith(' '):
            times.append(line[:19])
            first.append(i)
    first.append(len(logs))             # 맨 끝
    answer = []
    for start, end in queries:
        i, j = bisect_left(times, start), bisect_left(times, end)
        answer.append(max(0, first[j] - first[i]))
    return answer
''', r'''
기록 시작 위치를 모으는 데 O(N) 한 번 + 질문마다 O(log 기록 수). 딸린 줄은 시작 목록에 넣지 않는다
질문마다 기록을 훑으면 12만 줄 × 10만 질문이다
''',
    gen=r'''
import random, bisect
def stamp(s):
    return f'2026-12-15T{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'
def gen(r, entries, q, span):
    secs = sorted(r.randint(0, span) for _ in range(entries))
    lines = []
    for s in secs:
        lv = r.choice(['INFO', 'INFO', 'WARN', 'ERROR'])
        lines.append(f'{stamp(s)} {lv} req={r.randint(1, 99999)} ' + 'x' * r.randint(0, 30))
        if lv == 'ERROR' and r.random() < 0.6:
            lines.append('  Traceback (most recent call last):')
            lines += [f'    at mod{r.randint(1, 50)}.fn{r.randint(1, 9)}' for _ in range(r.randint(1, 4))]
    qs = []
    for _ in range(q):
        a = r.choice(secs) if r.random() < 0.3 else r.randint(0, span + 10)
        b = a + r.choice([0, 1, r.randint(1, 60), r.randint(60, 3600)])
        if r.random() < 0.2 and secs: b = r.choice(secs)
        if b < a: a, b = b, a
        qs.append(f'{stamp(a)} {stamp(b)}')
    return f'{len(lines)} {q}\n' + ''.join(x + '\n' for x in lines) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11855)
    t = lambda s: stamp(s)
    cs = ['1 1\n' + t(5) + ' INFO a\n' + t(0) + ' ' + t(5) + '\n',
          '1 2\n' + t(5) + ' INFO a\n' + t(5) + ' ' + t(6) + '\n' + t(5) + ' ' + t(5) + '\n',
          '3 2\n' + t(1) + ' ERROR x\n  at a\n' + t(2) + ' INFO y\n' + t(1) + ' ' + t(2) + '\n' + t(2) + ' ' + t(3) + '\n',
          '4 3\n' + t(1) + ' INFO a\n' + t(1) + ' INFO b\n  at c\n' + t(3) + ' INFO d\n' + t(1) + ' ' + t(2) + '\n' + t(2) + ' ' + t(3) + '\n' + t(0) + ' ' + t(9) + '\n']
    cs += [gen(r, 10, 10, 30), gen(r, 300, 300, 2000), gen(r, 3000, 2000, 40000)]
    return cs
def big():
    return gen(random.Random(11856), 120000, 100000, 86399)
''',
    read='(L[1:1+int(t[0])], [x.split() for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
L = sys.stdin.read().split('\n')
n = int(L[0].split()[0])
for x in L[1 + n:]:
    if not x.strip(): continue
    s, e = x.split(); c = 0; on = False
    for y in L[1:1 + n]:
        if y[0] != ' ': on = s <= y.split()[0] < e
        c += on
    print(c)
''')

fn(b, 'version_policy', '클라이언트 버전마다 지원 정책', 'policies, versions',
    r'''
지원 정책표 `policies` 에 `[시작 버전, 끝 버전, 정책]` 이 순서 없이 들어 있습니다. 범위는 양 끝을 포함하고 서로 겹치지 않습니다. 끝 버전이 `"-"` 이면 시작 버전 이상 전부입니다.

`versions` 의 버전마다 해당하는 정책을 찾아 차례로 반환하세요. 없으면 `"unsupported"` 입니다.

버전은 점으로 나눈 칸마다 **숫자로** 비교합니다. `1.10` 은 `1.9` 보다 큽니다. 모자란 칸은 0 으로 봅니다. `1.2` 와 `1.2.0` 은 같습니다.
''', r'''
0 ≤ `policies` 의 길이 ≤ 40,000
0 ≤ `versions` 의 길이 ≤ 80,000
''',
    [([['2.0', '2.3.9', 'stable'], ['1.4', '1.9', 'eol-soon'], ['3.0.0', '-', 'beta'], ['2.5', '2.10', 'lts']], ['1.10.2', '2.3.9.0', '2.9.1', '3']),
     ([['1.0', '1.0', 'old']], ['1', '1.0.1'])],
    ['- `1.10.2`: 1.9 보다 크고 2.0 보다 작아 빈 틈 → `unsupported`\n- `2.3.9.0`: 2.3.9 와 같은 버전 → `stable`\n- `2.9.1`: 2.5 와 2.10 사이 → `lts`\n- `3`: 3.0.0 과 같고 끝이 없음 → `beta`',
     '`1` 은 1.0 과 같아 `old`, `1.0.1` 은 더 커서 `unsupported` 입니다.'],
    '버전을 정수 리스트로 바꾸되 **끝의 0 을 떼면** `1.2` 와 `1.2.0` 이 같아집니다. 정책표를 시작 버전으로 정렬한 뒤 "시작이 이 버전 이하인 마지막 줄"을 `bisect_right` 로 찾고, 그 줄의 끝과 비교하세요. 버전마다 정책표를 훑으면 4만 × 8만 번입니다.',
    r'''
from bisect import bisect_right

def to_key(version):
    parts = [int(p) for p in version.split('.')]
    while parts and parts[-1] == 0:     # 끝의 0 을 떼면 1.2 와 1.2.0 이 같아진다
        parts.pop()
    return parts

def solution(policies, versions):
    rows = sorted((to_key(start), end, name) for start, end, name in policies)
    starts = [r[0] for r in rows]
    answer = []
    for v in versions:
        key = to_key(v)
        i = bisect_right(starts, key) - 1       # 시작이 v 이하인 마지막 줄
        if i >= 0 and (rows[i][1] == '-' or key <= to_key(rows[i][1])):
            answer.append(rows[i][2])
        else:
            answer.append('unsupported')
    return answer
''', r'''
정렬 O(N log N) 한 번 + 버전마다 O(log N). 1157 ip_owner 와 같은 '시작 이하 마지막 구간 + 끝 확인' 틀을 버전 키로 쓴 것
끝의 0 을 떼는 대신 모든 버전을 같은 자릿수로 0 을 채워 맞춰도 된다. 문자열 그대로 비교하면 1.10 < 1.9 가 된다
겹치지 않는다는 보장이 없으면 한 줄만 보는 이 방법은 틀린다(겹치는 구간 중 어느 것이 우선인지 규칙과 다른 구조가 필요)
''',
    gen=r'''
import random, bisect
def show(r, t):
    t = list(t)
    while len(t) > 1 and t[-1] == 0 and r.random() < 0.6: t.pop()
    if r.random() < 0.1: t.append(0)
    return '.'.join(map(str, t))
def rand_ver(r, mj):
    return (r.randint(0, mj), r.randint(0, 12), r.choice([0, 0, r.randint(0, 20)]))
def gen(r, n, q, mj):
    vs = set()
    while len(vs) < 2 * n: vs.add(rand_ver(r, mj))
    vs = sorted(vs)
    rows = []
    for i in range(n):
        a, b = vs[2 * i], vs[2 * i + 1]
        if r.random() < 0.3: b = a
        rows.append([a, b])
    pols = ['lts', 'stable', 'beta', 'eol-soon', 'security-only', 'deprecated']
    text = [f'{show(r, a)} {show(r, b)} {r.choice(pols)}' for a, b in rows]
    if r.random() < 0.7:
        text[-1] = text[-1].split()[0] + ' - ' + text[-1].split()[2]
    r.shuffle(text)
    qs = []
    for _ in range(q):
        if r.random() < 0.35:
            qs.append(show(r, r.choice(vs)))
        else:
            qs.append(show(r, rand_ver(r, mj + 1)))
    return f'{n} {q}\n' + ''.join(x + '\n' for x in text) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11857)
    cs = ['0 2\n1.0\n2\n', '1 4\n1.2 1.4 lts\n1.1.9\n1.2.0\n1.4.0.0\n1.4.1\n', '1 3\n2.0 - stable\n1.99\n2\n30.1\n',
          '2 4\n1.10 1.12 new\n1.2 1.9 old\n1.10\n1.9.5\n1.9\n1.11.3\n', '2 3\n3 3 pin\n1.0.0 2.0.0 base\n3.0.0\n3.0.1\n2.0.0.0\n',
          '3 3\n0.9 0.9 rc\n1 1.5 a\n1.6 - b\n0.9.0\n1.5.1\n1.6\n']
    cs += [gen(r, 6, 15, 3), gen(r, 200, 300, 20), gen(r, 2000, 3000, 300)]
    return cs
def big():
    return gen(random.Random(11858), 40000, 80000, 4000)
''',
    read='([x.split() for x in L[1:1+int(t[0])]], [x.strip() for x in L[1+int(t[0]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, bisect
def ver(s):
    t = [int(p) for p in s.split('.')]
    while len(t) > 1 and t[-1] == 0: t.pop()
    return tuple(t)
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    rows = []
    for x in ls[1:1 + n]:
        a, b, p = x.split()
        rows.append((ver(a), None if b == '-' else ver(b), p))
    rows.sort()
    starts = [x[0] for x in rows]
    out = []
    for x in ls[1 + n:1 + n + q]:
        v = ver(x.strip())
        i = bisect.bisect_right(starts, v) - 1
        out.append(rows[i][2] if i >= 0 and (rows[i][1] is None or v <= rows[i][1]) else 'unsupported')
    return '\n'.join(out)
''')

if __name__ == '__main__':
    preview(b)
