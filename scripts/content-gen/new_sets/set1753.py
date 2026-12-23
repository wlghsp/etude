import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1753: 알고리즘 단원 203(비트 연산과 비트마스크) 코드 편집기 실습 3개. 이론은 1319.
# 겹침: 1311 등 기존 실습에 비트 기법은 없다. disk_sums 는 부분합을 큰 정수 하나의 시프트로 구하고, 배낭 DP(단원 210)는 최댓값·경로 쪽이다.
b = SetBuilder(1753, '비트로 풀기: 서로 다른 설정 비트의 합, 디스크 조합 용량, 권한 마스크 질문',
               '파이썬 solution 함수를 써서 정수의 비트를 집합처럼 다룹니다. 서버 설정 플래그가 서로 얼마나 다른지 모든 쌍의 합을 비트 자리마다 세고, 디스크 조합으로 만들 수 있는 용량을 큰 정수 하나의 시프트로 구하고, 필요한 권한을 모두 가진 사용자 수를 마스크마다 미리 세어 바로 답합니다.',
               'linux', '알고리즘', 203, 203, '🔢',
               [{"title": "Python 문서: 정수의 비트 연산", "url": "https://docs.python.org/3/library/stdtypes.html#bitwise-operations-on-integer-types"}], 1753)
b.use_case = '플래그·권한·기능 조합을 비트로 묶어, 수십만 대나 수십만 명을 조건마다 다시 훑지 않고 셀 수 있어요.'

fn(b, 'flag_diff', '서버 설정이 서로 얼마나 다른가', 'flags',
    r'''
서버마다 기능 플래그 30개를 정수 하나로 적어 `flags` 에 담았습니다. 두 서버의 **다름**은 서로 다른 비트의 수입니다. 예를 들어 5(101)와 6(110)의 다름은 2 입니다.

모든 서버 쌍의 다름을 더한 값을 반환하세요. 같은 두 서버는 한 번만 셉니다.
''', r'''
1 ≤ `flags` 의 길이 ≤ 100,000
0 ≤ 값 < 2³⁰
''',
    [([5, 6, 5, 0],),
     ([7, 7],)],
    ['5 = 101, 6 = 110, 0 = 000 입니다.\n\n- 0번 비트: 1 이 두 대, 0 이 두 대라 다른 쌍은 2 × 2 = 4\n- 1번 비트: 1 × 3 = 3\n- 2번 비트: 3 × 1 = 3\n\n합은 **10** 입니다.',
     '값이 같으니 다른 비트가 없어 **0** 입니다.'],
    '두 서버씩 XOR 하면 n² 쌍입니다. 비트 자리 하나만 떼어 보세요. 그 자리가 1 인 서버가 c 대면, 그 자리에서 다른 쌍은 정확히 c × (n − c) 개입니다. 30자리를 따로 세어 더합니다.',
    r'''
def solution(flags):
    n = len(flags)
    total = 0
    for bit in range(30):
        m = 1 << bit
        ones = sum(1 for x in flags if x & m)
        total += ones * (n - ones)      # 이 비트가 서로 다른 쌍의 수
    return total
''', r'''
비트 30자리 × 서버 n 대: O(30n). 비트끼리는 서로 영향을 주지 않아 따로 세어 더할 수 있다
XOR 의 켜진 비트 수(bin(x ^ y).count("1"))로 쌍마다 구하면 O(n²)
''',
    gen=r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([7]), f([3, 3, 3]), f([0, (1 << 30) - 1]), f([1 << 29, 0, 0]), f([1, 2])] + [f([r.randrange(1 << k) for _ in range(n)]) for n, k in ((5, 3), (40, 30), (300, 12), (700, 30))]
def big():
    r = random.Random(2)
    return f'100000\n{" ".join(str(r.randrange(1 << 30) & r.randrange(1 << 30)) for _ in range(100000))}\n'
''',
    read='(I(t[1:]),)', show='str(r)',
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
            a, c = d[1:], [0] * 30
            for i in range(len(a)):
                for j in range(i):
                    x = a[i] ^ a[j]
                    while x: c[(x & -x).bit_length() - 1] += 1; x &= x - 1
            print('total', sum(c)); print('noisy', c.index(max(c)) if max(c) else 'none')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'disk_sums', '디스크 조합으로 만들 수 있는 용량', 'disks, wants',
    r'''
남는 디스크들의 용량이 `disks` 에 있습니다. 이 중 몇 개를 골라(각각 많아야 한 번) 볼륨 하나로 묶습니다.

`wants` 의 용량마다, 만들 수 있는 용량 중 원하는 용량 **이상인 가장 작은 값**을 구해 차례로 담아 반환하세요. 없으면 `-1` 입니다.
''', r'''
1 ≤ `disks` 의 길이 ≤ 500, 용량의 합 ≤ 3,000,000
1 ≤ `wants` 의 길이 ≤ 3,000
''',
    [([500, 250, 1000, 250], [600, 750, 2001]),
     ([3, 5], [1, 4, 6])],
    ['만들 수 있는 용량은 250 부터 2000 까지 250 간격입니다.\n\n- 600 이상에서 가장 작은 것은 `750` (500 + 250)\n- 750 은 딱 맞아 750\n- 모두 합쳐도 2000 이라 2001 은 `-1`',
     '만들 수 있는 용량은 3, 5, 8 입니다. 1 이상은 `3`, 4 이상은 `5`, 6 이상은 `8` 입니다.'],
    '정수 `s` 의 v 번 비트가 1 이면 "합 v 를 만들 수 있다" 로 약속하고 1 에서 시작합니다. 디스크 w 마다 `s |= s << w` 한 줄이면 됩니다. 질문 t 는 `s >> t` 에서 가장 낮은 1 비트를 보면 되지만 질문마다 하면 느리니, 만들 수 있는 합을 한 번 뽑아 정렬된 목록으로 두고 이진 탐색하세요.',
    r'''
from bisect import bisect_left

def solution(disks, wants):
    s = 1                                  # v번 비트가 1 이면 합 v 를 만들 수 있다
    for w in disks:
        s |= s << w
    bits = bin(s)[:1:-1]                   # 0번 비트부터 읽도록 뒤집은 글자열
    sums, at = [], bits.find('1')
    while at >= 0:
        sums.append(at)
        at = bits.find('1', at + 1)
    answer = []
    for t in wants:
        i = bisect_left(sums, t)
        answer.append(sums[i] if i < len(sums) else -1)
    return answer
''', r'''
시프트와 OR 한 번이 합 전체를 한꺼번에 옮긴다. 디스크 n 개 × (합의 최댓값 ÷ 기계 단위)라 집합에 합을 하나씩 넣는 것보다 훨씬 빠르다
어떤 디스크를 골랐는지까지 필요하면 합마다 마지막에 쓴 디스크를 적는 동적 계획법이 필요하다
''',
    gen=r'''
def gen(r, n, q, hi):
    a = [r.randint(1, hi) for _ in range(n)]
    return f'{n} {q}\n{" ".join(map(str, a))}\n{" ".join(str(r.randint(1, sum(a) + 3)) for _ in range(q))}\n'
def cases():
    r = random.Random(3)
    return ['1 3\n5\n5 4 6\n', '3 2\n2 2 2\n3 6\n', '2 3\n100 1\n2 101 102\n', gen(r, 6, 20, 30), gen(r, 12, 60, 1000), gen(r, 40, 100, 50), gen(r, 10, 50, 20000)]
def big(): return gen(random.Random(4), 500, 3000, 9000)
''',
    read='(I(t[2:2 + int(t[0])]), I(t[2 + int(t[0]):]))', show='"\\n".join(map(str, r))',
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
            n, q = d[:2]; s = {0}
            for w in d[2:2 + n]: s |= {x + w for x in s}
            for t in d[2 + n:]: print(min((x for x in s if x >= t), default='none'))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('none', '-1')
''')

fn(b, 'perm_mask', '필요한 권한을 모두 가진 사용자 수', 'users, menus',
    r'''
권한이 16가지(0~15번 비트)이고, `users` 에는 사용자마다 가진 권한이, `menus` 에는 메뉴마다 필요한 권한이 정수로 적혀 있습니다.

메뉴마다 필요한 권한을 **빠짐없이 가진 사용자 수**를 구해 차례로 담아 반환하세요.
''', r'''
1 ≤ `users`, `menus` 의 길이 ≤ 100,000
0 ≤ 값 ≤ 65,535
''',
    [([7, 5, 1, 12, 15], [5, 0, 8]),
     ([2], [1])],
    ['- 5(101)를 모두 가진 사람은 7, 5, 15 로 `3` 명\n- 0 은 필요한 권한이 없어 모두 `5` 명\n- 8(1000)은 12 와 15 로 `2` 명',
     '2 는 1번 비트만 있어 0번 권한이 없습니다. `0` 명입니다.'],
    '먼저 권한 값마다 사용자가 몇 명인지 셉니다(칸 65536개). 그다음 비트를 하나씩 보며, 그 비트가 **꺼진** 칸에 **켜진** 칸의 수를 더하세요. 16번 되풀이하면 칸 m 에는 "m 을 포함하는 모든 권한" 의 사용자 수가 모입니다. 비트마다 한 번씩만 더해서 같은 사용자를 두 번 세지 않습니다.',
    r'''
def solution(users, menus):
    count = [0] * 65536
    for x in users:
        count[x] += 1
    for bit in range(16):
        m = 1 << bit
        for block in range(0, 65536, m * 2):       # 이 비트가 꺼진 칸 m 개 묶음
            for i in range(block, block + m):
                count[i] += count[i + m]           # 켜진 칸의 사용자도 포함된다
    return [count[need] for need in menus]
''', r'''
비트 16 × 칸 65536 번 더해 모든 답을 미리 구한다(포함하는 집합의 합, SOS DP). 질문은 O(1)
한 비트씩 누적하는 것은 16차원 누적 합과 같다. 비트마다 따로 돌아야 중복해서 세지 않는다
''',
    gen=r'''
def gen(r, n, q, k):
    f = lambda c: ' '.join(str(r.randrange(1 << k)) for _ in range(c))
    return f'{n} {q}\n{f(n)}\n' + ' '.join(str(r.randrange(1 << k) & r.randrange(1 << k)) for _ in range(q)) + '\n'
def cases():
    r = random.Random(5)
    return ['1 2\n0\n0 1\n', '2 3\n65535 32768\n65535 32768 0\n', gen(r, 10, 8, 3), gen(r, 200, 100, 8), gen(r, 1000, 300, 16)]
def big(): return gen(random.Random(6), 100000, 100000, 16)
''',
    read='(I(t[2:2 + int(t[0])]), I(t[2 + int(t[0]):]))', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; u = d[2:2 + n]
    for need in d[2 + n:]: print(sum(1 for x in u if x & need == need))
''')

if __name__ == '__main__':
    preview(b)
