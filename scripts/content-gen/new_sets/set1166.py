import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1166: 알고리즘 단원 132(정렬과 Top-K) 코드 실습 2 — 1155 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다(세 종류 규칙은 새 퀴즈 세트용).
# 겹침: 1155 는 Top-K(slowest)·k 개 병합·경쟁 순위·팀별 Top-N·버전 정렬. 여기서는 흐르는 값의 중앙값(힙 둘), 섞인 숫자를 숫자로 정렬하는 이름 정렬,
#   빈도 Top-K(동점 규칙), 어제·오늘 순위 변화를 다룬다. 1155 의 sort_versions 는 점으로 나뉜 숫자만, 여기 natural_sort 는 글자와 숫자가 섞인 이름이다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.0초, 값마다 정렬하거나 insort 하는 풀이는 17초(40만 개)
MED = Lab('running_median', r'''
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
def cases():
    r = random.Random(11661)
    cs = ['', '7\n', '5\n3\n', '1\n2\n3\n4\n', '9\n9\n9\n1\n', '10\n1\n10\n1\n5\n']
    cs += [''.join(f'{r.randint(0, 20)}\n' for _ in range(40)), ''.join(f'{r.randint(-1000, 1000)}\n' for _ in range(3000))]
    return cs
def big():
    r = random.Random(11662)
    return ''.join(f'{r.randint(1, 10 ** 6)}\n' for _ in range(400000))
''', '120\n80\n300\n95\n40\n500\n', big_limit=3)

NAT = Lab('natural_sort', r'''
import random, re
def key(s):
    return ([(0, int(p)) if p.isdigit() else (1, p) for p in re.findall(r'\d+|\D+', s)], s)
def solve(inp):
    return '\n'.join(sorted((x for x in inp.split('\n') if x.strip()), key=key))
def cases():
    r = random.Random(11663)
    cs = ['web1\n', 'web10\nweb2\nweb1\n', 'db-10a\ndb-9b\ndb-10\n', 'node02\nnode2\nnode1\n', 'a\nA\nb\nB\n', 'v1.10\nv1.9\nv1.10.1\n', '10\n9\nx\n']
    pre = ['web', 'db-', 'cache', 'node-a', 'rack', 'x']
    cs.append(''.join(f'{r.choice(pre)}{r.randint(0, 120)}{r.choice(["", "-b", "b", "-" + str(r.randint(0, 20))])}\n' for _ in range(300)))
    return cs
''', 'web10\nweb2\ndb-3\nweb1\ndb-12\nweb2-b\nweb02\n')

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.4초, 메시지 종류마다 전체 목록에서 count 하는 풀이는 timeout 30
TOPF = Lab('topk_frequent', r'''
import random, collections, heapq
def solve(inp):
    ls = inp.split('\n')
    k = int(ls[0])
    c = collections.Counter(x for x in ls[1:] if x.strip())
    return '\n'.join(f'{n} {m}' for m, n in heapq.nsmallest(k, c.items(), key=lambda t: (-t[1], t[0])))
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
''', '3\nE500 timeout\nE401 auth\nE500 timeout\nE503 conn\nE401 auth\nE500 timeout\nE404 path\nE503 conn\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.8초, 사람마다 더 높은 점수를 세는 풀이는 timeout 30
RANKD = Lab('rank_change', r'''
import random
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
''', '--- yesterday\nkim 70\nlee 90\npark 80\nchoi 60\n--- today\nkim 95\nlee 90\npark 90\njung 85\nchoi 50\n', big_limit=3)

b = SetBuilder(1166, '정렬과 힙으로 풀기 2: 흐르는 중앙값, 숫자가 섞인 이름 정렬, 자주 나온 오류 K 개, 순위 변화',
               '빈 python3 파일에서 시작해 정렬·힙 프로그램을 더 씁니다. 응답 시간이 하나씩 들어올 때마다 중앙값(힙 두 개), web2 가 web10 보다 앞에 오는 이름 정렬, '
               '가장 자주 나온 오류 메시지 K 개(동점 규칙), 어제와 오늘의 순위 변화를 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 132, 65, '📊',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: Sorting HOW TO", "url": "https://docs.python.org/3/howto/sorting.html"}], 1166)
b.use_case = '값이 계속 들어오는 상황의 중앙값, 사람이 읽기 좋은 호스트 이름 순서, 동점까지 정한 Top-K 와 순위 비교를 큰 데이터에서도 바로 낼 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력·동점 포함){big}로 돌립니다.')


def lab(L, title, desc, hint, sol):
    big = ', **큰 입력(3초 한도)** ' if L.big_limit else ' '
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path, big=big), hint, sol, L.setup(), L.checks(chk))


lab(MED, '응답 시간이 들어올 때마다 중앙값',
    '`running_median.py` 의 입력은 한 줄에 하나씩 들어오는 응답 시간(정수)입니다. 값을 하나 읽을 때마다 **지금까지 읽은 값의 중앙값**을 한 줄씩 출력하세요. '
    '개수가 짝수면 가운데 두 값 중 **작은 것**입니다.\n\n'
    '예시 입력의 답은 `120 80 120 95 95 95` 을 한 줄씩 쓴 것입니다.',
    '작은 절반은 최대 힙(`heapq` 에 음수로 넣기), 큰 절반은 최소 힙에 두고, 작은 쪽이 같거나 하나 더 많게 맞추세요. 그러면 중앙값은 작은 쪽 맨 위(`-lo[0]`)입니다. '
    '값마다 정렬하거나 `bisect.insort` 로 리스트에 끼우면 40만 개에서 시간이 모자랍니다.',
    "cat > /root/algo/running_median.py <<'EOF'\nimport sys, heapq\n\nlo, hi, out = [], [], []\nfor x in sys.stdin.read().split('\\n'):\n    if not x.strip():\n        continue\n    v = int(x)\n"
    "    if not lo or v <= -lo[0]:\n        heapq.heappush(lo, -v)\n    else:\n        heapq.heappush(hi, v)\n    if len(lo) > len(hi) + 1:\n        heapq.heappush(hi, -heapq.heappop(lo))\n    elif len(hi) > len(lo):\n        heapq.heappush(lo, -heapq.heappop(hi))\n"
    "    out.append(str(-lo[0]))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/running_median.py < /root/algo/running_median_example.txt\n\n"
    "# 값마다 힙 넣기·옮기기 O(log N). heapq 는 최소 힙뿐이라 음수로 넣어 최대 힙처럼 쓴다\n"
    "# p99 같은 다른 백분위는 두 힙의 크기 비율을 99:1 로 맞추면 같은 방식으로 된다(정확한 값이 필요 없으면 근사 알고리즘을 쓴다)")

lab(NAT, '숫자가 섞인 호스트 이름 정렬',
    '`natural_sort.py` 의 입력은 줄마다 호스트 이름입니다. 이름을 **연속된 숫자 덩어리와 그 밖의 글자 덩어리**로 나눠 앞에서부터 비교해 정렬하세요.\n\n'
    '- 숫자 덩어리끼리는 **수의 크기**로, 글자 덩어리끼리는 문자열로 비교합니다. 같은 자리에서 숫자 덩어리와 글자 덩어리가 만나면 숫자 덩어리가 앞입니다.\n'
    '- 앞 덩어리가 모두 같고 한쪽이 먼저 끝나면 짧은 쪽이 앞입니다.\n'
    '- 그래도 같으면(`web02` 와 `web2`) 이름 전체의 문자열 비교로 정합니다.\n\n'
    '예시 입력의 답은 `db-3 db-12 web1 web02 web2 web2-b web10` 을 한 줄씩 쓴 것입니다.',
    '`re.findall(r"\\d+|\\D+", 이름)` 으로 덩어리를 나누고, 숫자 덩어리는 `(0, 정수)`, 글자 덩어리는 `(1, 문자열)` 로 바꾼 리스트를 키로 쓰세요. 숫자와 글자가 같은 자리에서 만나도 튜플 첫 칸 덕분에 비교 오류가 나지 않습니다. '
    '마지막 동점은 키를 `(덩어리 리스트, 이름)` 으로 두면 해결됩니다.',
    "cat > /root/algo/natural_sort.py <<'EOF'\nimport sys, re\n\ndef key(s):\n    parts = re.findall(r'\\d+|\\D+', s)\n    return ([(0, int(p)) if p.isdigit() else (1, p) for p in parts], s)\n\n"
    "names = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nprint('\\n'.join(sorted(names, key=key)))\nEOF\n"
    "python3 /root/algo/natural_sort.py < /root/algo/natural_sort_example.txt\n\n"
    "# 문자열 그대로 정렬하면 web10 이 web2 앞에 온다. ls -v, sort -V 가 비슷한 일을 한다(규칙은 조금씩 다르다)\n"
    "# int 와 str 을 직접 비교하면 TypeError 라, 종류를 나타내는 첫 칸을 붙여 비교 가능한 튜플로 만든다")

lab(TOPF, '가장 자주 나온 오류 메시지 K 개',
    '`topk_frequent.py` 의 입력 첫 줄은 K, 다음 줄부터 오류 메시지(줄 전체가 메시지, 공백 포함)입니다. 가장 많이 나온 메시지 K 개를 `횟수 메시지` 꼴로 많은 것부터 출력하세요. '
    '횟수가 같으면 **메시지 문자열순**입니다. 메시지 종류가 K 보다 적으면 있는 만큼만 출력합니다.\n\n'
    '예시 입력(K=3)의 답은 `3 E500 timeout`, `2 E401 auth`, `2 E503 conn` 입니다.',
    '`collections.Counter` 로 세고, `heapq.nsmallest(K, 항목들, key=lambda t: (-횟수, 메시지))` 로 뽑으세요. `Counter.most_common(K)` 은 동점일 때 처음 나온 순서라 이 규칙과 다릅니다. '
    '종류마다 `list.count` 를 부르면 30만 줄 × 5만 종류입니다.',
    "cat > /root/algo/topk_frequent.py <<'EOF'\nimport sys, heapq\nfrom collections import Counter\n\nlines = sys.stdin.read().split('\\n')\nk = int(lines[0])\nc = Counter(x for x in lines[1:] if x.strip())\n"
    "for m, n in heapq.nsmallest(k, c.items(), key=lambda t: (-t[1], t[0])):\n    print(n, m)\nEOF\n"
    "python3 /root/algo/topk_frequent.py < /root/algo/topk_frequent_example.txt\n\n"
    "# 세기 O(N) + 뽑기 O(종류 log K). most_common 은 동점 순서가 '처음 나온 순'이라 결과가 입력 순서에 따라 바뀐다\n"
    "# 셸: sort | uniq -c | sort -k1,1nr -k2 | head -K (메시지에 공백이 있으면 -k2 가 줄 끝까지 비교한다)")

lab(RANKD, '어제와 오늘의 순위 변화',
    '`rank_change.py` 의 입력은 `--- yesterday` 줄 아래 어제 점수, `--- today` 줄 아래 오늘 점수(`이름 점수`)입니다. 순위는 점수가 높은 순이고, 같은 점수는 **같은 순위**, 그다음 순위는 사람 수만큼 건너뜁니다(1, 2, 2, 4). '
    '줄 순서는 점수 내림차순, 같으면 이름순입니다.\n\n'
    '오늘 위 **10줄**(10명보다 적으면 있는 만큼)을 `순위 이름 점수 변화` 로 출력하세요. 변화는 `어제 순위 - 오늘 순위` 를 부호 붙여(`+2`, `-1`, `+0`), 어제 없던 사람은 `NEW` 입니다.\n\n'
    '예시 입력의 답은 `1 kim 95 +2`, `2 lee 90 -1`, `2 park 90 +0`, `4 jung 85 NEW`, `5 choi 50 -1` 입니다.',
    '하루씩 `(-점수, 이름)` 으로 정렬한 뒤 앞 사람과 점수가 같으면 그 순위를, 아니면 `위치 + 1` 을 주세요. 어제 순위는 사전에 담아 두고 오늘 위 10명만 찾아봅니다. '
    '사람마다 "나보다 점수가 높은 사람 수"를 세면 10만 명에서 100억 번입니다. 부호는 `f"{d:+d}"` 로 붙습니다.',
    "cat > /root/algo/rank_change.py <<'EOF'\nimport sys\n\ndef ranks(rows):\n    rows = sorted(rows, key=lambda t: (-t[1], t[0]))\n    rk = {}\n    for i, (n, s) in enumerate(rows):\n        if i and s == rows[i - 1][1]:\n            rk[n] = rk[rows[i - 1][0]]\n        else:\n            rk[n] = i + 1\n    return rows, rk\n\n"
    "y, t, cur = [], [], None\nfor x in sys.stdin.read().split('\\n'):\n    if x == '--- yesterday':\n        cur = y\n    elif x == '--- today':\n        cur = t\n    elif x.strip() and cur is not None:\n        n, s = x.split()\n        cur.append((n, int(s)))\n"
    "_, yr = ranks(y)\nrows, tr = ranks(t)\nfor n, s in rows[:10]:\n    d = f'{yr[n] - tr[n]:+d}' if n in yr else 'NEW'\n    print(tr[n], n, s, d)\nEOF\n"
    "python3 /root/algo/rank_change.py < /root/algo/rank_change_example.txt\n\n"
    "# 정렬 한 번에 순위가 다 나온다. 경쟁 순위(1,2,2,4)는 '앞 사람과 같으면 그 순위' 로, 조밀 순위(1,2,2,3)는 '서로 다른 점수의 수' 로 준다\n"
    "# 변화 0 도 +0 으로 찍어 '그대로' 와 '없음' 을 구분한다")

if __name__ == '__main__':
    preview(b)
