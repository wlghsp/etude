import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1911: 알고리즘 단원 241(섞어 풀기) 2.
# 겹침 확인: 1161(최근 K 개의 최댓값)·1760(며칠씩 쉬는 점검)·1342(이어진 합)와 다른 문제다. 1838 의 미로(열쇠와 문)와는 상태가 다르다.
b = SetBuilder(1911, '섞어 풀기 2: 한 글자씩 바꾸기, 징검다리 점수, 고리 위의 기간',
               '방법을 알려 주지 않는 문제 세 개입니다. 문제 속의 무엇을 점으로, 무엇을 상태로 볼지부터 스스로 정해 보세요. 제약의 수를 넣어 일의 양을 먼저 계산하면 버릴 방법이 보입니다.',
               'linux', '알고리즘', 241, 401, '🎲',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1911)
b.use_case = '겉모습이 낯선 문제를 이미 아는 모양으로 바꿔 보고, 느린 첫 생각을 어디서 줄일지 스스로 찾을 수 있어요.'

jfn(b, 'fewest_renames', '한 글자씩 바꿔 목표 이름으로', 'start, goal, allowed',
    r'''
서버 이름을 `start` 에서 `goal` 로 바꾸려 합니다. 한 번에 **글자 하나만** 다른 글자로 바꿀 수 있고, 바꾼 이름은 언제나 `allowed` 에 있는 이름이어야 합니다. `goal` 도 `allowed` 에 있어야 합니다.

가장 적게 바꾸면 **몇 번**인지 반환하세요. 바꿀 수 없으면 `-1`, `start` 와 `goal` 이 같으면 0 입니다. `start` 는 `allowed` 에 없어도 됩니다.
''', r'''
1 ≤ 이름의 길이 ≤ 8 (모두 같은 길이, 영어 소문자)
0 ≤ `allowed` 의 길이 ≤ 20,000 (서로 다름)
''',
    [('web', 'dab', ['deb', 'dab', 'wab', 'zzz']), ('aa', 'bb', ['bb'])],
    ['web → deb → dab 으로 `2` 번입니다. web → wab → dab 도 됩니다.', '한 번에 한 글자만 바꿀 수 있는데 `ab` 나 `ba` 가 없어 `-1` 입니다.'],
    '이름을 점으로, 한 글자만 다른 두 이름을 선으로 이으면 어떤 문제인가요? 선을 만들려고 이름 2만 개를 둘씩 견주면 2억 짝입니다. 이름 하나에서 **한 글자만 바꾼 이름**은 많아야 8 × 25 = 200개뿐이니, 그것들이 목록에 있는지 보는 편이 쌉니다.',
    r'''
def solution(start, goal, allowed):
    left = set(allowed)                     # 아직 가 보지 않은 이름
    if start == goal:
        return 0
    if goal not in left:
        return -1
    left.discard(start)
    now, moves = [start], 0
    while now:
        moves += 1
        after = []
        for name in now:
            for i in range(len(name)):
                for c in 'abcdefghijklmnopqrstuvwxyz':
                    other = name[:i] + c + name[i + 1:]
                    if other in left:
                        if other == goal:
                            return moves
                        left.remove(other)  # 처음 닿은 때가 가장 적은 횟수다
                        after.append(other)
        now = after
    return -1
''', r'''
이름마다 200번쯤 확인하므로 O(이름 수 x 길이 x 26). 모두 견주면 이름 수의 제곱이다
그래프를 미리 만들지 않아도 "이웃을 구하는 방법" 만 있으면 너비 우선 탐색을 할 수 있다. 퍼즐의 판 모양, 설정의 조합도 점이 된다
이웃을 이름에서 만들까, 목록에서 찾을까는 두 수(200 과 20,000)를 견줘 정한다
''',
    r'''
def args(r):
    out = [('a', 'a', []), ('a', 'b', []), ('a', 'b', ['b']), ('ab', 'ab', ['cd']), ('abc', 'xyz', ['abz', 'ayz', 'xyz', 'xbz'])]
    for _ in range(15):
        n = r.randint(2, 4)
        f = lambda: ''.join(r.choice('abc') for _ in range(n))
        al = sorted({f() for _ in range(r.randint(3, 40))}); r.shuffle(al)
        out.append((f(), r.choice(al), al))
    return out
''', r'''
def slow(start, goal, allowed):
    INF = 10 ** 9
    d = {w: INF for w in allowed}; d[start] = 0
    ws = list(d); ok = set(allowed)
    near = lambda a, c: sum(x != y for x, y in zip(a, c)) == 1
    for _ in range(len(ws)):
        ch = False
        for a in ws:
            for c in ws:
                if c in ok and near(a, c) and d[a] + 1 < d[c]: d[c] = d[a] + 1; ch = True
        if not ch: break
    if start == goal: return 0
    return d[goal] if goal in ok and d[goal] < INF else -1
''', r'''
def big_args(r):
    al = set()
    while len(al) < 19000: al.add(''.join(r.choice('abcde') for _ in range(7)))
    al = sorted(al); r.shuffle(al)
    return ('aaaaaaa', 'zzzzzzz', al[:18999] + ['zzzzzzz'])
''')

jfn(b, 'stepping_score', '징검다리 점수', 'points, reach',
    r'''
징검다리의 돌마다 점수가 `points` 에 있습니다(음수면 감점). 첫 돌에서 출발해 마지막 돌까지 앞으로만 갑니다. 한 번에 1칸부터 `reach` 칸까지 건너뛸 수 있고, 밟은 돌의 점수를 모두 더합니다. 첫 돌과 마지막 돌은 꼭 밟습니다.

얻을 수 있는 **가장 큰 점수**를 반환하세요.
''', r'''
1 ≤ `points` 의 길이 ≤ 100,000, -10,000 ≤ 점수 ≤ 10,000
1 ≤ `reach` ≤ 100,000
''',
    [([1, -5, -2, 4, 3], 2), ([10, -1, -1, -1, 5], 4), ([3], 7)],
    ['1 → -2 → 4 → 3 으로 `6` 입니다. -5 는 건너뜁니다.', '한 번에 끝까지 뛰어 10 + 5 = `15` 입니다.', '돌이 하나라 첫 돌이자 마지막 돌입니다. `3` 입니다.'],
    '"돌 i 까지 왔을 때의 가장 큰 점수" 는 앞의 `reach` 개 돌 가운데 가장 좋은 것에 오늘 점수를 더한 것입니다. 식은 맞는데 돌마다 `reach` 개를 다시 보면 100억 번입니다. **바로 앞 reach 개 중 가장 큰 값**은 창이 한 칸씩 밀릴 때 어떻게 빨리 구하나요?',
    r'''
def solution(points, reach):
    best = [points[0]] + [0] * (len(points) - 1)
    window = deque([0])                 # 앞의 reach 개 돌 중 쓸모 있는 자리. best 가 큰 것부터 있다
    for i in range(1, len(points)):
        while window[0] < i - reach:    # 너무 멀어진 돌은 버린다
            window.popleft()
        best[i] = points[i] + best[window[0]]
        while window and best[window[-1]] <= best[i]:
            window.pop()                # 더 가깝고 더 좋은 돌이 왔으니 다시 쓸 일이 없다
        window.append(i)
    return best[-1]
''', r'''
돌마다 창에 한 번 들어가고 한 번 나오므로 O(n). 돌마다 앞을 모두 보면 O(n x reach) 다
점화식을 세우는 일과 그 식을 빨리 계산하는 일은 따로다. 식이 "앞 k 개의 최댓값" 꼴이면 창의 최댓값을 구하는 방법을 끼워 넣는다
힙으로 가장 큰 것을 꺼내도 된다. 그때는 O(n log n) 이다
''',
    r'''
def args(r):
    out = [([0], 1), ([-5, -5], 1), ([1, 2, 3], 100000), ([5, -1, -1, -1, 5], 1), ([5, -9, -1, -9, 5], 2)]
    for _ in range(15):
        out.append(([r.randint(-9, 5) for _ in range(r.randint(2, 15))], r.randint(1, 5)))
    return out
''', r'''
def slow(points, reach):
    b = [points[0]]
    for i in range(1, len(points)):
        m = -10 ** 18
        for j in range(max(0, i - reach), i):
            if b[j] > m: m = b[j]
        b.append(m + points[i])
    return b[-1]
''', r'''
def big_args(r): return ([r.randint(-10000, -1) for _ in range(100000)], 50000)
''')

jfn(b, 'ring_streak', '고리 위의 가장 좋은 기간', 'gains',
    r'''
24시간 돌아가는 서비스의 시간대별 이득이 `gains` 에 있습니다. 마지막 시간대 다음은 **다시 첫 시간대**로 이어지는 고리입니다.

이어진 시간대를 하나 이상 골라 이득의 합을 가장 크게 만들 때, 그 합을 반환하세요. 같은 시간대를 두 번 고를 수는 없습니다.
''', r'''
1 ≤ `gains` 의 길이 ≤ 200,000
-10,000 ≤ 이득 ≤ 10,000
''',
    [([5, -3, 4],), ([1, 2, -9, 3],), ([-4, -2, -7],)],
    ['마지막 4 에서 첫 5 로 이어 `9` 입니다. 고리가 아니라면 5 - 3 + 4 = 6 이 가장 큽니다.', '3, 1, 2 로 이어 `6` 입니다.', '하나는 골라야 하니 `-2` 입니다.'],
    '고리의 이음매를 넘어가는 기간을 고르면, **고르지 않은 부분**은 어떤 모양인가요? 고른 것의 합이 가장 크려면 고르지 않은 것의 합은 어떠해야 할까요? 그리고 모두 음수일 때를 따로 조심하세요.',
    r'''
def solution(gains):
    total = 0
    high = low = 0                          # 오늘에서 끝나는 가장 큰 합과 가장 작은 합
    best, worst = gains[0], gains[0]
    for x in gains:
        total += x
        high = max(high + x, x)
        best = max(best, high)
        low = min(low + x, x)
        worst = min(worst, low)
    if best < 0:                            # 모두 음수면 전체에서 전체를 뺀 0 이 나오므로 따로 답한다
        return best
    return max(best, total - worst)         # 이음매를 넘는 기간 = 전체 - 가운데의 가장 작은 기간
''', r'''
한 번 훑어 O(n), 메모리는 수 몇 개다. 시작 시간대마다 고리를 펴서 풀면 O(n²) 이다
이음매를 넘는 것의 나머지는 이음매를 넘지 않는다. 어려운 쪽을 직접 구하지 않고 쉬운 쪽을 구해 전체에서 뺐다
고리를 두 번 이어 붙이는 방법은 길이가 n 을 넘지 않게 막아야 해서 창이 필요하다. 그냥 두 배로 늘려 구하면 같은 시간대를 두 번 고른다
''',
    r'''
def args(r):
    out = [([5],), ([-5],), ([0, 0],), ([-1, -1],), ([3, 3, 3],), ([-2, 5, -2],), ([5, -100, 5, -1],)]
    for _ in range(13):
        out.append(([r.randint(-9, 9) for _ in range(r.randint(2, 14))],))
    return out
''', r'''
def slow(g):
    n = len(g); best = -10 ** 18
    for i in range(n):
        s = 0
        for k in range(n):
            s += g[(i + k) % n]
            if s > best: best = s
    return best
''', r'''
def big_args(r): return ([r.randint(-10000, 10000) for _ in range(200000)],)
''')

b.choice('이웃을 만드는 두 가지 방법',
         '이름의 길이가 8 이고 허락된 이름이 **50개**뿐이라면, 한 글자만 다른 이웃을 찾는 두 방법 중 어느 쪽이 이름 하나에서 덜 일할까요?\n\n- 가: 한 글자를 바꾼 이름을 모두 만들어 집합에 있는지 본다\n- 나: 허락된 이름을 모두 견준다',
         '가는 8자리 × 다른 글자 25개입니다. 나는 이름이 몇 개인가요?',
         ['나. 견줄 이름이 50개뿐이다', '가. 집합에서 찾기는 언제나 더 싸다', '둘은 이름의 수와 상관없이 같다', '가. 이름이 적을수록 만들 것도 적다'], 0,
         '가는 이름이 몇 개든 **200번**, 나는 허락된 이름의 수인 **50번**(이름마다 많아야 8글자 견주기)입니다. 둘 다 이름 하나를 다루는 데 글자를 조금씩 읽으니 이 크기에서는 나가 낫습니다. 2만 개면 거꾸로 가가 100배 낫습니다. '
         '좋은 방법이 정해져 있는 것이 아니라 **어느 수가 작은가**로 정해집니다. 글자의 종류가 26개가 아니라 한자처럼 수만 개라면 가는 거의 쓸 수 없습니다.')

b.choice('고리를 두 번 이어 붙이면',
         '고리 문제를 `gains + gains` 로 이어 붙인 뒤 "가장 큰 이어진 합" 을 그대로 구했습니다. 모든 이득이 3 인 [3, 3, 3] 에서 무엇이 나오나요?',
         '여섯 칸짜리 목록이 되었습니다. 가장 큰 이어진 합은 어디부터 어디까지인가요?',
         ['18. 같은 시간대를 두 번 셌다', '9. 고리를 한 바퀴 돌아 맞게 나온다', '3. 한 시간대만 고른 셈이 된다', '0. 이음매에서 합이 끊어진다'], 0,
         '여섯 칸을 모두 골라 **18** 이 나옵니다. 바른 답은 한 바퀴인 9 입니다. 이어 붙이는 요령은 자주 쓰이지만 "길이가 n 을 넘지 않는다" 는 조건을 함께 지켜야 합니다. '
         '**음수가 섞인 예시만 돌려 보면 이 잘못이 드러나지 않을 때가 많습니다.** 모두 양수, 모두 음수, 하나뿐인 목록은 언제나 직접 넣어 보세요.')

if __name__ == '__main__':
    preview(b)
