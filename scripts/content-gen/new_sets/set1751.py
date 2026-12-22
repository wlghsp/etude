import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1751: 알고리즘 단원 201(정렬 알고리즘과 힙의 원리) 코드 편집기 실습 3개. 이론은 1317.
# 겹침: 1302(제자리 맞바꾸기 횟수)·1166(순위 변화)·1184(우선순위 대기열)와 달리 정렬 알고리즘이 도는 모습 자체(버블의 바퀴 수, 계수 정렬의 자리, 힙 만들기)를 계산한다.
b = SetBuilder(1751, '정렬의 속을 코드로: 버블 정렬 바퀴 수, 계수 정렬의 자리, 배열을 힙으로 만들기',
               '편집기에 파이썬 코드를 써서 정렬 알고리즘이 실제로 하는 일을 계산합니다. 버블 정렬을 돌리지 않고 몇 바퀴에 끝나는지 구하고, 값을 비교하지 않는 계수 정렬로 줄마다 놓일 자리를 정하고, 배열을 아래에서부터 힙으로 만들며 바꾼 횟수를 셉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 201, 201, '🗃️',
               [{"title": "Python 문서: 정렬 기법", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python 문서: heapq 이론", "url": "https://docs.python.org/3/library/heapq.html#theory"}], 1751)
b.use_case = '정렬이 왜 느린지, 같은 값의 순서가 왜 바뀌는지 같은 질문에 정렬 안에서 일어나는 일을 근거로 답할 수 있어요.'

lab(b, chk, 'bubble_rounds', '버블 정렬은 몇 바퀴에 끝날까',
    '옛 배치 코드가 버블 정렬로 정렬합니다. 한 바퀴는 앞에서부터 이웃한 두 값을 차례로 비교해 **앞이 더 크면** 맞바꾸는 일입니다. 한 번도 바꾸지 않은 바퀴가 나오면 끝냅니다.\n\n'
    '입력 첫 줄은 값의 수 `n`, 둘째 줄은 정수 n 개입니다. 두 줄을 출력하세요.\n\n- `rounds R`: 돈 바퀴 수(마지막에 바꾸지 않고 확인만 한 바퀴도 셈)\n- `farthest V`: 앞쪽으로 가장 많이 옮겨진 값. 옮겨진 칸 수가 같으면 정렬한 뒤 더 앞에 놓이는 값, 앞으로 옮겨진 값이 없으면 `none`'
    '\n\n입력 크기: n ≤ 200,000',
    '실제로 돌리면 O(n²) 입니다. 한 바퀴에 큰 값은 뒤로 멀리 갈 수 있지만, 작은 값은 **앞으로 한 칸씩만** 옵니다. 그러니 (처음 자리 − 정렬된 뒤 자리)가 가장 큰 값이 바퀴 수를 정합니다. 앞이 더 클 때만 바꾸므로 같은 값끼리는 순서가 유지됩니다. 자리까지 함께 정렬하세요.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    a = list(map(int, data[1:]))
    order = sorted(range(len(a)), key=a.__getitem__)    # 안정 정렬: order[새 자리] = 처음 자리
    best, who = 0, 'none'
    for new, old in enumerate(order):
        if old - new > best:
            best, who = old - new, a[old]
    print('rounds', best + 1)
    print('farthest', who)

main()
''',
    '한 바퀴에 앞으로 한 칸씩만 오므로 가장 멀리 와야 하는 값의 칸 수 + 확인 한 바퀴\n정렬 한 번이라 O(n log n). 같은 값의 순서를 지키는 안정 정렬이어야 버블 정렬과 자리가 맞는다',
    '6\n4 7 1 9 2 7\n',
    r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([5]), f([1, 2, 2, 3]), f([2, 2, 2]), f([3, 2, 1]), f([2, 3, 4, 5, 1]), f([5, 1, 2, 3, 4]), f([3, 3, 1, 1]), f([-1, 5, -7, 0])] + [
        f([r.randint(-k, k) for _ in range(n)]) for n, k in ((10, 5), (50, 8), (200, 1000), (400, 30))]
def big():
    r = random.Random(2)
    return f'200000\n{" ".join(str(r.randint(0, 10 ** 9)) for _ in range(200000))}\n'
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    a = [(int(x), i) for i, x in enumerate(d[1:])]
    n, rounds = len(a), 0
    while True:
        rounds += 1; sw = False
        for i in range(n - 1):
            if a[i][0] > a[i + 1][0]: a[i], a[i + 1] = a[i + 1], a[i]; sw = True
        if not sw: break
    m = max(old - new for new, (v, old) in enumerate(a))
    print('rounds', rounds)
    print('farthest', 'none' if m <= 0 else next(v for new, (v, old) in enumerate(a) if old - new == m))
''', why='정렬하면 1 2 4 7 7 9 입니다. 2 가 다섯째에서 둘째로 세 칸 와서 바꾸는 바퀴가 3번, 확인 한 바퀴를 더해 4입니다')

lab(b, chk, 'count_place', '비교하지 않고 놓일 자리 정하기',
    '상태 코드 순으로 로그를 나란히 적을 파일을 만듭니다. 줄마다 **몇 번째 줄에 놓일지**를 정렬 결과를 만들지 않고 계산합니다. 코드가 작은 줄이 앞이고, 코드가 같으면 먼저 나온 줄이 앞입니다.\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 코드 n 개(0 이상 999 이하), 셋째 줄부터 질문 q 줄입니다. 줄 번호와 자리는 1부터 셉니다.\n\n'
    '- `where i`: i 번째 줄이 놓일 자리를 출력합니다.\n- `who p`: p 번째 자리에 놓일 줄의 원래 번호를 출력합니다.'
    '\n\n입력 크기: n, q ≤ 150,000',
    '코드마다 개수를 세고, 그 앞 코드들의 개수를 모두 더하면 그 코드의 **시작 자리**가 나옵니다. 줄을 처음부터 훑으며 "자기 코드의 다음 자리" 를 주고 하나 올리면 모든 줄의 자리가 정해집니다. 그때 반대 방향(자리 → 줄)도 함께 적어 두세요.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, q = int(data[0]), int(data[1])
    codes = list(map(int, data[2:2 + n]))
    count = [0] * 1000
    for c in codes:
        count[c] += 1
    nxt, total = [0] * 1000, 1          # nxt[c]: 코드 c 가 다음에 놓일 자리
    for c in range(1000):
        nxt[c] = total
        total += count[c]
    where, who = [0] * (n + 1), [0] * (n + 1)
    for i, c in enumerate(codes, 1):
        p = nxt[c]
        nxt[c] += 1
        where[i], who[p] = p, i
    ask = data[2 + n:]
    out = []
    for k in range(q):
        x = int(ask[2 * k + 1])
        out.append(where[x] if ask[2 * k] == 'where' else who[x])
    print('\n'.join(map(str, out)))

main()
''',
    '계수 정렬: 세기 O(n) + 시작 자리 O(값의 종류) + 놓기 O(n). 질문은 O(1)\n앞에서부터 차례로 자리를 주므로 같은 코드끼리 순서가 유지된다(안정 정렬). 뒤에서부터 주면 순서가 뒤집힌다',
    '6 4\n500 200 404 200 500 200\nwhere 1\nwhere 4\nwho 1\nwho 6\n',
    r'''
def gen(r, n, q, k):
    a = [r.randint(0, k) for _ in range(n)]
    return f'{n} {q}\n{" ".join(map(str, a))}\n' + ''.join(f'{r.choice(["where", "who"])} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 2\n0\nwhere 1\nwho 1\n', '3 6\n999 0 999\nwhere 1\nwhere 2\nwhere 3\nwho 1\nwho 2\nwho 3\n', gen(r, 5, 10, 0), gen(r, 20, 40, 3), gen(r, 300, 300, 999), gen(r, 2000, 500, 20)]
def big(): return gen(random.Random(4), 150000, 150000, 999)
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    n, q = int(d[0]), int(d[1]); a = list(map(int, d[2:2 + n])); k = d[2 + n:]
    def where(i): return sum(1 for j, c in enumerate(a, 1) if c < a[i - 1] or c == a[i - 1] and j < i) + 1
    for t in range(q):
        x = int(k[2 * t + 1])
        print(where(x) if k[2 * t] == 'where' else sorted(range(1, n + 1), key=lambda i: a[i - 1])[x - 1])
''', why='놓이는 순서는 2, 4, 6(200), 3(404), 1, 5(500)번 줄입니다')

lab(b, chk, 'heapify', '배열을 아래에서부터 힙으로 만들기',
    '배열을 **최소 힙**으로 바꿉니다. 아래 규칙을 그대로 따르면 결과가 하나로 정해집니다. 자리는 0번부터 셉니다.\n\n'
    '- 자식이 있는 마지막 자리부터 0번까지 **거꾸로** 가며, 자리마다 "내려보내기" 를 합니다.\n'
    '- 내려보내기: 두 자식 중 **작은 쪽**(같으면 왼쪽)과 비교해 자식이 더 작으면 맞바꾸고, 바꿔 내려간 자리에서 되풀이합니다. 자식이 없거나 자식이 더 작지 않으면 멈춥니다.\n\n'
    '입력 첫 줄은 `n`, 둘째 줄은 정수 n 개입니다. 첫 줄에 `swaps S`(맞바꾼 횟수), 둘째 줄에 완성된 배열을 공백으로 이어 출력하세요.'
    '\n\n입력 크기: n ≤ 200,000',
    'i 번의 자식은 2i+1, 2i+2 이고, 자식이 있는 마지막 자리는 n // 2 − 1 입니다. 배열 전체를 다시 확인할 필요는 없습니다. 아래쪽은 이미 힙이니 한 갈래만 따라 내려가면 됩니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    a = list(map(int, data[1:]))
    n, swaps = len(a), 0
    for start in range(n // 2 - 1, -1, -1):
        i = start
        while True:
            child = 2 * i + 1
            if child >= n:
                break
            if child + 1 < n and a[child + 1] < a[child]:
                child += 1
            if a[child] >= a[i]:
                break
            a[i], a[child] = a[child], a[i]
            swaps += 1
            i = child
    print('swaps', swaps)
    print(*a)

main()
''',
    '자리의 절반은 자식이 없고 4분의 1은 한 층만 내려가므로, 바꾸는 횟수의 합은 n 을 넘지 않는다. 그래서 힙 만들기는 O(n log n) 이 아니라 O(n)\n하나씩 넣어(sift up) 만들면 최악 O(n log n) 이고 배열 모양도 달라질 수 있다. heapq.heapify 도 결과 배열이 이 규칙과 다를 수 있다',
    '7\n9 4 7 1 4 2 6\n',
    r'''
def cases():
    r = random.Random(5)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([3]), f([2, 1]), f([1, 2]), f([2, 1, 1]), f([5, 5, 5, 5]), f(list(range(15, 0, -1))), f(list(range(16)))] + [
        f([r.randint(-k, k) for _ in range(n)]) for n, k in ((6, 9), (13, 3), (64, 50), (257, 1000), (300, 5))]
def big():
    r = random.Random(6)
    return f'200000\n{" ".join(str(r.randint(0, 10 ** 9)) for _ in range(200000))}\n'
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    a = list(map(int, d[1:])); n = len(a); s = 0
    while True:
        # 규칙을 어긴 가장 뒤 자리를 처음부터 다시 찾아 한 번만 바꾼다
        bad = [i for i in range(n) if min(a[2 * i + 1:2 * i + 3], default=a[i]) < a[i]]
        if not bad: break
        i = bad[-1]; c = 2 * i + 1
        if c + 1 < n and a[c + 1] < a[c]: c += 1
        a[i], a[c] = a[c], a[i]; s += 1
    print('swaps', s); print(*a)
''', why='2번의 7 이 2 와, 1번의 4 가 1 과 바뀌고, 0번의 9 가 1, 4 와 차례로 바뀌어 모두 4번입니다')

if __name__ == '__main__':
    preview(b)
