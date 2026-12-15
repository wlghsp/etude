import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1185: 알고리즘 단원 133(이진 탐색) 실습 세트 3 — 1171 뒤. 코드 실습만 4개(퀴즈 없음), set1166 과 같은 모양.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 3묶음 1182~1189). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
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
SNAP = Lab('snapshot_get', r'''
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
''', '6 6\n100 db.pool 20\n130 db.timeout 5\n160 db.pool 40\n160 db.pool 50\n200 db.timeout -\n250 db.timeout 8\n'
     'db.pool 99\ndb.pool 159\ndb.pool 160\ndb.timeout 210\ndb.timeout 999\ncache.ttl 300\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.10초(답 3507, 서로 다른 키 7466), 캐시 크기를 1부터 하나씩 늘려 보는 풀이는 timeout 30
CACHE = Lab('cache_size', r'''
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
''', '1 20 9\n/a\n/b\n/a\n/c\n/b\n/a\n/d\n/c\n/a\n/b\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.34초, 질문마다 기록을 처음부터 훑는 풀이와 시작만 bisect 하고 끝까지 걸어가며 길이를 더하는 풀이 모두 timeout 30
SLICE = Lab('log_slice', r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    n, q = map(int, ls[0].split())
    ts, st, off = [], [], 0
    for x in ls[1:1 + n]:
        if not x.startswith(' '):
            ts.append(x.split()[0]); st.append(off)
        off += len(x) + 1
    st.append(off)
    out = []
    for x in ls[1 + n:1 + n + q]:
        a, b = x.split()
        i, j = bisect.bisect_left(ts, a), bisect.bisect_left(ts, b)
        out.append(f'{st[i]} {st[j] - st[i]}' if i < j else 'none')
    return '\n'.join(out)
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
''', '9 4\n2026-12-15T10:00:01 INFO start\n2026-12-15T10:00:03 ERROR db fail\n  Traceback\n  at db.connect\n2026-12-15T10:00:03 INFO retry\n'
     '2026-12-15T10:00:07 WARN slow\n2026-12-15T10:00:09 ERROR crash\n  Traceback\n2026-12-15T10:00:12 INFO end\n'
     '2026-12-15T10:00:02 2026-12-15T10:00:08\n2026-12-15T10:00:07 2026-12-15T10:00:07\n2026-12-15T10:00:09 2026-12-15T10:01:00\n2026-12-15T09:00:00 2026-12-15T10:00:02\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.46초, 질문마다 정책표 전체를 훑는 풀이는 timeout 30
VPOL = Lab('version_policy', r'''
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
''', '4 7\n2.0 2.3.9 stable\n1.4 1.9 eol-soon\n3.0.0 - beta\n2.5 2.10 lts\n1.10.2\n2.3.9.0\n2.4\n2.10\n2.9.1\n3\n1.4.0\n', big_limit=3)

b = SetBuilder(1185, '이진 탐색 실습 3: 설정의 그때 값, 지연 목표를 맞추는 캐시 크기, 시각 범위의 로그 위치, 버전별 지원 정책',
               '편집기에 파이썬 코드를 써서 이진 탐색 프로그램을 더 씁니다. 키마다 쌓인 설정 변경 기록에서 특정 시각의 값을 찾고, 평균 지연 목표를 맞추는 가장 작은 캐시 크기를 '
               'LRU 시뮬레이션을 판정으로 써서 구하고, 스택 추적이 섞인 로그에서 시각 범위의 바이트 위치를 찾고, 버전마다 지원 정책을 정책표에서 찾은 뒤, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 133, 86, '🎯',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: collections.OrderedDict", "url": "https://docs.python.org/3/library/collections.html#collections.OrderedDict"}], 1185)
b.use_case = '"그 시각에 무슨 값이었나", "캐시를 얼마나 잡아야 하나", "그 시간대 로그는 파일 어디부터 어디까지인가" 를 기록이 커져도 질문마다 바로 답할 수 있어요.'



def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(SNAP, '설정 키마다 그 시각의 값',
    '`snapshot_get.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 설정 저장소의 변경 기록 `시각 키 값` 으로 **시각 오름차순**(같은 시각이 여러 줄일 수 있음)입니다. '
    '그다음 Q 줄은 질문 `키 시각` 입니다. 질문마다 **그 시각에 그 키가 가졌던 값**을 한 줄씩 출력하세요.\n\n'
    '- 질문 시각과 **같은 시각의 변경도 반영**된 값입니다.\n'
    '- 같은 키를 같은 시각에 여러 번 바꿨으면 **입력에서 나중 줄**이 남습니다.\n'
    '- 값이 `-` 인 기록은 키 삭제입니다. 그 시각에 키가 삭제돼 있었거나 아직 한 번도 쓰이지 않았으면 `NONE` 입니다.\n\n'
    '예시 입력의 답은 `NONE`, `20`, `50`, `NONE`, `8`, `NONE` 입니다(160 에 두 번 쓴 db.pool 은 나중 줄 50, db.timeout 은 200 에 삭제됐다가 250 에 8).',
    '키마다 시각 목록과 값 목록을 따로 모아 두면(입력이 시각순이라 이미 정렬) 질문은 "그 키의 시각 중 질문 시각 이하인 마지막 위치" 찾기입니다. '
    '`bisect_right` 를 쓰면 같은 시각 가운데 맨 뒤(나중 줄)가 잡힙니다. 그 자리 값이 `-` 이면 `NONE` 입니다. 질문마다 그 키의 기록을 처음부터 훑으면 키 하나에 1만 개씩 쌓인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/snapshot_get.py <<'EOF'\nimport sys\nfrom bisect import bisect_right\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\n"
    "times, values = {}, {}\nfor line in lines[1:1 + n]:\n    t, key, val = line.split()\n    times.setdefault(key, []).append(int(t))\n    values.setdefault(key, []).append(val)\n\n"
    "out = []\nfor line in lines[1 + n:1 + n + q]:\n    key, t = line.split()\n    ans = 'NONE'\n    if key in times:\n        i = bisect_right(times[key], int(t)) - 1\n        if i >= 0 and values[key][i] != '-':\n            ans = values[key][i]\n    out.append(ans)\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/snapshot_get.py < /root/algo/snapshot_get_example.txt\n\n"
    "# 키마다 기록이 시각순이라 정렬이 필요 없다. 질문마다 O(log 그 키의 기록 수)\n"
    "# 삭제를 기록에서 지우지 않고 '-' 표시로 남겨야 '삭제 뒤의 그 시각'을 바르게 답한다(etcd·MVCC 저장소의 툼스톤과 같은 생각)\n"
    "# bisect_left 를 쓰면 같은 시각 변경이 빠지고, 같은 시각 여러 줄 중 앞줄이 잡힌다")

lab(CACHE, '평균 지연 목표를 맞추는 가장 작은 캐시',
    '`cache_size.py` 의 입력 첫 줄은 `H M L` 로, 캐시 적중 한 번의 지연 H ms, 실패 한 번의 지연 M ms(H < M), 목표 평균 지연 L ms 입니다. 다음 줄부터 요청된 키가 시간순으로 하나씩 있습니다(1개 이상).\n\n'
    '- 캐시는 **LRU** 입니다. 빈 캐시에서 시작하고, 캐시에 있는 키는 적중(가장 최근으로 갱신), 없으면 실패이고 캐시에 넣으며, 크기 C 를 넘으면 **가장 오래 쓰이지 않은 키**를 뺍니다.\n'
    '- 평균 지연은 `(적중 수 × H + 실패 수 × M) / 요청 수` 이고, 목표는 **L 이하**(같아도 됨)입니다.\n\n'
    '목표를 맞추는 **가장 작은 크기 C(1 이상)** 를 출력하세요. 캐시가 모든 키를 담을 만큼 커도 목표에 못 미치면 `impossible` 입니다.\n\n'
    '예시 입력의 답은 `4` 입니다(크기 4 면 실패 4번·적중 6번으로 (6 + 80) / 10 = 8.6 ≤ 9, 크기 3 이면 실패 6번으로 (4 + 120) / 10 = 12.4).',
    'LRU 는 크기가 커져도 적중이 줄지 않습니다(크기 C 캐시의 내용은 늘 크기 C+1 캐시 내용의 일부). 그래서 "크기 C 로 목표를 맞추나" 는 C 에 대해 단조이고, '
    '1 과 서로 다른 키 수 사이에서 **C 자체를 이진 탐색**할 수 있습니다. 판정은 요청을 처음부터 한 번 흉내 내 실패 수를 세는 것이고, `OrderedDict` 의 `move_to_end`·`popitem(last=False)` 가 LRU 를 O(1) 로 해 줍니다. '
    '나눗셈 대신 `적중×H + 실패×M ≤ L×요청 수` 로 비교하면 소수 오차가 없습니다. 크기를 1부터 하나씩 늘려 보면 답이 수천일 때 시뮬레이션을 수천 번 돌립니다.',
    "cat > /root/algo/cache_size.py <<'EOF'\nimport sys\nfrom collections import OrderedDict\n\nlines = [x.strip() for x in sys.stdin.read().split('\\n') if x.strip()]\nh, m, lim = map(int, lines[0].split())\nreqs = lines[1:]\nn = len(reqs)\n\n"
    "def misses(cap):\n    cache, miss = OrderedDict(), 0\n    for k in reqs:\n        if k in cache:\n            cache.move_to_end(k)\n        else:\n            miss += 1\n            cache[k] = True\n            if len(cache) > cap:\n                cache.popitem(last=False)\n    return miss\n\n"
    "def ok(cap):\n    miss = misses(cap)\n    return (n - miss) * h + miss * m <= lim * n\n\n"
    "lo, hi = 1, len(set(reqs))\nif not ok(hi):\n    print('impossible')\nelse:\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if ok(mid):\n            hi = mid\n        else:\n            lo = mid + 1\n    print(lo)\nEOF\n"
    "python3 /root/algo/cache_size.py < /root/algo/cache_size_example.txt\n\n"
    "# 판정 O(요청 수) × 탐색 O(log 키 수). 키를 모두 담는 크기에서도 처음 한 번씩은 실패(콜드 미스)라 impossible 이 생긴다\n"
    "# 단조성은 LRU 의 성질이다. FIFO 캐시는 크기를 늘려도 실패가 늘 수 있어(Belady 의 역설) 이 탐색을 그대로 쓸 수 없다\n"
    "# 크기마다 따로 돌리지 않고 요청마다 '마지막 사용 뒤 서로 다른 키 수'(스택 거리)를 한 번에 구해 모든 크기의 적중을 얻는 방법도 있다")

lab(SLICE, '시각 범위의 로그가 파일 어디에 있나',
    '`log_slice.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 로그 파일 내용, 그다음 Q 줄은 질문 `시작시각 끝시각` 입니다.\n\n'
    '- 로그 줄이 시각(`2026-12-15T10:00:01` 꼴)으로 시작하면 새 기록이고, **공백으로 시작하는 줄은 바로 앞 기록에 이어진 줄**(스택 추적 등)입니다. 첫 줄은 늘 새 기록이고, 기록의 시각은 오름차순(같은 시각 가능)입니다.\n'
    '- 질문마다 시각이 **시작시각 이상, 끝시각 미만**인 기록 전체(이어진 줄 포함)가 파일에서 차지하는 범위를 `시작바이트 길이` 로 출력하세요. 해당 기록이 없으면 `none` 입니다.\n'
    '- 바이트 위치는 로그 첫 줄 맨 앞이 0 이고, 줄마다 글자 수 + 1(줄바꿈)입니다. 로그는 모두 ASCII 입니다.\n\n'
    '예시 입력의 답은 `31 123`, `none`, `154 73`, `0 31` 입니다(10:00:02 이상 10:00:08 미만은 둘째 기록부터 넷째 기록까지라 31 바이트부터 123 바이트, 시작과 끝이 같은 둘째 질문은 빈 범위).',
    '기록이 시작하는 줄마다 `(시각, 바이트 위치)` 를 모으고, 맨 끝에 파일 전체 길이를 하나 더 붙여 두세요. 그러면 기록 i 부터 j-1 까지의 범위는 `위치[i]` 부터 `위치[j] - 위치[i]` 바이트입니다. '
    'i 는 "처음으로 시작시각 이상", j 는 "처음으로 끝시각 이상" 인 기록이고, 같은 꼴의 시각 문자열은 그대로 비교해도 시간 순서입니다. 질문마다 기록을 훑으면 12만 줄 × 10만 질문입니다.',
    "cat > /root/algo/log_slice.py <<'EOF'\nimport sys\nfrom bisect import bisect_left\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\n\n"
    "stamps, pos, off = [], [], 0\nfor line in lines[1:1 + n]:\n    if not line.startswith(' '):\n        stamps.append(line.split()[0])\n        pos.append(off)\n    off += len(line) + 1\npos.append(off)\n\n"
    "out = []\nfor line in lines[1 + n:1 + n + q]:\n    a, b = line.split()\n    i = bisect_left(stamps, a)\n    j = bisect_left(stamps, b)\n    out.append(f'{pos[i]} {pos[j] - pos[i]}' if i < j else 'none')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/log_slice.py < /root/algo/log_slice_example.txt\n\n"
    "# 기록 시작 위치 O(N) 한 번 + 질문마다 O(log 기록 수). 이어진 줄은 기록 시작 목록에 넣지 않고 길이만 더한다\n"
    "# 답을 알면 tail -c +$((시작+1)) 파일 | head -c 길이 로 그 부분만 꺼낼 수 있다\n"
    "# 파일이 너무 커서 다 못 읽으면 바이트 위치로 seek 해 줄 머리를 맞추며 이진 탐색한다(이어진 줄이면 다음 시각 줄까지 넘긴다)")

lab(VPOL, '클라이언트 버전마다 지원 정책',
    '`version_policy.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 지원 정책표 `시작버전 끝버전 정책`, 그다음 Q 줄은 클라이언트 버전입니다. 버전마다 그 버전이 든 줄의 정책을, 어느 줄에도 없으면 `unsupported` 를 한 줄씩 출력하세요.\n\n'
    '- 버전은 점으로 나뉜 수이고 **앞자리부터 수의 크기로** 비교합니다(`1.10` 은 `1.9` 보다 큼). 자릿수가 다르면 모자란 자리를 0 으로 봅니다(`1.2` 와 `1.2.0` 은 같은 버전).\n'
    '- 범위는 양 끝을 포함하고 서로 겹치지 않습니다. 끝버전이 `-` 이면 시작버전 이상 전부입니다.\n'
    '- 정책표는 **정렬돼 있지 않습니다.**\n\n'
    '예시 입력의 답은 `unsupported`, `stable`, `unsupported`, `lts`, `lts`, `beta`, `eol-soon` 입니다(1.10.2 는 1.9 보다 크고 2.0 보다 작아 빈 틈, 2.3.9.0 은 2.3.9 와 같음).',
    '버전을 정수 튜플로 바꾸되 **끝의 0 을 떼면** `(1, 2)` 와 `(1, 2, 0)` 이 같아집니다(파이썬은 `(1, 2) < (1, 2, 0)` 이라 떼지 않으면 틀림). '
    '정책표를 시작버전으로 정렬한 뒤 "시작이 질문 버전 이하인 마지막 줄" 을 `bisect_right(시작 목록, 버전) - 1` 로 찾고, 그 줄의 끝(없으면 열린 끝)과 비교하세요. 버전마다 정책표를 훑으면 4만 줄 × 8만 버전입니다.',
    "cat > /root/algo/version_policy.py <<'EOF'\nimport sys\nfrom bisect import bisect_right\n\ndef ver(s):\n    parts = [int(p) for p in s.split('.')]\n    while len(parts) > 1 and parts[-1] == 0:\n        parts.pop()\n    return tuple(parts)\n\n"
    "lines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\nrules = []\nfor line in lines[1:1 + n]:\n    a, b, pol = line.split()\n    rules.append((ver(a), None if b == '-' else ver(b), pol))\nrules.sort(key=lambda r: r[0])\nstarts = [r[0] for r in rules]\n\n"
    "out = []\nfor line in lines[1 + n:1 + n + q]:\n    v = ver(line.strip())\n    i = bisect_right(starts, v) - 1\n    if i >= 0 and (rules[i][1] is None or v <= rules[i][1]):\n        out.append(rules[i][2])\n    else:\n        out.append('unsupported')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/version_policy.py < /root/algo/version_policy_example.txt\n\n"
    "# 정렬 O(N log N) 한 번 + 버전마다 O(log N). 1157 ip_owner 와 같은 '시작 이하 마지막 구간 + 끝 확인' 틀을 버전 키로 쓴 것\n"
    "# 끝의 0 을 떼는 대신 모든 버전을 같은 자릿수로 0 을 채워 맞춰도 된다. 문자열 그대로 비교하면 1.10 < 1.9 가 된다\n"
    "# 겹치지 않는다는 보장이 없으면 한 줄만 보는 이 방법은 틀린다(겹치는 구간 중 어느 것이 우선인지 규칙과 다른 구조가 필요)")

if __name__ == '__main__':
    preview(b)
