import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1174: 알고리즘 단원 130(복잡도 감각) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md,
#   심화 표시 docs/specs/spec_advanced_sets.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 겹침: 1150 은 시간 복잡도 읽기(두 배 늘리기·중첩 반복·이진 탐색 횟수·cProfile), 1151 은 느린 스크립트 고치기, 1170 은 처음부터 빠르게 쓰기
#   (두 번 나온 ID·정렬된 명단 병합·1차원 구간 합·한 대 뺀 합). 여기서는 한 단계 깊게:
#   퀴즈는 시간이 아니라 메모리(한 번에 읽기 vs 줄 단위·제너레이터, 메모리 적은 순서)와 상각 비용(append vs insert(0)),
#   실습은 같은 계산을 캐시로 한 번만 하기(의존 깊이, 메모 없는 재귀는 경로 수만큼 지수로 늘어남),
#   정렬 한 번 + 이진 탐색으로 문자열 앞부분 질의(1157 range_count 는 숫자 구간), 2차원 누적 합(1170 range_traffic 은 1차원)을 다룬다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이(캐시 재귀) 큰 입력 0.30초, 메모 없이 재귀로 깊이를 구하는 풀이는 timeout 40(40층 × 1500, 답 깊이 1~40)
DEPTH = Lab('dep_depth', r'''
import random
def solve(inp):
    deps, names = {}, set()
    for line in inp.split('\n'):
        if ':' not in line: continue
        s, _, rest = line.partition(':')
        s = s.strip(); ds = rest.split()
        deps[s] = ds; names.add(s); names.update(ds)
    memo = {}
    for n in names:
        st = [n]
        while st:
            u = st[-1]
            if u in memo: st.pop(); continue
            pend = [d for d in deps.get(u, ()) if d not in memo]
            if pend: st.extend(pend)
            else:
                memo[u] = 1 + max((memo[d] for d in deps.get(u, ())), default=0); st.pop()
    return '\n'.join(f'{n} {memo[n]}' for n in sorted(names))
WORDS = ['api', 'auth', 'db', 'cache', 'queue', 'mail', 'search', 'pay', 'cart', 'log', 'cdn', 'geo', 'img', 'push', 'stock']
def gen(r, layers, width, hide=0.3):
    ids = r.sample(range(100000), layers * width)
    lay = [[f'{r.choice(WORDS)}-{ids[L * width + i]:05d}' for i in range(width)] for L in range(layers)]
    lines = []
    for L in range(layers):
        for n in lay[L]:
            if L == 0:
                if r.random() >= hide: lines.append(f'{n}:')
                continue
            ds = {r.choice(lay[L - 1])}
            for _ in range(r.randint(0, 2)):
                ds.add(r.choice(lay[r.randint(max(0, L - 3), L - 1)]))
            ds = list(ds); r.shuffle(ds)
            lines.append(f'{n}: ' + ' '.join(ds))
    r.shuffle(lines)
    return ''.join(x + '\n' for x in lines)
def cases():
    r = random.Random(11741)
    chain = ''.join(f'step-{i:03d}: step-{i + 1:03d}\n' for i in range(300))
    cs = ['', 'web:\n', 'web: db\n', 'a: b c\nb: d\nc: d\n', 'a: b c d\nb: c\nc: d\n', 'x:y z\ny: z\n', chain]
    cs += [gen(r, 4, 3), gen(r, 12, 20), gen(r, 30, 60)]
    return cs
def big():
    return gen(random.Random(11742), 40, 1500)
''', 'web: api auth\napi: db cache\nauth: db\ncache:\nworker: queue db\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.20초, 질의마다 모든 경로를 startswith 로 훑는 풀이는 timeout 40(경로 10만·질의 5만).
#   경로마다 모든 앞부분을 Counter 에 세는 풀이(해시)는 1.3초로 통과한다(바른 다른 풀이로 받아들임)
PREFIX = Lab('prefix_count', r'''
import random, bisect
def solve(inp):
    files, qs, cur = [], [], None
    for x in inp.split('\n'):
        if x == '--- files': cur = files
        elif x == '--- queries': cur = qs
        elif x.strip() and cur is not None: cur.append(x.strip())
    files.sort()
    return '\n'.join(str(bisect.bisect_left(files, q + '\U0010ffff') - bisect.bisect_left(files, q)) for q in qs)
TOP = ['etc', 'var/log', 'srv', 'home', 'opt', 'usr/lib']
SUB = ['nginx', 'app', 'app-api', 'app-web', 'mysql', 'redis', 'backup', 'conf.d', 'releases', 'kim', 'lee', 'park', 'tmp', 'certs']
EXT = ['.log', '.conf', '.gz', '.json', '.py', '.so', '']
def path(r):
    p = '/' + r.choice(TOP)
    for _ in range(r.randint(1, 3)):
        p += '/' + r.choice(SUB) + (str(r.randint(1, 30)) if r.random() < 0.3 else '')
    return p + '/' + r.choice(['access', 'error', 'main', 'data', 'part', 'core', 'index']) + str(r.randint(0, 999)) + r.choice(EXT)
def gen(r, nf, nq):
    fs = set()
    while len(fs) < nf: fs.add(path(r))
    fs = list(fs); r.shuffle(fs)
    qs = []
    for _ in range(nq):
        p = r.choice(fs) if fs else path(r)
        cut = r.randint(2, len(p))
        qs.append(p[:cut] if r.random() < 0.9 else p[:cut] + 'zz')
    return '--- files\n' + ''.join(f + '\n' for f in fs) + '--- queries\n' + ''.join(q + '\n' for q in qs)
def cases():
    r = random.Random(11743)
    cs = ['--- files\n--- queries\n', '--- files\n--- queries\n/etc\n', '--- files\n/etc/hosts\n--- queries\n/etc/hosts\n/etc/hosts.allow\n/etc/host\n/\n',
          '--- files\n/a/b\n/a/bc\n/a/b/c\n/ab\n--- queries\n/a/b\n/a/b/\n/a\n/b\n', '--- files\n/var/log/a~\n/var/log/a\n/var/log/b\n--- queries\n/var/log/a\n/var/log/~\n']
    cs += [gen(r, 30, 20), gen(r, 3000, 500)]
    return cs
def big():
    return gen(random.Random(11744), 100000, 50000)
''', '--- files\n/var/log/nginx/access.log\n/etc/nginx/nginx.conf\n/var/log/nginx/error.log\n/var/log/mysql/slow.log\n/etc/hosts\n/var/lib/mysql/ibdata1\n'
     '--- queries\n/var/log/\n/var/log/nginx/\n/etc/\n/var/l\n/srv/\n', big_limit=3)

# 실측(etude-linux, python 3.10, --cpus=1): 큰 입력(서버 700 × 칸 700, 질의 16만, 질의는 서버·칸 모두 표의 절반 넘게 걸치게) 바른 풀이 0.41~0.49초.
#   서버(행)마다 1차원 누적 합을 두고 질의마다 서버를 도는 풀이(O(질의 × 서버)) 24.8초, 칸(열)마다 1차원 누적 합을 두고 질의마다 칸을 도는 풀이(O(질의 × 칸)) 24.3초,
#   질의마다 서버별 슬라이스 sum 으로 더하는 풀이는 timeout 40. 정사각형에 가깝게 해 행·열 어느 쪽으로 돌아도 질의마다 수백 번 돈다(답은 136만~507만, 0·전체 합 아님).
#   걱정: 열 방향 누적 합을 서버 줄 리스트로 두고 질의마다 sum(V[s2][t1-1:t2]) - sum(V[s1-1][t1-1:t2]) 처럼 C 수준 슬라이스 sum 으로 빼면 1.3초로 통과한다(한도 3초의 절반 아래라 환경 따라 갈리지는 않음)
GRID = Lab('grid_sum', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    R, C = map(int, ls[0].split())
    P = [[0] * (C + 1) for _ in range(R + 1)]
    for i in range(R):
        row = list(map(int, ls[1 + i].split()))
        acc = 0; pr = P[i]; cr = P[i + 1]
        for j in range(C):
            acc += row[j]; cr[j + 1] = pr[j + 1] + acc
    out = []
    for x in ls[R + 2:]:
        if not x.strip(): continue
        s1, s2, t1, t2 = map(int, x.split())
        out.append(str(P[s2][t2] - P[s1 - 1][t2] - P[s2][t1 - 1] + P[s1 - 1][t1 - 1]))
    return '\n'.join(out)
def gen(r, R, C, q, hi, wide=False):
    g = ''.join(' '.join(str(r.randint(0, hi) if r.random() < 0.7 else 0) for _ in range(C)) + '\n' for _ in range(R))
    qs = []
    for _ in range(q):
        if wide:
            a, b, c, d = r.randint(1, R // 4), r.randint(R - R // 4, R), r.randint(1, C // 4), r.randint(C - C // 4, C)
        else:
            a, b = sorted((r.randint(1, R), r.randint(1, R))); c, d = sorted((r.randint(1, C), r.randint(1, C)))
        qs.append(f'{a} {b} {c} {d}\n')
    return f'{R} {C}\n' + g + '---\n' + ''.join(qs)
def cases():
    r = random.Random(11745)
    cs = ['', '1 1\n7\n---\n', '1 1\n7\n---\n1 1 1 1\n', '2 3\n1 2 3\n4 5 6\n---\n1 2 1 3\n2 2 3 3\n1 1 2 2\n2 2 1 1\n',
          '3 1\n0\n5\n0\n---\n1 3 1 1\n2 2 1 1\n3 3 1 1\n']
    cs += [gen(r, 5, 7, 30, 9), gen(r, 60, 200, 2000, 50)]
    return cs
def big():
    return gen(random.Random(11746), 700, 700, 160000, 30, wide=True)
''', '3 4\n0 2 1 0\n5 0 0 3\n1 1 4 0\n---\n1 3 1 4\n2 3 1 2\n1 1 2 3\n2 2 4 4\n', big_limit=3)


b = SetBuilder(1174, '복잡도 감각 심화: 메모리와 상각 비용, 같은 계산 한 번만, 경로 앞부분 세기, 2차원 구간 합',
               '시간만이 아니라 메모리와 "여러 번 나눠 낸 비용"까지 따져 봅니다. 큰 파일을 한 번에 읽을 때와 줄 단위로 읽을 때의 차이, 제너레이터, 리스트 맨 앞에 끼우기와 끝에 붙이기의 상각 비용을 묻고, '
               '편집기에 파이썬 코드를 써서 같은 계산을 캐시로 한 번만 하는 의존 깊이, 정렬 한 번과 이진 탐색으로 경로 앞부분 세기, 서버×시간 표의 2차원 구간 합을 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 28, '🧠',
               [{"title": "Python 문서: functools.cache", "url": "https://docs.python.org/3/library/functools.html#functools.cache"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1174)
b.use_case = '수십 GB 로그를 메모리 걱정 없이 훑고, 같은 계산을 되풀이하는 재귀와 질의마다 전부 훑는 코드를 미리 계산해 두는 코드로 바꿀 수 있어요.'
b.advanced = True

b.choice('10GB 로그에서 오류 줄 세기',
         '메모리 4GB 인 서버에서 10GB 로그 파일의 오류 줄 수를 셉니다.\n\n'
         '- A: `lines = open(p).read().split("\\n")` 로 읽은 뒤 `lines` 를 돌며 센다\n'
         '- B: `for line in open(p):` 로 돌며 센다\n\n'
         '어느 설명이 맞을까요?',
         '각 코드가 한순간에 메모리에 두는 것이 무엇인지 보세요.',
         ['B 는 한 줄씩만 들고 있어 끝까지 돈다', 'A 는 한 번에 읽어서 B 보다 안전하다', '둘 다 파일 크기만큼 메모리를 쓴다', 'split 이 끝나면 A 의 원문은 바로 사라져 괜찮다'], 0,
         'A 는 10GB 문자열을 통째로 읽고, `split` 이 끝나기 전까지는 원문과 줄 리스트를 동시에 들고 있어 메모리가 파일 크기의 두 배 넘게 듭니다(줄마다 문자열 객체 머리말도 붙음). 4GB 서버에서는 MemoryError 나 OOM 으로 죽습니다. '
         'B 의 파일 객체는 버퍼 단위로 읽어 한 줄씩 내주므로 메모리는 가장 긴 줄 정도입니다. 시간 복잡도는 둘 다 O(파일 크기)라 시간만 보면 차이가 안 보이고, 메모리가 갈라놓습니다. '
         '셸의 `grep -c ERROR` 도 같은 방식(스트리밍)입니다.')

b.choice('맨 앞에 끼우기 100만 번',
         '새 이벤트가 늘 맨 앞에 오게 하려고 빈 리스트에 `events.insert(0, e)` 를 100만 번 했더니 몇 분이 걸립니다. 같은 100만 번을 `events.append(e)` 로 하면 0.1초 안쪽입니다. 이유로 알맞은 것은 무엇일까요?',
         '리스트는 원소를 연속된 칸에 둡니다. 맨 앞 칸을 비우려면?',
         ['insert(0) 는 매번 모든 원소를 한 칸씩 민다', 'insert 는 넣을 때마다 리스트를 다시 정렬한다', '맨 앞 칸은 해시가 자주 충돌한다', 'append 는 공간이 모자라도 복사를 전혀 하지 않는다'], 0,
         '파이썬 리스트는 연속된 배열이라 `insert(0, e)` 는 기존 원소 k 개를 모두 한 칸씩 옮깁니다. 1+2+…+N ≈ N²/2, 100만이면 약 5천억 번 옮김입니다. '
         '`append` 도 공간이 꽉 차면 더 큰 공간(약 1.125배)을 잡아 전부 복사하지만, 그 일은 드물게 일어나 N 번 붙이는 동안 복사 총량이 O(N) 입니다. 그래서 한 번당 **상각** O(1) 입니다. '
         '맨 앞에 붙여야 하면 `collections.deque.appendleft` 를 쓰거나, 끝에 붙이고 마지막에 한 번 `reverse()` 합니다.')

b.fill('한 줄씩 내주는 함수',
       '로그에서 오류 줄만 골라 내주는 함수를 만듭니다. 결과를 리스트에 모으지 않고, 부르는 쪽이 `for line in errors(p):` 로 돌 때 **한 줄씩** 넘겨주게 빈칸을 고르세요.',
       '함수를 제너레이터로 만드는 키워드입니다.',
       "def errors(path):\n    with open(path) as f:\n        for line in f:\n            if ' ERROR ' in line:\n                {0} line",
       ['yield', 'return', 'print', 'append'], [0],
       '`yield` 가 있는 함수는 제너레이터가 되어, 부르는 쪽이 다음 값을 달라고 할 때마다 한 줄을 내주고 그 자리에서 멈춥니다. 메모리에는 지금 줄만 있습니다. '
       '`return` 은 첫 오류 줄 하나만 돌려주고 끝나며, `print` 는 값을 넘겨주지 않고, `append` 는 함수가 아닌 리스트의 메서드라 문법 오류입니다. '
       '`sum(1 for line in errors(p))` 처럼 이어 붙여도 끝까지 메모리가 늘지 않습니다.')

b.order('메모리를 적게 쓰는 것부터',
        '1억 줄(약 10GB)짜리 접속 로그가 있고 서로 다른 IP 는 5만 개입니다. 다음 처리 방법을 **메모리를 적게 쓰는 것부터** 놓으세요.',
        '끝까지 들고 있는 것이 숫자 하나인지, IP 5만 개인지, 줄 1억 개인지 보세요.',
        ['`readlines()` 로 모든 줄을 리스트에 담는다', '줄 단위로 읽으며 오류 줄 수만 센다', '모든 줄을 담고, 줄마다 `split()` 한 필드 리스트도 함께 둔다', '줄 단위로 읽으며 서로 다른 IP 를 집합에 모은다'],
        [1, 3, 0, 2],
        '숫자 하나(O(1)) → IP 5만 개 집합(O(고유 수), 수 MB) → 줄 1억 개 리스트(파일 크기 10GB 에 줄마다 객체 머리말까지) → 거기에 필드 리스트까지(줄 리스트보다 몇 배 더) 순입니다. '
        '같은 O(N) 시간이라도 "무엇을 끝까지 들고 있나"에 따라 메모리는 O(1) 부터 O(N) 의 몇 배까지 갈립니다. 줄 단위로 읽으며 필요한 요약만 남기는 것이 큰 로그 처리의 기본입니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(DEPTH, '서비스마다 의존 깊이',
    '`dep_depth.py` 의 입력은 줄마다 `서비스: 기대는서비스 …` 입니다(기대는 것이 없으면 콜론 뒤가 비어 있음). 콜론 뒤 공백은 있을 수도 없을 수도 있습니다. 콜론 뒤에만 나오는 서비스는 아무것에도 기대지 않는 서비스입니다. 순환은 없습니다.\n\n'
    '서비스의 **깊이**는 기대는 것이 없으면 1, 있으면 `1 + 기대는 서비스들의 깊이 중 가장 큰 값` 입니다. 입력에 나온 서비스 전부를 이름순으로 `이름 깊이` 꼴로 출력하세요.\n\n'
    '예시 입력의 답은 `api 2`, `auth 2`, `cache 1`, `db 1`, `queue 1`, `web 3`, `worker 2` 입니다(web → api → db 가 가장 긴 사슬).',
    '정의대로 재귀를 쓰면 맞지만, 여러 서비스가 같은 서비스에 기댈 때 그 깊이를 매번 다시 구합니다. 층이 40개만 돼도 따라가는 경로 수가 수조 개로 늘어납니다. '
    '한 번 구한 깊이를 사전에 적어 두고 다시 물으면 바로 돌려주세요(`functools.cache` 를 붙여도 됩니다). 그러면 서비스와 의존 줄마다 한 번씩만 일합니다.',
    "cat > /root/algo/dep_depth.py <<'EOF'\nimport sys\nfrom functools import cache\n\nsys.setrecursionlimit(10000)\ndeps, names = {}, set()\nfor line in sys.stdin.read().split('\\n'):\n    if ':' not in line:\n        continue\n"
    "    s, _, rest = line.partition(':')\n    s = s.strip()\n    deps[s] = rest.split()\n    names.add(s)\n    names.update(deps[s])\n\n"
    "@cache\ndef depth(x):\n    return 1 + max((depth(d) for d in deps.get(x, [])), default=0)\n\n"
    "for n in sorted(names):\n    print(n, depth(n))\nEOF\n"
    "python3 /root/algo/dep_depth.py < /root/algo/dep_depth_example.txt\n\n"
    "# 메모(캐시) 없이는 같은 서비스의 깊이를 그 서비스까지 오는 경로 수만큼 다시 구한다. 경로 수는 층마다 곱으로 늘어 지수가 된다\n"
    "# 캐시가 있으면 서비스마다 한 번, 의존 줄마다 한 번이라 O(서비스 + 의존). 사슬이 아주 길면 재귀 한도를 올리거나 반복문(스택)으로 바꾼다")

lab(PREFIX, '경로 앞부분으로 파일 수 세기',
    '`prefix_count.py` 의 입력은 `--- files` 줄 아래 파일 경로(겹치지 않음), `--- queries` 줄 아래 질의 문자열입니다. 질의마다 **그 문자열로 시작하는** 경로 수를 한 줄씩 출력하세요. '
    '디렉터리 경계와 상관없이 글자 그대로 비교합니다(`/var/l` 은 `/var/log/…` 와 `/var/lib/…` 를 모두 셉니다).\n\n'
    '예시 입력의 답은 `3 2 2 4 0` 을 한 줄씩 쓴 것입니다(`/var/l` 은 nginx 두 개, mysql slow, ibdata1 로 4개).',
    '질의마다 모든 경로를 `startswith` 로 훑으면 경로 10만 × 질의 5만입니다. 경로를 **한 번만 정렬**해 두면 같은 앞부분을 가진 경로는 정렬된 목록에서 한 덩어리로 붙어 있습니다. '
    '`bisect` 로 그 덩어리의 시작(`질의`)과 끝(`질의 + "\\U0010ffff"`, 어떤 글자보다 큰 글자를 붙인 것) 위치를 찾아 빼세요.',
    "cat > /root/algo/prefix_count.py <<'EOF'\nimport sys\nfrom bisect import bisect_left\n\nfiles, queries, cur = [], [], None\nfor x in sys.stdin.read().split('\\n'):\n"
    "    if x == '--- files':\n        cur = files\n    elif x == '--- queries':\n        cur = queries\n    elif x.strip() and cur is not None:\n        cur.append(x.strip())\n\n"
    "files.sort()\nout = []\nfor q in queries:\n    lo = bisect_left(files, q)\n    hi = bisect_left(files, q + '\\U0010ffff')\n    out.append(str(hi - lo))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/prefix_count.py < /root/algo/prefix_count_example.txt\n\n"
    "# 정렬 O(N log N) 한 번 + 질의마다 O(log N). 질의마다 훑기 O(N·Q) 와 비교해 질의가 많을수록 차이가 커진다\n"
    "# 경로마다 모든 앞부분을 사전에 세어 두는 방법도 된다(O(경로 글자 수 합)). 앞부분이 길면 메모리가 크게 든다")

lab(GRID, '서버×시간 구간의 오류 합',
    '`grid_sum.py` 의 입력 첫 줄은 `R C`(서버 R 대, 시간 칸 C 개), 다음 R 줄은 서버마다 칸별 오류 수 C 개, 그다음 `---` 줄 아래가 질의 `s1 s2 t1 t2` 입니다. '
    '질의마다 서버 s1~s2, 칸 t1~t2(1부터 세고 양끝 포함) 안의 오류 수 합을 한 줄씩 출력하세요. 입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `17 7 3 3` 을 한 줄씩 쓴 것입니다(둘째 질의는 서버 2~3, 칸 1~2 라 5+0+1+1).',
    '질의마다 칸을 모두 더하면 질의 하나에 수십만 칸이고, 서버마다(또는 칸마다) 1차원 누적 합만 두어도 질의마다 수백 번 돕니다. `P[i][j]` = 서버 1~i, 칸 1~j 의 합을 미리 만들어 두면(`P[i][j] = P[i-1][j] + 이 서버의 칸 1~j 합`) '
    '질의 합은 `P[s2][t2] - P[s1-1][t2] - P[s2][t1-1] + P[s1-1][t1-1]` 로 네 칸만 봅니다. 두 번 뺀 모서리를 한 번 더해 주는 것을 잊지 마세요.',
    "cat > /root/algo/grid_sum.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nif lines[0].strip():\n    R, C = map(int, lines[0].split())\n"
    "    P = [[0] * (C + 1) for _ in range(R + 1)]\n    for i in range(1, R + 1):\n        row = list(map(int, lines[i].split()))\n        run = 0\n"
    "        for j in range(1, C + 1):\n            run += row[j - 1]\n            P[i][j] = P[i - 1][j] + run\n    out = []\n"
    "    for x in lines[R + 2:]:\n        if not x.strip():\n            continue\n        s1, s2, t1, t2 = map(int, x.split())\n"
    "        out.append(str(P[s2][t2] - P[s1 - 1][t2] - P[s2][t1 - 1] + P[s1 - 1][t1 - 1]))\n    print('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/grid_sum.py < /root/algo/grid_sum_example.txt\n\n"
    "# 표 만들기 O(R·C) 한 번 + 질의마다 O(1). 질의마다 더하기는 O(질의 × 서버 수 × 칸 수)\n"
    "# 1차원 누적 합을 두 방향으로 쌓은 것이다. 모서리를 두 번 뺐으니 한 번 더한다(포함·배제)")

if __name__ == '__main__':
    preview(b)
