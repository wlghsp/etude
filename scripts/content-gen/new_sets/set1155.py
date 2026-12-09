import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1155: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 — 1154(퀴즈) 뒤. 코드 실습 5 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 큰 입력은 "가장 큰 것을 K 번 다시 찾기"·"그룹마다 전체 다시 훑기" 같은 O(n·K) 풀이가 떨어지는 문제(1·4)에만 둔다.
#   병합(2)·순위(3)·버전 정렬(5)은 정렬 한 번이면 되는 문제라 정확성(키·동점·형식)만 본다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 아래 각 Lab 주석.
# 겹침: 1154 는 정렬 키·힙의 뜻과 한 번 쓰는 정렬, 이 세트는 숨은 입력으로 채점하는 프로그램이다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.0초, 매번 max 로 꺼내는 O(n·K) 풀이는 timeout 30
TOPK = Lab('slowest', r'''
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
def gen(r, n, k, paths):
    return f'{k}\n' + ''.join(f'/api/{r.randint(1, paths)} {r.randint(1, 5000)}\n' for _ in range(n))
def cases():
    r = random.Random(11551)
    cs = ['3\n', '1\n/a 5\n', '5\n/a 5\n/b 7\n', '2\n/b 9\n/a 9\n/c 9\n', '2\n/a 10\n/a 9\n/a 10\n']
    cs += [gen(r, 50, 5, 4), gen(r, 800, 30, 20)]
    return cs
def big():
    return gen(random.Random(11552), 200000, 3000, 500)
''', '3\n/api/orders 120\n/api/search 940\n/login 35\n/api/cart 940\n/api/orders 610\n/health 2\n', big_limit=3)

MERGE = Lab('merge_logs', r'''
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
''', '=== web1.log\n2026-12-09T10:00:01 web1 start\n2026-12-09T10:00:05 web1 GET /\n=== web2.log\n2026-12-09T10:00:02 web2 start\n2026-12-09T10:00:05 web2 GET /api\n2026-12-09T10:00:09 web2 stop\n')

RANK = Lab('rank', r'''
import random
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
def cases():
    r = random.Random(11554)
    cs = ['', 'kim 10\n', 'kim 10\nlee 10\n', 'a 5\nb 7\nc 7\nd 1\n', 'z 0\ny 100\nx 0\n']
    for n in (15, 300):
        names = r.sample([f'user{i:04d}' for i in range(5000)], n)
        cs.append(''.join(f'{u} {r.randint(0, 20) * 5}\n' for u in names))
    return cs
''', 'kim 820\nlee 950\npark 820\nchoi 700\njung 950\n')

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.5초, 팀마다 전체를 다시 훑는 O(팀 수·n) 풀이는 timeout 30
GROUP = Lab('top_per_team', r'''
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
def gen(r, n, teams):
    return ''.join(f'team{r.randint(1, teams):05d} user{i:06d} {r.randint(0, 50)}\n' for i in r.sample(range(10 ** 6), n))
def cases():
    r = random.Random(11555)
    cs = ['', 'infra kim 5\n', 'infra kim 5\ninfra lee 5\ninfra park 5\ninfra choi 5\n', 'b x 1\na y 2\nb z 3\n']
    cs += [gen(r, 40, 4), gen(r, 600, 50)]
    return cs
def big():
    return gen(random.Random(11556), 150000, 30000)
''', 'infra kim 82\ndata lee 91\ninfra park 95\ninfra choi 82\ninfra jung 70\ndata han 88\n', big_limit=3)

VER = Lab('sort_versions', r'''
import random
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
def cases():
    r = random.Random(11557)
    cs = ['', '1.0.0\n', '1.10.0\n1.9.2\n1.2.10\n', 'v2.0.0\n2.0.0\n1.0.0\n', '10.0\n9.10\n9.9.9\n', '1.2\n1.2.0\n']
    for n in (20, 200):
        cs.append(''.join(f'{"v" if r.random() < 0.3 else ""}{r.randint(0, 3)}.{r.randint(0, 12)}.{r.randint(0, 12)}\n' for _ in range(n)))
    return cs
''', '1.10.0\n1.9.2\nv1.2.10\n1.2.9\n2.0.0\n1.9.2\n')

b = SetBuilder(1155, '정렬로 풀기: 가장 느린 K 개, 로그 합치기, 동점 순위, 팀별 상위 3명, 버전 정렬',
               '빈 python3 파일에서 시작해 정렬 키와 힙으로 운영 데이터를 다룹니다. 가장 느린 요청 K 개, 시각순 로그 여러 개 합치기, 동점이 있는 순위, 팀마다 상위 3명, '
               '`1.10.0` 과 `1.9.2` 를 바르게 놓는 버전 정렬을 쓰고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 132, 60, '🥇',
               [{"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1155)
b.use_case = '순위표, 느린 요청 보고서, 여러 서버 로그 합치기처럼 "어떤 순서로 보여 줄지"를 동점·형식까지 정확히 맞춰 만들 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력과 숨은 입력 여러 개(빈 입력 포함){big}로 돌립니다.')


def lab(L, title, desc, hint, sol):
    big = ', **큰 입력(3초 한도)** ' if L.big_limit else ''
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path, big=big), hint, sol, L.setup(), L.checks(chk))


lab(TOPK, '가장 느린 요청 K 개',
    '`slowest.py` 의 입력 첫 줄은 K, 다음 줄부터 `경로 응답시간` 입니다(응답 시간은 ms 단위 정수이고 `ms` 글자는 붙지 않습니다). **응답 시간이 긴 것부터 K 개**를 `시간 경로` 로 출력하세요. '
    '시간이 같으면 **경로 문자열순**, 경로까지 같은 줄은 그대로 여러 번 나옵니다. 줄이 K 개보다 적으면 있는 만큼만.\n\n'
    '예시 입력의 답:\n\n```\n940 /api/cart\n940 /api/search\n610 /api/orders\n```',
    '가장 큰 것을 찾아 빼고, 또 찾아 빼는 일을 K 번 하면 K×n 입니다. 큰 입력은 K 가 수천이라 그 방법으로는 시간이 모자랍니다. '
    '정렬 키 `(-시간, 경로)` 를 정하고, 정렬 한 번이나 크기 K 인 힙으로 뽑으세요.',
    "cat > /root/algo/slowest.py <<'EOF'\nimport sys, heapq\n\nlines = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nif lines:\n    k = int(lines[0])\n    rows = []\n    for x in lines[1:]:\n        path, ms = x.split()\n        rows.append((int(ms), path))\n"
    "    for ms, path in heapq.nsmallest(k, rows, key=lambda t: (-t[0], t[1])):\n        print(ms, path)\nEOF\n"
    "python3 /root/algo/slowest.py < /root/algo/slowest_example.txt\n\n"
    "# nsmallest 에 (-시간, 경로) 키를 주면 '긴 것부터, 같으면 경로순' 위 K 개가 O(n log K) 로 나온다\n"
    "# sorted(rows, key=...)[:k] 도 O(n log n) 이라 충분히 빠르다. 느린 것은 K 번 max 를 다시 찾는 O(n·K) 방법")

lab(MERGE, '서버 로그 여러 개를 시각순으로 합치기',
    '`merge_logs.py` 는 서버별 로그를 받습니다. `=== 파일이름` 줄이 새 파일의 시작이고, 그 아래 줄들은 맨 앞 칸(시각, `2026-12-09T10:00:05` 꼴)으로 **이미 정렬돼** 있습니다. '
    '모든 줄을 **시각순으로** 합쳐 출력하세요. 시각이 같으면 **먼저 나온 파일의 줄이 먼저**, 같은 파일 안에서는 원래 순서를 지킵니다. `===` 줄은 출력하지 않습니다.',
    '모든 줄에 (시각, 파일 번호, 줄 번호) 를 붙여 정렬하면 동점 규칙까지 맞습니다. 각 파일이 이미 정렬돼 있으니 `heapq.merge(*파일들)` 로 앞에서부터 하나씩 꺼내 합칠 수도 있습니다(메모리를 적게 씀).',
    "cat > /root/algo/merge_logs.py <<'EOF'\nimport sys, heapq\n\nfiles, cur = [], None\nfor line in sys.stdin.read().split('\\n'):\n    if line.startswith('=== '):\n        cur = []\n        files.append(cur)\n    elif line and cur is not None:\n        cur.append(line)\n"
    "tagged = [[(line.split(' ', 1)[0], i, j, line) for j, line in enumerate(f)] for i, f in enumerate(files)]\nfor t in heapq.merge(*tagged):\n    print(t[3])\nEOF\n"
    "python3 /root/algo/merge_logs.py < /root/algo/merge_logs_example.txt\n\n"
    "# 이미 정렬된 K 개를 합치는 것은 heapq.merge 가 O(n log K) 로, 파일 전체를 메모리에 올리지 않고도 할 수 있다(sort -m 과 같다)\n"
    "# 시각만 키로 주면 동점일 때 줄 내용으로 비교돼 규칙이 깨진다. (시각, 파일 번호, 줄 번호) 로 동점을 정한다")

lab(RANK, '동점이 있는 순위 매기기',
    '`rank.py` 는 `이름 점수` 를 받아 점수가 높은 것부터(같으면 이름순) `순위 이름 점수` 를 출력합니다. 순위는 **동점이면 같은 순위**이고, 다음 순위는 그 인원만큼 건너뜁니다(1, 2, 2, 4 처럼).\n\n'
    '예시 입력의 답:\n\n```\n1 jung 950\n1 lee 950\n3 kim 820\n3 park 820\n5 choi 700\n```',
    '키 `(-점수, 이름)` 으로 정렬한 뒤 위에서부터 내려오며, 점수가 앞 사람과 다를 때만 순위를 "지금 위치(1부터)"로 바꾸세요. 같으면 앞 사람 순위를 그대로 씁니다.',
    "cat > /root/algo/rank.py <<'EOF'\nimport sys\n\nrows = []\nfor line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        name, score = line.split()\n        rows.append((name, int(score)))\nrows.sort(key=lambda t: (-t[1], t[0]))\nrank = 0\n"
    "for i, (name, score) in enumerate(rows):\n    if i == 0 or score != rows[i - 1][1]:\n        rank = i + 1\n    print(rank, name, score)\nEOF\n"
    "python3 /root/algo/rank.py < /root/algo/rank_example.txt\n\n"
    "# 1,2,2,4 는 경기식 순위(SQL RANK), 1,2,2,3 은 DENSE_RANK 다. 보고서마다 어느 쪽인지 먼저 정한다\n"
    "# 정렬 뒤 한 번 훑기라 O(n log n)")

lab(GROUP, '팀마다 상위 3명',
    '`top_per_team.py` 는 `팀 이름 점수` 를 받습니다. **팀 이름순으로**, 팀마다 점수가 높은 **3명까지**를 `팀 이름 점수` 로 출력하세요. 점수가 같으면 이름순입니다.\n\n'
    '예시 입력의 답:\n\n```\ndata lee 91\ndata han 88\ninfra park 95\ninfra choi 82\ninfra kim 82\n```',
    '팀마다 전체 목록을 다시 훑으면 팀 수 × 전체 줄 수가 됩니다. 한 번 훑으며 `팀 -> 목록` 으로 나눠 담은 뒤, 팀마다 정렬하거나 `heapq.nsmallest(3, ...)` 로 뽑으세요.',
    "cat > /root/algo/top_per_team.py <<'EOF'\nimport sys, heapq\nfrom collections import defaultdict\n\nteams = defaultdict(list)\nfor line in sys.stdin.read().split('\\n'):\n    if line.strip():\n        team, name, score = line.split()\n        teams[team].append((-int(score), name))\n"
    "for team in sorted(teams):\n    for s, name in heapq.nsmallest(3, teams[team]):\n        print(team, name, -s)\nEOF\n"
    "python3 /root/algo/top_per_team.py < /root/algo/top_per_team_example.txt\n\n"
    "# 먼저 키로 나누고(해시), 그룹마다 위 3개(힙). 전체 O(n log 3)\n"
    "# SQL 이라면 ROW_NUMBER() OVER (PARTITION BY team ORDER BY score DESC, name) <= 3 과 같은 결과다")

lab(VER, '버전 번호를 바르게 정렬하기',
    '`sort_versions.py` 는 배포된 버전 번호를 한 줄에 하나씩 받습니다. 모양은 `1.9.2`, `v1.10.0`, `2.0` 처럼 점으로 나뉜 숫자이고 앞에 `v` 가 붙기도 합니다. '
    '**버전이 낮은 것부터** 출력하세요. 숫자로 비교하므로 `1.9.2` < `1.10.0` 이고, 칸 수가 다르면 짧은 쪽이 먼저입니다(`1.2` < `1.2.0`, 파이썬 튜플 비교와 같음). '
    '같은 버전(`v` 만 다른 것 포함)은 한 번만, 그중 **문자열로 앞서는 표기**(`2.0.0` 과 `v2.0.0` 이면 `2.0.0`)로 출력합니다.\n\n'
    '예시 입력의 답:\n\n```\n1.2.9\nv1.2.10\n1.9.2\n1.10.0\n2.0.0\n```',
    '글자로 정렬하면 `1.10.0` 이 `1.9.2` 보다 앞에 옵니다. `v` 를 떼고 점으로 나눠 정수 튜플을 키로 쓰세요. 같은 튜플이 여러 표기로 오면 딕셔너리로 하나만 남깁니다.',
    "cat > /root/algo/sort_versions.py <<'EOF'\nimport sys\n\ndef key(v):\n    return tuple(int(p) for p in v.lstrip('v').split('.'))\n\nbest = {}\nfor v in sys.stdin.read().split('\\n'):\n    v = v.strip()\n    if not v:\n        continue\n"
    "    k = key(v)\n    if k not in best or v < best[k]:\n        best[k] = v\nfor k in sorted(best):\n    print(best[k])\nEOF\n"
    "python3 /root/algo/sort_versions.py < /root/algo/sort_versions_example.txt\n\n"
    "# 셸이라면 sort -V 가 버전 정렬을 한다. 정렬 키를 '사람이 생각하는 크기'로 바꾸는 것이 핵심\n"
    "# 실제 semver 의 1.0.0-rc.1 같은 사전 배포 표기는 규칙이 더 있다. 그때는 packaging.version 같은 라이브러리를 쓴다")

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
