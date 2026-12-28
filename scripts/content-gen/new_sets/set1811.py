import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1811: 코딩 인터뷰 단원 221. 틀린 코드를 고치기. 처음 코드가 틀린 코드다(buggy=True). 한 곳만 고치면 된다.
b = SetBuilder(1811, '틀린 코드 고치기: 끝나지 않는 탐색, 안긴 구간, 함께 바뀌는 줄, 건너뛴 값',
               '남이 쓴 코드를 주고 틀린 곳을 찾게 하는 인터뷰도 많습니다. 돌아가는 것처럼 보이지만 한 곳이 틀린 코드 네 개를 읽고, 작은 입력을 손으로 돌려 보며 고칩니다.',
               'linux', '코딩 인터뷰', 221, 1004, '🔧',
               [{"title": "Python 문서: 정렬된 리스트 검색(bisect)", "url": "https://docs.python.org/ko/3/library/bisect.html"},
                {"title": "Python 문서: 다차원 리스트를 만들 때", "url": "https://docs.python.org/ko/3/faq/programming.html#how-do-i-create-a-multidimensional-list"}], 1811)
b.use_case = '코드 리뷰에서 눈에 잘 띄지 않는 버그를 짚고, 어떤 입력에서 드러나는지 예를 들어 말할 수 있어요.'

b.choice('답은 맞았는데',
         '서로 다른 수 가운데 **두 번째로 큰 값**을 구하는 코드입니다. `[3, 9, 5]` 를 넣으니 5 가 나와 맞습니다. 그래도 따라가며 적은 표에 버그가 이미 보입니다. 어디인가요?\n\n```\nfirst = second = -inf\nfor x in xs:\n    if x > first:\n        first = x\n    elif x > second:\n        second = x\n```\n\n```\nx    first   second\n3    3       -inf\n9    9       -inf\n5    9       5\n```',
         '줄마다 "여기까지 본 값 가운데 가장 큰 것과 두 번째로 큰 것" 을 직접 적어 표와 견주세요.',
         ['`x = 3` 줄의 `second`. 3 이어야 한다', '`x = 9` 줄의 `second`. 3 이어야 한다', '`x = 5` 줄의 `first`. 5 여야 한다', '표에는 없다. 다른 입력을 넣어야 보인다'], 1,
         '3 과 9 를 봤으면 두 번째로 큰 값은 3 인데 `-inf` 입니다. 1등이 바뀔 때 **밀려난 1등**을 2등으로 옮기지 않았습니다. 뒤에 온 5 가 우연히 덮어 주어 답만 맞았습니다. `[3, 9]` 나 `[3, 9, 2]` 였다면 틀립니다. 결과만 보면 예시 하나가 통과했다고 넘어가지만, 줄마다 **무엇이 들어 있어야 하는지**를 견주면 맞는 답 속의 버그도 보입니다. 아래의 코드 네 개도 이렇게 읽어 보세요.')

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

b.choice('고친 줄이 망가뜨린 것',
         '응답 시간 기록에서 **평균이 가장 빠른 서버**를 고르는 코드가, 기록이 없는 서버에서 0 으로 나누다 멈췄습니다. 한 줄을 이렇게 고치니 멈추지 않습니다.\n\n```\ndef average(times):\n    # return sum(times) / len(times)\n    return sum(times) / max(len(times), 1)\n\nfastest = min(servers, key=lambda s: average(s.times))\n```\n\n이제 무슨 일이 생기나요?',
         '기록이 없는 서버의 평균은 이제 얼마인가요? 그 값을 받아 쓰는 줄은 무엇을 고르나요?',
         ['기록이 하나뿐인 서버의 평균이 절반으로 나온다', '기록이 많은 서버일수록 평균이 낮게 나온다', '기록이 없는 서버끼리 견주다가 다시 멈춘다', '기록이 없는 서버가 가장 빠른 서버로 뽑힌다'], 3,
         '멈춤이 **조용한 틀린 답**으로 바뀌었습니다. 기록이 없는 서버는 평균 0 이라 늘 1등입니다. 어쩌면 죽어서 기록이 없는 서버입니다. 기록이 없는 서버를 먼저 빼고 고르는 것이 맞습니다. 면접관이 "이제 맞나요?" 라고 물으면 세 가지를 따라가 보이세요. **틀렸던 입력, 맞던 입력, 그리고 바뀐 값을 받아 쓰는 곳**입니다.')

if __name__ == '__main__':
    preview(b)
