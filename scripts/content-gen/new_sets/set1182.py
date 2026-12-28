import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1182: 알고리즘 단원 130(복잡도 감각) 코드 실습 3 — 1150(퀴즈)·1151(느린 스크립트 고치기)·1170(처음부터 빠르게 쓰기) 뒤. 코드 실습만 4개(1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 메서드 하나만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1182, '복잡도 감각 실습 3: 로그 유형 세기, 와일드카드 경보 규칙, 정렬 한 번으로 두 질문, 길이가 붙은 기록 읽기',
               '파이썬 함수를 써서, 같은 비교·복사를 되풀이하지 않는 함수를 씁니다. 숫자를 지워 로그 메시지 유형을 세고, 와일드카드가 섞인 경보 규칙마다 맞은 줄 수를 세고, '
               '하루짜리 작업 시각을 한 번 정렬해 가장 가까운 두 작업과 가장 긴 빈 시간을 구하고, 길이가 앞에 붙은 기록을 위치로 읽어 가며 키를 모읍니다.',
               'linux', '알고리즘', 130, 26, '🧮',
               [{"title": "Python 문서: re — 정규 표현식", "url": "https://docs.python.org/3/library/re.html"},
                {"title": "Python 문서: str.find", "url": "https://docs.python.org/3/library/stdtypes.html#str.find"}], 1182)
b.use_case = '로그·규칙·직렬화 데이터가 수십만 줄이 되어도, 목록을 하나씩 대 보거나 문자열을 매번 새로 만드는 숨은 비용 없이 몇 초 안에 답을 낼 수 있어요.'


fn(b, 'log_templates', '숫자를 지워 로그 메시지 유형 세기', 'logs',
    r'''
로그 `logs` 의 한 줄은 `"시각 레벨 메시지"` 입니다. 모양이 같은 메시지끼리 묶어 몇 번 나왔는지 세려고 합니다.

- 레벨이 `ERROR` 나 `WARN` 인 줄만 셉니다.
- 메시지에서 숫자가 하나라도 든 낱말은 `#` 으로 바꿉니다. 낱말 사이의 공백이 여러 칸이면 한 칸으로 줄입니다.
- `"레벨 메시지"` 가 유형입니다. 메시지가 없으면 레벨만 적습니다.

유형마다 `[유형, 횟수]` 로 묶어 **횟수가 많은 순서**로 반환하세요. 횟수가 같으면 먼저 나온 유형이 앞입니다.
''', r'''
1 ≤ `logs` 의 길이 ≤ 120,000
레벨까지 없는 짧은 줄은 무시합니다
''',
    [(['09:00:01 ERROR disk /dev/sda1 usage 91%', '09:00:02 INFO user42 login ok', '09:00:05 WARN slow query 1520ms on db3', '09:00:07 ERROR disk /dev/sdb2 usage 97%', '09:00:11 ERROR connect refused'],),
     (['1 WARN a', '2 ERROR a', '3 WARN'],)],
    ['- `/dev/sda1`, `91%` 는 숫자가 들어 있어 `#` → `ERROR disk # usage #` 이 2번\n- INFO 는 세지 않음\n- `WARN slow query # on #` 이 1번, `ERROR connect refused` 가 1번. 횟수가 같으니 먼저 나온 WARN 이 앞',
     '`WARN a`, `ERROR a`, `WARN` 은 서로 다른 유형이고 모두 1번이라 나온 순서대로입니다.'],
    '줄마다 유형 문자열을 **한 번** 만들어 그것을 딕셔너리의 키로 써서 세세요. 지금까지 본 유형을 리스트에 모아 두고 줄마다 앞에서부터 같은 것을 찾으면 12만 줄 × 유형 수만 개 비교입니다. 정렬은 같은 값끼리 원래 순서를 지키므로, 횟수로만 정렬하면 먼저 나온 순서가 남습니다.',
    r'''
import re

def solution(logs):
    count = {}
    for line in logs:
        parts = line.split()
        if len(parts) < 2 or parts[1] not in ('ERROR', 'WARN'):
            continue
        words = ['#' if re.search('[0-9]', w) else w for w in parts[2:]]
        key = ' '.join([parts[1]] + words)
        count[key] = count.get(key, 0) + 1
    # 정렬은 횟수가 같으면 먼저 들어온 순서를 지킨다
    return sorted(([k, n] for k, n in count.items()), key=lambda x: -x[1])
''', r'''
줄마다 유형 문자열을 한 번 만들고 딕셔너리로 세므로 O(전체 글자 수). 유형 리스트에서 찾으면 O(줄 수 × 유형 수)
낱말이 아주 많으면 정규식을 반복 밖에서 re.compile 로 한 번 만들어 두면 조금 더 빠르다(re 모듈이 만든 것을 기억하지만 찾아보는 비용이 낱말마다 든다)
sorted 는 안정 정렬이라 횟수가 같은 유형은 딕셔너리에 처음 들어간 순서 그대로 남는다
''',
    gen=r'''
import random, re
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
''',
    read='([x for x in L if x.strip()],)', show='"\\n".join(f"{n} {k}" for k, n in r) or "none"',
    brute=r'''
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
''')

fn(b, 'alert_rules', '와일드카드가 섞인 경보 규칙마다 맞은 줄 수', 'rules, logs',
    r'''
경보 규칙 `rules` 에 `[서비스, 상태]`, 접근 로그 `logs` 에 `[서비스, 상태 코드]` 가 문자열로 들어 있습니다. 규칙마다 **맞는 로그가 몇 개**인지 세어 차례로 반환하세요.

- 규칙의 서비스는 이름이거나 `"*"`(모든 서비스)입니다.
- 규칙의 상태는 `"503"` 같은 코드, `"5xx"`(5로 시작하는 코드 모두), `"*"`(모든 코드) 중 하나입니다.

로그 하나가 여러 규칙에 맞을 수 있습니다.
''', r'''
0 ≤ `rules` 의 길이 ≤ 6,000
0 ≤ `logs` 의 길이 ≤ 200,000
''',
    [([['api', '5xx'], ['*', '503'], ['payment', '*'], ['auth', '401'], ['*', '*']], [['api', '503'], ['payment', '200'], ['api', '502'], ['payment', '503'], ['api', '200']]),
     ([['web', '4xx'], ['web', '4xx']], [['web', '404']])],
    ['- api 의 5xx: 503, 502 → 2\n- 모든 서비스의 503: api, payment → 2\n- payment 의 모든 코드: 200, 503 → 2\n- auth 의 401: 없음 → 0\n- 모두: 5',
     '같은 규칙이 두 번 있으면 각각 셉니다. 1, 1 입니다.'],
    '로그 하나가 맞을 수 있는 규칙 모양은 (서비스 또는 `*`) × (코드, 계열, `*`) 의 **6가지뿐**입니다. 로그를 훑으면서 이 6가지 키의 횟수를 세어 두면, 규칙마다 키 하나를 찾기만 하면 됩니다. 로그마다 규칙을 전부 대 보면 20만 × 6000 번입니다.',
    r'''
from collections import Counter

def solution(rules, logs):
    count = Counter((service, code) for service, code in logs)
    match = Counter()                   # (규칙의 서비스, 규칙의 상태) -> 맞는 로그 수
    for (service, code), n in count.items():
        for s in (service, '*'):
            for c in (code, code[0] + 'xx', '*'):
                match[s, c] += n
    return [match[service, status] for service, status in rules]
''', r'''
같은 (서비스, 코드) 쌍을 먼저 묶고, 쌍마다 6가지 열쇠에 더한 뒤 규칙은 찾기만 한다: O(로그 줄 + 쌍 수 × 6 + 규칙 수)
줄마다(또는 쌍마다) 규칙을 다 대 보면 O(줄 수 × 규칙 수). 규칙 모양이 몇 가지로 정해져 있으면 반대로 '맞을 수 있는 열쇠'를 만들어 찾는다
반대 방향(규칙을 모양별 딕셔너리에 넣어 두고 줄마다 6번 찾기)도 같은 복잡도다
''',
    gen=r'''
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
''',
    read='(lambda P: ([x.split()[1:] for x in P[0]], [x.split()[1:] for x in P[1]]))([[y for y in p.split("\\n")[1:] if y.strip()] for p in s.split("--- log")]) if "--- log" in s else None', show='"\\n".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y.split()[-1] for y in _s(x).split('\n') if y)
''')

fn(b, 'cron_gaps', '하루 작업 시각에서 가장 짧은 사이와 가장 긴 사이', 'times',
    r'''
매일 같은 시각에 도는 작업들의 시각이 `times` 에 `"HH:MM:SS"` 로 순서 없이 들어 있습니다. 하루는 원처럼 이어져 23:59:59 다음이 00:00:00 입니다.

시각순으로 이웃한 두 작업 사이의 시간 가운데 **가장 짧은 것과 가장 긴 것**을 초로 구해 `[가장 짧은 시간, 가장 긴 시간]` 으로 반환하세요. 마지막 작업에서 자정을 넘어 다음 날 첫 작업까지도 이웃입니다.
''', r'''
2 ≤ `times` 의 길이 ≤ 20,000
같은 시각의 작업이 있으면 가장 짧은 시간은 0 입니다
''',
    [(['02:00:00', '06:30:00', '23:58:00', '00:05:00', '06:40:00'],),
     (['12:00:00', '12:00:00'],)],
    ['시각순으로 놓으면 00:05, 02:00, 06:30, 06:40, 23:58 입니다. 사이 시간은 이렇습니다.\n\n- 00:05 → 02:00: 6900초\n- 02:00 → 06:30: 16200초\n- 06:30 → 06:40: 600초\n- 06:40 → 23:58: 62280초\n- 23:58 → 다음 날 00:05: 420초\n\n가장 짧은 것은 420, 가장 긴 것은 62280 입니다.',
     '둘 사이는 0초이고, 다시 다음 날 12시까지는 하루인 86400초입니다.'],
    '시각을 초로 바꿔 **한 번 정렬**하면 이웃한 것끼리 빼기만 하면 됩니다. 맨 끝과 다음 날 맨 앞 사이(자정 넘김)는 첫 시각에 86400 을 더해 뒤에 붙이면 똑같이 다룰 수 있습니다. 모든 쌍을 비교하면 2만 개에서 2억 쌍입니다.',
    r'''
DAY = 86400

def solution(times):
    secs = []
    for x in times:
        h, m, s = map(int, x.split(':'))
        secs.append(h * 3600 + m * 60 + s)
    secs.sort()
    secs.append(secs[0] + DAY)          # 다음 날의 첫 작업
    gaps = [b - a for a, b in zip(secs, secs[1:])]
    return [min(gaps), max(gaps)]
''', r'''
정렬 O(N log N) 한 번 뒤 이웃 간격 N 개만 본다. 모든 쌍을 보면 O(N²)
원 위의 값은 첫 값에 한 바퀴를 더해 뒤에 붙이면 끝과 처음을 따로 다루지 않아도 된다
''',
    gen=r'''
DAY = 86400
def hms(t):
    return f'{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}'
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
''',
    read='([x.split()[1] for x in L if len(x.split()) == 2],) if len(t) >= 4 else None', show='" ".join(map(str, r))',
    brute=r'''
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
_s = solve
def solve(x):
    y = _s(x).split()
    return y[1] + ' ' + y[5]
''')

fn(b, 'kv_stream', '길이가 앞에 붙은 설정 기록 읽기', 'data',
    r'''
설정 기록이 한 줄로 이어진 문자열 `data` 가 있습니다. 기록 하나는 `길이:키=값,` 모양이고, 길이는 `키=값` 부분의 글자 수입니다. 값에는 `:`, `,`, `=` 가 들어갈 수 있으니 쉼표로 나누지 말고 **길이로 읽어야** 합니다. 첫 `=` 앞이 키입니다.

키마다 `[키, 나온 횟수, 마지막 값]` 으로 묶어 **키가 처음 나온 순서**로 반환하세요. 모양이 깨진 기록을 만나면 거기서 멈추고 그 앞까지만 셉니다. 길이가 숫자가 아니거나, 길이만큼 읽은 바로 뒤가 `,` 가 아니거나, 읽은 부분에 `=` 가 없으면 깨진 것입니다.
''', r'''
1 ≤ `data` 의 길이 ≤ 4,000,000
기록 수 ≤ 200,000
''',
    [('10:user=alice,19:url=http://a:8080/x,8:user=bob,8:mode=a=b,11:region=ap,',),
     ('3:a=1,x:b=2,3:a=9,',)],
    ['- `10:` 다음 10글자 → `user=alice`\n- `19:` → `url=http://a:8080/x`. 값 안의 콜론은 그냥 글자입니다\n- `8:` → `user=bob`, 다음 `8:` → `mode=a=b`. 첫 `=` 에서 나눠 값은 `a=b`\n- `11:` 인데 남은 글자가 모자람 → 깨졌으니 멈춤\n\nuser 는 2번이고 마지막 값이 bob, url 과 mode 는 1번씩입니다.',
     '둘째 기록의 길이가 숫자가 아니라 멈춥니다. a 가 1번, 값은 1 입니다. 뒤의 `a=9` 는 세지 않습니다.'],
    '지금 읽는 **위치** 하나만 들고 앞으로 가세요. `find(":", 위치)` 로 콜론을 찾고, 길이만큼 떨어진 곳이 쉼표인지 보고, 다음 위치로 건너뜁니다. 남은 문자열을 매번 새로 잘라 만들면 기록 하나마다 수 MB 를 복사해 20만 기록에서 끝나지 않습니다.',
    r'''
def solution(data):
    seen = {}                           # 키 -> [키, 횟수, 마지막 값]
    pos = 0                             # 다음 기록이 시작하는 위치
    while pos < len(data):
        colon = data.find(':', pos)
        if colon < 0 or not data[pos:colon].isdigit():
            break
        end = colon + 1 + int(data[pos:colon])
        body = data[colon + 1:end]
        if data[end:end + 1] != ',' or '=' not in body:
            break
        key, _, value = body.partition('=')
        row = seen.setdefault(key, [key, 0, ''])
        row[1] += 1
        row[2] = value
        pos = end + 1
    return list(seen.values())
''', r'''
위치만 옮기고 문자열은 기록 내용만큼만 잘라 내므로 O(전체 길이). 남은 문자열을 매번 새로 만들면 O(전체 길이 × 기록 수)
파이썬 문자열은 바꿀 수 없어서 s = s[k:] 는 '앞을 버리기' 가 아니라 '뒤를 통째로 복사하기' 다
같은 이유로 바이트 스트림을 읽는 실제 코드는 memoryview 나 오프셋을 쓴다
''',
    gen=r'''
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
''',
    read='(s.rstrip("\\n"),)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y for y in _s(x).split('\n') if not y.startswith('broken at'))
''')

if __name__ == '__main__':
    preview(b)
