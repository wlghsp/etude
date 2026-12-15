import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1189: 알고리즘 단원 137(구간과 탐욕) 코드 실습 3 — 1173 뒤(display 166). 코드 실습만 4개(1166 과 같은 모양), 퀴즈 없음, 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1164 는 점검 시간대 합치기·동시 접속 최대(터미널), 1165 는 시간대 합치기(한 목록, 개수 출력)·회의실 수·작업 최대로 넣기·첫 빈 시간,
#   1173 은 점검 시각 최소·당번으로 덮기·마감 있는 배포 이익(단위 시간, 이익 힙)·정족수 미달 시간, 1181 은 방 번호 배정·더하고 잘라 내는 덮인 길이(bisect)·최대 지연 줄이기.
#   여기서는 실무 규칙을 2~3개 함께 지키는 문제로,
#   - sla_breach: 서버별로 묶어 월 경계로 자르고 중복 보고를 합친 다운타임·장애 건수, 만분율 목표와 정수로 비교(합치기는 1165 와 같지만 묶기·자르기·판정이 핵심)
#   - maint_slots: 정해진 점검 슬롯에 가능 창이 있는 서버를 최대로 배정(슬롯을 시각순으로 훑으며 이미 열린 창 중 가장 먼저 닫히는 것, 끝 힙).
#     1173 deploy_deadline 은 날짜를 1일부터 채우고 이익을 비교하지만, 여기서는 창에 시작이 있고 슬롯이 띄엄띄엄 주어진다
#   - cidr_merge: CIDR 를 정수 구간으로 바꿔 합친 뒤 정렬 경계에 맞는 가장 큰 블록부터 잘라 최소 CIDR 목록으로 되돌리기(1157 ip_owner 는 IP 하나의 대역 찾기,
#     같은 묶음 1186 fw_allow 는 허용-차단 차집합을 범위로 내므로 소재를 방화벽이 아닌 VPN 경로 요약으로 두고, 핵심은 합친 범위를 정렬된 블록으로 나누는 탐욕)
#   - ess_cost: 시간별 요금이 다를 때 용량 C 배터리로 전기 비용 최소(더 싼 값이 나오면 비싼 저장분을 산 적 없는 것으로 되돌리는 탐욕, 덱)
#   를 다룬다. 같은 묶음 1182~1188 의 실습 이름을 마지막에 대조했다(1186 vm_pack 은 두 개까지 짝짓기라 축전지 덱 탐욕과 다름, 1182 cron_gaps 는 원 위 간격).
# 큰 입력 실측(2026-12-15, etude-linux 이미지 python 3.10, --cpus=1, 한도 3초)은 각 Lab 주석. 작은 입력은 기준 풀이를 전수·완전 탐색(이분 매칭, 잔량 DP, 초 단위 집합, ipaddress)과 수천 번 대조했다.

# 실측: 바른 풀이 큰 입력 0.18초(기록 약 8.8만, 서버 24), 정렬 없이 기록마다 그 서버의 장애 목록 전체와 견주어 합치는 풀이 약 30초,
#   밀리초 시각을 집합에 넣는 풀이는 메모리가 넘쳐 죽음(timeout 40 안에)
SLA = Lab('sla_breach', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    M0, M1, G = map(int, ls[0].split())
    L = M1 - M0
    by = {}
    for x in ls[1:]:
        p = x.split()
        if not p: continue
        s, e = max(int(p[1]), M0), min(int(p[2]), M1)
        if s < e: by.setdefault(p[0], []).append((s, e))
    res = []
    for name, iv in by.items():
        iv.sort()
        down = cnt = 0
        cs = ce = None
        for s, e in iv:
            if ce is None or s > ce:
                if ce is not None: down += ce - cs
                cs, ce = s, e; cnt += 1
            elif e > ce: ce = e
        down += ce - cs
        if (L - down) * 10000 < G * L: res.append((-down, name, cnt))
    res.sort()
    return '\n'.join(f'{n} {-d} {c}' for d, n, c in res) or 'OK'
def gen(r, M0, L, servers, maxinc, maxlen, reports, jitter):
    rows = []
    names = [f'{r.choice(["web", "api", "db", "cache", "mq"])}-{k:02d}' for k in range(servers)]
    for nm in names:
        for _ in range(r.choice([0, 0, 1, 2, r.randint(1, maxinc), r.randint(maxinc // 2, maxinc)])):
            s = M0 + r.randint(-maxlen, L); e = s + r.randint(1, maxlen)
            for _ in range(r.randint(1, reports)):
                a = s + r.randint(-jitter, jitter); b = e + r.randint(-jitter, jitter)
                if a < b: rows.append(f'{nm} {a} {b}')
    r.shuffle(rows)
    return rows
def cases():
    r = random.Random(11891)
    cs = ['0 1000 9900\n', '0 1000 10000\nweb-1 5 6\n', '0 1000 9900\nweb-1 0 10\n', '0 1000 9900\nweb-1 0 11\n',
          '0 1000 9900\nweb-1 0 6\nweb-1 6 11\n', '0 1000 9900\nweb-1 0 6\nweb-1 7 12\n', '100 200 9000\nweb-1 0 100\nweb-1 200 300\n',
          '100 200 9000\nweb-1 50 120\nweb-1 190 400\n', '0 100 9500\nb 1 4\na 10 13\nb 3 4\na 11 12\nc 50 51\n',
          '0 100 9900\nx 0 100\nx 10 20\nx 20 30\ny -10 0\n']
    for M0, L, sv, inc, ml, rep, jit, g in [(1000, 5000, 6, 4, 60, 3, 5, 9900), (10 ** 12, 2592000000, 30, 40, 1800000, 20, 60000, 9990)]:
        cs.append(f'{M0} {M0 + L} {g}\n' + '\n'.join(gen(r, M0, L, sv, inc, ml, rep, jit)) + '\n')
    return cs
def big():
    r = random.Random(11892)
    M0 = 1764547200000
    rows = gen(r, M0, 2592000000, 24, 3000, 120000, 8, 3000)
    return f'{M0} {M0 + 2592000000} 9990\n' + '\n'.join(rows) + '\n'
''', '0 1000 9900\nweb-1 100 104\nweb-1 102 108\nweb-2 -5 3\nweb-2 3 6\nweb-2 990 1010\ndb-1 200 205\ndb-1 300 305\napi-1 1000 1200\nweb-1 500 512\n',
    big_limit=3)

# 실측: 바른 풀이 큰 입력 0.29초(슬롯 10만, 서버 12만, 답 7만 6천 남짓), 슬롯마다 서버 전체를 훑어 가장 먼저 닫히는 서버를 고르는 풀이 timeout 40
SLOT = Lab('maint_slots', r'''
import random, heapq
def solve(inp):
    ls = inp.split('\n')
    slots = sorted(map(int, ls[0].split()))
    iv = sorted(tuple(map(int, x.split()[1:])) for x in ls[1:] if x.strip())
    h, i, cnt = [], 0, 0
    for t in slots:
        while i < len(iv) and iv[i][0] <= t:
            heapq.heappush(h, iv[i][1]); i += 1
        while h and h[0] < t: heapq.heappop(h)
        if h:
            heapq.heappop(h); cnt += 1
    return str(cnt)
def gen(r, nslot, nsrv, T, wmin, wmax):
    slots = [r.randint(0, T) for _ in range(nslot)]
    rows = []
    for k in range(nsrv):
        s = r.randint(-wmin, T); rows.append(f'srv{k:06d} {s} {s + r.randint(wmin, wmax)}')
    return ' '.join(map(str, slots)) + '\n' + '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11893)
    cs = ['\n', '\na 1 5\n', '3\n', '3\na 1 5\n', '3\na 3 3\n', '3\na 4 9\n', '3\na 0 2\n', '5 5\na 1 9\nb 5 5\n',
          '1 2\na 1 2\nb 1 1\n', '2 1\na 1 5\nb 1 1\nc 2 2\n', '1 2 3\na 0 9\nb 1 1\nc 2 2\nd 3 3\n', '4 1 7\na 1 7\nb 1 4\nc 4 4\nd 7 9\n']
    cs += [gen(r, 10, 12, 30, 0, 8), gen(r, 40, 30, 100, 1, 20), gen(r, 3000, 2500, 10 ** 5, 10, 300)]
    return cs
def big():
    return gen(random.Random(11894), 100000, 120000, 10 ** 7, 50, 400)
''', '2 4 5 9\nweb-a 1 4\nweb-b 2 2\ndb-a 3 6\ndb-b 4 4\nmq-a 6 8\napi-a 0 9\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.09초(대역 2만 4천, 결과 2만 2천 줄), 겹치는 대역을 찾아 합치기를 바뀌지 않을 때까지 되풀이하는 풀이 약 44초.
#   표준 ipaddress.collapse_addresses 풀이는 0.54초로 통과(허용. 12만 줄에서는 3.3초라 한도와 가까워 크기를 줄였다)
CIDR = Lab('cidr_merge', r'''
import random
def solve(inp):
    iv = []
    for x in inp.split('\n'):
        x = x.strip()
        if not x: continue
        a, p = x.split('/')
        v = 0
        for o in a.split('.'): v = v * 256 + int(o)
        size = 1 << (32 - int(p))
        v -= v % size
        iv.append((v, v + size))
    iv.sort()
    mg = []
    for s, e in iv:
        if mg and s <= mg[-1][1]:
            if e > mg[-1][1]: mg[-1][1] = e
        else: mg.append([s, e])
    out = []
    for s, e in mg:
        while s < e:
            size = s & -s if s else 1 << 32
            while size > e - s: size >>= 1
            out.append('%d.%d.%d.%d/%d' % (s >> 24, (s >> 16) & 255, (s >> 8) & 255, s & 255, 33 - size.bit_length()))
            s += size
    return '\n'.join(out)
def ip(v):
    return '%d.%d.%d.%d' % (v >> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255)
def gen(r, n, base, span, pmin, pmax, host):
    rows = []
    for _ in range(n):
        p = r.randint(pmin, pmax); v = base + r.randrange(span)
        if not host or r.random() < 0.7: v -= v % (1 << (32 - p))
        rows.append(f'{ip(v)}/{p}')
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11895)
    cs = ['', '10.0.0.0/8\n', '10.1.2.3/32\n', '10.1.2.3/24\n', '0.0.0.0/0\n10.0.0.0/8\n', '10.0.0.0/25\n10.0.0.128/25\n',
          '10.0.0.128/25\n10.0.1.0/25\n', '10.0.0.1/32\n10.0.0.2/32\n', '10.0.0.0/32\n10.0.0.1/32\n10.0.0.2/31\n',
          '255.255.255.255/32\n255.255.255.254/32\n', '9.0.0.0/8\n10.0.0.0/8\n100.0.0.0/8\n', '192.168.1.77/16\n192.168.0.0/24\n']
    cs += [gen(r, 20, 167772160, 4096, 22, 32, True), gen(r, 300, 167772160, 1 << 20, 16, 32, True), gen(r, 3000, 0, 1 << 32, 8, 32, True)]
    return cs
def big():
    r = random.Random(11896)
    return gen(r, 12000, 167772160, 1 << 26, 22, 32, True) + gen(r, 12000, 2886729728, 1 << 22, 24, 32, True)
''', '10.0.0.0/25\n10.0.0.128/25\n10.0.1.7/24\n192.168.0.0/16\n192.168.10.0/24\n172.16.0.0/31\n172.16.0.2/32\n9.255.255.0/24\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.50초(시간 20만, C 10만), 축전지 잔량마다 최소 비용을 들고 가는 표 계산 O(T·C) 는 timeout 40
ESS = Lab('ess_cost', r'''
import random
from collections import deque
def solve(inp):
    ls = inp.split('\n')
    C = int(ls[0])
    dq, tot, cost = deque(), 0, 0
    for x in ls[1:]:
        if not x.strip(): continue
        p, need = map(int, x.split())
        while dq and dq[-1][0] > p:
            tot -= dq.pop()[1]
        add = C + need - tot
        if add > 0:
            dq.append([p, add]); tot += add
        r = need
        while r:
            lot = dq[0]; take = min(r, lot[1])
            cost += take * lot[0]; lot[1] -= take; r -= take; tot -= take
            if lot[1] == 0: dq.popleft()
    return str(cost)
def gen(r, C, n, pmin, pmax, nmax):
    return f'{C}\n' + ''.join(f'{r.randint(pmin, pmax)} {r.randint(0, nmax)}\n' for _ in range(n))
def cases():
    r = random.Random(11897)
    cs = ['10\n', '0\n5 3\n1 4\n', '10\n5 0\n1 0\n', '10\n3 4\n', '5\n1 0\n9 5\n9 1\n', '5\n1 0\n9 6\n', '3\n4 2\n4 2\n1 2\n',
          '10\n2 1\n5 4\n3 4\n9 4\n', '1000000\n7 1\n1 0\n100 5\n']
    cs += [gen(r, r.randint(0, 6), 8, 1, 9, 4) for _ in range(6)]
    cs += [gen(r, 50, 300, 1, 100, 30), gen(r, 5000, 3000, 50, 300, 800)]
    return cs
def big():
    return gen(random.Random(11898), 100000, 200000, 50, 400, 5000)
''', '5\n5 4\n3 2\n8 6\n2 3\n9 5\n', big_limit=3)

b = SetBuilder(1189, '구간과 탐욕으로 풀기 3: SLA 미달 서버, 점검 슬롯 배정, IP 대역 정리, 축전지 전기 요금',
               '편집기에 파이썬 코드를 써서 실무 규칙이 여럿 얽힌 구간·탐욕 프로그램을 씁니다. 중복 보고된 다운타임을 월 경계로 잘라 합친 서버별 SLA 미달 판정, '
               '정해진 점검 슬롯에 서버를 가장 많이 배정하기, VPN 으로 광고할 사내 대역을 가장 짧은 CIDR 목록으로 요약하기, 시간별 요금이 다를 때 축전지로 전기 요금 최소화를 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 137, 166, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1189)
b.use_case = '가용률 보고, 점검 일정, 라우팅 대역 요약, 전기 요금처럼 구간과 용량 제한이 얽힌 운영 일을 정렬·한 번 훑기·탐욕 선택으로 수십만 건에서도 바로 처리할 수 있어요.'


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(SLA, '월간 SLA 를 못 지킨 서버',
    '`sla_breach.py` 의 입력 첫 줄은 `월시작 월끝 목표` 입니다. 관측 구간은 [월시작, 월끝) 이고(시각은 밀리초 정수), 목표는 가용률을 만분율 정수로 쓴 값입니다(`9990` 은 99.90%). '
    '다음 줄부터 모니터가 보낸 다운타임 기록 `서버 시작 끝`(구간 [시작, 끝), 시작 < 끝)이 섞인 순서로 옵니다. 모니터 여러 대가 같은 장애를 보고하므로 한 서버의 기록끼리 겹칠 수 있습니다.\n\n'
    '- 기록은 관측 구간 안에 든 부분만 셉니다(구간 앞뒤로 걸친 기록은 잘라 냅니다).\n'
    '- 서버마다 겹치거나 **맞닿은**(앞 기록의 끝 = 다음 기록의 시작) 기록은 장애 한 건으로 합칩니다. 다운타임은 장애 시간의 합(겹친 부분은 한 번만)입니다.\n'
    '- 가용률 = (구간 길이 − 다운타임) ÷ 구간 길이 이고, 이 값이 목표보다 **낮은** 서버만 목표 미달입니다(같으면 통과).\n\n'
    '목표 미달 서버를 한 줄에 `서버 다운타임 장애수` 로, 다운타임이 큰 순(같으면 서버 이름순)으로 출력하세요. 미달 서버가 없으면 `OK` 를 출력합니다.\n\n'
    '예시 입력의 답은 `web-1 20 2`, `web-2 16 2` 두 줄입니다(web-1 은 100~108 과 500~512 로 20. web-2 는 0~3 으로 잘린 기록과 3~6 이 맞닿아 한 건, 990~1000 으로 잘린 기록까지 16. '
    'db-1 은 10 이라 가용률 99.00% 로 목표와 같아 통과, api-1 은 관측 구간 밖이라 0).',
    '서버별로 기록을 모으면서 먼저 관측 구간으로 자르고(길이가 0 이하가 되면 버림), 서버마다 시작순으로 정렬해 한 번 훑으며 합치세요. 다음 기록의 시작이 지금 장애의 끝 **이하**이면 같은 장애입니다. '
    '판정은 나눗셈 대신 `(길이 − 다운타임) × 10000 < 목표 × 길이` 처럼 정수로 하면 반올림 걱정이 없습니다. '
    '시각을 하나하나 집합에 넣거나, 정렬 없이 새 기록마다 지금까지의 장애 목록 전체와 견주면 큰 입력에서 시간이 모자랍니다.',
    "cat > /root/algo/sla_breach.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nM0, M1, G = map(int, lines[0].split())\nL = M1 - M0\nby = {}\n"
    "for x in lines[1:]:\n    p = x.split()\n    if not p:\n        continue\n    s = max(int(p[1]), M0)\n    e = min(int(p[2]), M1)\n    if s < e:\n        by.setdefault(p[0], []).append((s, e))\n"
    "bad = []\nfor name, iv in by.items():\n    iv.sort()\n    down = cnt = 0\n    cs, ce = iv[0]\n    cnt = 1\n    for s, e in iv[1:]:\n        if s <= ce:\n            ce = max(ce, e)\n        else:\n"
    "            down += ce - cs\n            cs, ce = s, e\n            cnt += 1\n    down += ce - cs\n    if (L - down) * 10000 < G * L:\n        bad.append((-down, name, cnt))\n"
    "bad.sort()\nprint('\\n'.join(f'{n} {-d} {c}' for d, n, c in bad) or 'OK')\nEOF\n"
    "python3 /root/algo/sla_breach.py < /root/algo/sla_breach_example.txt\n\n"
    "# 자르기를 먼저 해야 구간 밖 기록이 장애 수에 들어가지 않고, 맞닿은 기록이 한 건이 되려면 비교가 < 가 아니라 <= 여야 한다\n"
    "# 서버마다 정렬 O(k log k) + 훑기 O(k). 가용률을 실수로 계산해 반올림하면 목표와 딱 같은 서버(예시의 db-1)를 잘못 판정할 수 있다")

lab(SLOT, '점검 슬롯에 서버 가장 많이 넣기',
    '`maint_slots.py` 의 입력 첫 줄은 점검 기사가 방문할 수 있는 슬롯 시각들(공백으로 구분한 정수, 정렬 안 됨, 같은 시각이 두 번 나오면 슬롯 두 개)이고, 비어 있을 수 있습니다. '
    '다음 줄부터 서버마다 `서버 가능시작 가능끝`(가능시작 ≤ 가능끝, 양 끝 포함)이 옵니다. 서버는 자기 가능 창 안의 슬롯에서만 점검할 수 있고, '
    '슬롯 하나에는 서버 한 대만, 서버는 한 번만 점검합니다. **점검할 수 있는 서버 수의 최댓값**을 출력하세요.\n\n'
    '예시 입력의 답은 `4` 입니다(2 에 web-b, 4 에 web-a 나 db-b, 5 에 db-a, 9 에 api-a. 창이 먼저 열린 서버부터 가장 이른 빈 슬롯에 넣으면 api-a 가 2 를 차지해 3 대뿐).',
    '슬롯을 시각순으로 보며, 이미 열린(가능시작 ≤ 슬롯) 서버들을 모아 두고 그중 **가장 먼저 닫히는** 서버에 슬롯을 주세요. 이미 닫힌(가능끝 < 슬롯) 서버는 버립니다. '
    '서버를 가능시작순으로 정렬해 두면 포인터 하나로 열린 서버를 더할 수 있고, 가장 이른 가능끝은 최소 힙으로 꺼냅니다. 슬롯마다 서버 전체를 훑어 고르면 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/maint_slots.py <<'EOF'\nimport sys, heapq\n\nlines = sys.stdin.read().split('\\n')\nslots = sorted(map(int, lines[0].split()))\n"
    "srv = sorted(tuple(map(int, x.split()[1:])) for x in lines[1:] if x.strip())\nopen_ends = []\ni = cnt = 0\n"
    "for t in slots:\n    while i < len(srv) and srv[i][0] <= t:\n        heapq.heappush(open_ends, srv[i][1])\n        i += 1\n"
    "    while open_ends and open_ends[0] < t:\n        heapq.heappop(open_ends)\n    if open_ends:\n        heapq.heappop(open_ends)\n        cnt += 1\nprint(cnt)\nEOF\n"
    "python3 /root/algo/maint_slots.py < /root/algo/maint_slots_example.txt\n\n"
    "# 지금 슬롯을 쓸 수 있는 서버 중 가장 먼저 닫히는 서버는 뒤 슬롯을 쓸 기회가 가장 적다. 그 서버에 주는 선택은 다른 어떤 배정보다 나빠지지 않는다\n"
    "# 슬롯·서버 정렬 O((S+N) log) + 힙 연산. 창이 먼저 열린 순서나 창이 짧은 순서로 고르면 틀리는 입력이 있다")

lab(CIDR, 'VPN 으로 광고할 사내 대역 요약하기',
    '`cidr_merge.py` 의 입력은 줄마다 VPN 으로 광고할 사내 IPv4 대역 `a.b.c.d/길이` 입니다. 팀마다 따로 적어 겹치는 줄, 호스트 주소를 그대로 쓴 줄이 섞여 있습니다. '
    '라우팅 테이블을 줄이려고, 같은 주소 집합을 덮는 **가장 짧은 CIDR 목록**으로 요약하려고 합니다.\n\n'
    '- 주소의 호스트 부분(길이 뒤쪽 비트)이 0 이 아니면 0 으로 보고 네트워크 주소로 씁니다(`10.0.1.7/24` 는 `10.0.1.0/24`).\n'
    '- 겹치거나 맞닿은 대역은 한 범위로 합칩니다.\n'
    '- 합친 범위를 블록 수가 가장 적도록 CIDR 블록으로 나눕니다. 블록 `x/n` 은 시작 주소 x 가 블록 크기 2^(32−n) 의 배수여야 합니다.\n\n'
    '결과 블록을 주소가 작은 것부터(숫자 크기 순서) 한 줄에 하나씩 `a.b.c.d/길이` 로 출력하세요. 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 다섯 줄입니다(두 /25 가 10.0.0.0/24 가 되고 10.0.1.7/24 는 10.0.1.0/24 라 둘이 10.0.0.0/23 하나로. 9.255.255.0/24 는 그 앞에 맞닿지만 합친 범위를 한 블록으로 쓸 수 없어 따로 남고, '
    '172.16.0.0/31 과 172.16.0.2/32 는 .3 이 없어 /30 이 못 되어 그대로. 192.168.10.0/24 는 192.168.0.0/16 안에 들어감).',
    '주소를 32비트 정수로 바꾸면 대역 하나는 `[시작, 시작 + 2^(32−길이))` 구간입니다. 시작순으로 정렬해 합친 뒤, 범위마다 앞에서부터 **놓을 수 있는 가장 큰 블록**을 잘라 내세요. '
    '시작 주소가 2^k 의 배수이고 남은 길이가 2^k 이상인 가장 큰 k 이고, 시작 주소의 가장 낮은 1 비트는 `s & -s` 로 얻습니다. 주소 문자열로 정렬하면 9.x 가 10.x 뒤로 갑니다. '
    '대역마다 다른 대역 전체와 견주어 합치면 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/cidr_merge.py <<'EOF'\nimport sys\n\ndef to_int(a):\n    v = 0\n    for o in a.split('.'):\n        v = v * 256 + int(o)\n    return v\n\n"
    "def to_str(v, n):\n    return '%d.%d.%d.%d/%d' % (v >> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255, n)\n\n"
    "iv = []\nfor x in sys.stdin.read().split('\\n'):\n    x = x.strip()\n    if not x:\n        continue\n    a, n = x.split('/')\n    size = 1 << (32 - int(n))\n    s = to_int(a) // size * size\n    iv.append((s, s + size))\niv.sort()\n"
    "merged = []\nfor s, e in iv:\n    if merged and s <= merged[-1][1]:\n        merged[-1][1] = max(merged[-1][1], e)\n    else:\n        merged.append([s, e])\n"
    "out = []\nfor s, e in merged:\n    while s < e:\n        size = s & -s if s else 1 << 32\n        while size > e - s:\n            size >>= 1\n        out.append(to_str(s, 33 - size.bit_length()))\n        s += size\n"
    "if out:\n    print('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/cidr_merge.py < /root/algo/cidr_merge_example.txt\n\n"
    "# 맞닿음도 합치려면 s <= 앞 범위의 끝(끝은 다음 주소)으로 비교한다. 합친 범위를 나눌 때는 앞에서부터 가장 큰 정렬된 블록을 고르는 탐욕이 블록 수를 최소로 만든다\n"
    "# 정렬 O(N log N), 블록 자르기는 범위마다 많아야 62개. 표준 라이브러리 ipaddress 의 collapse_addresses 도 같은 결과를 준다")

lab(ESS, '축전지로 전기 요금 줄이기',
    '`ess_cost.py` 의 입력 첫 줄은 데이터센터 축전지(ESS) 용량 C(kWh, 정수 ≥ 0), 다음 줄부터 한 시간에 한 줄씩 `요금 사용량`(그 시간의 kWh 당 요금과 그 시간에 쓰는 전력량, 정수 ≥ 0)입니다. '
    '축전지는 처음에 비어 있습니다. 매시간 그 시간 요금으로 원하는 만큼 전기를 사서 바로 쓰거나 축전지에 저장할 수 있고, 저장한 전기는 나중 시간에 씁니다. '
    '각 시간이 끝났을 때 축전지에 남은 양은 **C 이하**여야 합니다(충·방전 손실과 속도 제한은 없다고 봅니다). '
    '모든 시간의 사용량을 채우는 **최소 총 요금**을 출력하세요. 시간 줄이 없으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `65` 입니다(1시간은 5원에 4kWh 로 20, 2시간에 3원으로 7kWh 를 사서 용량 한도인 5kWh 를 저장하고 21, 3시간은 저장분 5kWh 에 8원으로 1kWh 를 더 사 8, 4시간에 2원으로 8kWh 를 사서 5kWh 를 5시간에 써 16. 용량 제한이 없다면 60).',
    '축전지 안의 전기를 "산 값별 묶음"으로 들고 다니세요. 매시간 먼저, 지금 요금보다 비싸게 넣어 둔 묶음은 **산 적 없는 것으로** 되돌립니다(그만큼 지금 사서 저장하는 편이 싸므로). '
    '그다음 축전지가 C + 사용량이 되도록 지금 요금으로 채워 둔 것으로 치고, 사용량만큼 **가장 싼 묶음부터** 꺼내며 요금을 셉니다. 묶음은 늘 앞쪽이 싸므로 양쪽 끝에서 넣고 빼면 됩니다. '
    '축전지 잔량마다 최소 비용을 들고 가는 표 계산은 C 가 10만이면 끝나지 않습니다.',
    "cat > /root/algo/ess_cost.py <<'EOF'\nimport sys\nfrom collections import deque\n\nlines = sys.stdin.read().split('\\n')\nC = int(lines[0])\nlots = deque()\nstored = cost = 0\n"
    "for x in lines[1:]:\n    if not x.strip():\n        continue\n    price, need = map(int, x.split())\n    while lots and lots[-1][0] > price:\n        stored -= lots.pop()[1]\n"
    "    if C + need > stored:\n        lots.append([price, C + need - stored])\n        stored = C + need\n"
    "    while need:\n        take = min(need, lots[0][1])\n        cost += take * lots[0][0]\n        lots[0][1] -= take\n        need -= take\n        stored -= take\n        if lots[0][1] == 0:\n            lots.popleft()\n"
    "print(cost)\nEOF\n"
    "python3 /root/algo/ess_cost.py < /root/algo/ess_cost_example.txt\n\n"
    "# 채워 둔 전기는 실제로 쓰일 때만 값을 치른다. 나중에 더 싼 시간이 오면 비싼 묶음은 버려도(사지 않은 것으로 해도) 손해가 없다\n"
    "# 묶음은 시간마다 한 번 들어가고 한 번 나가므로 전체 O(T). 용량 제한이 없다면 지금까지 본 가장 싼 요금으로 사면 되지만, 용량 C 때문에 묶음을 들고 다녀야 한다")

if __name__ == '__main__':
    preview(b)
