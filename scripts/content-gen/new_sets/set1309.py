import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1309: 알고리즘 단원 131(해시와 집합) 코드 실습 4 — display_order 48(1191 심화·1301 과 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(1166 과 같음).
# 겹침 대조: 1152(대조·세기·묶기 퀴즈, '같은 파일 찾기' 는 파일 체크섬 하나), 1153(설정 비교·첫 중복·합 쌍·같은 패키지 묶기·경로별 최다 IP),
#   1169(LRU·요청 응답 짝·합 K 구간·중복 없는 구간), 1175(일관된 해싱·두 단계 조인·최근 N 개 고유 수), 1183(세션 나누기·표기 정규화 키·도메인 뒤쪽부터 찾기·멱등 키),
#   1191(라벨 역색인·주문 청구 다중집합 대조·한 번만 울린 경보), 1301(방향 없는 쌍 키·좌표 집합·양방향 사전), 1190 team_quota(바뀐 팀 몫만 고치기)와 다른 기법:
#   - seq_runs: 집합에서 '바로 앞 번호가 없는 번호' 에서만 세기 시작해 끊김 없는 가장 긴 범위를 O(N) 에(번호마다 세면 범위 길이²). 정렬 풀이(N log N)도 통과한다.
#     1165 merge_windows·1189 cidr_merge 는 구간을 정렬해 합치기, 1169 longest_unique 는 창 안 중복. 여기는 값 자체가 이어지는지를 집합 조회로 본다.
#   - slo_combo: 네 단계 후보에서 하나씩 골라 합이 정확히 B 인 조합 수를, 앞 두 단계 합의 개수를 사전에 세고 뒤 두 단계 합으로 B − s 를 찾아 O(N²) 에(반으로 나눠 만나기).
#     1153 pair_sum 은 한 목록에서 두 값의 짝 찾기, 1170 repeat_ids·1190 fault_pairs 는 세기. 여기는 '쌍의 합' 을 키로 삼아 네 겹을 두 겹 두 번으로 줄인다. 세 겹 + 사전 풀이도 막는다.
#   - team_merge: 팀이 합쳐질 때 작은 집합을 큰 집합에 넣고 이름만 옮기기(작은 쪽을 큰 쪽에). 늘 남는 팀 쪽에 붓는 풀이는 큰 집합을 거듭 복사한다.
#     1188 link_check 는 연결 여부(유니온 파인드), 1191 bill_match 는 다중집합 차. 여기는 집합 합치기 자체의 비용이다.
#   - dup_dirs: 디렉터리 내용을 (이름, 종류, 체크섬 또는 하위 디렉터리 번호) 튜플로 만들고 사전으로 번호를 매겨(머클 트리식) 아래부터 같은 디렉터리를 찾기.
#     1153 same_packages 는 평평한 집합을 frozenset 키로, 1180 subtree_count 는 아래 개수 세기. 여기는 중첩된 구조를 번호로 줄여 키 크기를 자식 수로 묶는다.
#     통째로 중첩 튜플·문자열을 키로 쓰면 깊은 사슬에서 키 크기·해시 비용이 깊이에 비례해 한도를 넘는다.
# 같은 묶음(1308 mem_rise·split_nodes·cron_pileup·slot_shuffle, 1310~1315)과도 기법이 다르다. 처음 쓴 '연결 수의 개수로 최댓값 유지' 실습은 1313 overload_retry(빈도 스택)와 기법이 같아 slo_combo 로 바꿨다. 손으로 쓴 숨은 입력은 cases() 의 assert 로 형식·조건을 검사한다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.


b = SetBuilder(1309, '해시로 풀기 4: 끊김 없는 시퀀스 번호, 예산과 딱 맞는 지연 조합, 팀 합치기, 내용이 같은 디렉터리',
               '파이썬 solution 함수를 써서 사전과 집합을 한 단계 더 씁니다. 받은 시퀀스 번호에서 끊김 없이 이어진 가장 긴 범위를 집합 조회로 찾고, '
               '네 단계 지연 후보에서 합이 예산과 딱 맞는 조합 수를 두 단계씩 나눠 세고, 팀이 합쳐질 때 태그 집합을 싸게 합치고, '
               '백업 카탈로그에서 내용이 같은 디렉터리를 아래부터 번호를 매겨 찾습니다.',
               'linux', '알고리즘', 131, 48, '🔑',
               [{"title": "Python 문서: 집합 형 set", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"},
                {"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1309)
b.use_case = '빠진 메시지 범위 점검, 지연 예산에 맞는 구성 조합 세기, 조직 개편 때 권한·태그 합치기, 백업의 중복 디렉터리 찾기를 수십만 건에서도 몇 초 안에 할 수 있어요.'
b.advanced = False


fn(b, 'seq_runs', '끊김 없이 받은 시퀀스 번호 범위', 'numbers',
    r'''
복제 스트림이 받은 메시지의 번호가 `numbers` 에 들어 있습니다. 순서가 섞여 있고 같은 번호가 다시 오기도 합니다.

받은 번호 중 **하나도 빠짐없이 1씩 이어진 가장 긴 범위**를 찾아 `[시작, 끝]` 을 반환하세요. 길이가 같으면 시작 번호가 작은 것입니다.
''', r'''
1 ≤ `numbers` 의 길이 ≤ 400,000
0 ≤ `numbers` 의 값 ≤ 10¹²
''',
    [([7, 3, 5, 4, 9, 8, 4, 10],),
     ([42, 40],)],
    ['3~5 는 길이 3, 7~10 은 길이 4 입니다. 4 는 두 번 왔지만 한 번으로 셉니다.',
     '둘 다 길이가 1 이라 작은 40 입니다.'],
    '번호를 집합에 넣고, 번호마다 "다음 번호가 집합에 있는 동안" 세면 범위 길이가 5만일 때 그 안의 번호마다 수만 번씩 셉니다. **바로 앞 번호(x − 1)가 집합에 없는 번호**만 범위의 시작이니, 그런 번호에서만 세기 시작하세요.',
    r'''
def solution(numbers):
    got = set(numbers)
    best = None
    for start in got:
        if start - 1 in got:
            continue                    # 범위의 시작이 아니다
        end = start
        while end + 1 in got:
            end += 1
        if best is None or (start - end, start) < best:     # 길수록, 작을수록 앞선다
            best = (start - end, start)
    length, start = best
    return [start, start - length]
''', r'''
범위의 시작(앞 번호가 없는 번호)에서만 세면 번호마다 한 번씩만 지나간다. 집합 조회가 O(1) 이라 전체 O(N)
번호를 정렬한 뒤 이어지는 곳을 세어도 O(N log N) 으로 충분하다
''',
    gen=r'''
def gen(r, streams, nruns, maxlen, top, dup=0.1):
    out = []
    for s in streams:
        for _ in range(nruns):
            a = r.randint(0, top); L = r.randint(1, maxlen)
            out += [f'{s} {v}\n' for v in range(a, a + L) if r.random() > 0.02]
    out += [r.choice(out) for _ in range(int(len(out) * dup))]
    r.shuffle(out)
    return ''.join(out)
def cases():
    r = random.Random(13091)
    cs = ['', 'orders 7\n', 'orders 7\norders 7\n', 'a 5\na 3\n',            # 하나·중복·같은 길이 1 은 작은 시작
          'a 10\na 11\na 1\na 2\n',                                           # 길이 2 동점 → 1 2
          'a 0\na 2\na 1\nb 1000000000000\nb 999999999999\n',
          'a 5\na 4\na 3\na 9\na 8\na 7\na 6\na 20\n',
          '\nx 1\n\nx 3\n']
    cs += [gen(r, ['s1', 's2', 's3'], 4, 6, 40), gen(r, [f'st{i:02d}' for i in range(20)], 30, 60, 10 ** 4), gen(r, ['big'], 200, 300, 10 ** 12)]
    for c in cs:
        for x in c.split('\n'):
            if x: f = x.split(); assert len(f) == 2 and int(f[1]) >= 0, x
    return cs
def big():
    r = random.Random(13092)
    out = []
    for s, base in (('replica-a', 10 ** 9), ('replica-b', 5 * 10 ** 11)):
        a = base
        for L in (52000, 61000, 47000):
            out += [f'{s} {v}\n' for v in range(a, a + L)]
            a += L + r.randint(2, 9)
        out += [f'{s} {r.randint(0, 10 ** 12)}\n' for _ in range(5000)]
    out += [r.choice(out) for _ in range(20000)]
    r.shuffle(out)
    return ''.join(out)
''',
    read='(lambda P: ([int(p[1]) for p in P if p[0] == P[0][0]],) if P else None)([p for p in map(str.split, L) if len(p) == 2])', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    st = {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 2: st.setdefault(f[0], set()).add(int(f[1]))
    out = []
    for s in sorted(st):
        v, best = st[s], None
        for x in v:
            if x - 1 in v: continue
            y = x
            while y + 1 in v: y += 1
            if best is None or y - x > best[1] - best[0] or (y - x == best[1] - best[0] and x < best[0]): best = (x, y)
        out.append(f'{s} {best[0]} {best[1]} {best[1] - best[0] + 1}')
    return '\n'.join(out)
def _first(x):
    P = [p for p in map(str.split, x.split('\n')) if len(p) == 2]
    return '\n'.join(' '.join(p) for p in P if p[0] == P[0][0]) + '\n'
_s = solve
def solve(x): return ' '.join(_s(_first(x)).split()[1:3])
''')

fn(b, 'slo_combo', '네 단계 지연을 하나씩 골라 예산과 딱 맞추기', 'budget, stages',
    r'''
요청이 네 단계를 거칩니다. `stages` 에는 단계마다 고를 수 있는 지연(ms) 후보 목록이 들어 있습니다. 같은 값이 여러 번 있으면 서로 다른 후보입니다.

네 단계에서 후보를 **하나씩** 골라 지연의 합이 **정확히 `budget`** 이 되는 조합의 수를 반환하세요.
''', r'''
`stages` 의 길이는 4
0 ≤ 단계마다 후보 수 ≤ 800
1 ≤ 지연
''',
    [(20, [[2, 3, 5], [4, 6], [5, 7, 9], [3, 4]]),
     (4, [[1, 1], [1], [1], [1]])],
    ['2+6+9+3, 3+6+7+4, 3+4+9+4, 5+4+7+4, 5+6+5+4 로 **5** 가지입니다.',
     '첫 단계의 1 이 두 개라 서로 다른 조합으로 **2** 가지입니다.'],
    '단계마다 후보가 800 개면 네 겹 반복은 4×10¹¹ 번, 마지막 단계만 사전으로 찾는 세 겹 반복도 5×10⁸ 번입니다. 네 단계를 **앞 두 단계와 뒤 두 단계로 나눠**, 앞 두 단계의 합마다 몇 가지 조합이 나오는지 사전에 세어 두고, 뒤 두 단계의 합 s 마다 사전에서 `budget - s` 를 찾아 더하세요. 두 겹 반복 두 번이면 됩니다.',
    r'''
from collections import Counter

def solution(budget, stages):
    a, b, c, d = stages
    front = Counter(x + y for x in a for y in b)        # 앞 두 단계의 합 -> 조합 수
    return sum(front[budget - x - y] for x in c for y in d)
''', r'''
앞 두 단계의 합을 사전에 세고 뒤 두 단계의 합으로 나머지를 찾는다(반으로 나눠 만나기). O(N²) 두 번
두 수의 합 찾기(한 쪽을 사전에 넣고 짝을 찾기)를 '쌍의 합' 으로 한 단계 넓힌 것이다. 단계가 여섯이면 셋·셋으로 나눈다
''',
    gen=r'''
def gen(r, n, hi, names=('dns', 'tls', 'app', 'db')):
    st = [[r.randint(1, hi) for _ in range(r.randint(max(1, n // 2), n))] for _ in names]
    B = sum(r.choice(v) for v in st)
    return f'{B}\n' + ''.join(nm + ''.join(f' {v}' for v in vals) + '\n' for nm, vals in zip(names, st))
def cases():
    r = random.Random(13093)
    cs = ['', '10\ndns 1\ntls 2\napp 3\ndb 4\n', '11\ndns 1\ntls 2\napp 3\ndb 4\n',
          '4\ndns 1 1\ntls 1\napp 1 1 1\ndb 1\n',                               # 같은 값의 후보는 따로 센다
          '9\ndns 2 3\ntls\napp 1\ndb 3\n',                                     # 후보가 없는 단계
          '3\ndns 1\ntls 1\napp 1\ndb 1\n',                                     # 모든 합이 예산보다 커서 0
          '\n20\n\ndns 5 5\ntls 5\napp 5\ndb 5 4\n']
    cs += [gen(r, 6, 10), gen(r, 40, 60), gen(r, 200, 500), gen(r, 300, 100000)]
    for c in cs:
        ls = [x.split() for x in c.split('\n') if x]
        if ls:
            assert len(ls) == 5 and len(ls[0]) == 1 and int(ls[0][0]) >= 1
            assert all(int(v) >= 1 for f in ls[1:] for v in f[1:])
    return cs
def big():
    r = random.Random(13094)
    st = [[r.randint(1, 3000) for _ in range(800)] for _ in range(4)]
    return '6100\n' + ''.join(nm + ''.join(f' {v}' for v in vals) + '\n' for nm, vals in zip(('dns', 'tls', 'app', 'db'), st))
''',
    read='(lambda P: (int(P[0][0]), [I(p[1:]) for p in P[1:5]]) if P else None)([x.split() for x in L if x.strip()])', show='str(r)',
    brute=r'''
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if not ls: return ''
    B = int(ls[0][0]); st = [[int(v) for v in f[1:]] for f in ls[1:5]]
    ab = {}
    for x in st[0]:
        for y in st[1]: ab[x + y] = ab.get(x + y, 0) + 1
    total = 0
    for x in st[2]:
        for y in st[3]: total += ab.get(B - x - y, 0)
    return str(total)
''')

fn(b, 'team_merge', '조직 개편으로 팀이 합쳐질 때 기술 태그', 'commands',
    r'''
팀마다 기술 태그를 관리합니다. `commands` 의 명령을 차례로 처리하세요.

- `["TAG", 팀, 태그]`: 팀에 태그를 붙입니다. 팀이 없으면 새로 만듭니다.
- `["MERGE", a, b]`: b 팀의 태그를 모두 a 팀으로 옮기고 b 팀은 없앱니다. a 가 없으면 새로 만듭니다. b 가 없거나 a 와 b 가 같으면 무시합니다.
- `["COUNT", 팀]`: 팀의 서로 다른 태그 수를 답합니다. 없는 팀이면 0 입니다.
- `["HAS", 팀, 태그]`: 그 팀에 태그가 있으면 `True`, 아니면 `False` 를 답합니다.

나온 답을 차례로 담아 반환하세요.
''', r'''
0 ≤ `commands` 의 길이 ≤ 320,000
''',
    [([['TAG', 'pay', 'java'], ['TAG', 'pay', 'kafka'], ['TAG', 'search', 'java'], ['TAG', 'search', 'elastic'], ['MERGE', 'platform', 'pay'], ['COUNT', 'pay'], ['MERGE', 'platform', 'search'], ['COUNT', 'platform'], ['HAS', 'platform', 'elastic'], ['HAS', 'search', 'java']],),
     ([['TAG', 'a', 'x'], ['MERGE', 'a', 'a'], ['COUNT', 'a']],)],
    ['- pay 는 platform 으로 옮겨져 없어짐 → 0\n- platform 은 java, kafka 에 java, elastic 이 더해짐. java 는 한 번만 셈 → 3\n- elastic 이 있음 → True\n- search 는 없어진 팀 → False',
     '같은 팀끼리 합치는 것은 무시하니 1 입니다.'],
    '새로 생긴 작은 팀에 이미 15만 태그를 가진 팀을 거듭 합치는 개편이 8만 번 있습니다. 늘 `b` 의 태그를 `a` 의 집합에 넣으면 그때마다 15만 개를 옮깁니다. 두 집합 중 **작은 쪽을 큰 쪽에 넣고**, 큰 집합을 `a` 라는 이름에 붙이세요. 집합은 이름이 아니라 그 안의 태그가 중요하니 어느 집합 객체를 남겨도 됩니다.',
    r'''
def solution(commands):
    teams = {}                          # 팀 -> 태그 집합
    answer = []
    for op, team, *arg in commands:
        if op == 'TAG':
            teams.setdefault(team, set()).add(arg[0])
        elif op == 'COUNT':
            answer.append(len(teams.get(team, ())))
        elif op == 'HAS':
            answer.append(arg[0] in teams.get(team, ()))
        elif arg[0] != team and arg[0] in teams:
            big, small = teams.get(team, set()), teams.pop(arg[0])
            if len(big) < len(small):
                big, small = small, big
            big |= small                # 언제나 작은 쪽을 큰 쪽에 넣는다
            teams[team] = big
    return answer
''', r'''
작은 집합을 큰 집합에 넣으면 태그 하나가 옮겨질 때마다 그 태그가 든 집합 크기가 두 배 이상이 되므로, 태그마다 많아야 log N 번 옮겨진다
늘 b 를 a 에 붓거나 a | b 로 새 집합을 만들면 큰 집합을 합칠 때마다 통째로 복사한다
''',
    gen=r'''
def gen(r, nteams, nops, ntags):
    names = [f't{i}' for i in range(nteams)]
    tags = [f'g{i}' for i in range(ntags)]
    ops = []
    for _ in range(nops):
        k = r.random()
        if k < 0.5: ops.append(f'TAG {r.choice(names)} {r.choice(tags)}')
        elif k < 0.65: ops.append(f'MERGE {r.choice(names)} {r.choice(names)}')
        elif k < 0.85: ops.append(f'COUNT {r.choice(names)}')
        else: ops.append(f'HAS {r.choice(names)} {r.choice(tags)}')
    return ''.join(x + '\n' for x in ops)
def cases():
    r = random.Random(13095)
    cs = ['', 'COUNT a\nHAS a x\n', 'TAG a x\nTAG a x\nCOUNT a\n',
          'TAG a x\nMERGE a a\nCOUNT a\n',                                    # 자기 자신과 합치기 무시
          'TAG a x\nMERGE a b\nCOUNT a\nMERGE c a\nCOUNT c\nCOUNT a\nHAS c x\n',  # 없는 B 무시, 없는 A 는 새로
          'TAG a x\nTAG a y\nTAG b y\nTAG b z\nMERGE b a\nCOUNT b\nHAS a x\nHAS b x\n',
          'TAG small k\nTAG big k\nTAG big m\nTAG big n\nMERGE small big\nCOUNT small\nCOUNT big\nTAG small q\nCOUNT small\n',
          '\nTAG a x\n\nCOUNT a\n']
    cs += [gen(r, 4, 40, 6), gen(r, 30, 3000, 200), gen(r, 300, 30000, 5000)]
    for c in cs:
        for x in c.split('\n'):
            if x:
                f = x.split(); assert len(f) == {'TAG': 3, 'MERGE': 3, 'COUNT': 2, 'HAS': 3}[f[0]], x
    return cs
def big():
    r = random.Random(13096)
    ops = [f'TAG core c{i}' for i in range(150000)]
    prev = 'core'
    for i in range(80000):
        cur = f'squad{i}'
        ops.append(f'TAG {cur} s{r.randint(0, 200000)}')
        ops.append(f'MERGE {cur} {prev}')
        if i % 50 == 0: ops.append(f'COUNT {cur}')
        if i % 70 == 0: ops.append(f'HAS {cur} c{r.randint(0, 200000)}')
        prev = cur
    ops += [f'COUNT {prev}', 'COUNT core']
    return ''.join(x + '\n' for x in ops)
''',
    read='([p for p in map(str.split, L) if p],)', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    teams, out = {}, []
    for x in inp.split('\n'):
        f = x.split()
        if not f: continue
        if f[0] == 'TAG': teams.setdefault(f[1], set()).add(f[2])
        elif f[0] == 'MERGE':
            a, b = f[1], f[2]
            if a == b or b not in teams: continue
            sb, sa = teams.pop(b), teams.get(a, set())
            if len(sa) < len(sb): sa, sb = sb, sa
            sa |= sb; teams[a] = sa
        elif f[0] == 'COUNT':
            out.append(f'{f[1]} {len(teams[f[1]])}' if f[1] in teams else f'{f[1]} none')
        elif f[0] == 'HAS':
            out.append('yes' if f[1] in teams and f[2] in teams[f[1]] else 'no')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join({'yes': 'True', 'no': 'False'}.get(y) or y.split()[1].replace('none', '0') for y in _s(x).split('\n') if y)
''')

fn(b, 'dup_dirs', '백업 카탈로그에서 내용이 같은 디렉터리', 'entries',
    r'''
백업 카탈로그 `entries` 에 `[번호, 부모 번호, 이름, 체크섬]` 이 들어 있습니다. 체크섬이 `None` 이면 디렉터리, 아니면 파일입니다. 부모 번호 0 은 맨 위이고, 부모는 늘 자식보다 먼저 나옵니다.

두 디렉터리가 **같다**는 것은 바로 아래 항목의 이름이 모두 같고, 같은 이름끼리 파일이면 체크섬이 같고 디렉터리면 그 둘도 같다는 뜻입니다. 디렉터리 자신의 이름은 따지지 않습니다.

**비어 있지 않은** 디렉터리 중 서로 같은 것이 둘 이상인 묶음마다 번호를 작은 순으로 담아, 묶음의 첫 번호 순으로 반환하세요.
''', r'''
0 ≤ `entries` 의 길이 ≤ 200,000
번호는 겹치지 않고, 한 디렉터리 안에서 이름도 겹치지 않습니다
디렉터리가 30,000 단계까지 깊어질 수 있습니다
''',
    [([[1, 0, 'mon', None], [2, 1, 'app', 'a1'], [3, 1, 'db', '9c'], [4, 0, 'tue', None], [5, 4, 'app', 'a1'], [6, 4, 'db', '9c'], [7, 0, 'wed', None], [8, 7, 'app', 'a1']],),
     ([[1, 0, 'kim', None], [2, 1, 'conf', None], [3, 2, 'x', '7'], [4, 0, 'lee', None], [5, 4, 'conf', None], [6, 5, 'x', '7'], [7, 0, 'e1', None], [8, 0, 'e2', None]],)],
    ['1(mon)과 4(tue)는 app 과 db 의 체크섬이 모두 같습니다. 7(wed)에는 db 가 없어 다릅니다.',
     '- 1(kim)과 4(lee)는 같은 conf 를 가짐\n- 그 conf 인 2 와 5 도 서로 같음\n- 7 과 8 은 비어 있어 뺌'],
    '디렉터리 내용 전체를 문자열이나 중첩 튜플로 만들어 키로 쓰면, 3만 단계 깊이의 디렉터리에서 키 하나가 수만 칸이라 만들고 해시하는 데만 깊이² 이 듭니다. **아래 디렉터리부터** 처리하면서(입력의 역순), 디렉터리마다 `(이름, 종류, 체크섬 또는 하위 디렉터리의 번호)` 를 이름순으로 모은 튜플을 키로 사전에 넣어 "내용 번호" 를 매기세요. 하위 디렉터리는 내용 대신 그 번호 하나로 들어가니 키 크기가 바로 아래 항목 수로 묶입니다.',
    r'''
def solution(entries):
    inside = {}                         # 디렉터리 번호 -> 바로 아래 항목들
    for num, parent, name, checksum in entries:
        inside.setdefault(parent, []).append((name, num, checksum))
    kind_of = {}                        # 내용 -> 내용 번호
    same = {}                           # 디렉터리 -> 자기 내용 번호
    for num, _, _, checksum in reversed(entries):       # 아래 디렉터리부터
        if checksum is None:
            # 하위 디렉터리는 내용 전체 대신 내용 번호 하나로 적는다
            key = tuple(sorted((name, c is None, str(same[n]) if c is None else c)
                               for name, n, c in inside.get(num, [])))
            same[num] = kind_of.setdefault(key, len(kind_of))
    groups = {}
    for num in sorted(same):
        if num in inside:               # 비어 있지 않다
            groups.setdefault(same[num], []).append(num)
    return sorted(g for g in groups.values() if len(g) > 1)
''', r'''
자식이 먼저 번호를 받도록 역순으로 돌고, 하위 디렉터리를 '내용 번호' 하나로 바꿔 키에 넣는다(머클 트리와 같은 생각)
키 크기가 바로 아래 항목 수라 전체 O(N log N). 같은 번호를 받은 디렉터리끼리 내용이 같다
''',
    gen=r'''
class T:
    def __init__(s): s.lines, s.n = [], 0
    def d(s, parent, nm):
        s.n += 1; s.lines.append(f'D {s.n} {parent} {nm}'); return s.n
    def f(s, parent, nm, c):
        s.n += 1; s.lines.append(f'F {s.n} {parent} {nm} {c}'); return s.n
    def text(s): return ''.join(x + '\n' for x in s.lines)
def rand_tree(r, t, parent, depth, width, ck):
    # 같은 이름이 한 디렉터리에 두 번 나오지 않게 번호를 붙인다
    for j in range(r.randint(0, width)):
        if depth > 0 and r.random() < 0.4:
            rand_tree(r, t, t.d(parent, f'd{j}'), depth - 1, width, ck)
        else:
            t.f(parent, f'f{j}.conf', r.choice(ck))
def copy_tree(t, src_lines, parent, root_id):
    # src_lines 의 root_id 아래를 parent 아래로 같은 이름·체크섬으로 복사(번호만 새로)
    m = {root_id: parent}
    for x in src_lines:
        f = x.split(); p = int(f[2])
        if p in m:
            m[int(f[1])] = t.d(m[p], f[3]) if f[0] == 'D' else t.f(m[p], f[3], f[4])
def gen(r, tops, depth, width, ck):
    t = T()
    for k in range(tops):
        top = t.d(0, f'top{k}')
        if k and r.random() < 0.4:
            src = r.randint(1, t.n - 1)
            while t.lines[src - 1][0] != 'D': src = r.randint(1, t.n - 1)
            copy_tree(t, list(t.lines), top, src)
        else:
            rand_tree(r, t, top, depth, width, ck)
    return t.text()
def cases():
    r = random.Random(13097)
    cs = ['', 'F 1 0 a.txt 11\n', 'D 1 0 a\nD 2 0 b\n',                        # 빈 디렉터리는 출력하지 않음
          'D 1 0 a\nF 2 1 x 11\nD 3 0 b\nF 4 3 x 11\n',
          'D 1 0 a\nF 2 1 x 11\nD 3 0 b\nF 4 3 y 11\n',                        # 이름이 다르면 다름
          'D 1 0 a\nF 2 1 x 11\nD 3 0 b\nD 4 3 x\n',                          # 같은 이름의 파일과 디렉터리
          'D 1 0 a\nD 2 1 e\nD 3 0 b\nD 4 3 e\nD 5 0 c\nD 6 5 e\nF 7 6 k 1\n',     # 빈 하위 디렉터리끼리는 같다
          'D 1 0 p\nD 2 1 q\nF 3 2 z 9\nD 4 0 r\nD 5 4 s\nF 6 5 z 9\nD 7 0 u\nF 8 7 z 8\n',
          '\nD 1 0 a\n\nF 2 1 x 11\nD 3 0 b\nF 4 3 x 11\n']
    cs += [gen(r, 4, 2, 3, ['a1', 'b2']), gen(r, 30, 3, 4, ['a1', 'b2', 'c3']), gen(r, 300, 4, 5, [f'{i:04x}' for i in range(30)])]
    for c in cs:
        seen, kinds, names = set(), {0: 'D'}, set()
        for x in c.split('\n'):
            if not x: continue
            f = x.split()
            assert (f[0] == 'D' and len(f) == 4) or (f[0] == 'F' and len(f) == 5), x
            i, p = int(f[1]), int(f[2])
            assert i not in seen and i >= 1 and kinds.get(p) == 'D' and (p, f[3]) not in names, x
            seen.add(i); kinds[i] = f[0]; names.add((p, f[3]))
    return cs
def big():
    r = random.Random(13098)
    t = T()
    for k in range(2):                 # 내용이 같은 깊은 사슬 두 개
        cur = t.d(0, f'archive{k}')
        for lv in range(30000):
            t.f(cur, 'manifest', f'{lv % 97:02x}')
            cur = t.d(cur, f'lv{lv}')
        t.f(cur, 'end', 'ff')
    for k in range(400):               # 무작위 디렉터리, 일부는 앞의 것을 복사
        top = t.d(0, f'home{k}')
        if k and r.random() < 0.3:
            src = t.n - 1
            while t.lines[src - 1][0] != 'D' or int(t.lines[src - 1].split()[2]) != 0 or t.lines[src - 1].split()[3].startswith('archive'):
                src = r.randint(1, t.n - 1)
            copy_tree(t, t.lines[120000:], top, src)
        else:
            rand_tree(r, t, top, 4, 6, [f'{i:04x}' for i in range(40)])
    return t.text()
''',
    read='([[int(p[1]), int(p[2]), p[3], p[4] if p[0] == "F" else None] for p in map(str.split, L) if p],)', show='"\\n".join(" ".join(map(str, g)) for g in r) or "none"',
    brute=r'''
def solve(inp):
    kind, name, ck, order, ch = {}, {}, {}, [], {}
    for x in inp.split('\n'):
        f = x.split()
        if not f: continue
        i = int(f[1]); kind[i] = f[0]; name[i] = f[3]
        if f[0] == 'F': ck[i] = f[4]
        order.append(i); ch.setdefault(int(f[2]), []).append(i)
    ids, sig = {}, {}
    for i in reversed(order):
        if kind[i] == 'F': continue
        key = tuple(sorted((name[c], kind[c], ck[c] if kind[c] == 'F' else sig[c]) for c in ch.get(i, [])))
        sig[i] = ids.setdefault(key, len(ids))
    groups = {}
    for i in order:
        if kind[i] == 'D' and ch.get(i): groups.setdefault(sig[i], []).append(i)
    res = sorted(sorted(g) for g in groups.values() if len(g) > 1)
    return '\n'.join(' '.join(map(str, g)) for g in res) if res else 'none'
''')

if __name__ == '__main__':
    preview(b)
