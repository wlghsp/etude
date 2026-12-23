import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1755: 알고리즘 단원 205(완전 탐색과 백트래킹) 코드 편집기 실습 3개. 이론은 1321.
# 겹침: 1172 budget_pairs(두 값 조합)·1309(네 단계에서 하나씩)와 달리 여기는 임의 개수를 고르는 탐색이다. 1753 disk_sums 는 가능한 합만, 여기 exact_sets 는 조합 자체를 모두 낸다.
b = SetBuilder(1755, '백트래킹으로 풀기: 규칙을 지키는 당번표, 합이 딱 맞는 조합 전부, 반씩 나눠 세기',
               '파이썬 solution 함수를 써서 모든 경우를 똑똑하게 훑습니다. 쉬는 날과 연속 근무 규칙을 지키는 첫 당번표를 되돌아가며 찾고, 합이 딱 맞는 청구 조합을 같은 것 없이 모두 만들고, 서버 40대의 1조 가지 조합을 반씩 나눠 예산 안에 드는 것만 셉니다.',
               'linux', '알고리즘', 205, 205, '🧭',
               [{"title": "Python 문서: itertools", "url": "https://docs.python.org/3/library/itertools.html"},
                {"title": "Wikipedia: Backtracking", "url": "https://en.wikipedia.org/wiki/Backtracking"}], 1755)
b.use_case = '규칙이 얽힌 당번표·배치·조합 찾기를, 안 되는 길을 일찍 접는 코드로 짜서 실제로 끝나게 만들 수 있어요.'

fn(b, 'duty_table', '규칙을 지키는 첫 당번표', 'p, d, m, offs',
    r'''
사람 `p` 명(1번부터)이 `d` 일 동안 하루 한 명씩 당번을 섭니다. 규칙은 세 가지입니다.

- 같은 사람이 이틀 연속 서지 않습니다.
- 한 사람은 많아야 `m` 번 섭니다.
- `offs` 의 `[사람, 날]` 은 그 사람이 쉬는 날입니다. 그날에는 서지 않습니다.

규칙을 모두 지키는 당번표 중 **사전순으로 가장 앞선 것**을 반환하세요. 첫날 번호가 작은 것, 같으면 둘째 날 번호가 작은 것 순입니다. 없으면 빈 리스트입니다.
''', r'''
1 ≤ `p` ≤ 5
1 ≤ `m` ≤ `d` ≤ 40
''',
    [(3, 5, 2, [[1, 1], [2, 3], [3, 5]]),
     (1, 2, 2, [])],
    ['- 1일: 1번이 쉬어 `2`\n- 2일: `1`\n- 3일: 1번은 이틀 연속이고 2번은 쉬는 날이라 `3`\n- 4일: 1번, 5일: 2번',
     '한 명뿐이라 이틀 연속을 피할 수 없어 빈 리스트입니다.'],
    '하루씩 정하며 번호가 작은 사람부터 시험하면 처음 완성된 것이 사전순 첫 번째입니다. 막히면 되돌아갑니다. 규칙은 마지막에 몰아서 보지 말고 **한 명 놓을 때마다** 확인하세요. 그래도 느리면, "남은 날 수 > 남은 근무 가능 횟수의 합" 이나 "앞으로 아무도 설 수 없는 날이 있음" 처럼 가망이 없는 때를 먼저 거르세요. 같은 상황(날, 어제 당번, 남은 횟수들)에서 실패한 적이 있으면 다시 들어가지 않는 것이 가장 큰 가지치기입니다.',
    r'''
def solution(p, d, m, offs):
    off = {(person, day) for person, day in offs}
    can = [[x for x in range(1, p + 1) if (x, day) not in off] for day in range(1, d + 1)]
    left = [m] * (p + 1)
    picked, dead = [], set()

    def go(day, last):
        if day == d:
            return True
        state = (day, last, tuple(left))
        if state in dead:                   # 여기서 실패한 적이 있다
            return False
        for x in can[day]:
            if x != last and left[x]:
                picked.append(x)
                left[x] -= 1
                if go(day + 1, x):
                    return True
                picked.pop()                # 되돌리기
                left[x] += 1
        dead.add(state)
        return False

    return picked if go(0, 0) else []
''', r'''
하루에 한 명씩 정하고, 작은 번호부터 시험하고, 막히면 되돌린다. 처음 완성된 것이 사전순 첫 번째
실패한 상황을 적어 두지 않으면 앞쪽 선택만 다른 같은 막힌 길을 끝없이 다시 들어간다. "답이 상황에만 달려 있다" 는 이 관찰이 동적 계획법으로 이어진다
''',
    gen=r'''
def gen(r, P, D, M, p):
    off = [(a, d) for a in range(1, P + 1) for d in range(1, D + 1) if r.random() < p]
    return f'{P} {D} {M} {len(off)}\n' + ''.join(f'{a} {d}\n' for a, d in off)
def cases():
    r = random.Random(1)
    return ['1 1 1 0\n', '1 2 2 0\n', '2 3 1 0\n', '2 4 2 0\n', '2 2 2 1\n1 1\n', '1 1 1 1\n1 1\n', '2 3 3 2\n1 2\n2 2\n'] + [
        gen(r, *a) for a in ((3, 6, 2, .2), (3, 6, 2, .3), (4, 7, 2, .3), (4, 8, 2, .15), (3, 7, 3, .35), (5, 6, 2, .5), (4, 8, 2, .3), (4, 7, 2, .4))]
def big():
    # 뒤쪽 이틀에 설 수 있는 사람이 5번뿐이라 이틀 연속이 되어 불가능하다. 앞쪽 배치를 모두 되풀이해 보면 끝나지 않는다
    off = [(p, d) for d in (17, 18) for p in range(1, 5)]
    return f'5 18 4 {len(off)}\n' + ''.join(f'{a} {b}\n' for a, b in off)
''',
    read='(int(t[0]), int(t[1]), int(t[2]), [I(t[i:i + 2]) for i in range(4, len(t), 2)])', show='" ".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        from itertools import product
        d = list(map(int, sys.stdin.read().split()))
        if d:
            P, D, M, K = d[:4]; off = set(zip(d[4::2], d[5::2])); ok = None
            for t in product(range(1, P + 1), repeat=D):
                if all(a != b for a, b in zip(t, t[1:])) and all(t.count(p) <= M for p in set(t)) and not any((p, i) in off for i, p in enumerate(t, 1)): ok = t; break
            print(*(ok or ['none']))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('none', '')
''')

fn(b, 'exact_sets', '합이 딱 맞는 청구 조합 전부', 'bills, amount',
    r'''
입금액 `amount` 가 어떤 청구서들을 합친 것인지 찾습니다. 청구 금액 `bills` 에서 몇 개를 골라(각 청구서는 한 번만) 합이 `amount` 와 같은 조합을 **모두** 반환하세요.

- 조합 안의 금액은 작은 것부터 놓습니다.
- 금액이 같은 청구서가 여럿이어도 같은 금액 구성은 한 번만 넣습니다.
- 조합끼리는 앞 금액부터 비교해 작은 것이 먼저입니다. 없으면 빈 리스트입니다.
''', r'''
1 ≤ `bills` 의 길이 ≤ 60, 1 ≤ 각 금액
''',
    [([2, 5, 2, 7, 4, 3], 9),
     ([4, 4], 5)],
    ['- `2` + 2 + `5`: 2 가 두 장이라 가능\n- 2 + `3` + `4`: 어느 2 를 써도 같으니 한 번만\n- 2 + `7`, 4 + 5',
     '4 하나는 모자라고 둘은 넘쳐 빈 리스트입니다.'],
    '금액을 정렬하고 작은 것부터 고르며 들어갑니다. 다음 금액이 남은 금액보다 크면 그 뒤는 볼 필요가 없습니다. 한 자리의 후보를 차례로 볼 때 바로 앞 후보와 금액이 같으면 건너뛰어 같은 조합을 막으세요. 뒤에 남은 금액을 다 더해도 모자라면 그 가지도 접을 수 있습니다(뒤에서부터의 합을 미리 구해 두세요).',
    r'''
def solution(bills, amount):
    a = sorted(bills)
    n = len(a)
    rest = [0] * (n + 1)                     # rest[i]: a[i:] 의 합
    for i in range(n - 1, -1, -1):
        rest[i] = rest[i + 1] + a[i]
    picked, answer = [], []

    def go(start, need):
        if need == 0:
            answer.append(picked[:])
            return
        for i in range(start, n):
            if a[i] > need or rest[i] < need:   # 너무 크거나, 다 더해도 모자람
                break
            if i > start and a[i] == a[i - 1]:  # 같은 자리에서 같은 금액
                continue
            picked.append(a[i])
            go(i + 1, need - a[i])
            picked.pop()

    go(0, amount)
    return answer
''', r'''
정렬 덕에 "너무 큼" 뒤는 모두 접고, 뒤 합 덕에 "다 더해도 모자람" 도 접는다. 조합이 사전순으로 저절로 나온다
다 만들어 놓고 집합으로 중복을 지우면 2^n 가지를 모두 만들게 된다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    f = lambda a, g: f'{len(a)} {g}\n{" ".join(map(str, a))}\n'
    return [f([5], 5), f([5], 4), f([1, 1, 1, 1], 2), f([3, 3, 3], 9), f([10, 2, 9, 1], 11)] + [f(a, sum(a) // d) for a, d in (([r.randint(1, 9) for _ in range(10)], 3), ([r.randint(1, 5) for _ in range(12)], 2), ([r.randint(5, 40) for _ in range(12)], 2), ([r.randint(1, 100) for _ in range(12)], 4))]
def big():
    r = random.Random(3)
    a = sorted(r.sample(range(1000, 9000), 60))
    return f'60 {a[0] + a[7] + a[20]}\n{" ".join(map(str, r.sample(a, 60)))}\n'
''',
    read='(I(t[2:]), int(t[1]))', show='"\\n".join(" ".join(map(str, x)) for x in r)',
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
            n, g = d[:2]; s = set()
            for m in range(1, 1 << n):
                t = [d[2 + i] for i in range(n) if m >> i & 1]
                if sum(t) == g: s.add(tuple(sorted(t)))
            print('\n'.join(' '.join(map(str, t)) for t in sorted(s)) or 'none')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('none', '')
''')

fn(b, 'half_split', '예산 안에 드는 서버 조합 세기', 'costs, budget',
    r'''
서버마다 비용이 `costs` 에 있습니다. 비용의 합이 `budget` **이하**인 서버 조합이 몇 가지인지 반환하세요.

아무것도 고르지 않는 조합(합 0)도 하나로 셉니다. 비용이 같아도 서로 다른 서버면 다른 조합입니다.
''', r'''
1 ≤ `costs` 의 길이 ≤ 36
0 ≤ `budget`
''',
    [([3, 8, 5], 10),
     ([2, 2], 2)],
    ['- 고르지 않음: 0\n- 하나: 3, 8, 5\n- 둘: 3 + 5 = 8 만 가능. 3 + 8 과 8 + 5 는 10 을 넘음\n\n모두 **5** 가지입니다.',
     '고르지 않기, 첫째만, 둘째만으로 **3** 가지입니다.'],
    '2³⁶ 가지를 모두 만들 수는 없습니다. 서버를 반으로 나눠 각각 2¹⁸ 가지 합을 만들고, 한쪽 합 x 마다 다른 쪽에서 `budget - x` 이하인 합이 몇 개인지 세면 됩니다. 양쪽을 정렬해 두고 한쪽은 앞에서, 다른 쪽은 뒤에서 움직이면 한 번에 셀 수 있습니다.',
    r'''
def sums(costs):                         # 만들 수 있는 합을 모두, 정렬해서
    s = [0]
    for w in costs:
        s = sorted(s + [x + w for x in s])
    return s

def solution(costs, budget):
    half = len(costs) // 2
    left, right = sums(costs[:half]), sums(costs[half:])
    ways, j = 0, len(right)
    for x in left:                       # x 가 커지면 짝이 되는 오른쪽은 줄어들기만 한다
        while j and x + right[j - 1] > budget:
            j -= 1
        ways += j
    return ways
''', r'''
중간에서 만나기: 2^n 대신 2^(n/2) 두 번. n=36 이면 약 690억이 52만으로 준다
비용이 크고 n 이 작을 때 쓰는 방법이다. 비용이 작고 n 이 크면 합을 칸으로 두는 배낭 동적 계획법이 낫다
''',
    gen=r'''
def gen(r, n, hi, k):
    a = [r.randint(1, hi) for _ in range(n)]
    return f'{n} {int(sum(a) * k)}\n{" ".join(map(str, a))}\n'
def cases():
    r = random.Random(4)
    return ['1 0\n5\n', '1 5\n5\n', '3 100\n1 2 3\n', '3 2\n2 2 2\n'] + [gen(r, n, h, k) for n, h, k in ((2, 9, .5), (7, 10, .5), (12, 5, .4), (15, 10 ** 9, .3), (14, 100, .9))]
def big(): return gen(random.Random(5), 36, 10 ** 12, .5)
''',
    read='(I(t[2:]), int(t[1]))', show='str(r)',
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
            n, B = d[:2]; c = 0; best = 0
            def go(i, s):
                nonlocal c, best
                if s > B: return
                if i == n: c += 1; best = max(best, s); return
                go(i + 1, s); go(i + 1, s + d[2 + i])
            go(0, 0); print('ways', c); print('best', best)
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

if __name__ == '__main__':
    preview(b)
