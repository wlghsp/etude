import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1761: 알고리즘 단원 211(동적 계획법 심화) 코드 편집기 실습 5개. 이론은 1327. 심화.
b = SetBuilder(1761, '동적 계획법 심화로 풀기: 설정 diff, 이웃 조각 합치기, 조직도에서 고르기, 창고 순회, 자릿수 세기',
               '편집기에 파이썬 코드를 써서 상태를 다르게 잡는 다섯 문제를 풉니다. 두 설정 파일의 지운 줄·더한 줄 찾기, 이웃한 로그 조각을 가장 싸게 합치기, 상사와 부하를 함께 못 부르는 명단, 비트마스크로 모든 창고를 도는 가장 짧은 길, 10¹⁸ 까지의 수를 자릿수로 세기입니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 211, 211, '🧠',
               [{"title": "Wikipedia: Longest common subsequence", "url": "https://en.wikipedia.org/wiki/Longest_common_subsequence"},
                {"title": "Wikipedia: Held–Karp algorithm", "url": "https://en.wikipedia.org/wiki/Held%E2%80%93Karp_algorithm"}], 1761)
b.use_case = '두 버전 비교, 병합 순서, 순회 경로처럼 까다로운 최적화 문제를 만났을 때 어떤 상태로 표를 만들지 바로 떠올릴 수 있어요.'
b.advanced = True

lab(b, chk, 'conf_diff', '두 설정의 차이를 가장 짧게',
    '옛 설정과 새 설정의 줄들이 있습니다. 순서를 지키며 그대로 두는 줄을 **가장 많이** 남기고, 나머지는 지운 줄과 더한 줄로 나타냅니다.\n\n'
    '입력 첫 줄은 `n m`, 다음 n 줄은 옛 설정, 다음 m 줄은 새 설정입니다(한 줄은 공백 없는 문자열 하나, n·m 은 0 이상). 출력은 위에서부터 한 줄에 하나씩, 그대로면 `= 줄`, 지웠으면 `- 줄`, 더했으면 `+ 줄` 입니다.\n\n'
    '방법이 여럿이면 앞에서부터 이렇게 정합니다. 두 설정의 지금 줄이 같으면 `=`. 다르면, 옛 줄을 지워도 남길 수 있는 줄 수가 **줄지 않으면** `-`, 줄면 `+`. 한쪽이 끝나면 나머지를 모두 `-` 또는 `+` 로 냅니다. `n m` 이 `0 0` 이면 아무것도 출력하지 않습니다.'
    '\n\n입력 크기: n, m ≤ 1,300',
    '`L[i][j]` 를 "옛 설정 i 번째부터 끝, 새 설정 j 번째부터 끝에서 남길 수 있는 최대 줄 수" 로 두고 뒤에서부터 채우세요. 그러면 앞에서 걸으며 `L[i+1][j] >= L[i][j+1]` 이면 지우기, 아니면 더하기로 바로 정할 수 있습니다. 지금 줄이 같을 때 짝지어도 최대라는 것이 보장됩니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, m = int(data[0]), int(data[1])
    old, new = data[2:2 + n], data[2 + n:]
    L = [None] * n + [[0] * (m + 1)]
    for i in range(n - 1, -1, -1):
        below, x = L[i + 1], old[i]
        row, right = [0] * (m + 1), 0
        for j in range(m - 1, -1, -1):
            if x == new[j]:
                right = below[j + 1] + 1
            elif below[j] > right:
                right = below[j]
            row[j] = right
        L[i] = row
    out, i, j = [], 0, 0
    while i < n and j < m:
        if old[i] == new[j]:
            out.append('= ' + old[i])
            i, j = i + 1, j + 1
        elif L[i + 1][j] >= L[i][j + 1]:
            out.append('- ' + old[i])
            i += 1
        else:
            out.append('+ ' + new[j])
            j += 1
    out += ['- ' + x for x in old[i:]] + ['+ ' + x for x in new[j:]]
    if out:
        print('\n'.join(out))

main()
''',
    '표 n × m 한 번: O(n × m). 최장 공통 부분열에 든 줄이 = 로 남는다\ngit diff 는 달라진 줄 수에 비례하는 마이어스 방법을 쓴다. 결과의 줄 수는 같아도 - 와 + 의 자리는 정하는 규칙에 따라 다를 수 있다',
    '4 4\nport=80\nuser=web\nlog=on\ntls=off\nport=8080\nuser=web\ntls=off\nretry=3\n',
    r'''
def gen(r, n, m, k):
    return f'{n} {m}\n' + ''.join(f'k{r.randrange(k)}\n' for _ in range(n + m))
def cases():
    r = random.Random(1)
    return ['0 0\n', '0 2\na\nb\n', '2 0\na\nb\n', '1 1\na\na\n', '2 2\na\nb\nb\na\n'] + [gen(r, *a) for a in ((5, 5, 3), (8, 7, 4), (9, 9, 2), (6, 10, 3), (10, 8, 5), (10, 10, 3))]
def big():
    r = random.Random(2); a = [f'k{r.randrange(60)}' for _ in range(1300)]; c = [x for x in a if r.random() < .6]
    for _ in range(500): c.insert(r.randrange(len(c)), f'k{r.randrange(60)}')
    return f'{len(a)} {len(c)}\n' + '\n'.join(a + c) + '\n'
''', r'''
import sys
sys.setrecursionlimit(10000)
d = sys.stdin.read().split()
if d:
    n, m = int(d[0]), int(d[1]); a, c = d[2:2 + n], d[2 + n:]
    def lcs(i, j):
        if i == n or j == m: return 0
        return 1 + lcs(i + 1, j + 1) if a[i] == c[j] else max(lcs(i + 1, j), lcs(i, j + 1))
    i = j = 0
    while i < n or j < m:
        if i < n and j < m and a[i] == c[j]: print('=', a[i]); i += 1; j += 1
        elif j == m or i < n and lcs(i + 1, j) >= lcs(i, j + 1): print('-', a[i]); i += 1
        else: print('+', c[j]); j += 1
''', why='user=web 과 tls=off 두 줄이 남습니다')

lab(b, chk, 'merge_parts', '이웃한 로그 조각을 가장 싸게 합치기',
    '시간순으로 놓인 로그 조각 n 개를 하나로 합칩니다. 한 번에 **이웃한 두 조각**만 합칠 수 있고, 합칠 때마다 합친 크기만큼 비용이 듭니다.\n\n'
    '입력 첫 줄은 `n`(1 이상), 둘째 줄은 조각 크기 n 개(1 이상)입니다. `cost 최소비용` 을 출력하고, 둘째 줄에 **마지막 합치기**에서 왼쪽 덩어리가 몇 조각인지 `last K` 로 출력하세요. 최소 비용을 내는 K 가 여럿이면 가장 작은 것, n = 1 이면 비용 0 과 `last 0` 입니다.'
    '\n\n입력 크기: n ≤ 230',
    '가장 작은 이웃부터 합치는 탐욕은 틀릴 수 있습니다. `C[i][j]` 를 i~j 를 하나로 만드는 최소 비용으로 두고, 마지막에 갈라진 자리를 모두 비교하세요. 짧은 구간부터 채워야 합니다. 파이썬에서는 왼쪽 값들의 줄과 오른쪽 값들의 줄을 `map` 으로 한꺼번에 더해 최솟값을 구하면 훨씬 빠릅니다(오른쪽 값은 열 방향이니 뒤집은 표를 따로 두세요).',
    r'''
import sys
from itertools import accumulate
from operator import add

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, a = data[0], data[1:]
    if n == 1:
        print('cost 0\nlast 0')
        return
    S = [0] + list(accumulate(a))
    # row[i][k]: i 에서 시작해 길이 k+1 인 구간 비용, col[j][k]: j 에서 끝나고 길이 k+1 인 구간 비용
    row, col = [[0] for _ in range(n)], [[0] for _ in range(n)]
    for size in range(2, n + 1):
        for i in range(n - size + 1):
            j = i + size - 1
            # 왼쪽 길이 1, 2, …, size-1 과 오른쪽 길이 size-1, …, 1 을 짝짓는다
            c = min(map(add, row[i], reversed(col[j]))) + S[j + 1] - S[i]
            if size < n:
                row[i].append(c)
                col[j].append(c)
    print('cost', c)
    split = [x + y + S[n] for x, y in zip(row[0], reversed(col[n - 1]))]
    print('last', split.index(c) + 1)

main()
''',
    '구간 n²/2 개 × 갈라지는 자리: O(n³). map 으로 한 줄씩 더해 안쪽 반복을 빠르게 했다\n이웃이 아니어도 합칠 수 있으면 가장 작은 둘을 계속 합치는 허프만 탐욕이 맞다. "이웃만" 이라는 조건 하나로 문제가 달라진다',
    '5\n4 1 1 4 2\n',
    r'''
def cases():
    r = random.Random(3)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([7]), f([3, 4]), f([1, 1, 1, 1]), f([5, 1, 5]), f([2, 2, 2])] + [f([r.randint(1, h) for _ in range(n)]) for n, h in ((5, 5), (6, 9), (7, 3), (8, 50), (9, 10), (9, 1000), (10, 4))]
def big():
    r = random.Random(4)
    return f'230\n{" ".join(str(r.randint(1, 10 ** 6)) for _ in range(230))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    a = d[1:]
    def go(i, j): return 0 if i == j else min(go(i, k) + go(k + 1, j) for k in range(i, j)) + sum(a[i:j + 1])
    c = go(0, len(a) - 1); print('cost', c)
    print('last', 0 if len(a) == 1 else next(k + 1 for k in range(len(a) - 1) if go(0, k) + go(k + 1, len(a) - 1) + sum(a) == c))
''', why='1+1=2, 4+2=6(왼쪽), 4+2=6(오른쪽), 마지막 12 로 모두 26 입니다. 마지막 합치기의 왼쪽은 세 조각입니다')

lab(b, chk, 'party_list', '상사와 부하를 함께 부르지 않는 명단',
    '사원 1~n번(1번이 대표)마다 점수가 있습니다. **바로 위 상사와 부하**가 둘 다 명단에 들 수는 없습니다. 점수 합이 가장 큰 명단을 구하세요.\n\n'
    '입력 첫 줄은 `n`, 둘째 줄은 점수 n 개(1 이상), 셋째 줄은 2번부터 n번까지의 바로 윗사람 번호입니다(n = 1 이면 없음). `score 합`, `people 인원수` 를 한 줄씩 출력하세요. 점수 합이 같으면 인원이 **적은** 명단으로 합니다. 조직의 깊이는 n 까지 될 수 있습니다.'
    '\n\n입력 크기: n ≤ 120,000',
    '사람마다 "자신을 부를 때" 와 "안 부를 때" 의 가장 좋은 (점수, 인원) 을 적습니다. 부르면 부하는 모두 안 부른 값, 안 부르면 부하마다 둘 중 나은 값입니다. 아래에서 위로 채워야 하니 위에서부터 훑은 순서를 거꾸로 도세요. 재귀는 깊은 조직에서 한도에 걸립니다. 점수가 같으면 인원이 적은 쪽을 고르는 비교는 `(점수, -인원)` 으로 한 번에 됩니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    score, boss = [0] + data[1:n + 1], [0, 0] + data[n + 1:]
    team = [[] for _ in range(n + 1)]
    for x in range(2, n + 1):
        team[boss[x]].append(x)
    order = [1]
    for x in order:                            # 위에서 아래로. 목록이 늘어나며 이어진다
        order.extend(team[x])
    # 0번은 대표의 가짜 상사. (점수, -인원) 을 두 수로 나눠 더한다
    in_s, in_p = score[:], [-1] * (n + 1)
    out_s, out_p = [0] * (n + 1), [0] * (n + 1)
    for x in reversed(order):
        b = boss[x]
        in_s[b] += out_s[x]
        in_p[b] += out_p[x]
        s, p = max((in_s[x], in_p[x]), (out_s[x], out_p[x]))
        out_s[b] += s
        out_p[b] += p
    print('score', out_s[0])
    print('people', -out_p[0])

main()
''',
    '사람마다 값 둘, 연결마다 한 번 더하기: O(n). 나무에서 이웃을 함께 못 고르는 최대 가중 독립 집합\n일반 그래프에서는 빠른 방법이 알려지지 않은 어려운 문제인데, 나무라서 아래 답만으로 위 답을 만들 수 있다',
    '6\n3 10 2 4 5 9\n1 1 2 2 3\n',
    r'''
def gen(r, n, near, hi):
    ids = list(range(2, n + 1)); r.shuffle(ids); ids = [1] + ids; p = [0] * (n + 1)
    for i in range(1, n): p[ids[i]] = ids[max(0, i - r.randint(1, near))]
    return f'{n}\n{" ".join(str(r.randint(1, hi)) for _ in range(n))}\n{" ".join(map(str, p[2:]))}\n'
def cases():
    r = random.Random(5)
    return ['1\n5\n\n', '2\n4 4\n1\n', '3\n4 2 2\n1 1\n', '3\n1 1 1\n1 2\n'] + [gen(r, *a) for a in ((5, 5, 3), (8, 3, 5), (12, 2, 9), (14, 14, 4), (15, 1, 9), (15, 4, 3), (13, 13, 100))]
def big(): return gen(random.Random(6), 120000, 2, 1000)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; s = [0] + d[1:n + 1]; p = [0, 0] + d[n + 1:]; best = (0, 0)
    for m in range(1 << n):
        t = {i + 1 for i in range(n) if m >> i & 1}
        if not any(p[x] in t for x in t): best = max(best, (sum(s[x] for x in t), -len(t)))
    print('score', best[0]); print('people', -best[1])
''', why='1번을 부르면 2·3번은 못 부르지만 4·5·6번은 부를 수 있어 3 + 4 + 5 + 9 = 21 입니다. 점수가 가장 큰 2번(10)을 고르면 2·6번의 19 에 그칩니다')

lab(b, chk, 'warehouse_tour', '모든 창고를 한 번씩 들르는 가장 짧은 길',
    '창고 n 곳(1 ≤ n ≤ 13)이 있습니다. 1번에서 출발해 모든 창고를 **한 번씩** 들르고 1번으로 돌아옵니다. `i` 줄 `j` 번째 수는 i 에서 j 로 가는 시간이고, 가는 시간과 오는 시간은 다를 수 있습니다.\n\n'
    '입력 첫 줄은 `n`, 다음 n 줄은 시간 n 개씩(1 이상, 대각선은 0)입니다. `time 합` 과, 들르는 번호를 1번부터(돌아온 1번은 빼고) 공백으로 이은 줄을 출력하세요. 합이 같으면 **번호를 차례로 비교해 작은 것이 앞서는** 길입니다. n = 1 이면 합은 0 입니다.'
    '\n\n입력 크기: n ≤ 13',
    '앞으로의 최소 시간은 "지금 어디 있고, 어디를 들렀는지" 에만 달려 있습니다. 들른 곳을 비트마스크로 적고 `D[마스크][지금]` = 남은 곳을 모두 들르고 1번으로 돌아가는 최소 시간을 큰 마스크부터 채우세요. 그러면 1번에서 앞으로 걸으며 최솟값을 내는 가장 작은 번호를 고르면 됩니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    t = [data[1 + i * n:1 + (i + 1) * n] for i in range(n)]
    full = (1 << n) - 1
    INF = float('inf')
    D = [None] * (full + 1)                       # D[마스크][지금 있는 곳]
    D[full] = [t[i][0] for i in range(n)]
    for mask in range(full - 2, 0, -2):           # 0번 비트(1번 창고)는 늘 켜져 있다
        todo = [(j, D[mask | 1 << j][j]) for j in range(n) if not mask >> j & 1]
        row = [INF] * n
        for i in range(n):
            if mask >> i & 1:
                ti = t[i]
                row[i] = min([ti[j] + d for j, d in todo])
        D[mask] = row
    path, mask, i = [1], 1, 0
    while mask != full:
        j = next(j for j in range(n) if not mask >> j & 1 and t[i][j] + D[mask | 1 << j][j] == D[mask][i])
        path.append(j + 1)
        mask |= 1 << j
        i = j
    print('time', D[1][0] if n > 1 else 0)
    print(*path)

main()
''',
    '상태 2^(n-1) × n, 상태마다 n 갈래: O(2^n × n²). 순서를 모두 해 보면 (n-1)! 가지\n거꾸로 채우면 앞에서부터 걸으며 사전순으로 가장 앞선 길을 고를 수 있다. 20곳을 넘으면 정확한 답 대신 근사 방법을 쓴다',
    '4\n0 5 2 9\n5 0 4 1\n2 7 0 6\n3 1 6 0\n',
    r'''
def gen(r, n, hi):
    return f'{n}\n' + ''.join(' '.join(str(0 if i == j else r.randint(1, hi)) for j in range(n)) + '\n' for i in range(n))
def cases():
    r = random.Random(7)
    return ['1\n0\n', '2\n0 3\n4 0\n', '3\n0 1 1\n1 0 1\n1 1 0\n'] + [gen(r, *a) for a in ((3, 9), (4, 5), (5, 3), (6, 9), (7, 2), (7, 100), (8, 4), (8, 1000))]
def big(): return gen(random.Random(8), 13, 1000)
''', r'''
import sys
from itertools import permutations
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; t = lambda a, c: d[1 + a * n + c]; best = None
    for p in permutations(range(1, n)):
        q = (0,) + p; c = (sum(t(a, x) for a, x in zip(q, q[1:] + (0,))), q)
        if best is None or c < best: best = c
    print('time', best[0]); print(*[x + 1 for x in best[1]])
''', why='1 → 3 → 2 → 4 → 1 이 2 + 7 + 1 + 3 = 13 입니다')

lab(b, chk, 'clean_ids', '쓸 수 있는 번호는 몇 개일까',
    '번호 정책은 이렇습니다. 숫자 **4 가 들어간 번호는 쓰지 않고**, 각 자리 숫자의 합이 **M 의 배수**인 번호만 씁니다. 질문 `a b M` 마다 a 이상 b 이하에서 쓸 수 있는 번호의 수를 출력하세요. (0 ≤ a ≤ b ≤ 10¹⁸, 1 ≤ M ≤ 50, 번호 0 의 자릿수 합은 0)\n\n입력 첫 줄은 질문 수 `q`, 다음 q 줄은 질문입니다.'
    '\n\n입력 크기: q ≤ 8,000',
    '하나씩 세면 10¹⁸ 개입니다. `f(x)` 를 0 부터 x 까지의 답으로 두면 질문의 답은 `f(b) − f(a − 1)` 입니다(f(−1) = 0). f 는 앞자리부터 정하며 세는데, "x 보다 이미 작아진 뒤" 는 남은 자릿수와 지금까지 합의 나머지에만 달려 있으니 `(M, 남은 자릿수, 나머지)` 로 미리 적어 두세요. 앞에 0 이 붙은 번호로 봐도 합과 4 의 유무가 같아 따로 다룰 필요가 없습니다.',
    r'''
import sys

free = {}                                     # M -> 표 T[남은 자릿수][나머지]

def table(M):
    if M not in free:
        T = [[1] + [0] * (M - 1)]             # 자리가 안 남았으면 나머지 0 만 하나
        for _ in range(19):
            last = T[-1]
            T.append([sum(last[(r + d) % M] for d in range(10) if d != 4) for r in range(M)])
        free[M] = T
    return free[M]

def upto(x, M):                               # 0 이상 x 이하에서 쓸 수 있는 번호 수
    if x < 0:
        return 0
    T, s, r, count = table(M), str(x), 0, 0
    for i, ch in enumerate(s):
        left, top = T[len(s) - i - 1], int(ch)
        for d in range(top):                  # 여기서 x 보다 작아지면 뒤는 자유
            if d != 4:
                count += left[(r + d) % M]
        if top == 4:                          # x 와 똑같이 가는 길은 여기서 끝
            return count
        r = (r + top) % M
    return count + (r == 0)                   # x 자신

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    for k in range(1, len(data), 3):
        a, b, M = data[k:k + 3]
        print(upto(b, M) - upto(a - 1, M))

main()
''',
    '자릿수 19 × 나머지 M × 숫자 10 의 표를 M 마다 한 번 만들고, 질문은 자릿수 × 10 번이면 끝난다\n표의 나머지는 "지금까지 합의 나머지가 r 일 때, 남은 자리로 배수를 만드는 방법 수" 다. 자유로운 상태를 한꺼번에 세는 것이 핵심',
    '4\n1 20 3\n40 49 1\n0 0 7\n1 100000 9\n',
    r'''
def gen(r, q, hi, mm):
    rows = []
    for _ in range(q):
        a, c = sorted((r.randint(0, hi), r.randint(0, hi))); rows.append(f'{a} {c} {r.randint(1, mm)}\n')
    return f'{q}\n' + ''.join(rows)
def cases():
    r = random.Random(9)
    return ['1\n4 4 1\n', '3\n0 9 1\n3 5 1\n444 444 2\n', '2\n13 13 4\n14 14 5\n', gen(r, 30, 99, 9), gen(r, 40, 3000, 12), gen(r, 20, 40000, 50)]
def big(): return gen(random.Random(10), 8000, 10 ** 18, 50)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    for k in range(1, len(d), 3):
        a, c, M = d[k:k + 3]
        print(sum(1 for x in range(a, c + 1) if '4' not in str(x) and sum(map(int, str(x))) % M == 0))
''', why='1~20 에서는 3, 6, 9, 12, 15, 18 입니다. 40~49 는 모두 4 가 들어 있습니다')

if __name__ == '__main__':
    preview(b)
