import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1783: 알고리즘 단원 203(비트 연산과 비트마스크) 대표 유형. 1338 뒤, 1753 앞.
b = SetBuilder(1783, '비트 대표 유형: 한 비트씩 바뀌는 번호, 세 번씩 나온 것 빼기, 구간 XOR, 겹치지 않는 두 팀',
               '비트의 성질 하나를 알아채면 짧게 끝나는 문제들입니다. 이웃한 번호가 한 비트만 다른 그레이 코드, 비트마다 세어 혼자 나온 번호 찾기, XOR 로 만드는 누적 표, 집합을 정수로 바꿔 겹침을 한 번에 보기입니다.',
               'linux', '알고리즘', 203, 203, '🎚️',
               [{"title": "Wikipedia: Gray code", "url": "https://en.wikipedia.org/wiki/Gray_code"},
                {"title": "Python wiki: BitManipulation", "url": "https://wiki.python.org/moin/BitManipulation"}], 1783)
b.use_case = '권한·상태·가진 기술처럼 있고 없음을 다루는 자료를 정수 하나로 줄여, 비교를 한 번에 끝내는 코드를 쓸 수 있어요.'

b.choice('XOR 로 되돌리기',
         '블록 A, B, C 를 디스크 세 개에 두고 네 번째에는 `P = A ^ B ^ C` 를 둡니다. B 가 든 디스크가 고장 났습니다. B 를 어떻게 되살릴까요?',
         '같은 값을 두 번 XOR 하면 0 이 되고, 0 과 XOR 하면 그대로입니다.',
         ['A ^ C ^ P', 'A & C & P', 'P - A - C', 'A | C | P'], 0,
         '`A ^ C ^ (A ^ B ^ C)` 에서 A 와 C 가 두 번씩 나와 사라지고 B 만 남습니다. RAID 5 의 패리티가 이 원리입니다. 뺄셈은 자리올림이 있어 맞지 않습니다. 같은 성질로 "구간의 XOR" 도 두 누적 XOR 를 다시 XOR 해서 구합니다.')
b.choice('겹치는지 한 번에 보기',
         '팀마다 가진 기술을 비트로 적은 정수 `a` 와 `b` 가 있습니다. 두 팀이 **함께 가진 기술이 하나도 없는지** 확인하는 식은 무엇인가요?',
         '둘 다 1 인 자리만 남기는 연산이 있습니다.',
         ['(a & b) == 0', '(a ^ b) == 0', '(a | b) == 0', '(a + b) == 0'], 0,
         '`&` 는 둘 다 켜진 비트만 남기니 0 이면 겹치는 것이 없습니다. XOR 가 0 이면 두 집합이 **똑같다**는 뜻입니다. 파이썬에서는 `&` 가 `==` 보다 먼저 계산되지만 C 나 자바에서는 반대라, 괄호를 늘 치는 것이 안전합니다.')
b.fill('부분집합을 정수로',
       '기술 이름마다 비트 자리를 하나씩 주고, 팀이 가진 기술을 정수 하나로 만듭니다. `bit` 은 이름에서 자리 번호를 주는 딕셔너리입니다. 빈칸을 채우세요.',
       '이미 켜진 비트는 그대로 두고 새 비트만 켜야 합니다.',
       'mask = 0\nfor name in skills:\n    mask {0} 1 {1} bit[name]',
       ['|=', '<<', '&=', '>>', '^='], [0, 1],
       '`1 << 자리` 는 그 자리만 켠 수이고, `|=` 로 켭니다. `^=` 를 쓰면 같은 기술이 두 번 적혔을 때 도로 꺼져 버립니다. `+=` 도 두 번 적히면 옆 자리로 넘쳐 틀립니다.')

jfn(b, 'gray_order', '한 번에 한 비트만 바꾸며 모두 시험하기', 'n',
    r'''
스위치 `n` 개의 모든 켜짐 조합을 시험합니다. 한 번 넘어갈 때마다 **스위치 하나만** 바뀌게 하려고 다음 규칙으로 순서를 만듭니다.

- 스위치가 0개면 순서는 `[0]` 입니다.
- k 개의 순서가 있으면, 그 순서를 그대로 적고, 이어서 **그 순서를 거꾸로** 적되 k 번 비트(값 2^k)를 켭니다. 이것이 k + 1 개의 순서입니다.

`n` 개일 때의 순서를 정수 리스트로 반환하세요.
''', r'''
0 ≤ `n` ≤ 16
''',
    [(2,),
     (0,)],
    ['1개의 순서는 `0`, `1` 입니다. 거꾸로 적은 1, 0 에 2 를 켜서 `3`, `2` 를 붙입니다. 이진수로 00, 01, 11, 10 입니다.',
     '스위치가 없으면 조합은 `0` 하나입니다.'],
    '규칙을 그대로 반복문으로 옮기면 됩니다. `order` 에 `[x + 2^k for x in 거꾸로 된 order]` 를 붙이기를 n 번 하세요.',
    r'''
def solution(n):
    order = [0]
    for k in range(n):
        order += [x | 1 << k for x in reversed(order)]
    return order
''', r'''
조합이 2^n 개이니 O(2^n)
i 번째 값은 i ^ (i >> 1) 로 바로 구할 수도 있다. 이렇게 이웃끼리 한 비트만 다른 번호를 그레이 코드라 한다
''',
    r'''
def args(r): return [(1,), (3,), (4,), (7,), (16,)]
''', r'''
def slow(n): return [i ^ i >> 1 for i in range(2 ** n)]
''')

jfn(b, 'single_of_three', '세 번씩 찍힌 번호 사이의 하나', 'ids',
    r'''
모든 요청 번호가 서버 세 대에 한 번씩, 모두 **세 번** 찍혀야 합니다. 그런데 번호 하나만 **한 번** 찍혔습니다. 번호는 `ids` 에 뒤섞여 있습니다.

한 번만 찍힌 번호를 반환하세요.
''', r'''
1 ≤ `ids` 의 길이 ≤ 30,001 (3의 배수 + 1)
0 ≤ 번호 < 2^31
''',
    [([5, 9, 5, 5],),
     ([0, 7, 7, 7],)],
    ['5 는 세 번, `9` 는 한 번입니다. 비트로 보면 5 는 101, 9 는 1001 이라 켜진 수가 자리마다 4, 0, 3, 1 이고, 3 으로 나눈 나머지 1, 0, 0, 1 이 9 입니다.',
     '`0` 이 한 번 찍혔습니다. 켜진 비트가 하나도 남지 않습니다.'],
    '딕셔너리로 세어도 풀립니다. 비트로도 풀어 보세요. 자리마다 켜진 수를 세면, 세 번씩 찍힌 번호는 늘 3의 배수를 더합니다. 그래서 **3 으로 나눈 나머지**가 남은 번호의 비트입니다. 두 번씩 찍혔다면 XOR 하나로 끝났을 문제입니다.',
    r'''
def solution(ids):
    answer = 0
    for k in range(31):
        ones = sum(x >> k & 1 for x in ids)   # k 번 비트가 켜진 수
        if ones % 3:
            answer |= 1 << k
    return answer
''', r'''
O(31 x n) 시간에 메모리는 정수 몇 개뿐이다. 딕셔너리는 빠르지만 번호 수만큼 메모리를 쓴다
m 번씩 찍힌 경우에도 3 을 m 으로 바꾸면 그대로 된다
''',
    r'''
def args(r):
    out = [([3],), ([2 ** 31 - 1, 1, 1, 1],), ([1, 1, 1, 2 ** 30],)]
    for n, h in ((2, 9), (5, 30), (100, 1000), (10000, 2 ** 31 - 1)):
        s = r.sample(range(h), n + 1); a = s[:-1] * 3 + [s[-1]]; r.shuffle(a); out.append((a,))
    return out
''', r'''
from collections import Counter
def slow(a): return next(x for x, c in Counter(a).items() if c == 1)
''')

b.choice('모두 XOR 하면 남는 것',
         '0 부터 1,000,003 까지의 정수를 **모두 XOR** 하면 얼마일까요? 계산하지 말고 네 개씩 묶어 생각해 보세요: `0^1^2^3`, `4^5^6^7`, …',
         '0 ^ 1 = 1, 2 ^ 3 = 1 입니다. 4 ^ 5 와 6 ^ 7 은요?',
         ['0', '1,000,003', '1', '1,000,004'], 0,
         '짝수와 바로 다음 홀수는 맨 끝 비트만 달라 XOR 하면 늘 1 입니다. 그런 쌍이 둘이면 1 ^ 1 = 0 이라, 네 개 묶음은 모두 0 이 됩니다. 0 ~ 1,000,003 은 1,000,004개로 네 개씩 딱 나누어떨어지니 0 입니다. XOR 100만 번을 묶음 하나로 줄인 셈입니다. 반복문을 쓰기 전에 **작은 경우를 몇 개 적어 보면** 이런 되풀이가 보일 때가 많습니다.')

jfn(b, 'xor_ranges', '구간의 XOR 를 바로 답하기', 'blocks, queries',
    r'''
디스크 블록의 값이 `blocks` 에 있습니다. 질문 `[from, to]` 마다 from 부터 to 까지(둘 다 포함) 블록을 **모두 XOR 한 값**을 담은 리스트를 반환하세요.
''', r'''
1 ≤ `blocks` 의 길이 ≤ 50,000
1 ≤ `queries` 의 길이 ≤ 50,000
0 ≤ 값 < 2^30
''',
    [([1, 3, 4, 8], [[0, 1], [1, 2], [0, 3]]),
     ([5, 5], [[0, 1], [1, 1]])],
    ['- 1 ^ 3 = `2`\n- 3 ^ 4 = `7`\n- 1 ^ 3 ^ 4 ^ 8 = `14`',
     '같은 값끼리 지워져 `0`, 하나만 보면 `5` 입니다.'],
    '누적 합과 똑같습니다. 앞에서부터 XOR 한 표를 만들면, 구간의 앞쪽이 두 번 들어간 `p[to + 1] ^ p[from]` 에서 앞쪽은 지워지고 구간만 남습니다. 빼는 연산이 XOR 자신인 셈입니다.',
    r'''
def solution(blocks, queries):
    p = [0]                              # p[i]: 앞에서 i 개를 XOR 한 값
    for x in blocks:
        p.append(p[-1] ^ x)
    return [p[z + 1] ^ p[a] for a, z in queries]
''', r'''
O(n + 질문 수). 합, XOR 처럼 "되돌릴 수 있는" 연산이면 누적 표로 구간을 답할 수 있다. 최댓값은 되돌릴 수 없어 안 된다
''',
    r'''
def args(r):
    f = lambda n, m: ([r.randrange(2 ** 30) for _ in range(n)], [sorted((r.randrange(n), r.randrange(n))) for _ in range(m)])
    return [([7], [[0, 0]]), f(4, 6), f(30, 50), f(500, 500)]
''', r'''
def slow(b, q):
    out = []
    for a, z in q:
        x = 0
        for i in range(a, z + 1): x ^= b[i]
        out.append(x)
    return out
''', r'''
def big_args(r): return ([r.randrange(2 ** 30) for _ in range(50000)], [[r.randrange(20000), r.randrange(30000, 50000)] for _ in range(50000)])
''')

b.choice('팀이 10만 개라도',
         '기술이 **10가지**뿐인 회사에 팀이 **10만 개** 있습니다. 팀마다 가진 기술을 비트로 적고, 똑같은 조합은 점수가 가장 큰 팀 하나만 남겼습니다. 많아야 몇 팀이 남을까요?',
         '기술마다 있거나 없거나 둘 중 하나입니다.',
         ['1,024팀', '100팀', '10만 팀', '20팀'], 0,
         '조합은 2의 10제곱 = 1,024가지뿐이라 팀이 아무리 많아도 그만큼만 남습니다. 모든 쌍을 보는 일이 약 50억 쌍에서 약 52만 쌍으로 줄어듭니다. **개수가 커도 종류가 적으면** 종류로 묶는 것이 먼저입니다. 다만 기술이 26가지면 조합이 6,700만 가지라 이 방법만으로는 줄어든다고 장담할 수 없습니다.')

jfn(b, 'disjoint_teams', '기술이 겹치지 않는 가장 센 두 팀', 'teams',
    r'''
팀마다 `[가진 기술, 점수]` 가 `teams` 에 있습니다. 가진 기술은 소문자를 이어 적은 글자열이고, 글자 하나가 기술 하나입니다. 같은 글자가 두 번 적혀 있기도 합니다.

**함께 가진 기술이 하나도 없는** 두 팀을 골라 점수 합을 가장 크게 하려 합니다. 그 최댓값을 반환하세요. 그런 두 팀이 없으면 `-1` 입니다.
''', r'''
1 ≤ `teams` 의 길이 ≤ 2,500
1 ≤ 기술 글자열의 길이 ≤ 100
0 ≤ 점수 ≤ 1,000,000
''',
    [([['ab', 5], ['bc', 9], ['de', 4], ['aa', 6]],),
     ([['ab', 3], ['b', 8]],)],
    ['`bc`(9) 와 `aa`(6) 는 겹치는 기술이 없어 `15` 입니다. `ab` 는 둘 다와 겹칩니다.',
     '둘 다 b 를 가져 `-1` 입니다.'],
    '모든 두 팀을 보는 것은 약 300만 쌍이라 괜찮지만, 쌍마다 글자를 견주면 느립니다. 팀마다 가진 기술을 **26비트 정수**로 한 번만 바꿔 두면, 쌍마다 `&` 한 번으로 끝납니다. 가진 기술이 똑같은 팀은 점수가 큰 것만 남겨도 됩니다.',
    r'''
def solution(teams):
    best = {}                            # 기술 비트 -> 가장 큰 점수
    for skills, score in teams:
        mask = 0
        for c in skills:
            mask |= 1 << ord(c) - ord('a')
        best[mask] = max(best.get(mask, 0), score)
    items = sorted(best.items(), key=lambda x: -x[1])
    answer = -1
    for i, (a, x) in enumerate(items):
        if 2 * x <= answer:              # 뒤의 팀은 점수가 더 작다
            break
        for b, y in items[i + 1:]:
            if x + y <= answer:
                break
            if a & b == 0:
                answer = x + y
    return answer
''', r'''
글자를 비트로 바꾸는 데 전체 글자 수만큼, 견주기는 쌍마다 한 번
점수가 큰 팀부터 보면 더 좋아질 수 없는 순간 멈출 수 있다
''',
    r'''
def mk(r, n, abc, k): return ([[''.join(r.choice(abc) for _ in range(r.randint(1, k))), r.randint(0, 50)] for _ in range(n)],)
def args(r): return [([['a', 1]],), ([['a', 0], ['b', 0]],), ([['aab', 7], ['c', 1], ['ab', 9]],), mk(r, 6, 'abcd', 3), mk(r, 15, 'abcdef', 5), mk(r, 60, 'abcdefgh', 6), mk(r, 200, 'abcdefghijklmnopqrstuvwxyz', 20)]
''', r'''
def slow(t):
    best = -1
    for i in range(len(t)):
        for j in range(i):
            hit = False
            for c in t[i][0]:
                for d in t[j][0]:
                    if c == d: hit = True
            if not hit: best = max(best, t[i][1] + t[j][1])
    return best
''', r'''
def big_args(r):
    # n 을 함께 가진 팀이 대부분이고, 몇 팀만 겹치지 않는다
    rest = 'abcdefghijklmopqrstuvwxyz'
    return ([[''.join(r.choices(r.sample(rest, 9), k=99)) + 'n', r.randint(0, 10 ** 6)] for i in range(2490)] + [[r.choice(rest) * 99, r.randint(0, 1000)] for _ in range(10)],)
''')

if __name__ == '__main__':
    preview(b)
