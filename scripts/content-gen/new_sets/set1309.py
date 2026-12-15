import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1309: 알고리즘 단원 131(해시와 집합) 코드 실습 4 — display_order 48(1191 심화·1301 과 같은 값, id 순으로 그 뒤). 코드 편집기 실습만 4개(쉬움→보통), 퀴즈 없음. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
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


def sol(name, code, notes):
    return (f"cat > /root/algo/{name}.py <<'EOF'\n{code.strip()}\nEOF\n"
            f"python3 /root/algo/{name}.py < /root/algo/{name}_example.txt\n\n" + notes)


# 실측: 바른 풀이 큰 입력 0.35초(정렬 풀이 0.41초도 통과), 번호마다 다음 번호를 세어 가는 풀이 timeout 30(스트림 2개·번호 약 33만, 가장 긴 범위 61000 은 전체가 아님)
RUNS = Lab('seq_runs', r'''
import random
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
''', 'orders 7\norders 3\nbilling 100\norders 5\norders 4\nbilling 101\norders 9\nbilling 103\norders 8\norders 4\nbilling 102\norders 10\naudit 42\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.19~0.26초, 세 겹 반복 + 마지막 단계 사전 풀이 timeout 30(단계마다 후보 800, 답 90347092)
SLO = Lab('slo_combo', r'''
import random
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
''', '20\ndns 2 3 5\ntls 4 6\napp 5 7 9\ndb 3 4\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.27초, 늘 B 를 A 의 집합에 붓는 풀이·a | b 로 새 집합을 만드는 풀이 모두 timeout 30(태그 15만 팀에 새 팀 8만 번 합치기)
MERGE = Lab('team_merge', r'''
import random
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
''', 'TAG pay java\nTAG pay kafka\nTAG search java\nTAG search elastic\nTAG infra k8s\nMERGE platform pay\nCOUNT platform\nCOUNT pay\nMERGE platform search\nCOUNT platform\nHAS platform elastic\nMERGE platform ghost\nTAG platform k8s\nMERGE infra platform\nCOUNT infra\nHAS platform java\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.36초, 중첩 튜플을 키로 쓰는 풀이 24초에 RecursionError, 내용을 문자열로 이어 붙이는 풀이는 --memory=1g 에서 0.8초에 메모리 초과(깊이 3만 사슬 두 개 + 무작위 400 묶음, 답 30306 줄)
DIRS = Lab('dup_dirs', r'''
import random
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
''', 'D 1 0 backup\nD 2 1 mon\nF 3 2 app.conf a1f3\nF 4 2 db.conf 9c2e\nD 5 1 tue\nF 6 5 app.conf a1f3\nF 7 5 db.conf 9c2e\n'
     'D 8 0 home\nD 9 8 kim\nD 10 9 conf\nF 11 10 app.conf a1f3\nF 12 10 db.conf 9c2e\nF 13 9 notes.txt 77b0\n'
     'D 14 8 lee\nD 15 14 conf\nF 16 15 app.conf a1f3\nF 17 15 db.conf 9c2e\nF 18 14 notes.txt 77b0\nD 19 0 tmp\nD 20 19 x\nF 21 0 readme 0d0a\n', big_limit=3)

b = SetBuilder(1309, '해시로 풀기 4: 끊김 없는 시퀀스 번호, 예산과 딱 맞는 지연 조합, 팀 합치기, 내용이 같은 디렉터리',
               '편집기에 파이썬 코드를 써서 사전과 집합을 한 단계 더 씁니다. 받은 시퀀스 번호에서 끊김 없이 이어진 가장 긴 범위를 집합 조회로 찾고, '
               '네 단계 지연 후보에서 합이 예산과 딱 맞는 조합 수를 두 단계씩 나눠 세고, 팀이 합쳐질 때 태그 집합을 싸게 합치고, '
               '백업 카탈로그에서 내용이 같은 디렉터리를 아래부터 번호를 매겨 찾습니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 131, 48, '🔑',
               [{"title": "Python 문서: 집합 형 set", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"},
                {"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1309)
b.use_case = '빠진 메시지 범위 점검, 지연 예산에 맞는 구성 조합 세기, 조직 개편 때 권한·태그 합치기, 백업의 중복 디렉터리 찾기를 수십만 건에서도 몇 초 안에 할 수 있어요.'
b.advanced = False


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(RUNS, '끊김 없이 받은 시퀀스 번호 범위',
    '`seq_runs.py` 의 입력은 줄마다 `스트림 번호` 입니다. 복제 스트림이 받은 메시지의 시퀀스 번호(0 이상 10¹² 이하 정수)로, 순서가 섞여 있고 같은 번호가 다시 올 수 있습니다(빈 줄은 무시).\n\n'
    '스트림마다 받은 번호 중 **하나도 빠짐없이 1씩 이어진** 가장 긴 범위를 찾으세요. 길이가 같으면 시작 번호가 작은 범위를 고릅니다.\n\n'
    '스트림 이름순(문자열 사전순)으로 `스트림 시작 끝 길이` 를 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `audit 42 42 1`, `billing 100 103 4`, `orders 7 10 4` 입니다(orders 는 3~5 와 7~10 으로 나뉘어 7~10 이 더 길고, 4 는 두 번 왔지만 한 번으로 셉니다).',
    '번호를 스트림별 집합에 넣고, 번호마다 "다음 번호가 집합에 있는 동안" 세면 범위 길이가 5만일 때 그 안의 번호마다 수만 번씩 셉니다. '
    '**바로 앞 번호(x − 1)가 집합에 없는 번호**만 범위의 시작이니, 그런 번호에서만 세기 시작하세요. 그러면 번호마다 한 번씩만 지나갑니다.',
    sol('seq_runs', r'''
import sys

got = {}
for line in sys.stdin.read().split('\n'):
    f = line.split()
    if len(f) == 2:
        got.setdefault(f[0], set()).add(int(f[1]))
for stream in sorted(got):
    nums, best = got[stream], None
    for start in nums:
        if start - 1 in nums:
            continue
        end = start
        while end + 1 in nums:
            end += 1
        if best is None or (end - start, -start) > (best[1] - best[0], -best[0]):
            best = (start, end)
    print(stream, best[0], best[1], best[1] - best[0] + 1)
''', "# 범위의 시작(앞 번호가 없는 번호)에서만 세면 번호마다 한 번씩만 지나간다. 집합 조회가 O(1) 이라 전체 O(N)\n"
    "# 번호를 정렬한 뒤 이어지는 곳을 세어도 O(N log N) 으로 충분하다"))

lab(SLO, '네 단계 지연을 하나씩 골라 예산과 딱 맞추기',
    '`slo_combo.py` 의 입력 첫 줄은 지연 예산 B(ms, 1 이상 정수)이고, 다음 네 줄은 요청이 거치는 단계(dns, tls, app, db)마다 `단계 후보지연…` 입니다. '
    '후보 지연은 리전·인스턴스 유형에 따라 고를 수 있는 값들로 1 이상의 정수이고, 같은 값이 여러 번 있으면 서로 다른 후보입니다. 후보가 하나도 없는 단계도 있습니다(빈 줄은 무시).\n\n'
    '네 단계에서 후보를 **하나씩** 골라 지연 합이 **정확히 B** 가 되는 조합의 수를 출력하세요. 입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `5` 입니다(2+6+9+3, 3+6+7+4, 3+4+9+4, 5+4+7+4, 5+6+5+4 처럼 합이 20 인 조합이 다섯입니다).',
    '단계마다 후보가 800 개면 네 겹 반복은 4×10¹¹ 번, 마지막 단계만 사전으로 찾는 세 겹 반복도 5×10⁸ 번입니다. '
    '네 단계를 **앞 두 단계와 뒤 두 단계로 나눠**, 앞 두 단계의 합마다 몇 가지 조합이 나오는지 사전에 세어 두고, 뒤 두 단계의 합 s 마다 사전에서 B − s 를 찾아 더하세요. 두 겹 반복 두 번이면 됩니다.',
    sol('slo_combo', r'''
import sys

rows = [line.split() for line in sys.stdin.read().split('\n') if line.strip()]
if rows:
    budget = int(rows[0][0])
    dns, tls, app, db = ([int(v) for v in f[1:]] for f in rows[1:5])
    front = {}
    for x in dns:
        for y in tls:
            front[x + y] = front.get(x + y, 0) + 1
    total = 0
    for x in app:
        for y in db:
            total += front.get(budget - x - y, 0)
    print(total)
''', "# 앞 두 단계의 합을 사전에 세고 뒤 두 단계의 합으로 나머지를 찾는다(반으로 나눠 만나기). O(N²) 두 번\n"
    "# 두 수의 합 찾기(한 쪽을 사전에 넣고 짝을 찾기)를 '쌍의 합' 으로 한 단계 넓힌 것이다. 단계가 여섯이면 셋·셋으로 나눈다"))

lab(MERGE, '조직 개편으로 팀이 합쳐질 때 기술 태그',
    '`team_merge.py` 의 입력은 줄마다 명령 하나입니다(빈 줄은 무시).\n\n'
    '- `TAG 팀 태그`: 팀에 태그를 붙입니다(팀이 없으면 새로 만듦, 이미 있는 태그면 그대로).\n'
    '- `MERGE A B`: B 팀의 태그를 모두 A 팀으로 옮기고 B 팀은 없어집니다. B 가 없거나 A 와 B 가 같으면 무시하고, A 가 없으면 A 를 새로 만들어 옮깁니다.\n'
    '- `COUNT 팀`: `팀 태그수` 를, 없는 팀이면 `팀 none` 을 출력합니다.\n'
    '- `HAS 팀 태그`: 그 팀에 태그가 있으면 `yes`, 없거나 팀이 없으면 `no` 를 출력합니다.\n\n'
    '예시 입력의 답은 `platform 2`, `pay none`, `platform 3`, `yes`, `infra 4`, `no` 입니다(java 는 pay 와 search 둘 다 있었지만 한 번만 세고, 마지막 MERGE 뒤에는 platform 팀이 없습니다).',
    '새로 생긴 작은 팀에 이미 15만 태그를 가진 팀을 거듭 합치는 개편이 8만 번 있습니다. 늘 B 의 태그를 A 의 집합에 넣으면 그때마다 15만 개를 옮깁니다. '
    '두 집합 중 **작은 쪽을 큰 쪽에 넣고**, 큰 집합을 A 라는 이름에 붙이세요. 집합은 이름이 아니라 그 안의 태그가 중요하니 어느 집합 객체를 남겨도 됩니다.',
    sol('team_merge', r'''
import sys

teams, out = {}, []
for line in sys.stdin.read().split('\n'):
    f = line.split()
    if not f:
        continue
    if f[0] == 'TAG':
        teams.setdefault(f[1], set()).add(f[2])
    elif f[0] == 'MERGE':
        a, b = f[1], f[2]
        if a == b or b not in teams:
            continue
        moving, keep = teams.pop(b), teams.get(a, set())
        if len(keep) < len(moving):
            keep, moving = moving, keep
        keep |= moving
        teams[a] = keep
    elif f[0] == 'COUNT':
        out.append(f'{f[1]} {len(teams[f[1]])}' if f[1] in teams else f'{f[1]} none')
    elif f[0] == 'HAS':
        out.append('yes' if f[1] in teams and f[2] in teams[f[1]] else 'no')
print('\n'.join(out))
''', "# 작은 집합을 큰 집합에 넣으면 태그 하나가 옮겨질 때마다 그 태그가 든 집합 크기가 두 배 이상이 되므로, 태그마다 많아야 log N 번 옮겨진다\n"
    "# 늘 B 를 A 에 붓거나 a | b 로 새 집합을 만들면 큰 집합을 합칠 때마다 통째로 복사한다"))

lab(DIRS, '백업 카탈로그에서 내용이 같은 디렉터리',
    '`dup_dirs.py` 의 입력은 백업 카탈로그로, 줄마다 `D 번호 부모번호 이름` 또는 `F 번호 부모번호 이름 체크섬` 입니다(D 는 디렉터리, F 는 파일, 빈 줄은 무시). '
    '부모번호 0 은 맨 위이고, 부모 디렉터리 줄은 늘 자식 줄보다 먼저 나옵니다. 번호는 겹치지 않고, 한 디렉터리 안에서 이름은 겹치지 않습니다.\n\n'
    '두 디렉터리가 **같다**는 것은 바로 아래 항목의 이름 목록이 같고, 같은 이름끼리 둘 다 파일이면 체크섬이 같고, 둘 다 디렉터리면 그 둘도 같다는 뜻입니다(끝까지 이 규칙). '
    '디렉터리 자기 이름은 따지지 않고, 같은 이름이라도 하나는 파일·하나는 디렉터리면 다릅니다. 빈 디렉터리끼리는 같지만 출력에서는 **비어 있지 않은** 디렉터리만 다룹니다.\n\n'
    '서로 같은 비어 있지 않은 디렉터리가 둘 이상인 묶음마다 번호를 작은 순으로 빈칸으로 이어 한 줄씩, 묶음은 가장 작은 번호 순으로 출력하세요. 그런 묶음이 없으면 `none` 을 출력합니다.\n\n'
    '예시 입력의 답은 `2 5 10 15`, `9 14` 입니다(mon·tue·두 conf 는 app.conf 와 db.conf 의 체크섬이 같고, kim 과 lee 는 같은 conf 와 같은 notes.txt 를 가졌습니다. 20 은 비어 있어 빼고, tmp 하나뿐인 19 는 짝이 없습니다).',
    '디렉터리 내용 전체를 문자열이나 중첩 튜플로 만들어 키로 쓰면, 3만 단계 깊이의 디렉터리에서 키 하나가 수만 칸이라 만들고 해시하는 데만 깊이² 이 듭니다. '
    '**아래 디렉터리부터** 처리하면서(입력의 역순), 디렉터리마다 `(이름, 종류, 체크섬 또는 하위 디렉터리의 번호)` 를 이름순으로 모은 튜플을 키로 사전에 넣어 "내용 번호" 를 매기세요. '
    '하위 디렉터리는 내용 대신 그 번호 하나로 들어가니 키 크기가 바로 아래 항목 수로 묶입니다.',
    sol('dup_dirs', r'''
import sys

kind, name, checksum, order, children = {}, {}, {}, [], {}
for line in sys.stdin.read().split('\n'):
    f = line.split()
    if not f:
        continue
    i = int(f[1])
    kind[i], name[i] = f[0], f[3]
    if f[0] == 'F':
        checksum[i] = f[4]
    order.append(i)
    children.setdefault(int(f[2]), []).append(i)

content_id, of_dir = {}, {}
for i in reversed(order):
    if kind[i] != 'D':
        continue
    key = tuple(sorted((name[c], kind[c], checksum[c] if kind[c] == 'F' else of_dir[c]) for c in children.get(i, [])))
    of_dir[i] = content_id.setdefault(key, len(content_id))

groups = {}
for i in order:
    if kind[i] == 'D' and children.get(i):
        groups.setdefault(of_dir[i], []).append(i)
found = sorted(sorted(g) for g in groups.values() if len(g) > 1)
print('\n'.join(' '.join(map(str, g)) for g in found) if found else 'none')
''', "# 자식이 먼저 번호를 받도록 역순으로 돌고, 하위 디렉터리를 '내용 번호' 하나로 바꿔 키에 넣는다(머클 트리와 같은 생각)\n"
    "# 키 크기가 바로 아래 항목 수라 전체 O(N log N). 같은 번호를 받은 디렉터리끼리 내용이 같다"))

if __name__ == '__main__':
    preview(b)
