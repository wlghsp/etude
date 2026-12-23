import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1195: 알고리즘 단원 135(스택과 큐) 실전 심화 실습 — 1179 뒤(display 128). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실전 심화라 문제마다 규칙을 2~3개 겹쳤다(한 번만 넣기 + 순환 경로 + 없는 파일, 토큰 보충 + 대기 줄 상한 + 같은 시각 순서, 서비스별 + 시간 한도 + 사슬 끝).
# 겹침: 1160 은 스택·큐 개념(터미널, 재귀 없이 디렉터리 크기 순서 카드), 1161 은 괄호 검사·더 높은 날까지(다음 큰 값, 시간 한도·키 없음)·윈도 최댓값·경로 정리,
#   1167 은 계산기·가장 큰 직사각형·작업자 K 명 대기열·실행 취소, 1179 는 들여쓰기 설정 평탄화·함수별 자기 시간·우선순위 스케줄러,
#   1187 은 태그 짝 검사·중첩 트랜잭션·테넌트별 공정 대기열·가시성 타임아웃 큐, 1159(단원 134) rate_limit 은 W 초에 L 번(넘치면 바로 버림, 기다리는 줄 없음),
#   1188 cname_resolve 는 별칭 사슬 따라가기(그래프). 1182~1189 의 실습 이름·소재와도 겹치지 않게 골랐다.
#   여기서는
#   - include_once: 설정 include 를 한 번씩만 펼치기. 재귀 호출 대신 '파일 이름 + 다음에 읽을 줄 번호' 프레임을 스택에 쌓아 이어 읽고(깊이 10만이라 재귀는 멈춤),
#     열려 있는 파일을 다시 부르면 스택에서 그 파일부터의 순환 경로를 찍는다. flat_config 은 들여쓰기로 부모를 찾는 스택이고, 여기는 호출을 흉내 내는 스택이다.
#   - shaper: 토큰 버킷 + 상한 있는 대기 줄(FIFO). 틱마다 흉내 내지 않고 다음 도착까지의 틱 수를 한 번에 계산해 줄 앞에서 꺼낸다.
#     worker_pool(작업자 K 명)·vis_queue(가시성 타임아웃)·fair_queue(테넌트 링)·rate_limit(대기 없이 버림)과 다르다.
#   - alert_fold: 같은 서비스에서 W 초 안에 오는 '첫 번째 더 높은 경보'로 접기(서비스별 단조 스택 + 시간 한도) + 접힌 사슬의 끝 찾기(뒤에서부터 한 번).
#     days_until_higher 는 키·시간 한도·사슬이 없는 다음 큰 값이다.
# 큰 입력 실측(2026-12-15, etude-linux 이미지 python 3.10, --cpus=1, 한도 3초, real 기준)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력(파일 5만 개가 한 줄로 이어진 include 깊이 5만, 출력 약 13.5만 줄) 약 0.40초. 재귀 풀이는 setrecursionlimit 을 올려도 Segmentation fault,
#   펼친 파일을 리스트에 두고 in 으로 찾는 풀이는 timeout 30(약 36초). 큰 입력에 짧은 순환·없는 파일·이미 닫힌 파일 건너뛰기가 섞여 있다


b = SetBuilder(1195, '스택과 큐 실전 심화: include 한 번씩 펼치기, 토큰 버킷 대기 줄, 더 높은 경보로 접기',
               '파이썬 solution 함수를 써서 규칙이 여럿 겹친 실무 처리를 스택과 큐로 흉내 냅니다. 설정 include 를 재귀 없이 한 번씩만 펼치며 순환과 없는 파일을 알리고, '
               '토큰 버킷과 상한 있는 대기 줄로 요청마다 기다린 시간을 구하고, 같은 서비스에서 곧 이어진 더 높은 경보로 앞 경보를 접습니다.',
               'linux', '알고리즘', 135, 128, '🧱',
               [{"title": "Python 문서: 리스트를 스택으로 사용하기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1195)
b.advanced = True
b.use_case = '설정 include 펼치기, 트래픽 셰이핑 결과 예측, 경보 소음 줄이기처럼 순서와 기다림이 얽힌 처리를 수십만 줄 입력에서도 재귀나 틱 단위 흉내 없이 바로 계산할 수 있어요.'


fn(b, 'include_once', '설정 include 를 한 번씩만 펼치기', 'files, root',
    r'''
설정 파일에 `include` 가 있으면 그 자리에 다른 파일의 내용을 펼칩니다. `files` 는 `{파일 이름: 줄 리스트}` 이고, `root` 파일부터 펼칩니다.

줄이 `include 파일이름`(두 낱말)이면 이렇게 하고, 나머지 줄은 그대로 담습니다.

- 처음 보는 파일이면 그 파일을 같은 방식으로 펼친 뒤 다음 줄로 이어 갑니다.
- **아직 펼치는 중**인 파일이면 `"!cycle 파일이름"` 을 담습니다.
- 이미 다 펼친 파일이면 아무것도 담지 않고 건너뜁니다.
- `files` 에 없는 파일이면 `"!missing 파일이름"` 을 담습니다.

펼친 결과를 줄 리스트로 반환하세요.
''', r'''
1 ≤ `files` 의 파일 수 ≤ 50,000
include 가 50,000 단계까지 이어질 수 있습니다
''',
    [({'app': ['port 8080', 'include log', 'include db', 'include log', 'mode prod'], 'log': ['level info', 'include common'], 'db': ['host db1', 'include common', 'include secret'], 'common': ['timeout 30', 'include log']}, 'app'),
     ({'a': ['include a', 'x 1']}, 'a')],
    ['- app 의 `port 8080` 다음 log 를 펼침 → `level info`\n- log 가 common 을 부름 → `timeout 30`, common 이 부른 log 는 아직 펼치는 중 → `!cycle log`\n- db 를 펼침 → `host db1`. common 은 이미 다 펼쳐 건너뛰고, secret 은 없음 → `!missing secret`\n- app 의 두 번째 log 도 건너뛰고 → `mode prod`',
     '자기 자신을 부르면 펼치는 중이라 `!cycle a` 이고, 이어서 `x 1` 입니다.'],
    '재귀로 펼치면 include 가 5만 단계로 이어질 때 재귀 한도에 걸립니다. 함수를 부르는 대신 "어느 파일의 몇 번째 줄까지 읽었는지"를 스택에 쌓으세요. 맨 위 칸에서 한 줄 읽고, include 면 새 칸을 올리고, 파일 끝이면 칸을 내리면 됩니다. "열어 본 파일"과 "지금 펼치는 중인 파일"은 집합 두 개로 나눠 둡니다.',
    r'''
def solution(files, root):
    opened = {root}                     # 한 번이라도 연 파일
    active = {root}                     # 지금 펼치는 중인 파일
    stack = [(root, iter(files[root]))]
    answer = []
    while stack:
        name, lines = stack[-1]
        line = next(lines, None)        # 이 파일에서 다음에 읽을 줄
        if line is None:                # 다 읽었으면 부른 파일로 돌아간다
            active.remove(name)
            stack.pop()
            continue
        words = line.split()
        if len(words) != 2 or words[0] != 'include':
            answer.append(line)
            continue
        target = words[1]
        if target in active:
            answer.append('!cycle ' + target)
        elif target not in files:
            answer.append('!missing ' + target)
        elif target not in opened:
            opened.add(target)
            active.add(target)
            stack.append((target, iter(files[target])))
    return answer
''', r'''
스택 한 칸 = 함수 호출 하나(파일 이름 + 돌아와서 읽을 줄 번호). 재귀가 하던 일을 그대로 손으로 한다
줄마다 한 번 읽고 파일마다 한 번 쌓고 내려서 O(전체 줄 수). 순환 경로를 찍을 때만 그 길이만큼 더 든다
seen 과 open_at 을 집합·사전으로 두어 확인이 O(1). C 의 #pragma once·include guard 가 하는 일과 같다
''',
    gen=r'''
def gen(r, n, chain, extra):
    names = [f'f{i:05d}.conf' for i in range(n)]
    body = {x: [] for x in names}
    for i, x in enumerate(names):
        for j in range(r.randint(1, 3)):
            body[x].append(f'key{i}_{j} {r.randint(1, 999)}')
        if not chain:
            for _ in range(2 + extra):
                y = r.random()
                if y < 0.6 and i + 1 < n: z = names[r.randint(i + 1, n - 1)]
                elif y < 0.8: z = names[r.randrange(n)]
                else: z = f'gone{r.randrange(50)}.conf'
                body[x].insert(r.randint(0, len(body[x])), f'include {z}')
            continue
        # 사슬: i 는 i+1 을 넣는다. 그 줄 앞에서는 바로 위 몇 단계(열려 있음, 짧은 순환)나 없는 파일을,
        # 뒤에서는 더 깊은 파일(그때는 이미 다 펼쳐 닫힘, 조용히 건너뜀)을 부른다
        pre, post = [], []
        for _ in range(extra):
            y = r.random()
            if y < 0.25: pre.append(names[max(0, i - r.randint(0, 3))])
            elif y < 0.35: pre.append(f'gone{r.randrange(50)}.conf')
            elif y < 0.8 and i + 1 < n: post.append(names[r.randint(i + 1, n - 1)])
        ln = body[x]
        cut = r.randint(0, len(ln))
        ln[cut:cut] = [f'  include {z}' for z in pre] + ([f'include {names[i + 1]}'] if i + 1 < n else []) + [f'include {z}' for z in post]
    out = []
    for x in names:
        out.append('== ' + x); out += body[x]; out.append('')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11951)
    cs = ['', '== a.conf\n', '== a.conf\nx 1\n', '== a.conf\ninclude a.conf\nx 1\n', '== a.conf\ninclude b.conf\n',
          '== a.conf\ninclude b.conf\ninclude b.conf\n== b.conf\ny 2\n', '== a.conf\ninclude b.conf\ny 0\n== b.conf\ninclude c.conf\n== c.conf\ninclude a.conf\ninclude b.conf\nz 3\n',
          '== a.conf\ninclude c.conf\ninclude b.conf\n== b.conf\ninclude c.conf\nb 1\n== c.conf\nc 1\n',
          '== a.conf\nincludes b.conf\ninclude b.conf extra\n  include b.conf\n== b.conf\nb 1\n',
          '== a.conf\ninclude nope.conf\ninclude nope.conf\nend\n',
          '== z.conf\ninclude a.conf\n== a.conf\na 1\ninclude z.conf\n']
    cs += [gen(r, 6, False, 1), gen(r, 15, True, 2), gen(r, 300, False, 1), gen(r, 3000, True, 2)]
    return cs
def big():
    return gen(random.Random(11952), 50000, True, 2)
''',
    read='(lambda F: ({f[0].strip(): [y.rstrip() for y in f[1:] if y.strip()] for f in F}, F[0][0].strip()) if F else None)([f.split("\\n") for f in ("\\n" + s).split("\\n== ")[1:]])', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    files, order, cur = {}, [], None
    for line in inp.split('\n'):
        line = line.rstrip()
        if not line.strip(): continue
        if line.startswith('== '):
            cur = line[3:].strip(); files[cur] = []; order.append(cur)
        elif cur is not None:
            files[cur].append(line)
    if not order: return ''
    out = []
    root = order[0]
    seen, pos, st = {root}, {root: 0}, [[root, 0]]
    while st:
        fr = st[-1]
        name, i = fr
        if i == len(files[name]):
            st.pop(); del pos[name]; continue
        fr[1] += 1
        line = files[name][i]
        p = line.split()
        if len(p) == 2 and p[0] == 'include':
            x = p[1]
            if x in pos:
                out.append('!cycle ' + ' > '.join([f[0] for f in st[pos[x]:]] + [x]))
            elif x in seen:
                pass
            elif x not in files:
                out.append('!missing ' + x)
            else:
                seen.add(x); pos[x] = len(st); st.append([x, 0])
        else:
            out.append(line)
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(y.split(' > ')[0] if y.startswith('!cycle ') else y for y in _s(x).split('\n'))
''')


fn(b, 'shaper', '토큰 버킷 앞에서 기다린 시간', 'r, b, q, times',
    r'''
게이트웨이가 요청마다 토큰을 하나씩 씁니다. `times` 는 요청이 도착한 시각(ms)이고 시각순입니다.

- 버킷은 0ms 에 토큰 `b` 개로 가득 차 있고, `r` ms 마다(r, 2r, 3r, …) 하나씩 생깁니다. `b` 개를 넘으면 버립니다.
- 토큰이 없을 때 온 요청은 줄을 섭니다. 토큰이 생기면 줄 맨 앞 요청이 바로 쓰고 나갑니다.
- 줄에 이미 `q` 개가 서 있으면 그 요청은 버립니다.
- 같은 시각이면 토큰이 먼저 생기고, 요청이 나중에 도착합니다.

요청마다 **기다린 시간(ms)** 을, 버린 요청은 `-1` 을 차례로 담아 반환하세요. 마지막에 줄에 남은 요청도 토큰이 생기는 대로 나갑니다.
''', r'''
1 ≤ `r`, `b`
0 ≤ `q`
0 ≤ `times` 의 길이 ≤ 200,000
''',
    [(100, 2, 2, [0, 10, 20, 30, 40, 150, 600]),
     (10, 1, 0, [0, 5, 10])],
    ['- 0, 10ms: 처음 있던 토큰 둘을 씀 → 0, 0\n- 20ms: 줄을 서서 100ms 토큰으로 나감 → 80\n- 30ms: 200ms 토큰으로 나감 → 170\n- 40ms: 줄이 차서 버림 → -1\n- 150ms: 300ms 토큰으로 나감 → 150\n- 600ms: 그 사이 쌓인 토큰이 있음 → 0',
     '줄을 설 수 없습니다. 5ms 요청은 토큰이 없어 -1, 10ms 에는 토큰이 먼저 생겨 0 입니다.'],
    '1ms 나 1틱씩 시간을 흘리며 흉내 내면 시각이 수억 ms 인 큰 입력에서 끝나지 않습니다. 요청이 올 때마다 "지난번부터 지금까지 생긴 토큰 수" 를 나눗셈으로 한 번에 구하세요. 그 토큰들은 먼저 줄 앞 요청들을 하나씩 내보내는 데 쓰이고(나간 시각은 몇 번째 틱인지로 계산), 줄이 비면 나머지가 버킷에 `b` 개까지 쌓입니다. 줄은 앞에서 빼고 뒤에 넣으니 양쪽 끝이 빠른 자료구조가 맞습니다.',
    r'''
from collections import deque

def solution(r, b, q, times):
    answer = [-1] * len(times)
    tokens, ticks = b, 0                # ticks: 지금까지 처리한 토큰 생성 횟수
    waiting = deque()                   # 줄 선 요청의 번호
    for i, t in enumerate(times):
        new = t // r - ticks            # 지난번부터 지금까지 생긴 토큰 수
        while new and waiting:          # 줄이 있으면 생기는 대로 나간다
            ticks += 1
            new -= 1
            j = waiting.popleft()
            answer[j] = ticks * r - times[j]
        ticks += new
        tokens = min(b, tokens + new)   # 남은 것은 버킷에 쌓인다
        if tokens and not waiting:
            tokens -= 1
            answer[i] = 0
        elif len(waiting) < q:
            waiting.append(i)
    for j in waiting:                   # 끝까지 남은 요청도 차례로 나간다
        ticks += 1
        answer[j] = ticks * r - times[j]
    return answer
''', r'''
요청 하나가 줄에 한 번 들어가고 한 번 나가서 O(N). 시간이 아무리 길어도 틱을 하나씩 세지 않는다
줄이 있으면 버킷은 늘 비어 있다(토큰이 있었다면 줄 맨 앞이 이미 썼다). 그래서 남는 틱만 버킷에 더하면 된다
실제 nginx limit_req 의 burst, 트래픽 셰이퍼의 대기 큐가 이렇게 동작한다(버리는 대신 늦춰 보낸다)
''',
    gen=r'''
def gen(r, n, gap, burst_p, burst_n):
    t, out, i = 0, [], 0
    while i < n:
        if r.random() < burst_p:
            for _ in range(min(burst_n, n - i)):
                t += r.randint(0, 2); out.append(f'{t} q{i:06d}'); i += 1
        else:
            t += r.randint(0, gap); out.append(f'{t} q{i:06d}'); i += 1
    return ''.join(x + '\n' for x in out)
def cases():
    r = random.Random(11953)
    cs = ['10 1 1\n', '10 1 0\n5 a\n', '10 1 0\n5 a\n6 b\n', '10 1 1\n5 a\n6 b\n7 c\n', '10 1 1\n0 a\n0 b\n10 c\n',
          '100 2 1\n0 a\n0 b\n0 c\n100 d\n', '100 3 5\n0 a\n1000 b\n1000 c\n1000 d\n1000 e\n', '7 1 3\n0 a\n1 b\n1 c\n1 d\n1 e\n',
          '5 2 2\n4 a\n4 b\n4 c\n5 d\n5 e\n10 f\n', '1000000 1 2\n0 a\n1 b\n2 c\n999999999 d\n']
    cs += ['20 3 4\n' + gen(r, 60, 30, 0.1, 6), '50 5 20\n' + gen(r, 3000, 60, 0.05, 40), '3 10 100\n' + gen(r, 5000, 4, 0.02, 200)]
    return cs
def big():
    r = random.Random(11954)
    return '2 50 400\n' + gen(r, 200000, 40000, 0.004, 900)
''',
    read='(*I(t[:3]), [int(p[0]) for p in map(str.split, L[1:]) if len(p) == 2])', show='"\\n".join(map(str, r))',
    brute=r'''
from collections import deque
def solve(inp):
    ls = inp.split('\n')
    r, cap, qcap = map(int, ls[0].split())
    reqs = [x.split() for x in ls[1:] if len(x.split()) == 2]
    res = [None] * len(reqs)
    tok, k, q = cap, 0, deque()
    for idx, (t, rid) in enumerate(reqs):
        t = int(t)
        kt = t // r
        n = kt - k
        m = min(n, len(q))
        for j in range(m):
            w = q.popleft()
            res[w] = (k + j + 1) * r - int(reqs[w][0])
        tok = min(cap, tok + n - m)
        k = kt
        if not q and tok > 0:
            tok -= 1; res[idx] = 0
        elif len(q) < qcap:
            q.append(idx)
        else:
            res[idx] = 'DROP'
    j = 0
    while q:
        w = q.popleft(); j += 1
        res[w] = (k + j) * r - int(reqs[w][0])
    return '\n'.join(f'{reqs[i][1]} {res[i]}' for i in range(len(reqs)))
_s = solve
def solve(x): return '\n'.join(y.split()[1].replace('DROP', '-1') for y in _s(x).split('\n') if y)
''')


fn(b, 'alert_fold', '곧 이어진 더 높은 경보로 앞 경보 접기', 'w, alerts',
    r'''
경보가 너무 많아 화면을 정리합니다. `alerts` 에는 `[시각(초), 서비스, 점수, 경보 id]` 가 시각순으로 들어 있습니다.

경보 a 뒤에 온 **같은 서비스**의 경보 중 점수가 a 보다 **큰 첫 번째** 경보를 b 라고 합시다. b 가 a 로부터 `w` 초 이내에 왔으면 a 는 b 로 **접힙니다**. b 가 없거나 더 늦게 왔으면 a 는 화면에 남습니다. b 도 접혔다면 b 가 접힌 곳을 계속 따라갑니다.

경보마다 **마지막에 화면에 남는 경보의 id** 를 차례로 반환하세요. 접히지 않은 경보는 자기 id 입니다.
''', r'''
0 ≤ `alerts` 의 길이 ≤ 200,000
0 ≤ `w`
''',
    [(60, [[100, 'api', 50, 'a1'], [105, 'db', 70, 'd1'], [110, 'api', 40, 'a2'], [120, 'api', 45, 'a3'], [130, 'db', 90, 'd2'], [150, 'api', 80, 'a4'], [290, 'api', 95, 'a6']]),
     (10, [[0, 'x', 5, 'p'], [3, 'x', 5, 'q']])],
    ['- a2(40) → a3(45) → a4(80) 로 이어서 접힘\n- a1(50) 보다 큰 첫 경보는 50초 뒤의 a4\n- a4(80) 보다 큰 첫 경보 a6 은 140초 뒤라 a4 는 남음\n- d1(70) → d2(90). d2 와 a6 은 뒤에 더 큰 것이 없어 남음',
     '점수가 같으면 더 큰 것이 아닙니다. p 와 q 모두 남습니다.'],
    '서비스마다 "아직 더 높은 경보를 못 만난 경보" 를 점수가 줄어드는 순서로 쌓아 두세요. 새 경보가 오면 그보다 낮은 것들을 위에서부터 꺼내는데, 꺼낸 경보에게는 이 새 경보가 바로 다음 더 높은 경보입니다. 이때 시각 차만 보면 접힐지 정해집니다. 사슬 끝은 뒤에서부터 채우면 한 번에 구해집니다. 경보마다 뒤쪽 `w` 초를 훑으면 `w` 초 안에 같은 서비스 경보가 수천 개인 큰 입력에서 시간이 모자랍니다.',
    r'''
def solution(w, alerts):
    fold = {}                           # 접힌 경보 번호 -> 접힌 곳
    pending = {}                        # 서비스 -> 아직 더 큰 경보를 못 만난 번호들(점수가 줄어드는 순)
    for i, (t, service, score, _) in enumerate(alerts):
        stack = pending.setdefault(service, [])
        while stack and alerts[stack[-1]][2] < score:
            j = stack.pop()             # j 보다 큰 첫 경보가 i
            if t - alerts[j][0] <= w:
                fold[j] = i
        stack.append(i)
    answer = [a[3] for a in alerts]
    for i in reversed(range(len(alerts))):      # 뒤에서부터 채우면 접힌 곳의 답이 이미 있다
        if i in fold:
            answer[i] = answer[fold[i]]
    return answer
''', r'''
경보 하나가 자기 서비스 스택에 한 번 쌓이고 한 번 꺼져서 O(N). 꺼내는 순간이 곧 '다음 더 높은 경보'를 찾은 순간이다
w 초보다 늦게 꺼내진 경보도 버려야 한다. 그보다 더 뒤의 경보는 더 늦으니 다시 볼 필요가 없다
같은 점수는 꺼내지 않아(<) 접지 않는다. 사슬 끝은 접는 쪽이 늘 뒤라 뒤에서부터 한 번 훑으면 된다
''',
    gen=r'''
def gen(r, n, svcs, seg, slope, noise, gap):
    t, out, idx = 1000, [], {s: 0 for s in svcs}
    for i in range(n):
        t += r.randint(0, gap)
        s = r.choice(svcs)
        j = idx[s]; idx[s] += 1
        if j % seg == seg - 1: sc = 10 ** 6 + 1000
        else: sc = 10 ** 6 - (j % seg) * slope + r.randrange(noise)
        out.append(f'{t} {s} {sc} {s[:2]}{i:06d}')
    return ''.join(x + '\n' for x in out)
def cases():
    r = random.Random(11955)
    cs = ['60\n', '60\n100 api 5 a1\n', '60\n100 api 5 a1\n160 api 6 a2\n', '60\n100 api 5 a1\n161 api 6 a2\n', '60\n100 api 5 a1\n100 api 5 a2\n100 api 6 a3\n',
          '60\n100 api 5 a1\n110 db 9 d1\n', '10\n1 x 3 a\n2 x 2 b\n3 x 1 c\n4 x 4 d\n', '10\n1 x 1 a\n2 x 2 b\n3 x 3 c\n100 x 9 d\n',
          '5\n1 x 5 a\n2 x 1 b\n9 x 6 c\n10 x 2 d\n12 x 7 e\n', '0\n7 x 1 a\n7 x 2 b\n8 x 3 c\n']
    cs += ['30\n' + gen(r, 50, ['api', 'db'], 12, 3, 5, 6), '200\n' + gen(r, 3000, ['api', 'db', 'web'], 300, 5, 12, 3),
           '1000\n' + gen(r, 5000, ['api', 'db', 'web', 'mq'], 700, 2, 6, 2)]
    return cs
def big():
    return '25000\n' + gen(random.Random(11956), 200000, ['api', 'auth', 'db', 'mq', 'web'], 9000, 100, 150, 2)
''',
    read='(int(t[0]), [[int(p[0]), p[1], int(p[2]), p[3]] for p in map(str.split, L[1:]) if len(p) == 4])', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = inp.split('\n')
    w = int(ls[0])
    al = []
    for x in ls[1:]:
        p = x.split()
        if len(p) == 4: al.append((int(p[0]), p[1], int(p[2]), p[3]))
    n = len(al)
    fold = [-1] * n
    st = {}
    for i, (t, sv, sc, _) in enumerate(al):
        s = st.setdefault(sv, [])
        while s and al[s[-1]][2] < sc:
            p = s.pop()
            if t - al[p][0] <= w: fold[p] = i
        s.append(i)
    fin = list(range(n))
    for i in range(n - 1, -1, -1):
        if fold[i] >= 0: fin[i] = fin[fold[i]]
    shown = fold.count(-1)
    out = [f'{shown} {n - shown}']
    for i in range(n):
        out.append(al[i][3] if fold[i] < 0 else f'{al[i][3]} -> {al[fin[i]][3]}')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(y.split()[-1] for y in _s(x).split('\n')[1:] if y)
''')

if __name__ == '__main__':
    preview(b)
