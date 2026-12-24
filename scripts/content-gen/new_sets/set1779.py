import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1779: 알고리즘 단원 220(어려운 문제와 알고리즘 설계) 첫 실습 3개. 이론 1336 과 실습 1770 사이.
b = SetBuilder(1779, '어려운 문제 첫 실습: 답을 확인하기, 두 배 안의 어림, 되는 대로 담기',
               '정답을 찾기는 어려워도 확인하기는 쉽다는 것이 무슨 뜻인지 코드로 봅니다. 이어서 최선의 두 배를 넘지 않는 것이 증명된 간단한 어림 방법과, 상자에 되는 대로 담는 방법을 써 봅니다.',
               'linux', '알고리즘', 220, 220, '🌱',
               [{"title": "Wikipedia: Vertex cover", "url": "https://en.wikipedia.org/wiki/Vertex_cover"},
                {"title": "Wikipedia: Bin packing problem", "url": "https://en.wikipedia.org/wiki/Bin_packing_problem"}], 1779)
b.use_case = '최선을 구할 수 없을 만큼 큰 배치 문제에서, 얼마나 나쁠 수 있는지 아는 어림 방법을 골라 쓸 수 있어요.'

jfn(b, 'check_guard', '답이 맞는지 확인하기', 'links, guards, limit',
    r'''
모든 회선을 지켜보려면 회선마다 **양 끝 중 적어도 한 곳**에 감시 장비가 있어야 합니다. 누군가 장비를 놓을 곳의 목록 `guards` 를 가져왔습니다.

이 답이 **장비 `limit` 대 이하**이고 **모든 회선을 지키면** `True`, 아니면 `False` 를 반환하세요. 같은 곳이 두 번 적혀 있으면 한 대로 칩니다.
''', r'''
0 ≤ `links` 의 길이 ≤ 2,000
0 ≤ `guards` 의 길이 ≤ 1,000
''',
    [([[0, 1], [1, 2], [2, 3]], [1, 2], 2),
     ([[0, 1], [1, 2], [2, 3]], [1], 2)],
    ['장비 2대로 한도 안이고, 세 회선 모두 1 이나 2 에 닿아 `True` 입니다.',
     '회선 2-3 의 양 끝에 장비가 없어 `False` 입니다.'],
    '`spots = set(guards)` 로 중복을 없애면 대수도 세고 있는지도 바로 볼 수 있습니다. 하나라도 지키지 못하는 회선을 만나면 곧바로 `False` 입니다.',
    r'''
def solution(links, guards, limit):
    spots = set(guards)
    #< 대수가 한도를 넘거나 지키지 못하는 회선이 있으면 False 반환하기
    if len(spots) > limit:
        return False
    for a, z in links:
        if a not in spots and z not in spots:
            return False
    #>
    #< 모두 통과했을 때의 답 반환하기 | return None
    return True
    #>
''', r'''
확인은 O(회선 수). 하지만 가장 적은 대수를 찾는 빠른 방법은 알려져 있지 않다
이렇게 "답을 주면 빠르게 확인할 수 있는" 문제들의 모임이 NP 다
''',
    r'''
def args(r):
    out = [([], [], 0), ([[0, 1]], [], 3), ([[0, 1]], [0, 0], 1), ([[0, 1], [2, 3]], [0, 2, 1], 2)]
    for n in (5, 6, 8):
        for _ in range(3):
            e = [r.sample(range(n), 2) for _ in range(n)]
            out.append((e, r.sample(range(n), n - 2), n - 2))
    e = [[r.randrange(500), r.randrange(500, 1000)] for _ in range(2000)]
    return out + [(e, list(range(500)), 500), (e, list(range(1, 500)), 500)]
''', r'''
def slow(links, g, limit):
    left = links
    for x in g: left = [e for e in left if x not in e]
    return left == [] and len(dict.fromkeys(g)) <= limit
''')

jfn(b, 'cover_twice', '최선의 두 배를 넘지 않는 어림', 'links',
    r'''
감시 장비를 놓을 곳을 간단한 규칙으로 고릅니다. `links` 의 회선을 차례로 보며, **양 끝 어디에도 장비가 없으면 두 곳 모두**에 놓습니다. 이미 한쪽에라도 있으면 넘어갑니다.

장비를 놓은 곳을 놓은 순서대로 담아 반환하세요. 한 회선에서 두 곳에 놓을 때는 회선에 적힌 순서대로 담습니다.
''', r'''
0 ≤ `links` 의 길이 ≤ 2,000 (회선의 양 끝은 서로 다름)
''',
    [([[0, 1], [1, 2], [2, 3], [3, 4]],),
     ([[0, 1], [0, 2], [0, 3]],)],
    ['- 0-1: 아무 데도 없어 `0`, `1` 에 놓음\n- 1-2: 1 에 있어 넘어감\n- 2-3: `2`, `3` 에 놓음\n- 3-4: 넘어감\n\n모두 4대입니다. 최선은 1 과 3 의 2대입니다.',
     '첫 회선에서 `0`, `1` 에 놓으면 나머지는 0 에 닿아 있습니다. 최선은 0 한 대입니다.'],
    '이미 장비가 있는지는 집합 `has` 로 확인합니다. 둘 다 없을 때만 `answer` 에 두 곳을 담고 `has` 에도 넣으세요.',
    r'''
def solution(links):
    has = set()                        # 장비가 있는 곳
    answer = []
    for a, z in links:
        #< 양 끝에 모두 장비가 없으면 두 곳에 놓기 | pass
        if a not in has and z not in has:
            answer += [a, z]
            has.update([a, z])
        #>
    return answer
''', r'''
장비를 놓게 만든 회선들은 끝점을 서로 나누지 않는다. 최선도 그 회선마다 적어도 한 대는 놓아야 한다
그래서 이 방법은 늘 최선의 두 배 이하다. 최선이 몇 대인지 몰라도 보장할 수 있다
''',
    r'''
def args(r):
    return [([],), ([[1, 0], [0, 1]],)] + [([r.sample(range(n), 2) for _ in range(m)],) for n, m in ((5, 6), (9, 12), (60, 80), (1000, 2000))]
''', r'''
def slow(links):
    out, left = [], links
    while left:
        a, b = left[0]; out += [a, b]
        left = [e for e in left if a not in e and b not in e]
    return out
''')

jfn(b, 'first_box', '들어가는 첫 상자에 담기', 'sizes, capacity',
    r'''
백업 파일을 용량이 `capacity` 인 테이프에 나눠 담습니다. 파일을 `sizes` 순서대로 보며, 앞에서부터 **들어갈 자리가 있는 첫 테이프**에 담습니다. 들어갈 곳이 없으면 새 테이프를 뒤에 더합니다.

파일마다 담긴 **테이프 번호**(0 부터)를 담은 리스트를 반환하세요.
''', r'''
0 ≤ `sizes` 의 길이 ≤ 1,000
1 ≤ 파일 크기 ≤ `capacity` ≤ 1,000
''',
    [([6, 5, 4, 5], 10),
     ([10, 10], 10)],
    ['- 6: 새 테이프 `0`\n- 5: 0 에는 4 만 남아 새 테이프 `1`\n- 4: 테이프 `0` 에 딱 맞음\n- 5: 0 은 꽉 찼고 `1` 에 딱 맞음',
     '하나씩 꽉 차서 테이프 `0`, `1` 입니다.'],
    '`room[t]` 는 테이프 t 에 남은 용량입니다. 앞에서부터 보다가 `room[t] >= size` 인 첫 t 에서 멈춥니다. 파이썬의 `for … else` 를 쓰면 "끝까지 멈추지 않았을 때" 를 `else` 에 적을 수 있습니다.',
    r'''
def solution(sizes, capacity):
    room = []                          # 테이프마다 남은 용량
    answer = []
    for size in sizes:
        #< 들어가는 첫 테이프를 찾고, 없으면 새 테이프를 더해 담기 | pass
        for t in range(len(room)):
            if room[t] >= size:
                break
        else:
            t = len(room)
            room.append(capacity)
        room[t] -= size
        answer.append(t)
        #>
    return answer
''', r'''
O(파일 수 x 테이프 수). 반 넘게 빈 테이프가 둘 이상 생기지 않으니 최선의 두 배를 넘지 않는다
큰 파일부터 담으면 더 좋아져서 최선의 약 11/9 배 안쪽이 된다
''',
    r'''
def args(r):
    return [([], 5), ([1], 1), ([3, 3, 3, 1, 1, 1], 4)] + [([r.randint(1, h) for _ in range(n)], c) for n, h, c in ((8, 7, 10), (40, 9, 12), (1000, 500, 1000))]
''', r'''
def slow(sizes, cap):
    out = []
    for i, s in enumerate(sizes):
        used = {}
        for x, t in zip(sizes, out): used[t] = used.get(t, 0) + x
        out.append(next(t for t in range(i + 1) if used.get(t, 0) + s <= cap))
    return out
''')

b.choice('최선을 모르는데 두 배 안쪽인 줄 어떻게 알까',
         '회선을 차례로 보며 비어 있으면 양 끝에 모두 놓는 방법으로 장비를 **40대** 놓았습니다. 최선의 답은 모릅니다. 그래도 확실히 말할 수 있는 것은 무엇인가요?',
         '장비를 놓게 만든 회선은 20개이고, 이 회선들은 끝점을 하나도 나누어 갖지 않습니다. 한 대로 두 회선을 지킬 수 있나요?',
         ['어떤 방법이든 20대는 있어야 한다', '최선은 정확히 20대다', '어떤 방법이든 39대는 있어야 한다', '최선은 40대보다 반드시 적다'], 0,
         '끝점을 나누지 않는 회선 20개는 장비 한 대로 둘을 지킬 수 없으니, 누가 놓아도 20대는 필요합니다. 그래서 40대는 최선의 두 배를 넘지 않습니다. **답을 몰라도 답의 아래쪽 한계를 알면** 내 답이 얼마나 나쁠 수 있는지 말할 수 있습니다. 최선이 정말 20대인지, 40대인지는 이것만으로 알 수 없습니다.')

if __name__ == '__main__':
    preview(b)
