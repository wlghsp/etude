import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1773: 알고리즘 단원 209(고급 그래프) 첫 실습 3개. 이론 1325 와 실습 1314·1759 사이.
# 겹침: 1314(서로 돌아오는 묶음 전부)·1759(순찰 길을 실제로 만들기, 큰 매칭)의 앞 단계. 여기는 판정과 뼈대.
b = SetBuilder(1773, '고급 그래프 첫 실습: 한붓그리기 판정, 서로 오가는 묶음, 짝 바꿔 주기',
               '이름은 어렵지만 핵심은 짧은 세 가지를 손으로 써 봅니다. 회선 수가 홀수인 곳을 세는 한붓그리기 판정, 화살표를 뒤집어 한 번 더 훑는 강한 연결, 먼저 잡은 짝을 옮겨 주는 이분 매칭입니다.',
               'linux', '알고리즘', 209, 209, '🌱',
               [{"title": "Wikipedia: Eulerian path", "url": "https://en.wikipedia.org/wiki/Eulerian_path"},
                {"title": "Wikipedia: Strongly connected component", "url": "https://en.wikipedia.org/wiki/Strongly_connected_component"}], 1773)
b.use_case = '점검 동선을 한 번에 돌 수 있는지, 서비스끼리 서로 물려 있는지, 사람과 일을 최대로 짝지을 수 있는지 판단할 수 있어요.'

jfn(b, 'one_stroke', '한붓그리기가 되는지', 'n, halls',
    r'''
점검 로봇이 방 `0` ~ `n - 1` 사이의 복도를 다닙니다. `halls` 의 원소 `[a, b]` 는 두 방을 잇는 복도입니다.

모든 복도를 **정확히 한 번씩** 지나는 길이 있으면 `True`, 없으면 `False` 를 반환하세요. 어느 방에서 시작하고 끝나도 됩니다.
''', r'''
1 ≤ `n` ≤ 500
1 ≤ `halls` 의 길이 ≤ 2,000 (같은 두 방을 잇는 복도가 여럿일 수 있고, 양 끝은 서로 다른 방)
''',
    [(4, [[0, 1], [1, 2], [2, 0], [2, 3]]),
     (4, [[0, 1], [0, 2], [0, 3]])],
    ['방마다 복도 수는 2, 2, 3, 1 입니다. 홀수인 방이 2와 3 둘이라 `True` 입니다. 3 → 2 → 0 → 1 → 2 로 다닐 수 있습니다.',
     '복도 수가 3, 1, 1, 1 로 홀수인 방이 넷이라 `False` 입니다.'],
    '지나가는 방은 들어온 만큼 나가야 하니 복도 수가 짝수여야 합니다. 홀수여도 되는 방은 시작과 끝뿐입니다. 그래서 복도가 모두 이어져 있고 홀수인 방이 **0개 또는 2개**면 됩니다. 이어져 있는지는 이미 써 두었습니다.',
    r'''
def solution(n, halls):
    near = [[] for _ in range(n)]
    for a, z in halls:
        near[a].append(z)
        near[z].append(a)

    seen = {halls[0][0]}               # 첫 복도에서 닿는 방
    todo = [halls[0][0]]
    while todo:
        for z in near[todo.pop()]:
            if z not in seen:
                seen.add(z)
                todo.append(z)
    if any(a not in seen for a, _ in halls):
        return False                   # 복도가 두 덩어리로 떨어져 있다

    odd = 0
    #< 복도 수가 홀수인 방을 세어 odd 에 담기
    for x in range(n):
        if len(near[x]) % 2 == 1:
            odd += 1
    #>
    #< 한 번에 다닐 수 있는지 반환하기 | return None
    return odd in (0, 2)
    #>
''', r'''
O(방 + 복도). 0개면 어디서든 떠나 제자리로 돌아오고, 2개면 홀수인 방에서 떠나 다른 홀수인 방에서 끝난다
복도가 하나도 없는 방은 이어져 있지 않아도 상관없다
''',
    r'''
def args(r):
    out = [(2, [[0, 1]]), (4, [[0, 1], [0, 1], [2, 3], [2, 3]]), (3, [[0, 1], [1, 0]]), (6, [[0, 1], [1, 2], [2, 0], [3, 4], [4, 5], [5, 3]])]
    for _ in range(12):
        n = r.randint(3, 5); out.append((n, [r.sample(range(n), 2) for _ in range(r.randint(3, 7))]))
    p = [r.randrange(8) for _ in range(9)]
    out.append((8, [[a, b] for a, b in zip(p, p[1:]) if a != b]))
    return out
''', r'''
def slow(n, h):
    def go(at, left):
        if not left: return True
        return any(go(b if at == a else a, left[:i] + left[i + 1:]) for i, (a, b) in enumerate(left) if at in (a, b))
    return any(go(s, h) for s in range(n))
''')

jfn(b, 'both_ways', '서로 오갈 수 있는 서비스', 'n, calls, me',
    r'''
서비스 `0` ~ `n - 1` 의 호출 관계가 `calls` 에 `[부르는 쪽, 불리는 쪽]` 으로 있습니다.

서비스 `me` 에서 호출을 따라 **갈 수도 있고**, 거기서 다시 `me` 로 **돌아올 수도 있는** 서비스를 번호 순서로 담아 반환하세요. `me` 자신도 넣습니다.
''', r'''
1 ≤ `n` ≤ 1,000
0 ≤ `calls` 의 길이 ≤ 3,000
''',
    [(5, [[0, 1], [1, 2], [2, 0], [2, 3], [4, 0]], 0),
     (2, [[0, 1]], 0)],
    ['0 → 1 → 2 → 0 으로 돌아오니 `0`, `1`, `2` 입니다. 3 은 갈 수 있지만 못 돌아오고, 4 는 0 으로 오지만 0 에서 갈 수 없습니다.',
     '1 로 갈 수는 있어도 돌아올 수 없어 자기 자신 `0` 만 남습니다.'],
    '`reach(near)` 는 `me` 에서 갈 수 있는 곳의 집합입니다. "x 에서 me 로 올 수 있다" 는 화살표를 **모두 뒤집은** 그래프에서 "me 에서 x 로 갈 수 있다" 와 같습니다. 뒤집은 이웃 목록 `back` 을 만들고 두 집합의 겹치는 부분(`&`)을 구하세요.',
    r'''
def solution(n, calls, me):
    def reach(near):                   # me 에서 닿는 곳
        seen = {me}
        todo = [me]
        while todo:
            for z in near[todo.pop()]:
                if z not in seen:
                    seen.add(z)
                    todo.append(z)
        return seen

    near = [[] for _ in range(n)]
    back = [[] for _ in range(n)]
    for a, z in calls:
        near[a].append(z)
        #< back 에는 화살표를 뒤집어 넣기
        back[z].append(a)
        #>
    #< 갈 수 있는 곳과 돌아올 수 있는 곳의 겹치는 부분을 정렬해 반환하기 | return []
    return sorted(reach(near) & reach(back))
    #>
''', r'''
두 번 훑으므로 O(서비스 + 호출)
서로 오갈 수 있는 묶음을 강한 연결 요소라 한다. 한 요소 안의 서비스는 어느 하나가 멈추면 함께 영향을 받는다
''',
    r'''
def args(r):
    out = [(1, [], 0), (3, [[0, 1], [1, 0], [1, 2]], 2)]
    for n, m in ((5, 8), (7, 12), (20, 30), (300, 420), (1000, 3000)):
        out.append((n, [[r.randrange(n), r.randrange(n)] for _ in range(m)], r.randrange(n)))
    return out
''', r'''
def slow(n, calls, me):
    r = [1 << i for i in range(n)]
    go = True
    while go:
        go = False
        for a, b in calls:
            x = r[a] | r[b]
            if x != r[a]: r[a] = x; go = True
    return [x for x in range(n) if r[me] >> x & 1 and r[x] >> me & 1]
''')

jfn(b, 'swap_match', '짝을 옮겨 주며 최대로 맞추기', 'can, jobs',
    r'''
작업자마다 할 수 있는 일의 번호가 `can` 에 있습니다. `can[i]` 는 작업자 i 가 할 수 있는 일의 목록이고, 일은 `0` ~ `jobs - 1` 입니다. 한 사람은 일 하나, 일 하나는 한 사람만 맡습니다.

일을 맡을 수 있는 **작업자 수의 최댓값**을 반환하세요.
''', r'''
0 ≤ 작업자 수 ≤ 100
0 ≤ `jobs` ≤ 100
''',
    [([[0, 1], [0], [1, 2]], 3),
     ([[0], [0]], 1)],
    ['작업자 0 이 일 0 을 먼저 잡아도, 작업자 1 이 오면 일 1 로 옮겨 줍니다. 그 뒤 작업자 2 는 일 2 를 맡아 모두 `3` 명입니다.',
     '둘 다 일 0 만 할 수 있어 `1` 명입니다.'],
    '`place(who)` 는 who 에게 일을 찾아 주면 `True` 입니다. 일 `j` 를 아직 아무도 안 맡았거나(`owner[j] is None`), 지금 맡은 사람이 **다른 일로 옮겨 갈 수 있으면**(`place(owner[j])`) who 가 가져오면 됩니다.',
    r'''
def solution(can, jobs):
    owner = [None] * jobs              # 일마다 지금 맡은 작업자

    def place(who, tried):
        for j in can[who]:
            if j in tried:             # 이번 차례에 이미 물어본 일
                continue
            tried.add(j)
            #< 일 j 가 비었거나 맡은 사람을 옮길 수 있으면 who 가 맡고 True 반환 | pass
            if owner[j] is None or place(owner[j], tried):
                owner[j] = who
                return True
            #>
        return False

    count = 0
    for who in range(len(can)):
        if place(who, set()):
            count += 1
    return count
''', r'''
작업자마다 관계를 한 번 훑으므로 O(작업자 x 할 수 있는 일의 총수)
먼저 온 사람이 잡은 일을 그대로 두면 최대가 아닐 수 있다. 옮겨 주는 이 길을 증가 경로라 부른다
''',
    r'''
def args(r):
    out = [([], 3), ([[]], 0), ([[], [0]], 1), ([[0, 1], [0, 2], [0], [1]], 3)]
    for n, m, p in ((5, 5, .3), (6, 5, .35), (7, 7, .25), (8, 8, .2), (9, 8, .2)):
        out.append(([[j for j in range(m) if r.random() < p] for _ in range(n)], m))
    out.append(([[0, i] for i in range(1, 100)] + [[0]], 100))
    return out
''', r'''
def slow(can, m):
    # 최대 유량: 출발 0, 작업자 1 ~ n, 일 n + 1 ~ n + m, 도착 n + m + 1. 길을 하나씩 찾아 1씩 흘린다
    n = len(can); t = n + m + 1; room = [[0] * (t + 1) for _ in range(t + 1)]
    for i in range(n):
        room[0][i + 1] = 1
        for j in can[i]: room[i + 1][n + 1 + j] = 1
    for j in range(m): room[n + 1 + j][t] = 1
    flow = 0
    while True:
        came = {0: None}; line = [0]
        for v in line:
            for w in range(t + 1):
                if room[v][w] and w not in came: came[w] = v; line.append(w)
        if t not in came: return flow
        w = t
        while w: v = came[w]; room[v][w] -= 1; room[w][v] += 1; w = v
        flow += 1
''')

b.choice('복도를 몇 개 더 놓으면 될까',
         '복도 수가 홀수인 방이 **4개**라 한 번에 다 돌 수 없는 건물이 있습니다. 복도는 모두 이어져 있습니다. 새 복도를 **적어도 몇 개** 놓아야 한 번에 돌 수 있을까요?',
         '복도 하나를 놓으면 양 끝 방의 복도 수가 하나씩 늘어납니다. 홀수인 방이 2개면 어떤가요?',
         ['1개', '2개', '4개', '3개'], 0,
         '홀수인 두 방을 이으면 둘 다 짝수가 되어 홀수인 방이 4개에서 2개로 줄어듭니다. 2개면 한쪽에서 시작해 다른 쪽에서 끝낼 수 있습니다. 출발한 곳으로 **돌아와야** 한다면 0개여야 하니 2개가 필요합니다. 홀수인 방의 수가 늘 짝수인 것도 같은 까닭입니다. 복도 하나가 양 끝에 하나씩, 늘 둘을 더하기 때문입니다.')

if __name__ == '__main__':
    preview(b)
