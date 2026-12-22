import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1762: 알고리즘 단원 212(트라이) 코드 편집기 실습 3개. 이론은 1328.
b = SetBuilder(1762, '트라이로 풀기: 자동 완성, XOR 로 가장 먼 번호, 짧은 커밋 해시',
               '편집기에 파이썬 코드를 써서 글자를 한 칸씩 따라 내려가는 트라이를 세 가지로 씁니다. 앞부분마다 단어 수와 가장 많이 쓴 단어를 적어 두고, 번호를 비트로 넣어 XOR 이 가장 커지는 짝을 찾고, 긴 해시를 서로 구별되는 가장 짧은 앞부분으로 줄입니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 212, 212, '🌲',
               [{"title": "Wikipedia: Trie", "url": "https://en.wikipedia.org/wiki/Trie"},
                {"title": "Git 문서: Short SHA-1", "url": "https://git-scm.com/book/en/v2/Git-Tools-Revision-Selection"}], 1762)
b.use_case = '검색창 자동 완성, 짧은 해시 표시처럼 "앞부분이 같은 것" 을 다루는 기능을 데이터가 많아도 빠르게 만들 수 있어요.'

lab(b, chk, 'prefix_top', '앞부분만 치면 나오는 추천 명령',
    '명령 n 개와 각각 쓴 횟수가 있습니다. 사용자가 친 앞부분마다 **그 앞부분으로 시작하는 명령의 수**와 그중 **가장 많이 쓴 명령**을 출력하세요. 쓴 횟수가 같으면 사전 순으로 앞선 명령입니다. 명령 자신도 자기 앞부분으로 칩니다.\n\n'
    '입력 첫 줄은 `n q`, 다음 n 줄은 `명령 횟수`(명령은 영어 소문자, 서로 다름), 다음 q 줄은 앞부분입니다. 앞부분마다 `수 명령` 을, 없으면 `0 -` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n, q ≤ 40,000',
    '명령을 트라이에 넣으면서 **지나가는 마디마다** 수를 1 늘리고, 지금까지 본 가장 좋은 명령을 갱신하세요. 그러면 물을 때는 앞부분만큼 내려가 적힌 것을 읽기만 하면 됩니다.',
    r'''
import sys

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    n, q = map(int, lines[0].split())
    child, count, best = [{}], [0], [None]
    for line in lines[1:1 + n]:
        word, used = line.split()
        key = (-int(used), word)              # 작을수록 좋다
        node = 0
        for ch in word:
            nxt = child[node].get(ch)
            if nxt is None:
                nxt = child[node][ch] = len(child)
                child.append({})
                count.append(0)
                best.append(key)
            node = nxt
            count[node] += 1
            if key < best[node]:
                best[node] = key
    out = []
    for prefix in lines[1 + n:1 + n + q]:
        node = 0
        for ch in prefix.strip():
            node = child[node].get(ch)
            if node is None:
                break
        out.append(f'{count[node]} {best[node][1]}' if node else '0 -')
    print('\n'.join(out))

main()
''',
    '넣기도 묻기도 글자 수만큼. 묻는 횟수가 많아도 명령 수와는 상관없다\n마디 대신 "앞부분 → (수, 가장 좋은 명령)" 사전 하나로도 풀린다. 앞부분을 통째로 열쇠로 써서 메모리를 더 쓴다',
    '5 5\ndeploy 30\ndescribe 45\ndelete 45\nbuild 12\nde 3\nde\ndes\nb\nx\ndeploy\n',
    r'''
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
''', r'''
import sys
L = sys.stdin.read().split('\n')
if L[0]:
    n, q = map(int, L[0].split()); W = [(x.split()[0], int(x.split()[1])) for x in L[1:n + 1]]
    for p in L[n + 1:n + 1 + q]:
        m = [(-c, w) for w, c in W if w.startswith(p)]
        print(len(m), min(m)[1] if m else '-')
''', why='de 로 시작하는 명령은 deploy, describe, delete, de 네 개이고, 45번씩 쓴 둘 가운데 delete 가 사전 순으로 앞섭니다')

lab(b, chk, 'max_xor', '가장 다른 번호 찾기',
    '번호 모음이 비어 있는 채로 시작합니다. 명령이 차례로 들어옵니다.\n\n- `add x`: x 를 하나 넣기(같은 값을 여러 번 넣을 수 있음)\n- `del x`: x 를 하나 빼기(반드시 들어 있음)\n- `far y`: 지금 들어 있는 x 가운데 `x XOR y` 의 **가장 큰 값**. 비어 있으면 `none`\n\n'
    '번호는 0 이상 2^20 미만입니다. 입력 첫 줄은 명령 수, 다음 줄부터 명령입니다. `far` 마다 답을 한 줄씩 출력하세요.'
    '\n\n입력 크기: 명령은 50,000개까지',
    '번호를 높은 비트부터 20글자짜리 0·1 문자열로 보고 트라이에 넣습니다. 높은 자리에서 다른 것이 무엇보다 이득이니, 자리마다 **y 와 반대쪽** 자식에 번호가 남아 있으면 그쪽으로 갑니다. 빼기는 지나가는 마디의 수를 1 줄이면 됩니다. 수가 0 인 마디는 없는 것으로 보세요.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    kid = [0, 0]                               # 마디 v 의 자식은 kid[2v], kid[2v+1]
    count = [0]
    out = []
    for i in range(1, len(data), 2):
        op, x = data[i], int(data[i + 1])
        node = 0
        if op == 'far':
            if count[0] == 0:
                out.append('none')
                continue
            value = 0
            for bit in range(19, -1, -1):
                want = 1 - (x >> bit & 1)
                nxt = kid[2 * node + want]
                if nxt and count[nxt]:
                    value |= 1 << bit
                else:
                    nxt = kid[2 * node + 1 - want]
                node = nxt
            out.append(str(value))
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
    print('\n'.join(out))

main()
''',
    '명령마다 비트 수인 20번. 들어 있는 번호가 몇 개든 같다\n반대쪽이 있으면 무조건 그쪽으로 가도 되는 까닭: 높은 비트 하나가 그 아래 비트를 모두 합한 것보다 크다',
    '8\nfar 3\nadd 5\nadd 12\nfar 3\ndel 12\nadd 1\nfar 3\nfar 5\n',
    r'''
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
def big(): return gen(random.Random(4), 50000, 1 << 20, .05, .4)
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    h = []
    for i in range(1, len(d), 2):
        x = int(d[i + 1])
        if d[i] == 'add': h.append(x)
        elif d[i] == 'del': h.remove(x)
        else: print(max(v ^ x for v in h) if h else 'none')
''', why='처음엔 비어 있습니다. 3 과는 5 XOR 3 = 6, 12 XOR 3 = 15 라 15 입니다. 12 를 빼고 1 을 넣으면 6 과 2 중 6 이고, 5 와는 5 XOR 5 = 0, 1 XOR 5 = 4 라 4 입니다')

lab(b, chk, 'short_hash', '커밋 해시를 가장 짧게 줄이기',
    '긴 커밋 해시를 화면에 다 적지 않고 **다른 어떤 해시와도 헷갈리지 않는 가장 짧은 앞부분**만 적으려 합니다. 다만 최소 k 글자는 적습니다. 해시마다 적을 앞부분을 구하세요. 해시는 모두 길이가 같고 서로 다릅니다.\n\n'
    '입력 첫 줄은 `n k`, 다음 n 줄은 해시(0-9, a-f)입니다. 입력 순서대로 앞부분을 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 50,000, 해시는 40글자까지',
    '트라이에 넣고 마디마다 지나간 해시 수를 적으면, 뿌리에서 내려가다 **수가 1 이 되는 첫 마디**까지가 답입니다. 더 가볍게는 정렬해 보세요. 앞부분이 가장 길게 겹치는 상대는 정렬했을 때 바로 옆에 있습니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, k = int(data[0]), int(data[1])
    hashes = data[2:2 + n]
    order = sorted(range(n), key=hashes.__getitem__)

    def same(a, b):                            # 앞에서부터 같은 글자 수
        c = 0
        while a[c] == b[c]:                    # 서로 달라서 반드시 멈춘다
            c += 1
        return c

    need = [k] * n
    for i, j in zip(order, order[1:]):
        size = same(hashes[i], hashes[j]) + 1
        need[i] = max(need[i], size)
        need[j] = max(need[j], size)
    print('\n'.join(h[:c] for h, c in zip(hashes, need)))

main()
''',
    '정렬한 순서는 트라이를 사전 순으로 도는 순서와 같다. 그래서 이웃 둘만 보면 된다. O(n log n) 비교\ngit 의 짧은 해시도 이렇게 저장소 안에서 겹치지 않는 길이로 정해진다. 커밋이 늘면 예전의 짧은 해시가 겹칠 수 있다',
    '5 2\n3fa91c\n3fa07e\n81bb20\n3fc000\n81bb2f\n',
    r'''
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
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    n, k = int(d[0]), int(d[1]); H = d[2:]
    for i, h in enumerate(H):
        c = k
        while any(j != i and g.startswith(h[:c]) for j, g in enumerate(H)): c += 1
        print(h[:c])
''', why='3fa91c 와 3fa07e 는 넷째 글자에서 갈리고, 3fc000 은 셋째 글자에서 갈립니다. 81bb20 과 81bb2f 는 마지막 글자까지 가야 합니다')

if __name__ == '__main__':
    preview(b)
