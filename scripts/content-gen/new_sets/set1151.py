import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1151: 알고리즘 단원 130(복잡도 감각) 코드 실습 — 1150(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "알고리즘 분야 작업 시작하자" → 계획안 "진행", "일단 파이썬으로만". 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 모든 문제가 "이미 맞게 동작하지만 느린 코드"를 준다: 예시·숨은 입력은 처음부터 통과하고, 큰 입력의 시간 한도만 실패한다(무행동 실패).
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초): 바른 풀이의 큰 입력 조건 전체(기준 풀이 계산 포함) dedup 0.4·unmonitored 0.4·ip_count 0.5·round_robin 1.5·percentile 0.3초,
#   처음 코드는 모두 timeout 40 에 걸림(round_robin 은 15만 건에서 5.1초라 40만 건으로 늘림).
# 겹침: 새 분야라 기존 세트 없음. 단원 131(해시와 집합)·135(스택과 큐)가 set·deque 를 자세히 다루고, 여기서는 "왜 느린가"만 다룬다.


b = SetBuilder(1151, '느린 스크립트를 빠르게: 데이터가 커져도 시간 안에 끝나게 고치기',
               '이미 맞는 답을 내지만 데이터가 커지면 끝나지 않는 python3 스크립트 다섯 개를 고칩니다. 중복 제거, 두 목록 대조, IP 세기, 작업 대기열, 백분위 계산에서 '
               '반복 한 번마다 데이터 크기만큼 일하는 곳을 찾아 바꾸고, 많은 데이터에서도 빠르게 만듭니다.',
               'linux', '알고리즘', 130, 20, '⏱️',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: collections", "url": "https://docs.python.org/3/library/collections.html"}], 1151)
b.use_case = '작은 데이터로는 멀쩡하던 스크립트가 운영 데이터에서 멈출 때, 반복 안의 숨은 반복을 찾아 몇 줄만 바꿔 고칠 수 있어요.'


fn(b, 'dedup', '중복 요청 ID 걸러내기', 'ids',
    r'''
요청 ID 목록 `ids` 에서 중복을 없애고, **처음 나온 순서대로** 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. ID 가 20만 개면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `ids` 의 길이 ≤ 200,000
''',
    [(['req-7', 'req-3', 'req-7', 'req-9', 'req-3', 'req-1'],),
     (['b', 'a', 'b'],)],
    ['앞에서부터 보면서 처음 보는 ID 만 남깁니다.\n\n- `req-7`, `req-3` → 처음이라 남김\n- `req-7` → 이미 나옴, 버림\n- `req-9` → 남김\n- `req-3` → 이미 나옴, 버림\n- `req-1` → 남김',
     '두 번째 `b` 만 버립니다. 글자 순서로 정렬하지 않으니 `b` 가 `a` 보다 앞입니다.'],
    'ID 하나를 볼 때마다 하는 일 중에서, 지금까지 모은 개수만큼 시간이 드는 것이 있습니다. "이미 봤나"를 확인하는 방법을 바꾸되, 처음 나온 순서는 지켜야 합니다.',
    r'''
def solution(ids):
    seen = set()
    answer = []
    for x in ids:
        if x not in seen:
            seen.add(x)
            answer.append(x)
    return answer
''', r'''
리스트의 in 은 O(n), 집합의 in 은 평균 O(1) 이다. 20만 줄이면 200억 번 비교 대 20만 번이다
순서가 필요 없으면 set 하나로, 순서가 필요하면 set(확인용) + list(순서용) 또는 dict.fromkeys(...) 를 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(1151)
    cs = ['', 'a\n', 'a\na\na\n', 'b\na\nb\nc\na\n', 'req-1\nreq-2\nreq-1\n\nreq-3\n']
    for n in (10, 50, 300):
        cs.append(''.join(f'req-{r.randint(1, n // 2)}\n' for _ in range(n)))
    return cs
def big():
    r = random.Random(11511)
    return ''.join(f'req-{r.randint(1, 100000)}\n' for _ in range(200000))
''',
    read='([x for x in L if x],)', show='"\\n".join(map(str, r))',
    start=r'''
def solution(ids):
    answer = []
    for x in ids:
        if x not in answer:
            answer.append(x)
    return answer
''',
    brute=r'''
def solve(inp):
    seen, out = set(), []
    for x in inp.split('\n'):
        if x and x not in seen:
            seen.add(x); out.append(x)
    return '\n'.join(out)
''')

fn(b, 'unmonitored', '모니터링에 빠진 서버 찾기', 'assets, monitored',
    r'''
자산 목록 `assets` 에는 있지만 모니터링 목록 `monitored` 에는 **없는** 서버를 찾아, 자산 목록 순서대로 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 두 목록이 10만 대씩이면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
0 ≤ `assets`, `monitored` 의 길이 ≤ 100,000
한 목록 안에 같은 서버가 두 번 나오지 않습니다
''',
    [(['web-01', 'web-02', 'db-01', 'cache-01'], ['db-01', 'web-01', 'web-03']),
     (['web-01'], ['web-01'])],
    ['자산을 하나씩 모니터링 목록에서 찾아봅니다.\n\n- `web-01`, `db-01` → 있음\n- `web-02`, `cache-01` → **없음**, 답에 넣음\n\n`web-03` 은 모니터링에만 있는 서버라 상관없습니다.',
     '빠진 서버가 없으니 빈 리스트입니다.'],
    '자산 한 대를 확인할 때마다 모니터링 목록 몇 대를 보게 되는지 세어 보세요. 10만 × 10만이면 얼마일까요? 반복 밖에서 한 번 준비해 두면 대당 확인이 거의 한 번으로 끝나는 방법이 있습니다.',
    r'''
def solution(assets, monitored):
    watched = set(monitored)
    return [host for host in assets if host not in watched]
''', r'''
집합을 만드는 데 O(M), 확인은 대당 O(1) 이라 전체 O(N + M) 이다
반복 안에서 set(monitored) 를 만들면 매번 O(M) 이라 다시 느려진다. 바꾸는 것은 반복 밖에서 한 번
''',
    gen=r'''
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
''',
    read='(L[1:1+int(t[0])], L[1+int(t[0]):1+int(t[0])+int(t[1])])', show='"\\n".join(map(str, r))',
    start=r'''
def solution(assets, monitored):
    answer = []
    for host in assets:
        if host not in monitored:
            answer.append(host)
    return answer
''',
    brute=r'''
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
''')

fn(b, 'ip_count', 'IP 별 접속 수 세기', 'ips',
    r'''
접속 로그에서 뽑은 IP 목록 `ips` 를 받아, IP 마다 몇 번 나왔는지 `[IP, 횟수]` 로 묶어 반환하는 함수입니다. **횟수가 많은 것부터**, 같으면 IP 문자열 순서로 담습니다.

편집기의 코드는 답은 맞지만 느립니다. 20만 건에 서로 다른 IP 가 5만 개면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `ips` 의 길이 ≤ 200,000
''',
    [(['10.0.0.5', '10.0.0.7', '10.0.0.5', '10.0.0.12', '10.0.0.7', '10.0.0.5'],),
     (['10.0.0.9', '10.0.0.10'],)],
    ['`10.0.0.5` 가 3번, `10.0.0.7` 이 2번, `10.0.0.12` 가 1번 나왔습니다. 많은 것부터 담습니다.',
     '둘 다 1번이라 **문자열 순서**로 정합니다. 글자로 비교하면 `10.0.0.10` 이 `10.0.0.9` 보다 앞입니다(`1` < `9`).'],
    '서로 다른 IP 하나마다 무엇을 다시 하는지 보세요. 서로 다른 IP 가 U 개면 N×U 번입니다. 로그를 한 번만 훑으면서 IP 마다 개수를 더해 가는 방법을 찾으세요.',
    r'''
from collections import Counter

def solution(ips):
    count = Counter(ips)
    return sorted(([ip, k] for ip, k in count.items()), key=lambda x: (-x[1], x[0]))
''', r'''
Counter 는 한 번 훑어 O(N) 으로 센다. 정렬은 서로 다른 IP 수 U 에 대해 O(U log U)
같은 계산을 셸로 하면 sort | uniq -c | sort -rn 이다. 이것도 정렬 기반이라 큰 로그에서 버틴다
''',
    gen=r'''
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
''',
    read='([x for x in L if x],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    start=r'''
def solution(ips):
    answer = []
    for ip in set(ips):
        answer.append([ip, ips.count(ip)])
    answer.sort(key=lambda x: (-x[1], x[0]))
    return answer
''',
    brute=r'''
from collections import Counter
def solve(inp):
    c = Counter(x for x in inp.split('\n') if x)
    return '\n'.join(f'{ip} {k}' for ip, k in sorted(c.items(), key=lambda t: (-t[1], t[0])))
''')

fn(b, 'round_robin', '작업 대기열 돌리기', 'jobs',
    r'''
작업 목록 `jobs` 에는 `[이름, 남은 칸 수]` 가 줄 선 순서대로 들어 있습니다. 맨 앞 작업을 꺼내 **한 칸** 처리합니다. 다 끝났으면 내보내고, 남았으면 맨 뒤에 다시 줄 세웁니다. **끝난 순서대로** 이름을 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. 작업이 40만 개면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 400,000
1 ≤ 남은 칸 수
''',
    [([['backup', 3], ['report', 1], ['index', 2]],),
     ([['a', 2], ['b', 2]],)],
    ['대기열이 이렇게 바뀝니다.\n\n1. `backup` 처리(2 남음) → 맨 뒤로\n2. `report` 처리 → **끝**\n3. `index` 처리(1 남음) → 맨 뒤로\n4. `backup` 처리(1 남음) → 맨 뒤로\n5. `index` 처리 → **끝**\n6. `backup` 처리 → **끝**',
     '한 칸씩 번갈아 처리하니 `a` 가 먼저 끝나고 바로 뒤에 `b` 가 끝납니다.'],
    '맨 앞에서 하나를 꺼낼 때 리스트 안에서 무슨 일이 일어나는지 생각해 보세요(나머지 원소는 어디로 가나요?). 앞에서 꺼내고 뒤에 넣는 일이 둘 다 빠른 자료구조가 표준 라이브러리 `collections` 에 있습니다.',
    r'''
from collections import deque

def solution(jobs):
    queue = deque(jobs)
    answer = []
    while queue:
        name, left = queue.popleft()
        if left == 1:
            answer.append(name)
        else:
            queue.append([name, left - 1])
    return answer
''', r'''
list.pop() (맨 뒤)은 O(1) 이지만 pop(0) 과 insert(0, x) 는 O(n) 이다
큐는 deque, 스택은 list 의 append/pop 이 표준이다
''',
    gen=r'''
def cases():
    r = random.Random(11516)
    cs = ['', 'a 1\n', 'a 3\nb 1\n', 'a 2\nb 2\nc 1\n']
    for n in (10, 200):
        cs.append(''.join(f'job{i} {r.randint(1, 4)}\n' for i in range(n)))
    return cs
def big():
    r = random.Random(11517)
    return ''.join(f'job{i} {r.randint(1, 3)}\n' for i in range(400000))
''',
    read='([[x.split()[0], int(x.split()[1])] for x in L if x.strip()],)', show='"\\n".join(map(str, r))',
    start=r'''
def solution(jobs):
    queue = list(jobs)
    answer = []
    while queue:
        name, left = queue.pop(0)
        if left == 1:
            answer.append(name)
        else:
            queue.append([name, left - 1])
    return answer
''',
    brute=r'''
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
''')

fn(b, 'percentile', '백분위 여러 개 구하기', 'times, percents',
    r'''
응답 시간 목록 `times` 와 백분위 목록 `percents` 를 받아, 백분위마다 그 값을 차례로 반환하는 함수입니다. 응답 시간이 N 개일 때 백분위 p 의 값은 **작은 것부터 `ceil(p × N / 100)` 번째** 응답 시간입니다.

편집기의 코드는 답은 맞지만 느립니다. 응답 시간 10만 개에 백분위 2천 개를 물으면 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `times` 의 길이 ≤ 100,000
1 ≤ `percents` 의 길이 ≤ 2,000
1 ≤ 백분위 ≤ 100
''',
    [([120, 80, 300, 95, 110], [50, 90, 100]),
     ([7, 3], [50, 51])],
    ['작은 것부터 늘어놓으면 80, 95, 110, 120, 300 입니다. N = 5 입니다.\n\n- 50 → 5 × 0.5 = 2.5, 올림하면 3번째 → **110**\n- 90 → 4.5, 올림하면 5번째 → **300**\n- 100 → 5번째 → **300**',
     '작은 것부터 3, 7 입니다. 50 은 딱 1번째라 **3**, 51 은 1.02 를 올림해 2번째라 **7** 입니다.'],
    '백분위 하나를 구할 때마다 무엇을 처음부터 다시 하는지 보세요. 그 결과는 백분위가 바뀌어도 달라지지 않습니다.',
    r'''
import math

def solution(times, percents):
    ordered = sorted(times)
    answer = []
    for p in percents:
        k = math.ceil(p * len(times) / 100)
        answer.append(ordered[k - 1])
    return answer
''', r'''
정렬 O(N log N) 을 Q 번 하면 O(Q·N log N), 한 번만 하면 O(N log N + Q)
반복 안에서 결과가 바뀌지 않는 계산(정렬, 집합 만들기, 정규식 컴파일)은 반복 밖으로 뺀다
''',
    gen=r'''
import random, math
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
''',
    read='(I(t[1:1+int(t[0])]), I(t[1+int(t[0]):]))', show='"\\n".join(map(str, r))',
    start=r'''
import math

def solution(times, percents):
    answer = []
    for p in percents:
        ordered = sorted(times)
        k = math.ceil(p * len(times) / 100)
        answer.append(ordered[k - 1])
    return answer
''',
    brute=r'''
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
''')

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
