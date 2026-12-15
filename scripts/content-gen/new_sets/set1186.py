import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1186: 알고리즘 단원 134(투 포인터와 윈도우) 실습 세트 3 — 1172 뒤(display 106). 코드 실습만 4개(퀴즈 없음, 1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습 세트 '3' 이라 입력을 실제 로그·방화벽 규칙·지표·VM 목록에 가깝게 두고, 문제마다 규칙 2~3개를 함께 지키게 했다.
# 겹침: 1158 은 가장 몰린 5분·오류 3번 이하 최장 구간(터미널), 1159 는 연속 K 분 합 최대·사용자별 처리율 제한·모든 노드가 보고한 최단 구간·차이가 D 이하인 쌍,
#   1172 는 이동 평균 경보(분마다 고정 K 개의 합)·예산 안의 조합 수·합이 B 이하인 묶음 수·합이 S 이상인 최단 구간, 1178 은 사용자 K 명 이하 최장·두 로그 시각 짝짓기·자정 넘는 창,
#   1161(단원 135) window_max 는 고정 K 개의 최댓값(덱 하나), 1181 order 카드 '두 사람의 공통 빈 시간'은 두 구간 목록의 교집합, 1165 first_free 는 모두가 비는 첫 시간.
#   여기서는
#   - err_alert: 시각이 불규칙한 접근 로그에서 최근 W 초(시간 창, 줄 수가 변함)의 5xx 비율로 켜는 기준·끄는 기준이 다른 경보, 표본 M 줄 미만이면 판정 보류, 같은 초는 마지막 줄 뒤에 판정.
#     ma_alert(고정 K 개 합, 기준 하나)와 달리 창 크기가 시각으로 정해지고 비율·두 기준·최소 표본을 함께 지켜야 한다.
#   - fw_allow: 허용 대역에서 차단 대역을 뺀 남은 조각(두 정렬 구간 목록을 포인터 둘로 훑는 차집합, IP 변환·단일 주소 표기). 교집합(1181 카드)과 다른 셈이다.
#   - stable_span: 최댓값-최솟값이 D 이하인 가장 긴 구간(가변 윈도에서 최댓값 덱·최솟값 덱을 함께). 1161 은 고정 윈도 최댓값만.
#   - vm_pack: 호스트 하나에 VM 두 개까지·메모리 합 한도로 필요한 최소 호스트 수(정렬 후 양 끝에서 좁히는 짝짓기, 한도 초과 VM 따로 셈).
#     budget_pairs(조합 '수' 세기)와 포인터 움직임은 닮았지만 묻는 것이 짝을 '고르는' 탐욕이다.
#   후보였던 '필요한 이벤트 종류를 모두 담은 최단 구간'은 1159 shortest_cover, '지연 허용 안의 중복 제거'는 해시(1151 dedup·1175 recent_unique)와 같아 버렸다.
# 큰 입력 실측(2026-12-15, etude-linux 이미지 python 3.10, --cpus=1, 한도 3초, 다른 작업이 적을 때 real 기준)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력(20만 줄, 창 하나에 약 1.6만 줄) 약 0.28초, 초마다 창 안의 줄을 다시 세는 풀이는 timeout 30(30초에도 안 끝남). 큰 입력 답 6줄(ON·OFF 세 번씩)
ERR = Lab('err_alert', r'''
import random
from collections import deque
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    w, m, pon, poff = map(int, ls[0].split())
    recs = []
    for l in ls[1:]:
        t, _, code = l.split()
        recs.append((int(t), 500 <= int(code) <= 599))
    q, errs, on, out = deque(), 0, False, []
    for i, (t, e) in enumerate(recs):
        q.append((t, e))
        errs += e
        if i + 1 < len(recs) and recs[i + 1][0] == t:
            continue
        while q[0][0] <= t - w:
            errs -= q.popleft()[1]
        c = len(q)
        if c >= m:
            if not on and errs * 100 >= pon * c:
                on = True
                out.append(f'{t} ON')
            elif on and errs * 100 < poff * c:
                on = False
                out.append(f'{t} OFF')
    return '\n'.join(out)
PATHS = ['/login', '/api/orders', '/api/users', '/static/app.js', '/health']
def gen(r, n, w, m, pon, poff, gap, rates, block):
    out, t, k, left = [f'{w} {m} {pon} {poff}'], 0, 0, block
    for _ in range(n):
        t += r.randint(0, gap)
        left -= 1
        if left == 0:
            k, left = (k + 1) % len(rates), block
        code = r.choice([500, 502, 503, 504]) if r.random() < rates[k] else r.choice([200, 200, 200, 204, 301, 404, 404, 600])
        out.append(f'{t} {r.choice(PATHS)} {code}')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11861)
    cs = ['5 1 50 20\n', '5 1 50 20\n7 /login 500\n', '5 1 50 20\n7 /login 499\n7 /login 600\n',
          '5 2 50 20\n1 /a 500\n',
          '10 2 50 50\n1 /a 500\n2 /a 200\n3 /a 200\n4 /a 500\n',
          '3 2 50 20\n1 /a 500\n1 /a 200\n4 /a 200\n4 /a 200\n4 /a 200\n4 /a 200\n4 /a 200\n',
          '4 2 60 30\n1 /a 503\n2 /a 503\n5 /a 200\n6 /a 200\n6 /a 200\n6 /a 200\n',
          '10 3 50 20\n5 /a 500\n5 /a 500\n5 /a 200\n5 /a 200\n5 /a 200\n5 /a 200\n',
          '2 1 100 100\n1 /a 500\n2 /a 200\n3 /a 500\n3 /a 500\n4 /a 200\n',
          '10 2 50 20\n1 /a 500\n2 /a 200\n3 /a 200\n4 /a 200\n5 /a 200\n6 /a 200\n',
          '5 3 50 20\n1 /a 500\n2 /a 500\n3 /a 200\n9 /a 200\n10 /a 500\n11 /a 200\n12 /a 200\n13 /a 200\n14 /a 200\n15 /a 200\n']
    cs += [gen(r, 60, 6, 3, 50, 20, 2, [0.1, 0.7], 12), gen(r, 3000, 50, 10, 40, 15, 2, [0.05, 0.6, 0.3], 300),
           gen(r, 2000, 10 ** 6, 1, 30, 10, 3, [0.0, 0.9], 700), gen(r, 1500, 1, 1, 50, 50, 1, [0.5], 10 ** 9)]
    return cs
def big():
    return gen(random.Random(11862), 200000, 8000, 100, 40, 15, 1, [0.05, 0.6, 0.25, 0.7, 0.1, 0.45], 18000)
''', '10 4 50 20\n1 /login 200\n2 /login 503\n3 /api 404\n3 /api 500\n5 /api 502\n6 /login 200\n8 /api 200\n9 /api 200\n11 /api 200\n14 /api 200\n15 /login 500\n16 /api 200\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(규칙 8만 줄) 약 0.4초, 허용 대역마다 차단 목록을 처음부터 훑는(지나친 차단 대역에서 멈추는) 풀이는 timeout 30(30초에도 안 끝남). 큰 입력 답 56374줄(열린 주소 75945569개)
FW = Lab('fw_allow', r'''
import random
def ip2i(s):
    a, b, c, d = map(int, s.split('.'))
    return ((a * 256 + b) * 256 + c) * 256 + d
def i2ip(x):
    return f'{x >> 24 & 255}.{x >> 16 & 255}.{x >> 8 & 255}.{x & 255}'
def solve(inp):
    al, de = [], []
    for l in inp.split('\n'):
        p = l.split()
        if len(p) != 2:
            continue
        s, _, e = p[1].partition('-')
        (al if p[0] == 'allow' else de).append((ip2i(s), ip2i(e or s)))
    al.sort()
    de.sort()
    out, j = [], 0
    for s, e in al:
        while j < len(de) and de[j][1] < s:
            j += 1
        cur, k = s, j
        while k < len(de) and de[k][0] <= e:
            if de[k][0] > cur:
                out.append((cur, de[k][0] - 1))
            cur = max(cur, de[k][1] + 1)
            k += 1
        if cur <= e:
            out.append((cur, e))
    total = sum(e - s + 1 for s, e in out)
    return '\n'.join([str(total)] + [i2ip(s) if s == e else f'{i2ip(s)}-{i2ip(e)}' for s, e in out])
def ranges(r, n, lo, gap, size, single):
    rs, cur = [], lo
    for _ in range(n):
        cur += r.randint(0, gap)
        ln = 0 if r.random() < single else r.randint(1, size)
        rs.append((cur, cur + ln))
        cur += ln + 1
    return rs
def line(kind, a, b):
    return f'{kind} {i2ip(a)}' if a == b else f'{kind} {i2ip(a)}-{i2ip(b)}'
def gen(r, n, m, lo, gap_a, size_a, gap_d, size_d, single=0.2):
    ls = [line('allow', a, b) for a, b in ranges(r, n, lo, gap_a, size_a, single)]
    ls += [line('deny', a, b) for a, b in ranges(r, m, lo, gap_d, size_d, single)]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11863)
    cs = ['', 'deny 10.0.0.0-10.0.0.255\n', 'allow 10.0.0.5\n', 'allow 10.0.0.5\ndeny 10.0.0.5\n',
          'allow 0.0.0.0-255.255.255.255\ndeny 0.0.0.0\ndeny 255.255.255.255\n',
          'allow 10.0.0.0-10.0.0.9\ndeny 10.0.0.0-10.0.0.9\n',
          'allow 10.0.0.0-10.0.0.9\ndeny 10.0.0.9-10.0.0.20\ndeny 9.255.255.250-10.0.0.0\n',
          'allow 10.0.0.0-10.0.0.255\nallow 10.0.1.0-10.0.1.255\ndeny 10.0.0.250-10.0.1.5\n',
          'deny 172.16.0.4\nallow 172.16.0.0-172.16.0.9\ndeny 172.16.0.5\ndeny 172.16.0.7-172.16.0.8\n',
          'allow 10.0.0.0-10.0.0.3\nallow 10.0.0.4-10.0.0.7\ndeny 192.168.0.0-192.168.255.255\n']
    base = ip2i('10.0.0.0')
    cs += [gen(r, 6, 6, base, 5, 8, 6, 5), gen(r, 400, 500, base, 300, 800, 200, 300),
           gen(r, 300, 50, ip2i('255.255.0.0'), 20, 50, 400, 2000, 0.5), gen(r, 1000, 1000, base, 3, 4, 3, 4, 0.4)]
    return cs
def big():
    return gen(random.Random(11864), 40000, 40000, ip2i('10.0.0.0'), 3000, 6000, 3000, 2000)
''', 'allow 10.0.0.0-10.0.0.255\ndeny 10.0.0.10-10.0.0.19\nallow 10.0.1.0-10.0.1.15\ndeny 10.0.0.200-10.0.1.3\ndeny 10.0.1.8\nallow 192.168.0.7\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.32초, 시작마다 늘려 보는 풀이와 창을 밀며 max·min 을 잘라 다시 구하는 풀이는 둘 다 timeout 30(30초에도 안 끝남). 큰 입력 답 `44804 75030`(전체도 1분 시작도 아님)
STABLE = Lab('stable_span', r'''
import random
from collections import deque
def solve(inp):
    ls = inp.split('\n')
    d = int(ls[0])
    xs = [int(x) for x in ls[1:] if x.strip()]
    mx, mn, left, best = deque(), deque(), 0, (0, 0)
    for right, x in enumerate(xs):
        while mx and xs[mx[-1]] <= x:
            mx.pop()
        mx.append(right)
        while mn and xs[mn[-1]] >= x:
            mn.pop()
        mn.append(right)
        while xs[mx[0]] - xs[mn[0]] > d:
            left += 1
            if mx[0] < left:
                mx.popleft()
            if mn[0] < left:
                mn.popleft()
        if right - left + 1 > best[0]:
            best = (right - left + 1, left + 1)
    return '0' if not xs else f'{best[0]} {best[1]}'
def gen(r, n, d, lo, hi, blk_lo, blk_hi):
    xs, base = [], r.randint(lo, hi)
    while len(xs) < n:
        base = min(hi, max(lo, base + r.randint(-3 * d, 3 * d)))
        xs += [base + r.randint(0, d) for _ in range(r.randint(blk_lo, blk_hi))]
    return f'{d}\n' + ''.join(f'{x}\n' for x in xs[:n])
def cases():
    r = random.Random(11865)
    cs = ['5\n', '5\n100\n', '0\n7\n7\n7\n', '0\n7\n8\n8\n9\n9\n', '3\n10\n13\n10\n14\n11\n12\n', '2\n5\n1\n5\n1\n',
          '10\n50\n60\n40\n50\n55\n45\n52\n', '4\n9\n5\n9\n5\n1\n5\n1\n5\n']
    cs += [gen(r, 40, 5, 0, 60, 1, 8), gen(r, 3000, 20, 100, 900, 50, 400), '0\n' + ''.join(f'{r.randint(0, 2)}\n' for _ in range(300)),
           gen(r, 1500, 1000, 0, 10 ** 6, 100, 900), '7\n' + ''.join(f'{r.randint(0, 7)}\n' for _ in range(500))]
    return cs
def big():
    return gen(random.Random(11869), 300000, 50, 100, 2000, 15000, 45000)
''', '5\n120\n118\n123\n121\n140\n138\n142\n137\n139\n160\n', big_limit=3)

# 실측: 바른 풀이 큰 입력(VM 60만 개) 약 0.4초, 가벼운 쪽을 리스트 앞에서 pop(0) 하는 풀이 약 26초, 무거운 VM 마다 bisect 로 짝을 찾아 리스트에서 지우는 풀이 약 26초(둘 다 memmove 라 N 을 60만으로 키움). 큰 입력 답 `294321 11776`
VM = Lab('vm_pack', r'''
import random
def solve(inp):
    ls = inp.split('\n') + ['']
    c = int(ls[0])
    xs = sorted(int(x) for x in ls[1].split())
    over = sum(1 for x in xs if x > c)
    xs = xs[:len(xs) - over]
    i, j, hosts = 0, len(xs) - 1, 0
    while i <= j:
        if i < j and xs[i] + xs[j] <= c:
            i += 1
        j -= 1
        hosts += 1
    return f'{hosts} {over}'
def gen(r, n, c, lo, hi):
    return f'{c}\n' + ' '.join(str(r.randint(lo, hi)) for _ in range(n)) + '\n'
def cases():
    r = random.Random(11867)
    cs = ['64\n\n', '64\n65\n', '64\n64\n', '64\n32 32\n', '64\n32 33\n', '64\n10 10 10 10\n', '64\n70 80 10\n',
          '100\n60 60 60 40 40 40\n', '100\n90 10 90 10 50\n', '100\n1 2 3 99 98 97\n']
    cs += [gen(r, 30, 100, 1, 120), gen(r, 3000, 10 ** 6, 1, 10 ** 6), gen(r, 2000, 512, 200, 400), gen(r, 2001, 1000, 400, 600)]
    return cs
def big():
    return gen(random.Random(11868), 600000, 10 ** 6, 1, 1020000)
''', '100\n70 20 50 40 30 120 90 60\n', big_limit=3)

b = SetBuilder(1186, '윈도우로 풀기 3: 오류율 경보, 허용 대역에서 차단 빼기, 흔들림이 작은 가장 긴 구간, VM 두 개씩 싣기',
               '편집기에 파이썬 코드를 써서 실제 로그·방화벽 규칙·지표·VM 목록을 한 번에 훑는 프로그램을 씁니다. 최근 W 초 오류율로 켜지고 꺼지는 경보, '
               '허용 대역에서 차단 대역을 뺀 남은 주소, 최댓값과 최솟값 차이가 D 이하인 가장 긴 구간, 호스트 하나에 VM 두 개까지 실을 때 필요한 최소 호스트 수를 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 134, 106, '🧮',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: ipaddress", "url": "https://docs.python.org/3/library/ipaddress.html"}], 1186)
b.use_case = '오류율 경보, 방화벽 규칙 정리, 지표 안정 구간 찾기, VM 배치처럼 규칙이 여럿인 실무 계산을 데이터가 수십만 줄이어도 한 번 훑는 시간에 낼 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


ERR_SOL = r'''import sys
from collections import deque

lines = [l for l in sys.stdin.read().split('\n') if l.strip()]
w, m, p_on, p_off = map(int, lines[0].split())
logs = []
for l in lines[1:]:
    t, path, code = l.split()
    logs.append((int(t), 500 <= int(code) <= 599))

window = deque()
errors = 0
on = False
out = []
for i, (t, is_err) in enumerate(logs):
    window.append((t, is_err))
    errors += is_err
    if i + 1 < len(logs) and logs[i + 1][0] == t:
        continue
    while window[0][0] <= t - w:
        errors -= window.popleft()[1]
    n = len(window)
    if n < m:
        continue
    if not on and errors * 100 >= p_on * n:
        on = True
        out.append(f'{t} ON')
    elif on and errors * 100 < p_off * n:
        on = False
        out.append(f'{t} OFF')
print('\n'.join(out))'''

lab(ERR, '최근 W 초 오류율로 켜지고 꺼지는 경보',
    '`err_alert.py` 의 입력 첫 줄은 `W M 켜기% 끄기%`(끄기% ≤ 켜기%), 다음 줄부터 접근 로그 `초 경로 상태코드` 입니다(초는 줄 순서대로 같거나 커지고, 한 초에 여러 줄이 있을 수 있음). '
    '로그에 나온 초 t 마다 **그 초의 마지막 줄까지 읽은 뒤** 한 번 판정합니다. 판정 창은 `t - W < 초 ≤ t` 인 줄들이고, 상태코드가 500~599 인 줄이 오류입니다.\n\n'
    '- 창의 줄 수가 M 보다 적으면 표본이 모자라 상태를 바꾸지 않습니다.\n'
    '- 꺼져 있을 때 오류 비율이 켜기% **이상**이면 켜지고, 켜져 있을 때 오류 비율이 끄기% **미만**이면 꺼집니다(그 사이면 지금 상태 유지).\n\n'
    '처음에는 꺼져 있습니다. 상태가 바뀐 초만 `초 ON` 또는 `초 OFF` 로 한 줄씩 출력하세요(바뀐 적이 없으면 아무것도 출력하지 않습니다).\n\n'
    '예시 입력(W=10, M=4, 켜기 50%, 끄기 20%)의 답은 `3 ON`, `14 OFF` 입니다(3초 창은 1~3초 4줄 중 오류 2줄로 50%. 11초 창은 8줄 중 3줄 37.5% 라 켜진 채, 14초 창은 5~14초 6줄 중 1줄이라 20% 미만).',
    '줄들을 시각 순으로 큐에 넣고 오류 수를 함께 들고 다니세요. 판정할 때 창보다 오래된 줄(`초 ≤ t - W`)을 앞에서 빼며 오류 수도 줄이면, 줄 하나가 한 번 들어오고 한 번 나가 전체가 한 번 훑기입니다. '
    '비율은 나누지 않고 `오류 × 100 ≥ 켜기% × 줄 수` 처럼 곱해서 비교합니다. 같은 초의 줄이 더 남았으면 판정을 미루세요. 초마다 창 안의 줄을 다시 세면 큰 입력(20만 줄, 창 하나에 1만 줄 넘게)에서 시간이 모자랍니다.',
    "cat > /root/algo/err_alert.py <<'EOF'\n" + ERR_SOL + "\nEOF\n"
    "python3 /root/algo/err_alert.py < /root/algo/err_alert_example.txt\n\n"
    "# 줄 하나가 큐에 한 번 들어오고 한 번 나가 전체 O(N). 창 크기가 줄 수가 아니라 시각으로 정해져서 빼는 개수가 판정마다 다르다\n"
    "# 켜는 기준과 끄는 기준을 다르게 두면(히스테리시스) 비율이 기준 근처에서 오르내릴 때 경보가 깜빡이지 않는다. 최소 표본 M 은 새벽처럼 요청이 적을 때 한두 줄 오류로 경보가 켜지는 것을 막는다")

FW_SOL = r'''import sys

def to_int(s):
    a, b, c, d = map(int, s.split('.'))
    return (a << 24) | (b << 16) | (c << 8) | d

def to_ip(x):
    return '.'.join(str(x >> sh & 255) for sh in (24, 16, 8, 0))

allow, deny = [], []
for line in sys.stdin.read().split('\n'):
    parts = line.split()
    if len(parts) != 2:
        continue
    kind, rng = parts
    lo, _, hi = rng.partition('-')
    item = (to_int(lo), to_int(hi) if hi else to_int(lo))
    if kind == 'allow':
        allow.append(item)
    else:
        deny.append(item)
allow.sort()
deny.sort()

pieces = []
j = 0
for s, e in allow:
    while j < len(deny) and deny[j][1] < s:
        j += 1
    cur = s
    k = j
    while k < len(deny) and deny[k][0] <= e:
        if deny[k][0] > cur:
            pieces.append((cur, deny[k][0] - 1))
        cur = max(cur, deny[k][1] + 1)
        k += 1
    if cur <= e:
        pieces.append((cur, e))

print(sum(e - s + 1 for s, e in pieces))
for s, e in pieces:
    print(to_ip(s) if s == e else f'{to_ip(s)}-{to_ip(e)}')'''

lab(FW, '허용 대역에서 차단 대역을 뺀 남은 주소',
    '`fw_allow.py` 의 입력은 방화벽 규칙 줄들입니다. 한 줄은 `allow 대역` 또는 `deny 대역` 이고, 대역은 `시작IP-끝IP`(양 끝 포함) 또는 주소 하나 `IP` 입니다. '
    '규칙 줄은 종류가 섞여 아무 순서로나 나오고, **같은 종류끼리는 겹치지 않습니다**(allow 와 deny 는 서로 겹칠 수 있음).\n\n'
    'allow 대역에 들면서 어떤 deny 대역에도 들지 않는 주소가 실제로 열린 주소입니다. 첫 줄에 **열린 주소의 개수**, 다음 줄부터 열린 주소를 allow 대역마다 끊긴 조각으로 나눠 '
    '**시작 주소 순으로** 출력하세요. 조각은 `시작IP-끝IP`, 주소가 하나뿐이면 `IP` 로 씁니다. 서로 다른 allow 대역에서 나온 조각은 맞닿아도 합치지 않습니다.\n\n'
    '예시 입력의 답은 첫 줄 `202` 입니다(10.0.0.0/24 에서 .10~.19 와 .200~ 를 빼 10+180 개, 10.0.1.0~.15 에서 .0~.3 과 .8 을 빼 4+7 개, 192.168.0.7 하나).',
    'IP 를 32비트 정수로 바꾸면 대역은 정수 구간입니다. allow 와 deny 를 각각 시작 순으로 정렬하고 deny 쪽 포인터를 하나 두세요. allow 대역마다, 이미 끝난 deny 는 포인터를 넘겨 다시 보지 않고 '
    '이 대역과 겹치는 deny 만 차례로 보며 그 앞의 빈 부분을 조각으로 내보내면 됩니다. 한 deny 가 allow 둘에 걸칠 수 있으니 포인터는 겹치기 시작한 곳에 두고 안쪽은 따로 훑습니다. '
    'allow 대역마다 deny 목록을 처음부터 보거나 주소를 하나씩 집합에 넣으면 큰 입력(규칙 8만 줄, 대역 하나에 주소 수천 개)에서 시간이 모자랍니다.',
    "cat > /root/algo/fw_allow.py <<'EOF'\n" + FW_SOL + "\nEOF\n"
    "python3 /root/algo/fw_allow.py < /root/algo/fw_allow_example.txt\n\n"
    "# 정렬 O((N + M) log) 뒤 두 목록을 한 번씩 훑는다. allow 둘에 걸친 deny 하나는 안쪽 반복에서 두 번 보일 뿐이라(같은 종류끼리 안 겹침) 전체는 O(N + M)\n"
    "# 교집합(두 사람의 공통 빈 시간)은 겹치는 부분을 내보내고, 차집합은 겹치는 deny 사이의 빈 부분을 내보낸다. 실제 운영에서는 ipaddress 모듈의 address_exclude 로 CIDR 단위 결과를 낼 수도 있다")

STABLE_SOL = r'''import sys
from collections import deque

lines = sys.stdin.read().split('\n')
d = int(lines[0])
xs = [int(x) for x in lines[1:] if x.strip()]

big = deque()    # 값이 줄어드는 순서로 위치를 둔다. 맨 앞이 창의 최댓값
small = deque()  # 값이 늘어나는 순서로 위치를 둔다. 맨 앞이 창의 최솟값
left = 0
best_len, best_start = 0, 0
for right, x in enumerate(xs):
    while big and xs[big[-1]] <= x:
        big.pop()
    big.append(right)
    while small and xs[small[-1]] >= x:
        small.pop()
    small.append(right)
    while xs[big[0]] - xs[small[0]] > d:
        left += 1
        if big[0] < left:
            big.popleft()
        if small[0] < left:
            small.popleft()
    if right - left + 1 > best_len:
        best_len, best_start = right - left + 1, left + 1
print(f'{best_len} {best_start}' if xs else 0)'''

lab(STABLE, '응답 시간 흔들림이 D 이하로 유지된 가장 긴 구간',
    '`stable_span.py` 의 입력 첫 줄은 D(0 이상의 정수), 다음 줄부터 1분부터 차례로 분마다의 p50 응답 시간(ms, 정수)입니다. '
    '연속 구간 안의 **가장 큰 값과 가장 작은 값의 차이가 D 이하**이면 안정 구간입니다. 가장 긴 안정 구간을 찾아 `길이 시작분` 을 출력하세요. '
    '시작분은 1부터 셉니다. 가장 긴 구간이 여럿이면 **가장 이른 시작**, 값이 하나도 없으면 `0` 입니다.\n\n'
    '예시 입력(D=5)의 답은 `5 5` 입니다(5~9분 140·138·142·137·139 는 차이 5. 1~4분은 차이 5 지만 4분뿐이고, 5~10분은 160 이 들어와 깨진다).',
    '오른쪽 끝을 늘리며, 조건(최댓값 - 최솟값 ≤ D)이 깨지는 동안 왼쪽 끝을 당기세요. 문제는 왼쪽이 빠질 때 창의 최댓값·최솟값을 빨리 아는 것입니다. '
    '최댓값 쪽은 "뒤에 더 큰 값이 들어오면 앞의 작은 값은 다시 최댓값이 될 일이 없다"는 점을 이용해 값이 줄어드는 순서로 위치만 남기고, 최솟값 쪽도 거꾸로 하나 더 두면 둘 다 맨 앞이 답입니다. '
    '창을 밀 때마다 max·min 을 다시 구하거나 시작마다 늘려 보면 안정 구간이 수만 분인 큰 입력(30만 분)에서 시간이 모자랍니다.',
    "cat > /root/algo/stable_span.py <<'EOF'\n" + STABLE_SOL + "\nEOF\n"
    "python3 /root/algo/stable_span.py < /root/algo/stable_span_example.txt\n\n"
    "# 위치 하나가 두 덱에 한 번씩 들어오고 한 번씩 나가며, 왼쪽 끝도 앞으로만 움직여 전체 O(N)\n"
    "# 덱에는 값이 아니라 위치를 넣어야 '창 밖으로 나갔는지'를 알 수 있다. 같은 값이 여럿이어도 위치로 구분된다\n"
    "# 평균이나 표준편차가 아니라 폭(최댓값-최솟값)을 보는 것은 '이 구간 내내 응답이 몇 ms 안에서만 움직였다'를 보장하고 싶을 때다")

VM_SOL = r'''import sys

lines = sys.stdin.read().split('\n') + ['']
cap = int(lines[0])
vms = sorted(int(x) for x in lines[1].split())
too_big = sum(1 for x in vms if x > cap)
vms = vms[:len(vms) - too_big]

lo, hi = 0, len(vms) - 1
hosts = 0
while lo <= hi:
    if lo < hi and vms[lo] + vms[hi] <= cap:
        lo += 1  # 가장 가벼운 VM 이 가장 무거운 VM 과 함께 탄다
    hi -= 1      # 가장 무거운 VM 은 어쨌든 이 호스트에 탄다
    hosts += 1
print(hosts, too_big)'''

lab(VM, 'VM 을 호스트 하나에 두 개까지 실을 때 필요한 호스트 수',
    '`vm_pack.py` 의 입력 첫 줄은 호스트 하나의 메모리 C(MB), 둘째 줄은 올릴 VM 들의 메모리(MB, 공백으로 나뉜 양의 정수, 정렬 안 됨, 비어 있을 수 있음)입니다. '
    '호스트 하나에는 VM 을 **두 개까지** 올릴 수 있고, 올린 VM 들의 메모리 합이 C 이하여야 합니다. 메모리가 C 보다 큰 VM 은 어느 호스트에도 못 올리니 따로 셉니다.\n\n'
    '올릴 수 있는 VM 을 모두 올리는 데 필요한 **가장 적은 호스트 수**와 **못 올리는 VM 수**를 `호스트수 못올림수` 로 출력하세요.\n\n'
    '예시 입력(C=100)의 답은 `4 1` 입니다(120 은 못 올림. 90 은 혼자, 70+20, 60+30, 50+40 으로 4대).',
    '메모리 순으로 정렬하고 양 끝에 포인터를 두세요. 가장 무거운 VM 은 어차피 호스트 하나를 씁니다. 그 짝으로 가장 가벼운 VM 이 들어가면 함께 태우고, 안 들어가면 다른 누구도 안 들어가니 혼자 태웁니다. '
    '이렇게 매번 호스트 하나를 확정하며 양 끝에서 좁혀 오면 됩니다. 가벼운 쪽을 리스트 앞에서 빼거나(`pop(0)`), 무거운 VM 마다 짝을 찾아 리스트에서 지우면 큰 입력(VM 60만 개)에서 시간이 모자랍니다.',
    "cat > /root/algo/vm_pack.py <<'EOF'\n" + VM_SOL + "\nEOF\n"
    "python3 /root/algo/vm_pack.py < /root/algo/vm_pack_example.txt\n\n"
    "# 정렬 O(N log N) + 양 끝 포인터 O(N). 리스트에서 실제로 빼지 않고 위치만 옮긴다\n"
    "# 가장 무거운 VM 과 짝이 될 수 있는 VM 이 있다면 가장 가벼운 VM 도 짝이 될 수 있다. 그 둘을 묶어도 손해가 없다는 것이 이 탐욕이 맞는 이유다\n"
    "# 한 호스트에 셋 이상 올릴 수 있으면 이 방법은 맞지 않는다(빈 패킹 문제라 빠르고 정확한 방법이 없어 근사 방법을 쓴다)")

if __name__ == '__main__':
    preview(b)
