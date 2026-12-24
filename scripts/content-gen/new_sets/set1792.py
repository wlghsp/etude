import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1792: 알고리즘 단원 212(트라이) 대표 유형. 1774 뒤, 1762 앞.
b = SetBuilder(1792, '트라이 대표 유형: 빈칸이 있는 검색, 앞부분마다 합, 한 글자씩 자란 낱말, 가장 길게 맞는 경로',
               '트라이의 마디에 무엇을 적어 두느냐에 따라 할 수 있는 일이 달라집니다. 모르는 글자가 섞인 검색, 앞부분이 같은 것들의 합, 한 글자씩 늘려 만들 수 있는 낱말, 주소 규칙 중 가장 길게 맞는 것을 찾습니다.',
               'linux', '알고리즘', 212, 212, '🌲',
               [{"title": "Wikipedia: Trie", "url": "https://en.wikipedia.org/wiki/Trie"},
                {"title": "Wikipedia: Longest prefix match", "url": "https://en.wikipedia.org/wiki/Longest_prefix_match"}], 1792)
b.use_case = 'URL 경로 규칙이나 라우팅 표처럼 앞에서부터 맞춰 보는 규칙이 수만 개여도 바로 답하는 코드를 쓸 수 있어요.'

b.choice('사전에서 바로 찾으면 되는데',
         '단어가 있는지만 확인한다면 파이썬의 `set` 도 글자 수만큼만 걸립니다. 그런데도 트라이를 쓰는 까닭은 무엇일까요?',
         '`set` 에 "kub 로 시작하는 것이 있나" 를 물으려면 무엇을 해야 하나요?',
         ['글자를 다 알기 전에도 답할 수 있다', '트라이가 메모리를 늘 적게 쓴다', '`set` 은 단어가 많으면 느려진다', '`set` 은 긴 단어를 담지 못한다'], 0,
         '해시는 글자 **전체**를 섞어 자리를 정하니, 앞부분만으로는 아무것도 알 수 없습니다. 트라이는 한 글자씩 내려가므로 중간에 멈춰 "여기까지 맞는 것이 있나, 몇 개인가" 를 묻고, 없으면 일찍 끝낼 수 있습니다. 있는지만 묻는다면 `set` 이 더 빠르고 메모리도 적습니다. 자료구조는 **무엇을 묻는지**로 고릅니다.')

jfn(b, 'blank_search', '모르는 글자가 섞인 검색', 'words, patterns',
    r'''
장비 이름 목록 `words` 가 있습니다. 낡은 이름표에서 읽지 못한 글자를 `.` 으로 적은 `patterns` 가 있습니다. `.` 은 **아무 글자 하나**와 맞습니다.

이름표마다 맞는 이름이 있으면 `True`, 없으면 `False` 를 담은 리스트를 반환하세요. 길이도 같아야 합니다.
''', r'''
1 ≤ `words` 의 길이 ≤ 20,000, 1 ≤ `patterns` 의 길이 ≤ 5,000
1 ≤ 글자열의 길이 ≤ 20 (영어 소문자와 `.`)
이름표마다 `.` 은 많아야 2개
''',
    [(['bad', 'dad', 'mad'], ['pad', '.ad', 'b..', 'ba']),
     (['a'], ['.', '..'])],
    ['`pad` 는 없어 `False`, `.ad` 는 셋 모두와 맞아 `True`, `b..` 는 bad 와 맞아 `True`, `ba` 는 앞부분일 뿐이라 `False` 입니다.',
     '한 글자는 `True`, 두 글자짜리 이름은 없어 `False` 입니다.'],
    '글자면 그 마디로만 내려가고, `.` 이면 **있는 모든 자식**으로 내려가 봅니다. 재귀 함수 `find(node, i)` 를 "node 에서 시작해 i 번째 글자부터 맞출 수 있나" 로 만드세요. 끝 표시가 자식처럼 섞이지 않게 조심하세요.',
    r'''
def solution(words, patterns):
    root = {}
    for word in words:
        node = root
        for c in word:
            node = node.setdefault(c, {})
        node['$'] = {}                      # 이름의 끝

    def find(node, p, i):
        if i == len(p):
            return '$' in node
        if p[i] != '.':
            return p[i] in node and find(node[p[i]], p, i + 1)
        return any(find(child, p, i + 1) for c, child in node.items() if c != '$')

    return [find(root, p, 0) for p in patterns]
''', r'''
글자만 있으면 길이만큼, 점마다 많아야 26갈래로 갈라진다
점이 맨 앞에 있을수록 일찍 갈라져 느리다. 끝에 있으면 이미 후보가 몇 안 남아 있다
''',
    r'''
def mk(r, n, m, k, abc):
    w = [''.join(r.choice(abc) for _ in range(r.randint(1, k))) for _ in range(n)]; ps = []
    for _ in range(m):
        p = list(r.choice(w) if r.random() < .7 else ''.join(r.choice(abc) for _ in range(r.randint(1, k))))
        for _ in range(r.randint(0, 2)): p[r.randrange(len(p))] = '.'
        if r.random() < .3: p[r.randrange(len(p))] = r.choice(abc)
        ps.append(''.join(p))
    return (w, ps)
def args(r): return [(['ab'], ['.', 'a.', '..', 'a..', 'abc']), mk(r, 4, 9, 3, 'ab'), mk(r, 10, 30, 5, 'abc'), mk(r, 300, 300, 8, 'abcd')]
''', r'''
def slow(w, ps):
    out = []
    for p in ps:
        hit = False
        for x in w:
            if len(x) == len(p) and all(a == b or b == '.' for a, b in zip(x, p)): hit = True
        out.append(hit)
    return out
''', r'''
def big_args(r):
    w = [''.join(r.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(12)) for _ in range(20000)]
    ps = []
    for _ in range(5000):
        p = list(r.choice(w)); p[r.randrange(1, 12)] = '.'; p[r.randrange(1, 12)] = '.'
        if r.random() < .5: p[-1] = 'a'
        ps.append(''.join(p))
    return (w, ps)
''')

jfn(b, 'prefix_sums', '앞부분마다 사용량 합', 'commands',
    r'''
폴더 이름처럼 이어진 열쇠마다 사용량을 적습니다.

- `["set", 열쇠, 값]`: 열쇠의 사용량을 값으로 적는다. 이미 있으면 **새 값으로 바꾼다**
- `["sum", 앞부분]`: 그것으로 시작하는 모든 열쇠의 사용량 합을 묻는다 (열쇠 전체와 같은 것도 포함)

`sum` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `commands` 의 길이 ≤ 60,000
1 ≤ 글자열의 길이 ≤ 30 (영어 소문자)
0 ≤ 값 ≤ 1,000,000
''',
    [([['set', 'logs', 3], ['sum', 'lo'], ['set', 'lock', 2], ['sum', 'lo'], ['set', 'logs', 10], ['sum', 'l']],),
     ([['sum', 'a']],)],
    ['`3`, 3 + 2 = `5` 이고, logs 를 10 으로 바꾼 뒤에는 10 + 2 = `12` 입니다.',
     '적은 것이 없어 `0` 입니다.'],
    '지나가는 마디마다 사용량을 더해 두면 묻기는 그 마디를 읽기만 하면 됩니다. 바꿀 때가 문제입니다. 옛 값을 기억해 두고 **차이**만큼만 더하면, 처음 적는 것과 바꾸는 것을 같은 코드로 처리할 수 있습니다.',
    r'''
def solution(commands):
    total = defaultdict(int)                # 앞부분 -> 그 아래 사용량 합
    value = {}
    answer = []
    for c in commands:
        if c[0] == 'set':
            _, key, x = c
            change = x - value.get(key, 0)  # 새로 적으면 x, 바꾸면 차이
            value[key] = x
            for i in range(1, len(key) + 1):
                total[key[:i]] += change
        else:
            answer.append(total.get(c[1], 0))
    return answer
''', r'''
적기는 열쇠의 길이만큼, 묻기는 한 번. 여기서는 앞부분 글자열을 통째로 딕셔너리의 열쇠로 썼다
마디를 직접 만드는 트라이로 쓰면 앞부분 글자열을 새로 만들지 않아 긴 열쇠에서 메모리를 아낀다
''',
    r'''
def mk(r, n, k, abc):
    w = [''.join(r.choice(abc) for _ in range(r.randint(1, k))) for _ in range(n // 3 + 1)]; out = []
    for _ in range(n):
        if r.random() < .5: out.append(['set', r.choice(w), r.randint(0, 100)])
        else: x = r.choice(w); out.append(['sum', x[:r.randint(1, len(x))]])
    return (out,)
def args(r): return [([['set', 'a', 5], ['set', 'a', 0], ['sum', 'a'], ['sum', 'ab']],), mk(r, 12, 3, 'ab'), mk(r, 60, 5, 'abc'), mk(r, 1000, 8, 'abcd')]
''', r'''
def slow(cs):
    v, out = {}, []
    for c in cs:
        if c[0] == 'set': v[c[1]] = c[2]
        else:
            s = 0
            for k in v:
                if k.startswith(c[1]): s += v[k]
            out.append(s)
    return out
''', r'''
def big_args(r):
    w = [''.join(r.choice('abcdefghij') for _ in range(20)) for _ in range(30000)]
    return ([['set', x, r.randint(0, 10 ** 6)] for x in w] + [['sum', r.choice(w)[:r.randint(1, 5)]] for _ in range(30000)],)
''')

b.choice('트라이를 거꾸로 만들면',
         '도메인 규칙이 `*.shop.example.com` 처럼 **뒤가 정해진** 모양입니다. `api.shop.example.com` 이 어느 규칙에 맞는지 트라이로 찾으려면 어떻게 넣어야 할까요?',
         '트라이는 앞에서부터 함께 쓰는 자료구조입니다. 이 규칙들은 어느 쪽이 같은가요?',
         ['점으로 나눈 조각을 뒤에서부터 넣는다', '글자 순서로 정렬한 뒤 앞에서부터 넣는다', '별표를 26개 글자로 모두 바꿔 넣는다', '규칙마다 트라이를 하나씩 따로 만든다'], 0,
         '`com → example → shop` 순서로 넣으면 뒤가 같은 규칙들이 위쪽 마디를 함께 씁니다. "끝이 같은 것" 이라는 새 문제가 **뒤집기 한 번**으로 이미 아는 문제가 됩니다. DNS 가 오른쪽 끝부터 물어 내려가는 것도, 확장자로 파일을 찾는 색인이 이름을 뒤집어 저장하는 것도 같은 생각입니다. 마디 하나가 꼭 글자 하나일 필요도 없습니다.')

jfn(b, 'grown_word', '한 글자씩 자란 가장 긴 낱말', 'words',
    r'''
낱말 하나를 고르려는데 **한 글자짜리부터 한 글자씩 붙여 가는 모든 중간 단계**도 `words` 에 있어야 합니다. 예를 들어 `abc` 를 고르려면 `a` 와 `ab` 도 있어야 합니다.

고를 수 있는 가장 긴 낱말을 반환하세요. 여럿이면 글자 순서로 가장 앞선 것, 하나도 없으면 빈 글자열 `""` 입니다.
''', r'''
1 ≤ `words` 의 길이 ≤ 30,000
1 ≤ 낱말의 길이 ≤ 30 (영어 소문자)
''',
    [(['a', 'ap', 'app', 'apply', 'b', 'be', 'bee'],),
     (['io', 'ok'],)],
    ['`apply` 는 중간의 appl 이 없어 안 됩니다. `app` 과 `bee` 가 세 글자로 같고 글자 순서로 `app` 이 앞섭니다.',
     '한 글자짜리가 없어 시작할 수 없으니 `""` 입니다.'],
    '낱말을 짧은 것부터 보면 쉽습니다. 어떤 낱말의 **마지막 글자를 뗀 것**이 이미 "만들 수 있는 낱말" 이면 그 낱말도 만들 수 있습니다. 한 글자짜리는 언제나 됩니다. 글자 순서로 정렬해도 앞부분이 먼저 나옵니다.',
    r'''
def solution(words):
    grown = {''}                            # 한 글자씩 붙여 만들 수 있는 것들
    best = ''
    for word in sorted(words):              # 앞부분이 늘 먼저 나온다
        if word[:-1] in grown:
            grown.add(word)
            if len(word) > len(best):       # 길이가 같으면 먼저 나온 쪽이 앞선다
                best = word
    return best
''', r'''
정렬까지 O(n log n). 트라이에서 끝 표시가 있는 마디로만 내려가며 가장 깊은 곳을 찾아도 된다
"모든 중간 단계" 를 매번 확인하지 않고, 바로 앞 단계가 되는지만 보는 것은 동적 계획법의 생각이다
''',
    r'''
def args(r):
    def f(n, abc, k):
        w = ['']
        for _ in range(n):
            x = r.choice(w) + r.choice(abc)
            if r.random() < .2: x += r.choice(abc)
            if len(x) <= k: w.append(x)
        w = [x for x in w[1:] if r.random() < .9] or ['zz']; r.shuffle(w); return (w,)
    return [(['b', 'a'],), (['ab', 'b'],), (['a', 'a', 'ab'],), f(6, 'ab', 9), f(20, 'ab', 9), f(60, 'abc', 9), f(300, 'abc', 12), f(300, 'z', 30)]
''', r'''
def slow(w):
    ok = [x for x in w if all(x[:i] in w for i in range(1, len(x)))]
    return min(ok, key=lambda x: (-len(x), x), default='')
''', r'''
def big_args(r):
    w = ['']; seen = {''}
    while len(w) < 30000:
        x = r.choice(w[-3000:]) + r.choice('abcdefgh')
        if len(x) <= 30 and x not in seen: seen.add(x); w.append(x)
    w = w[1:]; r.shuffle(w); return (w,)
''')

jfn(b, 'route_match', '가장 길게 맞는 경로 규칙', 'rules, paths',
    r'''
프록시의 경로 규칙이 `rules` 에 `[앞부분, 서비스]` 로 있습니다. 요청 경로는 `/` 로 나눈 **조각 단위로** 앞에서부터 견줍니다. `/api` 는 `/api` 와 `/api/v1` 에 맞지만 `/apiary` 에는 맞지 않습니다. `/` 는 모든 경로에 맞습니다.

`paths` 의 경로마다 **가장 길게(조각 수가 가장 많게) 맞는 규칙의 서비스**를 담아 반환하세요. 맞는 규칙이 없으면 `"404"` 입니다.
''', r'''
1 ≤ `rules` 의 길이 ≤ 20,000 (앞부분은 서로 다름), 1 ≤ `paths` 의 길이 ≤ 30,000
경로는 `/` 로 시작하고, `/` 하나일 때 말고는 `/` 로 끝나지 않으며, 조각은 많아야 10개
''',
    [([['/api', 'main'], ['/api/v2/users', 'user'], ['/static', 'cdn']], ['/api/v2/users/7', '/api/v2', '/apiary', '/static']),
     ([['/', 'web'], ['/a/b', 'ab']], ['/', '/a/c'])],
    ['- `/api/v2/users/7`: 두 규칙에 맞고 더 긴 `user`\n- `/api/v2`: `main`\n- `/apiary`: 조각이 달라 `404`\n- `/static`: `cdn`',
     '둘 다 `/` 에만 맞아 `web`, `web` 입니다.'],
    '글자 대신 **조각 하나를 마디 하나**로 하는 트라이를 만드세요. `/` 는 조각이 없는 규칙이라 뿌리에 적힙니다. 내려가면서 서비스가 적힌 마디를 지날 때마다 "지금까지 가장 긴 것" 을 바꾸고, 갈 곳이 없으면 멈춥니다.',
    r'''
def solution(rules, paths):
    def pieces(path):
        return [x for x in path.split('/') if x]

    root = {}
    for prefix, service in rules:
        node = root
        for x in pieces(prefix):
            node = node.setdefault(x, {})
        node['/'] = service                 # 조각에는 / 가 없으니 겹치지 않는다

    def match(path):
        node = root
        best = node.get('/', '404')
        for x in pieces(path):
            if x not in node:
                break
            node = node[x]
            best = node.get('/', best)      # 더 길게 맞은 규칙
        return best

    return [match(p) for p in paths]
''', r'''
경로마다 조각 수만큼. 규칙이 20,000개든 5개든 같다
라우터가 IP 주소의 앞 비트로 가장 길게 맞는 길을 고르는 것(최장 접두어 일치)과 같은 일이다
''',
    r'''
def mk(r, n, m, abc):
    f = lambda k: '/' + '/'.join(r.choice(abc) for _ in range(r.randint(0, k)))
    u = sorted({f(4) for _ in range(n)})
    return ([[p, 's%d' % i] for i, p in enumerate(r.sample(u, len(u)))], [f(6) for _ in range(m)])
def args(r): return [([['/a', 'x']], ['/', '/a', '/ab', '/a/b']), mk(r, 3, 8, ['a', 'b', 'ab']), mk(r, 10, 40, ['a', 'b', 'ab', 'v1']), mk(r, 60, 300, ['api', 'app', 'v1', 'v2', 'v'])]
''', r'''
def slow(rules, paths):
    out = []
    for p in paths:
        best, n = '404', -1
        for a, s in rules:
            k = 0 if a == '/' else a.count('/')
            if k > n and (a == '/' or p == a or p.startswith(a + '/')): best, n = s, k
        out.append(best)
    return out
''', r'''
def big_args(r):
    abc = ['p%d' % i for i in range(8)]; s = set()
    while len(s) < 20000: s.add('/' + '/'.join(r.choice(abc) for _ in range(r.randint(1, 8))))
    return ([[p, 's%d' % i] for i, p in enumerate(sorted(s))], ['/' + '/'.join(r.choice(abc) for _ in range(10)) for _ in range(30000)])
''')

b.choice('규칙의 순서를 바꿔도 되는가',
         '어떤 프록시는 "**적힌 순서대로 보고 처음 맞는 규칙**" 을 쓰고, 어떤 프록시는 "**가장 길게 맞는 규칙**" 을 씁니다. 규칙 `/` 를 **맨 앞에** 적었을 때 두 프록시는 어떻게 다를까요?',
         '`/` 는 모든 경로에 맞습니다.',
         ['앞의 것은 모든 요청을 / 로 보낸다', '뒤의 것은 모든 요청을 / 로 보낸다', '둘 다 모든 요청을 / 로 보낸다', '둘 다 순서와 상관없이 똑같다'], 0,
         '처음 맞는 규칙을 쓰면 뒤의 규칙은 영영 쓰이지 않습니다. 가장 길게 맞는 것을 쓰면 적힌 순서가 답에 영향을 주지 않습니다. 트라이는 뒤의 방식에 꼭 맞습니다. 방화벽 규칙은 대개 앞의 방식이라, 도구를 바꿀 때 규칙을 그대로 옮기면 사고가 납니다. **순서가 뜻을 갖는 자료인지** 먼저 확인하세요.')

if __name__ == '__main__':
    preview(b)
