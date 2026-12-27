import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1829: 코딩 인터뷰 단원 225. 뼈대가 있는 클래스의 메서드를 채운다. 문제마다 Solution 은 일을 메서드로 넘겨주기만 한다. docs/specs/spec_coding_interview.md
b = SetBuilder(1829, '클래스 채우기: 자판기, 주차장, 엘리베이터',
               '클래스의 뼈대와 메서드 이름은 이미 있습니다. 상태를 어디에 두고 어느 메서드가 바꾸는지 읽은 뒤, 비어 있는 메서드를 채웁니다.',
               'linux', '코딩 인터뷰', 225, 1032, '🧱',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1829)
b.use_case = '메서드 하나가 한 가지 일만 하는 클래스를 읽고 채울 수 있어, 남이 나눠 둔 코드에 기능을 더할 때도 어디를 고칠지 금방 찾아요.'

jfn(b, 'drink_machine', '자판기', 'items, events',
    r'''
자판기 클래스 `Machine` 의 비어 있는 메서드 셋을 채우세요. 아래의 `Solution` 은 그대로 두면 됩니다. `items` 는 `[이름, 값, 남은 수]` 목록이고, `events` 는 차례로 일어난 일입니다.

- `["coin", 금액]`: 돈을 넣습니다. 지금까지 들어 있는 돈을 `"1500원"` 처럼 돌려줍니다.
- `["pick", 이름]`: 음료를 고릅니다. 남은 것이 없으면 `"품절"`, 돈이 모자라면 `"300원 부족"`, 아니면 **값만큼만 빼고** 하나를 내주며 그 이름을 돌려줍니다. 둘 다이면 `"품절"` 입니다.
- `["refund"]`: 들어 있는 돈을 모두 돌려주고 `"700원 반환"` 이라고 합니다. 없으면 `"0원 반환"` 입니다.

일마다 돌려준 말을 차례대로 담아 반환합니다.
''', r'''
1 ≤ `items` 의 길이 ≤ 100, 이름은 서로 다름
1 ≤ `events` 의 길이 ≤ 1,000
고르는 이름은 늘 `items` 에 있음
''',
    [([['물', 800, 1], ['콜라', 1500, 2]], [['coin', 1000], ['pick', '콜라'], ['coin', 1000], ['pick', '콜라'], ['refund']]),
     ([['물', 800, 1]], [['coin', 2000], ['pick', '물'], ['pick', '물'], ['refund'], ['refund']])],
    ['1,000원으로는 500원 모자랍니다. 1,000원을 더 넣어 사고 나면 500원이 남습니다.',
     '물이 하나뿐이라 두 번째는 품절입니다. 남은 1,200원을 돌려받고 나면 더 받을 돈이 없습니다.'],
    '상태는 둘입니다. 들어 있는 돈과 음료마다 남은 수입니다. 메서드마다 이 둘 가운데 무엇이 바뀌는지 먼저 적어 보세요.',
    r'''
class Machine:
    def __init__(self, items):
        self.price = {name: price for name, price, count in items}
        self.count = {name: count for name, price, count in items}
        self.money = 0

    def coin(self, amount):
        #< 돈을 더하고 지금 들어 있는 돈을 말한다 | pass
        self.money += amount
        return f'{self.money}원'
        #>

    def pick(self, name):
        #< 품절, 부족, 내주기를 이 차례로 가린다 | pass
        if self.count[name] == 0:
            return '품절'
        if self.money < self.price[name]:
            return f'{self.price[name] - self.money}원 부족'
        self.count[name] -= 1
        self.money -= self.price[name]
        return name
        #>

    def refund(self):
        #< 돈을 비우고 얼마를 돌려주는지 말한다 | pass
        back, self.money = self.money, 0
        return f'{back}원 반환'
        #>


def solution(items, events):
    machine = Machine(items)
    answer = []
    for name, *values in events:
        answer.append(getattr(machine, name)(*values))    # 'coin' 이면 machine.coin(금액)
    return answer
''', r'''
메서드마다 O(1)
인터뷰에서라면
- 먼저 할 일은 코드가 아니라 상태 적기다. 돈과 남은 수, 그리고 어떤 일이 무엇을 바꾸는지
- pick 은 다 확인한 뒤에 바꾼다. 하나를 바꾸고 나서 실패하면 돈은 빠졌는데 음료는 안 나온다
- 이어질 질문: "카드로도 살 수 있게 해 주세요." 돈을 다루는 부분을 떼어 내면 pick 은 거의 그대로 둘 수 있다
- 이어질 질문: "두 사람이 동시에 누르면?" 확인과 빼기 사이에 다른 사람이 끼어들지 못하게 잠가야 한다
''',
    r'''
def args(r):
    out = [([['a', 100, 0]], [['pick', 'a'], ['coin', 100], ['pick', 'a'], ['refund']]), ([['a', 100, 1]], [['coin', 100], ['pick', 'a'], ['refund']])]
    for k, n in ((2, 12), (3, 30), (5, 100), (8, 400)):
        it = [['m%d' % i, r.randint(1, 20) * 100, r.randint(0, 6)] for i in range(k)]
        out.append((it, [r.choice([['coin', r.choice([100, 500, 1000])], ['coin', 1000], ['pick', r.choice(it)[0]], ['pick', r.choice(it)[0]]]) if r.random() < .9 else ['refund'] for _ in range(n)]))
    return out
''', r'''
def slow(items, events):
    out = []; paid = 0; sold = []
    for e in events:
        if e[0] == 'coin': paid += e[1]; out.append(str(paid) + '원')
        elif e[0] == 'refund': out.append(str(paid) + '원 반환'); paid = 0
        else:
            p, c = next((p, c) for n, p, c in items if n == e[1])
            if sold.count(e[1]) >= c: out.append('품절')
            elif paid < p: out.append(str(p - paid) + '원 부족')
            else: sold.append(e[1]); paid -= p; out.append(e[1])
    return out
''')

jfn(b, 'parking_desk', '크기가 두 가지인 주차장', 'small, large, events',
    r'''
주차장에 작은 자리가 `small` 개, 큰 자리가 `large` 개 있습니다. 이름은 `S1`, `S2` …, `L1`, `L2` … 입니다. `Parking` 클래스의 비어 있는 메서드 둘을 채우세요. `Solution` 은 그대로 둡니다.

- `["enter", 차 번호, 크기]`: 크기가 `"small"` 인 차는 작은 자리에 대고, 작은 자리가 없으면 큰 자리에 댑니다. `"large"` 인 차는 큰 자리에만 댑니다. 댈 수 있는 자리 가운데 **번호가 가장 작은** 자리의 이름을 돌려주고, 없으면 `"만차"` 입니다.
- `["leave", 차 번호]`: 자리를 비우고 비운 자리의 이름을 돌려줍니다. 안에 없는 차면 `"없는 차"` 입니다.

일마다 돌려준 말을 차례대로 담아 반환합니다.
''', r'''
0 ≤ `small`, `large` ≤ 50,000
1 ≤ `events` 의 길이 ≤ 100,000
안에 있는 차가 다시 들어오는 일은 없음
''',
    [(1, 1, [['enter', 'A', 'small'], ['enter', 'B', 'small'], ['enter', 'C', 'large'], ['leave', 'A'], ['enter', 'D', 'small']]),
     (2, 0, [['enter', 'A', 'small'], ['enter', 'B', 'small'], ['leave', 'A'], ['leave', 'A'], ['enter', 'C', 'small'], ['enter', 'D', 'large']])],
    ['B 는 작은 자리가 없어 큰 자리 L1 에 대고, 그래서 C 는 만차입니다. A 가 나간 S1 에 D 가 댑니다.',
     'A 는 한 번만 나갈 수 있습니다. C 는 비어 있는 가장 작은 번호 S1 에 대고, 큰 자리가 없어 D 는 만차입니다.'],
    '비어 있는 번호 가운데 가장 작은 것을 꺼내고, 나간 번호를 다시 넣습니다. 이 두 일이 모두 빠른 것은 무엇인가요?',
    r'''
class Parking:
    def __init__(self, small, large):
        # 크기마다 비어 있는 번호. 차례대로 넣은 목록은 그대로 힙이다
        self.free = {'S': list(range(1, small + 1)), 'L': list(range(1, large + 1))}
        self.spot = {}                                   # 차 번호 -> (자리 크기, 번호)

    def enter(self, car, size):
        #< 댈 수 있는 크기를 차례로 보며 가장 작은 번호를 준다 | pass
        kinds = ['S', 'L'] if size == 'small' else ['L']
        for kind in kinds:
            if self.free[kind]:
                number = heappop(self.free[kind])
                self.spot[car] = (kind, number)
                return f'{kind}{number}'
        return '만차'
        #>

    def leave(self, car):
        #< 차의 자리를 찾아 비우고, 그 번호를 다시 쓸 수 있게 한다 | pass
        if car not in self.spot:
            return '없는 차'
        kind, number = self.spot.pop(car)
        heappush(self.free[kind], number)
        return f'{kind}{number}'
        #>


def solution(small, large, events):
    parking = Parking(small, large)
    answer = []
    for name, *values in events:
        answer.append(getattr(parking, name)(*values))
    return answer
''', r'''
일 하나에 O(log 자리 수)
인터뷰에서라면
- 먼저 묻기: 작은 차가 큰 자리에 대도 되나? 어느 자리를 먼저 주나? 요금도 셈하나?
- 자리마다 객체를 만들고 처음부터 훑는 것이 처음 떠올릴 답이다. 맞지만 자리가 많으면 시간 초과라, 비어 있는 번호만 따로 들고 있는다
- 이어질 질문: "전기차 자리가 생기면?" 크기마다 어떤 자리를 쓸 수 있는지를 표로 빼 두면 enter 는 고치지 않아도 된다
- 이어질 질문: "요금을 받아 주세요." 들어온 시각은 spot 에, 요금 셈은 다른 클래스에 둔다. 요금표가 바뀌어도 주차 코드는 그대로다
''',
    r'''
def mk(r, s, l, n, c):
    inside, ev = set(), []
    for _ in range(n):
        x = 'c%d' % r.randrange(c)
        if x in inside or r.random() < .1: ev.append(['leave', x]); inside.discard(x)
        else: ev.append(['enter', x, r.choice(['small', 'small', 'large'])]); inside.add(x)
    return (s, l, ev)
def args(r): return [(0, 0, [['enter', 'a', 'small'], ['leave', 'a']]), (0, 1, [['enter', 'a', 'small'], ['leave', 'a']])] + [mk(r, *x) for x in ((1, 1, 10, 4), (2, 1, 30, 6), (3, 3, 60, 10), (10, 5, 300, 25), (30, 20, 500, 60))]
''', r'''
def slow(small, large, events):
    spots = [['S%d' % (i + 1), None] for i in range(small)] + [['L%d' % (i + 1), None] for i in range(large)]; out = []
    for e in events:
        if e[0] == 'enter': s = next((s for s in spots if s[1] is None and (e[2] == 'small' or s[0][0] == 'L')), None); out.append(s[0] if s else '만차')
        else: s = next((s for s in spots if s[1] == e[1]), None); out.append(s[0] if s else '없는 차')
        if s: s[1] = e[1] if e[0] == 'enter' else None
    return out
''', r'''
def big_args(r):
    n = 40000; return (n, n, [['enter', 'c%d' % i, 'small'] for i in range(n)] + [x for i in range(30000) for x in (['leave', 'c%d' % (n - 1 - i)], ['enter', 'd%d' % i, 'small'])])
''')

jfn(b, 'lift_stops', '엘리베이터가 서는 차례', 'floor, events',
    r'''
엘리베이터 한 대가 `floor` 층에 서 있고 처음 방향은 **위**입니다. `Lift` 클래스의 비어 있는 메서드를 채우세요. `Solution` 은 그대로 둡니다.

- `["call", 층]`: 그 층에 서 달라는 요청입니다. 같은 층을 여러 번 불러도 한 번으로 칩니다.
- `["go"]`: 다음 층으로 가서 섭니다. **지금 방향으로** 부른 층이 남아 있으면 그 가운데 가장 가까운 층으로 갑니다. 없으면 방향을 바꿔 가장 가까운 층으로 갑니다. 부른 층이 하나도 없으면 그대로 있고 방향도 바꾸지 않습니다. 지금 있는 층을 불렀다면 움직이지 않고 그 층에 섭니다.

`go` 마다 엘리베이터가 **선 층**을 차례대로 담아 반환합니다. 선 층의 요청은 사라집니다.
''', r'''
1 ≤ `floor`, 층 ≤ 100
1 ≤ `events` 의 길이 ≤ 1,000
''',
    [(5, [['call', 3], ['call', 9], ['go'], ['call', 7], ['call', 12], ['go'], ['go'], ['go']]),
     (4, [['go'], ['call', 2], ['call', 1], ['go'], ['call', 8], ['go'], ['go']])],
    ['9 층에 간 뒤에도 방향은 위라서 12 층에 먼저 섭니다. 위에 더 없으니 방향을 바꿔 7, 3 층에 섭니다.',
     '부른 층이 없어 4 층에 그대로 있습니다. 아래로 방향을 바꿔 2 층에 서고, 8 층을 불렀어도 아래의 1 층이 먼저입니다.'],
    '지금 방향으로 남은 층을 고르는 일을 메서드 하나로 떼어 두면, 방향을 바꾼 뒤에 그대로 다시 부를 수 있습니다.',
    r'''
class Lift:
    def __init__(self, floor):
        self.floor = floor
        self.up = True
        self.calls = set()

    def call(self, floor):
        self.calls.add(floor)

    def nearest(self):
        # 지금 방향에서 가장 가까운 부른 층. 없으면 None
        #< 지금 층을 포함해 이 방향의 층만 본다 | return None
        if self.up:
            return min((f for f in self.calls if f >= self.floor), default=None)
        return max((f for f in self.calls if f <= self.floor), default=None)
        #>

    def go(self):
        #< 이 방향에 없으면 방향을 바꿔 다시 찾고, 선 층의 요청을 지운다 | return self.floor
        if self.calls:
            if self.nearest() is None:
                self.up = not self.up
            self.floor = self.nearest()
            self.calls.remove(self.floor)
        return self.floor
        #>


def solution(floor, events):
    lift = Lift(floor)
    answer = []
    for name, *values in events:
        if name == 'call':
            lift.call(*values)
        else:
            answer.append(lift.go())
    return answer
''', r'''
층이 100개뿐이라 go 마다 모두 봐도 된다. 층이 아주 많으면 정렬된 목록을 두고 이진 탐색으로 찾는다
인터뷰에서라면
- 상태는 셋이다. 지금 층, 방향, 부른 층. 이 셋을 적고 나면 메서드는 거의 저절로 나온다
- 늘 가장 가까운 층으로 가면 안 되나? 가운데 층에서 계속 부르면 맨 위의 사람은 끝없이 기다린다
- 이어질 질문: "엘리베이터가 세 대라면?" 누가 갈지 고르는 일은 Lift 가 아니라 여러 대를 아는 다른 클래스가 맡는다
''',
    r'''
def args(r):
    out = [(1, [['go']]), (3, [['call', 3], ['go'], ['go']]), (3, [['call', 3], ['call', 3], ['call', 5], ['go'], ['go'], ['go']])]
    for n, w, p in ((10, 6, .5), (20, 10, .5), (60, 20, .6), (300, 100, .55), (600, 100, .5)): out.append((r.randint(1, w), [['call', r.randint(1, w)] if r.random() < p else ['go'] for _ in range(n)]))
    return out
''', r'''
def slow(at, events):
    want = [0] * 102; d = 1; out = []
    for e in events:
        if e[0] == 'call': want[e[1]] = 1; continue
        if any(want):
            f = at
            while not want[f]:
                f += d
                if not 0 < f < 101: d = -d; f = at
            at = f; want[f] = 0
        out.append(at)
    return out
''')

if __name__ == '__main__':
    preview(b)
