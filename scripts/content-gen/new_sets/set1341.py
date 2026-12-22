import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1341: 알고리즘 단원 206(트리 순회·이진 탐색 트리) 첫 실습 3개. 이론 1322 와 실습 1756 사이.
# 겹침: 1756 은 순회 기록으로 되살리기·들어가고 나온 시각, 여기는 순회와 넣기·찾기 자체.
b = SetBuilder(1341, '트리 첫 실습: 세 가지 순회, 층마다 보기, 이진 탐색 트리',
               '트리를 훑는 코드를 직접 써 봅니다. 같은 트리를 전위·중위·후위로 훑어 차이를 눈으로 보고, 조직도를 층마다 나눠 출력하고, 이진 탐색 트리에 값을 넣고 찾으며 지나간 길을 찍습니다. 트리를 읽어 만드는 코드는 써 두었습니다.',
               'linux', '알고리즘', 206, 206, '🌱',
               [{"title": "Wikipedia: Tree traversal", "url": "https://en.wikipedia.org/wiki/Tree_traversal"},
                {"title": "Wikipedia: Binary search tree", "url": "https://en.wikipedia.org/wiki/Binary_search_tree"}], 1341)
b.use_case = '폴더, 조직도, 데이터베이스 색인처럼 트리로 된 것을 어떤 순서로 훑어야 하는지 스스로 고를 수 있어요.'

first(b, chk, 'three_walks', '전위·중위·후위로 훑기',
      '이진 트리가 주어집니다. 첫 줄에 **전위**(나, 왼쪽, 오른쪽), 둘째 줄에 **중위**(왼쪽, 나, 오른쪽), 셋째 줄에 **후위**(왼쪽, 오른쪽, 나) 순서로 이름을 빈칸으로 띄워 출력하세요.\n\n입력은 줄마다 `이름 왼쪽자식 오른쪽자식` 입니다. 자식이 없으면 `-` 입니다. 첫 줄이 뿌리입니다.\n\n입력 크기: 노드 500개 이하, 깊이 200 이하',
      '세 가지 모두 왼쪽에 들어가고 오른쪽에 들어가는 것은 같습니다. **나를 적는 때**만 다릅니다. 함수 하나에서 왼쪽에 들어가기 전, 왼쪽과 오른쪽 사이, 오른쪽에서 나온 뒤에 각각 다른 목록에 적으면 됩니다.',
      '''
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if not lines:
        return
    left, right = {}, {}
    for line in lines:
        name, l, r = line.split()
        left[name], right[name] = l, r
    root = lines[0].split()[0]
    pre, mid, post = [], [], []

    def walk(name):
        if name == '-':                # 자식이 없는 자리
            return
        #< 왼쪽과 오른쪽에 들어가면서 pre, mid, post 에 알맞은 때 적기
        pre.append(name)
        walk(left[name])
        mid.append(name)
        walk(right[name])
        post.append(name)
        #>

    walk(root)
    print(*pre)
    print(*mid)
    print(*post)

main()
''',
      '노드마다 한 번 들어가므로 O(n)\n전위는 목차 찍기, 중위는 이진 탐색 트리에서 작은 값부터, 후위는 폴더 크기처럼 자식 결과가 먼저 필요한 일에 쓴다',
      'A B C\nB D -\nC - E\nD - -\nE - -\n',
      '''
def cases():
    r = random.Random(1)
    def g(n):
        ch = {0: ['-', '-']}; order = [0]
        for i in range(1, n):
            while True:
                p = r.choice(order); s = r.randint(0, 1)
                if ch[p][s] == '-': break
            ch[p][s] = 'n%d' % i; ch[i] = ['-', '-']; order.append(i)
        o = order[1:]; r.shuffle(o)
        return ''.join('n%d %s %s\\n' % (i, *ch[i]) for i in [0] + o)
    line = ''.join('c%d c%d -\\n' % (i, i + 1) for i in range(150)) + 'c150 - -\\n'
    return ['a - -\\n', 'a - b\\nb - -\\n', line, g(3), g(20), g(500)]
''',
      '''
import sys
L = [x.split() for x in sys.stdin.read().splitlines()]
if L:
    t = {a: (b, c) for a, b, c in L}
    for k in range(3):
        st, out = [L[0][0]], []
        seen = set()
        while st:
            x = st.pop()
            if x == '-': continue
            if x in seen: out.append(x); continue
            seen.add(x); a, b = t[x]; o = [a, b]; o.insert(k, x)
            st += o[::-1]
        print(*out)
''', why='세 줄 모두 왼쪽(B 쪽)을 오른쪽(C 쪽)보다 먼저 돕니다. 어느 노드에서든 자기를 적는 때만 다릅니다. 그래서 A 는 처음, 가운데, 끝에 오고, B 와 D, C 와 E 의 앞뒤도 바뀝니다')

first(b, chk, 'levels', '조직도를 층마다 출력',
      '회사 조직도가 주어집니다. 대표부터 시작해 **같은 층의 사람을 한 줄에** 출력하세요. 한 줄 안에서는 **바로 윗줄에 출력한 순서대로** 윗사람을 보며 그 직속을 놓고, 같은 윗사람의 직속끼리는 입력에 나온 순서대로 놓습니다.\n\n입력은 줄마다 `이름 윗사람` 입니다. 대표는 윗사람이 `-` 이고 한 명입니다. 줄의 순서는 뒤섞여 있을 수 있습니다.\n\n입력 크기: 1,000명 이하',
      '큐 대신 **지금 층 목록**을 써도 됩니다. 지금 층 사람들을 차례로 보며 그 직속을 모두 모으면 다음 층입니다. 다음 층이 비면 끝입니다.',
      '''
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if not lines:
        return
    under = {}                         # 윗사람 -> 직속 목록
    for line in lines:
        name, boss = line.split()
        under.setdefault(boss, []).append(name)
    level = under['-']                 # 맨 위 층
    while level:
        print(*level)
        below = []
        #< level 의 사람마다 직속을 below 에 잇기
        for name in level:
            below.extend(under.get(name, []))
        #>
        level = below

main()
''',
      '사람마다 한 번씩 보므로 O(n). 너비 우선 탐색을 층으로 끊은 것이다\n재귀로 깊이를 들고 다니며 층별 목록에 넣어도 같은 결과가 나온다',
      'han kim\nkim -\nlee kim\npark han\nchoi lee\njung han\n',
      '''
def cases():
    r = random.Random(2)
    def g(n, w):
        o = ['p0 -'] + ['p%d p%d' % (i, r.randint(max(0, i - w), i - 1)) for i in range(1, n)]
        r.shuffle(o); return '\\n'.join(o) + '\\n'
    return ['a -\\n', 'b a\\nc b\\na -\\n', g(6, 9), g(30, 5), g(200, 1), g(1000, 100)]
''',
      '''
import sys
L = [x.split() for x in sys.stdin.read().splitlines()]
rows = []
def go(p, d):
    for a, b in L:
        if b == p:
            if len(rows) == d: rows.append([])
            rows[d].append(a); go(a, d + 1)
sys.setrecursionlimit(5000)
go('-', 0)
for x in rows: print(*x)
''', why='대표 kim, 그 직속 han 과 lee, 그 아래 han 의 park·jung 과 lee 의 choi 입니다')

first(b, chk, 'bst_path', '이진 탐색 트리에 넣고 찾기',
      '빈 이진 탐색 트리로 시작합니다. 줄마다 명령이 들어옵니다.\n\n- `add x`: x 를 넣기. 이미 있으면 아무 일도 하지 않습니다\n- `find x`: x 를 찾으며 **지나간 값**을 뿌리부터 빈칸으로 띄워 적고, 끝에 찾았으면 `ok`, 없으면 `none` 을 붙여 출력\n\n작은 값은 왼쪽, 큰 값은 오른쪽입니다. 균형은 잡지 않습니다.\n\n입력 크기: 명령 1,000줄 이하, 값은 정수',
      '찾기는 지금 값과 견줘 작으면 왼쪽, 크면 오른쪽으로 내려가다가, 같거나 자리가 비면(`None`) 멈춥니다. 넣기도 똑같이 내려가다가 빈 자리를 만나면 거기에 답니다. 넣기는 써 두었으니 보고 찾기를 쓰면 됩니다.',
      '''
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if not lines:
        return
    left, right = {}, {}               # 값 -> 왼쪽·오른쪽 자식 값
    root = None

    for line in lines:
        cmd, word = line.split()
        x = int(word)
        if cmd == 'add':
            if root is None:
                root = x
                continue
            at = root
            while at != x:
                side = left if x < at else right
                if at not in side:     # 빈 자리: 여기에 단다
                    side[at] = x
                at = side[at]
        else:
            at, path = root, []
            #< at 이 None 이 되거나 x 를 만날 때까지 내려가며 path 에 적기
            while at is not None:
                path.append(at)
                if at == x:
                    break
                at = left.get(at) if x < at else right.get(at)
            #>
            print(*path, 'ok' if at is not None else 'none')

main()
''',
      '걸음 수는 트리의 높이다. 고르게 넣으면 log n 쯤이지만, 정렬된 값을 차례로 넣으면 한 줄이 되어 n 걸음이다\n숨은 입력에도 정렬된 값이 들어 있다. 실제 색인은 그래서 균형 트리나 B 트리를 쓴다',
      'add 50\nadd 30\nadd 70\nadd 40\nfind 40\nfind 60\n',
      '''
def cases():
    r = random.Random(3)
    def g(n, m): return ''.join('%s %d\\n' % (r.choice(['add', 'add', 'find']), r.randint(-m, m)) for _ in range(n))
    return ['find 3\\n', 'add 0\\nfind 0\\nfind 1\\n', 'add 5\\nadd 5\\nfind 5\\n', ''.join('add %d\\n' % i for i in range(60)) + 'find 59\\nfind 99\\n', g(20, 8), g(300, 50), g(1000, 5000)]
''',
      '''
import sys
seq = []
for l in sys.stdin.read().splitlines():
    c, x = l.split(); x = int(x)
    if c == 'add':
        if x not in seq: seq.append(x)
    else:  # 지나는 값: 넣은 순서로 보며, 지금까지의 구간을 더 좁히는 값만
        lo, hi, p = float('-inf'), float('inf'), []
        for v in seq:
            if lo < v < hi:
                p.append(v)
                if v == x: break
                if v < x: lo = v
                else: hi = v
        print(*p, 'ok' if x in seq else 'none')
''', why='40 은 50 보다 작아 왼쪽 30, 30 보다 커서 오른쪽 40 입니다. 60 은 70 의 왼쪽이 비어 있어 없습니다')

if __name__ == '__main__':
    preview(b)
