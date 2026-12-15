import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1188: 알고리즘 단원 136(그래프) 실습 세트 3 — 1168 뒤, 1180(심화) 앞. 코드 실습만 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1162 는 영향 범위·최소 홉(터미널), 1163 은 시작 순서·최소 홉 거리·다익스트라·묶음 수(유니온 파인드, 끝난 뒤 한 번 세기),
#   1168 은 빌드 총시간·격자 BFS·격자 영역·여러 출발점 BFS, 1180 은 순환 경로·단계별 배포·하위 수(퀴즈: 0-1 BFS, 연결이 늘 때 묶음 수).
#   여기서는 실무 입력(그룹 정의·작업 로그·DNS 레코드·링크 목록)에 규칙 2~3개를 얹는다:
#   그룹이 그룹을 포함하는 권한 상속을 위로 펼치고 거부가 이기는 규칙(그룹마다 한 번만 계산, 1174 dep_depth 의 깊이 대신 권한 비트 합치기),
#   케이블 작업 로그 중간중간의 같은 섬 질의와 섬 크기(연결이 늘어나는 중간 질의 — 1163 은 끝난 뒤 묶음 수만),
#   CNAME 사슬을 끝까지 따라가며 대소문자·끝 점 정규화와 순환·끊긴 사슬 구분(큰 입력 없음, 규칙 문제),
#   최소 홉 "거리"가 아니라 경로 자체를 점검 중 노드를 피해 이름순 가장 앞선 것으로 출력(이전 노드 기록).
# 큰 입력 실측(2026-12-15, etude-linux·python 3.10·--cpus=1, 한도 3초, 다른 에이전트가 돌던 부하 3~4 아래)은 각 Lab 주석.

# 실측: 바른 풀이 약 0.35초. 질의마다 위로 훑는 풀이, 사용자마다 한 번씩 위로 훑어 기억하는 풀이 둘 다 timeout 30 (그룹 5000단계 사슬 + 가지, 사용자 6만, 질의 10만, ALLOW 약 36%)
PERM = Lab('perm_check', r'''
import random
def solve(inp):
    parents, ug, al, de, bit, checks = {}, {}, {}, {}, {}, []
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        if p[0] == 'member':
            for m in p[2:]:
                if m[0] == '@': parents.setdefault(m[1:], []).append(p[1])
                else: ug.setdefault(m, []).append(p[1])
        elif p[0] in ('allow', 'deny'):
            d = al if p[0] == 'allow' else de
            for q in p[2:]:
                if q not in bit: bit[q] = 1 << len(bit)
                d[p[1]] = d.get(p[1], 0) | bit[q]
        elif p[0] == 'check':
            checks.append((p[1], p[2]))
    memo = {}
    def eff(g):
        st = [g]
        while st:
            h = st[-1]
            if h in memo: st.pop(); continue
            ps = parents.get(h, ())
            todo = [q for q in ps if q not in memo]
            if todo: st.extend(todo); continue
            a, d = al.get(h, 0), de.get(h, 0)
            for q in ps:
                a |= memo[q][0]; d |= memo[q][1]
            memo[h] = (a, d); st.pop()
        return memo[g]
    ucache, out = {}, []
    for u, perm in checks:
        if u not in ucache:
            a = d = 0
            for g in ug.get(u, ()):
                ea, ed = eff(g); a |= ea; d |= ed
            ucache[u] = a & ~d
        b = bit.get(perm, 0)
        out.append(f'{u} {perm} {"ALLOW" if b and ucache[u] & b else "DENY"}')
    return '\n'.join(out)
def gen(r, ng, nu, nperm, nchk, extra, pa, pd):
    gs = [f'grp{i:05d}' for i in range(ng)]
    ps = [f'{r.choice(["repo", "db", "deploy", "log", "vault", "ci"])}{i}:{r.choice(["read", "write", "admin"])}' for i in range(nperm)]
    us = [f'user{i:05d}' for i in range(nu)]
    lines = []
    for i in range(ng):
        sub = []
        if i + 1 < ng: sub.append('@' + gs[i + 1])
        for _ in range(extra):
            j = r.randrange(i + 1, ng + 1)
            if j < ng: sub.append('@' + gs[j])
        if sub: lines.append(f'member {gs[i]} ' + ' '.join(sub))
        if r.random() < pa: lines.append(f'allow {gs[i]} ' + ' '.join(r.sample(ps, r.randint(1, 2))))
        if r.random() < pd: lines.append(f'deny {gs[i]} ' + r.choice(ps))
    for k in range(0, nu, 20):
        lines.append(f'member {r.choice(gs)} ' + ' '.join(us[k:k + 20]))
    for u in us:
        if r.random() < 0.3: lines.append(f'member {r.choice(gs)} {u}')
    for _ in range(nchk):
        lines.append(f'check {r.choice(us) if r.random() < 0.97 else "guest" + str(r.randint(0, 9))} {r.choice(ps)}')
    r.shuffle(lines)
    return '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11881)
    cs = ['', 'check kim repo:read\n', 'member dev kim\nallow dev repo:read\ncheck kim repo:read\ncheck kim repo:write\n',
          'member dev kim\nallow dev repo:read\ndeny dev repo:read\ncheck kim repo:read\n',
          'check kim db:read\nmember all @dev\nmember dev kim\nallow all db:read\n',
          'member a @b\nmember b @c\nmember c lee\ndeny a vault:read\nallow c vault:read\nallow b ci:run\ncheck lee vault:read\ncheck lee ci:run\n',
          'member a @c\nmember b @c\nmember c park\nallow a x\ndeny b y\nallow b y\nallow c z\ncheck park x\ncheck park y\ncheck park z\ncheck park w\ncheck nobody x\n',
          'member ops kim\nmember ops kim\nallow ops log:read log:write\ndeny ops log:write\ncheck kim log:read\ncheck kim log:write\n']
    cs += [gen(r, 8, 10, 6, 30, 1, 0.5, 0.3), gen(r, 60, 80, 20, 300, 2, 0.3, 0.15), gen(r, 400, 1000, 60, 3000, 1, 0.1, 0.03)]
    return cs
def big():
    return gen(random.Random(11882), 5000, 60000, 300, 100000, 1, 0.05, 0.015)
''', 'member platform @sre @dev\nmember sre kim lee\nmember dev park @intern\nmember intern choi\n'
     'allow platform repo:read\nallow sre deploy:prod\nallow dev repo:write\ndeny intern repo:write\n'
     'check kim repo:read\ncheck kim repo:write\ncheck park repo:write\ncheck choi repo:read\ncheck choi repo:write\ncheck jung repo:read\n', big_limit=3)

# 실측: 바른 풀이 약 0.38초. 질의마다 BFS 는 timeout 30, 크기·경로 압축 없는 대표 따라가기 24초, 한쪽 섬을 늘 새 이름표로 고쳐 쓰기 23초 (사슬 20개×5500, 질의 8만, YES 약 50%)
LINK = Lab('link_check', r'''
import random
def solve(inp):
    par, size, out = {}, {}, []
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        a, b = p[1], p[2]
        if p[0] == 'link':
            for v in (a, b):
                if v not in par: par[v] = v; size[v] = 1
            ra, rb = find(a), find(b)
            if ra != rb:
                if size[ra] < size[rb]: ra, rb = rb, ra
                par[rb] = ra; size[ra] += size[rb]
        else:
            ra = find(a) if a in par else None
            rb = find(b) if b in par else None
            if a == b or (ra is not None and ra == rb):
                out.append(f'YES {size[ra] if ra is not None else 1}')
            else:
                out.append(f'NO {size[ra] if ra is not None else 1} {size[rb] if rb is not None else 1}')
    return '\n'.join(out)
def gen(r, chains, length, nask):
    tails = [[f'sw{c:02d}-{0:05d}'] for c in range(chains)]
    ev = []
    total = chains * (length - 1)
    left = nask
    for k in range(total):
        c = r.randrange(chains)
        while len(tails[c]) >= length: c = (c + 1) % chains
        new = f'sw{c:02d}-{len(tails[c]):05d}'
        old = r.choice(tails[c]) if r.random() < 0.1 else tails[c][-1]
        ev.append(f'link {old} {new}' if r.random() < 0.5 else f'link {new} {old}')
        tails[c].append(new)
        for _ in range(left * (1 if r.random() < 0.5 else 0) // max(1, total - k) + (1 if r.random() < left / max(1, total - k) else 0)):
            if left <= 0: break
            left -= 1
            c1 = r.randrange(chains); c2 = c1 if r.random() < 0.5 else r.randrange(chains)
            x = r.choice(tails[c1]); y = r.choice(tails[c2]) if r.random() < 0.95 else f'sw99-{r.randint(0, 9):05d}'
            ev.append(f'ask {x} {y}')
    return '\n'.join(ev) + '\n'
def cases():
    r = random.Random(11883)
    cs = ['', 'ask a b\n', 'ask a a\n', 'link a b\nask a b\nask b a\nask a c\n', 'link a b\nlink c d\nask a d\nlink b c\nask a d\nlink a d\nask d a\n',
          'link x x\nask x x\nask x y\nlink y z\nask y y\nask q q\n', 'link a b\nlink b c\nlink c a\nask a c\nlink d e\nask e a\n']
    cs += [gen(r, 3, 6, 10), gen(r, 5, 40, 150), gen(r, 20, 300, 4000)]
    return cs
def big():
    return gen(random.Random(11884), 20, 5500, 80000)
''', 'link db-a sw1\nlink sw1 sw2\nlink db-b sw3\nask db-a db-b\nask db-a sw2\nlink sw2 sw3\nask db-a db-b\nask db-a db-c\nask db-c db-c\n', big_limit=3)

# 큰 입력 없음: 질의마다 따라가는 것이 바른 풀이이고, 이 문제는 정규화·LOOP·NXDOMAIN 규칙을 숨은 입력(3000 레코드 포함)으로 본다
CNAME = Lab('cname_resolve', r'''
import random
def norm(s):
    s = s.lower()
    return s[:-1] if s.endswith('.') else s
def solve(inp):
    cn, a, qs = {}, {}, []
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        if p[0] == 'query': qs.append(norm(p[1]))
        elif p[1] == 'CNAME': cn[norm(p[0])] = norm(p[2])
        else: a.setdefault(norm(p[0]), []).append(p[2])
    out = []
    for q in qs:
        cur, seen, hops = q, set(), 0
        while cur in cn and cur not in seen:
            seen.add(cur); cur = cn[cur]; hops += 1
        if cur in cn: out.append(f'{q} LOOP')
        elif cur in a: out.append(f'{q} {",".join(a[cur])} {hops}')
        else: out.append(f'{q} NXDOMAIN')
    return '\n'.join(out)
def gen(r, n, nq):
    names = [f'{r.choice(["api", "web", "cdn", "img", "auth", "lb", "edge"])}{i}.{r.choice(["corp", "svc", "prod"])}.example.com' for i in range(n)]
    lines = []
    for i, nm in enumerate(names):
        t = r.random()
        if t < 0.25 or i == 0:
            for _ in range(r.choice([1, 1, 1, 2, 3])): lines.append(f'{nm} A 10.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(1, 254)}')
        elif t < 0.9:
            tgt = names[r.randrange(0, i)] if r.random() < 0.93 else names[r.randrange(i, n)]
            lines.append(f'{nm} CNAME {tgt}')
        elif t < 0.95:
            lines.append(f'{nm} CNAME gone{i}.example.com')
    def mess(s):
        s = ''.join(ch.upper() if r.random() < 0.15 else ch for ch in s)
        return s + '.' if r.random() < 0.3 else s
    lines = [mess(l.split()[0]) + ' ' + ' '.join(l.split()[1:2]) + ' ' + (mess(l.split()[2]) if l.split()[1] == 'CNAME' else l.split()[2]) for l in lines]
    r.shuffle(lines)
    qs = [f'query {mess(r.choice(names)) if r.random() < 0.95 else "nohost" + str(i) + ".example.com"}' for i in range(nq)]
    return '\n'.join(lines + qs) + '\n'
def cases():
    r = random.Random(11885)
    cs = ['', 'query a.example.com\n', 'a.example.com A 10.0.0.1\nquery A.Example.COM.\n',
          'a CNAME b\nb CNAME a\nquery a\nquery b\n', 'a CNAME a\nquery a\nquery A.\n', 'x CNAME y\ny CNAME z\nquery x\nquery y\n',
          'w CNAME a\na CNAME b\nb CNAME c\nc CNAME b\nquery w\n', 'b A 10.0.0.2\nb A 10.0.0.1\na CNAME B.\nquery a.\nquery b\nquery a\n',
          'Web.Example.com. CNAME LB.example.com\nlb.example.com. A 10.1.1.1\nquery web.example.com\nquery LB.EXAMPLE.COM\n']
    cs += [gen(r, 12, 15), gen(r, 200, 300), gen(r, 3000, 5000)]
    return cs
''', 'www.corp.example.com CNAME Web.Corp.Example.com.\nweb.corp.example.com CNAME lb.corp.example.com\nlb.corp.example.com A 10.0.1.10\n'
     'LB.corp.example.com. A 10.0.1.11\nold.corp.example.com CNAME retired.corp.example.com\nloop1.corp.example.com CNAME loop2.corp.example.com\n'
     'loop2.corp.example.com CNAME loop1.corp.example.com\nquery WWW.corp.example.com\nquery lb.corp.example.com.\nquery old.corp.example.com\n'
     'query loop1.corp.example.com\nquery new.corp.example.com\n')

# 실측: 바른 풀이 약 0.46초. 큐에 경로 전체를 복사해 넣는 풀이 23초 (2줄 사다리 5만 칸, 경로 55849 장비, 점검 중 장비는 이웃 열에 겹치지 않게 두어 늘 도달 가능)
ROUTE = Lab('hop_route', r'''
import random
from collections import deque
def solve(inp):
    g, maint, route = {}, set(), None
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        if p[0] == 'link':
            g.setdefault(p[1], []).append(p[2]); g.setdefault(p[2], []).append(p[1])
        elif p[0] == 'maint': maint.add(p[1])
        elif p[0] == 'route': route = (p[1], p[2])
    if route is None: return ''
    s, t = route
    if s == t: return s
    dist = {t: 0}
    q = deque([t])
    while q:
        u = q.popleft()
        if u != t and u in maint: continue
        for v in g.get(u, ()):
            if v not in dist and (v not in maint or v == s):
                dist[v] = dist[u] + 1; q.append(v)
    if s not in dist: return 'UNREACHABLE'
    path, u = [s], s
    while u != t:
        u = min(v for v in g[u] if dist.get(v) == dist[u] - 1)
        path.append(u)
    return ' -> '.join(path)
def gen_grid(r, w, length, pm):
    nm = r.sample(range(10 ** 5, 10 ** 6), w * length)
    name = lambda i, c: f'h{nm[i * w + c]}'
    lines = []
    for i in range(length):
        for c in range(w):
            if c + 1 < w: lines.append(f'link {name(i, c)} {name(i, c + 1)}')
            if i + 1 < length: lines.append(f'link {name(i, c)} {name(i + 1, c)}')
    s, t = name(0, 0), name(length - 1, w - 1)
    prev = False
    for i in range(length):
        c = r.randrange(w)
        prev = not prev and r.random() < pm and name(i, c) not in (s, t)
        if prev: lines.append(f'maint {name(i, c)}')
    r.shuffle(lines)
    lines.insert(r.randrange(len(lines) + 1), f'route {s} {t}')
    return '\n'.join(lines) + '\n'
def gen_rand(r, n, m, pm):
    ns = [f'{r.choice(["sw", "rt", "fw", "lb"])}{i:03d}' for i in range(n)]
    lines = [f'link {r.choice(ns)} {r.choice(ns)}' for _ in range(m)]
    s, t = r.sample(ns, 2)
    lines += [f'maint {x}' for x in ns if r.random() < pm]
    r.shuffle(lines)
    lines.append(f'route {s} {t}')
    return '\n'.join(lines) + '\n'
def cases():
    r = random.Random(11886)
    cs = ['route a b\n', 'route a a\n', 'link a b\nroute a b\n', 'link a b\nroute b a\n', 'link a b\nmaint a\nmaint b\nroute a b\n',
          'link s m\nlink m t\nmaint m\nroute s t\n', 'link s z\nlink z t\nlink s y\nlink y t\nroute s t\n',
          'link s b\nlink s a\nlink b c\nlink a d\nlink d t\nlink c t\nroute s t\n', 'link s a\nlink a t\nlink s b\nlink b c\nlink c t\nmaint a\nroute s t\n',
          'link a b\nlink b c\nlink c a\nlink c d\nlink x y\nroute a y\n', 'link x y\nlink y x\nlink x x\nroute x y\n']
    cs += [gen_rand(r, 10, 14, 0.2), gen_rand(r, 60, 120, 0.15), gen_grid(r, 3, 30, 0.1), gen_rand(r, 3000, 6000, 0.1), gen_grid(r, 4, 500, 0.08)]
    return cs
def big():
    return gen_grid(random.Random(11887), 2, 50000, 0.3)
''', 'link bastion sw-a\nlink bastion sw-b\nlink sw-a core1\nlink sw-b core2\nlink core1 db\nlink core2 db\nlink sw-a sw-b\nlink bastion fw\n'
     'link fw db\nmaint fw\nroute bastion db\n', big_limit=3)

b = SetBuilder(1188, '그래프로 풀기 3: 그룹 권한 상속, 작업 중 같은 섬 확인, CNAME 끝까지 따라가기, 최소 홉 경로 출력',
               '편집기에 파이썬 코드를 써서 실무 입력을 그래프로 다룹니다. 그룹이 그룹을 포함하는 권한 상속을 펼쳐 거부가 이기는 규칙으로 사용자 권한을 판정하고, '
               '케이블 작업 로그 중간중간 두 장비가 같은 섬에 있는지와 섬 크기를 답하고, DNS CNAME 사슬을 대소문자·끝 점을 정리하며 끝까지 따라가 순환과 끊긴 사슬을 가리고, '
               '점검 중인 장비를 피해 최소 홉 경로 자체를 출력합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 136, 146, '🔗',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "RFC 1034: Domain Names - Concepts and Facilities", "url": "https://www.rfc-editor.org/rfc/rfc1034"}], 1188)
b.use_case = '중첩 그룹 권한 점검, 작업 중 이중화 확인, 별칭 사슬 추적, 장애 시 우회 경로 안내처럼 관계를 따라가야 하는 운영 질문에 큰 입력에서도 바로 답할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(PERM, '중첩 그룹으로 받은 실제 권한',
    '`perm_check.py` 의 입력은 권한 시스템을 내보낸 줄들입니다. 줄의 종류는 넷입니다.\n\n'
    '- `member 그룹 이름...` — 이름이 사용자면 그 그룹의 구성원입니다. `@그룹2` 처럼 `@` 가 붙으면 **그룹2 의 구성원 전체가 이 그룹의 구성원**입니다(여러 단계로 이어질 수 있음). 같은 그룹의 `member` 줄이 여러 번 나올 수 있습니다.\n'
    '- `allow 그룹 권한...` / `deny 그룹 권한...` — 그 그룹의 구성원에게 권한을 주거나 막습니다.\n'
    '- `check 사용자 권한` — 판정할 질의입니다.\n\n'
    '사용자는 자신이 (직접이든 포함을 거쳐서든) 속한 그룹 중 하나라도 `allow` 하고, 아무 그룹도 `deny` 하지 않을 때만 그 권한이 있습니다(**거부가 이김**). 어느 그룹에도 없는 사용자는 아무 권한도 없습니다. '
    '판정은 모든 줄을 다 읽은 뒤의 상태로 하므로 `check` 가 정의보다 먼저 나와도 됩니다. 그룹 포함에는 순환이 없습니다.\n\n'
    '`check` 줄마다 순서대로 `사용자 권한 ALLOW` 또는 `사용자 권한 DENY` 를 출력하세요.\n\n'
    '예시 입력의 답은 출력 예시 그대로입니다(choi 는 intern → dev → platform 으로 이어져 repo:read 를 받고, repo:write 는 dev 가 주지만 intern 이 막아 DENY. jung 은 어느 그룹에도 없음).',
    '사용자가 속한 그룹에서 "이 그룹을 포함하는 그룹" 쪽으로 위로 올라가며 권한을 모읍니다. 질의마다 위로 다시 올라가면 그룹이 수천 단계로 이어질 때 10만 질의에서 시간이 모자랍니다. '
    '그룹마다 "자기 것 + 자기를 포함하는 그룹들의 것" 을 **한 번만** 계산해 두세요(포함하는 쪽이 없는 그룹부터 진입 차수 순서로 내려 보내거나, 메모를 둔 깊이 우선 탐색). '
    '권한 이름마다 비트 하나를 주면 허용·거부 묶음을 정수의 `|` 로 합칠 수 있고, 마지막에 `허용 & ~거부` 입니다.',
    "cat > /root/algo/perm_check.py <<'EOF'\nimport sys\nfrom collections import deque, defaultdict\n\n"
    "kids = defaultdict(list)      # 그룹 -> 이 그룹이 포함하는 그룹들\nnpar = defaultdict(int)       # 그룹 -> 자기를 포함하는 그룹 수\n"
    "direct = defaultdict(list)    # 사용자 -> 직접 속한 그룹들\nallow = defaultdict(int)\ndeny = defaultdict(int)\nbit = {}\ngroups = set()\nchecks = []\n\n"
    "for line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n"
    "    if p[0] == 'member':\n        groups.add(p[1])\n        for m in p[2:]:\n            if m.startswith('@'):\n                kids[p[1]].append(m[1:])\n                npar[m[1:]] += 1\n                groups.add(m[1:])\n            else:\n                direct[m].append(p[1])\n"
    "    elif p[0] in ('allow', 'deny'):\n        groups.add(p[1])\n        mask = 0\n        for perm in p[2:]:\n            if perm not in bit:\n                bit[perm] = 1 << len(bit)\n            mask |= bit[perm]\n"
    "        if p[0] == 'allow':\n            allow[p[1]] |= mask\n        else:\n            deny[p[1]] |= mask\n"
    "    elif p[0] == 'check':\n        checks.append((p[1], p[2]))\n\n"
    "# 포함하는 쪽이 없는 그룹부터 내려 보낸다: 아래 그룹은 위 그룹의 허용·거부를 모두 받는다\n"
    "q = deque(g for g in groups if npar[g] == 0)\nwhile q:\n    g = q.popleft()\n    for k in kids[g]:\n        allow[k] |= allow[g]\n        deny[k] |= deny[g]\n        npar[k] -= 1\n        if npar[k] == 0:\n            q.append(k)\n\n"
    "cache = {}\nout = []\nfor u, perm in checks:\n    if u not in cache:\n        a = d = 0\n        for g in direct.get(u, ()):\n            a |= allow[g]\n            d |= deny[g]\n        cache[u] = a & ~d\n"
    "    ok = cache[u] & bit.get(perm, 0)\n    out.append(f'{u} {perm} ' + ('ALLOW' if ok else 'DENY'))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/perm_check.py < /root/algo/perm_check_example.txt\n\n"
    "# 그룹마다 한 번씩만 합치므로 O(그룹 + 포함 관계 + 질의). 질의마다 위로 훑으면 O(질의 × 그룹 깊이)\n"
    "# 거부가 이기는 규칙은 '허용 묶음' 과 '거부 묶음' 을 따로 모은 뒤 마지막에 빼야 지켜진다(중간에 빼면 다른 길로 온 허용이 되살아난다)\n"
    "# 실제 디렉터리 서비스는 그룹 순환을 허용하기도 한다. 그때는 순환 안의 그룹을 하나로 묶은 뒤(강한 연결 요소) 같은 방식으로 내려 보낸다")

lab(LINK, '케이블 작업 중 두 장비가 같은 섬에 있는지',
    '`link_check.py` 의 입력은 케이블 작업 로그입니다. 작업 전에는 아무 장비도 연결돼 있지 않습니다.\n\n'
    '- `link a b` — 장비 a 와 b 를 잇습니다(양방향). 이어진 장비끼리는 여러 다리를 건너서도 통하고, 이렇게 서로 통하는 장비 묶음을 **섬**이라 부릅니다.\n'
    '- `ask a b` — **그 시점까지의** 연결로 두 장비가 같은 섬인지 묻습니다.\n\n'
    '`ask` 마다 같은 섬이면 `YES 섬크기`, 아니면 `NO a의섬크기 b의섬크기` 를 출력하세요. 섬 크기는 섬에 든 장비 수이고, 아직 한 번도 `link` 에 나오지 않은 장비는 혼자인 섬(크기 1)입니다. '
    '`ask a a` 처럼 같은 장비면 언제나 `YES` 입니다.\n\n'
    '예시 입력의 답은 출력 예시 그대로입니다(첫 질의 때 db-a 쪽은 db-a·sw1·sw2, db-b 쪽은 db-b·sw3 이고, sw2–sw3 작업 뒤에는 다섯 대가 한 섬. db-c 는 로그에 없어 크기 1).',
    '질의마다 그래프를 새로 훑으면 섬이 커질수록 느려져 10만 질의에서 시간이 모자랍니다. 장비마다 "대표" 를 가리키게 하고, 잇기는 두 대표를 잇는 것, 묻기는 대표가 같은지 보는 것으로 바꾸세요. '
    '대표를 따라 올라가는 길이 길어지지 않게 **작은 섬을 큰 섬 밑에** 붙이고(크기는 대표에 기록), 올라간 길을 대표 쪽으로 줄여 두세요. 어느 한쪽 섬 전체를 매번 새 대표로 고쳐 쓰면 긴 사슬에서 느려집니다.',
    "cat > /root/algo/link_check.py <<'EOF'\nimport sys\n\nparent = {}\nsize = {}\n\n"
    "def find(x):\n    root = x\n    while parent[root] != root:\n        root = parent[root]\n    while parent[x] != root:       # 올라온 길을 대표에 바로 붙인다\n        parent[x], x = root, parent[x]\n    return root\n\n"
    "def add(x):\n    if x not in parent:\n        parent[x] = x\n        size[x] = 1\n\n"
    "out = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    a, b = p[1], p[2]\n"
    "    if p[0] == 'link':\n        add(a)\n        add(b)\n        ra, rb = find(a), find(b)\n        if ra != rb:\n            if size[ra] < size[rb]:\n                ra, rb = rb, ra\n            parent[rb] = ra            # 작은 섬을 큰 섬 밑에\n            size[ra] += size[rb]\n"
    "    else:\n        sa = size[find(a)] if a in parent else 1\n        sb = size[find(b)] if b in parent else 1\n"
    "        if a == b or (a in parent and b in parent and find(a) == find(b)):\n            out.append(f'YES {sa}')\n        else:\n            out.append(f'NO {sa} {sb}')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/link_check.py < /root/algo/link_check_example.txt\n\n"
    "# 크기 기준 붙이기 + 경로 압축이면 연산마다 사실상 상수. 둘 다 빼면 긴 사슬에서 대표까지 O(N) 이 되어 전체 O(N²)\n"
    "# 같은 섬이라도 케이블 한 가닥이 끊기면 갈라질 수 있다. '한 가닥이 끊겨도 통하는가' 는 다리(bridge) 찾기라는 다른 문제다")

lab(CNAME, 'DNS 별칭을 끝까지 따라가기',
    '`cname_resolve.py` 의 입력은 DNS 레코드와 질의입니다.\n\n'
    '- `이름 CNAME 대상` — 이름은 대상의 별칭입니다. 이름마다 CNAME 은 많아야 하나이고, CNAME 이 있는 이름에는 A 레코드가 없습니다.\n'
    '- `이름 A 주소` — 이름의 주소입니다. 한 이름에 A 레코드가 여러 줄일 수 있습니다.\n'
    '- `query 이름` — 이 이름을 풀어 달라는 질의입니다.\n\n'
    '이름은 **대소문자를 구분하지 않고 끝의 점 하나는 없는 것과 같습니다**(`Web.Example.com.` = `web.example.com`). 질의마다 CNAME 을 따라가 A 레코드가 있는 이름에 닿으면 '
    '`이름 주소들 홉수` 를 출력하세요. 이름은 소문자·끝 점 없이, 주소들은 그 이름의 A 레코드를 **입력에 나온 순서대로** 쉼표로 이은 것, 홉수는 따라간 CNAME 수입니다. '
    '따라가다 이미 지난 이름을 다시 만나면 `이름 LOOP`, A 도 CNAME 도 없는 이름에 닿으면(질의한 이름 자체 포함) `이름 NXDOMAIN` 입니다.\n\n'
    '예시 입력의 답은 출력 예시 그대로입니다(www 는 web → lb 로 두 번 건너가고, lb 의 A 두 줄은 이름 표기가 달라도 같은 이름. old 는 없는 이름을 가리킴).',
    '레코드를 읽을 때 이름을 먼저 정리(`lower()` 와 끝 점 떼기)한 뒤 사전에 넣고, 질의 이름도 똑같이 정리하세요. 따라갈 때는 지나온 이름을 집합에 모아 두면 순환을 알아챕니다. '
    '`a → b → c → b` 처럼 출발점이 고리에 들지 않아도 순환입니다. 고리로 정하려면 출발 이름만이 아니라 지나온 모든 이름과 비교해야 합니다.',
    "cat > /root/algo/cname_resolve.py <<'EOF'\nimport sys\n\ndef clean(name):\n    name = name.lower()\n    if name.endswith('.'):\n        name = name[:-1]\n    return name\n\n"
    "alias = {}\naddrs = {}\nqueries = []\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n"
    "    if p[0] == 'query':\n        queries.append(clean(p[1]))\n    elif p[1] == 'CNAME':\n        alias[clean(p[0])] = clean(p[2])\n    else:\n        addrs.setdefault(clean(p[0]), []).append(p[2])\n\n"
    "for name in queries:\n    cur, seen = name, {name}\n    result = None\n    while cur in alias:\n        cur = alias[cur]\n        if cur in seen:\n            result = 'LOOP'\n            break\n        seen.add(cur)\n"
    "    if result is None:\n        if cur in addrs:\n            result = ','.join(addrs[cur]) + ' ' + str(len(seen) - 1)\n        else:\n            result = 'NXDOMAIN'\n    print(name, result)\nEOF\n"
    "python3 /root/algo/cname_resolve.py < /root/algo/cname_resolve_example.txt\n\n"
    "# 이름마다 나가는 화살표가 하나뿐인 그래프라, 따라가다 다시 만나는 이름이 있으면 그 뒤로는 영원히 돈다\n"
    "# 실제 리졸버는 순환을 따로 찾기보다 CNAME 을 일정 횟수(예: 8~16번) 넘게 따라가면 실패로 끝낸다. 질의가 아주 많으면 이름마다 결과를 기억해 두면 된다\n"
    "# dig +trace 나 dig 이름 의 ANSWER 절에 CNAME 사슬이 순서대로 찍힌다")

lab(ROUTE, '점검 중인 장비를 피한 최소 홉 경로',
    '`hop_route.py` 의 입력은 네트워크 링크 목록입니다.\n\n'
    '- `link a b` — a 와 b 가 직접 이어져 있습니다(양방향).\n'
    '- `maint x` — x 는 점검 중이라 **거쳐 갈 수 없습니다**. 단, 출발지나 도착지 자체가 점검 중인 것은 괜찮습니다.\n'
    '- `route 출발 도착` — 한 줄만 나옵니다(위치는 아무 데나).\n\n'
    '출발에서 도착까지 링크 수가 가장 적은 경로를 `출발 -> ... -> 도착` 꼴로 출력하세요. 그런 경로가 여럿이면 **경로의 이름 목록을 앞에서부터 비교해(문자열 비교) 가장 앞서는 것**입니다. '
    '갈 수 없으면 `UNREACHABLE`, 출발과 도착이 같으면 그 이름 하나입니다.\n\n'
    '예시 입력의 답은 출력 예시 그대로입니다(fw 를 거치면 두 홉이지만 점검 중이라 세 홉 경로 둘 중 이름이 앞서는 sw-a 쪽).',
    '너비 우선 탐색으로 거리를 넓히며 장비마다 **처음 도착시킨 직전 장비**를 기록해 두고, 끝에서 직전 장비를 거꾸로 따라가 경로를 만드세요. 큐에 경로 전체를 복사해 넣으면 경로가 수만 홉일 때 시간이 모자랍니다. '
    '같은 거리 후보가 여럿일 때 무엇을 먼저 처리해야 경로 전체의 사전순이 지켜지는지 생각해 보세요. 점검 중인 장비는 큐에서 꺼냈을 때 더 퍼지지 않게 하세요.',
    "cat > /root/algo/hop_route.py <<'EOF'\nimport sys\nfrom collections import deque\n\nadj = {}\nmaint = set()\nroute = None\n"
    "for line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n"
    "    if p[0] == 'link':\n        adj.setdefault(p[1], set()).add(p[2])\n        adj.setdefault(p[2], set()).add(p[1])\n"
    "    elif p[0] == 'maint':\n        maint.add(p[1])\n    elif p[0] == 'route':\n        route = (p[1], p[2])\n\n"
    "if route:\n    s, t = route\n    prev = {s: None}               # 장비 -> 처음 도착시킨 직전 장비\n    q = deque([s])\n    while q and t not in prev:\n        u = q.popleft()\n"
    "        if u != s and u in maint:   # 점검 중이면 여기서 더 퍼지지 않는다\n            continue\n        for v in sorted(adj.get(u, ())):\n            if v not in prev:\n                prev[v] = u\n                q.append(v)\n"
    "    if t not in prev:\n        print('UNREACHABLE')\n    else:\n        path = []\n        u = t\n        while u is not None:\n            path.append(u)\n            u = prev[u]\n        print(' -> '.join(reversed(path)))\nEOF\n"
    "python3 /root/algo/hop_route.py < /root/algo/hop_route_example.txt\n\n"
    "# 직전 장비만 기록하면 메모리 O(N), 경로는 마지막에 한 번 O(경로 길이)로 만든다\n"
    "# 같은 거리 안에서 큐 순서가 '경로의 사전순' 과 같게 유지되므로, 처음 도착시킨 쪽이 곧 사전순으로 가장 앞선 경로다\n"
    "# traceroute 가 보여 주는 것도 이런 홉 목록이다(실제 라우팅은 홉 수 말고 비용·정책으로 고른다)")

if __name__ == '__main__':
    preview(b)
