import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1763: 알고리즘 단원 213(문자열 검색) 코드 편집기 실습 4개. 이론은 1329.
b = SetBuilder(1763, '문자열 검색 풀기: 이어진 코드 찾기, 가장 긴 회문, 되풀이된 구간, 키워드 한꺼번에 세기',
               '파이썬 solution 함수를 써서 긴 글을 한 번만 훑는 검색 네 가지를 만듭니다. KMP 로 숫자 코드열을 겹친 것까지 찾고, 매내처로 가장 긴 회문을, 구르는 해시와 이진 탐색으로 가장 길게 되풀이된 구간을, 아호-코라식으로 키워드 여러 개를 한꺼번에 찾습니다.',
               'linux', '알고리즘', 213, 213, '🔎',
               [{"title": "Wikipedia: Longest palindromic substring", "url": "https://en.wikipedia.org/wiki/Longest_palindromic_substring"},
                {"title": "Wikipedia: Rolling hash", "url": "https://en.wikipedia.org/wiki/Rolling_hash"},
                {"title": "Wikipedia: Aho–Corasick algorithm", "url": "https://en.wikipedia.org/wiki/Aho%E2%80%93Corasick_algorithm"}], 1763)
b.use_case = '로그에서 패턴 여러 개를 한 번에 찾거나 되풀이된 구간을 찾아내는 일을, 글이 길어도 느려지지 않게 만들 수 있어요.'
b.advanced = True

fn(b, 'token_search', '이벤트 코드열에서 같은 흐름 찾기', 'codes, flow',
    r'''
이벤트 코드가 시간순으로 `codes` 에 있습니다. 장애 때 나온 코드 흐름 `flow` 와 **똑같이 이어진 곳이 몇 군데**인지 반환하세요. 찾은 곳끼리 겹쳐도 따로 셉니다.
''', r'''
1 ≤ `flow` 의 길이 ≤ `codes` 의 길이 ≤ 300,000
''',
    [([7, 7, 7, 2, 7, 7, 7, 7, 2, 7], [7, 7, 2]),
     ([1, 1, 1], [1, 1])],
    ['2번째와 7번째에서 시작하는 7, 7, 2 로 **2** 군데입니다.',
     '1번째와 2번째에서 시작합니다. 가운데 1 이 겹쳐도 따로 세어 **2** 군데입니다.'],
    '먼저 흐름 자신에 대해 "여기까지에서 앞부분이면서 뒷부분인 가장 긴 길이" 표를 만드세요. 전체 코드를 읽다가 어긋나면 처음으로 돌아가지 말고 표가 알려 주는 길이로 줄여 이어 갑니다. 다 맞은 뒤에도 표만큼 줄여서 계속해야 겹친 것을 찾습니다.',
    r'''
def solution(codes, flow):
    m = len(flow)
    fail = [0] * m                             # flow[:i+1] 의 앞부분 = 뒷부분인 가장 긴 길이
    k = 0
    for i in range(1, m):
        while k and flow[i] != flow[k]:
            k = fail[k - 1]
        if flow[i] == flow[k]:
            k += 1
        fail[i] = k
    count = k = 0
    for code in codes:
        while k and code != flow[k]:           # 처음으로 돌아가지 않고 표만큼 줄인다
            k = fail[k - 1]
        if code == flow[k]:
            k += 1
        if k == m:
            count += 1
            k = fail[k - 1]
    return count
''', r'''
KMP. 읽는 위치 i 는 뒤로 가지 않고 k 는 늘어난 만큼만 줄어서 O(n + m)
자리마다 처음부터 견주면 같은 코드가 길게 이어질 때 O(n × m)
''',
    gen=r'''
def cases():
    r = random.Random(1); o = ['1 1\n5\n5\n', '2 2\n12 3\n1 23\n', '5 2\n1 1 1 1 1\n1 1\n', '6 4\n1 2 1 2 1 2\n1 2 1 2\n']
    for n, m, hi in ((40, 3, 2), (300, 7, 2), (900, 12, 2), (900, 2, 30)):
        t = [r.randint(1, hi) for _ in range(n)]; s = r.randint(0, n - m); p = t[s:s + m]
        for _ in range(3): j = r.randint(0, n - m); t[j:j + m] = p
        o.append(f'{n} {m}\n{" ".join(map(str, t))}\n{" ".join(map(str, p))}\n')
    return o + ['3 2\n1 2 3\n3 1\n']
def big():
    r = random.Random(2); t = [11] * 300000
    for _ in range(6): t[r.randrange(300000)] = 5
    p = [11] * 40000 + [5]
    return f'300000 40001\n{" ".join(map(str, t))}\n{" ".join(map(str, p))}\n'
''',
    read='(lambda n: (I(t[2:2 + n]), I(t[2 + n:])))(int(t[0]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n, m = d[:2]; t, p = d[2:n + 2], d[n + 2:]; f = []
            for i in range(n - m + 1):
                for j in range(m):
                    if t[i + j] != p[j]: break
                else: f.append(i + 1)
            print('count', len(f))
            if f: print('first', f[0]); print('last', f[-1])
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'mirror', '앞뒤로 읽어도 같은 가장 긴 구간', 'text',
    r'''
영어 소문자로 된 `text` 에서, 앞으로 읽어도 뒤로 읽어도 같은 **이어진 구간** 중 가장 긴 것을 반환하세요. 여러 개면 가장 앞에서 시작하는 것입니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 200,000
''',
    [('xabaabay',),
     ('abc',)],
    ['**abaaba** 가 6글자로 가장 깁니다. 그 안의 baab 도 앞뒤가 같지만 더 짧습니다.',
     '두 글자 이상으로는 없으니 한 글자 중 맨 앞의 **a** 입니다.'],
    '자리마다 가운데로 놓고 양쪽으로 넓히면 같은 글자가 이어질 때 느립니다. 지금까지 찾은 회문 중 **가장 오른쪽까지 간 것** 안에 있다면, 그 가운데를 기준으로 거울처럼 맞은편 자리의 답을 가져와 그만큼은 견주지 않고 시작할 수 있습니다. 글자 사이에 `#` 을 넣으면 홀수·짝수 길이를 한 번에 다룹니다.',
    r'''
def solution(text):
    s = '^#' + '#'.join(text) + '#$'           # 양 끝은 서로 달라 넘어가지 않는다
    reach = [0] * len(s)                       # i 를 가운데로 한쪽에 뻗은 칸 수 = 원래 글에서의 길이
    center = right = 0
    for i in range(1, len(s) - 1):
        r = min(right - i, reach[2 * center - i]) if i < right else 0   # 거울처럼 맞은편 답 가져오기
        while s[i - r - 1] == s[i + r + 1]:
            r += 1
        reach[i] = r
        if i + r > right:
            center, right = i, i + r
    size = max(reach)
    start = (reach.index(size) - size) // 2
    return text[start:start + size]
''', r'''
매내처 알고리즘. while 이 한 번 돌 때마다 right 가 오른쪽으로 가므로 모두 합쳐 O(n)
같은 글자만 이어진 글에서 가운데마다 넓히면 O(n²)
''',
    gen=r'''
def cases():
    r = random.Random(3); o = ['a\n', 'ab\n', 'aa\n', 'aaaaaaa\n', 'abcddcbz\n', 'abacdcaba\n', 'abcba' * 5 + '\n']
    for n, al in ((30, 'ab'), (300, 'ab'), (900, 'aaab'), (900, 'abc')): o.append(''.join(r.choice(al) for _ in range(n)) + '\n')
    h = ''.join(r.choice('abc') for _ in range(200)); o.append('bca' + h + h[::-1] + 'ab\n')
    return o
def big():
    r = random.Random(4); t = ['a'] * 200000
    for _ in range(4): t[r.randrange(200000)] = 'b'
    return ''.join(t) + '\n'
''',
    read='(s.strip(),)', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        s = sys.stdin.read().strip()
        if s:
            b = (0, 0)
            for c in range(2 * len(s)):
                l, r = c // 2, (c + 1) // 2
                while l >= 0 and r < len(s) and s[l] == s[r]: l -= 1; r += 1
                if (r - l - 1, -(l + 2)) > b or b == (0, 0): b = (r - l - 1, -(l + 2))
            print(b[0], -b[1])
    return out.getvalue()
_s = solve
def solve(x):
    n, a = map(int, _s(x).split())
    return x.strip()[a - 1:a - 1 + n]
''')

fn(b, 'longest_repeat', '가장 길게 되풀이된 구간', 'text',
    r'''
영어 소문자로 된 `text` 에서 **두 곳 이상에 똑같이 나오는 이어진 구간** 중 가장 긴 것을 반환하세요. 두 곳이 일부 겹쳐도 됩니다.

길이가 같은 것이 여러 개면 가장 앞에서 시작하는 구간이고, 없으면 빈 문자열입니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 66,000
''',
    [('errokerrorokerr',),
     ('banana',)],
    ['**rokerr** 가 3번째와 10번째 글자에서 시작합니다. erro 도 두 번 나오지만 더 짧습니다.',
     '**ana** 가 2번째와 4번째 글자에서 시작합니다. 가운데 a 가 겹쳐도 됩니다.'],
    '길이 L 로 되풀이가 있으면 그보다 짧은 길이로도 있습니다. 그래서 **길이를 이진 탐색**할 수 있습니다. 길이를 하나 정했을 때는 모든 구간의 구르는 해시를 한 칸씩 밀며 구해 "본 적 있는 해시인가" 를 봅니다. 나머지를 내는 수는 2^61 - 1 처럼 크게 잡으세요.',
    r'''
MOD = (1 << 61) - 1
BASE = 911382323

def solution(text):
    codes = text.encode()
    n = len(codes)

    def search(size):                          # 두 번 나온 길이 size 구간의 가장 앞선 위치, 없으면 -1
        top = pow(BASE, size, MOD)
        h = 0
        for c in codes[:size]:
            h = (h * BASE + c) % MOD
        first, best = {h: 0}, -1
        for i in range(size, n):               # 한 칸씩 밀며 해시 고치기
            h = (h * BASE + codes[i] - codes[i - size] * top) % MOD
            at = first.setdefault(h, i - size + 1)
            if at != i - size + 1 and (best < 0 or at < best):
                best = at
        return best

    low, high, start = 0, n - 1, 0             # low 는 되는 길이
    while low < high:
        mid = (low + high + 1) // 2
        at = search(mid)
        if at >= 0:
            low, start = mid, at
        else:
            high = mid - 1
    return text[start:start + low]
''', r'''
길이 하나를 O(n) 에 확인하고 길이는 log n 번만 고른다. O(n log n)
해시가 우연히 같을 확률은 아주 작지만 0 은 아니다. 확실해야 하면 접미사 배열에서 이웃한 접미사의 겹침을 본다
''',
    gen=r'''
def cases():
    r = random.Random(5); o = ['a\n', 'ab\n', 'aa\n', 'aaaaa\n', 'abcabd\n', 'abcxbcyab\n', 'abab\n']
    for n, al in ((20, 'abc'), (60, 'ab'), (150, 'ab'), (200, 'abcdefgh')): o.append(''.join(r.choice(al) for _ in range(n)) + '\n')
    h = ''.join(r.choice('abc') for _ in range(50)); o.append(h + 'zz' + h + 'y\n')
    return o
def big():
    r = random.Random(6); a = ''.join(r.choice('ab') for _ in range(50000))
    return a[:35000] + a[20000:35000] + 'c' + a[35000:] + '\n'
''',
    read='(s.strip(),)', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        s = sys.stdin.read().strip()
        if s:
            n = len(s)
            for L in range(n - 1, 0, -1):
                f = [(i, j) for i in range(n - L) for j in [s.find(s[i:i + L], i + 1)] if j > 0]
                if f: print(L, f[0][0] + 1, f[0][1] + 1); break
            else: print('none')
    return out.getvalue()
_s = solve
def solve(x):
    y = _s(x).split()
    return '' if y == ['none'] else x.strip()[int(y[1]) - 1:int(y[1]) - 1 + int(y[0])]
''')

fn(b, 'keyword_scan', '키워드 수백 개를 한 번에 세기', 'keywords, text',
    r'''
로그 글 `text` 에서 `keywords` 의 키워드들이 **모두 합쳐 몇 번** 나오는지 반환하세요. 겹쳐 나온 것도, 다른 키워드 안에 들어 있는 것도 모두 셉니다.
''', r'''
1 ≤ `keywords` 의 길이 ≤ 500 (서로 다름), 글자를 모두 더해 ≤ 100,000
1 ≤ `text` 의 길이 ≤ 800,000
모두 영어 소문자
''',
    [(['err', 'error', 'ro'], 'xerrorerr'),
     (['aa'], 'aaaa')],
    ['- err: 2번 (xerrorerr 의 앞과 뒤)\n- error: 1번\n- ro: 1번\n\n모두 **4** 번입니다.',
     '겹친 것도 세어 1, 2, 3번째 글자에서 시작하는 **3** 번입니다.'],
    '키워드마다 글을 다시 훑지 않으려면 모두 한 트라이에 넣고, 마디마다 "글자가 안 맞을 때 옮겨 갈 마디"(지금까지 읽은 것의 뒷부분 가운데 트라이에 있는 가장 긴 것)를 너비 우선으로 구합니다. 이때 옮겨 갈 마디에서 끝나는 키워드 수를 **미리 더해** 두면, 글을 읽을 때는 머문 마디의 수만 더하면 됩니다.',
    r'''
def solution(keywords, text):
    child, hits = [{}], [0]                   # hits: 이 마디에서 끝나는 키워드 수
    for word in keywords:
        node = 0
        for ch in word:
            nxt = child[node].get(ch)
            if nxt is None:
                nxt = child[node][ch] = len(child)
                child.append({})
                hits.append(0)
            node = nxt
        hits[node] += 1

    fail = [0] * len(child)                   # 글자가 안 맞을 때 옮겨 갈 마디
    order = list(child[0].values())           # 얕은 마디부터
    for node in order:
        hits[node] += hits[fail[node]]        # 뒷부분으로 끝나는 키워드도 함께 센다
        for ch, nxt in child[node].items():
            f = fail[node]
            while f and ch not in child[f]:
                f = fail[f]
            fail[nxt] = child[f].get(ch, 0)
            order.append(nxt)

    node = total = 0
    for ch in text:
        while node and ch not in child[node]:
            node = fail[node]
        node = child[node].get(ch, 0)
        total += hits[node]
    return total
''', r'''
아호-코라식. 키워드 글자 수의 합 + 글 길이에 비례한다. 키워드가 몇 개든 글은 한 번만 읽는다
침입 탐지·악성 코드 검사·금칙어 걸러 내기가 이 방법을 쓴다
''',
    gen=r'''
def gen(r, k, n, al, hi):
    w = set()
    while len(w) < k: w.add(''.join(r.choice(al) for _ in range(r.randint(1, hi))))
    w = sorted(w); r.shuffle(w)
    return f'{k}\n' + '\n'.join(w) + '\n' + ''.join(r.choice(al) for _ in range(n)) + '\n'
def cases():
    r = random.Random(7)
    return ['1\na\nb\n', '1\naa\naaaa\n', '3\na\naa\naaa\naaaaa\n', '4\nabcd\nbc\nc\nbcx\nabcabcdbcx\n',
            gen(r, 6, 30, 'ab', 4), gen(r, 20, 200, 'ab', 6), gen(r, 60, 800, 'abc', 6), gen(r, 40, 300, 'xyz', 9)]
def big():
    r = random.Random(8); w = ['a' * i for i in range(1, 401)] + ['b' + 'a' * i for i in range(1, 60)]; r.shuffle(w)
    t = ['a'] * 800000
    for _ in range(80): t[r.randrange(800000)] = 'b'
    return f'{len(w)}\n' + '\n'.join(w) + '\n' + ''.join(t) + '\n'
''',
    read='(t[1:-1], t[-1])', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            k = int(d[0]); t = d[k + 1]
            h = [sum(1 for i in range(len(t)) if t.startswith(w, i)) for w in d[1:k + 1]]
            print('total', sum(h)); print('most', h.index(max(h)) + 1, max(h)); print('silent', h.count(0))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

if __name__ == '__main__':
    preview(b)
