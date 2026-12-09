import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1151: 알고리즘 단원 130(복잡도 감각) 코드 실습 — 1150(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "알고리즘 분야 작업 시작하자" → 계획안 "진행", "일단 파이썬으로만". 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 고치고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 모든 문제가 "이미 맞게 동작하지만 느린 코드"를 준다: 예시·숨은 입력은 처음부터 통과하고, 큰 입력의 시간 한도만 실패한다(무행동 실패).
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초): 바른 풀이의 큰 입력 조건 전체(기준 풀이 계산 포함) dedup 0.4·unmonitored 0.4·ip_count 0.5·round_robin 1.5·percentile 0.3초,
#   처음 코드는 모두 timeout 40 에 걸림(round_robin 은 15만 건에서 5.1초라 40만 건으로 늘림).
# 겹침: 새 분야라 기존 세트 없음. 단원 131(해시와 집합)·135(스택과 큐)가 set·deque 를 자세히 다루고, 여기서는 "왜 느린가"만 다룬다.

DEDUP = Lab('dedup', r'''
import random
def solve(inp):
    seen, out = set(), []
    for x in inp.split('\n'):
        if x and x not in seen:
            seen.add(x); out.append(x)
    return '\n'.join(out)
def cases():
    r = random.Random(1151)
    cs = ['', 'a\n', 'a\na\na\n', 'b\na\nb\nc\na\n', 'req-1\nreq-2\nreq-1\n\nreq-3\n']
    for n in (10, 50, 300):
        cs.append(''.join(f'req-{r.randint(1, n // 2)}\n' for _ in range(n)))
    return cs
def big():
    r = random.Random(11511)
    return ''.join(f'req-{r.randint(1, 100000)}\n' for _ in range(200000))
''', 'req-7\nreq-3\nreq-7\nreq-9\nreq-3\nreq-1\n',
    starter='''import sys

# 요청 ID 를 한 줄에 하나씩 받아, 처음 나온 순서대로 중복 없이 출력한다 (빈 줄은 무시)
seen = []
for line in sys.stdin.read().split('\\n'):
    if line and line not in seen:
        seen.append(line)
for x in seen:
    print(x)
''', big_limit=3)

MISSING = Lab('unmonitored', r'''
import random
def parse(inp):
    ls = inp.split('\n')
    if not ls[0].strip():
        return [], []
    n, m = map(int, ls[0].split())
    return ls[1:1 + n], ls[1 + n:1 + n + m]
def solve(inp):
    a, b = parse(inp)
    bs = set(b)
    return '\n'.join(h for h in a if h not in bs)
def cases():
    r = random.Random(11512)
    cs = ['0 0\n', '2 0\nweb1\nweb2\n', '0 2\nweb1\nweb2\n', '3 3\nweb1\ndb1\nweb2\nweb2\nweb1\ndb1\n', '3 1\nweb1\nweb2\nweb3\nweb9\n']
    for n in (20, 200):
        hs = [f'host-{i:05d}' for i in r.sample(range(n * 3), n)]
        mon = r.sample(hs, n // 2) + [f'old-{i}' for i in range(5)]
        r.shuffle(mon)
        cs.append(f'{n} {len(mon)}\n' + '\n'.join(hs) + '\n' + '\n'.join(mon) + '\n')
    return cs
def big():
    r = random.Random(11513)
    n = 100000
    hs = [f'host-{i:06d}' for i in r.sample(range(n * 3), n)]
    mon = r.sample(hs, n - 300)
    r.shuffle(mon)
    return f'{n} {len(mon)}\n' + '\n'.join(hs) + '\n' + '\n'.join(mon) + '\n'
''', '4 3\nweb-01\nweb-02\ndb-01\ncache-01\ndb-01\nweb-01\nweb-03\n',
    starter='''import sys

# 첫 줄: N M. 다음 N 줄: 자산 목록의 서버, 다음 M 줄: 모니터링에 등록된 서버
# 자산 목록에 있지만 모니터링에 없는 서버를 자산 목록 순서대로 출력한다
lines = sys.stdin.read().split('\\n')
n, m = map(int, lines[0].split())
assets = lines[1:1 + n]
monitored = lines[1 + n:1 + n + m]
for h in assets:
    if h not in monitored:
        print(h)
''', big_limit=3)

COUNT = Lab('ip_count', r'''
import random
from collections import Counter
def solve(inp):
    c = Counter(x for x in inp.split('\n') if x)
    return '\n'.join(f'{ip} {k}' for ip, k in sorted(c.items(), key=lambda t: (-t[1], t[0])))
def cases():
    r = random.Random(11514)
    cs = ['', '10.0.0.1\n', '10.0.0.2\n10.0.0.1\n10.0.0.2\n10.0.0.1\n', '10.0.0.9\n10.0.0.10\n10.0.0.9\n']
    for n in (30, 400):
        cs.append(''.join(f'10.0.{r.randint(0, 3)}.{r.randint(1, 40)}\n' for _ in range(n)))
    return cs
def big():
    r = random.Random(11515)
    ips = [f'10.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(1, 254)}' for _ in range(50000)]
    return ''.join(r.choice(ips) + '\n' for _ in range(200000))
''', '10.0.0.5\n10.0.0.7\n10.0.0.5\n10.0.0.12\n10.0.0.7\n10.0.0.5\n',
    starter='''import sys

# 접속 로그에서 뽑은 IP 를 한 줄에 하나씩 받아 "IP 횟수" 를 출력한다
# 순서: 횟수가 많은 것부터, 횟수가 같으면 IP 문자열 순
ips = [x for x in sys.stdin.read().split('\\n') if x]
rows = []
for ip in set(ips):
    rows.append((ip, ips.count(ip)))
rows.sort(key=lambda t: (-t[1], t[0]))
for ip, k in rows:
    print(ip, k)
''', big_limit=3)

RR = Lab('round_robin', r'''
import random
from collections import deque
def solve(inp):
    q = deque()
    for x in inp.split('\n'):
        if x.strip():
            name, t = x.split()
            q.append([name, int(t)])
    out = []
    while q:
        j = q.popleft()
        j[1] -= 1
        if j[1] == 0:
            out.append(j[0])
        else:
            q.append(j)
    return '\n'.join(out)
def cases():
    r = random.Random(11516)
    cs = ['', 'a 1\n', 'a 3\nb 1\n', 'a 2\nb 2\nc 1\n']
    for n in (10, 200):
        cs.append(''.join(f'job{i} {r.randint(1, 4)}\n' for i in range(n)))
    return cs
def big():
    r = random.Random(11517)
    return ''.join(f'job{i} {r.randint(1, 3)}\n' for i in range(400000))
''', 'backup 3\nreport 1\nindex 2\n',
    starter='''import sys

# 한 줄에 "작업이름 남은칸수". 맨 앞 작업을 꺼내 한 칸 처리하고,
# 끝났으면 이름을 출력하고, 남았으면 맨 뒤에 다시 줄 세운다 (끝난 순서대로 출력)
queue = []
for line in sys.stdin.read().split('\\n'):
    if line.strip():
        name, t = line.split()
        queue.append([name, int(t)])
while queue:
    job = queue.pop(0)
    job[1] -= 1
    if job[1] == 0:
        print(job[0])
    else:
        queue.append(job)
''', big_limit=3)

PCT = Lab('percentile', r'''
import random, math
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    if not ls:
        return ''
    n = int(ls[0])
    xs = sorted(int(v) for v in ls[1:1 + n])
    out = []
    for p in ls[1 + n:]:
        k = max(1, math.ceil(int(p) * n / 100))
        out.append(str(xs[k - 1]))
    return '\n'.join(out)
def cases():
    r = random.Random(11518)
    cs = ['1\n42\n50\n100\n', '4\n40\n10\n30\n20\n25\n50\n75\n100\n1\n']
    for n in (7, 100, 1000):
        xs = [r.randint(1, 5000) for _ in range(n)]
        ps = [r.randint(1, 100) for _ in range(20)] + [100, 1, 99]
        cs.append(f'{n}\n' + '\n'.join(map(str, xs)) + '\n' + '\n'.join(map(str, ps)) + '\n')
    return cs
def big():
    r = random.Random(11519)
    n = 100000
    xs = [r.randint(1, 900000) for _ in range(n)]
    ps = [r.randint(1, 100) for _ in range(2000)]
    return f'{n}\n' + '\n'.join(map(str, xs)) + '\n' + '\n'.join(map(str, ps)) + '\n'
''', '5\n120\n80\n300\n95\n110\n50\n90\n100\n',
    starter='''import sys, math

# 첫 줄: 응답 시간 개수 N, 다음 N 줄: 응답 시간(ms), 그 뒤 줄마다: 백분위 p (1~100)
# p 마다 "작은 것부터 ceil(p*N/100) 번째" 응답 시간을 한 줄씩 출력한다 (nearest-rank 방식)
lines = [x for x in sys.stdin.read().split('\\n') if x.strip()]
n = int(lines[0])
times = [int(v) for v in lines[1:1 + n]]
for p in lines[1 + n:]:
    ordered = sorted(times)
    k = max(1, math.ceil(int(p) * n / 100))
    print(ordered[k - 1])
''', big_limit=3)

b = SetBuilder(1151, '느린 스크립트를 빠르게: 데이터가 커져도 시간 안에 끝나게 고치기',
               '이미 맞는 답을 내지만 데이터가 커지면 끝나지 않는 python3 스크립트 다섯 개를 고칩니다. 중복 제거, 두 목록 대조, IP 세기, 작업 대기열, 백분위 계산에서 '
               '반복 한 번마다 데이터 크기만큼 일하는 곳을 찾아 바꾸고, 큰 입력을 3초 안에 끝내는지 채점합니다.',
               'linux', '알고리즘', 130, 20, '⏱️',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: collections", "url": "https://docs.python.org/3/library/collections.html"}], 1151)
b.use_case = '작은 데이터로는 멀쩡하던 스크립트가 운영 데이터에서 멈출 때, 반복 안의 숨은 반복을 찾아 몇 줄만 바꿔 고칠 수 있어요.'

INTRO = ('\n\n파일은 `{p}` 이고 예시 입력은 `{e}` 입니다. `python3 {p} < {e}` 로 돌려 볼 수 있습니다. '
         '채점은 예시 입력, 숨은 입력 여러 개, **큰 입력(3초 한도)** 으로 돌립니다. 출력 형식은 바꾸지 마세요.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(DEDUP, '중복 요청 ID 걸러내기',
    '`dedup.py` 는 요청 ID 를 받아 **처음 나온 순서대로 중복 없이** 출력합니다. 답은 맞지만 20만 줄을 주면 끝나지 않습니다.',
    '줄 하나를 처리할 때마다 하는 일 중에서, 지금까지 본 줄 수만큼 시간이 드는 것이 있습니다. "이미 봤나"를 확인하는 방법을 바꾸되, 처음 나온 순서는 지켜야 합니다.',
    "cat > /root/algo/dedup.py <<'EOF'\nimport sys\n\nseen = set()\nout = []\nfor line in sys.stdin.read().split('\\n'):\n    if line and line not in seen:\n        seen.add(line)\n        out.append(line)\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/dedup.py < /root/algo/dedup_example.txt\n\n"
    "# 리스트의 in 은 O(n), 집합의 in 은 평균 O(1) 이다. 20만 줄이면 200억 번 비교 대 20만 번이다\n"
    "# 순서가 필요 없으면 set 하나로, 순서가 필요하면 set(확인용) + list(순서용) 또는 dict.fromkeys(...) 를 쓴다")

lab(MISSING, '모니터링에 빠진 서버 찾기',
    '`unmonitored.py` 는 자산 목록(N 대)과 모니터링 등록 목록(M 대)을 받아, **자산 목록에 있지만 모니터링에 없는 서버**를 자산 목록 순서대로 출력합니다. '
    '두 목록이 10만 대씩이면 끝나지 않습니다.',
    '자산 한 대를 확인할 때마다 모니터링 목록 몇 대를 보게 되는지 세어 보세요. 10만 × 10만이면 얼마일까요? 반복 밖에서 한 번 준비해 두면 대당 확인이 거의 한 번으로 끝나는 방법이 있습니다.',
    "cat > /root/algo/unmonitored.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nn, m = map(int, lines[0].split())\nassets = lines[1:1 + n]\nmonitored = set(lines[1 + n:1 + n + m])\nfor h in assets:\n    if h not in monitored:\n        print(h)\nEOF\n"
    "python3 /root/algo/unmonitored.py < /root/algo/unmonitored_example.txt\n\n"
    "# 집합을 만드는 데 O(M), 확인은 대당 O(1) 이라 전체 O(N + M) 이다\n"
    "# 반복 안에서 set(monitored) 를 만들면 매번 O(M) 이라 다시 느려진다. 바꾸는 것은 반복 밖에서 한 번")

lab(COUNT, 'IP 별 접속 수 세기',
    '`ip_count.py` 는 IP 를 받아 `IP 횟수` 를 횟수가 많은 것부터(같으면 IP 문자열 순) 출력합니다. 20만 줄에 서로 다른 IP 가 5만 개면 끝나지 않습니다.',
    '서로 다른 IP 하나마다 무엇을 다시 하는지 보세요. 서로 다른 IP 가 U 개면 N×U 번입니다. 로그를 한 번만 훑으면서 IP 마다 개수를 더해 가는 방법을 찾으세요.',
    "cat > /root/algo/ip_count.py <<'EOF'\nimport sys\nfrom collections import Counter\n\ncount = Counter(x for x in sys.stdin.read().split('\\n') if x)\nfor ip, k in sorted(count.items(), key=lambda t: (-t[1], t[0])):\n    print(ip, k)\nEOF\n"
    "python3 /root/algo/ip_count.py < /root/algo/ip_count_example.txt\n\n"
    "# Counter 는 한 번 훑어 O(N) 으로 센다. 정렬은 서로 다른 IP 수 U 에 대해 O(U log U)\n"
    "# 같은 계산을 셸로 하면 sort | uniq -c | sort -rn 이다. 이것도 정렬 기반이라 큰 로그에서 버틴다")

lab(RR, '작업 대기열 돌리기',
    '`round_robin.py` 는 작업을 줄 세워 맨 앞 작업을 한 칸 처리하고, 끝나면 이름을 출력하고 남으면 맨 뒤로 보냅니다. 작업이 40만 개면 끝나지 않습니다.',
    '맨 앞에서 하나를 꺼낼 때 리스트 안에서 무슨 일이 일어나는지 생각해 보세요(나머지 원소는 어디로 가나요?). 앞에서 꺼내고 뒤에 넣는 일이 둘 다 빠른 자료구조가 표준 라이브러리 `collections` 에 있습니다.',
    "cat > /root/algo/round_robin.py <<'EOF'\nimport sys\nfrom collections import deque\n\nqueue = deque()\nfor line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        name, t = line.split()\n        queue.append([name, int(t)])\nout = []\nwhile queue:\n    job = queue.popleft()\n    job[1] -= 1\n    if job[1] == 0:\n        out.append(job[0])\n    else:\n        queue.append(job)\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/round_robin.py < /root/algo/round_robin_example.txt\n\n"
    "# list.pop() (맨 뒤)은 O(1) 이지만 pop(0) 과 insert(0, x) 는 O(n) 이다\n"
    "# 큐는 deque, 스택은 list 의 append/pop 이 표준이다")

lab(PCT, '백분위 여러 개 구하기',
    '`percentile.py` 는 응답 시간 N 개와 백분위 여러 개를 받아 백분위마다 값을 출력합니다(작은 것부터 `ceil(p×N/100)` 번째). '
    '응답 시간 10만 개에 백분위 2천 개를 물으면 끝나지 않습니다.',
    '백분위 하나를 구할 때마다 무엇을 처음부터 다시 하는지 보세요. 그 결과는 백분위가 바뀌어도 달라지지 않습니다.',
    "cat > /root/algo/percentile.py <<'EOF'\nimport sys, math\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nn = int(lines[0])\nordered = sorted(int(v) for v in lines[1:1 + n])\nout = []\nfor p in lines[1 + n:]:\n    k = max(1, math.ceil(int(p) * n / 100))\n    out.append(str(ordered[k - 1]))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/percentile.py < /root/algo/percentile_example.txt\n\n"
    "# 정렬 O(N log N) 을 Q 번 하면 O(Q·N log N), 한 번만 하면 O(N log N + Q)\n"
    "# 반복 안에서 결과가 바뀌지 않는 계산(정렬, 집합 만들기, 정규식 컴파일)은 반복 밖으로 뺀다")

b.choice('어느 부분이 느릴까',
         '로그 20만 줄을 처리하는 아래 코드가 끝나지 않습니다. `blocked` 는 차단 IP 3만 개가 든 **리스트**입니다. 가장 먼저 고칠 곳은 어디일까요?\n\n'
         '```python\nfor line in lines:\n    ip = line.split()[0]\n    if ip in blocked:\n        hits.append(line)\n```',
         '줄마다 일어나는 일 중에서 크기가 3만인 것을 찾으세요.',
         ['`ip in blocked` (줄마다 리스트 3만 개를 훑는다)', '`line.split()` (줄마다 문자열을 나눈다)', '`hits.append(line)` (리스트가 계속 커진다)', '`for line in lines` (20만 번 반복한다)'], 0,
         '`in` 이 리스트면 줄마다 최대 3만 번 비교해 전체 60억 번입니다. `blocked = set(blocked)` 로 반복 밖에서 한 번 바꾸면 줄마다 한 번 꼴로 줄어듭니다. '
         '`split` 은 줄 길이만큼, `append` 는 평균 O(1) 이라 문제가 아니고, 20만 번 반복 자체는 피할 수 없는 O(n) 입니다.')

b.fill('맨 앞에서 빼기가 빠른 자료구조',
       '대기열 맨 앞에서 꺼내는 일을 많이 할 때 쓰는 자료구조입니다. 빈칸을 고르세요.',
       'double-ended queue 의 줄임말입니다.',
       'import collections\nqueue = collections.{0}()\njob = queue.popleft()',
       ['deque', 'Counter', 'defaultdict', 'OrderedDict'], [0],
       '`deque` 는 양쪽 끝에서 넣고 빼기가 O(1) 입니다. `Counter` 는 개수 세기, `defaultdict` 는 기본값이 있는 딕셔너리, `OrderedDict` 는 순서를 다루는 딕셔너리입니다.')

if __name__ == '__main__':
    preview(b)
