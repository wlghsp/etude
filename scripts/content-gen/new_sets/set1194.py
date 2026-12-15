import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1194: 알고리즘 단원 134(투 포인터와 윈도우) 실전 심화 실습 — 1178 뒤(display 108). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 편집기에서 코드를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실전 심화라 문제마다 규칙을 2~3개 겹쳤다(계정별 창 + 성공하면 초기화, 헬스 체크 줄은 늘 끼어든 줄, 수집 누락 분은 창에 못 넣음 + 두 창 순서 둘 다).
# 겹침: 1158 은 가장 몰린 5분·오류 3번 이하 최장 구간(터미널), 1159 는 연속 K 분 합 최대·사용자별 처리율 제한·모든 노드가 보고한 최단 구간·차이 D 이하 쌍,
#   1172 는 이동 평균 경보·예산 조합 수·합이 B 이하인 묶음 수·합 S 이상 최단 구간, 1178 은 사용자 K 명 이하 최장·두 로그 시각 짝짓기·자정 넘는 가장 붐비는 창(창 하나),
#   1186 은 시간 창 오류율 경보·허용 대역 차집합·최댓값-최솟값 D 이하 최장·VM 두 개씩 싣기, 1175(단원 131) recent_unique 는 최근 N '개' 요청의 고유 수(창 하나, 키 없음),
#   1169 는 합이 K 인 구간·중복 없는 최장 구간. 1182~1189 의 실습 이름·소재와도 겹치지 않게 골랐다.
#   여기서는
#   - login_spray: 계정마다 따로 움직이는 '시간' 창(W 초) 안의 서로 다른 실패 IP 수의 최고치. 성공 로그인이 그 계정의 창을 비운다(왼쪽 끝이 한 번에 오른쪽 끝으로).
#     k_users(위치 창 하나, 서로 다른 값 K 이하 최장)와 recent_unique(고정 N 개 창 하나)와 달리 키마다 창이 있고, 창 크기가 시각으로 정해지며, 초기화 규칙이 있다.
#   - trace_run: 가장 많이 나온 trace 가 아닌 줄이 K 줄 이하인 최장 구간(창의 '최다 빈도'를 다시 세지 않고 지금까지의 최고치로 버티는 기법), 헬스 체크 줄은 늘 끼어든 줄.
#     1158 의 '오류 3번 이하'는 세는 대상이 하나로 정해져 있고, 여기서는 구간마다 주인공 trace 가 달라진다.
#   - two_windows: 겹치지 않는 두 점검 창(길이 A, B)의 요청 합 최소. 고정 길이 창 합(누락 분 수도 함께 밀기) + 앞쪽 최솟값을 들고 가는 한 번 훑기, A·B 순서 둘 다.
#     1159 busiest_window·1178 night_peak 는 창 하나를 고른다.
# 큰 입력 실측(2026-12-15, etude-linux 이미지 python 3.10, --cpus=1, 한도 3초, real 기준)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력(20만 줄, 공격 계정 창 하나에 실패 수천 줄) 약 0.34초, 실패마다 그 계정의 앞 기록을 거슬러 세는 풀이는 timeout 30(40초에도 안 끝남).
#   큰 입력 답 10계정(일반 계정 2500개는 못 미침), 최고치 2044~2115
LS = Lab('login_spray', r'''
import random
from collections import deque
def solve(inp):
    ls = inp.split('\n')
    w, d = map(int, ls[0].split())
    st = {}
    for x in ls[1:]:
        p = x.split()
        if len(p) < 4: continue
        t, acc, ip, res = int(p[0]), p[1], p[2], p[3]
        s = st.get(acc)
        if s is None:
            s = st[acc] = [deque(), {}, 0, 0]
        q, cnt = s[0], s[1]
        if res == 'OK':
            q.clear(); cnt.clear(); continue
        q.append((t, ip)); cnt[ip] = cnt.get(ip, 0) + 1
        while q[0][0] <= t - w:
            _, o = q.popleft(); cnt[o] -= 1
            if cnt[o] == 0: del cnt[o]
        if len(cnt) > s[2]: s[2], s[3] = len(cnt), t
    hit = sorted((-s[2], a, s[3]) for a, s in st.items() if s[2] >= d)
    return '\n'.join([str(len(hit))] + [f'{a} {-p} {t}' for p, a, t in hit])
def gen(r, n, w, nacc, nhot, pool, ok_rate):
    t, out = 1000, []
    for _ in range(n):
        t += r.randint(0, 2)
        if r.random() < 0.7 and nhot:
            acc = f'svc{r.randrange(nhot):02d}'
            ip = f'203.0.{r.randrange(pool) // 250}.{r.randrange(250)}'
            res = 'OK' if r.random() < ok_rate else 'FAIL'
        else:
            acc = f'user{r.randrange(nacc):04d}'
            ip = f'10.1.{r.randrange(4)}.{r.randrange(3)}'
            res = 'OK' if r.random() < 0.4 else 'FAIL'
        out.append(f'{t} {acc} {ip} {res}')
    return out
def cases():
    r = random.Random(11941)
    cs = ['60 3\n', '60 1\n100 kim 10.0.0.1 FAIL\n', '60 1\n100 kim 10.0.0.1 OK\n',
          '60 2\n100 kim 10.0.0.1 FAIL\n160 kim 10.0.0.2 FAIL\n', '60 2\n100 kim 10.0.0.1 FAIL\n159 kim 10.0.0.2 FAIL\n',
          '60 2\n100 kim 10.0.0.1 FAIL\n100 kim 10.0.0.1 FAIL\n100 kim 10.0.0.1 FAIL\n',
          '60 2\n100 kim 10.0.0.1 FAIL\n101 kim 10.0.0.2 OK\n102 kim 10.0.0.3 FAIL\n',
          '60 2\n100 kim 10.0.0.1 FAIL\n100 kim 10.0.0.2 FAIL\n100 kim 10.0.0.9 OK\n100 kim 10.0.0.3 FAIL\n',
          '10 2\n1 zed 1.1.1.1 FAIL\n2 zed 1.1.1.2 FAIL\n3 amy 2.2.2.1 FAIL\n4 amy 2.2.2.2 FAIL\n5 bob 3.3.3.3 FAIL\n',
          '100 2\n10 kim a FAIL\n20 lee a FAIL\n30 kim b OK\n40 lee b FAIL\n50 kim c FAIL\n60 kim d FAIL\n70 kim e FAIL\n200 kim f FAIL\n',
          '5 1\n1 a x FAIL\n2 b x FAIL\n']
    cs.append('120 4\n' + ''.join(x + '\n' for x in gen(r, 300, 120, 20, 3, 40, 0.02)))
    cs.append('900 30\n' + ''.join(x + '\n' for x in gen(r, 6000, 900, 300, 5, 2000, 0.003)))
    return cs
def big():
    return '30000 50\n' + ''.join(x + '\n' for x in gen(random.Random(11942), 200000, 30000, 2500, 10, 20000, 0.0004))
''', '60 3\n100 kim 10.0.0.1 FAIL\n110 kim 10.0.0.2 FAIL\n115 lee 10.0.0.9 FAIL\n120 kim 10.0.0.2 FAIL\n150 kim 10.0.0.3 FAIL\n'
     '160 kim 10.0.0.1 OK\n165 kim 10.0.0.4 FAIL\n170 kim 10.0.0.5 FAIL\n175 lee 10.0.0.8 FAIL\n175 kim 10.0.0.6 FAIL\n'
     '176 lee 10.0.0.7 FAIL\n200 park 10.0.0.5 FAIL\n230 lee 10.0.0.6 FAIL\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(20만 줄, K=20000) 약 0.28초, 창이 움직일 때마다 max(개수.values()) 를 다시 구하는 풀이는 timeout 30(40초에도 안 끝남),
#   시작마다 늘려 보는 풀이는 그보다 더 느림. 큰 입력 답 27470줄(41529번째 줄부터, tHOT3)
TR = Lab('trace_run', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    k = int(ls[0])
    tr = []
    for x in ls[1:]:
        p = x.split()
        if len(p) >= 2: tr.append(p[1])
    cnt, l, mf, best, bs = {}, 0, 0, 0, 0
    for r, x in enumerate(tr):
        if x != '-':
            cnt[x] = cnt.get(x, 0) + 1
            if cnt[x] > mf: mf = cnt[x]
        if r - l + 1 - mf > k:
            y = tr[l]
            if y != '-': cnt[y] -= 1
            l += 1
        if r - l + 1 > best: best, bs = r - l + 1, l
    if best == 0: return '0 0 -'
    c = {}
    for x in tr[bs:bs + best]:
        if x != '-': c[x] = c.get(x, 0) + 1
    name = '-'
    if c:
        m = max(c.values()); name = min(x for x in c if c[x] == m)
    return f'{best} {bs + 1} {name}'
MSG = ['GET /api/cart', 'POST /api/order', 'db query ok', 'cache miss', 'GET /healthz', 'retry 1', 'upstream 200']
def line(r, i, tid):
    return f'{9 + i // 3600000 % 10:02d}:{i // 60000 % 60:02d}:{i // 1000 % 60:02d}.{i % 1000:03d} {tid} {r.choice(MSG)}'
def gen(r, n, noise, hot, p_hot, p_dash, seg):
    out = []
    for i in range(n):
        h = hot[(i // seg) % len(hot)]
        x = r.random()
        if x < p_dash: tid = '-'
        elif x < p_dash + p_hot: tid = h
        else: tid = f't{r.randrange(noise):05x}'
        out.append(line(r, i, tid))
    return out
def cases():
    r = random.Random(11943)
    cs = ['3\n', '0\n09:00:00.000 a GET /\n', '0\n09:00:00.000 - GET /healthz\n', '1\n09:00:00.000 - x\n09:00:00.001 - x\n09:00:00.002 a x\n',
          '0\n00:00:00.001 a x\n00:00:00.002 b x\n00:00:00.003 b x\n00:00:00.004 a x\n00:00:00.005 a x\n',
          '2\n00:00:00.001 b x\n00:00:00.002 a x\n00:00:00.003 c x\n00:00:00.004 d x\n',
          '1\n00:00:00.001 b x\n00:00:00.002 a x\n00:00:00.003 b x\n00:00:00.004 a x\n',
          '5\n' + ''.join(f'00:00:00.{i:03d} - x\n' for i in range(3)),
          '1\n00:00:00.001 a x\n00:00:00.002 - x\n00:00:00.003 a x\n00:00:00.004 b x\n00:00:00.005 b x\n00:00:00.006 - x\n00:00:00.007 b x\n']
    cs.append('2\n' + ''.join(x + '\n' for x in gen(r, 40, 4, ['a', 'b'], 0.3, 0.1, 10)))
    cs.append('3\n' + ''.join(x + '\n' for x in gen(r, 80, 6, ['a'], 0.2, 0.3, 80)))
    cs.append('40\n' + ''.join(x + '\n' for x in gen(r, 5000, 300, ['tA', 'tB', 'tC'], 0.45, 0.05, 700)))
    return cs
def big():
    r = random.Random(11944)
    return '20000\n' + ''.join(x + '\n' for x in gen(r, 200000, 60000, ['tHOT1', 'tHOT2', 'tHOT3', 'tHOT4'], 0.32, 0.03, 23000))
''', '2\n09:00:00.010 a1 GET /cart\n09:00:00.020 b7 GET /stock\n09:00:00.030 a1 POST /order\n09:00:00.040 - GET /healthz\n'
     '09:00:00.050 a1 db query ok\n09:00:00.060 c3 GET /cart\n09:00:00.070 b7 cache miss\n09:00:00.080 b7 db query ok\n'
     '09:00:00.090 a1 upstream 200\n09:00:00.100 b7 retry 1\n09:00:00.110 b7 upstream 200\n09:00:00.120 - GET /healthz\n09:00:00.130 c3 db query ok\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(30만 분, A=240 B=180) 약 0.50초, B 시작마다 min(앞쪽 A 합들) 을 다시 구하는 풀이는 timeout 30(40초에도 안 끝남), 두 시작을 모두 짝지으면 더 느림.
#   큰 입력 답 합 334804(A 169843, B 249933). 예시와 숨은 입력 둘은 B 가 앞인 답이라 한 순서만 보는 풀이는 틀린다
TW = Lab('two_windows', r'''
import random
def solve(inp):
    ls = inp.split('\n') + ['']
    a, b = map(int, ls[0].split())
    xs = ls[1].split()
    n = len(xs)
    INF = float('inf')
    def sums(w):
        out = [INF] * max(0, n - w + 1)
        s = miss = 0
        for i, x in enumerate(xs):
            if x == '-': miss += 1
            else: s += int(x)
            if i >= w:
                y = xs[i - w]
                if y == '-': miss -= 1
                else: s -= int(y)
            if i >= w - 1 and miss == 0: out[i - w + 1] = s
        return out
    sa, sb = sums(a), sums(b)
    best = None
    m, mi = INF, -1
    for j in range(len(sb)):
        i = j - a
        if i >= 0 and sa[i] < m: m, mi = sa[i], i
        if mi >= 0 and sb[j] < INF:
            c = (m + sb[j], mi, j)
            if best is None or c < best: best = c
    m, mj = INF, -1
    for i in range(len(sa)):
        j = i - b
        if j >= 0 and sb[j] < m: m, mj = sb[j], j
        if mj >= 0 and sa[i] < INF:
            c = (sa[i] + m, i, mj)
            if best is None or c < best: best = c
    if best is None: return '불가'
    return f'{best[0]} {best[1]} {best[2]}'
def gen(r, n, p_miss, lo, hi, dips):
    xs = [r.randint(lo, hi) for _ in range(n)]
    for c, width, depth in dips:
        for i in range(max(0, c - width), min(n, c + width)):
            xs[i] = max(0, xs[i] - depth + abs(i - c) * depth // width)
    return ' '.join('-' if r.random() < p_miss else str(x) for x in xs)
def cases():
    r = random.Random(11945)
    cs = ['2 3\n\n', '1 1\n5\n', '1 1\n5 7\n', '2 1\n4 - 1\n', '1 1\n- 3 -\n', '2 2\n1 1 1 1\n', '1 2\n0 0 0 0 0\n',
          '2 1\n9 1 1 9 0 9\n', '1 1\n3 3 3\n', '3 2\n5 1 1 - 0 0 1 9 1 1 1 2\n', '2 3\n1 1 9 9 9 0 0 0\n',
          '1 1\n' + ' '.join(['-'] * 5)]
    cs.append('5 3\n' + gen(r, 40, 0.05, 0, 20, [(10, 4, 15)]))
    cs.append('3 4\n' + gen(r, 60, 0.2, 0, 9, []))
    cs.append('60 45\n' + gen(r, 3000, 0.003, 100, 900, [(700, 80, 600), (2500, 60, 700)]))
    return cs
def big():
    r = random.Random(11946)
    return '240 180\n' + gen(r, 300000, 0.0005, 2000, 9000, [(250000, 400, 6500), (90000, 300, 6600), (170000, 500, 6000)])
''', '3 2\n6 1 1 2 9 - 0 0 1 7 3 1 1\n', big_limit=3)

b = SetBuilder(1194, '윈도우 실전 심화: 계정별 무차별 로그인, 다른 요청이 끼어든 가장 긴 처리 구간, 겹치지 않는 두 점검 창',
               '편집기에 파이썬 코드를 써서 규칙이 여럿 겹친 실무 로그를 한 번 훑기로 풉니다. 계정마다 W 초 안에 실패한 서로 다른 IP 수의 최고치(성공하면 초기화), '
               '한 요청이 아닌 줄이 K 줄 이하로 끼어든 가장 긴 로그 구간, 수집이 빠진 분을 피해 겹치지 않게 고르는 두 점검 창을 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 134, 108, '🪟',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 매핑 타입 dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"}], 1194)
b.advanced = True
b.use_case = '무차별 로그인 탐지, 얽힌 로그에서 한 요청의 처리 구간 찾기, 트래픽이 가장 적은 점검 시간 고르기처럼 규칙이 여럿인 질문을 수십만 줄 로그에서도 한 번 훑기로 답할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


LS_SOL = r'''import sys
from collections import deque

lines = sys.stdin.read().split('\n')
w, d = map(int, lines[0].split())
state = {}  # 계정 -> [창 안 실패 (시각, IP) 덱, IP별 개수, 최고치, 최고치 시각]
for line in lines[1:]:
    parts = line.split()
    if len(parts) < 4:
        continue
    t, acc, ip, res = int(parts[0]), parts[1], parts[2], parts[3]
    if acc not in state:
        state[acc] = [deque(), {}, 0, 0]
    s = state[acc]
    win, cnt = s[0], s[1]
    if res == 'OK':  # 성공하면 그 계정의 창을 비운다
        win.clear()
        cnt.clear()
        continue
    win.append((t, ip))
    cnt[ip] = cnt.get(ip, 0) + 1
    while win[0][0] <= t - w:  # 창은 (t-W, t]
        _, old = win.popleft()
        cnt[old] -= 1
        if cnt[old] == 0:
            del cnt[old]
    if len(cnt) > s[2]:
        s[2], s[3] = len(cnt), t

hits = sorted((-s[2], acc, s[3]) for acc, s in state.items() if s[2] >= d)
print(len(hits))
for neg, acc, t in hits:
    print(acc, -neg, t)'''

lab(LS, '계정별 무차별 로그인 시도 찾기',
    '`login_spray.py` 의 입력 첫 줄은 `W D` 이고, 다음 줄부터 로그인 기록 `시각초 계정 IP 결과` 가 **시각순**(같은 시각 가능)으로 옵니다. 결과는 `OK` 또는 `FAIL` 입니다.\n\n'
    '계정마다 따로 봅니다. 그 계정의 `FAIL` 기록이 들어올 때마다, 그 계정의 실패 중 시각이 `(t-W, t]` 안인 것(지금 기록 포함, 정확히 W 초 전 것은 빠짐)에서 **서로 다른 IP 수**를 셉니다. '
    '같은 IP 가 여러 번 실패해도 하나로 셉니다. 그 계정에 `OK` 가 오면 그때까지의 실패는 모두 잊습니다(입력 순서 기준, 같은 시각이어도 `OK` 앞줄의 실패만 잊음). '
    '이 수의 **최고치**가 D 이상인 계정을 찾습니다.\n\n'
    '첫 줄에 찾은 계정 수를, 다음 줄부터 `계정 최고치 시각` 을 최고치가 큰 순(같으면 계정 이름순)으로 출력하세요. 시각은 그 계정이 최고치에 **처음** 닿은 시각입니다.\n\n'
    '예시 입력(W=60, D=3)의 답은 `2`, `kim 3 150`, `lee 3 230` 입니다(kim 은 150초에 10.0.0.1~3 셋. 160초 OK 로 잊었으니 175초에도 셋이고, 잊지 않으면 다섯. '
    'lee 의 175초 창 (115, 175] 에는 115초 실패가 빠지고, 230초에 .8 .7 .6 셋. park 은 하나).',
    '계정마다 창 안의 실패를 시각순으로 담은 줄과 IP별 개수 사전을 따로 두세요. 실패가 들어오면 끝에 더하고, 맨 앞이 `t-W` 이하인 동안 앞에서 빼며 개수를 줄입니다. 개수가 0 이 된 IP 는 지워야 사전의 키 수가 서로 다른 IP 수입니다. '
    '`OK` 는 그 계정의 줄과 사전을 비우면 됩니다. 실패마다 그 계정의 앞 기록을 거슬러 올라가 집합을 새로 만들면, 창 하나에 실패가 수천 줄인 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/login_spray.py <<'EOF'\n" + LS_SOL + "\nEOF\n"
    "python3 /root/algo/login_spray.py < /root/algo/login_spray_example.txt\n\n"
    "# 기록 하나가 그 계정의 덱에 한 번 들어가고 한 번 나가서(OK 로 비울 때도 원소마다 한 번) 전체 O(N)\n"
    "# 서로 다른 IP 수 = 사전의 키 수. 0 이 된 키를 지우지 않으면 이미 창을 떠난 IP 까지 센다\n"
    "# 더 클 때만(>) 고쳐서 같은 최고치가 다시 나와도 처음 닿은 시각이 남는다")

TR_SOL = r'''import sys

lines = sys.stdin.read().split('\n')
k = int(lines[0])
traces = []
for line in lines[1:]:
    parts = line.split()
    if len(parts) >= 2:
        traces.append(parts[1])

cnt = {}
left = 0
top = 0   # 지금까지 본 창에서 한 trace 가 가장 많이 나온 수
best, best_left = 0, 0
for right, x in enumerate(traces):
    if x != '-':
        cnt[x] = cnt.get(x, 0) + 1
        top = max(top, cnt[x])
    if right - left + 1 - top > k:  # 끼어든 줄이 너무 많으면 창을 한 칸 민다(길이는 그대로)
        y = traces[left]
        if y != '-':
            cnt[y] -= 1
        left += 1
    if right - left + 1 > best:
        best, best_left = right - left + 1, left

if best == 0:
    print(0, 0, '-')
else:
    c = {}
    for x in traces[best_left:best_left + best]:
        if x != '-':
            c[x] = c.get(x, 0) + 1
    name = '-'
    if c:
        m = max(c.values())
        name = min(x for x in c if c[x] == m)
    print(best, best_left + 1, name)'''

lab(TR, '다른 요청이 끼어든 가장 긴 처리 구간',
    '`trace_run.py` 의 입력 첫 줄은 K 이고, 다음 줄부터 로그 줄 `시각 trace 메시지…` 가 옵니다(둘째 칸이 요청의 trace id). 여러 요청의 줄이 섞여 있고, trace 가 `-` 인 줄은 헬스 체크라 어느 요청에도 속하지 않습니다.\n\n'
    '연속한 로그 구간에서 **가장 많이 나온 trace 의 줄을 뺀 나머지 줄**(다른 trace 의 줄과 `-` 줄)을 끼어든 줄이라고 합니다. 끼어든 줄이 **K 줄 이하**인 구간 중 가장 긴 것을 찾아 '
    '`길이 시작줄 trace` 를 한 줄로 출력하세요. 시작줄은 첫 로그 줄을 1 로 센 번호(첫 줄 K 는 빼고)이고, 길이가 같으면 **가장 앞의 구간**입니다. '
    'trace 는 그 구간에서 가장 많이 나온 trace(같으면 사전순으로 앞, 모두 `-` 면 `-`)입니다. 로그 줄이 없으면 `0 0 -` 입니다.\n\n'
    '예시 입력(K=2)의 답은 `6 6 b7` 입니다(6번째 줄부터 c3 b7 b7 a1 b7 b7 여섯 줄에 b7 이 넷, 끼어든 줄 둘. 다음 `-` 까지 넣으면 셋. 7~12번째 줄도 여섯 줄이지만 뒤이고, a1 은 1~5번째 줄 다섯 줄이 가장 김).',
    '오른쪽 끝을 한 칸씩 늘리며 trace 별 개수를 세고, 지금까지 본 가장 큰 개수 `top` 을 들고 가세요. `길이 - top` 이 K 를 넘으면 왼쪽 끝을 **한 칸만** 당깁니다. '
    '답의 길이가 늘어나려면 어떤 trace 의 개수가 `top` 을 넘어야 하므로, 창을 줄일 때 `top` 을 다시 구할 필요가 없습니다(창은 줄지 않고 밀리기만 함). '
    '창이 움직일 때마다 가장 큰 개수를 사전 전체에서 다시 찾으면, 서로 다른 trace 가 수만 개인 큰 입력에서 시간이 모자랍니다. 위치를 찾은 뒤 그 구간만 다시 세어 trace 를 고르세요.',
    "cat > /root/algo/trace_run.py <<'EOF'\n" + TR_SOL + "\nEOF\n"
    "python3 /root/algo/trace_run.py < /root/algo/trace_run_example.txt\n\n"
    "# 창의 길이는 줄지 않는다. 더 긴 답은 어떤 trace 가 top 보다 많아질 때만 생기므로 top 이 실제보다 커 있어도 답은 틀리지 않는다\n"
    "# 처음 더 길어진 순간의 창이 그 길이의 가장 앞 구간이다. 오른쪽 끝·왼쪽 끝이 앞으로만 가서 O(N), 마지막 다시 세기도 O(N)\n"
    "# '-' 줄은 개수에 넣지 않아 주인공이 될 수 없고, 늘 끼어든 줄로 센다")

TW_SOL = r'''import sys

lines = sys.stdin.read().split('\n') + ['']
a, b = map(int, lines[0].split())
xs = lines[1].split()
n = len(xs)
INF = float('inf')


def window_sums(w):
    """시작 분마다 w 분 합. 누락 분('-')이 끼면 INF"""
    out = [INF] * max(0, n - w + 1)
    s = missing = 0
    for i, x in enumerate(xs):
        if x == '-':
            missing += 1
        else:
            s += int(x)
        if i >= w:
            y = xs[i - w]
            if y == '-':
                missing -= 1
            else:
                s -= int(y)
        if i >= w - 1 and missing == 0:
            out[i - w + 1] = s
    return out


sa, sb = window_sums(a), window_sums(b)
best = None
# A 가 앞: B 시작 j 마다, j-A 이하에서 시작한 A 창 중 가장 작은 것(같으면 이른 것)
low, low_i = INF, -1
for j in range(len(sb)):
    i = j - a
    if i >= 0 and sa[i] < low:
        low, low_i = sa[i], i
    if low_i >= 0 and sb[j] < INF:
        cand = (low + sb[j], low_i, j)
        if best is None or cand < best:
            best = cand
# B 가 앞
low, low_j = INF, -1
for i in range(len(sa)):
    j = i - b
    if j >= 0 and sb[j] < low:
        low, low_j = sb[j], j
    if low_j >= 0 and sa[i] < INF:
        cand = (sa[i] + low, i, low_j)
        if best is None or cand < best:
            best = cand

print('불가' if best is None else '%d %d %d' % best)'''

lab(TW, '겹치지 않는 두 팀의 점검 창 고르기',
    '`two_windows.py` 의 입력 첫 줄은 `A B`, 둘째 줄은 지난 기록의 분당 요청 수가 0분부터 차례로 공백으로 나뉘어 옵니다. 수집이 빠진 분은 `-` 입니다(둘째 줄이 비어 있을 수 있음).\n\n'
    'A 팀은 연속 A 분, B 팀은 연속 B 분의 점검 창이 필요합니다. 두 창은 **겹치면 안 되고**(맞닿는 것은 괜찮음), 어느 팀이 앞이어도 됩니다. 수집이 빠진 분이 들어간 창은 고를 수 없습니다. '
    '두 창의 요청 수 합이 가장 작게 고르고 `합 A시작분 B시작분` 을 한 줄로 출력하세요. 합이 같으면 A 시작이 이른 것, 그것도 같으면 B 시작이 이른 것입니다. 고를 수 없으면 `불가` 입니다.\n\n'
    '예시 입력(A=3, B=2)의 답은 `3 6 1` 입니다(B 는 1~2분 1+1, A 는 6~8분 0+0+1. B 를 11~12분에 두어도 3 이지만 B 시작이 이른 쪽. 5분이 빠져 있어 5분을 지나는 창은 못 고르고, A 를 1~3분에 두면 B 를 6~7분에 두어도 4).',
    '먼저 A 분 창과 B 분 창의 시작마다 합을 한 번 밀기로 구하세요(빠진 분 수도 같이 밀어 0 일 때만 쓸 수 있음). '
    '그다음 A 가 앞인 경우, B 시작을 왼쪽부터 옮기며 "B 앞에 들어가는 A 창 중 가장 작은 합과 그 시작" 을 들고 가면 짝마다 다시 찾을 필요가 없습니다. B 가 앞인 경우도 똑같이 한 번 더 훑습니다. '
    '두 시작을 모두 짝지어 보거나 B 시작마다 앞쪽 A 합들의 최솟값을 다시 구하면 30만 분짜리 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/two_windows.py <<'EOF'\n" + TW_SOL + "\nEOF\n"
    "python3 /root/algo/two_windows.py < /root/algo/two_windows_example.txt\n\n"
    "# 창 합 두 번 O(N) + 순서마다 한 번 훑기 O(N). 앞쪽 최솟값은 더 작을 때만(<) 바꿔 같은 합이면 이른 시작이 남는다\n"
    "# B 시작 j 를 고정하면 A 쪽은 가장 작은 합이 늘 이득이라, 같은 합이 여럿일 때만 이른 시작을 고르면 (합, A, B) 순서의 가장 작은 답이 된다\n"
    "# 한 순서(A 가 앞)만 보면 B 창이 앞에 와야 하는 답을 놓친다")

if __name__ == '__main__':
    preview(b)
