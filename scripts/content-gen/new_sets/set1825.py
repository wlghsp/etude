import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1825: 코딩 인터뷰 단원 224. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1825, '몸풀기 모의 인터뷰 1 (30분, 2문제)',
               '30분 동안 쉬운 문제 두 개를 힌트 없이 풉니다. 첫 모의 인터뷰로 알맞습니다. 되물을 것과 방법을 먼저 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 224, 1007, '🌱',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1825)
b.time_limit = 30 * 60
b.use_case = '시계를 보며 말하고 쓰는 것에 먼저 익숙해져, 어려운 문제를 만났을 때 진행하는 법까지 고민하지 않아도 돼요.'

jfn(b, 'letters_enough', '잘라 붙인 글자로 쓴 안내문', 'magazine, note',
    r'''
잡지에서 글자를 하나씩 오려 안내문을 만듭니다. `magazine` 은 잡지에 있는 글자들, `note` 는 쓰려는 안내문입니다. 오린 글자는 **한 번만** 쓸 수 있습니다.

모자라는 글자를 **모자라는 수만큼** 알파벳 순서로 이어 붙여 반환하세요. 모자라지 않으면 빈 글자열 `""` 입니다.
''', r'''
0 ≤ `magazine`, `note` 의 길이 ≤ 200,000 (영어 소문자)
''',
    [('abcab', 'aacca'),
     ('hello', 'hole')],
    ['a 셋과 c 둘이 필요한데 a 는 둘, c 는 하나뿐이라 a 와 c 가 하나씩 모자랍니다.',
     'h, o, l, e 가 모두 있어 빈 글자열입니다.'],
    '글자마다 몇 개 있고 몇 개 필요한지를 알면 됩니다.',
    r'''
def solution(magazine, note):
    have = Counter(magazine)
    need = Counter(note)
    missing = []
    for letter in sorted(need):
        missing.append(letter * max(0, need[letter] - have[letter]))
    return ''.join(missing)
''', r'''
시간 O(잡지 길이 + 안내문 길이). 글자가 26가지뿐이라 정렬 비용은 상수다
인터뷰에서라면
- 먼저 묻기: 대문자나 빈칸도 있나? 같은 글자를 다시 써도 되나?
- 느린 답: 안내문의 글자마다 잡지에서 찾아 지운다. O(잡지 × 안내문)
- 이어질 질문: "잡지가 아주 길고 안내문은 짧다면?" 필요한 것을 먼저 세고, 잡지를 읽다가 다 채워지면 멈춘다
''',
    r'''
def args(r):
    out = [('', ''), ('', 'ba'), ('abc', ''), ('aabb', 'bbaa'), ('z', 'zzz')]
    for n, m, k in ((6, 4, 3), (8, 8, 4), (30, 25, 6), (200, 150, 26), (300, 300, 26)): out.append((''.join(r.choice('abcdefghijklmnopqrstuvwxyz'[:k]) for _ in range(n)), ''.join(r.choice('abcdefghijklmnopqrstuvwxyz'[:k]) for _ in range(m))))
    return out
''', r'''
def slow(m, n):
    m = list(m); out = []
    for c in n:
        if c in m: m.remove(c)
        else: out.append(c)
    return ''.join(sorted(out))
''', r'''
def big_args(r): return ('a' * 100000 + 'b' * 100000, 'b' * 99990 + 'c' * 10)
''')

jfn(b, 'best_seat', '가장 멀찍이 떨어진 자리', 'seats',
    r'''
대기실에 의자가 한 줄로 있습니다. `seats[i]` 가 `1` 이면 사람이 앉아 있고 `0` 이면 비어 있습니다.

빈자리 가운데 **가장 가까운 사람과의 거리가 가장 먼** 자리의 번호를 반환하세요. 그런 자리가 여럿이면 가장 앞 번호입니다. 번호는 0 부터 셉니다.
''', r'''
2 ≤ `seats` 의 길이 ≤ 100,000
사람과 빈자리가 하나 이상씩 있음
''',
    [([1, 0, 0, 0, 1, 0, 1],),
     ([0, 0, 0, 1, 0, 0],)],
    ['2 번 자리는 양쪽 사람과 두 칸 떨어져 있습니다. 나머지 빈자리는 한 칸이라 `2` 입니다.',
     '0 번 자리는 오른쪽에만 사람이 있고 세 칸 떨어져 있어 `0` 입니다.'],
    '자리마다 왼쪽 사람까지의 거리와 오른쪽 사람까지의 거리를 알면 됩니다. 한쪽에 사람이 없으면 그쪽은 어떻게 다룰까요?',
    r'''
def solution(seats):
    n = len(seats)
    near = [inf] * n                     # 가장 가까운 사람까지의 거리
    last = -inf
    for i in range(n):                   # 왼쪽 사람까지
        if seats[i]:
            last = i
        near[i] = i - last
    last = inf
    for i in range(n - 1, -1, -1):       # 오른쪽 사람까지
        if seats[i]:
            last = i
        near[i] = min(near[i], last - i)
    return near.index(max(near))         # 사람이 앉은 자리는 0 이라 뽑히지 않는다
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 느린 답: 빈자리마다 양쪽으로 걸어가며 사람을 찾는다. 길게 비어 있으면 O(n²)
- 줄인 까닭: 옆자리의 답에 1 을 더하면 되는 것을 매번 다시 걷고 있다
- 빠뜨리기 쉬운 것: 맨 앞과 맨 뒤가 비어 있는 경우. 한쪽에만 사람이 있다
- 이어질 질문: "메모리를 줄이면?" 사람과 사람 사이의 빈 구간마다 가운데 자리만 견주면 된다
''',
    r'''
def args(r):
    out = [([0, 1],), ([1, 0],), ([1, 0, 0, 1],), ([1, 0, 0, 0, 0],), ([0, 1, 0],)]
    for n, p in ((8, .3), (12, .2), (30, .15), (200, .05), (300, .5)):
        a = [int(r.random() < p) for _ in range(n)]; a[r.randrange(n)] = 1
        if 0 not in a: a[0] = 0
        out.append((a,))
    return out
''', r'''
def slow(a):
    best = (0, 0)
    for i in range(len(a)):
        d = min(abs(i - j) if x else 10 ** 9 for j, x in enumerate(a))
        if d > best[0]: best = (d, i)
    return best[1]
''', r'''
def big_args(r): return ([1] + [0] * 99999,)
''')

if __name__ == '__main__':
    preview(b)
