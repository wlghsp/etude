import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1195: 알고리즘 단원 135(스택과 큐) 실전 심화 실습 — 1179 뒤(display 128). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기에서 코드를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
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
INC = Lab('include_once', r'''
import random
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
''', '== app.conf\nport 8080\ninclude log.conf\ninclude db.conf\ninclude log.conf\nmode prod\n\n'
     '== log.conf\nlevel info\ninclude common.conf\n\n== db.conf\nhost db1\ninclude common.conf\ninclude app.conf\ninclude secret.conf\n\n'
     '== common.conf\ntimeout 30\ninclude log.conf\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(요청 20만, 시각 약 9.2억 ms, R=2) 약 0.52초, 틱마다 한 번씩 도는 풀이는 timeout 30(40초에도 안 끝남; 시각 4.6억 ms 일 때 22.6초라 늘림).
#   큰 입력 답: 바로 나감 63092, 기다림 135626(최대 800ms), DROP 1282
SH = Lab('shaper', r'''
import random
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
''', '100 2 2\n0 r1\n10 r2\n20 r3\n30 r4\n40 r5\n150 r6\n250 r7\n600 r8\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(경보 20만, 서비스 5개, W=25000초) 약 0.43초, 경보마다 뒤쪽 W 초를 훑는 풀이는 timeout 30(40초에도 안 끝남).
#   큰 입력 답: 남음 94534, 접힘 105466(사슬 둘 이상 포함)
AF = Lab('alert_fold', r'''
import random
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
''', '60\n100 api 50 a1\n105 db 70 d1\n110 api 40 a2\n120 api 45 a3\n130 db 90 d2\n150 api 80 a4\n200 api 60 a5\n290 api 95 a6\n300 db 85 d3\n', big_limit=3)

b = SetBuilder(1195, '스택과 큐 실전 심화: include 한 번씩 펼치기, 토큰 버킷 대기 줄, 더 높은 경보로 접기',
               '편집기에 파이썬 코드를 써서 규칙이 여럿 겹친 실무 처리를 스택과 큐로 흉내 냅니다. 설정 include 를 재귀 없이 한 번씩만 펼치며 순환과 없는 파일을 알리고, '
               '토큰 버킷과 상한 있는 대기 줄로 요청마다 기다린 시간을 구하고, 같은 서비스에서 곧 이어진 더 높은 경보로 앞 경보를 접습니다. '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 135, 128, '🧱',
               [{"title": "Python 문서: 리스트를 스택으로 사용하기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1195)
b.advanced = True
b.use_case = '설정 include 펼치기, 트래픽 셰이핑 결과 예측, 경보 소음 줄이기처럼 순서와 기다림이 얽힌 처리를 수십만 줄 입력에서도 재귀나 틱 단위 흉내 없이 바로 계산할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


INC_SOL = r'''import sys

files = {}
order = []
cur = None
for line in sys.stdin.read().split('\n'):
    line = line.rstrip()
    if not line.strip():
        continue
    if line.startswith('== '):
        cur = line[3:].strip()
        files[cur] = []
        order.append(cur)
    elif cur is not None:
        files[cur].append(line)

out = []
if order:
    root = order[0]
    seen = {root}          # 한 번이라도 연 파일
    open_at = {root: 0}    # 지금 열려 있는 파일 -> 스택 위치
    stack = [[root, 0]]    # [파일 이름, 다음에 읽을 줄 번호]
    while stack:
        frame = stack[-1]
        name, i = frame
        if i == len(files[name]):
            stack.pop()
            del open_at[name]
            continue
        frame[1] += 1
        line = files[name][i]
        parts = line.split()
        if len(parts) == 2 and parts[0] == 'include':
            x = parts[1]
            if x in open_at:
                path = [f[0] for f in stack[open_at[x]:]] + [x]
                out.append('!cycle ' + ' > '.join(path))
            elif x in seen:
                pass
            elif x not in files:
                out.append('!missing ' + x)
            else:
                seen.add(x)
                open_at[x] = len(stack)
                stack.append([x, 0])
        else:
            out.append(line)
print('\n'.join(out))'''

lab(INC, '설정 include 를 한 번씩만 펼치기',
    '`include_once.py` 의 입력은 설정 파일 여러 개를 이어 붙인 것입니다. `== 파일이름` 줄이 파일 하나의 시작이고, 그 아래 줄들이 그 파일의 내용입니다(빈 줄은 없는 것으로 봄, 파일 이름은 겹치지 않음). **첫 번째 파일**부터 펼칩니다.\n\n'
    '내용을 위에서부터 그대로 출력하다가, 앞뒤 공백을 빼고 정확히 `include 파일이름` 두 낱말인 줄을 만나면 그 줄 대신 그 파일을 같은 방식으로 펼친 뒤 이어서 읽습니다. 규칙은 셋입니다.\n\n'
    '- 펼치기를 마친(닫힌) 파일은 다시 넣지 않고 그 줄을 건너뜁니다. 지금 열려 있는 파일(첫 파일 포함)을 다시 부르면 아래 순환 규칙이 먼저입니다.\n'
    '- 그 파일이 **지금 펼치는 중**(아직 끝까지 안 읽은 바깥 파일)이면 건너뛰면서 `!cycle 그파일 > … > 지금파일 > 그파일` 한 줄을 출력합니다(그 파일부터 지금 파일까지 열린 순서).\n'
    '- 없는 파일이면 그 줄 대신 `!missing 파일이름` 을 출력합니다(나올 때마다).\n\n'
    '나머지 줄은 들여쓰기까지 그대로 출력합니다(`include` 로 시작해도 두 낱말이 아니면 보통 줄). 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `port 8080`, `level info`, `timeout 30`, `!cycle log.conf > common.conf > log.conf`, `host db1`, `!cycle app.conf > db.conf > app.conf`, `!missing secret.conf`, `mode prod` 입니다'
    '(db.conf 의 common.conf 와 app.conf 의 두 번째 log.conf 는 이미 펼쳐 닫힌 파일이라 조용히 건너뜀).',
    '재귀로 펼치면 include 가 5만 겹으로 이어진 큰 입력에서 멈춥니다. 함수를 부르는 대신 "어느 파일의 몇 번째 줄까지 읽었는지" 를 한 칸으로 스택에 쌓으세요. 맨 위 칸에서 한 줄 읽고, include 면 새 칸을 올리고, 파일 끝이면 칸을 내리면 바깥 파일의 다음 줄부터 이어집니다. '
    '"펼친 적 있는 파일" 과 "지금 열린 파일과 그 스택 위치" 를 따로 기억해 두면 순환 경로는 스택의 그 위치부터 잘라 찍으면 됩니다. 이 기억을 리스트로 두고 `in` 으로 찾으면 파일 5만 개에서 시간이 모자랍니다.',
    "cat > /root/algo/include_once.py <<'EOF'\n" + INC_SOL + "\nEOF\n"
    "python3 /root/algo/include_once.py < /root/algo/include_once_example.txt\n\n"
    "# 스택 한 칸 = 함수 호출 하나(파일 이름 + 돌아와서 읽을 줄 번호). 재귀가 하던 일을 그대로 손으로 한다\n"
    "# 줄마다 한 번 읽고 파일마다 한 번 쌓고 내려서 O(전체 줄 수). 순환 경로를 찍을 때만 그 길이만큼 더 든다\n"
    "# seen 과 open_at 을 집합·사전으로 두어 확인이 O(1). C 의 #pragma once·include guard 가 하는 일과 같다")

SH_SOL = r'''import sys
from collections import deque

lines = sys.stdin.read().split('\n')
r, cap, qcap = map(int, lines[0].split())
reqs = [x.split() for x in lines[1:] if len(x.split()) == 2]
res = [None] * len(reqs)
tokens = cap
ticks = 0        # 지금까지 처리한 틱 수(마지막 처리한 틱 시각 = ticks * r)
waiting = deque()
for idx, (t, rid) in enumerate(reqs):
    t = int(t)
    new_ticks = t // r - ticks             # 이번 도착까지 지나간 틱 수
    served = min(new_ticks, len(waiting))  # 줄이 있으면 틱마다 맨 앞 하나가 나간다
    for j in range(served):
        w = waiting.popleft()
        res[w] = (ticks + j + 1) * r - int(reqs[w][0])
    tokens = min(cap, tokens + new_ticks - served)  # 남은 틱은 버킷에 쌓인다(넘치면 버림)
    ticks = t // r
    if not waiting and tokens > 0:
        tokens -= 1
        res[idx] = 0
    elif len(waiting) < qcap:
        waiting.append(idx)
    else:
        res[idx] = 'DROP'
j = 0
while waiting:  # 입력이 끝난 뒤에도 틱마다 하나씩 나간다
    w = waiting.popleft()
    j += 1
    res[w] = (ticks + j) * r - int(reqs[w][0])
for i, (t, rid) in enumerate(reqs):
    print(rid, res[i])'''

lab(SH, '토큰 버킷 앞에서 기다린 시간',
    '`shaper.py` 의 입력 첫 줄은 `R B Q` 이고, 다음 줄부터 요청 `도착시각ms 요청id` 가 **시각순**(같은 시각 가능)으로 옵니다. 앞단 게이트웨이는 요청 하나에 토큰 하나를 씁니다.\n\n'
    '- 버킷은 0ms 에 토큰 B 개로 가득 차 있고, R ms 마다(R, 2R, 3R, … ms) 토큰이 하나씩 생깁니다. 버킷에는 B 개까지만 담기고 넘치는 토큰은 버립니다.\n'
    '- 토큰이 없을 때 온 요청은 대기 줄 끝에 섭니다. 토큰이 생기는 순간 줄 맨 앞 요청이 그 토큰을 바로 쓰고 나갑니다. 줄에 이미 Q 개가 서 있으면 그 요청은 `DROP` 입니다.\n'
    '- 줄에 누가 서 있으면 새 요청은 토큰이 있어도 끼어들지 못합니다(줄이 있으면 버킷은 비어 있음). 같은 시각이면 토큰 생기기·줄 빠지기가 먼저, 새 요청 도착이 나중입니다.\n\n'
    '요청마다 입력 순서대로 `요청id 기다린ms` 또는 `요청id DROP` 을 한 줄씩 출력하세요. 입력이 끝난 뒤 줄에 남은 요청도 토큰이 생기는 대로 나갑니다.\n\n'
    '예시 입력(R=100, B=2, Q=2)의 답은 `r1 0`, `r2 0`, `r3 80`, `r4 170`, `r5 DROP`, `r6 150`, `r7 150`, `r8 0` 입니다'
    '(r1·r2 가 처음 토큰 둘을 쓰고 r3·r4 가 줄, r5 는 줄이 차서 버림. r3 은 100ms, r4 는 200ms, r6 은 300ms, r7 은 400ms 토큰으로 나가고, 500·600ms 토큰은 버킷에 쌓여 r8 은 바로).',
    '1ms 나 1틱씩 시간을 흘리며 흉내 내면 시각이 수억 ms 인 큰 입력에서 끝나지 않습니다. 요청이 올 때마다 "지난번부터 지금까지 생긴 토큰 수" 를 나눗셈으로 한 번에 구하세요. '
    '그 토큰들은 먼저 줄 앞 요청들을 하나씩 내보내는 데 쓰이고(나간 시각은 몇 번째 틱인지로 계산), 줄이 비면 나머지가 버킷에 B 개까지 쌓입니다. 줄은 앞에서 빼고 뒤에 넣으니 양쪽 끝이 빠른 자료구조가 맞습니다.',
    "cat > /root/algo/shaper.py <<'EOF'\n" + SH_SOL + "\nEOF\n"
    "python3 /root/algo/shaper.py < /root/algo/shaper_example.txt\n\n"
    "# 요청 하나가 줄에 한 번 들어가고 한 번 나가서 O(N). 시간이 아무리 길어도 틱을 하나씩 세지 않는다\n"
    "# 줄이 있으면 버킷은 늘 비어 있다(토큰이 있었다면 줄 맨 앞이 이미 썼다). 그래서 남는 틱만 버킷에 더하면 된다\n"
    "# 실제 nginx limit_req 의 burst, 트래픽 셰이퍼의 대기 큐가 이렇게 동작한다(버리는 대신 늦춰 보낸다)")

AF_SOL = r'''import sys

lines = sys.stdin.read().split('\n')
w = int(lines[0])
alerts = []
for line in lines[1:]:
    p = line.split()
    if len(p) == 4:
        alerts.append((int(p[0]), p[1], int(p[2]), p[3]))
n = len(alerts)
fold = [-1] * n
pending = {}  # 서비스 -> 아직 더 높은 경보를 못 만난 경보 번호들(점수가 줄어드는 순)
for i, (t, svc, score, aid) in enumerate(alerts):
    st = pending.setdefault(svc, [])
    while st and alerts[st[-1]][2] < score:
        p = st.pop()  # p 의 '다음 더 높은 경보'는 i
        if t - alerts[p][0] <= w:
            fold[p] = i
    st.append(i)

final = list(range(n))
for i in range(n - 1, -1, -1):  # 접는 쪽은 늘 뒤에 있으니 뒤에서부터 채우면 사슬 끝이 이미 정해져 있다
    if fold[i] >= 0:
        final[i] = final[fold[i]]
shown = fold.count(-1)
print(shown, n - shown)
for i in range(n):
    if fold[i] < 0:
        print(alerts[i][3])
    else:
        print(alerts[i][3], '->', alerts[final[i]][3])'''

lab(AF, '곧 이어진 더 높은 경보로 앞 경보 접기',
    '`alert_fold.py` 의 입력 첫 줄은 W(초)이고, 다음 줄부터 경보 `시각초 서비스 점수 경보id` 가 **시각순**(같은 시각 가능)으로 옵니다. 경보 id 는 겹치지 않습니다.\n\n'
    '경보 a 의 **다음 더 높은 경보**는 a 보다 뒤에 온(입력 순서) **같은 서비스** 경보 중 점수가 a 보다 **큰**(같으면 아님) 첫 번째 경보입니다. 그 경보가 a 로부터 W 초 이내(시각 차 W 이하)에 왔으면 a 는 그 경보로 **접힙니다**. '
    '다음 더 높은 경보가 W 초보다 늦거나 없으면 a 는 화면에 남습니다. 접힌 경보가 가리킨 경보도 접혔다면 사슬을 따라가 **화면에 남는 경보**를 찾습니다.\n\n'
    '첫 줄에 `남는수 접힌수` 를, 다음 줄부터 입력 순서대로 남는 경보는 `경보id`, 접힌 경보는 `경보id -> 마지막경보id` 를 출력하세요.\n\n'
    '예시 입력(W=60)의 답은 첫 줄 `5 4` 입니다(api: a2 는 a3 으로, a3 은 a4 로 접혀 a2 의 끝도 a4. a1 의 다음 더 높은 경보는 50초 뒤 a4. a4·a5 의 다음 더 높은 경보 a6 은 140초·90초 뒤라 남음. db: d1 은 d2 로).',
    '서비스마다 "아직 더 높은 경보를 못 만난 경보" 를 점수가 줄어드는 순서로 쌓아 두세요. 새 경보가 오면 그보다 낮은 것들을 위에서부터 꺼내는데, 꺼낸 경보에게는 이 새 경보가 바로 다음 더 높은 경보입니다. 이때 시각 차만 보면 접힐지 정해집니다. '
    '사슬 끝은 뒤에서부터 채우면 한 번에 구해집니다. 경보마다 뒤쪽 W 초를 훑으면 W 초 안에 같은 서비스 경보가 수천 개인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/alert_fold.py <<'EOF'\n" + AF_SOL + "\nEOF\n"
    "python3 /root/algo/alert_fold.py < /root/algo/alert_fold_example.txt\n\n"
    "# 경보 하나가 자기 서비스 스택에 한 번 쌓이고 한 번 꺼져서 O(N). 꺼내는 순간이 곧 '다음 더 높은 경보'를 찾은 순간이다\n"
    "# W 초보다 늦게 꺼내진 경보도 버려야 한다. 그보다 더 뒤의 경보는 더 늦으니 다시 볼 필요가 없다\n"
    "# 같은 점수는 꺼내지 않아(<) 접지 않는다. 사슬 끝은 접는 쪽이 늘 뒤라 뒤에서부터 한 번 훑으면 된다")

if __name__ == '__main__':
    preview(b)
