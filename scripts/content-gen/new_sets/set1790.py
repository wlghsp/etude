import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1790: 알고리즘 단원 210(동적 계획법 기초) 대표 유형. 1342 뒤, 1760 앞.
# 겹침: 1760 은 최소 개수·배낭·쉬는 간격·격자 복원. 여기는 방법의 수(코드 풀기·묶음 조합), 낱말로 끊기, 정사각형.
b = SetBuilder(1790, '동적 계획법 대표 유형: 숫자 코드 풀기, 낱말로 끊기, 묶음으로 만드는 방법의 수, 가장 큰 정사각형',
               '"마지막 한 걸음이 무엇이었나" 를 묻는 연습입니다. 붙어 버린 숫자 코드를 푸는 방법의 수, 띄어쓰기가 빠진 글을 아는 낱말로 끊기, 순서를 따지지 않고 금액을 만드는 방법, 빈자리로만 된 가장 큰 정사각형을 표로 구합니다.',
               'linux', '알고리즘', 210, 210, '🪜',
               [{"title": "Wikipedia: Dynamic programming", "url": "https://en.wikipedia.org/wiki/Dynamic_programming"}], 1790)
b.use_case = '경우가 너무 많아 다 세지 못하는 문제를, 작은 답을 적어 두고 이어 붙여 빠르게 풀 수 있어요.'

b.choice('다시 푸는 횟수',
         '계단 오르기를 `f(0) = f(1) = 1`, `f(n) = f(n-1) + f(n-2)` 를 그대로 재귀로 짰더니 `f(40)` 이 몇십 초씩 걸립니다. 이때 **서로 다른** 입력으로 불린 `f` 는 몇 가지뿐일까요?',
         'f 에 들어가는 수는 40 보다 클 수도, 0 보다 작을 수도 없습니다.',
         ['41가지', '약 3억 가지', '1,600가지', '20가지'], 0,
         '호출은 약 3억 번인데 입력은 0~40 의 41가지뿐입니다. 같은 것을 평균 수백만 번씩 다시 푼 셈입니다. 답을 적어 두면 41번으로 끝납니다. 동적 계획법을 쓸 수 있는지 알아보는 가장 쉬운 물음이 이것입니다. "**호출은 많은데 입력의 가짓수는 적은가?**"')

jfn(b, 'decode_count', '붙어 버린 번호를 푸는 방법의 수', 'digits',
    r'''
글자 A ~ Z 를 1 ~ 26 으로 바꿔 이어 적었더니 어디서 끊어야 하는지 모르게 되었습니다. 예를 들어 `11` 은 `A A` 일 수도 `K` 일 수도 있습니다.

숫자 글자열 `digits` 를 글자로 되돌리는 **방법의 수**를 반환하세요. `0` 은 혼자서는 글자가 아니고, `06` 처럼 0 으로 시작하는 두 자리도 안 됩니다. 되돌릴 수 없으면 `0` 입니다.
''', r'''
1 ≤ `digits` 의 길이 ≤ 90
''',
    [('226',),
     ('106',),
     ('30',)],
    ['2-2-6, 22-6, 2-26 의 `3` 가지입니다.',
     '0 은 앞의 1 과 붙어야 하니 10-6 의 `1` 가지입니다.',
     '30 은 26 보다 크고 0 은 혼자 쓸 수 없어 `0` 입니다.'],
    '`ways[i]` 를 앞 i 글자를 되돌리는 방법의 수로 두세요. 마지막 글자가 **한 자리**였다면 `ways[i - 1]`, **두 자리**(10 ~ 26)였다면 `ways[i - 2]` 를 더합니다. 두 경우가 각각 허락되는지 확인하면 됩니다. 시작은 `ways[0] = 1` 입니다.',
    r'''
def solution(digits):
    n = len(digits)
    ways = [1] + [0] * n                    # ways[i]: 앞 i 글자를 푸는 방법의 수
    for i in range(1, n + 1):
        if digits[i - 1] != '0':            # 마지막 글자가 한 자리
            ways[i] += ways[i - 1]
        if i >= 2 and 10 <= int(digits[i - 2:i]) <= 26:    # 마지막 글자가 두 자리
            ways[i] += ways[i - 2]
    return ways[n]
''', r'''
O(n). 계단 오르기와 같은 모양에 "이 걸음이 허락되나" 만 붙었다
모두 1 이면 피보나치 수처럼 늘어나 90자리면 약 466경 가지다
''',
    r'''
def args(r): return [('0',), ('1',), ('10',), ('27',), ('2101',), ('1001',), ('01',), ('100',), ('1' * 90,), ('12' * 45,)] + [(''.join(r.choice('1122203569') for _ in range(n)),) for n in (5, 8, 12, 16, 60)]
''', r'''
from functools import lru_cache
@lru_cache(None)
def go(d):
    if d == '': return 1
    return sum(go(d[len(c):]) for c in map(str, range(1, 27)) if d.startswith(c))
def slow(d): return go(d)
''')

jfn(b, 'split_words', '아는 낱말로만 끊을 수 있나', 'text, words',
    r'''
띄어쓰기가 빠진 글 `text` 가 있습니다. 낱말 목록 `words` 의 낱말만으로 **처음부터 끝까지 빈틈없이** 끊을 수 있으면 `True`, 없으면 `False` 를 반환하세요. 같은 낱말을 여러 번 써도 됩니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 2,000
1 ≤ `words` 의 길이 ≤ 500, 낱말의 길이 ≤ 20
''',
    [('diskfulldisk', ['disk', 'full']),
     ('catsandog', ['cats', 'dog', 'sand', 'and', 'cat'])],
    ['disk, full, disk 로 끊어 `True` 입니다.',
     'cats-and 나 cat-sand 까지는 되지만 남은 og 가 낱말이 아니라 `False` 입니다.'],
    '`ok[i]` 를 "앞 i 글자를 끊을 수 있나" 로 두세요. 마지막 낱말이 j 번째 글자부터 시작했다면 `ok[j]` 가 참이고 `text[j:i]` 가 낱말이어야 합니다. 낱말은 20글자를 넘지 않으니 j 를 멀리 보지 않아도 됩니다. 앞에서부터 가장 긴 낱말로 끊는 방법은 틀립니다.',
    r'''
def solution(text, words):
    words = set(words)
    longest = max(map(len, words))
    ok = [True] + [False] * len(text)       # ok[i]: 앞 i 글자를 끊을 수 있나
    for i in range(1, len(text) + 1):
        for j in range(max(0, i - longest), i):
            if ok[j] and text[j:i] in words:
                ok[i] = True
                break
    return ok[-1]
''', r'''
O(글 길이 x 가장 긴 낱말). 끊는 자리를 모두 시험하면 2^n 가지다
자주 틀리는 까닭은 "되는 대로 긴 것부터" 끊기 때문이다. 뒤에서 막힐 수 있다
''',
    r'''
def args(r):
    out = [('a', ['a']), ('a', ['b']), ('aab', ['aa', 'ab']), ('aaaaaaa', ['aaaa', 'aaa'])]
    for n, k in ((8, 3), (10, 4), (12, 4), (14, 5), (12, 3)):
        w = [''.join(r.choice('ab') for _ in range(r.randint(2, 4))) for _ in range(k)]
        t = ''
        while len(t) < n: t += r.choice(w)
        out += [(t, w), (t[:-1] + r.choice('ab'), w)]
    return out + [('a' * 25 + 'b', ['a', 'aa', 'aaa'])]
''', r'''
def slow(t, w): return t == '' or any(slow(t[len(x):], w) for x in w if t.startswith(x))
''', r'''
def big_args(r): return ('a' * 1999 + 'b', ['a' * k for k in range(1, 21)] + ['b' + 'a' * 5])
''')

b.choice('반복의 안팎을 바꾸면 세는 것이 바뀐다',
         '1원과 2원으로 3원을 만드는 방법을 셉니다. **금액을 바깥, 동전을 안쪽** 반복으로 두었더니 3 이 나왔고, **동전을 바깥, 금액을 안쪽**으로 두었더니 2 가 나왔습니다. 왜 다를까요?',
         '1+2 와 2+1 을 각각 세는지, 하나로 세는지 보세요.',
         ['앞의 것은 놓는 순서까지 센다', '앞의 것은 같은 동전을 한 번만 쓴다', '뒤의 것은 마지막 칸을 빠뜨린다', '뒤의 것은 2원짜리를 세지 않는다'], 0,
         '금액이 바깥이면 "마지막에 놓은 동전이 무엇인가" 를 매번 모두 시험하니 1+2 와 2+1 이 따로 세어집니다(1+1+1 까지 셋). 동전이 바깥이면 1원을 다 쓴 뒤에야 2원을 쓰므로 순서가 하나로 정해집니다. 둘 다 맞는 코드이고 **답하는 질문이 다릅니다**. 계단 오르기는 앞의 것, 거스름돈은 뒤의 것입니다.')

jfn(b, 'pack_ways', '묶음으로 만드는 방법의 수', 'sizes, total',
    r'''
크레딧을 정해진 크기의 묶음으로만 팝니다. 묶음 크기가 `sizes` 에 있고 같은 묶음을 몇 개든 쓸 수 있습니다.

`total` 크레딧을 **정확히** 만드는 방법의 수를 반환하세요. **순서만 다른 것은 같은 방법**입니다. 아무것도 사지 않는 것도 `total` 이 0 일 때는 한 가지 방법입니다.
''', r'''
1 ≤ `sizes` 의 길이 ≤ 50 (서로 다른 양의 정수)
0 ≤ `total` ≤ 5,000
''',
    [([1, 2, 5], 5),
     ([2], 3)],
    ['5, 2+2+1, 2+1+1+1, 1+1+1+1+1 의 `4` 가지입니다.',
     '2 만으로는 3 을 만들 수 없어 `0` 입니다.'],
    '`ways[v]` 를 v 를 만드는 방법의 수로 두고, **묶음 크기를 하나씩 허락**해 가세요. 크기 s 를 허락하면 v 를 만드는 방법에 "s 를 하나 이상 쓰는 방법" 이 더해지고, 그 수는 `ways[v - s]` 입니다. 작은 v 부터 고쳐야 같은 크기를 여러 번 쓸 수 있습니다.',
    r'''
def solution(sizes, total):
    ways = [1] + [0] * total
    for s in sizes:                         # 크기를 하나씩 허락한다
        for v in range(s, total + 1):
            ways[v] += ways[v - s]
    return ways[total]
''', r'''
O(묶음 수 x total)
반복의 안팎을 바꾸면 순서가 다른 것을 따로 세게 된다
''',
    r'''
def args(r):
    return [([7], 0), ([1], 9), ([3, 5], 4), ([3, 5], 15), ([5, 2, 1], 11)] + [(r.sample(range(1, h), k), t) for h, k, t in ((9, 3, 20), (12, 5, 30), (20, 8, 40), (25, 9, 50))]
''', r'''
def slow(a, t):
    def go(i, left):
        if i == len(a): return left == 0
        return sum(go(i + 1, left - c * a[i]) for c in range(left // a[i] + 1))
    return int(go(0, t))
''', r'''
def big_args(r): return (list(range(1, 51)), 5000)
''')

jfn(b, 'empty_square', '빈자리로만 된 가장 큰 정사각형', 'floor',
    r'''
서버실 바닥이 `floor` 에 있습니다. `.` 은 빈자리, `#` 은 이미 쓰는 자리입니다. **빈자리로만 된 정사각형** 중 가장 큰 것의 한 변 길이를 반환하세요. 빈자리가 없으면 `0` 입니다.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 500
''',
    [(['..#.', '....', '#...', '....'],),
     (['#'],)],
    ['아래 세 줄(1 ~ 3)의 오른쪽 세 칸이 모두 비어 있어 한 변 `3` 입니다.',
     '빈자리가 없어 `0` 입니다.'],
    '`side[r][c]` 를 "(r, c) 를 **오른쪽 아래 모서리**로 하는 가장 큰 정사각형의 한 변" 으로 두세요. 빈자리라면 위, 왼쪽, 왼쪽 위 세 칸 값 중 **가장 작은 값 + 1** 입니다. 셋 중 하나라도 작으면 그만큼 모서리가 비기 때문입니다.',
    r'''
def solution(floor):
    cols = len(floor[0])
    above = [0] * (cols + 1)                # 바로 윗줄의 값 (맨 앞은 표 밖이라 0)
    best = 0
    for row in floor:
        now = [0] * (cols + 1)
        for c in range(cols):
            if row[c] == '.':
                now[c + 1] = min(above[c + 1], now[c], above[c]) + 1
        best = max(best, max(now))
        above = now
    return best
''', r'''
O(칸 수). 모든 정사각형을 하나씩 확인하면 한 변의 세제곱을 넘게 걸린다
윗줄만 있으면 되니 메모리는 한 줄이면 된다
''',
    r'''
def mk(r, n, m, p): return ([''.join('#' if r.random() < p else '.' for _ in range(m)) for _ in range(n)],)
def args(r): return [(['.'],), (['....'],), (['...', '...', '...'],), mk(r, 4, 5, .2), mk(r, 6, 6, .15), mk(r, 9, 7, .1), mk(r, 20, 25, .05), mk(r, 40, 40, .02)]
''', r'''
def slow(f):
    n, m, best = len(f), len(f[0]), 0
    for a in range(n):
        for b in range(m):
            k = 1
            while a + k <= n and b + k <= m and all(f[x][y] == '.' for x in range(a, a + k) for y in range(b, b + k)): best = max(best, k); k += 1
    return best
''', r'''
def big_args(r):
    n, g = mk(r, 500, 500, 0)[0], None
    n[499] = '#' * 500; n[0] = '#' * 500; return (n,)
''')

b.choice('상태에 무엇을 빠뜨렸을까',
         '점검을 고르는 문제에서 `best[i]` 를 "i 일까지의 최대 점수" 로 두었습니다. 그런데 "**사흘 연속으로는 일할 수 없다**" 는 규칙이 있어 `best[i-1]` 만 보고는 오늘 일해도 되는지 알 수 없습니다. 어떻게 고칠까요?',
         '오늘 할 수 있는 일을 정하려면 과거에 대해 무엇만 알면 되나요?',
         ['오늘까지 며칠 연속인지를 상태에 더한다', '지나온 모든 선택을 상태에 적는다', '점수가 높은 날부터 정렬해 고른다', '답이 맞을 때까지 되풀이한다'], 0,
         '`best[i][연속 일수 0·1·2]` 로 두면 다음 날을 정하기에 충분합니다. 지나온 선택을 모두 적으면 상태가 2의 n 제곱 개라 적어 두는 뜻이 없습니다. 좋은 상태는 **앞으로의 선택에 영향을 주는 것만** 담은 것입니다. 식이 안 세워질 때는 계산이 아니라 상태가 모자란 경우가 많습니다.')

if __name__ == '__main__':
    preview(b)
