import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1311: 알고리즘 단원 133(이진 탐색) 실습 4 — display_order 88(1193 심화·1303 과 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(퀴즈 없음), 쉬움→보통. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1311, '이진 탐색 실습 4: 디렉터리 단수별 하위 개수, 동시성 꼭대기, 버킷 목록 건너뛰기, 처음 생긴 순환 의존',
               '파이썬 solution 함수를 써서 정렬된 목록 찾기나 판정 함수 말고도 이진 탐색이 쓰이는 곳을 풉니다. 실수 계산이 틀리는 큰 수의 거듭제곱근을 정수로 찾고, '
               '처리량이 오르다 내리는 동시성의 꼭대기를 이웃끼리 비교해 찾고, 정렬된 객체 키에서 하위 경로를 통째로 건너뛰며 목록을 만들고, '
               '의존 선언이 늘어날 때 처음 순환이 생긴 선언을 앞부분 길이를 절반씩 줄여 찾습니다.',
               'linux', '알고리즘', 133, 88, '🔎',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "AWS 문서: 접두어와 구분자로 객체 목록 보기", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-prefixes.html"}], 1311)
b.use_case = '"참·거짓이 한 번만 바뀌는 것" 이 값·이웃 비교·정렬 위치·시점 어디에 있든 찾아내면, 수십억 번 훑을 일을 몇십 번 확인으로 줄일 수 있어요.'
b.advanced = False


fn(b, 'fanout', '파일을 나눠 담을 하위 디렉터리 수', 'files, depth, cap',
    r'''
파일 `files` 개를 디렉터리 `depth` 단으로 나눠 담습니다. 단마다 하위 디렉터리를 f 개씩 만들면 맨 아래 디렉터리는 f 의 `depth` 제곱 개이고, 맨 아래 디렉터리 하나에는 파일을 `cap` 개까지 둡니다.

모든 파일을 담을 수 있는 **가장 작은 f** 를 반환하세요.
''', r'''
1 ≤ `files` ≤ 10⁶⁰
1 ≤ `depth` ≤ 60
1 ≤ `cap` ≤ 10⁹
''',
    [(5000, 2, 10),
     (1001, 3, 1)],
    ['맨 아래 디렉터리가 5000 ÷ 10 = 500개 필요합니다. 22² = 484 는 모자라고 23² = 529 는 되니 **23** 입니다.',
     '10³ = 1000 은 하나 모자랍니다. **11** 입니다.'],
    '필요한 디렉터리 수는 `올림(files / cap)` 이고, f 가 커질수록 `f ** depth` 도 커지니 "f ** depth 가 충분한가"가 처음 참이 되는 f 를 이진 탐색하세요. 위쪽 끝은 1 부터 두 배씩 늘려 정합니다. `need ** (1 / depth)` 같은 실수 계산은 큰 수에서 끝자리가 틀리니 정수 거듭제곱으로만 판정하세요.',
    r'''
def solution(files, depth, cap):
    need = (files + cap - 1) // cap     # 맨 아래에 필요한 디렉터리 수
    hi = 1
    while hi ** depth < need:           # 위쪽 끝을 두 배씩 늘려 찾는다
        hi *= 2
    lo = 1
    while lo < hi:
        mid = (lo + hi) // 2
        if mid ** depth >= need:
            hi = mid
        else:
            lo = mid + 1
    return lo
''', r'''
줄마다 O(비트수 / 단수) 번 거듭제곱. 파이썬 정수는 크기 제한이 없어 비교가 정확하다
float 는 유효 숫자가 약 15~16자리라 (10**15 + 1) ** 2 같은 수의 제곱근을 10**15 로 돌려준다. math.isqrt 는 제곱근만 정확히 준다
''',
    gen=r'''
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
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
''',
    read='tuple(I(t)) if len(t) == 3 else None', show='str(r)', big=False,
    brute=r'''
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
''')

fn(b, 'usl_peak', '처리량이 가장 큰 동시 처리 수', 'services',
    r'''
동시에 처리하는 요청 수 c 를 늘리면 처리량이 오르다가, 어느 지점부터 서로 기다리느라 떨어집니다. 서비스의 처리량은 이렇게 어림합니다.

> X(c) = c ÷ (10¹² + s × 10⁶ × (c − 1) + k × c × (c − 1))

`services` 의 `[s, k, m]` 마다 **1 이상 m 이하에서 X(c) 가 가장 큰 c** 를 차례로 반환하세요. 같으면 작은 c 입니다. 값이 아주 비슷할 수 있어 정확히 비교해야 합니다.
''', r'''
0 ≤ `services` 의 길이 ≤ 3,000
0 ≤ s ≤ 10⁶, 1 ≤ k ≤ 10¹², 1 ≤ m ≤ 10¹²
''',
    [([[50000, 100000, 1000], [20000, 2000000, 100000], [1000000, 5, 50]],),
     ([[999001, 1000, 1000000]],)],
    ['- 첫 서비스: 3082 근처까지 오르지만 m 이 1000 이라 1000\n- 둘째 서비스: c 를 1씩 올려 보면 700 까지 오르고 701 에서 떨어짐 → 700\n- 셋째 서비스: c 를 늘리면 처음부터 떨어짐 → 1',
     '999 와 1000 에서 X(c) 가 똑같습니다. 작은 999 입니다.'],
    'X(c) 자체는 오르다 내리지만, **"X(c + 1) 이 X(c) 보다 큰가(아직 오르는 중인가)"** 는 c 가 커질수록 참에서 거짓으로 한 번만 바뀝니다. 이 조건이 처음 거짓이 되는 c 를 이진 탐색하세요. 분수끼리는 `a/b > p/q` 를 `a × q > p × b` 처럼 정수 곱셈으로 비교해야 정확합니다.',
    r'''
def solution(services):
    answer = []
    for s, k, m in services:
        def under(c):                   # X(c) = c / under(c)
            return 10 ** 12 + s * 10 ** 6 * (c - 1) + k * c * (c - 1)

        lo, hi = 1, m
        while lo < hi:
            c = (lo + hi) // 2
            # X(c + 1) > X(c) 를 나누지 않고 곱해서 비교한다
            if (c + 1) * under(c) > c * under(c + 1):
                lo = c + 1              # 아직 오르는 중
            else:
                hi = c
        answer.append(lo)
    return answer
''', r'''
서비스마다 O(log M) 번 비교. 봉우리가 하나인 함수는 '이웃과 비교한 기울기' 가 단조라 그 경계를 이진 탐색한다
식을 풀면 X(c+1) > X(c) 는 κ·c·(c+1) < 1 − σ 와 같아 꼭대기는 √((1 − σ)/κ) 근처다. 실측 처리량으로 σ·κ 를 맞춘 뒤 늘릴 수 있는 한계를 어림할 때 쓴다
''',
    gen=r'''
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
''',
    read='([I(p[2:]) for p in map(str.split, L) if len(p) == 5],)', show='"\\n".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y.split()[1] for y in _s(x).split('\n') if y)
''')

fn(b, 's3_list', '접두어와 구분자로 버킷 목록 보기', 'keys, queries',
    r'''
객체 저장소는 폴더가 따로 없고, 키 이름의 `/` 를 폴더처럼 보여 줍니다. `keys` 는 객체 키 목록이고, `queries` 는 `[접두어, 최대 개수]` 목록입니다. 질의마다 접두어로 시작하는 키를 이렇게 바꿉니다.

- 접두어 뒤에 `/` 가 없으면 키 그대로
- 접두어 뒤에 `/` 가 있으면 **그 뒤의 첫 `/` 까지**만 남김. 같아진 것끼리는 하나로 합침

바꾼 것을 문자열순으로 놓고 앞에서부터 최대 개수만큼 담으세요. 질의마다 결과 리스트를 차례로 반환합니다.
''', r'''
0 ≤ `keys` 의 길이 ≤ 210,000 (겹치지 않음)
0 ≤ `queries` 의 길이 ≤ 10,000
접두어는 빈 문자열일 수 있습니다
''',
    [(['logs/2026/01/app.log', 'logs/2026/02/app.log', 'logs/readme.txt', 'img/a.png', 'index.html'], [['', 10], ['logs/', 10], ['logs/', 1], ['tmp/', 5]]),
     (['a/b', 'a-c', 'ab'], [['a', 9]])],
    ['- 접두어 없음: `img/`, `index.html`, `logs/`\n- logs/: 두 app.log 가 `logs/2026/` 하나로 합쳐지고, `logs/readme.txt` 는 그대로\n- logs/ 에서 1개만: `logs/2026/`\n- tmp/: 없어서 빈 리스트',
     '`a/b` 는 `a/` 로 줄어듭니다. 문자열순으로는 `-` 가 `/` 보다 앞이라 `a-c`, `a/`, `ab` 입니다.'],
    '키를 한 번 **정렬**해 두고 `bisect` 로 접두어가 시작하는 자리부터 보세요. 줄어든 항목(예: `logs/2026/`)을 하나 내보냈으면 그 아래 키는 모두 같은 항목이니, 하나씩 넘기지 말고 **그 묶음 바로 다음 자리로 한 번에 뛰세요**. `/` 바로 다음 글자는 `0` 이라 `logs/2026` + `0` 이상이 처음 나오는 자리가 묶음의 끝입니다. 묶음 안 키를 하나씩 넘기면 만 개짜리 하위 경로를 질의마다 다 훑습니다.',
    r'''
from bisect import bisect_left

def solution(keys, queries):
    keys = sorted(keys)
    answer = []
    for prefix, limit in queries:
        i = bisect_left(keys, prefix)
        shown = []
        while i < len(keys) and keys[i].startswith(prefix) and len(shown) < limit:
            cut = keys[i].find('/', len(prefix))
            if cut < 0:
                shown.append(keys[i])
                i += 1
            else:
                shown.append(keys[i][:cut + 1])
                # '/' 바로 다음 글자가 '0' 이라, 이 묶음을 한 번에 건너뛴다
                i = bisect_left(keys, keys[i][:cut] + '0')
        answer.append(shown)
    return answer
''', r'''
질의마다 O(보이는 항목 수 × log N). 묶음 안 키 수와 상관없다
실제 객체 저장소 목록 API 도 정렬된 키 색인에서 이렇게 하위 경로를 건너뛰고, 다음 쪽은 마지막 항목 뒤부터 다시 찾는다
''',
    gen=r'''
import random, bisect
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
''',
    read='(lambda A, B: ([x.strip() for x in A.replace("--- keys", "").split("\\n") if x.strip()], [["" if p[0] == "-" else p[0], int(p[1])] for p in map(str.split, B.split("\\n")) if p]))(*s.split("--- queries")) if "--- queries" in s else None', show='"\\n".join(" ".join(x) or "-" for x in r)',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y[:-4] if y.endswith(' ...') else y for y in _s(x).split('\n'))
''')

fn(b, 'first_cycle', '처음 순환 의존을 만든 선언', 'deps',
    r'''
서비스 의존 선언 `[a, b]`(a 가 b 에 의존)가 `deps` 에 차례로 들어 있습니다. 앞에서부터 하나씩 넣을 때, **몇 번째 선언**에서 처음으로 의존이 돌고 돌게 되는지 반환하세요(1부터). 자기 자신에 의존하는 것도 도는 것입니다. 끝까지 돌지 않으면 `-1` 입니다.
''', r'''
0 ≤ `deps` 의 길이 ≤ 75,000
같은 선언이 다시 나올 수 있습니다
''',
    [([['web', 'api'], ['api', 'auth'], ['api', 'db'], ['auth', 'db'], ['db', 'cache'], ['cache', 'auth'], ['auth', 'web']],),
     ([['a', 'b'], ['a', 'b']],)],
    ['auth → db → cache → auth 가 6번째 선언에서 이어집니다. 4번째까지는 화살표 방향을 따라가면 돌아오지 않습니다. 답은 **6** 입니다.',
     '같은 선언이 두 번 나온 것은 도는 것이 아닙니다. **-1** 입니다.'],
    '앞 L 개 선언에 도는 의존이 있으면 L 을 늘려도 계속 있습니다. 그러니 "앞 L 개로 도는가"가 처음 참이 되는 L 을 **이진 탐색**하고, 판정은 들어오는 화살표가 없는 것부터 지워 나가 다 지워지는지(위상 정렬) 보면 됩니다. 선언을 하나 넣을 때마다 처음부터 확인하면 시간이 모자랍니다.',
    r'''
def cyclic(deps):                       # 이 선언들 안에 도는 의존이 있는가
    near, left = {}, {}
    for a, b in deps:
        near.setdefault(a, []).append(b)
        left.setdefault(a, 0)
        left[b] = left.get(b, 0) + 1
    ready = [x for x in left if left[x] == 0]
    for x in ready:                     # 들어오는 화살표가 없는 것부터 지운다
        for y in near.get(x, []):
            left[y] -= 1
            if left[y] == 0:
                ready.append(y)
    return len(ready) < len(left)       # 지우지 못한 것이 남으면 돈다

def solution(deps):
    if not cyclic(deps):
        return -1
    lo, hi = 1, len(deps)
    while lo < hi:                      # 처음으로 도는 앞부분의 길이
        mid = (lo + hi) // 2
        if cyclic(deps[:mid]):
            hi = mid
        else:
            lo = mid + 1
    return lo
''', r'''
판정 O(V + E) × log E 번. 하나씩 넣으며 고치기 어려운 성질도 '앞부분에 대해 단조' 면 시점을 이진 탐색할 수 있다
방향 없는 고리(유니온 파인드)로 보면 마름모 모양 의존(a→b, a→c, b→d, c→d)을 순환으로 잘못 본다
''',
    gen=r'''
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
''',
    read='([p for p in map(str.split, L) if len(p) == 2],)', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x): return _s(x).split()[0].replace('none', '-1')
''')

if __name__ == '__main__':
    preview(b)
