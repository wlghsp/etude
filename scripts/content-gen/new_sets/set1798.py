import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1798: 알고리즘 단원 218(확률적 자료구조·표본) 대표 유형. 1778 뒤, 1768 앞. 난수와 해시는 모두 입력으로 주거나 식을 정해 답이 하나다.
b = SetBuilder(1798, '어림 세기 대표 유형: 메모리 k 칸으로 단골 찾기, 지울 수 있는 필터, 비슷한 문서 찾기, 빼고 고르기',
               '모두 적어 둘 수 없을 때 조금만 기억하고 쓸 만한 답을 냅니다. 적은 칸으로 자주 오는 손님을 찾고, 지우기가 되는 블룸 필터를 만들고, 두 문서가 얼마나 비슷한지 몇 개의 수로 견주고, 안 되는 번호를 피해 고르게 뽑습니다.',
               'linux', '알고리즘', 218, 218, '🎲',
               [{"title": "Wikipedia: Misra–Gries heavy hitters algorithm", "url": "https://en.wikipedia.org/wiki/Misra%E2%80%93Gries_heavy_hitters_algorithm"},
                {"title": "Wikipedia: MinHash", "url": "https://en.wikipedia.org/wiki/MinHash"}], 1798)
b.use_case = '모두 저장할 수 없는 양의 데이터에서 자주 나온 것, 본 적 있는 것, 비슷한 것을 적은 메모리로 가려낼 수 있어요.'

b.choice('틀려도 되는 쪽을 고르기',
         '블룸 필터는 "없다" 는 언제나 맞지만 "있다" 는 가끔 틀립니다. 다음 중 이 성질을 **그대로 써도 안전한** 곳은?',
         '"있다" 가 틀렸을 때 무슨 일이 생기는지 하나씩 따져 보세요.',
         ['디스크를 읽기 전에 헛걸음을 거르기', '이미 결제한 주문인지 확인해 막기', '차단된 사용자인지 보고 내쫓기', '쿠폰을 이미 썼는지 보고 거절하기'], 0,
         '디스크 앞에서 틀리면 **한 번 헛걸음**할 뿐 답은 맞습니다. 나머지는 멀쩡한 결제와 사용자를 막습니다. 어림하는 자료구조를 쓸 때는 얼마나 자주 틀리는지보다 **어느 쪽으로 틀리고 그때 무엇이 망가지는지**를 먼저 봅니다. 꼭 막는 데 써야 한다면 "있다" 가 나왔을 때만 진짜 기록을 한 번 더 확인하면 됩니다.')

jfn(b, 'heavy_visitors', '몇 칸만으로 단골 찾기', 'visitors, k',
    r'''
접속 기록 `visitors` 가 있습니다. 전체 n 번 가운데 **n / k 번보다 많이** 나온 이름을 모두 찾아 글자 순서로 반환하세요. 없으면 빈 리스트입니다.

이름마다 개수를 적는 딕셔너리로도 풀리지만, 한 번에 **k - 1 칸보다 많이 적지 않는** 방법으로 풀어 보세요. 기록은 두 번 읽어도 됩니다.
''', r'''
1 ≤ `visitors` 의 길이 ≤ 200,000
2 ≤ `k` ≤ 50
''',
    [(['a', 'b', 'a', 'c', 'a', 'b', 'a', 'b'], 3),
     (['x', 'y'], 2)],
    ['8 / 3 = 2.67 보다 많이 나온 것은 4번의 a 와 3번의 b 입니다.',
     '2 / 2 = 1 보다 많아야 하는데 둘 다 1번이라 없습니다.'],
    '칸에 있는 이름이 오면 1 을 더하고, 빈칸이 있으면 새로 적습니다. 칸이 꽉 찼는데 새 이름이 오면 **모든 칸에서 1 씩 빼고** 0 이 된 것은 지웁니다. 새 이름도 버립니다. 이렇게 서로 다른 k 개를 한꺼번에 지우는 일은 많아야 n / k 번이라, 그보다 많이 나온 이름은 반드시 남습니다. 남은 것이 진짜인지는 다시 한번 세어 확인합니다.',
    r'''
def solution(visitors, k):
    slots = {}                              # 많아야 k - 1 칸
    for name in visitors:
        if name in slots:
            slots[name] += 1
        elif len(slots) < k - 1:
            slots[name] = 1
        else:                               # 서로 다른 k 개를 하나씩 지운 셈
            slots = {x: c - 1 for x, c in slots.items() if c > 1}
    count = Counter(name for name in visitors if name in slots)
    return sorted(name for name, c in count.items() if c * k > len(visitors))
''', r'''
메모리는 k - 1 칸. 이름이 1억 가지여도 같다
k = 2 면 한 칸으로 과반을 찾는 방법이 된다. 첫 번째 읽기의 수는 실제보다 작을 수 있어 두 번째로 센다
''',
    r'''
def args(r):
    out = [(['a'], 2), (['a', 'b', 'c'], 2), (['a', 'a', 'b'], 2), (['b', 'a'], 3), (['c', 'a', 'b', 'c'], 4)]
    for n, k, abc in ((12, 3, 'abc'), (30, 4, 'abcde'), (100, 5, 'abcdefg'), (300, 9, 'aaabbcdefghijklm'), (200, 3, 'aaabbbcd')): out.append(([r.choice(abc) for _ in range(n)], k))
    return out
''', r'''
def slow(v, k):
    out = []
    for x in v:
        c = 0
        for y in v: c += x == y
        if c * k > len(v) and x not in out: out.append(x)
    return sorted(out)
''', r'''
def big_args(r): return ([r.choice(['bot', 'crawl', 'u%d' % r.randrange(100000), 'u%d' % r.randrange(100000)]) for _ in range(200000)], 10)
''')

jfn(b, 'delete_filter', '지울 수 있는 블룸 필터', 'size, commands',
    r'''
칸이 `size` 개인 필터를 만듭니다. 번호 x 는 세 칸 `x % size`, `(x × 7 + 1) % size`, `(x × 31 + 5) % size` 를 씁니다. 세 칸 가운데 **같은 칸이 있으면 한 번만** 씁니다.

칸마다 비트 대신 **수**를 적습니다.

- `["add", x]`: x 의 칸마다 1 을 더한다
- `["remove", x]`: x 의 칸마다 1 을 뺀다 (넣은 적 있는 것만 온다)
- `["check", x]`: x 의 칸이 모두 1 이상이면 `True`

`check` 의 답을 차례로 담아 반환하세요. 실제로 넣지 않았어도 필터의 답 그대로 `True` 여야 합니다.
''', r'''
1 ≤ `size` ≤ 100,000, 1 ≤ `commands` 의 길이 ≤ 20,000
0 ≤ x ≤ 1,000,000,000
''',
    [(10, [['add', 3], ['check', 3], ['check', 8], ['add', 12], ['remove', 3], ['check', 3], ['check', 12]]),
     (10, [['add', 1], ['add', 7], ['check', 6]])],
    ['3 은 3, 2, 8 번 칸을 씁니다. 8 은 8, 7, 3 번이라 7 번이 비어 `False` 입니다. 12 는 2, 5, 7 번에 더합니다. 3 을 지우면 3, 8 번 칸이 0 이 되어 `False`, 함께 쓰던 2 번 칸은 1 이 남아 12 는 여전히 `True` 입니다.',
     '1 은 1, 8, 6 번, 7 은 7, 0, 2 번 칸을 씁니다. 6 은 6, 3, 1 번이라 3 번이 비어 `False` 입니다.'],
    '비트였다면 x 를 지울 때 다른 것과 **함께 쓰던 칸**까지 꺼져, 넣은 것을 "없다" 고 하게 됩니다. 수를 적으면 몇 개가 쓰는지 알 수 있습니다. 세 칸을 `set` 으로 만들면 겹치는 칸이 한 번만 남습니다.',
    r'''
def solution(size, commands):
    count = [0] * size

    def cells(x):
        return {x % size, (x * 7 + 1) % size, (x * 31 + 5) % size}

    answer = []
    for kind, x in commands:
        if kind == 'check':
            answer.append(all(count[c] > 0 for c in cells(x)))
        else:
            d = 1 if kind == 'add' else -1
            for c in cells(x):
                count[c] += d
    return answer
''', r'''
명령마다 세 칸. 비트 하나 대신 수를 적느라 메모리가 몇 배 든다(보통 칸마다 4비트)
넣은 적 없는 것을 지우면 남의 칸이 줄어 "없다" 가 틀리게 된다. 지우기는 확실히 넣은 것에만 한다
''',
    r'''
def mk(r, size, m, h):
    out, bag = [], []
    for _ in range(m):
        k = r.random()
        if k < .3: x = r.randrange(h); bag.append(x); out.append(['add', x])
        elif k < .5 and bag: out.append(['remove', bag.pop(r.randrange(len(bag)))])
        else: out.append(['check', r.choice(bag) if bag and r.random() < .4 else r.randrange(h)])
    return (size, out)
def args(r): return [mk(r, 1, 12, 5), mk(r, 7, 30, 30), mk(r, 50, 100, 90), mk(r, 64, 300, 1000), mk(r, 101, 300, 10 ** 9)]
''', r'''
def slow(n, cs):
    f = lambda x: [x % n, (x * 7 + 1) % n, (x * 31 + 5) % n]
    bag, out = [], []
    for k, x in cs:
        if k == 'add': bag.append(x)
        elif k == 'remove': bag.remove(x)
        else: used = [c for y in bag for c in f(y)]; out.append(all(c in used for c in f(x)))
    return out
''')

b.choice('두 서버의 방문자 수를 더하면',
         '오늘 서로 다른 방문자가 서버 A 에는 1,000명, 서버 B 에는 800명이었습니다. 두 서버를 합친 **서로 다른 방문자 수**에 대해 맞는 말은 무엇인가요?',
         '같은 사람이 두 서버에 모두 들렀을 수도 있습니다. 겹친 사람이 가장 많은 경우와 하나도 없는 경우를 생각해 보세요.',
         ['1,000명에서 1,800명 사이이고, 두 수만으로는 모른다', '두 서버의 수를 더하면 되니 1,800명이다', '더 큰 쪽만 남기면 되니 1,000명이다', '둘의 평균을 내면 되니 900명이다'], 0,
         'B 의 800명이 모두 A 에도 왔다면 1,000명, 아무도 겹치지 않으면 1,800명입니다. **"서로 다른 것의 수" 는 더할 수 없습니다.** 날마다의 방문자 수를 모두 더해도 한 달 방문자 수가 아닌 것과 같습니다. '
         '그래서 수 대신 **합칠 수 있는 것**을 남겨 둡니다. 방문자 집합은 합집합으로 합치고, 하이퍼로그로그는 칸마다 더 큰 값을 고르면 두 서버를 처음부터 함께 센 것과 똑같은 표가 됩니다. 합계나 최댓값은 수만 남겨도 합칠 수 있습니다.')

jfn(b, 'similar_docs', '몇 개의 수로 비슷한 정도 재기', 'left, right, salts',
    r'''
낱말 번호의 목록 `left` 와 `right` 가 얼마나 비슷한지, 전부 견주지 않고 어림합니다. `salts` 의 `[a, b]` 마다 해시 `h(x) = (a × x + b) % 1,000,003` 을 만들어 두 목록에서 **가장 작은 해시**를 각각 구합니다.

두 최솟값이 **같았던 해시의 비율**을 백분율로 반환하세요. 소수점 아래는 버립니다.
''', r'''
1 ≤ `left`, `right` 의 길이 ≤ 10,000, 1 ≤ `salts` 의 길이 ≤ 100
1 ≤ a ≤ 1,000,002, 0 ≤ b ≤ 1,000,002
0 ≤ 낱말 번호 ≤ 1,000,000
''',
    [([1, 2, 3], [2, 3, 4], [[1, 0], [5, 7], [1000002, 0], [500000, 3]]),
     ([5, 5], [5], [[3, 1]])],
    ['- `[1, 0]`: 최솟값 1 과 2 로 다릅니다.\n- `[5, 7]`: 12 와 17 로 다릅니다.\n- `[1000002, 0]`: 1000000 과 999999 로 다릅니다.\n- `[500000, 3]`: 2 의 해시 1000003 을 나눈 나머지 0 이 둘 다 가장 작아 같습니다.\n\n넷 중 하나라 `25` 입니다.',
     '같은 낱말이 되풀이되어도 최솟값은 같아 `100` 입니다.'],
    '해시마다 `min(h(x) for x in left)` 와 right 의 최솟값을 견주면 됩니다. 두 목록을 합친 것에서 가장 작은 해시를 가진 낱말이 **둘 다에 있을 때만** 최솟값이 같습니다. 그래서 같을 확률이 (겹치는 낱말의 수) / (합친 낱말의 수) 가 됩니다.',
    r'''
def solution(left, right, salts):
    left, right = set(left), set(right)
    same = 0
    for a, b in salts:
        x = min((a * w + b) % 1000003 for w in left)
        y = min((a * w + b) % 1000003 for w in right)
        same += x == y
    return same * 100 // len(salts)
''', r'''
문서마다 최솟값 100개만 적어 두면, 두 문서를 견줄 때 원문을 다시 읽지 않고 100번만 견준다
문서가 100만 개여도 저장하는 것은 문서마다 수 100개다. 해시가 많을수록 어림이 정확해진다
''',
    r'''
def args(r):
    out = []
    for n, m, h in ((1, 4, 3), (5, 10, 9), (30, 50, 60), (100, 100, 150)):
        base = [r.randrange(h) for _ in range(n)]; out += [(base, [r.randrange(h) if r.random() < p else x for x in base], [[r.randint(1, 1000002), r.randint(0, 1000002)] for _ in range(m)]) for p in (.1, .6)]
    return out
''', r'''
def slow(p, q, s):
    c = 0
    for a, b in s:
        m = [None, None]
        for i, ws in enumerate((p, q)):
            for w in ws:
                h = (a * w + b) % 1000003
                if m[i] is None or h < m[i]: m[i] = h
        c += m[0] == m[1]
    return int(c * 100 / len(s) + 1e-9)
''')

jfn(b, 'pick_allowed', '안 되는 번호를 빼고 고르기', 'n, banned, rolls',
    r'''
0 부터 `n - 1` 까지의 번호 중 `banned` 에 없는 것을 하나씩 고릅니다. `rolls` 의 수 하나로 번호 하나를 정하되 **허락된 번호가 모두 같은 확률**이어야 합니다.

허락된 번호가 m 개일 때 수 x(0 ≤ x < m)에 이렇게 번호를 짝지으세요.

- x 가 허락된 번호면 x 를 고른다
- x 가 안 되는 번호면, **m 이상인 허락된 번호**를 고른다. m 보다 작은 안 되는 번호들을 작은 것부터, m 이상인 허락된 번호들을 작은 것부터 세워 순서대로 짝짓는다

고른 번호를 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 1,000,000,000, 0 ≤ `banned` 의 길이 ≤ 50,000 (서로 다르고 n 보다 작음)
허락된 번호는 하나 이상, 1 ≤ `rolls` 의 길이 ≤ 50,000
''',
    [(7, [5, 1, 2], [0, 1, 2, 3]),
     (3, [], [2, 0])],
    ['허락된 것은 0, 3, 4, 6 네 개라 m 은 4 입니다. 4 보다 작은 안 되는 번호 1, 2 를 4 이상인 허락된 4, 6 과 짝지어 `[0, 4, 6, 3]` 입니다.',
     '안 되는 번호가 없어 나온 수 그대로입니다.'],
    'm 보다 작은 안 되는 번호의 수와 m 이상인 허락된 번호의 수는 **언제나 같습니다**. 짝을 딕셔너리에 미리 적어 두면 고를 때마다 한 번만 찾으면 됩니다. n 이 10억이니 허락된 번호를 모두 만들면 안 되고, m 부터 n - 1 까지만 보세요. 그 구간의 길이는 banned 의 길이와 같습니다.',
    r'''
def solution(n, banned, rolls):
    bad = set(banned)
    m = n - len(bad)
    spare = (x for x in range(m, n) if x not in bad)    # m 이상인 허락된 번호를 작은 것부터
    pair = {x: next(spare) for x in sorted(bad) if x < m}
    return [pair.get(x, x) for x in rolls]
''', r'''
준비 O(b log b), 고를 때마다 O(1). 메모리는 안 되는 번호의 수만큼이다
안 되는 번호가 나오면 다시 뽑는 방법도 고르지만, 대부분이 안 되는 번호면 몇 번을 뽑을지 알 수 없다
''',
    r'''
def args(r):
    out = [(1, [], [0]), (5, [0, 1, 2, 3], [0, 0]), (5, [4, 3], [0, 1, 2])]
    for n in (6, 10, 30, 200):
        for q in (.3, .8):
            b = r.sample(range(n), int(n * q)); m = n - len(b); out.append((n, b, [r.randrange(m) for _ in range(30)]))
    return out
''', r'''
def slow(n, b, rolls):
    ok = [x for x in range(n) if x not in b]; m = len(ok); low = [x for x in range(m) if x in b]; high = [x for x in ok if x >= m]
    return [high[low.index(x)] if x in low else x for x in rolls]
''', r'''
def big_args(r):
    n = 10 ** 9; b = r.sample(range(n), 50000); return (n, b, [r.randrange(n - 50000) for _ in range(50000)])
''')

b.choice('바로 옆 번호로 미루면 공평할까',
         '안 되는 번호가 나오면 **다음 허락된 번호**를 고르기로 했습니다. 번호가 0 ~ 9 이고 3, 4, 5 가 안 된다면 6 이 나올 확률은 얼마일까요?',
         '6 을 고르게 되는 수를 모두 적어 보세요.',
         ['다른 번호의 네 배', '다른 번호와 똑같다', '다른 번호의 두 배', '다른 번호의 절반'], 0,
         '3, 4, 5, 6 이 모두 6 으로 이어져 10분의 4 입니다. 서버를 고를 때 이렇게 하면 죽은 서버들 **바로 뒤의 서버 하나**에 요청이 몰려 그 서버도 죽습니다. 일관된 해싱에서 서버마다 고리 위에 여러 자리를 주는 것(가상 노드)이 바로 이 쏠림을 막기 위해서입니다. 겉보기에 무작위여도 **결과마다 몇 가지 길로 이어지는지** 세어 봐야 합니다.')

if __name__ == '__main__':
    preview(b)
