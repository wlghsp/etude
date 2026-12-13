import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1169: 알고리즘 단원 131(해시와 집합) 코드 실습 2 — 1153 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1153 은 설정 비교·첫 중복·합이 맞는 쌍·같은 묶음·경로별 최다 IP, 1152 는 목록 대조·인증 로그 묶기. 여기서는 LRU 캐시(순서 있는 사전),
#   요청·응답 짝 맞추기(열린 요청 사전), 합이 K 인 연속 구간 수(누적합 + Counter), 중복 없는 가장 긴 구간(마지막 위치 사전)을 다룬다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 리스트에서 remove·insert 하는 풀이는 timeout 30
LRU = Lab('lru_sim', r'''
import random, collections
def solve(inp):
    ls = [x.strip() for x in inp.split('\n') if x.strip()]
    cap = int(ls[0]); c = collections.OrderedDict(); hit = miss = 0
    for k in ls[1:]:
        if k in c:
            hit += 1; c.move_to_end(k)
        else:
            miss += 1; c[k] = True
            if len(c) > cap: c.popitem(last=False)
    keys = list(c)[::-1][:5]
    return f'{hit} {miss}\n' + ' '.join(keys)
def gen(r, cap, n, kinds):
    ks = [f'/img/{i}.png' for i in range(kinds)]
    w = [1 / (i + 1) ** 0.8 for i in range(kinds)]
    return f'{cap}\n' + ''.join(k + '\n' for k in r.choices(ks, weights=w, k=n))
def cases():
    r = random.Random(11691)
    cs = ['2\n', '1\na\na\nb\na\n', '2\na\nb\na\nc\nb\n', '3\na\nb\nc\nd\na\n', '2\nx\nx\nx\n', '5\na\nb\nc\n']
    cs += [gen(r, 4, 50, 10), gen(r, 100, 3000, 600)]
    return cs
def big():
    return gen(random.Random(11692), 50000, 300000, 200000)
''', '3\n/a\n/b\n/c\n/a\n/d\n/b\n/a\n/c\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.8초, 응답마다 요청 목록을 훑는 풀이는 7.4초
JOIN = Lab('req_join', r'''
import random
def solve(inp):
    open_ = {}; done = []; orphan = 0
    for x in inp.split('\n'):
        if not x.strip(): continue
        kind, rid, t = x.split(); t = int(t)
        if kind == 'REQ':
            open_[rid] = t
        elif rid in open_:
            done.append((t - open_.pop(rid), rid))
        else:
            orphan += 1
    done.sort(key=lambda p: (-p[0], p[1]))
    return '\n'.join([f'{len(done)} {len(open_)} {orphan}'] + [f'{rid} {ms}' for ms, rid in done[:5]])
def gen(r, n, lost, orphan):
    ev = []
    for i in range(n):
        rid = f'r{i:06d}'; t = r.randint(0, 10 ** 7)
        ev.append((t, 'REQ', rid))
        if r.random() >= lost: ev.append((t + r.randint(1, 5000), 'RES', rid))
    for i in range(orphan):
        ev.append((r.randint(0, 10 ** 7), 'RES', f'x{i:05d}'))
    ev.sort()
    return ''.join(f'{k} {rid} {t}\n' for t, k, rid in ev)
def cases():
    r = random.Random(11693)
    cs = ['', 'REQ a 5\n', 'RES a 5\n', 'REQ a 1\nRES a 4\n', 'RES a 1\nREQ a 2\nRES a 9\n', 'REQ a 1\nRES a 4\nRES a 6\n',
          'REQ b 0\nREQ a 0\nRES a 10\nRES b 10\n']
    cs += [gen(r, 20, 0.2, 3), gen(r, 2000, 0.05, 40)]
    return cs
def big():
    return gen(random.Random(11694), 120000, 0.02, 2000)
''', 'REQ r1 100\nREQ r2 105\nRES r1 130\nREQ r3 140\nRES x9 150\nRES r3 400\nREQ r4 410\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, 모든 구간의 합을 구하는 풀이는 timeout 30
ZERO = Lab('sum_k_periods', r'''
import random, collections
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    k = int(ls[0]); seen = collections.Counter({0: 1}); s = cnt = 0
    for x in ls[1:]:
        s += int(x); cnt += seen[s - k]; seen[s] += 1
    return str(cnt)
def gen(r, n, k, lo, hi):
    return f'{k}\n' + ''.join(f'{r.randint(lo, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11695)
    cs = ['0\n', '5\n5\n', '0\n0\n0\n0\n', '3\n1\n2\n3\n', '0\n2\n-2\n2\n-2\n', '-1\n1\n-2\n', '4\n1\n1\n1\n']
    cs += [gen(r, 40, 2, -3, 3), gen(r, 3000, 0, -5, 5)]
    return cs
def big():
    return gen(random.Random(11696), 250000, 0, -3, 3)
''', '0\n5\n-3\n-2\n4\n-4\n1\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.3초, 시작마다 집합을 새로 만들어 늘이는 풀이는 timeout 30
UNIQ = Lab('longest_unique', r'''
import random
def solve(inp):
    ids = [x.strip() for x in inp.split('\n') if x.strip()]
    last = {}; left = 0; best = (0, 0)
    for i, v in enumerate(ids):
        if v in last and last[v] >= left: left = last[v] + 1
        last[v] = i
        if i - left + 1 > best[0]: best = (i - left + 1, left)
    return f'{best[0]} {best[1] + 1}' if ids else '0 0'
def gen(r, n, kinds):
    return ''.join(f's{r.randrange(kinds):06d}\n' for _ in range(n))
def cases():
    r = random.Random(11697)
    cs = ['', 'a\n', 'a\na\n', 'a\nb\nc\n', 'a\nb\na\nc\nd\n', 'a\nb\nc\na\nb\nc\nd\n', 'x\ny\nx\ny\n', 'a\nb\nb\na\n']
    cs += [gen(r, 40, 12), gen(r, 3000, 400)]
    return cs
def big():
    r = random.Random(11698)
    n = 200000
    ids = [f's{i:06d}' for i in range(n)]
    for _ in range(3):
        i = r.randrange(n); j = r.randrange(n); ids[j] = ids[i]
    return '\n'.join(ids) + '\n'
''', 's1\ns2\ns3\ns2\ns4\ns5\ns6\ns3\ns7\n', big_limit=3)

b = SetBuilder(1169, '해시로 풀기 2: LRU 캐시, 요청과 응답 짝 맞추기, 합이 K 인 구간, 중복 없는 가장 긴 구간',
               '빈 python3 파일에서 시작해 사전·집합 프로그램을 더 씁니다. 용량이 정해진 LRU 캐시의 적중·실패 수, 요청과 응답을 id 로 짝지어 응답 시간 구하기, '
               '변화량의 합이 K 인 연속 구간 수(누적합과 Counter), 같은 세션 id 가 다시 나오지 않는 가장 긴 구간을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 131, 45, '🗃️',
               [{"title": "Python 문서: collections.OrderedDict", "url": "https://docs.python.org/3/library/collections.html#collections.OrderedDict"},
                {"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"}], 1169)
b.use_case = '캐시가 얼마나 맞는지, 응답이 오지 않은 요청이 몇 개인지, 합이 맞는 기간이 몇 번인지를 사전 하나로 한 번 훑어 답할 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력·경계 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(LRU, 'LRU 캐시의 적중과 실패',
    '`lru_sim.py` 의 입력 첫 줄은 캐시 용량 C, 다음 줄부터 요청된 키입니다. 캐시는 비어서 시작하고, 키가 캐시에 있으면 **적중**(가장 최근 사용으로 올림), 없으면 **실패**(넣고, C 개를 넘으면 가장 오래 안 쓴 키를 내보냄)입니다.\n\n'
    '첫 줄에 `적중수 실패수`, 둘째 줄에 마지막 캐시의 키를 **가장 최근에 쓴 것부터 5개까지** 공백으로 이어 출력하세요(캐시가 비면 빈 줄).\n\n'
    '예시 입력(C=3)의 답은 `2 6` 과 `/c /a /b` 입니다.',
    '`collections.OrderedDict` 에 키를 넣고, 적중이면 `move_to_end(키)`, 넘치면 `popitem(last=False)` 로 가장 오래된 것을 빼세요. 둘 다 O(1) 입니다. '
    '리스트에서 `remove` 하고 다시 붙이면 용량 5만에서 요청마다 O(C) 라 큰 입력에서 느립니다.',
    "cat > /root/algo/lru_sim.py <<'EOF'\nimport sys\nfrom collections import OrderedDict\n\nlines = [x.strip() for x in sys.stdin.read().split('\\n') if x.strip()]\ncap = int(lines[0])\nc = OrderedDict()\nhit = miss = 0\n"
    "for k in lines[1:]:\n    if k in c:\n        hit += 1\n        c.move_to_end(k)\n    else:\n        miss += 1\n        c[k] = True\n        if len(c) > cap:\n            c.popitem(last=False)\nprint(hit, miss)\nprint(' '.join(list(c)[::-1][:5]))\nEOF\n"
    "python3 /root/algo/lru_sim.py < /root/algo/lru_sim_example.txt\n\n"
    "# OrderedDict 는 해시 표 + 이중 연결 리스트라 찾기·순서 바꾸기·앞에서 빼기가 모두 O(1)\n"
    "# 함수 결과 캐시는 functools.lru_cache, nginx·Redis 의 LRU 축출(Redis 는 표본을 뽑는 근사)도 같은 생각이다")

lab(JOIN, '요청과 응답을 짝지어 응답 시간 구하기',
    '`req_join.py` 의 입력은 시각순으로 정렬된 `REQ id 시각` 또는 `RES id 시각` 줄입니다. 응답은 **같은 id 로 아직 응답을 못 받은 요청**과 짝이 되고(응답 시간 = 응답 시각 - 요청 시각), 그런 요청이 없는 응답은 **떠돌이 응답**입니다. '
    '같은 id 의 요청이 두 번 열리는 일은 없습니다.\n\n'
    '첫 줄에 `짝지어진수 응답없는요청수 떠돌이응답수`, 다음 줄부터 응답 시간이 가장 긴 짝 5개까지를 `id 응답시간` 으로 긴 것부터(같으면 id 문자열순) 출력하세요.\n\n'
    '예시 입력의 답은 `2 2 1`, `r3 260`, `r1 30` 입니다.',
    '열린 요청을 `사전[id] = 요청 시각` 으로 들고 가다가 응답이 오면 `pop` 해서 짝을 만드세요. 끝까지 사전에 남은 것이 응답 없는 요청입니다. '
    '응답마다 요청 목록을 처음부터 찾으면 12만 쌍에서 O(N²) 입니다. 응답이 요청보다 먼저 오면(그 시점에 열린 요청이 없으면) 떠돌이입니다.',
    "cat > /root/algo/req_join.py <<'EOF'\nimport sys\n\nopen_req, done, orphan = {}, [], 0\nfor x in sys.stdin.read().split('\\n'):\n    if not x.strip():\n        continue\n    kind, rid, t = x.split()\n    t = int(t)\n    if kind == 'REQ':\n        open_req[rid] = t\n"
    "    elif rid in open_req:\n        done.append((t - open_req.pop(rid), rid))\n    else:\n        orphan += 1\ndone.sort(key=lambda p: (-p[0], p[1]))\nprint(len(done), len(open_req), orphan)\nfor ms, rid in done[:5]:\n    print(rid, ms)\nEOF\n"
    "python3 /root/algo/req_join.py < /root/algo/req_join_example.txt\n\n"
    "# 해시 조인: 한쪽을 사전에 담고 다른 쪽을 흘려보내며 찾는다. 분산 추적에서 span 의 시작·끝 짝 맞추기, 로그로 지연 재기가 이 모양\n"
    "# 같은 id 의 두 번째 응답은 pop 뒤라 떠돌이로 셈해진다")

lab(ZERO, '합이 K 인 연속 구간 세기',
    '`sum_k_periods.py` 의 입력 첫 줄은 K, 다음 줄부터 분마다 재고 변화량(음수 가능)입니다. 변화량의 합이 **정확히 K** 인 연속 구간(길이 1 이상)의 수를 출력하세요.\n\n'
    '예시 입력(K=0, 변화 5 -3 -2 4 -4 1)의 답은 `3` 입니다(5 -3 -2, 4 -4, 5 -3 -2 4 -4).',
    '앞에서부터의 누적합 `s` 를 들고 가며, 구간 (i, j] 의 합은 `s[j] - s[i]` 입니다. 그러니 지금 누적합 `s` 에서 `s - K` 였던 적이 몇 번인지를 `Counter` 로 세어 더하면 됩니다. 시작 전 누적합 0 을 한 번 넣어 두세요. '
    '모든 구간을 더해 보면 25만 줄에서 300억 개입니다.',
    "cat > /root/algo/sum_k_periods.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nk = int(lines[0])\nseen = Counter({0: 1})\ns = cnt = 0\nfor x in lines[1:]:\n    s += int(x)\n    cnt += seen[s - k]\n    seen[s] += 1\nprint(cnt)\nEOF\n"
    "python3 /root/algo/sum_k_periods.py < /root/algo/sum_k_periods_example.txt\n\n"
    "# 누적합 + 해시로 O(N). 값이 음수일 수 있어 투 포인터(1158)는 쓸 수 없다(늘이면 합이 커진다는 단조성이 없음)\n"
    "# seen[s - k] 를 먼저 더하고 seen[s] 를 늘려야 길이 0 구간을 세지 않는다(K=0 일 때 중요)")

lab(UNIQ, '같은 세션이 다시 나오지 않는 가장 긴 구간',
    '`longest_unique.py` 의 입력은 요청마다 세션 id 한 줄입니다. **같은 id 가 두 번 들어 있지 않은** 가장 긴 연속 구간의 `길이 시작위치` 를 출력하세요(위치는 1부터). '
    '길이가 같은 구간이 여럿이면 **가장 이른 시작**입니다. 입력이 비었으면 `0 0` 입니다.\n\n'
    '예시 입력의 답은 `6 4` 입니다(4번째 줄 s2 부터 s2 s4 s5 s6 s3 s7).',
    'id 마다 마지막으로 나온 위치를 사전에 담고, 지금 id 가 구간 안(`마지막 위치 >= 왼쪽 끝`)에 이미 있으면 왼쪽 끝을 그 다음 칸으로 옮기세요. 오른쪽 끝마다 길이를 재고 **더 길 때만** 바꿉니다. '
    '시작마다 집합을 새로 만들어 늘이면 중복이 거의 없는 큰 입력(20만 줄)에서 O(N²) 입니다.',
    "cat > /root/algo/longest_unique.py <<'EOF'\nimport sys\n\nids = [x.strip() for x in sys.stdin.read().split('\\n') if x.strip()]\nlast = {}\nleft = 0\nbest_len, best_start = 0, 0\n"
    "for i, v in enumerate(ids):\n    if v in last and last[v] >= left:\n        left = last[v] + 1\n    last[v] = i\n    if i - left + 1 > best_len:\n        best_len, best_start = i - left + 1, left\nprint(best_len, best_start + 1 if ids else 0)\nEOF\n"
    "python3 /root/algo/longest_unique.py < /root/algo/longest_unique_example.txt\n\n"
    "# 윈도(1158) + 해시: 왼쪽 끝을 한 칸씩 당기는 대신 '마지막 위치 + 1' 로 바로 건너뛴다. O(N)\n"
    "# last[v] >= left 확인을 빼면 이미 구간 밖으로 나간 옛 위치 때문에 왼쪽 끝이 뒤로 돌아간다")

if __name__ == '__main__':
    preview(b)
