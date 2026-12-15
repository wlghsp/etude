import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1182: 알고리즘 단원 130(복잡도 감각) 코드 실습 3 — 1150(퀴즈)·1151(느린 스크립트 고치기)·1170(처음부터 빠르게 쓰기) 뒤. 코드 실습만 4개(1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 실습 세트 '3': 입력이 실제 로그·규칙·직렬화 형식에 가깝고, 규칙 2~3개(레벨 거르기·공백·동점 / 와일드카드·상태 계열·겹치는 규칙 /
#   자정 넘김·같은 시각·동점 시작 / 길이 앞붙임·깨진 기록)를 함께 지켜야 한다.
# 겹침: 1151(중복 제거·한 방향 대조·IP 세기·대기열·백분위 고치기), 1170(두 번 나온 ID·정렬된 명단 병합·1차원 구간 합·한 대 뺀 합),
#   1174(캐시 재귀·경로 앞부분 이진 탐색·2차원 누적 합)와 다른 기법을 쓴다:
#   - log_templates: 줄마다 정규화한 열쇠를 한 번 만들어 세기. 알려진 유형 목록과 하나씩 비교하는 O(N × 유형 수)를 피한다
#     (1166 topk_frequent 는 이미 같은 메시지를 세는 Top-K, 여기는 숫자가 든 토큰을 지워 유형을 만드는 것과 비교 비용이 핵심, 출력은 전부).
#   - alert_rules: 와일드카드 규칙 M 개를 줄마다 다 대 보지 않고, 줄(또는 서로 다른 (서비스,상태) 쌍)마다 맞을 수 있는 6가지 열쇠만 세어 규칙은 찾기만 한다.
#   - cron_gaps: 정렬 한 번으로 "가장 가까운 두 작업"(1차원에서는 이웃끼리만 보면 됨)과 "가장 긴 빈 시간" 두 질문에 답한다.
#     (1159 close_pairs 는 차이 D 이하 쌍 세기(투 포인터), 1178 night_peak 는 고정 길이 창. 여기는 최소 간격과 쌍 수·최대 빈 구간)
#   - kv_stream: 길이가 앞에 붙은 기록을 위치(인덱스)로 읽기. 남은 문자열을 매번 잘라 새로 만드는 O(N²) 복사를 피한다(새 소재).
# 큰 입력 실측(2026-12-15, etude-linux 이미지 python 3.10, --cpus=1, 한도 3초)은 각 Lab 주석. 다른 에이전트와 함께 돌아 부하가 높아서 바른 풀이는 user 시간으로 적었다.

# 실측: 바른 풀이 큰 입력 0.36초(낱말마다 any(isdigit) 로 바꾸는 풀이 0.38초), 알려진 유형 리스트에서 하나씩 찾는 풀이는 timeout 30(12만 줄·유형 약 3.8만 개)
TPL = Lab('log_templates', r'''
import random, re
DIG = re.compile(r'\S*[0-9]\S*')
def solve(inp):
    cnt = {}
    for line in inp.split('\n'):
        t = line.split(None, 2)
        if len(t) < 2 or t[1] not in ('ERROR', 'WARN'): continue
        key = t[1] + (' ' + DIG.sub('#', ' '.join(t[2].split())) if len(t) == 3 else '')
        cnt[key] = cnt.get(key, 0) + 1
    if not cnt: return 'none'
    return '\n'.join(f'{n} {k}' for k, n in sorted(cnt.items(), key=lambda kv: -kv[1]))
WORDS = ('disk full timeout connect refused retry upstream cache miss quota exceeded write read failed open socket closed lock wait '
         'slow query user token expired invalid cert reload config pool exhausted queue backlog node unreachable replica lag mount '
         'stale handle oom kill worker restart to from on at for job shard').split()
def num(r):
    k = r.randrange(7)
    if k == 0: return str(r.randint(0, 99999))
    if k == 1: return f'user{r.randint(1, 999)}'
    if k == 2: return f'10.0.{r.randint(0, 255)}.{r.randint(1, 254)}'
    if k == 3: return f'/dev/sd{r.choice("abc")}{r.randint(1, 9)}'
    if k == 4: return f'{r.randint(1, 5000)}ms'
    if k == 5: return f'0x{r.getrandbits(16):04x}'
    return f'id={r.randint(1, 10 ** 6)}'
def templates(r, t):
    out = set()
    while len(out) < t:
        w = r.sample(WORDS, r.randint(2, 5))
        for _ in range(r.randint(1, 2)):
            w.insert(r.randint(0, len(w)), '#')
        out.add(tuple(w))
    return sorted(out)
def gen(r, n, t, gap=' '):
    tp = templates(r, t)
    r.shuffle(tp)
    idx = r.choices(range(t), [r.randint(1, 4) for _ in range(t)], k=n)
    lines = []
    for i in idx:
        lv = r.choice(('ERROR', 'WARN')) if r.random() < 0.7 else r.choice(('INFO', 'DEBUG'))
        msg = gap.join(num(r) if w == '#' else w for w in tp[i])
        s = r.randrange(86400)
        lines.append(f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d} {lv} {msg}\n')
    return ''.join(lines)
def cases():
    r = random.Random(11821)
    cs = ['', '10:00:00 INFO started\n10:00:01 DEBUG ok\n', '10:00:00 ERROR\n', '10:00:00 ERROR disk full\n',
          '10:00:00 ERROR disk full\n10:00:01 WARN disk full\n10:00:02 WARN disk full\n',
          '1 ERROR a b\n2 ERROR c\n3 ERROR c\n4 ERROR a b\n5 ERROR d\n',
          '1 WARN  slow   query  12ms\n2 WARN slow query 7ms\n',
          '1 ERROR mount v2 on sda1 failed\n2 ERROR mount v3 on sdb9 failed\n3 ERROR mount vx on sda failed\n',
          '1 error disk full\n2 ERRORS disk full\n3 Warn x\n4 ERROR x\n',
          '\n\n1 ERROR x9 y\n\n2 ERROR 7z y\n']
    cs += [gen(r, 40, 6), gen(r, 3000, 400, '  ')]
    return cs
def big():
    return gen(random.Random(11822), 120000, 25000)
''', '09:00:01 ERROR disk /dev/sda1 usage 91%\n09:00:02 INFO user42 login ok\n09:00:05 WARN slow query 1520ms on db3\n'
     '09:00:07 ERROR disk /dev/sdb2 usage 97%\n09:00:09 WARN slow query 880ms on db1\n09:00:11 ERROR connect to 10.0.3.7 refused\n'
     '09:00:12 WARN slow   query 2048ms on db3\n09:00:15 ERROR disk /dev/sda1 usage 93%\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.30초, 줄마다 규칙을 다 대 보는 풀이는 timeout 30, 서로 다른 (서비스,상태) 쌍마다 규칙을 다 대 보는 풀이도 timeout 30
#   (20만 줄·규칙 6000 개·서로 다른 쌍 약 4만 개)
ALR = Lab('alert_rules', r'''
import random
from collections import Counter
def parse(inp):
    rules, log, cur = [], [], None
    for x in inp.split('\n'):
        x = x.strip()
        if x == '--- rules': cur = rules; continue
        if x == '--- log': cur = log; continue
        if not x or cur is None: continue
        f = x.split()
        cur.append(tuple(f) if cur is rules else (f[1], f[2]))
    return rules, log
def solve(inp):
    rules, log = parse(inp)
    agg = Counter()
    for (s, st), k in Counter(log).items():
        for a in (s, '*'):
            for b in (st, st[0] + 'xx', '*'):
                agg[a, b] += k
    return '\n'.join(f'{n} {agg[s, st]}' for n, s, st in rules)
CODES = ['200', '201', '204', '301', '302', '400', '401', '403', '404', '429', '500', '502', '503', '504']
def gen(r, m, n, nsvc):
    svcs = [f'svc-{r.getrandbits(24):06x}' for _ in range(nsvc)]
    rules = []
    for i in range(m):
        s = '*' if r.random() < 0.25 else (r.choice(svcs) if r.random() < 0.9 else 'gone-' + str(i))
        p = r.random()
        st = r.choice(CODES) if p < 0.5 else (r.choice('12345') + 'xx' if p < 0.85 else '*')
        rules.append(f'rule-{i:05d} {s} {st}\n')
    log = []
    for _ in range(n):
        s = r.randrange(86400)
        log.append(f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d} {r.choice(svcs)} {r.choice(CODES)}\n')
    return '--- rules\n' + ''.join(rules) + '--- log\n' + ''.join(log)
def cases():
    r = random.Random(11823)
    cs = ['', '--- rules\nall * *\n--- log\n', '--- rules\n--- log\n1 api 200\n', '--- rules\nall * *\n--- log\n1 api 200\n2 db 500\n',
          '--- rules\na api 5xx\nb api 5xx\nc api 503\nd api 500\n--- log\n1 api 503\n2 api 503\n3 api 404\n4 web 503\n',
          '--- rules\nx * 4xx\ny * 404\nz web *\nw web 404\nv db 2xx\n--- log\n1 web 404\n2 web 401\n3 api 404\n4 web 200\n',
          '--- rules\nr1 api 2xx\nr2 api 200\n--- log\n1 api 201\n2 api 204\n3 api 200\n']
    cs += [gen(r, 15, 40, 4), gen(r, 300, 3000, 50)]
    return cs
def big():
    return gen(random.Random(11824), 6000, 200000, 3000)
''', '--- rules\napi-5xx api 5xx\nany-503 * 503\npay-all payment *\nauth-401 auth 401\nall * *\nsearch-4xx search 4xx\n'
     '--- log\n10:00:01 api 503\n10:00:02 payment 200\n10:00:02 api 502\n10:00:03 auth 401\n10:00:04 payment 503\n10:00:05 api 200\n10:00:06 auth 401\n',
    big_limit=3)

# 실측: 바른 풀이 큰 입력 0.05초, 모든 두 작업 쌍을 비교하는 풀이는 timeout 30(서로 다른 시각 2만 개, 답 closest 1 4680 / quiet 33초)
CRON = Lab('cron_gaps', r'''
import random
from collections import Counter
DAY = 86400
def hms(t):
    return f'{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}'
def solve(inp):
    ts = []
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 2:
            h, m, s = map(int, f[1].split(':'))
            ts.append(h * 3600 + m * 60 + s)
    n = len(ts)
    if n < 2: return 'none'
    ts.sort()
    gaps = [ts[i + 1] - ts[i] for i in range(n - 1)] + [ts[0] + DAY - ts[-1]]
    if n == 2:
        close, pairs = min(gaps), 1
    elif 0 in gaps:
        close, pairs = 0, sum(c * (c - 1) // 2 for c in Counter(ts).values())
    else:
        close = min(gaps); pairs = gaps.count(close)
    bi = 0
    for i in range(n):
        if gaps[i] > gaps[bi]: bi = i
    return f'closest {close} {pairs}\nquiet {hms(ts[bi])} {gaps[bi]}'
def gen(r, n, span=DAY, dup=False):
    pool = range(span)
    ts = [r.randrange(span) for _ in range(n)] if dup else r.sample(pool, n)
    return ''.join(f'job-{i:05d} {hms(t)}\n' for i, t in enumerate(ts))
def cases():
    r = random.Random(11825)
    cs = ['', 'only 03:00:00\n', 'a 00:00:00\nb 12:00:00\n', 'a 01:00:00\nb 23:00:00\n', 'a 05:00:00\nb 05:00:00\n',
          'a 05:00:00\nb 05:00:00\nc 05:00:00\nd 06:00:00\n', 'a 00:00:00\nb 08:00:00\nc 16:00:00\n',
          'a 23:59:59\nb 00:00:01\nc 12:00:00\n', 'a 10:00:00\nb 10:00:10\nc 10:00:20\nd 20:00:00\n',
          'x 07:00:00\n\ny 07:00:30\n\n']
    cs += [gen(r, 30, 3600), gen(r, 40, 600, True), gen(r, 3000, DAY)]
    return cs
def big():
    return gen(random.Random(11826), 20000, DAY)
''', 'backup 02:00:00\nrotate 02:20:00\nreport 06:30:00\nsync 23:58:00\ncleanup 00:05:00\nindex 06:40:00\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.25초, 남은 문자열을 split(':', 1)·슬라이스로 매번 새로 만드는 풀이는 timeout 30(20만 기록·약 4MB)
KV = Lab('kv_stream', r'''
import random
def solve(inp):
    s = inp.rstrip('\n')
    seen, out, i = {}, [], 0
    while i < len(s):
        j = s.find(':', i)
        c = j + 1 + int(s[i:j]) if j > i and s[i:j].isdigit() else -1
        if c < 0 or c >= len(s) or s[c] != ',' or '=' not in s[j + 1:c]:
            out.append(f'broken at {i}'); break
        k, _, v = s[j + 1:c].partition('=')
        n = seen[k][0] + 1 if k in seen else 1
        seen[k] = (n, v)
        i = c + 1
    return '\n'.join([f'{k} {n} {v}' for k, (n, v) in seen.items()] + out)
def rec(c):
    return f'{len(c)}:{c},'
def val(r):
    k = r.randrange(5)
    if k == 0: return f'http://10.0.{r.randint(0, 255)}.{r.randint(1, 254)}:{r.randint(1000, 9999)}/'
    if k == 1: return ','.join(r.choice(['a', 'b', 'c', 'eu', 'us']) for _ in range(r.randint(1, 3)))
    if k == 2: return f'x={r.randint(0, 99)}'
    if k == 3: return str(r.randint(0, 10 ** 6))
    return ''
def gen(r, n, nkeys, broken):
    keys = [f'k{r.getrandbits(20):05x}' for _ in range(nkeys)]
    s = ''.join(rec(r.choice(keys) + '=' + val(r)) for _ in range(n))
    if broken:
        t = r.choice(keys) + '=' + val(r) + 'zz'
        s += f'{len(t) - 1}:{t},' + rec('late=1')
    return s + '\n'
def cases():
    r = random.Random(11827)
    cs = ['', '5:a=1,b,\n', '3:a=1,3:a=2,3:b=,\n', '4:a=1,', '3:a=1', '3:a=1,x:b=2,', '3:a=1,3:abc,', '3:a=1,:b=2,',
          '12:url=http://h,3:a=,', '13:url=http://h:,7:mode=a=b,9:list=a,b,c,4:mode,', '0:,', '03:a=1,03:a=2,',
          '+3:a=1,', '3:a=1,+3:b=2,', '3:a=1, 3:b=2,', '3:a=1,3_:b=2,']
    cs += [gen(r, 20, 4, False), gen(r, 20, 4, True), gen(r, 3000, 60, True)]
    return cs
def big():
    return gen(random.Random(11828), 200000, 800, True)
''', '10:user=alice,19:url=http://a:8080/x,8:user=bob,8:mode=a=b,18:url=http://b:9090/,10:user=carol,7:mode=on,11:region=ap,\n', big_limit=3)

b = SetBuilder(1182, '복잡도 감각 실습 3: 로그 유형 세기, 와일드카드 경보 규칙, 정렬 한 번으로 두 질문, 길이가 붙은 기록 읽기',
               '편집기에 파이썬 코드를 써서, 같은 비교·복사를 되풀이하지 않는 프로그램을 씁니다. 숫자를 지워 로그 메시지 유형을 세고, 와일드카드가 섞인 경보 규칙마다 맞은 줄 수를 세고, '
               '하루짜리 작업 시각을 한 번 정렬해 가장 가까운 두 작업과 가장 긴 빈 시간을 구하고, 길이가 앞에 붙은 기록을 위치로 읽어 가며 키를 모읍니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 26, '🧮',
               [{"title": "Python 문서: re — 정규 표현식", "url": "https://docs.python.org/3/library/re.html"},
                {"title": "Python 문서: str.find", "url": "https://docs.python.org/3/library/stdtypes.html#str.find"}], 1182)
b.use_case = '로그·규칙·직렬화 데이터가 수십만 줄이 되어도, 목록을 하나씩 대 보거나 문자열을 매번 새로 만드는 숨은 비용 없이 몇 초 안에 답을 낼 수 있어요.'



def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(TPL, '숫자를 지워 로그 메시지 유형 세기',
    '`log_templates.py` 의 입력은 줄마다 `시각 레벨 메시지` 인 로그입니다. 장애 회고용으로 **메시지 유형**마다 몇 번 나왔는지 세려고 합니다.\n\n'
    '- 레벨이 정확히 `ERROR` 나 `WARN` 인 줄만 셉니다(그 밖의 레벨, 필드가 둘보다 적은 줄은 무시).\n'
    '- 유형은 `레벨` 뒤에 메시지의 낱말(공백으로 나눈 덩어리)을 **공백 하나로** 이어 붙인 것인데, 숫자(0~9)가 하나라도 든 낱말은 `#` 으로 바꿉니다. 메시지가 없으면 유형은 레벨 하나입니다.\n'
    '- 레벨이 다르면 메시지가 같아도 다른 유형입니다.\n\n'
    '유형마다 `횟수 유형` 을 **횟수가 많은 순**으로, 횟수가 같으면 **먼저 나온 유형부터** 한 줄씩 출력하세요. 셀 줄이 없으면 `none` 을 출력합니다.\n\n'
    '예시 입력의 답은 `3 ERROR disk # usage #`, `3 WARN slow query # on #`, `1 ERROR connect to # refused` 입니다(INFO 줄은 빠지고, 두 칸 띄운 줄도 같은 유형이며, 3번씩인 두 유형은 ERROR disk 가 먼저 나왔습니다).',
    '줄마다 유형 문자열을 **한 번** 만들어 그것을 그대로 열쇠로 써서 세세요. 숫자가 든 낱말은 정규식 `\\S*[0-9]\\S*` 하나로 한꺼번에 바꿀 수 있습니다. '
    '지금까지 본 유형을 리스트에 모아 두고 줄마다 앞에서부터 같은 것을 찾으면 12만 줄 × 유형 수만 개 비교입니다. 파이썬의 정렬은 안정 정렬이라, 처음 넣은 순서를 지키는 딕셔너리를 횟수로만 정렬하면 동점은 먼저 나온 순서로 남습니다.',
    "cat > /root/algo/log_templates.py <<'EOF'\nimport sys, re\n\nnum_word = re.compile(r'\\S*[0-9]\\S*')\ncount = {}\n"
    "for line in sys.stdin:\n    f = line.split(None, 2)\n    if len(f) < 2 or f[1] not in ('ERROR', 'WARN'):\n        continue\n"
    "    msg = ' '.join(f[2].split()) if len(f) == 3 else ''\n    key = (f[1] + ' ' + num_word.sub('#', msg)).rstrip()\n    count[key] = count.get(key, 0) + 1\n\n"
    "if not count:\n    print('none')\nfor key, n in sorted(count.items(), key=lambda kv: -kv[1]):\n    print(n, key)\nEOF\n"
    "python3 /root/algo/log_templates.py < /root/algo/log_templates_example.txt\n\n"
    "# 줄마다 유형 문자열을 한 번 만들고 딕셔너리로 세므로 O(전체 글자 수). 유형 리스트에서 찾으면 O(줄 수 × 유형 수)\n"
    "# 정규식은 반복 밖에서 한 번 compile 해 둔다(re 모듈이 캐시도 하지만 캐시 조회도 줄마다의 비용이다)\n"
    "# sorted 는 안정 정렬이라 횟수가 같은 유형은 딕셔너리에 처음 들어간 순서 그대로 남는다")

lab(ALR, '와일드카드가 섞인 경보 규칙마다 맞은 줄 수',
    '`alert_rules.py` 의 입력은 `--- rules` 줄 아래 경보 규칙, `--- log` 줄 아래 접근 로그입니다. 규칙 줄은 `이름 서비스 상태`, 로그 줄은 `시각 서비스 상태코드`(세 자리 수) 입니다.\n\n'
    '- 규칙의 서비스는 이름 하나이거나 `*`(모든 서비스)입니다.\n'
    '- 규칙의 상태는 `503` 같은 코드 하나, `5xx` 같은 계열(첫 자리가 같은 코드 전부), `*`(모든 코드) 중 하나입니다.\n'
    '- 한 로그 줄이 여러 규칙에 맞을 수 있고, 모양이 같은 규칙이 이름만 달리 여럿 있어도 각각 셉니다.\n\n'
    '규칙마다 **입력 순서대로** `이름 맞은줄수` 를 출력하세요. 규칙이 없으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `api-5xx 2`, `any-503 2`, `pay-all 2`, `auth-401 2`, `all 7`, `search-4xx 0` 입니다(api-5xx 는 api 503·502, any-503 은 api 503·payment 503).',
    '로그 한 줄이 맞을 수 있는 규칙 모양은 (서비스 또는 `*`) × (코드, 계열, `*`) 의 **6가지뿐**입니다. 로그를 훑으면서 이 6가지 열쇠의 횟수를 세어 두면, 규칙마다 열쇠 하나를 찾기만 하면 됩니다. '
    '줄마다 규칙을 전부 대 보면 20만 줄 × 6000 규칙이고, 서로 다른 (서비스, 코드) 쌍마다 규칙을 전부 대 봐도 수만 × 6000 입니다.',
    "cat > /root/algo/alert_rules.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nrules, pairs, part = [], Counter(), None\n"
    "for line in sys.stdin:\n    f = line.split()\n    if not f:\n        continue\n    if f[0] == '---':\n        part = f[1]\n    elif part == 'rules':\n        rules.append(f)\n"
    "    elif part == 'log':\n        pairs[f[1], f[2]] += 1\n\n"
    "keys = Counter()\nfor (svc, code), n in pairs.items():\n    for s in (svc, '*'):\n        for c in (code, code[0] + 'xx', '*'):\n            keys[s, c] += n\n\n"
    "for name, svc, st in rules:\n    print(name, keys[svc, st])\nEOF\n"
    "python3 /root/algo/alert_rules.py < /root/algo/alert_rules_example.txt\n\n"
    "# 같은 (서비스, 코드) 쌍을 먼저 묶고, 쌍마다 6가지 열쇠에 더한 뒤 규칙은 찾기만 한다: O(로그 줄 + 쌍 수 × 6 + 규칙 수)\n"
    "# 줄마다(또는 쌍마다) 규칙을 다 대 보면 O(줄 수 × 규칙 수). 규칙 모양이 몇 가지로 정해져 있으면 반대로 '맞을 수 있는 열쇠'를 만들어 찾는다\n"
    "# 반대 방향(규칙을 모양별 딕셔너리에 넣어 두고 줄마다 6번 찾기)도 같은 복잡도다")

lab(CRON, '하루 작업 시각에서 가장 가까운 두 작업과 가장 긴 빈 시간',
    '`cron_gaps.py` 의 입력은 줄마다 `작업이름 HH:MM:SS` 로, 매일 같은 시각에 도는 작업들입니다(빈 줄은 무시). 시각은 하루(86400초)를 도는 원 위에 있어서 23:59:59 다음은 00:00:00 입니다. 두 줄을 출력하세요.\n\n'
    '- `closest 간격 쌍수`: 두 작업의 간격은 시계 방향과 반대 방향 중 **짧은 쪽**(초)입니다. 가장 작은 간격과, 그 간격인 **작업 쌍의 수**를 씁니다. 같은 시각의 작업 k 개는 서로 간격 0 인 쌍 k×(k−1)/2 개입니다.\n'
    '- `quiet 시작 길이`: 어떤 작업 시각에서 시계 방향으로 다음 작업 시각까지 아무 작업도 없는 시간 중 **가장 긴 것**의 시작 시각(`HH:MM:SS`)과 길이(초)입니다. 자정을 넘어도 됩니다. 길이가 같으면 시작 시각이 **가장 이른** 것입니다. 모든 작업이 같은 시각이면 길이는 86400 입니다.\n\n'
    '작업이 두 개보다 적으면 `none` 한 줄만 출력합니다.\n\n'
    '예시 입력의 답은 `closest 420 1`, `quiet 06:40:00 62280` 입니다(sync 23:58:00 과 cleanup 00:05:00 이 자정을 넘어 7분 차이, index 06:40:00 부터 sync 까지 아무 작업도 없습니다).',
    '시각을 초로 바꿔 **한 번 정렬**하면, 가장 가까운 두 작업은 반드시 정렬된 순서에서 이웃입니다(사이에 다른 작업이 있으면 그쪽이 더 가깝습니다). 맨 끝과 맨 앞 사이의 간격(자정 넘김)도 이웃 간격으로 넣으세요. '
    '그러면 두 질문 모두 이웃 간격 목록 하나로 답할 수 있습니다. 같은 시각이 있으면 쌍 수는 시각별 개수로 세고, 작업이 두 개뿐이면 두 방향 간격이 같은 한 쌍입니다. 모든 쌍을 비교하면 2만 개에서 2억 쌍입니다.',
    "cat > /root/algo/cron_gaps.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nDAY = 86400\nts = []\nfor line in sys.stdin:\n    f = line.split()\n    if len(f) == 2:\n"
    "        h, m, s = map(int, f[1].split(':'))\n        ts.append(h * 3600 + m * 60 + s)\n\n"
    "if len(ts) < 2:\n    print('none')\n    sys.exit()\nts.sort()\nn = len(ts)\n"
    "gaps = [ts[i + 1] - ts[i] for i in range(n - 1)]\ngaps.append(ts[0] + DAY - ts[-1])\n\n"
    "if n == 2:\n    close, pairs = min(gaps), 1\nelif min(gaps) == 0:\n    close = 0\n    pairs = sum(k * (k - 1) // 2 for k in Counter(ts).values())\n"
    "else:\n    close = min(gaps)\n    pairs = gaps.count(close)\n\n"
    "best = max(gaps)\ni = gaps.index(best)\nt = ts[i]\nprint('closest', close, pairs)\nprint(f'quiet {t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d} {best}')\nEOF\n"
    "python3 /root/algo/cron_gaps.py < /root/algo/cron_gaps_example.txt\n\n"
    "# 정렬 O(N log N) 한 번 뒤 이웃 간격 N 개만 본다. 모든 쌍을 보면 O(N²)\n"
    "# 서로 다른 시각만 있고 작업이 셋 이상이면 가장 작은 이웃 간격은 하루의 1/3 이하라 반대 방향을 따질 필요가 없다. 둘뿐이면 같은 쌍을 양쪽에서 두 번 세지 않게 한 쌍으로 둔다\n"
    "# gaps.index 는 정렬된 순서에서 처음 나오는 최댓값, 곧 시작 시각이 가장 이른 빈 시간을 고른다")

lab(KV, '길이가 앞에 붙은 설정 기록 읽기',
    '`kv_stream.py` 의 입력은 한 줄로 이어진 기록들입니다. 기록 하나는 `길이:내용,` 꼴이고, 길이는 내용의 글자 수(10진수)입니다. 내용은 `키=값` 이며 키에는 `=` 가 없지만 값에는 `:`, `,`, `=` 가 들어갈 수 있습니다(공백은 없음). 그래서 쉼표나 콜론으로 나누면 안 되고 길이로 읽어야 합니다.\n\n'
    '- 키마다 `키 나온횟수 마지막값` 을 **키가 처음 나온 순서**로 한 줄씩 출력합니다(값이 비어 있으면 마지막값 자리는 비웁니다).\n'
    '- 기록이 깨졌으면(길이 자리가 숫자로만 된 한 덩어리가 아님, `:` 가 없음, 내용이 끝을 넘음, 내용 바로 뒤가 `,` 가 아님, 내용에 `=` 가 없음) 거기서 멈추고, 그때까지의 키 줄들 뒤에 `broken at 위치` 를 출력합니다. 위치는 깨진 기록이 시작하는 글자의 0부터 센 번호입니다.\n\n'
    '예시 입력의 답은 `user 3 carol`, `url 2 http://b:9090/`, `mode 2 on`, `broken at 105` 입니다(값 `http://a:8080/x` 와 `a=b` 에 콜론·등호가 있어도 길이로 읽으면 한 기록이고, 마지막 기록은 내용 `region=ap` 가 9글자인데 길이가 11이라 끝을 넘습니다).',
    '지금 읽는 **위치(번호)** 하나만 들고 앞으로 가세요. `find(\':\', 위치)` 로 콜론을 찾고, 길이만큼 떨어진 곳이 쉼표인지 보고, 다음 위치로 건너뜁니다. '
    '남은 문자열을 `split(\':\', 1)` 이나 슬라이스로 매번 새로 만들면, 기록 하나를 읽을 때마다 남은 수 MB 를 통째로 복사해서 20만 기록이면 복사량이 수천억 글자가 됩니다.',
    "cat > /root/algo/kv_stream.py <<'EOF'\nimport sys\n\ns = sys.stdin.read().rstrip('\\n')\nseen = {}\nbroken = None\npos = 0\n"
    "while pos < len(s):\n    colon = s.find(':', pos)\n    head = s[pos:colon] if colon > pos else ''\n    if not head.isdigit():\n        broken = pos\n        break\n"
    "    end = colon + 1 + int(head)\n    body = s[colon + 1:end]\n    if end >= len(s) or s[end] != ',' or '=' not in body:\n        broken = pos\n        break\n"
    "    key, _, value = body.partition('=')\n    count = seen[key][0] + 1 if key in seen else 1\n    seen[key] = (count, value)\n    pos = end + 1\n\n"
    "for key, (count, value) in seen.items():\n    print(key, count, value)\nif broken is not None:\n    print('broken at', broken)\nEOF\n"
    "python3 /root/algo/kv_stream.py < /root/algo/kv_stream_example.txt\n\n"
    "# 위치만 옮기고 문자열은 기록 내용만큼만 잘라 내므로 O(전체 길이). 남은 문자열을 매번 새로 만들면 O(전체 길이 × 기록 수)\n"
    "# 파이썬 문자열은 바꿀 수 없어서 s = s[k:] 는 '앞을 버리기' 가 아니라 '뒤를 통째로 복사하기' 다\n"
    "# 같은 이유로 바이트 스트림을 읽는 실제 코드는 memoryview 나 오프셋을 쓴다")

if __name__ == '__main__':
    preview(b)
