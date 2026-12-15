import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1198: 알고리즘 단원 137 끝의 종합 실전 1(장애 분석). 코드 실습만 3개, 심화(b.advanced). display_order 171(1197 이 170).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 시나리오: 장애가 났을 때 로그·의존 그래프·시간 창을 엮는다. 한 문제에 여러 단원 기법을 이어 쓴다.
#   root_cause   : 정렬 + 이진 탐색(시간 창) + 집합 + 직접 의존(그래프 인접 목록). 창 안 오류 서비스 중 자기가 부르는 서비스가 멀쩡한 것.
#   alert_groups : 정렬 + 해시(서비스별 최근 경보) + 합치기 구조(union-find) + 시간 간격. "최근 경보 하나만 보면 된다"가 핵심.
#   restart_plan : 위상 순서(진입 차수) + 힙 두 개(시작 가능·진행 중) + 사건 흉내. 작업자 K 명, 같은 시각 끝남을 모두 반영한 뒤 고르기.
#                  1180 deploy_waves 는 시간·작업자 없이 진입 차수로 단계만 나누고, 1197 restore_order 는 의존 없이 한 팀이 비율순으로 정렬 한 번이다.
#                  여기는 의존 + 걸리는 분 + 작업자 K 명이 함께 있어 시각을 따라가며 시작 가능 목록과 진행 중 목록을 둘 다 들고 가야 한다.
# 겹침: 1162 는 죽은 서비스의 영향 범위(BFS, 터미널), 1168 within_k 는 K 홉 전파, 1163 net_groups 는 연결 묶음(시간 없음),
#   1159·1178 은 시간 창만, 1157 range_count 는 시간 구간 세기만, 1168 build_time 은 작업자 무제한 총시간, 1179 prio_sched 는 의존 없는 작업자 한 명,
#   1167 worker_pool 은 의존·우선순위 없는 대기열. 여기서는 그 기법을 한 문제 안에서 엮고(창 + 의존, 시간 간격 + 연결 + 합치기, 의존 + 작업자 수 + 우선순위),
#   1199(용량·배치 계획: 예약 인스턴스 대수, 대기 목표 작업자 수, GPU 예약)와도 소재가 다르다. 3묶음(1182~1189)의 sla_breach·cname_resolve·perm_check 와도 다르다.
# 큰 입력 실측(2026-12-15, etude-linux python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.
# 실측(etude-linux): 바른 풀이 큰 입력 0.30초(오류 7만·질의 3만), 질의마다 오류 기록 전체를 훑는 풀이(정렬 뒤 창 끝에서 멈춰도)는 timeout 40
ROOT = Lab('root_cause', r'''
import random, bisect
def solve(inp):
    deps, errs, asks = {}, [], []
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        if p[0] == 'dep': deps.setdefault(p[1], []).append(p[2])
        elif p[0] == 'err': errs.append((int(p[1]), p[2]))
        else: asks.append((int(p[1]), int(p[2])))
    errs.sort()
    ts = [t for t, _ in errs]
    out = []
    for t, w in asks:
        i = bisect.bisect_left(ts, t - w); j = bisect.bisect_right(ts, t)
        bad = {errs[k][1] for k in range(i, j)}
        roots = sorted(s for s in bad if not any(d in bad for d in deps.get(s, ())))
        out.append(' '.join(roots) if roots else '-')
    return '\n'.join(out)
def gen(r, ns, ne, nb, nq, T, W):
    names = [f'svc{i:04d}' for i in range(ns)]
    callers = [[] for _ in range(ns)]
    lines = []
    for a in range(ns):
        for b in r.sample(range(ns), r.randint(0, 3)):
            if b != a:
                lines.append(f'dep {names[a]} {names[b]}'); callers[b].append(a)
    for _ in range(ne):
        lines.append(f'err {r.randint(0, T)} {names[r.randrange(ns)]}')
    for _ in range(nb):
        s = r.randrange(ns); t = r.randint(0, T); fr = [s]
        for _ in range(3):
            nx = []
            for v in fr:
                lines.append(f'err {t + r.randint(0, 5)} {names[v]}'); nx += callers[v][:2]
            fr = nx; t += r.randint(1, 4)
    for _ in range(nq):
        lines.append(f'ask {r.randint(0, T)} {r.randint(1, W)}')
    r.shuffle(lines)
    return '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11981)
    cs = ['', 'ask 10 5\n', 'err 3 a\nask 3 0\nask 2 5\nask 8 5\nask 9 5\n',
          'dep a b\nerr 5 a\nerr 5 b\nask 5 0\n', 'dep a b\nerr 5 a\nerr 9 b\nask 9 3\nask 9 4\nask 8 3\n',
          'dep a b\ndep b a\nerr 1 a\nerr 2 b\nask 2 5\n', 'ask 10 10\ndep web api\nerr 4 web\nerr 6 api\ndep api db\nerr 7 db\n',
          'err 1 b\nerr 1 a\nerr 1 c\ndep c a\nask 1 0\n', 'dep x y\nerr 5 y\nask 5 1\n']
    cs += [gen(r, 6, 10, 2, 8, 30, 6), gen(r, 40, 100, 10, 50, 300, 30), gen(r, 500, 5000, 200, 2000, 20000, 300)]
    return cs
def big():
    return gen(random.Random(11982), 3000, 60000, 3000, 30000, 10 ** 6, 100)
''', 'dep web api\ndep api db\ndep web auth\ndep batch db\nerr 103 web\nerr 100 db\nerr 101 api\nask 105 10\nerr 160 auth\nerr 170 web\nask 175 20\nerr 300 batch\nask 300 0\nask 500 60\n', big_limit=3)
# 실측(etude-linux): 바른 풀이 큰 입력 0.41초(경보 5만, 창 안 경보 약 2천), 새 경보마다 G 초 안의 경보를 모두 비교하는 풀이는 23초
#   큰 입력 답: 장애 3만 2천여 개, 가장 큰 장애 94 경보(전부 한 묶음·전부 따로가 아님)
ALERT = Lab('alert_groups', r'''
import random
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if not ls: return '0'
    g = int(ls[0][0]); nb = {}; al = []
    for p in ls[1:]:
        if p[0] == 'link':
            nb.setdefault(p[1], []).append(p[2]); nb.setdefault(p[2], []).append(p[1])
        else: al.append((int(p[1]), len(al), p[2]))
    al.sort()
    par = list(range(len(al)))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    last = {}
    for k, (t, _, s) in enumerate(al):
        for o in [s] + nb.get(s, []):
            if o in last and t - al[last[o]][0] <= g:
                a, b = find(k), find(last[o])
                if a != b: par[max(a, b)] = min(a, b)
        last[s] = k
    grp = {}
    for k, (t, _, s) in enumerate(al):
        r = find(k)
        if r not in grp: grp[r] = [t, t, 0, set()]
        e = grp[r]; e[1] = t; e[2] += 1; e[3].add(s)
    out = [str(len(grp))]
    for r in sorted(grp):
        a, b, c, ss = grp[r]; out.append(f'{a} {b} {c} {len(ss)}')
    return '\n'.join(out)
def gen(r, g, ns, deg, na, T, nb, bl):
    names = [f'n{i:05d}' for i in range(ns)]
    adj = [[] for _ in range(ns)]
    lines = []
    for _ in range(ns * deg // 2):
        a, b = r.randrange(ns), r.randrange(ns)
        if a != b: lines.append(f'link {names[a]} {names[b]}'); adj[a].append(b); adj[b].append(a)
    al = []
    for _ in range(na):
        al.append(f'alert {r.randint(0, T)} {names[r.randrange(ns)]}')
    for _ in range(nb):
        v = r.randrange(ns); t = r.randint(0, T)
        for _ in range(bl):
            al.append(f'alert {t} {names[v]}'); t += r.randint(0, g + g // 3)
            if adj[v] and r.random() < 0.7: v = r.choice(adj[v])
    r.shuffle(lines); r.shuffle(al)
    mix = lines + al
    r.shuffle(mix)
    return f'{g}\n' + '\n'.join(mix) + '\n'
def cases():
    r = random.Random(11983)
    cs = ['', '30\n', '30\nlink a b\n', '30\nalert 5 a\n', '10\nalert 0 a\nalert 10 a\nalert 21 a\n', '10\nalert 0 a\nalert 5 b\nlink a b\n',
          '10\nlink a b\nlink b c\nalert 0 a\nalert 3 c\nalert 6 b\n', '5\nalert 20 x\nalert 0 x\nalert 3 y\nalert 4 x\n',
          '10\nlink a b\nalert 0 a\nalert 8 a\nalert 15 b\n', '0\nlink a b\nalert 7 a\nalert 7 b\nalert 7 c\n',
          '10\nlink a c\nlink b c\nalert 0 a\nalert 1 b\nalert 9 c\nalert 30 c\nalert 30 d\n']
    cs += [gen(r, 10, 8, 2, 10, 100, 2, 4), gen(r, 20, 60, 3, 100, 2000, 10, 6), gen(r, 60, 2000, 3, 5000, 10 ** 5, 300, 10)]
    return cs
def big():
    return gen(random.Random(11984), 40000, 20000, 2, 40000, 10 ** 6, 1000, 10)
''', '60\nalert 100 db\nalert 130 api\nlink web api\nalert 150 web\nalert 400 cache\nalert 140 cache\nalert 420 db\nalert 470 db\nlink api db\n', big_limit=3)
# 실측(etude-linux): 바른 풀이 큰 입력 0.33초(서비스 6만, 의존 1만 2천, 작업자 20), 시각마다 전체 서비스를 훑어 시작할 것을 찾는 풀이와
#   시작 가능 목록에서 매번 min()·remove 로 고르는 풀이는 둘 다 timeout 40(시작 가능한 서비스가 수만 개라)
PLAN = Lab('restart_plan', r'''
import random, heapq
def solve(inp):
    ls = [x.split() for x in inp.split('\n') if x.strip()]
    if not ls: return 'done 0'
    k = int(ls[0][0]); dur, pri, indeg, ch = {}, {}, {}, {}
    for p in ls[1:]:
        if p[0] == 'svc':
            dur[p[1]] = int(p[2]); pri[p[1]] = int(p[3]); indeg.setdefault(p[1], 0)
        else:
            ch.setdefault(p[2], []).append(p[1]); indeg[p[1]] = indeg.get(p[1], 0) + 1
    ready = [(pri[s], s) for s in dur if indeg[s] == 0]
    heapq.heapify(ready)
    run, t, free, out = [], 0, k, []
    while ready or run:
        while free and ready:
            _, s = heapq.heappop(ready); heapq.heappush(run, (t + dur[s], s)); free -= 1
            out.append(f'{s} {t} {t + dur[s]}')
        t = run[0][0]
        while run and run[0][0] == t:
            _, s = heapq.heappop(run); free += 1
            for c in ch.get(s, ()):
                indeg[c] -= 1
                if indeg[c] == 0: heapq.heappush(ready, (pri[c], c))
    out.append(f'done {t}')
    return '\n'.join(out)
def gen(r, k, n, m, D, P, back):
    names = [f's{i:05d}' for i in range(n)]
    r.shuffle(names)
    lines = [f'svc {names[i]} {r.randint(1, D)} {r.randint(1, P)}' for i in range(n)]
    for _ in range(m):
        b = r.randrange(1, n); a = r.randrange(max(0, b - back), b)
        lines.append(f'need {names[b]} {names[a]}')
    r.shuffle(lines)
    return f'{k}\n' + '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11985)
    cs = ['', '3\n', '1\nsvc a 5 1\n', '2\nsvc a 5 2\nsvc b 3 1\nsvc c 1 1\n', '1\nsvc b 2 1\nsvc a 2 1\n',
          '3\nsvc db 4 1\nsvc api 2 1\nsvc web 1 1\nneed web api\nneed api db\n',
          '1\nsvc a 3 5\nsvc b 3 1\nsvc c 1 9\nneed b a\n',
          '2\nsvc a 2 5\nsvc b 3 5\nsvc c 2 1\nsvc d 9 3\nneed c a\n',
          '2\nneed y x\nsvc x 1 2\nsvc y 1 1\nsvc z 5 1\nsvc w 5 3\n',
          '1\nsvc m 4 1\nsvc n 4 1\nsvc o 1 1\nneed o m\nneed o n\n',
          '2\nsvc a 2 1\nsvc b 2 1\nsvc c 1 3\nsvc d 1 1\nsvc e 1 1\nneed d b\nneed e b\n']
    cs += [gen(r, 2, 8, 6, 5, 3, 4), gen(r, 3, 50, 60, 20, 5, 10), gen(r, 7, 2000, 3000, 50, 9, 300)]
    return cs
def big():
    return gen(random.Random(11986), 20, 60000, 12000, 100, 9, 30000)
''', '2\nsvc db 30 1\nsvc cache 10 2\nsvc api 20 1\nsvc web 10 1\nsvc batch 40 3\nneed api db\nneed api cache\nneed web api\n', big_limit=3)
b = SetBuilder(1198, '종합 실전 1 장애 분석: 오류 창의 근원 서비스, 경보를 장애로 묶기, 작업자 K 명의 복구 순서',
               '편집기에 파이썬 코드를 써서 장애 분석 도구를 만듭니다. 시간 창 안의 오류와 의존 관계로 근원 서비스 짚기(정렬·이진 탐색·집합), '
               '시각이 가깝고 연결된 경보를 한 장애로 묶기(해시·합치기 구조), 의존과 우선순위를 지키며 작업자 K 명으로 복구 순서 짜기(위상 순서·힙)처럼 '
               '여러 단원의 기법을 한 문제에서 이어 쓰고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 171, '🚨',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1198)
b.use_case = '장애가 났을 때 수만 줄의 오류 로그와 의존 관계에서 근원 후보를 바로 짚고, 쏟아진 경보를 장애 단위로 묶고, 복구 순서를 계획할 수 있어요.'
b.advanced = True


def lab(L, title, desc, hint, code, notes):
    sol = (f"cat > /root/algo/{L.name}.py <<'EOF'\n{code.strip()}\nEOF\n"
           f"python3 /root/algo/{L.name}.py < /root/algo/{L.name}_example.txt\n\n" + '\n'.join('# ' + x for x in notes))
    quest(b, chk, L, title, desc, hint, sol)

lab(ROOT, '오류 창에서 근원 서비스 짚기',
    '`root_cause.py` 의 입력은 줄마다 다음 셋 중 하나입니다. '
    '줄의 순서는 섞여 있고, `dep`·`err` 줄은 어디에 있든 모든 질의에 쓰입니다.\n\n'
    '- `dep A B`: 서비스 A 가 B 를 직접 부른다(A 와 B 는 다름).\n- `err 시각 서비스`: 그 시각(정수 초)에 서비스가 오류를 냈다.\n- `ask 시각 W`: 질의. 창은 `[시각 - W, 시각]`(양 끝 포함)입니다.\n\n'
    '질의마다, 창 안에 오류가 한 번이라도 난 서비스 중 **자기가 직접 부르는 서비스 가운데 창 안에서 오류가 난 것이 하나도 없는** 서비스를 근원 후보로 봅니다. '
    '질의 순서대로, 근원 후보를 이름순(문자열 순)으로 공백으로 이어 한 줄씩 출력하세요. '
    '후보가 없으면 `-` 입니다.\n\n'
    '예시 입력의 답은 `db`, `auth`, `batch`, `-` 을 한 줄씩 쓴 것입니다(첫 질의의 창 95~105 에는 db·api·web 오류가 있는데, api 는 오류 난 db 를, web 은 오류 난 api 를 부르므로 db 만 남음).',
    '오류 기록을 시각순으로 한 번 정렬해 두면, 질의마다 창의 처음과 끝 위치를 `bisect` 로 찾아 그 사이만 보면 됩니다. '
    '창 안의 서비스를 집합으로 모은 뒤, 서비스마다 직접 부르는 목록에 집합 안의 서비스가 있는지 봅니다. '
    '질의마다 오류 기록을 처음부터 훑으면 오류 7만 건·질의 3만 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys, bisect

deps = {}   # 서비스 -> 직접 부르는 서비스들
errs = []   # (시각, 서비스)
asks = []
for line in sys.stdin.read().split('\n'):
    p = line.split()
    if not p:
        continue
    if p[0] == 'dep':
        deps.setdefault(p[1], []).append(p[2])
    elif p[0] == 'err':
        errs.append((int(p[1]), p[2]))
    else:
        asks.append((int(p[1]), int(p[2])))
errs.sort()
times = [t for t, _ in errs]
out = []
for t, w in asks:
    i = bisect.bisect_left(times, t - w)   # 창의 첫 오류
    j = bisect.bisect_right(times, t)      # 창 바로 뒤
    bad = set(s for _, s in errs[i:j])
    roots = sorted(s for s in bad if not any(d in bad for d in deps.get(s, [])))
    out.append(' '.join(roots) if roots else '-')
print('\n'.join(out))
''',
    ['정렬 O(E log E) 한 번, 질의마다 O(log E + 창 안 오류 수 × 직접 의존 수)',
     '오류는 의존을 거슬러 부르는 쪽으로 번진다고 보고, 창 안에서 아래쪽이 멀쩡한 오류 서비스를 근원으로 짚는다. 서로 부르는 순환(A↔B)이 둘 다 오류면 둘 다 근원이 아니다',
     'dep·err 를 모두 읽은 뒤에 질의에 답해야 한다(질의 뒤에 나온 오류도 창 안이면 센다)'])

lab(ALERT, '흩어진 경보를 장애 단위로 묶기',
    '`alert_groups.py` 의 입력은 첫 줄이 묶는 간격 `G`(초)이고, 그 뒤 줄은 다음 둘 중 하나입니다(순서는 섞여 있음).\n\n'
    '- `link A B`: 서비스 A 와 B 가 연결돼 있다(방향 없음).\n- `alert 시각 서비스`: 경보 하나(시각은 정수 초).\n\n'
    '두 경보는 **시각 차이가 G 이하**이고 **같은 서비스이거나 연결된 서비스**이면 관련이 있습니다. '
    '관련 있는 경보끼리, 관련의 관련까지 이어서 한 장애로 묶습니다(A 와 B, B 와 C 가 관련이면 A 와 C 의 시각 차이가 G 보다 커도 셋은 한 장애).\n\n'
    '첫 줄에 장애 수를, 그 뒤 장애마다 `첫시각 끝시각 경보수 서비스수` 를 한 줄씩 출력하세요. '
    '장애는 첫 경보 순서로 놓습니다(경보는 시각순, 같은 시각이면 입력에 먼저 나온 것이 먼저). 경보가 없으면 `0` 만 출력합니다.\n\n'
    '예시 입력의 답은 첫 줄 `4` 와 `100 150 3 3`, `140 140 1 1`, `400 400 1 1`, `420 470 2 1` 입니다(db 100·api 130·web 150 은 연결을 따라 이어지고, cache 두 경보는 260초 떨어져 따로, db 420 은 같은 서비스의 db 100 과 320초 떨어져 새 장애).',
    '경보를 시각순으로 보면서, 서비스마다 **가장 최근 경보** 하나만 기억해도 됩니다. '
    '같은 서비스의 더 이른 경보가 새 경보와 G 안이라면 그 경보와 최근 경보도 G 안이라 이미 한 장애이기 때문입니다. '
    '새 경보는 자기 서비스와 연결된 서비스들의 최근 경보와만 비교해, 관련이 있으면 두 장애를 합칩니다(대표를 따라가는 합치기 구조). 새 경보마다 G 초 안의 경보를 모두 비교하면 창 안 경보가 수천 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys

lines = [x.split() for x in sys.stdin.read().split('\n') if x.strip()]
if not lines:
    print(0)
    sys.exit()
g = int(lines[0][0])
nbr = {}     # 서비스 -> 연결된 서비스들
alerts = []  # (시각, 입력 순서, 서비스)
for p in lines[1:]:
    if p[0] == 'link':
        nbr.setdefault(p[1], []).append(p[2])
        nbr.setdefault(p[2], []).append(p[1])
    else:
        alerts.append((int(p[1]), len(alerts), p[2]))
alerts.sort()
parent = list(range(len(alerts)))

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

last = {}  # 서비스 -> 그 서비스의 가장 최근 경보 번호
for k, (t, _, s) in enumerate(alerts):
    for o in [s] + nbr.get(s, []):
        if o in last and t - alerts[last[o]][0] <= g:
            a, b = find(k), find(last[o])
            if a != b:
                parent[max(a, b)] = min(a, b)  # 먼저 처리된 경보가 대표
    last[s] = k
groups = {}
for k, (t, _, s) in enumerate(alerts):
    r = find(k)
    if r not in groups:
        groups[r] = [t, t, 0, set()]
    e = groups[r]
    e[1] = t
    e[2] += 1
    e[3].add(s)
out = [str(len(groups))]
for r in sorted(groups):
    a, b, c, ss = groups[r]
    out.append(f'{a} {b} {c} {len(ss)}')
print('\n'.join(out))
''',
    ['경보마다 (연결 수 + 1)번만 비교하고 합치기는 거의 상수라, 정렬을 빼면 O(N × 연결 수)',
     '대표를 늘 먼저 처리된 경보로 두면 대표 번호 순서가 곧 장애의 첫 경보 순서다',
     '관련의 관련까지 묶어야 해서, 새 경보를 처음 만난 장애 하나에만 넣으면 두 장애를 잇는 경보에서 틀린다'])

lab(PLAN, '작업자 K 명으로 서비스 복구 순서 짜기',
    '`restart_plan.py` 의 입력은 첫 줄이 작업자 수 `K`(1 이상)이고, 그 뒤 줄은 다음 둘 중 하나입니다(순서는 섞여 있음).\n\n'
    '- `svc 이름 분 우선순위`: 멈춘 서비스, 다시 올리는 데 걸리는 분(1 이상), 우선순위(숫자가 작을수록 먼저).\n- `need A B`: A 는 B 의 복구가 끝난 뒤에야 시작할 수 있다. '
    '순환은 없고, 이름은 모두 `svc` 줄에 있습니다.\n\n'
    '시각 0 에 모든 서비스가 멈춰 있고 작업자 K 명이 복구를 시작합니다. '
    '작업자 한 명은 서비스 하나를 맡아 끝까지 올립니다. '
    '놀고 있는 작업자가 있으면 **지금 시작할 수 있는** 서비스 중 우선순위가 가장 앞선 것(같으면 이름순)을 바로 맡기고, 작업자나 시작할 서비스가 떨어질 때까지 되풀이합니다. '
    '같은 시각에 끝나는 복구는 **모두 반영한 뒤** 맡길 것을 고릅니다.\n\n'
    '맡긴 순서대로 `이름 시작 끝` 을 한 줄씩, 마지막에 `done 모두끝난시각` 을 출력하세요. '
    '서비스가 없으면 `done 0` 입니다.\n\n'
    '예시 입력의 답은 `db 0 30`, `cache 0 10`, `batch 10 50`, `api 30 50`, `web 50 60`, `done 60` 입니다(10분에 cache 가 끝났을 때 api 는 아직 db 를 기다리므로 batch 가 작업자를 차지함).',
    '서비스마다 아직 안 끝난 선행 수를 세어 두고, 시작할 수 있는 서비스는 `(우선순위, 이름)` 힙에, 진행 중인 복구는 `(끝 시각, 이름)` 힙에 둡니다. '
    '작업자를 채운 뒤 다음 시각은 진행 중 힙 맨 위의 끝 시각입니다. '
    '그 시각에 끝나는 것을 모두 꺼내 뒤에 기다리던 서비스의 선행 수를 줄이고, 0 이 되면 시작 가능 힙에 넣습니다. '
    '시각마다 서비스 전체를 훑거나, 시작 가능 목록에서 매번 가장 앞선 것을 찾아 지우면 서비스 6만 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
import sys, heapq

lines = [x.split() for x in sys.stdin.read().split('\n') if x.strip()]
if not lines:
    print('done 0')
    sys.exit()
k = int(lines[0][0])
dur, pri, waiting, after = {}, {}, {}, {}
for p in lines[1:]:
    if p[0] == 'svc':
        dur[p[1]], pri[p[1]] = int(p[2]), int(p[3])
        waiting.setdefault(p[1], 0)
    else:  # need A B: A 는 B 뒤에
        after.setdefault(p[2], []).append(p[1])
        waiting[p[1]] = waiting.get(p[1], 0) + 1
ready = [(pri[s], s) for s in dur if waiting[s] == 0]
heapq.heapify(ready)
running = []  # (끝 시각, 서비스)
t, free, out = 0, k, []
while ready or running:
    while free and ready:
        _, s = heapq.heappop(ready)
        heapq.heappush(running, (t + dur[s], s))
        free -= 1
        out.append(f'{s} {t} {t + dur[s]}')
    t = running[0][0]                        # 다음으로 끝나는 시각
    while running and running[0][0] == t:    # 이 시각에 끝나는 것을 모두 반영
        _, s = heapq.heappop(running)
        free += 1
        for c in after.get(s, []):
            waiting[c] -= 1
            if waiting[c] == 0:
                heapq.heappush(ready, (pri[c], c))
out.append(f'done {t}')
print('\n'.join(out))
''',
    ['서비스마다 힙에 두 번 들어가고 나오며, need 줄마다 선행 수를 한 번 줄이므로 O((N + M) log N)',
     '1168 build_time(작업자 무제한)과 달리 작업자가 모자라면, 지금 시작할 수 있는 낮은 우선순위(batch)가 곧 풀릴 높은 우선순위(api)보다 먼저 작업자를 차지한다',
     '중요한 서비스를 먼저 올리려면 우선순위만으로는 모자라고, 작업자 일부를 남겨 두거나 뒤 서비스의 우선순위를 선행에 물려줘야 한다'])

if __name__ == '__main__':
    preview(b)
