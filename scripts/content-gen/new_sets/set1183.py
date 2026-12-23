import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1183: 알고리즘 단원 131(해시와 집합) 코드 실습 3 — 1169 뒤(display 46, 심화 1175 앞). 코드 실습만 4개.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습 세트 '3': 입력이 실제 접근 로그·설정 파일·DNS 질의 로그·결제 요청에 가깝고, 규칙 2~3개를 함께 지켜야 한다.
# 겹침: 1152 는 목록 대조·세기·묶기, 1153 은 설정 비교(같은 키의 값 차이)·첫 중복·합 쌍·같은 패키지 묶음·경로별 최다 IP,
#   1169 는 LRU·요청 응답 짝·합이 K 인 구간·중복 없는 가장 긴 구간, 1175 는 일관된 해싱·두 단계 조인·창 안의 고유 수.
#   여기서는 사용자별 마지막 시각 사전으로 세션 나누기(간격·logout 규칙), 표기를 정규화한 키로 설정 키 충돌 찾기(1153 config_diff 는
#   같은 표기의 값 비교, 여기는 다른 표기가 같은 키가 되는 것), 도메인 뒤쪽 조각을 집합에서 찾는 차단·허용 규칙(가장 구체적인 규칙이 이김),
#   멱등 키 사전으로 재전송·충돌·만료 판정을 다룬다. 같은 묶음의 1152 '같은 파일 찾기'(크기→해시) 퀴즈와 겹쳐 파일 중복 찾기는 넣지 않았다.
# 큰 입력 실측(2026-12-15, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석. 다른 에이전트와 함께 돌려 부하가 있어 여러 번 잰 가장 작은 값(부하 때 최대 0.8초).

# 실측: 바른 풀이 약 0.45초(20만 줄·4만 명), 줄마다 앞 로그를 거슬러 같은 사용자의 직전 줄을 찾는 풀이는 timeout 30


b = SetBuilder(1183, '해시로 풀기 3: 세션 나누기, 설정 키 충돌, 도메인 차단 규칙, 멱등 키',
               '파이썬 solution 함수를 써서 실제 로그·설정에 가까운 입력을 사전과 집합으로 처리합니다. 접근 로그를 사용자별 세션으로 나누고, 표기만 다른 설정 키 충돌을 찾고, '
               'DNS 질의를 차단·허용 규칙에 맞춰 판정하고, 결제 요청의 멱등 키로 재전송과 충돌을 가립니다.',
               'linux', '알고리즘', 131, 46, '🔑',
               [{"title": "Python 문서: 매핑 형 dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Python 문서: 집합 형 set", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}], 1183)
b.use_case = '로그 줄을 한 번만 훑으면서 "이 사용자·키·도메인에 대해 지금까지 본 것"을 사전에 두면, 세션 집계·설정 점검·차단 판정·중복 요청 처리를 큰 데이터에서도 바로 할 수 있어요.'


fn(b, 'session_split', '접근 로그를 사용자별 세션으로 나누기', 't, logs',
    r'''
접근 로그 `logs` 에 `["HH:MM:SS", 사용자, 동작]` 이 시각순으로 들어 있습니다(하루 안). 사용자마다 로그를 **세션**으로 나눕니다. 다음 경우에 새 세션이 시작됩니다.

- 그 사용자의 첫 로그
- 그 사용자의 직전 로그에서 `t` 초가 **넘게** 지났을 때
- 그 사용자의 직전 동작이 `"logout"` 일 때

사용자마다 `[사용자, 세션 수, 가장 긴 세션의 길이(초)]` 를 구해 이름순으로 반환하세요. 세션의 길이는 마지막 로그 시각 - 첫 로그 시각입니다.
''', r'''
0 ≤ `logs` 의 길이 ≤ 200,000
0 ≤ `t`
''',
    [(1800, [['09:00:00', 'kim', 'login'], ['09:10:00', 'lee', 'login'], ['09:25:00', 'kim', 'GET'], ['09:40:00', 'lee', 'logout'], ['09:41:00', 'lee', 'login'], ['09:55:00', 'kim', 'GET'], ['10:30:00', 'kim', 'GET']]),
     (60, [['10:00:00', 'a', 'GET']])],
    ['- kim: 09:25 → 09:55 는 정확히 1800초라 이어집니다. 10:30 은 35분 뒤라 새 세션. 세션 2개, 첫 세션 09:00~09:55 가 3300초로 가장 깁니다.\n- lee: 09:40 에 logout 했으니 1분 뒤 로그도 새 세션. 세션 2개, 첫 세션 09:10~09:40 이 1800초입니다.',
     'a 의 로그가 하나뿐이라 세션 1개, 길이 0 입니다.'],
    '사용자 이름을 키로 `[세션 시작, 직전 시각, 직전 동작, 세션 수, 가장 긴 길이]` 를 딕셔너리에 두고, 로그마다 그 사용자의 값만 고치세요. 시각은 `시*3600 + 분*60 + 초` 로 바꿔 빼면 됩니다. 로그마다 앞을 거슬러 올라가 같은 사용자를 찾으면 20만 × 수만 번입니다.',
    r'''
def solution(t, logs):
    users = {}                          # 사용자 -> [세션 시작, 직전 시각, 직전 동작, 세션 수, 가장 긴 길이]
    for clock, user, action in logs:
        h, m, s = map(int, clock.split(':'))
        now = h * 3600 + m * 60 + s
        if user not in users:
            users[user] = [now, now, action, 1, 0]
            continue
        u = users[user]
        if now - u[1] > t or u[2] == 'logout':
            u[0] = now
            u[3] += 1
        u[1], u[2] = now, action
        u[4] = max(u[4], now - u[0])
    return [[user, users[user][3], users[user][4]] for user in sorted(users)]
''', r'''
줄마다 사전 조회 한 번 O(1), 전체 O(N) + 결과 정렬. 사용자별 '마지막 본 시각' 만 있으면 앞 로그를 다시 볼 필요가 없다
웹 분석 도구의 세션(30분 비활동이면 끊김)이 이 방식이다. 경계(정확히 T, logout 다음 줄)를 명세에 적어 두지 않으면 집계가 도구마다 달라진다
''',
    gen=r'''
def hms(t):
    return f'{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}'
def gen(r, n, users, T, span=86400):
    us = [f'u{i:05d}' for i in range(users)]
    w = [1 / (i + 1) ** 0.7 for i in range(users)]
    ts = sorted(r.randrange(span) for _ in range(n))
    acts = ['GET', 'GET', 'GET', 'POST', 'login', 'logout']
    return f'{T}\n' + ''.join(f'{hms(t)} {u} {r.choice(acts)} /p{r.randint(1, 50)}\n' for t, u in zip(ts, r.choices(us, weights=w, k=n)))
def cases():
    r = random.Random(11831)
    cs = ['', '1800\n', '1800\n09:00:00 kim login /\n',
          '1800\n09:00:00 kim GET /\n09:30:00 kim GET /\n10:00:01 kim GET /\n',
          '600\n08:00:00 a logout /\n08:00:00 a login /\n08:05:00 a GET /\n',
          '60\n00:00:00 b GET /\n00:01:00 a GET /\n00:01:00 b GET /\n00:02:01 b logout /\n23:59:59 a GET /\n',
          '300\n10:00:00 lee login /\n10:04:00 lee logout /\n10:04:30 lee GET /x\n10:20:00 lee GET /y\n']
    cs += [gen(r, 40, 5, 900, 7200), gen(r, 3000, 200, 1800)]
    return cs
def big():
    return gen(random.Random(11832), 200000, 40000, 1800)
''',
    read='(int(t[0]), [x.split()[:3] for x in L[1:] if x.strip()])', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def sec(t):
    h, m, s = t.split(':')
    return int(h) * 3600 + int(m) * 60 + int(s)
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    T = int(ls[0]); st = {}
    for x in ls[1:]:
        if not x.strip(): continue
        t, u, a = x.split()[:3]
        t = sec(t); s = st.get(u)
        if s is None:
            s = st[u] = [t, t, False, 1, 0]
        elif s[2] or t - s[1] > T:
            s[0] = t; s[3] += 1
        s[1] = t; s[2] = a == 'logout'
        if t - s[0] > s[4]: s[4] = t - s[0]
    return '\n'.join(f'{u} {s[3]} {s[4]}' for u, s in sorted(st.items()))
''')

fn(b, 'key_collision', '표기만 다른 설정 키 충돌 찾기', 'keys',
    r'''
여러 설정 파일에서 모은 키 목록 `keys` 가 있습니다. 대소문자가 다르거나 `-`, `.`, `_` 중 무엇으로 이었는지만 다르면 **같은 설정**입니다. `server.port`, `SERVER_PORT`, `server-port` 가 그렇습니다.

같은 설정을 **두 가지 이상으로 적은** 경우를 찾아 `[정리한 키, 적힌 모양들]` 로 묶어 반환하세요. 정리한 키는 소문자로 바꾸고 `-` 와 `.` 를 `_` 로 바꾼 것입니다. 적힌 모양은 처음 나온 순서로 한 번씩만 담고, 전체는 정리한 키의 이름순으로 놓습니다.
''', r'''
1 ≤ `keys` 의 길이 ≤ 150,000
같은 모양의 키가 여러 번 나오기도 합니다
''',
    [(['server.port', 'db.url', 'log-level', 'SERVER_PORT', 'DB_URL', 'LOG_LEVEL', 'cache.ttl', 'log.level'],),
     (['a.b', 'a.b'],)],
    ['정리한 키로 모아 봅니다.\n\n- `db_url`: db.url, DB_URL\n- `log_level`: log-level, LOG_LEVEL, log.level\n- `server_port`: server.port, SERVER_PORT\n- `cache_ttl`: cache.ttl 하나뿐이라 뺌',
     '같은 모양이 두 번 나온 것은 문제가 아닙니다. 빈 리스트입니다.'],
    '정리한 키를 딕셔너리의 키로 두고, 값으로 `모양 -> True` 딕셔너리를 두면 중복 없이 넣은 순서가 유지됩니다. 키마다 지금까지 본 것을 처음부터 비교하면 15만 개에서 끝나지 않습니다.',
    r'''
def solution(keys):
    shapes = {}                         # 정리한 키 -> 적힌 모양들(처음 나온 순서)
    for k in keys:
        clean = k.lower().replace('-', '_').replace('.', '_')
        shapes.setdefault(clean, {})[k] = True
    return [[c, list(shapes[c])] for c in sorted(shapes) if len(shapes[c]) > 1]
''', r'''
비교 규칙(대소문자·구분자 무시)을 '정리하는 함수' 로 바꿔 키로 쓰면, 쌍마다 비교하지 않고 딕셔너리 한 번으로 같은 것끼리 모인다
환경 변수 SERVER_PORT 가 server.port 를 덮는 것처럼, 여러 모양이 한 설정이 되는 곳에서 생기는 사고를 미리 잡을 수 있다
''',
    gen=r'''
def gen(r, n, base):
    words = ['db', 'host', 'port', 'url', 'cache', 'ttl', 'log', 'level', 'max', 'pool', 'size', 'timeout', 'auth', 'token', 'retry', 'queue']
    keys = [[r.choice(words) + str(r.randint(0, 99)) if j == 0 else r.choice(words) for j in range(r.randint(2, 4))] for _ in range(base)]
    def spell(p, style):
        if style == 0: return '.'.join(p)
        if style == 1: return '_'.join(p).upper()
        if style == 2: return '-'.join(p)
        return '.'.join(p[:-1]) + '-' + p[-1]
    out = []
    for i in range(n):
        if i % 997 == 0: out.append(f'# file: part{i // 997}.conf')
        if r.random() < 0.02: out.append('')
        p = r.choice(keys)
        style = 0 if r.random() < 0.97 else r.randint(1, 3)
        v = r.choice(['1', '30', 'on', 'off', 'db:3306', 'a=b'])
        sp = r.choice(['=', ' = ', '= ', ' ='])
        out.append(spell(p, style) + sp + v)
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11833)
    cs = ['', '# only comment\n', 'a.b=1\n', 'a.b=1\na.b=2\n', 'A.B=1\na-b = 1\nA_b=2\n',
          'JAVA_OPTS=-Dx=1 -Dy=2\njava.opts = -Dx=1 -Dy=3\n', 'x.y=1\nnot a setting line\n#X_Y=2\n  X-Y =1\n', 'k=\nK= \n', 'web.port=80\nWEB_PORT=80\nweb-port=80\nweb.port=81\n']
    cs += [gen(r, 60, 20), gen(r, 4000, 1500)]
    return cs
def big():
    return gen(random.Random(11834), 150000, 110000)
''',
    read='([x.split("=", 1)[0].strip() for x in map(str.strip, L) if x and x[0] != "#" and "=" in x],)', show='"\\n".join(f"{n}: " + ", ".join(k) for n, k in r)',
    brute=r'''
def norm(k):
    return k.lower().replace('-', '_').replace('.', '_')
def solve(inp):
    sp, vals = {}, {}
    for x in inp.split('\n'):
        x = x.strip()
        if not x or x.startswith('#') or '=' not in x: continue
        k, v = x.split('=', 1)
        k, v = k.strip(), v.strip()
        n = norm(k)
        sp.setdefault(n, {})[k] = True
        vals.setdefault(n, set()).add(v)
    out = [f'{n}: {", ".join(s)} {"SAME" if len(vals[n]) == 1 else "DIFF"}' for n, s in sorted(sp.items()) if len(s) > 1]
    return '\n'.join(out) if out else 'no collision'
_s = solve
def solve(x):
    y = _s(x).strip('\n')
    return '' if y == 'no collision' else '\n'.join(z.rsplit(' ', 1)[0] for z in y.split('\n'))
''')

fn(b, 'dns_block', 'DNS 질의를 차단·허용 규칙으로 판정하기', 'rules, domains',
    r'''
광고 차단 DNS 를 만듭니다. 규칙 `rules` 는 `["block" 또는 "allow", 도메인]` 목록입니다. 규칙의 도메인이 `tracker.net` 이면 `tracker.net` 과 그 아래의 `x.tracker.net` 에 맞고, `badtracker.net` 에는 맞지 않습니다.

`domains` 의 도메인마다 판정을 차례로 반환하세요.

- 맞는 규칙이 여럿이면 **도메인이 가장 긴 규칙**을 따릅니다.
- 같은 도메인에 block 과 allow 가 둘 다 있으면 `"allow"` 입니다.
- 맞는 규칙이 없으면 `"none"` 입니다.
''', r'''
0 ≤ `rules` 의 길이 ≤ 40,000
0 ≤ `domains` 의 길이 ≤ 150,000
도메인은 모두 소문자입니다
''',
    [([['block', 'ads.example.com'], ['block', 'tracker.net'], ['allow', 'cdn.tracker.net']], ['img.ads.example.com', 'example.com', 'x.cdn.tracker.net', 'tracker.net', 'badtracker.net']),
     ([['block', 'a.b'], ['allow', 'a.b']], ['a.b'])],
    ['- `img.ads.example.com` → ads.example.com 규칙에 맞아 `block`\n- `example.com` → 규칙보다 위라 맞지 않음, `none`\n- `x.cdn.tracker.net` → tracker.net 과 cdn.tracker.net 에 모두 맞고 더 긴 쪽이 `allow`\n- `tracker.net` → `block`\n- `badtracker.net` → 점으로 나뉜 아래가 아니라 `none`',
     '같은 도메인에 둘 다 있으니 `allow` 입니다.'],
    '규칙을 `도메인 → 종류` 딕셔너리에 넣고, 도메인을 `.` 로 나눈 뒤 **앞 조각부터 하나씩 떼며** 남은 뒤쪽(`a.b.c`, `b.c`, `c`)을 찾으세요. 처음 찾은 것이 가장 긴 규칙입니다. 도메인마다 모든 규칙을 대 보면 15만 × 4만 번입니다.',
    r'''
def solution(rules, domains):
    kind = {}
    for k, d in rules:
        if k == 'allow' or d not in kind:
            kind[d] = k
    answer = []
    for d in domains:
        parts = d.split('.')
        result = 'none'
        for i in range(len(parts)):     # 앞 조각부터 떼며 긴 것부터 찾는다
            rest = '.'.join(parts[i:])
            if rest in kind:
                result = kind[rest]
                break
        answer.append(result)
    return answer
''', r'''
질의마다 조각 수(보통 5개 안쪽)만큼 사전 조회 → O(질의 × 조각). 규칙 수가 늘어도 질의당 비용이 그대로다
광고 차단 DNS(Pi-hole 등)·프록시의 도메인 목록이 이렇게 뒤쪽부터 찾는다. 접두사 목록(경로·IP 대역)도 앞에서부터 잘라 같은 방식으로 찾을 수 있다
''',
    gen=r'''
def gen(r, nr, nq):
    tlds = ['com', 'net', 'io', 'kr', 'org']
    rules, doms = [], []
    for i in range(nr):
        d = f'{r.choice(["ads", "trk", "cdn", "mx", "pix"])}{i}.{r.choice(tlds)}'
        doms.append(d); rules.append(f'block {d}')
        if r.random() < 0.2:
            s = f'{r.choice(["static", "img", "api"])}.{d}'
            doms.append(s); rules.append(f'allow {s}')
    r.shuffle(rules)
    rules = [x.replace(x.split()[1], x.split()[1].upper()) if r.random() < 0.05 else x for x in rules]
    q = []
    for i in range(nq):
        c = r.random()
        if c < 0.35: h = f'{r.choice(["www", "img", "a.b", "static"])}.{r.choice(doms)}'
        elif c < 0.55: h = r.choice(doms)
        elif c < 0.7: h = 'bad' + r.choice(doms)
        else: h = f'host{r.randint(0, 99999)}.{r.choice(["corp", "svc"])}.{r.choice(tlds)}'
        if r.random() < 0.3: h += '.'
        if r.random() < 0.05: h = h.upper()
        q.append(f'{i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d} 10.0.{r.randint(0, 9)}.{r.randint(1, 254)} {h}')
    return '--- rules\n' + '\n'.join(rules) + '\n--- requests\n' + '\n'.join(q) + '\n'
def cases():
    r = random.Random(11835)
    cs = ['', '--- rules\n--- requests\n', '--- rules\nblock a.com\n--- requests\n1 1.1.1.1 a.com\n1 1.1.1.1 ba.com\n1 1.1.1.1 x.a.com.\n',
          '--- rules\nblock x.com\nallow x.com\n--- requests\n1 c x.com\n', '--- rules\nallow X.com\nblock x.com.\n--- requests\n1 c y.X.COM\n',
          '--- rules\nblock com\nallow a.com\nblock b.a.com\n--- requests\n1 c q.b.a.com\n1 c a.com\n1 c z.com\n1 c com.\n1 c b.a.com.evil.net\n']
    cs += [gen(r, 10, 40), gen(r, 400, 3000)]
    return cs
def big():
    return gen(random.Random(11836), 30000, 150000)
''',
    read='(lambda c: ([[x.split()[0], c(x.split()[1])] for x in s.split("--- requests")[0].split("\\n")[1:] if x.strip()], [c(x.split()[-1]) for x in s.split("--- requests")[1].split("\\n") if x.strip()]))(lambda d: d.strip().lower().rstrip("."))', show='"block %d allow %d none %d" % tuple(r.count(k) for k in ("block", "allow", "none"))',
    brute=r'''
def clean(h):
    return h.strip().lower().rstrip('.')
def solve(inp):
    rules, cnt, none, sec = {}, {}, 0, None
    for x in inp.split('\n'):
        if x.strip() == '--- rules': sec = 'r'; continue
        if x.strip() == '--- requests': sec = 'q'; continue
        if not x.strip() or sec is None: continue
        if sec == 'r':
            k, d = x.split(); d = clean(d)
            if k == 'allow' or d not in rules: rules[d] = k
        else:
            p = clean(x.split()[-1]).split('.')
            for i in range(len(p)):
                d = '.'.join(p[i:])
                if d in rules:
                    key = (rules[d], d); cnt[key] = cnt.get(key, 0) + 1; break
            else:
                none += 1
    rows = sorted(cnt.items(), key=lambda t: (-t[1], t[0][0], t[0][1]))
    return '\n'.join([f'{k} {d} {n}' for (k, d), n in rows] + [f'none {none}'])
_s = solve
def solve(x):
    n = {'block': 0, 'allow': 0, 'none': 0}
    for y in _s(x).split('\n'):
        if y: n[y.split()[0]] += int(y.split()[-1])
    return 'block %d allow %d none %d' % tuple(n.values())
''')

fn(b, 'idempotency', '결제 요청의 멱등 키로 재전송과 충돌 가리기', 'ttl, requests',
    r'''
같은 결제가 두 번 처리되지 않게 요청마다 키를 붙입니다. `requests` 에는 `[시각(초), 경로, 키, 본문]` 이 시각순으로 들어 있습니다. 서버는 키마다 **처리한 요청**의 시각, 경로, 본문을 기억합니다. 요청마다 판정을 차례로 반환하세요.

- 처음 보는 키이거나, 기억한 시각에서 **`ttl` 초 이상** 지났으면 `"NEW"`. 이 요청을 새로 기억합니다.
- 아니면 경로와 본문이 기억한 것과 모두 같을 때 `"REPLAY"`, 하나라도 다르면 `"CONFLICT"`. 기억한 것은 바꾸지 않습니다.
''', r'''
1 ≤ `ttl`
0 ≤ `requests` 의 길이 ≤ 200,000
''',
    [(600, [[100, '/payments', 'pay-1', 'b71c'], [110, '/payments', 'pay-1', 'b71c'], [200, '/refunds', 'pay-1', 'b71c'], [700, '/payments', 'pay-1', 'b71c']]),
     (10, [[0, '/a', 'k', 'x'], [5, '/a', 'k', 'y'], [9, '/a', 'k', 'x']])],
    ['- 100초: 처음 보는 키 → `NEW`\n- 110초: 경로와 본문이 같음 → `REPLAY`\n- 200초: 경로가 다름 → `CONFLICT`\n- 700초: 처리한 100초에서 정확히 600초 지남 → `NEW`',
     '0초 `NEW`. 5초는 본문이 달라 `CONFLICT` 이고 기억은 x 그대로라, 9초의 x 는 `REPLAY` 입니다.'],
    '멱등 키를 키로 `(처리 시각, 경로, 본문)` 을 사전에 두면 요청마다 조회 한 번으로 판정됩니다. 기억을 바꾸는 것은 `NEW` 일 때뿐이고, TTL 은 마지막 재전송이 아니라 **처리한 시각**부터 셉니다. 요청마다 앞쪽 요청을 거슬러 올라가 같은 키를 찾으면 20만 건에서 시간이 모자랍니다.',
    r'''
def solution(ttl, requests):
    done = {}                           # 키 -> (처리한 시각, 경로, 본문)
    answer = []
    for t, path, key, body in requests:
        if key not in done or t - done[key][0] >= ttl:
            done[key] = (t, path, body)
            answer.append('NEW')
        elif done[key][1:] == (path, body):
            answer.append('REPLAY')
        else:
            answer.append('CONFLICT')
    return answer
''', r'''
키마다 조회 한 번 O(1). 네트워크가 끊겨 클라이언트가 같은 결제를 다시 보내도 두 번 청구되지 않게 하는 방식이다
실제 서버는 이 사전을 Redis 같은 곳에 두고 키에 만료 시간을 건다(만료된 키는 지워져 메모리가 무한히 늘지 않는다)
''',
    gen=r'''
def gen(r, n, ttl, step, reuse):
    t, keys, out = 1000, [], []
    paths = ['/payments', '/refunds', '/orders']
    for i in range(n):
        t += r.randint(0, step)
        if keys and r.random() < reuse:
            j = len(keys) - 1 - min(int(r.expovariate(1 / 3000)), len(keys) - 1) if r.random() < 0.7 else r.randrange(len(keys))
            k, p, b = keys[j]
            if r.random() < 0.15:
                if r.random() < 0.3: p = r.choice(paths)
                else: b = f'{r.getrandbits(24):06x}'
        else:
            k, p, b = f'pay-{r.getrandbits(40):010x}', r.choice(paths), f'{r.getrandbits(24):06x}'
            keys.append((k, p, b))
        out.append(f'{t} POST {p} {k} {b}')
    return f'{ttl}\n' + '\n'.join(out) + '\n'
def cases():
    r = random.Random(11837)
    cs = ['', '60\n', '60\n5 POST /p k1 aa\n', '60\n5 POST /p k1 aa\n65 POST /p k1 bb\n66 POST /p k1 aa\n',
          '60\n5 POST /p k1 aa\n64 POST /p k1 bb\n64 POST /q k1 aa\n64 POST /p k1 aa\n',
          '10\n1 POST /p a x\n2 POST /p b x\n3 POST /p a y\n12 POST /p b y\n12 POST /p a y\n']
    cs += [gen(r, 50, 20, 3, 0.5), gen(r, 3000, 300, 2, 0.4)]
    return cs
def big():
    return gen(random.Random(11838), 200000, 3600, 2, 0.4)
''',
    read='(int(t[0]), [[int(x.split()[0]), *x.split()[2:5]] for x in L[1:] if x.strip()])', show='"\\n".join([f"{k} {r.count(k)}" for k in ("NEW", "REPLAY", "CONFLICT")] + [f"{q[0]} {q[2]}" for q, x in zip(a[1], r) if x == "CONFLICT"])',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    c = {'NEW': 0, 'REPLAY': 0, 'CONFLICT': 0}; bad = []
    if ls[0].strip():
        ttl = int(ls[0]); st = {}
        for x in ls[1:]:
            if not x.strip(): continue
            t, _, path, key, body = x.split()[:5]
            t = int(t); s = st.get(key)
            if s is None or t - s[0] >= ttl:
                st[key] = (t, path, body); c['NEW'] += 1
            elif s[1] == path and s[2] == body:
                c['REPLAY'] += 1
            else:
                c['CONFLICT'] += 1; bad.append(f'{t} {key}')
    return '\n'.join([f'{k} {v}' for k, v in c.items()] + bad)
''')

if __name__ == '__main__':
    preview(b)
