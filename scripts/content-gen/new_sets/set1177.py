import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1177: 알고리즘 단원 133(이진 탐색) 심화 — 1156·1157·1171 뒤. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 실습은 algo_lab.Lab 이 숨은 입력·큰 입력으로 채점한다.
# 겹침: 1156 은 bisect 의 뜻·경계 실수·처음 깨진 빌드·//, 1157 은 range_count·min_capacity·ip_owner·last_release·bisect_right,
#   1171 은 min_rate·tier_bill·ring_log·fair_cap(정수 답 이진 탐색 두 개, 누적합+bisect, 회전 배열).
#   여기서는 한 단계 깊게: 실수 답 이진 탐색이 끝나지 않는 이유(부동소수 간격)와 반복 횟수 고정, 값으로 이진 탐색해 "v 이하 개수" 로 K 번째 찾기(퀴즈·순서·실습),
#   질문마다 누적합 위에서 경계를 찾는 수위 맞추기(물 채우기), 정렬된 시작·끝 목록 두 개의 bisect 로 구간 겹침 세기를 다룬다.
#   1171 fair_cap 은 합이 예산을 넘지 않게 위를 자르는 공정 배분 상한(질의 하나, 상한 값을 이진 탐색)이고, 여기 fill_level 은 바닥을 채우는 수위이며
#   질의가 10만 개라 정렬+누적합으로 '수위가 닿는 개수' 경계를 bisect 해 질의당 O(log N) 에 답한다(질의마다 이진 탐색+전체 합은 느린 풀이).
#   1172 budget_pairs(예산 안 조합 수, 투 포인터)는 개수 하나를 세고, 여기 kth_latency 는 그 세기를 판정으로 써서 K 번째 값을 찾는다.
# 큰 입력 실측(2026-12-15, 이 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 약 0.2초, 질문마다 디스크 전체를 훑는(수위를 이진 탐색하며 매번 합을 구하는) 풀이는 timeout 40 에서도 끝나지 않음
FILL = Lab('fill_level', r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    n, q = map(int, ls[0].split())
    a = sorted(int(x) for x in ls[1:1 + n])
    pre = [0]
    for v in a: pre.append(pre[-1] + v)
    need = [a[i] * (i + 1) - pre[i + 1] for i in range(n)]
    out = []
    for x in ls[1 + n:1 + n + q]:
        x = int(x)
        k = bisect.bisect_right(need, x)
        out.append(str((x + pre[k]) // k))
    return '\n'.join(out)
def gen(r, n, q, hi):
    a = [r.randint(0, hi) for _ in range(n)]
    full = max(a) * n - sum(a)
    xs = [r.randint(0, full + n) for _ in range(q)]
    return f'{n} {q}\n' + ''.join(f'{v}\n' for v in a) + ''.join(f'{x}\n' for x in xs)
def cases():
    r = random.Random(11771)
    cs = ['1 0\n5\n', '1 3\n7\n0\n1\n100\n', '3 2\n5\n5\n5\n0\n4\n', '2 4\n0\n10\n9\n10\n11\n12\n',
          '4 5\n40\n10\n30\n20\n24\n25\n26\n59\n60\n', '3 1\n0\n0\n1000000000\n1999999999\n']
    cs += [gen(r, 8, 20, 50), gen(r, 300, 300, 10 ** 6), gen(r, 3000, 500, 10 ** 9)]
    return cs
def big():
    return gen(random.Random(11772), 100000, 100000, 10 ** 9)
''', '4 4\n40\n10\n30\n20\n0\n25\n59\n100\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.3초, 모든 조합을 만들어 정렬하는 풀이는 16억 개라 메모리 512MiB 에서 MemoryError, 힙으로 K 번 꺼내는 풀이는 timeout 40 에서도 끝나지 않음
KTH = Lab('kth_latency', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    n, m, k = map(int, ls[0].split())
    a = sorted(map(int, ls[1].split()))
    b = sorted(map(int, ls[2].split()))
    def cnt(v):
        c, j = 0, m - 1
        for x in a:
            while j >= 0 and x + b[j] > v: j -= 1
            if j < 0: break
            c += j + 1
        return c
    lo, hi = a[0] + b[0], a[-1] + b[-1]
    while lo < hi:
        mid = (lo + hi) // 2
        if cnt(mid) >= k: hi = mid
        else: lo = mid + 1
    return str(lo)
def gen(r, n, m, k, hi):
    a = [r.randint(1, hi) for _ in range(n)]
    b = [r.randint(1, hi) for _ in range(m)]
    return f'{n} {m} {k}\n' + ' '.join(map(str, a)) + '\n' + ' '.join(map(str, b)) + '\n'
def cases():
    r = random.Random(11773)
    cs = ['1 1 1\n7\n5\n', '2 3 1\n4 1\n9 2 6\n', '2 3 6\n4 1\n9 2 6\n', '3 3 5\n10 30 20\n5 25 15\n',
          '3 2 4\n5 5 5\n1 1\n', '4 1 2\n8 3 3 1\n10\n', '2 2 2\n1 100\n1 100\n', '2 2 3\n1 100\n1 100\n']
    cs += [gen(r, 10, 7, 33, 50), gen(r, 300, 400, 777, 10 ** 6), gen(r, 2000, 1500, 1234567, 10 ** 6)]
    return cs
def big():
    r = random.Random(11774)
    return gen(r, 40000, 40000, 600000000, 10 ** 6)
''', '3 3 5\n10 30 20\n5 25 15\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 약 0.2초, 질문마다 점검 창 전체를 훑는 풀이는 timeout 40 에서도 끝나지 않음
OVER = Lab('window_overlap', r'''
import random, bisect
def solve(inp):
    ls = inp.split('\n')
    n, q = map(int, ls[0].split())
    ws = [tuple(map(int, x.split())) for x in ls[1:1 + n]]
    starts = sorted(s for s, e in ws)
    ends = sorted(e for s, e in ws)
    out = []
    for x in ls[1 + n:1 + n + q]:
        a, b = map(int, x.split())
        out.append(str(n - bisect.bisect_right(ends, a) - (n - bisect.bisect_left(starts, b))))
    return '\n'.join(out)
def gen(r, n, q, span, wlen, qlen):
    rows = []
    for _ in range(n):
        s = r.randint(0, span); rows.append(f'{s} {s + r.randint(1, wlen)}\n')
    qs = []
    for _ in range(q):
        a = r.randint(0, span); qs.append(f'{a} {a + r.randint(1, qlen)}\n')
    return f'{n} {q}\n' + ''.join(rows) + ''.join(qs)
def cases():
    r = random.Random(11775)
    cs = ['0 2\n0 10\n5 6\n', '1 0\n0 10\n', '1 4\n10 20\n0 10\n20 30\n9 11\n19 21\n', '1 2\n10 20\n12 15\n0 100\n',
          '3 3\n0 10\n0 10\n10 20\n10 11\n9 10\n0 1\n', '2 2\n5 6\n6 7\n6 7\n5 6\n']
    cs += [gen(r, 10, 15, 60, 15, 20), gen(r, 500, 500, 10080, 240, 600), gen(r, 3000, 3000, 10080, 60, 30)]
    return cs
def big():
    return gen(random.Random(11776), 100000, 100000, 10080, 240, 600)
''', '4 4\n60 120\n100 200\n200 260\n300 400\n120 200\n0 60\n110 310\n250 300\n', big_limit=3)

b = SetBuilder(1177, '이진 탐색 심화: 실수 답, K 번째 값을 개수로 찾기, 고르게 채우는 수위, 점검 창 겹침',
               '이진 탐색을 한 단계 깊게 다룹니다. 실수 답을 찾는 반복이 끝나지 않는 이유와 반복 횟수를 정하는 법, "v 이하가 몇 개인가" 를 세어 K 번째 값을 찾는 법을 퀴즈로 익히고, '
               '편집기에 파이썬 코드를 써서 데이터를 가장 덜 찬 디스크부터 고르게 채울 때의 수위, 두 구간 지연을 더한 모든 경로 중 K 번째로 빠른 지연, '
               '질의 구간과 겹치는 점검 창의 수를 구해 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 133, 87, '🔭',
               [{"title": "Python 문서: bisect", "url": "https://docs.python.org/3/library/bisect.html"},
                {"title": "Python 문서: 부동소수점 산술의 문제와 한계", "url": "https://docs.python.org/3/tutorial/floatingpoint.html"}], 1177)
b.advanced = True
b.use_case = '경계가 실수이거나, 다 만들 수 없을 만큼 많은 조합의 K 번째이거나, 질문이 수만 개 쏟아지는 경우에도 정렬과 이진 탐색으로 질문마다 바로 답할 수 있어요.'

b.choice('실수 답을 찾는 반복이 끝나지 않는다',
         '답이 0 ~ 10¹² 사이 **실수**인 문제를 `while hi - lo > 1e-9:` 로 절반씩 줄여 찾았더니, 답이 클 때 반복이 끝나지 않습니다. 가장 알맞은 설명은 무엇일까요?',
         '10¹² 근처에서 파이썬 실수(float)가 나타낼 수 있는 값은 얼마나 촘촘할까요?',
         ['그 크기의 실수 사이 간격이 1e-9 보다 커서 lo·hi 가 더는 안 바뀐다',
          '`mid` 를 `(lo + hi) // 2` 로 구하지 않아서 소수가 끝없이 생긴다',
          '`1e-9` 가 너무 커서 그렇고 `1e-15` 로 줄이면 끝난다',
          '`hi = mid` 대신 `hi = mid - 1e-9` 로 줄이지 않아 범위가 안 준다'], 0,
         'float 는 유효 숫자가 약 16자리라 10¹² 근처에서는 이웃한 값의 간격이 약 1.2e-4 입니다. lo 와 hi 가 이웃한 두 값이 되면 mid 가 둘 중 하나로 반올림돼 범위가 줄지 않고, hi - lo 는 1e-9 아래로 내려가지 않습니다. '
         '그래서 실수 이진 탐색은 `for _ in range(100):` 처럼 **반복 횟수를 정합니다**(100번이면 처음 범위의 2¹⁰⁰ 분의 1). 오차를 더 작게(1e-15) 하면 더 작은 답에서도 막히고, `//` 는 정수 내림이라 실수 답을 버리며, `mid - 1e-9` 는 그 크기에서 mid 와 같은 값입니다. '
         '출력 자리수가 정해져 있으면 처음부터 정수(예: 값 × 1000)로 바꿔 정수 이진 탐색을 하는 것도 방법입니다.')

b.choice('K 번째로 빠른 경로를 찾는 비용',
         '클라이언트→엣지 지연 N = 10만 개, 엣지→오리진 지연 M = 10만 개가 있고(각 0 ~ 100만 ms), 두 값을 더한 **100억 가지 경로 지연 중 K 번째로 작은 값**을 구합니다. 두 목록을 정렬한 뒤 가장 알맞은 방법은 무엇일까요?',
         '값 v 를 하나 정하면 "v 이하인 경로가 몇 개인가" 는 두 정렬 목록을 한 번씩 훑어 셀 수 있습니다.',
         ['값 v 를 이진 탐색하며 v 이하인 경로 수를 센다',
          '모든 경로 지연을 리스트로 만들어 정렬한 뒤 K 번째를 본다',
          '최소 힙에 (a[i] + b[0]) 을 넣고 K 번 꺼내며 다음 후보를 넣는다',
          '두 목록의 K 번째 값끼리 더한 `a[K-1] + b[K-1]` 을 답으로 쓴다'], 0,
         '"v 이하 개수" 는 v 가 커질수록 늘어나는 단조 함수라, 개수가 처음 K 이상이 되는 v 가 답입니다. 세기는 투 포인터로 O(N + M) = 20만, 값 범위 0 ~ 200만이라 약 21번이면 400만 번 남짓입니다. '
         '모두 만들면 100억 개라 메모리부터 모자라고, 힙은 K 번 꺼내야 해서 K 가 수십억이면 끝나지 않습니다(K 가 작을 때만 좋음). `a[K-1] + b[K-1]` 은 조합 순서와 상관없는 값이라 틀립니다.')

b.fill('질의 구간과 겹치는 점검 창 수',
       '점검 창 n 개 `[s, e)` 의 시작을 정렬한 `starts`, 끝을 정렬한 `ends` 가 있습니다. 질의 `[a, b)` 와 겹치는 창 수는 "전체 - **a 이전에 끝난 창**(e ≤ a) - **b 이후에 시작한 창**(s ≥ b)" 입니다. 빈칸을 고르세요.',
       '첫 빈칸은 a 와 **같은** 끝도 세야 하고, 둘째 빈칸은 b 와 같은 시작이 "b 이후" 쪽에 들어가야 합니다.',
       'import bisect\nended = bisect.{0}(ends, a)\nlater = n - bisect.{1}(starts, b)\nprint(n - ended - later)',
       ['bisect_right', 'bisect_left', 'insort', 'index'], [0, 1],
       '`bisect_right(ends, a)` 는 a 이하인 끝의 개수라 e == a(딱 맞닿아 끝난 창)까지 셉니다. `bisect_left(starts, b)` 는 b 미만인 시작의 개수라 n 에서 빼면 s ≥ b 인 창 수입니다. '
       's < e 라 두 무리는 겹치지 않아 그대로 빼면 됩니다. 반대로 쓰면 맞닿은 창을 겹친다고 잘못 셉니다. `insort` 는 넣기, `index` 는 앞에서부터 훑는 O(n) 입니다. 질문마다 O(log n) 입니다.')

b.order('값으로 K 번째 찾기',
        '정렬된 두 지연 목록 a, b 에서 `a[i] + b[j]` 전체 중 K 번째로 작은 값을 찾습니다. 순서대로 카드를 놓으세요.',
        '답이 될 수 있는 값의 범위를 정하고, 가운데 값 이하의 개수로 범위를 반씩 줄입니다.',
        ['센 수가 K 이상이면 hi = mid, 아니면 lo = mid + 1 로 옮긴다', 'lo 를 가장 작은 합 a[0] + b[0], hi 를 가장 큰 합으로 둔다', 'lo 를 K 번째 값으로 출력한다',
         'lo 와 hi 가 같아질 때까지 위 과정을 되풀이한다', 'mid = (lo + hi) // 2 이하인 합의 개수를 투 포인터로 센다'],
        [1, 4, 0, 3, 2],
        '범위를 정하고 → 가운데 값 이하인 개수를 세고 → K 이상이면 답은 mid 이하라 hi = mid, 아니면 lo = mid + 1 → lo == hi 까지 되풀이 → lo 가 답입니다. '
        '"개수 ≥ K 인 가장 작은 v" 는 늘 실제 합 중 하나입니다(그보다 1 작은 값에서는 개수가 K 미만이므로, v 자신이 합으로 나타납니다). 행·열이 정렬된 표의 K 번째도 같은 방식입니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(FILL, '가장 덜 찬 디스크부터 고르게 채울 때의 수위',
    '`fill_level.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 디스크별 지금 사용량(GB), 그다음 Q 줄은 질문마다 새로 담을 데이터 양 X(GB) 입니다. 질문은 서로 따로입니다(앞 질문에서 담은 것은 없던 일).\n\n'
    'X 를 1GB 단위로 나눠 아무 디스크에나 담을 수 있고 디스크 용량은 넉넉합니다. **가장 적게 찬 디스크의 사용량을 가능한 한 크게** 만들었을 때 그 값을 질문마다 한 줄씩 출력하세요. '
    '곧 `max(0, m - 사용량)` 을 모든 디스크에 대해 더한 값이 X 이하인 가장 큰 정수 m 입니다.\n\n'
    '예시 입력의 답은 `10`, `27`, `39`, `50` 입니다(X=25: 10·20 짜리를 27 까지 올리면 17+7=24, 28 이면 26 이 필요).',
    '사용량을 정렬하고 누적합을 두면, 가장 덜 찬 k 개를 k 번째 사용량까지 올리는 데 드는 양 `a[k-1]×k - 누적합[k]` 가 k 에 대해 늘어나기만 합니다. 이 배열에서 X 이하인 마지막 k 를 `bisect` 로 찾으면 답은 `(X + 누적합[k]) // k` 입니다. '
    '(m 을 이진 탐색하며 필요한 양을 `bisect` 와 누적합으로 구해도 됩니다.) 질문마다 디스크 전체를 훑으면 10만 × 10만입니다.',
    "cat > /root/algo/fill_level.py <<'EOF'\nimport sys, bisect\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\na = sorted(int(x) for x in lines[1:1 + n])\n"
    "prefix = [0]\nfor v in a:\n    prefix.append(prefix[-1] + v)\n"
    "# cost[i]: 가장 덜 찬 i+1 개를 a[i] 까지 올리는 데 드는 양 (늘어나기만 한다)\ncost = [a[i] * (i + 1) - prefix[i + 1] for i in range(n)]\n"
    "out = []\nfor x in lines[1 + n:1 + n + q]:\n    x = int(x)\n    k = bisect.bisect_right(cost, x)      # 올릴 디스크 수 (cost[0] = 0 이라 1 이상)\n    out.append(str((x + prefix[k]) // k))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/fill_level.py < /root/algo/fill_level_example.txt\n\n"
    "# 정렬 O(N log N) + 질문마다 O(log N). k 개를 고르게 올리면 수위는 (X + 그 k 개 합) / k 이고, 1GB 단위라 내림한다\n"
    "# 물 채우기(water filling)라 부르는 꼴로, 큐·파티션에 부하를 고르게 얹거나 예산을 가장 부족한 쪽부터 채울 때도 같다")

lab(KTH, '두 구간 지연을 더한 경로 중 K 번째로 빠른 값',
    '`kth_latency.py` 의 입력 첫 줄은 `N M K`, 둘째 줄은 클라이언트→엣지 지연 N 개, 셋째 줄은 엣지→오리진 지연 M 개(공백으로 구분, 정렬돼 있지 않음)입니다. '
    '경로는 둘째 줄에서 하나, 셋째 줄에서 하나를 고른 N×M 가지이고 지연은 두 값의 합입니다. 모든 경로 지연을 작은 것부터 늘어놓았을 때(같은 값도 따로 셈) **K 번째 값**을 출력하세요. '
    'N, M 은 1 이상이고 1 ≤ K ≤ N×M 입니다. 큰 입력은 N = M = 4만(16억 가지)입니다.\n\n'
    '예시 입력(K=5)의 답은 `35` 입니다(합을 늘어놓으면 15 25 25 35 35 35 45 45 55).',
    '경로를 다 만들지 말고 **답이 될 값**을 이진 탐색하세요. 값 v 를 정하면 "v 이하인 경로 수" 는 둘 다 정렬해 두고 a 를 작은 것부터, b 쪽 포인터를 큰 쪽에서 왼쪽으로만 옮기며 O(N + M) 에 셀 수 있습니다(`bisect` 로 세도 됩니다). '
    '개수가 처음 K 이상이 되는 가장 작은 v 가 답입니다. 힙으로 K 번 꺼내는 방법은 K 가 수억이면 끝나지 않습니다.',
    "cat > /root/algo/kth_latency.py <<'EOF'\nimport sys, bisect\n\nlines = sys.stdin.read().split('\\n')\nn, m, k = map(int, lines[0].split())\na = sorted(map(int, lines[1].split()))\nb = sorted(map(int, lines[2].split()))\n\n"
    "def at_most(v):\n    # 합이 v 이하인 경로 수\n    return sum(bisect.bisect_right(b, v - x) for x in a)\n\n"
    "lo, hi = a[0] + b[0], a[-1] + b[-1]\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if at_most(mid) >= k:\n        hi = mid\n    else:\n        lo = mid + 1\nprint(lo)\nEOF\n"
    "python3 /root/algo/kth_latency.py < /root/algo/kth_latency_example.txt\n\n"
    "# 세기 한 번 O(N log M), 값 범위가 200만이라 약 21번. 16억 가지를 만들지 않는다\n"
    "# '개수 ≥ K 인 가장 작은 v' 는 늘 실제로 있는 합이다. 행·열이 정렬된 표(지연 표)의 K 번째, 두 정렬 목록 합친 것의 중앙값도 같은 틀이다")

lab(OVER, '질의 시간대와 겹치는 점검 창 세기',
    '`window_overlap.py` 의 입력 첫 줄은 `N Q`, 다음 N 줄은 점검 창 `시작 끝`, 그다음 Q 줄은 질의 시간대 `a b` 입니다(분 단위 정수, 모두 시작 < 끝). '
    '구간은 모두 **시작 포함, 끝 제외** `[시작, 끝)` 이라 끝과 시작이 맞닿기만 하면 겹치지 않습니다. 점검 창끼리는 서로 겹칠 수 있습니다.\n\n'
    '질의마다 그 시간대와 **겹치는 점검 창 수**를 한 줄씩 출력하세요.\n\n'
    '예시 입력의 답은 `1`, `0`, `4`, `1` 입니다(120~200 은 60~120·200~260 과 맞닿기만 해 100~200 하나).',
    '겹치지 않는 창은 "질의 시작 a 이전에 끝난 창(끝 ≤ a)" 과 "질의 끝 b 이후에 시작한 창(시작 ≥ b)" 두 무리뿐이고 서로 겹치지 않습니다. 시작과 끝을 **따로** 정렬해 두고 `bisect` 로 두 무리 크기를 세어 N 에서 빼세요. '
    '맞닿은 경우가 어느 쪽 `bisect` 에 들어가는지 확인하세요. 질의마다 창 전체를 훑으면 10만 × 10만입니다.',
    "cat > /root/algo/window_overlap.py <<'EOF'\nimport sys, bisect\n\nlines = sys.stdin.read().split('\\n')\nn, q = map(int, lines[0].split())\nstarts, ends = [], []\n"
    "for x in lines[1:1 + n]:\n    s, e = map(int, x.split())\n    starts.append(s)\n    ends.append(e)\nstarts.sort()\nends.sort()\n"
    "out = []\nfor x in lines[1 + n:1 + n + q]:\n    a, b = map(int, x.split())\n    ended = bisect.bisect_right(ends, a)          # 끝 <= a\n    later = n - bisect.bisect_left(starts, b)     # 시작 >= b\n"
    "    out.append(str(n - ended - later))\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/window_overlap.py < /root/algo/window_overlap_example.txt\n\n"
    "# 정렬 O(N log N) + 질의마다 O(log N). 창을 (시작, 끝) 짝으로 한 목록에 두면 한 번의 bisect 로는 셀 수 없어, 시작·끝을 따로 정렬하는 것이 요점\n"
    "# 겹치는 창의 개수가 아니라 목록이 필요하면 구간 트리 같은 자료구조를 쓴다")

if __name__ == '__main__':
    preview(b)
