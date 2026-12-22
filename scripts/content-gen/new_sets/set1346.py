import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1346: 알고리즘 단원 207(유니온 파인드·최소 신장 트리) 첫 실습 3개. 이론 1323 과 실습 1757 사이.
# 겹침: 1188:2 는 묶고 섬 크기 묻기, 1196:3 은 기존 회선이 있는 최소 비용. 여기는 대표를 찾는 걸음, 이미 이어진 회선 가리기, 크루스칼 그 자체.
b = SetBuilder(1346, '유니온 파인드 첫 실습: 대표 찾기, 헛회선 찾기, 크루스칼',
               '유니온 파인드를 부품부터 만듭니다. 부모를 따라 대표를 찾으며 길을 줄이고, 이미 이어진 두 곳을 또 잇는 회선을 가려내고, 싼 회선부터 고르는 크루스칼로 모두 잇는 가장 싼 방법을 구합니다. 입력을 읽는 코드는 써 두었습니다.',
               'linux', '알고리즘', 207, 207, '🔗',
               [{"title": "Wikipedia: Disjoint-set data structure", "url": "https://en.wikipedia.org/wiki/Disjoint-set_data_structure"},
                {"title": "Wikipedia: Kruskal's algorithm", "url": "https://en.wikipedia.org/wiki/Kruskal%27s_algorithm"}], 1346)
b.use_case = '회선이 늘어날 때마다 두 장비가 이어져 있는지 바로 답하고, 없어도 되는 회선을 골라낼 수 있어요.'

first(b, chk, 'find_root', '대표를 찾으며 길 줄이기',
      '장비마다 부모가 하나씩 적혀 있습니다. 부모가 자기 자신이면 그 묶음의 **대표**입니다. 묻는 장비마다 한 줄에 `대표 걸음수` 를 출력하세요. 걸음수는 대표까지 부모를 따라 올라간 횟수입니다.\n\n대표를 찾은 뒤에는 **경로 압축**을 합니다. 지나온 장비의 부모를 모두 대표로 바꿔 놓습니다. 그래서 같은 장비를 다시 물으면 걸음수가 1 이하가 됩니다. 걸음수까지 맞아야 하니 압축을 빠뜨리면 틀립니다.\n\n입력 첫 줄은 장비 0번부터 차례로 부모 번호, 둘째 줄은 묻는 장비 번호들입니다.\n\n입력 크기: 장비 1,000대 이하, 질문 1,000개 이하',
      '대표 `root` 를 찾는 부분은 써 두었습니다. 이제 처음 장비 x 부터 다시 올라가며 부모를 `root` 로 바꿉니다. 부모를 바꾸면 원래 어디로 올라가야 했는지 잊으므로, 바꾸기 **전에** 다음 장비를 변수에 적어 두세요.',
      '''
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if not lines:
        return
    parent = list(map(int, lines[0].split()))

    def find(x):
        root, steps = x, 0
        while parent[root] != root:    # 대표까지 올라가기
            root = parent[root]
            steps += 1
        #< x 부터 다시 올라가며 지나온 장비의 부모를 root 로 바꾸기
        while x != root:
            up = parent[x]
            parent[x] = root
            x = up
        #>
        return root, steps

    for word in lines[1].split():
        print(*find(int(word)))

main()
''',
      '한 번 지나간 길은 다음부터 한 걸음이다. 작은 쪽을 큰 쪽에 붙이기까지 더하면 질문 하나가 평균 거의 O(1) 이다\n재귀로도 짧게 쓸 수 있지만 사슬이 길면 재귀 한도에 걸린다',
      '0 0 1 2 4\n3 3 2 4\n',
      '''
def cases():
    r = random.Random(1)
    def g(n, q, w):
        p = [0] + [i if r.random() < .05 else r.randint(max(0, i - w), i - 1) for i in range(1, n)]
        m = list(range(n)); r.shuffle(m)
        o = [0] * n
        for i in range(n): o[m[i]] = m[p[i]]
        return ' '.join(map(str, o)) + '\\n' + ' '.join(str(r.randrange(n)) for _ in range(q)) + '\\n'
    return ['0\\n0\\n', '1 1\\n0 0\\n', '0 1 2\\n2 1 0\\n', g(6, 10, 2), g(50, 60, 3), g(1000, 1000, 2)]
''',
      '''
import sys
L = sys.stdin.read().splitlines()
if L:
    p = dict(enumerate(map(int, L[0].split())))
    for x in map(int, L[1].split()):
        path = [x]
        while p[path[-1]] != path[-1]: path.append(p[path[-1]])
        print(path[-1], len(path) - 1)
        p.update({v: path[-1] for v in path})
''', why='3번은 3 → 2 → 1 → 0 으로 세 걸음입니다. 압축한 뒤에는 3번도 2번도 한 걸음입니다')

first(b, chk, 'extra_links', '없어도 되는 회선 찾기',
      '회선을 하나씩 설치한 기록이 있습니다. 설치할 때 두 장비가 **이미 (여러 다리를 건너서라도) 이어져 있었다면** 그 회선은 없어도 되는 회선입니다. 그런 회선을 나온 순서대로 `a b` 로 출력하고, 마지막 줄에 다 설치한 뒤의 **묶음 수**를 출력하세요.\n\n두 장비의 대표가 같으면 이미 이어진 것이고, 다르면 한쪽 대표의 부모를 다른 대표로 바꿔 두 묶음을 합칩니다.\n\n입력 첫 줄은 `n m`(장비는 0번부터 n - 1번), 다음 m 줄은 `a b` 입니다.\n\n입력 크기: n ≤ 1,000, m ≤ 2,000',
      '`ra, rb = find(a), find(b)` 를 견주세요. 합칠 때는 장비가 아니라 **대표의** 부모를 바꿔야 합니다. `parent[a] = b` 로 쓰면 a 가 있던 묶음의 나머지가 떨어져 나갑니다. 묶음은 n 개로 시작해 합칠 때마다 하나 줄어듭니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    parent = list(range(n))            # 처음에는 모두 자기 자신이 대표
    groups = n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]   # 한 칸씩 건너뛰며 줄이기
            x = parent[x]
        return x

    for i in range(m):
        a, b = data[2 + 2 * i], data[3 + 2 * i]
        #< 대표가 같으면 회선을 출력하고, 다르면 합치고 groups 를 하나 줄이기 | pass
        ra, rb = find(a), find(b)
        if ra == rb:
            print(a, b)
        else:
            parent[ra] = rb
            groups -= 1
        #>
    print(groups)

main()
''',
      '회선마다 거의 O(1). 그때마다 너비 우선 탐색으로 확인하면 O(n x m)\n합친 회선은 늘 n - 묶음 수 개다. 회선 하나로 합칠 때마다 묶음이 하나씩 줄기 때문이다\n없어도 되는 회선은 쓸모없는 회선이 아니다. 하나가 끊겨도 버티게 해 주는 예비 회선이다',
      '5 5\n0 1\n1 2\n2 0\n3 4\n4 3\n',
      '''
def cases():
    r = random.Random(2)
    def g(n, m): return '%d %d\\n' % (n, m) + ''.join('%d %d\\n' % (r.randrange(n), r.randrange(n)) for _ in range(m))
    return ['1 0\\n', '3 0\\n', '2 1\\n0 0\\n', '6 5\\n0 1\\n2 3\\n4 5\\n1 3\\n0 2\\n', g(8, 8), g(100, 90), g(1000, 2000)]
''',
      '''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    lab = list(range(d[0]))
    for a, b in zip(d[2::2], d[3::2]):
        x, y = lab[a], lab[b]
        if x == y: print(a, b)
        lab = [y if v == x else v for v in lab]
    print(len(set(lab)))
''', why='2 0 은 0-1-2 로 이미 이어진 두 곳이고, 4 3 은 앞 회선과 같습니다. 남은 묶음은 {0,1,2} 와 {3,4} 둘입니다')

first(b, chk, 'kruskal', '모든 거점을 가장 싸게 잇기',
      '거점 n 곳을 회선으로 모두 이으려 합니다. 놓을 수 있는 회선과 비용이 주어질 때, 모두 이어지게 하는 **가장 작은 비용 합**을 출력하세요. 모두 이을 수 없으면 `impossible` 입니다.\n\n크루스칼 방법: 회선을 **싼 것부터** 보며, 두 거점이 아직 이어져 있지 않을 때만 고릅니다. n - 1 개를 골랐으면 모두 이어진 것입니다.\n\n입력 첫 줄은 `n m`(거점은 0번부터), 다음 m 줄은 `a b 비용` 입니다.\n\n입력 크기: 1 ≤ n ≤ 500, m ≤ 2,000, 비용은 1 이상 10,000 이하',
      '`links` 를 `(비용, a, b)` 로 담아 정렬해 두었습니다. 앞 문제와 똑같이 대표를 견줘, 다르면 합치면서 비용을 더하고 고른 수를 셉니다. 같으면 그냥 넘어갑니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    links = sorted((data[4 + 3 * i], data[2 + 3 * i], data[3 + 3 * i]) for i in range(m))
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = chosen = 0
    for cost, a, b in links:           # 싼 것부터
        #< 아직 이어지지 않은 두 거점이면 합치고 total 과 chosen 고치기 | pass
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            total += cost
            chosen += 1
        #>
    print(total if chosen == n - 1 else 'impossible')

main()
''',
      '정렬이 가장 무거워 O(m log m)\n고른 회선에는 고리가 없다. 이렇게 모두를 잇고 고리가 없는 것을 신장 트리라 하고, 비용이 가장 작은 것이 최소 신장 트리다',
      '4 5\n0 1 4\n1 2 1\n0 2 3\n2 3 7\n1 3 9\n',
      '''
def cases():
    r = random.Random(3)
    def g(n, m, w): return '%d %d\\n' % (n, m) + ''.join('%d %d %d\\n' % (r.randrange(n), r.randrange(n), r.randint(1, w)) for _ in range(m))
    return ['1 0\\n', '2 0\\n', '2 2\\n0 1 5\\n1 0 3\\n', '3 2\\n0 1 1\\n0 0 1\\n', g(6, 12, 5), g(20, 80, 10), g(500, 2000, 10000), g(200, 2000, 10000)]
''',
      '''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; e = [d[i:i + 3] for i in range(2, len(d), 3)]
    seen, tot = {0}, 0  # 프림을 단순하게
    while len(seen) < n:
        c = [w for a, b, w in e if (a in seen) != (b in seen)]
        if not c: print('impossible'); break
        w = min(c); tot += w
        for a, b, x in e:
            if x == w and (a in seen) != (b in seen): seen |= {a, b}; break
    else: print(tot)
''', why='1, 3 을 고르면 0·1·2 가 이어집니다. 4 는 이미 이어진 0 과 1 이라 버리고, 7 을 골라 1 + 3 + 7 = 11 입니다')

if __name__ == '__main__':
    preview(b)
