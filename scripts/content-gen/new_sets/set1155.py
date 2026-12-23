import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1155: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 — 1154(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 큰 입력은 "가장 큰 것을 K 번 다시 찾기"·"그룹마다 전체 다시 훑기" 같은 O(n·K) 풀이가 떨어지는 문제(1·4)에만 둔다.
#   병합(2)·순위(3)·버전 정렬(5)은 정렬 한 번이면 되는 문제라 정확성(키·동점·형식)만 본다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 아래 각 Lab 주석.
# 겹침: 1154 는 정렬 키·힙의 뜻과 한 번 쓰는 정렬, 이 세트는 숨은 입력으로 채점하는 프로그램이다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.0초, 매번 max 로 꺼내는 O(n·K) 풀이는 timeout 30


b = SetBuilder(1155, '정렬로 풀기: 가장 느린 K 개, 로그 합치기, 동점 순위, 팀별 상위 3명, 버전 정렬',
               '파이썬 solution 함수를 써서 정렬 키와 힙으로 운영 데이터를 다룹니다. 가장 느린 요청 K 개, 시각순 로그 여러 개 합치기, 동점이 있는 순위, 팀마다 상위 3명, '
               '`1.10.0` 과 `1.9.2` 를 바르게 놓는 버전 정렬을 씁니다.',
               'linux', '알고리즘', 132, 60, '🥇',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1155)
b.use_case = '순위표, 느린 요청 보고서, 여러 서버 로그 합치기처럼 "어떤 순서로 보여 줄지"를 동점·형식까지 정확히 맞춰 만들 수 있어요.'


fn(b, 'slowest', '가장 느린 요청 K 개', 'k, logs',
    r'''
요청 기록 `logs` 에 `[경로, 응답 시간]` 이 들어 있습니다. **응답 시간이 긴 것부터 `k` 개**를 골라 같은 모양으로 반환하세요. 시간이 같으면 경로 문자열순입니다. 기록이 `k` 개보다 적으면 있는 만큼만 담습니다.
''', r'''
1 ≤ `k`
0 ≤ `logs` 의 길이 ≤ 200,000
경로와 시간이 모두 같은 기록도 따로따로 셉니다
''',
    [(3, [['/api/orders', 120], ['/api/search', 940], ['/login', 35], ['/api/cart', 940], ['/api/orders', 610]]),
     (2, [['/a', 5]])],
    ['긴 것부터 940, 940, 610, 120, 35 입니다. 앞의 셋을 고르되, 940 이 둘이라 경로가 앞서는 `/api/cart` 를 `/api/search` 보다 먼저 담습니다. 셋째는 610 인 `/api/orders` 입니다.',
     '기록이 하나뿐이라 `/a`, 5 하나만 담습니다.'],
    '가장 큰 것을 찾아 빼고, 또 찾아 빼는 일을 K 번 하면 K×n 입니다. 큰 입력은 K 가 수천이라 그 방법으로는 시간이 모자랍니다. 정렬 키 `(-시간, 경로)` 를 정하고, 정렬 한 번이나 크기 K 인 힙으로 뽑으세요.',
    r'''
import heapq

def solution(k, logs):
    return heapq.nsmallest(k, logs, key=lambda x: (-x[1], x[0]))
''', r'''
nsmallest 에 (-시간, 경로) 키를 주면 '긴 것부터, 같으면 경로순' 위 K 개가 O(n log K) 로 나온다
sorted(rows, key=...)[:k] 도 O(n log n) 이라 충분히 빠르다. 느린 것은 K 번 max 를 다시 찾는 O(n·K) 방법
''',
    gen=r'''
import random, heapq
def gen(r, n, k, paths):
    return f'{k}\n' + ''.join(f'/api/{r.randint(1, paths)} {r.randint(1, 5000)}\n' for _ in range(n))
def cases():
    r = random.Random(11551)
    cs = ['3\n', '1\n/a 5\n', '5\n/a 5\n/b 7\n', '2\n/b 9\n/a 9\n/c 9\n', '2\n/a 10\n/a 9\n/a 10\n']
    cs += [gen(r, 50, 5, 4), gen(r, 800, 30, 20)]
    return cs
def big():
    return gen(random.Random(11552), 200000, 3000, 500)
''',
    read='(int(t[0]), [[x.split()[0], int(x.split()[1])] for x in L[1:] if x.strip()])', show='"\\n".join(f"{y} {x}" for x, y in r)',
    brute=r'''
import random, heapq
def parse(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    if not ls: return 0, []
    k = int(ls[0]); rows = []
    for x in ls[1:]:
        p, ms = x.split(); rows.append((int(ms), p))
    return k, rows
def solve(inp):
    k, rows = parse(inp)
    return '\n'.join(f'{ms} {p}' for ms, p in heapq.nsmallest(k, rows, key=lambda t: (-t[0], t[1])))
''')

fn(b, 'merge_logs', '서버 로그 여러 개를 시각순으로 합치기', 'files',
    r'''
서버마다 로그 파일이 하나씩 있습니다. `files` 의 각 원소가 파일 하나이고, 그 안에 로그가 문자열로 들어 있습니다. 로그는 `"2026-12-09T10:00:05 메시지"` 처럼 시각으로 시작하고, **파일 안에서는 이미 시각순**입니다.

모든 로그를 **시각순으로** 합친 리스트를 반환하세요. 시각이 같으면 앞 파일의 로그가 먼저이고, 같은 파일 안에서는 원래 순서를 지킵니다.
''', r'''
1 ≤ `files` 의 길이 ≤ 12
''',
    [([['2026-12-09T10:00:01 web1 start', '2026-12-09T10:00:05 web1 GET /'], ['2026-12-09T10:00:02 web2 start', '2026-12-09T10:00:05 web2 GET /api']],),
     ([['2026-12-09T10:00:07 b', '2026-12-09T10:00:07 a'], []],)],
    ['시각만 보면 01초, 02초, 05초, 05초입니다.\n\n- 01초 `2026-12-09T10:00:01 web1 start`\n- 02초 `2026-12-09T10:00:02 web2 start`\n- 05초가 둘 → 앞 파일의 `2026-12-09T10:00:05 web1 GET /` 먼저, 그다음 `2026-12-09T10:00:05 web2 GET /api`',
     '시각이 같고 같은 파일이니 원래 순서 `2026-12-09T10:00:07 b`, `2026-12-09T10:00:07 a` 를 지킵니다. 메시지 글자로 정렬하면 순서가 바뀌어 틀립니다.'],
    '로그마다 (시각, 파일 번호, 줄 번호)를 붙여 정렬하면 동점 규칙까지 맞습니다. 정렬이 안정적이라는 점을 쓰면 시각만 키로 삼아도 됩니다.',
    r'''
def solution(files):
    rows = []
    for i, logs in enumerate(files):
        for j, line in enumerate(logs):
            rows.append((line.split(' ')[0], i, j, line))   # 시각, 파일 번호, 줄 번호
    rows.sort()
    return [row[3] for row in rows]
''', r'''
시각만으로 비교하고 동점을 정하지 않으면 메시지 글자로 비교돼 규칙이 깨진다. (시각, 파일 번호, 줄 번호)로 동점을 정한다
각 파일이 이미 정렬돼 있으니 heapq.merge 로 합치면 모든 로그를 메모리에 올리지 않고도 된다(sort -m 과 같다)
''',
    gen=r'''
import random, heapq
def gen(r, nf, n):
    out = ''
    for i in range(nf):
        ts = sorted(r.randint(0, 3600) for _ in range(r.randint(0, n)))
        out += f'=== node{i}.log\n' + ''.join(f'2026-12-09T10:{t // 60:02d}:{t % 60:02d} node{i} event{j}\n' for j, t in enumerate(ts))
    return out
def cases():
    r = random.Random(11553)
    cs = ['', '=== a.log\n', '=== a.log\nT1 a\nT3 a\n=== b.log\nT2 b\n',
          '=== a.log\nT1 a1\nT1 a2\n=== b.log\nT1 b1\n', '=== a.log\n=== b.log\nT5 b\n']
    cs += [gen(r, 3, 6), gen(r, 12, 80)]
    return cs
''',
    read='([[y for y in x.split("\\n")[1:] if y] for x in ("\\n"+s).split("\\n=== ")[1:]],)', show='"\\n".join(map(str, r))', big=False,
    brute=r'''
import random, heapq
def parse(inp):
    files, cur = [], None
    for x in inp.split('\n'):
        if x.startswith('=== '):
            cur = []; files.append(cur)
        elif x and cur is not None:
            cur.append(x)
    return files
def solve(inp):
    files = parse(inp)
    tagged = [[(line.split(' ', 1)[0], i, j, line) for j, line in enumerate(f)] for i, f in enumerate(files)]
    return '\n'.join(t[3] for t in heapq.merge(*tagged))
''')

fn(b, 'rank', '동점이 있는 순위 매기기', 'scores',
    r'''
점수표 `scores` 에 `[이름, 점수]` 가 들어 있습니다. 점수가 높은 것부터(같으면 이름순) `[순위, 이름, 점수]` 로 묶어 반환하세요.

**동점이면 순위가 같고**, 다음 순위는 그 인원만큼 건너뜁니다. 1등, 2등이 두 명, 그다음은 4등입니다.
''', r'''
1 ≤ `scores` 의 길이 ≤ 300
이름은 겹치지 않습니다
''',
    [([['kim', 820], ['lee', 950], ['park', 820], ['choi', 700], ['jung', 950]],),
     ([['a', 10], ['b', 30], ['c', 20]],)],
    ['- 950점: jung, lee → 두 명 모두 **1등**\n- 820점: kim, park → 앞에 두 명이 있으니 **3등**\n- 700점: choi → 앞에 네 명이 있으니 **5등**',
     '동점이 없으니 b(30) 1등, c(20) 2등, a(10) 3등입니다.'],
    '키 `(-점수, 이름)` 으로 정렬한 뒤 위에서부터 내려오며, 점수가 앞 사람과 다를 때만 순위를 "지금 위치(1부터)"로 바꾸세요. 같으면 앞 사람 순위를 그대로 씁니다.',
    r'''
def solution(scores):
    rows = sorted(scores, key=lambda x: (-x[1], x[0]))
    answer = []
    for i, (name, score) in enumerate(rows):
        if i == 0 or score != rows[i - 1][1]:
            rank = i + 1                # 앞사람과 점수가 다를 때만 순위를 바꾼다
        answer.append([rank, name, score])
    return answer
''', r'''
1,2,2,4 는 경기식 순위(SQL RANK), 1,2,2,3 은 DENSE_RANK 다. 보고서마다 어느 쪽인지 먼저 정한다
정렬 뒤 한 번 훑기라 O(n log n)
''',
    gen=r'''
def cases():
    r = random.Random(11554)
    cs = ['', 'kim 10\n', 'kim 10\nlee 10\n', 'a 5\nb 7\nc 7\nd 1\n', 'z 0\ny 100\nx 0\n']
    for n in (15, 300):
        names = r.sample([f'user{i:04d}' for i in range(5000)], n)
        cs.append(''.join(f'{u} {r.randint(0, 20) * 5}\n' for u in names))
    return cs
''',
    read='([[x.split()[0], int(x.split()[1])] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
def solve(inp):
    rows = []
    for x in inp.split('\n'):
        if x.strip():
            n, s = x.split(); rows.append((n, int(s)))
    rows.sort(key=lambda t: (-t[1], t[0]))
    out, rank = [], 0
    for i, (n, s) in enumerate(rows):
        if i == 0 or s != rows[i - 1][1]:
            rank = i + 1
        out.append(f'{rank} {n} {s}')
    return '\n'.join(out)
''')

fn(b, 'top_per_team', '팀마다 상위 3명', 'members',
    r'''
`members` 에 `[팀, 이름, 점수]` 가 들어 있습니다. 팀마다 점수가 높은 **3명까지** 골라 같은 모양으로 반환하세요. 팀은 이름순, 팀 안에서는 점수가 높은 순서(같으면 이름순)입니다.
''', r'''
1 ≤ `members` 의 길이 ≤ 150,000
''',
    [([['infra', 'kim', 82], ['data', 'lee', 91], ['infra', 'park', 95], ['infra', 'choi', 82], ['infra', 'jung', 70], ['data', 'han', 88]],),
     ([['web', 'b', 5], ['web', 'a', 5]],)],
    ['- data: lee 91, han 88 → 두 명뿐이라 모두\n- infra: park 95, 그다음 82점이 둘이라 이름순으로 choi 82, kim 82. 70점인 네 번째는 뺍니다',
     '점수가 5로 같아 이름순으로 web 의 a, b 입니다.'],
    '팀마다 전체 목록을 다시 훑으면 팀 수 × 전체 줄 수가 됩니다. 한 번 훑으며 `팀 -> 목록` 으로 나눠 담은 뒤, 팀마다 정렬하거나 `heapq.nsmallest(3, ...)` 로 뽑으세요.',
    r'''
from collections import defaultdict

def solution(members):
    teams = defaultdict(list)
    for team, name, score in members:
        teams[team].append([team, name, score])
    answer = []
    for team in sorted(teams):
        answer += sorted(teams[team], key=lambda x: (-x[2], x[1]))[:3]
    return answer
''', r'''
먼저 팀으로 나누고(해시), 팀마다 정렬해 앞의 3명을 고른다. 전체 O(n log n)
SQL 이라면 ROW_NUMBER() OVER (PARTITION BY team ORDER BY score DESC, name) <= 3 과 같은 결과다
''',
    gen=r'''
import random, heapq
def gen(r, n, teams):
    return ''.join(f'team{r.randint(1, teams):05d} user{i:06d} {r.randint(0, 50)}\n' for i in r.sample(range(10 ** 6), n))
def cases():
    r = random.Random(11555)
    cs = ['', 'infra kim 5\n', 'infra kim 5\ninfra lee 5\ninfra park 5\ninfra choi 5\n', 'b x 1\na y 2\nb z 3\n']
    cs += [gen(r, 40, 4), gen(r, 600, 50)]
    return cs
def big():
    return gen(random.Random(11556), 150000, 30000)
''',
    read='([[*x.split()[:2], int(x.split()[2])] for x in L if x.strip()],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
import random, heapq
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        if x.strip():
            t, n, s = x.split(); g.setdefault(t, []).append((-int(s), n))
    out = []
    for t in sorted(g):
        for s, n in heapq.nsmallest(3, g[t]):
            out.append(f'{t} {n} {-s}')
    return '\n'.join(out)
''')

fn(b, 'sort_versions', '버전 번호를 바르게 정렬하기', 'versions',
    r'''
배포된 버전 번호 목록 `versions` 를 **낮은 버전부터** 늘어놓아 반환하세요. 모양은 `1.9.2`, `v1.10.0`, `2.0` 처럼 점으로 나뉜 숫자이고, 앞에 `v` 가 붙기도 합니다.

- 칸마다 **숫자로** 비교합니다. `1.9.2` < `1.10.0` 입니다.
- 앞이 모두 같으면 칸 수가 적은 쪽이 먼저입니다. `1.2` < `1.2.0`
- `v` 만 다르면 같은 버전입니다. 같은 버전은 한 번만 담고, `v` 가 없는 표기가 있으면 그것을 씁니다.
''', r'''
1 ≤ `versions` 의 길이 ≤ 200
''',
    [(['1.10.0', '1.9.2', 'v1.2.10', '1.2.9', '2.0.0', '1.9.2'],),
     (['v2.0', '2.0', '1.2.0', '1.2'],)],
    ['숫자로 비교하면 1.2.9 < v1.2.10 < 1.9.2 < 1.10.0 < 2.0.0 입니다. 두 번 나온 1.9.2 는 한 번만 담습니다. 글자로 비교하면 1.10.0 이 1.9.2 앞으로 가 틀립니다.',
     '1.2 는 1.2.0 보다 칸이 적어 먼저입니다. `v2.0` 과 `2.0` 은 같은 버전이라 `v` 가 없는 2.0 하나만 남깁니다.'],
    '글자로 정렬하면 `1.10.0` 이 `1.9.2` 보다 앞에 옵니다. `v` 를 떼고 점으로 나눠 정수 튜플을 키로 쓰세요. 같은 튜플이 여러 표기로 오면 딕셔너리로 하나만 남깁니다.',
    r'''
def solution(versions):
    best = {}                           # 숫자로 바꾼 버전 -> 남길 표기
    for v in versions:
        key = tuple(int(p) for p in v.lstrip('v').split('.'))
        if key not in best or v < best[key]:
            best[key] = v
    return [best[key] for key in sorted(best)]
''', r'''
셸이라면 sort -V 가 버전 정렬을 한다. 정렬 키를 '사람이 생각하는 크기'로 바꾸는 것이 핵심
실제 semver 의 1.0.0-rc.1 같은 사전 배포 표기는 규칙이 더 있다. 그때는 packaging.version 같은 라이브러리를 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(11557)
    cs = ['', '1.0.0\n', '1.10.0\n1.9.2\n1.2.10\n', 'v2.0.0\n2.0.0\n1.0.0\n', '10.0\n9.10\n9.9.9\n', '1.2\n1.2.0\n']
    for n in (20, 200):
        cs.append(''.join(f'{"v" if r.random() < 0.3 else ""}{r.randint(0, 3)}.{r.randint(0, 12)}.{r.randint(0, 12)}\n' for _ in range(n)))
    return cs
''',
    read='([x.strip() for x in L if x.strip()],)', show='"\\n".join(map(str, r))', big=False,
    brute=r'''
def key(v):
    return tuple(int(p) for p in v.lstrip('v').split('.'))
def solve(inp):
    vs = {x.strip() for x in inp.split('\n') if x.strip()}
    best = {}
    for v in vs:
        k = key(v)
        if k not in best or v < best[k]:
            best[k] = v
    return '\n'.join(best[k] for k in sorted(best))
''')

b.choice('정렬을 몇 번 하나',
         '응답 시간 100만 개에서 **중앙값 하나**와 **가장 느린 20개**를 매분 보고합니다. 다음 중 비용이 **가장 큰 실수**는 무엇일까요?',
         '같은 정렬을 반복하는 곳을 찾으세요.',
         ['20개를 뽑으려고 한 개씩 꺼낼 때마다 전체를 다시 정렬한다', '`heapq.nlargest(20, xs)` 로 20개를 뽑는다', '한 번 정렬해 두고 중앙값과 뒤 20개를 함께 읽는다', '`statistics.median(xs)` 로 중앙값을 구한다'], 0,
         '꺼낼 때마다 정렬하면 정렬(O(n log n))을 20번 합니다. 나머지는 모두 한 번의 O(n log n) 이하입니다: 정렬 한 번으로 둘 다 읽기, 힙으로 20개(O(n log 20)), `median` 은 내부에서 한 번 정렬합니다.')

b.fill('정렬된 것 여러 개를 합치기',
       '시각순으로 정렬된 로그 파일 세 개를 메모리에 다 올리지 않고 시각순으로 합치는 코드입니다. 빈칸을 고르세요.',
       '정렬된 입력 여러 개를 하나로 "합치는" 함수입니다.',
       'import heapq\nfor line in heapq.{0}(open("a.log"), open("b.log"), open("c.log")):\n    print(line, end="")',
       ['merge', 'heapify', 'nlargest', 'heappop'], [0],
       '`heapq.merge` 는 각 입력의 맨 앞만 힙에 두고 가장 작은 것을 하나씩 내보냅니다. 입력이 이미 정렬돼 있어야 하고, 메모리는 입력 수만큼만 씁니다. 셸의 `sort -m` 과 같습니다. '
       '이 예는 줄 전체로 비교하므로 줄이 시각으로 시작해야 시각순이 됩니다.')

if __name__ == '__main__':
    preview(b)
