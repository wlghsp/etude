import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1194: 알고리즘 단원 134(투 포인터와 윈도우) 실전 심화 실습 — 1178 뒤(display 108). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1194, '윈도우 실전 심화: 계정별 무차별 로그인, 다른 요청이 끼어든 가장 긴 처리 구간, 겹치지 않는 두 점검 창',
               '파이썬 solution 함수를 써서 규칙이 여럿 겹친 실무 로그를 한 번 훑기로 풉니다. 계정마다 W 초 안에 실패한 서로 다른 IP 수의 최고치(성공하면 초기화), '
               '한 요청이 아닌 줄이 K 줄 이하로 끼어든 가장 긴 로그 구간, 수집이 빠진 분을 피해 겹치지 않게 고르는 두 점검 창을 구합니다.',
               'linux', '알고리즘', 134, 108, '🪟',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 매핑 타입 dict", "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict"}], 1194)
b.advanced = True
b.use_case = '무차별 로그인 탐지, 얽힌 로그에서 한 요청의 처리 구간 찾기, 트래픽이 가장 적은 점검 시간 고르기처럼 규칙이 여럿인 질문을 수십만 줄 로그에서도 한 번 훑기로 답할 수 있어요.'


fn(b, 'login_spray', '계정별 무차별 로그인 시도 찾기', 'w, d, logs',
    r'''
한 계정에 여러 IP 로 로그인을 시도하는 공격을 찾습니다. `logs` 에는 `[시각(초), 계정, IP, "OK" 또는 "FAIL"]` 이 시각순으로 들어 있습니다. 계정마다 따로 봅니다.

- `FAIL` 이 들어올 때마다, 그 계정의 실패 중 최근 `w` 초(시각이 `t - w` 보다 크고 t 이하)의 **서로 다른 IP 수**를 셉니다. 지금 기록도 포함합니다.
- `OK` 가 들어오면 그 계정의 앞선 실패는 모두 잊습니다.

이 수가 **가장 컸을 때 `d` 이상**이었던 계정을 `[계정, 가장 컸던 수]` 로 묶어, 수가 큰 순, 같으면 계정 이름순으로 반환하세요.
''', r'''
1 ≤ `w`, `d`
0 ≤ `logs` 의 길이 ≤ 200,000
''',
    [(60, 3, [[100, 'kim', 'ip1', 'FAIL'], [110, 'kim', 'ip2', 'FAIL'], [120, 'kim', 'ip2', 'FAIL'], [150, 'kim', 'ip3', 'FAIL'], [160, 'kim', 'ip1', 'OK'], [165, 'kim', 'ip4', 'FAIL'], [170, 'lee', 'ip9', 'FAIL']]),
     (60, 2, [[115, 'lee', 'ip9', 'FAIL'], [175, 'lee', 'ip8', 'FAIL']])],
    ['- kim: 150초에 최근 실패의 IP 는 ip1, ip2, ip3 으로 3개. 160초의 OK 로 잊었으니 165초에는 ip4 하나뿐 → 가장 컸던 수는 3\n- lee: 1개라 3 보다 작음',
     '175초에 보는 것은 115초보다 늦은 기록입니다. 정확히 60초 전은 빠져서 많아야 1개라 빈 리스트입니다.'],
    '계정마다 최근 실패를 시각순으로 담은 덱과 IP별 개수 딕셔너리를 두세요. 실패가 들어오면 끝에 더하고, 맨 앞이 `t - w` 이하인 동안 앞에서 빼며 개수를 줄입니다. 0 이 된 IP 는 지워야 딕셔너리의 키 수가 서로 다른 IP 수입니다. 실패마다 앞 기록을 거슬러 올라가 집합을 새로 만들면 시간이 모자랍니다.',
    r'''
from collections import deque

def solution(w, d, logs):
    recent, count, peak = {}, {}, {}    # 계정 -> 최근 실패들, IP별 개수, 가장 컸던 수
    for t, user, ip, result in logs:
        if result == 'OK':
            recent.pop(user, None)
            count.pop(user, None)
            continue
        q = recent.setdefault(user, deque())
        c = count.setdefault(user, {})
        q.append((t, ip))
        c[ip] = c.get(ip, 0) + 1
        while q[0][0] <= t - w:         # 오래된 실패를 뺀다
            old = q.popleft()[1]
            c[old] -= 1
            if c[old] == 0:
                del c[old]
        peak[user] = max(peak.get(user, 0), len(c))
    found = [[u, n] for u, n in peak.items() if n >= d]
    return sorted(found, key=lambda x: (-x[1], x[0]))
''', r'''
기록 하나가 그 계정의 덱에 한 번 들어가고 한 번 나가서(OK 로 비울 때도 원소마다 한 번) 전체 O(N)
서로 다른 IP 수 = 사전의 키 수. 0 이 된 키를 지우지 않으면 이미 창을 떠난 IP 까지 센다
더 클 때만(>) 고쳐서 같은 최고치가 다시 나와도 처음 닿은 시각이 남는다
''',
    gen=r'''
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
''',
    read='(int(t[0]), int(t[1]), [[int(p[0]), *p[1:4]] for p in map(str.split, L[1:]) if len(p) >= 4])', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(' '.join(y.split()[:2]) for y in _s(x).split('\n')[1:] if y)
''')


fn(b, 'trace_run', '다른 요청이 끼어든 가장 긴 처리 구간', 'k, traces',
    r'''
여러 요청의 로그가 한 파일에 섞여 있습니다. `traces` 는 로그 줄마다 어느 요청의 것인지 적은 번호 목록이고, `"-"` 는 어느 요청에도 속하지 않는 줄입니다.

연속한 구간에서 **가장 많이 나온 요청의 줄을 뺀 나머지**를 끼어든 줄이라고 합니다. `"-"` 는 언제나 끼어든 줄입니다. 끼어든 줄이 `k` 줄 이하인 구간 중 **가장 긴 것의 길이**를 반환하세요.
''', r'''
0 ≤ `k`
0 ≤ `traces` 의 길이 ≤ 200,000
''',
    [(2, ['a1', 'b7', 'a1', '-', 'a1', 'c3', 'b7', 'b7', 'a1', 'b7', 'b7', '-', 'c3']),
     (1, ['x', 'y', 'z'])],
    ['- 1~5번째 줄: a1 이 셋, 끼어든 줄이 b7 과 `-` 로 둘 → 길이 5\n- 6~11번째 줄 `c3 b7 b7 a1 b7 b7`: b7 이 넷, 끼어든 줄이 둘 → 길이 6\n\n일곱 줄로 늘리면 끼어든 줄이 셋이 됩니다. 답은 **6** 입니다.',
     '어느 두 줄을 골라도 끼어든 줄이 하나입니다. 답은 **2** 입니다.'],
    '오른쪽 끝을 한 칸씩 늘리며 요청별 개수를 세고, 지금까지 본 가장 큰 개수 `top` 을 들고 가세요. `길이 - top` 이 k 를 넘으면 왼쪽 끝을 **한 칸만** 당깁니다. 답이 더 길어지려면 어떤 요청의 개수가 `top` 을 넘어야 하므로, 창을 밀 때 `top` 을 다시 구할 필요가 없습니다.',
    r'''
def solution(k, traces):
    count = {}
    left = top = 0                      # top: 한 요청이 창 안에 가장 많이 나온 수
    for right, x in enumerate(traces):
        if x != '-':
            count[x] = count.get(x, 0) + 1
            top = max(top, count[x])
        if right - left + 1 - top > k:  # 끼어든 줄이 많으면 창을 한 칸 민다
            y = traces[left]
            if y != '-':
                count[y] -= 1
            left += 1
    return len(traces) - left           # 창은 줄지 않으니 마지막 길이가 가장 길다
''', r'''
창의 길이는 줄지 않는다. 더 긴 답은 어떤 trace 가 top 보다 많아질 때만 생기므로 top 이 실제보다 커 있어도 답은 틀리지 않는다
처음 더 길어진 순간의 창이 그 길이의 가장 앞 구간이다. 오른쪽 끝·왼쪽 끝이 앞으로만 가서 O(N), 마지막 다시 세기도 O(N)
'-' 줄은 개수에 넣지 않아 주인공이 될 수 없고, 늘 끼어든 줄로 센다
''',
    gen=r'''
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
''',
    read='(int(t[0]), [p[1] for p in map(str.split, L[1:]) if len(p) >= 2])', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x): return _s(x).split()[0]
''')


fn(b, 'two_windows', '겹치지 않는 두 팀의 점검 창 고르기', 'a, b, load',
    r'''
분마다 받은 요청 수가 `load` 에 차례로 들어 있습니다. 수집이 빠진 분은 `None` 입니다. A 팀은 연속 `a` 분, B 팀은 연속 `b` 분 동안 점검하려고 합니다.

두 점검 시간은 **겹치면 안 되고**(맞닿는 것은 괜찮습니다), 어느 팀이 앞이어도 됩니다. 수집이 빠진 분이 든 시간은 고를 수 없습니다. 두 점검 시간에 든 **요청 수 합의 최솟값**을 반환하세요. 고를 수 없으면 `-1` 입니다.
''', r'''
1 ≤ `a`, `b`
0 ≤ `load` 의 길이 ≤ 300,000
''',
    [(3, 2, [6, 1, 1, 2, 9, None, 0, 0, 1, 7, 3]),
     (2, 2, [1, 1, 1])],
    ['인덱스로 봅니다.\n\n- A 를 6~8분에: 0 + 0 + 1 = 1\n- B 를 1~2분에: 1 + 1 = 2\n\n합은 **3** 입니다. A 를 1~3분에 두면 4 라서, B 를 6~7분(0)에 두어도 4 입니다.',
     '겹치지 않게 넷이 필요한데 세 분뿐입니다. 답은 **-1** 입니다.'],
    '먼저 `a` 분 합과 `b` 분 합을 시작 분마다 한 번 밀기로 구하세요(빠진 분 수도 같이 셉니다). 그다음 A 가 앞인 경우, B 의 시작을 왼쪽부터 옮기며 "그 앞에 들어가는 A 합 중 가장 작은 것"을 들고 가면 다시 찾을 필요가 없습니다. B 가 앞인 경우도 똑같이 한 번 더 훑습니다.',
    r'''
INF = float('inf')

def window_sums(load, w):               # 시작 분마다 w분의 합. 빠진 분이 끼면 INF
    out = []
    total = missing = 0
    for i, x in enumerate(load):
        total += x or 0
        missing += x is None
        if i >= w:
            total -= load[i - w] or 0
            missing -= load[i - w] is None
        if i >= w - 1:
            out.append(INF if missing else total)
    return out

def best(first, w, second):             # first 창(w분)이 앞, second 창이 뒤
    low = answer = INF
    for j in range(w, len(second)):
        low = min(low, first[j - w])    # j 전에 끝나는 앞 창 중 가장 작은 합
        answer = min(answer, low + second[j])
    return answer

def solution(a, b, load):
    A, B = window_sums(load, a), window_sums(load, b)
    answer = min(best(A, a, B), best(B, b, A))
    return -1 if answer == INF else answer
''', r'''
창 합 두 번 O(N) + 순서마다 한 번 훑기 O(N). 앞쪽 최솟값은 더 작을 때만(<) 바꿔 같은 합이면 이른 시작이 남는다
B 시작 j 를 고정하면 A 쪽은 가장 작은 합이 늘 이득이라, 같은 합이 여럿일 때만 이른 시작을 고르면 (합, A, B) 순서의 가장 작은 답이 된다
한 순서(A 가 앞)만 보면 B 창이 앞에 와야 하는 답을 놓친다
''',
    gen=r'''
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
''',
    read='(int(t[0]), int(t[1]), [None if x == "-" else int(x) for x in (L[1].split() if len(L) > 1 else [])])', show='"불가" if r == -1 else str(r)',
    brute=r'''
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
_s = solve
def solve(x): return _s(x).split()[0]
''')

if __name__ == '__main__':
    preview(b)
