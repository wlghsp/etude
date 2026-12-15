import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1311: 알고리즘 단원 133(이진 탐색) 실습 4 — display_order 88(1193 심화·1303 과 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(퀴즈 없음), 쉬움→보통. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다. 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1156(이진 탐색 조건·bisect_left·같은 값 세기·처음 깨진 빌드 terminal·시간 구간 세기), 1157(range_count·min_capacity·ip_owner·last_release),
#   1171(min_rate·tier_bill·ring_log·fair_cap), 1177(실수 답·값으로 K 번째·fill_level·kth_latency·window_overlap), 1185(snapshot_get·cache_size·log_slice·version_policy),
#   1193(free_uid·replica_spread·cheapest_type), 1303(no_rollback LIS·mem_place best fit·first_reach 누적 최댓값), 1199 min_workers, 1307 퀴즈(예약 겹침을 이분 탐색으로).
#   기존은 "정렬된 목록에서 값·구간 찾기" 와 "답을 정하고 판정 함수(O(N) 시뮬레이션)로 확인" 이 대부분이다. 여기서는 그 둘이 아닌 쓰임을 다룬다:
#   - fanout: 판정이 거듭제곱 한 번인 정수 거듭제곱근. 핵심은 실수 `N ** (1/d)` 가 10¹⁵ 를 넘는 정수에서 틀린다는 것(정확한 정수 비교로 경계 찾기). 1177 실수 답 퀴즈는 실수 이분 탐색의 종료 조건이었다.
#   - usl_peak: 오르다 내리는 함수의 꼭대기 찾기. 값 자체가 아니라 "이웃끼리 비교한 결과(오르는 중인가)" 가 단조라는 점을 이분 탐색한다(봉우리 찾기). 기존 판정은 모두 값이 커질수록 참·거짓이 한 번 바뀌는 조건이었다.
#   - s3_list: 정렬된 키에서 bisect 로 **한 하위 경로 전체를 건너뛰기**(구분자 목록). 1157 range_count·1185 log_slice 는 구간 양 끝을 찾아 개수·위치를 냈고, 여기는 출력 하나마다 다음 묶음의 시작으로 뛰어 출력 수에 비례하게 만든다.
#   - first_cycle: 선언이 하나씩 늘 때 처음 순환이 생기는 시점. "앞 L 개로 순환이 있는가" 가 L 에 단조라 L 을 이분 탐색하고 판정은 진입 차수 정렬 한 번이다(시점 이분 탐색).
#     1156 처음 깨진 빌드는 외부 점검 명령을 절반씩 부르는 터미널 실습이었고, 여기는 한 번에 갱신하기 어려운 성질(방향 그래프의 순환)을 앞부분마다 처음부터 판정해 O(E log E) 로 만든다. 1180 cycle_path 는 고정된 그래프의 순환 찾기다.
#   같은 6묶음과도 다르다: 1314 mutual_deps 는 모든 순환 묶음 나누기(코사라주), 1315 window_value 의 bisect 는 표 채우기에서 직전 예약 찾기이고, 여기 first_cycle 은 시점을 이진 탐색한다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.04초(위쪽 끝을 칸 수로 둔 이진 탐색도 0.57초라 통과), f 를 1씩 올리는 풀이는 timeout 30(질의 3000). 실수 `칸 ** (1/단수)` 올림은 숨은 입력 119줄이 틀림
FAN = Lab('fanout', r'''
import random
def root_up(need, d):
    hi = 1
    while hi ** d < need: hi *= 2
    lo = hi // 2 + 1 if hi > 1 else 1
    while lo < hi:
        m = (lo + hi) // 2
        if m ** d >= need: hi = m
        else: lo = m + 1
    return lo
def solve(inp):
    out = []
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 3: continue
        n, d, c = map(int, f)
        out.append(str(root_up(-(-n // c), d)))
    return '\n'.join(out)
def gen(r, q, nmax_exp):
    rows = []
    for _ in range(q):
        d, c = r.randint(1, 60), r.choice([1, 1, r.randint(1, 10 ** 9)])
        k = r.randint(1, 10 ** r.randint(1, max(1, nmax_exp // d)))
        n = k ** d * c + r.choice([-1, 0, 1, r.randint(-c, c)])
        n = min(max(n, 1), 10 ** 60)
        rows.append(f'{n} {d} {c}')
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13111)
    cs = ['', '1 1 1\n', '1 60 1\n', '5 3 10\n', '10 1 3\n', '9 1 3\n', '1000 3 1\n999 3 1\n1001 3 1\n',
          f'{10 ** 30} 2 1\n{10 ** 30 + 1} 2 1\n{10 ** 30 - 1} 2 1\n',
          f'{(10 ** 15 + 7) ** 2} 2 1\n{(10 ** 15 + 7) ** 2 + 1} 2 1\n{(10 ** 15 + 7) ** 2 - 1} 2 1\n',
          f'{(2 ** 64 + 3) ** 3 * 7} 3 7\n{(2 ** 64 + 3) ** 3 * 7 + 1} 3 7\n{3 ** 120} 40 1\n{3 ** 120 + 1} 40 1\n{10 ** 60} 60 1\n{10 ** 60} 1 1\n{10 ** 60} 7 1000000000\n',
          f'{2 ** 59} 59 1\n{2 ** 59 + 1} 59 1\n{2 ** 199} 1 1\n']
    cs += [gen(r, 30, 30), gen(r, 300, 60)]
    for c in cs:
        for x in c.split('\n'):
            if not x: continue
            n, d, cc = map(int, x.split())
            assert 1 <= n <= 10 ** 60 and 1 <= d <= 60 and 1 <= cc <= 10 ** 9, x
    return cs
def big():
    return gen(random.Random(13112), 3000, 60)
''', '1000 3 1\n1001 3 1\n5000 2 10\n7 4 10\n1000000000000000000000000000001 2 1\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.08초, c 를 1부터 올리며 이웃과 비교하는 풀이는 timeout 30(서비스 3000, 꼭대기 대부분 10⁵~10⁶)
USL = Lab('usl_peak', r'''
import random
def x_frac(lam, s, k, c):
    return lam * c * 10 ** 12, 10 ** 12 + s * 10 ** 6 * (c - 1) + k * c * (c - 1)
def rising(lam, s, k, c):
    a, b = x_frac(lam, s, k, c); p, q = x_frac(lam, s, k, c + 1)
    return p * b > a * q
def solve(inp):
    out = []
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 5: continue
        name, lam, s, k, m = f[0], *map(int, f[1:])
        lo, hi = 1, m
        while lo < hi:
            c = (lo + hi) // 2
            if rising(lam, s, k, c): lo = c + 1
            else: hi = c
        a, b = x_frac(lam, s, k, lo)
        out.append(f'{name} {lo} {a // b}')
    return '\n'.join(out)
def gen(r, q, kmax, smax):
    rows = []
    for i in range(q):
        m = r.choice([10 ** 12, r.randint(1, 2000), r.randint(1, 10 ** 7)])
        rows.append(f'svc{i:05d} {r.randint(1, 10 ** 6)} {r.randint(0, smax)} {r.randint(1, kmax)} {m}')
    return ''.join(x + '\n' for x in rows)
def cases():
    r = random.Random(13113)
    cs = ['', 'a 100 0 1 1\n', 'a 100 1000000 1 1000\n', 'a 100 0 1000000000000 1000\n', 'a 7 0 1 1000000000000\n',
          'tie 100 999001 1000 1000000\ntie2 100 999001 1000 999\ntie3 100 999001 1000 1000\n',   # 999 와 1000 이 같은 값
          'a 1000 50000 100000 3082\nb 1000 50000 100000 3083\nc 1000 50000 100000 3081\n',
          'x 1 999999 1 10\ny 1000000 0 999999999999 2\n']
    cs += [gen(r, 20, 10 ** 12, 10 ** 6), gen(r, 200, 10 ** 6, 10 ** 6), gen(r, 200, 100, 1000)]
    for c in cs:
        for x in c.split('\n'):
            if not x: continue
            f = x.split(); lam, s, k, m = map(int, f[1:])
            assert len(f) == 5 and 1 <= lam <= 10 ** 6 and 0 <= s <= 10 ** 6 and 1 <= k <= 10 ** 12 and 1 <= m <= 10 ** 12, x
    return cs
def big():
    return gen(random.Random(13114), 3000, 30, 100000)
''', 'api 1000 50000 100000 1000\nsearch 500 20000 2000000 100000\nbatch 200 1000000 5 50\ncache 100 999001 1000 1000000\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.25초, 묶음 안 키를 하나씩 넘기는 풀이·질의마다 모든 키를 거르는 풀이 모두 timeout 30(키 20만, 하위 경로마다 1만 개, 질의 1만)
S3 = Lab('s3_list', r'''
import random, bisect
def solve(inp):
    keys, qs, sec = [], [], None
    for x in inp.split('\n'):
        x = x.strip()
        if x in ('--- keys', '--- queries'): sec = x; continue
        if not x or sec is None: continue
        if sec == '--- keys': keys.append(x)
        else:
            p, m = x.split(); qs.append(('' if p == '-' else p, int(m)))
    keys.sort()
    out = []
    for p, m in qs:
        i, items = bisect.bisect_left(keys, p), []
        while i < len(keys) and keys[i].startswith(p) and len(items) < m:
            j = keys[i].find('/', len(p))
            if j < 0:
                items.append(keys[i]); i += 1
            else:
                cp = keys[i][:j + 1]; items.append(cp)
                i = bisect.bisect_left(keys, keys[i][:j] + chr(ord('/') + 1))
        more = i < len(keys) and keys[i].startswith(p)
        out.append(' '.join(items) + (' ...' if more else '') if items else '-')
    return '\n'.join(out)
def gen(r, tops, subs, files, nq, maxm):
    keys = set()
    for t in range(tops):
        for s in range(subs):
            for f in range(files):
                keys.add(f't{t:03d}/d{s:03d}/f{f:03d}.log')
        keys.add(f't{t:03d}-old.tar'); keys.add(f't{t:03d}/index.html')
    keys |= {f'root{i}.txt' for i in range(5)}
    ks = sorted(keys)
    qs = []
    for _ in range(nq):
        z = r.random()
        if z < 0.3: p = '-'
        elif z < 0.6: p = f't{r.randrange(tops):03d}/'
        elif z < 0.75: p = f't{r.randrange(tops):03d}'
        elif z < 0.85: p = f't{r.randrange(tops):03d}/d{r.randrange(subs):03d}/'
        elif z < 0.95: p = r.choice(ks)[:r.randint(1, 12)]
        else: p = 'zz/'
        qs.append(f'{p} {r.randint(1, maxm)}')
    kl = list(keys); r.shuffle(kl)
    return '--- keys\n' + ''.join(k + '\n' for k in kl) + '--- queries\n' + ''.join(q + '\n' for q in qs)
def cases():
    r = random.Random(13115)
    cs = ['', '--- keys\n--- queries\n- 5\n', '--- keys\na.txt\n--- queries\n- 1\nb 3\n',
          '--- keys\na/b\na/c\na-x\na.y\na0\n--- queries\n- 10\na 10\na/ 1\na/ 2\na/ 3\n',     # - 와 . 는 / 보다 앞
          '--- keys\nlogs/\nlogs/a\nlogs//b\n--- queries\nlogs/ 5\nlogs 5\n- 1\n',              # 접두어와 같은 키, 빈 구간
          '--- keys\nx/1/a\nx/1/b\nx/2/a\nx/3\n--- queries\nx/ 2\nx/ 3\nx/ 4\nx/1/ 1\nx/9 1\n']
    cs += [gen(r, 2, 3, 2, 20, 5), gen(r, 5, 20, 10, 300, 12)]
    for c in cs:
        sec = None
        for x in c.split('\n'):
            if x.startswith('---'): sec = x; continue
            if not x: continue
            if sec == '--- keys': assert ' ' not in x
            else:
                p, m = x.split(); assert int(m) >= 1
        ks = c.split('--- queries')[0].split('\n')[1:]
        ks = [k for k in ks if k]; assert len(ks) == len(set(ks))
    return cs
def big():
    return gen(random.Random(13116), 20, 100, 100, 10000, 20)
''', '--- keys\nlogs/2026/01/app.log\nlogs/2026/02/app.log\nlogs/2026-old.tar\nlogs/readme.txt\nimg/a.png\nlogs/2025/12/app.log\nlogs/2026/01/db.log\nindex.html\n'
     '--- queries\n- 10\nlogs/ 10\nlogs/2026/ 1\nlogs/2026/0 5\ntmp/ 5\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.48초, 선언마다 새 선언의 반대 방향으로 따라가 보는 풀이(set·bytearray 방문 표시 둘 다)·선언마다 전체 순환 검사는 모두 timeout 30(서비스 2만 5천, 선언 7만 5천, 답 52500번째)
CYC = Lab('first_cycle', r'''
import random
def has_cycle(n, edges):
    adj = [[] for _ in range(n)]; deg = [0] * n
    for a, b in edges: adj[a].append(b); deg[b] += 1
    st = [v for v in range(n) if deg[v] == 0]; seen = 0
    while st:
        v = st.pop(); seen += 1
        for w in adj[v]:
            deg[w] -= 1
            if deg[w] == 0: st.append(w)
    return seen < n
def solve(inp):
    ids, decl = {}, []
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 2: continue
        decl.append(f)
    e = [(ids.setdefault(a, len(ids)), ids.setdefault(b, len(ids))) for a, b in decl]
    n = len(ids)
    if not has_cycle(n, e): return 'none'
    lo, hi = 1, len(e)
    while lo < hi:
        m = (lo + hi) // 2
        if has_cycle(n, e[:m]): hi = m
        else: lo = m + 1
    return f'{lo} {decl[lo - 1][0]} {decl[lo - 1][1]}'
def gen(r, n, extra, at):
    names = [f'svc{i:05d}' for i in range(n)]
    order = list(range(n)); r.shuffle(order)
    e = [(names[order[i]], names[order[i + 1]]) for i in range(n - 1)]
    for _ in range(extra):
        i = r.randrange(n - 1); j = r.randrange(i + 1, n)
        e.append((names[order[i]], names[order[j]]))
    if at is not None:
        i = r.randrange(n // 3); j = r.randrange(2 * n // 3, n)
        e.insert(int(len(e) * at), (names[order[j]], names[order[i]]))
    return ''.join(f'{a} {b}\n' for a, b in e)
def cases():
    r = random.Random(13117)
    cs = ['', 'a b\n', 'a a\n', 'a b\nb a\n', 'a b\nb c\na c\n', 'a b\na c\nb d\nc d\n',      # 마름모는 순환 아님
          'a b\nb c\nc d\nd b\na b\n', 'x y\ny x\nz z\n', 'a b\na b\nb a\n',
          'web api\napi auth\nauth web\nauth db\n']
    cs += [gen(r, 8, 6, 0.5), gen(r, 8, 6, None), gen(r, 300, 400, 0.6), gen(r, 300, 400, None), gen(r, 3000, 5000, 0.9)]
    for c in cs:
        assert all(len(x.split()) == 2 for x in c.split('\n') if x)
    return cs
def big():
    return gen(random.Random(13118), 25000, 50000, 0.7)
''', 'web api\napi auth\napi db\nauth db\nworker db\ndb cache\ncache auth\nauth web\n', big_limit=3)

b = SetBuilder(1311, '이진 탐색 실습 4: 디렉터리 단수별 하위 개수, 동시성 꼭대기, 버킷 목록 건너뛰기, 처음 생긴 순환 의존',
               '편집기에 파이썬 코드를 써서 정렬된 목록 찾기나 판정 함수 말고도 이진 탐색이 쓰이는 곳을 풉니다. 실수 계산이 틀리는 큰 수의 거듭제곱근을 정수로 찾고, '
               '처리량이 오르다 내리는 동시성의 꼭대기를 이웃끼리 비교해 찾고, 정렬된 객체 키에서 하위 경로를 통째로 건너뛰며 목록을 만들고, '
               '의존 선언이 늘어날 때 처음 순환이 생긴 선언을 앞부분 길이를 절반씩 줄여 찾습니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 133, 88, '🔎',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "AWS 문서: 접두어와 구분자로 객체 목록 보기", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-prefixes.html"}], 1311)
b.use_case = '"참·거짓이 한 번만 바뀌는 것" 이 값·이웃 비교·정렬 위치·시점 어디에 있든 찾아내면, 수십억 번 훑을 일을 몇십 번 확인으로 줄일 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(FAN, '파일을 나눠 담을 디렉터리 단마다 하위 개수',
    '`fanout.py` 의 입력은 줄마다 `파일수 단수 칸당최대` 입니다(1 ≤ 파일수 ≤ 10⁶⁰, 1 ≤ 단수 ≤ 60, 1 ≤ 칸당최대 ≤ 10⁹, 빈 줄은 무시).\n\n'
    '객체 저장소가 파일을 해시로 `단수` 단 디렉터리에 나눠 담습니다. 한 단마다 하위 디렉터리를 f 개씩 만들면 맨 아래 디렉터리는 f^단수 개이고, 맨 아래 디렉터리 하나에는 파일을 `칸당최대` 개까지 둡니다. '
    '모든 파일을 담을 수 있는 **가장 작은 f**(1 이상 정수)를 줄마다 출력하세요.\n\n'
    '예시 입력의 답은 `10`, `11`, `23`, `1`, `1000000000000001` 입니다(1001 개는 10³ = 1000 칸에 못 들어가 11, 5000 개를 10 개씩이면 500 칸이 필요해 22² = 484 로는 모자라 23, 마지막은 10³⁰ + 1 칸이 필요해 10¹⁵ 로는 하나 모자랍니다).',
    '필요한 칸 수는 `올림(파일수 / 칸당최대)` 이고, f 가 커질수록 f^단수 도 커지니 "f^단수 ≥ 칸 수" 가 처음 참이 되는 f 를 이진 탐색하세요. 위쪽 끝은 1 부터 두 배씩 늘려 정하면 됩니다. '
    '`칸 ** (1 / 단수)` 같은 실수 계산은 10¹⁵ 를 넘는 수에서 끝자리가 틀리고(마지막 예시), f 를 1씩 올리면 단수가 1 일 때 10⁶⁰ 번입니다. 판정은 정수 거듭제곱으로만 하세요.',
    "cat > /root/algo/fanout.py <<'EOF'\nimport sys\n\ndef smallest_root(need, d):\n    hi = 1\n    while hi ** d < need:      # 위쪽 끝을 두 배씩 늘려 찾는다\n        hi *= 2\n    lo = 1\n"
    "    while lo < hi:             # f ** d >= need 가 처음 참이 되는 f\n        mid = (lo + hi) // 2\n        if mid ** d >= need:\n            hi = mid\n        else:\n            lo = mid + 1\n    return lo\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) == 3:\n        files, depth, per_dir = map(int, f)\n        cells = (files + per_dir - 1) // per_dir\n        print(smallest_root(cells, depth))\nEOF\n"
    "python3 /root/algo/fanout.py < /root/algo/fanout_example.txt\n\n"
    "# 줄마다 O(비트수 / 단수) 번 거듭제곱. 파이썬 정수는 크기 제한이 없어 비교가 정확하다\n"
    "# float 는 유효 숫자가 약 15~16자리라 (10**15 + 1) ** 2 같은 수의 제곱근을 10**15 로 돌려준다. math.isqrt 는 제곱근만 정확히 준다")

lab(USL, '처리량이 가장 큰 동시 처리 수',
    '`usl_peak.py` 의 입력은 줄마다 `서비스 λ s k M` 입니다(1 ≤ λ ≤ 10⁶, 0 ≤ s ≤ 10⁶, 1 ≤ k ≤ 10¹², 1 ≤ M ≤ 10¹², 모두 정수, 빈 줄은 무시).\n\n'
    '보편 확장성 법칙(USL)으로 어림한 서비스의 처리량은 동시 처리 수 c(1 이상 정수)일 때 `X(c) = λ × c / (1 + σ × (c − 1) + κ × c × (c − 1))` 입니다. 여기서 `σ = s / 10⁶`(경합), `κ = k / 10¹²`(조정 비용)입니다. '
    'c 가 커지면 처리량이 늘다가 어느 지점부터 줄어듭니다.\n\n'
    '서비스마다 **1 이상 M 이하**에서 X(c) 가 가장 큰 c(같으면 **가장 작은 c**)와 그때 처리량의 **소수점 아래 버림** 값을 `서비스 c 처리량` 으로 입력 순서대로 출력하세요. 값은 정확히 비교해야 합니다.\n\n'
    '예시 입력의 답은 `api 1000 19588`, `search 700 21931`, `batch 1 200`, `cache 999 100` 입니다(api 는 3082 근처가 꼭대기지만 M = 1000 까지만 되고, batch 는 σ = 1 이라 늘려도 늘지 않으며, cache 는 999 와 1000 의 처리량이 같아 작은 쪽입니다).',
    'X(c) 자체는 오르다 내리지만, **"X(c + 1) > X(c) 인가(아직 오르는 중인가)"** 는 c 가 커질수록 참에서 거짓으로 한 번만 바뀝니다. 이 조건이 처음 거짓이 되는 c 를 1 ~ M 에서 이진 탐색하세요(끝까지 참이면 M). '
    '분수끼리는 `a/b > p/q` 를 `a × q > p × b` 처럼 정수 곱셈으로 비교하고, 분모·분자에 10¹² 를 곱해 σ·κ 를 정수로 만드세요. 꼭대기 근처는 이웃 값이 거의 같아 실수 비교가 틀리고, c 를 1씩 올리면 서비스마다 수십만 번입니다.',
    "cat > /root/algo/usl_peak.py <<'EOF'\nimport sys\n\ndef throughput(lam, s, k, c):\n    # 분자·분모에 10**12 를 곱해 정수 분수로\n    return lam * c * 10 ** 12, 10 ** 12 + s * 10 ** 6 * (c - 1) + k * c * (c - 1)\n\n"
    "def still_rising(lam, s, k, c):\n    a, b = throughput(lam, s, k, c)\n    p, q = throughput(lam, s, k, c + 1)\n    return p * b > a * q          # X(c+1) > X(c)\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    f = line.split()\n    if len(f) != 5:\n        continue\n    lam, s, k, m = map(int, f[1:])\n    lo, hi = 1, m\n"
    "    while lo < hi:                 # 오르는 중이 처음 거짓이 되는 c\n        c = (lo + hi) // 2\n        if still_rising(lam, s, k, c):\n            lo = c + 1\n        else:\n            hi = c\n"
    "    a, b = throughput(lam, s, k, lo)\n    print(f[0], lo, a // b)\nEOF\n"
    "python3 /root/algo/usl_peak.py < /root/algo/usl_peak_example.txt\n\n"
    "# 서비스마다 O(log M) 번 비교. 봉우리가 하나인 함수는 '이웃과 비교한 기울기' 가 단조라 그 경계를 이진 탐색한다\n"
    "# 식을 풀면 X(c+1) > X(c) 는 κ·c·(c+1) < 1 − σ 와 같아 꼭대기는 √((1 − σ)/κ) 근처다. 실측 처리량으로 σ·κ 를 맞춘 뒤 늘릴 수 있는 한계를 어림할 때 쓴다")

lab(S3, '접두어와 구분자로 버킷 목록 보기',
    '`s3_list.py` 의 입력은 `--- keys` 줄 아래 객체 키(한 줄에 하나, 공백 없음, 겹치지 않음, 순서 없음), `--- queries` 줄 아래 질의 `접두어 최대개수` 입니다(접두어가 `-` 이면 빈 접두어, 최대개수는 1 이상, 빈 줄은 무시).\n\n'
    '질의마다 객체 저장소의 "접두어 + 구분자 `/`" 목록처럼, 접두어로 시작하는 키를 다음처럼 바꿔 **문자열순**(파이썬 기본 문자열 비교)으로 늘어놓은 항목 중 앞에서부터 최대개수만 보입니다.\n\n'
    '- 접두어 뒤에 `/` 가 없는 키는 키 그대로 항목 하나입니다.\n'
    '- 접두어 뒤에 `/` 가 있는 키는 **접두어부터 그 뒤 첫 `/` 까지**로 줄이고, 같게 줄어든 것끼리는 항목 하나입니다(예: 접두어 `logs/` 에서 `logs/2026/01/app.log` 와 `logs/2026/02/app.log` 는 `logs/2026/` 하나).\n\n'
    '질의마다 보인 항목을 공백으로 이어 한 줄에 출력하고, 뒤에 항목이 더 남았으면 끝에 ` ...` 를 붙이세요. 항목이 없으면 `-` 를 출력합니다.\n\n'
    '예시 입력의 답은 다섯 줄 `img/ index.html logs/`, `logs/2025/ logs/2026-old.tar logs/2026/ logs/readme.txt`, `logs/2026/01/ ...`, `logs/2026/01/ logs/2026/02/`, `-` 입니다(`-` 가 `/` 보다 앞 글자라 `logs/2026-old.tar` 가 `logs/2026/` 앞에 옵니다).',
    '키를 한 번 **정렬**해 두고 `bisect` 로 접두어가 시작하는 자리부터 보세요. 줄어든 항목(예: `logs/2026/`)을 하나 내보냈으면 그 아래 키는 모두 같은 항목이니, 하나씩 넘기지 말고 **그 묶음 바로 다음 자리로 한 번에 뛰세요**. '
    '`/` 바로 다음 글자는 `0` 이라 `logs/2026` + `0` 이상이 처음 나오는 자리가 묶음의 끝입니다. 묶음 안 키를 하나씩 넘기면 만 개짜리 하위 경로를 질의마다 다 훑습니다.',
    "cat > /root/algo/s3_list.py <<'EOF'\nimport sys, bisect\n\nkeys, queries, part = [], [], None\nfor line in sys.stdin.read().split('\\n'):\n    line = line.strip()\n"
    "    if line in ('--- keys', '--- queries'):\n        part = line\n        continue\n    if not line or part is None:\n        continue\n    if part == '--- keys':\n        keys.append(line)\n"
    "    else:\n        p, m = line.split()\n        queries.append(('' if p == '-' else p, int(m)))\nkeys.sort()\n\n"
    "for prefix, limit in queries:\n    i = bisect.bisect_left(keys, prefix)\n    shown = []\n    while i < len(keys) and keys[i].startswith(prefix) and len(shown) < limit:\n"
    "        cut = keys[i].find('/', len(prefix))\n        if cut < 0:\n            shown.append(keys[i])\n            i += 1\n        else:\n            shown.append(keys[i][:cut + 1])\n"
    "            i = bisect.bisect_left(keys, keys[i][:cut] + '0')   # '/' 다음 글자 '0': 이 묶음을 통째로 건너뛴다\n"
    "    more = i < len(keys) and keys[i].startswith(prefix)\n    print(' '.join(shown) + (' ...' if more else '') if shown else '-')\nEOF\n"
    "python3 /root/algo/s3_list.py < /root/algo/s3_list_example.txt\n\n"
    "# 질의마다 O(보이는 항목 수 × log N). 묶음 안 키 수와 상관없다\n"
    "# 실제 객체 저장소 목록 API 도 정렬된 키 색인에서 이렇게 하위 경로를 건너뛰고, 다음 쪽은 마지막 항목 뒤부터 다시 찾는다")

lab(CYC, '처음 순환 의존을 만든 선언',
    '`first_cycle.py` 의 입력은 줄마다 의존 선언 `서비스 의존하는서비스` 입니다(빈 줄은 무시, 같은 선언이 다시 나올 수 있고 자기 자신에 의존하는 선언도 있음). 선언은 위에서부터 하나씩 추가됩니다.\n\n'
    '선언을 앞에서부터 몇 개까지 넣었을 때 처음으로 **순환 의존**(의존을 따라가면 자기 자신으로 돌아오는 서비스가 있음)이 생기는지 찾아, 그 선언의 번호(빈 줄을 빼고 1부터)와 내용을 `번호 서비스 의존하는서비스` 로 출력하세요. '
    '끝까지 순환이 없으면 `none` 을 출력합니다.\n\n'
    '예시 입력의 답은 `7 cache auth` 입니다(auth → db → cache → auth 가 7번째 선언에서 닫힙니다. 방향을 무시하면 web·api·auth·db 는 4번째 선언에서 이미 고리지만 순환 의존은 아닙니다).',
    '앞 L 개 선언에 순환이 있으면 L 을 늘려도 계속 있습니다. 그러니 "앞 L 개로 순환이 생기는가" 가 처음 참이 되는 L 을 **이진 탐색**하고, 판정은 앞 L 개 선언으로 그래프를 새로 만들어 진입 차수가 0 인 것부터 지워 나가 다 지워지는지 보면 됩니다. '
    '선언을 하나 넣을 때마다 순환을 처음부터 확인하거나 새 선언의 반대 방향 경로를 따라가 보면, 의존이 길게 이어진 큰 입력에서 수억 번 따라갑니다. 서비스 이름은 처음에 한 번 번호로 바꿔 두세요.',
    "cat > /root/algo/first_cycle.py <<'EOF'\nimport sys\n\ndecl = [line.split() for line in sys.stdin.read().split('\\n') if len(line.split()) == 2]\nnum = {}\n"
    "edges = [(num.setdefault(a, len(num)), num.setdefault(b, len(num))) for a, b in decl]\nn = len(num)\n\n"
    "def cyclic(count):\n    adj = [[] for _ in range(n)]\n    indeg = [0] * n\n    for a, b in edges[:count]:\n        adj[a].append(b)\n        indeg[b] += 1\n"
    "    ready = [v for v in range(n) if indeg[v] == 0]\n    removed = 0\n    while ready:\n        v = ready.pop()\n        removed += 1\n        for w in adj[v]:\n            indeg[w] -= 1\n            if indeg[w] == 0:\n                ready.append(w)\n"
    "    return removed < n               # 지우지 못한 서비스가 남으면 순환이 있다\n\n"
    "if not cyclic(len(edges)):\n    print('none')\nelse:\n    lo, hi = 1, len(edges)\n    while lo < hi:                   # 앞 lo 개에서 처음 순환이 생긴다\n        mid = (lo + hi) // 2\n"
    "        if cyclic(mid):\n            hi = mid\n        else:\n            lo = mid + 1\n    print(lo, *decl[lo - 1])\nEOF\n"
    "python3 /root/algo/first_cycle.py < /root/algo/first_cycle_example.txt\n\n"
    "# 판정 O(V + E) × log E 번. 하나씩 넣으며 고치기 어려운 성질도 '앞부분에 대해 단조' 면 시점을 이진 탐색할 수 있다\n"
    "# 방향 없는 고리(유니온 파인드)로 보면 마름모 모양 의존(a→b, a→c, b→d, c→d)을 순환으로 잘못 본다")

if __name__ == '__main__':
    preview(b)
