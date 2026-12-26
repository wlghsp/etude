import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1811: 코딩 인터뷰 단원 221. 틀린 코드를 고치기. 처음 코드가 틀린 코드다(buggy=True). 한 곳만 고치면 된다.
b = SetBuilder(1811, '틀린 코드 고치기: 끝나지 않는 탐색, 안긴 구간, 함께 바뀌는 줄, 건너뛴 값',
               '남이 쓴 코드를 주고 틀린 곳을 찾게 하는 인터뷰도 많습니다. 돌아가는 것처럼 보이지만 한 곳이 틀린 코드 네 개를 읽고, 작은 입력을 손으로 돌려 보며 고칩니다.',
               'linux', '코딩 인터뷰', 221, 1004, '🔧',
               [{"title": "Python 문서: 정렬된 리스트 검색(bisect)", "url": "https://docs.python.org/ko/3/library/bisect.html"},
                {"title": "Python 문서: 다차원 리스트를 만들 때", "url": "https://docs.python.org/ko/3/faq/programming.html#how-do-i-create-a-multidimensional-list"}], 1811)
b.use_case = '코드 리뷰에서 눈에 잘 띄지 않는 버그를 짚고, 어떤 입력에서 드러나는지 예를 들어 말할 수 있어요.'

b.choice('어디부터 읽을까',
         '틀린 코드를 받았습니다. 스무 줄쯤 됩니다. 버그를 가장 빨리 찾는 방법은 무엇인가요?',
         '눈으로만 읽으면 쓴 사람이 하려던 일이 보일 뿐, 실제로 하는 일은 보이지 않습니다.',
         ['첫 줄부터 문법이 맞는지 훑는다', '의심스러운 줄을 하나씩 바꿔 가며 다시 돌린다', '작은 입력을 정해 변수 값을 적으며 따라간다', '같은 일을 하는 코드를 처음부터 새로 쓴다'], 2,
         '작은 입력으로 변수 값을 적어 가면 **생각과 달라지는 첫 줄**이 곧 버그입니다. 아무 줄이나 바꿔 보면 우연히 통과해도 까닭을 말할 수 없습니다. 입력은 경계에 있는 것(값 하나, 모두 같은 값, 서로 안긴 구간)이 좋습니다.')

jfn(b, 'last_not_over', '끝나지 않는 이진 탐색', 'prices, budget',
    r'''
오름차순으로 정렬된 가격표 `prices` 에서 `budget` 을 **넘지 않는 마지막 값의 자리**를 반환하는 코드입니다. 그런 값이 없으면 `-1` 입니다.

그런데 어떤 입력에서는 **끝나지 않습니다.** 틀린 곳을 찾아 고치세요. 한 줄만 고치면 됩니다.
''', r'''
0 ≤ `prices` 의 길이 ≤ 200,000 (같은 값이 있을 수 있음)
''',
    [([100, 200, 200, 300], 250),
     ([500, 700], 400)],
    ['250 을 넘지 않는 마지막 값은 자리 `2` 의 200 입니다.',
     '모두 400 을 넘어 `-1` 입니다.'],
    '`low = 2`, `high = 3` 일 때 `mid` 는 얼마인가요? 그때 `low = mid` 를 하면 무엇이 바뀌나요? 둘이 이웃할 때 가운데를 **어느 쪽으로 올릴지** 생각해 보세요.',
    r'''
def solution(prices, budget):
    low, high = -1, len(prices) - 1      # 답은 low 이상 high 이하
    while low < high:
        mid = (low + high + 1) // 2      # 위쪽으로 올려, 이웃할 때 high 를 고른다
        if prices[mid] <= budget:
            low = mid
        else:
            high = mid - 1
    return low
''', r'''
`low = mid` 로 좁히는데 mid 가 low 와 같으면 아무것도 줄지 않아 영원히 돈다
외우는 법: `low = mid` 를 쓰면 가운데를 올리고, `high = mid` 를 쓰면 가운데를 내린다
인터뷰에서라면: 값이 두 개 남았을 때를 손으로 돌려 보이면 버그와 고친 까닭이 한 번에 설명된다
''',
    r'''
def args(r):
    out = [([], 5), ([3], 3), ([3], 2), ([1, 1, 1], 1), ([1, 2], 1), ([1, 2], 2)]
    for n in (3, 5, 8, 50, 400): out += [(sorted(r.randint(1, 2 * n) for _ in range(n)), r.randint(0, 2 * n)) for _ in range(2)]
    return out
''', r'''
def slow(p, b):
    out = -1
    for i, x in enumerate(p):
        if x <= b: out = i
    return out
''', start=r'''
def solution(prices, budget):
    low, high = -1, len(prices) - 1      # 답은 low 이상 high 이하
    while low < high:
        mid = (low + high) // 2
        if prices[mid] <= budget:
            low = mid
        else:
            high = mid - 1
    return low
''', buggy=True)

jfn(b, 'longest_busy', '가장 길게 이어진 가동 시간', 'jobs',
    r'''
기계가 돌아간 시간대가 `jobs` 에 `[시작, 끝]` 으로 섞여 있습니다. 겹치거나 맞닿은 시간대는 이어진 것으로 봅니다. **한 번도 쉬지 않고 돌아간 가장 긴 시간**을 반환하는 코드입니다.

예시는 맞는데 어떤 입력에서는 답이 틀립니다. 찾아 고치세요. 한 줄만 고치면 됩니다.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 50,000
0 ≤ 시작 < 끝 ≤ 10^9
''',
    [([[1, 4], [3, 6], [9, 11]],),
     ([[5, 7], [1, 2], [7, 8]],)],
    ['1~4 와 3~6 이 이어져 1~6, 길이 `5` 입니다.',
     '5~7 과 7~8 이 맞닿아 5~8, 길이 `3` 입니다.'],
    '예시에서는 나중에 시작한 것이 늘 더 늦게 끝납니다. 긴 시간대 하나가 짧은 것을 **통째로 품고 있으면** `end` 는 어떻게 되나요? `[[1, 10], [2, 3], [9, 12]]` 로 돌려 보세요.',
    r'''
def solution(jobs):
    jobs = sorted(jobs)
    best = 0
    start, end = jobs[0]
    for s, e in jobs:
        if s > end:                      # 사이가 비었다. 새로 시작한다
            start, end = s, e
        else:
            end = max(end, e)            # 안에 품긴 것이면 끝이 줄어들면 안 된다
        best = max(best, end - start)
    return best
''', r'''
정렬이 O(n log n), 훑기는 O(n)
시작 순서로 세우면 시작은 늘 커지지만 끝은 그렇지 않다. 정렬한 뒤에 무엇이 보장되고 무엇이 안 되는지 말해 보자
인터뷰에서라면: 겹치지 않음, 걸침, 품김 세 가지를 하나씩 그려 확인하겠다고 말한다
''',
    r'''
def args(r):
    out = [([[1, 10], [2, 3], [9, 12]],), ([[1, 10], [2, 3]],), ([[3, 4]],), ([[1, 2], [3, 4]],), ([[1, 5], [1, 2]],)]
    for n in (4, 8, 30, 200):
        for _ in range(2): out.append(([[s, s + r.randint(1, 9 if r.random() < .8 else 40)] for s in (r.randrange(n * 6) for _ in range(n))],))
    return out
''', r'''
def slow(jobs):
    top = 2 * max(e for _, e in jobs) + 2; on = [False] * (top + 1)
    for s, e in jobs:
        for i in range(2 * s, 2 * e + 1): on[i] = True
    best = run = 0
    for x in on:
        run = run + 1 if x else 0; best = max(best, run)
    return (best - 1) // 2
''', start=r'''
def solution(jobs):
    jobs = sorted(jobs)
    best = 0
    start, end = jobs[0]
    for s, e in jobs:
        if s > end:                      # 사이가 비었다. 새로 시작한다
            start, end = s, e
        else:
            end = e
        best = max(best, end - start)
    return best
''', buggy=True)

jfn(b, 'seat_board', '한 자리를 팔았는데 모든 줄에 칠해진다', 'rows, cols, sold',
    r'''
좌석이 `rows` 줄, `cols` 칸 있습니다. `sold` 에는 팔린 자리 `[줄, 칸]` 이 0 부터 센 번호로 들어 있습니다. 줄마다 빈자리를 `.`, 팔린 자리를 `#` 으로 적은 글자열을 위에서부터 담아 반환하는 코드입니다.

자리 하나를 팔았는데 **모든 줄의 같은 칸이 팔린 것으로** 나옵니다. 고치세요.
''', r'''
1 ≤ `rows`, `cols` ≤ 200
0 ≤ `sold` 의 길이 ≤ 5,000 (같은 자리가 두 번 나올 수 있음)
''',
    [(2, 3, [[0, 1]]),
     (3, 2, [[0, 0], [2, 1], [0, 0]])],
    ['0번 줄 1번 칸만 팔려 `.#.` 과 `...` 입니다.',
     '0번 줄 0번 칸과 2번 줄 1번 칸이 팔렸습니다. 같은 자리가 두 번 나와도 그대로입니다.'],
    '`[줄] * 3` 은 줄을 세 개 **새로 만드는 것이 아니라** 같은 줄을 세 번 가리킵니다. 줄마다 새 리스트가 생기게 하려면 어떻게 적어야 할까요?',
    r'''
def solution(rows, cols, sold):
    board = [['.'] * cols for _ in range(rows)]   # 줄마다 새 리스트를 만든다
    for r, c in sold:
        board[r][c] = '#'
    return [''.join(line) for line in board]
''', r'''
안쪽의 `['.'] * cols` 는 괜찮다. 글자는 바꿔 치울 뿐 그 자리에서 고쳐지지 않기 때문이다
같은 일이 함수의 기본값 `def f(box=[])` 과 딕셔너리의 `fromkeys(names, [])` 에서도 생긴다
인터뷰에서라면: "복사인가, 같은 것을 가리키는가" 를 말로 구분하면 언어를 안다는 것이 드러난다
''',
    r'''
def args(r): return [(1, 1, []), (1, 1, [[0, 0]]), (2, 2, [])] + [(a, c, [[r.randrange(a), r.randrange(c)] for _ in range(k)]) for a, c, k in ((2, 5, 3), (4, 4, 6), (7, 3, 9), (30, 20, 100), (200, 200, 5000))]
''', r'''
def slow(a, c, sold):
    s = {(x, y) for x, y in sold}
    return [''.join('#' if (i, j) in s else '.' for j in range(c)) for i in range(a)]
''', start=r'''
def solution(rows, cols, sold):
    board = [['.'] * cols] * rows
    for r, c in sold:
        board[r][c] = '#'
    return [''.join(line) for line in board]
''', buggy=True)

jfn(b, 'keep_active', '지웠는데 남아 있는 세션', 'sessions, now, limit',
    r'''
`sessions` 는 `[이름, 마지막으로 쓴 시각]` 의 목록입니다. 지금 시각 `now` 까지 `limit` 초 **넘게** 쓰지 않은 세션을 **지우고**, 남은 이름을 원래 순서대로 반환하는 코드입니다. 딱 `limit` 초면 남깁니다.

지워야 할 세션이 가끔 살아남습니다. 고치세요.
''', r'''
0 ≤ `sessions` 의 길이 ≤ 100,000
0 ≤ 시각 ≤ `now` ≤ 10^9, 0 ≤ `limit`
''',
    [([['kim', 95], ['lee', 20], ['park', 90]], 100, 30),
     ([['kim', 70], ['lee', 69]], 100, 30)],
    ['lee 는 80초를 쓰지 않아 지웁니다. `kim`, `park` 이 남습니다.',
     'kim 은 딱 30초라 남고, lee 는 31초라 지웁니다.'],
    '목록을 앞에서부터 훑는 동안 그 목록에서 하나를 빼면 뒤의 것이 한 칸씩 당겨집니다. 그러면 바로 **다음** 것은 어떻게 되나요? 지울 사람 둘이 나란히 있는 경우를 손으로 돌려 보세요.',
    r'''
def solution(sessions, now, limit):
    return [name for name, used in sessions if now - used <= limit]
''', r'''
O(n). 훑는 목록을 고치지 않고 남길 것을 새로 담는다
`remove` 는 앞에서부터 찾아 지우고 당기니 한 번에 O(n) 이다. 모두 지워야 하면 O(n²) 이라 느리기까지 하다
인터뷰에서라면: "이웃한 두 개를 지워야 할 때 하나를 건너뜁니다" 처럼 드러나는 입력을 먼저 말한다
''',
    r'''
def args(r):
    out = [([], 5, 1), ([['a', 0], ['b', 0]], 9, 3), ([['a', 0], ['b', 0], ['c', 9], ['d', 1]], 9, 3), ([['a', 5]], 5, 0), ([['a', 1], ['a', 9]], 9, 2)]
    for n in (5, 9, 40, 300):
        now = 1000
        for _ in range(2): out.append(([['u%d' % i, r.randint(0, now)] for i in range(n)], now, r.choice([200, 500, 700])))
    return out
''', r'''
def slow(s, now, limit):
    out = []; i = 0
    while i < len(s):
        if not (s[i][1] + limit < now): out.append(s[i][0])
        i += 1
    return out
''', start=r'''
def solution(sessions, now, limit):
    for session in sessions:
        name, used = session
        if now - used > limit:
            sessions.remove(session)
    return [name for name, used in sessions]
''', buggy=True)

b.choice('고친 뒤에 할 말',
         '버그를 찾아 한 줄을 고쳤습니다. 면접관이 "이제 맞나요?" 라고 묻습니다. 가장 좋은 대답은 무엇인가요?',
         '고치기 전에 틀렸던 입력이 이제 맞는지, 전에 맞던 입력이 여전히 맞는지 둘 다 보여 주어야 합니다.',
         ['"네, 한 줄만 바꿨으니 다른 곳은 그대로입니다."', '"아마 맞을 텐데 실제로 돌려 봐야 확실합니다."', '"테스트를 더 많이 만들면 알 수 있을 것 같아요."', '"틀렸던 입력과 원래 맞던 입력을 하나씩 따라가 볼게요."'], 3,
         '고친 코드가 틀렸던 입력에서 맞는지, 맞던 입력을 망가뜨리지 않았는지 **둘 다** 손으로 보여 주면 됩니다. "한 줄만 바꿨으니" 는 근거가 아닙니다. 한 줄이 다른 경우를 망가뜨리는 일은 흔합니다. 실무에서도 버그를 고칠 때는 틀렸던 입력을 테스트로 남깁니다.')

if __name__ == '__main__':
    preview(b)
