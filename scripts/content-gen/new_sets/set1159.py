import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1159: 알고리즘 단원 134(투 포인터와 윈도우) 코드 실습 — 1158(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 네 문제 모두 구간마다 처음부터 다시 세는 풀이(O(N·K) 또는 O(N²))가 큰 입력에서 떨어지게 했다.
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1158 은 로그 한 개를 한 번 훑는 터미널 실습, 이 세트는 숨은 입력(경계 포함)으로 채점하는 프로그램이다. 728 의 IP 별 실패 윈도는 awk 한 번 쓰기.

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.7초, 구간마다 K 개를 더하는 풀이는 timeout 30
WSUM = Lab('busiest_window', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    n, k = map(int, ls[0].split())
    xs = [int(x) for x in ls[1:1 + n]]
    s = sum(xs[:k]); best, start = s, 0
    for i in range(k, n):
        s += xs[i] - xs[i - k]
        if s > best:
            best, start = s, i - k + 1
    return f'{start + 1} {best}'
def gen(r, n, k, hi):
    return f'{n} {k}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11591)
    cs = ['1 1\n7\n', '3 3\n1\n2\n3\n', '4 1\n5\n9\n9\n2\n', '5 2\n0\n0\n0\n0\n0\n', '6 2\n4\n1\n1\n4\n3\n2\n']
    cs += [gen(r, 30, 5, 20), gen(r, 1000, 60, 1000), gen(r, 500, 499, 3)]
    return cs
def big():
    return gen(random.Random(11592), 200000, 50000, 10000)
''', '8 3\n120\n80\n300\n250\n90\n310\n40\n60\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.9초, 요청마다 그 사용자의 통과 기록을 처음부터 세는 풀이는 timeout 30
RATE = Lab('rate_limit', r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    if not ls[0].strip(): return ''
    lim, w = map(int, ls[0].split())
    q = collections.defaultdict(collections.deque)
    out = []
    for x in ls[1:]:
        if not x.strip(): continue
        t, u = x.split(); t = int(t)
        d = q[u]
        while d and d[0] <= t - w:
            d.popleft()
        if len(d) < lim:
            d.append(t); out.append('OK')
        else:
            out.append('DROP')
    return '\n'.join(out)
def gen(r, n, users, lim, w, span):
    ts = sorted(r.randint(0, span) for _ in range(n))
    us = [f'u{i}' for i in range(users)]
    return f'{lim} {w}\n' + ''.join(f'{t} {r.choice(us)}\n' for t in ts)
def cases():
    r = random.Random(11593)
    cs = ['1 10\n', '1 10\n0 a\n9 a\n10 a\n10 a\n', '2 5\n0 a\n0 a\n0 a\n0 b\n4 a\n5 a\n5 a\n5 a\n',
          '3 1\n1 x\n1 x\n1 x\n1 x\n2 x\n']
    cs += [gen(r, 40, 3, 3, 10, 60), gen(r, 2000, 20, 10, 60, 3600), gen(r, 500, 1, 50, 100, 200)]
    return cs
def big():
    return gen(random.Random(11594), 200000, 4, 100, 600, 86400)
''', '2 10\n0 alice\n3 alice\n5 bob\n7 alice\n10 alice\n12 alice\n13 alice\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.9초, 시작마다 오른쪽으로 다 모일 때까지 훑는 풀이는 timeout 30
COVER = Lab('shortest_cover', r'''
import random, collections
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    ev = [(int(t), s) for t, s in (x.split() for x in ls)]
    need = len({s for _, s in ev})
    cnt = collections.Counter()
    have = 0; best = None; left = 0
    for t, s in ev:
        cnt[s] += 1
        if cnt[s] == 1: have += 1
        while have == need:
            lt, ls_ = ev[left]
            if best is None or t - lt < best: best = t - lt
            cnt[ls_] -= 1
            if cnt[ls_] == 0: have -= 1
            left += 1
    return str(best)
def gen(r, n, k, span):
    svc = [f'node{i:03d}' for i in range(k)]
    ev = [(r.randint(0, span), s) for s in svc]
    ev += [(r.randint(0, span), r.choice(svc)) for _ in range(n - k)]
    ev.sort(key=lambda e: e[0])
    return ''.join(f'{t} {s}\n' for t, s in ev)
def cases():
    r = random.Random(11595)
    cs = ['5 a\n', '1 a\n4 a\n9 a\n', '0 a\n3 b\n3 a\n10 b\n', '0 a\n1 b\n2 c\n3 a\n4 b\n5 c\n6 a\n']
    cs += [gen(r, 30, 4, 100), gen(r, 3000, 50, 100000), gen(r, 200, 200, 1000)]
    return cs
def big():
    return gen(random.Random(11596), 150000, 300, 10000000)
''', '1 web\n2 db\n4 web\n7 cache\n8 db\n9 web\n15 cache\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.9초, 모든 쌍을 비교하는 풀이는 timeout 30
PAIRS = Lab('close_pairs', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    n, d = map(int, ls[0].split())
    xs = sorted(int(x) for x in ls[1:1 + n])
    total, left = 0, 0
    for right in range(n):
        while xs[right] - xs[left] > d:
            left += 1
        total += right - left
    return str(total)
def gen(r, n, d, hi):
    return f'{n} {d}\n' + ''.join(f'{r.randint(0, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(11597)
    cs = ['0 5\n', '1 0\n7\n', '3 0\n4\n4\n4\n', '4 2\n10\n1\n3\n12\n', '5 100\n1\n2\n3\n4\n5\n']
    cs += [gen(r, 50, 3, 100), gen(r, 3000, 10, 100000)]
    return cs
def big():
    return gen(random.Random(11598), 200000, 50, 10000000)
''', '6 5\n130\n100\n104\n200\n135\n98\n', big_limit=3)

b = SetBuilder(1159, '윈도우로 풀기: 가장 바쁜 K 분, 사용자별 처리율 제한, 모든 노드가 보고한 최단 구간, 가까운 값 쌍',
               '빈 python3 파일에서 시작해 구간을 밀며 한 번에 훑는 프로그램을 씁니다. 연속 K 분 합의 최대, 사용자별 "W 초에 L 번" 제한 판정, 모든 노드가 한 번씩 보고한 가장 짧은 구간, '
               '차이가 D 이하인 값 쌍의 수를 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 134, 100, '🧮',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1159)
b.use_case = '연속 구간을 묻는 계산을 구간마다 다시 세지 않고 밀고 가서, 데이터가 수십만 줄이어도 한 번 훑는 시간에 끝낼 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(경계 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(WSUM, '요청이 가장 많은 연속 K 분',
    '`busiest_window.py` 의 입력 첫 줄은 `N K`(1 ≤ K ≤ N), 다음 N 줄은 분마다의 요청 수입니다. **연속 K 분의 합이 가장 큰 구간**을 찾아 `시작분 합` 을 출력하세요. '
    '시작분은 1부터 셉니다. 합이 같은 구간이 여럿이면 **가장 이른 시작**입니다.\n\n'
    '예시 입력(K=3)의 답은 `4 650` 입니다(250+90+310).',
    '첫 K 개의 합으로 시작해, 한 칸 밀 때마다 새로 들어온 값을 더하고 빠져나간 값(K 칸 앞)을 빼세요. 구간마다 K 개를 다시 더하면 큰 입력(N=20만, K=5만)에서 시간이 모자랍니다. '
    '더 클 때만 바꾸면(`>`) 동점에서 이른 시작이 남습니다.',
    "cat > /root/algo/busiest_window.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nn, k = map(int, lines[0].split())\nxs = [int(x) for x in lines[1:1 + n]]\n"
    "s = sum(xs[:k])\nbest, start = s, 0\nfor i in range(k, n):\n    s += xs[i] - xs[i - k]\n    if s > best:\n        best, start = s, i - k + 1\nprint(start + 1, best)\nEOF\n"
    "python3 /root/algo/busiest_window.py < /root/algo/busiest_window_example.txt\n\n"
    "# 합을 고치는 데 한 칸에 O(1), 전체 O(N). sum(xs[i:i+k]) 를 구간마다 부르면 O(N·K)\n"
    "# 누적합 pre[i] 를 만들어 pre[i+k] - pre[i] 로 구해도 같다(질문이 여러 K 일 때 유리)")

lab(RATE, '사용자마다 W 초에 L 번까지만',
    '`rate_limit.py` 의 입력 첫 줄은 `L W`, 다음 줄부터 **시각순으로 정렬된** 요청 `시각(정수 초) 사용자` 입니다. 요청마다 판정을 한 줄씩 출력하세요.\n\n'
    '- 같은 사용자가 **통과시킨** 요청 중 시각이 `t - W` 보다 큰(지난 W 초 안의) 것이 L 개 미만이면 `OK`, 아니면 `DROP`\n'
    '- `DROP` 된 요청은 세지 않습니다. 시각이 정확히 `t - W` 인 요청은 이미 빠졌습니다.\n\n'
    '예시 입력(L=2, W=10)의 답은 `OK OK OK DROP OK DROP OK` 를 한 줄씩 쓴 것입니다.',
    '사용자마다 통과한 시각을 `deque` 에 담고, 새 요청이 오면 앞에서 `t - W` 이하인 시각을 `popleft` 로 버린 뒤 길이를 보세요. 요청마다 그 사용자의 통과 기록 전체를 세면 '
    '사용자가 적고 요청이 많은 큰 입력에서 느립니다. 경계: 정확히 W 초 전 요청은 빠집니다.',
    "cat > /root/algo/rate_limit.py <<'EOF'\nimport sys\nfrom collections import defaultdict, deque\n\nlines = sys.stdin.read().split('\\n')\nlim, w = map(int, lines[0].split())\nq = defaultdict(deque)\nout = []\n"
    "for x in lines[1:]:\n    if not x.strip():\n        continue\n    t, u = x.split()\n    t = int(t)\n    d = q[u]\n    while d and d[0] <= t - w:\n        d.popleft()\n    if len(d) < lim:\n        d.append(t)\n        out.append('OK')\n    else:\n        out.append('DROP')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/rate_limit.py < /root/algo/rate_limit_example.txt\n\n"
    "# 시각은 늘기만 하니 사용자마다 덱 앞에서 버리기만 하면 된다. 시각 하나는 한 번 들어가고 한 번 나가 전체 O(N)\n"
    "# 처리율 제한의 '슬라이딩 로그' 방식이다. 메모리가 사용자 × L 이라 운영에서는 카운터 근사(슬라이딩 윈도 카운터)를 쓰기도 한다")

lab(COVER, '모든 노드가 한 번씩 보고한 가장 짧은 구간',
    '`shortest_cover.py` 의 입력은 **시각순으로 정렬된** 하트비트 `시각(정수 초) 노드` 줄들입니다. 입력에 나오는 **모든 노드가 한 번 이상** 들어 있는 가장 짧은 시간 구간 [a, b] 의 길이 `b - a` 를 출력하세요. '
    '노드가 하나뿐이면 0 입니다.\n\n'
    '예시 입력의 답은 `2` 입니다(7 cache, 8 db, 9 web).',
    '오른쪽 끝을 늘리며 노드별 개수(`Counter`)와 "들어 있는 노드 종류 수"를 세고, 종류 수가 전체와 같아지면 그 동안 왼쪽을 당기며 길이를 기록하세요. '
    '왼쪽 끝 노드의 개수가 0 이 되는 순간 종류 수가 하나 줄어 멈춥니다.',
    "cat > /root/algo/shortest_cover.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nev = []\nfor x in sys.stdin.read().split('\\n'):\n    if x.strip():\n        t, s = x.split()\n        ev.append((int(t), s))\n"
    "need = len({s for _, s in ev})\ncnt = Counter()\nhave = left = 0\nbest = None\nfor t, s in ev:\n    cnt[s] += 1\n    if cnt[s] == 1:\n        have += 1\n    while have == need:\n        lt, ls = ev[left]\n        if best is None or t - lt < best:\n            best = t - lt\n"
    "        cnt[ls] -= 1\n        if cnt[ls] == 0:\n            have -= 1\n        left += 1\nprint(best)\nEOF\n"
    "python3 /root/algo/shortest_cover.py < /root/algo/shortest_cover_example.txt\n\n"
    "# 조건을 만족하는 동안 왼쪽을 당기며 '가장 짧은' 것을 찾는다(조건을 넘으면 당기는 '가장 긴' 문제와 짝)\n"
    "# 종류 수를 매번 len(set(...)) 로 세면 구간마다 O(종류) 가 더 든다. 개수가 0↔1 로 바뀔 때만 고친다")

lab(PAIRS, '차이가 D 이하인 값 쌍 세기',
    '`close_pairs.py` 의 입력 첫 줄은 `N D`, 다음 N 줄은 정수 값(정렬 안 됨, 같은 값 있음)입니다. 서로 다른 두 줄 i < j 중 **값의 차이가 D 이하인 쌍의 수**를 출력하세요.\n\n'
    '예시 입력(D=5)의 답은 `3` 입니다(98·100, 100·104, 130·135. 98·104 는 차이가 6).',
    '먼저 정렬하세요. 그러면 오른쪽 끝 값마다 "차이가 D 이하인 가장 왼쪽 값"이 앞으로만 움직여, `right - left` 가 그 값과 짝이 되는 앞쪽 값의 수입니다. '
    '모든 쌍을 비교하면 N=20만에서 200억 번입니다. 쌍의 수는 매우 커질 수 있지만 파이썬 정수는 넘치지 않습니다.',
    "cat > /root/algo/close_pairs.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nn, d = map(int, lines[0].split())\nxs = sorted(int(x) for x in lines[1:1 + n])\ntotal = left = 0\n"
    "for right in range(n):\n    while xs[right] - xs[left] > d:\n        left += 1\n    total += right - left\nprint(total)\nEOF\n"
    "python3 /root/algo/close_pairs.py < /root/algo/close_pairs_example.txt\n\n"
    "# 정렬 O(N log N) + 두 포인터 O(N). 정렬하면 '쌍' 문제가 '구간' 문제로 바뀐다\n"
    "# bisect_left(xs, xs[right] - d) 로 왼쪽 끝을 찾아도 O(N log N) 으로 통과한다")

b.choice('덱과 리스트',
         '윈도에서 가장 오래된 값을 빼는 일을 매번 합니다. 값이 수십만 개일 때 `list.pop(0)` 대신 `deque.popleft()` 를 쓰는 이유로 알맞은 것은 무엇일까요?',
         '리스트의 맨 앞을 빼면 뒤의 값들은 어떻게 될까요?',
         ['`pop(0)` 은 O(N), `popleft` 는 O(1) 이다', '`popleft` 는 값을 정렬된 채로 꺼낸다', '`pop(0)` 은 마지막 값을 빼서 순서가 틀린다', '덱은 값을 메모리에 두지 않는다'], 0,
         '리스트는 연속된 배열이라 맨 앞을 빼면 나머지를 모두 옮겨 O(N) 이고, 윈도를 N 번 밀면 O(N²) 이 됩니다. 덱은 양 끝 넣고 빼기가 O(1) 입니다. `popleft` 는 정렬과 상관없고, `pop(0)` 은 맨 앞을 뺍니다. '
         '반대로 덱의 가운데 접근 `d[i]` 는 O(N) 이라 가운데를 자주 읽으면 리스트가 낫습니다.')

b.fill('지난 W 초 밖의 기록 버리기',
       '통과한 요청 시각을 담은 덱 `d` 에서 시각이 `t - W` 이하인 오래된 기록을 앞에서부터 버립니다. 빈칸을 고르세요.',
       '덱의 왼쪽 끝에서 하나를 꺼내는 메서드입니다.',
       'while d and d[0] <= t - W:\n    d.{0}()',
       ['popleft', 'pop', 'clear', 'rotate'], [0],
       '`popleft` 는 가장 오래된(왼쪽) 값을 뺍니다. `pop` 은 오른쪽(가장 최근) 값을 빼서 남겨야 할 기록을 버리고, `clear` 는 지난 W 초 안의 기록까지 모두 지우며, `rotate` 는 돌리기만 합니다. '
       '`while d and` 로 빈 덱에서 멈추는 것을 잊지 마세요.')

if __name__ == '__main__':
    preview(b)
