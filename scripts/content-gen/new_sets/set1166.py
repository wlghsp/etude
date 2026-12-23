import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1166: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 2 — 1155 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1155 는 Top-K(slowest)·k 개 병합·경쟁 순위·팀별 Top-N·버전 정렬. 여기서는 흐르는 값의 중앙값(힙 둘), 섞인 숫자를 숫자로 정렬하는 이름 정렬,
#   빈도 Top-K(동점 규칙), 어제·오늘 순위 변화를 다룬다. 1155 의 sort_versions 는 점으로 나뉜 숫자만, 여기 natural_sort 는 글자와 숫자가 섞인 이름이다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.0초, 값마다 정렬하거나 insort 하는 풀이는 17초(40만 개)


b = SetBuilder(1166, '정렬과 힙으로 풀기 2: 흐르는 중앙값, 숫자가 섞인 이름 정렬, 자주 나온 오류 K 개, 순위 변화',
               '파이썬 solution 함수를 써서 정렬·힙 문제를 더 풉니다. 응답 시간이 하나씩 들어올 때마다 중앙값(힙 두 개), web2 가 web10 보다 앞에 오는 이름 정렬, '
               '가장 자주 나온 오류 메시지 K 개(동점 규칙), 어제와 오늘의 순위 변화를 구합니다.',
               'linux', '알고리즘', 132, 65, '📊',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1166)
b.use_case = '값이 계속 들어오는 상황의 중앙값, 사람이 읽기 좋은 호스트 이름 순서, 동점까지 정한 Top-K 와 순위 비교를 큰 데이터에서도 바로 낼 수 있어요.'


fn(b, 'running_median', '응답 시간이 들어올 때마다 중앙값', 'times',
    r'''
응답 시간이 `times` 에 들어온 순서대로 있습니다. 값이 하나 들어올 때마다 **지금까지 들어온 값의 중앙값**을 구해 차례로 반환하세요. 개수가 짝수면 가운데 두 값 중 작은 것입니다.
''', r'''
1 ≤ `times` 의 길이 ≤ 400,000
''',
    [([120, 80, 300, 95, 40],),
     ([5, 5],)],
    ['들어올 때마다 정렬해 보면 이렇습니다.\n\n- 120 → 가운데 120\n- 80, 120 → 둘 중 작은 80\n- 80, 120, 300 → 120\n- 80, 95, 120, 300 → 95 와 120 중 95\n- 40, 80, 95, 120, 300 → 95',
     '처음에 5, 다음에는 5 와 5 중 작은 것이라 역시 5 입니다.'],
    '작은 절반은 최대 힙(`heapq` 에 음수로 넣기), 큰 절반은 최소 힙에 두고, 작은 쪽이 같거나 하나 더 많게 맞추세요. 그러면 중앙값은 작은 쪽 맨 위(`-lo[0]`)입니다. 값마다 정렬하거나 `bisect.insort` 로 리스트에 끼우면 40만 개에서 시간이 모자랍니다.',
    r'''
import heapq

def solution(times):
    low, high = [], []                  # 작은 절반(음수로 넣어 최대 힙), 큰 절반(최소 힙)
    answer = []
    for x in times:
        if not low or x <= -low[0]:
            heapq.heappush(low, -x)
        else:
            heapq.heappush(high, x)
        if len(low) > len(high) + 1:
            heapq.heappush(high, -heapq.heappop(low))
        elif len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        answer.append(-low[0])
    return answer
''', r'''
값마다 힙 넣기·옮기기 O(log N). heapq 는 최소 힙뿐이라 음수로 넣어 최대 힙처럼 쓴다
p99 같은 다른 백분위는 두 힙의 크기 비율을 99:1 로 맞추면 같은 방식으로 된다(정확한 값이 필요 없으면 근사 알고리즘을 쓴다)
''',
    gen=r'''
import random, heapq
def cases():
    r = random.Random(11661)
    cs = ['', '7\n', '5\n3\n', '1\n2\n3\n4\n', '9\n9\n9\n1\n', '10\n1\n10\n1\n5\n']
    cs += [''.join(f'{r.randint(0, 20)}\n' for _ in range(40)), ''.join(f'{r.randint(-1000, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11662)
    return ''.join(f'{r.randint(1, 10 ** 6)}\n' for _ in range(400000))
''',
    read='(I(t),)', show='"\\n".join(map(str, r))',
    brute=r'''
import random, heapq
def solve(inp):
    lo, hi, out = [], [], []
    for x in inp.split('\n'):
        if not x.strip(): continue
        v = int(x)
        if not lo or v <= -lo[0]: heapq.heappush(lo, -v)
        else: heapq.heappush(hi, v)
        if len(lo) > len(hi) + 1: heapq.heappush(hi, -heapq.heappop(lo))
        elif len(hi) > len(lo): heapq.heappush(lo, -heapq.heappop(hi))
        out.append(str(-lo[0]))
    return '\n'.join(out)
''')

fn(b, 'natural_sort', '숫자가 섞인 호스트 이름 정렬', 'names',
    r'''
호스트 이름 `names` 를 사람이 보기 좋은 순서로 정렬해 반환하세요. 글자로만 정렬하면 `web10` 이 `web2` 앞에 오지만, 여기서는 `web2` 가 먼저여야 합니다.

이름을 **이어진 숫자 덩어리와 나머지 글자 덩어리**로 나눠 앞에서부터 비교합니다. `web2-b` 는 `web`, `2`, `-b` 입니다.

- 숫자끼리는 수의 크기로, 글자끼리는 문자열로 비교합니다. 숫자와 글자가 만나면 숫자가 앞입니다.
- 앞이 모두 같으면 먼저 끝나는 이름이 앞입니다.
- `web02` 와 `web2` 처럼 그래도 같으면 이름 전체를 문자열로 비교합니다.
''', r'''
1 ≤ `names` 의 길이 ≤ 300
''',
    [(['web10', 'web2', 'db-3', 'web1', 'db-12', 'web2-b'],),
     (['web2', 'web02'],)],
    ['- 첫 덩어리 `db-` 가 `web` 보다 앞 → db-3, db-12 (3 < 12)\n- web 뒤의 숫자는 1 < 2 < 10 → web1, web2, web10\n- `web2` 와 `web2-b` 는 앞이 같고 `web2` 가 먼저 끝남 → web2, web2-b',
     '둘 다 web 과 2 라 같습니다. 이름 전체를 비교하면 `0` 이 `2` 보다 앞이라 web02, web2 순서입니다.'],
    '`re.findall(r"\\d+|\\D+", 이름)` 으로 덩어리를 나누고, 숫자 덩어리는 `(0, 정수)`, 글자 덩어리는 `(1, 문자열)` 로 바꾼 리스트를 키로 쓰세요. 숫자와 글자가 같은 자리에서 만나도 튜플 첫 칸 덕분에 비교 오류가 나지 않습니다. 마지막 동점은 키를 `(덩어리 리스트, 이름)` 으로 두면 해결됩니다.',
    r'''
import re

def solution(names):
    def key(name):
        parts = re.findall(r'\d+|\D+', name)
        # 숫자와 글자를 바로 비교하면 오류가 나므로 앞에 종류를 붙인다
        return [(0, int(p)) if p.isdigit() else (1, p) for p in parts], name
    return sorted(names, key=key)
''', r'''
문자열 그대로 정렬하면 web10 이 web2 앞에 온다. ls -v, sort -V 가 비슷한 일을 한다(규칙은 조금씩 다르다)
int 와 str 을 직접 비교하면 TypeError 라, 종류를 나타내는 첫 칸을 붙여 비교 가능한 튜플로 만든다
''',
    gen=r'''
import random, re
def cases():
    r = random.Random(11663)
    cs = ['web1\n', 'web10\nweb2\nweb1\n', 'db-10a\ndb-9b\ndb-10\n', 'node02\nnode2\nnode1\n', 'a\nA\nb\nB\n', 'v1.10\nv1.9\nv1.10.1\n', '10\n9\nx\n']
    pre = ['web', 'db-', 'cache', 'node-a', 'rack', 'x']
    cs.append(''.join(f'{r.choice(pre)}{r.randint(0, 120)}{r.choice(["", "-b", "b", "-" + str(r.randint(0, 20))])}\n' for _ in range(300)))
    return cs
''',
    read='([x for x in L if x.strip()],)', show='"\\n".join(map(str, r))', big=False,
    brute=r'''
import random, re
def key(s):
    return ([(0, int(p)) if p.isdigit() else (1, p) for p in re.findall(r'\d+|\D+', s)], s)
def solve(inp):
    return '\n'.join(sorted((x for x in inp.split('\n') if x.strip()), key=key))
''')

fn(b, 'topk_frequent', '가장 자주 나온 오류 메시지 K 개', 'k, messages',
    r'''
오류 메시지 목록 `messages` 에서 **가장 많이 나온 메시지 `k` 개**를 골라 `[메시지, 횟수]` 로 묶고, 많은 것부터 반환하세요. 횟수가 같으면 메시지 문자열순입니다. 종류가 `k` 보다 적으면 있는 만큼만 담습니다.
''', r'''
1 ≤ `k`
0 ≤ `messages` 의 길이 ≤ 300,000
''',
    [(2, ['E500 timeout', 'E503 conn', 'E500 timeout', 'E401 auth', 'E503 conn', 'E401 auth', 'E500 timeout']),
     (5, ['E404', 'E404'])],
    ['세어 보면 E500 timeout 3번, E503 conn 2번, E401 auth 2번입니다. 둘째 자리는 횟수가 같은 둘 중 문자열이 앞서는 E401 auth 입니다.',
     '종류가 하나뿐이라 E404, 2 하나만 담습니다.'],
    '`collections.Counter` 로 세고, `heapq.nsmallest(K, 항목들, key=lambda t: (-횟수, 메시지))` 로 뽑으세요. `Counter.most_common(K)` 은 동점일 때 처음 나온 순서라 이 규칙과 다릅니다. 종류마다 `list.count` 를 부르면 30만 줄 × 5만 종류입니다.',
    r'''
import heapq
from collections import Counter

def solution(k, messages):
    count = Counter(messages)
    top = heapq.nsmallest(k, count.items(), key=lambda x: (-x[1], x[0]))
    return [[message, n] for message, n in top]
''', r'''
세기 O(N) + 뽑기 O(종류 log K). most_common 은 동점 순서가 '처음 나온 순'이라 결과가 입력 순서에 따라 바뀐다
셸: sort | uniq -c | sort -k1,1nr -k2 | head -K (메시지에 공백이 있으면 -k2 가 줄 끝까지 비교한다)
''',
    gen=r'''
import random, collections, heapq
def gen(r, n, kinds, k):
    msgs = [f'E{r.randint(1000, 9999)} {r.choice(["disk", "conn", "auth", "timeout", "oom"])}_{i}' for i in range(kinds)]
    w = [1 / (i + 1) for i in range(kinds)]
    return f'{k}\n' + ''.join(m + '\n' for m in r.choices(msgs, weights=w, k=n))
def cases():
    r = random.Random(11665)
    cs = ['3\n', '1\nE1 a\n', '2\nE1 a\nE2 b\nE1 a\n', '5\nx\ny\n', '2\nb\na\nb\na\nc\n', '1\nE10 x y\nE10 x y\nE10 x\n']
    cs += [gen(r, 50, 8, 3), gen(r, 3000, 300, 10)]
    return cs
def big():
    return gen(random.Random(11666), 300000, 50000, 20)
''',
    read='(int(t[0]), [x for x in L[1:] if x.strip()])', show='"\\n".join(f"{n} {m}" for m, n in r)',
    brute=r'''
import random, collections, heapq
def solve(inp):
    ls = inp.split('\n')
    k = int(ls[0])
    c = collections.Counter(x for x in ls[1:] if x.strip())
    return '\n'.join(f'{n} {m}' for m, n in heapq.nsmallest(k, c.items(), key=lambda t: (-t[1], t[0])))
''')

fn(b, 'rank_change', '어제와 오늘의 순위 변화', 'yesterday, today',
    r'''
어제와 오늘의 점수표 `yesterday`, `today` 에 `[이름, 점수]` 가 들어 있습니다. 점수가 높을수록 순위가 높고, **동점이면 같은 순위**이며 다음 순위는 그 인원만큼 건너뜁니다(1, 2, 2, 4).

오늘 상위 **10명**을 점수가 높은 순서(같으면 이름순)로 `[순위, 이름, 점수, 변화]` 로 묶어 반환하세요. 변화는 문자열입니다.

- 순위가 두 칸 오르면 `"+2"`, 한 칸 내리면 `"-1"`, 그대로면 `"+0"`
- 어제 없던 사람은 `"NEW"`
''', r'''
0 ≤ `yesterday` 의 길이 ≤ 100,000
1 ≤ `today` 의 길이 ≤ 100,000
''',
    [([['kim', 70], ['lee', 90], ['park', 80], ['choi', 60]], [['kim', 95], ['lee', 90], ['park', 90], ['jung', 85], ['choi', 50]]),
     ([], [['kim', 10]])],
    ['어제 순위는 lee 1, park 2, kim 3, choi 4 입니다. 오늘은 이렇습니다.\n\n- kim 95 → 1등, 어제 3등이라 +2\n- lee 90, park 90 → 동점으로 둘 다 2등. lee 는 1등에서 내려와 -1, park 는 그대로 +0\n- jung 85 → 앞에 세 명이라 4등, 어제 없었으니 NEW\n- choi 50 → 5등, 어제 4등이라 -1',
     '어제 기록이 없으니 kim 은 1등, 10점, NEW 입니다.'],
    '하루씩 `(-점수, 이름)` 으로 정렬한 뒤 앞사람과 점수가 같으면 그 순위를, 아니면 `위치 + 1` 을 주세요. 어제 순위는 딕셔너리에 담아 두고 오늘 상위 10명만 찾아봅니다. 부호는 `f"{d:+d}"` 로 붙습니다.',
    r'''
def ranks(scores):
    rows = sorted(scores, key=lambda x: (-x[1], x[0]))
    rank = {}
    for i, (name, score) in enumerate(rows):
        if i and score == rows[i - 1][1]:
            rank[name] = rank[rows[i - 1][0]]       # 앞사람과 동점이면 같은 순위
        else:
            rank[name] = i + 1
    return rows, rank

def solution(yesterday, today):
    _, old = ranks(yesterday)
    rows, new = ranks(today)
    answer = []
    for name, score in rows[:10]:
        change = f'{old[name] - new[name]:+d}' if name in old else 'NEW'
        answer.append([new[name], name, score, change])
    return answer
''', r'''
정렬 한 번에 순위가 다 나온다. 경쟁 순위(1,2,2,4)는 '앞 사람과 같으면 그 순위' 로, 조밀 순위(1,2,2,3)는 '서로 다른 점수의 수' 로 준다
변화 0 도 +0 으로 적어 '그대로' 와 '없음' 을 구분한다
''',
    gen=r'''
def gen(r, n, keep, hi):
    names = [f'u{i:05d}' for i in range(int(n * 1.2))]
    y = r.sample(names, n)
    t = r.sample(y, int(n * keep)) + r.sample([x for x in names if x not in set(y)], n - int(n * keep))
    return ('--- yesterday\n' + ''.join(f'{x} {r.randint(0, hi)}\n' for x in y) +
            '--- today\n' + ''.join(f'{x} {r.randint(0, hi)}\n' for x in t))
def cases():
    r = random.Random(11667)
    cs = ['--- yesterday\n--- today\n', '--- yesterday\n--- today\nkim 10\n', '--- yesterday\nkim 10\nlee 20\n--- today\nkim 30\nlee 20\n',
          '--- yesterday\na 5\nb 5\nc 1\n--- today\nc 9\nb 5\na 5\n']
    cs += [gen(r, 15, 0.8, 10), gen(r, 3000, 0.9, 200)]
    return cs
def big():
    r = random.Random(11668)
    names = [f'u{i:06d}' for i in range(150000)]
    y = names[:100000]; t = names[30000:130000]
    return ('--- yesterday\n' + ''.join(f'{x} {r.randint(0, 10 ** 6)}\n' for x in y) +
            '--- today\n' + ''.join(f'{x} {r.randint(0, 10 ** 6)}\n' for x in t))
''',
    read='tuple([[x.split()[0], int(x.split()[1])] for x in p.split("\\n")[1:] if x.strip()] for p in s.split("--- today")) if "--- today" in s and s.split("--- today")[1].strip() else None', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def ranks(rows):
    rows = sorted(rows, key=lambda t: (-t[1], t[0]))
    rk = {}
    for i, (n, s) in enumerate(rows):
        rk[n] = rk[rows[i - 1][0]] if i and s == rows[i - 1][1] else i + 1
    return rows, rk
def solve(inp):
    y, t, cur = [], [], None
    for x in inp.split('\n'):
        if x == '--- yesterday': cur = y
        elif x == '--- today': cur = t
        elif x.strip() and cur is not None:
            n, s = x.split(); cur.append((n, int(s)))
    _, yr = ranks(y)
    rows, tr = ranks(t)
    out = []
    for n, s in rows[:10]:
        d = f'{yr[n] - tr[n]:+d}' if n in yr else 'NEW'
        out.append(f'{tr[n]} {n} {s} {d}')
    return '\n'.join(out)
''')

if __name__ == '__main__':
    preview(b)
