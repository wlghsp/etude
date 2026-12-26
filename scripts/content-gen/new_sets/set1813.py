import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1813: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 1번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1813, '모의 코딩 인터뷰 1 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 처음이니 한 번 훑어 풀리는 문제입니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1011, '⏱️',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1813)
b.time_limit = 45 * 60
b.use_case = '시계를 보며 문제를 읽고, 조건을 확인하고, 다 쓴 코드를 스스로 확인하는 흐름을 처음부터 끝까지 해 볼 수 있어요.'

jfn(b, 'still_inside', '아직 건물 안에 있는 사람', 'log',
    r'''
건물 출입 기록 `log` 가 시간 순서대로 있습니다. 하나는 `[이름, "in"]` 또는 `[이름, "out"]` 입니다. 카드를 안 찍고 드나드는 사람이 있어 기록이 어긋나기도 합니다.

- 이미 안에 있는 사람의 `in` 은 무시합니다.
- 안에 없는 사람의 `out` 은 무시합니다.

지금 건물 안에 있는 사람의 이름을 **들어온 순서대로** 담아 반환하세요.
''', r'''
0 ≤ `log` 의 길이 ≤ 200,000
같은 이름은 같은 사람
''',
    [([['kim', 'in'], ['lee', 'in'], ['kim', 'out'], ['park', 'in'], ['kim', 'in']],),
     ([['lee', 'out'], ['kim', 'in'], ['lee', 'in'], ['kim', 'in']],)],
    ['kim 은 나갔다가 park 뒤에 다시 들어와 `lee`, `park`, `kim` 순서입니다.',
     'lee 의 첫 out 은 무시합니다. kim 의 두 번째 in 도 무시하니 kim 이 lee 보다 먼저입니다.'],
    '있는지 보기, 넣기, 빼기가 모두 빠르고 넣은 순서도 기억하는 것이 필요합니다.',
    r'''
def solution(log):
    inside = {}                         # 딕셔너리는 넣은 순서를 기억한다
    for name, move in log:
        if move == 'in':
            if name not in inside:
                inside[name] = True
        else:
            inside.pop(name, None)      # 없으면 아무 일도 하지 않는다
    return list(inside)
''', r'''
시간 O(n), 메모리는 안에 있는 사람 수만큼
인터뷰에서라면
- 먼저 묻기: 나갔다 다시 들어오면 순서는 언제 기준인가? 어긋난 기록은 어떻게 하나?
- 느린 답: 리스트에 넣고 빼면 찾기와 빼기가 O(n) 이라 전체 O(n²)
- 이어질 질문: "가장 오래 머문 사람은?" 이라면 True 대신 들어온 시각을 적어 둔다
''',
    r'''
def args(r):
    out = [([],), ([['a', 'out']],), ([['a', 'in'], ['a', 'in'], ['b', 'in'], ['a', 'out'], ['a', 'in']],)]
    for n, k in ((6, 2), (12, 3), (40, 8), (300, 40), (300, 200)): out.append(([['p%d' % r.randrange(k), 'in' if r.random() < .6 else 'out'] for _ in range(n)],))
    return out
''', r'''
def slow(log):
    line = []
    for name, move in log:
        if move == 'in' and name not in line: line.append(name)
        if move == 'out' and name in line: line.remove(name)
    return line
''', r'''
def big_args(r):
    names = ['p%06d' % i for i in range(100000)]; last = names[::-1]
    return ([[x, 'in'] for x in names] + [[x, 'out'] for x in last[:60000]] + [[x, 'in'] for x in names[:40000]],)
''')

jfn(b, 'burst_k', '이어지면 터지는 구슬', 'beads, k',
    r'''
구슬이 한 줄로 놓여 있습니다. `beads` 의 글자 하나가 구슬 하나의 색입니다. 같은 색이 `k` 개 이어질 때마다 **그 k 개만** 터져 사라지고, 양쪽이 서로 붙습니다. 더 길게 이어져 있었다면 나머지는 남습니다. 붙은 뒤에 또 k 개가 이어지면 또 터집니다.

더 터질 것이 없을 때 남은 구슬을 반환하세요. 어떤 차례로 터뜨려도 남는 구슬은 같습니다.
''', r'''
1 ≤ `beads` 의 길이 ≤ 100,000 (영어 소문자)
2 ≤ `k` ≤ 100,000
''',
    [('abbbaac', 3),
     ('aaaab', 3)],
    ['`bbb` 가 터지면 `aaac` 가 되고, 이어서 `aaa` 가 터져 `c` 가 남습니다.',
     'a 넷 가운데 셋만 터지고 하나가 남아 `ab` 입니다.'],
    '지금까지 남은 구슬의 맨 끝 색과, 그 색이 몇 개 이어졌는지를 함께 기억하세요.',
    r'''
def solution(beads, k):
    groups = []                          # [색, 이어진 개수]
    for color in beads:
        if groups and groups[-1][0] == color:
            groups[-1][1] += 1
        else:
            groups.append([color, 1])
        if groups[-1][1] == k:           # 터진다. 그러면 앞 묶음이 다시 맨 끝이 된다
            groups.pop()
    return ''.join(color * count for color, count in groups)
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 느린 답: 터질 곳을 찾아 지우고 처음부터 다시 보기. 한 번에 k 개만 없어지니 O(n²/k)
- 줄인 까닭: 터지면 다시 볼 곳은 바로 앞 묶음뿐이다. 맨 끝만 보면 되니 스택이다
- 손으로 돌릴 것: 터진 뒤 붙어서 또 터지는 경우(첫 예시), 하나도 안 터지는 경우, 모두 터져 비는 경우
- 이어질 질문: "k 개 이상이면 모두 터진다면?" 색이 바뀌는 순간에 터뜨려야 하고, 터뜨리는 차례에 따라 답이 달라질 수 있다
''',
    r'''
def args(r):
    out = [('a', 2), ('aa', 2), ('aaaa', 3), ('aabb', 3), ('abba', 2), ('aabbbacd', 3), ('zzz', 5)]
    for n, k, w in ((8, 2, 2), (12, 2, 3), (20, 3, 2), (60, 3, 2), (200, 2, 3), (300, 4, 2)): out.append((''.join(r.choice('abc'[:w]) for _ in range(n)), k))
    return out
''', r'''
def slow(s, k):
    while True:
        run = 0
        for i in range(len(s)):
            run = run + 1 if i and s[i] == s[i - 1] else 1
            if run == k: s = s[:i - k + 1] + s[i + 1:]; break
        else: return s
''', r'''
def big_args(r):
    half = ['a' if i % 2 else 'b' for i in range(33333)]
    return (''.join(x * 2 for x in half) + ''.join(half[::-1]), 3)
''')

if __name__ == '__main__':
    preview(b)
