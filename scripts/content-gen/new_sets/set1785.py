import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1785: 알고리즘 단원 205(완전 탐색과 백트래킹) 대표 유형. 1340 뒤, 1755 앞.
b = SetBuilder(1785, '백트래킹 대표 유형: 이름 조합 만들기, IP 주소 되살리기, 표에서 낱말 잇기, 똑같은 무게로 나누기',
               '고르고, 들어가고, 되돌리는 틀 하나로 풀리는 네 가지입니다. 자리마다 하나씩 골라 이름을 만들고, 점이 빠진 IP 주소를 되살리고, 글자 표에서 길을 따라 낱말을 찾고, 작업을 똑같은 양으로 나눌 수 있는지 봅니다.',
               'linux', '알고리즘', 205, 205, '🧭',
               [{"title": "Wikipedia: Backtracking", "url": "https://en.wikipedia.org/wiki/Backtracking"}], 1785)
b.use_case = '가능한 경우를 빠짐없이 만들면서도, 안 될 길은 일찍 접어 쓸 만한 시간 안에 끝나는 코드를 쓸 수 있어요.'

b.choice('되돌리기를 빼먹으면',
         '표에서 길을 찾으며 밟은 칸을 `seen` 에 넣습니다. 막다른 길에서 돌아 나올 때 `seen` 에서 **빼지 않으면** 어떤 일이 생기나요?',
         '다른 길로 다시 그 칸에 왔을 때를 생각해 보세요.',
         ['있는 길을 없다고 답할 수 있다', '없는 길을 있다고 답할 수 있다', '같은 칸을 끝없이 돌 수 있다', '답은 맞지만 시간이 더 걸린다'], 0,
         '첫 번째 시도에서 밟은 칸이 막힌 채로 남아, 그 칸을 지나야 하는 다른 길을 놓칩니다. 막힌 칸이 늘기만 하니 끝없이 돌지는 않습니다. "닿을 수 있는가" 만 묻는 너비 우선 탐색에서는 되돌리지 않아도 되지만, **길 하나의 모양**을 묻는 문제에서는 되돌려야 합니다.')
b.choice('큰 것부터 놓아 보기',
         '작업들을 서버 4대에 똑같은 양으로 나눌 수 있는지 백트래킹으로 찾습니다. 작업을 **큰 것부터** 놓으면 대개 훨씬 빠릅니다. 까닭은 무엇인가요?',
         '안 될 경우를 일찍 알아챌수록 그 아래의 가지를 통째로 버립니다.',
         ['안 되는 배치가 앞에서 드러난다', '작은 작업은 세지 않아도 된다', '정렬하면 답이 늘 하나뿐이다', '재귀가 들어가는 깊이가 줄어든다'], 0,
         '큰 작업은 들어갈 곳이 적어 금방 막힙니다. 트리의 위쪽에서 막히면 아래의 수많은 가지를 보지 않아도 됩니다. 작은 것부터 놓으면 거의 다 놓고 나서야 큰 작업이 안 들어간다는 것을 압니다. 깊이는 작업 수와 같아 순서를 바꿔도 그대로입니다.')
b.fill('고르고 되돌리기',
       '자리마다 후보 하나씩 골라 `path` 에 쌓습니다. 백트래킹의 틀을 완성하세요.',
       '한 후보를 다 해 보고 나면 path 는 고르기 전과 같아야 합니다.',
       'def go(i):\n    if i == len(slots):\n        answer.append("".join(path))\n        return\n    for c in slots[i]:\n        path.append(c)\n        {0}\n        {1}',
       ['go(i + 1)', 'path.pop()', 'go(i)', 'path.clear()', 'return'], [0, 1],
       '고르고(`append`), 들어가고(`go`), 되돌립니다(`pop`). `path.clear()` 를 쓰면 앞 자리에서 고른 것까지 사라집니다. 문자열을 `go(i + 1, text + c)` 처럼 새로 만들어 넘기면 되돌리기가 필요 없지만, 큰 자료를 매번 복사하면 느려집니다.')

jfn(b, 'host_names', '규칙에 맞는 이름 모두 만들기', 'slots',
    r'''
서버 이름은 자리마다 정해진 글자 중 하나를 골라 만듭니다. 자리 i 에 올 수 있는 글자들이 `slots[i]` 에 문자열로 있습니다.

만들 수 있는 이름을 모두 담아 반환하세요. **앞 자리의 글자가 `slots` 에 적힌 순서**를 먼저 따르고, 같으면 다음 자리를 따릅니다. 자리가 하나도 없으면 빈 리스트입니다.
''', r'''
0 ≤ `slots` 의 길이 ≤ 8
1 ≤ 자리마다 글자 수 ≤ 4 (서로 다름)
''',
    [(['ab', 'x', '12'],),
     ([],)],
    ['첫 자리 a 로 `ax1`, `ax2` 를 만들고, b 로 `bx1`, `bx2` 를 만듭니다.',
     '자리가 없어 만들 이름이 없으니 빈 리스트입니다.'],
    '`go(i, text)` 를 "앞 i 자리를 text 로 정했을 때 나머지를 채우는 함수" 로 만드세요. 모든 자리를 정했으면 담고, 아니면 자리 i 의 글자마다 한 번씩 들어갑니다. 자리가 없는 경우는 따로 확인하세요.',
    r'''
def solution(slots):
    if not slots:
        return []
    answer = []

    def go(i, text):
        if i == len(slots):
            answer.append(text)
            return
        for c in slots[i]:
            go(i + 1, text + c)

    go(0, '')
    return answer
''', r'''
만들 이름의 수가 곧 시간이다. 네 글자씩 8자리면 65,536개
itertools.product(*slots) 가 같은 일을 한다. 자리마다 조건이 붙으면 직접 쓴 쪽이 고치기 쉽다
''',
    r'''
def args(r): return [(['z'],), (['ba'],), (['ab', 'ab', 'ab'],)] + [([''.join(r.sample('abcdxyz123', r.randint(1, 4))) for _ in range(n)],) for n in (3, 5, 7)]
''', r'''
def slow(slots):
    out = ['']
    for s in slots: out = [x + c for x in out for c in s]
    return out if slots else []
''')

b.choice('일찍 접으면 얼마나 아낄까',
         '여덟 자리 이름을 자리마다 네 글자 중에서 고릅니다. 앞의 **두 글자**만 보고 "이 시작은 안 된다" 를 하나 알아냈습니다. 그 자리에서 접으면 만들지 않아도 되는 이름은 몇 개일까요?',
         '앞 두 글자가 정해졌을 때 남은 여섯 자리를 채우는 방법의 수입니다.',
         ['4,096개', '1개', '24개', '64개'], 0,
         '4 를 여섯 번 곱한 4,096개를 통째로 건너뜁니다. 여섯 번째 글자에서 알아챘다면 16개뿐입니다. 전체 65,536개를 다 만든 뒤에 거르면 하나도 아끼지 못합니다. 백트래킹의 빠르기는 컴퓨터가 아니라 **얼마나 위에서 접느냐**가 정합니다. 그래서 조건은 가능한 한 먼저 확인하고, 까다로운 것부터 정합니다.')

jfn(b, 'ip_restore', '점이 빠진 IP 주소 되살리기', 'digits',
    r'''
로그에서 점이 모두 빠져 IPv4 주소가 숫자만 남았습니다. 숫자 글자열 `digits` 에 점 세 개를 넣어 만들 수 있는 **올바른 주소**를 모두 찾으세요.

네 칸은 각각 0 ~ 255 이고, `0` 이 아닌 수는 `0` 으로 시작할 수 없습니다(`01`, `00` 은 안 됩니다). 숫자는 모두 써야 하고 순서를 바꿀 수 없습니다.

글자 순서(`sorted`)로 정렬해 담아 반환하세요.
''', r'''
1 ≤ `digits` 의 길이 ≤ 20
''',
    [('25525511135',),
     ('0000',),
     ('111',)],
    ['뒤의 11135 를 두 칸으로 나누는 방법이 `11.135` 와 `111.35` 둘입니다. 1.1135 나 1113.5 는 255 를 넘습니다.',
     '한 자리씩 `0.0.0.0` 하나뿐입니다. `00` 은 쓸 수 없습니다.',
     '네 칸을 채우기에 숫자가 모자라 빈 리스트입니다.'],
    '칸 하나는 한 자리, 두 자리, 세 자리 중 하나입니다. `go(at, parts)` 로 at 번째 숫자부터 나머지 칸을 채워 보세요. 칸이 네 개인데 숫자가 남았거나, 숫자가 떨어졌는데 칸이 모자라면 그 길은 버립니다.',
    r'''
def solution(digits):
    answer = []

    def go(at, parts):
        if len(parts) == 4:
            if at == len(digits):
                answer.append('.'.join(parts))
            return
        for size in (1, 2, 3):
            part = digits[at:at + size]
            if len(part) < size or int(part) > 255:
                break                    # 더 길게 잘라도 안 된다
            parts.append(part)
            go(at + size, parts)
            parts.pop()
            if part == '0':              # 0 으로 시작하는 칸은 0 하나뿐
                break

    go(0, [])
    return sorted(answer)
''', r'''
칸마다 세 가지라 많아야 3^4 = 81 갈래다. 길이가 12 를 넘으면 답이 없다
''',
    r'''
def args(r): return [(x,) for x in ('1', '1111', '0', '101023', '010010', '255255255255', '256256256256', '1921681001', '2552552552551', '00000', '172016254001', '9' * 20)] + [(''.join(r.choice('0125') for _ in range(n)),) for n in (6, 8, 9, 10)]
''', r'''
def slow(d):
    ok = lambda x: x != '' and len(x) < 4 and str(int(x)) == x and int(x) < 256
    n = len(d); out = []
    for i in range(1, n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                p = [d[:i], d[i:j], d[j:k], d[k:]]
                if all(map(ok, p)): out.append('.'.join(p))
    return sorted(out)
''')

jfn(b, 'trace_word', '글자 표에서 낱말 잇기', 'board, word',
    r'''
글자 표 `board` 가 있습니다. 칸 하나에서 시작해 **위, 아래, 왼쪽, 오른쪽**의 이웃 칸으로 옮겨 가며 글자를 이어 `word` 를 만들 수 있으면 `True`, 없으면 `False` 를 반환하세요.

같은 칸은 한 번만 쓸 수 있습니다.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 6
1 ≤ `word` 의 길이 ≤ 15
''',
    [(['abce', 'sfcs', 'adee'], 'abcced'),
     (['abce', 'sfcs', 'adee'], 'abcb')],
    ['첫 줄의 a → b → c 에서 아래 c, 그 아래 e, 왼쪽 d 로 이어져 `True` 입니다.',
     'c 까지 온 뒤 다시 b 로 가야 하는데 b 는 이미 써서 `False` 입니다.'],
    '`go(r, c, i)` 를 "(r, c) 칸에서 word 의 i 번째 글자부터 이을 수 있나" 로 만드세요. 칸이 표 밖이거나, 이미 썼거나, 글자가 다르면 곧바로 `False` 입니다. 네 방향을 보기 전에 `used` 에 넣고, 모두 안 되면 **빼고** 돌아 나옵니다.',
    r'''
def solution(board, word):
    rows, cols = len(board), len(board[0])
    used = set()

    def go(r, c, i):
        if not (0 <= r < rows and 0 <= c < cols) or (r, c) in used or board[r][c] != word[i]:
            return False
        if i == len(word) - 1:
            return True
        used.add((r, c))
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if go(r + dr, c + dc, i + 1):
                return True
        used.remove((r, c))              # 이 칸으로는 안 됐다. 다른 길이 쓸 수 있게 되돌린다
        return False

    return any(go(r, c, 0) for r in range(rows) for c in range(cols))
''', r'''
칸마다 많아야 세 방향씩이라 O(칸 수 x 3^글자 수) 이지만, 글자가 다르면 바로 접혀 실제로는 훨씬 적다
표에 있는 글자 수가 낱말에 모자라는지 먼저 세면 더 빨리 끝난다
''',
    r'''
def args(r):
    out = [(['a'], 'a'), (['a'], 'aa'), (['ab', 'cd'], 'acdb'), (['aab', 'aba', 'baa'], 'abaabaab'), (['cab', 'aaa', 'aab'], 'baaaaaac')]
    for n, m, k, abc in ((3, 3, 5, 'ab'), (3, 4, 7, 'ab'), (4, 4, 6, 'abc'), (4, 3, 9, 'ab'), (5, 5, 8, 'abcd'), (6, 6, 7, 'abcd')):
        for _ in range(2): out.append(([''.join(r.choice(abc) for _ in range(m)) for _ in range(n)], ''.join(r.choice(abc) for _ in range(k))))
    return out
''', r'''
def slow(b, w):
    now = {((r, c),) for r in range(len(b)) for c in range(len(b[0])) if b[r][c] == w[0]}
    for ch in w[1:]:
        now = {p + ((r, c),) for p in now for r, c in ((p[-1][0] + 1, p[-1][1]), (p[-1][0] - 1, p[-1][1]), (p[-1][0], p[-1][1] + 1), (p[-1][0], p[-1][1] - 1)) if 0 <= r < len(b) and 0 <= c < len(b[0]) and b[r][c] == ch and (r, c) not in p}
    return bool(now)
''')

b.choice('이름만 다른 같은 답',
         '서버 4대가 **똑같은 사양**입니다. 작업을 나눠 담는 모든 방법을 백트래킹으로 찾는데, 서버마다 담긴 작업이 서로 다른 답 하나를 찾았습니다. 서버 번호만 바꾼 "사실은 같은 답" 까지 치면 이 답을 몇 번이나 만나게 될까요?',
         '묶음 네 개를 서버 네 대에 붙이는 방법의 수입니다.',
         ['24번', '4번', '16번', '1번'], 0,
         '네 묶음을 네 서버에 붙이는 방법은 4 × 3 × 2 × 1 = 24가지입니다. 서버가 10대면 약 360만 번이나 같은 답을 다시 봅니다. 그래서 "남은 자리가 똑같은 서버에는 한 번만 넣어 본다" 는 한 줄이 엄청난 차이를 만듭니다. 구별할 필요가 없는 것을 구별하고 있지 않은지 살피세요. **대칭 없애기**라고 부릅니다.')

jfn(b, 'even_split', '똑같은 양으로 나눌 수 있나', 'sizes, k',
    r'''
디스크로 옮길 묶음의 크기가 `sizes` 에 있습니다. 묶음을 쪼개지 않고 디스크 `k` 개에 나눠 담아 **모든 디스크의 합이 똑같게** 할 수 있으면 `True`, 없으면 `False` 를 반환하세요. 묶음은 모두 담아야 합니다.
''', r'''
1 ≤ `k` ≤ `sizes` 의 길이 ≤ 16
1 ≤ 크기 ≤ 10,000
''',
    [([4, 3, 2, 3, 5, 2, 1], 4),
     ([1, 2, 3, 4], 3)],
    ['합 20 을 넷으로 나누면 5 씩입니다. 5, 4 + 1, 3 + 2, 3 + 2 로 나눌 수 있어 `True` 입니다.',
     '합 10 은 3 으로 나누어떨어지지 않아 `False` 입니다.'],
    '합이 k 로 나누어떨어지지 않으면 바로 끝입니다. 나누어떨어지면 묶음을 **큰 것부터** 하나씩, 들어갈 수 있는 디스크마다 넣어 봅니다. 남은 자리가 **똑같은 디스크**에는 하나에만 넣어 보면 됩니다. 이름만 다를 뿐 결과가 같기 때문입니다.',
    r'''
def solution(sizes, k):
    if sum(sizes) % k:
        return False
    sizes = sorted(sizes, reverse=True)
    room = [sum(sizes) // k] * k         # 디스크마다 남은 자리

    def go(i):
        if i == len(sizes):
            return True
        tried = set()
        for d in range(k):
            if room[d] >= sizes[i] and room[d] not in tried:
                tried.add(room[d])       # 남은 자리가 같은 디스크는 한 번만
                room[d] -= sizes[i]
                if go(i + 1):
                    return True
                room[d] += sizes[i]
        return False

    return go(0)
''', r'''
가장 나쁘면 k^n 이지만, 큰 것부터 놓고 같은 디스크를 건너뛰면 16개는 금방 끝난다
합이 똑같은 k 묶음으로 나누는 빠른 방법은 알려져 있지 않다(NP-완전)
''',
    r'''
def args(r):
    out = [([5], 1), ([1, 1], 2), ([1, 3], 2), ([2, 2, 2, 2, 3, 4, 5], 4), ([10, 10, 10, 7, 7, 7, 7, 7, 7, 6, 6, 6], 3)]
    for n, k, t in ((9, 3, 30), (11, 4, 40), (14, 4, 60), (15, 5, 90)):
        a = []
        for i in range(k):
            cut = sorted(r.sample(range(1, t), n // k - 1)); a += [y - x for x, y in zip([0] + cut, cut + [t])]
        r.shuffle(a); out.append((a, k))
        a = a[:]; a[0] += 1; a[1] = max(1, a[1] - 1); out.append((a, k))
    return out + [([10] * 7 + [9] * 8 + [2], 4)]
''', r'''
def slow(a, k):
    t, m = divmod(sum(a), k)
    if m: return False
    s = {0: 0}                          # 담은 묶음의 비트 -> 지금 디스크에 담긴 양
    for _ in a:
        n = {}
        for u, v in s.items():
            for i, x in enumerate(a):
                if not u >> i & 1 and v + x <= t: n[u | 1 << i] = (v + x) % t
        s = n
    return bool(s)
''')

if __name__ == '__main__':
    preview(b)
