import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1817: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 5번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1817, '모의 코딩 인터뷰 5 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 번째 문제는 주어진 것에서 규칙을 뽑아내야 합니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1015, '🔡',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1817)
b.time_limit = 45 * 60
b.use_case = '처음 보는 이야기에서 무엇이 주어졌고 무엇을 구하는지 가려내고, 답이 없는 경우까지 다룰 수 있어요.'

jfn(b, 'sudoku_ok', '지금까지 맞게 쓴 스도쿠', 'grid',
    r'''
풀고 있는 스도쿠 판 `grid` 가 있습니다. 아홉 줄이고, 한 줄은 아홉 글자입니다. 빈칸은 `.` 입니다.

**지금까지 쓴 숫자가 규칙을 어기지 않았으면** `True`, 어겼으면 `False` 를 반환하세요. 규칙은 가로 한 줄, 세로 한 줄, 굵은 선으로 나뉜 3 × 3 칸 안에 같은 숫자가 두 번 나오지 않는 것입니다. 끝까지 풀 수 있는지는 묻지 않습니다.
''', r'''
`grid` 는 늘 9 줄, 한 줄은 9 글자 (`1` ~ `9` 와 `.`)
''',
    [(['....62..8', '7.4......', '.1...5.3.', '2..9....4', '..6.4.1..', '9....1..7', '.8.5...2.', '......7.3', '4..38....'],),
     (['1........', '.........', '..1......', '.........', '.........', '.........', '.........', '.........', '.........'],)],
    ['어느 줄에도 어느 3 × 3 칸에도 같은 숫자가 없어 `True` 입니다.',
     '가로와 세로로는 겹치지 않지만, 왼쪽 위 3 × 3 칸에 1 이 두 번 있어 `False` 입니다.'],
    '칸 (r, c) 가 몇 번째 3 × 3 에 들어가는지 r // 3 과 c // 3 으로 말할 수 있습니다.',
    r'''
def solution(grid):
    seen = set()
    for r in range(9):
        for c in range(9):
            digit = grid[r][c]
            if digit == '.':
                continue
            marks = [('row', r, digit), ('col', c, digit), ('box', r // 3, c // 3, digit)]
            if any(mark in seen for mark in marks):
                return False
            seen.update(marks)
    return True
''', r'''
칸이 81개로 정해져 있어 시간도 메모리도 상수다. n × n 판이라면 O(n²)
인터뷰에서라면
- 세 규칙을 따로 세 번 훑어도 된다. 한 번에 하고 싶으면 "어느 묶음의 어떤 숫자" 를 이름표로 만들어 집합 하나에 넣는다
- 먼저 묻기: 풀 수 있는지도 보나, 지금까지 쓴 것만 보나? 답이 전혀 다른 문제가 된다
- 이어질 질문: "빈칸을 채워 주세요" 라면 이 검사를 써서 하나씩 놓아 보고 되돌리는 백트래킹이다
''',
    r'''
def args(r):
    def full():
        d = list('123456789'); r.shuffle(d)
        rows = [g * 3 + x for g in r.sample(range(3), 3) for x in r.sample(range(3), 3)]; cols = [g * 3 + x for g in r.sample(range(3), 3) for x in r.sample(range(3), 3)]
        return [[d[(3 * (y % 3) + y // 3 + x) % 9] for x in cols] for y in rows]
    out = [(['.' * 9] * 9,)]
    for keep, bad in ((1, 0), (1, 1), (.5, 0), (.5, 1), (.4, 0), (.4, 1), (.3, 1), (.3, 0), (.6, 1)):
        g = [[x if r.random() < keep else '.' for x in l] for l in full()]
        if bad:
            a = r.choice([(y, x) for y in range(9) for x in range(9) if g[y][x] != '.']); g[a[0] // 3 * 3 + r.choice([v for v in range(3) if v != a[0] % 3])][a[1] // 3 * 3 + r.choice([v for v in range(3) if v != a[1] % 3])] = g[a[0]][a[1]]
        out.append(([''.join(l) for l in g],))
    for y, x in ((0, 7), (7, 0)): g = [['.'] * 9 for _ in range(9)]; g[0][0] = g[y][x] = '4'; out.append(([''.join(l) for l in g],))
    return out
''', r'''
def slow(g):
    cells = [(y, x) for y in range(9) for x in range(9) if g[y][x] != '.']
    return not any(a < b and g[a[0]][a[1]] == g[b[0]][b[1]] and (a[0] == b[0] or a[1] == b[1] or (a[0] // 3, a[1] // 3) == (b[0] // 3, b[1] // 3)) for a in cells for b in cells)
''')

jfn(b, 'letter_order', '모르는 언어의 글자 순서', 'words',
    r'''
글자는 영어 소문자이지만 **글자의 순서가 다른** 언어가 있습니다. `words` 는 그 언어의 사전에 실린 차례 그대로입니다.

`words` 에 나온 모든 글자를 그 언어의 순서대로 이어 붙여 반환하세요.

- 단서가 모자라 여러 순서가 될 수 있으면, 그 가운데 **영어 사전에서 가장 앞서는** 것을 반환합니다.
- 어떤 순서로도 이런 사전이 나올 수 없으면 빈 글자열 `""` 을 반환합니다.

여느 사전처럼, 한 낱말이 다른 낱말의 앞부분이면 짧은 쪽이 먼저입니다.
''', r'''
1 ≤ `words` 의 길이 ≤ 20,000
1 ≤ 낱말의 길이 ≤ 20
''',
    [(['ca', 'cb', 'ab'],),
     (['x', 'y', 'x'],)],
    ['ca 와 cb 에서 a 가 b 앞, cb 와 ab 에서 c 가 a 앞이라 `cab` 입니다.',
     'x 가 y 앞이면서 y 가 x 앞일 수는 없어 `""` 입니다.'],
    '이웃한 두 낱말에서 처음으로 다른 글자 한 쌍만 순서를 알려 줍니다. 그 쌍들을 모으면 무엇이 되나요?',
    r'''
def solution(words):
    after = {letter: set() for word in words for letter in word}
    waiting = {letter: 0 for letter in after}        # 나보다 앞서야 하는 글자 수
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                if b not in after[a]:
                    after[a].add(b)
                    waiting[b] += 1
                break                                # 그 뒤의 글자는 아무것도 알려 주지 않는다
        else:
            if len(first) > len(second):             # 앞부분인 짧은 낱말이 뒤에 왔다
                return ''

    ready = [letter for letter in waiting if waiting[letter] == 0]
    heapify(ready)                                   # 놓을 수 있는 것 가운데 영어로 앞서는 것부터
    order = []
    while ready:
        letter = heappop(ready)
        order.append(letter)
        for later in after[letter]:
            waiting[later] -= 1
            if waiting[later] == 0:
                heappush(ready, later)
    return ''.join(order) if len(order) == len(after) else ''
''', r'''
시간 O(전체 글자 수). 글자가 26개뿐이라 순서를 세우는 일은 거의 비용이 없다
인터뷰에서라면
- 단서 뽑기가 반이다. 이웃한 낱말만 보면 되는 까닭(떨어진 낱말의 순서는 이웃을 이어 나온다)을 말한다
- 빠뜨리기 쉬운 것 셋: 단서가 없는 글자도 답에 들어간다, 앞부분인 낱말이 뒤에 오면 틀린 사전이다, 돌고 돌면 답이 없다
- 같은 단서를 두 번 세면 기다리는 수가 어긋난다. 집합에 처음 넣을 때만 센다
''',
    r'''
def args(r):
    out = [(['z'],), (['ba'],), (['abc', 'ab'],), (['ab', 'abc'],), (['a', 'a'],), (['zx', 'zy', 'ax'],), (['ab', 'ba', 'ab'],)]
    for k, n, w in ((3, 4, 3), (4, 5, 3), (4, 9, 4), (5, 6, 3), (5, 12, 3), (6, 7, 2), (6, 30, 3), (6, 5, 4)):
        al = r.sample('abcdefghij', k); ws = sorted((''.join(r.choice(al) for _ in range(r.randint(1, w))) for _ in range(n)), key=lambda s: [al.index(c) for c in s]); out.append((ws,))
        if k == 5: bad = ws[:]; bad[0], bad[-1] = bad[-1], bad[0]; out.append((bad,))
    return out
''', r'''
from itertools import permutations
def slow(words):
    for p in permutations(sorted(set(''.join(words)))):
        at = {c: i for i, c in enumerate(p)}; k = [[at[c] for c in w] for w in words]
        if all(a <= b for a, b in zip(k, k[1:])): return ''.join(p)
    return ''
''', r'''
def big_args(r):
    al = list('abcdefghijklmnopqrstuvwxyz'); r.shuffle(al)
    return (sorted((''.join(r.choice(al) for _ in range(20)) for _ in range(20000)), key=lambda s: [al.index(c) for c in s]),)
''')

if __name__ == '__main__':
    preview(b)
