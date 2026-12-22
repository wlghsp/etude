import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1755: 알고리즘 단원 205(완전 탐색과 백트래킹) 코드 편집기 실습 3개. 이론은 1321.
# 겹침: 1172 budget_pairs(두 값 조합)·1309(네 단계에서 하나씩)와 달리 여기는 임의 개수를 고르는 탐색이다. 1753 disk_sums 는 가능한 합만, 여기 exact_sets 는 조합 자체를 모두 낸다.
b = SetBuilder(1755, '백트래킹으로 풀기: 규칙을 지키는 당번표, 합이 딱 맞는 조합 전부, 반씩 나눠 세기',
               '편집기에 파이썬 코드를 써서 모든 경우를 똑똑하게 훑습니다. 쉬는 날과 연속 근무 규칙을 지키는 첫 당번표를 되돌아가며 찾고, 합이 딱 맞는 청구 조합을 같은 것 없이 모두 만들고, 서버 40대의 1조 가지 조합을 반씩 나눠 예산 안에 드는 것만 셉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 205, 205, '🧭',
               [{"title": "Python 문서: itertools", "url": "https://docs.python.org/3/library/itertools.html"},
                {"title": "Wikipedia: Backtracking", "url": "https://en.wikipedia.org/wiki/Backtracking"}], 1755)
b.use_case = '규칙이 얽힌 당번표·배치·조합 찾기를, 안 되는 길을 일찍 접는 코드로 짜서 실제로 끝나게 만들 수 있어요.'

lab(b, chk, 'duty_table', '규칙을 지키는 첫 당번표',
    '사람 P명(1~P번)이 D일 동안 하루 한 명씩 당번을 섭니다. 아래 규칙을 모두 지키는 당번표 중 **사전순으로 가장 앞선 것**(첫날 번호가 작은 것, 같으면 둘째 날 번호가 작은 것, …)을 찾으세요.\n\n'
    '- 같은 사람이 이틀 연속 서지 않습니다.\n- 한 사람은 많아야 M번 섭니다.\n- 쉬는 날로 적은 날에는 서지 않습니다.\n\n'
    '입력 첫 줄은 `P D M K`, 다음 K 줄은 `사람 날`(그 사람이 쉬는 날)입니다. P 는 5 이하, D 는 40 이하, M 은 D 이하입니다. 당번표를 번호 D 개로 공백으로 이어 출력하고, 없으면 `none` 을 출력하세요.',
    '하루씩 정하며 번호가 작은 사람부터 시험하면 처음 완성된 것이 사전순 첫 번째입니다. 막히면 되돌아갑니다. 규칙은 마지막에 몰아서 보지 말고 **한 명 놓을 때마다** 확인하세요. 그래도 느리면, "남은 날 수 > 남은 근무 가능 횟수의 합" 이나 "앞으로 아무도 설 수 없는 날이 있음" 처럼 가망이 없는 때를 먼저 거르세요. 같은 상황(날, 어제 당번, 남은 횟수들)에서 실패한 적이 있으면 다시 들어가지 않는 것이 가장 큰 가지치기입니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    P, D, M, K = data[:4]
    off = set(zip(data[4::2], data[5::2]))
    can = [[p for p in range(1, P + 1) if (p, d) not in off] for d in range(1, D + 1)]
    left = [M] * (P + 1)
    picked, dead = [], set()

    def go(day, last):
        if day == D:
            return True
        state = (day, last, tuple(left))
        if state in dead:                   # 여기서 실패한 적이 있다
            return False
        for p in can[day]:
            if p != last and left[p]:
                picked.append(p)
                left[p] -= 1
                if go(day + 1, p):
                    return True
                picked.pop()                # 되돌리기
                left[p] += 1
        dead.add(state)
        return False

    if all(can) and P * M >= D and go(0, 0):
        print(*picked)
    else:
        print('none')

main()
''',
    '하루에 한 명씩 정하고, 작은 번호부터 시험하고, 막히면 되돌린다. 처음 완성된 것이 사전순 첫 번째\n실패한 상황을 적어 두지 않으면 앞쪽 선택만 다른 같은 막힌 길을 끝없이 다시 들어간다. "답이 상황에만 달려 있다" 는 이 관찰이 동적 계획법으로 이어진다',
    '3 5 2 3\n1 1\n2 3\n3 5\n',
    r'''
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
''', r'''
import sys
from itertools import product
d = list(map(int, sys.stdin.read().split()))
if d:
    P, D, M, K = d[:4]; off = set(zip(d[4::2], d[5::2])); ok = None
    for t in product(range(1, P + 1), repeat=D):
        if all(a != b for a, b in zip(t, t[1:])) and all(t.count(p) <= M for p in set(t)) and not any((p, i) in off for i, p in enumerate(t, 1)): ok = t; break
    print(*(ok or ['none']))
''', why='1번은 첫날 쉬어 2번부터 시작하고, 3일째에는 2번이 쉬니 3번이 섭니다', big_limit=3)

lab(b, chk, 'exact_sets', '합이 딱 맞는 청구 조합 전부',
    '입금액 하나가 어떤 청구서들을 합친 것인지 찾습니다. 청구 금액들 중 골라(각 청구서는 한 번만) 합이 입금액과 같은 조합을 모두 출력하세요.\n\n'
    '- 조합 안의 금액은 작은 것부터 공백으로 이어 한 줄에 씁니다.\n- 금액이 같은 청구서가 여럿이어도 **같은 금액 구성은 한 번만** 출력합니다.\n- 조합끼리는 앞 금액부터 숫자로 비교해 작은 것이 먼저입니다(`2 2 3` 이 `2 5` 보다 먼저).\n\n'
    '입력 첫 줄은 `n 입금액`, 둘째 줄은 청구 금액 n 개(모두 1 이상)입니다. 조합이 하나도 없으면 `none` 을 출력하세요.'
    '\n\n입력 크기: n ≤ 60',
    '금액을 정렬하고 작은 것부터 고르며 들어갑니다. 다음 금액이 남은 금액보다 크면 그 뒤는 볼 필요가 없습니다. 한 자리의 후보를 차례로 볼 때 바로 앞 후보와 금액이 같으면 건너뛰어 같은 조합을 막으세요. 뒤에 남은 금액을 다 더해도 모자라면 그 가지도 접을 수 있습니다(뒤에서부터의 합을 미리 구해 두세요).',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, goal = data[0], data[1]
    a = sorted(data[2:])
    rest = [0] * (n + 1)                     # rest[i]: a[i:] 의 합
    for i in range(n - 1, -1, -1):
        rest[i] = rest[i + 1] + a[i]
    picked, out = [], []

    def go(start, need):
        if need == 0:
            out.append(' '.join(map(str, picked)))
            return
        for i in range(start, n):
            if a[i] > need or rest[i] < need:   # 너무 크거나, 다 더해도 모자람
                break
            if i > start and a[i] == a[i - 1]:  # 같은 자리에서 같은 금액
                continue
            picked.append(a[i])
            go(i + 1, need - a[i])
            picked.pop()

    go(0, goal)
    print('\n'.join(out) if out else 'none')

main()
''',
    '정렬 덕에 "너무 큼" 뒤는 모두 접고, 뒤 합 덕에 "다 더해도 모자람" 도 접는다. 조합이 사전순으로 저절로 나온다\n다 만들어 놓고 집합으로 중복을 지우면 2^n 가지를 모두 만들게 된다',
    '6 9\n2 5 2 7 4 3\n',
    r'''
def cases():
    r = random.Random(2)
    f = lambda a, g: f'{len(a)} {g}\n{" ".join(map(str, a))}\n'
    return [f([5], 5), f([5], 4), f([1, 1, 1, 1], 2), f([3, 3, 3], 9), f([10, 2, 9, 1], 11)] + [f(a, sum(a) // d) for a, d in (([r.randint(1, 9) for _ in range(10)], 3), ([r.randint(1, 5) for _ in range(12)], 2), ([r.randint(5, 40) for _ in range(12)], 2), ([r.randint(1, 100) for _ in range(12)], 4))]
def big():
    r = random.Random(3)
    a = sorted(r.sample(range(1000, 9000), 60))
    return f'60 {a[0] + a[7] + a[20]}\n{" ".join(map(str, r.sample(a, 60)))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, g = d[:2]; s = set()
    for m in range(1, 1 << n):
        t = [d[2 + i] for i in range(n) if m >> i & 1]
        if sum(t) == g: s.add(tuple(sorted(t)))
    print('\n'.join(' '.join(map(str, t)) for t in sorted(s)) or 'none')
''', why='2 가 두 장이라 2 2 5 를 만들 수 있고, 2 3 4 는 어느 2 를 써도 같아 한 번만 나옵니다')

lab(b, chk, 'half_split', '예산 안에 드는 서버 조합 세기',
    '서버 n 대(40대 이하)의 비용이 있습니다. 비용의 합이 예산 B **이하**인 서버 조합이 몇 가지인지, 그중 가장 큰 합이 얼마인지 구하세요. 아무것도 안 고르는 조합(합 0)도 하나로 셉니다. 비용이 같아도 서로 다른 서버면 다른 조합입니다.\n\n'
    '입력 첫 줄은 `n B`(B 는 0 이상), 둘째 줄은 비용 n 개(1 이상)입니다. `ways 가짓수`, `best 합` 을 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 36',
    '2⁴⁰ 가지를 모두 만들 수는 없습니다. 서버를 반으로 나눠 각각 2²⁰ 가지 합을 만들고, 한쪽 합 x 마다 다른 쪽에서 `B − x` 이하인 합이 몇 개인지 세면 됩니다. 양쪽을 정렬해 두고 한쪽은 앞에서, 다른 쪽은 뒤에서 움직이면 한 번에 셀 수 있습니다. 합 목록은 서버를 하나씩 더할 때 "그대로" 와 "더한 것" 을 이어 붙여 만드세요. 파이썬 `sorted` 는 이미 정렬된 두 줄이 이어진 목록을 아주 빠르게 정렬합니다.',
    r'''
import sys

def sums(costs):
    s = [0]
    for w in costs:
        s = sorted(s + [x + w for x in s])
    return s

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, budget = data[0], data[1]
    costs = data[2:]
    left, right = sums(costs[:n // 2]), sums(costs[n // 2:])
    ways, best, j = 0, 0, len(right)
    for x in left:                       # x 가 커지면 짝이 될 수 있는 오른쪽은 줄어들기만 한다
        while j and x + right[j - 1] > budget:
            j -= 1
        if j == 0:
            break
        ways += j
        if x + right[j - 1] > best:
            best = x + right[j - 1]
    print('ways', ways)
    print('best', best)

main()
''',
    '중간에서 만나기: 2^n 대신 2^(n/2) 두 번. n=36 이면 약 690억이 52만으로 준다\n비용이 크고 n 이 작을 때 쓰는 방법이다. 비용이 작고 n 이 크면 합을 칸으로 두는 배낭 동적 계획법이 낫다',
    '4 10\n3 8 5 2\n',
    r'''
def gen(r, n, hi, k):
    a = [r.randint(1, hi) for _ in range(n)]
    return f'{n} {int(sum(a) * k)}\n{" ".join(map(str, a))}\n'
def cases():
    r = random.Random(4)
    return ['1 0\n5\n', '1 5\n5\n', '3 100\n1 2 3\n', '3 2\n2 2 2\n'] + [gen(r, n, h, k) for n, h, k in ((2, 9, .5), (7, 10, .5), (12, 5, .4), (15, 10 ** 9, .3), (14, 100, .9))]
def big(): return gen(random.Random(5), 36, 10 ** 12, .5)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, B = d[:2]; c = 0; best = 0
    def go(i, s):
        global c, best
        if s > B: return
        if i == n: c += 1; best = max(best, s); return
        go(i + 1, s); go(i + 1, s + d[2 + i])
    go(0, 0); print('ways', c); print('best', best)
''', why='0, 2, 3, 5(3+2), 5, 7, 8, 8(3+5), 10(8+2), 10(3+5+2) 의 10가지이고 가장 큰 합은 10 입니다')

if __name__ == '__main__':
    preview(b)
