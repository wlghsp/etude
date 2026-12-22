import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1753: 알고리즘 단원 203(비트 연산과 비트마스크) 코드 편집기 실습 3개. 이론은 1319.
# 겹침: 1311 등 기존 실습에 비트 기법은 없다. disk_sums 는 부분합을 큰 정수 하나의 시프트로 구하고, 배낭 DP(단원 210)는 최댓값·경로 쪽이다.
b = SetBuilder(1753, '비트로 풀기: 서로 다른 설정 비트의 합, 디스크 조합 용량, 권한 마스크 질문',
               '편집기에 파이썬 코드를 써서 정수의 비트를 집합처럼 다룹니다. 서버 설정 플래그가 서로 얼마나 다른지 모든 쌍의 합을 비트 자리마다 세고, 디스크 조합으로 만들 수 있는 용량을 큰 정수 하나의 시프트로 구하고, 필요한 권한을 모두 가진 사용자 수를 마스크마다 미리 세어 바로 답합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 203, 203, '🔢',
               [{"title": "Python 문서: 정수의 비트 연산", "url": "https://docs.python.org/3/library/stdtypes.html#bitwise-operations-on-integer-types"}], 1753)
b.use_case = '플래그·권한·기능 조합을 비트로 묶어, 수십만 대나 수십만 명을 조건마다 다시 훑지 않고 셀 수 있어요.'

lab(b, chk, 'flag_diff', '서버 설정이 서로 얼마나 다른가',
    '서버마다 기능 플래그 30개를 정수 하나(0 이상 2³⁰ 미만)로 적었습니다. 두 서버의 **다름**은 값이 서로 다른 비트의 수입니다(예: 5 = 101, 6 = 110 이면 2).\n\n'
    '입력 첫 줄은 서버 수 `n`, 둘째 줄은 정수 n 개입니다. 두 줄을 출력하세요.\n\n- `total S`: 모든 서버 쌍(순서 없음)의 다름을 더한 값\n- `noisy B`: 그 합에 가장 크게 보탠 비트의 번호(가장 낮은 비트가 0번). 같으면 작은 번호, 합이 0 이면 `noisy none`'
    '\n\n입력 크기: n ≤ 100,000',
    '두 서버씩 XOR 하면 n² 쌍입니다. 비트 자리 하나만 떼어 보세요. 그 자리가 1 인 서버가 c 대면, 그 자리에서 다른 쌍은 정확히 c × (n − c) 개입니다. 30자리를 따로 세어 더합니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, a = data[0], data[1:]
    total, best, noisy = 0, 0, 'none'
    for bit in range(30):
        m = 1 << bit
        ones = sum(1 for x in a if x & m)
        pairs = ones * (n - ones)
        total += pairs
        if pairs > best:
            best, noisy = pairs, bit
    print('total', total)
    print('noisy', noisy)

main()
''',
    '비트 30자리 × 서버 n 대: O(30n). 비트끼리는 서로 영향을 주지 않아 따로 세어 더할 수 있다\nXOR 의 켜진 비트 수(bin(x ^ y).count("1"))로 쌍마다 구하면 O(n²)',
    '4\n5 6 5 0\n',
    r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([7]), f([3, 3, 3]), f([0, (1 << 30) - 1]), f([1 << 29, 0, 0]), f([1, 2])] + [f([r.randrange(1 << k) for _ in range(n)]) for n, k in ((5, 3), (40, 30), (300, 12), (700, 30))]
def big():
    r = random.Random(2)
    return f'100000\n{" ".join(str(r.randrange(1 << 30) & r.randrange(1 << 30)) for _ in range(100000))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    a, c = d[1:], [0] * 30
    for i in range(len(a)):
        for j in range(i):
            x = a[i] ^ a[j]
            while x: c[(x & -x).bit_length() - 1] += 1; x &= x - 1
    print('total', sum(c)); print('noisy', c.index(max(c)) if max(c) else 'none')
''', why='5=101, 6=110, 5=101, 0=000 입니다. 0번 비트는 2×2, 1번은 1×3, 2번은 3×1 쌍이 달라 합이 10 입니다')

lab(b, chk, 'disk_sums', '디스크 조합으로 만들 수 있는 용량',
    '남는 디스크들을 골라(각각 많아야 한 번) 볼륨 하나로 묶습니다. 원하는 용량마다 **딱 맞거나, 넘는 것 중 가장 작은** 조합 용량을 알려 줍니다.\n\n'
    '입력 첫 줄은 디스크 수 `n` 과 질문 수 `q`, 둘째 줄은 디스크 용량 n 개(1 이상), 셋째 줄은 원하는 용량 q 개(1 이상)입니다. 질문마다 만들 수 있는 용량 중 원하는 용량 **이상인 가장 작은 값**을 한 줄씩 출력하세요. 없으면 `none` 입니다. 용량의 합은 300만을 넘지 않습니다.'
    '\n\n입력 크기: n ≤ 500, q ≤ 3,000',
    '정수 `s` 의 v 번 비트가 1 이면 "합 v 를 만들 수 있다" 로 약속하고 1 에서 시작합니다. 디스크 w 마다 `s |= s << w` 한 줄이면 됩니다. 질문 t 는 `s >> t` 에서 가장 낮은 1 비트를 보면 되지만 질문마다 하면 느리니, 만들 수 있는 합을 한 번 뽑아 정렬된 목록으로 두고 이진 탐색하세요.',
    r'''
import sys
from bisect import bisect_left

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    disks, want = data[2:2 + n], data[2 + n:]
    s = 1
    for w in disks:
        s |= s << w
    bits = bin(s)[:1:-1]                   # 0번 비트부터 읽도록 뒤집은 글자열
    sums, at = [], bits.find('1')
    while at >= 0:
        sums.append(at)
        at = bits.find('1', at + 1)
    for t in want:
        i = bisect_left(sums, t)
        print(sums[i] if i < len(sums) else 'none')

main()
''',
    '시프트와 OR 한 번이 합 전체를 한꺼번에 옮긴다. 디스크 n 개 × (합의 최댓값 ÷ 기계 단위)라 집합에 합을 하나씩 넣는 것보다 훨씬 빠르다\n어떤 디스크를 골랐는지까지 필요하면 합마다 마지막에 쓴 디스크를 적는 동적 계획법이 필요하다',
    '4 5\n500 250 1000 250\n600 750 1 1800 2001\n',
    r'''
def gen(r, n, q, hi):
    a = [r.randint(1, hi) for _ in range(n)]
    return f'{n} {q}\n{" ".join(map(str, a))}\n{" ".join(str(r.randint(1, sum(a) + 3)) for _ in range(q))}\n'
def cases():
    r = random.Random(3)
    return ['1 3\n5\n5 4 6\n', '3 2\n2 2 2\n3 6\n', '2 3\n100 1\n2 101 102\n', gen(r, 6, 20, 30), gen(r, 12, 60, 1000), gen(r, 40, 100, 50), gen(r, 10, 50, 20000)]
def big(): return gen(random.Random(4), 500, 3000, 9000)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; s = {0}
    for w in d[2:2 + n]: s |= {x + w for x in s}
    for t in d[2 + n:]: print(min((x for x in s if x >= t), default='none'))
''', why='만들 수 있는 용량은 0, 250, 500, 750, 1000, 1250, 1500, 1750, 2000 입니다')

lab(b, chk, 'perm_mask', '필요한 권한을 모두 가진 사용자 수',
    '권한이 16가지(0~15번 비트)이고, 사용자마다 가진 권한을 정수 하나로 적었습니다. 메뉴마다 필요한 권한도 정수 하나입니다.\n\n'
    '입력 첫 줄은 사용자 수 `n` 과 메뉴 수 `q`, 둘째 줄은 사용자 권한 n 개, 셋째 줄은 메뉴의 필요 권한 q 개입니다(모두 0 이상 65535 이하). 메뉴마다 필요한 권한을 **빠짐없이 가진** 사용자 수를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n, q ≤ 100,000',
    '먼저 권한 값마다 사용자가 몇 명인지 셉니다(칸 65536개). 그다음 비트를 하나씩 보며, 그 비트가 **꺼진** 칸에 **켜진** 칸의 수를 더하세요. 16번 되풀이하면 칸 m 에는 "m 을 포함하는 모든 권한" 의 사용자 수가 모입니다. 비트마다 한 번씩만 더해서 같은 사용자를 두 번 세지 않습니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    count = [0] * 65536
    for x in data[2:2 + n]:
        count[x] += 1
    for bit in range(16):
        m = 1 << bit
        for block in range(0, 65536, m * 2):       # 이 비트가 꺼진 칸 m 개 묶음
            for i in range(block, block + m):
                count[i] += count[i + m]
    print('\n'.join(str(count[need]) for need in data[2 + n:]))

main()
''',
    '비트 16 × 칸 65536 번 더해 모든 답을 미리 구한다(포함하는 집합의 합, SOS DP). 질문은 O(1)\n한 비트씩 누적하는 것은 16차원 누적 합과 같다. 비트마다 따로 돌아야 중복해서 세지 않는다',
    '5 4\n7 5 1 12 15\n5 4 0 8\n',
    r'''
def gen(r, n, q, k):
    f = lambda c: ' '.join(str(r.randrange(1 << k)) for _ in range(c))
    return f'{n} {q}\n{f(n)}\n' + ' '.join(str(r.randrange(1 << k) & r.randrange(1 << k)) for _ in range(q)) + '\n'
def cases():
    r = random.Random(5)
    return ['1 2\n0\n0 1\n', '2 3\n65535 32768\n65535 32768 0\n', gen(r, 10, 8, 3), gen(r, 200, 100, 8), gen(r, 1000, 300, 16)]
def big(): return gen(random.Random(6), 100000, 100000, 16)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; u = d[2:2 + n]
    for need in d[2 + n:]: print(sum(1 for x in u if x & need == need))
''', why='5(101)를 모두 가진 사람은 7, 5, 15 세 명이고, 0 은 아무 권한도 필요 없어 모두입니다')

if __name__ == '__main__':
    preview(b)
