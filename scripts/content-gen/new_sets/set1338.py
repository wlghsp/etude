import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1338: 알고리즘 단원 203(비트 연산) 첫 실습 4개. 이론 1319 와 실습 1753 사이. 핵심 몇 줄만 채운다.
# 겹침: 1753 은 비트를 문제에 응용(차이·조합 용량·부분집합 전파), 여기는 연산 하나씩.
b = SetBuilder(1338, '비트 연산 첫 실습: 켜고 끄기, 세기, XOR, 조합 훑기',
               '비트 연산을 하나씩 손에 익힙니다. 비트 하나를 켜고 끄고 뒤집고, 켜진 비트를 세고, XOR 로 짝 없는 번호를 찾고, 0부터 2ⁿ - 1 까지 세며 모든 조합을 훑습니다. 함수의 뼈대는 써 두었으니 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 203, 203, '💡',
               [{"title": "Python 문서: 정수의 비트 연산", "url": "https://docs.python.org/3/library/stdtypes.html#bitwise-operations-on-integer-types"}], 1338)
b.use_case = '파일 권한, 서브넷 마스크, 기능 플래그처럼 수 하나에 여러 스위치를 담은 값을 직접 읽고 고칠 수 있어요.'

fn(b, 'flags', '기능 플래그 켜고 끄기', 'commands',
    r'''
서비스의 기능 32개를 정수 하나 `flags` 로 관리합니다. k번 기능이 켜져 있으면 k번 비트(오른쪽 끝이 0번)가 1 입니다. 처음에는 모두 꺼져 있어 0 입니다.

`commands` 의 `[명령, k]` 를 차례로 처리한 뒤의 `flags` 를 반환하세요.

- `"on"`: k번 비트를 1 로
- `"off"`: k번 비트를 0 으로
- `"flip"`: k번 비트를 뒤집기
''', r'''
0 ≤ `commands` 의 길이 ≤ 1,000
0 ≤ k ≤ 31
''',
    [([['on', 0], ['on', 3], ['off', 0], ['off', 1], ['flip', 2]],),
     ([['flip', 4], ['flip', 4]],)],
    ['- 0번과 3번을 켜면 1001 = 9\n- 0번을 끄면 1000 = 8, 1번은 원래 꺼져 있어 그대로\n- 2번을 뒤집으면 1100 = 12\n\n답은 **12** 입니다.',
     '같은 비트를 두 번 뒤집으면 원래대로 돌아와 **0** 입니다.'],
    '켜기는 OR `|`, 뒤집기는 XOR `^` 입니다. 끄기는 k번만 0 이고 나머지가 1 인 `~bit` 와 AND `&` 하면 됩니다. 이미 꺼진 것을 꺼도 그대로여야 하니 빼기로 하면 안 됩니다.',
    r'''
def solution(commands):
    flags = 0
    for cmd, k in commands:
        bit = 1 << k                # k번 비트만 1 인 수
        #< cmd 에 따라 flags 를 고치기 | pass
        if cmd == 'on':
            flags |= bit
        elif cmd == 'off':
            flags &= ~bit
        else:
            flags ^= bit
        #>
    return flags
''', r'''
flags & bit 는 1 이 아니라 bit 자신이 나온다. == 1 로 견주면 0번 비트에서만 맞는다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(n): return ''.join('%s %d\n' % (r.choice(['on', 'off', 'flip', 'ask']), r.randint(0, 31)) for _ in range(n))
    return ['ask 5\n', 'off 4\n', 'on 31\nask 31\n', 'on 2\non 2\nask 2\n', g(20), g(200), g(1000)]
''',
    read='([[p[0], int(p[1])] for p in map(str.split, L) if p[0] != "ask"],)', show='str(r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        s, t = set(), sys.stdin.read().split()
        for c, k in zip(t[::2], t[1::2]):
            k = int(k)
            if c == 'on': s.add(k)
            elif c == 'off': s.discard(k)
            elif c == 'flip': s ^= {k}
            else: print('yes' if k in s else 'no')
        if t: print(sum(2 ** k for k in s))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[-1]
''')

fn(b, 'count_ones', '켜진 비트 세기와 가장 낮은 1', 'x',
    r'''
정수 `x` 를 이진수로 봤을 때 **1 의 개수**와 **가장 낮은 1 이 몇 번 비트인지**(오른쪽 끝이 0번)를 `[개수, 위치]` 로 반환하세요. `x` 가 0 이면 `[0, -1]` 입니다.

`bin()` 으로 글자를 만들지 말고, 오른쪽 끝 비트를 보고 한 칸씩 밀면서 세어 보세요.
''', r'''
0 ≤ `x` < 2⁶⁰
''',
    [(12,),
     (1024,),
     (0,)],
    ['12 는 이진수로 1100 입니다. 1 이 `2` 개이고 가장 낮은 1 은 `2` 번 비트입니다.',
     '1024 는 1 뒤에 0 이 열 개입니다. 1 은 `1` 개이고 `10` 번 비트입니다.',
     '1 이 없으니 `0` 과 `-1` 입니다.'],
    '`x & 1` 은 오른쪽 끝 비트이고, `x >>= 1` 은 모두 한 칸 오른쪽으로 밉니다. 지금 몇 번 비트를 보는지 `pos` 로 셉니다. 1 을 처음 만났을 때의 `pos` 가 가장 낮은 1 입니다.',
    r'''
def solution(x):
    ones = 0
    lowest = -1
    pos = 0                         # 지금 보는 비트의 번호
    #< x 가 0 이 될 때까지 오른쪽 끝 비트를 보고 한 칸씩 밀기
    while x:
        if x & 1:
            ones += 1
            if lowest == -1:
                lowest = pos
        x >>= 1
        pos += 1
    #>
    return [ones, lowest]
''', r'''
비트 길이만큼 돈다. x &= x - 1 은 가장 낮은 1 하나를 지우므로 그것을 되풀이하면 1 의 수만큼만 돈다
가장 낮은 1 만 남기는 식은 x & -x 다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    return ['0\n', '1\n', str(2**59) + '\n', str(2**60 - 1) + '\n', '\n'.join(str(r.getrandbits(r.randint(1, 60))) for _ in range(300)) + '\n']
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split()][:30]
''',
    read='(int(t[0]),)', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys
for w in sys.stdin.read().split():
    s = bin(int(w))[2:][::-1]
    print(s.count('1'), s.find('1'))
''')

fn(b, 'lonely_id', '짝 없는 접속 번호', 'ids',
    r'''
접속할 때 한 번, 끊을 때 한 번 같은 번호가 적힙니다. 그래서 끝난 접속의 번호는 `ids` 에 **정확히 두 번** 나옵니다. 아직 끊지 않은 접속은 하나뿐이고 번호가 **한 번만** 나옵니다. 그 번호를 반환하세요.

집합이나 사전을 쓰지 말고 **변수 하나**로 풀어 보세요.
''', r'''
1 ≤ `ids` 의 길이 ≤ 9,999 (홀수)
0 ≤ 번호 < 2³¹
''',
    [([7, 3, 9, 3, 7],),
     ([5],)],
    ['7 과 3 은 두 번씩 나왔고, 한 번만 나온 번호는 **9** 입니다.',
     '하나뿐이니 **5** 입니다.'],
    '`a ^ a` 는 0 이고 `a ^ 0` 은 a 입니다. XOR 은 순서를 바꿔도 결과가 같으니, 모두 XOR 하면 두 번 나온 번호끼리 지워집니다.',
    r'''
def solution(ids):
    left = 0
    for x in ids:
        #< 번호를 left 에 XOR 하기 | pass
        left ^= x
        #>
    return left
''', r'''
시간 O(n), 메모리는 변수 하나라 O(1)
짝이 없는 번호가 둘이면 둘의 XOR 만 남는다. 그때는 다른 비트 하나로 번호를 두 무리로 갈라 각각 XOR 한다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n):
        a = r.sample(range(2**31), n + 1); x = a[1:] * 2 + a[:1]; r.shuffle(x); return ' '.join(map(str, x)) + '\n'
    return ['5\n', '0 4 4\n', '1 1 0\n', g(3), g(40), g(4999)]
''',
    read='(I(t),)', show='str(r)', big=False,
    brute=r'''
import sys
from collections import Counter
for k, v in Counter(map(int, sys.stdin.read().split())).items():
    if v == 1: print(k)
''')

fn(b, 'all_subsets', '수를 세며 모든 조합 훑기', 'names',
    r'''
점검 항목 `names` 에서 고를 수 있는 **모든 조합**을 반환하세요. 항목이 n 개일 때 0 부터 2ⁿ - 1 까지 세면서, 수의 k번 비트가 1 이면 `names[k]` 를 고른 것으로 봅니다.

조합은 수가 작은 것부터 놓고, 조합 안의 항목은 번호가 작은 것부터 놓습니다. 아무것도 고르지 않은 조합은 빈 리스트입니다.
''', r'''
1 ≤ `names` 의 길이 ≤ 10
''',
    [(['cpu', 'mem', 'disk'],),
     (['web'],)],
    ['- 0 = 000: 아무것도 없음\n- 1 = 001: `cpu`, 2 = 010: `mem`, 3 = 011: `cpu` 와 `mem`\n- 4 = 100: `disk`, 이런 식으로 7 = 111 까지 여덟 가지입니다.',
     '0 이면 빈 리스트, 1 이면 `web` 입니다.'],
    'k 를 0 부터 n - 1 까지 돌며 `mask & (1 << k)` 를 봅니다. 0 이 아니면 k번 비트가 1 이라는 뜻이니 `names[k]` 를 담으세요.',
    r'''
def solution(names):
    n = len(names)
    answer = []
    for mask in range(1 << n):         # 0 부터 2ⁿ - 1 까지
        picked = []
        #< mask 에서 켜진 비트의 항목을 picked 에 담기
        for k in range(n):
            if mask & (1 << k):
                picked.append(names[k])
        #>
        answer.append(picked)
    return answer
''', r'''
조합이 2ⁿ 개이고 조합마다 n 번 보므로 O(n x 2ⁿ). n 이 20 이면 약 2천만 번, 30 이면 300억 번이라 못 쓴다
''',
    gen=r'''
def cases():
    return ['a\n', 'b a\n', 'x y z w\n', ' '.join('k%d' % i for i in range(10)) + '\n']
''',
    read='(t,)', show='"\\n".join(" ".join(x) or "-" for x in r)', big=False,
    brute=r'''
import sys
a = sys.stdin.read().split()
if a:
    s = [[]]
    for x in a: s += [t + [x] for t in s]
    for t in s: print(' '.join(t) or '-')
''')

if __name__ == '__main__':
    preview(b)
