import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1815: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 3번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1815, '모의 코딩 인터뷰 3 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 두 번째 문제는 글이 길고 조건이 여럿입니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1013, '🎲',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1815)
b.time_limit = 45 * 60
b.use_case = '긴 글에서 조건을 하나씩 짚고, 답이 없는 경우까지 먼저 물어볼 수 있어요.'

jfn(b, 'lowest_free', '가장 작은 빈 사번', 'used',
    r'''
사번은 1 부터 시작하는 양의 정수입니다. 지금까지 쓴 번호가 `used` 에 섞여 있습니다. 잘못 들어간 값도 있어 0 이나 음수, 같은 번호가 있을 수 있습니다.

아직 쓰지 않은 **가장 작은 사번**을 반환하세요.
''', r'''
0 ≤ `used` 의 길이 ≤ 200,000
-10^9 ≤ `used[i]` ≤ 10^9
''',
    [([3, 1, -4, 1, 6],),
     ([1, 2, 3],)],
    ['1 은 썼고 2 는 없으니 `2` 입니다.',
     '1, 2, 3 을 모두 써서 `4` 입니다.'],
    '1 부터 하나씩 올라가며 있는지 봅니다. "있는지" 를 빠르게 하려면 무엇이 필요할까요?',
    r'''
def solution(used):
    seen = set(used)
    number = 1
    while number in seen:
        number += 1
    return number
''', r'''
시간 O(n), 메모리 O(n)
인터뷰에서라면
- 답은 아무리 커도 n + 1 이다. 값이 10^9 이어도 볼 필요가 없다는 뜻이니 꼭 말한다
- 느린 답: 리스트에서 바로 찾으면 O(n²), 정렬하면 O(n log n)
- 이어질 질문 "메모리를 더 쓰지 않으려면?": 값 v 를 목록의 v - 1 자리로 옮긴다. 제자리에 없는 첫 자리가 답이다. 받은 목록을 바꿔도 되는지 먼저 묻는다
''',
    r'''
def args(r): return [([],), ([1],), ([2],), ([0, -1],), ([1000000000],)] + [([r.randint(-w // 4, w) for _ in range(n)],) for n, w in ((6, 6), (10, 8), (30, 12), (200, 60), (1000, 200))] + [(r.sample(range(1, 301), 300),)]
''', r'''
def slow(used):
    x = 1
    while x in used: x += 1
    return x
''', r'''
def big_args(r):
    a = list(range(1, 200001)); r.shuffle(a); return (a,)
''')

jfn(b, 'board_rolls', '주사위 놀이판', 'size, warps',
    r'''
1 번부터 `size` 번까지 칸이 한 줄로 이어진 놀이판이 있습니다. 1 번에서 시작해, 한 번에 1 ~ 6 칸 가운데 **원하는 만큼** 앞으로 갑니다. `size` 번을 넘어서 갈 수는 없습니다.

`warps` 의 `[출발, 도착]` 은 순간 이동 칸입니다. 출발 칸에 멈추면 바로 도착 칸으로 갑니다. 앞으로 갈 수도, 뒤로 갈 수도 있습니다. 도착한 칸이 다른 순간 이동의 출발 칸이어도 **한 번만** 옮겨집니다.

`size` 번에 닿는 **가장 적은 이동 횟수**를 반환하세요. 순간 이동은 횟수에 넣지 않습니다. 닿을 수 없으면 `-1` 입니다.
''', r'''
2 ≤ `size` ≤ 100,000
1 ≤ 출발, 도착 ≤ `size`
출발 칸은 서로 다르고, 1 번과 `size` 번은 출발 칸이 아님
''',
    [(20, [[4, 17], [19, 2]]),
     (9, [[2, 1], [3, 1], [4, 1], [5, 1], [6, 1], [7, 1]])],
    ['3 칸을 가 4 번에 멈추면 17 번으로 갑니다. 거기서 3 칸을 가 `2` 번 만에 닿습니다.',
     '1 번에서 갈 수 있는 2 ~ 7 번이 모두 1 번으로 되돌아와 `-1` 입니다.'],
    '칸을 점으로, 한 번의 이동을 선으로 보세요. 순간 이동은 선의 끝을 바꿔 놓을 뿐입니다.',
    r'''
def solution(size, warps):
    warp = dict(warps)
    moves = {1: 0}                           # 칸 -> 이동 횟수
    queue = deque([1])
    while queue:
        at = queue.popleft()
        if at == size:
            return moves[at]
        for step in range(1, 7):
            to = at + step
            if to > size:
                break
            to = warp.get(to, to)            # 멈춘 칸에서 한 번만 옮겨진다
            if to not in moves:
                moves[to] = moves[at] + 1
                queue.append(to)
    return -1
''', r'''
시간 O(size × 6), 메모리 O(size)
인터뷰에서라면
- 먼저 묻기: 순간 이동이 이어지면 계속 옮겨지나? 꼭 맞게 닿아야 하나? 못 닿을 수도 있나?
- "늘 가장 멀리 가기" 는 틀린다. 뒤로 가는 칸이 있어 앞에 있는 것이 늘 좋지는 않다
- 한 번 간 칸은 다시 보지 않는다. 이것이 없으면 뒤로 가는 칸 때문에 끝나지 않는다
- 실수하기 쉬운 곳: 출발 칸이 아니라 옮겨진 뒤의 칸을 "간 곳" 으로 적어야 한다
''',
    r'''
def mk(r, n, k, back):
    f = r.sample(range(2, n), min(k, n - 2))
    return (n, [[x, r.randint(1, x) if r.random() < back else r.randint(x, n)] for x in f])
def args(r): return [(2, []), (7, []), (8, []), (3, [[2, 3]]), (30, [[5, 9], [9, 28]])] + [mk(r, n, k, b) for n, k, b in ((12, 4, .5), (20, 12, .8), (20, 8, .3), (60, 45, .9), (60, 20, .5), (300, 60, .6), (300, 200, .95), (900, 100, .5))]
''', r'''
def slow(n, warps):
    w = dict(warps); INF = 10 ** 9; d = [INF] * (n + 1); d[1] = 0; go = True
    while go:
        go = False
        for a in range(n, 0, -1):
            for t in range(a + 1, min(n, a + 6) + 1):
                t = w.get(t, t)
                if d[a] + 1 < d[t]: d[t] = d[a] + 1; go = True
    return d[n] if d[n] < INF else -1
''', r'''
def big_args(r): return (100000, [[x, x - 1] for x in range(50, 99990, 50)])
''')

if __name__ == '__main__':
    preview(b)
