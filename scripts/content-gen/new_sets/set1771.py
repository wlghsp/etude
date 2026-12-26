import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1771: 알고리즘 단원 202(누적 합·차분 배열·스위프 라인) 첫 실습 3개. 이론 1318 과 실습 1752 사이.
# 겹침: 1170 은 구간 합을 빈 코드에서 빠르게 쓰기, 1752 는 합치거나 응용한 꼴. 여기는 표를 만들고 쓰는 기본 동작.
b = SetBuilder(1771, '누적 합 첫 실습: 앞에서부터 더한 표, 양 끝만 적기, 사각형의 합',
               '누적 합 표를 직접 만들고 두 칸을 빼서 구간 합을 구합니다. 이어서 구간에 더할 때 양 끝만 적어 두는 차분 배열, 표에서 사각형 합을 네 칸으로 구하는 법까지 써 봅니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 202, 202, '🌱',
               [{"title": "Wikipedia: Prefix sum", "url": "https://en.wikipedia.org/wiki/Prefix_sum"},
                {"title": "Wikipedia: Summed-area table", "url": "https://en.wikipedia.org/wiki/Summed-area_table"}], 1771)
b.use_case = '"3일부터 9일까지 합" 같은 질문이 수만 번 들어와도, 표를 한 번 만들어 두고 바로 답할 수 있어요.'

jfn(b, 'prefix_table', '앞에서부터 더한 표로 구간 합', 'counts, queries',
    r'''
날마다의 요청 수가 `counts` 에 있습니다. 질문 `[from, to]` 는 "from 번째 날부터 to 번째 날까지(둘 다 포함) 합은?" 입니다. 날은 0 부터 셉니다.

`queries` 의 질문마다 합을 구해 차례로 담은 리스트를 반환하세요.
''', r'''
1 ≤ `counts` 의 길이 ≤ 1,000
0 ≤ from ≤ to < `counts` 의 길이
''',
    [([3, 1, 4, 1, 5], [[0, 2], [1, 3], [4, 4]]),
     ([7], [[0, 0]])],
    ['앞에서부터 더한 표는 `[0, 3, 4, 8, 9, 14]` 입니다.\n\n- 0~2: 8 − 0 = `8`\n- 1~3: 9 − 3 = `6`\n- 4~4: 14 − 9 = `5`',
     '하루뿐이라 7 − 0 = `7` 입니다.'],
    '`total[i]` 는 "앞에서 i 개를 더한 값" 입니다. 그래서 `total[i + 1]` 은 `total[i] + counts[i]` 입니다. from~to 의 합은 앞에서 to + 1 개를 더한 값에서 앞의 from 개를 더한 값을 뺀 것입니다.',
    r'''
def solution(counts, queries):
    n = len(counts)
    total = [0] * (n + 1)              # total[i]: 앞에서 i 개를 더한 값
    #< total[1] 부터 total[n] 까지 채우기
    for i in range(n):
        total[i + 1] = total[i] + counts[i]
    #>
    answer = []
    for a, z in queries:
        #< a 번째부터 z 번째까지의 합을 answer 에 담기 | pass
        answer.append(total[z + 1] - total[a])
        #>
    return answer
''', r'''
표를 만드는 데 O(n), 질문마다 O(1)
맨 앞에 0 을 한 칸 두면 from 이 0 일 때도 같은 식을 쓸 수 있다
''',
    r'''
def args(r):
    out = [([5], [[0, 0]]), ([1, 2], [[0, 1], [1, 1], [0, 0]])]
    for n in (5, 30, 1000):
        c = [r.randint(0, 100) for _ in range(n)]
        out.append((c, [sorted((r.randrange(n), r.randrange(n))) for _ in range(n)]))
    return out
''', r'''
def slow(c, q): return [sum(c[a:z + 1]) for a, z in q]
''')

jfn(b, 'booking_days', '구간에 더할 때 양 끝만 적기', 'days, bookings',
    r'''
서버 예약이 `bookings` 에 `[시작 날, 끝 날, 대수]` 로 들어 있습니다. 시작 날과 끝 날을 **둘 다 포함**하고, 날은 0 부터 `days - 1` 까지입니다.

날마다 예약된 서버가 모두 몇 대인지 `days` 칸짜리 리스트로 반환하세요.
''', r'''
1 ≤ `days` ≤ 1,000
0 ≤ `bookings` 의 길이 ≤ 1,000
0 ≤ 시작 날 ≤ 끝 날 < `days`
''',
    [(5, [[0, 2, 10], [1, 4, 5]]),
     (3, [])],
    ['바뀌는 곳만 적으면 `[10, 5, 0, -10, 0, -5]` 이고, 앞에서부터 더하면 `10`, `15`, `15`, `5`, `5` 입니다.',
     '예약이 없어 사흘 모두 `0` 대입니다.'],
    '시작 날에는 대수만큼 **늘고**, 끝 날의 **다음 날**에는 그만큼 **줄어듭니다**. `change` 에 이 두 가지만 적으면 나머지는 아래에서 앞부터 더하며 채워집니다.',
    r'''
def solution(days, bookings):
    change = [0] * (days + 1)          # change[d]: d 날에 전날보다 얼마나 바뀌나
    for start, end, count in bookings:
        #< 늘어나는 날과 줄어드는 날에 적기 | pass
        change[start] += count
        change[end + 1] -= count
        #>
    answer = []
    now = 0
    for d in range(days):
        now += change[d]
        answer.append(now)
    return answer
''', r'''
예약 하나에 두 칸만 고치므로 O(days + 예약 수). 날마다 더하면 O(days x 예약 수)
change 를 한 칸 더 길게 두어 마지막 날에 끝나는 예약도 그대로 적는다
''',
    r'''
def args(r):
    out = [(1, [[0, 0, 3]]), (4, [[3, 3, 1], [0, 3, 2]])]
    for n in (6, 40, 1000):
        out.append((n, [sorted((r.randrange(n), r.randrange(n))) + [r.randint(1, 50)] for _ in range(n)]))
    return out
''', r'''
def slow(n, b): return [sum(c for s, e, c in b if s <= d <= e) for d in range(n)]
''')

jfn(b, 'rect_total', '표에서 사각형의 합', 'grid, queries',
    r'''
`grid[i][j]` 는 서버 i 가 시간대 j 에 낸 오류 수입니다. 질문 `[r1, c1, r2, c2]` 는 서버 r1~r2, 시간대 c1~c2 (모두 포함)의 오류 합을 묻습니다.

`queries` 의 질문마다 합을 담은 리스트를 반환하세요.
''', r'''
1 ≤ 서버 수, 시간대 수 ≤ 50
0 ≤ r1 ≤ r2, 0 ≤ c1 ≤ c2 (표 안)
''',
    [([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1, 1, 2, 2], [0, 0, 0, 2]]),
     ([[5]], [[0, 0, 0, 0]])],
    ['- 아래 오른쪽 네 칸: 5 + 6 + 8 + 9 = `28`. 표로는 45 − 6 − 12 + 1 입니다.\n- 첫 줄 전체: 1 + 2 + 3 = `6`',
     '칸이 하나뿐이라 `5` 입니다.'],
    '`t[i][j]` 는 맨 위 왼쪽에서 i 줄, j 칸까지의 합입니다. 원하는 사각형은 큰 사각형 `t[r2 + 1][c2 + 1]` 에서 **위쪽**과 **왼쪽**을 빼고, 두 번 뺀 왼쪽 위 모서리를 한 번 더하면 됩니다. 위쪽은 `t[r1][c2 + 1]` 입니다.',
    r'''
def solution(grid, queries):
    rows, cols = len(grid), len(grid[0])
    t = [[0] * (cols + 1) for _ in range(rows + 1)]    # t[i][j]: 위 i 줄, 왼쪽 j 칸의 합
    for i in range(rows):
        for j in range(cols):
            t[i + 1][j + 1] = grid[i][j] + t[i][j + 1] + t[i + 1][j] - t[i][j]
    answer = []
    for r1, c1, r2, c2 in queries:
        #< 네 칸을 더하고 빼서 answer 에 담기 | pass
        answer.append(t[r2 + 1][c2 + 1] - t[r1][c2 + 1] - t[r2 + 1][c1] + t[r1][c1])
        #>
    return answer
''', r'''
표를 만드는 데 칸 수만큼, 질문마다 네 칸만 본다
표를 만드는 식도 같은 생각이다: 위쪽과 왼쪽을 더하고, 두 번 더한 모서리를 한 번 뺀다
''',
    r'''
def args(r):
    out = [([[3, 4]], [[0, 0, 0, 1], [0, 1, 0, 1]]), ([[3], [4]], [[0, 0, 1, 0], [1, 0, 1, 0]])]
    for n, m in ((4, 6), (20, 9), (50, 50)):
        g = [[r.randint(0, 9) for _ in range(m)] for _ in range(n)]
        q = []
        for _ in range(100):
            a, b = sorted((r.randrange(n), r.randrange(n))); c, d = sorted((r.randrange(m), r.randrange(m)))
            q.append([a, c, b, d])
        out.append((g, q))
    return out
''', r'''
def slow(g, q): return [sum(sum(x[b:d + 1]) for x in g[a:c + 1]) for a, b, c, d in q]
''')

b.choice('질문이 딱 한 번뿐이라면',
         '하루치 값이 100만 개 있고, 구간 합을 **딱 한 번만** 물어봅니다. 누적 합 표를 만들어 답하는 것과 그 구간을 그냥 더하는 것 중 어느 쪽이 빠를까요?',
         '표를 만드는 일 자체가 몇 번의 덧셈인지 세어 보세요.',
         ['그냥 더하는 쪽이 같거나 빠르다', '표를 만드는 쪽이 100만 배 빠르다', '표를 만드는 쪽이 두 배 빠르다', '구간이 짧을수록 표가 유리하다'], 0,
         '표를 만드는 데 이미 덧셈 100만 번이 듭니다. 구간을 그냥 더하면 많아야 100만 번입니다. 표는 **같은 값에 여러 번 물을 때** 본전을 뽑습니다. 질문이 1만 번이면 그냥 더하기는 최대 100억 번, 표는 100만 번 더하고 1만 번 빼면 끝입니다. 미리 해 두는 일은 "몇 번이나 쓸 것인가" 로 값어치가 정해집니다.')

if __name__ == '__main__':
    preview(b)
