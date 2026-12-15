import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1170: 알고리즘 단원 130(복잡도 감각) 코드 실습 2 — 1150(퀴즈)·1151(느린 스크립트 고치기) 뒤. 코드 실습만 4개(1166 과 같은 모양).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 겹침: 1151 은 "이미 맞지만 느린 코드"를 고친다(중복 제거·한 방향 목록 대조·IP 세기·대기열·백분위). 여기서는 처음부터 효율적으로 쓴다:
#   두 번 이상 나온 요청 ID 와 횟수를 처음 본 순서로(1151 dedup 은 중복 없이 나열만, 1152 first_repeat 는 한 개만),
#   이미 정렬된 두 명단의 추가·삭제를 한 번에 병합 순서로(1151 unmonitored 는 한 방향만, 입력 순서),
#   (1153 config_diff 는 키로 찾는 딕셔너리 비교라 정렬이 필요 없고, account_diff 는 이미 정렬된 두 목록을 두 포인터로 한 번 병합하는 것이 핵심이라 다르다),
#   여러 구간 합 질의를 누적 합으로(1159 busiest_window 는 고정 길이 K 하나, 1169 sum_k_periods 는 합이 K 인 구간 수),
#   한 대씩 빼고 남은 합·최댓값을 미리 계산한 값으로(새 소재).
#   "문자열 이어 붙이기 대신 join" 은 CPython 이 s += t 를 제자리 확장으로 빠르게 처리해 큰 입력에서 시간 초과가 확실히 나지 않아 넣지 않았다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.14초, 서로 다른 ID 마다 list.count 하는 풀이는 timeout 40(30만 줄·15만 종류)
REP = Lab('repeat_ids', r'''
import random, collections
def solve(inp):
    c = collections.Counter(x.strip() for x in inp.split('\n') if x.strip())
    out = [f'{k} {n}' for k, n in c.items() if n >= 2]
    return '\n'.join(out) if out else 'none'
def gen(r, n, pool):
    ids = [f'req-{r.getrandbits(40):010x}' for _ in range(pool)]
    return ''.join(i + '\n' for i in r.choices(ids, k=n))
def cases():
    r = random.Random(11701)
    cs = ['', 'req-1\n', 'req-1\nreq-2\nreq-3\n', 'a\na\n', 'b\na\nb\na\nc\na\n', 'x\n\ny\nx\n\n', 'z\ny\nx\ny\nz\n']
    cs += [gen(r, 30, 20), gen(r, 3000, 2000)]
    return cs
def big():
    return gen(random.Random(11702), 300000, 200000)
''', 'r-1001\nr-1002\nr-1001\nr-1003\nr-1002\nr-1001\nr-1004\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.17초, 옛 명단 한 명마다 새 명단 리스트에서 in 으로 찾는 풀이는 timeout 40(20만 명씩)
DIFF = Lab('account_diff', r'''
import random
def parse(inp):
    old, new, cur = [], [], None
    for x in inp.split('\n'):
        if x == '--- old': cur = old
        elif x == '--- new': cur = new
        elif x.strip() and cur is not None: cur.append(x.strip())
    return old, new
def solve(inp):
    old, new = parse(inp)
    i = j = 0
    out = []
    while i < len(old) or j < len(new):
        if j == len(new) or (i < len(old) and old[i] < new[j]):
            out.append('- ' + old[i]); i += 1
        elif i == len(old) or new[j] < old[i]:
            out.append('+ ' + new[j]); j += 1
        else:
            i += 1; j += 1
    return '\n'.join(out) if out else 'same'
def gen(r, total, n_old, n_new):
    names = sorted({f'u{r.getrandbits(36):09x}' for _ in range(total)})
    old = sorted(r.sample(names, n_old))
    new = sorted(r.sample(names, n_new))
    return '--- old\n' + ''.join(x + '\n' for x in old) + '--- new\n' + ''.join(x + '\n' for x in new)
def cases():
    r = random.Random(11703)
    cs = ['--- old\n--- new\n', '--- old\nkim\n--- new\n', '--- old\n--- new\nkim\n', '--- old\na\nb\n--- new\na\nb\n',
          '--- old\na\nc\ne\n--- new\nb\nd\nf\n', '--- old\nB\na\nb\n--- new\nA\na\nc\n', '--- old\nuser1\nuser10\nuser2\n--- new\nuser1\nuser2\nuser3\n']
    cs += [gen(r, 30, 15, 15), gen(r, 4000, 2500, 2600)]
    return cs
def big():
    r = random.Random(11704)
    names = sorted({f'u{r.getrandbits(36):09x}' for _ in range(260000)})
    keep = r.sample(names, 190000)
    ks = set(keep)
    others = [x for x in names if x not in ks]
    old = sorted(keep + others[:10000])
    new = sorted(keep + others[10000:21000])
    return '--- old\n' + ''.join(x + '\n' for x in old) + '--- new\n' + ''.join(x + '\n' for x in new)
''', '--- old\nalice\nbob\ncarol\ndave\n--- new\nalice\ncarol\nerin\nfrank\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.30초, 질의마다 구간을 sum 하는 풀이는 timeout 40(20만 분·20만 질의)
RNG = Lab('range_traffic', r'''
import random, itertools
def solve(inp):
    t = inp.split()
    if not t: return ''
    n, q = int(t[0]), int(t[1])
    pre = [0] + list(itertools.accumulate(int(x) for x in t[2:2 + n]))
    out = []
    for k in range(q):
        a, b = int(t[2 + n + 2 * k]), int(t[3 + n + 2 * k])
        out.append(str(pre[b] - pre[a - 1]))
    return '\n'.join(out)
def gen(r, n, q, hi):
    v = [r.randint(0, hi) for _ in range(n)]
    qs = []
    for _ in range(q):
        a = r.randint(1, n); b = r.randint(a, n)
        qs.append(f'{a} {b}')
    return f'{n} {q}\n' + ''.join(f'{x}\n' for x in v) + ''.join(x + '\n' for x in qs)
def cases():
    r = random.Random(11705)
    cs = ['1 1\n7\n1 1\n', '3 0\n1\n2\n3\n', '4 4\n5\n0\n0\n5\n1 4\n2 3\n1 1\n4 4\n', '5 2\n10\n20\n30\n40\n50\n1 5\n3 3\n']
    cs += [gen(r, 20, 15, 9), gen(r, 3000, 2000, 10 ** 9)]
    return cs
def big():
    return gen(random.Random(11706), 200000, 200000, 10 ** 6)
''', '6 3\n120\n80\n0\n300\n50\n90\n1 3\n2 5\n4 4\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.24초, 서버마다 나머지를 다시 모아 sum·max 하는 풀이는 timeout 40(15만 대)
N1 = Lab('n_minus_one', r'''
import random
def solve(inp):
    rows = []
    for x in inp.split('\n'):
        if x.strip():
            n, c = x.split(); rows.append((n, int(c)))
    if len(rows) == 1:
        return f'{rows[0][0]} 0 0'
    total = sum(c for _, c in rows)
    order = sorted(range(len(rows)), key=lambda i: -rows[i][1])
    top = order[:2]
    out = []
    for i, (n, c) in enumerate(rows):
        m = rows[top[1]][1] if i == top[0] else rows[top[0]][1]
        out.append(f'{n} {total - c} {m}')
    return '\n'.join(out)
def gen(r, n, hi):
    return ''.join(f'srv-{i:06d} {r.randint(1, hi)}\n' for i in range(n))
def cases():
    r = random.Random(11707)
    cs = ['', 'web1 40\n', 'web1 40\nweb2 70\n', 'a 5\nb 5\nc 5\n', 'a 9\nb 3\nc 9\nd 1\n', 'a 1\nb 2\nc 100\n', 'big 100\nx 1\ny 2\n']
    cs += [gen(r, 25, 50), gen(r, 3000, 10 ** 6)]
    return cs
def big():
    r = random.Random(11708)
    rows = [f'srv-{i:06d} {r.randint(1, 10 ** 6)}\n' for i in range(150000)]
    rows[r.randrange(150000)] = 'srv-peak 5000000\n'
    return ''.join(rows)
''', 'web1 40\nweb2 70\nweb3 70\ndb1 90\ncache 30\n', big_limit=3)

b = SetBuilder(1170, '처음부터 빠르게 쓰기: 두 번 나온 요청, 정렬된 두 명단 비교, 구간 합 질의, 한 대가 빠질 때',
               '편집기에 파이썬 코드를 써서, 처음부터 데이터가 커져도 버티는 프로그램을 씁니다. 두 번 이상 나온 요청 ID 를 처음 본 순서로, 이미 정렬된 두 계정 명단의 추가·삭제, '
               '분마다 전송량에 대한 여러 구간 합 질의, 서버 한 대씩 빠질 때 남는 용량을 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 25, '🚀',
               [{"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"},
                {"title": "Python 문서: itertools.accumulate", "url": "https://docs.python.org/3/library/itertools.html#itertools.accumulate"}], 1170)
b.use_case = '반복 안에서 전체를 다시 훑는 코드를 처음부터 피해서, 로그·명단·지표가 수십만 줄이 되어도 몇 초 안에 답을 낼 수 있어요.'



def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(REP, '두 번 이상 나온 요청 ID',
    '`repeat_ids.py` 의 입력은 줄마다 요청 ID 입니다(빈 줄은 무시). 재시도로 **두 번 이상** 들어온 요청을 찾으려고 합니다. 그런 ID 를 **처음 나온 순서대로** `ID 횟수` 꼴로 한 줄씩 출력하세요. '
    '두 번 이상 나온 ID 가 없으면 `none` 을 출력합니다.\n\n'
    '예시 입력의 답은 `r-1001 3`, `r-1002 2` 입니다(r-1003·r-1004 는 한 번씩이라 빠지고, r-1001 이 r-1002 보다 먼저 나왔습니다).',
    '한 번 훑으면서 ID 마다 횟수를 더해 가세요. 파이썬 3.7 부터 `dict`(와 `collections.Counter`)는 **처음 넣은 순서**를 지키므로, 다 센 뒤 그 순서대로 2 이상만 고르면 됩니다. '
    '서로 다른 ID 마다 전체 목록에서 `count` 를 부르면 30만 줄 × 15만 종류입니다.',
    "cat > /root/algo/repeat_ids.py <<'EOF'\nimport sys\nfrom collections import Counter\n\n"
    "count = Counter(x.strip() for x in sys.stdin.read().split('\\n') if x.strip())\n"
    "out = [f'{k} {n}' for k, n in count.items() if n >= 2]\nprint('\\n'.join(out) if out else 'none')\nEOF\n"
    "python3 /root/algo/repeat_ids.py < /root/algo/repeat_ids_example.txt\n\n"
    "# 한 번 훑어 세기 O(N). Counter 는 dict 라 처음 넣은 순서를 기억해서, 순서용 리스트를 따로 둘 필요가 없다\n"
    "# 서로 다른 ID 마다 list.count 를 부르면 O(N × 종류 수) 라 작은 로그에서만 버틴다")

lab(DIFF, '정렬된 두 계정 명단 비교',
    '`account_diff.py` 의 입력은 `--- old` 줄 아래 어제 계정 명단, `--- new` 줄 아래 오늘 계정 명단입니다. 두 명단은 각각 **이미 문자열순(파이썬 기본 비교)으로 정렬**돼 있고 한 명단 안에 같은 이름은 없습니다.\n\n'
    '어제만 있는 계정은 `- 이름`, 오늘만 있는 계정은 `+ 이름` 으로, 두 종류를 섞어 **이름의 문자열순으로** 한 줄씩 출력하세요. 바뀐 것이 없으면 `same` 을 출력합니다.\n\n'
    '예시 입력의 답은 `- bob`, `- dave`, `+ erin`, `+ frank` 입니다.',
    '두 명단이 이미 정렬돼 있으니 맨 앞끼리 비교하면서 작은 쪽을 한 칸씩 넘기세요. 같으면 둘 다 넘기고, 다르면 작은 쪽이 상대 명단에 없는 이름입니다. 한쪽이 먼저 끝나면 나머지를 그대로 내보냅니다. '
    '어제 명단 한 명마다 오늘 명단 리스트에서 `in` 으로 찾으면 20만 × 20만 번 비교입니다.',
    "cat > /root/algo/account_diff.py <<'EOF'\nimport sys\n\nold, new, cur = [], [], None\nfor x in sys.stdin.read().split('\\n'):\n    if x == '--- old':\n        cur = old\n    elif x == '--- new':\n        cur = new\n"
    "    elif x.strip() and cur is not None:\n        cur.append(x.strip())\n\n"
    "out = []\ni = j = 0\nwhile i < len(old) and j < len(new):\n    if old[i] == new[j]:\n        i += 1\n        j += 1\n    elif old[i] < new[j]:\n        out.append('- ' + old[i])\n        i += 1\n    else:\n        out.append('+ ' + new[j])\n        j += 1\n"
    "out += ['- ' + x for x in old[i:]]\nout += ['+ ' + x for x in new[j:]]\nprint('\\n'.join(out) if out else 'same')\nEOF\n"
    "python3 /root/algo/account_diff.py < /root/algo/account_diff_example.txt\n\n"
    "# 두 손가락이 각자 앞으로만 가므로 O(N + M). 정렬된 입력을 이미 받았다면 집합을 만들고 다시 정렬하는 것보다 일이 적다\n"
    "# 셸의 comm -3 old.txt new.txt 가 같은 원리의 셸 도구다(출력 형식은 다름, 두 파일이 같은 기준으로 정렬돼 있어야 한다)")

lab(RNG, '분마다 전송량의 구간 합',
    '`range_traffic.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 1분부터 N분까지 분마다의 전송량(0 이상의 정수), 그다음 Q 줄은 질의 `a b`(1 ≤ a ≤ b ≤ N)입니다. '
    '질의마다 **a분부터 b분까지(양 끝 포함)** 전송량의 합을 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `200`, `430`, `300` 입니다(1~3분 120+80+0, 2~5분 80+0+300+50, 4분 300).',
    '질의를 받기 전에 "1분부터 i분까지의 합"을 모든 i 에 대해 한 번 만들어 두세요(맨 앞에 0 을 하나 두면 편합니다). 그러면 a~b 의 합은 두 값의 차 하나입니다. '
    '질의마다 구간을 `sum` 하면 20만 질의 × 평균 수만 칸입니다.',
    "cat > /root/algo/range_traffic.py <<'EOF'\nimport sys\n\nt = sys.stdin.read().split()\nn, q = int(t[0]), int(t[1])\npre = [0] * (n + 1)\nfor i in range(n):\n    pre[i + 1] = pre[i] + int(t[2 + i])\n"
    "out = []\nfor k in range(q):\n    a = int(t[2 + n + 2 * k])\n    b = int(t[3 + n + 2 * k])\n    out.append(str(pre[b] - pre[a - 1]))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/range_traffic.py < /root/algo/range_traffic_example.txt\n\n"
    "# 누적 합을 만드는 데 O(N), 질의마다 O(1) 이라 전체 O(N + Q). 질의마다 더하면 O(N × Q)\n"
    "# itertools.accumulate 로도 누적 합을 만들 수 있다. 값이 중간에 바뀌는 문제라면 펜윅 트리 같은 다른 구조가 필요하다")

lab(N1, '서버 한 대가 빠질 때 남는 용량',
    '`n_minus_one.py` 의 입력은 줄마다 `서버이름 용량`(1 이상의 정수, 이름은 겹치지 않음)입니다. 서버가 한 대씩 장애로 빠지는 경우를 점검하려고 합니다. '
    '입력 순서대로 서버마다 `이름 남은합계 남은최대` 를 출력하세요. 남은합계와 남은최대는 **그 서버를 뺀 나머지 서버들**의 용량 합과 가장 큰 용량입니다.\n\n'
    '- 서버가 한 대뿐이면 `이름 0 0` 입니다. 입력이 비었으면 아무것도 출력하지 않습니다.\n'
    '- 가장 큰 용량을 가진 서버가 여럿이면, 그중 한 대가 빠져도 남은최대는 그대로입니다.\n\n'
    '예시 입력의 답은 `web1 260 90`, `web2 230 90`, `web3 230 90`, `db1 210 70`, `cache 270 90` 입니다(전체 합 300, db1 이 빠지면 남은 최대는 70).',
    '반복 전에 전체 합과 **가장 큰 용량, 두 번째로 큰 용량**(가장 큰 서버가 아닌 쪽에서 가장 큰 값)을 한 번 구해 두세요. 남은합계는 전체 합에서 자기 용량을 빼면 되고, 남은최대는 자기가 가장 큰 서버일 때만 두 번째 값입니다. '
    '서버마다 나머지를 다시 모아 `sum`·`max` 하면 15만 대 × 15만 대입니다.',
    "cat > /root/algo/n_minus_one.py <<'EOF'\nimport sys\n\nrows = []\nfor x in sys.stdin.read().split('\\n'):\n    if x.strip():\n        name, cap = x.split()\n        rows.append((name, int(cap)))\n\n"
    "total = sum(c for _, c in rows)\nbest = second = 0\nbest_i = -1\nfor i, (_, c) in enumerate(rows):\n    if c > best:\n        best, second, best_i = c, best, i\n    elif c > second:\n        second = c\n"
    "for i, (name, c) in enumerate(rows):\n    print(name, total - c, second if i == best_i else best)\nEOF\n"
    "python3 /root/algo/n_minus_one.py < /root/algo/n_minus_one_example.txt\n\n"
    "# 합계와 위 두 값을 한 번에 구해 두면 서버마다 O(1) 이라 전체 O(N). 매번 나머지를 모으면 O(N²)\n"
    "# 가장 큰 값이 둘 이상이면 second 에도 같은 값이 들어가므로 동점이 저절로 처리된다. 한 대뿐이면 total - c 와 second 가 둘 다 0")

if __name__ == '__main__':
    preview(b)
