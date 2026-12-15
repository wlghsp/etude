import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1183: 알고리즘 단원 131(해시와 집합) 코드 실습 3 — 1169 뒤(display 46, 심화 1175 앞). 코드 실습만 4개.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습 세트 '3': 입력이 실제 접근 로그·설정 파일·DNS 질의 로그·결제 요청에 가깝고, 규칙 2~3개를 함께 지켜야 한다.
# 겹침: 1152 는 목록 대조·세기·묶기, 1153 은 설정 비교(같은 키의 값 차이)·첫 중복·합 쌍·같은 패키지 묶음·경로별 최다 IP,
#   1169 는 LRU·요청 응답 짝·합이 K 인 구간·중복 없는 가장 긴 구간, 1175 는 일관된 해싱·두 단계 조인·창 안의 고유 수.
#   여기서는 사용자별 마지막 시각 사전으로 세션 나누기(간격·logout 규칙), 표기를 정규화한 키로 설정 키 충돌 찾기(1153 config_diff 는
#   같은 표기의 값 비교, 여기는 다른 표기가 같은 키가 되는 것), 도메인 뒤쪽 조각을 집합에서 찾는 차단·허용 규칙(가장 구체적인 규칙이 이김),
#   멱등 키 사전으로 재전송·충돌·만료 판정을 다룬다. 같은 묶음의 1152 '같은 파일 찾기'(크기→해시) 퀴즈와 겹쳐 파일 중복 찾기는 넣지 않았다.
# 큰 입력 실측(2026-12-15, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석. 다른 에이전트와 함께 돌려 부하가 있어 여러 번 잰 가장 작은 값(부하 때 최대 0.8초).

# 실측: 바른 풀이 약 0.45초(20만 줄·4만 명), 줄마다 앞 로그를 거슬러 같은 사용자의 직전 줄을 찾는 풀이는 timeout 30
SESS = Lab('session_split', r'''
import random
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
''', '1800\n09:00:00 kim login /\n09:10:00 lee login /\n09:25:00 kim GET /orders\n09:40:00 lee GET /cart\n'
     '09:55:00 kim GET /orders/17\n10:00:00 lee logout /\n10:01:00 lee login /\n10:30:00 kim GET /cart\n10:31:00 park GET /\n', big_limit=3)

# 실측: 바른 풀이 약 0.42초(15만 줄), 정규화 키를 리스트에 두고 in·index 로 찾는 풀이는 timeout 30
KEYC = Lab('key_collision', r'''
import random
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
''', '# file: app.properties\nserver.port = 8080\ndb.url=jdbc:mariadb://db:3306/etude\nlog-level = info\n'
     '# file: deploy.env\nSERVER_PORT=8080\nDB_URL=jdbc:mariadb://db-new:3306/etude\nLOG_LEVEL=info\ncache.ttl=60\nlog.level = debug\n', big_limit=3)

# 실측: 바른 풀이 약 0.42초(규칙 3.6만·질의 15만), 질의마다 모든 규칙에 endswith 하는 풀이는 timeout 30
DNSB = Lab('dns_block', r'''
import random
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
''', '--- rules\nblock ads.example.com\nblock tracker.net\nallow cdn.tracker.net\nblock Example.org\n--- requests\n'
     '10:00:01 10.0.0.5 ads.example.com.\n10:00:02 10.0.0.5 img.ads.example.com\n10:00:02 10.0.0.7 example.com\n'
     '10:00:03 10.0.0.7 x.cdn.tracker.net\n10:00:04 10.0.0.9 tracker.net\n10:00:05 10.0.0.9 badtracker.net\n10:00:06 10.0.0.9 WWW.example.org\n', big_limit=3)

# 실측: 바른 풀이 약 0.30초(20만 건), 요청마다 앞 요청을 거슬러 같은 키의 처리 요청을 찾는 풀이는 timeout 30
IDEM = Lab('idempotency', r'''
import random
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
''', '600\n100 POST /payments pay-7f3a b71c\n105 POST /payments pay-21d0 c104\n110 POST /payments pay-7f3a b71c\n'
     '130 POST /payments pay-21d0 c9e2\n200 POST /refunds pay-7f3a b71c\n700 POST /payments pay-7f3a b71c\n'
     '705 POST /payments pay-21d0 c9e2\n710 POST /payments pay-21d0 c9e2\n', big_limit=3)

b = SetBuilder(1183, '해시로 풀기 3: 세션 나누기, 설정 키 충돌, 도메인 차단 규칙, 멱등 키',
               '편집기에 파이썬 코드를 써서 실제 로그·설정에 가까운 입력을 사전과 집합으로 처리합니다. 접근 로그를 사용자별 세션으로 나누고, 표기만 다른 설정 키 충돌을 찾고, '
               'DNS 질의를 차단·허용 규칙에 맞춰 판정하고, 결제 요청의 멱등 키로 재전송과 충돌을 가린 뒤, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 131, 46, '🔑',
               [{"title": "Python 문서: 매핑 형 dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"},
                {"title": "Python 문서: 집합 형 set", "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"}], 1183)
b.use_case = '로그 줄을 한 번만 훑으면서 "이 사용자·키·도메인에 대해 지금까지 본 것"을 사전에 두면, 세션 집계·설정 점검·차단 판정·중복 요청 처리를 큰 데이터에서도 바로 할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(SESS, '접근 로그를 사용자별 세션으로 나누기',
    '`session_split.py` 의 입력 첫 줄은 T(초), 다음 줄부터 시각순 접근 로그 `HH:MM:SS 사용자 동작 경로` 입니다(하루 안). 사용자마다 로그를 세션으로 나눕니다.\n\n'
    '- 사용자의 첫 줄은 새 세션을 시작합니다.\n'
    '- 같은 사용자의 직전 줄과 간격이 **T 초를 넘으면**(T 초 정확히는 같은 세션) 새 세션입니다.\n'
    '- 직전 줄의 동작이 `logout` 이면 간격과 상관없이 새 세션입니다(`logout` 줄 자체는 그 앞 세션에 속합니다).\n\n'
    '사용자 이름순으로 `사용자 세션수 가장긴세션초` 를 출력하세요. 세션 길이는 그 세션의 마지막 줄 시각 - 첫 줄 시각입니다. 로그 줄이 없으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `kim 2 3300`, `lee 2 3000`, `park 1 0` 입니다(kim 의 09:25→09:55 는 정확히 1800초라 이어지고 10:30 은 35분 뒤라 새 세션, lee 는 logout 다음 줄이 새 세션).',
    '사용자 이름을 키로 `[세션 시작, 마지막 시각, 마지막이 logout 인지, 세션 수, 가장 긴 길이]` 를 사전에 두고, 줄마다 그 사용자의 값만 고치세요. '
    '줄마다 앞쪽 로그를 거슬러 올라가 같은 사용자의 직전 줄을 찾으면 20만 줄 × 수만 줄입니다. 시각은 `시*3600 + 분*60 + 초` 로 바꿔 빼세요.',
    "cat > /root/algo/session_split.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nstate = {}\nif lines[0].strip():\n    T = int(lines[0])\n"
    "    for x in lines[1:]:\n        if not x.strip():\n            continue\n        hms, user, act = x.split()[:3]\n        h, m, s = hms.split(':')\n        t = int(h) * 3600 + int(m) * 60 + int(s)\n"
    "        st = state.get(user)\n        if st is None:\n            st = state[user] = {'start': t, 'last': t, 'out': False, 'n': 1, 'best': 0}\n"
    "        elif st['out'] or t - st['last'] > T:\n            st['start'] = t\n            st['n'] += 1\n"
    "        st['last'] = t\n        st['out'] = act == 'logout'\n        st['best'] = max(st['best'], t - st['start'])\n"
    "for user in sorted(state):\n    st = state[user]\n    print(user, st['n'], st['best'])\nEOF\n"
    "python3 /root/algo/session_split.py < /root/algo/session_split_example.txt\n\n"
    "# 줄마다 사전 조회 한 번 O(1), 전체 O(N) + 출력 정렬. 사용자별 '마지막 본 시각' 만 있으면 앞 로그를 다시 볼 필요가 없다\n"
    "# 웹 분석 도구의 세션(30분 비활동이면 끊김)이 이 방식이다. 경계(정확히 T, logout 다음 줄)를 명세에 적어 두지 않으면 집계가 도구마다 달라진다")

lab(KEYC, '표기만 다른 설정 키 충돌 찾기',
    '`key_collision.py` 의 입력은 여러 설정 파일을 이어 붙인 `키=값` 줄들입니다. 빈 줄, `#` 으로 시작하는 줄, `=` 가 없는 줄은 건너뜁니다. 줄은 **첫 번째 `=`** 에서 나누고 키와 값의 앞뒤 공백을 지웁니다.\n\n'
    '- 키를 소문자로 바꾸고 `-` 와 `.` 를 `_` 로 바꾼 것을 **정규화 키**라 합니다(`server.port`, `SERVER_PORT`, `server-port` 는 모두 `server_port`).\n'
    '- 정규화 키가 같은데 **원래 표기가 두 가지 이상**이면 충돌입니다. 같은 표기가 여러 번 나온 것만으로는 충돌이 아닙니다.\n\n'
    '충돌마다 정규화 키 순으로 `정규화키: 표기1, 표기2 상태` 를 출력하세요. 표기는 처음 나온 순, 상태는 그 정규화 키로 나온 값(모든 줄)이 전부 같으면 `SAME`, 하나라도 다르면 `DIFF` 입니다. 충돌이 없으면 `no collision` 입니다.\n\n'
    '예시 입력의 답은 `db_url: db.url, DB_URL DIFF`, `log_level: log-level, LOG_LEVEL, log.level DIFF`, `server_port: server.port, SERVER_PORT SAME` 입니다(cache.ttl 은 한 번뿐이라 빠짐).',
    '정규화 키를 사전의 키로 두고, 값으로 "표기 → True" 사전(넣은 순서가 유지되는 중복 없는 목록)과 값들의 집합을 모으세요. 키마다 지금까지 본 정규화 키 목록을 처음부터 비교하면 15만 줄에서 끝나지 않습니다. '
    '값에 `=` 가 들어 있을 수 있으니 `split("=", 1)` 입니다.',
    "cat > /root/algo/key_collision.py <<'EOF'\nimport sys\n\nspell, vals = {}, {}\nfor x in sys.stdin.read().split('\\n'):\n    x = x.strip()\n"
    "    if not x or x.startswith('#') or '=' not in x:\n        continue\n    k, v = x.split('=', 1)\n    k, v = k.strip(), v.strip()\n"
    "    n = k.lower().replace('-', '_').replace('.', '_')\n    spell.setdefault(n, {})[k] = True\n    vals.setdefault(n, set()).add(v)\n"
    "found = False\nfor n in sorted(spell):\n    if len(spell[n]) > 1:\n        found = True\n        state = 'SAME' if len(vals[n]) == 1 else 'DIFF'\n        print(f\"{n}: {', '.join(spell[n])} {state}\")\n"
    "if not found:\n    print('no collision')\nEOF\n"
    "python3 /root/algo/key_collision.py < /root/algo/key_collision_example.txt\n\n"
    "# 비교 규칙(대소문자·구분자 무시)을 '정규화 함수' 로 바꿔 키로 쓰면, 쌍마다 비교하지 않고 사전 한 번으로 같은 것끼리 모인다\n"
    "# Spring 의 relaxed binding, 환경 변수 SERVER_PORT 가 server.port 를 덮는 것처럼 실제로 여러 표기가 한 설정이 되는 곳에서 생기는 사고를 미리 잡는다")

lab(DNSB, 'DNS 질의를 차단·허용 규칙으로 판정하기',
    '`dns_block.py` 의 입력은 `--- rules` 아래 규칙 `block 도메인` / `allow 도메인`, `--- requests` 아래 DNS 질의 로그 `시각 클라이언트 도메인` 입니다. 도메인은 대소문자를 무시하고 끝의 `.` 를 지워 비교합니다.\n\n'
    '- 규칙 D 는 도메인이 D 와 같거나 `.D` 로 끝나면 맞습니다(`tracker.net` 은 `x.tracker.net` 에 맞고 `badtracker.net` 에는 안 맞음).\n'
    '- 맞는 규칙이 여럿이면 **가장 긴(가장 구체적인)** 규칙 하나가 판정합니다. 같은 도메인에 `block` 과 `allow` 가 둘 다 있으면 `allow` 입니다.\n'
    '- 맞는 규칙이 없으면 `none` 입니다.\n\n'
    '출력의 도메인은 정리한 모양(소문자, 끝 점 없음)입니다. '
    '판정한 규칙마다 `종류 도메인 질의수` 를 질의수가 많은 순(같으면 종류, 도메인의 문자열순)으로, 마지막 줄에 `none 질의수` 를 출력하세요. 한 번도 쓰이지 않은 규칙은 쓰지 않습니다.\n\n'
    '예시 입력의 답은 `block ads.example.com 2`, `allow cdn.tracker.net 1`, `block example.org 1`, `block tracker.net 1`, `none 2` 입니다(example.com 과 badtracker.net 은 맞는 규칙이 없음).',
    '규칙을 `도메인 → 종류` 사전에 넣고, 질의마다 `.` 로 나눈 뒤 **앞 조각부터 하나씩 떼며** 남은 뒤쪽(`a.b.c` → `a.b.c`, `b.c`, `c`)을 사전에서 찾으세요. 처음 찾은 것이 가장 긴 규칙입니다. '
    '질의마다 모든 규칙에 `endswith` 를 해 보면 15만 질의 × 약 3.6만 규칙이고, `.` 경계 없이 `endswith` 만 쓰면 `badtracker.net` 이 걸립니다.',
    "cat > /root/algo/dns_block.py <<'EOF'\nimport sys\n\ndef clean(h):\n    return h.strip().lower().rstrip('.')\n\n"
    "rules, count, none, part = {}, {}, 0, None\nfor x in sys.stdin.read().split('\\n'):\n    if x.strip() == '--- rules':\n        part = 'rules'\n        continue\n"
    "    if x.strip() == '--- requests':\n        part = 'req'\n        continue\n    if not x.strip() or part is None:\n        continue\n"
    "    if part == 'rules':\n        kind, d = x.split()\n        d = clean(d)\n        if kind == 'allow' or d not in rules:\n            rules[d] = kind\n        continue\n"
    "    labels = clean(x.split()[-1]).split('.')\n    for i in range(len(labels)):\n        d = '.'.join(labels[i:])\n        if d in rules:\n"
    "            count[(rules[d], d)] = count.get((rules[d], d), 0) + 1\n            break\n    else:\n        none += 1\n"
    "for (kind, d), n in sorted(count.items(), key=lambda t: (-t[1], t[0])):\n    print(kind, d, n)\nprint('none', none)\nEOF\n"
    "python3 /root/algo/dns_block.py < /root/algo/dns_block_example.txt\n\n"
    "# 질의마다 조각 수(보통 5개 안쪽)만큼 사전 조회 → O(질의 × 조각). 규칙 수가 늘어도 질의당 비용이 그대로다\n"
    "# 광고 차단 DNS(Pi-hole 등)·프록시의 도메인 목록이 이렇게 뒤쪽부터 찾는다. 접두사 목록(경로·IP 대역)도 앞에서부터 잘라 같은 방식으로 찾을 수 있다")

lab(IDEM, '결제 요청의 멱등 키로 재전송과 충돌 가리기',
    '`idempotency.py` 의 입력 첫 줄은 보관 시간 TTL(초), 다음 줄부터 시각순 요청 `시각초 메서드 경로 멱등키 본문해시` 입니다. 키마다 **처리한 요청**(시각·경로·본문)을 기억합니다.\n\n'
    '- 처음 보는 키이거나, 기억한 요청의 시각에서 **TTL 초 이상** 지났으면 `NEW` 입니다. 이 요청을 새로 기억합니다.\n'
    '- 아니면 경로와 본문이 기억한 것과 모두 같을 때 `REPLAY`(이전 응답을 돌려줌), 하나라도 다르면 `CONFLICT` 입니다. 둘 다 기억한 것을 바꾸지 않습니다.\n\n'
    '`NEW 수`, `REPLAY 수`, `CONFLICT 수` 세 줄을 쓰고, 이어서 `CONFLICT` 가 난 요청을 입력 순서대로 `시각 멱등키` 로 출력하세요.\n\n'
    '예시 입력의 답은 `NEW 4`, `REPLAY 2`, `CONFLICT 2`, `130 pay-21d0`, `200 pay-7f3a` 입니다(200 은 경로가 달라 충돌, 700 은 100 에서 정확히 600초라 새로 처리).',
    '멱등 키를 키로 `(처리 시각, 경로, 본문)` 을 사전에 두면 요청마다 조회 한 번으로 판정됩니다. 기억을 바꾸는 것은 `NEW` 일 때뿐이고, TTL 은 마지막 재전송이 아니라 **처리한 시각**부터 셉니다. '
    '요청마다 앞쪽 요청을 거슬러 올라가 같은 키를 찾으면 20만 건에서 시간이 모자랍니다.',
    "cat > /root/algo/idempotency.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nnew = replay = conflict = 0\nbad = []\nif lines[0].strip():\n    ttl = int(lines[0])\n    seen = {}\n"
    "    for x in lines[1:]:\n        if not x.strip():\n            continue\n        t, method, path, key, body = x.split()[:5]\n        t = int(t)\n        s = seen.get(key)\n"
    "        if s is None or t - s[0] >= ttl:\n            seen[key] = (t, path, body)\n            new += 1\n"
    "        elif s[1] == path and s[2] == body:\n            replay += 1\n        else:\n            conflict += 1\n            bad.append(f'{t} {key}')\n"
    "print('NEW', new)\nprint('REPLAY', replay)\nprint('CONFLICT', conflict)\nfor x in bad:\n    print(x)\nEOF\n"
    "python3 /root/algo/idempotency.py < /root/algo/idempotency_example.txt\n\n"
    "# 키마다 조회 한 번 O(1). 네트워크가 끊겨 클라이언트가 같은 결제를 다시 보내도 두 번 청구되지 않게 하는 방식이다\n"
    "# 실제 서버는 이 사전을 Redis 같은 곳에 두고 키에 만료 시간을 건다(만료된 키는 지워져 메모리가 무한히 늘지 않는다)")

if __name__ == '__main__':
    preview(b)
