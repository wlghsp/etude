import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1189: 알고리즘 단원 137(구간과 탐욕) 코드 실습 3 — 1173 뒤(display 166). 코드 실습만 4개(1166 과 같은 모양), 퀴즈 없음, 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1189, '구간과 탐욕으로 풀기 3: SLA 미달 서버, 점검 슬롯 배정, IP 대역 정리, 축전지 전기 요금',
               '파이썬 solution 함수를 써서 실무 규칙이 여럿 얽힌 구간·탐욕 문제를 풉니다. 중복 보고된 다운타임을 월 경계로 잘라 합친 서버별 SLA 미달 판정, '
               '정해진 점검 슬롯에 서버를 가장 많이 배정하기, VPN 으로 광고할 사내 대역을 가장 짧은 CIDR 목록으로 요약하기, 시간별 요금이 다를 때 축전지로 전기 요금 최소화를 구합니다.',
               'linux', '알고리즘', 137, 166, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1189)
b.use_case = '가용률 보고, 점검 일정, 라우팅 대역 요약, 전기 요금처럼 구간과 용량 제한이 얽힌 운영 일을 정렬·한 번 훑기·탐욕 선택으로 수십만 건에서도 바로 처리할 수 있어요.'


fn(b, 'sla_breach', '월간 SLA 를 못 지킨 서버', 'start, end, goal, downs',
    r'''
모니터들이 보낸 다운타임 기록 `downs` 에 `[서버, 시작, 끝]` 이 순서 없이 들어 있습니다(끝 시각 직전까지, 밀리초). 같은 장애를 여러 모니터가 보고하므로 한 서버의 기록끼리 겹칠 수 있습니다.

이번 달은 `start` 이상 `end` 미만입니다. 기록은 이 안에 든 부분만 셉니다. 한 서버에서 겹치거나 맞닿은 기록은 **장애 한 건**으로 합치고, 겹친 시간은 한 번만 셉니다.

가용률(이번 달 중 멈추지 않은 시간의 비율)이 목표보다 **낮은** 서버를 찾아 `[서버, 멈춘 시간, 장애 수]` 를 멈춘 시간이 긴 순, 같으면 이름순으로 반환하세요. 목표 `goal` 은 만분율입니다. `9990` 은 99.90% 입니다.
''', r'''
0 ≤ `downs` 의 길이 ≤ 100,000
0 ≤ `goal` ≤ 10,000
''',
    [(0, 1000, 9900, [['web-1', 100, 104], ['web-1', 102, 108], ['web-2', -5, 3], ['web-2', 3, 6], ['web-2', 990, 1010], ['db-1', 200, 205], ['db-1', 300, 305], ['web-1', 500, 512]]),
     (0, 100, 10000, [['a', 100, 120]])],
    ['1000 중 10 을 넘게 멈추면 99% 보다 낮습니다.\n\n- web-1: 100~108 과 500~512 → 20, 2건\n- web-2: 0~3 으로 잘린 기록이 3~6 과 맞닿아 한 건, 990~1000 이 한 건 → 16, 2건\n- db-1: 10 이라 딱 99% → 목표와 같으니 통과',
     'a 의 기록은 이번 달 밖이라 세지 않습니다. 빈 리스트입니다.'],
    '서버별로 기록을 모으면서 먼저 이번 달 안으로 자르고, 서버마다 시작순으로 정렬해 한 번 훑으며 합치세요. 다음 기록의 시작이 지금 장애의 끝 **이하**이면 같은 장애입니다. 판정은 나눗셈 대신 `(길이 - 멈춘 시간) × 10000 < 목표 × 길이` 처럼 정수로 하면 반올림 걱정이 없습니다.',
    r'''
def solution(start, end, goal, downs):
    month = end - start
    by = {}
    for server, s, e in downs:
        s, e = max(s, start), min(e, end)       # 이번 달 안으로 자른다
        if s < e:
            by.setdefault(server, []).append((s, e))
    answer = []
    for server, spans in by.items():
        spans.sort()
        down = count = 0
        last = None                     # 지금까지 센 장애의 끝
        for s, e in spans:
            if last is None or s > last:
                count += 1
                last = s
            if e > last:
                down += e - last
                last = e
        if (month - down) * 10000 < goal * month:
            answer.append([server, down, count])
    return sorted(answer, key=lambda x: (-x[1], x[0]))
''', r'''
자르기를 먼저 해야 구간 밖 기록이 장애 수에 들어가지 않고, 맞닿은 기록이 한 건이 되려면 비교가 < 가 아니라 <= 여야 한다
서버마다 정렬 O(k log k) + 훑기 O(k). 가용률을 실수로 계산해 반올림하면 목표와 딱 같은 서버(예시의 db-1)를 잘못 판정할 수 있다
''',
    gen=r'''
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
''',
    read='(*I(t[:3]), [[x.split()[0], *I(x.split()[1:3])] for x in L[1:] if x.strip()])', show='"\\n".join(" ".join(map(str, x)) for x in r) or "OK"',
    brute=r'''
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
''')

fn(b, 'maint_slots', '점검 시간에 서버 가장 많이 넣기', 'slots, servers',
    r'''
점검 기사가 올 수 있는 시각이 `slots` 에 순서 없이 들어 있습니다. 같은 시각이 두 번 있으면 두 대를 점검할 수 있습니다. `servers` 의 `[시작, 끝]` 은 서버마다 점검할 수 있는 시간대이고 양 끝을 포함합니다.

한 시각에 서버 한 대만, 서버는 한 번만 점검합니다. **점검할 수 있는 서버 수의 최댓값**을 반환하세요.
''', r'''
0 ≤ `slots` 의 길이 ≤ 100,000
0 ≤ `servers` 의 길이 ≤ 120,000
''',
    [([2, 4, 5, 9], [[1, 4], [2, 2], [3, 6], [4, 4], [6, 8], [0, 9]]),
     ([3, 3], [[1, 3], [3, 5], [2, 4]])],
    ['- 2 → [2, 2]. 지금 못 하면 다시 기회가 없음\n- 4 → [1, 4] 나 [4, 4]\n- 5 → [3, 6]\n- 9 → [0, 9]\n\n모두 **4** 대입니다. 먼저 열린 [0, 9] 를 2 에 넣으면 [2, 2] 를 놓쳐 3대뿐입니다.',
     '세 서버 모두 3 에 가능하지만 자리가 둘이라 **2** 대입니다.'],
    '점검 시각을 이른 것부터 보며, 이미 열린 서버들을 모아 두고 그중 **가장 먼저 닫히는** 서버를 점검하세요. 이미 닫힌 서버는 버립니다. 서버를 시작순으로 정렬해 두면 포인터 하나로 열린 서버를 더할 수 있고, 가장 이른 끝은 최소 힙으로 꺼냅니다. 시각마다 서버 전체를 훑으면 끝나지 않습니다.',
    r'''
import heapq

def solution(slots, servers):
    servers = sorted(servers)
    ends = []                           # 지금 열려 있는 서버들의 끝 시각(최소 힙)
    i = count = 0
    for t in sorted(slots):
        while i < len(servers) and servers[i][0] <= t:
            heapq.heappush(ends, servers[i][1])
            i += 1
        while ends and ends[0] < t:     # 이미 닫혔다
            heapq.heappop(ends)
        if ends:                        # 가장 먼저 닫히는 서버를 점검한다
            heapq.heappop(ends)
            count += 1
    return count
''', r'''
지금 슬롯을 쓸 수 있는 서버 중 가장 먼저 닫히는 서버는 뒤 슬롯을 쓸 기회가 가장 적다. 그 서버에 주는 선택은 다른 어떤 배정보다 나빠지지 않는다
슬롯·서버 정렬 O((S+N) log) + 힙 연산. 창이 먼저 열린 순서나 창이 짧은 순서로 고르면 틀리는 입력이 있다
''',
    gen=r'''
import random, heapq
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
''',
    read='(I(L[0].split()), [I(x.split()[1:3]) for x in L[1:] if x.strip()])', show='str(r)',
    brute=r'''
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
''')

fn(b, 'cidr_merge', 'VPN 으로 광고할 사내 대역 요약하기', 'cidrs',
    r'''
라우팅 테이블을 줄이려고 합니다. `cidrs` 의 대역(`"a.b.c.d/길이"`)들과 **똑같은 주소들을 덮는 가장 짧은 CIDR 목록**을 구해, 주소가 작은 것부터 반환하세요.

- `/n` 블록의 크기는 2^(32−n) 이고, 시작 주소는 그 크기의 배수여야 합니다.
- `10.0.1.7/24` 처럼 블록 중간 주소로 적힌 것은 `10.0.1.0/24` 로 봅니다.
- 서로 겹치는 대역도 있습니다.
''', r'''
0 ≤ `cidrs` 의 길이 ≤ 24,000
''',
    [(['10.0.0.0/25', '10.0.0.128/25', '10.0.1.7/24', '9.255.255.0/24'],),
     (['172.16.0.0/31', '172.16.0.2/32', '192.168.0.0/16', '192.168.10.0/24'],)],
    ['- 두 /25 를 합치면 10.0.0.0/24 이고, 10.0.1.0/24 와 붙어 `10.0.0.0/23` 하나가 됨\n- 9.255.255.0/24 도 바로 앞에 붙어 있지만, 함께 묶을 수 있는 블록이 없어 따로 남음\n\n주소는 숫자로 비교하니 9 가 10 보다 앞입니다. `9.255.255.0/24`, `10.0.0.0/23` 입니다.',
     '- 172.16.0.0~2 는 주소 3개라 /30(4개)이 못 됨 → `172.16.0.0/31`, `172.16.0.2/32` 그대로\n- 192.168.10.0/24 는 `192.168.0.0/16` 안에 들어 있어 사라짐'],
    '주소를 32비트 정수로 바꾸면 대역 하나는 `[시작, 시작 + 2^(32−길이))` 구간입니다. 시작순으로 정렬해 합친 뒤, 범위마다 앞에서부터 **놓을 수 있는 가장 큰 블록**을 잘라 내세요. 시작 주소가 2^k 의 배수이고 남은 길이가 2^k 이상인 가장 큰 k 이고, 시작 주소의 가장 낮은 1 비트는 `s & -s` 로 얻습니다. 주소 문자열로 정렬하면 9.x 가 10.x 뒤로 갑니다. 대역마다 다른 대역 전체와 견주어 합치면 큰 입력에서 끝나지 않습니다.',
    r'''
def to_int(ip):
    a, b, c, d = map(int, ip.split('.'))
    return a << 24 | b << 16 | c << 8 | d

def to_ip(x):
    return '.'.join(str(x >> s & 255) for s in (24, 16, 8, 0))

def solution(cidrs):
    spans = []
    for x in cidrs:
        ip, n = x.split('/')
        size = 1 << (32 - int(n))
        s = to_int(ip) // size * size   # 블록의 시작 주소로 맞춘다
        spans.append((s, s + size))
    merged = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    answer = []
    for s, e in merged:
        while s < e:                    # 놓을 수 있는 가장 큰 블록부터 자른다
            size = s & -s if s else 1 << 32
            while size > e - s:
                size >>= 1
            answer.append(f'{to_ip(s)}/{33 - size.bit_length()}')
            s += size
    return answer
''', r'''
맞닿음도 합치려면 s <= 앞 범위의 끝(끝은 다음 주소)으로 비교한다. 합친 범위를 나눌 때는 앞에서부터 가장 큰 정렬된 블록을 고르는 탐욕이 블록 수를 최소로 만든다
정렬 O(N log N), 블록 자르기는 범위마다 많아야 62개. 표준 라이브러리 ipaddress 의 collapse_addresses 도 같은 결과를 준다
''',
    gen=r'''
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
''',
    read='([x.strip() for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    brute=r'''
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
''')

fn(b, 'ess_cost', '축전지로 전기 요금 줄이기', 'capacity, hours',
    r'''
데이터센터의 축전지는 `capacity` kWh 까지 담을 수 있고 처음에는 비어 있습니다. `hours` 에는 시간마다 `[그 시간의 kWh 당 요금, 그 시간에 쓰는 전력량]` 이 차례로 들어 있습니다.

매시간 그 시간 요금으로 원하는 만큼 전기를 사서 바로 쓰거나 축전지에 담아 나중에 쓸 수 있습니다. 한 시간이 끝났을 때 축전지에 남은 양은 `capacity` 이하여야 합니다. 모든 시간의 전력을 대는 **가장 적은 요금**을 반환하세요.
''', r'''
0 ≤ `capacity` ≤ 1,000,000
0 ≤ `hours` 의 길이 ≤ 200,000
요금과 전력량은 0 이상의 정수
''',
    [(5, [[5, 4], [3, 2], [8, 6], [2, 3], [9, 5]]),
     (10, [[1, 2], [5, 3]])],
    ['- 1시간: 5원에 4 → 20\n- 2시간: 3원에 7 을 사서 2 는 쓰고 5 는 담음 → 21\n- 3시간: 담아 둔 5 를 쓰고 모자란 1 만 8원에 → 8\n- 4시간: 2원에 8 을 사서 3 은 쓰고 5 는 담음 → 16\n- 5시간: 담아 둔 5 로 충분 → 0\n\n20 + 21 + 8 + 16 = **65** 입니다.',
     '첫 시간에 1원으로 5 를 모두 사 두면 됩니다. 답은 **5** 입니다.'],
    '축전지 안의 전기를 "산 값별 묶음"으로 들고 다니세요. 매시간 먼저, 지금 요금보다 비싸게 넣어 둔 묶음은 **산 적 없는 것으로** 되돌립니다. 그다음 `capacity + 사용량` 이 되도록 지금 요금으로 채운 셈 치고, 사용량만큼 **가장 싼 묶음부터** 꺼내며 요금을 셉니다. 묶음은 늘 앞쪽이 싸므로 덱의 양 끝만 쓰면 됩니다.',
    r'''
from collections import deque

def solution(capacity, hours):
    lots = deque()                      # [산 값, 양]. 앞이 가장 싸다
    stored = cost = 0
    for price, need in hours:
        while lots and lots[-1][0] > price:     # 더 비싸게 산 것은 안 산 셈 친다
            stored -= lots.pop()[1]
        if capacity + need > stored:            # 지금 값으로 가득 채워 둔 셈 친다
            lots.append([price, capacity + need - stored])
            stored = capacity + need
        while need:                     # 실제로 쓰는 만큼만 값을 치른다
            take = min(need, lots[0][1])
            cost += take * lots[0][0]
            lots[0][1] -= take
            need -= take
            stored -= take
            if lots[0][1] == 0:
                lots.popleft()
    return cost
''', r'''
채워 둔 전기는 실제로 쓰일 때만 값을 치른다. 나중에 더 싼 시간이 오면 비싼 묶음은 버려도(사지 않은 것으로 해도) 손해가 없다
묶음은 시간마다 한 번 들어가고 한 번 나가므로 전체 O(T). 용량 제한이 없다면 지금까지 본 가장 싼 요금으로 사면 되지만, 용량 C 때문에 묶음을 들고 다녀야 한다
''',
    gen=r'''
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
''',
    read='(int(L[0]), [I(x.split()) for x in L[1:] if x.strip()])', show='str(r)',
    brute=r'''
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
''')

if __name__ == '__main__':
    preview(b)
