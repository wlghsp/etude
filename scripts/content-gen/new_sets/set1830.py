import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1830: 코딩 인터뷰 단원 225. 한 클래스를 네 단계로 키운다. 2~4단계의 처음 코드는 앞 단계의 풀이다(남의 코드에 이어 붙이기). docs/specs/spec_coding_interview.md
b = SetBuilder(1830, '단계가 올라가는 구현: 창고 프로그램을 네 단계로 키우기',
               '알고리즘 문제 대신 작은 프로그램 하나를 주고, 끝날 때마다 조건을 더하는 면접이 늘고 있습니다. 창고 재고 프로그램 하나를 네 단계로 키우며, 새 조건이 앞에서 고른 자료구조를 언제 무너뜨리는지 겪습니다.',
               'linux', '코딩 인터뷰', 225, 1055, '📦',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/ko/3/library/heapq.html"},
                {"title": "Python 문서: bisect", "url": "https://docs.python.org/ko/3/library/bisect.html"}], 1830)
b.use_case = '이미 도는 코드에 요구가 계속 더해질 때, 어디까지 그대로 두고 무엇을 바꿔야 하는지 가늠하며 고칠 수 있어요.'

COMMON = '일마다 돌려준 값을 차례대로 담아 반환합니다. 맨 아래의 `Solution` 은 일을 메서드로 넘겨주기만 하니 그대로 둡니다.'
RUN = '''

def solution(events):
    stock = Stock()
    answer = []
    for time, name, *values in events:
        answer.append(getattr(stock, name)(time, *values))    # 'add' 면 stock.add(시각, 품목, 수)
    return answer
'''

ONE = '''
class Stock:
    def __init__(self):
        self.left = defaultdict(int)          # 품목 -> 창고에 있는 수

    def add(self, time, item, n):
        self.left[item] += n
        return self.left[item]

    def take(self, time, item, n):
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        return self.left[item]

    def count(self, time, item):
        return self.left[item]
'''
jfn(b, 'stock_one', '1단계: 넣고, 빼고, 세기', 'events',
    '''
창고 프로그램을 만듭니다. `events` 는 차례로 일어난 일이고, 맨 앞은 늘 시각(분)입니다. 시각은 뒤로 가지 않습니다. `Stock` 클래스의 메서드 셋을 채우세요.

- `[시각, "add", 품목, 수]`: 들여놓고, 지금 있는 수를 돌려줍니다.
- `[시각, "take", 품목, 수]`: 내보내고, 남은 수를 돌려줍니다. 모자라면 **하나도 빼지 않고** `-1` 입니다.
- `[시각, "count", 품목]`: 지금 있는 수를 돌려줍니다. 본 적 없는 품목은 `0` 입니다.

''' + COMMON + ''' 이 단계에서는 시각을 쓸 일이 없습니다. 다음 단계의 조건은 풀고 나서 보세요. 실제 면접에서도 미리 알려 주지 않습니다.
''', '''
1 ≤ `events` 의 길이 ≤ 100,000
1 ≤ 수 ≤ 1,000, 시각은 0 이상 10^9 이하
''',
    [([[0, 'add', 'pen', 5], [1, 'take', 'pen', 2], [3, 'take', 'pen', 4], [3, 'count', 'pen']],),
     ([[2, 'count', 'cup'], [2, 'add', 'cup', 1], [9, 'take', 'cup', 1]],)],
    ['5개에서 2개를 빼 3개가 남습니다. 4개는 모자라 하나도 빼지 않고 `-1` 이고, 그대로 3개입니다.',
     '본 적 없는 품목은 0 입니다. 하나를 넣고 하나를 빼면 다시 0 입니다.'],
    '상태는 하나뿐입니다. 품목마다 지금 있는 수입니다. 빼기 전에 모자라는지부터 보세요.',
    '''
class Stock:
    def __init__(self):
        self.left = defaultdict(int)          # 품목 -> 창고에 있는 수

    def add(self, time, item, n):
        #< 더하고 지금 있는 수를 돌려준다 | pass
        self.left[item] += n
        return self.left[item]
        #>

    def take(self, time, item, n):
        #< 모자라면 아무것도 바꾸지 않는다 | pass
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        return self.left[item]
        #>

    def count(self, time, item):
        #< 지금 있는 수 | pass
        return self.left[item]
        #>
''' + RUN, '''
일마다 O(1)
인터뷰에서라면
- 1단계는 5분 안에 끝내는 것이 목표다. 여기서 앞으로 올 것을 짐작해 틀을 크게 짜면 다음 조건이 짐작과 다를 때 모두 버린다
- 다만 물어보기는 한다. "뒤에 조건이 더 붙나요?" 붙는다고 하면 메서드 이름과 책임만 또렷하게 나눠 둔다
- 고르는 근거를 말한다: 품목 하나만 보는 일뿐이라 딕셔너리 하나면 된다
''',
    '''
def ev(r, n, items, top=9):
    t, out = 0, []
    for _ in range(n):
        t += r.randint(0, 3); k = r.random(); x = 'i%d' % r.randrange(items)
        out.append([t, 'add', x, r.randint(1, top)] if k < .4 else [t, 'take', x, r.randint(1, top)] if k < .8 else [t, 'count', x])
    return (out,)
def args(r): return [([[0, 'take', 'a', 1]],), ([[0, 'add', 'a', 2], [0, 'take', 'a', 2], [0, 'take', 'a', 1]],), ev(r, 20, 2), ev(r, 60, 5), ev(r, 400, 10, 1000)]
''', '''
def slow(events):
    out = []; done = []
    for t, name, item, *n in events:
        have = sum(c for i, c in done if i == item)
        if name == 'add': done.append((item, n[0])); have += n[0]
        elif name == 'take':
            if have < n[0]: have = -1
            else: done.append((item, -n[0])); have -= n[0]
        out.append(have)
    return out
''')

TWO = '''
class Stock:
    def __init__(self):
        self.left = defaultdict(int)          # 품목 -> 창고에 있는 수
        self.sold = defaultdict(int)          # 품목 -> 지금까지 나간 수

    def add(self, time, item, n):
        self.left[item] += n
        return self.left[item]

    def take(self, time, item, n):
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        self.sold[item] += n
        return self.left[item]

    def count(self, time, item):
        return self.left[item]

    def top(self, time, k):
        order = sorted(self.sold.items(), key=lambda pair: (-pair[1], pair[0]))
        return ', '.join(f'{item}({n})' for item, n in order[:k])
'''
jfn(b, 'stock_two', '2단계: 많이 나간 품목', 'events',
    '''
1단계가 끝나자 면접관이 말합니다. "**가장 많이 나간 품목**도 보고 싶어요."

- `[시각, "top", k]`: 지금까지 **나간 수의 합**이 많은 품목부터 `k` 개를 `"pen(7), cup(2)"` 모양으로 돌려줍니다. 같으면 이름이 사전에서 앞서는 것이 먼저입니다. 한 번도 나가지 않은 품목은 넣지 않고, 하나도 없으면 빈 글자열입니다.

나머지 일은 1단계와 같습니다. 아래 코드는 1단계까지 된 것입니다. `top` 을 더하고, **그것 때문에 바꿔야 하는 곳**을 찾아 고치세요. ''' + COMMON + '''
''', '''
1 ≤ `events` 의 길이 ≤ 100,000, 품목은 500가지 이하
`top` 은 100번 이하, 1 ≤ `k` ≤ 10
1 ≤ 수 ≤ 1,000
''',
    [([[0, 'add', 'pen', 9], [1, 'add', 'cup', 9], [2, 'top', 3], [4, 'take', 'pen', 2], [5, 'take', 'cup', 5], [6, 'top', 3], [7, 'take', 'pen', 3], [8, 'top', 1]],),
     ([[0, 'add', 'pen', 1], [1, 'take', 'pen', 3], [2, 'top', 5]],)],
    ['처음에는 나간 것이 없어 빈 글자열입니다. 뒤에 둘 다 5개가 나가면 이름이 앞서는 cup 이 1등입니다.',
     '모자라서 나가지 못한 3개는 나간 수에 넣지 않습니다.'],
    '지금 있는 수만으로 나간 수를 알 수 있나요? 알 수 없다면 어느 메서드가, 어느 줄 뒤에 적어야 할까요?',
    TWO + RUN, '''
top 한 번에 O(품목 log 품목), 나머지는 O(1)
인터뷰에서라면
- 남은 수에서는 나간 수를 되찾을 수 없다. 버리고 있던 정보를 적어 두는 자리를 하나 더하는 것이 이 단계의 전부다
- 적는 곳은 실제로 뺀 다음 한 곳뿐이다. 모자라서 돌아가는 길에는 적히지 않는다
- 정렬이면 충분한 까닭을 숫자로 말한다: 500가지를 100번 정렬해도 50만 번 남짓이다. 물을 때마다가 아니라 바뀔 때마다 순위를 지키는 자료구조는 지금 필요 없다
- 이어질 질문: "top 이 초마다 천 번이면요?" 그때는 순위를 늘 지키거나, 1초 전 결과를 돌려줘도 되는지 묻는다
''',
    '''
def ev(r, n, items, top=9):
    t, out = 0, []
    for _ in range(n):
        t += r.randint(0, 3); k = r.random(); x = 'i%d' % r.randrange(items)
        out.append([t, 'add', x, r.randint(1, top)] if k < .4 else [t, 'take', x, r.randint(1, top)] if k < .75 else [t, 'count', x] if k < .85 else [t, 'top', r.randint(1, 10)])
    return (out,)
def args(r): return [([[0, 'top', 1]],), ev(r, 30, 3, 3), ev(r, 60, 5, 4), ev(r, 150, 12), ev(r, 500, 40)]
''', '''
def slow(events):
    out = []; done = []
    for t, name, *v in events:
        if name == 'top':
            d = {}
            for i, c in done:
                if c < 0: d[i] = d.get(i, 0) - c
            names = sorted(d)
            names.sort(key=lambda i: d[i], reverse=True)
            out.append(', '.join('%s(%d)' % (i, d[i]) for i in names[:v[0]])); continue
        have = sum(c for i, c in done if i == v[0])
        if name == 'add': done.append((v[0], v[1])); have += v[1]
        elif name == 'take':
            if have < v[1]: have = -1
            else: done.append((v[0], -v[1])); have -= v[1]
        out.append(have)
    return out
''', start=ONE + '''
    # 여기에 top 을 더하세요. 그것 때문에 바뀌어야 하는 곳은 위에 있습니다
    def top(self, time, k):
        return ''
''' + RUN, buggy=True)

THREE = '''
class Stock:
    def __init__(self):
        self.left = defaultdict(int)          # 품목 -> 지금 팔 수 있는 수 (잡아 둔 것은 뺀 수)
        self.sold = defaultdict(int)          # 품목 -> 지금까지 나간 수
        self.holds = {}                       # 주문 번호 -> (품목, 수). 살아 있는 것만
        self.ends = []                        # (풀리는 시각, 주문 번호) 힙

    def tidy(self, time):
        # 지금까지 풀린 것을 되돌린다. 무슨 일이든 시작하기 전에 부른다
        while self.ends and self.ends[0][0] <= time:
            _, order = heappop(self.ends)
            if order in self.holds:           # 이미 산 주문은 되돌리지 않는다
                item, n = self.holds.pop(order)
                self.left[item] += n

    def add(self, time, item, n):
        self.tidy(time)
        self.left[item] += n
        return self.left[item]

    def take(self, time, item, n):
        self.tidy(time)
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        self.sold[item] += n
        return self.left[item]

    def count(self, time, item):
        self.tidy(time)
        return self.left[item]

    def top(self, time, k):
        order = sorted(self.sold.items(), key=lambda pair: (-pair[1], pair[0]))
        return ', '.join(f'{item}({n})' for item, n in order[:k])

    def hold(self, time, order, item, n, minutes):
        self.tidy(time)
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        self.holds[order] = (item, n)
        heappush(self.ends, (time + minutes, order))
        return self.left[item]

    def buy(self, time, order):
        self.tidy(time)
        if order not in self.holds:
            return -1
        item, n = self.holds.pop(order)
        self.sold[item] += n
        return self.left[item]
'''
jfn(b, 'stock_three', '3단계: 잠깐 잡아 두기', 'events',
    '''
"결제하는 동안 다른 사람이 가져가면 안 돼요. **잠깐 잡아 두고**, 시간 안에 사지 않으면 저절로 풀리게 해 주세요."

- `[시각, "hold", 주문 번호, 품목, 수, 분]`: 그만큼 잡아 둡니다. 모자라면 아무것도 하지 않고 `-1` 입니다. 시각 `t` 에 `m` 분 잡으면 시각 `t + m` 이 되는 **순간** 풀립니다.
- `[시각, "buy", 주문 번호]`: 잡아 둔 것을 삽니다. 이제 나간 것으로 칩니다. 이미 풀렸거나, 샀거나, 없는 번호면 `-1` 입니다.

이제 돌려주는 수는 모두 **팔 수 있는 수**, 곧 창고에 있는 수에서 지금 잡아 둔 수를 뺀 것입니다. `add`, `take`, `count`, `hold`, `buy` 가 모두 그렇습니다. 아래 코드는 2단계까지 된 것입니다. ''' + COMMON + '''
''', '''
1 ≤ `events` 의 길이 ≤ 100,000, 품목은 500가지 이하
`top` 은 100번 이하, 1 ≤ `k` ≤ 10
주문 번호는 글자열이고 `hold` 마다 다름, 1 ≤ 분 ≤ 10^6
''',
    [([[0, 'add', 'pen', 5], [1, 'hold', 'A', 'pen', 4, 10], [2, 'take', 'pen', 2], [10, 'count', 'pen'], [11, 'count', 'pen'], [11, 'buy', 'A']],),
     ([[0, 'add', 'cup', 3], [5, 'hold', 'B', 'cup', 2, 10], [6, 'buy', 'B'], [15, 'count', 'cup'], [15, 'top', 1]],)],
    ['4개를 잡아 두어 1개만 팔 수 있으니 2개는 안 됩니다. 11분이 되는 순간 풀려 다시 5개가 되고, 풀린 뒤에는 살 수 없습니다.',
     '산 것은 15분이 되어도 되돌아오지 않습니다. 산 2개는 나간 수에 들어갑니다.'],
    '시간이 되었다고 알려 주는 일은 없습니다. 다음 일이 왔을 때 "그사이 풀렸어야 할 것" 을 먼저 정리하면 어떨까요? 가장 먼저 풀릴 것을 바로 알 수 있는 자료구조는 무엇인가요?',
    THREE + RUN, '''
잡아 둔 것 하나는 힙에 한 번 들어가고 한 번 나온다. 전체 O(n log n)
인터뷰에서라면
- 이 단계부터 시각이 뜻을 가진다. 저절로 풀리는 일을 시계 없이 하는 방법은 "다음 일이 왔을 때 밀린 것부터 정리" 다. 실제 캐시의 만료도 흔히 이렇게 한다
- 처음 떠올릴 답은 물을 때마다 잡아 둔 것을 모두 훑어 살아 있는 것을 더하는 것이다. 맞지만 잡아 둔 것이 5만 개면 느리다
- 산 주문도 힙에는 남아 있다. 찾아 지우는 대신, 꺼냈을 때 살아 있는지 보고 버린다
- 정리를 메서드 하나로 모아 모두가 먼저 부르게 하면 빠뜨릴 곳이 줄어든다. 손으로 돌려 볼 것은 풀리는 바로 그 시각이다
''',
    '''
def ev(r, n, items, top=6, stay=12):
    t, out, no = 0, [], 0
    for _ in range(n):
        t += r.randint(0, 3); k = r.random(); x = 'i%d' % r.randrange(items)
        if k < .2: out.append([t, 'add', x, r.randint(1, top)])
        elif k < .35: out.append([t, 'take', x, r.randint(1, top)])
        elif k < .5: out.append([t, 'count', x])
        elif k < .55: out.append([t, 'top', r.randint(1, 5)])
        elif k < .8: out.append([t, 'hold', 'o%d' % no, x, r.randint(1, 4), r.randint(1, stay)]); no += 1
        else: out.append([t, 'buy', 'o%d' % max(0, no - r.randint(0, 4))])
    return (out,)
def args(r):
    return [([[0, 'add', 'a', 2], [0, 'hold', 'x', 'a', 1, 5], [0, 'hold', 'y', 'a', 1, 3], [3, 'count', 'a'], [4, 'buy', 'x'], [5, 'count', 'a'], [5, 'buy', 'x']],),
            ev(r, 30, 1), ev(r, 60, 2), ev(r, 150, 4), ev(r, 400, 8, 9, 40), ev(r, 400, 3, 9, 200)]
''', '''
def slow(events):
    out = []; done = []; holds = []
    for t, name, *v in events:
        def can(i): return sum(c for j, c in done if i == j) - sum(h[2] for h in holds if h[1] == i and h[3] > t and not h[4])
        if name == 'top':
            d = {}
            for i, c in done:
                if c < 0: d[i] = d.get(i, 0) - c
            out.append(', '.join('%s(%d)' % (i, d[i]) for i in sorted(d, key=lambda i: (-d[i], i))[:v[0]]))
        elif name == 'add': done.append((v[0], v[1])); out.append(can(v[0]))
        elif name == 'count': out.append(can(v[0]))
        elif name == 'take':
            if can(v[0]) < v[1]: out.append(-1)
            else: done.append((v[0], -v[1])); out.append(can(v[0]))
        elif name == 'hold':
            if can(v[1]) < v[2]: out.append(-1)
            else: holds.append([v[0], v[1], v[2], t + v[3], False]); out.append(can(v[1]))
        else:
            h = next((h for h in holds if h[0] == v[0] and h[3] > t and not h[4]), None)
            if h is None: out.append(-1)
            else: h[4] = True; done.append((h[1], -h[2])); out.append(can(h[1]))
    return out
''', '''
def big_args(r):
    out = [[0, 'add', 'i0', 1000]] * 60
    for i in range(48000): out.append([1 + i, 'hold', 'o%d' % i, 'i0', 1, 10 ** 6 - i * r.randint(0, 3)]); out.append([1 + i, 'count', 'i0'])
    return (out,)
''', start=TWO + '''
    # 여기에 hold 와 buy 를 더하세요. 위의 메서드가 돌려주는 수도 달라져야 합니다
    def hold(self, time, order, item, n, minutes):
        return -1

    def buy(self, time, order):
        return -1
''' + RUN, buggy=True)

FOUR = '''
class Stock:
    def __init__(self):
        self.left = defaultdict(int)          # 품목 -> 지금 팔 수 있는 수 (잡아 둔 것은 뺀 수)
        self.sold = defaultdict(int)          # 품목 -> 지금까지 나간 수
        self.holds = {}                       # 주문 번호 -> (품목, 수). 살아 있는 것만
        self.ends = []                        # (풀리는 시각, 주문 번호) 힙
        self.times = defaultdict(list)        # 품목 -> 창고의 수가 바뀐 시각들
        self.after = defaultdict(list)        # 품목 -> 그때 바뀐 뒤 창고에 있던 수

    def move(self, time, item, n):
        # 창고에 실제로 있는 수가 n 만큼 바뀌었다
        now = self.after[item][-1] if self.after[item] else 0
        self.times[item].append(time)
        self.after[item].append(now + n)

    def tidy(self, time):
        # 지금까지 풀린 것을 되돌린다. 무슨 일이든 시작하기 전에 부른다
        while self.ends and self.ends[0][0] <= time:
            _, order = heappop(self.ends)
            if order in self.holds:           # 이미 산 주문은 되돌리지 않는다
                item, n = self.holds.pop(order)
                self.left[item] += n

    def add(self, time, item, n):
        self.tidy(time)
        self.left[item] += n
        self.move(time, item, n)
        return self.left[item]

    def take(self, time, item, n):
        self.tidy(time)
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        self.sold[item] += n
        self.move(time, item, -n)
        return self.left[item]

    def count(self, time, item):
        self.tidy(time)
        return self.left[item]

    def top(self, time, k):
        order = sorted(self.sold.items(), key=lambda pair: (-pair[1], pair[0]))
        return ', '.join(f'{item}({n})' for item, n in order[:k])

    def hold(self, time, order, item, n, minutes):
        self.tidy(time)
        if self.left[item] < n:
            return -1
        self.left[item] -= n
        self.holds[order] = (item, n)
        heappush(self.ends, (time + minutes, order))
        return self.left[item]

    def buy(self, time, order):
        self.tidy(time)
        if order not in self.holds:
            return -1
        item, n = self.holds.pop(order)
        self.sold[item] += n
        self.move(time, item, -n)
        return self.left[item]

    def was(self, time, item, past):
        i = bisect_right(self.times[item], past)     # past 까지 바뀐 횟수
        return self.after[item][i - 1] if i else 0
'''
jfn(b, 'stock_four', '4단계: 그때는 몇 개였나', 'events',
    '''
"장부와 안 맞는 날이 있어요. **지난 어느 시각에 창고에 몇 개가 있었는지** 물어볼 수 있을까요?"

- `[시각, "was", 품목, 지난 시각]`: 지난 시각에 일어난 일까지 **모두 끝난 뒤** 창고에 실제로 있던 수를 돌려줍니다. 잡아 둔 것도 창고에 있는 것이니 셉니다. 산 것은 `buy` 한 시각에 창고에서 나갑니다. 그때까지 들어온 적이 없으면 `0` 입니다.

나머지는 3단계와 같습니다. 아래 코드는 3단계까지 된 것입니다. ''' + COMMON + '''
''', '''
1 ≤ `events` 의 길이 ≤ 100,000, 품목은 500가지 이하
`top` 은 100번 이하, 1 ≤ `k` ≤ 10
0 ≤ 지난 시각 ≤ 지금 시각
''',
    [([[0, 'add', 'pen', 5], [3, 'hold', 'A', 'pen', 2, 9], [6, 'buy', 'A'], [6, 'take', 'pen', 1], [9, 'was', 'pen', 5], [9, 'was', 'pen', 6], [9, 'count', 'pen']],),
     ([[4, 'add', 'cup', 2], [4, 'add', 'cup', 3], [7, 'was', 'cup', 3], [7, 'was', 'cup', 4], [7, 'was', 'cup', 7]],)],
    ['5분에는 2개가 잡혀 있었지만 창고에는 5개가 있었습니다. 6분에 사고 하나를 더 내보내 2개가 되었습니다.',
     '같은 시각의 두 일이 모두 끝난 뒤의 수를 답합니다. 들어오기 전인 3분에는 0 입니다.'],
    '지금 있는 수 하나만 고쳐 쓰면 지난 수는 사라집니다. 바뀔 때마다 끝에 적어 두면, 시각은 저절로 어떤 순서가 되나요? 그 순서를 이용해 찾으세요.',
    FOUR + RUN, '''
was 한 번에 O(log 바뀐 횟수). 메모리는 바뀐 횟수만큼 는다
인터뷰에서라면
- 고쳐 쓰기에서 덧붙이기로 바뀌는 단계다. 시각이 뒤로 가지 않으니 덧붙인 목록은 이미 정렬되어 있고, 그래서 이진 탐색이 된다
- 팔 수 있는 수(left)와 창고에 있는 수(after)는 다른 값이다. 잡아 두기는 left 만, 사기는 after 만 바꾼다. 이 둘을 먼저 말로 가르면 틀릴 곳이 없다
- 같은 시각이 여럿일 때 마지막 것을 고르려고 bisect_right 를 쓴다. bisect_left 면 두 번째 예시에서 0 이 나온다
- 이어질 질문: "기록이 끝없이 늘면요?" 얼마나 오래된 것까지 묻는지 되묻고, 오래된 것은 하루에 하나만 남긴다
''',
    '''
def ev(r, n, items, top=6, stay=12):
    t, out, no = 0, [], 0
    for _ in range(n):
        t += r.randint(0, 2); k = r.random(); x = 'i%d' % r.randrange(items)
        if k < .2: out.append([t, 'add', x, r.randint(1, top)])
        elif k < .32: out.append([t, 'take', x, r.randint(1, top)])
        elif k < .4: out.append([t, 'count', x])
        elif k < .44: out.append([t, 'top', r.randint(1, 5)])
        elif k < .6: out.append([t, 'hold', 'o%d' % no, x, r.randint(1, 4), r.randint(1, stay)]); no += 1
        elif k < .72: out.append([t, 'buy', 'o%d' % max(0, no - r.randint(0, 4))])
        else: out.append([t, 'was', x, r.randint(max(0, t - 30), t)])
    return (out,)
def args(r): return [([[5, 'was', 'a', 5]],), ev(r, 30, 1), ev(r, 60, 2), ev(r, 150, 4), ev(r, 400, 8, 9, 40), ev(r, 400, 2, 9, 100)]
''', '''
def slow(events):
    out = []; done = []; holds = []
    for t, name, *v in events:
        def can(i): return sum(c for j, c, _ in done if i == j) - sum(h[2] for h in holds if h[1] == i and h[3] > t and not h[4])
        if name == 'top':
            d = {}
            for i, c, _ in done:
                if c < 0: d[i] = d.get(i, 0) - c
            out.append(', '.join('%s(%d)' % (i, d[i]) for i in sorted(d, key=lambda i: (-d[i], i))[:v[0]]))
        elif name == 'add': done.append((v[0], v[1], t)); out.append(can(v[0]))
        elif name == 'count': out.append(can(v[0]))
        elif name == 'was':
            s = 0
            for j, c, when in done:
                if j == v[0] and when <= v[1]: s += c
            out.append(s)
        elif name == 'take':
            if can(v[0]) < v[1]: out.append(-1)
            else: done.append((v[0], -v[1], t)); out.append(can(v[0]))
        elif name == 'hold':
            if can(v[1]) < v[2]: out.append(-1)
            else: holds.append([v[0], v[1], v[2], t + v[3], False]); out.append(can(v[1]))
        else:
            h = next((h for h in holds if h[0] == v[0] and h[3] > t and not h[4]), None)
            if h is None: out.append(-1)
            else: h[4] = True; done.append((h[1], -h[2], t)); out.append(can(h[1]))
    return out
''', '''
def big_args(r):
    out = []
    for i in range(48000): out.append([i, 'add', 'i0', 1]); out.append([i, 'was', 'i0', r.randint(0, i)])
    return (out,)
''', start=THREE + '''
    # 여기에 was 를 더하세요. 지난 수를 알려면 위의 어디에서 무엇을 적어 두어야 할까요?
    def was(self, time, item, past):
        return 0
''' + RUN, buggy=True)

b.choice('조건이 붙을 때 버티는 코드',
         '네 단계를 돌아봅니다. 3단계에서 `add`, `take`, `count` 를 모두 고쳐야 했던 **진짜 까닭**은 무엇인가요?',
         '세 메서드가 돌려주던 `left` 는 2단계까지 무엇이 있어야만 바뀌었나요?',
         ['아무 일이 없어도 시간이 가면 답이 바뀌게 되어서', '품목마다 적어 둘 값이 하나에서 둘로 늘어나서', '1단계에서 앞일을 내다보고 클래스를 잘게 나누지 않아서', '잡아 둔 수가 많아지면 딕셔너리가 느려져서'], 0,
         '2단계까지 `left` 는 **일이 있을 때만** 바뀌었습니다. 만료가 생기자 가만히 있어도 답이 바뀌니, 읽는 메서드까지 모두 시간을 먼저 봐야 합니다. 2단계에서도 적을 값이 늘었지만 `take` 한 줄로 끝났습니다. 조건을 들으면 "무엇을 더하지?" 보다 **"지금 코드가 믿던 것 가운데 무엇이 깨지나?"** 를 먼저 말해 보세요. 만료, 되돌리기, 동시에 쓰기가 흔히 깨뜨리는 것들입니다.')

if __name__ == '__main__':
    preview(b)
