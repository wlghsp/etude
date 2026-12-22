import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1768: 알고리즘 단원 218(확률적 자료구조와 무작위) 코드 편집기 실습 4개. 이론은 1334.
# 채점이 되도록 해시 식과 무작위로 정할 값(층 높이)을 문제에서 정해 준다. 무작위 알고리즘 자체는 이론에서 다룬다.
b = SetBuilder(1768, '확률적 자료구조 만들기: 블룸 필터, 카운트-민 스케치, 하이퍼로그로그, 스킵 리스트',
               '편집기에 파이썬 코드를 써서 데이터베이스와 캐시 안에 들어 있는 확률적 자료구조 네 가지를 직접 만듭니다. 해시 식을 정해 두어 답이 하나로 나오게 했습니다. 어디서 틀린 답이 생기는지도 함께 셉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 218, 218, '🎲',
               [{"title": "Wikipedia: Bloom filter", "url": "https://en.wikipedia.org/wiki/Bloom_filter"},
                {"title": "Wikipedia: HyperLogLog", "url": "https://en.wikipedia.org/wiki/HyperLogLog"},
                {"title": "Wikipedia: Skip list", "url": "https://en.wikipedia.org/wiki/Skip_list"}], 1768)
b.use_case = 'Redis 나 저장소 엔진의 확률적 자료구조가 속에서 무엇을 하는지, 언제 얼마나 틀리는지를 직접 만들어 본 사람의 눈으로 볼 수 있어요.'
b.advanced = True

lab(b, chk, 'bloom', '블룸 필터와 헛걸음 세기',
    '칸 M 개가 모두 꺼진 채로 시작하는 블룸 필터를 만듭니다. 해시는 k 개이고, i번째 해시의 칸은 `(a_i × x + b_i) % M` 입니다.\n\n- `add x`: 열쇠 x 의 칸 k 개를 켜기\n- `ask x`: 칸이 **모두** 켜져 있으면 `maybe`, 아니면 `no` 출력\n\n'
    '마지막에 `false 개수` 를 출력하세요. `maybe` 라고 답했지만 그때까지 실제로 넣은 적이 없던 질문의 수(거짓 양성)입니다.\n\n입력 첫 줄은 `M k q`, 다음 k 줄은 `a_i b_i`, 다음 q 줄은 명령입니다.'
    '\n\n입력 크기: M ≤ 300,000, k ≤ 5, q ≤ 80,000',
    '칸은 `bytearray(M)` 이면 충분합니다. 블룸 필터 자신은 실제로 넣었는지 모르므로, 거짓 양성을 세려면 채점용 `set` 을 따로 두어야 합니다. 실제 서비스에서는 그 set 이 너무 커서 블룸 필터를 쓰는 것입니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    M, k, q = map(int, data[:3])
    hashes = [(int(data[3 + 2 * i]), int(data[4 + 2 * i])) for i in range(k)]
    bits = bytearray(M)
    real = set()                               # 거짓 양성을 세려고 따로 두는 정답지
    false = 0
    out = []
    pos = 3 + 2 * k
    for i in range(pos, pos + 2 * q, 2):
        x = int(data[i + 1])
        if data[i] == 'add':
            real.add(x)
            for a, b in hashes:
                bits[(a * x + b) % M] = 1
        elif all(bits[(a * x + b) % M] for a, b in hashes):
            out.append('maybe')
            if x not in real:
                false += 1
        else:
            out.append('no')
    out.append(f'false {false}')
    print('\n'.join(out))

main()
''',
    '명령마다 해시 k 번. 열쇠가 몇 개든 필터의 크기는 그대로다\n넣은 열쇠 n 개에 M = 10n, k = 7 쯤이면 거짓 양성이 1% 안팎이다. no 는 절대 틀리지 않는다',
    '10 2 6\n3 1\n7 4\nadd 2\nask 2\nask 5\nadd 9\nask 4\nask 12\n',
    r'''
def gen(r, M, k, q, hi, p):
    o = [f'{M} {k} {q}'] + [f'{r.randint(1, 10**9)} {r.randint(0, 10**9)}' for _ in range(k)]
    return '\n'.join(o + [f'{"add" if t < q - 1 and r.random() < p else "ask"} {r.randint(1, hi)}' for t in range(q)]) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1 3\n1 0\nask 7\nadd 1\nask 7\n', gen(r, 10, 2, 20, 12, .3), gen(r, 60, 3, 60, 100, .4), gen(r, 1000, 4, 500, 2000, .4), gen(r, 700, 2, 600, 10**9, .5)]
def big(): return gen(random.Random(2), 300000, 5, 80000, 10**9, .5)
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    M, k, q = map(int, d[:3]); H = [(int(d[3 + 2 * i]), int(d[4 + 2 * i])) for i in range(k)]; K = []; f = 0
    for i in range(3 + 2 * k, len(d), 2):
        x = int(d[i + 1])
        if d[i] == 'add': K.append(x); continue
        if all(any((c * y + e) % M == (a * x + b) % M for y in K for c, e in H) for a, b in H): print('maybe'); f += x not in K
        else: print('no')
    print('false', f)
''', why='2 를 넣으면 7번과 8번 칸이 켜집니다. 5 는 6번이 꺼져 있어 확실히 없습니다. 9 를 넣으면 8번과 7번이라 새로 켜지는 칸이 없습니다. 12 는 넣은 적이 없지만 칸이 7번과 8번이라 거짓 양성입니다')

lab(b, chk, 'count_min', '몇 줄짜리 표로 횟수 어림하기',
    '줄 d 개, 칸 w 개인 표로 요청 IP 의 횟수를 어림하는 **카운트-민 스케치**를 만듭니다. IP 는 정수 x 로 주어지고, i번째 줄에서 x 의 칸은 `(a_i × x + b_i) % 1000003 % w` 입니다.\n\n- `hit x c`: x 가 c 번 왔음. 줄마다 x 의 칸에 c 더하기\n- `est x`: 줄마다 x 의 칸을 읽어 **가장 작은 값** 출력\n\n'
    '마지막에 `off 어긋난합` 을 출력하세요. `est` 마다 `어림값 − 그때까지의 실제 횟수` 를 모두 더한 값입니다.\n\n입력 첫 줄은 `d w q`, 다음 d 줄은 `a_i b_i`, 다음 q 줄은 명령입니다.'
    '\n\n입력 크기: d ≤ 4, w ≤ 2,000, q ≤ 70,000',
    '줄마다 리스트 하나를 두고 칸 번호를 구해 더하거나 읽으면 됩니다. 실제 횟수는 어긋난 정도를 재려고 사전에 따로 셉니다. 어림값이 실제보다 작게 나온다면 어딘가 잘못된 것입니다.',
    r'''
import sys
from collections import defaultdict

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    d, w, q = map(int, lines[0].split())
    rows = [(*map(int, line.split()), [0] * w) for line in lines[1:1 + d]]
    real = defaultdict(int)                    # 어긋난 정도를 재는 정답지
    off = 0
    out = []
    for line in lines[1 + d:1 + d + q]:
        op, x, *rest = line.split()
        x = int(x)
        if op == 'hit':
            c = int(rest[0])
            real[x] += c
            for a, b, row in rows:
                row[(a * x + b) % 1000003 % w] += c
        else:
            guess = min(row[(a * x + b) % 1000003 % w] for a, b, row in rows)
            off += guess - real.get(x, 0)
            out.append(str(guess))
    out.append(f'off {off}')
    print('\n'.join(out))

main()
''',
    '명령마다 줄 수만큼. 메모리는 d × w 로 정해져 있고 IP 가 몇 개든 늘지 않는다\n칸을 늘리면 어긋나는 크기가, 줄을 늘리면 크게 어긋날 확률이 준다',
    '2 4 6\n5 1\n3 2\nhit 10 100\nhit 7 3\nhit 6 20\nest 10\nest 6\nest 7\n',
    r'''
def gen(r, d, w, q, hi):
    o = [f'{d} {w} {q}'] + [f'{r.randint(1, 10**6)} {r.randint(0, 10**6)}' for _ in range(d)]
    for t in range(q):
        x = r.randint(1, hi) if r.random() < .6 else r.randint(1, max(1, hi // 20))
        o.append(f'hit {x} {r.randint(1, 50)}' if t < q - 1 and r.random() < .5 else f'est {x}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1 1 2\n1 0\nest 5\nest 6\n', '1 1 3\n1 0\nhit 5 2\nhit 6 1\nest 6\n', gen(r, 2, 5, 30, 10), gen(r, 3, 20, 200, 100), gen(r, 4, 100, 500, 2000), gen(r, 1, 50, 300, 10**9)]
def big(): return gen(random.Random(4), 4, 2000, 70000, 10**9)
''', r'''
import sys
L = sys.stdin.read().split('\n')
if L[0]:
    d, w, q = map(int, L[0].split()); R = [tuple(map(int, x.split())) for x in L[1:d + 1]]; H = []; off = 0
    f = lambda i, x: (R[i][0] * x + R[i][1]) % 1000003 % w
    for l in L[d + 1:d + 1 + q]:
        l = l.split(); x = int(l[1])
        if l[0] == 'hit': H.append((x, int(l[2]))); continue
        g = min(sum(c for y, c in H if f(i, y) == f(i, x)) for i in range(d)); print(g); off += g - sum(c for y, c in H if y == x)
    print('off', off)
''', why='10 과 6 은 첫 줄에서 둘 다 3번 칸, 둘째 줄에서 둘 다 0번 칸이라 100 + 20 = 120 으로 보입니다. 7 은 다른 칸이라 정확히 3 입니다. 어긋난 합은 20 + 100 + 0 입니다')

lab(b, chk, 'hll', '서로 다른 방문자 수를 칸 몇 개로 어림하기',
    '방문자마다 32비트 해시값 h(0 이상 2^32 미만)가 들어옵니다. 칸 m = 2^p 개(처음엔 모두 0)로 서로 다른 방문자 수를 어림합니다.\n\n- `see h`: h 의 **맨 위 p 비트**가 칸 번호. 나머지 32 − p 비트에서 **앞에 이어진 0 의 개수 + 1** 을 구해, 칸의 값보다 크면 바꾸기(나머지가 모두 0 이면 32 − p + 1)\n'
    '- `count`: 칸의 값 M_j 로 `S = 2^(33-M_j) 을 모두 더한 것` 을 구해 `7 × m × m × 2^33 // (10 × S)` 출력\n\n입력 첫 줄은 `p q`(4 ≤ p ≤ 14), 다음 q 줄은 명령입니다.'
    '\n\n입력 크기: q ≤ 100,000',
    '맨 위 p 비트는 `h >> (32 - p)`, 나머지는 `h & ((1 << (32 - p)) - 1)` 입니다. 앞의 0 개수는 `32 - p - 나머지.bit_length()` 입니다. `count` 마다 칸을 모두 더하면 느립니다. 칸의 값이 바뀔 때 S 에서 옛것을 빼고 새것을 더해 두세요. 정수로만 계산하니 소수점 걱정은 없습니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    p, q = int(data[0]), int(data[1])
    m, width = 1 << p, 32 - p
    mask = (1 << width) - 1
    cell = [0] * m
    S = m << 33                                # 모두 0 이면 칸마다 2^33
    top = 7 * m * m << 33
    out = []
    i = 2
    for _ in range(q):
        if data[i] == 'count':
            out.append(str(top // (10 * S)))
            i += 1
            continue
        h = int(data[i + 1])
        i += 2
        j = h >> width
        rank = width - (h & mask).bit_length() + 1
        if rank > cell[j]:
            S += (1 << 33 - rank) - (1 << 33 - cell[j])
            cell[j] = rank
    print('\n'.join(out))

main()
''',
    '명령마다 O(1), 메모리는 칸 m 개뿐이다. 같은 방문자가 다시 와도 해시가 같아 아무것도 바뀌지 않는다\n실제 구현은 칸 수에 맞춘 상수(m 이 크면 0.7213 쯤)를 쓰고, 방문자가 적을 때는 빈 칸의 수로 따로 계산한다',
    '4 7\ncount\nsee 305419896\nsee 4026531840\ncount\nsee 305419896\nsee 65536\ncount\n',
    r'''
def gen(r, p, q, ask, pool):
    P = [r.randrange(1 << 32) for _ in range(pool)]
    return f'{p} {q}\n' + ''.join('count\n' if t == q - 1 or r.random() < ask else f'see {r.choice(P)}\n' for t in range(q))
def cases():
    r = random.Random(5)
    return ['4 3\nsee 0\nsee 4294967295\ncount\n', gen(r, 4, 20, .3, 10), gen(r, 4, 300, .1, 1000), gen(r, 6, 900, .1, 2000), gen(r, 10, 500, .1, 300), gen(r, 14, 300, .02, 300)]
def big(): return gen(random.Random(6), 13, 100000, .4, 10**5)
''', r'''
import sys
d = sys.stdin.read().split('\n')
if d[0]:
    p, q = map(int, d[0].split()); m = 2 ** p; seen = []
    for l in d[1:q + 1]:
        if l != 'count': seen.append(format(int(l[4:]), '032b')); continue
        c = {}
        for b in seen:
            j, rest = b[:p], b[p:]; z = len(rest) - len(rest.lstrip('0')) + 1; c[j] = max(c.get(j, 0), z)
        S = sum(2 ** (33 - v) for v in c.values()) + (m - len(c)) * 2 ** 33
        print(7 * m * m * 2 ** 33 // (10 * S))
''', why='305419896 은 16진수 12345678 이라 1번 칸에 3, 4026531840 은 F0000000 이라 15번 칸에 29 를 적습니다. 같은 값이 다시 와도 그대로이고, 65536 은 0번 칸에 12 를 적습니다')

lab(b, chk, 'skip_steps', '급행 층을 타고 찾아가는 걸음 수',
    '스킵 리스트에 열쇠 n 개가 작은 것부터 있고, 열쇠마다 **층 높이**가 정해져 있습니다(1층은 모든 열쇠, 높이 h 인 열쇠는 1~h층에 있음). 가장 앞에는 모든 층에 있는 출발점이 있습니다. `x` 를 찾는 방법은 이렇습니다.\n\n'
    '1. 가장 높은 층의 출발점에서 시작합니다.\n2. 같은 층의 다음 열쇠가 x **이하**이면 그리로 한 걸음 갑니다.\n3. 다음 열쇠가 없거나 x 보다 크면 한 층 내려갑니다. 1층에서 더 내려갈 수 없으면 끝입니다.\n\n'
    '입력 첫 줄은 `n q`, 다음 n 줄은 `열쇠 높이`(열쇠는 커지는 순서), 다음 줄은 찾을 값 q 개입니다. 값마다 `도착한열쇠 옆으로간걸음수` 를 출력하고, 출발점에서 끝나면 열쇠 자리에 `-` 를 적으세요.'
    '\n\n입력 크기: n ≤ 60,000, q ≤ 50,000, 높이 ≤ 18',
    '층마다 "다음 열쇠의 번호" 를 적은 표를 먼저 만드세요. 뒤에서부터 열쇠를 보며 층별로 "가장 최근에 본 열쇠" 를 기억하면, 열쇠 i 의 1~h층 다음 열쇠가 바로 나옵니다. 모든 열쇠가 모든 층의 칸을 가질 필요는 없습니다. 높이만큼만 두면 됩니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    keys = [None] + data[2:2 + 2 * n:2]        # 0번은 출발점
    heights = [0] + data[3:3 + 2 * n:2]
    top = max(heights)
    ahead = [n + 1] * top                      # 층별로 바로 뒤에 있는 열쇠 번호
    keys.append(float('inf'))                  # n+1번: 끝
    nxt = [None] * (n + 1)
    for i in range(n, 0, -1):
        h = heights[i]
        nxt[i] = ahead[:h]
        ahead[:h] = [i] * h
    nxt[0] = ahead
    out = []
    for x in data[2 + 2 * n:2 + 2 * n + q]:
        at = steps = 0
        for level in range(top - 1, -1, -1):
            j = nxt[at][level]
            while keys[j] <= x:
                at = j
                steps += 1
                j = nxt[at][level]
        out.append(f'{keys[at] if at else "-"} {steps}')
    print('\n'.join(out))

main()
''',
    '동전 던지기로 높이를 정하면 층마다 기대 걸음이 상수라 모두 O(log n)\n높이가 모두 1 이면 그냥 연결 리스트라 O(n) 이다. 높이를 섞는 것이 전부인 자료구조다',
    '6 4\n10 1\n20 3\n30 1\n40 2\n50 1\n60 1\n50\n5\n25\n99\n',
    r'''
def h(r):
    k = 1
    while r.random() < .5 and k < 18: k += 1
    return k
def gen(r, n, q, hi, f):
    K = sorted(r.sample(range(1, hi), n))
    return f'{n} {q}\n' + ''.join(f'{k} {f(r)}\n' for k in K) + ' '.join(str(r.randint(0, hi)) for _ in range(q)) + '\n'
def cases():
    r = random.Random(7)
    return ['1 3\n5 2\n4 5 6\n', gen(r, 6, 10, 20, h), gen(r, 20, 30, 60, lambda r: 1), gen(r, 100, 100, 1000, h), gen(r, 1000, 200, 10**6, h), gen(r, 60, 60, 200, lambda r: r.randint(1, 4))]
def big(): return gen(random.Random(8), 60000, 50000, 10**9, h)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; K = [(d[2 + 2 * i], d[3 + 2 * i]) for i in range(n)]
    for x in d[2 + 2 * n:]:
        at, s = 0, 0
        for lv in range(max(h for _, h in K), 0, -1):
            for k, h in K:
                if h >= lv and at < k <= x: at = k; s += 1
        print(at or '-', s)
''', why='50 은 3층에서 20, 2층에서 40, 1층에서 50 으로 세 걸음입니다. 5 는 첫 열쇠보다 작아 출발점에서 끝납니다. 25 는 20 에서 멈추고, 99 는 20, 40, 50, 60 네 걸음입니다')

if __name__ == '__main__':
    preview(b)
