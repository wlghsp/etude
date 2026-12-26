import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1814: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 2번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1814, '모의 코딩 인터뷰 2 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 하나는 꼼꼼함을, 하나는 줄이는 생각을 봅니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1012, '🌀',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1814)
b.time_limit = 45 * 60
b.use_case = '번호를 하나씩 틀리지 않게 다루고, 값마다 다시 훑던 일을 한 번으로 줄이는 과정을 말로 설명할 수 있어요.'

jfn(b, 'spiral_read', '바깥에서 안으로 돌며 읽기', 'board',
    r'''
표 `board` 를 왼쪽 위에서 시작해 **시계 방향으로 돌며** 안쪽으로 들어가면서 읽습니다. 읽은 값을 차례대로 담아 반환하세요.
''', r'''
1 ≤ 줄의 수, 칸의 수 ≤ 200 (두 수가 다를 수 있음)
''',
    [([[1, 2, 3], [4, 5, 6], [7, 8, 9]],),
     ([[1, 2, 3, 4], [5, 6, 7, 8]],)],
    ['윗줄 1, 2, 3, 오른쪽 6, 9, 아랫줄 8, 7, 왼쪽 4, 마지막으로 가운데 5 입니다.',
     '윗줄 1, 2, 3, 4 다음 아랫줄을 거꾸로 8, 7, 6, 5 로 읽으면 끝입니다.'],
    '위, 아래, 왼쪽, 오른쪽 경계 네 개를 두고 한 변을 읽을 때마다 하나씩 좁혀 보세요.',
    r'''
def solution(board):
    top, bottom = 0, len(board) - 1
    left, right = 0, len(board[0]) - 1
    answer = []
    while top <= bottom and left <= right:
        for c in range(left, right + 1):             # 윗줄
            answer.append(board[top][c])
        for r in range(top + 1, bottom + 1):         # 오른쪽
            answer.append(board[r][right])
        if top < bottom and left < right:            # 한 줄이나 한 칸만 남았으면 되돌아가지 않는다
            for c in range(right - 1, left - 1, -1):     # 아랫줄
                answer.append(board[bottom][c])
            for r in range(bottom - 1, top, -1):         # 왼쪽
                answer.append(board[r][left])
        top, bottom, left, right = top + 1, bottom - 1, left + 1, right - 1
    return answer
''', r'''
시간 O(칸 수). 어떤 방법도 모든 칸을 읽어야 하니 더 줄일 수 없다
인터뷰에서라면
- 이 문제는 번호를 틀리지 않는지를 본다. 네 변이 모서리를 어떻게 나눠 갖는지 먼저 말하고 쓴다
- 손으로 돌릴 것: 한 줄짜리, 한 칸짜리, 줄이 홀수인 표. 가운데 한 줄을 두 번 읽는 실수가 가장 많다
- 짧은 다른 방법: 윗줄을 떼어 읽고 남은 표를 왼쪽으로 돌리기를 되풀이한다. 짧지만 돌릴 때마다 표를 복사한다
''',
    r'''
def args(r): return [([[r.randint(-99, 99) for _ in range(c)] for _ in range(n)],) for n, c in ((1, 1), (1, 5), (5, 1), (2, 2), (3, 5), (5, 3), (4, 4), (7, 6), (30, 41), (200, 200))]
''', r'''
def slow(b):
    out = []
    while b:
        out += b[0]; b = [list(x) for x in zip(*b[1:])][::-1]
    return out
''')

jfn(b, 'rain_walls', '담벼락 사이에 고인 물', 'walls',
    r'''
너비가 1 인 담벼락이 빈틈없이 늘어서 있고, 높이가 `walls` 에 왼쪽부터 들어 있습니다. 비가 아주 많이 온 뒤, 담벼락 위에 **고여 있는 물의 양**을 반환하세요. 양쪽 바깥으로는 물이 흘러 나갑니다.
''', r'''
1 ≤ `walls` 의 길이 ≤ 100,000
0 ≤ `walls[i]` ≤ 10^9
''',
    [([3, 0, 2, 0, 4],),
     ([1, 2, 3, 2],)],
    ['물은 높이 3 까지 찹니다. 0 위에 3, 2 위에 1, 0 위에 3 이 고여 `7` 입니다.',
     '어느 자리도 양쪽이 모두 더 높지 않아 `0` 입니다.'],
    '자리 하나 위에 고이는 물은 왼쪽에서 가장 높은 것과 오른쪽에서 가장 높은 것 가운데 낮은 쪽이 정합니다.',
    r'''
def solution(walls):
    left, right = 0, len(walls) - 1
    left_max = right_max = 0             # 양쪽에서 지금까지 본 가장 높은 담
    total = 0
    while left <= right:
        if left_max <= right_max:        # 왼쪽이 낮으니 물 높이는 왼쪽이 정한다
            left_max = max(left_max, walls[left])
            total += left_max - walls[left]
            left += 1
        else:
            right_max = max(right_max, walls[right])
            total += right_max - walls[right]
            right -= 1
    return total
''', r'''
시간 O(n), 메모리 O(1)
인터뷰에서라면 세 걸음으로 말한다
1. 느린 답: 자리마다 왼쪽과 오른쪽의 가장 높은 담을 찾는다. O(n²)
2. 낭비 짚기: 가장 높은 담을 매번 다시 찾는다. 앞에서부터, 뒤에서부터 미리 적어 두면 시간 O(n), 메모리 O(n)
3. 한 번 더: 낮은 쪽 담이 물 높이를 정하니, 낮은 쪽만 확정하며 좁히면 메모리도 O(1)
2 까지만 써도 좋은 답이다. 3 은 "메모리를 줄일 수 있나요?" 라고 물었을 때 꺼내도 된다
''',
    r'''
def args(r): return [([5],), ([0, 0],), ([2, 0, 2],), ([4, 1, 3],), ([5, 5, 5],)] + [([r.randint(0, h) for _ in range(n)],) for n, h in ((6, 5), (9, 3), (30, 9), (200, 100), (400, 10 ** 9))]
''', r'''
def slow(w): return sum(min(max(w[:i + 1]), max(w[i:])) - w[i] for i in range(len(w)))
''', r'''
def big_args(r): return ([r.randint(0, 10 ** 9) for _ in range(100000)],)
''')

if __name__ == '__main__':
    preview(b)
