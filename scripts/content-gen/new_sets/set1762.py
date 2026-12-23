import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1762: 알고리즘 단원 212(트라이) 코드 편집기 실습 3개. 이론은 1328.
b = SetBuilder(1762, '트라이로 풀기: 자동 완성, XOR 로 가장 먼 번호, 짧은 커밋 해시',
               '파이썬 solution 함수를 써서 글자를 한 칸씩 따라 내려가는 트라이를 세 가지로 씁니다. 앞부분마다 가장 많이 쓴 단어를 적어 두고, 번호를 비트로 넣어 XOR 이 가장 커지는 짝을 찾고, 긴 해시를 서로 구별되는 가장 짧은 앞부분으로 줄입니다.',
               'linux', '알고리즘', 212, 212, '🌲',
               [{"title": "Wikipedia: Trie", "url": "https://en.wikipedia.org/wiki/Trie"},
                {"title": "Git 문서: Short SHA-1", "url": "https://git-scm.com/book/en/v2/Git-Tools-Revision-Selection"}], 1762)
b.use_case = '검색창 자동 완성, 짧은 해시 표시처럼 "앞부분이 같은 것" 을 다루는 기능을 데이터가 많아도 빠르게 만들 수 있어요.'

fn(b, 'prefix_top', '앞부분만 치면 나오는 추천 명령', 'commands, prefixes',
    r'''
명령과 쓴 횟수가 `commands` 에 `[명령, 횟수]` 로 있습니다. 사용자가 앞부분만 치면 그 앞부분으로 시작하는 명령 중 **가장 많이 쓴 것**을 추천합니다. 쓴 횟수가 같으면 사전순으로 앞선 명령입니다.

`prefixes` 의 앞부분마다 추천할 명령을 차례로 담아 반환하세요. 맞는 명령이 없으면 빈 문자열입니다. 명령 전체를 친 것도 앞부분으로 봅니다.
''', r'''
1 ≤ `commands`, `prefixes` 의 길이 ≤ 40,000
명령은 영어 소문자이고 서로 다름
''',
    [([['deploy', 30], ['describe', 45], ['delete', 45], ['build', 12]], ['de', 'dep', 'x']),
     ([['ls', 5]], ['ls', 'l'])],
    ['- de: deploy, describe, delete 중 45번이 둘. 사전순으로 앞선 `delete`\n- dep: `deploy` 하나\n- x: 맞는 명령이 없어 빈 문자열',
     '둘 다 `ls` 입니다.'],
    '명령을 트라이에 넣으면서 **지나가는 마디마다** 지금까지 본 가장 좋은 명령을 갱신하세요. 그러면 물을 때는 앞부분만큼 내려가 적힌 것을 읽기만 하면 됩니다.',
    r'''
def solution(commands, prefixes):
    child, best = [{}], [None]                # 트라이: 마디마다 자식과 가장 좋은 명령
    for word, used in commands:
        key = (-used, word)                   # 작을수록 좋다
        node = 0
        for ch in word:
            nxt = child[node].get(ch)
            if nxt is None:
                nxt = child[node][ch] = len(child)
                child.append({})
                best.append(key)
            node = nxt
            if key < best[node]:
                best[node] = key
    answer = []
    for prefix in prefixes:
        node = 0
        for ch in prefix:
            node = child[node].get(ch)
            if node is None:
                break
        answer.append(best[node][1] if node else '')
    return answer
''', r'''
넣기도 묻기도 글자 수만큼. 묻는 횟수가 많아도 명령 수와는 상관없다
마디 대신 "앞부분 → 가장 좋은 명령" 사전 하나로도 풀린다. 앞부분을 통째로 열쇠로 써서 메모리를 더 쓴다
''',
    gen=r'''
def gen(r, n, q, al, hi):
    w = set()
    while len(w) < n: w.add(''.join(r.choice(al) for _ in range(r.randint(1, hi))))
    w = sorted(w); r.shuffle(w); o = [f'{n} {q}'] + [f'{x} {r.randint(1, 30)}' for x in w]
    for _ in range(q):
        x = r.choice(w); o.append(x[:r.randint(1, len(x))] if r.random() < .8 else x + r.choice(al))
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(1)
    return ['1 2\na 1\na\nab\n', gen(r, 5, 8, 'ab', 3), gen(r, 30, 60, 'abc', 5), gen(r, 300, 300, 'abcd', 7), gen(r, 500, 200, 'xyz', 12)]
def big(): return gen(random.Random(2), 40000, 40000, 'abcd', 11)
''',
    read='(lambda n: ([[p[0], int(p[1])] for p in map(str.split, L[1:1 + n])], [x.strip() for x in L[1 + n:]]))(int(t[0]))', show='"\\n".join(x or "-" for x in r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        L = sys.stdin.read().split('\n')
        if L[0]:
            n, q = map(int, L[0].split()); W = [(x.split()[0], int(x.split()[1])) for x in L[1:n + 1]]
            for p in L[n + 1:n + 1 + q]:
                m = [(-c, w) for w, c in W if w.startswith(p)]
                print(len(m), min(m)[1] if m else '-')
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(l.split()[1] for l in _s(x).split('\n') if l)
''')

fn(b, 'max_xor', '가장 다른 번호 찾기', 'commands',
    r'''
번호 모음이 비어 있는 채로 시작합니다. `commands` 의 명령을 차례로 처리하세요.

- `["add", x]`: x 를 하나 넣기 (같은 값을 여러 번 넣을 수 있음)
- `["del", x]`: x 를 하나 빼기 (반드시 들어 있음)
- `["far", y]`: 지금 들어 있는 x 가운데 `x XOR y` 의 **가장 큰 값** 구하기

`"far"` 마다 구한 값을 차례로 담아 반환하세요. 모음이 비어 있으면 `-1` 을 담습니다.
''', r'''
1 ≤ `commands` 의 길이 ≤ 100,000
0 ≤ x, y < 2²⁰
''',
    [([['far', 3], ['add', 5], ['add', 12], ['far', 3], ['del', 12], ['far', 5]],),
     ([['add', 0], ['far', 7]],)],
    ['- 처음엔 비어 있어 `-1`\n- 3 과는 5 XOR 3 = 6, 12 XOR 3 = 15 라 `15`\n- 12 를 빼면 5 뿐이라 5 XOR 5 = `0`',
     '0 XOR 7 = `7` 입니다.'],
    '번호를 높은 비트부터 20글자짜리 0·1 문자열로 보고 트라이에 넣습니다. 높은 자리에서 다른 것이 무엇보다 이득이니, 자리마다 **y 와 반대쪽** 자식에 번호가 남아 있으면 그쪽으로 갑니다. 빼기는 지나가는 마디의 수를 1 줄이면 됩니다. 수가 0 인 마디는 없는 것으로 보세요.',
    r'''
def solution(commands):
    kid = [0, 0]                               # 마디 v 의 자식은 kid[2v], kid[2v+1]
    count = [0]                                # 마디를 지나간 번호의 수
    answer = []
    for op, x in commands:
        node = 0
        if op == 'far':
            if count[0] == 0:
                answer.append(-1)
                continue
            value = 0
            for bit in range(19, -1, -1):
                want = 1 - (x >> bit & 1)      # x 와 반대쪽으로 가고 싶다
                nxt = kid[2 * node + want]
                if nxt and count[nxt]:
                    value |= 1 << bit
                else:
                    nxt = kid[2 * node + 1 - want]
                node = nxt
            answer.append(value)
            continue
        step = 1 if op == 'add' else -1
        count[0] += step
        for bit in range(19, -1, -1):
            slot = 2 * node + (x >> bit & 1)
            if not kid[slot]:
                kid[slot] = len(count)
                count.append(0)
                kid += (0, 0)
            node = kid[slot]
            count[node] += step
    return answer
''', r'''
명령마다 비트 수인 20번. 들어 있는 번호가 몇 개든 같다
반대쪽이 있으면 무조건 그쪽으로 가도 되는 까닭: 높은 비트 하나가 그 아래 비트를 모두 합한 것보다 크다
''',
    gen=r'''
def gen(r, m, hi, dele, ask):
    have, o = [], []
    for _ in range(m):
        t = r.random()
        if t < ask: o.append(f'far {r.randrange(hi)}')
        elif have and t < ask + dele:
            i = r.randrange(len(have)); have[i], have[-1] = have[-1], have[i]; o.append(f'del {have.pop()}')
        else: have.append(r.randrange(hi)); o.append(f'add {have[-1]}')
    return f'{m}\n' + '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1\nfar 0\n', '4\nadd 0\nadd 0\ndel 0\nfar 1048575\n', gen(r, 30, 8, .3, .4), gen(r, 200, 64, .25, .5), gen(r, 800, 1 << 20, .2, .5), gen(r, 800, 1 << 20, .3, .4)]
def big(): return gen(random.Random(4), 100000, 1 << 20, .05, .4)
''',
    read='([[p[0]] + I(p[1:]) for p in map(str.split, L[1:]) if p],)', show='"\\n".join(map(str, r))',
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
            h = []
            for i in range(1, len(d), 2):
                x = int(d[i + 1])
                if d[i] == 'add': h.append(x)
                elif d[i] == 'del': h.remove(x)
                else: print(max(v ^ x for v in h) if h else 'none')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('none', '-1')
''')

fn(b, 'short_hash', '커밋 해시를 가장 짧게 줄이기', 'hashes, k',
    r'''
긴 커밋 해시를 다 적지 않고 **다른 어떤 해시와도 헷갈리지 않는 가장 짧은 앞부분**만 적으려 합니다. 다만 최소 `k` 글자는 적습니다.

`hashes` 의 해시마다 적을 앞부분을 원래 순서대로 담아 반환하세요.
''', r'''
1 ≤ `hashes` 의 길이 ≤ 50,000 (모두 길이가 같고 서로 다름)
1 ≤ `k` ≤ 해시의 길이 ≤ 40
''',
    [(['3fa91c', '3fa07e', '81bb20', '3fc000'], 2),
     (['abc'], 1)],
    ['- 앞의 둘은 넷째 글자에서 갈려 `3fa9`, `3fa0`\n- 81bb20 은 첫 글자부터 혼자라 최소 두 글자인 `81`\n- 3fc000 은 셋째 글자에서 갈려 `3fc`',
     '견줄 해시가 없어 최소 한 글자 `a` 입니다.'],
    '트라이에 넣고 마디마다 지나간 해시 수를 적으면, 뿌리에서 내려가다 **수가 1 이 되는 첫 마디**까지가 답입니다. 더 가볍게는 정렬해 보세요. 앞부분이 가장 길게 겹치는 상대는 정렬했을 때 바로 옆에 있습니다.',
    r'''
def solution(hashes, k):
    order = sorted(range(len(hashes)), key=hashes.__getitem__)

    def same(a, b):                            # 앞에서부터 같은 글자 수
        c = 0
        while a[c] == b[c]:                    # 서로 달라서 반드시 멈춘다
            c += 1
        return c

    need = [k] * len(hashes)
    for i, j in zip(order, order[1:]):         # 정렬하면 가장 헷갈리는 상대가 바로 옆에 있다
        size = same(hashes[i], hashes[j]) + 1
        need[i] = max(need[i], size)
        need[j] = max(need[j], size)
    return [h[:c] for h, c in zip(hashes, need)]
''', r'''
정렬한 순서는 트라이를 사전 순으로 도는 순서와 같다. 그래서 이웃 둘만 보면 된다. O(n log n) 비교
git 의 짧은 해시도 이렇게 저장소 안에서 겹치지 않는 길이로 정해진다. 커밋이 늘면 예전의 짧은 해시가 겹칠 수 있다
''',
    gen=r'''
def gen(r, n, L, k, share):
    s = set()
    while len(s) < n:
        if s and r.random() < share:
            c = r.randint(1, L - 1); x = last[:c] + ''.join(r.choice('0123456789abcdef') for _ in range(L - c))
        else: x = ''.join(r.choice('0123456789abcdef') for _ in range(L))
        s.add(x); last = x
    s = sorted(s); r.shuffle(s); return f'{n} {k}\n' + '\n'.join(s) + '\n'
def cases():
    r = random.Random(5)
    return ['1 4\nabcdef\n', '2 1\n0a\n0b\n', gen(r, 6, 6, 2, .5), gen(r, 60, 12, 4, .6), gen(r, 200, 8, 1, .8), gen(r, 300, 40, 7, .3)]
def big(): return gen(random.Random(6), 50000, 20, 4, .6)
''',
    read='(t[2:], int(t[1]))', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = sys.stdin.read().split()
if d:
    n, k = int(d[0]), int(d[1]); H = d[2:]
    for i, h in enumerate(H):
        c = k
        while any(j != i and g.startswith(h[:c]) for j, g in enumerate(H)): c += 1
        print(h[:c])
''')

if __name__ == '__main__':
    preview(b)
